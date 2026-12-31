# no9-type-s eGPU

I use the Sonnet Breakaway Box 850T5 for an RTX 5080 and to pass Thunderbolt through to the CalDigit Element 5 Hub. The Dell AW3423DW has two cables: DisplayPort from the RTX and HDMI from the laptop.

| Dock attached | Renderer | Dell input                |
| ------------- | -------- | ------------------------- |
| Before login  | RTX      | DisplayPort               |
| Never         | Intel    | HDMI, 3440×1440 at 100 Hz |

Attach the dock before login, and log out before unplugging it. Aquamarine 0.16.0 adds a hot-plugged GPU to a running session even when `AQ_DRM_DEVICES` doesn't list it, and crashed in `restateConnectors()` when the Thunderbolt link later dropped. The link dropped about three seconds after the lid closed, without a suspend. I don't know what caused the drop or whether closing the lid triggered it. Aquamarine merged fixes on December 13, 2026, after 0.16.0: `cc52ac6` ignores hot-plugged GPUs missing from `AQ_DRM_DEVICES`, and `080cf41` fixes the teardown.

## Gen4 and recovery

I boot **Omarchy (Sonnet Gen4)** with or without the dock. Hold Space at power-on and choose **Omarchy** for the stock kernel and the slower Gen1 setting. A new Gen4 image gets one try. If it doesn't reach systemd's boot-complete target, the next start uses stock Omarchy. A crash after that point still needs the Space menu.

`journalctl -b -k -g sonnet_gen4` should say `after NVIDIA bind: verified 16 GT/s x4` when docked. That's the short PCIe link inside the Sonnet, not the speed of the Thunderbolt cable. Before udev starts, `omarchy/sonnet/sonnet_gen4.c` registers a driver for the MSI RTX 5080 (`10de:2c02`, subsystem `1462:5315`). It sets the [Gen4 target and Hardware Autonomous Speed Disable](https://forums.developer.nvidia.com/t/389811/4) on the card and its Intel JHL9480 downstream port, retrains the link and checks both ends. If either check fails, it holds the card so NVIDIA can't claim it.

Secure Boot lockdown blocks `setpci` writes, and the stock kernel doesn't trust the firmware db for kernel modules. `omarchy/sonnet/rebuild` signs the module with a disposable key, puts its certificate in the kernel's reserved slot and signs the kernel and unified boot image with the already enrolled sbctl db key. Keep that key private. A fresh install needs the matching key and certificate in `/var/lib/sbctl/keys/db/`.

`sonnet-gen4.path` watches Omarchy's boot entry index. When Omarchy publishes a different image, `sonnet-gen4.service` removes the old Gen4 image before building its replacement. Check `journalctl -u sonnet-gen4.service` after an update. If the new kernel doesn't have matching headers or the compressed payload no longer fits, the stock entry stays bootable. After fixing the build, run `sudo systemctl start sonnet-gen4.service`. Rebuilding the same inputs doesn't reset a failed boot's counter.

## CalDigit USB devices missing

Thunderbolt can see the Element 5 even when `lsusb -d 2188:` shows none of its USB hubs. Reconnecting the Thunderbolt cable didn't bring them back. I left the Sonnet connected and unplugged the CalDigit's power supply for five seconds. The USB hubs and peripherals came back within seconds. Unmount any drives on the CalDigit before cutting power.

## Hub-only mode

To use the Sonnet as a hub only, add `module_blacklist=nvidia,nouveau,nova_core` to `omarchy/cmdline.d/egpu.conf`, run `mise omarchy -t omarchy-config` and reboot. A `blacklist nvidia` or `install nvidia /bin/false` rule in modprobe.d isn't enough: the driver still loaded on hotplug. The card still shows up in `lspci`, but `lspci -nnk -d 10de:2c02` should have no `Kernel driver in use` line.

With the driver blocked, a docked boot can leave a firmware image on the Dell's DisplayPort input. Hyprland ignores that output (`Unknown-1` in `omarchy/hypr/monitors.lua`), but it can't switch the Dell's input. Select HDMI on the monitor.

## Boot

- I haven't confirmed which screen shows the disk-unlock prompt on a docked boot. If the prompt isn't visible, boot with the lid open and the enclosure unplugged. The internal panel works for disk unlock undocked. `/etc/mkinitcpio.conf.d/nvidia.conf` is declared absent.
- `thunderbolt.host_reset=0` kept the tunnel the firmware built for the RTX 2070 at power-on ([NVIDIA/open-gpu-kernel-modules#974](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/974)). I left it off for the RTX 5080. The card fell off the bus with either setting, 22 seconds after driver load with the flag and 18 seconds without it.
- `omarchy/uwsm/egpu` waits up to ten seconds at login for the RTX when the Sonnet is attached, because autologin can start before the card registers. In hub-only mode the card never registers, so a docked login takes the full ten seconds.
- `omarchy/cmdline.d/crash-diagnostics.conf` turns soft and hard lockups into a panic and a reboot 15 seconds later, keeps the panic's last messages in EFI variables (read them from `/sys/fs/pstore` on the next boot), and enlarges the kernel log so a driver's error flood does not push out the start of the boot.
- `omarchy-config` uses `omarchy-boot-rebuild` to publish systemd-boot images when `/etc/cmdline.d`, `/etc/mkinitcpio.conf.d`, or `/etc/modprobe.d` changes after the boot entry index was last published.
- Hold Space at startup and choose **Omarchy (previous)** to boot the image from before the last rebuild. If both entries use the same kernel and that kernel won't boot, choose a pre-upgrade snapshot instead.

## Superwhisper

Superwhisper has no GPU setting and loads its models onto the strongest Vulkan device present when its service starts, about 3 GB on the RTX. A drop-in on its packaged user unit sets `VK_DRIVER_FILES` to Intel's Vulkan driver, so it stays on the integrated GPU and holds nothing on the eGPU when it is unplugged.

## Hyprland with the RTX enabled

Hyprland picks its renderer once at startup, the first GPU in `AQ_DRM_DEVICES`, and cannot change or release it while running ([hyprwm/aquamarine#416](https://github.com/hyprwm/aquamarine/issues/416)). A GPU that appears later is adopted only as a display-only secondary ([hyprwm/aquamarine#130](https://github.com/hyprwm/aquamarine/pull/130)), and Hyprland cannot choose a renderer per monitor ([hyprwm/aquamarine#318](https://github.com/hyprwm/aquamarine/issues/318)). So with Intel rendering, every frame for a monitor on the RTX is copied across Thunderbolt; that copy alone held the RTX at 85% and made the AW3423DW visibly choppy. The Arch wiki's [Hotplugging NVIDIA eGPU](https://wiki.archlinux.org/title/External_GPU#Hotplugging_NVIDIA_eGPU) does not avoid it: PRIME render offload moves apps onto the RTX, but Intel still composites, so frames still cross the link. `omarchy/uwsm/egpu` lists the NVIDIA card first in `AQ_DRM_DEVICES` whenever one is attached at login, so the RTX must be present before login, either attached at power-on or plugged in at the login screen. The built-in display then takes the copy instead, which matters little while docked with the lid closed.

Rendering on the RTX means Hyprland and every GPU-accelerated app in the session hold it open, so unplugging the eGPU while logged in takes the session down with it. Hyprland itself keeps running on the dead card, and the driver cannot finish removing a card Hyprland holds open, which also stalls any suspend started meanwhile: undocking with the lid closed left the laptop awake and hung for 20 minutes.

So `omarchy/udev/90-egpu-unplug-logout.rules` runs `egpu-unplug-logout` whenever a Thunderbolt device leaves, and if Hyprland's renderer no longer answers on the bus, it terminates the session, which releases the card and returns to the login screen. Its log is `journalctl -u 'egpu-unplug-logout-*'`. Logging out before unplugging still avoids losing the session's open windows.

## Hard freezes

The RTX 5080 has dropped off the bus both at logout and while driving the Dell at 3440×1440 at 175 Hz. On the latter boot the Sonnet port directly above the card logged `RxErr` and `BadTLP`, then NVIDIA logged `Xid 79, GPU has fallen off the bus`. Hyprland crashed after the link failed. These power settings were already in place:

- `omarchy/udev/90-egpu-link-awake.rules` runs `egpu-link-awake` when an NVIDIA PCI function appears, which disables ASPM and runtime suspend on it and every bridge up to the root port. This is scoped to the eGPU's own path instead of the global `pcie_aspm=off` and `pcie_port_pm=off`, which cost idle battery everywhere.
- `omarchy/modprobe.d/nvidia.conf` disables NVIDIA runtime D3 (`NVreg_DynamicPowerManagement=0`).
- `omarchy/cmdline.d/egpu.conf` disables Thunderbolt CLx (`thunderbolt.clx=0`).

NVIDIA 620.85.02 loaded `RMPcieLinkSpeed=0x80000000` ([lock at load](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/620.85.02/src/nvidia/interface/nvrm_registry.h)), but the Sonnet port still reported 16 → 5 → 2.5 → 5 → 2.5 GT/s at x4. The first fatal PCIe error came 730 ms after the last observed speed change. That doesn't tell me what caused it. [Another setup with the same Intel bridge](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/979#issuecomment-7249229958) stayed up with both ends pinned to Gen4, which the driver flag alone didn't achieve here.

The Dell went black first. Hyprland crashed allocating a framebuffer 60 seconds after `Xid 79`, about when the internal panel went black. Intel drives that panel, but the RTX was rendering both displays.

Asking NVIDIA to cap the link at Gen3 (`RMPcieLinkSpeed=0x000002a0`) didn't prevent another crash. On the first boot the port went from 16 to 8 GT/s during driver startup, then switched between 8, 5 and 2.5 GT/s before the journal cut off. On the next boot NVIDIA loaded the same option, but I don't have speed samples for that boot. The Sonnet's GPU-facing port logged `RxErr`, `BadTLP`, `MalfTLP` and `ACSViol` 97 seconds after NVIDIA DRM initialized. Both recovery attempts failed.

With the CalDigit disconnected and the Gen3 cap still in place, the RTX dropped off the bus 4 minutes 12 seconds after NVIDIA DRM initialized. The Sonnet port changed speed repeatedly. The last sample was 8 GT/s, up from 5 GT/s, 32 ms before `Xid 79`. The CalDigit doesn't have to be present for the failure. I don't know whether changing speed triggers it.

With the CalDigit still disconnected, `RMPcieLinkSpeed=0x800002aa` brought the link down to Gen1 (2.5 GT/s ×4) during startup and kept it there through five minutes on the desktop and a 30-second CUDA test. I sent 1,800 1080p frames to the RTX, rotated them both ways and got identical pixels back. The Sonnet's GPU-facing port logged no errors. Gen1 limits bandwidth, and this one run doesn't distinguish a problem changing speeds from a problem at higher speeds.

With both ends fixed at Gen4, the same 1,800 frames came back intact. I added the CalDigit downstream of the Sonnet and repeated the test in three batches with idle time between them. The card logged one more unsupported request at hotplug, but the GPU-facing port's error counters stayed at zero. [NVIDIA #1743](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1743) reports the same GPU and bridge dropping after hours, so a few minutes without a drop doesn't settle it. [Omarchy #19184](https://github.com/omacom/omarchy/issues/19184) covers a different failure during the host router reset at boot.

Aquamarine 0.16.0 fixed a separate crash at logout in `flushAsyncCommitEvents()` ([hyprwm/aquamarine#383](https://github.com/hyprwm/aquamarine/issues/383)).

A freeze takes the local journal with it, so capture from pod042 instead: `journalctl -f | ssh pod042 'cat >> ~/no9-egpu/journal.log'` keeps everything up to the last line that left the laptop.
