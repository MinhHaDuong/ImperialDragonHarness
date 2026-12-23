# Raid fe01ed: routing to the 5.6 models, observed seat models, session links

## Context

The author asked to raid all open tickets: 1684 (route every Opus and Sonnet
5.5 use to 5.6), 1686 (read a headless seat's served model), 1685 (link each
writer and seat to its session). Coders were `gpt-6.2-sol` at medium through
`codex exec`; planning and landing were Claude Opus 5.6.

## Observables

- 1684, PR #2805: the first gate returned REROLL. The ticket's evidence note
  said Pi on padme launches no Claude model. It rested on a listing of
  2026-10-28 quoted in the routing files. Pi there listed 18 Anthropic models
  and had run Opus 5.6 on 22 and 23 December. One probe of each 5.6 model
  through Pi answered; the note and the routing files were corrected.
- The same listing was still quoted for Mistral in `routes.json` and for three
  providers in `decorrelation.md`; both were corrected in the wrap-up.
- 1686, PR #2806: the reader recovered the served model for the last 60
  headless Claude launches. It gives none for Codex, Pi and Vibe.
- 1685, PR #2807: the coder's first design passed its 14 tests and the full
  suites. Run over 194 real coordinator transcripts, it linked 4: they write
  their report through a shell variable or a `.part` file. Matching the frozen
  gaze run id linked 162 of 164. Coders started with a bare `codex exec` have
  no line in `launches.jsonl`, so `--writer-session` was added.
- The gate of #2807 found a test that stayed green without the digest check it
  names; it was repaired in the wrap-up.
- The reviews of #2805 and #2806 were closed by the code that 1686 replaced,
  so their answers held no reviewer line and the capture wrote nothing, with
  exit 0 and a warning. Both records were rebuilt from the `seat:` lines.

## Outcome and decisions

- Two of four Mistral seats launched through Vibe exited 3. The local Qwen model
  on padme answered once and timed out once; Codex Terra answered once.
- The share of working links after one week is Arena 1318's to count.
