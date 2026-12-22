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

## Development Guidelines

See @DEV.md for style, commands, and Executor integrations.

## One-time: move the work machine to mise's fnox grants

Only for `ML-DFC6YK6VJQ`; every other host leaves this section alone. Tasks now get their secrets from mise's `[secrets.fnox]` instead of `scripts/fnox-host exec` ([design](docs/designs/27-consumer-scoped-credentials.md)). No work-machine run has tested it. If a step fails, leave this section in place and report the step and its error.

1. Run `mise self-update` if `mise --version` is older than 2026.10.4, then `mise run pull`, even if an earlier pull stopped at `mise version 2026.10.4 is required`. Done when the pull exits 0.
2. Fix the gitignored files, which no other machine can see: `bootstrap/targets/ML-DFC6YK6VJQ/*.local.toml`, `bootstrap/targets/ML-DFC6YK6VJQ/local/`, and the root `mise.local.toml`. Rename `HOMEBREW_SUDO_ASKPASS_PASS_WORK` to `HOMEBREW_SUDO_ASKPASS_PASS`. Where a template reads a secret from `fnox.work.toml` with `get_env()`, use `[bootstrap.secrets]` and `secret()` as `mise.shell-work-secrets.toml` does, because mise hides granted values from `get_env()`.
3. Run `mise laptop --check`. Done when it exits 0 and every change it lists is explained by this move or by commits since the last reconcile.
4. With Thurston at the keyboard for 1Password's Touch ID, run `mise laptop`. Done when it exits 0 and a new login shell has nonempty `SOURCEGRAPH_TOKEN`, `GITLAB_ACCESS_TOKEN`, `BITBUCKET_TOKEN`, and `GENAIHUB_API_KEY`; check their lengths, not their values.
5. Delete this section, commit, and push to `main`.

If the machine must reconcile before a failure is fixed, `git switch --detach f41d3184` is the last commit before the move. Undo step 2's edits first, and return with `git switch main`.
