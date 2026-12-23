"""Tests for scripts/launch_model_probe.py: requested model against served model per launch (ticket 1630).

Fixtures are synthetic rows shaped like what the runtimes record; none is copied from a real transcript.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("launch_model_probe_under_test", SCRIPTS / "launch_model_probe.py")
lmp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lmp)


def lines(*rows):
    return [json.dumps(r) for r in rows]


def claude_main(requested, agent_id="a1", resolved=None):
    inp = {"description": "d", "prompt": "p", "subagent_type": "coder"}
    if requested:
        inp["model"] = requested
    result = {"agentId": agent_id, "status": "completed"}
    if resolved:
        result["resolvedModel"] = resolved
    return lines(
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "tu1", "name": "Agent", "input": inp}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "tu1"}]}, "toolUseResult": result},
        # a Skill call carries an agentId too and is not a launch
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "tu2", "name": "Skill", "input": {"skill": "x"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "tu2"}]}, "toolUseResult": {"agentId": "s1"}},
    )


def claude_child(*models):
    return lines(*({"type": "assistant", "message": {"id": f"m{i}", "model": m}} for i, m in enumerate(models)))


def test_claude_match_by_alias():
    out = lmp.probe_claude(claude_main("sonnet"), "s.jsonl", lambda aid: claude_child("claude-sonnet-5-5"))
    assert [(r.status, r.requested, r.served) for r in out] == [("match", "sonnet", ["claude-sonnet-5-5"])]
    assert out[0].anchor == ("s.jsonl", "tu1")


def test_claude_mismatch_flagged_positive_control():
    out = lmp.probe_claude(claude_main("sonnet"), "s.jsonl", lambda aid: claude_child("claude-opus-5-5"))
    assert [r.status for r in out] == ["mismatch"]


def test_claude_requested_none_reported_with_served():
    out = lmp.probe_claude(claude_main(None), "s.jsonl", lambda aid: claude_child("claude-opus-5-5"))
    assert [(r.status, r.served) for r in out] == [("requested-none", ["claude-opus-5-5"])]


def test_claude_falls_back_to_resolved_model_then_unobserved():
    out = lmp.probe_claude(claude_main("opus", resolved="claude-opus-5-5"), "s.jsonl", lambda aid: None)
    assert [r.status for r in out] == ["match"]
    out = lmp.probe_claude(claude_main("opus"), "s.jsonl", lambda aid: None)
    assert [(r.status, r.served) for r in out] == [("served-unobserved", [])]


def test_claude_synthetic_turns_ignored():
    out = lmp.probe_claude(claude_main("opus"), "s.jsonl", lambda aid: claude_child("<synthetic>", "claude-opus-5-5"))
    assert [r.status for r in out] == ["match"]


def codex_parent(model_arg):
    args = {"task_name": "w", "message": "m"}
    if model_arg:
        args["model"] = model_arg
    return lines(
        {"type": "session_meta", "payload": {"id": "P"}},
        {"type": "response_item", "payload": {"type": "function_call", "name": "spawn_agent", "call_id": "c1",
                                              "arguments": json.dumps(args)}},
        {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1",
                                              "output": json.dumps({"task_name": "/root/w"})}},
    )


CODEX_CHILDREN = {("P", "/root/w"): ["gpt-6-luna"]}


def test_codex_mismatch_match_and_none():
    assert [r.status for r in lmp.probe_codex(codex_parent("gpt-6-sol"), "c.jsonl", CODEX_CHILDREN)] == ["mismatch"]
    assert [r.status for r in lmp.probe_codex(codex_parent("gpt-6-luna"), "c.jsonl", CODEX_CHILDREN)] == ["match"]
    assert [r.status for r in lmp.probe_codex(codex_parent(None), "c.jsonl", CODEX_CHILDREN)] == ["requested-none"]


def test_codex_child_index_reads_meta_and_turn_context():
    child = lines({"type": "session_meta", "payload": {"id": "K", "parent_thread_id": "P", "agent_path": "/root/w"}},
                  {"type": "turn_context", "payload": {"model": "gpt-6-luna"}},
                  {"type": "turn_context", "payload": {"model": "gpt-6-luna"}})
    assert lmp.codex_child_entry(child) == (("P", "/root/w"), ["gpt-6-luna"])
    assert lmp.codex_child_entry(codex_parent(None)) is None


def pi_rows(requested, served="padme/qwen3.8-flash"):
    args = {"agent": "code-reviewer", "task": "t"}
    if requested:
        args["model"] = requested
    return lines(
        {"type": "message", "message": {"role": "assistant", "content": [
            {"type": "toolCall", "id": "k1", "name": "subagent", "arguments": args}]}},
        {"type": "message", "message": {"role": "toolResult", "toolCallId": "k1", "toolName": "subagent",
                                        "details": {"results": [{"agent": "code-reviewer", "model": served}]}}},
    )


def test_pi_statuses_strip_provider():
    assert [r.status for r in lmp.probe_pi(pi_rows("qwen3.8-flash"), "p.jsonl")] == ["match"]
    assert [r.status for r in lmp.probe_pi(pi_rows("qwen3.8-27b"), "p.jsonl")] == ["mismatch"]
    out = lmp.probe_pi(pi_rows(None), "p.jsonl")
    assert [(r.status, r.served) for r in out] == [("requested-none", ["padme/qwen3.8-flash"])]


def test_malformed_lines_skipped():
    assert lmp.probe_pi(["{not json", *pi_rows("qwen3.8-flash")], "p.jsonl")[0].status == "match"


def test_report_names_unread_runtimes_and_flags(tmp_path):
    claude = tmp_path / "claude" / "proj"
    claude.mkdir(parents=True)
    (claude / "s.jsonl").write_text("\n".join(claude_main("sonnet")))
    sub = claude / "s" / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-a1.jsonl").write_text("\n".join(claude_child("claude-opus-5-5")))
    text, rows = lmp.run(tmp_path / "claude", tmp_path / "no-codex", tmp_path / "no-pi", days=None)
    assert [r.status for r in rows] == ["mismatch"]
    assert "read: claude" in text and "unread: codex (no directory), pi (no directory)" in text
    assert "mismatch" in text and "s.jsonl" in text


def pi_reply(provider="padme", api="openai-completions", **over):
    message = {"role": "assistant", "provider": provider, "api": api, "model": "asked", "responseId": "r-1",
               "stopReason": "stop", **over}
    return {"type": "message", "message": message}


@pytest.mark.parametrize("rows, served", [
    ([pi_reply()], ["padme/asked"]),
    ([pi_reply("anthropic", "anthropic-messages")], ["anthropic/asked"]),
    # a swap is reported beside the requested model, never hidden by the replies before it
    ([pi_reply("anthropic", "anthropic-messages"),
      pi_reply("anthropic", "anthropic-messages", responseModel="fallback")], ["anthropic/asked", "anthropic/fallback"]),
    # an unfinished reply proves nothing and spoils nothing
    ([pi_reply(responseId=None, stopReason="error"), pi_reply()], ["padme/asked"]),
    ([pi_reply(stopReason="aborted")], []),
    ([pi_reply(responseId=None)], []),
    # Pi's silence is evidence only where the server is known to name its model
    ([pi_reply("dashscope")], []),
    ([pi_reply("anthropic", "openai-completions")], []),
    ([pi_reply(), pi_reply("dashscope")], []),
])
def test_pi_silence_is_a_served_model_only_for_a_completed_reply_of_a_known_server(tmp_path, rows, served):
    path = tmp_path / "pi.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert lmp.transcript_served("pi", path) == served
