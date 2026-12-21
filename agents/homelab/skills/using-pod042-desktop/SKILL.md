---
name: using-pod042-desktop
description: Drives pod042's shared Desktop tab with Wayland keyboard, mouse, clipboard, and screenshots. Use for GUI work on pod042, including browser chrome; web pages belong to `browsing`.
---

# Using pod042's desktop

Run on pod042 as `thurstonsand`. Amp's Desktop tab and the laptop's `pod042-desktop` viewer share one persistent labwc session, owned by `dev.mise.desktop-session.service` independently of Amp. The windows you drive are the windows the user watches. Control it with `wlrctl`, `wtype`, `wl-clipboard`, and `grim`. For service changes, use `operating-pod042` and read `bootstrap/targets/pod042/remote-development/README.md` in ansiblonomicon. ChatGPT and 1Password are ordinary windows on this desktop holding login state; interact with them only when the task names them.

Amp restarts reconnect the stream without restarting this compositor or its apps. Restarting `dev.mise.desktop-session.service` does restart the apps and locks 1Password. Use `labwc --reconfigure` for configuration changes that do not need a restart. Switch windows with Alt-Tab, Ctrl-Alt-Space's window menu, or `wlrctl toplevel focus`.

## Wayland environment

Source the persistent desktop's environment in the same shell as every GUI command:

```sh
set -a
. "/run/user/$(id -u)/pod042-desktop/environment"
set +a
```

A missing environment file or Wayland socket means the persistent session has failed: diagnose `dev.mise.desktop-session.service` through `operating-pod042`. The gateway also republishes these values in Amp's generated environment file for tools that use that path. Amp's unused compositor is not the desktop to control.

## Windows

```sh
setsid foot --title=my-task-term >/dev/null 2>&1 </dev/null &
wlrctl toplevel waitfor title:my-task-term
wlrctl toplevel list
wlrctl toplevel focus title:my-task-term
wtype -M logo -k Left -m logo        # snap the focused window to the left half; -k Right for the right
wlrctl toplevel close title:my-task-term
```

`wlrctl` has no `--help`; `man wlrctl` lists its actions and match syntax. Give each window you launch a unique title. `title:` and `app_id:` match whole values; `wlrctl toplevel list` prints the current ones, which shells and pages can change. Native Wayland apps (`foot`, Chromium, Thunar) and X11 apps under Xwayland all take this input.

## Keyboard, pointer, and clipboard

`wtype` types into the focused window. Focus your target, confirm it with `wlrctl toplevel find title:my-task-term state:active`, then type:

```sh
wtype 'ls -la'; wtype -k Return
wtype -M ctrl c -m ctrl              # hold, press, release
wtype -M ctrl -M shift v -m shift -m ctrl   # paste in foot
```

Group predictable keystrokes in one `wtype` call. End the call at any key that can submit, open a dialog, or change windows. Confirm the active target again before sending more keys.

`wlrctl pointer move` is relative and works in logical pixels, while `grim` captures physical pixels. The user's viewer sets the output scale, so divide screenshot coordinates by `wlr-randr`'s `Scale:` and anchor at the top-left corner:

```sh
click() {   # x y in grim screenshot pixels
  s=$(wlr-randr | awk '/Scale:/{print $2}')
  wlrctl pointer move -100000 -100000
  wlrctl pointer move "$(awk "BEGIN{print int($1/$s)}")" "$(awk "BEGIN{print int($2/$s)}")"
  wlrctl pointer click "${3:-left}"
}
click 960 400
wlrctl pointer scroll 3 0            # dy dx
printf %s 'text' | wl-copy >/dev/null 2>&1   # wl-copy stays running to serve the clipboard
wl-paste -n
```

Chromium's address bar triggers inline autocomplete from history, so typing a URL and pressing Return can land on a different page; paste it instead:

```sh
printf %s 'https://example.com/' | wl-copy >/dev/null 2>&1
wtype -M ctrl l -m ctrl -s 200 -M ctrl v -m ctrl -s 200 -k Return   # -s waits ms; without them a new tab drops the paste
```

Drive input only through `wtype` and `wlrctl`; each adds its own virtual device. The Waymote gateway's `/control` socket belongs to the user's viewer, and connecting to it takes input away from them.

## Screenshots

```sh
grim /absolute/path/desktop.png
grim -g '400,0 400x720' /absolute/path/region.png   # -g takes logical pixels
```

Before choosing coordinates, check `wlr-randr` and a fresh capture because the viewer can resize or rescale the output at any time.

A dispatched action is not success. Verify the result with `wlrctl` window state or the output file when possible. Capture the screen when you need to see a field, dialog, or other visual change.

## Browser

For web pages in the desktop Chromium, follow `browsing`.
