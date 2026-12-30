"""Yanie's upstairs office. The landing owns the closed door across the corner."""

from math import cos, sin, pi, tau
import random

import furniture as F
from breakfast_nook import shutter
from foyer import arched, casing, slab
from garage import words
import kit
from kit import (
    PALETTE,
    at,
    bmesh,
    box,
    cushion,
    finish,
    math,
    oblong,
    plate,
    quad,
    spun,
    strut,
    lathe,
)
from laundry import hung, skin

TALL = 95.5
ROOM = [
    [397.7, 336.7, 179.1, 100.5],
    [397.7, 437.2, 151.9, 31.5],
    [581, 336.7, 29.9, 96.5],
]
CLOSET = [576.8, 355, 4.2, 60]
OPENINGS = [([390.7, 413, 7, 49], 45, 80), (CLOSET, 0, 80)]
FLOORS = [*ROOM, CLOSET]
EDGES = [399.6, 574.6, 337.6, 467.6]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
SLIT = 0.55
FAR_TRIANGLES = 14000
PALETTE.update(
    {
        "fur": ((0.78, 0.71, 0.55), 1),
        "mint": ((0.27, 0.69, 0.54), 0.5),
        "pea": ((0.24, 0.43, 0.14), 0.8),
        "fern": ((0.065, 0.31, 0.145), 0.45),
        "lilac": ((0.49, 0.36, 0.68), 0.7),
        "orchid": ((0.55, 0.07, 0.29), 1),
        "blossom": ((0.82, 0.38, 0.46), 0.8),
        "berry": ((0.31, 0.018, 0.025), 0.55),
        "lagoon": ((0.014, 0.22, 0.34), 1),
        "sun": ((0.86, 0.66, 0.17), 0.9),
        "plush": ((0.82, 0.73, 0.29), 1),
        "mulberry": ((0.09, 0.014, 0.12), 1),
        "pouf": ((0.12, 0.235, 0.23), 1),
        "mesh": ((0.048, 0.052, 0.057), 1),
        "screen": ((0.006, 0.007, 0.012), 0.25),
        "peach": ((0.83, 0.48, 0.3), 0.8),
        "silver": ((0.45, 0.45, 0.43), 0.35),
        "caramel": ((0.55, 0.32, 0.15), 0.6),
        "aloft": PALETTE["paint"],
        "canted": PALETTE["fabric"],
    }
)


def tinted(surface, color):
    """Keep the bake's color and roughness, but name the surface for pack.mjs."""
    name = f"{surface}:{color}"
    PALETTE[name] = PALETTE[color]
    return name


def oval(x, z, y, w, d, h, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=1)
    for v in bm.verts:
        v.co = at(x + v.co.x * w / 2, z - v.co.y * d / 2, y + v.co.z * h / 2)
    bm.normal_update()
    return finish(bm, "oval", mat, True)


def tube(name, path, r, mat):
    return kit.tube(name, path, r, mat)[0]


def ring(x, z, y, w, h, r, mat):
    return tube(
        "hoop",
        [(x + w * cos(i * pi / 20), z, y + h * sin(i * pi / 20)) for i in range(41)],
        r,
        mat,
    )


def shell():
    o = [
        box("sill", 398, 437.5, 4, 55, 44, 45, "trim"),
        box("apron", 398.3, 437.5, 1, 54, 41.8, 44, "trim"),
        box("head", 398.3, 437.5, 1, 55, 80, 83, "trim"),
    ]
    for z in (411.5, 463.5):
        o.append(box("casing", 398.3, z, 1, 3, 45, 80, "trim"))
    for i in range(4):
        a = 397.7 - 24.5 + i * 12.25
        o += spun(shutter(a, a + 12.25, 45, 80, 437.5, i % 2), 397.7, 437.5, 90)
    o += casing("z", 355, 415, 576.8, -1, 80)
    for z, rot in ((355, 90), (415, -90)):
        o += F.six_panel(577.6, z, 29.96, 79.9, rot)
    o.append(box("stop", 579, 385, 1, 60, 0.3, 80, "trim"))
    # Across the corner, the opposite casing is 4.2 inches along x from ours.
    x, z = 549.6, 465
    angle = math.degrees(math.atan2(-27.8, 27.2))
    a, b = 8.14, 36.74
    door = casing("x", x + a, x + b, z, -1, 80)
    for p, q, h in ((0, a, 0), (b, 38.9, 0), (a, b, 80)):
        door.append(
            box("return", x + (p + q) / 2, z + 1.4, q - p, 2.8, h, TALL, "wall")
        )
    door += F.six_panel(x + a + 0.2, z + 0.9, b - a - 0.4, 79.6, 0)
    o += hung("north", spun(door, x, z, angle))
    o.append(
        quad(
            "threshold",
            [(x, z, 0.3), (x, 437.2, 0.3), (576.8, 437.2, 0.3)],
            (0, 0, 1),
            "floor",
        )
    )
    for pos in (474, 483, 488):
        o += F.outlet(pos, 468.3, "x")
    o += F.outlet(555, 337.1, "x") + F.outlet(398.1, 442, "z")
    o.append(
        quad(
            "vent",
            [(x, z, 95.1) for x, z in [(409, 428), (415, 428), (415, 442), (409, 442)]],
            (0, 0, -1),
            "aloft",
        )
    )
    for i in range(23):
        z = 429 + i * 0.54
        o.append(
            quad(
                "slot",
                [(410, z, 95), (414, z, 95), (414, z + 0.23, 95), (410, z + 0.23, 95)],
                (0, 0, -1),
                "canted",
            )
        )
    return o


def lantern():
    x, z = 409, 457
    o = []
    for i in range(3):
        a = tau * i / 3
        o.append(
            strut(
                "leg",
                (x + 7 * cos(a), z + 7 * sin(a), 0.3),
                (x + 4 * cos(a), z + 4 * sin(a), 10),
                0.23,
                0.46,
                "birch",
            )
        )
    rings = []
    for i, (h, r) in enumerate(
        ((8, 5), (14, 7.8), (22, 8.7), (30, 8.5), (37, 7.3), (41, 4.6))
    ):
        row = [
            (x + r * cos(a), z + r * sin(a), h)
            for a in ((j + i * 0.5) * tau / 8 for j in range(8))
        ]
        if rings:
            for j, p in enumerate(row):
                q = rings[-1][j]
                for tri in ((p, q, rings[-1][(j + 1) % 8]), (p, row[j - 1], q)):
                    o.append(quad("fold", tri, (p[0] - x, p[1] - z, 0), "shade"))
                o.append(strut("batten", p, q, 0.13, 0.13, "birch"))
        rings.append(row)
    return o + [oval(x, z, 24, 6, 6, 9, "white")]


def cat_house():
    o = []
    for h, hole in (
        (0.4, arched(379, 4, 1.6, 6)),
        (11.6, oblong(376, 16.7, 4.2, 2.6, 1.28)),
    ):
        o += slab(
            "den",
            "x",
            412.5,
            413,
            [oblong(379, h + 5.55, 17.6, 11.1, 0.6), hole[::-1]],
            "sisal",
        )
        o.append(
            tube("fleece", [(413.15, z, y) for z, y in hole + [hole[0]]], 0.56, "linen")
        )
        o += [
            box("side", 405, z, 15, 0.5, h, h + 11.1, "sisal") for z in (370.45, 387.55)
        ]
        o += [
            box("bed", 405, 379, 15, 17, h, h + 0.6, "taupe"),
            box("back", 398.25, 379, 0.5, 17, h, h + 11, "sisal"),
        ]
    rim = oblong(405.7, 379, 14.7, 16.8, 1.4)
    return o + [
        tube("fleece", [(x, z, 22.9) for x, z in rim + [rim[0]]], 0.69, "linen"),
        cushion("perch", 405.7, 379, 14, 16, 21.6, 23, "mint", 0.35),
        oval(406, 373, 24.5, 7, 4, 4, "yellow"),
        box("tag", 413.1, 384, 0.18, 1.9, 19, 21, "walnut"),
    ]


def figure(x, z, y, h, coat, kind, face="peach", front=1):
    """Little vinyl figures, in local units of one figure's height."""
    o = []

    def bead(u, v, t, w, d, b, m):
        o.append(oval(x + h * u, z + h * v * front, y + h * t, h * w, h * d, h * b, m))

    for s in (-1, 1):
        bead(
            s * 0.12,
            0.04,
            0.08,
            0.21,
            0.33,
            0.16,
            "cream" if kind != "duck" else "yellow",
        )
        bead(s * 0.21, 0.05, 0.31, 0.14, 0.19, 0.25, coat)
    bead(0, 0, 0.3, 0.47, 0.42, 0.47, coat)
    bead(0, 0, 0.67, 0.68, 0.57, 0.59, coat)
    bead(0, 0.135, 0.64, 0.56, 0.4, 0.44, face)
    for s in (-1, 1):
        bead(0.106 * s, 0.323, 0.65, 0.048, 0.042, 0.064, "dark")
        if kind in ("rabbit", "bear", "cat"):
            bead(
                0.19 * s,
                0,
                0.98 if kind == "rabbit" else 0.88,
                0.17,
                0.16,
                0.39 if kind == "rabbit" else 0.21,
                coat,
            )
        if kind == "cat":
            bead(s * 0.19, 0.27, 0.57, 0.09, 0.04, 0.045, "coral")
    if kind in ("hat", "duck"):
        bead(0, 0, 0.92, 0.57, 0.5, 0.26, "lagoon" if kind == "hat" else "orchid")
        bead(0, 0.13, 0.84, 0.66, 0.56, 0.065, "denim" if kind == "hat" else "berry")
    bead(
        0,
        0.34,
        0.57,
        0.27 if kind == "duck" else 0.069,
        0.12 if kind == "duck" else 0.04,
        0.085 if kind == "duck" else 0.044,
        "yellow" if kind == "duck" else "walnut",
    )
    return o


def collectibles():
    o = []
    for i, (a, b) in enumerate(
        ((499, 514), (505, 521), (500, 515), (505, 521), (503, 518))
    ):
        y = 47 + i * 3.19
        o.append(box("ledge", (a + b) / 2, 338.65, b - a, 3.6, y - 0.29, y, "birch"))
        if i:
            x = [0, 505, 515, 506, 517][i]
            for u in (x - 0.47, x + 0.47):
                o.append(box("ladder", u, 340.2, 0.1, 0.12, y - 3.2, y + 0.33, "fern"))
            for k in range(5):
                o.append(
                    box(
                        "rung",
                        x,
                        340.22,
                        1,
                        0.13,
                        y - 2.91 + 0.62 * k,
                        y - 2.82 + 0.62 * k,
                        "fern",
                    )
                )
    for level, row in enumerate(
        (
            [
                (500.5, 2.5, "pea", "bear", "pea"),
                (503, 2.6, "white", "cat", "peach"),
                (507.4, 1.9, "sun", "duck", "sun"),
                (509.6, 1.9, "cream", "cat", "white"),
            ],
            [
                (507, 2.3, "lagoon", "bear", "linen"),
                (509.4, 2, "white", "hat", "pea"),
                (512.8, 2.55, "denim", "rabbit", "peach"),
                (518, 2.8, "orchid", "bear", "peach"),
            ],
            [
                (501.5, 3.55, "sun", "hat", "peach"),
                (503.5, 2.45, "pea", "bear", "pea"),
                (509.4, 2.5, "white", "cat", "white"),
                (512.1, 1.8, "sun", "duck", "sun"),
                (514, 2.2, "pea", "hat", "pea"),
            ],
            [
                (506.5, 2.5, "white", "bear", "peach"),
                (509, 2.7, "denim", "hat", "peach"),
                (511.4, 2, "caramel", "bear", "peach"),
                (518.8, 2.25, "blossom", "rabbit", "peach"),
            ],
            [
                (505, 4.4, "orchid", "bear", "peach"),
                (508.6, 4.2, "sun", "rabbit", "white"),
                (513, 4.8, "heather", "cat", "peach"),
                (516.8, 3.2, "lagoon", "bear", "blush"),
            ],
        )
    ):
        for x, h, m, k, f in row:
            o += figure(x, 338.95, 47 + level * 3.19, h, m, k, f)
    o += [
        box("wind-up music box", 512.2, 338.9, 2.75, 2, 47, 48.6, "bench"),
        box("bus", 506.4, 339, 2.6, 1.3, 53.78, 54.96, "yellow"),
        box("print", 502.7, 337.1, 4, 0.22, 47, 52.95, "mint"),
    ]
    for i in range(5):
        o.append(
            box(
                "bus pane", 505.45 + i * 0.44, 339.69, 0.29, 0.12, 54.32, 54.83, "smoke"
            )
        )
        for j in range(3):
            o.append(
                oval(
                    511.27 + i * 0.45, 339.94, 47.32 + j * 0.46, 0.15, 0.1, 0.15, "sun"
                )
            )
    for s in (-1, 1):
        o.append(oval(506.4 + s * 0.87, 339.55, 53.75, 0.68, 0.4, 0.68, "dark"))
    return hung("west", o + flowers(520, 339, 50.19, 1.1))


def flowers(x, z, y, r):
    o = [oval(x, z, y + 0.6 * r, 1.6 * r, 1.6 * r, 1.5 * r, "clay")]
    for i in range(7):
        a = i * 2.4
        p = (
            x + r * cos(a) * 0.66,
            z + r * sin(a) * 0.66,
            y + r * (1.69 + 0.31 * sin(i * 4)),
        )
        o += [
            strut("stem", (x, z, y + r), p, 0.075 * r, 0.04 * r, "leaf"),
            oval(*p, 0.65 * r, 0.64 * r, 0.6 * r, ["blossom", "coral", "rose"][i % 3]),
        ]
    return o


def macrame():
    o = [
        box("dowel", 551, 337.5, 13, 0.5, 66.3, 66.8, "walnut"),
        tube(
            "cord",
            [(545, 337.5, 66.5), (551, 337.5, 75), (557, 337.5, 66.5)],
            0.085,
            "cream",
        ),
        oval(551, 337.7, 75, 1.7, 0.4, 1.7, "brass"),
        oval(551, 337.7, 58, 6.1, 0.5, 6.1, "silver"),
    ]
    for i in range(16):
        a = i * pi / 8
        o.append(
            strut(
                "ray",
                (551, 337.65, 75),
                (551 + (4 - i % 2) * cos(a), 337.65, 75 + (4 - i % 2) * sin(a)),
                0.1,
                0.06,
                "brass",
            )
        )
    for r in (3, 3.45, 5.6, 6):
        o.append(ring(551, 338, 58, r, r, 0.135, "cream"))
    for i in range(32):
        a = i * pi / 16
        for s in (-1, 1):
            b = a + s * pi / 10
            o.append(
                tube(
                    "knot",
                    [
                        (551 + 3.5 * cos(a), 338, 58 + 3.5 * sin(a)),
                        (551 + 5.6 * cos(b), 338.1, 58 + 5.6 * sin(b)),
                    ],
                    0.088,
                    "linen",
                )
            )
        u = (i - 15.5) * 0.30
        top = math.sqrt(36 - u * u)
        o.append(
            tube(
                "hitch",
                [
                    (551 + u + 0.1 * sin(j * 2 + i), 337.7, 66.5 - (8.5 - top) * j / 14)
                    for j in range(15)
                ],
                0.12,
                "cream",
            )
        )
        o.append(
            tube(
                "fringe",
                [
                    (551 + u, 337.7, 58 - top),
                    (551 + u, 337.7, 49 + abs(u) * 0.98),
                    (551 + u + 0.14 * sin(i), 337.8, 40),
                    (551 + u + 0.24 * cos(i), 338, 31 + sin(i * 3)),
                ],
                0.106,
                "cream",
            )
        )
    for j in range(4):
        o.append(
            tube(
                "chevron",
                [
                    (546, 338, 54 + j * 0.41),
                    (551, 338, 49 + j * 0.41),
                    (556, 338, 54 + j * 0.41),
                ],
                0.14,
                "linen",
            )
        )
    o += [
        box("hessian", 533, 337.4, 8.5, 0.9, 53, 61.5, "taupe"),
        oval(533, 338, 56.2, 1.55, 0.46, 3.55, "sisal"),
        oval(533, 338.1, 58.6, 5, 0.65, 2.55, "berry"),
        oval(533, 338.2, 54, 5, 0.37, 0.7, "leaf"),
    ]
    for i in range(16):
        a = i * 2.4
        o.append(
            oval(
                533 + 2 * cos(a) * math.sqrt(i / 16),
                338.42,
                58.6 + sin(a) * math.sqrt(i / 16),
                0.24,
                0.17,
                0.25,
                "linen",
            )
        )
    o += [
        tube(
            "hanger",
            [(540, 337.4, 49.8), (542, 337.4, 56), (544, 337.4, 49.8)],
            0.06,
            "ink",
        ),
        box("tile", 542, 337.5, 5, 0.38, 45, 50, "mint"),
        box("message", 542, 337.75, 3.7, 0.12, 46, 49, "linen"),
    ]
    for i, t in enumerate(("home is", "where your", "mom is")):
        o.append(
            words(t, 0.7, "ink", lambda u, v: at(542 + u, 337.87, 48.3 - i * 0.77 + v))
        )
    return hung("west", o)


def cart():
    rng = random.Random(65)
    o = []
    for x in (459.7, 474.3):
        for z in (339, 349.8):
            o += [
                strut(
                    "caster",
                    (x - 0.58, z, 2.05),
                    (x + 0.58, z, 2.05),
                    0.94,
                    0.94,
                    "dark",
                ),
                box("pillar", x, z, 0.57, 0.57, 2.8, 29.6, "metal"),
            ]
    for y in (4, 15, 26.5):
        o.append(plate("tray", oblong(467, 344.5, 16.4, 12, 1.4), y, y + 0.46, "metal"))
        rim = oblong(467, 344.5, 16.4, 12, 1.4)
        o.append(
            skin(
                "lip",
                [
                    [(x, z, t) for x, z in path]
                    for t, path in (
                        (y, rim),
                        (y + 3.5, rim),
                        (y + 3.5, oblong(467, 344.5, 16, 11.6, 1.2)),
                        (y + 0.4, oblong(467, 344.5, 16, 11.6, 1.2)),
                    )
                ],
                "mesh",
                foot=False,
                head=False,
            )
        )
        for i in range(12):
            x, z = 461 + 4 * (i % 4), 341 + 3.5 * (i // 4)
            h = rng.uniform(3.7, 7)
            m = rng.choice(
                ["white", "denim", "blush", "linen", "mustard", "taupe", "lilac"]
            )
            if i % 3:
                o.append(box("packet", x, z, 3.4, 2.9, y + 0.45, y + h, m, 0.52))
            else:
                o += [
                    lathe(
                        "bottle",
                        x,
                        z,
                        [
                            (1.24, y + 0.45),
                            (1.24, y + h - 1),
                            (0.65, y + h - 0.4),
                            (0.65, y + h),
                        ],
                        m,
                    ),
                    box("cap", x, z, 1.25, 1.25, y + h, y + h + 0.55, "paint"),
                ]
    for i in range(2):
        x = 464 + 4 * i
        o.append(
            box("clip-on", x, 351.5, 3.8, 2.1, 26, 29.9, ("fabric", "mulberry")[i])
        )
        o += pens(x, 351.5, 29.8, 8)
    for x in (462, 464):
        o += [
            ring(x, 351.6, 34.9, 0.83, 1.35, 0.19, "lilac"),
            strut("blade", (x, 351.6, 34), (926 - x, 351.6, 29), 0.17, 0.05, "chrome"),
        ]
    o += [
        box("sticker", 470, 350.8, 1.5, 0.12, 16, 17.1, "white"),
        box("thumb", 469.6, 350.8, 0.48, 0.15, 17, 17.8, "white"),
        box("cuff", 468.9, 350.8, 0.5, 0.15, 16, 17.2, "lagoon"),
    ]
    return o


def pens(x, z, y, n):
    o = []
    for i in range(n):
        a = i * 2.4
        p = (x + 1.35 * cos(a), z + 0.96 * sin(a), y + 2.3 + sin(i * 5))
        o.append(
            strut(
                "marker",
                (x + 0.7 * cos(a), z + 0.5 * sin(a), y - 0.3),
                p,
                0.17,
                0.17,
                ["ink", "orchid", "lagoon", "fern", "berry", "yellow"][i % 6],
            )
        )
    return o


def printer():
    """Canon Color imageCLASS MF654Cdw: 17.8 by 18.2 by 16.3, including the feeder."""
    o = [
        box("top", 490.8, 345.4, 22, 15.6, 25.55, 26.2, "birch"),
        box("shelf", 490.8, 345.4, 22, 15.6, 12, 12.6, "mint"),
        box("upright", 501.4, 345.4, 0.72, 15.6, 1, 26, "birch"),
        box("bin", 491, 346, 13, 10, 1, 7, "fabric", 0.66),
    ]
    for i in range(9):
        o.append(
            box(
                "post",
                486 + i * 1.25,
                346,
                1.1,
                7,
                6,
                8 + sin(i),
                ["cream", "blush", "white"][i % 3],
                rot=i * 4,
            )
        )
    for z in (338, 352.8):
        o.append(box("post", 480.1, z, 0.65, 0.65, 1, 26, "mint"))
    for i in range(8):
        o.append(
            box(
                "folder",
                481 + i * 0.65,
                347,
                0.51,
                11,
                12.6,
                24.7,
                "berry" if i else "pea",
            )
        )
    for i in range(4):
        x = 487.6 + 3.34 * i
        o += [
            box(
                "binder",
                x,
                347,
                3.25,
                11.6,
                12.6,
                25.4,
                "linen" if i % 2 == 0 else "lilac",
            ),
            box("label", x, 352.87, 2.44, 0.18, 14.7, 15.7, "silver"),
        ]
        for j in range(3):
            o.append(
                box("stripe", x - 1 + j * 0.84, 353, 0.16, 0.12, 14.8, 15.6, "ink")
            )
        if i % 2:
            for j in range(3):
                o.append(
                    tube(
                        "marbling",
                        [
                            (x - 1.5 + k * 0.25, 352.82, 19 + j * 2 + sin(k * 0.42 + j))
                            for k in range(13)
                        ],
                        0.24,
                        "linen",
                    )
                )
    o += [
        box("cassette", 489, 346.4, 17.8, 18.2, 26.2, 28, "paint"),
        box("body", 489, 346.4, 17.8, 18.2, 28.12, 34.7, "white", 0.5),
        box("manual feed", 489, 355.52, 11, 0.15, 28, 28.45, "dark"),
        box("output", 489, 344, 17.8, 13.4, 34.7, 38, "metal"),
        box("paper", 489, 350, 8.5, 10.9, 34.75, 34.91, "white"),
        box("pillar", 481.6, 352, 3, 6.8, 34.7, 38, "metal"),
        box("scanner", 489, 346.3, 17.8, 18, 38, 40, "white"),
        box("feeder", 485.4, 346, 10.3, 17.2, 40.12, 42.5, "paint", 0.56),
        box("tray", 493.4, 346, 8, 15, 40, 40.7, "paint"),
        box("display", 495.4, 355.5, 6.1, 1.5, 36.7, 41.35, "metal"),
        box("touch", 495.4, 356.31, 5.4, 0.15, 37.76, 40.9, "smoked"),
        words("Canon", 1, "dark", lambda u, v: at(489 + u, 355.59, 31.9 + v)),
        box("badge", 496, 355.59, 2, 0.15, 29.3, 29.94, "silver"),
    ]
    for i in range(3):
        o.append(
            oval(
                493.5 + i * 1.9,
                356.34,
                37.25,
                0.29,
                0.15,
                0.29,
                "mint" if not i else "silver",
            )
        )
    return o


def green_shelves():
    o = [
        box("cat cube", 511, 345, 12, 13, 1, 13, "white", 0.55),
        oval(511, 351.6, 6, 7, 0.3, 7, "mesh"),
        box("box", 511, 345, 10, 11, 13, 20, "sun", 0.5),
        box("handle", 511, 350.6, 3, 0.11, 18, 18.9, "walnut"),
        box("tray", 511, 345, 9.5, 10, 20, 22, "leaf"),
    ]
    for s in (-1, 1):
        o.append(
            strut(
                "ear",
                (511 + 2 * s, 351.59, 8),
                (511 + 3 * s, 351.59, 11),
                1.26,
                0.07,
                "mesh",
            )
        )
    enamel = tinted("shelving", "fern")
    for x in (518.5, 541.5):
        for z in (338, 350.5):
            o.append(box("leg", x, z, 0.63, 0.63, 1, 31, enamel))
    for y in (4.5, 17.8, 30.6):
        o += [
            box("tray", 530, 344.25, 23.5, 13, y - 0.56, y, enamel),
            box("edge", 530, 350.86, 23.5, 0.35, y - 0.62, y + 0.26, enamel),
        ]
        for i in range(31):
            o.append(
                box("mesh", 519 + i * 0.73, 344.2, 0.13, 12.5, y, y + 0.055, "pine")
            )
    o += flowers(521.6, 346, 4.6, 3) + figure(
        539, 347, 4.6, 7, "white", "bear", "white"
    )
    o += [
        box("tin", 530, 346, 10, 8, 4.6, 13, "blush", 0.71),
        box("lid", 530, 346, 10.3, 8.4, 12.7, 13.6, "brass"),
    ]
    for i in range(12):
        o.append(
            oval(
                530 + 3.8 * cos(i * pi / 6),
                350.08,
                8.8 + 2.7 * sin(i * pi / 6),
                1.1,
                0.24,
                1.1,
                "blossom" if i % 2 else "cream",
            )
        )
    for i, color in enumerate(("mulberry", "rose", "sun", "mint")):
        m = tinted("ceramic", color)
        x = 521.8 + i * 4.8
        o += [
            lathe(
                "teacup",
                x,
                347,
                [(1, 17.86), (1.65, 19.7), (1.5, 19.7), (0.9, 18.17)],
                m,
            ),
            ring(x + 1.59, 347, 18.9, 0.61, 0.6, 0.13, m),
        ]
    o += figure(538, 345, 18, 6, "blossom", "cat")
    o += [
        oval(523, 344, 34.5, 8, 6, 8, "plush"),
        oval(525, 344, 40.2, 9, 7.3, 8.7, "plush"),
    ]
    for s in (-1, 1):
        p = (525 + 5 * s, 344, 45 - 1.65 * s)
        o += [
            strut("ear", (525 + 2.4 * s, 344, 42), p, 1.8, 0.95, "plush"),
            strut("tip", p, (525 + 6.9 * s, 344, p[2] - 1), 1, 0.26, "ink"),
            oval(525 + s * 1.81, 347.33, 40.7 - s * 0.56, 1.22, 0.38, 1.83, "dark"),
            oval(525 + s * 2.64, 346.97, 39.5 - s * 0.55, 1.05, 0.43, 1.2, "clay"),
            oval(523 + s * 1.6, 346, 31.1, 1.7, 3, 1, "ink"),
        ]
    o.append(
        tube(
            "smile",
            [
                (522.8 + i * 0.72, 347.43, 39.3 - i * 0.19 - 0.44 * (i % 2))
                for i in range(7)
            ],
            0.13,
            "ink",
        )
    )
    for i in range(9):
        o.append(
            oval(
                523 + 3.8 * cos(i * tau / 9),
                344 + 2.8 * sin(i * tau / 9),
                31.8,
                2.23,
                2,
                1.24,
                "plush",
            )
        )
    for x, z, h, r, t in ((537.8, 341.5, 8.4, 2.5, 1.72), (532, 346, 2.5, 1.1, 5.8)):
        o.append(
            skin(
                "pleats",
                [
                    [
                        (
                            x + (radius + 0.18 * (i % 2)) * cos(i * pi / 36),
                            z + (radius + 0.18 * (i % 2)) * sin(i * pi / 36),
                            y,
                        )
                        for i in range(72)
                    ]
                    for radius, y in (
                        (r, 30.7),
                        (t, 30.7 + h),
                        (t - 0.12, 30.7 + h),
                        (r - 0.12, 30.82),
                    )
                ],
                "shade",
                False,
                head=t > r,
            )
        )
    o += [
        ring(537.8, 341.5, 39, 1.65, 1.87, 0.1, "chrome"),
        lathe("cap", 537.8, 341.5, [(1.85, 39), (1.85, 39.34)], "silver"),
        oval(532, 346, 31.7, 1.2, 1.2, 1.8, "walnut"),
    ]
    o += [cushion("pouffe", 506, 363, 15, 14, 1, 6.5, "pouf", 0.4)]
    for i in range(12):
        a = i * pi / 6
        o.append(
            tube(
                "petal",
                [
                    (
                        506 + 3.1 * cos(a) + 3 * cos(t) * cos(a) - sin(t) * sin(a),
                        363 + 3.1 * sin(a) + 3 * cos(t) * sin(a) + sin(t) * cos(a),
                        6.99 - 0.27 * cos(t),
                    )
                    for t in (j * pi / 9 for j in range(19))
                ],
                0.093,
                "cream",
            )
        )
    return o


def wire_shelf():
    o = []
    for h in (47, 58.4):
        o.append(box("shelf", 489, 465.1, 17.8, 6.6, h - 0.52, h, "oak"))
    path = (
        [(480, 46.5), (480, 58.4)]
        + [
            (484 + 4 * cos(a), 58.4 + 4 * sin(a))
            for a in (pi - i * pi / 20 for i in range(1, 11))
        ]
        + [
            (494 + 4 * cos(a), 58.4 + 4 * sin(a))
            for a in (pi / 2 - i * pi / 20 for i in range(11))
        ]
        + [(498, 46.5)]
    )
    for i in range(9):
        o.append(
            tube("arch", [(x, 461.65 + i * 0.81, y) for x, y in path], 0.072, "berry")
        )
    for x, y in (
        path[1:-1]
        + [(x, 47 + i * 0.9) for x in (480, 498) for i in range(12)]
        + [(485 + i, 62.4) for i in range(9)]
    ):
        o.append(strut("wire", (x, 461.65, y), (x, 468.2, y), 0.056, 0.056, "berry"))
    for x in (478, 500):
        o.append(
            box(
                "pocket",
                x,
                465,
                3.8,
                3.8,
                49 if x > 489 else 56,
                52 if x > 489 else 59,
                "white",
                0.55,
            )
        )
    o += [
        cushion("hat", 477.8, 465, 4.8, 5, 58, 62, "berry", 0.22),
        box("patch", 477.8, 462.1, 2, 0.18, 59, 61, "mustard"),
        box("patch", 477.8, 461.96, 1.42, 0.12, 59.4, 60.6, "lagoon"),
    ]
    for i, m in enumerate(("white", "yellow", "orchid", "walnut")):
        o.append(box("book", 497 - i * 0.98, 465, 0.91, 5, 47, 56 - i * 0.59, m))
    o += [
        box("keepsakes", 490.3, 464.7, 5, 4, 47, 48.9, "fabric"),
        box("calendar", 490.3, 464, 5.2, 1.2, 49, 53.9, "sun"),
        words(
            "You're Going to Be Okay",
            0.43,
            "walnut",
            lambda u, v: at(490.3 - u, 463.3, 52.8 + v),
        ),
        box("bench", 490.3, 463.25, 3, 0.14, 49.63, 49.81, "denim"),
        box("bar", 490.3, 463.25, 2, 0.14, 51.5, 51.63, "denim"),
    ]
    for s in (-1, 1):
        o.append(
            strut(
                "legs",
                (490.3 + s, 463.24, 49.8),
                (490.3 - s * 0.5, 463.24, 51.9),
                0.07,
                0.07,
                "denim",
            )
        )
    for i in range(4):
        o.append(
            box(
                "gilding",
                494.05,
                462.45,
                0.68,
                0.14,
                48 + i * 1.8,
                48.16 + i * 1.8,
                "brass",
            )
        )
    for j in range(3):
        for i in range(9):
            o.append(
                oval(
                    488.27 + 0.49 * i,
                    462.66,
                    47.36 + j * 0.56,
                    0.31,
                    0.16,
                    0.23,
                    "linen" if (i + j) % 2 else "ink",
                )
            )
    for i in range(9):
        o.append(
            strut(
                "binding",
                (488.2 + i * 0.53, 463.25, 53.9),
                (488.2 + i * 0.53, 464.8, 53.9),
                0.09,
                0.09,
                "bronze",
            )
        )
    for x, y, w, h in (
        (482.7, 47, 4.3, 5.5),
        (489, 58.4, 6, 3.94),
        (483.8, 58.4, 3, 3),
        (494, 58.4, 2.7, 2.7),
    ):
        o += [
            box("frame", x, 466.8, w, 0.69, y, y + h, "brass"),
            box("print", x, 466.39, w - 0.62, 0.18, y + 0.31, y + h - 0.31, "pouf"),
            oval(x, 466.17, y + h * 0.61, w * 0.42, 0.27, h * 0.44, "peach"),
            oval(x, 466.2, y + h * 0.31, w * 0.62, 0.22, h * 0.27, "blush"),
        ]
    for i in range(9):
        a = i * tau / 9
        o.append(
            oval(
                494 + 1.51 * cos(a),
                466.13,
                59.9 + 1.51 * sin(a),
                0.8,
                0.36,
                0.83,
                "sun",
            )
        )
    return hung(
        "east",
        o
        + flowers(485.86, 463.3, 47, 1.24)
        + figure(489, 463, 58.4, 2.91, "ink", "cat", "ink", -1),
    )


def bed():
    o = [
        box("mattress", 475, 451, 75, 33, 0.35, 5.5, "linen", 1.4, 5),
        box("ticking", 475, 451, 75.1, 33.1, 0.34, 2.8, "fabric", 1.1, 4),
    ]
    # Quilt the borders and the small diamond repeat into the same rippling surface.
    bm = bmesh.new()
    colors = ["orchid", "blossom", "lagoon", "linen", "denim", "rose", "mulberry"]
    rows = []
    for j in range(49):
        row = []
        for i in range(65):
            x = 454 + 0.9 * i + 0.145 * j + 1.1 * sin(j * 0.36 + i * 0.08)
            z = 429.5 + j * 0.762 + 1.1 * sin(i * 0.35)
            fall = max(0, 434.5 - z, x - 512.5)
            y = max(
                0.69,
                6.68
                + 0.31 * sin(x * 1.12 + z * 0.34)
                + 0.34 * cos(i * 0.3 - j * 0.39)
                + 0.43 * sin(j * 0.29 + i * 0.18)
                - 1.07 * fall,
            )
            row.append(bm.verts.new(at(x, min(z, 468.2), y)))
            if i and j:
                f = bm.faces.new((row[-2], rows[-1][i - 1], rows[-1][i], row[-1]))
                k = min(i - 1, 64 - i, j - 1, 48 - j)
                motif = (abs(i % 8 - 4) + abs(j % 8 - 4)) % 5
                f.material_index = (
                    [0, 0, 1, 2, 2, 2, 1, 0, 3][k] if k < 9 else [6, 5, 3, 4, 3][motif]
                )
        rows.append(row)
    cloth = finish(bm, "kantha", colors[0], True)
    for m in colors[1:]:
        cloth.data.materials.append(kit.material(m))
    o.append(cloth)
    o += spun(
        [cushion("pillow", 492, 447, 19, 15, 7.1, 10.6, "mustard", 1.55, cuts=19)],
        492,
        447,
        16,
    )
    for i in range(6):
        o.append(
            cushion(
                "throw",
                467 + 0.52 * sin(i),
                444 + i * 2.4,
                13 + 2 * cos(i),
                4.5,
                6.1,
                10.1 + 1.23 * sin(i),
                "mulberry",
                0.9,
                cuts=10,
                seed=i,
            )
        )
    for piece in o:
        for slot in piece.material_slots:
            slot.material = kit.material(tinted("bedding", slot.material.name))
    return o


def aeron():
    """Size B with a 17-inch seat and the extra headrest. Both shells bow away from the sitter."""
    o = [
        lathe("lift", 431, 369, [(1.6, 2.4), (1.6, 11), (1, 11), (1, 16)], "metal"),
        box("tilt", 431, 369, 9, 11, 13, 17.9, "dark", 1),
    ]
    for i in range(5):
        a = i * tau / 5
        x, z = 431 + 12.6 * cos(a), 369 + 12.6 * sin(a)
        o.append(strut("spoke", (431, 369, 5.5), (x, z, 3), 1.18, 0.8, "metal"))
        for s in (-1, 1):
            o.append(
                strut(
                    "wheel",
                    (x + 0.12 * s, z, 1.69),
                    (x + 0.86 * s, z, 1.69),
                    1.34,
                    1.34,
                    "dark",
                    16,
                )
            )
    for s in (-1, 1):
        o += [
            tube(
                "yoke",
                [
                    (431, 368, 14),
                    (431 + s * 8, 363, 16),
                    (431 + s * 10, 360, 24),
                    (431 + s * 11, 364, 27),
                ],
                0.89,
                "metal",
            ),
            box(
                "armpad", 431 + s * 11, 368, 3.5, 10.6, 26.3, 28.25, "leather", 0.93, 5
            ),
        ]
    for outline, back, point in (
        (
            oblong(0, 0, 19, 17, 4),
            (0, 0, -0.26),
            lambda u, v: (431 + u, 369 - v, 18.9 + 0.017 * u * u - 0.018 * v * v),
        ),
        (
            oblong(0, 0, 19, 19.5, 5.8),
            (0, -0.26, 0),
            lambda u, v: (
                431 + u * (1 + 0.018 * v),
                359 + 0.024 * u * u - 0.26 * v + 1.65 * cos(0.22 * v + 1),
                30 + v,
            ),
        ),
        (
            oblong(0, 0, 11, 5.6, 2.6),
            (0, -0.36, 0),
            lambda u, v: (431 + u, 356 + 0.05 * u * u + 0.075 * v * v, 45 + v),
        ),
    ):
        edge = [point(*p) for p in outline]
        o.append(tube("rim", edge + [edge[0]], 0.68, "dark"))
        face = [
            [point(u * k / 10, v * k / 10) for u, v in outline] for k in range(1, 11)
        ]
        reverse = [
            [tuple(a + b for a, b in zip(p, back)) for p in row]
            for row in reversed(face)
        ]
        o.append(skin("pellicle", face + reverse, tinted("pellicle", "mesh")))
    o += [
        tube(
            "spine",
            [(431, 368, 15), (431, 356, 20), (431, 355, 31), (431, 355, 45)],
            0.76,
            "metal",
        ),
        oval(431, 357, 26, 7, 3, 9, "ink"),
    ]
    for i in range(17):
        v = i - 8
        o.append(
            tube(
                "rib",
                [
                    (
                        431 + u * (1 + 0.018 * v),
                        359.08 + 0.024 * u * u - 0.26 * v + 1.65 * cos(0.22 * v + 1),
                        30 + v,
                    )
                    for u in range(-8, 9)
                ],
                0.055,
                "ink",
            )
        )
    return spun(o, 431, 369, -29)


def desk():
    o = [
        plate("desk", oblong(432, 406.5, 60, 24, 1.4), 26.7, 28, "maple", 0.22),
        box("rail", 432, 407, 53, 4, 24, 26.7, "metal"),
        box("pad", 428.7, 401, 35, 12, 28, 28.15, "ink"),
    ]
    for x in (406, 458):
        o += [
            box("foot", x, 406.5, 3.4, 23, 0.32, 1.8, "paint", 0.52),
            box("leg", x, 406.5, 3.35, 3.5, 1.8, 18, "white"),
            box("leg", x, 406.5, 2.9, 3.1, 18, 26.7, "paint"),
        ]
    o += [
        box("rest", 429, 407, 16, 11, 0.4, 5, "ink", 1.9),
        box("bin", 450, 410, 8.5, 10, 0.4, 13, "white", 1),
        box("rim", 450, 410, 8.6, 10.1, 12.4, 13.2, "silver"),
        box("slot", 450, 410, 7, 7, 13.2, 13.3, "smoke"),
    ]
    o += [
        plate("base", oblong(429, 412, 13, 10, 0.6), 28, 28.65, "metal"),
        box("post", 429, 415, 3.4, 3, 28.6, 44, "mesh", 0.61),
        box("Dell", 429, 411.6, 25, 1.5, 33, 48, "dark", 0.58),
        box("panel", 429, 410.8, 24.55, 0.22, 33.84, 47.8, "screen"),
        box("hub", 429, 413, 12, 2.3, 35, 46, "metal", 0.86),
        ring(429, 416.57, 42.6, 1.28, 1.28, 0.083, "silver"),
        words("DELL", 0.86, "silver", lambda u, v: at(429 + u, 416.63, 42.6 + v)),
    ]
    for x, m, k in (
        (417.6, "coral", "bear"),
        (429, "sun", "cat"),
        (440.4, "denim", "rabbit"),
    ):
        o += figure(x, 411.52, 47.96, 1.67, m, k, "linen", -1)
    o += [
        box("keyboard", 429, 401.8, 13, 5.4, 28.15, 28.7, "silver"),
        box("wrist", 429, 397.4, 13, 3.2, 28.15, 28.82, "teak"),
        oval(419, 402, 29.35, 3.2, 4.65, 2.41, "white"),
        box("wheel", 419, 403, 0.33, 0.88, 30.4, 30.68, "metal"),
    ]
    for j in range(6):
        for i in range(15):
            if j == 0 and 4 <= i < 10:
                continue
            o.append(
                box(
                    "key",
                    423.28 + i * 0.81 + (2.43 if j == 0 and i == 3 else 0),
                    399.8 + j * 0.8,
                    5.6 if j == 0 and i == 3 else 0.74,
                    0.69,
                    28.7,
                    29.12,
                    "lagoon" if (i, j) in [(0, 5), (14, 2)] else "white",
                )
            )
    o += [
        lathe(
            "pencil cup",
            411,
            410,
            [(1.47, 28), (1.54, 31.6), (1.34, 31.6), (1.25, 28.4)],
            tinted("ceramic", "white"),
        ),
        *pens(411, 410, 31.5, 12),
        box("notebook", 441, 401, 6, 9, 28.2, 28.8, "orchid"),
        box("paper", 441, 401, 5.6, 8.4, 28.8, 28.97, "linen"),
        box("tablet", 455, 400, 10, 7, 28, 28.44, "dark"),
        box("glass", 455, 400, 9.45, 6.45, 28.44, 28.51, "smoked"),
        box("strip", 451, 416, 10.8, 2.2, 28, 29.4, "metal"),
        oval(459.1, 416, 29.68, 3.9, 3.9, 3.35, "white"),
        lathe("touch", 459.1, 416, [(1.23, 30.9), (1.19, 31.12)], "silver"),
        lathe(
            "copper",
            459,
            409,
            [(1.86, 28), (2.12, 29.2), (1.9, 29.2), (1.66, 28.33)],
            "teak",
        ),
    ]
    for i, m in enumerate(("ink", "sun", "dark", "white", "walnut")):
        x = 447 + i * 2
        o += [
            box("adapter", x, 416, 1.75, 1.9, 29.4, 31.5 + sin(i), m),
            box("port", x, 417, 0.8, 0.14, 29.9, 30.21, "metal"),
        ]
    for x in (415, 419):
        o.append(lathe("grommet", x, 413, [(1.16, 28), (1.16, 28.23)], "dark"))
    return o


def furnish(main):
    o = shell() + lantern() + cat_house() + desk() + aeron() + bed() + wire_shelf()
    o += cart() + printer() + green_shelves() + macrame() + collectibles()
    o.append(plate("shag", oblong(507, 373.85, 109, 73, 1.4), 0.32, 1.11, "fur", 0.28))
    return o, [], [], {}
