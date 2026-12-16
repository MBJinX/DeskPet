"""Additional exposures for three expressions. Each take shares the exact
entrance and release, and has its own timing for the breath and the blink.
The player chooses one completed time-to-cell map, once per performance.
"""
from math import pi, sin, tau
from hashlib import sha256
from affection import timing, blink, dust, half, small, sit, cards, NOTES

# Zero-based start/end of the held expression, splice, last particle, extra ticks.
# The shortest take is the original clip, including all of its transient effects.
CUES = {
    'tilt':   (60,115, 91,116, (0,24,44,61,77,91,106,123,141,165,195,233)),
    'cheeks': (63,152, 72, 72, (0,15,29,42,54,66,77,90,103,119,133,151)),
    'beaming':(82,164,134,190, (0,21,40,56,64,73,82,89,97,106,115,124))
}

def ease_breath(s, pose, note, anchor, tick, length):
    # Curves share value and slope at the splice. The upper body and the
    # braids lag the head. A small extra nod is reserved for the smile.
    # Use a shared library of subpixel steps, with one or two breaths.
    # During the heart burst keep the first breath on a common clock.
    start, duration = 0,length
    if note == 'beaming' and length >= 56:
        if tick <= 56: duration = 56
        else: start,duration = 56,length-56
    elif length > 119:
        mid = round(.53*length)
        if tick <= mid:duration=mid
        else:start,duration = mid,length-mid
    t = round(104*(tick-start)/(duration+1))/104
    local = tau*t
    amp = 1 if duration >= 48 else .62 if duration >= 28 else .27
    if start:amp *= .88
    swell = amp*sin(pi*t)**2
    drift = amp*sin(pi*t)**2*sin(local)
    tilt, y, chest, look, heat, smile, palms, guard = anchor
    if note == 'beaming':
        dy = -.89*swell + .28*drift
        angle = -.14*swell + .07*drift
    elif note == 'cheeks':
        dy = -.73*swell - .20*drift
        angle = -.15*swell + .083*drift
    else:
        dy = 1.16*swell + .39*drift
        angle = -.19*swell + .07*drift
    if note != 'beaming' and length >= 77:
        # Keep each eyelid pass short, even in the longest takes. The
        # closing blink in the original exit remains separated from it.
        center = round(length*(.54 if note=='cheeks' else .46))
        look = blink(tick/180, center/180, .9 if note=='tilt' else 1.06)
    angle *= .72 if pose in ('cross','side','knees') and s!='chunky' else 1
    phase = .048*drift - .029*swell
    return phase,(tilt+angle, y+dy, chest+.59*dy-.23*drift, look, heat, smile, palms, guard)

def extend(s, key, pose, original):
    note = key.split('-')[-1]
    enter, leave, cut, clear, lengths = CUES[note]
    n = len(original)
    assert n == NOTES[note][1]
    pose_timing = 'seat' if s=='chunky' else pose
    u0 = (cut-1)/(n-1)
    anchor = timing(pose_timing,note,u0)
    atlas = original.copy()
    ids = {sha256(pic.tobytes()).digest():i for i,pic in enumerate(atlas)}
    def add(im):
        sig = sha256(im.tobytes()).digest()
        if sig not in ids:
            ids[sig] = len(atlas)
            atlas.append(im)
        return ids[sig]
    def expose(u,acting,clock):
        if s=='clove' and pose in ('stand','ledge'):
            import clove
            return clove.paint(pose,note,u,acting,clock/(n-1))
        if s=='chunky':im = small(pose,u,note,acting)
        elif pose in ('stand','ledge'):im = half(s,pose,u,note,acting)
        else:im = sit(pose,u,note,acting)
        # Particles are on their own 48 Hz clock. They finish in flight
        # even when the character stays looking at the viewer.
        if clock < clear:dust(im,s,pose,note,clock/(n-1))
        return cards.clean_card(im)
    assert expose(u0,anchor,cut-1).tobytes() == original[cut-1].tobytes()
    tail = {}
    tracks = [list(range(n))]
    for length in lengths[1:]:
        track = list(range(cut))
        for tick in range(1,length+1):
            phase,act = ease_breath(s,pose,note,anchor,tick,length)
            track.append(add(expose(u0+phase,act,cut-1+tick)))
        for i in range(cut,clear):
            time = min(clear,i+length)
            if (i,time) not in tail:
                u = i/(n-1)
                tail[i,time] = add(expose(u,timing(pose_timing,note,u),time))
            track.append(tail[i,time])
        track.extend(range(clear,n))
        assert len(track)==n+length and track[:cut]==tracks[0][:cut] and track[-(n-clear):]==tracks[0][clear:]
        tracks.append(track)
    return atlas,dict(cells=len(atlas),start=enter,stop=leave,cut=cut,tracks=tracks)
