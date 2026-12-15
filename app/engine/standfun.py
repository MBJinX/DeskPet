"""Short 48 Hz stories, with a shared neutral cel and independent props.
All motion paths and contacts live in the character's native 160x160 grid.
"""
from math import sin,cos,pi,tau,sqrt
from PIL import Image, ImageDraw
from standing import (rig,blank,put,INK as K,SKIN,LIGHT as W,ROSE as R,AQUA as A,GOLD as G,
                      bean,star,heart,notes,ease as E,span as H,pulse as P,line,dot,blink,pop)
SCENES=[
('rope','花式跳绳',202,.366),('hoop','星环呼啦圈',192,.48),('balloon','爱心气球起飞',212,.493),
('catpaw','猫耳招财',174,.465),('basket','指尖转篮球',176,.5),('solo','开麦独唱',212,.46),
('bloom','掌心开花',190,.58),('shades','酷酷墨镜',164,.53),('party','拉响彩带',152,.435),
('chick','小鸡排排走',248,.547),('dandelion','吹蒲公英',214,.514),('cotton','云朵棉花糖',190,.33),
('skate','滑板腾空',192,.466),('ribbon','彩带画圈',203,.43),('fan','小风扇吹吹',178,.49),
('rain','云朵下彩雨',216,.576),('pancake','抛松饼',221,.507),('tea','嘬珍珠奶茶',176,.514),
('bee','蜜蜂惹喷嚏',196,.382)]
CLIPS={k:(t,n,'stand','stand','action') for k,t,n,_ in SCENES}
PICK={k:p for k,_,_,p in SCENES}
PN='#ffa1ba'; RD='#b3165a'; OR='#ff7e31'; Y='#fff391'; PU='#9951ed'; LI='#debbff'
BL='#0179ee'; NV='#272663'; GR='#26bd79'; MG='#82f7b2'; TE='#107879'; CA='#b57141'; CO='#7b3342'
def q(x,y):return round(x),round(y)
def path(d,pts,c,w=1):line(d,[q(x,y) for x,y in pts],c,w)
def oval(d,x,y,w,h,c,o=None,z=1):
    if min(w,h)<.45:return
    d.ellipse((*q(x-w,y-h),*q(x+w,y+h)),fill=c,outline=o,width=z)
def poly(d,points,c):d.polygon([q(x,y) for x,y in points],c)
def rect(d,x,y,w,h,c,o=None,z=1):
    if w>.4 and h>.4:d.rectangle((*q(x-w,y-h),*q(x+w,y+h)),c,o,width=z)
def finger(d,x,y):
    for w,col in [(6,K),(3,SKIN)]:path(d,[(x-2,y+1),(x,y-3),(x+2,y-7)],col,w)
def floating(d,u,x,y,dx,dy,col):
    if 0<u<1:heart(d,x+u*dx+sin(tau*u)*2,y+dy*u,6*sin(pi*u)**.63,col)
def glitter(d,t,items):
    for j,(x,y) in enumerate(items):
        w=(t-j*.066)/.3
        if 0<w<1:star(d,x+sin(pi*w)*2,y-w*8,5*sin(w*pi),(G,A,R,W)[j%4])
def cloud(d,x,y,a,c):
    for b,col in [(1,K),(0,c)]:
        for xx,yy,rad in [(-9,1,6),(-3,-3,7),(4,-4,6),(10,0,5),(5,4,5),(-3,4,5)]:
            oval(d,x+xx*a,y+yy*a,(rad+b)*a,(rad+b)*a,col)
    path(d,[(x-8*a,y-2*a),(x-5*a,y-6*a),(x,y-7*a)],W,2)
def chick(d,x,y,u,a,on=False):
    if a<.08:return
    for j in (-1,1):
        t=1.8*sin(4*tau*u)*j if not on else 0
        path(d,[(x+j*3*a,y+4*a),(x+(j*3+t)*a,y+(8-max(0,t))*a),(x+(j*3+t+2)*a,y+(8-max(0,t))*a)],OR,2)
    oval(d,x,y,8*a,7*a,G,K,2)
    oval(d,x+1*a,y+1*a,5*a,4*a,Y)
    oval(d,x+1*a,y-5*a,6*a,5.5*a,G,K)
    rect(d,x+4*a,y-6*a,.8*a,1.25*a,K)
    rect(d,x+7.5*a,y-4*a,2*a,a,OR)
    oval(d,x-4*a,y+sin(u*6*tau)*2,3.7*a,2.5*a,Y,OR)
    oval(d,x+1*a,y-3*a,1.5*a,a,PN)
    path(d,[(x-2*a,y-12*a),(x+a,y-10*a),(x+3*a,y-13*a)],OR,2)
def flower(d,x,y,z,p):
    for r,c in [(6,K),(5,R)]:
        for i in range(5):
            v=p+tau*i/5
            oval(d,x+cos(v)*7*z,y+sin(v)*7*z,r*z,r*z,c)
    oval(d,x,y,5*z,5*z,G,CO)
    if z>.68:
        for j in (-1,1):rect(d,x+2*j,y-1,.5,1,K)
        path(d,[(x-1,y+1),(x,y+2),(x+1,y+1)],CO)
def draw(k,u,actor=None):
    if k=='tea':
        from milktea import cupFrame
        return cupFrame(u,actor)
    body=actor or rig()
    if u<=0 or u>=1:return body.render('stand',0)
    # The back and front planes are also used to switch the rope and ring
    # across the palms. The plaits can respond after the hips have turned.
    behind=blank();back=ImageDraw.Draw(behind)
    p=tau*u;g=H(u,.005,.13,.87,.995);a=H(u,.02,.235,.73,.977);b=H(u,.08,.27,.685,.87)
    s=sin(p*2)*g;w=sin(p*3)*a;h=sin(p*4)*b;z=H(u,.036,.145,.794,.935)
    dx=hx=hy=lift=spread=0;pull=[0,0];dy=-s;ch=-.7*s;feet=[(0,0),(0,0)]
    hands=[(-9*a,0),(16*a,5*a)]
    face='happy' if .2<u<.74 else 'open';phase=p*2
    # Block out weight and gestures before pinning the props.
    if k=='rope':
        t=3*max(0,min(1,(u-.12)/.75))
        spin=t*tau; jump=max(0,cos(spin))**.6*H(u,.04,.116,.863,.951)
        dip=(1-jump)*z
        ch=hy=2.3*dip;dy=3*dip; lift=4.6*jump; spread=3.2*jump
        hands=[(-22*z-5*sin(spin)*z,-10*z),(22*z+5*sin(spin)*z,10*z)]
        feet=[(-2*jump,-4*jump),(2*jump,-7*jump)];phase=spin
        face='laugh' if jump>.4 else 'happy' if z>.6 else 'open'
    elif k=='hoop':
        spin=p*4
        dx=1.6*h;hx=4*h;dy=-1.5*sin(2*spin)*b;hy=ch=1.4*cos(spin)*b
        hands=[(-62*a-10*h,-21*a),(62*a-10*h,21*a)];spread=2*a;pull=[-3*h]*2
        face='taunt' if .22<u<.45 else 'glee' if .45<=u<.78 else 'open'
    elif k=='balloon':
        rise=H(u,.245,.403,.639,.776);tug=P(u,.68,.20)
        hands=[(-12*a-23*rise,-12*rise),(69*a+6*rise,14*a+9*rise)]
        dx=hx=1.2*w;dy=2.3*tug;ch=hy=2*tug;lift=5*rise;spread=3*rise
        feet=[(-4*rise,-2*rise),(3*rise,(-5+1.5*w)*rise)]
        face='surprise' if .247<u<.399 or .68<u<.78 else 'laugh' if .399<=u<.68 else 'right' if .063<u<.89 else 'open'
    elif k=='catpaw':
        hands=[(-37*a-9*w,-104*a),(37*a-9*w,104*a)]
        dx=hx=1.8*w;dy=1.4*a+1.6*h;ch=1.7*a;hy=a;spread=2*a
        face='glee' if .23<u<.49 else 'wink' if .49<=u<.767 else 'open'
    elif k in ('basket','bloom','fan','bee','chick'):
        hands=[(-18*a,2*a),(42*a+2*w,12*a+4*w)]
        dx=1.1*a;hy=.7*w;dy=1.25*a-s;face='right' if .08<u<.805 else blink(u*4,3.45)
        if k=='bee':
            ah=P(u,.495,.18);choo=P(u,.637,.16)
            dx-=2*choo;dy=4.5*choo-3.6*ah;hy=ch=3.5*choo-1.66*ah
            hands=[(-41*ah,-90*ah),(39*a-23*choo,25*a)]
            pull=[-8*choo,8*choo]
            if .49<u<.785: face='blow' if u<.638 else 'squeeze'
            elif .785<=u<.88:face='bashful'
        if k=='fan':
            hands[1]=(42*a,16*a);pull=[-14*b,-6*b];dx=-2*b
            face='glee' if .29<u<.72 else face
        if k=='chick':
            steps=sin(p*6)*b;phase=p*5
            dx=-1.8*s;ch=hy=-2.1*abs(steps)
            hands=[(-38*a-8*steps,-12*a),(38*a-8*steps,12*a)]
            feet=[(-a,-4*max(0,-steps)),(a,-4*max(0,steps))]
            face='left' if .06<u<.36 else 'laugh' if .36<=u<.65 else 'right' if .65<=u<.88 else 'open'
        if k=='bloom' and .426<u<.756:face='wink'
        if k=='basket' and .4<u<.71:face='taunt'
    elif k=='solo':
        beat=sin(p*5)*a
        hands=[(-37*a-44*beat,-24*a),(80*a+3*w,-160*a)]
        dx=hx=2.45*w;ch=hy=-1.7*beat;dy=ch
        feet=[(-a,-5*max(0,beat)),(0,0)];phase=5*p
        face=('laugh' if sin(p*5)>.1 else 'blow') if .164<u<.794 else 'open'
    elif k=='shades':
        fix=P(u,.21,.337)+P(u,.59,.34)
        hands=[(-12*a,-14*a),(83*fix,80*fix)]
        dx=hx=-2*w;dy=2.2*fix;ch=hy=fix;feet=[(-3*a,-1*a),(a,0)]
        face='taunt' if .191<u<.79 else 'open'
    elif k=='party':
        bang=P(u,.24,.27)
        hands=[(-36*a-22*bang,-27*bang),(43*a+25*bang,10*a+5*bang)]
        lift=4.5*bang;dy=1.85*P(u,.152,.147);spread=5*bang;feet=[(-a,-4*bang),(a,-4*bang)]
        face='surprise' if .24<u<.41 else 'laugh' if .41<=u<.744 else 'open'
    elif k in ('dandelion','cotton'):
        sip=H(u,.283,.415,.61,.753)
        hands=[(-11*a,0),(46*a+34*sip,24*a-182*sip)]
        dy=2*a+1.6*h;ch=1.3*h;dx=a
        face='right' if .105<u<.325 else 'blow' if .325<=u<.563 else 'glee' if .563<=u<.769 else 'open'
        if k=='dandelion':
            hands[1]=(40*a+12*sip,17*a-7*sip)
            if .644<u<.829:face='right'
    elif k=='skate':
        jump=P(u,.296,.364);dip=P(u,.144,.22)+P(u,.579,.2)
        # Swing both shins up to clear the board; settle over the wheels.
        lift=4.9*jump+1*a;dy=3*dip+1.3*jump;ch=hy=2.4*dip-1.6*a;dx=hx=2.5*w
        hands=[(-50*a-24*jump,7*a),(55*a+20*jump,-13*a)]
        feet=[(-4*a,-7.5*a-2*jump),(4*a,-7.5*a-7*jump)]
        face='surprise' if .342<u<.432 else 'wink' if .432<u<.635 else 'happy' if a>.75 else 'open'
        pull=[-10*a]*2
    elif k=='ribbon':
        swing=sin(3*p)*a;hands=[(-42*a-21*swing,0),(36*a+30*swing,15*a+19*swing)]
        dx=hx=2.1*w;ch=hy=1.6*h;dy=ch;feet=[(-3*a,-4*max(0,w)),(a,-3*max(0,-w))]
        face='wink' if .174<u<.376 else 'laugh' if .376<=u<.753 else 'open'
    elif k=='rain':
        hands=[(-39*a,-13*a),(41*a,14*a)];dx=1.2*w;dy=1.9*h;ch=hy=1.3*h
        face='surprise' if .19<u<.36 else 'glee' if .36<=u<.793 else 'open'
    elif k=='pancake':
        toss=E(u,.247,.783);fling=P(u,.173,.198)+P(u,.678,.172)
        hands=[(-23*a,-9*a),(25*a+16*fling,18*a+19*fling)]
        dy=1.7*fling;ch=hy=fling
        face='surprise' if .254<u<.502 else 'right' if .07<u<.771 else 'wink' if .771<=u<.876 else 'open'
    im,palms=body.assemble(dx,dy,hx,hy,ch,feet,hands,face,phase,g,spread,pull)
    lift=round(lift)
    if lift:
        base=blank();put(base,im,0,-lift);im=base
    (l,v),(r,m)=[(x,y-lift) for x,y in palms]; d=ImageDraw.Draw(im)
    dx=round(dx);dy=round(dy)-lift
    if k=='rope' and z>.05:
        # A slightly flattened orbit so the string clears the hair but passes
        # under the soles on each upswing. Switch depth at the wrists.
        rope=d if sin(spin)>=0 else back
        loop=[]
        for j in range(65):
            t=pi*j/64
            span=(r-l)/2
            x=(l+r)/2-cos(t)*(span+31*z*sin(t)**.53)
            y=(v+m)/2+sin(t)*((48 if cos(spin)>0 else (min(v,m)-4))*cos(spin)*z+2)
            loop.append((x,y))
        for col,ww in [(NV,3),(A,1)]:path(rope,loop,col,ww)
        for x,y in [(l,v),(r,m)]:
            oval(d,x,y,3.8*z,4*z,R,K);rect(d,x,y-1,2*z,z,W)
        if jump>.61:
            for j in [-1,1]:star(d,80+j*32,139,4*(jump-.3),G)
    elif k=='hoop' and z>.11:
        for f in (-1,1):
            dest=back if f<0 else d
            loop=[(80+hx+cos(t*pi/40)*52*z,105+hy+f*sin(t*pi/40)*10*z+cos(t*pi/40)*6*h) for t in range(41)]
            for c,width in [(K,6),(R,4),(PN,1)]:path(dest,loop,c,max(1,round(width*z)))
            for j in range(6):
                v0=spin+tau*j/6
                if sin(v0)*f>=0:
                    x,y=80+hx+cos(v0)*52*z,105+hy+sin(v0)*10*z+cos(v0)*6*h
                    oval(dest,x,y,4*z,4*z,A if j%2 else G,K)
                    star(dest,x,y,3*z,W)
    elif k=='balloon':
        size=H(u,.06,.207,.691,.825)
        if size>.05:
            x=132+4*sin(2*p);y=54-size*24-17*E(u,.668,.822)+2*w
            if size>.16:path(d,[(r,m-1),(r+5,m-11),(x-3,y+26),(x,y+8)],K,2)
            if size>.27:path(d,[(x,y+11),(x-1,y+17),(x+2,y+17)],RD,3)
            bean(d,x,y,2.68*size)
            star(d,x-7,y-6,5*P(u,.3,.36),W)
        pop(d,u,132,23,.755,.234,G)
        glitter(d,u-.24,[(27,110),(137,108),(30,86),(125,82)])
    elif k=='catpaw':
        if z>.105:
            for j,(x,y) in zip((-1,1),[(l,v),(r,m)]):
                tx=77+dx+j*27;ty=32+dy
                for sc,col in [(1,K),(.79,PU),(.51,PN)]:
                    poly(d,[(tx+j*i*sc*z,ty+o*sc*z) for i,o in [(-14,-4),(7,-23+3*w*j),(10,-21+3*w*j),(13,9),(-10,5)]],col)
                for t in (-1,0,1):
                    oval(d,x+5*t*z,y-(5+(1-abs(t))*2)*z,3.2*z,4*z,W,K)
                oval(d,x,y+1,8*z,6.8*z,W,K,2)
                oval(d,x,y+1,4*z,3*z,PN,R)
                for t in (-1,0,1):oval(d,x+5*t*z,y-(4+(1-abs(t))*2)*z,1.5*z,1.7*z,PN)
            for j in (-1,1):
                for t in (0,1):path(d,[(81+dx+j*17,69+dy+4*t),(81+dx+j*27,66+dy+7*t)],RD,1)
            floating(d,(u-.234)/.357,132,69,10,-23,R)
            floating(d,(u-.478)/.394,29,73,-9,-27,R)
    elif k=='basket':
        turn=H(u,.158,.253,.708,.802)
        if turn>.17:
            finger(d,r,m);x=r+4;y=m-8-14*turn-12*P(u,.524,.198)
            oval(d,x,y,14*turn,14*turn,OR,K,2)
            if turn>.86:
                for j in (-1,1):
                    t=(u*9+j*.25)%1
                    path(d,[(x+sqrt(max(0,144-yy*yy))*cos(pi*t),y+yy) for yy in range(-12,13)],CO,2)
                path(d,[(x-12,y-1),(x-3,y+2),(x+4,y+2),(x+12,y-1)],CO,2)
                oval(d,x-5,y-6,3,1.5,Y)
                for j in (-1,1):path(d,[(x+j*15,y+4),(x+j*17,y),(x+j*17,y-4)],A,2)
        glitter(d,u-.303,[(137,54),(137,83),(100,84)])
    elif k=='solo':
        if z>.129:
            path(d,[(r+1,m+5),(r-2,m-10*z)],K,7)
            path(d,[(r,m+5),(r-3,m-10*z)],PU,3)
            oval(d,r-3,m-12*z,6*z,7*z,NV,K,2)
            path(d,[(r-6,m-13*z),(r-2,m-16*z),(r+1,m-16*z)],LI,2)
            rect(d,r-2,m-7*z,4*z,z,A)
        for i in range(5):
            f=(u-.093-i*.123)/.303
            if .06<f<.94:
                x,y=(125 if i%2==0 else 27)+7*sin(f*tau),94-46*f
                notes(d,x,y,[R,A,G][i%3])
                star(d,x-8,y+7,4*sin(pi*f),G)
    elif k=='bloom':
        stem=H(u,.186,.412,.721,.826);grow=H(u,.28,.469,.668,.797)
        x=r+5+2*w;y=m-5-27*stem
        if stem>.09:
            for wd,c in [(5,K),(2,GR)]:path(d,[(r,m-3),(r+2,m-16*stem),(x,y)],c,wd)
            for side in (-1,1):
                tx=r+2+side*6*stem;ty=m-15*stem+side*4
                poly(d,[(tx-side*7*stem,ty+3),(tx,ty-5*stem),(tx+side*7*stem,ty-6*stem),(tx+side*3*stem,ty+1)],TE)
                oval(d,tx,ty-2,4*stem,2*stem,MG)
            flower(d,x,y,grow,.27*w-.23)
        glitter(d,u-.312,[(139,57),(134,87),(114,42),(135,39)])
    elif k=='shades':
        fall=H(u,.082,.299,.706,.913)
        if fall>.05:
            x=80+dx;y=17+dy+42*fall
            if hasattr(body,'glasses'):
                body.glasses(im,x,y,fall)
            else:
                for j in (-1,1):
                    cx=x+j*12
                    poly(d,[(cx+xx*fall,y+yy*fall) for xx,yy in [(-13,-7),(13,-7),(13,-3),(11,-3),(10,4),(6,8),(-5,8),(-10,4),(-11,-3),(-13,-3)]],K)
                    rect(d,cx,y,8*fall,4*fall,NV)
                    for t in (0,5):path(d,[(cx+(t-6)*fall,y+4*fall),(cx+(t+1)*fall,y-4*fall)],A if not t else W,2)
                if fall>.97:star(d,x+23,y-4,7*P(u,.376,.236),W)
        glitter(d,u-.231,[(33,59),(130,55),(41,33)])
    elif k=='party':
        if z>.1:
            tx=r+12*z;ty=m-16*z
            poly(d,[(r-3,m+2),(tx-7*z,ty-5*z),(tx+8*z,ty+5*z),(r+2,m+3)],K)
            poly(d,[(r,m),(tx-5*z,ty-2*z),(tx+5*z,ty+4*z)],R)
            path(d,[(r+3,m-10*z),(r+8*z,m-6*z)],G,3)
        for j in range(30):
            f=(u-.265-(j%7)*.012)/.55
            if 0<f<1:
                x=126+(17-133*((j*19)%31)/30)*f+4*sin(f*tau+j)
                y=70-(103+(j*41)%104)*f+206*f*f
                if 5<x<155 and 6<y<147:
                    col=[A,OR,R,G,PU][j%5]
                    if j%5==0:star(d,x,y,5*sin(pi*f),col)
                    else:path(d,[(x,y),(x+2*sin(j+f*13),y+3*cos(j+f*17))],col,2)
    elif k=='chick':
        for j in range(3):
            f=(u-.014-.109*j)/.726
            if 0<f<1:
                x=15+130*f;sz=H(f,0,.09,.906,1)
                chick(d,x,142-4*abs(sin(f*6*pi)),f,sz)
        if .11<u<.94:
            y=143-23*P(u,.19,.28)-24*P(u,.61,.266)
            x=23+112*E(u,.116,.916)
            chick(back,x,y-30*b,u*2,H(u,.11,.24,.84,.94),True)
        if .308<u<.637:notes(d,29,76-27*E(u,.308,.637),G)
    elif k=='dandelion':
        blow=E(u,.34,.713);x=r-3;y=m-29*z
        if z>.095:
            path(d,[(r,m-2),(r-4,m-16*z),(x,y)],TE,3)
            oval(d,x,y,5*z,5*z,Y,CA)
            for i in range(17):
                t=i*tau/17;f=E(u,.355+.015*(i%9),.665+.023*(i%9))
                if f>=1:continue
                tx=x+cos(t)*10*z+f*(14+i%5*4)+sin(p*2+i)*2*f;ty=y+sin(t)*10*z-(12+i%6*6)*f
                if f>.925 or tx>=155 or ty<=4:continue
                path(d,[(tx-cos(t)*6*z-3*f,ty-sin(t)*6*z+6*f),(tx,ty)],'#7598b9',1)
                if tx<155 and ty>4:oval(d,tx,ty,3*z*(1-f*f),3*z*(1-f*f),W,'#a6d2e0')
                elif tx>=155:continue
        if .35<u<.6:glitter(d,u-.35,[(123,43),(144,38)])
    elif k=='cotton' and z>.08:
        size=z*(1-.37*E(u,.42,.51)-.47*E(u,.556,.633))
        # Lower the puff to the lower lip, leaving both eyes unobstructed.
        eat=H(u,.32,.40,.565,.657)
        x=r-1;y=m-(21-6*eat)*z
        path(d,[(r,m-2),(x,y)],CO,4);path(d,[(r,m-2),(x,y)],Y,2)
        if size>.2:
            cloud(d,x,y,size,PN);oval(d,x+3,y+1,8*size,4*size,LI)
            star(d,x-4,y+2,4*size,W)
        for i in range(2):floating(d,(u-.42-i*.123)/.316,118,81,13,-26,(R,PU)[i])
    elif k=='skate':
        if z>.08:
            angle=.115*sin(p*3)*jump
            y=149-1.6*z-5*jump
            for j in (-1,1):
                tx=80+j*20*z;ty=y+angle*(tx-80)
                oval(d,tx,ty+4,4*z,4*z,K);oval(d,tx,ty+4,2*z,2*z,G)
            for wd,col in [(6,K),(3,R)]:
                path(d,[(80+t*z,y+t*angle-(4 if abs(t)>29 else 0)) for t in (-35,-28,28,35)],col,wd)
            for j in range(3):
                f=(3*u+j/3)%1
                path(back,[(21+12*f,118+10*j),(35+12*f,118+10*j)],A if j%2 else W,2)
            glitter(d,u-.26,[(120,128),(129,141),(138,121)])
    elif k=='ribbon':
        if z>.12:
            x=r+16*z;y=m-9*z
            for wd,c in [(4,K),(2,G)]:path(d,[(r,m),(x,y)],c,wd)
            for j in reversed(range(55)):
                t=j/55;rad=z*(14+11*t)
                def curl(v):
                    phi=v*2.52*tau-p*3
                    return x+(125-x)*min(1,v*5)+sin(phi)*rad*sin(min(1,v*4)*pi/2),y-24*z*v+cos(phi)*rad*sin(min(1,v*4)*pi/2)
                path(d,[curl(t),curl((j+1)/55)],(R,PN,G,A,PU)[int(j/8)%5],max(1,round((6-t*4)*z)))
            glitter(d,u-.27,[(131,108),(148,61),(107,31)])
    elif k=='fan':
        if z>.1:
            x=r+4;y=m-20*z;path(d,[(r,m),(x,y)],NV,5);path(d,[(r,m),(x,y)],LI,2)
            oval(d,x,y,15*z,15*z,W,NV,2)
            oval(d,x,y,12*z,12*z,'#c8f5ff',BL)
            for j in range(3):
                phi=p*9+tau*j/3
                a0=x+7*z*cos(phi);b0=y+7*z*sin(phi)
                oval(d,a0,b0,4*z,4*z,A,TE)
            oval(d,x,y,4*z,4*z,G,K)
            if .224<u<.754:
                for i in range(3):
                    x0=93-12*((u*6+.33*i)%1);y0=77+i*4
                    path(d,[(x0,y0+2),(x0+4,y0),(x0+12,y0)],W,1)
    elif k=='rain':
        for j in (-1,1):
            x=80+j*51+3*sin(p*2+j);y=31+2*cos(p*2+j)
            if z>.06:
                cloud(d,x,y,z,LI if j<0 else W)
                if z>.8:
                    for side in (-1,1):rect(d,x+4*side,y,1,1.5,NV)
                    path(d,[(x-1,y+2),(x,y+3),(x+1,y+2)],K,1)
            for i in range(9):
                f=(u*3.6+i*.29)%1
                if H(u,.129,.246,.774,.879)<abs(2*f-1):continue
                xx=x-10+(i%3)*10+3*sin(f*5);yy=y+13+f*99
                if i%3:heart(back,xx,yy,4*sin(pi*f),R if i%2 else PU)
                else:star(back,xx,yy,5*sin(pi*f),G)
            if .25<u<.82:oval(back,x,147,11*abs(sin(4*p+j)),2,None,BL)
    elif k=='pancake' and z>.081:
        tx=r+18*z;ty=m-6*z
        path(d,[(r,m),(tx,ty)],K,5)
        path(d,[(r,m),(tx,ty)],'#876892',2)
        oval(d,tx,ty,14*z,5*z,NV,K,2)
        path(d,[(tx-9*z,ty+2),(tx+7*z,ty+2)],LI,2)
        fly=sin(pi*toss);x=tx-5*fly;y=ty-5*z-52*fly
        oval(d,x,y,12*z,5*z*(.26+.74*abs(cos(tau*toss))),CA,CO,2)
        oval(d,x,y-2*z,10*z,3*z*abs(cos(tau*toss)),G)
        if cos(tau*toss)>.34:rect(d,x-2,y-5,3*z,1.6*z,Y)
        glitter(d,u-.32,[(144,57),(130,27),(138,76)])
    elif k=='bee':
        f=E(u,.085,.362);escape=E(u,.658,.879)
        x=134-53*f+53*escape+w;y=28+38*f-41*escape+5*sin(p*4)*(1-f+escape)
        z*=1-.30*f*(1-escape)
        if z>.11:
            for j in (-1,1):
                oval(d,x+j*3*z,y-5*z,4*z,(3.2+1.7*sin(16*p))*z,W,NV)
            oval(d,x,y,7*z,5*z,G,K)
            rect(d,x+2*z,y,1.1*z,4*z,K);oval(d,x-4*z,y-1,z,z,K)
            rect(d,x-3*z,y+2*z,1.5*z,z,R)
        if .654<u<.903:
            for j in range(5):
                f=E(u,.654,.903)
                star(d,90+f*(20+j*9),74+f*(36-j*16),6*sin(pi*f),A if j%2 else W)
    if k in ('solo','fan','dandelion','cotton','ribbon','party','pancake','balloon') and z>.28:
        import arms
        arms.grip(d,r,m)
    put(behind,im)
    return behind

def frames(key):
    n=CLIPS[key][1]
    for i in range(n):yield draw(key,i/(n-1))
