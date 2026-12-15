"""D1 at native desktop resolution. The HTML uses 80 logical units at 2x.
Every outfit has the same joints, the same timing and its own artwork throughout.
"""
import math
import os
from PIL import Image, ImageDraw

from .acting import (
    DETAIL,
    INK,
    LIGHT,
    PINK,
    arm,
    blank,
    bubble,
    dot,
    expression,
    line,
    pulse,
    span,
    star,
)
from .rig import HERE
from .flight import mount
from .g1 import LENGTH, SidePose

FPS, N = 24, 48
FACES = ("open", "half", "closed", "left", "right", "happy", "taunt", "angry", "soft", "low")
SKINS = dict(
    classic="Classic",
    elf="Ambitious Elf",
    heartseeker="Heartseeker",
    star="Star Guardian",
    crimson="T1 Jinx",
    firecracker="Firecracker",
)
# name: (frames, trigger, loop). The first and last pose meet the seated loop.
CLIPS = dict(
    wink=(50, "hover", False),
    bubble=(72, "ambient", False),
    laugh=(60, "theme", False),
    kick=(34, "click", False),
    doze=(108, "sleep", True),
    fire=(LENGTH, "fire", False),
    ride=(36, "ride", True),
)
RIDE = (144, 96, 38, 0)


def part(x, y):
    if y < 80:
        return "head"
    if x < (69 if y < 90 else 64 if y < 100 else 58 if y < 106 else 54 if y < 130 else 56):
        return "left"
    if x >= (104 if y < 93 else 106 if y < 100 else 110 if y < 109 else 116 if y < 125 else 105):
        return "right"
    if y >= 120:
        return "bootL" if x <= 80 else "bootR"
    return "body"


def put(im, layer, x=0, y=0):
    im.paste(layer, (round(x), round(y)), layer)


def head_bob(i):
    a = math.tau * i / N
    return round(1.45 * math.sin(a) - 0.32 * math.sin(a * 2))


class Doll:
    def __init__(self, skin):
        self.skin = skin
        self.g1 = SidePose(skin)
        self.tint = DETAIL[skin][3]
        art = Image.open(os.path.join(HERE, "stills", "hd", skin + ".png")).convert("RGBA")
        self.tone = art.getpixel((84, 57))
        layers = {k: blank() for k in ("left", "right", "bootL", "bootR", "body", "head")}
        for y in range(160):
            for x in range(160):
                c = art.getpixel((x, y))
                if c[3]:
                    layers[part(x, y)].putpixel((x, y), c)
        self.layers = layers
        if skin == "elf":
            # The outside of this braid travels with the hair, not the vest.
            layers["left"].putpixel((64, 90), layers["body"].getpixel((64, 90)))
            layers["body"].putpixel((64, 90), (0, 0, 0, 0))
        self.top = layers["head"].getbbox()[1]
        self.boots = [layers[k].crop((0, 120, 160, 160)) for k in ("bootL", "bootR")]
        # A two-pixel overlap inside the collar lets the head nod without a seam.
        self.torso = {}
        for mask in range(4):
            body = layers["body"].copy()
            bd = ImageDraw.Draw(body)
            if mask & 1:
                bd.polygon(
                    [(48, 84), (76, 84), (76, 94), (73, 101), (67, 108), (64, 115), (49, 115)],
                    (0, 0, 0, 0),
                )
                line(bd, [(78, 91), (74, 101), (65, 113)], INK, 3)
            if mask & 2:
                bd.polygon(
                    [(96, 84), (119, 84), (119, 115), (103, 115), (97, 100), (95, 96)], (0, 0, 0, 0)
                )
                line(bd, [(94, 91), (97, 102), (103, 114)], INK, 3)
            self.torso[mask] = body
        self.heads = {}
        for face in FACES + ("wink", "laugh", "giggle", "chew", "blow", "surprise", "sleep", "squeeze"):
            h = layers["head"].copy()
            put(h, expression(skin, face, self.tone))
            self.heads[face] = h.crop((0, 0, 160, 80))
        self.cords = []
        for key in ("left", "right"):
            img = layers[key]
            sections = [(y, min(155, y + 4)) for y in range(80, 155, 4)]
            self.cords.append([(y, img.crop((0, y, 160, end))) for y, end in sections])

    def hair(self, im, a, nod, flick):
        for j, bands in enumerate(self.cords):
            side = 2 * j - 1
            prev = 0
            for y, strip in bands:
                r = min(1.0, (y - 80) / 54)
                wave = 4.6 * math.sin(a - 1.5 * r + j * 0.64) + side * (
                    1.35 * math.sin(2 * a - r) + flick
                )
                dx = max(prev - 1, min(prev + 1, round(wave * r)))
                prev = dx
                put(im, strip, dx, y + nod)

    def legs(self, im, a, kick):
        # Boot tips trace arcs. Only the stocking above the cuff changes length.
        for j, shoe in enumerate(self.boots):
            theta = a - j * 0.38
            swing = (1 - math.cos(theta)) * 0.5
            dy = round((1 - 2 * j) * (5 * swing + kick))
            dx = round((2 * j - 1) * (1.7 * math.sin(theta) + 0.32 * kick))
            if dy > 0:
                for k in range(dy):
                    put(im, shoe.crop((0, 0, 160, 1)), dx * (k + 1) / (dy + 1), 120 + k)
            put(im, shoe, dx, 120 + dy)

    def frame(self, face, a, lift=0, kick=0, flick=0, gesture="", amount=0, bob=0, hop=0, riding=False):
        im = blank()
        nod = max(2 - self.top, round(lift))
        if not riding:
            self.hair(im, a, nod, flick)
        self.legs(im, a, kick)
        mask = 0 if amount < 0.04 else {"peace": 1, "cup": 3, "carry": 3, "wave": 2}.get(gesture, 0)
        gesture_mask = mask
        if self.skin == "elf":
            mask = 3
        body = self.torso[mask]
        if nod < 0:
            put(
                im,
                body.crop((0, 80, 160, 82)).resize((160, 2 - nod), Image.Resampling.NEAREST),
                0,
                80 + nod,
            )
        put(im, body)
        put(im, self.heads[face], 0, nod)
        d = ImageDraw.Draw(im)
        for bit, side in [(1, -1), (2, 1)]:
            if mask & bit:
                arm(d, self.skin, self.tone, side, amount if gesture_mask & bit else 0, gesture, bob, nod, im)
        if hop:
            raised = blank()
            put(raised, im, 0, -min(round(hop), self.top + nod - 1))
            im = raised
        return im

    def idle(self, i, face="open"):
        a = math.tau * i / N
        im = self.frame(face, a, head_bob(i))
        # A travelling pinpoint of light on the fringe / accessory, once per breath.
        xy = dict(
            classic=(55, 31),
            elf=(111, 30),
            heartseeker=(108, 31),
            star=(60, 24),
            crimson=(81, 15),
            firecracker=(115, 35),
        )[self.skin]
        star(ImageDraw.Draw(im), xy[0], xy[1] + head_bob(i), 4 * pulse(i, 14, 10), self.tint)
        return im

    def pose(self, clip, i):
        n = CLIPS[clip][0]
        a = math.tau * i / (n - 1)
        if clip == "fire":
            return self.g1.draw(self, i)
        if clip == "ride":
            return self.ride(i, math.tau * i / n)
        if i in (0, n - 1) and clip != "doze":
            return self.idle(0)
        f = "open"
        g = ""
        amt = nod = kick = flick = bob = hop = 0
        if clip == "wink":
            amt = span(i, 2, 12, 34, 46)
            nod = 2 * pulse(i, 1, 7) - 2 * pulse(i, 7, 11)
            kick = 3 * math.sin((i - 8) * 0.43) * amt
            g, bob = "peace", round(2 * math.sin((i - 9) * 0.43))
            flick = 5 * pulse(i, 7, 16)
            f = "wink" if 10 <= i < 34 else "soft" if 7 <= i < 38 else "open"
        elif clip == "laugh":
            amt = span(i, 2, 13, 44, 56)
            beat = amt * math.sin((i - 11) * math.tau / 11)
            nod, kick, flick = 2.5 * beat, 3 * beat, 3 * amt - 2 * beat
            g, bob = "cup", round(nod)
            f = "giggle" if beat > 0.4 else "laugh" if amt > 0.6 else "happy" if amt else "open"
        elif clip == "kick":
            amt = span(i, 0, 5, 24, 33)
            beat = math.sin(i * math.tau / 11)
            nod, kick, flick = -1.6 * beat * amt, (beat * 4 + 1) * amt, (3 - 3 * beat) * amt
            hop = 4 * pulse(i, 2, 9) + 2 * pulse(i, 13, 9)
            f = "happy" if 3 <= i < 26 else "soft" if 2 <= i < 29 else "open"
        elif clip == "bubble":
            nod = pulse(i, 4, 7) + pulse(i, 10, 7) - 2 * span(i, 29, 42, 43, 47) + 2 * pulse(i, 46, 6)
            flick = 6 * pulse(i, 42, 13)
            f = (
                "open"
                if i < 3 or i >= 61
                else "chew"
                if i < 14 and i % 6 < 4
                else "soft"
                if i < 14
                else "blow"
                if i < 43
                else "squeeze"
                if i < 47
                else "surprise"
                if i < 55
                else "closed"
                if i < 58
                else "soft"
            )
            hop = 3 * pulse(i, 42, 8)
        elif clip == "doze":
            a = math.tau * i / n
            nod = 4 * span(i, 4, 52, 62, 70) + 1.3 * math.sin(2 * a) - pulse(i, 68, 9)
            kick = 2 * pulse(i, 65, 14)
            f = (
                "half"
                if i < 6 or i >= 98
                else "low"
                if i < 11 or i >= 92
                else "sleep"
                if i < 66
                else "surprise"
                if i < 75
                else "open"
                if i < 84
                else "half"
            )
        if clip == "doze":
            if i<2 or i>=n-3:f="open"
            elif i<4 or i>=n-5:f="soft"
            a=math.tau*i/(n-1)
        im = self.frame(f, a, nod, kick, flick, g, amt, bob, hop)
        d = ImageDraw.Draw(im)
        if clip == "wink":
            for j, (x, y, r) in enumerate([(126, 55, 9), (140, 43, 5), (133, 68, 4), (38, 51, 5)]):
                phase = pulse(i, 10 + j * 3, 15) + pulse(i, 26 + j * 2, 10)
                star(d, x, y - round(phase * 4), phase * r, "#ffa927" if j % 2 == 0 else self.tint)
        elif clip == "laugh":
            for side in (-1, 1):
                for j in range(3):
                    t = ((i - 10 - j * 1.8) % 13) / 13
                    x, y = round(82 + side * (47 + t * 11)), round(72 + j * 7 + (j - 1) * 6 * t)
                    if 10 <= i < 48 and t < 0.73:
                        line(d, [(x, y), (x + side * 5, y + (j - 1) * 2)], "#e58024", 3)
                        line(d, [(x, y), (x + side * 4, y + (j - 1) * 2)], "#ffe55c", 2)
        elif clip == "bubble":
            bubble(d, i, 85, 69 + round(nod), self.tint)
        elif clip == "doze":
            for start in (8, 24, 40):
                t = (i - start) / 31
                if 0 < t < 1:
                    x, y = round(122 + 17 * t + 3 * math.sin(t * math.tau)), round(48 - 34 * t)
                    r = round(2 + 6 * math.sin(t * math.pi))
                    pts = [(x - r // 2, y), (x + r // 2, y), (x - r // 2, y + r), (x + r // 2, y + r)]
                    line(d, pts, INK, 4)
                    line(d, pts, "#ceceff", 2)
        return im

    def ride(self, i, a, ready=1):
        # Wide logical frame with two independent chains streaming in the wind.
        im = blank((RIDE[0] * 2, RIDE[1] * 2))
        dx = RIDE[2] * 2
        wind = 2 * math.sin(a * 2)
        lift = round(1.6 * math.sin(a))
        for j, anchor in enumerate([(60, 81), (100, 76)]):
            # A string of hinged, overlapping links with delayed vertical motion.
            for k in range(10, -1, -1):
                col = {
                    "classic": "#076ef8",
                    "heartseeker": "#ff88bb",
                    "elf": "#ffbc43",
                    "crimson": "#8c1548",
                    "star": "#ed1850",
                    "firecracker": "#ef2036",
                }[self.skin]
                if k == 10 and self.skin == "firecracker":
                    col = "#372545"
                u = dx + anchor[0] - k * (9 if not j else 11)
                v = (
                    anchor[1]
                    + lift
                    + round(
                        (3 + 7 * k / 10) * math.sin(a * 2 - k * 0.48 + j * 2) - k * (1 if j == 0 else 3)
                    )
                )
                if ready < 1:
                    bend = (1 - ready) * (1.22 if not j else 2.34)
                    du, dv = u - dx - anchor[0], v - anchor[1] - lift
                    reach = 1 - (.22 if not j else .37) * (1 - ready)
                    u = round(dx + anchor[0] + (du * math.cos(bend) + dv * math.sin(bend)) * reach)
                    v = round(anchor[1] + lift + (dv * math.cos(bend) - du * math.sin(bend)) * reach)
                d = ImageDraw.Draw(im)
                c = DETAIL[self.skin][2] if k in (4, 9) else col
                if k == 10:
                    tip = [(u, v), (u - 7, v - 2), (u - 10, v - 7), (u - 8, v - 10)]
                    line(d, tip, INK, 10)
                    line(d, tip, c, 6)
                dot(d, u, v, 8, INK)
                dot(d, u, v, 6, c)
                shadow = {
                    "classic": "#0246bd",
                    "heartseeker": "#da4890",
                    "elf": "#c37729",
                    "crimson": "#540d3f",
                    "star": "#9c0a40",
                    "firecracker": "#9c0d2b",
                }[self.skin]
                d.arc((u - 6, v - 6, u + 6, v + 6), 15, 120, shadow, 2)
                if self.skin == "crimson" and k % 2 == 0:
                    line(d, [(u - 2, v - 6), (u + 2, v + 6)], PINK, 3)
                dot(d, u - 2, v - 3, 2, DETAIL[self.skin][3] if k not in (4, 9) else LIGHT)
        prop = mount(self.skin, i, CLIPS["ride"][0])
        if ready > .035:
            w, h = max(1, round(prop.width * ready)), max(1, round(prop.height * ready))
            put(im, prop if ready >= .999 else prop.resize((w, h), 0),
                round((prop.width - w) * .5), round((prop.height - h) * .73))
        state = "happy" if 14 <= i < 24 else "soft" if 13<=i<14 or 24<=i<25 else "open"
        if ready < .5:
            state = "closed"
        amt = ready * span(i, 3, 10, 25, 32)
        pose = self.frame(state, a, lift, 2 * math.sin(a), 0, "wave", amt, round(wind), riding=True)
        put(im, pose, dx, 0)
        return im
