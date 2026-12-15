"""Four little stories per look. Independent body, finger, prop, particle, and seated leg clocks."""
from math import sin,cos,pi,tau
from PIL import ImageDraw
import cards,arms
from arms import mix,shift
from showtime import Pen
from standing import span as H,pulse as P,ease as E,heart,star,put,blank
from standfun import path,oval,rect
K='#1c0e31';D='#50244d';B='#6040a6';R='#ff2878';DR='#a71154';PN='#ff92c8';L='#ffdaee';W='#fff8f0'
G='#ffc337';Y='#fff8a7';OR='#f87829';S='#55dbff';BL='#2563b5';M='#50e8bf';V='#b78aff';JADE='#12aa84';RED='#e31d41'
STORY={
 'heartseeker':(('letter','情书长出翅膀',238,.55),('rose','玫瑰开给你',210,.52),('card-cupid','丘比特来信',237,.48),('card-bonbon','巧克力藏了颗心',217,.465)),
 'star':(('twins','双星精灵捉迷藏',253,.525),('stardust','魔杖点亮星座',228,.61),('card-moon','月牙摇篮曲',239,.56),('card-comet','接住小流星',210,.535)),
 'crimson':(('cup','举杯庆祝',236,.48),('cheer','跟我打节拍',221,.46),('card-crown','小皇冠歪啦',219,.595),('card-tiger','白虎蹭蹭',247,.54)),
 'firecracker':(('lantern','提灯赏花',223,.50),('koi','锦鲤跃龙门',255,.53),('card-lion','醒狮眨眨眼',236,.49),('card-lucky','红包里有好运',215,.52))}
PICK={k:z for v in STORY.values() for k,_,_,z in v}
def listing(s):
    return {k:(title,n,pose,pose,'action') for k,title,n,_ in STORY[s] for pose in ['ledge' if k.startswith('card-') else 'stand']}
def wink(d,x,y,z,smile=False):
    for j in (-1,1):
        if smile:path(d,[(x+(j*4-2)*z,y),(x+4*j*z,y-2*z),(x+(j*4+2)*z,y)],K,max(1,round(1.6*z)))
        else:oval(d,x+4*j*z,y,1.25*z,2*z,K)
        oval(d,x+6*j*z,y+2*z,1.5*z,z,PN)
    path(d,[(x-2*z,y+z),(x,y+3*z),(x+2*z,y+z)],K)
def gem(p,x,y,r,c):
    p.fill(c,[(x-r,y),(x,y-r*1.23),(x+r,y),(x,y+r*1.23)],K,1.5)
    p.line(W,1.4,(x-r*.62,y),(x,y-r*.7))
def wing(p,side,t,gold=False):
    q=p.local(9*side,-3,side*(.43*sin(t*tau*6)-.14))
    q.fill(G if gold else W,[(side*x,y) for x,y in [(0,0),(8,-3),(15,-10),(16,-4),(14,1),(11,2),(13,3),(11,6),(7,6),(7,8),(2,8),(-2,4)]],K,1.7)
    q.line(OR if gold else '#c3a5ef',2,(side*2,5),(7*side,3),(11*side,0))
def companion(d,x,y,z,t,kind='dark',smile=False):
    if z<.13:return
    p=Pen(d,x,y,sin(t*12)*.08,z)
    dark=kind=='dark';tiger=kind=='tiger'
    coat,body,accent=(('#433286','#7360ad',R) if dark else (W,'#e7c8f3',G))
    a=sin(t*tau*5)
    tail=[(8,5),(14,6),(19,2+a*4),(20,-4+a*4),(17,-6+a*4)]
    p.line(K,5,*tail);p.line(coat,3,*tail)
    if not tiger:
        for j in (-1,1):wing(p.local(0,3,0,.8),j,t)
    p.disc(0,5,9,9,body,K,2);p.disc(0,7,6,5,coat)
    for j in (-1,1):
        p.disc(j*6,10+j*2*a,3.6,3.2,coat,K,1.6)
        if tiger:p.disc(j*9,-10,5,5,G,K,2);p.disc(j*9,-10,3,3,PN)
        else:p.fill(coat,[(j*12,-3),(j*12,-15),(j*3,-9)],K,2);p.line(accent,2,(j*9,-10),(j*8,-7))
    p.disc(0,-2,13,10,coat,K,1.8)
    if tiger:
        for j in (-1,1):
            p.line('#653557',2,(j*11,-4),(j*8,-3))
            p.line('#653557',2,(j*11,-1),(j*9,0))
        for y0 in (-10,-8,-6):p.line(D,1,(-3,y0),(3,y0))
        p.line(D,1,(0,-10),(0,-6))
    else:gem(p,0,-9,3,accent)
    for j in (-1,1):
        c=Y if dark else K
        if smile:p.line(c,1.5,(j*5-2,-1),(j*5,-3),(j*5+2,-1))
        else:p.disc(j*5,-2,1.5,2.4,c)
        p.line(PN,1.6,(7*j,1),(9*j,1))
    p.line(PN if dark else K,1.6,(-3,1),(-2,2),(0,1),(2,2),(3,1))
    p.disc(0,7,2,2,G,D)
def note(d,x,y,z,t,openby,flap):
    p=Pen(d,x,y,.1*sin(t*25),z)
    if flap:
        for j in (-1,1):wing(p.local(0,0,0,flap),j,t)
    p.fill(W,[(-14,-9),(0,-9-11*openby),(14,-9),(14,9),(-14,9)],K,2)
    p.fill(PN,[(-13,-8),(0,-7-10*openby),(13,-8),(0,4)])
    if openby>.13:
        q=p.local(0,-12*openby)
        q.fill(W,[(-10,-6),(10,-6),(10,5),(-10,5)],DR)
        q.line(PN,2,(-6,-2),(2,-2));q.line(R,1,(-6,1),(6,1))
    p.fill(L,[(-14,-8),(0,1),(14,-8),(14,9),(-14,9)],K,1.4)
    p.line(PN,1.6,(-12,7),(-4,0),(0,2),(4,0),(12,7))
    heart(d,x,y+1,5*z,DR);heart(d,x,y,3.4*z,R)
def flower(p,r,style=0):
    if r<.05:return
    for n,col,size in [(5,'#b20b40',.61),(5,R,.5),(4,'#ff6fa1',.37)]:
        for j in range(n):
            a=j*tau/n+size*8
            p.disc(cos(a)*size*r,sin(a)*size*r,r*size*.84,r*size*.84,col,K if size>.55 else col)
    if style:p.disc(0,0,r*.3,r*.3,G)
    else:p.line(DR,2,(-r*.5,0),(0,r*.46),(r*.43,0),(0,-r*.29),(-r*.24,0))
def rain(d,colors,t,x=80,y=10,fall=116):
    for j in range(23):
        f=(t-(j*13%47)/47*.36)/.64
        if 0<f<1:
            c=colors[j%len(colors)];s=(-1)**j;u=x+s*(44+j*17%23+6*sin(j+f*9))
            v=y+fall*f+(7*j%15);a=sin(pi*f)**.64
            if j%3==1:star(d,u,v,5*a,c)
            else:
                r=a*3.4;path(d,[(u+r*cos(j+f*8),v-r*sin(j+f*8)),(u-r*cos(j+f*8),v+r*sin(j+f*8))],c,2)
def fanout(d,x,y,t,col,hearts=False):
    if not 0<t<1:return
    for j in range(9):
        a=(j/9)*tau+t*.35;v=(1-(1-t)**3)*(15+8*(j%2))
        px=x+cos(a)*v;py=y+sin(a)*v+5*t*t
        if not (5<px<154 and 5<py<154):continue
        (heart if hearts and j%2 else star)(d,px,py,(2.4+1.4*(j%3))*sin(t*pi),col[j%len(col)])
def stage(s,k,t):
    card=k.startswith('card-');m=cards.cast(s)
    a=H(t,.014,.218,.798,.984);w=H(t,.08,.235,.733,.91);u=t*tau;lift=P(t,.305,.37)
    swing=sin(u*2.5)*a;dx=1.7*swing;dy=1.3*sin(u*3)*a+P(t,.1,.13)*1.2
    both=k in ('letter','card-bonbon','card-tiger','cup','card-lion','card-lucky','card-moon','card-comet')
    armsUp=k in ('twins','koi','cheer')
    facing='right' if .123<t<.33 else 'glee' if .519<t<.703 else 'wink' if .722<t<.819 else 'open'
    if k=='card-moon' and .422<t<.692:facing='closed'
    if k in ('letter','card-lucky','card-bonbon','card-lion','card-crown','koi') and .372<t<.448:facing='surprise'
    if k in ('letter','card-crown','card-cupid','card-comet') and .45<t<.556:facing='right' if k!='card-comet' else 'closed'
    if k=='twins':facing='left' if .24<t<.433 else 'right' if .435<t<.62 else facing
    if k=='cheer':facing='laugh' if .28<t<.67 else facing
    if k=='card-tiger' and .434<t<.65:facing='bashful'
    if k=='cup':dy+=2*P(t,.189,.14)-1.2*lift
    if k in ('cheer','card-lion'):dy+=1.1*sin(u*5)*a
    targets=[];limbs=[];phase=tau*t*2
    for j in (0,1):
        sign=2*j-1
        if both:goal=(82+sign*12+dx*.47,104+dy-8*lift-(4 if k=='cup' else 0))
        elif armsUp:goal=(82+sign*(32+3*sin(3*u)),85+6*sin(3*u+pi*j)-4*lift)
        else:goal=(112+2*swing,86+dy-4*lift) if j else (71+dx,99-8*lift)
        if k=='card-lion':goal=(82+sign*17,108+dy-5*lift)
        if k=='cheer':goal=(82+sign*(30-6*cos(u*5)),82+8*cos(u*5+j*pi))
        if k=='lantern' and j:goal=(112+2*swing,78+1.5*sin(u*2))
        if k=='card-crown':goal=(82+sign*25,75+2*sin(u*4))
        b=a if j or both or armsUp or k=='card-crown' else a*.78
        point=shift(mix((82+sign*23,111),goal,b),sign*6*sin(b*pi),0)
        targets.append((point,.96,'rest',1))
        start=shift(m.palms[j],round(.45*dx),round(.51*dy))
        hand=shift(mix(start,goal,b),sign*4*sin(b*pi),0)
        elbow=mix(m.elbows[j],(82+sign*(19 if both else 23),94+dy if both else 89+dy),b)
        limbs.append((elbow,hand))
    if card:
        im,hands=cards.doll(s).draw(facing,(dx,dy),(.45*dx,.51*dy),0,None,targets,phase,.67,3.7,[1.05*sin(phase-j*.71) for j in range(2)],seated=(phase,3.45*a*sin(u*3)))
    else:
        feet=[(0,0),(0,0)]
        if k=='cheer':feet=[(0,-4*max(0,sin(u*5+pi*j))*a) for j in range(2)]
        im,hands=m.assemble(dx,dy,.45*dx,0,.51*dy,feet,[(0,0)]*2,facing,phase,.86*a,2*a,[.87*swing]*2,limbs if a>.008 else None)
    return im,hands,dx,dy
def love(k,d,hands,t,z,m,v):
    (x,y),(u,w)=hands
    if k=='letter':
        a=H(t,.30,.41,.515,.616);fly=H(t,.42,.62,.698,.841)
        xx=m+51*fly;yy=v-1-58*fly**2.85
        note(d,xx,yy,z,t,a,fly)
        for j in range(3):
            q=(t-.367-.067*j)/.325
            if 0<q<1:heart(d,78+(-1 if j!=1 else 1)*(21+36*q),v-9-66*q,7*sin(pi*q),[R,PN,G][j])
        fanout(d,xx,yy,(t-.566)/.24,(PN,R,G),True)
        if z>.53 and fly<.17:
            for xy in hands:arms.grip(d,*xy)
    elif k=='rose':
        b=H(t,.171,.377,.76,.872)
        p=Pen(d,u,w,.18*sin(14*t)+.22,z)
        p.line(K,5,(0,7),(0,-11),(6,-23));p.line(JADE,3,(0,7),(0,-11),(6,-23))
        for s in (-1,1):
            q=p.local(0,-9+s*2,.45*s,b);q.fill(M,[(0,0),(8*s,-11),(14*s,-12),(11*s,-3)],K,1.4)
            q.line(JADE,2,(s,-1),(9*s,-7))
        flower(p.local(7,-24,.37*sin(t*13)),(3+10*b))
        if z>.55:arms.grip(d,u,w)
        rain(d,(PN,R,'#ffe2a7'),(t-.32)/.63)
    elif k=='card-cupid':
        a=E(t,.18,.47);b=E(t,.615,.842)
        xx=134*(1-a)+(u+10)*a+16*b;yy=27+62*a-55*b-11*sin(pi*b)
        note(d,xx,yy,z*(1-b),t,H(t,.37,.45,.55,.615),.92)
        for j in range(5):
            q=(t-.415-.064*j)/.315
            if 0<q<1:heart(d,u+8+16*sin(q*3+j*.88),w-8-54*q,5.7*sin(pi*q),[DR,R,PN,G,W][j])
        fanout(d,133,34,(t-.746)/.193,(L,PN,G),True)
    else:
        p=Pen(d,m,v,0,z)
        for j in (-1,1):
            p.fill(PN,[(13*j,0),(23*j,-7),(26*j,-2),(23*j,1),(26*j,6),(13*j,4)],K,1.6)
        p.fill('#681435',[(-15,-9),(14,-9),(14,9),(-15,9)],K,2)
        p.fill('#a34051',[(-13,-7),(12,-7),(12,4),(-13,4)])
        p.line('#eb9884',2,(-11,-6),(10,-6));p.line('#5e2334',2,(-5,-6),(-5,5));p.line('#5e2334',2,(5,-6),(5,5))
        p.fill(R,[(-14,0),(14,0),(14,10),(-14,10)],K)
        heart(d,m,v+4*z,4*z,Y)
        if z>.6:
            for xy in hands:arms.grip(d,*xy)
        a=H(t,.315,.44,.68,.8)
        for sign in (-1,1):
            u1=E(t,.33,.72)
            heart(d,m+sign*46*a,v-11-55*u1,(7+sin(u1*12))*a,PN if sign<0 else R)
        fanout(d,m,v,(t-.36)/.3,(PN,Y,W),True)
def magic(k,d,hands,t,z,m,v):
    (x,y),(u,w)=hands
    if k=='twins':
        for j,sign in enumerate((-1,1)):
            q=H(t,.19+.06*j,.39+.04*j,.636,.82)
            xx,yy=hands[j];a=(t*6+j/2)*tau
            cx=xx+sign*(8+10*q+3*sin(a));cy=max(19,yy-14-43*q+5*sin(a*.53))
            companion(d,cx,cy,z*.84,t+.06*j,'light' if j else 'dark',.5<t<.62)
            for r in range(3):star(d,cx+sign*(6-6*r),cy+14+r*6,(3+cos(a+r))*z,[V,S,G][r])
        fanout(d,34,42,(t-.31)/.268,(V,G,W));fanout(d,128,36,(t-.44)/.28,(PN,G,W))
    elif k=='stardust':
        a=.24+.43*sin(t*13)
        p=Pen(d,u,w,a,z)
        p.line(K,6,(0,7),(0,-18));p.line(G,3,(0,7),(0,-18));p.line(W,1,(0,4),(0,-17))
        for j in (-1,1):wing(p.local(0,-18,0,.66),j,t)
        p.medal(0,-20,12,G,K,t*4);p.medal(0,-20,6,R,DR,t*4)
        if z>.42:arms.grip(d,u,w)
        pts=[(117,49),(130,13),(143,49),(111,26),(149,26),(117,49)]
        for j,(aa,bb) in enumerate(zip(pts,pts[1:])):
            f=E(t,.21+j*.073,.29+j*.073)
            if f and t<.835:
                c=mix(aa,bb,f);path(d,[aa,c],W,2);star(d,*c,(3+sin(27*t+.4*j))*H(t,.21,.27,.74,.835),G)
        fanout(d,128,33,(t-.612)/.261,(S,R,Y))
        rain(d,(V,G,S),(t-.441)/.465)
    elif k=='card-moon':
        r=.96+.05*sin(t*23)
        p=Pen(d,m,v-1,-.17*cos(t*14),r*z)
        p.fill(G,[(-16,-9),(-12,2),(-6,6),(3,6),(11,2),(16,-7),(15,4),(10,11),(1,15),(-7,13),(-14,7)],K,2)
        p.line(Y,2,(-13,1),(-8,8),(-1,10),(6,8))
        companion(d,m+1,v-6,.72*z,t,'dark',.38<t<.73)
        for i in range(6):
            a=t*10+i*1.5;star(d,80+(-1)**i*(44+10*cos(a)),40+11*(i%3)+9*sin(a),z*(2+2*sin(a+.35)),[G,V,S][i%3])
        if z>.58:
            for xy in hands:arms.grip(d,*xy)
    else:
        a=E(t,.16,.45);h=H(t,.66,.84,.86,.915)
        cx=137*(1-a**2.6)+m*(a**2.6)-52*h;cy=22*(1-a)+(v-5)*a-60*h**2.75
        for j in range(3):
            q=(t-.012*j)
            r=E(q,.16,.45);b=H(q,.66,.84,.86,.915)
            px=137*(1-r**2.6)+m*(r**2.6)-52*b;py=22*(1-r)+(v-5)*r-60*b**2.75
            if t<.42 or .686<t<.843:path(d,[(cx,cy),(min(152,px+4*j),max(8,py-5*j))],[R,PN,Y][j],4)
        p=Pen(d,cx,cy,.45*cos(18*t),z*(1-E(t,.79,.85)))
        p.medal(0,0,16,G,K);p.medal(0,0,12,Y,G)
        wink(d,cx,cy,z*(1-E(t,.79,.852)),.44<t<.59)
        if .437<t<.67:
            for xy in hands:arms.grip(d,*xy)
        fanout(d,m,v,(t-.43)/.28,(G,W,S))
def win(k,d,hands,t,z,m,v):
    (x,y),(u,w)=hands
    if k=='cup':
        p=Pen(d,m,v-3,.055*cos(t*21),z)
        for j in (-1,1):
            arc=[(9*j,-7),(18*j,-7),(17*j,-2),(13*j,3),(7*j,4)]
            p.line(K,5,*arc);p.line(G,3,*arc)
        p.fill(G,[(-12,-11),(12,-11),(10,-1),(4,6),(2,6),(2,11),(9,13),(9,16),(-9,16),(-9,13),(-2,11),(-2,6),(-4,6),(-10,0)],K,2)
        p.line(Y,3,(-8,-7),(-7,-2),(-5,1));p.line(OR,3,(8,-6),(6,0));p.line(W,2,(-11,-9),(11,-9))
        p.medal(0,-3,5,R,DR);p.line(D,2,(-8,14),(8,14))
        if z>.48:
            for xy in hands:arms.grip(d,*xy)
        rain(d,(Y,G,W,R,S),(t-.202)/.693)
        for j in (-1,1):fanout(d,80+j*49,39,(t-.344-.051*j)/.31,(G,Y,R))
    elif k=='cheer':
        for j,(x,y) in enumerate(hands):
            a=(j*2-1)*(.5+.4*cos(t*tau*5+j*pi))
            p=Pen(d,x,y,a,z);c=R if j else S
            p.line(K,7,(0,4),(0,-22));p.line(D,5,(0,4),(0,-20))
            p.line(c,5,(0,-7),(0,-22));p.line(W,1.7,(-1,-7),(-1,-21))
            p.line(G,2,(-2,-6),(2,-6))
            if z>.5:arms.grip(d,x,y)
            for r in range(4):
                b=t*24+r*1.3
                star(d,80+(2*j-1)*(56+6*cos(b)),34+9*r+8*sin(b),z*(3.4+sin(b)),c if r%2 else G)
        rain(d,(Y,G,R,S),(t-.195)/.682)
    elif k=='card-crown':
        r=H(t,.18,.357,.668,.847);slip=P(t,.451,.236)
        cx=119-40*r-20*slip;cy=78-59*r+8*slip+1.8*sin(20*t)
        p=Pen(d,cx,cy,.42-.44*r-.43*slip,z)
        p.fill(G,[(-14,-8),(-7,-3),(0,-12),(7,-3),(14,-8),(11,7),(-11,7)],K,2)
        p.line('#ba7024',3,(-11,4),(11,4));p.line(W,1,(-9,3),(9,3));gem(p,0,0,4,R)
        for j in (-1,1):p.disc(13*j,-8,2,2,Y,K)
        if .29<t<.755:
            for j in (-1,1):star(d,cx+j*19,cy+3*sin(24*t+j),4+2*sin(18*t+j),G)
        fanout(d,112,34,(t-.56)/.23,(G,W,R))
    else:
        a=E(t,.17,.398);q=E(t,.689,.857);r=1-a+q
        xx=m+48*r+(1-r)*sin(t*19)*3;yy=v-3-15*sin(r*pi)-3*P(t,.432,.14)+3*r
        companion(d,xx,yy,z*1.14,t,'tiger',.412<t<.673)
        if r<.2:
            for xy in hands:arms.grip(d,*xy)
        for j in range(3):
            f=(t-.439-j*.064)/.26
            if 0<f<1:heart(d,110+17*f+6*sin(j+f*4),81-47*f,5.4*sin(pi*f),[R,G,PN][j])
def festival(k,d,hands,t,z,m,v):
    (x,y),(u,w)=hands
    if k=='lantern':
        p=Pen(d,u,w,.17*cos(t*16),z)
        p.line(K,5,(-7,0),(21,0));p.line('#bd6829',2,(-7,0),(21,0))
        q=p.local(18,1,.26*sin(t*16));q.line(K,2,(0,0),(0,7))
        q.disc(0,16,14,12,RED,K,2);q.disc(0,16,9,11,OR,DR,1.4);q.disc(0,16,4,11,G,RED)
        for yy in (5,27):q.fill(G,[(-6,yy-2),(6,yy-2),(6,yy+2),(-6,yy+2)],K,1.6)
        q.line(RED,3,(0,29),(sin(19*t)*3,39));q.disc(0,31,2,2,G)
        q.line(Y,2,(-9,12),(-10,15))
        if z>.6:arms.grip(d,u,w)
        rain(d,(RED,PN,G),(t-.147)/.726)
        for j in range(3):
            a=(t-.184-.166*j)/.254
            if 0<a<1:flower(Pen(d,[26,124,35][j],43+18*sin(j*4),a*2),9*sin(a*pi),1)
    elif k=='koi':
        for j in range(2):
            r=(t-.14-.27*j)/.434
            if not 0<r<1:continue
            side=1-2*j
            for b in range(6):
                f=max(0,r-.024*(b+2));xx=80+side*(r*2-1)*49
                px=80+side*(2*f-1)*49;py=95+34*sin(t*pi)-31*sin(f*pi)
                star(d,px,py+7*sin(6*f+b),max(0,4-b*.46)*sin(r*pi),M if b%2 else S)
            xx=80+side*(2*r-1)*49;yy=100+30*sin(t*pi)-38*sin(pi*r)
            p=Pen(d,xx,yy,(-.9+1.8*r)*side+(pi if j else 0),sin(pi*r)**.45)
            a=sin(t*45)*6;c=RED if j else OR
            p.fill(c,[(-9,1),(-19,-7+a),(-16,a),(-19,8+a)],K,1.5)
            p.disc(0,0,13,8,W,K,2);p.disc(1,-2,5,4,c);p.disc(-7,1,3,4,c)
            p.fill(G,[(-1,2),(-7,7),(-4,10),(3,6)],K);p.disc(8,-1,1.8,2,K)
            p.line(G,1,(10,3),(15,4),(16,1))
            fanout(d,80+side*48,104,(r-.68)/.319,(M,S,W))
        for j in (-1,1):
            q=H(t,.144,.29,.718,.879)
            if q>.1:
                p=Pen(d,80+j*52,113+3*sin(20*t+j),j*.25,q)
                p.line(BL,5,(-16,0),(-11,-5),(-4,-6),(2,-3),(8,-2),(14,-6))
                p.line(S,3,(-16,0),(-11,-5),(-4,-6),(2,-3),(8,-2),(14,-6))
    elif k=='card-lion':
        a=sin(27*t);smile=P(t,.42,.13)+P(t,.64,.09)
        p=Pen(d,m,v+2*a-7*z,.095*a,z*.93)
        p.disc(0,0,19,14,RED,K,2);p.disc(0,-10,8,8,G,K,2)
        p.disc(0,-12,4,4,M,D,1.5)
        for j in (-1,1):
            p.disc(16*j,-9,5,4,G,K,1.5)
            p.disc(9*j,-4,8,8,W,K,1.6)
            if smile>.38 and j==1:p.line(K,2,(5,-4),(10,-6),(13,-4))
            else:
                p.disc(j*9+a,-4,5,5,G,K);p.disc(j*9+a,-4,3,3,K);p.disc(j*9+a-1,-5,1,1,W)
            p.line(RED,3,(3*j,-12),(9*j,-14),(15*j,-12))
        p.disc(0,6,13,6+2*a,K);p.disc(0,8,6,3,R);p.disc(0,2,6,3,OR,K)
        p.line(G,2,(-10,7),(-4,10),(4,10),(10,7))
        for j in range(-2,3):p.line(W,2,(j*4,11),(j*4+a,16-abs(j)))
        if z>.56:
            for xy in hands:arms.grip(d,*xy)
        rain(d,(G,Y,R),(t-.183)/.693)
    else:
        p=Pen(d,m,v,-.083*sin(18*t),z)
        a=H(t,.284,.43,.714,.818)
        p.fill(RED,[(-11,-14),(0,-14-7*a),(11,-14),(11,14),(-11,14)],K,2)
        p.line(G,2,(-10,-12),(0,-6-10*a),(10,-12))
        p.disc(0,2,7,7,G,DR,1.6);p.fill(RED,[(-3,-1),(3,-1),(3,5),(-3,5)])
        if z>.6:
            for xy in hands:arms.grip(d,*xy)
        for j in range(8):
            f=(t-.323-j*.031)/.308
            if 0<f<1:
                xx=m+(-1)**j*(17+41*f);yy=v-8-(52+3*(j%4))*sin(pi*f)+16*f
                q=Pen(d,xx,yy,0,sin(pi*f)**.46)
                b=1+5*abs(cos(t*36+j))
                q.disc(0,0,b,6,G,'#a9521b',1.5);q.disc(0,0,b*.5,3,OR);q.disc(-b*.45,-3,1,1,Y)
        fanout(d,117,48,(t-.611)/.249,(G,Y,R))
RENDER={'heartseeker':love,'star':magic,'crimson':win,'firecracker':festival}
def scene(s,k,i):
    _,n,pose,_,_=listing(s)[k]
    if i==0 or i==n-1:return cards.frame(s,'ledge',0) if pose=='ledge' else cards.cast(s).neutral
    t=i/(n-1);im,hands,dx,dy=stage(s,k,t)
    z=H(t,.102,.234,.758,.905)
    if z>.085:
        m,v=mix(*hands,.5)
        RENDER[s](k,ImageDraw.Draw(im),hands,t,z,m,v)
    return cards.clean_card(cards.fit(im))
def frames(s,k):
    for i in range(listing(s)[k][1]):yield scene(s,k,i)
