"""One animal: its shaped skin, rig, weights and flesh, and the means to pose them."""

import json
import os
import pickle

import anatomy as A
import bpy
import numpy as np
import sculpt
from collar import Collar
from mathutils.bvhtree import BVHTree
from pose import Poser, skinned
from scipy.spatial import cKDTree
from shape import ramp, shaped
from shape import settle as smoothed
from tissue import Tissue, nearest

SCALE = {"mochi": 1.0, "chance": 1.9}  # beside a cat
SKIN = {"mochi": 40000, "chance": 110000}  # vertices
GROWN = 0.86  # his eyes against the scanned cat's
FEET = ("carpus", "fingers", "tarsus", "toes")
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
        self.generic, self.f = (
            thinned(*cover["skin"], SKIN[who])
            if who == "mochi"
            else self.modeled(cover["skin"])
        )
        if who == "mochi":  # his ears are part of his skin
            self.pinna = np.zeros(len(self.generic))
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
        c, n, _, d = nearest(
            solid(
                [b for k, b in self.bones.items() if k in self.rig.follows]
                + [(m.v, m.f) for m in self.muscles.values()]
            ),
            self.v,
            0.03 * self.scale,
        )
        self.gap = np.where(np.isfinite(d), np.einsum("ij,ij->i", self.v - c, n), 1)
        self.feet = self.weights[
            :, [i for i, n in enumerate(self.rig.names) if n.startswith(FEET)]
        ].sum(1)
        self.gap[self.feet > 0.5] = -1  # sculpted fuller than the scanned bones in them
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
        paws, floor = [], v[:, 2].min()
        for ball, wrist, k in (("fingers", "carpus", 0.88), ("toes", "tarsus", 0.82)):
            for s in "LR":
                a, b = (self.rig.index[f"{n}_{s}"] for n in (ball, wrist))
                middle = self.rig.pivot[a] + [0, 0.004, 0]
                paws.append(
                    (sculpt.Paw(middle, self.rig.pivot[b], floor, k), r[a], t[a])
                )
        for s in "LR":
            fore, hind = (
                paws["LR".index(s)][0].claws(),
                paws[2 + "LR".index(s)][0].claws(),
            )
            self.claws[s] = (
                np.vstack([fore[0], hind[0]]),
                np.vstack([fore[1], hind[1] + len(fore[0])]),
            )
        v, f = thinned(*sculpt.dog(spread, f, paws), SKIN[self.who])
        was = A.unstretched(v)
        v = smoothed(
            v,
            f,
            np.exp(
                -(
                    (
                        np.linalg.norm(
                            (was - [0, -0.24, 0.37]) / [0.06, 0.05, 0.085], axis=1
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
        was = A.unstretched(v)
        floor = was[:, 2].min()
        rump = np.exp(
            -((np.linalg.norm(was - [0, -0.205, 0.470], axis=1) / 0.055) ** 2)
        )
        legs = ramp(0.33, 0.28, was[:, 2]) * ramp(floor + 0.07, floor + 0.10, was[:, 2])
        v = smoothed(
            smoothed(v, f, rump, 60),
            f,
            np.maximum(
                legs,
                0.35
                * (was[:, 1] < 0.27)
                * ramp(floor + 0.045, floor + 0.075, was[:, 2]),
            ),
            30,
        )
        # the scan is a lean show dog, every rib and tendon on view
        trunk = (
            ramp(floor + 0.17, floor + 0.23, was[:, 2])
            * ramp(0.29, 0.24, was[:, 1])
            * ramp(-0.29, -0.24, was[:, 1])
        )
        v = smoothed(v, f, trunk, 70)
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

    def ears_down(self, skin, worn, planes, size, pricked):
        """His ears are nearly all flap: he can lift the root, and the rest hangs wherever that leaves it."""
        bare = (self.pinna[self.f] == 0).all(1)
        ground = solid([(skin, self.f[bare]), worn.band(36)[:2]])
        skin, n = skin.copy(), 2 * sculpt.LONG * sculpt.WIDE
        for i, side in ((2, -1), (1, 1)):
            own = slice(len(skin) - i * n, len(skin) - (i - 1) * n)
            skin[own] = sculpt.draped(skin[own], side, ground, planes, size, pricked)
        return skin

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
        free = skin
        if settle:
            inside = solid([*bones.values(), *muscles.values()])
            skin = Tissue(rest, self.f, self.depth, self.parts, self.scale).settle(
                skin, size, planes, inside, self.gap, clearance=0.003 * self.scale
            )
            # bone ends press through as pits, which skin with fat under it does not show
            soft = np.clip(
                1 - self.feet - self.weights[:, self.rig.index["head"]] * 2, 0, 1
            )
            if self.who == "chance":
                skin = smoothed(skin, self.f, soft, 14)
                for point, normal in planes:
                    low = np.minimum((skin - point) @ normal - 0.003 * self.scale, 0)
                    skin -= np.outer(low, normal)
        worn = Collar(self, skin, frames, planes)
        if self.who == "chance":
            skin = self.ears_down(
                skin, worn, planes, size, pose.get("look", {}).get("ears", 0.0)
            )
        claws = {}
        for s, (v, f) in self.claws.items():
            _, near = cKDTree(self.v).query(v, 60)
            v = skinned(v, self.weights[near[:, 0]], frames)[0]
            claws[s] = (
                v + (skin - free)[near].mean(1),
                f,
            )  # a toe pushed aside takes its claw along
        return {
            "skin": (skin, self.f),
            "rest": rest,
            "bones": bones,
            "muscles": muscles,
            "eyes": {s: (ride(v, "head"), self.eyes[s][1]) for s, v in eyes.items()},
            "claws": claws,
            "frames": frames,
            "look": pose.get("look", {}),
            "collar": worn,
        }


def solid(parts):
    """One tree of several (vertices, triangles)."""
    first = np.cumsum([0] + [len(v) for v, _ in parts])
    return BVHTree.FromPolygons(
        np.vstack([v for v, _ in parts]).tolist(),
        np.vstack([f + n for (_, f), n in zip(parts, first)]).tolist(),
    )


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
    """The animal at full resolution, from its master unless its sources changed."""
    here = A.HERE
    kept = f"{A.MASTER}/{who}.pickle"
    needs = [
        f"{here}/{n}.py"
        for n in ("anatomy", "shape", "sculpt", "body", "pose", "tissue")
    ]
    if not os.path.exists(kept) or any(
        os.path.getmtime(n) > os.path.getmtime(kept) for n in needs
    ):
        os.makedirs(A.MASTER, exist_ok=True)
        with open(kept, "wb") as f:
            pickle.dump(Animal(who), f)
    with open(kept, "rb") as f:
        return pickle.load(f)


def surfaces(pose):
    """What the animal lies on or leans against, as (point, normal)."""
    return [
        (np.array(p, float), np.array(n) / np.linalg.norm(n))
        for p, n in pose.get("rests_on", ())
    ]


def pose(name):
    with open(f"{A.HERE}/poses/{name}.json") as f:
        return json.load(f)
