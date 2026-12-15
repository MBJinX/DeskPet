"""Read built atlas frames, including skin overrides, separate clips and face layers.

    python tools/jinx-sprite/peek.py OUT.png d wink 0-12 d-elf ride 0,12,24
"""
import json
import sys
from functools import lru_cache
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CAST = json.loads((ROOT / "_data/jinx_cast.json").read_text(encoding="utf8"))


@lru_cache(maxsize=3)
def texture(path):
    with Image.open(ROOT / path.lstrip("/")) as img:
        return img.copy()


def frame(who, clip, index):
    key, _, outfit = who.partition("-")
    me = CAST[key]
    skin = me["skins"][outfit] if outfit else me
    action = me["actions"].get(clip)
    spec = action.get("sheet", me) if action else me
    w, h = (spec["frame"][axis] * me.get("density", 1) for axis in ("width", "height"))
    path = skin["image"] if spec is me else skin.get("clips", {}).get(clip, spec["image"])
    img = texture(path)
    cols = spec["sheet"]["cols"]
    assert img.size == (w * cols, h * spec["sheet"]["rows"]), path

    def cell(k):
        x, y = k % cols * w, k // cols * h
        return img.crop((x, y, x + w, y + h)).convert("RGBA")

    if action:
        assert 0 <= index < action["frames"]
        return cell(action.get("start", action["row"] * cols) + index)
    face = me["faces"][clip]
    if "head_frames" not in me:
        return cell(face * cols + index)
    body = cell(index)
    if face:
        # Same face window as the player (36%,26%) to (69%,49%).
        patch = cell(face + me["head_frames"][index]).crop((58, 42, 110, 78))
        body.alpha_composite(patch, (58, 42))
    return body


def main(out, *rest):
    strips = []
    for who, clip, spec in zip(rest[0::3], rest[1::3], rest[2::3]):
        indices = []
        for part in spec.split(","):
            a, _, b = part.partition("-")
            indices.extend(range(int(a), int(b or a) + 1))
        strips.append([frame(who, clip, i) for i in indices])
    w = max(sum(tile.width for tile in strip) for strip in strips)
    h = sum(strip[0].height for strip in strips)
    board = Image.new("RGBA", (w, h), "#fcfaf7")
    y = 0
    for strip in strips:
        x = 0
        for tile in strip:
            board.alpha_composite(tile, (x, y))
            x += tile.width
        y += strip[0].height
    board.resize((2 * w, 2 * h), Image.Resampling.NEAREST).save(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
