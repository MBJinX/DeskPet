"""Hand-keyed body controls for the local Clove artwork. All anchors are
on the 160 px stage. No scale changes are needed when sitting or waving."""
from math import tau,pi,hypot,atan2
from cloveface import *
from standing import ease as E,span as H,pulse as F,heart,star
import cards
def mix(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
def add(a,x=0,y=0):return (a[0]+x,a[1]+y)
def finish(im):
    l,t,r,b=im.getbbox()
    if min(l,t,160-r,160-b)<2:im=cards.fit(im)
    return cards.clean_card(im)
def stamp(im,x,y,r,col):
    if r<=0:return
    star(ImageDraw.Draw(im),x,y,r,col)
def dotted(d,x,y,a,cols):
    for j,row in enumerate(a):
        for i,c in enumerate(row):
            if c in cols:d.point((x+i,y+j),cols[c])
import cloveplates as native
@lru_cache(80)
def shoe(j,angle):
    tile=native.BOOTS[j]
    return tile.rotate(angle,resample=Image.Resampling.NEAREST,center=(15,15)) if angle else tile
def leg(im,j,px,py,foot,rot,sit,turn=0):
    # Preserve the two slightly different sneakers and the butterfly
    # stitches on each stocking. Lift the foot from the ankle joint.
    s=2*j-1
    cx=(68,90)[j]
    fx,fy=pt(*foot)
    y0=123+py
    end=134+fy
    if end>y0-3:
        v=np.arange(y0,max(y0+1,end+(4 if rot or turn else 0)))
        ratio=np.clip((v-y0)/max(1,end-y0),0,1)
        off=np.rint(px*(1-ratio)+fx*ratio+s*1.5*sit*sin(pi*.5)*np.sin(ratio*3.14)).astype(int)
        sy=np.rint(np.minimum(133,123+11*ratio)).astype(int)
        buf=native.SOCK[j][sy[:,None],(np.arange(160)[None,:]-off[:,None])%160]
        put(im,Image.fromarray(buf),0,y0)
    if turn:
        from clovewalk import step_shoe
        boot=step_shoe(j,round(rot),turn)
    else:boot=shoe(j,round(rot))
    put(im,boot,cx-15+fx,128+fy)
def tube(d,a,b,r,c):
    line(d,[a,b],c,2*r+1)
    dot(d,*a,r,c);dot(d,*b,r,c)
def band(d,a,b,r,c,w=1):
    x,y=a;dx,dy=b[0]-x,b[1]-y
    l=max(.1,hypot(dx,dy))
    line(d,[(x-dy*r/l,y+dx*r/l),(x+dy*r/l,y-dx*r/l)],c,w)
def upper(im,j,a,b):
    d=ImageDraw.Draw(im)
    q=mix(a,b,.72)
    tube(d,a,q,6,K);tube(d,q,b,5,K)
    tube(d,a,q,4,'#cf4597');dot(d,*b,4,'#6f2376')
    tube(d,add(a,-.4,-1),add(q,-.4,-1),3,P)
    line(d,[add(a,-1,-2),add(mix(a,b,.47),-1,-2)],'#ffb7d6',2)
    band(d,q,b,4,SUN,2);band(d,mix(a,b,.86),b,4,'#922a96',2)
    dot(d,*mix(q,b,.22),1,'#c62f9d')
def lower(im,j,b,h):
    d=ImageDraw.Draw(im)
    a=mix(b,h,.18);end=mix(b,h,.72)
    tube(d,a,end,5,K);tube(d,a,end,3,'#b3a1c6')
    tube(d,add(a,-.3,-.8),add(end,-.3,-.8),2,MILK)
    line(d,[add(a,-.5,-2),add(end,-.5,-2)],W)
    band(d,mix(b,h,.48),h,3,'#50385d',1)
    band(d,mix(b,h,.67),h,4,L,2);band(d,end,h,3,MILK,3)
    band(d,mix(b,h,.80),h,3,K,1)
    mid=mix(b,h,.60)
    dot(d,*mid,2,MILK)
    for p in (-1,1):line(d,[add(mid,-1,-p),add(mid,1,p)],DARK)
# A spread palm, the V sign and the level palm used when casting a
# spell are individual cels. The outlines stay one pixel wide even when
# fingers separate. The thumb always faces back toward the subject.
POSES={
    'greet':('......##......',
             '...##.##.##...',
             '..#sh#lh#ss#..',
             '..#ls#ls#ss#..',
             '..#ls#ls#ss###',
             '..#ls#ss#ss#s#',
             '.##lsrssrss#s#',
             '#shssssssssrs#',
             '#lshssssssssr#',
             '.#lssshsssssr#',
             '..#lsssrsssss#',
             '..#lsssrsssr#.',
             '...#sssssrr#..',
             '....#rrrhr#...',
             '.....#####....'),
    'v':('..###.....###.',
         '.#sl#.....#ls#',
         '.#lsr#...#rls#',
         '..#ls#...#ls#.',
         '..#lsr#.#rls#.',
         '...#ls###ls#..',
         '...#lsr#rls#..',
         '....#sssss#...',
         '...#llsssss#..',
         '..#lssrrrrss#.',
         '..#sshlssrls#.',
         '..#ssshrshss#.',
         '...#ssshssr#..',
         '....#rrrhr#...',
         '.....#####....'),
    'present':('..............',
               '..............',
               '..............',
               '..............',
               '..............',
               '..............',
               '..............',
               '..###.........',
               '.#slh#...####.',
               '.#slhh###lhls#',
               '.#slssssssssr#',
               '.#ssssssssrr#.',
               '..#ssssrrr##..',
               '..#rrrh###....',
               '...####.......')}
@lru_cache(6)
def posehand(mode,j):
    tile=blank((14,15));d=ImageDraw.Draw(tile)
    dotted(d,0,0,POSES[mode],{'#':K,'l':HI,'s':SK,'r':SH,'h':'#ffc39d'})
    return tile if j else tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
def fingers(im,j,h,mode='rest'):
    x,y=h;d=ImageDraw.Draw(im);s=2*j-1
    def tip(coords,r=1,c=SK):
        path=[(x+u*s,y+v) for u,v in coords]
        tube(d,path[0],path[-1],r+1,K);tube(d,path[0],path[-1],r,c)
    if mode in POSES:
        put(im,posehand(mode,j),x-7,y-10)
        return
    if mode=='cup':
        from affection import fingers as palm
        put(im,palm(j),x-5,y-8);return
    if mode=='wave':
        for a,b in [(3,-6),(.5,-8),(-2,-7),(-5,-3)]:
            tip([(a*.6,0),(a,b)])
    if mode=='peace':
        tip([(0,0),(-3,-9)]);tip([(1,0),(4,-8)])
    if mode=='point':tip([(-1,0),(-1,-7)])
    if mode=='flat':
        tip([(-2,-1),(-4,-3)]);tip([(0,0),(6,-1)])
    if mode=='love':tip([(-1,-1),(-3,-4)])
    dot(d,x,y,5,K);dot(d,x,y,3,SH);dot(d,x,y-1,3,SK)
    if mode in ('wave','peace','point','love'):
        box(d,x-2,y-4,5,4,SK)
    if mode=='wave':line(d,[(x-s*3,y),(x-s*2,y+1)],SH,1)
    if mode in ('grip','peace','point','love'):
        for i in [0,2]:line(d,[(x-2*s,y+i),(x,y+i)],SH,1)
        line(d,[(x-3*s,y-1),(x-2*s,y-2),(x+s,y-2)],HI,1)
    else:box(d,x-2,y-2,2,1,HI)
def limb(j,sh,at,weight,seat,curve):
    # Fold the elbow towards the viewer as the hand sweeps past the
    # elbow. Its projection becomes shorter through the middle of the arc.
    s=2*j-1
    p=add(sh,s*((9 if not j else 8)+2*seat),26+seat*1.5);e=add(sh,s*(4+2*seat),12)
    if weight<=0:return sh,e,p
    dx,dy=at[0]-sh[0],at[1]-sh[1]
    reach=max(1,hypot(dx,dy))
    # The projected upper arm turns out when folding toward the middle,
    # down when reaching out and up. Both short arcs share a common bend.
    t=min(1,max(0,.54+.039*dx*s))
    fold=min(13,(max(0,15.6**2-(reach/2)**2))**.5)
    el=add(mix(sh,at,.44),s*fold*(.94-.68*t),fold*(.50+.54*t))
    if dy>12:el=add(mix(sh,at,.5),s*fold*.59,fold*.1)
    if dy<-9 and dx*s<4:el=(at[0]+s*4,at[1]+15)
    w=weight
    track=sin(pi*w)
    return sh,add(mix(e,el,w),s*curve*.36*track,.7*track),add(mix(p,at,w),s*curve*track,1.25*track)
def hand(x,y,w=1,mode='rest',arc=5):return ((x,y),w,mode,arc)
def touch(j,dx,dy,tilt,w):
    x,y=pivot((63,99)[j],(71,67)[j],round(tilt*2)/2)
    return hand(x+round(dx),y+round(dy),w,'cup',7)
ARM_DATA=[np.array(v) for v in native.ARMS]
def relaxed(im,j,sh,b,h,cx,cy):
    # In the first few pixels of a lift the source cuff is still in view.
    base=(59 if j==0 else 100,112)
    ax,ay=h[0]-base[0]-cx,h[1]-base[1]-cy
    if abs(ax)>.32 or abs(ay)>.32:
        oy=round(ay)
        r=np.arange(82,117+oy)
        t=np.clip((r-85)/(27+oy),0,1)
        sy=np.clip(np.rint(r-oy*t).astype(int),82,116)
        disp=np.rint(ax*t).astype(int)
        q=ARM_DATA[j][sy[:,None],(np.arange(160)[None,:]-disp[:,None])%160]
        put(im,Image.fromarray(q),cx,82+cy)
    else:put(im,native.ARMS[j],cx,cy)
def body(seat=0,dx=0,dy=0,tilt=0,look='open',lips='cat',warm=0,ch=0,hx=0,hy=0,
         hands=(None,None),feet=((0,0),(0,0)),wind=0,back=None,eye=0,portrait=None,shoe_turn=0):
    im=back if back is not None else blank()
    d=ImageDraw.Draw(im)
    cx,cy=pt(.57*dx+.43*hx,ch-1.7*seat)
    px,py=pt(hx,hy-3*seat)
    for j,s in enumerate((-1,1)):
        off=feet[j];rot=off[2] if len(off)>2 else 0
        fx=off[0]+s*(5 if not j else 2)*seat
        fy=off[1]-seat*(9 if not j else 1)
        leg(im,j,px,py,(fx,fy),rot+(-14 if not j else 6)*seat,seat,shoe_turn)
    put(im,native.SHORTS,px,104+py)
    dy-=2*seat
    if pt(dx,dy)!=(cx,cy) or abs(tilt)>1:
        tube(d,(80+round(dx),72+round(dy)),(80+cx,81+cy),4,K)
        tube(d,(80+round(dx),73+round(dy)),(80+cx,80+cy),2,SH)
    fore=[]
    for j,s in enumerate((-1,1)):
        sh=((68,92)[j]+cx,86+cy)
        at,w,m,arc=hands[j] or ((0,0),0,'rest',0)
        a,b,p=limb(j,sh,at,w,seat,arc)
        if m in POSES and w>0:
            dr=max(0,10.2-hypot(p[0]-b[0],p[1]-b[1]))
            p=add(p,s*.77*dr,-.24*dr)
        grip=m if w>.60 else 'rest'
        original=grip=='rest' and abs(p[0]-cx-(59,100)[j])<5.5 and abs(p[1]-cy-112)<5
        if original:relaxed(im,j,sh,b,p,cx,cy)
        else:
            for yy in range(82,103):
                x1=(68 if not j else 93)+cx
                d.line((x1,yy+cy,x1+(3 if not j else -3),yy+cy),K)
            upper(im,j,a,b)
        fore.append((b,p,grip,original))
    put(im,native.COAT.resize((160,28+py-cy),0),cx,76+cy)
    f=portrait if portrait is not None else head(round(tilt*2),look,min(3,max(0,round(warm*3))),lips,round(wind),round(eye))
    put(im,f,dx,dy)
    for j,(b,p,m,original) in enumerate(fore):
        if not original:lower(im,j,b,p)
    for j,(b,p,m,original) in enumerate(fore):
        if not original:fingers(im,j,p,m)
    return im,[pt(*p) for b,p,m,original in fore]
