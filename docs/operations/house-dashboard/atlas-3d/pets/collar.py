"""Their collars, buckled round the neck after it has taken its pose, with the coat pressed flat under them: Chance's brown webbing with a brass buckle, and Mochi's orange band with a round charm and a tag."""

from dataclasses import dataclass

import numpy as np
from coat import srgb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import ConvexHull
from shape import about, unit

RAYS = 72
BRASS, STEEL = srgb(212, 172, 84), srgb(150, 146, 136)
ORANGE, AMBER, WHITE = srgb(226, 104, 22), srgb(246, 158, 62), srgb(240, 236, 228)


@dataclass
class Band:
    """A collar's strap, in metres on the standing animal."""

    wide: float
    thick: float
    snug: float  # the pressed coat under it
    color: np.ndarray


BANDS = {
    "chance": Band(0.023, 0.0026, 0.0036, srgb(58, 46, 36)),
    "mochi": Band(0.012, 0.0018, 0.0024, ORANGE),
}


class Collar:
    def __init__(self, animal, skin, frames, planes):
        """Places round the neck are angles: 0 his right, 90 his throat, 180 his left, 270 his nape."""
        rig, self.who, self.planes = animal.rig, animal.who, planes
        self.strap = BANDS[self.who]
        turn, _, self.size = frames
        # it goes round his neck under a tucked chin, never round the face
        neck = (animal.pinna == 0) & (animal.weights[:, rig.index["head"]] < 0.5)
        self.tree = BVHTree.FromPolygons(
            skin.tolist(), animal.f[neck[animal.f].all(1)].tolist()
        )
        self.body = BVHTree.FromPolygons(skin.tolist(), animal.f.tolist())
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
                    + r @ np.array([0, 0.0063, -0.0063]) * animal.scale * self.size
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
        half = self.strap.wide / 2 * self.size
        self.stations = np.array([-half, 0, half])
        snug = self.strap.snug * self.size
        rows = [self.reach(h) + snug for h in self.stations]
        rows[0], rows[2] = (
            np.maximum(q, rows[1] - 0.004 * self.size) for q in (rows[0], rows[2])
        )
        self.inner = np.array(rows)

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
        beside = np.maximum(np.abs(h) - self.strap.wide / 2 * self.size, 0)
        most = self.under(angle, h) - 0.0004 + 0.9 * beside
        hit = (beside < 0.02 * self.size) & (r > most) & (r < most + 0.035 * self.size)
        return p - self.spokes(angle) * np.where(hit, r - most, 0)[:, None]

    def band(self, around=RAYS):
        half, k = self.strap.wide / 2 * self.size, self.strap.thick * self.size
        turn = np.arange(around) * 2 * np.pi / around
        ring = [
            (-half, 0),
            (-half * 1.0, k * 0.7),
            (-half * 0.86, k),
            (0, k),
            (half * 0.86, k),
            (half, k * 0.7),
            (half, 0),
            (0, 0),  # or its underside would cut through where the neck dips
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
        return outward(v, np.array(f), self.strap.color)

    def parts(self, around=RAYS, fine=8):
        """Everything he wears, as (vertices, triangles, colors, roughness)."""
        worn = [(*self.band(around), 0.7)]
        if self.who == "chance":
            worn += [(*self.buckle(fine), 0.3)]
        else:
            worn += [
                (*self.charm(4 * fine), 0.45),
                *((*p, 0.35) for p in self.tag(fine)),
            ]
        return worn

    def buckle(self, fine, angle=325):
        """A brass frame with rounded corners that follows the band, and its pin."""
        angle = np.radians(angle)
        reach = self.under(angle, 0)
        thick = self.strap.thick * self.size
        r = 0.0021 * self.size
        long, tall = 0.0165 * self.size, (self.strap.wide / 2 + 0.0035) * self.size
        t = np.linspace(0, 2 * np.pi, 21)[:-1]
        bend = lambda x: np.sign(x) * np.abs(x) ** 0.35
        frame = self.on(
            angle + bend(np.cos(t)) * long / reach, bend(np.sin(t)) * tall, thick + r
        )
        pin = self.on(
            angle + np.linspace(-1, 1.05, 5) * long / reach,
            np.zeros(5),
            thick + r * 2.2,
        )
        a, f = wire(frame, r, fine, True, self.middle)
        b, g = wire(pin, r * 0.75, fine, False, self.middle)
        return outward(np.vstack([a, b]), np.vstack([f, g + len(a)]), BRASS)

    def charm(self, around, angle=150):
        """An orange disc with a scalloped edge and a white middle, flat against the band."""
        angle = np.radians(angle)
        out = unit(self.spokes([angle])[0])
        rings = (  # radius and height in millimetres, how scalloped, color
            (13.0, 0.0, 1, ORANGE),
            (13.5, 1.6, 1, ORANGE),
            (12.4, 3.0, 1, ORANGE),
            (10.6, 3.2, 0, AMBER),
            (8.8, 3.2, 0, ORANGE),
            (6.6, 3.4, 0, ORANGE),
            (6.4, 3.9, 0, WHITE),
            (3.4, 4.7, 0, WHITE),
        )
        return lathe(
            self.on(angle, 0, self.strap.thick * self.size)[0],
            out,
            self.way,
            rings,
            around,
            self.size / 1000,
        )

    def tag(self, fine, angle=108):
        """A round metal tag on two links, hanging as far down as his chest and what he lies on let it."""
        angle, mm = np.radians(angle), self.size / 1000
        top = self.on(
            angle, -self.strap.wide / 2 * self.size, self.strap.thick * self.size
        )[0]
        t, q = np.meshgrid(np.linspace(0, np.pi, 25), np.linspace(0, 2 * np.pi, 48))
        ways = np.stack(
            [np.sin(t) * np.cos(q), np.sin(t) * np.sin(q), np.cos(t)], -1
        ).reshape(-1, 3)
        best = None
        for way in ways[np.argsort(ways[:, 2])]:
            at = top + way * 19 * mm
            c, n, _, _ = self.body.find_nearest(Vector(at))
            n = np.array(n)
            clear = min(
                [(at - np.array(c)) @ n - 5 * mm]
                + [(at - p) @ m - 2.5 * mm for p, m in self.planes]
            )
            if best is None or clear > best[0]:
                best = clear, way, n
            if clear > 0:  # the lowest way that is free
                break
        _, way, face = best
        face = unit(face - way * (face @ way))
        side = np.cross(way, face)
        turn = np.arange(10) * 2 * np.pi / 10
        parts = []
        for far, r, across in ((2.0, 3.2, face), (6.6, 2.8, side)):
            line = np.outer(np.cos(turn), way) + np.outer(np.sin(turn), across)
            line = top + (way * far + line * r) * mm
            v, f = wire(line, 0.6 * mm, max(4, fine // 2), True, line.mean(0))
            parts.append(outward(v, f, STEEL))
        rings = (
            (9.5, 0.0, 0, STEEL),
            (9.5, 1.4, 0, STEEL),
            (8.4, 1.6, 0, STEEL * 1.25),
            (7.6, 1.2, 0, STEEL * 0.45),
            (3.0, 1.2, 0, STEEL * 0.8),
        )
        return [*parts, lathe(top + way * 19 * mm, face, way, rings, 3 * fine, mm)]


def wire(line, thick, around, closed, middle):
    """A round wire along a line, as (vertices, triangles)."""
    ahead = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    if not closed:
        ahead[0], ahead[-1] = line[1] - line[0], line[-1] - line[-2]
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    a = line - middle
    a -= ahead * np.einsum("ij,ij->i", a, ahead)[:, None]
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(ahead, a)
    q = np.arange(around) * 2 * np.pi / around
    v = line[:, None] + thick * (
        a[:, None] * np.cos(q)[:, None] + b[:, None] * np.sin(q)[:, None]
    )
    return v.reshape(-1, 3), woven(len(line), around, closed)


def woven(rows, around, closed=False):
    """Triangles between rows of points that each go round."""
    f = []
    for i in range(rows if closed else rows - 1):
        a, b = i * around, (i + 1) % rows * around
        for j in range(around):
            k = (j + 1) % around
            f += [(a + j, a + k, b + k), (a + j, b + k, b + j)]
    return np.array(f)


def lathe(at, axis, up, rings, around, scale):
    """A turned disc standing on `at`, from rings of (radius, height, whether scalloped, color)."""
    side = np.cross(axis, up)
    j = np.arange(around)
    k, q = (j + 1) % around, j * 2 * np.pi / around
    spoke = np.outer(np.cos(q), side) + np.outer(np.sin(q), up)
    edge = 1 - 0.07 * (j % 2)
    v = [
        at
        + (spoke * (r * (edge if cut else np.ones(around)))[:, None] + axis * h) * scale
        for r, h, cut, _ in rings
    ]
    n = len(rings) * around
    v = np.vstack([*v, at, at + axis * rings[-1][1] * scale])
    f = np.vstack(
        [
            woven(len(rings), around),
            np.stack([np.full(around, n), k, j], 1),
            np.stack([np.full(around, n + 1), n - around + j, n - around + k], 1),
        ]
    )
    color = np.vstack(
        [
            np.repeat([c for *_, c in rings], around, 0),
            rings[0][3],
            rings[-1][3],
        ]
    )
    return outward(v, f, color)


def outward(v, f, color):
    """Turns a closed surface right side out."""
    w = v - v.mean(0)
    volume = np.einsum("ij,ij->i", w[f[:, 0]], np.cross(w[f[:, 1]], w[f[:, 2]])).sum()
    return v, f if volume > 0 else f[:, ::-1], np.broadcast_to(color, (len(v), 3))
