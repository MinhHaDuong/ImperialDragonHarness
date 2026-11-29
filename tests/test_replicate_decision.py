"""Consultation eligibility is distinct from scientific authority."""
import copy
import hashlib
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/replicate_decision.py"


def evaluate(snapshot, root, now):
    spec = importlib.util.spec_from_file_location("replicate_decision", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.evaluate(snapshot, root, now)


@pytest.fixture
def record(tmp_path):
    plan = tmp_path / "robustness/plan.md"
    plan.parent.mkdir()
    plan.write_text("Exact plan and source-bearing delegation transcription.\n")
    digest = hashlib.sha256(plan.read_bytes()).hexdigest()
    return tmp_path, {
        "state": "ON", "record_path": "robustness/plan.md", "record_sha256": digest,
        "plan_path": "robustness/plan.md", "plan_sha256": digest,
        "question": {"id": "scope-1", "kind": "rerun_scope", "asked_at": 1000,
                     "plan_sha256": digest, "text": "Which execution scope?"},
        "grant": {"source": "author message 7", "date": "2026-11-29", "campaign": "trial",
                  "decision_maker": "local selected role", "selection_rule": "author named",
                  "perimeter": "rerun scope and challenge plan", "limits": "one plan",
                  "decision_rule": "reasoned decision", "conditions": "no unresolved conditions",
                  "end_condition": "campaign end", "starts_at": 900, "expires_at": 2000,
                  "revocation_source": "source conversation checked", "revoked": False},
        "route": {"available": True, "requested_role": "local selected role",
                  "evidence": "current runtime route verified"},
    }


@pytest.mark.parametrize("elapsed,action", [(299, "WAIT"), (300, "CONSULT")])
def test_threshold(record, elapsed, action):
    root, snapshot = record
    assert evaluate(snapshot, root, 1000 + elapsed)["action"] == action


@pytest.mark.parametrize("state,action", [("OFF", "HUMAN_STOP"), ("UNSPECIFIED", "ASK_EARLY")])
def test_startup(record, state, action):
    root, snapshot = record
    snapshot["state"] = state
    assert evaluate(snapshot, root, 1300)["action"] == action


@pytest.mark.parametrize("damage", ["source", "limits", "decision_maker", "selection_rule",
                                   "duration", "revoked", "route", "record", "plan",
                                   "question_binding", "missing_file", "future_question"])
def test_refuses_incomplete_stale_or_unavailable(record, damage):
    root, snapshot = record
    if damage in {"source", "limits", "decision_maker", "selection_rule"}:
        snapshot["grant"].pop(damage)
    elif damage == "duration":
        snapshot["grant"].pop("expires_at")
    elif damage == "revoked":
        snapshot["grant"]["revoked"] = True
    elif damage == "route":
        snapshot["route"]["available"] = False
    elif damage in {"record", "plan"}:
        snapshot[f"{damage}_sha256"] = "0" * 64
    elif damage == "question_binding":
        snapshot["question"]["plan_sha256"] = "0" * 64
    elif damage == "missing_file":
        (root / snapshot["record_path"]).unlink()
    else:
        snapshot["question"]["asked_at"] = 1400
    assert evaluate(snapshot, root, 1300)["action"] == "HUMAN_STOP"


@pytest.mark.parametrize("kind", ["merge", "outward", "spending", "batch_freeze", "unknown"])
def test_excluded_actions(record, kind):
    root, snapshot = record
    snapshot["question"]["kind"] = kind
    assert evaluate(snapshot, root, 1300)["action"] == "HUMAN_STOP"


def test_author_answer_precedes_threshold_and_invalid_grant(record):
    root, snapshot = record
    snapshot["grant"]["revoked"] = True
    snapshot["author_answer"] = {"source": "message 8", "received_at": 1299,
                                 "question_id": "scope-1", "text": "Wait."}
    assert evaluate(snapshot, root, 1299)["action"] == "AUTHOR_ANSWER"
    snapshot["author_answer"]["question_id"] = "different question"
    assert evaluate(snapshot, root, 1300)["action"] == "HUMAN_STOP"


def test_fresh_recheck_after_eligible_snapshot(record):
    root, snapshot = record
    assert evaluate(copy.deepcopy(snapshot), root, 1300)["action"] == "CONSULT"
    assert evaluate(snapshot, root, 2000)["action"] == "HUMAN_STOP"
    (root / snapshot["plan_path"]).write_text("Amended plan\n")
    assert evaluate(snapshot, root, 1301)["action"] == "HUMAN_STOP"


def test_scope_uses_real_scope_input_without_challenge_plan(record):
    root, snapshot = record
    scope = root / "README.md"
    scope.write_text("Proposed rerun scope: main result or whole paper.\n")
    digest = hashlib.sha256(scope.read_bytes()).hexdigest()
    snapshot["plan_path"] = "README.md"
    snapshot["plan_sha256"] = digest
    snapshot["question"]["plan_sha256"] = digest
    assert evaluate(snapshot, root, 1300)["action"] == "CONSULT"


@pytest.mark.parametrize("path", ["../outside.md", "/absolute/plan.md"])
def test_rejects_paths_outside_project(record, path):
    root, snapshot = record
    snapshot["plan_path"] = path
    assert evaluate(snapshot, root, 1300)["action"] == "HUMAN_STOP"
