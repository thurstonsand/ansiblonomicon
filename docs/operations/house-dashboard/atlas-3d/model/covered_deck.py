"""The walkout under the screened porch and the angled return under the kitchen deck."""

import random

from back_yard import rock
from front_yard import MAIN, Wall, beam, height, CLEAR
from house import DOWN
from kit import *

ROOM, OPENINGS, FLOORS = [], [], []
TALL = -DOWN
EDGES = [-1e5, 1e5, -1e5, 177]
ROOF = [TALL, TALL, 0, 0]
CANVAS, CROWN = None, 0
OUTDOORS = CLOSE = True
FAR, FAR_TRIANGLES = 1024, 40000
FAR_KEEPS = ("decking",)
PALETTE.update(
    {
        "aloft": ((0.185, 0.102, 0.051), 0.9),
        "siding, east": ((0.35, 0.276, 0.205), 0.85),
        "pipe": ((0.123, 0.085, 0.063), 0.63),
        "wash": ((0.36, 0.316, 0.252), 0.94),
    }
)


def underneath():
    deck = MAIN["decks"][0]
    o = []
    o.append(
        quad(
            "soffit",
            [
                (353, 35, TALL - 6.1),
                (747.5, 35, TALL - 6.1),
                (747.5, 180, TALL - 6.1),
                (353, 180, TALL - 6.1),
            ],
            (0, 0, -1),
            "aloft",
        )
    )
    for outline in deck["parts"]:
        o.append(
            quad(
                "soffit", [(x, z, TALL - 1.1) for x, z in outline], (0, 0, -1), "aloft"
            )
        )
    for x in range(354, 928, 16):
        edge = 35 if x < 776 else min(139, x - 715)
        o.append(
            box(
                "joist",
                x,
                (edge + 180) / 2,
                1.5,
                180 - edge,
                TALL - 10.6,
                TALL - 1.15,
                "aloft",
            )
        )
        if x < 740:
            o.append(
                box(
                    "blocking",
                    x + 8,
                    106 + (x // 16 % 2) * 1.6,
                    14.5,
                    1.5,
                    TALL - 10.5,
                    TALL - 1.2,
                    "aloft",
                )
            )
    for z in range(141, 372, 16):
        o.append(box("joist", 951, z, 46, 1.5, TALL - 10.6, TALL - 1.15, "aloft"))
    for a, b in [
        ((352, 35), (775, 35)),
        ((608, 60), (775, 60)),
        ((774, 60), (774, 178)),
        ((774, 144), (970, 144)),
        ((970, 144), (970, 371)),
    ]:
        o.append(beam("girder", (*a, TALL - 19), (*b, TALL - 19), 4.5, 8.4, "aloft"))
    # The outer line carries the screens. A second pair sits under the inset girder.
    for x, z in [
        (354, 35),
        (537, 35),
        (617, 35),
        (693, 35),
        (774, 35),
        (623, 60),
        (774, 60),
        (774, 144),
        (970, 144),
        (967, 262),
        (967, 364),
    ]:
        base = height(x, z) - DOWN - 6
        o.append(strut("column", (x, z, base), (x, z, TALL - 19), 2.1, 2.1, "pipe", 20))
        o.append(box("seat", x, z, 6, 6, TALL - 19.5, TALL - 19, "pipe"))
        if z >= 60 and x < 850:
            o.append(box("shoe", x, z, 6, 6, 0.3, 0.72, "pipe"))
    return o


def boards():
    outline = [
        (374, 51),
        (385, 35),
        (748, 35),
        (774, 48),
        (847, 144),
        (847, 180),
        (374, 180),
    ]
    o = [
        plate("boards", outline, -1, 0.3, "decking"),
        box("pad", 882, 162, 70, 36, -13, -3, "wash", 0.36),
    ]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        o.append(beam("fascia", (*a, -10), (*b, -10), 1.6, 9, "railing"))
    for x in range(382, 833, 16):
        edge = max(38, 48 + (x - 774) * 96 / 73)
        o.append(
            box("joist", x, (edge + 179) / 2, 1.5, 179 - edge, -9.8, -1, "railing")
        )
    for x in (462, 537, 617, 693, 747):
        o.append(box("lattice stile", x, 37, 2, 1.4, -33, -9, "railing"))
    o.append(box("lattice foot", 604.5, 37, 285, 1.4, -33, -30, "railing"))
    for x in range(440, 770, 8):
        for sign in (-1, 1):
            start, end = [max(462, min(747, t)) for t in (x, x + sign * 22)]
            if start == end:
                continue
            o.append(
                beam(
                    "lattice",
                    (start, 37 + sign * 0.25, -10 - abs(start - x)),
                    (end, 37 + sign * 0.25, -10 - abs(end - x)),
                    0.45,
                    1.7,
                    "outer trim",
                )
            )
    return o


def wall(floor):
    face = Wall("z", 179, -1, "east")
    holes, o = [], []
    for a, z, b, _, low, high in floor["windows"]:
        if z != 182.4:
            continue
        holes.append([(a, low), (b, low), (b, high), (a, high)])
        o += face.window(
            a, b, low, high, [54], [482] if b - a > 40 else [], glass="pane"
        )
    a, _, b, _ = floor["doors"][0]
    o.append(
        face.skin(
            [
                (348, -12),
                (a, -12),
                (a, 81),
                (b, 81),
                (b, -12),
                (926, -12),
                (926, 110),
                (348, 110),
            ],
            holes,
            "siding",
        )
    )
    for x in (a - 2, b + 2, 350, 924):
        o.append(face.slab(x - 2, x + 2, -2, 85 if x in (a - 2, b + 2) else 108, 2))
    o.append(face.slab(a, b, 79.8, 85, 6, off=-4))
    for edge in (a, b - 1):
        o.append(face.slab(edge, edge + 1, 0, 80, 4, off=-4))
    o.append(face.slab(a, b, -3, 0, 4))
    o += [
        box("mount", 830, 176, 4, 2, 65, 72, "pipe", 0.5),
        box("lamp", 830, 173, 4, 5, 64, 71, "wash", 0.45),
        box("hood", 830, 173, 5, 6, 71, 72, "pipe", 0.35),
    ]
    o += tube(
        "drain",
        [(921, 175, 106), (921, 175, 6), (921, 172, -2), (921, 152, -6)],
        1.8,
        "gutter",
    )
    return o


def drainage():
    rng = random.Random(42)
    o = []
    for i in range(9):
        z = 44 + 16 * i
        top = max(8 + 4 * min(i, 5), height(372, z) - DOWN + 3)
        o.append(box("retainer", 372, z, 5, 16, -15, top, "railing", 0.16))
        for j in range(4):
            for k in range(5):
                x = 367 - j * 3.5 + rng.uniform(-0.7, 0.7)
                o.append(
                    rock(
                        x,
                        z - 6 + k * 3.1,
                        top - 1 + rng.uniform(-1, 1),
                        4.6,
                        3.9,
                        4,
                        rng,
                    )
                )
    return o


def furnish(floor):
    return boards() + underneath() + wall(floor) + drainage(), [], [], {}


def panes():
    return CLEAR
