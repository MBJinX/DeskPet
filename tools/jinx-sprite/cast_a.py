"""The laughing ball "A": drops in when the tagline is clicked. A1, A2 and A3 each get a
shaking-with-laughter loop; the page script moves and rolls the ball."""
import math
from rig import load, stretch, widen

N = 16
FPS = 24


def laughing(name):
    pose = load(name)
    ys = [y for _, y in pose]
    xs = [x for x, _ in pose]
    top, bottom, left, right = min(ys), max(ys), min(xs), max(xs)
    frames = []
    for i in range(N):
        angle = math.tau*i/N
        tall = round(2.2*math.sin(angle)+.8*math.sin(2*angle))
        frames.append(widen(stretch(pose, top, bottom, tall), left, right, -tall))
    return frames


def landing(name):
    pose = load(name)
    ys = [y for _, y in pose]
    xs = [x for x, _ in pose]
    top, bottom, left, right = min(ys), max(ys), min(xs), max(xs)
    return [widen(stretch(pose, top, bottom, tall), left, right, -tall * 2 // 3)
            for tall in (-6,-10,-12,-11,-8,-4,-1,2,3,2,1,0)]


def character():
    return {
        'fps': FPS,
        'loop_frames': N,
        'scale': 1,
        'seat': 76,
        'center': 40,
        'faces': {'open': laughing('A1')},
        'actions': {
            'giggle': {'frames': laughing('A2'), 'when': 'ball', 'loop': True},
            'tears': {'frames': laughing('A3'), 'when': 'ball', 'loop': True},
            'land': {'frames': landing('A1'), 'when': 'land'},
            'land1': {'frames': landing('A2'), 'when': 'land'},
            'land2': {'frames': landing('A3'), 'when': 'land'},
        },
    }
