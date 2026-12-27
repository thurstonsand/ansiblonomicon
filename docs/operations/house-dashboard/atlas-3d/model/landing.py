"""The landing: its floor, its walls, the arch over the living room, the little hall to the bath, and what stands there. The stairs, the low walls round them and all that hangs in the open well are the foyer's."""

import foyer as W
import furniture as F
import lights as L
from kit import *

TALL = 96.5
SOUTH, NORTH = 676.5, 746.5
HALL = (553.8, 610.4, 437.2, 515.8)  # the little hall's faces
CORNER = (
    553.8,
    465,
    581,
    437.2,
)  # the wall set across its corner, with Yanie's door in it
ROOM = [
    [SOUTH, 378.8, NORTH - SOUTH, 147.4],
    [614.6, 436.8, SOUTH - 614.6, 47.7],
    [HALL[0], HALL[2], HALL[1] - HALL[0], HALL[3] - HALL[2]],
]
CLOSET = [672.6, 384.4, 3.9, 19.6]
MOUTH = [610.4, 440.8, 4.2, 31.4]
GUEST = [NORTH, 447, 2.6, 30]
OFFICE = [551.8, 480, 2, 30.8]
BATH = [558.8, 515.8, 22.2, 2]
OPENINGS = [(r, 0, 80) for r in (CLOSET, MOUTH, GUEST, OFFICE, BATH)]
FLOORS = [
    [SOUTH, 374.8, NORTH - SOUTH, 107.6],
    [676.2, 482.4, NORTH - 676.2, 42.2],
    [614.6, 436.8, SOUTH - 614.6, 43.4],
    [HALL[0], HALL[2], HALL[1] - HALL[0], HALL[3] - HALL[2]],
    CLOSET,
    MOUTH,
    GUEST,
    OFFICE,
    BATH,
]
EDGES = [617.2, 744.6, 380.2, 514.6]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
FAR_TRIANGLES = 4500
WHITE = W.WHITE
AMBER = (1, 0.68, 0.27)
BARE, GLASS = (
    0.03,
    1.7,
)  # shares of the sconce's light that leave through its open top and through its bell

PALETTE.update(
    {
        "umber": ((0.022, 0.015, 0.012), 0.55),
        "wool": ((0.075, 0.078, 0.085), 1),
        "plastic": ((0.70, 0.69, 0.65), 0.5),
        "khaki": ((0.245, 0.235, 0.165), 1),
        "steel": ((0.27, 0.27, 0.265), 0.25),
        "marker": ((0.30, 0.21, 0.08), 0.8),
        "red": ((0.62, 0.05, 0.025), 0.8),
        "cat pink": ((0.36, 0.17, 0.20), 1),
        "cat blue": ((0.075, 0.18, 0.27), 1),
        "cat grey": ((0.165, 0.155, 0.17), 1),
        "cat gold": ((0.31, 0.205, 0.055), 1),
        "mat": ((0.035, 0.034, 0.042), 1),
        "mint": ((0.13, 0.47, 0.37), 0.8),
        "foliage": ((0.13, 0.33, 0.12), 0.8),
        "moss": ((0.045, 0.16, 0.10), 0.8),
        "mist": ((0.42, 0.55, 0.62), 0.8),
        "gown": ((0.44, 0.70, 0.70), 0.8),
        "fold": ((0.27, 0.54, 0.55), 0.8),
        "skin": ((0.55, 0.76, 0.76), 0.8),
        "hair": ((0.13, 0.42, 0.36), 0.8),
        "bodice": ((0.50, 0.55, 0.36), 0.8),
        "bloom": ((0.60, 0.10, 0.11), 0.8),
        "coral bloom": ((0.66, 0.24, 0.12), 0.8),
        "paper": ((0.76, 0.72, 0.64), 0.9),
        "pumpkin": ((0.53, 0.25, 0.04), 0.9),
        "tabby": ((0.075, 0.05, 0.037), 0.9),
    }
)
W.PALETTE.update({"umber": PALETTE["umber"]})


def oval(u, v, a, b, n=14):
    return [
        (u + a * math.cos(math.tau * i / n), v + b * math.sin(math.tau * i / n))
        for i in range(n)
    ]


def strokes(place, lines, normal, wide, mat):
    """Pen lines on a flat face: each a path of (u, v) points."""
    o = []
    for line in lines:
        for (a, p), (b, q) in zip(line, line[1:]):
            l = math.hypot(b - a, q - p) or 1
            nu, nv = -(q - p) / l * wide / 2, (b - a) / l * wide / 2
            eu, ev = (b - a) / l * wide / 3, (q - p) / l * wide / 3
            o.append(
                W.sheet(
                    "stroke",
                    place,
                    [
                        [
                            (a - eu + nu, p - ev + nv),
                            (b + eu + nu, q + ev + nv),
                            (b + eu - nu, q + ev - nv),
                            (a - eu - nu, p - ev - nv),
                        ]
                    ],
                    normal,
                    mat,
                )
            )
    return o


# ---- the walls the plan does not know
def arch_wall():
    """The wall over the living room: an arch as wide as the landing, a slot by the floor under it, and an oak sill over a dark line."""
    m, half = 711.5, 34.9
    spring, rise, sill = 49.5, 30.5, 35
    arch = [
        (m - half, sill),
        (m + half, sill),
        *(
            (
                m + half * math.cos(math.pi * i / 28),
                spring + rise * math.sin(math.pi * i / 28),
            )
            for i in range(29)
        ),
    ]
    slot = [(693, 8), (730, 8), (730, 22), (693, 22)]
    o = W.slab(
        "arch",
        "z",
        374.8,
        378.8,
        [[(SOUTH - 0.4, 0), (NORTH + 0.4, 0), (NORTH + 0.4, TALL - 0.3), (SOUTH - 0.4, TALL - 0.3)], arch, slot],
        "paintwork",
    )  # fmt: skip
    return o + [
        box("line", m, 376.8, 69.9, 4.8, sill, sill + 0.8, "iron"),
        box("sill", m, 376.8, 69.9, 6, sill + 0.8, sill + 2.4, "cap", 0.5, 2),
    ]


def ceilings():
    flat = lambda x0, x1, z0, z1: quad(
        "flat",
        [(x0, z0, TALL), (x1, z0, TALL), (x1, z1, TALL), (x0, z1, TALL)],
        (0, 0, -1),
        "vault",
    )
    return [
        flat(SOUTH, NORTH, 375.4, W.RAIL[0]),
        flat(614.6, SOUTH, 436.8, 484.5),
        flat(HALL[0], HALL[1], HALL[2], HALL[3]),
    ]


def corner_door():
    """Yanie's office door, in the wall set across the corner of the little hall."""
    x0, z0, x1, z1 = CORNER
    l = math.hypot(x1 - x0, z1 - z0)
    a, b = 5.2, 33.8
    face = lambda u0, u1, y0, y1: quad(
        "wall",
        [(x0 + u0, z0, y0), (x0 + u1, z0, y0), (x0 + u1, z0, y1), (x0 + u0, z0, y1)],
        (0, 1, 0),
        "wall",
    )
    o = [face(0, a, 0, TALL), face(b, l, 0, TALL), face(a, b, 80, TALL)]
    for p, q in ((0, a - 3.6), (b + 3.6, l)):
        o += W.molding(W.SKIRTING, (x0 + p, z0), (x0 + q, z0), (0, 1))
    o += W.casing("x", x0 + a, x0 + b, z0, 1, 80)
    o += F.six_panel(x0 + b - 0.2, z0 - 0.6, b - a - 0.4, 79.6, 180)
    return spun(o, x0, z0, math.degrees(math.atan2(z1 - z0, x1 - x0)))


def trim():
    o = []
    for (_, z, _, d), face, sign in (
        (CLOSET, SOUTH, 1),
        (GUEST, NORTH, -1),
        (MOUTH, 614.6, 1),
        (MOUTH, 610.4, -1),
        (OFFICE, HALL[0], 1),
    ):
        o += W.casing("z", z, z + d, face, sign, 80)
    o += W.casing("x", BATH[0], BATH[0] + BATH[2], HALL[3], -1, 80)
    for x, z, w, d in (CLOSET, MOUTH, GUEST, OFFICE, BATH):
        o.append(
            quad(
                "head",
                [(x, z, 80), (x + w, z, 80), (x + w, z + d, 80), (x, z + d, 80)],
                (0, 0, -1),
                "trim",
            )
        )
    return o


def closet_door():
    """The litter closet's door stands open just far enough for the cat. A strap latch with two paws holds it there."""
    x, z, wide, ajar = SOUTH - 0.6, 384.7, 19, 14
    o = F.six_panel(x, z, wide, 79.6, 90 - ajar)
    t = math.radians(ajar)
    # along the leaf and out from it
    P = lambda u, out, y: (
        x + u * math.sin(t) + out * math.cos(t),
        z + u * math.cos(t) - out * math.sin(t),
        y,
    )
    y = 36
    o += [
        strut("knob", P(wide - 2.6, 1.9, y), P(wide - 2.6, 3.6, y), 1.15, 1.15, "iron", 16),
        strut("clamp", P(wide - 2.6, 0.75, y - 1.7), P(wide - 2.6, 1.9, y - 1.7), 0.9, 0.9, "iron", 10),
        strut("clamp", P(wide - 2.6, 0.75, y + 1.7), P(wide - 2.6, 1.9, y + 1.7), 0.9, 0.9, "iron", 10),
    ]  # fmt: skip
    latch = (SOUTH + 0.4, 404.4, y)
    for s in (-1, 1):
        path = [
            P(wide - 2.4, 1.4, y + 1.7 * s),
            P(wide - 0.4, 1.7, y + 1.5 * s),
            P(wide + 1.2, 1.2, y + 0.9 * s),
            latch,
        ]
        o += tube("strap", path, 0.32, "iron", 6)
    o.append(box("strike", SOUTH + 0.9, 405.2, 0.8, 1.6, y - 1.4, y + 1.4, "iron"))
    return o


# ---- what stands and hangs here
CUBE = (
    730.8,
    746.1,
    395.7,
    426.2,
)  # the dark shelf: back to the wall, front to the room


def cube_shelf():
    """A black-brown IKEA Kallax, two by two on legs: a grey felt bin, the food keg, the cat canister and the cat's cubby."""
    x0, x1, z0, z1 = CUBE
    foot, high = 4.4, 34.6
    m, x = (z0 + z1) / 2, (x0 + x1) / 2
    y = (foot + high) / 2
    o = [
        box("board", x, m, x1 - x0, z1 - z0, foot, foot + 1.6, "umber"),
        box("board", x, m, x1 - x0, z1 - z0, high - 1.6, high, "umber"),
        box("board", x, z0 + 0.8, x1 - x0, 1.6, foot + 1.6, high - 1.6, "umber"),
        box("board", x, z1 - 0.8, x1 - x0, 1.6, foot + 1.6, high - 1.6, "umber"),
        box("board", x, m, x1 - x0, 0.7, foot + 1.6, high - 1.6, "umber"),
        box("board", x, m, x1 - x0, z1 - z0 - 3.2, y - 0.35, y + 0.35, "umber"),
        box("back", x1 - 0.3, m, 0.4, z1 - z0 - 3, foot + 1.5, high - 1.5, "umber"),
    ]
    o += [
        box("leg", a, b, 1.6, 1.6, 0.3, foot, "umber")
        for a in (x0 + 0.9, x1 - 0.9)
        for b in (z0 + 0.9, z1 - 0.9)
    ]
    west, east = (z0 + 1.6 + m - 0.35) / 2, (z1 - 1.6 + m + 0.35) / 2
    low, up = foot + 1.6, y + 0.35
    # the felt bin, its handle a dark slot
    face = lambda out: lambda u, v: (x0 + out, u, v)
    o += [
        box("bin", x0 + 7.4, west, 13.4, 12.8, up, up + 12.8, "wool", 0.5, 2),
        W.sheet(
            "handle", face(0.66), [oval(west, up + 10.6, 1.9, 0.55)], (-1, 0, 0), "ink"
        ),
    ]
    # a white food keg with a cut-off front corner and a round twist lid
    k = (x0 + 7.6, east)
    keg = [(-6, -3), (-3.6, -5.6), (6, -5.6), (6, 5.6), (-3.6, 5.6), (-6, 3)]
    ring = lambda s, h: [(k[0] + a * s, k[1] + b * s, h) for a, b in keg]
    o += [
        W.loft("keg", [ring(0.93, up), ring(1, up + 0.8), ring(1, up + 7.6), ring(0.72, up + 9.6)], "plastic", smooth=False),
        lathe("lid", *k, [(3.9, up + 9.4), (4.3, up + 9.6), (4.3, up + 10.6), (3.9, up + 11), (3.4, up + 10.6), (0.05, up + 10.6)], "wool", 28),
        box("grip", *k, 1, 6.6, up + 10.5, up + 11.3, "wool"),
    ]  # fmt: skip
    # the canister is a sitting tuxedo cat
    c = (x0 + 5, west + 0.6)
    o += [
        lathe("cat", *c, [(1.9, low), (2.5, low + 0.6), (2.5, low + 5.4), (2.3, low + 6)], "white", 20),
        lathe("cat", *c, [(2.36, low + 6), (2.4, low + 7.4), (1.7, low + 8.8), (0.05, low + 9.2)], "ink", 20),
        W.loft("tail", [[(c[0] + 2.56 * math.cos(a) * s, c[1] + 2.56 * math.sin(a) * s, low + h) for a in (4.0, 4.9, 5.8, 6.4)] for h, s in ((0.3, 1), (3.6, 1.01))], "ink", foot=False, head=False),
    ]  # fmt: skip
    o += [
        strut("ear", (c[0], c[1] + s * 1.35, low + 8.2), (c[0], c[1] + s * 1.7, low + 10.2), 0.75, 0.05, "ink", 6)
        for s in (-1, 1)
    ]  # fmt: skip
    # the cubby: a khaki box with a round way in
    z = (east - 6.5, east + 6.5)
    o += W.slab("cubby", "x", x0 + 0.5, x0 + 0.9, [[(z[0], low), (z[1], low), (z[1], low + 12.9), (z[0], low + 12.9)], oval(east, low + 6.4, 4.7, 4.7, 28)], "khaki")  # fmt: skip
    o += [
        box("cubby", x0 + 13.4, east, 0.4, 13, low, low + 12.9, "khaki"),
        *(box("cubby", x0 + 7.1, z[k] - s * 0.2, 12.4, 0.4, low, low + 12.9, "khaki") for k, s in ((0, -1), (1, 1))),
        box("cushion", x0 + 7.1, east, 12.4, 12.5, low, low + 1, "khaki"),
    ]  # fmt: skip
    return o + on_the_shelf(high, x0, z0, z1)


def on_the_shelf(y, x0, z0, z1):
    """Whisker's Feeder-Robot, 15 inches tall, 13 wide and 12.5 deep, behind the white panel that keeps the dog out of it."""
    fz = z0 + 7.2
    body = lambda s, h, dx=0: [
        (x0 + 8.6 + dx + a, fz + b, h)
        for a, b in oblong(0, 0, 12.2 * s, 12.9 * s, 2.4 * s, 4)
    ]
    o = [
        W.loft("feeder", [body(0.97, y), body(1, y + 0.6), body(1, y + 7.4), body(0.99, y + 7.8)], "smoke"),
        W.loft("hopper", [body(0.96, y + 7.8), body(0.985, y + 13.6)], "smoked"),
        W.loft("lid", [body(1.01, y + 13.6), body(1.01, y + 14.6), body(0.96, y + 15)], "smoke"),
    ]  # fmt: skip
    # its round control panel
    dial = lambda out: lambda u, v: (x0 + out, u, v)
    o += [
        W.sheet(
            "dial",
            dial(2.4),
            [oval(fz + 3.7, y + 11, 1.75, 2.1, 24)],
            (-1, 0, 0),
            "chrome",
        ),
        W.sheet(
            "dial",
            dial(2.34),
            [oval(fz + 3.7, y + 11, 1.5, 1.85, 24)],
            (-1, 0, 0),
            "dark",
        ),
    ]
    o += [
        W.sheet("button", dial(2.28), [oval(fz + 3.7 + a, y + 11 + b, 0.3, 0.3, 10)], (-1, 0, 0), "white")
        for a, b in ((0, 1.1), (-0.6, 0), (0.6, 0), (0, -1.1))
    ]  # fmt: skip
    # the panel: ribbed white plastic, lettered in brown marker
    p, q, face = z0 - 0.4, z0 + 15.4, x0 + 1.2
    o.append(box("panel", face + 0.3, (p + q) / 2, 0.6, q - p, y, y + 12.4, "white"))
    P = lambda out: lambda u, v: (face - out, p + u, y + v)
    o += [
        box("rib", face - 0.1, p + 1.9 + k * 2.05, 0.3, 1.1, y + 1.4, y + 11, "white")
        for k in range(7)
    ]
    words = (
        # Mochi's
        [(1.8, 6.6), (2.3, 9), (3, 7.4), (3.8, 9), (4.2, 6.6)],
        oval(5, 7.2, 0.5, 0.6, 8) + [(5.5, 7.2)],
        [(6.8, 7.7), (6.2, 7.6), (6.1, 6.9), (6.8, 6.7)],
        [(7.3, 6.6), (7.5, 9), (7.5, 7.3), (8, 7.8), (8.3, 6.6)],
        [(8.8, 7.7), (8.9, 6.6)],
        [(8.9, 8.4), (8.95, 8.6)],
        [(9.5, 9), (9.4, 8.4)],
        [(10.4, 7.8), (9.9, 7.5), (10.4, 7), (9.8, 6.6)],
        # food only
        [(2.6, 5.6), (2.2, 5.4), (2.2, 2.9)],
        [(1.8, 4.4), (2.7, 4.4)],
        oval(3.3, 3.8, 0.45, 0.55, 8) + [(3.75, 3.8)],
        oval(4.5, 3.8, 0.45, 0.55, 8) + [(4.95, 3.8)],
        oval(5.7, 3.8, 0.45, 0.55, 8) + [(6.15, 3.8)],
        [(6.2, 5.8), (6.2, 3.2)],
        oval(8, 3.7, 0.5, 0.55, 8) + [(8.5, 3.7)],
        [(9, 3.1), (9, 4.2), (9.5, 4.3), (9.8, 3.1)],
        [(10.3, 5.6), (10.3, 3.1)],
        [(10.8, 4.3), (11.2, 3.2), (11.7, 4.3), (11, 1.9)],
    )
    o += strokes(P(0.32), words, (-1, 0, 0), 0.26, "marker")
    o += strokes(
        P(0.32),
        [oval(13.3, 9.4, 1.3, 1.3, 16) + [(14.6, 9.4)], [(12.4, 10.3), (14.2, 8.5)]],
        (-1, 0, 0),
        0.36,
        "red",
    )
    o += strokes(
        P(0.32),
        [[(12.2, h), (14.5, h)] for h in (7.3, 6.6, 5.9)],
        (-1, 0, 0),
        0.16,
        "red",
    )
    # the mat and her two steel bowls
    o.append(box("mat", x0 + 8, z0 + 23.4, 13.6, 13.6, y, y + 0.25, "paper"))
    for a, b in ((7, 17.8), (8.6, 24.8)):
        o.append(
            lathe("bowl", x0 + a, z0 + b, [(1.9, y + 0.25), (2.7, y + 1.7), (2.9, y + 1.75), (2.5, y + 1.6), (1.7, y + 0.5), (0.05, y + 0.45)], "steel", 24)
        )  # fmt: skip
    return o


def cat_runner():
    """A rubber-backed mat of cats standing shoulder to shoulder, their ears toward the shelf."""
    x0, _x1, z0, _z1 = 706.6, 730.4, 396, 431
    P = lambda h: lambda u, v: (x0 + v, z0 + u, h)
    up = (0, 0, 1)
    o = [
        plate(
            "mat",
            [(x0 + v, z0 + u) for u, v in oblong(17.5, 11.9, 35, 23.8, 1.2, 3)],
            0.3,
            0.62,
            "mat",
        )
    ]
    cats = (("cat pink", -0.2, 7.4, 16.4), ("cat blue", 7.4, 15.4, 21), ("cat grey", 15.4, 22.6, 16.4), ("cat gold", 21.6, 29.6, 17.2), ("cat grey", 29.6, 34.6, 8.6))  # fmt: skip
    for i, (m, a, b, h) in enumerate(cats):
        a = max(a, 0.4)
        w, c = b - a, (a + b) / 2
        body = [(a, 0.4), (b, 0.4), (b, h + 1.8), (b - w * 0.24, h + 0.4), *((c + w * 0.27 * math.cos(t), h + 0.4 + 0.6 * math.sin(t)) for t in (0.6, 1.57, 2.5)), (a + w * 0.24, h + 0.4), (a, h + 1.8)]  # fmt: skip
        o.append(W.sheet("cat", P(0.66 + 0.02 * i), [body], up, m))
        y, k = h - 2.2, 0.78 + 0.02 * i
        o += [
            W.sheet("eye", P(k), [oval(c + s * w * 0.21, y, 0.3, 0.36, 8)], up, "ink")
            for s in (-1, 1)
        ]
        o.append(
            W.sheet(
                "nose",
                P(k),
                [[(c - 0.45, y - 0.9), (c, y - 1.6), (c + 0.45, y - 0.9)]],
                up,
                "ink",
            )
        )
        o += strokes(P(k), [[(c + s * w * (0.2), y - 1.2 - j * 0.6), (c + s * w * 0.38, y - 1 - j * 0.8)] for s in (-1, 1) for j in range(2)], up, 0.2, "ink")  # fmt: skip
    return o


def painting():
    """A girl in a pale gown with a bowl on each hand, waist deep in roses under hanging vines. Loosely his canvas."""
    z0, y0, w, h = 489.8, 54.8, 18.4, 23
    face = NORTH - 1.3
    P = lambda out: lambda u, v: (face - out, z0 + u * w, y0 + v * h)
    n = (-1, 0, 0)
    s = lambda pts, m, k=1: W.sheet("paint", P(0.02 + 0.03 * k), [pts], n, m)
    o = [box("canvas", NORTH - 0.7, z0 + w / 2, 1.2, w, y0, y0 + h, "mint")]
    rng = __import__("random").Random(4)
    o += [
        s([(0.05, 0.62), (0.95, 0.62), (0.95, 0.93), (0.05, 0.93)], "mist"),
        s(
            [(0.04, 0.12), (0.34, 0.12), (0.4, 0.5), (0.2, 0.64), (0.04, 0.6)],
            "foliage",
            2,
        ),
        s(
            [(0.64, 0.12), (0.96, 0.12), (0.96, 0.62), (0.76, 0.62), (0.6, 0.48)],
            "foliage",
            2,
        ),
    ]
    for u, long, wide, m in ((0.07, 0.2, 0.05, "foliage"), (0.17, 0.3, 0.06, "moss"), (0.31, 0.22, 0.045, "moss"), (0.67, 0.2, 0.045, "moss"), (0.78, 0.3, 0.07, "hair"), (0.88, 0.26, 0.05, "foliage"), (0.95, 0.18, 0.04, "moss")):  # fmt: skip
        o.append(
            s(
                [
                    (u - wide, 0.98),
                    (u + wide, 0.98),
                    (u + wide * 0.7, 0.98 - long * 0.6),
                    (u, 0.98 - long),
                    (u - wide * 0.7, 0.98 - long * 0.6),
                ],
                m,
                3,
            )
        )
    o += [
        s([(0.31, 0.09), (0.64, 0.09), (0.56, 0.52), (0.42, 0.52)], "gown", 4),
        *(
            s(
                [
                    (0.355 + k * 0.06, 0.1),
                    (0.375 + k * 0.06, 0.1),
                    (0.462 + k * 0.022, 0.5),
                    (0.455 + k * 0.022, 0.5),
                ],
                "fold",
                5,
            )
            for k in range(5)
        ),
        s(
            [
                (0.42, 0.52),
                (0.56, 0.52),
                (0.6, 0.68),
                (0.54, 0.7),
                (0.44, 0.7),
                (0.38, 0.68),
            ],
            "bodice",
            5,
        ),
        s(
            [
                (0.38, 0.67),
                (0.42, 0.6),
                (0.36, 0.54),
                (0.24, 0.62),
                (0.26, 0.64),
                (0.35, 0.58),
            ],
            "skin",
            6,
        ),
        s(
            [
                (0.6, 0.67),
                (0.56, 0.6),
                (0.62, 0.54),
                (0.74, 0.62),
                (0.72, 0.64),
                (0.63, 0.58),
            ],
            "skin",
            6,
        ),
        s([(0.13, 0.67), (0.34, 0.67), (0.3, 0.62), (0.18, 0.62)], "gown", 7),
        s([(0.64, 0.66), (0.86, 0.66), (0.8, 0.61), (0.69, 0.61)], "gown", 7),
        s(
            [
                (0.41, 0.72),
                (0.57, 0.72),
                (0.585, 0.82),
                (0.55, 0.88),
                (0.49, 0.9),
                (0.43, 0.88),
                (0.395, 0.82),
            ],
            "hair",
            7,
        ),
        s([(a, b) for a, b in oval(0.49, 0.785, 0.052, 0.058, 12)], "skin", 8),
        s([(0.465, 0.7), (0.515, 0.7), (0.515, 0.74), (0.465, 0.74)], "skin", 8),
    ]
    for _ in range(30):
        left = rng.random() < 0.5
        u = rng.uniform(0.05, 0.34) if left else rng.uniform(0.63, 0.95)
        v = rng.uniform(0.08, 0.6)
        r = rng.uniform(0.018, 0.03)
        o.append(
            s(
                oval(u, v, r, r * 0.85, 7),
                rng.choice(("bloom", "bloom", "coral bloom", "blush", "moss")),
                9,
            )
        )
    return o


def cat_picture():
    """The drawing of a cat in a pumpkin hood, matted in a deep black frame."""
    z, y, face = 421.5, 58, SOUTH
    # it faces the shelf across the landing, so its left is toward the arch
    P = lambda out: lambda u, v: (face + out, z - u, y + v)
    s = lambda pts, m, out: W.sheet("drawing", P(out), [pts], (1, 0, 0), m)
    ring = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]
    o = W.slab(
        "frame",
        "x",
        face + 0.1,
        face + 1.4,
        [
            [(z + u, y + v) for u, v in ring(3.7, 5.2)],
            [(z + u, y + v) for u, v in ring(3, 4.5)],
        ],
        "iron",
    )
    return o + [
        s(ring(3.1, 4.6), "white", 0.4),
        s(ring(2.3, 3.7), "paper", 0.45),
        s([(-1.5, -1.2), (1.5, -1.2), (1.7, -3.4), (-1.5, -3.4)], "white", 0.5),
        s([(1.1, -0.9), (1.7, -1.3), (1.7, -2.6), (1.2, -2)], "tabby", 0.55),
        s([(-1.6, 1.3), (-1.3, 2.6), (-0.5, 2)], "tabby", 0.52),
        s([(1.6, 1.3), (1.4, 2.6), (0.5, 2)], "blush", 0.52),
        s(oval(0, 0.6, 1.9, 1.75, 20), "pumpkin", 0.58),
        s(oval(0, 0.3, 1.45, 1.35, 18), "white", 0.62),
        s(
            [(-1.4, 0.4), (-0.35, 1.5), (-0.25, 0.4), (-0.6, -0.2), (-1.3, -0.1)],
            "tabby",
            0.66,
        ),
        s(
            [(1.4, 0.4), (0.35, 1.5), (0.25, 0.4), (0.6, -0.2), (1.3, -0.1)],
            "tabby",
            0.66,
        ),
        *(s(oval(k * 0.7, 0.45, 0.32, 0.32, 10), "ink", 0.7) for k in (-1, 1)),
        s([(-0.25, -0.25), (0.25, -0.25), (0, -0.55)], "blush", 0.7),
        s(
            [
                (-0.8, 2.1),
                (0.8, 2.1),
                (1, 2.5),
                (0.3, 2.5),
                (0.5, 3),
                (-0.5, 3),
                (-0.3, 2.5),
                (-1, 2.5),
            ],
            "leaf",
            0.7,
        ),
    ]


def sconce(f):
    """A bronze wall light with a square amber glass bell, open at the top."""
    e, x, z, wall, y = f["entity"], f["x"], f["y"], HALL[3], f["high"] - 2
    # a tall plate, bowed at its top and foot
    bow = [i / 6 - 1 for i in range(13)]
    plate = lambda cut, d: [
        *((x + u * (2.3 - cut), wall - d, y - 4.8 + cut - 0.9 * (1 - u * u)) for u in bow),
        *((x - u * (2.3 - cut), wall - d, y + 1.6 - cut + 0.9 * (1 - u * u)) for u in bow),
    ]  # fmt: skip
    bronze = [
        W.loft("plate", [plate(0, 0.1), plate(0, 0.6), plate(0.4, 0.9)], "bronze"),
        *tube("arm", [(x, wall - d, h) for d, h in curve([(0.8, y - 3.2), (3, y - 4), (4.9, y - 3), (4.9, y - 1.8)], 4)], 0.42, "bronze", 7),
        lathe("cup", x, z, [(0.4, y - 2.4), (1.2, y - 2), (1.5, y - 1.3), (1.75, y - 1.2), (1.75, y - 0.7), (0.4, y - 0.65)], "bronze", 18),
    ]  # fmt: skip
    L.lamps[e] = [
        L.emitter(
            "POINT", f, f["high"], energy=BARE * f["watts"], shadow_soft_size=1 * IN
        )
    ]
    # a square with rounded corners, wider as it rises
    n, rows = 32, 9
    outline = [
        (math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)
    ]
    bm = bmesh.new()
    rings, seen = [], []
    for k in range(rows + 1):
        t = k / rows
        half, h = 1.6 + 0.55 * t + 0.95 * t**2.6, y - 0.8 + 6.5 * t
        ring = []
        for c, s in outline:
            r = half / (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7)
            ring.append(bm.verts.new(at(x + r * c, z + r * s, h)))
            # an eye takes in the bright wall behind it; the page cannot, so its back is dimmed
            back = 1 - 0.85 * min(1, max(0, s + 0.4))
            seen.append(back / (0.35 + ((r - 1) ** 2 + (h - f["high"]) ** 2) / 3))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    shade = finish(bm, "glow:" + e, "shade", True)
    glow = shade.data.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(seen):
        glow.data[i].color = (*(0.045 * v * c for c in AMBER), 1)
    L.papers[e] = (*L.paper(shade, GLASS * f["watts"]), 30, 60)
    return bronze, [shade]


def overhead():
    """What is on the ceiling: a register, an access point, and the louvred lid of the attic fan in the little hall."""
    y = TALL
    o = [box("register", 709.4, 411, 13, 7, y - 0.5, y, "white")]
    for k in range(5):
        a = 407.9 + k * 1.3
        o.append(
            quad(
                "louvre",
                [
                    (703.6, a, y - 0.55),
                    (715.2, a, y - 0.55),
                    (715.2, a + 0.7, y - 0.8),
                    (703.6, a + 0.7, y - 0.8),
                ],
                (0, -0.4, -1),
                "heather",
            )
        )
    o.append(
        lathe(
            "access point",
            709.4,
            392.4,
            [(4.2, y), (4.2, y - 0.7), (3.7, y - 1.3), (0.05, y - 1.5)],
            "white",
            32,
        )
    )
    x0, x1, z0, z1 = 568, 600, 467, 503
    for a, b, p, q in ((x0, x1, z0, z0 + 2), (x0, x1, z1 - 2, z1), (x0, x0 + 2, z0 + 2, z1 - 2), (x1 - 2, x1, z0 + 2, z1 - 2), ((x0 + x1) / 2 - 1, (x0 + x1) / 2 + 1, z0 + 2, z1 - 2)):  # fmt: skip
        o.append(
            box("hatch", (a + b) / 2, (p + q) / 2, b - a, q - p, y - 0.7, y, "white")
        )
    for k in range(10):
        a = z0 + 2.3 + k * 3.15
        o.append(
            quad(
                "louvre",
                [
                    (x0 + 2, a, y - 0.15),
                    (x1 - 2, a, y - 0.15),
                    (x1 - 2, a + 3, y - 0.6),
                    (x0 + 2, a + 3, y - 0.6),
                ],
                (0, -0.15, -1),
                "white",
            )
        )
    return o


def detector():
    """A round smoke detector high over the painting."""
    ring = lambda r, d: [(NORTH - d, 497 + a, 84 + b) for a, b in oval(0, 0, r, r, 28)]
    return [
        W.loft("detector", [ring(2.8, 0.1), ring(2.8, 1), ring(2.4, 1.5), ring(1.2, 1.55)], "white"),
        W.sheet("vents", lambda u, v: (NORTH - 1.62, u, v), [oval(497, 84, 1.9, 1.9, 24), oval(497, 84, 1.5, 1.5, 24)], (-1, 0, 0), "heather"),
    ]  # fmt: skip


def furnish(second):
    mine = lambda name: [
        f for f in second["fixtures"] if f["entity"] == "light.landing_" + name
    ]
    fixtures, glows = sconce(*mine("hall_sconce"))
    for f in mine("lights"):
        parts, lens = W.recessed(f, TALL)
        fixtures += parts
        glows += lens
    keep = (
        arch_wall()
        + ceilings()
        + corner_door()
        + trim()
        + closet_door()
        + cube_shelf()
        + cat_runner()
        + painting()
        + cat_picture()
        + fixtures
        + overhead()
        + detector()
        + W.return_grille(634, 653.6, 6, 22.6, 436.8, 1, 4)
        + W.nest(664, 436.8, 55, 1, "steel")
        + W.switches("x", 626.5, 436.8, 1, 45)
        + W.switches("x", 591, HALL[2], 1, 45)
        + W.switches("z", 501, HALL[1], -1, 52)
        + W.switches("z", 501, HALL[1], -1, 45.5)
        + F.outlet(624, 437, "x")
        + F.outlet(NORTH - 0.2, 505.6, "z")
        + F.outlet(HALL[1] - 0.2, 504, "z")
    )
    robot = F.matic(face="dog")
    keep += [
        box("dock", NORTH - 1.4, 510, 2.4, 11, 0.3, 7, "white", 0.8, 3),
        box("dock foot", NORTH - 4.6, 510, 6, 9, 0.3, 1.3, "white"),
    ]
    # the well beside it, only to shade and light this room
    for o in W.shell() + W.big_window() + W.structure():
        o.data.transform(Matrix.Translation((0, 0, -W.UP * IN)))
    return keep, glows, [robot], {}
