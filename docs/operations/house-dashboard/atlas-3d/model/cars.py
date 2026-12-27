"""The two cars. Bodies come from model/cars/*.npz, made by tools/beetle.py and tools/tesla.py; wheels, lamps, mirrors, trim and the Beetle's interior are built here.

A car is built about the plan's origin with its nose toward +x, then turned and set where the scan has it. s is inches back from the nose, w inches to the car's right, y inches off the ground."""

import math

from kit import *
import numpy as np

PALETTE.update(
    {
        "pearl": ((0.80, 0.80, 0.785), 0.2),  # Tesla PPSW, Pearl White Multi-Coat
        "candy": ((0.79, 0.785, 0.755), 0.2),  # Volkswagen LB9A, Candy White
        "jet": ((0.012, 0.012, 0.013), 0.2),
        "seam": ((0.010, 0.010, 0.010), 0.9),
        "tire": ((0.020, 0.020, 0.021), 0.9),
        "turbine": ((0.045, 0.046, 0.049), 0.4),
        "alloy": ((0.42, 0.41, 0.39), 0.35),
        "brightwork": ((0.55, 0.56, 0.57), 0.2),
        "ruby": ((0.36, 0.008, 0.010), 0.2),
        "amber lens": ((0.62, 0.17, 0.015), 0.3),
        "car bowl": ((0.20, 0.205, 0.215), 0.25),
        "lamp housing": ((0.055, 0.057, 0.060), 0.3),
        "car beam": ((0.72, 0.74, 0.76), 0.2),
        "vinyl": ((0.028, 0.028, 0.030), 0.6),
        "cloth seat": ((0.30, 0.275, 0.23), 0.9),
        "lining": ((0.30, 0.295, 0.285), 1),
        "tint": ((0.10, 0.115, 0.11), 0.1),
        "car dusk": ((0.035, 0.038, 0.042), 0.1),
        "car lens": ((0.85, 0.88, 0.9), 0.1),
        "blank plate": ((0.62, 0.62, 0.60), 0.5),
    }
)


def solid(name, p, n, f, mat):
    """A mesh from arrays of plan-frame corners, normals and faces."""
    # corners in one place are one, whatever their normals, or the light map would fall apart into scraps
    m = n[f.ravel()]
    _, first, back = np.unique(
        np.round(p[f.ravel()], 2), axis=0, return_index=True, return_inverse=True
    )
    q, f = p[f.ravel()][first], back.reshape(-1, 3)
    whole = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    f, m = f[whole], m.reshape(-1, 3, 3)[whole].reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(
        (np.stack([q[:, 0], -q[:, 1], q[:, 2]], 1) * IN).tolist(), [], f.tolist()
    )
    me.materials.append(material(mat))
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    own = me.attributes.new("own", "FLOAT_VECTOR", "CORNER")
    own.data.foreach_set(
        "vector", np.stack([m[:, 0], -m[:, 1], m[:, 2]], 1).astype(np.float32).ravel()
    )
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


class Car:
    """Puts pieces given back from the nose into the frame the car is built in."""

    def __init__(self, name, half, both):
        z = np.load(f"model/cars/{name}.npz")
        self.half = half
        self.p = np.stack([half - z["p"][:, 0], z["p"][:, 1], z["p"][:, 2]], 1).astype(
            float
        )
        self.n = np.stack([-z["n"][:, 0], z["n"][:, 1], z["n"][:, 2]], 1).astype(float)
        self.f, self.label = z["f"], z["label"]
        if both:  # only its right side was kept
            flip = np.array([1, -1, 1])
            self.f = np.concatenate([self.f, self.f[:, ::-1] + len(self.p)])
            self.p, self.n = (
                np.concatenate([self.p, self.p * flip]),
                np.concatenate([self.n, self.n * flip]),
            )
            self.label = np.concatenate([self.label] * 2)
        self.tree = None

    def x(self, s):
        return self.half - s

    def part(self, labels, mat, lift=0.0, name="car"):
        f = self.f[np.isin(self.label, labels)]
        return solid(name, self.p + self.n * lift, self.n, f, mat)

    def well(self, labels, mat, deep):
        """The sides of a hollow sunk into the body under these faces."""
        f = self.f[np.isin(self.label, labels)]
        _, same = np.unique(np.round(self.p, 2), axis=0, return_inverse=True)
        met = {}
        for t in f:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                met.setdefault(
                    tuple(sorted((same.ravel()[a], same.ravel()[b]))), []
                ).append((a, b))
        rim = [e[0] for e in met.values() if len(e) == 1]
        q, m, g = [], [], []
        for a, b in rim:
            sheer = np.cross(self.p[b] - self.p[a], self.n[a])
            sheer /= -np.linalg.norm(sheer)
            q += [
                self.p[a],
                self.p[b],
                self.p[b] - self.n[b] * deep,
                self.p[a] - self.n[a] * deep,
            ]
            m += [sheer] * 4
            k = len(q) - 4
            g += [(k, k + 2, k + 1), (k, k + 3, k + 2)]
        return solid("car", np.array(q), np.array(m), np.array(g), mat)

    def gaps(self, label, reach=1.3):
        """Names the faces down between two panels "gap": most of what lies round them is another face close by."""
        from mathutils.bvhtree import BVHTree

        rays = np.random.default_rng(2).normal(size=(24, 3))
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        tree = BVHTree.FromPolygons(self.p.tolist(), self.f.tolist())
        a, b, c = (self.p[self.f[:, k]] for k in range(3))
        long = np.max(
            [
                np.linalg.norm(b - a, axis=1),
                np.linalg.norm(c - b, axis=1),
                np.linalg.norm(a - c, axis=1),
            ],
            0,
        )
        thin = np.linalg.norm(np.cross(b - a, c - a), axis=1) < 0.5 * long
        for i in np.flatnonzero((self.label == label) & thin):
            n = self.n[self.f[i]].mean(0)
            n /= np.linalg.norm(n) + 1e-9
            at = Vector(self.p[self.f[i]].mean(0) + n * 0.03)
            up = np.where((rays @ n)[:, None] < 0, -rays, rays)
            up = up[(up @ n) > 0.2]
            if (
                np.mean(
                    [tree.ray_cast(at, Vector(r), reach)[0] is not None for r in up]
                )
                > 0.5
            ):
                self.label[i] = "gap"

    def onto(self, eye, way):
        """Where a ray meets the body, and which way it faces there: both (x, w, y)."""
        if self.tree is None:
            from mathutils.bvhtree import BVHTree

            self.tree = BVHTree.FromPolygons(self.p.tolist(), self.f.tolist())
        at, _, i, _ = self.tree.ray_cast(Vector(eye), Vector(way))
        q, m = self.p[self.f[i]], self.n[self.f[i]]
        near = 1 / (np.linalg.norm(q - np.array(at), axis=1) + 1e-3)
        n = (m * near[:, None]).sum(0)
        return np.array(at), n / np.linalg.norm(n)

    def line(self, points, way, wide, mat):
        """A strip laid on the body along (a, b) points as seen along `way`: "right", "left" or "tail"."""
        eye, ray = {
            "right": (lambda a, b: (self.x(a), 60, b), (0, -1, 0)),
            "left": (lambda a, b: (self.x(a), -60, b), (0, 1, 0)),
            "tail": (lambda a, b: (-self.half - 20, a, b), (1, 0, 0)),
        }[way]
        return self.strip(
            *zip(*(self.onto(eye(a, b), ray) for a, b in points)), wide, mat, 0.07
        )

    def seams(self, groups, wide=0.17, mat="seam"):
        """Dark lines where one panel meets the next: strips laid along the edges the two share."""
        panel = np.full(len(self.f), -1)
        for i, g in enumerate(groups):
            panel[np.isin(self.label, g)] = i
        # corners parted at a crease are the same place
        _, same = np.unique(np.round(self.p, 3), axis=0, return_inverse=True)
        same = same.ravel()
        edges = {}
        for i in np.flatnonzero(panel >= 0):
            q = self.f[i]
            for a, b in ((0, 1), (1, 2), (2, 0)):
                key = tuple(sorted((same[q[a]], same[q[b]])))
                edges.setdefault(key, []).append((i, q[a], q[b]))
        near = {}
        for key, met in edges.items():
            if len(met) == 2 and panel[met[0][0]] != panel[met[1][0]]:
                pair = tuple(
                    sorted((groups[panel[met[0][0]]][0], groups[panel[met[1][0]]][0]))
                )
                # the bumpers run on under the fenders without a seam
                if (
                    pair in (("body", "fender"), ("body", "haunch"))
                    and min(abs(self.p[i, 1]) for i in met[0][1:]) < 20
                ):
                    continue
                for a, b in (key, key[::-1]):
                    near.setdefault(a, set()).add(b)
        place, way = {}, {}
        for i, s in enumerate(same):
            place[s] = self.p[i]
            way[s] = way.get(s, 0) + self.n[i]
        left = {tuple(sorted((a, b))) for a, bs in near.items() for b in bs}
        out = []
        while left:
            a, b = next(
                ((a, b) for a, b in left if len(near[a]) != 2 or len(near[b]) != 2),
                next(iter(left)),
            )
            if len(near[a]) == 2 and len(near[b]) != 2:
                a, b = b, a
            left.discard(tuple(sorted((a, b))))
            run = [a, b]
            while len(near[run[-1]]) == 2:
                c = next(
                    (c for c in near[run[-1]] if tuple(sorted((run[-1], c))) in left),
                    None,
                )
                if c is None:
                    break
                left.discard(tuple(sorted((run[-1], c))))
                run.append(c)
            if len(run) > 2:
                out.append(
                    self.strip(
                        [place[i] for i in run], [way[i] for i in run], wide, mat
                    )
                )
        return out

    def strip(self, points, ways, wide, mat, lift=0.045):
        P, W = np.array(points, float), np.array(ways, float)
        W /= np.linalg.norm(W, axis=1)[:, None]
        along = np.gradient(P, axis=0)
        across = np.cross(along, W)
        across /= np.linalg.norm(across, axis=1)[:, None] + 1e-9
        n = len(P)
        q = np.concatenate(
            [P + across * wide / 2 + W * lift, P - across * wide / 2 + W * lift]
        )
        f = np.array(
            [
                t
                for i in range(n - 1)
                for t in ((i, n + i, n + i + 1), (i, n + i + 1, i + 1))
            ]
        )
        g = np.cross(q[f[0, 1]] - q[f[0, 0]], q[f[0, 2]] - q[f[0, 0]])
        return solid(
            "car", q, np.concatenate([W, W]), f if g @ W[0] < 0 else f[:, ::-1], mat
        )


def spin(profile, x, z, y, side, mat, sides=48):
    """A wheel's turned shape: (radius, distance out along the axle) pairs spun round an axle along z. `side` is 1 on the car's right."""
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(at(x + r * math.cos(a), z + side * w, y + r * math.sin(a)))
            for a in (math.tau * i / sides for i in range(sides))
        ]
        for r, w in profile
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    if profile[-1][0] < 3:
        bm.faces.new(rings[-1])
    o = finish(bm, "car", mat, True)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def blade(outline, x, z, y, side, turned, mat):
    """One spoke: (radius, sideways, out) corners of its face, given an inch of depth."""
    c, s = math.cos(turned), math.sin(turned)
    bm = bmesh.new()
    spot = lambda r, t, w: at(x + r * c - t * s, z + side * w, y + r * s + t * c)
    face, back = (
        [bm.verts.new(spot(r, t, w - d)) for r, t, w in outline] for d in (0, 1.1)
    )
    bm.faces.new(face)
    n = len(outline)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((face[i], face[k], back[k], back[i]))
    return finish(bm, "car", mat)


def wheel(x, z, r, wide, rim, side, style):
    """A tire standing on the ground with its hub `wide`/2 inside its outer wall; `z` is the middle of the tread."""
    h = wide / 2
    out = [
        spin(
            [
                (rim - 0.2, -h + 0.8),
                (rim + 0.6, -h + 0.1),
                (r - 1.2, -h),
                (r - 0.25, -h + 0.7),
                (r, -h + 1.6),
                (r, h - 1.6),
                (r - 0.25, h - 0.7),
                (r - 1.2, h),
                (rim + 1.6, h + 0.12),
                (rim + 0.5, h - 0.1),
                (rim - 0.2, h - 0.5),
            ],
            x,
            z,
            r,
            side,
            "tire",
            44,
        ),
        spin(
            [(rim * 0.99, -h + 0.8), (rim * 0.93, -1), (rim * 0.93, h - 2.2)],
            x,
            z,
            r,
            side,
            "seam",
            32,
        ),
        spin(
            [(rim * 0.95, h - 3.4), (0.4, h - 3.4)], x, z, r, side, "seam", 24
        ),  # the brake and the dark behind the spokes
    ]
    metal = "turbine" if style == "turbine" else "alloy"
    out.append(
        spin(
            [
                (rim * 0.93, h - 2.2),
                (rim * 0.94, h - 0.9),
                (rim * 0.985, h - 0.35),
                (rim * 1.0, h - 0.3),
                (rim * 1.015, h - 0.5),
            ],
            x,
            z,
            r,
            side,
            metal,
            44,
        )
    )
    for g in [0, 1, 2, 3, 4]:  # grooves round the tread
        w = (g - 2) * wide * 0.17
        out.append(
            spin(
                [(r + 0.03, w - 0.13), (r + 0.03, w + 0.13)], x, z, r, side, "seam", 40
            )
        )
    if style == "turbine":
        # ten broad blades that overlap like a fan's, each turned a little out of the wheel's face
        for i in range(10):
            a = math.tau * i / 10
            s = side
            out.append(
                blade(
                    [
                        (2.2, -0.9 * s, h - 1.1),
                        (5.5, -1.3 * s, h - 0.75),
                        (rim * 0.965, -2.35 * s, h - 0.55),
                        (rim * 0.965, 1.15 * s, h - 1.35),
                        (5.5, 0.75 * s, h - 1.7),
                        (2.2, 0.8 * s, h - 1.4),
                    ],
                    x,
                    z,
                    r,
                    side,
                    a,
                    metal,
                )
            )
        out.append(
            spin(
                [
                    (3.4, h - 1.7),
                    (3.2, h - 1.15),
                    (1.35, h - 0.95),
                    (1.25, h - 0.8),
                    (0.3, h - 0.78),
                ],
                x,
                z,
                r,
                side,
                metal,
                32,
            )
        )
    else:
        # the Beetle's: a ring of short ribs round a broad dished plate with a large cap
        for i in range(26):
            a = math.tau * i / 26
            out.append(
                blade(
                    [
                        (5.2, -0.36, h - 1.0),
                        (rim * 0.95, -0.44, h - 0.45),
                        (rim * 0.95, 0.44, h - 0.45),
                        (5.2, 0.36, h - 1.0),
                    ],
                    x,
                    z,
                    r,
                    side,
                    a,
                    metal,
                )
            )
        out.append(
            spin(
                [
                    (5.75, h - 1.6),
                    (5.7, h - 1.0),
                    (5.3, h - 0.8),
                    (3.0, h - 0.55),
                    (2.25, h - 0.6),
                    (2.2, h - 0.35),
                    (1.9, h - 0.22),
                    (0.3, h - 0.15),
                ],
                x,
                z,
                r,
                side,
                metal,
                40,
            )
        )
        out += badge(
            lambda a, b: at(x + a * side, z + side * (h - 0.12), r + b),
            1.55,
            "seam",
            0.13,
        )
    return out


def badge(spot, r, mat, thick):
    """The VW roundel: a ring with a V over a W. `spot` puts (right, up) inches into the world."""
    line = lambda points: tubes([spot(a * r, b * r) for a, b in points], thick, mat)
    ring = [(math.cos(a), math.sin(a)) for a in (math.tau * i / 24 for i in range(25))]
    return [
        line(ring),
        line([(-0.36, 0.88), (0, 0.12), (0.36, 0.88)]),
        line([(-0.80, 0.50), (-0.36, -0.72), (0, -0.02), (0.36, -0.72), (0.80, 0.50)]),
    ]


def tubes(points, r, mat, sides=5):
    """`tube` for points already in the world."""
    return tube(
        "car", [(p.x / IN, -p.y / IN, p.z / IN) for p in points], r, mat, sides
    )[0]


def settle(pieces, x, z, yaw):
    """Turns a finished car to its heading and rolls it to its place on the plan."""
    m = Matrix.Translation(at(x, z)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
    for o in pieces:
        o.data.transform(m)
        own = o.data.attributes.get("own")
        if own:
            v = np.empty(len(own.data) * 3, np.float32)
            own.data.foreach_get("vector", v)
            v = v.reshape(-1, 3) @ np.array(m.to_3x3()).T
            own.data.foreach_set("vector", v.astype(np.float32).ravel())
    return pieces


def seat(x, z, wide, mat, back=24, head=True):
    """A car seat facing +x, its cushion's front edge at x."""
    out = [
        cushion("car", x - 10, z, 20, wide, 11, 17.5, mat, crown=0.7, cuts=5),
        *spun(
            [
                cushion(
                    "car",
                    x - 21,
                    z,
                    5,
                    wide,
                    15,
                    15 + back,
                    mat,
                    crown=0.7,
                    axis="x",
                    cuts=5,
                    tilt=-14,
                )
            ],
            x,
            z,
            0,
        ),
    ]
    if head:
        out.append(
            cushion(
                "car",
                x - 27,
                z,
                3.6,
                10,
                15 + back - 1,
                15 + back + 6,
                mat,
                crown=0.4,
                axis="x",
                cuts=4,
                tilt=-8,
            )
        )
    return out


def helm(x, z, y, r, lean):
    """A steering wheel, its face leaning back `lean` degrees."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    spot = lambda a, k=1: (
        x - k * r * math.sin(a) * s * -1,
        z + k * r * math.cos(a),
        y + k * r * math.sin(a) * c,
    )
    ring = [spot(math.tau * i / 24) for i in range(25)]
    out = [
        tube("car", ring, 0.6, "vinyl", 7)[0],
        strut("car", (x, z, y), (x + 10, z, y - 5), 2.2, 1.6, "vinyl"),
    ]
    return out + [
        strut("car", (x, z, y), spot(a, 0.98), 0.8, 0.5, "vinyl", 6)
        for a in (0, math.pi, -math.pi / 2)
    ]


def beetle(x, z, yaw):
    """The white 2013 Volkswagen Beetle, with a sunroof and chrome along its sills. Returns the car and its glass."""
    c = Car("beetle", 84.2, True)
    X = c.x
    out = [
        c.part(["body", "door", "fender", "haunch", "hood", "hatch"], "candy"),
        c.part(["cowl", "intake", "skirt"], "seam", -0.5),
        c.part(["sill"], "brightwork", 0.35),
        c.part(["taillight"], "ruby", 0.12),
        c.part(["headlight"], "car bowl", -2.2),
        c.well(["headlight"], "car bowl", 2.25),
    ]
    out += c.seams(
        [
            ["body"],
            ["door"],
            ["fender"],
            ["haunch"],
            ["hood"],
            ["hatch"],
            ["taillight"],
            ["window"],
            ["screen"],
            ["sunroof"],
            ["backlight"],
        ],
        0.2,
    )
    out += c.seams([["headlight"], ["body", "fender", "hood"]], 0.55, "brightwork")
    glass = [
        c.part(["window", "screen", "backlight"], "tint", 0.02, "glass:car"),
        c.part(["sunroof"], "car dusk", 0.02, "glass:car"),
        c.part(["headlight"], "car lens", 0.1, "glass:car"),
    ]
    for side in (1, -1):
        # two round lamps in each headlight, set back in their chrome
        for a, b, r in ((26.0, 27.0, 2.7), (29.6, 29.3, 1.5)):
            spot, _ = c.onto((c.half + 20, a * side, b), (-1, 0, 0))
            fx, fz, fy = spot
            out.append(
                strut(
                    "car",
                    (fx - 3.4, fz, fy),
                    (fx - 1.5, fz, fy),
                    r * 0.7,
                    r,
                    "brightwork",
                    18,
                )
            )
            out.append(
                strut(
                    "car",
                    (fx - 1.5, fz, fy),
                    (fx - 1.2, fz, fy),
                    r * 0.8,
                    r * 0.7,
                    "car beam",
                    18,
                )
            )
        way = "right" if side > 0 else "left"
        out.append(
            c.line(
                [(17.4 + 1.9 * t, 15.7 + 4.8 * t) for t in np.linspace(0, 1, 5)],
                way,
                1.2,
                "amber lens",
            )
        )
        out.append(
            c.line(
                [(side * a, 16.4) for a in np.linspace(20.2, 30.4, 9)],
                "tail",
                1.0,
                "ruby",
            )
        )
        # the door's handle and the lock beside it
        at_door, _ = c.onto((X(99.5), 60 * side, 33), (0, -side, 0))
        w = at_door[1]
        out.append(
            tube(
                "car",
                [
                    (X(96.2), w - 0.2 * side, 33.0),
                    (X(97.4), w + 1.0 * side, 33.2),
                    (X(101.4), w + 1.0 * side, 33.3),
                    (X(102.8), w - 0.2 * side, 33.2),
                ],
                0.72,
                "candy",
                8,
            )[0]
        )
        # its mirror, on an arm from the corner of the window
        out.append(
            strut(
                "car",
                (X(62), 31.5 * side, 39.5),
                (X(63.5), 36 * side, 40.2),
                1.3,
                1.0,
                "vinyl",
                8,
            )
        )
        shell = lathe(
            "car",
            0,
            0,
            [(0.05, -3.4), (2.0, -3.1), (3.4, -2.0), (4.1, 0), (4.1, 0.6), (3.8, 1.0)],
            "candy",
            20,
        )
        face = lathe("car", 0, 0, [(3.8, 0.85), (0.05, 0.9)], "car beam", 20)
        for o in (shell, face):  # it looks back along the car, wider than it is tall
            m = (
                Matrix.Translation(at(X(63.0), 38.2 * side, 41.4))
                @ Matrix.Rotation(math.radians(-90 - 12 * side * 0), 4, "Y")
                @ Matrix.Diagonal((0.82, 1.18, 1, 1))
            )
            o.data.transform(m)
            out.append(o)
        # arches: a lip turned in and the dark behind it
        for s, arch in ((33.9, 15.6), (133.8, 15.7)):
            bm = bmesh.new()
            ring = [math.pi * i / 20 for i in range(-3, 24)]
            for (r0, w0), (r1, w1) in (((arch - 0.1, 34.4), (arch + 0.4, 17)),):
                a = [
                    bm.verts.new(
                        at(X(s) + r0 * math.cos(t), side * w0, 11.6 + r0 * math.sin(t))
                    )
                    for t in ring
                ]
                b = [
                    bm.verts.new(
                        at(X(s) + r1 * math.cos(t), side * w1, 11.6 + r1 * math.sin(t))
                    )
                    for t in ring
                ]
                for i in range(len(ring) - 1):
                    bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            out.append(finish(bm, "car", "seam", True))
            out += wheel(X(s), 31.0 * side, 13.1, 8.4, 9.0, side, "ribs")
    # badges, plates, the high brake light, wipers and the aerial
    for a, way, y, r in ((c.half + 20, -1, 26.1, 2.35), (-c.half - 20, 1, 34.1, 2.35)):

        def stuck(p, q, way=way, a=a, y=y):
            spot, n = c.onto((a, -way * p * -1, y + q), (way, 0, 0))
            return at(*(spot + n * 0.18))

        out += badge(stuck, r, "brightwork", 0.24)
    for a, way, y in ((c.half + 20, -1, 16.6), (-c.half - 20, 1, 19.6)):
        spot, _ = c.onto((a, 0, y), (way, 0, 0))
        out.append(
            box("car", spot[0] - way * 0.5, 0, 0.5, 12, y - 3, y + 3, "blank plate")
        )
    out.append(
        c.line([(a, 39.85) for a in np.linspace(-6, 6, 9)], "tail", 0.95, "ruby")
    )
    for a, b in (((46.3, -20), (49.5, 2)), ((46.3, 2), (49.8, 22))):
        ends = [
            c.onto(
                (X(a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t, 90), (0, 0, -1)
            )
            for t in np.linspace(0, 1, 6)
        ]
        out.append(tubes([at(*(p + n * 0.45)) for p, n in ends], 0.3, "seam"))
    out.append(strut("car", (X(119.3), 0, 57.4), (X(127), 0, 63), 0.5, 0.12, "seam", 6))
    # inside: floor, dash, seats and wheel
    out.append(box("car", X(98), 0, 96, 60, 8, 10.5, "vinyl"))
    out += [
        box("car", X(84), 0, 76, 56, 5.4, 7.4, "seam"),
        box("car", X(84), 0, 132, 34, 6.4, 9, "seam"),
    ]
    out.append(
        cushion("car", X(57.5), 0, 15, 57, 30, 38.6, "cloth seat", crown=1.2, cuts=5)
    )
    for w in (15, -15):
        out += seat(X(76), w, 20, "cloth seat")
    out += seat(X(106), 0, 44, "cloth seat", 18, False)
    out.append(box("car", X(134), 0, 26, 42, 30, 32, "vinyl"))
    for side in (1, -1):
        out.append(box("car", X(92), 30.2 * side, 58, 1, 12, 36, "cloth seat"))
    out += helm(X(68), -15, 33, 7.2, 24)
    return settle(out, x, z, yaw), settle(glass, x, z, yaw)


def tesla(x, z, yaw):
    """The Pearl White 2023 Tesla Model 3 Performance, from wintrez's CC BY 4.0 model, on its dark 20 inch wheels."""
    c = Car("tesla", 92.95, False)
    X = c.x
    at_s = c.half - c.p[c.f].mean(1)[:, 0]
    ends = (
        (c.label == "glass")
        & ((at_s < 34) | (at_s > 160))
        & (c.p[c.f].mean(1)[:, 2] < 40)
    )
    c.label = np.where(ends, "lens", c.label)
    c.label = np.where(
        (c.label == "bowl") & (at_s < 12) & (c.p[c.f].mean(1)[:, 2] < 21),
        "trim",
        c.label,
    )
    c.gaps("paint")
    # round the fog lamps and under the tail lamps the thinned mesh is too ragged to line
    mid = c.p[c.f].mean(1)
    ragged = (at_s < 14) & (mid[:, 2] < 24) | (at_s > 166) & (
        np.abs(mid[:, 1]) > 12
    ) & (mid[:, 2] < 40)
    c.label = np.where((c.label == "gap") & ragged, "paint", c.label)
    out = [
        c.part([kind], mat)
        for kind, mat in (
            ("paint", "pearl"),
            ("gap", "seam"),
            ("trim", "jet"),
            ("lamp", "lamp housing"),
            ("bowl", "car bowl"),
            ("red", "ruby"),
            ("amber", "amber lens"),
            ("mirror", "car beam"),
            ("badge", "brightwork"),
            ("seat", "vinyl"),
            ("lining", "lining"),
            ("wood", "walnut"),
        )
    ]
    glass = [
        c.part(["glass"], "tint", 0, "glass:car"),
        c.part(["lens"], "car lens", 0, "glass:car"),
        c.part(["roof"], "car dusk", 0, "glass:car"),
    ]
    for side in (1, -1):
        for s, w in ((33.2, 31.2), (146.4, 30.8)):
            out += wheel(X(s), w * side, 13.2, 9.3, 10.2, side, "turbine")
    # the Performance model's carbon spoiler along the edge of the trunk
    points = []
    for w in np.linspace(-21.5, 21.5, 21):
        spot, _ = c.onto((X(180.6 - 3.0 * (w / 21.5) ** 2), w, 90), (0, 0, -1))
        points.append(tuple(spot + (0.2, 0, 0.35)))
    rise = [(x0 - 1.3, w, y0 + 0.75) for x0, w, y0 in points]
    out.append(
        c.strip(
            [(a + b) / 2 for a, b in zip(map(np.array, points), map(np.array, rise))],
            [(-0.4, 0, 1)] * len(points),
            2.4,
            "jet",
        )
    )
    out.append(
        c.strip(
            [np.array(r) - (0.95, 0, -0.1) for r in rise],
            [(-1, 0, 0.05)] * len(points),
            0.9,
            "jet",
            0,
        )
    )
    for a, way, y in ((c.half + 20, -1, 15.5), (-c.half - 20, 1, 27.5)):
        spot, _ = c.onto((a, 0, y), (way, 0, 0))
        out.append(
            box("car", spot[0] - way * 0.5, 0, 0.5, 12, y - 3, y + 3, "blank plate")
        )
    return settle(out, x, z, yaw), settle(glass, x, z, yaw)
