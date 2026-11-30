# Replicate findings 15-26 received and landed, PR 2628

Ticket 1618 carried twelve executor findings from replicator's Toulouse reruns.
PR 2628 (merged at 360b14d0, ruled head 6cba521c) accepted and implemented six
(15, 16, 17, 23, 24, 25) and declined six (18-22, 26) as already routed by
current skill text; the dispositions are on the closed ticket.

The first gaze answer (20261130T1122, review rv-20261130-pr-2628-bbad) had an
OpenAI seat that reported gpt-6.1-sol. It found that the four-ULP boundary
allowance written for item 23 widened the strict half-unit tolerance (near 1e16
one ULP is 2, so a difference of 2 passed a half-unit of 0.5), and that the
ticket and PR body said 7/5 where the table said 6/6. Commit 5d56ddb narrowed
the exception to the double nearest the boundary decimal. A second gaze
raised a consider finding on the example `float(0.1435) == 0.1435`, which is
always true; commit 6cba521 replaced it. verify-gate approved in round 1.

Capture limits: the gaze closing script exited 2 on the first answer and
recorded no model for the OpenAI seat; the generated attribution record for
PR 2628 lists only the self seats and omits that seat's two adopted
findings (assessment.md boundary rule, ticket counts). The gaze delegate
also reported that unescaped backticks dropped the word `match` twice in
the first answer's notes text.

Two Stata facts for item 24 were read from the Release 19 manuals after
WebFetch returned the PDFs as unreadable binary; `pdftotext` on the saved
files gave the passages (pca p. 15, set rng p. 1).

`make check` failed on `tests/test_erg_claims_conflict.py` under the host's
French locale (git printed "CONFLIT (ajout/ajout)"); commit 606ad48 pinned
`LC_ALL=C` as sibling tests do. A sweep of the tests on origin/main found no
other assertion on a translated git message.

Verify-gate refused the first launch without `repo=`, and refused the second
because the fix head had no gaze answer; the PR body's prose "Closes ticket
1618" parsed as no claim until rewritten as a `**Ticket:**` line.
