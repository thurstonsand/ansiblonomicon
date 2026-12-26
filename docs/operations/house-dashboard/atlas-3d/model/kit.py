"""Modeling helpers. Everything takes house inches: x, z on the plan, y up. Blender gets metres, z up."""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

IN = 0.0254
at = lambda x, z, y=0: Vector((x * IN, -z * IN, y * IN))
PALETTE = {
    "wall": ((0.70, 0.62, 0.50), 0.9),
    "paint": ((0.80, 0.80, 0.77), 0.5),
    "trim": ((0.84, 0.84, 0.81), 0.5),
    "ceiling": ((0.8, 0.78, 0.74), 0.9),
    "floor": ((0.53, 0.32, 0.147), 0.45),
    "ground": ((0.16, 0.2, 0.1), 1),
    "fabric": ((0.33, 0.32, 0.30), 1),
    "denim": ((0.075, 0.115, 0.17), 1),
    "rug": ((0.02, 0.085, 0.13), 1),
    "mustard": ((0.56, 0.30, 0.025), 1),
    "cream": ((0.72, 0.66, 0.55), 1),
    "blush": ((0.36, 0.20, 0.21), 1),
    "coral": ((0.62, 0.10, 0.09), 1),
    "pine": ((0.02, 0.10, 0.08), 1),
    "walnut": ((0.16, 0.075, 0.035), 0.5),
    "bench": ((0.11, 0.05, 0.03), 0.5),
    "teak": ((0.42, 0.15, 0.04), 0.45),
    "birch": ((0.66, 0.47, 0.29), 0.5),
    "oak": ((0.45, 0.27, 0.13), 0.5),
    "maple": ((0.66, 0.47, 0.27), 0.5),
    "bark": ((0.07, 0.045, 0.03), 1),
    "metal": ((0.03, 0.032, 0.035), 0.4),
    "dark": ((0.015, 0.016, 0.018), 0.3),
    "smoke": ((0.022, 0.026, 0.032), 0.15),
    "leather": ((0.02, 0.02, 0.022), 0.35),
    "white": ((0.82, 0.82, 0.80), 0.4),
    "yellow": ((0.75, 0.36, 0.02), 0.4),
    "heather": ((0.25, 0.235, 0.22), 1),
    "leaf": ((0.05, 0.14, 0.05), 1),
    "stone": ((0.24, 0.165, 0.105), 0.95),
    "stone2": ((0.32, 0.22, 0.14), 0.95),
    "stone3": ((0.17, 0.125, 0.095), 0.95),
    "stone4": ((0.27, 0.215, 0.165), 0.95),
    "mortar": ((0.05, 0.038, 0.03), 1),
    "hide": ((0.17, 0.062, 0.028), 1),
    "chrome": ((0.55, 0.56, 0.57), 0.2),
    "haze": ((0.60, 0.57, 0.53), 1),
    "frame": ((0.8, 0.79, 0.75), 0.5),
    "cut": ((0.071, 0.089, 0.1), 1),
    "canvas": ((0.6, 0.66, 0.7), 0.9),
    "quilt": ((0.17, 0.19, 0.225), 1),
    "linen": ((0.80, 0.76, 0.69), 1),
    "rose": ((0.50, 0.265, 0.225), 0.6),
    "sisal": ((0.50, 0.37, 0.23), 1),
    "ash": ((0.37, 0.29, 0.21), 0.6),
    "smoked": ((0.012, 0.012, 0.014), 0.1),
    "shade": ((0.85, 0.82, 0.76), 0.9),
}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    color, rough = PALETTE[name]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def finish(bm, name, mat, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


def turn(bm, x, z, rot):
    bmesh.ops.rotate(
        bm,
        cent=at(x, z),
        matrix=Matrix.Rotation(-math.radians(rot), 3, "Z"),
        verts=bm.verts,
    )


def box(name, x, z, w, d, y0, y1, mat, r=0, seg=2, rot=0):
    """Centred on x, z; `r` rounds the edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * w * IN, v.co.y * d * IN, v.co.z * (y1 - y0) * IN)) + at(
            x, z, (y0 + y1) / 2
        )
    if r < 0.5:
        r = 0  # a finer bevel is thinner than a light map texel
    if r:
        bmesh.ops.bevel(
            bm,
            geom=bm.edges[:],
            offset=r * IN,
            segments=seg,
            profile=0.5,
            affect="EDGES",
        )
    turn(bm, x, z, rot)
    return finish(bm, name, mat, bool(r))


def lathe(name, x, z, profile, mat, sides=24, smooth=True):
    """Spins (radius, height) pairs round a vertical axis."""
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(at(x + r * math.cos(a), z + r * math.sin(a), y))
            for a in (math.tau * i / sides for i in range(sides))
        ]
        for r, y in profile
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    for ring, r in ((rings[0], profile[0][0]), (rings[-1], profile[-1][0])):
        if 0 < r < 3:
            bm.faces.new(ring)
    return finish(bm, name, mat, smooth)


def quad(name, corners, normal, mat):
    """A single face, wound to look along `normal` (plan x, plan z, up)."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(*c)) for c in corners])
    f.normal_update()
    if f.normal.dot(Vector((normal[0], -normal[1], normal[2]))) < 0:
        f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(mat))
    return o


def oblong(x, z, w, d, r, steps=6):
    """A rectangle's outline with round corners; `r` at half its size makes an ellipse of a square."""
    return [
        (x + sx * (w / 2 - r) + r * math.cos(a), z + sz * (d / 2 - r) + r * math.sin(a))
        for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
        for a in (math.radians(90 * (q + i / steps)) for i in range(steps + 1))
    ]


def plate(name, outline, y0, y1, mat, r=0, steps=4):
    """A flat outline given height; `r` rounds its rim, top and bottom."""
    cx, cz = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))
    reach = max(math.hypot(x - cx, z - cz) for x, z in outline)
    bend = (
        [
            (r * (1 - math.sin(a)), r * (1 - math.cos(a)))
            for a in (math.pi / 2 * i / steps for i in range(steps + 1))
        ]
        if r
        else [(0, 0)]
    )
    levels = [(inset, y0 + lift) for inset, lift in bend] + [
        (inset, y1 - lift) for inset, lift in reversed(bend)
    ]
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(
                at(cx + (x - cx) * (1 - i / reach), cz + (z - cz) * (1 - i / reach), y)
            )
            for x, z in outline
        ]
        for i, y in levels
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(outline)):
            bm.faces.new(
                (a[i], a[(i + 1) % len(outline)], b[(i + 1) % len(outline)], b[i])
            )
    for ring in (rings[0], rings[-1]):
        bm.faces.new(ring)
    o = finish(bm, name, mat, True)
    o.data.set_sharp_from_angle(angle=math.radians(50))
    return o


def cushion(name, x, z, w, d, y0, y1, mat, crown=1.0, axis="y", cuts=9, tilt=0, seed=0):
    """A stuffed box. Its two `axis` faces crown; edges stay on the measured footprint."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    half = (w / 2, d / 2, (y1 - y0) / 2)
    k = {"x": 0, "z": 1, "y": 2}[axis]
    r = min(2.3, *half)
    for v in bm.verts:
        n = v.co.copy()
        a, b = [n[i] for i in range(3) if i != k]
        p = Vector(n[i] * half[i] for i in range(3))
        core = Vector(max(-half[i] + r, min(half[i] - r, p[i])) for i in range(3))
        gap = p - core
        p = core + gap.normalized() * r if gap.length > 1e-6 else p
        soft = (1 - a**4) * (1 - b**4)
        p[k] += (
            n[k] * crown + 0.28 * noise.noise(Vector((a * 1.7 + seed, b * 1.7, seed)))
        ) * soft
        if abs(n[k]) < 0.15:
            p += gap.normalized() * 0.25 if gap.length > 1e-6 else Vector()
        v.co = p * IN
    if tilt:
        bmesh.ops.rotate(
            bm,
            cent=(0, 0, -half[2] * IN),
            matrix=Matrix.Rotation(math.radians(tilt), 3, "Y"),
            verts=bm.verts,
        )
    for v in bm.verts:
        v.co += at(x, z, (y0 + y1) / 2)
    return finish(bm, name, mat, True)


def strut(name, p, q, r0, r1, mat, sides=10):
    """A round leg from p to q, each (x, z, y), tapering r0 to r1."""
    a, b = at(*p), at(*q)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(c + (u * math.cos(t) + v * math.sin(t)) * r * IN)
            for t in (math.tau * i / sides for i in range(sides))
        ]
        for c, r in ((a, r0), (b, r1))
    ]
    for i in range(sides):
        bm.faces.new(
            (
                rings[0][i],
                rings[0][(i + 1) % sides],
                rings[1][(i + 1) % sides],
                rings[1][i],
            )
        )
    for r in rings:
        bm.faces.new(r)
    return finish(bm, name, mat, True)


def ribbon(name, points, z, width, thick, mat, smooth=True):
    """A bent strip: (x, y) points joined by a smooth curve, `width` across z."""
    P = [points[0], *points, points[-1]]
    line = []
    for i in range(1, len(P) - 2):
        for k in range(6):
            t = k / 6
            line.append(
                [
                    0.5
                    * (
                        2 * P[i][j]
                        + (P[i + 1][j] - P[i - 1][j]) * t
                        + (
                            2 * P[i - 1][j]
                            - 5 * P[i][j]
                            + 4 * P[i + 1][j]
                            - P[i + 2][j]
                        )
                        * t
                        * t
                        + (3 * P[i][j] - P[i - 1][j] - 3 * P[i + 1][j] + P[i + 2][j])
                        * t**3
                    )
                    for j in (0, 1)
                ]
            )
    line.append(list(points[-1]))
    bm = bmesh.new()
    rings = []
    for i, (x, y) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        n = (-(b[1] - a[1]) / l * thick / 2, (b[0] - a[0]) / l * thick / 2)
        rings.append(
            [
                bm.verts.new(at(x + n[0] * s, z + w * width / 2, y + n[1] * s))
                for s, w in ((1, -1), (1, 1), (-1, 1), (-1, -1))
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return finish(bm, name, mat, False)


def tube(name, path, r, mat, sides=8):
    """A bent bar through (x, z, y) points."""
    return [strut(name, p, q, r, r, mat, sides) for p, q in zip(path, path[1:])]


def spun(objects, x, z, rot):
    """Turns finished pieces about a point on the plan, in plan degrees."""
    m = (
        Matrix.Translation(at(x, z))
        @ Matrix.Rotation(-math.radians(rot), 4, "Z")
        @ Matrix.Translation(-at(x, z))
    )
    for o in objects:
        o.data.transform(m)
    return objects


def mirrored(objects, x):
    """Turns pieces built against a wall that faces +x into ones on a wall that faces -x."""
    m = Matrix.Translation((2 * x * IN, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0))
    for o in objects:
        o.data.transform(m)
        o.data.flip_normals()
    return objects


def rough(o, rng, amount=0.3):
    for v in o.data.vertices:
        v.co += Vector(rng.uniform(-amount, amount) * IN for _ in range(3))
    return o
