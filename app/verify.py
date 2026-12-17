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


def verify_visits(looks):
    """Check all ordered host/visitor pairs against the actual clip library."""
    directory = APP / 'visits'
    manifest = json.loads((directory / 'visits.json').read_text(encoding='utf8'))
    scenes, icons = manifest['scenes'], manifest['icons']
    require(scenes and all(isinstance(scene.get(k), str) and scene[k].strip()
                           for scene in scenes
                           for k in ('id', 'visitor', 'host', 'guest', 'title', 'icon', 'motion')),
            'Incomplete visit')
    require(len({s['id'] for s in scenes}) == len(scenes), 'Duplicate visit ID')
    require(all(s['motion'] in {'flutter', 'pass', 'rise', 'bounce', 'still'} for s in scenes),
            'Unknown visit motion')
    sill = [s for s in scenes if s['motion'] == 'still']
    require(len(sill) == 1 and sill[0]['id'] == 'sill' and sill[0]['visitor'] == '*',
            'Expected one shared window seat scene')
    require(len([s for s in scenes if s['visitor'] == '*' and s['motion'] != 'still']) >= 2,
            'Need at least two regular shared visits for rotation')
    require({s['visitor'] for s in scenes} == set(looks) | {'*'},
            'A visitor or the shared scenes are missing')
    required = {s['icon'] for s in scenes} | {'bubble', 'spark', 'heart'}
    files = {p.stem for p in directory.glob('*.png')}
    require(len(icons) == len(set(icons)) and required <= set(icons) == files,
            'Missing, duplicate or unlisted visit artwork')
    for key in icons:
        with Image.open(directory / (key + '.png')) as im:
            require(im.size == (32, 32) and im.mode == 'RGBA' and
                    im.getchannel('A').getextrema() == (0, 255), f'Invalid visit art: {key}')
    pairs = list(permutations(looks, 2))
    count = 0
    for owner, friend in pairs:
        for scene in scenes:
            if scene['visitor'] not in ('*', friend):
                continue
            for look, role in [(owner, 'host'), (friend, 'guest')]:
                clip = looks[look]['clips'].get(scene[role], {})
                require(clip.get('kind') == 'action' and clip['from'] == clip['to']
                        and not clip.get('air') and not clip.get('path'),
                        f'{scene["id"]}: incompatible {role} action {look}/{scene[role]}')
                require((clip['from'] == 'ledge') == (scene['motion'] == 'still'),
                        f'{scene["id"]}: incorrect seat for {look}/{scene[role]}')
            count += 1
    print(f'OK: {len(pairs)} visit pairs, {len(scenes)} scenes, {count} playable combinations.')


def verify_glances(looks):
    """Both directions use the original resting pose at both seams."""
    from numpy import array, nonzero
    directory = APP / 'glances'
    poses = {(key, pose): clip for key, look in looks.items()
             for pose, clip in look['clips'].items() if clip['kind'] == 'pose'}
    require({f'{key}-{pose}.png' for key, pose in poses} == {p.name for p in directory.glob('*.png')},
            'Missing or unexpected gaze sheet. Rebuild with python app/engine/glances.py')
    for (key, pose), clip in poses.items():
        name = f'{key}-{pose}'
        with Image.open(ATLAS / clip['file']) as idle:
            rest = idle.crop((0, 0, 160, 160)).convert('RGBA').tobytes()
        with Image.open(directory / (name + '.png')) as sheet:
            require(sheet.mode == 'RGBA' and sheet.size == (1280, 640), f'{name}: bad glance grid')
            heads = []
            for i in range(32):
                x, y = i % 8 * 160, i // 8 * 160
                frame = sheet.crop((x, y, x + 160, y + 160))
                box = frame.getbbox()
                require(box and min(*box[:2], 160 - box[2], 160 - box[3]) > 0,
                        f'{name}: empty or clipped glance {i}')
                if i in (0, 15, 16, 31):
                    require(frame.tobytes() == rest, f'{name}: mismatched rest at {i}')
                if i in (5, 21):
                    heads.append(nonzero(array(frame)[:90, :, 3])[1].mean())
            require(heads[0] < heads[1], f'{name}: glance direction reversed')
    print(f'OK: {len(poses)} poses, {2*len(poses)} glances with matching resting poses.')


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
    verify_visits(looks)
    verify_glances(looks)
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
