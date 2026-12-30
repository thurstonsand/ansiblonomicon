"""Derives the page's animal from its master: a light skin, and two pictures of the whole groom that every pose shares.

texture.py WHO [--skin 60000] [--size 4096] [--relief 2048] writes live/WHO.npz, the light skin, live/WHO.webp, the picture it wears, live/WHO-relief.webp, how high the hair stands across it, and master/WHO-coat.png and WHO-relief.png, those pictures without loss.
"""

import argparse
import os

import anatomy as A
import body as B
import bpy
import numpy as np
import sculpt
from coat import COATS, Place, normals
from collar import tooled
from groom import skin_colors
from master import groomed
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shape import ramp, settle
from studio import nodes

LIVE = f"{A.HERE}/live"
ROOM = (
    0.97  # the strip above is white, for eyes and whiskers that carry their own color
)
BLANK = (0.15, 0.985)
BRIGHT = {
    "mochi": 0.76,
    "chance": 1.0,
}  # light bounces from hair to hair, which plain color lacks; matched by eye to the full render


def between(count, steps):
    """`count` places spread along a row of `steps` points, each as the four points round it and their shares on a smooth curve through them."""
    x = np.linspace(0, steps - 1, count)
    i = np.minimum(x.astype(int), steps - 2)
    t = (x - i)[:, None]
    share = np.hstack(
        [
            -t + 2 * t**2 - t**3,
            2 - 5 * t**2 + 3 * t**3,
            t + 4 * t**2 - 3 * t**3,
            -(t**2) + t**3,
        ]
    )
    return np.clip(i[:, None] + np.arange(-1, 3), 0, steps - 1), share / 2


def coarse(animal, count, fine=3):
    """light(), with a dog's ears woven anew from the full ones, `fine` times as close: loose sheets this thin do not survive being decimated."""
    near, w, f, grown = light(animal, count)
    if animal.species == "cat":
        return near, w, f, grown
    rows, columns = (n * fine - fine + 1 for n in (sculpt.LONG, sculpt.WIDE))
    (i, a), (j, b) = between(rows, sculpt.LONG), between(columns, sculpt.WIDE)
    grid = (i[:, None, :, None] * sculpt.WIDE + j[None, :, None]).reshape(-1, 16)
    share = (a[:, None, :, None] * b[None, :, None]).reshape(-1, 16)
    order = np.argsort(-share, axis=1)
    grid, share = (np.take_along_axis(x, order, 1) for x in (grid, share))
    sheet = sculpt.LONG * sculpt.WIDE
    flat = normals(animal.v, animal.f)
    pad = ((0, 0), (0, 16 - near.shape[1]))
    near, w = np.pad(near, pad), np.pad(w, pad)
    for first in (len(animal.v) - 4 * sheet, len(animal.v) - 2 * sheet):
        own = first + np.concatenate([grid, grid + sheet])
        shares = np.vstack([share, share])
        at = np.einsum("ij,ijk->ik", shares, animal.v[own])
        t = sculpt.woven(rows, columns)
        if np.sum(normals(at, t) * flat[own[:, 0]]) < 0:
            t = t[:, ::-1]
        f = np.vstack([f, t + len(near)])
        near, w = np.vstack([near, own]), np.vstack([w, shares])
        grown = np.vstack([grown, at])
    return near, w, f, grown


def light(animal, count):
    """A light skin: for each of its vertices, which full vertices it follows and how much. Decimated with the head blown up, so the face keeps more than its share."""
    face = ramp(0.16, 0.05, Place(animal).fields["muzzle"] / animal.scale**0.7)
    grown = animal.v + (animal.v - Place(animal).tip) * (0.9 * face)[:, None]
    # and most of all his lids and nostrils, then a dog's toes
    eyes = animal.shaped({})[1].values()
    spots = [(v.mean(0), np.ptp(v[:, 0]) / 2, 1.2) for v in eyes]
    spots.append((Place(animal).tip, 0.014 * animal.scale, 0.8))
    for middle, size, more in spots:
        out = animal.v - middle
        close = ramp(5.5, 1.0, np.linalg.norm(out, axis=1) / size)
        grown = grown + out * (more * close)[:, None]
    if animal.species == "dog":
        for n in ("fingers", "toes"):
            for s, side in (("L", -1), ("R", 1)):
                own = (
                    animal.feet
                    * (animal.v[:, 0] * side > 0)
                    * ((animal.v[:, 1] > 0) == (n == "fingers"))
                )
                ball = animal.rig.pivot[animal.rig.index[f"{n}_{s}"]]
                grown = grown + (animal.v - ball) * (0.8 * own)[:, None]
    # a flat back would be cut to a few long triangles; a little roughness makes every part cost the same
    bumps = 0.0011 * animal.scale * np.sqrt(9000 / count)
    rough = np.random.default_rng(1).normal(0, bumps, len(grown))
    skin, flat = animal.f, normals(animal.v, animal.f)
    if animal.species == "dog":  # the ears are the last vertices
        body = np.count_nonzero(animal.pinna == 0)
        grown, rough, flat = grown[:body], rough[:body], flat[:body]
        skin = skin[(skin < body).all(1)]
    v, f = B.thinned(grown + flat * rough[:, None], skin, count / 2)
    piece = grouped(neighbors(f), len(f))
    f = f[np.bincount(piece)[piece] > 40]  # the cut can pinch off a stray triangle
    _, near = cKDTree(grown).query(v, 24)
    same = np.einsum(
        "ijk,ik->ij", normals(grown, skin)[near], normals(v, f)
    )  # an ear or a lip is thin; follow only the side it is on
    w = (
        ramp(0.1, 0.5, same)
        / (np.linalg.norm(grown[near] - v[:, None], axis=2) + 1e-6) ** 2
        + 1e-9
    )
    keep = np.argsort(-w, axis=1)[:, :6]
    near, w = np.take_along_axis(near, keep, 1), np.take_along_axis(w, keep, 1)
    w /= w.sum(1, keepdims=True)
    return near, w, f, np.einsum("ij,ijk->ik", w, grown[near])


def lifts(animal, near, w):
    """How far the coat stands off the skin at each light vertex, in metres on the standing animal."""
    coat = COATS[animal.who]
    v = np.einsum("ij,ijk->ik", w, animal.v[near])
    at = {k: np.einsum("ij,ij->i", w, x[near]) for k, x in Place(animal).fields.items()}
    sparse = coat.thickness(v, at) < 0.6
    flap = at["ear"] > 0.12  # so thin that its two sides would pass through each other
    return coat.length(v, at) * np.sin(np.radians(coat.lift)) * 0.62 * ~(sparse | flap)


def stood(n, f, lift):
    """The step from skin to the middle of the coat. Following every dent in the skin would crumple it, so the way out is evened over about as far as the hair is long."""
    rounds = len(n) // 600
    way = settle(n, f, np.ones(len(n)), rounds)
    way /= np.maximum(np.linalg.norm(way, axis=1), 0.5)[:, None]
    return way * settle(lift[:, None], f, np.ones(len(n)), rounds)


def neighbors(f):
    """Pairs of triangles that share an edge with nobody else."""
    ends = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    tri = np.tile(np.arange(len(f)), 3)
    _, edge, uses = np.unique(ends, axis=0, return_inverse=True, return_counts=True)
    shared = np.flatnonzero(uses[edge] == 2)
    return tri[shared[np.argsort(edge[shared], kind="stable")]].reshape(-1, 2)


def grouped(pairs, count):
    return connected_components(
        coo_matrix((np.ones(len(pairs)), pairs.T), shape=(count, count)), False
    )[1]


def charts(v, f):
    """Splits the skin into a few dozen patches that each face mostly one way, so each lies flat with little stretch."""
    n = normals(v, f)
    pairs = neighbors(f)
    link = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(f),) * 2).tocsr()
    link = link + link.T
    ways = np.vstack([np.eye(3), -np.eye(3)])
    likes = n[f].mean(1) @ ways.T
    label, least = likes.argmax(1), max(24, len(f) // 400)
    for _ in range(40):
        votes = link @ np.eye(6)[label]
        label = (likes + 0.6 * votes).argmax(1)
    while True:
        a, b = pairs.T
        inside = label[a] == label[b]
        chart = grouped(pairs[inside], len(f))
        size = np.bincount(chart)
        small = np.flatnonzero(size < least)
        if not len(small):
            return chart
        k = small[size[small].argmin()]
        mine = chart == k
        around = np.concatenate(
            [label[b[mine[a] & ~mine[b]]], label[a[mine[b] & ~mine[a]]]]
        )
        label[mine] = np.bincount(around).argmax()


def unwrap(v, f):
    """Texture coordinates for each corner of each triangle. A patch that will not lie flat is cut in two and tried again."""
    chart = charts(v, f)
    a, b = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    area, middle = np.linalg.norm(np.cross(a, b), axis=1), v[f].mean(1)
    for _ in range(8):
        uv = flattened(v, f, chart)
        a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        flat = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        scale = np.sqrt(np.abs(flat) / np.maximum(area, 1e-12))
        squeezed = scale <= 0.4 * np.median(scale)
        crushed = [
            k
            for k in range(chart.max() + 1)
            if squeezed[chart == k].mean() > 0.03 and (chart == k).sum() > 8
        ]
        if not crushed:
            break
        for k in crushed:
            q = middle[chart == k] - middle[chart == k].mean(0)
            chart[
                np.flatnonzero(chart == k)[
                    q @ np.linalg.svd(q, full_matrices=False)[2][0] > 0
                ]
            ] = chart.max() + 1
    if np.abs(flat).sum() / 2 < 0.01:
        raise ValueError("The skin covers less than 1% of the coat texture")
    print(
        "charts",
        chart.max() + 1,
        "used",
        round(float(np.abs(flat).sum() / 2), 2),
        "squeezed",
        squeezed.sum(),
    )
    return uv * ROOM


def flattened(v, f, chart):
    o = A.mesh(
        "unwrap", v * 100, f
    )  # Blender takes triangles this small for empty ones
    o.data.uv_layers.new(name="uv")
    seen = {}
    for t, p in enumerate(o.data.polygons):
        for e in p.edge_keys:
            seen.setdefault(e, set()).add(chart[t])
    for e in o.data.edges:
        e.use_seam = len(seen[tuple(sorted(e.vertices))]) > 1
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(
        rotate=True, margin_method="FRACTION", margin=0.003, shape_method="CONCAVE"
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(f) * 6)
    o.data.uv_layers["uv"].uv.foreach_get("vector", uv)
    bpy.data.objects.remove(o)
    return uv.reshape(-1, 3, 2)


def ribbons(g, width):
    """Every hair as a flat strip facing out, with its color at each corner and how far off the skin that is."""
    hair = g["hair"]
    n, k = hair.shape[:2]
    way = np.gradient(hair, axis=1)
    across = np.cross(way, g["normal"][:, None])
    across /= np.maximum(np.linalg.norm(across, axis=2), 1e-12)[..., None]
    t = np.linspace(0, 1, k)
    half = across * (width * (1 - 0.7 * t**2))[None, :, None]
    v = np.stack([hair + half, hair - half], 2).reshape(-1, 3)
    i = (np.arange(n)[:, None] * k * 2 + np.arange(k - 1)[None] * 2).ravel()
    f = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)])
    s = np.minimum(t * 2, 1.999)
    j = s.astype(int)
    c = np.stack([g["root"], g["middle"], g["tip"]], 1)
    c = c[:, j] * (1 - (s - j))[None, :, None] + c[:, j + 1] * (s - j)[None, :, None]
    c = c * (0.8 + 0.3 * t)[None, :, None]  # light thins out toward the root
    high = np.einsum("nkj,nj->nk", hair - hair[:, :1], g["normal"])
    return v, f, np.repeat(c, 2, 1).reshape(-1, 3), np.repeat(high, 2, 1).ravel()


def tinted(o, c):
    o.data.color_attributes["tint"].data.foreach_set(
        "color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel()
    )


def glowing(name, v, f, c, hidden=0.0):
    """A mesh that shows exactly its own color, darkened where other hairs crowd it."""
    o = A.mesh(name, v, f)
    o.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    tinted(o, c)
    m, nd, ln = nodes(name)
    nd.clear()
    out, glow, tint, near, dim = (
        nd.new(f"ShaderNode{k}")
        for k in ("OutputMaterial", "Emission", "Attribute", "AmbientOcclusion", "Mix")
    )
    tint.attribute_name = "tint"
    near.inputs["Distance"].default_value = hidden
    near.samples = 8
    dim.data_type, dim.blend_type = "RGBA", "MULTIPLY"
    dim.inputs[0].default_value = 0.4 if hidden else 0
    ln.new(tint.outputs["Color"], dim.inputs[6])
    ln.new(near.outputs["AO"], dim.inputs[7])
    ln.new(dim.outputs[2], glow.inputs["Color"])
    ln.new(glow.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    return o


BAKED = 4096


HIGHEST = 0.05  # metres
# triangles; twice as many show nothing more, as near as the page lets anyone get
SKIN = {"mochi": 60000, "chance": 120000}


def baked(slot, target, uv):
    """What the target sees of the coat over it, as rows from the top. Blender looks only at the middle of a pixel, where a hair can slip between two, so this is the mean of four looks spread over each."""
    slot.image = im = bpy.data.images.new(
        "coat", BAKED, BAKED, float_buffer=True, alpha=False
    )
    im.colorspace_settings.name = "Non-Color"
    total, looks = np.zeros((BAKED, BAKED, 3), np.float32), 1e-6
    for shift in ((-1, -3), (3, -1), (1, 3), (-3, 1)):
        target.data.uv_layers["uv"].uv.foreach_set(
            "vector", (uv + np.array(shift) / 8 / BAKED).astype(np.float32).ravel()
        )
        bpy.ops.object.bake(
            type="EMIT",
            use_selected_to_active=True,
            use_cage=True,
            cage_object="cage",
            margin=24,
            margin_type="EXTEND",
        )
        a = np.empty(BAKED**2 * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(BAKED, BAKED, 4)[::-1, :, :3]
        total += a
        looks = looks + (a.sum(2, keepdims=True) > 0)
    return total / looks


def clumps(high, size):
    """How each spot of the coat stands against the hair around it, as an even grey where it is level: what stays is wisps and partings, on long hair and short alike."""
    fine = len(high) // size
    high = high.reshape(size, fine, size, fine).mean((1, 3))
    seen = (high > 0).astype(float)
    around = lambda a, r: (
        gaussian_filter(a * seen, r) / np.maximum(gaussian_filter(seen, r), 1e-3)
    )
    level = around(high, 14 * size / 1024)
    against = (around(high, 0.6) - level) / np.maximum(level, 0.02 * level.max())
    return (np.clip(0.5 + 0.55 * against * (seen > 0), 0, 1) * 255).astype(np.uint8)


def bake(who, skin, size, relief):
    animal = B.animal(who)
    near, w, f, grown = coarse(animal, skin)
    uv = unwrap(grown, f)
    full, g = groomed(animal)
    v = np.einsum("ij,ijk->ik", w, full[near])
    lift = lifts(animal, near, w)
    n = normals(v, f)
    out = stood(n, f, lift)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    v2, f2, colors, high = ribbons(g, 0.00011 * animal.scale**0.5)
    fur = glowing("fur", v2, f2, colors, hidden=0.003 * animal.scale)
    bare = glowing("skin", full, animal.f, skin_colors(animal) * 0.8, hidden=0.004)
    target, cage = (
        A.mesh("target", v + out, f),
        A.mesh("cage", v + out * 2.2 + n * 0.003 * animal.scale, f),
    )
    target.data.uv_layers.new(name="uv")
    m, nd, _ = nodes("target")
    slot = nd.new("ShaderNodeTexImage")
    nd.active = slot
    target.data.materials.append(m)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    s.cycles.device, s.cycles.samples = "GPU", 12
    bpy.ops.object.select_all(action="DESELECT")
    for name in ("fur", "skin", "target"):
        bpy.data.objects[name].select_set(True)
    bpy.context.view_layer.objects.active = target
    cage.hide_render = True
    a = baked(slot, target, uv)
    a = a[
        tuple(
            distance_transform_edt(
                a.sum(2) == 0, return_distances=False, return_indices=True
            )
        )
    ]  # a few rays find nothing
    top = int(BAKED * (1 - ROOM)) - 4
    if who == "chance":
        a[:top], strap = tooled(BAKED, top)
    else:
        a[:top], strap = 1, np.full((top, BAKED), 0.5)
    from PIL import Image

    os.makedirs(LIVE, exist_ok=True)
    picture = lambda a: Image.fromarray(
        (np.clip(a, 0, 1) ** (BRIGHT[who] / 2.2) * 255 + 0.5).astype(np.uint8)
    )
    picture(a).save(f"{A.MASTER}/{who}-coat.png")
    fine = BAKED // size
    picture(a.reshape(size, fine, size, fine, 3).mean((1, 3))).save(
        f"{LIVE}/{who}.webp", quality=82, method=6
    )
    for o, h in ((fur, high), (bare, np.zeros(len(full)))):
        tinted(o, np.repeat(h[:, None] / HIGHEST, 3, 1))
        o.data.materials[0].node_tree.nodes["Mix"].inputs[0].default_value = 0
    grey = clumps(baked(slot, target, uv)[..., 0], relief)
    fine = BAKED // relief
    strap = strap[: top // fine * fine].reshape(-1, fine, relief, fine).mean((1, 3))
    grey[: len(strap)] = strap * 255
    Image.fromarray(grey).save(f"{A.MASTER}/{who}-relief.png")
    Image.fromarray(grey).save(f"{LIVE}/{who}-relief.webp", quality=72, method=6)
    np.savez_compressed(
        f"{LIVE}/{who}.npz",
        near=near.astype(np.int32),
        weight=w.astype(np.float32),
        triangles=f.astype(np.int32),
        uv=uv.astype(np.float32),
        lift=lift.astype(np.float32),
    )
    print(
        "texture",
        who,
        os.path.getsize(f"{LIVE}/{who}.webp") // 1024,
        "KB,",
        len(f),
        "triangles",
    )


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("who")
    ask.add_argument("--skin", type=int)
    ask.add_argument("--size", type=int, default=4096)
    ask.add_argument("--relief", type=int, default=2048)
    ask = ask.parse_args()
    bake(ask.who, ask.skin or SKIN[ask.who], ask.size, ask.relief)
