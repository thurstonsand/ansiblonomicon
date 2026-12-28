"""Fits a smooth, symmetric Beetle body to the garage scan and writes model/cars/beetle.npz.
tools/bpy/bin/python tools/beetle.py CAR.npz

CAR.npz holds the scan's triangles near the car in the car's own axes. Here everything is in inches back from the nose (s), off the middle (w) and off the ground (v). A shell round the car is drawn in along rays to where the scan has paint, bending as little as it can: where the scan has none, as at the glass, that alone shapes it. It creases only along the lines where the real panels do. Each face ends up named for the panel, lamp or window it is part of."""

import sys

import bpy  # noqa: F401 first: it puts mathutils on the path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from scipy.sparse import coo_matrix, diags, vstack
from scipy.sparse.linalg import spsolve

HALF, STEP, BEND = 84.2, 1.9, 12
FRONT, BACK, MIDDLE = 31, 134, 20

# ---- what the car is divided into. Each outline is drawn in one view; `where` says which part of the body that view sees
SIDE, TOP, NOSE, TAIL = (0, 2), (0, 1), (1, 2), (1, 2)


def smooth(points, closed=True, steps=8):
    P = np.array(points, float)
    n = len(P)
    take = (lambda i: P[i % n]) if closed else (lambda i: P[min(max(i, 0), n - 1)])
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (take(i + k) for k in (-1, 0, 1, 2))
        for t in np.arange(steps) / steps:
            out.append(
                0.5
                * (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t * t
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
    return np.array(out if closed else [*out, P[-1]])


def ellipse(x, y, a, b, turn=0, n=40):
    t = np.arange(n) / n * 2 * np.pi
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    return np.stack(
        [
            x + a * np.cos(t) * c - b * np.sin(t) * s,
            y + a * np.cos(t) * s + b * np.sin(t) * c,
        ],
        1,
    )


side = lambda p: p[:, 1] > 14
nose = lambda p: p[:, 0] < 32
tail = lambda p: p[:, 0] > 138
high = lambda p: (p[:, 2] > 32) & (p[:, 0] < 157)
front_arch = smooth(
    [
        (18.7, -6),
        (18.9, 8),
        (19.6, 14),
        (22.5, 21.5),
        (27.3, 25.7),
        (33.7, 27),
        (40, 25.7),
        (45.2, 21.5),
        (48.2, 14.5),
        (49, 8),
        (49.2, -6),
    ],
    False,
)
rear_arch = smooth(
    [
        (118.6, -6),
        (118.8, 8),
        (119.4, 13.5),
        (122.3, 21.3),
        (127.2, 26),
        (133.8, 27.6),
        (140.4, 26),
        (145.2, 21.3),
        (148.2, 14.5),
        (148.8, 8),
        (149, -6),
    ],
    False,
)
front_fender = smooth(
    [
        (55.6, 4),
        (55.4, 10.5),
        (54.7, 17),
        (53.3, 22.5),
        (50.6, 27.6),
        (46.5, 31.6),
        (42, 33.6),
        (35, 34.9),
        (28, 35.4),
    ],
    False,
)
rear_fender = smooth(
    [
        (112.4, 4),
        (112.5, 13.8),
        (113.3, 20),
        (115.8, 27),
        (120, 32.6),
        (126, 36.1),
        (132, 37.6),
        (138, 37.9),
        (144, 37.4),
        (149, 36.3),
        (152.5, 35.6),
    ],
    False,
)
# name, view, outline, where, whether the body creases along it
PANELS = [
    ("arch", SIDE, front_arch, side, False),
    ("arch", SIDE, rear_arch, side, False),
    (
        "fender",
        SIDE,
        np.array([*front_fender, (10, 33), (-20, 33), (-20, 4)]),
        lambda p: p[:, 1] > 17,
        True,
    ),
    (
        "haunch",
        SIDE,
        np.array([*rear_fender, (190, 35), (190, 4)]),
        lambda p: p[:, 1] > 17,
        True,
    ),
    (
        "hood",
        TOP,
        np.array(
            [
                *smooth(
                    [
                        (4.2, 0),
                        (4.8, 10),
                        (6.6, 16.2),
                        (9.5, 19.6),
                        (14, 22.6),
                        (20, 25),
                        (30, 27.9),
                        (40, 30.2),
                        (43.4, 30.6),
                    ],
                    False,
                ),
                *smooth([(47.2, 27.6), (46, 22), (44.3, 12), (43.8, 0)], False),
                (43.8, -10),
                (4.2, -10),
            ]
        ),
        lambda p: p[:, 2] > 23,
        False,
    ),
    (
        "cowl",
        TOP,
        np.array(
            [
                *smooth([(43.8, 0), (44.3, 12), (46, 22), (47.2, 27.6)], False),
                (50.5, 28.6),
                *smooth([(50.2, 26.4), (48.6, 20), (47.2, 10), (46.7, 0)], False),
                (46.7, -10),
                (43.8, -10),
            ]
        ),
        high,
        False,
    ),
    (
        "screen",
        TOP,
        np.array(
            [
                *smooth([(46.7, 0), (47.2, 10), (48.6, 20), (50.2, 26.4)], False),
                *smooth([(54.5, 26.6), (62, 23.6), (69.6, 20.8)], False),
                *smooth([(69.6, 20.8), (68, 12), (67.4, 0)], False),
                (67.4, -10),
                (46.7, -10),
            ]
        ),
        high,
        False,
    ),
    (
        "sunroof",
        TOP,
        np.array(
            [
                *smooth([(68.3, 0), (68.9, 12), (70.6, 20)], False),
                (110.5, 20.6),
                (110.5, -10),
                (68.3, -10),
            ]
        ),
        high,
        False,
    ),
    (
        "hatch",
        TAIL,
        np.array(
            [
                (-5, 28.3),
                (15, 28.3),
                (18.5, 29),
                (22.6, 35.8),
                (22.6, 41.6),
                (22, 60),
                (-5, 60),
            ]
        ),
        tail,
        False,
    ),
    (
        "backlight",
        TOP,
        np.array(
            [
                *smooth([(124, 0), (123.6, 12), (122.6, 20.2)], False),
                *smooth(
                    [
                        (122.6, 20.2),
                        (134, 21.2),
                        (141.5, 21),
                        (145, 19.6),
                        (147.6, 15),
                        (149.6, 9),
                        (150.6, 0),
                    ],
                    False,
                ),
                (150.6, -10),
                (124, -10),
            ]
        ),
        high,
        False,
    ),
    (
        "window",
        SIDE,
        np.array(
            [
                *smooth(
                    [
                        (62.5, 39.3),
                        (64.5, 43.5),
                        (69, 47.8),
                        (75, 50.6),
                        (83, 52.2),
                        (94, 52.7),
                        (105, 51.9),
                        (113, 50.2),
                        (120, 47.8),
                        (125.5, 45),
                        (128.3, 42.9),
                    ],
                    False,
                ),
                *smooth(
                    [
                        (128.3, 42.9),
                        (127.4, 41.6),
                        (120, 41.2),
                        (100, 40.2),
                        (80, 39.1),
                        (62.5, 38.3),
                    ],
                    False,
                ),
            ]
        ),
        side,
        False,
    ),
    (
        "door",
        SIDE,
        np.array(
            [
                *smooth(
                    [
                        (56.2, 13),
                        (54.9, 20),
                        (54.8, 28),
                        (55.2, 33.5),
                        (57.5, 37.6),
                        (62.5, 39),
                    ],
                    False,
                ),
                *smooth([(62.5, 39), (80, 39.1), (103.6, 40.3)], False),
                *smooth([(104.6, 38), (104.3, 31), (102.9, 22), (100.4, 13)], False),
            ]
        ),
        side,
        False,
    ),
    (
        "sill",
        SIDE,
        np.array([(55.8, 11.6), (55.4, 13.2), (112.7, 14.9), (113.8, 13.4)]),
        side,
        False,
    ),
    ("headlight", NOSE, ellipse(26.6, 28.0, 5.7, 5.1, -20), nose, False),
    (
        "taillight",
        TAIL,
        smooth(
            [
                (19, 29),
                (20.3, 31.6),
                (22.9, 35.4),
                (27.5, 35.5),
                (30.8, 33.7),
                (32.1, 31.2),
                (31, 29.1),
                (26, 28.6),
            ]
        ),
        lambda p: p[:, 0] > 134,
        False,
    ),
    (
        "intake",
        NOSE,
        np.array(
            [
                (-5, 9.6),
                (24, 10.4),
                (28.5, 10.9),
                (30.8, 12.6),
                (31, 14.8),
                (28, 15.3),
                (-5, 15.4),
            ]
        ),
        nose,
        False,
    ),
    (
        "skirt",
        TAIL,
        np.array([(-5, 14.6), (20, 14.6), (25, 12.4), (28, 4), (-5, 4)]),
        tail,
        False,
    ),
]


def reach(p, view, line):
    """Signed distance of each point to an outline in one view, negative inside."""
    q = p[:, view]
    a, b = line, np.roll(line, -1, 0)
    d = b - a
    t = np.clip(
        ((q[:, None] - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1
    )
    away = np.linalg.norm(q[:, None] - a - t[..., None] * d, axis=-1).min(1)
    up = (a[:, 1] > q[:, 1:2]) != (b[:, 1] > q[:, 1:2])
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = q[:, :1] < d[:, 0] * (q[:, 1:2] - a[:, 1]) / d[:, 1] + a[:, 0]
    return np.where((up & cross).sum(1) % 2 == 1, -away, away)


# ---- the scan
tri = np.load(sys.argv[1])["tri"].copy()
tri[..., 0] = HALF - tri[..., 0]
corner = tri.reshape(-1, 3)
scan = BVHTree.FromPolygons(
    corner.tolist(), np.arange(len(corner)).reshape(-1, 3).tolist()
)
faces_out = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
faces_out /= np.linalg.norm(faces_out, axis=1)[:, None] + 1e-12


def hub(p):
    return np.stack(
        [np.clip(p[:, 0], FRONT, BACK), 0 * p[:, 0], 0 * p[:, 0] + MIDDLE], 1
    )


def look(o, d):
    """The outermost paint along each ray, as a distance, or nothing."""
    out = np.full(len(o), np.nan)
    for i, (a, b) in enumerate(zip(o, d)):
        far = 60.0
        for _ in range(6):
            at, _, face, away = scan.ray_cast(Vector(a + b * far), Vector(-b), far - 8)
            if at is None:
                break
            far -= away + 0.05
            if faces_out[face] @ b > 0.15:
                out[i] = far + 0.05
                break
    return out


# the scan saw through the windshield, so this says where it is: from the cowl up to the roof, bowed forward in the middle
def windshield():
    grid = [
        (
            47
            + 3.6 * (w / 27) ** 2
            + (21 + 1.6 * (w / 27) ** 2 - 3.6 * (w / 27) ** 2 * 0.2) * t,
            w * (1 - 0.23 * t),
            40.6
            - 1.6 * (w / 27) ** 2
            + (15.6 - 1.2 * (w / 27) ** 2) * t
            + 2.6 * t * (1 - t),
        )
        for t in np.linspace(0, 1, 9)
        for w in np.linspace(-27, 27, 13)
    ]
    quads = [
        (i * 13 + j, i * 13 + j + 1, i * 13 + j + 14, i * 13 + j + 13)
        for i in range(8)
        for j in range(12)
    ]
    return BVHTree.FromPolygons(grid, quads)


SCREEN = windshield()


# ---- the shell to begin with: a box's grid, drawn out from the hub
def shell():
    lo, hi = np.array([0.0, 0, 6]), np.array([168.0, 36, 40])
    n = np.maximum(1, np.round((hi - lo) / STEP).astype(int))
    index, points, faces = {}, [], []

    def corner_of(ijk):
        if ijk not in index:
            index[ijk] = len(points)
            points.append(lo + (hi - lo) * np.array(ijk) / n)
        return index[ijk]

    for axis, end in ((0, 0), (0, 1), (1, 1), (2, 1)):
        a, b = [k for k in range(3) if k != axis]
        for i in range(n[a]):
            for j in range(n[b]):
                q = []
                for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    ijk = [0, 0, 0]
                    ijk[axis], ijk[a], ijk[b] = end * n[axis], i + di, j + dj
                    q.append(corner_of(tuple(int(v) for v in ijk)))
                if (end == 1) == (axis == 1):
                    q.reverse()
                k = 1 if (i + j) % 2 else 0
                faces += [(q[k], q[k + 1], q[k + 2]), (q[k], q[k + 2], q[(k + 3) % 4])]
    return np.array(points), np.array(faces)


def flat(p, f):
    """The cotangent Laplacian: how far each corner stands off the average of those round it, by the angles between."""
    n = len(p)
    rows, cols, w = [], [], []
    for k in range(3):
        i, j, o = f[:, k], f[:, (k + 1) % 3], f[:, (k + 2) % 3]
        u, v = p[i] - p[o], p[j] - p[o]
        cot = (u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-6)
        cot = np.clip(cot, 0.05, 5) / 2
        rows += [i, j]
        cols += [j, i]
        w += [cot, cot]
    rows, cols, w = map(np.concatenate, (rows, cols, w))
    W = coo_matrix((w, (rows, cols)), (n, n)).tocsr()
    total = np.asarray(W.sum(1)).ravel()
    return diags(1 / total) @ W - diags(np.ones(n))


def border(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    e, n = np.unique(e, axis=0, return_counts=True)
    return e[n == 1]


def line_rows(n, edges, keep):
    """Rows that ask each corner on a line to stay level between its two neighbours on it."""
    near = {}
    for a, b in edges:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    r, c, v = [], [], []
    k = 0
    for a, ends in near.items():
        if len(ends) == 2 and keep[a]:
            r += [k] * 3
            c += [a, *ends]
            v += [-1, 0.5, 0.5]
            k += 1
    return coo_matrix((v, (r, c)), (k, n)).tocsr()


def draw_in(p, f, bend, creased, hidden, start=None, rounds=8):
    """Slides every corner along its ray to where the surface bends least and still meets the scan."""
    o = hub(p)
    d = p - o
    d /= np.linalg.norm(d, axis=1)[:, None]
    other = d * (1, -1, 1)
    seen = np.stack([look(o, d), look(o, other)], 1)
    seen[hidden] = np.nan
    for i in np.flatnonzero(hidden & (p[:, 2] > 36) & (p[:, 0] > 40) & (p[:, 0] < 74)):
        at, _, _, away = SCREEN.ray_cast(Vector(o[i]), Vector(d[i]), 60)
        if at is not None:
            seen[i] = away
    n = len(p)
    L = flat(p if start is None else start, f)
    edge = border(f)
    rim = np.zeros(n, bool)
    rim[np.unique(edge)] = True
    middle = np.abs(p[:, 1]) < 1e-6
    # across the middle the body is its own mirror image: the row of a corner there sees its neighbours twice
    free = ~(rim & ~middle) & ~creased
    keep = diags(free.astype(float))
    A = [keep @ L @ diags(d[:, k]) for k in range(3)]
    b = [-(keep @ L @ o[:, k]) for k in range(3)]
    A[1] = diags((free & ~middle).astype(float)) @ L @ diags(d[:, 1])
    b[1] = -(diags((free & ~middle).astype(float)) @ L @ o[:, 1])
    lines = [line_rows(n, edge[~(middle[edge].all(1))], ~middle)]
    if creased.any():
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
        e = np.unique(e, axis=0)
        lines.append(line_rows(n, e[creased[e].all(1)], ~middle))
    for R in lines:
        A += [R @ diags(d[:, k]) for k in range(3)]
        b += [-(R @ o[:, k]) for k in range(3)]
    A, b = vstack(A).tocsr(), np.concatenate(b)
    AA, Ab = bend * (A.T @ A), bend * (A.T @ b)
    t = np.nanmean(seen, 1)
    t = np.where(np.isfinite(t), t, 30)
    have = np.isfinite(seen)
    trust = have.astype(float)
    for _ in range(rounds):
        D = diags(trust.sum(1) + 1e-6)
        t = spsolve(
            (AA + D).tocsc(), Ab + (trust * np.nan_to_num(seen)).sum(1) + 1e-6 * t
        )
        off = np.abs(np.nan_to_num(seen) - t[:, None])
        trust = have / (1 + (off / 0.25) ** 2) ** 1.5
    print(
        "off by",
        np.round(np.percentile(off[have], [50, 80, 95]), 2),
        "seen",
        round(have.any(1).mean(), 2),
    )
    return o + d * t[:, None]


def normals(p, f):
    """Smooth normals. A corner on the middle has its mirror image to average with."""
    each = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, f[:, k], each)
    n[np.abs(p[:, 1]) < 1e-6, 1] = 0
    return n / np.linalg.norm(n, axis=1)[:, None]


def split(p, f, amount, fixed):
    """Cuts the faces along the zero line of a value given at each corner. Corners close to the line move onto it first. Anything after the first three columns of `p` is carried along."""
    amount, old = amount.copy(), p
    p = p.copy()
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    e = e[amount[e[:, 0]] * amount[e[:, 1]] < 0]
    k = amount[e[:, 0]] / (amount[e[:, 0]] - amount[e[:, 1]])
    on_middle = np.abs(old[:, 1]) < 1e-6
    ok = (k < 0.3) & ~fixed[e[:, 0]] & ~(on_middle[e[:, 0]] & ~on_middle[e[:, 1]])
    order = np.argsort(-k[ok])  # the nearest crossing is written last, and stays
    i, j, k = e[ok][order, 0], e[ok][order, 1], k[ok][order]
    p[i] = old[i] + (old[j] - old[i]) * k[:, None]
    amount[i] = 0
    points, cut, faces = list(p), {}, []

    def mid(i, j):
        key = (min(i, j), max(i, j))
        if key not in cut:
            t = amount[i] / (amount[i] - amount[j])
            cut[key] = len(points)
            points.append(p[i] + (p[j] - p[i]) * t)
        return cut[key]

    for face in f:
        s = np.sign(amount[face])
        if s.min() >= 0 or s.max() <= 0:
            faces.append(tuple(face))
            continue
        ring = []
        for k in range(3):
            i, j = face[k], face[(k + 1) % 3]
            ring.append(i)
            if amount[i] * amount[j] < 0:
                ring.append(mid(i, j))
        for way in (1, -1):
            part = [i for i in ring if i >= len(p) or amount[i] * way >= 0]
            faces += [(part[0], part[k], part[k + 1]) for k in range(1, len(part) - 1)]
    points = np.array(points)
    faces = np.array(faces)
    size = np.linalg.norm(
        np.cross(
            points[faces[:, 1], :3] - points[faces[:, 0], :3],
            points[faces[:, 2], :3] - points[faces[:, 0], :3],
        ),
        axis=1,
    )
    faces = faces[size > 1e-3]
    used, back = np.unique(faces, return_inverse=True)
    return (
        points[used],
        back.reshape(-1, 3),
        np.concatenate(
            [(amount == 0) | fixed, np.ones(len(points) - len(amount), bool)]
        )[used],
    )


GLASS = (
    "screen",
    "sunroof",
    "backlight",
    "window",
    "cowl",
    "headlight",
    "arch",
    "intake",
)


def inside(p, names):
    hit = np.zeros(len(p), bool)
    for name, view, line, where, _ in PANELS:
        if name in names:
            hit |= where(p) & (reach(p, view, line) < 0.6)
    # the back of the hood, which the scan dented and ran into the wipers
    return hit | (p[:, 0] > 21) & (p[:, 0] < 50) & (p[:, 2] > 33) & (p[:, 1] < 27)


p, f = shell()
# the seat backs, sunroof track and everything else behind the glass would otherwise pull the shell in
p = draw_in(p, f, BEND, np.zeros(len(p), bool), np.zeros(len(p), bool))
for _ in range(2):
    p = draw_in(p, f, BEND, np.zeros(len(p), bool), inside(p, GLASS))


def creases(p):
    hit = np.zeros(len(p), bool)
    for line in (front_fender, rear_fender):
        q = p[:, SIDE]
        a, b = line[:-1], line[1:]
        d = b - a
        t = np.clip(((q[:, None] - a) * d).sum(-1) / (d * d).sum(-1), 0, 1)
        hit |= (
            (np.linalg.norm(q[:, None] - a - t[..., None] * d, axis=-1).min(1) < 0.12)
            & (p[:, 1] > 17)
            & (q[:, 1] > 6)
        )
    return hit


fixed = np.zeros(len(p), bool)
for _, view, line, where, crease in PANELS:
    if crease:
        p, f, fixed = split(p, f, np.where(where(p), reach(p, view, line), 99.0), fixed)
crease = creases(p)
for _ in range(2):
    p = draw_in(p, f, BEND, crease, inside(p, GLASS))
# each side of a crease has normals of its own, so the two sides part there
fender = np.zeros(len(f), bool)
middle = p[f].mean(1)
for _, view, line, where, own in PANELS:
    if own:
        fender |= where(middle) & (reach(middle, view, line) < 0)
apart = {}
corners = list(p)
for i in np.flatnonzero(fender):
    for k in range(3):
        if crease[f[i, k]]:
            j = f[i, k]
            if j not in apart:
                apart[j] = len(corners)
                corners.append(p[j])
            f[i, k] = apart[j]
p = np.array(corners)
p = np.concatenate([p, normals(p, f)], 1)
fixed = np.concatenate([crease, np.ones(len(p) - len(crease), bool)])
for _, view, line, where, own in PANELS:
    if not own:
        p, f, fixed = split(p, f, np.where(where(p), reach(p, view, line), 99.0), fixed)
label = np.array(["body"] * len(f), dtype="U12")
middle = p[f, :3].mean(1)
for name, view, line, where, _ in [*PANELS[2:], *PANELS[:2]]:
    label[where(middle) & (reach(middle, view, line) < 0)] = name
low = middle[:, 2] < 7
keep = ~low & (label != "arch")
f, label = f[keep], label[keep]
used, back = np.unique(f, return_inverse=True)
p, f = p[used], back.reshape(-1, 3)
p[np.abs(p[:, 1]) < 1e-6, 1] = 0
np.savez_compressed(
    "model/cars/beetle.npz",
    p=p[:, :3].astype(np.float32),
    n=p[:, 3:].astype(np.float32),
    f=f.astype(np.int32),
    label=label,
)
print(
    len(p),
    "corners",
    len(f),
    "faces a side",
    {n: int((label == n).sum()) for n in np.unique(label)},
)
