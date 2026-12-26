"""Chance's head, sculpted over his skull, and joined to the body of the generic dog. Metres, in the skull's own place on the standing dog.

The head is a distance field: rounded solids for skull, brow, cheeks, muzzle, lips and jaw that melt into each other. The body comes in as the same kind of field, read off the generic skin, so one smooth surface runs through both. Ears are separate sheets, because they have to fold.
"""

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
EYE = np.array([0.0318, 0.3480, 0.5815])
EYE_SIZE = 0.0118
NOSE = np.array([0, 0.4490, 0.5600])


def oval(p, c, r):
    q = (p - np.asarray(c)) / np.asarray(r)
    k = np.linalg.norm(q, axis=-1)
    return k * (k - 1) / np.maximum(np.linalg.norm(q / np.asarray(r), axis=-1), 1e-9)


def limb(p, a, b, ra, rb, flat=1.0):
    """A rounded cone from a to b. `flat` below 1 squeezes it across."""
    s = np.array([1 / flat, 1, 1])
    p, a, b = p * s, np.asarray(a) * s, np.asarray(b) * s
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return (
        np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
    ) * min(flat, 1)


def melt(k, *fields):
    """Union with a fillet of about `k` metres."""
    out = fields[0]
    for f in fields[1:]:
        h = np.clip(0.5 + 0.5 * (f - out) / k, 0, 1)
        out = f * (1 - h) + out * h - k * h * (1 - h)
    return out


def carve(k, a, b):
    return -melt(k, -a, b)


def head(p):
    """Distance to the head and upper neck; both halves alike."""
    p = p * [1, 1, 1]
    p[..., 0] = np.abs(p[..., 0])
    skull = melt(
        0.018,
        oval(p, (0, 0.298, 0.596), (0.053, 0.064, 0.040)),
        oval(p, (0, 0.332, 0.597), (0.042, 0.040, 0.027)),
        oval(p, (0.036, 0.312, 0.566), (0.026, 0.050, 0.031)),
        oval(p, (0.026, 0.290, 0.545), (0.030, 0.044, 0.034)),
        limb(p, (0, 0.285, 0.565), (0, 0.205, 0.500), 0.050, 0.066),
    )
    brow = oval(p, (0.0275, 0.3440, 0.5985), (0.0155, 0.0150, 0.0110))
    under = oval(p, (0.0310, 0.3580, 0.5670), (0.0130, 0.0200, 0.0110))
    muzzle = melt(
        0.012,
        limb(p, (0, 0.345, 0.578), (0, 0.434, 0.5600), 0.0225, 0.0165),
        limb(p, (0.0165, 0.342, 0.554), (0.0105, 0.426, 0.5450), 0.0255, 0.0180),
        limb(p, (0.0240, 0.345, 0.535), (0.0120, 0.420, 0.5320), 0.0190, 0.0130),
    )
    jaw = melt(
        0.012,
        limb(p, (0.0140, 0.320, 0.532), (0.0055, 0.4120, 0.5190), 0.0190, 0.0100),
        limb(p, (0, 0.320, 0.530), (0, 0.4120, 0.5175), 0.0200, 0.0105),
    )
    face = melt(0.020, skull, melt(0.010, muzzle, under))
    face = melt(0.010, face, brow)
    face = melt(0.004, face, jaw)
    face = melt(
        0.0035, face, oval(p, NOSE - [0, 0.0045, 0.0005], (0.0175, 0.0130, 0.0135))
    )
    # nostrils: a round hole that runs out to the side as a slit
    hole = np.minimum(
        oval(p, NOSE + [0.0072, 0.0060, 0.0000], (0.0040, 0.0050, 0.0042)),
        oval(p, NOSE + [0.0135, 0.0010, -0.0035], (0.0040, 0.0055, 0.0015)),
    )
    face = carve(0.0015, face, hole)
    # lids over the eyeball, then the opening between them
    gaze, across = unit((0.52, 1, 0.12)), unit((1, -0.52, -0.10))
    high = np.cross(across, gaze)
    d = p - EYE
    a, b, c = d @ across, d @ high, d @ gaze
    face = melt(0.008, face, np.linalg.norm(d, axis=-1) - EYE_SIZE * 1.09)
    almond = np.hypot(a / (EYE_SIZE * 0.80), (b + 0.12 * a) / (EYE_SIZE * 0.60)) - 1
    face = carve(0.0015, face, np.maximum(almond * EYE_SIZE * 0.6, -c))
    return face


def body(points, turned):
    """A field read off a surface given as points and normals: each spot asks its nearest few how far out it is."""
    tree = cKDTree(points)

    def field(p):
        flat = p.reshape(-1, 3)
        d, i = tree.query(flat, 10, workers=-1)
        w = np.exp(-((d / (d[:, :1] + 0.004)) ** 2))
        far = np.einsum("nkj,nkj->nk", flat[:, None] - points[i], turned[i])
        near = (w * far).sum(1) / w.sum(1)
        return np.where(d[:, 0] > 0.02, np.sign(near) * d[:, 0], near).reshape(
            p.shape[:-1]
        )

    return field


def dog(v, f):
    """Chance's whole skin as (vertices, triangles): the generic dog from the neck back, heavier, with this head on it."""
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.stack(
        [np.bincount(f.ravel(), np.repeat(c[:, k], 3), len(v)) for k in range(3)], 1
    )
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    up = unit((0, 0.080, 0.065))
    along = lambda p: (p - np.array([0, 0.205, 0.500])) @ up
    trunk = body(v, n)

    def field(p):
        s = along(p)
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        barrel = np.exp(-(((y - 0.01) / 0.20) ** 2) - ((z - 0.40) / 0.10) ** 2)
        slim = p / np.stack([1 + 0.20 * barrel, np.ones_like(x), np.ones_like(x)], -1)
        slim[..., 2] += (
            (0.022 + 0.030 * np.exp(-(((y + 0.10) / 0.07) ** 2)))
            * barrel
            * np.clip((0.42 - z) / 0.1, 0, 1)
        )
        legs = np.clip((0.34 - z) / 0.06, 0, 1) * np.clip((z - 0.13) / 0.04, 0, 1)
        feet = np.clip((v[:, 2].min() + 0.075 - z) / 0.03, 0, 1)
        feet = feet * np.where(y > 0, 1, 0.2)  # his hind toes would close up
        rest = (
            trunk(slim)
            - 0.0045 * legs
            - 0.0040 * feet
            + 0.2 * np.clip(s / 0.05, 0, 1) ** 2
        )
        rest = melt(
            0.025,
            rest,
            oval(p, (0, -0.232, 0.325), (0.048, 0.038, 0.055)),
            oval(p, (0, -0.212, 0.420), (0.036, 0.034, 0.055)),
        )  # the scan is hollow between the thighs
        return np.where(s > -0.09, melt(0.022, rest, head(p)), rest)

    wide = np.abs(v[:, 0]).max() + 0.02
    steps = lambda *spans: np.unique(
        np.concatenate([np.arange(a, b, h) for a, b, h in spans]).round(5)
    )
    return surface(
        field,
        steps((-wide, wide, 0.0027)),
        steps((v[:, 1].min() - 0.02, 0.31, 0.0036), (0.31, 0.475, 0.0020)),
        steps((v[:, 2].min() - 0.02, 0.49, 0.0032), (0.49, 0.68, 0.0021)),
    )


def ball(center, r, across=40, rings=24):
    t, q = np.linspace(0, np.pi, rings + 1), np.arange(across) * 2 * np.pi / across
    v = np.stack(
        [
            np.outer(np.sin(t), np.cos(q)),
            np.outer(np.cos(t), np.ones(across)),
            np.outer(np.sin(t), np.sin(q)),
        ],
        -1,
    ).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(rings), np.arange(across), indexing="ij")
    a, b = i * across + j, i * across + (j + 1) % across
    return center + v * r, np.concatenate(
        [
            np.stack([a, b, b + across], -1).reshape(-1, 3),
            np.stack([a, b + across, a + across], -1).reshape(-1, 3),
        ]
    )


def surface(field, xs, ys, zs):
    """The zero surface of a field on a grid of uneven steps, as vertices and triangles (surface nets: one vertex in each cell it passes through)."""
    g = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), -1)
    s = np.stack([field(g[i : i + 1])[0] for i in range(len(xs))])
    shape = np.array(s.shape) - 1
    total, count = np.zeros((*shape, 3)), np.zeros(shape)
    corner = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    cut = lambda c: tuple(slice(o, o + n) for o, n in zip(c, shape))
    for a in corner:
        for axis in range(3):
            if a[axis]:
                continue
            b = a.copy()
            b[axis] = 1
            u, v = s[cut(a)], s[cut(b)]
            hit = (u < 0) != (v < 0)
            t = np.where(hit, u / np.where(hit, u - v, 1), 0)[..., None]
            total += np.where(hit[..., None], g[cut(a)] * (1 - t) + g[cut(b)] * t, 0)
            count += hit
    here = count > 0
    number = np.full(shape, -1)
    number[here] = np.arange(here.sum())
    v = total[here] / count[here][:, None]
    quads = []
    for axis in range(3):
        b, c = (axis + 1) % 3, (axis + 2) % 3
        lo = [slice(None)] * 3
        hi = [slice(None)] * 3
        lo[axis], hi[axis] = slice(0, -1), slice(1, None)
        u, w = s[tuple(lo)] < 0, s[tuple(hi)] < 0
        at = np.argwhere(u != w)
        at = at[
            (at[:, b] > 0)
            & (at[:, c] > 0)
            & (at[:, b] < shape[b])
            & (at[:, c] < shape[c])
        ]
        eb, ec = np.eye(3, dtype=int)[[b, c]]
        q = np.stack(
            [number[tuple(k.T)] for k in (at - eb - ec, at - ec, at, at - eb)], 1
        )
        inward = u[tuple(at.T)]
        q[~inward] = q[~inward][:, ::-1]
        quads.append(q)
    q = np.concatenate(quads)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    # specks where two fields nearly met are dropped
    piece = connected_components(
        coo_matrix(
            (np.ones(f.size), (f.ravel(), np.roll(f, 1, 1).ravel())),
            shape=(len(v),) * 2,
        ),
        False,
    )[1]
    keep = piece == np.bincount(piece).argmax()
    return v[keep], (np.cumsum(keep) - 1)[f[keep[f[:, 0]]]]


# ---- ears ----

# the middle line of his left ear (x mirrored for the right), root to tip, and which way its width runs at each point
EARS = {
    "hanging": (
        [
            (0.036, 0.280, 0.622),
            (0.052, 0.288, 0.624),
            (0.062, 0.298, 0.606),
            (0.066, 0.306, 0.577),
            (0.065, 0.311, 0.545),
            (0.061, 0.314, 0.514),
        ],
        [
            (-0.10, 1.0, 0.10),
            (-0.05, 1, 0.05),
            (0, 1, 0),
            (0, 1, 0),
            (0, 1, 0.05),
            (0, 1, 0.1),
        ],
    ),
    # turned inside out over his neck, as he sleeps on the couch
    "flipped": (
        [
            (0.036, 0.280, 0.622),
            (0.054, 0.264, 0.633),
            (0.071, 0.241, 0.630),
            (0.083, 0.215, 0.618),
            (0.090, 0.188, 0.602),
            (0.092, 0.163, 0.585),
        ],
        [
            (-0.10, 1.0, 0.10),
            (-0.35, 0.80, 0.15),
            (-0.60, 0.50, 0.45),
            (-0.68, 0.35, 0.55),
            (-0.68, 0.30, 0.60),
            (-0.68, 0.30, 0.60),
        ],
    ),
}
LONG, WIDE = 16, 13


def woven(long, wide):
    """Triangles of a thin flap: a grid of long by wide vertices, then the same grid for its other face, closed round the rim."""
    n, f = long * wide, []
    at = lambda i, j: i * wide + j
    for i in range(long - 1):
        for j in range(wide - 1):
            q = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            f += [
                (q[0], q[1], q[2]),
                (q[0], q[2], q[3]),
                (n + q[0], n + q[2], n + q[1]),
                (n + q[0], n + q[3], n + q[2]),
            ]
    rim = (
        [at(i, 0) for i in range(long)]
        + [at(long - 1, j) for j in range(1, wide)]
        + [at(i, wide - 1) for i in range(long - 2, -1, -1)]
        + [at(0, j) for j in range(wide - 2, 0, -1)]
    )
    for p, q in zip(rim, rim[1:] + rim[:1]):
        f += [(p, n + p, n + q), (p, n + q, q)]
    return np.array(f)


def ear(side, flip=0.0):
    """One ear as (vertices, triangles, how far up, whether inside). `flip` 0 hangs beside his cheek, 1 is thrown back to show the lining."""
    (a, wa), (b, wb) = EARS["hanging"], EARS["flipped"]
    line = np.array(a) * (1 - flip) + np.array(b) * flip
    ways = np.array(wa, float) * (1 - flip) + np.array(wb) * flip
    u = np.linspace(0, 1, LONG)
    knots = np.linspace(0, 1, len(line))
    mid, way = CubicSpline(knots, line)(u), CubicSpline(knots, ways)(u)
    along = np.gradient(mid, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    way -= along * np.einsum("ij,ij->i", way, along)[:, None]
    way /= np.linalg.norm(way, axis=1)[:, None]
    out = np.cross(along, way)  # the furry side
    half = np.interp(
        u,
        [0, 0.15, 0.35, 0.6, 0.8, 0.92, 0.97, 1],
        [0.021, 0.028, 0.0330, 0.0345, 0.0310, 0.0215, 0.0135, 0.004],
    )
    t = np.linspace(-1, 1, WIDE)
    cup = 0.22 * (1 - 0.5 * u)[:, None] * t[None] ** 2 * half[:, None]
    sheet = (
        mid[:, None]
        + way[:, None] * (t[None] * half[:, None])[..., None]
        - out[:, None] * cup[..., None]
    )
    thick = (
        0.0019
        * np.sqrt(np.clip(1.02 - t**2, 0, 1))[None]
        * np.interp(u, [0, 0.85, 1], [1.6, 1, 0.4])[:, None]
    )
    front, back = (
        sheet + out[:, None] * thick[..., None],
        sheet - out[:, None] * thick[..., None],
    )
    v = np.concatenate([front.reshape(-1, 3), back.reshape(-1, 3)])
    n, f = LONG * WIDE, woven(LONG, WIDE)
    e = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    if e @ out[0] < 0:
        f = f[:, ::-1]
    v = v * [side, 1, 1]
    if side < 0:
        f = f[:, ::-1]
    return (
        v,
        f,
        np.tile(np.repeat(u, WIDE), 2),
        np.append(np.zeros(n), np.tile(1 - np.abs(t) ** 6, LONG)),
    )
