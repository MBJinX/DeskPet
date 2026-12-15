"""Pixel walk cycles with body-space depth, planted soles and independent secondary motion."""
from math import pi, sin, cos, tau, radians, atan2, hypot
from functools import lru_cache
from PIL import Image,ImageDraw
import yaw,standing,chunky,body
from yaw import blank,put,head,m,E,smooth,K,B,C,N,S,G,P,R,W
TROU='#cd2169';STRIPE='#8a164c';BRIGHT='#fa4a8e';COAT='#30293e';SOLE='#423750';LEATHER='#5b4e6d'
def pt(x,y):return round(x),round(y)
def path(d,vs,c,w):
    d.line([pt(*p) for p in vs],c,round(w),joint='curve')
def poly(d,vs,c):d.polygon([pt(*p) for p in vs],c)
def disk(d,x,y,r,c):
    r=round(r);x,y=pt(x,y);d.ellipse((x-r,y-r,x+r,y+r),c)
def band(d,x,y,rx,ry,c):d.rectangle([pt(x-rx,y-ry),pt(x+rx,y+ry)],c)
@lru_cache(None)
def rest(skin):
    return next(chunky.frames('seat')) if skin=='chunky' else standing.rig().render('stand',0)
from body import actor
# The same timings drive browser and native window motion.
ACTIONS={
    'profile-left': ('侧身向左走',132,-96,0,4,124,.44),
    'profile-right':('侧身向右走',132,96,0,4,124,.44),
    'approach': ('朝你走来',130,0,36,4,124,.56),
    'depart': ('转身走远',134,0,-36,5,125,.50),
    'turn': ('原地快转',24,0,0,0,23,.27)
}
def listings(home):
    return {k:(v[0],v[1],home,home,'action') for k,v in ACTIONS.items()}
PICK={k:v[-1] for k,v in ACTIONS.items()}
TRAVEL={k:dict(zip(('travelX','travelY','moveStart','moveEnd'),v[2:6])) for k,v in ACTIONS.items()}

# Entry/exit inks belong to the profile cycle. Do not change the standing rig's
# drawing or angle threshold for other poses.
def _entry_sleeve(im,j,shoulder,elbow,hand):
    from arms import mix, shift, disk, stroke, K, SKIN, TAT, ROSE, PINK
    d=ImageDraw.Draw(im)
    s=2*j-1
    def bone(f):
        return mix(shoulder,elbow,f/.415) if f<.415 else mix(elbow,hand,(f-.415)/.585)
    def across(f,y):
        a,b=(shoulder,elbow) if f<.415 else (elbow,hand)
        x,z=b[0]-a[0],b[1]-a[1]
        l=max(hypot(x,z),1)
        return shift(bone(f),-z*y/l,x*y/l)
    # A single contour around the three connected volumes, then the fabrics.
    stroke(d,shoulder,elbow,5,K);stroke(d,elbow,bone(.84),4,K)
    stroke(d,shoulder,elbow,3,SKIN)
    stroke(d,elbow,bone(.85),2,SKIN if not j else ROSE)
    if j:
        stroke(d,bone(.315),elbow,3,ROSE)
        for f in (.41,.61,.78):
            stroke(d,across(f,-2),across(f,2),1,PINK)
    else:
        # The two little blue curls wrap around the *upper* arm only.
        for f in (.171,.375):
            stroke(d,across(f,-1.8),across(f+.023,1.1),1,TAT)
            stroke(d,across(f+.023,1.1),across(f+.105,1.4),1,TAT)
        stroke(d,across(.31,2),across(.33,-.3),1,TAT)
    # Glove cuff and warm, rounded fingertips. Keep the hand in front of the cuff.
    for f,c,r in [(.815,K,2),(.8,'#3a2c46' if j else '#645478',1)]:
        stroke(d,across(f,-2.6),across(f,2.6),r,c)
    disk(d,hand,4,K);disk(d,hand,2,SKIN)
    stroke(d,across(.93,-1.6*s),across(.97,-1.6*s),1,SKIN)
    disk(d,across(.95,-1*s),0,'#fff0da')


class _ProfileEntry(standing.Rig):
    def arm(self,im,j,angle,bend,ox,oy):
        if not angle and not bend:return super().arm(im,j,0,0,ox,oy)
        sh,el=self.shoulders[j],self.elbows[j]
        pt=standing.rot(standing.rot(self.palms[j],el,radians(bend)),sh,radians(angle))
        joint=standing.rot(el,sh,radians(angle))
        _entry_sleeve(im,j,*[(x+ox,y+oy) for x,y in (sh,joint,pt)])
        return round(pt[0])+ox,round(pt[1])+oy


@lru_cache(1)
def _profile_entry():return _ProfileEntry()


def _profile_front(z):
    arms=[(-z*11,-z*3),(z*11,z*3)] if z*11>=4.1 else [(0,0)]*2
    return _profile_entry().assemble(0,2*z,0,z,z,[(0,0)]*2,arms,'open',z,0,z,[0,0])[0]


def front(z,f='open'):
    if z<.001 and f=='open':return rest('classic').copy()
    return standing.rig().assemble(0,2*z,0,z,z,[(0,0)]*2,[(-z*11,-z*3),(z*11,z*3)],f,z,0,z,[0,0])[0]

def timing(skin,k,i):
    assert skin=='classic'
    _,n,tx,ty,start,end,_=ACTIONS[k]
    if i==0 or i==n-1:return rest(skin).copy()
    if k=='turn':
        # Eleven exposure frames cover the entire rotation. Only one is rear.
        if i<4:return front(i*.4)
        if i>=15:return front(1.25*(1-E(i,15,23)), 'glee' if i<20 else 'open')
        direction=90 if i<9 else 180 if i==9 else -90
        w=sin(pi*(i-3)/12)
        return actor(direction,0,spin=.18+.24*w,lift=3*w,mood='glad' if i>9 else 'open')
    phase=pi*min(1,max(0,(i-start)/(end-start)))*6
    active=E(i,start-1,start+4)*(1-E(i,end-4,end+1))
    if tx:
        if i<start:return _profile_front(.74*E(i,0,start))
        if i>end+2:return _profile_front(.76*(1-E(i,end+3,n-1)))
        return actor(90 if tx>0 else -90,0,phase=phase,walk=active,
                     nod=-.58*sin(phase),mood='blink' if 60<=i<65 else 'open')
    if k=='depart':
        if i<2:return front(.4)
        if i<start:return actor(90,0,spin=.11*(i-1))
        if i>end+3:return front(.85*(1-E(i,end+4,n-1)))
        if i>end:return actor(-90,0,spin=.1*(end+4-i))
        return actor(180,0,phase=phase,walk=active)
    # Prepare the front heel over four frames before the window moves, and
    # draw both heels level again after the final planted frame. No extra
    # easing is applied to the feet inside the 120-frame travel interval.
    if i<start or i>end:
        pre=E(i,0,start) if i<start else 1-E(i,end,n-1)
        lift=round(3*pre)
        return standing.rig().assemble(0,0,0,0,0,[(0,lift),(0,-lift)],
               [(0,0),(0,0)],'open',phase,pre*.08,pre*.4,[0,0])[0]
    return actor(0,0,phase=phase,walk=active,mood='glee' if 73<=i<98 else 'closed' if 45<=i<50 else 'open')
def frames_for(skin,k):
    for i in range(ACTIONS[k][1]):yield timing(skin,k,i)
def twinkle(d,x,y,r,c):
    r=round(r)
    if r<1:return
    x,y=pt(x,y)
    for i in range(-r,r+1):
        w=round(max(0,(1-abs(i)/r)**2)*r*.88)
        d.line((x-w,y+i,x+w,y+i),c)
    if r>2:disk(d,x,y,r*.28,W)
def rings(pic,i,n,sign):
    # Two curved ribbons weave behind the plaits and across the costume,
    # with a brief heart and checker-stitch at the actual hand-off.
    fade=E(i,12,33)*(1-E(i,51,n-25))
    if not fade:return pic
    back=blank();under=ImageDraw.Draw(back);front=ImageDraw.Draw(pic)
    tau0=(i-9)/n
    for j in range(2):
        ph=sign*4.0*tau*tau0+j*pi
        for a in range(38):
            t=a/37;ang=ph+sign*(t-1)*3.85
            r=(42+19*fade)+3.3*sin(ang*2)
            y=118-79*E(i,22,72)+18*sin(ang)+6.5*sign*cos(ang)+(j-.5)*22
            x=80+cos(ang)*r
            dest=front if sin(ang)>0 else under
            rr=fade*(.18+t*3)
            if rr>=.44 and not (i>56 and 43<x<116 and y<94 and sin(ang)>0):
                if a:
                    path(dest,[(lastx,lasty),(x,y)],('#f13f91','#13b0fb')[j],max(1,round(2.5*rr)))
                    path(dest,[(lastx,lasty-1),(x,y-1)],('#ffabd2','#6cf9ff')[j],max(1,round(1.3*rr)))
                if a==37:twinkle(dest,x,y,6*fade,W)
            lastx,lasty=x,y
    burst=sin(pi*E(i,32,64))
    for j in range(16):
        f=(tau0*2+j*.346)%1; theta=tau*j/16+sign*tau*tau0*.44
        x=80+(50+18*f)*cos(theta);y=80+(55+11*f)*sin(theta)
        r=fade*abs(sin(pi*f))*(3.2+1.3*(j%3))
        twinkle(front,x,y,r,[G,C,'#ff60a5',W][j%4])
    if burst>.2:
        for j in range(6):
            t=sign*tau*tau0*1.75+tau*j/6
            twinkle(front,80+cos(t)*34*burst,83+sin(t)*28*burst,(burst-.2)*5,('#ff97ce',G,W)[j%3])
        st=standing
        st.bean(front,80,85-7*E(i,32,64),1.55*(burst-.2))
    put(back,pic)
    return back
SWAP_N=64
def seated(t):
    if t==0:return rest('chunky').copy()
    # Hold the heels fixed while both hands go up to the cheeks.
    k=E(t,0,20)
    face='soft' if t>=11 else 'half' if t>=8 else 'open'
    arms=((k,(28,55),(31,48)),(k,(55,55),(53,48)))
    o=blank()
    chunky.pose(o,face,hy=-.95*k+.63*sin(pi*k*2),t=.16*t,energy=k*.63,spread=.48*k,arms=arms)
    chunky.close_seams(o)
    out=blank();put(out,o,0,1)
    return out
def costume_pose(skin,t,sign):
    if skin=='chunky':return seated(t*23/31)
    # Both full-height outfits use the same front-facing anticipation and reveal.
    if skin=='clove':
        import clove
        return clove.costume(t,sign)
    from cards import cast
    rig=cast(skin)
    if not t:return rig.render('stand',0)
    z=E(t,0,28)
    up=E(t,18,31)
    pic=rig.assemble(0,1.8*z-3*up,0,.8*z-2*up,1.5*z-3*up,
            [(0,0),(0,0)],[(-z*59,-z*18),(z*59,z*18)],'glee' if t>13 else 'open',
            t*.18,z,4*z,[-sign*z*3]*2)[0]
    if hasattr(rig,"wardrobe"):
        from cards import clean_card
        return clean_card(pic)
    return pic
def swap(src,dst,i):
    sign=1 if (src,dst) in (('classic','chunky'),('chunky','elf'),('elf','classic')) else -1
    pic=costume_pose(src if i<32 else dst,min(i,63-i),sign)
    pic=rings(pic,i*95/63,96,sign)
    if 'elf' in (src,dst):
        d=ImageDraw.Draw(pic)
        for j in range(11):
            t=((i+j*5.71)/52)%1
            size=sin(pi*t)*E(i,5,22)*(1-E(i,43,61))
            if size<.1:continue
            x=(21 if j%2 else 138)+sin(t*tau+j)*9
            y=10+136*t
            for z in range(3):
                a=pi*z/3+t
                dx,dy=cos(a)*5*size,sin(a)*5*size
                path(d,[(x-dx,y-dy),(x+dx,y+dy)],'#fffaf0' if j%3 else '#6affde',1)
            disk(d,x,y,size,G if j%2 else W)
    return pic
