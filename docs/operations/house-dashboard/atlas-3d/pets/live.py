"""The light version for the page: a few thousand opaque triangles wearing the picture texture.py baked from the full groom.

The skin stands at the middle of the coat. A tuft is one triangle for a wisp of hair, which the page cuts into strands; it takes its place, lie and length from the same groom, wears the picture under it, and breaks up the outline. Colors at the corners carry only the shade an animal casts on itself, which changes with the pose. Each corner also has a finish: which way the hair lies there, or nothing where there is none, and how wet or polished it is.
"""

import numpy as np
import body as B
import sculpt
from coat import Place, normals
from eyes import LOOK, gaze, iris
from groom import carried, flow, grow
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter
from shape import ramp
from shape import settle as smoothed
from texture import BLANK, LIVE, grouped, neighbors, stood


def shade(points, n, tree, reach, rays=40):
    """How open each point is to the room, 0 to 1. The page lights a pet without shadows of its own, so they are painted in."""
    rng = np.random.default_rng(2)
    d = rng.normal(0, 1, (rays, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    open_ = np.ones(len(points))
    for i in np.flatnonzero(n.any(1)):  # one no triangle uses has no normal
        p, m = points[i], n[i]
        way = d * np.sign(d @ m)[:, None]
        cos = way @ m
        start = Vector(p + m * reach * 0.03)
        hit = [tree.ray_cast(start, Vector(w), reach)[3] for w in way]
        free = np.array([1.0 if h is None else (h / reach) ** 0.6 for h in hit])
        open_[i] = (free * cos).sum() / cos.sum()
    return open_


WET, BRASS, HORN, STRAP = (
    1.0,
    0.6,
    0.35,
    0.25,
)  # how polished eyes, buckles, claws and collars are


# past these the next doubling shows nothing, as near as the page lets anyone get
TUFTS = {"mochi": 72000, "chance": 36000}


def live(animal, body, planes):
    """The whole animal, full and light, each as (vertices, triangles, normals, colors, texture coordinates, finish)."""
    kept = np.load(f"{LIVE}/{animal.who}.npz")
    k, w, t, uv, lift = (kept[n] for n in ("near", "weight", "triangles", "uv", "lift"))
    posed, f, size = body["skin"][0], animal.f, body["frames"][2]
    n = np.einsum("ij,ijk->ik", w, normals(posed, f)[k])
    n /= np.linalg.norm(n, axis=1)[:, None]
    p = np.einsum("ij,ijk->ik", w, posed[k]) + stood(n, t, lift * size)
    long = lambda q: np.linalg.norm(q[t] - q[np.roll(t, 1, 1)], axis=2)
    flat = np.einsum("ij,ijk->ik", w, animal.v[k])
    pulled = (long(p) / np.maximum(long(flat), 1e-9) / size).max(1)
    tight = np.zeros(len(p))
    np.maximum.at(tight, t.ravel(), np.repeat(pulled, 3))
    tail = Place(animal).fields["tail"][k[:, 0]]  # too thin to smooth without losing it
    # skin stretched across a fold shows its few triangles
    p = smoothed(p, t, ramp(2.0, 3.0, tight) * (tail < 0.1), 10)
    worn = body["collar"]
    head = animal.weights[k[:, 0], animal.rig.index["head"]]
    shown = (animal.pinna[k[:, 0]] == 0) & (head < 0.5)
    p[shown] = worn.pressed(p[shown])
    solid = []
    for point, normal in planes:
        normal = np.array(normal, float)
        p -= np.outer(np.minimum((p - point) @ normal - 0.0005, 0), normal)
        side = (
            np.cross(normal, [1, 0, 0])
            if abs(normal[0]) < 0.9
            else np.cross(normal, [0, 1, 0])
        )
        side /= np.linalg.norm(side)
        up = np.cross(normal, side)
        solid.append(
            (
                np.array(
                    [
                        point - normal * 0.004 + side * a + up * b
                        for a, b in ((-3, -3), (3, -3), (3, 3), (-3, 3))
                    ]
                ),
                np.array([(0, 1, 2), (0, 2, 3)]),
            )
        )
    vs, fs, count = [], [], 0
    for a, b in [(p, t), *solid]:
        vs.append(a)
        fs.append(b + count)
        count += len(a)
    tree = BVHTree.FromPolygons(np.vstack(vs).tolist(), np.vstack(fs).tolist())
    n = normals(p, t)
    light = 0.3 + 0.7 * ramp(0.0, 0.95, shade(p, n, tree, 0.11 * animal.scale))
    corner = t.ravel()
    skin = (
        p[corner],
        np.arange(len(corner)).reshape(-1, 3),
        n[corner],
        np.repeat(light[corner, None], 3, 1),
        uv.reshape(-1, 2),
        lie(animal, posed, k, w, n)[corner],
    )
    out, slight = [skin], [far(p, t, skin)]
    out.append(wisps(animal, body, planes, TUFTS[animal.who], p, t, uv, light))
    for s in "LR":
        if body["look"].get("eyes", 0) < 0.7:
            out.append(eye(animal, body, s))
            slight.append(eye(animal, body, s, 6))
        else:
            v, f, c = lashes(animal, body, s)
            out.append((v, f, normals(v, f), c, HORN))
        if animal.who == "chance":  # a cat's stay hidden
            v, f = body["claws"][s]
            out.append((v, f, normals(v, f), np.full((len(v), 3), 0.022), HORN))
    if animal.who == "mochi":
        out.append(whiskers(animal, body))
    for parts, around, fine in ((out, 144, 16), (slight, 14, 3)):
        parts += [
            (
                a,
                b,
                normals(a, b),
                c,
                *(
                    (look[0], np.tile([0, 0, 0, STRAP], (len(a), 1)))
                    if look
                    else (BRASS if rough < 0.3 else STRAP,)
                ),
            )
            for a, b, c, rough, *look in worn.parts(around, fine)
        ]
    return joined(out), joined(slight)


def far(p, t, skin, count=2600):
    """The light skin again with about `count` triangles, for when he is a few dozen pixels tall. Each keeps to one patch of the picture, the one under its middle, so none is smeared across a seam."""
    v, f = B.thinned(p, t, count / 2)
    uv = skin[4]
    _, own = np.unique(np.round(uv, 6), axis=0, return_inverse=True)
    patch = grouped(neighbors(own.reshape(-1, 3)), len(t))
    middle, corners = v[f].mean(1), v[f]
    near = BVHTree.FromPolygons(p.tolist(), t.tolist())
    under = patch[[near.find_nearest(q)[2] for q in middle]]
    tri, share = np.empty(f.shape, int), np.empty((*f.shape, 3))
    for k in np.unique(under):
        mine = np.flatnonzero(patch == k)
        tree = BVHTree.FromPolygons(p.tolist(), t[mine].tolist())
        for i in np.flatnonzero(under == k):
            for j, q in enumerate(corners[i]):
                at, _, hit, _ = tree.find_nearest(q)
                tri[i, j] = mine[hit]
                share[i, j] = weights(np.array(at), p[t[mine[hit]]])
    of = tri.ravel()[:, None] * 3 + np.arange(3)
    blend = lambda a: np.einsum("nk,nkj->nj", share.reshape(-1, 3), a[of])
    return (
        corners.reshape(-1, 3),
        np.arange(f.size).reshape(-1, 3),
        normals(v, f)[f.ravel()],
        *(blend(a) for a in skin[3:]),
    )


def weights(q, corners):
    """How much of each corner of a triangle there is in a point on it."""
    a, b, c = corners
    return np.linalg.lstsq(
        np.vstack([np.stack([a, b, c], 1) * 100, np.ones(3)]),
        np.append(q * 100, 1),
        rcond=None,
    )[0].clip(0, 1)


def lie(animal, posed, k, w, n):
    """Which way the hair lies at each light vertex, and how wet the bare spots are."""
    f, place = animal.f, Place(animal).fields
    own = np.zeros(len(animal.v), int)
    own[f.ravel()] = np.repeat(np.arange(len(f)), 3)  # a triangle each vertex is in
    way = carried(flow(animal), animal.v, posed, f[own])
    way = np.einsum("ij,ijk->ik", w, way[k])
    way -= n * np.einsum("ij,ij->i", way, n)[:, None]
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    bare = np.maximum(place["nose"], place["pad"])[k]
    wet = np.maximum(0.55 * place["nose"], 0.1 * place["pad"])[k]
    blend = lambda a: np.einsum("ij,ij->i", w, a)[:, None]
    return np.hstack([way * (1 - blend(bare)), blend(wet)])


def ground(animal, v, f, planes, cells=132):
    """The shadow an animal leaves on what it lies on, as (vertices, triangles, how dark each corner is)."""
    point, normal = planes[0]
    side = np.cross([0, 1, 0], normal)
    side /= np.linalg.norm(side)
    up = np.cross(normal, side)
    margin = 0.05 * animal.scale
    a, b = (
        np.linspace(x.min() - margin, x.max() + margin, cells + 1)
        for x in ((v - point) @ side, (v - point) @ up)
    )
    a, b = (q.ravel() for q in np.meshgrid(a, b, indexing="ij"))
    p = point + normal * 0.005 + np.outer(a, side) + np.outer(b, up)
    tree = BVHTree.FromPolygons(v.tolist(), f.tolist())
    open_ = shade(p, np.tile(normal, (len(p), 1)), tree, 0.09 * animal.scale, 96)
    # where he has sunk in the grid is inside him, or a hair's breadth under him
    skin = len(
        np.load(f"{LIVE}/{animal.who}.npz")["triangles"]
    )  # the first ones; tufts face any way
    hide = BVHTree.FromPolygons(v.tolist(), f[:skin].tolist())
    for i, q in enumerate(p):
        _, out, _, far = hide.ray_cast(Vector(q), Vector(normal))
        if out and (out @ Vector(normal) > 0 or far < 0.012):
            open_[i] = 0
    dark = 0.8 * ramp(0.97, 0.35, open_).reshape(cells + 1, cells + 1)
    # or the step to what lies under him shows as teeth along his edge
    dark = gaussian_filter(dark, cells / 88).ravel()
    i, j = (q.ravel() for q in np.meshgrid(*[np.arange(cells)] * 2, indexing="ij"))
    q = i * (cells + 1) + j
    t = np.concatenate(
        [
            np.stack([q, q + cells + 1, q + cells + 2], 1),
            np.stack([q, q + cells + 2, q + 1], 1),
        ]
    )
    t = t[dark[t].max(1) > 0.02]
    used, t = np.unique(t, return_inverse=True)
    return p[used], t.reshape(-1, 3), dark[used]


# across, up and an alpha of 0: how the page tells a tuft's two roots and its tip
STRANDS = np.array([[0, 1, 0.5], [0, 0, 1], [0, 0, 0]])


def wisps(animal, body, planes, count, p, t, uv, light):
    g = grow(animal, body, count, points=3, seed=9, planes=planes, wisp=5, weigh=0.75)
    hair, long = g["hair"], g["length"]
    way = hair[:, 2] - hair[:, 0]
    skin = BVHTree.FromPolygons(p.tolist(), t.tolist())
    root, up, tri = np.empty((count, 3)), np.empty((count, 3)), np.empty(count, int)
    for i, q in enumerate(hair[:, 0]):
        root[i], up[i], tri[i], _ = skin.find_nearest(q)
    root -= up * 0.0006
    tip = root + way * 0.8
    tip += (
        up
        * np.clip(0.14 * long - np.einsum("ij,ij->i", tip - root, up), 0, None)[:, None]
    )
    for point, normal in planes:
        for q in (root, tip):
            q -= np.outer(np.minimum((q - point) @ normal - 0.0008, 0), normal)
    rng = np.random.default_rng(6)
    across = np.cross(way, up)
    across /= np.maximum(np.linalg.norm(across, axis=1), 1e-9)[:, None]
    roll = rng.uniform(-0.7, 0.7, count)[:, None]
    across = across * np.cos(roll) + up * np.sin(roll)
    f = body["skin"][0][animal.f]
    area = (
        np.linalg.norm(np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]), axis=1).sum() / 2
    )
    width = (
        np.sqrt(area / count)
        * 0.95
        * np.clip(long / (0.020 * animal.scale**0.3), 0.3, 1.1)
    )
    wide = across * (width * rng.uniform(0.7, 1.3, count))[:, None]
    corners = np.stack([root + wide / 2, root - wide / 2, tip], 1)
    back = (
        np.einsum(
            "ij,ij->i",
            np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]),
            up,
        )
        < 0
    )
    corners[back] = corners[back][:, [1, 0, 2]]
    shown = (g["at"]["ear"] < 0.1) & (g["at"]["head"] < 0.5)
    corners[shown] = (
        body["collar"].pressed(corners[shown].reshape(-1, 3)).reshape(-1, 3, 3)
    )
    # each corner reads the picture where it lies over the triangle it grows from
    a, b, c = (p[t[tri, i]] for i in range(3))
    e1, e2 = b - a, c - a
    aa, ab, bb = (
        np.einsum("ij,ij->i", x, y) for x, y in ((e1, e1), (e1, e2), (e2, e2))
    )
    det = np.maximum(aa * bb - ab * ab, 1e-18)[:, None]
    d = corners - a[:, None]
    x, y = np.einsum("nij,nj->ni", d, e1), np.einsum("nij,nj->ni", d, e2)
    at = np.stack(
        [
            (x * bb[:, None] - y * ab[:, None]) / det,
            (y * aa[:, None] - x * ab[:, None]) / det,
        ],
        2,
    )
    at = np.concatenate([1 - at.sum(2, keepdims=True), at], 2).clip(0, 1)
    at /= at.sum(2, keepdims=True)
    look = np.einsum("nck,nkj->ncj", at, uv[tri])
    dim = np.einsum("nck,nk->nc", at, light[t[tri]]) * np.array([0.86, 0.86, 1.12])
    lean = way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    n = up + 0.25 * lean + rng.normal(0, 0.06, (count, 3))
    n /= np.linalg.norm(n, axis=1)[:, None]
    return (
        corners.reshape(-1, 3),
        np.arange(count * 3).reshape(-1, 3),
        np.repeat(n, 3, 0),
        np.stack([dim.ravel(), *np.tile(STRANDS, count)], 1),
        look.reshape(-1, 2),
        np.repeat(np.hstack([lean, np.zeros((count, 1))]), 3, 0),
    )


def eye(animal, body, s, across=48):
    """The front of the eyeball only."""
    v, _f = body["eyes"][s]
    rest = animal.eyes[s][0]
    middle, radius = (
        v.mean(0),
        np.ptp(rest[:, 0])
        / 2
        * body["frames"][2]
        * (
            np.linalg.norm(v - v.mean(0), axis=1).max()
            / max(
                np.linalg.norm(rest - rest.mean(0), axis=1).max() * body["frames"][2],
                1e-9,
            )
        ),
    )
    r = body["frames"][0][animal.rig.index["head"]]
    fore, look = gaze(animal.who, s), LOOK[animal.who]
    u = np.cross(fore, [0, 0, 1])
    u /= np.linalg.norm(u)
    w = np.cross(u, fore)
    dirs, tri = [fore], []
    # rings where its color changes, so the edges are crisp
    turns = [
        look.pupil - 1.5,
        look.pupil + 1.5,
        look.iris - 7,
        look.iris,
        look.iris + 3,
    ]
    if across > 16:  # near enough to see the iris darken outward and the ball's outline
        turns[2:2] = np.linspace(turns[1], turns[2], 8)[1:-1]
        turns += np.linspace(turns[-1], 86, 6)[1:-1].tolist()
    rings = len(turns) + 1
    for t in np.radians([*turns, 86]):
        dirs += [
            fore * np.cos(t) + (u * np.cos(q) + w * np.sin(q)) * np.sin(t)
            for q in np.arange(across) * 2 * np.pi / across
        ]
    for i in range(across):
        j = (i + 1) % across
        tri.append((0, 1 + i, 1 + j))
        for a in range(rings - 1):
            x, y = 1 + a * across, 1 + (a + 1) * across
            tri += [(x + i, y + i, y + j), (x + i, y + j, x + j)]
    dirs = np.array(dirs)
    c = iris(animal.who, s, dirs)
    p, n = middle + dirs @ r.T * radius, dirs @ r.T
    tri = np.array(tri)
    if np.cross(p[tri[0, 1]] - p[tri[0, 0]], p[tri[0, 2]] - p[tri[0, 0]]) @ n[0] < 0:
        tri = tri[:, ::-1]
    # a dark lining behind it: past the edge of his lids one would look clean through the hollow head
    ring = np.cos(q := np.arange(across) * 2 * np.pi / across)[:, None] * u
    ring = (ring + np.sin(q)[:, None] * w) * 1.35 - 0.3 * fore
    k = len(p)
    lining = np.array([(k, k + 1 + i, k + 1 + (i + 1) % across) for i in range(across)])
    back = np.vstack([-0.3 * fore, ring]) @ r.T * radius + middle
    if np.cross(back[1] - back[0], back[2] - back[0]) @ (r @ fore) < 0:
        lining = lining[:, ::-1]
    p, tri = np.vstack([p, back]), np.vstack([tri, lining])
    n = np.vstack([n, np.tile(r @ fore, (len(back), 1))])
    c = np.vstack([c, np.full((len(back), 3), 0.004)])
    return p, tri, n, c, WET


def lashes(animal, body, s, steps=33):
    """The dark line where shut lids meet."""
    v, _ = body["eyes"][s]
    radius, side = np.ptp(v, axis=0).max() / 2, -1 if s == "L" else 1
    fore, crown = (
        ((0.35 * side, 1, -0.1), (0, 0.2, 1))
        if animal.who == "mochi"
        else (sculpt.GAZE * [side, 1, 1], (-0.18 * side, -0.2, 1))
    )
    fore = np.array(fore) / np.linalg.norm(fore)
    across = np.cross(fore, crown)
    across /= np.linalg.norm(across)
    high = np.cross(across, fore)
    a = np.linspace(-1.15, 1.15, steps)
    b = -0.30 * (1 - (a / 1.3) ** 2)
    wide = 0.15 * np.sqrt(1.02 - (a / 1.15) ** 2)
    rows = []
    for y in (b + wide, b - wide):
        out = np.sqrt(np.maximum(1.32**2 - a**2 - y**2, 0.05))
        rows.append(np.outer(a, across) + np.outer(y, high) + np.outer(out, fore))
    turn = body["frames"][0][animal.rig.index["head"]]
    p = v.mean(0) + np.vstack(rows) @ turn.T * radius
    i = np.arange(steps - 1)
    f = np.concatenate(
        [
            np.stack([i + steps, i + 1, i + steps + 1], 1),
            np.stack([i + steps, i, i + 1], 1),
        ]
    )
    return p, f, np.full((len(p), 3), 0.004)


def whiskers(animal, body, steps=12):
    """Three-sided hairs that sag toward the tip."""
    r, t, size = body["frames"]
    h = animal.rig.index["head"]
    tip = Place(animal).tip
    p, f = [], []
    along = np.linspace(0, 1, steps)[:, None]
    for s in (-1, 1):
        for i in range(5):
            root = tip + np.array([s * 0.010, -0.006, -0.003 - 0.0016 * i])
            way = np.array([s * 0.040, 0.002 - 0.004 * i, 0.012 - 0.007 * i])
            line = root + way * along + np.array([0, -0.006, -0.007]) * along**2
            line += np.array([0, 0, 0.004]) * along
            thick = 0.0003 * (1 - 0.65 * along)
            ring = [
                line + thick * np.array([0, np.cos(q), np.sin(q)])
                for q in np.radians([90, 210, 330])
            ]
            first = len(p) * 3 * steps
            p.append(np.vstack(ring))
            k = np.arange(steps - 1)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                a, b = first + a * steps + k, first + b * steps + k
                f += [np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)]
    p, f = np.vstack(p), np.vstack(f)
    f[f[:, 0] < len(p) // 2] = f[f[:, 0] < len(p) // 2][:, ::-1]  # mirrored
    v = p @ r[h].T * size + t[h]
    return v, f, normals(v, f), np.full((len(p), 3), 0.72), HORN


def joined(parts):
    """One mesh of all the parts. Those that only say how polished they are get the white strip of the picture, so they show their own colors."""
    v, f, n, c, uv, finish, k = [], [], [], [], [], [], 0
    for a, b, m, d, *look in parts:
        v.append(a)
        f.append(b + k)
        n.append(m)
        c.append(np.clip(np.hstack([d, np.ones((len(d), 4 - d.shape[1]))]), 0, 1))
        uv.append(look[0] if len(look) == 2 else np.tile(BLANK, (len(a), 1)))
        finish.append(
            look[1] if len(look) == 2 else np.tile([0, 0, 0, look[0]], (len(a), 1))
        )
        k += len(a)
    return tuple(np.vstack(x) for x in (v, f, n, c, uv, finish))
