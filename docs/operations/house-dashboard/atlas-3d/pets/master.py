"""The full-resolution master of each animal: his whole skin and rig, and every hair of his groom.

master.py WHO [--hairs 1200000] writes master/WHO.pickle (skin, rig, muscles), master/WHO-hair.npz (the standing groom) and master/WHO.blend, both together to open in Blender. Everything the page shows is derived from the first two.
"""

import argparse
import os

import anatomy as A
import body as B
import bpy
import eyes
import numpy as np
import studio
from groom import grow, skin_colors

HAIRS = 1200000


def standing(animal):
    """His skin as he is groomed: Chance's ears stand out sideways, or their linings would come out the color of the cheek they hang against."""
    v, look = animal.shaped({"spread": 1.0} if animal.species == "dog" else {})
    return v, look


def groomed(animal, count=HAIRS):
    """The standing skin and its groom, from the master unless its sources changed."""
    v, _ = standing(animal)
    path = f"{A.MASTER}/{animal.who}-hair.npz"
    needs = [
        f"{A.MASTER}/{animal.who}.pickle",
        f"{A.HERE}/coat.py",
        f"{A.HERE}/groom.py",
    ]
    if not os.path.exists(path) or any(
        os.path.getmtime(n) > os.path.getmtime(path) for n in needs
    ):
        still = {"skin": (v, animal.f), "frames": (None, None, 1.0)}
        g = grow(animal, still, count, points=5, bend=1.6)
        keep = ("hair", "root", "middle", "tip", "guard", "length", "normal")
        np.savez(
            path, **{k: g[k].astype(bool if k == "guard" else np.float32) for k in keep}
        )
    with np.load(path) as g:
        return v, dict(g)


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("who")
    ask.add_argument("--hairs", type=int, default=HAIRS)
    ask = ask.parse_args()
    animal = B.animal(ask.who)
    v, g = groomed(animal, ask.hairs)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.painted("skin", v, animal.f, skin_colors(animal), 0.55, 0, 0.15)
    studio.fur(g, 0.00006 if ask.who == "mochi" else 0.00008)
    _, balls = standing(animal)
    pair = {s: (v, animal.eyes[s][1]) for s, v in balls.items()}
    for s in "LR":
        p, f, _, c = eyes.eye(animal.who, s, pair, np.eye(3), {})
        studio.painted(f"eye_{s}", p, f, c, 0.15, 1.0)
        A.mesh(f"claws_{s}", *animal.claws[s])
    for n, (p, f) in animal.bones.items():
        A.mesh(n, p, f).hide_set(True)
    for n, m in animal.muscles.items():
        A.mesh(n, m.v, m.f).hide_set(True)
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 beside it
    bpy.ops.wm.save_as_mainfile(filepath=f"{A.MASTER}/{ask.who}.blend", compress=True)
    print("line", ask.who, len(v), "skin vertices,", len(g["hair"]), "hairs")
