"""The living room's contents, drawn from Thurston's photos: his pieces, tidied. Footprints are the plan's; heights are read off the photos until the scan."""

import random

from kit import *


def sectional(x, z):
    """Back along x, corner of couch and chaise at z: couch 32 x 70 toward -z, chaise 70 x 45 toward +z."""
    o = [
        box("base", x - 16, z - 34.5, 31, 69, 7, 12, "fabric", 0.8),
        box("base", x - 35, z + 22, 69, 44, 7, 12, "fabric", 0.8),
    ]
    o += [
        box("back", x - 1.5, z - 12.5, 3, 115, 7, 25, "fabric", 0.7),
        box("arm", x - 16, z - 68.6, 31, 2.8, 7, 23, "fabric", 0.7),
        box("arm", x - 16, z + 43.4, 31, 2.8, 7, 23, "fabric", 0.7),
    ]
    o += [
        cushion("arm pad", x - 17, z + a, 26, 5.5, 12, 24.5, "fabric", 0.7, "z", seed=a)
        for a in (-64, 38.6)
    ]
    o += [
        cushion("seat", x - 19, z - a, 29, 30.4, 12, 18.5, "fabric", 1, seed=a)
        for a in (15.4, 46)
    ] + [
        cushion(
            "seat", x - 37, z + 17.6, 66, 36, 12, 18.5, "fabric", 1.1, cuts=11, seed=7
        )
    ]
    o += [
        cushion(
            "back pillow",
            x - 8,
            z + a,
            8,
            w,
            17.5,
            33,
            "fabric",
            1.5,
            "x",
            tilt=11,
            seed=a,
        )
        for a, w in ((-45, 33), (-12, 32), (20, 31))
    ]
    o += [
        cushion("throw", x - a, z + b, 5, 17, 18.6, 35, m, 1.9, "x", tilt=24, seed=b)
        for a, b, m in (
            (15, -53, "blush"),
            (22, -53, "pine"),
            (18, 25, "coral"),
            (19, 7, "bark"),
        )
    ]
    return o + [
        strut("leg", (x + a, z + b, 7.2), (x + a + c, z + b + d, 0), 1.3, 0.7, "walnut")
        for a, b, c, d in (
            (-3, -66, 1, -1),
            (-28, -66, -1, -1),
            (-66, 41, -1, 1),
            (-66, 4, -1, -1),
            (-3, 41, 1, 1),
        )
    ]


def rug(x, z, w, d):
    return [box("rug", x, z, w, d, 0.3, 0.8, "rug")]


def live_table(x, z, w, d, h=30):
    """Spalted maple slab: long edges wander and keep their bark; steel strap legs."""
    n = 28
    wander = lambda t, s: (
        1.1 * noise.noise(Vector((t * 5, s, 0)))
        + 0.5 * noise.noise(Vector((t * 17, s, 3)))
    )
    sides = [
        [
            (x + s * (w / 2 - 0.8 + wander(i / n, s)), z - d / 2 + d * i / n)
            for i in range(n + 1)
        ]
        for s in (-1, 1)
    ]
    bm = bmesh.new()
    hi = [[bm.verts.new(at(a, b, h)) for a, b in line] for line in sides]
    lo = [
        [bm.verts.new(at(a + (x - a) * 0.035, b, h - 2.2)) for a, b in line]
        for line in sides
    ]
    for i in range(n):
        for r in (hi, lo):
            bm.faces.new((r[0][i], r[1][i], r[1][i + 1], r[0][i + 1]))
        for s in (0, 1):
            bm.faces.new(
                (hi[s][i], hi[s][i + 1], lo[s][i + 1], lo[s][i])
            ).material_index = 1
    for i in (0, n):
        bm.faces.new((hi[0][i], hi[1][i], lo[1][i], lo[0][i]))
    top = finish(bm, "top", "maple")
    top.data.materials.append(material("bark"))
    o = [top]
    for e in (-1, 1):
        c = z + e * (d / 2 - 15)
        o += [
            box("leg", x + s * 12, c, 0.7, 3, 0.3, h - 2.4, "metal") for s in (-1, 1)
        ] + [
            box("foot", x, c, 24.6, 3, 0.3, 1, "metal"),
            box("plate", x, c, 24.6, 3, h - 3, h - 2.3, "metal"),
        ]
    for bx, bz in ((x + 3, z - 38), (x - 5, z + 38)):
        o.append(
            plate(
                "bow tie",
                [
                    (bx - 1, bz - 2.4),
                    (bx, bz - 0.3),
                    (bx + 1, bz - 2.4),
                    (bx + 1, bz + 2.4),
                    (bx, bz + 0.3),
                    (bx - 1, bz + 2.4),
                ][::1],
                h + 0.01,
                h + 0.1,
                "walnut",
            )
        )
    return o


def chair(x, z, face):
    """Teak dining chair with black leather. `face` is where the sitter looks, in plan degrees."""
    c, s = math.cos(math.radians(face)), math.sin(math.radians(face))
    P = lambda f, r: (x + f * c - r * s, z + f * s + r * c)
    b = lambda n, f, r, w, d, y0, y1, m, e=0: box(
        n, *P(f, r), w, d, y0, y1, m, e, 2, face
    )
    o = [b("post", -8, r, 1.5, 1.1, 0.3, 31, "teak") for r in (-7.8, 7.8)] + [
        b("post", 7.6, r, 1.5, 1.3, 0.3, 16.6, "teak") for r in (-7.8, 7.8)
    ]
    o += (
        [b("rail", 0, r, 15, 1, 14, 16.4, "teak") for r in (-7.8, 7.8)]
        + [b("stretch", 0, r, 15, 0.9, 6, 7.2, "teak") for r in (-7.8, 7.8)]
        + [
            b("rail", 7.6, 0, 1, 15, 14, 16.4, "teak"),
            b("rail", -7.8, 0, 1, 15, 14, 16.4, "teak"),
        ]
    )
    return o + [
        b("seat", 0.3, 0, 16.5, 16.6, 16.2, 18.4, "leather", 0.8),
        b("backrest", -7, 0, 1.7, 15, 24, 31, "leather", 0.7),
    ]


def ledgestone(rng, along, plane, depth, a0, a1, y0, y1, holes=(), back=True):
    """Dry-stacked courses on a face. `along` is the axis they run ("z" faces +x, "x" faces z); holes are (a0, a1, y0, y1)."""
    o = []
    levels = sorted({y0, y1, *(v for h in holes for v in h[2:] if y0 < v < y1)})
    put = lambda a, w, y, h, d: box(
        "stone",
        *((plane + d / 2, a, d, w) if along == "z" else (a, plane, w, d)),
        y,
        y + h,
        rng.choice(("stone", "stone", "stone2", "stone3", "stone4")),
    )
    for lo, hi in zip(levels, levels[1:]):
        rows = max(1, round((hi - lo) / 3.1))
        cut = [
            0,
            *sorted((i + rng.uniform(-0.3, 0.3)) / rows for i in range(1, rows)),
            1,
        ]
        for r, q in zip(cut, cut[1:]):
            y, h = lo + (hi - lo) * r, (hi - lo) * (q - r)
            spans = [(a0, a1)]
            for hole in holes:
                if hole[2] <= lo and hi <= hole[3]:
                    spans = [(a0, hole[0]), (hole[1], a1)]
            for s0, s1 in spans:
                a = s0
                while a < s1 - 0.1:
                    w = min(rng.uniform(4, 13), s1 - a)
                    w = s1 - a if s1 - a - w < 3 else w
                    o.append(
                        rough(
                            put(
                                a + w / 2,
                                w - 0.3,
                                y + 0.12,
                                h - 0.24,
                                depth + rng.uniform(-0.7, 0.9),
                            ),
                            rng,
                            0.16,
                        )
                    )
                    a += w
    return o


def fireplace(face, z, half, top, fire, hearth, mantel, doors):
    """Stacked stone from hearth to mantel, on the wall at x = face. `fire` is the opening's (half width, foot, head), `hearth` its (half width, depth, height), `mantel` rows of (depth, width, foot, head)."""
    rng = random.Random(4)
    fw, f0, f1 = fire
    hw, deep, high = hearth
    side = half - fw
    o = (
        ledgestone(
            rng, "z", face, 4.2, z - half, z + half, f0, top, [(z - fw, z + fw, f0, f1)]
        )
        + [
            box(
                "mortar",
                face + 1.4,
                z + s * (fw + side / 2),
                2.6,
                side - 0.4,
                high - 2,
                top,
                "mortar",
            )
            for s in (-1, 1)
        ]
        + [box("mortar", face + 1.4, z, 2.6, 2 * fw, f1 + 0.2, top, "mortar")]
    )
    o.append(box("firebox", face + 0.6, z, 1, 2 * fw, f0, f1, "dark"))
    posts = (0.4 - fw + 0.2, 0, fw - 0.6) if doors else (0.6 - fw, -9, 0, 9, fw - 0.6)
    o += [box("screen", face + 2.6, z + a, 0.9, 1, f0, f1, "metal") for a in posts] + [
        box("screen", face + 2.6, z, 0.9, 2 * fw - 0.2, y, y + 1.6, "metal")
        for y in (f0, f1 - 1.8)
    ]
    if doors:
        o.append(box("glass", face + 2, z, 0.5, 2 * fw - 1, f0 + 1, f1 - 1, "smoked"))
    front = deep - 5
    o += (
        ledgestone(rng, "z", face + front, 4, z - hw, z + hw, 0.3, high - 2)
        + ledgestone(rng, "x", z - hw + 2, 4, face, face + front, 0.3, high - 2)
        + ledgestone(rng, "x", z + hw - 2, 4, face, face + front, 0.3, high - 2)
        + [
            box(
                "mortar",
                face + 0.4 + (deep - 4) / 2,
                z,
                deep - 4,
                2 * hw - 4,
                0.3,
                high - 1.6,
                "mortar",
            )
        ]
    )
    a = z - hw - 1
    while a < z + hw + 0.9:
        w = min(rng.uniform(11, 19), z + hw + 1 - a)
        w = z + hw + 1 - a if z + hw + 1 - a - w < 6 else w
        split = rng.uniform(8, 14)
        for x0, x1 in ((0, split), (split, deep)):
            o.append(
                rough(
                    box(
                        "flag",
                        face + (x0 + x1) / 2,
                        a + w / 2,
                        x1 - x0 - 0.4,
                        w - 0.4,
                        high - 1.8,
                        high,
                        rng.choice(("stone", "stone2", "stone4")),
                    ),
                    rng,
                    0.14,
                )
            )
        a += w
    return o + [
        box("mantel", face + d / 2, z, d, w, y0, y1, "trim") for d, w, y0, y1 in mantel
    ]


def panelled(face, z0, z1, top, clear):
    """Board and batten over the chimney wall; `clear` is the stone and TV it runs behind."""
    o = [box("panel", face + 0.25, (z0 + z1) / 2, 0.5, z1 - z0, 0.3, top, "paint")]
    for z in (z0 + 2.3, z0 + 27, z0 + 53, 262, 300, z1 - 2.3):
        lo = clear[2] if clear[0] < z < clear[1] else 0.3
        o.append(box("batten", face + 0.8, z, 0.7, 4.4, lo, top, "paint"))
    for y in (5, 34, 66, 98):
        parts = [(z0, clear[0]), (clear[1], z1)] if y < clear[2] else [(z0, z1)]
        o += [
            box(
                "batten",
                face + 0.76,
                (a + b) / 2,
                0.6,
                b - a,
                y - 2.2,
                y + 2.2,
                "paint",
            )
            for a, b in parts
        ]
    return o


def bookcase(back, front, z0, z1, top):
    """Built-in shelves in the alcove, thinned to the things worth seeing."""
    rng = random.Random(11)
    m, w, d = (z0 + z1) / 2, z1 - z0, front - back
    o = [
        box("back", back + 0.5, m, 0.6, w, 0.3, top, "trim"),
        box("side", back + d / 2, z0 + 0.6, d, 1.2, 0.3, top, "trim"),
        box("side", back + d / 2, z1 - 0.6, d, 1.2, 0.3, top, "trim"),
    ]
    o += [
        box("casing", front + 0.4, z0 + 0.2, 1.2, 4.4, 0.3, top + 4, "trim"),
        box("casing", front + 0.4, z1 - 1.7, 1.2, 3.4, 0.3, top + 4, "trim"),
        box("casing", front + 0.45, m, 1.3, w + 3, top, top + 5, "trim"),
        box("head", front - 2, m, 4, w, top, 117, "wall"),
    ]
    levels = (6, 19, 31, 45, 60, 76, 91, 105)
    o += [
        box("shelf", back + d / 2 + 0.3, m, d - 0.6, w - 2.6, y - 1, y, "trim")
        for y in levels
    ]
    front -= 5
    a = z0 + 6
    for _ in range(13):
        t, h = rng.uniform(0.9, 1.9), rng.uniform(7, 10)
        o.append(
            box(
                "book",
                front - 3,
                a + t / 2,
                6.5,
                t - 0.12,
                45,
                45 + h,
                rng.choice(
                    ("denim", "coral", "cream", "metal", "mustard", "pine", "white")
                ),
            )
        )
        a += t
    o += [
        lathe(
            "globe",
            front - 2,
            z1 - 6,
            [
                (2, 45),
                (2, 45.4),
                (0.4, 45.8),
                (0.4, 47),
                (2.4, 48),
                (3.6, 50.4),
                (3.6, 51.6),
                (2.4, 54),
                (0.2, 55),
            ],
            "dark",
        ),
        lathe(
            "vase",
            front - 2,
            m - 3,
            [(2, 31), (3.2, 33.5), (2.6, 36), (1.2, 38)],
            "cream",
        ),
    ]
    for i in range(9):
        t = i * 2.4
        o.append(
            lathe(
                "bloom",
                front - 2 + 2.6 * math.cos(t),
                m - 3 + 3.2 * math.sin(t),
                [(0.2, 38 + i % 3), (1.7, 39.3 + i % 3), (0.2, 40.8 + i % 3)],
                rng.choice(("cream", "cream", "mustard", "leaf")),
                8,
            )
        )
    o += [
        box("frame", front - 4, z1 - 8, 0.8, 6.5, 31, 39, "metal"),
        box("print", front - 3.5, z1 - 8, 0.3, 5, 32, 38, "cream"),
        box("games", front - 4, m - 6, 9, 11, 19, 21, "coral"),
        box("games", front - 4, m - 6, 8, 10, 21, 22.8, "metal"),
        box("basket", front - 4, m + 5, 10, 11, 6, 14, "oak", 0.6),
        box("basket", front - 4, m - 8, 10, 11, 6, 14, "oak", 0.6),
    ]
    o += [
        lathe(
            "bud vase",
            front - 2,
            z0 + 3.4,
            [(1.1, 45), (1.5, 46.6), (0.8, 48.6)],
            "metal",
            12,
        )
    ] + [
        strut(
            "lavender",
            (front - 2, z0 + 3.4, 48),
            (front - 2 + 1.7 * math.cos(t), z0 + 3.4 + 1.7 * math.sin(t), 53 + i % 2),
            0.14,
            0.42,
            "heather",
            5,
        )
        for i in range(7)
        for t in (i * 0.9,)
    ]
    o += [
        box(
            "skyscraper",
            front - 3,
            z1 - 5.6,
            2.6 - i * 0.8,
            2.6 - i * 0.8,
            60 + y0,
            60 + y1,
            "birch",
        )
        for i, (y0, y1) in enumerate(((0, 3), (3, 5.4), (5.4, 6.8)))
    ] + [
        strut(
            "spire",
            (front - 3, z1 - 5.6, 66.8),
            (front - 3, z1 - 5.6, 69),
            0.2,
            0.06,
            "birch",
            6,
        )
    ]
    return o + [
        lathe(
            "ball",
            front - 3,
            m + 2,
            [(0.2, 60), (2, 60.8), (2.7, 62.7), (2, 64.6), (0.2, 65.4)],
            "oak",
        ),
        box("bear", front - 3, m - 7, 5, 5, 60, 66, "oak", 1.6),
        box("box", front - 4, m + 9, 7, 8, 60, 64, "mustard", 0.5),
    ]


def cabinet(face, z0, z1):
    m, w = (z0 + z1) / 2, z1 - z0
    o = [
        box("cabinet", face + 7.5, m, 15, w, 2.5, 25, "white"),
        box("plinth", face + 6.5, m, 12, w - 2, 0.3, 2.5, "metal"),
        box("top", face + 7.7, m, 16, w + 0.4, 25, 26.2, "white"),
    ]
    return (
        o
        + [
            box(
                "front",
                face + 15.2,
                m + s * (w / 4),
                0.7,
                w / 2 - 0.4,
                3,
                24.6,
                "white",
            )
            for s in (-1, 1)
        ]
        + receiver(face + 14.8, m + 7.5)
    )


def receiver(front, z):
    """The Denon: black case 17.1 in wide, source knob at the viewer's left, volume at the right, display between them."""
    x = front - 6.8
    o = [
        box("case", x, z, 12.4, 16.6, 26.9, 32.7, "metal"),
        box("face", front - 0.4, z, 0.8, 17.1, 26.8, 32.8, "dark"),
        box("display", front + 0.06, z + 0.6, 0.14, 7.6, 30.1, 31.7, "smoke"),
        box("door", front + 0.05, z, 0.12, 16.2, 27.3, 29.1, "metal"),
    ]
    for dz, r in ((6.4, 0.95), (-6.2, 1.25)):
        o += [
            strut(
                "ring",
                (front, z + dz, 30.8),
                (front + 0.2, z + dz, 30.8),
                r + 0.22,
                r + 0.22,
                "heather",
                28,
            ),
            strut(
                "knob",
                (front, z + dz, 30.8),
                (front + 0.95, z + dz, 30.8),
                r,
                r * 0.94,
                "dark",
                28,
            ),
        ]
    return (
        o
        + [
            box("vent", x + a, z + b, 0.5, 5.6, 32.7, 32.78, "dark")
            for a in (-4, -2.8, -1.6, -0.4, 0.8, 2)
            for b in (-3.6, 3.6)
        ]
        + [
            lathe("foot", x + a, z + b, [(1, 26.2), (1, 26.95)], "dark", 14)
            for a in (-4.5, 4.8)
            for b in (-6.4, 6.4)
        ]
    )


def tower(x, z):
    return [
        box("tower", x, z, 13, 8.5, 1, 42, "dark", 0.5),
        box("foot", x, z, 15, 10.5, 0.3, 1, "metal"),
    ]


def surround(x, z, face):
    """Black ash cabinet on a stand; `face` is where the grille points, in plan degrees."""
    c, s = math.cos(math.radians(face)), math.sin(math.radians(face))
    return [
        box("speaker", x, z, 11, 9, 24, 42, "metal", 0.5, 2, face),
        box(
            "grille", x + 5.6 * c, z + 5.6 * s, 0.7, 8.2, 24.8, 41.2, "dark", 0, 2, face
        ),
        strut("post", (x, z, 1), (x, z, 24), 1, 1, "metal"),
        box("foot", x, z, 11, 10, 0.3, 1.1, "metal", 0, 2, face),
    ]


def subwoofer(x, z):
    return [
        box("sub", x, z, 17, 15, 1, 18, "dark", 1),
        box("foot", x, z, 14, 12, 0.3, 1, "metal"),
    ]


def lounge(x, z, wood, cloth, seams=()):
    """IKEA's Poäng looking +x: 26.75 wide, 32.25 deep, 39.5 high. Each arm bends down into a leg and back along the floor."""
    arm = [
        (-12, 23.6),
        (-7, 22),
        (2, 20.9),
        (10, 20.4),
        (14.4, 18.2),
        (15.6, 13),
        (15.2, 5),
        (13.9, 1.7),
        (10, 0.8),
        (0, 0.8),
        (-14, 0.8),
    ]
    shell = [
        (14.6, 13.6),
        (8, 12.4),
        (0, 10.9),
        (-6, 10.8),
        (-9.6, 14.6),
        (-11.6, 22.5),
        (-13.6, 30),
        (-15.8, 38),
    ]
    move = lambda path: [(x + u, y) for u, y in path]
    o = [
        ribbon(n, move(path), z + s * d, w, t, wood)
        for s in (-1, 1)
        for n, path, d, w, t in (
            ("arm", arm, 12.1, 2.4, 0.95),
            ("rail", shell, 9.4, 1.7, 0.9),
        )
    ]
    o += [
        box("front", x + 14.3, z, 0.9, 21.8, 9.6, 12.6, wood),
        box("cross", x - 12.4, z, 2.4, 21.8, 0.3, 1.2, wood),
        box("cross", x - 10.6, z, 0.8, 21.8, 17, 19.4, wood),
        box("cross", x - 15.2, z, 0.8, 18, 35, 37, wood),
    ]
    seat = [(15.6, 15.6), (8, 14.4), (0, 12.9), (-4.6, 13), (-7, 16.4)]
    back = [(-9.4, 24), (-11.4, 31), (-13.5, 38.6)]
    roll = [(-13.1, 39), (-11.6, 38.2), (-9.4, 32.6), (-9, 30.4)]
    return o + [
        pad("cushion", move(seat + back), z, 22, 2.9, cloth, seams),
        pad("head roll", move(roll), z, 21.4, 2.6, cloth),
    ]


def throws(x, z):
    """Two throws over the back of the armchair at x, z."""
    fold = [
        (-5.6, 22),
        (-7.2, 29),
        (-7.8, 33),
        (-10.6, 40),
        (-13.6, 41.2),
        (-16.6, 38.6),
        (-14.6, 30),
    ]
    return [
        ribbon("throw", [(x + u, y) for u, y in fold], z + dz, w, 0.7, m)
        for dz, w, m in ((2.8, 9, "mustard"), (-4, 4.6, "cream"))
    ]


def wire_table(x, z):
    o = [
        lathe(
            "tray",
            x,
            z,
            [
                (0.2, 16.6),
                (10, 16.6),
                (10.2, 17.8),
                (9.7, 17.8),
                (9.6, 17.1),
                (0.2, 17.1),
            ],
            "white",
            32,
        ),
        lathe("ring", x, z, [(7.6, 0.3), (7.9, 0.3), (7.9, 0.9), (7.6, 0.9)], "white"),
    ]
    o.append(cushion("blanket", x, z, 11.5, 11.5, 1.2, 12.5, "blush", 1.6, seed=5))
    return o + [
        strut(
            "wire",
            (x + 7.7 * math.cos(t), z + 7.7 * math.sin(t), 0.5),
            (x + 9.6 * math.cos(t + k), z + 9.6 * math.sin(t + k), 16.6),
            0.16,
            0.16,
            "white",
            5,
        )
        for i in range(16)
        for t in (math.tau * i / 16,)
        for k in (0.5, -0.5)
    ]


def tray_table(x, z, mat, hook):
    """HAY's Don't Leave Me: a 15 in tray that its post runs up through and bends over into a handle, `hook` degrees round."""
    c, s = math.cos(math.radians(hook)), math.sin(math.radians(hook))
    o = [
        lathe(
            "tray",
            x,
            z,
            [(0.2, 17), (7, 17), (7.5, 18), (7.2, 18), (6.8, 17.3), (0.2, 17.3)],
            mat,
            32,
        )
    ]
    bend = [(0, 8.6), (0, 21.7), (0.25, 22.4), (0.9, 22.7), (3.6, 22.7)]
    o += tube("post", [(x + c * r, z + s * r, y) for r, y in bend], 0.4, mat)
    return o + [
        strut(
            "leg",
            (x, z, 9),
            (x + 7 * math.cos(t), z + 7 * math.sin(t), 0.4),
            0.4,
            0.4,
            mat,
        )
        for t in (0.4, 2.5, 4.6)
    ]


def purifier(x, z):
    return [
        lathe("cloth", x, z, [(6.6, 0.3), (6.9, 1), (6.9, 16)], "heather", 32),
        lathe(
            "cap",
            x,
            z,
            [(7, 16), (7, 21.2), (6.4, 22), (1.8, 22.2), (1.7, 21.9), (0.2, 21.9)],
            "white",
            32,
        ),
    ]


def classic_fan():
    """A fan in parts, hub at the origin at blade height: the motor, one blade along +x reaching 30 in, and an inch of downrod. The page repeats, stretches and hangs them to suit each room."""
    shape = [
        (8.5, -2.2),
        (12, -2.7),
        (27, -3.1),
        (29.4, -2.2),
        (30, 0),
        (29.4, 2.2),
        (27, 3.1),
        (12, 2.7),
        (8.5, 2.2),
    ]
    bm = bmesh.new()
    hi, lo = [
        [bm.verts.new(at(r, w, 0.2 + w * 0.2 + h)) for r, w in shape]
        for h in (0.2, -0.2)
    ]
    bm.faces.new(hi)
    bm.faces.new(lo)
    for k in range(len(shape)):
        bm.faces.new((hi[k], hi[(k + 1) % len(shape)], lo[(k + 1) % len(shape)], lo[k]))
    return [
        lathe(
            "motor",
            0,
            0,
            [
                (0.2, -9),
                (0.5, -8.4),
                (0.7, -7.6),
                (2.2, -6.6),
                (4.3, -4.6),
                (5, -2.6),
                (4.6, -1.2),
                (5.6, -0.4),
                (6, 1.6),
                (5.4, 3.6),
                (3, 5),
                (1.6, 6.4),
                (1.2, 8),
            ],
            "metal",
            36,
        ),
        finish(bm, "blade", "walnut"),
        strut("iron", (4, 0, 0.4), (11, 0, 0.1), 0.8, 0.5, "metal", 8),
        strut("rod", (0, 0, 0), (0, 0, 1), 0.55, 0.55, "metal", 14),
    ]


def drum_fan():
    """The same parts for the plain black fan with a light disc under its drum."""
    bm = bmesh.new()
    shape = [
        (5, -1.7),
        (10, -2.1),
        (29.4, -2.9),
        (30, -2.5),
        (30, 2.5),
        (29.4, 2.9),
        (10, 2.1),
        (5, 1.7),
    ]
    hi, lo = [
        [bm.verts.new(at(r, w, 0.6 + w * 0.22 + h)) for r, w in shape]
        for h in (0.15, -0.15)
    ]
    bm.faces.new(hi)
    bm.faces.new(lo)
    for k in range(len(shape)):
        bm.faces.new((hi[k], hi[(k + 1) % len(shape)], lo[(k + 1) % len(shape)], lo[k]))
    return [
        lathe(
            "motor",
            0,
            0,
            [
                (4.4, -1.4),
                (4.6, -0.4),
                (4.6, 3.6),
                (3.8, 5.6),
                (2.3, 6.4),
                (1.7, 6.6),
                (1.7, 8.2),
                (0.6, 8.4),
            ],
            "metal",
            36,
        ),
        lathe(
            "lamp",
            0,
            0,
            [(0.2, -3), (3.6, -2.9), (4.2, -2.4), (4.3, -1.4)],
            "white",
            36,
        ),
        finish(bm, "blade", "metal"),
        strut("iron", (3.6, 0, 0.6), (6.5, 0, 0.6), 0.7, 0.7, "metal", 8),
        strut("rod", (0, 0, 0), (0, 0, 1), 0.5, 0.5, "metal", 14),
    ]


def chains_fan():
    """The same parts for a small black fan whose drum holds a light and two pull chains, hung 11 inches under a flat ceiling."""
    bm = bmesh.new()
    shape = [(4.2, -1.6), (29.6, -2.5), (30, -2.2), (30, 2.2), (29.6, 2.5), (4.2, 1.6)]
    hi, lo = [
        [bm.verts.new(at(r, w, 0.2 + w * 0.2 + h)) for r, w in shape]
        for h in (0.13, -0.13)
    ]
    bm.faces.new(hi)
    bm.faces.new(lo)
    for k in range(len(shape)):
        bm.faces.new((hi[k], hi[(k + 1) % len(shape)], lo[(k + 1) % len(shape)], lo[k]))
    chains = []
    for x, z, foot in ((1.4, 3.7, -12.5), (0.6, -3.7, -12)):
        chains += [
            strut("chain", (x, z, -3.4), (x, z, foot + 1.5), 0.07, 0.07, "chrome", 5),
            strut("pull", (x, z, foot + 1.5), (x, z, foot), 0.2, 0.26, "chrome", 8),
        ]
    bpy.ops.object.select_all(action="DESELECT")
    for o in chains:
        o.select_set(True)
    bpy.context.view_layer.objects.active = chains[0]
    bpy.ops.object.join()
    return [
        lathe(
            "motor",
            0,
            0,
            [
                (3.5, -4.4),
                (3.7, -4),
                (3.7, -0.7),
                (3.55, -0.6),
                (3.55, -0.3),
                (3.7, -0.2),
                (3.7, 2.4),
                (3.2, 3),
                (0.8, 3.1),
                (0.8, 7.3),
                (1.8, 7.5),
                (2.8, 8.9),
                (3.1, 10.2),
                (3.1, 11),
            ],
            "metal",
            32,
        ),
        lathe(
            "lamp",
            0,
            0,
            [(0.2, -5.5), (2.9, -5.4), (3.4, -4.9), (3.5, -4.4)],
            "white",
            32,
        ),
        finish(bm, "blade", "metal"),
        strut("iron", (3.2, 0, 0.2), (6, 0, 0.2), 0.45, 0.45, "metal", 8),
        strut("rod", (0, 0, 0), (0, 0, 1), 0.5, 0.5, "metal", 12),
        chains[0],
    ]


def bowl_fan():
    """The same parts for the porch's bronze fans: a ribbed drum over an amber glass bowl, broad blades with notched tips, two pull chains, hung 11 inches under the boards."""
    PALETTE.update(
        {
            "aged bronze": ((0.022, 0.016, 0.012), 0.4),
            "fan blade": ((0.040, 0.036, 0.033), 0.5),
            "scavo": ((0.52, 0.41, 0.22), 0.4),
            "scavo rim": ((0.42, 0.24, 0.06), 0.4),
        }
    )
    half = [
        (8.2, 1.9),
        (10, 2.4),
        (14, 2.7),
        (24, 3.3),
        (28.2, 3.5),
        (28.5, 2.9),
        (29.3, 2.7),
        (29.5, 1.7),
        (30, 1.2),
    ]
    shape = [(r, -w) for r, w in half] + [(r, w) for r, w in reversed(half)]
    bm = bmesh.new()
    hi, lo = [
        [bm.verts.new(at(r, w, 0.4 + w * 0.2 + h)) for r, w in shape]
        for h in (0.13, -0.13)
    ]
    bm.faces.new(hi)
    bm.faces.new(lo)
    for k in range(len(shape)):
        bm.faces.new((hi[k], hi[(k + 1) % len(shape)], lo[(k + 1) % len(shape)], lo[k]))

    def joined(o):
        bpy.ops.object.select_all(action="DESELECT")
        for p in o:
            p.select_set(True)
        bpy.context.view_layer.objects.active = o[0]
        bpy.ops.object.join()
        return o[0]

    spin = lambda name, profile, mat, sides=32: lathe(name, 0, 0, profile, mat, sides)
    chains = []
    for x, z, foot in ((0.5, 0.4, -15), (-0.6, -0.3, -14.4)):
        chains += [
            strut("chain", (x, z, -7), (x, z, foot + 2), 0.07, 0.07, "aged bronze", 5),
            strut(
                "pull", (x, z, foot + 2.2), (x, z, foot), 0.24, 0.42, "aged bronze", 8
            ),
        ]
    return [
        joined(
            [
                spin(
                    "motor",
                    [
                        (5.6, -2.7),
                        (6.1, -2.4),
                        (6.1, -1.7),
                        (5.2, -1.2),
                        (3.6, -0.6),
                        (3.6, 0.8),
                        (5.3, 1.3),
                        (5.6, 1.9),
                        (5.3, 2.2),
                        (5.0, 5.0),
                        (5.3, 5.3),
                        (5.1, 5.8),
                        (3, 6.4),
                        (1.3, 6.8),
                        (0.9, 7.6),
                        (1.8, 8),
                        (2.9, 9),
                        (3.2, 10.3),
                        (3.2, 11),
                    ],
                    "aged bronze",
                ),
                spin(
                    "finial",
                    [(0.2, -8.2), (0.5, -7.9), (0.4, -7.3), (1.3, -6.9), (1.2, -6.5)],
                    "aged bronze",
                    12,
                ),
            ]
        ),
        spin(
            "lamp",
            [(0.9, -6.8), (2.7, -6.3), (4.3, -5.2), (5.2, -3.8), (5.35, -3.3)],
            "scavo",
        ),
        spin("rim", [(5.35, -3.3), (5.5, -2.5)], "scavo rim"),
        finish(bm, "blade", "fan blade"),
        joined(
            [
                strut("iron", (3.4, 0, 0), (8, 0, 0), 0.7, 0.6, "aged bronze", 8),
                *(
                    strut(
                        "prong",
                        (6.6, s * 0.5, 0),
                        (11.4, s * 1.3, 0.05 + s * 0.26),
                        0.45,
                        0.35,
                        "aged bronze",
                        6,
                    )
                    for s in (-1, 0, 1)
                ),
            ]
        ),
        strut("rod", (0, 0, 0), (0, 0, 1), 0.5, 0.5, "aged bronze", 12),
        joined(chains),
    ]


def placemats(x, z, h=30):
    return [
        box("mat", x + s * 12, z + a, 11.6, 17, h + 0.02, h + 0.24, "denim")
        for s in (-1, 1)
        for a in (-26, 0, 26)
    ]


def register(x, z, along, mat):
    """A floor vent, its long side along x or z: a metal frame round staggered rows of slots."""
    o = [box("register", x, z, 13, 5, 0.3, 0.52, mat)]
    for row in range(5):
        for i in range(-3, 4):
            u, v = x + i * 1.6 + (0.4 if row % 2 else -0.4), z + (row - 2) * 0.72
            corners = [
                (u + a, v + b, 0.54)
                for a, b in ((-0.6, -0.17), (0.6, -0.17), (0.6, 0.17), (-0.6, 0.17))
            ]
            o.append(quad("slot", corners, (0, 0, 1), "dark"))
    return spun(o, x, z, 0 if along == "x" else 90)


def bath_fan(x, z, ceiling, along="x", light=False):
    """Panasonic's WhisperFit DC grille, 13 in square and 1 3/8 in deep, slats running `along`. The FV-0511VF1 has slats all the way across; the FV-0511VFL1 (`light`) has a 4 1/2 in light panel in the middle of the same grille. Returns the grille's parts and the panel, None without one, so the panel can be lit by itself."""
    square = lambda r: [
        (x + a * r, z + b * r) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    profile = ((6.5, 0), (6.5, 0.35), (4.9, 1.375), (4.4, 1.375), (4.4, 0.5))
    bm = bmesh.new()
    rings = [
        [bm.verts.new(at(a, b, ceiling - drop)) for a, b in square(r)]
        for r, drop in profile
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    parts = [
        finish(bm, "grille", "white"),
        quad(
            "fan", [(a, b, ceiling - 0.5) for a, b in square(4.4)], (0, 0, -1), "dark"
        ),
        quad("back", [(a, b, ceiling) for a, b in square(6.5)], (0, 0, 1), "cut"),
    ]
    half = 2.25
    slats = []
    for i in range(17):
        v = (i - 8) * 0.5
        runs = (
            [(-4.4, -half), (half, 4.4)] if light and abs(v) < half else [(-4.4, 4.4)]
        )
        slats += [
            box(
                "slat",
                x + (a + b) / 2,
                z + v,
                b - a,
                0.24,
                ceiling - 1.33,
                ceiling - 0.8,
                "white",
            )
            for a, b in runs
        ]
    parts += spun(slats, x, z, 0 if along == "x" else 90)
    if not light:
        return parts, None
    return parts, box(
        "light panel", x, z, 2 * half, 2 * half, ceiling - 1.55, ceiling - 0.8, "white"
    )


def outlet(x, z, along):
    return [
        box(
            "plate",
            x,
            z,
            *((2.8, 0.4) if along == "x" else (0.4, 2.8)),
            12,
            16.6,
            "white",
        )
    ]


# three bulbs up a central pole, each turned a third of the way round from the last: (offset x, offset z, height)
BULBS = [
    (2.7 * math.cos(t), 2.7 * math.sin(t), y)
    for t, y in ((0.6, 20), (0.6 + math.tau / 3, 33), (0.6 + 2 * math.tau / 3, 45))
]
PEAK = 1000  # exported vertex colours stop at 1, so they are kept as a share of this
ABSORB, REFLECT = (
    0.04,
    0.74,
)  # of the light reaching the paper; the rest passes through. White paper bounces most of it round the inside, which evens it out
FROST = 5  # inches; frosted bulbs and thick paper blur each hot spot by about this much


def glowing(o, level):
    """Stores how brightly each vertex shines, for the bake to light the room with and the page to draw."""
    c = o.data.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(level):
        c.data[i].color = (v / PEAK, v / PEAK, v / PEAK, 1)
    return o


def cone_lamp(entity, x, z):
    """Pleated paper cone, open at both ends, on three birch legs. The paper glows by its distance and angle to each bulb inside."""
    parts = [
        strut(
            "leg",
            (x + 4 * math.cos(t), z + 4 * math.sin(t), 13),
            (x + 7 * math.cos(t), z + 7 * math.sin(t), 0.3),
            0.8,
            0.5,
            "birch",
        )
        for t in (0.5, 2.6, 4.7)
    ]
    n = 96
    rim = ((8, 10), (7.55, 18), (6.9, 29), (6, 41), (5, 53), (4.5, 59))
    bm = bmesh.new()
    rings, level = [], []
    for k in range(50):
        y = 10 + k
        (r0, y0), (r1, y1) = next((p, q) for p, q in zip(rim, rim[1:]) if y <= q[1])
        r = r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        ring = []
        for i in range(n):
            c, s = math.cos(math.tau * i / n), math.sin(math.tau * i / n)
            ridge = i % 2
            reach = 0
            for bx, bz, by in BULBS:
                d = (r * c - bx, r * s - bz, y - by)
                q = sum(v * v for v in d) + FROST**2
                reach += max(0, d[0] * c + d[1] * s) / q**1.5
            level.append((reach, ridge))
            ring.append(
                bm.verts.new(
                    at(x + (r + 0.32 * ridge) * c, z + (r + 0.32 * ridge) * s, y)
                )
            )
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    again = REFLECT / (1 - REFLECT) * sum(v for v, _ in level) / len(level)
    # square inches to square metres, and the paper folds double in each valley
    shade = glowing(
        finish(bm, "glow:" + entity, "shade"),
        [
            (1 - REFLECT - ABSORB) * (v + again) / IN**2 * (1 if ridge else 0.78)
            for v, ridge in level
        ],
    )
    seen = sorted(c.color[0] for c in shade.data.color_attributes["glow"].data)
    print(
        "paper glow",
        [round(seen[int(q * (len(seen) - 1))], 4) for q in (0, 0.1, 0.5, 0.9, 1)],
    )
    core = [strut("pole", (x, z, 9), (x, z, 50), 0.35, 0.35, "metal")] + [
        strut(
            "arm", (x, z, y - 2), (x + bx * 0.6, z + bz * 0.6, y - 1), 0.5, 0.7, "metal"
        )
        for bx, bz, y in BULBS
    ]
    dull = len(core)
    core += [
        lathe(
            "bulb",
            x + bx,
            z + bz,
            [
                (0.02, y - 1.3),
                (0.9, y - 0.9),
                (1.25, y),
                (0.9, y + 0.9),
                (0.02, y + 1.3),
            ],
            "shade",
            14,
        )
        for bx, bz, y in BULBS
    ]
    top = PEAK * max(c.color[0] for c in shade.data.color_attributes["glow"].data)
    for i, o in enumerate(core):
        glowing(o, [top * (0.25 if i < dull else 4)] * len(o.data.vertices))
    bpy.ops.object.select_all(action="DESELECT")
    for o in core:
        o.select_set(True)
    bpy.context.view_layer.objects.active = core[0]
    bpy.ops.object.join()
    core[0].name = "glow:" + entity
    core[0].hide_render = True
    return parts, [shade, core[0]]


THIN = 3


def fluff_lamp(entity, x, z, y, r, foot):
    """A ball of white paper feathers `y` inches up, on a stand from `foot`: a tall pole out of a ring on the floor, or a short one out of a disc on a shelf."""
    rng = random.Random(int(x * 7 + z))
    tall = y - r - foot > 12
    if tall:
        ring = [
            (x + 7 * math.cos(t), z + 7 * math.sin(t), foot + 0.5)
            for t in (math.tau * i / 28 for i in range(29))
        ]
        parts = tube("ring", ring, 0.5, "white", 6) + [
            strut("bar", (x - 7, z, foot + 0.5), (x, z, foot + 0.5), 0.5, 0.5, "white")
        ]
    else:
        parts = [
            lathe(
                "disc",
                x,
                z,
                [(2.6, foot), (2.6, foot + 0.6), (0.3, foot + 0.8)],
                "white",
            )
        ]
    parts.append(
        strut("pole", (x, z, foot + 0.4), (x, z, y - r * 0.8), 0.4, 0.4, "white")
    )
    # thin feathers let the bulb show through, so the ball reads brighter than thick paper would
    through = THIN / (r**2 + FROST**2) / (1 - REFLECT) * (1 - REFLECT - ABSORB) / IN**2
    bm = bmesh.new()
    level = []
    n = round(5.2 * r**1.4 + 60)
    for i in range(n):
        up = 1 - 2 * (i + 0.5) / n
        t = i * 2.399963
        flat = math.sqrt(1 - up * up)
        out = Vector((flat * math.cos(t), flat * math.sin(t), up))
        turn_by = rng.uniform(0, math.tau)
        side = out.orthogonal().normalized()
        side = side * math.cos(turn_by) + out.cross(side) * math.sin(turn_by)
        along = out.cross(side)
        w, l, lift = (
            r * rng.uniform(a, b) for a, b in ((0.16, 0.26), (0.24, 0.4), (0.06, 0.24))
        )
        curl = r * rng.uniform(0.03, 0.12)
        shine = rng.uniform(0.35, 1.25)
        rows = []
        for a in (-1, 0, 1):
            row = []
            for b in (-1, 0, 1):
                h = (
                    r * 0.86
                    + lift * (a + 1) / 2
                    + curl * abs(b) * (1 if i % 2 else -0.6)
                )
                spot = out * h + side * w * b * (1 - 0.3 * (a > 0)) + along * l * a
                row.append(bm.verts.new(at(x, z, y) + spot * IN))
                level.append(
                    through * shine * (1.25 - 0.4 * (a + 1) / 2 - 0.15 * abs(b))
                )
            rows.append(row)
        for p, q in zip(rows, rows[1:]):
            for k in (0, 1):
                bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    core = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r * 0.86 * IN)["verts"]
    for v in core:
        v.co = v.co * (1 + 0.05 * noise.noise(v.co * 60)) + at(x, z, y)
        level.append(through * (0.95 + 0.7 * noise.noise(v.co * 45)))
    me = bpy.data.meshes.new("glow:" + entity)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("glow:" + entity, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material("shade"))
    return parts, [glowing(o, level)]


def signe(entity, x, z, angle):
    """White gradient tube standing in an oak puck, lit toward the wall it washes."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [
        lathe("puck", x, z, [(2.1, 0.3), (2.2, 7.6), (0.2, 7.8)], "oak", 24),
        box("spine", x, z, 1, 1.2, 7.6, 58, "white", 0, 2, angle),
    ], [
        box(
            "glow:" + entity,
            x + 0.85 * c,
            z + 0.85 * s,
            0.7,
            1.1,
            8,
            57.6,
            "shade",
            0,
            2,
            angle,
        )
    ]


WASHER = (
    0.5,
    3,
    1.79,
    1.2,
)  # inches: window's lower lip, how fast it steepens, case radius, flat toward the wall


def washer_rise(u):
    """Height of the slanted cut `u` inches toward the wall from the case's axis."""
    lip, bend, r, flat = WASHER
    return lip + 0.3 + 5.4 * (1 - max(0, 1 - (flat - u) / (r + flat)) ** bend)


def washer_lights():
    """The three stacked lamps: (offset toward the wall, height, upward tilt in degrees)."""
    return [
        (
            u,
            washer_rise(u),
            math.degrees(math.atan2(0.02, washer_rise(u) - washer_rise(u + 0.02))),
        )
        for u in (0.98, 0.62, 0.12)
    ]


def wall_wash(entity, x, z, angle):
    """Hue Play wall washer, white: a 6.2 in aluminium cylinder cut on a slant toward the wall, three lamps stacked behind smoked glass in the cut."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    _, _, r, flat = WASHER
    P = lambda u, v, y: at(x + u * c - v * s, z + u * s + v * c, y)
    n = 26
    us = [
        -r + (flat + r) * (1 - math.cos(math.pi / 2 * i / n)) for i in range(1, n + 1)
    ]
    half = lambda u, r: math.sqrt(max(0, r * r - u * u))
    shell = bmesh.new()
    glass = bmesh.new()
    V, G = (lambda *p: shell.verts.new(P(*p))), (lambda *p: glass.verts.new(P(*p)))
    apex = [
        V(-r, 0, 0.3),
        V(-r, 0, washer_rise(-r)),
        V(-r + 0.17, 0, washer_rise(-r) - 0.02),
        G(-r + 0.17, 0, washer_rise(-r) - 0.3),
    ]
    last = {-1: apex[:3], 1: apex[:3]}
    pane = None
    for u in us:
        y = washer_rise(u)
        inner = half(u * 0.905, r - 0.17)
        row = {
            k: [V(u, k * half(u, r), 0.3), V(u, k * half(u, r), y), V(u, k * inner, y)]
            for k in (-1, 1)
        }
        for k in (-1, 1):
            for a in (0, 1):
                f = [last[k][a], row[k][a], row[k][a + 1], last[k][a + 1]]
                shell.faces.new(f)
        edge = [G(u, k * inner, y - 0.1) for k in (-1, 1)]
        glass.faces.new(
            [apex[3], *edge] if pane is None else [pane[0], pane[1], edge[1], edge[0]]
        )
        pane = edge
        last = row
    shell.faces.new(
        [last[-1][0], last[1][0], last[1][1], last[1][2], last[-1][2], last[-1][1]]
    )
    lamps = []
    for u, y, tilt in washer_lights():
        t = math.radians(tilt)
        run = math.cos(t + math.pi / 2), math.sin(t + math.pi / 2)
        bm = bmesh.new()
        out = 0.06
        bm.faces.new(
            [
                bm.verts.new(
                    P(
                        u + run[0] * a * 0.27 + math.cos(t) * out,
                        b,
                        y + run[1] * a * 0.27 + math.sin(t) * out,
                    )
                )
                for a, b in (
                    (-1, -0.72),
                    (-0.6, -0.85),
                    (0.6, -0.85),
                    (1, -0.72),
                    (1, 0.72),
                    (0.6, 0.85),
                    (-0.6, 0.85),
                    (-1, 0.72),
                )
            ]
        )
        lamps.append(finish(bm, "glow:" + entity, "shade"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in lamps:
        o.select_set(True)
    bpy.context.view_layer.objects.active = lamps[0]
    bpy.ops.object.join()
    case = finish(shell, "wash", "white", True)
    case.data.set_sharp_from_angle(angle=math.radians(40))
    return [case, finish(glass, "window", "smoke", True)], [lamps[0]]


def toy_box(x, z):
    """Chance's toys: a slumped grey cloth box, its striped lining folded down over the rim, heaped full."""
    corners = oblong(0, 0, 16, 11, 2.6)
    corners.append(corners[0])
    n = 88
    outline = []
    reach = [0]
    for p, q in zip(corners, corners[1:]):
        reach.append(reach[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    for i in range(n):
        t = reach[-1] * i / n
        k = max(k for k, r in enumerate(reach) if r <= t)
        f = (t - reach[k]) / (reach[k + 1] - reach[k])
        outline.append(
            tuple(a + (b - a) * f for a, b in zip(corners[k], corners[k + 1]))
        )
    # (share of the way from floor to rim, outward push, drop below the rim) from the floor up, out round the cuff, over the rim and down inside
    profile = [
        (0, -0.3, 0),
        (0.2, 0.25, 0),
        (0.42, 0.5, 0),
        (0.68, 0.2, 0),
        (0.68, 0.75, 0),
        (0.85, 0.65, 0),
        (1, 0.35, 0),
        (1, 0, -0.12),
        (1, -0.45, 0.3),
        (1, -0.7, 1.6),
        (1, -0.7, 3.2),
    ]
    bm = bmesh.new()
    rings = []
    for level, out, drop in profile:
        ring = []
        for a, b in outline:
            l = math.hypot(a, b)
            sag = 1.5 * noise.noise(Vector((a * 0.16, b * 0.16, 2))) - (
                1.6 * max(0, 1 - abs(a + 3) / 5) if b > 3 else 0
            )
            fold = level * (
                0.9 * noise.noise(Vector((a * 0.22, b * 0.22, level * 1.3)))
                + 0.3 * noise.noise(Vector((a * 0.8, b * 0.8, level * 2 + 5)))
            )
            k = 1 + (out + fold) / l
            ring.append(
                bm.verts.new(at(x + a * k, z + b * k, 0.3 + (8.6 + sag) * level - drop))
            )
        rings.append(ring)
    for r, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            bm.faces.new(
                (lower[i], lower[(i + 1) % n], upper[(i + 1) % n], upper[i])
            ).material_index = 0 if r < 3 else 1 + i % 2
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1]).material_index = 3
    cloth = finish(bm, "cloth box", "heather", True)
    o = [cloth]
    for m in ("cream", "dark", "bark"):
        cloth.data.materials.append(material(m))
    ball = lambda n, bx, bz, y, r, m: lathe(
        n,
        x + bx,
        z + bz,
        [
            (
                max(0.04, r * math.sin(math.pi * i / 9)),
                y - r * math.cos(math.pi * i / 9),
            )
            for i in range(10)
        ],
        m,
        18,
    )
    o += [
        ball("ball", 5, -0.2, 8.4, 2.2, "yellow"),
        ball("ball", 0.9, 2.6, 8.3, 1.8, "coral"),
        ball("ball", 1.6, -3.4, 8.8, 2, "pine"),
    ]
    # a black plush with white paws, one leg flopped over the front
    o += (
        [
            ball("plush", -4.4, -1.4, 8.9, 2.9, "metal"),
            ball("head", -4.8, 1.2, 11, 2, "metal"),
            ball("snout", -4.8, 2.8, 10.7, 0.9, "cream"),
        ]
        + [ball("ear", -4.8 + s * 1.5, 0.9, 12.6, 0.7, "metal") for s in (-1, 1)]
        + [ball("nose", -4.8, 3.6, 10.9, 0.35, "coral")]
    )
    limb = [(-3.2, 1.6, 8.6), (-2.8, 4.6, 8.8), (-2.6, 6.9, 7.4), (-2.5, 7.4, 4.4)]
    o += (
        [
            strut(
                "limb",
                (x + p[0], z + p[1], p[2]),
                (x + q[0], z + q[1], q[2]),
                0.95,
                0.95,
                "metal",
                12,
            )
            for p, q in zip(limb, limb[1:])
        ]
        + [ball("joint", a, b, y, 0.95, "metal") for a, b, y in limb[1:3]]
        + [ball("paw", *limb[3], 1.1, "cream")]
    )
    o += [
        strut(
            "bone",
            (x + 0.2, z + 0.8, 10.4),
            (x + 1.6, z - 3.4, 11.8),
            0.75,
            0.75,
            "cream",
            12,
        )
    ] + [
        ball("knuckle", a, b, y, 1.05, "cream")
        for a, b, y in (
            (-0.6, 1.2, 10.3),
            (0.8, 1.5, 10.3),
            (1, -4, 11.9),
            (2.4, -3.8, 11.9),
        )
    ]
    path = [
        (5, 3.4, 9.6),
        (7.4, 3.6, 10.2),
        (9.2, 3.4, 9.7),
        (9.8, 3, 7.4),
        (9.9, 2.6, 5),
        (10.2, 2.2, 2.6),
        (11.4, 1.6, 1.1),
        (13.8, 0.8, 0.9),
        (16.4, 1.4, 0.9),
    ]
    o += [
        strut(
            "rope",
            (x + p[0], z + p[1], p[2]),
            (x + q[0], z + q[1], q[2]),
            0.55,
            0.55,
            m,
            10,
        )
        for p, q, m in zip(path, path[1:], ("coral", "mustard", "denim", "blush") * 2)
    ] + [
        ball("knot", *path[i], 1.05, m)
        for i, m in ((1, "mustard"), (5, "coral"), (8, "denim"))
    ]
    return o + [
        strut(
            "fray", (x + 17, z + 1.5, 0.9), (x + 19, z + 1.6 + a, 0.6), 0.25, 0.1, m, 5
        )
        for a, m in ((-0.9, "coral"), (-0.3, "cream"), (0.3, "mustard"), (0.9, "denim"))
    ]


def chandelier(x, z, hub, ceiling, tiers):
    """A black candle chandelier: arms sweep up from a hub at height `hub`, on a stem and a chain from a canopy at `ceiling`.

    Each tier is (arms, reach to the candle, rise from the hub to its drip pan, plan degrees of the first arm). A tier that rises further than it reaches leaves the hub's top and bends out in an S; any other leaves its side. Returns the baked pieces and the bulbs, which are glass in the room's `globe` color and belong in its panes()."""
    o = [
        lathe(
            "hub",
            x,
            z,
            [
                (0.3, hub + 0.8),
                (2, hub + 0.8),
                (2.1, hub + 0.6),
                (2.1, hub - 0.5),
                (0.6, hub - 1),
                (0.6, hub - 1.4),
                (0.35, hub - 1.7),
                (0.6, hub - 2.1),
                (0.05, hub - 3),
            ],
            "metal",
            16,
        )
    ]
    bulbs = []
    highest = 0
    for arms, reach, rise, start in tiers:
        highest = max(highest, rise)
        if rise > reach:
            line = [
                (0.18, 0.06),
                (0.21, 0.3),
                (0.42, 0.49),
                (0.8, 0.64),
                (0.98, 0.8),
                (1, 0.95),
            ]
        else:
            line = [
                (0.14, 0),
                (0.4, -0.08),
                (0.66, 0.04),
                (0.88, 0.34),
                (0.98, 0.68),
                (1, 0.92),
            ]
        line = curve([(u * reach, v * rise) for u, v in line], 3)
        top = hub + rise
        for i in range(arms):
            a = math.radians(start + 360 * i / arms)
            c, s = math.cos(a), math.sin(a)
            px, pz = x + reach * c, z + reach * s
            o += tube(
                "arm",
                [(x + u * c, z + u * s, hub + v) for u, v in line],
                0.24,
                "metal",
                6,
            )
            o.append(
                lathe(
                    "candle",
                    px,
                    pz,
                    [
                        (0.32, top - 0.9),
                        (0.32, top - 0.2),
                        (1.2, top),
                        (0.46, top + 0.12),
                        (0.46, top + 2.2),
                        (0.05, top + 2.25),
                    ],
                    "metal",
                    10,
                )
            )
            bulbs.append(
                lathe(
                    "glass:globe",
                    px,
                    pz,
                    [
                        (0.36, top + 2.2),
                        (0.72, top + 3),
                        (0.7, top + 3.8),
                        (0.34, top + 4.9),
                        (0.02, top + 5.9),
                    ],
                    "globe",
                    10,
                )
            )
    stem = hub + highest + 9.3
    o += [
        strut("stem", (x, z, hub + 0.6), (x, z, stem), 0.34, 0.34, "metal", 8),
        lathe(
            "canopy",
            x,
            z,
            [
                (2.45, ceiling),
                (2.45, ceiling - 1),
                (2.2, ceiling - 1.25),
                (0.3, ceiling - 1.3),
            ],
            "metal",
            20,
        ),
    ]
    drop = ceiling - 1.1 - stem
    links = max(1, round(drop / 1.25))
    step = drop / links
    for i in range(links):
        y = stem + step * (i + 0.5)
        flat = [
            (0.42 * math.cos(t), 0.5 * step * 1.22 * math.sin(t))
            for t in (math.tau * k / 6 for k in range(7))
        ]
        flat[-1] = flat[0]
        o += tube(
            "link",
            [(x + u, z, y + v) if i % 2 else (x, z + u, y + v) for u, v in flat],
            0.13,
            "metal",
            4,
        )
    return o, bulbs


def windows(x, z, w, y0, y1, units):
    """Tall double-hung sashes side by side in one casing."""
    o = [
        box("casing", x + a, z + 7, 3.4, 1.2, y0 - 3, y1 + 3.5, "trim")
        for a in (-1.4, w + 1.4)
    ] + [
        box("casing", x + w / 2, z + 7.1, w + 6, 1.4, y1, y1 + 3.8, "trim"),
        box("sill", x + w / 2, z + 5.4, w + 6, 6, y0 - 1.2, y0, "trim"),
        box("apron", x + w / 2, z + 7, w + 4, 1, y0 - 4, y0 - 1.2, "trim"),
    ]
    u = w / units
    mid = y0 + (y1 - y0) * 0.46
    o += [
        box("mullion", x + u * i, z + 3.4, 3.6, 3, y0, y1, "trim")
        for i in range(units + 1)
    ]
    for i in range(units):
        c = x + u * (i + 0.5)
        o += [
            box("rail", c, z + 2.6, u - 3.6, 1.6, y - 0.9, y + 0.9, "trim")
            for y in (y0 + 1.2, mid, y1 - 1.2)
        ] + [
            box("stile", c + s * (u / 2 - 2.5), z + 2.6, 1.3, 1.4, y0, y1, "trim")
            for s in (-1, 1)
        ]
    return o


def six_panel(x, z, w, y1, rot):
    """A white six-panel door leaf hung at x, z and running w along +x before turning, with black knobs and hinges."""
    L_ = lambda n, u0, u1, y0, y2, t, m="trim", r=0: box(
        n, x + (u0 + u1) / 2, z, u1 - u0, t, y0, y2, m, r
    )
    s, m = 4.4, w / 2
    o = [
        L_("stile", a, b, 0.6, y1, 1.4)
        for a, b in ((0, s), (m - s / 2, m + s / 2), (w - s, w))
    ]
    o.append(L_("slab", 0.2, w - 0.2, 0.8, y1 - 0.2, 0.7))
    rows = ((8.6, 32), (39.5, 64), (68, y1 - 5))
    for a, b in ((s, m - s / 2), (m + s / 2, w - s)):
        edges = [0.6, *(v for r in rows for v in r), y1]
        o += [L_("rail", a, b, p, q, 1.4) for p, q in zip(edges[::2], edges[1::2])]
        for p, q in rows:
            o += [
                L_("field", a + 1.5, b - 1.5, p + 1.5, q - 1.5, 1.2),
            ]
    for d in (-1, 1):
        o += [
            strut(
                "rose",
                (x + w - 2.6, z + d * 0.7, 36),
                (x + w - 2.6, z + d * 1.1, 36),
                1.25,
                1.25,
                "metal",
                16,
            ),
            strut(
                "knob",
                (x + w - 2.6, z + d * 1.1, 36),
                (x + w - 2.6, z + d * 2.7, 36),
                0.5,
                1.15,
                "metal",
                16,
            ),
        ]
    o += [
        box("hinge", x - 0.1, z, 0.6, 1.8, y, y + 3.6, "metal")
        for y in (9, 38, y1 - 11)
    ]
    return spun(o, x, z, rot)


def shutter_door(x, z, w, y1, knob):
    """Porch door: white leaf, long light, plantation louvres, its knob that far from the low-x edge."""
    o = [
        box("casing", x + a, z + 7, 3.4, 1.2, 0.3, y1 + 3.5, "trim")
        for a in (-1.4, w + 1.4)
    ] + [box("casing", x + w / 2, z + 7.1, w + 6, 1.4, y1, y1 + 3.8, "trim")]
    o += [box("stile", x + a, z + 4.4, 6, 1.8, 0.4, y1, "trim") for a in (3, w - 3)] + [
        box("rail", x + w / 2, z + 4.4, w - 12, 1.8, a, b, "trim")
        for a, b in ((0.4, 11), (y1 - 6, y1))
    ]
    y = 12.4
    while y < y1 - 7:
        o.append(
            quad(
                "louvre",
                [
                    (x + 6, z + 5.6, y - 0.8),
                    (x + w - 6, z + 5.6, y - 0.8),
                    (x + w - 6, z + 3.4, y + 0.8),
                    (x + 6, z + 3.4, y + 0.8),
                ],
                (0, 0.6, 0.8),
                "trim",
            )
        )
        y += 2.6
    return o + [
        strut(
            "knob", (x + knob, z + 5.2, 36), (x + knob, z + 7.6, 36), 0.9, 1.1, "metal"
        ),
        box("rod", x + w / 2, z + 6, 0.7, 0.5, 13, y1 - 8, "trim"),
    ]


def matic(name="matic", face="cat"):
    """A Matic robot at the origin, nose toward -z: white tub, black crown, white lid with a cat's or a dog's face for a sticker, big side wheels, roller head."""
    PALETTE.update(
        {
            "matic tyre": ((0.012, 0.013, 0.015), 0.84),
            "matic crown": ((0.006, 0.007, 0.009), 0.29),
            "matic lens": ((0.002, 0.003, 0.005), 0.17),
            "matic ring": ((0.88, 1, 0.9), 0.4),
            "matic display": ((0.046, 0.054, 0.063), 0.21),
            "matic fur": ((0.29, 0.21, 0.17), 0.58),
            "matic tag": ((0.84, 0.023, 0.019), 0.52),
        }
    )
    o = [
        plate("tub", oblong(0, 0, 8.44, 10.9, 1.35), 0.38, 6.62, "white", 0.35),
        plate("crown", oblong(0, 0, 8.74, 10.96, 1.35), 6.62, 7.7, "matic crown", 0.13),
        plate("lid", oblong(0, 0.91, 7.68, 8.13, 1.15), 7.68, 7.76, "white", 0.035),
        plate(
            "display", oblong(0, -4.3, 3.68, 1.28, 0.19), 7.69, 7.72, "matic display"
        ),
        lathe("sensor", 2.92, -4.22, [(0.4, 7.71), (0.24, 7.72)], "dark"),
        lathe("glass", 2.92, -4.22, [(0.24, 7.72), (0.2, 7.74)], "matic lens"),
        lathe("button", -3.48, -3.32, [(0.32, 7.71), (0.29, 7.73)], "dark"),
        lathe("ring", -2.94, -4.46, [(0.41, 7.71), (0.41, 7.74)], "matic ring", 36),
        lathe("button", -2.94, -4.46, [(0.35, 7.74), (0.35, 7.75)], "matic lens", 36),
        box("head", 0, -7.93, 9.4, 3.34, 0.14, 3, "white", 0.64, 5),
        box("neck", 0, -5.98, 3.7, 2.3, 0.6, 2.68, "white", 0.5, 3),
        box("brush", 0, -7.93, 8.55, 2.6, 0.04, 0.34, "metal"),
    ]
    front = Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(math.pi, 4, "Y")
    for part in [
        plate("badge", oblong(0, -4.62, 2.96, 2.55, 0.22), 5.44, 5.47, "matic tag"),
        box("stripe", 0, -4.25, 2.96, 1.22, 5.47, 5.48, "white"),
    ]:
        part.data.transform(front)
        o.append(part)

    def lettering(words, size, x, z, y, transform):
        text = bpy.data.curves.new("label", "FONT")
        text.body, text.size, text.align_x, text.resolution_u = (
            words,
            size * IN,
            "CENTER",
            2,
        )
        label = bpy.data.objects.new("label", text)
        bpy.context.collection.objects.link(label)
        mesh = bpy.data.meshes.new_from_object(label)
        bpy.data.objects.remove(label)
        mesh.transform(Matrix.Translation(at(x, z, y)) @ transform)
        mesh.materials.append(material("matic crown"))
        label = bpy.data.objects.new("label", mesh)
        bpy.context.collection.objects.link(label)
        o.append(label)

    lettering("Hello\nmy name is", 0.32, 0, -5.49, 5.5, front)
    lettering("matic", 0.56, -3.06, -6.96, 3.01, Matrix.Rotation(math.pi, 4, "Z"))
    for s in (-1, 1):
        x = s * 1.98
        o += [
            strut("bezel", (x, -5.46, 7.15), (x, -5.49, 7.15), 0.41, 0.36, "dark", 24),
            strut(
                "lens",
                (x, -5.49, 7.15),
                (x, -5.495, 7.15),
                0.33,
                0.33,
                "matic lens",
                24,
            ),
            strut("iris", (x, -5.495, 7.15), (x, -5.5, 7.15), 0.1, 0.08, "metal", 16),
            strut(
                "tyre",
                (s * 3.86, -1.08, 3.1),
                (s * 4.64, -1.08, 3.1),
                3.1,
                3.1,
                "matic tyre",
                64,
            ),
            strut(
                "hub",
                (s * 4.61, -1.08, 3.1),
                (s * 4.7, -1.08, 3.1),
                2.91,
                2.88,
                "white",
                64,
            ),
        ]
    ink = lambda n, points, m, layer=0: plate(
        n, [(x * 0.88, z) for x, z in points], 7.75, 7.77 + layer * 0.01, m
    )

    def oval(x, z, w, d, rot=0):
        a = math.radians(rot)
        return [
            (
                x + u * math.cos(a) - v * math.sin(a),
                z + u * math.sin(a) + v * math.cos(a),
            )
            for u, v in (
                (w / 2 * math.cos(t), d / 2 * math.sin(t))
                for t in (math.tau * i / 20 for i in range(20))
            )
        ]

    if face == "dog":
        o += [
            ink("patch", oval(-2.05, 2.6, 2.9, 2.2, 20), "hide"),
            ink("muzzle", oval(0, -0.2, 4.6, 2.2), "blush"),
            ink("muzzle", oval(0, -0.05, 4.3, 2), "cream", 1),
            ink("tongue", oval(-0.45, -1.5, 1.4, 1.3), "rose", 1),
            ink("nose", oval(0, 0.75, 1.7, 0.95), "leather", 2),
            ink("lip", oval(0, -0.25, 0.14, 1.2), "leather", 2),
            ink("lip", oval(0.75, -0.9, 1.6, 0.14, 12), "leather", 2),
            ink("lip", oval(-0.75, -0.9, 1.6, 0.14, -12), "leather", 2),
        ]
        for s in (-1, 1):
            o += [
                ink("eye", oval(s * 2.1, 2.35, 1.5, 0.95, -s * 12), "dark", 1),
                ink("glint", oval(s * 1.95, 2.6, 0.4, 0.28), "white", 2),
            ]
    else:
        for s in (-1, 1):
            ear = [
                (s * x, z)
                for x, z in [
                    (3.51, 4.53),
                    (2.94, 4.47),
                    (1.48, 3.96),
                    (1.4, 3.77),
                    (3.3, 2.48),
                    (3.52, 2.57),
                    (3.68, 4.26),
                ]
            ]
            mid = [sum(p[i] for p in ear) / len(ear) for i in (0, 1)]
            o += [
                ink("ear", ear, "walnut"),
                ink(
                    "inner ear",
                    [
                        (mid[0] + (x - mid[0]) * 0.75, mid[1] + (z - mid[1]) * 0.75)
                        for x, z in ear
                    ],
                    "blush",
                    1,
                ),
            ]
            for i in range(3):
                mark = oval(s * (2.43 + 0.27 * i), 3.74 - 0.16 * i, 0.09, 0.48, s * 32)
                o.append(ink("tuft", mark, "dark", 2))
            o += [
                ink(
                    "eye",
                    [
                        (s * x, z)
                        for x, z in [
                            (0.89, 1.65),
                            (1.02, 2.1),
                            (1.46, 2.42),
                            (2.02, 2.43),
                            (2.92, 1.45),
                            (3, 1.21),
                            (2.23, 1.38),
                            (1.38, 1.16),
                        ]
                    ],
                    "matic fur",
                ),
                ink("pupil", oval(s * 1.55, 1.66, 1.05, 0.91), "dark", 1),
                ink("glint", oval(s * 1.65, 1.82, 0.23, 0.2), "white", 2),
            ]
            o += [
                ink(
                    "whisker",
                    oval(s * 3, -0.1 - i * 0.42, 1.5, 0.085, s * (1 - i) * 10),
                    "leather",
                )
                for i in range(3)
            ]
        o += [
            ink("muzzle", oval(0, -0.41, 3.52, 2.26), "matic fur"),
            ink("nose", [(-0.65, 0.37), (0.65, 0.37), (0, -0.39)], "dark", 1),
            ink("mouth", oval(0, -0.59, 0.11, 0.8), "dark", 1),
            *[
                ink("lip", oval(s * 0.6, -1.05, 1.28, 0.11, -s * 12), "dark", 1)
                for s in (-1, 1)
            ],
        ]
    bpy.ops.object.select_all(action="DESELECT")
    for p in o:
        p.select_set(True)
    bpy.context.view_layer.objects.active = o[0]
    bpy.ops.object.join()
    o[0].name = name
    o[0].hide_render = True
    return o[0]
