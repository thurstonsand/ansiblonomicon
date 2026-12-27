"""The main closet, from Thurston's scan and photos: a white wall-hung shelving system on every wall but the one to the bath, holding a tidy version of what is usually there."""

import random

from kit import *
import lights as L

TALL = 95.4
ROOM = [[513.6, 351.9, 55.4, 141.1], [569, 425.9, 67, 54.5], [569, 480.4, 43, 12.6]]
BATH = [511.65, 426, 1.95, 30]  # the closet's half of the opening
FLOORS = [*ROOM, BATH]
OPENINGS = [(BATH, 0, 80)]
EDGES = [514.6, 612.2, 374.5, 465]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
NEAR = 6
FAR_TRIANGLES = 5000
DISC, BOWL = 47, 23  # watts for the bake, matched to night photos

PALETTE.update(
    {
        "vault": PALETTE["ceiling"],
        "pier": PALETTE["wall"],
        "pier trim": PALETTE["trim"],
        "melamine": ((0.80, 0.79, 0.75), 0.45),
        "drilled": ((0.80, 0.79, 0.75), 0.45),
        "hanger": ((0.55, 0.31, 0.13), 0.5),
        "felt": ((0.29, 0.29, 0.30), 1),
        "flax": ((0.56, 0.47, 0.35), 1),
        "caster": ((0.70, 0.70, 0.69), 0.5),
        "shell": ((0.075, 0.095, 0.145), 0.4),
        "navy": ((0.016, 0.022, 0.042), 1),
        "black": ((0.018, 0.018, 0.021), 1),
        "charcoal": ((0.055, 0.055, 0.06), 1),
        "wool": ((0.27, 0.27, 0.275), 1),
        "ivory": ((0.72, 0.67, 0.57), 1),
        "cotton": ((0.78, 0.78, 0.76), 1),
        "chambray": ((0.13, 0.21, 0.33), 1),
        "sage": ((0.31, 0.37, 0.29), 1),
        "olive": ((0.10, 0.115, 0.06), 1),
        "ochre": ((0.46, 0.235, 0.035), 1),
        "wine": ((0.17, 0.02, 0.03), 1),
        "cocoa": ((0.095, 0.055, 0.037), 1),
        "camel": ((0.36, 0.235, 0.13), 1),
        "petal": ((0.60, 0.33, 0.31), 1),
        "mauve": ((0.21, 0.125, 0.14), 1),
        "lilac": ((0.43, 0.35, 0.60), 1),
        "teal": ((0.10, 0.30, 0.31), 1),
        "tan": ((0.29, 0.13, 0.05), 0.6),
        "lining": ((0.025, 0.02, 0.018), 1),
    }
)

DEEP, THICK, TOP = 14, 0.75, 85.4


def loft(name, rings, mat, smooth=True, foot=True, head=True):
    """Skin over closed rings of (x, z, y) points, all with as many points."""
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
    o.data.set_sharp_from_angle(angle=math.radians(55))
    return o


class Run:
    """Shelving on one wall. `u` runs along the wall in plan inches and `d` out from it into the room."""

    def __init__(self, along, wall, out):
        self.along, self.wall, self.out = along, wall, out

    def __call__(self, u, d, y):
        o = self.wall + self.out * d
        return (u, o, y) if self.along == "x" else (o, u, y)

    def block(self, name, u0, u1, d0, d1, y0, y1, mat, r=0):
        x, z, _ = self((u0 + u1) / 2, (d0 + d1) / 2, 0)
        w, d = u1 - u0, d1 - d0
        return box(
            name, x, z, *((w, d) if self.along == "x" else (d, w)), y0, y1, mat, r
        )

    def panel(self, u, foot, side=0):
        """An upright centred on u. `side` is the way its plain outer face looks when nothing stands against it."""
        a, b = u - THICK / 2, u + THICK / 2
        o = lambda p, q, m: self.block("panel", p, q, 0, DEEP, foot, TOP - THICK, m)
        if not side:
            return [o(a, b, "drilled")]
        return [
            o(a, u, "melamine" if side < 0 else "drilled"),
            o(u, b, "drilled" if side < 0 else "melamine"),
        ]

    def shelves(self, u0, u1, *levels):
        return [
            self.block(
                "shelf",
                u0 + THICK / 2,
                u1 - THICK / 2,
                0.1,
                DEEP - 0.1,
                y - THICK,
                y,
                "melamine",
            )
            for y in levels
        ]

    def top(self, u0, u1):
        return [self.block("top", u0, u1, 0, DEEP, TOP - THICK, TOP, "melamine")]

    def rail(self, u0, u1):
        """The strip each unit hangs from."""
        return [self.block("rail", u0 + 0.4, u1 - 0.4, 0, 0.7, 81, 82.6, "melamine")]

    def rod(self, u0, u1, y):
        return [strut("rod", self(u0, 11, y), self(u1, 11, y), 0.6, 0.6, "bronze", 8)]


GARAGE, END, ARM, LEG, WEST = (
    Run("x", 493, -1),
    Run("z", 636, -1),
    Run("x", 425.9, 1),
    Run("z", 569, -1),
    Run("x", 351.9, 1),
)


# the top shelf that runs from the bath wall round four corners to the far end
LEDGE = [
    (513.7, 351.9),
    (569, 351.9),
    (569, 425.9),
    (636, 425.9),
    (636, 480.4),
    (622, 480.4),
    (622, 439.9),
    (554.5, 439.9),
    (554.5, 425.9),
    (555, 425.9),
    (555, 365.9),
    (513.7, 365.9),
]


def shelving():
    g, e, a, l, w = GARAGE, END, ARM, LEG, WEST
    o = (
        g.panel(514.1, 8.7)
        + g.panel(538.8, 8.7)
        + g.panel(563.6, 38.7)
        + g.panel(588.3, 38.7)
        + g.panel(611.5, 38.7)
        + g.top(513.7, 611.9)
        + g.shelves(514.1, 538.8, 9.4, 21, 32.4, 43.9, 54.9, 73.3)
        + g.shelves(538.8, 563.6, 43.6)
        + g.shelves(563.6, 588.3, 43.6, 73.9)
        + g.shelves(588.3, 611.5, 43.6)
        + g.rod(588.3, 611.5, 78.6)
        + g.rod(563.6, 611.5, 40.4)
        + g.rail(538.8, 563.6)
        + g.rail(514.1, 538.8)
        + g.rail(588.3, 611.5)
    )
    o.append(plate("top", LEDGE, TOP - THICK, TOP, "melamine"))
    # the arm's far end; its first bay runs on into the corner behind the shoe shelves
    o += (
        e.panel(453.7, 42.4)
        + e.panel(480, 38.7)
        + e.shelves(426, 453.7, 54.5, 64, 74.2)
        + e.shelves(453.7, 480, 43)
        + e.rod(426, 453.7, 50.8)
        + e.rod(453.7, 480, 77.6)
        + e.rod(453.7, 480, 39.8)
        + e.rail(453.7, 480)
    )
    o += (
        a.panel(554.9, 7, -1)
        + a.panel(585, 7)
        + a.panel(609.8, 7, 1)
        + a.shelves(554.9, 585, 7.7, 18.8, 27.5, 34, 43.6, 53.6, 64, 75)
        + a.shelves(585, 609.8, 7.7, 19, 33.6, 43.6, 53.6, 64, 74.5)
        + a.rail(554.9, 585)
        + a.rail(585, 609.8)
    )
    o += (
        l.panel(377.3, 41.8)
        + l.panel(400, 7)
        + l.panel(425.4, 7)
        + l.shelves(400, 425.4, 8, 27.8, 41, 53, 58.9, 65.4, 72.2)
        + l.shelves(377.3, 400, 42.6)
        + l.rod(377.3, 400, 78.6)
        + l.rod(354, 400, 39)
        + l.rail(400, 425.4)
        + l.rail(377.3, 400)
    )
    return o + (
        w.panel(514.1, 38.7)
        + w.panel(541.2, 38.7)
        + w.shelves(514.1, 541.2, 42.5, 53, 63.4, 73.3)
        + w.shelves(541.2, 555, 42.5)
        + w.rod(541.2, 568.6, 78.6)
        + w.rod(514.1, 568.6, 39.6)
        + w.rail(514.1, 541.2)
        + w.rail(541.2, 568.6)
    )


def corner(x, z, sx, sz, top=TALL, mat="wall", trim="trim"):
    """Closes the hairline where two walls, and their baseboards, turn away from the room's corner at x, z toward (sx, sz)."""
    ring = lambda off, y: [
        (x + sx * a, z + sz * b, y)
        for a, b in ((off, off), (off, -1), (-1, -1), (-1, off))
    ]
    return [
        loft("baseboard", [ring(0.82, 0.3), ring(0.22, 5)], trim, False),
        loft("bead", [ring(0.14, 5), ring(0.14, top)], mat, False),
    ]


def pier():
    """Gives the boxed-in pipe its own finish, so it goes down with the bath wall it stands against."""
    for o in bpy.data.objects:
        if o.name in ("wall", "baseboard"):
            o.data.materials.append(
                material("pier" if o.name == "wall" else "pier trim")
            )
            for f in o.data.polygons:
                p = o.matrix_world @ f.center / IN
                if 513.8 < p.x < 519.5 and 409 < -p.y < 427:
                    f.material_index = len(o.data.materials) - 1


# how each kind hangs: length, half its breadth at chest and hem, half its thickness, whether it has sleeves
CUT = {
    "shirt": (28, 8.4, 8.8, 0.75, 21),
    "sweater": (25, 8.8, 8.6, 1.1, 21),
    "coat": (41, 9, 9.6, 1.35, 24),
    "dress": (40, 7.6, 9.8, 1, 0),
    "tee": (26, 8.2, 8.4, 0.7, 7),
    "slacks": (23, 6.6, 6.4, 0.7, 0),
}


def hanger(run, u, y):
    """Just the hook and the wooden neck; the cloth hides the rest."""
    return [
        strut(
            "hook", run(u, 11, y + 0.5), run(u, 11, y - 2.2), 0.14, 0.14, "chrome", 3
        ),
        strut("neck", run(u, 11, y - 1.7), run(u, 11, y - 4.4), 0.45, 1.5, "hanger", 4),
    ]


def garment(run, rng, u, y, kind, mat, long=1):
    """Cloth on a hanger, square to the wall, its folds deepening toward the hem."""
    length, chest, hem, fat, sleeve = CUT[kind]
    length *= long * rng.uniform(0.95, 1.05)
    head = y - 3.6
    sway, lean = rng.uniform(0, 6), rng.uniform(-0.5, 0.5)
    if kind == "slacks":
        levels = [
            (0.6, chest, 0.5),
            (1.4, chest, fat),
            (length * 0.6, hem, fat),
            (length, hem, fat),
        ]
    else:
        levels = [
            (0, 2.6, 0.55),
            (1.5, 6, 0.65),
            (3.4, 8.7, 0.7),
            (9, chest, fat),
            (length * 0.65, (chest + hem) / 2, fat * 1.05),
            (length, hem, fat * 1.1),
        ]
    rings = []
    for drop, half, thick in levels:
        ring = []
        for i in range(12):
            t = math.tau * i / 12
            c, s = math.cos(t), math.sin(t)
            d = half * math.copysign(abs(c) ** 0.7, c)
            k = drop / length
            fold = 0.5 * k * math.sin(d * 0.75 + sway) + lean * k
            ring.append(
                run(
                    u + thick * s + fold,
                    11 + d,
                    head - drop + (0.3 * math.sin(d + sway) if k == 1 else 0),
                )
            )
        rings.append(ring)
    o = [loft("cloth", rings, mat), *hanger(run, u, y)]
    if sleeve:
        arm = []
        for drop, d, r in ((2.8, 8, 1.1), (sleeve * 0.45, 9.8, 1.35), (sleeve, 9.6, 1)):
            arm.append(
                [
                    run(
                        u
                        + lean * drop / length
                        + 0.85 * r * math.sin(t) * min(1.2, fat),
                        11 + d + r * math.cos(t),
                        head - drop,
                    )
                    for t in (math.tau * i / 6 for i in range(6))
                ]
            )
        o.append(loft("sleeve", arm, mat))
    return o


def hang(run, rng, u0, u1, y, clothes, long=1):
    """Spreads (kind, color) pairs evenly along a rod."""
    step = (u1 - u0) / len(clothes)
    return [
        p
        for i, (kind, mat) in enumerate(clothes)
        for p in garment(
            run, rng, u0 + step * (i + 0.5) + rng.uniform(-0.2, 0.2), y, kind, mat, long
        )
    ]


def folded(run, rng, u, w, y, mats, d=11, each=1.5):
    """A stack of folded cloth, each piece's fold rounded toward the room."""
    o = []
    for mat in mats:
        h = each * rng.uniform(0.85, 1.15)
        a, b = u - w / 2 + rng.uniform(-0.3, 0.3), u + w / 2 + rng.uniform(-0.3, 0.3)
        front = d + 1.4 + rng.uniform(-0.4, 0.3)
        side = [
            (1, 0),
            (front - 0.5, 0),
            (front, 0.3),
            (front, 0.7),
            (front - 0.5, 1),
            (1, 0.94),
        ]
        o.append(
            loft(
                "folded",
                [[run(p, q, y + v * (h - 0.06)) for q, v in side] for p in (a, b)],
                mat,
            )
        )
        y += h
    return o


def felt_bin(run, u, w, h, y, d0=2, d1=13):
    """Grey felt, open at the top, with a slot to pull it by."""
    a, b, t = u - w / 2, u + w / 2, 0.5
    p = lambda *r: run.block("bin", *r, "felt")
    slot = [
        run(u + s * c * 1.9, d1 + 0.05, y + h - 2.4 + v)
        for s, c, v in (
            (-1, 0.8, -0.6),
            (1, 0.8, -0.6),
            (1, 1, 0),
            (1, 0.8, 0.6),
            (-1, 0.8, 0.6),
            (-1, 1, 0),
        )
    ]
    n = run.out
    return [
        p(a, b, d1 - t, d1, y, y + h),
        p(a, b, d0, d0 + t, y, y + h),
        p(a, a + t, d0 + t, d1 - t, y, y + h),
        p(b - t, b, d0 + t, d1 - t, y, y + h),
        p(a + t, b - t, d0 + t, d1 - t, y, y + 0.6),
        quad("slot", slot, (0, n, 0) if run.along == "x" else (n, 0, 0), "lining"),
    ]


def shoe(run, u, y, mat, size=10.6, high=0, toe=1):
    """One shoe, toe to the room (or to the wall for toe=-1); `high` adds a boot's shaft."""
    stations = [
        (0, 2.9, 1),
        (0.05, 3, 1.35),
        (0.34, 2.9, 1.3),
        (0.5, 2.5, 1.45),
        (0.72, 1.9, 1.75),
        (0.92, 1.5, 1.45),
        (1, 0.8, 0.7),
    ]
    D = lambda t: 7.5 + toe * (t - 0.5) * size
    arch = [
        (-0.95, 0),
        (-1, 0.35),
        (-0.72, 0.8),
        (0, 1),
        (0.72, 0.8),
        (1, 0.35),
        (0.95, 0),
    ]
    o = [
        loft(
            "shoe",
            [
                [run(u + a * w, D(t), y + b * h) for a, b in arch]
                for t, h, w in stations
            ],
            mat,
        )
    ]
    c, r = D(0.21), 0.17 * size
    ring = lambda k, h: [
        run(u + 1.15 * k * math.cos(v), c + r * k * math.sin(v), h)
        for v in (math.tau * i / 8 for i in range(8))
    ]
    if high:
        o.append(
            loft(
                "shaft",
                [ring(1.1, y + 1.5), ring(1.15, y + high * 0.6), ring(1.2, y + high)],
                mat,
                foot=False,
                head=False,
            )
        )
    face = quad(
        "collar",
        ring(0.92 if not high else 1.12, y + (high - 0.3 if high else 3.05)),
        (0, 0, 1),
        "lining",
    )
    return [*o, face]


def pairs(run, y, spots, **kw):
    return [
        p
        for u, mat, *more in spots
        for s in (-2, 2)
        for p in shoe(run, u + s, y, mat, **(more[0] if more else {}), **kw)
    ]


def hamper(x, z0, z1):
    """Two linen bags in a white frame on casters, its narrow end toward the room."""
    w, high = 11.6, 30.6
    mid = (z0 + z1) / 2
    o = [
        box("post", x + s * (w / 2 - 0.5), z, 0.9, 0.9, 2.8, high, "white")
        for s in (-1, 1)
        for z in (z0 + 0.5, z1 - 0.5)
    ]
    o += [
        box("rail", x + s * (w / 2 - 0.5), mid, 0.8, z1 - z0 - 1.6, 4, 4.9, "white")
        for s in (-1, 1)
    ]
    o += [
        box("rail", x, z, w - 1.6, 0.8, y, y + 0.9, "white")
        for z in (z0 + 0.5, z1 - 0.5)
        for y in (4, high - 1.6)
    ]
    for s in (-1, 1):
        for z in (z0 + 0.7, z1 - 0.7):
            a = x + s * (w / 2 - 0.5)
            o += [
                strut(
                    "caster",
                    (a + q, z, 1.45),
                    (a + q + 0.5, z, 1.45),
                    1.1,
                    1.1,
                    "caster",
                    12,
                )
                for q in (-0.65, 0.15)
            ] + [box("fork", a, z, 0.5, 0.8, 1.6, 2.9, "caster")]
    half, deep = w / 2 - 0.9, (z1 - z0) / 2 - 1.2

    def ring(y, k, slack):
        """The bag's outline, its long sides sagging between the seams at each end and in the middle."""
        out = []
        for side in (1, -1):
            for i in range(9):
                v = side * (1 - i / 4)
                out.append(
                    (
                        x + side * (half * k + slack * abs(math.sin(math.pi * v))),
                        mid + v * deep * (0.5 + k / 2),
                        y,
                    )
                )
        return out

    o.append(
        loft(
            "bag",
            [
                ring(4.9, 0.9, 0),
                ring(9, 1, 0.5),
                ring(18, 1, 0.55),
                ring(27, 1, 0.25),
                ring(high, 1.08, 0),
                ring(high + 0.1, 1, 0),
                ring(26, 0.94, 0.1),
                ring(6, 0.88, 0),
            ],
            "flax",
            foot=False,
        )
    )
    o.append(box("divider", x, mid, w - 2.4, 0.5, 6, high - 1, "flax"))
    # the bags hang by a loop folded over the frame at each end
    return o + [
        box("loop", x, z, w - 1.8, 1.3, high - 2.4, high + 1.2, "flax", 0.5, 1)
        for z in (z0 + 0.5, z1 - 0.5)
    ]


def suitcase(run, u, w, d0, d1, y, h, mat):
    """Hard shell lying on its side, ribbed, wheels at one end and a handle toward the room."""
    o = [run.block("case", u - w / 2, u + w / 2, d0, d1, y + 0.2, y + h, mat, 1.4)]
    o += [
        run.block(
            "rib",
            u - w / 2 + 1.6,
            u + w / 2 - 1.6,
            d1 - 0.1,
            d1 + 0.25,
            y + v,
            y + v + 1.2,
            mat,
        )
        for v in (1.8, h - 3)
    ]
    o.append(
        run.block(
            "seam",
            u - w / 2 - 0.05,
            u + w / 2 + 0.05,
            d0 + 0.6,
            d1 + 0.1,
            y + h / 2 - 0.2,
            y + h / 2 + 0.2,
            "black",
        )
    )
    o.append(
        run.block(
            "handle",
            u - 4,
            u + 4,
            d1,
            d1 + 0.9,
            y + h / 2 - 0.6,
            y + h / 2 + 0.6,
            "black",
            0.5,
        )
    )
    return o + [
        strut(
            "wheel",
            run(u - w / 2 - 1.1, d1 - 2, y + v),
            run(u - w / 2 - 1.1, d1 - 3.2, y + v),
            1,
            1,
            "black",
            10,
        )
        for v in (1.4, h - 1.4)
    ]


def carry_on(x, z):
    """Soft navy case standing on four wheels, its back to the wall."""
    o = [
        box("case", x, z, 13.6, 8.6, 2, 21, "navy", 1.3),
        box("pocket", x, z + 4.6, 10.8, 1.2, 3.4, 14, "navy", 0.5),
        box("grip", x, z, 5, 1, 21.6, 22.3, "black"),
    ] + [box("lug", x + s * 2.2, z, 0.7, 1, 20.8, 22, "black") for s in (-1, 1)]
    return o + [
        strut(
            "wheel",
            (x + s * 5 - 0.5, z + t * 3, 1.3),
            (x + s * 5 + 0.5, z + t * 3, 1.3),
            1,
            1,
            "black",
            10,
        )
        for s in (-1, 1)
        for t in (-1, 1)
    ]


def backpack(x, z):
    return [
        cushion("pack", x, z, 13, 8, 0.4, 25, "black", 0.8, "z", 4, seed=2),
        cushion("pocket", x, z + 5, 10.4, 3, 2.4, 13, "charcoal", 0.5, "z", 3, seed=5),
        *tube(
            "loop",
            [
                (x - 1.8, z - 1, 24.6),
                (x - 1.5, z - 1, 26.6),
                (x + 1.5, z - 1, 26.6),
                (x + 1.8, z - 1, 24.6),
            ],
            0.4,
            "black",
            5,
        ),
    ]


def duffel(run, u, w, y, mat, h=9, strap="black"):
    """A soft barrel along the shelf with two handles over it."""
    n = 10
    rings = []
    for t, k in (
        (-1, 0.72),
        (-0.94, 0.94),
        (-0.4, 1),
        (0.4, 1.02),
        (0.94, 0.94),
        (1, 0.72),
    ):
        rings.append(
            [
                run(
                    u + t * w / 2,
                    7 + 4.8 * k * math.copysign(abs(math.cos(v)) ** 0.7, math.cos(v)),
                    y
                    + h
                    / 2
                    * (1 + k * math.copysign(abs(math.sin(v)) ** 0.7, math.sin(v)))
                    - (1 - k) * h * 0.4,
                )
                for v in (math.tau * (i + 0.5) / n for i in range(n))
            ]
        )
    o = [loft("duffel", rings, mat)]
    for d in (4.6, 9.4):
        path = [(-0.22, 0.8), (-0.18, 1.16), (0, 1.3), (0.18, 1.16), (0.22, 0.8)]
        o += tube(
            "strap", [run(u + a * w, d, y + b * h) for a, b in path], 0.4, strap, 5
        )
    return o + [
        run.block(
            "band",
            u + s * w * 0.22 - 0.6,
            u + s * w * 0.22 + 0.6,
            11.7,
            12.1,
            y + 0.6,
            y + h * 0.82,
            strap,
        )
        for s in (-1, 1)
    ]


def handbag(run, u, w, h, y, mat):
    a = [
        run(u - w * 0.3, 9, y + h - 0.2),
        run(u - w * 0.24, 9, y + h + 2.4),
        run(u + w * 0.24, 9, y + h + 2.4),
        run(u + w * 0.3, 9, y + h - 0.2),
    ]
    return [
        loft(
            "bag",
            [
                [
                    run(u + s * w / 2 * k, 9 + t * 2.2 * k, y + v)
                    for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                ]
                for v, k in ((0, 1), (h * 0.6, 0.96), (h, 0.8))
            ],
            mat,
        ),
        *tube("strap", a, 0.3, mat, 5),
    ]


def filled():
    rng = random.Random(12)
    g, e, a, l, w = GARAGE, END, ARM, LEG, WEST
    of = lambda kind, *mats: [(kind, m) for m in mats]
    # hanging clothes, a rod at a time
    o = hang(
        e,
        rng,
        455,
        473,
        77.6,
        of("sweater", "ivory", "cotton", "ivory")
        + of("shirt", "cotton", "navy", "wine", "chambray", "sage", "mauve"),
    )
    o += hang(
        e,
        rng,
        455,
        470,
        39.8,
        of("slacks", "charcoal", "navy", "wool", "sage", "navy", "wine", "charcoal"),
        1.15,
    )
    o += hang(
        e, rng, 441, 452.5, 50.8, of("coat", "camel", "wool", "camel", "charcoal")
    )
    o += hang(
        g,
        rng,
        589.5,
        610,
        78.6,
        of("sweater", "wool", "cocoa")
        + of("shirt", "petal", "chambray", "olive", "cotton")
        + of("sweater", "ochre", "cocoa", "ochre"),
    )
    o += hang(
        g,
        rng,
        572,
        609,
        40.4,
        of("sweater", "ivory", "ivory")
        + of(
            "coat",
            "olive",
            "cotton",
            "petal",
            "mauve",
            "ochre",
            "sage",
            "wool",
            "mauve",
            "charcoal",
        ),
        0.82,
    )
    o += hang(
        l,
        rng,
        378.8,
        398.6,
        78.6,
        of(
            "shirt",
            "charcoal",
            "black",
            "cocoa",
            "wool",
            "cotton",
            "charcoal",
            "navy",
            "black",
        ),
    )
    o += hang(
        l,
        rng,
        369,
        398.4,
        39,
        of(
            "slacks",
            "navy",
            "black",
            "charcoal",
            "cocoa",
            "wool",
            "wool",
            "charcoal",
            "navy",
            "black",
            "charcoal",
            "cocoa",
        ),
        1.3,
    )
    o += hang(
        w,
        rng,
        542.4,
        554,
        78.6,
        of("shirt", "sage", "chambray", "navy", "charcoal", "navy"),
    )
    # the tower by the bath: linens
    o += felt_bin(g, 521, 11, 7.6, 73.3) + folded(
        g, rng, 532.6, 9, 73.3, ("wool", "wool", "cotton")
    )
    o += folded(
        g, rng, 520.8, 11, 54.9, ("camel", "petal", "petal", "camel"), each=2
    ) + folded(g, rng, 532.2, 9.6, 54.9, ("cotton", "cotton", "petal"))
    o += folded(g, rng, 520.8, 10.6, 43.9, ("cotton",) * 5, each=1.2) + folded(
        g, rng, 532.2, 9.6, 43.9, ("teal", "camel", "teal"), each=1.2
    )
    o += folded(
        g, rng, 520.8, 11, 32.4, ("cotton", "teal", "teal", "teal"), each=2
    ) + folded(g, rng, 532.4, 10.4, 32.4, ("charcoal",) * 4, each=2)
    o += felt_bin(g, 520.6, 11, 8.4, 21) + felt_bin(g, 532.4, 11, 8.4, 21)
    o += felt_bin(g, 526.4, 15, 9, 9.4)
    o += duffel(g, 551.6, 17, 43.6, "lilac", 8.6, "lilac")
    o += folded(g, rng, 570.6, 10, 73.9, ("wool", "charcoal", "navy")) + felt_bin(
        g, 581.4, 11, 8, 73.9
    )
    o += folded(g, rng, 571, 11, 43.6, ("sage", "ivory", "wool")) + folded(
        g, rng, 581.6, 7.6, 43.6, ("navy", "chambray")
    )
    # along the top
    o += suitcase(e, 459, 21, 1, 17, TOP, 9.6, "shell")
    o += folded(e, rng, 474.4, 10, TOP, ("petal", "ivory", "petal"), each=2)
    o += felt_bin(l, 384, 13, 7.4, TOP) + felt_bin(l, 398, 13, 7.4, TOP)
    o += folded(
        w, rng, 524, 14, TOP, ("charcoal", "olive", "charcoal"), each=2
    ) + folded(w, rng, 541, 13, TOP, ("olive", "navy"), each=2.2)
    o += [
        cushion("blanket", u, 432.6, 20, 11.6, TOP, TOP + h, m, 0.5, cuts=4, seed=u)
        for u, h, m in ((566, 5.4, "ivory"), (592, 4.6, "cotton"))
    ]
    # bags in the far corner
    o += handbag(e, 444.4, 7, 5.6, 74.2, "ivory") + handbag(
        e, 450.4, 4.6, 5, 74.2, "ivory"
    )
    o += (
        handbag(e, 443.6, 5, 4.8, 64, "olive")
        + handbag(e, 449.6, 5.6, 5, 64, "tan")
        + duffel(e, 446.6, 11, 54.5, "navy", 6)
    )
    # bins over shoes, then sweaters over boots
    o += folded(a, rng, 562, 11, 75, ("camel", "ivory", "wool")) + felt_bin(
        a, 577, 12, 7, 75
    )
    for y, big, small in ((64, 8, 5), (53.6, 8.4, 5), (43.6, 7.8, 5)):
        o += felt_bin(a, 563, 9, small, y) + felt_bin(a, 576.6, 11, big, y)
    o += felt_bin(a, 563, 9, 5, 34) + felt_bin(a, 576.6, 11, 7.4, 34)
    o += pairs(a, 27.5, ((560, "tan"), (570, "black"), (579.6, "wine")))
    o += pairs(a, 18.8, ((560, "tan"), (570, "mauve"), (579.6, "camel")))
    o += pairs(a, 7.7, ((560, "camel"), (570, "cotton"), (579.6, "navy")))
    o += folded(a, rng, 591.6, 9.6, 74.5, ("ochre", "ivory", "camel")) + folded(
        a, rng, 603, 10, 74.5, ("wool", "ivory")
    )
    o += folded(a, rng, 591.6, 9.6, 64, ("sage", "petal", "sage")) + folded(
        a, rng, 603, 10, 64, ("coral", "olive", "olive"), each=1.8
    )
    o += folded(a, rng, 591.6, 9.6, 53.6, ("cocoa", "charcoal", "cocoa")) + folded(
        a, rng, 603, 10, 53.6, ("coral", "petal", "mauve")
    )
    o += folded(a, rng, 591.6, 9.6, 43.6, ("cotton", "navy", "wool")) + folded(
        a, rng, 603, 10, 43.6, ("chambray", "ivory")
    )
    o += folded(
        a, rng, 591.6, 9.6, 33.6, ("chambray", "navy", "chambray", "navy")
    ) + folded(a, rng, 603, 10, 33.6, ("camel", "petal", "camel"))
    boot = lambda h: {"high": h}
    o += pairs(a, 19, ((592, "tan", boot(9)), (603, "cocoa", boot(7))))
    o += pairs(a, 7.7, ((592, "black", boot(8)), (603, "charcoal")))
    # his shelves, and what stands under the far wall
    o += felt_bin(l, 412.6, 15, 6.6, 72.2) + folded(
        l, rng, 407, 10, 65.4, ("olive", "wine", "charcoal"), each=1.3
    )
    o += folded(l, rng, 418.4, 9.6, 58.9, ("ochre", "charcoal", "navy")) + folded(
        l, rng, 407, 10, 53, ("cotton", "wool")
    )
    o += folded(l, rng, 407, 10.4, 41, ("navy", "wool", "navy", "charcoal")) + folded(
        l, rng, 418.6, 10, 41, ("olive", "charcoal", "black")
    )
    o += folded(l, rng, 407, 10.4, 27.8, ("ochre", "camel", "wool", "ivory")) + folded(
        l, rng, 418.6, 10, 27.8, ("ochre", "olive", "charcoal")
    )
    o += pairs(l, 8, ((407, "black"), (418, "wine")))
    o += folded(w, rng, 521.2, 11, 73.3, ("chambray", "charcoal", "navy")) + folded(
        w, rng, 533.6, 11, 73.3, ("black", "wool", "charcoal")
    )
    o += felt_bin(w, 521.4, 11, 7, 63.4) + folded(
        w, rng, 533.8, 11, 53, ("charcoal", "black")
    )
    o += duffel(w, 532, 16, 42.5, "olive", 8.4)
    o += pairs(w, 42.5, ((519, "camel"),))
    return o + backpack(523, 357.6) + carry_on(538.6, 358)


def furnish(main):
    pier()
    flat, bowl = [f for f in main["fixtures"] if f["room"] == "main_floor_w_i_c"]
    lit = [L.disc(flat, TALL, DISC), L.dome(bowl, TALL, BOWL)]
    # their whites differ, so each is its own zone, the one that hangs lower first
    e = flat["entity"]
    panel, *bulbs = L.lamps[e]
    L.zones[e] = [bulbs, [panel]]
    x, z, w, d = BATH
    keep = [
        quad(
            "head",
            [(x, z, 80), (x + w, z, 80), (x + w, z + d, 80), (x, z + d, 80)],
            (0, 0, -1),
            "wall",
        ),
        *corner(518, 410, 1, -1, TALL, "pier", "pier trim"),
        *corner(518, 426, 1, 1, TALL, "pier", "pier trim"),
        *corner(513.6, 456, 1, -1, 80),
        *corner(612, 480.4, -1, -1),
        *shelving(),
        *filled(),
        *hamper(546.2, 465.6, 490.8),
        *hamper(558.8, 465.6, 490.8),
    ]
    keep += [
        quad(
            "ceiling",
            [
                (x, z, TALL - 0.1),
                (x + w, z, TALL - 0.1),
                (x + w, z + d, TALL - 0.1),
                (x, z + d, TALL - 0.1),
            ],
            (0, 0, -1),
            "vault",
        )
        for x, z, w, d in ROOM
    ]
    for parts, _ in lit:
        keep += parts
    return keep, [g for _, glow in lit for g in glow], [], {}
