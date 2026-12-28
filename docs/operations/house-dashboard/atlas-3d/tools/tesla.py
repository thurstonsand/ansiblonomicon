"""Readies the Tesla: takes wintrez's "Tesla M3 model" (https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705, CC BY 4.0), fits it to the maker's dimensions, drops its plates, tires and wheels, and writes model/cars/tesla.npz.
tools/bpy/bin/python tools/tesla.py MODEL.glb

Like the Beetle, it is in inches back from the nose, to the car's right, and off the ground."""

import sys

import bpy
import numpy as np

LONG, WIDE, HIGH = 185.9, 72.8, 56.3
# material: what it is on this car
KEEP = {
    "carpaint": "paint",
    "BlackWash": "trim",
    "glass": "glass",
    "glassDark": "roof",
    "Silver": "trim",
    "innerLights": "lamp",
    "innerLightMetals": "bowl",
    "RedLight": "red",
    "OrangeLights": "amber",
    "Mirror": "mirror",
    "carBrand": "badge",
    "GlossyInterior": "seat",
    "LightGrayInterior": "lining",
    "interiorGray": "seat",
    "BlackSuade": "seat",
    "Wood": "wood",
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[1])
P, N, F, L, count = [], [], [], [], 0
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    name = o.data.materials[0].name
    if name not in KEEP:
        continue
    me = o.data
    me.transform(o.matrix_world)
    me.calc_loop_triangles()
    k = len(me.loop_triangles)
    P += [me.vertices[i].co[:] for t in me.loop_triangles for i in t.vertices]
    N += [n[:] for t in me.loop_triangles for n in t.split_normals]
    F.append(np.arange(count, count + 3 * k).reshape(-1, 3))
    L += [KEEP[name]] * k
    count += 3 * k
    print(name, k)
P, N, F, L = np.array(P), np.array(N), np.concatenate(F), np.array(L, dtype="U8")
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
