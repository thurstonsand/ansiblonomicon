"""Three pendants on trial for the living room, built from Modern Forms' line drawings and photos, and pictures of each in place.

Run through room.py, which has the room: room.py 8 SAMPLES --pendants name,name view,view when,when"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from kit import IN, at, box, finish, lathe, material, strut

WARM = (1, 0.77, 0.52)  # 3000 K as an eye used to the evening sees it
FINISHES = {
    "brass": ((0.53, 0.36, 0.145), 1, 0.36),
    "black": ((0.012, 0.012, 0.013), 0.6, 0.42),
    "titanium": ((0.46, 0.47, 0.48), 0.8, 0.45),
}


def metal(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    color, metallic, rough = FINISHES[name]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    return m


def prism(corners, axis, mat):
    """A solid from four plan points (x, z, y) in one plane, given depth along `axis` in inches."""
    bm = bmesh.new()
    a = [bm.verts.new(at(*c)) for c in corners]
    b = [bm.verts.new(at(*(p + q for p, q in zip(c, axis)))) for c in corners]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(4):
        bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    o = finish(bm, "pendant", "white")
    o.data.materials[0] = mat
    return o


def chronos(cx, cz, y0, size, skin, light):
    """Blocks standing in a ring: metal on the faces that look out, in, up and down, sanded acrylic between."""
    n, r1 = {34: (12, 17), 50: (22, 25)}[size]
    w = 4.5
    r0 = w / 2 / math.tan(math.pi / n)
    o = []
    for i in range(n):
        t = math.tau * i / n
        c, s = math.cos(t), math.sin(t)

        def slab(pts, v0, v1, mat):
            """(radius, height) corners in the block's upright mid plane, thickened across it."""
            o.append(
                prism(
                    [
                        (cx + r * c - v0 * s, cz + r * s + v0 * c, y0 + y)
                        for r, y in pts
                    ],
                    (-(v1 - v0) * s, (v1 - v0) * c, 0),
                    mat,
                )
            )

        h, k, lip = w / 2, 0.16, 0.22
        slab([(r1 - k, 0), (r1, 0), (r1, 10), (r1 - k, 10)], -h, h, skin)
        slab([(r0, 1.6), (r0 + k, 1.6), (r0 + k, 8.6), (r0, 8.6)], -h, h, skin)
        slab([(r0, 1.6), (r1, 0), (r1, k), (r0, 1.6 + k)], -h, h, skin)
        slab([(r0, 8.6 - k), (r1, 10 - k), (r1, 10), (r0, 8.6)], -h, h, skin)
        slab(
            [(r0 + k, 1.6 + k), (r1 - k, k), (r1 - k, 10 - k), (r0 + k, 8.6 - k)],
            -h + lip,
            h - lip,
            light,
        )
    wires = {34: 4, 50: 6}[size]
    return o, [
        (cx + r0 * math.cos(t), cz + r0 * math.sin(t), y0 + 8.5)
        for t in (math.tau * round(n * i / wires) / n for i in range(wires))
    ]


# Bars seen from above, in inches from the middle, and which end is high. The 61 in repeats its four every eighth of a turn, the 34 in its four every fifth.
CHAOS = {
    61: (
        8,
        20.4,
        15,
        1.95,
        [
            ((-9.8, -25), (9.7, -25.4), 11.5, 5.5, "out"),
            ((0.5, -14.5), (6.3, -29.4), 1.4, 13.6, "down"),
            ((-10, -16), (2.8, -29), 12.4, 3, "in"),
            ((4.5, -28), (12.3, -15.6), 13.6, 1.4, "out"),
        ],
    ),
    34: (
        5,
        12.5,
        10,
        1.5,
        [
            ((-10.9, -12.6), (-1.7, -13.6), 9, 1.4, "out"),
            ((0.2, -15.3), (8.5, -14.6), 1.2, 8.8, "out"),
            ((-6.2, -9.4), (1.3, -17), 1, 7.4, "down"),
            ((-14.1, -7.9), (-3.6, -12.7), 3.2, 7, "in"),
        ],
    ),
}


def chaos(cx, cz, y0, size, skin, light):
    """Square bars tumbling round a ring, each lit along one face."""
    turns, _, _, w, bars = CHAOS[size]
    o, axes = [], []
    for k in range(turns):
        t = math.tau * k / turns
        c, s = math.cos(t), math.sin(t)
        for (ax, az), (bx, bz), ya, yb, face in bars:
            p = Vector((ax * c - az * s, ax * s + az * c, ya))
            q = Vector((bx * c - bz * s, bx * s + bz * c, yb))
            d = (q - p).normalized()
            m = (p + q) / 2
            out = Vector((m.x, m.y, 0)).normalized()
            look = {"out": out, "in": -out, "down": Vector((0, 0, -1))}[face]
            u = (look - d * look.dot(d)).normalized()
            v = d.cross(u)

            def bar(p, q, half, near, far, mat):
                corners = [
                    Vector((cx, cz, y0)) + e + v * h + u * near
                    for e, h in ((p, -half), (q, -half), (q, half), (p, half))
                ]
                o.append(prism([tuple(e) for e in corners], u * (far - near), mat))

            bar(p, q, w / 2, -w / 2, w / 2, skin)
            bar(
                p + d * 0.14,
                q - d * 0.14,
                w / 2 - 0.12,
                w / 2 - 0.05,
                w / 2 + 0.03,
                light,
            )
            axes.append((p, q))
    wires = []
    for i in range({34: 5, 61: 8}[size]):
        t = math.tau * (i + 0.5) / {34: 5, 61: 8}[size]
        r = {34: 11.5, 61: 19}[size]
        want = Vector((r * math.cos(t), r * math.sin(t), 10))
        near = min(
            (p.lerp(q, f / 10) for p, q in axes for f in range(1, 10)),
            key=lambda e: (e - want).length,
        )
        wires.append((cx + near.x, cz + near.y, y0 + near.z))
    return o, wires


# Long lit edges in the maker's front view: (along, across) from the middle in inches, and whether that edge hangs low or stands high.
PANELS = [
    ((-24.15, -0.2), (-16.26, 4.26), "low"),
    ((-11.13, 3.13), (-2.15, 2.1), "low"),
    ((-1.28, 3.08), (7.74, 1.69), "low"),
    ((7.08, 1.95), (13.49, 4.97), "low"),
    ((-18.82, 1.28), (-11.28, 4.82), "high"),
    ((-7.28, 4.31), (1.85, 2.82), "high"),
    ((4.26, 3.79), (13.23, 2.67), "high"),
    ((11.79, 0.46), (19.49, 4.97), "high"),
]


def konstrukt(cx, cz, y0, size, skin, light):
    """Eight thin panels leaning two ways through one line, their long edges lit. It hangs along z, parallel to the TV and the couch's back."""
    o = []
    for i, ((ax, av), (bx, bv), side) in enumerate(PANELS):
        roll = math.radians(45 + (i % 4 - 1.5) * 1.6)
        sign = -1 if side == "low" else 1
        # in the panel's own plane: a along the fixture, b from its middle line toward the front edge
        a, b = Vector((ax, av * 1.414)), Vector((bx, bv * 1.414))
        e = (b - a).normalized()
        back = Vector((e.y, -e.x)) * 7.6
        if back.y > 0:
            back = -back
        normal = Vector((-sign * math.sin(roll), 0, math.cos(roll)))

        def place(p):
            return Vector(
                (
                    cx + p.y * math.cos(roll),
                    cz + p.x,
                    y0 + 5.06 + sign * p.y * math.sin(roll),
                )
            )

        thick = 0.36
        inward = back.normalized() * 0.2
        o.append(
            prism(
                [
                    tuple(place(p) - normal * thick / 2)
                    for p in (
                        a + inward,
                        b + inward,
                        b + back - inward,
                        a + back - inward,
                    )
                ],
                normal * thick,
                skin,
            )
        )
        for near, far in ((a, b), (a + back, b + back)):
            step = inward if near is a else -inward
            o.append(
                prism(
                    [
                        tuple(place(p) - normal * thick / 2)
                        for p in (near, far, far + step, near + step)
                    ],
                    normal * thick,
                    light,
                )
            )
    return o, [(cx + d, cz + s * 5.7, y0 + 6.5) for s in (-1, 1) for d in (-1.2, 1.2)]


# maker's delivered lumens and share sent upward, from the published IES files
PENDANTS = {
    "chronos-50": (chronos, 50, "brass", 2696, 0.52),
    "chronos-34": (chronos, 34, "brass", 2282, 0.49),
    "konstrukt-48": (konstrukt, 48, "black", 2064, 0.50),
    "konstrukt-48-titanium": (konstrukt, 48, "titanium", 2064, 0.50),
    "chaos-61": (chaos, 61, "brass", 3720, 0.33),
    "chaos-34": (chaos, 34, "brass", 2407, 0.33),
    "chaos-61-black": (chaos, 61, "black", 3720, 0.33),
}


def escape(objects, light, albedo):
    """Follows light off the lit faces: the share that gets out of the fixture, and the share of that heading up."""
    trees, lit = [], []
    for o in objects:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        trees.append((BVHTree.FromBMesh(bm), o.data.materials[0] is light))
        if trees[-1][1]:
            for f in bm.faces:
                lit.append(
                    (
                        [v.co.copy() for v in f.verts],
                        f.normal.copy(),
                        f.calc_area(),
                    )
                )
        bm.free()
    rng = random.Random(1)
    area = sum(a for *_, a in lit)
    out = up = 0
    tries = 9000

    def leave(n):
        while True:
            d = Vector(rng.gauss(0, 1) for _ in range(3)).normalized() + n
            if d.length > 1e-3:
                return d.normalized()

    for vs, n, _ in rng.choices(lit, [a for *_, a in lit], k=tries):
        f, g = rng.random(), rng.random()
        p = vs[0].lerp(vs[1], f).lerp(vs[3].lerp(vs[2], f), g)
        weight, d = 1, leave(n)
        for _ in range(6):
            hits = [
                (h[3], h[0], h[1], glow)
                for tree, glow in trees
                if (h := tree.ray_cast(p + d * 2e-4, d))[0] is not None
            ]
            if not hits:
                out += weight
                up += weight * (d.z > 0)
                break
            _, p, n, glow = min(hits, key=lambda h: h[0])
            n = -n if n.dot(d) > 0 else n
            weight *= 0.8 if glow else albedo
            d = leave(n)
    # buried faces are part of the area and simply never get out
    return area, out / tries, up / out


def hang(name, x, z, bottom, ceiling):
    build, size, finish_name, lumens, wants_up = PENDANTS[name]
    skin = metal(finish_name)
    light = bpy.data.materials.new("acrylic")
    light.use_nodes = True
    b = light.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.85, 0.82, 1)
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Emission Color"].default_value = (*WARM, 1)
    b.inputs["Emission Strength"].default_value = 0
    parts, tops = build(x, z, bottom, size, skin, light)
    area, gets_out, up = escape(
        parts, light, {"brass": 0.5, "black": 0.05, "titanium": 0.5}[finish_name]
    )
    watts = lumens / 683
    power = watts / (math.pi * area * gets_out)
    print(
        f"line {name}: {len(parts)} parts, lit {area:.2f} m2, {gets_out:.0%} gets out, {up:.0%} upward (maker {wants_up:.0%}), radiance {power:.1f}"
    )
    lo = [
        min((o.matrix_world @ v.co)[i] for o in parts for v in o.data.vertices) / IN
        for i in range(3)
    ]
    hi = [
        max((o.matrix_world @ v.co)[i] for o in parts for v in o.data.vertices) / IN
        for i in range(3)
    ]
    print(
        "line   size",
        [round(h - q, 1) for q, h in zip(lo, hi)],
        "bottom",
        round(lo[2], 1),
    )
    if build is konstrukt:
        canopy = box("canopy", x, z, 5.9, 12, -1, 0, "white")
        reach = 4.6
    else:
        canopy = lathe(
            "canopy",
            x,
            z,
            [(0.05, -1), (5.9, -1), (5.9, -0.7), (4.6, -0.6), (4.6, 0)],
            "white",
            48,
        )
        reach = 3.4
    canopy.data.materials[0] = skin
    for v in canopy.data.vertices:
        v.co.z += ceiling(-v.co.y / IN) * IN
    parts.append(canopy)
    for a, c, y in tops:
        away = Vector((a - x, c - z)).normalized() * reach
        if build is konstrukt:
            away = Vector((a - x, math.copysign(4.6, c - z)))
        end = (x + away.x, z + away.y)
        parts.append(
            strut(
                "cable",
                (a, c, y),
                (*end, ceiling(end[1]) - 0.9),
                0.045,
                0.045,
                "heather",
                6,
            )
        )
    return parts, b.inputs["Emission Strength"], power


def hashed(a, b):
    v = np.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - np.floor(v)


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def picture(name, x0, z0, w, d, color):
    """Paints a material by where it is on the plan, as the page's shaders do."""
    k = 6
    z, x = np.mgrid[0 : int(d * k), 0 : int(w * k)] / k
    rgb = color(x + x0, z + z0)
    im = bpy.data.images.new(
        name, rgb.shape[1], rgb.shape[0], float_buffer=True, is_data=True
    )
    im.pixels.foreach_set(
        np.concatenate([rgb, np.ones((*rgb.shape[:2], 1))], -1)
        .astype(np.float32)
        .ravel()
    )
    m = material(name)
    t = m.node_tree
    where, fit, tex = (
        t.nodes.new("ShaderNode" + n) for n in ("NewGeometry", "Mapping", "TexImage")
    )
    tex.image = im
    fit.inputs["Location"].default_value = (-x0 / w, -z0 / d, 0)
    fit.inputs["Scale"].default_value = (1 / (IN * w), -1 / (IN * d), 0)
    t.links.new(where.outputs["Position"], fit.inputs["Vector"])
    t.links.new(fit.outputs[0], tex.inputs[0])
    t.links.new(tex.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])


def planks(x, z):
    row = np.floor(z / 3.24)
    board = np.floor((x / 12 + hashed(row, 3.0) * 7) / 5)
    shade = 0.86 + 0.24 * hashed(row, board)
    shade *= 1 + 0.05 * np.sin(z * 9 + 3 * np.sin(x * 0.05 + row))
    edge = np.abs(z / 3.24 - row - 0.5) * 2
    shade *= 1 - 0.35 * step(0.93, 1, edge)
    return np.array((0.53, 0.32, 0.147)) * shade[..., None]


def arches(x, z):
    r = np.minimum(
        np.hypot(np.maximum(x - 693, 0), z - 282),
        np.hypot(np.maximum(786 - x, 0), z - 282),
    )
    c = np.broadcast_to(np.array((0.022, 0.095, 0.15)), (*r.shape, 3)).copy()
    for edge, color in (
        (41, (0.075, 0.20, 0.29)),
        (33, (0.24, 0.38, 0.47)),
        (24, (0.45, 0.33, 0.38)),
        (18, (0.58, 0.25, 0.26)),
        (11, (0.42, 0.13, 0.15)),
        (4.8, (0.17, 0.05, 0.075)),
    ):
        c[r < edge] = color
    return c * (0.86 + 0.28 * hashed(np.floor(x * 1.6), np.floor(z * 1.6)))[..., None]


VIEWS = {  # where from, where to (x, z, y), lens
    "room": ((872, 358, 64), (738, 262, 86), 17),
    "hearth": ((664, 318, 64), (800, 262, 84), 17),
    "side": ((655, 292, 78), (769, 285, 101), 40),
    "under": ((716, 338, 58), (769, 285, 104), 30),
}


def show(S, shell, keep, glows, lamps, switch, sky, ceiling, loose):
    names, views, times = (a.split(",") for a in S["pendants"])
    for o in glows:
        o.hide_render = False
    (robot,) = loose
    robot.hide_render = False
    robot.location = at(656, 361, 0.3)
    picture("floor", 610, 178, 320, 200, planks)
    picture("rug", 656, 220, 168, 124, arches)
    box("tv", 645, 281, 2.4, 66, 69, 107, "dark")
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    S.collection.objects.link(sun)
    sun.data.angle = math.radians(0.6)
    sun.rotation_euler = Vector((-0.45, 0.72, 0.62)).to_track_quat("Z", "Y").to_euler()
    c = bpy.data.cameras.new("c")
    cam = bpy.data.objects.new("c", c)
    S.collection.objects.link(cam)
    S.camera = cam
    c.clip_start = 0.05
    S.render.resolution_x, S.render.resolution_y = 1500, 1000
    S.cycles.max_bounces = S.cycles.diffuse_bounces = 9
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    os.makedirs("model/out", exist_ok=True)
    for name in names:
        parts, power, full = hang(name, 769, 285, 96, ceiling)
        for when in times:
            day = when == "day"
            power.default_value = 0 if day else full
            sun.data.energy = 5 if day else 0
            sky.inputs[0].default_value = (
                (0.62, 0.78, 1, 1) if day else (0.05, 0.08, 0.2, 1)
            )
            sky.inputs[1].default_value = 1.6 if day else 0.004
            S.view_settings.exposure = 2.9 if day else 4.9
            for view in views:
                p, q, lens = VIEWS[view]
                cam.location = at(*p)
                cam.rotation_euler = (
                    (at(*q) - cam.location).to_track_quat("-Z", "Y").to_euler()
                )
                c.lens = lens
                S.render.filepath = os.path.abspath(
                    f"model/out/{name}.{view}.{when}.png"
                )
                bpy.ops.render.render(write_still=True)
        for o in parts:
            bpy.data.objects.remove(o)
