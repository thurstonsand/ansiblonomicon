"""The powder room, from Thurston's scan and photos: a vanity under a framed mirror at one end, a toilet under five leaf prints at the other."""

import furniture as F
import lights as L
from kit import *
from main_bath import cloth, facing, lit

PALETTE.update(
    {
        "bronze, north": PALETTE["bronze"],
        "dark, north": PALETTE["dark"],
        **{f"trim, {wall}": PALETTE["trim"] for wall in ("south", "north", "west")},
        "granite": ((0.76, 0.67, 0.53), 0.2),
        "plaid": ((0.40, 0.022, 0.03), 1),
        "cherry": ((0.105, 0.032, 0.018), 0.4),
        "espresso": ((0.03, 0.015, 0.011), 0.35),
        "holder": ((0.022, 0.016, 0.014), 0.4),
        "sconce": ((0.013, 0.010, 0.009), 0.4),
        "beaded": ((0.012, 0.0065, 0.0055), 0.4),
        "glazing": ((0.60, 0.59, 0.56), 0.9),
        "roll": ((0.84, 0.83, 0.80), 1),
        "pier trim": ((0.84, 0.84, 0.81), 0.5),
        "copper": ((0.11, 0.045, 0.025), 0.4),
        "iron": ((0.016, 0.010, 0.008), 0.4),
        "porcelain": ((0.84, 0.84, 0.82), 0.15),
        "steel": ((0.34, 0.335, 0.32), 0.35),
        "barnwood": ((0.17, 0.085, 0.045), 0.9),
        "paper": ((0.74, 0.70, 0.64), 1),
        "sage": ((0.105, 0.175, 0.14), 1),
        "eucalyptus": ((0.27, 0.36, 0.30), 1),
        "amber": ((0.10, 0.04, 0.012), 0.2),
        "clear": ((0.42, 0.38, 0.31), 0.2),
        "gilt": ((0.52, 0.34, 0.12), 0.3),
        "soap": ((0.62, 0.115, 0.05), 0.5),
        "tissue": ((0.66, 0.10, 0.17), 0.8),
        "poppy": ((0.72, 0.27, 0.05), 1),
        "lilac": ((0.24, 0.16, 0.38), 1),
        "petal": ((0.58, 0.31, 0.33), 1),
        "keys": ((0.30, 0.31, 0.32), 0.8),
    }
)
TALL = 95
SOUTH, NORTH, WEST, EAST = 750.4, 786.6, 540.8, 632.6
ROOM = [[SOUTH, WEST, NORTH - SOUTH, EAST - WEST]]
FLOORS = [[SOUTH, WEST, NORTH - SOUTH, EAST - WEST]]
A, B, HEAD = 576.6, 600.3, 80
# the foyer draws the whole depth of the doorway, so only a hair of it is this room's
OPENINGS = [([SOUTH - 0.04, A, 0.04, B - A], 0, HEAD)]
# the page lowers what is past these with its wall; the vanity ends just inside them
EDGES = [SOUTH + 0.15, NORTH - 0.15, WEST + 1.5, EAST - 0.3]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
OPEN_BACKS = True
NEAR = 14
FAR_TRIANGLES = 1400
C = 768.6  # the middle of the sink, mirror and sconce
REACH = 5.2  # from there to each of the sconce's bells
VANITY = "light.main_floor_hall_bath_vanity_lights"
GLASS = (C, 10.7, 42.8, 70)
MIRRORS = {
    "normal": [0, -1],
    "at": EAST - 1.0,
    "corner": 0.2,
    "panes": [GLASS],
}
TOP, FRONT = 34.4, 609.8  # the counter


def loops(name, rings, mat, cap=True, smooth=False, sharp=40):
    """Skins closed outlines of (x, z, y) points, each with as many as the next."""
    bm = bmesh.new()
    R = [[bm.verts.new(at(*p)) for p in ring] for ring in rings]
    n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap:
        bm.faces.new(R[-1])
    o = finish(bm, name, mat, smooth)
    if smooth:
        o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def skirting():
    """Tall baseboard with a stepped cap and a shoe at the floor, mitred in the corners. It stands taller than a lowered wall, so each run goes down with its own."""
    shape = [(1.4, 0.3), (1.3, 0.8), (0.85, 1.15), (0.85, 5.6)]
    shape += [(1.15, 5.9), (1.05, 6.4), (0.6, 6.8), (0.5, 7.3), (0.05, 7.5)]
    end = FRONT + 1.5
    lines = (
        ((SOUTH, WEST), (SOUTH, A - 3.9), (1, 0), 1, 0, "south"),
        ((SOUTH, B + 3.9), (SOUTH, end), (1, 0), 0, 0, "south"),
        ((SOUTH, WEST), (NORTH, WEST), (0, 1), 1, 1, "west"),
        ((NORTH, WEST), (NORTH, end), (-1, 0), 1, 0, "north"),
    )
    o = []
    for (x0, z0), (x1, z1), (nx, nz), m0, m1, wall in lines:
        ax, az = (1, 0) if nz else (0, 1)
        P = lambda x, z, k, out, y: (
            x + nx * out + ax * k * out,
            z + nz * out + az * k * out,
            y,
        )
        o += [
            quad(
                "skirting",
                [
                    P(x0, z0, m0, a, p),
                    P(x1, z1, -m1, a, p),
                    P(x1, z1, -m1, b, q),
                    P(x0, z0, m0, b, q),
                ],
                (nx, nz, 0.3),
                f"trim, {wall}",
            )
            for (a, p), (b, q) in zip(shape, shape[1:])
        ]
    return o


def casing():
    """Stepped trim round the doorway, on the wall it goes down with."""
    # sloped edges light with the faces beside them; square ones would be a few texels wide
    shape = [
        (0, 0.02),
        (0.6, 0.75),
        (1.5, 0.75),
        (1.6, 1.05),
        (2.8, 1.05),
        (3, 1.6),
    ]
    runs = [
        [
            (SOUTH + out, z, y)
            for z, y in (
                (A - far, 0.3),
                (A - far, HEAD + far),
                (B + far, HEAD + far),
                (B + far, 0.3),
            )
        ]
        for far, out in [*shape, (3.3, 1.6), (4.2, 0.15)]
    ]
    bm = bmesh.new()
    rows = [[bm.verts.new(at(*p)) for p in run] for run in runs]
    for a, b in zip(rows, rows[1:]):
        for i in range(3):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    return [facing(finish(bm, "casing", "pier trim"), 1, 0, 0)]


# ---- the vanity
def raised(x0, x1, y0, y1, z, wide=2):
    """A cabinet door facing -z: a flat frame, a stepped edge, and a raised field."""
    steps = [(0, 0), (0, 0.75), (wide, 0.75), (wide + 0.25, 0.4), (wide + 0.55, 0.25)]
    steps += [(wide + 0.75, 0.25), (wide + 2, 0.62)]
    return loops(
        "door",
        [
            [
                (x, z - out, y)
                for x, y in (
                    (x0 + i, y0 + i),
                    (x1 - i, y0 + i),
                    (x1 - i, y1 - i),
                    (x0 + i, y1 - i),
                )
            ]
            for i, out in steps
        ],
        "cherry",
    )


def vanity():
    face = FRONT + 1.6
    mid = (SOUTH + NORTH) / 2
    wide = NORTH - SOUTH - 0.4
    under = TOP - 1.25
    o = [
        box("case", mid, (face + EAST) / 2, wide, EAST - face, 2.2, 28, "cherry"),
        box("face", mid, face + 0.4, wide, 0.8, 27.9, under, "cherry"),
        box("kick", mid, face + 1.6, wide, 1, 0.3, 2.3, "espresso"),
        box("panel", mid, face - 0.35, 31.6, 0.7, 27.6, 32.4, "cherry"),
        raised(752.9, 767.3, 4.6, 26.4, face),
        raised(769.7, 784.1, 4.6, 26.4, face),
    ]
    # solid ends either side of the basin, which show when their wall is lowered
    o += [
        box("end", x, (face + EAST) / 2, 4, EAST - face, 28, under, "cherry")
        for x in (SOUTH + 2.2, NORTH - 2.2)
    ]
    for x in (766.1, 770.9):
        o += [
            strut(
                "rose",
                (x, face - 0.7, 24.9),
                (x, face - 0.95, 24.9),
                0.62,
                0.55,
                "bronze",
                12,
            ),
            strut(
                "stem",
                (x, face - 0.9, 24.9),
                (x, face - 1.4, 24.9),
                0.2,
                0.2,
                "bronze",
                6,
            ),
            strut(
                "knob",
                (x, face - 1.3, 24.9),
                (x, face - 1.75, 24.9),
                0.3,
                0.62,
                "porcelain",
                8,
            ),
            strut(
                "knob",
                (x, face - 1.75, 24.9),
                (x, face - 2.15, 24.9),
                0.62,
                0.3,
                "porcelain",
                8,
            ),
        ]
    # one slab with a hole, since strips meeting edge to edge bake a dark line
    hx, hz = (C - 8.6, C + 8.6), (614.4, 625.6)
    xs, zs = (
        (SOUTH + 0.2, *hx, NORTH - 0.2),
        (FRONT + 0.25, *hz, EAST - 0.1),
    )
    bm = bmesh.new()
    grid = [[bm.verts.new(at(x, z, TOP)) for x in xs] for z in zs]
    solid = [
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        for j in range(3)
        for i in range(3)
        if (i, j) != (1, 1)
    ]
    for v in bmesh.ops.extrude_face_region(bm, geom=solid, use_keep_orig=True)["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = under * IN
    # the front edge is eased
    lip = [bm.verts.new(at(x, FRONT, y)) for y in (TOP - 0.25, under) for x in xs[::3]]
    bm.faces.new((lip[0], lip[1], lip[3], lip[2]))
    bm.faces.new((lip[0], lip[1], *reversed(grid[0])))
    o.append(finish(bm, "counter", "granite"))
    back, side, high = EAST - 0.45, FRONT + 0.2, TOP + 4.1
    o.append(box("splash", mid, back, wide, 0.8, TOP, high, "granite"))
    o += [
        box("splash", x, (side + back) / 2, 0.8, back - side, TOP, high, "granite")
        for x in (SOUTH + 0.6, NORTH - 0.6)
    ]
    cz, w, d = sum(hz) / 2, hx[1] - hx[0], hz[1] - hz[0]
    rings = [
        [(x, z, y) for x, z in oblong(C, cz, w - 2 * i, d - 2 * i, r, 4)]
        for i, y, r in (
            (-0.2, under, 0.6),
            (0.2, under - 2, 1),
            (1, under - 4, 1.6),
            (2.4, under - 4.7, 1.8),
        )
    ]
    o += [
        facing(loops("basin", rings, "porcelain", smooth=True, sharp=70), 0, 0, 1),
        lathe(
            "drain",
            C,
            cz,
            [(1.1, under - 4.65), (1, under - 4.5), (0.3, under - 4.55)],
            "bronze",
            14,
        ),
    ]
    return o + faucet(C, 628.4, TOP)


def faucet(x, z, y):
    """Oil-rubbed bronze centerset: two bell-footed levers and a high arc on one plate, copper showing at the wear."""
    arc = [(0, 0.4), (0, 4)] + [
        (-2.1 + 2.1 * math.cos(t), 4.3 + 2.1 * math.sin(t))
        for t in (math.pi * i / 8 for i in range(9))
    ]
    o = tube(
        "spout", [(x, z + a, y + h) for a, h in [*arc, (-4.3, 3.5)]], 0.5, "iron", 10
    )
    o += [
        plate("plate", oblong(x, z, 6.9, 2.2, 1.05, 5), y, y + 0.6, "iron"),
        lathe(
            "foot",
            x,
            z,
            [(1, y + 0.6), (0.85, y + 1.3), (0.58, y + 2.4), (0.62, y + 2.7)],
            "iron",
            14,
        ),
    ]
    for s in (-1, 1):
        c = x + s * 2.35
        o += [
            lathe(
                "bell",
                c,
                z,
                [
                    (1, y + 0.6),
                    (0.95, y + 1.2),
                    (0.55, y + 2.1),
                    (0.62, y + 2.4),
                    (0.3, y + 2.9),
                ],
                "iron",
                14,
            ),
            strut(
                "lever",
                (c, z, y + 2.45),
                (c + s * 2.2, z - 0.2, y + 2.7),
                0.26,
                0.36,
                "iron",
                8,
            ),
            strut(
                "tip",
                (c + s * 2.2, z - 0.2, y + 2.7),
                (c + s * 2.4, z - 0.2, y + 2.7),
                0.37,
                0.3,
                "copper",
                8,
            ),
        ]
    return o


def mirror():
    """A deep scooped frame, near black with a line of beads beside the glass. The page draws what the glass shows."""
    x, half, y0, y1 = GLASS
    wide = 3.6
    shape = [(wide, 0), (wide, 1.5), (3.1, 2.1), (2.7, 2.1), (1.9, 1.55), (1.2, 1.45)]
    shape += [(1.05, 1.2), (0.35, 1.2), (0.2, 1.4), (0, 1.3), (0, 0.4)]
    ring = lambda out, up: [
        (a, EAST - up, b)
        for a, b in (
            (x - half - out, y0 - out),
            (x + half + out, y0 - out),
            (x + half + out, y1 + out),
            (x - half - out, y1 + out),
        )
    ]
    o = [
        loops("frame", [ring(*s) for s in shape], "beaded", False),
        quad(
            "glass",
            [
                (x + sx * half, EAST - 0.45, y)
                for sx, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))
            ],
            (0, -1, 0),
            "glazing",
        ),
    ]
    bm = bmesh.new()
    m, r = 0.7, 0.33
    (left, right), (low, high) = (x - half - m, x + half + m), (y0 - m, y1 + m)
    spots = []
    for a, b, line in (
        (left, right, lambda t: (t, low)),
        (left, right, lambda t: (t, high)),
        (low, high, lambda t: (left, t)),
        (low, high, lambda t: (right, t)),
    ):
        n = round((b - a) / 0.76)
        spots += [line(a + (b - a) * i / n) for i in range(1, n)]
    for u, v in spots:
        turns = [math.tau * k / 6 for k in range(6)]
        foot, crest = (
            [
                bm.verts.new(
                    at(u + q * math.cos(t), EAST - 1.2 - d, v + q * math.sin(t))
                )
                for t in turns
            ]
            for q, d in ((r, 0), (r * 0.7, 0.24))
        )
        for k in range(6):
            bm.faces.new((foot[k], foot[(k + 1) % 6], crest[(k + 1) % 6], crest[k]))
        bm.faces.new(crest)
    beads = finish(bm, "beads", "beaded", True)
    return [*o, facing(beads, 0, -1, 0)]


def sconce():
    """A bronze bar with turned finials, which two frosted bells hang from."""
    y, z, half = 78.9, EAST - 5.4, REACH
    along = lambda n, x0, x1, r0, r1, sides=12: strut(
        n, (x0, z, y), (x1, z, y), r0, r1, "sconce", sides
    )
    out = lambda n, z0, z1, r0, r1, h=78, k=78: strut(
        n, (C, z0, h), (C, z1, k), r0, r1, "sconce", 24
    )
    o = [
        out("plate", EAST - 0.1, EAST - 0.8, 2.9, 2.75),
        out("plate", EAST - 0.8, EAST - 1.1, 2.3, 1.9),
        out("arm", EAST - 1, EAST - 2, 1.1, 0.5),
        out("arm", EAST - 1.8, z, 0.42, 0.42, 78, y),
        along("bar", C - half, C + half, 0.42, 0.42),
        along("hub", C - 0.95, C + 0.95, 0.68, 0.68),
        along("ring", C - 1.15, C - 0.9, 0.8, 0.8),
        along("ring", C + 0.9, C + 1.15, 0.8, 0.8),
    ]
    for s in (-1, 1):
        c = C + s * half
        o += [
            along("ring", c - s * 1.15, c - s * 0.85, 0.6, 0.6),
            along("finial", c + s * 0.5, c + s * 0.95, 0.3, 0.52),
            along("finial", c + s * 0.95, c + s * 1.75, 0.52, 0.08),
            lathe(
                "cup",
                c,
                z,
                [
                    (1.55, y - 1.65),
                    (1.5, y - 0.95),
                    (0.75, y - 0.7),
                    (0.7, y + 0.35),
                    (0.35, y + 0.65),
                    (0.55, y + 1.3),
                    (0.1, y + 1.7),
                ],
                "sconce",
                16,
            ),
        ]
    return o


BELL = [(1.5, 77.3), (1.72, 76.8), (1.9, 76.2), (2.03, 75.5), (2.13, 74.8)]
BELL += [(2.21, 74), (2.29, 73.2), (2.38, 72.6), (2.62, 72.25), (2.65, 71.8)]
BULB = [
    (0.6, 77.2),
    (0.75, 76),
    (1.1, 75),
    (1.2, 74),
    (1.1, 73.1),
    (0.7, 72.5),
    (0.05, 72.3),
]
WATTS = 0.7  # each bulb
DEEP = 13  # how much brighter the glass is than drawn, so the page shows its shape and not one flat white


def bells(main):
    """The sconce's open frosted shades and the bulbs inside, which the page lights."""
    f = next(f for f in main["fixtures"] if f["entity"] == VANITY)
    spots = [(f["x"] + s * REACH, f["y"]) for s in (-1, 1)]
    L.lamps[VANITY] = [
        L.emitter(
            "POINT", {**f, "x": x, "y": z}, 74, shadow_soft_size=1.1 * IN, energy=WATTS
        )
        for x, z in spots
    ]
    # inverse square inches from the bulb, softened by the frosting, plus what bounces round inside; 1.1 makes the upper wall as bright as in his photo
    level = [r / (r * r + (y - 74) ** 2 + 1) ** 1.5 for r, y in BELL]
    level = [1.1 * (v + 0.04) / IN**2 / DEEP for v in level]
    n, sets = 24, ([], [])
    turns = [math.tau * i / n for i in range(n)]
    for x, z in spots:
        rings = [
            [(x + r * math.cos(t), z + r * math.sin(t), y) for t in turns]
            for r, y in BELL
        ]
        shade = loops("bell", rings, "shade", False, True, 60)
        sets[0].append(F.glowing(shade, [v for v in level for _ in turns]))
        bulb = lathe("bulb", x, z, BULB, "shade", 14)
        sets[1].append(F.glowing(bulb, [300] * len(bulb.data.vertices)))
    shades, bulbs = (lit(VANITY, pieces)[0] for pieces in sets)
    bulbs.hide_render = True
    L.papers[VANITY] = (*L.paper(shades, WATTS * DEEP), 20, 50)
    return [shades, bulbs]


# ---- on the counter
def bloom(name, spots, r, mat):
    """Tight little flower heads, all in one mesh."""
    bm = bmesh.new()
    for x, z, y in spots:
        made = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r * IN)
        for v in made["verts"]:
            v.co = v.co * (0.8 + 0.5 * (17.3 * (x + y) % 1)) + at(x, z, y)
    return finish(bm, name, mat, True)


def flowers(x, z, y):
    """Dried statice in an amber hourglass vase."""
    o = [
        lathe(
            "vase",
            x,
            z,
            [
                (0.75, y),
                (1, y + 0.4),
                (0.95, y + 1.3),
                (0.5, y + 1.9),
                (0.85, y + 2.5),
                (0.75, y + 3.1),
                (0.6, y + 3.2),
            ],
            "amber",
            16,
        )
    ]
    heads = {"lilac": [], "petal": []}
    stems = (
        (2.6, -0.9, 6.4, "lilac"),
        (3.1, 0, 8.2, "lilac"),
        (1.7, 0.4, 7.4, "lilac"),
        (0.4, 0, 8.8, "petal"),
        (-0.8, -0.7, 7.2, "petal"),
        (-1.6, 0.3, 8, "petal"),
        (-0.4, -1.4, 5.8, "petal"),
        (1.4, -1.2, 5.2, "petal"),
        (-1.9, -0.5, 5.9, "petal"),
    )
    for k, (u, v, h, mat) in enumerate(stems):
        base, tip = (x, z, y + 2.6), (x + u, z + v, y + 3 + h)
        o.append(strut("stem", base, tip, 0.07, 0.06, "leaf", 4))
        for i in range(7):
            t, a = 1 - 0.06 * i, 2.4 * i + k
            reach = 0.1 + 0.11 * i
            heads[mat].append(
                (
                    base[0] + (tip[0] - base[0]) * t + reach * math.cos(a),
                    base[1] + (tip[1] - base[1]) * t + reach * math.sin(a),
                    base[2] + (tip[2] - base[2]) * t,
                )
            )
    return o + [bloom("flowers", s, 0.29, m) for m, s in heads.items()]


def counter():
    y = TOP
    o = flowers(777.6, 628.6, y)
    # reed diffuser
    x, z = 782.6, 628.4
    o += [
        plate("bottle", oblong(x, z, 3.1, 1.9, 0.3, 2), y, y + 2.3, "amber"),
        plate("bottle", oblong(x, z, 3.1, 1.9, 0.3, 2), y + 2.3, y + 3.6, "clear"),
        lathe("collar", x, z, [(0.62, y + 3.6), (0.62, y + 4.6)], "gilt", 14),
    ] + [
        strut(
            "reed",
            (x - 0.1 * u, z, y + 4.2),
            (x + u, z + v, y + 9.6),
            0.09,
            0.09,
            "dark",
            5,
        )
        for u, v in ((1.9, -0.6), (1.2, 0.9), (-1.3, 0.3), (-0.6, -1.1))
    ]
    # hand soap
    x, z = 760.6, 628
    o += [
        lathe(
            "soap",
            x,
            z,
            [(1.2, y), (1.3, y + 0.2), (1.3, y + 1)],
            "white",
            20,
        ),
        lathe("label", x, z, [(1.31, y + 0.9), (1.31, y + 4.1)], "soap", 20),
        lathe(
            "soap",
            x,
            z,
            [
                (1.3, y + 4),
                (1.28, y + 4.5),
                (0.7, y + 5.1),
                (0.62, y + 5.2),
                (0.62, y + 5.8),
                (0.2, y + 5.9),
                (0.2, y + 6.8),
            ],
            "white",
            20,
        ),
        strut(
            "pump",
            (x + 0.3, z + 0.2, y + 6.8),
            (x - 0.7, z - 1.2, y + 6.65),
            0.34,
            0.2,
            "white",
            8,
        ),
    ]
    # tissues, in a box of big flowers
    x, z, s = 754.7, 627.6, 4.3
    o.append(box("tissues", x, z, s, s, y, y + 4.8, "tissue"))
    dots = [(-1.2, 3.7, 0.8), (0.9, 2.9, 1), (-0.9, 1.4, 1), (1.3, 0.9, 0.7)]
    ring = [(math.cos(math.tau * i / 8), math.sin(math.tau * i / 8)) for i in range(8)]
    for k, (u, h, r) in enumerate(dots):
        for size, lift, mat in (
            (r, 0.03, ("poppy", "petal", "paper", "poppy")[k]),
            (r * 0.4, 0.05, "tissue"),
        ):
            spots = [(u + size * a, y + h + size * b) for a, b in ring]
            west = [(x + a, z - s / 2 - lift, b) for a, b in spots]
            north = [(x + s / 2 + lift, z + a, b) for a, b in spots]
            o += [
                facing(patch("print", [west], mat), 0, -1, 0),
                facing(patch("print", [north], mat), 1, 0, 0),
            ]
    rows = [
        [
            (
                x - 1.3 * w + 2.6 * w * i / 8,
                z + 0.35 * math.sin(i * 1.6 + 2 * t) * (0.4 + t),
                y + 4.7 + 3.4 * t - 1.1 * t * abs(i / 4 - 1.2),
            )
            for i in range(9)
        ]
        for t, w in ((0, 0.75), (0.35, 0.8), (0.7, 0.75), (1, 0.45))
    ]
    o.append(cloth("tissue", rows, "white"))
    return o + towel(781.5)


def towel(x):
    """The plaid hand towel, folded lengthwise and laid over the counter's edge."""
    half, o = 3.3, []
    for k, (lift, back, drop) in enumerate(((0.32, 619.6, 8.6), (0.62, 619.2, 7.6))):
        run = [(back, TOP + 0.03), (back + 0.25, TOP + lift * 0.6), (back, TOP + lift)]
        run += [(back - 3, TOP + lift), (back - 6, TOP + lift)]
        run += [
            (
                FRONT + 0.3 - (0.3 + lift) * math.sin(t),
                TOP - 0.3 + (0.3 + lift) * math.cos(t),
            )
            for t in (math.pi / 2 * i / 5 for i in range(6))
        ]
        run += [(FRONT - lift, TOP - 0.3 - drop * i / 5) for i in range(1, 6)]
        run += [(FRONT - lift + 0.28, TOP - 0.2 - drop)]
        o.append(
            facing(
                cloth(
                    "towel",
                    [
                        [
                            (
                                x + half * (i / 4 - 1) * (1 - 0.02 * k),
                                z,
                                y
                                + (
                                    0.06 * math.sin(i * 1.3 + z) if y > TOP + 0.1 else 0
                                ),
                            )
                            for i in range(9)
                        ]
                        for z, y in run
                    ],
                    "plaid",
                ),
                0,
                -1,
                1,
            )
        )
    return o


# ---- the toilet end
def oval(x, z, long, wide, n=40):
    """A bowl's outline, its round end toward +z and squarer at the hinge."""
    o = []
    for t in (math.tau * i / n for i in range(n)):
        c, s = math.cos(t), math.sin(t)
        near = c > 0
        o.append(
            (
                x + wide * math.copysign(abs(s) ** (1 if near else 0.7), s),
                z + long * c * (1 if near else 0.88),
            )
        )
    return o


def toilet(x):
    """White two-piece toilet with a TOTO Washlet A100, lid down: 20 7/8 in long, 15 3/8 across the seat, 5 1/2 high at the back, its controls on an arm at the sitter's right."""
    front = 571
    level = lambda ring, y, tilt=0: [
        (a, b, y + tilt * (front - b) / 21) for a, b in ring
    ]
    bowl = loops(
        "bowl",
        [
            level(oval(x, 556, 10, 5), 0.3),
            level(oval(x, 556, 9.9, 4.9), 1.6),
            level(oval(x, 556.2, 9.3, 4.3), 5),
            level(oval(x, 557.8, 10.2, 4.9), 8.6),
            level(oval(x, 559.6, 11, 6.4), 11.6),
            level(oval(x, 560.1, 10.8, 7.1), 13.6),
            level(oval(x, 560.1, 10.6, 7), 14.4),
        ],
        "porcelain",
        smooth=True,
        sharp=50,
    )
    seat = loops(
        "seat",
        [
            level(oval(x, 560.4, 10.1, 6.9), 14.3),
            level(oval(x, 560.4, 10.6, 7.65), 14.9),
            level(oval(x, 560.4, 10.6, 7.65), 15.4, 0.7),
            level(oval(x, 560.4, 10.1, 7.2), 15.7, 0.7),
        ],
        "white",
        smooth=True,
        sharp=50,
    )
    lid = loops(
        "lid",
        [
            level(oval(x, 560.4, 10.2, 7.25), 16.2, 0.7),
            level(oval(x, 560.4, 10.6, 7.65), 16.4, 0.75),
            level(oval(x, 560.4, 10.5, 7.6), 17.1, 0.9),
            level(oval(x, 560.3, 10, 7.1), 17.6, 1),
            level(oval(x, 560.1, 8.4, 5.7), 17.85, 1.1),
            level(oval(x, 560.1, 3.4, 2.3), 18, 1.15),
        ],
        "white",
        smooth=True,
        sharp=60,
    )
    tank = lambda grow, y: [
        (a, b, y) for a, b in oblong(x, 546.4, 16.6 + grow, 8 + grow * 0.6, 1.8, 4)
    ]
    o = [
        bowl,
        seat,
        lid,
        box("washlet", x, 552.9, 15.2, 5.6, 14.6, 19.8, "white", 1.2, 4),
        box("deck", x, 549.4, 10.5, 9, 8.6, 14.5, "porcelain", 0.8),
        loops(
            "tank",
            [tank(-1.4, 14.4), tank(-0.6, 17), tank(0, 27.6)],
            "porcelain",
            smooth=True,
            sharp=50,
        ),
        plate(
            "tank lid", oblong(x, 546.5, 17.6, 8.9, 2, 5), 27.6, 29.2, "porcelain", 0.5
        ),
        strut("lever", (x - 6, 550.3, 25), (x - 6, 551, 25), 0.6, 0.5, "bronze", 10),
        strut(
            "lever", (x - 5.8, 551, 25), (x - 8.6, 551.3, 24.7), 0.26, 0.36, "bronze", 8
        ),
    ]
    # the arm leans toward the sitter; its keys are a quiet grey, unlettered
    ax, a0, a1 = x - 9.55, 549.6, 561.4
    y = lambda z: 17.9 - 0.09 * (z - a0)
    top = [oblong(ax, (a0 + a1) / 2, 3.5 - i, a1 - a0 - i, 0.7, 3) for i in (0, 0, 0.3)]
    o += [
        loops(
            "arm",
            [
                [(p, q, y(q) + h) for p, q in ring]
                for ring, h in zip(top, (-1.7, -0.2, 0))
            ],
            "white",
        ),
        box("neck", x - 7.6, 552.6, 2.4, 3, 15, 16.8, "white"),
    ]
    keys = [(-0.75, q, 0.95, 0.95) for q in (559.9, 558.3, 556.7, 555.1)]
    keys += [(0.75, q, 0.5, 0.5) for q in (559.3, 558.3, 557.3, 556.3, 555.3)]
    keys += [(-0.5, 552.6, 0.7, 0.5), (0.5, 552.6, 0.7, 0.5)]
    o.append(
        facing(
            patch(
                "keys",
                [
                    [
                        (ax + u + i * w / 2, q + j * d / 2, y(q + j * d / 2) + 0.05)
                        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    for u, q, w, d in keys
                ],
                "keys",
            ),
            0,
            0,
            1,
        )
    )
    return o


def step_bin(x, z):
    """Simplehuman's 10 litre butterfly bin, 7.8 in by 15.6 by 13.7: brushed steel, black rim and foot, a lid split down the middle, its round end toward +z."""
    r = 3.8
    outline = lambda g: [
        (x + r + g, z - 7 - g),
        *(
            (x + (r + g) * math.cos(t), z + 3.2 + (r + g) * math.sin(t))
            for t in (math.pi * i / 14 for i in range(15))
        ),
        (x - r - g, z - 7 - g),
    ]
    half = lambda s: (
        [
            (x + s * max(0.06, s * (p - x)), q)
            for p, q in outline(-0.55)
            if s * (p - x) > -0.01
        ]
        + [(x + s * 0.06, z - 6.45)]
    )
    ends = {1: half(1), -1: half(-1)}
    ends[-1] = [ends[-1][-1], *ends[-1][:-1]]
    return [
        plate("bin", outline(-0.1), 1.6, 12.8, "steel"),
        plate("foot", outline(0), 0.3, 1.9, "dark"),
        plate("rim", outline(0.05), 12.6, 13.4, "dark"),
        *(plate("lid", e, 13.3, 13.7, "steel") for e in ends.values()),
        box("pedal", x, z + 7.6, 3.4, 1.9, 1, 1.4, "steel"),
        box("arch", x, z + 6.9, 4.4, 0.5, 0.4, 3, "dark"),
    ]


def brushes():
    """The toilet brush in its caddy, and a plunger, in the corner under the switches."""
    x, z = 753.9, 545.6
    p, q = 758, 546.4
    return [
        lathe(
            "caddy", x, z, [(1.8, 0.3), (1.9, 0.6), (1.5, 1.6), (1.2, 4)], "white", 18
        ),
        strut("brush", (x, z, 3.6), (x + 0.1, z - 1.6, 21.5), 0.42, 0.34, "white", 8),
        lathe(
            "cup",
            p,
            q,
            [(2.9, 0.3), (2.95, 1), (2.6, 3.2), (1.5, 4.6), (0.7, 5.4), (0.6, 6.4)],
            "dark",
            22,
        ),
        strut("handle", (p, q, 6), (p, q - 1, 19.5), 0.45, 0.45, "steel", 10),
        strut("grip", (p, q - 1, 19.4), (p, q - 1.3, 23.8), 0.5, 0.72, "dark", 10),
        strut("grip", (p, q - 1.3, 23.8), (p, q - 1.35, 24.4), 0.72, 0.45, "dark", 10),
    ]


def fittings():
    """What hangs on the door's wall, and the outlets: bronze, but for the white one behind the bin."""
    o = []
    for z in (564.4, 570.6):
        lean = 1 if z < 567 else -1
        o += [
            strut(
                "rose", (SOUTH, z, 26.8), (SOUTH + 0.4, z, 26.8), 1.1, 1, "holder", 16
            ),
            strut(
                "rose",
                (SOUTH + 0.4, z, 26.8),
                (SOUTH + 1.1, z, 26.8),
                0.8,
                0.38,
                "holder",
                12,
            ),
            strut(
                "post",
                (SOUTH + 1, z, 26.8),
                (SOUTH + 2.7, z, 26.8),
                0.3,
                0.36,
                "holder",
                8,
            ),
            strut(
                "post",
                (SOUTH + 2.6, z, 26.8),
                (SOUTH + 3.5, z, 26.8),
                0.52,
                0.45,
                "holder",
                10,
            ),
            strut(
                "bar",
                (SOUTH + 3.1, z, 26.8),
                (SOUTH + 3.1, z + lean * 0.9, 26.8),
                0.3,
                0.3,
                "holder",
                8,
            ),
        ]
    o.append(
        strut(
            "roll",
            (SOUTH + 3.1, 565.3, 26.1),
            (SOUTH + 3.1, 569.7, 26.1),
            1.95,
            1.95,
            "roll",
            24,
        )
    )
    o += [
        box("switches", SOUTH + 0.4, 562.9, 0.4, 4.9, 42.3, 47.4, "holder"),
        box("switches", SOUTH + 0.65, 562.9, 0.25, 4.1, 42.8, 46.9, "holder"),
    ]
    o += [
        box("toggle", SOUTH + 1, z, 0.7, 0.42, y, y + 0.75, "holder")
        for z, y in ((562, 44.4), (563.8, 44.8))
    ]
    x = NORTH - 0.4
    return [
        *o,
        box("outlet", x, 623.4, 0.4, 3, 42, 47, "bronze, north"),
        box("socket", x - 0.2, 623.4, 0.2, 1.4, 43, 46, "dark, north"),
        *F.outlet(779.6, WEST + 0.4, "x"),
    ]


# ---- the prints
def patch(name, polygons, mat):
    """Flat shapes in one mesh."""
    bm = bmesh.new()
    for p in polygons:
        bm.faces.new([bm.verts.new(at(*v)) for v in p])
    for f in bm.faces:
        f.normal_update()
    me = bpy.data.meshes.new(name)
    first = bm.faces[:][0].normal.copy() if len(bm.faces) else None
    for f in bm.faces:
        if f.normal.dot(first) < 0:
            f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


def prints():
    """Five rustic frames joined as one, holding watercolor leaves: a branch, a wreath, eucalyptus and white blossom."""
    deep, wood = 0.85, 0.95
    frames = (
        (755.9, 764.8, 56, 62.8),
        (758.9, 764.4, 48.4, 56.3),
        (764.5, 773, 53.7, 64.6),
        (772.8, 779.5, 60.2, 69),
        (772.7, 780.3, 54.9, 60.5),
    )
    o, art = [], {}
    z = WEST + 0.2 + deep / 2
    for x0, x1, y0, y1 in frames:
        o += [
            box("rail", (x0 + x1) / 2, z, x1 - x0, deep, y, y + wood, "barnwood")
            for y in (y0, y1 - wood)
        ] + [
            box(
                "stile",
                x + wood / 2,
                z,
                wood,
                deep,
                y0 + wood,
                y1 - wood,
                "barnwood",
            )
            for x in (x0, x1 - wood)
        ]
        i = wood - 0.02
        o.append(
            quad(
                "print",
                [
                    (x, WEST + 0.4, y)
                    for x, y in (
                        (x0 + i, y0 + i),
                        (x1 - i, y0 + i),
                        (x1 - i, y1 - i),
                        (x0 + i, y1 - i),
                    )
                ],
                (0, 1, 0),
                "paper",
            )
        )

    def shape(mat, points, lift=0.45):
        art.setdefault(mat, []).append([(x, WEST + lift, y) for x, y in points])

    def leaf(x, y, turn, long, mat, fat=0.34, lift=0.47):
        c, s = math.cos(turn), math.sin(turn)
        w = long * fat / 2
        shape(
            mat,
            [
                (x + long * u * c - w * v * s, y + long * u * s + w * v * c)
                for u, v in (
                    (0, 0),
                    (0.3, -0.85),
                    (0.62, -0.8),
                    (1, 0),
                    (0.62, 0.8),
                    (0.3, 0.85),
                )
            ],
            lift,
        )

    def sprig(points, long, mats, fat=0.34, spread=0.75, every=5):
        line = curve(points, 6)
        for (a, b), (p, q) in zip(line, line[1:]):
            t = math.atan2(q - b, p - a)
            u, v = -0.05 * math.sin(t), 0.05 * math.cos(t)
            shape(
                "sage", [(a - u, b - v), (p - u, q - v), (p + u, q + v), (a + u, b + v)]
            )
        for k, i in enumerate(range(2, len(line), every)):
            (a, b), (p, q) = line[i - 1], line[i]
            t = math.atan2(q - b, p - a)
            size = long * (1 - 0.35 * i / len(line))
            for s in (-1, 1):
                leaf(
                    p,
                    q,
                    t + s * spread,
                    size,
                    mats[(k + (s > 0)) % len(mats)],
                    fat,
                    0.46 + 0.01 * (k % 4) + 0.004 * s,
                )
        p, q = line[-1]
        a, b = line[-2]
        leaf(p, q, math.atan2(q - b, p - a), long * 0.7, mats[0], fat, 0.51)

    def blossom(x, y, r):
        for k in range(5):
            leaf(x, y, math.tau * k / 5 + x, r, "white", 0.75, 0.53 + 0.003 * k)
        leaf(x - 0.12, y, 0, 0.24, "gilt", 1, 0.56)

    both = ("sage", "eucalyptus")
    sprig(
        [(757.5, 59.4), (759.4, 59.9), (761.4, 59.8), (762.8, 59.4)], 1.5, both, every=3
    )
    sprig([(761.8, 50.4), (761.5, 51.8), (761.9, 53.2), (762.2, 54)], 1.7, both, 0.42)
    for x, y in ((760.9, 52.6), (761.7, 52), (761.4, 53.4)):
        blossom(x, y, 0.62)
    # the wreath: two rows of leaves chasing each other round
    cx, cy, r = 768.75, 59.5, 2.45
    ring = [
        (math.cos(math.tau * i / 24), math.sin(math.tau * i / 24)) for i in range(25)
    ]
    for (a, b), (p, q) in zip(ring, ring[1:]):
        near, far = r - 0.12, r + 0.12
        band = [(near * a, near * b), (far * a, far * b), (far * p, far * q)]
        shape(
            "eucalyptus", [(cx + u, cy + v) for u, v in [*band, (near * p, near * q)]]
        )
    for i in range(34):
        t = math.tau * i / 34
        for s in (-1, 1):
            leaf(
                cx + r * math.cos(t),
                cy + r * math.sin(t),
                t + math.pi / 2 - s * (0.75 + 0.2 * math.sin(i * 2.3)),
                0.85 + 0.15 * math.sin(i * 1.7),
                both[(i + (s > 0)) % 2],
                0.42,
                0.46 + 0.012 * (i % 3) + 0.005 * s,
            )
    for a, b, c in (
        ((776.2, 61.6), (776, 63.4), (776.1, 65.4)),
        ((776.1, 62.8), (775.2, 64), (774.7, 65.2)),
        ((776, 62.8), (777, 63.9), (777.7, 65)),
    ):
        sprig([a, b, c], 0.95, ("eucalyptus", "eucalyptus", "sage"), 0.85, 1.1, 3)
    for x, y in ((775.3, 66), (776.2, 66.5), (777, 66), (775.8, 65.5), (776.7, 65.6)):
        blossom(x, y, 0.62)
    sprig(
        [(774.4, 56.1), (774.9, 57.2), (775.2, 58.2), (775.7, 58.9)],
        1.35,
        both,
        0.36,
        every=4,
    )
    return o + [facing(patch("leaves", p, m), 0, 1, 0) for m, p in art.items()]


def furnish(main):
    grille, _ = F.bath_fan(768.6, 557.6, TALL, along="z")
    return (
        [
            *skirting(),
            *casing(),
            *vanity(),
            *mirror(),
            *sconce(),
            *counter(),
            *toilet(767.7),
            *step_bin(780, 549.4),
            *brushes(),
            *fittings(),
            *prints(),
            *grille,
        ],
        bells(main),
        [],
        {},
    )
