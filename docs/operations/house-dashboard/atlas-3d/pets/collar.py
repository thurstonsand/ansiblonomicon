"""Chance's collar: brown webbing with a brass buckle, sitting on whatever shape his neck takes."""

import numpy as np
from coat import srgb
from scipy.spatial import cKDTree
from shape import unit


def collar(animal, body, along=0.35, lift=0.001, wide=0.024, around=44, buckle=200):
    """Webbing and buckle as (vertices, triangles, colors). `along` runs from c5 to c2 up the neck; `buckle` is its place round it, degrees."""
    r = animal.rig
    a, b = r.pivot[r.index["c5"]], r.pivot[r.index["c2"]]
    middle, way = (
        a + (b - a) * along + np.array([0, 0.012, -0.012]),
        unit(np.array([0, 0.55, 0.85])),
    )
    side = np.array([1.0, 0, 0])
    down = np.cross(way, side)
    d = animal.v - middle
    neck = (np.linalg.norm(d, axis=1) < 0.13) & (animal.pinna == 0)
    near = (np.abs(d @ way) < 0.012) & neck
    turn = np.degrees(np.arctan2(d @ down, d @ side)) % 360
    out = np.hypot(d @ down, d @ side)
    angles = np.arange(around) * 360 / around
    reach = np.array(
        [
            np.max(out[near & (np.abs((turn - t + 180) % 360 - 180) < 9)], initial=0)
            for t in angles
        ]
    )
    # an even band: the first few harmonics of the neck's outline
    known = reach > 0
    t = np.radians(angles)
    waves = np.stack(
        [np.ones(around), np.cos(t), np.sin(t), np.cos(2 * t), np.sin(2 * t)], 1
    )
    reach = waves @ np.linalg.lstsq(waves[known], reach[known], rcond=None)[0]
    spoke = lambda t: (
        np.outer(np.cos(np.radians(t)), side) + np.outer(np.sin(np.radians(t)), down)
    )
    size = body["frames"][2]
    skin, posed = animal.v, body["skin"][0]
    tree = cKDTree(skin)

    def ride(p):
        _, k = tree.query(p, 24)
        w = 1 / (np.linalg.norm(skin[k] - p[:, None], axis=2) + 0.004) ** 2
        w /= w.sum(1, keepdims=True)
        out = np.empty_like(p)
        for i in range(len(p)):
            x, y = skin[k[i]], posed[k[i]]
            cx, cy = w[i] @ x, w[i] @ y
            u, _, vt = np.linalg.svd(((y - cy) * w[i][:, None]).T @ (x - cx))
            u[:, 2] *= np.sign(np.linalg.det(u @ vt))
            out[i] = cy + (u @ vt) @ (p[i] - cx) * size
        return out

    rows = [
        middle + spoke(angles) * (reach + lift + e)[:, None] + way * h
        for h, e in (
            (-wide / 2, -0.001),
            (-wide / 2, 0.0015),
            (wide / 2, 0.0015),
            (wide / 2, -0.001),
        )
    ]
    v = np.vstack(rows)
    f = []
    for a in range(4):
        for i in range(around):
            j, c = (i + 1) % around, (a + 1) % 4
            f += [
                (a * around + i, a * around + j, c * around + j),
                (a * around + i, c * around + j, c * around + i),
            ]
    v, f = ride(v), np.array(f)
    colors = np.tile(srgb(58, 46, 36), (len(v), 1))
    # the buckle: a brass frame lying on the band
    k = round(buckle / 360 * around) % around
    c = middle + spoke([angles[k]])[0] * (reach[k] + lift + 0.004)
    tangent = unit(np.cross(way, spoke([angles[k]])[0]))
    corner = [
        c + tangent * x * 0.021 + way * y * 0.019
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    bv, bf = [], []
    for p, q in zip(corner, corner[1:] + corner[:1]):
        axis = unit(q - p)
        u = unit(np.cross(axis, spoke([angles[k]])[0]))
        w = np.cross(axis, u)
        n = len(bv)
        for end in (p - axis * 0.002, q + axis * 0.002):
            bv += [
                end + (u * np.cos(t) + w * np.sin(t)) * 0.0024
                for t in np.arange(6) * np.pi / 3
            ]
        for i in range(6):
            j = (i + 1) % 6
            bf += [(n + i, n + j, n + 6 + j), (n + i, n + 6 + j, n + 6 + i)]
    bv = ride(np.array(bv))
    return (v, f, colors), (bv, np.array(bf), np.tile(srgb(212, 172, 84), (len(bv), 1)))
