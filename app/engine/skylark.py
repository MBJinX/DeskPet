"""Desktop travel and pixel effects in stage space. Sprites stay 160 square.
Air control samples use ten-thousandths of the available monitor rectangle,
measured from top left. Changes of direction get a separate head-on drawing.
"""
import math
from math import pi,sin,cos,tau
from PIL import Image,ImageDraw
import numpy as np
from standing import star,heart,blank,put,ease as E,span as H,unroll
from showtime import Pen,shark_pose,carousel_pose,candy,bubble
from stunts import fish_lip
K='#21173d';D='#494577';B='#64dafa';P='#ff4d93';G='#ffd531';V='#ac93ff'
W='#fffae1'; A='#65faff';R='#ec1648'
CHANGES=(121,233,304)
def flight(i,n=384):
    # ax and ay are the weights of the launch position. With that reference
    # even a flight launched at the very edge comes back to exactly that edge.
    ax=1-E(i,18,121)+E(i,304,n-18)
    x=.979*E(i,18,121)-.962*E(i,121,233)+.615*E(i,233,304)-.632*E(i,304,n-18)
    e=H(i,13,77,304,n-13)
    y=unroll(i,[(0,.075),(76,.075),(146,.70),(214,.09),(284,.79),(341,.26),(n,.26)])
    return [round(a*10000) for a in (ax,x,1-e,y*e)]
def locate(route,x,y,w,h):
    ax,dx,ay,dy=[m*.0001 for m in route]
    r=x>w*.5
    if r:x=w-x
    x=ax*x+dx*w
    return round(w-x if r else x),round(ay*y+(1-ay-dy if y<h*.38 else dy)*h)
def banking(s,i):
    # Create depth by yawing the fins, tucking the boots behind the fairing
    # and folding the plaits. There is no rotation of a flat sprite.
    import cards
    from collection import NEW
    c=80;ice=s=='elf'
    clothes={'heartseeker':('#842156','#66304a','#ffc23f','#e91c68','#ffacdc'),'star':('#582966','#583272','#ff973d','#453886','#ff7588'),'crimson':('#ffdec1','#ffe9c5','#edbf72','#301247','#ed326d'),'firecracker':('#be0015','#291737','#ffcb32','#b8011e','#ef5237')}
    legs,shoes,trim,metal,wing=clothes.get(s,(R if ice else '#a62565','#494065',B if not ice else W,D,G if ice else P))
    u=min(CHANGES,key=lambda a:abs(a-i))
    q=i-u;l=1-abs(q)/7
    direction=1 if u!=233 else -1
    x=c-round(q*direction*.85);y=102-round(l*4)
    im=blank();d=ImageDraw.Draw(im)
    def poly(v,col):d.polygon([(x+int(p),y+int(q)) for p,q in v],col)
    def rect(a,b,c,e,col):d.rectangle((x+a,y+b,x+c,y+e),col)
    def dot(a,b,r,col):d.ellipse((x+a-r,y+b-r,x+a+r,y+b+r),col)
    for a in [-1,1]:
        tip=33+round(13*(1-l))
        poly([(a*13,0),(a*tip,4),(a*(tip+3),10),(a*9,10)],K)
        poly([(a*14,2),(a*tip,6),(a*(tip+1),8),(a*9,8)],wing)
        for j in range(4):
            star(d,x+a*(tip+1+j*3),y+12+j*7-2*(i%4),3-j%2,(W,B,G,P)[j])
    # Keep the actor's eye line and hands close to the side-on pose.
    face='closed' if abs(q)>=4 else 'happy' if u==121 else 'wink' if u==233 else 'glee'
    a=cards.doll(s)
    if face not in a.heads:face='happy'
    girl=a.frame(face,i*.11,0,2,10+8*l,'carry',.93).resize((90,90),0)
    put(im,girl,x-45,y-71)
    for side in (-1,1):
        # Bent knees are outside the nose. Both mitten cuffs lie above it.
        hip=(x+side*13,y-7);knee=(x+side*21,y-2);toe=(x+side*22,y+10)
        d.line([hip,knee,toe],K,11)
        d.line([hip,knee,toe],legs,7)
        dot(side*22,11,6,K);dot(side*22,11,4,shoes);rect(side*22-3,10,side*22+2,11,trim)
        dot(side*14,-15,5,K);dot(side*14,-15,4,R if ice else '#efb396');dot(side*14-1,-16,2,W if ice else '#fff2d3')
    if s in NEW:
        for j in (-1,1):
            poly([(j*9,-6),(j*21,-9),(j*20,-2),(j*13,5)],K)
            poly([(j*12,-5),(j*19,-7),(j*18,-3),(j*14,2)],trim)
        dot(0,3,18,K);dot(0,3,16,metal);dot(0,3,14,trim);dot(0,3,12,metal)
        if s=='heartseeker':
            heart(d,x,y+3,10,W);heart(d,x,y+3,8,P)
        elif s=='firecracker':
            for j in (-1,1):
                poly([(j*8,-8),(j*12,-17),(j*15,-12),(j*13,-5)],K)
                poly([(j*10,-9),(j*12,-14),(j*14,-11),(j*12,-6)],trim)
                dot(j*6,0,4,W);dot(j*6,0,2,'#119580')
                poly([(j*6,9),(j*11,8),(j*7,13)],W)
            dot(0,7,6,K);dot(0,7,4,trim);rect(-3,6,3,7,R)
        else:
            Pen(d,x,y+3).medal(0,0,11,trim,K,.17*q)
            Pen(d,x,y+3).medal(0,0,6,wing,W,.17*q)
    elif not ice:
        for a in [-1,1]:
            poly([(a*6,-9),(a*15,-14),(a*17,-10),(a*17,0)],K)
            poly([(a*9,-9),(a*14,-12),(a*15,-10),(a*14,-1)],P)
        dot(0,3,18,K);dot(0,3,16,D);dot(0,2,14,'#66689d')
        poly([(-12,-6),(-2,-3),(-5,2),(-11,0)],K)
        poly([(12,-6),(2,-3),(5,2),(11,0)],K)
        for a in [-1,1]:
            dot(a*8,-2,2,G);dot(a*9,-3,1,W)
        poly([(-17,3),(0,8),(17,3),(13,14),(0,20),(-13,14)],K)
        for j in range(-2,3):
            h=7-abs(j)*2
            poly([(5*j-2,h),(5*j+2,h),(5*j,h+5)],W)
            poly([(j*4-2,h+9),(j*4+2,h+9),(j*4,h+6)],B)
        rect(-5,-13,5,-12,'#adb5fd')
    else:
        rect(-22,-2,22,16,K);rect(-20,0,20,12,R)
        for r,col in [(17,K),(15,G),(12,K),(10,'#278fa1'),(7,'#255067')]:dot(0,0,r,col)
        star(d,x,y,6,W)
        for a in [-1,1]:dot(a*18,10,5,K);dot(a*18,10,3,G)
        rect(-22,15,22,22,K);rect(-20,16,20,20,R)
        for j in range(-4,5):rect(j*4,17,j*4+1,19,G)
    for a in [-1,1]:
        star(d,x+27*a,y-22+q,3+int(abs(q)<3),W)
    return im
def turn_cels(fs,s):
    assert len(fs)==384
    for i in range(len(fs)):
        if min(abs(i-j) for j in CHANGES)<5:
            fs[i]=banking(s,i)
        elif CHANGES[0]<=i<CHANGES[1] or CHANGES[2]<=i<len(fs)-17:
            fs[i]=fs[i].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return fs

def sparks(d,x,y,t,j,snow=False):
    if not 0<t<1:return
    colors=(P,G,A,V,W) if not snow else (W,A,B,G,W)
    angle=t*.27+j*.35
    radius=25*(1-(1-t)**3)
    for k in range(15):
        a=tau*k/15+angle;r=radius*(.51 if k%2 else 1.)
        def pt(h):return round(x+r*h*cos(a)),round(y+r*h*sin(a)+t*t*10)
        col=colors[(k+j)%5]
        if t<.57:d.line((pt(.61+t*.6),pt(1)),col,2 if t<.26 else 1)
        xx,yy=pt(1)
        star(d,xx,yy,round((4 if k%2 else 3)*sin(pi*t)**.65),col)
        if t<.6:d.point((xx,yy),W)
    g=H(t,.03,.21,.48,.79)
    if g>.09:
        if snow:
            for k in range(6):
                a=tau*k/6+t
                d.line((x,y,round(x+11*g*cos(a)),round(y+11*g*sin(a))),B,3)
                d.line((x,y,round(x+10*g*cos(a)),round(y+10*g*sin(a))),W,1)
        elif j%2:heart(d,x,y,10*g,P)
        else:Pen(d,x,y).medal(0,0,10*g,G,K,.3*t)

def sky_frame(s,k,i,n):
    # The origin of the character cel is (80,24) on this 320×208 plate.
    def src(sx,sy):return sx+80,sy+24
    im=Image.new('RGBA',(320,208));d=ImageDraw.Draw(im)
    ice=s=='elf'
    if k in ('shoulder','fishbones'):
        big=k=='shoulder'
        starts=(120,128,151,157) if big else (47,83,119)
        for j,t in enumerate(starts):
            u=(i-t)/(20+3*(j%2))
            tx,ty=([(264,35),(289,77),(260,83),(283,37)] if big else [(264,74),(284,56),(276,86)])[j]
            if 0<u<1:
                a,b=src(*(shark_pose(t)[0].at(34,2) if big else fish_lip(k,t)))
                def point(r):
                    r=max(0,r)
                    return round(a+(tx-a)*r),round(b+(ty-b)*r-9*sin(pi*r))
                for l in range(3,0,-1):
                    d.line([point(u-.072*l),point(u-.072*(l-1))],(W,P if not ice else A,G,B)[l],4-l)
                Pen(d,*point(u)).medal(0,0,5,[G,P,B,G][j],K,u*2.8)
            sparks(d,tx,ty,(i-t-18-3*(j%2))/37,j,ice)
        if big:
            for j in range(4):
                t=174+j*9;u=(i-t)/48
                if 0<u<1:
                    a,b=src(*shark_pose(t)[0].at(34,2))
                    x=a+(75-9*j)*u+3*sin(u*tau);y=b-36*u+5*sin(7*u+j)
                    z=H(u,0,.22,.77,1)
                    if z>.2:bubble(d,x,y,z*8);heart(d,x,y,z*4,P)
    elif k=='powpow':
        for j,t in enumerate(range(76,180,7)):
            u=(i-t)/(41+j%4*3)
            if not 0<u<1:continue
            a,b=src(*carousel_pose(t)[0].at(36,-3))
            def loc(z):
                z=max(0,z)
                return round(a+(73+j*17%25)*z),round(b+(36+(j%4)*7)*z-(34+13*(j%5))*4*z*(1-z))
            x,y=loc(u)
            for m in (1,2,3):
                star(d,*loc(u-.042*m),4-m,(G,A,P)[(j+m)%3])
            z=H(u,0,.10,.72,1)
            if z>.18:
                if j%3:candy(Pen(d,x,y,j+tau*u,z),(P,G,V,B)[j%4])
                else:Pen(d,x,y).medal(0,0,8*z,(G,P,A)[j%3],K,u*5)
            if .75<u<1:star(d,x-2,y-4,round(6*sin((u-.75)*4*pi)),W)
    elif k in ('fire','fire-left'):
        for j,t in enumerate(range(32,128,12)):
            u=(i-t)/18
            if 0<u<1:
                x=217+80*u;y=149+(11-9*(j%3))*u-8*sin(pi*u)
                for m in range(4):star(d,x-4*m,y,5-m,(W,A,P,G)[m])
                if ice:star(d,x,y,6,'#7efcff')
                else:Pen(d,x,y).medal(0,0,5,(P,G,B)[j%3],K,u*5)
            sparks(d,287,146+(9-8*(j%3)),(i-t-16)/18,j,ice)
        if k=='fire-left':im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

LIGHT_KEYS=('fire','fire-left','shoulder','fishbones','powpow')
def enrich(s,k,entry):
    n=entry['frames']
    if k=='ride':
        entry['air']=[flight(i,n) for i in range(n)]
    if k not in LIGHT_KEYS:return
    # Encode short contiguous runs, packed as x:9 y:8 width:5 color:8.
    palette={};effects=[]
    for i in range(n):
        img=sky_frame(s,k,i,n)
        arr=np.asarray(img).view(np.uint32).reshape(208,320)
        nums=[]
        for y in np.nonzero(arr.any(axis=1))[0]:
            row=arr[y];edges=np.r_[0,np.nonzero(row[1:]!=row[:-1])[0]+1,320]
            for x,stop in zip(edges,edges[1:]):
                v=int(row[x])
                if not v:continue
                rgb=((v&255)<<16)|(v&65280)|((v>>16)&255)
                ix=palette.setdefault(rgb,len(palette))
                for begin in range(x,stop,31):
                    w=min(stop-begin,31)
                    nums.append(int(begin+(int(y)<<9)+(w<<17)+(ix<<22)))
        effects.append(nums)
    assert len(palette)<=255 and not effects[0] and not effects[-1]
    entry.update(colors=list(palette.keys()),light=effects)
def unpack(entry,i):
    im=Image.new('RGBA',(320,208));d=ImageDraw.Draw(im)
    for v in entry['light'][i]:
        x=v&511;y=(v>>9)&255;w=(v>>17)&31;c=entry['colors'][v>>22]
        d.line((x,y,x+w-1,y),((c>>16)&255,(c>>8)&255,c&255))
    return im
