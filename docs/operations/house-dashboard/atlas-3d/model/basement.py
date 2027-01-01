"""Walkout basement. Coordinates are inches above the slab, including the turn up to the foyer."""

import json
from breakfast_nook import tobias
from kit import *

PLAN = next(
    f for f in json.load(open("dist/house.json"))["floors"] if f["id"] == "basement"
)
ROOM = [s["rect"] for s in PLAN["slabs"] if s["room"] == "basement"]
FLOORS = [[*r, "cement" if r[0] < 400 else "sealer"] for r in ROOM]
OPENINGS = [
    (
        [a if z == v else a - 3, z - 2.1 if z == v else z, b - a or 6.2, v - z or 6.2],
        lo,
        hi,
    )
    for a, z, b, v, lo, hi in PLAN["windows"]
] + [([850.2, 180.3, 61.4, 6.2], 0, 84)]
TALL = 116
EDGES = [356, 939, 188, 782]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
CLADDING = "paint"
CROWN = 0
WHITE = 2
FAR_TRIANGLES = 22000
FAR = 1024
CLEAR = []
PALETTE.update(
    {
        "cement": ((0.34, 0.33, 0.31), 0.85),
        "sealer": ((0.61, 0.54, 0.43), 0.55),
        "stud": ((0.55, 0.29, 0.14), 0.82),
        "joist": ((0.31, 0.14, 0.066), 0.85),
        "batts": ((0.56, 0.23, 0.16), 1),
        "board": ((0.31, 0.145, 0.068), 0.95),
        "aloft": ((0.24, 0.105, 0.046), 0.9),
        "canted": ((0.46, 0.45, 0.42), 0.35),
        "galvanized": ((0.38, 0.39, 0.4), 0.35),
        "aluminum": ((0.61, 0.63, 0.66), 0.25),
        "ivar": ((0.16, 0.229, 0.18), 0.5),
        "orange": ((0.87, 0.16, 0.014), 0.45),
        "ego": ((0.29, 0.61, 0.025), 0.4),
        "bag": ((0.034, 0.037, 0.04), 0.95),
        "chalk": ((0.84, 0.81, 0.74), 0.7),
        "tub": ((0.45, 0.47, 0.49), 0.55),
    }
)


def framing():
    o = []

    def frame(x, z, length, along_z=False, low=0, high=100, side=None):
        def span(t, w, depth):
            return (x, z + t, depth, w) if along_z else (x + t, z, w, depth)

        timber = f"stud, {side}" if side else "stud"
        PALETTE[timber] = PALETTE["stud"]
        plate = span(length / 2, length, 3.5)
        o.append(box("sole", *plate, low, low + 1.5, timber))
        o.append(box("head", *plate, high - 3, high, timber))
        studs = [*range(1, int(length - 5), 16), length - 0.75]
        for t in studs:
            o.append(box("stud", *span(t, 1.5, 3.5), low + 1.5, high - 3, timber))
        if side:
            mat = f"batts, {side}"
            PALETTE[mat] = PALETTE["batts"]
            for a, b in zip(studs, studs[1:]):
                o.append(
                    cushion(
                        "insulation",
                        *span((a + b) / 2, b - a - 1.3, 3.2),
                        low + 1.5,
                        high - 3,
                        mat,
                        crown=1.25,
                        axis="x" if along_z else "z",
                        cuts=4,
                        seed=x + z + a,
                    )
                )

    for x, z, w, d in PLAN["walls"]:
        if z == 180.3 and w > d:
            frame(x, 188.5, w, side="west")
        if x in (921, 940.8) and d > w:
            frame(x - 2, z, d, True, 20 if z < 600 else 51, side="north")
    for x, z, w, d in [
        (612, 188, 245, True),
        (612, 472, 19, True),
        (614, 375, 40, False),
        (729, 375, 210, False),
        (748, 377, 211, True),
        (748, 623, 30, True),
        (748, 692, 14, True),
        (750, 516, 65, False),
        (815, 518, 119, True),
        (750, 637, 63, False),
        (658, 528, 126, True),
        (614, 483, 61, False),
    ]:
        frame(x, z, w, d)
    for i in range(6):
        o.append(box("hardboard", 609.75, 213 + i * 48, 0.55, 47.85, 0.4, 48, "board"))
    for x in (443, 533):
        o += [
            box("shoe", x, 337, 5, 5, 0.3, 1, "metal"),
            strut("post", (x, 337, 1), (x, 337, 90), 1.65, 1.65, "metal", 16),
            box("plate", x, 337, 6, 5, 89, 90, "metal"),
        ]
    o.append(box("girder", 638, 337, 566, 6, 90, 100, "joist"))
    for (x, z, w, d), lo, hi in OPENINGS:
        north = d > w
        side = "north" if north else "west"
        length = d if north else w
        mat = "stud, " + side

        def rail(t, span, a, b):
            dims = (x - 1, z + t, 6, span) if north else (x + t, z + 5, span, 6)
            o.append(box("sash", *dims, a, b, mat))

        for t in (1, length - 1):
            rail(t, 2, lo, hi)
        rail(length / 2, length, hi - 2, hi)
        if lo:
            if not north:
                frame(x, 188.5, length, high=lo, side=side)
            rail(length / 2, length, lo, lo + 2)
            rail(length / 2, length, 54, 55)
            if length > 40:
                rail(length / 2, 2, lo, hi)
        frame(
            x - 2 if north else x, z if north else z + 8.2, length, north, hi, 100, side
        )
    return o


def stairs():
    # The scan has a 13-tread straight flight, a turn and two short rises to the foyer threshold.
    o = []
    for i in range(13):
        z = 650 - 9.6 * i
        y = (i + 1) * 7.2
        o += [
            box("riser", 635, z - 0.6, 40, 1.2, y - 8, y, "fabric"),
            box("nose", 635, z - 4.7, 40, 10.6, y - 1.5, y, "fabric", 0.55),
        ]
    o += [
        box("turn", 634, 505, 40, 40, 96, 100.8, "fabric"),
        box("riser", 634, 525, 40, 1, 92, 100, "fabric"),
        box("step", 659, 505, 10, 40, 100, 108, "fabric"),
        box("landing", 670, 505, 12, 40, 106, 115.2, "floor"),
        box("liner", 656, 590, 1, 129, 50, 109, "paint"),
        box("liner", 644, 484, 60, 1, 92, 207, "canted"),
        box("upper wall", 614, 536, 1, 103, 101, 204, "canted"),
        box("upper wall", 656, 553, 1, 55, 106, 202, "canted"),
        box("door", 673, 504.5, 1.5, 32, 115.2, 195, "canted"),
        box("ceiling", 644, 535, 60, 104, 206, 208, "aloft"),
        box("soffit", 635, 587, 42, 2, 105, 208, "canted"),
        lathe(
            "landing dome",
            644,
            505,
            [(0.5, 201), (4, 202), (6, 205), (6, 206)],
            "canted",
        ),
    ]
    for x in (617, 653):
        o.append(strut("stringer", (x, 651, -4), (x, 521, 93), 3, 3, "stud", 4))
    o += tube(
        "handrail",
        [(652, 651, 35), (652, 647, 35), (652, 525, 127), (652, 521, 127)],
        0.9,
        "paint",
    )
    return o


def overhead():
    o = []
    for x, z, w, d in [
        (355, 187, 566, 188),
        (355, 375, 259, 117),
        (614, 375, 327, 108),
        (675, 483, 266, 152),
        (614, 587, 61, 118),
        (675, 635, 246, 70),
        (750, 705, 171, 79),
    ]:
        o.append(box("subfloor", x + w / 2, z + d / 2, w, d, 108, 109, "aloft"))
        if z == 187 or x == 355:
            for u in range(x + 6, x + w, 16):
                o.append(box("joist", u, z + d / 2, 1.5, d, 99, 108, "aloft"))
        else:
            for v in range(z + 5, z + d, 16):
                o.append(box("joist", x + w / 2, v, w, 1.5, 99, 108, "aloft"))
    o += [
        box("supply", 620, 395, 284, 14, 84, 96, "galvanized"),
        box("return", 640, 421, 37, 32, 72, 99, "galvanized"),
    ]
    for x in range(492, 762, 36):
        o.append(box("cleat", x, 395, 1, 14.7, 83.6, 96.4, "aluminum"))
    for path in [
        [(488, 395), (495, 348), (451, 315), (451, 191)],
        [(480, 395), (454, 365), (357, 311)],
        [(502, 395), (491, 431), (410, 451), (357, 451)],
        [(695, 395), (690, 363), (686, 191)],
        [(750, 395), (796, 367), (845, 350), (845, 191)],
        [(751, 395), (828, 390), (938, 431)],
        [(753, 395), (794, 429), (809, 584), (818, 650), (914, 656)],
    ]:
        line = [(x, z, 91) for x, z in curve(path, 4)]
        o += tube("foil", line, 5, "galvanized", 12)
        for a, b in zip(line, line[1:]):
            for i in range(1, int(math.dist(a, b) / 18)):
                p, q = [
                    tuple(u + (v - u) * t / math.dist(a, b) for u, v in zip(a, b))
                    for t in (18 * i, 18 * i + 0.7)
                ]
                o.append(strut("band", p, q, 5.2, 5.2, "aluminum"))
    for path in [
        [
            (365, 477, 6),
            (365, 477, 88),
            (371, 477, 94),
            (735, 477, 94),
            (751, 493, 94),
            (761, 756, 94),
            (773, 778, 94),
        ],
        [
            (804, 781, 8),
            (804, 781, 83),
            (816, 769, 95),
            (816, 693, 95),
            (802, 635, 95),
            (802, 526, 95),
            (940, 526, 95),
        ],
        [
            (635, 405, 61),
            (635, 405, 80),
            (663, 433, 96),
            (710, 433, 96),
            (710, 705, 96),
        ],
    ]:
        o += tube("PVC", path, 1.7, "paint", 12)
        for x, z, y in path[1:-1]:
            o.append(lathe("union", x, z, [(2.1, y - 2), (2.1, y + 2)], "chalk", 12))
    return o


def workshop():
    # Gray-green IVAR facing the window, with the open 6U rack alongside.
    PALETTE["cane"] = PALETTE["ivar"]
    o = [box("back", 752, 478, 0.6, 31.5, 0.4, 33, "ivar")]
    for z in (462.55, 493.45):
        o.append(box("side", 758, z, 11.7, 0.6, 0.4, 33, "ivar"))
    for y in (0.4, 16, 32.3):
        o.append(box("shelf", 758, 478, 11.75, 31.5, y, y + 0.7, "ivar"))
    for z in (470.2, 485.8):
        for v in (z - 7, z + 7):
            o.append(box("stile", 764, v, 0.8, 1.5, 1, 32.3, "ivar"))
        for y in (1, 15.8, 30.8):
            o.append(box("rail", 764, z, 0.8, 13, y, y + 1.5, "ivar"))
        for y in (2.5, 17.3):
            o.append(box("mesh", 764, z, 0.12, 12.5, y, y + 13.5, "cane"))
    o += [
        box("tower", 758, 478, 10, 19, 1.2, 14.8, "metal", 0.7),
        box("laptop", 758, 478, 9, 14, 16.7, 17.5, "aluminum"),
    ]
    for z in range(471, 487, 3):
        o.append(box("bay", 763.1, z, 0.3, 2.6, 3, 13, "dark"))
    for z in (434, 453):
        o.append(box("upright", 762, z, 18, 1.2, 2.5, 16.3, "aluminum"))
        for x in (755, 769):
            o.append(lathe("caster", x, z, [(1, 0.4), (1, 2.5)], "metal", 12))
    for y in (2.5, 15.5):
        o.append(box("rack", 762, 443.5, 18, 20.4, y, y + 0.8, "aluminum"))
    for y, n in [(12, 8), (8.5, 4), (5, 12)]:
        o += [
            box("unit", 763, 443.5, 16, 18, y, y + 1.72, "aluminum"),
            box("display", 771.1, 451, 0.3, 1.2, y + 0.25, y + 1.45, "denim"),
        ]
        for i in range(n):
            for h in [0.2, 0.93] if y < 12 else [0.53]:
                o.append(
                    box(
                        "port",
                        771.15,
                        436 + i * (1.45 if y == 12 else 0.88),
                        0.35,
                        0.72,
                        y + h,
                        y + h + 0.56,
                        "dark",
                    )
                )
    o += [
        lathe(
            "access point",
            762,
            444,
            [(4, 16.3), (4, 17), (3, 17.55), (1, 17.85)],
            "paint",
        ),
        box("breaker panel", 744.5, 473, 4, 15, 27, 69, "tub", 0.6),
        box("cover", 742.3, 473, 0.6, 12, 34, 61, "galvanized"),
        box("latch", 741.9, 470, 0.4, 1, 45, 47, "dark"),
    ]
    # CORE One, side filament reel, tool head and spring steel bed.
    o += shelves(785, 389, 43, 21, "metal")
    o += [
        box("printer", 777, 389, 16.3, 17.5, 36, 57.8, "metal", 0.6),
        box("opening", 777, 397.8, 14, 0.3, 39, 55, "dark"),
        box("bed", 777, 398.1, 12, 0.4, 40, 41, "ego"),
        box("gantry", 777, 398.1, 14, 0.4, 51, 51.6, "chrome"),
        box("head", 778, 398.5, 3, 1, 48, 52, "bag"),
        box("display", 776, 398.5, 6, 1, 36.5, 38.6, "denim"),
        strut("reel", (764, 389, 46), (769, 389, 46), 4, 4, "dark", 24),
    ]
    for x in (769.5, 784.5):
        o.append(box("corner", x, 398, 1, 0.8, 38, 56, "orange"))
    for x in (773, 795):
        o.append(box("supplies", x, 389, 13, 15, 4, 14, "tub", 1))
    for x in (773, 782, 791):
        o.append(
            lathe(
                "spool",
                x,
                389,
                [(4, 19), (4, 19.6), (3.2, 20), (3.2, 22), (4, 22.4), (4, 23)],
                "metal",
            )
        )
    for x in (813, 837, 861):
        o.append(box("pegboard", x, 377.6, 23.9, 1, 48, 74, "chalk"))
        for u in range(-10, 11, 2):
            for h in range(50, 74, 2):
                o.append(box("peg", x + u, 378.13, 0.27, 0.12, h, h + 0.27, "board"))
    o += [
        lathe("shop vac", 923, 391, [(7, 0.5), (8, 2), (8.5, 15), (9, 17)], "orange"),
        lathe("motor", 923, 391, [(9, 17), (9, 19), (6, 20), (5, 23)], "metal"),
    ]
    o += tube(
        "hose",
        [
            (923, 399, 14),
            (924, 406, 7),
            (917, 413, 2),
            (902, 411, 2),
            (901, 401, 2),
            (911, 400, 2),
        ],
        1.2,
        "dark",
    )
    return o


def shelves(x, z, w, d, mat):
    o = []
    for a in (-1, 1):
        for b in (-1, 1):
            o.append(
                box(
                    "leg",
                    x + a * (w / 2 - 1),
                    z + b * (d / 2 - 1),
                    1.6,
                    1.6,
                    0.3,
                    34.5,
                    mat,
                )
            )
    for y in (2.5, 17.5, 34.5):
        o.append(box("shelf", x, z, w, d, y, y + 1.5, "maple" if y > 30 else mat))
    return o


def utilities():
    o = [
        box("air handler", 632, 414, 28, 31, 0.4, 77, "galvanized", 1),
        box("furnace", 647, 414, 2, 30, 3, 40, "tub"),
        box("filter", 647, 414, 2, 30, 42, 68, "aluminum"),
        box("humidifier", 651, 412, 8, 14, 49, 64, "paint", 2),
        box("dehumidifier", 663, 431, 13, 18, 0.5, 23, "chalk", 2),
        lathe("tank", 631, 360, [(10, 0.5), (11, 2), (11, 57), (10, 59)], "galvanized"),
        box("valve", 642, 360, 3, 5, 7, 13, "metal"),
    ]
    for y in range(15, 21):
        o.append(box("louver", 669.5, 431, 0.4, 14, y, y + 0.45, "metal"))
    for z in (355, 365):
        o += tube(
            "line",
            [(631, z, 58), (631, z, 77), (629, z, 80), (616, z, 84), (616, z, 98)],
            0.65,
            "teak",
        )
    o += tube(
        "vent",
        [(631, 360, 59), (631, 360, 71), (638, 367, 78), (638, 391, 89)],
        3,
        "aluminum",
    )
    for z in (347, 362):
        o += [
            box("charger", 741, z, 11, 12, 0.4, 3.5, "metal", 1),
            box("battery", 741, z, 8, 9, 3.5, 8, "ego", 1),
            box("grip", 741, z, 6, 7, 6, 9, "bag", 1),
        ]
    o += [
        box("deck", 805, 205, 32, 20, 3, 8, "tub", 2),
        box("drive", 804, 205, 14, 15, 7, 14, "metal", 2),
        box("battery", 805, 205, 10, 10, 12, 15, "ego", 1),
        box("bag", 778, 205, 21, 15, 1, 12, "bag", 2),
    ]
    for z in (194, 216):
        for x, r in ((793, 4), (817, 5)):
            o += [
                strut("wheel", (x, z - 1.6, r), (x, z + 1.6, r), r, r, "dark", 20),
                strut(
                    "hub", (x, z - 1.8, r), (x, z + 1.8, r), r * 0.6, r * 0.6, "ego", 20
                ),
            ]
        o += tube("handle", [(814, z, 8), (820, z, 17), (841, z, 40)], 1, "aluminum")
        o.append(strut("clip", (829, z, 26), (831, z, 28), 1.5, 1.5, "ego"))
    o += tube(
        "grip",
        [(841, 194, 40), (844, 194, 43), (844, 216, 43), (841, 216, 40)],
        1.4,
        "metal",
    )
    o += [
        strut("blower", (718, 200, 4), (731, 200, 4), 4, 3, "ego", 16),
        strut("nozzle", (731, 200, 4), (757, 200, 4), 3, 2, "dark", 16),
        box("pack", 716, 200, 7, 7, 0.5, 7, "metal", 1),
    ]
    o += tube(
        "handle",
        [(719, 200, 6), (721, 200, 11), (729, 200, 11), (730, 200, 6)],
        1,
        "metal",
    )
    return o


def storage():
    o = shelves(866, 771, 47, 20, "birch")
    for x, z, y, mat, lid in [
        (901, 737, 0.5, "tub", "paint"),
        (901, 737, 15, "tub", "paint"),
        (923, 550, 0.5, "rug", "mustard"),
        (923, 581, 0.5, "rug", "mustard"),
        (921, 611, 0.5, "tub", "paint"),
        (818, 769, 0.5, "blush", "paint"),
        (818, 769, 15, "cream", "blush"),
    ]:
        o += [
            box("bin", x, z, 18, 27, y, y + 13, mat, 1.5),
            box("lid", x, z, 19, 28, y + 13, y + 14.5, lid, 0.55),
            box("handle", x - 9.2, z, 0.8, 7, y + 9, y + 11, "metal"),
        ]
    o += [
        box("case", 786, 776, 19, 11, 1, 29, "denim", 2),
        box("strap", 786, 776, 8, 2, 29, 30.5, "metal"),
        strut("pipe", (910, 775, 0.4), (910, 775, 99), 1, 1, "metal"),
        box("lever", 907, 775, 8, 1, 44, 45, "coral"),
    ]
    for x in (852, 863, 874):
        o.append(box("tray", x, 771, 10, 15, 19, 28, "oak"))
    for x in (830, 854, 878):
        o.append(box("carton", x, 660, 21, 15, 0.4, 18, "board"))
    return o


def furnish(floor):
    o = framing() + stairs() + overhead() + workshop() + utilities() + storage()
    frame, shell = tobias(788, 487, 180)
    o += frame
    CLEAR.extend(shell)
    glows = []
    for f in [f for f in floor["fixtures"] if f["entity"].startswith("light.")] + [
        {"x": 766, "y": 587}
    ]:
        x, z = f["x"], f["y"]
        o.append(
            lathe(
                "porcelain",
                x,
                z,
                [(0.75, 97), (0.85, 98.5), (2.5, 99.2), (2.5, 100)],
                "chalk",
            )
        )
        e = f.get("entity")
        (glows if e else o).append(
            lathe(
                "glow:" + e if e else "bulb",
                x,
                z,
                [(0.1, 94.6), (0.83, 94.9), (1.19, 95.6), (1.2, 96.3), (0.68, 97.4)],
                "chalk",
            )
        )
        if not e:
            o.append(
                strut("pull", (x + 1.6, z, 99), (x + 1.6, z, 73), 0.065, 0.065, "metal")
            )
    return o, glows, [], {}


def panes():
    return CLEAR
