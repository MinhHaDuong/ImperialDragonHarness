# Hosts, services, and external tools

## Current guidance

- Padme’s project lives under `~/CNRS/projets/actifs/`. Recheck machine assumptions after the December reinstall. Missing `gh` made forge status unknown. Arena had a private HTTPS remote by December 13 and a recorded PR the next day [5b23], [health], [infra].
- Doudou handles Nextcloud, including missions and papers outside Git. Non-login SSH can omit `~/.local/bin`. Automatic harness refresh was removed by author decision [source13], [source1], [purge].
- Both hosts use `DATASETS_DIR`. Padme alone uses `MIRRORS_DIR`. Doudou syncs the transcript archive to padme at `$DATASETS_DIR/ours/agent-sessions`. Roots live in `scripts/transcript_spool.py` [source2], [source14].
- Agent access uses `GH_CONFIG_DIR=~/.config/gh-agent`. Settings, workflow pushes, and issue closure exceeded that grant. Pass secrets through stdin and avoid logging them [source15].
- Zotero identity starts with attachment MD5, then identifiers, then title hints. Search `docs/`. Never credit attachment text to the parent. Report-only staging may read immutable SQLite after probing tables and columns. Writes and guards use the live API. Local writes need Zotero 10. Staging receipts live in `.receipts.jsonl`. Existing-item changes remain reports pending requested reconciliation [source16], [1624], [source9], [source17].
- `scripts/doifetch.sh` pins the plain v0.4.0 package outside `idh install`. Set `--output-dir` and use `.txt` for batches. Named shadow sources exit 2. Open channels come first. Failed downloads exit 69 [source19], [2f4a], [source10].

## Hazards

- Pi reached loopback while padme’s mesh address refused the same prompt and model [local].
- An SSH script fed through stdin can end early when a child consumes the stream [source12]. Shell `grep` may honor ignores. Check search coverage with a known hit.
- Launching Zotero over SSH with a display failed on both hosts. Open it at the desk. The API ignored an MD5 filter [1624], [source17].

## Open questions

Loss of the dataset mount could silently select `~/data`. The v0.4.1 upgrade was left to the author [source19].

## Sources

[Tenth smelt retirements](../journal/2026/2026-12-21-tenth-smelt-retirements.md)

[5b23]: ../journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md
[health]: ../journal/2026/2026-12-13-roar-raid-e18451-health-actor-and-tmpdir.md
[infra]: ../journal/2026/2026-12-14-roar-infra-dashboard-stack-order.md
[source13]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[source1]: ../journal/2026/2026-10-09-routing-review-round-and-host-hygiene.md
[purge]: ../journal/2026/2026-11-18-purge-auto-harness-refresh.md
[source2]: ../journal/2026/2026-10-31-agent-sessions-store-1391.md
[source14]: ../journal/2026/2026-11-10-roar-raid-075fa8-audit-reads-archive.md
[source15]: ../journal/2026/2026-11-09-erg-claims-rollout-session.md
[source16]: user-rulings.md#on-tools-and-evidence
[1624]: ../journal/2026/2026-12-04-roar-1624-check-staging-sqlite.md
[source9]: ../journal/2026/2026-10-14-zotero-local-api-preference.md
[source17]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[source19]: ../journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md
[2f4a]: ../journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md
[source10]: ../journal/2026/2026-10-29-doifetch-out-of-install.md
[local]: ../journal/2026/2026-12-15-roar-codex-history-and-local-pi.md
[source12]: ../journal/2026/2026-10-27-raid-prep-wave0-and-1206-doudou.md

## Fallback
