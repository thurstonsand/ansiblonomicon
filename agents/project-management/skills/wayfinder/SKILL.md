---
name: wayfinder
description: Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets, and resolve them one at a time until the way to the destination is clear.
disable-model-invocation: true
---

# Wayfinder

A loose idea has arrived, too big for one agent session, and wrapped in fog: the way from here to the **destination** isn't visible yet. Wayfinding is about finding that way, not charging at the destination. This skill charts the way as a **shared map** under `docs/wayfinding/`, then works its **decision tickets** (questions whose resolution is a decision, not slices of a build to execute) one at a time until the route is clear.

The destination varies per effort, and naming it is the first act of charting: it shapes every ticket. It might be a spec to hand off and iterate on (which typically lands as a `/grill-me` Gate 2 design doc in `docs/designs/`), a decision to lock before planning starts, or a change made in place like a data-structure migration. The map is domain-agnostic: engineering work, course content, whatever fits the shape.

## Plan, don't do

Wayfinder is **planning** by default: each ticket resolves a decision, and the map is done when the way is clear, with nothing left to decide before someone goes and does the thing. Wayfinder ends where `/grill-me`'s Gate 3 (execution planning) begins. The pull to just do the work is usually the signal you've reached the edge of the map and it's time to hand off. An effort can override this in its **Notes**, carrying execution into the map itself, but absent that, produce decisions, not deliverables.

## Refer by name

Every map and ticket is a markdown file with a **name**: its title. In everything the human reads (narration, the map's Decisions-so-far), refer to it by that name, never by a bare number or slug. A wall of `01-`, `02-`, `03-` is illegible; names read at a glance. The number and path don't vanish; a name wraps its relative link, but they ride _inside_ the name, never stand in for it.

## The Map

Each effort lives in its own directory:

```sh
docs/wayfinding/<effort-slug>/
  map.md               # the canonical artifact
  tickets/
    01-<slug>.md
    02-<slug>.md
  research/            # findings from research tickets
  prototypes/          # self-contained artifacts from prototype tickets
```

The map is an **index**, not a store. It lists the decisions made and points at the tickets that hold their detail; a decision lives in exactly one place, its ticket, so the map never restates it, only gists it and links.

### The map body

The whole map at low resolution, loaded once per session. Open tickets are **not** listed: they live in `tickets/`, found by the frontier script.

```markdown
# <effort name>

## Destination

<what reaching the end of this map looks like: the spec, decision, or change this effort is finding its way to. One or two lines; every session orients to it before choosing a ticket.>

## Notes

<domain; skills every session should consult; standing preferences for this effort>

## Decisions so far

<!-- the index: one line per closed ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [<closed ticket name>](tickets/NN-slug.md): <one-line gist of the answer>

## Not yet specified

<!-- see "Fog of war": in-scope fog you can't ticket yet; graduates as the frontier advances -->

## Out of scope

<!-- see "Out of scope": work ruled beyond the destination; closed, never graduates -->
```

### Tickets

Each ticket is a file under `tickets/`, numbered `NN-<slug>.md` in creation order; the number is its identity. Its body is the question, sized to one focused agent session:

```markdown
---
status: open
type: grilling
blocked-by: []
---

# <ticket name>

## Question

<the decision or investigation this ticket resolves>
```

`type` is one of `research`, `prototype`, `grilling`, `task` (see [Ticket Types](#ticket-types)).

Blocking lives in `blocked-by:`, a list of ticket numbers. A ticket is **unblocked** when every ticket blocking it is closed; the **frontier** is the open, unblocked, unclaimed tickets: the edge of the known. The skill ships a script, [scripts/frontier.py](./scripts/frontier.py), that reads every ticket's frontmatter and prints the frontier:

```sh
/usr/bin/python3 <skill-dir>/scripts/frontier.py docs/wayfinding/<effort-slug>
```

Assume sessions work the map in parallel. A session **claims** a ticket by setting `claimed: <who>` in its frontmatter, **first**, before any work, so concurrent sessions skip it. An open ticket with no `claimed:` field is unclaimed.

The answer isn't drafted in the body: it's appended as a `## Resolution` section when the ticket closes (see [Work through the map](#work-through-the-map)). Assets created while resolving a ticket are linked from the resolution, not pasted in. A grilling ticket that produces a design doc leaves it in `docs/designs/` and links it.

## Ticket Types

Every ticket is either **HITL** (human in the loop, worked _with_ a human who speaks for themselves) or **AFK**, driven by the agent alone. A HITL ticket only resolves through that live exchange; the agent never stands in for the human's side of it (a grilling agent that answers its own questions has broken this).

- **Research** (AFK): Reading documentation, third-party APIs, or local resources like knowledge bases to surface a fact a decision waits on. Usually resolved by a **subagent** for context isolation and parallelism (see [Burn down research](#burn-down-research)), or directly when it's a single quick lookup. Use when knowledge outside the current working directory is required.
- **Prototype** (HITL): Raise the fidelity of the discussion by making a cheap, rough, concrete artifact to react to. Usually code that answers the question and never ships, sometimes an outline or a rough take where prose is the thing being judged. Follow `references/prototype.md` whenever code is involved; it covers both branches and how to capture the result. Use when "how should it look" or "how should it behave" is the key question.
- **Grilling** (HITL): Conversation via the /grill-me skill, a Gate 1 session scoped to this ticket's question. The default case.
- **Task** (HITL or AFK): Manual work that must happen before a _decision_ can be made: nothing to decide, prototype, or research, but the discussion is blocked until it's done. Signing up for a service so its API can be judged, provisioning access, moving data so its shape can be seen. This is the one type that _does_ rather than decides, and it earns its place by unblocking a decision, not by delivering the destination. The agent drives it alone where it can (AFK); otherwise it hands the human a precise checklist (HITL). Resolved when the work is done; the answer records what was done and any resulting facts (credentials location, new URLs, row counts) later tickets depend on.

## Fog of war

The map is _deliberately_ incomplete: don't chart what you can't yet see. Beyond the live tickets lies the **fog of war**: the dim view of decisions and investigations you can tell are coming but can't yet pin down, because they hang on questions still open. Resolving a ticket clears the fog ahead of it, graduating whatever's now specifiable into fresh tickets, one at a time, until the way to the destination is clear and no tickets remain.

The map's **Not yet specified** section is where that dim view is written down: the suspected question, the area to revisit later. It's the undiscovered frontier _toward_ the destination: everything here is in scope, just not sharp enough to ticket. Write as loosely or as fully as the view allows; it doubles as a signpost for collaborators reading where the effort is headed.

**Fog or ticket?** The test is whether you can state the question precisely now, _not_ whether you can answer it now.

- **Ticket when** the question is already sharp, even if it's blocked and you can't act on it yet.
- **Not yet specified when** you can't yet phrase it that sharply. Don't pre-slice the fog into ticket-sized pieces: it's coarser than a ticket, and one patch may graduate into several tickets, or none, once the frontier reaches it.

**Not yet specified** excludes what's already decided (Decisions so far), what's already a live ticket, and what's out of scope (the next section).

## Out of scope

Fog only ever gathers _toward_ the destination. The destination fixes the scope, so work beyond it is **out of scope**: it isn't fog, and it doesn't belong in **Not yet specified**. It gets its own **Out of scope** section on the map: work you've consciously ruled out of _this_ effort. Scope, not sharpness, lands it here.

Out-of-scope work never graduates (the frontier stops at the destination), so it returns only if the destination is redrawn, and then as a fresh effort, not a resumption.

Ruling something out of scope is a scoping act, not a step on the route. When a ticket that already exists turns out to sit past the destination (mis-scoped in while charting, or exposed by a resolution), **close it** (a closed ticket is unambiguously off the frontier) and leave one line in the **Out of scope** section: the gist plus why it's out of scope, linking the closed ticket. It stays out of **Decisions so far**, which records the route actually walked; a scope boundary isn't a step on it.

## Burn down research

Research is AFK. When a research ticket needs broad reading, external sources, or parallel fan-out alongside other tickets, dispatch a **subagent** with a fresh context window per ticket and carry on (claim each ticket before dispatching so no other session picks it up). For a single targeted lookup that fits cleanly in one or two reads, you can resolve it directly.

The subagent investigates against **primary sources** (official docs, source code, specs, first-party APIs), never a secondary write-up of them, following every claim back to the source that owns it. It writes its findings to `docs/wayfinding/<effort-slug>/research/<slug>.md`, citing each claim's source, then appends the ticket's `## Resolution` linking that file, closes the ticket, and reports back. The dispatching session appends the Decisions-so-far line when the report arrives: the map has one writer.

Research tickets are the one exception to one ticket per session: fire as many as the frontier holds, in parallel.

## Invocation

Two modes. Either way, **never resolve more than one ticket per session**, with the exception of research tickets.

### Chart the map

User invokes with a loose idea.

1. **Name the destination.** Run a `/grill-me` session (Gate 1 only) to pin down what this map is finding its way to: the spec, decision, or change. The destination fixes the scope, so it's settled first.
2. **Map the frontier.** Continue `/grill-me`, **breadth-first** this time: the design tree you are walking spans the whole effort, so fan out across it rather than going deep on any one thread, surfacing the open decisions and the first steps takeable now. Stay in Gate 1: charting surfaces decisions, it doesn't design them. **If this surfaces no fog** (the way to the destination is already clear, the whole journey small enough for one session) you don't need a map. Stop and ask the user how they'd like to proceed.
3. **Create the map** at `docs/wayfinding/<effort-slug>/map.md`: Destination and Notes filled in, Decisions-so-far empty, the fog sketched into **Not yet specified**.
4. **Create the tickets you can specify now** under `tickets/`, numbering them in creation order and wiring `blocked-by` as you go. Wiring sorts them into the frontier and the blocked; everything you can't yet specify stays in the fog: the **Not yet specified** section.
5. **Fire the research subagents.** For each `research` ticket you just created, spin up a subagent with a fresh context window to resolve it in parallel, and record their resolutions on the map as they report.
6. Stop. Charting the map is one session's work; do not also resolve the tickets a human has to answer.

### Work through the map

User invokes with a map (path or effort name). A ticket is **optional**: without one, you pick the next decision, not the user.

1. Load the **map**: the low-res view, not every ticket body.
2. Choose the ticket. If the user named one, use it. Otherwise run [scripts/frontier.py](./scripts/frontier.py) and take the first frontier ticket. **Claim it**: set `claimed:` before any work.
3. Resolve it. **Zoom as needed**: read the full body of any related or closed ticket on demand; invoke the skills the `## Notes` block names. If in doubt, use `/grill-me` (Gate 1).
4. Record the resolution: append the answer as a `## Resolution` section, set `status: closed`, and **append a context pointer** to the map's Decisions-so-far.
5. Add newly-surfaced tickets, dispatching a subagent for any `research` ticket among them; graduate any fog the answer has made specifiable, clearing each graduated patch from **Not yet specified** so it lives only as its new ticket. If the answer reveals a ticket (this one or another) sits beyond the destination, **rule it out of scope** rather than resolving it on the route. If the decision invalidates other parts of the map, update or delete those tickets.

The user may run unblocked tickets in parallel, so expect other sessions to be editing the map concurrently: the `claimed:` field is how they stay out of each other's way.
