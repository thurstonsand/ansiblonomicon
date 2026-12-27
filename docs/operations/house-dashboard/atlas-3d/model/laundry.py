"""The laundry room, from Thurston's scan and photos: two LG front loaders under wall cabinets, a utility sink, and a drying rack on ropes."""

import random

import furniture as F
from kit import *
import lights as L

TALL = 96
WEST, EAST, SOUTH, NORTH = 378, 464.6, 750.4, 813.4
ROOM = [[SOUTH, WEST, NORTH - SOUTH, EAST - WEST]]
DOOR = [778.2, EAST, 31.6, 2]  # the laundry's half of the opening
FLOORS = [[*ROOM[0], "slate"]]
OPENINGS = [(DOOR, 0, 80)]
# just inside the walls: what stands against them stays whole when they go down, and what hangs on them is marked by `hung`
EDGES = [750.6, 813.2, 378.2, 464.4]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
NEAR = 14
CROWN = 0
OPEN_BACKS = True
BEHIND = [(x, WEST - 0.5, 0.6, 13.6, 54.6) for x in (SOUTH - 0.4, NORTH - 0.2)]

PALETTE.update(
    {
        "slate": ((0.38, 0.355, 0.325), 0.5),
        "cabinet": ((0.70, 0.60, 0.455), 0.5),
        "cabinet line": ((0.30, 0.245, 0.175), 0.6),
        "knob": ((0.20, 0.15, 0.10), 0.3),
        "graphite": ((0.215, 0.195, 0.175), 0.35),
        "graphite top": ((0.135, 0.12, 0.107), 0.35),
        "case": ((0.045, 0.045, 0.048), 0.4),
        "seam": ((0.02, 0.02, 0.021), 0.6),
        "steel": ((0.20, 0.19, 0.18), 0.2),
        "tinted": ((0.032, 0.030, 0.036), 0.1),
        "drum": ((0.060, 0.055, 0.060), 0.2),
        "print": ((0.52, 0.51, 0.49), 0.5),
        "dowel": ((0.60, 0.385, 0.185), 0.6),
        "rope": ((0.52, 0.36, 0.18), 1),
        "hide tab": ((0.028, 0.017, 0.015), 0.5),
        "natural": ((0.70, 0.60, 0.44), 1),
        "rust": ((0.20, 0.042, 0.018), 1),
        "orange": ((0.72, 0.19, 0.03), 1),
        "peach": ((0.70, 0.37, 0.20), 1),
        "pink": ((0.80, 0.42, 0.335), 0.5),
        "pale pink": ((0.80, 0.56, 0.47), 0.5),
        "cheek": ((0.76, 0.25, 0.22), 0.6),
        "kraft": ((0.46, 0.235, 0.09), 0.9),
        "towel": ((0.76, 0.72, 0.65), 1),
        "gold stripe": ((0.72, 0.43, 0.10), 1),
        "groove": ((0.68, 0.68, 0.66), 0.6),
        "threshold": ((0.47, 0.27, 0.115), 0.5),
        "opal": ((0.80, 0.79, 0.75), 0.4),
    }
)


def hung(side, objects):
    """Marks pieces to go down with the wall they hang on: south, north, west or east."""
    for o in objects:
        name = o.data.materials[0].name
        PALETTE[f"{name}, {side}"] = PALETTE[name]
        o.data.materials[0] = material(f"{name}, {side}")
    return objects


def skin(name, rings, mat, smooth=True, foot=True, head=True, sharp=40):
    """A surface over closed rings of (x, z, y) points, all with as many points."""
    bm = bmesh.new()
    rows = [[bm.verts.new(at(*p)) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if foot:
        bm.faces.new(rows[0])
    if head:
        bm.faces.new(rows[-1])
    o = finish(bm, name, mat, smooth)
    o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def rounded(x0, x1, z0, z1, radii, steps=5):
    """A rectangle's outline with its own radius at each corner, from (x1, z1) round to (x1, z0)."""
    out = []
    for q, (x, z, sx, sz, r) in enumerate(
        zip((x1, x0, x0, x1), (z1, z1, z0, z0), (1, -1, -1, 1), (1, 1, -1, -1), radii)
    ):
        for i in range(steps + 1):
            a = math.radians(90 * (q + i / steps))
            out.append((x - sx * r + r * math.cos(a), z - sz * r + r * math.sin(a)))
    return out


def lid(outline, y):
    """Colors a flat top the way the page colors whatever it cuts away."""
    return quad("lid", level(outline, y), (0, 0, 1), "cut")


def level(outline, y):
    return [(x, z, y) for x, z in outline]


def disc(name, x, y, profile, mat, sides=32, foot=False, head=True):
    """Spins (radius, z) pairs round an axis that points out of the machines' fronts."""
    rings = [
        [
            (x + r * math.cos(t), z, y + r * math.sin(t))
            for t in (math.tau * i / sides for i in range(sides))
        ]
        for r, z in profile
    ]
    return skin(name, rings, mat, foot=foot, head=head)


# ---- the washer and dryer
FACE = 409.6  # the front of both machines at their sides; their middles stand 0.8 further out
bow = lambda u: FACE + 0.8 * (1 - (u / 13.5) ** 2)


def plaque(name, x, u0, u1, y0, y1, mat, out=0.3, thick=0.12):
    """A flat piece laid on the bowed control panel."""
    m = (u0 + u1) / 2
    return box(
        name,
        x + m,
        bow(m) + out,
        u1 - u0,
        thick,
        y0,
        y1,
        mat,
        rot=math.degrees(math.atan2(-1.6 * m / 13.5**2, 1)),
    )


def front(x):
    """The control panel's face: its foot arches over the door, and it wraps the machine's front corners."""
    arch = lambda u: 31.2 + 1.9 * max(0, 1 - (u / 9.8) ** 2) ** 1.4
    columns = [(-13.62, FACE - 2.4), (-13.62, FACE - 1), (-13.2, FACE - 0.1)]
    columns += [(u, bow(u) + 0.22) for u in (-12.4, *range(-11, 12), 12.4)]
    columns += [(-u, z) for u, z in columns[2::-1]]
    bm = bmesh.new()
    rows = []
    for u, z in columns:
        y = arch(u)
        rows.append(
            [
                bm.verts.new(at(x + u * k, z - back, h))
                for back, k, h in (
                    (1, 0.97, y),
                    (0.05, 1, y),
                    (0, 1, y + 0.12),
                    (0, 1, 37.5),
                    (0.2, 0.995, 38.05),
                    (0.7, 0.985, 38.35),
                    (1.3, 0.97, 38.4),
                )
            ]
        )
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            k = (i + 1) % len(a)
            bm.faces.new((a[i], a[k], b[k], b[i]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    o = finish(bm, "panel", "graphite", True)
    o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def lg(x):
    """The mark: a disc and two letters, each a third of an inch tall."""
    P = lambda a, b, y0, y1: plaque("letter", x, a, b, y0, y1, "print", 0.32)
    return [
        disc(
            "badge", x - 11.9, 36.4, [(0.42, bow(11.9) + 0.4)], "print", 14, head=True
        ),
        P(-11.25, -11.07, 36.05, 36.8),
        P(-11.07, -10.75, 36.05, 36.22),
        P(-10.55, -10.37, 36.05, 36.8),
        P(-10.37, -9.95, 36.63, 36.8),
        P(-10.37, -9.95, 36.05, 36.22),
        P(-10.12, -9.95, 36.22, 36.5),
    ]


def machine(x, handle):
    """An LG WM3770HVA washer or its DLEX3570V dryer, 27 wide and 38 11/16 high, centered on x. `handle` is the side its door opens from, -1 or 1."""
    back, high = 380.2, 38.7
    face = [(u, bow(u)) for u in range(-12, 13, 2)]
    outline = [
        (x + u, z)
        for u, z in (
            (-13.5, FACE - 2.4),
            (-13.5, FACE - 0.9),
            (-13.1, FACE - 0.2),
            *face,
            (13.1, FACE - 0.2),
            (13.5, FACE - 0.9),
            (13.5, FACE - 2.4),
        )
    ]
    rim = rounded(x - 13.5, x + 13.5, back, FACE - 0.4, (0.9,) * 4, 3)
    inset = lambda d, front_: rounded(
        x - 13.5 + d, x + 13.5 - d, back + d, FACE - 0.4 - front_, (0.9,) * 4, 3
    )
    o = [
        box(
            "case",
            x,
            (back + FACE - 1.4) / 2,
            26.7,
            FACE - 1.4 - back,
            1.2,
            37.8,
            "case",
        ),
        *(
            box("rib", x + s * 13.38, z, 0.2, 8.6, 5, 33, "seam")
            for s in (-1, 1)
            for z in (387.4, 399)
        ),
        plate("front", outline, 1.2, 33.5, "graphite"),
        front(x),
        skin(
            "top",
            [
                level(rim, 37.6),
                level(rim, high - 0.35),
                level(inset(0.35, 0.35), high),
                level(inset(2.1, 3), high),
                level(inset(2.5, 3.4), high - 0.3),
            ],
            "graphite top",
            sharp=30,
        ),
        *(
            strut("foot", (x + a, z, 0.3), (x + a, z, 1.3), 0.9, 0.9, "seam", 10)
            for a in (-11.5, 11.5)
            for z in (back + 2.5, FACE - 3)
        ),
    ]
    # the door: a black well, a bright rim, and dark tinted glass that swells toward the middle
    d, y = bow(0), 20.9
    o += [
        disc(
            "well",
            x,
            y,
            [(11.6, d - 0.7), (11.6, d + 0.12), (10.6, d + 0.14)],
            "seam",
            48,
        ),
        disc(
            "rim",
            x,
            y,
            [
                (11, d + 0.1),
                (11, d + 1.1),
                (10.9, d + 1.4),
                (10.7, d + 1.45),
                (10.6, d + 1.2),
            ],
            "steel",
            48,
            head=False,
        ),
        disc(
            "glass",
            x,
            y,
            [(10.65, d + 1.25), (9.1, d + 1.75), (7.6, d + 2.05)],
            "tinted",
            48,
            head=False,
        ),
        disc(
            "window", x, y, [(7.6, d + 2.05), (4, d + 2.4), (0.05, d + 2.5)], "drum", 48
        ),
    ]
    # its handle: a hollow at the edge of the glass behind a bright curved lip
    lip = [math.radians(a) for a in range(-30, 31, 6)]
    o += tube(
        "lip",
        [
            (x + handle * 9.2 * math.cos(a), d + 1.85, y + 9.2 * math.sin(a))
            for a in lip
        ],
        0.16,
        "chrome",
        6,
    )
    o.append(
        skin(
            "hollow",
            [
                [(x + handle * r * math.cos(a), z, y + r * math.sin(a)) for a, r in arc]
                for z, arc in (
                    (
                        d + 1.2,
                        [(a, 9.1) for a in lip]
                        + [
                            (a * 0.75, 7.8 + 0.5 * (a / lip[-1]) ** 2)
                            for a in lip[::-1]
                        ],
                    ),
                    (
                        d + 2.12,
                        [(a, 9.1) for a in lip]
                        + [
                            (a * 0.75, 7.8 + 0.5 * (a / lip[-1]) ** 2)
                            for a in lip[::-1]
                        ],
                    ),
                )
            ],
            "seam",
            False,
        )
    )
    # the detergent drawer, with its handle a slot under a bright edge
    P = lambda n, *r, **k: plaque(n, x, *r, **k)
    o += [
        P("seam", -4.35, -4.2, 31.4, 38, "seam", out=0.24),
        P("slot", -12.3, -5.3, 32.3, 33.9, "seam", out=0.26),
        P("pull", -12.4, -5.2, 33.75, 34.1, "chrome", out=0.4, thick=0.4),
        *lg(x),
        P("word", -7.3, -5, 34.9, 35.15, "seam", out=0.26),
        P("word", -6.6, -5, 36.3, 36.5, "seam", out=0.26),
    ]
    # the dial, its programs either side, and the two round buttons
    z = bow(0) + 0.2
    o += [
        disc(
            "ring",
            x + 0.6,
            35.2,
            [(1.95, z), (1.95, z + 0.2), (1.35, z + 0.25)],
            "seam",
            28,
        ),
        disc(
            "dial",
            x + 0.6,
            35.2,
            [(1.4, z + 0.2), (1.35, z + 1), (1.15, z + 1.2), (0.05, z + 1.25)],
            "chrome",
            28,
        ),
    ]
    for i in range(6):
        o += [
            P(
                "word",
                -3.6,
                -2 + 0.12 * (i % 3),
                37.05 - 0.55 * i,
                37.2 - 0.55 * i,
                "seam",
                out=0.24,
            ),
            P(
                "word",
                3.2,
                4.7 - 0.2 * (i % 2),
                37.05 - 0.55 * i,
                37.2 - 0.55 * i,
                "seam",
                out=0.24,
            ),
        ]
    for u, y in ((-2.4, 33.5), (3.9, 33.75)):
        z = bow(u) + 0.2
        o.append(
            disc(
                "button",
                x + u,
                y,
                [(0.55, z), (0.55, z + 0.2), (0.45, z + 0.28)],
                "print",
                18,
            )
        )
    # the display between two columns of keys, and four keys under it
    o += [
        P("display", 6, 12.6, 34.3, 37.3, "seam"),
        P("clock", 7.6, 11, 36.4, 37.1, "drum", out=0.38),
        *(
            P("key", a, a + 1.25, 34.45 + 0.7 * i, 34.98 + 0.7 * i, "graphite", out=0.4)
            for a in (6.1, 11.25)
            for i in range(4)
        ),
        *(
            P(
                "lamp",
                7.75 + 0.85 * i,
                8.4 + 0.85 * i,
                34.7 + 0.5 * j,
                34.95 + 0.5 * j,
                "graphite",
                out=0.36,
            )
            for i in range(4)
            for j in range(3)
        ),
    ]
    for i in range(4):
        a = 5.9 + 1.72 * i
        o += [
            P("frame", a, a + 1.45, 32.75, 33.75, "print", out=0.24),
            P("key", a + 0.1, a + 1.35, 32.85, 33.65, "graphite", out=0.34),
        ]
    return o


# ---- the wall cabinets
def shaker(x0, x1, y0, y1, z):
    """A cabinet door whose back is at z. Frame, shadow line and panel lie side by side in one plane: a step between them would be thinner than a texel and bake as a smudge."""
    front, line, s = z + 0.8, 0.14, 2.4
    F_ = lambda a, b, p, q, m="cabinet": quad(
        "door",
        [(a, front, p), (b, front, p), (b, front, q), (a, front, q)],
        (0, 1, 0),
        m,
    )

    def ring(inset, wide, mat):
        a, b, p, q = x0 + inset, x1 - inset, y0 + inset, y1 - inset
        return [
            F_(a, a + wide, p, q, mat),
            F_(b - wide, b, p, q, mat),
            F_(a + wide, b - wide, p, p + wide, mat),
            F_(a + wide, b - wide, q - wide, q, mat),
        ]

    m = s + line
    return [
        box("door", (x0 + x1) / 2, z + 0.37, x1 - x0, 0.74, y0, y1, "cabinet"),
        *ring(0, s, "cabinet"),
        *ring(s, line, "cabinet line"),
        F_(x0 + m, x1 - m, y0 + m, y1 - m),
    ]


def cabinets():
    low, z = 54.6, 390.2
    x0, x1 = (
        SOUTH + 0.3,
        NORTH - 0.3,
    )  # inside EDGES, or an end would go down with the side wall
    o = [
        box(
            "carcass",
            (x0 + x1) / 2,
            (WEST + z) / 2 + 0.1,
            x1 - x0,
            z - WEST,
            low,
            95.7,
            "cabinet",
        ),
        box("molding", (x0 + x1) / 2, z + 0.45, x1 - x0, 0.7, 94.2, 95.7, "cabinet"),
        *(
            box("filler", x, z + 0.45, 1.2, 0.7, low, 94.2, "cabinet")
            for x in (x0 + 0.6, x1 - 0.6)
        ),
    ]
    for a, b, knob in (
        (752.4, 766.8, 765.6),
        (767, 781.2, 768.2),
        (783.2, 797.3, 796.1),
        (797.5, 811.6, 798.7),
    ):
        o += shaker(a, b, 56.2, 92.4, z + 0.05)
        o += [
            disc("stem", knob, 57.7, [(0.3, z + 0.8), (0.3, z + 1.6)], "knob", 10),
            disc(
                "knob",
                knob,
                57.7,
                [(0.62, z + 1.5), (0.66, z + 1.6), (0.66, z + 1.95), (0.58, z + 2.05)],
                "knob",
                20,
                foot=True,
            ),
        ]
    o.append(lid(rounded(x0, x1, WEST + 0.15, z + 0.8, (0.01,) * 4, 1), 95.8))
    return hung("west", o)


# ---- the sink
def sink():
    """A one-piece tub with a soap ledge along the wall and its faucet on the corner, set in a white cabinet with beadboard doors."""
    x0, x1, z0, z1, top = 750.7, 772.3, 437.2, 464.3, 34
    sharp = (0.5,) * 4
    # corners run (+x +z), (-x +z), (-x -z), (+x -z); the second is where the faucet stands
    hollow = lambda d: rounded(
        x0 + 1.3 + d, x1 - 1.4 - d, z0 + 1.3 + d, z1 - 1.3 - d, (1.8, 5.4, 1.8, 1.8)
    )
    tub = lambda d: rounded(
        757.4 + d, x1 - 2.7 - d, z0 + 2.6 + d, z1 - 2.6 - d, (1.8,) * 4
    )
    o = [
        skin(
            "tub",
            [
                level(rounded(x0 + 0.3, x1 - 1, z0 + 0.4, z1 - 0.3, sharp), 0.4),
                level(rounded(x0 + 0.3, x1 - 1, z0 + 0.4, z1 - 0.3, sharp), top - 1.3),
                level(rounded(x0, x1, z0, z1, sharp), top - 1.3),
                level(rounded(x0, x1, z0, z1, sharp), top - 0.3),
                level(rounded(x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, sharp), top),
                level(hollow(0), top),
                level(hollow(0.35), top - 0.35),
                level(hollow(0.7), top - 3),
                level(hollow(1.1), top - 3.3),
                level(tub(0), top - 3.4),
                level(tub(0.4), top - 3.8),
                level(tub(1.2), top - 10.6),
                level(tub(2), top - 11.4),
            ],
            "white",
            sharp=60,
        ),
        *(
            strut(
                "ridge",
                (754.2, z, top - 3.5),
                (756.6, z, top - 3.5),
                0.4,
                0.4,
                "white",
                10,
            )
            for z in (445, 447.2, 449.4, 451.6, 453.8)
        ),
        lathe(
            "drain",
            763.6,
            450.7,
            [(2, top - 11.35), (1.9, top - 11.2), (1.4, top - 11.3)],
            "chrome",
            24,
        ),
        lathe(
            "strainer",
            763.6,
            450.7,
            [(1.4, top - 11.3), (0.05, top - 11.3)],
            "seam",
            24,
        ),
    ]
    # doors under a plain apron, facing the room
    f = x1 - 1
    slab = lambda n, a, b, y0, y1, out, m="white": box(
        n, f + out / 2, (a + b) / 2, out, b - a, y0, y1, m
    )
    o.append(slab("apron", z0 + 0.5, z1 - 0.4, 28.9, top - 1.4, 0.7))
    for a, b in ((z0 + 0.5, 450.6), (450.8, z1 - 0.4)):
        s, y0, y1 = 2.5, 2.2, 28.7
        o += [
            slab("stile", a, a + s, y0, y1, 0.75),
            slab("stile", b - s, b, y0, y1, 0.75),
            slab("rail", a + s, b - s, y0, y0 + s, 0.75),
            slab("rail", a + s, b - s, y1 - s, y1, 0.75),
        ]
        # beads and grooves lie side by side in one plane: anything raised would have sides thinner than a texel
        n = 5
        cuts = [a + s + (b - a - 2 * s) * k / n for k in range(1, n)]
        edges = [a + s, *(g + d for g in cuts for d in (-0.13, 0.13)), b - s]
        o += [
            quad(
                "bead",
                [
                    (f + 0.35, *c)
                    for c in ((p, y0 + s), (q, y0 + s), (q, y1 - s), (p, y1 - s))
                ],
                (1, 0, 0),
                "groove" if i % 2 else "white",
            )
            for i, (p, q) in enumerate(zip(edges, edges[1:]))
        ]
    for z in (449.4, 452):
        o += [
            strut(
                "stem", (f + 0.7, z, 26.6), (f + 1.6, z, 26.6), 0.35, 0.28, "chrome", 10
            ),
            strut(
                "knob", (f + 1.5, z, 26.6), (f + 2, z, 26.6), 0.45, 0.66, "chrome", 16
            ),
        ]
    return o + faucet(753.2, 461.6, top)


def faucet(x, z, y):
    """A single-lever pull-out, turned to face down the tub from the corner."""
    o = [
        lathe(
            "body",
            x,
            z,
            [(1.2, y), (1.15, y + 0.25), (0.98, y + 0.7), (0.98, y + 4.3)],
            "chrome",
            24,
        ),
        lathe(
            "collar",
            x,
            z,
            [(0.98, y + 4.4), (1, y + 6), (0.85, y + 6.5), (0.05, y + 6.7)],
            "chrome",
            24,
        ),
    ]
    way = lambda d, h: (x + 0.64 * d, z - 0.77 * d, y + h)
    side = (0.77, 0.64)

    def swept(name, stations):
        """Ovals (reach, height, half width, half thickness, pitch) skinned along the faucet's reach."""
        rings = []
        for d, h, w, k, pitch in stations:
            c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
            ring = []
            for i in range(16):
                t = math.tau * i / 16
                px, pz, py = way(d - k * math.sin(t) * s_, h + k * math.sin(t) * c)
                ring.append(
                    (px + side[0] * w * math.cos(t), pz + side[1] * w * math.cos(t), py)
                )
            rings.append(ring)
        return skin(name, rings, "chrome", sharp=50)

    # the lever is a flat paddle that climbs back over the body and curls up at its tip
    o.append(
        swept(
            "lever",
            [
                (0.75, 5.6, 0.55, 0.3, 140),
                (0.3, 6.5, 0.85, 0.42, 130),
                (-0.4, 7.4, 0.8, 0.34, 125),
                (-1, 8.3, 0.66, 0.24, 120),
                (-1.7, 8.9, 0.55, 0.16, 150),
            ],
        )
    )
    # the spray head leaves the body low, swells into a dome and ends in a flat face turned down to the tub
    o.append(
        swept(
            "spray",
            [
                (0.3, 2.2, 0.7, 0.75, 35),
                (1.6, 3.3, 0.85, 0.9, 35),
                (2.7, 4.1, 1.2, 1.25, 20),
                (3.7, 4.2, 1.35, 1.4, -5),
                (4.6, 3.8, 1.2, 1.2, -35),
                (5, 3.4, 0.85, 0.8, -50),
            ],
        )
    )
    return o


def towel(x, z, y):
    """Yellow and white, pinched over the knob at x, z, y and falling in two folds: one long with stripes across, one short with stripes down."""

    def fall(name, z_top, z_low, w_top, w_low, y_low, out, across, seed):
        nu, nv = 22, 26
        bm = bmesh.new()
        rows = []
        for j in range(nv + 1):
            t = j / nv
            spread_ = w_top + (w_low - w_top) * t**0.7
            row = []
            for i in range(nu + 1):
                s = 2 * i / nu - 1
                fold = math.sin(s * 5.2 + seed + 1.2 * t) * (0.32 + 0.35 * t)
                over = math.sqrt(
                    max(0, 1 - (1 - min(1, t * 9)) ** 2)
                )  # rolls over the knob at the top
                row.append(
                    bm.verts.new(
                        at(
                            x + (out + fold + 0.5 * (1 - s * s)) * over + 0.1,
                            z_top + (z_low - z_top) * t + s * spread_ / 2,
                            y
                            - (y - y_low) * t
                            - 1.1 * s * s * (1 - t)
                            - 0.8 * s * t * (1 if across else 0.3),
                        )
                    )
                )
            rows.append(row)
        stripes = []
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            for i in range(nu):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
                k = j if across else i
                stripes.append(k % 4 == 2 if across else k % 7 in (2, 3))
        bm.normal_update()
        if sum(f.normal.x for f in bm.faces) < 0:
            for f in bm.faces:
                f.normal_flip()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material("towel"))
        me.materials.append(material("gold stripe"))
        for p, stripe in zip(me.polygons, stripes):
            p.use_smooth, p.material_index = True, int(stripe)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    return [
        fall("towel", z + 0.7, z + 2.6, 2.6, 8.6, y - 20, 0.9, True, 0.4),
        fall("towel", z - 0.7, z - 1.5, 2.2, 6.2, y - 15.5, 1.7, False, 2),
    ]


# ---- the drying rack
def rack():
    """Fillniture's ceiling rack, 92 by 48.5 cm: twelve dowels between white bars, slung at each end from a rope that runs over pulleys to a cleat by the door."""
    x, z0, z1, y, half, roof = 766, 423, 459.2, 68.3, 9.55, 95.6
    dark = "metal"
    o = []
    for s in (-1, 1):
        a = x + s * half
        o.append(box("bar", a, (z0 + z1) / 2, 0.3, z1 - z0, y - 0.6, y + 0.6, "white"))
        o += [
            strut(
                "screw", (a + s * 0.12, z, y), (a + s * 0.3, z, y), 0.24, 0.2, dark, 6
            )
            for z in (z0 + 0.9 + (z1 - z0 - 1.8) * i / 11 for i in range(12))
        ]
    o += [
        strut(
            "dowel",
            (x - half + 0.1, z, y),
            (x + half - 0.1, z, y),
            0.47,
            0.47,
            "dowel",
            10,
        )
        for z in (z0 + 0.9 + (z1 - z0 - 1.8) * i / 11 for i in range(12))
    ]
    rope = lambda path, sides=6: tube("rope", path, 0.17, "rope", sides)

    def pulley(px, pz):
        """A white wheel between two cheeks under a plate screwed to the ceiling."""
        parts = [
            box("plate", px, pz, 1.7, 2.4, roof - 0.15, roof + 0.05, "white"),
            lid(oblong(px, pz, 1.7, 2.4, 0.05, 1), roof + 0.1),
        ]
        parts += [
            skin(
                "cheek",
                [
                    [
                        (px + d, pz + a, b)
                        for a, b in (
                            (-1.1, roof - 0.1),
                            (1.1, roof - 0.1),
                            (0.35, roof - 1.9),
                            (-0.35, roof - 1.9),
                        )
                    ]
                    for d in (s * 0.68, s * 0.8)
                ],
                "white",
                False,
            )
            for s in (-1, 1)
        ]
        wheel = [(0.85, -0.45), (0.6, -0.12), (0.6, 0.12), (0.85, 0.45)]
        parts += [
            strut(
                "wheel",
                (px + a, pz, roof - 1.4),
                (px + b, pz, roof - 1.4),
                r,
                q,
                "white",
                16,
            )
            for (r, a), (q, b) in zip(wheel, wheel[1:])
        ]
        return parts

    cleat, sill = (766.1, 464), 55.6
    for hook, side in ((424.7, 767.3), (457.5, 765.1)):
        tab = y + 8
        o += pulley(x, hook) + pulley(side, 462.4)
        for s in (-1, 1):
            o += rope(
                [
                    (x + s * 0.3, hook, tab),
                    (x + s * (half - 0.1), hook, y + 0.75),
                    (x + s * half, hook, y + 0.2),
                ]
            )
        o += [
            box("tab", x, hook, 1.5, 0.55, tab - 1.1, tab + 1.3, "hide tab"),
            strut(
                "snap",
                (x, hook - 0.4, tab - 0.45),
                (x, hook + 0.4, tab - 0.45),
                0.3,
                0.3,
                "knob",
                10,
            ),
        ]
        o += rope(
            [
                (x, hook, tab + 1.2),
                (x, hook, roof - 1.4),
                (x, hook + 0.25, roof - 0.9),
                (x, hook + 0.8, roof - 0.75),
                (side, 461.7, roof - 0.75),
                (side, 462.6, roof - 0.9),
                (side, 463.1, roof - 1.5),
            ]
        )
        o += hung(
            "east",
            rope(
                [
                    (side, 463.1, roof - 1.5),
                    (side, 463.4, 80),
                    (cleat[0] + (side - x) * 0.4, 463.6, sill + 1.6),
                ]
            ),
        )
    # the spare rope is wound in figures of eight round the cleat's two horns
    coil = []
    for i in range(161):
        t, n = math.tau * i / 32, i / 160
        k = 0.8 + 0.4 * math.sin(math.pi * n)
        lean = 0.3 * math.sin(n * 11)
        coil.append(
            (
                cleat[0] + 1.35 * k * math.sin(2 * t) + lean * math.sin(t),
                463.5 - 0.7 * n + 0.2 * math.cos(t),
                sill + 1.9 * k * math.sin(t),
            )
        )
    o += hung(
        "east",
        [
            box("cleat", cleat[0], 464.15, 1.3, 0.5, sill - 1.9, sill + 1.9, "white"),
            *(
                box(
                    "horn",
                    cleat[0],
                    463.3,
                    1.1,
                    1.5,
                    sill + s * 1.25 - 0.3,
                    sill + s * 1.25 + 0.3,
                    "white",
                )
                for s in (-1, 1)
            ),
            *rope(coil),
        ],
    )
    return o


# ---- what stands on the dryer, and the rug
def pal(x, z, y):
    """The little pink bin: a deer in a hood, with antlers, ears, a sleepy face and two paws, looking at the room."""
    f = lambda w, d, r: oblong(x, z, w, d, r, 5)
    o = [
        skin(
            "tub",
            [
                level(f(w, d, r), y + h)
                for h, w, d, r in (
                    (0, 4, 3.6, 1.2),
                    (0.4, 4.5, 4.1, 1.5),
                    (3, 5, 4.6, 1.7),
                    (4.6, 5.2, 4.8, 1.8),
                )
            ],
            "pink",
        ),
        plate("lip", f(5.7, 5.3, 2), y + 4.4, y + 4.95, "pink", 0.2, 2),
        skin(
            "hood",
            [
                level(f(w, d, r), y + h)
                for h, w, d, r in (
                    (4.9, 5.3, 4.9, 1.9),
                    (6.1, 5.25, 4.85, 1.95),
                    (7, 4.7, 4.3, 1.95),
                    (7.7, 3.5, 3.1, 1.5),
                    (8, 1.8, 1.4, 0.65),
                )
            ],
            "pink",
        ),
    ]
    face = z + 2.55
    mask = lambda w, h, r, d0, d1, n, m: skin(
        n,
        [[(a, d, y + b) for a, b in oblong(x, 6, w, h, r, 5)] for d in (d0, d1)],
        m,
        False,
    )
    o += [
        mask(4.3, 2.1, 1, face - 1, face + 0.12, "hem", "pale pink"),
        mask(3.9, 1.75, 0.85, face - 1, face + 0.22, "face", "opal"),
    ]
    blob = lambda n, a, b, d, r, m, flat=0.5, s=12: disc(
        n,
        x + a,
        y + b,
        [
            (r, face + d),
            (r * 0.8, face + d + r * flat * 0.7),
            (r * 0.05, face + d + r * flat),
        ],
        m,
        s,
    )
    o += [
        blob("eye", -1.05, 6.1, 0.2, 0.24, "seam", 0.2),
        blob("cheek", -1.5, 5.7, 0.2, 0.28, "cheek", 0.1),
        blob("cheek", 1.4, 5.7, 0.2, 0.28, "cheek", 0.1),
        box("mouth", x - 0.1, face + 0.25, 0.7, 0.1, y + 6.05, y + 6.18, "seam"),
        *(
            box(
                "wink",
                x + 0.95 + 0.13 * k,
                face + 0.25,
                0.42,
                0.1,
                y + 6.02 + 0.12 * k,
                y + 6.14 + 0.12 * k,
                "seam",
            )
            for k in (0, 1)
        ),
        blob("tuft", 0, 7.1, -0.25, 0.5, "pale pink", 0.7),
        blob("tuft", -0.4, 7, -0.1, 0.36, "pale pink", 0.7),
        blob("tuft", 0.4, 7, -0.1, 0.36, "pale pink", 0.7),
    ]
    ball = lambda n, a, h, d, r, m: lathe(
        n,
        x + a,
        z + d,
        [
            (
                max(0.03, r * math.sin(math.pi * i / 6)),
                y + h - r * math.cos(math.pi * i / 6),
            )
            for i in range(7)
        ],
        m,
        10,
    )
    for s in (-1, 1):
        o += [
            strut(
                "antler",
                (x + s * 1.35, z, y + 7.3),
                (x + s * 1.6, z, y + 8.2),
                0.36,
                0.42,
                "pink",
                10,
            ),
            ball("antler", s * 1.35, 8.55, 0, 0.42, "pink"),
            ball("antler", s * 1.95, 8.5, 0, 0.42, "pink"),
            strut(
                "ear",
                (x + s * 2.2, z + 0.3, y + 6.8),
                (x + s * 3.1, z + 0.3, y + 7),
                0.5,
                0.12,
                "pink",
                10,
            ),
        ]
        paw = z + 2.2
        rings = [
            [
                (
                    x + s * 1.9 + 0.75 * k * math.cos(t),
                    paw + d,
                    y + 0.95 + 0.92 * k * math.sin(t),
                )
                for t in (math.tau * i / 16 for i in range(16))
            ]
            for d, k in ((0, 0.95), (0.45, 1), (0.65, 0.85))
        ]
        o.append(skin("paw", rings, "pale pink"))
        o.append(
            disc(
                "pad",
                x + s * 1.9,
                y + 0.75,
                [(0.36, paw + 0.6), (0.33, paw + 0.72)],
                "pink",
                12,
            )
        )
        o += [
            disc(
                "pad",
                x + s * 1.9 + a,
                y + b,
                [(0.13, paw + 0.6), (0.12, paw + 0.72)],
                "pink",
                8,
            )
            for a, b in ((-0.36, 1.3), (0, 1.48), (0.36, 1.3))
        ]
    return o


def paper_bag(x, z, y):
    """A washable paper sack, creased and slumped, its top folded down into a stitched cuff."""
    n = 36
    crease = lambda t, h: noise.noise(
        Vector((3.2 * math.cos(t), 3.2 * math.sin(t), h * 0.75))
    )
    ring = lambda h, r, rough_: [
        (
            x + (r + rough_ * crease(t, h)) * math.cos(t),
            z + (r + rough_ * crease(t, h)) * math.sin(t),
            y + h + (0.25 * math.sin(2 * t + 0.6) if h > 5 else 0),
        )
        for t in (math.tau * i / n for i in range(n))
    ]
    body = [
        (0, 3.1, 0.15),
        (0.35, 3.4, 0.3),
        (1.2, 3.55, 0.5),
        (2, 3.6, 0.6),
        (2.9, 3.55, 0.6),
        (3.8, 3.55, 0.4),
        (4.5, 3.5, 0.2),
    ]
    cuff = [
        (4.5, 3.75, 0.12),
        (4.6, 3.8, 0.12),
        (6.7, 3.75, 0.16),
        (6.85, 3.6, 0.16),
        (6.7, 3.45, 0.16),
        (4.5, 3.05, 0),
        (1, 2.75, 0),
    ]
    return [
        skin("sack", [ring(*v) for v in body + cuff], "kraft", sharp=80),
        box("tag", x - 1.6, z + 3.55, 0.7, 0.2, y + 5, y + 6.4, "kraft", rot=-24),
    ]


def rug():
    """A flat woven cream runner with tufted bars standing up out of it, tucked under the dryer's lip."""
    rng = random.Random(4)
    x0, x1, z0, z1 = 779.8, 801.8, 407.4, 463.8

    def tuft(a, b, c, d, mat):
        """A bar of pile with a ragged edge."""
        edge = []
        for (p, q), (r, s) in zip(
            ((a, c), (b, c), (b, d), (a, d)), ((b, c), (b, d), (a, d), (a, c))
        ):
            k = max(2, round(math.hypot(r - p, s - q) / 0.9))
            for i in range(k):
                edge.append(
                    (
                        p + (r - p) * i / k + rng.uniform(-0.12, 0.12),
                        q + (s - q) * i / k + rng.uniform(-0.12, 0.12),
                    )
                )
        return skin("tuft", [level(edge, 0.6), level(edge, 1.05)], mat, False)

    o = [
        box(
            "rug", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.3, 0.75, "natural"
        ),
        tuft(785.6, 792.2, z0 + 0.3, 420, "rust"),
        tuft(783.9, 788.4, 448.4, 463, "rust"),
        tuft(796.1, 799.4, 432, 448, "peach"),
    ]
    o += [
        tuft(x0 - 0.05, x1 + 0.05, 423.3 + 1.36 * i, 424.4 + 1.36 * i, "rust")
        for i in range(5)
    ]
    o += [
        tuft(x0 - 0.05, 791.2, 442.4 + 1.55 * i, 443.4 + 1.55 * i, "orange")
        for i in range(3)
    ]
    return spun(o, (x0 + x1) / 2, (z0 + z1) / 2, -1.2)


def ceiling_light(f):
    """A white pan with a mushroom of opal glass, 11 1/2 inches across, that glows evenly all over."""
    e, x, z = f["entity"], f["x"], f["y"]
    L.lamps[e] = [
        L.emitter("POINT", f, 92.4, shadow_soft_size=3.2 * IN, energy=0.95 * L.WATTS)
    ]
    glass = [
        (5.2, 94.6),
        (5.7, 94.2),
        (5.75, 93.4),
        (5.4, 92.3),
        (4.3, 91.2),
        (2.6, 90.6),
        (0.05, 90.4),
    ]
    return [
        plate("pan", oblong(x, z, 11, 11, 5.5, 8), 94.6, 95.9, "white", 0.2, 2),
        lid(oblong(x, z, 11, 11, 5.5, 8), 95.95),
    ], [lathe("glow:" + e, x, z, glass, "opal", 32)]


def doorway():
    x0, x1 = DOOR[0], DOOR[0] + DOOR[2]
    c = lambda x, w, y0, y1, d: box("casing", x, EAST - d / 2, w, d, y0, y1, "trim")
    trim = []
    for x, s in ((x0, -1), (x1, 1)):
        trim += [c(x + s * 1.35, 2.9, 0.3, 82.9, 0.6), c(x + s * 2.3, 1, 0.3, 82.9, 1)]
    m = (x0 + x1) / 2
    trim += [c(m, x1 - x0 - 0.2, 80, 82.9, 0.6), c(m, x1 - x0 + 5.6, 81.9, 82.9, 1)]
    jamb = lambda x, w, y0, y1: box("jamb", x, EAST + 1, w, 2, y0, y1, "trim")
    leaf = (x1 - 0.8, EAST - 0.8)
    return [
        *hung("east", trim),
        jamb(x0 + 0.2, 0.4, 0.3, 80),
        jamb(x1 - 0.2, 0.4, 0.3, 80),
        jamb(m, x1 - x0, 79.6, 80),
        box("threshold", m, EAST + 0.85, x1 - x0, 2.5, 0.3, 0.8, "threshold"),
        *hung("north", F.six_panel(*leaf, 31.3, 79.6, 268)),
        *spun(
            [
                lid(
                    rounded(
                        leaf[0] + a,
                        leaf[0] + b,
                        leaf[1] - t,
                        leaf[1] + t,
                        (0.01,) * 4,
                        1,
                    ),
                    19.15,
                )
                for a, b, t in (
                    (0, 4.4, 0.69),
                    (4.4, 13.45, 0.34),
                    (5.9, 11.95, 0.59),
                    (13.45, 17.85, 0.69),
                    (17.85, 26.9, 0.34),
                    (19.35, 25.4, 0.59),
                    (26.9, 31.3, 0.69),
                )
            ],
            *leaf,
            268,
        ),
    ]


def furnish(main):
    lamp, glow = ceiling_light(
        next(
            f for f in main["fixtures"] if f["entity"] == "light.laundry_ceiling_light"
        )
    )
    keep = (
        machine(767.4, 1)
        + machine(799.3, -1)
        + cabinets()
        + sink()
        + towel(773, 452, 27.4)
        + rack()
        + pal(797.6, 399.4, 38.4)
        + paper_bag(805.4, 403.4, 38.4)
        + rug()
        + lamp
        + doorway()
        + hung(
            "west",
            [
                box("plate", 783.3, WEST + 0.3, 2.8, 0.4, 42.6, 47.2, "white"),
                box("socket", 783.3, WEST + 0.55, 1.35, 0.2, 43.6, 46.2, "groove"),
            ],
        )
        + hung(
            "east",
            [
                box("plate", 764, EAST - 0.3, 2.8, 0.4, 42.4, 47, "white"),
                box("rocker", 764, EAST - 0.6, 1.3, 0.35, 43.4, 46, "white"),
            ],
        )
    )
    return keep, glow, [], {}
