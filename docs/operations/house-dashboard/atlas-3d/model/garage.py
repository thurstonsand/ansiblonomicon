"""The garage, from Thurston's scan and photos. Its floor is 9.4 inches below the house's, and heights here are measured up from it.

The cars, the overhead door and the charger's cable come and go, so they are not part of the room itself: `moves` returns each on its own, and room.py bakes the room without the cars, then what each of them takes away from its light. See "Rooms with things that move" in MODELING.md."""

import math
import random

from breakfast_nook import rounded, shutter, spin
import cars
import furniture as F
from foyer import casing, switches
from kit import *
from laundry import hung, skin
import lights as L

SUNK = 9.4
TALL = 105.8
SOUTH, NORTH, WEST, EAST = 355.8, 608.1, 499.5, 755.5
ROOM = [[SOUTH, WEST, NORTH - SOUTH, EAST - WEST]]
WAY_OUT = [350.6, 531, 5.2, 191]
INDOORS = [608.1, 659.5, 3.2, 33]
WINDOWS = ([372, EAST, 38, 4], [552.6, EAST, 38.4, 4])
HEAD, SILL, TOP = 86, 20, 90
OPENINGS = [
    (WAY_OUT, 0, HEAD),
    (INDOORS, SUNK, 80 + SUNK),
    *((w, SILL, TOP) for w in WINDOWS),
]
FLOORS = [[SOUTH, WEST, NORTH - SOUTH, EAST - WEST, "epoxy"], [*WAY_OUT, "epoxy"]]
# the overhead door goes down with the wall it stands in
EDGES = [361, 607.6, 500, 755]
ROOF = [TALL - SUNK, TALL - SUNK, 0, 0]
CANVAS = None
CROWN = 0
OPEN_BACKS = 2
FAR, FAR_TRIANGLES = 768, 9000
FAR_MOVES = {
    "beetle": 10000,
    "tesla": 12000,
    "door3": 700,
    "cable_away": 900,
    "cable_across": 700,
}

PALETTE.update(
    {
        "wall": ((0.76, 0.72, 0.65), 0.9),
        "epoxy": ((0.40, 0.40, 0.39), 0.35),
        "door steel": ((0.74, 0.735, 0.71), 0.5),
        "galvanized": ((0.40, 0.41, 0.41), 0.4),
        "aluminum": ((0.50, 0.51, 0.52), 0.35),
        "black steel": ((0.022, 0.022, 0.024), 0.5),
        "liftmaster red": ((0.16, 0.010, 0.016), 0.4),
        "lens cover": ((0.72, 0.72, 0.68), 0.5),
        "print": ((0.82, 0.82, 0.80), 0.6),
        "ply": ((0.62, 0.43, 0.22), 0.8),
        "terminal": ((0.03, 0.26, 0.09), 0.5),
        "red wire": ((0.42, 0.03, 0.02), 0.6),
        "ribbon": ((0.33, 0.33, 0.32), 0.7),
        "oled": ((0.02, 0.05, 0.08), 0.2),
        "charger silver": ((0.60, 0.60, 0.59), 0.3),
        "cable": ((0.016, 0.016, 0.017), 0.6),
        "resin": ((0.020, 0.020, 0.021), 0.7),
        "helmet mint": ((0.36, 0.52, 0.45), 0.4),
        "kenmore": ((0.80, 0.80, 0.79), 0.4),
        "stainless": ((0.33, 0.325, 0.315), 0.3),
        "tan bin": ((0.40, 0.235, 0.095), 0.6),
        "brown lid": ((0.045, 0.034, 0.030), 0.6),
        "dark bin": ((0.036, 0.040, 0.046), 0.6),
        "green lid": ((0.018, 0.17, 0.075), 0.6),
        "bin label": ((0.70, 0.70, 0.68), 0.6),
        "ubbi": ((0.80, 0.79, 0.77), 0.4),
        "lime": ((0.50, 0.56, 0.02), 0.5),
        "ladder label": ((0.03, 0.03, 0.03), 0.6),
        "safety yellow": ((0.70, 0.40, 0.02), 0.5),
        "dahon green": ((0.012, 0.045, 0.036), 0.3),
        "step wood": ((0.74, 0.72, 0.67), 0.6),
        "coir": ((0.27, 0.17, 0.09), 1),
        "bulb": ((0.82, 0.82, 0.80), 0.3),
        "lantern black": ((0.030, 0.026, 0.022), 0.5),
        "strip": ((0.80, 0.80, 0.78), 0.5),
    }
)


def words(text, size, mat, place):
    """Flat lettering `size` inches tall. `place` puts (right, up) inches from its middle into the world."""
    c = bpy.data.curves.new("words", "FONT")
    c.body, c.size, c.align_x, c.align_y = text, size, "CENTER", "CENTER"
    c.resolution_u = 2
    o = bpy.data.objects.new("words", c)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o)
    bpy.data.objects.remove(o)
    for v in me.vertices:
        v.co = place(v.co.x, v.co.y)
    o = bpy.data.objects.new("words", me)
    bpy.context.collection.objects.link(o)
    me.materials.clear()
    me.materials.append(material(mat))
    for p in me.polygons:
        p.material_index = 0
    return o


def moved(objects, m):
    for o in objects:
        o.data.transform(m)
    return objects


# ---- the shell
def structure():
    lid = lambda x0, x1, y: quad(
        "ceiling",
        [(x0, WEST, y), (x1, WEST, y), (x1, EAST, y), (x0, EAST, y)],
        (0, 0, -1),
        "vault",
    )
    o = [lid(SOUTH, NORTH, TALL - 0.1)]
    # the beam across the middle, which only someone standing under it sees
    for a, b, n in (
        ((474, 97.6), (484, 97.6), (0, 0, -1)),
        ((474, 97.6), (474, TALL), (-1, 0, 0)),
        ((484, 97.6), (484, TALL), (1, 0, 0)),
    ):
        o.append(
            quad(
                "beam",
                [
                    (a[0], WEST, a[1]),
                    (b[0], WEST, b[1]),
                    (b[0], EAST, b[1]),
                    (a[0], EAST, a[1]),
                ],
                n,
                "vault",
            )
        )
    # the wall over the overhead door, seen from outside, and the trim round it
    o += hung(
        "south",
        [
            box("header", 353.4, 626.5, 4.6, 192, HEAD + 0.2, TALL, "wall"),
            *(box("stop", 352.4, z, 2.6, 2, 0.4, HEAD, "trim") for z in (532, 721)),
            box("stop", 352.4, 626.5, 2.6, 189, HEAD - 2, HEAD, "trim"),
        ],
    )
    for x, _, w, _ in WINDOWS:
        z = EAST
        # nothing else in the house goes down with the east wall unless it says so
        sash = [
            box("sash", x + a, z + 3.2, 1.6, 1.2, SILL, TOP, "trim")
            for a in (0.8, w / 2, w - 0.8)
        ]
        sash += [
            box("sash", x + w / 2, z + 3.2, w, 1.2, y - 0.8, y + 0.8, "trim")
            for y in (SILL + 0.8, 55, TOP - 0.8)
        ]
        sash += shutter(x + 0.8, x + w / 2 - 0.2, SILL + 0.8, TOP - 0.8, z - 0.2, 0)
        sash += shutter(x + w / 2 + 0.2, x + w - 0.8, SILL + 0.8, TOP - 0.8, z - 0.2, 1)
        for a in (-1.7, w + 1.7):
            sash.append(
                box("casing", x + a, z - 0.5, 3.4, 1, SILL - 0.5, TOP + 3.4, "trim")
            )
        sash.append(box("casing", x + w / 2, z - 0.5, w, 1, TOP, TOP + 3.4, "trim"))
        sash.append(
            box("stool", x + w / 2, z - 1, w + 8.4, 2.2, SILL - 1.3, SILL - 0.2, "trim")
        )
        sash.append(
            box("apron", x + w / 2, z - 0.4, w + 6, 0.8, SILL - 4.4, SILL - 1.3, "trim")
        )
        o += hung("east", sash)
    # the door to the house, shut
    door = moved(
        casing("z", 659.5, 692.5, NORTH, -1, 80) + F.six_panel(610, 660, 32, 79.8, 90),
        Matrix.Translation((0, 0, SUNK * IN)),
    )
    door.append(box("riser", NORTH + 0.2, 676, 0.6, 33, 0.3, SUNK, "trim"))
    door.append(box("threshold", NORTH, 676, 3.4, 33, SUNK, SUNK + 0.8, "aluminum"))
    o += hung("north", door)
    o += [
        box("step", 602.4, 676, 10.8, 38, 0.3, 4.8, "step wood", 0.5),
        plate("mat", oblong(584.6, 676, 23, 34, 0.6, 2), 0.3, 0.85, "coir"),
        words("welcome", 6.2, "black steel", lambda a, b: at(584.6 + b, 676 + a, 0.92)),
    ]
    o += hung(
        "west",
        [
            # the access panel and the outlet under the charger
            box("panel", 375, WEST + 0.35, 14, 0.7, 7, 24, "trim"),
            box("panel", 375, WEST + 0.75, 10.4, 0.5, 8.8, 22.2, "trim"),
            box("outlet", 378, WEST + 0.2, 2.8, 0.4, 27.4, 32, "white"),
            *(
                box("socket", 378, WEST + 0.45, 1.3, 0.3, y, y + 1.3, "trim")
                for y in (28.1, 30)
            ),
        ],
    )
    o += hung("north", [box("outlet", NORTH - 0.2, 594, 0.4, 2.8, 16, 20.6, "white")])
    o += hung("south", switches("z", 735, SOUTH, 1, 46, 2))
    return o


# ---- the overhead door: four sections that roll up a track and over the cars
SEAMS = (0.4, 22, 43.5, 65, HEAD + 0.8)
FACE, TURN, BEND, LIFT = (
    357.2,
    87,
    9.5,
    83,
)  # the plane the sections stand in, where the track starts to turn, how sharply, and how far they travel
PANES = ((537, 572), (582, 618), (634, 670), (681, 715))
RAIL = 100.2


def track(s):
    """Where along x and up a point of the door is, once it has travelled s inches along the track from the floor."""
    if s <= TURN:
        return FACE, s
    a = (s - TURN) / BEND
    if a < math.pi / 2:
        return FACE + BEND * (1 - math.cos(a)), TURN + BEND * math.sin(a)
    return FACE + BEND + s - TURN - BEND * math.pi / 2, TURN + BEND


def carried(i, ajar):
    """The turn and shift that take section i from shut to `ajar`, 0 to 1. garage.js does the same."""
    a, b = (track(SEAMS[k] + LIFT * ajar) for k in (i, i + 1))
    lean = math.atan2(b[0] - a[0], b[1] - a[1])
    return (
        Matrix.Translation(at(a[0], 0, a[1]))
        @ Matrix.Rotation(lean, 4, "Y")
        @ Matrix.Translation(-at(FACE, 0, SEAMS[i]))
    )


BRACKET = 79.5  # where on the door the opener's arm holds it
ARM = 21


def reach(ajar):
    """The bracket's place and the trolley's along the rail."""
    p = carried(3, ajar) @ at(FACE + 1.6, 0, BRACKET)
    x, y = p.x / IN, p.z / IN
    return x, y, x + math.sqrt(ARM**2 - (RAIL - 1.4 - y) ** 2)


def section(i):
    lo, hi = SEAMS[i] + 0.06, SEAMS[i + 1] - 0.06
    z0, z1 = 529.4, 723.6
    o = []

    def slab_(a, b, p, q):
        """Pressed steel: shallow grooves run its length, a little over five inches apart."""
        n = max(1, round((q - p) / 5.35))
        line = [p]
        for k in range(1, n):
            y = p + (q - p) * k / n
            line += [y - 0.3, y, y + 0.3]
        line.append(q)
        for side, face in ((-1, FACE - 1.6), (1, FACE)):
            bm = bmesh.new()
            rows = [
                [
                    bm.verts.new(at(face - side * (0.22 if k % 3 == 2 else 0), z, y))
                    for z in (a, b)
                ]
                for k, y in enumerate(line)
            ]
            for r, s in zip(rows, rows[1:]):
                f = bm.faces.new((r[0], r[1], s[1], s[0]))
                f.normal_update()
                if f.normal.x * side < 0:
                    f.normal_flip()
            me = bpy.data.meshes.new("door")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(material("door steel"))
            piece = bpy.data.objects.new("door", me)
            bpy.context.collection.objects.link(piece)
            o.append(piece)
        for y, n in ((p, -1), (q, 1)):
            o.append(
                quad(
                    "door",
                    [
                        (FACE - 1.6, a, y),
                        (FACE, a, y),
                        (FACE, b, y),
                        (FACE - 1.6, b, y),
                    ],
                    (0, 0, n),
                    "door steel",
                )
            )
        for z, n in ((a, -1), (b, 1)):
            o.append(
                quad(
                    "door",
                    [
                        (FACE - 1.6, z, p),
                        (FACE, z, p),
                        (FACE, z, q),
                        (FACE - 1.6, z, q),
                    ],
                    (0, n, 0),
                    "door steel",
                )
            )

    if i < 3:
        slab_(z0, z1, lo, hi)
    else:
        foot, head = 70.4, 81
        slab_(z0, z1, lo, foot)
        slab_(z0, z1, head, hi)
        for a, b in zip((z0, *(q for _, q in PANES)), (*(p for p, _ in PANES), z1)):
            slab_(a, b, foot, head)
        for a, b in PANES:
            for x in (FACE + 0.3, FACE - 1.9):
                o += [
                    box(
                        "frame",
                        x,
                        (a + b) / 2,
                        0.7,
                        b - a + 2.4,
                        y - 0.7,
                        y + 0.7,
                        "door steel",
                    )
                    for y in (foot, head)
                ]
                o += [
                    box("frame", x, z, 0.7, 1.4, foot, head, "door steel")
                    for z in (a - 0.5, b + 0.5)
                ]
            for z in (a + (b - a) * k / 4 for k in (1, 2, 3)):
                o.append(
                    box("muntin", FACE - 0.6, z, 0.7, 0.8, foot, head, "door steel")
                )
            # what is left over the arch across all four panes
            rise = lambda t: head - 0.7 - 3.6 * (2 * t - 1) ** 2
            bm = bmesh.new()
            for x, n in ((FACE - 0.3, 1), (FACE - 0.9, -1)):
                ring = [
                    bm.verts.new(at(x, a + (b - a) * k / 14, rise(k / 14)))
                    for k in range(15)
                ]
                ends = [
                    bm.verts.new(at(x, a + (b - a) * k / 14, head)) for k in range(15)
                ]
                for k in range(14):
                    f = bm.faces.new((ring[k], ring[k + 1], ends[k + 1], ends[k]))
                    f.normal_update()
                    if f.normal.x * n < 0:
                        f.normal_flip()
            me = bpy.data.meshes.new("arch")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(material("door steel"))
            piece = bpy.data.objects.new("arch", me)
            bpy.context.collection.objects.link(piece)
            o.append(piece)
    # a steel strut across the back, a hinge at each seam and a roller at each edge
    y = (14.5, 36, 58, 84.6)[i]
    o += [
        box("strut", FACE + 0.9, 626.5, 1.8, 193, y - 0.15, y + 0.15, "galvanized"),
        box("strut", FACE + 1.7, 626.5, 0.2, 193, y - 1.3, y + 1.3, "galvanized"),
    ]
    if i:
        for z in (531.4, 577, 626.5, 676, 721.6):
            o.append(
                box("hinge", FACE + 0.35, z, 0.6, 2.6, lo + 0.2, lo + 3, "galvanized")
            )
    for z, way in ((530, -1), (723, 1)):
        o.append(
            strut(
                "axle",
                (FACE + 1.5, z - way * 2, lo + 1.5),
                (FACE + 1.5, z + way * 2.6, lo + 1.5),
                0.25,
                0.25,
                "galvanized",
                6,
            )
        )
        o.append(
            strut(
                "roller",
                (FACE + 1.5, z + way * 2.2, lo + 1.5),
                (FACE + 1.5, z + way * 3, lo + 1.5),
                0.9,
                0.9,
                "black steel",
                12,
            )
        )
    if i == 0:
        o.append(box("seal", FACE - 0.8, 626.5, 1.5, 194, 0.25, 0.6, "black steel"))
        o.append(box("handle", FACE + 0.6, 626.5, 1, 5, 6, 7, "galvanized"))
    if i == 3:
        # the plate the opener's arm bolts to
        o += [
            box("plate", FACE + 0.5, 626.5, 0.9, 3.4, 66, 85.5, "door steel"),
            box(
                "plate",
                FACE + 1.4,
                626.5,
                1.4,
                2,
                BRACKET - 1.2,
                BRACKET + 1.2,
                "galvanized",
            ),
        ]
    return o


def arm():
    x, y, far = reach(0)
    top = RAIL - 1.4
    return [
        strut("arm", (x, 626, y), (far, 626, top), 0.55, 0.55, "black steel", 4),
        strut("pin", (x, 624.8, y), (x, 628, y), 0.3, 0.3, "galvanized", 6),
    ], [
        box("trolley", far, 626, 5.4, 2.6, RAIL - 1.7, RAIL + 1.5, "black steel", 0.5),
        # the red release handle hangs from it
        strut(
            "cord",
            (far + 1.6, 626, RAIL - 1.6),
            (far + 1.6, 626, RAIL - 14),
            0.08,
            0.08,
            "red wire",
            4,
        ),
        box("handle", far + 1.6, 626, 0.8, 4, RAIL - 15, RAIL - 14, "red wire"),
    ]


def tracks():
    o = []
    for z, way in ((526.2, 1), (726.8, -1)):
        run = (
            [(FACE + 1.5, 2)]
            + [(FACE + 1.5, TURN)]
            + [
                (FACE + 1.5 + BEND * (1 - math.cos(a)), TURN + BEND * math.sin(a))
                for a in (math.pi / 2 * k / 8 for k in range(1, 9))
            ]
            + [(470, TURN + BEND)]
        )
        bm = bmesh.new()
        shape = (
            (-1, 0),
            (-1, 1.7),
            (1, 1.7),
            (1, 0),
        )  # across the track, and out toward the opening
        rows = []
        for (x, y), (nx, ny) in zip(run, across(run)):
            rows.append(
                [
                    bm.verts.new(at(x + nx * u, z + way * v, y + ny * u))
                    for u, v in shape
                ]
            )
        for r, s in zip(rows, rows[1:]):
            for k in range(3):
                bm.faces.new((r[k], r[k + 1], s[k + 1], s[k]))
        o.append(finish(bm, "track", "galvanized"))
        o += hung(
            "south",
            [
                box("angle", SOUTH + 0.8, z - way * 1.6, 1.4, 0.4, 2, 96, "galvanized"),
                *(
                    box("clip", SOUTH + 1.2, z, 2, 1.8, y, y + 1.6, "galvanized")
                    for y in (18, 42, 66)
                ),
            ],
        )
        for x in (418, 466):
            o += [
                box(
                    "hanger",
                    x,
                    z - way * 0.6,
                    1.3,
                    0.3,
                    TURN + BEND - 1,
                    TALL,
                    "galvanized",
                )
            ]
        o.append(
            box(
                "angle",
                440,
                z - way * 0.5,
                60,
                0.3,
                TURN + BEND + 0.8,
                TURN + BEND + 2.6,
                "galvanized",
            )
        )
        o.append(
            box(
                "bumper",
                470,
                z + way * 0.6,
                0.4,
                3,
                TURN + BEND - 2,
                TURN + BEND + 2,
                "galvanized",
            )
        )
        o.append(
            strut(
                "drum",
                (FACE + 2.6, z - way * 2.4, 102.4),
                (FACE + 2.6, z + way * 1.2, 102.4),
                2.1,
                2.1,
                "galvanized",
                18,
            )
        )
        o.append(
            box("bearing", FACE + 1.6, z - way * 3, 4.8, 0.3, 99.4, 105, "galvanized")
        )
        o.append(
            strut(
                "lift cable",
                (FACE + 0.4, z - way * 1.2, 101),
                (FACE + 0.4, z - way * 0.8, 3),
                0.09,
                0.09,
                "galvanized",
                4,
            )
        )
    o.append(
        strut(
            "shaft",
            (FACE + 2.6, 522, 102.4),
            (FACE + 2.6, 731, 102.4),
            0.55,
            0.55,
            "galvanized",
            10,
        )
    )
    o.append(
        strut(
            "spring",
            (FACE + 2.6, 592, 102.4),
            (FACE + 2.6, 661, 102.4),
            1.5,
            1.5,
            "black steel",
            14,
        )
    )
    o.append(box("anchor", FACE + 1, 626.5, 2.6, 5, 98.6, TALL, "galvanized"))
    return o


# ---- the opener and the other bulbs
OPENER = (470, 626)


def opener():
    e, (x, z) = "light.garage_door_light", OPENER
    lo, hi = 91.4, 98.4
    keep = [
        box("body", x, z, 17, 9.6, lo, hi, "liftmaster red", 0.7, 3),
        words("LiftMaster", 1.15, "print", lambda a, b: at(x - 8.62, z - a, 96.2 + b)),
        box("name", x - 8.52, z, 0.12, 7.8, 95.3, 97.1, "black steel"),
        box(
            "rail",
            (FACE + 3 + x) / 2,
            z,
            x - FACE - 3,
            1.1,
            RAIL - 1.2,
            RAIL + 1.2,
            "black steel",
        ),
        box(
            "chain",
            (FACE + 3 + x) / 2,
            z,
            x - FACE - 8,
            1.7,
            RAIL + 0.1,
            RAIL + 0.5,
            "black steel",
        ),
        box("rail end", FACE + 2.4, z, 3, 3, RAIL - 1.6, RAIL + 1.6, "galvanized"),
        # perforated angle: one across the ceiling, two legs down
        box("angle", x + 3, z, 1.5, 34, TALL - 1.8, TALL - 0.2, "galvanized"),
        *(
            box("leg", x + 3, z + s * 8, 1.5, 0.3, hi - 1, TALL - 1, "galvanized")
            for s in (-1, 1)
        ),
        box("stay", x + 3, z, 1.5, 16.4, hi, hi + 0.4, "galvanized"),
    ]
    lenses = []
    for s in (-1, 1):
        # each lens swells out from the red body to a blunt end
        rings = []
        for t, k in (
            (4.8, 1),
            (7.5, 1),
            (10, 0.95),
            (12.4, 0.82),
            (13.8, 0.6),
            (14.3, 0.3),
        ):
            w, h = 7.6 * k, (hi - lo) / 2 * (0.94 * k)
            m = (lo + hi) / 2
            rings.append(
                [
                    (x + w * a, z + s * t, m + h * b)
                    for a, b in oblong(0, 0, 2, 2, 0.55, 3)
                ]
            )
        lenses.append(skin("glow:" + e, rings, "lens cover", foot=False, sharp=60))
        bulb = L.emitter(
            "POINT",
            {"entity": e, "x": x, "y": z + s * 9.4},
            (lo + hi) / 2,
            shadow_soft_size=2.4 * IN,
            energy=L.WATTS,
        )
        L.lamps.setdefault(e, []).append(bulb)
    return keep, lenses


def bulbs():
    """Two bare bulbs and two lanterns by the house door. Home Assistant has none of them, so none of them lights."""
    o, glass = [], []
    for x, z in ((452, 585), (452, 668)):
        o.append(
            lathe(
                "holder",
                x,
                z,
                [
                    (2.3, TALL),
                    (2.2, TALL - 0.9),
                    (1.5, TALL - 1.7),
                    (0.9, TALL - 2),
                    (0.85, TALL - 2.8),
                ],
                "white",
                20,
            )
        )
        o.append(
            lathe(
                "bulb",
                x,
                z,
                [
                    (0.6, TALL - 2.6),
                    (0.75, TALL - 3.3),
                    (1.25, TALL - 4.5),
                    (1.3, TALL - 5.1),
                    (0.9, TALL - 5.9),
                    (0.05, TALL - 6.25),
                ],
                "bulb",
                16,
            )
        )
    for x, z in ((548, 585), (548, 671)):
        top, foot = TALL - 0.1, TALL - 6.6
        o += [
            box("pan", x, z, 10.4, 10.4, top - 1, top, "lantern black"),
            box("cap", x, z, 6.6, 6.6, foot - 0.4, foot, "lantern black"),
        ]
        o.append(
            lathe(
                "bulb",
                x,
                z,
                [
                    (0.55, top - 1),
                    (0.6, top - 1.6),
                    (1.2, top - 3),
                    (1.1, top - 3.9),
                    (0.05, top - 4.4),
                ],
                "bulb",
                12,
            )
        )
        for i, (a, b) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
            o.append(
                strut(
                    "rib",
                    (x + 5 * a, z + 5 * b, top - 1),
                    (x + 3.1 * a, z + 3.1 * b, foot),
                    0.35,
                    0.35,
                    "lantern black",
                    4,
                )
            )
            c, d = ((1, -1), (-1, -1), (-1, 1), (1, 1))[i]
            o.append(
                strut(
                    "rib",
                    (x + 5 * a, z + 5 * b, top - 1.2),
                    (x + 5 * c, z + 5 * d, top - 1.2),
                    0.35,
                    0.35,
                    "lantern black",
                    4,
                )
            )
            glass.append(
                quad(
                    "glass:lantern",
                    [
                        (x + 5 * a, z + 5 * b, top - 1),
                        (x + 5 * c, z + 5 * d, top - 1),
                        (x + 3.1 * c, z + 3.1 * d, foot),
                        (x + 3.1 * a, z + 3.1 * b, foot),
                    ],
                    (a + c, b + d, -0.4),
                    "pane",
                )
            )
    return o, glass


# ---- on the walls
def sprinkler():
    """The OpenSprinkler and its sensor expander on their plywood, as they hang: expander left, controller right."""
    f = SOUTH + 0.15
    out = lambda d: f + d
    on = lambda n, z, y0, y1, w, d0, d1, m, r=0: box(
        n, out((d0 + d1) / 2), z, d1 - d0, w, y0, y1, m, r
    )
    say = lambda text, size, z, y, d: words(
        text, size, "black steel", lambda a, b: at(out(d), z - a, y + b)
    )
    o = [
        on("board", 743.5, 56, 64, 13.6, 0, 0.6, "ply"),
        on("expander", 747.2, 59.4, 62.3, 3.1, 0.6, 1.7, "white"),
        say("OpenSprinkler", 0.24, 747.2, 61.1, 1.74),
        say("Sensor Expander", 0.24, 747.2, 60.7, 1.74),
        on("plug", 747.2, 59, 59.5, 1, 0.8, 1.3, "black steel"),
        on("controller", 740.2, 59.2, 62.8, 5, 0.6, 1.9, "white"),
        on("screen", 740.4, 61, 62.3, 1.6, 1.9, 1.96, "oled"),
        say("12:47", 0.42, 740.4, 61.65, 1.99),
        say("OpenSprinkler", 0.3, 739.8, 60.2, 1.94),
        on("terminals", 740, 58.7, 59.3, 3.4, 0.7, 1.6, "terminal"),
        on("clip", 737.4, 56.3, 57, 0.6, 0.6, 1, "white"),
    ]
    for i in range(8):  # vents along the expander's edges
        o.append(
            on("vent", 745.95 + i * 0.36, 61.9, 62.15, 0.14, 1.7, 1.73, "black steel")
        )
    for a in (737.4, 749.6):
        for y in (56.6, 63.4):
            o.append(on("screw", a, y - 0.15, y + 0.15, 0.3, 0.6, 0.7, "galvanized"))
    wire = lambda pts, r, m: tube(
        "wire", rounded([(out(d), z, y) for z, y, d in pts], 0.8, 3), r, m, 5
    )
    o += wire(
        [
            (747.2, 59.1, 1),
            (747.2, 57.6, 1.2),
            (745.6, 57, 1),
            (744, 57.2, 1),
            (743.2, 60.2, 1.1),
            (742.4, 61.4, 1.3),
        ],
        0.17,
        "ribbon",
    )
    o += wire(
        [
            (742.3, 60.4, 1.2),
            (743.6, 59, 1.1),
            (743.4, 56.8, 0.9),
            (740, 56.6, 0.9),
            (737.4, 56.6, 0.9),
            (734, 55.6, 0.4),
            (729, 54, 0.4),
        ],
        0.13,
        "cable",
    )
    rng = random.Random(4)
    for i in range(7):
        z = 741.4 - i * 0.42
        o += wire(
            [
                (z, 58.8, 1.2),
                (z + rng.uniform(-0.3, 0.3), 57.9, 1.7),
                (740 + rng.uniform(-1.4, 1.4), 57.1 + rng.uniform(-0.3, 0.3), 1.5),
                (739.6 + rng.uniform(-1, 1.6), 58 + rng.uniform(-0.3, 0.3), 1.1),
            ],
            0.075,
            "red wire" if i % 3 else "print",
        )
    return hung("south", o)


CHARGER = (361, 47.5)
PORT = (383.2, 539.2, 37.6)


def charger():
    """The second-generation Tesla Wall Connector: a silver face that narrows to its foot, on a white back."""
    x, y = CHARGER
    ring = lambda k, z, h=1: [
        (x + a * k * (1.0 + 0.16 * (b / 7.5)), z, y + b * h)
        for a, b in oblong(0, 0, 6.3, 15, 1.6, 5)
    ]
    body = [
        skin(
            "charger",
            [ring(0.93, WEST + 0.1), ring(0.96, WEST + 2.6)],
            "white",
            foot=False,
            head=False,
        ),
        skin(
            "charger",
            [
                ring(0.98, WEST + 2.6),
                ring(1, WEST + 3.3),
                ring(1, WEST + 4.2),
                ring(0.93, WEST + 4.9, 0.97),
                ring(0.8, WEST + 5.15, 0.92),
            ],
            "charger silver",
            foot=False,
        ),
        words(
            "T E S L A",
            0.62,
            "black steel",
            lambda a, b: at(x + a, WEST + 5.2, y + 3.4 + b),
        ),
        strut(
            "gland",
            (x, WEST + 2.2, y - 7),
            (x, WEST + 2.2, y - 9),
            0.7,
            0.55,
            "cable",
            12,
        ),
    ]
    return hung("west", body)


def coils(count, seed):
    """Loops of cable hung over the charger, each a little lower than the last."""
    x, y = CHARGER
    rng, path = random.Random(seed), [(x, WEST + 2.2, y - 9)]
    path.append((x + 0.6, WEST + 2, y - 12))
    for k in range(count):
        w, low = (
            6.2 + 0.5 * k + rng.uniform(-0.2, 0.3),
            15.5 + 1.9 * k + rng.uniform(-0.5, 0.5),
        )
        d = WEST + 1.1 + 0.55 * k
        for a in range(-70, 270, 20):
            t = math.radians(a)
            s, c = math.sin(t), math.cos(t)
            # over the top of the case it lies against the wall behind the face
            path.append((x + w * c, d, y + 0.5 + (7.9 * s if s > 0 else low * s)))
    return path


def handle(p, way, up):
    """The plug: a tapered black grip that points along `way`, its cable coming from below."""
    a, w, u = Vector(p), Vector(way).normalized(), Vector(up)
    spot = lambda d, h: tuple(a + w * d + u * h)
    return [
        strut("plug", spot(-0.2, 0), spot(-2.4, -0.2), 0.95, 1.05, "cable", 14),
        strut("plug", spot(-2.2, -0.2), spot(-6.4, -2.2), 1.0, 0.72, "cable", 14),
        strut(
            "collar",
            spot(-1.4, -0.1),
            spot(-1.8, -0.1),
            1.12,
            1.12,
            "charger silver",
            14,
        ),
    ], spot(-6.4, -2.2)


def cables():
    """The cable as it hangs when nothing is charging, and as it runs across the floor to the car."""
    x, y = CHARGER
    line = lambda path, bend=2.2: tube(
        "cable", rounded(path, bend, 3), 0.42, "cable", 8
    )[0]
    # hung up: every loop on the case, and the plug in the holster at its side
    path = coils(3, 3)
    plug, tail = handle((x + 6, WEST + 2.6, y - 1.6), (0, 0, 1), (0.2, 0, 0))
    away = [line([*path, (x + 5.6, WEST + 2.8, y - 14), tail])] + plug
    # plugged in: one loop left hanging, the rest along the floor and up to the port behind the rear wheel
    px, pz, _ = PORT
    plug, tail = handle(PORT, (0.12, 1, 0.16), (0, 0, 1))
    path = coils(1, 5)[:-4] + [
        (x - 2.6, WEST + 3, 18),
        (x - 1.4, WEST + 5, 5),
        (x + 0.5, WEST + 8, 1.05),
        (x + 6, WEST + 13, 1.0),
        (x + 14, WEST + 18, 1.0),
        (px + 1, WEST + 23, 1.05),
        (px + 2.4, pz - 11.5, 4),
        (px + 1, pz - 11.6, 16),
        (px - 0.2, pz - 10, 28),
        tail,
    ]
    return away, [line(path, 3.2)] + plug


# ---- along the walls
def shelving():
    """A five-shelf resin unit, 36 by 18 by 74, with the few tidy things from its photo."""
    x, z, w, d = 597, 530, 18, 36
    ys = (4, 21, 38.5, 56, 73)
    o = []
    for y in ys:
        o.append(box("shelf", x, z, w, d, y - 2, y - 0.6, "resin", 0.5))
        for k in range(12):  # slats, with the light coming through between them
            o.append(
                box(
                    "slat",
                    x,
                    z - d / 2 + 2.2 + k * 2.87,
                    w - 2.4,
                    2.2,
                    y - 0.7,
                    y,
                    "resin",
                )
            )
    for a in (-1, 1):
        for b in (-1, 1):
            o.append(
                box(
                    "post",
                    x + a * (w / 2 - 1.3),
                    z + b * (d / 2 - 1.3),
                    2.6,
                    2.6,
                    0.3,
                    72.4,
                    "resin",
                    0.5,
                )
            )
    # a mint bicycle helmet, brim to the room
    dome = [
        (5.0 * math.cos(t), 56.2 + 5.4 * math.sin(t))
        for t in (math.pi / 2 * k / 8 * 0.985 for k in range(9))
    ]
    helmet = lathe("helmet", 0, 0, [(4.6, 56.05), *dome], "helmet mint", 28)
    helmet.data.transform(
        Matrix.Translation(at(594.5, 519.5)) @ Matrix.Diagonal((1.22, 1, 1, 1))
    )
    o += [helmet, box("brim", 588.4, 519.5, 1.4, 7, 56.3, 57, "black steel", 0.5)]
    # IKEA's white box with its lid
    o += [
        box("bin", 595.6, 524.5, 13.6, 20.4, 38.6, 46.4, "white", 0.7, 3),
        box("lid", 595.6, 524.5, 14, 20.8, 46.5, 47.3, "white", 0.5),
        spin(
            "grip",
            (588.78, 524.5, 43.6),
            (-1, 0, 0),
            [(0.75, 0), (0.75, 0.06), (0.05, 0.06)],
            "black steel",
            16,
        ),
    ]
    # black rubber boots along the bottom
    for b in (536.2, 540.2):
        o += [
            skin(
                "boot",
                [
                    [
                        (595.4 + 2.1 * math.cos(t) * k, b + 1.75 * math.sin(t) * k, y)
                        for t in (math.tau * n / 14 for n in range(14))
                    ]
                    for y, k in ((5, 1), (10, 0.98), (15, 1.08), (17, 1.12))
                ],
                "black steel",
                head=False,
            ),
            plate(
                "sole",
                [
                    (593.4 - 2.4 * math.cos(t) * 2.2, b + 1.75 * math.sin(t))
                    for t in (math.tau * n / 18 for n in range(18))
                ],
                4.05,
                7.2,
                "black steel",
                0.9,
                3,
            ),
        ]
    for i, m in enumerate(("print", "print")):  # paper towels
        o.append(
            lathe(
                "roll",
                596.5,
                531.6 + 6.4 * i,
                [(0.9, 56), (2.7, 56.1), (2.7, 67), (0.9, 67.1)],
                m,
                20,
            )
        )
    return o


def freezer():
    """The Kenmore upright: one tall door, its handle on the left."""
    x0, x1, z0, z1 = 578, 606.4, 558, 585
    m, w = (z0 + z1) / 2, z1 - z0
    return [
        box(
            "cabinet",
            (x0 + 3.2 + x1) / 2,
            m,
            x1 - x0 - 3.2,
            w - 0.2,
            1.6,
            71.6,
            "kenmore",
            0.5,
        ),
        box("gasket", x0 + 2.95, m, 0.5, w - 1, 3.6, 70.8, "ribbon"),
        box("door", x0 + 1.35, m, 2.7, w, 3.2, 71.8, "kenmore", 0.8, 3),
        box("kick", x0 + 4, m, 0.6, w - 2, 0.6, 3, "ribbon"),
        box("hinge", x0 + 2.2, z1 - 1.6, 3.4, 2, 71.8, 72.5, "white"),
        tube(
            "handle",
            rounded(
                [
                    (x0, z0 + 2, 31),
                    (x0 - 1.8, z0 + 2, 31.6),
                    (x0 - 1.8, z0 + 2, 48.4),
                    (x0, z0 + 2, 49),
                ],
                1,
                4,
            ),
            0.55,
            "white",
            8,
        )[0],
        box("badge", x0 - 0.02, z1 - 4.2, 0.12, 2, 67.4, 69.4, "galvanized"),
        words(
            "Kenmore",
            0.42,
            "black steel",
            lambda a, b: at(x0 - 0.1, z1 - 4.2 + a, 68.3 + b),
        ),
        *(
            lathe("foot", x, z, [(0.9, 0.3), (0.9, 1.7)], "black steel", 10)
            for x in (x0 + 5, x1 - 2)
            for z in (z0 + 2, z1 - 2)
        ),
    ]


def step_can():
    """simplehuman's rectangular step can in brushed steel, its pedal toward the room."""
    x, z, d, w = 602, 711.2, 9.8, 14.8
    return [
        plate("can", oblong(x, z, d, w, 1.7, 5), 1.6, 23.2, "stainless"),
        plate("foot", oblong(x, z, d + 0.5, w + 0.5, 1.9, 5), 0.3, 1.8, "black steel"),
        plate("collar", oblong(x, z, d + 0.4, w + 0.4, 1.8, 5), 23.2, 24.6, "ribbon"),
        plate(
            "lid", oblong(x, z, d + 0.4, w + 0.4, 1.8, 5), 24.6, 26, "stainless", 0.5, 3
        ),
        box("hinge", x + d / 2 + 0.4, z, 1, w - 3, 22.6, 25.4, "black steel"),
        tube(
            "pedal",
            rounded(
                [
                    (x - d / 2, z - 5.6, 1.1),
                    (x - d / 2 - 2, z - 5.6, 1.1),
                    (x - d / 2 - 2, z + 5.6, 1.1),
                    (x - d / 2, z + 5.6, 1.1),
                ],
                1.2,
                4,
            ),
            0.45,
            "stainless",
            8,
        )[0],
    ]


def pail():
    """Ubbi's steel diaper pail: a straight can on a wider foot, a rubber-edged lid that slides, and its ring."""
    x, z = 367, 744
    return [
        lathe(
            "pail",
            x,
            z,
            [
                (5.0, 0.3),
                (5.1, 0.9),
                (4.9, 1.5),
                (4.45, 1.9),
                (4.3, 2.3),
                (4.3, 17.6),
                (4.75, 18),
                (4.85, 18.4),
                (4.85, 20.4),
                (4.6, 20.9),
                (3.9, 21.1),
                (0.05, 21.2),
            ],
            "ubbi",
            40,
        ),
        lathe("slot", x, z, [(3.1, 21.24), (3, 21.42), (0.05, 21.5)], "ubbi", 30),
        tube(
            "ring",
            [
                (x + 0.9 * math.cos(t) - 0.6, z + 0.15, 22.1 + 0.9 * math.sin(t))
                for t in (math.tau * k / 20 for k in range(21))
            ],
            0.27,
            "ubbi",
            7,
        )[0],
        words(
            "ubbi",
            0.8,
            "ribbon",
            lambda a, b: at(
                x - math.sin(a / 4.32) * 4.33, z - math.cos(a / 4.32) * 4.33, 15.6 + b
            ),
        ),
    ]


def ladder():
    """Gorilla's 22 foot multi-position ladder, folded and leaning: two frames of nested rails joined by their hinges."""
    o = []
    height, x = 65.5, 493
    for d in (-1.55, 1.55):
        for s in (-1, 1):
            for inner in (0, 1):
                u = s * (10.9 - 1.25 * inner)
                top = height - 2.4 if inner else height - 9
                o.append(
                    box(
                        "rail",
                        x + u,
                        d,
                        1.1,
                        2.7 - 0.5 * inner,
                        1.6 if inner == 0 else 7,
                        top,
                        "aluminum",
                    )
                )
            o.append(
                box("shoe", x + s * 11.2, d, 2.2, 3.1, 0.3, 2.6, "safety yellow", 0.5)
            )
            # the label runs up each outer rail
            o.append(box("label", x + s * 11.48, d, 0.1, 2.2, 6, 50, "ladder label"))
            o.append(
                box("lock", x + s * 11.9, d, 1.2, 1.6, 41, 45, "safety yellow", 0.5)
            )
        for k in range(5):
            o.append(
                box(
                    "rung", x, d, 20.6, 1.7, 9.6 + 11.6 * k, 10.7 + 11.6 * k, "aluminum"
                )
            )
    o.append(
        words(
            "GORILLA LADDERS",
            1.7,
            "safety yellow",
            lambda a, b: at(x - 10.9 + b, -2.93, 28 + a),
        )
    )
    for s in (-1, 1):  # the locking hinges, a disc each side
        o.append(
            strut(
                "hinge",
                (x + s * 9, 0, height),
                (x + s * 11.3, 0, height),
                3.1,
                3.1,
                "aluminum",
                24,
            )
        )
        o.append(
            strut(
                "hinge",
                (x + s * 11.3, 0, height),
                (x + s * 11.9, 0, height),
                2.1,
                1.9,
                "ladder label",
                20,
            )
        )
        o.append(
            strut(
                "release",
                (x + s * 11.9, 0, height),
                (x + s * 12.3, 0, height),
                1.1,
                1,
                "safety yellow",
                14,
            )
        )
    # its feet stand out from the wall it leans on
    lean = math.atan2(9.4, height)
    return moved(
        o, Matrix.Translation(at(0, 742.4)) @ Matrix.Rotation(-lean * -1, 4, "X")
    )


def washer():
    """Ryobi's electric pressure washer: silver tube frame, lime wheels, the hose wound on its front, the gun in its holster."""
    x, z = 521, 743.5
    o = []
    for s in (-1, 1):
        a = z + 0.5
        o += [
            spin(
                "tire",
                (x + s * 8.4, a, 5.9),
                (s, 0, 0),
                [(4.2, 0), (5.3, 0), (5.9, 0.5), (5.9, 1.7), (5.3, 2.2), (4.2, 2.2)],
                "black steel",
                32,
            ),
            spin(
                "wheel",
                (x + s * 8.4, a, 5.9),
                (s, 0, 0),
                [
                    (4.25, 0.3),
                    (4.25, 1.8),
                    (3.8, 1.5),
                    (1.5, 1.7),
                    (1.3, 2.1),
                    (0.05, 2.1),
                ],
                "lime",
                28,
            ),
        ]
        for k in range(5):
            t = math.tau * k / 5
            o.append(
                strut(
                    "spoke",
                    (x + s * 10.05, a + 1.4 * math.cos(t), 5.9 + 1.4 * math.sin(t)),
                    (x + s * 10.05, a + 4 * math.cos(t), 5.9 + 4 * math.sin(t)),
                    0.5,
                    0.65,
                    "lime",
                    5,
                )
            )
    o.append(
        strut(
            "axle",
            (x - 8.6, z + 0.5, 5.9),
            (x + 8.6, z + 0.5, 5.9),
            0.4,
            0.4,
            "galvanized",
            8,
        )
    )
    bar = rounded(
        [
            (x - 7, z - 5.4, 1),
            (x - 7, z - 2, 2.4),
            (x - 7, z + 3.4, 24),
            (x - 7, z + 6, 38),
            (x + 7, z + 6, 38),
            (x + 7, z + 3.4, 24),
            (x + 7, z - 2, 2.4),
            (x + 7, z - 5.4, 1),
        ],
        2.8,
        5,
    )
    o += tube("frame", bar, 0.62, "aluminum", 10)
    o += tube(
        "grip",
        rounded(
            [
                (x - 6.8, z + 5.4, 35.2),
                (x - 6.7, z + 6, 38),
                (x + 6.7, z + 6, 38),
                (x + 6.8, z + 5.4, 35.2),
            ],
            2.6,
            5,
        ),
        0.95,
        "black steel",
        10,
    )
    o += [
        box("deck", x, z + 0.4, 14.4, 9.4, 3, 9.6, "black steel", 1.2, 3),
        box("shell", x, z + 1.2, 12.4, 7.6, 9.4, 17.6, "black steel", 1.8, 4),
        box("band", x, z - 2.75, 9.4, 0.3, 14.6, 16.4, "lime"),
        words("RYOBI", 1.3, "black steel", lambda a, b: at(x - a, z - 2.94, 15.5 + b)),
        box("shelf", x, z + 2.6, 14.6, 5.4, 20.2, 21.4, "black steel", 0.5),
    ]
    for k in range(4):  # spray tips in their rack
        o.append(
            strut(
                "tip",
                (x - 4.4 + 2.6 * k, z + 1.8, 21.3),
                (x - 4.4 + 2.6 * k, z + 1.8, 24.2),
                0.75,
                0.42,
                "lime",
                10,
            )
        )
    rng = random.Random(8)
    for mat, r, turns, depth in (("lime", 5.6, 3, -4.6), ("cable", 4.6, 5, -5.4)):
        path = []
        for i in range(turns * 18 + 1):
            t = math.tau * i / 18
            q = r + 0.35 * math.sin(i * 0.9) + 0.3 * (i // 18 % 2)
            path.append(
                (
                    x + q * math.cos(t),
                    z + depth - 0.42 * (i / 18) / turns * 3 + rng.uniform(-0.05, 0.05),
                    14.4 + q * math.sin(t),
                )
            )
        o += tube("hose", path, 0.36, mat, 6)
    gx, gz = x - 10.2, z + 2
    o += [
        strut("lance", (gx, gz, 24.6), (gx, gz, 13), 0.55, 0.45, "black steel", 10),
        box("gun", gx, gz - 1.6, 1.9, 5.6, 24.2, 27.2, "lime", 0.7, 3),
        box("gun", gx, gz - 1.2, 2.1, 2.4, 24.6, 27.6, "black steel", 0.5),
        *moved(
            [box("grip", 0, 0, 1.6, 2, -5.4, 0.4, "lime", 0.7, 3)],
            Matrix.Translation(at(gx, gz - 4, 25))
            @ Matrix.Rotation(math.radians(24), 4, "X"),
        ),
    ]
    o += tube(
        "hose",
        rounded(
            [
                (gx, gz - 5.6, 19.8),
                (gx - 1, gz - 6.4, 12),
                (gx, gz - 5.4, 3),
                (x - 6, z - 6.6, 1.2),
                (x - 2, z - 6, 6),
                (x + 1, z - 5.2, 10),
            ],
            3,
            4,
        ),
        0.36,
        "lime",
        6,
    )
    return o


def bicycle():
    """The Dahon folding bike by the west wall: 20 inch wheels, one low bar with its hinge, long posts for the bars and saddle. It is built running back from the front hub, then turned to stand along the wall."""
    o = []
    put = lambda n, p, q, r, m="dahon green", r1=None, k=10: o.append(
        strut(n, p, q, r, r if r1 is None else r1, m, k)
    )
    R = 9.9
    # s back from the front hub, w across, y up
    for s in (0, 39.5):
        o.append(
            spin(
                "tire",
                (s, -0.85, R),
                (0, 1, 0),
                [
                    (8.35, 0.15),
                    (9.3, 0),
                    (R, 0.5),
                    (R, 1.2),
                    (9.3, 1.7),
                    (8.35, 1.55),
                    (8.35, 0.15),
                ],
                "black steel",
                48,
            )
        )
        o.append(
            spin(
                "rim",
                (s, -0.5, R),
                (0, 1, 0),
                [(8.4, 0), (7.75, 0.1), (7.6, 0.5), (7.75, 0.9), (8.4, 1)],
                "aluminum",
                48,
            )
        )
        o.append(
            spin(
                "hub",
                (s, -1.9, R),
                (0, 1, 0),
                [(0.05, 0), (0.7, 0), (0.6, 0.6), (0.6, 3.2), (0.7, 3.8), (0.05, 3.8)],
                "aluminum",
                12,
            )
        )
        for k in range(20):
            a = math.tau * k / 20
            b = a + (0.55 if k % 4 < 2 else -0.55)
            side = 1.3 if k % 2 else -1.3
            put(
                "spoke",
                (s + 0.6 * math.cos(b), side, R + 0.6 * math.sin(b)),
                (s + 7.7 * math.cos(a), 0, R + 7.7 * math.sin(a)),
                0.05,
                "galvanized",
                None,
                3,
            )
        ring = [
            (s + 10.9 * math.cos(math.radians(a)), R + 10.9 * math.sin(math.radians(a)))
            for a in (range(35, 171, 9) if s else range(10, 176, 11))
        ]
        bm = bmesh.new()  # mudguards
        rows = [
            [bm.verts.new(at(x, w, y - 0.35 * abs(w) / 1.3)) for w in (-1.3, 0, 1.3)]
            for x, y in ring
        ]
        for p, q in zip(rows, rows[1:]):
            for k in range(2):
                bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
        o.append(finish(bm, "guard", "black steel", True))
    for w in (-1.9, 1.9):
        put("fork", (0, w, R), (2.6, w * 0.8, 20.6), 0.42, "dahon green", 0.55)
        put("stay", (39.5, w, R), (27.2, w * 0.7, 25.4), 0.32)
        put("stay", (39.5, w, R), (26, w * 0.7, 11.2), 0.42)
    put("head", (2.6, 0, 20.4), (4, 0, 27), 0.85)
    put("bar", (3.6, 0, 24), (13.6, 0, 19.6), 1.05)
    put("bar", (13.6, 0, 19.6), (25.4, 0, 13.6), 1.05)
    o.append(box("hinge", 13.7, 0, 1.4, 2.8, 18, 21.4, "aluminum", 0.5))
    put("seat tube", (25.6, 0, 11), (29.4, 0, 27.4), 0.9)
    put("seat post", (29.4, 0, 27), (32, 0, 36.6), 0.66, "aluminum")
    put("stem", (4, 0, 27), (6.2, 0, 41), 0.85, "aluminum", 0.7)
    o.append(box("clasp", 4.2, 0.9, 1.6, 1.6, 27, 29.6, "aluminum", 0.5))
    saddle = [
        [
            (
                32.6 + (-5.4 if t < 0 else 4.4) * abs(t),
                w * (0.7 + 2.5 * max(0, t) ** 0.7) * k,
                37.4 + h,
            )
            for w, k, h in (
                (-1, 1, 0),
                (-0.75, 1, 1),
                (0, 1, 1.35),
                (0.75, 1, 1),
                (1, 1, 0),
                (0, 1, -0.3),
            )
        ]
        for t in (-1, -0.6, -0.2, 0.15, 0.5, 0.8, 1)
    ]
    o.append(skin("saddle", saddle, "black steel", sharp=70))
    # riser bars, turned a little as they were left
    c, s_ = math.cos(math.radians(28)), math.sin(math.radians(28))
    turn_ = lambda s, w, y: (6.2 + s * c - w * s_, s * s_ + w * c, y)
    o += tube(
        "bars",
        rounded(
            [
                turn_(1.4, -10.6, 43),
                turn_(0.4, -6, 42.8),
                turn_(0, -2, 41),
                turn_(0, 2, 41),
                turn_(0.4, 6, 42.8),
                turn_(1.4, 10.6, 43),
            ],
            1.6,
            4,
        ),
        0.42,
        "aluminum",
        8,
    )
    for w in (-1, 1):
        put(
            "grip",
            turn_(0.9, w * 7.4, 42.9),
            turn_(1.5, w * 11, 43.05),
            0.62,
            "black steel",
            None,
            10,
        )
        put(
            "lever",
            turn_(0, w * 6.4, 42.4),
            turn_(-1.8, w * 9.6, 41.4),
            0.25,
            "aluminum",
            0.2,
            6,
        )
        o += tube(
            "brake cable",
            rounded(
                [
                    turn_(-0.4, w * 6, 42.4),
                    turn_(-4.4, w * 3.4, 40),
                    turn_(-4, w * 1.6, 31),
                    (3, w * 0.9, 24),
                ],
                3,
                4,
            ),
            0.11,
            "print",
            4,
        )
    # cranks, chainring, pedals and chain
    o.append(
        spin(
            "chainring",
            (25.6, 2.0, 11),
            (0, 1, 0),
            [(0.05, 0), (3.7, 0), (3.7, 0.2), (0.05, 0.2)],
            "black steel",
            30,
        )
    )
    o.append(strut("axle", (25.6, -2.4, 11), (25.6, 2.8, 11), 0.7, 0.7, "aluminum", 10))
    for w, a in ((2.9, 0.5), (-2.6, 0.5 + math.pi)):
        e = (25.6 + 6.6 * math.cos(a), w, 11 + 6.6 * math.sin(a))
        put("crank", (25.6, w, 11), e, 0.5, "aluminum", 0.4, 8)
        o.append(
            box(
                "pedal",
                e[0],
                w + math.copysign(2, w),
                2.6,
                3.2,
                e[2] - 0.45,
                e[2] + 0.45,
                "black steel",
            )
        )
    for y in (3.55, -3.55):
        put(
            "chain",
            (25.6, 2.1, 11 + y),
            (39.5, 1.7, R + y * 0.42),
            0.14,
            "black steel",
            None,
            4,
        )
    # rack over the back wheel
    for w in (-2, 2):
        put("rack", (28.6, w, 22.4), (45.4, w, 22.6), 0.24, "black steel", None, 6)
        put("rack", (39.5, w * 1.05, R), (42, w, 22.5), 0.2, "black steel", None, 6)
    for s in (31, 36, 41, 45.2):
        put("rack", (s, -2, 22.5), (s, 2, 22.5), 0.2, "black steel", None, 6)
    put("stand", (27, -1.6, 9.6), (30.5, -5, 0.5), 0.32, "aluminum", None, 6)
    # it leans a little on its stand
    m = (
        Matrix.Translation(at(556.5, 510.6))
        @ Matrix.Rotation(math.radians(6), 4, "Z")
        @ Matrix.Rotation(math.radians(-3), 4, "X")
    )
    return moved(o, m)


# ---- the two carts, and the light that says which one to take out
CARTS = {
    # name: middle, footprint at the rim, rim height, body, lid
    "Garbage": (396, 736.6, 25.4, 25, 39.4, "tan bin", "brown lid"),
    "Recycling": (425.6, 741, 23.4, 23, 36.4, "dark bin", "green lid"),
}


def cart(name):
    """A rolling cart with its lid down, its front to the room and its hinge to the wall."""
    x, z, w, d, h, body, lid = CARTS[name]
    level = lambda y, k, r, back=0.0: [
        (a, b, y)
        for a, b in oblong(x, z + back + (1 - k) * d * 0.16, w * k, d * k, r, 4)
    ]
    o = [
        skin(
            "cart",
            [
                level(2.2, 0.72, 2.6),
                level(4, 0.745, 2.8),
                *(
                    level(4 + (h * 0.72 - 4) * t, 0.745 + 0.135 * t, 2.8)
                    for t in (0.25, 0.5, 0.75, 1)
                ),
                level(h * 0.76, 0.93, 3),
                level(h * 0.9, 0.955, 3),
                level(h - 1.6, 0.965, 3),
                level(h - 1.5, 1.0, 3),
                level(h, 1.0, 3),
            ],
            body,
            sharp=32,
        ),
        # the lid domes a little and laps over the rim
        skin(
            "lid",
            [
                level(h - 0.7, 1.03, 3.2),
                level(h + 0.9, 1.03, 3.2),
                level(h + 1.8, 0.97, 3),
                level(h + 2.9, 0.80, 3),
                level(h + 3.2, 0.60, 3),
            ],
            lid,
            foot=False,
            sharp=40,
        ),
        tube(
            "handle",
            rounded(
                [
                    (x - w * 0.36, z + d / 2 - 1, h - 1.6),
                    (x - w * 0.36, z + d / 2 + 1.7, h - 0.2),
                    (x + w * 0.36, z + d / 2 + 1.7, h - 0.2),
                    (x + w * 0.36, z + d / 2 - 1, h - 1.6),
                ],
                1.2,
                4,
            ),
            0.55,
            body,
            8,
        )[0],
        strut(
            "axle",
            (x - w * 0.42, z + d * 0.4, 4.7),
            (x + w * 0.42, z + d * 0.4, 4.7),
            0.45,
            0.45,
            "galvanized",
            8,
        ),
        # where the truck's arm catches it
        strut(
            "catch",
            (x - 3.6, z - d * 0.375, h * 0.46),
            (x + 3.6, z - d * 0.375, h * 0.46),
            0.5,
            0.5,
            "galvanized",
            8,
        ),
        box("pocket", x, z - d * 0.33, 8.4, 1.4, h * 0.39, h * 0.53, "black steel"),
    ]
    for s in (-1, 1):
        o.append(
            spin(
                "wheel",
                (x + s * w * 0.36, z + d * 0.4, 5),
                (s, 0, 0),
                [(3.6, 0), (4.7, 0.1), (4.7, 2), (3.6, 2.1), (3.2, 1.7), (0.05, 1.5)],
                "black steel",
                26,
            )
        )
        o.append(
            box(
                "grip",
                x + s * w * 0.33,
                z + d * 0.28,
                3.4,
                5,
                h + 2,
                h + 3.5,
                lid,
                0.8,
                3,
            )
        )
    if name == "Recycling":
        o.append(
            moved(
                [box("label", 0, 0, 8.6, 0.12, -2.6, 2.6, "green lid")],
                Matrix.Translation(at(x + 4.2, z - d * 0.485, h * 0.84)),
            )[0]
        )
        # three bent arrows
        for k in range(3):
            t0 = math.tau * k / 3 + 0.5
            pts = [
                (
                    x + 4.2 + 1.5 * math.cos(t0 + u),
                    z - d * 0.485 - 0.1,
                    h * 0.84 + 1.5 * math.sin(t0 + u),
                )
                for u in (0, 0.5, 1, 1.5)
            ]
            o += tube("arrow", pts, 0.2, "bin label", 4)
            o.append(
                strut(
                    "arrow",
                    pts[-1],
                    tuple(b + (b - a) * 0.9 for a, b in zip(pts[-2], pts[-1])),
                    0.5,
                    0.05,
                    "bin label",
                    4,
                )
            )
    else:
        o.append(
            box("label", x - 6, z - d * 0.485, 6, 0.12, h * 0.80, h * 0.88, "bin label")
        )
        o.append(
            words(
                "NO HOT ASHES",
                0.62,
                "black steel",
                lambda a, b: at(x - 6 + a, z - d * 0.485 - 0.1, h * 0.84 + b),
            )
        )
    return o


STYLES = ("lantern", "rim", "under")


def signals():
    """What each way of marking a cart shines on: `lantern` is a light inside it, seen through the plastic that lets it through; `rim` a strip under the edge of its lid; `under` a light beneath it, on the floor.

    Returns the strips the page lights. Each is a lamp named trash:STYLE:TYPE with a bake layer of its own."""
    strips = []
    for name, (x, z, w, d, h, _, _) in CARTS.items():
        lamp = lambda style, kind, dx, dz, y, **kw: (
            L.lamps.setdefault(f"trash:{style}:{name}", []).append(
                L.emitter(
                    kind,
                    {"entity": f"trash:{style}:{name}", "x": x + dx, "y": z + dz},
                    y,
                    **kw,
                )
            )
            or L.lamps[f"trash:{style}:{name}"][-1]
        )
        # what gets out of the plastic, as the plastic itself would send it
        faces = (
            [
                (0, -d / 2 - 0.6, h * 0.5, (0, 1, 0), w * 0.8, h * 0.75),
                (-w / 2 - 0.6, 0, h * 0.5, (-1, 0, 0), d * 0.7, h * 0.7),
                (w / 2 + 0.6, 0, h * 0.5, (1, 0, 0), d * 0.7, h * 0.7),
            ]
            if name == "Garbage"
            else [(0, 0, h + 3.8, (0, 0, 1), w * 0.8, d * 0.8)]
        )
        for dx, dz, y, way, a, b in faces:
            o = lamp(
                "lantern",
                "AREA",
                dx,
                dz,
                y,
                energy=10 / len(faces),
                shape="RECTANGLE",
                size=a * IN,
                size_y=b * IN,
            )
            o.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler()
        y = h - 1.7
        edge = oblong(x, z, w + 0.7, d + 0.7, 3.2, 5)
        strips.append(
            tube(
                f"glow:trash:rim:{name}",
                [(a, b, y) for a, b in [*edge, edge[0]]],
                0.42,
                "strip",
                6,
            )[0]
        )
        for dx, dz, way, long in (
            (0, -d / 2 - 1, (0, 0.55, -1), w),
            (0, d / 2 + 1, (0, -0.55, -1), w),
            (-w / 2 - 1, 0, (-0.55, 0, -1), d),
            (w / 2 + 1, 0, (0.55, 0, -1), d),
        ):
            o = lamp(
                "rim",
                "AREA",
                dx,
                dz,
                y - 0.6,
                energy=2.5,
                shape="RECTANGLE",
                size=(long - 4) * IN if dx == 0 else 0.7 * IN,
                size_y=0.7 * IN if dx == 0 else (long - 4) * IN,
            )
            o.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler()
            if dx:
                o.data.size, o.data.size_y = o.data.size_y, o.data.size
        o = lamp(
            "under",
            "AREA",
            0,
            -1,
            2.0,
            energy=14,
            shape="RECTANGLE",
            size=w * 0.66 * IN,
            size_y=d * 0.66 * IN,
        )
        o.rotation_euler = (0, 0, 0)
    return strips


# ---- what moves
def moves():
    """Each thing that comes and goes, by name. `car` shades the room only while it is there; `door` parts are baked shut and open; `prop` is only lit, not a source of shade."""
    beetle, beetle_glass = cars.beetle(480.5, 679.85, 3.59)
    tesla, tesla_glass = cars.tesla(463, 571.7, 0.5)
    hold, trolley = arm()
    away, across_ = cables()
    px, pz, py = PORT
    flap = [
        spin(
            "port",
            (px, pz - 0.35, py),
            (0, -1, 0),
            [(2.1, 0), (2.1, 0.25), (1.7, 0.3), (1.55, 0.1), (0.05, 0.1)],
            "black steel",
            24,
        ),
        *moved(
            [box("flap", 0, 0, 5.4, 0.35, 0, 4.4, "ruby", 0)],
            Matrix.Translation(at(px, pz - 0.6, py + 2.6))
            @ Matrix.Rotation(math.radians(62), 4, "X"),
        ),
    ]
    out = {
        "beetle": ("car", beetle, beetle_glass),
        "tesla": ("car", tesla, tesla_glass),
        "cable_away": ("prop", away, []),
        "cable_across": ("prop", across_, []),
        "port": ("prop", flap, []),
        "arm": ("door", hold, []),
        "trolley": ("door", trolley, []),
    }
    for i in range(4):
        glass = (
            []
            if i < 3
            else [
                quad(
                    "glass:door",
                    [
                        (FACE - 0.7, a, 70.4),
                        (FACE - 0.7, b, 70.4),
                        (FACE - 0.7, b, 81),
                        (FACE - 0.7, a, 81),
                    ],
                    (1, 0, 0),
                    "pane",
                )
                for a, b in PANES
            ]
        )
        out[f"door{i}"] = ("door", section(i), glass)
    return out


def pose(name, ajar):
    """Where a part of the door goes when it is `ajar`, 0 to 1."""
    if name.startswith("door"):
        return carried(int(name[4:]), ajar)
    x0, y0, far0 = reach(0)
    x, y, far = reach(ajar)
    if name == "trolley":
        return Matrix.Translation(((far - far0) * IN, 0, 0))
    lean = lambda x, y, far: math.atan2(far - x, RAIL - 1.4 - y)
    return (
        Matrix.Translation(at(x, 0, y))
        @ Matrix.Rotation(lean(x, y, far) - lean(x0, y0, far0), 4, "Y")
        @ Matrix.Translation(-at(x0, 0, y0))
    )


# what garage.js needs to move the door the same way, in heights above the house's floor
MOTION = {
    "seams": [round(y - SUNK, 3) for y in SEAMS],
    "face": FACE,
    "turn": TURN - SUNK,
    "bend": BEND,
    "lift": LIFT,
    "bracket": [FACE + 1.6, BRACKET - SUNK],
    "arm": ARM,
    "rail": RAIL - 1.4 - SUNK,
    "charger": [CHARGER[0], WEST, CHARGER[1] - SUNK],
    "port": [PORT[0], PORT[1], PORT[2] - SUNK],
    # the room as a box, and one place on each side of it whose light stands for that side: floor, ceiling, then the door's wall, the house's, the charger's and the windows'
    "box": [[SOUTH, -SUNK, WEST], [NORTH, TALL - SUNK, EAST]],
    "probes": [
        [455, -SUNK, 626, 0, 1, 0],
        [430, TALL - SUNK, 640, 0, -1, 0],
        [FACE, 30, 626, 1, 0, 0],
        [NORTH, 40, 618, -1, 0, 0],
        [470, 40, WEST, 0, 0, 1],
        [452, 40, EAST, 0, 0, -1],
    ],
    "carts": {
        name: [x, z, w, d, h - SUNK] for name, (x, z, w, d, h, *_) in CARTS.items()
    },
}
CLEAR = []


def furnish(main):
    box(
        "driveway", 150, 626, 401, 260, -9, -3.4, "stone4"
    )  # so an open door lets in what the concrete outside throws up
    keep = structure() + tracks() + sprinkler() + charger()
    keep += (
        shelving() + freezer() + step_can() + pail() + ladder() + washer() + bicycle()
    )
    for name in CARTS:
        keep += cart(name)
    held, lenses = opener()
    fittings, glass = bulbs()
    CLEAR.extend(glass)
    return keep + held + fittings, lenses + signals(), [], {}


def panes():
    return CLEAR
