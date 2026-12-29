"""The kitchen and its pantry, from Thurston's scans and photos: a U of putty cabinets under veined stone, a wall of glass that runs on up into the ceiling, and Chance's bowls beside it.

LAMPS says where each light is, and each is built by a function of its own that keeps what glows apart from what holds it. The ceiling panel and the pendants shine; the chandelier and the sink light are modeled unlit."""

import random

from breakfast_nook import rounded, spin
import furniture as F
import lights as L
from foyer import casing, sheet, switches
from kit import *
from laundry import hung
from main_bath import cloth
from thurston_office import slab as leaning

TALL = (
    121.5  # the peak of the well by the glass; everywhere else the ceiling is at FLAT
)
FLAT = 94.5
WEST, EAST, NORTH = 375.2, 632.6, 969
HALL = 750.4  # the passage's far end, where the foyer begins
ROOM = [
    [817.6, WEST, 151.4, 94],
    [HALL, 468.6, 218.6, 40.3],
    [790.5, 508.9, 178.5, 123.7],
    [HALL, 513.1, 36.2, 22.5],
]
LIVING, DECK, LAUNDRY, NOOK, PANTRY = (
    [829.3, 373.2, 85.4, 2],
    [931.9, 371.3, 31, 3.9],
    [
        778.2,
        468.55,
        31.6,
        0.05,
    ],  # its jambs go down with its wall, so trim() draws all of them
    [817.6, 632.6, 31.9, 1.9],
    [755.8, 508.9, 24.6, 4.2],
)
GLAZED, SINK = [NORTH, 388.8, 6.5, 87.2], [NORTH, 540, 6.5, 47]
OPENINGS = [
    (LIVING, 0, 81.5),
    (DECK, 0, 80.6),
    (LAUNDRY, 0, 80),
    (NOOK, 0, 80.4),
    (PANTRY, 0, 80),
    (GLAZED, 9.6, 999),
    (SINK, 45.2, 78.5),
]
FLOORS = [
    [829.3, 373, 85.4, 2.2],
    [817.6, WEST, 151.4, 93.4],
    [HALL, 468.6, 218.6, 40.3],
    [790.5, 508.9, 178.5, 123.7],
    [HALL, 513.1, 36.2, 22.5],
    [778.2, 466.6, 31.6, 2],
    NOOK,
    PANTRY,
    [931.9, 372, 31, 3.2],
]
# the backs of the counters and the face of the tile: what stands in front of them stays when a wall goes down
EDGES = [751.2, 968.05, 376.1, 631.65]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
CROWN = 0
SKIRT = 0.3
A, PEAK, B = (913.5, FLAT), (937.2, TALL), (969.3, 94.6)  # the well's ceiling, along x
WELL_EAST = 491.2
LIP = 943.5  # where along x its glass begins
PANES = ((388.8, 430.6), (435.3, 476))
BENDS = ((A[0], PEAK[0]), (WELL_EAST,))

# every light in the room, as (x, z, height of what glows)
LAMPS = {
    "chandelier": (904.5, 433.5, 74),
    "pendants": ((879.7, 510, 69), (934.7, 509.3, 69)),
    "ceiling panel": (893.5, 561.5, 93.2),
    "sink light": (963.2, 563.3, 81.8),
}

PALETTE.update(
    {
        "vault": ((0.80, 0.77, 0.72), 0.9),
        "aloft": PALETTE["wall"],
        "canted": ((0.80, 0.77, 0.72), 0.9),
        "joinery": ((0.72, 0.60, 0.445), 0.5),
        "joinery line": ((0.35, 0.28, 0.19), 0.6),
        "joinery dark": ((0.045, 0.04, 0.034), 0.9),
        "brownstone": ((0.74, 0.69, 0.60), 0.25),
        "zellige": ((0.80, 0.70, 0.58), 0.25),
        "oak slat": ((0.62, 0.39, 0.19), 0.6),
        "honey": ((0.46, 0.30, 0.13), 0.35),
        "steel": ((0.43, 0.385, 0.33), 0.35),
        "dim steel": ((0.25, 0.225, 0.195), 0.35),
        "polished": ((0.56, 0.52, 0.465), 0.2),
        "black glass": ((0.012, 0.012, 0.014), 0.1),
        "cast iron": ((0.018, 0.018, 0.02), 0.6),
        "matte black": ((0.017, 0.017, 0.019), 0.6),
        "jade": ((0.15, 0.22, 0.10), 0.2),
        "opal": ((0.80, 0.79, 0.75), 0.4),
        "globe": ((0.95, 0.93, 0.88), 0.1),
        "nickel": ((0.24, 0.225, 0.205), 0.4),
        "navy": ((0.018, 0.022, 0.034), 1),
        "navy frame": ((0.03, 0.032, 0.036), 0.5),
        "shell pink": ((0.60, 0.44, 0.40), 1),
        "pink frame": ((0.58, 0.38, 0.33), 0.5),
        "ochre": ((0.53, 0.33, 0.025), 1),
        "ochre frame": ((0.56, 0.38, 0.05), 0.5),
        "slate blue": ((0.25, 0.255, 0.285), 1),
        "slate frame": ((0.33, 0.33, 0.34), 0.5),
        "maroon": ((0.11, 0.026, 0.028), 1),
        "sky": ((0.10, 0.215, 0.33), 1),
        "royal": ((0.032, 0.09, 0.24), 1),
        "bowl red": ((0.42, 0.025, 0.025), 0.4),
        "bowl coral": ((0.62, 0.17, 0.13), 0.4),
        "lime": ((0.55, 0.65, 0.26), 0.5),
        "plastic": ((0.74, 0.74, 0.72), 0.5),
        "plastic line": ((0.56, 0.56, 0.55), 0.6),
        "cobalt": ((0.015, 0.045, 0.22), 0.4),
        "glaze": ((0.80, 0.77, 0.69), 0.4),
        "lip pink": ((0.55, 0.22, 0.17), 0.5),
        "acacia": ((0.24, 0.115, 0.05), 0.6),
        "ice": ((0.44, 0.60, 0.67), 0.5),
        "sage": ((0.24, 0.32, 0.20), 1),
        "apricot": ((0.70, 0.33, 0.12), 1),
        "indigo": ((0.12, 0.17, 0.30), 1),
        "waffle": ((0.76, 0.74, 0.68), 1),
        "tangerine": ((0.80, 0.24, 0.025), 0.6),
        "pomegranate": ((0.34, 0.025, 0.03), 0.4),
        "banana": ((0.74, 0.48, 0.05), 0.6),
        "garnet": ((0.42, 0.035, 0.03), 0.5),
        "teal": ((0.02, 0.20, 0.24), 0.5),
        "rose gold": ((0.42, 0.22, 0.15), 0.35),
        "ember": ((0.75, 0.10, 0.02), 0.5),
        "screen": ((0.02, 0.022, 0.026), 0.1),
        "bottle": ((0.018, 0.04, 0.02), 0.3),
        "basket": ((0.075, 0.075, 0.08), 0.7),
        "tin": ((0.40, 0.395, 0.38), 0.4),
        "wire": ((0.74, 0.74, 0.71), 0.5),
    }
)


def rise(x):
    """The well's ceiling at x."""
    a, b = (A, PEAK) if x < PEAK[0] else (PEAK, B)
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def top(x, z):
    return max(FLAT, rise(x)) if x > A[0] and z < WELL_EAST else FLAT


def solid(name, outline, z0, z1, mat):
    """An upright outline of (x, y) points given depth from z0 to z1."""
    bm = bmesh.new()
    near, far = ([bm.verts.new(at(x, z, y)) for x, y in outline] for z in (z0, z1))
    for i in range(len(outline)):
        k = (i + 1) % len(outline)
        bm.faces.new((near[i], near[k], far[k], far[i]))
    bm.faces.new(near)
    bm.faces.new(far)
    return finish(bm, name, mat)


# ---- the ceiling, and the glass wall that climbs into it
def ceiling():
    """The flat ceiling, the well's two slopes round their glass, and the face at its far end. Only someone standing under them sees any of it."""
    y = FLAT - 0.12
    o = [
        quad(
            "ceiling",
            [(a, c, y), (b, c, y), (b, d, y), (a, d, y)],
            (0, 0, -1),
            "vault",
        )
        for a, b, c, d in (
            (817.6, A[0] + 0.2, WEST, 468.6),
            (HALL, A[0], 468.6, 508.9),
            (A[0], NORTH, WELL_EAST - 0.2, 508.9),
            (790.5, NORTH, 508.9, EAST),
            (HALL, 786.6, 513.1, 535.6),
        )
    ]
    lip = (LIP, rise(LIP))
    slope = lambda p, q, z0, z1: quad(
        "slope",
        [(p[0], z0, p[1]), (q[0], z0, q[1]), (q[0], z1, q[1]), (p[0], z1, p[1])],
        (p[1] - q[1], 0, -abs(q[0] - p[0])),
        "canted",
    )
    o += [slope(A, PEAK, WEST, WELL_EAST), slope(PEAK, lip, WEST, WELL_EAST)]
    edges = (WEST, PANES[0][0] - 0.3, PANES[1][1] + 0.3, WELL_EAST)
    # the frame of the glass covers the strip between the panes
    o += [slope(lip, B, *edges[i : i + 2]) for i in (0, 2)]
    o.append(
        sheet(
            "far end",
            lambda x, y: (x, WELL_EAST - 0.12, y),
            [[(A[0], FLAT - 0.2), A, PEAK, B, (B[0], FLAT - 0.2)]],
            (0, -1, 0),
            "aloft",
        )
    )
    # the header over the living room's opening, all the way through
    o.append(
        quad(
            "soffit",
            [
                (829.3, 371.3, 81.5),
                (914.7, 371.3, 81.5),
                (914.7, WEST, 81.5),
                (829.3, WEST, 81.5),
            ],
            (0, 0, -1),
            "wall",
        )
    )
    return o


def glass_wall():
    """Two fixed lights 41 inches wide, sill to ceiling and on up the slope, in one white frame."""
    deep = 6.2
    lean = (B[1] - PEAK[1]) / (B[0] - PEAK[0])
    out = (-lean / math.hypot(1, lean), 1 / math.hypot(1, lean))
    c = lambda x, d: (x + out[0] * d, rise(x) + out[1] * d)
    foot = 968.3
    o = []
    for z0, z1 in (
        (PANES[0][0] - 0.2, PANES[0][0] + 1.3),
        (PANES[0][1], PANES[1][0]),
        (PANES[1][1] - 1.3, PANES[1][1] + 0.2),
    ):
        o.append(
            solid(
                "frame",
                [
                    (foot, 9.6),
                    (foot, rise(foot)),
                    c(LIP, 0),
                    c(LIP, deep),
                    (foot + deep, rise(foot) + out[1] * deep - 2.4),
                    (foot + deep, 9.6),
                ],
                z0,
                z1,
                "trim",
            )
        )
    for z0, z1 in PANES:
        m, w = (z0 + z1) / 2, z1 - z0
        o += [
            # the bar where the upright glass meets the sloped, and what holds the glass at each end
            box("transom", 973.4, m, 1.2, w, 95, 96.8, "trim"),
            box("bead", 973.4, m, 1.4, w, 9.6, 10.6, "trim"),
            solid(
                "head",
                [c(LIP, 0), c(LIP + 0.9, 0), c(LIP + 0.9, deep), c(LIP, deep)],
                z0,
                z1,
                "trim",
            ),
        ]
    # what the ceiling hides of the frame, colored like everything else that is cut away
    z0, z1 = PANES[0][0] - 0.2, PANES[1][1] + 0.2
    lid = lambda p, q, a, b: quad(
        "lid",
        [(p[0], a, p[1]), (q[0], a, q[1]), (q[0], b, q[1]), (p[0], b, p[1])],
        (p[1] - q[1], 0, abs(q[0] - p[0])),
        "cut",
    )
    o += [
        quad(
            "lid",
            [
                (x, z, y)
                for (x, y), z in (
                    (c(LIP - 0.1, 0), z0),
                    (c(LIP - 0.1, deep), z0),
                    (c(LIP - 0.1, deep), z1),
                    (c(LIP - 0.1, 0), z1),
                )
            ],
            (-1, 0, 0.5),
            "cut",
        ),
        lid(c(LIP - 0.1, deep + 0.1), c(LIP + 1, deep + 0.1), z0, z1),
        *(
            lid(
                c(LIP, deep + 0.1),
                (foot + deep, rise(foot) + out[1] * deep - 2.3),
                a,
                b,
            )
            for a, b in ((z0, z0 + 1.5), (PANES[0][1], PANES[1][0]), (z1 - 1.5, z1))
        ),
    ]
    end = (foot + deep, rise(foot) + out[1] * deep - 2.4)
    o += [
        quad(
            "lid",
            [
                (x, z, y)
                for x, y in (
                    c(LIP, 0.3),
                    c(LIP, deep),
                    end,
                    (foot + deep, rise(foot + deep) + 0.4),
                )
            ],
            (0, way, 0),
            "cut",
        )
        for z, way in ((z0 - 0.1, -1), (z1 + 0.1, 1))
    ]
    m = (PANES[0][0] + PANES[1][1]) / 2
    o += [
        box("sill", 969.9, m, 9.4, 91.6, 8.5, 9.65, "trim"),
        box("apron", 968.3, m, 1.4, 89, 5.4, 8.5, "trim"),
    ]
    return hung("north", o)


def deck_door():
    """White, with one long light; its knob is at the living room's side."""
    x0, w, h = DECK[0], DECK[2], 80.6
    z = WEST - 1.4
    a, b = x0 + 0.5, x0 + w - 0.5
    piece = lambda n, p, q, y0, y1, d=1.6, m="trim": box(
        n, (p + q) / 2, z, q - p, d, y0, y1, m
    )
    light = (a + 4.6, b - 4.6, 11.2, 75)
    o = casing("x", x0, x0 + w, WEST, 1, h, 2.9)
    o += [
        piece("stile", a, light[0], 0.9, h - 0.4),
        piece("stile", light[1], b, 0.9, h - 0.4),
        piece("rail", light[0], light[1], 0.9, light[2]),
        piece("rail", light[0], light[1], light[3], h - 0.4),
        box("threshold", x0 + w / 2, 373, w, 3.4, 0.3, 0.9, "steel"),
        spin(
            "knob",
            (a + 2.3, z + 0.8, 36),
            (0, 1, 0),
            [
                (1.2, 0),
                (1.2, 0.3),
                (0.5, 0.5),
                (0.55, 1.3),
                (1.1, 1.7),
                (1.1, 2.4),
                (0.05, 2.8),
            ],
            "metal",
            14,
        ),
    ]
    # the molding round the light
    for p, q, y0, y1 in (
        (light[0], light[0] + 0.7, light[2], light[3]),
        (light[1] - 0.7, light[1], light[2], light[3]),
        (light[0], light[1], light[2], light[2] + 0.7),
        (light[0], light[1], light[3] - 0.7, light[3]),
    ):
        o.append(piece("bead", p, q, y0, y1, 2.2))
    o += [
        box("hinge", b + 0.2, WEST - 0.2, 0.7, 0.9, y, y + 3.6, "metal")
        for y in (10, 42, 68)
    ]
    return hung("west", o)


def sink_window():
    """Two double-hung sashes side by side over the sink."""
    z0, z1, y0, y1 = 540, 587, 45.2, 78.5
    mid = (z0 + z1) / 2
    x = NORTH
    o = []
    for near, far, t in ((0, 1.9, 0.9), (1.9, 3.8, 1.5)):
        o += [
            box("casing", x - t / 2, z, t, far - near, y0 - far, y1 + far, "trim")
            for z in (z0 - (near + far) / 2, z1 + (near + far) / 2)
        ]
        o += [
            box("casing", x - t / 2, mid, t, z1 - z0 + 2 * near, a, b, "trim")
            for a, b in ((y0 - far, y0 - near), (y1 + near, y1 + far))
        ]
    o.append(box("mullion", x + 1.4, mid, 4.4, 4.4, y0, y1, "trim"))
    for a, b in ((z0, mid - 2.2), (mid + 2.2, z1)):
        for lo, hi, d in ((y0, 62.4, 971.8), (61.2, y1, 973.4)):
            o += [
                box("stile", d, z, 1.3, 1.7, lo, hi, "trim")
                for z in (a + 0.85, b - 0.85)
            ] + [
                box("rail", d, (a + b) / 2, 1.3, b - a - 3.4, p, q, "trim")
                for p, q in ((lo, lo + 1.8), (hi - 1.3, hi))
            ]
        o.append(box("lock", 970.8, (a + b) / 2, 0.9, 2.2, 62.4, 63, "metal"))
    return hung("north", o)


# ---- cabinets. A run says how far along it, out from its face and up lands on the plan.
class Run:
    def __init__(self, face, way, back, wall=None):
        self.face, self.way, self.back, self.wall = face, way, back, wall

    def at(self, u, out, y):
        n = (
            self.face + self.way[0] * out
            if self.way[0]
            else self.face + self.way[1] * out
        )
        return (n, u, y) if self.way[0] else (u, n, y)

    def box(self, name, u0, u1, out0, out1, y0, y1, mat, r=0):
        x, z, _ = self.at((u0 + u1) / 2, (out0 + out1) / 2, 0)
        w, d = u1 - u0, out1 - out0
        return box(name, x, z, *((d, w) if self.way[0] else (w, d)), y0, y1, mat, r)

    def flat(self, name, u0, u1, out, y0, y1, mat):
        return quad(
            name,
            [self.at(u, out, y) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))],
            (*self.way, 0),
            mat,
        )

    def spin(self, name, u, out, y, profile, mat, sides=14):
        return spin(name, self.at(u, out, y), (*self.way, 0), profile, mat, sides)

    def tube(self, name, path, r, mat, sides=8):
        return tube(name, [self.at(*p) for p in path], r, mat, sides)


SOUTH_RUN = Run(814.4, (1, 0), 790.5)
NORTH_RUN = Run(945, (-1, 0), NORTH)
EAST_RUN = Run(608.4, (0, -1), EAST)
BAR = Run(522.8, (0, 1), 498.6)
SOUTH_HIGH = Run(802.5, (1, 0), 790.5, "south")
NORTH_HIGH = Run(956.8, (-1, 0), NORTH, "north")
EAST_HIGH = Run(620.3, (0, -1), EAST, "east")
FRIDGE_HIGH = Run(618.7, (0, -1), EAST, "east")


def front(run, u0, u1, y0, y1, frame=2.3):
    """A shaker door or drawer. Frame, shadow line and panel lie in one plane, since a step between them would be thinner than a light map texel."""
    out, line = 0.81, 0.16
    o = [run.box("door", u0, u1, 0.02, 0.75, y0, y1, "joinery")]
    for inset, wide, mat in ((0, frame, "joinery"), (frame, line, "joinery line")):
        a, b, p, q = u0 + inset, u1 - inset, y0 + inset, y1 - inset
        o += [
            run.flat("door", a, a + wide, out, p, q, mat),
            run.flat("door", b - wide, b, out, p, q, mat),
            run.flat("door", a + wide, b - wide, out, p, p + wide, mat),
            run.flat("door", a + wide, b - wide, out, q - wide, q, mat),
        ]
    m = frame + line
    return [*o, run.flat("door", u0 + m, u1 - m, out, y0 + m, y1 - m, "joinery")]


def outlined(run, a, b, p, q, wide=0.18):
    """The shadow line of a sunk panel on a cabinet's side."""
    return [
        run.flat("panel", u0, u1, 0.05, y0, y1, "joinery line")
        for u0, u1, y0, y1 in (
            (a, a + wide, p, q),
            (b - wide, b, p, q),
            (a + wide, b - wide, p, p + wide),
            (a + wide, b - wide, q - wide, q),
        )
    ]


def knob(run, u, y):
    return run.spin(
        "knob",
        u,
        0.8,
        y,
        [(0.26, 0), (0.26, 0.6), (0.6, 0.66), (0.62, 1.05), (0.05, 1.1)],
        "honey",
        12,
    )


def pull(run, u, y, long=6.2):
    """A brass bar on two posts: its grip is knurled in diamonds, between grooved collars and plain ends."""
    n, pitch, deep = 16, 0.12, 0.05
    half = 0.31 * long
    rows = 2 * round(half / pitch)
    ends = [
        (0.05, 0),
        (0.29, 0),
        (0.32, 0.04),
        (0.32, 0.13 * long),
        (0.25, 0.135 * long),
        (0.25, 0.145 * long),
        (0.31, 0.15 * long),
        (0.31, 0.17 * long),
        (0.25, 0.175 * long),
        (0.25, 0.185 * long),
    ]
    bm = bmesh.new()

    def ring(t, radii):
        k = len(radii)
        return [
            bm.verts.new(
                at(
                    *run.at(
                        u + t,
                        2 + r * math.cos(math.tau * i / k),
                        y + r * math.sin(math.tau * i / k),
                    )
                )
            )
            for i, r in enumerate(radii)
        ]

    # each diamond is a point ringed by the grooves that cross either side of it
    grip = [
        ring(
            2 * half * j / rows - half,
            [0.3 if 0 < j < rows and (i + j) % 2 else 0.3 - deep for i in range(2 * n)],
        )
        for j in range(rows + 1)
    ]
    cut = []
    for j, (a, b) in enumerate(zip(grip, grip[1:])):
        for i in range(2 * n):
            k = (i + 1) % (2 * n)
            # split along the groove, never across a point
            cut += (
                [(a[i], a[k], b[i]), (a[k], b[k], b[i])]
                if (i + j) % 2
                else [(a[i], a[k], b[k]), (a[i], b[k], b[i])]
            )
    facets = [bm.faces.new(f) for f in cut]
    for s, edge in ((-1, grip[0]), (1, grip[-1])):
        rings = [ring(s * (long / 2 - d), [r] * (2 * n)) for r, d in ends] + [edge]
        bm.faces.new(rings[0])
        for a, b in zip(rings, rings[1:]):
            for i in range(2 * n):
                k = (i + 1) % (2 * n)
                bm.faces.new((a[i], a[k], b[k], b[i]))
    knurled = len(facets)
    bar = finish(bm, "pull", "honey", True)
    for f in bar.data.polygons[:knurled]:
        f.use_smooth = False
    bar.data.set_sharp_from_angle(angle=math.radians(35))
    foot = [
        (0.32, 0),
        (0.32, 0.2),
        (0.25, 0.24),
        (0.25, 0.3),
        (0.21, 0.32),
        (0.21, 1.2),
    ]
    return [bar] + [
        run.spin("post", u + s * 0.4 * long, 0.8, y, foot, "honey", 20) for s in (-1, 1)
    ]


def cap(run, u0, u1, deep, wall=None):
    """What a cabinet that reaches the ceiling shows where it is cut away with it."""
    y = FLAT + 0.08
    o = [
        quad(
            "cap",
            [
                run.at(u0, 0, y),
                run.at(u1, 0, y),
                run.at(u1, -deep, y),
                run.at(u0, -deep, y),
            ],
            (0, 0, 1),
            "cut",
        )
    ]
    return hung(wall, o) if wall else o


def base(run, u0, u1, units, ends=(0, 0), sunk=None, vent=None):
    """Floor cabinets under a counter: the carcass, its foot molding, and for each unit (from, to, doors, drawer) its fronts. A drawer of None is a blank panel, as over a sink, whose bowl hangs in the stretch `sunk`. The foot is left open along `vent` for a floor register."""
    deep = abs(run.back - run.face)
    foot = (u0 - ends[0] * 0.5, u1 + ends[1] * 0.5)
    o = [
        *(
            run.box("carcass", a, b, 0.1 - deep, 0, 0.3, y, "joinery")
            for a, b, y in (
                [(u0, sunk[0], 34.7), (*sunk, 26), (sunk[1], u1, 34.7)]
                if sunk
                else [(u0, u1, 34.7)]
            )
        ),
        *(
            run.box("foot", a, b, 0, 0.55, 0.3, 3.1, "joinery")
            for a, b in ([(foot[0], vent[0]), (vent[1], foot[1])] if vent else [foot])
        ),
    ]
    for a, b, doors, drawer in units:
        o += front(run, a, b, 28.1, 33.5, 1.7)
        if drawer:
            o += pull(run, (a + b) / 2, 30.8, 6.2 if b - a > 12 else 5)
        if doors == 0:  # a stack of drawers
            for lo, hi in ((16.4, 27), (4.3, 15.3)):
                o += front(run, a, b, lo, hi, 2.3) + pull(
                    run, (a + b) / 2, (lo + hi) / 2
                )
        elif doors == 2:
            m = (a + b) / 2
            for p, q, k in ((a, m - 0.15, m - 1.4), (m + 0.15, b, m + 1.4)):
                o += [*front(run, p, q, 4.3, 27), knob(run, k, 25.2)]
        else:
            o += [
                *front(run, a, b, 4.3, 27),
                knob(run, b - 1.3 if doors > 0 else a + 1.3, 25.2),
            ]
    return o


def high(run, u0, u1, y0, doors, foot=None):
    """Wall cabinets, which go down with their wall. Each door is (from, to, where its knob is)."""
    deep = abs(run.back - run.face)
    foot = foot or y0 + 1.4
    o = [
        run.box("carcass", u0, u1, 0.15 - deep, 0, y0 + 1.6, FLAT, "joinery"),
        run.box("rail", u0, u1, -0.9, 0, y0, y0 + 1.6, "joinery"),
    ]
    for a, b, k in doors:
        o += front(run, a, b, foot, 91.2)
        if k is not None:
            o.append(knob(run, k, foot + 1.9))
    # the narrow strips beside the doors are faces of their own, or the bake would drop them with what the doors hide
    for a, b in ((u0, doors[0][0]), (doors[-1][1], u1)):
        o.append(run.flat("stile", a, b, 0.06, y0 + 1.6, 91, "joinery"))
    o += cap(run, u0, u1, deep)
    return hung(run.wall, o)


CROWN_SHAPE = [(0.9, 90.9), (1.1, 91.9), (1.9, 92.5), (2.9, 93.9), (3.1, 94.4)]


def cornice(points, walls):
    """Crown molding along the plan points cabinet fronts follow, mitred at each turn, facing (dz, -dx) of the way they run. Each stretch goes down with its wall, if it has one."""
    ways = []
    for (a, b), (c, d) in zip(points, points[1:]):
        l = math.hypot(c - a, d - b)
        ways.append(((d - b) / l, (a - c) / l))
    outs = []
    for i in range(len(points)):
        n, m = ways[max(0, i - 1)], ways[min(i, len(ways) - 1)]
        k = 1 + n[0] * m[0] + n[1] * m[1]
        outs.append(((n[0] + m[0]) / k, (n[1] + m[1]) / k))
    P = lambda i, out, y: (
        points[i][0] + outs[i][0] * out,
        points[i][1] + outs[i][1] * out,
        y,
    )
    o = []
    for i, (n, wall) in enumerate(zip(ways, walls)):
        for (a, p), (b, q) in zip(CROWN_SHAPE, CROWN_SHAPE[1:]):
            l = math.hypot(b - a, q - p)
            strip = [
                quad(
                    "crown",
                    [P(i, a, p), P(i + 1, a, p), P(i + 1, b, q), P(i, b, q)],
                    (n[0] * (q - p) / l, n[1] * (q - p) / l, (a - b) / l),
                    "joinery",
                )
            ]
            o += hung(wall, strip) if wall else strip
    return o


def stone(outline, holes=(), foot=34.7, head=36):
    """A counter: its top, its underside and its edges, with a narrow bevel round the top."""
    area = lambda loop: sum(
        a * d - c * b for (a, b), (c, d) in zip(loop, [*loop[1:], loop[0]])
    )
    # with the outline running one way and the holes the other, the stone is always to the left
    loops = [
        list(l) if (area(l) > 0) == (k == 0) else list(reversed(l))
        for k, l in enumerate([outline, *holes])
    ]
    left = lambda p, q: (
        -(q[1] - p[1]) / math.dist(p, q),
        (q[0] - p[0]) / math.dist(p, q),
    )
    o, inset = [], []
    for loop in loops:
        n = len(loop)
        sides = [left(loop[i], loop[(i + 1) % n]) for i in range(n)]
        line = []
        for i, (x, z) in enumerate(loop):
            (a, b), (c, d) = sides[i - 1], sides[i]
            k = 0.3 / (1 + a * c + b * d)
            line.append((x + (a + c) * k, z + (b + d) * k))
        inset.append(line)
        low = head - 0.3
        for i in range(n):
            j = (i + 1) % n
            p, q, r, s = loop[i], loop[j], line[j], line[i]
            way = (-sides[i][0], -sides[i][1])
            o += [
                quad(
                    "edge",
                    [(*p, foot), (*q, foot), (*q, low), (*p, low)],
                    (*way, 0),
                    "brownstone",
                ),
                quad(
                    "bevel",
                    [(*p, low), (*q, low), (*r, head), (*s, head)],
                    (*way, 1),
                    "brownstone",
                ),
            ]
    return o + [
        sheet("top", lambda x, z: (x, z, head), inset, (0, 0, 1), "brownstone"),
        sheet("underside", lambda x, z: (x, z, foot), loops, (0, 0, -1), "brownstone"),
    ]


def corner(x, z, r, a0, a1, n=5):
    """Points round a turn, in plan degrees."""
    return [
        (x + r * math.cos(t), z + r * math.sin(t))
        for t in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1))
    ]


BASIN = (946.6, 962.6, 548.4, 578)


def counters():
    back = 968.02
    x0, x1, z0, z1 = BASIN
    hole = list(
        reversed(oblong((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 3.6, 5))
    )
    o = stone(
        [
            (859.6, 487.2),
            (back, 487.2),
            (back, 631.6),
            (896.8, 631.6),
            (896.8, 607.1),
            *corner(940, 603.8, 3.3, 90, 0),
            *corner(945.3, 526.3, 2, 180, 270),
            (859.6, 524.3),
        ],
        [hole],
    )
    o += stone([(791.3, 538.5), (816.3, 538.5), (816.3, 602.6), (791.3, 602.6)])
    return o


def splash():
    """Glazed tile between the counters and the wall cabinets, a little proud of the wall."""
    t = lambda n, pts, way, wall: quad(n, pts, way, f"zellige, {wall}")
    for wall in ("south", "north", "east"):
        PALETTE[f"zellige, {wall}"] = PALETTE["zellige"]
    x, z = 968.12, 631.72
    north = lambda a, b, p, q: t(
        "tile", [(x, a, p), (x, b, p), (x, b, q), (x, a, q)], (-1, 0, 0), "north"
    )
    return [
        north(499.7, 536.3, 35.6, 54.8),
        north(536.3, 590.7, 35.6, 41.6),
        north(590.7, z, 35.6, 54.8),
        t(
            "tile",
            [(896.8, z, 35.6), (x, z, 35.6), (x, z, 55), (896.8, z, 55)],
            (0, -1, 0),
            "east",
        ),
        t(
            "tile",
            [
                (791.4, 538.5, 35.6),
                (791.4, 602.6, 35.6),
                (791.4, 602.6, 55),
                (791.4, 538.5, 55),
            ],
            (1, 0, 0),
            "south",
        ),
    ]


def tower():
    """The tall cabinet the ovens stand in, seen from the side as two long panels, and the pantry cupboard past the counter."""
    run = Run(814.6, (1, 0), 790.5)
    o = [
        run.box("carcass", 509, 538.4, -24, 0, 0.3, FLAT, "joinery"),
        run.box("foot", 508.6, 538.4, 0, 0.5, 0.3, 3.1, "joinery"),
        *front(run, 510.6, 537, 5.2, 19.6),
        *pull(run, 523.8, 12.4),
    ]
    for a, b, k in ((510.6, 523.65, 522.4), (523.95, 537, 525.2)):
        o += [*front(run, a, b, 67.6, 91.2), knob(run, k, 69.4)]
    o += cap(run, 509, 538.4, 24)
    o.append(
        quad(
            "back",
            [
                (790.45, 509, 0.3),
                (790.45, 538.4, 0.3),
                (790.45, 538.4, FLAT),
                (790.45, 509, FLAT),
            ],
            (-1, 0, 0),
            "cut",
        )
    )
    side = Run(509.05, (0, -1), 520)
    for y0, y1 in ((4.2, 44.8), (47, 90.8)):
        o += outlined(side, 794.2, 811.4, y0, y1)
    run = Run(816.5, (1, 0), 790.5)
    o += [
        run.box("carcass", 602.7, EAST - 0.1, -26, 0, 0.3, FLAT, "joinery"),
        run.box("foot", 602.7, EAST - 0.8, 0, 0.5, 0.3, 3.1, "joinery"),
    ]
    o += cap(run, 602.7, EAST - 0.1, 26)
    o.append(
        quad(
            "back",
            [
                (790.4, 602.7, 0.3),
                (790.4, EAST - 0.1, 0.3),
                (790.4, EAST - 0.1, FLAT),
                (790.4, 602.7, FLAT),
            ],
            (-1, 0, 0),
            "cut",
        )
    )
    for a, b, k in ((604, 616.9, 615.7), (617.2, 630, 618.4)):
        o += [*front(run, a, b, 4.3, 54), knob(run, k, 51.6)]
        o += [*front(run, a, b, 55.2, 91.2), knob(run, k, 57.4)]
    return o


def peninsula():
    """The bar side is faced with 55 oak slats on black felt, counted in his photos; the end is one framed panel with a brass outlet."""
    o = base(
        BAR,
        861.6,
        945,
        ((862.8, 885.2, 0, 1), (886.4, 918, 2, None), (919.2, 940.8, 2, 1)),
    )
    o.append(box("felt", 915, 498.95, 107, 0.9, 0.3, 34.7, "matte black"))
    n, wide = 55, 1.35
    step = (968 - 861.4 - wide) / (n - 1)
    o += [
        box(
            "slat",
            861.4 + wide / 2 + step * i,
            498.28,
            wide,
            0.45,
            0.3,
            34.7,
            "oak slat",
        )
        for i in range(n)
    ]
    end = Run(861.5, (-1, 0), 900)
    o += outlined(end, 501.4, 520.4, 5.5, 32)
    o += [
        end.box("foot", 498.6, 523.3, 0, 0.5, 0.3, 3.1, "joinery"),
        end.box("outlet", 503.6, 508.2, 0, 0.3, 27.6, 30.4, "honey"),
        end.box("outlet", 504.3, 507.5, 0.3, 0.42, 28.2, 29.8, "metal"),
    ]
    return o


def cabinets():
    n, e, s = NORTH_RUN, EAST_RUN, SOUTH_RUN
    o = base(
        n,
        522.4,
        579.6,
        ((525.4, 546.8, 2, 1), (548, 577.8, 2, None)),
        sunk=(547.6, 578.8),
        vent=(551.5, 566),
    )
    o.append(n.box("carcass", 547.6, 578.8, -1.2, 0, 26, 34.7, "joinery"))
    o += [
        n.box("filler", 604.4, 608.4, -2, 0, 0.3, 34.7, "joinery"),
        *n_vent(n, 551.5, 566),
    ]
    o += base(
        e, 896.9, 945, ((898, 912.6, -1, 1), (913.8, 928.4, 1, 1), (929.6, 943.4, 1, 1))
    )
    o += base(
        s,
        538.4,
        602.7,
        tuple(
            (539.4 + 15.8 * i, 554 + 15.8 * i, (1, -1, 1, -1)[i], 1) for i in range(4)
        ),
    )
    o += high(
        NORTH_HIGH, 499.7, 536.3, 53, ((500.8, 517.8, 516.5), (518.1, 535.2, 519.4))
    )
    o += high(
        NORTH_HIGH, 590.7, 620.3, 53, ((591.8, 604.6, 603.3), (604.9, 617.8, 606.2))
    )
    # boarding over the window, which hides the light above the sink
    o += hung(
        "north",
        [
            NORTH_HIGH.box("valance", 536.3, 590.7, -1.4, 0, 77.6, FLAT, "joinery"),
            NORTH_HIGH.box("soffit", 536.3, 590.7, -12.1, -1.4, 82.7, 83.6, "joinery"),
            *front(NORTH_HIGH, 538, 589, 79.6, 91.2),
        ],
    )
    o += cap(NORTH_HIGH, 536.3, 590.7, 12.1)
    side = Run(499.65, (0, -1), 600)
    o += hung("north", outlined(side, 959.4, 966.4, 56, 90.4))
    o += high(
        EAST_HIGH,
        896.8,
        957,
        53.2,
        ((898, 915.6, 899.3), (916, 936.2, 917.3), (936.6, 955.4, 937.9)),
    )
    o += high(
        FRIDGE_HIGH, 859.9, 896.8, 69.6, ((861.4, 878.2, 876.9), (878.6, 895.4, 879.9))
    )
    o += high(
        SOUTH_HIGH,
        538.5,
        602.6,
        53.3,
        (
            (539.4, 554.6, 553.3),
            (555, 570.4, 556.3),
            (570.8, 586.2, 584.9),
            (586.6, 601.8, 587.9),
        ),
    )
    o += cornice(
        [
            (859.9, 632.4),
            (859.9, 619.3),
            (956.8, 619.3),
            (956.8, 499.7),
            (968.9, 499.7),
        ],
        ("east", "east", "north", "north"),
    )
    o += cornice(
        [
            (790.6, 509),
            (814.6, 509),
            (814.6, 538.4),
            (802.5, 538.4),
            (802.5, 602.7),
            (816.5, 602.7),
            (816.5, 632.4),
        ],
        (None, None, None, "south", None, None),
    )
    return o


def n_vent(run, u0, u1):
    """The floor register in the foot of the sink cabinet, painted to match: thirteen slots and fourteen, either side of a bar."""
    pitch = (u1 - u0 - 0.9) / 27.5
    slot = 0.55 * pitch
    first = u0 + 0.45 + (pitch - slot) / 2
    slots = [first + pitch * (i + 0.5 * (i > 12)) for i in range(27)]
    fins = zip([u0, *(a + slot for a in slots)], [*slots, u1])
    return [
        run.flat("duct", u0, u1, 0.02, 0.8, 2.7, "dark"),
        run.box("register", u0, u1, 0, 0.72, 0.3, 0.9, "joinery"),
        run.box("register", u0, u1, 0, 0.72, 2.6, 3.1, "joinery"),
        *(run.box("fin", a, b, 0.05, 0.72, 0.9, 2.6, "joinery") for a, b in fins),
    ]


# ---- the lights: each returns what holds it, what glows, and its glass
def chandelier():
    """Six brass arms with candle sleeves, on a rod and a chain. It is about to be replaced."""
    x, z, _ = LAMPS["chandelier"]
    hub = 57
    o = [
        lathe(
            "hub",
            x,
            z,
            [
                (0.05, hub - 0.9),
                (0.5, hub - 0.8),
                (0.5, hub - 0.2),
                (2.1, hub - 0.2),
                (2.1, hub + 1),
                (0.4, hub + 1.1),
            ],
            "honey",
            20,
        ),
        strut("rod", (x, z, hub + 1), (x, z, 80.4), 0.3, 0.3, "honey", 14),
        lathe(
            "canopy",
            x,
            z,
            [
                (2.6, FLAT - 0.1),
                (2.6, FLAT - 1),
                (0.5, FLAT - 1.05),
                (0.4, FLAT - 1.8),
                (0.05, FLAT - 1.9),
            ],
            "honey",
            20,
        ),
    ]
    bulbs = []
    for i in range(6):
        a = math.radians(18 + 60 * i)
        c, s = math.cos(a), math.sin(a)
        arm = rounded(
            [
                (x + 1.6 * c, z + 1.6 * s, hub + 0.4),
                (x + 12.6 * c, z + 12.6 * s, hub + 0.7),
                (x + 12.6 * c, z + 12.6 * s, hub + 8),
            ],
            2.2,
        )
        o += tube("arm", arm, 0.24, "honey", 12)
        px, pz = x + 12.6 * c, z + 12.6 * s
        o.append(
            lathe(
                "sleeve",
                px,
                pz,
                [
                    (0.05, hub + 7.4),
                    (0.46, hub + 7.4),
                    (0.46, hub + 14.7),
                    (0.05, hub + 14.8),
                ],
                "honey",
                18,
            )
        )
        bulbs.append(
            lathe(
                "glass:globe",
                px,
                pz,
                [
                    (0.34, hub + 14.7),
                    (0.4, hub + 15.4),
                    (0.72, hub + 16.6),
                    (0.66, hub + 17.5),
                    (0.3, hub + 18.7),
                    (0.02, hub + 19.6),
                ],
                "globe",
                18,
            )
        )
    n = 9
    step = (FLAT - 1.7 - 80.2) / n
    for i in range(n):
        y = 80.2 + step * (i + 0.5)
        ring = [
            (0.4 * math.cos(t), 0.5 * step * 1.25 * math.sin(t))
            for t in (math.tau * k / 16 for k in range(17))
        ]
        ring[-1] = ring[0]
        o += tube(
            "link",
            [(x + u, z, y + v) if i % 2 else (x, z + u, y + v) for u, v in ring],
            0.11,
            "honey",
            8,
        )
    return o, [], bulbs


def pendant(x, z):
    """A green glass jar with ten lobes on a brass rod. Both are about to be replaced."""
    foot, head = 64.3, 73.6
    shape = [
        (2.6, foot, 0),
        (3.2, foot, 0),
        (3.25, foot + 0.9, 0),
        (4.3, foot + 1.35, 0.4),
        (5.25, foot + 2.6, 1),
        (5.4, foot + 4.4, 1),
        (5.35, foot + 6.2, 1),
        (4.7, foot + 7.8, 0.9),
        (3.4, foot + 8.5, 0.3),
        (3.1, foot + 8.6, 0),
        (3.1, head, 0),
        (0.6, head + 0.05, 0),
    ]
    n = 40
    bm = bmesh.new()
    rows = []
    for r, y, lobed in shape:
        row = []
        for i in range(n):
            t = math.tau * i / n
            k = r * (1 - lobed * 0.085 * (1 - abs(math.sin(5 * t)) ** 0.6))
            row.append(bm.verts.new(at(x + k * math.cos(t), z + k * math.sin(t), y)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    shade = finish(bm, "glow:light.kitchen_pendants", "jade", True)
    return (
        [
            lathe(
                "canopy",
                x,
                z,
                [
                    (3.6, FLAT - 0.1),
                    (3.6, FLAT - 0.5),
                    (2.9, FLAT - 0.9),
                    (1.2, FLAT - 1.9),
                    (0.4, FLAT - 2.4),
                    (0.05, FLAT - 2.5),
                ],
                "matte black",
                24,
            ),
            strut("rod", (x, z, head), (x, z, FLAT - 2.2), 0.22, 0.22, "honey", 8),
            lathe(
                "cap",
                x,
                z,
                [
                    (2.4, head + 0.02),
                    (2.3, head + 0.35),
                    (0.6, head + 0.6),
                    (0.4, head + 1),
                ],
                "honey",
                20,
            ),
            lathe(
                "finial",
                x,
                z,
                [
                    (2.3, foot + 0.1),
                    (2.2, foot - 0.2),
                    (0.4, foot - 0.3),
                    (0.35, foot - 0.6),
                    (0.55, foot - 1),
                    (0.05, foot - 1.7),
                ],
                "honey",
                14,
            ),
        ],
        [shade],
        [],
    )


def ceiling_panel():
    """A long nickel frame round one flat lens."""
    x, z, y = LAMPS["ceiling panel"]
    w, d, low = 49, 11, FLAT - 2.1
    o = []
    for px, pz, a, b in (
        (x, z - d / 2 + 0.7, w, 1.4),
        (x, z + d / 2 - 0.7, w, 1.4),
        (x - w / 2 + 0.7, z, 1.4, d - 2.8),
        (x + w / 2 - 0.7, z, 1.4, d - 2.8),
    ):
        o.append(box("frame", px, pz, a, b, low, FLAT - 0.1, "nickel"))
    return (
        o,
        [
            box(
                "glow:light.kitchen_ceiling_light",
                x,
                z,
                w - 2.8,
                d - 2.8,
                y,
                FLAT - 0.3,
                "opal",
            )
        ],
        [],
    )


def sink_light():
    """A slim white LED bar on the boards over the sink, out of sight behind the trim above the window."""
    x, z, y = LAMPS["sink light"]
    o = [box("case", x, z, 6.4, 25, y + 0.3, 82.7, "white")]
    return (
        hung("north", o),
        hung("north", [box("lens", x, z, 4, 22, y, y + 0.3, "opal")]),
        [],
    )


# ---- appliances
def ovens():
    """KitchenAid's 30 inch combination: controls, the microwave that is also a convection oven, and the oven below it."""
    run = Run(814.6, (1, 0), 790.5)
    a, b = 509.5, 537.9
    o = [run.box("case", a + 0.3, b - 0.3, -1, 0.5, 21, 66, "dark")]
    window = lambda p, q, r, s: [
        run.flat("rim", p - 0.35, q + 0.35, 1.36, r - 0.35, s + 0.35, "polished"),
        run.flat("glass", p, q, 1.42, r, s, "black glass"),
    ]
    for y0, y1 in ((60.6, 66), (44.2, 59.8), (22.6, 42.9)):
        o.append(run.box("front", a, b, 0, 1.3, y0, y1, "steel"))
    o.append(run.box("lip", a, b, 0, 1.6, 21, 22, "steel"))
    o += window(a + 1.8, b - 1.8, 61.5, 65.1) + window(a + 2.5, b - 2.5, 47.6, 56)
    o += window(a + 2.9, b - 2.9, 26, 38.6)
    o.append(run.flat("clock", 515.6, 517.8, 1.48, 63.1, 63.9, "ice"))
    for y in (58.2, 41):
        o += run.tube(
            "handle", [(a + 1.6, 3.1, y), (b - 1.6, 3.1, y)], 0.62, "polished", 10
        )
        o += [
            run.box("post", u - 0.6, u + 0.6, 1.3, 3, y - 0.45, y + 0.45, "polished")
            for u in (a + 2.4, b - 2.4)
        ]
    return o


def towel(run, u0, u1, out, y, long, short, mat, seed=0):
    """A towel folded over a bar: `long` inches in front of it and `short` behind."""
    r, rows = 0.8, []
    path = [(r, -long * (1 - i / 7)) for i in range(7)]
    path += [
        (r * math.cos(t), r * math.sin(t)) for t in (math.pi * i / 5 for i in range(6))
    ]
    path += [(-r, -short * i / 3) for i in range(1, 4)]
    for d, h in path:
        fall = max(0, -h) / 16
        row = []
        for i in range(13):
            t = i / 12
            wave = 0.35 * fall * math.sin(t * 9 + seed) + (
                0.12 * math.sin(t * 3 + seed) if d > 0 else 0
            )
            row.append(
                run.at(
                    u0 + (u1 - u0) * (t + 0.03 * fall * math.sin(t * 6 + seed)),
                    out + d + max(0, wave),
                    y + h - 0.3 * fall * math.sin(t * 4 + seed),
                )
            )
        rows.append(row)
    o = cloth("towel", rows, mat)
    face = Vector((run.way[0], -run.way[1], 0.2))
    if sum(p.normal.dot(face) * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return [o]


def dishwasher():
    run = NORTH_RUN
    a, b = 580, 604
    o = [
        run.box("case", a, b, -20, 0.2, 0.3, 34.6, "dark"),
        run.box("door", a + 0.5, b - 0.5, 0.2, 1.4, 4.4, 32.6, "steel"),
        run.box("controls", a + 0.5, b - 0.5, 0.2, 1.1, 32.8, 34.3, "black glass"),
        run.box("handle", a + 2, b - 2, 2.5, 3.2, 29.4, 30.8, "polished"),
    ]
    o += [
        run.box("post", u - 0.6, u + 0.6, 1.4, 2.6, 29.5, 30.7, "polished")
        for u in (a + 2.6, b - 2.6)
    ]
    return o


MAGNETS = (  # along the door, up, width, height, color: souvenirs, without their words
    (891.6, 65, 2.4, 2.8, "bronze"),
    (888, 62.4, 3, 3, "royal"),
    (884.6, 64.9, 4.6, 1.9, "apricot"),
    (884.4, 61, 2.4, 4.4, "mustard"),
    (880.3, 64.2, 3.2, 1.9, "slate blue"),
    (880.5, 60.8, 3, 1.6, "ochre"),
    (889, 57.8, 1.7, 1.8, "lime"),
    (887, 57.7, 1.5, 2.3, "navy"),
    (883.7, 57.2, 3.2, 1.6, "acacia"),
    (879.8, 57.4, 2, 2.6, "garnet"),
    (890.4, 54.4, 1.8, 2, "plastic"),
    (887.4, 54, 3, 1.4, "bowl red"),
    (890, 50.6, 2.4, 2.4, "garnet"),
    (890.2, 47, 2.2, 2.4, "plastic"),
    (890.3, 43.4, 2.8, 1.5, "teal"),
    (890.4, 40.2, 2.8, 1.8, "sky"),
    (863.2, 61.4, 1.7, 1.5, "bowl coral"),
    (863, 57, 1.6, 1.8, "shell pink"),
    (862.8, 53.8, 1.4, 2, "lime"),
    (865.6, 54.2, 1.9, 1.3, "acacia"),
    (872.8, 56.6, 1.6, 2.4, "leather"),
)


def fridge():
    """Fisher & Paykel's 36 inch French door: two doors over a drawer, water in the right one, flat bar handles."""
    x0, x1, face = 860.7, 896.3, 601
    m = (x0 + x1) / 2
    run = Run(face, (0, -1), EAST)
    o = [
        box("body", m, 617.6, x1 - x0 - 0.4, 28, 1, 68.4, "dim steel"),
        box("grille", m, 605, x1 - x0 - 1, 4, 0.3, 1, "dark"),
    ]
    for a, b, y0, y1 in (
        (x0, m - 0.12, 26.6, 69),
        (m + 0.12, x1, 26.6, 69),
        (x0, x1, 1.6, 25.8),
    ):
        o.append(run.box("door", a, b, -2.4, 0, y0, y1, "steel", 0.5))
    for u in (m - 1.9, m + 1.9):
        o.append(run.box("handle", u - 0.55, u + 0.55, 1.5, 2.1, 31, 57.4, "polished"))
        o += [
            run.box("post", u - 0.55, u + 0.55, 0, 1.6, y, y + 3, "polished")
            for y in (31, 54.4)
        ]
    o.append(run.box("handle", x0 + 2.2, x1 - 2.2, 1.3, 2.2, 22.2, 23.6, "polished"))
    o += [
        run.box("post", u - 1.6, u + 1.6, 0, 1.6, 22.4, 23.5, "polished")
        for u in (x0 + 3.8, x1 - 3.8)
    ]
    a, b = 864.2, 870.8
    o += [
        run.box("water", a, b, 0, 0.25, 40.4, 50.6, "black glass"),
        run.flat("line", a, b, 0.3, 48.5, 48.75, "polished"),
        run.box("spout", a + 2.2, b - 2.2, 0.25, 1, 45.6, 48, "dark"),
    ]
    rng = random.Random(4)
    for i, (u, y, w, h, mat) in enumerate(MAGNETS):
        points = []
        for k in range(14):
            t, j = math.tau * k / 14, 1 if i % 3 else rng.uniform(0.7, 1.1)
            c, d = (
                abs(f(t)) ** (1 if i % 3 else 0.7) * (1 if f(t) > 0 else -1)
                for f in (math.cos, math.sin)
            )
            points.append((u + w / 2 * c * j, y + h / 2 * d * j))
        o.append(solid("magnet", points, face - 0.32, face - 0.02, mat))
    return o


def trash_can():
    """Simplehuman's: one black steel can, two bins, a pedal on its long side."""
    x, z, w, d = 855.2, 612, 10.4, 19.6
    return [
        plate("can", oblong(x, z, w, d, 2.2, 5), 1.4, 24.4, "matte black"),
        plate("foot", oblong(x, z, w + 0.5, d + 0.5, 2.4, 5), 0.3, 1.4, "matte black"),
        plate(
            "lid",
            oblong(x, z, w + 0.3, d + 0.3, 2.3, 5),
            24.7,
            26.3,
            "matte black",
            0.5,
            2,
        ),
        box("pedal", x - w / 2 - 1.2, z, 2.6, 6, 0.7, 1.2, "polished"),
    ]


def hollowed(o, cutter):
    """Cuts `cutter` out of a piece, which keeps the cutter's material on the faces it leaves."""
    m = o.modifiers.new("cut", "BOOLEAN")
    m.object, m.operation, m.solver, m.material_mode = (
        cutter,
        "DIFFERENCE",
        "EXACT",
        "TRANSFER",
    )
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o


def toaster_oven():
    """Cuisinart's Chef's Convection, its controls at the right and one rack behind the glass."""
    run = Run(807.6, (1, 0), 793)
    a, b, y = 539.9, 560.4, 36
    cavity = run.box("cavity", a + 6, b - 0.9, -11.5, 1, y + 2.7, y + 10.2, "dark")
    window = run.box("window", a + 6.6, b - 1.5, -1, 2, y + 3.2, y + 9.3, "dark")
    o = [
        hollowed(
            run.box("case", a, b, -14.2, 0, y + 0.9, y + 11.8, "dim steel", 0.6), cavity
        ),
        hollowed(
            run.box("door", a + 5.2, b, 0, 0.9, y + 1.9, y + 11.6, "steel"), window
        ),
        run.box("panel", a, a + 4.9, 0, 0.8, y + 0.9, y + 11.6, "steel"),
        run.box("crumb tray", a + 5.2, b, 0, 0.7, y + 0.9, y + 1.7, "steel"),
        run.box("handle", a + 5.6, b - 0.4, 1.6, 2.4, y + 9.8, y + 11, "polished"),
        run.flat("display", a + 1, a + 4, 0.86, y + 8, y + 10.8, "tin"),
        run.spin(
            "dial",
            a + 2.5,
            0.8,
            y + 6.4,
            [(0.85, 0), (0.8, 0.7), (0.05, 0.75)],
            "polished",
            16,
        ),
        run.box("button", a + 1.1, a + 3.9, 0.8, 1, y + 2.6, y + 3.2, "tin"),
    ]
    o += [
        run.box("post", u - 0.5, u + 0.5, 0.9, 1.8, y + 9.9, y + 10.9, "polished")
        for u in (a + 6.4, b - 1.2)
    ]
    o += [
        run.box("button", u - 0.5, u + 0.5, 0.8, 1, h, h + 0.55, "tin")
        for u in (a + 1.6, a + 3.4)
        for h in (y + 3.7, y + 4.7)
    ]
    for cutter in (cavity, window):
        bpy.data.objects.remove(cutter)
    CLEAR.append(
        run.flat("glass:pane", a + 6.6, b - 1.5, 0.7, y + 3.2, y + 9.3, "pane")
    )
    # sixteen wires run front to back over a rail at each end, inside a heavier frame
    near, far, h = -0.5, -11, y + 4.4
    c, d = a + 6.4, b - 1.3
    corner = lambda u, out, s, t: [(u + s * 0.5, out, h), (u, out + t * 0.5, h)]
    path = [
        *corner(c, near, 1, -1)[::-1],
        *corner(d, near, -1, -1),
        *corner(d, far, -1, 1)[::-1],
        *corner(c, far, 1, 1),
    ]
    o += run.tube("rack", [*path, path[0]], 0.11, "polished", 10)
    for i in range(16):
        u = c + 0.42 + (d - c - 0.84) * i / 15
        o += run.tube(
            "rack",
            [(u, near + 0.1, h + 0.14), (u, far - 0.1, h + 0.14)],
            0.07,
            "polished",
            8,
        )
    o += [
        lathe("foot", 793 + dx, z, [(0.7, y), (0.7, y + 0.9)], "dark", 18)
        for dx in (1.6, 13)
        for z in (a + 1.6, b - 1.6)
    ]
    return o


def kettle(x, z):
    """Fellow's Stagg EKG in black: a cone with a gooseneck, on its square base."""
    y, m = 36, "matte black"
    return [
        plate("base", oblong(x, z, 6.6, 6.6, 0.8, 3), y, y + 1, m, 0.2, 2),
        lathe(
            "body",
            x,
            z,
            [
                (2.75, y + 1.1),
                (2.8, y + 1.5),
                (2.15, y + 5.6),
                (1.95, y + 6),
                (0.5, y + 6.1),
                (0.35, y + 6.5),
                (0.6, y + 6.9),
                (0.05, y + 7.1),
            ],
            m,
            24,
        ),
        *tube(
            "spout",
            rounded(
                [
                    (x + 0.4, z + 2.3, y + 2),
                    (x + 0.7, z + 4.2, y + 2.3),
                    (x + 0.9, z + 5, y + 6.6),
                    (x + 1, z + 6.6, y + 7.2),
                ],
                1.4,
            ),
            0.24,
            m,
            14,
        ),
        *tube(
            "handle",
            rounded(
                [
                    (x, z - 1.8, y + 5.6),
                    (x, z - 3.6, y + 5.9),
                    (x + 0.2, z - 4.8, y + 2.2),
                ],
                1,
            ),
            0.42,
            m,
            14,
        ),
    ]


def espresso_machine():
    """Breville's Oracle Dual Boiler: grinder and portafilter at the left, steam wand at the right, a touch screen over both, with its knock box and jug on the grate."""
    y, z0, z1 = 36, 584.2, 601.6
    m, w = (z0 + z1) / 2, z1 - z0
    face = 809.3
    run = Run(face, (1, 0), 793)
    o = [
        plate(
            "base", oblong(801.4, m, 15.8, w, 2, 5), y + 0.6, y + 3.6, "steel", 0.5, 2
        ),
        box("feet", 801, m, 12, w - 4, y, y + 0.6, "dark"),
        plate(
            "grate",
            oblong(804.15, m, 9.7, w - 2.4, 1.6, 4),
            y + 3.6,
            y + 3.85,
            "polished",
        ),
        box("drip tray", 804, m, 7.4, w - 4, y + 3.85, y + 3.87, "dark"),
        box("back", 796.4, m, 6, w - 0.6, y + 3.6, y + 10, "dim steel"),
        plate(
            "head", oblong(801.4, m, 15.8, w, 2, 5), y + 9.4, y + 15.2, "steel", 0.8, 3
        ),
        plate(
            "rail",
            oblong(801.4, m, 15, w - 0.8, 1.8, 5),
            y + 15.2,
            y + 15.7,
            "polished",
        ),
        plate(
            "tray",
            oblong(801.4, m, 14, w - 1.8, 1.5, 5),
            y + 15.7,
            y + 15.8,
            "dim steel",
        ),
        run.box("screen", 590.4, 597, -0.1, 0.26, y + 10.4, y + 13.9, "black glass"),
        run.spin(
            "button",
            598.9,
            0,
            y + 11.6,
            [(0.55, 0), (0.55, 0.25), (0.05, 0.3)],
            "polished",
            16,
        ),
        run.box("name", 586.2, 588.8, 0, 0.2, y + 11.8, y + 12.3, "dim steel"),
        lathe(
            "hopper",
            799,
            596.4,
            [
                (2.6, y + 15.8),
                (3.6, y + 16.6),
                (3.9, y + 18.4),
                (3.7, y + 18.9),
                (0.05, y + 19),
            ],
            "smoked",
            24,
        ),
        lathe(
            "grinder",
            804.4,
            598.3,
            [(0.05, y + 7.6), (1.5, y + 7.6), (1.6, y + 9.4)],
            "polished",
            18,
        ),
        lathe(
            "group",
            804.4,
            592.6,
            [(0.05, y + 7.3), (1.4, y + 7.3), (1.7, y + 8), (1.7, y + 9.4)],
            "polished",
            18,
        ),
        strut(
            "portafilter",
            (805.8, 592.6, y + 7.9),
            (811.2, 592.2, y + 7.5),
            0.42,
            0.55,
            "teak",
            10,
        ),
        *tube(
            "wand",
            rounded(
                [
                    (804, 586.6, y + 9.6),
                    (805.4, 586.4, y + 8.4),
                    (805.8, 586.2, y + 4.8),
                ],
                0.8,
            ),
            0.2,
            "polished",
            12,
        ),
        # the knock box and the milk jug
        lathe(
            "knock box",
            804.6,
            598,
            [
                (2.2, y + 3.9),
                (2.3, y + 6.8),
                (2.4, y + 6.9),
                (2.4, y + 7.2),
                (2, y + 7.2),
                (1.9, y + 5),
                (0.05, y + 4.9),
            ],
            "steel",
            22,
        ),
        lathe(
            "milk jug",
            804.4,
            588,
            [
                (1.55, y + 3.9),
                (1.6, y + 5.4),
                (1.25, y + 7),
                (1.4, y + 7.9),
                (1.25, y + 7.8),
                (1.1, y + 6),
                (0.05, y + 5.8),
            ],
            "polished",
            20,
        ),
    ]
    # the grate's bars, over the dark of the tray
    o += [
        box(
            "bar",
            804,
            z0 + 2.3 + (w - 4.6) * i / 12,
            7.4,
            0.6,
            y + 3.87,
            y + 4,
            "polished",
        )
        for i in range(13)
    ]
    return o


def rice_cooker(x, z):
    """Cuckoo's: gloss black under a rose gold band, facing the middle of the room."""
    y = 36
    o = [
        lathe(
            "body",
            x,
            z,
            [(4.6, y + 0.2), (5.3, y + 0.8), (5.7, y + 3), (5.65, y + 6)],
            "black glass",
            28,
        ),
        lathe(
            "band",
            x,
            z,
            [(5.65, y + 6), (5.75, y + 6.3), (5.6, y + 7.8), (5.3, y + 8.1)],
            "rose gold",
            28,
        ),
        lathe(
            "lid",
            x,
            z,
            [(5.3, y + 8.1), (4.6, y + 8.9), (2.6, y + 9.4), (0.05, y + 9.5)],
            "black glass",
            28,
        ),
        box("handle", x, z, 1.6, 4.4, y + 9.4, y + 10.2, "matte black"),
    ]
    face = Run(z - 5.72, (0, -1), z)
    o += spun(
        [
            face.box(
                "panel", x - 2.4, x + 2.4, -0.5, 0.05, y + 2, y + 5.8, "black glass"
            ),
            face.flat("digits", x - 1.1, x + 0.9, 0.1, y + 4.1, y + 4.9, "ember"),
        ],
        x,
        z,
        -42,
    )
    return o


# ---- the cooktop, the sink and what stands on the counters
def cooktop():
    """LG's 30 inch gas cooktop: five burners under iron grates, a griddle at the right, five knobs in front of them."""
    x0, x1, z0, z1, y = 888.2, 917.6, 500.4, 520.8, 36
    m = (x0 + x1) / 2
    o = [
        box("tray", m, (z0 + z1) / 2, x1 - x0, z1 - z0, y, y + 0.5, "steel"),
        box("well", m, 508.8, x1 - x0 - 1, 15.6, y + 0.5, y + 0.62, "dim steel"),
    ]
    iron = lambda x, z, w, d, lo=1.9, hi=2.5: box(
        "grate", x, z, w, d, y + lo, y + hi, "cast iron"
    )
    third = (x1 - x0 - 1.4) / 3
    for i in range(3):
        a = x0 + 0.7 + third * i + 0.12
        b = a + third - 0.24
        c = (a + b) / 2
        for z in (501.4, 508.8, 516.2):
            o.append(iron(c, z, b - a, 0.6))
        o += [iron(x, 508.8, 0.6, 14.2) for x in (a + 0.3, b - 0.3)]
        o += [
            iron(x, z, 0.8, 0.8, 0.6, 1.9)
            for x in (a + 0.4, b - 0.4)
            for z in (501.5, 516.1)
        ]
        if i == 2:
            o.append(
                plate(
                    "griddle",
                    oblong(c, 508.8, third - 0.4, 14.6, 1, 3),
                    y + 2.5,
                    y + 3,
                    "matte black",
                    0.2,
                    2,
                )
            )
            continue
        o.append(iron(c, 508.8, 0.5, 14.2))
        for z in (505.1, 512.5) if i == 0 else (508.8,):
            r = 1.7 if i == 0 else 2.4
            o.append(
                lathe(
                    "burner",
                    c,
                    z,
                    [(r, y + 0.6), (r, y + 1.1), (r * 0.8, y + 1.5), (0.05, y + 1.5)],
                    "cast iron",
                    16,
                )
            )
    for i in range(5):
        x = m - 7 + 3.5 * i
        o.append(
            lathe(
                "knob",
                x,
                518.8,
                [(0.95, y + 0.5), (0.85, y + 1.6), (0.7, y + 1.7), (0.05, y + 1.7)],
                "polished",
                14,
            )
        )
    return o


def pan(x, z):
    """A lidded steel pan at the back of the cooktop."""
    y = 38.5
    return [
        lathe(
            "pan",
            x,
            z,
            [(4.6, y), (5.3, y + 0.5), (5.45, y + 2.4), (5.7, y + 2.5), (5.5, y + 2.7)],
            "polished",
            28,
        ),
        lathe(
            "lid",
            x,
            z,
            [
                (5.5, y + 2.7),
                (4.9, y + 3.3),
                (3, y + 3.9),
                (0.6, y + 4.1),
                (0.4, y + 4.7),
                (0.8, y + 5),
                (0.05, y + 5.3),
            ],
            "polished",
            28,
        ),
        strut(
            "handle",
            (x + 5.2, z - 1.6, y + 2),
            (x + 12.4, z - 3.6, y + 3.2),
            0.34,
            0.44,
            "polished",
            8,
        ),
    ]


def sink():
    """An undermounted steel bowl, its drain toward the back."""
    x0, x1, z0, z1 = BASIN
    x, z, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    bm = bmesh.new()
    rings = [
        [bm.verts.new(at(a, b, y)) for a, b in oblong(x, z, w - 2 * i, d - 2 * i, r, 5)]
        for i, r, y in (
            (-0.3, 3.9, 34.75),
            (0, 3.6, 34.7),
            (0.3, 3.4, 28.4),
            (0.9, 3, 27.2),
            (2.2, 2, 26.6),
        )
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]))
    bm.faces.new(rings[-1])
    o = finish(bm, "basin", "dim steel", True)
    if sum(p.normal.z * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return [
        o,
        lathe(
            "drain",
            955.6,
            562.6,
            [(1.8, 26.65), (1.8, 26.75), (1.4, 26.8), (1.3, 26.7), (0.05, 26.68)],
            "polished",
            18,
        ),
        lathe(
            "plug", 955.6, 562.6, [(1.1, 26.7), (1, 26.85), (0.05, 26.85)], "dark", 14
        ),
    ]


def faucet(x, z):
    """Brushed gold with a spring neck, its spray head docked on an arm."""
    y, r = 36, 3.6
    o = [
        lathe(
            "base",
            x,
            z,
            [
                (1.15, y),
                (1.15, y + 0.3),
                (0.95, y + 0.4),
                (0.95, y + 4.8),
                (0.7, y + 5),
            ],
            "honey",
            18,
        ),
        strut("valve", (x, z, y + 2.4), (x, z + 3, y + 2.6), 0.6, 0.6, "honey", 12),
        strut(
            "lever",
            (x, z + 2.6, y + 2.8),
            (x - 0.4, z + 3.2, y + 4.6),
            0.2,
            0.2,
            "honey",
            12,
        ),
    ]
    neck = [(x, z, y + 5 + 1.2 * i) for i in range(9)]
    top_ = neck[-1][2]
    bend = [
        (x - r + r * math.cos(t), z, top_ + 1.1 * r * math.sin(t))
        for t in (math.pi * i / 20 for i in range(1, 21))
    ]
    fall = [(x - 2 * r - 0.1, z, top_ - 1.6 * i) for i in (1, 2, 3)]
    line = [*neck, *bend, *fall]
    o += tube("hose", line, 0.36, "matte black", 14)
    # the spring, wound along the neck and most of the bend
    path = [Vector(p) for p in [*neck, *bend[:18]]]
    coil, turns = [], 26
    for i in range(turns * 12 + 1):
        t = i / (turns * 12) * (len(path) - 1)
        k = min(int(t), len(path) - 2)
        p, way = path[k].lerp(path[k + 1], t - k), (path[k + 1] - path[k]).normalized()
        side = Vector((0, 1, 0))
        up = way.cross(side)
        a = math.tau * i / 12
        coil.append(tuple(p + (side * math.cos(a) + up * math.sin(a)) * 0.6))
    o += tube("spring", coil, 0.12, "honey", 6)
    hx = x - 2 * r - 0.1
    o += [
        lathe(
            "head",
            hx,
            z,
            [
                (1.05, y + 5),
                (1.05, y + 5.5),
                (0.7, y + 6),
                (0.75, y + 9.6),
                (0.62, y + 10),
                (0.5, y + 11.6),
                (0.05, y + 11.7),
            ],
            "honey",
            16,
        ),
        strut("arm", (x, z, y + 9), (hx + 0.5, z, y + 10.2), 0.24, 0.24, "honey", 12),
        lathe(
            "ring",
            x,
            z,
            [(0.6, y + 8.4), (0.8, y + 8.5), (0.8, y + 9.5), (0.6, y + 9.6)],
            "honey",
            14,
        ),
    ]
    return o


def tub(name, x, z, w, d, r, y0, y1, t, mat, steps=4):
    """An open container with walls `t` thick."""
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(at(a, b, y))
            for a, b in oblong(x, z, w - 2 * i, d - 2 * i, max(r - i, 0.05), steps)
        ]
        for i, y in ((0, y0), (0, y1), (t, y1), (t, y0 + t))
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, name, mat)


def soap(x, z, high=6.4):
    y = 36
    return [
        lathe(
            "soap",
            x,
            z,
            [
                (1.35, y),
                (1.4, y + 0.2),
                (1.4, y + high - 0.6),
                (1.36, y + high),
                (0.05, y + high),
            ],
            "honey",
            20,
        ),
        box("spout", x - 1.7, z, 2.2, 0.9, y + high - 1.1, y + high - 0.5, "honey"),
    ]


def by_the_sink():
    """Two soap pumps with the sponge's cup, HAY's Waveform rack with two plates in it, and its cup for cutlery."""
    y = 36
    o = soap(964.6, 552.2, 5.8) + soap(964.2, 571.6, 7)
    o += [
        box("caddy", 963.6, 573.4, 3.6, 7, y, y + 0.5, "honey"),
        lathe(
            "cup",
            964,
            575.2,
            [
                (1.1, y + 0.5),
                (1.1, y + 3.3),
                (0.95, y + 3.3),
                (0.9, y + 1),
                (0.05, y + 1),
            ],
            "honey",
            14,
        ),
        box("sponge", 964, 575.2, 1, 1.5, y + 1.2, y + 4.6, "sky"),
    ]
    x0, x1, z0, z1 = 946.2, 962.4, 580, 591.4
    o += [
        plate(
            "tray",
            oblong((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 1, 3),
            y + 0.2,
            y + 0.8,
            "dim steel",
            0.2,
            2,
        ),
    ]
    for i in range(6):
        z = z0 + 1.2 + (z1 - z0 - 2.4) * i / 5
        n, fine = 7, 12
        wave = [
            (
                x0 + 1 + (x1 - x0 - 2) * k / (n * fine),
                z,
                y + 2.2 - 1.45 * math.cos(math.tau * k / fine),
            )
            for k in range(n * fine + 1)
        ]
        o += tube("wave", wave, 0.11, "polished", 8)
    for x, z, r in ((957.6, 583.2, 5.4), (956.2, 586.4, 5)):
        o.append(
            spin(
                "plate",
                (x, z, y + 1.4 + r),
                (0.06, 1, 0.14),
                [
                    (0.05, 0),
                    (r * 0.62, 0),
                    (r * 0.7, 0.2),
                    (r, 0.7),
                    (r, 0.9),
                    (r * 0.66, 0.42),
                    (0.05, 0.3),
                ],
                "glaze",
                26,
            )
        )
    o += [
        tub("cutlery cup", 965.4, 582.6, 3, 4.6, 0.5, y, y + 4.6, 0.2, "steel"),
    ]
    return o


def left_of_the_sink():
    """Along the window wall: a blue board, paper towels, the utensil crock, a round board, the knives, and the jug with faces."""
    y = 36
    lean = lambda n, x, z, w, h, t, mat, tip: spun_up(
        [box(n, x, z, t, w, y, y + h, mat, 0)], x, y, tip
    )
    o = lean("board", 966, 505.2, 11.4, 18, 0.5, "ice", 5)
    x, z = 953.8, 515.4
    o += [
        lathe("stand", x, z, [(3.1, y), (3.1, y + 0.7), (0.05, y + 0.75)], "maple", 24),
        lathe(
            "roll",
            x,
            z,
            [(2.6, y + 0.8), (2.6, y + 11.8), (0.7, y + 11.8)],
            "white",
            24,
        ),
        lathe(
            "post",
            x,
            z,
            [(0.55, y + 11.6), (0.55, y + 13.4), (0.05, y + 13.7)],
            "maple",
            18,
        ),
    ]
    x, z = 961.8, 520
    o.append(
        lathe(
            "crock",
            x,
            z,
            [(2.8, y), (2.8, y + 6.6), (2.6, y + 6.6), (2.5, y + 3), (0.05, y + 3)],
            "steel",
            24,
        )
    )
    for k, (mat, tall) in enumerate(
        (
            ("lime", 11),
            ("leather", 12.4),
            ("acacia", 12.6),
            ("polished", 11.6),
            ("acacia", 11.8),
            ("leather", 10.8),
            ("maple", 12.2),
        )
    ):
        a = k * 0.9 + 0.3
        lx, lz = math.cos(a), math.sin(a)
        p, q = (
            (x + 0.6 * lx, z + 0.6 * lz, y + 3.4),
            (x + 2.6 * lx, z + 2.6 * lz, y + tall - 2),
        )
        o.append(strut("handle", p, q, 0.22, 0.24, mat, 12))
        o.append(
            lathe(
                "head",
                x + 2.8 * lx,
                z + 2.8 * lz,
                [
                    (0.05, y + tall - 2.8),
                    (0.75, y + tall - 1.8),
                    (0.85, y + tall - 0.6),
                    (0.05, y + tall + 0.2),
                ],
                mat,
                16,
            )
        )
    o.append(
        spin(
            "round board",
            (966.9, 525.4, y + 4.7),
            (-1, 0, 0.12),
            [(0.05, 0), (4.6, 0), (4.6, 0.7), (0.05, 0.7)],
            "acacia",
            26,
        )
    )
    # a half-round of wood with the knives held to its face
    x, z = 962.6, 530.6
    arc = [
        (x + 1.6 - 3 * math.cos(t), z + 3.4 * math.sin(t))
        for t in (math.pi * (i / 10 - 0.5) for i in range(11))
    ]
    o.append(
        plate(
            "knife block",
            [*arc, (x + 2.6, z + 3.4), (x + 2.6, z - 3.4)],
            y + 0.6,
            y + 8.2,
            "teak",
        )
    )
    o.append(
        lathe(
            "foot", x + 0.4, z, [(3.6, y), (3.6, y + 0.6), (0.05, y + 0.65)], "teak", 20
        )
    )
    for k, (blade, grip) in enumerate(
        ((7.4, 4.6), (6.6, 4.4), (5, 3.8), (6.8, 4.6), (4, 3.4))
    ):
        t = math.pi * ((k + 0.7) / 5.4 - 0.5) * 0.9
        kx, kz = x + 1.6 - 3.2 * math.cos(t), z + 3.6 * math.sin(t)
        turn_ = math.degrees(math.atan2(math.sin(t), -math.cos(t)))
        low = y + 8.6 - blade
        o += [
            box("blade", kx, kz, 0.14, 1.3, low, low + blade, "polished", rot=turn_),
            box(
                "grip",
                kx,
                kz,
                0.7,
                0.95,
                low + blade,
                low + blade + grip,
                "leather",
                rot=turn_,
            ),
        ]
    return o + jug(963, 538.4)


def spun_up(objects, x, y, degrees):
    """Leans what stands against the north wall back toward it, about its foot."""
    m = (
        Matrix.Translation((x * IN, 0, y * IN))
        @ Matrix.Rotation(math.radians(degrees), 4, "Y")
        @ Matrix.Translation((-x * IN, 0, -y * IN))
    )
    for o in objects:
        o.data.transform(m)
    return objects


def jug(x, z):
    """HAY's jug: cream, painted with rows of blue-haired faces."""
    y = 36
    body = [
        (1.9, 0),
        (2.5, 0.6),
        (2.75, 1.8),
        (2.75, 3.4),
        (2.4, 4.6),
        (1.75, 5.6),
        (1.6, 6.4),
        (2, 7.5),
    ]
    r_at = lambda h: next(
        a + (b - a) * (h - p) / (q - p)
        for (a, p), (b, q) in zip(body, body[1:])
        if p <= h <= q
    )
    band = lambda p, q: [
        (r_at(p), y + p),
        *((r, y + h) for r, h in body if p < h < q),
        (r_at(q), y + q),
    ]
    o = [
        lathe("jug", x, z, band(p, q), mat, 26)
        for p, q, mat in (
            (0, 3.6, "cobalt"),
            (3.6, 4.2, "glaze"),
            (4.2, 5.9, "cobalt"),
            (5.9, 7.1, "glaze"),
            (7.1, 7.5, "cobalt"),
        )
    ]
    o.append(
        lathe(
            "mouth",
            x,
            z,
            [(2, y + 7.5), (1.8, y + 7.45), (1.4, y + 6.2), (0.05, y + 6)],
            "glaze",
            26,
        )
    )
    for h, r, count, shift in ((1.7, 1.05, 7, 0), (4.95, 0.62, 7, 0.5)):
        for k in range(count):
            a = math.tau * (k + shift) / count
            c, s = math.cos(a), math.sin(a)
            d = r_at(h) - (0.12 if h < 3 else 0.02)
            tilt = 0 if h < 3 else 0.45
            o.append(
                spin(
                    "face",
                    (x + d * c, z + d * s, y + h),
                    (c, s, tilt),
                    [(r, 0), (r * 0.94, 0.2), (0.05, 0.24)],
                    "glaze",
                    12,
                )
            )
            if h < 3:
                e = d + 0.26
                for u, v, w, t, mat in (
                    (-0.38, 0.2, 0.26, 0.14, "cobalt"),
                    (0.38, 0.2, 0.26, 0.14, "cobalt"),
                    (0, -0.48, 0.34, 0.14, "lip pink"),
                ):
                    o.append(
                        quad(
                            "features",
                            [
                                (
                                    x + e * c - s * (u + p),
                                    z + e * s + c * (u + p),
                                    y + h + v + q,
                                )
                                for p, q in (
                                    (-w / 2, -t / 2),
                                    (w / 2, -t / 2),
                                    (w / 2, t / 2),
                                    (-w / 2, t / 2),
                                )
                            ],
                            (c, s, 0),
                            mat,
                        )
                    )
    return o + tube(
        "handle",
        rounded(
            [
                (x, z + 1.7, y + 6.7),
                (x, z + 4, y + 6.8),
                (x, z + 4, y + 3.6),
                (x, z + 2.5, y + 2.6),
            ],
            1.2,
        ),
        0.32,
        "cobalt",
        14,
    )


def display(x, z, face=136):
    """Google's Nest Hub, turned to whoever is cooking."""
    c, s = math.cos(math.radians(face)), math.sin(math.radians(face))
    foot = spun(
        [plate("foot", oblong(x - 0.9, z, 2.4, 4.4, 1), 36, 37.9, "plastic", 0.4, 2)],
        x,
        z,
        face,
    )
    px, pz, y = x + 0.9 * c, z + 0.9 * s, 36.35
    return foot + [
        leaning("frame", px, pz, y, 7, 4.7, 0.4, 20, face, "white"),
        leaning(
            "screen",
            px + 0.24 * c,
            pz + 0.24 * s,
            y + 0.42,
            6.2,
            3.85,
            0.04,
            20,
            face,
            "screen",
        ),
    ]


def pepper_mill(x, z):
    return [
        lathe(
            "mill",
            x,
            z,
            [(1, 36), (1, 43), (0.8, 43.2), (0.8, 43.8), (0.05, 43.9)],
            "steel",
            28,
        ),
        *tube(
            "crank",
            [(x, z, 43.8), (x + 0.4, z + 0.3, 44.4), (x + 3.2, z + 1.6, 44.7)],
            0.13,
            "matte black",
            10,
        ),
        lathe(
            "grip",
            x + 3.2,
            z + 1.6,
            [(0.5, 44.6), (0.6, 45.2), (0.05, 45.8)],
            "matte black",
            16,
        ),
    ]


def ball(name, x, z, y, r, mat, sides=22):
    return lathe(
        name,
        x,
        z,
        [
            (r * math.sin(t), y - r * math.cos(t))
            for t in (math.pi * (i + 0.02) / 11 for i in range(11))
        ]
        + [(0.02, y + r)],
        mat,
        sides,
    )


def fruit(x, z):
    """What he keeps by the fridge, in a bowl."""
    y = 36
    o = [
        lathe(
            "bowl",
            x,
            z,
            [
                (2.4, y),
                (2.6, y + 0.3),
                (4.8, y + 1.6),
                (5.9, y + 3.2),
                (5.7, y + 3.3),
                (4.4, y + 1.9),
                (0.05, y + 0.9),
            ],
            "maple",
            30,
        )
    ]
    for a, r, h, size, mat in (
        (0.2, 3, 3.2, 1.5, "tangerine"),
        (1.4, 3.1, 3.3, 1.45, "tangerine"),
        (2.6, 3, 3.2, 1.5, "tangerine"),
        (3.9, 2.9, 3.5, 1.8, "pomegranate"),
        (5.2, 3, 3.5, 1.75, "pomegranate"),
        (0.9, 0.7, 4.7, 1.5, "tangerine"),
        (2.9, 1, 4.9, 1.45, "tangerine"),
    ):
        o.append(
            ball("fruit", x + r * math.cos(a), z + r * math.sin(a), y + h, size, mat)
        )
    for k in range(3):
        d = 0.75 * (k - 1)
        o += tube(
            "banana",
            curve(
                [
                    (x + 3.2 - 0.3 * k, z + 1.8 + d, y + 7.8),
                    (x + 1.2, z + 1.5 + d, y + 7),
                    (x - 1, z + 1.3 + d, y + 6.4),
                    (x - 3, z + 1.5 + d, y + 6.5),
                    (x - 4.4, z + 1.8 + d, y + 7.2),
                ],
                4,
            ),
            0.58,
            "banana",
            12,
        )
    return o


def cutlery(x, z):
    """An oak caddy with a dowel for a handle."""
    y = 36
    o = [
        tub("caddy", x, z, 10, 5, 0.1, y, y + 4.6, 0.4, "maple", 1),
        strut(
            "dowel", (x - 4.7, z, y + 8), (x + 4.7, z, y + 8), 0.36, 0.36, "maple", 14
        ),
    ]
    o += [
        box("post", x + s * 4.5, z, 0.35, 0.35, y + 4.6, y + 8.4, "matte black")
        for s in (-1, 1)
    ]
    rng = random.Random(3)
    for k in range(11):
        u = x - 3.9 + 7.8 * k / 10
        w = z + rng.uniform(-1.2, 1.2)
        o.append(
            strut(
                "fork",
                (u, w, y + 0.6),
                (
                    u + rng.uniform(-0.9, 0.9),
                    w + rng.uniform(-0.5, 0.5),
                    y + rng.uniform(6.4, 7.4),
                ),
                0.13,
                0.32,
                "polished",
                10,
            )
        )
    return o


def mug(x, z):
    y = 36
    return [
        lathe(
            "coaster",
            x,
            z,
            [(1.7, y), (1.7, y + 0.4), (0.05, y + 0.45)],
            "matte black",
            18,
        ),
        lathe(
            "mug",
            x,
            z,
            [
                (1.4, y + 0.5),
                (1.5, y + 0.8),
                (1.5, y + 4.3),
                (1.35, y + 4.3),
                (1.3, y + 1.2),
                (0.05, y + 1.1),
            ],
            "cobalt",
            20,
        ),
        *tube(
            "handle",
            rounded(
                [
                    (x, z - 1.4, y + 3.7),
                    (x, z - 2.6, y + 3.6),
                    (x, z - 2.6, y + 1.7),
                    (x, z - 1.4, y + 1.5),
                ],
                0.6,
            ),
            0.22,
            "cobalt",
            12,
        ),
    ]


# ---- the bar stools
def stool(x, z, rot, cloth_, wire):
    """West Elm's Slope: one upholstered shell whose back runs down into its sides, on bent wire that meets in a spine on the floor. The sitter looks toward +z."""
    line = curve(
        [
            (9.6, 24.5),
            (8.6, 25.4),
            (5, 25),
            (0, 24.1),
            (-4.4, 24.3),
            (-6.8, 25.8),
            (-8.2, 28.8),
            (-9.4, 32.4),
            (-10.3, 35.8),
        ],
        6,
    )
    nv = 20
    n = len(line)
    rows = []
    for i, (f, y) in enumerate(line):
        t = i / (n - 1)
        half = (
            7.9 + 1.7 * math.sin(math.pi * min(1, t * 1.5))
            if t < 0.67
            else 9.6 - 1.7 * ((t - 0.67) / 0.33) ** 1.4
        )
        # the back's top corners are rounded off
        near = min(1.3, 0.59 * (n - 1 - i))
        half -= 1.3 - math.sqrt(1.3**2 - (1.3 - near) ** 2)
        climb = 4.4 * math.exp(-(((t - 0.52) / (0.27 if t < 0.52 else 0.2)) ** 2))
        wrap = 2.2 * max(0, min(1, (t - 0.45) / 0.3)) * (1 - max(0, t - 0.7))
        row = []
        for k in range(nv + 1):
            v = 2 * k / nv - 1
            e = abs(v) ** 2.6
            back = 2.6 * max(0, 1 - t / 0.2) ** 1.5 * abs(v) ** 3
            row.append(
                (
                    x + v * half,
                    z + f + wrap * e - back,
                    y + climb * e,
                )
            )
        rows.append(row)
    bm = bmesh.new()
    U = [[bm.verts.new(at(*p)) for p in row] for row in rows]
    for p, q in zip(U, U[1:]):
        for k in range(nv):
            bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bm.normal_update()
    up = 1 if U[1][nv // 2].normal.z > 0 else -1
    # its padding thins toward the edges
    thick = lambda i, k: (
        1.4
        * (1 - 0.7 * abs(2 * k / nv - 1) ** 5)
        * min(1, 0.4 + 0.25 * min(i, n - 1 - i))
    )
    D = [
        [
            bm.verts.new(v.co - v.normal * up * thick(i, k) * IN)
            for k, v in enumerate(row)
        ]
        for i, row in enumerate(U)
    ]
    for p, q in zip(D, D[1:]):
        for k in range(nv):
            bm.faces.new((p[k], q[k], q[k + 1], p[k + 1]))
    # where the back turns into the seat the padding would fold over itself
    fold = [v for row in D[n // 4 : 3 * n // 4] for v in row[1:-1]]
    for _ in range(12):
        bmesh.ops.smooth_vert(
            bm,
            verts=fold,
            factor=0.5,
            use_axis_x=True,
            use_axis_y=True,
            use_axis_z=True,
        )
    for p, q in ((U[0], D[0]), (U[-1], D[-1])):
        for k in range(nv):
            bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    for k in (0, nv):
        for i in range(n - 1):
            bm.faces.new((U[i][k], U[i + 1][k], D[i + 1][k], D[i][k]))
    o = [finish(bm, "seat", cloth_, True)]
    for s in (-1, 1):
        o += tube(
            "wire",
            rounded(
                [
                    (x + s * 6.4, z - 5, 23.6),
                    (x + s * 8.8, z - 11.4, 0.8),
                    (x + s * 0.45, z - 5.4, 0.8),
                    (x + s * 0.45, z + 3.2, 0.8),
                    (x + s * 8.8, z + 9.4, 0.8),
                    (x + s * 7.2, z + 6.6, 24.2),
                ],
                1.8,
                6,
            ),
            0.32,
            wire,
            12,
        )
    k = (9 - 0.8) / 23.4
    o += tube(
        "foot rest",
        [
            (x - 8.8 + 1.6 * k, z + 9.4 - 2.8 * k, 9),
            (x + 8.8 - 1.6 * k, z + 9.4 - 2.8 * k, 9),
        ],
        0.3,
        wire,
        12,
    )
    return spun(o, x, z, rot)


STOOLS = (
    (877.6, 484.6, 4, "navy", "navy frame"),
    (902, 487.2, -2, "shell pink", "pink frame"),
    (926.2, 487.4, 2, "ochre", "ochre frame"),
    (951.4, 487.4, -3, "slate blue", "slate frame"),
)


# ---- Chance's corner, by the deck door
def food_station():
    """His striped mat, two bowls, the scale, and the container his food is kept in, tipped toward whoever fills it."""
    x0, x1 = 942.6, 966.2
    o = []
    edges = (389.6, 396.4, 404.4, 411, 418, 424.6)
    for (a, b), mat in zip(
        zip(edges, edges[1:]), ("maroon", "sky", "royal", "maroon", "sky")
    ):
        o.append(box("mat", (x0 + x1) / 2, (a + b) / 2, x1 - x0, b - a, 0.3, 0.55, mat))
    # the paw prints at its wall side
    for x, z, r, mat in (
        (961, 393.4, 1.5, "royal"),
        (958.4, 400.6, 1.7, "royal"),
        (962.6, 414.2, 1.6, "navy"),
        (957.4, 421.4, 1.2, "royal"),
    ):
        for dx, dz, k in (
            (0, 0, 1),
            (-1.35, -0.9, 0.42),
            (-1.6, 0, 0.45),
            (-1.35, 0.9, 0.42),
        ):
            o.append(quad_disc("print", x + dx * r, z + dz * r, 0.57, r * k, mat))
    for x, z, out, within in (
        (957.6, 397.4, "matte black", "bowl coral"),
        (960.2, 407.6, "glaze", "bowl red"),
    ):
        o += [
            lathe(
                "bowl",
                x,
                z,
                [(2.9, 0.55), (3.2, 0.8), (3.15, 2.9), (2.95, 3.05)],
                out,
                24,
            ),
            lathe(
                "inside",
                x,
                z,
                [(2.95, 3.05), (2.7, 2.9), (2.5, 1.5), (0.05, 1.3)],
                within,
                24,
            ),
        ]
    o += [
        plate("scale", oblong(961.4, 420.6, 8.6, 6.4, 0.6, 3), 0.6, 1.2, "lime"),
        box("scale display", 964.2, 420.6, 1.4, 3, 1.2, 1.24, "tin"),
        *F.register(962.2, 431.6, "z", "nickel"),
    ]
    return o + vault_bin(959.8, 451.8)


def quad_disc(name, x, z, y, r, mat, n=10):
    return sheet(
        name,
        lambda u, v: (u, v, y),
        [
            [
                (x + r * math.cos(t), z + r * math.sin(t))
                for t in (math.tau * i / n for i in range(n))
            ]
        ],
        (0, 0, 1),
        mat,
    )


def vault_bin(x, z):
    """Gamma2's Vittles Vault, 12 by 20 by 17 inches: a white tub whose neck and screw lid look up and toward the door."""
    rings = []
    for inset, y in ((0.8, 0.3), (0, 1.1), (0, 13.6), (1, 14.8)):
        rings.append(
            [
                (a, b, y)
                for a, b in oblong(x, z + 2.4, 12 - 2 * inset, 13.4 - 2 * inset, 1.6, 4)
            ]
        )
    bm = bmesh.new()
    V = [[bm.verts.new(at(*p)) for p in r] for r in rings]
    for a, b in zip(V, V[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]))
    bm.faces.new(V[0])
    bm.faces.new(V[-1])
    o = [finish(bm, "bin", "plastic", True)]
    o[0].data.set_sharp_from_angle(angle=math.radians(40))
    way = (0, -0.77, 0.64)
    foot = (x, z - 1.6, 7.4)
    o += [
        spin("neck", foot, way, [(5.6, 0), (5.7, 4.6), (5.3, 6.8)], "plastic", 28),
        spin(
            "lid",
            foot,
            way,
            [
                (5.9, 6.4),
                (6, 6.6),
                (6, 8),
                (5.6, 8.3),
                (4.6, 8.3),
                (4.5, 7.7),
                (0.05, 7.7),
            ],
            "plastic",
            32,
        ),
    ]
    c = lambda t: (foot[0] + way[0] * t, foot[1] + way[1] * t, foot[2] + way[2] * t)
    a, b = c(8), c(8)
    o += [
        strut(
            "grip", (x - 4.4, a[1], a[2]), (x + 4.4, b[1], b[2]), 0.5, 0.5, "plastic", 6
        ),
    ]
    for s in (-1, 1):
        run = Run(x + s * 6, (s, 0), x)
        o += outlined(run, z - 1.4, z + 6.4, 3.4, 11.6, 0.3)[:]
    for p in o[-8:]:
        p.data.materials[0] = material("plastic line")
    return o


# ---- the pantry
SHELVES = (15.4, 28.4, 40.4, 53, 65.6)


def pantry():
    """Five wire shelves across a closet two feet deep, tidied to plain tins, a basket and two bottles, with its door ajar."""
    x0, x1, z0, z1 = 750.6, 786.4, 519.8, 535.4
    o = []
    n = round(x1 - x0)
    for y in SHELVES:
        # wires an inch apart run front to back and turn down over the lip, welded to rods
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            path = [(x, z1, y - 0.03), (x, z0, y - 0.03), (x, z0, y - 1.55)]
            o += tube("wire", rounded(path, 0.3, 3), 0.075, "wire", 8)
        o += [
            strut("rod", (x0, z, y + h), (x1, z, y + h), 0.12, 0.12, "wire", 10)
            for z, h in (
                (z0 + 0.19, -0.2),
                (z0 + 0.19, -1.45),
                (z0 + 5.4, -0.2),
                (z1 - 0.2, -0.2),
            )
        ]
        o += [
            box("bracket", x, z0 + 0.6, 0.5, 1.4, y - 1.9, y + 0.3, "wire")
            for x in (x0 + 0.2, x1 - 0.2)
        ]
    rng = random.Random(11)
    mats = ("tin", "glaze", "kraftish", "slate blue", "garnet", "sage")
    for y, spots in (
        (SHELVES[1], (754, 757.6, 761.2, 764.8, 768.4, 774, 778)),
        (SHELVES[3], (756, 760, 772, 776, 780)),
    ):
        for x in spots:
            for z in (523, 526.8):
                h = rng.choice((4.4, 4.4, 5.6))
                o.append(
                    lathe(
                        "tin",
                        x,
                        z,
                        [
                            (1.5, y + 0.05),
                            (1.5, y + h),
                            (1.35, y + h),
                            (1.35, y + h - 0.15),
                            (0.05, y + h - 0.15),
                        ],
                        rng.choice(mats[:3]),
                        24,
                    )
                )
    for x, w, h, mat in (
        (754.6, 6, 8, "glaze"),
        (763, 5, 9.6, "tin"),
        (770, 6, 7, "glaze"),
    ):
        o.append(
            plate(
                "canister",
                oblong(x, 526, w, 6, 1, 3),
                SHELVES[4] + 0.05,
                SHELVES[4] + h,
                mat,
                0.3,
                2,
            )
        )
    for x, w, h in ((757, 9, 5.6), (772, 11, 5.6)):
        y = SHELVES[2]
        o.append(tub("basket", x, 526, w, 10, 1.2, y + 0.05, y + h, 0.5, "sisal"))
    y = SHELVES[0]
    o += [
        plate(
            "basket",
            oblong(762.4, 526.6, 14.6, 10.6, 1.6, 4),
            y + 0.05,
            y + 7.2,
            "basket",
        ),
        plate(
            "lid",
            oblong(762.4, 526.6, 15.2, 11.2, 1.8, 4),
            y + 7.2,
            y + 8.2,
            "basket",
            0.3,
            2,
        ),
    ]
    for x, z in ((776, 524), (780.6, 526)):
        o.append(
            lathe(
                "bottle",
                x,
                z,
                [
                    (1.45, y + 0.05),
                    (1.5, y + 7.2),
                    (0.6, y + 9),
                    (0.5, y + 12),
                    (0.05, y + 12.05),
                ],
                "bottle",
                26,
            )
        )
    a, w = PANTRY[0], PANTRY[2]
    o += F.six_panel(a + 1.3, 507.3, w - 0.8, 79.6, -15)
    return (
        o
        + doorway(a, a + w, 508.9, 513.1, 80, -1, 3.2)
        + casing("x", a + 0.4, a + w - 0.4, 513.1, 1, 79.6, 2.6)
    )


def doorway(a0, a1, z0, z1, head, sign, wide):
    """Trim round a doorway through a wall that runs along x, on its face toward `sign`, and boards lining it from z0 to z1."""
    z = (z0 + z1) / 2
    d = z1 - z0
    return casing(
        "x", a0 + 0.4, a1 - 0.4, z0 if sign < 0 else z1, sign, head - 0.4, wide
    ) + [
        box("jamb", a0 + 0.2, z, 0.4, d, 0.3, head, "trim"),
        box("jamb", a1 - 0.2, z, 0.4, d, 0.3, head, "trim"),
        box("jamb", (a0 + a1) / 2, z, a1 - a0, d, head - 0.4, head, "trim"),
    ]


def trim():
    """Doorways, outlets and switches."""
    o = hung("east", casing("x", 817.6, 849.5, EAST, -1, 80.4, 3.6))
    o += [
        *(
            box("jamb", x + s * 0.3, 633.55, 0.62, 1.9, 0.3, 80.8, "trim")
            for x, s in ((817.6, -1), (849.5, 1))
        ),
        box("jamb", 833.55, 633.55, 33.1, 1.9, 80.4, 80.8, "trim"),
    ]
    o += hung(
        "west",
        doorway(778.2, 809.8, 466.6, 468.6, 80, 1, 2.9)
        + switches("x", 813.4, 468.6, 1, 46),
    )
    o += hung("south", casing("z", 469.6, 505.9, HALL, 1, 80, 2.9))
    o += hung(
        "west",
        switches("x", 920.4, WEST, 1, 44.4)
        + [box("outlet", 920.4, WEST + 0.2, 2.8, 0.4, 12, 16.6, "white")],
    )
    o += hung("north", [box("outlet", NORTH - 0.2, 484, 0.4, 2.8, 11, 15.6, "white")])
    t = 968.12
    o += hung(
        "north",
        [
            box("outlet", t - 0.15, z, 0.3, w, 43, 47.6, "white")
            for z, w in ((512.8, 2.8), (595.2, 4.6), (608.8, 2.8))
        ],
    )
    o += hung(
        "east",
        [box("outlet", x, 631.55, 2.8, 0.3, 43, 47.6, "white") for x in (909.4, 947.6)]
        + switches("x", 855.6, EAST, -1, 46),
    )
    return o


PALETTE["kraftish"] = ((0.34, 0.22, 0.12), 0.8)
CLEAR = []
# fewer lose the slats and break up what stands on the counters
FAR_TRIANGLES = 26000
FAR_KEEPS = ("joinery line",)


def furnish(main):
    keep = ceiling() + glass_wall() + deck_door() + sink_window() + trim() + pantry()
    keep += cabinets() + tower() + peninsula() + counters() + splash()
    keep += ovens() + dishwasher() + fridge() + trash_can()
    keep += toaster_oven() + kettle(797.6, 566.6) + mug(796, 577) + espresso_machine()
    keep += cooktop() + pan(896.6, 505.4) + pepper_mill(874, 498.4)
    keep += sink() + faucet(964.4, 561.4) + by_the_sink() + left_of_the_sink()
    keep += (
        display(945, 508)
        + rice_cooker(954, 613.4)
        + cutlery(927.6, 624.6)
        + fruit(904.6, 618)
    )
    oven = Run(814.6, (1, 0), 790.5)
    keep += towel(oven, 527, 534.4, 3.1, 41, 13, 9, "sage") + towel(
        oven, 515, 524, 3.1, 41, 15, 11, "apricot", 2
    )
    keep += towel(NORTH_RUN, 583.6, 589.6, 2.85, 30.1, 14, 10, "waffle", 1) + towel(
        NORTH_RUN, 591, 598, 2.85, 30.1, 12, 9, "indigo", 3
    )
    for spot in STOOLS:
        keep += stool(*spot)
    keep += food_station()
    for held, dark, clear in (chandelier(), sink_light()):
        keep += held + dark
        CLEAR.extend(clear)
    glows = []
    for held, glowing, _ in (
        *(pendant(x, z) for x, z, _ in LAMPS["pendants"]),
        ceiling_panel(),
    ):
        keep += held
        glows += glowing
    mine = lambda name: [
        f for f in main["fixtures"] if f["entity"] == "light.kitchen_" + name
    ]
    L.lamps["light.kitchen_pendants"] = [L.measured(f) for f in mine("pendants")]
    (panel,) = mine("ceiling_light")
    L.lamps[panel["entity"]] = [
        L.emitter(
            "AREA",
            panel,
            panel["high"],
            energy=panel["watts"],
            shape="RECTANGLE",
            size=46 * IN,
            size_y=8 * IN,
        )
    ]
    return keep, glows, [], {}


def panes():
    return CLEAR
