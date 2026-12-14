---
name: code-review
description: 'Review a change. Use when the user wants to review a branch, a commit range, work-in-progress changes, or asks to "review since X".'
---

# Code Review

Two-axis review of a change in a single fresh-context reviewer:

- **Standards**: does the code conform to this repo's documented standards and sound design/testing practice?
- **Spec**: does the code faithfully implement the agreed plan or design?

Run the review in a **fresh-context reviewer** (`code-review` agent where your harness has one, otherwise a subagent using Gemini 4 Neon where model selection is supported) so the author's assumptions don't bleed into the review. Keep the two axes in separate `## Standards` and `## Spec` sections and do not merge or rerank findings across them.

## Process

### 1. Pin the scope

Whatever the user said is the scope: uncommitted changes, staged changes, or everything since a fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base), `git diff HEAD` for uncommitted, or `git diff --staged` for staged. Also note the list of commits via `git log <fixed-point>..HEAD --oneline`.

### 2. Identify the spec source

Look for the agreed plan or design, in this order:

1. The plan from the current conversation, or a path the user passed as an argument.
2. A design doc under `docs/designs/` or a ticket under `docs/wayfinding/` matching the branch name or feature.
3. If nothing is found, ask the user where the spec is. If they say there isn't one, report "no spec available" under `## Spec`.

### 3. Identify the standards sources

`AGENTS.md`, `DEV.md`, and `CONTEXT.md`, at the repo root and in the directories the diff touches, plus anything else in the repo that documents how code should be written.

On top of whatever the repo documents, the Standards axis carries this **baseline**:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic, never a hard violation. Skip anything tooling already enforces.

**Structural smells (examples):** flag high-cost design friction—such as duplicated logic across hunks, feature envy, data clumps, primitive obsession, repeated switches on the same discriminator, shotgun surgery, divergent change, speculative generality, deep message chains, or middle-man pass-throughs—only when they create concrete maintenance or correctness cost in this change.

**Test smells:**

- **Implementation-coupled test**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface); it breaks when you refactor but behavior hasn't changed. → test through the public interface.
- **Tautological test**: the assertion recomputes the expected value the way the code does, or a mock or fixture supplies the very behaviour being asserted, so it passes by construction and can never disagree with the code. → take the expected value from an independent source of truth: a known-good literal, a worked example, the spec; let the real code produce the behaviour.
- **Vacuous negative test**: a rejection or denial test that passes for the wrong reason: a different guard fires, or the input never reaches the path it claims to cover. → assert the specific reason, and feed it input that clears every other guard.
- **Unproven regression test**: a bug-fix test with no evidence it fails on the pre-fix code; it may prove the mock, not the fix. → show it failing at the parent commit for the intended reason.
- **Redundant test**: re-asserts a contract another test already owns, often the same scenario replayed at every layer it crosses. → keep one owner at the strongest boundary; extend a table case instead of adding a sibling.
- **Test-only seam**: an export, flag, wrapper, or hook that no production caller uses, added so a test can reach in. → test through the real boundary and delete the seam. Injected dependencies that production also passes are not seams.

### 4. Spawn the reviewer

Start one fresh-context reviewer with:

- The full diff command and commit list.
- The list of standards-source files from step 3, plus the **test smells** above (the reviewer has no other access to them).
- The path or contents of the spec (or note that no spec is available).
- This shared risk guidance:

> For each finding, identify the triggering condition, the evidence that it can occur in supported use, and the consequence. Distinguish likelihood from confidence: an uncommon failure can be well established; a common-looking failure can be unproven. State material uncertainty rather than inventing a frequency. A short “Trigger → consequence; evidence” explanation is enough; use prose rather than numeric scores.
>
> For heuristic smells, explain the concrete maintenance or correctness cost in this change; naming the smell alone is insufficient. Omit concerns that depend solely on hypothetical future requirements or states already excluded by an enforced contract. Keep explicit spec and documented-standard violations visible even when their practical impact is small. Credible security or irreversible data-loss risks deserve attention even when uncommon.

- The brief: "Return two separate sections—`## Standards` and `## Spec`—without merging or reranking findings across them. Under `## Standards` (under 400 words), report per file/hunk: (a) every place the diff violates a documented standard, citing file + rule; (b) any high-cost structural smell or test smell you spot, naming it and quoting the hunk; (c) for each new or changed test, the credible regression that makes it fail (if you can't name one, or existing coverage already catches it, report that). Distinguish hard documented-standard breaches from judgement calls; documented repo standards override baseline smells, and skip anything tooling enforces. Under `## Spec` (under 400 words, or 'no spec available' if none was supplied), report: (a) requested requirements missing or partial; (b) unasked-for behaviour (scope creep); (c) requirements that look wrong, quoting the spec line for each finding."

### 5. Report

Present the reviewer's `## Standards` and `## Spec` sections verbatim or lightly cleaned, without merging or reranking across axes.

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes: that's the reranking the separation exists to prevent.

## Why two axes

A change can pass one axis and fail the other:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the plan asked but breaks the project's conventions → **Spec pass, Standards fail.**

Reporting them separately stops one axis from masking the other.
