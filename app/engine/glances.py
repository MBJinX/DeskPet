"""Short, directional reactions outside the selectable activity catalogue.

Each 8 × 4 sheet has two independent 16-cel takes. The first looks to the
viewer's left, the second to their right. The desktop and offline players
read one take in 1.4 seconds. Both begin and end on the exact resting pose.
"""
import json
from contextlib import nullcontext
from math import sin, pi
from pathlib import Path

from PIL import Image

import affection
import cards
import clove
import floorpack

# The irises move before the head. The shoulders follow two beats later.
# The little overshoot at the top settles into a held glance, then a blink.
LEAN = (0, 0, .13, .43, .79, 1, .95, .89, .87, .86, .81, .63, .39, .15, .03, 0)
LIFT = (0, 0, .40, 1.10, 1.66, 1.85, 1.47, 1.04, .87, .91, .75, .11, -.61, -.45, -.17, 0)
WARM = (0, 0, 0, 0, .06, .22, .33, .41, .46, .42, .33, .27, .19, .07, 0, 0)
SIZE = 160


def glance(look, pose, side, frame):
    u = frame / 15
    floor = pose in floorpack.POSES and look != 'chunky'
    yaw = -side * LEAN[frame]
    # The different rigs have different neutral pitches and shoulder widths.
    pitch = 1 + .67 * yaw if floor else (.97 if look == 'chunky' else .86) * yaw
    gaze = 'left' if side < 0 else 'right'
    if frame == 11:
        gaze = 'half'
    elif frame == 12:
        gaze = 'closed'
    elif frame > 12:
        gaze = 'open'
    guard = sin(pi * u)
    body = -.43 * LIFT[max(0, frame - 2)] * guard
    key = (pitch, -LIFT[frame], body, gaze, WARM[frame], False, (0, 0), guard)
    if look == 'chunky':
        picture = affection.small(pose, u, 'tilt', key)
    elif floor:
        picture = affection.sit(pose, u, 'tilt', key)
    elif look == 'clove':
        # A glance is quiet. Suppress the dust of the longer tilt action.
        return clove.paint(pose, 'tilt', u, key, 1)
    else:
        picture = affection.half(look, pose, u, 'tilt', key)
    return cards.clean_card(picture)


def sheet(look, pose, rest):
    dressed = pose in floorpack.POSES and look in floorpack.COLORS
    atlas = Image.new('RGBA', (8 * SIZE, 4 * SIZE))
    with floorpack.dressed(look) if dressed else nullcontext():
        for row, side in enumerate((-1, 1)):
            for i in range(16):
                cel = rest if i in (0, 15) else glance(look, pose, side, i)
                atlas.paste(cel, (i % 8 * SIZE, (2 * row + i // 8) * SIZE))
    return atlas


def export(root, looks):
    dest = root / 'glances'
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    for look, data in looks.items():
        for pose, clip in data['clips'].items():
            if clip['kind'] != 'pose':
                continue
            with Image.open(root / 'atlas' / clip['file']) as src:
                rest = src.crop((0, 0, SIZE, SIZE)).convert('RGBA')
            frames = sheet(look, pose, rest)
            frames.save(dest / f'{look}-{pose}.png')
            count += 1
    print('Generated', count, 'directional glance sheets.')


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    export(root, json.loads((root / 'atlas/index.json').read_text(encoding='utf8'))['skins'])
