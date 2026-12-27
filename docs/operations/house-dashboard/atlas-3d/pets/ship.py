"""Puts posed animals in the house: a light mesh for every pose file, and the picture each animal wears.

ship.py [NAME…] writes live/NAME.glb, already in its place in the house, and live/pets.json, which tells the page what there is.
Each file holds two meshes: pet-NAME, and shade-NAME, the shadow it leaves on what it lies on, in the alpha of its colors.
"""

import glob
import json
import os
import struct
import sys

import anatomy as A
import body as B
import numpy as np
from live import ground, live
from pose import turns

IN = 0.0254
KINDS = {"f4": 5126, "u4": 5125, "i1": 5120, "i2": 5122, "u1": 5121, "u2": 5123}


def housed(place, v, n):
    """From the spot's own frame, right, back and up in metres, to the house's as glTF has it: +x, up, and +z toward the street."""
    r = turns((place["tilt"], 0, place["turn"]))[0]
    v = v @ r.T + np.array([place["x"], -place["z"], place["up"]]) * IN
    n = n @ r.T
    swap = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    return v @ swap.T, n @ swap.T


def packed(v, f, n, c, uv, finish):
    """A mesh with its corners merged and packed small: {attribute: (type, array)} and its triangles."""
    fine = lambda a, most, kind: np.round(np.clip(a, -1, 1) * most).astype(kind)
    n16 = np.pad(fine(n, 32767, "i2"), ((0, 0), (0, 1)))
    c8 = np.round(c * 255).astype("u1")
    uv16 = np.round(np.clip(uv * [1, -1] + [0, 1], 0, 1) * 65535).astype("u2")
    raw = [
        np.ascontiguousarray(a).view("u1").reshape(len(v), -1)
        for a in (v.astype("f4"), n16, c8, uv16, fine(finish, 127, "i1"))
    ]
    rows, index = np.unique(
        np.ascontiguousarray(np.hstack(raw)), axis=0, return_inverse=True
    )
    f = index.ravel()[f]
    first = np.full(len(rows), f.size)
    np.minimum.at(first, f.ravel(), np.arange(f.size))
    order = np.argsort(first)
    rows, f = rows[order], np.argsort(order)[f]
    cut = lambda a, b, kind: np.ascontiguousarray(rows[:, a:b]).view(kind)
    return {
        "POSITION": ("VEC3", cut(0, 12, "f4")),
        "NORMAL": ("VEC3", cut(12, 20, "i2")),
        "COLOR_0": ("VEC4", cut(20, 24, "u1")),
        "TEXCOORD_0": ("VEC2", cut(24, 28, "u2")),
        "_FLOW": ("VEC4", cut(28, 32, "i1")),
    }, f.astype("u4" if len(rows) > 65535 else "u2")


def glb(path, meshes):
    """Named packed meshes as binary glTF."""
    blob, views, reads, nodes, shapes = b"", [], [], [], []

    def add(a, kind, target, **about):
        nonlocal blob
        view = {
            "buffer": 0,
            "byteOffset": len(blob),
            "byteLength": a.nbytes,
            "target": target,
        }
        if target == 34962:
            view["byteStride"] = a.nbytes // len(a)
        views.append(view)
        count = len(a)
        reads.append(
            {
                "bufferView": len(views) - 1,
                "componentType": KINDS[a.dtype.str[1:]],
                "count": count,
                "type": kind,
                **about,
            }
        )
        blob += a.tobytes() + b"\0" * (-a.nbytes % 4)
        return len(reads) - 1

    for name, (parts, f) in meshes.items():
        use = {}
        for key, (kind, a) in parts.items():
            about = (
                {"min": a.min(0).tolist(), "max": a.max(0).tolist()}
                if key == "POSITION"
                else {"normalized": True}
            )
            use[key] = add(a, kind, 34962, **about)
        nodes.append({"mesh": len(shapes), "name": name})
        shapes.append(
            {
                "name": name,
                "primitives": [
                    {"attributes": use, "indices": add(f.ravel(), "SCALAR", 34963)}
                ],
            }
        )
    doc = {
        "asset": {"version": "2.0", "generator": "House Atlas pets"},
        "extensionsUsed": ["KHR_mesh_quantization"],
        "extensionsRequired": ["KHR_mesh_quantization"],
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": shapes,
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": views,
        "accessors": reads,
    }
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)))
        o.write(struct.pack("<I4s", len(text), b"JSON") + text)
        o.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def ship(name):
    pose = B.pose(name)
    animal = B.animal(name.split("-")[0])
    body = animal.posed(pose)
    full, light = live(animal, body, B.surfaces(pose))
    under = ground(animal, *full[:2], B.surfaces(pose))
    slight = ground(animal, *full[:2], B.surfaces(pose), 14)
    for file, pet, shadow in ((name, full, under), (f"{name}.far", light, slight)):
        write(file, name, pose, pet, shadow)


def write(file, name, pose, pet, shadow):
    v, f, n, c, uv, finish = pet
    p, t, dark = shadow
    opaque = lambda c, a: np.column_stack([c, np.broadcast_to(a, len(c))])
    place = pose["place"]
    pv, pn = housed(place, p, np.tile(B.surfaces(pose)[0][1], (len(p), 1)))
    v, n = housed(place, v, n)
    _, way = housed(place, finish[:, :3], finish[:, :3])
    path = f"{A.HERE}/live/{file}.glb"
    glb(
        path,
        {
            f"pet-{name}": packed(v, f, n, c, uv, np.column_stack([way, finish[:, 3]])),
            f"shade-{name}": packed(
                pv,
                t,
                pn,
                opaque(np.zeros((len(p), 3)), dark),
                np.zeros((len(p), 2)),
                np.zeros((len(p), 4)),
            ),
        },
    )
    print(
        "line",
        file,
        len(f),
        "+",
        len(t),
        "triangles",
        os.path.getsize(path) // 1024,
        "KB",
    )


if __name__ == "__main__":
    known = sorted(
        os.path.basename(p)[:-5] for p in glob.glob(f"{A.HERE}/poses/*.json")
    )
    homes = {n: B.pose(n)["room"] for n in known if "room" in B.pose(n)}
    for name in sys.argv[1:] or homes:
        ship(name)
    with open(f"{A.HERE}/live/pets.json", "w") as o:
        json.dump(homes, o, indent=2)
