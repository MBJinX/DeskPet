"""Check complete atlases without changing local animation data."""
import json
from itertools import permutations
from pathlib import Path
from PIL import Image

APP = Path(__file__).resolve().parent
ATLAS = APP / 'atlas'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify():
    index = json.loads((ATLAS / 'index.json').read_text(encoding='utf8'))
    looks = index['skins']
    swaps = index['swaps']
    size = index['size']
    require(size == 160 and index['fps'] == 48, 'Unexpected native size or frame rate')
    require(set(swaps) == {a+'-'+b for a,b in permutations(looks,2)}, 'Missing swap direction')
    originals = {}
    for key, skin in looks.items():
        require(skin['clips'][skin['home']]['kind'] == 'pose', key)
        for pose, clip in skin['clips'].items():
            if clip['kind'] == 'pose':
                with Image.open(ATLAS / clip['file']) as sheet:
                    originals[key,pose] = sheet.crop((0,0,size,size)).convert('RGBA').tobytes()
    with Image.open(APP/'engine/clove_art/clove.png') as ref:
        require(originals['clove','stand'] == ref.convert('RGBA').tobytes(), 'Clove reference mismatch')
    count = frames = 0
    for skin, data in [*looks.items(), ('swaps', {'clips':swaps})]:
        for key, clip in data['clips'].items():
            filename = clip['file']
            cols = clip['cols']
            n = clip['frames']
            hold = clip.get('linger')
            cells = hold['cells'] if hold else n
            require(0 <= clip['thumb'] < n, filename)
            with Image.open(ATLAS / filename) as im:
                require(im.size == (cols*size, ((cells+cols-1)//cols)*size), filename)
                for i, direction, name in [(0,'from','source'),(n-1,'to','target')]:
                    x,y = (i%cols)*size,(i//cols)*size
                    frame = im.crop((x,y,x+size,y+size)).convert('RGBA')
                    pose = (clip.get(name,skin),clip[direction])
                    require(frame.tobytes() == originals[pose], filename+' / '+direction)
            if hold:
                for row in hold['tracks']:
                    require(len(row)>=n and min(row)>=0 and max(row)<cells, filename+' / hold')
            count += 1
            frames += n
    print(f'OK: {len(looks)} looks, {len(swaps)} swaps, {count} sheets, {frames} frames. Clove matches the source.')


if __name__ == '__main__':
    verify()
