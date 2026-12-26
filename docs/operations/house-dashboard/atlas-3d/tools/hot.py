"""Lists lit texels in a box of the room: hot.py x0 x1 z0 z1 y1 layer-substring threshold"""

import json
import struct
import sys

import numpy as np

x0, x1, z0, z1, y1 = map(float, sys.argv[1:6])
want, limit = sys.argv[6], float(sys.argv[7])
b = open("dist/room.glb", "rb").read()
n = struct.unpack("<I", b[12:16])[0]
j = json.loads(b[20 : 20 + n])
B = b[28 + n :]
meta = json.load(open("dist/room.json"))
S = meta["size"]
L = np.frombuffer(open("dist/room.light", "rb").read(), np.uint8).reshape(-1, S, S)


def acc(i):
    A = j["accessors"][i]
    v = j["bufferViews"][A["bufferView"]]
    c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[A["type"]]
    t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[A["componentType"]]
    return np.frombuffer(
        B, t, A["count"] * c, v.get("byteOffset", 0) + A.get("byteOffset", 0)
    ).reshape(-1, c)


rng = np.random.default_rng(0)
k0 = next(k for k, l in enumerate(meta["layers"]) if want in l["id"])
for nd in j["nodes"]:
    for p in j["meshes"][nd["mesh"]]["primitives"] if "mesh" in nd else []:
        if "TEXCOORD_0" not in p["attributes"]:
            continue
        P = acc(p["attributes"]["POSITION"]) / 0.0254
        U = acc(p["attributes"]["TEXCOORD_0"])
        N = acc(p["attributes"]["NORMAL"])
        I = acc(p["indices"]).reshape(-1, 3)
        m = j["materials"][p["material"]]["name"]
        w = rng.dirichlet((1, 1, 1), (len(I), 60))
        q = np.einsum("tsk,tkc->tsc", w, P[I]).reshape(-1, 3)
        u = np.einsum("tsk,tkc->tsc", w, U[I]).reshape(-1, 2)
        nn = np.repeat(N[I[:, 0]], 60, 0)
        s = (
            (q[:, 0] > x0)
            & (q[:, 0] < x1)
            & (q[:, 2] > z0)
            & (q[:, 2] < z1)
            & (q[:, 1] < y1)
        )
        if not s.sum():
            continue
        x = np.clip((u[s] * S).astype(int), 0, S - 1)
        v = np.stack(
            [
                (L[k][x[:, 1], x[:, 0]] / 255.0) ** 2 * l["scale"]
                for k, l in enumerate(meta["layers"])
            ],
            -1,
        )
        hot = v[:, k0] > limit
        print(m, s.sum(), "median", np.median(v[:, k0]).round(4), "hot", hot.sum())
        for r in np.flatnonzero(hot)[:6]:
            print("  ", q[s][r].round(1), nn[s][r].round(1), v[r].round(3))
print([l["id"][-16:] for l in meta["layers"]])
