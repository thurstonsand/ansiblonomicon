"""Poses: joint turns in degrees, by hand or solved from marks on a photo.

A turn is [x, y, z] about the standing animal's axes. For a limb x swings what is below the joint forward (+) or back (-), so an elbow folds with + and a knee with -, y lifts it out from the body and z turns its toes out; both sides take the same numbers for mirrored poses. For the neck and head x lifts and y rolls; for the loin a negative x rounds the back, and for the tail it raises it. Everywhere y rolls and z bends to the animal's left.
`lying` puts the whole animal on its "left" or "right" side, or "back"; `turn` then tips it about the room's axes, and `at` places its pelvis in metres.
"""

import json

import numpy as np
from scipy.optimize import least_squares

# joints that share one turn, each taking its part of it
CHAINS = {
    "loin": [f"l{i}" for i in range(7, 0, -1)],
    "chest": [f"t{i}" for i in range(13, 0, -1)],
    "neck": [f"c{i}" for i in range(7, 1, -1)],
    "tail_root": [f"tail{i}" for i in range(1, 6)],
    "tail_middle": [f"tail{i}" for i in range(6, 12)],
    "tail_tip": [f"tail{i}" for i in range(12, 20)],
}
# how far a joint can turn, degrees: (low, high) for x, y, z
LIMITS = {
    "loin": ((-60, 25), (-25, 25), (-45, 45)),
    "chest": ((-50, 20), (-35, 35), (-50, 50)),
    "neck": ((-70, 70), (-45, 45), (-80, 80)),
    "head": ((-60, 45), (-60, 60), (-30, 30)),
    "tail_root": ((-110, 90), (-20, 20), (-90, 90)),
    "tail_middle": ((-90, 90), (-10, 10), (-110, 110)),
    "tail_tip": ((-90, 90), (-10, 10), (-120, 120)),
    "scapula": ((-30, 30), (-10, 20), (-10, 10)),
    "humerus": ((-70, 75), (-15, 60), (-35, 35)),
    "radius": ((-35, 120), (-12, 12), (-45, 45)),
    "carpus": ((-110, 30), (-15, 20), (-15, 15)),
    "fingers": ((-60, 40), (-5, 5), (-5, 5)),
    "femur": ((-60, 85), (-10, 65), (-35, 35)),
    "tibia": ((-100, 40), (-8, 8), (-20, 20)),
    "tarsus": ((-40, 85), (-10, 10), (-15, 15)),
    "toes": ((-60, 50), (-5, 5), (-5, 5)),
}
BODY = ["loin", "chest", "neck", "head", "tail_root", "tail_middle", "tail_tip"]
LIMBS = [
    "scapula",
    "humerus",
    "radius",
    "carpus",
    "fingers",
    "femur",
    "tibia",
    "tarsus",
    "toes",
]


LYING = {None: 0, "right": 90, "left": -90, "back": 180}


def turns(angles):
    """Rotation matrices for rows of [x, y, z] degrees, x first."""
    a = np.radians(np.atleast_2d(angles))
    (cx, cy, cz), (sx, sy, sz) = np.cos(a).T, np.sin(a).T
    return np.array(
        [
            [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
            [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
            [-sy, cy * sx, cy * cx],
        ]
    ).transpose(2, 0, 1)


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.share = {}
        for name, members in CHAINS.items():
            members = [m for m in members if m in rig.index]
            for m in members:
                self.share[m] = (name, 1 / len(members))

    def local(self, pose):
        """Every joint's own turn. A chain can also be given link by link, as a list of turns spread along it."""
        out = np.zeros((len(self.rig.names), 3))
        for i, n in enumerate(self.rig.names):
            if n in self.share:
                chain, part = self.share[n]
                out[i] += np.array(pose.get(chain, (0, 0, 0)), float) * part
            if n in pose:
                side = np.array(
                    (1, 1, -1)
                    if n.endswith("_L")
                    else (1, -1, 1)
                    if n.endswith("_R")
                    else (1, 1, 1)
                )
                out[i] += np.array(pose[n], float) * side
        return turns(out)

    def frames(self, pose):
        """Where each joint carries its part of the body: rest position p goes to R p + t."""
        r, piv, par = self.local(pose), self.rig.pivot, self.rig.parent
        n = len(r)
        gr, gt = np.empty((n, 3, 3)), np.empty((n, 3))
        root = (
            turns(pose.get("turn", (0, 0, 0)))[0]
            @ turns((0, LYING[pose.get("lying")], 0))[0]
        )
        at, size = np.array(pose.get("at", (0, 0, 0)), float), pose.get("size", 1)
        for i in range(n):
            if par[i] < 0:
                gr[i] = root @ r[i]
                gt[i] = at / size - gr[i] @ piv[i]  # the pelvis sits at `at`
            else:
                p = par[i]
                gr[i] = gr[p] @ r[i]
                gt[i] = gr[p] @ piv[i] + gt[p] - gr[i] @ piv[i]
        return gr, gt * size, size

    def carry(self, frames, joint, points):
        r, t, size = frames
        joint = np.asarray(joint)
        return np.einsum("...ij,...j->...i", r[joint], points) * size + t[joint]


def skinned(v, weights, frames):
    """Linear blend skinning, and each vertex's blended turn."""
    r, t, size = frames
    turn = np.einsum("vj,jab->vab", weights, r)
    return np.einsum("vab,vb->va", turn, v) * size + weights @ t, turn


class Camera:
    """A pinhole camera found from known points in a photo. Pixels run right and down from the top left."""

    def __init__(self, focal, center, values):
        self.focal, self.center = focal, np.array(center, float)
        self.turn, self.eye = turns(values[:3])[0], np.array(values[3:6])

    def see(self, points):
        q = (np.asarray(points) - self.eye) @ self.turn
        return (
            self.center
            + self.focal * np.stack([q[..., 0], -q[..., 1]], -1) / -q[..., 2:]
        )

    @classmethod
    def find(cls, focal, center, world, pixels, guess):
        """`world` rows may hold None where only a line is known; None is solved for."""
        free = [
            (i, k)
            for i, row in enumerate(world)
            for k, x in enumerate(row)
            if x is None
        ]
        base = np.array([[0 if x is None else x for x in row] for row in world], float)

        def miss(q):
            w = base.copy()
            for (i, k), x in zip(free, q[6:]):
                w[i, k] = x
            return (cls(focal, center, q).see(w) - pixels).ravel()

        best = least_squares(
            miss,
            [*guess, *[0.0] * len(free)],
            x_scale=[10] * 3 + [0.3] * 3 + [0.1] * len(free),
        )
        return cls(focal, center, best.x[:6]), np.abs(best.fun).max()


def fit(
    poser,
    camera,
    marks,
    touch,
    start,
    planes,
    given=(),
    pull=1.0,
    size=None,
    near=(),
    rest=(),
    facing=(),
    tries=10,
):
    """Turns joints until marked points land on their pixels, the body rests on the planes and no joint is overturned.

    marks: (joint, rest point, pixel, weight). touch: (joints, rest points, slack) of skin samples that may not pass a plane.
    planes: (point, normal). given: (joint, rest point, place, weight) for points whose place is known.
    rest: (joint, rest point, height, weight) for parts that lie on the first plane.
    facing: (joint, its rest direction, direction in the room, weight).
    near: (joint, point, joint, point, gap) keeps two parts from passing through each other.
    Solved from `tries` scattered starts, keeping the best, because a folded animal has many wrong answers close to right ones.
    """
    names = BODY + [f"{n}_{s}" for n in LIMBS for s in "LR"]
    lim = np.array(
        [LIMITS[n.split("_")[0] if n[-2:] in ("_L", "_R") else n] for n in names], float
    )
    x0 = np.array([start.get(n, (0, 0, 0)) for n in names], float).ravel()
    low, high = lim[..., 0].ravel(), lim[..., 1].ravel()
    x0 = np.clip(x0, low + 0.1, high - 0.1)
    home = x0.copy()
    ease = np.ones((len(names), 3))
    ease[:4, 1:] = 2.5  # a spine folds far more easily than it twists
    ease = ease.ravel()
    head = [*start["turn"], *(np.array(start["at"]) * 100)] + (
        [start.get("size", 1) * 100] if size else []
    )
    mj, mp, px, mw = [np.array(q) for q in zip(*marks)]
    tj, tp, ts = touch

    def unpack(q):
        pose = {n: q[i * 3 : i * 3 + 3] for i, n in enumerate(names)}
        pose["lying"] = start.get("lying")
        k = len(names) * 3
        pose["turn"], pose["at"] = q[k : k + 3], q[k + 3 : k + 6] / 100
        pose["size"] = q[k + 6] / 100 if size else start.get("size", 1)
        return pose

    def miss(q):
        pose = unpack(q)
        fr = poser.frames(pose)
        out = [((camera.see(poser.carry(fr, mj, mp)) - px) * mw[:, None] / 8).ravel()]
        skin = poser.carry(fr, tj, tp)
        for point, normal in planes:
            depth = (skin - point) @ normal + ts
            out.append(np.minimum(depth, 0) * 100 * 0.8)
        out.append([0.6 * 100 * max(0, ((skin - planes[0][0]) @ planes[0][1]).min())])
        out.append(
            ((skin - planes[0][0]) @ planes[0][1]).mean(keepdims=True) * 100 * 0.25
        )
        for j, p, place, w in given:
            out.append((poser.carry(fr, j, np.array(p)) - place) * 100 * w)
        for j, p, height, w in rest:
            out.append(
                [
                    (
                        (poser.carry(fr, j, np.array(p)) - planes[0][0]) @ planes[0][1]
                        - height
                    )
                    * 100
                    * w
                ]
            )
        for j, own, way, w in facing:
            out.append(
                (fr[0][j] @ np.array(own, float) - np.array(way) / np.linalg.norm(way))
                * 10
                * w
            )
        for a, p, b, r, gap in near:
            d = np.linalg.norm(
                poser.carry(fr, a, np.array(p)) - poser.carry(fr, b, np.array(r))
            )
            out.append([min(0, d - gap) * 100])
        out.append((q[: len(home)] - home) / 30 * pull * ease)
        if size:
            out.append([(pose["size"] - size) * 60])
        return np.concatenate([np.ravel(o) for o in out])

    k = len(head)
    bounds = ([*low, *[-1e4] * k], [*high, *[1e4] * k])
    scale = [20] * len(x0) + [20] * 3 + [5] * (k - 3)
    rng = np.random.default_rng(4)

    def attempt(i):
        nudge = rng.normal(0, 1, len(x0)) * 14 * (i > 0)
        first = np.clip(x0 + nudge, low + 0.1, high - 0.1)
        return least_squares(
            miss, [*first, *(np.array(head) + rng.normal(0, 1, k) * ([12] * 3 + [2] * 3 + [0] * (k - 6)) * (i > 0))],
            bounds=bounds, x_scale=scale, max_nfev=60, loss="soft_l1", f_scale=3,
        )  # fmt: skip

    q = min((attempt(i) for i in range(tries)), key=lambda r: r.cost)
    pose = {
        n: [round(float(x), 1) for x in v]
        for n, v in unpack(q.x).items()
        if n not in ("size", "at", "lying")
    }
    pose["lying"] = start.get("lying")
    pose["at"], pose["size"] = (
        [round(float(x), 4) for x in unpack(q.x)["at"]],
        round(float(unpack(q.x)["size"]), 3),
    )
    fr = poser.frames(pose)
    return (
        pose,
        np.linalg.norm(camera.see(poser.carry(fr, mj, mp)) - px, axis=1),
        q.cost,
    )


def save(path, pose, **about):
    with open(path, "w") as f:
        body = ",\n".join(
            f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in {**about, **pose}.items()
        )
        f.write("{\n" + body + "\n}\n")
