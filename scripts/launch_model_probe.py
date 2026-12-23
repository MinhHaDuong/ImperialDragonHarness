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
from pathlib import Path
from typing import Callable, Iterable

import transcript_spool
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


def transcript_served(runtime: str, path: Path) -> list[str]:
    """Distinct served ids from a transcript path or its .zst copy. Empty without evidence."""
    if runtime not in ("claude", "pi"):
        return []  # Codex rollout model fields have no established server provenance.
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
