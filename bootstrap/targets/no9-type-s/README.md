# no9-type-s

`no9-type-s` is the personal laptop running Omarchy, reconciled by `mise omarchy`; `-t omarchy-config` and friends narrow it like the laptop tags. Any customization on this laptop should build on top of and integrate with the native Omarchy methodology and style. Ideally, everything should be done Omarchy-native, then captured in the repo as is relevant. Its target owns the Omarchy capabilities outright: `mise.omarchy-config.toml` declares files from `omarchy/`, and the `omarchy-loadout` capability reads packages, themes, and plugins from `loadout.toml` and reconciles them in a way native to Omarchy. Declare a theme or plugin by its Omarchy name or id with its git `source`, and mark a retired entry `absent` to remove it explicitly, then delete the line once applied. Upgrades are natively managed by `omarchy update`, `omarchy theme update`, `omarchy plugin update`, and `mise upgrade` for the global mise tools; `mise omarchy --full` runs them unattended. Every `mise omarchy` still upgrades `wt` and `swb`, which have to match the Pi packages it updates.

Optional theme or plugin extras, such as `theme-set` hooks or files an author asks you to copy into another app, are ordinary `[dotfiles]` in `mise.omarchy-config.toml`, which runs after installs. Keep repo-owned extras under `bootstrap/targets/no9-type-s/omarchy/themes/<name>/`; a file copied from the install itself can use its `~/.config/omarchy/themes/<name>/` path as the source. Web apps follow the same rule: create one with `omarchy-webapp-install`, then move its `.desktop` file and icon under `omarchy/applications/` and `omarchy/icons/` and symlink them back.

Software missing from Omarchy's repositories uses its vendor's installer instead of the AUR.

Amp Desktop comes from the `amp-desktop-bin` package. Enable its runner in App Settings and accept the CLI installation prompt if needed; Desktop owns CLI installation and the `amp-desktop-runner.service` user service. The CLI updates itself in `~/.amp/bin/amp`. The global mise config disables Omarchy's inherited `amp` tool so it cannot shadow that installation. Reconcile does not install the CLI or manage the runner, apart from a drop-in that holds each runner start until NetworkManager reports a connection. Desktop package updates still come through Omarchy; use **Relaunch to Update** after an upgrade.

Pods (AirPods battery, listening modes, and microphone) comes from its vendor's web installer, which the `omarchy-config` post-dotfiles hook reruns whenever the installed version differs from the latest GitHub release; it needs a terminal, so run reconciliation from one. The installer owns `~/.local/share/pods`, `podsd.service`, and the `superwhisper.pods` bar widget link, and enabling the widget writes it into `omarchy/shell.json`. `omarchy/bluetooth/main.conf` is BlueZ's stock file with `Experimental = true`, which Pods' case battery, away ear state, and auto connect need once the AirPods have connected with Pods running. Once Omarchy's repository lists `pods`, replace the hook with a `pods` package in `loadout.toml`.

T3 Code uses Omarchy's self-updating Nightly AppImage at `~/.local/share/t3code/T3-Code.AppImage`. The `omarchy-config` post-dotfiles hook checks its embedded version and replaces a Stable install in place, preserving `~/.t3`. Nightly follows its own update channel unless explicitly overridden in T3's settings. `agent-config` also applies the shared [Antigravity T3 symlinks](../../capabilities/t3/README.md#antigravity-customizations) via `mise.antigravity-t3.toml`. For Linked Environments from `pod042` and `pod153` over LAN without T3 Connect, `omarchy-config` opens UFW TCP `3773` to `10.10.10.42` only, and `pod042`'s ingress Caddy terminates HTTPS at `https://no9-type-s.thurstons.house`.

Agents drive this desktop with hypruse and web pages with Browse; [Desktop automation](../../capabilities/agent-harness/README.md#desktop-automation) covers the setup and the known limits.

**pod042 Desktop** and **pod153 Desktop** use the same Tailscale addresses at home and away. After reconciliation on a fresh 9S install, enroll once with `sudo tailscale up --operator="$USER" --accept-dns=false --accept-routes=false --shields-up`. Leave Tailscale connected; it can carry desktop traffic directly over the home LAN. If pod042 needs SSH reauthentication, run `ssh pod042-ts` in a terminal and follow its sign-in link before opening the launcher again.

**pod153 Desktop** uses Pippin, which resizes the Mac's virtual display with the window at Retina scale. Press **Ctrl+Alt+G** to toggle capture so Hyprland passes Super shortcuts to the Mac.

`omarchy-config` declares the NetworkManager Wi-Fi profiles as templated keyfiles with fnox passphrases, so a reconcile reverts changes made through `nmcli` or the network panel.

The unlock screen, login screen, and startup cover share one logo, [`omarchy/splash/Logo.qml`](omarchy/splash/Logo.qml), tinted by the theme's `splash_accent`. The unlock screen keeps the logo and colors its boot image was built with, so after a theme switch run `mise omarchy -t omarchy-config` to update it.

Hold **Caps Lock** and press **V** to open Omarchy's clipboard history. **Caps Lock + Brightness Down** powers off all displays without suspending once both keys are released; any keypress or pointer movement wakes them. Tap **Caps Lock** on its own to start a Compose sequence.

On a fresh login setup, open Hex and enable its own **Launch at Login** setting if you want dictation available automatically. Hold **Right Alt** to dictate, or double-tap it to latch recording until the next press. Hold **Caps Lock** and press **Right Alt** for Hex Annotate. Hex saves preferences through a symlink to [`omarchy/hex/settings.json`](omarchy/hex/settings.json); keep routing credentials out of that file and set `OPENCODE_API_KEY` in the environment if needed.

Hyprland starts OpenCode's shared service at login. Connect Cerebras once with `opencode auth login cerebras`. Cohere transcribes audio locally, then Hex sends the text through OpenCode to Qwen for cleanup. Leave **Clean up what I say** off: it can remove “I mean” while keeping both versions of a sentence, so Qwen can't tell which one to keep. Edit the rewrite under **Modes → Global**.

Crypt opens [mail.thurstons.house](https://mail.thurstons.house/) as an Omarchy web app. It uses the server mailbox only. The 0.2.7 web client doesn't accept incoming `mailto:` links. Use a separate mail client for those, or copy the address into a new message.

NetworkManager's `90-crypt` dispatcher adds a volatile systemd-resolved record for mail on the YoRHa Wi-Fi profile and removes it everywhere else. This affects this laptop only. Other devices use the public Cloudflare Access route. See [pod042's Crypt setup](../pod042/crypt/README.md) for the trust boundary and server setup.

Omarchy regenerates OpenCode Desktop's theme on a palette change. Open **Settings → Appearance** or restart OpenCode Desktop to pick up a new palette.

The [OpenCode desktop tasks](../../capabilities/agent-harness/README.md) use Rune's client MCP. This target enables `experimental.mcp_apps` for them.

Connect OpenCode Zen separately with `opencode auth login opencode --method device`.

Set the built-in display to 2880×1920 at 120 Hz and 2× scale in Omarchy's Displays panel. The panel remembers those choices for the physical display; `omarchy/hypr/monitors.lua` keeps only the Alienware's link-dependent mode preference.

Closing the lid on battery while undocked suspends. If the laptop is still asleep after 48 hours, a systemd wake timer resumes it, and it shuts down normally if the lid is still closed, undocked, and on battery. An early resume cancels that sleep's timer. Lid closure on AC or when docked stays awake, and open-lid idle suspend still has no shutdown timer. This replaces lid-triggered hibernation; there is no session restore or low-battery hibernation fallback. See `journalctl -b -u systemd-suspend.service` for timer decisions and `journalctl -b -k` for the suspend/wake and xHCI events enabled by `sleep-diagnostics.conf`. Use `-b -1` instead of `-b` to inspect the previous boot after a shutdown.

USB wake is opt-in through `omarchy/udev/90-usb-wake.rules`: external hubs, the Dygma Defy, and the Apple Magic Keyboard with Touch ID. Root hubs stay disabled because their connect/disconnect wake catches the internal webcam's suspend transition and immediately wakes the laptop. Keyboard wake through an attached dock still works; attaching a dock to a sleeping laptop is not guaranteed to wake it. Add another keyboard by its USB vendor/product IDs rather than enabling every device.
