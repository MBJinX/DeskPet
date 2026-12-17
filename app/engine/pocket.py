"""Retarget the floor props to the supplied E1 rig in its native 80-unit coordinates."""
from contextlib import contextmanager
from functools import lru_cache
from math import sin,cos,tau,pi
from PIL import ImageDraw
import affection, chunky as big, sitfun, patclassic, seated as floor, cards
from floorpack import source_key, PICK as floor_picks

EXTRA={
    'side':('并腿侧坐',224,'side','side','pose'),
    'ledge':('卡片坐',224,'ledge','ledge','pose'),
    'fold-side':('转身侧坐',46,'seat','side','transition'),
    'on-edge':('挪到卡片边',48,'seat','ledge','transition'),
    'fold-knees':('收腿抱膝',44,'cross','knees','transition'),
    'cross-side':('转身侧坐',46,'cross','side','transition'),
    'knees-side':('松手侧坐',44,'knees','side','transition'),
    'cross-edge':('舒腿坐到卡片边',46,'cross','ledge','transition'),
    'knees-edge':('松手坐到卡片边',44,'knees','ledge','transition'),
    'side-edge':('转身坐到卡片边',46,'side','ledge','transition'),
}
PICK={**floor_picks,**cards.PICK}


@lru_cache(None)
def listing_for_build(skin):
    import bigfun,patbig,surprises,tender_chunky
    existing={**big.CLIPS,**bigfun.CLIPS,**patbig.CLIPS,**surprises.CLIPS,**tender_chunky.CLIPS}
    shared={**sitfun.CLIPS,**patclassic.CLIPS,**affection.listing('classic'),**floor.CLIPS,
            **{k:c for k,c in cards.listing('classic').items() if k.startswith('card-') or k=='pet-ledge'}}
    specs=dict(EXTRA)
    for k,c in shared.items():
        if c[4]!='action' or c[2]=='stand':continue
        if k in existing and c[2]==existing[k][2] and c[0]==existing[k][0]:continue
        if k in existing and (k.startswith('pet-') or k.endswith(('-cheeks','-beaming','-tilt'))):continue
        specs['sit-'+k if k in existing else k]=c
    return specs


def finish(pic):
    big.close_seams(pic)
    out=big.sheet()
    big.stamp(out,pic,0,1)
    return out


def body(im,pose,face='open',x=0,y=0,wave=0,flick=0,arms=None,amount=1,kick=0,lift=0):
    mood={'laugh':'happy','glee':'happy','giggle':'happy','sleep':'closed','low':'half',
          'chew':'nibble','squeeze':'pinch','surprise':'star'}.get(face,face)
    return big.pose(im,mood,.5*x,.48*y,wave,.65*abs(sin(wave)),int(pose=='cross'),
                    int(pose=='knees'),lift,arms=arms,flick=flick*.38,
                    side=amount if pose=='side' else 0,ledge=amount if pose=='ledge' else 0,kick=kick)


def reach(j,weight,wrist,elbow=None):
    # Action props remain on the 160 px canvas. The large head puts the mouth higher.
    p=(wrist[0]*.5,(wrist[1]-2)*.5)
    mid=elbow and (elbow[0]*.5,(elbow[1]-2)*.5)
    if mid is None:mid=(min(32,p[0]-2) if j==0 else max(52,p[0]+2),min(60,p[1]*.5+30))
    return (weight,mid,p)


class Pocket:
    name='chunky'
    def scene(self,scene,mood,x,y,flick):
        im=big.sheet()
        hands=[reach(j,*move[:3]) if move else None for j,move in enumerate(scene.arms)]
        pts=body(im,scene.pose,mood,x,y,scene.a*2,flick,hands)
        big.stamp(im,scene.hold,0,-1)
        big.stamp(im,scene.grip,0,-1)
        big.grasp(im,pts)
        out=finish(im)
        base=scene.back
        floor.put(base,out);floor.put(base,scene.front)
        return base

    def compose(self,pose,face,x,y,wave,flick,cup,hug,squeeze,pet):
        im=big.sheet()
        hands=[]
        for j,side in enumerate((-1,1)):
            if cup:hands.append(reach(j,cup,(86+side*20,90-side*3)))
            elif hug or squeeze:hands.append(reach(j,max(hug,min(1,abs(squeeze)*.32)),(82+side*13,118)))
            else:hands.append(None)
        pts=body(im,pose,face,x,y,wave,flick,hands)
        if pet and pet[0]!='behind':
            big.stamp(im,pet[1],0,-1)
            if pet[0]=='lap':big.grasp(im,pts)
        out=finish(im)
        if pet and pet[0]=='behind':
            base=pet[1].copy();floor.put(base,out);return base
        return out


@contextmanager
def dressed(skin):
    token=floor.costume.set(Pocket())
    try:yield
    finally:floor.costume.reset(token)


@lru_cache(None)
def rest(pose):
    if pose in ('cross','knees','seat'):return next(big.frames(pose))
    im=big.sheet();body(im,pose)
    return finish(im)


def change(start,end,t):
    """Fold one knee at a time, keeping the seating height of the 80-unit rig."""
    im = big.sheet()
    u = floor.curve(t,.055,.93)
    lift = sin(pi*u)**2
    pivot = int(end=='side')-int(start=='side')
    def weight(pose):
        return (1-u if start==pose else u if end==pose else 0)
    # Brace with open hands just before the heels cross, then regrip.
    free = floor.span(t,.025,.32,.54,.89)
    arms = ((free,(29,55),(26,57)),(free,(54,56),(58,57)))
    big.pose(im,'half' if .32<t<.42 else 'open',-pivot*1.25*lift,-1.3*lift,
             tau*t,lift,c=weight('cross'),k=weight('knees'),side=weight('side'),
             ledge=weight('ledge'),lift=lift,spread=.62*lift,arms=arms,flick=1.1*lift)
    return finish(im)


def frame(key,i,n,pose):
    t=i/(n-1);a=tau*t
    g=floor.span(t,0,.22,.77,1)
    im=big.sheet()
    if key in ('fold-side','on-edge'):
        u=floor.curve(t,.04,.94)
        body(im,pose,'half' if .3<t<.42 else 'open',-2*g,-3*sin(pi*u),a,g,
             amount=u,lift=sin(pi*u))
    elif key in ('side','ledge'):
        body(im,pose,big.blink(i,39) or big.blink(i,151) or 'open',
             sin(a),-1.36*sin(a*2),a*2,kick=.68*sin(3*a))
    else:
        f={'card-wink':'wink','card-laugh':'happy','card-doze':'closed','card-bubble':'blow','pet-ledge':'soft'}.get(key,'open')
        arms=[None,None]
        if key=='card-wink':arms[1]=reach(1,g,(119,82+5*sin(3*a)))
        if key=='card-laugh':arms=[reach(j,g,(83+s*20,90-4*s)) for j,s in enumerate((-1,1))]
        dy=3*g if key=='card-doze' else 2*g*sin(4*a)
        body(im,'ledge',f if g>.3 else 'open',g*sin(2*a),dy,a,g,arms,
             kick=2.6*g*sin(4*a) if key=='card-kick' else 0)
        d=ImageDraw.Draw(im)
        if key=='card-bubble':floor.bubble(d,72*t,86,84+dy,'#fb7ab8')
        if key in ('card-wink','pet-ledge'):floor.star(d,134,39-10*g,round(9*g),'#ffe478')
        if key=='card-doze' and g>.2:
            for j in range(2):
                x,y=123+10*j,29-12*j-round(6*g)
                d.line((x,y,x+7,y,x,y+7,x+7,y+7),'#9769df',2)
    return finish(im)


def frames_for(skin,key):
    _,n,start,end,kind=listing_for_build(skin)[key]
    k=source_key(key)
    notes=k.split('-')[-1]
    if k in sitfun.CLIPS:source=sitfun.frames(k)
    elif k in patclassic.CLIPS:source=patclassic.frames(k)
    elif k in floor.CLIPS and kind=='action':source=floor.frames(k)
    elif notes in affection.NOTES:
        source=(affection.sample('chunky',start,notes,i/(n-1)) for i in range(n))
    elif kind=='transition' and start!='seat':
        source=(change(start,end,i/(n-1)) for i in range(n))
    else:source=(frame(k,i,n,end) for i in range(n))
    for i,pic in enumerate(source):
        if i==0:yield rest(start)
        elif i==n-1:yield rest(end)
        else:yield cards.clean_card(pic)
