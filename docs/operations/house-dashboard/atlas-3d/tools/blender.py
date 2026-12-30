"""Asks a new Blender for everything a room bake needs, on any computer and with none of the house's private files: sh py.sh tools/blender.py"""

import os
import sys
import tempfile

import bpy
import addon_utils
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, "model")
from denoise import denoised

SIZE = 64
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
S = bpy.context.scene
S.render.engine = "CYCLES"
S.world = bpy.data.worlds.new("dark")

mesh = bpy.data.meshes.new("floor")
mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
floor = bpy.data.objects.new("floor", mesh)
bulb = bpy.data.lights.new("bulb", "POINT")
bulb.energy, bulb.shadow_soft_size = 100, 0.5
lamp = bpy.data.objects.new("lamp", bulb)
lamp.location = (0.4, 0.2, 1.2)
for o in (floor, lamp):
    S.collection.objects.link(o)
bpy.context.view_layer.objects.active = floor
floor.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project()
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.01, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")

picture = bpy.data.images.new("light", SIZE, SIZE, float_buffer=True)
paint = bpy.data.materials.new("paint")
paint.use_nodes = True
paint.node_tree.nodes.active = node = paint.node_tree.nodes.new("ShaderNodeTexImage")
node.image = picture
mesh.materials.append(paint)


def light(samples):
    S.cycles.samples = samples
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0)
    a = np.empty(SIZE * SIZE * 4, np.float32)
    picture.pixels.foreach_get(a)
    return a.reshape(SIZE, SIZE, 4)[..., :3].copy()


truth, rough = light(2048), light(2)
inside = np.s_[8:-8, 8:-8]
off = lambda a: float(np.abs(a - truth)[inside].mean() / truth[inside].mean())
noisy, clean = off(rough), off(denoised(rough))
print(
    f"Blender {bpy.app.version_string}: baked light is {noisy:.1%} off, {clean:.1%} once denoised"
)
assert truth[inside].min() > 0 and noisy > 0.02 and clean < noisy / 2

assert cKDTree(np.eye(3)).query([1, 0, 0])[1] == 0
with tempfile.TemporaryDirectory() as at:
    bpy.ops.export_scene.gltf(filepath=f"{at}/floor.glb", use_selection=True)
    assert os.path.getsize(f"{at}/floor.glb") > 500
    Image.new("RGB", (4, 4)).save(f"{at}/small.webp", quality=92, method=6)
print("ok")
