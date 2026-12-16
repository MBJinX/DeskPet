"""Twenty-four tiny stories for the 160x160 classic character, sampled at 48fps.

Hands, contact points, props and secondary motion are all evaluated on one
timeline. Reuses the approved seated poses without changing their shared rig.
"""
from math import pi, tau, sin, cos, hypot
from PIL import ImageDraw
import seated as s
from seated import (K, SKIN, GOLD, GLINT, ICE, BLUE, ROSE, STRIPE, PINK, point, mix,
                    add, trace, polygon, dot, heart, star, blank, put, curve, span)

FPS = 48
_SPECS = {
    'cross': [
        ('ukulele', '弹小吉他', 212, .49), ('sketch', '画个笑脸', 228, .77),
        ('blocks', '搭积木', 248, .72), ('gamepad', '掌机通关', 210, .72),
        ('drums', '敲小鼓', 188, .48), ('pizza', '拉丝披萨', 204, .43),
        ('spinner', '放陀螺', 196, .63), ('camera', '拍立得', 216, .74),
    ],
    'knees': [
        ('blanket', '裹小毯', 212, .575), ('fireflies', '一罐萤火', 244, .52),
        ('bunny', '兔兔贴贴', 236, .60), ('cocoa', '热可可', 216, .34),
        ('lantern', '提灯赏月', 228, .52), ('penguin', '小企鹅滑冰', 236, .635),
        ('snowglobe', '摇雪球', 216, .60), ('story', '翻童话书', 236, .63),
    ],
    'side': [
        ('airmail', '接纸飞机', 198, .43), ('water', '给花浇水', 232, .69),
        ('letter', '寄封情书', 220, .68), ('yarn', '织小围巾', 240, .51),
        ('fish', '逗小金鱼', 224, .56), ('pinwheel', '吹风车', 184, .51),
        ('kite', '放风筝', 232, .266), ('sundae', '樱桃圣代', 204, .334),
    ]
}
CLIPS = {key:(title,n,pose,pose,'action') for pose,group in _SPECS.items()
         for key,title,n,_ in group}
PICK = {key:f for group in _SPECS.values() for key,_,_,f in group}

W = '#fffdf4'
CREAM = '#ffe8b1'
HONEY = '#ffbe2e'
ORANGE = '#fe7a32'
TAN = '#ba5b34'
BROWN = '#70314a'
RED = '#ef3451'
RUBY = '#b81158'
BLUSH = '#ff92b6'
MINT = '#3ef2ca'
TEAL = '#06a9ad'
OCEAN = '#0466aa'
SKY = '#7fe9ff'
FROST = '#cef6ff'
LILAC = '#cca4ff'
VIOLET = '#8761d9'
INDIGO = '#4e3d8c'
LIME = '#aee849'
LEAF = '#399b4b'
FOREST = '#136348'
STEEL = '#65476d'


def rise(t, start, end):
    return curve(t,start,end)


def bump(t, start, end):
    return sin(pi*(t-start)/(end-start))**2 if start<t<end else 0.


def between(t, *keys):
    """Ordered (time, value) keys, including points or tuples of points."""
    for (a,v),(b,w) in zip(keys,keys[1:]):
        if t<=b:
            return mix(v,w,rise(t,a,b))
    return keys[-1][1]


def face(t,*keys):
    return next((f for until,f in keys if t<until),'open')


def bez(a,b,c,u):
    return mix(mix(a,b,u),mix(b,c,u),u)


def link(d,color,pts,width=2,edge=1):
    if edge:
        trace(d,K,pts,width+2*edge)
    trace(d,color,pts,width)


def ring(d,x,y,r,color,stroke=1):
    r=round(r)
    if r<1:
        return
    dot(d,x,y,r,K)
    if r>=stroke:dot(d,x,y,r-stroke,color)


class Pen:
    """Small prop-local pixel grid. There is no subpixel filtering."""
    def __init__(self,d,x,y,z=1,a=0):
        self.d=d
        self.x=x
        self.y=y
        self.z=z
        self.a=a
        self.c=cos(a)*z
        self.s=sin(a)*z
        self.on=z>.055

    def pt(self,x,y):
        return point(self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y)

    def path(self,c,w,*pts):
        if self.on:
            trace(self.d,c,[self.pt(*p) for p in pts],max(1,round(w*self.z)))

    def poly(self,c,*pts,edge=K,b=1):
        if not self.on:return
        pp=[self.pt(*p) for p in pts]
        self.d.polygon(pp,c)
        if edge:
            trace(self.d,edge,pp+[pp[0]],max(1,round(b*self.z)))

    def box(self,c,x0,y0,x1,y1,r=0,edge=K,b=1):
        if not self.on:return
        if self.a:
            self.poly(c,(x0,y0),(x1,y0),(x1,y1),(x0,y1),edge=edge,b=b)
        else:
            self.d.rounded_rectangle((*self.pt(x0,y0),*self.pt(x1,y1)),round(r*self.z),c,edge,
                                     max(1,round(self.z*b)))

    def oval(self,c,x,y,w,h=None,edge=K,b=1):
        if not self.on:return
        h=w if h is None else h
        u,v=self.pt(x,y)
        if self.a and h!=w:
            self.poly(c,*[(x+w*cos(i*pi/10),y+h*sin(i*pi/10)) for i in range(20)],
                      edge=edge,b=b)
        else:
            a=round(w*self.z)
            b0=round(h*self.z)
            self.d.ellipse((u-a,v-b0,u+a,v+b0),c,edge,max(1,round(b*self.z)))

    def dot(self,c,x,y,r=1):
        if self.on:
            dot(self.d,*self.pt(x,y),round(r*self.z),c)

    def heart(self,x,y,r,c=STRIPE):
        if self.on:
            heart(self.d,*self.pt(x,y),round(self.z*r),c)

    def star(self,x,y,r,c=GOLD):
        if self.on:
            star(self.d,*self.pt(x,y),round(self.z*r),c)


def rays(d,x,y,r,g,a=0,n=5,color=HONEY):
    if g<.06:return
    for j in range(n):
        u=a+tau*j/n
        p=cos(u),sin(u)
        length=5*g
        pts=[(x+p[0]*k,y+p[1]*k) for k in (r,r+length)]
        trace(d,color,pts,2)


def notes(d,t,start,end,count):
    for j in range(count):
        u=(t-start-j*(end-start-.18)/max(1,count-1))/.18
        if 0<u<1:
            x=81+(-1)**j*(43+17*u)
            y=92-52*u
            c=[STRIPE,TEAL,VIOLET][j%3]
            p=Pen(d,x,y,sin(u*pi)**.45,.21*sin(tau*u))
            p.oval(c,-2,3,3,2)
            p.path(K,3,(1,3),(1,-6),(6,-4))
            p.path(c,1,(1,3),(1,-6),(6,-4))
            p.star(-7,-4,3)


def affection(d,t,start,x=116,y=102,c=STRIPE,sign=1):
    u=(t-start)/.22
    if 0<u<1:
        g=sin(u*pi)
        x+=sign*(12*u+2*sin(tau*u))
        y-=38*u
        heart(d,x,y,round(g*7),c)
        star(d,x+sign*8,y+7,round(4*g),HONEY)


def sparkle(d,t,start,x,y,c=GOLD):
    a=bump(t,start,start+.14)
    b=bump(t,start+.045,start+.21)
    star(d,x,y-3*a,round(7*a),c)
    star(d,x+8,y+9-6*b,round(4*b),SKY)


class Scene:
    """Paint order: trailing objects, figure, lap prop, forearms, near props."""
    def __init__(self,pose,t):
        self.t=t
        self.pose=pose
        self.a=tau*t
        self.back,self.hold,self.front=blank(),blank(),blank()
        self.b,self.h,self.f=map(ImageDraw.Draw,(self.back,self.hold,self.front))
        self.arms=[None,None]
        self.grip=blank()
        self.g=ImageDraw.Draw(self.grip)

    def reach(self,j,k,wrist,elbow=None,arc=0):
        self.arms[j]=(k,wrist,elbow,arc)

    def pair(self,k,left,right):
        self.reach(0,k,left)
        self.reach(1,k,right)

    def head_offset(self,x,y,breath=0):
        breath-=.95*sin(2*self.a)*span(self.t,0,.10,.91,1)
        return add(s.BODY[self.pose][1],(x,breath+y)),breath

    def mouth(self,x,y,breath=0):
        # Exactly the same integer grid and head sway as the face cel.
        delta,_=self.head_offset(x,y,breath)
        return add((84,69),point(*delta))

    def end(self,mood='open',x=0,y=0,flick=0,breath=0,squeeze=0):
        if s.costume.get() and s.costume.get().name=='chunky':
            return s.costume.get().scene(self,mood,x,y+breath,flick)
        t,a,pose=self.t,self.a,self.pose
        head,breath=self.head_offset(x,y,breath)
        shoulder,_,hip=s.BODY[pose]
        shoulder=add(shoulder,(x*.45,breath*.6))
        im=self.back
        d=self.b
        for j in range(2):
            s.braid(im,j,head,1,2*a,flick)
        s.seat_base(d,hip,tuck=pose=='knees')
        s.neck(d,head,shoulder)
        s.cloth(im,shoulder,hip,pose=='knees')
        arms=[]
        for j,move in enumerate(self.arms):
            root,e,p=s.ARMS[pose][j]
            root=add(root,(x*.45,breath*.6))
            e=add(e,((1-2*j)*squeeze,.3*breath))
            p=add(p,((1-2*j)*squeeze,0))
            if move:
                u,wrist,elbow,arc=move
                side=2*j-1
                if elbow is None:
                    # Elbows bow outward as a palm rises from the lap. A slight
                    # foreshortening keeps the hand on the prop during turns.
                    dx,dy=wrist[0]-root[0],wrist[1]-root[1]
                    outward=side*dx
                    ex=max(7,min(15,11.7+.13*outward-.12*max(0,dy-11)))
                    ey=max(-8,min(14,8+.42*dy-.12*max(0,outward-10)))
                    if outward>13 and dy>4:
                        ey=dy*.5+min(6,30-outward)*.6
                        ex=outward*.5-1
                    elbow=add(root,(side*ex,ey))
                p=add(mix(p,wrist,u),(arc*side*sin(pi*u),0))
                e=mix(e,elbow,u)
                length=hypot(p[0]-root[0],p[1]-root[1])
                if length>31.5:
                    p=mix(root,p,31.5/length)
                # Keep the links within their painted lengths as the elbow
                # follows the fingers across a page or under a lifting tray.
                for _ in range(2):
                    for anchor,limit in ((p,18.2),(root,18.7)):
                        distance=hypot(e[0]-anchor[0],e[1]-anchor[1])
                        if distance>limit:e=mix(anchor,e,limit/distance)
                # Near the shoulder the palm travels in front of the elbow.
                # Guide the elbow down on extended reaches and out on inward
                # ones. The hand stays attached to its handle, even at a bend.
                dx,dy=e[0]-p[0],e[1]-p[1]
                dist=hypot(dx,dy)
                if dist<11.5:
                    turn=rise(side*(p[0]-root[0]),6,15)
                    bend=pi*.70*turn
                    goal=add(p,(side*9.5*cos(bend),9.5*sin(bend)+
                                min(5,max(-5,dy))*(1-turn)))
                    e=mix(e,goal,1-rise(dist,4.5,11.5))
                    dist=hypot(e[0]-root[0],e[1]-root[1])
                    if dist>19:e=mix(root,e,19/dist)
            arms.append((root,e,p))
            s.arm(im,j,arms[-1],False)
        for j in ((0,1) if pose=='side' else (1,0)):
            base,knee,ankle,heading=s.LEGS[pose][j]
            knee=add(knee,((1-2*j)*squeeze,0))
            s.leg(im,(base,knee,ankle,heading),j)
        if pose=='knees':s.folded_seam(d,1)
        put(im,s.rig().faces[mood],*head)
        put(im,self.hold)
        for j,arm in enumerate(arms):s.arm(im,j,arm,True,False)
        put(im,self.grip)
        for j,arm in enumerate(arms):
            s.hand(im,j,arm,bool(self.arms[j] and self.arms[j][0]>.45))
        put(im,self.front)
        return im


# ----- Cross-legged ---------------------------------------------------------
def ukulele(sc,t):
    g=span(t,.03,.19,.83,.97)
    rhythm=span(t,.16,.24,.77,.85)
    beat=sin(6*tau*t)*rhythm
    sweep=sin(9*tau*t)*rhythm
    guitar=Pen(sc.h,73,135-14*g+beat,g,-.32+.065*beat)
    p=guitar
    p.box(TAN,3,-4,41,4,b=2)
    p.box(BROWN,6,-2,40,2,edge=None)
    for i in range(13,39,4):p.path(CREAM,1,(i,-2),(i,2))
    p.poly(ORANGE,(36,-3),(40,-5),(47,-4),(47,4),(40,5),(36,3),b=2)
    for i in (40,45):
        for j in (-5,5):p.oval(HONEY,i,j,2)
    # Two lobes at the bridge and the neck form the waist.
    p.poly(TAN,(-14,-11),(-8,-14),(-3,-13),(2,-9),(9,-10),(14,-7),
           (16,-2),(15,5),(10,10),(3,9),(-4,14),(-12,14),(-18,9),(-20,1),(-18,-7),b=2)
    p.poly(HONEY,(-13,-10),(-8,-12),(-4,-11),(1,-7),(9,-8),(13,-6),
           (14,0),(11,6),(3,6),(-4,11),(-12,11),(-16,7),(-18,0),(-16,-7),edge=None)
    p.oval(BROWN,1,0,6)
    p.oval(K,1,0,4)
    p.box(TAN,-12,-5,-9,5)
    for i in (-2,0,2):
        p.path(CREAM,1,(-9,i),(38,i))
    p.dot(W,-12,-8,1)
    sc.reach(0,g,p.pt(-3,6*sweep),(59,111+2*beat))
    sc.reach(1,g,p.pt(26+3*cos(tau*4*t),1),(105,119))
    notes(sc.f,t,.19,.90,6)
    return sc.end(face(t,(.09,'open'),(.20,'right'),(.39,'happy'),(.52,'laugh'),(.68,'closed'),
                       (.81,'laugh'),(.92,'wink')),1.7*beat,1.4*beat,1.7*rhythm,beat)


def sketch(sc,t):
    g=span(t,.025,.18,.84,.97)
    show=span(t,.62,.71,.83,.93)
    p=Pen(sc.h,81,135-9*g-7*show,g)
    p.box(TEAL,-21,-15,21,16,3,b=2)
    p.box(W,-18,-13,18,13,1)
    for k in range(-14,16,6):
        p.box(INDIGO,k,-16,k+2,-11,1)
    drawings=[(OCEAN,[(-12,-4),(-12,-9),(-5,-6),(5,-6),(12,-9),(12,-1),
                       (11,5),(6,8),(-6,8),(-11,5),(-12,-4)]),
              (K,[(-5,-1),(-5,1)]),(K,[(5,-1),(5,1)]),
              (RUBY,[(-3,3),(0,5),(3,3)]),
              (STRIPE,[(-10,2),(-8,2)]),(STRIPE,[(8,2),(10,2)])]
    tip=(-12,-4)
    last=tip
    end=.15
    for j,(ink,pts) in enumerate(drawings):
        start=.18 if j==0 else .405+(j-1)*.044
        finish=start+(.19 if j==0 else .019)
        if t<start:
            move=rise(t,end,start)
            tip=add(mix(last,pts[0],move),(0,-3*sin(pi*move)))
            break
        f=rise(t,start,finish)*(len(pts)-1)
        k=int(f)
        tip=mix(pts[k],pts[min(k+1,len(pts)-1)],f-k)
        p.path(ink,2,*pts[:k+1],tip)
        last,end=pts[-1],finish
        if t<finish:break
    pen=span(t,.105,.18,.614,.705)
    if pen:
        a,b=p.pt(*tip)
        pencil=Pen(sc.g,a,b,pen)
        pencil.poly(HONEY,(0,0),(2,-6),(15,-19),(19,-15),(7,-3))
        pencil.poly(STRIPE,(12,-16),(15,-19),(19,-15),(16,-12))
        pencil.dot(K,0,0,1)
    sc.reach(0,g,p.pt(-17,6),(58,116))
    sc.reach(1,g,mix(p.pt(17,6),add(p.pt(*tip),(8,-8)),pen),(105,113))
    sparkle(sc.f,t,.65,111,104)
    return sc.end(face(t,(.15,'open'),(.27,'left'),(.47,'soft'),(.62,'right'),
                       (.70,'closed'),(.86,'wink'),(.93,'happy')), -1.5*show, 1.8*pen-1.2*show,show)


def block(p,idx):
    colors=[(TEAL,MINT),(RED,BLUSH),(VIOLET,LILAC),(ORANGE,HONEY)]
    c,l=colors[idx]
    if idx==3:
        p.poly(c,(-12,5),(0,-8),(12,5),b=2)
        p.path(l,2,(-7,2),(0,-5),(6,1))
        p.path(K,2,(0,-7),(0,-15))
        p.poly(STRIPE,(0,-15),(8,-13),(0,-10))
        return
    p.box(c,-8,-6,8,6,1,b=2)
    p.box(l,-6,-4,5,3,edge=None)
    if idx==0:p.box(OCEAN,-3,-1,3,5,2)
    elif idx==1:p.heart(0,0,4,RUBY)
    else:p.box(CREAM,-3,-3,3,3,1)


def blocks(sc,t):
    g=span(t,.02,.13,.83,.98)
    w=(82,123)
    for j,(tx,ty) in enumerate(((111,146),(127,146),(119,134),(119,123))):
        start=.04+.16*j
        scale=span(t,start,start+.046,.797+(.02*(3-j)),.89+.02*(3-j))
        if scale<.14:continue
        q=rise(t,start+.017,start+.134)
        handoff=rise(t,start+.092,start+.159)
        placing=bez((86,126),(102,94 if j<2 else 84),(tx,ty),q)
        x,y=placing
        wob=sin(tau*6*t)*bump(t,.69,.84)
        x+=(1+j)*wob
        tilt=(.12*wob if j>=2 else 0)+.19*sin(pi*q)
        block(Pen(sc.g,x,y,scale,tilt),j)
        if t<start+.16:
            w=mix((x-4,y-3),(82,123),handoff)
    sc.reach(1,g,w,(95,124))
    sc.reach(0,g,(67+3*sin(t*6*tau),120-16*bump(t,.69,.82)),(57,113))
    sparkle(sc.f,t,.69,137,112)
    return sc.end(face(t,(.08,'open'),(.53,'right'),(.64,'soft'),(.716,'surprise'),
                       (.85,'happy'),(.94,'wink')),2.1*g,1.1*g*sin(t*tau*6),1.4*g)


def gamepad(sc,t):
    g=span(t,.015,.17,.84,.975)
    game=span(t,.14,.23,.62,.70)
    win=span(t,.59,.68,.80,.91)
    jolt=sin(t*11*tau)*game
    p=Pen(sc.g,81+jolt,132-12*g-10*win+1.3*jolt,g)
    p.box(INDIGO,-23,-11,23,11,5,b=2)
    p.box(TEAL,-23,-10,-14,10,4)
    p.box(STRIPE,14,-10,23,10,4)
    p.box('#251746',-14,-8,14,8,2)
    p.box('#464cb9',-12,-6,12,5,edge=None)
    p.path(MINT,2,(-12,5),(12,5))
    p.path(K,2,(-21,-4),(-17,-4))
    p.path(K,2,(-19,-6),(-19,-2))
    p.dot(W,18,-5,1)
    p.dot(HONEY,21,-2,1)
    runner=-10+19*rise(t,.15,.6)
    h=5*bump(t,.29,.5)
    p.box(HONEY,runner-1,-h,runner+1,3-h,edge=None)
    p.star(9,-2,3,W)
    sc.reach(0,g,p.pt(-19,4+2*jolt),(55,111))
    sc.reach(1,g,p.pt(19,4-2*jolt),(107,111))
    for j in range(3):
        k=span(t,.17+.125*j,.205+.125*j,.84,.89)
        heart(sc.f,115+10*j,82-4*j-2*cos(t*tau*4+j),round(4*k),STRIPE)
    trophy=Pen(sc.f,29,85-9*win,win)
    for k in (-1,1):
        trophy.oval(HONEY,k*8,-4,5,5)
        trophy.oval(W,k*8,-4,3,3)
    trophy.poly(GOLD,(-8,-10),(8,-10),(7,-1),(2,4),(2,8),(7,9),(7,12),
                (-7,12),(-7,9),(-2,8),(-2,4),(-7,-1),b=2)
    trophy.heart(0,-4,4,RED)
    sparkle(sc.f,t,.63,17,62)
    return sc.end(face(t,(.12,'open'),(.27,'soft'),(.40,'surprise'),(.56,'half'),
                       (.63,'closed'),(.77,'laugh'),(.90,'happy')),jolt,1.8*game-2.4*win,3*win,jolt)


def drums(sc,t):
    g=span(t,.025,.18,.84,.97)
    play=span(t,.16,.23,.76,.85)
    hit=[(.5+.5*sin(tau*6*t+pi*j))*play for j in range(2)]
    y=149-11*g
    drum=Pen(sc.h,81,y,g)
    drum.box(RED,-21,-8,21,10,4,b=2)
    drum.oval(RUBY,0,8,21,4)
    for j in range(-18,18,9):
        drum.path(HONEY,2,(j,-5),(j+4,8),(j+9,-5))
    drum.oval(HONEY,0,-8,22,6,b=2)
    drum.oval(CREAM,0,-8,19,4)
    drum.path(W,1,(-14,-10),(1,-11))
    for j in range(2):
        u=hit[j]
        side=2*j-1
        palm=(81+side*(23-3*u),108+8*u)
        sc.reach(j,g,palm,(81+side*27,117),arc=-4)
        if g>.1:
            grip=mix(s.ARMS['cross'][j][2],palm,g)
            angle=-1.2+2.03*u
            end=add(grip,(-side*16*g*cos(angle),16*g*sin(angle)))
            link(sc.g,HONEY,[grip,end],2)
            ring(sc.g,*end,round(4*g),SKY if j else BLUSH)
            if u>.85:rays(sc.f,*end,7,(u-.85)/.15,.4,4)
    notes(sc.f,t,.16,.90,5)
    return sc.end(face(t,(.16,'open'),(.29,'wink'),(.48,'happy'),(.75,'laugh'),(.90,'happy')),
                  1.6*(hit[0]-hit[1]),1.6*play*sin(tau*12*t),play*1.5)


def pizza(sc,t):
    g=span(t,.02,.18,.83,.97)
    lift=span(t,.17,.435,.515,.78)
    bite=rise(t,.465,.515)
    sway=1.5*lift
    nod=1.45*bump(t,.44,.54)+.7*bump(t,.54,.61)
    mouth=sc.mouth(sway,nod)
    tray=Pen(sc.h,71,138-10*g,g)
    tray.oval(TEAL,0,2,21,6)
    tray.oval(W,0,0,21,5)
    tray.oval(TAN,0,-3,17,6)
    tray.oval(GOLD,0,-4,16,5)
    for x,y in [(-9,-4),(0,-7),(7,-3),(-3,-3)]:tray.oval(RED,x,y,3,2,edge=None)
    x,y=mix(tray.pt(0,-7),mouth,lift)
    p=Pen(sc.g,x,y,g,-.10+.09*lift)
    # Two strands of mozzarella stretch, then break at different heights.
    # The short trailing ends fall back into the dish as the hand pauses.
    for j in range(2):
        if .19<t<.54-.037*j:
            u=rise(t,.455-.037*j,.54-.037*j)
            a=tray.pt(1+6*j,-6)
            c=mix(p.pt(6+4*j,6+2*j),a,u*u)
            b=add(mix(a,c,.5),((-2.5+j*3)*(1-u),3*(1-u)))
            pts=[bez(a,b,c,k/9) for k in range(10)]
            trace(sc.h,HONEY,pts,2 if j else 3)
            trace(sc.h,W if j else CREAM,pts,1)
    p.poly(HONEY,(6*bite,0),(18,-2),(15,13),(7*bite,6*bite),
           (8*bite,3*bite),(6*bite,3*bite))
    p.path(BROWN,6,(18,0),(16,7),(14,12))
    p.path(ORANGE,4,(18,0),(16,7),(14,12))
    p.path(CREAM,1,(17,-1),(16,2))
    p.dot(RED,12,4,3)
    if bite<.8:p.dot(RED,6,2,2)
    p.dot(W,13,2,1)
    sc.reach(0,g,tray.pt(-14,2),(56,118))
    sc.reach(1,g,p.pt(18,8),(105,114))
    affection(sc.f,t,.54)
    return sc.end(face(t,(.09,'open'),(.22,'left'),(.35,'surprise'),(.435,'blow'),(.502,'chew'),
                       (.57,'closed'),(.64,'chew'),(.76,'happy'),(.88,'wink')),sway,nod,lift)


def spinner(sc,t):
    g=span(t,.015,.15,.84,.96)
    cast=rise(t,.19,.32)
    ret=rise(t,.70,.84)
    turn=span(t,.28,.36,.71,.81)
    x=between(t,(0,77),(.17,77),(.32,37),(.50,83),(.66,120),(.78,91),(.84,79))
    y=119+20*(cast-ret)-10*bump(t,.19,.32)-14*bump(t,.70,.84)
    tilt=.12*sin(22*tau*t)*turn+.36*bump(t,.66,.77)
    p=Pen(sc.g if t<.22 or t>.773 else sc.f,x,y,g,tilt)
    if turn>.5 and (x<48 or x>109):
        Pen(sc.f,x,151,turn).oval(TEAL,0,0,8,1,edge=None)
    if .10<t<.27:
        end=(94+20*rise(t,.11,.23),114-9*rise(t,.12,.25))
        trace(sc.f,CREAM,[(x,y-4),end],2)
    p.poly(TEAL,(-12,-3),(12,-3),(4,7),(0,12),(-4,7),b=2)
    p.oval(LILAC,0,-4,13,6,b=2)
    p.oval(STRIPE,0,-5,9,4)
    p.box(GOLD,-2,-12,2,-4,1)
    p.dot(W,round(7*sin(t*25*tau)), -6,1)
    if turn>.2:
        for j in (-1,1):
            p.path(SKY,2,(j*9,6),(j*15,4),(j*17,1))
    sc.reach(0,g,(69-19*bump(t,.12,.40),121-10*bump(t,.12,.45)),(62,124))
    sc.reach(1,g,(89+21*bump(t,.11,.31)+20*bump(t,.62,.86),
                  118-14*bump(t,.11,.31)+7*bump(t,.62,.86)),(103,113))
    return sc.end(face(t,(.09,'open'),(.38,'left'),(.51,'surprise'),(.71,'right'),(.87,'happy')),
                  (x-80)*.055*g,1.5*turn,turn*2)


def camera(sc,t):
    g=span(t,.03,.18,.84,.96)
    aim=span(t,.13,.29,.43,.58)
    flash=bump(t,.34,.42)
    printed=span(t,.48,.64,.84,.95)
    show=span(t,.59,.72,.79,.90)
    p=Pen(sc.h,81-12*show,133-12*g-32*aim+2*flash,g)
    p.box(INDIGO,-18,-11,18,12,4,b=2)
    p.box(MINT,-18,-11,18,8,3,b=2)
    p.box(TEAL,-17,3,17,9,2)
    p.box(STRIPE,-12,-14,-6,-11,1)
    p.box(W,6,-9,15,-3,1)
    p.oval(INDIGO,-2,0,9,b=2)
    p.oval(SKY,-2,0,6)
    p.oval(OCEAN,-2,0,4,edge=None)
    p.dot(W,-4,-2,2)
    p.path(K,2,(-10,9),(10,9))
    star(sc.f,*p.pt(11,-6),round(18*flash),GOLD)
    rays(sc.f,*p.pt(11,-6),17,flash,n=7,color=SKY)
    film=blank()
    paper=Pen(ImageDraw.Draw(film),82+24*show,116+19*printed-32*show,
              1-rise(t,.844,.95),.13*show)
    paper.box(W,-11,-12,11,13,b=1)
    paper.box(LILAC,-9,-10,9,8)
    style=s.costume.get()
    ink=style.hair[1] if style and style.name!='chunky' else BLUE
    paper.oval(ink,0,-2,7,7)
    paper.oval(SKIN,0,1,5,4)
    paper.path(ink,3,(-5,-2),(-1,-6),(5,-3))
    paper.dot(K,-2,0,1)
    paper.dot(K,2,0,1)
    paper.heart(7,-7,3,RED)
    if printed>.005:
        if t<.63:
            film.paste((0,0,0,0),(0,0,160,130))
        put(sc.grip,film)
    take=span(t,.547,.647,.798,.919)
    sc.reach(0,g,p.pt(-15,4),(58,108))
    sc.reach(1,g,mix(p.pt(15,4),paper.pt(7,9),take),(104,109))
    sparkle(sc.f,t,.65,123,90)
    return sc.end(face(t,(.18,'open'),(.32,'soft'),(.41,'closed'),(.55,'surprise'),
                       (.69,'right'),(.87,'wink')), -1.6*show,-2*flash,flash*2)


# ----- Knees tucked up ------------------------------------------------------
def blanket(sc,t):
    g=span(t,.03,.22,.80,.98)
    tug=span(t,.20,.37,.64,.77)
    peek=bump(t,.49,.67)
    pulse=sin(tau*t*3.3)*span(t,.20,.30,.70,.77)
    # The fabric unfurls from the lap, then the hem gathers below her nose.
    cx=81+2*peek
    y=136-31*g-5*tug+3*peek+pulse
    bottom=139+8*g
    w=25*g
    if g>.05:
        folded=[(cx-w,y),(cx-w-4,y+9),(cx-w-5,bottom-7),
                (cx-w-2,bottom-2),(cx-6,bottom-1),(cx,bottom-2),(cx+9,bottom),
                (cx+w+4,bottom-2),(cx+w+5,y+9),(cx+w,y)]
        quilt=blank()
        d=ImageDraw.Draw(quilt)
        polygon(d,INDIGO,folded)
        mask=quilt.getchannel('A')
        for j in range(5):
            for k in range(7):
                a=round(cx+(k-3)*9)
                b=round(y+5+j*11)
                c=(VIOLET,LILAC,'#9688ee')[(k+j)%3]
                d.rectangle((a-4,b,a+4,b+10),c)
                if (j+k)%4==0:star(d,a,b+5,3,CREAM)
                elif (j+k)%4==1:heart(d,a,b+5,2,BLUSH)
        for j in range(2):
            trace(d,INDIGO,[(cx+(2*j-1)*17,y+11),(cx+(2*j-1)*21,bottom-2)],2)
        quilt.putalpha(mask)
        put(sc.hold,quilt)
        trace(sc.h,K,folded+[folded[0]],2)
        p=Pen(sc.h,cx,y)
        p.box(CREAM,-w-2,-2,w+2,6,3,b=2)
        for j in range(-2,3):p.heart(j*8*g,2,2,STRIPE)
        trace(sc.h,GLINT,[(cx-w,bottom-4),(cx-3,bottom-5),(cx+9,bottom-3),(cx+w,bottom-5)],2)
    sc.pair(g,(cx-w+5,y+5),(cx+w-5,y+5))
    for j in range(3):
        k=bump(t,.28+j*.105,.5+j*.105)
        if k:
            x=120+5*j
            star(sc.f,x,77-k*23,round(5*k),LILAC)
    return sc.end(face(t,(.12,'open'),(.23,'soft'),(.32,'low'),(.49,'closed'),
                       (.64,'wink'),(.78,'happy'),(.88,'soft')),2*peek,1.3*tug+1.35*pulse,1.5*tug)


def fireflies(sc,t):
    g=span(t,.025,.19,.84,.97)
    openjar=span(t,.17,.30,.73,.83)
    jar=Pen(sc.h,78,137-12*g,g)
    jar.box(TEAL,-13,-10,13,14,6,b=2)
    jar.box(SKY,-10,-9,10,11,4,edge=None)
    jar.box(FROST,-10,-12,10,-8,2)
    jar.path(W,2,(-8,-6),(-8,3))
    jar.path(W,1,(-5,-6),(-5,-4))
    jar.path(OCEAN,1,(6,-6),(8,-4),(8,8),(5,10))
    jar.path(FROST,2,(-6,9),(4,9))
    jar.star(4,0,4,W)
    jar.star(-4,5,2,HONEY)
    jar.path(TEAL,1,(-8,-9),(8,-9))
    lid=Pen(sc.g,78+29*openjar,137-26*g-7*openjar,g,.38*openjar)
    lid.box(TAN,-11,-3,11,4,2,b=2)
    lid.box(HONEY,-9,-2,9,1,edge=None)
    for j in range(4):
        a=span(t,.23+j*.045,.40+j*.044,.58+j*.028,.72+j*.023)
        u=tau*(t*2.1+j*.27)
        ox,oy=(75+6*(j%2),123+8*(j//2))
        end=[(130,61),(31,69),(104,24),(55,23)][j]
        x,y=bez((ox,oy),(110 if j%2==0 else 42,98),
                (end[0]+7*cos(u),end[1]+8*sin(u)),a)
        k=(.75+.22*sin(t*8*tau+j))*g*(1+.32*a)
        if k<.08:continue
        bug=Pen(sc.f,x,y,k,.2*sin(12*tau*t))
        if a>.25:
            bug.oval(FROST,-2,-3,2,2)
            bug.oval(FROST,2,-3,2,2)
        bug.oval(HONEY,0,0,3)
        bug.dot(GLINT,0,0,1)
        if a>.38:
            star(sc.f,x+6,y-4,round(3*k),GOLD)
            star(sc.f,x-6,y+6,round(2*k),TEAL)
    sc.reach(0,g,jar.pt(-11,4),(59,117))
    sc.reach(1,g,lid.pt(8,2),(104,116))
    return sc.end(face(t,(.11,'open'),(.24,'soft'),(.39,'right'),(.49,'surprise'),
                       (.63,'left'),(.76,'happy'),(.90,'soft')),2*sin(2*sc.a)*openjar,
                  -2*openjar,openjar)


def rabbit(p,t,chew,closed):
    # Long ears pivot independently when the rabbit spots its carrot.
    for sign in (-1,1):
        hx=sign*6
        e=Pen(p.d,*p.pt(hx,-7),p.z,sign*(.13+chew*.32+.17*sin(5*tau*t+sign)))
        e.oval(W,0,-8,4,11,b=2)
        e.oval(BLUSH,0,-8,1.5,7,edge=None)
    p.oval(W,10,17,5)
    p.oval(CREAM,0,13,10,11,b=2)
    p.oval(W,0,13,7,8,edge=None)
    p.oval(W,0,0,13,11,b=2)
    for j in (-1,1):
        if closed:p.path(K,2,(j*5-2,1),(j*5,-1),(j*5+2,1))
        else:
            p.oval(K,5*j,0,1.5,2)
            p.dot(W,5*j,-1,0)
        p.dot(BLUSH,8*j,3,2)
        p.oval(W,6*j,20,5,3)
        p.oval(W,5*j,11,3,4)
    p.dot(STRIPE,0,2,1)
    p.path(K,1,(-2,4),(0,5+chew),(2,4))
    p.box(TEAL,-4,9,4,12,1)


def bunny(sc,t):
    g=span(t,.02,.18,.81,.95)
    u=span(t,.065,.22,.79,.93)
    h=span(t,.19,.36,.67,.84)
    chew=(.5+.5*sin(tau*15*t))*span(t,.33,.38,.59,.66)
    hop=bump(t,.14,.27)+bump(t,.68,.84)
    x=130-15*h
    y=128-15*hop-10*bump(t,.585,.754)-chew*.96
    rabbit(Pen(sc.h,x,y,u),t,chew,.38<t<.56 or .7<t<.83)
    progress=rise(t,.36,.62)
    # The exposed orange length shortens a notch with each nibble.
    grip=(91+5*h+7*progress,132-3*h+chew-5*bump(t,.59,.712))
    stick=Pen(sc.g,*grip,g*(1-rise(t,.605,.671)),.08)
    length=18-8*progress
    stick.poly(ORANGE,(0,-4),(length,0),(0,4),(-3,2),(-3,-2))
    stick.path(TAN,1,(3,-2),(4,1))
    for k in (-1,0,1):
        stick.path(FOREST,4,(-2,0),(-10,k*5))
        stick.path(LIME,2,(-2,0),(-10,k*5))
    nuzzle=span(t,.54,.62,.70,.79)
    sc.reach(1,g,grip,(106,115))
    sc.reach(0,g,(70,118-17*nuzzle),(58,116))
    affection(sc.f,t,.47,123,92)
    affection(sc.f,t,.60,130,94,HONEY)
    return sc.end(face(t,(.08,'open'),(.25,'right'),(.33,'surprise'),(.48,'right'),
                       (.58,'happy'),(.72,'laugh'),(.88,'right')),2*h+2*nuzzle,chew*1.9+nuzzle,1.5*hop)


def steam(d,x,y,t,g):
    for j in (-1,1):
        u=(3*t+.27*j)%1
        v=g*sin(u*pi)
        if v<.2:continue
        pts=[]
        for k in range(8):
            f=u+k*.037*v
            pts.append((x+3*j+1.6*sin(f*tau*1.4)-8*f,y-13*f))
        trace(d,SKY,pts,2)
        trace(d,W,pts,1)


def cocoa(sc,t):
    g=span(t,.025,.18,.845,.965)
    sip=span(t,.34,.465,.558,.665)
    wipe=span(t,.66,.737,.805,.91)
    brush=rise(t,.72,.804)
    nod=1.4*sip-.8*wipe
    mx,my=sc.mouth(sip,nod)
    # Keep the far rim against her lips; the cup lowers before the free hand
    # crosses her cheek. The other hand supports it under the curved base.
    x,y=mix((81-7*wipe,133-13*g),(mx,my+10),sip)
    mug=Pen(sc.h,x,y,g,-.07*sip)
    mug.oval(RED,14,-1,7,8,b=1)
    mug.oval(CREAM,14,-1,4,5)
    mug.poly(RED,(-13,-7),(-13,4),(-11,8),(-8,10),(7,10),
             (10,8),(12,4),(12,-8),b=2)
    mug.poly(STRIPE,(-11,-7),(-11,4),(-8,7),(7,7),(10,4),(10,-7),edge=None)
    mug.oval(CREAM,0,-7,13,4,b=1)
    mug.oval(BROWN,0,-7,11,3,edge=None)
    mug.oval(CREAM,-6,-7,2,1,edge=None)
    mug.path(W,1,(-7,-8),(-5,-8))
    mug.path(TAN,1,(-1,-6),(2,-6),(6,-7),(8,-7))
    mug.dot(CREAM,5,-8,1)
    mug.heart(0,1,4,W)
    mug.path(BLUSH,1,(-9,-3),(-9,3),(-8,5))
    steam(sc.f,x-10,y-11,t,span(t,.1,.16,.31,.4))
    dab=span(t,.61,.656,.73,.765)
    if dab>.08:
        # A small dab stays beside the lips, behind the wiping fingers.
        p=Pen(sc.h,mx+4-3*brush,my+2,dab)
        p.oval(CREAM,1,0,2,1,edge=None)
        p.dot(W,0,0,1)
        p.dot(W,2,-1,1)
    sc.reach(0,g,mug.pt(-10,4+2*wipe),(60,116-6*sip))
    sc.reach(1,g,mix(mug.pt(17,1),(mx+7-10*brush,my+2),wipe),(105-5*wipe,116-4*sip-7*wipe))
    affection(sc.f,t,.6,117,98)
    return sc.end(face(t,(.145,'open'),(.235,'soft'),(.385,'blow'),(.422,'half'),
                       (.59,'closed'),(.686,'surprise'),(.83,'wink'),(.94,'happy')),sip,nod,1.6*wipe)


def lantern(sc,t):
    g=span(t,.02,.2,.80,.98)
    high=span(t,.16,.32,.69,.87)
    glow=span(t,.23,.32,.76,.85)
    moon=Pen(sc.b,32,53-26*glow,glow)
    moon.poly(HONEY,(-3,-12),(-7,-6),(-7,1),(-3,6),(3,8),(10,5),(6,11),
              (1,13),(-6,12),(-12,7),(-14,-2),(-11,-8),b=2)
    moon.star(4,-4,6,GOLD)
    for j in range(3):
        star(sc.b,40+j*14,23+8*sin(j*2+tau*t),round(glow*(3+2*cos(t*tau*3+j))),SKY)
    # Her grip lifts a bamboo handle; the lantern swings with a delayed phase.
    grip=(105+4*high,118-22*high)
    if g>.1:
        anchor=mix(s.ARMS['knees'][1][2],grip,g)
        top=add(anchor,(20*g,-6*g))
        link(sc.h,HONEY,[add(anchor,(-6,2)),top],2)
        arc=sin(3*tau*t-.65)*.23*g
        cx,cy=add(top,(sin(arc)*25*g,21*g))
        lamp=Pen(sc.f,cx,cy,g,-arc)
        trace(sc.f,K,[top,lamp.pt(-8,-11)],1)
        trace(sc.f,K,[top,lamp.pt(8,-11)],1)
        lamp.oval(RED,0,0,12,13,b=2)
        lamp.oval(ORANGE,0,0,8,12,edge=None)
        lamp.oval(HONEY if glow>.25 else RED,0,0,4,12,edge=None)
        lamp.star(0,0,6*glow,W)
        for j in (-1,1):
            lamp.box(GOLD,-8,j*12-2,8,j*12+2,1)
        lamp.path(K,3,(0,14),(0,17))
        lamp.box(RED,-2,17,2,21,1)
        lamp.path(GOLD,1,(0,18),(0,20))
        lamp.path(RUBY,1,(2,17),(4,20))
        lamp.path(RUBY,1,(-2,17),(-4,20))
        if glow>.15:
            star(sc.f,cx-15,cy-7,round(4*glow),HONEY)
            star(sc.f,cx+14,cy+7,round(4*glow),GOLD)
    sc.reach(1,g,grip,(97,125))
    sc.reach(0,g,(69,125-22*glow),(57,114))
    return sc.end(face(t,(.11,'open'),(.29,'right'),(.43,'surprise'),(.62,'left'),
                       (.76,'happy'),(.90,'right')),-1.8*glow,-1.7*high,glow)


def penguin_pal(p,t,flap,fell):
    # White bib, saffron beak and a scarf streaming behind.
    for j in (-1,1):
        p.oval(ORANGE,j*5,10,5,2)
    p.oval(INDIGO,0,0,11,12,b=2)
    p.oval(W,0,3,8,8,edge=None)
    p.oval(W,-3,-3,5,5,edge=None)
    p.oval(W,3,-3,5,5,edge=None)
    for j in (-1,1):
        if fell:p.path(K,1,(j*4-2,-4),(j*4,-2),(j*4+2,-4))
        else:p.oval(K,j*4,-4,1,2)
        p.dot(BLUSH,j*6,-1,1)
        p.path(K,5,(j*9,0),(j*14,3-9*flap))
        p.path(INDIGO,3,(j*9,0),(j*14,3-9*flap))
    p.poly(ORANGE,(-3,-1),(0,-3),(3,-1),(0,1))
    p.path(K,5,(-15,-2+3*sin(8*tau*t)),(-8,3),(8,3))
    p.path(RED,3,(-15,-2+3*sin(8*tau*t)),(-8,3),(8,3))
    p.dot(GOLD,5,3,1)


def penguin(sc,t):
    g=span(t,.06,.15,.83,.95)
    sheet=span(t,.025,.14,.84,.97)
    p=Pen(sc.f,80,148,sheet)
    p.oval(OCEAN,0,0,61,4)
    p.oval(SKY,0,-1,60,3,edge=None)
    p.path(W,1,(-38,-1),(19,-1))
    x=between(t,(0,28),(.14,29),(.37,86),(.48,115),(.61,121),(.74,77),(.90,32))
    slide=span(t,.33,.41,.52,.61)
    hop=bump(t,.21,.30)+bump(t,.53,.66)+.65*bump(t,.7,.79)
    tilt=slide*1.2+.1*sin(8*tau*t)
    wing=.5+.48*sin(12*tau*t)
    if g:
        penguin_pal(Pen(sc.f,x,133-14*hop,g,tilt),t,wing,bool(slide>.6))
    for i in range(3):
        q=bump(t,.39+i*.025,.54+i*.025)
        star(sc.f,122+7*i,133-23*q,round(4*q),ICE)
    clap=span(t,.55,.61,.79,.89)
    cl=2.15*(1+sin(13*tau*t))*clap
    sc.reach(0,g,(64+10*clap+cl,116-8*clap),(59,116))
    sc.reach(1,g,(96+16*slide-6*clap-cl,117+6*slide-8*clap),(104,120))
    affection(sc.f,t,.59,117,105)
    return sc.end(face(t,(.09,'open'),(.29,'left'),(.44,'surprise'),(.54,'right'),
                       (.65,'wink'),(.79,'happy'),(.91,'left')), .052*(x-80)*g,1.6*slide-.75*hop,2*hop)


def snowglobe(sc,t):
    g=span(t,.02,.15,.84,.98)
    shake=span(t,.16,.22,.41,.49)
    rock=sin(7*tau*t)*shake
    spring=span(t,.47,.56,.77,.84)
    x,y=81+6*rock,136-18*g-5*spring+2*rock
    p=Pen(sc.h,x,y,g,.12*rock)
    p.oval(SKY,0,0,18,b=2)
    p.oval(OCEAN,1,1,15,edge=None)
    p.oval(W,0,11,11,3,edge=None)
    for h in (0,5,10):
        p.poly(TEAL,(6,h-11),(1,h),(12,h),edge=FOREST)
    p.oval(W,-4,6,6)
    p.oval(W,-4,-3,5)
    p.box(RUBY,-10,-10,1,-7)
    p.box(RED,-8,-13,-2,-9)
    p.dot(K,-6,-4,1)
    p.dot(K,-2,-4,1)
    p.path(ORANGE,2,(-4,-1),(0,-1))
    p.path(RED,2,(-9,1),(1,1))
    p.path(FROST,2,(-14,-6),(-11,-11),(-8,-13))
    p.box(INDIGO,-15,13,15,20,2,b=2)
    p.box(LILAC,-11,15,11,17,edge=None)
    p.heart(0,16,3,STRIPE)
    for j in range(13):
        u=(t*2.06+j*.618)%1
        yy=-13+25*u
        xx=(12*sqrt01(1-(yy/14)**2))*sin(j*1.7+t*6)
        p.dot(W,xx,yy,1 if j%3 else 0)
    for j in range(7):
        f=(t-.39-j*.028)/.23
        if 0<f<1:
            xx=81+(-1)**j*(22+34*f)
            yy=113-45*sin(pi*f)-16*f
            star(sc.f,xx,yy,round(5*sin(pi*f)),SKY)
    sc.pair(g,p.pt(-14,12),p.pt(14,12))
    return sc.end(face(t,(.14,'open'),(.28,'left'),(.42,'right'),(.56,'surprise'),
                       (.75,'happy'),(.88,'soft')),-1.8*rock,-1.9*spring,1.7*shake)


def sqrt01(x):
    return max(x,0)**.5


def story(sc,t):
    g=span(t,.02,.17,.86,.97)
    openbook=span(t,.12,.24,.77,.90)
    castle=span(t,.43,.57,.70,.79)
    p=Pen(sc.h,81,137-12*g+4*castle,g)
    width=10+14*openbook
    for j in (-1,1):
        w=j*width
        p.poly(VIOLET,(0,-7),(w,-13),(w,9),(0,14),b=2)
        p.poly(CREAM,(0,-9),(w*.5,-14),(w*.88,-14),(w*.88,6),(w*.45,6),(0,10))
        for k in range(3):
            p.path(TAN,1,(j*4,-6+4*k),(w*.47,-9+4*k),(w*.77,-9+4*k))
    p.path(K,2,(0,-8),(0,12))
    p.path(RED,2,(-4,5),(-4,14))
    flip=span(t,.24,.27,.39,.43)
    q=rise(t,.26,.42)
    if flip:
        w=cos(pi*q)*22
        h=9*sin(pi*q)
        p.poly(W,(0,-9),(w,-13-h),(w,7-h),(0,10))
    # A fold-out castle rises from the centre crease.
    c=Pen(sc.f,81,124-5*castle,.72*castle)
    c.box(LILAC,-13,-5,13,13,1,b=2)
    c.box(INDIGO,-3,6,3,13,3)
    for j in (-1,0,1):
        x=j*11
        y=3*abs(j)
        c.box(FROST,x-5,-12+y,x+5,7+y,1)
        c.poly(STRIPE,(x-7,-10+y),(x,-19+y),(x+7,-10+y),b=2)
        c.box(INDIGO,x-1,-6+y,x+1,-1+y,1)
    c.path(K,1,(0,-18),(0,-24))
    c.poly(GOLD,(0,-24),(8,-22),(0,-20))
    if .43<t<.72:
        u=rise(t,.43,.72)
        x,y=bez((118,73),(122,12),(44,21),u)
        star(sc.f,x,y,round(7*sin(u*pi)),HONEY)
        for k in range(1,5):
            a=bez((118,73),(122,12),(44,21),max(0,u-k*.035))
            star(sc.f,*a,round(4*sin(u*pi)*(1-k*.15)),LILAC)
    sc.reach(0,g,p.pt(-width+5,5),(58,119))
    sc.reach(1,g,mix(p.pt(width-5,5),(89+12*cos(q*pi),114),flip),(104,118))
    return sc.end(face(t,(.13,'open'),(.26,'left'),(.38,'right'),(.45,'soft'),
                       (.57,'surprise'),(.71,'happy'),(.82,'closed'),(.91,'wink')),
                  1.4*sin(sc.a*2)*openbook,1.4*openbook-3*castle,castle)


# ----- Sitting sideways -----------------------------------------------------
def plane_path(t):
    if t<.20:
        u=rise(t,.02,.20)
        return bez((20,62),(53,9),(98,17),u)
    if t<.39:
        u=rise(t,.20,.39)
        return bez((98,17),(156,41),(108,100),u)
    if t<.69:
        return between(t,(.39,(108,100)),(.51,(99,115)),(.61,(94,115)),(.69,(99,98)))
    return bez((99,98),(132,83),(145,29),rise(t,.69,.96))


def airmail(sc,t):
    g=span(t,.02,.10,.87,.96)
    grab=span(t,.27,.39,.69,.76)
    wind=span(t,.46,.56,.61,.70)
    throw=span(t,.636,.724,.731,.836)
    x,y=plane_path(t)
    r=between(t,(.02,-1.12),(.16,-.2),(.29,.88),(.38,2.09),(.47,3.10),(.58,3.32),
              (.67,5.69),(.74,5.96),(.93,5.08))
    # Dotted track kept behind the head. The folds close around the crease.
    if t<.43 or t>.71:
        for j in range(1,12):
            before=t-j*.008
            if .035<before<.32 or .72<before<.92:
                q=plane_path(before)
                dot(sc.b,*q,1 if j<7 else 0,TEAL)
    p=Pen(sc.g,x,y,g*(1+.12*grab),r)
    p.poly(FROST,(-12,-11),(19,0),(-11,11),(-6,1),b=2)
    p.poly(W,(-12,-11),(18,0),(-6,1))
    p.poly(SKY,(-6,1),(18,0),(-4,5))
    p.path(OCEAN,1,(-6,1),(-5,7))
    p.heart(0,-3,2,STRIPE)
    sc.reach(1,max(grab,throw),mix((min(109,x-1),max(98,y+5)),(114,94),throw),(93,123))
    sc.reach(0,wind,(84,113),(70,123))
    sparkle(sc.f,t,.36,124,91)
    return sc.end(face(t,(.04,'open'),(.15,'left'),(.30,'surprise'),(.45,'right'),
                       (.60,'soft'),(.71,'wink'),(.84,'happy'),(.94,'right')),
                  -2*bump(t,.03,.2)+2.9*grab+1.7*throw,-3*bump(t,.08,.29)+2*wind,3*throw)


def flowerpot(sc,t):
    g=span(t,.04,.17,.84,.96)
    flower=span(t,.34,.67,.81,.93)
    bloom=span(t,.54,.66,.78,.91)
    x=125
    top=137-35*flower
    tilt=1.9*sin(tau*3*t)*flower
    if g>.05:
        root=(x,138)
        toppt=(x+tilt,top)
        link(sc.f,LEAF,[root,(x-2,top+16*flower),toppt],2)
        for j in (-1,1):
            leaf=Pen(sc.f,x,135-12*flower+j*3,g*(.4+.6*flower))
            leaf.poly(LIME,(0,0),(j*3,-6),(j*12,-8),(j*9,-1),(j*6,1),b=1)
            leaf.path(LEAF,1,(0,0),(j*8,-5))
        pot=Pen(sc.f,125,143,g)
        pot.poly(TAN,(-11,-4),(11,-4),(8,9),(-8,9),b=2)
        pot.box(ORANGE,-13,-7,13,-2,1,b=2)
        pot.heart(0,3,3,BLUSH)
        daisy=Pen(sc.f,x+tilt,top,bloom)
        for i in range(8):
            a=tau*i/8+.1*sin(tau*3*t)
            daisy.oval(HONEY if i%2 else GOLD,8*cos(a),8*sin(a),5)
        daisy.oval(BROWN,0,0,7)
        daisy.oval(ORANGE,0,0,5,edge=None)
        for j in (-2,2):daisy.dot(K,j,-1,1)
        daisy.path(K,1,(-2,1),(0,3),(2,1))


def water(sc,t):
    g=span(t,.02,.16,.72,.85)
    pour=span(t,.15,.25,.45,.59)
    flowerpot(sc,t)
    p=Pen(sc.g,85+7*pour,127-16*pour,g,.46*pour)
    p.oval(TEAL,-12,0,9,8,b=2)
    p.oval(FROST,-12,0,5,4)
    p.poly(MINT,(8,0),(24,-12),(27,-9),(10,8),b=2)
    p.poly(TEAL,(21,-14),(24,-16),(32,-8),(29,-5),b=1)
    p.box(TEAL,-11,-9,12,10,3,b=2)
    p.oval(MINT,0,-8,12,3)
    p.heart(2,2,5,GLINT)
    tip=p.pt(29,-10)
    for j in range(5):
        u=((t-.19)*6+j*.21)%1
        a=span(t,.19,.26,.45,.56)
        if a and u:
            pos=bez(tip,(123,114),(125+(j-2)*2,136),u)
            ring(sc.f,*pos,round(a*(1.9+.35*cos(j))),SKY)
    sc.reach(0,g,p.pt(-15,3),(56,117))
    sc.reach(1,g,p.pt(7,7),(102,118))
    affection(sc.f,t,.62,126,88,STRIPE)
    return sc.end(face(t,(.13,'open'),(.38,'right'),(.47,'soft'),(.58,'surprise'),(.72,'laugh'),
                       (.84,'happy'),(.92,'right')),2.2*pour,1.4*pour-1.9*bump(t,.51,.69),pour*1.4)


def letter(sc,t):
    g=span(t,.02,.14,.84,.96)
    write=span(t,.10,.18,.39,.47)
    seal=span(t,.42,.53,.86,.92)
    fly=rise(t,.59,.88)
    center=bez((77,122),(143,98),(125,36),fly)
    x,y=center
    scale=g*(1-.28*fly)
    if seal>.1:
        for j in (-1,1):
            flap=sin(10*tau*t)
            wing=Pen(sc.f,x+j*16*scale,y,scale*span(t,.54,.64,.86,.93),j*.32*flap)
            wing.poly(W,(0,4),(j*10,3),(j*14,-1),(j*10,-2),(j*18,-9),
                      (j*5,-6),(0,-3),b=1)
            wing.path(TEAL,1,(j*3,0),(j*8,-3))
    p=Pen(sc.h if t<.60 else sc.f,x,y,scale,.14*sin(tau*5*t)*fly)
    p.box(W,-18,-11,18,11,2,b=2)
    if seal<1:
        for j in range(3):
            q=rise(t,.13+.085*j,.21+.085*j)
            if q:
                p.path(OCEAN,1,(-13,-6+j*5),(-13+19*q,-6+j*5))
        p.heart(11,5,round(4*rise(t,.34,.4)),STRIPE)
    if seal:
        p.path(VIOLET,1,(-16,9),(0,-5),(16,9))
        p.poly(FROST,(-17,-10),(17,-10),(0,-10+14*seal))
        p.heart(0,1,round(6*seal),RUBY)
    q=min(2.999,max(0,(t-.13)/.085))
    row=int(q)
    u=q-row
    qx=rise(u,0,.56)-(rise(u,.56,1) if row<2 else 0)
    qy=rise(u,.56,1) if row<2 else 0
    tip=p.pt(-11+18*qx,-6+5*(row+qy))
    if write>.05:
        quill=Pen(sc.g,*tip,write)
        quill.poly(LILAC,(4,-6),(5,-15),(13,-23),(19,-24),(18,-15),(10,-8),b=1)
        quill.path(INDIGO,2,(0,0),(15,-20))
        quill.path(VIOLET,1,(9,-13),(15,-13))
    sc.reach(0,g*(1-fly),(61,128),(55,118))
    sc.reach(1,g*span(t,.05,.12,.70,.84),mix((94+14*fly,128-32*fly),add(tip,(6,-7)),write),(102,112))
    if .53<t<.82:
        affection(sc.f,t,.54,82,124)
    return sc.end(face(t,(.12,'open'),(.27,'soft'),(.41,'right'),(.52,'closed'),
                       (.69,'wink'),(.82,'right'),(.92,'happy')),2.4*fly*g,1.8*write,-1.2*write)


def yarn(sc,t):
    g=span(t,.02,.16,.78,.95)
    knit=span(t,.14,.23,.58,.68)
    r=sin(8*tau*t)*knit
    s0=sin(8*tau*t+pi*.5)*knit
    grow=rise(t,.17,.65)
    up=rise(t,.61,.74)
    ball=Pen(sc.f,121+3*r,141,g*(1-up),r*.15)
    ball.oval(RUBY,0,0,11,b=2)
    ball.oval(STRIPE,0,-1,9,edge=None)
    for k in (-5,-1,3):
        ball.path(BLUSH,1,(k-3,6),(k,-1),(k+5,-7))
        ball.path(RUBY,1,(k+5,7),(k,0),(k-4,-4))
    p=Pen(sc.h,78,120-9*up,g)
    if g>.1:
        strand=span(t,.075,.145,.65,.73)
        if strand>.05:
            pts=[bez((88,122),(96+2*r,149),(121,141),j*strand/10) for j in range(11)]
            trace(sc.f,STRIPE,pts,2)
        # Each row drops a little from the crossed needles before she holds it up.
        top=-5-3*up
        bottom=top+5+18*grow
        width=12+7*up
        p.box(STRIPE,-width,top,width,bottom,2,b=2)
        for k in range(5):
            yy=top+3+k*5
            if yy>bottom-1:break
            p.path(BLUSH if k%2 else CREAM,2,(-width+2,yy),(width-2,yy))
        for k in range(-2,3):
            p.path(RUBY,2,(k*4,bottom),(k*4,bottom+2))
        if up>.48:p.heart(0,top+9,round(up*6),RED)
        for j in (-1,1):
            x=78+(16+3*r*j)*j
            y=125+3*s0*j-16*up
            tip=(78-j*(7+4*r),105+2*s0*j-4*up)
            needle=span(t,.035,.14,.62,.71)
            if needle>.05:
                origin=add((x,y),(j*4,4))
                link(sc.g,SKY,[origin,mix(origin,tip,needle)],2)
                ring(sc.g,*origin,round(3*needle),HONEY)
            sc.reach((j+1)//2,g,(x,y),(76+j*21,117))
    sparkle(sc.f,t,.62,104,100)
    return sc.end(face(t,(.12,'open'),(.25,'left'),(.38,'right'),(.54,'soft'),
                       (.65,'surprise'),(.77,'happy'),(.90,'wink')),r*1.6,1.1*knit-.9*up*g,r)


def fish(sc,t):
    g=span(t,.025,.17,.83,.96)
    lure=span(t,.17,.27,.51,.66)
    jump=bump(t,.43,.62)
    p=Pen(sc.f,113,135,g)
    p.oval(FROST,0,0,19,17,b=2)
    p.oval(SKY,0,1,16,14,edge=None)
    p.box(TEAL,-15,-16,15,-11,2)
    p.path(W,2,(-11,-13),(9,-13))
    for j in range(5):
        p.oval([TEAL,ORANGE,INDIGO,STRIPE,TEAL][j],j*4-8,12,3,2)
    p.path(LEAF,2,(11,10),(9,5),(12,0))
    p.path(LEAF,2,(10,6),(6,3))
    p.path(W,2,(-14,-4),(-14,3),(-12,6))
    x=mix(113+7*g*cos(tau*2*t),111,jump)
    y=134+2*sin(tau*3*t)-30*jump
    fish=Pen(sc.f,x,y,g,-.75*sin((t-.43)/.19*tau)*jump)
    side=-1 if .43<t<.60 or sin(tau*2*t)>0 else 1
    fish.poly(RED,(-side*4,0),(-side*11,-5),(-side*10,0),(-side*11,5))
    fish.oval(ORANGE,0,0,7,5)
    fish.path(CREAM,2,(-side*2,-3),(-side*2,3))
    fish.oval(W,side*3,-1,2)
    fish.dot(K,side*3,-1,1)
    for j in range(3):
        u=(4*t+j/3)%1
        p.oval(W,5+2*j,8-15*u,1,edge=OCEAN)
    palm=(98+5*lure,110-10*lure-5*jump)
    sc.reach(1,g,palm,(100,115))
    sc.reach(0,g,(70,125-24*jump),(54,115))
    morsel=span(t,.17,.27,.49,.54)
    if morsel:
        ring(sc.f,106,103,round(3*morsel),HONEY)
    for j in (-1,1):
        u=bump(t,.44,.62)
        if u:
            ring(sc.f,115+j*14,116-9*u,round(2*u),SKY)
    affection(sc.f,t,.53,122,102)
    return sc.end(face(t,(.12,'open'),(.37,'right'),(.45,'soft'),(.57,'surprise'),
                       (.74,'laugh'),(.88,'right')),2.4*lure,1.4*lure-3*jump,1.8*jump)


def pinwheel(sc,t):
    g=span(t,.02,.16,.81,.97)
    lift=span(t,.13,.27,.72,.86)
    gust=span(t,.21,.34,.52,.66)
    x,y=102+2*lift+8*gust,121-15*lift
    center=add((x,y),(13*g,-21*g))
    if g>.05:
        link(sc.h,HONEY,[(x-3,y+5),center],2)
        angle=tau*(.06+.08*t+3.65*rise(t,.23,.84))
        for j,c in enumerate((RED,HONEY,TEAL,VIOLET)):
            p=Pen(sc.f,*center,g,angle+j*pi/2)
            p.poly(c,(0,0),(-4,-8),(0,-17),(10,-11),(10,-6),b=1)
            p.poly((BLUSH,CREAM,MINT,LILAC)[j],(0,0),(0,-16),(4,-8),edge=None)
        ring(sc.f,*center,round(4*g),GOLD)
    sc.reach(1,g,(x,y),(90,125))
    sc.reach(0,g,(62,123-18*lift),(53,114))
    if gust:
        for j in (-1,1):
            for k in range(2):
                u=(t*6+k*.5)%1
                x0=84+22*u
                trace(sc.f,SKY,[(x0,93+j*(2+4*u)),(x0+6*gust,93+j*(3+4*u))],2)
    sparkle(sc.f,t,.50,138,70)
    return sc.end(face(t,(.13,'open'),(.23,'right'),(.55,'blow'),(.65,'surprise'),
                       (.83,'wink'),(.94,'happy')),2.6*gust,-1.9*gust,4.6*gust)


def kite(sc,t):
    g=span(t,.02,.15,.82,.97)
    pull=span(t,.16,.24,.71,.82)
    tug=bump(t,.22,.32)+bump(t,.47,.58)+bump(t,.65,.76)
    origin=(101-4*tug,119-11*pull)
    pos=between(t,(0,(112,111)),(.15,(132,77)),(.29,(128,31)),(.44,(85,18)),
                (.59,(39,26)),(.71,(102,31)),(.84,(134,69)),(.96,(113,108)))
    x,y=pos
    angle=.36*sin(2.6*tau*t)
    if g>.06:
        control=((origin[0]+x)*.5-12*tug,(origin[1]+y)*.5+14*(1-tug))
        pts=[bez(origin,control,pos,j/22) for j in range(23)]
        trace(sc.b,INDIGO,pts,2)
        trace(sc.b,CREAM,pts,1)
        if x>117:
            trace(sc.f,INDIGO,pts[:6],2)
            trace(sc.f,CREAM,pts[:6],1)
        reel=Pen(sc.g,*origin,g,.3+.15*tug)
        reel.box(TAN,-10,-4,10,4,1)
        reel.box(HONEY,-5,-6,5,6,2)
        reel.path(BROWN,1,(-3,-4),(-2,4),(0,-4),(2,4))
        board=Pen(sc.f,x,y,g,angle)
        tail=[board.pt(0,17)]
        for j in range(1,7):
            px=4*sin(7*tau*t-j*.7)
            tail.append(board.pt(px,17+j*3))
        trace(sc.f,BROWN,tail,1)
        for j in (2,5):
            bow=Pen(sc.f,*tail[j],g,angle)
            bow.poly(STRIPE,(-4,-2),(0,0),(4,-2),(4,2),(0,0),(-4,2))
        c=[RED,HONEY,VIOLET,MINT]
        v=[(0,-12),(14,-1),(0,17),(-14,-1)]
        for j in range(4):board.poly(c[j],(0,0),v[j],v[(j+1)%4])
        board.dot(W,0,0,2)
    sc.reach(1,g,add(origin,(7,3)),(90,122))
    sc.reach(0,g,(77+5*tug,119-8*pull+2*tug),(59,116))
    return sc.end(face(t,(.08,'open'),(.28,'right'),(.45,'surprise'),(.62,'left'),
                       (.72,'happy'),(.88,'right')), .047*(x-80)*g,-2.2*pull+tug,2.6*pull)


def sundae(sc,t):
    g=span(t,.025,.16,.81,.96)
    scoop=span(t,.178,.29,.535,.667)
    taste=span(t,.282,.426,.494,.645)
    swallow=rise(t,.419,.475)
    lick=bump(t,.635,.748)
    sway=-1.5*scoop
    nod=1.4*taste+.85*lick
    mx,my=sc.mouth(sway,nod)
    p=Pen(sc.h,65,138-10*g,g)
    p.oval(TEAL,0,13,10,2)
    p.box(FROST,-3,2,3,13,1)
    p.poly(SKY,(-16,-4),(16,-4),(11,3),(5,7),(-5,7),(-11,3),b=2)
    p.heart(0,1,4,STRIPE)
    p.oval(BLUSH,-7,-9,8)
    p.oval(MINT,7,-9,8)
    p.oval(CREAM,0,-15,8)
    p.path(BROWN,3,(-7,-16),(-4,-18),(0,-15),(4,-18),(7,-17))
    p.dot(W,-5,-13,1)
    p.dot(RED,5,-8,1)
    p.path(W,2,(-13,-4),(13,-4))
    # Slide under the cherry before lifting. Tilt the spoon up for the bite,
    # with the end of the handle projecting through a closed hand.
    wait=mix(p.pt(14,-9),p.pt(0,-20),scoop)
    tip=bez(wait,(mx+9,my+15),(mx,my+4-1.8*swallow),taste)
    handle=add(tip,((14+4*taste)*g,(9+3*taste)*g))
    if g>.10:
        link(sc.g,FROST,[tip,add(handle,(3*g,2*g))],2)
        spoon=Pen(sc.g,*tip,g,.23)
        spoon.oval(SKY,0,1,6,3)
        spoon.path(W,1,(-4,0),(2,0))
        z=1-swallow
        if z>.08:
            base=mix(p.pt(0,-21),tip,rise(t,.247,.294))
            item=Pen(sc.g,*base,g*z)
            item.oval(W,0,-2,5,3,edge=BLUSH)
            item.oval(RED,0,-5,3)
            item.dot(W,-1,-6,1)
            if taste<.23:
                item.path(FOREST,1,(0,-8),(2,-11+12*taste),(5,-12+15*taste))
    sc.reach(0,g,p.pt(-10,3),(54,118))
    sc.reach(1,g,handle,(101,117))
    cream=span(t,.5,.54,.655,.695)
    if cream>.05:
        dot(sc.h,mx+4-4*lick,my+2,round(1.3*cream),W)
    affection(sc.f,t,.55,108,98)
    return sc.end(face(t,(.10,'open'),(.23,'left'),(.355,'surprise'),(.423,'blow'),
                       (.55,'closed'),(.63,'chew'),(.742,'taunt'),(.88,'happy')),
                  sway,nod,1.5*taste)


def frame(key,i):
    _,n,pose,_,_=CLIPS[key]
    if i==0 or i==n-1:return s.frame(pose,0)
    t=i/(n-1)
    return globals()[key](Scene(pose,t),t)


def frames(key):
    for i in range(CLIPS[key][1]):
        yield frame(key,i)
