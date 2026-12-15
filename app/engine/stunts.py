"""Stage props and parabolic movement for pocket-sized pixel performances."""
from math import sin,cos,pi,tau
from PIL import Image,ImageDraw
from standfun import q,path,oval,poly,rect,G,W,K,A,R,PN,BL,LI,Y,GR,TE,MG,OR,NV
from standing import star,bean,heart,ease as E,span as H,pulse as P,put,blank
from cards import cast,fit
import arms,acrobat
ROWS=[('fishbones','鱼骨头星星炮',188,.378),('chomp','小鲨鱼吃糖',184,.54),
      ('orb','喵喵弹蹦蹦',200,.406),('skyhop','追逃小星星',285,.384),('spring','弹簧鞋急刹',241,.45),
      ('vault','飞越发条猴',271,.285)]
PICK={k:p for k,_,n,p in ROWS}
def listing(skin):
    special={'fishbones':'鱼骨头雪球炮','chomp':'小鲨鱼吃薄荷','orb':'蹦跳小彩球','skyhop':'追逐冰晶星','vault':'企鹅快车来了'}
    return {k:(special.get(k,l) if skin=='elf' else l,n,'stand','stand','action') for k,l,n,_ in ROWS}
def pinch(im,j,xy,isElf):
    x,y=xy
    if not isElf:arms.grip(ImageDraw.Draw(im),x,y);return
    from elfhands import grip
    grip(im,j,xy)
def actor(s,t,face,targets,amount,dx=0,dy=0,hip=0,spread=0,bob=0):
    rig=cast(s);arms2=[]
    for j,(x,y) in enumerate(targets):
        end=(x+2,y)
        el=(82+(2*j-1)*(16+max(0,abs(x-81)-16)*.65),96+(y-97)*.42)
        arms2.append((arms.mix(rig.elbows[j],el,amount),arms.mix(rig.palms[j],end,amount)))
    phase=tau*t*2
    return rig.assemble(dx,dy,hip,bob,bob,[(0,0)]*2,[(0,0)]*2,face,phase,H(t,.01,.16,.88,.994),spread,[-.8*dx]*2,arms2 if amount>.01 else None)

def shark(x,y,z,jaw=0,elf=False,happy=False,mirror=False):
    im=blank();d=ImageDraw.Draw(im)
    def at(a,b):return q(x+(-a if mirror else a)*z,y+b*z)
    def shape(c,pts):poly(d,[at(i,j) for i,j in pts],c)
    def stroke(c,w,pts):path(d,[at(i,j) for i,j in pts],c,max(1,round(w*z)))
    def box(c,a,b,w,h):rect(d,*at(a,b),w*z,h*z,c)
    ice,blue,deep,belly=('#ff8c85','#ed164c','#911e4a','#fff6e9') if elf else ('#4ccaff','#4263bb','#302657','#d3dcff')
    accent='#37da94' if elf else '#ff42a1'
    # A toothy puppet, with hinged jaw, button eye and the stitched X.
    shape(K,[(-26,-7),(-36,-13),(-33,-1),(-37,11),(-25,7),(-14,9),(-14,-7)])
    shape(deep,[(-26,-5),(-33,-9),(-30,-1),(-33,8),(-24,4)])
    shape(K,[(-6,-9),(0,-22),(4,-22),(14,-10)])
    shape(accent,[(-3,-9),(2,-20),(11,-10)])
    shape(K,[(-29,-7),(-13,-9),(-7,-12),(18,-12),(29,-9),(35,-3),(36,3),(31,9),(18,12),(-10,11),(-29,8)])
    shape(deep,[(-27,-6),(-6,-6),(-6,9),(-27,6)])
    shape(blue,[(-11,-7),(-5,-10),(18,-10),(27,-7),(33,-2),(32,4),(23,9),(-10,9)])
    stroke(ice,2,[(-4,-8),(17,-8),(26,-5)])
    box(K,-11,0,3,10);box(accent,-11,0,1,8)
    for a in (-1,1):stroke(accent,2,[(-22,-2-3*a),(-16,-2+3*a)])
    shape(K,[(4,1),(34,-2),(36,3),(33,9+jaw),(17,12+jaw),(8,8+jaw)])
    shape('#89235a',[(10,3),(33,0),(32,7+jaw),(17,10+jaw)])
    for a in range(11,33,6):
        b=2-(a-7)//9
        shape(W,[(a,b),(a+4,b),(a+2,b+4)])
    shape(belly,[(9,6+jaw),(17,8+jaw),(33,5+jaw),(31,8+jaw),(17,10+jaw)])
    for a in (16,22,28):
        shape(W,[(a,8+jaw),(a+4,7+jaw),(a+2,4+jaw)])
    shape(K,[(5,-7),(19,-5),(15,0),(8,-1)])
    if not happy:
        shape('#ffbe25',[(8,-5),(16,-4),(14,-2),(10,-2)])
        box('#ff3a38',12,-3,1,1)
    else:stroke(Y,2,[(9,-3),(12,-5),(15,-3)])
    box(K,28,-3,1,1)
    for a in (0,3):stroke(deep,2,[(a,-4),(a-2,2)])
    shape(K,[(-6,4),(4,5),(-4,16),(-8,15)])
    shape(accent,[(-5,6),(1,6),(-5,13)])
    return im
def burst(d,x,y,u,elf=False,size=1):
    if not 0<u<1:return
    for j in range(10):
        a=tau*j/10+.5*u
        r=(9+(j%2)*6)*E(u,0,.8)*size
        star(d,x+r*cos(a),y+1.18*r*sin(a)+u*u*6,round((4 if j%2 else 2.7)*sin(pi*u)),[W,G,'#70ffec' if elf else R,A][j%4])
    star(d,x,y,round(7*P(u,0,.53)),W)
def candy(d,x,y,r,elf=False):
    oval(d,x,y,r,r,W,K,2)
    for j in range(4):
        ang=j*pi*.5
        poly(d,[(x,y),(x+(r-2)*cos(ang),y+(r-2)*sin(ang)),(x+(r-2)*cos(ang+.84),y+(r-2)*sin(ang+.84))],('#e5114f' if j%2 or not elf else GR))
def volley(d,x,y,u,elf):
    if not 0<u<1:return
    f=E(u,0,.68);z=1-E(u,.55,.69)
    tx=x+(140-x)*f+6*sin(pi*f);ty=y-51*f
    for j in range(4):
        h=max(0,f-.048*(j+1))
        if not h or not z:continue
        oval(d,x+(140-x)*h+6*sin(pi*h),y-51*h,3*z-j*.57,3*z-j*.57, (W,A,R,G)[j])
    if z>.15:
        oval(d,tx,ty,7*z,7*z,'#d7f7ff' if elf else NV,K,1)
        oval(d,tx-1,ty-1,5*z,5*z,W if elf else '#6440bc')
        star(d,tx,ty,4*z,A if elf else G)
    burst(d,140,y-51,(u-.52)/.48,elf,.87)

def fish_pose(k,t):
    a=H(t,.008,.129,.868,.985)
    g=H(t,.05,.2,.8,.94)
    kick=sum(P(t,v,.11) for v in (.257,.449,.64))
    lift=H(t,.12,.242,.742,.856)
    y=104-.8*lift+1.6*sin(t*tau*3)*g
    x=82+12*g+2*lift
    if k=='chomp':
        x+=1.8*lift
        y+=2.8*sin(tau*t*3)*g
        kick=P(t,.406,.19)+.6*P(t,.587,.1)
    x-=kick*4;y-=1.5*kick
    return x,y,g,a,kick,lift

def fish_lip(k,i):
    x,y,g,*_=fish_pose(k,i/next(n-1 for key,_,n,_ in ROWS if key==k))
    return x+34*g,y+4*g

def fish(s,k,t):
    from showtime import actor as cradle, hold
    snowy=s=='elf';chomp=k=='chomp'
    x,y,g,a,kick,lift=fish_pose(k,t)
    face='open' if a<.55 else 'glee' if t>.735 else 'wink' if not chomp else 'right' if t<.51 else 'laugh'
    dx=-3*kick-2.2*lift;dy=1.3*a-2*kick
    left=(x-24*g,y+5*g)
    right=(x+18*g,y-13.7*g)
    im,grips,near=cradle(t*184,(dx,dy),(-1.3*kick,0),.6*dy,[(0,0)]*2,
                           (left,right),a,face,H(t,.01,.16,.88,.994),2*kick,
                           [-.8*dx]*2,snow=snowy,over=E(g,.2,.8),look=s if s not in ('classic','elf') else None)
    if g>.07:
        jaw=5*H(t,.22,.396,.47,.54) if chomp else 2.3*kick
        put(im,shark(x,y,g,jaw,snowy,t>.52 and chomp))
        hold(im,grips,near,g,over=True,snow=snowy)
    d=ImageDraw.Draw(im)
    if chomp:
        f=E(t,.235,.513)
        if .18<t<.513:
            r=7*H(t,.18,.247,.443,.511)
            if r>2:candy(d,145+(x+25-145)*f,66+(y-61)*f-19*sin(pi*f),r,snowy)
        for j in range(3):
            u=(t-.51-j*.053)/.236
            if 0<u<1:heart(d,138+7*sin(pi*u+j),87-u*46,6*sin(pi*u),[R,G,A][j])
    else:
        for i in (47,83,119):volley(d,*fish_lip(k,i),(t*187-i)/32,snowy)
    return im
def orb(s,t):
    snowy=s=='elf';g=H(t,.04,.2,.76,.93)
    u=3*min(1,max(0,(t-.19)/.58));f=u%1
    w=cos(pi*u);up=4*f*(1-f)
    x=81-36*w;y=94-14*up+5*(1-g)
    face='open' if g<.4 else 'glee' if t>.73 else 'left' if w>0 else 'right'
    im,palms=actor(s,t,face,[(45,103+5*up),(117,103+5*up)],g,-2*g*w,-1.3*up,0,g*1.5)
    d=ImageDraw.Draw(im);r=11*g
    if r>1:
        for j in (-1,1):
            poly(d,[(x+j*3*g,y-r*.6),(x+j*9*g,y-r*1.35),(x+j*10*g,y-r*.23)],K)
        oval(d,x,y,r,r,'#bc0b3d' if snowy else NV,K,2)
        oval(d,x-1,y-1,r*.79,r*.79,RED if snowy else '#5948a9')
        for j in (-1,1):
            oval(d,x+4*j*g,y,1*g,2*g,W)
            rect(d,x+6*j*g,y+3*g,1,.7,R)
        if g>.75:
            path(d,[(x-2,y+2),(x,y+4),(x+2,y+2)],W,1)
            rect(d,x-4,y-6,2,1,PN if snowy else LI)
            star(d,x+6,y-10,2+sin(t*tau*11)*1.3,G)
    for i in range(4):
        u=(t-.182-i*.194)/.135
        if 0<u<1:
            for j in (-1,1):star(d,81+(-1 if i%2==0 else 1)*(36+u*j*16),95+5*u,4*sin(pi*u),G)
    return im
RED='#ed1747'
PATHS=acrobat.PATHS
def hops(s,k,t):
    f={'skyhop':acrobat.chase,'spring':acrobat.springs,'vault':acrobat.rollers}[k]
    return f(s,round(t*(acrobat.LENGTH[k]-1)))
def frames_for(s,k):
    n=listing(s)[k][1]
    for i in range(n):
        if not i or i==n-1:yield cast(s).render('stand',0);continue
        t=i/(n-1)
        im=fish(s,k,t) if k in ('fishbones','chomp') else orb(s,t) if k=='orb' else hops(s,k,t)
        yield fit(im)
