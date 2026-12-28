"""The main bedroom, from Thurston's scan and photos: where its surfaces are and what stands in it, tidied."""

import random

import furniture as F
from kit import *
import lights as L

TALL, PANE = 96, 80
ROOM = [
    [355.8, 186.3, 244.2, 161.7],
    [577, 317, 33.7, 106.6],
    [610.7, 380.4, 25.3, 43.2],
]
FLOORS = [
    [352, 182, 249, 167],
    [577, 349, 34, 74.6],
    [601, 317, 9.7, 32],
    [611, 380.4, 25, 43.2],
    [636, 386.5, 5, 32],
    [478.5, 349, 27.5, 3],
]
WINDOW, DOOR, BATH = (
    [410, 179.8, 96.5, 6.5],
    [521.5, 179.8, 32, 6.5],
    [478.5, 348, 27.5, 3.9],
)
LOW = 4
HALL = [636, 386.5, 5, 32]
OPENINGS = [(WINDOW, LOW, PANE), (DOOR, 0, 82), (BATH, 0, 82), (HALL, 0, 80)]
EDGES = [356.9, 599.2, 188.4, 346.4]
ROOF = [TALL, TALL, 0, 0]
STONE = 600  # the fireplace wall
PAINTING = (427, 459, 31, 72)
CANVAS = {"light": "light.main_bedroom_cloud_painting", "box": PAINTING}


def crown():
    """Three-step molding where the walls meet the ceiling, mitred at each corner, closed on top where the page cuts the ceiling away."""
    shape = [(0.3, 88), (1.3, 88.4), (1.3, 90), (2.2, 90.6), (4.6, 94.4), (4.9, 95.6)]
    # plan endpoints, the way the wall faces, and whether each end meets a corner of the room (1) or turns one that juts into it (-1)
    lines = (
        ((355.8, 186.3), (600, 186.3), (0, 1), 1, 1),
        ((355.8, 186.3), (355.8, 348), (1, 0), 1, 1),
        ((355.8, 348), (577, 348), (0, -1), 1, -1),
        ((600, 186.3), (600, 317), (-1, 0), 1, -1),
        ((600, 317), (610.7, 317), (0, 1), -1, 1),
        ((610.7, 317), (610.7, 380.4), (-1, 0), 1, -1),
        ((610.7, 380.4), (636, 380.4), (0, 1), -1, 1),
        ((577, 348), (577, 423.6), (1, 0), -1, 1),
        ((636, 380.4), (636, 423.6), (-1, 0), 1, 1),
        ((577, 423.6), (636, 423.6), (0, -1), 1, 1),
    )
    o = []
    for (x0, z0), (x1, z1), (nx, nz), start, end in lines:
        ax, az = (1, 0) if nz else (0, 1)
        P = lambda x, z, k, out, y: (
            x + nx * out + ax * k * out,
            z + nz * out + az * k * out,
            y,
        )
        strip = lambda a, y0, b, y1, normal, mat: quad(
            "crown",
            [
                P(x0, z0, start, a, y0),
                P(x1, z1, -end, a, y0),
                P(x1, z1, -end, b, y1),
                P(x0, z0, start, b, y1),
            ],
            normal,
            mat,
        )
        o += [
            strip(a, y0, b, y1, (nx, nz, -0.6), "trim")
            for (a, y0), (b, y1) in zip(shape, shape[1:])
        ]
        o.append(strip(4.9, 95.6, 0, 95.6, (0, 0, 1), "cut"))
    return o


def casing(x0, x1, face, top):
    """A doorway's trim on a wall that faces -z."""
    return [
        box("casing", x, face - 0.5, 3.4, 1.1, 0.3, top + 3.4, "trim")
        for x in (x0 - 1.4, x1 + 1.4)
    ] + [
        box(
            "casing",
            (x0 + x1) / 2,
            face - 0.6,
            x1 - x0 + 6.4,
            1.3,
            top,
            top + 3.8,
            "trim",
        )
    ]


def hall_door():
    """The door to the hall, open against the passage wall, and its trim."""
    x, _, _, _ = HALL
    trim = lambda z, d, y0, y1: box("casing", x - 0.5, z, 1.1, d, y0, y1, "trim")
    return [
        trim(385.1, 3.4, 0.3, 83.4),
        trim(419.9, 3.4, 0.3, 83.4),
        trim(402.5, 38.4, 80, 83.8),
        *F.six_panel(x - 1.4, 417.6, 31.5, 79.6, 178),
    ]


def bed(x, z0, z1, m0, m1):
    """Low teak platform bed, headboard along x with shelves built into both ends; the mattress runs m0 to m1."""
    mid = (m0 + m1) / 2
    o = [
        box("headboard", x + 1.1, (a + b) / 2, 1.6, b - a - 0.3, 4, 32, "teak")
        for a, b in ((z0, m0 - 1), (m0 - 1, mid), (mid, m1 + 1), (m1 + 1, z1))
    ]
    for a, b in ((z0, m0 - 1), (m1 + 1, z1)):
        c = (a + b) / 2
        o += [
            box("shelf", x + 8.6, c, 13.4, b - a - 0.6, y, y + 1.2, "teak")
            for y in (8, 18.4)
        ]
        o.append(
            box(
                "side",
                x + 8.6,
                b - 0.5 if b < mid else a + 0.5,
                13.4,
                1,
                8,
                19.6,
                "teak",
            )
        )
    o += [
        box("ledge", x + 45.5, mid, 90, m1 - m0 + 7, 5.6, 7.6, "teak"),
        box("rail", x + 88.6, mid, 1.4, m1 - m0 + 3, 0.8, 5.6, "teak"),
        box("rail", x + 45, m0 - 1.4, 86, 1.4, 0.8, 5.6, "teak"),
        box("rail", x + 45, m1 + 1.4, 86, 1.4, 0.8, 5.6, "teak"),
        box("base", x + 43.5, mid, 84, m1 - m0 - 1, 7.6, 11.4, "metal", 0.8),
    ]
    o += [
        box("foot", x + 88.8, z, 2.2, 3.6, 0.3, 5.6, "teak")
        for z in (m0 - 0.6, m1 + 0.6)
    ]
    o.append(
        cushion(
            "mattress", x + 43.5, mid, 84.5, m1 - m0, 11.2, 23.2, "linen", 0.5, cuts=11
        )
    )
    for n, z in enumerate((mid - 15.5, mid + 15.5)):
        o.append(
            cushion(
                "pillow",
                x + 10.3,
                z,
                6,
                28,
                23,
                41,
                "linen",
                2.2,
                "x",
                tilt=-20,
                seed=n + 1,
            )
        )
        o.append(
            cushion(
                "pillow",
                x + 21.8,
                z + (1 if n else -1),
                5,
                25,
                23,
                37,
                "blush" if n == 0 else "linen",
                2,
                "x",
                tilt=-32,
                seed=n + 5,
            )
        )
    return o + [quilt(x + 34, x + 87.2, m0, m1, 24.3)]


def quilt(x0, x1, z0, z1, top):
    """Grey quilt drawn over the foot of the bed, its edges hanging in soft folds."""
    hang, bend = 12.5, 2.4
    nu, nv = 44, 66
    bm = bmesh.new()
    rows = []
    wide = z1 - z0
    for i in range(nu + 1):
        u = (x1 - x0 + hang) * i / nu
        row = []
        for j in range(nv + 1):
            v = -hang + (wide + 2 * hang) * j / nv
            past = max(0, -v, v - wide)
            foot = max(0, u - (x1 - x0))
            side = 1 if v > 0 else -1
            drop = max(past, foot)
            wave = noise.noise(Vector((u * 0.09, v * 0.09, 4)))
            fold = (
                min(1, drop / 7)
                * 1.1
                * math.sin((u if past > foot else v) * 0.55 + 2.4 * wave)
            )
            if past and foot:
                fold *= min(1, abs(past - foot) / 4)  # the corner hangs plain
            # hangs clear of the mattress, turning round its corner
            turn_by = math.atan2(past, foot)
            out = bend * min(1, drop / 2) + fold
            x = x0 + min(u, x1 - x0) + out * math.cos(turn_by) * (drop > 0)
            z = z0 + min(max(v, 0), wide) + out * math.sin(turn_by) * side
            y = (
                top
                - drop
                + 0.7 * wave * (drop < 1)
                + 0.12 * math.sin((u + v) * 0.9) * math.sin((u - v) * 0.9)
            )
            if u < 7:
                y += 1.6 * math.sin(math.pi * u / 7)  # the turned-down edge
            row.append(bm.verts.new(at(x, z, y)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(nv):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()
    me = bpy.data.meshes.new("quilt")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("quilt", me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material("quilt"))
    return o


SHELVES = (14, 29, 43.5, 59)


def ladder(x, wall, out, wood):
    """Shelves on two black posts that lean back and hook onto the wall. `out` is +1 when the wall faces +z."""
    z = lambda d: wall + out * d
    o = []
    for s in (-1, 1):
        a = x + s * 13
        o += [
            strut("post", (a, z(12.6), 0.3), (a, z(9.4), 72.5), 0.72, 0.72, "metal", 4),
            box("hook", a, z(4.8), 1, 9.6, 71.6, 72.7, "metal"),
        ]
    return o + [
        box("shelf", x, z(6.1 + (59 - y) * 0.022), 29.5, 11, y - 1.1, y, wood)
        for y in SHELVES
    ]


def books(rng, x0, x1, z, y, colors, lean=0):
    o = []
    a = x0
    while a < x1:
        t, h = rng.uniform(0.7, 1.6), rng.uniform(6.2, 9)
        o.append(box("book", a + t / 2, z, t - 0.12, 5.6, y, y + h, rng.choice(colors)))
        a += t
    return o


def yanies_shelf(x, wall):
    """Books, a basket, and the night-sky print behind her lamp."""
    rng = random.Random(3)
    y0, y1, y2, y3 = SHELVES
    z = wall + 5.5
    bright = ("cream", "mustard", "coral", "pine", "denim", "white", "blush")
    return (
        ladder(x, wall, 1, "birch")
        + [
            box("print", x + 3, wall + 1.3, 15, 0.8, y3, y3 + 20, "dark"),
            box("sky", x + 3, wall + 1.8, 13.4, 0.2, y3 + 6, y3 + 19.2, "denim"),
            box("horizon", x + 3, wall + 1.8, 13.4, 0.2, y3 + 0.8, y3 + 6, "blush"),
            lathe(
                "vase", x - 9, z, [(1.4, y3), (1.8, y3 + 2), (1, y3 + 4)], "smoke", 14
            ),
            box("box", x - 3, z + 1, 8, 5, y3, y3 + 2.8, "cream"),
            lathe(
                "globe",
                x - 11,
                z,
                [
                    (1.4, y2),
                    (0.4, y2 + 0.6),
                    (0.4, y2 + 1.6),
                    (2.2, y2 + 2.6),
                    (2.9, y2 + 4.4),
                    (2.2, y2 + 6.2),
                    (0.2, y2 + 7.2),
                ],
                "mustard",
                18,
            ),
            cushion("basket", x - 7, z, 12, 9, y0, y0 + 9, "sisal", 0.4, cuts=5),
            box("tin", x + 7, z, 12, 9, y0, y0 + 5.6, "heather", 0.7),
            cushion(
                "scarf", x + 7, z, 10, 8, y0 + 5.6, y0 + 9.4, "blush", 1, cuts=5, seed=2
            ),
        ]
        + [
            strut(
                "sprig",
                (x - 9, z, y3 + 3.6),
                (x - 9 + 2.6 * math.cos(t), z + 1.6 * math.sin(t), y3 + 9 + t % 2),
                0.16,
                0.6,
                "leaf",
                5,
            )
            for t in (0.3, 1.5, 2.8, 4, 5.2)
        ]
        + books(rng, x - 7, x + 12, z, y2, bright)
        + books(rng, x - 2, x + 12, z, y1, bright)
        + [
            lathe(
                "treat",
                x - 11 + i * 2.8,
                z + 1.5 * (i % 2),
                [(1.1, y1), (1.2, y1 + 1.6), (0.9, y1 + 2.8), (0.2, y1 + 3.4)],
                ("blush", "cream", "coral")[i],
                12,
            )
            for i in range(3)
        ]
    )


def thurstons_shelf(x, wall):
    """A HomePod, two plush friends, and very few boxes."""
    rng = random.Random(9)
    y0, y1, y2, y3 = SHELVES
    z = wall - 5.5
    ball = lambda n, bx, bz, y, r, m: lathe(
        n,
        bx,
        bz,
        [
            (
                max(0.04, r * math.sin(math.pi * i / 9)),
                y - r * math.cos(math.pi * i / 9),
            )
            for i in range(10)
        ],
        m,
        16,
    )
    o = ladder(x, wall, -1, "walnut")
    o += books(rng, x - 2, x + 12, z, y2, ("denim", "metal", "cream", "white", "pine"))
    o += [
        box("box", x - 8, z, 8, 7, y2, y2 + 5, "white", 0.5),
        box("box", x - 7, z, 9, 7, y3, y3 + 4.4, "white", 0.5),
        box("laptop", x + 1, z, 14, 9.5, y0, y0 + 0.8, "metal"),
    ]
    for bx, m, r in ((x - 1, "blush", 2.7), (x - 8, "heather", 2.9)):
        o += [
            ball("plush", bx, z, y1 + r, r, m),
            ball("head", bx, z - 1, y1 + 2.5 * r, r * 0.8, m),
            ball("snout", bx, z - 1 - r * 0.8, y1 + 2.35 * r, r * 0.32, "cream"),
        ] + [
            ball("ear", bx + s * r * 0.62, z - 0.8, y1 + 3.1 * r, r * 0.3, m)
            for s in (-1, 1)
        ]
    return o


def chaise(x, z, rot):
    """Cassina's LC4 in brown and white hide, foot toward -x before turning: 63 long, 22 wide, 27 high. A chrome cradle rests in a black steel stand."""
    seat = [
        (-29.7, 14.4),
        (-20.7, 17.4),
        (-13.6, 19.1),
        (-10, 18.2),
        (-3.5, 14),
        (3.6, 10.4),
        (7.6, 10.3),
        (15.2, 14.3),
        (22.8, 20),
        (26.4, 22.6),
        (30, 23.2),
    ]
    hide = [
        (-30.4, 11.6),
        (-31.2, 13.6),
        *((u, y + 1.1) for u, y in seat),
        (31.4, 22.9),
        (31.2, 20.6),
    ]
    arc = [
        (-21, 16.9),
        (-13.8, 11.6),
        (-6.2, 8.5),
        (0.7, 7.3),
        (8.3, 7.5),
        (15.9, 10),
        (22, 14),
        (27.4, 20),
        (29.6, 23),
    ]
    o = [pad("hide", [(x + u, y) for u, y in hide], z, 19.6, 1.5, "hide", steps=4)]
    line = lambda name, path, d, r: tube(
        name, [(x + u, z + d, y) for u, y in path], r, "chrome"
    )
    for s in (-1, 1):
        o += line("rail", curve(seat, 3), s * 9.9, 0.5)
        o += line("arc", curve(arc, 3), s * 9.9, 0.5)
        for path in (
            [(-29.7, 14.4), (-30.9, 13.4), (-31, 12), (-30.2, 11)],
            [(30, 23.2), (31, 22.4), (31.2, 21), (30.6, 19.6)],
        ):
            o += line("curl", path, s * 9.9, 0.5)
        for u, a, b in ((-8, 9.4, 17), (4.8, 7.5, 10.3), (15, 9.8, 14.2)):
            o += line("strut", [(u, a), (u, b)], s * 9.9, 0.35)
        for foot, top in ((-15, -14.2), (20.6, 18.8)):
            bm = bmesh.new()
            rings = [
                [
                    bm.verts.new(at(x + u, z + s * d, y))
                    for u, y in (
                        (foot - 0.7, 0.8),
                        (foot + 0.7, 0.8),
                        (top + 1.5, 12.2),
                        (top - 1.5, 12.2),
                    )
                ]
                for d in (10.6, 11.1)
            ]
            for a in range(4):
                b = (a + 1) % 4
                bm.faces.new((rings[0][a], rings[0][b], rings[1][b], rings[1][a]))
            for ring in rings:
                bm.faces.new(ring)
            o += [
                finish(bm, "leg", "metal"),
                lathe(
                    "foot",
                    x + foot,
                    z + s * 10.7,
                    [(1, 0.3), (1, 0.7), (0.5, 1.4)],
                    "metal",
                    12,
                ),
            ]
    for u, y in ((-30.2, 11), (30.6, 19.6)):
        o.append(
            strut("end", (x + u, z - 9.9, y), (x + u, z + 9.9, y), 0.5, 0.5, "chrome")
        )
        o += [
            box("strap", x + u, z + s * 7.4, 1.4, 1.1, y - 0.8, y + 2, "leather")
            for s in (-1, 1)
        ]
    for u in (-14.4, 19.3):
        o += [
            box("bar", x + u, z, 0.8, 21.4, 9, 10.9, "metal"),
            box("bar", x + u + (0.7 if u > 0 else -0.4), z, 0.8, 21.4, 3, 5.6, "metal"),
        ]
    roll = [(3.4, -11), (3.6, -10.6), (3.7, -9), (3.7, 9), (3.6, 10.6), (3.4, 11)]
    o += [
        box("beam", x + 2.5, z, 33, 1.8, 3.8, 5.8, "metal"),
        *(
            strut(
                "headrest",
                (x + 21, z + p, 23.6),
                (x + 21, z + q, 23.6),
                r,
                t,
                "leather",
                28,
            )
            for (r, p), (t, q) in zip(roll, roll[1:])
        ),
        *(
            box("strap", x + 25, z + s * 10.4, 7, 0.3, 21.4, 22.6, "leather", rot=0)
            for s in (-1, 1)
        ),
    ]
    return spun(o, x, z, rot)


def cat_tree(x, z):
    """Fleece perch on two sisal posts over a wooden house, a low step beside it."""
    post = lambda a, b, y0, y1: strut(
        "post", (x + a, z + b, y0), (x + a, z + b, y1), 1.7, 1.7, "sisal", 16
    )
    pad = lambda n, a, b, w, d, y: [
        box(n, x + a, z + b, w, d, y - 0.7, y + 0.1, "walnut"),
        cushion(
            "fleece",
            x + a,
            z + b,
            w - 1,
            d - 1,
            y - 0.4,
            y + 2.4,
            "cream",
            0.3,
            cuts=6,
        ),
    ]
    o = [box("base", x, z, 24, 22, 0.3, 1.4, "ash")]
    o += [
        post(3, 4, 1.4, 20),
        post(9, -5, 1.4, 20),
        post(-8, -5, 1.4, 16),
        post(-8, 4, 1.4, 16),
    ]
    o += pad("step", -8, 0, 11, 17, 16)
    hx, hz, w, d, y0, y1 = 5.5, 0, 15, 16, 20, 34
    wall = lambda a, b, ww, dd, p, q, m: box(
        "house", x + hx + a, z + hz + b, ww, dd, p, q, m
    )
    o += [
        wall(0, 0, w, d, y0, y0 + 0.8, "ash"),
        wall(0, 0, w + 0.6, d + 0.6, y1 - 0.9, y1, "ash"),
        wall(-w / 2 + 0.4, 0, 0.8, d, y0, y1 - 0.9, "ash"),
        wall(w / 2 - 0.4, 0, 0.8, d, y0, y1 - 0.9, "ash"),
        wall(0, -d / 2 + 0.4, w, 0.8, y0, y1 - 0.9, "ash"),
        wall(-w / 2 + 1.9, d / 2 - 0.4, 3.8, 0.8, y0, y1 - 0.9, "white"),
        wall(w / 2 - 1.9, d / 2 - 0.4, 3.8, 0.8, y0, y1 - 0.9, "white"),
        wall(0, d / 2 - 0.4, w - 7.6, 0.8, y0, y0 + 3, "white"),
        wall(0, d / 2 - 0.4, w - 7.6, 0.8, y1 - 3.6, y1 - 0.9, "white"),
        lathe(
            "mat",
            x + hx,
            z + 3,
            [(0.2, y1 + 0.5), (4.4, y1 + 0.5), (4.6, y1)],
            "sisal",
            28,
        ),
        post(1, -5, y1, 48),
        post(9, -5, y1, 48),
    ]
    return o + pad("perch", 2, -5, 23, 12, 48)


def ramp(x, z):
    """Chance's ramp up to the bed, low end away from it: two birch sides, each cut out in the middle, with a black grip let in between them."""
    w, d, hi, lo, thick = 16, 17, 13, 5, 0.9
    outer = [(-w / 2, 0.3), (w / 2, 0.3), (w / 2, lo), (-w / 2, hi)]
    inner = [
        (-w / 2 + 1.9, 2.4),
        (w / 2 - 1.9, 2.4),
        (w / 2 - 2.6, 3.7),
        (-w / 2 + 1.9, hi - 3.2),
    ]
    o = []
    for s in (-1, 1):
        bm = bmesh.new()
        near, far = [
            [
                [bm.verts.new(at(x + u, z + s * v, y)) for u, y in ring]
                for ring in (outer, inner)
            ]
            for v in (d / 2, d / 2 - thick)
        ]
        for i in range(4):
            k = (i + 1) % 4
            for a, b in (near, far, (near[0], far[0]), (near[1], far[1])):
                bm.faces.new((a[i], a[k], b[k], b[i]))
        o.append(finish(bm, "side", "birch"))
    slope = (hi - lo) / w
    between = d - 2 * thick
    deck = lambda n, u0, u1, y0, y1, m: box(
        n, x + (u0 + u1) / 2, z, u1 - u0, between, y0, y1, m
    )
    o += [
        deck("front", w / 2 - 1.1, w / 2 - 0.2, 1.2, lo - 0.6, "birch"),
        deck("back", -w / 2 + 0.2, -w / 2 + 1.1, 1.2, hi - 1.4, "birch"),
    ]
    for n, lift, m in (("board", -1, "birch"), ("grip", -0.3, "grip")):
        sheet = box(n, x, z, w - 0.4, between, 0, 0.6, m)
        for v in sheet.data.vertices:
            v.co.z += (lo + slope * (x + w / 2 - v.co.x / IN) + lift - 0.6) * IN
        o.append(sheet)
    return o + [
        strut(
            "lip",
            (x + w / 2 - 0.2, z - between / 2, lo - 0.5),
            (x + w / 2 - 0.2, z + between / 2, lo - 0.5),
            0.45,
            0.45,
            "grip",
            12,
        )
    ]


def basket(x, z):
    """Open rattan basket heaped with cream blankets, which show through the loops of its weave."""
    top = 12.6
    at_y = lambda y: 7.9 + 1.7 * y / top
    ring = lambda y, r, sides: tube(
        "rattan",
        [
            (x + at_y(y) * math.cos(t), z + at_y(y) * math.sin(t), y)
            for t in (math.tau * i / 28 for i in range(29))
        ],
        r,
        "wicker",
        sides,
    )
    o = ring(0.8, 0.45, 6) + ring(6.4, 0.28, 5) + ring(top, 0.55, 7)
    n = 11
    for i in range(n):
        for side in (-1, 1):
            loop = []
            for k in range(11):
                y = 0.8 + (top - 0.8) * k / 10
                t = (
                    math.tau
                    / n
                    * (i + side * 0.5 * abs(math.sin(math.tau * k / 10)) ** 0.6)
                )
                loop.append((x + at_y(y) * math.cos(t), z + at_y(y) * math.sin(t), y))
            o += tube("rattan", loop, 0.2, "wicker", 5)
    for s in (-1, 1):
        o += tube(
            "handle",
            [
                (x + s * r, z + b, y)
                for r, b, y in (
                    (9.5, -3, 12.6),
                    (10.1, -2.6, 15),
                    (10.3, -1.4, 16),
                    (10.3, 1.4, 16),
                    (10.1, 2.6, 15),
                    (9.5, 3, 12.6),
                )
            ],
            0.5,
            "wicker",
            7,
        )
    bm = bmesh.new()
    rings = []
    # up the inside of the weave, then over a rounded heap
    for r, y in [(at_y(y) - 0.7, y) for y in (1, 3, 5, 7, 9, 11, 12.4)] + [
        (8.8 * math.cos(a), 12.6 + 3.4 * math.sin(a))
        for a in (0.3, 0.55, 0.8, 1.05, 1.3, 1.5)
    ]:
        ring_ = []
        for i in range(56):
            t = math.tau * i / 56
            p = Vector((math.cos(t) * r * 0.16, math.sin(t) * r * 0.16, y * 0.13))
            crease = abs(noise.noise(p * 1.1 + Vector((3, 1, 0))))
            deep = min(1, crease * 2.4)
            high = max(0, y - 12)
            ring_.append(
                bm.verts.new(
                    at(
                        x + (r - 0.7 * (1 - deep)) * math.cos(t),
                        z + (r - 0.7 * (1 - deep)) * math.sin(t),
                        y
                        - (1 - deep) * min(0.8, high)
                        + 1.6 * noise.noise(p * 2) * min(1, high),
                    )
                )
            )
        rings.append(ring_)
    for a, b in zip(rings, rings[1:]):
        for i in range(56):
            bm.faces.new((a[i], a[(i + 1) % 56], b[(i + 1) % 56], b[i]))
    bm.faces.new(rings[-1])
    o.append(finish(bm, "blankets", "cream", True))
    folds = (
        (-3.4, -1.6, 14.2, 9, 7.6, 25),
        (2.6, 0.8, 15.2, 8.4, 7, -40),
        (0.4, -4.6, 14, 7.6, 5.6, 80),
    )
    for i, (a, b, y, w, d, rot) in enumerate(folds):
        o += spun(
            [
                cushion(
                    "blanket",
                    x + a,
                    z + b,
                    w,
                    d,
                    y - 2.6,
                    y + 1.8,
                    "linen",
                    0.9,
                    cuts=7,
                    tilt=(12, -10, 14)[i],
                    seed=i + 3,
                )
            ],
            x + a,
            z + b,
            rot,
        )
    return o


def mantelpiece(x, y):
    """The camera, two frames, dried flowers in a vase, and a candle, along z on the mantel."""
    rng = random.Random(6)
    o = [
        lathe("camera", x, 205, [(1.9, y), (1.7, y + 2.6), (1.1, y + 3)], "white", 18),
        lathe(
            "eye",
            x,
            205,
            [
                (0.2, y + 2.6),
                (1.5, y + 3.4),
                (1.9, y + 4.7),
                (1.5, y + 6),
                (0.2, y + 6.8),
            ],
            "dark",
            18,
        ),
        lathe(
            "candle",
            x - 1,
            266,
            [(1.5, y), (1.5, y + 3.8), (1.2, y + 3.8), (1.2, y + 3)],
            "walnut",
            18,
        ),
        lathe(
            "vase",
            x,
            256,
            [(1.8, y), (2.9, y + 2.4), (2.8, y + 5), (1.6, y + 7), (1.7, y + 7.8)],
            "cream",
            24,
        ),
    ]
    for z, w, h, inner in ((223, 6, 8, "denim"), (239, 11.4, 10, "bark")):
        o += [
            box("frame", x + 1, z, 0.9, w, y, y + h, "white"),
            box("photo", x + 0.5, z, 0.2, w - 2, y + 1, y + h - 1, inner),
        ]
        o.append(
            box(
                "figure",
                x + 0.36,
                z + 0.3,
                0.12,
                w * 0.34,
                y + 1.4,
                y + h * 0.62,
                "mustard" if w < 8 else "blush",
            )
        )
    for i in range(11):
        t, lean = i * 2.4, rng.uniform(1.6, 4.4)
        tip = (
            x + lean * 0.6 * math.cos(t),
            256 + lean * 1.3 * math.sin(t),
            y + rng.uniform(11, 16),
        )
        o.append(strut("stem", (x, 256, y + 7), tip, 0.14, 0.14, "leaf", 5))
        r, m = rng.choice(
            (
                (1.7, "cream"),
                (1.1, "mustard"),
                (0.9, "leaf"),
                (1.5, "cream"),
                (1.2, "rose"),
            )
        )
        o.append(
            lathe(
                "bloom",
                tip[0],
                tip[1],
                [
                    (0.1, tip[2] - r * 0.7),
                    (r, tip[2]),
                    (r * 0.5, tip[2] + r * 0.7),
                    (0.1, tip[2] + r * 0.5),
                ],
                m,
                9,
            )
        )
    return o


def furnish(main):
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == "light.main_bedroom_" + name
    )
    keep = (
        F.windows(*WINDOW[:3], LOW, PANE, 3)
        + F.shutter_door(*DOOR[:3], 82, 3)
        + casing(478.5, 506, 348, 82)
        + hall_door()
        + crown()
        + mirrored(
            F.fireplace(
                STONE,
                236.5,
                37.5,
                53,
                (20.5, 13, 35),
                (37.5, 21, 13),
                (
                    (4.6, 77, 53, 60),
                    (6.4, 79, 60, 61.6),
                    (8.6, 81, 61.6, 63),
                    (11, 84, 63, 64.2),
                ),
                doors=True,
            ),
            STONE,
        )
        + mantelpiece(594, 64.2)
        + bed(356.2, 219, 320, 239, 302)
        + yanies_shelf(389, 186.5)
        + thurstons_shelf(389, 347.8)
        + spun(
            F.lounge(460, 206, "walnut", "ink", (-7.5, -2.5, 2.5, 7.5)), 460, 206, 90
        )
        + cat_tree(487, 201)
        + chaise(518.3, 260.5, 62)
        + ramp(454.5, 283)
        + basket(589, 305)
    )
    keep += [
        box("rug", 469.5, 278, 53, 36, 0.3, 0.8, "haze"),
        box("purifier", 571.5, 195.5, 13.4, 12.6, 0.3, 12.4, "rose", 1, 3),
        box("purifier", 571.5, 195.5, 13.4, 12.6, 12.4, 21.4, "white", 1, 3),
        *F.tray_table(431, 198, "clay", 80),
        box("bin", 362.4, 197, 9, 14, 0.3, 17, "dark", 1),
        *F.register(361.3, 323.6, "z", "brass"),
        *F.register(471, 192, "x", "bark"),
        *F.outlet(511.5, 186.8, "x"),
        *F.outlet(545, 347.6, "x"),
        box("switch", 513, 186.8, 4.6, 0.4, 43, 48, "white"),
        box("switch", 556.5, 347.6, 8, 0.4, 43, 48, "white"),
        *F.outlet(599.6, 296, "z"),
    ]
    glows = []
    for parts, lit in (
        L.fluff(light("fluff_floor_lamp"), 50, 8.6, 0.3),
        L.fluff(light("yanie_fluff_lamp"), 66.4, 4.6, SHELVES[-1]),
        L.fluff(light("thurston_fluff_lamp"), 66, 4.4, SHELVES[-1]),
        L.backlit(light("cloud_painting"), *PAINTING, 348),
    ):
        keep += parts
        glows += lit
    return keep, glows, [], {}
