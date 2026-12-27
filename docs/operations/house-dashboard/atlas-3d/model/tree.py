"""Writes dist/tree/full.glb and far.glb: the Christmas tree, its star, its ornaments and the leaded nativity screen at its foot.

The tree stands in the breakfast nook for part of the year, so it is not in the room's bake. The page draws it, lit live, and tree.js says when. Needs only numpy: tools/bpy/bin/python model/tree.py.

Lengths are inches from the tree's foot in plan axes (x, z, up). Ornaments are his, tidied: the photo and name ones are left out."""

import json
import math
import os
import struct

import numpy as np

# how far the boughs reach at each height
OUTLINE = [
    (25, 14),
    (27, 20),
    (24.5, 30),
    (20.5, 42),
    (16, 54),
    (11.5, 66),
    (7, 76),
    (2.5, 84),
]
TOP, GOLDEN = 85, math.pi * (3 - math.sqrt(5))
STYLE = {"plain": 0, "needles": 1, "paper": 2, "glitter": 3, "shiny": 4}
RED, COPPER, ROYAL, TEAL = (
    (0.50, 0.015, 0.02),
    (0.62, 0.17, 0.03),
    (0.03, 0.04, 0.42),
    (0.02, 0.25, 0.32),
)
OLIVE, GOLD, SILVER, BLUSH = (
    (0.17, 0.20, 0.03),
    (0.68, 0.40, 0.07),
    (0.50, 0.50, 0.50),
    (0.62, 0.36, 0.25),
)
WINE, PURPLE, CREAM, WHITE = (
    (0.20, 0.01, 0.03),
    (0.16, 0.03, 0.30),
    (0.72, 0.64, 0.50),
    (0.80, 0.80, 0.78),
)
PINK, GREEN, BLACK, TAN = (
    (0.75, 0.30, 0.33),
    (0.04, 0.20, 0.08),
    (0.02, 0.02, 0.02),
    (0.45, 0.26, 0.12),
)
BRONZE = (0.05, 0.028, 0.018)


def reach(y):
    return float(np.interp(y, [h for _, h in OUTLINE], [r for r, _ in OUTLINE]))


def sparks(cx, cz, n, out=1.0):
    """Where the string of lights' bulbs sit: a spiral over the boughs, closer together toward the wide foot."""
    spots = []
    for i in range(n):
        t = (i + 0.5) / n
        y = 15 + 67 * (1 - math.sqrt(1 - 0.97 * t))
        a = i * GOLDEN
        r = reach(y) * out
        spots.append((cx + r * math.cos(a), cz + r * math.sin(a), y))
    return spots


class Mesh:
    def __init__(self):
        self.v, self.n, self.c, self.uv, self.s, self.f = [], [], [], [], [], []

    def add(self, v, n, color, faces, uv=None, style="plain"):
        base = len(self.v)
        color = np.broadcast_to(np.asarray(color, float), (len(v), 3))
        self.v += [tuple(p) for p in v]
        self.n += [tuple(p) for p in n]
        self.c += [tuple(p) for p in color]
        self.uv += uv or [(0, 0)] * len(v)
        self.s += [STYLE[style]] * len(v)
        self.f += [tuple(base + i for i in f) for f in faces]

    def ball(self, at, r, color, style="plain", sides=10, rings=6, squash=(1, 1, 1)):
        v, n = [], []
        for i in range(rings + 1):
            t = math.pi * i / rings
            for k in range(sides):
                a = math.tau * k / sides
                d = np.array(
                    (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t))
                )
                v.append(np.array(at) + d * r * squash)
                e = d / squash
                n.append(e / np.linalg.norm(e))
        f = []
        for i in range(rings):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                if i:
                    f.append((a, b, a + sides))
                if i < rings - 1:
                    f.append((b, b + sides, a + sides))
        self.add(v, n, color, f, style=style)

    def cone(self, p, q, r0, r1, color, sides=7, style="plain"):
        """A round bar or cone from p to q."""
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / np.linalg.norm(q - p)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        v, n = [], []
        for c, r in ((p, r0), (q, r1)):
            for k in range(sides):
                o = u * math.cos(math.tau * k / sides) + w * math.sin(
                    math.tau * k / sides
                )
                v.append(c + o * r)
                n.append(o)
        f = []
        for k in range(sides):
            j = (k + 1) % sides
            f += [(k, j, sides + k), (j, sides + j, sides + k)]
        self.add(v, n, color, f, style=style)

    def sheet(self, points, color, normal, style="plain"):
        """A flat convex outline."""
        self.add(
            points,
            [normal] * len(points),
            color,
            [(0, i, i + 1) for i in range(1, len(points) - 1)],
            style=style,
        )


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def foliage(m, rng, boughs, every, long, wide):
    """Sprigs along boughs that ring the trunk. Each is two crossed cards; the page cuts them into needles."""
    for i in range(boughs):
        t = (i + 0.5) / boughs
        y = 15 + 68 * (1 - math.sqrt(1 - t * 0.985))
        a = i * GOLDEN + rng.uniform(-0.15, 0.15)
        R = reach(y) * rng.uniform(0.86, 1.08)
        out = np.array((math.cos(a), math.sin(a), 0))
        side = np.array((-math.sin(a), math.cos(a), 0))
        lift = np.interp(y, (14, 40, 84), (-0.16, 0.08, 0.7))
        # up here the boughs are short and stand nearly upright round the leader
        way = unit(out + (0, 0, lift))
        size = np.interp(y, (14, 60, 84), (1, 0.9, 0.62))
        run = R / max(0.35, math.hypot(way[0], way[1]))
        root = np.array((0, 0, y - lift * R * 0.55))
        d = max(run * 0.42, run - 15)
        while True:
            last = d >= run - every * 0.5
            p = root + way * min(d, run)
            sprigs = (
                [way + (0, 0, rng.uniform(-0.05, 0.15))]
                if last
                else [
                    way * 0.75
                    + side * s * rng.uniform(0.55, 0.85)
                    + (0, 0, rng.uniform(-0.1, 0.3))
                    for s in (-1, 1)
                ]
                + [way + (0, 0, rng.uniform(0.45, 0.8))]
            )
            for w in sprigs:
                w = unit(w)
                l, h = (
                    long * size * rng.uniform(0.8, 1.2),
                    wide * size * rng.uniform(0.85, 1.15) / 2,
                )
                start = p - w * l * 0.25
                depth = np.clip(d / run, 0, 1) ** 1.6
                hue = np.array((0.022, 0.044, 0.021)) * rng.uniform(
                    0.75, 1.3
                ) + np.array((0.012, 0.012, 0)) * rng.uniform(0, 1)
                x = unit(np.cross(w, (0, 0, 1)) + 1e-6)
                z = np.cross(x, w)
                roll = rng.uniform(-0.5, 0.5)
                for q in (roll, roll + math.pi / 2):
                    across = x * math.cos(q) + z * math.sin(q)
                    v = [
                        start - across * h,
                        start + across * h,
                        start + w * l + across * h,
                        start + w * l - across * h,
                    ]
                    n = unit(out * 0.9 + (0, 0, 0.55) + across * 0.25)
                    shade = np.array([0.30, 0.30, 1, 1]) * (0.35 + 0.75 * depth)
                    m.add(
                        v,
                        [n] * 4,
                        hue[None] * shade[:, None],
                        [(0, 1, 2), (0, 2, 3)],
                        [(0, 0), (0, 1), (1, 1), (1, 0)],
                        "needles",
                    )
            if last:
                break
            d += every


def leader(m, rng, n, long, wide):
    """Short upright sprigs that hide the bare top of the trunk, up to the star."""
    for i in range(n):
        y, a = 66 + 19 * i / n, i * GOLDEN
        out = np.array((math.cos(a), math.sin(a), 0))
        w = unit(out * np.interp(y, (66, 85), (0.95, 0.45)) + (0, 0, 0.7))
        l, h = (
            long * np.interp(y, (66, 85), (1, 0.6)) * rng.uniform(0.85, 1.15),
            wide / 2,
        )
        start = out * 0.3 + (0, 0, y)
        x = unit(np.cross(w, (0, 0, 1)))
        for across in (x, np.cross(x, w)):
            v = [
                start - across * h,
                start + across * h,
                start + w * l + across * h,
                start + w * l - across * h,
            ]
            shade = np.array([0.45, 0.45, 1, 1])[:, None]
            m.add(
                v,
                [unit(out + (0, 0, 0.55))] * 4,
                np.array((0.024, 0.048, 0.022)) * shade,
                [(0, 1, 2), (0, 2, 3)],
                [(0, 0), (0, 1), (1, 1), (1, 0)],
                "needles",
            )


def core(m, sides):
    """The dark heart of the tree, so it is not seen through."""
    rings = [
        (0.1, 13),
        *((0.42 * r * min(1, (90 - y) / 50), y) for r, y in OUTLINE),
        (0.1, 85),
    ]
    v = [
        (r * math.cos(math.tau * k / sides), r * math.sin(math.tau * k / sides), y)
        for r, y in rings
        for k in range(sides)
    ]
    n = [unit((p[0], p[1], 3)) for p in v]
    f = []
    for i in range(len(rings) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            f += [(a, b, a + sides), (b, b + sides, a + sides)]
    m.add(v, n, (0.006, 0.011, 0.006), f)


def star(m, c, face, r=10.3):
    """Seven folded paper points round a raised middle, punched with holes; `face` is the plan angle it looks toward."""
    front = np.array((math.cos(face), math.sin(face), 0))
    right = np.array((-math.sin(face), math.cos(face), 0))
    up = np.array((0, 0, 1))
    spot = lambda a, q, f: (
        np.array(c) + (right * math.sin(a) + up * math.cos(a)) * q + front * f
    )
    for i in range(7):
        a = 0.1 + math.tau * i / 7
        for s in (-1, 1):
            for f in (1, -1):
                v = [
                    spot(0, 0, 2.3 * f),
                    spot(a, r, 0),
                    spot(a + s * math.pi / 7, r * 0.33, 0),
                ]
                n = unit(np.cross(v[1] - v[0], v[2] - v[0]))
                n = n if n @ front * f > 0 else -n
                m.add(
                    v, [n] * 3, WHITE, [(0, 1, 2)], [(0, 0), (1, 0), (0.3, 1)], "paper"
                )


def baubles(m, rng, n, sides, rings):
    colors = [
        RED,
        RED,
        RED,
        COPPER,
        COPPER,
        ROYAL,
        TEAL,
        TEAL,
        OLIVE,
        GOLD,
        GOLD,
        WINE,
        PURPLE,
        BLUSH,
        SILVER,
    ]
    for i in range(n):
        t = (i + 0.5) / n
        y = 13 + 67 * (1 - math.sqrt(1 - 0.96 * t))
        a = i * GOLDEN + 0.9
        r = reach(y) * rng.uniform(0.92, 1.05)
        size = rng.uniform(0.95, 1.4)
        p = (r * math.cos(a), r * math.sin(a), y - 1.5)
        color = colors[rng.integers(len(colors))]
        m.ball(
            p, size, color, "glitter" if rng.random() < 0.4 else "shiny", sides, rings
        )
        if sides > 7:
            top = p[2] + size
            m.cone(
                (p[0], p[1], top - 0.1),
                (p[0], p[1], top + 0.4),
                0.34,
                0.3,
                GOLD,
                5,
                "shiny",
            )
            m.cone(
                (p[0], p[1], top + 0.4),
                (p[0] * 0.98, p[1] * 0.98, top + 2.4),
                0.07,
                0.07,
                RED,
                3,
            )


def charms(m):
    """A dozen or so of the odd ones that make it theirs, at the spots they hang in."""
    ball = m.ball

    def at(turn, y, out=1.03):
        """`turn` degrees round from straight toward the kitchen doorway, positive toward the table."""
        a = math.radians(-90 + turn)
        o = np.array((math.cos(a), math.sin(a), 0))
        s = np.array((-math.sin(a), math.cos(a), 0))
        c = o * reach(y) * out + (0, 0, y)
        return lambda u, v, w=0: c + s * u + o * w + (0, 0, v)

    small = {"sides": 7, "rings": 5}
    for turn, y in ((62, 71.5), (36, 73)):  # red pompoms
        ball(at(turn, y, 0.92)(0, 0), 1.4, RED, sides=8, rings=6)
    for turn, y in ((28, 63), (-52, 60)):  # elves in red
        p = at(turn, y)
        m.cone(p(0, -2), p(0, 0.6), 1.2, 0.7, RED)
        ball(p(0, 1.3), 0.85, (0.72, 0.42, 0.30), **small)
        m.cone(p(0, 1.7), p(0.5, 3.6), 0.85, 0.05, RED)
        for s in (-1, 1):
            m.cone(p(s * 0.5, -2), p(s * 0.8, -4), 0.24, 0.24, WHITE, 5)
            m.cone(p(s * 0.7, 0), p(s * 1.9, -1), 0.25, 0.2, RED, 5)
    for turn, y, c in ((8, 39, CREAM), (-32, 34, CREAM)):  # sheep
        p = at(turn, y, 1.08)
        for u, v, r in (
            (-1, 0, 1.2),
            (0.2, 0.2, 1.35),
            (1.2, 0.1, 1.1),
            (1.9, 1.5, 0.85),
        ):
            ball(p(u, v), r, c, **small)
        for u in (-1.1, 1.1):
            m.cone(p(u, -0.8), p(u, -2.2), 0.3, 0.25, c, 5)
    for turn, y in ((38, 19), (-68, 20)):  # pink plush
        p = at(turn, y, 1.1)
        ball(p(0, 0), 1.7, PINK, **small)
        ball(p(1.5, 0.6), 1.1, PINK, **small)
        for u in (1.2, 1.8):
            ball(p(u, 2.2), 0.45, PINK, sides=6, rings=4, squash=(1, 1, 2.2))
    p = at(34, 55)  # snowman
    for v, r in ((-1.3, 1.15), (0.3, 0.85), (1.6, 0.6)):
        ball(p(0, v), r, WHITE, **small)
    m.cone(p(0, 2), p(0, 3), 0.55, 0.5, RED)
    m.cone(p(0, 0.8), p(0, 1.15), 0.75, 0.7, RED)
    p = at(-20, 43)  # ice cream
    m.cone(p(0, -2.4), p(0, 0), 0.08, 0.9, TAN)
    for u, v in ((0, 0.4), (0.1, 1.2), (0, 1.9)):
        ball(p(u, v), 1.05 - 0.3 * v, WHITE, **small)
    p = at(62, 50)  # turtle
    ball(p(0, 0), 1.6, GREEN, squash=(1, 1, 0.7), **small)
    ball(p(1.8, 0.2), 0.6, OLIVE, **small)
    p = at(-38, 55)  # felt star
    v = [
        p(
            math.sin(k * math.pi / 5) * (2 if k % 2 == 0 else 0.95),
            math.cos(k * math.pi / 5) * (2 if k % 2 == 0 else 0.95),
            0.4,
        )
        for k in range(10)
    ]
    o = unit(p(0, 0, 1) - p(0, 0))
    m.add(
        [p(0, 0, 0.8), *v],
        [o] * 11,
        CREAM,
        [(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)],
    )
    p = at(-14, 60)  # pickup truck
    for u, v, r, s in ((0, 0, 1.5, (1.5, 1, 0.5)), (0.3, 0.8, 0.9, (1, 1, 0.8))):
        ball(p(u, v), r, RED, "shiny", sides=8, rings=4, squash=s)
    for u in (-1.3, 1.3):
        ball(p(u, -0.7, 0.5), 0.5, BLACK, sides=6, rings=4)
    p = at(-58, 43)  # candy cane
    pts = [(0, -2), (0, 0.6), (0.3, 1.4), (1, 1.7), (1.6, 1.3)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        m.cone(p(*a), p(*b), 0.26, 0.26, (RED, WHITE)[k % 2], 6)
    p = at(-72, 37)  # Santa hat
    m.cone(p(0, -1), p(1.4, 2), 1.6, 0.1, RED, 9)
    ball(p(0, -1), 1.7, WHITE, squash=(1, 1, 0.3), **small)
    ball(p(1.5, 2), 0.55, WHITE, sides=6, rings=4)
    p = at(-18, 25)  # fox in a green boa
    ball(p(0, 0), 1.9, (0.02, 0.28, 0.16), sides=8, rings=6, squash=(1, 1, 1.2))
    ball(p(0, 2.6), 0.95, SILVER, **small)
    for u in (-0.6, 0.6):
        m.cone(p(u, 3.1), p(u * 1.3, 4.1), 0.4, 0.05, SILVER, 5)
    for turn, y in ((-10, 75), (22, 47)):  # gold angels
        p = at(turn, y)
        m.cone(p(0, -1.4), p(0, 0.6), 0.9, 0.3, GOLD, 7, "shiny")
        ball(p(0, 1), 0.5, GOLD, "shiny", sides=6, rings=4)
        for s in (-1, 1):
            m.sheet(
                [
                    p(s * 0.2, 0.6, 0.2),
                    p(s * 1.7, 1.2, 0),
                    p(s * 1.4, -0.4, 0),
                    p(s * 0.3, -0.2, 0.2),
                ],
                GOLD,
                unit(p(0, 0, 1) - p(0, 0)),
                "shiny",
            )


def nativity(m, full):
    """A folding leaded-glass screen: a tall arch with the holy family between two half arches of Bethlehem's roofs."""
    lead = 0.16
    # plan feet of the four folds, from the table's side round
    folds = [(8.5, -14.5), (3, -21), (-11.5, -21.5), (-17, -15.5)]
    for k, (a, b) in enumerate(zip(folds, folds[1:])):
        a, b = np.array(a, float), np.array(b, float)
        w = float(np.linalg.norm(b - a))
        along = (b - a) / w
        n = np.array((-along[1], along[0], 0))
        n = n if n[1] < 0 else -n  # it faces the room
        P = lambda u, y, o=0.0: (
            np.array((a[0] + along[0] * u, a[1] + along[1] * u, y)) + n * o
        )
        middle = k == 1
        foot, spring, rise = 0.4, 8 if middle else 5.4, 7.2 if middle else 5

        def arch(inset):
            q = [(inset, foot + inset * 1.5)]
            for i in range(11):
                t = i / 10
                if middle:
                    u, y = (
                        w / 2 - (w / 2 - inset) * math.cos(math.pi * t),
                        spring + (rise - inset) * math.sin(math.pi * t),
                    )
                else:  # the half arch climbs toward the middle panel
                    s = math.sin(math.pi / 2 * t)
                    u, y = (
                        inset + (w - 2 * inset) * (1 - math.cos(math.pi / 2 * t)),
                        spring - inset + rise * s,
                    )
                    if k == 0:
                        pass
                    else:
                        u = w - u
                q.append((u, y))
            if not middle and k != 0:
                q = [q[0], *reversed(q[1:])]
            return [*q, (w - inset, foot + inset * 1.5)]

        outer, inner = arch(0), arch(1.7)
        count = len(outer)
        for f in (0.12, -0.12) if full else (0,):
            v = [P(*p, f) for p in outer] + [P(*p, f) for p in inner]
            speck = np.array(
                [BRONZE if i % 3 else (0.16, 0.07, 0.03) for i in range(2 * count)]
            )
            m.add(
                v,
                [n * (1 if f >= 0 else -1)] * (2 * count),
                speck,
                [
                    t
                    for i in range(count)
                    for j in [(i + 1) % count]
                    for t in ((i, j, count + i), (j, count + j, count + i))
                ],
                style="shiny",
            )
        glass = (
            [
                (
                    (0.75, 0.66),
                    [(3, 2.6), (6.4, 2.6), (6.6, 4), (5.4, 7.2), (4, 8.6), (3, 6)],
                    (0.03, 0.09, 0.22),
                ),
                (
                    (0, 0),
                    [(4.2, 7.8), (5.5, 7.2), (5.7, 9.2), (4.8, 9.9)],
                    (0.35, 0.25, 0.10),
                ),
                (
                    (0, 0),
                    [(8, 2.6), (11.6, 2.6), (11.6, 7), (10.4, 9), (9, 6)],
                    (0.28, 0.015, 0.02),
                ),
                (
                    (0, 0),
                    [(8.4, 5), (9.4, 6.6), (9, 7.8), (8, 6.4)],
                    (0.25, 0.42, 0.48),
                ),
                (
                    (0, 0),
                    [(9.4, 8.6), (10.8, 8.8), (10.9, 10.6), (9.7, 10.8)],
                    (0.40, 0.38, 0.34),
                ),
                (
                    (0, 0),
                    [(5.9, 2.7), (8.6, 2.7), (8.3, 3.9), (6.2, 3.9)],
                    (0.50, 0.42, 0.28),
                ),
                (
                    (0, 0),
                    [(6.3, 13), (7.3, 16.6), (8.3, 13), (7.3, 10.6)],
                    (0.45, 0.44, 0.42),
                ),
            ]
            if middle
            else [
                (
                    (0, 0),
                    [(1.8, 2.6), (4.4, 2.6), (4.4, 5), (1.8, 4.6)],
                    (0.42, 0.28, 0.12),
                ),
                (
                    (0, 0),
                    [(4.5, 2.6), (w - 1.8, 2.6), (w - 1.8, 5.4), (4.5, 5.4)],
                    (0.08, 0.14, 0.24),
                ),
                (
                    (0, 0),
                    [(2.4, 4.8), (4.2, 5), (4.2, 6.2), (2.4, 6)],
                    (0.20, 0.10, 0.05),
                ),
                (
                    (0, 0),
                    [(4.4, 5.6), (6.2, 5.6), (6.2, 7), (4.4, 7)],
                    (0.36, 0.35, 0.34),
                ),
            ]
        )
        for _, shape, color in glass:
            pts = [P(u, y) for u, y in shape]
            m.sheet(pts, color, n, "shiny")
            if full:
                for p, q in zip(pts, pts[1:] + pts[:1]):
                    m.cone(p, q, lead * 0.6, lead * 0.6, BLACK, 3)
        if middle and full:  # amber beads on wires, raying down from the star
            for i in range(5):
                t = math.radians(-125 + 17 * i)
                d = 4.4 + 1.2 * (i % 2)
                e = (7.3 + d * math.cos(t), 11.6 + d * math.sin(t))
                m.cone(P(7.3, 11.6), P(*e), 0.05, 0.05, BLACK, 3)
                for s in (0.55, 0.95):
                    m.ball(
                        P(7.3 + s * d * math.cos(t), 11.6 + s * d * math.sin(t)),
                        0.3,
                        (0.7, 0.16, 0.02),
                        "shiny",
                        6,
                        4,
                    )


def stand(m):
    for k in range(3):
        a = 0.5 + math.tau * k / 3
        m.cone(
            (0, 0, 7),
            (13 * math.cos(a), 13 * math.sin(a), 0.6),
            0.55,
            0.55,
            (0.02, 0.05, 0.03),
            6,
        )
    m.cone((0, 0, 1), (0, 0, 16), 0.9, 0.9, (0.03, 0.03, 0.025), 8)


def bulbs(n, r):
    m = Mesh()
    for p in sparks(0, 0, n, 1.05):
        d = np.array(p)
        m.add(
            [
                d + np.array(o) * r
                for o in (
                    (1, 0, 0),
                    (-1, 0, 0),
                    (0, 1, 0),
                    (0, -1, 0),
                    (0, 0, 1.7),
                    (0, 0, -1.7),
                )
            ],
            [(0, 0, 1)] * 6,
            WHITE,
            [
                (0, 2, 4),
                (2, 1, 4),
                (1, 3, 4),
                (3, 0, 4),
                (2, 0, 5),
                (1, 2, 5),
                (3, 1, 5),
                (0, 3, 5),
            ],
        )
    return m


def build(full):
    rng = np.random.default_rng(12)
    m = Mesh()
    core(m, 14 if full else 9)
    foliage(m, rng, *((205, 4.2, 7.6, 3.1) if full else (72, 9, 12, 5.6)))
    leader(m, rng, *((56, 8.5, 3.1) if full else (24, 9.5, 5)))
    # its star looks toward the foyer end of the room
    star(m, (-3, -2.5, 89.5), math.radians(-115))
    baubles(m, rng, 104 if full else 46, *((10, 6) if full else (6, 4)))
    nativity(m, full)
    if full:
        charms(m)
        stand(m)
    return {"tree": m, "lights": bulbs(120 if full else 60, 0.25 if full else 0.45)}


def write(path, parts):
    """Plain glTF: positions in feet with y up, as the page has them; normals and colors in bytes."""
    blob, views, accessors, meshes = b"", [], [], []

    def put(a, kind, size, normalized=False, target=34962):
        nonlocal blob
        a = np.ascontiguousarray(a)  # reordered columns leave the strides reordered too
        raw = a.tobytes()
        views.append(
            {
                "buffer": 0,
                "byteOffset": len(blob),
                "byteLength": len(raw),
                "target": target,
            }
        )
        if a.ndim > 1:
            views[-1]["byteStride"] = a.strides[0]
        blob += raw + b"\0" * (-len(raw) % 4)
        codes = {
            "float32": 5126,
            "int8": 5120,
            "uint8": 5121,
            "uint16": 5123,
            "uint32": 5125,
        }
        e = {
            "bufferView": len(views) - 1,
            "componentType": codes[a.dtype.name],
            "count": len(a),
            "type": kind,
            "normalized": normalized,
        }
        if size:
            e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        accessors.append(e)
        return len(accessors) - 1

    pad = lambda a: np.concatenate((a, np.zeros((len(a), 1), a.dtype)), 1)
    for name, m in parts.items():
        v, n = (np.array(x, np.float32)[:, [0, 2, 1]] for x in (m.v, m.n))
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        # the square root keeps dark greens apart in 8 bits
        look = np.concatenate(
            (np.sqrt(np.clip(m.c, 0, 1)) * 255, np.array(m.s)[:, None]), 1
        )
        at = {
            "POSITION": put((v / 12).astype(np.float32), "VEC3", True),
            "NORMAL": put(pad(np.round(n * 127).astype(np.int8)), "VEC3", False, True),
            "TEXCOORD_0": put(
                np.round(np.array(m.uv, np.float32) * 65535).astype(np.uint16),
                "VEC2",
                False,
                True,
            ),
            "_LOOK": put(np.round(look).astype(np.uint8), "VEC4", False),
        }
        meshes.append(
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": at,
                        "indices": put(
                            np.array(m.f, np.uint32).ravel(),
                            "SCALAR",
                            False,
                            target=34963,
                        ),
                    }
                ],
            }
        )
        print("line tree", path, name, len(m.f), "triangles")
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(meshes)))}],
        "nodes": [{"name": m["name"], "mesh": i} for i, m in enumerate(meshes)],
        "meshes": meshes,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)))
        f.write(
            struct.pack("<I4s", len(text), b"JSON")
            + text
            + struct.pack("<I4s", len(blob), b"BIN\0")
            + blob
        )


if __name__ == "__main__":
    os.makedirs("dist/tree", exist_ok=True)
    for name in ("full", "far"):
        write(f"dist/tree/{name}.glb", build(name == "full"))
