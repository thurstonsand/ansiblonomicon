"""The whole house as plain slabs, in plan inches: only there to block, bounce and admit light around the room being baked."""

import json

from kit import *
from mathutils import Matrix
import numpy as np

FULL, SILL, HEAD, UP = 96, 30, 84, 107
DOWN = -115.2  # the basement floor
vault = lambda z: min(
    204, 96 + 0.83 * (z - 190)
)  # the living room scan: 8 ft at the windows, 17 ft past the ridge
SKYLIGHTS = [(710, 732, 222, 250), (801, 824, 222, 250)]
# the main bedroom scan: two eight-sided trays, each (x0, x1, z0, z1, cut corner, height of the ledge it opens in)
TRAYS = [(382, 574, 211, 324, 27, 96), (414, 543, 236, 300, 20, 105)]
TRAY_TOP = 114


def slope(x0, x1, z0, z1, low, thick, mat):
    """A slab whose underside follows low(z)."""
    o = box("shell", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0, 1, mat)
    for v in o.data.vertices:
        z = -v.co.y / IN
        v.co.z = (low(z) + (thick if v.co.z > 0.5 * IN else 0)) * IN
    return o


span = lambda o, t=6: [
    min(o[0], o[2]) - (t / 2 if o[0] == o[2] else 0),
    min(o[1], o[3]) - (t / 2 if o[1] == o[3] else 0),
    abs(o[2] - o[0]) or t,
    abs(o[3] - o[1]) or t,
]


def tray(outer, holes):
    """The bedroom ceiling: a ledge with an eight-sided hole, the hole's sides, and the next ledge above."""
    bm = bmesh.new()
    ring = lambda points, y: [bm.verts.new(at(x, z, y)) for x, z in points]

    def eight(x0, x1, z0, z1, c):
        return [
            (x0 + c, z0),
            (x1 - c, z0),
            (x1, z0 + c),
            (x1, z1 - c),
            (x1 - c, z1),
            (x0 + c, z1),
            (x0, z1 - c),
            (x0, z0 + c),
        ]

    band = lambda a, b: [
        bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i])) for i in range(8)
    ]
    edge = eight(*outer, 0.01)
    for i, (*hole, cut, y) in enumerate(holes):
        lid = holes[i + 1][-1] if i + 1 < len(holes) else TRAY_TOP
        low = ring(eight(*hole, cut), y)
        band(ring(edge, y), low)
        band(low, ring(eight(*hole, cut), lid))
        edge = eight(*hole, cut)
    bm.faces.new(ring(edge, TRAY_TOP))
    return finish(bm, "shell", "ceiling")


def slope_outside(slabs):
    """The yard's real slope, left open over the basement, so its windows see as much sky as they do and the buried walls stay dark."""
    yard = json.load(open("dist/yard.json"))
    n, step = yard["n"], yard["step"]
    heights = np.array(yard["heights"]).reshape(n, n)

    def height(x, z):
        a, b = (x - yard["x"]) / step, (z - yard["z"]) / step
        i, j = int(a), int(b)
        p, q = a - i, b - j
        (h00, h10), (h01, h11) = heights[j : j + 2, i : i + 2]
        return (h00 * (1 - p) + h10 * p) * (1 - q) + (h01 * (1 - p) + h11 * p) * q

    under = lambda x, z: any(
        s["rect"][0] - 6 < x * 12 < s["rect"][0] + s["rect"][2] + 6
        and s["rect"][1] - 6 < z * 12 < s["rect"][1] + s["rect"][3] + 6
        for s in slabs
    )
    bm = bmesh.new()
    corner = {
        (x, z): bm.verts.new(at(x * 12, z * 12, height(x, z) * 12))
        for x in range(-30, 141)
        for z in range(-60, 121)
    }
    for x, z in corner:
        if x < 140 and z < 120 and not under(x + 0.5, z + 0.5):
            bm.faces.new(
                [corner[p] for p in ((x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1))]
            )
    return finish(bm, "shell", "ground")


def prism(points, z0, z1, mat):
    """An upright outline of (x, y) points given depth from z0 to z1: a gable, or a vaulted ceiling seen end on."""
    bm = bmesh.new()
    near, far = ([bm.verts.new(at(x, z, y)) for x, y in points] for z in (z0, z1))
    n = len(points)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((near[i], near[k], far[k], far[i]))
    for ring in (near, far):
        bm.faces.new(ring)
    return finish(bm, "shell", mat)


def gable(g, y0=0):
    """A room's ridged ceiling, its ridge along z, and the walls that close its ends above the rest."""
    x, z, w, d = g["rect"]
    ridge = g["ridge"]
    reach = max(ridge - x, x + w - ridge) + 4
    line = [
        (a, y0 + g["foot"] + g["slope"] * (w / 2 - abs(a - ridge)))
        for a in (ridge - reach, ridge, ridge + reach)
    ]
    roof = [*line, *((a, y + 7) for a, y in reversed(line))]
    return [prism(roof, z - 3.5, z + d + 6.5, "ceiling")] + [
        prism([(a, y0 + y) for a, y in shape], *front["z"], "wall")
        for front in g["fronts"]
        for shape in front["solid"]
    ]


def well(w):
    """Where part of a flat ceiling climbs to a peak and down again round sloped glass: the ceiling's underside follows `line`, open to the sky past `glass.from` along x, between each pair of z."""
    _, z, _, deep = w["rect"]
    a, peak, b = w["line"]
    c = w["glass"]["from"]
    lip = [c, peak[1] + (b[1] - peak[1]) * (c - peak[0]) / (b[0] - peak[0])]
    past = [b[0] + 6, b[1] + (b[1] - peak[1]) * 6 / (b[0] - peak[0])]
    # a little above what the room draws of it, and its ends no lower than the flat ceiling
    lid = lambda run, z0, z1: prism(
        [*([p, y + 0.3] for p, y in run), *([p, y + 7] for p, y in reversed(run))],
        z0,
        z1,
        "ceiling",
    )
    edges = [z, *(v for pair in w["glass"]["z"] for v in pair), z + deep]
    ends = [a, peak, b]
    return [
        lid([[a[0] - 4, a[1]], a, peak, lip], z - 4, z + deep + 4),
        *(lid([lip, past], *pair) for pair in zip(edges[::2], edges[1::2])),
        prism(ends, z - 3.9, z, "wall"),
        prism(ends, z + deep, z + deep + 3.9, "wall"),
    ]


def balusters(p):
    """Where a screened porch's balusters stand, evenly between the ends of each rail."""
    for x0, z0, x1, z1 in p["rails"]:
        n = round(math.hypot(x1 - x0, z1 - z0) / 6.5)
        for i in range(1, n):
            yield x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n


def rails(p):
    """The cap and foot rail over each line of balusters: (x, z, width, depth, foot, top)."""
    for x0, z0, x1, z1 in p["rails"]:
        w, d = abs(x1 - x0), abs(z1 - z0)
        for deep, y0, y1 in ((6, 31.5, 33), (1.5, 29.7, 31.5), (3, 1.5, 3)):
            yield (
                (x0 + x1) / 2,
                (z0 + z1) / 2,
                w or deep,
                d or deep,
                y0,
                y1,
            )


def end_wall(end, mat):
    """An end wall's shapes, each an upright (z, y) outline given depth along x."""
    o = []
    for shape in end["shapes"]:
        bm = bmesh.new()
        near, far = ([bm.verts.new(at(x, z, y)) for z, y in shape] for x in end["x"])
        for i in range(len(shape)):
            k = (i + 1) % len(shape)
            bm.faces.new((near[i], near[k], far[k], far[i]))
        bm.faces.new(near)
        bm.faces.new(far)
        o.append(finish(bm, "shell", mat))
    return o


def netting(sheer):
    """Screens let `sheer` of the light straight through and catch the rest."""
    t = material("netting").node_tree
    mix = t.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 1 - sheer
    clear = t.nodes.new("ShaderNodeBsdfTransparent")
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(t.nodes["Principled BSDF"].outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])


def screened(p, room):
    """A screened porch against the house: its sloped roof with skylights, its mesh, and the frame that carries them, which the porch's own model draws itself."""
    roof = p["roof"]
    low = lambda z: roof["foot"] + roof["slope"] * (z - roof["start"])
    x, z, w, d = roof["over"]
    holes = roof["skylights"]
    edges = [x, *(v for h in holes for v in (h[0], h[0] + h[2])), x + w]
    o = [
        # a hair above the boards the porch draws under it
        slope(a, b, z0, z1, lambda z: low(z) + 0.3, 8, "stained")
        for i, (a, b) in enumerate(zip(edges, edges[1:]))
        for z0, z1 in (
            [(z, holes[i // 2][1]), (sum(holes[i // 2][1::2]), z + d)]
            if i % 2
            else [(z, z + d)]
        )
    ]
    west, front, east, back = p["inside"]
    # the house goes on up behind the roof
    o.append(box("shell", x + w / 2, back + 3, w, 6, UP - 1, low(back) + 9, "wall"))
    netting(p["sheer"])
    for corners in (
        [(west, front - 2.2), (east, front - 2.2)],
        *([(e["x"][0] + 2.7, front), (e["x"][0] + 2.7, back)] for e in p["ends"]),
    ):
        (x0, z0), (x1, z1) = corners
        o.append(
            quad(
                "shell",
                [
                    (x0, z0, 1),
                    (x1, z1, 1),
                    (x1, z1, p["head"]),
                    (x0, z0, p["head"]),
                ],
                (0, 1, 0) if z0 == z1 else (1, 0, 0),
                "netting",
            )
        )
    if p["room"] != room:
        for x, z, w, d, y0, y1 in p["posts"] + p["beams"]:
            o.append(box("shell", x + w / 2, z + d / 2, w, d, y0, y1, "taupe"))
        o += [box("shell", *r, "taupe") for r in rails(p)]
        o += [box("shell", x, z, 1.5, 1.5, 3, 30, "taupe") for x, z in balusters(p)]
        for end in p["ends"]:
            o += end_wall(end, "taupe")
    return o


def decked(p, room):
    """An open deck: its boards, and for rooms other than itself the rail round it and the eaves over it, which its own model draws."""
    o = [plate("shell", points, -6, -0.05, "decking") for points in p["parts"]]
    if p["room"] != room:
        o += [
            plate("shell", points, y0, y1, "railing") for points, y0, y1 in p["rails"]
        ]
        o += [plate("shell", points, y0, y1, "taupe") for points, y0, y1 in p["eaves"]]
        for size, foot, stand in ((1.5, -4, "balusters"), (3.5, -10, "posts")):
            o += [
                box("shell", x, z, size, size, foot, 37.3, "railing", rot=turn)
                for x, z, turn in p[stand]
            ]
    return o


def without(r, hole):
    """What is left of a rectangle, as rectangles, once another is cut out of it."""
    x, z, w, d = r
    a, b = max(x, hole[0]), min(x + w, hole[0] + hole[2])
    c, e = max(z, hole[1]), min(z + d, hole[1] + hole[3])
    if a >= b or c >= e:
        return [r]
    parts = (
        [x, z, a - x, d],
        [b, z, x + w - b, d],
        [a, z, b - a, c - z],
        [a, e, b - a, z + d - e],
    )
    return [p for p in parts if p[2] > 0.01 and p[3] > 0.01]


def gabled(floor, s):
    """Whether a slab lies under one of its floor's gables. A gable may cover only part of a room."""
    x, z, w, d = s["rect"]
    return any(
        g["room"] == s["room"]
        and abs(x + w / 2 - g["rect"][0] - g["rect"][2] / 2) < g["rect"][2] / 2
        and abs(z + d / 2 - g["rect"][1] - g["rect"][3] / 2) < g["rect"][3] / 2
        for g in floor.get("gables", [])
    )


def build(room):
    """Returns the data of the floor `room` is on and the whole house as slabs, set so that floor is at zero."""
    house = json.load(open("dist/house.json"))
    basement, main, second = [
        next(f for f in house["floors"] if f["id"] == i)
        for i in ("basement", "main", "second")
    ]
    height = lambda r: house["rooms"][r].get("ceiling", FULL)
    own = next(f for f in house["floors"] if f["id"] == house["rooms"][room]["floor"])
    base = {"basement": DOWN, "main": 0, "second": UP}[own["id"]] - house["rooms"][
        room
    ].get("sunk", 0)
    # a floor lower than the rest of its storey, such as the garage's
    sunk = lambda r: house["rooms"][r].get("sunk", 0)
    shell = []

    def rect(r, y0, y1, mat):
        shell.append(
            box("shell", r[0] + r[2] / 2, r[1] + r[3] / 2, r[2], r[3], y0, y1, mat)
        )

    if own is basement:
        for w in basement["walls"]:
            rect(w, DOWN, -6, "wall")
        for w in basement["windows"]:
            rect(span(w), DOWN, DOWN + (w[4] if len(w) > 4 else SILL), "wall")
            rect(span(w), DOWN + w[5], -6, "wall")
        for d in basement["doors"]:
            rect(span(d), DOWN + HEAD, -6, "wall")
        for s in basement["slabs"]:
            if s.get("open"):
                continue
            x, z, w, d = s["rect"]
            rect([x - 3.5, z - 3.5, w + 7, d + 7], DOWN - 6, DOWN - 0.05, "floor")
        if room != "back_yard":
            shell.append(
                slope_outside([s for s in basement["slabs"] if s["room"] == "basement"])
            )
    for floor, y in ((main, 0), (second, UP)):
        for w in floor["walls"]:
            if y and w[1] == 179.8 and w[0] > 630 and w[0] < 900:
                continue
            if y and w[0] == 920.3:
                rect([w[0], 179.8, w[2], 65.2], y, y + UP, "wall")
                rect([w[0], 307, w[2], w[1] + w[3] - 307], y, y + UP, "wall")
                rect([w[0], 245, w[2], 62], y, 120, "wall")
                shell.append(
                    slope(
                        w[0],
                        w[0] + w[2],
                        245,
                        307,
                        lambda z: 138 + (z - 245) * 0.645,
                        60,
                        "wall",
                    )
                )
                continue
            rect(w, y or -max(map(sunk, house["rooms"])) - 3, y + UP, "wall")
        for w in floor["windows"]:
            if y and w[1] == 182.8 and w[0] > 700:
                continue
            rect(
                span(w),
                y or -max(map(sunk, house["rooms"])) - 3,
                y + (w[4] if len(w) > 4 else SILL),
                "wall",
            )
            head = w[5] if len(w) > 5 else HEAD
            if head < FULL:
                rect(span(w), y + head, y + UP, "wall")
        for d in floor["doors"]:
            rect(
                span(d),
                # a way out is shut, unless it says how high its glass reaches
                y + d[4]
                if len(d) > 4
                else y
                if d[1] > 700
                # the garage and the drive in front of it model the door, which can stand open
                or (
                    d[0] == d[2] and d[0] < 360 and room not in ("garage", "front_yard")
                )
                else y + HEAD,
                y + UP,
                "wall",
            )
        for g in floor.get("gables", []):
            shell += gable(g, y)
        for w in floor.get("wells", []):
            shell += well(w)

    for p in main.get("porches", []):
        shell.extend(screened(p, room))
    for p in main.get("decks", []):
        shell.extend(decked(p, room))
    decks = {p["room"] for p in main.get("decks", [])}
    roofed = {p["room"] for p in main.get("porches", [])}

    def grown(r):
        """A room's rectangle reaching under its walls, but not out the far side into a gabled room."""
        x0, z0, x1, z1 = r[0] - 3.5, r[1] - 3.5, r[0] + r[2] + 3.5, r[1] + r[3] + 3.5
        for a, b, w, d in (g["rect"] for g in main.get("gables", [])):
            if x0 < a + w and x1 > a and z0 < b + d and z1 > b:
                if z0 < b < z1:
                    z1 = b
                elif x0 < a < x1:
                    x1 = a
        return [x0, z0, x1 - x0, z1 - z0]

    for s in main["slabs"]:
        if s.get("open") or s["room"] in decks:
            continue
        r = grown(s["rect"])
        low = sunk(s["room"])
        rect(r, -6 - low, -0.05 - low, "floor")
        if not gabled(main, s) and s["room"] not in roofed | {
            "covered_deck",
            "living_room",
            "foyer",
            "main_bedroom",
        }:
            # a little short of the floors, so none reaches through a thin wall into the well by the stairs
            x, z, w, d = r
            lids = [[x + 1.6, z + 1.6, w - 3.2, d - 3.2]]
            for hole in main.get("wells", []):
                lids = [p for lid in lids for p in without(lid, hole["rect"])]
            for lid in lids:
                rect(lid, height(s["room"]), UP, "ceiling")
    for s in second["slabs"]:
        if (
            s["room"] == "landing"
        ):  # over the foyer, which has no ceiling of its own above
            # it also reaches over a corner of the garage, whose ceiling is a little higher
            rect(
                s["rect"],
                FULL + (0.5 if room == "garage" else -0.5),
                UP - 0.05,
                "floor",
            )
        if height(s["room"]) != FULL and not gabled(second, s):
            x, z, w, d = s["rect"]
            rect(
                (x - 3.5, z - 3.5, w + 7, d + 7),
                UP + height(s["room"]),
                2 * UP,
                "ceiling",
            )
    # outside, the roof stops at the walls it is seen from
    roof = (
        [[351, 180, 263, 580], [614, 376, 312, 332]]
        if room == "front_yard"
        else [[340, 175, 286, 620], [626, 376, 314, 419]]
    )
    for shaft in second.get("shafts", []):
        roof = [p for r in roof for p in without(r, shaft["rect"])]
        for points, z0, z1 in shaft["walls"]:
            shell.append(prism([(x, y + UP) for x, y in points], z0, z1, "wall"))
    for r in roof:
        rect(r, 2 * UP, 2 * UP + 6, "ceiling")
    edges = [626, *(v for s in SKYLIGHTS for v in s[:2]), 928]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        for z0, z1 in [(182, 222), (250, 320)] if i % 2 else [(182, 320)]:
            shell.append(slope(a, b, z0, z1, vault, 7, "ceiling"))
    rect([626, 320, 302, 58], 204, 211, "ceiling")
    # the front yard brings its own ground, and the land past it falls away
    if own is not basement:
        y = -140 if room == "front_yard" else -45
        shell.append(box("shell", 640, 450, 9000, 9000, y, y + 5, "ground"))
    rect([574, 351, 107, 73], 96, UP, "ceiling")
    rect([602, 313, 12, 38], 96, UP, "ceiling")
    # The tray's outer shell reaches 13 inches above the floor under Yanie's shelves.
    if room != "yanie_office":
        shell.append(tray((353, 602, 183, 351), TRAYS))
        rect([350, 182, 256, 172], TRAY_TOP + 0.5, TRAY_TOP + 6, "ceiling")
    for o in shell:
        o.data.transform(Matrix.Translation((0, 0, -base * IN)))
    return own, shell
