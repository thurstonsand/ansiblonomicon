"""Mochi's and Chance's coats, read off their photos: color, length and lie of the hair at any point of the standing animal.

Colors are linear. What a photo does not show, mostly the far side of each, mirrors the side it does.
"""

import numpy as np
import sculpt
from anatomy import unstretched
from mathutils import Vector, noise
from scipy.spatial import cKDTree
from shape import HEADS, ramp, unit

srgb = lambda *c: (np.array(c) / 255) ** 2.2
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[:, None]


def cloud(p, size, seed=0, stretch=(1, 1, 1)):
    """Smooth noise, about -0.5 to 0.5, with features of about `size` metres."""
    q = p / np.array(stretch) / size + seed * 17.3
    return np.array([noise.noise(Vector(x)) for x in q])


# the nose leather: its middle, from the tip of the muzzle, and its size
NOSES = {
    "mochi": (np.array([0, -0.001, 0.002]), np.array([0.0056, 0.0065, 0.0046])),
    "chance": (np.array([0, -0.010, -0.001]), np.array([0.0212, 0.0165, 0.0165])),
}


class Place:
    """What the coat needs to know about points of the skin: which part of the body, and how far along it."""

    def __init__(self, animal):
        names, w = animal.rig.names, animal.weights
        share = lambda *starts: w[
            :, [i for i, n in enumerate(names) if n.startswith(starts)]
        ].sum(1)
        self.fields = {
            "head": share("head", "jaw"),
            "tail": share("tail"),
            "arm": share("radius"),
            "hand": share("carpus", "fingers"),
            "shin": share("tibia"),
            "foot": share("tarsus", "toes"),
            "toe": share("fingers", "toes"),
            "upper": share("humerus", "scapula"),
            "thigh": share("femur"),
        }
        links = [(i, int(n[4:])) for i, n in enumerate(names) if n.startswith("tail")]
        last = max(k for _, k in links)
        self.fields["along"] = sum(w[:, i] * k / last for i, k in links)
        ear, inner = ears(animal)
        self.fields["ear"], self.fields["inner"] = ear, inner
        eye = np.min(
            [
                np.linalg.norm(animal.v - v.mean(0), axis=1) - np.ptp(v[:, 0]) / 2
                for v, _ in animal.eyes.values()
            ],
            0,
        )
        tear = np.full(len(animal.v), 1.0)
        if (
            animal.species == "cat"
        ):  # its lids hug the eyeball, so only their edge is bare
            edge = rims(animal)
            eye = cKDTree(edge).query(animal.v)[0]
            for s in (-1, 1):
                own = edge[edge[:, 0] * s > 0]
                corner = own[np.argmin(own @ np.array([s, 0, 0.45]))]
                tear = np.minimum(tear, np.linalg.norm(animal.v - corner, axis=1))
        self.fields["eye"], self.fields["tear"] = eye, tear
        self.fields["pad"] = pads(animal)
        fore = unit((0, 1, -0.45) if animal.species == "cat" else (0, 1, -0.05))
        middle = np.flatnonzero(np.abs(animal.v[:, 0]) < 0.004 * animal.scale)
        self.tip = animal.v[middle[np.argmax(animal.v[middle] @ fore)]] * [0, 1, 1]
        self.fields["muzzle"] = np.linalg.norm(animal.v - self.tip, axis=1)
        reach = (animal.v - self.tip - NOSES[animal.who][0]) / NOSES[animal.who][1]
        self.fields["nose"] = 1.0 * (np.linalg.norm(reach, axis=1) < 1)

    def at(self, tri, bary):
        return {k: np.einsum("ij,ij->i", v[tri], bary) for k, v in self.fields.items()}


def rims(animal):
    """The edges of the lids: where the skin is open beside an eye."""
    f = animal.f
    edge = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    pair, uses = np.unique(edge, axis=0, return_counts=True)
    v = animal.v[np.unique(pair[uses == 1])]
    _, eyes = animal.shaped({})
    near = [
        np.linalg.norm(v - e.mean(0), axis=1) < 1.6 * np.ptp(e[:, 0]) / 2
        for e in eyes.values()
    ]
    return v[near[0] | near[1]]


def ears(animal):
    """How far up an ear each vertex is, and whether it is on the inside."""
    from shape import Ear

    if animal.species == "dog":
        return animal.pinna, animal.lining
    v, f = animal.generic, animal.f
    n = normals(v, f)
    ear, inner = np.zeros(len(v)), np.zeros(len(v))
    for s in (-1, 1):
        e = Ear(v, (0.030, 0.186, 0.243), (0.0545, 0.232, 0.2855), s, 0.034, f)
        opening = unit((0.45 * s, 0.8, -0.35))
        ear = np.maximum(ear, np.clip(e.h, 0, 1) * (e.w > 0.05))
        inner = np.maximum(inner, ramp(-0.05, 0.25, n @ opening) * (e.w > 0.05))
    return ear, inner


def pads(animal):
    n = normals(animal.v, animal.f)
    down, high = (
        ((-0.55, -0.8), (0.010, 0.006))
        if animal.species == "cat"
        else ((-0.72, -0.86), (0.011, 0.007))
    )
    return ramp(*down, n[:, 2]) * ramp(*high, animal.v[:, 2] - animal.v[:, 2].min())


def normals(v, f):
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.stack(
        [np.bincount(f.ravel(), np.repeat(c[:, k], 3), len(v)) for k in range(3)], 1
    )
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


# ---- Mochi: brown mackerel tabby and white ----

WHITE, CREAM = srgb(244, 236, 222), srgb(232, 210, 176)
TAN, GREY, STRIPE, RUST = (
    srgb(88, 74, 57),
    srgb(100, 94, 86),
    srgb(8, 7, 6),
    srgb(104, 60, 30),
)
PINK, ROSE, INK = srgb(222, 176, 160), srgb(222, 142, 132), srgb(20, 17, 17)


class Mochi:
    undercoat = srgb(150, 140, 128)

    def color(self, p, at, rng):
        """Root, middle and tip colors of a hair, and of the skin under it."""
        x, y, z = p.T
        side = np.abs(x)
        n = len(p)
        rag = (
            0.6 * cloud(p, 0.018, 1)
            + 0.45 * cloud(p, 0.007, 2)
            + 0.10 * rng.standard_normal(n)
        )
        body = self.saddle(x, y, z, side, rag, at)
        face, line, _blaze = self.mask(p, rag)
        tabby = np.where(at["head"] > 0.5, face, body)
        tail = ramp(0.10, 0.2, at["along"])
        tabby = np.maximum(tabby, ramp(0.0, 0.03, at["along"]))
        # stripes run round the body, broken up as they go
        wander = 0.026 * cloud(p, 0.06, 5) + 0.012 * cloud(p, 0.022, 6)
        bars = np.sin((y + 0.10 * (z - 0.2) + wander) * 2 * np.pi / 0.031)
        bars = ramp(
            -0.25,
            0.45,
            bars + 1.7 * cloud(p, 0.014, 7, (1, 1, 2.4)) + 0.25 * cloud(p, 0.004, 8),
        )
        spine = ramp(0.012, 0.004, side + 0.006 * rag) * (y < 0.1) * (z > 0.2)
        dark = np.maximum(bars * 0.92, spine * 0.9)
        dark = np.where(at["head"] > 0.5, line, dark)
        rings = ramp(
            -0.35, 0.1, np.sin(at["along"] * 2 * np.pi * 5.2 + 0.6 + 0.8 * rag)
        ) * ramp(0.10, 0.25, at["along"])
        dark = np.where(
            tail > 0.5,
            np.maximum(rings, ramp(0.66, 0.72, at["along"] + 0.03 * rag)),
            dark,
        )
        ground = mix(
            np.tile(TAN, (n, 1)),
            RUST[None],
            0.45
            * ramp(0.12, 0.4, cloud(p, 0.045, 9))
            * (at["head"] < 0.5)
            * (tail < 0.5),
        )
        ground = mix(ground, GREY[None], 0.9 * tail)
        ground *= (rng.uniform(0.50, 1.0, n) * (1 - 0.15 * at["head"]))[:, None]
        # an agouti hair is grey at the root, tan along its middle and dark at the end
        root = mix(ground * 0.55 + 0.02, STRIPE[None], dark * 0.8)
        middle = mix(ground, STRIPE[None], dark)
        tip = mix(
            ground * 0.8, STRIPE[None], np.maximum(dark, 0.9 * (rng.random(n) < 0.36))
        )
        white = WHITE[None] * rng.uniform(0.9, 1.04, n)[:, None]
        white = mix(
            white,
            CREAM[None],
            (0.25 + 0.6 * ramp(-0.05, 0.4, cloud(p, 0.03, 11))) * (at["head"] < 0.5),
        )
        keep = (tabby > rng.uniform(0.25, 0.75, n)).astype(float)
        # dark lids that run on toward the nose, then a pale ring
        liner = np.maximum(
            ramp(0.0020, 0.0010, at["eye"]), ramp(0.0052, 0.0028, at["tear"])
        )
        keep = np.maximum(keep, liner > rng.random(n))
        pale = (
            ramp(0.0028, 0.0036, at["eye"])
            * ramp(0.0070, 0.0052, at["eye"])
            * tabby
            * 0.4
        )
        root, middle, tip = (
            mix(mix(c, CREAM[None], pale), STRIPE[None], liner)
            for c in (root, middle, tip)
        )
        out = [
            mix(white * k, c, keep)
            for c, k in ((root, 0.82), (middle, 1.0), (tip, 1.03))
        ]
        ear = at["ear"] > 0.2
        back = ear & (at["inner"] < 0.5)
        rim = ramp(0.75, 1.0, at["ear"])
        for i, c in enumerate(out):
            c[back] = mix(
                TAN[None] * (0.7, 0.85, 0.85)[i],
                STRIPE[None],
                0.45 * rng.random(n) + 0.35 * rim,
            )[back]
            c[ear & (at["inner"] >= 0.5)] = mix(
                CREAM[None] * 1.05, TAN[None], 0.7 * rim
            )[ear & (at["inner"] >= 0.5)]
        skin = mix(
            np.tile(srgb(226, 204, 184), (n, 1)), srgb(92, 78, 66)[None], tabby * 0.8
        )
        skin = np.where((ear & (at["inner"] >= 0.5))[:, None], PINK, skin)
        skin = np.where(
            (at["pad"] > 0.5)[:, None],
            np.where((cloud(p, 0.012, 21) > 0.28)[:, None], srgb(70, 50, 50), ROSE),
            skin,
        )
        skin = np.where((at["nose"] > 0.5)[:, None], ROSE, skin)
        skin = np.where((at["eye"] < 0.0010)[:, None], INK, skin)
        return (*out, skin)

    def saddle(self, x, y, z, side, rag, at):
        """Tabby from the middle of his back to his tail and down behind the thighs; shoulders, chest, belly and legs white."""
        r = rag * 0.026 + 0.034 * cloud(np.stack([x, y, z], 1), 0.045, 31)
        back = ramp(0.096, 0.084, y - 0.25 * (0.235 - z) + r)
        # his two sides differ: the left is tabby down over the haunch, the right breaks into lobes over a white hip
        left = np.interp(
            y,
            [-0.215, -0.192, -0.135, -0.085, -0.01, 0.015, 0.04, 0.10],
            [0.03, 0.165, 0.196, 0.168, 0.150, 0.172, 0.152, 0.165],
        )
        right = np.interp(
            y,
            [-0.215, -0.192, -0.150, -0.100, -0.075, -0.02, 0.005, 0.03, 0.06, 0.10],
            [0.06, 0.205, 0.232, 0.205, 0.158, 0.165, 0.212, 0.178, 0.172, 0.190],
        )
        low = np.where(x < 0, left, right)
        saddle = back * ramp(low - 0.004, low + 0.004, z + r)
        nape = ramp(0.036, 0.026, side + r) * ramp(0.128, 0.142, y + r) * (z > 0.2)
        cuff = (
            ramp(0.35, 0.75, at["arm"])
            * ramp(0.046, 0.051, z + 0.3 * r)
            * ramp(0.080, 0.074, z + 0.3 * r)
            * ramp(-0.024, -0.031, x + 0.3 * r)
            * ramp(0.004, -0.002, y - 0.105 + r)
        )
        legs = np.maximum(
            np.maximum(at["shin"], at["foot"]), np.maximum(at["arm"], at["hand"])
        )
        return np.maximum(
            np.maximum(saddle, nape)
            * np.where((y < -0.2) & (z > 0.115), 1, legs < 0.55),
            cuff,
        )

    def mask(self, p, rag):
        """The tabby cap: how much of it is here, its dark lines, and the white blaze up the middle of his face."""
        eye = np.array([0, 0.217, 0.220])
        fore = unit((0, 1, -0.45))
        crown = np.array([0, -fore[2], fore[1]])
        d = (p - eye) / 0.034
        side, h, front = np.abs(d[:, 0]), d @ crown, d @ fore
        r = 0.07 * rag
        wide = np.interp(
            h,
            [-0.9, -0.42, -0.12, 0.1, 0.35, 0.6, 0.75],
            [2, 1.1, 0.28, 0.17, 0.20, 0.08, 0.0],
        )
        cap = ramp(-0.03, 0.05, side - wide + r * ramp(-0.4, 0.4, h))
        cap *= ramp(
            -0.62, -0.46, h + 0.32 * (side - 0.6) + r
        )  # white below the cheekbone
        cap *= np.where(
            front < -0.75, ramp(-0.05, 0.15, h + r), 1
        )  # and behind the jaw
        lines = np.zeros(len(p))
        for at, width, a, b in (
            (0.10, 0.06, 0.62, 2.5),
            (0.30, 0.055, 0.45, 2.5),
            (0.52, 0.065, 0.36, 2.5),
            (0.78, 0.06, 0.34, 2.0),
        ):
            lines = np.maximum(
                lines,
                ramp(width * 1.9, width * 0.7, np.abs(side - at + 0.5 * r))
                * ramp(a, a + 0.12, h)
                * (h < b),
            )
        stroke = ramp(
            0.085, 0.03, np.abs(h - 0.13 - 0.10 * (side - 0.8) + 0.4 * r)
        ) * ramp(0.68, 0.76, side)  # the line back from each eye
        cheek = (
            ramp(0.07, 0.02, np.abs(h + 0.22 - 0.05 * (side - 0.8) + 0.5 * r))
            * ramp(0.75, 0.85, side)
            * 0.8
        )
        lines = np.maximum(np.maximum(lines, stroke), cheek)
        ring = np.hypot((side - 0.5) / 1.25, h * 1.1)
        lines = np.where(ring < 0.40, lines * 0.2, lines)
        return cap, lines, 1 - cap

    def length(self, p, at):
        """Metres of guard hair. Bare where zero."""
        _x, y, z = p.T
        len(p)
        under = ramp(0.17, 0.13, z) * (at["head"] < 0.4)
        l = 0.026 + 0.008 * under
        l = np.where(at["thigh"] > 0.4, 0.026, l) - 0.006 * ramp(0.02, -0.02, y) * ramp(
            0.19, 0.21, z
        )
        l = l * (1 - at["arm"] * 0.55 - at["shin"] * 0.5) * (1 - 0.25 * at["upper"])
        l = l * (1 - 0.68 * np.clip(at["hand"] + at["foot"], 0, 1))
        l = l * (1 - 0.35 * at["toe"])
        l = np.where(at["tail"] > 0.5, 0.029 * (1 - 0.15 * at["along"]), l)
        d = at["muzzle"]
        face = np.interp(
            d,
            [0, 0.008, 0.02, 0.035, 0.05, 0.07],
            [0.0018, 0.0030, 0.0042, 0.006, 0.009, 0.014],
        )
        l = np.where(at["head"] > 0.5, face, l)
        l = np.where(
            at["ear"] > 0.12,
            np.where(
                at["inner"] > 0.5, 0.016 * ramp(0.8, 0.2, at["ear"]) + 0.003, 0.0035
            ),
            l,
        )
        l = np.where(
            at["eye"] < 0.0012, 0, np.where(at["eye"] < 0.004, np.minimum(l, 0.003), l)
        )
        return np.where((at["pad"] > 0.5) | (at["nose"] > 0.5), 0, l)

    def thickness(self, p, at):
        """Share of full density."""
        return np.where(
            (at["ear"] > 0.2) & (at["inner"] > 0.5),
            0.55 * ramp(0.75, 0.3, at["ear"]) + 0.1,
            1.0,
        )

    lift = 34
    clump = 0.42


# ---- Chance: black, ticked with silver, brown legs, white feet, chest and tail tip ----

BLACK, SILVER, BROWN, SNOW = (
    srgb(11, 10, 9),
    srgb(186, 174, 156),
    srgb(36, 28, 23),
    srgb(236, 230, 220),
)
BROW = np.array([0.031, 0.369, 0.604])  # the dark tuft over each eye


def tuft(p):
    """How far a point is from the middle of the dark brow over his eye, 1 at its edge. Each runs from high beside his forehead down to the outer corner, which is what makes him look worried."""
    d = p - BROW
    along = unit((0.80, -0.15, -0.58))
    a = d @ along
    return np.hypot(a / 0.0205, np.linalg.norm(d - np.outer(a, along), axis=1) / 0.0115)


def standing(p):
    """Points on his grown head as the sculpt has them, both sides folded onto the left."""
    joint, k = HEADS["chance"][:2]
    return joint + (np.abs(p * [1, 0, 0]) + p * [0, 1, 1] - joint) / k


def at_corner(p):
    return np.clip(sculpt.bare(standing(p)), 0, 1)


class Chance:
    undercoat = srgb(40, 36, 34)

    def color(self, p, at, rng):
        x, y, z = p.T
        n = len(p)
        *_, by, bz = unstretched(p).T
        rag = (
            0.6 * cloud(p, 0.03, 1)
            + 0.45 * cloud(p, 0.012, 2)
            + 0.12 * rng.standard_normal(n)
        )
        # silver hairs grow in patches among the black
        patch = (
            cloud(p, 0.075, 3) + 0.7 * cloud(p, 0.028, 4) + 0.35 * cloud(p, 0.012, 5)
        )
        chance = np.clip(0.25 + 1.05 * patch, 0.05, 0.55)
        head = at["head"] > 0.5
        # and in smaller, sharper ones on his face
        fleck = 0.5 * patch + cloud(p, 0.017, 6) + 0.6 * cloud(p, 0.008, 7)
        chance = np.where(head, np.clip(0.76 + 1.20 * fleck, 0.10, 0.90), chance)
        # black round the eyes, a spot over each, and some down the middle of his forehead
        side = np.stack([np.abs(x), y, z], 1)
        spot = tuft(side)
        mask = np.maximum(
            ramp(0.008, 0.003, at["eye"] + 0.004 * rag),
            ramp(1.15, 0.90, spot + 0.30 * rag),
        )
        mask = np.maximum(
            mask, 0.55 * ramp(0.012, 0.004, np.abs(x) + 0.010 * rag) * (z > 0.57)
        )
        chance = np.where(head, chance * (1 - 0.97 * mask), chance)
        muzzle = ramp(0.40, 0.45, y) * head
        lips = ramp(0.530, 0.514, z + 0.010 * rag) * ramp(0.428, 0.458, y) * head
        chance = np.maximum(chance, 0.95 * lips)
        flews = ramp(0.556, 0.536, z + 0.012 * rag) * ramp(0.34, 0.39, y) * head
        chance = np.maximum(chance, 0.72 * flews)
        patch_ear = ramp(-0.05, 0.25, cloud(p, 0.022, 14) + 0.5 * cloud(p, 0.009, 15))
        chance = np.where(at["ear"] > 0.28, 0.04 + 0.62 * patch_ear, chance)
        silver = rng.random(n) < chance
        tone = (rng.uniform(0.55, 1.15, n) + 0.1 * head)[:, None]
        coat = np.where(
            silver[:, None], SILVER * tone, BLACK * rng.uniform(0.8, 1.6, n)[:, None]
        )
        legs = np.clip(at["arm"] + at["hand"] + at["shin"] + at["foot"], 0, 1)
        brown = ramp(0.35, 0.75, legs + 0.3 * rag)
        brown = np.maximum(brown, 0.22 * muzzle)
        coat = mix(coat, BROWN[None] * rng.uniform(0.6, 1.5, n)[:, None], brown * 0.88)
        # white: front feet, freckled; the chest; the end of the tail; a patch under the belly
        sock = ramp(0.35, 0.6, at["hand"] + 0.35 * rag)
        freckle = ramp(0.02, 0.16, cloud(p, 0.011, 12) + 0.5 * cloud(p, 0.005, 13)) * (
            0.55 + 0.45 * at["toe"]
        )
        coat = mix(
            coat, (BLACK * 0.5)[None], ramp(0.0115, 0.0045, at["eye"] + 0.003 * rag)
        )
        white = sock * (1 - 0.92 * freckle)
        bib = (
            ramp(0.085, 0.055, np.abs(x) + 0.05 * rag)
            * ramp(0.18, 0.21, by)
            * ramp(0.42, 0.38, bz)
            * ramp(0.24, 0.27, bz)
            * (at["head"] < 0.3)
        )
        white = np.maximum(white, bib)
        white = np.maximum(white, ramp(0.72, 0.78, at["along"] + 0.05 * rag))
        groin = (
            ramp(0.05, 0.03, np.abs(x))
            * ramp(-0.10, -0.12, by)
            * ramp(-0.20, -0.17, by)
            * ramp(0.29, 0.27, bz)
        )
        white = np.maximum(white, 0.9 * groin)
        white = np.maximum(white, 0.70 * lips)
        coat = np.where(
            (white > rng.uniform(0.2, 0.8, n))[:, None],
            SNOW * rng.uniform(0.85, 1.03, n)[:, None],
            coat,
        )
        ear = at["ear"] > 0.28
        coat[ear & ~silver] = mix(BLACK[None], BROWN[None], 0.35 * rng.random(n))[
            ear & ~silver
        ]
        lining = ear & (at["inner"] > 0.5)
        coat[lining] = mix(BROWN[None] * 0.9, SILVER[None], 0.35 * rng.random(n))[
            lining
        ]
        root, tip = coat * 0.7, coat * 1.0
        root[silver] = coat[silver] * 0.5
        skin = np.tile(srgb(38, 33, 32), (n, 1))
        skin = mix(skin, srgb(214, 196, 184)[None], white)
        flap = ear & (at["inner"] > 0.6)
        skin = np.where(
            flap[:, None],
            mix(
                srgb(150, 112, 100)[None],
                srgb(80, 58, 50)[None],
                ramp(0.48, 0.66, at["ear"]),
            ),
            skin,
        )
        skin = mix(skin, srgb(15, 12, 12)[None], ramp(0.009, 0.004, at["eye"]))
        skin = np.where(
            ((at["nose"] > 0.5) | (at["pad"] > 0.5) | (at["eye"] < 0.0008))[:, None],
            srgb(24, 21, 22),
            skin,
        )
        # thin hair over darker, pinker skin from the inner corner of each eye
        skin = mix(
            skin,
            srgb(52, 38, 35)[None],
            0.8 * at_corner(p) * (at["eye"] > 0.0012),
        )
        # the dark of his nostrils and of the groove between them
        q = standing(p)
        deep = ramp(0.0008, -0.0004, sculpt.nostril(q))
        crease = ramp(0.0016, 0.0006, q[:, 0]) * (q[:, 2] < sculpt.NOSE[2])
        deep = np.maximum(deep, 0.8 * crease) * at["nose"]
        skin = mix(skin, srgb(3, 3, 3)[None], deep)
        return root, coat, tip, skin

    def length(self, p, at):
        _x, y, _z = unstretched(p).T
        l = 0.0165 + 0.0085 * ramp(0.4, 0.8, at["thigh"])
        l = np.where((y > 0.12) & (at["head"] < 0.5), 0.025, l)
        l = (
            l
            * (1 - 0.45 * at["arm"] - 0.45 * at["shin"])
            * (1 - 0.65 * np.clip(at["hand"] + at["foot"], 0, 1))
            * (1 - 0.4 * at["toe"])
        )
        l = np.where(at["tail"] > 0.5, 0.030 + 0.016 * ramp(0.3, 0.7, at["along"]), l)
        d = at["muzzle"]
        l = np.where(
            at["head"] > 0.5,
            np.interp(
                d,
                [0.015, 0.04, 0.1, 0.16, 0.22],
                [0.003, 0.0045, 0.0055, 0.0075, 0.015],
            )
            + 0.0045 * ramp(1.1, 0.6, tuft(np.abs(p * [1, 0, 0]) + p * [0, 1, 1])),
            l,
        )
        l = np.where(at["ear"] > 0.1, np.where(at["inner"] > 0.5, 0.008, 0.009), l)
        l = l * (1 - 0.65 * ramp(0.0100, 0.0040, at["eye"])) * (1 - 0.6 * at_corner(p))
        l = np.where(at["eye"] < 0.0036, 0, l)
        return np.where((at["pad"] > 0.5) | (at["nose"] > 0.5), 0, l)

    def thickness(self, p, at):
        return np.where(
            (at["ear"] > 0.28) & (at["inner"] > 0.5),
            0.12 + 0.88 * ramp(0.50, 0.72, at["ear"] + 0.05 * cloud(p, 0.012, 16)),
            1.0,
        ) * (1 + 1.6 * (at["tail"] > 0.5))

    lift = 15
    clump = 0.30


COATS = {"mochi": Mochi(), "chance": Chance()}
