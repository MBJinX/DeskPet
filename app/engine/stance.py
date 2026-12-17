"""Register the upright costume to the floor rig while the joints flex."""
from functools import lru_cache

import numpy as np
from PIL import Image

# Fraction of the bend at which each part turns to its folded profile.
# Order matches seated.anchors. The free heel leads the supporting foot.
TURN = np.array([
    .046, .139, .082,  # left shoulder, elbow, wrist
    .126, .044, .165,  # right shoulder, elbow, wrist
    .131, .110, .018,  # left hip, knee, ankle
    .040, .159, .092,  # right hip, knee, ankle
    .061, .108,        # chest, belt
])
END = TURN.max()
LEFT_ANKLE = 8
LEFT, TOP, RIGHT, BOTTOM = 43, 76, 119, 156


@lru_cache(None)
def bindings(rest):
    """Bind once per starting pose. Neighbouring joints share the folds."""
    y, x = np.mgrid[TOP:BOTTOM, LEFT:RIGHT]
    joints = np.asarray(rest)
    d = (x[..., None] - joints[:, 0])**2 + (y[..., None] - joints[:, 1])**2
    weights = (d + 12.)**-2
    weights /= weights.sum(axis=-1, keepdims=True)
    turn = .5 * TURN[d.argmin(axis=2)] + .5 * (weights * TURN).sum(-1)

    # The lifted sole must stay with its ankle when it passes the other shin.
    toe = (y >= rest[LEFT_ANKLE][1] + 3) & (x < 80)
    turn[toe] = TURN[LEFT_ANKLE]
    weights[toe] = 0.
    weights[..., LEFT_ANKLE][toe] = 1.
    return y, x, weights, turn


def fit(pic, upright, rest, joints, bend, back, hair):
    y, x, weights, turn = bindings(rest)
    # Inverse sample the standing trim on the current skeleton. Each pixel
    # comes from a single drawing, with its palette and opaque ink intact.
    delta = np.asarray(joints) - np.asarray(rest)
    dx, dy = np.rint(np.einsum('yxb,bc->cyx', weights, delta)).astype(int)
    sx, sy = x - dx, y - dy
    inside = (sx >= LEFT) & (sx < RIGHT) & (sy >= TOP) & (sy < BOTTOM)
    iy = (sy - TOP).clip(0, turn.shape[0] - 1)
    ix = (sx - LEFT).clip(0, turn.shape[1] - 1)
    use = inside & (bend < turn[iy, ix])
    dest = y[use], x[use]
    src = sy[use], sx[use]

    # The cuffs can uncover a braid. Show its current position behind the arm.
    texture = np.asarray(upright)[src]
    behind = (texture[:, 3] == 0) | np.all(texture == np.asarray(hair)[src], axis=-1)
    texture[behind] = np.asarray(back)[dest][behind]
    pixels = np.array(pic)
    pixels[dest] = texture
    return Image.fromarray(pixels)
