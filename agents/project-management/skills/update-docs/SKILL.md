---
name: update-docs
description: Use at the end of a unit of work, before commit or PR, to verify related documentation matches the new state
---

# Updating Documentation for Changes

Verify that documentation affected by the current unit of work matches the new state, without turning the pass into a general docs cleanup.

## Scope

Scope to the changes for this unit of work—staged, working tree, or branch commits, depending on the context in which you're called. Do not fix unrelated stale documentation in this pass; note it separately when you finish.

## Documentation Categories

- **Design docs**: historical decision artifacts, not evergreen current-state docs. Once accepted, do not edit the body just because implementation drifted. Only update the body during the first-pass implementation of that specific design if an intended decision changed before settling; for older design docs, status (`Rejected`, `Superseded by <newer design>`) is the only normal update.
- **Agent docs** (skills, on-demand references): update when the change alters commands agents should run, repo conventions or workflows, deployment assumptions, or known hazards. Keep them directive and practical.
- **Always-loaded guidance** (`AGENTS.md`, `CLAUDE.md`, and `@path` files they pull in): never edit them directly and never propose additions to them. If the change leaves an existing statement in them wrong or outdated, propose the correction to the user and wait for approval; apply only what they approve.
- **User docs** (READMEs, guides, examples, manifests): update when user-visible behavior, configuration, commands, APIs, installation, deployment, or troubleshooting changed. Leave out internal architecture detail unless users need it to make decisions.

## Deciding What to Change

Check both nearby docs for the touched modules and cross-references across the repo for changed commands, flags, config keys, APIs, or concepts.

Update a doc when a reader relying on it would be misled, surprised, or missing information needed to use or maintain the change. Skip internal refactors with no documented behavior change, bug fixes that restore documented behavior, and unrelated stale content.

Match each document's audience, tone, structure, and level of detail. Describe the current state directly (no "previously X, now Y" changelog phrasing outside actual changelogs). If the right update is large or contentious, report the gap instead of guessing.
