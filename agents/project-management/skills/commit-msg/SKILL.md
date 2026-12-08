---
name: commit-msg
description: Generate descriptive commit messages by analyzing changes. Use when committing code, amending a commit, or writing commit messages.
---

# Git Commit Helper

## Purpose

Commit messages are trust artifacts. A well-written commit should give the reader enough context to decide whether they need to review the code at all. Capture intent, decisions, and verification, not just what files changed.

## History Preferences

- **Keep changes scoped to the work.** Leave unrelated working-tree modifications out of the commit.
- **Amend while iterating.** When iterating back and forth on changes that already landed in a commit—or adjusting a PR that is still in draft before it's published—prefer amending the commit (and updating its message to match the combined change) rather than piling up fixup commits.

## Commit Message Format

```text
<type>(<scope>): <summary>

Why: <problem solved or request fulfilled>
Approach: <what was done and key decisions made>
Verified: <how correctness was confirmed>

[Tradeoffs: <alternatives considered, things intentionally left out>]
[Breaking: <what breaks and migration path>]
```

- **Header**: conventional commits (`feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`), imperative mood, under 50 characters. Use `!` for breaking changes (`feat(api)!: ...`).
- **Why**: one or two sentences explaining the motivation so someone outside this conversation understands what was broken, missing, or requested.
- **Approach**: what changed and _why that way_—non-obvious decisions, patterns chosen, and scope boundaries. Preserve reasoning that would otherwise disappear after this session.
- **Verified**: concrete evidence (tests run, commands verified, manual checks) or honest limits when verification was partial.
- **Tradeoffs / Breaking (optional)**: include only when there was a deliberate choice between real alternatives or a breaking change with a migration path.

## Proportionality

Match message depth to change significance. A dependency bump doesn't need a Tradeoffs section; an architectural change deserves the full structure.
