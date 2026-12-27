"""The screened porch, from Thurston's scan and photos: a sloped board ceiling with three skylights, sided end walls, screens over a balustrade, and what stands on it. Its frame's measurements are in rooms/screened_porch.mjs, which the whole house shares."""

import json
import random

import house as H
from kit import *

WALLS = ("south", "north", "west", "east")
PALETTE.update(
    {
        "siding": ((0.30, 0.228, 0.156), 0.85),
        "carpet": ((0.385, 0.295, 0.215), 1),
        "plum": ((0.066, 0.037, 0.047), 0.45),
        "acacia": ((0.262, 0.100, 0.036), 0.5),
        "acacia light": ((0.36, 0.158, 0.062), 0.5),
        "acacia dark": ((0.155, 0.060, 0.026), 0.5),
        "batten": ((0.22, 0.098, 0.044), 0.6),
        "whitewash": ((0.62, 0.55, 0.42), 0.8),
        "blind": ((0.74, 0.71, 0.64), 0.6),
        "beyond": ((0.30, 0.215, 0.13), 1),
        "sill": ((0.55, 0.55, 0.54), 0.4),
        "bronzed": ((0.016, 0.014, 0.013), 0.45),
        "rubber": ((0.035, 0.037, 0.04), 0.9),
        "tufted": ((0.50, 0.50, 0.49), 1),
        "cardinal": ((0.50, 0.012, 0.012), 1),
        "beak": ((0.70, 0.42, 0.06), 0.6),
        "bulb yellow": ((0.80, 0.55, 0.04), 0.4),
        "ivory": ((0.66, 0.60, 0.46), 0.5),
        "plaque": ((0.20, 0.060, 0.030), 0.6),
        "scorched": ((0.022, 0.018, 0.017), 0.8),
        "globe": ((0.70, 0.70, 0.68), 0.1),
        "lantern": ((0.85, 0.82, 0.76), 0.1),
        "pane": ((0.60, 0.66, 0.68), 0.1),
    }
)
for name in (
    "siding",
    "stained",
    "taupe",
    "blind",
    "beyond",
    "sill",
    "bronzed",
    "bulb yellow",
    "ivory",
    "plaque",
    "scorched",
    "cardinal",
    "beak",
    "dark",
    "metal",
    "globe",
):
    for wall in WALLS:
        PALETTE[f"{name}, {wall}"] = PALETTE[name]

P = next(
    p
    for f in json.load(open("dist/house.json"))["floors"]
    for p in f.get("porches", [])
    if p["room"] == "screened_porch"
)
ROAD, SCREENS, DECK, HOUSE = P["inside"]
HEAD, POSTS = P["head"], P["posts"]
START, FOOT, SLOPE = (P["roof"][k] for k in ("start", "foot", "slope"))
under = lambda z: FOOT + SLOPE * (z - START)
TALL = 114.8
CLADDING = "siding"
ROOM = [[ROAD, SCREENS, DECK - ROAD, HOUSE - SCREENS]]
FLOORS = [[ROAD, SCREENS - 4, DECK - ROAD, HOUSE - SCREENS + 4, "carpet"]]
# the bedroom and living room draw the whole depth of these, so only a hair of each is this room's
BEDROOM, LIVING, WINDOW = (521.5, 553.5, 82), (705, 737, 82), (410, 506.5, 4, 80)
OPENINGS = [
    ([a, HOUSE, b - a, 0.04], 0, TALL) for a, b in (BEDROOM[:2], LIVING[:2], WINDOW[:2])
]
EDGES = [ROAD + 0.4, DECK - 0.4, 38, HOUSE - 0.55]
ROOF = [TALL, FOOT, SLOPE, START]
CANVAS = None
BOARDED = 99.5  # above this the wall by the road is stained boards like the ceiling

top = lambda x, z: min(TALL, under(z))


def block(name, x0, x1, z0, z1, y0, y1, mat, r=0):
    return box(name, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, y1, mat, r)


def lid(x0, x1, z0, z1, y, mat="cut"):
    """What shows where a wall or post is cut away."""
    return quad(
        "lid", [(x0, z0, y), (x1, z0, y), (x1, z1, y), (x0, z1, y)], (0, 0, 1), mat
    )


def standing(x0, x1, z0, z1, y1):
    """The lids of something solid: where a floor view cuts it, and where a lowered wall ends."""
    return [
        lid(x0 + 0.05, x1 - 0.05, z0 + 0.05, z1 - 0.05, y)
        for y in (1.7, 49.8)
        if y < y1
    ]


def leaning_lid(x0, x1, z0, z1):
    """The same where the roof is taken off a wall."""
    y = lambda z: under(z) - 0.05
    return quad(
        "lid",
        [(x0, z0, y(z0)), (x1, z0, y(z0)), (x1, z1, y(z1)), (x0, z1, y(z1))],
        (0, 0, 1),
        "cut",
    )


def joined(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    return objects[0]


# ---- the roof over it
def ceiling():
    """Boards between the skylights, each skylight's pale sides, and the flat trim round it."""
    holes = P["roof"]["skylights"]
    edges = [ROAD, *(v for h in holes for v in (h[0], h[0] + h[2])), DECK]
    low = lambda z: under(z) - 0.1
    o = []

    def leaning(x0, x1, z0, z1, drop, mat):
        return quad(
            "boards",
            [
                (x0, z0, low(z0) - drop),
                (x1, z0, low(z0) - drop),
                (x1, z1, low(z1) - drop),
                (x0, z1, low(z1) - drop),
            ],
            (0, 0, -1),
            mat,
        )

    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        if i % 2:
            _, z, _, d = holes[i // 2]
            o += [
                leaning(a, b, SCREENS, z, 0, "stained"),
                leaning(a, b, z + d, HOUSE, 0, "stained"),
            ]
        else:
            o.append(leaning(a, b, SCREENS, HOUSE, 0, "stained"))
    for x, z, w, d in holes:
        for x0, x1, z0, z1 in (
            (x - 1.8, x, z - 1.8, z + d + 1.8),
            (x + w, x + w + 1.8, z - 1.8, z + d + 1.8),
            (x, x + w, z - 1.8, z),
            (x, x + w, z + d, z + d + 1.8),
        ):
            o.append(H.slope(x0, x1, z0, z1, lambda z: under(z) - 0.75, 0.6, "batten"))
        i = 0.1
        corners = [
            (x + i, z + i),
            (x + w - i, z + i),
            (x + w - i, z + d - i),
            (x + i, z + d - i),
        ]
        for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1]):
            o.append(
                quad(
                    "shaft",
                    [
                        (x0, z0, under(z0) - 0.75),
                        (x1, z1, under(z1) - 0.75),
                        (x1, z1, under(z1) + 8.2),
                        (x0, z0, under(z0) + 8.2),
                    ],
                    (x + w / 2 - (x0 + x1) / 2, z + d / 2 - (z0 + z1) / 2, 0),
                    "whitewash",
                )
            )
        # the bar halfway along each of them
        o.append(
            H.slope(
                x,
                x + w,
                z + d * 0.72,
                z + d * 0.72 + 1,
                lambda z: under(z) + 7,
                1,
                "whitewash",
            )
        )
    return o


# ---- its walls
def end(x0, x1, shape, mat):
    return H.end_wall({"x": [x0, x1], "shapes": [shape]}, mat)


def sides():
    """The two end walls, solid through, with their frames."""
    bend = START + (BOARDED - FOOT) / SLOPE
    roofline = lambda z: under(z) - 0.12
    gable = [
        (32.3, HEAD),
        (HOUSE, HEAD),
        (HOUSE, roofline(HOUSE)),
        (32.3, roofline(32.3)),
    ]
    o = []
    # by the road: a sided wall whose top follows the stairs outside
    wall, x0, x1 = "south", 352.5, ROAD
    slanted = lambda z: 39.4 + (z - 82.5) * (74.4 - 39.4) / (HOUSE - 82.5)
    o += end(
        x0, x1, [(82.5, 0), (HOUSE, 0), (HOUSE, 74.4), (82.5, 39.4)], f"siding, {wall}"
    )
    o += end(x0, x1, gable, f"siding, {wall}")
    o += end(
        x1,
        x1 + 0.12,
        [(bend, BOARDED), (HOUSE, BOARDED), (HOUSE, roofline(HOUSE))],
        f"stained, {wall}",
    )
    # the cap on the slope, and the trim round each opening above it
    for a, b in ((82.5, 126.5), (131.5, 176)):
        o += end(
            x0 - 0.4,
            x1 + 0.9,
            [
                (a, slanted(a) - 1.6),
                (b, slanted(b) - 1.6),
                (b, slanted(b) + 0.5),
                (a, slanted(a) + 0.5),
            ],
            f"taupe, {wall}",
        )
    for a, b, foot in (
        (32.3, 44.5, 0),
        (77.5, 82.5, 0),
        (126.5, 131.5, 54.5),
        (176, HOUSE - 0.5, 72.6),
    ):
        o.append(block("post", x0, x1 + 0.5, a, b, foot, HEAD + 0.4, f"taupe, {wall}"))
    o.append(
        block(
            "header",
            x0,
            x1 + 0.7,
            38,
            HOUSE - 0.5,
            HEAD - 0.6,
            HEAD + 2,
            f"taupe, {wall}",
        )
    )
    o += standing(x0, x1, 32.3, 44.5, HEAD) + standing(x0, x1, 77.5, 82.5, HEAD)
    o += [
        lid(x0 + 0.05, x1 - 0.05, 82.5, HOUSE, 1.7),
        lid(x0 + 0.05, x1 - 0.05, 111.6, HOUSE, 49.8),
    ]
    # by the deck
    wall, x0, x1 = "north", DECK, 747.5
    o += end(x0, x1, gable, f"siding, {wall}")
    o.append(
        block(
            "header",
            x0 - 0.7,
            x1,
            38,
            HOUSE - 0.5,
            HEAD - 0.6,
            HEAD + 2,
            f"taupe, {wall}",
        )
    )
    for a, b in ((32.3, 38.5), (132, 137)):
        o.append(block("post", x0 - 0.5, x1, a, b, 0, HEAD + 0.4, f"taupe, {wall}"))
        o += standing(x0, x1, a, b, HEAD)
    # grooved boards between the deck's door and the living room's
    a, b = 171.5, HOUSE - 0.5
    line = [(x1, a), (x0 - 1.1, a), (x0 - 1.1, 174.1), (x0 - 0.5, 174.4)]
    line += [(x0 - 0.5, 176.7), (x0 - 1.1, 177), (x0 - 1.1, b), (x1, b)]
    o.append(plate("post", line, 0, HEAD + 0.4, f"taupe, {wall}"))
    o += standing(x0, x1, a, b, HEAD)
    for x0, x1 in ((352.5, ROAD), (DECK, 747.5)):
        o.append(leaning_lid(x0, x1, 32.3, HOUSE))
    z = HOUSE - 0.6
    for x0, x1 in ((352.5, ROAD), (DECK, 747.5)):
        o.append(
            quad(
                "lid",
                [(x0, z, 0), (x1, z, 0), (x1, z, under(z)), (x0, z, under(z))],
                (0, 1, 0),
                "cut",
            )
        )
    o.append(block("sill", x0, x1, 38.5, 132, 0, 1.9, f"taupe, {wall}"))
    o.append(lid(x0, x1, 38.5, 132, 1.7))
    return o


def frame():
    """Posts, the beam on them, and the balustrade inside the screens."""
    o = []
    for x, z, w, d, y0, y1 in P["posts"]:
        wall = "north" if x > DECK - 1 else "west"
        # the strips that hold the screens stand out from both its sides
        flank = (
            [(z + 1, 0), (z + 1, 1), (z + 2.8, 1), (z + 2.8, 0)]
            if wall == "west"
            else []
        )
        line = [(x, z), *((x - out, b) for b, out in flank), (x, z + d), (x + w, z + d)]
        line += [*((x + w + out, b) for b, out in reversed(flank)), (x + w, z)]
        o.append(plate("post", line, y0, y1 + 0.2, f"taupe, {wall}"))
        o += standing(x, x + w, z, z + d, y1)
    for _, z, _, d, y0, y1 in P["beams"]:
        o.append(block("beam", ROAD, DECK, z, z + d, y0, y1 + 0.6, "taupe, west"))
        o.append(
            block(
                "ledger",
                ROAD,
                DECK,
                z + d,
                z + d + 1.1,
                y0 - 0.6,
                y0 + 1.4,
                "taupe, west",
            )
        )
    o.append(leaning_lid(ROAD, DECK, 32.3, 37.9))
    # the beam's end, seen when the wall by the road is lowered
    o += [
        quad(
            "lid",
            [
                (x, 32.4, HEAD),
                (x, 37.8, HEAD),
                (x, 37.8, under(37.8)),
                (x, 32.4, under(32.4)),
            ],
            (s, 0, 0),
            "cut",
        )
        for x, s in ((ROAD + 0.45, -1), (DECK - 0.45, 1))
    ]
    o.append(block("sill", ROAD, DECK, 33, 36.8, 0, 1.9, "taupe, west"))
    o.append(lid(ROAD, DECK, 33, 36.8, 1.7))
    # each run of rail in one length, so its ends do not show at every post
    lines = {}
    for x0, z0, x1, z1 in P["rails"]:
        lines.setdefault("west" if z0 == z1 else "north", []).append((x0, z0, x1, z1))
    for wall, runs in lines.items():
        x0, z0 = runs[0][:2]
        x1, z1 = runs[-1][2:]
        for x, z, w, d, y0, y1 in H.rails({"rails": [(x0, z0, x1, z1)]}):
            o.append(box("rail", x, z, w, d, y0, y1, f"taupe, {wall}"))
            if y0 < 1.7:
                o.append(lid(x - w / 2, x + w / 2, z - d / 2, z + d / 2, 1.72))
        o += [
            box("baluster", x, z, 1.5, 1.5, 3, 30, f"taupe, {wall}")
            for x, z in H.balusters({"rails": runs})
        ]
    return o


def screen_door(x, z0, z1, kick, bars, hinge, wall, inward):
    """A dark bronze door with a kick panel, hung in an end wall."""
    m = f"bronzed, {wall}"
    s = -inward
    o = [
        block("stile", x - 0.6, x + 0.6, a, a + 2.4, 0.8, 79.6, m)
        for a in (z0 + 0.3, z1 - 2.7)
    ]
    o += [
        block("rail", x - 0.6, x + 0.6, z0 + 2.7, z1 - 2.7, a, b, m)
        for a, b in (
            (77, 79.6),
            (kick - 1.2, kick + 1.2),
            *((y - 1.1, y + 1.1) for y in bars),
        )
    ]
    o += [
        block("kick", x - 0.35, x + 0.35, z0 + 2.7, z1 - 2.7, 0.8, kick, m),
        block("sweep", x - 0.8, x + 0.8, z0 + 0.3, z1 - 0.3, 0.3, 1.6, f"sill, {wall}"),
    ]
    latch = z1 - 1.5 if hinge == z0 else z0 + 1.5
    way = 1 if latch < hinge else -1
    face = x - s * 0.6
    o += [
        block(
            "latch",
            *sorted((face, face - s * 0.8)),
            latch - 0.5,
            latch + 0.5,
            38,
            42,
            m,
        ),
        strut(
            "lever",
            (face - s * 1.2, latch, 40),
            (face - s * 1.2, latch + way * 3.4, 40),
            0.3,
            0.25,
            m,
            6,
        ),
    ]
    # the closer across it
    y = 78.2 if bars else kick + 0.4
    far = hinge + (0.8 if hinge == z0 else -0.8)
    o.append(
        strut(
            "closer",
            (face - s * 1, far, y),
            (face - s * 1, far - way * 13, y),
            0.55,
            0.55,
            m,
            8,
        )
    )
    return o


def openings():
    """Trim, doors and windows on the house wall, and the screen doors in the ends."""
    o = []
    face, mat = HOUSE, "taupe, east"

    def casing(a, b, top_, foot, sill):
        """Stepped trim round an opening, mitred, as one skin: square steps would hide thin strips from the light."""
        shape = [
            (-0.1, 0.5),
            (0.05, 0.9),
            (2.3, 0.9),
            (2.5, 1.5),
            (3.4, 1.5),
            (3.6, 0.5),
        ]
        loop = lambda out, deep: [
            (x, face - deep, y)
            for x, y in (
                (a - out, foot - (out if sill else 0)),
                (a - out, top_ + out),
                (b + out, top_ + out),
                (b + out, foot - (out if sill else 0)),
            )
        ]
        parts = []
        for p, q in zip(shape, shape[1:]):
            near, far = loop(*p), loop(*q)
            for i in range(4 if sill else 3):
                j = (i + 1) % 4
                parts.append(
                    quad("casing", [near[i], near[j], far[j], far[i]], (0, -1, 0), mat)
                )
        return parts

    def reveal(a, b, y0, y1, deep):
        """The sides and head of an opening, back to whatever closes it."""
        z0, z1 = face - 0.5, face + deep
        return [
            quad(
                "jamb",
                [(x, z0, y0), (x, z1, y0), (x, z1, y1), (x, z0, y1)],
                (s, 0, 0),
                mat,
            )
            for x, s in ((a, 1), (b, -1))
        ] + [
            quad(
                "jamb",
                [(a, z0, y1), (b, z0, y1), (b, z1, y1), (a, z1, y1)],
                (0, 0, -1),
                mat,
            )
        ]

    for (a, b, head), knob in ((BEDROOM, BEDROOM[0] + 3.4), (LIVING, LIVING[1] - 3.4)):
        head -= 1.4
        o += casing(a, b, head, 0.3, False) + reveal(a, b, 1.6, head, 2.4)
        z0, z1 = 182.2, 183.1
        g0, g1, low, high = a + 5.6, b - 5.6, 13, head - 6
        o += [
            block("stile", a, g0, z0, z1, 1.6, head, mat),
            block("stile", g1, b, z0, z1, 1.6, head, mat),
            block("rail", g0, g1, z0, z1, 1.6, low, mat),
            block("rail", g0, g1, z0, z1, high, head, mat),
            # the threshold, and the wood step under it
            block("threshold", a, b, face + 0.6, z1, 0.3, 1.6, "sill, east"),
            block("step", a, b, face - 1.6, face + 0.6, 0.3, 1.5, mat),
        ]
        o.append(
            quad(
                "beyond",
                [
                    (g0, z1 - 0.05, low),
                    (g1, z1 - 0.05, low),
                    (g1, z1 - 0.05, high),
                    (g0, z1 - 0.05, high),
                ],
                (0, -1, 0),
                "beyond, east",
            )
        )
        # the white border inside the glass, and the blind in it
        i = 1.8
        z = z1 - 0.3
        for x0, x1, y0, y1 in (
            (g0, g0 + i, low, high),
            (g1 - i, g1, low, high),
            (g0 + i, g1 - i, low, low + 2.4),
            (g0 + i, g1 - i, high - 3.4, high),
        ):
            o.append(
                quad(
                    "border",
                    [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)],
                    (0, -1, 0),
                    "blind, east",
                )
            )
        rows = 26
        y0, y1 = low + 2.4, high - 3.4
        for k in range(rows):
            y = y0 + (y1 - y0) * (k + 0.5) / rows
            o.append(
                quad(
                    "slat",
                    [
                        (g0 + i, z + 0.2, y - 0.62),
                        (g1 - i, z + 0.2, y - 0.62),
                        (g1 - i, z - 0.25, y + 0.62),
                        (g0 + i, z - 0.25, y + 0.62),
                    ],
                    (0, -1, 0.4),
                    "blind, east",
                )
            )
        o += [
            strut(
                "rose",
                (knob, z0, 37.5),
                (knob, z0 - 0.4, 37.5),
                1.25,
                1.25,
                "metal, east",
                14,
            ),
            strut(
                "neck",
                (knob, z0 - 0.4, 37.5),
                (knob, z0 - 1.5, 37.5),
                0.5,
                0.5,
                "metal, east",
                8,
            ),
            strut(
                "knob",
                (knob, z0 - 1.4, 37.5),
                (knob, z0 - 2.6, 37.5),
                1.2,
                0.9,
                "metal, east",
                14,
            ),
        ]
    a, b, low, high = WINDOW
    u = (b - a) / 3
    mid = low + (high - low) * 0.47
    o += casing(a, b, high, low, True)
    # the lower sash stands behind the upper one
    o += reveal(a, b, low, mid, 0.9)[:2] + reveal(a, b, mid, high, 0.1)
    o.append(
        quad(
            "jamb",
            [
                (a, face - 0.5, low),
                (b, face - 0.5, low),
                (b, face + 0.9, low),
                (a, face + 0.9, low),
            ],
            (0, 0, 1),
            mat,
        )
    )
    for x in (a + u, a + 2 * u):
        for y0, y1, back in ((low, mid, 0.9), (mid, high, 0.1)):
            side = [(1.7, back), (1.7, -0.4), (0.9, -0.5), (0.7, -0.9)]
            line = [(x - w, face + z) for w, z in side] + [
                (x + w, face + z) for w, z in reversed(side)
            ]
            o.append(plate("mullion", line, y0, y1, mat))
    for k in range(3):
        x0, x1 = a + u * k + (1.7 if k else 0), a + u * (k + 1) - (1.7 if k < 2 else 0)
        for y0, y1, z, foot in (
            (low, mid + 0.8, 0.9, 3.2),
            (mid - 0.8, high, 0.1, 1.6),
        ):
            z0, z1 = face + z, face + z + 0.8
            o += [
                block("stile", x, x + 1.9, z0, z1, y0, y1, mat) for x in (x0, x1 - 1.9)
            ]
            o += [
                block("rail", x0 + 1.9, x1 - 1.9, z0, z1, *y, mat)
                for y in ((y0, y0 + foot), (y1 - 1.7, y1))
            ]
    o += screen_door(354.6, 45, 77, 21, (44,), 45, "south", 1)
    o += screen_door(745.4, 137.4, 171.2, 11, (), 171.2, "north", -1)
    o += [
        block("threshold", 352.5, ROAD, 44.5, 77.5, 0, 0.7, "taupe"),
        block("threshold", DECK, 747.5, 137, 171.5, 0, 0.7, "taupe"),
    ]
    return o


def walls():
    """The house wall in one plane, clear of the house's own headers and ceilings, which stand a little proud of the plan's walls."""
    face = HOUSE - 0.5
    a, b, foot, head = WINDOW
    pieces = [(a, b, 0, foot), (a, b, head, TALL)]
    pieces += [(x0, x1, y - 1, TALL) for x0, x1, y in (BEDROOM, LIVING)]
    stops = [ROAD, a, b, *BEDROOM[:2], *LIVING[:2], DECK]
    pieces += [(x0, x1, 0, TALL) for x0, x1 in zip(stops[::2], stops[1::2])]
    return [
        quad(
            "wall",
            [(x0, face, y0), (x1, face, y0), (x1, face, y1), (x0, face, y1)],
            (0, -1, 0),
            "siding",
        )
        for x0, x1, y0, y1 in pieces
    ]


# ---- on the walls and rails
def lantern():
    """The clear lantern between the bedroom's door and window. Home Assistant has no light here, so its yellow bulb stays off."""
    x, y, z = 516, 73, HOUSE - 5.2
    m = "metal, east"
    return [
        block("back", x - 2, x + 2, HOUSE - 1.1, HOUSE, y - 1.6, y + 5.4, m, 0.5),
        *tube(
            "arm",
            [
                (x, HOUSE - 1, y + 3.4),
                (x, HOUSE - 2.2, y + 5),
                (x, z + 1.4, y + 5.4),
                (x, z, y + 4.7),
            ],
            0.65,
            m,
        ),
        lathe(
            "cap",
            x,
            z,
            [
                (3.5, y - 0.2),
                (4.3, y + 0.1),
                (4.5, y + 0.7),
                (3.9, y + 1.3),
                (3.5, y + 1.7),
                (2.9, y + 3.2),
                (1.6, y + 4.1),
                (0.7, y + 4.6),
                (0.5, y + 5.2),
                (0.95, y + 5.8),
                (0.7, y + 6.5),
                (0.1, y + 6.7),
            ],
            m,
            20,
        ),
        lathe(
            "tip",
            x,
            z,
            [
                (0.1, y - 9.6),
                (0.6, y - 9.2),
                (0.6, y - 8.5),
                (0.35, y - 8.1),
                (1.1, y - 7.4),
                (1.2, y - 6.8),
                (0.1, y - 6.6),
            ],
            m,
            14,
        ),
        lathe(
            "bulb",
            x,
            z,
            [
                (0.75, y - 0.3),
                (0.8, y - 1.6),
                (1.4, y - 2.9),
                (1.6, y - 3.8),
                (1.2, y - 5),
                (0.1, y - 5.5),
            ],
            "bulb yellow, east",
            14,
        ),
    ]


def lettering(body, size, x, y, z, mat):
    """Flat letters on the house wall, read from the screens."""
    text = bpy.data.curves.new("name", "FONT")
    text.body, text.size, text.align_x, text.resolution_u = body, size * IN, "CENTER", 1
    t = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(t)
    me = bpy.data.meshes.new_from_object(t)
    bpy.data.objects.remove(t)
    me.transform(
        Matrix.Translation(at(x, z, y))
        @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    )
    me.materials.clear()
    me.materials.append(material(mat))
    t = bpy.data.objects.new("name", me)
    bpy.context.collection.objects.link(t)
    me.update()
    if me.polygons[0].normal.y < 0:
        me.flip_normals()
    return t


def sign():
    """A stained plank with notched ends: a clock at three, and NO DRINKING BEFORE FIVE."""
    x0, x1, y0, y1, front = 643.4, 662, 51.2, 57.6, HOUSE - 1.3
    n = 5
    h = (y1 - y0) / n
    left = [
        p
        for i in range(n)
        for p in ((x0, y0 + h * i + 0.05), (x0 + 1.1, y0 + h * (i + 0.5)))
    ] + [(x0, y1)]
    right = [(x0 + x1 - x, y) for x, y in reversed(left)]
    bm = bmesh.new()
    near, back = [
        [bm.verts.new(at(x, z, y)) for x, y in left + right]
        for z in (front, HOUSE - 0.4)
    ]
    bm.faces.new(near)
    for i in range(len(near)):
        k = (i + 1) % len(near)
        bm.faces.new((near[i], near[k], back[k], back[i]))
    ink = "scorched, east"
    o = [finish(bm, "plank", "plaque, east")]
    mark = lambda pts: quad(
        "mark", [(x, front - 0.05, y) for x, y in pts], (0, -1, 0), ink
    )
    # charred ends
    for pts, s in ((left, 1), (right, -1)):
        edge = x0 + 1.9 if s > 0 else x1 - 1.9
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            o.append(mark([(xa, ya), (xb, yb), (edge, yb), (edge, ya)]))
    cx, cy, r = 657.2, (y0 + y1) / 2, 2.55
    ring = [
        (cx + r * math.cos(t), cy + r * math.sin(t))
        for t in (math.tau * i / 28 for i in range(28))
    ]
    inner = [(cx + (x - cx) * 0.94, cy + (y - cy) * 0.94) for x, y in ring]
    o += [
        mark([ring[i], ring[(i + 1) % 28], inner[(i + 1) % 28], inner[i]])
        for i in range(28)
    ]
    o += [
        mark(
            [(cx - 0.1, cy), (cx + 0.1, cy), (cx + 0.1, cy + 1.7), (cx - 0.1, cy + 1.7)]
        ),
        mark(
            [(cx - 1.4, cy - 0.1), (cx, cy - 0.1), (cx, cy + 0.1), (cx - 1.4, cy + 0.1)]
        ),
    ]
    for k in range(12):
        t = math.tau * k / 12
        x, y = cx + 2.05 * math.cos(t), cy + 2.05 * math.sin(t)
        o.append(
            mark(
                [
                    (x - 0.1, y - 0.18),
                    (x + 0.1, y - 0.18),
                    (x + 0.1, y + 0.18),
                    (x - 0.1, y + 0.18),
                ]
            )
        )
    o += [
        lettering("NO DRINKING", 1.15, 649.6, 54.7, front - 0.05, ink),
        lettering("BEFORE FIVE", 1.15, 649.6, 53, front - 0.05, ink),
    ]
    peak = (652.7, HOUSE - 0.8, 60.3)
    o += [
        strut("chain", (x, HOUSE - 0.8, 57.6), peak, 0.12, 0.12, "metal, east", 5)
        for x in (649.7, 655.7)
    ]
    return o


def bird():
    """The felt cardinal on the rail."""
    x, z, y = 557, 39, 33
    m = "cardinal, west"
    look = -1  # it faces the road
    body = cushion("body", x, z, 3.6, 3, y, y + 3.3, m, 0.5, "y", 5)
    return [
        body,
        lathe(
            "head",
            x + look * 0.7,
            z,
            [
                (1.2, y + 2.7),
                (1.45, y + 3.5),
                (1.25, y + 4.4),
                (0.75, y + 5),
                (0.1, y + 5.8),
            ],
            m,
            12,
        ),
        box("mask", x + look * 1.85, z, 0.5, 1.3, y + 3, y + 4, "scorched, west"),
        strut(
            "beak",
            (x + look * 2, z, y + 3.6),
            (x + look * 2.9, z, y + 3.4),
            0.4,
            0.05,
            "beak, west",
            6,
        ),
        strut(
            "tail",
            (x - look * 1.5, z, y + 1),
            (x - look * 3.6, z, y + 0.35),
            0.8,
            0.5,
            m,
            6,
        ),
        *(
            strut(
                "wing",
                (x + look * 0.3, z + s * 1.45, y + 2.5),
                (x - look * 1.8, z + s * 1.2, y + 1.2),
                0.7,
                0.3,
                m,
                6,
            )
            for s in (-1, 1)
        ),
    ]


def boxes():
    """Weatherproof outlets, the light switch by the deck's door, and nothing plugged in."""
    dark = lambda x0, x1, z0, z1, y0, wall: block(
        "outlet", x0, x1, z0, z1, y0, y0 + 4.8, f"bronzed, {wall}", 0.5
    )
    o = [dark(x - 1.4, x + 1.4, 37.6, 39.4, 11, "west") for x in (455.5, 600, 688)]
    o += [
        dark(739.6, DECK - 0.4, 133.1, 135.9, 11, "north"),
        dark(585.6, 588.6, HOUSE - 2, HOUSE, 18, "east"),
        # the painted one, its two covers a little open
        block("outlet", 615.4, 618.6, HOUSE - 1, HOUSE, 15.5, 22.5, "taupe, east"),
        block(
            "cover", 615.2, 618.8, HOUSE - 2.1, HOUSE - 1.3, 19.4, 22.7, "taupe, east"
        ),
        block(
            "cover", 615.2, 618.8, HOUSE - 2.1, HOUSE - 1.3, 15.6, 18.9, "taupe, east"
        ),
        block("switch", DECK - 1.3, DECK - 0.8, 174.4, 177.2, 48, 52.6, "ivory, north"),
        *(
            block(
                "toggle",
                DECK - 1.7,
                DECK - 1.3,
                175.4,
                176.2,
                y,
                y + 0.9,
                "ivory, north",
            )
            for y in (48.9, 50.9)
        ),
    ]
    return o


# ---- the table, its benches and chair
def clipped(points, x0, x1, z0, z1):
    """A flat outline trimmed to a rectangle."""
    for i, edge, keep in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for p, q in zip(points, points[1:] + points[:1]):
            a, b = (p[i] - edge) * keep, (q[i] - edge) * keep
            if a >= 0:
                out.append(p)
            if a * b < 0:
                t = a / (a - b)
                out.append(tuple(p[k] + (q[k] - p[k]) * t for k in (0, 1)))
        points = out
        if len(points) < 3:
            return []
    return points


def slats(x0, x1, z0, z1, way, y, rng, pitch=3.05, gap=0.42):
    """Diagonal boards filling a rectangle; `way` 1 runs toward +x and +z, -1 toward +x and -z."""
    o = []
    r = math.sqrt(0.5)
    along, over = (r, way * r), (-way * r, r)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    reach = (x1 - x0 + z1 - z0) / 2
    k = -reach
    while k < reach:
        strip = [
            (cx + along[0] * a + over[0] * b, cz + along[1] * a + over[1] * b)
            for a, b in (
                (-99, k),
                (99, k),
                (99, k + pitch - gap),
                (-99, k + pitch - gap),
            )
        ]
        shape = clipped(strip, x0, x1, z0, z1)
        k += pitch
        if len(shape) < 3:
            continue
        bm = bmesh.new()
        hi, lo = [[bm.verts.new(at(a, b, h)) for a, b in shape] for h in (y, y - 0.8)]
        bm.faces.new(hi)
        bm.faces.new(lo)
        for i in range(len(shape)):
            j = (i + 1) % len(shape)
            bm.faces.new((hi[i], hi[j], lo[j], lo[i]))
        o.append(finish(bm, "slat", rng.choice(WOODS)))
    return o


WOODS = ("acacia", "acacia", "acacia light", "acacia dark")


def trestle(x, z, half, wide, tall, foot, apart, thick, tie):
    """Two paired uprights on tapered feet, a rail low between them and a brace up from it at each end."""
    o = []
    for s in (-1, 1):
        px = x + s * half
        bm = bmesh.new()
        side = [
            (-wide / 2, 0.3),
            (wide / 2, 0.3),
            (wide / 2, foot * 0.62),
            (apart + 3, foot),
            (-apart - 3, foot),
            (-wide / 2, foot * 0.62),
        ]
        a, b = [
            [bm.verts.new(at(px + t, z + w, y)) for w, y in side]
            for t in (-thick / 2, thick / 2)
        ]
        bm.faces.new(a)
        bm.faces.new(b)
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((a[i], a[j], b[j], b[i]))
        o.append(finish(bm, "foot", "acacia"))
        o += [
            box("upright", px, z + q * (apart + 1.3), thick, 2.6, foot - 0.4, tall, w)
            for q, w in ((-1, "acacia"), (1, "acacia light"))
        ]
        # the brace runs between the uprights and up to the frame
        low, high = (px - s * 1, z, tie + 2), (px - s * (tall - tie) * 0.62, z, tall)
        bm = bmesh.new()
        ends = [
            [
                bm.verts.new(at(ax + dx, az + dz, y))
                for dx, dz in ((-1.6, -0.8), (1.6, -0.8), (1.6, 0.8), (-1.6, 0.8))
            ]
            for ax, az, y in (low, high)
        ]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((ends[0][i], ends[0][j], ends[1][j], ends[1][i]))
        o.append(finish(bm, "brace", "acacia dark"))
    o.append(box("stretcher", x, z, half * 2 + 3, 1.6, tie, tie + 3, "acacia"))
    return o


def topped(x, z, w, d, h, ways, rng, rail=1.9, deep=3.3):
    """A frame with diagonal boards let into it. `ways` maps each panel, as (column, row) of a grid, to how its boards run."""
    cols, rows = (1 + max(k[i] for k in ways) for i in (0, 1))
    x0, x1, z0, z1 = x - w / 2, x + w / 2, z - d / 2, z + d / 2
    o = [
        block("edge", x0, x1, z0, z0 + rail, h - deep, h, "acacia"),
        block("edge", x0, x1, z1 - rail, z1, h - deep, h, "acacia light"),
        block("edge", x0, x0 + rail, z0 + rail, z1 - rail, h - deep, h, "acacia"),
        block("edge", x1 - rail, x1, z0 + rail, z1 - rail, h - deep, h, "acacia"),
    ]
    mid = 0.8
    if rows > 1:
        o += [
            block(
                "middle",
                x0 + rail,
                x1 - rail,
                *sorted((z + s * 0.12, z + s * 1.7)),
                h - 1.1,
                h,
                "acacia",
            )
            for s in (-1, 1)
        ]
    if cols > 1:
        for a, b in (
            [(z0 + rail, z - 1.7), (z + 1.7, z1 - rail)]
            if rows > 1
            else [(z0 + rail, z1 - rail)]
        ):
            o.append(
                block("middle", x - mid, x + mid, a, b, h - 1.1, h, "acacia light")
            )
    for (c, r), way in ways.items():
        a = x0 + rail if c == 0 else x + mid
        b = x1 - rail if c == cols - 1 else x - mid
        p = z0 + rail if r == 0 else z + 1.7
        q = z1 - rail if r == rows - 1 else z - 1.7
        o += slats(a + 0.3, b - 0.3, p + 0.3, q - 0.3, way, h - 0.12, rng)
    return o


def dining():
    """IKEA's NORRMANSÖ table and its two benches."""
    rng = random.Random(5)
    x, z = 628, 105.7
    o = topped(
        x, z, 86.6, 39.4, 28.75, {(0, 0): 1, (1, 0): -1, (0, 1): -1, (1, 1): 1}, rng
    )
    o += trestle(x, z, 33.2, 29, 25.5, 4.2, 0.9, 2.2, 5.4)
    long = topped(
        628.6, 137.5, 78.75, 15.75, 17.75, {(0, 0): -1, (1, 0): 1}, rng, 1.5, 2.6
    )
    long += trestle(628.6, 137.5, 29.5, 15, 15.2, 2.8, 0.7, 1.7, 3.6)
    o += spun(long, 628.6, 137.5, -1.7)
    o += topped(640, 77, 39.4, 15.75, 17.75, {(0, 0): -1}, rng, 1.5, 2.6)
    o += trestle(640, 77, 13.5, 15, 15.2, 2.8, 0.7, 1.7, 3.6)
    return o


def bar(name, line, z, mat, thick):
    """A flat board cut to follow (x, y, breadth) points, `thick` across z."""
    bm = bmesh.new()
    pts = [(x, y) for x, y, _ in line]
    rings = []
    for (x, y, b), (nx, ny) in zip(line, across(pts)):
        rings.append(
            [
                bm.verts.new(
                    at(x + nx * s * b / 2, z + w * thick / 2, y + ny * s * b / 2)
                )
                for s, w in ((1, -1), (1, 1), (-1, 1), (-1, -1))
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return finish(bm, name, mat)


def folding_chair():
    """IKEA's ASKHOLMEN folding chair with a tufted cushion, built facing +x and turned to the table."""
    x, z = 606.4, 79.5
    w = 14.2
    o = []
    # each back leg sweeps up into the back; the front pair crosses behind it
    sweep = [
        (8.6, 0.3, 1.7),
        (3.2, 8.6, 1.9),
        (-3.4, 16, 2.6),
        (-6.4, 21.5, 2.9),
        (-8.3, 27.5, 2.6),
        (-9.3, 33.2, 2.2),
        (-9.4, 34.2, 1.2),
    ]
    cross = [(-8.4, 0.3, 1.7), (-2.4, 8.4, 1.8), (4.2, 16.6, 1.8)]
    for s in (-1, 1):
        o.append(
            bar(
                "back",
                [(x + a, y, b) for a, y, b in sweep],
                z + s * (w / 2 - 0.5),
                "acacia",
                0.9,
            )
        )
        o.append(
            bar(
                "leg",
                [(x + a, y, b) for a, y, b in cross],
                z + s * (w / 2 - 1.6),
                "acacia dark",
                0.9,
            )
        )
        o.append(
            bar(
                "side",
                [(x - 5.4, 15.6, 1.9), (x + 5.6, 16.4, 1.9), (x + 6.8, 16.7, 1.2)],
                z + s * (w / 2 - 2.6),
                "acacia",
                0.9,
            )
        )
    o += [
        box(
            "seat",
            x - 4.2 + k * 2.65,
            z,
            2.3,
            w - 1.2,
            17.1 + 0.12 * k,
            17.8 + 0.12 * k,
            WOODS[k % 4],
        )
        for k in range(5)
    ]
    for a, y0, y1, c in (
        (-7.0, 22.8, 24.6, "acacia"),
        (-8.0, 26.4, 28.2, "acacia light"),
        (-8.9, 30, 32.6, "acacia"),
    ):
        o.append(box("slat", x + a, z, 0.8, w - 1.8, y0, y1, c))
    o.append(box("rung", x + 6, z, 0.9, w - 1.8, 3.4, 4.8, "acacia dark"))
    pad_ = cushion(
        "cushion", x + 0.9, z, 11.4, 12.6, 18.2, 20.4, "tufted", 0.55, "y", 11
    )
    # four buttons pull its middle down
    for v in pad_.data.vertices:
        u, t, h = v.co.x / IN - (x + 0.9), -v.co.y / IN - z, v.co.z / IN - 19.3
        dip = sum(
            math.exp(-((u - a) ** 2 + (t - b) ** 2) / 1.5)
            for a in (-2.6, 2.6)
            for b in (-2.8, 2.8)
        )
        v.co.z -= 1.1 * dip * max(0, h) * 0.8 * IN
    o.append(pad_)
    return spun(o, x, z, 90)


def spun_chair():
    """Magis's Spun, at rest on the edge of its base."""
    cm = 1 / 2.54
    outside = [
        (0, 0),
        (18, 1.2),
        (32, 6),
        (41, 12.6),
        (45, 16.6),
        (45.5, 17.9),
        (44.6, 19),
        (39, 20.4),
        (32, 23),
        (26, 27.6),
        (22, 33),
        (20.5, 39),
        (21.2, 44.5),
        (24, 50),
        (29, 55.2),
        (36, 59.7),
        (43, 63),
        (45, 64.2),
        (45.5, 65.2),
        (44.6, 65.8),
        (40, 63.6),
        (34, 60.4),
        (28, 56.8),
        (22, 52.2),
        (16, 47.6),
        (9, 44.8),
        (0.1, 44),
    ]
    o = lathe(
        "spun",
        0,
        0,
        [(max(r, 0.1) * cm, h * cm) for r, h in curve(outside, 3)],
        "plum",
        112,
    )
    axis = Vector((-0.0373, 0.3727, 0.9272)).normalized()
    o.data.transform(Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4())
    lift = 0.35 - min(v.co.z for v in o.data.vertices) / IN
    o.data.transform(Matrix.Translation(at(538, 103.2, lift)))
    return [o]


def mat():
    """The half-round doormat inside the deck's door."""
    half = lambda r, back: [
        (740.6 - back, 154.2 + r * 0.93),
        *(
            (740.6 - back - r * math.sin(t), 154.2 + r * 0.93 * math.cos(t))
            for t in (math.pi * i / 20 for i in range(1, 20))
        ),
        (740.6 - back, 154.2 - r * 0.93),
    ]
    return [
        plate("doormat", half(16.4, 0), 0.3, 0.75, "rubber"),
        plate("doormat", half(13.4, 1.4), 0.7, 1, "rubber"),
    ]


# ---- the string lights
LIGHTS = "light.screened_porch_string_lights"
POLES = ((587, 107.5), (669.5, 103.8))
RAIL = 68.5


def strung(bulbs):
    """HELGEÖ's rod clamped to the table's ends, and the Festavia string looped along it."""
    m = "dark"
    o = []
    (x0, z0), (x1, z1) = POLES
    line = lambda x: z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    for (x, z), s in zip(POLES, (-1, 1)):
        o += [
            strut("pole", (x, z, 28), (x, z, 49), 0.62, 0.62, m, 10),
            strut("pole", (x, z, 49), (x, z, RAIL), 0.5, 0.5, m, 10),
            strut("collar", (x, z, 47.6), (x, z, 50), 0.85, 0.8, m, 10),
            strut("collar", (x, z, 66.8), (x, z, 68), 0.75, 0.75, m, 10),
            strut(
                "cap", (x + s * 1.6, z, RAIL), (x - s * 1.2, z, RAIL), 0.95, 0.95, m, 12
            ),
            # the clamp grips the edge of the top
            box("clamp", x + s * 2.6, z, 1.5, 3, 23.4, 30.4, m, 0),
            box("jaw", x + s * 1.2, z, 4.4, 3, 28.8, 30.2, m, 0),
            box("jaw", x + s * 1.2, z, 4.4, 2.6, 22.6, 23.8, m, 0),
            strut("screw", (x, z, 20.4), (x, z, 25.2), 0.3, 0.3, "chrome", 8),
            strut("pad", (x, z, 24.6), (x, z, 25.3), 0.9, 0.9, m, 12),
            strut("spindle", (x, z, 19.8), (x, z, 20.6), 1.2, 1, m, 8),
        ]
    o += [
        strut("rod", (x0, z0, RAIL), (628, line(628), RAIL), 0.55, 0.55, m, 10),
        strut("rod", (628, line(628), RAIL), (x1, z1, RAIL), 0.45, 0.45, m, 10),
    ]
    for x, z, y in bulbs:
        o += [
            strut("socket", (x, z, y + 0.8), (x, z, y + 2.6), 0.72, 0.8, m, 10),
            strut("neck", (x, z, y + 2.6), (x, z, y + 3.4), 0.4, 0.3, m, 8),
        ]
    # between two bulbs the slack is caught up over the rod, so the cable hangs in two or three loops
    clips = [x0 + 2, *(b[0] for b in bulbs), x1 - 1.5]
    for i, (a, b) in enumerate(zip(clips, clips[1:])):
        start = bulbs[i - 1] if i else None
        stop = bulbs[i] if i < len(bulbs) else None
        n = 1 if b - a < 8 else 2
        path = [(a, start[2] + 3.2)] if start else [(a, RAIL + 0.6)]
        for k in range(n):
            m0 = a + (b - a) * (k + 0.5) / n
            path += [(m0 - 1.3, RAIL - 0.4), (m0, RAIL + 0.75), (m0 + 1.3, RAIL - 0.4)]
            if k < n - 1:
                path.append((a + (b - a) * (k + 1) / n, RAIL - 5.4 - 1.2 * (i % 3)))
        path.append((b, stop[2] + 3.2) if stop else (b, RAIL + 0.6))
        smooth = curve(path, 5)
        o += tube(
            "cable",
            [(x, line(x) + 0.9 * math.sin(2.1 * x), y) for x, y in smooth],
            0.13,
            m,
            4,
        )
    return o


def globe(name, x, z, y, r, mat, sides=14, rings=8):
    return lathe(
        name,
        x,
        z,
        [
            (max(0.02, r * math.sin(t)), y - r * math.cos(t))
            for t in (math.pi * i / rings for i in range(rings + 1))
        ],
        mat,
        sides,
    )


def furnish(main):
    f = next(f for f in main["fixtures"] if f["entity"] == LIGHTS)
    keep = ceiling() + sides() + frame() + openings()
    keep += lantern() + sign() + bird() + boxes()
    keep += dining() + folding_chair() + spun_chair() + mat() + strung(f["bulbs"])
    cores = joined([globe("core", *b, 0.42, "white", 14, 8) for b in f["bulbs"]])
    cores.name = "glow:" + LIGHTS
    return keep, [cores], [], {}


def panes():
    """The screens, the bulbs' globes, the lantern's shade and the glass in the house wall. None is in the light map."""
    f = next(
        f
        for d in json.load(open("dist/house.json"))["floors"]
        for f in d["fixtures"]
        if f["entity"] == LIGHTS
    )

    def upright(outline, x, mat="netting"):
        """A sheet across an end wall, from (z, y) corners."""
        return quad("glass:sheet", [(x, z, y) for z, y in outline], (1, 0, 0), mat)

    def sheet(x0, x1, y0, y1, z, mat="netting"):
        return quad(
            "glass:sheet",
            [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)],
            (0, -1, 0),
            mat,
        )

    slanted = lambda z: 39.9 + (z - 82.5) * (74.4 - 39.4) / (HOUSE - 82.5)
    square = lambda a, b, y0, y1: [(a, y0), (b, y0), (b, y1), (a, y1)]
    fence = [
        ROAD,
        *(v for x, _, w, *_ in POSTS if x < DECK - 1 for v in (x, x + w)),
        DECK,
    ]
    o = [sheet(a, b, 1.9, HEAD, SCREENS - 2.2) for a, b in zip(fence[::2], fence[1::2])]
    south, north = 355.2, 744.7
    o += [
        upright(
            [
                (82.5, slanted(82.5)),
                (126.5, slanted(126.5)),
                (126.5, HEAD),
                (82.5, HEAD),
            ],
            south,
        ),
        upright(
            [(131.5, slanted(131.5)), (176, slanted(176)), (176, HEAD), (131.5, HEAD)],
            south,
        ),
        upright(square(47.7, 74.3, 22.2, 77), 354.6),
        upright(square(38.5, 82.5, 1.9, HEAD), north),
        upright(square(88, 132, 1.9, HEAD), north),
        upright(square(140.1, 168.5, 12.2, 77), 745.4),
    ]
    a, b, low, high = WINDOW
    u = (b - a) / 3
    o += [
        sheet(
            a + u * k + 2, a + u * (k + 1) - 2, low + 1, high - 1, HOUSE + 0.8, "pane"
        )
        for k in range(3)
    ]
    o += [
        sheet(a + 5.6, b - 5.6, 13, head - 7.4, 182.5, "pane")
        for a, b, head in (BEDROOM, LIVING)
    ]
    o += [globe("glass:bulb", *b, 1.14, "lantern", 28, 14) for b in f["bulbs"]]
    x, z, y = 516, HOUSE - 5.2, 73
    o.append(
        lathe(
            "glass:shade",
            x,
            z,
            [(3.2, y), (3.1, y - 2.6), (2.7, y - 4.8), (1.9, y - 6.2), (0.9, y - 6.8)],
            "globe, east",
            20,
        )
    )
    return o
