"""Butterfly choreography for the Clove costume. The two wing pairs turn
about their roots with a phase offset. The antennae and lower tails trail
the wing beat. All ornament and highlights are drawn as hard pixels."""
from clovebody import *
from clove import blink,sparkle
from math import sqrt
VIOLET='#8246de';LILAC='#d09cff';TURQ='#34e5f5';BERRY='#a12387';PINK='#ff66bc'
PLUM='#492676';GOLD='#ffd349';PETAL='#ffb6eb';ICE='#abfff8'
def diamond(d,x,y,r,col,border=None):
    if r<.65:return
    poly(d,[(x,y-r),(x+r*.65,y),(x,y+r),(x-r*.65,y)],border or col)
    if border and r>1.7:diamond(d,x,y,r-1.4,col)
def orbit(d,x,y,rx,ry,phase,amount,front,rot=.0,stars=12):
    if amount<.09:return
    def at(a):
        return x+rx*cos(a),y+ry*sin(a)+rot*rx*cos(a)
    start=0 if front else pi
    for i in range(8):
        angle=phase*.26+tau*i/8
        v=[]
        for j in range(11):
            t=(angle+(j/10)*.41*amount)%tau
            if bool(t<pi)==front:v.append(at(t))
        if len(v)>1:line(d,v,(PINK,TURQ,LILAC)[i%3],1)
    for i in range(stars):
        a=(phase+tau*i/stars)%tau
        if bool(a<pi)!=front:continue
        px,py=at(a)
        if i%3==0:
            dot(d,px,py,(2.2+1.5*sin(a)**2)*amount,PLUM)
            dot(d,px,py,(1.51+.95*sin(a)**2)*amount,(GOLD,TURQ,PINK,LILAC)[i//3%4])
            d.point(pt(px,py-1),W)
        elif i%2:star(d,px,py,4.52*abs(sin(phase+a))*amount,(GOLD,TURQ)[i%2])
        else:diamond(d,px,py,3.34*amount,W,PINK)
def fly(im,x,y,r,phase,angle=0,hue=0,body=True):
    if r<1:return
    d=ImageDraw.Draw(im)
    inner,middle,outer,edge,glow=[
        ('#ef45c8','#c344df','#7755f4','#452071','#98fffe'),
        ('#67fbf9','#3fc1ff','#735afd','#2d225f','#ffbdf1'),
        ('#ff6397','#ff805e','#ffc154','#85246e','#fffcb4'),
        ('#f7adff','#f085da','#ff5ab1','#77226a','#fff5d2')][hue]
    a=radians(angle);c=cos(a);s=sin(a)
    for j in (-1,1):
        for lower in (True,False):
            bend=.72+.26*cos(phase+(.54 if lower else 0)+j*.13)
            wave=sin(phase+(.6 if lower else 0))
            def point(u,v):
                dx=u*j*r*bend;dy=(v+u*.214*wave)*r
                return x+dx*c-dy*s,y+dx*s+dy*c
            def plane(path,col):poly(d,[point(*u) for u in path],col)
            def vein(path,col,w=1):line(d,[point(*u) for u in path],col,w)
            def pearl(h,v,q,col):
                if q*r>=.55:dot(d,*point(h,v),q*r,col)
            if lower:
                plane([(0,-.06),(.53,-.17),(.85,.044),(.88,.22),(.71,.45),(.53,.46),
                       (.63,.73),(.31,.565),(.16,.386),(0,.11)],edge)
                plane([(.052,.046),(.52,-.025),(.79,.065),(.76,.239),(.62,.365),(.49,.36),
                       (.505,.547),(.291,.447)],middle)
                plane([(.08,.07),(.653,.112),(.53,.302),(.428,.271),(.436,.414)],inner)
                if r>8:
                    pearl(.63,.229,.079,edge);pearl(.635,.226,.051,glow)
                    vein([(.498,.335),(.421,.236),(.159,.09)],outer,1.2)
                    pearl(.403,.416,.04,PETAL)
                    pearl(.774,.135,.029,W)
            else:
                plane([(0,.074),(.22,-.423),(.61,-.766),(.967,-.87),(1,-.743),(.894,-.242),
                       (.802,-.05),(.645,.021),(.519,.016),(.217,.11)],edge)
                plane([(.055,.026),(.249,-.373),(.619,-.671),(.924,-.79),(.814,-.283),
                       (.724,-.146),(.563,-.102),(.393,.01)],outer)
                plane([(.085,-.005),(.28,-.328),(.614,-.595),(.805,-.653),(.711,-.274),
                       (.584,-.231),(.546,-.159),(.307,-.041)],middle)
                plane([(.09,-.026),(.239,-.213),(.537,-.415),(.629,-.394),(.545,-.248),(.323,-.103)],inner)
                if r>7:
                    pearl(.71,-.506,.106,edge);pearl(.718,-.508,.062,glow)
                    pearl(.813,-.652,.041,W)
                if r>19:
                    vein([(.115,-.012),(.364,-.224),(.631,-.376),(.742,-.392)],edge,max(1,r*.029))
                    vein([(.38,-.22),(.421,-.37),(.697,-.656)],outer,r*.025)
                    vein([(.168,.026),(.544,-.147),(.67,-.188)],edge,r*.024)
                    for px,py,col in [(.927,-.719,W),(.894,-.563,PETAL),(.859,-.428,TURQ),(.817,-.27,GOLD),(.75,-.124,W)]:
                        pearl(px,py,.028,col)
                    pearl(.299,-.287,.031,glow)
                    pearl(.589,-.455,.034,PETAL)
                    diamond(d,*point(.505,-.281),r*.065,W)
        if r>9 and body:
            vein([(0,-.09),(.056,-.219),(.145,-.29)],K,r*.024)
            pearl(.143,-.29,.031,glow)
    if body:
        oval(d,x,y,.076*r,.191*r,edge)
        if r>10:
            oval(d,x,y-.044*r,.037*r,.133*r,glow)
            dot(d,x,y-.114*r,.056*r,W)
def fairy_dust(im,u,x,y,width,height,count=16,color=None):
    for j in range(count):
        v=(u-.02-.57*(j/count))/.385
        if not 0<v<1:continue
        s=2*(j%2)-1
        dx=width*(.51+((17*j)%11)*.046)*s
        dy=height*(.57+((19*j)%7)*.071)
        sparkle(im,v,x+dx*.52,y+sin(j)*9,dx*.56,-dy,2.1+(j%4),color or (LILAC,PINK,TURQ,GOLD)[j%4])
def ribbon(d,cx,cy,rx,ry,p,z,front):
    if z<.05:return
    for k in range(3):
        points=[]
        for j in range(36):
            a=(k*tau/3+p+.037*j)%tau
            if bool(sin(a)>0)!=front:continue
            x=cx+rx*cos(a);y=cy+ry*sin(a)+6*sin(a*2+p)
            points.append((x,y,max(.5,4*z*sin(j*pi/36)**.57)))
        for width,col in [(2,'#6834ad'),(.5,'#a358ec'),(-1.37,'#e484ff')]:
            for i,(x,y,r) in enumerate(points):
                if r+width>0:dot(d,x,y,(r+width)*z,col)
        for i,(x,y,r) in enumerate(points):
            if i%4==0 and r>2:dot(d,x,y-.65*r,1,PETAL)
def fog(d,cx,cy,r,p,z,bright=False):
    # Rolling lilac mist. Every puff has a crescent-lit top edge and a
    # darker underside. The gaps reveal the footwear and the fingertips.
    if z<.07:return
    inks=('#512c85','#8351ca','#c179f3','#f7b9ff') if not bright else ('#793596','#be51cf','#ef80eb','#ffcdff')
    clouds=[]
    for i in range(9):
        a=p+i*.58
        x=cx+(i-4)*.229*r
        y=cy+sin(a*1.03)*.109*r
        q=r*(.157+(.4+.6*cos(a+i*1.91))*.082)
        clouds.append((x,y,q))
    for k,col in enumerate(inks[:3]):
        for x,y,q in clouds:oval(d,x,y-k*.15*q,q*(1.2-.127*k),q*(.996-.12*k),col)
    for j,(x,y,q) in enumerate(clouds):
        if j%2:line(d,[(x-.53*q,y-.68*q),(x-.11*q,y-.95*q),(x+.19*q,y-.95*q)],inks[3],2)
        if j%3==0:diamond(d,x,y+.14*q,.54*q,inks[3])
def crystal(im,cx,cy,r,p,bloom=1):
    if r<1.5:return
    d=ImageDraw.Draw(im)
    for k,col in [(1,PLUM),(.92,TURQ),(.85,VIOLET),(.71,'#6c3dcc'),(.57,'#4a399c')]:
        dot(d,cx,cy,r*k,col)
    for a in range(13):
        q=p*.58+a*tau/13
        x=cx+.72*r*cos(q);y=cy+.72*r*sin(q)
        if sin(q)>.1:diamond(d,x,y,1.93*bloom,PINK)
    oval(d,cx-.29*r,cy-.49*r,r*.25,r*.14,'#caabff')
    dot(d,cx-.44*r,cy-.44*r,r*.127,W)
    star(d,cx+.69*r,cy+.64*r,4.8*abs(sin(p))*bloom,W)
    fly(im,cx,cy+.075*r,r*.69,p*2,17*sin(p),1)
def moth(im,x,y,r,p,smile):
    if r<1:return
    d=ImageDraw.Draw(im)
    fly(im,x,y+3,r*1.7,p*1.4,0,3,False)
    def stroke(pts,c,width):line(d,[(x+a*r,y+b*r) for a,b in pts],c,width*r)
    def circle(a,b,q,col):dot(d,x+a*r,y+b*r,r*q,col)
    def ellipse(a,b,rx,ry,c):oval(d,x+a*r,y+b*r,rx*r,ry*r,c)
    for j in (-1,1):
        stroke([(.29*j,-.67),(.39*j,-1.016),(.55*j,-1.18),(.73*j,-1.22)],PLUM,.131)
        circle(.73*j,-1.22,.13,HOT)
        circle(.69*j,-1.24,.06,GOLD)
    ellipse(0,.375,.53,.617,PLUM);ellipse(0,.363,.458,.58,LILAC)
    for y0 in [.33,.62]:stroke([(-.28,y0),(0,y0+.069),(.28,y0)],VIOLET,.093)
    ellipse(0,-.18,.81,.65,PLUM);ellipse(0,-.211,.734,.548,'#fff0cf')
    for j in (-1,1):
        if smile:
            stroke([(.17*j,-.19),(.29*j,-.3),(.391*j,-.204)],PLUM,.097)
        else:
            ellipse(.29*j,-.218,.104,.162,PLUM)
            circle(.285*j,-.263,.05,W)
        ellipse(.519*j,-.043,.09,.057,PINK)
    stroke([(-.104,-.081),(0,.01),(.104,-.081)],PLUM,.079)
    for j in (-1,1):
        circle(.427*j,.238,.18,PLUM);circle(.413*j,.237,.123,'#ffffdf')
    heart(d,x,y+.489*r,r*.153,HOT)
def lamp(im,x,y,r,p):
    if r<1.25:return
    d=ImageDraw.Draw(im)
    oval(d,x,y+.13*r,.37*r,.359*r,PLUM)
    oval(d,x,y+.101*r,.231*r,.248*r,'#dea8ff')
    for scale,col in [(1,PLUM),(.881,VIOLET),(.771,'#ff9b77'),(.676,'#ffe565'),(.48,'#fff4ba')]:
        oval(d,x,y+r,.716*r*scale,r*.868*scale,col)
    for v in (.336,1.591):
        box(d,x-.54*r,y+v*r,1.13*r,max(1,.181*r),PLUM)
        box(d,x-.44*r,y+v*r,1*r,max(1,.088*r),PINK)
    star(d,x,y+r,r*(.33+.13*sin(p)),W)
    if r>5:
        for j in (-1,1):dot(d,x+j*.416*r,y+r*.466,.086*r,GOLD)
        line(d,[(x,y+1.82*r),(x,y+2.08*r)],PLUM,2)
        diamond(d,x,y+r*2.12,.17*r,HOT)
def bubble(im,x,y,r,p,card):
    if r<1.2:return
    d=ImageDraw.Draw(im)
    if card:
        for k,col in [(1,BERRY),(.914,PINK),(.815,'#ff99c7'),(.68,'#ffbce5')]:
            heart(d,x,y,r*k,col)
        star(d,x-.35*r,y-.359*r,4,W)
    else:
        for k,col in [(1,'#94295d'),(.931,'#ff6695'),(.86,'#ff9ccc'),(.74,'#ffbede')]:
            dot(d,x,y,r*k,col)
        dot(d,x-r*.32,y-r*.438,.212*r,W)
        dot(d,x-.582*r,y-.231*r,r*.083,W)
        dot(d,x+.56*r,y+.43*r,.081*r,PETAL)
        fly(im,x+r*.09,y+r*.14,r*.597,p,17*sin(p),1)
def ride(i,n):
    # A long, front-facing butterfly ride. The player supplies the screen
    # path. Only wing lift, banking, drag and the final landing occur here.
    t=min(i,n-1-i)
    swell=E(t,2,30)
    wing=E(t,10,35)
    p=tau*i/48
    lean=(sin(tau*i/145+.3)+.53*sin(tau*i/67))*swell
    flap=sin(p)
    glance=blink(i/180,.555,.91) if i<170 else blink(i/180,1.53,.95)
    if 44<i<92 or 215<i<253:glance='glee'
    if 135<i<201:glance='left'
    if 294<i<333:glance='wink'
    wave=H(i,38,61,96,115)+H(i,269,290,333,353)
    hands=[hand(58,107,wing,arc=1),hand(103+16*wave+3*wave*sin(3*p),108-36*wave,wing,'greet' if wave>.65 else 'rest',2)]
    rider,palms=body(1,dx=1.67*lean,dy=1.62*wing*flap,tilt=4.47*lean,look=glance,
        lips='laugh' if glance in ('wink','glee') else 'cat',warm=.63*wing,ch=wing*flap,
        feet=[(-3*wing,-3*wing+3*wing*flap,-12*wing),(4*wing,-6*wing-3*wing*flap,7*wing)],
        hands=hands,wind=1.55*lean)
    im=blank();d=ImageDraw.Draw(im)
    scale=1-.435*swell
    y=80+(-11+3.52*flap)*swell
    x=80+5.17*lean
    ax=x;ay=y+37*scale-1.6*wing*flap
    fairy_dust(im,i/n,80,140,63,119,22)
    fly(im,ax,ay,67*wing,p*.986+1.23,5.47*lean,0,False)
    if wing>.08:
        oval(d,ax,ay+1,16*wing,11*wing,PLUM)
        oval(d,ax,ay,14*wing,9*wing,BLUE)
    rider=rider.resize((round(160*scale),round(160*scale)),0)
    put(im,rider,x-rider.width/2,y-rider.height/2)
    if wing>.077:
        for s in (-1,1):
            line(d,[(ax+s*3*wing,ay),(ax+s*7*wing,ay-7*wing)],PLUM,2)
            dot(d,ax+s*7*wing,ay-7*wing,1.92*wing,GOLD)
        # Jewel on the butterfly's head, set between both hanging shoes.
        oval(d,ax,ay+6*wing,8*wing,10*wing,PLUM)
        oval(d,ax,ay+6*wing,6*wing,8*wing,PINK)
        diamond(d,ax,ay+6*wing,5*wing,ICE,W)
    for j in range(9):
        f=(i/43+.172*j)%1
        s=(-1)**j
        x=78+s*(26+34*f);y=106+27*f+7*sin(j)
        star(d,x,y,4*sin(pi*f)*wing,(GOLD,PINK,TURQ)[j%3])
    return im
def scene(k,i,n):
    if k=='ride':return ride(i,n)
    u=i/(n-1);p=tau*u
    g=H(u,.018,.233,.731,.965);a=H(u,.091,.314,.681,.869)
    z=H(u,.136,.336,.649,.842);w=sin(3*p)*g;wave=sin(2*p)*g
    seat=int(k.startswith('card-'))
    dx=hx=hy=angle=0
    dy=-1.14*wave;ch=-.79*wave
    wind=1.13*w
    look=blink(u,.14,.73) if u<.409 else blink(u,.793,.86)
    lips='cat';warm=.38*a
    feet=[(0,0),(0,0)]
    hands=[None,None]
    back=blank();bd=ImageDraw.Draw(back)
    if k=='butterfly':
        # The landing toe is attached to the finger tip. On departure the
        # butterfly rises first, and the hand lowers several frames later.
        angle=-5.6*a;dx=1.49*a
        look='right' if .133<u<.414 or .63<u<.814 else 'glee' if .431<u<.566 else look
        lips='oh' if .21<u<.378 else 'laugh' if .456<u<.571 else 'cat'
        hands=[hand(61,104,g),hand(121,82-4*a+2*w,g,'point',4)]
    elif k=='butterfly-kiss':
        kiss=H(u,.339,.464,.557,.704)
        angle=5.4*kiss;dx=-2.36*kiss
        look='left' if .134<u<.387 else 'glee' if .419<u<.642 else look
        lips='kiss' if .405<u<.574 else 'laugh' if .574<=u<.715 else 'cat'
        warm=.95*a
        hands=[hand(64,91, .75*kiss),touch(1,dx,dy,angle,a)]
        feet=[(0,0),(3*kiss,-8*kiss,9*kiss)]
    elif k=='mist':
        spread=H(u,.246,.471,.67,.828)
        angle=3.1*wave;dy=2.61*a-3.11*spread
        look='closed' if .185<u<.331 else 'wink' if .49<u<.73 else look
        lips='oh' if .211<u<.374 else 'cat'
        hands=[hand(80+j*(8+27*spread),105-20*spread+j*w*5,g,'present',2) for j in (-1,1)]
        ribbon(bd,80,106,64*a,21*a,p*2,a,False)
        for j in (-1,1):fog(bd,80+j*40*spread,108-23*spread+j*w*6,27*a,p*3,a,j>0)
    elif k=='revive':
        close=H(u,.031,.193,.373,.547)
        burst=H(u,.356,.579,.744,.925)
        fold=F(u,.094,.412)
        rise=F(u,.373,.428)
        angle=-3.85*close+5.65*burst
        dy=4.2*close-3.11*rise;ch=3.58*close-2.67*rise;hy=ch
        look='closed' if .13<u<.463 else 'starry' if .489<u<.68 else 'glee' if .68<=u<.827 else look
        lips='laugh' if .508<u<.801 else 'cat';warm=.72*burst
        hands=[hand(80+j*(5+31*burst),92-14*burst,max(close,burst),'greet' if burst>.5 else 'grip',3) for j in (-1,1)]
        feet=[(-3*rise,-6*rise,-11*rise),(5*rise,-10*rise,11*rise)]
        fog(bd,80,132,59*close,p,close)
        fly(back,80,91,73*burst,(u-.638)*tau*4,2*wave,1,False)
        orbit(bd,80,84,61*burst,40*burst,p*2,burst,False,-.31)
    elif k=='orb':
        lev=H(u,.206,.396,.608,.782)
        tilt=4.6*a;angle=tilt
        dy=2.8*lev+1.24*w
        look='soft' if .186<u<.33 else 'starry' if .408<u<.576 else look
        hands=[hand(80+j*(11+7*lev),111-11*lev+2*w,g,'flat',3) for j in (-1,1)]
    elif k=='wings':
        swell=H(u,.126,.387,.697,.901)
        leap=F(u,.25,.541)
        angle=4.61*wave;dx=wave
        dy=2.4*g-5.11*leap;ch=hy=1.79*g-4.18*leap
        look='closed' if .179<u<.31 else 'glee' if .43<u<.61 else look
        lips='laugh' if .39<u<.689 else 'cat'
        open=H(u,.163,.355,.629,.866)
        hands=[hand(80+j*36,82+3*w*j,open,'greet',5) for j in (-1,1)]
        feet=[(-2*leap,-11*leap,-11*leap),(4*leap,-7*leap,7*leap)]
        fly(back,80,88-4*leap,73*swell,(u-.48)*tau*3,2.2*wave,0,False)
    elif k=='orbital':
        ang=1.7*p+.32
        angle=6*sin(ang)*g;dx=2.3*cos(ang)*g
        look='left' if .174<u<.405 else 'right' if .405<=u<.716 else look
        lips='oh' if .298<u<.44 else 'cat'
        hands=[hand(80+j*(31+4*j*sin(ang)),88-10*j*cos(ang),g,'point',4) for j in (-1,1)]
        orbit(bd,80,88,65*a,28*a,ang*1.31,a,False,-.37)
        orbit(bd,80,84,59*a,39*a,-ang,a,False,.59)
    elif k=='moth':
        lower=H(u,.229,.419,.599,.824)
        dx=1.55*a;dy=2.77*lower;angle=-5.91*a
        look='right' if .1<u<.303 else 'glee' if .344<u<.681 else look
        warm=.83*a
        hands=[hand(80+j*(18-6*lower),108-9*lower+1.4*w,a,'grip',3) for j in (-1,1)]
    elif k=='card-magic':
        angle=4.8*a;dx=-a
        look='left' if .135<u<.362 else 'glee' if .465<u<.652 else 'right' if .66<u<.739 else look
        lips='oh' if .25<u<.36 else 'cat'
        hands=[hand(46,94-7*a+1.7*w,g,'grip'),hand(114,93-8*a-1.68*w,g,'point',3)]
        feet=[(-3*w,-3*w-2*a,-11*w),(-1.7*w,2*w-2*a,-4*w)]
    elif k in ('bubble','card-bubble'):
        inflate=H(u,.106,.576,.598,.637);pop=F(u,.574,.174)
        dx=-2*inflate;angle=3*inflate-5*pop+2.9*F(u,.743,.246)
        dy=2*inflate-2.85*pop;ch=1.7*inflate-2.23*pop
        look='squeeze' if .593<u<.724 else 'glee' if .738<u<.872 else 'soft' if .351<u<.589 else look
        lips='blow' if .108<u<.637 else 'laugh' if .723<u<.816 else 'cat'
        hands=[hand(80+j*(23+12*pop),103-26*pop,max(.45*a,pop),'greet',4) for j in (-1,1)]
        if seat:feet=[(-3*w,-4*pop-2*w,-9*w),(2*w,-4*pop,-5*w)]
    else:raise KeyError(k)
    im,palms=body(seat,dx,dy,angle,look,lips,warm,ch,hx,hy,hands,feet,wind,back=back)
    d=ImageDraw.Draw(im)
    if k=='butterfly':
        x,y=palms[1]
        land=H(u,.144,.416,.597,.838)
        z=H(u,.042,.203,.772,.934)
        fly(im,(139+4*cos(3*p))*(1-land)+(x-1)*land,(27+10*sin(2*p))*(1-land)+(y-11)*land,
            14.33*z,p*7.58+1.09,14*cos(3*p),0)
        for j in range(3):sparkle(im,(u-.221-.164*j)/.298,132,86,7,-35,5,(GOLD,PINK,MINT)[j])
    elif k=='butterfly-kiss':
        x,y=pivot(59,64,round(angle*2)/2)
        near=H(u,.227,.429,.576,.76)
        z=H(u,.029,.173,.779,.926)
        fly(im,(25+3*cos(3*p))*(1-near)+(x+dx-5)*near,(43+13*sin(2*p))*(1-near)+(y+dy)*near,
            13.3*z,p*7,-17+10*w,3)
        for j in range(4):sparkle(im,(u-.322-.081*j)/.337,42,66,-18,-45,7,(HOT,PINK,GOLD)[j%3],j%2)
    elif k=='mist':
        ribbon(d,80,106,64*a,21*a,p*2,a,True)
        for j in (-1,1):
            x,y=palms[int(j>0)]
            fog(d,x,y-7,16*spread,3*p,spread,j>0)
            if spread>.2:fingers(im,int(j>0),(x,y),'present')
        fairy_dust(im,u,80,112,56,67)
    elif k=='revive':
        if close>.06:
            for j in (-1,1):
                q=close
                for h,c in [(1,PLUM),(.889,VIOLET),(.77,LILAC),(.57,PINK)]:
                    pol=[(80+j*(4+q*h*x),107+q*y*h) for x,y in [(0,22),(19,6),(25,-21),(21,-28),(8,-15),(0,8)]]
                    poly(d,pol,c)
                diamond(d,80+16*q*j,102,6*q,ICE)
        orbit(d,80,84,61*burst,40*burst,p*2,burst,True,-.31)
        for j in range(12):
            q=(u-.363-(j%4)*.026)/.332
            if 0<q<1:
                side=(-1)**j
                x=80+side*(22+(39+7*cos(j))*q)
                y=106-(52+j*3)*q
                diamond(d,x,y,(4+j%3)*sin(pi*q),ICE,PINK if side<0 else VIOLET)
    elif k=='orb':
        x,y=80,109-15*lev+2*w
        orbit(d,x,y,29*z,10*z,p*3,z,False,.13,8)
        crystal(im,x,y,17.5*z,p*3,z)
        orbit(d,x,y,29*z,10*z,p*3,z,True,.13,8)
        if a>.39:
            for j,h in enumerate(palms):fingers(im,j,h,'flat')
        fairy_dust(im,u,80,107,54,50,9)
    elif k=='wings':
        fairy_dust(im,u,80,129,63,101)
        for j in range(4):
            s=(-1)**j
            sparkle(im,(u-.175-.126*j)/.372,80+s*46,80,s*14,-44,7,(GOLD,PINK,ICE,VIOLET)[j])
    elif k=='orbital':
        orbit(d,80,88,65*a,28*a,ang*1.31,a,True,-.37)
        orbit(d,80,84,59*a,39*a,-ang,a,True,.59)
        for i in range(4):
            q=ang*1.31+i*pi/2
            if sin(q)>.13:
                x=80+65*a*cos(q);y=88+28*a*sin(q)-.37*65*a*cos(q)
                if x<41 or x>119 or y>78:fly(im,x,y,11.3*a,p*8,q*9,i)
    elif k=='moth':
        land=H(u,.153,.359,.678,.867)
        size=H(u,.049,.206,.806,.944)
        x=(129+4*w)*(1-land)+80*land
        y=(62+6*sin(4*p))*(1-land)+(99-5*lower+1.4*w)*land
        moth(im,x,y,15.8*size,p*4,.41<u<.627)
        if land>.36:
            for j,h in enumerate(palms):fingers(im,j,h,'grip')
        for j in range(4):sparkle(im,(u-.264-.113*j)/.307,80+33*(-1)**j,87,13*(-1)**j,-29,6,HOT,1)
    elif k=='card-magic':
        x,y=palms[0]
        lamp(im,x,y,15.44*a,p*3)
        if a>.2:fingers(im,0,palms[0],'grip')
        for i in range(8):
            q=(u-.147-i*.056)/.363
            if not 0<q<1:continue
            side=(-1)**i
            tx=(x+side*17+5*sin(q*tau)) if side<0 else (109+16*q+7*cos(q*tau))
            ty=y-15-36*q+6*sin(q*tau+i)
            fly(im,tx,ty,7.2*sin(pi*q),p*8+i,11*side,2 if i%3 else 1)
        fairy_dust(im,u,80,105,62,82,10,GOLD)
    elif k in ('bubble','card-bubble'):
        bubble(im,81+dx,68+dy-2*seat+16*inflate,19.8*inflate,p*4,seat)
        ex=H(u,.584,.651,.687,.858)
        for j in range(9):
            q=E(u,.587,.839)
            x=81+(-1)**j*(17+38*q)
            y=77-43*q+16*sin(j*1.39)
            star(d,x,y,5*ex,(PETAL,TURQ,GOLD)[j%3])
        for side in (-1,1):
            q=E(u,.597,.896)
            x=81+side*(12+41*q);y=81-47*q
            if seat:heart(d,x,y,8*ex,HOT)
            else:fly(im,x,y,11*ex,p*8,side*17,1)
    return im
