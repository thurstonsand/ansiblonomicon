"""One corneal surface for Blender and the page, with loops following the pupil and iris."""

import numpy as np
import sculpt
from coat import mix, srgb
from shape import ramp, unit


def eye(who, side, eyes, rotation, look, across=80):
    """Aim from each eye at one point in front of the bridge of the nose."""
    ball = eyes[side][0]
    middle = ball.mean(0)
    cat = who == "mochi"
    sign = -1 if side == "L" else 1
    yaw, pitch = np.radians(look.get("gaze", (0, -15 if cat else 16)))
    aim = np.array(
        [-np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), np.sin(pitch)]
    )
    bridge = np.mean([v.mean(0) for v, _ in eyes.values()], axis=0)
    aim = unit(aim * 0.75 + rotation.T @ (bridge - middle))
    socket = unit([0.42 * sign, 1, -0.42] if cat else sculpt.GAZE * [sign, 1, 1])
    # The iris is drawn on the cornea. Its apparent center sits between the visual axis and the opening.
    fore = unit(aim + socket * (0.85 if cat else 1.05))
    u = unit(np.cross(fore, [0, 0, 1]))
    w = np.cross(u, fore)
    q = np.arange(across) * (2 * np.pi / across)
    spoke = np.outer(np.cos(q), u) + np.outer(np.sin(q), w)
    # Trace the pupil in projection. Its vertical diameter changes little in a cat.
    pupil = np.arcsin(
        1
        / np.hypot(
            np.cos(q) / (0.32 if cat else 0.42), np.sin(q) / (0.47 if cat else 0.42)
        )
    )
    iris = np.radians(63 if cat else 50)
    steps = 10 if across > 16 else 2
    edge = np.linspace(pupil + 0.019, np.full(across, iris - 0.09), steps)
    outer = np.linspace(iris + 0.05, np.radians(110), steps)
    t = np.vstack(
        [
            pupil * 0.52,
            pupil - 0.019,
            edge,
            np.full(across, iris),
            np.broadcast_to(outer[:, None], (steps, across)),
        ]
    )
    dirs = np.cos(t[..., None]) * fore + np.sin(t[..., None]) * spoke
    dirs = np.vstack([fore, dirs.reshape(-1, 3)])

    pale, deep = (
        (srgb(211, 183, 119), srgb(137, 132, 79))
        if cat
        else (srgb(119, 76, 42), srgb(61, 37, 22))
    )
    dark = srgb(9, 7, 7)
    color = np.empty((*t.shape, 3))
    color[:2] = color[steps + 2] = dark
    fibers = np.random.default_rng(2 + sign).uniform(0.72, 1.2, across)
    for i, a in enumerate(np.linspace(0, 1, steps)):
        color[2 + i] = (pale * (1 - a) + deep * a) * fibers[:, None]
    white = mix(
        np.tile(srgb(166, 137, 118), (across, 1)),
        srgb(130, 69, 62)[None],
        ramp(0.4, 0.9, -sign * np.cos(q)),
    )
    color[steps + 3 :] = dark if cat else white * ramp(1.95, iris, outer)[:, None, None]
    c = np.vstack([dark, color.reshape(-1, 3)])
    # Shade under the upper lid in socket space, independent of where he looks.
    high = np.cross(unit(np.cross(socket, [0, 0, 1])), socket)
    c *= (1 - 0.73 * ramp(0.05, 0.59, dirs @ high))[:, None]

    radius = np.linalg.norm(ball - middle, axis=1).mean()
    n = dirs @ rotation.T
    p = middle + radius * n
    # Close the hollow head behind the corners of the lids.
    back = np.vstack([-0.36 * socket, 1.4 * spoke - 0.36 * socket]) @ rotation.T
    k = len(p)
    p = np.vstack([p, middle + radius * back])
    n = np.vstack([n, np.tile(rotation @ socket, (len(back), 1))])
    c = np.vstack([c, np.tile(dark, (len(back), 1))])
    i = np.arange(across) + 1
    j = i % across + 1
    fan = np.column_stack([np.zeros_like(i), j, i])
    a = np.arange(len(t) - 1)[:, None] * across
    x, y = (a + i).ravel(), (a + j).ravel()
    faces = np.vstack(
        [
            fan,
            np.column_stack([x, y + across, x + across]),
            np.column_stack([x, y, y + across]),
            fan + k,
        ]
    )
    return p, faces, n, c
