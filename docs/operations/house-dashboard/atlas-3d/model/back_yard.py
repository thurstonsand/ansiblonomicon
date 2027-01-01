"""The fenced yard, with the two ways down from the screened porch."""

import math
import random

import front_yard as yard
from front_yard import beam, height, post, railing
from house import DOWN
from kit import *

ROOM, OPENINGS, FLOORS = [], [], []
EDGES, ROOF, TALL = yard.EDGES, yard.ROOF, yard.TALL
CANVAS, CROWN = None, 0
OUTDOORS = GROUNDS = CLOSE = True
FAR, FAR_TRIANGLES = 1024, 65000
M = "stair timber"
PALETTE[M] = ((0.33, 0.25, 0.19), 0.85)
PALETTE.update(
    {
        "siding, south": (yard.TAN, 0.85),
        "coil": ((0.031, 0.037, 0.042), 0.76),
        "guard": ((0.41, 0.423, 0.43), 0.45),
        "carrier": ((0.025, 0.06, 0.33), 0.35),
        "drain line": ((0.014, 0.013, 0.011), 0.8),
    }
)


OUTER, INNER = -6, 28


def flights():
    return [
        (False, 98, 180, 278, 331, 9, height(294, 180) + 0.7),
        (True, 344, 494, OUTER, INNER, 16, DOWN),
    ]


def stairs():
    top = -1.5
    o = []
    edge = OUTER - 2
    pitch = (98 - edge) / 19
    for i in range(19):
        z = edge + (i + 0.5) * pitch
        end = 344 if z < INNER else 351.8
        if z + pitch / 2 > 77.5 and z - pitch / 2 < 82.5:
            end = 350.4
        o.append(
            box(
                "landing",
                (276 + end) / 2,
                z,
                end - 276,
                pitch - 0.15,
                top - 1.4,
                top,
                M,
                0.08,
            )
        )
    for x in (278, 298, 320, 342):
        o.append(
            box("joist", x, (edge + 98) / 2, 1.5, 98 - edge, top - 10.6, top - 1.4, M)
        )
    for z in (edge + 1, 97):
        o.append(box("rim", 310, z, 68, 1.6, top - 10.6, top - 1.4, M))
    for x, z in (
        (278, OUTER),
        (278, 97),
        (344, OUTER),
        (344, INNER),
        (331, 97),
        (350, 86),
    ):
        o.append(post("newel", x, z, 3.5, height(x, z) - 6, top + 34.4, M))
    for p, q in [
        ((278, OUTER), (344, OUTER)),
        ((278, OUTER), (278, 97)),
        ((331, 97), (350, 86)),
    ]:
        o += railing((*p, top), (*q, top), M, 2, 2)

    # The short flight ends on the walk. The long one's bottom landing opens sideways onto the deck.
    for long, start, end, left, right, n, base in flights():

        def point(a, b, y):
            return (a, b, y) if long else (b, a, y)

        rise, run = (top - base) / n, (end - start) / (n - 1)
        for i in range(1, n):
            y, a = top - i * rise, start + (i - 1) * run
            for t in (0.25, 0.75):
                o.append(
                    beam(
                        "step",
                        point(a + t * run, left, y - 1.4),
                        point(a + t * run, right, y - 1.4),
                        run / 2 - 0.12,
                        1.4,
                        M,
                    )
                )
            o.append(
                beam(
                    "riser",
                    point(a + 0.6, left, y + 0.25),
                    point(a + 0.6, right, y + 0.25),
                    1.15,
                    rise - 1.65 if long else 4.5,
                    M,
                )
            )
        for b in (left, (left + right) / 2, right):
            o.append(
                beam(
                    "stringer",
                    point(start, b, top - rise - 12.2),
                    point(end, b, base - 12.2),
                    1.55,
                    10.8,
                    M,
                )
            )
        for b in (left, right):
            x, z, _ = point(end, b, base)
            o.append(
                post("foot", x, z, 3.5, min(height(x, z), base) - 6, base + 34.4, M)
            )
            o += railing(point(start, b, top), point(end, b, base), M, 2, 2)
    # The walk ends on a skew joint across the foot of the short flight.
    left, right = yard.F["walks"][1]["joints"][-1]
    o += yard.paving(
        "apron", [left, (276, 174), (335, 174), (335, 215), right], "walk pale", step=6
    )
    for x in range(315, 324):
        o.append(
            beam(
                "grate",
                (x, 191, height(x, 191) + 0.75),
                (x, 200, height(x, 200) + 0.75),
                0.78,
                0.22,
                "gate iron",
            )
        )
    for x in (495, 534):
        o.append(box("rim", x, (edge + 34) / 2, 1.5, 34 - edge, DOWN - 10, DOWN - 1, M))
    for i in range(7):
        o.append(
            box(
                "footboard",
                497 + i * 5.8,
                (edge + 35) / 2,
                5.62,
                35 - edge,
                DOWN - 1,
                DOWN + 0.3,
                M,
            )
        )
    o.append(post("foot", 534, OUTER, 3.5, height(534, OUTER) - 5, DOWN + 34.4, M))
    o += railing((494, OUTER, DOWN), (534, OUTER, DOWN), M, 2, 2)
    o += railing((534, OUTER, DOWN), (536.85, 32.9, DOWN), M, 2, 2)
    return o


def rock(x, z, y, w, d, h, rng):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts:
        a, b, c = v.co * rng.uniform(0.86, 1.13)
        v.co = at(x + a * w / 2, z + b * d / 2, y + c * h / 2)
    turn(bm, x, z, rng.uniform(-24, 24))
    return finish(
        bm, "stone", rng.choice(["stone", "stone2", "stone3", "stone4"]), True
    )


def condenser(z, bottom):
    x = 950
    top = bottom + 38
    o = [
        box("pad", x, z, 34, 34, bottom - 6, bottom, "walk pale", 0.45),
        box("coil", x, z, 30, 30, bottom + 0.5, top - 1, "coil", 2.5, 5),
        box("lid", x, z, 31, 31, top - 1.3, top, "guard", 0.6),
        box("base", x, z, 31, 31, bottom, bottom + 1, "guard", 0.45),
        strut("fan", (x, z, top), (x, z, top + 0.15), 12, 12, "coil", 48),
        strut("hub", (x, z, top), (x, z, top + 0.8), 3, 3, "guard", 24),
        box("badge", x + 15.6, z, 0.4, 5, top - 11, top - 9, "carrier", 0.18),
    ]
    for i in range(8):
        t = i * math.pi / 4
        o.append(
            strut(
                "spoke",
                (x, z, top + 0.45),
                (x + 12 * math.cos(t), z + 12 * math.sin(t), top + 0.45),
                0.11,
                0.11,
                "guard",
            )
        )
    for r in range(4, 13):
        o += tube(
            "grille",
            [
                (
                    x + r * math.cos(i * math.pi / 20),
                    z + r * math.sin(i * math.pi / 20),
                    top + 0.32,
                )
                for i in range(41)
            ],
            0.08,
            "guard",
            5,
        )
    rim = oblong(x, z, 30.8, 30.8, 3)
    for h in range(2, 37, 4):
        o += tube(
            "cage", [(a, b, bottom + h) for a, b in [*rim, rim[0]]], 0.095, "guard", 6
        )
    for sign in (-1, 1):
        for i in range(-12, 13):
            for a, b in [(x + sign * 15.18, z + i), (x + i, z + sign * 15.18)]:
                o.append(
                    strut(
                        "wire",
                        (a, b, bottom + 1),
                        (a, b, top - 1),
                        0.067,
                        0.067,
                        "guard",
                        5,
                    )
                )
    return o


def side(floor):
    o = condenser(291, -117) + condenser(331, -116)
    for x, start, end, base, head, windows in [
        (928, 180, 371, -130, -6, floor["windows"]),
        (947, 371, 633, -128, -6, floor["windows"]),
        (976, 371, 633, -6, 90, yard.MAIN["windows"]),
    ]:
        face = yard.Wall("x", x, 1, yard.NORTHWARD)
        holes = []
        outline = [(start, base), (end, base), (end, head)]
        for u, a, _, b, *limits in windows:
            if u < 900 or not start < a < b < end:
                continue
            low, high = (DOWN + h for h in limits) if head < 0 else limits
            if high > head:
                # The kitchen owns this glass right up the slope of its well.
                outline.extend([(b, head), (b, low), (a, low), (a, head)])
                continue
            holes.append([(a, low), (b, low), (b, high), (a, high)])
            o += face.window(
                a,
                b,
                low,
                high,
                [(low + high) / 2],
                [(a + b) / 2],
                glass="reflective",
            )
        o.append(face.skin([*outline, (start, head)], holes, "siding"))
        for a in (start, end - 4):
            o.append(face.slab(a, a + 4, base, head, 1.5))
    o += [
        box("soffit", 962, 502, 30, 262, -7, -6, "outer trim"),
        box("fascia", 980, 555, 12, 158, 84, 91, "outer trim"),
        box("disconnect", 949, 512, 4, 9, -63, -51, "guard", 0.4),
    ]
    o += yard.gutter((985, 476), (985, 633), 90, (1, 0), yard.NORTHWARD)
    o += yard.gutter((985, 371), (985, 388.8), 90, (1, 0), yard.NORTHWARD)
    for z, run in [
        (377, [(959, 377), (979, 389), (989, 421), (991, 448)]),
        (
            627,
            [
                (959, 627),
                (975, 620),
                (986, 594),
                (994, 548),
                (1001, 491),
                (1004, 452),
                (1001, 415),
                (991, 381),
                (988, 342),
                (1002, 313),
                (1006, 261),
                (1019, 227),
            ],
        ),
    ]:
        first = (*run[0], height(*run[0]) + 2)
        o += yard.downspout(
            [
                (987, z, 88),
                (987, z, 82),
                (979, z, 72),
                (979, z, -8),
                (951, z, -12),
                (951, z, first[2] + 7),
                (951, z, first[2]),
                first,
            ],
            yard.NORTHWARD,
        )
        for p, q in zip(run, run[1:]):
            n = round(math.dist(p, q) / 1.35)
            for i in range(n):
                a, b = [yard.along(p, q, t / n) for t in (i, i + 1)]
                o.append(
                    strut(
                        "corrugation",
                        (*a, height(*a) + 1.7),
                        (*b, height(*b) + 1.7),
                        2.35,
                        1.95,
                        "drain line",
                        12,
                    )
                )
    return o


def furnish(floor):
    back = floor["back"]
    before = set(bpy.context.scene.objects)
    yard.shades(back)
    o = stairs() + yard.fence(back["fence"], joined=True) + side(floor)
    (a, b, w, d), (x, z, _, _), (u, v, _, depth) = [
        [12 * t for t in r] for r in back["land"]
    ]
    outline = [
        (a, b),
        (a + w, b),
        (a + w, v + depth),
        (u, v + depth),
        (u, v),
        (928, v),
        (928, 180),
        (x, 180),
        (x, 35),
        (x, z),
        (a, b + d),
    ]
    points, faces = yard.triangles(yard.stepped(outline, 24), step=12)
    o.append(
        yard.rounded(
            yard.mesh(
                "land",
                [
                    (
                        i,
                        j,
                        min(height(i, j), DOWN - 12)
                        if 372 <= i <= 460 and 30 <= j <= 180
                        else height(i, j),
                    )
                    for i, j in points
                ],
                faces,
                "earth",
                (0, 0, 1),
            )
        )
    )
    rng = random.Random(19)
    for i, j, w, d in [
        (515, -280, 36, 22),
        (962, -287, 49, 21),
        (984, -276, 22, 17),
        (498, -253, 17, 12),
    ]:
        o.append(rock(i, j, height(i, j), w, d, 13, rng))
    # All the yard helpers work from main-floor zero. Shift the shadows and wire along with the solid pieces.
    for obj in set(bpy.context.scene.objects) - before:
        obj.location.z -= DOWN * IN
    bpy.context.view_layer.update()
    return o, [], [], {}


def panes():
    return yard.CLEAR
