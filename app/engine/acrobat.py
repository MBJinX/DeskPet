"""Acting beats for the leaping sequences. All jumps have hand-keyed windup,
different left and right leg shapes, overlap in the braids and a landing pose.
"""
from math import sin,cos,pi,tau
from PIL import Image,ImageDraw
import arms
from standing import blank,star,heart,put,ease as E,span as H,pulse as P,unroll
from standfun import q,rect,oval,path,poly,K,G,Y,R,PN,W,A,NV,LI,OR,GR,MG,TE,BL
from cards import cast,fit
from playmates import racer,starling
import numpy as np

# Key the body in frames; the horizontal travel is rendered by the host so a
# desktop pet can leave the 160px bounds, then come to rest at the same point.
LENGTH={'skyhop':285,'spring':241,'vault':271}
def route(k,i):
    if k=='skyhop':
        x=0;y=0
        for a,b,end,peak in [(34,71,47,28),(88,139,-48,43),(151,190,0,34)]:
            if i>=b:x=end;continue
            if i>=a:
                f=(i-a)/(b-a)
                x+=(end-x)*(.55*f+.45*E(f));y=-4*f*(1-f)*peak
            break
        return round(x),round(y)
    if k=='spring':
        x=y=0
        for a,b,end,h in [(40,75,-16,21),(90,137,30,50),(142,174,0,26)]:
            if i>=b:x=end;continue
            if i>=a:
                u=(i-a)/(b-a)
                x+=(end-x)*E(u);y=-4*h*u*(1-u)
            break
        return round(x),round(y)
    return 0,0
PATHS={k:[route(k,i) for i in range(n)] for k,n in LENGTH.items() if k!='vault'}

def grip(im,s,j,p):
    if s=='elf':
        from elfhands import grip as palm
        palm(im,j,p)
    else:arms.grip(ImageDraw.Draw(im),*p)
def smoke(d,cx,y0,a,v=1,ice=False):
    if not 0<a<1:return
    for j in (-1,1):
        for b in range(3):
            t=min(1,a*(1+b*.19))
            w=(5-b)*sin(pi*t)*v
            if w<.6:continue
            x=cx+j*(20+(15+b*8)*E(t));y=y0-(5+b*3)*sin(t*pi)-1.7
            oval(d,x,y,w+1,w,'#71cefd' if ice else '#dec3e4')
            oval(d,x-.3,y-1,w,w-.3,W)
        star(d,cx+j*(21+19*a),y0-20*sin(a*pi),4*v*sin(a*pi),G)
def handpose(rig,amount,poses,hip,bob):
    data=[]
    for j,(e,p) in enumerate(poses):
        a,b=arms.shift(rig.elbows[j],hip,bob),arms.shift(rig.palms[j],hip,bob)
        data.append((arms.mix(a,e,amount),arms.mix(b,p,amount)))
    return data
def airborne(s,i,up,lead,weight,face,reach=0,phase=0,avoid=0):
    # Knee leads the toe. One leg folds while the other kicks out,
    # then the supporting foot uncurls before the free heel.
    t=phase
    head=lead*(3.2*up+1.4*weight)
    chest=2.6*weight-.9*up
    flip=sin(pi*t)
    feet=[];hands=[]
    for j in (-1,1):
        front=j*lead>0
        tuck=up**.74
        lift=5*tuck+(4.8+3.0*cos(t*pi) if front else 3.3-2.4*cos(t*pi))*tuck
        feet.append((j*(2.6*weight+up*(8 if front else 5.5)), -lift))
        open_arm=(20*weight+(67 if front else 44)*up)
        fold=(14*weight+(21 if front else 25)*up)
        if avoid:
            open_arm+=(13 if not front else -10)*up
            fold+=22*up
        hands.append((j*(open_arm+reach*(16 if front else -6)),j*fold))
    spread=(up*7+1.7*weight)
    phase=.14*i-.85
    drift=-lead*(9*sin(t*pi+.28)*up+weight)
    return cast(s).assemble(head,4.45*weight-1.2*up,head*.73,chest,chest,feet,hands,face,
        phase,min(1,weight+up+.35),spread,[drift+1.6*flip,drift-1.4*flip])[0]

def rollers(s,i):
    """Duck, clear the racing toy, then turn a second pass into a hug."""
    ice=s=='elf';rig=cast(s)
    if i in (0,270):return rig.render('stand',0)
    zoom=H(i,9,45,125,170);z=1-.266*zoom
    t=min(1,max(0,(i-55)/46));up=4*t*(1-t)
    low=P(i,36,24)+P(i,97,23)
    if 35<=i<119:
        face='closed' if low>.75 else 'surprise' if t<.24 else 'wink' if t<.72 else 'glee' if t<1 else 'left'
        im=airborne(s,i,up,1,low,face,phase=t,avoid=1)
        palms=[]
    else:
        # Follow the toy with eyes first and head second. Elbows open to catch
        # it before both wrists tuck against the sides of the passenger.
        wave=H(i,2,16,29,35)-H(i,116,130,157,179)
        gather=H(i,137,181,220,244);bounce=P(i,171,21);relax=H(i,173,198,218,240)
        face=('right' if i<26 else 'surprise') if 10<i<35 else 'left' if 113<i<151 else 'open' if i<163 else 'surprise' if i<178 else 'squeeze' if i<190 else 'glee' if i<236 else 'wink' if i<252 else 'open'
        dx=2.15*wave;ch=2.1*bounce+relax
        cy=103+3*bounce-7*relax
        armpts=[((64,98+ch),(72,cy+3)),((100,98+ch),(92,cy+3))]
        arms2=handpose(rig,gather,armpts,dx*.65,ch)
        w=wave*(1-E(i,124,137))
        im,palms=rig.assemble(dx,2.6*abs(wave)+3*bounce+1.3*relax,dx*.65,ch,ch,[(0,0)]*2,
           [(-9*w,-12*w),(9*w,10*w)],face,i*.11,H(i,0,25,240,270),3*bounce,[0,0],arms2 if gather>.001 else None)
    im=fit(im,z,source=(80,153),target=(80,153-40*up))
    d=ImageDraw.Draw(im)
    # A folded zigzag of speed stripes trails the wheels.
    if 8<i<241:
        f=E(i,49,109);ret=E(i,128,179)
        x=132-109*f+58*ret
        dx=E(i,14,30)*(-2*sin(i*.19))*(1-E(i,29,51))
        x+=dx
        grasp=E(i,156,182)
        y=151-2*abs(sin(i*.27))*(1-grasp)-29*sin(pi*grasp)
        if i>154:y=y+(cy+16-y)*grasp
        # Wedge the front wheel down and spring the driver out into her hands.
        if 115<=i<=135:
            smoke(d,24,151,(i-115)/20,.82,ice)
        g=H(i,8,27,218,241)
        if 44<i<116 or 132<i<170:
            j=1 if i<120 else -1
            for m,c in enumerate([A,R,G]):
                u=(i*.11+m*.31)%1
                xx=x+j*(17+u*12)
                xx2=xx+j*9*sin(pi*u)
                if 4<min(xx,xx2)<max(xx,xx2)<155:path(d,[(xx,140-m*4),(xx2,140-m*4)],c,2)
        passenger=racer(s,i,grasp>.36)
        a=(.665+.193*grasp)*g*(1-.21*P(i,111,24))
        if a>.04:
            passenger=passenger.resize((round(passenger.width*a),round(passenger.height*a)),0)
            if i>124:passenger=passenger.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            px=round(x-(25 if i<=124 else 35)*a)
            py=round(y-(38 if grasp>.36 else 47)*a)
            put(im,passenger,px,py)
        if grasp>.82 and g>.44:
            for j,p in enumerate(palms):grip(im,s,j,p)
        if 22<=i<46:
            h=5*H(i,21,27,37,46)
            if h>.4:
                path(d,[(133,54-h*3),(132,54)],K,5)
                path(d,[(133,54-h*3),(132,54)],G,3)
                oval(d,132,60,2.5,2.5,G,K)
        for l in range(3):
            v=(i-185-l*8)/38
            if 0<v<1:heart(d,28+l*6 if l%2 else 134-l*4,86-v*41,7*sin(v*pi),R if l!=2 else G)
        if 148<i<169:
            for j in range(6):
                u=(i-148)/21
                star(d,x+21*cos(j*tau/6),y-18+17*sin(j*tau/6),5*sin(pi*u),[G,W,A][j%3])
    smoke(d,80,151,(i-48)/22,.88,ice);smoke(d,80,151,(i-99)/21,1.07,ice)
    return fit(im)

def runner(s,i):
    # Independent cels for the live game. A game chooses the takeoff time.
    if not i or i==59:return cast(s).render('stand',0)
    p=max(0,min(1,(i-7)/40))
    f='closed' if 4<i<9 or 48<i<53 else 'surprise' if i<19 else 'wink' if i<41 else 'glee'
    return fit(airborne(s,i,4*p*(1-p),1,P(i,0,10)+P(i,44,15),f,phase=p,avoid=1))

def chase(s,i):
    """Three leaps and one flying star. The star doubles back twice before
    falling between the cupped palms. The actor's gaze anticipates each pass."""
    if i in (0,284):return cast(s).render('stand',0)
    ice=s=='elf'
    beats=[(34,71,1),(88,139,-1),(151,190,1)]
    up=0;weight=0;lead=1;f=0
    for a,b,j in beats:
        if a-10<=i<=b+8:
            lead=j
            f=max(0,min(1,(i-a)/(b-a)))
            up=4*f*(1-f)
            weight=max(weight,P(i,a-12,16)+P(i,b-4,14))
    # Hand catch. The toe lands, then the shoulders settle one beat later.
    catch=H(i,170,195,238,268);tap=P(i,191,21)
    face=('open' if i<11 else 'right' if i<42 else 'surprise' if i<64 else 'left' if i<92
          else 'wink' if i<118 else 'surprise' if i<133 else 'right' if i<166 else 'open' if i<192
          else 'closed' if i<205 else 'glee' if i<242 else 'wink' if i<264 else 'open')
    if weight>.64 and i<170:face='closed'
    cy=94-6*H(i,203,222,235,256)+3*tap
    if i>169:
        rig=cast(s)
        ch=2.2*weight+2*tap
        pts=[((63,98+ch),(73,cy+4)),((101,98+ch),(92,cy+4))]
        # Pass the actual open-arm positions into the embrace instead of
        # starting the reach again from neutral on the last leap.
        import standing
        arcs=[]
        for j,sg in enumerate((-1,1)):
            a=sg*(20*weight+up*(83 if j else 38))
            b=sg*(14*weight+up*(21 if j else 25))
            c=rig.shoulders[j]
            e=standing.rot(rig.elbows[j],c,a*pi/180)
            palm=standing.rot(standing.rot(rig.palms[j],rig.elbows[j],b*pi/180),c,a*pi/180)
            arcs.append((arms.mix(arms.shift(e,2*up,ch),pts[j][0],catch),arms.mix(arms.shift(palm,2*up,ch),pts[j][1],catch)))
        arms2=arcs
        im,palms=rig.assemble(3*up,3*weight+2*tap-1.7*up,2*up,ch,ch,[(-5*up,-7*up),(5*up,-10*up)],[(0,0)]*2,face,
              .14*i-.85,H(i,0,15,265,284),6*up,[-7*up]*2,arms2 if i<267 else None)
    else:
        im=airborne(s,i,up,lead,weight,face,up,f)
    z=1-.088*H(i,23,38,177,195)
    im=fit(im,z,source=(80,153),target=(80,153-8*up))
    d=ImageDraw.Draw(im)
    if i<194:
        for j in (-1,1):
            radius=(1-up)*H(i,20,31,182,195)
            if radius>.15:
                from standfun import cloud
                cloud(d,80+j*12,148,.7*radius,'#daebff' if ice else '#acf3ff')
    for start,stop,j in beats:
        smoke(d,80,151,(i-stop)/21,.87,ice)
    def coords(i):
        x=unroll(i,[(0,139),(26,135),(52,119),(65,90),(82,24),(103,33),(116,42),(131,112),(143,135),(162,119),(177,107),(195,81),(241,81),(255,133),(269,136)])
        y=unroll(i,[(0,45),(25,62),(53,69),(63,15),(76,26),(89,53),(112,71),(125,15),(144,60),(165,68),(175,87),(195,cy),(242,cy),(268,21)])
        return x,y+2*sin(.18*i)*(1-E(i,175,190))
    x,y=coords(i)
    if 195<=i<=242:y=cy
    size=H(i,4,21,254,269)
    if size>.09:
        for n in range(1,9):
            m=i-n*1.14
            px,py=coords(m)
            if abs(px-x)+abs(py-y)>14:star(d,px,py+sin(n*3)*3,(9-n)*.49*size,[G,'#8afaff',PN,W][n%4])
        starling(d,x,y,i,size,ice,196<i<234)
        if 188<i<245:
            for j,p in enumerate(palms):grip(im,s,j,p)
        for n in range(3):
            w=(i-199-10*n)/40
            if 0<w<1:heart(d,126-92*(n%2)+6*sin(w*tau),86-51*w,sin(pi*w)*7,R if n!=2 else A)
    return fit(im)

def springs(s,i):
    if i in (0,240):return cast(s).render('stand',0)
    ice=s=='elf'
    a=H(i,6,31,172,197)
    t=h=0;lead=1;dip=0
    for start,end,j in [(40,75,-1),(90,137,1),(142,174,-1)]:
        if start<=i<=end:
            t=(i-start)/(end-start);h=4*t*(1-t);lead=j
        dip=max(dip,P(i,start-15,22),P(i,end-6,18))
    wobble=sin(.24*i)*H(i,173,183,204,226)
    face=('open' if i<20 else 'left' if i<39 else 'wink' if i<66 else 'closed' if i<82 else
        'glee' if i<103 else 'surprise' if i<136 else 'squeeze' if i<144 else 'surprise' if i<167 else
        'closed' if i<178 else 'squeeze' if i<204 else 'pout' if i<224 else 'open')
    f1=sin(i*.18);move=lead*3*h+3.5*wobble
    hand=[]
    for j in (-1,1):
        erratic=1 if i<88 else 1.23
        # The second jump runs away from her. Her arms windmill and then
        # fold in when she checks that the boots have returned to normal.
        hand.append((j*(17*a+25*dip+erratic*h*(55+20*j*sin(i*.31))+23*abs(wobble)),j*(8*a+25*h+18*h*cos(i*.38)+8*dip)))
    shoes=[(j*(2.8*a+4*h),-a*(2+2*(1-dip))-h*(4+j*3*f1)) for j in (-1,1)]
    bob=3.2*dip+1.4*wobble
    im,_=cast(s).assemble(move,round(bob*1.4),move*.58,bob,bob,shoes,hand,face,.165*i,H(i,0,14,220,239),
        8*h+abs(wobble),[-lead*7*h-2*wobble]*2)
    im=fit(im,1-.107*a,source=(80,153),target=(80,153-10*a-5*h))
    if a>.12:
        d=ImageDraw.Draw(im)
        for j,(l,r) in enumerate(((50,80),(80,111))):
            m=im.getchannel('A').crop((l,112,r,156)).getbbox()
            x=round(l+(m[0]+m[2])/2)
            # Anchor the chrome plate to a sole pixel, keeping the two
            # springs separate through the staggered take-off.
            y0=112+m[3]-1
            x+=round(.65*(1-2*j))
            y1=max(y0+2,round(151-a*h*(1+3*j)))
            c=GR if ice else R
            pts=[(x+sin(k*pi/2)*4*a,y0+(y1-y0)*k/12) for k in range(13)]
            path(d,pts,K,4);path(d,pts,G,2)
            for k in (2,6,10):path(d,[pts[k-1],pts[k]],Y,1)
            for y in (y0,y1):
                rect(d,x,y,8*a,2,K)
                rect(d,x,y,6.8*a,1,c)
                rect(d,x-3*a,y-1,1.7*a,.5,W)
        for b in (40,75,90,137,174):smoke(d,80,153,(i-b)/17,1.2,ice)
        if i<174:
            for n in range(2):
                ww=sin(.22*i+pi*n)
                posx=80+(-1)**n*(56+6*ww)
                star(d,posx,89+34*ww,h*6,G if n else A)
                if h>.36:path(d,[(posx+6,90+34*ww),(posx+6,90+34*ww+12*h)],W,1)
    if 170<i<225:
        d=ImageDraw.Draw(im)
        g=H(i,170,186,211,225)
        # Three little stars orbit her fringe after the hard landing.
        for j in range(3):
            u=tau*(i-170)/37+j*tau/3
            starling(d,80+49*cos(u)+move,24+12*sin(u)+bob,i,.49*g*(1+.19*sin(u)),ice,j==1)
    return fit(im)
