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


def verify_legwear(originals):
    # Compare against the supplied masters, independently of the renderer.
    # The original boot faces the viewer with the knees raised. When the
    # foot rolls sideways the silhouette changes, but the fabrics and trim
    # must still be present in the lower leg and shoe regions.
    references = {
        # source pivots, stocking swatches, shoe swatches
        'elf': ((71,89), '2e6342 dc0c41', 'fcf4fa fcc52b 433c4a'),
        'heartseeker': ((70,90), '8c356b 5b1a45', 'fccb2b ad134a'),
        'star': ((71,90), '592d6e', 'faf2fa e4154e fbc54b'),
        'crimson': ((72,89), 'f5e2d5 ebc35c', '352d52 ebc35c'),
        'firecracker': ((71,90), 'bc0a1e fc232b', '392c43 fcc32b'),
        'clove': ((68,90), '2c273f 7f4abd', 'ede5f3 f355a8'),
    }
    for skin,(anchors,socks,shoes) in references.items():
        folder='clove_art' if skin=='clove' else 'base/standing'
        with Image.open(APP/'engine'/folder/(skin+'.png')) as art:
            master=art.convert('RGBA')
        for pose in ('knees','cross','side'):
            cel=Image.frombytes('RGBA',(160,160),originals[skin,pose])
            if pose=='knees':
                for source,dest in zip(anchors,(70,91)):
                    for y in range(135,153):
                        for dx in range(-8,9):
                            pixel=master.getpixel((source+dx,y))
                            if pixel[3]:
                                require(cel.getpixel((dest+dx,y))==pixel,
                                        f'{skin} changed shoe at {dest+dx},{y}')
            for box,palette in [((46,117,116,141),socks),((46,137,116,154),shoes)]:
                counts={c:n for n,c in cel.crop(box).getcolors(160*160)}
                for color in palette.split():
                    require(counts.get((*bytes.fromhex(color),255),0)>=6,
                            f'{skin}/{pose} lost leg detail #{color}')
    print('OK: 12 front shoes match the masters, 18 seated costumes checked.')


def verify():
    index = json.loads((ATLAS / 'index.json').read_text(encoding='utf8'))
    looks = index['skins']
    swaps = index['swaps']
    size = index['size']
    require(size == 160 and index['fps'] == 48, 'Unexpected native size or frame rate')
    require(set(swaps) == {a+'-'+b for a,b in permutations(looks,2)}, 'Missing swap direction')
    # Preserve every original seated interaction, including clips whose ID
    # already names an unrelated standing action in a different outfit.
    baseline = looks['classic']['clips']
    for key, skin in looks.items():
        clips = skin['clips']
        for pose in ('cross','knees','side','ledge'):
            require(clips.get(pose,{}).get('kind')=='pose', f'{key} missing pose {pose}')
        for name, clip in baseline.items():
            if clip['kind']!='action':continue
            pose=clip['from']
            if pose=='stand':
                if not clip['fresh'] or clip['group']=='走动':continue
                pose=skin['home']
            require(any(k in clips and clips[k]['kind']=='action' and
                        clips[k]['from']==clips[k]['to']==pose for k in (name,'sit-'+name)),
                    f'{key} missing {pose} action {name}')
        for name in ('keepsake','wish','send-off'):
            require(clips[name]['group']=='专属互动', f'{key} missing feature {name}')
    originals = {}
    for key, skin in looks.items():
        require(skin['clips'][skin['home']]['kind'] == 'pose', key)
        for pose, clip in skin['clips'].items():
            if clip['kind'] == 'pose':
                with Image.open(ATLAS / clip['file']) as sheet:
                    originals[key,pose] = sheet.crop((0,0,size,size)).convert('RGBA').tobytes()
    with Image.open(APP/'engine/clove_art/clove.png') as ref:
        require(originals['clove','stand'] == ref.convert('RGBA').tobytes(), 'Clove reference mismatch')
    verify_legwear(originals)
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
