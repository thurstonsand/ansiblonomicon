# ansiblonomicon

System configuration through native mise capabilities and Terraform.

## Quick Start

```bash
# First time setup (Xcode CLI, Homebrew, mise, fnox, uv, 1Password CLI)
./scripts/bootstrap.sh

# After changes
mise laptop
```

### Sudo Access

Run `mise laptop` normally. Each capability resolves only the credentials it needs; laptop reconciliation has no enclosing fnox invocation. Native Mac-app reconciliation bypasses credential lookup in check mode. A read can require one desktop authorization; subsequent `SUDO_ASKPASS` calls through `scripts/sudo-askpass.sh` reuse the password mise gave the task without returning to 1Password.

Interactive sudo still uses TouchID as normal, including inside tmux sessions.

### Automation credentials

The shared automation identity gives fnox unattended access to the agent vault. Run `mise --no-env exec -- python3 scripts/automation_identity.py` once to enroll or rotate it through attended desktop authentication, then `mise trust` for this repository. `--no-env` keeps enrollment independent of project activation. See [the identity design](docs/designs/26-unattended-automation-identity.md) for environment boundaries.

Entering ansiblonomicon activates tools and the virtualenv without reading or exporting credentials. Repo tasks receive only the secrets they name, which mise fetches from fnox as each task starts. Agents launch normally without fetching the whole host set; MCPs resolve their own credentials, and Pi resolves its Parallel key only when a web operation needs it.

A mise task lists its credentials in `secrets = [...]`. Outside mise, use `scripts/fnox-host exec --secret NAME [--secret NAME ...] -- COMMAND` to give a command only its declared credentials. Selection is mandatory; there is no whole-host or `--all` mode. Agent-vault reads use the unattended identity; only consumers that actually request Private or corporate credentials use desktop authentication. Use `scripts/fnox-host get NAME` for one credential, or `mise run secrets:check NAME` to test its resolution without printing it. Do not export the automation service-account token into your shell. See [consumer-scoped credentials](docs/designs/27-consumer-scoped-credentials.md).

### Terminal theme sync

On the work Mac, `dark-notify` acts as the source of truth for terminal theme state. The shared [native mise capability](bootstrap/capabilities/terminal-theme/README.md) installs the runtime helpers and manages the user LaunchAgent (`dev.mise.house.thurstons.terminal-theme-watch`). Together they keep `~/.terminal-bg`, Codex, Hunk, and tmux in sync. pod042 and pod153 are mirrors: they stay dark unless a client's `terminal_theme_mirrors` leases its theme to them over SSH. Mise renders Hunk's real-file config, while deployment and runtime switching read the same City Ruins palette assets. The watcher reloads only when its declaration or runtime inputs change.

Run `mise terminal-theme` for this capability alone, or add `--check` for a nonmutating preview. Regular laptop and pod042 reconciliation includes it and updates the standalone mise binary to latest stable when its last successful update is at least 24 hours old. Check mode skips upgrades. `mise laptop -t terminal-theme` runs only this capability. Both laptops reject unsupported tags before taking action.

Shared Zsh startup files, no9-type-s's bash startup files, and static Starship configuration are also native mise resources; use `mise run shell` or `mise run shell --check`. Work rendering resolves its shell-wide Sourcegraph token and scoped sudo credential at apply time; check mode and personal/pod042 reconciliation perform no work-secret lookup. This repo's environment uses mise; direnv remains installed with its automatic shell hook for external projects. See the [shell capability](bootstrap/capabilities/shell/README.md).

The [terminal-tools capability](bootstrap/capabilities/terminal-tools/README.md) owns tmux configuration, Ghostty configuration and helpers, and personal-host TPM installation. Run `mise terminal-tools` or `mise laptop -t tmux`, adding `--check` for a preview. Full reconciliation supplies software prerequisites first; focused runs assume they are installed.

The [user-tools capability](bootstrap/capabilities/user-tools/README.md) owns shared LazyGit, SourceKit-LSP and Vim configuration plus standalone helpers. Personal hosts also receive GitHub CLI and Rustup settings, and laptops receive Go telemetry and herdr endpoints. Run `mise user-tools` or `mise laptop -t user-tools`, adding `--check` for a nonmutating preview.

### VCS client configuration

The [vcs capability](bootstrap/capabilities/vcs/README.md) owns Git and Jujutsu client configuration and their shared identity. Git defaults, identities and signing live in a managed block that preserves application-added settings outside it; attributes and ignore patterns are symlinked to the shared sources. Jujutsu uses a native `conf.d` fragment, preserving the existing user config. SSH key provisioning remains separate.

Run `mise vcs`, with `--check` for a preview. Regular laptop and pod042 reconciliation includes it; `mise laptop -t vcs` runs only it. Work identity and corporate URL rewrites belong in the work target's ignored `mise.local.toml`, as described in the capability README.

### Editor and Python indexes

The [editor-config capability](bootstrap/capabilities/editor-config/README.md) is the source of truth for Zed on every laptop. `bootstrap/capabilities/agent-harness/models.yml` is the shared model catalogue. Run `mise editor-config` or add `--check`.

The [Neovim capability](bootstrap/capabilities/neovim/README.md) owns editor configuration and dependency setup. Run `mise neovim` (alias `mise nvim-deps`) or add `--check` to preview configuration without upgrading dependencies. Personal hosts write Lazy's lockfile back to the shared source; work receives its separate `lazy-lock.work.json` and restores those versions. Full reconciliation runs this after software prerequisites.

Work's [Python-index capability](bootstrap/capabilities/python-index/README.md) derives uv and pip configuration from one private uv TOML value; run `mise python-index` or add `--check`. Personal hosts have no system index configuration. Private work SCM, Jira, and index values live in ignored work target files documented in [README.work.md](README.work.md).

### Mac runtimes and global packages

`mise mac-apps` (aliases `mise homebrew` and `mise mas`) reconciles the host's Brewfile under `bootstrap/capabilities/mac-apps/` directly through Homebrew Bundle. The Brewfiles remain authoritative Ruby, including private `Brewfile.work.*` extensions beside `Brewfile.work`, and `trusted`, `restart_service`, `link`, and `greedy` options. It keeps a Homebrew upgrade stamp as the daily-maintenance authority, installs or upgrades only declared App Store IDs with scoped `sudo -A`, limits cleanup to taps, formulae, and casks, and then upgrades all eligible installed formulae (including transitive dependencies, but not pinned formulae or casks) when daily maintenance is due. `--check` parses the real Brewfile and reports both Bundle and eligible formula drift without credentials, installs, or stamp writes.

`mise language-tools` reconciles each Mac's runtimes and global CLIs. On pod153 it links the global mise config to `bootstrap/targets/pod153/mise-global.toml`, as no9-type-s and pod042 link theirs, then installs and upgrades it, so Pi and the npm CLIs come from mise's own backends. The inventories under `bootstrap/capabilities/language-tools/` keep what the language package managers still own on both Macs, plus the work Mac's runtimes: they preserve unrelated global mise configuration and packages, update only declared tools when their daily interval or inventory changes, and restore declared npm packages after Node replacement. `--check` validates the inventory and reports intended work without changing files or installing tools. Work requires its private inventory and Python-index mapping first; see [README.work.md](README.work.md).

Small vendor-installed and source-built software is also native: run `mise claude-code`, `mise pi`, `mise shp`, `mise uvc-util`, or `mise docker-credentials`, with `--check` for a nonmutating drift report. Host registration limits each command to the laptops that declare it. Go and UVC sources live under `bootstrap/capabilities/software/sources/`.

On the work Mac, capability-driven Node upgrades carry unmanaged registry npm globals into the new prefix at their installed versions, excluding bundled npm/Corepack. A private pending snapshot survives failed runs and is removed after successful reconciliation; linked/local packages require explicit handling before an upgrade. The self-contained Node postinstall hook restores declared packages even when Node is installed outside reconciliation.

Full laptop reconciliation ensures and maintains the standalone mise binary before Homebrew cleanup, then runs Mac apps, language tools, vendor-installed and source-built software, system configuration, agent deployment, and user configuration. Work also applies its private `work-local` files after the Python index. `mise laptop -t homebrew,language-tools` runs only the selected native software tasks; focused language-tool runs assume their Homebrew prerequisites are already installed.

The [macOS system capability](bootstrap/capabilities/macos-system/README.md) owns typed preferences, sudo authentication, and pod153's hostname. Run `mise sysconfig` or `mise laptop -t dock,finder`, adding `--check` for a preview. Apps restart only when their preferences change; work hostname and existing work `pam_reattach` lines remain unmanaged.

### Chrome

Chrome is no9-type-s's default browser, including Amp and WhatsApp web apps. Native reconciliation owns the package, default-browser selection, and Omarchy's clipboard helper; Chrome Sync owns supported profile settings. On no9-type-s and the work Mac, `mise browser` checks each declared profile's saved Ctrl-Tab recent-tab bindings. See [Chrome setup](docs/chrome.md) for applying them, and for loading Copy URL on Omarchy.

### Agent catalogue

On both Macs, `mise agent-harness` reconciles skills, subagents, and hook fragments through the [native catalogue capability](bootstrap/capabilities/agent-harness/README.md). `--check` compares cached sources without refreshing them; `--cached` applies those same cached sources. Normal apply refreshes declared Git sources as often as the host's `update` setting allows. Exact-file ownership preserves independently installed skills, Claude's `synced/` tree, and existing parent-directory permissions.

`bootstrap/capabilities/agent-harness/configuration/` is the canonical source for harness settings, instructions, extensions, and plugins. `mise agent-config --check` previews; omit `--check` to apply. Static first-party assets are symlinked; rendered, host-dependent, and private outputs are regular files, with private outputs mode `0600`. Host-local non-secret inputs belong in `bootstrap/capabilities/agent-harness/local/<hostname>/data.toml`; credentials remain SecretRefs resolved only for the command.

`mise agent-harness` reconciles the catalogue and then calls `agent-config`. Full reconciliation routes both through the `agent-harness` tag. A host's private plugin sources belong in the ignored `bootstrap/capabilities/agent-harness/local/<hostname>/catalogue.toml`. Hosted Amp publication uses the same catalogue, resolver, and `publish_amp_skills.py`.

### Retiring managed paths

Deleting a source alone does not remove deployed state. Declare a `state = "absent"` resource in the capability that owns the path, and delete the declaration once every affected host has converged.

## Structure

```text
├── cloudflare-pages/         # Static sites deployed via Cloudflare Pages
├── agents/                   # Locally authored plugins selected by the native agent catalogue
├── .agents/                  # Project-local Claude/Pi skills for this repo
├── bootstrap/                # Native mise capabilities, agent catalogue, host targets, and remote inventory
├── terraform/cloudflare/     # Cloudflare infrastructure (DNS, tunnels, Zero Trust, R2)
├── terraform/tailscale/      # Tailnet policy, DNS, settings, and server node keys
├── terraform/unifi/          # UniFi Network application (VLANs, zones, WLANs, ports)
├── wrangler/                 # Cloudflare Workers (deployed via wrangler)
└── scripts/
    ├── bootstrap.sh          # One-liner bootstrap for new machines
    └── test-bootstrap.sh     # Test bootstrap in a clean macOS VM (requires tart)
```

## Commands

- `mise laptop` — Reconcile native capabilities (auto-detects work vs personal)
- `mise laptop --check` — Dry-run mode (shows what would change without applying)
- `mise pod042 [capability]` — Reconcile pod042 locally or over SSH (`--check` previews changes)
- `mise udmp` — Reconcile UDM Pro host state with native mise remote bootstrap
- `mise udmp --check` — Preview UDM Pro host-state changes
- `mise run reconcile:tags` — List this host's native tags
- `mise run edge:init` — Terraform init (Cloudflare)
- `mise run edge:plan` — Terraform plan (Cloudflare)
- `mise run edge:apply` — Terraform apply (Cloudflare)
- `mise run edge:deploy:tesla` — Deploy Cloudflare Pages (tesla)
- `mise run edge:deploy` — Deploy aig and hooks Workers
- `mise run edge:deploy:aig` — Deploy aig (AI Gateway proxy) Worker
- `mise run edge:deploy:doppelclaude` — Deploy the dedicated [Doppelclaude proxy](docs/doppelclaude.md)
- `mise run check` — Every non-mutating check across the repo; `mise run fix` for the mutating half
- `mise run pi:check` — Lint and type-check pi extension packages (`pi:fix` formats and autofixes first)
- `mise run deps:update` — Update every tracked lockfile (python + typescript)
- `mise run deps:update:ts` — Update tracked TypeScript agent packages (Pi extension packages)
- `mise run deps:update:uv` — Upgrade `uv.lock` to the newest allowed releases and sync (personal machines only)
- `mise tasks` — List every task; `--all` includes the Go subproject

## Design

The earlier Nix-to-Ansible/chezmoi migration is documented in [nixonomicon/docs/designs/nix-to-chezmoi-ansible-migration.md](https://github.com/thurstonsand/nixonomicon/blob/main/docs/designs/nix-to-chezmoi-ansible-migration.md).

## Hosts

SSH aliases are configured by the [SSH client capability](bootstrap/capabilities/ssh-client/README.md), which owns `~/.ssh/config` and its LAN reachability probe without pruning unrelated SSH state. `pod042`, `pod153`, and `haos` connect directly on the LAN and fall back to Cloudflare Access when the LAN is unreachable; `udmp` is LAN-only. pod042 and pod153 also answer on Tailscale as `pod042-ts` and `pod153-ts`. On the laptops, `pod042-remote` and `pod153-remote` force the Cloudflare path when the LAN probe needs bypassing. pod042 and pod153 receive their shared GitHub key pair through two scoped secrets. Run `mise ssh-client` or `mise laptop -t ssh-client`.

| Target                                            | Alias        | Description             |
| ------------------------------------------------- | ------------ | ----------------------- |
| `10.10.10.42:22` / `pod042-ssh.thurstons.house`   | `ssh pod042` | Debian 13 NAS           |
| `10.10.10.53:22` / `pod153-ssh.thurstons.house`   | `ssh pod153` | Headless MacBook server |
| `192.168.1.89:22222` / `haos-ssh.thurstons.house` | `ssh haos`   | Home Assistant OS       |
| `10.10.20.1:22`                                   | `ssh udmp`   | UniFi Dream Machine Pro |

## Platform Support

- **macOS** (Darwin) — Primary, fully supported
- **Debian** (pod042) — Physical NAS reconciled locally or over SSH with native mise bootstrap resources
- **Windows** (eve) — Registry settings, winget packages, and Git configuration through native mise
- **TrueNAS** — Retired; historical migration notes only
- **Arch Linux** (Omarchy: no9-type-s) — Target-owned Omarchy capabilities, through native mise and Omarchy's own commands
