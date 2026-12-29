"""Upstairs hall bath. The tub spans the room opposite the landing door."""

import furniture as F
from foyer import casing, loft, sheet, slab, switches
from kit import *
from main_bath import bin_, crown, toilet
from main_floor_hall_bath import flowers

S, N, W, E = 550.4, 610.4, 519.8, 636.2
TALL = 96
ROOM = [[S, W, 60, 116.4]]
DOOR = [558.8, 517.8, 22.2, 2]
OPENINGS = [(DOOR, 0, 80)]
FLOORS = [[*r, "marble"] for r in [*ROOM, DOOR]]
EDGES = [S + 0.85, N - 0.85, W + 1.5, E - 0.85]
ROOF = [TALL, TALL, 0, 0]
CANVAS = None
FAR_TRIANGLES = 6500
FAR = 512
OPEN_BACKS = 2
NEAR = 16
SLIT = 0.6
C, TOP = 544, 35.2
MIRRORS = {"normal": [-1, 0], "at": 609, "corner": 4, "panes": [[C, 11.4, 39.4, 76.8]]}
SHADES = (533, 543.5, 554)

PALETTE.update(
    {
        "walnut": ((0.103, 0.047, 0.025), 0.4),
        "granite": ((0.86, 0.845, 0.81), 0.25),
        "gold": ((0.55, 0.36, 0.15), 0.33),
        "moss": ((0.039, 0.06, 0.022), 1),
        "sage": ((0.21, 0.32, 0.19), 1),
        "amber": ((0.032, 0.082, 0.095), 0.2),
        "petal": ((0.94, 0.76, 0.5), 1),
        "honey": ((0.55, 0.32, 0.07), 0.2),
        "mist": ((0.57, 0.55, 0.51), 0.3),
        "aloft": PALETTE["white"],
        "canted": PALETTE["dark"],
        "lilac": ((0.15, 0.074, 0.21), 1),
        "globe": ((0.95, 0.93, 0.88), 0.1),
        **{
            f"zellige, {wall}": ((0.79, 0.76, 0.72), 0.2)
            for wall in ("south", "north", "east")
        },
    }
)
for mat in ("metal", "brass", "white", "globe", "gold", "mirror"):
    PALETTE[f"{mat}, north"] = PALETTE[mat]


def hang(parts, wall):
    for piece in parts:
        name = piece.data.materials[0].name
        PALETTE[f"{name}, {wall}"] = PALETTE[name]
        piece.data.materials[0] = material(f"{name}, {wall}")


def vanity():
    o = [box("case", 600, C, 19.8, 46, 5, 27, "walnut", 0.18)]
    for z in (521.6, 566.4):
        o.append(box("end", 600, z, 20, 1.1, 5, 34.2, "walnut", 0.18))
        for x in (589.6, 608.3):
            o.append(
                lathe(
                    "post",
                    x,
                    z,
                    [(0.65, 0.3), (0.95, 4.8), (1.06, 5), (1.06, 34.3)],
                    "walnut",
                )
            )
    for z in (530, 544, 558):
        width = 12.6 if z == C else 14.5
        for y in [9, 16.3, 23.6, 30.6] if z == C else [30.6]:
            o.append(
                box(
                    "drawer",
                    589.6,
                    z,
                    1.2,
                    width,
                    y - 3.36,
                    y + 3.36,
                    "walnut",
                    0.14,
                    3,
                )
            )
            for side in (-3, 3):
                o.append(
                    strut(
                        "mount",
                        (589.1, z + side, y),
                        (587.6, z + side, y),
                        0.34,
                        0.22,
                        "gold",
                    )
                )
            o.append(
                strut(
                    "pull",
                    (587.6, z - 3.45, y),
                    (587.6, z + 3.45, y),
                    0.23,
                    0.23,
                    "gold",
                    16,
                )
            )
        if z != C:
            o += [
                box("panel", 589.8, z, 0.8, width, 5.6, 27, "walnut", 0.12),
                box("rail", 589.3, z, 0.55, width, 5.6, 7.5, "walnut", 0.08),
                box("rail", 589.3, z, 0.55, width, 25, 27, "walnut", 0.08),
            ]
            for u in (-6.3, 6.3):
                o.append(box("stile", 589.3, z + u, 0.55, 1.9, 7.5, 25, "walnut", 0.08))
            knob = z + (5.3 if z < C else -5.3)
            o += [
                strut(
                    "stem", (589.5, knob, 23.5), (588, knob, 23.5), 0.28, 0.2, "gold"
                ),
                strut(
                    "knob",
                    (588.3, knob, 23.5),
                    (587.8, knob, 23.5),
                    0.35,
                    0.64,
                    "gold",
                    24,
                ),
            ]

    rim = oblong(599, C, 22, 47.8, 0.65, 10)

    def oval(r, y):
        return [
            (598.8 + 6 * r * math.cos(t), C + 8.7 * r * math.sin(t), y)
            for t in (math.tau * i / 80 for i in range(80))
        ]

    hole = [(x, z) for x, z, _ in oval(1, TOP)]
    o += [
        sheet("counter", lambda x, z: (x, z, TOP), [rim, hole], (0, 0, 1), "granite"),
        loft(
            "edge",
            [[(x, z, y) for x, z in rim] for y in (34, TOP)],
            "granite",
            foot=False,
            head=False,
        ),
        sheet("underside", lambda x, z: (x, z, 34), [rim, hole], (0, 0, -1), "granite"),
        loft(
            "basin",
            [
                oval(r, y)
                for r, y in [
                    (0.2, 28.9),
                    (0.7, 29.6),
                    (0.94, 31),
                    (1.07, 33.9),
                    (1.07, TOP - 0.1),
                    (1, TOP),
                    (1, 34),
                    (0.97, 32.7),
                    (0.84, 31),
                    (0.65, 30.2),
                    (0.33, 29.6),
                    (0.13, 29.5),
                ]
            ],
            "porcelain",
        ),
        lathe("stopper", 598.8, C, [(1.2, 29.5), (1.08, 29.8)], "dark"),
        box("splash", 609.6, C, 1, 47.7, TOP, 39, "granite", 0.09),
        lathe("foot", 606.9, C, [(1.15, TOP), (1, 36), (0.55, 37.4)], "metal"),
    ]
    o += tube(
        "tap",
        [(606.9, C, 37)]
        + [
            (603.9 + 3 * math.cos(t), C, 40 + 3 * math.sin(t))
            for t in (math.pi * i / 24 for i in range(25))
        ]
        + [(600.9, C, 39)],
        0.5,
        "metal",
        20,
    )
    for s in (-1, 1):
        z = C + s * 4
        o += [
            lathe(
                "valve",
                606.9,
                z,
                [(1.23, TOP), (1.15, 35.7), (0.64, 37), (0.57, 38.5), (0.67, 38.9)],
                "metal",
            ),
            strut(
                "handle",
                (606.9, z, 38.6),
                (606.9, z + 3 * s, 38.6),
                0.34,
                0.29,
                "metal",
                16,
            ),
        ]
    return o + flowers(606, 558.5, TOP)


def mirror():
    inner = oblong(C, 58.1, 22.8, 37.4, 4, 14)
    outer = oblong(C, 58.1, 24, 38.6, 4.6, 14)
    o = slab("rim", "x", 608.6, 610, [outer, inner[::-1]], "gold, north")
    o += [
        sheet(
            "silver", lambda z, y: (609.7, z, y), [inner], (-1, 0, 0), "mirror, north"
        ),
        strut(
            "rose", (610.3, C, 82.6), (609.2, C, 82.6), 2.55, 2.55, "metal, north", 40
        ),
        strut("arm", (609.3, C, 83), (604.7, C, 84), 0.48, 0.36, "metal, north"),
        strut(
            "bar", (604.7, 530.6, 84), (604.7, 557, 84), 0.27, 0.27, "metal, north", 16
        ),
    ]
    for z in SHADES:
        o += [
            lathe(
                "socket", 604.7, z, [(1, 81.7), (1, 83.5), (0.4, 84)], "brass, north"
            ),
            lathe(
                "bulb",
                604.7,
                z,
                [
                    (0.15, 78),
                    (0.76, 78.35),
                    (0.99, 79),
                    (0.96, 79.8),
                    (0.56, 81.2),
                    (0.55, 82),
                ],
                "white, north",
                32,
            ),
        ]
    return o


def panes():
    return [
        lathe(
            "glass:bell",
            604.7,
            z,
            [
                (3.05, 76.5),
                (3.1, 76.65),
                (2.96, 80.8),
                (2.68, 81.65),
                (2.15, 82.3),
                (1.05, 82.65),
            ],
            "globe, north",
            48,
        )
        for z in SHADES
    ]


def mat():
    def outline(i):
        return [
            (
                587.8
                + (10.8 - 1.81 * i) * math.cos(t)
                + (1.7 - 0.23 * i) * math.sin(3 * t + 0.3),
                553 + (17.4 - 2.45 * i) * math.sin(t) + 1.8 * math.cos(2 * t),
            )
            for t in (math.tau * j / 120 for j in range(120))
        ]

    o = [plate("pile", outline(0), 0.31, 0.79, "moss", 0.15)]
    for i in (1, 3, 5):
        borders = [outline(i), outline(i + 1)] if i < 5 else [outline(i)]
        o.append(sheet("stripe", lambda x, z: (x, z, 0.82), borders, (0, 0, 1), "sage"))
    return o


def tub():
    o = [
        loft(
            "bath",
            [
                [(x, z, y) for x, z in oblong(580.4, 621, w, d, r, 16)]
                for w, d, r, y in [
                    (58.2, 28.6, 0.5, 0.3),
                    (58.2, 28.6, 0.5, 13.7),
                    (58.1, 28.4, 0.6, 14.3),
                    (57.6, 28, 0.8, 14.5),
                    (53, 22.4, 5, 14.5),
                    (52.1, 21.8, 5, 14.1),
                    (50, 20.8, 5.5, 10),
                    (46, 19, 6, 4),
                    (43, 17, 6, 2.5),
                    (40, 15, 6, 2),
                ]
            ],
            "porcelain",
        ),
        lathe("drain", 599, 622, [(1.5, 2), (1.4, 2.28)], "dark"),
        strut(
            "overflow", (606, 622, 10.5), (604.4, 622, 10.5), 1.35, 1.35, "metal", 32
        ),
    ]
    apron = curve(
        [(551.6, 9), (559, 8), (577, 4.8), (584, 4.8), (601, 8), (609.2, 9)], 12
    )
    o += tube("apron bead", [(x, 606.72, y) for x, y in apron], 0.19, "porcelain")
    for x, face, wall in [(551.5, 1, "south"), (609.3, -1, "north")]:
        o += [
            quad(
                "tile",
                [(x, 603, 0.4), (x, 635, 0.4), (x, 635, 83.5), (x, 603, 83.5)],
                (face, 0, 0),
                f"zellige, {wall}",
            ),
            box("bullnose", x, 603, 0.48, 0.32, 0.4, 83.5, "white", 0.12),
        ]
        hang(o[-1:], wall)
    o.append(
        quad(
            "tile",
            [
                (551.5, 635, 14),
                (609.3, 635, 14),
                (609.3, 635, 83.5),
                (551.5, 635, 83.5),
            ],
            (0, -1, 0),
            "zellige, east",
        )
    )
    hardware = len(o)
    for z, h, r in [(622.5, 18.4, 1.22), (622.5, 26, 3.35), (622.5, 77.8, 1.08)]:
        o.append(strut("flange", (610, z, h), (609, z, h), r, r * 0.94, "metal", 40))
    o += [
        strut("diverter", (609, 622.5, 26), (606, 622.5, 26), 1.3, 1, "metal", 28),
        strut("lever", (606, 622.5, 26), (605.7, 624, 22.7), 0.4, 0.3, "metal"),
        strut("spout", (609, 622.5, 18.4), (602, 622.5, 18.4), 0.92, 0.68, "metal", 24),
        lathe(
            "lip",
            602,
            622.5,
            [(0.73, 17.3), (0.83, 18.9), (0.28, 19.2), (0.28, 19.9)],
            "metal",
        ),
        strut(
            "head", (603, 622.5, 75.6), (601.1, 622.5, 73.6), 0.89, 2.95, "metal", 48
        ),
        strut(
            "spray", (601.1, 622.5, 73.6), (600.8, 622.5, 73.3), 2.95, 2.9, "dark", 48
        ),
        strut("wand", (602, 622.5, 74), (603, 619, 68.5), 0.69, 0.56, "metal", 18),
    ]
    o += tube(
        "arm",
        [
            (x, 622.5, y)
            for x, y in curve([(609.3, 77.8), (606, 77.8), (604, 76.6), (602.8, 75.4)])
        ],
        0.48,
        "metal",
        16,
    )
    for radius, count in [(0.7, 8), (1.55, 16), (2.4, 24)]:
        for i in range(count):
            a = i * math.tau / count
            u = radius * math.cos(a) / math.sqrt(2)
            z = 622.5 + radius * math.sin(a)
            o.append(
                strut(
                    "jet",
                    (600.85 + u, z, 73.35 - u),
                    (600.71 + u, z, 73.21 - u),
                    0.088,
                    0.075,
                    "grip",
                )
            )
    loop = curve(
        [
            (619, 68.5),
            (617.8, 61),
            (614.3, 46),
            (616, 37),
            (623, 35.5),
            (628, 39),
            (625, 52),
            (619.8, 67),
            (620, 73.5),
            (622.5, 75.5),
        ],
        10,
    )
    o += tube(
        "hose",
        [
            (
                603
                + 0.065 * (z - 619)
                + (3.5 - 6 * min(1, max(0, (y - 49) / 17)))
                * math.sin(math.tau * i / (len(loop) - 1)),
                z,
                y,
            )
            for i, (z, y) in enumerate(loop)
        ],
        0.32,
        "dark",
        12,
    )
    hang(o[hardware:], "north")
    for x, z, h, color in [(555.6, 608.8, 6, "honey"), (552.6, 609.8, 5.1, "mist")]:
        o += [
            lathe(
                "soap",
                x,
                z,
                [
                    (1.17, 14.5),
                    (1.3, 14.9),
                    (1.28, 13 + h),
                    (1, 13.5 + h),
                    (0.49, 13.9 + h),
                    (0.49, 14.5 + h),
                ],
                color,
            ),
            lathe("label", x, z, [(1.31, 15.4), (1.31, 12.7 + h)], "linen"),
            lathe("cap", x, z, [(0.55, 14.4 + h), (0.55, 15 + h)], "steel"),
        ]
    return o


def furnish(main):
    fan, _ = F.bath_fan(593, 590.5, TALL, "z")
    o = crown(
        [
            ((S, W), (N, W), (0, 1), 1, 1),
            ((S, E), (N, E), (0, -1), 1, 1),
            ((S, W), (S, E), (1, 0), 1, 1),
            ((N, W), (N, E), (-1, 0), 1, 1),
        ]
    )
    door = F.six_panel(559, 520.2, 22, 79.8, 77)
    hang(door, "south")
    o += casing("x", 558.8, 581, W, 1, 80) + door
    o += switches("x", 593, W, 1, 46, 2) + [
        box("outlet", 610, 525, 0.45, 2.8, 44, 48.6, "white")
    ]
    o.append(
        quad(
            "ceiling",
            [(S, W, 96), (S, E, 96), (N, E, 96), (N, W, 96)],
            (0, 0, -1),
            "vault",
        )
    )
    fan += [
        box("register", 563.5, 590.5, 5.7, 12.4, 95.4, 96, "white", 0.16),
        box("duct", 563.5, 590.5, 3.7, 10, 95.28, 95.5, "dark"),
    ]
    fan += [
        box("louvre", 563.5, 585.8 + i * 0.53, 3.8, 0.24, 95, 95.4, "white")
        for i in range(19)
    ]
    for piece in fan:
        piece.data.materials[0] = material(
            "canted" if piece.data.materials[0].name == "dark" else "aloft"
        )
    o += fan
    o += vanity() + mirror() + mat() + tub()
    o += mirrored(toilet(610, 589), 610) + mirrored(bin_(594.4, 573.3), 594.4)
    o += [
        box("bidet control", 590, 580.4, 11.6, 2.45, 16.8, 18.5, "white", 0.45, 5),
        box("bracket", 595, 582, 2.6, 3, 16.4, 18, "white"),
    ]
    o += [
        box("button", 585.6 + 1.45 * i, 580.4, 1.1, 1.52, 18.5, 18.62, "mist", 0.05)
        for i in range(7)
    ]
    return o, [], [], {}
