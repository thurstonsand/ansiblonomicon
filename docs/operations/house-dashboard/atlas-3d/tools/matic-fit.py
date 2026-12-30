"""Register verified Matic surface pages to Atlas walls. Never fit to a run."""

import hashlib
import json
import os
import struct
import subprocess
import sys
from email.parser import BytesHeaderParser
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize


def get(path):
    response = subprocess.run(
        [
            "sudo",
            "-n",
            "net-probe",
            "curl",
            "-fsS",
            "-m",
            "30",
            "-i",
            "-H",
            "@-",
            "http://10.10.40.42/api/" + path,
        ],
        input=f"Authorization: Bearer {os.environ['HA_TOKEN']}\n".encode(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    headers, body = response.split(b"\r\n\r\n", 1)
    return BytesHeaderParser().parsebytes(headers.split(b"\r\n", 1)[1]), body


def surfaces(entry, revision):
    path = f"matic_robot/slam_scene/{entry}"
    headers, manifest = get(path)
    if (
        headers["X-Matic-Revision"] != str(revision)
        or headers["X-Matic-Floor-Coherent"] != "1"
    ):
        raise ValueError("Matic scene changed during capture")
    magic, version, stride, size, count = struct.unpack_from("<8sHHII", manifest)
    if (magic, version, stride) != (b"MATICMF\0", 1, 28) or len(
        manifest
    ) != 20 + size + count * stride:
        raise ValueError("Unsupported Matic manifest")
    metadata = json.loads(manifest[20 : 20 + size])
    tiles = list(struct.iter_unpack("<iiII12s", manifest[20 + size :]))
    pages = b"".join(
        get(
            path
            + "/pages?ids="
            + ",".join(tile[-1].hex() for tile in tiles[i : i + 160])
        )[1]
        for i in range(0, count, 160)
    )
    points = np.frombuffer(pages, np.uint8).reshape(-1, 6)
    offset, cloud = 0, []
    for x, y, ground, raised, digest in tiles:
        page = points[offset : offset + ground + raised]
        if (
            hashlib.sha256(ground.to_bytes(4, "little") + page.tobytes()).digest()[:12]
            != digest
        ):
            raise ValueError("Matic scene page does not match manifest")
        start = offset + ground
        offset = start + raised
        tile = points[start:offset]
        cloud.append(tile[tile[:, 2] > 6, :2] + [32 * x, 32 * y])
    if offset != len(points):
        raise ValueError("Missing or extra Matic page data")
    return (np.concatenate(cloud) + 0.5) * metadata["meters_per_cell"] / 0.0254


def fit(floor, cloud, seed, target):
    image = Image.new("L", (2200, 1800), 255)
    draw = ImageDraw.Draw(image)
    for x, z, w, d in floor["walls"]:
        draw.rectangle([round(v * 2) for v in (x, z, x + w, z + d)], outline=0)
    for x, z, u, v, *_ in floor["windows"]:
        dx, dz = (2.5 if x == u else 0), (2.5 if z == v else 0)
        draw.rectangle(
            [round(q * 2) for q in (x - dx, z - dz, u + dx, v + dz)], outline=0
        )
    distance = distance_transform_edt(np.array(image)) / 2

    def project(params, points):
        x, z, turn = params
        c, s = np.cos(turn / 100), np.sin(turn / 100)
        return points @ [[c, s], [s, -c]] + [x, z]

    # Narrow the wall band in stages. The bounded loss discounts furniture.
    def loss(params, band):
        indices = 2 * project(params, cloud[::13]).T[::-1]
        gaps = map_coordinates(distance, indices, order=1, cval=100)
        return -np.mean(np.exp(-0.5 * (gaps / band) ** 2))

    for band in (9, 5, 2, 1):
        result = minimize(loss, seed, args=(band,), method="Powell")
        if not result.success:
            raise ValueError(result.message)
        seed = result.x
    overlay = Image.new("RGB", image.size, "white")
    draw = ImageDraw.Draw(overlay)
    draw.point(list(map(tuple, project(seed, cloud) * 2)), fill="#435062")
    for x, z, w, d in floor["walls"]:
        draw.rectangle([v * 2 for v in (x, z, x + w, z + d)], outline="red", width=2)
    overlay.crop((650, 320, 2000, 1580)).resize((900, 840)).save(target)
    return {"x": seed[0], "z": seed[1], "angle": seed[2] / 100}


folder = Path(sys.argv[1])
seeds = json.loads(Path("matic.local.json").read_text())
maps = {}
for floor in json.loads(Path("dist/house.json").read_text())["floors"]:
    name = floor["id"]
    if name not in ("main", "second"):
        continue
    state = json.loads(get(f"states/vacuum.{name}_floor_matic")[1])
    entry = quote(state["attributes"]["matic_entry_id"], safe="")
    path = f"matic_robot/household_map/{entry}"
    data = json.loads(get(path)[1])
    if not (
        data["map_session_verified"]
        and data["map_floor_coherent"]
        and data["map_complete"]
        and not data["map_truncated"]
    ):
        raise ValueError(f"Unverified or incomplete {name} map")
    cloud = surfaces(entry, data["map_revision"])
    after = json.loads(get(path)[1])
    if any(data[k] != after[k] for k in data if k != "pose"):
        raise ValueError("Matic changed maps during capture")
    origin = seeds[name]
    seed = [origin["x"], origin["z"], origin["angle"] * 100]
    maps[name] = dict(
        key=data["map_session_key"], **fit(floor, cloud, seed, folder / f"{name}.png")
    )
print(json.dumps(maps))
