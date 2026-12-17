"""Articulation for two pixel pitches. Angles in world space, leg movement
measured from the planted boot. The nearer arm and swinging free wrist follow
the opposite foot. Braids use delayed root rotation and individual link depth.
"""
import math
from math import cos,sin,pi,tau,hypot,radians
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw
import yaw, walkarm
from yaw import E,m,put,blank,flip,keys

def interp(a,b,z):return tuple(m(x,y,z) for x,y in zip(a,b))
def off(p,x,y):return p[0]+x,p[1]+y
def clamp(t,a,b):return max(a,min(b,t))
def angle(a):return (a+180)%360-180

class Ink:
    def __init__(self,b):
        self.b=b;self.f=b+1
        self.im=Image.new('RGBA',(160//self.f,)*2)
        self.d=ImageDraw.Draw(self.im)
        self.C=yaw.colors(b)
        self.C.update(far='#79134e' if b else '#931953',sock='#893766',shade='#523659',patch='#fcb892',mid='#1a44aa',ivory='#fff3be')
    def xy(self,p):return tuple(round(v/self.f) for v in p)
    def line(self,p,c,w=2):
        self.d.line([self.xy(q) for q in p],self.C[c],max(1,round(w/self.f)),joint='curve')
    def poly(self,p,c):
        self.d.polygon([self.xy(q) for q in p],self.C[c])
    def rect(self,p,w,h,c):
        x,y=self.xy(p);u,v=max(1,round(w/self.f)),max(1,round(h/self.f))
        self.d.rectangle((x-u//2,y-v//2,x+(u-1)//2,y+(v-1)//2),self.C[c])
    def disk(self,p,rx,ry,c):
        x,y=self.xy(p);r,s=round(rx/self.f),round(ry/self.f)
        self.d.ellipse((x-r,y-s,x+r,y+s),self.C[c])
    def tube(self,points,r,c):
        for v in points:self.disk(v,r,r,c)
        self.line(points,c,2*round(r/self.f)*self.f+self.f)
    def stamp(self,stamp,x,y):
        put(self.im,stamp,x/self.f,y/self.f)
    def sprite(self):
        return yaw.upscale(self.im,self.b)

@lru_cache(None)
def curls(b,right,dark,side):
    # The two side-view curls have distinct silhouettes. Rear-view hooks
    # are wider and turn inwards, as in the approved pose keys.
    if not side:
        if b:
            im=yaw.cel(b,'back',lambda x,y,k:y>=67 and x<27)
            im=im.crop((10,67,27,76));pivot=5
        else:
            im=yaw.cel(b,'back',lambda x,y,k:y>=133 and x<58)
            im=im.crop((30,133,58,151));pivot=8
    else:
        if b:
            im=yaw.cel(b,'profile',lambda x,y,k:y>=67 and 49<=x<62)
            im=im.crop((48,67,62,76));pivot=9
        else:
            im=yaw.cel(b,'profile',lambda x,y,k:y>=134 and 91<=x<111)
            im=im.crop((91,134,111,148));pivot=13
        im=flip(im)
        pivot=im.width-1-pivot
    if dark:
        p=yaw.colors(b)
        d=ImageDraw.Draw(im)
        for y in range(im.height):
            for x in range(im.width):
                if im.getpixel((x,y))[:3]==tuple(bytes.fromhex(p['b'][1:])):d.point((x,y),p['d'])
    return (flip(im),im.width-1-pivot) if right else (im,pivot)

@lru_cache(None)
def links(b,dark):
    # Native pixel cross-sections of each link, separated at irregular knot
    # positions. Keep gold cuffs locked at their own skeletal joints.
    def cutoff(y):
        if b:
            return 34 if y<=39 else 30 if y<=43 else 29 if y<=47 else 27 if y<=51 else 25 if y<=58 else 23
        return 70 if y<69 else 68 if y<74 else 65 if y<78 else 63 if y<82 else 62 if y<87 else 58 if y<92 else 57 if y<98 else 54 if y<104 else 51 if y<114 else 49
    lo,hi=(34,66) if b else (62,132)
    rows=yaw.tiles(b,'back')
    pal=yaw.colors(b)
    if dark:pal['b']=pal['d']
    cols={k:tuple(bytes.fromhex(v[1:]))+(255,) for k,v in pal.items()}
    out=[]
    for y in range(lo,hi+1):
        row=rows[y][:cutoff(y)+1]
        if not any(k in 'bdgf' for k in row):
            out.append((np.array([cols['d']]*3,dtype=np.uint8),-1));continue
        start=next(i for i,k in enumerate(row) if k in 'bdgf')
        stop=max(i for i,k in enumerate(row) if k in 'bdgf')
        # Avoid the ear studs above the first braid link.
        if y<lo+3:start=next(i for i,k in enumerate(row) if k in 'bd')
        line=row[start:stop+1]
        edge=''
        line=edge+line+edge
        x0=start-len(edge)
        # The path of the centre of mass is deliberately smoother than the
        # saw-toothed left and right boundaries of the woven hair.
        if b:mean=keys(y,[(34,31),(40,28),(45,26),(49,23),(53,21),(58,19),(65,15)])
        else:mean=keys(y,[(62,66),(68,64),(76,60),(86,55),(94,51),(100,48),(109,45),(118,41),(129,38)])
        data=np.array([cols.get(k,cols['d']) for k in line],dtype=np.uint8)
        out.append((data,-len(data)//2+int(clamp(round((x0+len(data)/2-mean)*.54),-1,1))))
    return out

def plait(canvas,j,deg,dx,dy,phase,go,spin,dip,fold,lead,rear):
    b=canvas.b
    near=-1 if deg>0 else 1
    s=sin(radians(deg));side=abs(s)
    dark=j!=near and side>.59
    anchor=keys(abs(angle(deg+lead)),[(0,81+12*b),(18,80+12*b),(60,70+7*b),(92,65+7*b),(155,67+6*b),(180,67+6*b)])
    anchor+=dy
    # Each knot is carried from the same skull anchor. Its own arc lags
    # slightly longer than the preceding one as the character spins.
    def at(t):
        a=radians(deg+lead*(1-t)-spin*(6*t+34*t*t))
        u,v=cos(a),sin(a);d=abs(v)
        root=m(21+9*b,15+9*b,E(abs(angle(deg)),80,158))
        length=(41+8*b-root)
        spread=root+length*(t*(1.30-.30*t))
        offset=(17+6*b)+(20+7*b)*t
        # Plaits swing together while facing sideways and separate at the ends.
        x=80+dx*(1-.58*t)+j*(spread*u-(2+(10+4*b)*t)*d*d) - v*offset
        x+=-go*s*(6+1*b)*t*t + go*(2.45*t*sin(phase-2.6*t+j*.49)+1.12*t*sin(2*phase-3*t))
        x-=spin*11.0*u*t*t
        x+=3.8*j*abs(spin)*u*t
        x+=j*fold*3*b
        y=m(anchor,129+1.5*b,t)+t*go*(1.25*sin(phase-3*t+j*.48)+1.1*cos(phase*2-t*3))
        y+=t*(j*v*1.85-abs(spin)*t*8-1.38*go*side)
        x=clamp(x,17+1*b,142-1*b)
        return x,y
    # Sweep each section between successive articulated knots. The dynamics
    # control the path, NOT a global rotation/deformation of a complete figure.
    sn=sin(radians(deg-35*spin));cs=cos(radians(deg-35*spin))
    right= (sn<0 if abs(sn)>.66 else j*cs>0)
    x,y=at(1)
    if x<40:right=False
    if x>120:right=True
    f=canvas.f
    seg=links(b,dark)
    chain=[at(i/9) for i in range(10)]
    # A coupler follows the hairline on extreme three-quarter turns.
    root=chain[0]
    joint=(clamp(root[0],61+dx-6*b,99+dx+6*b),root[1]-12)
    canvas.tube([joint,root,chain[1]],5.0+b,'k')
    canvas.tube([joint,root],3.2+b,'d')
    knots=[((v[1]+m(-5,3,i/9))/f,v[0]/f) for i,v in enumerate(chain)]
    rows=range(round(knots[0][0]),round(knots[-1][0])+1)
    vals=np.zeros((canvas.im.height,canvas.im.width,4),dtype=np.uint8)
    base=np.array(knots)
    xx=np.interp(rows,base[:,0],base[:,1])
    ids=np.rint(np.interp(rows,base[:,0],np.linspace(0,len(seg)-1,len(knots)))).astype(int)
    for y0,c,k in zip(rows,xx,ids):
        data,origin=seg[k]
        left=round(c)+origin
        if right:
            left=round(c)-origin-len(data)+1
            data=data[::-1]
        if 0<=y0<canvas.im.height and 0<=left<=canvas.im.width-len(data):
            vals[y0,left:left+len(data)]=data
    st=Image.fromarray(vals)
    put(canvas.im,yaw.inkoutline(st,canvas.C['k'],1 if b else 2))
    tip,pivot=curls(b,right,dark,abs(sn)>.62)
    put(canvas.im,tip,round(x/f)-pivot,rows[-1]+(0 if b else 1))
    return chain
@lru_cache(None)
def boot_art(b,view,far,sgn):
    # From the supplied front corner and back heel drawings. The ankle stays
    # registered when the toe extends. Each boot occupies its own depth layer.
    p=yaw.colors(b)
    if view=='profile':
        pic=yaw.cel(b,view,lambda x,y,k: y>=(69 if b else 136) and x<(48 if b else 90))
        pic=pic.crop((29,69,47,77) if b else (59,136,90,153))
        pivot=11 if b else 19
    else:
        pic=yaw.cel(b,view,lambda x,y,k:y>=(69 if b else 136) and ((28<=x<=38) if b else (59<=x<=78)))
        pic=pic.crop((28,69,39,77) if b else (59,136,79,153))
        pivot=5 if b else 10
    if far:
        inks={tuple(bytes.fromhex(p[x][1:])):p[y] for x,y in [('z','l'),('l','c')]}
        d=ImageDraw.Draw(pic)
        for y in range(pic.height):
            for x in range(pic.width):
                v=pic.getpixel((x,y))
                if v[3] and v[:3] in inks:d.point((x,y),inks[v[:3]])
    if sgn>0:
        pic=flip(pic)
        pivot=pic.width-1-pivot
    return pic,pivot

def shoe(t,x,y,j,deg,far,fold,lift):
    # y is the level of the planted ground cell.
    b=t.b
    side=sin(radians(deg))
    profile=abs(side)>.58
    view='profile' if profile else 'back'
    pic,pivot=boot_art(b,view,far,1 if (side>0 if profile else j>0) else -1)
    if fold>.34 and b:
        # The soles rotate into view while she sits down.
        t.disk((x,y-10),11,11,'k')
        t.disk((x,y-10),8,8,'l')
        t.rect((x,y-14),11,4,'z')
        return
    f=t.f
    if profile and lift>.17:
        # Two-pixel toe flex as the free foot passes under the hip.
        tip=1 if side>0 else -1
        bx=(round(x/f)-pivot)*f
        for i in range(pic.width):
            toe=clamp((i-pivot)*tip*f/16,0,1)
            rise=2.5*lift*toe
            t.stamp(pic.crop((i,0,i+1,pic.height)),bx+f*i,y-(pic.height-1)*f-rise)
    else:
        t.stamp(pic,x-pivot*f,y-(pic.height-1)*f)
    if not profile and cos(radians(deg))>0:
        t.rect((x,y-15),10+2*b,5,'k')
        t.rect((x,y-15),8+2*b,3,'h')

def leg(t,j,deg,H,L,F,up,far,fold):
    b=t.b
    s,c=sin(radians(deg)),cos(radians(deg))
    sx=abs(s)
    shadow=far and sx>.4
    color='far' if shadow else 'p'
    width=7.55+1.2*b+sx*1.15
    x,y=F
    # Contours track three explicit joints; the upper pant leg has pockets
    # on the back, the lower leg widens above the ankle strap.
    shoeTop=off(F,0,-20+1*b)
    U,V=off(H,0,5),off(L,0,2)
    dx=1.4*s
    D=off(shoeTop,0,-.5)
    track=[off(H,0,-1),U,L,V,D]
    t.tube(track,width+2,'k')
    t.tube(track,width-.22,color)
    stripe=j*2.15*c + 3.4*s
    if not shadow:
        t.tube([off(q,stripe,0) for q in track],2.15+b*.6,'r')
    if c<-.48:
        u,v=H
        t.line([(u-6,v+1),(u+5,v+1),(u+4,v+5),(u,v+7),(u-5,v+6),(u-6,v+4)],'r',2)
    if j>0 and c>-.32 and (not far or sx<.25) and fold<.5:
        xx,yy=L
        t.poly([(xx-5,yy-1),(xx-1,yy-2),(xx-1,yy-4),(xx+3,yy-3),(xx+3,yy),(xx+5,yy+1),(xx+5,yy+4),(xx+2,yy+3),(xx+2,yy+5),(xx-1,yy+4),(xx-1,yy+2),(xx-5,yy+1)],'s')
    if j<0 and c>-.35 and s>.48 and not far:
        t.rect(off(L,1,-2),9,3,'r')
        t.rect(off(L,1,3),9,3,'r')
    shoe(t,x,y,j,deg,shadow,fold,up)

def jacket(t,x,top,belt,deg):
    b=t.b
    s,c=sin(radians(deg)),cos(radians(deg))
    W=10.7+1.6*b;p=abs(c)
    # The collar is always behind the lower jaw.
    t.rect((x,top-4),16,21,'k')
    t.rect((x+s*1.5,top-4),10 if b else 8,16,'s')
    t.rect((x,top+1),15,4,'k')
    t.rect((x,belt-3),22+3*b,18,'k')
    t.rect((x,belt-4),18+3*b,15,'s')
    length=belt-top-9
    a=top+2;z=top+length
    t.poly([(x-W,a-3),(x+W,a-3),(x+W+1,z-4),(x+W,z+1),(x-W,z+1),(x-W-2,z-6)],'k')
    t.poly([(x-W+2,a),(x+W-2,a),(x+W-1,z-1),(x-W+1,z-1)],'c')
    if c<-.13:
        x0=x-6*s
        t.line([(x0-8*p,z-1),(x0+8*p,a)],'k',5)
        t.line([(x0-8*p,z-1),(x0+8*p,a)],'z',3.5)
    else:
        u=x+7.7*s
        v=(a+z)/2
        for i in (-1,1):t.line([(u-5*p,v+i*4),(u+5*p,v-i*4)],'g',2.5+.8*b)
    w=12+2.2*p+1.1*b
    t.rect((x,belt),w*2+2,9+1*b,'k')
    t.rect((x,belt),w*2-2,5,'c')
    for j in (-1,1):t.rect((x+j*(w-3),belt),5,5,'g')
    if c>.41:
        t.rect((x+6*s,belt),10,7,'g')
        t.rect((x+6*s,belt),5,3,'c')
    else:t.rect((x+4*s,belt),6,5,'g')

def arm(t,j,root,el,hand,far,side):
    b=t.b
    # A continuous fabric with no ink crossing at the elbow. The wristband
    # follows the moving forearm and the fingers are above the sleeve.
    def at(z):
        return interp(root,el,z/.48) if z<.48 else interp(el,hand,(z-.48)/.52)
    def cross(f,g):
        a,c=(root,el) if f<.48 else (el,hand)
        x,y=c[0]-a[0],c[1]-a[1]
        n=max(1,hypot(x,y))
        return off(at(f),g*y/n,-g*x/n)
    r=3.75+1.2*b
    t.tube([root,el,at(.85)],(6.5 if b else r+2),'k')
    t.tube([root,el,at(.85)],r,'s')
    if j==1:
        t.tube([at(.32),el,at(.84)],r,'p' if b else 'r')
        for z in (.32,.565,.77):
            t.line([cross(z,-r),cross(z+.02,r)],'h',3.1+.75*b)
    else:
        for z in (.09,.3):
            t.line([cross(z,-r*.56),cross(z-.03,0),cross(z+.05,r*.65),cross(z+.135,r*.33),cross(z+.16,-r*.35)],'u',2.8+.7*b)
    x,y=hand
    if b:
        t.rect((x,y),14,14,'k')
        t.rect((x,y),10,8,'s')
        t.rect(at(.82),14,8,'k')
        t.rect(at(.82),10,5,'l')
    else:
        t.disk((x,y),6,5,'k');t.disk((x,y),4,3,'s')
        t.line([cross(.82,-4),cross(.82,4)],'k',7)
        t.line([cross(.82,-3),cross(.82,3)],'z' if j<0 else 'l',4)
        t.rect((x+j*2,y-1),3,3,'s')

def profile(deg,b,phase=0,walk=0,dip=0,lift=0,spin=0,fold=0,mood='open',nod=0,headLead=0):
    # Common contact clock for web, Mac and Windows, at 48 Hz.
    # The torso can pass between headings. The face still lands exactly on
    # a supplied front, profile or back drawing.
    assert b==0 and abs(angle(deg+headLead)) in (0,90,180)
    deg=angle(deg)
    a=radians(deg);s=sin(a);c=cos(a)
    front=1-E(abs(deg),7,76)
    side=abs(s)
    near=-1 if s>0 else 1
    t=Ink(b)
    swing=walk*cos(phase)
    rise=walk*sin(phase)
    stepUp=walk*math.sin(phase)**2
    # Spin affects the shoulders and the braids only. No stepping in a turn.
    shift=1.45*rise*c
    Hx=shift+walk*.85*s
    Hy=round(dip+nod-2.45*stepUp)
    x=80+shift+b*front*2
    # The approved chunky pose has a visible neck while standing.
    top=73+7*front+b*(7+5.4*front)+dip-1.8*stepUp+fold*9.5*b
    belt=99+4*front+b*(6+4.6*front)+dip*.76-2.1*stepUp+fold*9*b
    def joints(j):
        v=(phase/tau+(.5 if j<0 else 0))%1
        up=walk*max(0,sin(tau*v))
        step=walk*((-8+16*yaw.smooth(2*v)) if v<.5 else (8-16*(2*v-1)))
        H=(x+j*c*(7.5+1.3*b),belt+8)
        down=152+step*.375*c-up*(7+3.5*abs(c))-1.6*(side+j*s)*.5
        F=(80+j*c*(10+1.9*b)+step*s,down)
        L=(x+j*c*(9+1.6*b)+step*s*.62+up*4*s, (H[1]+down-15)*.5-6*up)
        if fold and b:
            L=interp(L,(82+j*11,130),fold)
            F=interp(F,(82+j*11,152),fold)
        return H,L,F,up
    def jointsA(j):
        # Opposite arm leads the supporting leg; a little elbow follow through.
        z=j*swing
        r=(x+j*c*(11+2*b)+s*.7,top+5)
        end=(x+j*c*(19.4+4*b+8*abs(spin)-3*z*c)+s*((18.7 if j!=near else 15.2)*z+.1),top+35-5*abs(z)-5*z*c-(10+5*j*c)*abs(spin)-1*b)
        mid=(x+j*c*(15+2*b+4*abs(spin))+s*(6*z-2.3),r[1]+14-2.3*abs(z)-4*abs(spin))
        # The far elbow swings behind the body with a continuous cuff.
        # Shortening the arc behind the hip keeps it clear of the plait.
        if j!=near and side>.25:
            end=off(end,s*(2.4*max(z,0)-9.0*min(z,0)), -3*max(0,z))
            mid=off(mid,s*(6*z+2),-2*abs(z))
        if b and fold:
            end=interp(end,(83+j*26,125),fold)
            mid=interp(mid,(83+j*20,114),fold)
        return r,mid,end
    # The two anchored braids remain behind the arms throughout the turn.
    a0=round(angle(deg+headLead))
    hp=(Hx,Hy,phase,walk,spin,dip,fold,headLead,c<0)
    for j in (-near,near):
        plait(t,j,deg,*hp)
    if side>.42:arm(t,-near,*jointsA(-near),True,side)
    for j in (-near,near):
        leg(t,j,deg,*joints(j),j==-near,fold)
    jacket(t,x,top,belt,deg)
    if side<=.42:arm(t,-near,*jointsA(-near),False,side)
    arm(t,near,*jointsA(near),False,side)
    out=t.sprite()
    put(out,yaw.head(a0,b,mood),Hx,Hy)
    if lift:
        frame=blank();put(frame,out,0,-lift);return frame
    return out


# Camera-axis gait. No alternate profile artwork is used in these views.
def rear_leg(t,j,H,L,F,up):
    """Variable-width trouser panels, knee folds, ankle cuffs and boots."""
    axis=-j
    # Coordinates along the outer contour, from waistband to bell-shaped hem.
    hx,hy=H
    kx,ky=L
    ax,ay=F
    hem=ay-17
    def h(x,y):return hx+x*axis,hy+y
    def k(x,y):return kx+x*axis,ky+y
    def a(x,y):return ax+x*axis,hem+y
    def mid(p,q,u):return interp(p,q,u)
    def panel(c,b):
        # Deliberately different profiles for the convex knee and the slack
        # on the back of the shin. Keep the folds locked above the boot.
        thigh=8.2+b
        knee=7.3+b+.5*up
        cuff=8.65+b
        rear=-knee-.6*up
        t.poly([h(-thigh,-5-b*.5),h(thigh-.3,-5-b*.5),h(thigh,.7),
                k(knee-.1,-2.5),k(knee+.45,-.4),k(knee,1.5),
                mid(k(knee-.2,1),a(cuff,-5),.59),
                a(cuff,-5),a(cuff-.7,-2),a(cuff-3,-1+b),
                a(-cuff+3,-1+b),a(-cuff+.6,-2.5),a(-cuff,-5),
                mid(k(rear,1),a(-cuff,-5),.5),
                k(rear,1),k(rear,-1),h(-thigh,1)],c)
    panel('k',2)
    panel('p',0)
    # The long magenta pinstripe follows the seam rather than the knee patch.
    # The far trouser leg carries a quieter value and a dark rolled edge.
    c='r'
    z=.25
    t.poly([h(-2+z,-4),h(2.1+z,-4),k(2.2+z,-1),k(2+z,2),
            a(2.6,-5),a(1.8,-2),a(-2.5,-2),a(-2.2,-6),
            k(-2+z,1),k(-2+z,-2)],c)
    # Rear flap pocket and a small double topstitch.
    t.poly([h(-5,-.5),h(5,-.5),h(5,4),h(2,6),h(-4,5)],'p')
    t.line([h(-5,0),h(5,0)],'e',2)
    t.line([h(-5,2),h(-4,5),h(1,6),h(4,5),h(5,2)],'r',1)
    t.rect(h(3,1),2,1,'h')
    t.poly([a(1,-7),a(-3,-6),a(-5,-4),a(1,-5)],'r')
    shoe(t,ax,ay,j,-180,False,0,up)


def rear_jacket(t,x,top,belt):
    def p(u,v):return x+u,top+v
    def shape(c,*vs):t.poly([p(*pt) for pt in vs],c)
    def path(c,w,*vs):t.line([p(*pt) for pt in vs],c,w)
    def waist(c,u,v,w,h):t.rect((x+u,belt+v),w,h,c)
    t.rect(p(0,-3),13,17,'k')
    t.rect(p(.6,-2),8,15,'s')
    t.rect(p(.6,-5),7,4,'t')
    waist('k',0,-4,21,16)
    waist('s',0,-4,17,14)
    waist('t',0,-9,16,3)
    shape('k',(-13,6),(-10,1),(-6,-1),(8,-1),(13,4),(11,13),
          (11,18),(-10,18),(-12,10))
    shape('c',(-10,4),(-7,1),(7,1),(10,5),(8,16),(-8,16))
    path('k',6,(-8,15),(6,2))
    path('z',4,(-8,15),(6,2))
    path('l',1,(-8,14),(4,2))
    path('l',2,(-3,8),(-1,11))
    waist('k',0,0,31,9)
    waist('c',0,0,27,5)
    for j in (-1,1):
        waist('g',10*j,0,4,4)
        waist('f',10*j-1,-1,1,2)
    waist('g',0,0,6,4)
    waist('f',-1,-1,3,1)

def foot(j,phase,walk):
    # Exactly 20 frames of support at 48 Hz, then the toe leaves the ground.
    # A planted foot cancels desktop travel: 16 px sideways or 6 px in depth.
    v=(phase/tau+(.5 if j<0 else 0))%1
    up=max(0,sin(tau*v))*walk
    # A heel has already landed at the start of the active interval. Ease
    # the lifting knee and the arms only, never the planted foot's velocity.
    step=(-8+16*yaw.smooth(2*v)) if v<.5 else (8-16*(2*v-1))
    if not walk and not phase:step=0
    return step,up



def approach(phase,walk,dip,lift,spin,mood,nod):
    """Use the same jacket, bangs, braids and boot tips as the front master."""
    import standing,balance
    rig=standing.rig()
    mood={'blink':'closed','glad':'glee'}.get(mood,mood)
    if not walk and not (dip or lift or spin or nod) and mood=='open':
        return rig.render('stand',0)
    swing=sin(phase)*walk
    bob=walk*sin(phase)**2
    dx,dy=round(1.5*sin(phase-.16)*walk),round(dip+nod-2.25*bob)
    hx,hy=round(1.35*swing),round(dip*.8-1.7*bob)
    ch=round(dip-1.9*bob)
    im=blank()
    feet=[]
    for k,j in enumerate((-1,1)):
        step,up=foot(j,phase,walk)
        feet.append((round(j*.82*up),round(.375*step-5.9*up)))
        rig.braid(im,k,dx,dy,phase,walk*.93,walk*5.5,-1.9*swing)
    poses={j:walkarm.joints(82+hx,80+ch,j,0,phase,walk,spin) for j in (-1,1)}
    walkarm.paint(im,poses,0,True)
    rig.legs(im,hx,hy,feet)
    # Reconstruct the narrow neck and the covered side seams before the
    # moving shoulders are pasted down. Do registration once at the end.
    d=ImageDraw.Draw(im)
    d.line([(81+dx,76+dy),(81+hx,84+ch)],'#0e0422',10)
    d.line([(81+dx,76+dy),(81+hx,84+ch)],'#f39083',6)
    # The original garment floats between the underarms. Restore a slim
    # strap behind each shoulder, leaving the waist silhouette unobscured.
    for j in (-1,1):
        d.polygon([(82+hx+j*1,80+ch),(82+hx+j*10,80+ch),
                   (82+hx+j*9,96+ch),(82+hx+j*3,93+ch)],'#0e0422')
        d.polygon([(82+hx+j*2,81+ch),(82+hx+j*8,81+ch),
                   (82+hx+j*7,94+ch),(82+hx+j*3,93+ch)],'#2d2433')
    d.polygon([(72+hx,102+hy),(92+hx,102+hy),(96+hx,116+hy),
               (66+hx,116+hy)],'#0e0422')
    src=rig.rows['chest']
    strip=src[np.rint(np.linspace(80,116,37+hy-ch)).astype(int)]
    put(im,Image.fromarray(strip),hx,80+ch)
    walkarm.paint(im,poses,0,False)
    put(im,rig.faces[mood],dx,dy)
    result=balance.align(im,dx,dy)
    if lift:
        o=blank();put(o,result,0,-lift);return o
    return result


def actor(deg,b,phase=0,walk=0,dip=0,lift=0,spin=0,fold=0,mood='open',nod=0,headLead=0):
    assert b==0 and headLead==0 and deg in (0,-90,90,180)
    if abs(deg)==90:
        return profile(deg,b,phase,walk,dip,lift,spin,fold,mood,nod,headLead)
    if not deg:
        return approach(phase,walk,dip,lift,spin,mood,nod)
    return depart(phase,walk,dip,lift,spin,mood,nod)


def depart(phase,walk,dip,lift,spin,mood,nod):
    t=Ink(0)
    shift=-1.3*walk*sin(phase)
    bob=walk*sin(phase)**2
    hy=round(dip+nod-2.1*bob)
    x=80+shift
    top=73+dip-1.8*bob
    belt=99+dip*.76-1.9*bob
    for j in (-1,1):
        plait(t,j,-180,shift,hy,phase,walk,spin,dip,0,0,True)
    poses={j:walkarm.joints(x,top,j,-180,phase,walk,spin) for j in (-1,1)}
    walkarm.paint(t.im,poses,-180,True)
    for j in (-1,1):
        step,up=foot(j,phase,walk)
        bottom=152-.375*step-7.6*up
        hip=(x-j*7.6,belt+8)
        knee=(x-j*9.3,(hip[1]+bottom-15)*.5-3.2*up)
        rear_leg(t,j,hip,knee,(80-j*10,bottom),up)
    rear_jacket(t,x,top,belt)
    walkarm.paint(t.im,poses,-180,False)
    out=t.sprite()
    put(out,yaw.head(-180,0,mood),shift,hy)
    if lift:
        frame=blank();put(frame,out,0,-lift);return frame
    return out
