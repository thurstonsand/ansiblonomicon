"""The closet off the landing where the cat's litter robot lives, between white shelves on two sides."""

import foyer as W
from kit import *
from landing import oval, strokes

TALL = 95
X0, X1, Z0, Z1 = 616.3, 672.6, 380.4, 416.4
ROOM = [[X0, Z0, X1 - X0, Z1 - Z0]]
DOOR = [X1, 384.4, 0.5, 19.6]
OPENINGS = [(DOOR, 0, 80)]
FLOORS = [*ROOM, DOOR]
EDGES = [X0 + 1, 669.6, Z0 + 1.2, Z1 - 1.2]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
NEAR = 10
FAR_TRIANGLES = 2200

PALETTE.update(
    {
        "melamine": ((0.80, 0.79, 0.75), 0.45),
        "pinned": ((0.80, 0.79, 0.75), 0.45),
        "oyster": ((0.62, 0.585, 0.535), 0.45),
        "blue glow": ((0.012, 0.03, 0.62), 0.6),
        "blue litter": ((0.02, 0.03, 0.30), 0.9),
        "rubber": ((0.018, 0.018, 0.02), 0.8),
        "flax": ((0.52, 0.46, 0.38), 1),
    }
)
BACK, SIDE = X0 + 14.8, Z1 - 11.8  # the shelves' front edges


def shelving():
    """Built-in shelves: across the far end, and down the side by the door, where the last upright stands short of it."""
    o = []
    put = lambda n, x0, x1, z0, z1, y0, y1, m="melamine": box(
        n, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, y1, m
    )
    # the far end, wall to wall
    for z in (Z0 + 0.1, Z1 - 0.85):
        o.append(put("upright", X0 + 0.1, BACK, z, z + 0.75, 19, 92, "pinned"))
    for y in (20.2, 29, 38.6, 49.4, 66.6, 80):
        o.append(put("shelf", X0 + 0.1, BACK - 0.1, Z0 + 0.85, Z1 - 0.85, y - 0.75, y))
    # the side, from the corner to the door
    for x in (BACK + 13.4, 670.4):
        o.append(put("upright", x, x + 0.75, SIDE, Z1 - 0.1, 14, 92, "pinned"))
    for y in (15, 26.4, 38.6, 52.4, 67.6, 80):
        o.append(put("shelf", BACK + 14.15, 670.4, SIDE + 0.1, Z1 - 0.1, y - 0.75, y))
    return o


def litter_robot(x, z, face):
    """Whisker's Litter-Robot 3: 24 1/4 inches wide, 27 deep, 29 1/2 tall. Built at the origin with its door toward -z, then turned."""
    o = []
    ring = lambda w, d, r, h, dz=0, n=5: [
        (a, b + dz, h) for a, b in oblong(0, 0, w, d, r, n)
    ]
    # the base, which holds the waste drawer and swells toward the globe
    o.append(
        W.loft(
            "base",
            [
                ring(15, 17, 6, 0.4, 1),
                ring(17, 20, 6.5, 2, 0.6),
                ring(20.6, 23.6, 7.5, 7, 0.2),
                ring(22.6, 25, 8, 11, 0),
                ring(22, 24.6, 8, 13.4, 0.2),
            ],
            "oyster",
            head=False,
        )
    )
    # the globe: a drum lying back, its axis along z, tipped up at the front
    tip = math.radians(14)
    c = (0, 0.6, 17.6)

    def P(r, t, out):
        """`out` runs from the globe's middle toward its door."""
        u, v = r * math.cos(t), r * math.sin(t)
        return (
            u,
            c[1] - out * math.cos(tip) + v * math.sin(tip),
            c[2] + v * math.cos(tip) + out * math.sin(tip),
        )

    n = 36
    turned = lambda name, line, m, **kw: W.loft(
        name, [[P(r, math.tau * i / n, d) for i in range(n)] for r, d in line], m, **kw
    )
    o += [
        turned(
            "globe",
            [(5, -11.6), (8.6, -10.6), (10.9, -7.6), (11.8, -3.4), (11.8, 3.6)],
            "oyster",
            head=False,
        ),
        turned("seam", [(11.95, 3.4), (11.95, 4.3)], "heather", foot=False, head=False),
        turned(
            "globe",
            [(11.8, 4.2), (11.5, 7), (10.3, 9.4), (8.9, 10.6)],
            "oyster",
            foot=False,
            head=False,
        ),
    ]
    # the way in: a tall oval in the front, with the blue night light shining inside
    k = 40
    way = lambda s, out, lift=0: [
        P(math.hypot(a, b), math.atan2(b, a), out)
        for a, b in ((5.7 * s * math.cos(t), (8.2 if math.sin(t) > 0 else 7.6) * s * math.sin(t) + lift) for t in (math.tau * i / k for i in range(k)))
    ]  # fmt: skip
    shell = [P(8.9, math.tau * i / k, 10.6) for i in range(k)]
    o += [
        W.loft("face", [shell, way(1.02, 11)], "oyster", foot=False, head=False),
        W.loft(
            "rim",
            [way(1.02, 11), way(0.95, 11.2), way(0.9, 9.8)],
            "rubber",
            foot=False,
            head=False,
        ),
        W.loft(
            "inside",
            [way(0.9, 9.8), way(1.08, 4), way(1.1, -3), way(0.75, -8)],
            "blue glow",
            foot=False,
        ),
    ]
    o[-1].data.flip_normals()  # seen from inside
    litter = [(a, b) for a, b in oval(0, 0, 6.2, 9, 20)]
    o.append(
        W.sheet(
            "litter",
            lambda u, v: (u, c[1] - 1.6 + v, 12.6),
            [litter],
            (0, 0, 1),
            "blue litter",
        )
    )
    # its buttons run down the right of the bezel, and a dark step sits under the door
    for i in range(4):
        t = math.radians(190 + i * 11)
        p, q = P(10.3, t, 9.9), P(10.3, t, 8.8)
        o.append(strut("button", p, q, 0.72, 0.72, "metal", 12))
    o += [
        plate(
            "step",
            [(a, b - 12.2) for a, b in oblong(0, 0, 13.6, 5.4, 2.4, 4)],
            6,
            8.8,
            "oyster",
            0.6,
        ),
        plate(
            "tread",
            [(a, b - 12.3) for a, b in oblong(0, 0, 11.4, 3.6, 1.6, 4)],
            8.75,
            8.95,
            "rubber",
        ),
    ]
    spin = Matrix.Rotation(-math.radians(face), 4, "Z")
    for p in o:
        p.data.transform(Matrix.Translation(at(x, z)) @ spin)
    return o


def floor_mat():
    """A black rubber mat of open squares."""
    x0, x1, z0, z1 = X0 + 14.4, 670.6, Z0 + 0.8, Z1 - 1.4
    x, z = (x0 + x1) / 2, (z0 + z1) / 2
    o = [box("mat", x, z, x1 - x0, z1 - z0, 0.3, 0.5, "rubber")]
    o += [
        box("rim", x, b, x1 - x0, 1.6, 0.5, 0.95, "grip") for b in (z0 + 0.8, z1 - 0.8)
    ]
    o += [
        box("rim", a, z, 1.6, z1 - z0 - 3.2, 0.5, 0.95, "grip")
        for a in (x0 + 0.8, x1 - 0.8)
    ]
    # only the open part in front of the robot is worth its bars
    a = 655.6
    while a < x1 - 2:
        o.append(
            quad(
                "bar",
                [
                    (a, z0 + 1.6, 0.8),
                    (a + 0.4, z0 + 1.6, 0.8),
                    (a + 0.4, z1 - 1.6, 0.8),
                    (a, z1 - 1.6, 0.8),
                ],
                (0, 0, 1),
                "grip",
            )
        )
        a += 1.5
    b = z0 + 2.6
    while b < z1 - 2:
        o.append(
            quad(
                "bar",
                [
                    (654.6, b, 0.82),
                    (x1 - 1.6, b, 0.82),
                    (x1 - 1.6, b + 0.4, 0.82),
                    (654.6, b + 0.4, 0.82),
                ],
                (0, 0, 1),
                "grip",
            )
        )
        b += 1.5
    return o


def on_the_shelves():
    """The white lidded bin, and the linen one with cats on a branch."""
    BACK - 1.2
    o = []
    y, z = 66.6, 398.4
    o += [
        W.loft(
            "bin",
            [
                [
                    (X0 + 8 + a, z + b, h)
                    for a, b in oblong(0, 0, 11.6 * k, 19 * k, 1.4, 3)
                ]
                for h, k in ((y, 0.93), (y + 8, 1))
            ],
            "white",
        ),
        W.loft(
            "lid",
            [
                [(X0 + 8 + a, z + b, h) for a, b in oblong(0, 0, 12.2, 19.6, 1.6, 3)]
                for h in (y + 8, y + 8.7)
            ],
            "white",
        ),
        strut(
            "hole",
            (X0 + 13.8, z, y + 6.4),
            (X0 + 13.95, z, y + 6.4),
            0.55,
            0.55,
            "ink",
            12,
        ),
    ]
    y, z = 49.4, 401.6
    o.append(box("box", X0 + 8, z, 11.6, 11.6, y, y + 11.4, "flax", 0.5, 2))
    front = X0 + 13.85
    # seen from the door, its left is toward +z
    P = lambda u, v: (front, z - u, y + v)
    s = lambda pts: W.sheet("cat", P, [pts], (1, 0, 0), "ink")
    o += strokes(
        P,
        [[(-5.6, 5.2), (-2, 5.6), (1.6, 5), (5.6, 5.4)], [(1.6, 5), (2.6, 4.2)]],
        (1, 0, 0),
        0.24,
        "ink",
    )
    o += [
        # one walks along the branch, tail up
        s([(-4.4, 5.6), (-4.2, 7), (-4.9, 8.4), (-4.6, 8.5), (-3.8, 7.3), (-2.4, 7.2), (-2.3, 8), (-1.9, 7.6), (-1.4, 7.9), (-1.4, 6.9), (-2, 6.5), (-2.1, 5.7), (-2.4, 5.7), (-2.5, 6.3), (-3.8, 6.3), (-4.1, 5.6)]),
        # one hangs by its paws
        s([(-0.4, 5.6), (0, 5.6), (0.1, 4.8), (0.5, 4.8), (0.6, 5.5), (0.95, 5.5), (0.9, 4), (0.75, 2.2), (0.9, 1.2), (0.4, 1.4), (0.2, 2), (-0.2, 1.3), (-0.45, 1.4), (-0.2, 2.6), (-0.4, 4)]),
        # a bird, and one that sits beside it
        s([(1.4, 5.3), (1.5, 6), (1.9, 6.4), (2.3, 6.1), (2.1, 5.3)]),
        s([(3, 5.3), (3.1, 6.6), (3.6, 7.4), (3.5, 8.6), (3.9, 8.2), (4.3, 8.2), (4.7, 8.6), (4.6, 7.4), (4.9, 6.4), (4.8, 5.3), (5.3, 3.8), (5, 3.7), (4.4, 5.3)]),
    ]  # fmt: skip
    return o


def furnish(second):
    lid = quad(
        "flat",
        [(X0, Z0, TALL), (X1, Z0, TALL), (X1, Z1, TALL), (X0, Z1, TALL)],
        (0, 0, -1),
        "vault",
    )
    keep = (
        [lid]
        + shelving()
        + litter_robot(641.6, 395.6, 90)
        + floor_mat()
        + on_the_shelves()
        + W.switches("x", 664.5, Z0, 1, 45)
    )
    keep += W.casing("z", DOOR[1], DOOR[1] + DOOR[3], X1, -1, 80, 3)
    return keep, [], [], {}
