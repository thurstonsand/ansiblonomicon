# no9-type-s eGPU

I use the Sonnet Breakaway Box 850T5 for an RTX 5080 and to pass Thunderbolt through to the CalDigit Element 5 Hub. The Dell AW3423DW has two cables: DisplayPort from the RTX and HDMI from the laptop.

| Dock attached | Renderer | Dell input                |
| ------------- | -------- | ------------------------- |
| Before login  | RTX      | DisplayPort               |
| Never         | Intel    | HDMI, 3440×1440 at 100 Hz |

Attach the dock before login, and log out before unplugging it. Aquamarine 0.16.0 adds a hot-plugged GPU to a running session even when `AQ_DRM_DEVICES` doesn't list it, and crashed in `restateConnectors()` when the Thunderbolt link later dropped. The link dropped about three seconds after the lid closed, without a suspend. I don't know what caused the drop or whether closing the lid triggered it. Aquamarine merged fixes on December 13, 2026, after 0.16.0: `cc52ac6` ignores hot-plugged GPUs missing from `AQ_DRM_DEVICES`, and `080cf41` fixes the teardown.

## Hub-only mode

To use the Sonnet as a hub only, add `module_blacklist=nvidia,nouveau,nova_core` to `omarchy/cmdline.d/egpu.conf`, run `mise omarchy -t omarchy-config` and reboot. A `blacklist nvidia` or `install nvidia /bin/false` rule in modprobe.d isn't enough: the driver still loaded on hotplug. The card still shows up in `lspci`, but `lspci -nnk -d 10de:2c02` should have no `Kernel driver in use` line.

With the driver blocked, a docked boot can leave a firmware image on the Dell's DisplayPort input. Hyprland ignores that output (`Unknown-1` in `omarchy/hypr/monitors.lua`), but it can't switch the Dell's input. Select HDMI on the monitor.

## Boot

- I haven't confirmed which screen shows the disk-unlock prompt on a docked boot. If the prompt isn't visible, boot with the lid open and the enclosure unplugged. The internal panel works for disk unlock undocked. `/etc/mkinitcpio.conf.d/nvidia.conf` is declared absent.
- `omarchy/cmdline.d/egpu.conf` sets `thunderbolt.host_reset=0`. The firmware tunnels an enclosure attached at power-on, and the kernel's default USB4 host router reset tears that tunnel down after the driver has the card ([NVIDIA/open-gpu-kernel-modules#974](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/974)). An AMD USB4 host saw soft lockups with this setting ([kernel bugzilla 221319](https://bugzilla.kernel.org/show_bug.cgi?id=221319)), so suspect it first if boot starts hanging.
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

With an RTX 5080 in the enclosure, the card fell off the bus whenever it went idle. Once, Hyprland released it at logout and the eGPU link logged PCIe errors a second later before the machine reset. Once, 19 seconds after the driver bound it at boot, it stopped answering (`CmpltTO`, then `Xid 79, GPU has fallen off the bus`) and the machine reset 40 seconds later. Reports from the same enclosure ([NVIDIA/open-gpu-kernel-modules#979](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/979)) settle such failures by disabling link power management, so all of it is off for the eGPU:

- `omarchy/udev/90-egpu-link-awake.rules` runs `egpu-link-awake` when an NVIDIA PCI function appears, which disables ASPM and runtime suspend on it and every bridge up to the root port. This is scoped to the eGPU's own path instead of the global `pcie_aspm=off` and `pcie_port_pm=off`, which cost idle battery everywhere.
- `omarchy/modprobe.d/nvidia.conf` disables NVIDIA runtime D3 (`NVreg_DynamicPowerManagement=0`).
- `omarchy/cmdline.d/egpu.conf` disables Thunderbolt CLx (`thunderbolt.clx=0`).

The root port reports the 5080's link as 2.5 GT/s x4 on every boot. USB4 PCIe tunnels can report a nominal speed unrelated to the tunnel's throughput, so this is not yet evidence of a degraded link.

Aquamarine 0.16.0 fixed a separate crash at logout in `flushAsyncCommitEvents()` ([hyprwm/aquamarine#383](https://github.com/hyprwm/aquamarine/issues/383)).

A freeze takes the local journal with it, so capture from pod042 instead: `journalctl -f | ssh pod042 'cat >> ~/no9-egpu/journal.log'` keeps everything up to the last line that left the laptop.
