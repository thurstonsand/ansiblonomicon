---
name: gc
description: Review local docs and create a git commit or pull request. Use when committing changes with documentation review, or opening a PR.
---

# Git Commit with Documentation Review

Wrap up a unit of work cleanly: keep affected documentation aligned with the changes, then commit them (or open a pull request).

1. **Align documentation**: load and follow `update-docs` for the changes being committed, so design docs, always-loaded guidance, and user/agent docs follow their boundaries.
2. **Commit**: load and follow `commit-msg` to commit the work together with any resulting doc updates—amending when iterating on an existing commit or adjusting a draft PR before publish.

If the user asks to open a pull request instead of (or after) committing, follow [references/pr.md](./references/pr.md).
