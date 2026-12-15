"""Card-to-card choreography. All coordinates are relative to the seated D1 pose.
The alpha sprites and the path are kept separate so one clip works for any two cards.
Run python -B tools/jinx-sprite/travel.py to rebuild the three motion atlases.
"""
import json
import math

from PIL import Image, ImageDraw

import cast_e
from acting import ARM_LINK, DETAIL, INK, LIGHT, PINK, blank, curve, dot, heart, line, pulse, span, star
from atlas import DEST, pack
from cast_d import Doll, FPS, SKINS, put
from rig import image_of, main_piece

LOOKS = {**SKINS, "chunky": "Chunky"}
# frame count, last contact before leaving, first contact on arrival, cell size
CLIPS = {
    "parachute": (84, 8, 66, (240, 288)),
    "jump-down": (40, 8, 27, (224, 208)),
    "jump-up": (44, 10, 31, (224, 208)),
}
# canopy panels: rich mid, dark, light, contrasting mid, dark, light, edging
SILK = {
    "classic": ("#126aff", "#233592", "#58e5ff", "#ff3986", "#b51b67", "#ffadd8", "#ffe36d"),
    "elf": ("#ec2241", "#9c153a", "#ff7c6b", "#139871", "#14554e", "#79e8b3", "#fff8df"),
    "heartseeker": ("#ff68ac", "#c82268", "#ffb7d8", "#8a337d", "#542153", "#cf75b6", "#ffdb6b"),
    "star": ("#683ba4", "#3f246f", "#b89afd", "#e41a54", "#981343", "#ff7381", "#fff0bb"),
    "crimson": ("#2f315e", "#211d40", "#7883ba", "#da164f", "#921445", "#ff83a7", "#ffd474"),
    "firecracker": ("#ed202f", "#971736", "#ff7954", "#ffba38", "#cc621d", "#fff38c", "#fff0ac"),
}
GOLD = "#ffbf42"


def point(x, y):
    return round(x), round(y)


def mix(a, b, t):
    return a + (b - a) * t


def progress(name, i):
    """Return horizontal and vertical displacement fractions and native-pixel offsets.
    The two jumps follow ballistic arcs with different takeoff speeds. The deceleration
    at canopy inflation precedes a slower pendulum swing in the glide.
    """
    _, launch, land, _ = CLIPS[name]
    t = min(1.0, max(0.0, (i - launch) / (land - launch)))
    if name == "parachute":
        # Accelerate through the free fall, then brake smoothly over 8 frames.
        # Integrate the velocity so opening the canopy does not jump in space.
        a, b = 0.21, 0.36
        v, slow = 3.05, 0.83
        dt = max(0.0, min(t, b) - a)
        y = (
            0.5 * v * min(t, a) ** 2 / a
            + v * dt
            - (v - slow) * dt * dt / (2 * (b - a))
            + slow * max(0, t - b)
        )
        total = v * a / 2 + (v + slow) * (b - a) / 2 + slow * (1 - b)
        return [
            round(curve(t), 5),
            round(y / total, 5),
            round(19 * math.sin(3 * math.pi * t) * math.sin(math.pi * t)),
            round(-7 * math.sin(math.pi * t)),
        ]
    # Compress travel distance at the crest, independently of card spacing.
    u = t * t if name == "jump-down" else 1 - (1 - t) ** 2
    arc = (41 if name == "jump-down" else 51) * 4 * t * (1 - t)
    return [round(t, 5), round(u, 5), 0, round(-arc, 2)]


def crest(d, skin, x, y, s):
    """Embroidered badge on the centre gore."""
    r = round(13 * s)
    if r < 5:
        return
    dot(d, x, y, r + 2, INK)
    dot(d, x, y, r + 1, SILK[skin][-1])
    dot(d, x, y, r, "#352554" if skin != "elf" else "#177157")
    if skin == "classic":
        for sign in (-1, 1):
            off = round(r * 0.54)
            line(d, [(x - off, y - sign * off), (x + off, y + sign * off)], PINK, 4)
            line(d, [(x - off, y - sign * off - 1), (x + off, y + sign * off - 1)], LIGHT, 1)
    if skin == "heartseeker":
        heart(d, x, y + 1, r * 0.8, "#ff4797")
    if skin == "crimson":
        for k in (-1, 1):
            for j in range(3):
                x1 = x + k * (4 + j)
                d.line((x1, y - 5 + 4 * j, x + k * (r - 1 - 2 * j), y - 5 + 4 * j), LIGHT, 2)
        star(d, x, y, round(0.7 * r), "#ff356e")
    if skin == "elf":
        for j in range(6):
            a = j * math.tau / 6
            d.line((x, y, x + round((r - 2) * math.cos(a)), y + round((r - 2) * math.sin(a))), LIGHT, 2)
        dot(d, x, y, 3, GOLD)
    if skin == "star":
        pts = []
        for n in range(10):
            a = n * math.pi / 5 - math.pi / 2
            length = r * (0.9 if not n % 2 else 0.45)
            pts.append(point(x + length * math.cos(a), y + length * math.sin(a)))
        d.polygon(pts, GOLD)
        dot(d, x, y, 3, LIGHT)
    if skin == "firecracker":
        for j in range(5):
            a = j * math.tau / 5
            dot(d, x + math.cos(a) * r * 0.49, y + math.sin(a) * r * 0.49, round(r * 0.31), LIGHT)
        dot(d, x, y, 3, "#31dba3")


def canopy(im, skin, origin, hands, amount, phase):
    if amount <= 0.01:
        return
    d = ImageDraw.Draw(im)
    pal = SILK[skin]
    sway = math.sin(phase)
    cx = origin[0] + 80 + round(11 * sway * amount)
    # First the pilot chute travels up, then the scalloped canopy fills.
    radius = max(3, round((96 + 2 * math.cos(phase * 2)) * amount))
    tall = max(6, round(61 * (amount**0.65)))
    base = origin[1] + round(31 - 52 * amount + 2 * math.cos(phase))
    top = base - tall
    tilt = round(5 * math.sin(phase + 0.5) * amount)

    def edge(u):
        return point(cx + radius * u, base + tilt * u)

    for j in range(8):
        u = (2 * j / 7) - 1
        x, y = edge(u)
        grip = hands[int(j >= 4)]
        if amount < 0.25:
            grip = (origin[0] + 80, origin[1] + 35)
        line(d, [(x, y), grip], INK, 3 if j in (0, 7) else 2)
        if j in (0, 7):
            line(d, [(x, y), grip], pal[6], 1)
        elif j in (1, 6):
            d.line((x, y, *grip), "#947892", 1)
    for off in range(-radius, radius + 1):
        u = off / radius
        x, y = edge(u)
        panel = min(6, int((1 + u) * 3.5))
        part = (1 + u) * 3.5 - panel
        dome = y - round(tall * math.sqrt(max(0, 1 - u * u)))
        dip = round(8 * amount * math.sin(part * math.pi))
        bottom = y - dip
        # Curving seams converge towards the crown.
        for h in range(dome - 2, bottom + 3):
            v = max(0, min(1, (h - dome) / max(1, bottom - dome)))
            lane = 3.5 + 3.5 * u * (1 + 0.38 * (1 - v) ** 2)
            f = lane - math.floor(lane)
            stripe = 3 if math.floor(lane) % 2 == 0 else 0
            color = pal[stripe]
            if h < dome or h > bottom or abs(off) >= radius - 1:
                color = INK
            elif bottom - h <= 2:
                color = pal[6]
            elif bottom - h <= 6 or f < 0.08 or f > 0.90 or v > 0.79:
                color = pal[stripe + 1]
            elif 2 <= h - dome <= 5 or (0.19 < f < 0.4 and 0.18 < v < 0.49):
                color = pal[stripe + 2]
            d.point((x, h), color)
    if amount > 0.58:
        for j in range(8):
            x, y = edge(j * 2 / 7 - 1)
            dot(d, x, y, 3, INK)
            dot(d, x, y, 1, pal[6])
        crest(d, skin, cx, round(top + tall * 0.52), min(amount, 1))
        for sign in (-1, 1):
            x = cx + round(sign * radius * 0.58)
            star(
                d,
                x,
                top + round(0.62 * tall) + sign * round(0.58 * tilt),
                round((5 + 1.5 * math.sin(phase + sign)) * amount),
                LIGHT,
            )
        dot(d, cx, top - 2, 4, INK)
        dot(d, cx, top - 3, 2, pal[6])


def pose_arm(clip, i, side, origin, chunky, nod, lean):
    """Two short links. The wrist follows a circular sweep instead of growing
    longer as the hand reaches a target. Keep the elbow outside the rib cage."""
    _, launch, land, _ = CLIPS[clip]
    x, y = origin
    up = clip == "jump-up"
    canopy = clip == "parachute"
    rise = span(i, launch - 3, launch + (10 if canopy else 6), land - 4, land + 5)
    lift = span(i, launch - 1, launch + 5, land - 2, land + 3)
    if canopy:
        rise = span(i, launch - 3, 20, land - 1, land + 7)
        target = -34 + 4 * math.sin(i * 0.18 + side)
        bend = 67 + 7 * math.sin(i * 0.18 + side)
    elif up:
        target = (
            -57 + 35 * curve(i, launch + 10, land) if side > 0 else 34 - 44 * curve(i, launch + 6, land)
        )
        bend = 40 if side > 0 else 53
    else:
        target = -12 + side * 10 + 8 * math.cos((i - launch) * 0.29)
        bend = 46 + 9 * side
    if chunky:
        target += 9
    # Positive angles point down. At rest the fingertips are level with the seat.
    rest = 64 if not chunky else 47
    axis = math.radians(mix(rest, target, rise))
    fold = math.radians(mix(12, bend, rise))
    sx = x + round(84.5 + side * 11.5 + lean * 0.38)
    sy = y + (99 if chunky else 85) + round(nod * 0.33 - 2 * lift)
    radius = ARM_LINK - 1 if chunky else ARM_LINK
    upper = axis + fold * 0.5
    lower = axis - fold * 0.5
    ex = sx + side * radius * math.cos(upper)
    ey = sy + radius * math.sin(upper)
    hx = ex + side * radius * math.cos(lower)
    hy = ey + radius * math.sin(lower)
    return (sx, sy), point(ex, ey), point(hx, hy)


def arm(d, skin, tone, joints, side, gesture):
    shoulder, elbow, hand = joints
    x, y = hand
    glove, trim, _, _ = DETAIL[skin]
    wrist = point(mix(x, elbow[0], 0.49), mix(y, elbow[1], 0.49))
    # Solid silhouette first. One warm shadow and a small reflected highlight
    # make the arms read with the same weight as the original seated art.
    line(d, joints, INK, 13)
    line(d, joints, "#e69387", 9)
    line(d, [(u, v - 1) for u, v in joints], tone, 7)
    if skin in ("crimson", "star", "heartseeker"):
        start = point(mix(shoulder[0], elbow[0], 0.55), mix(shoulder[1], elbow[1], 0.55))
        line(d, [start, elbow, wrist], glove, 8)
        line(d, [(start[0], start[1] - 2), (elbow[0], elbow[1] - 2)], trim, 2)
    elif skin == "classic" and side > 0:
        line(d, [shoulder, elbow, wrist], "#931651", 9)
        for t in (0.22, 0.82):
            u, v = point(mix(shoulder[0], elbow[0], t), mix(shoulder[1], elbow[1], t))
            dot(d, u, v, 3, PINK)
    elif side < 0 and skin in ("classic", "firecracker"):
        col = "#709bdb" if skin == "classic" else "#69ad44"
        px, py = point(mix(shoulder[0], elbow[0], 0.55), mix(shoulder[1], elbow[1], 0.55))
        line(d, [(px - 3, py - 1), (px, py + 1), (px + 2, py - 2)], col, 3)
    # Cuff perpendicular to the forearm, leaving a narrow glint at its seam.
    wx, wy = wrist
    ax, ay = hand[0] - elbow[0], hand[1] - elbow[1]
    norm = math.hypot(ax, ay)
    u, v = point(-ay / norm * 3, ax / norm * 3)
    ends = [(wx - u, wy - v), (wx + u, wy + v)]
    line(d, ends, INK, 9)
    line(d, ends, trim if skin == "elf" else glove, 6)
    dot(d, wx - 1, wy - 2, 1, trim)
    # One mitten silhouette with a separate thumb, even on the small site view.
    shadow = "#a9093e" if skin == "elf" else "#e68d82"
    flesh = glove if skin == "elf" else tone
    dots = [(x, y, 5), (x - side * 3, y + 1, 3)]
    if gesture == "spread":
        dots = [(x, y, 5), (x + side * 3, y - 1, 4), (x - side, y - 4, 2)]
    if gesture == "reach":
        dots = [(x, y, 5), (x + 1, y - 3, 4), (x - 4, y, 2)]
    for px, py, r in dots:
        dot(d, px, py, r + 2, INK)
    for px, py, r in dots:
        dot(d, px, py, r, shadow)
    for px, py, r in dots:
        dot(d, px, py - 1, r - 1, flesh)
    if gesture == "grip":
        d.line((x - 2, y + 2, x + 2, y + 2), shadow, 1)
    d.line((x - 2, y - 3, x, y - 3), LIGHT if skin != "elf" else "#ff9c89", 1)


def plait(layer, chunky):
    """Segment at plait joints, retaining the original ribbon, bands and curled ends."""
    # The original arm mask grazes the outer edge of two plaits. Do not carry
    # isolated sleeve pixels away with the hair during the jump.
    raw = {(k % 160, k // 160): c for k, c in enumerate(layer.getdata()) if c[3]}
    _, strays = main_piece(raw)
    if strays:
        layer = layer.copy()
        for p in strays:
            layer.putpixel(p, (0, 0, 0, 0))
    cuts = [102, 111, 121, 131, 153] if chunky else [80, 89, 99, 109, 120, 132, 155]
    links = []
    for y, y2 in zip(cuts, cuts[1:]):
        strip = layer.crop((0, y, 160, y2))
        l, _, r, _ = strip.getbbox()
        pivot = ((l + r) // 2, y)
        part = layer.crop((l - 2, max(cuts[0], y - 2), r + 2, y2))
        links.append((pivot, part, (pivot[0] - l + 2, y - max(cuts[0], y - 2))))
    return links


def swing_chain(im, links, origin, side, spread, phase, lag):
    """Forward kinematics with a softer, later turn at each successive joint."""
    x0, y0 = links[0][0]
    x = origin[0] + x0
    y = origin[1] + y0
    for j, ((u, v), part, (px, py)) in enumerate(links):
        angle = side * (spread * (0.56 + 0.11 * j) + 0.13 * math.sin(phase - j * 0.56) * lag)
        c, s = math.cos(angle), math.sin(angle)
        if abs(angle) < 0.02:
            put(im, part, x - px, y - py)
        else:
            # Rotate individual rigid links with pixel snapping about the knot.
            box = blank((80, 80))
            put(box, part, 40 - px, 40 - py)
            rotated = box.rotate(math.degrees(angle), resample=Image.Resampling.NEAREST)
            put(im, rotated, x - 40, y - 40)
        if j + 1 < len(links):
            nx, ny = links[j + 1][0]
            x += (nx - u) * c + (ny - v) * s
            y += (ny - v) * c - (nx - u) * s


class Actor:
    def __init__(self, name):
        self.chunky = name == "chunky"
        self.skin = "classic" if self.chunky else name
        if self.chunky:
            self.rest = image_of(cast_e.REST, 2)
            self.heads = {face: image_of(cast_e.face(face), 2) for face in cast_e.FACES}
            self.tone = cast_e.SKIN
            layers = {k: image_of(v, 2) for k, v in cast_e.PARTS.items()}
            self.torso = layers["body"].copy()
            d = ImageDraw.Draw(self.torso)
            d.polygon([(0, 96), (70, 96), (63, 121), (55, 134), (0, 134)], (0, 0, 0, 0))
            d.polygon([(99, 96), (160, 96), (160, 136), (110, 136)], (0, 0, 0, 0))
            self.boots = [layers["boot_l"], layers["boot_r"]]
            cords = [layers["braid_l"], layers["braid_r"]]
        else:
            doll = Doll(name)
            self.rest = doll.idle(0)
            self.heads = doll.heads
            self.tone = doll.tone
            self.torso = doll.torso[3]
            self.body = doll.torso[0]
            self.boots = [doll.layers["bootL"], doll.layers["bootR"]]
            cords = [doll.layers["left"], doll.layers["right"]]
        self.chunk_body = self.torso.copy()
        if self.chunky:
            # The shoulders and hair knots in E1 share pixels with the seated arms.
            # Rebuild their outline for arms raised above the head.
            d = ImageDraw.Draw(self.chunk_body)
            d.polygon([(0, 95), (75, 95), (73, 112), (65, 120), (63, 128), (0, 145)], (0, 0, 0, 0))
            d.polygon([(94, 95), (160, 95), (160, 145), (103, 131), (98, 117), (94, 113)], (0, 0, 0, 0))
            d.rectangle((56, 125, 115, 147), (0, 0, 0, 0))
            line(d, [(75, 98), (74, 112), (67, 122)], INK, 5)
            line(d, [(93, 99), (95, 113), (102, 123)], INK, 5)
            d.rectangle((68, 116, 100, 126), INK)
            d.rectangle((71, 119, 97, 122), "#b12863")
            d.rectangle((81, 118, 87, 123), GOLD)
        elif self.skin == "classic":
            ImageDraw.Draw(self.chunk_body).rectangle((48, 108, 119, 126), (0, 0, 0, 0))
        self.chains = [plait(cord, self.chunky) for cord in cords]
        self.glow = DETAIL[self.skin][3]

    def draw(self, name, i):
        length, start, land, size = CLIPS[name]
        x, y = size[0] // 2 - 80, size[1] - 176
        im = blank(size)
        t = i - start
        end = i - land
        if i == 0 or i == length - 1:
            put(im, self.rest, x, y)
            return im
        up = name == "jump-up"
        silk = name == "parachute"
        phase = t * 0.187
        air = span(i, start - 2, start + 5, land - 2, land + 4)
        flying = span(i, start, start + 7, land - 2, land + 7)
        spread = span(i, land - 11, land + 1, land + 2, land + 11)
        # The body compresses around the planted hands, the hair carries on after
        # touchdown. The top and bottom of each arc have different silhouettes.
        prep = pulse(i, 0, start + 1)
        sink = pulse(end, -1, 7)
        lift = pulse(end, 5, 7)
        nod = round((9 if up else 6) * prep + 8 * sink - 2 * lift - air * (3 if up else 1))
        lean = round(
            (2 if up else 4) * prep
            + air * (4 if up else 2)
            + flying * (math.sin(phase) * 3 if silk else 0)
        )
        if silk:
            fullness = span(i, 12, 23, land - 1, land + 10) + 0.06 * pulse(i, 20, 9)
            flare = 0.22 * air + 0.53 * pulse(i, 10, 19) + 0.23 * spread
            nod += round(3 * pulse(i, 19, 10))
        elif up:
            flare = -0.06 * air + 0.61 * span(i, start + 9, land - 5, land, land + 9)
        else:
            flare = 0.10 * air + 0.80 * span(i, start + 4, land - 4, land, land + 9)
        flare += 0.15 * prep - 0.11 * lift
        if i < start - 1:
            face = "half" if prep > 0.45 else "open"
        elif end >= 0:
            face = "closed" if end < 4 else "happy" if end < 9 else "open"
        elif silk:
            face = "surprise" if t < 11 else "closed" if t < 15 else "happy" if 22 < t < 40 else "open"
        elif up:
            face = "wink" if 5 < t < 16 else "open" if t < 18 else "happy"
        else:
            face = "surprise" if t < 6 else "laugh" if t < 15 else "open"
        if self.chunky:
            face = {"surprise": "open", "laugh": "happy", "wink": "taunt"}.get(face, face)
        arms = [pose_arm(name, i, s, (x, y), self.chunky, nod, lean) for s in (-1, 1)]
        hands = [a[2] for a in arms]
        if silk:
            canopy(im, self.skin, (x, y), hands, fullness, phase)
        active = start - 2 <= i <= land + 5
        for side, chain in zip((-1, 1), self.chains):
            if self.chunky and active:
                d = ImageDraw.Draw(im)
                knot = [
                    (x + lean + 82 + side * 25, y + nod + 84),
                    (x + lean + 82 + side * 32, y + nod + 95),
                    (x + lean + chain[0][0][0], y + nod + 103),
                ]
                line(d, knot, INK, 16)
                line(d, knot, "#086eff", 9)
                dot(d, *knot[1], 5, "#0648ce")
            swing_chain(im, chain, (x + lean, y + nod), side, flare, phase + side * 0.7, flying)
        d = ImageDraw.Draw(im)
        # Offset lower legs about separate knees. Long stockings stay connected
        # throughout the tuck, foot extension and braking kick.
        for side, boot in zip((-1, 1), self.boots):
            if up:
                reach = (0 if side > 0 else 7) * air + 3 * spread
                extension = (2 if side > 0 else -9) * air - 4 * sink
            elif silk:
                reach = air * (3 + 2 * side * math.sin(0.30 * t))
                extension = air * 4 * side * math.cos(0.32 * t) - 4 * sink
            else:
                reach = air * (8 + side * 4 * math.cos(0.21 * t))
                extension = air * (-4 + 6 * side * math.sin(0.23 * t)) - 4 * sink
            dx = round(side * reach)
            dy = round(extension - 2 * prep)
            knee_x = x + (70 if side < 0 else 91)
            knee_y = y + (131 if self.chunky else 120)
            if active and self.skin == "classic":
                start_knee = (x + (77 if side < 0 else 91), y + (122 if self.chunky else 107))
                bottom = (knee_x + dx, knee_y + dy + 5)
                line(d, [start_knee, bottom], INK, 22 if self.chunky else 20)
                line(d, [start_knee, bottom], "#b52767", 15)
                line(d, [(start_knee[0] - 3, start_knee[1]), (bottom[0] - 3, bottom[1])], "#79194f", 5)
            elif abs(dx) + abs(dy) > 1:
                sock = {
                    "elf": "#176654",
                    "firecracker": "#c91f29",
                    "classic": "#a12362",
                    "heartseeker": "#6d2754",
                    "star": "#4e2f6b",
                    "crimson": "#ffe4c5",
                }[self.skin]
                track = [(knee_x, knee_y - 7), (knee_x + dx, knee_y + dy + 5)]
                line(d, track, INK, 17)
                line(d, track, sock, 12)
            put(im, boot, x + dx, y + dy)
        if active:
            put(im, self.chunk_body, x, y)
        elif self.chunky:
            put(im, image_of(cast_e.PARTS["body"], 2), x, y)
        else:
            put(im, self.body, x, y)
        if nod < 0 and self.chunky:
            d.rectangle((x + 72, y + 76 + nod, x + 96, y + 101), INK)
        elif nod < 0:
            # Her raised head opens a gap above the shoulders. Carry their top row up
            # into it, so the neck and collar stay in view instead of a dark block.
            top = (self.chunk_body if active else self.body).crop((0, 80, 160, 81))
            for rise in range(1, -nod + 1):
                im.alpha_composite(top, (x, y + 80 - rise))
        if self.chunky:
            d.rectangle((x + 73, y + 90 + nod, x + 95, y + 99), INK)
        put(im, self.heads[face], x + lean, y + nod)
        if active:
            for side, joints in zip((-1, 1), arms):
                grasp = "grip" if silk else "reach" if up and side > 0 else "spread"
                arm(d, self.skin, self.tone, joints, side, grasp if air > 0.5 else "rest")
        if up and 1 < t < 18:
            star(d, x + 134, y + 43 + round(t * 0.7), 8 * pulse(t, 2, 15), GOLD)
            star(d, x + 120, y + 34, 5 * pulse(t, 4, 10), self.glow)
        if not silk and 1 < t < 16:
            for j in (0, 2):
                u = x + 12 + j * 68
                v = y + 151 + round(6 * math.sin(t * 0.25 + j)) if up else y - 6
                size = round(pulse(t, j, 11) * 10)
                if size:
                    line(d, [(u, v), (u, v + size)], self.glow, 2)
        if 0 <= end < 12:
            for side in (-1, 1):
                for j in range(3):
                    q = max(0, min(1, (end - j) / 9))
                    u = x + 82 + side * round(28 + q * (29 + 7 * j))
                    v = y + 106 - round(math.sin(q * math.pi) * (10 + 8 * j))
                    if 0 < q < 1:
                        star(
                            d,
                            u,
                            v,
                            (5 if j != 1 else 7) * math.sin(q * math.pi),
                            self.glow if j == 1 else GOLD,
                        )
        return im


def build():
    outdir = DEST / "travel"
    outdir.mkdir(exist_ok=True, parents=True)
    manifest = {"fps": FPS, "looks": LOOKS, "clips": {}}
    for key, (n, launch, land, (w, h)) in CLIPS.items():
        manifest["clips"][key] = dict(
            width=w,
            height=h,
            frames=n,
            launch=launch,
            land=land,
            x=w // 2,
            y=h - 68,
            path=[progress(key, i) for i in range(n)],
        )
    for skin in LOOKS:
        actor = Actor(skin)
        for key, (n, _, _, size) in CLIPS.items():
            frames = [actor.draw(key, i) for i in range(n)]
            for i, fr in enumerate(frames):
                l, t, r, b = fr.getbbox()
                assert min(l, t, size[0] - r, size[1] - b) > 0, (skin, key, i, fr.getbbox())
            assert frames[0].tobytes() == frames[-1].tobytes()
            cols = 12 if n > 60 else 10 if n == 40 else 11
            grid = pack("travel/" + skin + "-" + key + ".png", frames, cols)
            manifest["clips"][key].update(grid)
        print(skin, "ready")
    (outdir / "index.json").write_text(
        json.dumps(manifest, separators=(",", ":")) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    build()
