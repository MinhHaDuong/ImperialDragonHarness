# Environment: hosts, services and external tools

Scope: the author's two machines (padme, doudou), their shells, permissions,
credentials, data locations, and the Zotero and DOIfetch tools the harness
drives. Rules: `rules/guards.md`, `rules/coding-python.md`, `rules/zotero.md`.

## Current guidance
Host observations before the December 13 reinstall may have changed. On the fresh padme system, missing `gh` left forge reads uninspected. Installing Xvfb and LaTeX reduced suite skips from 149 to three [health].
- padme: Threadripper PRO 3975WX, 32 cores / 64 threads (2026-10-30), shared with arena coders; state load with any timing. No sshd. `/` and `/home` one btrfs; `/scratch` ext4 (TMPDIR); no home snapshots, timeline timer stopped until the backup disk (2026-10-30). `tmp-sweep.timer` (6 h) deletes `/tmp` entries idle > 24 h. Its non-interactive `~/.bashrc` returns before `~/.local/bin/env` [adb6].
- padme's project checkout is `~/CNRS/projets/actifs/padme`, outside `~/CNRS/code/`; a `find ~ -maxdepth 4` missed it [5b23]. On December 2–4 Arena had no remote. Tickets went over SSH and landed by local `merge --no-ff` [sol], [1231]. December 13 records a private HTTPS remote [health] and December 14 records Arena PR #3 [infra].
- doudou alone runs Nextcloud; the CNRS carnet, missions and papers folders live there, outside git [source13]. Non-login `ssh` PATH omits `~/.local/bin` [source1]. The automatic harness refresh is purged: doudou's `claude-refresh` units deleted, nothing replaces them (author) [purge].

Data (author, tracker 1401): `DATASETS_DIR` both hosts, `MIRRORS_DIR` padme only (`~/.config/environment.d/50-datasets.conf`). Transcript archive `$DATASETS_DIR/ours/agent-sessions`; doudou rsyncs to padme; roots defined once in `scripts/transcript_spool.py` [source2][source14].

Credentials. Agents use `GH_CONFIG_DIR=~/.config/gh-agent`, a narrow token (no settings, workflow pushes, issue close) [source15]; expires ~2027-10-27. Secrets to `curl` via stdin. A bench logged a token in padme's journal (left as is) [source15]; a coder listing `~/.config/keys/` printed non-key lines into its transcript [adb6].

Zotero (`scripts/zotero.py`): writes and guards on the live local API; report-only `check-staging` reads `zotero.sqlite` with `immutable=1` (`mode=ro` refused "locked"): doudou, 305 files, 25 s vs 374 s and 849 requests, 0 verdict changes (1624). It probes tables and columns, not version numbers (author); attachment full text is never credited to the parent; `docs/` is canonical for PDFs and always searched [1624]. Zotero launched over ssh with `DISPLAY=:0` did not answer in 90 s on either host; open it at the desk [1624]. Identity: attachment md5, then identifiers, title last; embedded titles are hints [source16]. Receipts: `<staging>/.receipts.jsonl` [source17]. Writes reach existing items only as reports; reconcile on demand, not in Molt. Zotero 10 takes local writes (9.x not) [source9]. DOIfetch (not in `idh install`): `scripts/doifetch.sh` pins v0.4.0, one plain spec; a named `scihub`/`libgen` source exits 2 (shadow sources only after open channels fail, 1448); pass `--output-dir`; failed download exits 69; batch `.txt` only [source19][2f4a][source10].

## Hazards
- On padme, Pi reached Basalt via loopback. The mesh address returned ECONNREFUSED with the same model and prompt. Changing only the provider URL restored the installed configuration [local].
- `ssh host bash -s < script`: a stdin reader swallows the script, exit 0; use `< /dev/null` [source12]. `grep` is a ripgrep function honouring `.gitignore`; use `/usr/bin/grep` for credential sweeps. Use `python3 -m pytest`.
- A sweep is blind when `-g` globs drop `-t py`; fire a positive control first. The local API ignores an `md5=` filter; a doudou run's request latency varied 0.45-0.61 s [source17][1624].
## Open questions
- Silent fallback to `~/data` if `/data/datasets/ours` vanished (PR 2086), below the floor. DOIfetch v0.4.1 bump left to the author [source19].

## Sources

[health]: ../journal/2026/2026-12-13-roar-raid-e18451-health-actor-and-tmpdir.md
[infra]: ../journal/2026/2026-12-14-roar-infra-dashboard-stack-order.md
[local]: ../journal/2026/2026-12-15-roar-codex-history-and-local-pi.md

- Carried claims and adapted native provenance: [accepted sixth report](../smelts/2026-11-01-sixth-smelt.md), [fifth native annex](../smelts/2026-10-30-fifth-smelt-native-notes.md), and [sixth native annex](../smelts/2026-11-01-sixth-smelt-native-notes.md).

- [Relocation lessons](../journal/2026/2026-10-09-import-2026-09-29-relocation-lessons.md), [Cycle 3, key displayed](../journal/2026/2026-10-12-t1048-cycle3-speed-stage-and-production-switch.md), [Zotero architecture](../journal/2026/2026-10-02-zotero-interface-architecture-pr1143.md), [Zotero train](../journal/2026/2026-10-04-zotero-train-breaker-and-the-review-it-cost.md), [exact match](../journal/2026/2026-10-16-zotero-verbs-exact-match.md), [settings](../journal/2026/2026-10-10-permissions-allow-all-and-idh-install-sync.md), [monitoring closure](../../tickets/closed/1382-monitoring-redesign-tracker-no-online-re.erg), [2026-11-07 batch](../journal/2026/2026-11-07-raid-train-controls.md), [1514 statements](../journal/2026/2026-11-10-roar-pr2418-zotero-statements-ticket-1514.md), [false red, suffix list](../journal/2026/2026-11-09-weekly-ticket-audit-and-false-red.md), [fleet audit](../journal/2026/2026-11-10-roar-raid-45e130-fleet-audit-trace-runtimes.md)
- Off the page, in their episodes: one-suite timing at `-n 24` (2026-10-29), backfill counts (~3.4 k padme, ~3.1 k doudou), compression dropped (median 0.4 MB), `settings.shared.json` shape, `gaze_seat.py:482`.
- Legacy `../reference_zotero.md`; provenance: [source inventory](../../design/memory-v8/source-inventory.md).

[source1]: ../journal/2026/2026-10-09-routing-review-round-and-host-hygiene.md
[source2]: ../journal/2026/2026-10-31-agent-sessions-store-1391.md
[source3]: ../journal/2026/2026-10-31-monitoring-and-data-locations.md
[source6]: ../journal/2026/2026-10-16-zotero-local-only-decisions.md
[source7]: ../journal/2026/2026-10-16-zotero-pyzotero-and-display-leak.md
[source9]: ../journal/2026/2026-10-14-zotero-local-api-preference.md
[source10]: ../journal/2026/2026-10-29-doifetch-out-of-install.md
[source12]: ../journal/2026/2026-10-27-raid-prep-wave0-and-1206-doudou.md
[source13]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[source14]: ../journal/2026/2026-11-10-roar-raid-075fa8-audit-reads-archive.md
[source15]: ../journal/2026/2026-11-09-erg-claims-rollout-session.md
[source16]: user-rulings.md#on-tools-and-evidence
[source17]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[source18]: ../journal/2026/2026-11-10-raid-fc1083-doifetch-pin-v0-3-0.md
[source19]: ../journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[5b23]: ../journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md
[sol]: ../journal/2026/2026-12-02-sol-workhorse-ruling-and-price-refresh.md
[1231]: ../journal/2026/2026-12-04-1231-replay-corrects-1648-premise.md
[purge]: ../journal/2026/2026-11-18-purge-auto-harness-refresh.md
[1624]: ../journal/2026/2026-12-04-roar-1624-check-staging-sqlite.md
[2f4a]: ../journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md
- Off the page, in their episodes: uv link mode, the context audit reading other hosts from the archive (1519) [source14], filename-suffix list leaving the helper (PR 2370), dotfile end markers, a displayed key (rotated), `report-duplicates` timing [source17], `publish-notes --collection` (PR 2464, [guichet](../journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md)).

## Fallback
