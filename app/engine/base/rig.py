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
