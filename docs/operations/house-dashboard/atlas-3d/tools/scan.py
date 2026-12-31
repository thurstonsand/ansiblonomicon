"""Reads a Scaniverse GLB against the floor plan, in plan inches: x runs north, z east, y up from the finished floor.

scan.py ROOM survey                      renders the scan from above, unturned to plan, and lists its flat walls
scan.py ROOM fit YAW X Z [Y]             saves how it lands on the plan: turned YAW degrees, then moved by X, Z, Y inches
scan.py ROOM plan [TOP] [X0 X1 Z0 Z1]    looks down on everything under TOP inches (default 60), the plan's walls drawn over it
scan.py ROOM ceiling [FROM]              looks up at everything above FROM inches (default 70)
scan.py kitchen well                     compares the registered scan with the flat ceiling and the plan's WELL
scan.py ROOM wall north|south|east|west [NEAR] [X0 X1 Z0 Z1]   looks square at a wall from inside, dropping what is more than NEAR inches in front of it (default 60)
scan.py ROOM heights X Z [R]             lists the level surfaces within R inches of a spot (default 4), lowest first

A closet scanned on its own goes in a folder inside its room's: scan.py kitchen/pantry plan.

Pictures go in shots/scan-*.png with a grid every 10 inches, heavier every 50. Scans live in scan/ROOM/."""

import glob
import json
import math
import os
import sys

import bpy
import addon_utils
from mathutils import Matrix, Vector
import numpy as np
from PIL import Image, ImageDraw, ImageFont

IN = 0.0254
ROOM, WHAT, *REST = sys.argv[1:]
FIT = f"scan/{ROOM}/fit.json"
house = json.load(open("dist/house.json"))
floor = next(
    f
    for f in house["floors"]
    if f["id"] == house["rooms"].get(ROOM.split("/")[0], {"floor": "main"})["floor"]
)

if WHAT == "fit":
    yaw, x, z, *y = map(float, REST)
    json.dump({"yaw": yaw, "x": x, "z": z, "y": y[0] if y else 0}, open(FIT, "w"))
    sys.exit()

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
(file,) = glob.glob(f"scan/{ROOM}/*.glb")
bpy.ops.import_scene.gltf(filepath=file)
S = bpy.context.scene


def triangles():
    """Every triangle's middle, normal and area, in the scan's present place."""
    out = []
    for o in [o for o in S.objects if o.type == "MESH"]:
        m = o.data
        m.calc_loop_triangles()
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        t = np.empty(len(m.loop_triangles) * 3, np.int32)
        m.loop_triangles.foreach_get("vertices", t)
        w = np.array(o.matrix_world)
        a, b, c = np.moveaxis(
            (v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3])[t.reshape(-1, 3)], 1, 0
        )
        n = np.cross(b - a, c - a)
        size = np.linalg.norm(n, axis=1) + 1e-12
        out.append(((a + b + c) / 3 / IN, n / size[:, None], size / 2 / IN**2))
    return [np.concatenate(p) for p in zip(*out)]


def place(m):
    for o in S.objects:
        if not o.parent:
            o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()


def peaks(where, size, least):
    """Where flat faces pile up along a line, to half an inch, with their area in square feet."""
    lo = math.floor(where.min())
    h, _ = np.histogram(where, np.arange(lo, where.max() + 1, 0.5), weights=size / 144)
    h = np.convolve(h, (1, 1, 1), "same")
    return [
        (round(lo + (i + 0.5) / 2, 1), round(float(h[i]), 1))
        for i in range(1, len(h) - 1)
        if h[i] >= least and h[i] >= h[i - 1] and h[i] > h[i + 1]
    ]


def picture(name, eye, look, up, width, height, near, far, label, over=()):
    """An orthographic view, `label` giving its (left, bottom) in inches and whether across runs backward."""
    for m in bpy.data.materials:
        t = m.node_tree
        im = next(n for n in t.nodes if n.type == "TEX_IMAGE")
        out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        glow = t.nodes.new("ShaderNodeEmission")
        t.links.new(im.outputs[0], glow.inputs[0])
        t.links.new(glow.outputs[0], out.inputs[0])
    c = bpy.data.cameras.new("c")
    c.type = "ORTHO"
    c.ortho_scale = max(width, height) * IN
    c.clip_start, c.clip_end = near * IN, far * IN
    o = bpy.data.objects.new("c", c)
    S.collection.objects.link(o)
    back = -Vector(look)
    side = Vector(up).cross(back)
    o.matrix_world = (
        Matrix.Translation(Vector(eye) * IN)
        @ Matrix((side, up, back)).transposed().to_4x4()
    )
    S.camera = o
    k = min(1500 / width, 1200 / height)
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.max_bounces = 4, 0
    S.view_settings.view_transform = "Standard"
    S.render.resolution_x, S.render.resolution_y = round(width * k), round(height * k)
    os.makedirs("shots", exist_ok=True)
    path = f"shots/scan-{ROOM.replace('/', '-')}-{name}.png"
    S.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    font = ImageFont.load_default(15)
    left, bottom, turn = label
    for v in range(
        math.ceil(min(left, left + turn * width) / 10) * 10,
        int(max(left, left + turn * width)) + 1,
        10,
    ):
        p = (v - left) * turn * k
        d.line(
            (p, 0, p, im.height),
            (255, 255, 0, 150 if v % 50 == 0 else 45),
            2 if v % 50 == 0 else 1,
        )
        if v % 50 == 0:
            d.text(
                (p + 3, 2),
                str(v),
                (255, 255, 0),
                font,
                stroke_width=2,
                stroke_fill=(0, 0, 0),
            )
    for v in range(math.ceil(bottom / 10) * 10, int(bottom + height) + 1, 10):
        p = im.height - (v - bottom) * k
        d.line(
            (0, p, im.width, p),
            (0, 255, 255, 150 if v % 50 == 0 else 45),
            2 if v % 50 == 0 else 1,
        )
        if v % 50 == 0:
            d.text(
                (2, p + 1),
                str(v),
                (0, 255, 255),
                font,
                stroke_width=2,
                stroke_fill=(0, 0, 0),
            )
    for x0, y0, w, h, color in over:
        a, b = sorted(((x0 - left) * turn * k, (x0 + w - left) * turn * k))
        d.rectangle(
            (a, im.height - (y0 + h - bottom) * k, b, im.height - (y0 - bottom) * k),
            outline=color,
            width=2,
        )
    im.save(path)
    print(path)


if WHAT == "survey":
    p, n, size = triangles()
    flat = abs(n[:, 2]) < 0.15
    # walls stand square to each other, so their headings agree once a quarter turn is folded away
    turn = np.degrees(np.arctan2(n[flat, 1], n[flat, 0])) % 90
    h, _ = np.histogram(turn, 900, (0, 90), weights=size[flat])
    h = sum(np.roll(h, k) for k in range(-4, 5))
    yaw = (int(h.argmax()) + 0.5) / 10
    near = (turn - yaw + 45) % 90 - 45
    fine = abs(near) < 2
    yaw += float(np.average(near[fine], weights=size[flat][fine]))
    print("yaw", round(yaw, 2), "or that plus 90, 180 or 270")
    place(Matrix.Rotation(math.radians(-yaw), 4, "Z"))
    p, n, size = triangles()
    lo, hi = p.min(0), p.max(0)
    for name, axis in (("across", 0), ("up the picture", 1)):
        for sign in (1, -1):
            f = n[:, axis] * sign > 0.97
            print(
                f"walls {name}, facing {'+' if sign > 0 else '-'}:",
                peaks(p[f, axis], size[f], 4),
            )
    print("floor", peaks(p[n[:, 2] > 0.97, 2], size[n[:, 2] > 0.97], 15))
    print("ceiling", peaks(p[n[:, 2] < -0.97, 2], size[n[:, 2] < -0.97], 8))
    w, d = hi[0] - lo[0] + 20, hi[1] - lo[1] + 20
    middle = (lo + hi) / 2
    picture(
        "survey",
        (middle[0], middle[1], lo[2] + 60),
        (0, 0, -1),
        (0, 1, 0),
        w,
        d,
        0,
        400,
        (middle[0] - w / 2, middle[1] - d / 2, 1),
    )
    sys.exit()

fit = json.load(open(FIT))
place(
    Matrix.Translation((fit["x"] * IN, -fit["z"] * IN, fit["y"] * IN))
    @ Matrix.Rotation(math.radians(fit["yaw"]), 4, "Z")
)
rects = [s["rect"] for s in floor["slabs"] if s["room"] == ROOM.split("/")[0]] or [
    s["rect"] for s in floor["slabs"]
]  # the yard is no room, and goes all round
box = [
    min(r[0] for r in rects) - 15,
    max(r[0] + r[2] for r in rects) + 15,
    min(r[1] for r in rects) - 15,
    max(r[1] + r[3] for r in rects) + 15,
]
numbers = [float(v) for v in REST if v.lstrip("-").replace(".", "", 1).isdigit()]

if WHAT == "well":
    (well,) = (w for w in floor["wells"] if w["room"] == ROOM)
    x0, z0, width, depth = well["rect"]
    run, height = np.array(well["line"]).T
    glass = well["glass"]
    p, n, size = triangles()
    x, z, y = p.T
    z = -z
    # Downward faces above the flat ceiling, weighted by footprint so vertical
    # reveals contribute little. Never filter returns by distance to the model.
    inside = (
        (x >= x0)
        & (x <= x0 + width)
        & (z >= z0)
        & (z <= z0 + depth)
        & (y >= height[0])
        & (n[:, 2] < 0)
    )
    panes = glass["z"]
    past = x >= glass["from"]
    # Leave the mullion between the panes out of both measurements.
    opaque = ~past | (z < panes[0][0]) | (z > panes[-1][1])
    glazed = past & np.logical_or.reduce([(z >= a) & (z <= b) for a, b in panes])
    print("Vertical scan minus ceiling (inches), weighted by projected triangle area")
    for label, region in (("opaque slope", opaque), ("glass opening", glazed)):
        take = inside & region
        area = -n[take, 2] * size[take]
        print(f"{label}: {len(area)} triangles, {area.sum():.1f} in² projected")
        if not len(area):
            print("  no scan returns")
            continue
        for name, level in (
            ("flat", height[0]),
            ("WELL", np.interp(x[take], run, height)),
        ):
            error = y[take] - level
            median, p95 = np.percentile(
                abs(error), [50, 95], weights=area, method="inverted_cdf"
            )
            print(
                f"  {name}: bias {np.average(error, weights=area):+.2f}, absolute p50 {median:.2f}, p95 {p95:.2f}"
            )
    sys.exit()

if WHAT == "heights":
    x, z, r = [*numbers, 4][:3]
    p, n, size = triangles()
    f = (abs(p[:, 0] - x) < r) & (abs(-p[:, 1] - z) < r) & (abs(n[:, 2]) > 0.9)
    print(peaks(p[f, 2], size[f] * 100, 5) if f.any() else "nothing level here")
    sys.exit()

if len(numbers) >= 4:
    box = numbers[-4:]
    numbers = numbers[:-4]
x0, x1, z0, z1 = box
w, d = x1 - x0, z1 - z0
if WHAT in ("plan", "ceiling"):
    walls = [(r[0], -r[1] - r[3], r[2], r[3], (255, 60, 60)) for r in floor["walls"]]
    down = WHAT == "plan"
    level = numbers[0] if numbers else (60 if down else 70)
    # looking down, north is to the right and east toward the bottom; looking up, north is to the left
    if down:
        picture(
            "plan",
            ((x0 + x1) / 2, -(z0 + z1) / 2, level),
            (0, 0, -1),
            (0, 1, 0),
            w,
            d,
            0,
            400,
            (x0, -z1, 1),
            walls,
        )
    else:
        picture(
            "ceiling",
            ((x0 + x1) / 2, -(z0 + z1) / 2, level),
            (0, 0, 1),
            (0, 1, 0),
            w,
            d,
            0,
            400,
            (x1, -z1, -1),
            walls,
        )
elif WHAT == "wall":
    near = numbers[0] if numbers else 60
    way = next(v for v in REST if v in ("north", "south", "east", "west"))
    look, at, wide, label = {
        "north": ((1, 0, 0), (x1 - near, -(z0 + z1) / 2), d, (z0, 1)),
        "south": ((-1, 0, 0), (x0 + near, -(z0 + z1) / 2), d, (z1, -1)),
        "east": ((0, -1, 0), ((x0 + x1) / 2, -(z1 - near)), w, (x1, -1)),
        "west": ((0, 1, 0), ((x0 + x1) / 2, -(z0 + near)), w, (x0, 1)),
    }[way]
    picture(
        way,
        (*at, 60),
        look,
        (0, 0, 1),
        wide,
        140,
        0,
        near + 30,
        (label[0], -10, label[1]),
    )
