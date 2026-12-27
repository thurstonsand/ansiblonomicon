"""Chance's head, sculpted over his skull, and joined to the body of the generic dog. Metres, in the skull's own place on the standing dog.

The head is a distance field: rounded solids for skull, brow, cheeks, muzzle, lips and jaw that melt into each other. The body comes in as the same kind of field, read off the generic skin, so one smooth surface runs through both. Ears are separate sheets, because they have to fold.
"""

import numpy as np
from anatomy import NAPE, NECK, UP, unstretched
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
EYE = np.array([0.0330, 0.3495, 0.5817])
EYE_SIZE = 0.0120
GAZE = np.array([0.52, 1, 0.40])  # which way his left eye's opening faces
HOLLOW = np.array(
    [-0.0125, 0.0060, 0.0185]
)  # the middle of the scoop, from the eye: across, up and out
NOSE = np.array([0, 0.4510, 0.5570])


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


def nostril(p):
    """Distance to the hole in his nose, on the side where x is positive."""
    return np.minimum(
        oval(p, NOSE + [0.0078, 0.0040, -0.0020], (0.0040, 0.0060, 0.0044)),
        oval(p, NOSE + [0.0120, 0.0010, -0.0046], (0.0032, 0.0060, 0.0024)),
    )


def bare(p):
    """How far below the inner corner of his eye a point is, where the skin shows through: 1 at the corner, fading down the trough. For the side where x is positive."""
    gaze, across = unit(GAZE), unit((1, -0.52, 0.06))
    high = np.cross(across, gaze)
    d = p - EYE
    a, b = d @ across, d @ high
    run = np.clip(-(b + 0.002) / 0.030, 0, 1)
    aside = np.hypot(a + 0.0135 + 0.003 * run, np.maximum(b + 0.002, 0))
    return (
        (1 - run)
        * np.exp(-((aside / 0.0055) ** 2))
        * (np.linalg.norm(d, axis=-1) < 0.045)
    )


def lids(p, face):
    """His eye sits in a hollow between the brow and the bridge of the nose. Its opening is a drop with the point toward his nose, edged by a rolled rim, with a fold in the skin above it. Gives the face with all that worked in."""
    gaze, across = unit(GAZE), unit((1, -0.52, 0.06))
    high = np.cross(across, gaze)
    d = p - EYE
    a, b, c = d @ across, d @ high, d @ gaze
    # deepest above the inner corner, running down from it as a shallow trough
    face = carve(
        0.010,
        face,
        oval(p, EYE + HOLLOW @ [across, high, gaze], (0.0135, 0.0135, 0.0105)),
    )
    run = np.clip(-(b + 0.002) / 0.030, 0, 1)
    aside = np.hypot(
        a + 0.0125 + 0.004 * run, np.minimum(b + 0.032, 0) + np.maximum(b + 0.002, 0)
    )
    face = face + 0.0036 * (1 - run) * np.exp(-((aside / 0.0055) ** 2)) * (c > 0)
    face = melt(0.0075, face, np.linalg.norm(d, axis=-1) - EYE_SIZE * 1.06)
    # the opening, tipped down at the nose
    tip = np.radians(7)
    u, v = a * np.cos(tip) + b * np.sin(tip), b * np.cos(tip) - a * np.sin(tip)
    wide = np.where(u < 0, 1.00, 0.84) * EYE_SIZE
    t = np.clip(np.abs(u) / wide, 0, 1)
    tall = np.where(v > 0, 0.61, 0.46) * EYE_SIZE
    half = tall * (1 - t ** np.where(u < 0, 2.0, 2.2))
    out = np.where(t < 1, (np.abs(v) - half) * 0.8, np.hypot(np.abs(u) - wide, v))
    bump = lambda middle, width: np.exp(-(((out - middle) / width) ** 2)) * (c > 0)
    above = np.clip(v / 0.004, 0, 1) * np.clip(
        1.5 * (1 - (np.abs(u) / (wide * 1.05)) ** 2), 0, 1
    )
    face = face - 0.0011 * bump(0.0012, 0.0013) + 0.0014 * above * bump(0.0046, 0.0013)
    return carve(0.0010, face, np.maximum(out, -c))


def head(p):
    """Distance to the head and upper neck; both halves alike."""
    p = p * [1, 1, 1]
    p[..., 0] = np.abs(p[..., 0])
    skull = melt(
        0.018,
        oval(p, (0, 0.292, 0.5815), (0.053, 0.064, 0.0345)),
        oval(p, (0, 0.330, 0.5895), (0.041, 0.035, 0.0255)),
        oval(p, (0.036, 0.308, 0.562), (0.028, 0.052, 0.032)),
        oval(p, (0.032, 0.294, 0.539), (0.035, 0.050, 0.036)),
        limb(p, (0, 0.280, 0.555), NAPE - UP * NECK, 0.053, 0.076),
    )
    skull = skull + 0.0018 * np.clip((p[..., 1] - 0.24) / 0.03, 0, 1)
    brow = oval(p, (0.0260, 0.3425, 0.5965), (0.0170, 0.0125, 0.0095))
    under = oval(p, (0.0285, 0.3630, 0.5630), (0.0110, 0.0240, 0.0110))
    muzzle = melt(
        0.012,
        limb(p, (0, 0.345, 0.568), (0, 0.434, 0.5555), 0.0205, 0.0152),
        limb(p, (0.0128, 0.342, 0.550), (0.0092, 0.4290, 0.5415), 0.0230, 0.0174),
        limb(p, (0.0190, 0.345, 0.535), (0.0160, 0.4220, 0.5290), 0.0165, 0.0142),
    )
    jaw = melt(
        0.012,
        limb(p, (0.0125, 0.320, 0.531), (0.0045, 0.4080, 0.5180), 0.0175, 0.0095),
        limb(p, (0, 0.320, 0.529), (0, 0.4080, 0.5165), 0.0185, 0.0100),
    )
    face = melt(0.020, skull, melt(0.010, muzzle, under))
    face = melt(0.010, face, brow)
    face = melt(0.004, face, jaw)
    face = melt(
        0.0035,
        face,
        melt(
            0.004,
            oval(p, NOSE + [0, -0.0060, 0.0020], (0.0134, 0.0120, 0.0118)),
            oval(p, NOSE + [0.0086, -0.0060, -0.0035], (0.0097, 0.0110, 0.0098)),
        ),
    )
    # nostrils: a round hole that runs out and back to the side as a slit, like a comma
    face = carve(0.0012, face, nostril(p))
    # the groove down the front of the nose and on through the lip
    face = carve(
        0.0008,
        face,
        limb(p, NOSE + [0, 0.0065, 0.001], (0, 0.444, 0.531), 0.0011, 0.0013),
    )
    return lids(p, face)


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


# one paw: the knuckle, bend and tip of each toe, forward and up from the ball of the foot, and its thickness
TOES = [
    (0.0090, ((0.0000, 0.0300), (0.0190, 0.0285), (0.0350, 0.0125)), 0.0108),
    (0.0245, ((-0.0080, 0.0270), (0.0065, 0.0245), (0.0215, 0.0118)), 0.0104),
]


class Paw:
    """A foot with four arched toes, in the place the scan's foot had on the standing dog."""

    def __init__(self, ball, wrist, floor, k):
        self.ball = np.array([ball[0], ball[1], floor])
        self.wrist, self.k = (wrist - self.ball) / k, k

    def toes(self):
        for side in (-1, 1):
            for x, line, r in TOES:
                yield (
                    [
                        np.array([side * x * w, y, z])
                        for w, (y, z) in zip((0.80, 0.94, 1), line)
                    ],
                    r,
                )

    def field(self, p):
        """Distance to the foot, for points beside the standing dog."""
        q = (p - self.ball) / self.k
        toes = []
        for (a, b, c), r in self.toes():
            toes.append(
                melt(0.004, limb(q, a, b, r * 1.02, r), limb(q, b, c, r, r * 0.92))
            )
        foot = melt(
            0.010,
            oval(q, (0, -0.010, 0.0260), (0.0265, 0.0220, 0.0185)),
            oval(q, (0, -0.006, 0.0105), (0.0200, 0.0170, 0.0105)),
            limb(q, (0, -0.012, 0.030), self.wrist * 1.15, 0.0215, 0.0235),
        )
        front = toes[0]
        for t in toes[1:]:
            front = melt(0.0022, front, t)
        return melt(0.007, foot, front) * self.k

    def gone(self, p):
        """How much of the scan's own foot to clear away here, 0 to 1."""
        q = p - self.ball
        near = np.clip((0.090 - np.linalg.norm(q[..., :2], axis=-1)) / 0.015, 0, 1)
        return near * np.clip((0.080 * self.k - q[..., 2]) / 0.065, 0, 1)

    def claws(self, around=6):
        """Four short blunt nails, each a bent tube closed at its end."""
        v, f = [], []
        for (_, b, c), r in self.toes():
            way = unit(c - b)
            side = np.array([1.0, 0, 0])
            line, thick = (
                [c + way * r * 0.30 + [0, 0.001, 0.001]],
                [0.0032, 0.0031, 0.0027, 0.0018],
            )
            for lean, step in ((0.45, 0.0048), (0.75, 0.0040), (1.05, 0.0022)):
                line.append(
                    line[-1] + np.array([0, np.cos(lean), -np.sin(lean)]) * step
                )
            n = len(v)
            for i, (p, t) in enumerate(zip(line, thick)):
                on = unit(line[min(i + 1, 3)] - line[max(i - 1, 0)])
                up = np.cross(side, on)
                v += [
                    p + (side * np.cos(q) * 0.85 + up * np.sin(q)) * t
                    for q in np.arange(around) * 2 * np.pi / around
                ]
            v.append(line[-1] + unit(line[-1] - line[-2]) * 0.0010)
            for i in range(3):
                for j in range(around):
                    a, b2 = n + i * around + j, n + i * around + (j + 1) % around
                    f += [(a, b2, b2 + around), (a, b2 + around, a + around)]
            last = n + 3 * around
            f += [
                (last + j, last + (j + 1) % around, n + 4 * around)
                for j in range(around)
            ]
        v = np.array(v)
        v[:, 2] = np.maximum(v[:, 2], 0.0006)
        return self.ball + v * self.k, np.array(f)


def dog(v, f, paws):
    """Chance's whole skin as (vertices, triangles): the generic dog from the neck back, stockier, with this head and these feet on it. `paws` are (Paw, turn, shift) where the turn and shift carry a foot from standing to where it is in `v`."""
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.stack(
        [np.bincount(f.ravel(), np.repeat(c[:, k], 3), len(v)) for k in range(3)], 1
    )
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    up = unit((0, 0.080, 0.065))
    along = lambda p: (p - NAPE) @ up + NECK
    trunk = body(v, n)

    low = min(q.ball[2] for q, _, _ in paws)
    was = low + NECK * UP[2]
    bell = lambda x, middle, wide: np.exp(-(((x - middle) / wide) ** 2))

    def field(p):
        s = along(p)
        old = unstretched(p)
        x, y, z = old[..., 0], old[..., 1], old[..., 2]
        # a greyhound is narrow, tucked up behind the ribs and thin in the rump; he is none of those
        trunk_ = bell(z, 0.41, 0.115) * np.clip((0.24 - y) / 0.05, 0, 1)
        wider = 1 + trunk_ * (0.20 * bell(y, 0.06, 0.13) + 0.36 * bell(y, -0.10, 0.10))
        slim = p / np.stack([wider, np.ones_like(x), np.ones_like(x)], -1)
        slim[..., 2] += (
            (0.016 * bell(y, 0.06, 0.12) + 0.052 * bell(y, -0.105, 0.075))
            * np.clip((0.43 - z) / 0.1, 0, 1)
            * np.clip((0.085 - np.abs(x)) / 0.03, 0, 1)
        )
        up_leg = np.clip((0.37 - z) / 0.08, 0, 1) * np.clip(
            (z - was - 0.02) / 0.03, 0, 1
        )
        thigh = (
            bell(y, -0.20, 0.07) * bell(z, 0.33, 0.06) * np.clip(np.abs(x) / 0.04, 0, 1)
        )
        rest = (
            trunk(slim)
            - 0.0065 * up_leg
            - 0.0080 * thigh
            - 0.0100 * bell(s, -0.05, 0.05) * np.clip((z - 0.36) / 0.05, 0, 1)
            + 0.2 * np.clip(s / 0.05, 0, 1) ** 2
        )
        rest = melt(
            0.025,
            rest,
            oval(old, (0, -0.232, 0.325), (0.048, 0.038, 0.055)),
            oval(old, (0, -0.212, 0.420), (0.040, 0.036, 0.055)),
        )  # the scan is hollow between the thighs
        for paw, turn, shift in paws:
            stood = (p - shift) @ turn
            if np.abs(stood[..., 0] - paw.ball[0]).min() > 0.09:
                continue
            rest = np.where(
                np.linalg.norm(stood - paw.ball, axis=-1) < 0.16,
                melt(0.010, rest + 0.08 * paw.gone(stood), paw.field(stood)),
                rest,
            )
        return np.where(
            s > -0.09,
            melt(0.022, rest, head(p) + 0.05 * np.clip((-0.045 - s) / 0.05, 0, 1)),
            rest,
        )

    wide = np.abs(v[:, 0]).max() + 0.02
    steps = lambda *spans: np.unique(
        np.concatenate([np.arange(a, b, h) for a, b, h in spans]).round(5)
    )
    return surface(
        field,
        steps(
            (-wide, -0.050, 0.0020),
            (-0.050, -0.018, 0.0010),
            (-0.018, 0.018, 0.0012),
            (0.018, 0.050, 0.0010),
            (0.050, wide, 0.0020),
        ),
        steps(
            (v[:, 1].min() - 0.02, 0.31, 0.0027),
            (0.31, 0.336, 0.0020),
            (0.336, 0.372, 0.0010),
            (0.372, 0.43, 0.0020),
            (0.43, 0.46, 0.0013),
        ),
        steps(
            (low - 0.02, low + 0.06, 0.0018),
            (low + 0.06, 0.49, 0.0032),
            (0.49, 0.565, 0.0021),
            (0.565, 0.602, 0.0010),
            (0.602, 0.68, 0.0021),
        ),
    )


def ball(center, r, across=64, rings=48):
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
            (0.0380, 0.280, 0.5960),
            (0.0600, 0.278, 0.6050),
            (0.0790, 0.284, 0.5910),
            (0.0850, 0.292, 0.5640),
            (0.0850, 0.298, 0.5330),
            (0.0820, 0.303, 0.5010),
        ],
        [
            (-0.25, 1, 0.10),
            (-0.35, 1, 0.08),
            (-0.5, 1, 0),
            (-0.6, 1, 0),
            (-0.6, 1, 0),
            (-0.6, 1, 0),
        ],
    ),
    # pricked: he lifts the root and turns the flap to the front, and the rest falls from there
    "pricked": (
        [
            (0.0360, 0.282, 0.5980),
            (0.0540, 0.285, 0.6165),
            (0.0765, 0.292, 0.6150),
            (0.0885, 0.301, 0.5910),
            (0.0900, 0.308, 0.5600),
            (0.0870, 0.313, 0.5280),
        ],
        [
            (-0.35, 1, 0.10),
            (-0.55, 1, 0.08),
            (-0.8, 1, 0),
            (-0.9, 1, 0),
            (-0.9, 1, 0),
            (-0.9, 1, 0),
        ],
    ),
    # held straight out, for painting both of its faces
    "spread": (
        [(0.0380 + 0.0262 * i, 0.280 + 0.002 * i, 0.5960) for i in range(6)],
        [(-0.05, 1, 0)] * 6,
    ),
}
LONG, WIDE = 22, 17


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


def ear(side, spread=0.0, pricked=0.0):
    """One ear as (vertices, triangles, how far up, how far inside)."""
    shares = {"hanging": 1 - spread - pricked, "spread": spread, "pricked": pricked}
    line, ways = (
        sum(k * np.array(EARS[n][i], float) for n, k in shares.items()) for i in (0, 1)
    )
    u = np.linspace(0, 1, LONG)
    knots = np.linspace(0, 1, len(line))
    mid, way = CubicSpline(knots, line)(u), CubicSpline(knots, ways)(u)
    along = np.gradient(mid, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    way -= along * np.einsum("ij,ij->i", way, along)[:, None]
    way /= np.linalg.norm(way, axis=1)[:, None]
    half = np.interp(
        u,
        [0, 0.12, 0.3, 0.55, 0.72, 0.81, 0.857, 0.905, 0.952, 1],
        [
            0.0290,
            0.0325,
            0.0345,
            0.0335,
            0.0290,
            0.0245,
            0.0215,
            0.0180,
            0.0130,
            0.0050,
        ],
    )
    t = np.linspace(-1, 1, WIDE)
    sheet = mid[:, None] + way[:, None] * (t[None] * half[:, None])[..., None]
    v = thick(sheet)
    f = woven(LONG, WIDE)
    if side < 0:
        v, f = v * [-1, 1, 1], f[:, ::-1]
    inside = np.append(np.zeros(LONG * WIDE), np.tile(1 - np.abs(t) ** 6, LONG))
    return v, f, np.tile(np.repeat(u, WIDE), 2), inside


def thick(sheet, side=1):
    """Both faces of a flap from its middle surface, the furry one first."""
    long, wide = sheet.shape[:2]
    out = np.cross(np.gradient(sheet, axis=0), np.gradient(sheet, axis=1)) * side
    out /= np.maximum(np.linalg.norm(out, axis=2), 1e-9)[..., None]
    t = np.linspace(-1, 1, wide)
    half = (
        0.0030
        * np.sqrt(np.clip(1.02 - t**2, 0, 1))[None]
        * np.interp(np.linspace(0, 1, long), [0, 0.85, 1], [1.3, 1, 0.6])[:, None]
    )[..., None]
    return np.concatenate(
        [(sheet + out * half).reshape(-1, 3), (sheet - out * half).reshape(-1, 3)]
    )


def draped(v, side, solid, planes, size, pricked=0.0, rounds=500, near=0.0060):
    """An ear let go: it hangs from its root like heavy felt, over whatever it touches. `v` is the ear as his head carries it, `solid` a tree of what it may fall on."""
    n = LONG * WIDE
    sheet = (v[:n] + v[n:]) / 2
    at = np.arange(n).reshape(LONG, WIDE)
    # its edges are longer than its middle, so they wave and curl instead of lying flat
    far = np.repeat(np.linspace(0, 1, LONG), WIDE)
    across = np.tile(np.linspace(-1, 1, WIDE), LONG)
    full = 1 + 0.09 * np.sin(np.pi * np.minimum(far / 0.9, 1)) * np.abs(across) ** 3
    links = []
    for a, b, stiff in (
        (at[1:], at[:-1], 1.0),
        (at[:, 1:], at[:, :-1], 1.0),
        (at[1:, 1:], at[:-1, :-1], 0.7),
        (at[1:, :-1], at[:-1, 1:], 0.7),
        (at[2:], at[:-2], 0.5),
        (at[:, 2:], at[:, :-2], 0.6),
        (at[4:], at[:-4], 0.15),
        (at[:, 4:], at[:, :-4], 0.4),
    ):
        links.append(
            (
                a.ravel(),
                b.ravel(),
                np.linalg.norm(sheet[a.ravel()] - sheet[b.ravel()], axis=1)
                * (full[a.ravel()] + full[b.ravel()])
                / 2,
                stiff,
            )
        )
    # gristle stands an ear out from his skull before it falls, but cannot hold it up when he lies on his side
    stands = unit(sheet[at[3, WIDE // 2]] - sheet[at[0, WIDE // 2]])[2]
    held = ((2 if stands > 0.5 else 4) + round(4 * pricked)) * WIDE
    p, before, home = sheet.copy(), sheet.copy(), sheet[:held].copy()
    # a soft fold runs down the middle from the root, and what lies under it holds it up
    fold = np.exp(-(((across - 0.15) / 0.38) ** 2)) * np.sin(
        np.pi * np.minimum(far / 0.95, 1)
    )
    gap, low = near * size * (1 + 1.6 * fold), near * size * 0.6
    for _ in range(rounds):
        speed = (p - before) * 0.94
        before = p.copy()
        p = p + speed + np.array([0, 0, -0.00016])
        for _ in range(6):
            for a, b, length, stiff in links:
                d = p[a] - p[b]
                far = np.linalg.norm(d, axis=1)
                d *= (0.5 * stiff * (1 - length / np.maximum(far, 1e-9)))[:, None]
                total = np.zeros_like(p)
                count = np.maximum(
                    np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1
                )
                np.add.at(total, a, -d)
                np.add.at(total, b, d)
                p += total / count[:, None] * 1.6
            p[:held] = home
        for i in range(held, n):
            c, normal, _, d = solid.find_nearest(p[i], 0.03)
            if c is None:
                continue
            c, normal = np.array(c), np.array(normal)
            out = (p[i] - c) @ normal
            if out < gap[i] and (out > 0 or d < 0.022):
                p[i] += normal * (gap[i] - out)
                before[i] = p[i] - (p[i] - before[i]) * 0.3
        for point, normal in planes:
            p -= np.outer(np.minimum((p - point) @ normal - low, 0), normal)
    p = p.reshape(LONG, WIDE, 3)
    for _ in range(6):
        q = np.pad(p, ((1, 1), (1, 1), (0, 0)), "reflect", reflect_type="odd")
        around = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4
        p[2:] += 0.5 * (around - p)[2:]
    return thick(p, side)
