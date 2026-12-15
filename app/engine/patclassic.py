"""Seated touch reactions. Each one stays in its own resting pose."""
from math import sin,cos,tau,pi
from PIL import ImageDraw
import seated as s
from standfun import q,path,oval,poly,flower,floating,glitter,chick,K,W,Y,G,R,PN,GR,MG,TE,A,PU
CLIPS={'pet-'+pose:(label,n,pose,pose,'action') for pose,label,n in (
    ('cross','摸头冒小花',146),('knees','摸头缩成团',135),('side','摸头招小鸟',164))}
PICK={'pet-cross':.538,'pet-knees':.412,'pet-side':.567}
def frames(k):
    _,n,pose,_,_=CLIPS[k]
    for i in range(n):
        t=i/(n-1);p=t*tau;a=s.span(t,.009,.19,.704,.979)
        rub=sin(2.6*p)*a;bob=(.5+.5*cos(5*p))*a
        if i in (0,n-1):
            yield s.frame(pose,0);continue
        cross=pose=='cross'; knees=pose=='knees'
        x=1.5*rub-a; y=1.7*a+2*bob
        mood=('happy' if cross else 'closed' if knees else 'giggle') if .14<t<.78 else s.blink(i,round(.835*n),2)
        if cross and .359<t<.665: mood='laugh'
        if knees and .483<t<.666:mood='happy'
        if pose=='side' and .655<t<.888:mood='right'
        im=s.compose(pose,face=mood,wave=2*p,breath=-.8*sin(2*p),sway=x,nod=y,
            flick=2*rub,cup=.84*a if cross else .95*a if not knees else 0,
            squeeze=2.4*a if knees else 0,hug=.35*a if knees else 0)
        d=ImageDraw.Draw(im); xx=77+x-(6 if pose=='side' else 0);yy=28+y+(0 if cross else 4)
        if cross:
            b=s.span(t,.09,.315,.677,.861);z=s.span(t,.247,.433,.679,.832)
            bx=xx+3*rub;by=yy-1-13*b
            if b>.08:
                for wd,col in ((5,K),(2,GR)):path(d,[(xx,yy+3),(xx,yy-3*b),(bx,by)],col,wd)
                for j in (-1,1):
                    poly(d,[(xx,yy),(xx+j*6*b,yy-8*b),(xx+j*12*b,yy-8*b),(xx+j*8*b,yy-2*b)],TE)
                    oval(d,xx+j*6*b,yy-4*b,3*b,1.5*b,MG)
                if z>.09:flower(d,bx,by,.73*z,.21*rub)
            glitter(d,t-.251,[(56,29),(98,26),(125,66)])
            floating(d,(t-.31)/.449,32,81,-11,-30,R)
        elif knees:
            for j in (-1,1):
                f=(t-.1-(1+j)*.083)/.492
                floating(d,f,81+j*49,77,8*j,-32,R)
                floating(d,f-.46,81+j*42,96,9*j,-26,PU)
            z=s.span(t,.17,.328,.628,.814)
            if z>.1:
                for j in (-1,1):
                    cx=xx+j*12;cy=yy+1
                    oval(d,cx,cy-5*z,11*z,6*z,R,K,2)
                    oval(d,cx,cy-6*z,6*z,3*z,PN)
                oval(d,xx,yy-4*z,6*z,6*z,G,K,2)
        else:
            land=s.curve(t,.04,.302);go=s.curve(t,.649,.919)
            bx=xx+51*(1-land)+58*go
            by=yy-7+18*(1-land)+12*go-12*sin(pi*(land+go))
            chick(d,bx,by,t*1.6,s.span(t,.041,.197,.788,.922),True)
            for j in range(2):floating(d,(t-.178-j*.332)/.345,116,77,13,-25,R)
        yield im
