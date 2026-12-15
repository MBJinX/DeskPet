"""Pixel acting for the seated character. All joints use the native 160 grid.
Key poses are drawn in this space, never interpolated between unrelated portraits.
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw

INK = "#170c32"
LIGHT = "#fffdf4"
PINK = "#ff598b"
EYES = {
    "classic": ("#870947", "#f11974"),
    "elf": ("#a00741", "#ff2062"),
    "heartseeker": ("#9e0e55", "#fa2b85"),
    "star": ("#a52b13", "#ff790c"),
    "crimson": ("#90023e", "#ff156a"),
    "firecracker": ("#095211", "#4cae09"),
}
# Glove, trim, hair band, reflected light
DETAIL = {
    "classic": ("#302642", "#65547c", "#faca2d", "#56eeff"),
    "elf": ("#be1038", "#fff7ff", "#ea1449", "#ffe774"),
    "heartseeker": ("#581841", "#ffc440", "#ffca3c", "#ff8dc7"),
    "star": ("#583273", "#ffca4a", "#ffc740", "#ffbd57"),
    "crimson": ("#fff4e6", "#e5ae55", "#e7b85c", "#ff6ccc"),
    "firecracker": ("#302037", "#ffd044", "#ffcf42", "#8fe85e"),
}


def blank(size=(160, 160)):
    return Image.new("RGBA", size)


def curve(t, a=0.0, b=1.0):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def span(t, a, b, c, d):
    return curve(t, a, b) * (1 - curve(t, c, d))


def pulse(t, start, duration):
    return math.sin(math.pi * min(1.0, max(0.0, (t - start) / duration))) ** 2


def dot(d, x, y, r, c):
    x, y = round(x), round(y)
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def star(d, x, y, radius, col, core=LIGHT):
    r = round(radius)
    x, y = round(x), round(y)
    if r <= 0:
        return
    for a in range(-r, r + 1):
        b = max(0, round((1 - abs(a) / r) ** 3 * (r - 1)))
        d.line((x - b, y + a, x + b, y + a), fill=col)
    if r >= 3:
        dot(d, x, y, r // 3, core)


def heart(d, x, y, size, color=PINK):
    r = round(size)
    if r < 1:
        return
    # Draw the two humps and pointed tip on the same pixel grid.
    x, y = round(x), round(y)
    for dx in range(-r, r + 1):
        u = abs(dx) / r
        cap = math.sqrt(max(0.0, 1.0 - (2 * u - 1) ** 2))
        top = round(-r * (0.26 + 0.65 * cap))
        bottom = round(r * (1 - u * 1.26))
        d.line((x + dx, y + top, x + dx, y + bottom), color)
    if r >= 4:
        d.line((x - r // 2 - 1, y - r // 2, x - r // 2 + 1, y - r // 2), LIGHT)


def line(d, pts, color, width):
    d.line(pts, fill=color, width=width, joint="curve")
    for x, y in pts:
        if width > 2:
            dot(d, x, y, (width - 1) // 2, color)


def eye(d, right, mode, tone, colors, gleam):
    # Two different silhouettes. The fringe meets the left eyelid, the right
    # eyelid has a longer outer lash. Blinks follow the tilt of the head.
    cx, cy = (96, 56) if right else (71, 61)
    s = 1 if right else -1

    def xy(u, v):
        return cx + s * u, cy + v

    def path(points, color=INK, width=2):
        line(d, [xy(x, y) for x, y in points], color, width)

    if right:
        d.polygon(
            [(87, 48), (93, 46), (102, 46), (106, 50), (106, 62), (104, 63), (88, 63), (87, 58)], tone
        )
    else:
        d.polygon([(61, 58), (68, 52), (78, 52), (80, 57), (80, 69), (64, 69), (61, 66)], tone)
    if mode in ("closed", "happy", "squeeze"):
        if mode == "closed":
            path([(-7, 2), (-5, 4), (-1, 5), (3, 5), (7, 3), (9, 1)], INK, 2)
            path([(6, 4), (9, 4)], INK, 2)
        elif mode == "happy":
            path([(-6, 1), (-4, -2), (-1, -3), (3, -3), (6, -1), (8, 2)], INK, 3)
            path([(6, 0), (9, 0)])
        else:
            path([(6, -4), (-4, 0), (6, 4)], INK, 3)
        return
    top = {"half": 0, "low": 3, "soft": -3, "angry": -1}.get(mode, -6)
    offset = {"left": -2, "right": 2}.get(mode, 0)
    dark, bright = colors
    ix = cx - s + offset
    # Iris, glints and sclera are clipped to the same moving lid.
    for u in range(-7, 9):
        x = cx + s * u
        arch = (u / 7) ** 2
        lid = top + round(arch * (3 if top < 0 else 1))
        if mode == "angry":
            lid -= round(u * 0.37)
        bottom = 6 - round(arch * 2)
        for v in range(lid, bottom + 1):
            dx = x - ix
            c = "#fffafa" if v > lid + 1 else "#e1d6ec"
            if (dx / 5.8) ** 2 + ((v - 1) / 7.1) ** 2 < 1.0:
                c = dark if v < 1 else bright
                if v == 5 and -2 <= dx <= 2:
                    c = gleam
                if (
                    -2 <= dx <= 0
                    and -4 <= v <= -2
                    or 1 <= dx <= 2
                    and 1 <= v <= 2
                    or -3 <= dx <= -2
                    and 2 <= v <= 3
                ):
                    c = "#ffffff"
            d.point((x, cy + v), c)
        d.line((x, cy + lid - 2, x, cy + lid), INK)
    if top < 0:
        path([(7, top + 2), (9, top + 2), (10, top)], INK, 2)
        path([(8, top + 2), (8, 2), (7, 4)], INK, 2)


@lru_cache(maxsize=192)
def expression(name, state, tone):
    """Transparent cel placed over the master, including a complete eyelid wipe."""
    cel = blank()
    d = ImageDraw.Draw(cel)
    modes = {
        "wink": ("open", "happy"),
        "taunt": ("happy", "open"),
        "giggle": ("squeeze", "squeeze"),
        "sleep": ("closed", "closed"),
        "laugh": ("happy", "happy"),
        "blow": ("open", "open"),
        "chew": ("half", "half"),
        "surprise": ("open", "open"),
    }
    left, right = modes.get(state, (state, state))
    for side, mode in enumerate((left, right)):
        colors = EYES[name]
        if name == "crimson" and not side:
            colors = ("#204389", "#229dea")
        eye(d, side, mode, tone, colors, DETAIL[name][3])
    d.rectangle((81, 66, 90, 71), fill=tone)
    if state in ("happy", "wink", "taunt", "laugh", "giggle"):
        depth = 7 if state in ("laugh", "giggle") else 5
        d.polygon(
            [(80, 67), (91, 65), (90, 67 + depth - 2), (87, 67 + depth), (84, 67 + depth), (81, 70)], INK
        )
        d.polygon([(82, 68), (89, 67), (88, 66 + depth), (85, 66 + depth)], "#b22351")
        d.rectangle((84, 65 + depth, 88, 66 + depth), "#ff7991")
        if depth == 7:
            d.line((82, 68, 88, 67), LIGHT, 2)
        if state == "taunt":
            dot(d, 86, 72, 3, INK)
            dot(d, 86, 72, 2, PINK)
        for x, y in ((71, 72), (100, 66)):
            for k in range(-1, 2):
                d.line((x + k * 3 + 1, y - 2, x + k * 3, y + 1), "#ff6684", 2)
    elif state in ("surprise", "blow", "sleep"):
        dot(d, 85, 69, 3 if state == "surprise" else 2, INK)
        dot(d, 85, 69, 1, PINK)
    elif state == "angry":
        line(d, [(81, 71), (84, 68), (87, 68), (89, 69)], INK, 2)
        line(d, [(68, 52), (76, 55)], INK, 2)
        line(d, [(89, 49), (98, 45)], INK, 2)
    elif state == "squeeze":
        line(d, [(82, 69), (84, 67), (87, 70), (89, 68)], INK, 2)
    elif state == "chew":
        line(d, [(84, 69), (88, 68)], INK, 2)
    else:
        line(d, [(81, 68), (83, 70), (85, 70), (86, 68), (88, 69), (90, 67)], INK, 2)
    return cel


def bubble(d, t, x, y, tint):
    if t < 43:
        r = round(16 * curve(t, 14, 42) + pulse(t, 24, 8) - pulse(t, 29, 6))
        if r <= 0:
            return
        x += round(r * 0.17)
        y += round(r * 0.48)
        dot(d, x, y, r, "#a31c63")
        dot(d, x, y, r - 1, "#f33c8a")
        if r >= 4:
            dot(d, x, y - 1, r - 2, "#ff92c1")
            dot(d, x - 1, y - r // 4, max(1, r - 4), "#ffb2d3")
            dot(d, x - r // 3, y - r // 2, max(1, r // 5), LIGHT)
            dot(d, x - r // 2 - 1, y - r // 6, 1, LIGHT)
            dot(d, x + r // 2, y + r // 3, 1, "#fff1ff")
        if r >= 12:
            star(d, x + r - 1, y - 6, round(5 * pulse(t, 33, 10)), LIGHT)
    elif t < 56:
        f = (t - 43) / 13
        for j in range(10):
            a = j * math.tau / 10
            dist = 11 + curve(f, 0, 0.85) * (12 + (j % 3) * 4)
            u, v = round(x + math.cos(a) * dist), round(y + 7 + math.sin(a) * dist + f * f * 13)
            if j % 3:
                dot(d, u, v, round(2.2 * (1 - f)), PINK)
                if f < 0.46:
                    d.point((u - 1, v - 1), LIGHT)
            else:
                star(d, u, v, round(5 * (1 - f)), tint)
