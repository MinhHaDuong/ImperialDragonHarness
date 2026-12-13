"""Lair step 12 suggests a smelt, it never runs one (ticket 0910).

Step 12 counts journal experiences not yet covered by an accepted report in
``memory/smelts/`` and, at five or more, suggests ``/smelt`` in the final
summary. Its negative semantics are the deliverable: no question, no waiting
for a response, no invocation, no timer — smelt is a separate invocation by
the author. These tests pin those negatives against drift of the skill text,
in the pattern of ``tests/test_lair_state_via_pr.py`` (string-match ratchet
on the skill text; not a grep for the string '5').

The residue method: a prohibition is deleted only with its own scope — from
the marker to the next sentence or clause boundary — so a forbidden verb
sharing a sentence with a hedge ("Ask the user whether to run smelt, no more
than once.") still fails the ratchet. Dropping whole sentences on a marker
would let that phrasing through, and bare-substring markers would let
unrelated words ("piano", "know") shield a sentence, so the markers are
word-boundary anchored.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

LAIR_SKILL = (REPO / "skills" / "lair" / "SKILL.md").read_text()

STEP_12_HEADING = "**Suggest a smelt in the conclusion when relevant.**"

# A prohibition deletes only its own scope: the marker plus the text up to the
# next sentence or clause boundary (. ; :). Word boundaries keep "piano" or
# "know" from matching the "no" marker.
PROHIBITION_SCOPE = re.compile(r"\b(?:do(?:es)? not|never|omit|no)\b[^.;:]*")

# The forbidden instruction vocabulary, named wider than the contract's own
# words: run/start/execute/spawn are invocations, prompt/confirm/answer are
# questions, poll/block are waiting, reminder/alarm/wakeup are timers — a
# rephrased regression must not slip through on a synonym.
QUESTION = re.compile(r"\bask\b|\bquestion|\bprompt\b|\bconfirm\b|\banswer")
WAITING = re.compile(r"\bwait|\bpoll\b|\bblock\b|\bpause\b")
LAUNCH = re.compile(r"\blaunch|\binvok|\brun|\bstart\b|\bexecut|\bspawn")
TIMER = re.compile(r"\btimer|\bsleep\b|\bcron|\bschedul|\bremind|\balarm\b|\bwakeup")


def step_12() -> str:
    """The smelt-suggestion step, up to any later step or heading."""
    step = LAIR_SKILL.split(STEP_12_HEADING, 1)[1]
    return re.split(r"\n(?=\d+\. |# )", step, maxsplit=1)[0]


def instruction_residue(text: str) -> str:
    """Lowercased text with each prohibition's scope deleted from it."""
    return PROHIBITION_SCOPE.sub(" ", text.lower())


def test_step_12_asks_no_question():
    assert not QUESTION.search(instruction_residue(step_12())), (
        "lair step 12 must not ask a question or prompt for confirmation — "
        "the smelt suggestion is informational, the session finishes "
        "without a response"
    )


def test_step_12_does_not_wait():
    assert not WAITING.search(instruction_residue(step_12())), (
        "lair step 12 must not wait, poll or block for a reply — lair "
        "completes all its work and finishes"
    )


def test_step_12_does_not_launch_smelt():
    assert not LAUNCH.search(instruction_residue(step_12())), (
        "lair step 12 must not launch, invoke, run, start or spawn smelt — "
        "a separate invocation by the author is the whole point of the "
        "suggestion"
    )


def test_step_12_has_no_timer():
    assert not TIMER.search(instruction_residue(step_12())), (
        "lair step 12 must not set or schedule anything — no timer, "
        "reminder, alarm or automatic invocation; the threshold check runs "
        "only inside a lair session"
    )


def test_step_12_keeps_threshold_and_suggestion_text():
    text = step_12()
    assert "5 or more new experiences" in text, (
        "lair step 12 must keep the hardcoded five-experience threshold in "
        "its own words — the suggestion appears only above it and the "
        "summary stays silent below"
    )
    assert "/smelt <project-repository>" in text, (
        "lair step 12 must keep the suggestion's `/smelt "
        "<project-repository>` quote — the author's separate invocation is "
        "the follow-up being suggested"
    )
    assert "final summary" in text, (
        "the suggestion belongs to lair's final summary — after all lair "
        "work, not mid-run"
    )


def test_step_12_counts_inline_from_report_ledgers():
    text = step_12()
    assert "blob" in text.lower(), (
        "lair step 12 must define the experience count inline, on the "
        "journal git blob ids compared against the accepted reports' "
        "ledgers — the data already lives in the reports"
    )
    assert "ledger" in text.lower()
    residue = instruction_residue(text)
    assert "scripts/" not in residue, (
        "the counting method must stay inline in the skill — no counting "
        "script or library (ticket 0910 antipattern)"
    )
    assert "config" not in residue, (
        "the threshold stays hardcoded in the skill text — no "
        "configuration knob (ticket 0910 antipattern)"
    )


def test_step_12_skips_attribution_records():
    """Ticket 1347: attribution records are telemetry, not experiences. A
    consumer project whose records still sit in the journal would otherwise be
    told to smelt forever, since smelt's input skips them and never covers them."""
    assert "review-attribution" in step_12(), (
        "lair step 12 must skip `*review-attribution-*` journal files, the "
        "same filter as smelt's input"
    )
