#!/usr/bin/env python3
"""Shrinks a high-resolution still to pixel art at a chosen size, using only the colours
of an existing small still: each output pixel takes the palette colour most of its source
pixels are closest to.

    python tools/jinx-sprite/resample.py SOURCE.png PALETTE_FROM.png OUT.png CANVAS LONG_SIDE

The art's longer side becomes LONG_SIDE pixels, centred on a CANVAS x CANVAS image.
"""
import sys
from PIL import Image


def main():
    source, palette_from, out, canvas, long_side = sys.argv[1:6]
    canvas, long_side = int(canvas), int(long_side)
    small = Image.open(palette_from).convert('RGBA')
    palette = sorted({c[:3] for c in small.getdata() if c[3]})
    im = Image.open(source).convert('RGBA')
    left, top, right, bottom = im.getbbox()
    px = im.load()
    ratio = max(right - left, bottom - top) / long_side
    mid_x, mid_y = (left + right) / 2, (top + bottom) / 2
    cache = {}

    def nearest(c):
        key = (c[0] >> 2, c[1] >> 2, c[2] >> 2)
        if key not in cache:
            cache[key] = min(range(len(palette)), key=lambda i: (
                (c[0] - palette[i][0]) ** 2 + 1.1 * (c[1] - palette[i][1]) ** 2
                + 0.93 * (c[2] - palette[i][2]) ** 2))
        return cache[key]

    result = Image.new('RGBA', (canvas, canvas), (0, 0, 0, 0))
    res = result.load()
    for y in range(canvas):
        for x in range(canvas):
            sx = mid_x + (x - canvas / 2 + 0.5) * ratio
            sy = mid_y + (y - canvas / 2 + 0.5) * ratio
            votes, cover, total = {}, 0.0, 0
            for v in range(int(sy - ratio / 2), int(sy + ratio / 2) + 1):
                for u in range(int(sx - ratio / 2), int(sx + ratio / 2) + 1):
                    total += 1
                    if 0 <= u < im.width and 0 <= v < im.height:
                        c = px[u, v]
                        cover += c[3] / 255
                        if c[3] > 72:
                            i = nearest(c)
                            dark = sum(palette[i]) < 190
                            votes[i] = votes.get(i, 0) + (c[3] / 255) * (1.14 if dark else 1)
            if cover < total * 0.42 or not votes:
                continue
            res[x, y] = palette[max(votes, key=votes.get)] + (255,)
    result.save(out)
    print(out, result.getbbox())


main()
