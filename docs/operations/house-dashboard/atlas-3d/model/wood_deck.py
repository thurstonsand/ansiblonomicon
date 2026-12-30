"""The wood deck, from Thurston's scan and photos: painted boards and rails out in the weather, the eaves and siding of the two wings it runs between, and the porch's end wall. Its frame's measurements are in rooms/wood_deck.mjs, which the whole house shares."""

import json
import random

import house as H
import lights as L
import screened_porch as SP
from kit import *
from screened_porch import block, end, lid

# Neither light is in Home Assistant, and both are to be replaced.
FLOODLIGHTS = (931, 170)  # under the eave at the house's corner: x, z
LANTERN = (330.8, 72.3)  # on the wall beside the kitchen run: z, and the rim of its cap
FEEDER = (939, 283)  # hangs under that eave: x, z
CHAIRS = (332.5, 356.5)  # the middle of each along z, against the outer rail

HERE = ("south", "east")
PALETTE.update(
    {
        "eave": ((0.285, 0.215, 0.148), 0.85),
        "eave cut": (PALETTE["cut"][0], 1),
        "vent": ((0.235, 0.175, 0.12), 0.8),
        "terracotta": ((0.34, 0.062, 0.035), 0.45),
        "flood lens": ((0.42, 0.42, 0.40), 0.3),
        "driftwood": ((0.30, 0.245, 0.18), 0.9),
        "driftwood brown": ((0.235, 0.165, 0.10), 0.9),
        "driftwood grey": ((0.165, 0.15, 0.137), 0.95),
        "scrim": PALETTE["netting"],
        "glazed": ((0.20, 0.235, 0.25), 0.1),
    }
)
for name in (
    *("eave", "eave cut", "vent", "terracotta", "flood lens", "scrim"),
    *("taupe", "siding", "bronzed", "metal", "sill", "bulb yellow"),
    *("chrome", "globe", "glazed", "cut"),
):
    for wall in HERE:
        PALETTE[f"{name}, {wall}"] = PALETTE[name]

HOUSE = json.load(open("dist/house.json"))
MAIN = next(f for f in HOUSE["floors"] if f["id"] == "main")
D = next(d for d in MAIN["decks"] if d["room"] == "wood_deck")
P = SP.P  # the porch's own frame, whose end wall closes this deck
PORCH, LIVING, RUN, KITCHEN = (
    D["walls"][k] for k in ("porch", "living", "run", "kitchen")
)
# each wall's siding stands this far before the plan's face, and the house's own plain wall is behind it
SKIN = 0.5
SOFFIT, GUTTER, TOP = 85.2, 90.2, 90.55
WINDOW, DOOR = (752.5, 848, 9.2, 79), (931.9, 962.9, 80.6)

TALL = 116
ROOM, OPENINGS, FLOORS = [], [], []
CLADDING = "siding"
OUTDOORS = True
CANVAS = None
# nothing here is told by where it stands: what goes down with a wall is named after it, and the rails never do
EDGES = [-1e4, 1e4, -1e4, 1e4]
# everything stops at the gutter but the porch's gable
ROOF = [TALL, 91.6, 99, 4.2, 744.5]
FAR, FAR_TRIANGLES = 768, 9000
FAR_KEEPS = ("decking",)


def swelled(objects, by=0.28):
    """Pieces the porch draws too, grown a hair so the two never share a face."""
    for o in objects:
        v = [p.co for p in o.data.vertices]
        middle = [(min(c[i] for c in v) + max(c[i] for c in v)) / 2 for i in range(3)]
        for c in v:
            for i in range(3):
                c[i] += math.copysign(by * IN, c[i] - middle[i])
    return objects


# ---- the house round it
def siding():
    """The siding, in whole rectangles whose seams lie behind trim. As `walls()` they would be welded, which leaves slivers the bake takes for hidden."""
    a, b, foot, head = WINDOW
    c, d, top = DOOR
    z = LIVING - SKIN
    pieces = [(PORCH, b, 0, foot - 2), (b, RUN + SKIN, 0, TOP)]
    pieces += [(PORCH, a, foot - 2, TOP), (a, b, head, TOP)]
    at_z = [(z, *p) for p in pieces]
    z = KITCHEN - SKIN
    at_z += [
        (z, *p)
        for p in (
            (RUN + SKIN, c, 0, TOP),
            (d, 975.5, 0, TOP),
            (c, d, top, TOP),
        )
    ]
    x = RUN + SKIN
    return [
        quad(
            "wall",
            [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)],
            (0, -1, 0),
            "siding, east",
        )
        for z, x0, x1, y0, y1 in at_z
    ] + [
        quad(
            "wall",
            [
                (x, LIVING - SKIN, 0),
                (x, KITCHEN - SKIN, 0),
                (x, KITCHEN - SKIN, TOP),
                (x, LIVING - SKIN, TOP),
            ],
            (1, 0, 0),
            "siding, south",
        )
    ]


def corners():
    """The boards at the house's corners, and what the siding ends on."""
    z, x, k = LIVING - SKIN, RUN + SKIN, KITCHEN - SKIN
    t = 0.75
    o = [
        block("corner", x - 3.5, x + t, z - t, z, 0, SOFFIT, "taupe, east"),
        block("corner", x, x + t, z, z + 3.5, 0, SOFFIT, "taupe, south"),
        # in the two inside corners
        block("corner", x, x + 1.45, k - 1.7, k, 0, SOFFIT, "taupe, south"),
        # over the kitchen's door
        block("frieze", x, 975.5, k - 0.9, k, 83.8, TOP, "taupe, east"),
        block("corner", PORCH + 0.3, PORCH + 1.8, z - 1.2, z, 0, SOFFIT, "taupe, east"),
        # the kitchen's outer corner
        block("corner", 972, 975.5 + t, k - t, k, 0, TOP, "taupe, east"),
        block("corner", 975.5, 975.5 + t, k, k + 4.4, 0, TOP, "taupe, east"),
        # the board the siding stands on
        block("skirt", PORCH + 0.3, x, z - 0.6, z, 0, 1.6, "taupe, east"),
        block("skirt", x, x + 0.6, z, k, 0, 1.6, "taupe, south"),
    ]
    return o


def casing(a, b, top, foot, face, sill):
    """The porch's stepped trim round an opening, mitred, as one skin."""
    shape = [(-0.25, 0.5), (0.05, 0.9), (2.3, 0.9), (2.5, 1.5), (3.4, 1.5), (3.6, 0.5)]
    loop = lambda out, deep: [
        (x, face - deep, y)
        for x, y in (
            (a - out, foot - (out if sill else 0)),
            (a - out, top + out),
            (b + out, top + out),
            (b + out, foot - (out if sill else 0)),
        )
    ]
    o = []
    for p, q in zip(shape, shape[1:]):
        near, far = loop(*p), loop(*q)
        for i in range(4 if sill else 3):
            j = (i + 1) % 4
            line = [near[i], near[j], far[j], far[i]]
            o.append(quad("casing", line, (0, -1, 0), "taupe, east"))
    return o


def reveal(a, b, y0, y1, face, deep):
    """The sides and head of an opening, back to what closes it, clear of the plain wall's own."""
    a, b, y1 = a + 0.15, b - 0.15, y1 - 0.15
    z0, z1, m = face - SKIN, face + deep, "taupe, east"
    side = lambda x: [(x, z0, y0), (x, z1, y0), (x, z1, y1), (x, z0, y1)]
    over = [(a, z0, y1), (b, z0, y1), (b, z1, y1), (a, z1, y1)]
    return [
        quad("jamb", side(a), (1, 0, 0), m),
        quad("jamb", side(b), (-1, 0, 0), m),
        quad("jamb", over, (0, 0, -1), m),
    ]


MEETING = 45  # where each window's two sashes pass


def windows():
    """Three double-hung windows in one frame."""
    a, b, low, high = WINDOW
    m, face, u = "taupe, east", LIVING, (b - a) / 3
    o = casing(a, b, high, low, face, True)
    o += reveal(a, b, low, MEETING, face, 0.9)[:2]
    o += reveal(a, b, MEETING, high, face, 0.1)
    under = [(a, -SKIN), (b, -SKIN), (b, 0.9), (a, 0.9)]
    o.append(quad("jamb", [(x, face + z, low) for x, z in under], (0, 0, 1), m))
    for x in (a + u, a + 2 * u):
        for y0, y1, back in ((low, MEETING, 0.9), (MEETING, high, 0.1)):
            side = [(1.7, back), (1.7, -0.4), (0.9, -0.5), (0.7, -0.9)]
            line = [(x - w, face + z) for w, z in side]
            line += [(x + w, face + z) for w, z in reversed(side)]
            o.append(plate("mullion", line, y0, y1, m))
    for k in range(3):
        x0, x1 = a + u * k + (1.7 if k else 0), a + u * (k + 1) - (1.7 if k < 2 else 0)
        for y0, y1, z, foot in (
            (low, MEETING + 0.8, 0.9, 3.2),
            (MEETING - 0.8, high, 0.1, 1.6),
        ):
            z0, z1 = face + z, face + z + 0.8
            o += [block("stile", x, x + 1.9, z0, z1, y0, y1, m) for x in (x0, x1 - 1.9)]
            o += [
                block("rail", x0 + 1.9, x1 - 1.9, z0, z1, *y, m)
                for y in ((y0, y0 + foot), (y1 - 1.7, y1))
            ]
    return o


GLASS = (936.9, 957.9, 13.5, 75.4)  # the kitchen door's


def kitchen_door():
    a, b, head = DOOR
    m, face = "taupe, east", KITCHEN
    g0, g1, low, high = GLASS
    z0, z1 = (
        face + 0.9,
        face + 1.3,
    )  # just in front of the kitchen's own door, which shows from here too
    o = casing(a, b, head, 0.3, face, False) + reveal(a, b, 1.7, head, face, 2.4)
    o += [
        block("stile", a, g0, z0, z1, 1.7, head, m),
        block("stile", g1, b, z0, z1, 1.7, head, m),
        block("rail", g0, g1, z0, z1, 1.7, low, m),
        block("rail", g0, g1, z0, z1, high, head, m),
        # the wood step across it, and the white threshold behind
        block("step", RUN + 1.7, 968, face - 4.4, face - 0.5, 0.3, 1.5, m),
        block("threshold", a, b, face - 0.5, z1, 0.3, 1.75, "sill, east"),
        block("sweep", a + 0.3, b - 0.3, z0 - 0.4, z0, 1.75, 3, m),
    ]
    # the bead that holds the glass
    for x0, x1, y0, y1 in (
        (g0 - 1, g0, low - 1, high + 1),
        (g1, g1 + 1, low - 1, high + 1),
        (g0, g1, low - 1, low),
        (g0, g1, high, high + 1),
    ):
        o.append(block("bead", x0, x1, z0 - 0.55, z0, y0, y1, m))
    x, level = a + 2.6, 37.5
    for name, y, near, far, r0, r1 in (
        ("rose", level, 0, 0.4, 1.25, 1.25),
        ("neck", level, 0.4, 1.5, 0.5, 0.5),
        ("knob", level, 1.4, 2.6, 1.2, 0.9),
        ("bolt", level + 6, 0, 0.6, 1.15, 1.0),
    ):
        o.append(
            strut(name, (x, z0 - near, y), (x, z0 - far, y), r0, r1, "metal, east", 14)
        )
    return o


def porch_end():
    """The porch's end wall as it looks from here, with the rail behind its screens."""
    x0, x1 = P["ends"][1]["x"]
    m, head = "taupe, south", P["head"]
    under = lambda z: SP.under(z) - 0.12
    stop = LIVING - 0.8
    o = end(
        x0,
        x1,
        [(32.3, head), (stop, head), (stop, under(stop)), (32.3, under(32.3))],
        "siding, south",
    )
    for a, b in ((32.3, 38.5), (132, 137), (171.5, stop)):
        o.append(block("post", x0, x1, a, b, 0, head + 0.4, m))
    x, z, w, d, foot, top = P["posts"][-1]
    o.append(block("post", x, x + w, z, z + d, foot, top + 0.2, m))
    o += [
        block("header", x0, x1 + 0.1, 38, stop, head - 0.6, head + 2, m),
        block("sill", x0, x1 + 0.2, 38.5, 132, 0, 1.9, m),
        block("threshold", x0, x1 + 0.2, 137, 171.5, 0, 0.7, m),
    ]
    rail = {"rails": [r for r in P["rails"] if r[0] == r[2]]}
    o += [box("rail", x, z, w, d, y0, y1, m) for x, z, w, d, y0, y1 in H.rails(rail)]
    o += [box("baluster", x, z, 1.5, 1.5, 3, 30, m) for x, z in H.balusters(rail)]
    o += SP.screen_door(745.4, 137.4, 171.2, 11, (), 171.2, "south", -1)
    swelled(o)
    for a, b in ((32.3, 38.5), (82.5, 88), (132, 137), (171.5, stop)):
        o += [lid(x0 - 0.2, x1 + 0.2, a - 0.2, b + 0.2, y) for y in (1.75, 49.9)]
    # where the roof is taken off it
    y = lambda z: SP.under(z) + 0.2
    ends = [(x0 - 0.2, 32.3), (x1 + 0.2, 32.3), (x1 + 0.2, stop), (x0 - 0.2, stop)]
    o.append(quad("lid", [(x, z, y(z)) for x, z in ends], (0, 0, 1), "cut, south"))
    z = LIVING - 0.45
    foot = [(x0 - 0.2, z, 0), (x1 + 0.2, z, 0)]
    over = [(x1 + 0.2, z, y(z)), (x0 - 0.2, z, y(z))]
    o.append(quad("lid", foot + over, (0, 1, 0), "cut, south"))
    return o


# ---- the eaves
def eaves():
    """Soffit, vent, trim and gutter along both wings, meeting in a mitre at the house's corner. Only an eave: the roof on it is left out."""
    # out from the wall and up: each stretch of the soffit, then round the gutter
    across = [
        ("taupe", [(0.5, 81.6), (1.3, 81.6), (1.3, SOFFIT)]),
        ("eave", [(1.3, SOFFIT), (5, SOFFIT)]),
        ("vent", [(5, SOFFIT), (7, SOFFIT)]),
        ("eave", [(7, SOFFIT), (11.7, SOFFIT)]),
        ("eave", [(11.7, SOFFIT), (11.7, 84.5), (13.2, 84.5), (13.2, 85.6)]),
        (
            "eave",
            [(13.2, 85.6), (16.7, 85.6), (17, 86.6), (17.7, 87.7), (18.1, 88.6)]
            + [(18.1, 89.6), (18.4, 89.7), (18.4, GUTTER), (17.9, GUTTER)],
        ),
        ("eave cut", [(17.9, GUTTER), (0.2, TOP)]),
    ]
    wings = {
        "east": lambda out, far: (
            far if far == PORCH + 0.4 else RUN + out,
            LIVING - out,
        ),
        "south": lambda out, far: (
            RUN + out,
            far if far == KITCHEN - 0.6 else LIVING - out,
        ),
    }
    o = []
    for wall, place in wings.items():
        stop = PORCH + 0.4 if wall == "east" else KITCHEN - 0.6
        for mat, line in across:
            for (a, ya), (b, yb) in zip(line, line[1:]):
                # its outside lies to the right of the way it is drawn
                sideways, up = yb - ya, a - b
                facing = (sideways, 0, up) if wall == "south" else (0, -sideways, up)
                corners = [(a, ya, None), (b, yb, None), (b, yb, stop), (a, ya, stop)]
                o.append(
                    quad(
                        "eave",
                        [(*place(out_, far), y) for out_, y, far in corners],
                        facing,
                        f"{mat}, {wall}",
                    )
                )
        # each end of it: against the porch or the kitchen, and at the mitre, which shows once the other wing is lowered
        shape = [p for _, line in across[4:6] for p in line] + [
            (0.5, GUTTER),
            (0.5, SOFFIT),
        ]
        east = wall == "east"
        o.append(
            quad(
                "eave end",
                [(*place(a, stop), y) for a, y in shape],
                (-1, 0, 0) if east else (0, 1, 0),
                f"eave cut, {wall}",
            )
        )
        # set back a little, so the two at the mitre never share a plane
        back = (-0.4, 0) if east else (0, 0.4)
        o.append(
            quad(
                "eave end",
                [(RUN + a + back[0], LIVING - a + back[1], y) for a, y in shape],
                (1, 1, 0) if east else (-1, -1, 0),
                f"eave cut, {wall}",
            )
        )
    return o


def downspouts():
    """One from the gutter's corner back to the wall and down to the boards; one at the kitchen's outer corner."""
    m = "taupe, east"
    z = LIVING - SKIN - 2.4
    x = 924.2
    path = [
        (x, a, y)
        for a, y in (
            *curve([(165.2, 86), (165.2, 84.2), (166.6, 82), (174, 78.8), (z, 76)], 4),
            *((z, 74), (z, 3.6), (z - 0.7, 2.1), (z - 4.6, 1.5)),
        )
    ]
    o = squared(path, 3.4, 2.5, m)
    o += [block("strap", x - 2, x + 2, z - 1.5, z + 2.4, y, y + 1, m) for y in (24, 66)]
    x, z = 977.9, KITCHEN + 2.6
    o += squared([(x, z, 88), (x, z, -30)], 2.6, 3.4, m)
    return o


def squared(path, w, d, mat):
    """A rectangular pipe through (x, z, y) points that bends only up and across z."""
    bm = bmesh.new()
    rings = []
    line = [(z, y) for _, z, y in path]
    for (x, z, y), (nz, ny) in zip(path, across(line)):
        rings.append(
            [
                bm.verts.new(at(x + s * w / 2, z + nz * t * d / 2, y + ny * t * d / 2))
                for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return [finish(bm, "downspout", mat)]


# ---- the deck
def boards():
    """The floor, its boards' ends, and the rim under them."""
    level = lambda points: quad(
        "floor", [(x, z, 0.3) for x, z in points], (0, 0, 1), "decking"
    )
    alcove, slant, wide, run = D["parts"]
    outline = [alcove[0], alcove[1], alcove[2], slant[2], wide[1], wide[2], wide[3]]
    o = [level(outline), level(run)]
    for (ax, az), (bx, bz) in zip(D["edge"], D["edge"][1:]):
        n = (bz - az, ax - bx, 0)
        for y0, y1 in ((-0.9, 0.3), (-10, -1.2)):
            line = [(ax, az, y0), (bx, bz, y0), (bx, bz, y1), (ax, az, y1)]
            o.append(quad("rim", line, n, "railing"))
    return o


def balustrade():
    """The cap, the boards under it, balusters nailed to them and to the rim, and posts bolted on outside."""
    n = len(D["line"]) - 1
    o = []
    for i, (points, y0, y1) in enumerate(D["rails"]):
        # mitred ends meet; the boards under the cap stop a hair short so their seams show
        gap = 0 if i < n else 0.04
        (ax, az), (bx, bz) = points[0], points[1]
        long = math.hypot(bx - ax, bz - az)
        dx, dz = (bx - ax) / long * gap, (bz - az) / long * gap
        a, b, c, d = points
        inset = [(a[0] + dx, a[1] + dz), (b[0] - dx, b[1] - dz)]
        inset += [(c[0] - dx, c[1] - dz), (d[0] + dx, d[1] + dz)]
        o.append(plate("rail", inset, y0, y1, "railing"))
    o += [
        box("baluster", x, z, 1.5, 1.5, -4, 37.4, "railing", rot=turn)
        for x, z, turn in D["balusters"]
    ]
    for x, z, turn in D["posts"]:
        o.append(box("post", x, z, 3.5, 3.5, -10.5, 37.4, "railing", rot=turn))
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        out = lambda r: (x + s * r, z - c * r)
        o += [
            strut("bolt", (*out(1.7), y), (*out(2.05), y), 0.6, 0.6, "metal", 6)
            for y in (-7.6, -3.4)
        ]
    return o


# ---- what hangs on the house
def floodlights():
    """Two black heads and a motion sensor under the soffit: one head aims out over the rail, the other almost straight down."""
    x, z = FLOODLIGHTS
    m = "metal, east"
    o = [
        lathe("plate", x, z, [(2.3, SOFFIT), (2.3, 84.3), (1.6, 83.8), (0.1, 83.7)], m)
    ]
    go = lambda p, way, r: tuple(p[i] + way[i] * r for i in range(3))
    for side, turn, dip in ((1.4, -42, 40), (-1.4, -100, 78)):
        a, e = math.radians(turn), math.radians(dip)
        way = math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), -math.sin(e)
        elbow = (x + side, z, 82.9)
        neck, flare = go(elbow, way, 2), go(elbow, way, 4.3)
        o += [
            strut("knuckle", (x + side * 0.7, z, 84), elbow, 0.5, 0.6, m, 8),
            strut("socket", elbow, neck, 0.8, 0.9, m, 14),
            strut("head", neck, flare, 0.95, 2.35, m, 24),
            strut("rim", flare, go(flare, way, 0.8), 2.45, 2.45, m, 24),
            strut(
                "lens",
                go(flare, way, 0.7),
                go(flare, way, 0.85),
                1.85,
                1.85,
                "flood lens, east",
                24,
            ),
        ]
    eye = (x + 0.2, z - 0.3, 83.2)
    o += [
        strut("knuckle", (x, z, 84), eye, 0.4, 0.4, m, 8),
        strut("sensor", eye, go(eye, (0.5, -0.4, -0.77), 1.9), 0.9, 1.35, m, 12),
    ]
    return o


def lantern():
    """A black coach lantern with a clear bell round a yellow bulb, on a plate with round ends."""
    z, y = LANTERN
    x, m = RUN + 5.4, "metal, south"
    spin = lambda name, line, mat=m, sides=40: lathe(
        name, x, z, [(r, y + h) for r, h in line], mat, sides
    )
    # the plate, thicker in the middle
    bm = bmesh.new()
    rings = []
    for out, inset in ((SKIN, 0), (1.1, 0), (1.5, 0.35), (1.65, 0.9)):
        edge = oblong(0, 0, 4.7 - 2 * inset, 7.6 - 2 * inset, 2.3 - inset, 8)
        rings.append([bm.verts.new(at(RUN + out, z + a, y + 2 + b)) for a, b in edge])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            k = (i + 1) % len(a)
            bm.faces.new((a[i], a[k], b[k], b[i]))
    bm.faces.new(rings[-1])
    back = finish(bm, "back", m, True)
    back.data.set_sharp_from_angle(angle=math.radians(50))
    bend = curve([(RUN + 1.4, 1.6), (RUN + 2.6, 3.8), (RUN + 4, 4.7), (x, 4.4)], 5)
    dome = curve([(0.75, 3.9), (1.3, 3.75), (2.1, 3.3), (2.7, 2.4), (3.1, 1.5)], 3)
    dome += [
        (3.4, 1.4),
        (3.8, 0.8),
        (3.8, 0.6),
        (4.35, 0.4),
        (4.5, 0.15),
        (4.5, 0),
        (4.1, -0.2),
    ]
    dome += [(4.1, -0.45), (3.7, -0.65), (3.5, -0.95), (3.05, -0.95), (2.9, -0.5)]
    dome += [(0.1, -0.4)]
    ball = [
        (0.1, 6.3),
        (0.42, 6.15),
        (0.62, 5.7),
        (0.5, 5.3),
        (0.3, 5.05),
        (0.65, 4.85),
    ]
    ball += [(0.65, 4.65), (0.45, 4.6), (0.8, 4.3), (0.85, 3.9)]
    tip = [(0.1, -5.9), (0.45, -6), (0.45, -6.5), (1.25, -6.6), (1.3, -7), (0.95, -7.3)]
    tip += [(0.4, -7.5), (0.4, -7.8), (0.62, -8.2), (0.5, -8.6), (0.1, -8.9)]
    bulb = [
        (0.75, -0.5),
        (0.8, -1.5),
        (1.05, -2.2),
        (1.45, -3),
        (1.6, -3.7),
        (1.5, -4.3),
    ]
    bulb = curve([*bulb, (1.1, -4.9), (0.5, -5.2), (0.05, -5.25)], 2)
    return [
        back,
        *tube("arm", [(a, z, y + b) for a, b in bend], 0.5, m, 10),
        spin("dome", dome, sides=48),
        spin("ball", ball, sides=20),
        spin("tip", tip, sides=20),
        spin("bulb", bulb, "bulb yellow, south", 24),
        *(
            strut(
                "screw",
                (RUN + 1.5, z + s, y + 1.4),
                (RUN + 1.85, z + s, y + 1.4),
                0.3,
                0.25,
                m,
                8,
            )
            for s in (-1.4, 1.4)
        ),
    ]


def bird_feeder():
    """A terracotta roof and tray with a clear cylinder between, on a wire from the soffit. It is empty."""
    x, z = FEEDER
    m, wire = "terracotta, south", "chrome, south"
    o = [
        lathe(
            "roof",
            x,
            z,
            [
                *((0.1, 75.2), (0.9, 75), (1.2, 74.6), (3.2, 73.9), (4.7, 73.1)),
                *((5.25, 72.6), (5.25, 72.35), (4.5, 72.6), (3.0, 72.9), (0.1, 73)),
            ],
            m,
            40,
        ),
        lathe(
            "tray",
            x,
            z,
            [
                *((0.1, 67.5), (2.6, 67.5), (3.7, 68), (4.9, 68.45), (5.2, 68.5)),
                *((5.25, 68.9), (4.9, 68.95), (3.6, 68.5), (3.0, 68.2), (0.1, 68.2)),
            ],
            m,
            40,
        ),
        strut("wire", (x, z, 68.2), (x, z, 78.2), 0.09, 0.09, wire, 5),
        *(
            strut(
                "wire",
                (x, z + s * 0.1, 78.2),
                (x, z + s * 0.45, 83.2),
                0.08,
                0.08,
                wire,
                5,
            )
            for s in (-1, 1)
        ),
        strut("knot", (x, z, 77.9), (x, z, 78.5), 0.25, 0.25, wire, 6),
        strut("hook", (x, z, 83), (x, z, SOFFIT), 0.14, 0.14, wire, 6),
        strut("hook", (x, z - 0.5, 83.1), (x, z + 0.5, 83.1), 0.14, 0.14, wire, 6),
    ]
    return o


# ---- the chairs
def folded_chair(middle, lean, rng):
    """A slatted teak armchair gone grey, folded flat and stood on its feet against the rail. Built from its side view: how far out from the rail, how high, and where across its 21 inches."""
    face = D["line"][-1][0]  # the rail it leans on
    X = lambda out: face - out
    wood = ("driftwood", "driftwood", "driftwood brown")
    o = []

    def side(name, line, where, thick, mat):
        """A flat bar cut to follow (out, height, breadth) points, standing across the chair's width."""
        o.append(
            SP.bar(name, [(X(a), y, b) for a, y, b in line], middle + where, mat, thick)
        )

    def slat(out, y0, y1, half, bow, mat, thick=0.6, slope=0.0):
        """A board across the chair, bowed away from the sitter, `slope` out for each inch down."""
        n = 8
        bm = bmesh.new()
        rings = []
        for i in range(n + 1):
            t = 2 * i / n - 1
            deep = out + bow * (t * t - 1)
            rings.append(
                [
                    bm.verts.new(
                        at(X(deep + d + (y1 - y) * slope), middle + t * half, y)
                    )
                    for d, y in ((0, y0), (0, y1), (-thick, y1), (-thick, y0))
                ]
            )
        for a, b in zip(rings, rings[1:]):
            for i in range(4):
                bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
        o.append(finish(bm, "slat", mat))

    # the back's uprights run down to the feet nearest the house
    leaning = lambda y: 1.4 + (37.4 - y) * 0.325
    for s in (-1, 1):
        side(
            "upright",
            [
                (leaning(y), y, b)
                for y, b in ((0.35, 1.9), (18, 2), (30, 1.9), (36.4, 1.7), (37.6, 1.0))
            ],
            s * 8.1,
            0.95,
            "driftwood grey" if s < 0 else "driftwood",
        )
        # the front legs, folded up in front of them
        side(
            "leg",
            [(6.6, 0.35, 1.8), (9.2, 13, 2), (10.4, 24.6, 2), (10.5, 25.7, 1.2)],
            s * 9.6,
            0.95,
            wood[0],
        )
        # the seat's sides
        side(
            "seat side",
            [(10.8, 10.6, 1.4), (9.6, 18, 1.7), (8.6, 26.6, 1.6), (8.4, 27.3, 1.0)],
            s * 7.05,
            0.95,
            "driftwood brown",
        )
        # an arm folded up beside the back, its broad face out, on a brass hinge
        out = 2.7
        arm = [
            (-1.3, 19.4),
            (1.0, 19.4),
            (1.25, 27),
            (1.35, 40.2),
            (-1.35, 40.2),
            (-1.3, 27),
        ]
        tilt = lean * (0.13 if s > 0 else 0.02)
        bm = bmesh.new()
        near, far = [
            [
                bm.verts.new(
                    at(
                        X(leaning(y) * 0.55 + out + d),
                        middle + s * 9.7 + a + (y - 19.4) * tilt,
                        y,
                    )
                )
                for a, y in arm
            ]
            for d in (0, -0.9)
        ]
        bm.faces.new(near)
        bm.faces.new(far)
        for i in range(len(arm)):
            k = (i + 1) % len(arm)
            bm.faces.new((near[i], near[k], far[k], far[i]))
        o.append(finish(bm, "arm", wood[(s + 1) // 2]))
        hinge = middle + s * 9.2 + 13.4 * tilt
        o.append(
            block(
                "hinge",
                X(leaning(32.8) * 0.55 + out + 0.15),
                X(leaning(32.8) * 0.55 + out - 0.1),
                hinge - 0.8,
                hinge + 0.8,
                31.4,
                34.4,
                "brass",
            )
        )
        # the curved link from the arm down to the seat
        side(
            "link",
            [
                (p, y, 1.7)
                for p, y in curve(
                    [(5.6, 34), (6.6, 31.4), (7.2, 28.4), (9.4, 25.6), (10, 22.8)], 4
                )
            ],
            s * 8.75 + 0.2 * tilt,
            0.85,
            "driftwood" if s > 0 else "driftwood brown",
        )
    # six slats up the back
    for k in range(6):
        y = 18.6 + k * 3.05
        slat(
            leaning(y + 1.4) + 0.75,
            y,
            y + 2.85,
            7.6,
            0.9,
            "driftwood grey",
            slope=0.325,
        )
    # and five across the seat, bowed the same way
    for k in range(5):
        y = 12.2 + k * 2.95
        slat(
            11.5 - (y - 12.2) * 0.14,
            y,
            y + 2.75,
            6.6,
            1.0,
            "driftwood brown",
            slope=0.14,
        )
    slat(12.2, 9.4, 11, 7.4, 0.8, "driftwood")
    # the bar across the front legs, and two between the back ones near the floor
    slat(11.3, 14.6, 16.4, 10.1, 0, "driftwood", 0.8)
    for y in (4.2, 8.4):
        slat(leaning(y) + 0.4, y - 0.8, y + 0.8, 7.7, 0, rng.choice(wood[:2]), 0.8)
    return o


# ---- light from indoors
def lamps(main):
    """The living room's lamps as they stand there. Their models shade and shine in the bake but belong to that room."""
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == "light.living_room_" + name
    )
    for name in ("front_right_floor_lamp", "rear_center_floor_lamp"):
        L.cone_lamp(light(name))
    for build, name in (
        (L.signe, "floor_light_left"),
        (L.signe, "floor_light_right"),
        (L.wall_wash, "wall_wash_right"),
    ):
        # their tubes would shade their own emitters
        parts, glows = build(light(name))
        for o in (*parts, *glows):
            bpy.data.objects.remove(o)
    tv = next(f for f in main["fixtures"] if f["entity"] == TV)
    # where living_room.py traces the screen: brought down to the seats, and up over the mantel
    for key, x, y in ((TV, 653, 62), (TV + ":up", 643, 88)):
        o = L.emitter("AREA", {**tv, "x": x, "y": 281}, y, shape="RECTANGLE")
        o.data.size, o.data.size_y = 64 * IN, 36 * IN
        L.lamps[key] = [L.aim(o, 0)]


TV = "media_player.living_room_living_room"


def furnish(main):
    lamps(main)
    rng = random.Random(3)
    keep = boards() + balustrade()
    keep += siding() + corners() + windows() + kitchen_door() + porch_end()
    keep += eaves() + downspouts()
    keep += floodlights() + lantern() + bird_feeder()
    for z, lean in zip(CHAIRS, (0.4, 1)):
        keep += folded_chair(z, lean, rng)
    return keep, [], [], {}


def panes():
    """The porch's screens, the glass in the house, and the lantern's and feeder's own. None is in the light map."""

    def sheet(x0, x1, y0, y1, z, mat="glazed, east"):
        line = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]
        return quad("glass:sheet", line, (0, -1, 0), mat)

    x = 744.7
    o = [
        quad(
            "glass:sheet",
            [(x, a, y0), (x, b, y0), (x, b, y1), (x, a, y1)],
            (1, 0, 0),
            "scrim, south",
        )
        for x, a, b, y0, y1 in (
            (x, 38.8, 82.2, 2.2, P["head"] - 0.8),
            (x, 88.3, 131.7, 2.2, P["head"] - 0.8),
            (745.4, 140.1, 168.5, 12.2, 77),
        )
    ]
    a, b, low, high = WINDOW
    u = (b - a) / 3
    for k in range(3):
        x0, x1 = a + u * k + 3, a + u * (k + 1) - 3
        o += [
            sheet(x0, x1, low + 3, MEETING - 0.8, LIVING + 1.3),
            sheet(x0, x1, MEETING + 0.8, high - 1.5, LIVING + 0.5),
        ]
    g0, g1, low, high = GLASS
    o.append(sheet(g0, g1, low, high, KITCHEN + 2.6))
    z, y = LANTERN
    bell = [(3.15, -0.5), (3.1, -2), (2.95, -3.6), (2.65, -5), (2.1, -5.9), (1.2, -6.5)]
    bell = curve(bell, 3)
    o.append(
        lathe(
            "glass:bell",
            RUN + 5.4,
            z,
            [(r, y + h) for r, h in bell],
            "globe, south",
            40,
        )
    )
    x, z = FEEDER
    o.append(
        lathe("glass:tube", x, z, [(3.15, 68.4), (3.05, 72.9)], "globe, south", 28)
    )
    return o
