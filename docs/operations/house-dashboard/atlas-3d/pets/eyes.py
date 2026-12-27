"""Mochi's amber-green eyes and Chance's near-black ones, painted on the modeled eyeballs."""

from dataclasses import dataclass

import numpy as np
import sculpt
from coat import mix, srgb
from shape import ramp, unit


@dataclass
class Look:
    pale: np.ndarray
    deep: np.ndarray
    white: np.ndarray  # what shows past the iris
    corner: np.ndarray  # and in the corner by his nose
    pupil: float  # degrees from the middle of the eye
    iris: float
    gaze: np.ndarray  # which way his left eye points, on the standing animal


LOOK = {
    "mochi": Look(
        srgb(204, 196, 132),
        srgb(150, 146, 84),
        srgb(14, 11, 11),
        srgb(14, 11, 11),
        24,
        59,
        np.array([0.34, 1, -0.50]),
    ),
    # a little forward of where his lids open, so a crescent of white shows at the outer corner
    "chance": Look(
        srgb(46, 29, 18),
        srgb(20, 13, 10),
        srgb(176, 142, 128),
        srgb(150, 84, 76),
        21,
        47,
        sculpt.GAZE * [0.72, 1, 0.45],
    ),
}


def gaze(who, side):
    return unit(LOOK[who].gaze * [-1 if side == "L" else 1, 1, 1])


def iris(who, side, directions):
    """The color of the eye in each unit direction from its middle."""
    look = LOOK[who]
    away = np.degrees(np.arccos(np.clip(directions @ gaze(who, side), -1, 1)))
    c = mix(
        np.tile(look.pale, (len(away), 1)),
        look.deep[None],
        ramp(look.pupil, look.iris - 8, away),
    )
    c = mix(c, srgb(12, 10, 10)[None], ramp(look.pupil + 1.5, look.pupil - 1.5, away))
    c = mix(c, srgb(9, 7, 7)[None], ramp(look.iris - 7, look.iris - 2, away))
    inward = unit(np.cross([0, 0, -1 if side == "L" else 1], gaze(who, side)))
    white = mix(
        np.tile(look.white, (len(away), 1)),
        look.corner[None],
        ramp(0.55, 0.75, directions @ inward),
    )
    return mix(
        c,
        white * (1 - 0.6 * ramp(look.iris + 8, look.iris + 45, away))[:, None],
        ramp(look.iris, look.iris + 3, away),
    )


def painted(animal, side):
    """The color of each vertex of the modeled eyeball."""
    v = animal.eyes[side][0]
    d = v - v.mean(0)
    return iris(animal.who, side, d / np.linalg.norm(d, axis=1)[:, None])
