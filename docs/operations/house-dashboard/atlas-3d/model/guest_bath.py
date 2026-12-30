"""The guest bath under a deep skylight, with a curtained tub opposite the vanity."""

import furniture as F
from foyer import casing, loft, switches
from guest_bedroom import flat, vent
from house import without
from kit import *
from main_bath import bin_, cloth, draped, faucet, tile, toilet

TALL = 96
ROOM = [[802, 378, 100, 59]]
DOOR = [849.5, 437, 25, 2]
OPENINGS = [(DOOR, 0, 80)]
FLOORS = [[*r, "marble"] for r in ROOM + [DOOR]]
EDGES = [803.6, 900.6, 379.6, 435.4]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
NEAR = 8
OPEN_BACKS = 1.5
SLIT = 0.45
FAR, FAR_TRIANGLES = 512, 10500
MIRRORS = {"normal": [-1, 0], "at": 900.1, "corner": 0.35, "panes": [(408, 10, 41, 68)]}
PALETTE.update(
    {
        "shower": ((0.85, 0.77, 0.51), 1),
        "sea": ((0.36, 0.50, 0.56), 1),
        "foam": ((0.62, 0.74, 0.76), 1),
        "globe, north": PALETTE["pane"],
        **{
            f"{m}, north": PALETTE[m]
            for m in ("trim", "metal", "oak", "mirror", "shade", "brass")
        },
    }
)


def skylight(shaft):
    x, z, w, d = shaft["rect"]
    opening = [x + 0.12, z + 0.12, w - 0.24, d - 0.24]
    o = [flat(r, TALL) for r in without(ROOM[0], opening)]
    profile = shaft["section"]
    for edge, sign in ((z, 1), (z + d, -1)):
        o.append(
            quad(
                "reveal",
                [(x, edge + sign * 0.12, y) for x, y in profile],
                (0, sign, 0),
                "aloft",
            )
        )
    for side, sign in ((profile[:3], 1), (profile[3:], -1)):
        for (x, a), (u, b) in zip(side, side[1:]):
            p, q = x + sign * 0.12, u + sign * 0.12
            o.append(
                quad(
                    "shaft",
                    [(p, z, a), (p, z + d, a), (q, z + d, b), (q, z, b)],
                    (sign, 0, 0),
                    "aloft",
                )
            )
    return o


def vanity():
    o = [
        box("shelf", 891, 407.5, 20, 57, 4, 5, "trim", 0.13),
        box("cabinet", 891.4, 407.5, 19.7, 57.6, 12, 26, "paint", 0.1),
        box("front", 882, 407.5, 0.9, 57.6, 26, 33, "paint"),
        box("splash", 901.3, 407.5, 1, 58.5, 34, 37.5, "porcelain", 0.09),
    ]
    for x in (882, 900):
        for z in (380, 435):
            o.append(box("leg", x, z, 1.7, 1.7, 0.3, 12, "trim", 0.08))
    for a, b, c, d in (
        (880, 883, 378.3, 436.7),
        (896, 901.8, 378.3, 436.7),
        (883, 896, 378.3, 399),
        (883, 896, 417, 436.7),
    ):
        o.append(
            box(
                "counter", (a + b) / 2, (c + d) / 2, b - a, d - c, 33, 34.2, "porcelain"
            )
        )
    rings = [
        [(x, z, y) for x, z in oblong(889.5, 408, w, d, r, 12)]
        for w, d, r, y in (
            (10, 15, 2, 27.6),
            (11.4, 16.4, 1.3, 28.2),
            (13, 18, 0.55, 33.1),
        )
    ]
    o.append(loft("basin", rings, "porcelain", head=False))
    o.append(lathe("stopper", 893, 408, [(1, 27.6), (1.1, 27.92)], "metal"))
    o += spun(faucet(898.4, 408, 34.2), 898.4, 408, -90)
    for a, b in ((379, 393), (393.2, 407.9), (408.1, 422.8), (423, 436)):
        for low, high in [(12.3, 22.3), (22.5, 32.7)] if a == 423 else [(12.3, 32.7)]:
            for c, d, y, h in (
                (a, a + 2, low, high),
                (b - 2, b, low, high),
                (a + 2, b - 2, low, low + 2),
                (a + 2, b - 2, high - 2, high),
            ):
                o.append(
                    box("shaker", 881, (c + d) / 2, 0.95, d - c, y, h, "trim", 0.055)
                )
            if a == 379:
                continue
            z, y = (a + b) / 2, (low + high) / 2
            if a == 423:
                p, q = (z - 2.5, y), (z + 2.5, y)
            else:
                z = b - 1.2 if b < 408 else a + 1.2
                p, q = (z, 22), (z, 27)
            for v, h in (p, q):
                o.append(
                    strut("post", (880.6, v, h), (879.2, v, h), 0.19, 0.19, "steel")
                )
            o.append(strut("pull", (879.2, *p), (879.2, *q), 0.24, 0.24, "steel"))
    o += tube(
        "rail",
        [(880.6, 381, 30), (878, 381, 30), (878, 391, 30), (880.6, 391, 30)],
        0.21,
        "steel",
    )
    towel = draped(874, 882, 386, 30, 15, 11, "terry")
    towel.data.flip_normals()
    o += spun([towel], 878, 386, 90)
    for i in range(5):
        ring = []
        for j in range(100):
            t = math.tau * j / 100
            r = 1 + 0.09 * math.cos(3 * t) + 0.075 * math.sin(5 * t)
            ring.append(
                (
                    867 + (10 - i * 1.95) * r * math.cos(t),
                    409 + (15 - i * 2.9) * r * math.sin(t),
                )
            )
        o.append(
            plate("mat", ring, 0.31, 0.76 + i * 0.035, "sea" if i % 2 == 0 else "foam")
        )
    return o


def mirror():
    o = [
        box("backing", 901, 408, 0.48, 22.6, 39.8, 69.2, "mirror, north"),
        box("rail", 901, 407.5, 1.6, 59, 70, 72, "trim, north"),
        box("cap", 900.8, 407.5, 2, 59, 72, 72.7, "trim, north", 0.1),
    ]
    for i in range(29):
        o.append(
            box(
                "beadboard",
                901.6,
                379.5 + i * 2,
                0.45,
                1.97,
                37.5,
                70,
                "trim, north",
                0.1,
            )
        )
    for z in (397, 419):
        for i in range(16):
            y = 40 + i * 29 / 15
            o.append(
                lathe(
                    "bead",
                    900,
                    z,
                    [
                        (0.71, y - 0.97),
                        (1.07, y - 0.52),
                        (1.13, y),
                        (1.07, y + 0.52),
                        (0.71, y + 0.97),
                    ],
                    "oak, north",
                    16,
                )
            )
    for y in (40, 69):
        for i in range(11):
            z = 398.8 + i * 1.84
            o.append(
                lathe(
                    "bead",
                    900,
                    z,
                    [
                        (0.58, y - 0.96),
                        (1, y - 0.6),
                        (1.13, y),
                        (1, y + 0.6),
                        (0.58, y + 0.96),
                    ],
                    "oak, north",
                    16,
                )
            )
    o += [
        strut(
            "backplate",
            (901.9, 408, 77),
            (900.5, 408, 77),
            2.7,
            2.6,
            "metal, north",
            48,
        ),
        strut("neck", (900.6, 408, 77), (896, 408, 77), 0.42, 0.42, "metal, north"),
        strut("bar", (896, 395, 77), (896, 421, 77), 0.3, 0.3, "metal, north"),
    ]
    for z in (398, 408, 418):
        o += [
            lathe(
                "socket", 896, z, [(0.88, 74.8), (1, 75), (0.86, 77.3)], "metal, north"
            ),
            lathe(
                "bulb",
                896,
                z,
                [(0.4, 71.6), (0.89, 72), (0.94, 73.4), (0.6, 74.3), (0.55, 75)],
                "shade, north",
            ),
            lathe("fitter", 896, z, [(0.65, 74.6), (0.7, 75)], "brass, north"),
        ]
    return o


def panes():
    return [
        lathe(
            "glass:globe",
            896,
            z,
            [(2.05, 70), (2.05, 75), (1.9, 75.45), (0.85, 75.5)],
            "globe, north",
            40,
        )
        for z in (398, 408, 418)
    ]


def tub():
    o = tile("courses", 802, "+x", 378, 437, 0.3, 82)
    for z, face in ((378, "+z"), (437, "-z")):
        o += tile("courses", z, face, 802, 838, 0.3, 82)
    rings = [
        [(x, z, y) for x, z in oblong(817.8, 407.5, w, d, r, 14)]
        for w, d, r, y in (
            (30, 58, 0.8, 0.31),
            (30, 58, 0.8, 14),
            (29.5, 57.5, 1, 14.8),
            (23, 52, 4, 14.8),
            (22, 51, 4, 14),
            (20, 46, 5, 5.8),
            (18, 44, 6, 5),
        )
    ]
    o.append(loft("tub", rings, "porcelain"))
    o += [
        lathe("drain", 817, 389, [(1.2, 5), (1.3, 5.25)], "metal"),
        box("grip", 817.8, 412, 17, 26, 5, 5.15, "birch", 0.07),
        strut("mixer", (816, 378.9, 25), (816, 380, 25), 3.25, 3, "metal", 36),
        strut("control", (816, 380, 25), (816, 382, 25), 1, 0.86, "metal"),
        strut("lever", (816, 382, 25), (814, 382, 22), 0.37, 0.23, "metal"),
        strut("spout", (816, 378.9, 18), (816, 385, 18), 1, 0.87, "metal"),
        strut("overflow", (816, 381.7, 11), (816, 382.5, 11), 1.35, 1.3, "metal"),
        strut("arm", (816, 378.9, 76), (816, 386, 76), 0.5, 0.5, "metal"),
        strut("wand", (816, 388, 68), (816, 386, 76), 0.65, 0.85, "metal"),
        strut("head", (816, 386, 76), (816, 388, 74), 1.65, 3.6, "metal", 40),
        strut("spray", (816, 388, 74), (816, 388.2, 73.8), 3.35, 3.35, "smoke", 40),
    ]
    path = curve(
        [
            (386, 76),
            (384, 68),
            (382, 46),
            (385, 39),
            (391, 40),
            (397, 51),
            (389, 66),
            (388, 68),
        ]
    )
    o += tube(
        "hose",
        [
            (816 - 3 * math.sin(i * math.tau / len(path)), z, y)
            for i, (z, y) in enumerate(path)
        ],
        0.22,
        "metal",
        12,
    )
    rod = lambda z: 827 + 4 * math.sin(math.pi * (z - 379) / 57)
    o += tube("bow", [(rod(z), z, 83) for z in range(379, 437)], 0.53, "metal", 18)
    for z, s in ((379, 1), (436, -1)):
        o.append(
            strut("flange", (827, z, 83), (827, z + s, 83), 1.85, 1.3, "metal", 32)
        )
    for i in range(12):
        z = 420 + i * 1.33
        o += tube(
            "ring",
            [
                (rod(z) + 0.89 * math.sin(t), z, 81.85 + 1.94 * math.cos(t))
                for t in (math.tau * j / 24 for j in range(25))
            ],
            0.095,
            "chrome",
        )
    rows = []
    for j in range(37):
        v = j / 36
        row = []
        for i in range(145):
            u = i / 144
            z = 419.6 + 15.6 * u - 4 * v * (1 - u)
            wave = math.sin(u * math.tau * 11.7 + v * 0.65)
            x = rod(z) + wave * (0.65 + 1.5 * v**0.4) + v * 5.6
            row.append((x, z, 80.4 - 76 * v + 0.43 * math.cos(u * math.tau * 11.7)))
        rows.append(row)
    o.append(cloth("curtain", rows, "shower"))
    return o


def furnish(second):
    (shaft,) = second["shafts"]
    o = skylight(shaft) + [flat(DOOR, 80, "trim")] + vent(877, 430, 0)
    o += F.bath_fan(850, 386, 96, "z")[0]
    o += casing("x", 849.5, 874.5, 437, -1, 80) + F.six_panel(850, 436, 24, 79.6, -113)
    o += switches("x", 882, 437, -1, 45, 2) + switches("x", 891, 378, 1, 44)
    o += spun(toilet(849, 379), 849, 379, 90) + spun(bin_(864, 386), 864, 386, 90)
    return o + tub() + vanity() + mirror(), [], [], {}
