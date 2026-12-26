"""The living room: where its surfaces are and what stands in it."""

import furniture as F
from house import HEAD
from kit import *
import lights as L
import pets

TALL, PANE = 117, 79
ROOM = [[631.2, 186.8, 290.8, 182.8], [615, 337, 16.2, 32.6]]
FLOORS = [[627.7, 183, 297.8, 190], [614.7, 337, 14, 36]]
WINDOW, DOOR = [756.9, 179.8, 95.7, 6.5], [712.9, 179.8, 37.5, 6.5]
LOW = 9
OPENINGS = [(WINDOW, LOW, PANE), (DOOR, 0, HEAD - 2)]
# for the page: past these lines (west, east, north, south on the plan) a surface belongs to that wall, and the walls' tops follow min(top, base + slope * (z - start))
EDGES = [632.6, 920.6, 188.4, 370.9]
ROOF = [TALL, 96, 0.83, 190]
CANVAS = None
FACE, HEARTH, SCREEN = 631.4, 279, 281
TV = "media_player.living_room_living_room"


def furnish(main):
    """Returns the pieces to bake, the lamps the page lights itself, the robot that moves about, and what stands in the room only while one light is traced."""
    light = lambda name: next(
        f for f in main["fixtures"] if f["entity"] == "light.living_room_" + name
    )
    glows = []
    keep = F.windows(*WINDOW[:3], LOW, PANE, 3) + F.shutter_door(*DOOR[:3], HEAD - 2)
    keep += (
        F.panelled(FACE, 187, 336, TALL, (HEARTH - 31, HEARTH + 31, 52))
        + F.fireplace(
            FACE + 0.5,
            HEARTH,
            31,
            52,
            (19, 14, 39),
            (36, 22, 14),
            (
                (5, 74, 52, 58.5),
                (6.5, 77, 58.5, 60.8),
                (8, 80, 60.8, 63),
                (10, 85, 63, 65.4),
            ),
            doors=False,
        )
        + [
            lathe(
                "hearth vase",
                FACE + 16.5,
                HEARTH + 21,
                [
                    (2, 14.1),
                    (4, 15.2),
                    (4.9, 17.6),
                    (4.3, 20),
                    (2.3, 21.2),
                    (2.5, 22),
                    (2, 22),
                    (1.8, 21),
                ],
                "cream",
                28,
            ),
            box("center speaker", FACE + 17.5, HEARTH, 8, 24, 14.1, 22, "dark", 0.5),
        ]
        + F.bookcase(614.6, 630.6, 337.2, 370.8, 112)
        + F.cabinet(FACE + 0.6, 196, 238)
    )
    keep += (
        F.rug(740, 282, 164, 120)
        + F.sectional(808, 289)
        + F.live_table(875, 277, 38, 86)
        + F.placemats(875, 277)
        + F.toy_box(779.5, 195.2)
        + F.register(838, 193.5, "x", "bark")
        + F.outlet(700, 187, "x")
        + F.outlet(866, 187, "x")
    )
    keep += [
        o
        for x, z, a in [
            (875 + s * 26, z, 90 + s * 90) for s in (-1, 1) for z in (251, 277, 303)
        ]
        for o in F.chair(x, z, a)
    ]
    keep += (
        F.tower(657, 200)
        + F.tower(641, 354)
        + F.subwoofer(651, 327)
        + F.surround(816, 230, 165)
        + F.surround(816, 326, 195)
        + F.lounge(676, 242, "birch", "denim")
        + F.throws(676, 242)
        + F.wire_table(694, 212)
        + F.tray_table(782, 209, "yellow", 200)
        + F.purifier(912, 363)
    )
    robot = F.matic()
    keep += [
        box("dock", 656, 369.4, 11, 2.4, 0.3, 7, "white", 0.8, 3),
        box("dock foot", 656, 366, 9, 6, 0.3, 1.3, "white"),
    ]
    for parts, lit in (
        L.cone_lamp(light("front_right_floor_lamp")),
        L.cone_lamp(light("rear_center_floor_lamp")),
        L.signe(light("floor_light_left")),
        L.signe(light("floor_light_right")),
        L.wall_wash(light("wall_wash_right")),
    ):
        keep += parts
        glows += lit
    # the mount carries the screen from above the mantel to seat height, so its light is traced at both ends
    tv = next(f for f in main["fixtures"] if f["entity"] == TV)
    for key, out, y in ((TV, 21.4, 62), (TV + ":up", 11.4, 88)):
        L.lamps[key] = [
            L.aim(
                L.emitter(
                    "AREA",
                    {**tv, "x": FACE + out, "y": SCREEN},
                    y,
                    shape="RECTANGLE",
                    size=64 * IN,
                    size_y=36 * IN,
                ),
                0,
            )
        ]
    return (
        keep,
        glows,
        [robot, pets.chance_on_couch(789, 259.5)],
        {TV: box("tv", FACE + 20, SCREEN, 2, 66, 43, 81, "dark")},
    )
