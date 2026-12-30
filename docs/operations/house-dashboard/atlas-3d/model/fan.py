"""Writes dist/fan.glb: the parts every ceiling fan is assembled from, in each style."""

import sys

sys.path.insert(0, "model")
import bpy
import furniture as F

bpy.ops.wm.read_factory_settings(use_empty=True)
for style, parts in (
    ("classic", F.classic_fan()),
    ("drum", F.drum_fan()),
    ("chains", F.chains_fan()),
    ("bowl", F.bowl_fan()),
):
    for o in parts:
        o.name = f"{style}_{o.name.split('.')[0]}"
bpy.ops.export_scene.gltf(
    filepath="dist/fan.glb", export_apply=True, export_materials="EXPORT"
)
