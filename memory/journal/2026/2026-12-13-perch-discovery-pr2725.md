# Codex skill discovery and review capture for PR #2725

Ticket 1661 traced the failing perch probe to its description assertion.
Codex 0.177.1 listed the skill name and an aliased file path without a
description. PR #2725 checked the skills block before and after installation
and verified that the installed file and the repository copy were the same
file. All six after-merge checks passed on aa74d527a34c.

Gaze ran the base and head probes as a script. The base failed on description
text and the head passed. Review rv-20261213-pr-2725-eb25 records that run
and the approval, with no model reviewer. The attribution helper reported
`attribution: not derivable: reviewers` and wrote no reviewer record.
