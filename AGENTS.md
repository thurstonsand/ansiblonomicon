# AGENTS.md

Ansiblonomicon is a central store of all of my computer configurations, administered through native mise capabilities and terraform. It strives to be declarative, and reconciles real state towards the configured one in the repo. It covers my personal and work laptops, a NAS, my router, and the Cloudflare edge in front of all of them.

## Project context

See @CONTEXT.md for project vocabulary.

## Ethos

I came here from nix, home-manager, and NixOS. I loved writing configuration once and having it work the same on every machine, and starting afresh with an almost fully configured system. I left because the strictness was stifling: deployed files were read-only, and the language was esoteric. This repo is my way of getting the same outcome by more lenient means, through mise.

- i want developer-focused state in the repo wherever it's practical. Applications that sync their own settings, or keep them somewhere awkward like plists, can stay out; don't contort the repo to chase them
- lean first on platform-native behavior, whether at the OS, harness, or vendor level, and fall back to managing our own machinery where not sufficient
- i ride the latest version and fix breakage when it comes; a pin needs a reason
- keep it lean: remove what I don't use, including dead hosts and config, and keep what I do.

## Ground rules

- reconciliation over execution: I want to declare my desired state and have the system align with it; this means minimize one-way operations and make reruns idempotent
- capabilities for clean abstractions: group native mise resources by the system they own; extend the existing owner before adding another
- everything lives in one place and takes one path: one shared file with branches over per-host copies, settings in one system or none, one way to update
- write it once, above any single tool. That holds for machines and for agent harnesses alike: the harness layer exists so I can move to the next hot thing without rebuilding my setup

## Executor

Personal integrations live behind this repo's Executor MCP (not enabled globally in other projects): messages across networks (Beeper), Google (Gmail, Calendar, Drive, Docs, Sheets, Slides, Tasks, Contacts), Apple Photos and Reminders, Home Assistant, Prusa (Prusa Connect printer/spools, Printables, EasyPrint, pod153's nurb CAD workbench, and PrusaLink G-code uploads), Google Colab, anypod (personal podcast RSS feed), travel (Google Maps and Nausea's Tesla navigation), Readwise Reader, Parcel Tracking, Parallel/Firecrawl web research, and X. When a task touches any of these, start with Executor's `skills({})`.

## Development Guidelines

See @DEV.md for style and commands.

## One-time: recheck pi downgrade pins (work machine only)

The `downgrade` branches of `thurstonsand/pi-permissions` and `thurstonsand/pi-librarian` pin packages the work machine's npm mirror did not serve yet. Their recheck dates have passed. Only the work machine can see that mirror, so on any other machine leave this section alone. If a check cannot finish, leave this section in place and report what blocked it.

Pins as of this note (each branch's `PINS.md` is the source of truth; read it first):

| Repo           | Package                  | Pinned    | Recheck after |
| -------------- | ------------------------ | --------- | ------------- |
| pi-permissions | `web-tree-sitter`        | `0.26.8`  | 2026-12-04    |
| pi-permissions | `brace-expansion`        | `5.0.12`  | 2026-12-04    |
| pi-permissions | `node-addon-api`         | `8.9.1`   | 2026-12-04    |
| pi-permissions | `minimatch`              | `10.2.6`  | 2027-01-03    |
| pi-librarian   | `@octokit/core`          | `7.0.7`   | 2026-12-04    |
| pi-librarian   | `@octokit/graphql`       | `9.0.4`   | 2026-12-04    |
| pi-librarian   | `@octokit/request`       | `10.0.13` | 2026-12-04    |
| pi-librarian   | `@octokit/request-error` | `7.1.1`   | 2026-12-04    |
| pi-librarian   | `@octokit/endpoint`      | `11.0.4`  | 2026-12-04    |
| pi-librarian   | `json-with-bigint`       | `3.5.11`  | 2026-12-04    |

Check `minimatch` now too, even though its recheck date is later. For each repo:

1. Clone it or use an existing checkout. Make sure the worktree is clean, then run `git fetch origin main downgrade`, `git switch downgrade`, and `git merge --ff-only origin/downgrade`. Record `git rev-parse origin/downgrade` for the push lease. Read `PINS.md` and the branch's own one-time recheck section in `AGENTS.md`, which has repo-specific detail (pi-permissions' `$minimatch` override, pi-librarian's `.agents/skills/downgrade-rebase/SKILL.md`).
2. For each pinned package, read the exact versions `origin/main` resolves from `git show origin/main:package-lock.json`. Do not trust `PINS.md` for this; main moves. Then list what the mirror serves with `npm view <pkg> versions --json --registry "$(npm config get registry)" --prefer-online`, and confirm the tarball with `npm cache add <pkg>@<version> --cache "$(mktemp -d)" --prefer-online`. An auth or network error blocks the check; it does not mean the version is missing.
3. Where the mirror serves main's version, drop the pin: restore main's range in `package.json`, remove the override, and delete the `PINS.md` row. Where it serves something newer than the pin but not main's version, raise the pin to the newest served version that main's range admits, or the newest served version if the range admits none. Where it serves nothing newer, keep the pin. Refresh the `main wants` column for every remaining row, set `Pinned on` to today for raised pins, and set `Recheck after` to two months from today for every remaining row. Update or remove the prose under the table to match.
4. Regenerate the lockfile from main's: `git show origin/main:package-lock.json > package-lock.json`, then `npm install --package-lock-only --ignore-scripts`, `npm dedupe --package-lock-only`, and `npm ci --prefer-online`. Run `npm ls <pkg> --all` for every package in the table: a kept or raised pin must be the only version of that package, and a dropped pin must resolve to a version the mirror serves. Run `mise run check`.
5. Delete the branch's own one-time recheck section from its `AGENTS.md`; this section replaces it. Keep the branch's history as its skill or `AGENTS.md` describes (pi-permissions amends its single downgrade commit; pi-librarian rebases its pin commit onto main). Push only `downgrade` with `git push --force-with-lease=refs/heads/downgrade:<recorded-sha> origin downgrade`. Confirm the remote tip has the new pins and no recheck section.

Once both repos are pushed, delete this whole section from ansiblonomicon's `AGENTS.md`, then commit and push that change to `main`.

## One-time: finish retiring `no-chat-comments`

The `no-chat-comments` hook/extension was removed from the repo, with temporary `[[absent]]` entries in `bootstrap/capabilities/agent-harness/configuration/assets.toml` and hook-pruning lines in `configuration/codex.py` and `configuration/agy.py` to clean up already-provisioned hosts.

Remaining hosts to reconcile (`mise agent-harness` on each):

- [x] `pod042`
- [ ] `no9-type-s`
- [ ] `pod153`
- [ ] `ML-DFC6YK6VJQ` (work machine)

When you run on one of the remaining hosts above:

1. Run `mise agent-harness` and confirm the `no-chat-comments` symlinks and hook entries are gone.
2. Mark that host checked off in this list (commit and push to `main`).
3. Once every box above is checked, delete the four `no-chat-comments` `[[absent]]` entries from `bootstrap/capabilities/agent-harness/configuration/assets.toml`, delete `retired_hook_commands` pruning from `bootstrap/capabilities/agent-harness/configuration/codex.py`, delete `hooks.pop("no-chat-comments", None)` from `bootstrap/capabilities/agent-harness/configuration/agy.py`, delete this whole section from `AGENTS.md`, run `mise run check`, and commit and push to `main`.
