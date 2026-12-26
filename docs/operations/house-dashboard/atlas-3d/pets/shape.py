"""Turns the generic cat and dog skins into Mochi and Chance, in the standing pose. Metres, as in anatomy.py."""

import numpy as np
import scipy.sparse as sp
import sculpt

unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
ramp = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def about(axis, angle):
    """Rotation matrices about one axis for an array of angles, radians."""
    k = np.array(
        [[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]]
    )
    a = np.asarray(angle)[..., None, None]
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def swell(v, center, radius, scale, power=2):
    """Grows or shrinks the skin around a point, fading out over `radius`. `scale` is per axis."""
    d = v - center
    w = np.exp(-((np.linalg.norm(d / radius, axis=1)) ** power))[:, None]
    return v + d * (np.asarray(scale) - 1) * w


def shift(v, center, radius, by):
    d = np.linalg.norm((v - center) / radius, axis=1)
    return v + np.exp(-(d**2))[:, None] * np.asarray(by)


def enlarged(v, joint, k, front, depth):
    """A bigger head, growing in over the neck."""
    w = ramp(front - depth, front + depth, v @ unit((0, 1, 0.55)))[:, None]
    return v + (v - joint) * (k - 1) * w


# (joint, size, where along the neck it starts, over what length)
HEADS = {
    "mochi": (np.array([0, 0.173, 0.244]), 0.97, 0.255, 0.02),
    "chance": (np.array([0, 0.251, 0.582]), 1.13, 0.50, 0.05),
}


def both(v, move, center, *args):
    """The same change on each side of the face; `by` vectors mirror with it."""
    out = v.copy()
    for s in (-1, 1):
        m = np.array([s, 1, 1])
        side = v[:, 0] * s > -0.004
        near = move(v * m, np.asarray(center, float), *args) * m
        fade = ramp(-0.004, 0.004, v[:, 0] * s)[:, None]
        out = np.where(side[:, None], out + (near - v) * fade, out)
    return out


def settle(v, f, amount, rounds):
    """Smooths hard enough to close folds and tears."""
    i, j = f.ravel(), np.roll(f, 1, 1).ravel()
    a = sp.coo_matrix(
        (np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), (len(v),) * 2
    ).tocsr()
    a = sp.diags(1 / np.maximum(np.asarray(a.sum(1)).ravel(), 1)) @ a
    w = np.asarray(amount)[:, None]
    for _ in range(rounds):
        v = v + w * 0.7 * (a @ v - v)
    return v


class Ear:
    """An ear pinna, picked out of the skin, that can be resized, turned on its root and folded along its length."""

    def __init__(self, v, base, tip, side, reach, f):
        m = np.array([side, 1, 1])
        self.base, tip = np.array(base) * m, np.array(tip) * m
        self.side, self.long = side, np.linalg.norm(tip - self.base)
        self.up = unit(tip - self.base)
        self.h = (v - self.base) @ self.up / self.long
        off = v - self.base - np.outer(self.h * self.long, self.up)
        near = (np.linalg.norm(off, axis=1) < reach) & (v[:, 0] * side > 0.003)
        # only what is joined to the tip, so the skull behind it stays put
        want = near & (self.h > 0.02)
        have = want & (self.h > 0.9)
        for _ in range(200):
            grown = have.copy()
            hit = have[f].any(1)
            grown[f[hit].ravel()] = True
            grown &= want
            if grown.sum() == have.sum():
                break
            have = grown
        self.w = have * ramp(0.0, 0.3, self.h)

    def shaped(
        self,
        v,
        long=1.0,
        wide=1.0,
        twist=0,
        back=0,
        fold=0,
        start=0.15,
        end=0.5,
        curl=0,
    ):
        """twist turns the opening outward, back lays the ear back, fold drops it outward past `start` of its length; degrees."""
        s, up = self.side, self.up
        front = unit(np.array([0, 1, 0]) - up * up[1])
        out = unit(np.cross(front, up)) * (1 if np.cross(front, up)[0] * s > 0 else -1)
        h = np.clip(self.h, 0, None)
        off = v - self.base - np.outer(self.h * self.long, up)
        width = 1 + (wide - 1) * ramp(0.05, 0.4, h)
        off = off * width[:, None]
        off = np.einsum(
            "nij,nj->ni", about(up, np.radians(twist) * s * -1 * ramp(0, 0.35, h)), off
        )
        # the ear's middle line, bent a little at each step
        steps = np.linspace(0, 1.3, 66)
        fold_axis = unit(np.cross(up, out))
        lay_axis = unit(np.cross(up, -front))
        angle = np.radians(fold) * ramp(start, end, steps) + np.radians(curl) * ramp(
            0.5, 1.0, steps
        )
        lay = np.radians(back) * ramp(0, 0.3, steps)
        turn = about(lay_axis, lay) @ about(fold_axis, angle)
        way = turn @ up * (steps[1] * self.long * long)
        line = self.base + np.vstack(
            [np.zeros(3), np.cumsum((way[1:] + way[:-1]) / 2, 0)]
        )
        i = np.clip(np.searchsorted(steps, h) - 1, 0, 64)
        t = ((h - steps[i]) / steps[1])[:, None]
        mid = line[i] * (1 - t) + line[i + 1] * t
        bent = turn[i] * (1 - t[..., None]) + turn[i + 1] * t[..., None]
        new = mid + np.einsum("nij,nj->ni", bent, off)
        w = self.w[:, None]
        return v * (1 - w) + new * w


def shut(v, eye, radius, amount, gaze, crown):
    """Brings the lids together over the eyeball: the upper comes most of the way, the lower rises to meet it."""
    gaze, across = unit(gaze), unit(np.cross(gaze, crown))
    high = np.cross(across, gaze)
    d = v - eye
    a, b, c = d @ across, d @ high, d @ gaze
    r = np.hypot(a / (radius * 1.5), b / (radius * 1.25))
    near = (
        np.exp(-((np.clip(r - 0.35, 0, None) * 1.8) ** 2))
        * (c > -radius * 0.7)
        * amount
    )
    meet = -0.30 * radius * (1 - (a / (radius * 1.3)) ** 2).clip(0, 1)
    lid = np.where(
        b > meet,
        meet + (b - meet) * (1 - near * 0.93),
        meet + (b - meet) * (1 - near * 0.93),
    )
    dome = np.sqrt(
        np.clip(
            (radius * 1.1) ** 2
            - np.clip(a, -radius, radius) ** 2
            - np.clip(lid, -radius, radius) ** 2,
            0,
            None,
        )
    )
    out = np.maximum(c, np.where(near > 0.3, dome, -1))
    return (
        eye
        + np.outer(a, across)
        + np.outer(lid, high)
        + np.outer(c + (out - c) * np.clip(near * 1.6, 0, 1), gaze)
    )


# what each animal's ears do unless a pose says otherwise, and how far its eyes are shut
MOCHI = {"ear_L": {}, "ear_R": {}, "eyes": 0.0}
CHANCE = {"flip_L": 0.0, "flip_R": 0.0, "eyes": 0.2}


def mochi(v, f, eyes, pose):
    eyes = {s: e.mean(0) for s, e in eyes.items()}
    look = {**MOCHI, **pose}
    e = eyes["R"]
    ears = {
        s: Ear(
            v,
            (0.030, 0.186, 0.243),
            (0.0545, 0.232, 0.2855),
            -1 if s == "L" else 1,
            0.034,
            f,
        )
        for s in "LR"
    }
    for s in "LR":
        v = ears[s].shaped(v, **{"long": 0.78, "wide": 0.90, **look[f"ear_{s}"]})
    v = both(v, swell, e, 0.0125, (0.80, 0.92, 0.80), 3)
    v = both(
        v, shift, e + [0, 0.002, 0.012], 0.010, (0, -0.001, 0.0025)
    )  # and no frown over them
    v = both(
        v, swell, (0.0080, 0.2245, 0.2010), 0.014, (1.38, 1.12, 1.25)
    )  # whisker pads
    v = swell(v, np.array([0, 0.222, 0.192]), 0.012, (1.35, 1.15, 1.25))  # chin
    v = v + np.outer(
        np.exp(-((np.linalg.norm(v - [0, 0.236, 0.203], axis=1) / 0.017) ** 2)),
        (0, 0.0045, -0.0015),
    )  # a longer nose
    v = both(
        v, shift, (0.028, 0.196, 0.205), 0.022, (0.0065, 0, -0.002)
    )  # a grown tom's cheeks
    v = both(v, shift, (0.024, 0.140, 0.205), 0.030, (0.005, 0, 0))  # and neck
    v[:, 0] *= 1 + 0.12 * np.exp(-(((v[:, 1] + 0.04) / 0.09) ** 2)) * ramp(
        0.12, 0.15, v[:, 2]
    )
    v[:, 2] -= (
        0.010
        * np.exp(-(((v[:, 1] + 0.07) / 0.06) ** 2))
        * ramp(0.20, 0.16, v[:, 2])
        * ramp(0.05, 0.03, np.abs(v[:, 0]))
        * ramp(0.12, 0.14, v[:, 2])
    )  # his belly pouch
    for s in "LR":
        if look["eyes"]:
            v = shut(
                v,
                eyes[s],
                0.0098,
                look["eyes"],
                (0.35 * (-1 if s == "L" else 1), 1, -0.1),
                (0, 0.2, 1),
            )
    return v


def chance(v, f, eyes, pose):
    """sculpt.py made him; what is left to do here is what he can move, his ears and lids."""
    look = {**CHANCE, **pose}
    n = 2 * sculpt.LONG * sculpt.WIDE
    for s, at in (("L", len(v) - 2 * n), ("R", len(v) - n)):
        side = -1 if s == "L" else 1
        v[at : at + n] = sculpt.ear(side, look[f"flip_{s}"])[0]
        if look["eyes"]:
            v[: -2 * n] = shut(
                v[: -2 * n],
                eyes[s].mean(0),
                sculpt.EYE_SIZE,
                look["eyes"],
                (0.52 * side, 1, 0.12),
                (0, -0.2, 1),
            )
    return v


SHAPES = {"mochi": mochi, "chance": chance}


def shaped(who, v, f, eyes, look):
    """The skin with this animal's build, and its eyeballs where that puts them; shut eyes draw back under the lids."""
    v = enlarged(SHAPES[who](v, f, eyes, look), *HEADS[who])
    joint, k, *_ = HEADS[who]
    back = (
        np.array([0, -1, 0])
        * {"mochi": 0.0015, "chance": 0.0035}[who]
        * look.get("eyes", 0)
    )
    return v, {s: joint + (e - joint) * k + back for s, e in eyes.items()}
