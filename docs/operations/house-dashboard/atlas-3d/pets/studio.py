"""Puts a groomed animal in a Blender scene for offline renders."""

import anatomy as A
import bpy
import numpy as np


def nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


def fur(grown, thickness=0.00006):
    """Hair curves colored from root to tip."""
    hair = grown["hair"]
    n, k = hair.shape[:2]
    c = bpy.data.hair_curves.new("fur")
    c.add_curves([k] * n)
    c.points.foreach_set("position", hair.astype(np.float32).ravel())
    t = np.linspace(0, 1, k)
    width = (
        thickness
        * np.where(grown["guard"], 1.25, 0.9)[:, None]
        * (1 - 0.75 * t[None] ** 2)
    )
    c.points.foreach_set("radius", width.astype(np.float32).ravel())
    a = np.stack([grown["root"], grown["middle"], grown["tip"]], 1)
    s = t * 2
    i = np.minimum(s.astype(int), 1)
    color = (
        a[:, i] * (1 - (s - i))[None, :, None] + a[:, i + 1] * (s - i)[None, :, None]
    )
    layer = c.attributes.new("tint", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set(
        "color",
        np.concatenate([color, np.ones((n, k, 1))], 2).astype(np.float32).ravel(),
    )
    m, nd, ln = nodes("fur")
    nd.clear()
    out, bsdf, tint = (
        nd.new("ShaderNodeOutputMaterial"),
        nd.new("ShaderNodeBsdfHairPrincipled"),
        nd.new("ShaderNodeAttribute"),
    )
    tint.attribute_name = "tint"
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Radial Roughness"].default_value = 0.55
    bsdf.inputs["Random Roughness"].default_value = 0.2
    ln.new(tint.outputs["Color"], bsdf.inputs["Color"])
    ln.new(bsdf.outputs[0], out.inputs[0])
    c.materials.append(m)
    o = bpy.data.objects.new("fur", c)
    bpy.context.collection.objects.link(o)
    return o


def printed(name, v, f, uv, colors, heights, rough):
    """A surface that wears the top strip of a picture, with its relief. `heights` run 0 to 1."""
    o = A.mesh(name, v, f)
    tall, wide = heights.shape
    o.data.uv_layers.new(name="uv").uv.foreach_set(
        "vector",
        ((uv - [0, 1]) * [1, wide / tall] + [0, 1])[f.ravel()]
        .astype(np.float32)
        .ravel(),
    )
    m, nd, ln = nodes(name)
    b, bump = nd["Principled BSDF"], nd.new("ShaderNodeBump")
    for a, to in (
        (colors, b.inputs["Base Color"]),
        (np.repeat(heights[..., None], 3, 2), bump.inputs["Height"]),
    ):
        im = bpy.data.images.new(name, wide, tall, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(
            np.dstack([a, np.ones((tall, wide))])[::-1].astype(np.float32).ravel()
        )
        t = nd.new("ShaderNodeTexImage")
        t.image = im
        ln.new(t.outputs["Color"], to)
    bump.inputs["Distance"].default_value = 0.0006
    ln.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    o.data.materials.append(m)
    return o


def painted(name, v, f, colors, rough=0.5, gloss=0.0, scatter=0.0, metal=0.0):
    o = A.mesh(name, v, f)
    c = o.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    c.data.foreach_set(
        "color",
        np.concatenate([colors, np.ones((len(v), 1))], 1).astype(np.float32).ravel(),
    )
    m, nd, ln = nodes(name)
    b = nd["Principled BSDF"]
    t = nd.new("ShaderNodeAttribute")
    t.attribute_name = "tint"
    ln.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = gloss
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Subsurface Weight"].default_value = scatter
    b.inputs["Subsurface Scale"].default_value = 0.003
    o.data.materials.append(m)
    return o
