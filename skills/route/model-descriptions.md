# Model descriptions

This is the single descriptive catalog for the route skill. Read it with
`grid.json` for measured identities, `grid-coverage.json` for coverage, and
`routes.json` for launch doors. It is not a routing table and does not define
automatic defaults.

Each entry separates three things:

- **Made for**: the job this model is intended for.
- **Manufacturer claim**: a sourced claim about training or optimization, when
  one is recorded. A training claim is not a performance measurement.
- **Measurements**: the evidence status and where to read it. Arena measurements
  are end-to-end measurements; they do not by themselves measure the
  orchestrator, coder or reviewer roles separately.

## Anthropic

### `claude-opus-5-5`

- **Made for**: high-capability implementation and judgment at low or medium
  effort.
- **Manufacturer claim**: no training claim is recorded here. Safeguard and
  fallback claims are kept in `references/model-history.md`; they are not
  training or performance evidence.
- **Measurements**: measured arms `d` and `d2`; see `grid.json` and
  `grid-coverage.json`.

### `claude-opus-5-6`

- **Made for**: high-capability implementation and judgment at low or medium
  effort.
- **Manufacturer claim**: no training claim is recorded here. Safeguard and
  fallback claims are kept in `references/model-history.md`; they are not
  training or performance evidence.
- **Measurements**: unmeasured at low and medium; the author choice and its
  basis are in `grid.json` `unmeasured` (ticket 1684).

### `claude-sonnet-5-5`

- **Made for**: balanced implementation at high effort and ordinary review at
  medium.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `g` is measured at medium; arm `sh` is provisional at
  high. See `grid.json` and `grid-coverage.json`.

### `claude-sonnet-5-6`

- **Made for**: balanced implementation at high effort and ordinary review at
  medium.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: unmeasured at medium and high; see `grid.json`
  `unmeasured` (ticket 1684).

### `claude-haiku-5-5`

- **Made for**: economical bulk and cheap-to-verify work, including the cheap
  judgment tier when `grid.json` selects it; also unattended implementation at
  high effort, slower but far cheaper than Opus.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `n` is measured at medium; arm `hh` is provisional at
  high. See `grid.json` and `grid-coverage.json`.

### `claude-fable-5-2`

- **Made for**: one-shot deep problems and adversarial judgment, not bulk work
  or orchestration.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `fab52m` is measured; see `grid.json` and
  `grid-coverage.json`.

## OpenAI

### `gpt-6.2-sol`

- **Made for**: general implementation and ordinary review at low or medium
  effort; eligible by task, with no automatic default.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arms `sol62l` and `sol62m` are measured; see `grid.json`
  and `grid-coverage.json`.

### `gpt-6.1-terra`

- **Made for**: provisional cheap judgment and gaze review seats, as recorded
  by the author ruling; not a measured general-purpose identity.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: unmeasured at medium; see `grid.json` `unmeasured` and its
  basis (ticket 1660).

### `gpt-6.3-astra`

- **Made for**: one-shot advisor calls on deep, well-defined problems.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `ast63m` is a dedicated advisor-only descriptive
  measurement; it is not a general role measurement. See `grid.json` and
  `grid-coverage.json`.

### `gpt-6.2-astra`

- **Made for**: no current role. It is a benchmark reference in no cluster; the
  advisor entry of `grid.json` names another model.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `ast62m` is measured; see `grid.json` and
  `grid-coverage.json`.

### `gpt-6-luna`

- **Made for**: low-cost bulk and routine work; excluded from cheap judgment
  and review seats by the grid rule.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `l` is measured; see `grid.json` and
  `grid-coverage.json`.

## GLM, DeepSeek, Xiaomi and hosted Qwen

### `zai-glm-5-3`

- **Made for**: real implementation work at high effort.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `f` is measured; see `grid.json` and
  `grid-coverage.json`.

### `deepseek-flash`

- **Made for**: economical hosted routine and bulk work at the catalog default
  high effort.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `i` is measured; see `grid.json` and
  `grid-coverage.json`.

### `glm-5.3-flash`

- **Made for**: economical hosted routine and bulk work.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `j` is measured but provisional pending quota replay;
  see `grid.json` and `grid-coverage.json`.

### `mimo-v2.6-flash`

- **Made for**: economical hosted routine and bulk work.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `k` is measured but provisional pending quota replay;
  see `grid.json` and `grid-coverage.json`.

### `deepseek-v4-pro`

- **Made for**: stronger hosted DeepSeek work at high effort.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `dsv4p` is measured; cost is a peak-rate upper bound.
  See `grid.json` and `grid-coverage.json`.

### `qwen/qwen4-35b-a3b`

- **Made for**: hosted Qwen work at xhigh effort; not for uncleared content.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `qw4` is measured; see `grid.json` and
  `grid-coverage.json` for the shared-panel limitation.

## Local Qwen

### `qwen3.8-flash-next IQ3_S`

- **Made for**: local quality-oriented work at xhigh or medium, subject to the
  loaded profile and hardware.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arms `b2`, `f1x` and `f2m`; the latter two are provisional
  end-to-end measurements, not role measurements. See `grid.json` and
  `grid-coverage.json`.

### `qwen3.8-flash-next Q2_0`

- **Made for**: local speed-oriented work on non-judgment tickets.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `b3` is measured; see `grid.json` and
  `grid-coverage.json`.

### `qwen3.8-27b`

- **Made for**: local general and vision work.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `a` is measured; see `grid.json` and
  `grid-coverage.json`.

### `qwen3.6-35b-a3b`

- **Made for**: no real work; the measured false-completion behavior keeps it
  in the BANNIS cluster.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `c` is measured and shows the false-completion concern;
  see `grid.json` and `grid-coverage.json`.

### `qwen3-coder-30b`

- **Made for**: no real work; its low measured quality keeps it in the BANNIS
  cluster.
- **Manufacturer claim**: none recorded in this catalog.
- **Measurements**: arm `c2` is measured, with one empty submission in ten
  legs; see `grid.json` and `grid-coverage.json`.

## Door aliases outside the grid

These aliases have no grid row, so they take no routed agent work. The uses
named below stay open. Their doors and restrictions are in `routes.json`.

- Albert openweight-code / Qwen3-Coder-30B-A3B-Instruct: single-shot text
  use only; Pi tool calls are not reliable with the current provider behavior.
- Albert openweight-large / gpt-oss-120b: single-shot calls only; the current
  experimentation rate limit is unsuitable for an agent leg.
- Vibe alias mistral-vibe-cli-latest: review seat of another family, through
  the `vibe` door (`references/decorrelation.md`).
- Mistral Large 4 / mistral-large-4-0: served, with no use recorded here.
