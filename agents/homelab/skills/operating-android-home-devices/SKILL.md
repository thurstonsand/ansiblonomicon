---
name: operating-android-home-devices
description: Controls the Galaxy Tab A11+ wall panel and Living Room Google TV Streamer through ADB. Use to see or drive either screen, open apps, adjust display or sleep behavior, or diagnose an existing remote connection.
---

# Operating Android home devices

Use pod042's `net-probe` namespace to reach both devices on Scanners. Run ADB as the checkout owner inside the namespace to reuse the authorized key, not as root. From another host, run the commands on pod042 through `agents/homelab/skills/operating-pod042/scripts/with-pod042-access ssh --`, using the Ansiblonomicon checkout as the working directory.

## Pick the device

From the checkout on pod042, define this shell function and list transports:

```sh
adb_home() {
  local adb
  adb=$(command -v adb) || adb="$PWD/.amp/in/android-tools/platform-tools/adb"
  sudo -n net-probe runuser -u "$(id -un)" -- "$adb" "$@"
}

adb_home devices -l
```

The fallback binary is the existing Platform Tools download on pod042. If neither binary exists, use `installing-software` to resolve the host dependency. Keep the ADB server on loopback in the probe namespace; there is no reason to forward a debug port across VLANs.

- **Galaxy Tab A11+ wall panel** (`SM_X230`): choose its `_adb-tls-connect._tcp` serial. If missing, use `adb_home mdns services` to find its current address and connect port, then `adb_home connect ADDRESS:PORT`. The Wi-Fi address and connect port can change. The tablet has stay-awake enabled while plugged in. If the transport is reachable but the display is asleep, send `KEYCODE_WAKEUP`; ADB cannot wake a tablet it cannot reach.
- **Living Room Google TV Streamer** (`kirkwood`): try `adb_home connect 10.10.40.158:5555` if wired debugging is enabled. The Streamer does not enable Wireless debugging over Ethernet. A factory reset clears its ADB authorization; if the endpoint refuses connections or is unauthorized, have the owner restore wired debugging and approve the key before trying to drive it. The address is a DHCP lease; use `surveying-the-network` to locate wired MAC `b4:23:a2:b0:56:41` on Scanners if the address changes.

Use `adb_home -s "$serial"` for every device command; set `serial` from the `device` row above. If the row is `unauthorized`, have the owner check the device's authorization prompt. If it is `offline`, recheck only that transport instead of restarting the shared ADB server.

## Drive and verify

Capture the current screen before navigating. After each meaningful action, capture again or check the foreground activity. Save captures under the checkout's ignored `.amp/in/` and inspect with `view_media`. Share only captures that exclude account details, pairing codes, and other secrets.

```sh
adb_home -s "$serial" exec-out screencap -p > .amp/in/android-screen.png
adb_home -s "$serial" shell dumpsys activity activities | grep -m1 topResumedActivity
```

- **Tablet:** Use `input tap X Y` or `input swipe X1 Y1 X2 Y2` with coordinates from the current capture. Open an app with `am start` and its launcher activity; use `KEYCODE_WAKEUP`, `KEYCODE_HOME`, and `KEYCODE_BACK` for display and navigation. Use `operating-home-assistant` for HA backend changes rather than driving the tablet UI.
- **Streamer:** Use `input keyevent KEYCODE_DPAD_UP`, `KEYCODE_DPAD_DOWN`, `KEYCODE_DPAD_LEFT`, `KEYCODE_DPAD_RIGHT`, or `KEYCODE_DPAD_CENTER` to move the focused control, and `KEYCODE_BACK` or `KEYCODE_HOME` to leave. Open Android Settings with `am start -a android.settings.SETTINGS`. Treat TV/HDMI power separately from the Streamer's Android display state; ADB connectivity does not prove the television is on.

For Thread diagnosis, compare the Streamer's `_meshcop._udp.local.` `xp` (Extended PAN ID) with the preferred mesh in HA. An enabled Thread toggle or a working Google Home tile does not prove they share a mesh. The retail ADB shell lacks `THREAD_NETWORK_TESTING`, so use the advertised ID instead of retrying `cmd thread_network ot-ctl`. Keep Thread provisioning and resets separate from ordinary device control.
