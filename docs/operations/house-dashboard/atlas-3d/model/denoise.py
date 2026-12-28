"""Open Image Denoise, straight from the library Blender ships."""

import ctypes
import glob
import os
import sys

import numpy as np

lib = max(
    p
    for n in ("libOpenImageDenoise.so*", "libOpenImageDenoise.dylib")
    for p in glob.glob(os.path.join(sys.prefix, "lib/python*/site-packages/bpy/lib", n))
)
D = ctypes.CDLL(lib)
P = ctypes.c_void_p
for n, res, args in (
    ("NewDevice", P, [ctypes.c_int]),
    ("CommitDevice", None, [P]),
    ("NewFilter", P, [P, ctypes.c_char_p]),
    (
        "SetSharedFilterImage",
        None,
        [P, ctypes.c_char_p, P, ctypes.c_int] + [ctypes.c_size_t] * 5,
    ),
    ("SetFilterBool", None, [P, ctypes.c_char_p, ctypes.c_bool]),
    ("CommitFilter", None, [P]),
    ("ExecuteFilter", None, [P]),
    ("GetDeviceError", ctypes.c_int, [P, ctypes.POINTER(ctypes.c_char_p)]),
):
    f = getattr(D, "oidn" + n)
    f.restype, f.argtypes = res, args
device = D.oidnNewDevice(1)
D.oidnCommitDevice(device)


def denoised(src):
    """Smooths a height by width by 3 picture of 32-bit floats."""
    out = np.empty_like(src)
    f = D.oidnNewFilter(device, b"RT")
    D.oidnSetFilterBool(f, b"hdr", True)
    for n, i in ((b"color", src), (b"output", out)):
        D.oidnSetSharedFilterImage(
            f, n, i.ctypes.data, 3, src.shape[1], src.shape[0], 0, 0, 0
        )
    D.oidnCommitFilter(f)
    D.oidnExecuteFilter(f)
    why = ctypes.c_char_p()
    if D.oidnGetDeviceError(device, ctypes.byref(why)):
        raise RuntimeError(why.value)
    return out
