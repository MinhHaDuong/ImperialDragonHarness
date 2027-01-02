# Model history

A record of the rulings and provider readings that concern particular models.
No launch reads this file and no skill chooses from it: the choice lives in
`../grid.json` (rows, `unmeasured`, `clusters`), the doors in `../routes.json`,
the context ceilings in `../ceilings.json`. Add an entry here when a ruling
names a model; change the data in the same pass. Moved out of `../SKILL.md`
and `decorrelation.md` by ticket 1689, meaning unchanged.

## Rulings

- **2026-12-02, ticket 1627.** Sol 6.2 became the automatic default for
  implementation and ordinary review of AI-related work (harness and Arena);
  Fable and Opus were treated as unsuitable producers for that work.
- **2026-12-11, ticket 1660.** Vendor tiers for cheap work. Arena 1116 showed
  Luna below Haiku, read as expected: Luna is the bulk tier, Terra is Haiku's
  peer. Terra (`gpt-6.1-terra` @medium) is routed for cheap judgment work and
  gaze review seats before it has a measured row; it stays provisional until
  the arena Terra bench reports, and that readout confirms or revises the
  Terra routes. Gaze review seats start in the ÉCONOMIQUES cluster as judgment
  work: Terra for an OpenAI seat, Haiku 5.5 for an Anthropic one, never Luna.
  In data: `grid.json` `unmeasured`, `clusters.ECONOMIQUES.tier_rule` and
  `review_seat`.
- **Arena 1224–1227, 2026-12-11.** Sol 6.2 measured at low and medium,
  replacing the Sol 6.1 proxy rows and retiring ticket 1626.
- **2026-12-13, ticket 1662.** The author let the automatic Sol 6.2 default
  of 1627 lapse. Arena H1 required nonnegative paired medians with no added
  failures; both full-panel medians were negative and both intervals spanned
  zero. Sol 6.2 remains eligible at low and medium, and Opus stays routable.
  The decision covers launched workers and review seats, not the main
  conversation. In data: `clusters.MILIEU SOLIDE.selection`.
- **2026-12-13, ticket 1663.** Astra 6.3 at medium is the preferred advisor.
  In data: `clusters.ASSURANCE.advisor`.
- **2026-12-23, ticket 1684.** Author choice: route Opus and Sonnet 5.6 at
  the existing efforts. The grid records these pairs as unmeasured on its
  scale; Arena 1313 registered undecided on code quality. In data:
  `grid.json` `unmeasured`.
- **2026-12-31, ticket 1689.** The default gaze review seats moved from prose
  to `clusters.ECONOMIQUES.review_seat`, and the tier rule became structured
  data. No ruling changed.

## Effort and Albert readings

Kept from the per-runtime recommendation files removed by ticket 1694.

- **Arena 1098** (ten coding tickets, one run per cell). Haiku and Sonnet 5.5
  lost about 4–5 points out of 30 at medium against high; for Haiku, xhigh
  added nothing over high at about 4x the cost. Haiku at high matched Opus 5.5
  at medium (mean 22.6 vs 24.5, paired median difference 0) at about one
  eighth of the cost and about 6 minutes per ticket.
- **Albert smoke, 2026-10-29** (arena repository,
  `docs/2026-10-29-albert-smoke-spot-check.md`): 0 of 4 legs OK, so neither
  Albert seat enters the grid. Any one of these reopens the question: Albert
  parses Qwen3-Coder tool calls without `tool_choice`, or Pi sends
  `tool_choice: "auto"`; a Pi retry policy waits out a 60 s rate window; or
  the Production Limitée tier (declined by the author on 2026-10-23).

## Safeguard fallback, model by model

[Anthropic's 5.6 announcement](https://www.anthropic.com/news/claude-opus-5-6)
(2026-12-21) says users are notified when flagged requests fall back. Opus
5.6 biology requests can go to Opus 5, and some mathematics and cryptography
requests to Opus 5.5. For Sonnet 5.6, both go to Sonnet 5.5. Opus-only LLM
pretraining research can go to Opus 5.5 (summary only). Cybersecurity
classifiers cover both models, and the page names no fallback for them.

### Opus 5.5 and Fable 5.x

Read first-hand on 2026-12-02: Anthropic's Opus 5.5 page
(https://www.anthropic.com/news/claude-opus-5-5, dated 2026-09-22).

- It says Opus 5.5 launches with safeguards like Fable 5.1's, for
  cybersecurity, biology and distillation, "all of which fall back to another
  model transparently". Cybersecurity work (routine bug-fixing exempt) is
  re-routed to Opus 4.8.
- Its only mention of frontier LLM development is a benchmark footnote:
  when safeguards intervened, "biology and frontier LLM development tasks
  were completed by Claude Opus 5". The page defines no trigger for that
  category and says nothing about telling the user.
- Not read: the help articles and any Fable 5.2 page. That Fable 5.x runs the
  same classifier, and that a Claude Code subagent falls back silently, are
  unverified here (third-party summary only).

For Opus 5.5 and Fable 5.x, work on LLM development (training, evaluation or serving of
frontier models, as in Arena) may be served by Opus 5, or Opus 4.8 for security
work, while the request names `fable` or `opus`.

The rule that follows from it (read the served model, never the request) is
in `../SKILL.md` § Safeguard fallback.
