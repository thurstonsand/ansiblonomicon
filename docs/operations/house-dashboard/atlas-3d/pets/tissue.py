"""Settles skin over a posed animal: it keeps its own shape, stays outside muscle and bone, and is pressed flat where it meets the seat or another part of the body.

Projective dynamics: every round fits a rotation to each patch of skin, then solves once for positions that suit them all. The matrix never changes, so it is factored once.
"""

import numpy as np
import scipy.sparse as sp
from anatomy import cotangents
from mathutils.bvhtree import BVHTree
from scipy.sparse.linalg import splu


def nearest(tree, points, reach):
    """Closest point, normal, face and distance on a surface; distance is infinite when nothing is within reach."""
    c, n = np.zeros((len(points), 3)), np.zeros((len(points), 3))
    face, d = np.full(len(points), -1), np.full(len(points), np.inf)
    for i, p in enumerate(points):
        at, normal, k, far = tree.find_nearest(p, reach)
        if at is not None:
            c[i], n[i], face[i], d[i] = at, normal, k, far
    return c, n, face, d


class Tissue:
    def __init__(self, rest, f, depth, parts, scale):
        """depth: how far each vertex sits from bone. parts: which limb it belongs to. scale: a length typical of the animal, metres."""
        self.rest, self.f, self.parts, self.scale = rest, f, parts, scale
        lap, area = cotangents(rest, f)
        self.w = (sp.diags(lap.diagonal()) - lap).tocoo()
        firm = 1 / (1 + (depth / (0.018 * scale)) ** 2)
        self.hold = area / area.mean() * (0.02 + 1.2 * firm**2)
        self.touch = np.full(len(rest), 0.8)
        self.lap = lap
        self.solve = splu((lap + sp.diags(self.hold + self.touch)).tocsc()).solve
        self.edge = rest[self.w.row] - rest[self.w.col]

    def rotations(self, p):
        e = p[self.w.row] - p[self.w.col]
        s = np.einsum("e,ea,eb->eab", self.w.data, e, self.edge).reshape(-1, 9)
        s = np.stack(
            [np.bincount(self.w.row, s[:, k], len(p)) for k in range(9)], 1
        ).reshape(-1, 3, 3)
        u, _, vt = np.linalg.svd(s)
        u[:, :, 2] *= np.sign(np.linalg.det(u @ vt))[:, None]
        return u @ vt

    def settle(
        self,
        goal,
        size,
        planes,
        inside=None,
        gap=None,
        rounds=40,
        clearance=0.0,
        hollow=0.0,
    ):
        """goal: skinned positions. inside: a tree of posed muscle and bone. gap: how far outside it each vertex rests. planes: (point, normal) nothing may cross."""
        p, rest = goal.copy(), self.rest * size
        edge = self.edge * size
        reach = 0.05 * self.scale
        push = {}
        for k in range(rounds):
            if k % 4 == 0:
                push = self.contacts(p, rest, inside, gap, reach)
            r = self.rotations(p)
            pull = (
                np.einsum("eab,eb->ea", (r[self.w.row] + r[self.w.col]) / 2, edge)
                * self.w.data[:, None]
            )
            b = np.stack(
                [np.bincount(self.w.row, pull[:, i], len(p)) for i in range(3)], 1
            )
            aim = p.copy()
            for idx, spot, normal in push.values():
                far = np.einsum("ij,ij->i", spot - aim[idx], normal)
                aim[idx] += normal * np.clip(far, 0, reach)[:, None]
            for point, normal in planes:
                low = (aim - point) @ normal - clearance
                aim -= np.outer(np.minimum(low, 0), normal)
            p = self.solve(b + self.hold[:, None] * goal + self.touch[:, None] * aim)
        for point, normal in planes:
            low = (p - point) @ normal - clearance
            p -= np.outer(np.minimum(low, 0), normal)
        return p

    def contacts(self, p, rest, inside, gap, reach):
        out = {}
        if inside:
            c, n, _, d = nearest(inside, p, reach * 0.5)
            under = np.einsum("ij,ij->i", p - c, n)
            # skin that stands inside a tendon at rest may stay as deep as it was
            least = np.where(
                gap > 0, 0.6 * np.minimum(gap, 0.004 * self.scale), 1.2 * gap - 0.001
            )
            i = np.flatnonzero((under < least) & (d < 0.02 * self.scale))
            out["flesh"] = i, c[i] + n[i] * least[i, None], n[i]
        faces = np.cross(
            p[self.f[:, 1]] - p[self.f[:, 0]], p[self.f[:, 2]] - p[self.f[:, 0]]
        )
        outward = np.stack(
            [
                np.bincount(self.f.ravel(), np.repeat(faces[:, k], 3), len(p))
                for k in range(3)
            ],
            1,
        )
        for part in np.unique(self.parts):
            mine = self.parts[self.f[:, 0]] == part
            tree = BVHTree.FromPolygons(p.tolist(), self.f[mine].tolist())
            others = np.flatnonzero(self.parts != part)
            c, n, face, d = nearest(tree, p[others], reach)
            hit = face >= 0
            deep = np.einsum("ij,ij->i", p[others] - c, n) / self.scale
            within = (deep < 0.002) & (
                deep > -0.012
            )  # deeper than this is the far side of a thigh, not a touch
            # past the edge of a part, skin can be level with it and still be nowhere near
            over = np.zeros(len(others), bool)
            over[hit] = (d[hit] / self.scale) ** 2 - deep[hit] ** 2 < 0.025**2
            apart = np.zeros(len(others))
            apart[hit] = np.linalg.norm(
                rest[others[hit]] - rest[self.f[mine][face[hit], 0]], axis=1
            )
            # skin that touches faces what it touches; skin running on past a joint does not
            facing = np.einsum("ij,ij->i", outward[others], n) < -0.35 * np.linalg.norm(
                outward[others], axis=1
            )
            i = over & within & facing & (apart > 0.055 * self.scale)
            # both sides give way, so each goes half the distance
            half = (c[i] + p[others[i]]) / 2 + n[i] * 0.001 * self.scale
            out[f"part{part}"] = others[i], half, n[i]
        return out
