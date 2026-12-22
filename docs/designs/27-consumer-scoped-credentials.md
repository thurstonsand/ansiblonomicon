# Consumer-scoped credentials

Status: Accepted

## Decision

Every consumer requests only the credentials it needs. Agent-vault access uses the shared automation identity without desktop authorization. Private and corporate credentials retain desktop authentication, invoked only when a consumer actually needs them. Bootstrap enrollment and rotation of the shared automation token deliberately remain attended exceptions.

The work code-host tokens are the work-host exception. Corporate 1Password authorizes `op` per terminal with Touch ID, and Pi sessions often run unattended in a fresh tmux pane, so a per-call read fails with nobody there to approve it. The shell task therefore resolves `SOURCEGRAPH_TOKEN`, `GITLAB_ACCESS_TOKEN` and `BITBUCKET_TOKEN` during attended reconciliation and renders them into the work host's zsh environment, where pi-librarian reads them through `tokenEnv`.

This supersedes design 26's whole-host execution rule. The shared identity and provider isolation remain unchanged. Project-wide exports were subsequently retired; entering the repo no longer reads secrets.

## Tasks

A mise task names its credentials, and mise fetches them from fnox in one batch as the task starts, passes them to that task alone, and redacts them from its output. This is mise's experimental `[secrets.fnox]`.

- Root `mise.toml` tasks list only `fnox.toml`'s shared secrets, so the root source names no profile. Each bootstrap target's `mise.toml` names its host's profile, and that host's own secrets are granted through the target.
- A task whose credentials never vary lists them in `secrets = [...]`. When a task picks them at run time, or needs them only to apply, it wraps the one command that needs them in `mise -C "$target" x --secrets A,B -- COMMAND`, so `--check` stays free of credentials.
- mise hides a granted value from every mise task and `get_env()` template beneath it. `mise bootstrap` hooks, its `sudo` calls, and `secret()` templates still see it. Grant a nested task's credentials on that task, and read them in templates with `[bootstrap.secrets]` and `secret()`. `[bootstrap.secrets]` can also call fnox itself, but it runs `fnox get` once per secret.
- A grant limits what gets fetched. Unlike `fnox-host exec`, it leaves the variables the caller already had, such as the work shell's code-host tokens.
- A task that lists secrets loses the terminal unless it sets `interactive = true`, which also turns its redaction off.

The sudo password has one name on every host, `HOMEBREW_SUDO_ASKPASS_PASS`, because Homebrew's `env -i` cask boundary keeps only `HOMEBREW_*` variables. `scripts/sudo-askpass.sh` prints it when it was granted and resolves it otherwise.

## Commands outside mise

Services, credential commands, and scripts that no mise task starts use `fnox-host`.

`fnox-host exec --secret NAME [--secret NAME ...] -- COMMAND` requires at least one selected credential. There is no implicit whole-host execution or `--all` mode. The launcher validates every name against the current host declarations before resolving anything, resolves the selected values together through native `fnox env --json --keys`, and starts the child only after all of them resolve. Get-only `env = false` secrets and the hidden provider token cannot be selected for execution. The child receives only selected canonical credentials, with inherited canonical values and `OP_*`/`FNOX_*` authority removed.

`mise run secrets:check NAME` checks one credential through `get` without printing it. No secret is exported by project activation.

## Consumers

Agent launches remain unwrapped; connection-time MCP reads and on-demand Parallel reads remain lazy.

Pod042 first-access Agent-vault item operations use a broker that supplies the shared service-account token only to its `op` subprocess. Enrollment of that identity remains attended. This decision does not establish that the live service account has item-write permission.

## Verification

`mise secrets ls`, from the root or a bootstrap target, lists the keys each task receives. `mise tasks validate` fails on a grant that names an unknown key.
