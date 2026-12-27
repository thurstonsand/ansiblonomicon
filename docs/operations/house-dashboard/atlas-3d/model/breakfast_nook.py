"""The breakfast nook, from Thurston's scan and photos: a vaulted room with a gable window. The Christmas tree is not here: it comes and goes, so model/tree.py makes it and the page draws it."""

import random

from PIL import Image, ImageDraw
import furniture as F
from kit import *
import lights as L
import numpy as np
import tree

PALETTE.update(
    {
        "vault": PALETTE["ceiling"],
        "cut trim": PALETTE["trim"],
        "cobalt": ((0.006, 0.05, 0.27), 0.4),
        "lime": ((0.50, 0.58, 0.20), 0.4),
        "azure": ((0.03, 0.22, 0.46), 0.5),
        "forest": ((0.014, 0.085, 0.03), 0.5),
        "blond": ((0.70, 0.55, 0.41), 0.5),
        "rim": ((0.46, 0.49, 0.56), 0.2),
        "bumper": ((0.55, 0.56, 0.57), 0.4),
        "gilt": ((0.42, 0.28, 0.08), 0.3),
        "statice": ((0.20, 0.12, 0.19), 1),
        "cord": ((0.24, 0.05, 0.04), 1),
        "mortise": ((0.66, 0.66, 0.63), 0.6),
        "pane": ((0.80, 0.83, 0.92), 0.1),
        "globe": ((0.95, 0.93, 0.88), 0.1),
        "stain": ((1, 1, 1), 0.3),
    }
)
WEST, EAST, NORTH, FRONT = 750.4, 921.2, 636.5, 781.4
RIDGE, FOOT, SLOPE, HALF = 835.8, 92.5, 0.83, 85.4
TALL = 163.4
BENDS = ((RIDGE,), ())
ROOM = [[WEST, NORTH, EAST - WEST, FRONT - NORTH]]
FLOORS = [[*ROOM[0]], [817, 634.5, 33.1, 2]]
WINDOW, KITCHEN = [798, FRONT, 73.5, 6.5], [817, 634.5, 33.1, 2]
# the foyer draws the jambs of its opening, so this is only the hole in the wall's face
FOYER = [WEST - 0.04, 640, 0.04, 61.2]
OPENINGS = [(WINDOW, 9, 999), (KITCHEN, 0, 81), (FOYER, 0, 81)]
EDGES = [752.8, 918.8, 638.9, 778.6]
# where the page slices the chair rails at the corners once a wall is lowered
BEHIND = [
    *((x, z, 2.2, 0.06, 30) for x in (WEST, EAST - 2.2) for z in (638.92, 778.52)),
    *((x, z, 0.06, 2.2, 30) for x in (752.82, 918.72) for z in (NORTH, FRONT - 2.2)),
]
ROOF = [TALL, FOOT, SLOPE, HALF, RIDGE]
SKIRT = 0.3
CANVAS = None
# the strip of leaded glass over the shutters, left to right as seen from inside, then foot and head
STAIN = {"image": "glass.webp", "box": [871.2, 798.3, 83.6, 94], "plane": [1, 785]}
TREE = "light.breakfast_nook_christmas_tree_lights"


def top(x, z):
    return FOOT + SLOPE * (HALF - abs(x - RIDGE))


def facet(name, points, z, mat):
    """An upright outline of (x, y) points facing -z."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(x, z, y)) for x, y in points])
    f.normal_update()
    if f.normal.dot(Vector((0, 1, 0))) < 0:
        f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


GLASS = [(799, 109), (871, 109), (871, 127), (RIDGE, 156.6), (799, 127)]


def walls():
    """The front wall over the shuttered window, round the gable window."""
    z = FRONT - 0.12
    peak = (RIDGE, TALL)
    under, over_a, over_b = 94, top(798, 0), top(871.5, 0)
    return [
        facet("wall", p, z, "wall")
        for p in (
            [(798, under), (871.5, under), (871.5, 109), (798, 109)],
            [(798, 109), (799, 109), (799, 127), (RIDGE, 156.6), peak, (798, over_a)],
            [
                (871.5, 109),
                (871.5, over_b),
                peak,
                (RIDGE, 156.6),
                (871, 127),
                (871, 109),
            ],
        )
    ]


# ---- trim run along a wall: each side says how a distance along it and out from it lands on the plan
SIDES = {
    "north": (lambda t, o: (t, NORTH + o), (0, 1)),
    "front": (lambda t, o: (t, FRONT - o), (0, -1)),
    "west": (lambda t, o: (WEST + o, t), (1, 0)),
    "east": (lambda t, o: (EAST - o, t), (-1, 0)),
}


def run(side, t0, t1, shape, corner0, corner1):
    """Molding along a wall, its (out, height) outline mitred where it meets a corner and closed where it stops. At a corner it is also closed inside, where the page slices it when the wall round the corner is lowered."""
    place, n = SIDES[side]
    P = lambda t, o, y: (*place(t, o), y)
    out = []
    for (a, y0), (b, y1) in zip(shape, shape[1:]):
        rise = math.hypot(b - a, y1 - y0)
        tilt = ((y0 - y1) / rise, (b - a) / rise)  # the outline runs from the top down
        out.append(
            quad(
                "molding",
                [
                    P(t0 + corner0 * a, a, y0),
                    P(t1 - corner1 * a, a, y0),
                    P(t1 - corner1 * b, b, y1),
                    P(t0 + corner0 * b, b, y1),
                ],
                (n[0] * tilt[0], n[1] * tilt[0], tilt[1]),
                "trim",
            )
        )
    along = place(1, 0)[0] - place(0, 0)[0], place(1, 0)[1] - place(0, 0)[1]
    near, far = EDGES[:2] if along[0] else EDGES[2:]
    for corner, stop, cut, way in (
        (corner0, t0, near + 0.05, -1),
        (corner1, t1, far - 0.05, 1),
    ):
        end = [P(cut if corner else stop, a, y) for a, y in shape]
        face = (along[0] * way, along[1] * way, 0)
        out.append(quad("molding", end, face, "cut trim" if corner else "trim"))
    return out


def framed(side, t0, t1, y0=5.6, y1=30.2):
    """A picture-frame molding on the wainscot: up off the wall, over, and back down inside."""
    place, n = SIDES[side]
    steps = [(0, 0.3), (0.5, 1), (1.3, 0.85), (2.1, 0.3)]
    ring = lambda i, o: [
        (*place(t, o), y)
        for t, y in (
            (t0 + i, y0 + i),
            (t1 - i, y0 + i),
            (t1 - i, y1 - i),
            (t0 + i, y1 - i),
        )
    ]
    out = []
    for a, b in zip(steps, steps[1:]):
        p, q = ring(*a), ring(*b)
        for k in range(4):
            j = (k + 1) % 4
            out.append(quad("frame", [p[k], p[j], q[j], q[k]], (*n, 0), "trim"))
    return out


CAP = [(0, 37), (1.4, 36.5), (1.4, 35.7), (0.7, 35.1), (0.3, 34.5)]
RAIL = [(0.3, 33.9), (1, 33.4), (2.1, 32.7), (2.1, 32), (1.1, 31.3), (0.3, 30.9)]


def wainscot():
    """White below a two-part chair rail, with a row of framed panels, all round the room."""
    o = []
    for side, t0, t1, a, b, panels in (
        ("north", WEST, 814.4, 1, 0, ((753, 780), (783.4, 811.5))),
        ("north", 853.8, EAST, 0, 1, ((856.8, 886), (889, 918))),
        (
            "east",
            NORTH,
            FRONT,
            1,
            1,
            tuple((639.8 + 28.2 * i, 665.2 + 28.2 * i) for i in range(5)),
        ),
        ("west", 701.2, FRONT, 0, 1, ((708.6, 740), (743.6, 777.6))),
        ("front", WEST, 794.4, 1, 0, ((754, 791.5),)),
        ("front", 874.8, EAST, 0, 1, ((878, 917.6),)),
    ):
        place, n = SIDES[side]
        o.append(
            quad(
                "wainscot",
                [
                    (*place(t, 0.3), y)
                    for t, y in ((t0, 5), (t1, 5), (t1, 37), (t0, 37))
                ],
                (*n, 0),
                "trim",
            )
        )
        o += run(side, t0, t1, CAP, a, b) + run(side, t0, t1, RAIL, a, b)
        for p, q in panels:
            o += framed(side, p, q)
    return o


def cased(outline, wide, z, out, closed=True):
    """Stepped casing round an opening in a wall that faces -z or +z (`out` says which), from its inner (x, y) outline outward."""
    n = len(outline)
    cx, cy = (sum(p[i] for p in outline) / n for i in (0, 1))
    steps = [(0, 0), (0, 0.7), (0.3, 1), (0.45, 0.8), (0.8, 1.2), (1, 1.2), (1, 0)]
    dirs = []
    for i in range(n):
        p, q, r = outline[i - 1], outline[i], outline[(i + 1) % n]
        edges = [
            e
            for e, there in (((p, q), closed or i), ((q, r), closed or i < n - 1))
            if there
        ]
        N = []
        for a, b in edges:
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            m = ((b[1] - a[1]) / l, (a[0] - b[0]) / l)
            mid = ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy)
            N.append(m if m[0] * mid[0] + m[1] * mid[1] > 0 else (-m[0], -m[1]))
        s = [sum(m[k] for m in N) / len(N) for k in (0, 1)]
        d = s[0] ** 2 + s[1] ** 2
        dirs.append((s[0] / d, s[1] / d))
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(at(x + dx * wide * u, z + out * h, y + dy * wide * u))
            for (x, y), (dx, dy) in zip(outline, dirs)
        ]
        for u, h in steps
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            bm.faces.new((a[i], a[k], b[k], b[i]))
    return finish(bm, "casing", "trim")


def lining(outline, z0, z1, thick, mat, closed=True):
    """Boards lining an opening, `thick` toward its middle."""
    cx, cy = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))
    reach = lambda p: math.hypot(p[0] - cx, p[1] - cy)
    inner = [
        (
            x + (cx - x) * thick * 1.3 / reach((x, y)),
            y + (cy - y) * thick * 1.3 / reach((x, y)),
        )
        for x, y in outline
    ]
    bm = bmesh.new()
    rings = [
        [bm.verts.new(at(x, z, y)) for x, y in line]
        for line, z in ((outline, z0), (inner, z0), (inner, z1), (outline, z1))
    ]
    n = len(outline)
    for a, b in zip(rings, rings[1:]):
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            bm.faces.new((a[i], a[k], b[k], b[i]))
    return finish(bm, "lining", mat)


def front_window():
    """Three shuttered lights under a strip of leaded glass, in one casing, and the five-sided window above."""
    box_ = [(798, 9), (871.5, 9), (871.5, 94), (798, 94)]
    o = [
        cased(box_, 3.6, FRONT, -1),
        lining(box_, FRONT, 787.6, 0.4, "trim"),
        cased(GLASS, 4, FRONT, -1),
        lining(GLASS, FRONT, 787.6, 0.4, "trim"),
        lining(
            [(x + (RIDGE - x) * 0.012, y + (124 - y) * 0.012) for x, y in GLASS],
            785.4,
            787,
            1.1,
            "bronze",
        ),
        box("transom bar", 834.75, 783.6, 73, 5, 81.4, 83.6, "trim"),
    ]
    # the sashes outside the shutters
    for x in (799.2, 822.6, 847, 870.3):
        o.append(box("mullion", x, 786.6, 2.4, 1.4, 9, 81.4, "trim"))
    for y in (10.2, 46, 80.4):
        o.append(box("sash rail", 834.75, 786.6, 71, 1.4, y - 1, y + 1, "trim"))
    for x0, x1, hung in ((798.6, 822.6, 0), (823.2, 846.6, 0), (847.6, 871, 1)):
        o += shutter(x0, x1, 9.6, 81.2, 782.2, hung)
    return o


def shutter(x0, x1, y0, y1, z, hung):
    """A plantation shutter: two stiles, two rails, wide louvres a little past level, and a tilt rod."""
    c, w = (x0 + x1) / 2, x1 - x0
    o = [box("stile", x, z, 2, 1.2, y0, y1, "trim") for x in (x0 + 1, x1 - 1)] + [
        box("rail", c, z, w - 4, 1.2, a, b, "trim")
        for a, b in ((y0, y0 + 3.8), (y1 - 3.9, y1))
    ]
    lo, hi = y0 + 3.8, y1 - 3.9
    n = round((hi - lo) / 2.55)
    for i in range(n):
        y = lo + (hi - lo) * (i + 0.5) / n
        bm = bmesh.new()
        lean = math.radians(16)
        ends = [
            [
                bm.verts.new(
                    at(
                        x,
                        z + u * math.cos(lean) - v * math.sin(lean),
                        y + u * math.sin(lean) + v * math.cos(lean),
                    )
                )
                for u, v in ((-1.35, 0), (0, 0.24), (1.35, 0), (0, -0.24))
            ]
            for x in (x0 + 2, x1 - 2)
        ]
        for k in range(4):
            bm.faces.new(
                (ends[0][k], ends[0][(k + 1) % 4], ends[1][(k + 1) % 4], ends[1][k])
            )
        o.append(finish(bm, "louvre", "trim"))
    o.append(box("tilt rod", c, z - 1.6, 0.6, 0.5, lo + 0.6, hi - 0.4, "trim"))
    edge = x1 if hung else x0
    o += [
        box("hinge", edge, z - 0.7, 0.8, 0.5, y - 1.5, y + 1.5, "bronze")
        for y in (y0 + 5, 45, y1 - 5)
    ]
    return o


def picture():
    """The leaded strip as light passes through it: hammered glass, four bevelled diamonds, and four bevelled petals in the middle. Alpha is how milky the glass is."""
    w, h, k = 72.9, 10.4, 20
    size, fine = (round(w * k), round(h * k)), 4
    big = [s * fine for s in size]
    lead, clear, bevel = (Image.new("L", big) for _ in range(3))
    P = lambda u, v: ((u + w / 2) * k * fine, (h / 2 - v) * k * fine)
    line = lambda pts, wide=0.22: ImageDraw.Draw(lead).line(
        [P(*p) for p in pts], 255, round(wide * k * fine), "curve"
    )

    def gem(pts):
        cx, cy = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
        ImageDraw.Draw(clear).polygon([P(*p) for p in pts], 255)
        # the ground edge catches the sky along its lower sides
        low = [p for p in pts if p[1] <= cy + 0.05]
        small = [(cx + (x - cx) * 0.7, cy + (y - cy) * 0.7) for x, y in low]
        ImageDraw.Draw(bevel).polygon([P(*p) for p in [*low, *reversed(small)]], 255)
        line([*pts, pts[0], pts[1]])

    line([(-w / 2, 0), (w / 2, 0)])
    middles = (-28, -15.2, 0, 15.2, 28)
    for u in middles:
        line([(u, -h / 2), (u, h / 2)])
    for u in middles:
        if u:
            gem([(u - 3, 0), (u, 2.2), (u + 3, 0), (u, -2.2)])
    bow = lambda pts: [tuple(p) for p in curve(pts, 8)]
    side = bow([(1.1, 1.05), (1.7, 1.65), (2.6, 1.3), (3.4, 0.5), (4.4, 0)])
    tip = bow([(1.1, 1.05), (1.35, 1.75), (0.85, 2.5), (0, 3.2)])
    for s in (-1, 1):
        gem(
            [
                (0, 0),
                *((s * u, v) for u, v in side),
                *((s * u, -v) for u, v in reversed(side)),
            ]
        )
    for s in (1, -1):
        gem(
            [
                (0, 0),
                *((u, s * v) for u, v in tip),
                *((-u, s * v) for u, v in reversed(tip)),
            ]
        )
    lay = [
        np.asarray(m.resize(size, Image.LANCZOS), np.float32)[..., None] / 255
        for m in (clear, bevel, lead)
    ]
    rng = np.random.default_rng(4)
    grain = sum(
        np.asarray(
            Image.fromarray(
                (rng.random((size[1] // s, size[0] // s)) * 255).astype(np.uint8)
            ).resize(size, Image.BICUBIC),
            np.float32,
        )
        / 510
        for s in (4, 9)
    )[..., None]
    rgb = np.array([0.72, 0.80, 0.88]) * (0.72 + 0.5 * grain)
    alpha = np.full_like(grain, 0.35)
    for layer, color, milk in (
        (lay[0], (0.60, 0.64, 0.68), 0.04),
        (lay[1], (0.97, 0.99, 1), 0.2),
        (lay[2], (0.10, 0.09, 0.08), 0.9),
    ):
        rgb = rgb * (1 - layer) + np.array(color) * layer
        alpha = alpha * (1 - layer) + milk * layer
    out = np.concatenate((rgb, alpha), -1)
    return Image.fromarray(np.round(np.clip(out, 0, 1) * 255).astype(np.uint8))


# ---- things
def spin(name, p, way, profile, mat, sides=20):
    """Like lathe, round an axis that starts at p = (x, z, y) and points `way`; the profile is (radius, distance along it)."""
    a = at(*p)
    d = Vector((way[0], -way[1], way[2])).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(a + (d * s + (u * math.cos(t) + v * math.sin(t)) * r) * IN)
            for t in (math.tau * i / sides for i in range(sides))
        ]
        for r, s in profile
    ]
    for p0, p1 in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((p0[i], p0[(i + 1) % sides], p1[(i + 1) % sides], p1[i]))
    if profile[-1][0] < 0.1:
        bm.faces.new(rings[-1])
    return finish(bm, name, mat, True)


def uplighter(f, joint, way, mat):
    """IKEA PS 2026 by Lex Pott: a steel tube cut at 45 degrees, so its trumpet shade turns to any side; 11 inch cone for a foot, 6 inch shade."""
    e, x, z = f["entity"], f["x"], f["y"]
    parts = [
        lathe(
            "foot",
            x,
            z,
            [
                (5.5, 0.3),
                (5.5, 0.55),
                (3.9, 1.6),
                (2.4, 3.2),
                (1.4, 5.4),
                (0.85, 8.4),
                (0.78, 10),
            ],
            mat,
            28,
        ),
        strut("tube", (x, z, 9.8), (x, z, 40), 0.78, 0.78, mat, 14),
        strut("tube", (x, z, 40.1), (x, z, joint), 0.78, 0.78, mat, 14),
        spin(
            "shade",
            (x, z, joint - 0.4),
            way,
            [
                (0.78, 0),
                (0.8, 1.6),
                (1.1, 2.6),
                (1.8, 3.9),
                (3.12, 5.9),
                (3.15, 6),
                (3, 5.9),
            ],
            mat,
            28,
        ),
    ]
    inner = spin(
        "glow:" + e,
        (x, z, joint - 0.4),
        way,
        [(3, 5.88), (1.7, 3.9), (1.25, 3.2), (1.2, 3.1), (0.05, 3.15)],
        "shade",
        20,
    )
    l = math.sqrt(sum(v * v for v in way))
    angle, up = (
        math.degrees(math.atan2(way[1], way[0])),
        math.degrees(math.asin(way[2] / l)),
    )
    # a GU10 reflector throws most of its light down a narrow beam and fades from there; the edge on the wall is the shade's own rim
    L.lamps[e] = [
        L.aim(
            L.emitter(
                "SPOT",
                f,
                joint - 0.4,
                energy=power * L.WATTS,
                spot_size=math.radians(wide),
                spot_blend=1,
                shadow_soft_size=0.55 * IN,
            ),
            angle,
            up,
            4.6,
        )
        for power, wide in ((2.5, 170), (1.3, 66))
    ]
    return parts, [inner]


def lixhult(x, z):
    """IKEA LIXHULT, powder-coated steel, doors toward -z: a blue 35 cm cube on a green 35 by 60 cm cabinet on its legs."""
    w, h1, h2, leg = 13.78, 23.62, 13.78, 8.66
    front = z - w / 2
    o = [
        box(
            "leg",
            x + a * (w / 2 - 0.5),
            z + b * (w / 2 - 0.5),
            0.9,
            0.9,
            0.3,
            leg,
            "forest",
        )
        for a in (-1, 1)
        for b in (-1, 1)
    ]
    for y, h, mat in ((leg, h1, "forest"), (leg + h1 + 0.1, h2, "azure")):
        o.append(box("cabinet", x, z, w, w, y, y + h, mat))
        # the seam round the door, and the door inside it
        o.append(
            box("seam", x, front - 0.02, w - 1.1, 0.1, y + 0.55, y + h - 0.55, "dark")
        )
        o.append(box("door", x, front - 0.06, w - 1.4, 0.12, y + 0.7, y + h - 0.7, mat))
        mid = y + h / 2
        o.append(
            strut(
                "tab",
                (x - w / 2 + 1.15, front - 0.1, mid),
                (x - w / 2 + 1.15, front - 0.75, mid),
                0.42,
                0.42,
                mat,
                10,
            )
        )
    return o


def cooler(x, z):
    """The Hisense: black cabinet, frameless black glass door toward -z, 23.4 wide, 22.6 deep, 32.2 high."""
    w, d, h = 23.4, 22.6, 32.2
    front = z - d / 2
    o = [
        box("case", x, z + 1.1, w - 0.4, d - 2.2, 1.2, h, "metal"),
        box("gasket", x, front + 1.85, w - 0.6, 0.8, 1.5, h - 0.3, "dark"),
        box("door", x, front + 0.9, w, 1.3, 1.2, h - 0.2, "metal"),
        box("glass", x, front + 0.12, w + 0.1, 0.24, 1.1, h - 0.15, "smoked"),
        box("hinge", x - w / 2 + 2, front + 1.4, 3.4, 2, h - 0.1, h + 0.5, "dark"),
    ]
    o += [
        lathe("foot", x + a * 10, z + b * 9, [(0.8, 0.3), (0.8, 1.3)], "dark", 10)
        for a in (-1, 1)
        for b in (-1, 1)
    ]
    text = bpy.data.curves.new("name", "FONT")
    text.body, text.size, text.align_x, text.resolution_u = (
        "Hisense",
        1.05 * IN,
        "CENTER",
        1,
    )
    t = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(t)
    me = bpy.data.meshes.new_from_object(t)
    bpy.data.objects.remove(t)
    # upright, read from -z, so its left is toward +x
    me.transform(
        Matrix.Translation(at(x, front - 0.03, h - 4.6))
        @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    )
    me.materials.clear()
    me.materials.append(material("chrome"))
    t = bpy.data.objects.new("name", me)
    bpy.context.collection.objects.link(t)
    me.update()
    if me.polygons[0].normal.y < 0:
        me.flip_normals()
    return [*o, t]


def rounded(points, r, n=4):
    """A path with each inner corner turned in a bend that starts r before it."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        a, b, c = map(Vector, (a, b, c))
        p = b + (a - b).normalized() * min(r, (a - b).length * 0.49)
        q = b + (c - b).normalized() * min(r, (c - b).length * 0.49)
        for t in (i / n for i in range(n + 1)):
            out.append(tuple(p.lerp(b, t).lerp(b.lerp(q, t), t)))
    return [*out, points[-1]]


SEAT = [
    (10, 16.4),
    (9.5, 17.2),
    (7.5, 17.5),
    (2, 17),
    (-3, 16.6),
    (-6.4, 17.1),
    (-8.6, 19),
    (-9.8, 22.4),
    (-10.6, 26.6),
    (-11.4, 30.6),
    (-11.9, 32.2),
]


def tobias(x, z, face):
    """IKEA TOBIAS: one clear shell on a chromed cantilever, 21 5/8 wide, 22 deep, 32 1/4 high. Returns the frame, and the shell, which is glass. `face` is where the sitter looks, in plan degrees."""
    line = curve(SEAT, 2)
    half = lambda y: (
        9.4 if y < 19 else 9.4 - 0.9 * math.sin(min(1, (y - 19) / 9) * math.pi / 2)
    )
    nv = 8
    rows = []
    for i, (f, y) in enumerate(line):
        left = len(line) - 1 - i
        pull = (
            (0.6, 0.86, 0.95)[left] if left < 3 else 0.93 if i == 0 else 1
        )  # round corners at the top of the back
        row = []
        for k in range(nv + 1):
            v = 2 * k / nv - 1
            lift = 0.9 * abs(v) ** 4 * (1 if y < 24 else max(0, 1 - (y - 24) / 8))
            row.append(
                (
                    x + f + (0.4 * lift if y > 19 else 0),
                    z + v * half(y) * pull,
                    y + (lift if y < 19 else 0),
                )
            )
        rows.append(row)
    bm = bmesh.new()
    V = [[bm.verts.new(at(*p)) for p in row] for row in rows]
    for a, b in zip(V, V[1:]):
        for k in range(nv):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    shell = finish(bm, "glass:pane", "pane", True)
    edge = [
        *(r[0] for r in rows),
        *rows[-1][1:-1],
        *(r[-1] for r in reversed(rows)),
        *reversed(rows[0][1:-1]),
        rows[0][0],
    ]
    o = tube("rim", edge, 0.17, "rim", 4)
    w = 8.9
    frame = rounded(
        [
            (x - 1, z - w, 0.95),
            (x + 9.4, z - w, 0.95),
            (x + 9.4, z - w, 15.7),
            (x - 7.6, z - w * 0.72, 15.4),
            (x - 7.6, z + w * 0.72, 15.4),
            (x + 9.4, z + w, 15.7),
            (x + 9.4, z + w, 0.95),
            (x - 11, z + w, 0.95),
            (x - 11, z - w, 0.95),
            (x - 1, z - w, 0.95),
        ],
        2.8,
    )
    o += tube("frame", frame, 0.5, "chrome", 8)
    o += [
        lathe(
            "bumper",
            x + a,
            z + b,
            [(0.95, y - 0.9), (0.95, y), (0.05, y + 0.05)],
            "bumper",
            12,
        )
        for a, b, y in (
            (4.6, -8, 17),
            (4.6, 8, 17),
            (-4.4, -6.9, 16.5),
            (-4.4, 6.9, 16.5),
        )
    ]
    return spun(o, x, z, face), spun([shell], x, z, face)


def bistro(x, z):
    """A round blond top on three crossing legs, one blond and two black, tied by a red cord."""
    o = [plate("top", oblong(x, z, 23.4, 23.4, 11.7, 9), 25.4, 26.3, "blond", 0.35, 2)]
    feet = [((882.6, 671), "blond"), ((873.6, 688.8), "metal"), ((891, 689.2), "metal")]
    knees = []
    for (fx, fz), mat in feet:
        dx, dz = x - fx, z - fz
        head = (x + dx * 0.16, z + dz * 0.16, 25.3)
        o.append(strut("leg", (fx, fz, 0.3), head, 0.72, 0.85, mat, 10))
        knees.append((fx + (head[0] - fx) * 0.36, fz + (head[1] - fz) * 0.36, 9.3))
    return o + tube("cord", [*knees, knees[0]], 0.16, "cord", 5)


def flowers(x, z, y):
    """Dried statice in a little brass bulb of a vase."""
    rng = random.Random(8)
    o = [
        lathe(
            "vase",
            x,
            z,
            [
                (0.7, y),
                (1.15, y + 0.4),
                (1.2, y + 0.9),
                (0.8, y + 1.4),
                (0.42, y + 1.7),
                (0.45, y + 3),
                (0.6, y + 3.2),
                (0.4, y + 3),
            ],
            "gilt",
            16,
        )
    ]
    for i, (lean, tall) in enumerate(
        ((1.7, 9.6), (1.1, 7), (2, 6.4), (0.8, 8.2), (1.6, 5.6))
    ):
        a = i * 2.4 + 0.6
        tip = (x + lean * math.cos(a), z + lean * math.sin(a), y + tall)
        o.append(strut("stem", (x, z, y + 2.6), tip, 0.1, 0.08, "bark", 4))
        for k in range(5):
            t = 1 - k * 0.09
            r = rng.uniform(0.3, 0.5)
            px, pz, py = (
                (1 - t) * s + t * e + rng.uniform(-0.3, 0.3)
                for s, e in zip((x, z, y + 2.6), tip)
            )
            o.append(
                lathe(
                    "bloom",
                    px,
                    pz,
                    [(0.05, py - r), (r, py), (0.05, py + r)],
                    "statice",
                    5,
                    False,
                )
            )
    return o


def doorway():
    """The kitchen doorway from this side: casing, half its jambs, and the hinge mortises of a door that is gone."""
    x0, x1, head = 817.6, 849.5, 80.4
    outline = [(x0, 0.3), (x0, head), (x1, head), (x1, 0.3)]
    o = [cased(outline, 3.6, NORTH, 1, closed=False)]
    o += [
        box("jamb", x + s * 0.3, 635.5, 0.62, 2.1, 0.3, 81, "trim")
        for x, s in ((x0, -1), (x1, 1))
    ]
    o.append(box("jamb", (x0 + x1) / 2, 635.5, 33.1, 2.1, head, 81, "trim"))
    return o + [
        quad(
            "mortise",
            [
                (x0 + 0.05, z, y)
                for z, y in ((635, y0), (636.3, y0), (636.3, y0 + 3.5), (635, y0 + 3.5))
            ],
            (1, 0, 0),
            "mortise",
        )
        for y0 in (71.5, 43, 13.8)
    ]


def ceiling():
    """The two slopes, which the page draws only from below."""
    a, b = NORTH, FRONT
    drop = 0.12
    return [
        quad(
            "vault",
            [
                (x, a, FOOT - drop),
                (x, b, FOOT - drop),
                (RIDGE, b, TALL - drop),
                (RIDGE, a, TALL - drop),
            ],
            (n, 0, -1),
            "vault",
        )
        for x, n in ((WEST, 1), (EAST, -1))
    ]


CLEAR = []


def furnish(main):
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == f"light.breakfast_nook_{name}"
    )
    keep = ceiling() + wainscot() + front_window() + doorway()
    keep += lixhult(887.2, 768.3) + cooler(765, 768.4) + bistro(882.8, 683.6)
    keep += flowers(885.6, 684.4, 26.3)
    for x, z, face in ((888.6, 659.8, 90), (884.2, 709.4, -93)):
        frame, shell = tobias(x, z, face)
        keep += frame
        CLEAR.extend(shell)
    arms, bulbs = F.chandelier(
        835, 707, 105, 161.4, ((6, 13.4, 8.1, 25), (3, 6.6, 12.3, -5))
    )
    keep += arms
    CLEAR.extend(bulbs)
    keep += [
        *F.register(916.4, 656, "z", "brass"),
        *F.outlet(796.4, NORTH + 0.4, "x"),
        *F.outlet(864, NORTH + 0.4, "x"),
        box("switch", 768.1, NORTH + 0.2, 2.8, 0.4, 41.6, 46.3, "white"),
        strut(
            "dial",
            (768.1, NORTH + 0.3, 44),
            (768.1, NORTH + 1.1, 44),
            0.75,
            0.65,
            "white",
            16,
        ),
        box("switch", 864.3, NORTH + 0.2, 2.8, 0.4, 43.4, 48.1, "white"),
    ]
    glows = []
    for parts, lit in (
        uplighter(light("blue_lamp"), 65.8, (-0.39, 0.18, 0.9), "cobalt"),
        uplighter(light("yellow_lamp"), 67, (0.5, 0.55, 0.68), "lime"),
    ):
        keep += parts
        glows += lit
    # the tree stands in the room only while its own lights are traced, so nothing of it stays behind
    f = light("christmas_tree_lights")
    L.lamps[TREE] = [
        L.emitter(
            "POINT",
            {**f, "x": x, "y": z},
            y,
            shadow_soft_size=1 * IN,
            energy=0.45 * L.WATTS / 48,
        )
        for x, z, y in tree.sparks(f["x"], f["y"], 48, 1.06)
    ]
    core = lathe(
        "tree",
        f["x"],
        f["y"],
        [(0.1, 12), *((0.82 * r, y) for r, y in tree.OUTLINE), (0.1, 86)],
        "leaf",
        20,
    )
    return keep, glows, [], {TREE: core}


def panes():
    left, right, foot, head = STAIN["box"]
    z = STAIN["plane"][1]
    window = quad(
        "glass:stain",
        [(left, z, foot), (right, z, foot), (right, z, head), (left, z, head)],
        (0, -1, 0),
        "stain",
    )
    uv = window.data.uv_layers.new(name="picture")
    for i, corner in enumerate(window.data.loops):
        p = window.data.vertices[corner.vertex_index].co / IN
        uv.data[i].uv = ((p.x - left) / (right - left), (p.z - foot) / (head - foot))
    flat = np.asarray(picture(), np.float32)[::-1] / 255
    im = bpy.data.images.new("window", flat.shape[1], flat.shape[0], alpha=True)
    im.pixels.foreach_set(
        np.concatenate((flat[..., :3], np.ones_like(flat[..., :1])), -1).ravel()
    )
    im.pack()
    t = window.data.materials[0].node_tree
    tex, clear = (
        t.nodes.new("ShaderNodeTexImage"),
        t.nodes.new("ShaderNodeBsdfTransparent"),
    )
    tex.image = im
    t.links.new(tex.outputs[0], clear.inputs[0])
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    t.links.new(clear.outputs[0], out.inputs[0])
    return [window, *CLEAR]
