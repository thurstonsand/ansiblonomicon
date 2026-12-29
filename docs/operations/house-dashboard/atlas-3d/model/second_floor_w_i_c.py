"""The guest closet, with the same adjustable system as the main closet."""

import random

from foyer import casing, switches
from guest_bedroom import flat, vent
from kit import *
from main_floor_w_i_c import Run, felt_bin, folded, hang

TALL = 96
ROOM = [[751.1, 378, 46.9, 59]]
DOOR = [762.1, 437, 25, 2]
OPENINGS = [(DOOR, 0, 80)]
FLOORS = ROOM + [DOOR]
EDGES = [752.1, 797, 379, 435.3]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
NEAR = 6
SLIT = 1
FAR, FAR_TRIANGLES = 512, 8000


def furnish(second):
    o = [flat(ROOM[0], 96), flat(DOOR, 80, "trim")]
    o += casing("x", 762.1, 787.1, 437, -1, 80) + switches("x", 793, 437, -1, 45)
    o += vent(773, 400, 0)
    o += [
        box("batten", 775, 432, 24, 5, 94.8, 96, "white", 0.2),
        box("diffuser", 775, 432, 23.4, 4.5, 93.8, 94.9, "shade", 0.4, 4),
    ]
    side, back = Run("z", 751.1, 1), Run("x", 378, 1)
    o += side.top(378.3, 431.9) + side.rail(378.3, 431.9)
    for z in (378.7, 404, 431.5):
        o += side.panel(z, 6)
    o += side.rod(378.7, 404, 80) + side.shelves(378.7, 404, 7, 43)
    o += side.shelves(404, 431.5, 7, 18, 28, 39, 52, 65, 76)
    o += back.top(765.3, 797.7) + back.rail(765.3, 797.7)
    for x in (776, 797.3):
        o += back.panel(x, 24)
    o += (
        back.shelves(776, 797.3, 46, 65)
        + back.rod(776, 797.3, 42)
        + back.rod(776, 797.3, 80)
    )
    rng = random.Random(42)
    colors = [
        "wine",
        "ivory",
        "denim",
        "camel",
        "sage",
        "navy",
        "rose",
        "cotton",
        "mustard",
    ]
    o += hang(back, rng, 777, 796, 42, [("shirt", m) for m in colors], 0.85)
    o += folded(back, rng, 787, 15, 46, ["navy", "rose", "denim"])
    o += folded(side, rng, 392, 15, 43, ["sage", "ivory"])
    for y in (18, 28, 39):
        rng.shuffle(colors)
        o += folded(side, rng, 412, 12, y, colors[:3]) + folded(
            side, rng, 424.5, 11, y, colors[3:7]
        )
    o += felt_bin(side, 418, 22, 9, 52) + felt_bin(side, 418, 22, 8, 76)
    return o, [], [], {}
