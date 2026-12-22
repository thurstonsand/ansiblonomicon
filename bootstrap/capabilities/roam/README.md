# Pi Roam

[Pi Roam](https://github.com/earendil-works/pi/tree/main/apps/roam) is Pi in the browser. One server on pod042 answers at `https://roam.thurstons.house`, and its sessions work on pod042, on pod153 over SSH, and on no9-type-s through Radius.

## Reaching it

`roam.thurstons.house` goes through Cloudflare Access and the home tunnel ([`terraform/cloudflare/`](../../../terraform/cloudflare/)), with no bypass for home or WARP because the site runs commands. Roam listens on `127.0.0.1:8799` alone and cloudflared runs in a container, so the `roam-lan` unit forwards `10.10.10.42:8799` to it. Roam refuses any host name but its public one there, and has its own sign-in behind Access.

Sign in the first browser with an owner link. `pi-roam` on pod042 prints a one-time one for `127.0.0.1:8799`; replace that origin with `https://roam.thurstons.house`. Add other devices from the account menu.

## Models

The Doppelclaude plugin runs pod042's own `~/.local/bin/claude`. Claude Code runs on pod042 even when the session's tools run on another machine. New sessions start on [`models.yml`](../agent-harness/models.yml)'s Opus in `~/code`.

Claude Code uses the long-lived `CLAUDE_CODE_OAUTH_TOKEN`, as Pi does in the terminal, and not the login in `~/.claude/.credentials.json` that lapses after about 28 days. `thurstonsand.doppelclaude.json` names the `fnox-host` command that reads it. The server reads the token once, so restart it after replacing the token.

Roam does not read Pi's `auth.json`: sign in to ChatGPT once under **Models → Add provider**.

## Plugins

| Plugin                                               | Source                                                                                                       |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Doppelclaude, Pi Permissions, Pi Sessions, Worktrees | `main` of each repository, cloned to `~/.cache/ansiblonomicon/roam`                                          |
| Librarian                                            | the npm package agent-harness installs for Pi, which `~/.local/bin/librarian` also runs                      |
| Pilot                                                | agent-harness, in `~/.config/pi/plugins`                                                                     |
| Bunker                                               | [`plugin/`](plugin/), which sets the public address and adds the SSH machines; `pi.json` can declare neither |

To add one, extend `SOURCES` in `roam.py`, and `CHECKOUTS` plus `mise.server.toml` if it is a repository. Installed Roam builds refuse npm sources.

## Machines

The Worktrees and Librarian plugins run `wt` and `librarian` on the session's machine. agent-harness installs `librarian` everywhere; `wt` comes from the global mise tools on pod042 and no9-type-s and from Homebrew on pod153.

A session reads the global `AGENTS.md` of the machine it runs on, with that machine's `~/.agents/local.md`, and no other machine's. [Pilot](../agent-harness/configuration/assets/pi/roam/README.md) loads these and the project's files, so `pi.json` turns off Roam's AGENTS.md switches. Leave them off in Settings too.

**pod153** uses pod042's SSH setup and the host key in `~/.ssh/pod153.known_hosts`. To add another SSH machine, give it the same two in [ssh-client](../ssh-client/README.md) and name it in `plugin/server.ts`. Removing one in the page lasts until the next restart.

**no9-type-s** has no SSH server, so it runs Radius's agent, `pi-env`. Run `mise omarchy -t mise,roam,agent-harness` first, which installs `wt` and `librarian` and sets the agent's `PATH`. Then enroll it once:

1. In Roam, open **Settings → Global → Radius** and sign in.
2. Under **Your machines at Radius**, choose **Add a machine** and copy the code. It works once, for an hour.
3. On no9-type-s, run `curl -fsSL https://pi.dev/roam/install.sh | sh -s -- --machine`, choose **Enter an enrollment code**, and paste it.

After that, `mise omarchy -t roam` keeps the agent current. The laptop is reachable only while it is awake.

## How a reconcile runs

`mise pod042 roam` runs after agent-harness, whose files the plugins need. `roam.py prepare` installs whichever of the stable and nightly channels has the newer build, installs and builds any plugin checkout that moved, and writes `pi.json` and `thurstonsand.doppelclaude.json`. mise then starts the units, and `roam.py apply` restarts the server if its unit, its build, or a plugin changed. It fails unless every plugin loads and every setting applies.

Roam's installer only knows the stable channel, so `install.py` rewrites that path in the script and stops if it is no longer there. Builds never go backwards.

systemd is the server's only supervisor, so Roam hides its own Restart button and refuses the agents' restart tool. Restart it with `systemctl --user restart dev.mise.roam` on pod042. `KillMode=process` leaves terminals running across a restart.
