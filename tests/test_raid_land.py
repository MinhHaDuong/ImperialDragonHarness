"""Ticket 1255: raid_land.py lands one request by /merge's recipe, behind a stubbed forge."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

from child_env import child_env

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("raid_land", SCRIPTS / "raid_land.py")
assert spec and spec.loader
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)
REAL_SYNC = rl.sync


def sh(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                          text=True, env=child_env()).stdout.strip()


class StubForge:
    def __init__(self, head, body="", readback=None, armed=False, state="OPEN"):
        self.head, self.body, self.armed, self.state = head, body, armed, state
        self.readback = readback if readback is not None else f"MERGED {head} -"
        self.calls = []
        self.blocking = []

    def resolve(self, pr):
        return {"id": pr, "state": self.state, "draft": False, "branch": "feat", "base": "main",
                "head": self.head, "body": self.body}

    def ready(self, pr): self.calls.append("ready")

    def auto_merge_armed(self, pr): return self.armed

    def disarm(self, pr): self.calls.append("disarm")

    def merge(self, pr, head, auto): self.calls.append(("merge", head, auto))

    def read_back(self, pr):
        self.reads = getattr(self, "reads", 0) + 1
        return self.readback

    def comment(self, pr, body): self.calls.append("comment")

    def review_state(self, pr):
        if isinstance(self.blocking, Exception):
            raise self.blocking
        return self.blocking


@pytest.fixture
def repo(tmp_path, monkeypatch):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    sh(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    sh(tmp_path, "clone", "-q", str(origin), str(work))
    sh(work, "config", "user.email", "t@example.org")
    sh(work, "config", "user.name", "t")
    (work / "a.txt").write_text("a\n")
    sh(work, "add", "a.txt")
    sh(work, "commit", "-qm", "base")
    sh(work, "push", "-q", "origin", "HEAD:main")
    sh(work, "switch", "-qc", "feat")
    (work / "b.txt").write_text("b\n")
    sh(work, "add", "b.txt")
    sh(work, "commit", "-qm", "feat")
    sh(work, "push", "-q", "origin", "feat")
    monkeypatch.setattr(rl, "sync", lambda primary, base: (True, ["sync-local-main: main fast-forwarded"]))
    return work


def head(repo):
    return sh(repo, "rev-parse", "HEAD")


def land(repo, forge, ruled, **kw):
    out = []
    kw.setdefault("ruled_claims", [])
    code = rl.land(forge, "7", ruled, "main", repo, out=out.append, **kw)
    return code, out


def merged_calls(forge):
    return [c for c in forge.calls if isinstance(c, tuple)]


def test_head_not_the_ruled_tip_refuses_and_never_merges(repo):
    forge = StubForge(head(repo))
    with pytest.raises(rl.Refusal, match="ruled tip"):
        land(repo, forge, "0" * 40)
    assert merged_calls(forge) == []


def test_second_stale_record_refuses(repo, monkeypatch):
    forge = StubForge(head(repo))
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 0 if a[0] == "enabled" else 2)
    with pytest.raises(rl.Refusal, match="stale twice"):
        land(repo, forge, head(repo))
    assert merged_calls(forge) == []


def test_moved_base_rerecords_once_then_merges_pinned(repo, monkeypatch):
    forge = StubForge(head(repo))
    seen = []
    checks = iter([2, 0])

    def gate(cwd, *a):
        seen.append(a[0])
        return 0 if a[0] in ("enabled", "run") else next(checks)

    monkeypatch.setattr(rl, "gate", gate)
    code, out = land(repo, forge, head(repo))
    assert code == 0 and seen == ["enabled", "check", "run", "check"]
    assert merged_calls(forge) == [("merge", head(repo), False)]


def test_armed_auto_merge_still_armed_refuses(repo, monkeypatch):
    forge = StubForge(head(repo), armed=True)
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 0)
    with pytest.raises(rl.Refusal, match="still armed"):
        land(repo, forge, head(repo))
    assert "disarm" in forge.calls and merged_calls(forge) == []


@pytest.mark.parametrize("back", [None, "MERGED " + "f" * 40 + " -", "CLOSED x -"])
def test_bad_read_back_refuses_and_merges_once(repo, back):
    forge = StubForge(head(repo), readback=back if back else None)
    if back is None:
        forge.readback = None
    with pytest.raises(rl.Refusal):
        land(repo, forge, head(repo))
    assert len(merged_calls(forge)) == 1


def test_happy_path_prints_one_row_and_syncs(repo):
    forge = StubForge(head(repo))
    code, out = land(repo, forge, head(repo))
    rows = [line.split() for line in out if " merge " in line]
    assert code == 0 and len(rows) == 1 and rows[0][:2] == ["7", "merge"]
    assert int(rows[0][3]) >= int(rows[0][2])
    assert merged_calls(forge) == [("merge", head(repo), True)]
    assert out[-1].startswith("sync-local-main")


AUTO_DISABLED = "GraphQL: Auto merge is not allowed for this repository (enablePullRequestAutoMerge)"


def gh_merge_stub(forge, monkeypatch, errors):
    """Exercise the real GitHub merge adapter inside the controlled lander fixture."""
    calls = []
    replies = iter(errors)

    def gh(*args):
        calls.append(list(args))
        error = next(replies)
        return subprocess.CompletedProcess(args, bool(error), "", error)

    monkeypatch.setattr(forge, "_gh", gh, raising=False)
    monkeypatch.setattr(forge, "merge", lambda pr, h, auto: rl.forge.GhForge.merge(forge, pr, h, auto))
    return calls


def test_ungated_auto_disabled_merges_directly_at_same_head_and_reads_back(repo, monkeypatch):
    forge = StubForge(head(repo))
    calls = gh_merge_stub(forge, monkeypatch, [AUTO_DISABLED, ""])
    code, _ = land(repo, forge, head(repo))
    assert code == 0 and forge.reads == 1
    assert calls == [
        ["pr", "merge", "7", "--merge", "--match-head-commit", head(repo), "--auto"],
        ["pr", "merge", "7", "--merge", "--match-head-commit", head(repo)],
    ]


@pytest.mark.parametrize("gated", [False, True])
def test_gh_landing_preserves_auto_and_gated_direct_routes(repo, monkeypatch, gated):
    forge = StubForge(head(repo))
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 0 if gated else 1)
    calls = gh_merge_stub(forge, monkeypatch, [""])
    code, _ = land(repo, forge, head(repo))
    assert code == 0
    assert calls == [["pr", "merge", "7", "--merge", "--match-head-commit", head(repo)]
                     + ([] if gated else ["--auto"])]


@pytest.mark.parametrize("error", ["not mergeable", "permission denied", "Auto merge is not allowed",
                                   "GraphQL: Pull request is in clean status (enablePullRequestAutoMerge)"])
def test_other_auto_refusals_never_retry(repo, monkeypatch, error):
    forge = StubForge(head(repo), readback=f"OPEN {head(repo)} -")
    calls = gh_merge_stub(forge, monkeypatch, [error])
    with pytest.raises(rl.Refusal, match="still open"):
        land(repo, forge, head(repo))
    assert len(calls) == 1


@pytest.mark.parametrize("back", [None, "OPEN " + "b" * 40 + " -", "MERGED " + "b" * 40 + " -"])
def test_auto_disabled_direct_success_requires_matching_merged_readback(repo, monkeypatch, back):
    forge = StubForge(head(repo))
    forge.readback = back
    calls = gh_merge_stub(forge, monkeypatch, [AUTO_DISABLED, ""])
    with pytest.raises(rl.PostMerge):
        land(repo, forge, head(repo))
    assert len(calls) == 2 and forge.reads == 1


def test_auto_disabled_direct_retry_refuses_moved_head_without_third_attempt(repo, monkeypatch):
    forge = StubForge(head(repo), readback=f"OPEN {'b' * 40} -")
    calls = gh_merge_stub(forge, monkeypatch, [AUTO_DISABLED, "head commit does not match"])
    with pytest.raises(rl.PostMerge):
        land(repo, forge, head(repo))
    assert len(calls) == 2
    assert all(call[call.index("--match-head-commit") + 1] == head(repo) for call in calls)


def test_unsynced_main_exits_4_without_remerge(repo, monkeypatch):
    monkeypatch.setattr(rl, "sync", lambda p, b: (False, ["sync-local-main: local main diverged — left untouched"]))
    forge = StubForge(head(repo))
    code, out = land(repo, forge, head(repo))
    assert code == rl.UNSYNCED and len(merged_calls(forge)) == 1


def test_close_claims_ignore_fences_and_refs():
    body = "**Ticket:** tickets/0123-x.erg\nTicket-ref: tickets/0999-y.erg\n```\nTicket: tickets/0555-z.erg\n```\nTicket: none\n"
    assert rl.close_claims(body) == ["0123"]
    with pytest.raises(rl.Refusal):
        rl.close_claims("Ticket: 0123\n")


def test_body_claims_differing_from_ruled_set_refuse(repo):
    forge = StubForge(head(repo), body="**Ticket:** tickets/0123-x.erg\n")
    with pytest.raises(rl.Refusal, match="close claims"):
        land(repo, forge, head(repo), ruled_claims=["0999"])
    assert merged_calls(forge) == []


def test_body_edited_between_reads_refuses(repo):
    forge = StubForge(head(repo))
    reads = [""]
    orig = forge.resolve

    def resolve(pr):
        info = orig(pr)
        info["body"] = "".join(reads)
        reads[:] = ["**Ticket:** tickets/0123-x.erg\n"]
        return info

    forge.resolve = resolve
    with pytest.raises(rl.Refusal, match="close claims"):
        land(repo, forge, head(repo))
    assert merged_calls(forge) == []


def test_dash_ruled_head_still_requires_bookkeeping_tier(repo, monkeypatch):
    forge = StubForge(head(repo))
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 1 if a[0] == "tier" else 0)
    with pytest.raises(rl.Refusal, match="not bookkeeping"):
        land(repo, forge, "-")
    assert merged_calls(forge) == []


def test_attribution_warning_surfaced_never_refuses(repo, monkeypatch):
    monkeypatch.setattr(rl, "attribution", lambda cwd, unit, body: ("missing", None))
    forge = StubForge(head(repo))
    code, out = land(repo, forge, head(repo))
    assert code == 0 and any("attribution: missing" in line for line in out)


# --- ticket 1307: the block lives on notes; landing renders it into the body before the merge ---

WRITER = ("writer: step=execute · runtime=claude-code · model=anthropic/claude-opus-5-5 · effort=not-stated"
          " · route=opus · independence=not-stated")
REVIEWER = ("reviewer: step=review · seat=a · runtime=codex · model=openai/gpt-6-luna · effort=not-stated"
            " · route=headless · independence=not-stated · status: ran")


def gazed(repo):
    import review_notes as rn
    rid = rl.attribution_record.record_writer(str(repo), WRITER, "pr:7", branch="feat")
    rn.add(str(repo), "answer", rid, {"run_id": "gz-1", "result": "REVIEWED", "seats": "panel",
                                      "coverage": {"scope": "full"}, "attribution": [REVIEWER], "text": "x"})
    return rid


class RenderForge(StubForge):
    def __init__(self, head, body, fail=False):
        super().__init__(head, body=body)
        self.fail = fail

    def append_body_line(self, pr, line, edit=None):
        self.calls.append("render")
        if self.fail:
            raise rl.forge.ForgeRefusal("PR #7 body lost the appended line twice")
        self.body = edit(self.body)


def test_forge_landing_renders_the_notes_block_right_before_the_merge(repo):
    gazed(repo)
    body = "Summary\n\n**Ticket:** none\n"
    forge = RenderForge(head(repo), body)
    code, out = land(repo, forge, head(repo))
    assert code == 0, out
    assert "attribution: ok" in out
    names = [c if isinstance(c, str) else c[0] for c in forge.calls]
    assert names.index("render") == names.index("merge") - 1
    record = rl.attribution_record.parse_pr_body(forge.body)
    assert record["pr"] == 7 and record["reviewers"][0]["seat"] == "a"
    assert forge.body.startswith(body)


def test_forge_landing_with_no_writer_records_one_and_prints_no_invalid(repo, monkeypatch):
    """Ticket 1380: an interactive session's review has gaze answers and no writer entry."""
    import review_notes as rn
    monkeypatch.setenv("IDH_SESSION_RUNTIME", "claude-code")
    monkeypatch.setenv("IDH_SESSION_MODEL", "claude-opus-5-5")
    rid = rn.open_review(str(repo), "feat", "origin/main", unit="pr:7", remote="")
    rn.add(str(repo), "answer", rid, {"run_id": "gz-1", "result": "REVIEWED", "seats": "panel",
                                      "coverage": {"scope": "full"}, "attribution": [REVIEWER], "text": "x"})
    forge = RenderForge(head(repo), "Summary\n")
    code, out = land(repo, forge, head(repo))
    assert code == 0, out
    assert not any("invalid" in line or "not derivable" in line for line in out), out
    record = rl.attribution_record.parse_pr_body(forge.body)
    assert record["writer"]["model"] == "anthropic/claude-opus-5-5" and record["reviewers"][0]["seat"] == "a"


def test_failed_render_is_a_warning_and_the_merge_goes_on(repo):
    gazed(repo)
    forge = RenderForge(head(repo), "Summary\n", fail=True)
    code, out = land(repo, forge, head(repo))
    assert code == 0 and merged_calls(forge)
    assert any(line.startswith("attribution: render failed") for line in out)


def test_pre_switch_request_falls_back_to_its_body_and_is_not_rendered(repo):
    body = ("```attribution\nkind: review-attribution\npr: 7 · merged pending · project: x\n"
            f"{WRITER}\n{REVIEWER}\n```\n")
    forge = RenderForge(head(repo), body)
    code, out = land(repo, forge, head(repo))
    assert code == 0, out
    assert any(line.startswith("attribution: ok (PR body") for line in out)
    assert "render" not in forge.calls and forge.body == body


def test_duration_comment_posted_after_merge(repo):
    forge = StubForge(head(repo))
    forge.comment = lambda pr, body: forge.calls.append(("comment", body))
    land(repo, forge, head(repo))
    comments = [c for c in forge.calls if c[0] == "comment"]
    assert len(comments) == 1 and f"merge {head(repo)}: duration: " in comments[0][1]


def test_a_gated_landing_prints_the_wake_arm_line_for_the_new_tip(repo, monkeypatch):
    """Ticket 1543: the lander arms a wait on the after-merge record of the tip it produced."""
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 0)
    code, out = land(repo, StubForge(head(repo)), head(repo))
    assert code == 0, out
    tip = sh(repo, "rev-parse", "refs/heads/main")
    (line,) = [x for x in out if f"wait-after --tip {tip}" in x]
    assert "wake arm --after 0 --cmd" in line


def test_no_wake_arm_line_when_the_after_merge_runner_is_off(repo, monkeypatch):
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 0)
    sh(repo, "config", "idh.afterMerge", "off")
    code, out = land(repo, StubForge(head(repo)), head(repo))
    assert code == 0 and not any("wait-after" in x for x in out), out


def test_an_ungated_landing_prints_no_wake_arm_line(repo):
    code, out = land(repo, StubForge(head(repo)), head(repo))
    assert not any("wait-after" in x for x in out)


def test_exception_after_merge_is_outcome_unknown_code_6(repo):
    forge = StubForge(head(repo))
    forge.read_back = lambda pr: (_ for _ in ()).throw(OSError("boom"))
    out = []
    code = rl.main_land(forge, "7", head(repo), [], "main", repo, out.append)
    assert code == rl.UNKNOWN and len(merged_calls(forge)) == 1
    assert any("outcome unknown" in line for line in out)
    assert any(line.startswith("read-back now: unreadable") for line in out)


def test_bad_read_back_is_code_6_not_1(repo):
    forge = StubForge(head(repo), readback="CLOSED x -")
    out = []
    assert rl.main_land(forge, "7", head(repo), [], "main", repo, out.append) == rl.UNKNOWN
    assert forge.reads == 2 and "read-back now: CLOSED x -" in out


def test_missing_sync_script_after_merge_is_code_4(repo, monkeypatch):
    monkeypatch.setattr(rl, "sync", REAL_SYNC)
    monkeypatch.setattr(rl, "SYNC", Path("/nonexistent/sync.sh"))
    forge = StubForge(head(repo))
    code, out = land(repo, forge, head(repo))
    assert code == rl.UNSYNCED


@pytest.mark.parametrize("stdout,rc,want", [
    ("sync-local-main: main fast-forwarded at /x (a -> b)\n", 0, True),
    ("sync-local-main: main updated by ref a -> b\n", 0, True),
    ("", 0, False),
    ("something odd\n", 0, False),
    ("sync-local-main: main fast-forwarded at /x (a -> b)\n", 2, False),
])
def test_sync_result_needs_known_success_line(tmp_path, monkeypatch, stdout, rc, want):
    script = tmp_path / "s.sh"
    script.write_text(f"#!/bin/sh\nprintf '%s' '{stdout}'\nexit {rc}\n".replace("\\n", "\n"))
    script.chmod(0o755)
    monkeypatch.setattr(rl, "SYNC", script)
    assert REAL_SYNC(tmp_path, "main")[0] is want


def refused_merge(forge):
    def merge(pr, h, auto):
        forge.calls.append(("merge", h, auto))
        raise rl.forge.MergeRefused("head moved")
    forge.merge = merge


def test_forge_refused_merge_with_open_read_back_at_same_head_is_definite_refusal(repo):
    forge = StubForge(head(repo), readback=f"OPEN {head(repo)} -")
    refused_merge(forge)
    out = []
    assert rl.main_land(forge, "7", head(repo), [], "main", repo, out.append) == rl.REFUSED
    assert not any("outcome unknown" in line for line in out)


def test_forge_refused_merge_with_other_read_back_stays_unknown(repo):
    forge = StubForge(head(repo), readback="MERGED " + "f" * 40 + " -")
    refused_merge(forge)
    assert rl.main_land(forge, "7", head(repo), [], "main", repo, [].append) == rl.UNKNOWN


def test_usage_line_names_ruled_claims():
    assert "--ruled-claims" in rl.__doc__.splitlines()[2]


def test_create_returns_the_request_number_and_refuses_without_one(monkeypatch):
    """Ticket 1251: GhForge.create, the red ticket's request, parsed from gh's URL; gh itself is stubbed."""
    forge = rl.forge.GhForge()
    seen = []

    def fake(*args, stdin=None, out="https://github.com/o/r/pull/42\n", code=0):
        seen.append(args)
        return subprocess.CompletedProcess(args, code, out, "")

    monkeypatch.setattr(forge, "_gh", fake)
    assert forge.create("red-abc", "main", "t", "b") == "42"
    assert seen[0][:6] == ("pr", "create", "--head", "red-abc", "--base", "main")
    monkeypatch.setattr(forge, "_gh", lambda *a: subprocess.CompletedProcess(a, 1, "", "denied"))
    with pytest.raises(rl.forge.ForgeRefusal):
        forge.create("red-abc", "main", "t", "b")


def test_adapter_refusal_before_the_merge_call_is_exit_1(repo):
    """The adapter's ForgeRefusal is not raid_land's Refusal: main_land maps both to REFUSED."""
    forge = StubForge(head(repo))

    def unreadable(pr):
        raise rl.forge.ForgeRefusal("cannot read request 7: gone")

    forge.resolve = unreadable
    assert rl.main_land(forge, "7", head(repo), [], "main", repo, [].append) == rl.REFUSED
    assert not issubclass(rl.forge.ForgeRefusal, rl.Refusal)
    assert not issubclass(rl.forge.MergeRefused, rl.Refusal)


def test_render_reads_the_block_again_after_the_notes_push(repo, monkeypatch):
    """Gaze finding on PR #1874: step 0 reads local notes; the push integrates the remote's
    entries first, so the render takes the block read after it, never the step-0 one."""
    import review_notes as rn
    rid = rl.attribution_record.record_writer(str(repo), WRITER, "pr:7", branch="feat")

    def push(cwd, branch):  # the remote's answer arrives with the landing refresh
        rn.add(str(repo), "answer", rid, {"run_id": "gz-9", "result": "REVIEWED", "seats": "panel",
                                          "coverage": {"scope": "full"}, "attribution": [REVIEWER],
                                          "text": "x"})
        return []

    monkeypatch.setattr(rl.review_notes, "push_for_landing", push)
    forge = RenderForge(head(repo), "Summary\n")
    code, out = land(repo, forge, head(repo))
    assert code == 0, out
    assert any(line.startswith("attribution: not derivable") for line in out)  # step 0: no reviewer yet
    assert "render" in forge.calls and REVIEWER in forge.body


def _ticket_branch(repo, extra=None):
    """On feat, add tickets/0042-x.erg (and `extra`, outside tickets/) in a new commit."""
    (repo / "tickets").mkdir(exist_ok=True)
    (repo / "tickets" / "0042-x.erg").write_text("Title: x\n")
    sh(repo, "add", "tickets")
    if extra:
        (repo / extra).write_text("c\n")
        sh(repo, "add", extra)
    sh(repo, "commit", "-qm", "file ticket")
    sh(repo, "push", "-qf", "origin", "feat")


def test_ticket_only_request_closing_its_own_new_ticket_refuses(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    _ticket_branch(repo)
    with pytest.raises(rl.Refusal, match="Ticket-ref"):
        rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_ticket_only_request_with_ticket_ref_passes(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    _ticket_branch(repo)
    rl.refuse_self_closing(repo, "origin/main", [])


def test_file_and_close_request_touching_code_passes(repo):
    _ticket_branch(repo, extra="fix.py")
    rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_ticket_only_request_closing_an_existing_ticket_passes(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    (repo / "tickets").mkdir()
    (repo / "tickets" / "0042-x.erg").write_text("Title: x\n")
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "ticket")
    sh(repo, "push", "-q", "origin", "HEAD:main")
    sh(repo, "fetch", "-q", "origin")
    (repo / "tickets" / "0042-x.erg").write_text("Title: x\nClosed: now\n")
    sh(repo, "commit", "-qam", "close")
    rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_land_refuses_self_closing_claim_before_any_merge(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    _ticket_branch(repo)
    forge = StubForge(head(repo), body="**Ticket:** tickets/0042-x.erg\n")
    with pytest.raises(rl.Refusal, match="not on"):
        land(repo, forge, "-", ruled_claims=["0042"])
    assert merged_calls(forge) == []


def test_unreadable_diff_refuses_instead_of_passing(repo):
    with pytest.raises(rl.Refusal, match="cannot read"):
        rl.refuse_self_closing(repo, "origin/nonexistent", ["0042"])


def test_archive_move_to_closed_passes(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    (repo / "tickets").mkdir()
    (repo / "tickets" / "0042-x.erg").write_text("Title: x\n")
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "ticket")
    sh(repo, "push", "-q", "origin", "HEAD:main")
    sh(repo, "fetch", "-q", "origin")
    (repo / "tickets" / "closed").mkdir()
    sh(repo, "mv", "tickets/0042-x.erg", "tickets/closed/0042-x.erg")
    sh(repo, "commit", "-qm", "archive")
    rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_delete_and_near_identical_add_is_still_a_filing(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    (repo / "tickets").mkdir()
    (repo / "tickets" / "0041-old.erg").write_text("Title: old ticket body\nline\nline\n")
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "ticket")
    sh(repo, "push", "-q", "origin", "HEAD:main")
    sh(repo, "fetch", "-q", "origin")
    sh(repo, "mv", "tickets/0041-old.erg", "tickets/0042-x.erg")
    sh(repo, "commit", "-qm", "rename to new id")
    with pytest.raises(rl.Refusal, match="not on"):
        rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_stale_base_is_fetched_before_the_guard_runs(repo, monkeypatch):
    """origin/main moves to carry a code file; land() must fetch (check_head) before judging."""
    sh(repo, "reset", "-q", "--hard", "origin/main")
    _ticket_branch(repo, extra="fix.py")
    sh(repo, "update-ref", "refs/remotes/origin/main", "HEAD")  # stale: already ahead, the diff would read empty
    # land via a stale tracking ref: the fetch in check_head restores origin/main, the guard sees a clean base.
    monkeypatch.setattr(rl, "gate", lambda cwd, *a: 1 if a[0] == "enabled" else 0)
    forge = StubForge(head(repo), body="**Ticket:** tickets/0042-x.erg\n")
    calls = []
    real = rl.refuse_self_closing
    monkey = pytest.MonkeyPatch()
    monkey.setattr(rl, "refuse_self_closing", lambda cwd, b, ids: (calls.append(sh(cwd, "rev-parse", b)), real(cwd, b, ids)))
    try:
        land(repo, forge, head(repo), ruled_claims=["0042"])
    except (rl.Refusal, OSError):  # past the guard, close_tickets has no erg here
        pass
    finally:
        monkey.undo()
    assert calls and calls[0] == sh(repo, "rev-parse", "origin/main")
    assert calls[0] != sh(repo, "rev-parse", "HEAD")  # the fetch ran before the guard


def test_accented_ticket_filename_is_still_a_filing(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    (repo / "tickets").mkdir()
    (repo / "tickets" / "0042-né.erg").write_text("Title: x\n")
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "file ticket")
    with pytest.raises(rl.Refusal, match="not on"):
        rl.refuse_self_closing(repo, "origin/main", ["0042"])


def test_space_in_a_tickets_filename_keeps_the_request_ticket_only(repo):
    sh(repo, "reset", "-q", "--hard", "origin/main")
    (repo / "tickets").mkdir()
    (repo / "tickets" / "0042-x.erg").write_text("Title: x\n")
    (repo / "tickets" / "review notes.md").write_text("n\n")
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "file ticket and notes")
    with pytest.raises(rl.Refusal, match="not on"):
        rl.refuse_self_closing(repo, "origin/main", ["0042"])


# PR 2777 and the receiver's record format on 1674.
FILING = "2026-12-21T09:47Z reviewer filed from arena tickets/1245 (host padme, 2026-12-21)"
REVIEW = """
## Receiver review (harness, 2026-12-18)

1. **Facts against framing.** Reproduced.
2. **Duplicates.** None open.
3. **Ownership.** Harness.
4. **Standing rulings.** Consistent with workflow.

**Disposition: option 1, refined.** Accept for triage.
"""


def filing(log):
    return f"%erg 0.1\nTitle: request\n\n--- log ---\n{log}\n\n--- body ---\nProposal.\n"


def publish(repo):
    sh(repo, "add", "tickets")
    sh(repo, "commit", "-qm", "receipt")
    sh(repo, "push", "-q", "origin", "feat")


@pytest.mark.integration
def test_receiver_review_before_any_close(repo, monkeypatch):
    (repo / "tickets").mkdir()
    first, second = [repo / f"tickets/{i}-x.erg" for i in (1676, 1677)]
    for path in first, second:
        path.write_text(filing(FILING))
    closures = []
    monkeypatch.setattr(rl, "close_tickets", lambda *args: closures.append(args))
    for reviewed in (0, 1, 2):
        publish(repo)
        forge = StubForge(head(repo), "Receiver review complete. Both accepted.")
        if reviewed == 2:
            assert land(repo, forge, head(repo))[0] == 0
            assert merged_calls(forge)
            break
        with pytest.raises(rl.Refusal, match="Receiver review") as error:
            land(repo, forge, head(repo))
        assert ("1676" in str(error.value)) == (reviewed == 0)
        assert "1677" in str(error.value) and "Disposition" in str(error.value)
        assert not closures and not merged_calls(forge)
        (first, second)[reviewed].write_text(filing(FILING) + REVIEW)


@pytest.mark.integration
def test_receiver_review_only_for_fresh_requests(repo):
    (repo / "tickets/closed").mkdir(parents=True)
    path = repo / "tickets/1614-x.erg"
    path.write_text(filing(FILING) + REVIEW)
    publish(repo)
    sh(repo, "push", "origin", "HEAD:main")
    archived = path.rename(path.parent / "closed" / path.name)
    report = "2026-11-29T23:51Z reviewer replicator filed from replicator 0010: final return, 0010 closed"
    archived.write_text(filing(FILING + "\n" + report) + REVIEW)
    (repo / "tickets/1615-y.erg").write_text(filing("2026-11-30T12:23Z local created") + FILING)
    publish(repo)
    assert land(repo, StubForge(head(repo)), head(repo))[0] == 0
    more = FILING.replace("reviewer filed", "Minh Ha-Duong note filed") + " further evidence"
    for record in (REVIEW, REVIEW.split("**Disposition")[0], REVIEW.replace("Ownership", "Other")):
        archived.write_text(filing(FILING + "\n" + report + "\n" + more) + record)
        publish(repo)
        with pytest.raises(rl.Refusal, match="1614"):
            land(repo, StubForge(head(repo)), head(repo))
