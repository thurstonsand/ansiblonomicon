"""Grows the coat on a posed animal. The hairs are combed and colored on the standing animal, then carried to the pose, so every pose wears the same coat."""

import numpy as np
from coat import COATS, Place, normals
from scipy.spatial import cKDTree
from shape import ramp


def flow(animal):
    """Which way the hair lies at each vertex: back from the nose, along the body and down the legs."""
    v, f = animal.v, animal.f
    n = normals(v, f)
    names, w = animal.rig.names, animal.weights
    where = Place(animal)
    place = where.fields
    way = np.tile([0.0, -1.0, -0.28], (len(v), 1))
    belly = np.clip(-n[:, 2], 0, 1)[:, None]
    way = way * (1 - 0.6 * belly) + np.array([0, -1, 0]) * 0.6 * belly
    legs = np.clip(sum(place[k] for k in ("arm", "hand", "shin", "foot")), 0, 1)[
        :, None
    ]
    way = way * (1 - legs) + np.array([0, -0.15, -1]) * legs
    feet = np.clip(place["toe"], 0, 1)[:, None]
    way = way * (1 - feet) + np.array([0, 1, -0.5]) * feet
    limb = np.clip(place["thigh"] + place["upper"], 0, 1)[:, None] * (1 - legs)
    way = way * (1 - 0.6 * limb) + np.array([0, -0.7, -1]) * 0.6 * limb
    # the tail's own direction, link by link
    tails = [i for i, k in enumerate(names) if k.startswith("tail")]
    p = animal.rig.pivot[tails]
    along = np.vstack([p[1:] - p[:-1], p[-1:] - p[-2:-1]])
    along /= np.linalg.norm(along, axis=1)[:, None]
    tail = place["tail"][:, None]
    way = way * (1 - tail) + w[:, tails] @ along
    out = v - (where.tip - np.array([0, 0.012 * animal.scale, 0]))
    out /= np.linalg.norm(out, axis=1)[:, None]
    head = ramp(0.3, 0.7, place["head"])[:, None]
    way = way * (1 - head) + out * head
    if animal.species == "dog":
        way = np.where(
            place["ear"][:, None] > 0.28,
            np.stack([0.3 * np.sign(v[:, 0]), 0 * v[:, 0], np.full(len(v), -1.0)], 1),
            way,
        )
    # smoothed so neighbors agree
    way -= n * np.einsum("ij,ij->i", way, n)[:, None]
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    i, j = f.ravel(), np.roll(f, 1, 1).ravel()
    for _ in range(12):
        s = (
            way
            + 0.5
            * np.stack(
                [
                    np.bincount(i, way[j, k], len(v))
                    + np.bincount(j, way[i, k], len(v))
                    for k in range(3)
                ],
                1,
            )
            / 6
        )
        s -= n * np.einsum("ij,ij->i", s, n)[:, None]
        way = s / np.maximum(np.linalg.norm(s, axis=1), 1e-9)[:, None]
    return way


def scatter(animal, count, rng, weigh=None):
    """`count` roots spread over the coat: their triangle and place in it."""
    v, f = animal.v, animal.f
    coat, place = COATS[animal.who], Place(animal)
    area = np.linalg.norm(
        np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1
    )
    even = np.full((len(f), 3), 1 / 3)
    at, mid = place.at(f, even), v[f].mean(1)
    share = area * coat.thickness(mid, at) * (coat.length(mid, at) > 0)
    # short hair is finer and closer
    share *= np.clip(
        0.020 * animal.scale**0.3 / np.maximum(coat.length(mid, at), 1e-3), 0.8, 3.0
    ) ** (0.9 if weigh is None else weigh)
    tri = np.sort(rng.choice(len(f), count, p=share / share.sum()))
    a, b = rng.random((2, count))
    a, b = np.where(a + b > 1, (1 - a, 1 - b), (a, b))
    return f[tri], np.stack([1 - a - b, a, b], 1), place


def carried(way, rest, posed, tri):
    """Takes a direction lying in a resting triangle to where the triangle went."""
    e1, e2 = rest[tri[:, 1]] - rest[tri[:, 0]], rest[tri[:, 2]] - rest[tri[:, 0]]
    a, b, c = (np.einsum("ij,ij->i", p, q) for p, q in ((e1, e1), (e1, e2), (e2, e2)))
    d, e = np.einsum("ij,ij->i", way, e1), np.einsum("ij,ij->i", way, e2)
    det = np.maximum(a * c - b * b, 1e-18)
    s, t = (d * c - e * b) / det, (e * a - d * b) / det
    out = (posed[tri[:, 1]] - posed[tri[:, 0]]) * s[:, None] + (
        posed[tri[:, 2]] - posed[tri[:, 0]]
    ) * t[:, None]
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]


def grow(
    animal, body, count, points=6, seed=3, planes=(), wisp=26, weigh=None, bend=1.0
):
    """Hairs as (count, points, 3), with their colors, widths and roots. `wisp` hairs share each clump."""
    rng = np.random.default_rng(seed)
    coat = COATS[animal.who]
    tri, bary, place = scatter(animal, count, rng, weigh)
    at = place.at(tri, bary)
    root0 = np.einsum("nk,nkj->nj", bary, animal.v[tri])
    posed = body["skin"][0]
    size = body["frames"][2]
    root = np.einsum("nk,nkj->nj", bary, posed[tri])
    n = np.einsum("nk,nkj->nj", bary, normals(posed, animal.f)[tri])
    n /= np.linalg.norm(n, axis=1)[:, None]
    comb = np.einsum("nk,nkj->nj", bary, flow(animal)[tri])
    way = carried(comb, animal.v, posed, tri)
    way = way - n * np.einsum("ij,ij->i", way, n)[:, None]
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    guard = rng.random(count) < 0.35
    length = (
        coat.length(root0, at)
        * size
        * np.where(guard, rng.uniform(0.85, 1.18, count), rng.uniform(0.5, 0.9, count))
    )
    # hairs of a wisp lean together
    heads = rng.choice(count, max(4, count // wisp), False)
    near = cKDTree(root0[heads]).query(root0)[1]
    lean = (
        rng.normal(0, 1, (len(heads), 3))[near] * 0.16
        + rng.normal(0, 1, (count, 3)) * 0.13
    )
    way = way + lean
    way = way - n * np.einsum("ij,ij->i", way, n)[:, None]
    way /= np.linalg.norm(way, axis=1)[:, None]
    lift = np.radians(
        coat.lift * np.clip(rng.normal(1, 0.22, count) + 0.25 * guard, 0.35, 2)
    )
    lift *= np.where(at["head"] > 0.5, 0.75, 1)
    t = np.linspace(0, 1, points)[None, :, None]
    out = (
        np.cos(lift)[:, None, None] * way[:, None]
        + np.sin(lift)[:, None, None] * n[:, None]
    )
    hair = root[:, None] + length[:, None, None] * (
        t * out - 0.30 * bend * t**2 * n[:, None] * np.sin(lift)[:, None, None]
    )
    pull = coat.clump * np.where(at["head"] > 0.5, 0.45, 1.0)[:, None, None] * t**1.6
    hair = (
        hair
        + (hair[heads][near] + (root - root[heads][near])[:, None] * 0.25 - hair)
        * pull
        * np.minimum(1, length / np.maximum(length[heads][near], 1e-4))[:, None, None]
    )
    sway = (
        rng.normal(0, 1, (count, 3))[:, None]
        * np.sin(t * 3 + rng.uniform(0, 6, count)[:, None, None])
        * length[:, None, None]
        * 0.035
        * t
    )
    hair = hair + sway
    for point, normal in planes:
        low = (hair - point) @ normal - 0.0006
        hair = hair - np.minimum(low, 0)[..., None] * normal
    worn = body.get("collar")
    if worn:
        shown = (at["ear"] < 0.1) & (at["head"] < 0.5)
        hair[shown] = worn.pressed(hair[shown].reshape(-1, 3)).reshape(-1, points, 3)
    low, mid, tip, _ = coat.color(root0, at, rng)
    return {
        "hair": hair,
        "root": low,
        "middle": mid,
        "tip": tip,
        "guard": guard,
        "tri": tri,
        "bary": bary,
        "normal": n,
        "length": length,
        "at": at,
    }


def skin_colors(animal):
    """The color of the bare skin at each vertex."""
    where = Place(animal)
    place = where.fields
    return COATS[animal.who].color(animal.v, place, np.random.default_rng(1))[3]
