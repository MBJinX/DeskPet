"""Three-quarter G1 animation, in the 160 px drawing grid of the D1 cast.

The turn is a change of key pose during a blink. The shoulders, hands and toy
stay on one cel. The chin, plaits and dangling feet have separate timing.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

from .acting import INK, LIGHT, blank, curve, dot, heart, line, pulse, span, star

LENGTH = 76
TURN_IN, TURN_OUT = 8, 68  # half-open interval in the side pose
FIRST, PERIOD, COUNT = 16, 6, 8
GLOW = {
    "classic": ("#ff4394", "#57e9ff"),
    "elf": ("#ff2d51", "#fff2a3"),
    "heartseeker": ("#ff4c95", "#ffd8e9"),
    "star": ("#ff6c75", "#ffd35c"),
    "crimson": ("#fd4c8a", "#68dcff"),
    "firecracker": ("#ff4e27", "#9ef467"),
}


def inbetween(samples,t):
    j=int(t)%len(samples)
    return samples[j]+(samples[(j+1)%len(samples)]-samples[j])*(t-int(t))

def paste(target, cel, x, y):
    target.paste(cel, (round(x), round(y)), cel)


def emblem(draw, skin, x, y, r):
    x, y, r = round(x), round(y), round(r)
    if r < 1:
        return
    pink, blue = GLOW[skin]
    if r < 3:
        star(draw, x, y, r, blue)
    elif skin == "heartseeker":
        heart(draw, x, y, r, pink)
        heart(draw, x, y, r * 0.6, LIGHT)
    elif skin == "elf":
        for k in range(3):
            u, v = round(r * math.cos(k * math.pi / 3)), round(r * math.sin(k * math.pi / 3))
            draw.line((x - u, y - v, x + u, y + v), "#6dcee8", 3)
            draw.line((x - u, y - v, x + u, y + v), LIGHT, 1)
        dot(draw, x, y, 1, blue)
    elif skin == "crimson":
        for j, c in ((r, INK), (r - 1, "#ffcd58"), (r - 2, pink)):
            draw.polygon([(x - j, y), (x, y - j), (x + j, y), (x, y + j)], c)
        star(draw, x, y, r * 0.6, LIGHT)
    elif skin == "firecracker":
        for k in range(5):
            a = math.tau * k / 5 - math.pi / 2
            dot(draw, x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a), round(0.38 * r), "#fa762b")
            dot(draw, x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a), round(0.23 * r), LIGHT)
        dot(draw, x, y, 2, blue)
    else:
        points = []
        for k in range(10):
            a = k * math.pi / 5 - math.pi / 2
            s = r * (0.53 if k % 2 else 1)
            points.append((x + round(s * math.cos(a)), y + round(s * math.sin(a))))
        draw.polygon(points, "#ffd040", INK, width=1)
        dot(draw, x - 1, y - 1, 1, LIGHT)


class SidePose:
    def __init__(self, skin):
        self.skin = skin
        with Image.open(Path(__file__).parent / "stills" / "g1" / (skin + ".png")) as file:
            self.art = file.convert("RGBA")
        assert self.art.size == (160, 160)
        self.tone = self.art.getpixel((93, 61))
        self.head = blank()
        self.core = blank()
        plaits = [blank(), blank()]
        shoes = [blank(), blank()]
        # Only split the loose ends. The shared knots live under the fringe.
        for y in range(160):
            for x in range(160):
                c = self.art.getpixel((x, y))
                if not c[3]:
                    continue
                if x < 33:
                    fringe = 63 if x < 28 or skin != "elf" else 66
                elif skin in ("heartseeker", "firecracker") and x >= 39:
                    fringe = 73 if x <= 40 else 75 if x <= 42 else 79
                else:
                    fringe = 68 if x < 40 else 72 if x < 42 else 81
                if x < 46 and fringe <= y <= (109 if x < 36 else 99):
                    layer = plaits[int(y >= 86)]
                elif y <= max(76, min(83, round(77 + 0.18 * (x - 70)))):
                    layer = self.head
                elif y >= 126 and x < 68:
                    layer = shoes[0]
                elif y >= 128 and 68 <= x < min(98, 90 + max(0, y - 131) * 2):
                    layer = shoes[1]
                else:
                    layer = self.core
                layer.putpixel((x, y), c)
        self.links = []
        for j, img in enumerate(plaits):
            # Overlap successive links inside their dark outlines.
            spans = [(39, 46), (31, 41), (24, 33), (8, 26)]
            self.links.append([(x, img.crop((x, 60, x2, 110))) for x, x2 in spans])
        self.feet = [
            (0, 126, shoes[0].crop((0, 126, 68, 160))),
            (68, 128, shoes[1].crop((68, 128, 98, 160))),
        ]
        self.blink = self.head.copy()
        d = ImageDraw.Draw(self.blink)
        d.polygon(
            [(70, 59), (77, 54), (86, 54), (91, 58), (91, 67), (89, 69), (75, 69), (71, 65)], self.tone
        )
        line(d, [(72, 61), (75, 64), (79, 65), (83, 65), (88, 63)], INK, 3)
        line(d, [(74, 63), (71, 63)], INK, 2)

    def draw(self, actor, i):
        if i in (0, LENGTH - 1):
            return actor.idle(0)
        if i < TURN_IN or i >= TURN_OUT-0.01:
            # Look at the photograph first. Hands draw in to the lap at the cut.
            f = i if i < TURN_IN else LENGTH - 1 - i
            eyes = ("open", "open", "right", "right", "right", "soft", "half", "closed")
            if i >= TURN_OUT:
                eyes = ("open", "open", "right", "happy", "happy", "soft", "half", "closed")
            return actor.frame(
                eyes[min(7,round(f))],
                f * 0.16,
                round(3 * curve(f, 3, 7)),
                round(2 * pulse(f, 1, 8)),
                3 * curve(f, 2, 7),
                "carry",
                curve(f, 3, 7),
            )
        im = blank()
        d = ImageDraw.Draw(im)
        age = i - FIRST
        phase = age % PERIOD
        active = 0 <= age < PERIOD * COUNT
        # The illustrated girl sits back into her pose with a two-frame delay
        # between her shoulders and the tips of her braids.
        beat = inbetween((0.6, 1, 0.53, 0.05, -0.12, 0),phase) if active else 0
        wind = span(i, 8, 16, 60, 68)
        prep = pulse(i, 7, 7)
        settle = pulse(i, 61, 7)
        angle = math.tau * age / 25
        dx = round(-3 * beat - 2 * (1 - wind) + 0.6 * math.sin(angle))
        dy = round(-2 * beat - 4 * prep + 2 * settle)
        nod = round(0.95 * math.sin(angle + 0.55) - 0.8 * beat + 1.6 * settle)
        for j, links in enumerate(self.links):
            shifts = []
            for n, (x, part) in enumerate(links):
                f = n / 3
                flutter = math.sin(angle * 1.45 - j * 0.9 - n * 0.42) * 2
                echo = 1.6 * math.sin((age - n * 0.7 - j * 0.5) * math.tau / PERIOD)
                drift = (7 - 3 * j) * (1 - wind)
                shifts.append(round(f * (drift + flutter + echo * wind)))
            for (x, part), lift in reversed(list(zip(links, shifts))):
                paste(im, part, dx + x, dy + 60 + lift)
        for j, (x, y, shoe) in enumerate(self.feet):
            step = round(1.6 * math.sin(angle + j * 2.4) + 0.85 * beat + prep * (1 - 2 * j))
            # Preserve the stocking above the boot as the knee straightens.
            if step > 0:
                paste(
                    im,
                    shoe.crop((0, 0, shoe.width, 1)).resize((shoe.width, step), Image.Resampling.NEAREST),
                    x + dx,
                    y + dy,
                )
            paste(im, shoe, x + dx, y + dy + step)
        paste(im, self.core, dx, dy)
        if nod < 0:
            line(d, [(dx + 64, dy + 76), (dx + 92, dy + 81)], INK, 4)
        head = self.blink if 8<=i<10 or 66<=i<68 else self.head
        paste(im, head, dx, dy + nod)
        # Build a clear lip contour on the sprite grid, then lift the lower lip
        # as the broad smile softens on the way into and out of the pose.
        lip = round(2 * (1 - wind) + pulse(i, 28, 10) + pulse(i, 50, 9))
        mouth = [
            (88, 71),
            (92, 71),
            (97, 73),
            (95, 77 - lip),
            (93, 79 - lip),
            (90, 79 - lip),
            (87, 76 - lip),
        ]
        d.rectangle((dx + 87, dy + nod + 71, dx + 97, dy + nod + 79), self.tone)
        d.polygon([(dx + x, dy + nod + y) for x, y in mouth], "#9d2046", INK, width=1)
        d.polygon(
            [(dx + x, dy + nod + y - lip) for x, y in [(89, 75), (92, 74), (95, 75), (93, 78), (90, 78)]],
            "#ff6c89",
        )
        if not lip:
            d.line((dx + 89, dy + nod + 72, dx + 94, dy + nod + 73), LIGHT)
        # An extra little catchlight passes across the visible eye.
        if head is self.head:
            star(d, dx + 87, dy + nod + 61, 3 * (pulse(i, 11, 10) + pulse(i, 39, 11)), LIGHT)
        self.accents(d, i, dx, dy, phase, active, angle)
        return im

    def accents(self, d, i, dx, dy, phase, active, angle):
        pink, blue = GLOW[self.skin]
        strength = span(i, 9, 15, 60, 66)
        # G1's signature floating sticker and two short, offset emphasis marks.
        emblem(
            d,
            self.skin,
            dx + 128,
            dy + 73 + 2 * math.sin(angle),
            strength * (7.8 + 1.7 * math.sin(2 * angle)),
        )
        if strength > 0.45:
            for j in (0, 1):
                x, y = dx + 119 + j * 5, dy + 85 + j * 3
                tip = (x + 3 + j * 2, y - 4 + j * 2)
                line(d, [(x, y), tip], INK, 4)
                line(d, [(x, y), tip], (pink, blue)[j], 2)
        if active:
            # A graphic burst has a short bright core, then dissolves into motes.
            x, y = 143 + dx, 135 + dy
            size = inbetween((10, 13, 9, 6, 3, 1),phase)
            pts = []
            for k in range(16):
                a = math.pi * k / 8 + 0.25 + phase * 0.12
                r = size * (1 if k % 2 == 0 else 0.48)
                pts.append((x + round(r * math.cos(a)), y + round(r * math.sin(a))))
            d.polygon(pts, pink)
            star(d, x, y, size * 0.8, "#ffdc54", LIGHT)
            for j in range(4):
                a = -1.33 + j * 0.94
                radius = 10 + phase * 2
                u = x + round(math.cos(a) * radius * 0.62)
                v = y + round(math.sin(a) * radius)
                star(
                    d,
                    u,
                    v,
                    round((4 - phase * 0.68) if j % 2 else (3 - phase * 0.5)),
                    (blue, "#ffbd39")[j % 2],
                )
        elif i < 16 or i >= 62:
            for j in range(3):
                t = (i - 8 if i < 16 else 68 - i) / 8
                star(
                    d,
                    108 + j * 13,
                    116 + j * 4 - round(9 * t),
                    round(5 * math.sin(math.pi * t)),
                    (pink, LIGHT, blue)[j],
                )
