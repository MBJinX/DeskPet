"""The chunky "E" Jinx: sits on the card edge with both boots out. Built from E1 (idle,
faces, and the clips that are only her: bouncing, dozing), E2 (peeking over the edge),
E3 (hugging the monkey), E4 (lying down) and G4 (minigun, standing). She gets from one pose to the
next by moving: a crouch and a spring, or ducking behind the edge and coming back up."""
import math

import rocket
from rig import bridge, cells, crop, cut, layers, letter_z, load, main_piece, move, paint, rgb, stretch, sway

N = 48
FPS = 24

K = rgb('#120e36')
SKIN = rgb('#ffcdb9')
WHITE = rgb('#ffffff')
PINK = rgb('#f02675')

E1 = load('E1')


def part_of(x, y):
    if y <= 47:
        return 'head'
    if (51 <= y <= 54 and x <= 28) or (55 <= y <= 64 and x <= 22) or (y >= 65 and x <= 25):
        return 'braid_l'
    if (51 <= y <= 54 and x >= 54) or (55 <= y <= 64 and x >= 59) or (y == 65 and x >= 60) \
            or (y >= 66 and x >= 55):
        return 'braid_r'
    if (y == 65 and 33 <= x <= 39) or (66 <= y <= 67 and 32 <= x <= 41) or (y >= 68 and 29 <= x <= 41):
        return 'boot_l'
    if (y == 65 and 44 <= x <= 49) or (66 <= y <= 67 and 42 <= x <= 50) or (y >= 68 and 42 <= x <= 53):
        return 'boot_r'
    return 'body'


PARTS = {}
for _pos, _colour in E1.items():
    PARTS.setdefault(part_of(*_pos), {})[_pos] = _colour

BRAID_ROWS = [(51, 54), (55, 62), (63, 65), (66, 79)]
BRAID_REACH = [0.6, 1.2, 1.8, 2.5]
BRAID_LAG = [0.3, 0.65, 1.0, 1.35]

# ---------------------------------------------------------------- faces
# Her head is tipped: the viewer's right eye sits four rows above the left.

EYE_L_AREA = [(x, y) for y in range(33, 42) for x in range(33, 40)]
EYE_R_AREA = [(x, y) for y in range(28, 39) for x in range(45, 53)]
EYE_INK = {K, WHITE, PINK}
EYE_L = {
    'closed': cells('37: 36-39\n38: 33-39\n39: 33-35'),
    'happy': cells('36: 36-37\n37: 35-38\n38: 34-35 38-39\n39: 33-34 39\n40: 33'),
    'half_clear': cells('33: 33-39\n34: 33-39\n35: 33-39'),
    'scowl': cells('36: 37-39'),
}
EYE_R = {
    'closed': cells('33: 49-52\n34: 45-52\n35: 45-48'),
    'happy': cells('32: 48-49\n33: 47-51\n34: 46-47 50-52\n35: 45-46 52\n36: 45'),
    'half_clear': cells('28: 45-52\n29: 45-52\n30: 45-52\n31: 45-52'),
    'scowl': cells('32: 46-48'),
}
SHINE_L = cells('34: 35-37\n35: 35-37')
SHINE_R = cells('30: 47-48\n31: 47-48')
SMILE = cells('39: 47\n40: 41 47\n41: 41-42 46-47\n42: 42-46')
FROWN = cells('40: 43-45\n41: 42 46')
GRIN_EDGE = cells('39: 42-46')
GRIN_FILL = cells('40: 42-46\n41: 43-45')


def eye(head, area, shapes, state):
    if state in ('half', 'angry'):
        paint(head, [p for p in shapes['half_clear'] if E1.get(p) in EYE_INK], SKIN)
        if state == 'angry':          # a scowl: the lid drops towards her nose
            paint(head, shapes['scowl'], SKIN)
    elif state in ('closed', 'happy'):
        paint(head, [p for p in area if E1.get(p) in EYE_INK], SKIN)
        paint(head, shapes[state], K)


def glance(head, shine, dx):
    paint(head, shine, K)
    paint(head, [(x + dx, y) for x, y in shine], WHITE)


FACES = {
    'open': ('open', 'open', False),
    'half': ('half', 'half', False),
    'closed': ('closed', 'closed', False),
    'left': ('open', 'open', False),
    'right': ('open', 'open', False),
    'happy': ('happy', 'happy', True),
    'taunt': ('happy', 'open', True),
    'angry': ('angry', 'angry', False),      # after too many pokes
}


def face(name):
    head = dict(PARTS['head'])
    left, right, grin = FACES[name]
    eye(head, EYE_L_AREA, EYE_L, left)
    eye(head, EYE_R_AREA, EYE_R, right)
    if name in ('left', 'right'):
        dx = -1 if name == 'left' else 1
        glance(head, SHINE_L, dx)
        glance(head, SHINE_R, dx)
    if grin:
        paint(head, GRIN_EDGE, K)
        paint(head, GRIN_FILL, PINK)
    if name == 'angry':
        paint(head, SMILE, SKIN)
        paint(head, FROWN, K)
    return head


# ---------------------------------------------------------------- idle

SEAT = 58     # what is above this row squashes when she crouches
EDGE = 54     # the last row above the card edge: below it she is hidden when she ducks


def figure(head, angle=0.0, tap_l=0, tap_r=0, nod=0):
    return layers(
        sway(PARTS['braid_l'], BRAID_ROWS, BRAID_REACH, BRAID_LAG, angle),
        sway(PARTS['braid_r'], BRAID_ROWS, BRAID_REACH, BRAID_LAG, angle - 0.5),
        PARTS['body'],
        (PARTS['boot_l'], 0, -tap_l),
        (PARTS['boot_r'], 0, -tap_r),
        (head, 0, nod),
    )


def idle(frame, head):
    angle = 2 * math.pi * frame / N
    tap_l = round(3 * max(0.0, math.sin(angle)))
    tap_r = round(3 * max(0.0, -math.sin(angle)))
    nod = round(1.3 * math.sin(angle))
    return figure(head, angle, tap_l, tap_r, nod)


REST = idle(0, face('open'))
TOP = min(y for _, y in REST)


# ---------------------------------------------------------------- clips

def act(faces, pose_frames):
    """A clip around a borrowed pose: she pulls these faces on her own body, springs into
    the pose, plays it, and springs back."""
    lead = [idle(i + 1, face(name)) for i, name in enumerate(faces)]
    return ([REST] + lead + bridge(lead[-1], pose_frames[0], SEAT) + pose_frames
            + bridge(pose_frames[-1], REST, SEAT) + [REST])


def peek():
    """She drops behind the card edge, and comes back up holding on to it."""
    pose = load('E2')
    glad = idle(0, face('happy'))
    grip = 55                                    # E2's hands hold the edge on this row
    frames = [REST, move(REST, 0, -2)]
    frames += [crop(move(REST, 0, dy), EDGE) for dy in (3, 9, 17, 27, 39)] + [{}, {}, {}]
    frames += [crop(move(pose, 0, dy), grip) for dy in (27, 16, 8, 3, 0)]
    frames += [move(pose, 0, 1 if i % 12 >= 8 else 0) for i in range(26)]
    frames += [crop(move(pose, 0, dy), grip) for dy in (4, 12, 24, 38)] + [{}, {}]
    frames += [crop(move(glad, 0, dy), EDGE) for dy in (30, 18, 8, 2)] + [move(glad, 0, -2), glad, REST]
    return frames


def monkey():
    pose = load('E3')
    frames = []
    for i in range(38):
        # Two squeezes. The monkey stays against her chest as she rocks.
        t = math.tau*i/38
        frame = move(stretch(pose, 41, 56, round(1.5*math.sin(2*t))),round(math.sin(t)),0)
        for start, x in [(4,61),(15,13)]:
            age = i-start
            if 0 <= age < 20:
                y = 32-age
                for j,row in enumerate((' xx xx ','xxxxxxx','xxxxxxx',' xxxxx ','  xxx  ','   x   ')):
                    paint(frame,[(x+k,y+j) for k,c in enumerate(row) if c=='x'],PINK)
                frame[x+1,y+1]=WHITE
        frames.append(frame)
    return act(['happy'] * 5, frames)


def lie():
    pose = load('E4')
    heart, body = cut(pose, lambda x, y: x >= 62 and y <= 28)
    frames = []
    for i in range(44):
        phase = i * math.tau / 22
        frames.append(layers(stretch(body, 37, 50, round(math.sin(phase))),
                             (heart, round(math.sin(phase)), -round(2-2*math.cos(phase)))))
    return act(['half', 'half', 'closed', 'closed'], frames)


# The standing minigun pose is G4, shrunk afresh from the full-size art to 1.25 times the
# usual size (tools/jinx-sprite/resample.py; long side 92) so her head is nearly as big as
# when she sits. Any bigger and, standing, her head goes behind the page's navigation bar;
# for the same reason she stands with her boots a little below the card edge. The pose does
# not fit the 80x80 frame, so this clip has a larger frame of its own (FIRE_PAD).
FIRE_PAD = (16, 12, 16, 0)        # extra room: left, top, right, bottom
FIRE_AT = (-16, -30)              # where the 112x112 still goes
MUZZLE = (71, 53)
GROWN = 92 / 74                   # how much bigger the still is than the small G4
SPIN_UP = 4
GUN_END = {59: 66, 60: 65, 61: 63, 62: 63, 63: 64, 64: 63, 65: 63, 66: 62, 67: 61, 68: 61, 69: 61}


def fire():
    """She jumps to her feet with the minigun. Returns (frames, index of the first shot)."""
    pose = load('G4-big')

    def spark(x, y):                # the muzzle flash, worked out on the small still's grid
        sx, sy = round(40 + (x - 56) / GROWN), round(40 + (y - 56) / GROWN)
        return sx >= 66 if sy <= 58 else sx > GUN_END.get(sy, 60)

    flash, body = cut(pose, spark)
    body, loose = main_piece(body)
    marks, loose = cut(loose, lambda x, y: y < 68)      # the yellow dashes by her head stay
    body.update(marks)
    flash.update(loose)
    near = cut(flash, lambda x, y: math.hypot(x - 91, y - 84) <= 4.5)[0]
    tail, body = cut(body, lambda x, y: x <= 29 and y <= 65)

    def shot(recoil, lit, flutter):
        return move(layers((tail, recoil, flutter), (body, recoil, 0), (lit, recoil, 0)), *FIRE_AT)

    frames = [shot(0, {}, (i // 2) % 2) for i in range(SPIN_UP)]
    for i in range(48):
        beat = i % 6
        frames.append(shot(-1 if beat in (0, 1) else 0,
                           flash if beat == 0 else near if beat == 2 else {}, (i // 3) % 2))
    faces = ['taunt', 'taunt', 'taunt']          # a quick wink, then straight into the crouch
    return act(faces, frames), 1 + len(faces) + 6 + SPIN_UP


RIDE_PAD = (38, 0, 26, 16)


def flight_braid(anchor, phase, rise):
    # The chunky silhouette has fewer, wider links than the D1 plaits.
    out = {}
    for k in range(8, -1, -1):
        cx = anchor - k*5
        cy = round(48 + k*rise + (1.5+.25*k)*math.sin(phase-.53*k))
        for x in range(-4,5):
            for y in range(-4,5):
                if x*x+y*y > 20:
                    continue
                c = K
                if x*x+y*y < 12:
                    c = rgb('#ffd331') if k in (4,7) else rgb('#086eff')
                    if y<0 and -2<=x<=-1:
                        c = WHITE if k in (4,7) else rgb('#00efff')
                out[cx+x,cy+y] = c
    return out


def ride():
    frames=[]
    for i in range(36):
        turn = math.tau*i/36
        frames.append(layers(
            rocket.draw('classic',i),
            flight_braid(49,2*turn+1,-1.9),
            flight_braid(21,2*turn,-.4),
            PARTS['body'],
            (PARTS['boot_l'], 0, -round(max(0,2*math.sin(2*turn)))),
            (PARTS['boot_r'], 0, -round(max(0,-2*math.sin(2*turn)))),
            (face('happy' if 9 <= i < 25 else 'taunt'), 0, round(math.sin(turn*2))),
        ))
    return frames


def bounce():
    """Her own: two happy bounces on the seat when she is poked."""
    glad = figure(face('happy'))
    one = [(-2, 0), (-3, 0), (2, -3), (1, -5), (0, -6), (1, -4), (2, -1), (-3, 0), (-1, 0)]
    frames = [REST]
    for k in range(2):
        poses = [(0,0)] + one + [(0,0)]
        for j in range(15):
            f = j*10/15
            n, u = int(f), f-int(f)
            tall, dy = [round((1-u)*a+u*b) for a,b in zip(poses[n],poses[n+1])]
            up = min(-dy, TOP-tall-1)
            body = figure(face('happy'), j*math.pi/9, round(up/2), 0)
            frames.append(move(stretch(body, TOP, SEAT, tall), 0, -up))
    return frames + [glad, REST]


def doze():
    """Her own, and a loop: she nods off, her head sinks, she starts awake, and off again."""
    frames = []
    for j in range(96):
        i = j*2//3
        if i < 40:
            frame = figure(face('closed'), 0.7 * math.sin(j / 11), 0, 0, min(2, i // 13))
            if 8 <= i < 24:
                letter_z(frame, 64, 16 - (i - 8) // 5, K)
            if 18 <= i < 38:
                letter_z(frame, 69, 8 - (i - 18) // 5, K, big=True)
        elif i < 44:
            frame = move(figure(face('open'), 0.0, 1, 1, 0), 0, -1)
        elif i < 54:
            frame = figure(face('open' if i < 50 else 'half'))
        else:
            frame = figure(face('half' if i < 60 else 'closed'))
        frames.append(frame)
    return frames


def character():
    burst, first_shot = fire()
    return {
        'fps': FPS,
        'loop_frames': N,
        'seat': 54,
        'center': 40,
        'hit': {'x': 10, 'y': 5, 'width': 56, 'height': 62},
        'faces': {name: [idle(f, face(name)) for f in range(N)] for name in FACES},
        'actions': {
            'monkey': {'frames': monkey(), 'when': 'hover'},
            'peek': {'frames': peek(), 'when': 'ambient'},
            'lie': {'frames': lie(), 'when': 'ambient'},
            'bounce': {'frames': bounce(), 'when': 'click'},
            'doze': {'frames': doze(), 'when': 'sleep', 'loop': True},
            'ride': {'frames': ride(), 'when': 'ride', 'loop': True, 'pad': RIDE_PAD},
            # shots: the frames on which a bullet leaves, for the page script
            'fire': {'frames': burst, 'when': 'fire', 'hold': True, 'pad': FIRE_PAD, 'muzzle': MUZZLE,
                     'shots': {'from': first_shot, 'every': 6, 'count': 8}},
        },
    }
