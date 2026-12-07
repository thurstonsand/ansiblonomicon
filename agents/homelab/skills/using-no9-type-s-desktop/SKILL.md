---
name: using-no9-type-s-desktop
description: Drives no9-type-s's Omarchy (Hyprland) desktop beside its owner with hypruse, and lists the traps this laptop has. Use with the `hypruse` skill for GUI work on no9-type-s, including native apps, file choosers, and the Omarchy menu; web pages belong to `browsing`.
---

# Using no9-type-s's desktop

no9-type-s is Thurston's own laptop, and he may be using it while you work. Drive native windows with the `hypruse` CLI, which its own `hypruse` skill teaches, and web pages with Browse through `browsing`. Its MCP server is deliberately not registered; use the CLI. Configuration changes to Omarchy or Hyprland belong to the `omarchy` skill and the repo, not to the GUI.

## Stay off the owner's seat

- Run `hypruse desktop` first and note the active window, workspace, and cursor. Every hypruse action that changes them in the foreground leaves them changed; put them back with `hypruse hypr workspace` and `hypruse hypr focus_window` when you finish.
- Open apps with `hypruse launch`, which places them on the agent's workspaces (99 down to 90), and act on window addresses with `--window`. A bare `keyboard type` goes to whatever holds the keyboard; a 1Password window can appear on the owner's workspace and take focus at any moment.
- Every new dialog, such as a Save, Open, or overwrite prompt, opens on the owner's workspace and takes focus, whichever app raised it. When a result says the human's focused window changed, move the new window with `hypruse hypr move_window ADDR 99` before acting on it.
- Typing while the owner types corrupts both streams; hypruse reports the lost keys but cannot prevent them. Set GTK and Qt fields with `click_ui --text`, which sends no keystrokes, and re-read any field you typed into.
- The auth guard is off (`HYPRUSE_AUTH_GUARD=0`), so hypruse will drive polkit and 1Password prompts. Touch them only when the task names them.

## Per-app traps

- GTK3: pressing a menu item or button through `click_ui` deadlocks the app when that item opens a modal dialog such as a file chooser. Open those with keys instead, for example `keyboard key F10`, then arrows and `Return`, with `--window`.
- Chromium and Electron: `click_ui --text` is refused; focus the field with `click_ui`, then `keyboard type`. Text outside the US layout, such as accents, CJK, and emoji, cannot be typed: the background refuses it, and `--foreground` drops emoji and leaves Hyprland's keymap broken, so every later key fails with "Hyprland refused a key" until focus moves to another window and back. Set such text through Browse, or ask the owner.
- Electron apps expose an accessibility tree only with `--force-renderer-accessibility`, which Chrome, Chromium, Brave Origin, and Obsidian already get from their flags files. Without it, work from screenshots.
- Folio, Omarchy's file chooser: in a Save dialog, `marks` numbers the unnamed filename field, and `click_ui --mark N --text PATH` then `click_ui Save` work in the background. In an Open dialog, keys sent in the background are dropped: focus it with `hypruse hypr focus_window`, then `ctrl+l`, the path, `Return`, and `ctrl+Return` to answer.
- Rows scrolled out of view are refused by `click_ui`. Click a visible row, then move with `Tab` or `Down` keys; a Qt list needs a foreground pointer scroll first.
- Screenshots of hidden GTK3, Chromium, and Electron windows can show the window as it was before your edits. Verify with `hypruse ui` values or the app's own output.

## The Omarchy menu

`use_bind` cannot run this laptop's Lua keybinds. Open the menu with `hypruse launch omarchy-menu`, then type its search with `keyboard type TEXT` and no `--window`; the menu holds the keyboard grab. The menu can reopen at its last route, such as inside System, where Reboot and Reboot to Windows sit a few rows below the highlight, so take a screenshot before every `Return`. When the task only needs the effect, run the menu item's action directly instead; `/usr/share/omarchy/default/omarchy/omarchy-menu.jsonc` maps each item to its command.
