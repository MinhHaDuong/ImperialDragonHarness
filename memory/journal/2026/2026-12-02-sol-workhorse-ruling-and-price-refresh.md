# Sol workhorse ruling, Arena hand-off over ssh, and the price refresh

The author asked for the route recommendations to be checked against the
latest releases. The aggregator sources reported Fable and Mythos 5.2,
GPT-6.2 Astra and Sol, GLM-5.4, Mistral Large 4 GA, Qwen4-Max and Gemini 4,
none of them benched. Anthropic's Opus 5.5 page and a third-party summary
of its help articles describe a frontier-LLM-development classifier on
Opus 5.5 and Fable 5.x, which falls back to Opus 5. In a Claude Code
subagent, that fallback reruns without asking.

The author ruled option B, Sol 6.2 as the workhorse with Opus kept on the
list, and took the main conversation session out of the routing question.
Harness tickets 1627 to 1631 were filed (PRs 2652 and 2653). Arena lives
only on padme, with no remote. Tickets arena 1224 (bench Sol 6.2, Astra 6.2
and GLM-5.4, Blocked-by arena 1221, the running DQ6 qualification) and
arena 1225 (apply the ruling to Arena's routing) were filed over ssh. They
landed by `merge --no-ff` on Arena main 0ef3593.

Ticket 1632 (PR 2654) refreshed the trace cost tables. The Claude rows
were keyed by family only. Every one was stale against the 2026-12-02 list:
Haiku 5.5 was priced at ten times its list price, although `routes.json`
had recorded the right figure since 2026-10-08. No long-context tier was
applied, and gpt-6.2-sol and gpt-6.2-astra had no row. The first gaze round
found dotted and two-digit versions priced at the wrong row, a fleet-max
fallback computed over current rows only, and versionless Mythos priced as
Fable 5.2. All three were fixed, and the second round compared 48 real
transcript ids at both heads with no change. Gate APPROVED in round 1.
