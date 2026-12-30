"""Finishes a pose written by hand: bends the legs and shifts the body, as little as it can, until the parts named in "lands" rest on the surface.

land.py NAME… rewrites poses/NAME.json. A joint name without its side, such as "femur", stands for both.
"""

import sys

import anatomy as A
import body as B
import numpy as np
from pose import LIMBS, LIMITS, save
from scipy.optimize import least_squares

LEGS = [f"{n}_{s}" for n in LIMBS for s in "LR"]


def sided(pose):
    """The pose with every "femur" written out as "femur_L" and "femur_R"."""
    out = {}
    for k, v in pose.items():
        out |= {f"{k}_{s}": v for s in "LR"} if k in LIMBS else {k: v}
    return out


def landed(animal, pose):
    pose = sided(pose)
    joint = animal.weights.argmax(1)
    names = [
        f"{n}_{s}" for n in pose["lands"] for s in ("LR" if n in LIMBS else "")
    ] or []
    names += [n for n in pose["lands"] if n not in LIMBS and n != "tail"]
    rng = np.random.default_rng(1)
    some = lambda i, n: rng.choice(i, min(n, len(i)), False)
    parts = {}
    for n in names:
        own = np.flatnonzero(joint == animal.rig.index[n])
        if n[:-2] in (
            "fingers",
            "toes",
        ):  # a foot stands flat: its front and its heel both touch
            y = animal.v[own, 1]
            parts[f"{n} front"] = some(own[y > np.quantile(y, 0.7)], 300)
            parts[f"{n} heel"] = some(own[y < np.quantile(y, 0.4)], 300)
        else:
            parts[n] = some(own, 300)
    tail = [i for i, n in enumerate(animal.rig.names) if n.startswith("tail")]
    rest = some(np.flatnonzero(~np.isin(joint, tail)), 900)
    legs = [n for n in LEGS if n in pose]
    if "tail" in pose["lands"]:
        legs += ["tail_root", "tail_middle", "tail_tip"]
        # Leave the base free to descend from the pelvis, then support the whole length.
        for i in tail[6:]:
            own = np.flatnonzero(joint == i)
            if len(own):
                parts[animal.rig.names[i]] = some(own, 120)
    was = np.array([pose.get(n, (0, 0, 0)) for n in legs], float)
    limit = np.array([LIMITS[n if n in LIMITS else n[:-2]][0] for n in legs], float)
    start = np.clip(was[:, 0], limit[:, 0] + 0.1, limit[:, 1] - 0.1)
    (point, normal), *_ = B.surfaces(pose)

    def moved(q):
        turn, at = (
            np.array(pose.get("turn", (0, 0, 0)), float),
            np.array(pose["at"], float),
        )
        turn[0] += q[-2]
        at[2] = q[-1] / 100
        return {
            **pose,
            **{n: [x, *a[1:]] for n, x, a in zip(legs, q, was)},
            "turn": turn,
            "at": at,
        }

    def height(frames, i):
        p = (
            np.einsum("vj,jab,vb->va", animal.weights[i], frames[0], animal.v[i])
            * frames[2]
        )
        return (p + animal.weights[i] @ frames[1] - point) @ normal

    def miss(q):
        frames = animal.poser.frames(moved(q))
        touch = [np.sort(height(frames, i))[:8].mean() * 300 for i in parts.values()]
        sunk = np.minimum(height(frames, rest) + 0.004 * animal.scale, 0) * 100
        return np.concatenate([touch, sunk, (q[:-2] - start) / 22, [q[-2] / 14]])

    first = np.array([*start, 0, pose["at"][2] * 100])
    bounds = [*limit[:, 0], -40, -100], [*limit[:, 1], 40, 300]
    best = least_squares(
        miss, first, bounds=bounds, x_scale=[20] * (len(first) - 1) + [5], max_nfev=80
    )
    print(
        "line",
        "contact mm",
        dict(zip(parts, (best.fun[: len(parts)] / 0.3).round(1).tolist())),
    )
    out = moved(best.x)
    return {
        k: [round(float(x), 4 if k == "at" else 1) for x in v]
        if isinstance(v, np.ndarray) or k in legs
        else v
        for k, v in out.items()
    }


if __name__ == "__main__":
    for name in sys.argv[1:]:
        save(
            f"{A.HERE}/poses/{name}.json",
            landed(B.animal(name.split("-")[0]), B.pose(name)),
        )
