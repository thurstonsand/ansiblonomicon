"""One animal: its shaped skin, rig, weights and flesh, and the means to pose them."""

import json
import os
import pickle

import anatomy as A
import bpy
import numpy as np
import sculpt
from mathutils.bvhtree import BVHTree
from pose import Poser, skinned
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shape import ramp, settle, shaped
from tissue import Tissue

SCALE = {"mochi": 1.0, "chance": 1.9}  # beside a cat
SKIN = 26000  # vertices
GROWN = 0.86  # his eyes against the scanned cat's
PARTS = ("humerus_L", "humerus_R", "femur_L", "femur_R", "head", "tail")


class Animal:
    def __init__(self, who):
        self.who = who
        self.species = species = A.SPECIES[who]
        self.scale = SCALE[who]
        self.bones = A.layer(species, "skeletal")
        self.rig = A.Rig(self.bones)
        self.poser = Poser(self.rig)
        cover = A.layer(species, "integumentary")
        self.eyes = {s: cover[f"eyes_{s}"] for s in "LR"}
        if who == "mochi":  # the scan is of a kitten-eyed cat
            self.eyes = {
                s: (v.mean(0) + (v - v.mean(0)) * GROWN + [0, -0.0006, 0], f)
                for s, (v, f) in self.eyes.items()
            }
        self.claws = {s: cover[f"claws_{s}"] for s in "LR"}
        if who == "chance":  # worn short, and set back into thicker toes
            self.claws = {
                s: (shorter(v, f, 0.6), f) for s, (v, f) in self.claws.items()
            }
        self.generic, self.f = (
            thinned(*cover["skin"], SKIN)
            if who == "mochi"
            else self.modeled(cover["skin"])
        )
        self.v, _ = self.shaped({})
        self.weights, self.depth = A.bind(self.v, self.f, self.bones, self.rig)
        if who == "chance":
            self.weights[self.pinna > 0] = np.eye(len(self.rig.names))[
                self.rig.index["head"]
            ]
        self.muscles = {
            k: A.Muscle(v, f, self.bones, self.rig)
            for k, (v, f) in A.layer(species, "muscular").items()
            if k != "diaphragm"
        }
        flesh = np.vstack(
            [m.v for m in self.muscles.values()]
            + [v for k, (v, _) in self.bones.items() if k in self.rig.follows]
        )
        self.gap, _ = cKDTree(flesh).query(self.v)
        self.parts = self.parted()

    def modeled(self, generic):
        """Chance's skin, his ears last, and his own eyes."""
        # sculpted with his tail up and his legs apart, or surfaces that touch at rest would fuse
        v, f = generic
        weights, _ = A.bind(v, f, self.bones, self.rig)
        apart = {
            "tail_root": (-80, 0, 0),
            "at": self.rig.pivot[0],
            **{
                f"{n}_{s}": (0, y, 0)
                for n, y in (("femur", 13), ("humerus", 9))
                for s in "LR"
            },
        }
        r, t, _ = self.poser.frames(apart)
        spread, turn = skinned(v, weights, (r, t, 1.0))
        v, f = thinned(*sculpt.dog(spread, f), SKIN)
        v = settle(
            v,
            f,
            np.exp(
                -(
                    (
                        np.linalg.norm(
                            (v - [0, -0.24, 0.37]) / [0.06, 0.05, 0.085], axis=1
                        )
                    )
                    ** 2
                )
            ),
            50,
        )
        d, k = cKDTree(spread).query(v, 8)
        w = 1 / (d + 1e-3) ** 2
        w /= w.sum(1, keepdims=True)
        back = np.linalg.inv(np.einsum("vk,vkab->vab", w, turn[k]))
        v = np.einsum(
            "vab,vb->va", back, v - np.einsum("vk,vka->va", w, (weights @ t)[k])
        )
        rump = np.exp(-((np.linalg.norm(v - [0, -0.205, 0.470], axis=1) / 0.055) ** 2))
        legs = ramp(0.33, 0.28, v[:, 2]) * ramp(0.15, 0.18, v[:, 2])
        v = settle(
            settle(v, f, rump, 60), f, np.maximum(legs, 0.35 * (v[:, 1] < 0.27)), 12
        )
        self.pinna, self.lining = np.zeros(len(v)), np.zeros(len(v))
        for s, side in (("L", -1), ("R", 1)):
            self.eyes[s] = sculpt.ball(sculpt.EYE * [side, 1, 1], sculpt.EYE_SIZE)
            a, b, far, inside = sculpt.ear(side)
            f = np.vstack([f, b + len(v)])
            v = np.vstack([v, a])
            self.pinna, self.lining = (
                np.append(self.pinna, 0.3 + 0.7 * far),
                np.append(self.lining, inside),
            )
        return v, f

    def shaped(self, look):
        return shaped(
            self.who,
            self.generic.copy(),
            self.f,
            {s: v for s, (v, _) in self.eyes.items()},
            look,
        )

    def parted(self):
        """Which limb, head or tail each skin vertex moves with; 0 is the trunk."""
        root = np.zeros(len(self.rig.names), int)
        for i, n in enumerate(self.rig.names):
            p = self.rig.parent[i]
            root[i] = next(
                (
                    k + 1
                    for k, start in enumerate(PARTS)
                    if n == start or (start == "tail" and n == "tail3")
                ),
                root[p] if p >= 0 else 0,
            )
        share = np.stack(
            [self.weights[:, root == k].sum(1) for k in range(len(PARTS) + 1)], 1
        )
        return share.argmax(1)

    def posed(self, pose, settle=True):
        """Everything in place: {"skin", "bones", "muscles", "eyes", "claws"} as (vertices, triangles)."""
        frames = self.poser.frames(pose)
        r, t, size = frames
        planes, t = surfaces(pose), t - np.array([0, 0, pose.get("sink", 0)])
        frames = (r, t, size)
        rest, eyes = self.shaped(pose.get("look", {}))
        ride = lambda v, joint: self.poser.carry(
            frames, np.full(len(v), self.rig.index[joint]), v
        )
        bones = {
            k: (ride(v, self.rig.follows[k]), f)
            for k, (v, f) in self.bones.items()
            if k in self.rig.follows
        }
        muscles = {k: (m.posed(frames, skinned), m.f) for k, m in self.muscles.items()}
        skin, _turn = skinned(rest, self.weights, frames)
        if settle:
            v, f, n = [], [], 0
            for a, b in [*bones.values(), *muscles.values()]:
                v.append(a)
                f.append(b + n)
                n += len(a)
            inside = BVHTree.FromPolygons(np.vstack(v).tolist(), np.vstack(f).tolist())
            skin = Tissue(rest, self.f, self.depth, self.parts, self.scale).settle(
                skin, size, planes, inside, self.gap, clearance=0.003 * self.scale
            )
        claws = {}
        for s, (v, f) in self.claws.items():
            near = cKDTree(self.v).query(v)[1]
            claws[s] = (skinned(v, self.weights[near], frames)[0], f)
        return {
            "skin": (skin, self.f),
            "rest": rest,
            "bones": bones,
            "muscles": muscles,
            "eyes": {s: (ride(v, "head"), self.eyes[s][1]) for s, v in eyes.items()},
            "claws": claws,
            "frames": frames,
            "look": pose.get("look", {}),
        }


def thinned(v, f, count):
    """The same surface with about `count` vertices."""
    if len(v) <= count:
        return v, f
    o = A.mesh("thin", v, f)
    m = o.modifiers.new("thin", "DECIMATE")
    m.ratio = count / len(v)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    a, b = np.empty(len(me.vertices) * 3), np.empty(len(me.loop_triangles) * 3, int)
    me.vertices.foreach_get("co", a)
    me.loop_triangles.foreach_get("vertices", b)
    bpy.data.objects.remove(o)
    return a.reshape(-1, 3), b.reshape(-1, 3)


def animal(who):
    """The animal, from a cache unless its sources changed."""
    here = A.HERE
    kept = f"{here}/out/{who}.pickle"
    needs = [f"{here}/{n}.py" for n in ("anatomy", "shape", "sculpt", "body", "pose")]
    if not os.path.exists(kept) or any(
        os.path.getmtime(n) > os.path.getmtime(kept) for n in needs
    ):
        with open(kept, "wb") as f:
            pickle.dump(Animal(who), f)
    with open(kept, "rb") as f:
        return pickle.load(f)


def shorter(v, f, k):
    """Each claw drawn back toward its root."""
    link = coo_matrix(
        (np.ones(f.size), (f.ravel(), np.roll(f, 1, 1).ravel())), shape=(len(v),) * 2
    )
    claw = connected_components(link, False)[1]
    out = v.copy()
    for i in range(claw.max() + 1):
        q = v[claw == i]
        root = q[q[:, 1] < np.quantile(q[:, 1], 0.3)].mean(0) + [0, -0.003, 0.001]
        out[claw == i] = root + (q - root) * k
    return out


def surfaces(pose):
    """What the animal lies on or leans against, as (point, normal)."""
    return [
        (np.array(p, float), np.array(n) / np.linalg.norm(n))
        for p, n in pose.get("rests_on", ())
    ]


def pose(name):
    with open(f"{A.HERE}/poses/{name}.json") as f:
        return json.load(f)
