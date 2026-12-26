"""Mochi's amber-green eyes and Chance's brown ones, painted on the modeled eyeballs. The third number is how wide the pupil is, degrees from its middle."""

import numpy as np
from coat import mix, srgb
from shape import ramp, unit

LOOK = {
    "mochi": (srgb(204, 196, 132), srgb(150, 146, 84), 24),
    "chance": (srgb(92, 54, 26), srgb(40, 22, 12), 32),
}


def iris(animal, side, gaze=None):
    v = animal.eyes[side][0]
    middle = v.mean(0)
    s = -1 if side == "L" else 1
    fore = unit(
        gaze
        if gaze is not None
        else ((0.34 * s, 1, -0.50) if animal.who == "mochi" else (0.45 * s, 1, 0.08))
    )
    d = v - middle
    d /= np.linalg.norm(d, axis=1)[:, None]
    away = np.degrees(np.arccos(np.clip(d @ fore, -1, 1)))
    pale, deep, pupil = LOOK[animal.who]
    c = mix(np.tile(pale, (len(v), 1)), deep[None], ramp(20, 50, away))
    c = mix(c, srgb(12, 10, 10)[None], ramp(pupil + 1.5, pupil - 1.5, away))
    c = mix(c, srgb(14, 11, 11)[None], ramp(56, 62, away))
    return c
