"""Models the living room inside the whole house shell and bakes one light map per lamp.
room.py [size] [samples] [--still]. Writes dist/room.glb, dist/room.light, dist/room.json, and room.far.* and sun/far, the lighter version floor views draw."""

import ctypes
import glob
import json
import math
import os
import shutil
import sys
import time

sys.path.insert(0, "model")
import bpy  # first: it puts addon_utils and mathutils on the path

import addon_utils
import furniture as F
from kit import *
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

SIZE, SAMPLES = int(sys.argv[1]), int(sys.argv[2])
FAR = 512  # the light map of the simplified room that floor views draw
FULL, SILL, HEAD, UP, TALL, PANE = 108, 30, 84, 117, 117, 79
vault = lambda z: min(
    204, 96 + 0.83 * (z - 190)
)  # the scan: 8 ft at the windows, 17 ft past the ridge
SKYLIGHTS = [(710, 732, 222, 250), (801, 824, 222, 250)]
house = json.load(open("dist/house.json"))
main, second = [
    next(f for f in house["floors"] if f["id"] == i) for i in ("main", "second")
]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
S = bpy.context.scene

# ---- the house around the room: only there to block, bounce and admit light
shell = []


def slope(x0, x1, z0, z1, low, thick, mat):
    """A slab whose underside follows low(z)."""
    o = box("shell", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0, 1, mat)
    for v in o.data.vertices:
        z = -v.co.y / IN
        v.co.z = (low(z) + (thick if v.co.z > 0.5 * IN else 0)) * IN
    return o


def rect(r, y0, y1, mat):
    shell.append(
        box("shell", r[0] + r[2] / 2, r[1] + r[3] / 2, r[2], r[3], y0, y1, mat)
    )


span = lambda o, t=6: [
    min(o[0], o[2]) - (t / 2 if o[0] == o[2] else 0),
    min(o[1], o[3]) - (t / 2 if o[1] == o[3] else 0),
    abs(o[2] - o[0]) or t,
    abs(o[3] - o[1]) or t,
]
for floor, y in ((main, 0), (second, UP)):
    for w in floor["walls"]:
        if (y and w[1] == 179.8 and w[0] > 640 and w[0] < 900) or (
            y and w[:2] == [642.4, 179.8]
        ):
            continue
        if y and w[0] == 920.3:
            rect([w[0], 179.8, w[2], 65.2], y, y + UP, "wall")
            rect([w[0], 307, w[2], 263.9], y, y + UP, "wall")
            rect([w[0], 245, w[2], 62], y, y + 3, "wall")
            shell.append(
                slope(
                    w[0],
                    w[0] + w[2],
                    245,
                    307,
                    lambda z: 138 + (z - 245) * 0.645,
                    60,
                    "wall",
                )
            )
            continue
        rect(w, y, y + UP, "wall")
    if y:
        rect([626.2, 186.3, 5.2, 150], y, y + UP, "wall")
    for w in floor["windows"]:
        if y and w[1] == 182.8 and w[0] > 700:
            continue
        rect(span(w), y, y + (w[4] if len(w) > 4 else SILL), "wall")
        rect(span(w), y + HEAD, y + UP, "wall")
    for d in floor["doors"]:
        rect(span(d), y if d[1] > 700 or d[0] == d[2] else y + HEAD, y + UP, "wall")
for s in main["slabs"]:
    r = [s["rect"][0] - 3.5, s["rect"][1] - 3.5, s["rect"][2] + 7, s["rect"][3] + 7]
    rect(r, -6, -0.05, "floor")
    if s["room"] not in ("wood_deck", "covered_deck", "living_room", "foyer"):
        rect(r, FULL, UP, "ceiling")
for r in [[340, 175, 286, 620], [626, 376, 314, 419]]:
    rect(r, 2 * UP, 2 * UP + 6, "ceiling")
edges = [626, *(v for s in SKYLIGHTS for v in s[:2]), 928]
for i, (a, b) in enumerate(zip(edges, edges[1:])):
    for z0, z1 in [(178, 222), (250, 320)] if i % 2 else [(178, 320)]:
        shell.append(slope(a, b, z0, z1, vault, 7, "ceiling"))
rect([626, 320, 302, 58], 204, 211, "ceiling")
box("shell", 640, 450, 9000, 9000, -45, -40, "ground")
shell.append(bpy.data.objects["shell"])

# ---- the room's own surfaces
ROOM = [[631.2, 186.8, 290.8, 182.8], [615, 337, 16.2, 32.6]]
WINDOW, DOOR = [756.9, 179.8, 95.7, 6.5], [712.9, 179.8, 37.5, 6.5]
LOW = next(w[4] for w in main["windows"] if len(w) > 4)
inside = lambda x, z, rs: any(
    r[0] < x < r[0] + r[2] and r[1] < z < r[1] + r[3] for r in rs
)
solids = main["walls"]
region = ROOM + [WINDOW, DOOR]
cuts = [
    sorted({v for r in solids + region + [WINDOW] for v in (r[i], r[i] + r[i + 2])})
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
            n = (0, sign, 0) if i == 0 else (sign, 0, 0)
            f = side + sign * 0.12
            P = lambda t, y: (t, f, y) if i == 0 else (f, t, y)
            keep.append(
                quad("wall", [P(p, y0), P(q, y0), P(q, y1), P(p, y1)], n, "wall")
            )
            if y0 == 0:
                runs.append((i, p, q, side + sign * 0.4, sign))


for w in solids:
    wall_faces(w, 0, TALL, solids)
region = ROOM
wall_faces(WINDOW, 0, LOW, solids)
wall_faces(WINDOW, PANE, TALL, solids)
wall_faces(DOOR, HEAD - 2, TALL, solids)
for i, p, q, f, sign in runs:
    P = lambda t, o, y: (t, o, y) if i == 0 else (o, t, y)
    face, back = f + sign * 0.4, f - sign * 0.2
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


keep = [weld(keep), weld(skirts)]
floors = [[627.7, 183, 297.8, 190], [614.7, 337, 14, 36]]
for x, z, w, d in floors:
    keep.append(
        quad(
            "floor",
            [(x, z, 0.3), (x + w, z, 0.3), (x + w, z + d, 0.3), (x, z + d, 0.3)],
            (0, 0, 1),
            "floor",
        )
    )
keep += F.windows(*WINDOW[:3], LOW, PANE, 3) + F.shutter_door(*DOOR[:3], HEAD - 2)

# ---- furniture and lamps
light = lambda name: next(f for f in main["fixtures"] if f["entity"] == "light." + name)
glows = []
FACE, HEARTH, SCREEN = 631.4, 279, 281
keep += (
    F.panelled(FACE, 187, 336, TALL, (HEARTH - 31, HEARTH + 31, 52))
    + F.fireplace(FACE + 0.5, HEARTH)
    + F.bookcase(614.6, 630.6, 337.2, 370.8, 112)
    + F.cabinet(FACE + 0.6, 196, 238)
)
keep += (
    F.rug(740, 282, 164, 120)
    + F.sectional(808, 289)
    + F.live_table(875, 277, 38, 86)
    + F.placemats(875, 277)
    + F.toy_box(779.5, 195.2)
    + F.register(838, 193.5)
    + F.outlet(700, 187, "x")
    + F.outlet(866, 187, "x")
)
keep += [
    o
    for x, z, a in [
        (875 + s * 26, z, 90 + s * 90) for s in (-1, 1) for z in (251, 277, 303)
    ]
    for o in F.chair(x, z, a)
]
keep += (
    F.tower(657, 200)
    + F.tower(641, 354)
    + F.subwoofer(651, 327)
    + F.surround(816, 230, 165)
    + F.surround(816, 326, 195)
    + F.lounge(676, 242)
    + F.wire_table(694, 212)
    + F.tray_table(782, 209)
    + F.purifier(912, 363)
)
robot = F.matic()
keep += [
    box("dock", 656, 369.4, 11, 2.4, 0.3, 7, "white", 0.8, 3),
    box("dock foot", 656, 366, 9, 6, 0.3, 1.3, "white"),
]


def lamp(pair):
    keep.extend(pair[0])
    glows.extend(pair[1])


for n in ("living_room_front_right_floor_lamp", "living_room_rear_center_floor_lamp"):
    f = light(n)
    lamp(F.cone_lamp(f["entity"], f["x"], f["y"]))
for n in ("living_room_floor_light_left", "living_room_floor_light_right"):
    f = light(n)
    lamp(F.signe(f["entity"], f["x"], f["y"], f["beam"]["angle"]))
f = light("living_room_wall_wash_right")
lamp(F.wall_wash(f["entity"], f["x"], f["y"], f["beam"]["angle"]))
for g in glows:
    g.visible_diffuse = g.visible_shadow = False


def emitter(kind, f, y, **kw):
    d = bpy.data.lights.new(f["entity"], kind)
    d.energy = 40
    for k, v in kw.items():
        setattr(d, k, v)
    o = bpy.data.objects.new("lamp:" + f["entity"], d)
    S.collection.objects.link(o)
    o.location = at(f["x"], f["y"], y)
    o.hide_render = True
    return o


def aim(o, angle, up=0, forward=0):
    a, e = math.radians(angle), math.radians(up)
    v = Vector((math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    o.location += v * forward * IN
    return o


papers = {}
WATTS = 14


def paper(o, watts):
    """Makes a lamp's shade light the room by itself. A bulb of w watts sends w / 4 pi per steradian, and matte paper spreads what it passes over pi."""
    m = o.data.materials[0] = material("shade").copy()
    t = m.node_tree
    glow = t.nodes.new("ShaderNodeVertexColor")
    glow.layer_name = "glow"
    power = t.nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = 0
    t.links.new(glow.outputs[0], power.inputs[0])
    t.links.new(
        power.outputs[0], t.nodes["Principled BSDF"].inputs["Emission Strength"]
    )
    t.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
    o.visible_diffuse = o.visible_shadow = True
    return power.inputs[1], watts / (4 * math.pi) / math.pi * F.PEAK


def switch(e, on):
    for o in lamps[e]:
        o.hide_render = not on
    if e in papers:
        papers[e][0].default_value = papers[e][1] if on else 0


lamps = {}
zones = {}  # the lamps that show several colors at once, from the lowest part up
TV = "media_player.living_room_living_room"
for f in main["fixtures"]:
    e = f["entity"]
    icon = f.get("icon", "")
    a = f.get("beam", {}).get("angle", 0)
    if e == TV:
        # the mount carries the screen from above the mantel to seat height, so its light is traced at both ends
        for key, out, y in ((TV, 21.4, 62), (TV + ":up", 11.4, 88)):
            lamps[key] = [
                aim(
                    emitter(
                        "AREA",
                        {**f, "x": FACE + out, "y": SCREEN},
                        y,
                        shape="RECTANGLE",
                        size=64 * IN,
                        size_y=36 * IN,
                    ),
                    0,
                )
            ]
        continue
    if not e.startswith("light."):
        continue
    elif icon == "hue:signe-gradient-floor":
        # Home Assistant reports a color for each fifth of the tube, the first at its foot
        zones[e] = lamps[e] = [
            aim(
                emitter(
                    "AREA",
                    f,
                    2 + 11 * (n + 0.5),
                    energy=40 / 5,
                    shape="RECTANGLE",
                    size=1 * IN,
                    size_y=11 * IN,
                ),
                a,
                0,
                1.5,
            )
            for n in range(5)
        ]
        continue
    elif icon == "hue:floor-spot":
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        zones[e] = lamps[e] = [
            aim(
                emitter(
                    "AREA",
                    {**f, "x": f["x"] + u * c, "y": f["y"] + u * s},
                    y,
                    energy=40 / 3,
                    shape="RECTANGLE",
                    size=1.7 * IN,
                    size_y=0.5 * IN,
                ),
                a,
                up,
                0.15,
            )
            for u, y, up in F.washer_lights()
        ]
        continue
    elif icon == "house:floor-lamp-full-shade":
        lamps[e] = [
            emitter(
                "POINT",
                {**f, "x": f["x"] + bx, "y": f["y"] + bz},
                y,
                shadow_soft_size=1.25 * IN,
            )
            for bx, bz, y in F.BULBS
        ]
        for q in lamps[e]:
            q.data.energy = WATTS
        papers[e] = paper(next(g for g in glows if g.name == "glow:" + e), WATTS)
        continue
    elif icon == "mdi:string-lights":
        o = emitter(
            "AREA",
            {**f, "x": 556, "y": 106},
            70,
            shape="RECTANGLE",
            size=388 * IN,
            size_y=2 * IN,
        )
    elif icon == "mdi:pine-tree":
        o = emitter("POINT", f, 40, shadow_soft_size=16 * IN)
    else:
        o = emitter(
            "POINT",
            f,
            66 if "torchiere" in icon else 50 if "floor-lamp" in icon else 40,
            shadow_soft_size=3 * IN,
        )
    lamps.setdefault(e, []).append(o)
world = bpy.data.worlds.new("sky")
S.world = world
world.use_nodes = True
sky = world.node_tree.nodes["Background"]
sky.inputs[0].default_value = (1, 1, 1, 1)
sky.inputs[1].default_value = 0

S.render.engine = "CYCLES"
if sys.platform == "darwin":
    gpu = bpy.context.preferences.addons["cycles"].preferences
    gpu.compute_device_type = "METAL"
    gpu.get_devices()
    for d in gpu.devices:
        d.use = d.type == "METAL"
    S.cycles.device = "GPU"
S.cycles.samples = SAMPLES
S.cycles.use_denoising = True
S.cycles.max_bounces = 6
S.cycles.diffuse_bounces = 6
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.cycles.sample_clamp_indirect = 4
if "--pendants" in sys.argv:
    import pendants

    S["pendants"] = sys.argv[sys.argv.index("--pendants") + 1 :]
    pendants.show(S, shell, keep, glows, lamps, switch, sky, vault, robot)
    sys.exit()
if "--still" in sys.argv:
    # the reference: a path-traced picture of the same scene
    for e, c in {
        "light.living_room_floor_light_left": (1, 0.13, 0.32),
        "light.living_room_floor_light_right": (0.19, 0.16, 1),
        "light.living_room_wall_wash_right": (1, 0.22, 0.09),
        "light.living_room_front_right_floor_lamp": (1, 0.62, 0.3),
        "light.living_room_rear_center_floor_lamp": (1, 0.62, 0.3),
    }.items():
        for o in lamps[e]:
            o.hide_render = False
            o.data.color = c
    for o in shell:
        o.visible_camera = False
    keep[0].visible_camera = "--walls" in sys.argv
    c = bpy.data.cameras.new("c")
    cam = bpy.data.objects.new("c", c)
    S.collection.objects.link(cam)
    cam.location = at(905, 440, 215)
    c.lens = 27
    c.clip_start = 0.1
    cam.rotation_euler = (
        (at(752, 268, 26) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    S.camera = cam
    S.render.resolution_x, S.render.resolution_y = 1200, 800
    S.view_settings.exposure = 1
    S.render.filepath = os.path.abspath("model/out/still.png")
    bpy.ops.render.render(write_still=True)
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
    tree = BVHTree.FromBMesh(bm)
    gone = []
    rng = np.random.default_rng(1)
    R = rng.normal(size=(20, 3))
    R /= np.linalg.norm(R, axis=1)[:, None]
    R = [Vector(r) for r in R]
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        free = tried = 0
        for p in [c] + [c.lerp(v.co, 0.85) for v in f.verts]:
            for r in R:
                d = r if r.dot(n) > 0 else -r
                if d.dot(n) > 0.15:
                    tried += 1
                    free += tree.ray_cast(p + n * 0.02 * IN, d, 6 * IN)[0] is None
        if free < 0.05 * tried:
            gone.append(f)
    print("culled", len(gone), "of", len(bm.faces))
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()


cull(room)
room.data.uv_layers.new(name="light")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(
    angle_limit=math.radians(60),
    island_margin=1.5 / SIZE,
    area_weight=0,
    correct_aspect=False,
)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=1.5 / SIZE, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
room.data.calc_loop_triangles()
print("room triangles", len(room.data.loop_triangles))
# the shell behind each kept surface would shade it, so the room's own surfaces sit just in front of it
im = bpy.data.images.new("bake", SIZE, SIZE, float_buffer=True, alpha=False)
for m in room.data.materials:
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = im
    m.node_tree.nodes.active = n


def bake(kind="DIFFUSE", o=room, im=im):
    t = time.time()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    side = im.size[0]
    if kind == "DIFFUSE":
        bpy.ops.object.bake(
            type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0
        )
    elif kind == "BOUNCE":
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"INDIRECT"}, margin=0)
    elif kind == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", normal_space="OBJECT", margin=0)
    else:
        bpy.ops.object.bake(type=kind, margin=0)
    a = np.empty(side * side * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(side, side, 4)[::-1, :, :3].copy(), time.time() - t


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
    mid = np.median(near[:, :9], 1)
    near = np.clip(near, mid[:, None] * 0.5, mid[:, None] * 2)
    out = np.zeros_like(a)
    out[seen] = (near * weights).sum(1) / weights.sum(1)
    lost = covered & ~seen
    out[lost] = out[seen][nearest]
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
texel = math.sqrt(sum(p.area for p in room.data.polygons) / covered.sum())
print("texel inches", round(texel / IN, 2), "used", round(covered.mean(), 2))
layers, blob, far_blob = [], [], []
shares, far_shares = [], []


def store(name, a):
    # what falls on each paper shade, read from the surfaces around it
    near = {e: round(float(a[beside[e]].mean()), 5) for e in papers}
    # square root keeps the dark steps fine enough for 8 bits
    top = float(np.percentile(a[a > 0], 99.8))
    layers.append({"id": name, "scale": round(top, 5), "near": near})
    pack = lambda a: np.round(255 * np.sqrt(np.clip(a / top, 0, 1))).astype(np.uint8)
    blob.append(pack(a))
    far_blob.append(pack(thin(a)))


world.light_settings.distance = 36 * IN
a, s = bake("AO")
# texels buried where two pieces meet carry no light and would bleed out as dark dashes
seen = covered & (a.mean(-1) > 0.04)
print("buried", round(float((covered & ~seen).sum() / covered.sum()), 3))
tree = cKDTree(position[seen])
gap, neighbours = tree.query(
    position[seen], k=56, distance_upper_bound=3 * IN, workers=8
)
alone = ~np.isfinite(gap)
neighbours = np.where(alone, np.arange(len(gap))[:, None], neighbours)
facing = np.clip((normal[seen][neighbours] * normal[seen][:, None]).sum(-1), 0, 1)
weights = np.where(alone, 0, np.exp(-((gap / (1.3 * IN)) ** 2)) * facing**12).astype(
    np.float32
)
weights[:, 0] = np.maximum(weights[:, 0], 1e-4)
_, nearest = tree.query(position[covered & ~seen], workers=8)
places = position[..., [0, 1, 2]] / IN
beside = {
    e: seen
    & (np.hypot(places[..., 0] - f["x"], -places[..., 1] - f["y"]) < 40)
    & (places[..., 2] > 12)
    for e in papers
    for f in main["fixtures"]
    if f["entity"] == e
}


# ---- the same room for floor views: a tenth of the triangles, its light copied from the full room's surfaces
def slim(o, goal, smallest=5):
    """A copy of `o` cut to `goal` triangles, without the loose pieces under `smallest` inches."""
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
    bm.free()
    o.data.calc_loop_triangles()
    m = o.modifiers.new("slim", "DECIMATE")
    m.ratio = min(1, goal / len(o.data.loop_triangles))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    o.data.calc_loop_triangles()
    print("line far", o.name, len(o.data.loop_triangles), "triangles")
    o.hide_render = True
    return o


far = slim(room, 8000)
far_glows = [slim(g, 700 if "lamp" in g.name else 200, 0) for g in glows]
far_robot = slim(robot, 900, 1)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = far
far.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(
    angle_limit=math.radians(60), island_margin=1.5 / FAR, area_weight=0
)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=1.5 / FAR, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
far_im = bpy.data.images.new("far", FAR, FAR, float_buffer=True, alpha=False)
slots = [
    n
    for m in room.data.materials
    for n in m.node_tree.nodes
    if n.type == "TEX_IMAGE" and n.image == im
]
far.hide_render = False
S.cycles.samples = 1
for n in slots:
    n.image = far_im
far_position, _ = bake("POSITION", far, far_im)
far_normal, _ = bake("NORMAL", far, far_im)
for n in slots:
    n.image = im
S.cycles.samples = SAMPLES
far.hide_render = True
far_covered = np.abs(far_position).sum(-1) > 1e-6
gap, far_from = tree.query(far_position[far_covered], k=48, workers=8)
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


store("ao", smooth(a))
print("ao", round(s, 1))
sky.inputs[1].default_value = 1
a, s = bake()
a = smooth(a)
store("sky", a)
sky.inputs[1].default_value = 0
print("sky", round(s, 1), a.mean())
set_ = box("tv", FACE + 20, SCREEN, 2, 66, 43, 81, "dark")
set_.hide_render = True
for e in lamps:
    set_.hide_render = e != TV
    switch(e, True)
    S.cycles.samples = 2
    probe = bake()[0].mean()
    S.cycles.samples = SAMPLES
    if probe < 0.0008:
        switch(e, False)
        continue
    parts, s = [], 0
    for part in [[o] for o in zones[e]] if e in zones else [lamps[e]]:
        for o in lamps[e]:
            o.hide_render = o not in part
        a, t = bake()
        parts.append(smooth(a))
        s += t
    a = sum(parts)
    level = float(a.mean())
    print(e, round(s, 1), "mean", round(level, 5))
    if level > 0.0008:
        store(e, a)
        if e in zones:
            divide(parts)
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
shutil.rmtree("dist/sun", ignore_errors=True)
os.makedirs("dist/sun/far")
suns = []
S.cycles.samples = max(64, SAMPLES // 2)
for r, dec in enumerate(DECS):
    for c, hour in enumerate(HOURS):
        v = heading(dec, hour, lat)
        if v[2] < 0.03:
            continue
        sun.rotation_euler = (
            Vector((v[0], -v[1], v[2])).to_track_quat("Z", "Y").to_euler()
        )
        a, s = bake("BOUNCE")
        a = smooth(a * math.pi, True)
        top = max(1e-4, float(np.percentile(a[seen], 99.8)))
        name = f"{r}-{c}.webp"
        for folder, light in (
            ("dist/sun/", a),
            ("dist/sun/far/", np.stack([thin(a[..., i]) for i in range(3)], -1)),
        ):
            Image.fromarray(
                np.round(255 * np.sqrt(np.clip(light / top, 0, 1))).astype(np.uint8)
            ).save(folder + name, quality=88, method=4)
        suns.append(
            {
                "row": r,
                "column": c,
                "file": name,
                "scale": round(top, 5),
                "near": {
                    e: [round(float(x), 5) for x in a[beside[e]].mean(0)]
                    for e in papers
                },
            }
        )
        print("sun", dec, hour, round(s, 1), "mean", a[seen].mean(0).round(4))
open("dist/room.light", "wb").write(np.stack(blob).tobytes())
open("dist/room.far.light", "wb").write(np.stack(far_blob).tobytes())
open("dist/room.zones", "wb").write(np.stack(shares).tobytes())
open("dist/room.far.zones", "wb").write(np.stack(far_shares).tobytes())
json.dump(
    {
        "room": "living_room",
        "open": [920.6, 370.9],
        "tall": TALL,
        "size": SIZE,
        "far": FAR,
        "layers": layers,
        "sun": {"decs": DECS, "hours": HOURS, "at": suns},
    },
    open("dist/room.json", "w"),
)
for m in room.data.materials:
    m.node_tree.nodes.remove(m.node_tree.nodes.active)
for name, objects in (
    ("room", (room, *glows, robot)),
    ("room.far", (far, *far_glows, far_robot)),
):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=f"dist/{name}.glb",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
    )
