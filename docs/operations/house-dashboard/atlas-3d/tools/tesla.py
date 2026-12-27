"""Readies the Tesla: takes wintrez's "Tesla M3 model" (https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705, CC BY 4.0), fits it to the maker's dimensions, drops its plates, tires and wheels, thins it, and writes model/cars/tesla.npz.
tools/bpy/bin/python tools/tesla.py MODEL.glb

Like the Beetle, it is in inches back from the nose, to the car's right, and off the ground."""

import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

LONG, WIDE, HIGH = 185.9, 72.8, 56.3
# material: what it is on this car, and how many triangles it may keep
KEEP = {
    "carpaint": ("paint", 15000),
    "BlackWash": ("trim", 5200),
    "glass": ("glass", 1600),
    "glassDark": ("roof", 1500),
    "Silver": ("trim", 2600),
    "innerLights": ("lamp", 1800),
    "innerLightMetals": ("bowl", 900),
    "RedLight": ("red", 1200),
    "OrangeLights": ("amber", 250),
    "Mirror": ("mirror", 160),
    "carBrand": ("badge", 700),
    "GlossyInterior": ("seat", 7500),
    "LightGrayInterior": ("lining", 1300),
    "interiorGray": ("seat", 300),
    "BlackSuade": ("seat", 1500),
    "Wood": ("wood", 120),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[1])
P, N, F, L, count = [], [], [], [], 0
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    name = o.data.materials[0].name
    if name not in KEEP:
        continue
    kind, most = KEEP[name]
    me = o.data
    me.transform(o.matrix_world)
    o.parent = None
    o.matrix_world.identity()
    me.calc_loop_triangles()
    old = np.array([v.co for v in me.vertices])
    tri = np.array([t.vertices for t in me.loop_triangles])
    split = np.array([list(map(list, t.split_normals)) for t in me.loop_triangles])
    ground = np.array([t.normal for t in me.loop_triangles])
    tree = BVHTree.FromPolygons(old.tolist(), tri.tolist())
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if len(tri) > most:
        w = o.modifiers.new("weld", "WELD")
        w.merge_threshold = 0.0005
        bpy.ops.object.modifier_apply(modifier=w.name)
        m = o.modifiers.new("thin", "DECIMATE")
        m.ratio = most / len(tri)
        bpy.ops.object.modifier_apply(modifier=m.name)
    me = o.data
    me.calc_loop_triangles()
    # every corner takes the normal the full model has there, on the side of its own face
    for t in me.loop_triangles:
        a = np.array([me.vertices[i].co for i in t.vertices])
        middle = a.mean(0)
        flat = np.array(t.normal)
        for c in a:
            best = None
            for at, _, i, away in tree.find_nearest_range(
                Vector(c * 0.98 + middle * 0.02), 0.06
            ):
                score = away - 0.05 * (ground[i] @ flat)
                if best is None or score < best[0]:
                    best = (score, i, at)
            n = flat
            if best and ground[best[1]] @ flat > 0.3:
                q = old[tri[best[1]]]
                u, v, w = q[1] - q[0], q[2] - q[0], np.array(best[2]) - q[0]
                g = np.array([[u @ u, u @ v], [u @ v, v @ v]])
                if abs(np.linalg.det(g)) > 1e-14:
                    s, r = np.linalg.solve(g, [w @ u, w @ v])
                    n = split[best[1]].T @ np.clip([1 - s - r, s, r], 0, 1)
            P.append(c)
            N.append(n)
    k = len(me.loop_triangles)
    F.append(np.arange(count, count + 3 * k).reshape(-1, 3))
    L += [kind] * k
    count += 3 * k
    print(name, len(tri), "to", k)
P, N, F, L = np.array(P), np.array(N), np.concatenate(F), np.array(L, dtype="U8")
paint = P[F[L == "paint"]].reshape(-1, 3)
front, back = P[:, 1].min(), P[:, 1].max()
size = LONG / (back - front)
print("size", size, "height", (P[:, 2].max() + 1.97) * size)
out = np.stack(
    [
        (P[:, 1] - front) * size,
        P[:, 0] * size * -1,
        (P[:, 2] + 1.97) * size * HIGH / 57.7,
    ],
    1,
)
way = np.stack([N[:, 1], -N[:, 0], N[:, 2]], 1)
way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
# corners that share a place and a normal become one
key = np.round(np.concatenate([out * 200, way * 40], 1)).astype(int)
_, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
F = back.ravel()[F]
np.savez_compressed(
    "model/cars/tesla.npz",
    p=out[first].astype(np.float32),
    n=way[first].astype(np.float32),
    f=F.astype(np.int32),
    label=L,
)
print(len(first), "corners", len(F), "triangles", out.min(0), out.max(0))
