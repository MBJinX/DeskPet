"""Check complete atlases without changing local animation data."""
import json
from itertools import combinations, permutations
import numpy as np
from pathlib import Path
from PIL import Image
if __package__:
    from .engine import release
else:
    from engine import release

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


def cloth_counts(frame):
    # Quantize colours to ignore fine outlines and normal translations. A
    # sudden change of an entire garment shifts these populations at once.
    coat = np.asarray(frame)[86:147, 48:115]
    bins = np.where(coat[:, :, 3], 1 + (coat[:, :, :3] // 64) @ [16, 4, 1], 0)
    # Check the waist independently: boots moving up into the frame can
    # otherwise cancel a change of the same colour at the hem.
    return np.stack([np.bincount(region.ravel(), minlength=65)
                     for region in (bins[:47], bins)])


def garment_delta(a, b):
    return np.abs(a-b).sum(axis=1).max() // 2


def verify_no_wipe(frames, filename):
    """Reject a crop boundary travelling through an otherwise frozen body."""
    # A wipe can preserve the entire palette and still look like a reload.
    # Compare each end to its own pose. Also catch independently timed strips.
    for direction, sequence in [('from', frames), ('to', frames[::-1])]:
        for left, right in ((50,109), (54,72), (72,91), (91,110)):
            region = sequence[:22, :, left:right]
            changed = (region[1:] != region[0]).sum(axis=2) >= 2
            bottom = np.where(changed.any(axis=1),
                              changed.shape[1] - changed[:, ::-1].argmax(axis=1), 0)
            start = advances = 0
            for i, dy in enumerate(np.diff(bottom), 1):
                if not 0 <= dy <= 13:
                    start, advances = i, 0
                elif dy:
                    advances += 1
                # A boot swinging down can advance through the shin alone.
                # A body wipe advances from the shoulder through the waist.
                wipe = advances >= 7 and bottom[start] <= 16 and bottom[i] >= 48
                require(not wipe,
                        f'{filename} {direction} vertical wipe at x={left}..{right-1}')


def verify_transitions(looks, originals):
    """Every pair must have its own reversible clip, with no third rest pose."""
    total = 0
    for name, look in looks.items():
        poses = {key: originals[name, key] for key, c in look['clips'].items() if c['kind']=='pose'}
        expected = {frozenset(pair) for pair in combinations(poses, 2)}
        for clip in look['clips'].values():
            if clip['kind'] != 'transition':
                continue
            pair = frozenset((clip['from'], clip['to']))
            require(pair in expected, f"{clip['file']}: invalid or duplicate transition")
            expected.remove(pair)
            total += 2
            others = {data: key for key, data in poses.items() if key not in pair}
            previous = None
            body = []
            with Image.open(ATLAS / clip['file']) as sheet:
                for i in range(clip['frames']):
                    x, y = (i % clip['cols']) * 160, (i // clip['cols']) * 160
                    frame = sheet.crop((x, y, x+160, y+160)).convert('RGBA')
                    body.append(np.asarray(frame)[78:154].view(np.uint32)[:, :, 0])
                    detour = others.get(frame.tobytes())
                    require(not detour, f"{clip['file']}: detour via {detour} at frame {i}")
                    counts = cloth_counts(frame)
                    if previous is not None:
                        delta = garment_delta(counts, previous)
                        require(delta <= 200, f"{clip['file']} garment jump at {i}: {delta} pixels")
                    previous = counts
            verify_no_wipe(np.stack(body), clip['file'])
        require(not expected, f"{name}: missing direct transitions {sorted(map(sorted, expected))}")
    print(f'OK: {total} direct pose changes including reversals, no detours or garment jumps.')


def verify_contact(frame, neighbour, filename, direction):
    # A single injected rest drawing can pass an endpoint comparison even
    # though the next drawing uses a different body origin or costume.
    delta = np.count_nonzero(np.any(np.asarray(frame) != np.asarray(neighbour), axis=2))
    cloth = garment_delta(cloth_counts(frame), cloth_counts(neighbour))
    require(delta <= 700 and cloth <= 150,
            f'{filename} {direction} seam: {delta} changed pixels, garment delta {cloth}')


def verify_release(clip, cells, sheet):
    """Every drawing, including extended takes, must reach an exact pose."""
    label = clip['file'] + ' / releaseNext'
    steps = clip.get('releaseNext')
    require(isinstance(steps, list) and len(steps) == cells, label + ' size')
    require(all(type(i) is int and 0 <= i < cells for i in steps), label + ' index')
    ends = (0, clip['frames'] - 1)
    require(all(steps[i] == i for i in ends), label + ' endpoint')
    done = set(ends)
    for i in range(cells):
        path = set()
        while i not in done:
            require(i not in path, f'{label} cycle at {i}')
            path.add(i)
            i = steps[i]
        done.update(path)

    # An acyclic route straight to frame zero still causes a visible pop.
    # Check non-neighbour links against the actual atlas, not cached stats.
    tracks = clip.get('linger', {}).get('tracks', [range(clip['frames'])])
    neighbours = {(a, b) for row in tracks for a, b in zip(row, row[1:])}
    jumps = [(a, b) for a, b in enumerate(steps) if a != b and
             (a, b) not in neighbours and (b, a) not in neighbours]
    if jumps:
        samples = release.samples(sheet, clip)
        adjacent = np.diff(samples[:clip['frames']], axis=0)
        limit = release.join_limit(np.sum(adjacent ** 2, axis=1))
        a, b = zip(*jumps)
        changes = np.sum((samples[list(a)] - samples[list(b)]) ** 2, axis=1)
        # Allow for rounding of the dot products during index generation.
        require(changes.max() <= limit + .02,
                f'{label} abrupt shortcut {jumps[changes.argmax()]}')
    return len(jumps)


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
    verify_transitions(looks, originals)
    count = frames = 0
    releases = drawings = shortcuts = 0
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
                if clip['kind'] in ('pose', 'action'):
                    shortcuts += verify_release(clip, cells, im)
                    releases += 1
                    drawings += cells
                for i, direction, name in [(0,'from','source'),(n-1,'to','target')]:
                    x,y = (i%cols)*size,(i//cols)*size
                    frame = im.crop((x,y,x+size,y+size)).convert('RGBA')
                    pose = (clip.get(name,skin),clip[direction])
                    require(frame.tobytes() == originals[pose], filename+' / '+direction)
                    j = 1 if i == 0 else n - 2
                    x, y = (j % cols) * size, (j // cols) * size
                    verify_contact(frame, im.crop((x,y,x+size,y+size)).convert('RGBA'), filename, direction)
            if hold:
                for row in hold['tracks']:
                    require(len(row)>=n and min(row)>=0 and max(row)<cells, filename+' / hold')
            count += 1
            frames += n
    print(f'OK: {releases} release tables, {drawings} cells, {shortcuts} shortcuts checked.')
    print(f'OK: {len(looks)} looks, {len(swaps)} swaps, {count} sheets, {frames} frames. Clove matches the source.')


if __name__ == '__main__':
    verify()
