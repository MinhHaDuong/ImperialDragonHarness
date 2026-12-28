# Harness commits signed "reviewer" until 2026-12-28

Date: 2026-12-28
Project: ImperialDragonHarness

Observed while landing PR 2811: the harness checkout on padme had `user.name = reviewer` and `user.email = reviewer@local` in its local git configuration. Of the last 400 commits reachable from main that day, 260 carried that identity. The author was asked and answered "retire". Both keys were removed; commits now take the global identity. Published history was left as it was.

The oldest such commit on main is dated 2026-10-02 12:37. What wrote the setting is not known: a search of the tracked files for a command setting it found none.

The same day the author turned on "Push when actions required" in `/config`, the setting left open by the visit recorded in `2026-12-28-harness-doctor-gate-wait.md`; `inputNeededNotifEnabled` was read back as true. Reception on the phone was not checked.
