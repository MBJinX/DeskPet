"""Character palette, face keys and source pixel partitions of the E1 big head."""
from rig import cells, load, paint, rgb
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
