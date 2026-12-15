#!/usr/bin/env python3
"""Builds the animated sprite sheets in images/sprites/cast/ and their description,
_data/jinx_cast.json, from the stills in ./stills/ (see cast_*.py for each character).

    python tools/jinx-sprite/build_cast.py            every character
    python tools/jinx-sprite/build_cast.py d e        only these
    python tools/jinx-sprite/build_cast.py --look DIR also write enlarged boards and GIFs there

Legacy actors use horizontal rows. D's 2x cells wrap across the sheet (atlas.py).
"""
import importlib
import json
import os
import sys

from rig import ROOT, SIZE, write_board, write_gif, write_sheet

CAST = ["d", "e", "b", "a"]
DATA = os.path.join(ROOT, "_data", "jinx_cast.json")
# The same description as a file the site serves, for pages outside the Jekyll layouts
# (the like button on the standalone essays reads it).
SERVED = os.path.join(ROOT, "assets", "jinx-cast.json")


def build(name, look):
    if name == "d":
        from atlas import build as build_d

        return build_d(look)
    made = importlib.import_module("cast_" + name).character()

    # Keep every horizontal row below 4096 px, including narrow mobile GPUs.
    def add(frames):
        start = len(rows)
        rows.extend(frames[i : i + 48] for i in range(0, len(frames), 48))
        return start

    rows, faces, actions = [], {}, {}
    seat, center = made["seat"], made["center"]
    for face, frames in made.pop("faces").items():
        faces[face] = add(frames)
    reel = list(rows[0])
    for clip, spec in made.pop("actions").items():
        frames = spec.pop("frames")
        pad = spec.pop("pad", None)
        muzzle = spec.pop("muzzle", None)
        left, top = (pad[0], pad[1]) if pad else (0, 0)
        if muzzle:
            spec["muzzle"] = {"x": muzzle[0] + left, "y": muzzle[1] + top}
        if pad:
            cols = min(len(frames), 4096 // (SIZE + pad[0] + pad[2]))
            wrapped = [frames[i : i + cols] for i in range(0, len(frames), cols)]
            cols, nr = write_sheet(
                os.path.join(ROOT, "images", "sprites", "cast", name + "-" + clip + ".png"), wrapped, pad
            )
            spec["sheet"] = dict(
                image="/images/sprites/cast/%s-%s.png" % (name, clip),
                frame={"width": SIZE + pad[0] + pad[2], "height": SIZE + pad[1] + pad[3]},
                sheet={"cols": cols, "rows": nr},
                seat=seat + top,
                center=center + left,
            )
            actions[clip] = dict(row=0, frames=len(frames), **spec)
        else:
            actions[clip] = dict(row=add(frames), frames=len(frames), **spec)
            if look:
                reel += frames + rows[0][: len(rows[0]) // 2]
    path = os.path.join(ROOT, "images", "sprites", "cast", name + ".png")
    cols, count = write_sheet(path, rows)
    print("%s: %d rows, %d columns" % (name, count, cols))
    if look:
        loop = rows[0]
        write_board(os.path.join(look, name + "-loop.png"), loop[:: max(1, len(loop) // 8)][:8])
        write_board(os.path.join(look, name + "-faces.png"), [rows[i][0] for i in faces.values()])
        write_gif(os.path.join(look, name + ".gif"), reel, made.get("fps", 12))
    return dict(
        image="/images/sprites/cast/%s.png" % name,
        frame={"width": SIZE, "height": SIZE},
        sheet={"cols": cols, "rows": count},
        **dict(dict(scale=2), **made),
        faces=faces,
        actions=actions
    )


def main():
    args = sys.argv[1:]
    look = None
    if "--look" in args:
        look = args[args.index("--look") + 1]
        args = [a for a in args if a not in ("--look", look)]
        os.makedirs(look, exist_ok=True)
    cast = {}
    if os.path.exists(DATA):
        with open(DATA, encoding="utf-8") as f:
            cast = json.load(f)
    for name in args or CAST:
        cast[name] = build(name, look)
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cast, f, indent=2)
        f.write("\n")
    with open(SERVED, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cast, f, separators=(",", ":"))


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
