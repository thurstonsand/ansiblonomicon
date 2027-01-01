# Pi Roam

[Pi Roam](https://github.com/earendil-works/pi/tree/main/apps/roam) is Pi in the browser. One server on pod042 answers through Radius, and its sessions work on pod042, on pod153 over SSH, and on no9-type-s and eve through Radius.

## Reaching it

**Radius**, Pi's own service, relays the server to an address of its own that opens from any browser. pod042 connects out to it, so it needs no DNS record, tunnel or open port. `pi.json` turns remote access on, and it starts once an owner signs pod042 in to Radius at **Settings → Global → Radius**, which also shows the address under **Open in Radius**. That Radius account then opens Roam as its owner, with no owner link; anyone else needs a role or an invite in Roam. The sign-in is kept in Roam's Secrets and survives restarts, and signing out closes the address.

With no browser signed in to Roam, the server's `radius-login` command starts the same sign-in over `server.sock` in Roam's data directory. It answers with a code to approve at Radius, and `radius-status` reports the result. A restart before the approval forgets the code.

**Without Radius**, use an SSH tunnel, since Roam listens on `127.0.0.1:8799` alone. Run `ssh -L 8799:127.0.0.1:8799 pod042`, run `pi-roam` in that shell, and open the link it prints in a browser on your own machine. The link signs you in as the owner, works once, and lasts 10 minutes. Keep the local port at 8799, which the link names.

## Models

New sessions start on [`models.yml`](../agent-harness/models.yml)'s Opus, in `~/code/ansiblonomicon`. Bunker keeps each top-level project's default model in sync with the global one and leaves its folder alone.

Sessions compact where the model's own harness does: Claude at about 367K tokens, as Claude Code does on its 400K `auto` window, and ChatGPT models at 90% of the window Codex gives them, so 244,800 for a 272K model and 450,000 for a 500K one. [Bunker](plugin/README.md) sets both.

The Doppelclaude plugin runs pod042's own `~/.local/bin/claude`. Claude Code runs on pod042 even when the session's tools run on another machine.

Claude Code uses the long-lived `CLAUDE_CODE_OAUTH_TOKEN`, as Pi does in the terminal, and not the login in `~/.claude/.credentials.json` that lapses after about 28 days. `thurstonsand.doppelclaude.json` names the `fnox-host` command that reads it. The server reads the token once, so restart it after replacing the token.

OpenCode Zen comes from `models.json`, which reads its key from Pi's `~/.pi/agent/auth.json` at each request. Nothing else in that file reaches Roam: sign in to ChatGPT once under **Models → Add provider**.

### ChatGPT's sign-in

OpenAI ends this sign-in 30 days after its last renewal, and Roam renews it only when a request uses it. On pod042, the daily `scripts/reconcile-or-fix` therefore runs `roam.py renew-sign-in`, which has Roam ask GPT-6 Luna for one word. If that fails, the failure agent signs in again or, when it cannot, notifies Thurston. A manual `mise pod042` does not run it.

To sign in again, open Roam at `http://127.0.0.1:8799` in the desktop Chromium on pod042, which reaches the sign-in's callback on `127.0.0.1:1455`. Choose **Settings → Global → Model provider → OpenAI → Sign in again** and finish on OpenAI's page. Keep the existing provider: sessions name it by ID. Then run `uv run --script bootstrap/capabilities/roam/roam.py renew-sign-in` to confirm.

## MCP servers

Executor is an MCP server in the Ansiblonomicon project, made once in Roam. Every session in that project gets it, on any machine, with one sign-in.

Roam also runs the servers in `.pi/mcp.json` of a session's working folder, though not of the folders above it. `pi.json` turns that on, so any repo opened in Roam can start the programs its file names. Those servers have their own sign-in, under **mcp.json** in the Settings of a session in that folder. In the Ansiblonomicon project, the project's Executor replaces the file's.

Cloudflare runs through the project's Executor connection. Link the Cloudflare account in Executor. Roam has no global MCP servers configured by this repo.

## Plugins

| Plugin                                               | Source                                                                                                                                |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Doppelclaude, Pi Permissions, Pi Sessions, Worktrees | the latest npm release of each, installed in `~/.cache/ansiblonomicon/roam`                                                           |
| Librarian                                            | the npm package agent-harness installs for Pi, which `~/.local/bin/librarian` also runs                                               |
| Pilot                                                | agent-harness, in `~/.config/pi/plugins`                                                                                              |
| Bunker                                               | [`plugin/`](plugin/): the SSH machines `pi.json` can't declare, the global model in projects, compaction, and ChatGPT sign-in renewal |

To add one, extend `PACKAGES` in `roam.py` if it is on npm, or else `SOURCES`. Each reconcile installs the packages' latest releases, so a plugin change reaches Roam once it is released. npm installs them because installed Roam builds bundle none: `pi-roam plugin install npm:…` fails there with "npm isn't available to this Pi".

## Machines

The Worktrees and Librarian plugins run `wt` and `librarian` on the session's machine. agent-harness installs `librarian` everywhere but eve, which gets it from its global mise tools; `wt` comes from the global mise tools on pod042, no9-type-s and eve and from Homebrew on pod153.

A session reads the global `AGENTS.md` of the machine it runs on, with that machine's `~/.agents/local.md`, and no other machine's. [Pilot](../agent-harness/configuration/assets/pi/roam/README.md) loads these and the project's files, so `pi.json` turns off Roam's AGENTS.md switches. Leave them off in Settings too.

**pod153** uses pod042's SSH setup and the host key in `~/.ssh/pod153.known_hosts`. To add another SSH machine, give it the same two in [ssh-client](../ssh-client/README.md) and name it in `plugin/server.ts`. Removing one in the page lasts until the next restart.

**no9-type-s** has no SSH server, so it runs Radius's agent, `pi-env`. Run `mise omarchy -t mise,roam,agent-harness` first, which installs `wt` and `librarian` and sets the agent's `PATH`. Then enroll it once:

1. In Roam, open **Settings → Global → Radius**. pod042 must be signed in there, as [Reaching it](#reaching-it) describes.
2. Under **Your machines at Radius**, choose **Add a machine** and copy the code. It works once, for an hour.
3. On no9-type-s, run `curl -fsSL https://pi.dev/roam/install.sh | sh -s -- --machine`, choose **Enter an enrollment code**, and paste it.

After that, `mise omarchy -t roam` keeps the agent current. The laptop is reachable only while it is awake.

**eve** runs the same agent from its global mise tools. `mise windows -t mise,roam` installs it, prints a Radius link to approve the machine in a browser the first time, and runs it as the `mise\pi-env` Scheduled Task from logon. Each `mise windows` also upgrades the agent, `wt` and `librarian`, to keep them level with pod042. The running agent carries on, and the next logon runs the new one. The same tag adds Roam to the Start menu as an Edge app via [`web-app.ps1`](../../targets/eve/windows-apps/web-app.ps1); [`mise.roam.toml`](../../targets/eve/mise.roam.toml) and no9-type-s's `Pi Roam.desktop` both hold pod042's Radius address.

Commands on eve run in Git Bash. [`pi-env-agent.ps1`](../../targets/eve/roam/pi-env-agent.ps1) gives the agent a `PATH` with `sh` and the `wt` binary itself. Through mise's shim, removing a worktree would leave its empty folder behind.

`librarian` does run through mise's shim, the only `.exe` it has and so the only form the agent can start. The shim refuses to run in a folder whose `mise.toml` isn't trusted, so run `mise trust` there first. eve has no GitHub sign-in, which `librarian github code` needs; public code search through grep.app works without one.

## How a reconcile runs

`mise pod042 roam` runs after agent-harness, whose files the plugins need. `roam.py prepare` installs whichever of the stable and nightly channels has the newer build, installs the latest plugin packages, and writes `pi.json`, `models.json` and `thurstonsand.doppelclaude.json`. mise then starts the units, and `roam.py apply` restarts the server if its unit, its build, or a plugin changed. It fails unless every plugin loads and every setting applies.

Roam's installer remembers the last channel it was given, so `install.py` always names one. Nightlies are published by hand and can fall behind a release, so it takes whichever channel is newer. Builds never go backwards.

systemd is the server's only supervisor, so Roam hides its own Restart button and refuses the agents' restart tool. Restart it with `systemctl --user restart dev.mise.roam` on pod042. `KillMode=process` leaves terminals running across a restart.
