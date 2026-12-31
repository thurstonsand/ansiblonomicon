"""What shines in a bake. Each lamp here builds its model, the emitters that stand in for its bulbs, and, for gradient lights, one emitter per color zone from the lowest up.

A builder takes a fixture from house.json and returns (parts, glows): pieces baked into the room, and pieces the page lights itself."""

import math

import bpy
import furniture as F
from kit import *

WATTS = 14  # one color bulb
lamps = {}  # entity: its emitters
zones = {}  # entity: its emitters by color zone, from the lowest up
papers = {}  # shades that light the room themselves: (switch, strength when on, how far to look for what lights them, from what height)


def emitter(kind, f, y, **kw):
    d = bpy.data.lights.new(f["entity"], kind)
    d.energy = 40
    for k, v in kw.items():
        setattr(d, k, v)
    o = bpy.data.objects.new("lamp:" + f["entity"], d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at(f["x"], f["y"], y)
    o.hide_render = True
    return o


def aim(o, angle, up=0, forward=0):
    a, e = math.radians(angle), math.radians(up)
    v = Vector((math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    o.location += v * forward * IN
    return o


def paper(o, watts):
    """Makes a lamp's shade light the room by itself. A bulb of w watts sends w / 4 pi per steradian, and matte paper spreads what it passes over pi."""
    m = o.data.materials[0] = material("shade").copy()
    t = m.node_tree
    glow = t.nodes.new("ShaderNodeVertexColor")
    glow.layer_name = "glow"
    power = t.nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = 0
    t.links.new(glow.outputs[0], power.inputs[0])
    t.links.new(
        power.outputs[0], t.nodes["Principled BSDF"].inputs["Emission Strength"]
    )
    t.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
    o.visible_diffuse = o.visible_shadow = True
    return power.inputs[1], watts / (4 * math.pi) / math.pi * F.PEAK


def cone_lamp(f):
    e = f["entity"]
    parts, glows = F.cone_lamp(e, f["x"], f["y"])
    lamps[e] = [
        emitter(
            "POINT",
            {**f, "x": f["x"] + bx, "y": f["y"] + bz},
            y,
            shadow_soft_size=1.25 * IN,
            energy=WATTS,
        )
        for bx, bz, y in F.BULBS
    ]
    papers[e] = (*paper(glows[0], WATTS), 40, 12)
    return parts, glows


def fluff(f, y, r, stem):
    """A ball of paper feathers round one bulb, `y` inches up."""
    e = f["entity"]
    parts, glows = F.fluff_lamp(e, f["x"], f["y"], y, r, stem)
    lamps[e] = [emitter("POINT", f, y, shadow_soft_size=1.25 * IN, energy=WATTS)]
    # half as much again because the feathers overlap, and each layer emits
    papers[e] = (*paper(glows[0], WATTS / F.THIN / 1.5), 34, y - 30)
    return parts, glows


def signe(f):
    """Home Assistant reports a color for each fifth of the tube, the first at its foot."""
    e, a = f["entity"], f["beam"]["angle"]
    lamps[e] = [
        aim(
            emitter(
                "AREA",
                f,
                2 + 11 * (n + 0.5),
                energy=40 / 5,
                shape="RECTANGLE",
                size=1 * IN,
                size_y=11 * IN,
            ),
            a,
            0,
            1.5,
        )
        for n in range(5)
    ]
    zones[e] = [[o] for o in lamps[e]]
    return F.signe(e, f["x"], f["y"], a)


# Where each of a washer's three lamps aims, in degrees up, and its share of the power: the foot of the wall, the wall above it, and the ceiling. Each spreads wide along the wall, which takes three emitters side by side.
BEAMS = ((3, 0.16), (42, 0.54), (80, 0.3))


def wall_wash(f, watts=40):
    e, a = f["entity"], f["beam"]["angle"]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    zones[e] = [
        [
            aim(
                emitter(
                    "AREA",
                    {**f, "x": f["x"] + u * c, "y": f["y"] + u * s},
                    y,
                    energy=watts * share / 3,
                    shape="RECTANGLE",
                    size=1.7 * IN,
                    size_y=0.5 * IN,
                    spread=math.radians(80),
                ),
                a + turn,
                up,
                0.15,
            )
            for turn in (-48, 0, 48)
        ]
        for (u, y, _), (up, share) in zip(F.washer_lights(), BEAMS)
    ]
    lamps[e] = [o for z in zones[e] for o in z]
    return F.wall_wash(e, f["x"], f["y"], a)


def backlit(f, x0, x1, y0, y1, wall):
    """A canvas hung on a wall that faces -z, with a gradient strip round its back. The five zones run up the viewer's left side, over the top, down the right and back along the foot."""
    e = f["entity"]
    w, h = x1 - x0, y1 - y0
    corners = [(x1, y0), (x1, y1), (x0, y1), (x0, y0), (x1, y0)]
    outward = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    zones[e] = [[] for _ in range(5)]
    step = 2 * (w + h) / 5
    run = 0
    for (ax, ay), (bx, by), (ox, oy) in zip(corners, corners[1:], outward):
        long = abs(bx - ax) + abs(by - ay)
        for n in range(5):
            p, q = max(run, n * step), min(run + long, (n + 1) * step)
            if q - p < 0.1:
                continue
            t = ((p + q) / 2 - run) / long
            cx, cy = ax + (bx - ax) * t - ox * 1.5, ay + (by - ay) * t - oy * 1.5
            o = emitter(
                "AREA",
                {**f, "x": cx, "y": wall - 1.5},
                cy,
                energy=22 * (q - p) / (5 * step),
                shape="RECTANGLE",
                size=(q - p) * IN if ox == 0 else 0.6 * IN,
                size_y=(q - p) * IN if oy == 0 else 0.6 * IN,
            )
            o.rotation_euler = (
                Vector((ox, -0.55, oy))
                .to_track_quat("-Z", "Y" if ox else "X")
                .to_euler()
            )
            if oy:
                o.data.size, o.data.size_y = o.data.size_y, o.data.size
            zones[e][n].append(o)
            # what comes through the paint
            front = emitter(
                "AREA",
                {**f, "x": (cx * 0.5 + (x0 + x1) / 4), "y": wall - 3.4},
                cy * 0.5 + (y0 + y1) / 4,
                energy=5 * (q - p) / (5 * step),
                size=12 * IN,
            )
            front.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
            zones[e][n].append(front)
        run += long
    lamps[e] = [o for z in zones[e] for o in z]
    rim = [
        box("glow:" + e, x, wall - 1.2, a, 0.5, p, q, "shade")
        for x, a, p, q in (
            (x0 - 0.1, 0.5, y0, y1),
            (x1 + 0.1, 0.5, y0, y1),
            ((x0 + x1) / 2, w, y0 - 0.3, y0 + 0.2),
            ((x0 + x1) / 2, w, y1 - 0.2, y1 + 0.3),
        )
    ]
    bpy.ops.object.select_all(action="DESELECT")
    for o in rim:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rim[0]
    bpy.ops.object.join()
    parts = [
        box("frame", x, wall - 2.7, a, 1.9, p, q, m)
        for x, a, p, q, m in (
            (x0 + 0.3, 0.6, y0, y1, "frame"),
            (x1 - 0.3, 0.6, y0, y1, "frame"),
            ((x0 + x1) / 2, w, y0, y0 + 0.6, "frame"),
            ((x0 + x1) / 2, w, y1 - 0.6, y1, "frame"),
        )
    ]
    face = wall - 3.2
    parts.append(
        quad(
            "canvas",
            [
                (x0 + 0.6, face, y0 + 0.6),
                (x1 - 0.6, face, y0 + 0.6),
                (x1 - 0.6, face, y1 - 0.6),
                (x0 + 0.6, face, y1 - 0.6),
            ],
            (0, -1, 0),
            "canvas",
        )
    )
    return parts, [rim[0]]


def dome(f, ceiling, watts=2 * WATTS):
    """A bronze flush mount with a frosted bowl, 12 inches across. Fixtures on one switch share an entity, and so a bake layer."""
    e, x, z = f["entity"], f["x"], f["y"]
    # the foot of the bowl shines hardest; its sides send a little over the rim, onto the ceiling
    lamps.setdefault(e, []).extend(
        (
            emitter(
                "POINT", f, ceiling - 3.6, energy=watts / 2, shadow_soft_size=2 * IN
            ),
            emitter(
                "AREA", f, ceiling - 4.7, energy=watts / 2, shape="DISK", size=8 * IN
            ),
        )
    )
    c = ceiling
    pan = [(5.6, c), (6.2, c - 0.3), (6.1, c - 0.7), (5.3, c - 1.3), (4.7, c - 1.6)]
    tip = [
        (0.9, c - 4.4),
        (0.8, c - 4.7),
        (0.35, c - 4.9),
        (0.45, c - 5.2),
        (0.05, c - 5.5),
    ]
    bowl = [
        (4.8 * math.cos(a), c - 1.4 - 3.2 * math.sin(a))
        for a in (math.pi / 2 * i / 14 * 0.98 for i in range(15))
    ]
    return [
        lathe("pan", x, z, pan, "bronze", 56),
        lathe("finial", x, z, tip, "bronze", 20),
    ], [lathe("glow:" + e, x, z, bowl, "shade", 56)]


def measured(f):
    """The plain emitter for a light whose room file describes its bulb, the same in every room it reaches."""
    if f.get("down"):
        return emitter(
            "AREA",
            f,
            f["high"],
            energy=f["watts"],
            shape="DISK",
            size=2 * f["size"] * IN,
        )
    return emitter(
        "POINT", f, f["high"], energy=f["watts"], shadow_soft_size=f["size"] * IN
    )


def disc(f, ceiling, watts=2 * WATTS):
    """A flat round LED panel in a thin dark ring, 13 inches across. It shines only down, which leaves the ceiling round it darker."""
    e, x, z, c = f["entity"], f["x"], f["y"], ceiling
    panel = emitter("AREA", f, c - 1.7, energy=watts, shape="DISK", size=11.8 * IN)
    lamps.setdefault(e, []).append(panel)
    ring = [(6.5, c), (6.5, c - 1.3), (6.3, c - 1.5), (6, c - 1.5), (5.9, c - 1.2)]
    face = [
        (6 * math.cos(a), 6 * math.sin(a))
        for a in (math.tau * i / 64 for i in range(64))
    ]
    return [lathe("ring", x, z, ring, "bronze", 64)], [
        quad(
            "glow:" + e,
            [(x + a, z + b, c - 1.3) for a, b in face],
            (0, 0, -1),
            "shade",
        )
    ]


def strung(f):
    """A string of small globes, one emitter to a bulb. The bridge scatters its five colors over the bulbs, so `zones` says which of them each bulb shows."""
    bulbs = [
        emitter(
            "POINT",
            {**f, "x": x, "y": z},
            y,
            energy=f["watts"],
            shadow_soft_size=1.1 * IN,
        )
        for x, z, y in f["bulbs"]
    ]
    zones[f["entity"]] = [[] for _ in range(5)]
    for o, zone in zip(bulbs, f["zones"]):
        zones[f["entity"]][zone].append(o)
    return bulbs


def elsewhere(main):
    """Every lamp the room did not build itself, as a plain emitter. The bake drops those whose light never arrives."""
    built = set(lamps)
    for f in main["fixtures"] + main.get("passing", []):
        e, icon = f["entity"], f.get("icon", "")
        # The moving backlight faces the fireplace. A fixed point source would leak into adjacent rooms.
        if e in built or not e.startswith("light.") or e == "light.living_room_tv":
            continue
        if "bulbs" in f:
            lamps[e] = strung(f)
            continue
        if "watts" in f:
            o = measured(f)
        elif icon == "mdi:pine-tree":
            o = emitter("POINT", f, 40, shadow_soft_size=16 * IN)
        else:
            o = emitter(
                "POINT",
                f,
                66 if "torchiere" in icon else 50 if "floor-lamp" in icon else 40,
                shadow_soft_size=3 * IN,
            )
        lamps.setdefault(e, []).append(o)


def switch(e, on):
    for o in lamps[e]:
        o.hide_render = not on
    if e in papers:
        papers[e][0].default_value = papers[e][1] if on else 0
