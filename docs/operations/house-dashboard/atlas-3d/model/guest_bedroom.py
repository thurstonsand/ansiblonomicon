"""The queen bed and Chance's long ramp face the two doors off the guest bedroom."""

import furniture as F
from foyer import casing, switches
from kit import *
from main_bedroom import quilt

TALL = 96
ROOM = [[751.1, 441, 150.9, 189.5]]
DOORS = [[749.1, 447, 2, 30], [762.1, 439, 25, 2], [849.5, 439, 25, 2]]
OPENINGS = [(r, 0, 80) for r in DOORS] + [([902, 570, 6.9, 50], 44, 80)]
FLOORS = ROOM + DOORS
EDGES = [752.8, 900.3, 442.7, 628.8]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
SLIT = 0.6
FAR_TRIANGLES = 9000

PALETTE.update(
    {
        "percale": ((0.87, 0.70, 0.68), 1),
        "mist": ((0.55, 0.65, 0.66), 1),
        "fur": PALETTE["cream"],
        "oak slat": ((0.55, 0.31, 0.16), 0.45),
        "aloft": PALETTE["ceiling"],
    }
)


def flat(rect, y, mat="vault"):
    x, z, w, d = rect
    return quad(
        "ceiling",
        [(x, z, y), (x + w, z, y), (x + w, z + d, y), (x, z + d, y)],
        (0, 0, -1),
        mat,
    )


def vent(x, z, turn):
    pieces = [flat([x - 6.5, z - 2.8, 13, 5.6], 95.7, "aloft")]
    for s in (-1, 1):
        for i in range(10):
            a = x + s * (0.5 + i * 0.54)
            pieces.append(
                quad(
                    "slot",
                    [
                        (a + u, z + v, 95.62)
                        for u, v in ((0, -2), (0.3, -2), (0.3, 2), (0, 2))
                    ],
                    (0, 0, -1),
                    "vault",
                )
            )
    return spun(pieces, x, z, turn)


def bed():
    # MALM queen: 66 1/8 by 83 1/8, with a 39 3/8 inch headboard.
    x = 788
    o = [
        box("headboard", x, 627.7, 66.125, 2.1, 0.3, 39.7, "oak slat", 0.13),
        box("footboard", x, 546.6, 66.125, 2, 0.3, 15.3, "oak slat", 0.13),
        box("mattress", x, 587, 60, 79.5, 12, 26.8, "percale", 1.55, 6),
        box("shag", 790, 571, 76, 108, 0.31, 0.93, "fur", 0.3),
        box("runner", 777, 500, 24, 34, 0.32, 0.58, "haze", 0.12),
    ]
    for side in (-1, 1):
        o.append(box("rail", x + 31.55 * side, 587, 3, 79, 8.55, 15.3, "maple", 0.12))
        c = x + 14.8 * side
        o += spun(
            [
                cushion(
                    "pillow",
                    c,
                    615,
                    27,
                    18,
                    27.1,
                    31,
                    "percale",
                    1.9,
                    cuts=16,
                    seed=side + 2,
                )
            ],
            c,
            615,
            side * 4,
        )
    cover = quilt(x - 18, x + 39, 557, 617, 28.2)
    cover.data.materials[0] = material("percale")
    o += spun([cover], x, 587, -90)
    for i in range(3):
        o.append(
            cushion(
                "fold",
                x + 9,
                589 + i * 0.5,
                41,
                14 - i,
                28.4 + i * 1.3,
                30 + i * 1.3,
                "mist",
                0.6,
                cuts=16,
                seed=i,
            )
        )
    return o


def ramp():
    """Two wooden runners frame the tread, flush with its top from the rug to the footboard."""
    o = []
    for x, w, mat in (
        (777.5, 14, "ink"),
        (770.05, 0.9, "birch"),
        (784.95, 0.9, "birch"),
    ):
        p = box("tread", x, 528, w, 40, -0.75, 0.75, mat, 0.11)
        p.data.transform(
            Matrix.Translation(at(x, 528, 10.8))
            @ Matrix.Rotation(-math.radians(28.5), 4, "X")
            @ Matrix.Translation(-at(x, 528))
        )
        o.append(p)
    for x in (770.2, 784.8):
        o += [
            box("foot", x, 528, 1.1, 30, 0.94, 2.05, "birch", 0.16),
            strut("brace", (x, 542, 1.5), (x, 535, 14), 0.65, 0.65, "birch"),
            strut("bolt", (x - 0.7, 535, 14), (x + 0.7, 535, 14), 0.25, 0.25, "chrome"),
        ]
    return o


def tables():
    x, z = 835.7, 620.5
    o = [
        box("top", x, z, 17, 17, 22.5, 23.3, "trim", 0.14),
        box("drawer", x, z, 15.3, 16, 16.8, 22.35, "paint", 0.12),
        strut(
            "escutcheon", (x, z - 8, 19.6), (x, z - 8.2, 19.6), 1.4, 1.3, "brass", 32
        ),
        strut("pull", (x, z - 8.2, 19.6), (x, z - 9, 19.6), 0.45, 0.67, "dark", 24),
    ]
    for a in (-7.8, 7.8):
        for b in (-7.8, 7.8):
            o.append(box("leg", x + a, z + b, 1, 1, 0.3, 22.5, "trim", 0.08))
    # Two pleated cones with a small brass cap.
    for low, high, bottom, top in ((23.3, 31, 3, 1.7), (30, 34, 7.4, 1.1)):
        rings = [
            [
                (
                    x + (r + i % 2 * 0.46) * math.cos(i * math.pi / 32),
                    z + (r + i % 2 * 0.46) * math.sin(i * math.pi / 32),
                    y,
                )
                for i in range(64)
            ]
            for r, y in ((bottom, low), (top, high))
        ]
        bm = bmesh.new()
        a, b = [[bm.verts.new(at(*v)) for v in row] for row in rings]
        for i in range(64):
            bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
        o.append(finish(bm, "pleats", "shade"))
    o.append(lathe("finial", x, z, [(1.45, 34), (0.9, 34.25), (0.1, 34.25)], "brass"))
    # BURVIK: a 38 cm tray, 45 cm off the floor, 78 cm to the handle.
    x, z = 876, 620
    o.append(
        lathe(
            "tray",
            x,
            z,
            [
                (0.1, 15.8),
                (7.4, 15.8),
                (7.5, 18),
                (7.25, 18),
                (7.16, 16.1),
                (0.1, 16.1),
            ],
            "metal",
            48,
        )
    )
    for t in (0, math.tau / 3, 2 * math.tau / 3):
        o.append(
            strut(
                "leg",
                (x + 8 * math.cos(t), z + 8 * math.sin(t), 0.3),
                (x + 5 * math.cos(t), z + 5 * math.sin(t), 16),
                0.29,
                0.38,
                "metal",
            )
        )
    path = [
        (x + 6.9 * math.cos(t), z + 2, 24 + 6.9 * math.sin(t))
        for t in (math.pi * i / 28 for i in range(29))
    ]
    return o + tube(
        "handle", [(x + 6.9, z + 2, 16), *path, (x - 6.9, z + 2, 16)], 0.27, "metal"
    )


def furnish(second):
    o = [flat(ROOM[0], 96)] + [flat(r, 80, "trim") for r in DOORS]
    o += casing("z", 447, 477, 751.1, 1, 80) + F.six_panel(751.8, 448, 29, 79.6, 44)
    for x in (762.1, 849.5):
        o += casing("x", x, x + 25, 441, 1, 80)
    o += F.six_panel(762.8, 441.5, 24, 79.6, 59)
    o += switches("z", 484, 751.1, 1, 45, 2) + F.outlet(901.7, 613, "z")
    window = F.windows(902, 563.5, 50, 44, 80, 2)
    window += [
        box("blind", 927, 568.9, 48, 0.9, 72 + i * 0.69, 72.46 + i * 0.69, "paint", 0.1)
        for i in range(11)
    ]
    o += spun(window, 902, 570, 90) + vent(886, 490, 90) + vent(886, 589, 90)
    o += bed() + ramp() + tables() + F.purifier(894, 621.5)
    for i in range(32):
        t = math.tau * i / 32
        o.append(
            box(
                "grille",
                894 + 4 * math.cos(t),
                621.5 + 4 * math.sin(t),
                3.6,
                0.22,
                22.16,
                22.24,
                "heather",
                rot=i * 360 / 32 + 15,
            )
        )
    return o, [], [], {}
