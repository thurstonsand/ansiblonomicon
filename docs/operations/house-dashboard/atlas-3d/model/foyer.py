"""The foyer, from Thurston's scan and photos: the hall, the stairs, and everything in the open well up to the second floor's ceiling. The landing models only what stands on its own floor, so the page can show either room, or either floor, with nothing missing or drawn twice."""

import furniture as F
import lights as L
from kit import *
from mathutils.geometry import tessellate_polygon

HALL, TALL = 95, 203.5  # the ceilings of the hall and of the well
UP = 107  # the landing's floor
STEP = 526  # past here, toward the front door, there is nothing overhead until TALL
SOUTH, NORTH, FRONT = 614.6, 746.5, 703.8  # wall faces
FACE = FRONT - 0.12  # the front wall as drawn, a hair inside
LEDGE, EAVE, NICHE = (
    121,
    167.3,
    636.5,
)  # the alcoves' floors and ceilings, and where they begin
BACKS = (594.2, 767)  # their far walls
BEND, FOOT = (
    688,
    152,
)  # where their ceilings turn down, and how low they get at the front wall
VAULT = (680.7, 36)  # the barrel ceiling over the window: its middle and radius
GLASS = (680, 28, 113)  # the round-headed window: its middle, half width and sill
DOORWAY = (650.5, 709.5, 94)
HALF = (655.9, 659.8)  # the wall beside the stairs
RAIL = (524.6, 528.5)  # the wall along the landing's edge

ROOM = [
    [676, 369.6, 70.5, 334.2],
    [641, 380.4, 35, 43.2],
    [HALF[1], RAIL[1], 676 - HALF[1], FRONT - RAIL[1]],
    [SOUTH, 650, HALF[1] - SOUTH, FRONT - 650],
]
KITCHEN, POWDER, NOOK, CLOSET, BASEMENT, GARAGE, BEDROOM = (
    [NORTH, 469.6, 1.95, 36.3],
    [NORTH, 576.6, 3.9, 23.7],
    [NORTH, 640, 3.9, 61.2],
    [672.1, 452.5, 3.9, 23],
    [672.1, 488.5, 3.9, 32],
    [608.1, 659.5, 6.5, 33],
    [636, 386.5, 5, 32],
)
OPENINGS = [
    *((r, 0, 80) for r in (KITCHEN, POWDER, CLOSET, BASEMENT, GARAGE, BEDROOM)),
    (NOOK, 0, 81),
]
FLOORS = [
    [676, 373, 70.5, FRONT - 373],
    [641, 380.4, 35, 43.2],
    [HALF[1], RAIL[1], 676 - HALF[1], FRONT - RAIL[1]],
    [SOUTH, 644, HALF[1] - SOUTH, FRONT - 644],
    [DOORWAY[0], FRONT, DOORWAY[1] - DOORWAY[0], 4],
    KITCHEN,
    NOOK,
    BEDROOM,
]
EDGES = [617, 744.2, 382.8, 701.4]
ROOF = [TALL, HALL, 1000, STEP]  # so steep that it is a step
CANVAS = None
CROWN = 0
BENDS = ((), (STEP, NICHE))
RISE = UP  # from here up, the landing's view of the house draws this room too
FAR_TRIANGLES = 12000
WHITE = 2
CLOSE = True  # the landing's view shows this room's light version from near by

# the mirror leans back against the wall beside the stairs, its foot out in the hall
LEAN, GLASS_FOOT = 8, 675.6
MIRRORS = {
    "normal": [1, 0],
    "at": GLASS_FOOT,
    "lean": LEAN,
    "corner": 2.6,
    "panes": [[542.5, 10.1, 1.6, 64.4]],
}

PALETTE.update(
    {
        "paintwork": PALETTE["wall"],
        "vault": ((0.80, 0.78, 0.74), 0.9),
        "barrel": ((0.80, 0.78, 0.74), 0.9),
        "tread": ((0.59, 0.335, 0.17), 0.45),
        "cap": ((0.44, 0.245, 0.105), 0.45),
        "globe": ((0.95, 0.93, 0.88), 0.2),
        "iron": ((0.016, 0.017, 0.019), 0.35),
        "ashen": ((0.55, 0.49, 0.42), 0.55),
        "gilt": ((0.52, 0.36, 0.12), 0.35),
        "mirror": ((0.62, 0.61, 0.58), 0.9),
        "bamboo": ((0.62, 0.37, 0.16), 0.5),
        "cork": ((0.30, 0.155, 0.075), 0.8),
        "puffer": ((0.013, 0.013, 0.016), 0.5),
        "taupe": ((0.30, 0.205, 0.175), 1),
        "petal": ((0.46, 0.315, 0.30), 1),
        "brick": ((0.27, 0.088, 0.062), 1),
        "ink": ((0.022, 0.023, 0.028), 1),
        "sand": ((0.33, 0.185, 0.095), 1),
        "suede": ((0.27, 0.13, 0.055), 1),
        "dusk": ((0.10, 0.12, 0.15), 1),
        "teal": ((0.03, 0.12, 0.13), 1),
        "lining": ((0.025, 0.02, 0.018), 1),
        "tulip": ((0.55, 0.05, 0.03), 0.8),
        "screen": ((0.02, 0.022, 0.026), 0.1),
    }
)


def top(x, z):
    """How high the plan's walls run before something else takes over: the hall's ceiling, an alcove, or the wall above the front door."""
    if abs(z - FACE) < 0.05:
        return DOORWAY[2]
    if z < STEP or (640 < x < 680 and z < RAIL[1] + 0.5):
        return HALL
    return LEDGE if z > NICHE and (x > NORTH - 1 or x < SOUTH + 1) else TALL


# ---- shapes
def sheet(name, place, loops, normal, mat):
    """A flat face from outlines of (u, v) points: the first is its edge, the rest are holes in it. `place` turns a point into (x, z, y)."""
    flat = [[Vector((u, v, 0)) for u, v in loop] for loop in loops]
    points = [p for loop in loops for p in loop]
    bm = bmesh.new()
    verts = [bm.verts.new(at(*place(*p))) for p in points]
    for tri in tessellate_polygon(flat):
        try:
            f = bm.faces.new([verts[i] for i in tri])
        except ValueError:
            continue
        f.normal_update()
        if f.normal.dot(Vector((normal[0], -normal[1], normal[2]))) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


def slab(name, axis, a, b, loops, mat):
    """The same outlines given thickness from a to b. `axis` "x" stands across x, its points (z, y); "z" stands across z, its points (x, y)."""
    P = (
        (lambda t: lambda u, v: (t, u, v))
        if axis == "x"
        else (lambda t: lambda u, v: (u, t, v))
    )
    side = lambda s: (s, 0, 0) if axis == "x" else (0, s, 0)
    o = [
        sheet(name, P(a), loops, side(-1), mat),
        sheet(name, P(b), loops, side(1), mat),
    ]
    for loop in loops:
        bm = bmesh.new()
        near, far = ([bm.verts.new(at(*P(t)(*p))) for p in loop] for t in (a, b))
        n = len(loop)
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((near[i], near[k], far[k], far[i]))
        area = sum(
            p[0] * q[1] - q[0] * p[1] for p, q in zip(loop, [*loop[1:], loop[0]])
        )
        me_faces = list(bm.faces)
        for i, f in enumerate(me_faces):
            p, q = loop[i], loop[(i + 1) % n]
            # outward of a counterclockwise edge, inward of a hole
            s = (1 if area > 0 else -1) * (1 if loop is loops[0] else -1)
            u, v = s * (q[1] - p[1]), -s * (q[0] - p[0])
            f.normal_update()
            want = Vector((0, -u, v)) if axis == "x" else Vector((u, 0, v))
            if f.normal.dot(want) < 0:
                f.normal_flip()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        e = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(e)
        me.materials.append(material(mat))
        o.append(e)
    return o


def arched(c, r, foot, spring, steps=20):
    """A round-headed outline, counterclockwise from its bottom left."""
    return [
        (c - r, foot),
        (c + r, foot),
        *(
            (
                c + r * math.cos(math.pi * i / steps),
                spring + r * math.sin(math.pi * i / steps),
            )
            for i in range(steps + 1)
        ),
    ]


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


CHAIR_RAIL = [
    (0.3, 31.6),
    (0.9, 32),
    (0.9, 33.4),
    (1.5, 34),
    (2.2, 35.4),
    (2.2, 36.3),
    (0.2, 36.6),
]
SKIRTING = [(0.8, 0.3), (0.8, 4.2), (0.2, 5.2)]


def molding(profile, start, end, normal, ends=(0, 0), mat="trim"):
    """A strip along a wall from one plan point to another. An end of 1 is mitred into a corner of the room, -1 round one that juts out, 0 is cut square."""
    (x0, z0), (x1, z1), (nx, nz) = start, end, normal
    l = math.hypot(x1 - x0, z1 - z0)
    ax, az = (x1 - x0) / l, (z1 - z0) / l
    P = lambda last, out, y: (
        (x1 if last else x0) + nx * out + ax * out * (-ends[1] if last else ends[0]),
        (z1 if last else z0) + nz * out + az * out * (-ends[1] if last else ends[0]),
        y,
    )
    o = [
        quad(
            "molding",
            [P(0, a, p), P(1, a, p), P(1, b, q), P(0, b, q)],
            (nx * (q - p), nz * (q - p), a - b + 1e-4) if q > p else (nx, nz, 0.5),
            mat,
        )
        for (a, p), (b, q) in zip(profile, profile[1:])
    ]
    for last in (0, 1):
        if not ends[last]:
            s = 1 if last else -1
            face = [P(last, a, p) for a, p in profile]
            face += [P(last, 0, profile[-1][1]), P(last, 0, profile[0][1])]
            o.append(quad("end", face, (s * ax, s * az, 0), mat))
    return o


def casing(axis, a0, a1, face, sign, head, wide=3.6):
    """Stepped trim round a doorway from a0 to a1, on the wall at `face` that looks along `sign`. `axis` is the way the wall runs."""
    o = []
    # reaches a little into the opening, over the edge of what lines it
    for inset, out, t in ((-0.35, 0, 0.8), (wide * 0.5, 0.8, 0.7)):
        d = face + sign * (out + t / 2)
        for p, q, y0, y1 in (
            (a0 - wide, a0 - inset, 0.3, head + wide),
            (a1 + inset, a1 + wide, 0.3, head + wide),
            (a0 - inset, a1 + inset, head + inset, head + wide),
        ):
            m, w = (p + q) / 2, q - p
            o.append(
                box("casing", d, m, t, w, y0, y1, "trim")
                if axis == "z"
                else box("casing", m, d, w, t, y0, y1, "trim")
            )
    return o


# ---- the well
def shell():
    """Every surface the plan does not know: ceilings, the barrel vault, the alcoves, and the walls over the front door and beside the stairs."""
    c, r = VAULT
    m, w, sill = GLASS
    rim = w + 5  # the front wall ends just under the window's casing
    lean = [(BEND, EAVE), (FACE, FOOT)]
    south, north = BACKS
    flat = lambda x0, x1, z0, z1, y, n, mat: quad(
        "flat", [(x0, z0, y), (x1, z0, y), (x1, z1, y), (x0, z1, y)], (0, 0, n), mat
    )
    bow = [
        (
            c + r * math.cos(math.pi * i / 24),
            EAVE + r * math.sin(math.pi * i / 24),
        )
        for i in range(25)
    ]
    o = [
        flat(676, NORTH, 369.6, RAIL[0], HALL, -1, "vault"),
        flat(641, 676, 380.4, 423.6, HALL, -1, "vault"),
        flat(SOUTH, NORTH, RAIL[0], 634.8, TALL, -1, "vault"),
        flat(SOUTH, 672.5, 484.5, RAIL[0], TALL, -1, "vault"),
        # the face the hall sees, with the vault cut into it
        sheet(
            "brow",
            lambda x, y: (x, 634.8, y),
            [
                [
                    (SOUTH, EAVE),
                    (SOUTH, TALL),
                    (NORTH, TALL),
                    (NORTH, EAVE),
                    *bow,
                ]
            ],
            (0, -1, 0),
            "wall",
        ),
        # the front wall over the doors
        sheet(
            "front",
            lambda x, y: (x, FACE, y),
            [
                [
                    (SOUTH, DOORWAY[2]),
                    (NORTH, DOORWAY[2]),
                    (NORTH, LEDGE),
                    (north, LEDGE),
                    (north, FOOT),
                    (c + r, FOOT),
                    (c + r, EAVE),
                    (m + rim, EAVE),
                    (m + rim, sill - 4.6),
                    (m - rim, sill - 4.6),
                    (m - rim, EAVE),
                    (c - r, EAVE),
                    (c - r, FOOT),
                    (south, FOOT),
                    (south, LEDGE),
                    (SOUTH, LEDGE),
                ],
            ],
            (0, -1, 0),
            "wall",
        ),
        # the wall the stairs climb
        sheet(
            "stair wall",
            lambda z, y: (SOUTH + 0.12, z, y),
            [
                [
                    (650, 0.3),
                    (650, LEDGE),
                    (NICHE, LEDGE),
                    (NICHE, TALL),
                    (484.5, TALL),
                    (484.5, 98),
                    (532, 86),
                    (641, 2),
                ]
            ],
            (1, 0, 0),
            "wall",
        ),
    ]
    # and round the window's head
    arch = [
        (
            m + rim * math.cos(math.pi * i / 24),
            EAVE + rim * math.sin(math.pi * i / 24),
        )
        for i in range(25)
    ]
    o += [
        quad("front", [(x, FACE, y) for x, y in (*bow[i : i + 2], *arch[i : i + 2][::-1])], (0, -1, 0), "wall")
        for i in range(24)
    ]  # fmt: skip
    vault = bmesh.new()
    rows = [[vault.verts.new(at(x, z, y)) for x, y in bow] for z in (634.8, FACE)]
    for i in range(24):
        f = vault.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        f.normal_update()
        x, y = ((bow[i][k] + bow[i + 1][k]) / 2 for k in (0, 1))
        if f.normal.dot(Vector((c - x, 0, EAVE - y))) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new("barrel")
    vault.to_mesh(me)
    vault.free()
    for p in me.polygons:
        p.use_smooth = True
    barrel = bpy.data.objects.new("barrel", me)
    bpy.context.collection.objects.link(barrel)
    me.materials.append(material("barrel"))
    o.append(barrel)
    for inner, wall, back, s in (
        (c - r, SOUTH, south, 1),
        (c + r, NORTH, north, -1),
    ):
        x0, x1 = min(inner, back), max(inner, back)
        edge = wall + s * 0.12
        o += [
            flat(x0, x1, 634.8, BEND, EAVE, -1, "vault"),
            quad(
                "slope",
                [(x, z, y) for x, (z, y) in zip((x0, x1), (lean[0],) * 2)]
                + [(x1, *lean[1]), (x0, *lean[1])],
                (0, -0.7, -0.7),
                "barrel",
            ),
            quad(
                "wedge",
                [(inner, BEND, EAVE), (inner, FACE, FOOT), (inner, FACE, EAVE)],
                (s, 0, 0),
                "barrel",
            ),
            flat(min(edge, back), max(edge, back), NICHE, FACE, LEDGE, 1, "wall"),
            quad(
                "alcove",
                [
                    (back + s * 0.12, NICHE, LEDGE),
                    (back + s * 0.12, FACE, LEDGE),
                    (back + s * 0.12, FACE, FOOT),
                    (back + s * 0.12, BEND, EAVE),
                    (back + s * 0.12, NICHE, EAVE),
                ],
                (s, 0, 0),
                "wall",
            ),
            quad(
                "alcove",
                [
                    (edge, NICHE + 0.02, LEDGE),
                    (back, NICHE + 0.02, LEDGE),
                    (back, NICHE + 0.02, EAVE),
                    (edge, NICHE + 0.02, EAVE),
                ],
                (0, 1, 0),
                "wall",
            ),
        ]
    return o


def big_window():
    """The round-headed window over the front door, in a wide stepped casing: one molding from the glass out to the wall."""
    m, w, sill = GLASS
    steps = ((0, -5), (0, 0.8), (2.6, 0.8), (2.6, 1.6), (5.6, 1.6), (5.6, 0.1))
    o = loft(
        "casing",
        [
            [(x, FRONT - out, y) for x, y in arched(m, w + d, sill - d, EAVE)]
            for d, out in steps
        ],
        "trim",
        smooth=False,
        foot=False,
        head=False,
    )
    if sum(p.normal.y * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()  # toward the room
    return [o]


# ---- the stairs
CLIMB = UP / 14
FRONTS = [
    645.4, 635.3, 625.2, 615.1, 605, 594.9, 584.8, 574.8, 564.7, 554.7, 544.6, 534.6,
]  # fmt: skip
TURN = ((SOUTH, 499), (HALF[0], RAIL[0]))  # the slanted step at the top
cap_line = lambda z: 35.5 + 0.767 * (650.5 - z)


def stairs():
    a, b = SOUTH, HALF[0]
    mid, wide = (a + b) / 2, b - a
    o = []
    for i, z in enumerate(FRONTS):
        y = CLIMB * (i + 1)
        back = FRONTS[i + 1] if i + 1 < len(FRONTS) else None
        o.append(
            quad(
                "riser",
                [(a, z, y - CLIMB), (b, z, y - CLIMB), (b, z, y - 1), (a, z, y - 1)],
                (0, 1, 0),
                "trim",
            )
        )
        if back:
            o.append(
                box(
                    "tread", mid, (z + 1.1 + back) / 2, wide, z + 1.1 - back, y - 1, y,
                    "tread", 0.5, 3,
                )
            )  # fmt: skip
    y = CLIMB * 12
    (x0, z0), (x1, z1) = TURN
    o.append(
        plate(
            "tread",
            [(a, FRONTS[-1] + 1.1), (b, FRONTS[-1] + 1.1), (x1, z1), (x0, z0)],
            y - 1,
            y,
            "tread",
        )
    )
    y += CLIMB
    n = (z0 - z1, x1 - x0)  # toward whoever is climbing
    k = 1.1 / math.hypot(*n)
    o += [
        quad(
            "riser",
            [(x0, z0, y - CLIMB), (x1, z1, y - CLIMB), (x1, z1, y - 1), (x0, z0, y - 1)],
            (*n, 0),
            "trim",
        ),
        plate(
            "tread",
            [
                (x0, 484.4),
                (672.6, 484.4),
                (672.6, RAIL[0]),
                (x1 + n[0] * k + 1, z1),
                (x1, z1 + n[1] * k - 0.6),
                (x0, z0 + n[1] * k),
            ],
            y - 1,
            y,
            "tread",
        ),
        quad(
            "riser",
            [(a, 484.5, y), (672.5, 484.5, y), (672.5, 484.5, UP - 1), (a, 484.5, UP - 1)],
            (0, 1, 0),
            "trim",
        ),
        quad(
            "riser",
            [(672.2, 484.5, y), (672.2, RAIL[0], y), (672.2, RAIL[0], UP - 1), (672.2, 484.5, UP - 1)],
            (-1, 0, 0),
            "trim",
        ),
        box("nosing", (a + 676) / 2, 482.9, 676 - a, 5.2, UP - 1, UP + 0.3, "tread", 0.5, 3),
        box("nosing", 673.8, (485.5 + RAIL[0]) / 2, 4.8, RAIL[0] - 485.5, UP - 1, UP + 0.3, "tread", 0.5, 3),
    ]  # fmt: skip
    # white stringers up both sides
    nose = lambda z: CLIMB + 0.762 * (FRONTS[0] - z)
    band = [
        (651.5, 0.3),
        (651.5, 5.4),
        (645.5, nose(645.5) + 3),
        (535, nose(535) + 3.4),
        (524.6, CLIMB * 13 + 5.4),
        (524.6, CLIMB * 12 - 4),
        (535, CLIMB * 11 - 2),
        (641, 0.3),
    ]
    # the one on the outer wall runs on round the top
    y = CLIMB * 13
    outer = [
        *band[:4],
        (524.6, y + 5.4),
        (484.6, y + 5.4),
        (484.6, y),
        (498.5, y),
        (498.5, CLIMB * 12 - 1),
        *band[6:],
    ]
    for x, s, line in ((a, 1, outer), (b, -1, band)):
        o += slab("stringer", "x", *sorted((x + s * 0.1, x + s * 0.8)), [line], "trim")
    return o


def well_walls():
    """The wall beside the stairs, with two long slots in it, and the one along the landing, with a window over the hall. Both are capped in oak over a dark line."""
    x0, x1 = HALF
    z0, z1 = RAIL
    slot = lambda a, b: [
        (a, cap_line(a) - 22.5),
        (b, cap_line(b) - 22.5),
        (b, cap_line(b) - 14.5),
        (a, cap_line(a) - 14.5),
    ]
    corner = cap_line(z1) - 1.5
    o = slab(
        "half wall",
        "x",
        x0,
        x1,
        [
            [(z1, 0), (650, 0), (650, cap_line(650) - 1.5), (z1, corner)],
            slot(595.5, 636),
            slot(541.3, 580.4),
        ],
        "paintwork",
    )
    run = corner + 13.5
    o += slab(
        "balcony",
        "z",
        z0,
        z1,
        [
            [
                (x0, 0),
                (676, 0),
                (676, HALL),
                (NORTH, HALL),
                (NORTH, 141),
                (x0 + 16, 141),
                (x0 + 1.5, run - 11),
                (x0, run - 12.5),
            ],
            [(689.3, 117.3), (728.2, 117.3), (728.2, 132), (689.3, 132)],
        ],
        "paintwork",
    )

    def beam(line, out, wide, high, mat, across):
        """A flat rail following (run, height) points; `across` places it."""
        rings = []
        for i, (u, v) in enumerate(line):
            p = line[max(0, i - 1)]
            q = line[min(len(line) - 1, i + 1)]
            l = math.hypot(q[0] - p[0], q[1] - p[1])
            nu, nv = -(q[1] - p[1]) / l, (q[0] - p[0]) / l
            if nv < 0:
                nu, nv = -nu, -nv
            rings.append(
                [
                    across(u + nu * h, v + nv * h, out + s * wide / 2)
                    for h, s in ((0, -1), (high, -1), (high, 1), (0, 1))
                ]
            )
        return loft("cap", rings, mat, smooth=False)

    slope = [(651.4, cap_line(651.4) - 1.5), (z1 - 0.5, corner + 0.3)]
    level = [(x0 - 1, corner), (x0 + 1.5, run - 11), (x0 + 16, 141), (NORTH, 141)]
    along = lambda u, v, w: (w, u, v)
    side = lambda u, v, w: (u, w, v)
    mid, line = (x0 + x1) / 2, (z0 + z1) / 2
    lift = lambda path, h: [(u, v + h) for u, v in path]
    return o + [
        beam(slope, mid, 4.6, 0.7, "iron", along),
        beam(lift(slope, 0.8), mid, 6, 1.6, "cap", along),
        beam(level, line, 4.6, 0.7, "iron", side),
        beam(lift(level, 0.7), line, 6, 1.6, "cap", side),
    ]


# ---- trim and doors
def trim():
    o = []
    n, s, w = NORTH, 676, 3.6
    runs = [
        # the hall's north wall, broken by its doorways
        ((n, 373), (n, KITCHEN[1] - w), (-1, 0), (0, 0)),
        ((n, 505.9 + w), (n, 576.6 - w), (-1, 0), (0, 0)),
        ((n, 600.3 + w), (n, 640), (-1, 0), (0, -1)),
        ((n, 640), (750.4, 640), (0, 1), (-1, 0)),
        ((n, 701.2), (750.4, 701.2), (0, -1), (-1, 0)),
        ((n, 701.2), (n, FRONT), (-1, 0), (-1, 1)),
        # either side of the front door
        ((n, FRONT), (DOORWAY[1] + 5, FRONT), (0, -1), (1, 0)),
        ((DOORWAY[0] - 5, FRONT), (SOUTH, FRONT), (0, -1), (0, 1)),
        # the alcove by the bedroom, then back up the south side to the stairs
        ((641, 380.4), (s, 380.4), (0, 1), (1, -1)),
        ((s, 380.4), (s, 373), (1, 0), (-1, 0)),
        ((641, 423.6), (s, 423.6), (0, -1), (1, -1)),
        ((s, 423.6), (s, 452.5 - w), (1, 0), (-1, 0)),
        ((s, 475.5 + w), (s, 488.5 - w), (1, 0), (0, 0)),
        ((s, 520.5 + w), (s, RAIL[1]), (1, 0), (0, -1)),
        ((s, RAIL[1]), (HALF[1], RAIL[1]), (0, 1), (-1, 1)),
        ((HALF[1], RAIL[1]), (HALF[1], 650), (1, 0), (1, -1)),
        ((HALF[1], 650), (HALF[0], 650), (0, 1), (-1, 0)),
    ]
    for a, b, face, ends in runs:
        o += molding(CHAIR_RAIL, a, b, face, ends)
    # the plan's walls bring their own baseboards; these do not
    for i in (-3, -2, -1):
        a, b, face, ends = runs[i]
        o += molding(SKIRTING, a, b, face, ends)
    o += casing("z", 469.6, 505.9, n, -1, 80)
    o += casing("z", 576.6, 600.3, n, -1, 80)
    o += casing("z", 452.5, 475.5, s, 1, 80)
    o += casing("z", 488.5, 520.5, s, 1, 80)
    o += casing("z", 659.5, 692.5, SOUTH, 1, 80)
    o += casing("z", 386.5, 418.5, 641, 1, 80, 3.4)
    o += casing("x", DOORWAY[0], DOORWAY[1], FRONT, -1, DOORWAY[2], 5)
    # the undersides of the openings
    for (x, z, a, d), _, y in OPENINGS:
        o.append(
            quad(
                "head",
                [(x, z, y), (x + a, z, y), (x + a, z + d, y), (x, z + d, y)],
                (0, 0, -1),
                "trim" if y == 80 else "paintwork",
            )
        )
    return o


def doors():
    leaf = lambda x, z, w, rot: F.six_panel(x, z, w, 79.9, rot)
    return (
        leaf(674, 452.8, 22.4, 90)
        + leaf(674, 488.8, 31.4, 90)
        + leaf(748.4, 600, 23.2, -90)
        + leaf(612.6, 692.2, 32.4, -90)
        + [
            # stops behind the leaves, so no light shows round them
            box("stop", 673, 464, 0.4, 23, 0.3, 80, "trim"),
            box("stop", 673, 504.5, 0.4, 32, 0.3, 80, "trim"),
            box("stop", 749.5, 588.4, 0.4, 23.7, 0.3, 80, "trim"),
            box("stop", 611.6, 676, 0.4, 33, 0.3, 80, "trim"),
            box("threshold", 613.6, 676, 3, 33, 0.3, 1.2, "iron"),
            # the bedroom draws this jamb too, so it is lined
            *(
                quad(
                    "lining",
                    [(636, z, 0.3), (641, z, 0.3), (641, z, 80), (636, z, 80)],
                    (0, n, 0),
                    "trim",
                )
                for z, n in ((386.8, 1), (418.2, -1))
            ),
            box("lock", 614.5, 662.4, 1.2, 2.9, 34, 41, "iron", 0.5),
        ]
    )


def front_frame():
    a, b, h = DOORWAY
    z = 706.9
    return [
        box("jamb", a + 0.8, z, 1.6, 5, 0.3, h, "iron"),
        box("jamb", b - 0.8, z, 1.6, 5, 0.3, h, "iron"),
        box("jamb", (a + b) / 2, z, b - a - 3.2, 5, h - 1.6, h, "iron"),
        box("sill", (a + b) / 2, z, b - a - 3.2, 5, 0.3, 0.9, "iron"),
    ]


LEAF = 27.8


def leaf(name, lever):
    """One of the steel front doors, hung at the origin and running toward -x: two columns of four panes, and the lock's tall plate at its free edge."""
    w, y0, y1 = LEAF, 1, 92.2
    b = lambda u0, u1, p, q, d=2, m="iron": box(
        name, -(u0 + u1) / 2, 0, u1 - u0, d, p, q, m
    )
    o = [
        b(0, 2.7, y0, y1),
        b(w - 2.7, w - 0.1, y0, y1),
        b(2.7, w - 2.7, y0, 8),
        b(2.7, w - 2.7, y1 - 3, y1),
        b(w / 2 - 0.5, w / 2 + 0.5, 8, y1 - 3, 1.4),
    ]
    rows = [8 + (y1 - 11) * k / 4 for k in (1, 2, 3)]
    o += [b(2.7, w - 2.7, y - 0.5, y + 0.5, 1.4) for y in rows]
    o.append(b(w - 6.4, w - 0.1, 32, 52, 2.6))
    if lever:
        o += [
            box(name, -w + 2.6, -1.9, 2.7, 1, 43.5, 50, "screen", 0.5),
            strut(name, (-w + 2.6, -1.2, 38), (-w + 2.6, -3, 38), 0.6, 0.6, "iron", 12),
            box(name, -w + 5, -3, 5.6, 0.7, 37.5, 38.5, "iron"),
        ]
    bpy.ops.object.select_all(action="DESELECT")
    for p in o:
        p.select_set(True)
    bpy.context.view_layer.objects.active = o[0]
    bpy.ops.object.join()
    o[0].name = name
    return o[0]


# ---- what stands in the room
def side_table():
    """A pale top on a black frame, with the two round catchalls."""
    x0, x1, z0, z1 = 660.6, 683.6, 556.6, 609
    x, z = (x0 + x1) / 2, (z0 + z1) / 2
    o = [
        box("top", x, z, x1 - x0, z1 - z0, 28.1, 29.2, "ashen"),
        box("apron", x, z0 + 1.2, x1 - x0 - 1, 1.2, 25.4, 28.1, "iron"),
        box("apron", x, z1 - 1.2, x1 - x0 - 1, 1.2, 25.4, 28.1, "iron"),
        box("apron", x0 + 1.2, z, 1.2, z1 - z0 - 1, 25.4, 28.1, "iron"),
        box("apron", x1 - 1.2, z, 1.2, z1 - z0 - 1, 25.4, 28.1, "iron"),
    ]
    o += [
        box("leg", a, b, 2.2, 2.2, 0.3, 28.1, "iron")
        for a in (x0 + 1.4, x1 - 1.4)
        for b in (z0 + 1.4, z1 - 1.4)
    ]
    for cx, cz, r in ((670.5, 563.4, 4.7), (671.4, 574, 4.9)):
        o.append(
            lathe(
                "catchall",
                cx,
                cz,
                [
                    (0.05, 29.3),
                    (r - 0.3, 29.3),
                    (r, 29.7),
                    (r, 32.3),
                    (r - 0.5, 32.4),
                    (r - 0.6, 30),
                    (0.05, 29.9),
                ],
                "cork",
                30,
            )
        )
    return o


def floor_mirror():
    """A full-length mirror in a bent oak frame, tipped back on a brace. The page draws what it shows."""
    z, half, foot, head = MIRRORS["panes"][0]
    t = math.radians(LEAN)
    # heights run up the glass, so everything is built upright and then leaned
    put = lambda out, u, v: (
        GLASS_FOOT - v * math.sin(t) + out * math.cos(t),
        u,
        v * math.cos(t) + out * math.sin(t),
    )
    r = MIRRORS["corner"]
    outline = lambda grow: [
        (u, v)
        for u, v in oblong(
            z,
            (foot + head) / 2,
            2 * (half + grow),
            head - foot + 2 * grow,
            r + grow,
            5,
        )
    ]
    o = [
        sheet("mirror", lambda u, v: put(-0.6, u, v), [outline(0.1)], (1, 0, 0.1), "mirror")
    ]  # fmt: skip
    inner, outer = outline(0), outline(0.9)
    rings = [
        [put(0.9, *p) for p in inner],
        [put(0.9, *p) for p in outer],
        [put(-0.9, *p) for p in outer],
        [put(-0.9, *p) for p in inner],
        [put(0.9, *p) for p in inner],
    ]
    o.append(loft("frame", rings, "bamboo", smooth=False, foot=False, head=False))
    o.append(
        sheet(
            "back", lambda u, v: put(-0.8, u, v), [outline(0.4)], (-1, 0, 0), "bamboo"
        )
    )
    x, _, y = put(-1.2, z, 50)
    o += [
        strut("brace", (x, z + s * 8.4, y), (663.4, z + s * 9.4, 0.4), 0.55, 0.55, "bamboo", 8)
        for s in (-1, 1)
    ]  # fmt: skip
    return o


def rug():
    """A long runner in taupe and pink, its panels ruled off in wandering black lines."""
    x0, x1, z0, z1 = 682.8, 712.8, 514.6, 658.6
    P = lambda h: lambda u, v: (x0 + u, z0 + v, h)
    flat = lambda n, points, h, m: sheet(n, P(h), [points], (0, 0, 1), m)
    o = [box("rug", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.3, 0.62, "taupe")]
    panels = (
        ("petal", [(10.6, 45), (26.6, 44), (27, 129.4), (11, 130.6)]),
        ("brick", [(4.2, 44), (10, 44.6), (10.4, 131), (26.4, 130), (26.6, 134.6), (4.8, 134)]),
        ("brick", [(0.2, 26.6), (24.4, 29.6), (24.6, 32), (0.2, 34)]),
        ("petal", [(0.2, 35), (15, 35), (29.8, 37), (29.8, 43), (0.2, 43)]),
    )  # fmt: skip
    o += [flat("panel", points, 0.68, m) for m, points in panels]
    lines = (
        [(4.2, 43.6), (27, 43.4), (27.6, 90), (27.2, 134.8), (4.4, 134.4), (4, 90), (4.2, 43.6)],
        [(10.4, 44), (10.8, 90), (10.6, 130.8), (26.8, 130)],
        [(0.3, 26.2), (12, 27.6), (25, 29.2), (25.4, 32), (12, 33), (0.3, 34.4)],
        [(25.2, 30), (27.4, 36), (27, 43.4)],
        [(12, 33.2), (14, 38), (13, 43.4)],
    )  # fmt: skip
    for line in lines:
        for (a, p), (b, q) in zip(line, line[1:]):
            l = math.hypot(b - a, q - p)
            nx, nz = -(q - p) / l * 0.32, (b - a) / l * 0.32
            ex, ez = (b - a) / l * 0.25, (q - p) / l * 0.25
            o.append(
                flat(
                    "line",
                    [
                        (a - ex + nx, p - ez + nz),
                        (b + ex + nx, q + ez + nz),
                        (b + ex - nx, q + ez - nz),
                        (a - ex - nx, p - ez - nz),
                    ],
                    0.74,
                    "ink",
                )
            )
    return o


def doormat():
    """Long dachshunds on a black mat, nose to tail in four rows, every other row turned round."""
    x0, x1, z0, z1 = 674.6, 710.6, 680.4, 702.2
    o = [box("mat", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.3, 0.8, "ink")]
    dog = [
        (0, 2.1), (1.2, 2.9), (2.6, 3.1), (3.6, 2.7), (4.4, 2.2), (17.4, 2.2), (18.4, 3.4),
        (19, 3.4), (18.6, 1.4), (18.2, 0), (17.2, 0), (17, 0.7), (15.8, 0.7), (15.6, 0),
        (14.6, 0), (14.6, 0.8), (6.4, 0.8), (6.2, 0), (5.2, 0), (5, 0.7), (3.8, 1.2), (1.4, 1.6),
    ]  # fmt: skip
    ear = [(2.7, 2.9), (3.9, 2.6), (4, 1.2), (3.1, 1.1)]
    for row in range(4):
        way = 1 if row % 2 else -1
        for start in (-6, 15.4) if row % 2 else (-13, 8.4, 29.8):
            P = lambda u, v: (
                (x0 if way > 0 else x1) + way * (start + u),
                z1 - 2.2 - row * 5.2 - v,
                0.86,
            )
            for name, points, lift, m in (
                ("dog", dog, 0, "sand"),
                ("ear", ear, 0.05, "brick"),
            ):
                inside = [(u, v) for u, v in points if 0.4 < start + u < 35.6]
                if len(inside) > 3:
                    o.append(
                        sheet(name, lambda u, v: (*P(u, v)[:2], 0.86 + lift), [inside], (0, 0, 1), m)
                    )  # fmt: skip
    return o


def shoe(x, z, y, mat, size=10.4, high=0, turn=0):
    """One shoe, toe toward -z before turning; `high` adds a boot's shaft."""
    stations = [
        (0, 2.9, 1),
        (0.05, 3, 1.35),
        (0.34, 2.9, 1.3),
        (0.5, 2.5, 1.45),
        (0.72, 1.9, 1.75),
        (0.92, 1.5, 1.45),
        (1, 0.8, 0.7),
    ]
    arch = [
        (-0.95, 0),
        (-1, 0.35),
        (-0.72, 0.8),
        (0, 1),
        (0.72, 0.8),
        (1, 0.35),
        (0.95, 0),
    ]
    D = lambda t: z + (0.5 - t) * size
    o = [
        loft(
            "shoe",
            [[(x + a * w, D(t), y + b * h) for a, b in arch] for t, h, w in stations],
            mat,
        )
    ]
    c, r = D(0.21), 0.17 * size
    ring = lambda k, h: [
        (x + 1.15 * k * math.cos(v), c + r * k * math.sin(v), h)
        for v in (math.tau * i / 8 for i in range(8))
    ]
    if high:
        o.append(
            loft(
                "shaft",
                [ring(1.1, y + 1.5), ring(1.2, y + high)],
                mat,
                foot=False,
                head=False,
            )
        )
    o.append(
        quad("collar", ring(0.92 if not high else 1.12, y + (high - 0.3 if high else 3.05)), (0, 0, 1), "lining")
    )  # fmt: skip
    return spun(o, x, z, turn)


def pair(x, z, y, mat, **kw):
    return shoe(x - 1.9, z, y, mat, **kw) + shoe(x + 1.9, z, y, mat, **kw)


def shoe_racks():
    """A low bamboo rack on the nook's side of the door, and three white wire stacks under the coats."""
    x0, x1, z0, z1 = 716.4, 744, 692.6, 702.6
    o = [
        box("post", x, z, 1.2, 1.2, 0.3, 17.5, "bamboo")
        for x in (x0, x1)
        for z in (z0, z1)
    ]
    for y in (4.4, 12.4):
        o += [
            box(
                "slat",
                (x0 + x1) / 2,
                z0 + 0.9 + k * 2.75,
                x1 - x0,
                1.5,
                y,
                y + 0.6,
                "bamboo",
            )
            for k in range(4)
        ]
    o += [
        box("end", x, (z0 + z1) / 2, 0.8, z1 - z0, 16.2, 17.4, "bamboo")
        for x in (x0, x1)
    ]
    for y, row in (
        (5, ("cream", "white", "heather")),
        (13, ("dusk", "ink", "suede")),
    ):
        for k, m in enumerate(row):
            o += pair(x0 + 5 + k * 8.9, 697.6, y, m)
    for k in range(3):
        a, b = 617.4 + k * 8.9, 625 + k * 8.9
        p, q = 691.4, 701.8
        frame = [(a, p, 0.6), (a, p, 34.8), (b, p, 34.8), (b, p, 0.6), (a, p, 0.6)]
        o += tube("wire", frame, 0.26, "white", 5)
        o += tube("wire", [(x, q, y) for x, _, y in frame], 0.26, "white", 5)
        for i in range(5):
            y = 3.4 + 7 * i
            o += tube(
                "wire",
                [(a, p, y), (a, q, y), (b, q, y), (b, p, y), (a, p, y)],
                0.26,
                "white",
                5,
            )
            o.append(
                strut(
                    "wire",
                    ((a + b) / 2, p, y),
                    ((a + b) / 2, q, y),
                    0.2,
                    0.2,
                    "white",
                    5,
                )
            )
    on = lambda k, i, m, **kw: pair(
        621.2 + k * 8.9, 696.4, 3.7 + 7 * i, m, size=9.8, **kw
    )
    return (
        o
        + on(2, 0, "suede")
        + on(1, 0, "suede")
        + on(0, 0, "white")
        + on(2, 1, "heather")
        + on(1, 1, "suede")
        + on(0, 1, "cream")
        + on(1, 2, "suede")
        + on(2, 2, "heather")
        + on(1, 3, "cream")
    )


def coats():
    """A black puffer with its hood up, on one of the wooden pegs beside the garage door."""
    x, wall = 624.5, FRONT
    o = []
    levels = [
        (71.4, 1.2, 2), (69.6, 3.6, 4.4), (66, 4.6, 6), (62.4, 4.2, 5.4), (60.6, 5, 4.6),
        (58.6, 8.4, 5.4), (56, 9, 6.4), (53.8, 8.6, 5.8), (51.4, 9.2, 7), (49, 8.8, 6.2),
        (46.4, 9.4, 7.2), (44, 9, 6.4), (41.4, 9.6, 7.4), (39, 9.2, 6.6), (36.4, 9.6, 7.2),
        (34.6, 8.8, 5.8),
    ]  # fmt: skip
    rings = []
    for y, w, d in levels:
        ring = []
        for i in range(16):
            t = math.tau * i / 16
            c, s = math.cos(t), math.sin(t)
            ring.append(
                (
                    x + w * math.copysign(abs(c) ** 0.8, c),
                    wall - 0.6 - d / 2 * (1 + math.copysign(abs(s) ** 0.8, s)),
                    y + 0.5 * math.sin(3 * t + y),
                )
            )
        rings.append(ring)
    o.append(loft("coat", rings, "puffer"))
    for s in (-1, 1):
        arm = []
        for k in range(9):
            y = 57.6 - k * 2.9
            r = 2.7 if k % 2 else 2.15
            cx = x + s * (8 + 2.4 * math.sin(min(1, k / 4) * math.pi / 2))
            arm.append(
                [
                    (
                        cx + r * math.cos(t),
                        wall - 4.6 - k * 0.12 - r * 1.1 * math.sin(t),
                        y,
                    )
                    for t in (math.tau * i / 9 for i in range(9))
                ]
            )
        o.append(loft("sleeve", arm, "puffer"))
    peg = [(-1.1, -2), (1.1, -2), (1.3, 1), (0, 2.1), (-1.3, 1)]
    for px in (634.6, x):
        o += slab(
            "peg",
            "z",
            wall - 2.2,
            wall - 0.1,
            [[(px + u, 71 + v) for u, v in peg]],
            "oak",
        )
    return o


def oval_frame():
    """A small gilt oval on the stair wall, a red tulip on cream inside it."""
    x, z, y = HALF[1], 578.6, 54.2
    ring = lambda a, b, out: [
        (x + out, z + a * math.cos(t), y + b * math.sin(t))
        for t in (math.tau * i / 28 for i in range(28))
    ]
    P = lambda out: lambda u, v: (x + out, z + u, y + v)
    o = [
        loft(
            "gilt",
            [ring(3.2, 4.8, 0.1), ring(3.1, 4.7, 1), ring(2.6, 4.2, 1.2), ring(2.2, 3.7, 0.7)],
            "gilt",
            foot=False,
            head=False,
        ),
        sheet("card", P(0.6), [[(p[1] - z, p[2] - y) for p in ring(2.3, 3.8, 0)]], (1, 0, 0), "cream"),
        sheet("stem", P(0.7), [[(-0.2, -2.8), (0.2, -2.8), (0.2, 0.4), (-0.2, 0.4)]], (1, 0, 0), "leaf"),
        sheet("leaf", P(0.72), [[(0.1, -2.4), (1.2, -0.4), (0.9, -0.2), (0, -1.6)]], (1, 0, 0), "leaf"),
        sheet("tulip", P(0.74), [[(-0.7, 0.2), (0.7, 0.2), (1, 2), (0.4, 1.4), (0, 2.3), (-0.4, 1.4), (-1, 2)]], (1, 0, 0), "tulip"),
    ]  # fmt: skip
    # the scrolls round its edge
    for i in range(14):
        t = math.tau * i / 14
        o.append(
            lathe(
                "scroll",
                x + 0.7,
                z + 3.5 * math.cos(t),
                [
                    (0.05, y + 5.1 * math.sin(t) - 0.6),
                    (0.6, y + 5.1 * math.sin(t)),
                    (0.05, y + 5.1 * math.sin(t) + 0.6),
                ],
                "gilt",
                6,
            )
        )
    return o


def return_grille(x0, x1, y0, y1, face, sign, bays):
    """A white return air grille on a wall that faces along z: louvres in `bays` side by side."""
    o = []
    z = lambda out: face + sign * out
    b = lambda u0, u1, p, q, out, mat="white": box(
        "grille", (u0 + u1) / 2, z(out / 2), u1 - u0, out, p, q, mat
    )
    o += [
        b(x0, x1, y0, y0 + 1.1, 0.5),
        b(x0, x1, y1 - 1.1, y1, 0.5),
        b(x0, x0 + 1.1, y0, y1, 0.5),
        b(x1 - 1.1, x1, y0, y1, 0.5),
        b(x0 + 1, x1 - 1, y0 + 1, y1 - 1, 0.12, "heather"),
    ]
    w = (x1 - x0 - 2.2) / bays
    for k in range(1, bays):
        u = x0 + 1.1 + k * w
        o.append(b(u - 0.4, u + 0.4, y0, y1, 0.5))
    y = y0 + 1.9
    while y < y1 - 1.6:
        o.append(
            quad(
                "louvre",
                [
                    (x0 + 1, z(0.48), y - 0.35),
                    (x1 - 1, z(0.48), y - 0.35),
                    (x1 - 1, z(0.16), y + 0.4),
                    (x0 + 1, z(0.16), y + 0.4),
                ],
                (0, sign, 0.6),
                "white",
            )
        )
        y += 1.05
    return o


def nest(x, z, y, sign, ring="gilt"):
    """Google's Nest Learning Thermostat, 4th generation: a domed glass 3.9 inches across standing 1.1 off a wall that faces along z, in a polished ring. The page lights its display."""
    r = 1.95
    turned = lambda name, line, mat: loft(
        name,
        [
            [
                (x + a * math.cos(t), z + sign * d, y + a * math.sin(t))
                for t in (math.tau * i / 32 for i in range(32))
            ]
            for a, d in line
        ],
        mat,
    )
    return [
        turned("ring", [(1.5, 0.05), (r - 0.1, 0.3), (r, 0.6), (r - 0.1, 0.8)], ring),
        turned(
            "glass", [(r - 0.12, 0.78), (1.5, 0.95), (0.9, 1.06), (0.2, 1.1)], "screen"
        ),
    ]


def lens(f, r, y):
    """The lit face of a ceiling light. It looks down, and the page leaves it out from above."""
    circle = [
        (f["x"] + r * math.cos(a), f["y"] + r * math.sin(a), y)
        for a in (math.tau * i / 32 for i in range(32))
    ]
    return quad("glow:" + f["entity"], circle, (0, 0, -1), "shade")


def recessed(f, ceiling, r=3.4):
    """A recessed light: a white trim ring, and the lens the page lights."""
    x, z, c = f["x"], f["y"], ceiling
    return [
        lathe("trim", x, z, [(r, c - 0.05), (r, c - 0.3), (r - 0.9, c - 0.35), (r - 1, c - 0.1)], "white", 28),
    ], [
        lens(f, r - 0.95, c - 0.15),
    ]  # fmt: skip


def alcove_light(f):
    """A thin round flush light: a black rim, and the disc the page lights."""
    x, z, c, r = f["x"], f["y"], EAVE, 5.5
    return [
        lathe("rim", x, z, [(r, c - 0.05), (r, c - 1.1), (r - 0.5, c - 1.15), (r - 0.55, c - 0.9)], "iron", 36),
    ], [
        lens(f, r - 0.5, c - 0.95),
    ]  # fmt: skip


def switches(axis, a, face, sign, y, gangs=1):
    """Rocker switches in a white plate on a wall that runs along `axis`."""
    w = 1.2 + 1.7 * gangs
    put = lambda n, u, wide, out, p, q: (
        box(n, u, face + sign * out / 2, wide, out, p, q, "white")
        if axis == "x"
        else box(n, face + sign * out / 2, u, out, wide, p, q, "white")
    )
    return [put("plate", a, w, 0.3, y - 2.3, y + 2.3)] + [
        put("rocker", a + 1.8 * (k - (gangs - 1) / 2), 1.2, 0.5, y - 1.3, y + 1.3)
        for k in range(gangs)
    ]


def chandelier(f):
    """Twelve candles in three tiers. Its canopy shows in the scan; its arms were solved from two photos. Returns the metal, the filaments the page lights, and the glass round them."""
    e, x, z = f["entity"], f["x"], f["y"]
    tiers = ((6, 17.4, 11.1, 41), (3, 12.4, 17, 70), (3, 6.9, 23, 15))
    metal, glass = F.chandelier(x, z, 130, TALL, tiers)
    for o in metal:  # near black, or its own bulbs would turn it silver
        o.data.materials[0] = material("iron")
    # its wire runs down through the chain
    metal.append(strut("wire", (x, z, 160), (x, z, TALL - 1), 0.2, 0.2, "iron", 4))
    L.lamps[e], flames = [], []
    for o in glass:
        a, b, y = (
            sum(v.co[i] for v in o.data.vertices) / len(o.data.vertices) / IN
            for i in range(3)
        )
        L.lamps[e].append(
            L.emitter(
                "POINT",
                {**f, "x": a, "y": -b},
                y,
                energy=f["watts"] / len(glass),
                shadow_soft_size=0.5 * IN,
            )
        )
        flame = [(0.05, y - 1.6), (0.62, y - 0.7), (0.6, y + 0.2), (0.05, y + 2)]
        flames.append(lathe("glow:" + e, a, -b, flame, "shade", 7))
    return metal, flames, glass


bulbs = []


def panes():
    return bulbs


def structure():
    """What the landing's light also meets: the stairs and the low walls round them."""
    return stairs() + well_walls()


def furnish(main):
    mine = lambda name: [
        f for f in main["fixtures"] if f["entity"] == "light.foyer_" + name
    ]
    fixtures, glows, glass = chandelier(*mine("chandelier"))
    bulbs.extend(glass)
    for parts, lens in (
        *(alcove_light(f) for f in mine("alcove_lights")),
        *(recessed(f, HALL) for f in mine("hallway_lights")),
    ):
        fixtures += parts
        glows += lens
    plates = (
        switches("z", 395, NORTH, -1, 45.5)
        + switches("z", 628.5, NORTH, -1, 46.5)
        + switches("x", 729.5, FRONT, -1, 47, 4)
        + switches("z", 653.5, SOUTH, 1, 56)
        + switches("z", 649.6, SOUTH, 1, 46.5, 2)
    )
    keep = (
        shell()
        + big_window()
        + structure()
        + trim()
        + doors()
        + front_frame()
        + side_table()
        + floor_mirror()
        + rug()
        + doormat()
        + shoe_racks()
        + coats()
        + oval_frame()
        + return_grille(645.4, 671.6, 7, 28.6, 423.6, -1, 1)
        + nest(659.7, 380.5, 56.4, 1)
        + fixtures
        + plates
        + F.outlet(NORTH - 0.2, 411, "z")
        + F.outlet(NORTH - 0.2, 613, "z")
        + F.outlet(HALF[1] + 0.2, 566, "z")
        + [
            box("chime", 659, 381.4, 8.4, 1.8, 87, 92.4, "white", 0.5),
            box("sensor", NORTH - 0.9, 512, 1.6, 2.6, 84, 87.4, "white", 0.5),
        ]
    )
    leaves = [leaf("leaf", True), spun([leaf("leaf_fixed", False)], 0, 0, 180)[0]]
    # they hang shut while the light is traced, then go back to their hinges for the page to swing
    for o, x in zip(leaves, (DOORWAY[1] - 1.7, DOORWAY[0] + 1.7)):
        hung = o.copy()
        bpy.context.collection.objects.link(hung)
        hung.location = at(x, 706.9)
        o.hide_render = True
    return keep, glows, leaves, {}
