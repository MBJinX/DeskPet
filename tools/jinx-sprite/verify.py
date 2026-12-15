"""Run after build_cast.py. Verify all player coordinates against the actual PNGs."""
import json
import math
from PIL import Image
import travel

from cast_d import CLIPS, FACES, N, SKINS, Doll
from peek import CAST, ROOT, frame, texture


def check_d():
    action = CAST["d"]["actions"]["fire"]
    start, end = action["side_pose"]
    timing = action["shots"]
    beats = [timing["from"] + i * timing["every"] for i in range(timing["count"])]
    assert 0 < start <= min(beats) and max(beats) < end < action["frames"]
    for skin in SKINS:
        name = "d" if skin == "classic" else "d-" + skin
        doll = Doll(skin)
        for face in FACES:
            for i in range(N):
                # Ensure sharing one moving body doesn't mar the eyes or cut a strand.
                assert frame(name, face, i).tobytes() == doll.idle(i, face).tobytes(), (name, face, i)
        for clip, (n, _, loop) in CLIPS.items():
            seen = set()
            for i in range(n):
                actual = frame(name, clip, i)
                assert actual.tobytes() == doll.pose(clip, i).tobytes(), (name, clip, i)
                if clip == "fire" and start <= i < end:
                    # G1 has two separate trailing curls behind her on the left.
                    # Catch an accidental return to the frontal D1 body.
                    assert actual.crop((4, 61, 28, 84)).getbbox(), (name, i, "upper plait")
                    assert actual.crop((4, 87, 28, 111)).getbbox(), (name, i, "lower plait")
                    if i in beats:
                        assert actual.crop((142, 120, 159, 148)).getbbox(), (name, i, "spark")
                seen.add(actual.tobytes())
                x, y, r, b = actual.getbbox()
                assert x > 0 and y > 0 and r < actual.width and b < actual.height, (name, clip, i, "edge")
            if not loop:
                rest = frame(name, "open", 0).tobytes()
                assert rest == frame(name, clip, 0).tobytes() == actual.tobytes(), (name, clip, "seam")
            assert len(seen) >= 0.8 * n, (name, clip, len(seen))
        print(name, "all expressions and clips match the source poses")


def check_cast():
    assert CAST == json.loads((ROOT / "assets/jinx-cast.json").read_text(encoding="utf8"))
    for who, spec in CAST.items():
        assert spec["faces"]["open"] == 0
        sheets = [spec] + [a["sheet"] for a in spec["actions"].values() if "sheet" in a]
        for s in sheets:
            img = texture(s["image"])
            assert max(img.size) <= 4096, (who, img.size)
        if who != "d":
            for clip in list(spec["faces"]) + list(spec["actions"]):
                n = spec["actions"].get(clip, {}).get("frames", spec["loop_frames"])
                for i in range(n):
                    cell = frame(who, clip, i)
                    assert cell.getbbox() or clip == "peek", (who, clip, i, "empty")
        if "fire" in spec["actions"]:
            act = spec["actions"]["fire"]
            timing = act["shots"]
            assert timing["from"] + (timing["count"] - 1) * timing["every"] < act["frames"]
    # The like reaction in the standalone blog reads one horizontal row.
    assert CAST["b"]["actions"]["heart"]["frames"] <= CAST["b"]["sheet"]["cols"]


def check_travel():
    folder = ROOT / "images/sprites/cast/travel"
    index = json.loads((folder / "index.json").read_text(encoding="utf8"))
    assert index["looks"] == travel.LOOKS and index["fps"] == travel.FPS
    total = 0
    for skin in travel.LOOKS:
        actor = travel.Actor(skin)
        for key, (n, start, land, (w, h)) in travel.CLIPS.items():
            spec = index["clips"][key]
            assert (spec["frames"], spec["launch"], spec["land"]) == (n, start, land)
            path = spec["path"]
            assert path[0] == path[start] == [0, 0, 0, 0]
            assert path[-1] == path[land] == [1, 1, 0, 0]
            assert all(u[1] <= v[1] for u, v in zip(path, path[1:]))
            with Image.open(folder / f"{skin}-{key}.png") as atlas:
                assert max(atlas.size) <= 4096 and atlas.size == (spec["cols"] * w, spec["rows"] * h)
                for i in range(n):
                    x, y = (i % spec["cols"]) * w, (i // spec["cols"]) * h
                    img = atlas.crop((x, y, x + w, y + h)).convert("RGBA")
                    assert img.tobytes() == actor.draw(key, i).tobytes(), (skin, key, i)
                    assert path[i] == travel.progress(key, i)
                    left, top, r, b = img.getbbox()
                    assert min(left, top, w - r, h - b) > 0
                    if i in (0, n - 1):
                        x, y = spec["x"] - 80, spec["y"] - 108
                        assert img.crop((x, y, x + 160, y + 160)).tobytes() == actor.rest.tobytes()
                    for side in (-1, 1):
                        shoulder, elbow, hand = travel.pose_arm(key, i, side, (0, 0), actor.chunky, 0, 0)
                        # Rounding the joint positions may change a bone by one pixel.
                        assert math.dist(shoulder, hand) <= 30
                        assert max(math.dist(shoulder, elbow), math.dist(elbow, hand)) < 16
                    total += 1
    print(total, "travel poses, anchors and arm lengths checked")


if __name__ == "__main__":
    check_cast()
    check_d()
    check_travel()
