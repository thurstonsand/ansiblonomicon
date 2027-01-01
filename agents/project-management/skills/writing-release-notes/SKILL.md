---
name: writing-release-notes
description: Use when preparing the release notes of a project, or when adding, editing, or reviewing entries in its CHANGELOG.md, RELEASE.md, or GitHub releases.
---

# Writing release notes

Write in the style of [Pi's changelog](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/CHANGELOG.md), but shorter: one line per change, saying what the user will notice.

At release, treat the entries already under Unreleased as a draft. Judge each one against the changes since the last release: keep it, reword it, combine it with another, or delete it. Then add what is missing. You are done when every entry and every change has been judged. Keep any wording the user gave you, and show them the finished notes before you release.

- Group entries under `### Breaking Changes`, `### Added`, `### Changed`, `### Fixed` and `### Removed`. Leave out empty sections, and any summary above them unless the repo's release skill asks for one.
- Start an addition with "Added" and a fix with "Fixed" and the symptom the user saw. End entries without a period.
- Keep what the user needs in order to upgrade or use the change: a new minimum version, a setting or key, the replacement for something removed.
- Cut causes, implementation, edge cases and limits, even when they are true and useful. They belong in the docs or the commit.
- Leave out changes no user would notice, such as refactors, tests, CI and routine dependency updates. Write one entry for several commits that make up one change.
- Link the issue and thank outside contributors at the end of the line: `([#118](URL), thanks [@name](URL))`.
- Leave the notes of published versions as they are.

Some repos have no changelog, and GitHub generates their notes from commits. When you cut a release there, write the notes yourself and replace the generated ones with `gh release edit vX.Y.Z --notes-file FILE`.
