# eve

`eve` is the Framework laptop's Windows side, dual-booting with Omarchy, reconciled natively by `mise windows`; `-t windows-system` and friends narrow it. Tasks run under Git Bash, selected by the global mise config the `mise` tag links, so the target never assumes WSL. `windows-apps` declares winget packages in `[bootstrap.packages]`, and `windows-system` owns the registry values in the target's `windows-system.toml`, asking UAC once when a machine-wide value differs. `vcs` turns off Git for Windows' CRLF conversion and turns on symlinks. `amp-cli` runs the Amp runner as the `mise\amp-runner` Scheduled Task at logon, windowless under a headless conhost, with `amp-runner.ps1` restarting it and taking it down with the task. `roam` adds the Pi Roam web app and runs the agent that lets Roam sessions work here in the same way; [Pi Roam](../../capabilities/roam/README.md#machines) covers its one-time sign-in and what does not work on Windows.

`windows-apps` also installs the latest stable Microsoft-signed MagicTrackpad2ForWindows driver through its post-packages hook, verifying the release checksum and catalog signature before requesting UAC for an install or upgrade. The hook downloads the release to inspect its version on each apply, but skips installation when that version is already in the driver store, even with the trackpad disconnected. SteelSeries GG and Raycast are winget packages. Crypt is added to the Start menu as an Edge `--app` web app pointing at `https://mail.thurstons.house/` (reusing `windows-apps/web-app.ps1` with `roam`), reaching pod042 through Cloudflare Access. Keyboard repeat, trackpad preferences, saved Wi-Fi profile modes, persistent SMB network drives and the ultrawide's display settings belong to [windows-system](../../capabilities/windows-system/README.md).

For the eGPU, the hook installs the NVIDIA App if absent and the Game Ready driver if the driver store lacks version 621.14 or newer. It checks NVIDIA's signature before requesting UAC. Use the NVIDIA App for subsequent updates. On a fresh install, run `mise windows -t windows-apps` before configuring the attached NVIDIA display.

T3 Code's desktop app uses the Nightly channel. The `windows-apps` post-packages hook installs the latest nightly x64 desktop release from `pingdotgg/t3code`, verifies its GitHub SHA256 digest, and silently installs it for the current user. Once the nightly executable is present, reconciliation skips installation and T3's own updater follows nightly releases; nightly builds default to that channel unless explicitly changed in the app. The stable winget package and the standalone CLI are not installed.

`mise-global.toml` declares the Antigravity (`agy`), Codex, and Claude Code CLIs through mise's native registry backends. `mise windows -t mise` installs them without vendor installers changing shell profiles; their shims are on the user PATH for T3's provider discovery. Provider sign-in is a one-time interactive step, not managed credentials.

The same tag installs a Windows PowerShell profile that makes `wt` the worktree tool, which moves the shell as it does on the other hosts. `wt.exe` still opens Windows Terminal.

The `mise` tag also merges eve-only unrestricted defaults from `agent-settings/` without replacing app-owned state: Codex uses `danger-full-access` with approvals disabled, Claude Code uses `bypassPermissions` with its sandbox disabled, and Antigravity accepts edits and runs tools without review or a terminal sandbox, including outside the workspace. Auto mode is deliberately not used because it enables the sandbox. These defaults take effect in new sessions; explicit session options and managed policies can override them.

The shared `agent-config` pipeline is not registered on Windows: it requires Pi's librarian installation, a Unix virtualenv executable path, and Unix-oriented hooks and helpers. Until that capability is ported, these native mise merges own only eve's permission defaults; registered hosts use the shared renderers instead.

A fresh Windows host needs Git for Windows and Developer Mode first, because the repo and its dotfiles are symlinks. Then:

```powershell
git clone -c core.symlinks=true -c core.autocrlf=false git@github.com:thurstonsand/ansiblonomicon.git
cd ansiblonomicon
irm https://mise.run/powershell | iex      # official build at ~\.local\bin, so self-update works
mise -C bootstrap/targets/eve bootstrap --only dotfiles --force-dotfiles --yes
mise trust; mise run bootstrap; mise windows
mise --no-env exec -- python3 scripts/automation_identity.py
```

The identity is the laptops' shared automation token, kept readable only by its owner through the file's access list instead of mode 0600.
