"""Finds a pose from a photo: turns the joints until marked points of the animal land on their pixels.

fit.py NAME reads fits/NAME.json and writes the joints into poses/NAME.json, keeping what else that file says.
"""

import json
import os
import sys

import anatomy as A
import body as B
import numpy as np
from coat import Place
from pose import Camera, fit, save


def outermost(v, axis, side, share=0.97):
    """The middle of the points furthest along one axis."""
    x = v[:, axis] * side
    return v[x >= np.quantile(x, share)].mean(0)


def landmarks(animal):
    """Points a photo shows, by name, as (joint, place on the standing animal)."""
    b, rig = animal.bones, animal.rig
    part = lambda *names: np.vstack([b[n][0] for n in names])
    _, eyes = animal.shaped({})
    out = {"nose": ("head", Place(animal).tip)}
    neck = rig.pivot[rig.index["c2"]][1]
    for s, side in (("L", -1), ("R", 1)):
        ear = animal.v[(animal.v[:, 0] * side > 0) & (animal.v[:, 1] > neck)]
        out |= {
            f"eye_{s}": ("head", eyes[s].mean(0)),
            f"eartip_{s}": ("head", ear[np.argmax(ear[:, 2])]),
            f"shoulder_{s}": (f"humerus_{s}", outermost(part(f"humerus_{s}"), 2, 1)),
            f"elbow_{s}": (f"radius_{s}", outermost(part(f"ulna_{s}"), 1, -1)),
            f"wrist_{s}": (f"carpus_{s}", part(f"carpus_{s}").mean(0)),
            f"paw_{s}": (
                f"fingers_{s}",
                outermost(part(f"phalanges-thoracic_{s}"), 1, 1, 0.95),
            ),
            f"hip_{s}": (f"femur_{s}", outermost(part(f"femur_{s}"), 0, side)),
            f"knee_{s}": (f"tibia_{s}", part(f"patella_{s}").mean(0)),
            f"hock_{s}": (f"tarsus_{s}", outermost(part(f"tarsus_{s}"), 1, -1)),
            f"foot_{s}": (
                f"toes_{s}",
                outermost(part(f"phalanges-pelvic_{s}"), 1, 1, 0.95),
            ),
        }
    for n in rig.names:
        if n[0] in "tlc" and n[1:].isdigit():
            bone = next(k for k in b if rig.follows.get(k) == n)
            out[n] = (n, outermost(part(bone), 2, 1, 0.95))
        elif n.startswith("tail"):
            out[n] = (n, part(f"vertebrae-caudal_cd{n[4:]}").mean(0))
    out["rump"] = (
        "pelvis",
        outermost(part("os-coxae_L", "os-coxae_R"), 1, -1) * [0, 1, 1],
    )
    return out


def seen(name):
    """The camera that took the photo behind fits/NAME.json, and what else the file says."""
    with open(f"{A.HERE}/fits/{name}.json") as f:
        wanted = json.load(f)
    c = wanted["camera"]
    camera, off = Camera.find(
        c["focal"], c["center"], c["world"], np.array(c["pixels"], float), c["guess"]
    )
    return camera, off, wanted


if __name__ == "__main__":
    name = sys.argv[1]
    animal = B.animal(name.split("-")[0])
    camera, off, wanted = seen(name)
    print(f"camera within {off:.1f} px")
    at = landmarks(animal)
    index = animal.rig.index
    mark = lambda n: (index[at[n][0]], at[n][1])
    some = np.random.default_rng(1).choice(len(animal.v), 900, False)
    pose, error, _ = fit(
        animal.poser,
        camera,
        [(*mark(n), np.array(p), w) for n, p, w in wanted["marks"]],
        (
            animal.weights[some].argmax(1),
            animal.v[some],
            np.full(len(some), wanted["slack"]),
        ),
        wanted["start"],
        [
            (np.array(p, float), np.array(n) / np.linalg.norm(n))
            for p, n in wanted["planes"]
        ],
        pull=wanted["pull"],
        size=wanted["size"],
        near=[(*mark(a), *mark(b), gap) for a, b, gap in wanted["near"]],
        rest=[(*mark(n), h, w) for n, h, w in wanted["rest"]],
        facing=[(index[j], *q) for j, *q in wanted["facing"]],
    )
    print("off by px", {m[0]: round(float(x)) for m, x in zip(wanted["marks"], error)})
    path = f"{A.HERE}/poses/{name}.json"
    kept = B.pose(name) if os.path.exists(path) else {}
    save(path, pose, **{k: v for k, v in kept.items() if k not in pose})
