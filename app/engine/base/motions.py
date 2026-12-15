"""Classic source rig. Only the standing split, facial cels and the boot joint are needed here."""
from pathlib import Path
from PIL import Image, ImageDraw
from acting import blank, expression, INK
from cast_d import put
HERE = Path(__file__).resolve().parent
FACE = ["half", "low", "closed", "left", "right", "happy", "soft", "taunt"]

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
        self.arms = {s: split_arms(self.layers["arm" + s], s) for s in "LR"}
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
