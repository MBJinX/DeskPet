"""Pack D's native-resolution clips into bounded grids. Logical units stay at 80."""
from pathlib import Path
from math import ceil
import sys
from tempfile import NamedTemporaryFile
from PIL import Image
from cast_d import CLIPS, FACES, FPS, N, RIDE, SKINS, Doll, head_bob
from g1 import FIRST, PERIOD, COUNT, TURN_IN, TURN_OUT
from rig import ROOT

DEST = Path(ROOT) / "images/sprites/cast"


def pack(filename, frames, cols):
    w, h = frames[0].size
    rows = ceil(len(frames) / cols)
    assert max(cols * w, rows * h) <= 4096, (filename, cols * w, rows * h)
    sheet = Image.new("RGBA", (cols * w, rows * h))
    for k, im in enumerate(frames):
        assert im.size == (w, h)
        sheet.paste(im, (k % cols * w, k // cols * h))
    # Palette PNG gives exact playback on the grid, with a single transparent index.
    colors = sheet.getcolors(256)
    if colors:
        palette = [(0, 0, 0, 0)] + sorted(c for _, c in colors if c[3])
        # Nearest-palette quantization merges the whites of the iris and sclera.
        # Map RGBA words exactly, including the transparent background.
        index = {int.from_bytes(bytes(c), sys.byteorder): k for k, c in enumerate(palette)}
        words = memoryview(sheet.tobytes()).cast("I")
        sheet = Image.frombytes("P", sheet.size, bytes(map(index.__getitem__, words)))
        sheet.putpalette([v for c in palette for v in c[:3]])
        sheet.info["transparency"] = 0
    # Multiple local Jekyll watchers can otherwise pick up an unfinished PNG.
    destination = DEST / filename
    with NamedTemporaryFile(dir=destination.parent, prefix=".sprite-", delete=False) as temp:
        pending = Path(temp.name)
    try:
        sheet.save(pending, format="PNG", optimize=True)
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
    return dict(cols=cols, rows=rows)


def build(look=None):
    DEST.mkdir(parents=True, exist_ok=True)
    outfits = {}
    offsets = [head_bob(i) for i in range(N)]
    heights = sorted(set(offsets))
    poses = [offsets.index(v) for v in heights]
    for skin, label in SKINS.items():
        doll = Doll(skin)
        file = "d" if skin == "classic" else "d-" + skin
        image = "/images/sprites/cast/" + file
        frames = [doll.idle(i) for i in range(N)]
        frames[0].save(DEST / (file + "-icon.png"))
        faces = {"open": 0}
        # Store just the head positions used by each expression. The CSS mask
        # exposes the eyes & mouth while the 48-frame body keeps its own phase.
        for face in FACES[1:]:
            faces[face] = len(frames)
            frames.extend(doll.idle(i, face) for i in poses)
        actions = {}
        for clip, (count, when, loop) in CLIPS.items():
            cells = [doll.pose(clip, i) for i in range(count)]
            meta = dict(row=0, frames=count, when=when)
            if loop:
                meta["loop"] = True
            if clip == "ride":
                w, h, x, y = RIDE
                grid = pack(file + "-ride.png", cells, 12)
                meta["sheet"] = dict(
                    image=image + "-ride.png",
                    frame=dict(width=w, height=h),
                    sheet=grid,
                    seat=54 + y,
                    center=40 + x,
                )
            else:
                meta["start"] = len(frames)
                frames.extend(cells)
            if clip == "fire":
                meta.update(
                    hold=True,
                    muzzle=dict(x=72, y=67),
                    shots={"from": FIRST, "every": PERIOD, "count": COUNT},
                    side_pose=[TURN_IN, TURN_OUT],
                )
            actions[clip] = meta
        layout = pack(file + ".png", frames, 22)
        print(file, len(frames), "cells", layout, flush=True)
        if skin == "classic":
            spec = dict(
                image=image + ".png",
                icon=image + "-icon.png",
                frame=dict(width=80, height=80),
                sheet=layout,
                density=2,
                scale=2,
                fps=FPS,
                loop_frames=N,
                seat=54,
                center=40,
                hit=dict(x=15, y=4, width=51, height=61),
                faces=faces,
                actions=actions,
                head_frames=[heights.index(y) for y in offsets],
            )
        else:
            outfits[skin] = dict(
                image=image + ".png",
                icon=image + "-icon.png",
                label=label,
                clips=dict(ride=image + "-ride.png"),
            )
        if look:
            preview = Image.new("RGBA", (160 * 7, 160), "#fff9f5")
            for k, frame in enumerate(
                [frames[0]]
                + [frames[v["start"] + v["frames"] // 2] for v in actions.values() if "start" in v]
            ):
                preview.alpha_composite(frame, (k * 160, 0))
            preview.save(Path(look) / (file + "-poses.png"))
    spec["skins"] = outfits
    return spec
