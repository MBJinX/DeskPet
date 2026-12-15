"""Re-stage the original homepage cels at 48 Hz. Curves are sampled at half ticks.
Props get extra canvas space in flight. The portable cell remains 160 px across.
"""
from functools import lru_cache
from math import sin,cos,tau,pi
from PIL import Image,ImageDraw
import standing as st, elf
from standing import blank,put,ease as E,span as H,pulse as P,star,heart
from home.perch import Perch,JUMPS,path as jump_path
from home.travel import Actor

ROWS=[
 ('ledge','卡片坐',193,.0),('on-edge','坐到卡片边',53,.58),
 ('fire','右侧星弹连发',151,.39),('fire-left','左侧星弹连发',151,.55),
 ('ride','骑鲨鱼火箭',384,.419),('parachute','彩伞飘降',167,.457),
 ('jump-up','向右摘星',107,.459),('jump-down','向左蹦跳',99,.45),
 ('pet-ledge','摸头冒星星',120,.42),('card-kick','晃脚丫',67,.412),
 ('card-wink','闪亮剪刀手',99,.35),('card-laugh','捧脸大笑',119,.51),
 ('card-doze','坐着打盹',215,.32),('card-bubble','糖泡泡破啦',143,.483)]
def listing(skin):
    return {k:(('圣诞小火车' if k=='ride' else '右侧雪花连发' if k=='fire' else '左侧雪花连发' if k=='fire-left' else name) if skin=='elf' else name,n,'stand' if k=='on-edge' else 'ledge','ledge','transition' if k=='on-edge' else 'pose' if k=='ledge' else 'action') for k,name,n,_ in ROWS}
PICK={k:a for k,_,n,a in ROWS}
DUR={k:n for k,_,n,_ in ROWS}
def cast(skin):
    if skin not in ('classic','elf'):
        import couture
        return couture.rig(skin)
    return elf.rig() if skin=='elf' else st.rig()
@lru_cache(None)
def doll(skin):
    actor=Perch(skin,cast(skin))
    src=cast(skin).faces
    for k in actor.heads:
        if k in src:actor.heads[k]=src[k].crop((0,0,160,80))
    return actor
@lru_cache(None)
def traveler(skin):
    a=Actor(skin)
    import classicface
    # These particular storyboards use the inclined homepage pose.
    a.heads={k:v.copy() for k,v in doll(skin).heads.items()}
    for k,im in a.heads.items():
        if k in classicface.CAT_FACES:classicface.cat(im,1,skin=skin)
    a.rest=doll(skin).idle(0)
    return a
def fit(im,z=1,source=(80,80),target=(80,80)):
    """Uniform step in stage depth, with a protected transparent border."""
    x,y,r,b=im.getbbox()
    z=min(z,155/(b-y),155/(r-x))
    size=tuple(round(n*z) for n in im.size)
    dest=blank()
    if size!=im.size:im=im.resize(size,0)
    x,y,r,b=im.getbbox()
    dx=min(158-r,max(2-x,round(target[0]-source[0]*z)))
    dy=min(158-b,max(2-y,round(target[1]-source[1]*z)))
    put(dest,im,dx,dy)
    return dest
def zoomRide(a,i):
    # Leave on the same arc as the return. The original illustrated ride
    # is evaluated continuously, including the hanging boots and both plaits.
    t=min(i,DUR['ride']-1-i)
    opening=E(t,0,29)
    ready=E(t,15,31)
    j=((i-21)*.46)%36
    wave=sin(tau*j/36)
    ride=a.cruiser(j,ready,opening,t)
    z=1-.445*opening
    cx=80+7*ready
    cy=80+18*sin(pi*opening)-22*opening
    cy=cy*(1-ready)+(69+3.6*wave)*ready
    out=fit(ride,z,source=(156,80),target=(cx,cy))
    d=ImageDraw.Draw(out)
    for n in range(11):
        u=(i/29+n*.198)%1; f=sin(pi*u)*E(t,22,41)
        x=145-130*u;y=19+(n*19%29)+(88 if n%2 else 0)
        if f>.17:
            d.line((round(x),y,round(x+9*f),y),('#54deff','#fe6b9f','#ffe073')[n%3],2)
            star(d,x,y,round(f*3),'#fff2c1')
    for n in range(10):
        u=E(t,13,34)
        px=80+65*cos(n*.628+u)*u
        py=101+43*sin(n*.628+u)*u
        if py<89 and abs(px-84)<29:continue
        star(d,px,py,6*sin(pi*u),['#ff5797','#42dfff','#ffe466'][n%3])
    return out
def offset(k,i,n):
    if k=='ride':
        a=E(i,0,38);b=E(i,38,n-34);c=E(i,n-34,n-1)
        return round(-48*a+105*b-57*c),round((-19-8*sin(i*.101))*a*(1-c))
    if k in JUMPS:return jump_path(k,i)
    return 0,0
PATHS={k:[offset(k,i,DUR[k]) for i in range(DUR[k])] for k in ('ride','parachute','jump-up','jump-down')}

def frame(skin,k,i):
    a=doll(skin);n=DUR[k];t=i/(n-1)
    if i in (0,n-1):
        return cast(skin).render('stand',0) if k=='on-edge' and i==0 else a.idle(0)
    if k=='ledge':
        j=i/2
        return fit(a.idle(j,'closed' if 53<=i<60 or 157<=i<162 else 'half' if 51<=i<62 or 155<=i<164 else 'open'))
    if k=='on-edge':return fit(a.sit(i,n))
    if k=='pet-ledge':
        w=H(t,.04,.23,.72,.97)
        im=a.frame('happy' if w>.73 else 'half' if w>.35 else 'open',tau*t,round((1+sin(3*tau*t))*w*2),w*3,w*2,'cup',w)
        for j in range(5):
            f=H(t,.09+j*.081,.17+j*.081,.3+j*.081,.52+j*.081)
            star(ImageDraw.Draw(im),80+(-1)**j*(50+4*j),61-j*9-f*11,7*f,'#ff5896' if j%2 else '#ffd51b')
        return fit(im)
    if k=='ride':return zoomRide(a,i)
    if k in ('fire','fire-left'):
        return fit(a.side_view(i,n,k=='fire-left'))
    if k in JUMPS:return fit(a.leap(k,i))
    return fit(a.pose(k[5:],i/2))
def clean_card(pic):
    # During a change of scale a single dark contour pixel can be cut
    # loose. Retain all detached stars and adjacent or diagonal outlines.
    import numpy as np
    a=np.array(pic)
    mask=a[:,:,3]!=0
    lone=mask.copy()
    for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
        lone &= ~(np.roll(mask,(dx,dy),axis=(0,1)) | np.roll(mask,(-dx,-dy),axis=(0,1)))
    if not lone.any():return pic
    a[lone & (a[:,:,:3].max(2)<85)]=0
    return Image.fromarray(a)
def frames_for(skin,k):
    for i in range(DUR[k]):yield clean_card(frame(skin,k,i))
