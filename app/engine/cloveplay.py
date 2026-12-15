"""Short reactions. The helper in this module moves both feet and arms with
the character's weight transfer. Prop sockets are drawn in the same space."""
from clovebody import *
from clove import blink,sparkle
from standing import notes
def macaron(im,x,y,z,bites):
    if z<.08:return
    a=blank((27,22));d=ImageDraw.Draw(a)
    oval(d,13,12,12,9,'#572042')
    oval(d,13,13,11,7,'#c22862')
    oval(d,13,12,11,6,'#fb5783')
    box(d,0,10,27,5,'#742856');box(d,1,10,25,4,'#ff9d83')
    box(d,3,11,21,2,'#fffbd2')
    oval(d,13,8,12,7,'#752449');oval(d,13,8,11,6,'#ff7999')
    box(d,2,8,23,3,'#ff99c6')
    box(d,4,7,3,2,'#ffd2c3');box(d,6,5,4,2,W)
    for xx,yy in ((7,7),(12,5),(16,4),(19,6),(21,8)):
        box(d,xx,yy,2,2,SUN if yy==6 else '#fff4bf')
    heart(d,14,8,3,'#ed1664')
    if bites:
        for a0,b0,r in [(7,3,5),(12,4,5),(5,7,4),(13,3,5)]+([(13,5,6),(18,6,4),(20,1,5)] if bites>1 else []):
            dot(d,a0,b0,r,0)
    q=a.resize((max(1,round(27*z)),max(1,round(22*z))),0)
    put(im,q,x-q.width//2,y-q.height//2)
def play(k,u):
    p=tau*u
    g=H(u,.007,.167,.823,.993);a=H(u,.04,.251,.731,.945)
    s=sin(p*2)*g;w=sin(p*3)*g
    seat=int(k.startswith('card-') or k=='pet-ledge')
    dx=0;dy=-.85*s;ch=-.63*s;angle=0;warm=0;hx=hy=0
    feet=[(0,0),(0,0)]
    hands=[None,None]
    look=blink(u,.159,.83) if u<.48 else blink(u,.821,.77)
    lips='cat';wind=1.11*w
    if k in ('pet','pet-ledge'):
        rub=H(u,.085,.229,.707,.858)
        dx=2.68*sin(3*p)*rub
        dy=1.74*a+1.56*w
        angle=(3.6-4.1*sin(p*2+.38))*rub
        warm=a;ch=.87*dy
        look='glee' if .241<u<.724 else 'closed' if .195<u<.768 else look
        lips='laugh' if .413<u<.672 else 'cat'
        hands=[touch(j,dx,dy-2*seat,angle,.9*a) for j in (0,1)]
        feet=[(-1.18*w,-1.7*w,-4*w),(-.81*w,1.37*w,-2*w)] if seat else [(0,0),(a,-2.38*a,4*a)]
    elif k=='hello':
        arc=sin((u-.2)*tau*3.18)*H(u,.121,.264,.648,.79)
        dx=-1.8*a;angle=5.77*a+1.2*w
        dy=-s+1.4*w
        look='glee' if .316<u<.475 else 'wink' if .58<u<.728 else look
        lips='laugh' if .238<u<.69 else 'cat'
        hands=[hand(55,110,a,arc=1),hand(118+4*arc,73+2.1*abs(arc),a,'greet',6)]
        feet=[(-a,-6*a,-11*a),(0,0)];warm=.72*a
    elif k=='heart':
        offer=H(u,.205,.423,.604,.771)
        dy=2.17*a-3.69*offer;ch=1.5*a-2.11*offer
        angle=4*a
        y=103+dy-10*offer
        hands=[hand(80+j*(6+3*offer),y,a,'love',.8) for j in (-1,1)]
        look='glee' if .452<u<.712 else look
        lips='laugh' if .413<u<.66 else 'cat'
        warm=a
    elif k=='pout':
        left=F(u,.163,.166)+F(u,.484,.147)
        right=F(u,.327,.16)+F(u,.638,.152)
        beat=left+right
        dx=1.9*(left-right);angle=-3.46*a+3.42*(left-right)
        dy=2.37*a-3.58*beat;hx=dx*1.4;hy=ch=1.6*a-2.52*beat
        look='pout' if .155<u<.783 else look
        lips='pout' if .116<u<.807 else 'cat'
        warm=.81*a
        hands=[hand(80+j*20,104-2*beat,a,'rest',4) for j in (-1,1)]
        feet=[(-3*left,-10*left,-11*left),(3*right,-9*right,10*right)]
    elif k=='shy':
        hide=H(u,.137,.353,.633,.799)
        peek=H(u,.41,.523,.603,.7)
        angle=5*peek;warm=a
        dy=3.33*hide-.72*peek;ch=.58*dy
        look='closed' if .25<u<.713 and peek<.53 else 'wink' if peek>.49 else look
        hands=[hand(80+j*(14+(j<0)*9*peek),70+dy-5*hide+(j<0)*9*peek,hide,'greet',6) for j in (-1,1)]
        lips='soft' if .21<u<.724 else 'cat'
        feet=[(1.6*a,0),(0,-a,3*a)]
    elif k in ('wink','card-wink'):
        turn=H(u,.085,.31,.622,.878)
        angle=6.85*turn;dx=-1.35*turn;dy=-.89*s
        look='wink' if .247<u<.681 else look
        lips='laugh' if .285<u<.603 else 'cat'
        hands=[hand(60,105,a,arc=3),hand(111,74-2*seat+dy,a,'v',5)]
        feet=[(-4*turn,-8*turn,-12*turn),(0,0)];warm=.71*a
    elif k=='joy':
        hop=F(u,.185,.292)+.85*F(u,.551,.268)
        dip=F(u,.071,.174)+.8*F(u,.39,.208)+.72*F(u,.73,.196)
        dy=3.68*dip-3.1*hop;ch=hy=3.42*dip-3.63*hop;angle=4.47*s
        look='glee' if hop>.29 else 'closed' if dip>.52 else look
        lips='laugh' if hop>.29 else 'cat'
        warm=a
        hands=[hand(80+j*34,72,a*.25+.74*hop,'greet',6) for j in (-1,1)]
        feet=[(-4*hop,-11*hop,-10*hop),(5*hop,-12*hop,12*hop)]
    elif k=='lift':
        g=H(u,.006,.122,.835,.994)
        dx=1.32*w;hx=3.33*w;hy=1.07*a
        angle=-4.5*w;dy=-2.2*a+.81*s;ch=.44*s
        look='surprise' if .079<u<.461 else 'squeeze' if .461<=u<.73 else look
        lips='oh' if .117<u<.792 else 'cat'
        hands=[hand(80+j*(37-3*s),89+j*w*6,g,'greet',3) for j in (-1,1)]
        feet=[(s*5-3*g,-6*g+3*w,-9*g),(s*5+3*g,-6*g-3*w,9*g)]
        wind=2*g*w
    elif k=='stretch':
        long=H(u,.131,.377,.606,.851)
        elbow=sin(pi*long)
        dy=1.49*a-3.8*long;ch=hy=-1.86*long;angle=5.75*s
        look='closed' if .229<u<.677 else 'half' if .162<u<.742 else look
        lips='oh' if .276<u<.676 else 'cat'
        hands=[hand(80+j*33,65,long,'greet',6) for j in (-1,1)]
        feet=[(0,0),(2*long,-6*long,7*long)]
    elif k=='dance':
        spin=sin(p*4)*g
        step=cos(p*4)*g
        dx=3.11*step;hx=4.62*step;hy=ch=2.25*abs(spin);dy=ch-1.81*abs(step)
        angle=6.58*step
        look='glee' if .303<u<.518 else 'wink' if .631<u<.813 else look
        lips='laugh' if .25<u<.721 else 'cat'
        warm=.56*a;wind=1.77*spin
        hands=[hand(80+j*(30+4*j*step),89-14*j*spin,g,'greet' if j*spin>.24 else 'flat',4) for j in (-1,1)]
        feet=[(j*3*a,-max(0,-j*step)*9,j*max(0,-j*step)*12) for j in (-1,1)]
    elif k=='snack':
        reach=H(u,.055,.216,.741,.927)
        first=H(u,.214,.327,.362,.46)
        second=H(u,.46,.552,.589,.687)
        bite=first+second
        chew=F(u,.32,.139)+F(u,.554,.121)+F(u,.682,.112)
        angle=-4.1*(reach-bite);dy=1.42*reach+1.91*bite+1.31*chew
        ch=1.26*bite+.72*chew;warm=.57*reach
        look='closed' if bite>.81 else 'glee' if .579<u<.743 else 'right' if .143<u<.311 else look
        lips='oh' if bite>.66 else 'chew' if chew>.28 else 'cat'
        snackx=103-19*first-23*second;snacky=97-22*first-26*second+dy
        hands=[hand(65,105-8*bite,reach,arc=1),hand(snackx+6,snacky+5,reach,'grip',5)]
    elif k=='card-laugh':
        shaking=sin(6*p)*a
        angle=4.31*a+1.72*w
        dy=1.54*a+1.58*shaking;ch=dy*.64
        look='glee' if .188<u<.789 else look
        lips='laugh' if .213<u<.736 else 'cat'
        hands=[touch(0,0,dy-2,angle,a),hand(92,79+dy+1.52*shaking,a,'greet',3)]
        feet=[(-3*w,-2*w-4*a,-13*w),(-2*w,3*w-4*a,-5*w)]
        warm=a
    else:raise KeyError(k)
    im,palms=body(seat,dx,dy,angle,look,lips,warm,ch,hx,hy,hands,feet,wind)
    d=ImageDraw.Draw(im)
    if k in ('pet','pet-ledge'):
        from clovemagic import fly
        for j in range(4):
            z=(u-.119-.117*j)/.319
            if not 0<z<1:continue
            x=80+(-1)**j*(47+8*z);y=72-38*z
            if k=='pet-ledge':fly(im,x,y,8*sin(pi*z),p*7,14*(-1)**j)
            else:heart(d,x,y,round(6.43*sin(pi*z)),(HOT,P,'#b664f6')[j%3])
            star(d,x+6,y-9,5*sin(pi*z),SUN)
    if k in ('hello','wink','card-wink','shy'):
        for j in range(4):
            x,y,side=(125,69,1) if j%2==0 else (32,57,-1)
            sparkle(im,(u-.156-.118*j)/.287,x,y,side*14,-24,6,(SUN,MINT,P,HOT)[j],shape=int(k in ('shy','hello')))
    if k=='heart':
        z=H(u,.185,.41,.613,.803)
        size=round(35*z)
        if size>2:
            tile=affection_heart(size)
            x=round(80+4*sin(p*2)*E(u,.49,.765))
            yy=round(y-1-5*E(u,.431,.586)-15*E(u,.543,.8))
            put(im,tile,x-size//2,yy-tile.height//2)
            for j,h in enumerate(palms):fingers(im,j,h,'love')
        for j in range(5):
            sparkle(im,(u-.304-j*.063)/.318,80+(-1)**j*33,87,19*(-1)**j,-44,5,(SUN,P,MINT)[j%3],j%2)
    if k=='pout':
        for j in range(4):
            t=(u-.231-.147*j)/.132
            if 0<t<1:
                side=2*(j%2)-1
                for off in (-1,1):
                    x=(91 if side==1 else 68)+off*(13+9*t);y=148-5*t
                    sparkle(im,t,x,y,2*off,-1,4,SUN)
        z=H(u,.112,.288,.678,.862)
        if z>.17:
            x=128;y=38+3*w
            for a0 in (-1,1):
                for b0 in (-1,1):line(d,[(x+2*z*a0,y+9*z*b0),(x+3*z*a0,y+4*z*b0),(x+9*z*a0,y+2*z*b0)],HOT,3*z)
    if k in ('lift','stretch'):
        for j in range(3):sparkle(im,(u-.162-.182*j)/.316,29+j%2*105,62,-4,-20,6,(MINT,P,SUN)[j])
    if k in ('joy','dance','card-laugh'):
        for j in range(6):
            t=(u-.074-j*.117)/.299
            x=80+46*(-1)**j
            if k in ('dance','card-laugh') and .08<t<.92:
                notes(d,x+8*sin(pi*t)*(-1)**j,72-37*t,(HOT,B,BLUE)[j%3])
            else:sparkle(im,t,x,87,12*(-1)**j,-36,7,(SUN,MINT,HOT)[j%3],int(k=='joy'))
    if k=='snack':
        size=H(u,.09,.194,.639,.802)
        if size>.05:
            x,y=palms[1]
            macaron(im,x-6*size,y-6*size,size,int(u>.358)+int(u>.585))
            fingers(im,1,palms[1],'grip')
        for j in range(3):
            sparkle(im,(u-.293-.131*j)/.329,110,73,13,-27,6,(SUN,HOT,P)[j],int(j!=0))
    return im
@lru_cache(40)
def affection_heart(size):
    import affection
    return affection.blossom(0,size)
