"""The main bath, from Thurston's scan and photos: where its surfaces are and what stands in it, tidied."""

import furniture as F
from kit import *
import lights as L
import numpy as np
from PIL import Image, ImageDraw

PALETTE.update(
    {
        "marble": ((0.76, 0.745, 0.72), 0.25),
        "ribs": ((0.50, 0.385, 0.28), 0.6),
        "courses": ((0.52, 0.40, 0.29), 0.5),
        "penny": ((0.60, 0.52, 0.43), 0.5),
        "cane": ((0.68, 0.49, 0.27), 0.7),
        "porcelain": ((0.84, 0.84, 0.82), 0.15),
        "gold": ((0.40, 0.27, 0.11), 0.4),
        "canopy": ((0.40, 0.27, 0.11), 0.4),
        "quartz": ((0.79, 0.76, 0.70), 0.3),
        "cabinet": ((0.73, 0.70, 0.645), 0.5),
        "peach": ((0.62, 0.25, 0.17), 1),
        "steel": ((0.34, 0.335, 0.32), 0.35),
        "orange": ((0.66, 0.13, 0.045), 1),
        "terry": ((0.82, 0.80, 0.76), 1),
        "slats": ((0.36, 0.245, 0.165), 0.7),
        "mirror": ((0.62, 0.61, 0.58), 0.9),
        "edge": ((0.03, 0.075, 0.062), 0.2),
        "pane": ((0.62, 0.72, 0.68), 0.1),
        "lantern": ((0.95, 0.66, 0.42), 0.1),
        "crystal": ((0.94, 0.95, 0.93), 0.1),
        "stain": ((1, 1, 1), 0.3),
    }
)
TALL = 96
ROOM = [
    [355.8, 396, 153.9, 97],
    [355.8, 351.9, 68, 42.1],
    [428, 351.9, 42, 44.1],
    [473.9, 351.9, 35.8, 44.1],
]
SHOWER = (428, 470, 351.9, 389.5)
FLOORS = [
    [355.8, 389.5, 153.9, 103.5, "marble"],
    [355.8, 351.9, 68, 37.6, "marble"],
    [473.9, 351.9, 35.8, 37.6, "marble"],
    [428, 351.9, 42, 37.6, "penny"],
]
WINDOW, SHUTTERS, TOILET, CLOSET = (
    [350.6, 418, 5.2, 56.6],
    [350.6, 362.5, 5.2, 24],
    [394.5, 394, 25, 3.9],
    [509.7, 426, 1.95, 30],
)
OPENINGS = [(WINDOW, 30, 81), (SHUTTERS, 44, 82), (TOILET, 0, 81), (CLOSET, 0, 80)]
EDGES = [357, 508.5, 353.1, 491.8]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
FAR, FAR_TRIANGLES = 512, 8000
WHITE = 2
# each mirror as (middle, half its width, foot, crown of its arch), on the wall at `at` that faces `normal`
MIRRORS = {
    "normal": [0, -1],
    "at": 491.9,
    "panes": [[489, 12.6, 41, 78], [442.5, 12.6, 41, 78]],
}
# the stained glass from its left edge to its right as seen from inside, then foot and head; `plane` is the axis it stands across and where
STAIN = {"image": "glass.webp", "box": [474.4, 418.2, 30.7, 80.3], "plane": [0, 354]}
SCONCES, BASINS = (489, 442.5), (488.5, 442.5)
WALL = 493


def picture():
    """The window as light passes through it: rose-streaked opal glass round a cross of hearts and ribbons, rippled clear glass between, all leaded. Measured from a photo squared up, in inches from the middle. Alpha is how milky the glass is."""
    half, k, fine = (28.1, 24.8), 1024 / 56.2, 3
    size = [round(2 * h * k) for h in half]
    big = [s * fine for s in size]
    rng = np.random.default_rng(5)

    def cloud(w, h, sx, sy):
        out = 0
        for n in range(4):
            a = rng.random((max(2, int(sy * 2**n)), max(2, int(sx * 2**n)))) * 255
            im = Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.BICUBIC)
            out = out + np.asarray(im, np.float32) / 255 / 2**n
        return (out - out.min()) / np.ptp(out)

    layers = {n: Image.new("L", big) for n in ("rose", "deep", "smoky", "lead")}
    P = lambda u, v: ((u + half[0]) * k * fine, (half[1] - v) * k * fine)
    around = lambda pts: [
        [(a * sx, b * sy) for a, b in pts] for sx in (1, -1) for sy in (1, -1)
    ]
    lead_of = ImageDraw.Draw(layers["lead"])

    def lead(pts, wide=0.29):
        for run in around(pts):
            q = [P(*p) for p in run]
            w = wide * k * fine
            lead_of.line(q, 255, round(w), "curve")
            for x, y in (q[0], q[-1]):
                lead_of.ellipse(
                    (x - w * 0.62, y - w * 0.62, x + w * 0.62, y + w * 0.62), 255
                )

    def piece(layer, pts):
        for run in around(pts):
            ImageDraw.Draw(layers[layer]).polygon([P(*p) for p in run], 255)
        lead([*pts, pts[0]])

    bow = lambda *pts: [tuple(p) for p in curve(list(pts), 8)]
    oval = bow(
        (2.3, 11.6), (4.5, 10.6), (7.1, 9.1), (9.2, 7.3), (10.5, 5.7), (11.2, 4.2)
    )
    heart = bow(
        (0, 11),
        (0.5, 11.7),
        (1.3, 12),
        (2.3, 11.6),
        (2.25, 10),
        (1.8, 8.3),
        (0.8, 6.7),
        (0, 5.2),
    )
    lobe = bow((0, 12), (0.4, 13), (1.2, 13.35), (1.95, 12.8), (2.3, 11.6))
    ribbon = bow((1.8, 8.3), (2, 6.3), (2.6, 4.6), (3.6, 3), (4.75, 1.95))
    diamond = bow((0, 3.8), (0.7, 2.9), (1.05, 1.5), (1.85, 0))
    petal = bow((1.85, 0), (3.6, 1.35), (5, 2.1), (6, 2.3)) + bow(
        (6, 2.3), (5.9, 1.2), (6.5, 0)
    )
    cap = bow((6, 2.3), (7.2, 2.5), (8, 1.7), (7.6, 0.6), (6.5, 0))
    curl = (
        bow((7.95, 1.6), (8.9, 1.6), (10.1, 2.5), (10.9, 3.6), (11.2, 4.2))
        + bow((11.2, 4.2), (11.95, 4.3), (12.8, 3.6), (12.85, 2.4), (12.45, 1.6))
        + bow((12.45, 1.6), (11.4, 0.9), (9.7, 0.15))
    )
    point = bow((9.7, 0.15), (11.4, 0.9), (12.45, 1.75), (14, 0.85), (15.7, 0))
    w, h = half
    inner = (w - 1.9, h - 1.9)
    for a, b in (
        ((-w, inner[1]), (w, h)),
        ((-w, -h), (w, -inner[1])),
        ((-w, -h), (-inner[0], h)),
        ((inner[0], -h), (w, h)),
    ):
        (x0, y1), (x1, y0) = P(*a), P(*b)
        ImageDraw.Draw(layers["rose"]).rectangle((x0, y0, x1, y1), fill=255)
    lead([(0, inner[1]), inner, (inner[0], 0)])
    lead([(0, h - 0.1), (w - 0.1, h - 0.1), (w - 0.1, 0)], 0.5)
    for u in (0, 13):
        lead([(u, inner[1]), (u, h)])
        lead([(inner[0], u * 11.7 / 13), (w, u * 11.7 / 13)])
    lead([(13, inner[1]), (13, 3.4)], 0.3)
    lead([(2.3, 11.7), (inner[0], 11.7)], 0.3)
    lead([(15.7, 0), (inner[0], 0)], 0.3)
    lead([(0, 17.2), (0, inner[1])], 0.3)
    piece(
        "smoky",
        [
            *oval,
            *reversed(curl[:33]),
            (7.95, 1.6),
            (7.2, 2.5),
            (6, 2.3),
            (4.75, 1.95),
            *reversed(ribbon),
            (2.25, 10),
        ],
    )
    piece("smoky", [(0, 3.8), *diamond, (0, 0)][1:])
    piece("smoky", [*point, (9.7, 0)])
    piece("deep", heart)
    piece("deep", petal)
    piece("rose", [(0, 5.2), (0.8, 6.7), *ribbon, (3.6, 1.35), *reversed(diamond)])
    piece("rose", [*lobe, *reversed(heart[: len(heart) // 7 * 3])])
    piece("rose", [*cap, *reversed(petal[-17:])])
    piece("rose", [*curl, *reversed(cap[17:])])
    lead([(2.3, 4.9), (0.8, 3.4)])
    lead([(0, 3.8), (0, 13)], 0.3)
    lead([(1.85, 0), (9.7, 0)], 0.3)
    lead(bow((0, 17.2), (0.7, 15.9), (1.45, 14.4), (1.4, 13.3)))
    # a fan of clear glass in each corner, two rings of it, split by spokes
    arc = lambda r: [
        (w - r * math.cos(t), h - r * math.sin(t))
        for t in (math.pi / 2 * i / 16 for i in range(17))
    ]
    for layer, im in layers.items():
        if layer != "lead":
            for run in around([(w, h), *arc(4.6)]):
                ImageDraw.Draw(im).polygon([P(*p) for p in run], 0)
    for run in around([(w, h), *arc(4.55)]):
        lead_of.polygon([P(*p) for p in run], 0)
    lead([(w - 0.1, h - 4.6), (w - 0.1, h - 0.1), (w - 4.6, h - 0.1)], 0.5)
    lead(arc(4.6))
    lead(arc(2.4))
    for t in (0.52, 1.05):
        lead([(w - r * math.cos(t), h - r * math.sin(t)) for r in (2.4, 4.6)])
    lay = {
        n: np.asarray(im.resize(size, Image.LANCZOS), np.float32)[..., None] / 255
        for n, im in layers.items()
    }
    # milk and rose swirl through the opal glass, stretched along its length
    swirl = cloud(*size, 9, 7)[..., None]
    swirl = np.clip((swirl - 0.3) * 2.2, 0, 1)
    vein = np.abs(cloud(*size, 7, 5)[..., None] - 0.5)
    rose = (
        np.array((0.93, 0.66, 0.62)) * (1 - swirl)
        + np.array((0.97, 0.83, 0.77)) * swirl
    )
    rose = rose * (1 - 0.22 * np.clip(1 - vein * 14, 0, 1))
    deep = rose * np.array((1, 0.93, 0.93))
    clear = np.ones((*size[::-1], 1)) * np.array((0.86, 0.93, 0.955))
    rgb = clear * (1 - lay["smoky"]) + np.array((0.47, 0.50, 0.49)) * lay["smoky"]
    rgb = rgb * (1 - lay["rose"]) + rose * lay["rose"]
    rgb = rgb * (1 - lay["deep"]) + deep * lay["deep"]
    rgb = rgb * (1 - lay["lead"]) + 0.12 * lay["lead"]
    milk = np.clip(lay["rose"] + lay["deep"], 0, 1) * (1 - lay["lead"])
    out = np.concatenate((rgb, 0.06 + 0.94 * milk), -1)
    return Image.fromarray(np.round(np.clip(out, 0, 1) * 255).astype(np.uint8))


def panes():
    """The stained glass, then what is clear: shower door and panel, sconce globes, crystals."""
    left, right, foot, head = STAIN["box"]
    x = STAIN["plane"][1]
    window = quad(
        "glass:stain",
        [(x, left, foot), (x, right, foot), (x, right, head), (x, left, head)],
        (1, 0, 0),
        "stain",
    )
    uv = window.data.uv_layers.new(name="picture")
    for i, corner in enumerate(window.data.loops):
        p = window.data.vertices[corner.vertex_index].co / IN
        uv.data[i].uv = ((-p.y - left) / (right - left), (p.z - foot) / (head - foot))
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
    t.links.new(
        clear.outputs[0],
        next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0],
    )
    o = [
        quad(
            "glass:pane",
            [(a, GLASS, 6), (b, GLASS, 6), (b, GLASS, 87.5), (a, GLASS, 87.5)],
            (0, 1, 0),
            "pane",
        )
        for a, b in (DOOR, PANEL)
    ]
    for c in SCONCES:
        for u in REACH:
            o.append(globe("glass:globe", c + u, OUT, 80.2, 3.3))
    return [window, *o, *crystals(378, 445.4)]


GLASS, DOOR, PANEL = 392.4, (428.9, 457.2), (457.6, 469.6)
REACH, OUT = (-10, 0, 10), 486.6


def globe(name, x, z, y, r):
    """A glass ball, open round its fitter. The page draws its feathered ribs."""
    profile = [
        (r * math.sin(a), y - r * math.cos(a))
        for a in (math.radians(1 + 149 * i / 24) for i in range(25))
    ]
    return lathe(name, x, z, profile, "lantern", 48)


def facets(bm, rings):
    """Joins rings of points with flat triangles and closes both ends. Turning each ring half a step from the last makes them kites, as a cutter would."""
    rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            k = (i + 1) % len(a)
            bm.faces.new((a[i], a[k], b[i]))
            bm.faces.new((a[k], b[k], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])


def bead(bm, x, z, y, r, turn):
    """An octagon cut on both sides, hanging edge down and facing `turn`."""
    c, s = math.cos(turn), math.sin(turn)
    rings = []
    for n, (out, wide) in enumerate(((-0.62, 0.52), (0, 1), (0.62, 0.52))):
        ring = []
        for i in range(8):
            t = math.tau * (i + n % 2 / 2) / 8
            u, v = wide * r * math.cos(t), wide * r * math.sin(t)
            ring.append(at(x + out * r * c - u * s, z + out * r * s + u * c, y + v))
        rings.append(ring)
    facets(bm, rings)


# an almond drop from its point to its eye: how far up, and half its width there, as shares of its length
ALMOND = ((0, 0.02), (0.07, 0.11), (0.2, 0.19), (0.36, 0.225), (0.54, 0.18))
ALMOND += ((0.74, 0.105), (0.9, 0.05), (1, 0.03))


def drop(bm, x, z, foot, long, turn):
    """A cut almond, a little over half as thick as it is wide."""
    c, s = math.cos(turn), math.sin(turn)
    rings = []
    for n, (up, half) in enumerate(ALMOND):
        ring = []
        for i in range(10):
            t = math.tau * (i + n % 2 / 2) / 10
            u, v = half * long * math.cos(t), 0.55 * half * long * math.sin(t)
            ring.append(at(x + u * c - v * s, z + u * s + v * c, foot + up * long))
        rings.append(ring)
    facets(bm, rings)


# rings of strings from the rim inward: how many, how far out, where they end, how long the drop at the end is
STRINGS = ((20, 5.8, 90.5, 2.25), (18, 4.8, 88.5, 2.25), (14, 3.6, 86.7, 2.1))
STRINGS += ((10, 1.6, 84.9, 1.75),)


def crystals(x, z):
    """Strings of cut beads under the tub light, each ending in an almond drop, and one ball hanging lowest."""
    rng = np.random.default_rng(3)
    bm = bmesh.new()
    top, pitch = 93.6, 0.46

    def string(a, b, foot):
        n = max(1, round((top - foot) / pitch))
        for i in range(n):
            y = top - (top - foot) * (i + 0.5) / n
            bead(bm, a, b, y, 0.21, rng.uniform(0, math.tau))

    for k, (n, r, foot, long) in enumerate(STRINGS):
        for i in range(n):
            t = math.tau * (i + 0.5 * (k % 2)) / n
            out, low = r + rng.uniform(-0.12, 0.12), foot + rng.uniform(-0.15, 0.15)
            a, b = x + out * math.cos(t), z + out * math.sin(t)
            string(a, b, low + long)
            # its broad side faces out, give or take a swing
            drop(bm, a, b, low, long, t + math.pi / 2 + rng.uniform(-0.6, 0.6))
    ball, r = 84.0, 0.65
    string(x, z, ball + r)
    facets(
        bm,
        [
            [
                at(
                    x + r * math.sin(p) * math.cos(t),
                    z + r * math.sin(p) * math.sin(t),
                    ball - r * math.cos(p),
                )
                for t in (math.tau * (i + n % 2 / 2) / 14 for i in range(14))
            ]
            for n, p in enumerate(math.pi * (0.06 + 0.88 * i / 8) for i in range(9))
        ],
    )
    return [finish(bm, "glass:crystals", "crystal")]


def crown(lines):
    """Stepped molding where the walls meet the ceiling, mitred at each corner, closed on top where the page cuts the ceiling away. Each line gives its ends, the way its wall faces, and whether each end meets a corner of the room (1) or turns one that juts into it (-1)."""
    shape = [(0.3, 90), (1, 90.3), (1.1, 91.4), (2.4, 92.6), (4.2, 94.4), (4.5, 95.6)]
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
        o.append(strip(4.5, 95.6, 0, 95.6, (0, 0, 1), "cut"))
    return o


def tile(mat, wall, face, a0, a1, y0, y1, hole=None):
    """Tile on the wall at `wall`, whose room side faces `face` along x ("+x", "-x") or z, with an opening (a0, a1, y0, y1) left in it."""
    sign, axis = (1 if face[0] == "+" else -1), face[1]
    f = wall + sign * (0.9 if mat == "courses" else 0.25)
    spans = [(a0, a1, y0, y1)]
    if hole:
        h0, h1, g0, g1 = hole
        spans = [(a0, h0, y0, y1), (h1, a1, y0, y1), (h0, h1, y0, g0), (h0, h1, g1, y1)]
    o = []
    for p, q, r, s in spans:
        c = [(p, r), (q, r), (q, s), (p, s)]
        o.append(
            quad(
                "tile",
                [(f, a, y) if axis == "x" else (a, f, y) for a, y in c],
                (sign, 0, 0) if axis == "x" else (0, sign, 0),
                mat,
            )
        )
    return o


def casing(a0, a1, wall, face, y0, y1, wide=4.2, sill=False):
    """Stepped trim round an opening on a wall, all the way round for a window."""
    sign, axis = (1 if face[0] == "+" else -1), face[1]
    b = lambda p, q, r, s, t: box(
        "casing",
        *(
            (wall + sign * t / 2, (p + q) / 2, t, q - p)
            if axis == "x"
            else ((p + q) / 2, wall + sign * t / 2, q - p, t)
        ),
        r,
        s,
        "trim",
    )
    o = []
    for near, far, t in ((0, wide * 0.55, 0.9), (wide * 0.55, wide, 1.6)):
        low = y0 - far if sill else y0
        o += [
            b(a0 - far, a0 - near, low, y1 + far, t),
            b(a1 + near, a1 + far, low, y1 + far, t),
            b(a0 - near, a1 + near, y1 + near, y1 + far, t),
        ]
        if sill:
            o.append(b(a0 - near, a1 + near, low, y0 - near, t))
    return o


def stadium(w, h, n=14):
    """Points round a slot with half-round ends, from its middle, in order of angle."""
    r = min(w, h) / 2
    if h >= w:
        return [
            (r * math.cos(t), (h / 2 - r) + r * math.sin(t))
            for t in (math.pi * i / n for i in range(n + 1))
        ] + [
            (r * math.cos(t), -(h / 2 - r) + r * math.sin(t))
            for t in (math.pi + math.pi * i / n for i in range(n + 1))
        ]
    return [(y, -x) for x, y in stadium(h, w, n)]


def front(x, z, w, y0, y1, margin):
    """A cabinet front facing -z with a rounded panel let into it."""
    cy, h = (y0 + y1) / 2, y1 - y0
    ring = stadium(w - 2 * margin, h - 2 * margin)
    marks = [math.atan2(v, u) for u, v in ring]
    corners = [(sx * w / 2, sy * h / 2) for sx in (1, -1) for sy in (1, -1)]
    pairs = []
    for (u, v), a in zip(ring, marks):
        k = min(
            w / 2 / max(1e-6, abs(math.cos(a))), h / 2 / max(1e-6, abs(math.sin(a)))
        )
        pairs.append((a, (u, v), (k * math.cos(a), k * math.sin(a))))
    # the slot meets each corner's direction at a point of its own, so the outline keeps its corners
    for u, v in corners:
        a = math.atan2(v, u)
        near = min(
            range(len(ring)), key=lambda i: abs(math.remainder(marks[i] - a, math.tau))
        )
        pairs[near] = (marks[near], ring[near], (u, v))
    pairs.sort()
    bm = bmesh.new()
    P = lambda u, v, d: bm.verts.new(at(x + u, z + d, cy + v))
    loops = [
        [P(*o, 0.8) for _, _, o in pairs],
        [P(*o, 0) for _, _, o in pairs],
        [P(*i, 0) for _, i, _ in pairs],
        [
            P(
                i[0] * (1 - 0.6 / max(1, math.hypot(*i))),
                i[1] * (1 - 0.6 / max(1, math.hypot(*i))),
                0.75,
            )
            for _, i, _ in pairs
        ],
    ]
    n = len(pairs)
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(loops[-1])
    return finish(bm, "front", "cabinet")


def half_moon(x, z, y, side):
    """A brass pull: half a disc, its straight edge along the gap between two doors."""
    pts = (
        [(0, -2)]
        + [
            (side * 1.9 * math.cos(t), 2 * math.sin(t))
            for t in (math.pi * (i / 20 - 0.5) for i in range(1, 20))
        ]
        + [(0, 2)]
    )
    bm = bmesh.new()
    rings = [
        [bm.verts.new(at(x + side * 0.15 + u, z - d, y + v)) for u, v in pts]
        for d in (0, 1)
    ]
    for i in range(len(pts)):
        k = (i + 1) % len(pts)
        bm.faces.new((rings[0][i], rings[0][k], rings[1][k], rings[1][i]))
    bm.faces.new(rings[1])
    return finish(bm, "pull", "gold")


def vanity(x0, x1):
    """Double vanity: two pairs of doors either side of four drawers, quartz top with two undermount basins."""
    z, back, top = 473.4, WALL - 0.6, 36
    mid, w, d = (x0 + x1) / 2, x1 - x0, back - z
    o = [
        box("case", mid, z + 1.2 + (d - 1.2) / 2, w - 0.2, d - 1.2, 6, 29, "cabinet"),
        box("rail", mid, z + 0.5, w - 1.6, 1, 32.9, top - 1.3, "cabinet"),
        box("rail", mid, z + 0.5, w - 1.6, 1, 6, 7.4, "cabinet"),
    ]
    o += [
        box("post", x, z + dz, 1.8, 1.8, 0.3, top - 1.3, "cabinet")
        for x in (x0 + 0.9, x1 - 0.9)
        for dz in (0.9, d - 0.9)
    ]
    # solid ends either side of the basins, since the inside of a hollow one would darken the light map
    o += [
        box("end", x, z + 1.2 + (d - 1.2) / 2, 4, d - 1.2, 29, top - 1.3, "cabinet")
        for x in (x0 + 2.1, x1 - 2.1)
    ]
    door = (w / 2 - 1.8 - 11.2) / 2
    for s in (-1, 1):
        near, far = mid + s * 11.2, mid + s * (11.2 + 2 * door)
        c = (near + far) / 2
        o += [front(c + k * door / 2, z, door - 0.3, 7.5, 32.8, 1.9) for k in (-1, 1)]
        o += [half_moon(c, z, 21.4 + 0.9 * k, k) for k in (-1, 1)]
    for i in range(4):
        y = 7.5 + i * 6.35
        o += [
            front(mid, z, 22, y, y + 6.1, 1.25),
            strut(
                "knob",
                (mid - 0.7, z - 0.9, y + 3.05),
                (mid + 0.7, z - 0.9, y + 3.05),
                0.42,
                0.42,
                "gold",
                20,
            ),
            strut(
                "stem",
                (mid, z, y + 3.05),
                (mid, z - 0.9, y + 3.05),
                0.25,
                0.25,
                "gold",
                12,
            ),
        ]
    y0, y1, f, b = top - 1.3, top, z - 0.8, back + 0.4
    bz0, bz1, bw = 476.6, 488.4, 8.7
    # the top is one slab with two holes: strips meeting edge to edge bake a dark line where they join
    xs = [x0 - 0.5, *(v for c in sorted(BASINS) for v in (c - bw, c + bw)), x1 + 0.5]
    bm = bmesh.new()
    grid = [[bm.verts.new(at(a, c, y1)) for a in xs] for c in (f, bz0, bz1, b)]
    solid = [
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        for j in range(3)
        for i in range(len(xs) - 1)
        if j != 1 or i % 2 == 0
    ]
    lower = bmesh.ops.extrude_face_region(bm, geom=solid, use_keep_orig=True)["geom"]
    for v in lower:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z -= (y1 - y0) * IN
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o.append(finish(bm, "top", "quartz"))
    o.append(box("splash", mid, back, w + 1, 0.8, top, top + 4, "quartz"))
    for c in BASINS:
        bm = bmesh.new()
        rings = [
            [
                bm.verts.new(at(a, b_, y))
                for a, b_ in oblong(
                    c, (bz0 + bz1) / 2, 2 * bw - 2 * i, bz1 - bz0 - 2 * i, r, 4
                )
            ]
            for i, y, r in (
                (-0.2, y0, 1.2),
                (0.3, y0 - 2.5, 1.5),
                (1.2, y0 - 4.6, 2),
                (3, y0 - 5.2, 2.2),
            )
        ]
        for p, q in zip(rings, rings[1:]):
            for i in range(len(p)):
                bm.faces.new((p[i], p[(i + 1) % len(p)], q[(i + 1) % len(p)], q[i]))
        bm.faces.new(rings[-1])
        o += [
            facing(finish(bm, "basin", "porcelain", True), 0, 0, 1),
            lathe(
                "drain",
                c,
                484,
                [(0.2, y0 - 5), (1, y0 - 5), (1.1, y0 - 5.2)],
                "metal",
                14,
            ),
        ]
        o += faucet(c, 490.2, top)
    return o


def faucet(x, z, y):
    """Black widespread faucet: a tall gooseneck between two lever handles."""
    bend = (
        [(0, 0), (0, 5.4)]
        + [
            (-2.4 + 2.4 * math.cos(t), 5.4 + 2.4 * math.sin(t))
            for t in (math.pi * i / 18 for i in range(1, 19))
        ]
        + [(-4.9, 4.4)]
    )
    o = tube("spout", [(x, z + d, y + h) for d, h in bend], 0.52, "metal", 18)
    o.append(
        lathe("foot", x, z, [(1.15, y), (0.95, y + 0.5), (0.6, y + 1.8)], "metal", 32)
    )
    for s in (-1, 1):
        o += [
            lathe(
                "foot",
                x + s * 4.2,
                z,
                [(1.1, y), (0.9, y + 0.5), (0.45, y + 1.6), (0.5, y + 2.6)],
                "metal",
                28,
            ),
            strut(
                "lever",
                (x + s * 3.8, z, y + 2.5),
                (x + s * 6.6, z - 0.2, y + 2.7),
                0.36,
                0.28,
                "metal",
                16,
            ),
        ]
    return o


def mirror(c, r, y0, y1):
    """An arched mirror in a thin brass frame. The page draws what it shows just in front of its glass."""
    pts = [(c - r, y0), (c + r, y0)] + [
        (c + r * math.cos(t), y1 - r + r * math.sin(t))
        for t in (math.pi * i / 48 for i in range(49))
    ]
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(x, 492.68, y)) for x, y in pts])
    glass = facing(finish(bm, "mirror", "mirror"), 0, -1, 0)
    rim = pts[1:] + [pts[0]]
    return [glass] + tube(
        "frame", [(x, 491.95, y) for x, y in [*rim, rim[0]]], 0.42, "gold", 12
    )


def sconce(c):
    """Three arms off a black disc, each ending in a brass cap over a ribbed globe."""
    y = 86.4
    o = [
        strut("disc", (c, WALL - 0.3, y), (c, WALL - 1.2, y), 2.5, 2.3, "metal", 48),
        strut("arm", (c, WALL - 1, y), (c, OUT, y), 0.45, 0.45, "gold", 14),
    ]
    lo, hi = REACH[0], REACH[-1]
    turn = [math.pi / 2 * i / 8 for i in range(9)]
    bend = [(0.8 * (1 - math.cos(t)), 85.6 + 0.8 * math.sin(t)) for t in turn]
    bar = [(lo, 85)] + [(lo + u, v) for u, v in bend]
    bar += [(hi - u, v) for u, v in reversed(bend)] + [(hi, 85)]
    o += tube("bar", [(c + u, OUT, v) for u, v in bar], 0.36, "metal", 14)
    o += [
        strut("drop", (c, OUT, 86.4), (c, OUT, 85), 0.36, 0.36, "metal", 14),
        strut("sleeve", (c - 1.45, OUT, y), (c + 1.45, OUT, y), 0.52, 0.52, "gold", 20),
        strut(
            "screw",
            (c, WALL - 1.2, y + 1.55),
            (c, WALL - 1.5, y + 1.55),
            0.24,
            0.16,
            "gold",
            14,
        ),
    ] + [
        strut(
            "screw",
            (c + u, WALL - 1.2, y - 0.6),
            (c + u, WALL - 1.7, y - 0.6),
            0.34,
            0.34,
            "metal",
            14,
        )
        for u in (-1.7, 1.7)
    ]
    return o + [
        lathe(
            "cap",
            c + u,
            OUT,
            [
                (1.78, 82.5),
                (1.78, 83.35),
                (1.55, 83.45),
                (1.3, 83.95),
                (0.8, 84.25),
                (0.36, 84.35),
                (0.28, 84.6),
                (0.42, 84.85),
                (0.36, 85.1),
            ],
            "gold",
            32,
        )
        for u in REACH
    ]


def bulb(x, z, y0, y1, r):
    return lathe(
        "bulb",
        x,
        z,
        [
            (0.05, y0),
            (r * 0.75, y0 + r * 0.45),
            (r, y0 + r * 1.2),
            (r * 0.8, y0 + (y1 - y0) * 0.6),
            (r * 0.42, y1),
        ],
        "shade",
        24,
    )


def lit(entity, pieces):
    """The pieces the page lights itself, as one."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    pieces[0].name = "glow:" + entity
    return [pieces[0]]


def facing(o, x, z, y):
    """Turns an open surface's faces the way it is seen from, which is the side the bake lights."""
    way = Vector((x, -z, y))
    if sum(p.normal.dot(way) * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return o


def scattered(o):
    """Breaks a bulb's light into the soft rays that hanging crystals throw: strong and weak by compass direction, wavering a little with height."""
    o.data.use_nodes = True
    t = o.data.node_tree
    add = lambda kind, **kw: [
        n := t.nodes.new("ShaderNode" + kind),
        [setattr(n, k, v) for k, v in kw.items()],
    ][0]
    away, flat, unit, lean, ray, noise, level = (
        add("NewGeometry"),
        add("VectorMath", operation="MULTIPLY"),
        add("VectorMath", operation="NORMALIZE"),
        add("VectorMath", operation="MULTIPLY"),
        add("VectorMath", operation="ADD"),
        add("TexNoise"),
        add("MapRange", interpolation_type="SMOOTHSTEP"),
    )
    link = t.links.new
    link(away.outputs["Incoming"], flat.inputs[0])
    flat.inputs[1].default_value = (1, 1, 0)
    link(flat.outputs[0], unit.inputs[0])
    link(away.outputs["Incoming"], lean.inputs[0])
    lean.inputs[1].default_value = (0, 0, 0.22)
    link(unit.outputs[0], ray.inputs[0])
    link(lean.outputs[0], ray.inputs[1])
    link(ray.outputs[0], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 3
    link(noise.outputs[0], level.inputs[0])
    for n, v in (
        ("From Min", 0.36),
        ("From Max", 0.66),
        ("To Min", 0.3),
        ("To Max", 1.85),
    ):
        level.inputs[n].default_value = v
    link(level.outputs[0], t.nodes["Emission"].inputs["Strength"])
    return o


def downlight(f, y, wide, watts, **kw):
    """A flat diffuser under a ceiling."""
    return L.emitter(
        "AREA", f, y, size=wide * IN, energy=watts, **{"shape": "DISK", **kw}
    )


# watts at full, matched to photos of each light alone: vanity bulbs, chandelier, shower disc and its rim, toilet room
VANITY, TUB, DISC, RIM, FAN = 4.49, 20.4, 18.3, 2.14, 7.2


def filament(x, z):
    """What burns inside a clear bulb: a cage of upright strands."""
    turns = [math.tau * i / 5 for i in range(5)]
    return [
        strut(
            "strand",
            (x + 0.42 * math.cos(t), z + 0.42 * math.sin(t), 78.4),
            (x + 0.3 * math.cos(t), z + 0.3 * math.sin(t), 81.4),
            0.16,
            0.16,
            "shade",
            8,
        )
        for t in turns
    ]


def lamps(light):
    f = light("vanity_lights")
    e = f["entity"]
    spots = [(c + u, OUT) for c in SCONCES for u in REACH]
    L.lamps[e] = [
        L.emitter(
            "POINT",
            {**f, "x": x, "y": z},
            80.4,
            shadow_soft_size=1 * IN,
            energy=VANITY,
        )
        for x, z in spots
    ]
    glows = lit(e, [s for spot in spots for s in filament(*spot)])
    f = light("tub_light")
    e, x, z = f["entity"], f["x"], f["y"]
    L.lamps[e] = [
        scattered(L.emitter("POINT", f, 90.6, shadow_soft_size=0.5 * IN, energy=TUB))
    ]
    sockets = [
        (x + 2.3 * math.cos(t), z + 2.3 * math.sin(t))
        for t in (0.5, 0.5 + math.tau / 3, 0.5 + 2 * math.tau / 3)
    ]
    glows += lit(
        e,
        [bulb(a, b, 88.3, 91.2, 0.6) for a, b in sockets],
    )
    keep = [
        lathe(
            "canopy",
            x,
            z,
            [(6.3, 95.6), (6.4, 95.4), (6.4, 93.8), (6.2, 93.7), (0.2, 94)],
            "canopy",
            72,
        ),
        lathe("finial", x, z, [(0.4, 93.95), (0.4, 93.6), (0.15, 93.3)], "gold", 20),
    ] + [
        lathe("socket", a, b, [(0.36, 93.95), (0.36, 91.4), (0.28, 91.1)], "gold", 20)
        for a, b in sockets
    ]
    # a frosted drum that shines all over, its rim included
    f = light("shower_light")
    e, x, z = f["entity"], f["x"], f["y"]
    L.lamps[e] = [
        downlight(f, 92.3, 11, DISC),
        L.emitter("POINT", f, 90.4, energy=RIM, shadow_soft_size=4 * IN),
    ]
    drum = [(0.05, 92.6), (4.6, 92.8), (5.9, 93.2), (6.5, 93.8), (6.5, 94.7)]
    glows += lit(e, [lathe("dome", x, z, drum, "shade", 72)])
    rim = [(6.5, 94.7), (5.9, 95.1), (5.9, 95.7)]
    keep += [lathe("rim", x, z, rim, "white", 72)]
    f = light("toilet_light")
    grille, panel = F.bath_fan(f["x"], f["y"], 95.9, light=True)
    L.lamps[f["entity"]] = [downlight(f, 94.2, 4.5, FAN, shape="SQUARE")]
    return keep + grille, glows + lit(f["entity"], [panel])


def tub(x, z):
    """A freestanding oval tub, 59 by 31: tapered body, a broad lip round its rim, sloped inside."""

    def loop(a, b, n=2.6, sides=112):
        o = []
        for i in range(sides):
            t = math.tau * i / sides
            c, s = math.cos(t), math.sin(t)
            o.append(
                (
                    x + a * math.copysign(abs(c) ** (2 / n), c),
                    z + b * math.copysign(abs(s) ** (2 / n), s),
                )
            )
        return o

    shape = [
        (11.6, 23.4, 0.3),
        (12, 24, 1.2),
        (13.2, 26.2, 10),
        (14.4, 28.1, 19.6),
        (15.3, 29.2, 20),
        (15.6, 29.6, 20.6),
        (15.6, 29.6, 22.9),
        (15.1, 29.1, 23.6),
        (13.6, 27.4, 23.7),
        (13, 26.6, 23.1),
        (12.4, 25.6, 20),
        (11, 22.6, 11),
        (9.6, 19.6, 7),
        (7.4, 16, 5.9),
    ]
    bm = bmesh.new()
    rings = [[bm.verts.new(at(a, b, y)) for a, b in loop(w, d)] for w, d, y in shape]
    for p, q in zip(rings, rings[1:]):
        for i in range(len(p)):
            bm.faces.new((p[i], p[(i + 1) % len(p)], q[(i + 1) % len(p)], q[i]))
    bm.faces.new(rings[-1])
    body = finish(bm, "tub", "porcelain", True)
    body.data.set_sharp_from_angle(angle=math.radians(50))
    return [
        body,
        lathe("drain", x - 6, z, [(0.2, 6.2), (1.3, 6.2), (1.5, 5.9)], "chrome", 18),
        box("overflow", x - 12.1, z, 0.6, 5.4, 18, 20.2, "chrome"),
    ]


def filler(x, z):
    """Black floor-mounted tub filler: a column, a gooseneck over the tub, a hand shower standing beside it and its looped hose."""
    bend = (
        [(0, 28), (0, 40)]
        + [
            (3.1 - 3.1 * math.cos(t), 40 + 3.1 * math.sin(t))
            for t in (math.pi * i / 20 for i in range(1, 21))
        ]
        + [(6.2, 38.6)]
    )
    o = tube("spout", [(x + a, z, y) for a, y in bend], 0.55, "metal", 18)
    o += [
        strut("column", (x, z, 0.3), (x, z, 32), 0.95, 0.95, "metal", 28),
        lathe("plate", x, z, [(2.1, 0.3), (2.1, 0.7), (1, 1)], "metal", 48),
    ]
    o += [
        strut("yoke", (x, z - 1.8, 31.2), (x, z + 4.6, 31.2), 0.85, 0.85, "metal", 24),
        strut("valve", (x, z + 0.4, 27.8), (x, z - 3.2, 27.8), 0.85, 0.85, "metal", 24),
        strut(
            "lever", (x, z - 2.6, 28), (x + 0.3, z - 3.4, 32.2), 0.22, 0.22, "metal", 12
        ),
    ]
    o += [
        strut("lever", (x, z - 1.4, 31.6), (x, z - 2.6, 34.4), 0.22, 0.22, "metal", 12),
        strut(
            "wand", (x + 0.4, z + 4, 31), (x + 0.4, z + 4, 40), 0.62, 0.62, "metal", 24
        ),
    ]
    hose = [
        (x + 0.6, z + 4, 31),
        (x + 3.6, z + 4.3, 28.6),
        (x + 7.6, z + 4.6, 25.2),
        (x + 9.2, z + 4.6, 19),
        (x + 10.4, z + 4, 12.6),
        (x + 10.8, z + 2.5, 10.2),
        (x + 10.4, z + 1, 12.6),
        (x + 9.2, z + 0.5, 19),
        (x + 7.6, z + 0.6, 25.2),
        (x + 3.4, z + 0.8, 29),
        (x + 0.4, z + 1, 30.6),
    ]
    path = []
    for a, b, c, d in zip([hose[0], *hose], hose, hose[1:], [*hose[2:], hose[-1]]):
        path += [
            tuple(
                0.5
                * (
                    2 * b[j]
                    + (c[j] - a[j]) * t
                    + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t**3
                )
                for j in range(3)
            )
            for t in (0, 0.25, 0.5, 0.75)
        ]
    return o + tube("hose", [*path, hose[-1]], 0.3, "metal", 12)


def cloth(name, rows, mat):
    """A sheet through rows of (x, z, y) points."""
    bm = bmesh.new()
    grid = [[bm.verts.new(at(*p)) for p in row] for row in rows]
    for a, b in zip(grid, grid[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    o = finish(bm, name, mat, True)
    return o


def draped(x0, x1, z, top, front_, back_, mat, r=0.9):
    """A towel over a rail along x: it falls `front_` inches on the +z side and `back_` behind, its folds deepening toward the hems."""
    n, rows = 40, []
    path = (
        [(r, -front_ * (1 - i / 14)) for i in range(14)]
        + [
            (r * math.cos(t), r * math.sin(t))
            for t in (math.pi * i / 6 for i in range(7))
        ]
        + [(-r, -back_ * i / 10) for i in range(1, 11)]
    )
    for d, y in path:
        row = []
        fall = min(1, max(0, -y) / 16)
        for i in range(n + 1):
            u = i / n
            wave = math.sin(
                u * math.tau * 3.2 + 0.6 * math.sin(u * 9)
            ) + 0.4 * math.sin(u * math.tau * 7.1 + 1)
            out = (0.25 + 1.25 * fall) * wave * (1 if d > 0 else 0.35)
            hem = 0.8 * math.sin(u * 5 + 1) * fall
            row.append(
                (
                    x0 + (x1 - x0) * u + 0.5 * fall * math.sin(u * 14),
                    z + d + max(out, -0.6 - 0.3 * fall) if d > 0 else z + d + out * 0.6,
                    top + y - hem,
                )
            )
        rows.append(row)
    return cloth("towel", rows, mat)


def hung(x, z, y, drop, wide, mat="terry"):
    """A hand towel caught at one point on a hook, its folds opening downward."""
    rows = []
    for i in range(17):
        t = i / 16
        a, b = wide * (0.14 + 0.86 * t**0.75) / 2, 0.55 + 1.5 * t**0.7
        row = []
        for k in range(41):
            s = math.tau * k / 40
            fold = (
                1 + 0.3 * t**0.5 * math.sin(5 * s + 0.8) + 0.12 * t * math.sin(11 * s)
            )
            tail = 2.6 * t**4 * math.cos(s + 0.4) + 0.9 * t**4 * math.cos(5 * s)
            row.append(
                (
                    x + a * math.cos(s) * fold,
                    z + max(-1.1, min(2.6, b * math.sin(s) * fold)) * -1,
                    y - drop * t + tail,
                )
            )
        rows.append(row)
    return [
        cloth("towel", rows, mat),
        box("hook", x, z + 1.4, 1.9, 0.7, y - 0.9, y + 2.4, "metal"),
        box("hook", x, z + 0.2, 1, 2.2, y + 0.1, y + 0.9, "metal"),
    ]


def ladder(x0, x1, wall):
    """Black ladder shelf leaning on the toilet wall: wooden rung on top, a steel shelf, and a rail with the orange bath towel."""
    foot, high = 14.5, 64
    lean = lambda y: wall + 2 + (foot - 2) * (1 - y / high)
    o = []
    for x in (x0, x1):
        path = [
            (x, lean(0.4), 0.4),
            (x, lean(high - 1.6), high - 1.6),
            (x, lean(high) - 0.2, high - 0.5),
            (x, wall + 1.2, high),
            (x, wall + 0.2, high),
        ]
        o += tube("post", path, 0.62, "metal", 16)
    rail = lambda y, r, m: strut(
        "rail", (x0, lean(y), y), (x1, lean(y), y), r, r, m, 18
    )
    o += [rail(62, 0.55, "walnut"), rail(44, 0.4, "metal"), rail(14, 0.4, "metal")]
    o += [
        box(
            "shelf",
            (x0 + x1) / 2,
            lean(52) - 1.2,
            x1 - x0 - 0.6,
            7.6,
            51.7,
            52.2,
            "metal",
        ),
        box(
            "lip", (x0 + x1) / 2, lean(52) + 2.6, x1 - x0 - 0.6, 0.4, 51.7, 53, "metal"
        ),
    ]
    return [
        *o,
        draped(x0 + 1.6, x1 - 2.4, lean(44), 44.4, 31, 21, "orange"),
        draped(x1 - 9.6, x1 - 1, lean(62), 62.6, 9.4, 8, "peach"),
    ]


def toilet(x, z):
    """Tank against the wall at x, bowl toward +x, a washlet seat with its lid down."""

    def oval(cx, a, b, n=80):
        # rounder in front, squarer at the hinge
        return [
            (
                cx + a * math.cos(t) * (1 if math.cos(t) > 0 else 0.86),
                z
                + b
                * math.copysign(
                    abs(math.sin(t)) ** (1 if math.cos(t) > 0 else 0.72), math.sin(t)
                ),
            )
            for t in (math.tau * i / n for i in range(n))
        ]

    def loft(name, rings, mat):
        bm = bmesh.new()
        R = [[bm.verts.new(at(a, b, y)) for a, b in pts] for pts, y in rings]
        for p, q in zip(R, R[1:]):
            for i in range(len(p)):
                bm.faces.new((p[i], p[(i + 1) % len(p)], q[(i + 1) % len(p)], q[i]))
        bm.faces.new(R[0])
        bm.faces.new(R[-1])
        o = finish(bm, name, mat, True)
        o.data.set_sharp_from_angle(angle=math.radians(45))
        return o

    bowl = loft(
        "bowl",
        [
            (oval(x + 16, 10.5, 5), 0.3),
            (oval(x + 16, 10, 4.6), 2.4),
            (oval(x + 16.4, 9.6, 4.3), 7),
            (oval(x + 18, 11.2, 6.2), 11.4),
            (oval(x + 18.6, 12, 7.1), 14.4),
            (oval(x + 18.6, 12, 7.2), 16),
        ],
        "porcelain",
    )
    seat = loft(
        "seat",
        [
            (oval(x + 18.4, 12.2, 7.5), 16.1),
            (oval(x + 18.4, 12.4, 7.7), 16.8),
            (oval(x + 18.4, 12.3, 7.6), 17.6),
        ],
        "white",
    )
    lid = loft(
        "lid",
        [
            (oval(x + 18.2, 12.1, 7.5), 17.8),
            (oval(x + 18.2, 12.3, 7.7), 18.4),
            (oval(x + 18.2, 11.4, 7), 19.3),
            (oval(x + 18, 8, 4.4), 19.6),
        ],
        "white",
    )
    return [
        bowl,
        seat,
        lid,
        box("washlet", x + 10.4, z, 5.4, 15.6, 16.2, 20.6, "white", 0.9, 3),
        plate("tank", oblong(x + 4.4, z, 7.6, 16.6, 1.6), 15, 29, "porcelain"),
        plate(
            "tank lid", oblong(x + 4.5, z, 8.4, 17.4, 1.8), 29, 30.6, "porcelain", 0.5
        ),
        box("shelf", x + 6.4, z, 9, 10, 9, 15.2, "porcelain", 0.8),
        strut(
            "handle",
            (x + 8.3, z + 6, 26.6),
            (x + 9.2, z + 3.4, 26.4),
            0.4,
            0.3,
            "metal",
            16,
        ),
    ]


def bin_(x, z):
    """Slim steel step bin with a black rim, its round end toward +x."""
    outline = lambda g: [
        (x - 6.6 - g, z - 3.6 - g),
        *(
            (x + 3 + (3.6 + g) * math.cos(t), z + (3.6 + g) * math.sin(t))
            for t in (math.pi * (i / 24 - 0.5) for i in range(25))
        ),
        (x - 6.6 - g, z + 3.6 + g),
    ]
    return [
        plate("bin", outline(0), 1, 13.4, "steel"),
        plate("foot", outline(0.05), 0.3, 1.2, "dark"),
        plate("rim", outline(0.25), 13.2, 14.2, "dark"),
        plate("lid", outline(-0.5), 14.1, 14.5, "steel"),
        box("pedal", x + 7.4, z, 2, 2.6, 0.6, 1.2, "steel"),
    ]


def louvre(x, y, z0, z1):
    """One tilted slat, 2 3/4 inches wide, thickest along its middle."""
    bm = bmesh.new()
    rim = ((1.1, -0.85), (0.14, 0.18), (-1.1, 0.85), (-0.14, -0.18))
    ends = [[bm.verts.new(at(x + u, z, y + v)) for u, v in rim] for z in (z0, z1)]
    for i in range(4):
        k = (i + 1) % 4
        bm.faces.new((ends[0][i], ends[0][k], ends[1][k], ends[1][i]))
    return finish(bm, "louvre", "trim")


def shutters(x, z0, z1, y0, y1):
    """Plantation shutters in the toilet window: two leaves of tilted louvres, with sill and casing."""
    mid = (z0 + z1) / 2
    o = [
        box("sill", x + 1, mid, 3.4, z1 - z0 + 8, y0 - 1, y0, "trim"),
        box("apron", x + 0.5, mid, 1.2, z1 - z0 + 5.4, y0 - 3.2, y0 - 1, "trim"),
    ]
    o += [
        box("casing", x + 0.6, z, 1.1, 3, y0, y1 + 3, "trim")
        for z in (z0 - 1.5, z1 + 1.5)
    ] + [box("casing", x + 0.7, mid, 1.3, z1 - z0, y1, y1 + 3, "trim")]
    for a, b in ((z0, mid - 0.1), (mid + 0.1, z1)):
        c = (a + b) / 2
        o += [
            box("stile", x + 0.95, z, 1.1, 1.9, y0, y1, "trim")
            for z in (a + 0.95, b - 0.95)
        ]
        o += [
            box("rail", x + 0.95, c, 1.1, b - a - 3.8, p, q, "trim")
            for p, q in ((y0, y0 + 4), (y1 - 3, y1))
        ]
        y = y0 + 5.2
        while y < y1 - 3.6:
            o.append(louvre(x + 0.85, y - 0.1, a + 1.9, b - 1.9))
            y += 2.35
        o.append(box("rod", x + 2.05, c, 0.4, 0.6, y0 + 4.6, y1 - 4, "trim"))
    return o + [
        box("hinge", x + 1.4, z, 0.3, 0.5, y, y + 2.6, "metal")
        for z in (z0 + 0.1, z1 - 0.1)
        for y in (y0 + 4, y1 - 7)
    ]


def dressing_table(x0, x1):
    """White table with two shallow drawers between plain panel sides."""
    z, back, top = 476.6, WALL - 0.7, 33
    mid, w, d = (x0 + x1) / 2, x1 - x0, back - z
    o = [
        box("top", mid, z + d / 2 - 0.2, w, d + 0.4, top - 0.8, top, "white"),
        box(
            "case",
            mid,
            z + d / 2 + 0.4,
            w - 1.8,
            d - 0.8,
            top - 6.2,
            top - 0.8,
            "white",
        ),
    ]
    o += [
        box("side", x, z + d / 2, 0.8, d, 0.3, top - 0.8, "white")
        for x in (x0 + 0.7, x1 - 0.7)
    ]
    return o + [
        box(
            "drawer",
            mid + s * w / 4,
            z + 0.2,
            w / 2 - 0.4,
            0.7,
            top - 6.3,
            top - 0.95,
            "white",
        )
        for s in (-1, 1)
    ]


def cane_chair(x, z, rot):
    """Birch frame, woven cane seat and a wrapped cane back that wraps over at the edges. The sitter faces +z before turning."""
    P = lambda u, v, y: (x + u, z + v, y)
    o = []
    for s in (-1, 1):
        lean = [
            P(s * 7.4, -10.4, 0.3),
            P(s * 7.1, -8.2, 17),
            P(s * 6.7, -9.4, 25),
            P(s * 6.3, -11.6, 33.4),
        ]
        o += [
            strut("leg", a, b, 0.92, 0.88, "birch", 4) for a, b in zip(lean, lean[1:])
        ]
        o += [
            strut(
                "leg",
                P(s * 7.6, 8.6, 0.3),
                P(s * 7.4, 7.2, 17.4),
                0.72,
                0.95,
                "birch",
                4,
            ),
            box("rail", x + s * 7.3, z - 0.4, 1, 15, 15.4, 17.6, "birch"),
        ]
        # a bent brace runs up the front of each back leg and turns forward to the front one
        o += tube(
            "brace",
            [
                P(s * 7.4, -9.2, 0.4),
                P(s * 7.25, -7.8, 9.4),
                P(s * 7.25, -7.1, 11.3),
                P(s * 7.3, -5.6, 12.4),
                P(s * 7.3, -3.4, 12.8),
                P(s * 7.4, 7.6, 13),
            ],
            0.5,
            "birch",
            14,
        )
        # brass screws through the back leg: into the seat rail and the foot and head of the cane back
        for y in (16.5, 23.7, 32.2):
            (u0, v0, y0), (u1, v1, y1) = next(
                (p, q) for p, q in zip(lean, lean[1:]) if y <= q[2]
            )
            k = (y - y0) / (y1 - y0)
            u, v = u0 + (u1 - u0) * k, v0 + (v1 - v0) * k
            o.append(
                strut(
                    "screw", (u, v - 0.55, y), (u, v - 0.82, y), 0.24, 0.13, "gold", 14
                )
            )
    o += [box("rail", x, z + v, 13.8, 1, 15.2, 17.6, "birch") for v in (-7.8, 7.4)]
    ring = lambda w, h, r: oblong(0, 0, w, h, r, 5)
    seat = [P(a, b, 18.4) for a, b in ring(18, 17, 4)]
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(*p)) for p in seat])
    o += [
        facing(finish(bm, "seat", "cane"), 0, 0, 1),
        *tube("wrap", [*seat, seat[0]], 0.75, "birch", 14),
    ]
    # the back curves round the sitter and leans with the legs
    spot = lambda u, v: P(u, -9.7 + 0.022 * u * u - 0.24 * v, 28.4 + v)
    n, m = 12, 4
    o.append(
        cloth(
            "back",
            [
                [spot(-9 + 18 * i / n, -5.4 + 10.8 * j / m) for i in range(n + 1)]
                for j in range(m + 1)
            ],
            "cane",
        )
    )
    rim = [spot(a, b) for a, b in ring(19, 11.8, 3.4)]
    edge = []
    for a, b in zip(rim, [*rim[1:], rim[0]]):
        k = max(1, round(math.dist(a, b) / 3.2))
        edge += [tuple(p + (q - p) * i / k for p, q in zip(a, b)) for i in range(k)]
    return spun([*o, *tube("wrap", [*edge, edge[0]], 0.85, "sisal", 14)], x, z, rot)


def bath_mat(x, z, rot):
    """Slatted wooden mat: four broad boards on cross battens."""
    o = [
        box("board", x, z + (i - 1.5) * 4, 25, 3.55, 0.8, 1.5, "slats")
        for i in range(4)
    ] + [box("batten", x + u, z, 1.4, 15, 0.3, 0.8, "slats") for u in (-10, 0, 10)]
    return spun(o, x, z, rot)


def step_stool(x, z):
    """Small wooden stool for climbing into the tub, long along z."""
    o = [box("top", x, z, 9.4, 14, 6.9, 8, "birch")]
    o += [
        box("foot", x + a, z + s * 5.4, 1.8, 1, 0.3, 7, "birch")
        for s in (-1, 1)
        for a in (-3.2, 3.2)
    ]
    return (
        o
        + [box("rail", x, z + s * 5.4, 4.6, 0.9, 4.8, 7, "birch") for s in (-1, 1)]
        + [box("rail", x + s * 3.4, z, 0.8, 9.8, 5.6, 7, "birch") for s in (-1, 1)]
    )


def shower():
    """Fluted tile in short courses to 86 inches, a niche backed with penny tile, black fittings, and the hardware of its glass front."""
    x0, x1, z0, z1 = SHOWER
    top = 86
    niche = (364, 383.6, 51, 61.5)
    o = (
        tile("courses", x0, "+x", z0, 396, 0.3, top)
        + tile("courses", z0, "+z", x0, x1, 0.3, top)
        + tile("courses", x1, "-x", z0, 396, 0.3, top, niche)
    )
    a, b, c, d = niche
    o += tile("penny", x1 + 0.1, "-x", a, b, c, d) + [
        box("ledge", x1 - 0.6, (a + b) / 2, 1.2, b - a + 0.6, y, y + 0.6, "ribs")
        for y in (c - 0.5, d)
    ]
    o += [box("ledge", x1 - 0.6, z, 1.2, 0.6, c, d, "ribs") for z in (a - 0.2, b + 0.2)]
    o += [
        quad("cap", [(p, q, top) for p, q in c4], (0, 0, 1), "courses")
        for c4 in (
            ((x0, z0), (x0 + 0.9, z0), (x0 + 0.9, 396), (x0, 396)),
            ((x1 - 0.9, z0), (x1, z0), (x1, 396), (x1 - 0.9, 396)),
            ((x0, z0), (x1, z0), (x1, z0 + 0.9), (x0, z0 + 0.9)),
        )
    ]
    o += [
        quad(
            "end",
            [(a, 396, 0.3), (b, 396, 0.3), (b, 396, top), (a, 396, top)],
            (0, 1, 0),
            "courses",
        )
        for a, b in ((x0, x0 + 0.9), (x1 - 0.9, x1))
    ]
    o += [
        box(
            "curb",
            (x0 + x1) / 2,
            (z1 + 395.8) / 2,
            x1 - x0,
            395.8 - z1,
            0.3,
            4.8,
            "ribs",
        ),
        box(
            "curb top",
            (x0 + x1) / 2,
            (z1 + 396) / 2,
            x1 - x0,
            396.6 - z1,
            4.8,
            5.8,
            "porcelain",
        ),
    ]
    o += [box("drain", 447.8, 371.5, 4, 4, 0.3, 0.55, "dark")]
    # head on a short arm, and one lever, both on the west side
    f, z = x0 + 0.9, 371
    o += [
        box("flange", f + 0.4, z, 0.8, 2.8, 76.6, 79.4, "metal", 0.5),
        *tube(
            "arm",
            [(f, z, 78), (f + 3, z, 78.2), (f + 5.4, z, 77), (f + 7, z, 75)],
            0.45,
            "metal",
            16,
        ),
    ]
    # its head flares like a bell from the ball joint to a broad face
    axis = lambda t: (f + 6.8 + 2.4 * t, z, 75.4 - 3.8 * t)
    bell = ((0, 0.75), (0.25, 0.85), (0.5, 1.25), (0.75, 2), (0.92, 2.7), (1, 2.75))
    o += [
        strut("head", axis(p), axis(q), r, k, "metal", 36)
        for (p, r), (q, k) in zip(bell, bell[1:])
    ]
    o.append(strut("face", axis(1), axis(1.02), 2.3, 2.3, "dark", 36))
    o += [
        box("plate", f + 0.4, z, 0.8, 5.4, 41, 47.6, "metal", 0.5),
        strut("hub", (f + 0.8, z, 44.4), (f + 3.2, z, 44.4), 1.3, 0.9, "metal", 24),
        *tube(
            "lever",
            [(f + 2.8, z, 44.4), (f + 5, z, 44.4), (f + 6, z, 43.6), (f + 6.2, z, 41)],
            0.45,
            "metal",
            16,
        ),
    ]
    # the glass itself is drawn by the page: here are its polished edges, hinges, clips and handle
    for p, q in (DOOR, PANEL):
        o += [box("edge", e, GLASS, 0.14, 0.4, 6, 87.5, "edge") for e in (p, q)] + [
            box("edge", (p + q) / 2, GLASS, q - p, 0.4, 87.4, 87.55, "edge")
        ]
    o += [
        box("hinge", DOOR[0] + 1.3, GLASS, 2.6, 1.5, y, y + 3.6, "dark")
        for y in (14, 77)
    ]
    o += [
        box("clip", PANEL[1] - 1, GLASS, 2, 1.5, y, y + 2, "dark") for y in (12, 79)
    ] + [box("clip", PANEL[1] - 6, GLASS, 2, 1.5, 5.8, 7.8, "dark")]
    h = DOOR[1] - 3
    for s in (-1, 1):
        o += tube(
            "handle",
            [
                (h, GLASS, 38),
                (h, GLASS + s * 1.7, 38),
                (h, GLASS + s * 2.5, 39),
                (h, GLASS + s * 2.5, 49),
                (h, GLASS + s * 1.7, 50),
                (h, GLASS, 50),
            ],
            0.55,
            "metal",
            10,
        )
    return o


def furnish(main):
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == "light.main_bath_" + name
    )
    shed, glows = lamps(light)
    w0, w1 = WINDOW[1], WINDOW[1] + WINDOW[3]
    keep = (
        crown(
            (
                ((355.8, 397.9), (428, 397.9), (0, 1), 1, -1),
                ((428, 351.9), (428, 397.9), (1, 0), 1, -1),
                ((428, 351.9), (470, 351.9), (0, 1), 1, 1),
                ((470, 351.9), (470, 396.4), (-1, 0), 1, -1),
                ((470, 396.4), (473.9, 396.4), (0, 1), -1, -1),
                ((473.9, 351.9), (473.9, 396.4), (1, 0), 1, -1),
                ((473.9, 351.9), (509.7, 351.9), (0, 1), 1, 1),
                ((509.7, 351.9), (509.7, 493), (-1, 0), 1, 1),
                ((355.8, 493), (509.7, 493), (0, -1), 1, 1),
                ((355.8, 397.9), (355.8, 493), (1, 0), 1, 1),
            )
        )
        + tile(
            "ribs", 355.8, "+x", 397.9, WALL, 0.3, 92, (w0 - 4.3, w1 + 4.3, 25.7, 85.3)
        )
        + tile("ribs", WALL, "-z", 355.8, 509.7, 0.3, 92)
        + casing(w0, w1, 355.9, "+x", 30, 81, 4.6, True)
        # the window's deep reveal and the sash its glass sits in
        + [
            box("reveal", 354.3, z, 3.4, 0.7, 30, 81, "trim")
            for z in (w0 + 0.2, w1 - 0.2)
        ]
        + [
            box("reveal", 354.3, (w0 + w1) / 2, 3.4, w1 - w0, y, y + 0.7, "trim")
            for y in (30, 80.3)
        ]
        + shutters(355.8, SHUTTERS[1], SHUTTERS[1] + SHUTTERS[3], 44, 82)
        # the casing starts at the jambs' inner face, so no sliver of their edge is left to bake dark
        + casing(395.2, 418.8, 397.9, "+z", 0.3, 80.3, 4.3)
        + casing(395.2, 418.8, 394, "-z", 0.3, 80.3, 4.3)
        + [box("jamb", x, 395.95, 0.7, 3.9, 0.3, 81, "trim") for x in (394.85, 419.15)]
        + [box("jamb", 407, 395.95, 23.6, 3.9, 80.3, 81, "trim")]
        # the bedroom built this doorway to the wall's face; above it the wall is the bath's
        + [
            quad(
                "wall",
                [(478.5, 352, 82), (506, 352, 82), (506, 352, 92), (478.5, 352, 92)],
                (0, 1, 0),
                "wall",
            )
        ]
        + casing(478.5, 506, 351.9, "+z", 0.3, 82, 3.3)
        + [
            quad(
                "head",
                [
                    (509.7, 426, 80),
                    (511.65, 426, 80),
                    (511.65, 456, 80),
                    (509.7, 456, 80),
                ],
                (0, 0, -1),
                "wall",
            )
        ]
        + [box("threshold", 510.3, 441, 2.7, 30, 0.3, 0.75, "oak")]
        + F.six_panel(480, 352.8, 26.6, 80.6, 84)
        + F.six_panel(418.4, 393, 23.8, 80, 253)
        + shower()
        + vanity(429.6, 502.6)
        + [o for c, r, y0, y1 in MIRRORS["panes"] for o in mirror(c, r, y0, y1)]
        + [o for c in SCONCES for o in sconce(c)]
        + [
            o
            for c, r, _, _ in MIRRORS["panes"]
            for o in hung(c - r + 1.4, 489.6, 63, 18, 7)
        ]
        + dressing_table(400.6, 428.2)
        + cane_chair(410.5, 480.6, -9)
        + tub(380.6, 446)
        + filler(361.2, 447)
        + ladder(367, 389, 397.9)
        + toilet(356, 374.8)
        + bin_(375, 358.4)
        + step_stool(408, 446)
        + bath_mat(447.8, 411.6, -1.5)
        + F.register(393.2, 489.2, "x", "brass")
        + [
            box("switches", 509.4, 380, 0.4, 6.6, 41.3, 46, "white"),
            box("outlet", 509.4, 484, 0.4, 2.8, 44.6, 49.2, "white"),
        ]
        + shed
    )
    return keep, glows, [], {}
