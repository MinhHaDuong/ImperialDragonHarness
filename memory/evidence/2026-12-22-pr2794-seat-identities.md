# Seat identities — PR 2794 gaze review (rv-20261222-pr-2794-c431)

Durable evidence for the review-attribution record of PR 2794
(merged 2026-12-22, merge commit 9c3305dff). The seat's model was `not
observed` in the generated seat line because the headless CLI did not
self-report an id; the identity below comes from the launch record and the
launcher-set header, per the seat protocol ("set from the pin, never from
the CLI's self-report").

## Attempt history

- First pass (run gz-20261222T214332201Z-3720): seat `correctness` launched
  on the padme door, model pin `padme/qwen3.8-flash-next-iq3_s:medium`,
  cap 240 s; timed out, no report. Pass result: ESCALATE (missing seat).
  Cross-family doors were refused before that: codex/OpenAI and the albert
  provider, both for lack of `cross_family_spend` consent
  (/home/haduong/.config/harness/gaze-seats.json unset).
- Re-run (run gz-20261222T220105255Z-5c1c): same pin, cap raised to 480 s;
  reported in 320 s, verdict concerns (nothing blocking). Pass result:
  REVIEWED.

## Observed identities

Seat report first line, as filed by the launcher (read from the review
worktree before its removal):

worker: model=padme/qwen3.8-flash-next-iq3_s:medium · family=qwen · runtime=pi · door=headless

Generated seat line on notes (gaze_close.py output, both passes):

seat: correctness · runtime=pi · family=unconfirmed · route=padme/qwen3.8-flash-next-iq3_s · model=not observed · status: ran

The launcher sets the `worker:` header from the plan pin at launch; the
`model=not observed` field reflects the absent CLI self-report. The served
model id is `qwen3.8-flash-next-iq3_s` on the `padme` provider (doudou's Pi
catalogue), thinking level medium.

Writer: this session (pi, session 01a29fa7-2b88-74b3-adaa-5ea74300caf6),
model `padme/qwen4-35b-a3b-nvfp4` — implementer and gaze controller.