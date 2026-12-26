"""Chance's collar: brown webbing with a brass buckle, buckled round his neck after it has taken its pose, with the coat pressed flat under it."""

import numpy as np
from coat import srgb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import ConvexHull
from shape import about, unit

WIDE, THICK, SNUG = 0.023, 0.0026, 0.0036  # metres; SNUG is the pressed coat under it
RAYS = 72


class Collar:
    def __init__(self, animal, skin, frames, buckle=325):
        """`buckle` is its place round the neck in degrees: 0 his right, 90 his throat, 270 his nape."""
        rig = animal.rig
        turn, _, self.size = frames
        bare = animal.f[(animal.pinna[animal.f] == 0).all(1)]
        self.tree = BVHTree.FromPolygons(skin.tolist(), bare.tolist())
        at = lambda n: animal.poser.carry(frames, rig.index[n], rig.pivot[rig.index[n]])
        low, high, r = at("c6"), at("c2"), turn[rig.index["c4"]]
        self.angles = np.arange(RAYS) * 2 * np.pi / RAYS
        # a loop slides to where the neck is thinnest
        best = None
        for along in np.linspace(0.05, 0.60, 9):
            for tilt in (-24, -12, 0, 12, 24):
                side = r @ np.array([1.0, 0, 0])
                way = unit(high - low)
                way = about(unit(side), np.radians(tilt)) @ way
                side = unit(side - way * (side @ way))
                middle = (
                    low
                    + (high - low) * along
                    + r @ np.array([0, 0.012, -0.012]) * self.size
                )
                self.place(middle, way, side)
                loop = self.loop(0)
                if loop is None:
                    continue
                cost = (
                    np.linalg.norm(loop - np.roll(loop, 1, 0), axis=1).sum()
                    + 0.0003 * abs(tilt)
                    + 0.10 * abs(along - 0.25)
                )
                if best is None or cost < best[0]:
                    c = loop.mean(0)
                    best = cost, middle + side * c[0] + self.down * c[1], way, side
        self.place(*best[1:])
        half = WIDE / 2 * self.size
        self.stations = np.array([-half, 0, half])
        snug = SNUG * self.size
        rows = [self.reach(h) + snug for h in self.stations]
        rows[0], rows[2] = (
            np.maximum(q, rows[1] - 0.004 * self.size) for q in (rows[0], rows[2])
        )
        self.inner = np.array(rows)
        self.buckle = np.radians(buckle)

    def place(self, middle, way, side):
        self.middle, self.way, self.side, self.down = (
            middle,
            way,
            side,
            np.cross(way, side),
        )

    def spokes(self, angles):
        return np.outer(np.cos(angles), self.side) + np.outer(np.sin(angles), self.down)

    def loop(self, h):
        """Where the skin is all round the neck at height `h`, in the loop's own plane."""
        out = []
        for a, way in zip(self.angles, self.spokes(self.angles)):
            d = self.tree.ray_cast(
                Vector(self.middle + self.way * h), Vector(way), 0.14
            )[3]
            if d is not None:
                out.append((d * np.cos(a), d * np.sin(a)))
        return np.array(out) if len(out) > RAYS * 0.6 else None

    def reach(self, h):
        """How far out a band pulled round the neck at height `h` stands at each angle: it bridges hollows."""
        loop = self.loop(h)
        hull = loop[ConvexHull(loop).vertices]
        a = np.arctan2(hull[:, 1], hull[:, 0])
        order = np.argsort(a)
        a, hull = a[order], hull[order]
        p, q = hull, np.roll(hull, -1, 0)
        i = (np.searchsorted(a, (self.angles + np.pi) % (2 * np.pi) - np.pi) - 1) % len(
            a
        )
        way = np.stack([np.cos(self.angles), np.sin(self.angles)], 1)
        e = q[i] - p[i]
        cross = lambda x, y: x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]
        r = cross(p[i], e) / cross(way, e)
        for _ in range(3):
            r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
        return r

    def under(self, angle, h):
        """The radius of the band's inner face."""
        x = np.asarray(angle) % (2 * np.pi) / (2 * np.pi) * RAYS
        i, t = np.floor(x).astype(int) % RAYS, x % 1
        rows = self.inner[:, i] * (1 - t) + self.inner[:, (i + 1) % RAYS] * t
        s = np.clip(np.asarray(h) / self.stations[2], -1, 1)
        return np.where(
            s < 0, rows[1] + (rows[0] - rows[1]) * -s, rows[1] + (rows[2] - rows[1]) * s
        )

    def on(self, angle, h, out):
        """Points `out` above the band's inner face."""
        angle, h = np.broadcast_arrays(np.atleast_1d(np.asarray(angle, float)), h)
        return (
            self.middle
            + self.spokes(angle) * (self.under(angle, h) + out)[:, None]
            + np.outer(h, self.way)
        )

    def pressed(self, p):
        """Coat, or whatever else `p` is, held down where the band crosses it and springing back beside it."""
        d = p - self.middle
        h = d @ self.way
        x, y = d @ self.side, d @ self.down
        r = np.hypot(x, y)
        angle = np.arctan2(y, x)
        beside = np.maximum(np.abs(h) - WIDE / 2 * self.size, 0)
        most = self.under(angle, h) - 0.0004 + 0.9 * beside
        hit = (beside < 0.02 * self.size) & (r > most) & (r < most + 0.035 * self.size)
        return p - self.spokes(angle) * np.where(hit, r - most, 0)[:, None]

    def band(self, around=RAYS):
        half, k = WIDE / 2 * self.size, THICK * self.size
        turn = np.arange(around) * 2 * np.pi / around
        ring = [
            (-half, 0),
            (-half * 1.0, k * 0.7),
            (-half * 0.86, k),
            (0, k),
            (half * 0.86, k),
            (half, k * 0.7),
            (half, 0),
        ]
        v = np.vstack([self.on(turn, h, o) for h, o in ring])
        f = []
        for a in range(len(ring)):
            b = (a + 1) % len(ring)
            for i in range(around):
                j = (i + 1) % around
                f += [
                    (a * around + i, a * around + j, b * around + j),
                    (a * around + i, b * around + j, b * around + i),
                ]
        return outward(v, np.array(f), np.tile(srgb(58, 46, 36), (len(v), 1)))

    def brass(self, around=8):
        """The buckle: a frame with rounded corners that follows the band, and its pin."""
        reach = self.under(self.buckle, 0)
        r = 0.0021 * self.size
        long, tall = 0.0165 * self.size, (WIDE / 2 + 0.0035) * self.size
        t = np.linspace(0, 2 * np.pi, 21)[:-1]
        bend = lambda x: np.sign(x) * np.abs(x) ** 0.35
        frame = self.on(
            self.buckle + bend(np.cos(t)) * long / reach,
            bend(np.sin(t)) * tall,
            THICK * self.size + r,
        )
        pin = self.on(
            self.buckle + np.linspace(-1, 1.05, 5) * long / reach,
            np.zeros(5),
            THICK * self.size + r * 2.2,
        )
        v, f = [], []
        for line, closed, thick in ((frame, True, r), (pin, False, r * 0.75)):
            n, m = sum(map(len, v)), len(line)
            ahead = np.roll(line, -1, 0) - np.roll(line, 1, 0)
            if not closed:
                ahead[0], ahead[-1] = line[1] - line[0], line[-1] - line[-2]
            ahead /= np.linalg.norm(ahead, axis=1)[:, None]
            a = line - self.middle
            a -= ahead * np.einsum("ij,ij->i", a, ahead)[:, None]
            a /= np.linalg.norm(a, axis=1)[:, None]
            b = np.cross(ahead, a)
            q = np.arange(around) * 2 * np.pi / around
            v.append(
                (
                    line[:, None]
                    + thick
                    * (
                        a[:, None] * np.cos(q)[:, None]
                        + b[:, None] * np.sin(q)[:, None]
                    )
                ).reshape(-1, 3)
            )
            for i in range(m if closed else m - 1):
                for j in range(around):
                    c, d = n + i * around + j, n + i * around + (j + 1) % around
                    e, g = (
                        n + (i + 1) % m * around + j,
                        n + (i + 1) % m * around + (j + 1) % around,
                    )
                    f += [(c, d, g), (c, g, e)]
        v = np.vstack(v)
        return outward(v, np.array(f), np.tile(srgb(212, 172, 84), (len(v), 1)))


def outward(v, f, color):
    """Turns a closed surface right side out."""
    w = v - v.mean(0)
    volume = np.einsum("ij,ij->i", w[f[:, 0]], np.cross(w[f[:, 1]], w[f[:, 2]])).sum()
    return v, f if volume > 0 else f[:, ::-1], color
