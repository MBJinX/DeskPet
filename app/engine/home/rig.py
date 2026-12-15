"""Small helpers for animating the 80x80 stills in ./stills/ by cutting them into parts.

A picture is a dict {(x, y): (r, g, b, a)}. Nothing here blends or anti-aliases: pixels are
only moved, repeated, dropped or repainted with colours the still already has.
"""
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SIZE = 80


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)


def load(name):
    im = Image.open(os.path.join(HERE, 'stills', name + '.png')).convert('RGBA')
    px = im.load()
    return {(x, y): px[x, y] for y in range(im.height) for x in range(im.width) if px[x, y][3]}


def cut(pixels, test):
    """Split into (pixels where test(x, y) is true, the rest)."""
    hit, rest = {}, {}
    for p, c in pixels.items():
        (hit if test(*p) else rest)[p] = c
    return hit, rest


def main_piece(pixels):
    """Split into (the biggest connected piece, everything else): the rest is loose bits
    such as sparks that a rough cut left behind."""
    left = set(pixels)
    best = set()
    while left:
        stack = [left.pop()]
        piece = set(stack)
        while stack:
            x, y = stack.pop()
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                      (x + 1, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)):
                if p in left:
                    left.remove(p)
                    piece.add(p)
                    stack.append(p)
        if len(piece) > len(best):
            best = piece
    return cut(pixels, lambda x, y: (x, y) in best)


def move(pixels, dx=0, dy=0):
    return {(x + dx, y + dy): c for (x, y), c in pixels.items()}


def layers(*parts):
    """Later layers cover earlier ones. Each is a picture, or (picture, dx, dy)."""
    out = {}
    for part in parts:
        if isinstance(part, tuple):
            part = move(*part)
        out.update(part)
    return out


def cells(spec, x0=0):
    """'row: a-b c' lines as a list of (x, y); columns are counted from x0."""
    out = []
    for line in spec.strip().splitlines():
        row, cols = line.split(':')
        for part in cols.split():
            a, _, b = part.partition('-')
            out += [(x0 + c, int(row)) for c in range(int(a), int(b or a) + 1)]
    return out


def paint(pixels, where, colour):
    for p in where:
        pixels[p] = colour


def stamp(shape, cx, cy, slope=0.0):
    """A shape drawn level around (0, 0), placed at (cx, cy) on a face tilted by `slope`
    (rows gained per column; negative when the viewer's right side is higher)."""
    return [(cx + dx, cy + dy + round(slope * dx)) for dx, dy in shape]


def sway(pixels, rows, reach, lag, angle):
    """Swing a hanging thing: `rows` are (top, bottom) bands that move sideways together,
    each by round(reach * sin(angle - lag)), never more than a pixel from the band above."""
    offsets = []
    for r, l in zip(reach, lag):
        o = round(r * math.sin(angle - l))
        if offsets:
            o = max(offsets[-1] - 1, min(offsets[-1] + 1, o))
        offsets.append(o)
    out = {}
    for (x, y), c in pixels.items():
        for (top, bottom), o in zip(rows, offsets):
            if top <= y <= bottom:
                out[(x + o, y)] = c
                break
        else:
            out[(x, y)] = c
    return out


def stretch(pixels, top, bottom, extra):
    """Make the rows top..bottom `extra` rows taller (or shorter, if negative), keeping the
    bottom row where it is; everything above `top` rides up or down with it."""
    if not extra:
        return dict(pixels)
    height = bottom - top + 1
    new = height + extra
    by_row = {}
    for (x, y), c in pixels.items():
        by_row.setdefault(y, {})[x] = c
    out = {}
    for j in range(new):
        src = top + min(height - 1, int((j + 0.5) * height / new))   # repeats or drops rows evenly
        for x, c in by_row.get(src, {}).items():
            out[(x, top - extra + j)] = c
    for (x, y), c in pixels.items():
        if y < top:
            out[(x, y - extra)] = c
        elif y > bottom:
            out[(x, y)] = c
    return out


def lift(pixels, row, extra):
    """Raise everything above `row` by repeating that row `extra` times (or lower it by
    dropping rows from `row` down, if negative): a dome breathing in and out."""
    if not extra:
        return dict(pixels)
    out = {}
    for (x, y), c in pixels.items():
        if y > row or (extra < 0 and y > row + extra):
            if y > row:
                out[(x, y)] = c
            continue
        out[(x, y - extra)] = c
        if y == row and extra > 0:
            for i in range(extra):
                out[(x, y - i)] = c
    return out


def swing(pixels, pivot, degrees):
    """Turn a hanging thing about the point it hangs from (clockwise, so a braid blown back
    to the left is a turn of about 70). Every pixel of the result is looked up in the
    original, so the turned shape has no holes."""
    turn = math.radians(degrees)
    cos, sin = math.cos(turn), math.sin(turn)
    px, py = pivot
    reach = max(math.hypot(x - px, y - py) for x, y in pixels) + 2
    out = {}
    for y in range(int(py - reach), int(py + reach) + 1):
        for x in range(int(px - reach), int(px + reach) + 1):
            dx, dy = x - px, y - py
            source = (round(px + dx * cos + dy * sin), round(py - dx * sin + dy * cos))
            if source in pixels:
                out[(x, y)] = pixels[source]
    return out


def widen(pixels, left, right, extra):
    """The same sideways: columns left..right get `extra` wider around their middle."""
    turned = {(y, x): c for (x, y), c in pixels.items()}
    grown = stretch(turned, left, right, extra)
    shift = extra // 2
    return {(x + shift, y): c for (y, x), c in grown.items()}


def turn(pixels, quarter_turns, cx, cy):
    """Rotate by whole quarter turns (clockwise) about the pixel corner (cx, cy)."""
    out = pixels
    for _ in range(quarter_turns % 4):
        out = {(int(cx - (y + 0.5 - cy) - 0.5), int(cy + (x + 0.5 - cx) - 0.5)): c
               for (x, y), c in out.items()}
    return out


def ease(t):
    """Smooth 0..1."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def crop(pixels, last_row):
    """Drop everything below `last_row`: for something sinking behind the card edge."""
    return {(x, y): c for (x, y), c in pixels.items() if y <= last_row}


def bridge(a, b, seat):
    """Six frames that carry one seated pose into another: `a` crouches, `b` springs up off
    the seat stretched, lands a little squashed and settles. `seat` is the row she sits on;
    only what is above it squashes."""
    top_a = min(y for _, y in a)
    top_b = min(y for _, y in b)
    return [
        stretch(a, top_a, seat, -2),
        stretch(a, top_a, seat, -4),
        move(stretch(b, top_b, seat, min(3, max(0,top_b-1))), 0, -max(0,min(3,top_b-4))),
        move(stretch(b, top_b, seat, min(2, max(0,top_b-1))), 0, -max(0,min(2,top_b-3))),
        stretch(b, top_b, seat, -2),
        stretch(b, top_b, seat, -1),
    ]


def letter_z(frame, x, y, colour, big=False):
    """Stamp a small or big pixel "z" with its top-left corner at (x, y)."""
    shape = ([(0, 0), (1, 0), (2, 0), (3, 0), (2, 1), (1, 2), (0, 3), (1, 3), (2, 3), (3, 3)] if big
             else [(0, 0), (1, 0), (2, 0), (1, 1), (0, 2), (1, 2), (2, 2)])
    for dx, dy in shape:
        frame[(x + dx, y + dy)] = colour


# ------------------------------------------------------------------ output

def image_of(frame, scale=1, pad=(0, 0, 0, 0)):
    """`pad` is extra room (left, top, right, bottom) around the usual 80x80 frame, for a
    clip whose pose is bigger than the frame."""
    left, top, right, bottom = pad
    width, height = SIZE + left + right, SIZE + top + bottom
    im = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    px = im.load()
    for (x, y), c in frame.items():
        if 0 <= x + left < width and 0 <= y + top < height:
            px[x + left, y + top] = c
    return im.resize((width * scale, height * scale), Image.NEAREST) if scale > 1 else im


def write_sheet(path, rows, pad=(0, 0, 0, 0)):
    width, height = SIZE + pad[0] + pad[2], SIZE + pad[1] + pad[3]
    cols = max(len(r) for r in rows)
    sheet = Image.new('RGBA', (width * cols, height * len(rows)), (0, 0, 0, 0))
    for r, frames in enumerate(rows):
        for f, frame in enumerate(frames):
            sheet.paste(image_of(frame, 1, pad), (f * width, r * height))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path, optimize=True)
    return cols, len(rows)


PAGE = (250, 250, 246, 255)


def write_board(path, frames, per_row=8, scale=4):
    """Chosen frames, enlarged, on the page colour: for looking at closely."""
    count = len(frames)
    rows = (count + per_row - 1) // per_row
    board = Image.new('RGBA', (SIZE * scale * min(per_row, count), SIZE * scale * rows), PAGE)
    for i, frame in enumerate(frames):
        board.alpha_composite(image_of(frame, scale),
                              ((i % per_row) * SIZE * scale, (i // per_row) * SIZE * scale))
    board.save(path)


def write_gif(path, frames, fps, scale=4):
    out = []
    for frame in frames:
        bg = Image.new('RGBA', (SIZE * scale, SIZE * scale), PAGE)
        bg.alpha_composite(image_of(frame, scale))
        out.append(bg.convert('P', palette=Image.ADAPTIVE, colors=64))
    out[0].save(path, save_all=True, append_images=out[1:], duration=round(1000 / fps), loop=0)
