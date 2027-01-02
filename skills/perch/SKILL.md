---
metadata:
  category: session
  order: 4
name: perch
description: "Mid-session orientation: summarize what's done, surface unresolved points, assess clear-readiness. Read-only. Not for end-of-day (/lair) or post-merge (/roar) wrap-up."
user-invocable: true
argument-hint:
---

# Perch — mid-session position check

Neighbouring skills and when to prefer each: [session-lifecycle](../lair/references/session-lifecycle.md).

Read-only report from conversation context. Run at any point to re-orient.

## Steps

1. **Report: Done.** What is concretely finished in this conversation:
   - Files written or edited.
   - Commits and PRs merged.
   - Tickets closed.
   - Decisions reached.
   Items only. No prose.

2. **Report: Open.** Raised but not finished:
   - Work mentioned but not started or deferred.
   - Issues discovered but not fixed.
   - Docs or state noted as stale.
   - Questions asked and not answered.
   Items only. Be specific — a vague "follow-up needed" is useless.

3. **Report: Drift** (only if present). Topics that diverged from the original goal. Omit section entirely if there was no drift.

4. **One-line stance.** Where things stand and what the natural next move is.

5. **Assess clear-readiness.** Silently evaluate:
   - Is this a natural reset point? (task complete, decision made, milestone reached)
   - Are Open items light enough to close out quickly? (ticket, memorize, or commit each one)
   - Is there uncommitted work that needs a commit first?

   **If conditions are favorable:** propose a clear offer — one sentence naming exactly what you will do (e.g. "I can ticket X, save memory Y, and commit Z, then you can start a fresh session"). Wait for yes.

   **If not favorable** (deep mid-task, many open threads, risky uncommitted state): say nothing. The report stands alone.

## Output shape

```
## Done
- …

## Open
- …

## Drift  ← omit if none
- …

**Stance:** [one sentence]

[Clear offer if conditions are right — else nothing]
```

No headers beyond these. No preamble. No "Here is a summary of…" opener.
