"""The mochi "B" Jinx: lies on the top edge of a card with her paws over it. Built from
B1 (idle and faces), B2 (sending a heart), B3 (asleep) and B4 (daydreaming)."""
import math

from rig import bridge, main_piece, ease, crop, cut, layers, letter_z, lift, load, move, paint, rgb, sway

N = 48
FPS = 24

SKIN = rgb('#ffe3d8')
LINE = rgb('#9d1247')
NAVY = rgb('#090d46')
CYAN = rgb('#78faff')

B1 = load('B1')

BRAID_L, _rest = cut(B1, lambda x, y: y >= 53 and x <= 18)
BRAID_R, _rest = cut(_rest, lambda x, y: y >= 52 and x >= 61)
PAW_L, _rest = cut(_rest, lambda x, y: y >= 51 and 27 <= x <= 37)
PAW_R, HEAD = cut(_rest, lambda x, y: y >= 51 and 45 <= x <= 56)

BRAID_ROWS = [(52, 58), (59, 65), (66, 79)]
BRAID_REACH = [0.7, 1.4, 2.2]
BRAID_LAG = [0.3, 0.8, 1.3]

# In the still her two eyes are different sizes and sit two rows apart. At the size she is
# shown that reads as a mistake, so both are redrawn here as the same oval on the same rows.
FILL = rgb('#ff5984')
EYE_TOP = 38
EYE_X = (32, 49)                      # left column of each eye
OLD_EYES = [(x, y) for y in range(37, 45) for x in range(32, 37)] \
    + [(x, y) for y in range(39, 46) for x in range(49, 54)]


def eye(head, x0, state):
    area = [(x0 + dx, EYE_TOP + dy) for dy in range(8) for dx in range(5)]
    rows = {
        'open': ['.mmm.', 'mqqqm', 'mqqqm', 'mqqqm', 'mqqqm', 'mqqqm', 'mqqqm', '.mmm.'],
        'half': ['.....', '.....', '.....', 'mmmmm', 'mqqqm', 'mqqqm', 'mqqqm', '.mmm.'],
        'closed': ['.....', '.....', '.....', '.....', '.....', 'm...m', '.mmm.', '.....'],
        'happy': ['.....', '.....', '.....', '.mmm.', 'm...m', '.....', '.....', '.....'],
    }[state]
    paint(head, area, SKIN)
    for dy, row in enumerate(rows):
        for dx, ink in enumerate(row):
            if ink != '.':
                head[(x0 + dx, EYE_TOP + dy)] = LINE if ink == 'm' else FILL
    if state == "open":
        paint(head, [(x0+1,39),(x0+2,39),(x0+1,40),(x0+3,43)],rgb("#fffafa"))
        paint(head, [(x0+2,44),(x0+1,44)],rgb("#ff96ad"))


FACES = ['open', 'half', 'closed', 'happy']


def face(name):
    head = dict(HEAD)
    paint(head, OLD_EYES, SKIN)
    for x0 in EYE_X:
        eye(head, x0, name)
    return head


SEAT = 58


def idle(frame, head, pat=0):
    angle = 2 * math.pi * frame / N
    breath = round(1.35*math.sin(angle))
    return layers(
        sway(BRAID_L, BRAID_ROWS, BRAID_REACH, BRAID_LAG, angle),
        sway(BRAID_R, BRAID_ROWS, BRAID_REACH, BRAID_LAG, angle - 0.6),
        lift(head, 20, breath),
        (PAW_L, 0, -max(0,pat)),
        (PAW_R, 0, min(0,pat)),
    )


REST = idle(0, face('open'))


def pat():
    """Drums her paws on the edge."""
    head = face('happy')
    return [REST]+[idle(f,head,round(3*math.sin((f-4)*math.pi/6)) if 4<f<40 else 0)
                   for f in range(1,N-1)]+[REST]


def act(pose_frames):
    """Crouch, spring into a borrowed pose, play it, and spring back."""
    glad = idle(1, face('happy'))
    return ([REST, glad, glad] + bridge(glad, pose_frames[0], SEAT) + pose_frames
            + bridge(pose_frames[-1], REST, SEAT) + [REST])


def heart():
    pose = load('B2')
    body, love = main_piece(pose)
    frames = []
    for i in range(32):
        t = i/31
        beat = math.sin(math.pi*t*3)
        x,y = round(3*math.sin(t*math.tau)), round(3-6*t-beat)
        pose = lift(body,28,round(beat))
        if 1 < i < 30:
            pose.update(move(love,x,y))
        if 7 <= i < 25:
            r = 1+round(2*abs(beat))
            paint(pose,[(23+u,8) for u in range(-r,r+1)]+[(23,8+u) for u in range(-r,r+1)],rgb('#ffaf27'))
        frames.append(pose)
    return act(frames)


def dream():
    pose = load('B4')
    return act([lift(pose, 18, round(1.5*math.sin(i*math.tau/32))) for i in range(32)])


def hide():
    """Her own: she sinks behind the edge until she is peeping over her paws, then comes back."""
    frames = [REST]
    depth = [round(6*ease(i/9)*ease((43-i)/10)) for i in range(44)]
    for i, down in enumerate(depth):
        look = 'closed' if 21 <= i < 23 else 'half' if 20 <= i < 24 else 'open'
        frames.append(layers(BRAID_L, BRAID_R, crop(move(face(look), 0, down), 57), PAW_L, PAW_R))
    return frames + [idle(0, face('happy')), REST]


def sleep():
    """A loop, not a one-off: she stays asleep until something wakes her."""
    pose = load('B3')
    frames = []
    for i in range(72):
        frame = lift(pose, 20, round(1.5*math.sin(i*math.tau/72)))
        t = (i * 2 // 3) % 24
        if 4 <= t < 16:
            letter_z(frame, 63, 14 - (t - 4) // 4, NAVY)
        if 10 <= t < 22:
            letter_z(frame, 69, 6 - (t - 10) // 4, NAVY, big=True)
        frames.append(frame)
    return frames


def character():
    return {
        'fps': FPS,
        'loop_frames': N,
        'scale': 1,
        'seat': 55,
        'center': 40,
        'hit': {'x': 8, 'y': 4, 'width': 64, 'height': 56},
        'faces': {name: [idle(f, face(name)) for f in range(N)] for name in FACES},
        'actions': {
            'pat': {'frames': pat(), 'when': 'ambient'},
            'heart': {'frames': heart(), 'when': 'hover'},
            'dream': {'frames': dream(), 'when': 'ambient'},
            'hide': {'frames': hide(), 'when': 'ambient'},
            'sleep': {'frames': sleep(), 'when': 'sleep', 'loop': True},
        },
    }
