#!/usr/bin/env python3
"""Requested model against served model, per worker launch (ticket 1630, tracker 1628).

What each runtime records (sampled 2026-12-02, structure only):
    claude  the `Agent` tool_use input carries `model` (alias such as `sonnet`, or absent); the child's
            transcript `<session>/subagents/agent-<agentId>.jsonl` carries the served `message.model`;
            the call's `toolUseResult.resolvedModel` is a second witness for background launches.
            Headless seat evidence is read separately through `launch_served`.
    codex   `spawn_agent` arguments carry an optional `model`; the child rollout (`session_meta.parent_thread_id`
            plus `agent_path`, matched to the call output's `task_name`) carries `turn_context.model`.
    pi      the `subagent` tool call has no model argument in the sampled sessions (optional `model` is
            honoured if present); its result `details.results[].model` is the served `provider/model`.

Statuses: match | mismatch | requested-none (served model shown) | served-unobserved.
The anchor is (transcript file relative to its root, runtime call id), as in trace_events pointers.
Stdlib only; a malformed line is skipped.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

import transcript_spool
from launch_line import UUID
from trace_events import open_lines
from transcript_archive import destination


@dataclass(frozen=True)
class Launch:
    runtime: str
    status: str
    requested: str | None
    served: list
    anchor: tuple


def _rows(lines: Iterable[str]):
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            yield row


def _bare(model: str) -> str:
    return model.rsplit("/", 1)[-1]


def _matches(requested: str, served: str) -> bool:
    req, got = _bare(requested).lower(), _bare(served).lower()
    if req in ("sonnet", "opus", "haiku", "fable"):
        return f"claude-{req}" in got
    return got == req or got.startswith(req)


def _judge(runtime, requested, served, anchor) -> Launch:
    if requested in (None, "", "inherit"):
        requested = None
    if not served:
        status = "served-unobserved"
    elif requested is None:
        status = "requested-none"
    else:
        status = "match" if all(_matches(requested, s) for s in served) else "mismatch"
    return Launch(runtime, status, requested, served, anchor)


def _uniq(items):
    return list(dict.fromkeys(items))


def claude_served(lines: Iterable[str]) -> list:
    return _uniq(model for row in _rows(lines)
                 if row.get("type") == "assistant" and isinstance(message := row.get("message"), dict)
                 and isinstance(model := message.get("model"), str)
                 and model and model != "<synthetic>")


# Pi logs `responseModel` only when the server names another model than the one requested (pi-ai 1.11.0,
# anthropic-messages.js and openai-completions.js). Its absence is evidence only where the server is known
# to name its own model, checked 2026-12-23: Anthropic does on every reply; the padme server names the loaded
# model and refuses an unknown id, so it does not echo the request. Check again before adding a pair, or when
# padme changes server.
PI_NAMES_ITS_MODEL = {("anthropic", "anthropic-messages"), ("padme", "openai-completions")}


def transcript_served(runtime: str, path: Path) -> list[str]:
    """Distinct served ids from a transcript path or its .zst copy. Empty without evidence."""
    if runtime not in ("claude", "pi"):
        # Codex rollouts name the model selected for the request (`TokenUsageRecord.model`, codex-rs 0.180.0);
        # a server reroute is shown to the user and never written there.
        return []
    try:
        lines = open_lines(path if path.is_file() or path.suffix == ".zst" else Path(str(path) + ".zst"))
    except (OSError, subprocess.SubprocessError):
        return []
    if runtime == "claude":
        return claude_served(lines)
    models = []
    for row in _rows(lines):
        message = row.get("message")
        if row.get("type") != "message" or not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        model, provider = message.get("responseModel"), message.get("provider")
        if isinstance(model, str) and model:
            if "/" in model:
                models.append(model)
            elif isinstance(provider, str) and provider:
                models.append(f"{provider}/{model}")
            else:
                models.append(model)
        elif message.get("responseId") and message.get("stopReason") not in ("error", "aborted"):
            asked = message.get("model")
            if (provider, message.get("api")) not in PI_NAMES_ITS_MODEL or not isinstance(asked, str) or not asked:
                return []  # one completed reply of unknown origin leaves the session unproven
            models.append(f"{provider}/{asked}")
    return _uniq(models)


def launch_served(row: dict) -> list[str]:
    """Resolve the launcher-recorded child session to its live or archived transcript."""
    runtime, session = row.get("child_runtime"), row.get("child_session")
    if not isinstance(session, str):
        return []
    if runtime == "claude" and re.fullmatch(r"[a-fA-F0-9-]{36}", session):
        root = transcript_spool.named_root("claude", "projects")
        live = list(root.glob(f"*/{session}.jsonl"))
        if live:
            return _uniq(model for path in live for model in transcript_served(runtime, path))
        try:
            archive = transcript_spool.archive_dir("claude")
        except RuntimeError:
            return []
        return _uniq(model for path in archive.glob(f"*/{session}.jsonl.zst")
                     for model in transcript_served(runtime, path))
    if runtime == "pi" and (path := Path(session)).is_absolute():
        if path.is_file():
            return transcript_served(runtime, path)
        for root in transcript_spool.source_roots(runtime):
            if path.is_relative_to(root):
                try:
                    return transcript_served(runtime, destination(runtime, root, path))
                except RuntimeError:
                    return []
    return []


def claude_transcripts(session: str):
    """Live parent and child transcripts, deduplicated by resolved file."""
    root = transcript_spool.named_root("claude", "projects")
    paths = [(session, p) for p in root.glob(f"*/{session}.jsonl")]
    for path in root.glob(f"*/{session}/subagents/agent-*.jsonl"):
        if re.fullmatch(r"agent-[0-9a-f]+", path.stem):
            paths.append((f"{session}.{path.stem.removeprefix('agent-')}", path))
    found = {}
    for ref, path in sorted(paths):
        try:
            target = path.resolve(strict=True)
            if target.is_file():
                found.setdefault(target, ref)
        except (OSError, RuntimeError):
            continue
    return [(ref, path) for path, ref in found.items()]


RUN_ID = re.compile(r"(?m)^run_id=(gz-[A-Za-z0-9-]+)(?=\s|$)")


def claude_gaze_evidence(path, since=None):
    """(setup run ids, initial user prompt, close call) from one transcript."""
    ids, prompt, closed = set(), "", False
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            for row in _rows(line for line in stream if
                             (not prompt and '"user"' in line) or "run_id=" in line or "gaze_close.py" in line):
                message = row.get("message")
                if not isinstance(message, dict):
                    continue
                blocks = message.get("content")
                if row.get("type") == "user" and isinstance(blocks, str) and not prompt:
                    prompt = blocks
                    if since is not None and isinstance(stamp := row.get("timestamp"), str):
                        try:
                            if datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp() < since:
                                prompt = " "  # the first prompt belongs to an earlier run
                        except (ValueError, OverflowError, OSError):
                            prompt = " "
                for block in blocks if isinstance(blocks, list) else ():
                    if not isinstance(block, dict):
                        continue
                    if row.get("type") == "user" and block.get("type") == "tool_result" and not block.get("is_error"):
                        body = block.get("content")
                        text = [body] if isinstance(body, str) else [
                            part["text"] for part in body if isinstance(part, dict)
                            and part.get("type") == "text" and isinstance(part.get("text"), str)
                        ] if isinstance(body, list) else []
                        for item in text:
                            ids.update(RUN_ID.findall(item))
                    if row.get("type") == "assistant" and block.get("type") == "tool_use" and block.get("name") == "Bash":
                        inputs = block.get("input")
                        if isinstance(inputs, dict) and "gaze_close.py" in str(inputs.get("command", "")):
                            closed = True
    except OSError:
        return set(), "", False
    return ids, prompt, closed


def panel_prompt_seats(prompt: str, panel: Path, seats: set[str]) -> set[str]:
    path = re.escape(str(panel.absolute()))
    mentions = re.findall(rf"(?<![\w/.-]){path}/([\w-]+)\.md(?:\.part)?(?![\w./-])", prompt)
    return set(mentions) & seats


def claude_panel_links(session: str, panel: Path, names: set[str]):
    """Link the coordinator by its frozen run ID, native seats by their single report target."""
    try:
        state = panel / "entry-state.json"
        since = state.stat().st_mtime
        entry = json.loads(state.read_text())
        run_id = entry.get("run_id") if isinstance(entry, dict) else None
    except (OSError, ValueError):
        run_id, since = None, None
    coordinators, seats = [], {}
    for ref, path in claude_transcripts(session):
        ids, prompt, closed = claude_gaze_evidence(path, since)
        if isinstance(run_id, str) and run_id in ids:
            coordinators.append((ref, path))
        if ids or closed or ref == session:
            continue
        targets = panel_prompt_seats(prompt, panel, names)
        if len(targets) == 1:
            seats.setdefault(targets.pop(), []).append((ref, path))
    return (coordinators[0] if len(coordinators) == 1 else None,
            {seat: hits[0] for seat, hits in seats.items() if len(hits) == 1})


def writer_transcripts(runtime: str, ref: str):
    """Find transcripts for an explicit writer ID, live first, then available host archives."""
    parent, dot, child = ref.partition(".")
    if not re.fullmatch(UUID, parent):
        return
    if runtime == "codex" and not dot:
        pattern = f"**/rollout-*-{parent}.jsonl"
    elif runtime == "claude" and (not dot or re.fullmatch(r"[0-9a-f]+", child)):
        pattern = f"*/{parent}/subagents/agent-{child}.jsonl" if dot else f"*/{parent}.jsonl"
    else:
        return
    for root in transcript_spool.source_roots(runtime):
        yield from (path for path in root.glob(pattern) if path.is_file())
    try:
        raw = transcript_spool.archive_root() / "raw"
        yield from (path for path in raw.glob(f"*/{runtime}/{pattern}.zst") if path.is_file())
    except RuntimeError:
        pass


def writer_cwd(runtime: str, ref: str, path: Path) -> str | None:
    """The recorded launch cwd, from the transcript's own identity metadata."""
    parent, _, child = ref.partition(".")

    def recorded(lines):
        for row in _rows(lines):
            if runtime == "codex" and row.get("type") == "session_meta":
                meta = row.get("payload")
                return meta.get("cwd") if isinstance(meta, dict) and meta.get("id") == parent else None
            if runtime == "claude" and row.get("type") in ("user", "assistant") and row.get("cwd"):
                return row["cwd"] if row.get("sessionId") == parent and (row.get("agentId") or "") == child else None
        return None

    try:
        if path.suffix == ".zst":
            return recorded(open_lines(path))
        with path.open(encoding="utf-8", errors="replace") as stream:
            return recorded(stream)
    except (OSError, subprocess.SubprocessError):
        return None


def probe_claude(lines: Iterable[str], file: str, child_lines: Callable[[str], Iterable[str] | None]) -> list:
    requested, results = {}, {}
    for row in _rows(lines):
        content = (row.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") in ("Agent", "Task"):
                inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                requested[block.get("id")] = inp.get("model")
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in requested:
                if isinstance(row.get("toolUseResult"), dict):
                    results[block["tool_use_id"]] = row["toolUseResult"]
    out = []
    for call_id, req in requested.items():
        res = results.get(call_id, {})
        child = child_lines(res["agentId"]) if isinstance(res.get("agentId"), str) else None
        served = claude_served(child) if child is not None else []
        if not served and isinstance(res.get("resolvedModel"), str):
            served = [res["resolvedModel"]]
        out.append(_judge("claude", req, served, (file, call_id)))
    return out


def codex_child_entry(lines: Iterable[str]):
    """((parent thread id, agent_path), served models) of a Codex child rollout; None for a root session."""
    key, models = None, []
    for row in _rows(lines):
        payload = row.get("payload") or {}
        if row.get("type") == "session_meta" and payload.get("parent_thread_id") and payload.get("agent_path"):
            key = (payload["parent_thread_id"], payload["agent_path"])
        elif row.get("type") == "turn_context" and payload.get("model"):
            models.append(payload["model"])
    return (key, _uniq(models)) if key else None


def probe_codex(lines: Iterable[str], file: str, children: dict) -> list:
    thread, calls, paths = None, {}, {}
    for row in _rows(lines):
        payload = row.get("payload") or {}
        if row.get("type") == "session_meta":
            thread = payload.get("id") or thread
        elif payload.get("type") == "function_call" and payload.get("name") == "spawn_agent":
            try:
                args = json.loads(payload.get("arguments") or "{}")
            except ValueError:
                args = {}
            calls[payload.get("call_id")] = args.get("model") if isinstance(args, dict) else None
        elif payload.get("type") == "function_call_output" and payload.get("call_id") in calls:
            try:
                out = json.loads(payload.get("output") or "{}")
                paths[payload["call_id"]] = out.get("task_name") if isinstance(out, dict) else None
            except (ValueError, TypeError):
                pass
    return [_judge("codex", req, children.get((thread, paths.get(cid)), []), (file, cid))
            for cid, req in calls.items()]


def probe_pi(lines: Iterable[str], file: str) -> list:
    requested, out = {}, []
    for row in _rows(lines):
        message = row.get("message") or {}
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "toolCall" and block.get("name") == "subagent":
                args = block.get("arguments") if isinstance(block.get("arguments"), dict) else {}
                requested[block.get("id")] = args.get("model")
        if message.get("role") == "toolResult" and message.get("toolName") == "subagent" \
                and message.get("toolCallId") in requested:
            details = message.get("details") if isinstance(message.get("details"), dict) else {}
            served = [r["model"] for r in details.get("results") or [] if isinstance(r, dict) and r.get("model")]
            out.append(_judge("pi", requested[message["toolCallId"]], _uniq(served), (file, message["toolCallId"])))
    return out


def _lines(path: Path) -> list:
    return path.read_text(encoding="utf-8", errors="replace").split("\n")


def _files(root: Path, days, pattern: str) -> list:
    cutoff = time.time() - days * 86400 if days else 0
    return sorted(p for p in root.glob(pattern) if p.stat().st_mtime >= cutoff)


def run(claude_root: Path, codex_root: Path, pi_root: Path, days=7):
    rows, read, unread = [], [], []
    if claude_root.is_dir():
        read.append("claude")
        for path in _files(claude_root, days, "*/*.jsonl"):
            sub = path.with_suffix("") / "subagents"

            def child(agent_id, sub=sub):
                target = sub / f"agent-{agent_id}.jsonl"
                return _lines(target) if target.is_file() else None
            rows += probe_claude(_lines(path), str(path.relative_to(claude_root)), child)
    else:
        unread.append("claude (no directory)")
    if codex_root.is_dir():
        read.append("codex")
        files = _files(codex_root, days, "*/*/*/*.jsonl")
        children = dict(e for p in files if (e := codex_child_entry(_lines(p))))
        for path in files:
            rows += probe_codex(_lines(path), str(path.relative_to(codex_root)), children)
    else:
        unread.append("codex (no directory)")
    if pi_root.is_dir():
        read.append("pi")
        for path in _files(pi_root, days, "*/*.jsonl"):
            rows += probe_pi(_lines(path), str(path.relative_to(pi_root)))
    else:
        unread.append("pi (no directory)")
    lines = [f"read: {', '.join(read) or 'none'}", f"unread: {', '.join(unread) or 'none'}",
             "headless seats (claude -p, codex exec, pi --print) are not launches in a parent transcript: not read"]
    tally = {s: sum(1 for r in rows if r.status == s)
             for s in ("match", "mismatch", "requested-none", "served-unobserved")}
    lines.append("launches: " + ", ".join(f"{n} {s}" for s, n in tally.items()))
    for r in rows:
        if r.status in ("mismatch", "requested-none"):
            lines.append(f"{r.status}: {r.runtime} requested={r.requested or 'none'} "
                         f"served={','.join(r.served)} anchor={r.anchor[0]}#{r.anchor[1]}")
    return "\n".join(lines), rows


def main(argv=None) -> int:
    home = Path.home()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--claude-root", type=Path, default=home / ".claude/projects")
    ap.add_argument("--codex-root", type=Path, default=home / ".codex/sessions")
    ap.add_argument("--pi-root", type=Path, default=home / ".pi/agent/sessions")
    ap.add_argument("--days", type=int, default=7, help="transcripts modified in the last N days; 0 = all")
    a = ap.parse_args(argv)
    text, _ = run(a.claude_root, a.codex_root, a.pi_root, a.days or None)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
