"""The cat and the dog, one model for each place they like to lie. Built in inches as (right, back, up) from the middle of the seat as you face it, and lit live, because they come and go; pets.js decides when."""

import random

from kit import *

WHITE, TABBY, STRIPE = (0.80, 0.75, 0.67), (0.165, 0.12, 0.08), (0.05, 0.038, 0.03)
GREY, BLACK, PINK, EAR = (
    (0.36, 0.33, 0.29),
    (0.018, 0.017, 0.017),
    (0.72, 0.34, 0.30),
    (0.50, 0.30, 0.25),
)
SILVER, SOOT, UMBER = (0.19, 0.18, 0.17), (0.016, 0.015, 0.016), (0.075, 0.045, 0.03)
mix = lambda a, b, t: tuple(p + (q - p) * min(1, max(0, t)) for p, q in zip(a, b))
ramp = lambda a, b, v: min(1, max(0, (v - a) / (b - a)))


def blob(shapes, fine, soften, goal):
    """Joins balls and limbs into one skin of about `goal` triangles. Each shape is (center, radii) or (end, end, radius, radius)."""
    bm = bmesh.new()
    for shape in shapes:
        if len(shape) == 2:
            c, r = shape
            bmesh.ops.create_uvsphere(
                bm,
                u_segments=28,
                v_segments=18,
                radius=1,
                matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)),
            )
            continue
        p, q, r0, r1 = Vector(shape[0]), Vector(shape[1]), *shape[2:]
        for i in range(9):
            t = i / 8
            bmesh.ops.create_uvsphere(
                bm,
                u_segments=16,
                v_segments=10,
                radius=r0 + (r1 - r0) * t,
                matrix=Matrix.Translation(p.lerp(q, t)),
            )
    me = bpy.data.meshes.new("skin")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("skin", me)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    for kind, settings in (
        ("REMESH", {"mode": "VOXEL", "voxel_size": fine}),
        ("SMOOTH", {"factor": 0.5, "iterations": soften}),
        ("DECIMATE", {"ratio": 0}),
    ):
        m = o.modifiers.new(kind, kind)
        for k, v in settings.items():
            setattr(m, k, v)
        if kind == "DECIMATE":
            m.ratio = min(1, goal / (2 * len(o.data.polygons)))
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier=m.name)
    return o


def painted(o, color):
    """Colors each vertex by where it is."""
    for p in o.data.polygons:
        p.use_smooth = True
    c = o.data.color_attributes.new("fur", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(o.data.vertices):
        c.data[i].color = (*color(v.co), 1)
    o.data.color_attributes.active_color = c
    return o


def ball(center, radii, color, u=14, v=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=u,
        v_segments=v,
        radius=1,
        matrix=Matrix.Translation(center) @ Matrix.Diagonal((*radii, 1)),
    )
    o = finish(bm, "part", "cream", True)
    return painted(o, color if callable(color) else lambda _: color)


def cat_body():
    o = blob(
        [
            ((-3.4, 2.4, 2.3), (-0.8, 4.3, 2.5), 2.0, 2.5),
            ((-0.8, 4.3, 2.5), (2.4, 4.1, 2.6), 2.5, 2.7),
            ((2.4, 4.1, 2.6), (4.7, 2.0, 2.5), 2.7, 2.6),
            ((4.7, 2.0, 2.5), (5.0, -0.8, 2.3), 2.6, 2.4),
            ((0.8, 1.4, 1.7), (3.6, 3.0, 1.7)),
            ((3.7, -0.5, 3.2), (3.0, 2.7, 1.9)),  # the upper thigh
            ((3.9, -2.9, 2.6), (0.2, -3.9, 2.0), 1.15, 0.85),
            ((0.2, -3.9, 2.0), (-0.9, -3.8, 2.2), 0.85, 0.9),
            ((0.6, -2.6, 1.0), (-2.3, -4.1, 1.1), 0.9, 0.85),
            (
                (-1.2, 1.6, 2.5),
                (-1.3, -2.7, 2.0),
                1.05,
                0.8,
            ),  # one arm down to the paws
            ((-1.3, -2.7, 2.0), (-0.7, -3.4, 2.9), 0.8, 0.85),
            (
                (-3.0, 3.5, 3.5),
                (-2.7, 2.3, 4.4),
                1.15,
                1.0,
            ),  # the other bent on her chest
            ((-2.7, 2.3, 4.4), (-1.2, 1.7, 4.2), 0.95, 0.9),
        ],
        0.2,
        5,
        8500,
    )
    for v in o.data.vertices:
        v.co += v.normal * 0.16 * noise.noise(v.co * 2.6)
    o.data.update()

    def fur(p):
        x, y, z = p
        ragged = 0.9 * noise.noise(p * 1.1) + 0.35 * noise.noise(p * 3.7)
        around = math.atan2(y + 0.6, x - 1.4)
        out = math.hypot(x - 1.4, y + 0.6)
        thigh = math.hypot((x - 3.3) / 2.9, (y + 0.9) / 2.5)
        # her back and flank, from behind the shoulder round to the rump
        back = min(
            ramp(1.0, 1.5, x + 0.3 * (y - 4) + 0.6 * ragged),
            ramp(2.3, 2.8, out + 0.4 * ragged),
            ramp(0.98, 1.08, thigh + 0.08 * ragged) if y < 3 else 1,
        )
        if y < -2.6 and z > 1.6 and x < 4.6:
            back = 0
        collar = ramp(-3.3, -4.1, x + 0.4 * ragged) * ramp(2.7, 3.4, y)
        bars = math.sin(around * 21 + 2.4 * noise.noise(p * 0.7)) + 0.7 * ragged
        coat = mix(TABBY, STRIPE, ramp(-0.1, 0.55, bars))
        coat = mix(
            coat,
            (0.24, 0.135, 0.065),
            0.5 * ramp(0.1, 0.5, noise.noise(p * 0.55 + Vector((4, 0, 0)))),
        )
        cream = mix(WHITE, (0.66, 0.56, 0.44), ramp(0.0, 0.6, noise.noise(p * 0.8)))
        return mix(cream, coat, max(back, 0.8 * collar))

    return painted(o, fur)


def cat_head():
    """Built upright, as (across, crown, nose), then turned to lie on the seat and look up."""
    ears = []
    for s in (-1, 1):
        for i in range(9):
            t = i / 8
            r = 0.98 * (1 - t) + 0.12
            ears.append(((s * (1.18 + 0.55 * t), 1.1 + 1.6 * t, 0.05), (r, r, 0.32)))
    skull = blob(
        [
            ((0, 0, 0), (2.05, 1.75, 1.7)),
            ((0, 0.35, 0.75), (1.25, 1.1, 1.05)),
            *(((s * 0.95, -0.55, 0.65), (1.15, 1.0, 1.05)) for s in (-1, 1)),
            *(((s * 0.42, -0.86, 1.6), (0.58, 0.46, 0.5)) for s in (-1, 1)),
            ((0, -0.4, 1.4), (0.5, 0.62, 0.72)),
            ((0, -1.3, 1.25), (0.6, 0.42, 0.55)),
            *ears,
        ],
        0.1,
        4,
        5500,
    )

    def fur(p):
        x, y, z = p
        side = abs(x)
        ragged = 0.5 * noise.noise(p * 2.3) + 0.2 * noise.noise(p * 6)
        if y > 1.45 and side > 0.7:
            inner = ramp(
                0.95,
                0.6,
                abs(side - 1.18 - 0.28 * (y - 1.15))
                / max(0.15, 0.98 - 0.45 * (y - 1.15)),
            )
            if z > 0.12:
                return mix(TABBY, EAR, inner)
            return mix(TABBY, STRIPE, 0.4)
        # a white blaze up from the muzzle, narrowing between the eyes
        blaze = 0.95 - 0.8 * ramp(-0.5, 0.9, y)
        mask = min(
            ramp(-0.12, 0.14, side - blaze + 0.25 * ragged),
            ramp(-1.0, -0.5, y + 0.35 * side - 0.4 + 0.3 * ragged),
        )
        if y > 1.0:
            mask = 1
        bars = math.sin(side * 9 + 0.6) if y > 0.75 else math.sin(y * 9 + side * 3)
        coat = mix(TABBY, STRIPE, ramp(0.1, 0.7, bars + ragged) * 0.85)
        c = mix(WHITE, coat, mask)
        for s in (-1, 1):
            d = math.hypot((x - s * 0.93) / 0.56, (y - 0.16) / 0.46)
            if z > 0.8:
                c = mix(c, STRIPE, ramp(1.25, 0.95, d))
        if side < 0.07 and -1.05 < y < -0.75 and z > 1.7:
            c = mix(c, PINK, 0.6)
        return c

    painted(skull, fur)
    parts = [skull]
    for s in (-1, 1):
        center = Vector((s * 0.9, 0.16, 1.13))
        gaze = Vector((s * 0.16, 0, 1)).normalized()

        def iris(p, center=center, gaze=gaze):
            d = (p - center).normalized()
            off = d - gaze * d.dot(gaze)
            if d.dot(gaze) < 0.3:
                return BLACK
            pupil = math.hypot(off.x / 0.3, off.y / 0.42)
            rim = off.length
            return (
                BLACK
                if pupil < 1
                else mix((0.44, 0.42, 0.10), BLACK, ramp(0.78, 0.92, rim))
            )

        parts.append(ball(center, (0.52, 0.44, 0.52), iris, 36, 26))
    parts.append(ball((0, -0.55, 2.12), (0.27, 0.19, 0.17), PINK))
    for s in (-1, 1):
        for i in range(4):
            a = Vector((s * 0.7, -0.75 - 0.12 * i, 1.85))
            b = a + Vector((s * 2.0, 0.55 - 0.42 * i, 0.35))
            bm = bmesh.new()
            f = [
                bm.verts.new(v)
                for v in (a + Vector((0, 0.02, 0)), a - Vector((0, 0.02, 0)), b)
            ]
            bm.faces.new(f)
            parts.append(
                painted(finish(bm, "whisker", "cream"), lambda _: (0.85, 0.83, 0.78))
            )
    crown = Vector((-0.97, -0.12, 0.05)).normalized()
    nose = Vector((0.1, -0.3, 0.95))
    nose = (nose - crown * nose.dot(crown)).normalized()
    pose = Matrix((crown.cross(nose), crown, nose)).transposed().to_4x4()
    for o in parts:
        o.data.transform(Matrix.Translation((-4.75, 0.35, 2.5)) @ pose)
    return parts


def cat_tail():
    """Ringed, black at the tip, wrapped forward round her feet."""
    path = [
        (5.9, -1.4, 1.9),
        (5.7, -3.4, 1.4),
        (4.2, -5.0, 1.15),
        (2.0, -5.9, 1.1),
        (-0.4, -6.2, 1.1),
        (-2.2, -5.9, 1.2),
        (-3.1, -5.0, 1.5),
        (-2.8, -4.2, 2.1),
    ]
    flat, rise = (
        curve([(a, b) for a, b, _ in path], 9),
        curve([(0, c) for *_, c in path], 9),
    )
    line = [Vector((a, b, c)) for (a, b), (_, c) in zip(flat, rise)]
    n = len(line)
    rng = random.Random(8)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(line):
        t = i / (n - 1)
        d = (line[min(n - 1, i + 1)] - line[max(0, i - 1)]).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        r = (0.95 - 0.1 * t) * min(1, math.sqrt(max(0.01, (1 - t) * 9)))
        rings.append(
            [
                bm.verts.new(
                    p
                    + (u * math.cos(a) + w * math.sin(a)) * r * rng.uniform(0.94, 1.06)
                )
                for a in (math.tau * k / 14 for k in range(14))
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for k in range(14):
            bm.faces.new((a[k], a[(k + 1) % 14], b[(k + 1) % 14], b[k]))
    bm.faces.new(rings[-1])
    o = finish(bm, "tail", "cream", True)

    def fur(p):
        t = min(range(n), key=lambda i: (line[i] - p).length) / (n - 1)
        if t > 0.86:
            return BLACK
        ring = math.sin(t * 38 + 1.2 * noise.noise(p * 2))
        return mix(mix(TABBY, GREY, ramp(0.1, 0.5, t)), BLACK, ramp(-0.1, 0.3, ring))

    return painted(o, fur)


def mochi_in_armchair(x, z):
    """Curled on his side in the Poäng at x, z, which looks toward +z."""
    parts = [cat_body(), *cat_head(), cat_tail()]
    pads = [
        ((-0.75, -4.55, 2.4), (0.34, 0.2, 0.28)),
        ((-1.25, -4.4, 2.75), (0.16, 0.12, 0.15)),
        ((-0.95, -4.35, 3.0), (0.16, 0.12, 0.15)),
        ((-2.75, -4.75, 1.3), (0.32, 0.2, 0.26)),
        ((-0.45, -4.0, 3.45), (0.3, 0.2, 0.22)),
    ]
    parts += [ball(c, r, PINK, 10, 8) for c, r in pads]
    # the seat falls toward the back of the chair
    seat = Matrix.Translation(at(x, z + 4.4, 15.2)) @ Matrix.Rotation(
        math.radians(-8), 4, "X"
    )
    return settled("pet-mochi-armchair", parts, seat)


def settled(name, parts, place):
    """Joins a pet's parts and puts it in its spot. The page finds it by name: pet, who, where."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = parts[0]
    o.data.materials.clear()
    o.data.materials.append(material("cream"))
    o.data.transform(place @ Matrix.Scale(IN, 4))
    o.name = name
    o.hide_render = True
    o.data.calc_loop_triangles()
    print("line", name, len(o.data.loop_triangles), "triangles")
    return o


def merle(p):
    """Chance's coat: black, broken by silver patches, with the lie of the hair in it."""
    patch = noise.noise(p * 0.42 + Vector((1, 7, 3))) + 0.55 * noise.noise(p * 1.1)
    hair = noise.noise(Vector((p.x * 1.2, p.y * 4.5, p.z * 4.5)))
    return mix(
        mix(SOOT, SILVER, ramp(-0.12, 0.42, patch + 0.35 * hair)),
        SOOT,
        0.35 * ramp(0, 0.5, -hair),
    )


def dog_body():
    o = blob(
        [
            ((-6.5, 1.6, 4.0), (4.1, 4.2, 4.1)),
            ((-6, 1.9, 4.2), (2, 2.7, 4.0), 4.0, 3.7),
            ((2, 2.7, 4.0), (10.5, 2.0, 4.6), 3.7, 4.7),
            ((12, 0.6, 4.3), (4.6, 4.7, 4.5)),
            ((-4.4, -1.0, 3.6), (4.3, 3.3, 3.2)),
            ((-2.4, -2.4, 2.6), (-9.0, -0.4, 2.1), 1.8, 1.05),
            ((-9.0, -0.4, 2.1), (-10.0, -3.2, 1.0), 1.05, 0.95),
            ((-10.1, -3.9, 0.95), (1.15, 1.45, 0.9)),
            ((-6, 1, 1.4), (-11.6, 0.6, 1.3), 1.4, 1.0),
            ((-11.6, 0.6, 1.3), (-13.4, -2.4, 0.95), 1.0, 0.9),
            ((-13.7, -3.1, 0.9), (1.1, 1.45, 0.85)),
            ((11.6, 0.4, 5.4), (9.6, -3.2, 5.0), 3.8, 3.0),
            ((14.6, -1.0, 2.6), (17.2, -3.2, 1.6), 2.1, 1.25),
            ((17.2, -3.2, 1.6), (20.6, -6.4, 1.0), 1.25, 1.0),
            ((21.3, -7.2, 0.95), (1.25, 1.55, 0.9)),
            ((12.4, -2.5, 2.2), (14.6, -6.4, 1.05), 1.7, 1.05),
            ((15.1, -7.3, 0.95), (1.2, 1.5, 0.9)),
            ((-8.4, -1.4, 0.9), (-5.4, -3.4, 0.8), 0.75, 0.85),
            ((-5.4, -3.4, 0.8), (-2.6, -4.7, 0.7), 0.85, 0.25),
        ],
        0.25,
        5,
        9000,
    )
    for v in o.data.vertices:
        v.co += v.normal * 0.14 * noise.noise(v.co * 1.9)
    o.data.update()
    toes = ((-10.1, -3.9), (-13.7, -3.1), (21.3, -7.2), (15.1, -7.3))

    def fur(p):
        x, y, z = p
        ragged = 0.8 * noise.noise(p * 0.9) + 0.3 * noise.noise(p * 3)
        c = merle(p)
        # brown stockings behind; white ones, freckled, in front
        c = mix(c, UMBER, ramp(-7.6, -9.0, x + 0.6 * ragged) * ramp(3.6, 2.6, z))
        if x > 13 and y < -3 and z < 2.6:
            freckles = ramp(0.05, 0.3, noise.noise(p * 2.8))
            sock = ramp(-4.6, -5.8, y + 0.8 * ragged)
            c = mix(mix(c, UMBER, 0.7), mix(WHITE, UMBER, freckles), sock)
        for a, b in toes:
            d = abs((x - a) * 2.4 % 1 - 0.5)
            if math.hypot(x - a, y - b + 1.1) < 0.9:
                c = mix(c, SOOT, ramp(0.36, 0.48, d))
        if z < 1.9 and -6.2 < x < -1.5 and y < -2.9:
            c = mix(c, WHITE, ramp(-5.2, -4.6, x + 0.5 * ragged))  # the tip of his tail
        flank = math.hypot((x - 0.6) / 1.9, (z - 3.0) / 1.9)
        if y < 1:
            c = mix(c, (0.42, 0.22, 0.19), ramp(1.1, 0.6, flank + 0.25 * ragged))
            c = mix(
                c,
                WHITE,
                ramp(1.2, 0.8, math.hypot(x + 0.2, (z - 1.0) * 1.2) + 0.3 * ragged),
            )
        bib = math.hypot((x - 14.6) / 1.9, (z - 3.2) / 2.4)
        if y < -2:
            c = mix(c, WHITE, ramp(1.1, 0.75, bib + 0.25 * ragged))
        return c

    return painted(o, fur)


def dog_head():
    """Built upright, as (across, crown, nose), then laid on the edge of the seat."""

    def flap(points, flat):
        o = []
        for (p, r), (q, t) in zip(points, points[1:]):
            for i in range(7):
                k = i / 6
                size = r + (t - r) * k
                o.append((Vector(p).lerp(Vector(q), k), tuple(size * f for f in flat)))
        return o

    pair = lambda c, r: [((s * c[0], c[1], c[2]), r) for s in (-1, 1)]
    skull = blob(
        [
            ((0, 0.1, -0.3), (2.75, 2.35, 3.0)),
            ((0, 0.2, 1.8), (2.1, 1.75, 1.8)),
            ((0, -0.5, 3.0), (0, -0.8, 7.2), 1.9, 1.45),
            ((0, -1.6, 2.4), (0, -1.75, 6.4), 1.35, 0.95),
            *pair((1.4, -0.9, 0.9), (1.6, 1.6, 2.1)),
            *pair((0.8, -1.3, 5.2), (0.85, 1.0, 2.1)),
            *pair((1.1, 1.25, 2.5), (0.7, 0.55, 0.8)),
            ((0, -0.5, 7.9), (1.1, 1.0, 0.9)),
            *flap(
                [
                    ((2.0, 1.3, -0.8), 1.2),
                    ((3.7, 2.1, -0.9), 1.65),
                    ((5.0, 0.7, -0.4), 1.35),
                    ((4.8, -1.0, 0.3), 0.6),
                ],
                (1, 1, 0.24),
            ),
            *flap(
                [
                    ((-2.1, 1.4, -0.8), 1.2),
                    ((-3.0, 0.2, -0.5), 1.5),
                    ((-3.4, -1.9, 0.1), 0.9),
                ],
                (0.3, 1, 1),
            ),
        ],
        0.14,
        5,
        6500,
    )

    def fur(p):
        x, y, z = p
        side = abs(x)
        c = mix(merle(p + Vector((9, 2, 0))), SOOT, 0.25)
        if z > 3:
            c = mix(c, mix(SOOT, UMBER, 0.6), ramp(3, 6.5, z) * 0.75)
        if y < -1.7 and z > 3:
            c = mix(c, SILVER, 0.6 * ramp(-1.7, -2.3, y + 0.5 * noise.noise(p * 3)))
        if x > 2.6:
            inner = math.hypot((x - 4.1) / 1.25, (y - 1.0) / 1.5)
            c = mix(SOOT, UMBER, 0.4)
            if z > -0.85 + 0.25 * max(0, x - 3.7):
                c = mix(
                    c,
                    (0.52, 0.31, 0.26),
                    ramp(1.05, 0.6, inner + 0.3 * noise.noise(p * 2)),
                )
        elif x < -2.75:
            c = mix(SOOT, UMBER, 0.3)
        # eyes shut
        lid = y - 0.72 + 0.5 * (side - 1.35) ** 2
        if z > 2.2 and abs(side - 1.35) < 0.75:
            c = mix(c, BLACK, ramp(0.24, 0.08, abs(lid)))
        # the line of his mouth
        if z > 3.6 and side > 0.4:
            c = mix(c, BLACK, 0.8 * ramp(0.2, 0.05, abs(y + 1.75 + 0.05 * (z - 6))))
        return c

    parts = [
        painted(skull, fur),
        ball((0, -0.2, 8.45), (0.82, 0.62, 0.6), lambda p: (0.03, 0.03, 0.033), 20, 14),
    ]
    parts += [
        ball((s * 0.36, -0.25, 8.95), (0.17, 0.13, 0.13), BLACK, 10, 8) for s in (-1, 1)
    ]
    nose = Vector((-3.9, -9.3, -2.7)).normalized()
    crown = Vector((-0.16, 0, 1))
    crown = (crown - nose * crown.dot(nose)).normalized()
    pose = Matrix((crown.cross(nose), crown, nose)).transposed().to_4x4()
    for o in parts:
        o.data.transform(Matrix.Translation((8.6, -4.7, 4.9)) @ pose)
    return parts


def collar():
    """A webbing band with a gold buckle, round the root of his neck."""
    way = Vector((-2.0, -3.6, -0.4)).normalized()
    up = (Vector((0.3, 0, 1)) - way * way.dot(Vector((0.3, 0, 1)))).normalized()
    side = way.cross(up)
    middle = Vector((10.9, -0.9, 5.3))
    n = 40
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(middle + (up * math.cos(t) + side * math.sin(t)) * r + way * w)
            for t in (math.tau * i / n for i in range(n))
        ]
        for r, w in ((3.5, -0.5), (3.78, -0.5), (3.72, 0.5), (3.4, 0.5))
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    band = painted(
        finish(bm, "collar", "cream", True),
        lambda p: mix(
            (0.10, 0.075, 0.04),
            (0.045, 0.04, 0.025),
            ramp(-0.05, 0.05, noise.noise(p * 2)),
        ),
    )
    o = [band]
    t = math.radians(-38)
    out = up * math.cos(t) + side * math.sin(t)
    along = way.cross(out)
    c = middle + out * 3.85
    corners = [
        c + along * a * 0.95 + way * b * 0.75
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            segments=8,
            radius1=0.13,
            radius2=0.13,
            depth=(q - p).length + 0.2,
            matrix=Matrix.Translation((p + q) / 2)
            @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )
        o.append(
            painted(finish(bm, "buckle", "cream", True), lambda _: (0.72, 0.55, 0.16))
        )
    return o


def chance_on_couch(x, z):
    """Asleep across two cushions of the couch, which looks toward -x; x, z is the seam between them."""
    seat = Matrix.Translation(at(x, z, 18.9)) @ Matrix.Rotation(
        math.radians(-90), 4, "Z"
    )
    return settled("pet-chance-couch", [dog_body(), *dog_head(), *collar()], seat)
