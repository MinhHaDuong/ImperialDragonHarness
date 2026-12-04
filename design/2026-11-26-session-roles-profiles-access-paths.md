# Explicit session roles, work profiles, and access paths

Status: proposed
Date: 2026-11-26
Phase: Imagine

First draft from the author's design conversation. Author-confirmed decisions
are identified below; recommendations, estimates, and unresolved lifecycle
choices are the drafting agent's judgments. This note authorizes no
implementation. Research date: 2026-11-26; local baseline: `2ac71b23c`.

## 1. Problem

IDH assigns organizational responsibilities through instructions that disagree.
The shared workflow tells every reader it is MOE, the opening template prints
MOE literally, and the team-lead agent says it is a team lead. The status line
shows model, effort, and prompt size, without resolving that disagreement.
These observations establish conflicting declarations; they do not establish
how often an agent has acted under the wrong role.

The author wants to see which responsibility a session holds, regardless of
TUI. Every skill invocation must preserve that responsibility unless an
explicit assignment creates a worker or changes an assignment. `/raid` exposed
the problem historically; the same design must cover all skills that may
create workers, invoke forked skills, call model-backed helpers, or coordinate
delegated work. A model's
name also fails to identify its execution conditions: a native TUI on a plan,
the same TUI on credits, Pi through OpenRouter, and Pi through a direct API
are different access paths.

### Decisions confirmed in the conversation

- Every interface session is MOE and explicitly declares that role, whatever
  TUI the author starts.
- A parent explicitly assigns its child's role.
- Keep four concepts: role, profile, model, and access path.
- Remove persona as a separate concept. Style belongs in the profile and can
  receive an explicit launch adjustment.

The earlier conversation proposed a common source for instructions and status,
role-preserving skills, and lifecycle rules. Those details remain proposals
until this note is accepted. The division of profile and route selection was
proposed, but the author has not separately approved every selection rule.

## 2. Situation

### Current files and behavior

| Surface | Observation at the baseline | Consequence for this design |
|---|---|---|
| [Shared workflow](../rules/workflow.md) | Posture says the reader is MOE two levels above executors | Scope this posture to MOE rather than every child |
| [Opening template](../skills/hunt/references/session-start.md) | MOE appears literally in the example | Render the assigned role |
| [Team-lead agent](../agents/team-lead.md) | Contains its own team-lead charter | Retain its meaning; consider moving its contract beside existing profiles |
| [Profile contracts](../profiles/) and [agent shells](../agents/) | Shells point to common contracts; contracts declare required tools | Extend this convention rather than introduce another profile system |
| [Session helper](../scripts/runtime_session.py) | Exposes session ID and headless status | Reuse identity; headless does not determine organizational role |
| [Launch helper](../scripts/runtime_launch.py) | Reports configured launch doors; it does not launch workers | Avoid describing it as an existing universal launcher |
| [Status line](../scripts/statusline.sh) | Reads model, effort, and prompt usage | Add role from the same attribution used for instructions |
| [Pi adapter](../adapters/pi/README.md) | Generates Pi agent shells with translated tools and no model pin | Preserve per-launch routing and distinguish core Pi from installed extensions |
| [Route](../skills/route/SKILL.md) | Owns model/effort identities and access doors | Reuse it for model and access-path choice |

The local Codex configuration was not printed: it may contain sensitive
settings. Earlier conversational claims that Codex lacks custom roles must
not become a product limitation in this note. Current upstream documentation
supports custom agents; deployed IDH integration requires its own check.

### Delegation across the skill catalog

The [local skill inventory](research/session-roles-2026-11-26/skill-delegation-inventory.md)
classifies every local skill entry point and identifies evidence for worker
creation, forked execution, indirect calls, routing, and explicit restrictions.
Its [generated lexical index](research/session-roles-2026-11-26/local-skill-screen.json)
records the complete local entry-point list and hashes of scanned skill prose.
Lexical hits locate evidence; they are not a semantic count of worker launches.

The surface includes ticket execution (`hunt`), review orchestration (`gaze`),
conditional semantic review (`verify-adherence`), release audits (`release`),
parallel literature work (`critical-lit-review`, `biblio-saturation`), and
reader/verifier processes behind `manuscript-review`. `external-peer-review`
and other composing skills reach those workers indirectly. `verify-gate`
creates a forked execution context even though that does not itself establish
another worker launch inside its body. These are different boundaries and
must not be collapsed into a generic "uses subagents" flag.

The catalog also supplies negative cases. Shell background work, PDF tools,
and launching Zotero do not create model workers. A heading named Delegates
can route to another skill in the current session. `paper` explicitly keeps
`update-publist` in the author-facing session. A blanket delegation policy
would violate that existing restriction.

Shared workflow rules and templates can request advisors even when a skill
has no dedicated launch path. This design note's own reviews are such a case.
External plugin skills are a separate integration boundary: the common
assignment convention applies to controllable worker launches, but this
inventory makes no claim to have audited their bodies or opaque service
internals. Record unsupported attribution rather than guessing hidden roles.

### Prior decisions and their limits

The [runtime capability survey](2026-09-16-runtime-capability-survey.md)
compared custom-agent definitions and lifecycle hooks. It already distinguished
Pi core from competing subagent extensions. Its dated counts and runtime
claims are historical evidence, not a current capability matrix.

The [profile subsystem design](2026-10-03-agent-profile-subsystem-design.md)
and [role inventory](2026-10-03-agent-role-inventory.md) established common
contracts with thin runtime shells. The author rejected a validation and
injection stack in favor of contracts by convention. Several review angles
share one profile; perspective is supplied at launch. This design preserves
those choices. The old note sometimes used role and profile interchangeably;
the present vocabulary separates assignment from reusable contract.

The [implementation journal](../memory/journal/2026/2026-10-03-raid-0938-profiles-subsystem.md)
records a successful Pi contract-pointer demonstration and detached Codex
review seats. It also records that the original fork census was obsolete by
the time implementation began. We therefore reuse demonstrated contracts
without treating the original numerical premise as current.

The [Pi rerouting characterization](2026-10-02-pi-reroute-openrouter-0979.md)
observed requested and served providers diverging under specific versions
and inputs. It motivates separate requested and observed access information;
it does not prove that current Pi always reroutes silently. The current
adapter also documents generated shells, superseding the older preference
for entirely hand-maintained projections.

The [government note](2026-10-30-harness-government.md) separates rules,
procedures, configuration, contracts, and memory. Role assignment belongs to
the current mission; common responsibilities belong in contracts and rules.
No profile or role can override guards.

[Ticket 1417](../tickets/closed/1417-imagine-skill-interactive-design-note-an.erg)
records the author's 2026-11-10 decision to use the
[design-note template](design-note-template.md), without a dedicated Imagine
skill. That is the procedure followed here.

## 3. State of the art

Method: current primary documentation and upstream repositories, plus local
IDH designs and installed Pi documentation. No foreign harness or extension
was installed or executed. Product documentation establishes advertised
mechanisms, not end-to-end portability on padme. Sources were read on
2026-11-26. Search terms included custom agents, subagents, profiles,
delegation, agent teams, cooperation, model routing, and session lifecycle.

### Harness comparison

| Harness | Roles and profiles | Delegation and cooperation | Lesson for IDH |
|---|---|---|---|
| Claude Code | Named Markdown agents combine instructions with tool/model settings | Separate child contexts; documented forks, teams, and cross-session messaging | Reuse native child identities while keeping IDH's organizational role explicit |
| Codex | Built-in agents and standalone custom-agent TOML files; custom instructions and model/effort | Parent spawns and collects children; custom agents inherit provider and permissions | Runtime profiles and custom agents are different concepts; native children cannot freely select a different access provider |
| Mistral Vibe | TOML overrides distinguish user-facing agents from delegation-only subagents | Parent dispatches independent children that return text; tools and permissions are constrained | Interface position and task specialization are separate axes |
| Hermes | Persistent profiles can bundle environment, persona, credentials, and model | `delegate_task`; optional advanced-delegation selects named model or profile routes | A Hermes profile is broader than an IDH work contract; routing should report what actually ran |
| Aider | Visible chat modes; architect and editor divide proposing changes from applying edits | Architect/editor is a staged model workflow | A useful responsibility split does not require persistent teams |
| OpenHands | File-based named agents and programmatic definitions | Current SDK task tool provides delegated child work | Reuse definition discovery; distinguish historical delegation APIs from current ones |

Claude's [subagent documentation](https://code.claude.com/docs/en/sub-agents)
separates instructions, tool restrictions, model selection, context, and
resumption. It links teams and cross-session messaging as separate mechanisms.
The organizational labels MOE and team leader would remain IDH conventions.

Current [Codex documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)
describes user/project agent TOML files with `name`, `description`, and
`developer_instructions`. Agent-file model settings can take precedence over
spawn settings; provider, permissions, and MCP configuration follow the parent.
IDH shells should therefore avoid model pins that would defeat `/route`.
This updates the older survey's account of Codex configuration; it is not a
claim that every installed Codex version supports the current format.

[Vibe's agent reference](https://docs.mistral.ai/vibe/code/cli/agents)
distinguishes `agent_type = "agent"` from `"subagent"`. Subagents cannot ask
the user questions and have a narrower tool surface than the parent. A
configuration label's safety color is a display hint, not enforcement.
IDH should likewise avoid treating a displayed role as a permission grant.

[Hermes delegation](https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation)
provides `model_map` and `profile_routes` through its advanced-delegation
plugin. The latter changes much more than task instructions, including the
profile's credentials and persona. Backend-routed results expose actual route
information and fallback. Borrow the separation between named assignment and
observed execution; retain IDH's narrower definition of profile.

[Aider chat modes](https://aider.chat/docs/usage/modes.html) display the active
mode and let the author switch it. Architect mode sends a proposal to an
editor model; both stages can use the same model. This supports separating
responsibility from model identity, but a chat mode is not automatically an
IDH organizational role.

OpenHands' current upstream [agent loader](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/subagent/load.py)
discovers Markdown definitions under project/user `.agents/agents` and legacy
`.openhands/agents` paths. The [task package](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-tools/openhands/tools/task/__init__.py)
exports `TaskToolSet` for blocking delegated work. The official issue
[benchmarks #715](https://github.com/OpenHands/benchmarks/issues/715) records
removal of `DelegateTool`; older mirrored documentation still uses it. We
exclude that obsolete API from the proposed integration.

### Pi: whole-catalog screening, then mechanism-level reading

The generated [catalog inventory](research/session-roles-2026-11-26/pi-catalog-screen.json)
records the pagination receipts, query, and candidates. The accompanying
[collector](research/session-roles-2026-11-26/scan-pi-catalog.py) can repeat the
screen. On this retrieval, the first page advertised 5,717 entries; all 115
pagination pages were read, yielding 5,717 unique names and 618 lexical
candidates, with no fetch errors. These are catalog entries and screening
hits, not counts of distinct implementations or audited plugins. Candidate
selection matches the recorded expression against name and description.

This addresses all entries in the public catalog through screening, not all
source code of every package. Unlisted extensions, descriptions without the
chosen words, non-English terminology, and changes during pagination remain
coverage limits. Main known subagent packages are positive controls: the
screen found `pi-subagents`, `@tintinweb/pi-subagents`, and `pi-messenger`.
No claim of worldwide exhaustive plugin coverage follows.

The official [subagent example](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/examples/extensions/subagent/README.md)
uses specialized agents and isolated contexts. Pi's
[extension API](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md)
provides lifecycle hooks and UI extension points. These are adapter seams;
installed extensions determine the actual delegation API.

| Family inspected | Mechanism documented by its maintainer | Implication |
|---|---|---|
| [tintinweb/pi-subagents](https://github.com/tintinweb/pi-subagents) | Named agents, nested delegation, context inheritance, workflows, resumption; frontmatter can lock launch settings | Resolve actual precedence before promising parent-selected routing |
| [pi-subagents](https://pi.dev/packages/pi-subagents) | Focused child agents and scripted workflows | Existing delegation can carry IDH assignments |
| [mjakl/pi-subagent](https://github.com/mjakl/pi-subagent) | Child processes, named child sessions, per-call model overrides, optional parent context | Its override precedence differs from tintinweb's |
| [community fork](https://pi.dev/packages/pi-subagents-community) and [gotgenes fork](https://pi.dev/packages/@gotgenes/pi-subagents) | Related agent definitions with different lifecycle/API contracts | Name the package and version in adapter evidence |
| [Pi Messenger](https://github.com/nicobailon/pi-messenger/blob/main/README.md) | Presence, messages, reservations, and planner/worker/reviewer crews | Peer coordination is separate from parent-child responsibility |
| [collaborating-agents](https://github.com/baochunli/pi-collaborating-agents) | Auto-registration, scoped child records, messages, reservations | Membership alone does not establish an IDH role |
| [pi-agents-team](https://pi.dev/packages/pi-agents-team) | Main coordinator with background RPC workers and concise results | Closest direct analogue to team leader and executors |
| [pi-teams](https://pi.dev/packages/@quandev104/pi-teams) | Specialist processes, task board, steering, optional peer messaging | Useful lifecycle evidence; not a reason to add another IDH task store |
| [pi-agent-team](https://pi.dev/packages/@geminixiang/pi-agent-team) | Retained sessions and mailbox-based coordination, domain-neutral runtime | Assignment semantics can stay outside transport code |
| [dynamic-workflows](https://pi.dev/packages/@quintinshaw/pi-dynamic-workflows) | Scripted orchestration, model routing, cost accounting, worktree isolation | Rich orchestration exists; IDH need not reproduce it to display roles |
| [multi-agent skill](https://pi.dev/packages/pi-multi-agent-skill) | Skill and CLI delegation without an added extension tool | Portable contracts need not require one Pi plugin |
| [isolated profiles](https://pi.dev/packages/@centerforagenticai/pi-profile) | Separate agent directories and a status badge | Environment identity differs from IDH work profile |
| [profile-switch](https://pi.dev/packages/pi-profile-switch) | Live resource/model/instruction selection and child-role settings | Changing a resource preset must not silently change responsibility |
| [output-styles](https://pi.dev/packages/pi-output-styles) | Session-persisted style switching | Style can vary while organizational responsibility stays fixed |
| [subscription-router](https://pi.dev/packages/@nredd/pi-subscription-router) | Routes virtual models over subscription quotas | Requested model and access path may change independently |

Additional catalog hits include swarms, deterministic workflows, task graphs,
profile managers, provider adapters, and cross-harness launchers. Their names,
URLs, and descriptions are preserved in the inventory; their implementation
was not assessed. A blanket compatibility claim would exceed this research.

## 4. Alternative solutions

Portability across the author's TUIs is a requirement. Making one runtime's
profile/team system IDH's organizing model is outside the feasible set; the
author rejected that proposed alternative on 2026-11-26. Native mechanisms
remain implementation resources, not competing organizational designs.

### A. Assignment in launch prose only

Scope the MOE rule to interface sessions, require an explicit role in child
briefs, and print it in opening messages and reports. Existing contracts
remain unchanged except where terminology conflicts.

This is the cheapest direct correction and works with ordinary text across
runtimes. It cannot reliably feed a status widget or survive a resume without
reconstructing conversational state. Use it as the manual fallback, not as
proof of a shared instructions/status source.

### B. A small session assignment, carried by existing adapters

Attach role and profile to the runtime session identity. Instructions and
status consume that same assignment. The parent supplies a child's role and
profile; routing resolves model/effort and access path separately. Reuse
existing contracts, session identifiers, and route doors.

This meets the visible-role requirement and makes resume semantics explicit.
It needs adapter work and a small persistence decision. It must not grow into
a permissions engine or a complete orchestration registry.

### C. Stable role and profile for the lifetime of a session

Bind role and profile at session creation, using the same portable contracts
and adapter seams as B. Instructions and status read that binding. A resume
retains it; changing role or profile requires a new session and an explicit
handoff. Model, effort, and access path can still change within the session.
An author takeover starts a new MOE interface session with the child's report
as context; inspecting the child leaves its assignment intact.

This removes live reassignment, its update ordering, and the possibility of
old role instructions remaining active after a status change. It meets the
confirmed interface-MOE and parent-assignment requirements. Its cost is a
handoff whenever responsibility changes: the new session needs a sufficient
brief and cannot rely on the old session's working context being carried
correctly. It is attractive if role changes are rare; B is preferable if
preserving a working conversation through reassignment proves valuable.

## 5. Synthesis and recommendation

Agent recommendation: B, with A as a documented manual fallback. C is a
credible simplification to test before committing to live reassignment.
Both B and C extend the existing profile convention and isolate runtime-specific
mechanics. The choice turns on whether a new session and handoff are an
acceptable cost when responsibility changes; the author has not decided it.

### Vocabulary and selection responsibility

| Concept | Meaning | Selection |
|---|---|---|
| Role | Current responsibility and scope of decisions | Interface: MOE; child: explicit parent assignment |
| Profile | Reusable work contract, including obligations, required tools, verification, deliverable, and style | Parent selects for the task; common MOE contract for the interface |
| Model | Model plus explicit effort identity | Parent uses `/route`; author's explicit choice prevails |
| Access path | Runtime, serving provider/intermediary, and billing mode | Parent uses available route doors; interface launch supplies already selected means |

A profile can support more than one review perspective. An assignment pairs
it with a role and a mission. Role/profile compatibility is explained in the
contract, not implemented as a new Cartesian-product registry. Start with
existing names; avoid inventing an exhaustive role taxonomy before use.

The orchestrator makes the choice using `/route`; the skill is guidance, not
an autonomous deciding service. Profile tool requirements cannot grant tools
that the runtime, parent, or author has withheld. A child reports an
unavailable requirement rather than quietly widening its access.

Example access paths: native Claude Code on a subscription, native Claude
Code on credits, Pi through OpenRouter, Pi through a direct provider API.
Billing is `unknown` when the runtime cannot establish it. Login type alone
must not be reported as proof of the bill actually charged. Model family
remains the existing routing attribute, independent of provider.

### Assignment and lifecycle

The minimum persistent assignment is role, profile reference, and assignment
provenance, keyed by the existing runtime/session identity. Store a parent
reference when it exists. Project and task scope remain in the mission brief;
reuse existing records instead of duplicating them. Requested and observed
model/access information accompany launches and reports where available.
Do not keep a second model catalog inside the role record. Role/profile follow
the mission; observed model and access path can change during that mission.

Proposed behavior, to be evaluated in the pilot:

1. A fresh interface session receives MOE before its opening declaration.
   Interactive versus headless alone is insufficient: an interactive worker
   is still a child, and an unattended root is not necessarily an interface.
   A parentless unattended launch needs an explicit launcher assignment;
   being a root process supplies no MOE default.
2. A parent assigns every child a role and profile. Missing child assignment
   is reported as indeterminate; a skill requiring a known role waits for
   repair by the parent. Ordinary read-only diagnosis can continue.
3. Resume of the same delegated session preserves its assignment. A fork
   explicitly chooses continuing the mission or receiving a new assignment;
   inherited conversation text cannot promote it to MOE.
4. When the author opens a former child as an interface conversation, mere
   UI visibility must not silently reclassify it. The adapter needs an
   explicit takeover boundary; the fresh interface is MOE and the historical
   child assignment remains attributable. This is a lifecycle decision still
   requiring author discussion. Inspection, continuation, and takeover need
   distinct meanings; this draft does not choose their adapter representation.
5. The author, or the delegating parent within its mission, can explicitly
   reassign a worker. The change is declared and reflected in status before
   work under the new assignment. Reassignment explicitly retains or replaces
   the profile, and changed obligations reach the worker before it resumes.
   The worker never promotes itself. An
   interface session stays MOE; author instruction changes its mission, not
   its interface role.
6. Reassignment does not enlarge permissions, budget, or project scope, nor
   remove review-independence requirements. A reviewer cannot independently
   approve work it previously produced under another role.

For an interface opening, retain phase/model/effort and render MOE. For a
child's report, identify its assigned role and profile. The status displays
role first; profile and access path may fit in an expanded view. Unsupported
status customization gets an explicit textual declaration and a documented
UI limitation; the adapter must not claim widget parity it lacks.

### A common contract at every worker boundary

The skill declares the work it needs, its deliverable, containment, and any
independence or author-presence requirement. The current agent owns that
invocation. When a separate worker is needed, the parent assigns role and
profile, uses `/route` to choose means, and supplies the mission brief. The
skill name and the act of spawning do not change the parent's role. Opening
a review does not make MOE a reviewer; launching a verifier does not make a
reader a team leader.

| Boundary | Assignment behavior | Representative uses |
|---|---|---|
| Inline skill call | Caller retains role and profile; load the procedure | `hunt inline`, ordinary skill composition |
| New runtime child | Parent explicitly assigns role/profile before execution | Default `hunt` coder, release audit workers, literature readers |
| Forked skill context | Invoker supplies an explicit assignment for the new context; copied history supplies context, not authority | `gaze`, `verify-adherence`, `verify-gate` |
| Detached CLI or model-backed helper | Launch prompt carries the work contract; existing run/stage identity attributes the worker when no persistent session ID exists | Gaze seats, manuscript reader and verifier |
| Indirect composition | Preserve the caller assignment across inline edges; apply the same contract at the eventual creation boundary | `external-peer-review` through `manuscript-review` |
| Resume, retry, or follow-up | Refer to the existing assignment and retain its provenance; a replacement worker receives an explicit assignment | Semantic-review retries, reviewer/verifier continuation |
| Peer coordination | Message or tool availability does not confer a parent role or transfer responsibility | Runtime messaging and cooperation extensions |

Each boundary has a named owner for the brief and acceptance of results.
Existing result records retain completion, identity, and unavailable evidence;
no new universal worker registry or task store is proposed. A direct model
call carrying an autonomous review task is within scope even if hidden behind
a Python helper. A non-agent service operation is not reclassified as a child
merely because it calls a remote tool.

Role-dependent procedures inspect the assigned role when responsibility
changes their behavior. Other skills simply preserve it. This does not add
a mandatory role check to every tool call or skill entry. A worker role may
request a specialist when its contract permits; it need not become a team
leader. Existing no-recursion and independence restrictions remain: gaze
seats do not start another review, and an author-facing approval cannot move
to a child. Role metadata never authorizes delegation that the runtime,
mission, or skill forbids.

`/raid` is one application of this contract. Both MOE and team leader can
invoke it, while retaining their assignment. Where substantial execution
requires team leads, MOE delegates bounded work to them; a team leader directs
executors and reports to its parent. There remains one owner of selection,
sequencing, and landing for each raid. The pilot checks this arrangement
alongside direct specialist calls and conditional review, rather than making
raid the architecture for every skill.

### Cost and reversibility

These are the drafting agent's planning estimates, not measured durations or
provider quotes. They exclude broad deployment to every surveyed product.

| Option | Author time | Agent work | Incremental USD | Undo |
|---|---|---|---|---|
| A | 15–30 minutes | 1–3 hours | Subscription quota; metered cost not estimated | Revert prose changes |
| B | 30–60 minutes of decisions/trial review | 1–2 days for a minimal contract and initial adapter trials; full caller migration not estimated | Subscription quota plus any explicitly selected metered route; no defensible dollar estimate yet | Remove assignment/display wiring; retain common contracts |
| C | 30–60 minutes to assess handoff behavior | Same initial adapter work as B; omits live reassignment but adds a handoff trial, net saving unmeasured | Subscription quota and any selected metered route; handoff overhead unmeasured | Retain bindings and add reassignment later if the trial warrants it |

The main uncertainty is adapter lifecycle and display support, not vocabulary.
A dollar budget requires a concrete route, token estimate, and billing mode;
this note does not manufacture one from the model name.

## 6. Implementation plan

No implementation begins from this proposed draft. Each later phase is a
separate sign-off unit; implementation tickets, if requested before note
acceptance, carry `needs-human`.

1. **Contract and examples.** Resolve takeover/fork semantics with the author;
   define interface MOE, parent assignment, profile/style, and missing-state
   behavior. Compare a fresh-session handoff (C) with in-session reassignment
   (B) before selecting the lifecycle contract. Correct universally applied MOE wording and the literal opening
   example together. Prove the examples have one unambiguous role without a
   new permissions taxonomy.
2. **One adapter trial.** Extend the existing session mechanism minimally;
   choose storage only after inspecting the actual lifecycle payloads. Feed
   instructions and status from the same attribution. Prove fresh interface,
   child, resume, fork, reassignment, and unknown-state cases. Preserve a
   manual textual route for runtimes without the required seam.
3. **Skill integration by boundary.** Use the complete local inventory to
   identify each creation boundary and any shared helper that can carry its
   assignment. Trial a direct child (`hunt`), a forked skill and review seats
   (`gaze`), a conditional semantic worker (`verify-adherence`), release or
   literature fan-out, and the reader/verifier stages hidden behind
   `manuscript-review`. Exercise an indirect composing caller as well. Retain
   a no-worker path and the author-facing restriction of `paper` /
   `update-publist` as controls. Include `/raid` under both MOE and team leader
   without duplicating its ownership. Child outcomes must include completed,
   skipped, unavailable, resumed, and replaced where the existing workflow
   supports them. Share the contract; keep each skill's acceptance rules.
   Partition later migration merge requests by shared boundary/helper and
   behavior proved, not one automatic merge request per catalog entry.
4. **Cross-runtime portability.** Demonstrate Claude Code, Codex, and the
   selected installed Pi extension separately, recording versions, native
   precedence, and missing UI surfaces. Vibe, Hermes, Aider, and OpenHands
   remain surveyed designs unless separately selected for deployment.
5. **Trial review.** Reconcile the inventory against every changed or deferred
   launch path; record selected and untested paths explicitly. A passing raid
   trial alone does not establish catalog coverage. During the initial pilot,
   report assignment conflicts
   without adding an automatic blocking guard. Missing attribution still
   prevents role-dependent orchestration by the ordinary contract described
   above; observe-only concerns mismatch detection, not permission to invent
   an assignment. Assess whether role display
   matches injected instructions, resumes preserve responsibility, and the
   parent knows what route actually ran. A positive control intentionally
   supplies an inconsistent assignment. A full success also needs an ordinary
   correct launch to remain usable. Retain only machinery the evidence needs.

## Review

Two read-only advisory reviews ran on 2026-11-26 through native Codex child
sessions, `design_advisor` and `design_kiss`. Both reported OpenAI family;
their exact model IDs were not exposed. They are same-family advisory
reviews, **not an independent, lineage-decorrelated pair**. The template's
decorrelation requirement remains outstanding before final acceptance. The
available host spend declaration lists OpenAI, Mistral, and padme, not
Anthropic; this draft did not launch an unlisted Anthropic door. No external
review was simulated. No author acceptance is implied.

Neither reviewer identified a blocking defect. Their findings and dispositions:

| Finding | Disposition in this draft |
|---|---|
| Inspection versus takeover could conflict with interface-MOE | Explicitly remains an author discussion; inspection/continuation/takeover distinction named |
| Reassignment could leave an incompatible old profile | Requires explicit retain/replace and delivery of changed obligations |
| Raid could duplicate orchestration recursively | One owner for selection, sequencing, and landing; leaders receive bounded work |
| Unattended parentless roots lacked an assignment rule | Launcher must assign; root status does not imply MOE |
| Missing-role wait and observe-only trial appeared inconsistent | Contract stops role-dependent orchestration; pilot adds no automatic mismatch guard |
| Scratch collector used hardcoded output/date and ran on import | Filed collector gets `--output`, current UTC date, atomic write, and main entry point |
| Persistent assignment and observed route could be conflated | Their different lifecycles are now explicit |

Verification: all local Markdown targets resolve; catalog page receipts and
candidate uniqueness were checked; known-package positive controls fired.
The collector's argument interface and extraction were checked separately;
no runtime-role implementation or runtime integration test was performed.

Initial KISS pass by the drafting agent: omit a persona registry, a new task
store, a role-to-model table, and a permissions graph. Reuse contracts, route
doors, session IDs, and native UI points. Leave transport choice to adapters.

Author correction, 2026-11-26: the original option C (adopting a runtime's
profile/team system) was rejected as a nonstarter. It violated the portability
premise and did not earn a place among feasible alternatives. Section 4 now
compares a stable session binding with live reassignment, and the cost table
and trial plan follow that comparison. This revision follows the two reviews
above; neither reviewer assessed the replacement option C.

Author scope correction, 2026-11-26: the design must cover all skills that may
use subagents. Raid is the historical motivating case, not a special
architectural case. A complete local skill inventory now informs the common
boundary contract and the integration trial matrix. This expansion postdates
the two advisory reviews recorded above; their findings do not constitute
review of this expanded scope.
