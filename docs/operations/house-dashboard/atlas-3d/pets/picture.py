"""Pictures of an animal in any pose, at any depth: bones, muscle, skin or fur. Needs a GPU to be quick.

picture.py NAME [--layers bones,muscle,skin,fur] [--views quarter,left,right,front,back,top,seat,soles,face,ear,paw,hind,photo] [--hairs 380000]
NAME is a pose file, or an animal alone to see it standing. `photo` looks through the camera of the photo behind fits/NAME.json.
"""

import argparse
import math
import os

import anatomy as A
import body as B
import bpy
import eyes
import groom
import numpy as np
import studio
from collar import tooled
from live import lashes
from mathutils import Matrix, Vector

VIEWS = {
    "left": (-1.7, 0.15, 0.35),
    "right": (1.7, 0.15, 0.35),
    "front": (0.35, 1.7, 0.35),
    "back": (-0.7, -1.5, 0.6),
    "quarter": (-1.1, 1.2, 0.5),
    "top": (-0.5, 0.2, 1.6),
    "seat": (0.1, -1.25, 1.0),
    "soles": (-0.1, -0.85, 0.4),
}
CLAW = {"mochi": (0.55, 0.45, 0.38), "chance": (0.02, 0.02, 0.02)}


def plain(name, color, rough=0.5):
    m, nodes, _ = studio.nodes(name)
    nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    return m


def aimed(o, eye, to):
    o.location = eye
    o.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return o


def room(big, planes, front):
    """An empty studio with a soft key and fill on the side `front` says, 1 or -1 along y, and the surfaces the animal rests on."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    bpy.context.scene.world = world
    for eye, size, power in (((-0.7, 0.9, 1.3), 0.8, 30), ((1.2, 0.6, 0.7), 1, 14)):
        lamp = bpy.data.lights.new("lamp", "AREA")
        lamp.size, lamp.energy = size * big, power * big**2
        aimed(
            bpy.data.objects.new("lamp", lamp),
            Vector(eye) * Vector((1, front, 1)) * big,
            (0, 0, 0.1),
        )
    for i, (point, normal) in enumerate(planes):
        bpy.ops.mesh.primitive_plane_add(
            size=0.9 * big if i or len(planes) > 1 else 20, location=point
        )
        o = bpy.context.object
        o.visible_camera = (
            i == 0
        )  # See through the back cushion without losing its shadow.
        o.rotation_euler = Vector(normal).to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(plain("rest", (0.30, 0.28, 0.26), 0.9))


def dressed(animal, body, layer, planes, hairs):
    if layer in ("bones", "muscle"):
        bone = plain("bone", (0.80, 0.72, 0.58))
        for n, (v, f) in body["bones"].items():
            A.mesh(n, v, f, [bone])
        if layer == "muscle":
            red = plain("muscle", (0.45, 0.09, 0.07))
            for n, (v, f) in body["muscles"].items():
                A.mesh(n, v, f, [red])
        return
    if layer == "skin":
        A.mesh("skin", *body["skin"], [plain("clay", (0.60, 0.55, 0.50), 0.6)])
    else:
        studio.painted(
            "skin",
            *body["skin"],
            groom.skin_colors(animal),
            0.55,
            0,
            0.15 if animal.who == "mochi" else 0,
        )
        grown = groom.grow(animal, body, hairs, planes=planes)
        studio.fur(grown, 0.00006 if animal.who == "mochi" else 0.00008)
    for *part, rough, uv in (
        (*p, None) if len(p) == 4 else p for p in body["collar"].parts()
    ):
        if uv is None:
            studio.painted("collar", *part, rough, metal=rough < 0.3)
        else:
            studio.printed("collar", *part[:2], uv, *tooled(4096, 118), rough)
    claw = plain("claw", CLAW[animal.who], 0.3)
    for s in "LR":
        if body["look"].get("eyes", 0) >= 0.7:
            studio.painted("lashes", *lashes(animal, body, s), 0.8)
        else:
            turn = body["frames"][0][animal.rig.index["head"]]
            p, f, _, c = eyes.eye(animal.who, s, body["eyes"][s][0], turn, body["look"])
            studio.painted("eye", p, f, c, 0.15, 1.0)
        A.mesh("claw", *body["claws"][s], [claw])


def camera(animal, body, view, name):
    """A camera for the view, and the size of its picture."""
    big = animal.scale
    lens = bpy.data.cameras.new(view)
    lens.clip_start = 0.01
    o = bpy.data.objects.new(view, lens)
    if view == "photo":
        from fit import seen

        shot, _, _ = seen(name)
        turned = Matrix([list(r) for r in shot.turn]).to_4x4()
        turned.translation = Vector(shot.eye)
        o.matrix_world = turned
        size = tuple(int(2 * c) for c in shot.center)
        lens.sensor_fit, lens.sensor_width, lens.lens = (
            "HORIZONTAL",
            36,
            36 * shot.focal / size[0],
        )
        bpy.context.collection.objects.link(o)
        return o, size
    if view == "face":
        turn = body["frames"][0][animal.rig.index["head"]]
        middle = Vector(np.mean([v.mean(0) for v, _ in body["eyes"].values()], 0))
        way = (
            turn
            @ np.array((-0.22, 0.31, -0.10 if animal.who == "mochi" else 0.01))
            * big
        )
        lens.angle = math.radians(26)
        return aimed(o, middle + Vector(way), middle), (900, 720)
    if view == "ear":
        turn = body["frames"][0][animal.rig.index["head"]]
        side = turn @ np.array([1.0, 0, 0])
        side *= np.sign(side[2]) or 1
        middle = Vector(
            np.mean([v.mean(0) for v, _ in body["eyes"].values()], 0)
            - turn @ np.array([0, 0.03, 0]) * big / 1.9
        )
        lens.angle = math.radians(26)
        return aimed(
            o,
            middle
            + Vector(
                side * 0.8 + turn @ np.array([0, 0.25, 0]) + np.array([0, -0.3, 0.2])
            )
            * big
            / 1.9,
            middle,
        ), (900, 720)
    if view in ("paw", "hind"):
        joint = "fingers" if view == "paw" else "toes"
        feet = {
            k: body["skin"][0][animal.weights[:, animal.rig.index[k]] > 0.8].mean(0)
            for k in (f"{joint}_L", f"{joint}_R")
        }
        joint = max(
            feet, key=lambda k: feet[k][2]
        )  # the upper one, if he lies on his side
        way = body["frames"][0][animal.rig.index[joint]] @ np.array((-0.12, 0.19, 0.13))
        way[2] = max(way[2], 0.10)
        middle = Vector(feet[joint])
        lens.angle = math.radians(26)
        return aimed(o, middle + Vector(way) * big, middle), (900, 720)
    lens.angle = math.radians(26)
    way = Vector(VIEWS[view]).normalized()
    axes = np.array((-way).to_track_quat("-Z", "Y").to_matrix())
    xyz = body["skin"][0] @ axes
    center = (xyz.min(0) + xyz.max(0)) / 2
    x, y, z = (xyz - center).T
    width = np.maximum(abs(x), abs(y) * 900 / 720)
    distance = np.max(z + 1.16 * width / math.tan(lens.angle / 2))
    middle = Vector(axes @ center)
    return aimed(o, middle + way * float(distance), middle), (900, 720)


def shoot(path, eye, size, samples=64):
    s = bpy.context.scene
    s.camera = eye
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y = size
    kinds = bpy.context.preferences.addons["cycles"].preferences
    kinds.compute_device_type = "METAL"
    kinds.get_devices()
    for d in kinds.devices:
        d.use = d.type == "METAL"
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = "GPU", samples, True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("name")
    ask.add_argument("--layers", default="fur")
    ask.add_argument("--views", default="quarter")
    ask.add_argument("--hairs", type=int, default=380000)
    ask = ask.parse_args()
    who = ask.name.split("-")[0]
    animal = B.animal(who)
    if ask.name == who:
        feet = np.array([0, 0, animal.v[:, 2].min()])
        pose = {"at": animal.rig.pivot[0] - feet, "rests_on": [[[0, 0, 0], [0, 0, 1]]]}
    else:
        pose = B.pose(ask.name)
    body, planes = animal.posed(pose), B.surfaces(pose)
    os.makedirs(f"{A.HERE}/out", exist_ok=True)
    for layer in ask.layers.split(","):
        room(
            animal.scale,
            planes,
            -1 if "photo" in ask.views or "seat" in ask.views else 1,
        )
        dressed(animal, body, layer, planes, ask.hairs)
        for view in ask.views.split(","):
            shoot(
                f"{A.HERE}/out/{ask.name}-{layer}-{view}.png",
                *camera(animal, body, view, ask.name),
            )
