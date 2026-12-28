"""Models one room inside the whole house shell and bakes one light map per lamp.
room.py ROOM [size] [samples]. Writes dist/ROOM/: full.glb, full.light, full.zones, room.json, sun/, and far.* and sun/far/, the lighter version floor views draw."""

import ctypes
import fcntl
import glob
import importlib
import json
import math
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "model")
import bpy  # first: it puts addon_utils and mathutils on the path

import addon_utils
import house
from kit import *
from lights import lamps, papers, switch, zones
import lights
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

NAME, SIZE, SAMPLES = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
OUT = f"dist/{NAME}"
# full bakes from every checkout take turns on the GPU; drafts slip in beside them
if "--few" not in sys.argv:
    turn = open("../full.lock", "w")
    fcntl.flock(turn, fcntl.LOCK_EX)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
S = bpy.context.scene
floor, shell = house.build(NAME)
R = importlib.import_module(NAME)
# floor views draw every room at once, so a room's light version is sized by its share of the floor
SQUARE_FEET = (
    sum(s["rect"][2] * s["rect"][3] for s in floor["slabs"] if s["room"] == NAME) / 144
)
FAR = getattr(R, "FAR", 512 if SQUARE_FEET > 200 else 384 if SQUARE_FEET > 90 else 256)
# a room packed as tightly as a closet may ask for more than its floor area earns
FAR_TRIANGLES = getattr(R, "FAR_TRIANGLES", int(min(8000, max(1200, 18 * SQUARE_FEET))))
TALL = R.TALL
# the light past which a wall looks white whatever falls on it: a room with bulbs close to its walls keeps everything up to there, and nothing past it
WHITE = getattr(R, "WHITE", None)
# how little of a lamp's light, averaged over every surface, still earns a layer: a yard is so large that a lit doorstep is lost in its average
FAINT = getattr(R, "FAINT", 0.0008)
# which lamps shine out through the overhead door once it stands open; all of them, unless the room says
SPILLS = getattr(R, "SPILLS", None)
# what an outdoor room's walls are faced with, which has no baseboards
CLADDING = getattr(R, "CLADDING", None)

# ---- the room's own surfaces
openings = [r for r, _, _ in R.OPENINGS]
# under a gable a wall's top follows the ceiling, with a corner at the ridge
top_at = getattr(R, "top", lambda x, z: TALL)
inside = lambda x, z, rs: any(
    r[0] < x < r[0] + r[2] and r[1] < z < r[1] + r[3] for r in rs
)
solids = floor["walls"]
region = R.ROOM + openings
cuts = [
    sorted(
        {v for r in solids + region for v in (r[i], r[i] + r[i + 2])}
        | set(getattr(R, "BENDS", ((), ()))[i])
    )
    for i in (0, 1)
]
keep, runs, skirts = [], [], []


def wall_faces(r, y0, y1, others):
    for i, side, sign in (
        (0, r[1], -1),
        (0, r[1] + r[3], 1),
        (1, r[0], -1),
        (1, r[0] + r[2], 1),
    ):
        a, b = r[i], r[i] + r[i + 2]
        marks = [a] + [c for c in cuts[i] if a < c < b] + [b]
        for p, q in zip(marks, marks[1:]):
            if q - p < 0.05:
                continue
            m, o = (p + q) / 2, side + sign * 0.6
            if not inside(*((m, o) if i == 0 else (o, m)), region) or inside(
                *((m, o) if i == 0 else (o, m)), others
            ):
                continue
            # a window's jambs start at its sill
            spot = (m, o) if i == 0 else (o, m)
            base = max([y0, *(low for w, low, _ in R.OPENINGS if inside(*spot, [w]))])
            n = (0, sign, 0) if i == 0 else (sign, 0, 0)
            f = side + sign * 0.12
            P = lambda t, y: (t, f, y) if i == 0 else (f, t, y)
            # a hair inside each end, where a wall may stop at a change of ceiling
            high = [
                min(y1, top_at(*((t, f) if i == 0 else (f, t))))
                for t in (p + (m - p) * 1e-3, q + (m - q) * 1e-3)
            ]
            if max(high) > base:
                keep.append(
                    quad(
                        "wall",
                        [P(p, base), P(q, base), P(q, high[1]), P(p, high[0])],
                        n,
                        CLADDING or "wall",
                    )
                )
            if base == 0 and not CLADDING:
                runs.append((i, p, q, side + sign * 0.4, sign))


for w in solids:
    wall_faces(w, 0, TALL, solids)
region = R.ROOM
for r, low, high in R.OPENINGS:
    if low:
        wall_faces(r, 0, low, solids)
    wall_faces(r, high, TALL, solids)
for i, p, q, f, sign in runs:
    P = lambda t, o, y: (t, o, y) if i == 0 else (o, t, y)
    # its top edge meets whatever stands on the wall there, such as a wainscot
    face, back = f + sign * 0.4, f + sign * (getattr(R, "SKIRT", 0.2) - 0.4)
    n = (0, sign, 0) if i == 0 else (sign, 0, 0)
    # one sloped face: a separate top edge would be thinner than a texel
    skirts.append(
        quad(
            "baseboard",
            [P(p, face, 0.3), P(q, face, 0.3), P(q, back, 5), P(p, back, 5)],
            n,
            "trim",
        )
    )


def weld(objects):
    """Rebuilds flush pieces as whole surfaces, so the light map has no seams mid-wall."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    bm = bmesh.new()
    bm.from_mesh(objects[0].data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02 * IN)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts, edges=bm.edges)
    bm.to_mesh(objects[0].data)
    bm.free()
    return objects[0]


if hasattr(R, "walls"):
    keep += R.walls()
keep = [weld(o) for o in (keep, skirts) if o]
for x, z, w, d, *tile in R.FLOORS:
    keep.append(
        quad(
            "floor",
            [(x, z, 0.3), (x + w, z, 0.3), (x + w, z + d, 0.3), (x, z + d, 0.3)],
            (0, 0, 1),
            tile[0] if tile else "floor",
        )
    )
pieces, glows, loose, only = R.furnish(floor)
keep += pieces
# glass is drawn by the page over the baked room; only stained glass changes the light that comes through it
panes = R.panes() if hasattr(R, "panes") else []
for o in panes:
    o.hide_render = o.data.materials[0].name != "stain"
for g in glows:
    g.visible_diffuse = g.visible_shadow = g.name in {"glow:" + e for e in papers}
# what comes and goes is built apart from the room, each thing on its own
moving = R.moves() if hasattr(R, "moves") else {}
for _, _, clear in moving.values():
    for o in clear:
        o.hide_render = True
SUNK = json.load(open("dist/house.json"))["rooms"][NAME].get("sunk", 0)
lights.elsewhere(floor)
for o in only.values():
    o.hide_render = True

world = bpy.data.worlds.new("sky")
S.world = world
world.use_nodes = True
sky = world.node_tree.nodes["Background"]
sky.inputs[0].default_value = (1, 1, 1, 1)
sky.inputs[1].default_value = 0

S.render.engine = "CYCLES"
gpu = bpy.context.preferences.addons["cycles"].preferences
for kind in ("METAL",) if sys.platform == "darwin" else ("OPTIX", "CUDA"):
    cards = gpu.get_devices_for_type(kind)
    if cards:
        gpu.compute_device_type = kind
        for d in gpu.devices:
            d.use = d.type == kind
        S.cycles.device = "GPU"
        print("baking with", kind, [d.name for d in cards])
        break
S.cycles.samples = SAMPLES
S.cycles.use_denoising = True
S.cycles.max_bounces = 6
S.cycles.diffuse_bounces = 6
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.cycles.sample_clamp_indirect = 4
if "--pendants" in sys.argv:
    import pendants

    S["pendants"] = sys.argv[sys.argv.index("--pendants") + 1 :]
    pendants.show(S, shell, keep, glows, lamps, switch, sky, house.vault, loose)
    sys.exit()
# ---- one mesh, one atlas
bpy.ops.object.select_all(action="DESELECT")
for o in keep:
    o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
bpy.ops.object.join()
room = keep[0]
room.name = "room"


def cull(o):
    """Drops faces sealed against other pieces: they are never seen and would take light map space."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    # the middle of a bent quad can lie under its own surface, which would then hide it
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    # a room that shows what stands against a wall once the wall is lowered does not let its walls hide anything
    names = [m.name for m in o.data.materials]
    # stacks and rows of cloth show through gaps narrower than this; a room full of them says how narrow, and its small faces stay if any ray escapes
    slit = getattr(R, "SLIT", None)
    if getattr(R, "OPEN_BACKS", False):
        verts, solid = [v.co for v in bm.verts], []
        bm.verts.index_update()
        for f in bm.faces:
            if names[f.material_index] not in ("wall", "trim"):
                solid.append([v.index for v in f.verts])
        tree = BVHTree.FromPolygons(verts, solid)
    gone = []
    rng = np.random.default_rng(1)
    rays = rng.normal(size=(20, 3))
    rays /= np.linalg.norm(rays, axis=1)[:, None]
    rays = [Vector(r) for r in rays]

    def shows(f):
        """A wall mostly behind a cabinet or tile can still show along an edge, between the few spots sampled above."""
        if f.calc_area() < 100 * IN**2:
            return False
        a, b, c = [v.co for v in f.verts]
        for i in range(1, 24):
            for j in range(1, 24 - i):
                p = a + (b - a) * i / 24 + (c - a) * j / 24
                d = f.normal
                if open_to(p + d * 0.02 * IN, d):
                    return True
        return False

    def open_to(p, d, near=6):
        """Whether a spot has room before it that way. Meeting the back of a face means it is inside a hollow piece."""
        if tree.ray_cast(p, d, near * IN)[0]:
            return False
        _, normal, _, _ = tree.ray_cast(p, d)
        return normal is None or normal.dot(d) < 0

    for f in bm.faces:
        if "cut" in names[f.material_index].split(", ")[0].split():
            continue  # drawn where something is cut away, so it may lie inside
        c, n = f.calc_center_median(), f.normal
        free = tried = 0
        small = slit and f.calc_area() < 4 * IN**2
        for p in [c] + [c.lerp(v.co, k) for v in f.verts for k in (0.4, 0.85)]:
            for r in rays:
                d = r if r.dot(n) > 0 else -r
                if d.dot(n) > 0.15:
                    tried += 1
                    free += open_to(p + n * 0.02 * IN, d, slit if small else 6)
        if (not free if small else free < 0.05 * tried) and not shows(f):
            gone.append(f)
    if slit:  # a small face at the edge of a gap can be missed by every ray, so what touches a kept face stays too
        hidden = set(gone)
        edge = {v for f in bm.faces if f not in hidden for v in f.verts}
        gone = [
            f for f in gone if edge.isdisjoint(f.verts) or f.calc_area() > 4 * IN**2
        ]
    print("culled", len(gone), "of", len(bm.faces))
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()


cull(room)


def own_normals(o):
    """Gives a surface back the normals it was fitted with, which its triangles only approximate."""
    own = o.data.attributes.get("own")
    if own:
        v = np.empty(len(own.data) * 3, np.float32)
        own.data.foreach_get("vector", v)
        o.data.normals_split_custom_set(v.reshape(-1, 3).tolist())


def one(name, objects):
    """Joins one moving thing's pieces."""
    if any("own" in o.data.attributes for o in objects):
        for o in objects:
            if "own" not in o.data.attributes:
                v = np.empty(len(o.data.loops) * 3, np.float32)
                o.data.corner_normals.foreach_get("vector", v)
                o.data.attributes.new("own", "FLOAT_VECTOR", "CORNER").data.foreach_set(
                    "vector", v
                )
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    objects[0].name = name
    own_normals(objects[0])
    return objects[0]


movers = {n: one(f"move_{n}", objects) for n, (_, objects, _) in moving.items()}
move_panes = {
    n: one(f"moveglass_{n}", clear) for n, (_, _, clear) in moving.items() if clear
}
kinds = {n: kind for n, (kind, _, _) in moving.items()}
cars, doors, props = (
    [movers[n] for n in movers if kinds[n] == k] for k in ("car", "door", "prop")
)
solid, all_of = [room, *doors], [room, *movers.values()]


def unwrap(objects, size, **more):
    """One atlas for all of them."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(60), island_margin=1.5 / size, area_weight=0, **more
    )
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=1.5 / size, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def stage(shown=(), ajar=0, out=False):
    """Sets which cars are parked, how far the door is open, and whether the loose props are out."""
    for o in cars:
        o.hide_render = o not in shown
    for o in props:
        o.hide_render = not out
    for n, o in movers.items():
        if kinds[n] == "door":
            o.matrix_world = R.pose(n, ajar)


for o in all_of:
    for layer in list(o.data.uv_layers):  # round pieces come with their own
        o.data.uv_layers.remove(layer)
    o.data.uv_layers.new(name="light")
unwrap(all_of, SIZE, correct_aspect=False)
room.data.calc_loop_triangles()
print("room triangles", len(room.data.loop_triangles))
# the shell behind each kept surface would shade it, so the room's own surfaces sit just in front of it
im = bpy.data.images.new("bake", SIZE, SIZE, float_buffer=True, alpha=False)
for m in {m.name: m for o in all_of for m in o.data.materials}.values():
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = im
    m.node_tree.nodes.active = n


def bake(kind="DIFFUSE", objects=None, im=im, add=False):
    if objects is None:
        return gather(kind)
    t = time.time()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = objects[0]
    for o in objects:
        o.select_set(True)
    side = im.size[0]
    if kind == "DIFFUSE":
        bpy.ops.object.bake(
            type="DIFFUSE",
            pass_filter={"DIRECT", "INDIRECT"},
            margin=0,
            use_clear=not add,
        )
    elif kind == "BOUNCE":
        bpy.ops.object.bake(
            type="DIFFUSE", pass_filter={"INDIRECT"}, margin=0, use_clear=not add
        )
    elif kind == "NORMAL":
        bpy.ops.object.bake(
            type="NORMAL", normal_space="OBJECT", margin=0, use_clear=not add
        )
    else:
        bpy.ops.object.bake(type=kind, margin=0, use_clear=not add)
    a = np.empty(side * side * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(side, side, 4)[::-1, :, :3].copy(), time.time() - t


def gather(kind="DIFFUSE", ajar=0):
    """The room as it is with the cars away, and the cars as they stand in it. The second bake keeps what the first wrote."""
    stage((), ajar)
    a, s = bake(kind, solid)
    if len(all_of) > len(solid):
        stage(cars, ajar, True)
        a, t = bake(kind, cars + props, add=True)
        s += t
    return a, s


def shifted(a, dy, dx):
    return np.roll(a, (dy, dx), (0, 1))


lib = max(
    p
    for n in ("libOpenImageDenoise.so*", "libOpenImageDenoise.dylib")
    for p in glob.glob(os.path.join(sys.prefix, "lib/python*/site-packages/bpy/lib", n))
)
D = ctypes.CDLL(lib)
P = ctypes.c_void_p
for n, res, args in (
    ("NewDevice", P, [ctypes.c_int]),
    ("CommitDevice", None, [P]),
    ("NewFilter", P, [P, ctypes.c_char_p]),
    (
        "SetSharedFilterImage",
        None,
        [P, ctypes.c_char_p, P, ctypes.c_int] + [ctypes.c_size_t] * 5,
    ),
    ("SetFilterBool", None, [P, ctypes.c_char_p, ctypes.c_bool]),
    ("CommitFilter", None, [P]),
    ("ExecuteFilter", None, [P]),
    ("GetDeviceError", ctypes.c_int, [P, ctypes.POINTER(ctypes.c_char_p)]),
):
    f = getattr(D, "oidn" + n)
    f.restype, f.argtypes = res, args
device = D.oidnNewDevice(1)
D.oidnCommitDevice(device)


def smooth(a, colour=False):
    """Open Image Denoise, straight from the library Blender ships; baking has no denoise step of its own."""
    src = np.ascontiguousarray(
        np.stack(
            [spread(a[..., i], 24) for i in range(3)]
            if colour
            else [spread(a.mean(-1), 24)] * 3,
            -1,
        ),
        np.float32,
    )
    out = np.empty_like(src)
    f = D.oidnNewFilter(device, b"RT")
    D.oidnSetFilterBool(f, b"hdr", True)
    for n, i in ((b"color", src), (b"output", out)):
        D.oidnSetSharedFilterImage(f, n, i.ctypes.data, 3, SIZE, SIZE, 0, 0, 0)
    D.oidnCommitFilter(f)
    D.oidnExecuteFilter(f)
    why = ctypes.c_char_p()
    if D.oidnGetDeviceError(device, ctypes.byref(why)):
        raise RuntimeError(why.value)
    return (
        np.stack([spread(soften(out[..., i])) for i in range(3)], -1)
        if colour
        else spread(soften(out[..., 0]))
    )


def soften(a):
    """Averages each texel with its neighbours in the room, not in the atlas, so curved pieces cut into small islands come out as clean as flat ones."""
    v = a[seen]
    near = v[neighbours]
    mid = np.median(v[alike], 1)
    near = np.clip(near, mid[:, None] * 0.5, mid[:, None] * 2)
    out = np.zeros_like(a)
    out[seen] = (near * weights).sum(1) / weights.sum(1)
    lost = covered & ~seen
    out[lost] = out[seen][nearest]
    if against.any():
        out[against] = out[exposed].mean()
    return out


def spread(a, rings=6, covered=None):
    """Bleeds each island outward so bilinear sampling never meets the empty atlas."""
    a, have = a.copy(), (globals()["covered"] if covered is None else covered).copy()
    for _ in range(rings):
        s = sum(shifted(a * have, *d) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        n = sum(
            shifted(have, *d).astype(np.float32)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )
        fill = ~have & (n > 0)
        a[fill] = (s / np.maximum(n, 1))[fill]
        have |= fill
    return a


S.cycles.samples = 1
position, _ = bake("POSITION")
normal, _ = bake("NORMAL")
normal = normal * 2 - 1
S.cycles.samples = SAMPLES
covered = np.abs(position).sum(-1) > 1e-6
theirs = np.zeros_like(covered)  # the texels of what comes and goes
if cars + props:
    stage((), 0)
    theirs = covered & ~(np.abs(bake("POSITION", solid)[0]).sum(-1) > 1e-6)
texel = math.sqrt(sum(p.area for o in all_of for p in o.data.polygons) / covered.sum())
print("texel inches", round(texel / IN, 2), "used", round(covered.mean(), 2))
layers, blob, far_blob, unpacked = [], [], [], {}
shares, far_shares = [], []


def store(name, a, top=None):
    # what falls on each paper shade, read from the surfaces around it
    near = {e: round(float(a[beside[e]].mean()), 5) for e in papers}
    # square root keeps the dark steps fine enough for 8 bits
    if not top:
        top = float(np.percentile(a[a > 0], 99.98))
        top = min(top, WHITE or top)
    unpacked[name] = a
    layers.append({"id": name, "scale": round(top, 5), "near": near})
    pack = lambda a: np.round(255 * np.sqrt(np.clip(a / top, 0, 1))).astype(np.uint8)
    blob.append(pack(a))
    far_blob.append(pack(thin(a)))


# a room as tight as a closet says how near something must stand to count as covering a surface
world.light_settings.distance = 2 * IN
near = bake("AO")[0].mean(-1)
world.light_settings.distance = getattr(R, "NEAR", 36) * IN
a, s = bake("AO")
# texels buried where two pieces meet carry no light and would bleed out as dark dashes; a narrow gap is only dim, and its light is real
seen = covered & (near > 0.04)
# a car's panel gaps are thinner than a texel, and its paint would carry their shadow in beads: they are drawn dark instead
seen &= ~theirs | (near > 0.7)
# what faces a wall within OPEN_BACKS inches shows once that wall is lowered, so it gets the light an upright surface out in the room has
against = np.zeros_like(covered)
if getattr(R, "OPEN_BACKS", False):
    px, pz = position[..., 0] / IN, -position[..., 1] / IN
    for x, z, w, d in R.ROOM:
        for side, gap in (
            (-normal[..., 0], px - x),
            (normal[..., 0], x + w - px),
            (normal[..., 1], pz - z),
            (-normal[..., 1], z + d - pz),
        ):
            against |= covered & (side > 0.9) & (gap > 0) & (gap < R.OPEN_BACKS)
    # so do the side walls behind a cabinet that goes down with its wall: (x, z, width, depth, foot)
    for x, z, w, d, foot in getattr(R, "BEHIND", ()):
        against |= (
            covered
            & (px > x)
            & (px < x + w)
            & (pz > z)
            & (pz < z + d)
            & (position[..., 2] / IN > foot)
        )
seen &= ~against
exposed = seen & (a.mean(-1) > 0.5) & (np.abs(normal[..., 2]) < 0.3)
print("buried", round(float((covered & ~seen).sum() / covered.sum()), 3))
# a parked car's tires must not shade the floor they stand on, which shows when it is gone: cars and room take no light from each other
apart = np.concatenate((position, theirs[..., None] * 10.0), -1)
tree = cKDTree(apart[seen])
gap, neighbours = tree.query(apart[seen], k=56, distance_upper_bound=3 * IN, workers=8)
alone = ~np.isfinite(gap)
neighbours = np.where(alone, np.arange(len(gap))[:, None], neighbours)
facing = np.clip((normal[seen][neighbours] * normal[seen][:, None]).sum(-1), 0, 1)
weights = np.where(alone, 0, np.exp(-((gap / (1.3 * IN)) ** 2)) * facing**12).astype(
    np.float32
)
weights[:, 0] = np.maximum(weights[:, 0], 1e-4)
# stray values are judged against the nearest nine that face the same way: under a thin panel lies its dark back, nearer than most of its front
order = np.argsort(facing < 0.5, 1, kind="stable")[:, :9]
order[np.take_along_axis(facing, order, 1) < 0.5] = 0
alike = np.take_along_axis(neighbours, order, 1)
# a dark cranny borrows from a surface that faces its way, even two feet off, before one hidden just behind it that faces another
place = np.concatenate((apart, normal * 24 * IN), -1)
_, nearest = cKDTree(place[seen]).query(place[covered & ~seen], workers=8)
places = position[..., [0, 1, 2]] / IN
beside = {
    e: seen
    & (np.hypot(places[..., 0] - f["x"], -places[..., 1] - f["y"]) < reach)
    & (places[..., 2] > low)
    for e, (_, _, reach, low) in papers.items()
    for f in floor["fixtures"]
    if f["entity"] == e
}


# ---- the same room for floor views: a tenth of the triangles, its light copied from the full room's surfaces
def slim(o, goal, smallest=5, close=False, keeps=()):
    """A copy of `o` cut to `goal` triangles, without the loose pieces under `smallest` inches. One that is seen from close by keeps the corners of its walls, and `keeps` names materials whose corners stay: lines drawn flat in a door would otherwise smear across it."""
    o = o.copy()
    o.data = o.data.copy()
    S.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01 * IN)
    left = set(bm.verts)
    tiny = []
    while left:
        piece, edge = set(), [left.pop()]
        while edge:
            v = edge.pop()
            piece.add(v)
            edge += [w for e in v.link_edges if (w := e.other_vert(v)) in left]
            left.difference_update(edge)
        box = np.array([v.co[:] for v in piece])
        if np.linalg.norm(np.ptp(box, 0)) < smallest * IN:
            tiny += piece
    bmesh.ops.delete(bm, geom=tiny, context="VERTS")
    bm.to_mesh(o.data)
    bm.verts.index_update()
    corners = {
        v.index
        for f in bm.faces
        if (close and f.calc_area() > 150 * IN**2)
        or o.data.materials[f.material_index].name in keeps
        for v in f.verts
    }
    bm.free()
    o.data.calc_loop_triangles()
    m = o.modifiers.new("slim", "DECIMATE")
    m.ratio = min(1, goal / len(o.data.loop_triangles))
    if corners:
        free = o.vertex_groups.new(name="free")
        free.add([v.index for v in o.data.vertices if v.index not in corners], 1, "ADD")
        m.vertex_group = "free"
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    o.data.calc_loop_triangles()
    print("line far", o.name, len(o.data.loop_triangles), "triangles")
    o.hide_render = True
    return o


far_moves = {
    n: slim(o, getattr(R, "FAR_MOVES", {}).get(n, 400), 1.5) for n, o in movers.items()
}
for o in far_moves.values():
    own_normals(o)
far = slim(
    room,
    FAR_TRIANGLES,
    *((2, True) if hasattr(R, "CLOSE") else ()),
    keeps=getattr(R, "FAR_KEEPS", ()),
)
far_glows = [slim(g, 700 if "lamp" in g.name else 200, 0) for g in glows]
far_loose = [slim(o, 900, 1) for o in loose]
fars = [far, *far_moves.values()]
unwrap(fars, FAR)
far_im = bpy.data.images.new("far", FAR, FAR, float_buffer=True, alpha=False)
slots = [
    n
    for m in {m.name: m for o in all_of for m in o.data.materials}.values()
    for n in m.node_tree.nodes
    if n.type == "TEX_IMAGE" and n.image == im
]
for o in fars:
    o.hide_render = False
S.cycles.samples = 1
for n in slots:
    n.image = far_im
far_position, _ = bake("POSITION", fars, far_im)
far_ours, _ = bake(
    "POSITION", [far, *(far_moves[n] for n in movers if kinds[n] == "door")], far_im
)
far_theirs = (np.abs(far_position).sum(-1) > 1e-6) & ~(np.abs(far_ours).sum(-1) > 1e-6)
far_normal, _ = bake("NORMAL", fars, far_im)
for n in slots:
    n.image = im
S.cycles.samples = SAMPLES
for o in fars:
    o.hide_render = True
far_covered = np.abs(far_position).sum(-1) > 1e-6
far_apart = np.concatenate((far_position, far_theirs[..., None] * 10.0), -1)
gap, far_from = tree.query(far_apart[far_covered], k=48, workers=8)
facing = np.clip(
    (normal[seen][far_from] * (far_normal[far_covered] * 2 - 1)[:, None]).sum(-1), 0, 1
)
far_weights = np.exp(-((gap / (1.5 * IN)) ** 2)) * facing**6 + 1e-6 / (gap + 1e-3)
far_weights /= far_weights.sum(1, keepdims=True)


def thin(a):
    """Reads a full light map at the simplified room's texels."""
    out = np.zeros((FAR, FAR), np.float32)
    out[far_covered] = (a[seen][far_from] * far_weights).sum(1)
    return spread(out, 6, far_covered)


def divide(parts):
    """Keeps what share of a lamp's light each of its zones gives each texel. Shares change slowly across a surface, so half the resolution holds them; the last is what the others leave."""
    layers[-1]["zones"] = {"count": len(parts), "layer": len(shares)}

    def pack(parts):
        whole = sum(parts)
        dim = 1e-3 * whole.max()
        a = [(p + dim * p.sum() / whole.sum()) / (whole + dim) for p in parts[:4]]
        a = np.stack(a + [np.zeros_like(whole)] * (4 - len(a)), -1)
        return np.round(255 * np.clip(a, 0, 1)).astype(np.uint8)

    lit = covered.reshape(SIZE // 2, 2, SIZE // 2, 2).sum((1, 3))

    def halve(a):
        a = (a * covered).reshape(SIZE // 2, 2, SIZE // 2, 2).sum((1, 3))
        return spread(a / np.maximum(lit, 1), 6, lit > 0)

    shares.append(pack([halve(p) for p in parts]))
    far_shares.append(pack([thin(p) for p in parts]))


def vary(name, kind):
    """What moving things change of a layer: the layer again with the door open, and the share of the light each car leaves the room when only it is parked. Dividing the two lets the page put any mix of them together."""
    if doors:
        store(f"{name}:open", smooth(gather(kind, 1)[0]))
    for ajar, tail in (
        ((0, ""), (1, ":open")) if doors and name == "sky" else ((0, ""),)
    ):
        without = unpacked[name + tail]
        for n, o in movers.items():
            if kinds[n] != "car":
                continue
            stage((o,), ajar)
            shaded = bake(kind, solid)[0]
            shaded[theirs] = without[theirs][:, None]
            shaded = smooth(shaded)
            least = 0.02 * float(without[seen].mean())
            left = spread(np.where(theirs, 1, (shaded + least) / (without + least)), 24)
            store(f"{n}:{name}{tail}", np.clip(left, 0, 1.5), 1.5)


store("ao", smooth(a))
print("ao", round(s, 1))
sky.inputs[1].default_value = 1
a, s = bake()
a = smooth(a)
store("sky", a)
if moving:  # the page looks for the ambient and the sky in the first two layers
    vary("ao", "AO")
    vary("sky", "DIFFUSE")
sky.inputs[1].default_value = 0
print("sky", round(s, 1), a.mean())
# cleaning up takes one core far longer than the bake takes the GPU, so the other cores do it while the next light bakes
cores = ThreadPoolExecutor(min(8, os.cpu_count() or 1))
lit_by = []
for e in lamps:
    for k, o in only.items():
        o.hide_render = e != k
    switch(e, True)
    S.cycles.samples = 2
    stage()
    probe = bake(objects=[room])[0].mean()
    S.cycles.samples = SAMPLES
    if probe < FAINT:
        switch(e, False)
        continue
    parts, s = [], 0
    for part in zones[e] if e in zones else [lamps[e]]:
        for o in lamps[e]:
            o.hide_render = o not in part
        a, t = bake()
        parts.append(cores.submit(smooth, a))
        s += t
    lit_by.append((e, s, parts))
    switch(e, False)
for e, s, parts in lit_by:
    parts = [p.result() for p in parts]
    a = sum(parts)
    level = float(a.mean())
    print(e, round(s, 1), "mean", round(level, 5))
    if level > FAINT:
        store(e, a)
        if e in zones:
            divide(parts)
        elif moving and e.startswith("light.") and (SPILLS is None or e in SPILLS):
            switch(e, True)
            vary(e, "DIFFUSE")
            switch(e, False)


# ---- the sun, bounced: direct sunlight is drawn live, so only what it does after its first hit is stored, once per sun position
def heading(dec, hour, lat):
    """Unit vector toward the sun in plan axes (x, z, up); +x points 3.6 degrees west of north."""
    d, h, p = map(math.radians, (dec, hour, lat))
    up = math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(h)
    bearing = math.atan2(
        -math.sin(h), math.tan(d) * math.cos(p) - math.sin(p) * math.cos(h)
    ) + math.radians(3.6)
    flat = math.sqrt(max(0, 1 - up * up))
    return math.cos(bearing) * flat, math.sin(bearing) * flat, up


DECS, HOURS = [-23.44, -12, 0, 12, 23.44], list(range(-90, 106, 15))
if "--few" in sys.argv:
    DECS, HOURS = [-23.44], [15, 30]
lat = json.load(open("site/home.json"))["lat"]
d = bpy.data.lights.new("sun", "SUN")
d.energy = 1
d.angle = math.radians(0.53)
sun = bpy.data.objects.new("sun", d)
S.collection.objects.link(sun)
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT + "/sun/far")
if hasattr(R, "STAIN"):
    R.picture().save(f"{OUT}/{R.STAIN['image']}", quality=92, method=6)
S.cycles.samples = max(64, SAMPLES // 2)


def keep_sun(tail, r, dec, c, hour, a, s):
    """Cleans up and saves one sun position."""
    a = smooth(a * math.pi, True)
    top = max(1e-4, float(np.percentile(a[seen], 99.8)))
    name = f"{tail}{r}-{c}.webp"
    for folder, light in (
        (OUT + "/sun/", a),
        (OUT + "/sun/far/", np.stack([thin(a[..., i]) for i in range(3)], -1)),
    ):
        Image.fromarray(
            np.round(255 * np.sqrt(np.clip(light / top, 0, 1))).astype(np.uint8)
        ).save(folder + name, quality=88, method=4)
    print("sun", dec, hour, tail, round(s, 1), "mean", a[seen].mean(0).round(4))
    return {
        "row": r,
        "column": c,
        "file": name,
        "scale": round(top, 5),
        "near": {e: [round(float(x), 5) for x in a[beside[e]].mean(0)] for e in papers},
    }


suns, suns_open = [], []
for r, dec in enumerate(DECS):
    for c, hour in enumerate(HOURS):
        v = heading(dec, hour, lat)
        if v[2] < 0.03:
            continue
        sun.rotation_euler = (
            Vector((v[0], -v[1], v[2])).to_track_quat("Z", "Y").to_euler()
        )
        for ajar, tail in ((0, ""), (1, "open-")) if doors else ((0, ""),):
            (suns_open if ajar else suns).append(
                cores.submit(keep_sun, tail, r, dec, c, hour, *gather("BOUNCE", ajar))
            )
suns, suns_open = ([s.result() for s in part] for part in (suns, suns_open))
if (
    not shares
):  # no gradient light reaches this room; the page still wants a layer to read
    shares.append(np.zeros((SIZE // 2, SIZE // 2, 4), np.uint8))
    far_shares.append(np.zeros((FAR, FAR, 4), np.uint8))
for name, maps in (
    ("full.light", blob),
    ("far.light", far_blob),
    ("full.zones", shares),
    ("far.zones", far_shares),
):
    # each row as its difference from the one above, which the page adds back up
    rows = np.concatenate(maps)
    rows[1:] -= rows[:-1].copy()
    rows.tofile(f"{OUT}/{name}")
json.dump(
    {
        "edges": R.EDGES,
        "roof": R.ROOF,
        # how far crown molding stands into the room, so it goes down with its wall
        "crown": getattr(R, "CROWN", 5.6),
        "canvas": R.CANVAS,
        # a deck under the open sky, which the page exposes like the yard
        "outdoors": getattr(R, "OUTDOORS", False),
        # open ground, which goes with the yard round it: it stays when a room opens
        "grounds": getattr(R, "GROUNDS", False),
        "rise": getattr(R, "RISE", None),
        "mirrors": getattr(R, "MIRRORS", None),
        "stain": getattr(R, "STAIN", None),
        "size": SIZE,
        "far": FAR,
        "layers": layers,
        "sun": {"decs": DECS, "hours": HOURS, "at": suns},
        "sunOpen": {"decs": DECS, "hours": HOURS, "at": suns_open}
        if suns_open
        else None,
        "sunk": SUNK,
        "moves": kinds,
        "motion": getattr(R, "MOTION", None),
    },
    open(OUT + "/room.json", "w"),
)
stage(cars, 0, True)
for m in {m.name: m for o in all_of for m in o.data.materials}.values():
    m.node_tree.nodes.remove(m.node_tree.nodes.active)
lowered = set()
for name, objects in (
    ("full", (room, *glows, *loose, *panes, *movers.values(), *move_panes.values())),
    (
        "far",
        (
            far,
            *far_glows,
            *far_loose,
            *(o for o in panes if o.data.materials[0].name in ("stain", "netting")),
            *far_moves.values(),
            *move_panes.values(),
        ),
    ),
):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
        # full versions of what moves are named after it, and so are the light ones
        if o in far_moves.values():
            n = next(n for n in far_moves if far_moves[n] == o)
            movers[n].name, o.name = f"full_{n}", f"move_{n}"
        o.matrix_world = (
            Matrix.Translation((0, 0, (0 if o in lowered else -SUNK) * IN))
            @ o.matrix_world
        )
        lowered.add(o)
    bpy.ops.export_scene.gltf(
        filepath=f"{OUT}/{name}.glb",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
    )
