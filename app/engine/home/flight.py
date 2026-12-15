"""Original animated carnival mounts. Positions are in the 288x192 flight cell."""
import math
from functools import lru_cache
from PIL import ImageDraw
from .acting import INK, LIGHT, PINK, blank, star, heart, line, dot

GOLD, SUN, BRONZE = "#f6af39", "#fff09a", "#a45028"
BLUE, WHITE = "#74efff", "#fcfbff"
# Hull shadow, midtone, light, enamel, exhaust.
PAINT = {
    "classic": ("#302552", "#565184", "#aaa3d5", "#f33883", "#20dfff"),
    "elf": ("#132959", "#2450a4", "#5dbdef", "#dc1640", "#84eafa"),
    "heartseeker": ("#69194f", "#cf215f", "#ff8eb6", "#ffe3f4", "#ff6faf"),
    "star": ("#291c53", "#51428b", "#907cd5", "#ef2758", "#b581ff"),
    "crimson": ("#34233e", "#503950", "#dcb581", "#fff5ef", "#ff37ae"),
    "firecracker": ("#66132d", "#ae1427", "#ff5d38", "#ffce4a", "#4bf9ae"),
}


def plate(d, points, c, stroke=INK, w=3):
    d.polygon(points, c)
    if w:
        line(d, points + [points[0]], stroke, w)


def band(d, x, y, width, height, colors=(BRONZE, GOLD, SUN)):
    d.rounded_rectangle((x, y, x + width, y + height), radius=3, fill=colors[0], outline=INK, width=2)
    d.rectangle((x + 2, y + 2, x + width - 2, y + height - 7), colors[1])
    d.rectangle((x + 2, y + 4, x + width - 2, y + 7), colors[2])


def gem(d, x, y, r, colors):
    a, b, c = colors
    plate(d, [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], a, GOLD, 3)
    d.polygon([(x - r + 3, y), (x, y - r + 3), (x + r - 3, y), (x, y + 1)], b)
    d.polygon([(x - r + 3, y), (x, y - r + 3), (x - 2, y), (x, y + r - 3)], c)
    dot(d, x - 3, y - 3, 1, WHITE)


def wing(d, x, y, v, accent, dark):
    for k in range(3):
        t = v + 10 * k
        p = x - 36 + k * 7
        plate(
            d,
            [(x + 6, y + 5), (p + 9, y + t + 14), (p, y + t), (p - 1, y + t - 5), (x - 6, y - 8 + k * 6)],
            "#fff7fb",
            dark,
            3,
        )
        line(d, [(p + 7, y + t + 7), (x - 6, y + k * 3)], accent, 3)
    dot(d, x, y, 8, INK)
    dot(d, x, y, 6, GOLD)
    dot(d, x, y, 4, accent)


def shark(d, a):
    # Steel jaw, hinged cheek, amber eye, pink graffiti.
    plate(
        d,
        [
            (197, 132),
            (208, 100),
            (221, 112),
            (234, 110),
            (261, 126),
            (270, 139),
            (261, 153),
            (242, 158),
            (198, 152),
        ],
        "#50457c",
    )
    plate(d, [(198, 118), (208, 95), (224, 117)], "#dd2b73")
    plate(
        d,
        [
            (202, 118),
            (226, 111),
            (252, 119),
            (269, 128),
            (271, 136),
            (258, 139),
            (231, 134),
            (222, 141),
            (208, 140),
        ],
        "#7775ac",
    )
    d.polygon([(205, 119), (226, 113), (250, 120), (265, 128), (229, 120)], "#c2d9fb")
    jaw = round(2 * math.cos(2 * a))
    plate(d, [(222, 133), (247, 140), (270, 136), (259, 151 + jaw), (236, 151 + jaw)], "#af1452")
    for k in range(5):
        x = 229 + k * 8
        y = 137 + min(k, 2) * 2
        d.polygon([(x, y), (x + 6, y), (x + 3, y + 6 - k % 2 * 2)], WHITE)
    for k in range(4):
        x = 236 + k * 7
        d.polygon([(x, 150 + jaw), (x + 3, 145 + jaw), (x + 6, 150 + jaw)], "#ffdda5")
    plate(d, [(222, 121), (241, 124), (238, 130), (229, 130)], GOLD)
    dot(d, 233, 126, 2, SUN)
    star(d, 233, 126, 6 * max(0, math.sin(a - 0.6)) ** 4, SUN)
    dot(d, 260, 130, 2, INK)
    for k in range(3):
        vent = BLUE if math.sin(a * 2 - k * 0.8) > 0.5 else "#282146"
        line(d, [(209 + k * 4, 125), (206 + k * 4, 133)], vent, 2)
    for u, v in [(212, 145), (200, 122)]:
        dot(d, u, v, 4, INK)
        dot(d, u, v, 2, BLUE)
    line(d, [(83, 124), (102, 143)], PINK, 6)
    line(d, [(103, 124), (83, 142)], PINK, 6)


def train(d, a):
    # Brass bell, illuminated carriage, moving wheels and little puffs of snow.
    d.rounded_rectangle((64, 87, 107, 125), 5, "#be1740", INK, 3)
    d.rectangle((70, 94, 99, 110), SUN, INK, 3)
    d.line((85, 94, 85, 110), BRONZE, 3)
    d.rounded_rectangle((57, 82, 112, 94), 4, "#db2547", INK, 3)
    d.rounded_rectangle((58, 80, 111, 89), 4, WHITE, INK, 2)
    for x in (67, 79, 96):
        dot(d, x, 88, 3, WHITE)
    d.rounded_rectangle((210, 99, 239, 129), 6, GOLD, INK, 3)
    d.rectangle((217, 84, 232, 106), "#e92541", INK, 3)
    line(d, [(219, 96), (230, 90)], WHITE, 4)
    band(d, 212, 78, 25, 11)
    d.rounded_rectangle((235, 116, 256, 153), 7, BRONZE, INK, 3)
    band(d, 237, 113, 14, 42)
    dot(d, 254, 130, 10, INK)
    dot(d, 254, 130, 7, GOLD)
    dot(d, 255, 129, 5, SUN)
    dot(d, 256, 127, 3, WHITE)
    plate(d, [(237, 147), (258, 147), (270, 163), (236, 163)], "#c91d39")
    for x in (241, 248, 255):
        d.line((x, 150, x + 4, 159), SUN, 2)
    d.rounded_rectangle((64, 146, 239, 158), 4, "#bc1840", INK, 3)
    for x in (85, 125, 182, 222):
        for r, c in [(15, INK), (12, "#f12446"), (9, "#aa143e")]:
            dot(d, x, 159, r, c)
        for k in range(5):
            b = k * math.tau / 5 + 3 * a
            d.line((x, 159, x + round(9 * math.cos(b)), 159 + round(9 * math.sin(b))), "#ff6950", 3)
        dot(d, x, 159, 5, INK)
        dot(d, x, 159, 3, GOLD)
    for x in (85, 182):
        u, v = x + round(math.cos(3 * a) * 6), 159 + round(math.sin(3 * a) * 6)
        line(d, [(u, v), (u + 40, v)], INK, 6)
        line(d, [(u, v), (u + 40, v)], SUN, 3)
    for x in (91, 205):
        dot(d, x, 133, 10, INK)
        dot(d, x, 133, 8, "#167250")
        dot(d, x, 133, 5, "#20519a")
        for u, v in [(5, 5), (-6, 4), (1, -6)]:
            dot(d, x + u, 133 + v, 2, GOLD)
        heart(d, x, 126, 4, "#ff2446")
    for j in range(3):
        t = (a / math.tau * 2 + j / 3) % 1
        x, y = round(224 - 7 * t + 3 * math.sin(7 * t)), round(74 - 36 * t)
        r = round(6 * math.sin(t * math.pi))
        if r:
            dot(d, x, y, r + 1, "#86b6ef")
            dot(d, x, y - 1, r, WHITE)


def valentine(d, a):
    wing(d, 220, 125, -26 + round(5 * math.sin(a * 2)), "#ffc5ed", "#a64371")
    for r, c in [(25, INK), (22, BRONZE), (20, GOLD), (17, "#9d1254"), (14, "#fc297c")]:
        heart(d, 244, 132, r + round(2 * max(0, math.cos(a * 2)) ** 3), c)
    line(d, [(237, 129), (244, 138), (251, 129)], "#ff79b9", 3)
    star(d, 257, 115, 5 + 3 * math.sin(a * 2), SUN)
    for x, y in ((82, 130), (103, 130)):
        heart(d, x, y, 8, GOLD)
        heart(d, x, y, 5, "#fc2e74")
    for j in range(2):
        t = (a / math.tau + j * 0.5) % 1
        heart(d, round(266 - 24 * t), round(111 - 37 * t), 5 * math.sin(t * math.pi), PINK)
    # Cross-stitched plush ears on the tail.
    for x, s in ((72, -1), (93, 1)):
        plate(
            d,
            [(x - 5, 118), (x + s * 6 - 6, 99), (x + s * 7, 91), (x + s * 7 + 6, 98), (x + 5, 118)],
            PINK,
        )
        line(d, [(x, 111), (x + s * 6, 99)], "#ffd4de", 4)


def familiar(d, a, light):
    # A tiny white dog on T1, dark star familiar with tipped horns on Guardian.
    x = 214
    y = 101 + round(2 * math.sin(a * 2))
    coat, shade, eyes = ("#fff4de", "#dfa69c", "#371831") if light else ("#493e92", "#302364", "#ff7586")
    if light:
        wag = round(5 * math.sin(3 * a))
        tail = [(x + 8, y + 7), (x + 18, y + 4), (x + 21 + wag, y - 6)]
        line(d, tail, INK, 10)
        line(d, tail, coat, 6)
    else:
        star(d, x + 22, y - 9, 5 + 3 * math.sin(a * 2), GOLD)
    for s in (-1, 1):
        plate(d, [(x + 3 * s, y - 8), (x + 12 * s, y - 19), (x + 13 * s, y - 3)], coat, INK, 2)
        d.line((x + 9 * s, y - 8, x + 11 * s, y - 14), PINK if light else GOLD, 2)
    d.rounded_rectangle((x - 15, y - 11, x + 15, y + 12), 10, shade, INK, 2)
    d.rounded_rectangle((x - 13, y - 9, x + 13, y + 7), 9, coat)
    for s in (-1, 1):
        if 0.7 < a < 1.12:
            d.line((x + 5 * s, y - 1, x + 9 * s, y - 1), eyes, 2)
        else:
            dot(d, x + 7 * s, y - 1, 2, eyes)
            d.point((x + 7 * s, y - 2), WHITE)
        dot(d, x + 9 * s, y + 10, 4, INK)
        dot(d, x + 9 * s, y + 9, 3, coat)
    if light:
        dot(d, x, y + 3, 2, INK)
        dot(d, x, y + 6, 1, PINK)
    else:
        star(d, x, y - 8, 4, GOLD)


def guardian(d, a):
    wing(d, 98, 132, round(-33 + math.sin(2 * a) * 6), "#c5b7ff", "#463680")
    plate(
        d,
        [(205, 132), (226, 110), (246, 104), (264, 119), (276, 132), (264, 146), (246, 161), (226, 155)],
        "#46387f",
        INK,
        3,
    )
    plate(d, [(213, 134), (249, 110), (240, 125), (269, 133), (239, 140), (249, 154)], "#fff7fe", GOLD, 3)
    gem(d, 238, 132, 20, ("#a61551", "#fa327a", "#ff9caf"))
    star(d, 238, 132, 8 + 2 * math.cos(a * 3), SUN, WHITE)
    familiar(d, a, False)


def champion(d, a):
    # Feather crest, asymmetrical sapphire and ruby gemstones, white mascot.
    for k in range(3):
        p = 199 + 14 * k
        plate(d, [(p, 144), (p + 6, 111), (p + 28, 96 + k * 6), (p + 18, 128)], "#f42274", BRONZE)
        d.line((p + 7, 124, p + 19, 110 + k * 4), "#ffb6d4", 3)
    plate(d, [(176, 149), (221, 118), (247, 111), (275, 127), (256, 145), (233, 154), (198, 156)], WHITE)
    plate(
        d,
        [(183, 145), (209, 125), (236, 119), (258, 125), (243, 130), (229, 143), (202, 152)],
        "#342b4e",
        GOLD,
    )
    gem(d, 239, 132, 13, ("#891537", "#ec235b", "#ff95ab"))
    gem(d, 205, 140, 8, ("#134188", "#167ff4", "#8fecff"))
    wing(d, 95, 135, -21 + round(3 * math.cos(a * 2)), "#ff5b99", "#89224d")
    familiar(d, a, True)


def dragon(d, a):
    # Layered temple scales, horns, luminous green eye, animated whiskers.
    for k in range(3):
        x, y = 208 - k * 7, 116 + k * 13
        plate(
            d,
            [(x + 19, y), (x - 6, y - 13), (x - 14, y - 16), (x - 6, y), (x + 6, y + 9)],
            "#e63327",
            INK,
        )
        d.line((x + 6, y + 3, x - 6, y - 6), GOLD, 3)
    for x, y in ((214, 114), (235, 106)):
        plate(d, [(x, y + 6), (x - 17, y - 23), (x - 14, y - 25), (x + 13, y + 7)], GOLD)
        d.line((x, y, x - 13, y - 21), SUN, 3)
    plate(
        d,
        [
            (207, 128),
            (219, 108),
            (239, 104),
            (247, 115),
            (263, 111),
            (275, 119),
            (268, 135),
            (251, 132),
            (237, 138),
            (217, 148),
        ],
        GOLD,
    )
    plate(
        d, [(215, 127), (235, 130), (270, 129), (258, 143), (268, 150), (242, 156), (217, 151)], "#8f2136"
    )
    plate(d, [(211, 146), (244, 146), (265, 141), (271, 150), (249, 160), (226, 159)], "#ec8b22")
    for x in (227, 238, 249, 260):
        d.polygon([(x, 131), (x + 7, 131), (x + 4, 141)], WHITE)
        d.polygon([(x + 1, 147), (x + 5, 141), (x + 8, 147)], SUN)
    plate(d, [(214, 111), (231, 116), (244, 121), (231, 127), (216, 124)], "#712f27")
    dot(d, 229, 121, 4, "#12df83")
    dot(d, 230, 120, 2, "#dcff80")
    line(d, [(216, 110), (236, 108), (246, 117), (264, 115)], SUN, 3)
    dot(d, 264, 121, 3, BRONZE)
    for k in range(2):
        pts = [
            (259, 126),
            (245, 122),
            (225, 132 + k * 5),
            (208, 134 + k * 8),
            (191, 127 + 12 * k + round(4 * math.sin(a * 2))),
        ]
        line(d, pts, BRONZE, 4)
        line(d, pts, SUN, 2)
    for x in (81, 95):
        for y in (121, 133):
            line(d, [(x, y), (x + 6, y + 5), (x + 12, y)], GOLD, 2)


@lru_cache(maxsize=256)
def mount(skin, i, n):
    im = blank((288, 192))
    d = ImageDraw.Draw(im)
    a = math.tau * i / n
    dark, mid, hi, accent, flame = PAINT[skin]
    for j, (h, col) in enumerate(
        ((14, flame), (10, GOLD if skin in ("elf", "firecracker") else "#ffb9db"), (6, LIGHT))
    ):
        for y in range(-h, h + 1):
            w = 1 - abs(y / h) ** 1.3
            extent = round((41 - 9 * j + 7 * math.sin(3 * a + j) + 6 * math.sin(y * 0.65 + 4 * a)) * w)
            d.line((60 - extent, 133 + y, 63, 133 + y), col)
    for j in range(5):
        t = (a / math.tau * 3 + 0.2 * j) % 1
        u = round(49 - 43 * t)
        v = round(133 + (-1) ** j * (9 + 3 * j) * t)
        star(d, u, v, 3 * math.sin(t * math.pi), flame)
    if skin != "elf":
        for s in (-1, 1):
            plate(d, [(72, 133), (51, 133 + 32 * s), (80, 133 + 27 * s), (114, 133 + 7 * s)], accent)
            line(d, [(61, 133 + 27 * s), (81, 133 + 21 * s)], hi, 4)
    d.rounded_rectangle((64, 113, 241, 154), radius=15, fill=dark, outline=INK, width=4)
    d.rounded_rectangle((68, 116, 235, 144), radius=10, fill=mid)
    line(d, [(75, 119), (199, 119)], hi, 4)
    line(d, [(80, 122), (120, 122)], LIGHT, 2)
    for x in (58, 111, 180):
        band(
            d,
            x,
            112 if x != 58 else 115,
            12,
            40 if x != 58 else 35,
            (dark, mid, hi) if skin == "classic" else (BRONZE, GOLD, SUN),
        )
    for x in (76, 102, 129, 174, 198, 224):
        dot(d, x, 147, 2, INK)
        dot(d, x, 146, 1, hi)
    {
        "classic": shark,
        "elf": train,
        "heartseeker": valentine,
        "star": guardian,
        "crimson": champion,
        "firecracker": dragon,
    }[skin](d, a)
    star(d, 116, 117, 5 * max(0, math.sin(a * 2)), SUN)
    if skin == "firecracker":
        for k in range(4):
            t = (a / math.tau + k / 4) % 1
            star(
                d,
                264 - 17 * t + 6 * math.sin(7 * t),
                108 - 42 * t,
                4 * math.sin(t * math.pi),
                "#ffac35" if k % 2 else flame,
            )
    if skin == "heartseeker":
        wing(d, 102, 140, -12 + round(7 * math.sin(2 * a)), "#ffcbe7", "#9c2657")
    return im
