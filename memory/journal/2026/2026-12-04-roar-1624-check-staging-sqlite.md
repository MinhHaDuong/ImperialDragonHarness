# check-staging from 25 min to 25 s: sqlite read path — 2026-12-03/04

Context: ticket 1624 (filed from climate-finance-het, 2026-12-02): `zotero.py
check-staging` took about 25 min on 373 files on doudou. Author accepted the
Imagine default on 2026-12-03; ticket 1636 (Google door) closed the same day
("as little Google as possible").

Events:
- PR #2673 (request diet, exclude globs, extension-aware trigger,
  markup-tolerant note adoption) merged. Doudou, same command: 6.5 min, 871
  requests, ~0.45 s per request (derived: wall / requests); verdicts unchanged.
- climate-finance-het ticket 3204 (config `bib_paths` + `exclude`) filed from
  here and landed there (PRs 2428, 2429). Merging 2429 over a NEEDS-AUTHOR
  verdict was refused by the permission classifier for the delegate; landed
  after the author typed "Land 2429".
- With the config, default discovery failed at once: the named `.bib` has no
  `file=` links, so no staging directory was inferred. The ticket's premise
  ("bibliography not found" as a symptom) was the session's, unchecked. Author:
  `docs/` is canonical for PDFs. PR #2680 (ticket 1647) always adds `docs/`.
- Excluding 66 non-literature files cut requests only from 871 to 849; one run
  took 8.6 min. Latency per request varied between runs (0.45 to 0.61 s).
- Author rejected "accept as is" and the incremental record; three
  architectures were imagined (sqlite snapshot, in-Zotero batch endpoint,
  bulk API read). The author proposed one JSON dump from the database; a
  probe showed `mode=ro` refused ("database is locked") while
  `immutable=1` on the live file read 34,081 items in 42 ms. The 2026-10-16
  "never sqlite" ruling (1113) was narrowed: report-only check-staging may
  read `zotero.sqlite` read-only; write paths stay on the live API.
- PR #2683 first head shipped an allowlist of userdata versions {123, 130};
  doudou runs 131, so the first doudou run silently took the API path.
  Author ruling 2026-12-04: probe tables and columns, not version numbers.
- Second head credited attachment full text to the parent work: 95 rows went
  `unidentified` → `candidates` (false positives such as New Palgrave volumes
  for Blei 2003). Zotero's `/items/top` quick search never credits a child's
  full text (server_localAPI.js `_runGet`, search.js `_buildQuery`
  noChildren). Third head dropped full text from the sqlite path.
- Final doudou comparison, same code and tree, 305 files: sqlite 25 s and 0
  API requests against API 374 s and 849 requests; 0 verdict differences; one
  row's candidate list carried a 25th entry (API cap counts non-works).
- Zotero launched over ssh with `DISPLAY=:0` did not answer within 90 s on
  padme (2026-12-02) and on doudou (2026-12-03); with Zotero opened at the
  desk, runs proceeded.
- Doudou's `publish-notes.json` held a hand-added record for
  `cpi2026-global-landscape` (2026-12-02 11:37, backup beside it), so the
  markup-tolerant adoption path never ran on a real case. Criterion 3 waived
  by the author at close.

Outcome: ticket 1624 closed 2026-12-04 by author ruling. Harness PRs 2672,
2673, 2680, 2683; climate-finance-het PRs 2428, 2429.
