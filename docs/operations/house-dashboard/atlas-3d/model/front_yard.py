"""The front yard, out to the street and down to the fence: the ground, the paving, the porch, the fence and mailbox, and the outside of the house's front walls.
Its plants stand in the yard (planting.js), since most of them change with the season. Here they only shade the ground."""

import json
import math
import random

import lights as L
from kit import *
from mathutils import Matrix
from mathutils.geometry import delaunay_2d_cdt
import garage
import house

SHELL = json.load(open("dist/house.json"))
MAIN = next(f for f in SHELL["floors"] if f["id"] == "main")
F = MAIN["front"]
LAND = json.load(open("dist/yard.json"))["near"]
PORCH = F["porch"]
TOP = PORCH["top"]

TAN = (0.43, 0.322, 0.225)
PALETTE.update(
    {
        "earth": ((0.17, 0.12, 0.075), 1),
        "drive old": ((0.33, 0.275, 0.215), 0.95),
        "drive new": ((0.52, 0.475, 0.395), 0.95),
        "walk": ((0.46, 0.415, 0.35), 0.95),
        "walk pale": ((0.52, 0.465, 0.385), 0.95),
        "crack": ((0.045, 0.038, 0.03), 1),
        "porch boards": ((0.44, 0.355, 0.26), 0.8),
        "porch timber": ((0.44, 0.34, 0.242), 0.8),
        "stair timber": ((0.15, 0.108, 0.08), 0.8),
        "fence pine": ((0.64, 0.475, 0.235), 0.85),
        "door frame": ((0.014, 0.014, 0.015), 0.4),
        "gate iron": ((0.012, 0.012, 0.013), 0.5),
        "brick": ((0.34, 0.20, 0.13), 0.95),
        "mail black": ((0.018, 0.019, 0.022), 0.5),
        "mail red": ((0.30, 0.055, 0.05), 0.5),
        "cladding": (TAN, 0.85),
        "shingles": ((0.475, 0.37, 0.275), 0.85),
        "outer trim": ((0.455, 0.346, 0.245), 0.75),
        "gutter": ((0.42, 0.32, 0.222), 0.5),
        "soffit": ((0.31, 0.245, 0.18), 0.8),
        "roof edge": ((0.115, 0.09, 0.072), 0.95),
        "carriage door": ((0.56, 0.462, 0.355), 0.55),
        "carriage seam": ((0.05, 0.04, 0.03), 0.9),
        "strap": ((0.02, 0.021, 0.024), 0.5),
        "planter": ((0.78, 0.77, 0.74), 0.7),
        "soil": ((0.05, 0.035, 0.025), 1),
        "juniper": ((0.09, 0.165, 0.085), 1),
        "juniper tip": ((0.15, 0.24, 0.12), 1),
        "slat": ((0.52, 0.30, 0.12), 0.5),
        "lantern black": ((0.014, 0.014, 0.015), 0.4),
        "bell": ((0.62, 0.64, 0.64), 0.4),
        "bell face": ((0.02, 0.02, 0.022), 0.2),
        "shutters": ((0.80, 0.79, 0.75), 0.5),
        "reflective": ((0.03, 0.035, 0.04), 0.1),
        "leaded": ((0.22, 0.24, 0.24), 0.2),
        "wire": ((0.10, 0.10, 0.095), 0.6),
    }
)
WALLS = ("south", "north", "west", "east")
# A face goes down when the viewer comes round behind it, so each is named after the wall the house has on its far side
EAST, SOUTH, NORTHWARD, SOUTHWARD = "west", "north", "south", "north"
for name in (
    "cladding",
    "shingles",
    "outer trim",
    "gutter",
    "soffit",
    "roof edge",
    "carriage door",
    "carriage seam",
    "strap",
    "shutters",
    "reflective",
    "leaded",
    "bell",
    "bell face",
    "door frame",
    "lantern black",
    "pane",
):
    for wall in WALLS:
        PALETTE[f"{name}, {wall}"] = PALETTE.get(name, ((0.8, 0.85, 0.85), 0.1))

# ---- what room.py asks of a place
ROOM, OPENINGS, FLOORS = [], [], []
TALL = 240
EDGES = [-1e5, 1e5, -1e5, 1e5]
ROOF = [240, 240, 0, 0]
CANVAS, CROWN = None, 0
OUTDOORS = GROUNDS = True
FAINT = 1e-5
SPILLS = ("light.garage_door_light", garage.BARE)
FAR, FAR_TRIANGLES = 1024, 60000
FAR_MOVES = {f"door{i}": 1500 for i in range(4)}
MOTION = {"door": True}

rng = random.Random(4)


# ---- helpers
def height(x, z):
    """The ground, in inches from the main floor, off the foot by foot grid."""
    a, b = x / 12 - LAND["x"], z / 12 - LAND["z"]
    a = min(max(a, 0), LAND["w"] - 1.001)
    b = min(max(b, 0), LAND["d"] - 1.001)
    i, j = int(a), int(b)
    p, q, w, h = a - i, b - j, LAND["w"], LAND["heights"]
    near = h[j * w + i] * (1 - p) + h[j * w + i + 1] * p
    far = h[(j + 1) * w + i] * (1 - p) + h[(j + 1) * w + i + 1] * p
    return 12 * (near * (1 - q) + far * q)


def contains(outline, x, z):
    inside = False
    for (ax, az), (bx, bz) in zip(outline, [*outline[1:], outline[0]]):
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            inside = not inside
    return inside


def stepped(line, step, closed=True):
    """A line with a corner at least every `step`."""
    o = []
    for (ax, az), (bx, bz) in zip(line, [*line[1:], line[0]] if closed else line[1:]):
        n = max(1, math.ceil(math.hypot(bx - ax, bz - az) / step))
        o += [(ax + (bx - ax) * i / n, az + (bz - az) * i / n) for i in range(n)]
    return o if closed else [*o, tuple(line[-1])]


def triangles(outline, holes=(), step=None):
    """Cuts a flat outline into triangles, without its holes; `step` spreads corners over its middle."""
    points, edges = [], []
    for ring in (outline, *holes):
        first = len(points)
        points += ring
        edges += [(first + i, first + (i + 1) % len(ring)) for i in range(len(ring))]
    if step:
        xs, zs = zip(*outline)
        near = 0.4 * step
        rim = {}
        for x, z in points:
            rim.setdefault((x // step, z // step), []).append((x, z))
        for i in range(math.floor(min(xs) / step), math.ceil(max(xs) / step)):
            for j in range(math.floor(min(zs) / step), math.ceil(max(zs) / step)):
                x, z = (i + 0.5) * step, (j + 0.5) * step
                beside = (
                    p
                    for a in (-1, 0, 1)
                    for b in (-1, 0, 1)
                    for p in rim.get((x // step + a, z // step + b), ())
                )
                if (
                    contains(outline, x, z)
                    and not any(contains(h, x, z) for h in holes)
                    and all(math.hypot(p[0] - x, p[1] - z) > near for p in beside)
                ):
                    points.append((x, z))
    made, _, faces, *_ = delaunay_2d_cdt(
        [Vector(p) for p in points], edges, [], 0, 1e-4
    )
    made = [tuple(p) for p in made]
    keep = []
    for f in faces:
        x, z = (sum(made[i][k] for i in f) / 3 for k in (0, 1))
        if contains(outline, x, z) and not any(contains(h, x, z) for h in holes):
            keep.append(f)
    return made, keep


def mesh(name, points, faces, mat, toward):
    """Flat or gently bent pieces given as (x, z, y) points, every face turned `toward` (x, z, up)."""
    bm = bmesh.new()
    verts = [bm.verts.new(at(*p)) for p in points]
    way = Vector((toward[0], -toward[1], toward[2]))
    for f in faces:
        try:
            face = bm.faces.new([verts[i] for i in f])
        except ValueError:
            continue
        face.normal_update()
        if face.normal.dot(way) < 0:
            face.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(mat))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def rounded(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def beam(name, p, q, wide, tall, mat):
    """A board from p to q, each (x, z, y) at the middle of its underside. Its ends and sides stand upright however it slopes."""
    (ax, az, _ay), (bx, bz, _by) = p, q
    long = math.hypot(bx - ax, bz - az)
    nx, nz = -(bz - az) / long * wide / 2, (bx - ax) / long * wide / 2
    bm = bmesh.new()
    a, b = (
        [
            bm.verts.new(at(x + s * nx, z + s * nz, y + t))
            for s, t in ((-1, 0), (1, 0), (1, tall), (-1, tall))
        ]
        for x, z, y in (p, q)
    )
    for i in range(4):
        k = (i + 1) % 4
        bm.faces.new((a[i], a[k], b[k], b[i]))
    bm.faces.new(a)
    bm.faces.new(b)
    return finish(bm, name, mat)


def post(name, x, z, size, y0, y1, mat, turn=0):
    return box(name, x, z, size, size, y0, y1, mat, rot=turn)


def along(p, q, t):
    return tuple(a + (b - a) * t for a, b in zip(p, q))


def clip(outline, x0, x1, z0, z1):
    """What of an outline lies inside a rectangle."""
    for k, limit, sign in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        o = []
        for a, b in zip(outline, [*outline[1:], outline[0]]):
            u, v = (sign * (p[k] - limit) for p in (a, b))
            if u >= 0:
                o.append(tuple(a))
            if u * v < 0:
                o.append(along(a, b, u / (u - v)))
        outline = o
        if len(o) < 3:
            return []
    return outline


# ---- ground and paving
def walkway(w):
    """A walk's edges as smooth lines, and where along them its joints fall."""
    sides = [curve([j[k] for j in w["joints"]], 6) for k in (0, 1)]
    return sides, [i * 6 for i in range(len(w["joints"]))]


def paving(name, outline, mat, step=14, lift=0.7):
    """Concrete poured on the ground: its top follows the land, and its sides go down into it."""
    ring = stepped(outline, step)
    points, faces = triangles(ring, step=step)
    top = mesh(
        name,
        [(x, z, height(x, z) + lift) for x, z in points],
        faces,
        mat,
        (0, 0, 1),
    )
    _cx, _cz = (sum(p[k] for p in ring) / len(ring) for k in (0, 1))
    rim = []
    for (ax, az), (bx, bz) in zip(ring, [*ring[1:], ring[0]]):
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        nx, nz = bz - az, ax - bx
        l = math.hypot(nx, nz)
        s = -1 if contains(outline, mx + nx / l * 0.5, mz + nz / l * 0.5) else 1
        ay, by = height(ax, az) + lift, height(bx, bz) + lift
        rim.append(
            quad(
                name,
                [(ax, az, ay - 5), (bx, bz, by - 5), (bx, bz, by), (ax, az, ay)],
                (s * nx, s * nz, 0),
                mat,
            )
        )
    return [rounded(top), *rim]


JOINT = 0.35  # half the width of the groove between two slabs
NEW = 45  # the drive's outer part was poured again, up to here


def cracked(points, seed):
    """A crack's wandering line, a thread of dark concrete."""
    r = random.Random(seed)
    line = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(2, round(math.dist(a, b) / 5))
        for i in range(1, n + 1):
            x, z = along(a, b, i / n)
            line.append((x + r.uniform(-1.6, 1.6), z + r.uniform(-1.6, 1.6)))
    o = []
    normals = across(line)
    wide = [r.uniform(0.12, 0.34) for _ in line]
    left, right = (
        [
            (x + s * w * nx, z + s * w * nz)
            for (x, z), (nx, nz), w in zip(line, normals, wide)
        ]
        for s in (-1, 1)
    )
    points = [(x, z, height(x, z) + 0.95) for x, z in left + right]
    n = len(line)
    o.append(
        mesh(
            "crack",
            points,
            [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)],
            "crack",
            (0, 0, 1),
        )
    )
    return o


def grounds():
    o, holes = [], []
    drive = F["drive"]
    holes.append(stepped(drive, 14))
    old = clip(drive, NEW + JOINT, 400, 0, 2000)
    o += paving("drive", old, "drive old")
    # the new concrete: a joint down its middle and one across
    for x0, x1 in ((-300, -128 - JOINT), (-128 + JOINT, NEW - JOINT)):
        for z0, z1 in ((0, 612 - JOINT), (612 + JOINT, 2000)):
            o += paving("drive", clip(drive, x0, x1, z0, z1), "drive new")
    for i, line in enumerate(
        (
            [
                (46, 622),
                (92, 632),
                (128, 628),
                (168, 606),
                (206, 588),
                (246, 578),
                (286, 584),
                (318, 570),
                (350, 566),
            ],
            [(128, 628), (152, 660), (170, 700), (176, 716)],
            [(350, 690), (318, 676), (286, 668), (250, 672), (214, 690), (190, 718)],
            [(246, 578), (258, 548), (280, 518)],
            [(318, 676), (330, 640), (350, 628)],
        )
    ):
        o += cracked(line, i)
    for w in F["walks"]:
        (left, right), joints = walkway(w)
        holes.append([*map(tuple, left), *map(tuple, reversed(right))])
        for a, b in zip(joints, joints[1:]):
            l, r = left[a : b + 1], right[a : b + 1]
            cut = lambda s, k, m, t: along(s[k], s[m], t / math.dist(s[k], s[m]))
            l = [cut(l, 0, 1, JOINT), *l[1:-1], cut(l, -1, -2, JOINT)]
            r = [cut(r, 0, 1, JOINT), *r[1:-1], cut(r, -1, -2, JOINT)]
            o += paving("walk", [*l, *reversed(r)], w["mat"], 10)
    # a row of bricks holds the leaves back from the walk to the gate
    (_, right), _ = walkway(F["walks"][1])
    line = stepped(right, 1, False)
    for i in range(6, len(line) - 9, 9):
        (ax, az), (bx, bz) = line[i], line[i + 8]
        nx, nz = -(bz - az) / 8, (bx - ax) / 8
        s = 1 if nx > 0 else -1
        p, q = ((x + s * nx * 2.2, z + s * nz * 2.2) for x, z in ((ax, az), (bx, bz)))
        o.append(
            beam(
                "brick",
                (*p, height(*p) - 2),
                (*q, height(*q) - 2),
                3.6,
                3.4 + rng.uniform(-0.3, 0.3),
                "brick",
            )
        )
    # the land itself, everywhere but under the paving and the house
    (ax, az, aw, _ad), (bx, bz, bw, bd) = ([12 * v for v in r] for r in LAND["rects"])
    land = [
        (ax, az),
        (ax + aw, az),
        (ax + aw, bz),
        (bx + bw, bz),
        (bx + bw, bz + bd),
        (ax, bz + bd),
    ]
    below = [
        (351, 30),
        (928, 30),
        (928, 787.6),
        (744, 787.6),
        (744, 709),
        (614.4, 709),
        (614.4, 759.2),
        (351, 759.2),
    ]
    ring = stepped(land, 24)
    points, faces = triangles(ring, [*holes, stepped(below, 24)], 15)
    points = [(x, z, height(x, z)) for x, z in points]
    o.append(rounded(mesh("land", points, faces, "earth", (0, 0, 1))))
    return o


def shades():
    """Plain shapes where the plants stand, which shade the ground and the walls behind them and are then left out."""
    for p in F["plants"]:
        if p["high"] < 20:
            continue
        x, z, w, d = (p[k] for k in ("x", "z", "w", "d"))
        thin = {"rose": 0.35, "loropetalum": 0.5, "sunny": 0.6}.get(p["kind"], 0.86)
        foot = height(x, z)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for v in bm.verts:
            v.co = Vector(
                (
                    v.co.x * w / 2 * thin * IN,
                    v.co.y * d / 2 * thin * IN,
                    (0.52 + 0.46 * v.co.z) * p["high"] * IN,
                )
            )
        o = finish(bm, "shade", "leaf")
        o.matrix_world = Matrix.Translation(at(x, z, foot)) @ Matrix.Rotation(
            -math.radians(p.get("turn", 0)), 4, "Z"
        )
    for t in F["trees"]:
        y = height(t["x"], t["z"])
        lathe(
            "shade",
            t["x"],
            t["z"],
            [(0.92 * t["r"], y - 10), (0.8 * t["r"], y + 200)],
            "bark",
        )


# ---- the porch
CAP, BALUSTER = 5.5, 1.45


def railing(p, q, mat="porch timber", first=0.0, last=0.0):
    """A rail between two posts, level or down a flight: p and q are (x, z, height of what it stands on)."""
    long = math.hypot(q[0] - p[0], q[1] - p[1])
    raised = lambda y: tuple((x, z, h + y) for x, z, h in (p, q))
    o = [
        beam("cap", *raised(34.4), CAP, 1.5, mat),
        beam("rail", *raised(30.9), 1.5, 3.5, mat),
        beam("rail", *raised(3), 1.5, 3.5, mat),
    ]
    n = max(2, round((long - first - last) / 5.1))
    for i in range(1, n):
        x, z, h = along(p, q, (first + (long - first - last) * i / n) / long)
        turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        o.append(
            box("baluster", x, z, BALUSTER, BALUSTER, h + 6.2, h + 31.2, mat, rot=turn)
        )
    return o


def porch():
    o = []
    outline = PORCH["outline"]
    # boards along the front of the house, their ends cut to the porch's own shape
    pitch = 5.75
    for i in range(27):
        z0 = 709 + i * pitch
        part = clip(outline, 600, 750, z0 + 0.12, z0 + pitch - 0.12)
        if part:
            o.append(
                plate(
                    "board",
                    part,
                    TOP - 1.2,
                    TOP + rng.uniform(-0.04, 0.04),
                    "porch boards",
                )
            )
    o.append(plate("under", outline, TOP - 1.9, TOP - 1.3, "soil"))
    a, b, c, d = (
        tuple(PORCH["outline"][1]),
        *map(tuple, PORCH["steps"]["from"]),
        (744, 855),
    )
    e = (744, 789)
    # the rim under the boards, and what holds it up
    for p, q in ((a, b), (b, c), (c, d), (d, e)):
        o.append(
            beam("rim", (*p, TOP - 10.6), (*q, TOP - 10.6), 1.6, 9.4, "porch timber")
        )
    for x, z in (a, b, c, d):
        o.append(
            post("leg", x, z, 5.4, height(x, z) - 4, TOP - 10.6, "porch timber", 40)
        )
    turns = {a: 0, b: 38, c: 38, d: 0}
    for (x, z), turn in turns.items():
        o.append(post("post", x, z, 5.4, TOP - 9, TOP + 34.4, "porch timber", turn))
    floor = lambda p: (*p, TOP)
    o += railing(floor(a), floor(b), first=2, last=2)
    o += railing(floor(c), floor(d), first=2, last=2)
    o += railing(floor(d), floor(e), first=2, last=1)
    # the steps
    way, deep = PORCH["steps"]["way"], PORCH["steps"]["deep"]
    out = lambda p, s: (p[0] + way[0] * s, p[1] + way[1] * s)
    levels = [TOP, *PORCH["steps"]["treads"], PORCH["steps"]["landing"]]
    inset = lambda t: along(b, c, t)
    l, r = inset(0.03), inset(0.97)
    for i, y in enumerate(levels[1:-1]):
        for k in (0, 1):
            s = i * deep + 0.4 + k * deep / 2 + 0.9
            mid = s + deep / 4
            p, q = out(l, mid), out(r, mid)
            o.append(
                beam(
                    "tread",
                    (*p, y - 1.4),
                    (*q, y - 1.4),
                    deep / 2 - 0.25,
                    1.4,
                    "porch boards",
                )
            )
    for i, (y, z) in enumerate(zip(levels, levels[1:])):
        # each riser stops short of the tread under it
        foot = z + (0.9 if i < 3 else 0.2)
        s = i * deep + 0.1
        o.append(
            beam(
                "riser",
                (*out(l, s), foot),
                (*out(r, s), foot),
                1.4,
                y - 1.4 - foot,
                "porch timber",
            )
        )
    run = deep * len(PORCH["steps"]["treads"])
    fall = levels[-2] - TOP
    for p in (b, c):
        far = out(p, run + 1.5)
        o.append(
            beam(
                "string",
                (*p, TOP - 11),
                (*far, TOP - 11 + fall),
                1.6,
                10.6,
                "porch timber",
            )
        )
        base = height(*far) - 3
        o.append(post("post", *far, 5.4, base, levels[-2] + 34.4, "porch timber", 51))
        o += railing((*p, TOP), (*far, TOP + fall), first=3, last=3)
    return o


def juniper(x, z, seed):
    """A slim juniper in a white pot: spires of short upswept sprays, each a thin spike."""
    r = random.Random(seed)
    y = TOP
    pot = [
        (4.7, y + 0.1),
        (5.3, y + 0.5),
        (6.0, y + 6),
        (6.1, y + 12),
        (5.6, y + 16),
        (5.1, y + 16.3),
        (4.8, y + 15.4),
        (4.7, y + 14.6),
    ]
    o = [
        lathe("pot", x, z, pot, "planter", 40),
        lathe("soil", x, z, [(4.9, y + 14.4), (0.01, y + 14.9)], "soil", 24),
        strut("stem", (x, z, y + 14), (x, z, y + 48), 0.5, 0.15, "bark", 6),
    ]
    for mat, share in (("juniper", 520), ("juniper tip", 260)):
        bm = bmesh.new()
        for _ in range(share):
            t = r.random() ** 1.35
            up = y + 15.5 + 33 * t
            wide = 5.4 * (1 - t) ** 0.8 * (0.45 + 0.55 * min(1, t * 9)) + 0.5
            a = r.uniform(0, math.tau)
            s = wide * math.sqrt(r.uniform(0.15, 1))
            long = r.uniform(2.2, 4.6) * (1.1 - 0.4 * t)
            lean = r.uniform(0.25, 0.8)
            foot = at(x + s * math.cos(a), z + s * math.sin(a), up)
            tip = foot + at(
                long * lean * math.cos(a + r.uniform(-0.5, 0.5)),
                long * lean * math.sin(a),
                long,
            )
            way = (tip - foot).normalized()
            u = way.orthogonal().normalized()
            v = way.cross(u)
            ring = [
                bm.verts.new(foot + (u * math.cos(k) + v * math.sin(k)) * 0.42 * IN)
                for k in (0, 2.09, 4.19)
            ]
            end = bm.verts.new(tip)
            for i in range(3):
                bm.faces.new((ring[i], ring[(i + 1) % 3], end))
            bm.faces.new(ring)
        o.append(finish(bm, "sprays", mat))
    return o


def bench():
    """The slatted bench beside the door, bent like a boomerang, its slats dished across."""
    bx, bz = F["bench"]
    y = TOP
    o = []
    arc = lambda t: (bx + 20 * t, bz - 6.5 + 8 * t * t)
    n = 19
    for i in range(n):
        t = -1 + 2 * i / (n - 1)
        x, z = arc(t)
        slope = 16 * t / 21
        l = math.hypot(1, slope)
        nx, nz = -slope / l, 1 / l
        line = [
            (x + nx * s * 7, z + nz * s * 7, y + 15.2 + 1.1 * s * s)
            for s in (-1, -0.6, -0.2, 0.2, 0.6, 1)
        ]
        for p, q in zip(line, line[1:]):
            o.append(beam("slat", p, q, 1.5, 1.1, "slat"))
    for s in (-0.55, 0.55):
        line = [
            (arc(t)[0], arc(t)[1] + s * 7, y + 14.4)
            for t in (-0.95, -0.6, -0.2, 0.2, 0.6, 0.95)
        ]
        for p, q in zip(line, line[1:]):
            o.append(beam("bearer", p, q, 0.9, 1.1, "strap"))
    for t in (-0.8, 0.02, 0.8):
        x, z = arc(t)
        for s in (-1, 1):
            o.append(
                strut(
                    "leg",
                    (x, z + s * 4.2, y + 14.6),
                    (x + 2.2 * t, z + s * 7, y + 0.1),
                    0.95,
                    0.7,
                    "slat",
                    12,
                )
            )
    return o


LANTERNS = "light.front_door_lanterns"


def lantern(spot):
    """One black box lantern, its glass and its long bulb. Its place is in rooms/front_yard.mjs."""
    x, face, mid = spot["x"], spot["z"] + 0.8, spot["y"]
    m = f"lantern black, {EAST}"
    z = face + 4.4
    w, y0, y1 = 3.3, mid - 7, mid + 6
    o = [
        box("lantern", x, face + 0.4, 4.6, 0.8, mid + 0, mid + 9.5, m),
        box("lantern", x, face + 2.2, 1.2, 3.4, y1 + 1.2, y1 + 2.4, m),
        box("lantern", x, z, 2 * w + 0.7, 2 * w + 0.7, y1, y1 + 0.8, m),
        box("lantern", x, z, 2 * w - 1, 2 * w - 1, y1 + 0.8, y1 + 1.3, m),
        strut("lantern", (x, z, y1), (x, z, y1 - 3), 0.7, 0.7, m, 12),
    ]
    for a in (-1, 1):
        for b in (-1, 1):
            o.append(box("lantern", x + a * w, z + b * w, 0.6, 0.6, y0, y1, m))
        o.append(box("lantern", x + a * w, z, 0.6, 2 * w, y0, y0 + 0.7, m))
        o.append(box("lantern", x, z + a * w, 2 * w, 0.6, y0, y0 + 0.7, m))
    for a in (-1, 1):
        for corners, n in (
            ([(x + a * w, z - w), (x + a * w, z + w)], (a, 0, 0)),
            ([(x - w, z + a * w), (x + w, z + a * w)], (0, a, 0)),
        ):
            p, q = corners
            CLEAR.append(
                quad(
                    "glass:lantern",
                    [(*p, y0), (*q, y0), (*q, y1), (*p, y1)],
                    n,
                    f"pane, {EAST}",
                )
            )
    return o


def rounded_bulb(x, z, y):
    line = [(0.35, y), (0.75, y - 0.8), (0.8, y - 4.4), (0.5, y - 5.1), (0.05, y - 5.3)]
    return lathe("glow:" + LANTERNS, x, z, line, "shade", 14)


def doorbell():
    x, y = F["doorbell"]
    z = 711.5
    m = [
        (
            x + 0.85 * math.cos(a),
            y + (1.9 if math.sin(a) > 0 else -1.9) + 0.85 * math.sin(a),
        )
        for a in (math.tau * i / 28 for i in range(28))
    ]
    o = [upright("bell", "z", z, z + 1.1, m, f"bell, {EAST}")]
    face = [
        (x + 0.55 * math.cos(a), y + 1.9 + 0.55 * math.sin(a))
        for a in (math.tau * i / 20 for i in range(20))
    ]
    o.append(upright("bell", "z", z + 1.1, z + 1.25, face, f"bell face, {EAST}"))
    return o


# ---- the outside of the house
def upright(name, axis, a, b, outline, mat):
    """An upright outline of (along, height) points given depth from a to b across the wall."""
    P = (lambda u, y, w: at(u, w, y)) if axis == "z" else (lambda u, y, w: at(w, u, y))
    bm = bmesh.new()
    near, far = ([bm.verts.new(P(u, y, w)) for u, y in outline] for w in (a, b))
    n = len(outline)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((near[i], near[k], far[k], far[i]))
    bm.faces.new(near)
    bm.faces.new(far)
    return finish(bm, name, mat)


class Wall:
    """One outside face of the house: `axis` is the way it faces, `face` where it stands along that axis, `out` which way is out, and `down` the wall it goes down with."""

    def __init__(self, axis, face, out, down):
        self.axis, self.face, self.out, self.down = axis, face, out, down

    def named(self, mat):
        return f"{mat}, {self.down}"

    def point(self, u, y, off=0.0):
        w = self.face + self.out * off
        return (u, w, y) if self.axis == "z" else (w, u, y)

    @property
    def way(self):
        return (0, self.out, 0) if self.axis == "z" else (self.out, 0, 0)

    def skin(self, outline, holes, mat, off=0.5):
        """The siding, with openings cut in it."""
        points, faces = triangles(outline, holes)
        return mesh(
            "siding",
            [self.point(u, y, off) for u, y in points],
            faces,
            self.named(mat),
            self.way,
        )

    def slab(self, u0, u1, y0, y1, thick, mat="outer trim", off=0.0, r=0):
        a, b = self.face + self.out * off, self.face + self.out * (off + thick)
        if self.axis == "z":
            return box(
                "trim",
                (u0 + u1) / 2,
                (a + b) / 2,
                u1 - u0,
                abs(b - a),
                y0,
                y1,
                self.named(mat),
                r,
            )
        return box(
            "trim",
            (a + b) / 2,
            (u0 + u1) / 2,
            abs(b - a),
            u1 - u0,
            y0,
            y1,
            self.named(mat),
            r,
        )

    def shape(self, outline, thick, mat="outer trim", off=0.0):
        a, b = self.face + self.out * off, self.face + self.out * (off + thick)
        return upright("trim", self.axis, a, b, outline, self.named(mat))

    def glass(self, outline, mat, off=0.1):
        points, faces = triangles(outline)
        CLEAR.append(
            mesh(
                "glass:window",
                [self.point(u, y, off) for u, y in points],
                faces,
                self.named(mat),
                self.way,
            )
        )

    def band(self, line, wide, thick, mat="outer trim", off=0.0):
        """A board bent along a line of (along, height) points, its inner edge on the line and `wide` to its left."""
        o = []
        normals = across(line)
        outer = [
            (u + nx * wide, y + ny * wide) for (u, y), (nx, ny) in zip(line, normals)
        ]
        for i in range(len(line) - 1):
            o.append(
                self.shape(
                    [line[i], line[i + 1], outer[i + 1], outer[i]], thick, mat, off
                )
            )
        return o

    def window(
        self, a, b, y0, y1, rails=(), bars=(), glass="shutters", trim=3.6, sill=True
    ):
        """A window in its casing: `rails` cross it and `bars` stand in it."""
        o = [
            self.slab(a - trim, a, y0 - trim, y1 + trim, 1.5),
            self.slab(b, b + trim, y0 - trim, y1 + trim, 1.5),
            self.slab(a, b, y1, y1 + trim, 1.5),
            self.slab(a, b, y0 - trim, y0, 1.5),
        ]
        if sill:
            o.append(
                self.slab(
                    a - trim - 0.6,
                    b + trim + 0.6,
                    y0 - trim - 1.2,
                    y0 - trim + 0.6,
                    2.6,
                )
            )
        for u in (a, b - 1.4):
            o.append(self.slab(u, u + 1.4, y0, y1, 0.9))
        for y in (y0, y1 - 1.4, *(y - 0.7 for y in rails)):
            o.append(self.slab(a + 1.4, b - 1.4, y, y + 1.4, 0.9))
        for u in bars:
            o.append(self.slab(u - 1.5, u + 1.5, y0 + 1.4, y1 - 1.4, 1.3))
        self.glass([(a, y0), (b, y0), (b, y1), (a, y1)], glass)
        return o


def arch(c, half, sill, spring, steps=28, top=None):
    """The outline of a round-headed window, from its left foot up and over; `top` flattens or lifts its crown."""
    rise = (top or spring + half) - spring
    return [
        (c - half, sill),
        *(
            (
                c - half * math.cos(math.pi * i / steps),
                spring + rise * math.sin(math.pi * i / steps),
            )
            for i in range(steps + 1)
        ),
        (c + half, sill),
    ]


def rake(wall, foot, apex, over=11):
    """A gable's edge: the barge board, the soffit behind it, and a course of shingles on top."""
    (fu, fy), (au, ay) = foot, apex
    long = math.hypot(au - fu, ay - fy)
    nx, ny = (ay - fy) / long, abs(au - fu) / long  # square to the slope
    s = -1 if au > fu else 1
    lambda u, y, d: (u - s * nx * d * -1, y - ny * d)
    drop = lambda p, d: (p[0], p[1] - d / ny)
    a, b = (fu, fy), (au, ay)
    o = [
        wall.shape(
            [drop(a, 1.0), drop(b, 1.0), drop(b, 9.6), drop(a, 9.6)],
            1.5,
            "outer trim",
            over - 1.5,
        ),
        wall.shape(
            [drop(a, 1.0), drop(b, 1.0), drop(b, 3.0), drop(a, 3.0)],
            0.8,
            "outer trim",
            over,
        ),
        wall.shape(
            [drop(a, 6.2), drop(b, 6.2), drop(b, 7.2), drop(a, 7.2)],
            over - 1.7,
            "soffit",
            0.2,
        ),
        wall.shape([a, b, drop(b, 1.0), drop(a, 1.0)], over + 6, "roof edge", -4.5),
        # a board on the wall under the soffit
        wall.shape(
            [drop(a, 7.0), drop(b, 7.0), drop(b, 13.4), drop(a, 13.4)],
            1.2,
            "outer trim",
            0.4,
        ),
    ]
    return o


def gutter(p, q, y, out, down, reach=5):
    """A gutter hung along an eave from p to q, each (x, z): `out` is the way it hangs, a unit step in x and z."""
    o = []
    m = f"gutter, {down}"
    line = lambda d, h: (
        (p[0] + out[0] * d, p[1] + out[1] * d, y + h),
        (q[0] + out[0] * d, q[1] + out[1] * d, y + h),
    )
    o.append(beam("gutter", *line(0.4, 0), 0.8, 5, m))
    o.append(beam("gutter", *line(1.7, 0), 2.6, 0.6, m))
    o.append(beam("gutter", *line(3.2, 0.7), 0.7, 2.6, m))
    o.append(beam("gutter", *line(3.9, 3.0), 0.7, 1.6, m))
    o.append(beam("gutter", *line(4.4, 4.4), 1.0, 0.7, m))
    # the dark of its bottom, seen from above
    o.append(beam("gutter", *line(2.0, 0.6), 2.4, 0.2, f"roof edge, {down}"))
    return o


def downspout(path, down, size=1.55):
    """A square pipe bent through (x, z, y) points."""
    return tube("downspout", path, size, f"gutter, {down}", 8)


def facades():
    o = []
    # ---- the garage's gable
    g = Wall("z", 761.8, 1, EAST)
    x0, x1 = 348.2, 615
    apex, eave, ridge = 227, 95, 473
    slope = (apex - eave) / (ridge - 321)
    line = lambda x: apex - slope * abs(x - ridge) - 1
    windows = [(372, 410, 10.6, 80.6), (552.6, 591, 10.6, 80.6)]
    top = arch(479, 18, 124, 169)
    holes = [[(a, y0), (b, y0), (b, y1), (a, y1)] for a, b, y0, y1 in windows] + [top]
    foot = [(x, height(x, 762) - 5) for x in (x1, 545, 480, 415, x0)]
    o.append(
        g.skin(
            [(x0, line(x0)), (ridge, line(ridge)), (x1, line(x1)), *foot],
            holes,
            "cladding",
        )
    )
    for a, b, y0, y1 in windows:
        o += g.window(a, b, y0, y1, rails=((y0 + y1) / 2,), bars=())
    o += g.band(list(reversed(top[1:-1])), -3.6, 1.5)
    o += [
        g.slab(457.4, 461, 120.4, 169, 1.5),
        g.slab(497, 500.6, 120.4, 169, 1.5),
        g.slab(456.6, 501.4, 119.2, 121.4, 2.6),
        g.slab(461, 497, 121.4, 124, 1.5),
        g.slab(461, 497, 167.2, 170.4, 1.5),
        g.slab(461, 497, 145, 146.8, 0.9),
    ]
    for i in range(1, 9):
        a = math.pi * i / 9
        c, s = math.cos(a), math.sin(a)
        o.append(
            g.shape(
                [
                    (479 + 3 * c - 0.3 * s, 170.4 + 3 * s + 0.3 * c),
                    (479 + 17.6 * c - 0.3 * s, 170.4 + 17.6 * s + 0.3 * c),
                    (479 + 17.6 * c + 0.3 * s, 170.4 + 17.6 * s - 0.3 * c),
                    (479 + 3 * c + 0.3 * s, 170.4 + 3 * s - 0.3 * c),
                ],
                0.6,
            )
        )
    g.glass(top, "reflective")
    o += rake(g, (321, 95), (ridge, apex)) + rake(
        g, (629, apex - slope * (629 - ridge)), (ridge, apex)
    )
    for x in (x0 + 1.9, x1 - 1.9):
        o.append(
            g.slab(x - 2.4, x + 2.4, height(x, 762) - 5, line(x) - 8, 1.3, off=0.4)
        )
    # the boxed ends of its eaves
    e = apex - slope * (629 - ridge)
    o.append(
        g.shape([(x1, e + 10), (629, e - 1), (629, e - 9), (x1, e - 9)], 1.4, off=9.4)
    )
    o.append(g.shape([(x0, 95 + 22), (321, 94), (321, 86), (x0, 86)], 1.4, off=9.4))
    for a, b in ((x1, 629), (321, x0)):
        o.append(g.slab(a, b, 86, 87, 10, "soffit", off=0))

    # ---- its side toward the front door, and the eave over it
    s = Wall("x", 614.7, 1, NORTHWARD)
    o.append(s.skin([(709, 92), (762.3, 92), (762.3, -60), (709, -60)], [], "shingles"))
    o.append(s.slab(758, 762.2, -60, 88, 1.4, off=0.4))
    o.append(box("soffit", 621.8, 741, 14.4, 64, 87, 88, s.named("soffit")))
    o.append(box("fascia", 628.6, 741, 1.4, 64, 87, 94, s.named("outer trim")))
    o += gutter((629.4, 709.6), (629.4, 773), 90, (1, 0), s.down)
    o += downspout(
        [
            (632, 770, 91),
            (632, 769, 86),
            (629, 767.4, 82.5),
            (620, 766, 78),
            (616.4, 765.8, 74),
            (616.4, 765.8, 20),
            (616.4, 765.8, height(616, 770) + 2),
        ],
        EAST,
    )

    # ---- round the front door
    f = Wall("z", 710.6, 1, EAST)
    c, half, spring = F["door"]["x"], 28, 167
    eaves = 152
    great = arch(c, half, 113, spring)
    door = [(650.5, TOP - 0.5), (709.5, TOP - 0.5), (709.5, 94), (650.5, 94)]
    crown = [
        (c + 42 * math.cos(math.pi * i / 28), spring + 42 * math.sin(math.pi * i / 28))
        for i in range(29)
    ]
    # the porch end of the garage's roof climbs across its foot, and the nook's across the other
    o.append(
        f.skin(
            [
                (614.6, TOP - 4),
                (744.2, TOP - 4),
                (744.2, eaves),
                (c + 42, eaves),
                *crown,
                (c - 42, eaves),
                (614.6, eaves),
            ],
            [great, door],
            "shingles",
        )
    )
    # under the porch the basement's wall stands out past it
    u = Wall("z", 712.6, 1, EAST)
    o.append(
        u.skin(
            [(614.6, -60), (744.2, -60), (744.2, TOP - 2), (614.6, TOP - 2)],
            [],
            "shingles",
        )
    )
    o += f.band(list(reversed(great)), -4.4, 1.6)
    o.append(f.slab(c - half - 5.4, c + half + 5.4, 107.6, 113, 2.2))
    f.glass(great, "reflective")
    # the hood over the round window
    for inner, wide, thick, mat, off in (
        (36, 7.4, 1.6, "outer trim", 9),
        (42.4, 1.2, 15, "roof edge", -4),
        (41.4, 1, 9, "soffit", 0.2),
    ):
        o += f.band(
            [
                (
                    c - inner * math.cos(math.pi * i / 28),
                    spring + inner * math.sin(math.pi * i / 28),
                )
                for i in range(29)
            ],
            wide,
            thick,
            mat,
            off,
        )
    for q in (-1, 1):
        a, b = sorted((c + q * 36, c + q * 43.4))
        o.append(f.slab(a, b, 152, spring, 1.6, off=9))
        o.append(f.slab(a, b, 151, 152, 10.4, "soffit"))
        a, b = sorted((c + q * 43.4, 614.8 if q < 0 else 744))
        o.append(f.slab(a, b, 151, 152.4, 10, "soffit"))
        o.append(f.slab(a, b, 151, 157, 1.4, off=9))
        o.append(f.slab(a, b, 157, 158.2, 15, "roof edge", off=-4))
        o += gutter((a, 721), (b, 721), 153, (0, 1), f.down)
    o += [
        f.slab(644, 650.5, TOP, 100.4, 1.6),
        f.slab(709.5, 716, TOP, 100.4, 1.6),
        f.slab(650.5, 709.5, 94, 100.4, 1.6),
        f.slab(642.8, 717.2, 100.4, 101.8, 2.4),
        f.slab(650.5, 709.5, TOP, 0.4, 1.2),
        # the steel frame its leaves close against
        *(
            f.slab(a, b, y0, y1, 3.4, "door frame", off=-4.6)
            for a, b, y0, y1 in (
                (649.6, 652, 0.4, 95),
                (708, 710.4, 0.4, 95),
                (652, 708, 92.6, 95),
                (650, 710, 0, 0.9),
            )
        ),
        f.slab(615.2, 618, TOP, eaves - 1, 1.2),
        f.slab(741, 743.8, TOP, 96, 1.2),
    ]

    # ---- the nook's side toward the door
    n = Wall("x", 744.1, -1, SOUTHWARD)
    o.append(n.skin([(709, 92), (790.4, 92), (790.4, -60), (709, -60)], [], "shingles"))
    o.append(n.slab(786.4, 790.5, -60, 88, 1.4, off=0.4))
    o.append(box("soffit", 736, 754, 16, 90, 87, 88, n.named("soffit")))
    o.append(box("fascia", 728.4, 754, 1.4, 90, 87, 94, n.named("outer trim")))
    o += gutter((727.6, 709.6), (727.6, 799), 90, (-1, 0), n.down)
    o += downspout(
        [
            (725, 798, 91),
            (725, 797, 86),
            (729, 795.6, 82.5),
            (738, 794, 77),
            (741, 793.6, 73),
            (741, 793.6, 10),
            (741, 793.6, height(741, 796) + 2),
        ],
        EAST,
    )

    # ---- the breakfast nook's gable
    k = Wall("z", 790.1, 1, EAST)
    x0, x1, ridge, apex = 744, 927.9, 835.8, 189
    slope = (apex - 93) / (ridge - 728)
    line = lambda x: apex - slope * abs(x - ridge) - 1
    lower = [(798, 9), (871.5, 9), (871.5, 94), (798, 94)]
    upper = [(799, 109), (871, 109), (871, 127), (ridge, 156.6), (799, 127)]
    foot = [(x, height(x, 790) - 5) for x in (x1, 880, 835, 790, x0)]
    o.append(
        k.skin(
            [(x0, line(x0)), (ridge, line(ridge)), (x1, line(x1)), *foot],
            [lower, upper],
            "cladding",
        )
    )
    o += k.window(798, 871.5, 9, 94, rails=(46.5, 84), bars=(822.5, 847), sill=True)
    k.glass([(798, 84), (871.5, 84), (871.5, 94), (798, 94)], "leaded", 0.3)
    ring = [*upper, upper[0]]
    for p, q in zip(ring, ring[1:]):
        o += k.band([p, q], -4, 1.5)
        o += k.band([p, q], 1.3, 0.9)
    k.glass(upper, "reflective")
    o += rake(k, (728, 93), (ridge, apex)) + rake(k, (943.6, 93), (ridge, apex))
    for x in (x0 + 1.9, x1 - 1.9):
        o.append(
            k.slab(x - 2.4, x + 2.4, height(x, 790) - 5, line(x) - 8, 1.3, off=0.4)
        )
    for a, b, c, d in ((744, 107.5, 728, 92), (927.9, 107.5, 943.6, 92)):
        o.append(k.shape([(a, b), (c, d), (c, 84), (a, 84)], 1.4, off=9.4))
        a, c = sorted((a, c))
        o.append(k.slab(a, c, 84, 85, 10, "soffit"))
    # and its far side, down to the leaves
    b = Wall("x", 927.8, 1, NORTHWARD)
    o.append(
        b.skin(
            [
                (633, 92),
                (790.4, 92),
                (790.4, height(930, 786) - 6),
                (710, height(930, 710) - 6),
                (633, height(930, 634) - 6),
            ],
            [],
            "cladding",
        )
    )
    o.append(b.slab(786, 790.6, height(930, 786) - 6, 88, 1.3, off=0.4))
    o.append(box("soffit", 935.6, 716, 15.6, 166, 84, 85, b.named("soffit")))
    o.append(box("fascia", 942.8, 716, 1.4, 166, 84, 92, b.named("outer trim")))
    o += gutter((943.6, 633), (943.6, 799), 88, (1, 0), b.down)

    # ---- the long side along the drive and down to the gate
    d = Wall("x", 348.3, -1, SOUTH)
    # the garage door's opening, its upper corners cut off
    way = [(531, -14), (531, 62), (543, 77.2), (710, 77.2), (722, 62), (722, -14)]
    baths = [(362.5, 386.5, 44, 84), (418, 474.6, 60, 84)]
    holes = [[(a, y0), (b, y0), (b, y1), (a, y1)] for a, b, y0, y1 in baths]
    foot = [(z, height(347, z) - 6) for z in (180, 230, 290, 350, 410, 470, 505, 531)]
    o.append(
        d.skin(
            [
                (180, 92),
                (762.2, 92),
                (762.2, height(347, 758) - 6),
                (722, -14),
                *reversed(way[1:-1]),
                *reversed(foot),
            ],
            holes,
            "cladding",
        )
    )
    o += d.window(*baths[0][:2], 44, 84, rails=(64,))
    o += d.window(*baths[1][:2], 60, 84, glass="leaded")
    left, right = (
        [(531, -13), (531, 62), (543, 77.2)],
        [(710, 77.2), (722, 62), (722, -13)],
    )
    o += d.band(left, 4.2, 1.8) + d.band(right, 4.2, 1.8)
    o.append(d.slab(543, 710, 77.2, 81.4, 1.8))
    # the reveal round the door, back to where its sections stand
    for p, q in zip([*left, *right], [*left, *right][1:]):
        o.append(
            quad(
                "reveal",
                [
                    d.point(*p, 0.5),
                    d.point(*q, 0.5),
                    d.point(*q, -6.9),
                    d.point(*p, -6.9),
                ],
                (0, 626 - (p[0] + q[0]) / 2, 40 - (p[1] + q[1]) / 2),
                d.named("outer trim"),
            )
        )
    o.append(d.slab(757.6, 762.3, height(347, 758) - 6, 86, 1.3, off=0.4))
    # the lip of the garage's floor, under the door
    o.append(box("sill", 351.6, 626.5, 7, 191, -20, -9.7, "drive old"))
    o.append(box("soffit", 336, 475, 29, 592, 86, 87.2, d.named("soffit")))
    o.append(box("fascia", 321.7, 475, 1.4, 592, 86, 94, d.named("outer trim")))
    o += gutter((321, 179), (321, 771), 91, (-1, 0), d.down)
    # past the bedrooms, the end of the screened porch: closed to its rail, which climbs with the stairs outside
    p = Wall("x", 352.5, -1, SOUTH)
    end = MAIN["porches"][0]["ends"][0]
    for shape in end["shapes"]:
        min(y for _, y in shape)
        points = [(z, y if y > 0.5 else height(347, z) - 6) for z, y in shape]
        o.append(p.shape(points, 0.6, "cladding"))
    o.append(p.slab(77.5, 82.5, height(347, 80) - 6, 86, 1.6, off=0.4))
    o.append(d.slab(180, 184.4, height(347, 182) - 6, 88, 1.8, off=0.4))
    return o


# ---- the overhead door seen from the drive: four carriage leaves, in the sections that run up the track
SUNK = garage.SUNK
SKIN = garage.FACE - 2.35


def carriage(i):
    """The outside of one section. Heights here are from the garage's own floor, as its door's are."""
    lo, hi = garage.SEAMS[i] + 0.06, garage.SEAMS[i + 1] - 0.06
    z0, z1 = 529.4, 723.6
    edges = [z0 + (z1 - z0) * k / 4 for k in range(5)]
    door, seam, iron = (
        f"{m}, {SOUTH}" for m in ("carriage door", "carriage seam", "strap")
    )
    o, glass = [], []
    plank = lambda a, b, y0, y1, thick, mat=door: box(
        "plank", SKIN - thick / 2, (a + b) / 2, thick, b - a, y0, y1, mat
    )
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        a, b = a + 0.28, b - 0.28
        o += [plank(a, a + 4, lo, hi, 0.95), plank(b - 4, b, lo, hi, 0.95)]
        ledge = {
            0: [(lo, lo + 4.4)],
            1: [(hi - 2.4, hi)],
            2: [(lo, lo + 2.4)],
            3: [(hi - 2.4, hi), (66.6, 69.6)],
        }[i]
        for y0, y1 in ledge:
            o.append(plank(a + 4, b - 4, y0, y1, 0.95))
        if i < 3:
            o.append(plank(a + 4, b - 4, lo, hi, 0.3))
            continue
        # four panes under one shallow arch
        p, q = garage.PANES[k]
        foot, head = 70.4, 81
        o += [
            plank(a + 4, p, 69.6, hi, 0.3),
            plank(q, b - 4, 69.6, hi, 0.3),
            plank(p, q, head, hi, 0.3),
            plank(p, q, 69.6, foot, 0.3),
            plank(a + 4, b - 4, lo, 66.6, 0.3),
        ]
        for y in (foot - 1.1, head + 0.1):
            o.append(plank(p - 1.4, q + 1.4, y, y + 1.2, 1.2))
        for z in (p - 0.7, q + 0.7):
            o.append(plank(z - 0.7, z + 0.7, foot, head, 1.2))
        for z in (p + (q - p) * t / 4 for t in (1, 2, 3)):
            o.append(plank(z - 0.5, z + 0.5, foot, head, 0.7))
        rise = [
            (p + (q - p) * t / 14, head - 0.6 - 3.4 * (2 * t / 14 - 1) ** 2)
            for t in range(15)
        ]
        o.append(
            upright("arch", "x", SKIN, SKIN - 0.6, [*rise, (q, head), (p, head)], door)
        )
        glass.append(
            quad(
                "glass:door",
                [
                    (SKIN + 0.3, p, foot),
                    (SKIN + 0.3, q, foot),
                    (SKIN + 0.3, q, head),
                    (SKIN + 0.3, p, head),
                ],
                (-1, 0, 0),
                f"reflective, {SOUTH}",
            )
        )
    for z in edges[1:-1]:
        o.append(plank(z - 0.28, z + 0.28, lo, hi, 0.12, seam))
    # strap hinges at the leaves' hung edges, and a pair of handles where each two meet
    if i in (0, 2):
        y = 3.4 if i == 0 else 45.4
        for z, way in (
            (edges[0] + 0.5, 1),
            (edges[2] - 0.3, -1),
            (edges[2] + 0.3, 1),
            (edges[4] - 0.5, -1),
        ):
            tip = z + way * 15
            blade = [
                (z, y - 1.3),
                (z + way * 11, y - 0.55),
                (z + way * 12.6, y - 1.2),
                (tip, y),
                (z + way * 12.6, y + 1.2),
                (z + way * 11, y + 0.55),
                (z, y + 1.3),
            ]
            o.append(upright("strap", "x", SKIN - 0.95, SKIN - 1.3, blade, iron))
            for t in (3, 8, 13):
                o.append(
                    strut(
                        "bolt",
                        (SKIN - 1.2, z + way * t, y),
                        (SKIN - 1.55, z + way * t, y),
                        0.35,
                        0.3,
                        iron,
                        8,
                    )
                )
    if i == 2:
        for m in (edges[1], edges[3]):
            for z in (m - 2.4, m + 2.4):
                o.append(
                    strut(
                        "handle",
                        (SKIN - 2.6, z, 46.5),
                        (SKIN - 2.6, z, 53.5),
                        0.42,
                        0.42,
                        iron,
                        8,
                    )
                )
                for y in (45.6, 54.4):
                    o.append(
                        box("handle", SKIN - 1.15, z, 0.5, 1.7, y - 1.4, y + 1.4, iron)
                    )
                    o.append(
                        strut(
                            "handle",
                            (SKIN - 1.1, z, y),
                            (SKIN - 2.6, z, y + (0.9 if y < 50 else -0.9)),
                            0.4,
                            0.4,
                            iron,
                            8,
                        )
                    )
    return [
        garage.moved([p], Matrix.Translation((0, 0, -SUNK * IN)))[0] for p in o
    ], garage.moved(glass, Matrix.Translation((0, 0, -SUNK * IN)))


def moves():
    out = {}
    for i in range(4):
        skin, glass = carriage(i)
        out[f"door{i}"] = ("door", skin, glass)
    return out


def pose(name, ajar):
    """The garage's own sum, moved down to the floor it is measured from."""
    down = Matrix.Translation((0, 0, -SUNK * IN))
    return down @ garage.pose(name, ajar) @ down.inverted()


# ---- fence, stairs and mailbox
def fence():
    """Three pine rails on posts, stepping down the slope, wire mesh behind them, and a braced gate across the walk."""
    o = []
    pine, posts, gate = "fence pine", F["fence"]["posts"], F["fence"]["gate"]
    high = 50
    foot = lambda p: height(*p)
    turn = lambda p, q: math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for i, p in enumerate(posts):
        q = posts[i + 1] if i + 1 < len(posts) else posts[i - 1]
        o.append(
            post("post", *p, 5.4, foot(p) - 6, foot(p) + high + 0.4, pine, turn(p, q))
        )
    level = foot(posts[gate])
    for i, (p, q) in enumerate(zip(posts, posts[1:])):
        long = math.dist(p, q)
        n = 1 if i in (0, gate) else max(1, round(long / 92))
        spots = [along(p, q, k / n) for k in range(n + 1)]
        for a in spots[1:-1]:
            o.append(
                post(
                    "post", *a, 5.4, foot(a) - 6, foot(a) + high + 0.4, pine, turn(p, q)
                )
            )
        side = (-(q[1] - p[1]) / long, (q[0] - p[0]) / long)
        s = 1 if side[1] > 0 else -1
        for a, b in zip(spots, spots[1:]):
            ya, yb = foot(a), foot(b)
            if i == gate:
                a, b = along(a, b, 0.075), along(a, b, 0.925)
                ya = yb = level + 1
                for e in (along(a, b, 0.055), along(a, b, 0.945)):
                    o.append(
                        post(
                            "stile",
                            *e,
                            4.6,
                            level + 1.5,
                            level + high,
                            pine,
                            turn(p, q),
                        )
                    )
                off = [
                    (x + s * side[0] * 2.4, z + s * side[1] * 2.4) for x, z in (a, b)
                ]
                o.append(
                    beam(
                        "brace",
                        (*along(*off, 0.93), level + 40),
                        (*along(*off, 0.07), level + 7),
                        1.2,
                        6.4,
                        pine,
                    )
                )
                # its latch and the hinges on the other post
                for t, y in ((0.98, 34), (0.98, 41)):
                    x, z = along(*off, t)
                    o.append(
                        strut(
                            "latch",
                            (x + s * side[0] * 1.4, z + s * side[1] * 1.4, level + y),
                            (
                                x + s * side[0] * 1.4,
                                z + s * side[1] * 1.4,
                                level + y + 6,
                            ),
                            0.55,
                            0.55,
                            "gate iron",
                            8,
                        )
                    )
                x, z = along(*off, 1.0)
                o.append(
                    beam(
                        "latch",
                        (x - 5, z - 1.4, level + 32),
                        (x + 4, z + 1, level + 32),
                        0.8,
                        1,
                        "gate iron",
                    )
                )
            for _k, y in enumerate((6.5, 24.5, 42.5)):
                a2, b2 = (
                    (x + s * side[0] * 1.6, z + s * side[1] * 1.6) for x, z in (a, b)
                )
                o.append(beam("rail", (*a2, ya + y), (*b2, yb + y), 1.5, 5.6, pine))
            back = [(x - s * side[0] * 0.4, z - s * side[1] * 0.4) for x, z in (a, b)]
            CLEAR.append(
                quad(
                    "glass:wire",
                    [
                        (*back[0], ya + 2),
                        (*back[1], yb + 2),
                        (*back[1], yb + 46),
                        (*back[0], ya + 46),
                    ],
                    (s * side[0], s * side[1], 0),
                    "wire",
                )
            )
    return o


def stairs():
    """The flight beyond the gate, up to the screened porch's door."""
    t = F["stairs"]
    (x0, x1), z, (l0, l1), top = t["x"], t["foot"], t["landing"], t["top"]
    m, tread = "stair timber", "stair timber"
    base = height((x0 + x1) / 2, z)
    n = 9
    rise, run = (top - base) / n, (z - l1) / (n - 1)
    o = []
    for i in range(1, n):
        y, a = base + rise * i, z - run * (i - 0.5)
        for s in (-0.26, 0.26):
            o.append(
                box(
                    "tread",
                    (x0 + x1) / 2,
                    a + s * run,
                    x1 - x0 - 3,
                    run / 2 - 0.3,
                    y - 1.4,
                    y,
                    tread,
                )
            )
        o.append(
            box(
                "riser",
                (x0 + x1) / 2,
                a + run / 2 - 0.8,
                x1 - x0 - 3,
                1.2,
                y - 6,
                y - 1.5,
                m,
            )
        )
    k = round((l1 - l0) / 5.75)
    for i in range(k):
        a = l0 + (l1 - l0) * (i + 0.5) / k
        o.append(
            box(
                "board",
                (x0 + x1) / 2,
                a,
                x1 - x0,
                (l1 - l0) / k - 0.3,
                top - 1.3,
                top,
                tread,
            )
        )
    for x in (x0, x1):
        o.append(beam("rim", (x, l0, top - 10.5), (x, l1, top - 10.5), 1.6, 9.2, m))
        o.append(beam("string", (x, l1, top - 12), (x, z, base - 3), 1.6, 11, m))
        o.append(post("post", x, z, 4.2, base - 5, base + 34, m))
        o.append(post("post", x, l1, 4.2, height(x, l1) - 5, top + 34.4, m))
        o.append(post("post", x, l0, 4.2, height(x, l0) - 5, top + 34.4, m))
        o += railing((x, l1, top), (x, z, base + rise * 0.3), m, 2, 2)
    o += railing((x0, l0, top), (x0, l1, top), m, 2, 2)
    o += railing((x0, l0, top), (x1, l0, top), m, 2, 2)
    o.append(beam("rim", (x0, l0, top - 10.5), (x1, l0, top - 10.5), 1.6, 9.2, m))
    return o


def mailbox():
    """A black steel box on a square post, its mouth toward the street."""
    x, z = F["mailbox"]
    y = height(x, z)
    m = "mail black"
    o = [box("mailpost", x + 7, z, 3.6, 3.6, y - 6, y + 53, m, 0.5)]
    foot = y + 38.5
    half, side = 4.3, 5.6
    profile = [
        (-half, 0),
        (half, 0),
        (half, side),
        *(
            (half * math.cos(a), side + 3.9 * math.sin(a))
            for a in (math.pi * i / 16 for i in range(1, 16))
        ),
        (-half, side),
    ]
    ring = [(z + u, foot + v) for u, v in profile]
    o.append(upright("mailbox", "x", x - 17, x + 5.4, ring, m))
    lip = [(z + u * 1.06, foot + (v - 5) * 1.05 + 5) for u, v in profile]
    o.append(upright("mailbox", "x", x - 18, x - 17, lip, m))
    o.append(upright("mailbox", "x", x + 4.6, x + 5.8, lip, m))
    for i in range(1, 6):
        a = x - 17 + 22 * i / 6
        o.append(
            upright(
                "mailbox",
                "x",
                a - 0.15,
                a + 0.15,
                [(z + u * 1.02, foot + (v - 5) * 1.02 + 5) for u, v in profile],
                m,
            )
        )
    o.append(box("mailplate", x - 6, z, 21, 7.4, foot - 1.4, foot, m))
    # the arm under it, curved
    arm = curve(
        [
            (x - 9, foot - 1.6),
            (x - 1, foot - 3.4),
            (x + 4, foot - 8.5),
            (x + 6.4, foot - 17),
        ],
        5,
    )
    under = [(a, b) for a, b in arm]
    [(a + 1.6, b + 1.2) if i else (a, b + 0.4) for i, (a, b) in enumerate(arm)]
    o.append(
        upright("mailarm", "z", z - 1.2, z + 1.2, [*under, (x + 6.6, foot - 1.4)], m)
    )
    # its flag, down
    o += [
        strut(
            "flag",
            (x - 12.5, z + half, foot + 6.4),
            (x - 12.5, z + half + 0.7, foot + 6.4),
            1,
            1,
            "mail red",
            16,
        ),
        box("flag", x - 9, z + half + 0.6, 7, 0.4, foot + 5.7, foot + 7.1, "mail red"),
        box(
            "flag",
            x - 5.2,
            z + half + 0.6,
            3.6,
            0.4,
            foot + 4.4,
            foot + 7.3,
            "mail red",
        ),
        box("latch", x - 18.6, z, 0.8, 1.6, foot + 6.6, foot + 8.8, m),
        strut("finial", (x + 7, z, y + 53), (x + 7, z, y + 55), 1.7, 0.4, m, 12),
    ]
    return o


def stiles():
    """What of the front doors is steel, so only their glass lets the foyer's light out. The page draws the doors themselves."""
    steel = lambda x0, x1, y0, y1: box(
        "shade", (x0 + x1) / 2, 706.9, x1 - x0, 2, y0, y1, "metal"
    )
    steel(650.5, 709.5, 0, 8)
    steel(650.5, 709.5, 89, 94)
    for x0, x1 in ((650.5, 655), (677.3, 682.7), (705, 709.5)):
        steel(x0, x1, 8, 89)
    steel(673.6, 686.4, 32, 52)
    # rippled glass and closed shutters pass some of what falls on them
    house.netting(0.6)
    for x0, x1, z, y0, y1 in (
        (655, 705, 706.9, 8, 89),
        (798, 871.5, 785, 9, 94),
        (372, 410, 757.6, 10.6, 80.6),
        (552.6, 591, 757.6, 10.6, 80.6),
    ):
        quad(
            "shade",
            [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)],
            (0, 1, 0),
            "netting",
        )


CLEAR = []


def furnish(main):
    shades()
    stiles()
    keep = (
        grounds()
        + porch()
        + bench()
        + doorbell()
        + facades()
        + fence()
        + stairs()
        + mailbox()
    )
    for i, (x, z) in enumerate(F["pots"]):
        keep += juniper(x, z, i + 7)
    glows = []
    for spot in F["lanterns"]:
        keep += lantern(spot)
        glows.append(rounded_bulb(spot["x"], spot["z"] + 5.2, spot["y"] + 3))
    L.lamps[LANTERNS] = [
        L.measured(f) for f in main["fixtures"] if f["entity"] == LANTERNS
    ]
    return keep, glows, [], {}


def panes():
    return CLEAR
