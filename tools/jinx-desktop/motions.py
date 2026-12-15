"""Build the original blue-haired desktop prototype only.

The neutral cel is the reference: its shoulders, original gloves, forearms,
shoes, face and sleeves survive the split pixel for pixel. No generic limbs.
"""
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "jinx-sprite"))
from acting import blank, curve, span, pulse, expression, star, line, heart, INK, LIGHT
from cast_d import Doll, put
from atlas import pack
from rig import main_piece

OUT = ROOT / "local" / "jinx-desktop" / "build"
COUNTS = {
    "stand": 144,
    "pout": 76,
    "hello": 56,
    "walk-left": 24,
    "walk-right": 24,
    "peek-around": 88,
    "stretch": 76,
    "joy": 48,
    "sit-down": 16,
    "lift": 36,
}
FACE = ["half", "low", "closed", "left", "right", "happy", "soft", "taunt"]
TAU = math.tau


def shift(t):
    return span(t, 9, 34, 46, 70) - 0.88 * span(t, 78, 99, 115, 142)


def feet(t):
    # The ground foot exactly cancels translation; the free foot overtakes.
    u = t % 1
    if u <= 0.5:
        return 6 - 24 * u, 0
    u = u * 2 - 1
    return -6 + 12 * curve(u), -8 * math.sin(math.pi * u)


def piece(x, y):
    if y < 80:
        return "head"
    if x < (
        69 if y < 84 else 66 if y < 89 else 62 if y < 97 else 58 if y < 104 else 55 if y < 132 else 59
    ):
        return "plaitL"
    if x >= (
        94
        if y < 84
        else 97
        if y < 89
        else 100
        if y < 96
        else 103
        if y < 103
        else 107
        if y < 131
        else 102
    ):
        return "plaitR"
    if y >= 117:
        return "legL" if x < 80 else "legR"
    # Row-by-row boundaries following the inside seam of the actual arms.
    left = (
        76
        if y <= 87
        else 75
        if y <= 90
        else 74
        if y <= 93
        else 73
        if y <= 97
        else 72
        if y <= 102
        else 71
        if y <= 104
        else 69
        if y <= 106
        else 68
        if y <= 113
        else 66
    )
    right = (
        89
        if y < 87
        else 90
        if y < 99
        else 91
        if y < 102
        else 92
        if y < 107
        else 93
        if y < 110
        else 94
        if y < 115
        else 95
    )
    if x <= left:
        return "armL"
    if x >= right:
        return "armR"
    return "chest"


def rotate_at(im, angle, pivot):
    if not angle:
        return im
    return im.rotate(angle, center=pivot, resample=Image.Resampling.NEAREST)


def split_arms(im, side):
    x, y = (69, 96) if side == "L" else (94, 96)
    shoulder = (72 if side == "L" else 92, 84)
    upper = blank()
    lower = blank()
    put(upper, im.crop((0, 0, 160, y + 2)))
    put(lower, im.crop((0, y - 2, 160, 160)), 0, y - 2)
    return upper, lower, (x, y), shoulder


class Standing:
    def __init__(self):
        self.art = Image.open(HERE / "standing" / "classic.png").convert("RGBA")
        self.miffed = Image.open(HERE / "standing" / "pout.png").convert("RGBA")
        self.layers = {}
        for y in range(160):
            for x in range(160):
                c = self.art.getpixel((x, y))
                if c[3]:
                    name = piece(x, y)
                    if name not in self.layers:
                        self.layers[name] = blank()
                    self.layers[name].putpixel((x, y), c)
        self.rest = Doll("classic")
        self.arms = {s: split_arms(self.layers["arm" + s], s) for s in "LR"}
        self.locks = {
            s: [(y, self.layers["plait" + s].crop((0, y, 160, y + 6))) for y in range(80, 151, 4)]
            for s in "LR"
        }
        self.shoes = {s: self.layers["leg" + s].crop((0, 133, 160, 154)) for s in "LR"}
        self.cuffs = {
            s: [self.layers["leg" + s].crop((0, y, 160, y + 2)) for y in range(117, 134)] for s in "LR"
        }
        self.faces = {"open": self.layers["head"]}
        sulk = self.layers["head"].copy()
        # The eyebrows, eyes and cheeks are from the separately drawn pout key.
        box = (59, 39, 108, 76)
        sulk.paste(self.miffed.crop(box), box[:2])
        # Keep the three little marks legible at the native 160 px grid.
        d = ImageDraw.Draw(sulk)
        for x, y, rows in [
            (72, 48, ("##....", "#####.", "..####", "....##")),
            (90, 46, ("....##", "..####", "#####.", "##....")),
            (82, 66, ("..##..", ".####.", "##..##")),
        ]:
            for v, row in enumerate(rows):
                for u, c in enumerate(row):
                    if c == "#":
                        d.point((x + u, y + v), INK)
        self.faces["pout"] = sulk
        for k in FACE + ["wink", "laugh", "sleep", "surprise"]:
            cel = self.layers["head"].copy()
            put(cel, expression("classic", k, self.art.getpixel((84, 57))))
            self.faces[k] = cel

    def sleeves(self, im, side, angle, bend, ox, oy):
        top, bottom, elbow, shoulder = self.arms[side]
        if abs(angle) < 0.5 and abs(bend) < 0.5:
            put(im, self.layers["arm" + side], ox, oy)
            return
        # Bend about the elbow before swinging the whole arm about the shoulder.
        # Both pieces retain the master pixels, including the tapered wrist.
        joined = top.copy()
        # Round the part of the shoulder hidden by the shirt in the still.
        if abs(angle) > 10:
            draw = ImageDraw.Draw(joined)
            x, y = shoulder
            draw.ellipse((x - 5, y - 4, x + 5, y + 5), INK)
            draw.ellipse((x - 3, y - 2, x + 3, y + 3), self.art.getpixel((84, 57)))
            put(joined, top)
        put(joined, rotate_at(bottom, round(bend), elbow))
        put(im, rotate_at(joined, round(angle), shoulder), ox, oy)

    def lower(self, im, hips, offsets):
        hx, hy = hips
        for s, (dx, dy) in zip("LR", offsets):
            dx, dy = round(dx), round(dy)
            # Knees and boots have different pivots. Bend only in the cloth.
            distance = 16 + dy - hy
            for j in range(distance):
                u = j / max(1, distance - 1)
                k = round(15 * u)
                sx = round((1 - u) * hx + u * dx + (-1 if s == "L" else 1) * max(0, -dy) * u * (1 - u))
                put(im, self.cuffs[s][k], sx, 117 + hy + j)
            put(im, self.shoes[s], dx, 133 + dy)

    def pose(self, name, i, override=None):
        n = COUNTS[name]
        t = i / n
        p = t * TAU
        face = "open"
        # Body sways take longer than a breath. Wrists trail the shoulders.
        breath = 0.91 * math.sin(2 * p) + 0.29 * math.sin(4 * p)
        bias = shift(i) if name == "stand" else 0
        hx = round(1.8 * bias)
        hy = 0
        dx = round(2.8 * bias)
        dy = round(-1.45 * breath)
        chest = round(-0.85 * breath)
        tilt = 0
        lift = 0
        off = [(0, 0), (0, 0)]
        hands = [(-2 * math.sin(p * 2) - 3 * bias, 0), (2 * math.sin(p * 2) - 2 * bias, 0)]
        wind = extra = 0
        if name == "stand":
            off[0] = (0, -round(2 * pulse(i, 31, 19) + pulse(i, 52, 12)))
            off[1] = (0, -round(2 * pulse(i, 99, 15)))
            if i in (28, 29, 30, 31, 32, 33, 101, 102, 103, 104, 105):
                face = "closed" if i in (30, 31, 103) else "half" if i in (29, 32, 102, 104) else "soft"
        elif name == "pout":
            u = span(i, 4, 13, 53, 68)
            face = (
                "pout"
                if 9 <= i <= 58
                else "closed"
                if i in (7, 8, 59, 60)
                else "soft"
                if i in (6, 61)
                else "open"
            )
            s = math.sin(p * 2) * u
            tilt = round(-4 * u)
            dx = round(-2 * u)
            dy = round(3 * u + 1.8 * s)
            hx = round(-1.5 * u)
            chest = round(-1.25 * u)
            hands = [(-6 * u, -3 * u), (5 * u, 4 * u)]
            off[1] = (round(2 * u), -round(5 * pulse(i, 22, 10) + 4 * pulse(i, 33, 11)))
            extra = 1.8 * u
        elif name == "peek-around":
            a = span(i, 4, 21, 27, 42)
            b = span(i, 41, 57, 66, 86)
            tilt = round(5 * a - 5 * b)
            dx = round(-3 * a + 4 * b)
            dy = round(1.65 * math.sin(p * 2))
            hx = round(dx * 0.56)
            face = (
                "left"
                if 4 < i < 36
                else "closed"
                if 36 <= i <= 39
                else "right"
                if 39 < i < 76
                else "open"
            )
            hands = [(-6 * b, 0), (8 * b, 4 * b)]
            off[0] = (-round(b), -round(3 * b))
        elif name == "hello":
            a = span(i, 2, 13, 41, 54)
            wobble = math.sin((i - 12) * TAU / 12) * a
            hands = [(-7 * a, 0), ((80 + 6 * wobble) * a, (62 + 18 * wobble) * a)]
            hx = round(-2 * a)
            dx = hx
            tilt = round(4 * a)
            dy = round(wobble * 1.5)
            face = "wink" if 12 < i < 27 else "happy" if 27 <= i < 43 else "open"
            off[1] = (round(2 * a), -round(3 * a))
            extra = 2 * a
        elif name == "stretch":
            a = span(i, 7, 24, 43, 66)
            tilt = round(4 * math.sin(p * 2) * a)
            dy = round(3 * pulse(i, 1, 13) - 2 * a + 2 * pulse(i, 54, 11))
            chest = round(-2 * a)
            hy = round(-2 * a)
            hands = [(-102 * a, -35 * a), (106 * a, 35 * a)]
            face = (
                "sleep"
                if 17 <= i < 45
                else "closed"
                if 6 <= i < 52
                else "soft"
                if 2 <= i < 57
                else "open"
            )
            extra = 2 * a
        elif name == "joy":
            a = pulse(i, 4, 16) + 0.75 * pulse(i, 23, 15)
            bend = pulse(i, 0, 8) + pulse(i, 16, 8) + pulse(i, 34, 9)
            dy = round(3 * bend)
            chest = hy = round(2 * bend)
            lift = round(4 * a)
            hands = [(-83 * a, -18 * a), (90 * a, 16 * a)]
            off = [(-round(2 * a), -round(3 * a)), (round(2 * a), -round(5 * a))]
            face = "laugh" if a > 0.35 else "happy" if 2 < i < 41 else "open"
            extra = 4 * a
        elif name.startswith("walk-"):
            sign = 1 if name == "walk-right" else -1
            off = []
            for j in range(2):
                ox, oy = feet(i / n + j * 0.5)
                off.append((ox * sign, oy))
            dy = round(-2 * abs(math.sin(p)))
            chest = hy = round(-1.8 * abs(math.sin(p)))
            dx = round(sign * 2 + math.sin(p))
            tilt = -sign * 2
            hx = round(sign + math.sin(p))
            face = "right" if sign > 0 else "left"
            wind = -sign * 5
            hands = [(-6 - 13 * math.cos(p), -4), (6 - 13 * math.cos(p), 4)]
        elif name == "lift":
            dy = round(2 * math.sin(p))
            face = "surprise"
            hands = [(-32 - 8 * math.sin(2 * p), -10), (32 - 8 * math.sin(2 * p), 10)]
            off = [(-2, -round(3 - 3 * math.sin(p * 2))), (2, -round(3 + 3 * math.sin(p * 2)))]
            extra = 4 + math.sin(p) * 2
        elif name == "sit-down":
            if i >= 9:
                return (
                    self.rest.frame(
                        "closed" if i < 11 else "soft" if i < 13 else "open",
                        0,
                        round(4 * pulse(i, 7, 7)),
                        0,
                        2 * pulse(i, 7, 7),
                    )
                    if i < n - 1
                    else self.rest.idle(0)
                )
            a = curve(i, 1, 9)
            hy = round(5 * a)
            dy = round(6 * a)
            chest = round(4 * a)
            face = "half" if 4 <= i < 7 else "closed" if i >= 7 else "open"
            off = [(-round(3 * a), -round(6 * a)), (0, 0)]
            hands = [(-16 * a, -9 * a), (16 * a, 9 * a)]
        im = blank()
        for j, side in enumerate("LR"):
            last = dx
            sign = 2 * j - 1
            for y, tile in self.locks[side]:
                r = min(1, (y - 80) / 54)
                lag = math.sin(2 * p - r * 1.6 + j * 0.6)
                sway = 2.4 * lag + 1.8 * math.sin(p - r + j)
                if name == "stand":
                    sway *= min(1, i / 12, (n - i) / 12)
                ax = round(dx * (1 - r * 0.8) + r * (wind + sign * extra + sway))
                ax = max(last - 1, min(last + 1, ax))
                last = ax
                root = -sign * round(25 * math.sin(math.radians(tilt)))
                yy = y + round((dy + root) * (1 - r * 0.85) + r * lag * min(1, i / 12, (n - i) / 12))
                if y == 80 and (dy or tilt or ax or lag and i):
                    put(im, tile.crop((0, 0, 160, 3)), ax, yy - 2)
                put(im, tile, ax, yy)
        self.lower(im, (hx, hy), off)
        if dy or chest or hy or tilt or abs(dx - hx) > 0:
            d = ImageDraw.Draw(im)
            line(d, [(81 + hx, 78 + dy), (81 + hx, 86 + chest)], INK, 11)
        if i and not (name == "sit-down" and i >= 9):
            d = ImageDraw.Draw(im)
            # Behind the arms, close the shirt and belt outline that they occluded.
            for sign in (-1, 1):
                p0 = (81 + hx + 10 * sign, 84 + chest)
                p1 = (81 + hx + 9 * sign, 99 + chest)
                p2 = (81 + hx + 13 * sign, 108 + hy)
                p3 = (81 + hx + 15 * sign, 117 + hy)
                line(d, [(81 + hx + 6 * sign, 81 + chest), p0], INK, 6)
                line(d, [p0, p1, p2, p3], INK, 3)
                line(d, [(p2[0] - sign * 2, p2[1] + 1), (p3[0] - sign * 2, p3[1])], "#bb2368", 3)
        top = 80 + chest
        for j in range(117 + hy - top):
            y = 80 + round(j * 36 / max(1, 116 + hy - top))
            put(im, self.layers["chest"].crop((0, y, 160, y + 1)), hx, top + j)
        # Turn the head on its own joint. Never scale or skew the original face.
        head = self.faces[override or face]
        put(im, rotate_at(head, tilt, (81, 76)), dx, dy)
        for j, side in enumerate("LR"):
            a, b = hands[j]
            self.sleeves(im, side, a, b, hx, chest)
        # Clean up tiny detached edge pixels before adding particles.
        if i or name != "stand":
            pixels = {(j % 160, j // 160): c for j, c in enumerate(im.getdata()) if c[3]}
            _, loose = main_piece(pixels)
            assert len(loose) < 20, (name, i, len(loose))
            for xy in loose:
                im.putpixel(xy, (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if name == "hello":
            star(d, 134, 54, round(6 * pulse(i, 11, 18) + 5 * pulse(i, 29, 15)), "#ffcb42")
            star(d, 142, 44, round(4 * pulse(i, 18, 15)), LIGHT)
        if name == "joy":
            for k in range(3):
                w = span(i, 4 + 3 * k, 11 + 3 * k, 18 + 3 * k, 33 + 3 * k)
                if w:
                    heart(d, 126 + 7 * k, round(77 - i * 0.88 - k * 8), max(1, round(6 * w)))
        if lift:
            raised = blank()
            put(raised, im, 0, -lift)
            im = raised
        return im


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    hero = Standing()
    starts = {}
    frames = []
    # Only the approved base style is eligible for this comparison build.
    for name, count in COUNTS.items():
        starts[name] = dict(start=len(frames), frames=count)
        for i in range(count):
            im = hero.pose(name, i)
            x, y, r, b = im.getbbox()
            assert min(x, y, 160 - r, 160 - b) > 0, (name, i)
            if name in ("stand", "pout", "hello", "walk-left", "walk-right", "stretch", "peek-around"):
                assert b == 153, (name, i, b)
            frames.append(im)
    assert frames[0].tobytes() == hero.art.tobytes()
    assert frames[starts["sit-down"]["start"] + 15].tobytes() == hero.rest.idle(0).tobytes()
    layout = pack(OUT / "stand.png", frames, 24)
    spec = dict(cols=layout["cols"], clips=starts)
    (OUT / "stand.json").write_text(json.dumps(spec), encoding="utf-8")
    with Image.open(OUT / "stand.png") as atlas:
        for i, cel in enumerate(frames):
            x, y = 160 * (i % 24), 160 * (i // 24)
            assert atlas.crop((x, y, x + 160, y + 160)).convert("RGBA").tobytes() == cel.tobytes()
    print("Blue prototype:", len(frames), "verified cells. Neutral pose exactly matches the reference.")


if __name__ == "__main__":
    build()
