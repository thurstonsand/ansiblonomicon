"""Bones, joints and muscles, from the vet-atlas scans and sculpts. Metres; x to the animal's left or right, y forward, z up."""

import os
import re

import bpy
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = f"{HERE}/master"
SPECIES = {"mochi": "cat", "chance": "dog"}


def layer(species, name):
    """One anatomical layer as {part: (vertices, triangles)}."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{HERE}/source/{species}-{name}.glb")
    parts = {}
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == "MESH":
            me = o.data
            me.transform(o.matrix_world)
            me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", v)
            f = np.empty(len(me.loop_triangles) * 3, int)
            me.loop_triangles.foreach_get("vertices", f)
            part = o.name.replace(f"{species}_{name}_", "")
            parts[part] = welded(
                built(species, part, v.reshape(-1, 3)), f.reshape(-1, 3)
            )
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o)
    return parts


def built(species, name, v):
    """The dog scans are a greyhound's. Chance stands on short, thick legs under a long back, so every layer gives up the same height between paw and elbow and is stretched alike along the back, neck and tail."""
    if species != "dog":
        return v
    if name == "mandible":  # scanned with the mouth open
        hinge, a = np.array([0, 0.300, 0.556]), np.radians(13)
        v = (v - hinge) @ np.array(
            [[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]
        ).T + hinge
    z = np.array([-0.05, 0.05, 0.10, 0.27, 0.33, 1.0])
    slope = np.array([1.0, 0.85, 0.56, 0.84, 1.0])
    down = np.concatenate([[0], np.cumsum(np.diff(z) * slope)])
    return lengthened(
        np.stack([v[:, 0], v[:, 1], np.interp(v[:, 2], z, down - down[-1] + z[-1])], 1)
    )


# metres the dog gains along his back, neck and tail; his head stays where it was and the rest makes room
BACK, NECK, TAIL = 0.135, 0.040, 0.135
# the middle of the scanned tail, back and up
HANGS = np.array(
    [
        (-0.262, 0.432),
        (-0.287, 0.418),
        (-0.321, 0.383),
        (-0.340, 0.339),
        (-0.354, 0.284),
        (-0.372, 0.234),
        (-0.380, 0.215),
    ]
)
NAPE, UP = np.array([0, 0.205, 0.500]), np.array([0, 0.776, 0.631])
SPAN = np.linspace(-1, 1, 2001)
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
behind = lambda y: y - BACK * (1 - ease(-0.15, 0.11, y))
below = lambda s: s - NECK * (1 - ease(-0.03, 0.05, s))


def lengthened(v):
    y, z = v[:, 1], v[:, 2]
    line = np.linspace(HANGS[:-1], HANGS[1:], 9, axis=1).reshape(-1, 2)
    far = cKDTree(np.insert(line, 0, 0, axis=1)).query(v)[0]
    tail = far < np.interp(z, [0.38, 0.42], [0.018, 0.021])
    down = np.array([-0.49, -0.87])
    along = np.clip((v[:, 1:] - [-0.262, 0.430]) @ down, 0, None) * tail
    y, z = y + along * TAIL / 0.226 * down[0], z + along * TAIL / 0.226 * down[1]
    v = np.stack([v[:, 0], behind(y), z], 1)
    s = (v - NAPE) @ UP
    return v + np.outer(below(s) - s, UP)


def unstretched(p):
    """Where a point of the standing dog was before his back and neck were lengthened."""
    s = (p - NAPE) @ UP
    p = p + (np.interp(s, below(SPAN), SPAN) - s)[..., None] * UP
    return np.stack(
        [p[..., 0], np.interp(p[..., 1], behind(SPAN), SPAN), p[..., 2]], -1
    )


def welded(v, f):
    """glTF splits vertices along hard edges; this joins them again."""
    _, first, back = np.unique(
        np.round(v, 6), axis=0, return_index=True, return_inverse=True
    )
    f = back.reshape(-1)[f]
    return v[first], f[
        (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    ]


def meeting(a, b, share=0.02):
    """Where two bones meet: the middle of the points of each that lie closest to the other."""
    da, _ = cKDTree(b).query(a)
    db, _ = cKDTree(a).query(b)
    pick = lambda p, d: p[np.argsort(d)[: max(6, int(len(p) * share))]].mean(0)
    return (pick(a, da) + pick(b, db)) / 2


class Rig:
    """Joints in rest pose. `bones` says which joint each modeled bone follows."""

    def __init__(self, bones):
        self.names, self.parent, self.pivot, self.tip = [], [], [], []
        self.follows = {}
        c = {k: v for k, (v, _) in bones.items()}
        lambda *keys: next(c[k] for key in keys for k in c if re.fullmatch(key, k))
        sacrum = c["sacrum"]
        vertebra = lambda tag: next(
            k
            for k in c
            if k.endswith(f"_{tag}") or (k.endswith(f"-{tag}") and "vertebra" in k)
        )
        self.add("pelvis", None, sacrum.mean(0), ["sacrum", "os-coxae_L", "os-coxae_R"])
        column = [
            *(f"l{i}" for i in range(7, 0, -1)),
            *(f"t{i}" for i in range(13, 0, -1)),
            *(f"c{i}" for i in range(7, 2, -1)),
        ]
        last, before = "pelvis", sacrum
        for tag in column:
            k = vertebra(tag)
            follows = [k]
            if tag[0] == "t":
                follows += [f"ribs_{tag[1:]}_{s}" for s in "LR"]
            self.add(tag, last, meeting(before, c[k], 0.06), follows)
            last, before = tag, c[k]
        self.add("c2", last, meeting(before, c["axis"], 0.06), ["axis"])
        self.add("c1", "c2", meeting(c["axis"], c["atlas"], 0.06), ["atlas"])
        self.add("head", "c1", meeting(c["atlas"], c["skull"], 0.06), ["skull"])
        jaw = c["mandible"]
        self.add(
            "jaw",
            "head",
            np.mean(
                [meeting(jaw[jaw[:, 0] * s > 0], c["skull"], 0.01) for s in (-1, 1)],
                0,
            ),
            ["mandible"],
        )
        for k in c:
            if k.startswith("sternum") or k == "manubrium":
                self.follows[k] = "t7"
            if k == "hyoid":
                self.follows[k] = "c3"
        last, before = "pelvis", sacrum
        for i in range(1, 20):
            k = f"vertebrae-caudal_cd{i}"
            if k in c:
                self.add(f"tail{i}", last, meeting(before, c[k], 0.06), [k])
                last, before = f"tail{i}", c[k]
        for s in "LR":
            b = lambda n: c[f"{n}_{s}"]
            blade = b("scapula")
            top = blade[blade[:, 2] > np.quantile(blade[:, 2], 0.8)].mean(0)
            self.add(f"scapula_{s}", "t4", top, [f"scapula_{s}", f"clavicle_{s}"])
            self.add(
                f"humerus_{s}",
                f"scapula_{s}",
                meeting(blade, b("humerus")),
                [f"humerus_{s}"],
            )
            self.add(
                f"radius_{s}",
                f"humerus_{s}",
                meeting(b("humerus"), np.vstack([b("radius"), b("ulna")])),
                [f"radius_{s}", f"ulna_{s}"],
            )
            self.add(
                f"carpus_{s}",
                f"radius_{s}",
                meeting(b("radius"), b("carpus"), 0.06),
                [f"carpus_{s}", f"metacarpus_{s}"],
            )
            self.add(
                f"fingers_{s}",
                f"carpus_{s}",
                meeting(b("metacarpus"), b("phalanges-thoracic"), 0.06),
                [f"phalanges-thoracic_{s}"],
            )
            self.add(
                f"femur_{s}",
                "pelvis",
                meeting(b("os-coxae"), b("femur")),
                [f"femur_{s}"],
            )
            self.add(
                f"tibia_{s}",
                f"femur_{s}",
                meeting(b("femur"), b("tibia")),
                [f"tibia_{s}", f"fibula_{s}", f"patella_{s}"],
            )
            self.add(
                f"tarsus_{s}",
                f"tibia_{s}",
                meeting(b("tibia"), b("tarsus"), 0.06),
                [f"tarsus_{s}", f"metatarsus_{s}"],
            )
            self.add(
                f"toes_{s}",
                f"tarsus_{s}",
                meeting(b("metatarsus"), b("phalanges-pelvic"), 0.06),
                [f"phalanges-pelvic_{s}"],
            )
        self.pivot = np.array(self.pivot)
        # keep the spine and tail in the middle
        for i, n in enumerate(self.names):
            if n[-2:] not in ("_L", "_R"):
                self.pivot[i, 0] = 0
        self.index = {n: i for i, n in enumerate(self.names)}

    def add(self, name, parent, pivot, follows=()):
        self.names.append(name)
        self.parent.append(-1 if parent is None else self.names.index(parent))
        self.pivot.append(pivot)
        for k in follows:
            self.follows[k] = name

    def extra(self, name, parent, pivot):
        """A joint with no scanned bone, such as an ear."""
        self.names.append(name)
        self.parent.append(self.index[parent])
        self.pivot = np.vstack([self.pivot, pivot])
        self.index[name] = len(self.names) - 1


def cotangents(v, f):
    """Cotangent Laplacian (positive semidefinite) and the area each vertex stands for."""
    n = len(v)
    rows, cols, vals = [], [], []
    for k in range(3):
        i, j, o = f[:, k], f[:, (k + 1) % 3], f[:, (k + 2) % 3]
        a, b = v[i] - v[o], v[j] - v[o]
        cot = np.einsum("ij,ij->i", a, b) / np.maximum(
            np.linalg.norm(np.cross(a, b), axis=1), 1e-12
        )
        w = np.clip(cot, 0.02, 8) / 2
        rows += [i, j]
        cols += [j, i]
        vals += [w, w]
    w = sp.coo_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (n, n)
    ).tocsr()
    area = (
        np.linalg.norm(
            np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1
        )
        / 6
    )
    m = np.bincount(f.ravel(), np.repeat(area, 3), n)
    return sp.diags(np.asarray(w.sum(1)).ravel()) - w, m


def bind(v, f, bones, rig, spread=1.0):
    """How much each joint moves each skin vertex: heat spreading through the skin from the nearest bone."""
    points, owner = [], []
    for k, (p, _) in bones.items():
        if k in rig.follows:
            points.append(p)
            owner.append(np.full(len(p), rig.index[rig.follows[k]]))
    d, i = cKDTree(np.vstack(points)).query(v)
    owner = np.concatenate(owner)[i]
    lap, area = cotangents(v, f)
    heat = area * spread / np.maximum(d, 0.002) ** 2
    seed = sp.coo_matrix(
        (np.ones(len(v)), (np.arange(len(v)), owner)), (len(v), len(rig.names))
    ).tocsc()
    w = splu((lap + sp.diags(heat)).tocsc()).solve(
        np.asarray((sp.diags(heat) @ seed).todense())
    )
    w[w < 0.004] = 0
    return w / w.sum(1, keepdims=True), d


def mesh(name, v, f, materials=(), smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([], [], [])
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, float).ravel())
    me.loops.add(len(f) * 3)
    me.loops.foreach_set("vertex_index", np.asarray(f, int).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(len(f)) * 3)
    me.polygons.foreach_set("use_smooth", np.full(len(f), smooth))
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for m in materials:
        me.materials.append(m)
    return o


class Muscle:
    """A muscle hung between bones. Shortened, it thickens so that it keeps its volume."""

    def __init__(self, v, f, bones, rig):
        self.v, self.f = v, f
        self.weights, _ = bind(v, f, bones, rig, 0.3)
        middle = v.mean(0)
        axis = np.linalg.svd(v - middle, full_matrices=False)[2][0]
        self.along = (v - middle) @ axis
        ends = [
            self.along < np.quantile(self.along, 0.06),
            self.along > np.quantile(self.along, 0.94),
        ]
        self.ends = ends
        self.length = np.linalg.norm(v[ends[0]].mean(0) - v[ends[1]].mean(0))
        # slices across the muscle, for its middle line
        self.slot = np.clip(
            ((self.along - self.along.min()) / np.ptp(self.along) * 9).astype(int), 0, 8
        )

    def posed(self, frames, skinned):
        p, _ = skinned(self.v, self.weights, frames)
        length = (
            np.linalg.norm(p[self.ends[0]].mean(0) - p[self.ends[1]].mean(0))
            / frames[2]
        )
        swell = np.clip(np.sqrt(self.length / max(length, 1e-4)), 0.85, 1.3)
        count = np.maximum(np.bincount(self.slot, minlength=9), 1)
        line = np.stack(
            [np.bincount(self.slot, p[:, k], 9) / count for k in range(3)], 1
        )
        t = (self.along - self.along.min()) / np.ptp(self.along)
        middle = np.stack(
            [
                np.interp(t * 9 - 0.5, np.arange(9)[count > 1], line[count > 1, k])
                for k in range(3)
            ],
            1,
        )
        belly = np.sin(np.pi * np.clip(t, 0, 1))[:, None]
        return middle + (p - middle) * (1 + (swell - 1) * belly)
