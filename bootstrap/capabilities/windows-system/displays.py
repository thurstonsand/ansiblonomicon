"""Reconcile active Windows display modes and NVIDIA output color settings."""

import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import tomllib
from typing import cast

if sys.platform != "win32":
    raise SystemExit("Windows display configuration runs only on Windows")


class DisplayDevice(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("name", wintypes.WCHAR * 32),
        ("description", wintypes.WCHAR * 128),
        ("flags", wintypes.DWORD),
        ("device_id", wintypes.WCHAR * 128),
        ("key", wintypes.WCHAR * 128),
    ]


class DisplayMode(ctypes.Structure):
    _fields_ = [
        ("device_name", wintypes.WCHAR * 32),
        ("spec_version", wintypes.WORD),
        ("driver_version", wintypes.WORD),
        ("size", wintypes.WORD),
        ("driver_extra", wintypes.WORD),
        ("fields", wintypes.DWORD),
        ("position_x", wintypes.LONG),
        ("position_y", wintypes.LONG),
        ("orientation", wintypes.DWORD),
        ("fixed_output", wintypes.DWORD),
        ("color", wintypes.SHORT),
        ("duplex", wintypes.SHORT),
        ("y_resolution", wintypes.SHORT),
        ("tt_option", wintypes.SHORT),
        ("collate", wintypes.SHORT),
        ("form_name", wintypes.WCHAR * 32),
        ("log_pixels", wintypes.WORD),
        ("bits_per_pixel", wintypes.DWORD),
        ("width", wintypes.DWORD),
        ("height", wintypes.DWORD),
        ("display_flags", wintypes.DWORD),
        ("refresh_hz", wintypes.DWORD),
        ("icm_method", wintypes.DWORD),
        ("icm_intent", wintypes.DWORD),
        ("media_type", wintypes.DWORD),
        ("dither_type", wintypes.DWORD),
        ("reserved1", wintypes.DWORD),
        ("reserved2", wintypes.DWORD),
        ("panning_width", wintypes.DWORD),
        ("panning_height", wintypes.DWORD),
    ]


class ColorSettings(ctypes.Structure):
    _fields_ = [
        ("format", ctypes.c_uint8),
        ("colorimetry", ctypes.c_uint8),
        ("dynamic_range", ctypes.c_uint8),
        ("bits_per_channel", ctypes.c_uint32),
        ("selection_policy", ctypes.c_uint32),
    ]

    @property
    def values(self) -> tuple[int, int, int]:
        return self.format, self.bits_per_channel, self.dynamic_range


class ColorData(ctypes.Structure):
    _fields_ = [
        ("version", ctypes.c_uint32),
        ("size", ctypes.c_uint16),
        ("command", ctypes.c_uint8),
        ("data", ColorSettings),
    ]

    def __init__(self, command: int) -> None:
        super().__init__()
        # NV_COLOR_DATA_V4 leaves desktop depth/HDR untouched; bpc is the output link depth.
        self.version = ctypes.sizeof(self) | (4 << 16)
        self.size = ctypes.sizeof(self)
        self.command = command


class Nvidia:
    def __init__(self, name: str) -> None:
        self.library = ctypes.CDLL("nvapi64.dll", winmode=0x800)
        query = self.library.nvapi_QueryInterface
        query.argtypes = [ctypes.c_uint32]
        query.restype = ctypes.c_void_p
        # Interface IDs and layouts: github.com/NVIDIA/nvapi (nvapi_interface.h, nvapi.h).
        initialize = ctypes.CFUNCTYPE(ctypes.c_int)(query(0x0150E828))
        self.check(initialize())
        get_display_id = ctypes.CFUNCTYPE(
            ctypes.c_int, ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32)
        )(query(0xAE457190))
        self.display_id = ctypes.c_uint32()
        self.check(get_display_id(name.encode("ascii"), ctypes.byref(self.display_id)))
        self.color_control = ctypes.CFUNCTYPE(
            ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ColorData)
        )(query(0x92F9D80D))

    @staticmethod
    def check(status: int) -> None:
        if status != 0:
            raise RuntimeError(f"NVIDIA display API failed: {status}")

    def colors(self) -> ColorData:
        colors = ColorData(1)  # NV_COLOR_CMD_GET
        self.check(self.color_control(self.display_id, ctypes.byref(colors)))
        return colors

    def set_colors(self, values: tuple[int, int, int]) -> None:
        colors = self.colors()
        colors.data.format, colors.data.bits_per_channel, colors.data.dynamic_range = (
            values
        )
        colors.data.colorimetry = 0 if values[0] == 0 else 0xFF
        colors.data.selection_policy = 0  # NV_COLOR_SELECTION_POLICY_USER
        colors.command = 3  # NV_COLOR_CMD_IS_SUPPORTED_COLOR
        self.check(self.color_control(self.display_id, ctypes.byref(colors)))
        colors.command = 2  # NV_COLOR_CMD_SET
        self.check(self.color_control(self.display_id, ctypes.byref(colors)))


def attached_displays() -> dict[str, str]:
    user32 = ctypes.windll.user32
    displays: dict[str, str] = {}
    adapter_index = 0
    adapter = DisplayDevice()
    adapter.size = ctypes.sizeof(adapter)
    while user32.EnumDisplayDevicesW(None, adapter_index, ctypes.byref(adapter), 0):
        if adapter.flags & 1:  # DISPLAY_DEVICE_ATTACHED_TO_DESKTOP
            monitor_index = 0
            monitor = DisplayDevice()
            monitor.size = ctypes.sizeof(monitor)
            while user32.EnumDisplayDevicesW(
                adapter.name, monitor_index, ctypes.byref(monitor), 0
            ):
                if monitor.flags & 1:
                    monitor_id = monitor.device_id.split("\\")[1]
                    if monitor_id in displays:
                        raise ValueError(f"multiple active monitors match {monitor_id}")
                    displays[monitor_id] = adapter.name
                monitor_index += 1
        adapter_index += 1
    return displays


def current_mode(name: str) -> DisplayMode:
    mode = DisplayMode()
    mode.size = ctypes.sizeof(mode)
    if not ctypes.windll.user32.EnumDisplaySettingsW(name, -1, ctypes.byref(mode)):
        raise ctypes.WinError()
    return mode


def set_mode(name: str, mode: DisplayMode) -> None:
    # Change only resolution and refresh; retain desktop position, rotation and other displays.
    mode.fields = 0x00080000 | 0x00100000 | 0x00400000
    for flags in (2, 1):  # CDS_TEST, then CDS_UPDATEREGISTRY
        result = ctypes.windll.user32.ChangeDisplaySettingsExW(
            name, ctypes.byref(mode), None, flags, None
        )
        if result != 0:
            raise RuntimeError(f"{name}: display mode rejected: {result}")


def reconcile_displays(declared: Path, *, check: bool) -> None:
    with declared.open("rb") as source:
        settings = cast(
            dict[str, dict[str, object]], tomllib.load(source).get("displays", {})
        )
    if not settings:
        return
    attached = attached_displays()
    depths = {6: 1, 8: 2, 10: 3, 12: 4, 16: 5}
    formats = {"rgb": 0, "ycbcr422": 1, "ycbcr444": 2, "ycbcr420": 3}
    ranges = {"full": 0, "limited": 1}
    for monitor_id, target in settings.items():
        for key in ("width", "height", "refresh_hz", "bits_per_channel"):
            if type(target[key]) is not int or cast(int, target[key]) <= 0:
                raise ValueError(f"{monitor_id}: {key} must be a positive integer")
        desired_mode = (target["width"], target["height"], target["refresh_hz"])
        desired_colors = (
            formats[cast(str, target["color_format"])],
            depths[cast(int, target["bits_per_channel"])],
            ranges[cast(str, target["dynamic_range"])],
        )
        name = attached.get(monitor_id)
        if name is None:
            print(f"windows-system: display {monitor_id}: disconnected, skipped")
            continue
        if list(attached.values()).count(name) > 1:
            raise ValueError(
                f"display {monitor_id}: cloned displays must be extended before configuring"
            )
        nvidia = Nvidia(name)
        mode = current_mode(name)
        before_mode = (mode.width, mode.height, mode.refresh_hz)
        colors = nvidia.colors()
        before_colors = colors.data.values
        if before_mode == desired_mode and before_colors == desired_colors:
            print(f"windows-system: display {monitor_id}: already configured")
            continue
        print(
            f"windows-system: display {monitor_id}: "
            f"{before_mode} -> {desired_mode}; "
            f"output -> {target['bits_per_channel']}-bit "
            f"{target['color_format']} {target['dynamic_range']}"
        )
        if check:
            continue
        if before_mode != desired_mode:
            mode.width = cast(int, target["width"])
            mode.height = cast(int, target["height"])
            mode.refresh_hz = cast(int, target["refresh_hz"])
            set_mode(name, mode)
        # A mode change can reset output color settings, so query again before changing them.
        colors = nvidia.colors()
        if colors.data.values != desired_colors:
            nvidia.set_colors(desired_colors)
        mode = current_mode(name)
        colors = nvidia.colors()
        if (
            mode.width,
            mode.height,
            mode.refresh_hz,
        ) != desired_mode or colors.data.values != desired_colors:
            raise RuntimeError(
                f"display {monitor_id}: settings still differ after apply"
            )
