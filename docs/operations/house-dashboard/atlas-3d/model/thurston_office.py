"""Thurston's office, from his scan and photos: a flat-ceilinged front with the desk and closet, and a far part under a steep ridge with the piano and pillow sack."""

import random

import furniture as F
from kit import *
import lights as L

PALETTE.update(
    {
        "vault": PALETTE["ceiling"],
        "desktop": ((0.47, 0.295, 0.145), 0.45),
        "graphite": ((0.055, 0.056, 0.06), 0.5),
        "bowl": ((0.05, 0.046, 0.043), 0.5),
        "navy": ((0.022, 0.062, 0.125), 1),
        "navy seam": ((0.012, 0.032, 0.066), 1),
        "violet": ((0.085, 0.045, 0.16), 0.8),
        "silver": ((0.56, 0.56, 0.55), 0.35),
        "putty": ((0.55, 0.54, 0.50), 0.6),
        "keycap": ((0.62, 0.64, 0.66), 0.7),
        "felt": ((0.028, 0.028, 0.034), 1),
        "screen": ((0.006, 0.006, 0.010), 0.15),
        "azure": ((0.05, 0.16, 0.62), 0.5),
        "butter": ((0.68, 0.6, 0.3), 0.8),
        "fur": ((0.27, 0.205, 0.155), 1),
        "sack": ((0.36, 0.37, 0.385), 1),
        "marquina": ((0.02, 0.022, 0.03), 0.2),
        "gilded": ((0.42, 0.27, 0.10), 0.35),
        "scarlet": ((0.42, 0.035, 0.022), 0.7),
        "ember": ((0.55, 0.24, 0.04), 0.7),
        "dusk": ((0.10, 0.085, 0.20), 0.7),
        "slats": ((0.80, 0.80, 0.78), 0.5),
        "pane": ((0.80, 0.86, 0.95), 0.1),
        "globe": ((0.10, 0.115, 0.14), 0.1),
    }
)
SOUTH, NORTH, REAR, FRONT, FAR = 397.7, 545.6, 472.6, 637.5, 754.5
WEST = 416.5  # the far part steps in on its south side
RIDGE, FOOT, SLOPE, HALF = 481.05, 42, 0.8, 64.55
TALL = 95.4
BENDS = ((RIDGE,), (FRONT,))
ROOM = [
    [SOUTH, REAR, NORTH - SOUTH, FRONT - REAR],
    [WEST, FRONT, NORTH - WEST, FAR - FRONT],
]
FLOORS = [[*ROOM[0]], [*ROOM[1]], [NORTH, 479.6, 2, 33]]
SILL, HEAD = 45, 80
SHUTTERED = ((506, 528.5), (603, 625.5))
# the far window: half its opening, where its round head springs from, and its sill
ARCH, SPRING, LEDGE = 15.3, 58.6, 21
WINDOW = [RIDGE - ARCH, FAR, 2 * ARCH, 6.9]
OPENINGS = [([390.7, a, 7, b - a], SILL, HEAD) for a, b in SHUTTERED] + [
    (WINDOW, LEDGE, SPRING + ARCH),
    ([NORTH, 479.6, 2, 33], 0, 81),
]
# the closet and the door go down with the low-z wall, or its front would hide the room
EDGES = [400.4, 544.4, 501.8, 751.6]
ROOF = [TALL, FOOT + 0.3, SLOPE, HALF, RIDGE, 641.5]
CANVAS = None
DESK, TOP = (462.5, 534.2, 594.5, 624.3), 27


def top(x, z):
    return TALL if z < FRONT else FOOT + SLOPE * (HALF - abs(x - RIDGE))


def facet(name, points, z, mat, face=-1):
    """An upright outline of (x, y) points facing -z, or +z when `face` is 1."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(x, z, y)) for x, y in points])
    f.normal_update()
    if f.normal.y * face > 0:
        f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


def arc(r, a0, a1, n):
    """Points round the far window's middle, from `a0` to `a1` degrees above its spring line."""
    return [
        (RIDGE + r * math.cos(a), SPRING + r * math.sin(a))
        for a in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1))
    ]


def walls():
    """The wall across the room over the slopes, the slopes, and the corners the round window leaves."""
    z = FRONT - 0.12
    peak = (RIDGE, top(RIDGE, FAR))
    o = [
        facet("wall", [(x, FOOT), peak, (RIDGE, TALL), (x, TALL)], z, "wall")
        for x in (WEST, NORTH)
    ]
    o += [
        facet(
            "wall",
            [*arc(ARCH, a, 90, 8), (RIDGE + s * ARCH, SPRING + ARCH)],
            FAR - 0.12,
            "wall",
        )
        for a, s in ((0, 1), (180, -1))
    ]
    # the one corner that juts into the room: closed, and its baseboard mitred
    o.append(box("wall", WEST + 0.07, FRONT - 0.07, 0.12, 0.12, 0, FOOT, "wall"))
    foot, head = (WEST + 0.8, FRONT - 0.8), (WEST + 0.2, FRONT - 0.2)
    o += [
        quad(
            "baseboard",
            [(*foot, 0.3), (foot[0], FRONT, 0.3), (head[0], FRONT, 5), (*head, 5)],
            (1, 0, 0),
            "trim",
        ),
        quad(
            "baseboard",
            [(*foot, 0.3), (WEST, foot[1], 0.3), (WEST, head[1], 5), (*head, 5)],
            (0, -1, 0),
            "trim",
        ),
    ]
    return o + [
        quad(
            "vault",
            [
                (x, FRONT, FOOT),
                (x, FAR, FOOT),
                (RIDGE, FAR, peak[1]),
                (RIDGE, FRONT, peak[1]),
            ],
            (s * SLOPE, 0, -1),
            "vault",
        )
        for x, s in ((WEST, 1), (NORTH, -1))
    ]


def posed(objects, x, z, y, way):
    """Tips pieces built upright at the origin so their axis runs along `way` (plan x, plan z, up), standing at x, z, y."""
    m = (
        Matrix.Translation(at(x, z, y))
        @ Vector((way[0], -way[1], way[2])).to_track_quat("Z", "Y").to_matrix().to_4x4()
    )
    for o in objects:
        o.data.transform(m)
    return objects


def shutters(z0, z1):
    """A small south window: stepped casing, sill and apron, and two hinged panels of louvres that nearly fill it."""
    x, mid, w = SOUTH, (z0 + z1) / 2, z1 - z0
    o = []
    for side in (z0, z1):
        s = 1 if side == z1 else -1
        o += [
            box("casing", x + 0.4, side + s * 1.5, 0.9, 3, SILL, HEAD + 3, "trim"),
            box("casing", x + 0.8, side + s * 2.5, 1.7, 1.1, SILL, HEAD + 3, "trim"),
            box("jamb", x - 2.5, side - s * 0.25, 5, 0.5, SILL, HEAD, "trim"),
        ]
    o += [
        box("casing", x + 0.4, mid, 0.9, w, HEAD, HEAD + 3, "trim"),
        box("casing", x + 0.8, mid, 1.7, w + 6.1, HEAD + 2.2, HEAD + 3.2, "trim"),
        box("sill", x + 1, mid, 2.6, w + 7.6, SILL - 1, SILL, "trim"),
        box("apron", x + 0.5, mid, 1.2, w + 6, SILL - 3.4, SILL - 1, "trim"),
    ]
    leaf = (w - 1.2) / 2
    for a in (z0 + 0.5, mid + 0.1):
        b = a + leaf
        c = (a + b) / 2
        o += [
            box("stile", x - 0.3, a + 1.05, 1.1, 2.1, SILL + 0.3, HEAD - 0.4, "trim"),
            box("stile", x - 0.3, b - 1.05, 1.1, 2.1, SILL + 0.3, HEAD - 0.4, "trim"),
            box("rail", x - 0.3, c, 1.1, leaf - 4.2, HEAD - 4, HEAD - 0.4, "trim"),
            box("rail", x - 0.3, c, 1.1, leaf - 4.2, SILL + 0.3, SILL + 4.2, "trim"),
            box("rod", x + 0.95, c, 0.4, 0.5, SILL + 4.4, HEAD - 4.2, "trim"),
        ]
        rows = 15
        step = (HEAD - SILL - 8.2) / rows
        for i in range(rows):
            y = SILL + 4.2 + step * (i + 0.5)
            corners = [
                (x - 0.3 + s * 0.9, v, y + s * -0.62)
                for s, v in ((-1, a + 2.1), (1, a + 2.1), (1, b - 2.1), (-1, b - 2.1))
            ]
            o.append(quad("louvre", corners, (0.6, 0, 1), "slats"))
    for side in (z0 + 0.4, z1 - 0.4):
        o += [
            box("hinge", x + 0.35, side, 0.4, 0.9, y, y + 2.6, "gilded")
            for y in (49.5, 71)
        ]
    return o


def ring(name, r0, r1, z0, z1, mat, n=20):
    """A half round band in the far wall between two radii, from z0 out to z1."""
    bm = bmesh.new()
    rows = [
        [bm.verts.new(at(x, z, y)) for x, y in arc(r, 0, 180, n)]
        for r, z in ((r0, z0), (r0, z1), (r1, z1), (r1, z0))
    ]
    for a, b in zip(rows, [*rows[1:], rows[0]]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in (0, n):
        bm.faces.new([r[i] for r in rows])
    return finish(bm, name, mat)


def arched_window():
    """The far window: a sunburst shutter in its round head over a nearly closed blind, with a strip of sash below."""
    z = FAR
    o = [
        ring("casing", ARCH, ARCH + 3, z, z - 0.9, "trim"),
        ring("casing", ARCH + 2, ARCH + 3.1, z, z - 1.7, "trim"),
        ring("frame", ARCH - 1.6, ARCH, z + 1.6, z - 0.3, "trim"),
    ]
    for s in (-1, 1):
        x = RIDGE + s * ARCH
        o += [
            box("casing", x + s * 1.5, z - 0.4, 3, 0.9, LEDGE, SPRING, "trim"),
            box("casing", x + s * 2.55, z - 0.8, 1.1, 1.7, LEDGE, SPRING, "trim"),
            box("jamb", x - s * 0.3, z + 2.6, 0.6, 5.2, LEDGE, SPRING, "trim"),
        ]
    bar = lambda n, y0, y1, w, z0, z1, m="trim": box(
        n, RIDGE, z + (z0 + z1) / 2, w, abs(z1 - z0), y0, y1, m
    )
    o += [
        bar("sill", LEDGE - 1.1, LEDGE, 2 * ARCH + 7.6, -2.6, 1),
        bar("apron", LEDGE - 3.6, LEDGE - 1.1, 2 * ARCH + 6, -1.2, 0),
        bar("ledge", LEDGE, LEDGE + 0.9, 2 * ARCH, 0.4, 5),
        bar("rail", SPRING - 0.4, SPRING + 1.8, 2 * ARCH, -0.3, 1.6),
        bar("valance", SPRING - 3.3, SPRING - 0.5, 2 * ARCH + 1.6, -2.4, -0.2),
        bar("foot rail", 25.8, 27.2, 2 * ARCH - 1.6, -1.6, 0.2),
        bar("sash", LEDGE + 0.9, LEDGE + 2.8, 2 * ARCH - 1.2, 2.2, 3.8),
    ]
    hub = [
        (RIDGE - 4.6, SPRING + 1.8),
        *reversed(arc(4.6, 24, 156, 12)),
        (RIDGE + 4.6, SPRING + 1.8),
    ]
    bm = bmesh.new()
    near, back = ([bm.verts.new(at(x, z + d, y)) for x, y in hub] for d in (-0.3, 1.2))
    for i in range(len(hub)):
        k = (i + 1) % len(hub)
        bm.faces.new((near[i], near[k], back[k], back[i]))
    bm.faces.new(near)
    bm.faces.new(back)
    o.append(finish(bm, "hub", "trim"))
    blades = 14
    for i in range(blades):
        a = 11 + 158 * i / (blades - 1)
        spread = lambda r, k: math.degrees(0.52 * (0.55 if r < 6 else 1) / r) * k
        P = lambda r, k, d: (
            RIDGE + r * math.cos(math.radians(a + spread(r, k))),
            z + 0.5 + d,
            SPRING + 1 + r * math.sin(math.radians(a + spread(r, k))),
        )
        blade = [P(4.4, -1, -0.45), P(13.9, -1, -0.8), P(13.9, 1, 0.8), P(4.4, 1, 0.45)]
        o.append(quad("blade", blade, (0, -1, 0), "slats"))
    rows = 16
    for i in range(rows):
        y = 28.3 + (SPRING - 4.2 - 28.3) * i / (rows - 1)
        w = ARCH - 1
        corners = [
            (RIDGE + u * w, z - 0.8 + s * 0.42, y + s * 0.86)
            for u, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        o.append(quad("slat", corners, (0, -1, 0.5), "slats"))
    o += [
        box("cord", RIDGE + u, z - 1.45, 0.25, 0.1, 26.6, SPRING - 3.3, "putty")
        for u in (-11, 0, 11)
    ]
    return o + [
        strut(
            "wand",
            (RIDGE + 12.6, z - 1.9, SPRING - 3.4),
            (RIDGE + 11.7, z - 1.9, 32),
            0.17,
            0.17,
            "trim",
            6,
        )
    ]


def leaf(x, z, w, y1, rot):
    """One half of a bifold door: a single column of the house's three panels."""
    L_ = lambda n, u0, u1, y0, y2, t: box(
        n, x + (u0 + u1) / 2, z, u1 - u0, t, y0, y2, "trim"
    )
    s = 3.1
    rows = ((8.6, 32), (39.5, 64), (68, y1 - 5))
    edges = [0.7, *(v for r in rows for v in r), y1]
    o = [L_("stile", 0, s, 0.7, y1, 1.3), L_("stile", w - s, w, 0.7, y1, 1.3)]
    o += [L_("rail", s, w - s, p, q, 1.3) for p, q in zip(edges[::2], edges[1::2])]
    for p, q in rows:
        o += [
            L_("panel", s, w - s, p, q, 0.6),
            L_("field", s + 1.5, w - s - 1.5, p + 1.5, q - 1.5, 1.1),
        ]
    return spun(o, x, z, rot)


def doors():
    """The door from the landing, standing open, and the closet's bifolds, folded back to either side."""
    trim = lambda z, d, y0, y1: box("casing", NORTH - 0.5, z, 1.1, d, y0, y1, "trim")
    o = [
        trim(478.2, 3.4, 0.3, 84.4),
        trim(514, 3.4, 0.3, 84.4),
        trim(496.1, 32.4, 81, 84.6),
        *F.six_panel(NORTH - 1.6, 481.4, 31.4, 80.2, 155),
    ]
    face = 500.9
    for x in (407.6, 485):
        s = 1 if x > 450 else -1
        o += [
            box("casing", x + s * 1.4, face + 0.5, 3.4, 1.1, 0.3, 83.4, "trim"),
            box("casing", x + s * 2.7, face + 0.8, 1, 1.7, 0.3, 83.4, "trim"),
            box("jamb", x + s * 0.1, 498.5, 0.6, 4.8, 0.3, 80, "trim"),
        ]
    o += [
        box("casing", 446.3, face + 0.6, 81.8, 1.3, 80, 83.6, "trim"),
        box("casing", 446.3, face + 0.9, 83, 1.9, 82.6, 83.8, "trim"),
        box("track", 446.3, 498.5, 77.2, 1.2, 79, 80, "trim"),
    ]
    # each pair hangs from the track: one leaf out from the jamb, the other folded back against it
    for hinge, a, back in ((409.4, 84, -97), (483.2, 96, -83)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tip = (hinge + 17.6 * c, 498.6 + 17.6 * s)
        lean = 1.6 if hinge < 450 else -1.6
        o += leaf(hinge, 498.6, 17.6, 78.6, a)
        o += leaf(tip[0] + lean, tip[1], 17.6, 78.6, back)
    return o


DEEP = 13.2


def closet():
    """Built-in white shelves up the middle, a shelf and a rail either side, and a few plain things put away on them."""
    back, front, y1 = REAR + 0.2, REAR + DEEP, 84.6
    mid = (back + front) / 2
    lo, hi = 429.6, 460.7
    board = lambda a, b, y, deep=DEEP: box(
        "shelf", (a + b) / 2, REAR + 0.2 + deep / 2, b - a, deep, y - 0.75, y, "white"
    )
    o = [box("upright", x, mid, 0.8, DEEP, 7.2, y1, "white") for x in (lo, hi)]
    o += [
        box("upright", x, mid, 0.8, DEEP, 42, y1, "white") for x in (SOUTH + 0.6, 491.4)
    ]
    levels = (8, 18.6, 28.6, 38.8, 48.6, 59.8, 71)
    o += [board(lo, hi, y, DEEP - 0.4) for y in levels]
    o += [
        board(SOUTH + 0.2, lo, 44),
        board(hi, 491.8, 43.6),
        board(SOUTH + 0.2, 491.8, y1 + 0.7),
    ]
    o += [
        strut("rail", (a, mid, y), (b, mid, y), 0.55, 0.55, "bronze", 10)
        for a, b, y in ((SOUTH, lo, 81), (hi, 491.8, 81), (hi, 491.8, 40.6))
    ]

    def bin_(x, y, w, h):
        return [
            box("bin", x, mid + 0.4, w, 10, y, y + h, "white", 0.6),
            box("lid", x, mid + 0.4, w + 0.4, 10.4, y + h, y + h + 0.6, "white"),
            strut(
                "hole",
                (x, mid + 5.35, y + h * 0.72),
                (x, mid + 5.5, y + h * 0.72),
                0.55,
                0.55,
                "dark",
                12,
            ),
        ]

    o += (
        bin_(436.4, 71, 10.4, 6.2)
        + bin_(448.4, 71, 10.4, 6.6)
        + bin_(445.6, 48.6, 11, 6.2)
    )
    o += bin_(435, 59.8, 8.4, 3) + bin_(435, 63.4, 8.4, 3)
    thing = lambda n, x, w, d, y0, y1, m, r=0: box(n, x, mid + 0.3, w, d, y0, y1, m, r)
    o += [
        thing("box", 452.5, 11, 9, 38.8, 41.6, "graphite"),
        thing("box", 453, 8.4, 8, 41.6, 43.8, "dark"),
        thing("case", 436.4, 9.6, 6.4, 28.6, 32.4, "heather", 1),
        thing("band", 436.4, 9.8, 6.6, 30.2, 30.6, "azure"),
        thing("case", 450.4, 12.6, 9, 28.6, 30.2, "graphite", 0.5),
        thing("board", 450.4, 11.4, 8, 30.2, 31, "keycap"),
        thing("pouch", 455.4, 5, 4.4, 18.6, 25, "violet", 0.9),
        thing("box", 438, 9, 8, 18.6, 23, "graphite"),
        thing("box", 476, 17, 11, 43.6, 51, "white"),
        thing("box", 476, 17.3, 11.3, 48.6, 50.2, "ash"),
        thing("crate", 474, 14, 12.6, 0.4, 11, "smoke", 0.7),
        thing("lid", 474, 14.6, 13, 11, 12, "denim"),
        thing("mat", 408, 12, 9, 44, 44.6, "graphite"),
    ]
    books = (
        (421.8, 1.3, 9, "scarlet"),
        (423, 0.8, 7.6, "dark"),
        (424.1, 1.1, 8.4, "cream"),
    )
    books += ((425.5, 1.4, 8.8, "denim"), (426.9, 1, 7, "dark"), (428, 0.9, 8, "cream"))
    return o + [
        box("book", x, mid + 1.6, t, 5.6, 44, 44 + h, m) for x, t, h, m in books
    ]


# ---- the desk and what stands on it
def slab(name, x, z, y, w, d, t, tip, face, mat):
    """A flat panel standing with its foot's middle at x, z, y: `w` wide, `d` tall, leaning back `tip` degrees, looking toward plan angle `face`."""
    o = box(name, 0, 0, t, w, 0, d, mat)
    o.data.transform(
        Matrix.Translation(at(x, z, y))
        @ Matrix.Rotation(-math.radians(face), 4, "Z")
        @ Matrix.Rotation(-math.radians(tip), 4, "Y")
    )
    return o


def bent(name, x, z, w, y0, y1, thick, mat, inset=0):
    """A panel curved like his monitor, about an 1800 mm radius, its ends nearer the viewer at high z; z is the middle of its face."""
    n = 14
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        u = -w / 2 + w * i / n
        lift = 70.9 - math.sqrt(70.9**2 - u * u)
        # a back shell thins toward its edges
        t = thick - inset * (abs(2 * u / w) ** 4)
        rings.append(
            [
                bm.verts.new(at(x + u, z + lift - d, y))
                for d, y in (
                    (0, y0),
                    (0, y1),
                    (t, y1 - inset * 0.7),
                    (t, y0 + inset * 0.7),
                )
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return finish(bm, name, mat)


def desk():
    x0, x1, z0, z1 = DESK
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    o = [box("top", cx, cz, x1 - x0, z1 - z0, TOP - 1.3, TOP, "desktop", 0.5, 2)]
    for x in (468, 528.7):
        o += [
            box("post", x, z, 2, 3, 1.8, TOP - 1.9, "metal") for z in (604, 615.5)
        ] + [
            box("foot", x, cz, 2.8, 27, 0.6, 1.9, "metal"),
            box("bracket", x, cz, 2.4, 25, TOP - 2.6, TOP - 1.3, "metal"),
            *(box("pad", x, z, 2.4, 1.6, 0.3, 0.7, "dark") for z in (597.6, 621.2)),
        ]
    o.append(box("beam", cx, cz + 0.6, 59, 1.8, TOP - 4.4, TOP - 1.9, "metal"))
    # two cable trays under the edge away from the chair
    for a, b in ((463.6, 480.4), (514.4, 531.4)):
        o += [
            box(
                "tray",
                (a + b) / 2,
                598.6,
                b - a,
                5.4,
                TOP - 6,
                TOP - 1.4,
                "graphite",
                0.7,
            ),
            box(
                "lip",
                (a + b) / 2,
                595.7,
                b - a - 0.4,
                0.4,
                TOP - 3.2,
                TOP - 2.6,
                "dark",
            ),
        ]
    o.append(box("buttons", 518, 622.8, 4.4, 2.6, TOP - 2.6, TOP - 1.3, "dark", 0.5))
    return o + [
        plate("mat", oblong(496, 618.1, 31, 11.4, 0.7), TOP, TOP + 0.14, "felt")
    ]


def monitor():
    """A 34 in curved Alienware on a clamped arm: black glass one side, a white shell on the other."""
    x, z, y0, y1 = 492.3, 610.4, 34.8, 49.1
    o = [
        bent("bezel", x, z, 32, y0, y1, 0.7, "dark"),
        bent("glass", x, z + 0.06, 31.3, y0 + 0.6, y1 - 0.35, 0.1, "screen"),
        bent("shell", x, z - 0.65, 27.4, y0 + 0.9, y1 - 0.9, 1.5, "white", 0.8),
    ]
    mount = plate("mount", oblong(0, 0, 3.6, 8.6, 1.79), 0, 0.5, "graphite")
    o += posed([mount], x - 1.2, z - 2, 41.4, (0, -1, 0))
    o += [
        strut(
            "head",
            (x - 1.2, z - 2.2, 40.4),
            (x - 1.2, z - 4, 40.4),
            1.2,
            1.2,
            "graphite",
            14,
        ),
        strut(
            "upper arm",
            (x - 1.3, z - 4, 40),
            (488.4, 600.4, 33.6),
            0.9,
            1.1,
            "graphite",
            8,
        ),
        strut(
            "elbow",
            (488.4, 600.4, 31.6),
            (488.4, 600.4, 34.6),
            1.15,
            1.15,
            "graphite",
            16,
        ),
        strut(
            "lower arm",
            (488.4, 600.4, 32.4),
            (483, 596.8, 32.4),
            0.95,
            0.95,
            "graphite",
            8,
        ),
        strut(
            "post", (483, 596.8, TOP), (483, 596.8, 33.4), 1.05, 1.05, "graphite", 16
        ),
        box("clamp", 483, 596.6, 4.4, 3.8, TOP, TOP + 0.7, "graphite"),
        box("clamp", 483, 594.2, 3.4, 0.6, TOP - 3.6, TOP + 0.6, "graphite"),
    ]
    return o


def webcam():
    """An Elgato Facecam Pro, 4.6 by 1.5 by 3.1 in, looking over the monitor from its own pole."""
    x, z, y = 491.3, 610.4, 52.6
    o = [
        box("camera", x, z, 4.6, 3.1, y - 0.75, y + 0.75, "metal", 0.5),
        box("face", x, z + 1.6, 4.2, 0.14, y - 0.6, y + 0.6, "screen"),
        strut("lens", (x, z + 1.6, y), (x, z + 1.85, y), 0.62, 0.62, "dark", 18),
        strut("glass", (x, z + 1.85, y), (x, z + 1.9, y), 0.4, 0.4, "azure", 14),
        strut(
            "swivel",
            (x, z - 0.2, y - 0.75),
            (x - 0.3, z - 0.8, y - 1.6),
            0.45,
            0.5,
            "graphite",
            10,
        ),
        strut(
            "arm",
            (x - 0.3, z - 0.8, y - 1.6),
            (488.2, 595.6, 47.8),
            0.42,
            0.5,
            "graphite",
            10,
        ),
        strut(
            "knuckle",
            (487.4, 595.6, 47.6),
            (489.3, 595.6, 47.6),
            0.75,
            0.75,
            "graphite",
            12,
        ),
        strut(
            "pole",
            (488.2, 595.6, TOP),
            (488.2, 595.6, 47.6),
            0.55,
            0.55,
            "graphite",
            12,
        ),
        strut(
            "collar", (488.2, 595.6, 38.6), (488.2, 595.6, 40.2), 0.75, 0.75, "dark", 12
        ),
        strut(
            "collar",
            (488.2, 595.6, TOP + 0.4),
            (488.2, 595.6, TOP + 2),
            0.8,
            0.8,
            "dark",
            12,
        ),
        box("clamp", 488.2, 594.2, 2.2, 0.7, TOP - 3.4, TOP + 1, "graphite"),
        box("clamp", 488.2, 596, 2.2, 3, TOP, TOP + 0.6, "graphite"),
    ]
    return o


def microphone():
    """A Shure MV7 on Elgato's low arm, which starts at the desk's corner and folds round in front of the eGPU."""
    base, bend, hold = (533, 622.3), (526, 630.2), (515.6, 625.7, 37.4)
    bar = lambda n, p, q, r: strut(n, p, q, r, r, "graphite", 4)
    o = [
        box(
            "clamp", base[0] - 0.2, base[1] + 0.6, 2.4, 3.2, TOP, TOP + 0.5, "graphite"
        ),
        box("clamp", base[0] - 0.2, 624.6, 1.8, 0.6, TOP - 3, TOP + 0.4, "graphite"),
        strut("post", (*base, TOP), (*base, 31.2), 0.75, 0.75, "graphite", 14),
        bar("lower arm", (*base, 30.6), (*bend, 30.6), 0.95),
        strut("elbow", (*bend, 28.4), (*bend, 31.6), 0.95, 0.95, "graphite", 14),
        bar(
            "upper arm",
            (*bend, 30.4),
            (hold[0] + 0.6, hold[1] + 0.2, hold[2] - 0.4),
            0.95,
        ),
        strut(
            "ball",
            (hold[0] + 0.8, *hold[1:]),
            (hold[0] - 0.6, *hold[1:]),
            0.55,
            0.4,
            "graphite",
            12,
        ),
        strut("stem", hold, (512.6, 625, 38.4), 0.32, 0.32, "graphite", 8),
    ]
    body = [
        (0.05, 0),
        (0.8, 0.08),
        (1.25, 0.6),
        (1.34, 1.4),
        (1.34, 3),
        (1.2, 3.15),
        (1.2, 3.3),
        (1.32, 3.45),
        (1.32, 5.7),
        (1.1, 6.2),
        (0.05, 6.4),
    ]
    o += posed(
        [lathe("microphone", 0, 0, body, "metal", 24)],
        505.6,
        624.8,
        38.8,
        (1, 0, -0.03),
    )
    # the yoke runs over the body from one side pivot to the other, back to the stem
    yoke = [
        (509.8 + 2.6 * math.sin(a), 624.8 + 1.7 * math.cos(a), 38.7)
        for a in (math.pi * i / 10 for i in range(11))
    ]
    return o + tube("yoke", yoke, 0.17, "graphite", 6)


def sonnet():
    """Sonnet's eGPU box: dark sleeve, silver face to the chair, its S in blue on a black plate."""
    x0, x1, z0, z1, y0, y1 = 524.4, 532.2, 603.6, 619.2, TOP + 0.6, 35.4
    x, z = (x0 + x1) / 2, (z0 + z1) / 2
    o = [
        box("sleeve", x, z - 0.1, x1 - x0, z1 - z0 - 0.4, y0, y1, "graphite"),
        box("face", x, z1 - 0.1, x1 - x0 + 0.1, 0.4, y0 - 0.05, y1 + 0.05, "silver"),
        box("rear", x, z0, x1 - x0 - 0.6, 0.3, y0 + 0.3, y1 - 0.3, "silver"),
        box("window", x0 - 0.02, z, 0.12, 11, y0 + 1.1, y1 - 1.3, "dark"),
        box("badge", x + 0.2, z1 + 0.14, 3.6, 0.2, y0 + 2, y0 + 5.6, "dark"),
    ]
    s = [
        (x + 0.2 - 0.34 * math.sin(t * 2.6) - 0.08 * t, z1 + 0.3, y0 + 3.8 + 1.05 * t)
        for t in (-1 + 2 * i / 10 for i in range(11))
    ]
    return (
        o
        + tube("mark", s, 0.12, "azure", 5)
        + [
            lathe("foot", a, b, [(0.6, TOP), (0.6, y0 + 0.02)], "dark", 10)
            for a in (x0 + 1, x1 - 1)
            for b in (z0 + 1.2, z1 - 1.2)
        ]
    )


def macbook():
    """Shut, and stood on its long edge in a wooden dock beside the eGPU."""
    x, z = 519.7, 610
    o = [box("macbook", x, z, 0.62, 12.3, TOP + 0.55, TOP + 9.1, "silver")]
    o += [
        box("dock", x + s * 1.35, 612.2, 1.9, 6.4, TOP, TOP + 2.1, "birch", 0.5)
        for s in (-1, 1)
    ]
    return o + [box("dock", x, 612.2, 1.6, 6.4, TOP, TOP + 0.55, "birch")]


def framework(x, z, rot):
    """The Framework laptop, open, its keyboard toward +z before turning."""
    w, d = 11.7, 9
    o = [
        plate("base", oblong(x, z, w, d, 0.5), TOP + 0.08, TOP + 0.62, "graphite"),
        plate(
            "well", oblong(x, z - 1.1, 10.6, 4.1, 0.2), TOP + 0.62, TOP + 0.66, "dark"
        ),
        plate(
            "trackpad",
            oblong(x, z + 2.7, 4.6, 2.9, 0.2),
            TOP + 0.62,
            TOP + 0.66,
            "metal",
        ),
    ]
    for r in range(5):
        for k in range(13):
            if r == 4 and 3 < k < 8:
                continue
            m = (
                "ember"
                if (r, k) in ((0, 12), (4, 0))
                else "putty"
                if k in (0, 11)
                else "graphite"
            )
            o.append(
                quad(
                    "key",
                    [
                        (x - 5.12 + 0.79 * k + a, z - 2.75 + 0.8 * r + b, TOP + 0.75)
                        for a, b in ((0, 0), (0.68, 0), (0.68, 0.68), (0, 0.68))
                    ],
                    (0, 0, 1),
                    m,
                )
            )
    o.append(
        quad(
            "bar",
            [
                (x - 5.12 + a, z + 0.45 + b, TOP + 0.75)
                for a, b in ((3.16, 0), (6.2, 0), (6.2, 0.68), (3.16, 0.68))
            ],
            (0, 0, 1),
            "graphite",
        )
    )
    o += [
        slab("lid", x, z - d / 2 + 0.1, TOP + 0.5, w, 9, 0.3, 14, 90, "graphite"),
        slab(
            "screen",
            x,
            z - d / 2 + 0.31,
            TOP + 0.9,
            w - 0.7,
            8.1,
            0.05,
            14,
            90,
            "screen",
        ),
    ]
    return spun(o, x, z, rot)


def defy(x, z, side, rot):
    """Half of a Dygma Defy: six columns of keys that stagger with the fingers, thumb keys, and a padded rest. `side` is 1 for the right hand."""
    o = [
        plate(
            "case", oblong(x, z - 1.2, 6.2, 5.8, 0.8), TOP + 0.45, TOP + 0.95, "silver"
        ),
        plate(
            "case",
            oblong(x - side * 0.7, z + 2.4, 4.6, 3.4, 0.8),
            TOP + 0.45,
            TOP + 0.9,
            "silver",
        ),
        plate(
            "rest",
            oblong(x - side * 0.5, z + 2.9, 4.4, 2.5, 0.9),
            TOP + 0.85,
            TOP + 1.55,
            "putty",
            0.28,
        ),
    ]
    key = lambda a, b, w=0.68, d=0.68, y=0.0: box(
        "key", x + side * a, z + b, w, d, TOP + 0.95, TOP + 1.4 + y, "keycap"
    )
    drop = (0.35, 0.15, -0.15, 0, 0.3, 0.45, 0.5)
    for k in range(7):
        rows = 4 if k in (0,) else 5 if k < 6 else 4
        o += [key(-2.45 + 0.78 * k, -3.3 + drop[k] + 0.78 * r) for r in range(rows - 1)]
    for i in range(4):
        a = math.radians(200 - 24 * i)
        o.append(
            key(
                -1.4 + 1.7 * math.cos(a) * 0.9,
                1.35 - 0.62 * math.sin(a) * 1.2 + 0.1 * i,
                0.72,
                0.9,
            )
        )
    o += [
        lathe("foot", x + a, z + b, [(0.35, TOP + 0.12), (0.35, TOP + 0.5)], "metal", 8)
        for a, b in ((-2.5, -3.2), (2.5, -3.2), (0, 2.6))
    ]
    return spun(o, x, z, rot)


def mouse(x, z):
    """A pale vertical mouse: a fin that leans over the thumb's side, on a wide foot."""
    n, bm, rings = 26, bmesh.new(), []
    for t in range(9):
        h = t / 8
        wide = 1.62 * (1 - h**2.6) + 0.1
        long = 2.15 * (1 - 0.72 * h**1.9)
        rings.append(
            [
                bm.verts.new(
                    at(
                        x
                        - 0.75 * h**1.4
                        + wide * math.cos(a) * (1 if math.cos(a) > 0 else 0.86),
                        z - 0.5 * h + long * math.sin(a),
                        TOP + 0.16 + 2.75 * h**0.85,
                    )
                )
                for a in (math.tau * i / n for i in range(n))
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[-1])
    return [
        plate(
            "pad",
            oblong(505.8, 617.8, 7.4, 8.6, 2.6),
            TOP + 0.14,
            TOP + 0.3,
            "graphite",
        ),
        finish(bm, "mouse", "putty", True),
    ]


def headphones(x, z, rot):
    """Pale headphones laid down with the band behind the cups, navy pads up."""
    y = TOP
    band = [
        (x + 3.5 * math.cos(a), z - 4.6 * math.sin(a), y + 0.75 + 0.5 * math.sin(a))
        for a in (math.pi * i / 16 for i in range(17))
    ]
    o = tube("band", band, 0.55, "putty", 8)
    for s in (-1, 1):
        cup = [
            lathe(
                "cup",
                0,
                0,
                [(0.05, -0.75), (1.5, -0.7), (1.85, -0.25), (1.85, 0.2)],
                "putty",
                24,
            ),
            lathe(
                "cushion",
                0,
                0,
                [
                    (1.85, 0.2),
                    (1.95, 0.55),
                    (1.7, 1),
                    (1.15, 0.95),
                    (1, 0.5),
                    (0.05, 0.45),
                ],
                "navy",
                24,
            ),
        ]
        o += posed(cup, x + s * 2.6, z + 1.1, y + 1.75, (-s * 0.75, 0.1, 0.65))
        o.append(
            strut(
                "yoke",
                (x + s * 3.5, z, y + 0.75),
                (x + s * 3.3, z + 1, y + 1.3),
                0.3,
                0.42,
                "gilded",
                8,
            )
        )
    return spun(o, x, z, rot)


def nest_hub(x, z, face):
    """Google's Nest Hub: a 7 in screen in a pale frame, leaning back on a cloth foot."""
    c, s = math.cos(math.radians(face)), math.sin(math.radians(face))
    P = lambda out, y: (x + c * out, z + s * out, y)
    foot = spun(
        [plate("foot", oblong(x - 0.9, z, 2.4, 4.4, 1), TOP, TOP + 1.9, "putty", 0.4)],
        x,
        z,
        face,
    )
    px, pz, y = P(0.9, TOP + 0.35)
    return foot + [
        slab("frame", px, pz, y, 7, 4.7, 0.4, 20, face, "white"),
        slab(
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


# ---- the room's seats
def shaped(o, z, width):
    """Narrows or widens a finished pad about its middle: `width(y)` is the share of its width kept at each height."""
    for v in o.data.vertices:
        v.co.y = -z * IN + (v.co.y + z * IN) * width(v.co.z / IN)
    return o


def ease(points):
    """A smooth function through (height, value) pairs, flat outside them."""

    def f(y):
        for (a, p), (b, q) in zip(points, points[1:]):
            if y < b:
                t = max(0, (y - a) / (b - a))
                return p + (q - p) * t * t * (3 - 2 * t)
        return points[-1][1]

    return f


def embody(x, z, rot):
    """Herman Miller and Logitech's Embody looking +x before turning: navy cloth in front, violet webbing and a graphite spine behind, with a head support."""
    move = lambda path: [(x + u, y) for u, y in path]
    seat = [(10.6, 15.6), (10.2, 17.4), (7, 18.6), (1, 18.3), (-5, 18.1), (-8.4, 18.9)]
    back = [(-8.8, 17.6), (-8.2, 23), (-8, 27), (-9, 32), (-10.8, 36.6), (-12.2, 39.8)]
    head = [(-10.4, 40.6), (-9.9, 43.4), (-10.6, 46.4), (-12.4, 47.4), (-13, 46.2)]
    width = ease(((18, 0.97), (25, 0.76), (33, 0.9), (39.5, 1)))
    o = [
        pad("seat", move(seat), z, 20.4, 2.6, "navy"),
        shaped(pad("back", move(back), z, 18.6, 1.7, "navy"), z, width),
        shaped(
            pad("head", move(head), z, 15.8, 1.5, "navy"),
            z,
            ease(((40.5, 1.04), (46.5, 0.92))),
        ),
    ]
    # the stitched folds that cross the seat and back
    line = curve(back, 8)
    normal = across(line)
    for k in (9, 15, 21, 27, 33):
        (u, y), (nx, ny) = line[k], normal[k]
        r = 0.90 if nx < 0 else -0.90
        half = 7.7 * width(y)
        step = [(-half, 0), (-3.6, 0), (-2.6, 0.45), (2.6, 0.45), (3.6, 0), (half, 0)]
        o += tube(
            "seam",
            [(x + u - nx * r, z + v, y - ny * r + d) for v, d in step],
            0.1,
            "navy seam",
            4,
        )
    line = curve(seat, 8)
    normal = across(line)
    for k in (14, 20, 26, 32):
        (u, y), (nx, ny) = line[k], normal[k]
        r = 1.33 if ny > 0 else -1.33
        o += tube(
            "seam",
            [(x + u + nx * r, z + v, y + ny * r) for v in (-9.4, 9.4)],
            0.1,
            "navy seam",
            4,
        )
    # behind: webbing in two halves either side of the spine, ribs that carry it, the spine itself
    shell = [(u - 1.7, y) for u, y in back]
    for s_ in (-1, 1):
        web = pad("webbing", move(shell), z + s_ * 4.3, 7.4, 0.7, "violet", steps=4)
        for v in web.data.vertices:
            v.co.y = -z * IN + (v.co.y + z * IN) * width(v.co.z / IN)
        o.append(web)
    line = curve([(u - 2.9, y) for u, y in back], 6)
    spine = [
        (-4, 14.4),
        (-9, 15.6),
        (-12.4, 19),
        *[(u - 0.5, y) for u, y in line[4::5]],
    ]
    o += tube("spine", [(x + u, z, y) for u, y in curve(spine, 3)], 0.95, "graphite", 8)
    for k in (4, 9, 14, 19, 24, 29):
        u, y = line[k]
        half = 7.4 * width(y)
        o += tube(
            "rib",
            [
                (x + u - 0.3 + 0.9 * (v / half) ** 2, z + v, y + 1.1 * abs(v / half))
                for v in (-half, -half / 2, 0, half / 2, half)
            ],
            0.34,
            "graphite",
            6,
        )
    o += tube(
        "neck",
        [(x - 14.4, z, 36.6), (x - 14.4, z, 40), (x - 13, z, 43.6)],
        0.8,
        "graphite",
        8,
    )
    for s_ in (-1, 1):
        o += [
            box(
                "arm pad", x - 0.4, z + s_ * 12.6, 10.4, 3.8, 25, 26.3, "metal", 0.55, 3
            ),
            strut(
                "arm post",
                (x - 1.6, z + s_ * 12.8, 25.2),
                (x - 3, z + s_ * 13, 16.6),
                1,
                1.15,
                "graphite",
                10,
            ),
        ]
        o += tube(
            "arm",
            [
                (x - 3, z + s_ * 13, 18),
                (x - 3.4, z + s_ * 12.4, 14.8),
                (x - 3.4, z + s_ * 7, 13.6),
                (x - 2.6, z, 13.8),
            ],
            0.95,
            "graphite",
            8,
        )
    o += [
        box("tilt", x - 1.4, z, 11, 7, 12.4, 15.6, "graphite", 0.9, 3),
        box("pan", x + 0.4, z, 17, 18, 15.4, 16.6, "graphite", 0.5),
        strut("lift", (x - 1, z, 5), (x - 1, z, 13), 1, 1, "metal", 16),
        lathe(
            "hub",
            x - 1,
            z,
            [(0.05, 3.4), (1.8, 3.4), (1.9, 5.4), (1.2, 6)],
            "graphite",
            18,
        ),
    ]
    for i in range(5):
        a = math.tau * (i + 0.3) / 5
        c, s_ = math.cos(a), math.sin(a)
        o.append(
            strut(
                "spoke",
                (x - 1 + 1.2 * c, z + 1.2 * s_, 4.9),
                (x - 1 + 12 * c, z + 12 * s_, 3.5),
                1.15,
                0.75,
                "graphite",
                8,
            )
        )
        for w in (-0.65, 0.65):
            px, pz = x - 1 + 12 * c - w * s_, z + 12 * s_ + w * c
            o.append(
                strut(
                    "caster",
                    (px - 0.4 * s_, pz + 0.4 * c, 1.45),
                    (px + 0.4 * s_, pz - 0.4 * c, 1.45),
                    1.15,
                    1.15,
                    "dark",
                    14,
                )
            )
    return spun(o, x, z, rot)


def pillow_sack(x, z, w, d, high):
    """A square Lovesac: one huge fur cushion, its corners pulled to points where the cover is slack."""
    nu, nv = 40, 48
    bm = bmesh.new()

    def spot(u, v, level):
        # sides pull in between the corners; the seam runs a few inches off the floor
        pinch = lambda a: 1 - 0.055 * (1 - a**4)
        px, pz = u * w / 2 * pinch(v), v * d / 2 * pinch(u)
        fat = ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.42
        lump = (
            noise.noise(Vector((px * 0.055, pz * 0.055, 3))) * 2.6
            + noise.noise(Vector((px * 0.17, pz * 0.17, 9))) * 0.8
        )
        tuft = noise.noise(Vector((px * 0.55, pz * 0.55, 1))) * 0.34
        seam = 2.6 - 1.2 * min(1, (abs(u) * abs(v)) ** 6)
        if level:
            return at(
                x + px,
                z + pz,
                seam + fat * (high - seam + lump) + tuft * min(1, fat * 3),
            )
        return at(x + px * 0.94, z + pz * 0.94, 0.35)

    grid = [
        [bm.verts.new(spot(-1 + 2 * i / nu, -1 + 2 * j / nv, 1)) for j in range(nv + 1)]
        for i in range(nu + 1)
    ]
    for a, b in zip(grid, grid[1:]):
        for j in range(nv):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    rim = (
        [(i, 0) for i in range(nu)]
        + [(nu, j) for j in range(nv)]
        + [(i, nv) for i in range(nu, 0, -1)]
        + [(0, j) for j in range(nv, 0, -1)]
    )
    foot = [bm.verts.new(spot(-1 + 2 * i / nu, -1 + 2 * j / nv, 0)) for i, j in rim]
    for k in range(len(rim)):
        m = (k + 1) % len(rim)
        bm.faces.new(
            (grid[rim[k][0]][rim[k][1]], grid[rim[m][0]][rim[m][1]], foot[m], foot[k])
        )
    return [finish(bm, "sack", "sack", True)]


def pouf(x, z):
    """The fur drum he keeps under the desk, piped round its lid."""
    r = 10
    shape = [
        (r - 1.1, 0.35),
        (r - 0.1, 1.4),
        (r + 0.35, 4),
        (r + 0.3, 11),
        (r - 0.05, 13.4),
        (r + 0.1, 14.2),
        (r - 0.7, 14.7),
        (r - 1.6, 15.1),
        (r * 0.6, 15.6),
        (0.05, 15.8),
    ]
    o = lathe("pouf", x, z, shape, "fur", 48)
    for v in o.data.vertices:
        p = v.co / IN
        v.co += (
            Vector((p.x - x, p.y + z, 0)).normalized()
            * noise.noise(Vector((p.x * 0.5, p.y * 0.5, p.z * 0.5)))
            * 0.3
            * IN
        )
    ring = [
        (x + 7.6 * math.cos(a), z + 7.6 * math.sin(a), 15.45)
        for a in (math.tau * i / 40 for i in range(41))
    ]
    return [o, *tube("piping", ring, 0.28, "fur", 6)]


# ---- the piano end
def piano(x0, x1, z0, z1):
    """A Yamaha stage piano, all 88 keys facing +x, on a Z stand, with music books and a blank picture on its deck."""
    y0, keys = 25.4, 29.7
    cz = (z0 + z1) / 2
    front = x1 - 1.2
    lid = x1 - 7.4
    o = [
        box("bed", (x0 + x1) / 2, cz, x1 - x0, z1 - z0, y0, 28.6, "metal", 0.6, 2),
        box(
            "deck",
            (x0 + lid) / 2,
            cz,
            lid - x0,
            z1 - z0 - 1.6,
            28.4,
            31,
            "metal",
            0.6,
            2,
        ),
        box("panel", lid - 1.4, cz, 3.2, z1 - z0 - 6, 30.7, 31.15, "dark"),
        box("felt", lid + 0.15, cz, 0.3, 48.2, 29, 29.95, "scarlet"),
    ]
    o += [
        box(
            "cheek",
            (lid + x1) / 2 - 0.3,
            z,
            x1 - lid - 0.6,
            2.2,
            28.4,
            30.8,
            "metal",
            0.6,
        )
        for z in (z0 + 1.2, z1 - 1.2)
    ]
    pitch, n = 48 / 52, 52
    start = cz + 24
    o.append(
        box("keys", (lid + front) / 2, cz, front - lid - 0.2, 48, 28.6, keys, "white")
    )
    for i in range(1, n):
        z = start - i * pitch
        o.append(
            quad(
                "gap",
                [
                    (lid + a, z + b, keys + 0.03)
                    for a, b in (
                        (0.2, -0.05),
                        (front - lid - 0.2, -0.05),
                        (front - lid - 0.2, 0.05),
                        (0.2, 0.05),
                    )
                ],
                (0, 0, 1),
                "heather",
            )
        )
    # the lowest key is an A, at the player's left, which is the high z end
    for i in range(n - 1):
        if i % 7 in (0, 2, 3, 5, 6):
            z = start - (i + 1) * pitch
            o.append(box("sharp", lid + 2, z, 3.7, 0.5, keys, keys + 0.45, "dark"))
    for i in range(9):
        o.append(
            box("button", lid - 1, cz - 9 + i * 1.3, 0.5, 0.8, 31.1, 31.3, "heather")
        )
    o += [
        strut(
            "wheel",
            (lid - 0.4, z1 - 3.2 - k, 30.7),
            (lid - 0.4, z1 - 3.7 - k, 30.7),
            0.8,
            0.8,
            "dark",
            14,
        )
        for k in (0, 1.2)
    ]
    rest = x0 + 2
    o += [
        slab("rest", rest, 693, 31, 22.8, 7.6, 0.35, 14, 0, "graphite"),
        *spun(
            [
                box("binder", x0 + 7.6, 691.2, 8.6, 11.4, 31, 32.6, "dark", 0.2),
                box("page", x0 + 7.6, 691.2, 8, 10.4, 32.6, 32.68, "white"),
            ],
            x0 + 7.6,
            691.2,
            -9,
        ),
    ]
    for i, (w, d, m) in enumerate(
        (
            (8.8, 11.4, "white"),
            (8.4, 11, "scarlet"),
            (8.8, 11.2, "cream"),
            (8.6, 11, "white"),
            (8.8, 11.8, "azure"),
            (6.8, 9, "butter"),
        )
    ):
        o += spun(
            [box("score", x0 + 7, 703.8, w, d, 31 + i * 0.5, 31.42 + i * 0.5, m)],
            x0 + 7,
            703.8,
            (3, -4, 2, -2, 6, -7)[i],
        )
    o += [
        slab("frame", x0 + 5, 714.2, 31, 8.4, 10.4, 0.8, 12, -12, "walnut"),
        slab("mount", x0 + 5.44, 714.1, 32.9, 4.6, 6.4, 0.1, 12, -12, "putty"),
        slab("picture", x0 + 5.52, 714.08, 33.7, 3.7, 4.9, 0.08, 12, -12, "heather"),
    ]
    # the stand: a floor bar and an upper bar at each end joined by a leaning post
    for z in (687.2, 704.4):
        o += [
            box("bar", 434.8, z, 20, 2, 0.4, 1.9, "metal"),
            box("cap", 444.8, z, 1.4, 2.3, 0.3, 2.1, "dark"),
            box("cap", 424.8, z, 1.4, 2.3, 0.3, 2.1, "dark"),
            strut("post", (426.4, z, 1.6), (440.6, z, 24.4), 1.05, 1.05, "metal", 4),
            box("arm", 434, z, 16, 2, 23.9, y0, "metal"),
            strut(
                "knob",
                (438.6, z - 1.6, 21.6),
                (438.6, z + 1.8, 21.6),
                0.7,
                0.7,
                "dark",
                10,
            ),
        ]
    for a, y in ((428.4, 5.4), (437.6, 20.2)):
        o.append(box("tie", a, 695.8, 1, 17, y - 0.5, y + 0.5, "metal"))
    return o


def bench(x, z):
    """A folding keyboard bench: black pad on crossed tubes, its long side to the piano."""
    w, d = 14, 25.4
    o = [
        box("seat", x, z, w, d, 17, 19.8, "leather", 0.8, 3),
        box("board", x, z, w - 1.4, d - 1.4, 16.2, 17.1, "metal"),
    ]
    a, b = z - 9, z + 9
    for (p, q), dx in (((a, b), 1.1), ((b, a), -1.1)):
        o += [
            strut("leg", (x + dx, p, 1), (x + dx, q, 16.4), 0.95, 0.95, "metal", 4),
            strut(
                "foot", (x - 7.2, p, 1.1), (x + 7.2, p, 1.1), 0.75, 0.75, "metal", 12
            ),
            *(
                strut(
                    "cap",
                    (x + s * 7, p, 1.1),
                    (x + s * 8.4, p, 1.1),
                    0.95,
                    0.95,
                    "dark",
                    12,
                )
                for s in (-1, 1)
            ),
        ]
    return o + [
        strut("bolt", (x - 2.4, z, 8.7), (x + 2.4, z, 8.7), 0.7, 0.7, "dark", 10)
    ]


def air_filter(x, z):
    """A small round air filter: grey cloth below, white above, pierced on top."""
    o = [
        lathe("cloth", x, z, [(4.7, 0.35), (4.95, 0.8), (4.95, 15.4)], "heather", 32),
        lathe(
            "cap",
            x,
            z,
            [
                (5.05, 15.4),
                (5.05, 19.6),
                (4.6, 20.7),
                (4.3, 20.9),
                (4.2, 20.6),
                (0.05, 20.6),
            ],
            "white",
            32,
        ),
    ]
    for r, n in ((1.1, 6), (2.1, 12), (3.1, 18), (3.9, 24)):
        for i in range(n):
            t = math.tau * i / n
            px, pz = x + r * math.cos(t), z + r * math.sin(t)
            o.append(
                quad(
                    "hole",
                    [
                        (px + a, pz + b, 20.66)
                        for a, b in ((-0.26, 0), (0, -0.26), (0.26, 0), (0, 0.26))
                    ],
                    (0, 0, 1),
                    "heather",
                )
            )
    return o


def painting(z0, z1):
    """The print on metal that leans on the south wall: a crowned figure in red and gold against autumn trees. Only its masses, not its detail."""
    w, h = z1 - z0, 23.8
    parts = []
    # drawn flat, u across from the viewer's left, v up, then leaned on the wall
    P = lambda name, points, m, lift: parts.append(
        facet(name, [(u - w / 2, v) for u, v in points], -0.3 - 0.04 * lift, m)
    )
    parts.append(box("sheet", 0, 0, w, 0.5, 0, h, "metal"))
    P(
        "ground",
        [(0.1, 0.1), (w - 0.1, 0.1), (w - 0.1, h - 0.1), (0.1, h - 0.1)],
        "dusk",
        0,
    )
    rng = random.Random(12)
    for i in range(46):
        u, v = rng.uniform(0.6, w - 0.6), rng.uniform(0.8, h - 1)
        a, r = rng.uniform(0, math.pi), rng.uniform(0.5, 1.4)
        m = rng.choice(
            ("ember", "ember", "gilded", "cream", "azure")
            if v > 9
            else ("ember", "scarlet", "gilded", "bark")
        )
        clip = lambda p: (min(w - 0.1, max(0.1, p[0])), min(h - 0.1, max(0.1, p[1])))
        P(
            "dab",
            [
                clip(
                    (
                        u + r * k * math.cos(a) - 0.35 * j * math.sin(a),
                        v + r * k * math.sin(a) + 0.35 * j * math.cos(a),
                    )
                )
                for k, j in ((-1, 0), (0, 1), (1, 0), (0, -1))
            ],
            m,
            1 + i % 3 * 0.3,
        )
    c = w / 2
    for u in (2, 3.7, w - 3.9, w - 2.2):
        P(
            "trunk",
            [(u - 0.3, 0.2), (u + 0.3, 0.2), (u + 0.15, h - 1.5), (u - 0.15, h - 1.5)],
            "bark",
            2,
        )
    P(
        "cloak",
        [
            (c - 5, 0.2),
            (c + 5.2, 0.2),
            (c + 2.6, 8),
            (c + 2.2, 13),
            (c, 14.6),
            (c - 2.2, 13),
            (c - 2.7, 8),
        ],
        "scarlet",
        3,
    )
    P(
        "robe",
        [(c - 1.7, 0.2), (c + 1.9, 0.2), (c + 1.1, 11.6), (c - 1.1, 11.6)],
        "gilded",
        4,
    )
    P(
        "sash",
        [(c - 0.5, 0.2), (c + 0.6, 0.2), (c + 0.3, 11), (c - 0.3, 11)],
        "scarlet",
        5,
    )
    P("collar", [(c - 2.3, 12.6), (c, 10.8), (c + 2.3, 12.6), (c, 14.8)], "ember", 5)
    P(
        "face",
        [
            (c - 0.75, 15.4),
            (c, 14.2),
            (c + 0.75, 15.4),
            (c + 0.6, 16.6),
            (c - 0.6, 16.6),
        ],
        "cream",
        6,
    )
    for a in (-62, -38, -14, 14, 38, 62):
        t = math.radians(a)
        P(
            "crown",
            [
                (c - 0.7, 16.4),
                (c + 0.7, 16.4),
                (c + 4.6 * math.sin(t) + 0.3, 16.6 + 4.6 * math.cos(t)),
                (c + 4.6 * math.sin(t) - 0.3, 16.6 + 4.6 * math.cos(t)),
            ],
            "gilded" if abs(a) != 38 else "azure",
            5,
        )
    # facing -z becomes facing +x, leaning back until its head touches the wall
    m = (
        Matrix.Translation(at(SOUTH + 4.4, (z0 + z1) / 2, 0.35))
        @ Matrix.Rotation(math.radians(-9.5), 4, "Y")
        @ Matrix.Rotation(math.radians(-90), 4, "Z")
    )
    for o in parts:
        o.data.transform(m)
    return parts


def vent(z0, z1, y0, y1):
    """The white air grille on the wall by the pillow sack: louvres one way in one half, a grid in the other."""
    x, mid = NORTH - 0.35, (z0 + z1) / 2
    o = [box("grille", x, mid, 0.6, z1 - z0, y0, y1, "white")]
    face = x - 0.33
    slot = lambda za, zb, ya, yb: quad(
        "slot",
        [(face, za, ya), (face, zb, ya), (face, zb, yb), (face, za, yb)],
        (-1, 0, 0),
        "graphite",
    )
    for i in range(8):
        a = z0 + 1.2 + i * 0.68
        o.append(slot(a, a + 0.36, y0 + 1.1, y1 - 1.1))
    for i in range(7):
        y = y0 + 1.2 + i * 0.86
        o.append(slot(mid + 0.6, z1 - 1.2, y, y + 0.44))
    return o


# ---- lamps
def floor_lamp(f):
    """A graphite lamp whose open bowl is turned to the wall beside the desk."""
    e, x, z = f["entity"], f["x"], f["y"]
    # its housing sits low in the dish as seen from the door, so it looks along the wall and up
    turn, rise = math.radians(76), math.radians(32)
    way = (
        math.cos(turn) * math.cos(rise),
        math.sin(turn) * math.cos(rise),
        math.sin(rise),
    )
    head = (x, z, 72)
    P = lambda out: tuple(h + out * w for h, w in zip(head, way))
    dish = [
        (3.1, -1.8),
        (4.4, -1.3),
        (5.7, 0),
        (6.4, 1.5),
        (6.7, 2.6),
        (6.5, 2.6),
        (6.2, 1.6),
        (5.4, 0.2),
        (4.2, -1),
        (0.05, -1.5),
    ]
    drum = [(0.05, -5.2), (2.75, -5.2), (3, -4.95), (3.1, -1.8)]
    parts = posed(
        [lathe("dish", 0, 0, dish, "bowl", 40), lathe("drum", 0, 0, drum, "bowl", 32)],
        *head[:2],
        head[2],
        way,
    )
    parts += [
        lathe(
            "base",
            531.4,
            580.4,
            [(7, 0.3), (7.1, 0.7), (6.9, 1.3), (6.3, 1.5), (0.05, 1.5)],
            "bowl",
            40,
        ),
        strut("pole", (532.9, 577.6, 1.4), P(-4), 0.62, 0.62, "bowl", 12),
        *(
            strut(
                "pivot",
                tuple(
                    a + s * 2.9 * b
                    for a, b in zip(P(-2.8), (-math.sin(turn), math.cos(turn), 0))
                ),
                tuple(
                    a + s * 3.7 * b
                    for a, b in zip(P(-2.8), (-math.sin(turn), math.cos(turn), 0))
                ),
                0.4,
                0.4,
                "dark",
                10,
            )
            for s in (-1, 1)
        ),
    ]
    bulb = [(0.05, 1.6), (0.8, 1.4), (1.2, 0.5), (1, -0.6), (0.55, -1.6)]
    glow = posed([lathe("glow:" + e, 0, 0, bulb, "shade", 16)], *head[:2], head[2], way)
    bx, bz, by = P(0.4)
    L.lamps[e] = [
        L.emitter(
            "POINT",
            {**f, "x": bx, "y": bz},
            by,
            shadow_soft_size=1.2 * IN,
            energy=FLOOR,
        )
    ]
    return parts, glow


# watts: a color bulb each in the floor and IKEA lamps, the other two by their published lumens against one
FLOOR, TABLE, IRIS, MUSHROOM = L.WATTS, 10, 8, L.WATTS


def signe_table(f):
    """Hue's table Signe, 21.8 in tall: a white bar on a pale wooden puck, lit toward the wall in five zones from the foot up."""
    e, x, z, a = f["entity"], f["x"], f["y"], f["beam"]["angle"]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    y0, y1 = TOP + 2, TOP + 21.8
    long = (y1 - y0 - 0.4) / 5
    L.lamps[e] = [
        L.aim(
            L.emitter(
                "AREA",
                f,
                y0 + long * (n + 0.5),
                energy=TABLE / 5,
                shape="RECTANGLE",
                size=0.9 * IN,
                size_y=long * IN,
            ),
            a,
            0,
            0.95,
        )
        for n in range(5)
    ]
    L.zones[e] = [[o] for o in L.lamps[e]]
    return [
        lathe(
            "puck",
            x,
            z,
            [
                (2.1, TOP),
                (2.18, TOP + 0.15),
                (2.18, TOP + 1.85),
                (2.05, TOP + 2),
                (0.05, TOP + 2),
            ],
            "birch",
            28,
        ),
        box("spine", x - 0.1 * c, z - 0.1 * s, 0.9, 1.1, y0, y1, "white", 0, 2, a),
    ], [
        box(
            "glow:" + e,
            x + 0.55 * c,
            z + 0.55 * s,
            0.4,
            1,
            y0 + 0.2,
            y1 - 0.2,
            "shade",
            0,
            2,
            a,
        )
    ]


TILT = (0, 0.42, 0.91)  # the way the Iris looks: up, and toward the chair


def iris(f):
    """Hue's Iris: a clear body tipped back so its white dish shines up past the Nest Hub."""
    e, x, z = f["entity"], f["x"], f["y"]
    spot = (x, z, TOP + 5.3)
    parts = posed(
        [
            lathe(
                "rim",
                0,
                0,
                [(3.4, -1.1), (3.72, -0.9), (3.75, 0.2), (3.5, 0.45), (3.4, 0.2)],
                "white",
                36,
            )
        ],
        *spot,
        TILT,
    )
    parts.append(
        lathe(
            "foot",
            x,
            z,
            [(1.6, TOP), (1.6, TOP + 0.2), (0.05, TOP + 0.24)],
            "putty",
            20,
        )
    )
    glow = posed(
        [
            lathe(
                "glow:" + e, 0, 0, [(0.05, 0.42), (2.2, 0.38), (3.4, 0.2)], "shade", 28
            )
        ],
        *spot,
        TILT,
    )
    o = L.emitter(
        "AREA",
        {**f, "x": x + 0.6 * TILT[0], "y": z + 0.6 * TILT[1]},
        spot[2] + 0.6 * TILT[2],
        energy=IRIS,
        shape="DISK",
        size=5.6 * IN,
    )
    o.rotation_euler = (
        Vector((TILT[0], -TILT[1], TILT[2])).to_track_quat("-Z", "Y").to_euler()
    )
    L.lamps[e] = [o]
    return parts, glow


def mushroom(f):
    """IKEA's Evedal on the floor by the closet: a white shade in a smoked glass dome, a brass stem, a dark marble foot."""
    e, x, z = f["entity"], f["x"], f["y"]
    parts = [
        lathe(
            "foot",
            x,
            z,
            [(5.1, 0.3), (5.2, 0.5), (5.2, 1.3), (5.05, 1.45), (0.05, 1.45)],
            "marquina",
            40,
        ),
        strut("stem", (x, z, 1.4), (x, z, 11), 0.55, 0.55, "gilded", 14),
        lathe("collar", x, z, [(1, 1.45), (0.95, 1.8), (0.5, 1.9)], "gilded", 16),
        lathe("cap", x, z, [(1.5, 18.2), (1.45, 18.45), (0.05, 18.5)], "gilded", 20),
    ]
    inner = [
        (4.9, 10.4),
        (4.95, 11.6),
        (4.6, 14.4),
        (3.9, 16.6),
        (2.6, 17.6),
        (0.05, 17.9),
    ]
    L.lamps[e] = [L.emitter("POINT", f, 13.6, shadow_soft_size=3 * IN, energy=MUSHROOM)]
    return parts, [lathe("glow:" + e, x, z, inner, "shade", 32)]


def panes():
    """The clear body under the Iris's dish and the IKEA lamp's smoked dome."""
    x, z = IRIS_AT
    body = [(3.45, -1), (3.55, -2), (3.3, -3.2), (2.5, -4.4), (1.2, -5), (0.05, -5.1)]
    dome = [
        (6.2, 9.9),
        (6.45, 11.4),
        (6.35, 13.4),
        (5.7, 15.7),
        (4.4, 17.3),
        (2.6, 18.05),
        (1.4, 18.2),
    ]
    return [
        *posed([lathe("glass:pane", 0, 0, body, "pane", 28)], x, z, TOP + 5.3, TILT),
        lathe("glass:globe", *MUSHROOM_AT, dome, "globe", 32),
    ]


IRIS_AT, MUSHROOM_AT = (468.3, 605.5), (413.4, 556.8)


def furnish(main):
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == "light.thurston_office_" + name
    )
    keep = [o for a, b in SHUTTERED for o in shutters(a, b)]
    keep += arched_window() + doors() + closet()
    keep += desk() + monitor() + webcam() + microphone() + sonnet() + macbook()
    keep += (
        framework(478.4, 603.6, -6)
        + defy(486.2, 617.6, -1, 5)
        + defy(498, 617.4, 1, -5)
    )
    keep += mouse(505.4, 616) + headphones(476, 617.6, 24) + nest_hub(467.4, 612.4, 66)
    keep += embody(494, 647, 212) + pouf(494.5, 591.6)
    keep += pillow_sack(499, 708, 52, 66, 14.6)
    keep += (
        piano(425.6, 443.6, 668.5, 721.5) + bench(458, 697.4) + air_filter(424.7, 726.6)
    )
    keep += painting(590, 606) + vent(707.6, 722, 4.4, 13.4)
    keep += [
        *F.outlet(NORTH - 0.4, 693.2, "z"),
        *F.outlet(NORTH - 0.4, 574.6, "z"),
        *F.outlet(NORTH - 0.4, 580.6, "z"),
        *F.outlet(SOUTH + 0.4, 563.6, "z"),
        *F.outlet(459, FAR - 0.4, "x"),
        box("switch", NORTH - 0.4, 533.6, 0.4, 5.2, 41.4, 46.2, "white"),
        *(
            box("toggle", NORTH - 0.7, z, 0.4, 1.2, 42.6, 45, "white")
            for z in (532.5, 534.7)
        ),
    ]
    glows = []
    for parts, lit in (
        floor_lamp(light("floor_lamp")),
        signe_table(light("desk_lamp_right")),
        iris(light("iris")),
        mushroom(light("desk_lamp_left")),
        L.wall_wash(light("wall_wash_left")),
        L.wall_wash(light("wall_wash_right")),
    ):
        keep += parts
        glows += lit
    return keep, glows, [], {}
