"""Seasonal prop designs on the Ambitious Elf rig."""
from math import sin,cos,tau,pi
from PIL import ImageDraw
from standfun import q,path,oval,poly,rect,G,W,K,A,R,PN,BL,LI,Y,GR,TE,MG,OR,NV,CA,CO
from standing import star,heart,bean,ease as E,span as H,pulse as P,put,blank
from cards import cast,fit
from stunts import burst,actor
from elfhands import grip
from elf import perform
RED='#ed1747'; CR='#981236'; JADE='#00826b'; LIME='#4ae5a0'; SNOW='#dffeff'; ICE='#8ee4ff'
ROWS=[('parcel','礼盒蹦出企鹅',212,.473),('tree','点亮圣诞树',226,.607),
      ('snowglobe','摇摇水晶球',208,.528),('bells','铃铛合奏',174,.53),
      ('candycane','拐杖糖魔法',192,.523),('snowbuddy','滚个小雪人',229,.572)]
CLIPS={k:(l,n,'stand','stand','action') for k,l,n,_ in ROWS}
PICK={k:p for k,_,_,p in ROWS}
def flake(d,x,y,r,ang=0,c=W):
    if r<1:return
    for j in range(3):
        a=ang+j*pi/3
        path(d,[(x+r*cos(a),y+r*sin(a)),(x-r*cos(a),y-r*sin(a))],c,2 if r>4 else 1)
    oval(d,x,y,1,1,ICE)
def snow(d,t,amp=1):
    for i in range(19):
        # Leave space for the lateral drift and longest snowflake arms.
        # A flake on the border used to rescale the whole standing cel.
        f=(i*.217+t*1.44)%1;v=(12+i*17%22)
        x=(160-v if i%2 else v)+4*sin(f*tau+.4*i)
        y=f*135+11
        flake(d,x,y,(2.7+1.7*(i%3==1))*amp*sin(pi*f)**.72,t*4+i,W if i%2 else ICE)
def bow(d,x,y,z):
    for s in [-1,1]:
        poly(d,[(x,y),(x+8*s*z,y-8*z),(x+12*s*z,y-6*z),(x+11*s*z,y+1*z),(x,y+3*z)],K)
        poly(d,[(x+2*s*z,y),(x+8*s*z,y-6*z),(x+10*s*z,y-5*z),(x+9*s*z,y),(x+1*s*z,y+2*z)],RED)
        rect(d,x+s*8*z,y-4*z,2*z,z,PN)
    oval(d,x,y,4*z,4*z,CR,K);rect(d,x,y,2*z,2*z,RED)
def pine(d,x,y,z,t):
    if z<.06:return
    def shape(color,pts):poly(d,[(x+a*z,y+b*z) for a,b in pts],color)
    rect(d,x,y-4*z,6*z,5*z,CO,K,1)
    for i,(w,h,b) in enumerate([(22,27,-7),(17,25,-20),(12,23,-33)]):
        for qv,c in [(0,K),(2,TE),(4,JADE)]:
            shape(c,[(-w+qv,b-qv),(0,b-h+qv),(w-qv,b-qv),(7,b+2-qv),(0,b+3-qv),(-9,b+2-qv)])
        shape(LIME,[(0,b-h+3),(-w+6,b-4),(-6,b-5),(2,b-14)])
        for j in range(4):
            tx=x+(j-1.5)*(w*.395)*z
            ty=y+(b-6-abs(j-1.5)*1.7)*z
            oval(d,tx,ty,2.25*z,2.25*z,[G,R,ICE,PN][(i+j)%4],K if z>.62 else None)
            if cos(t*27+i*2+j*1.3)>.25:star(d,tx,ty,3*z,W)
    shape(G,[(0,-63),(2,-58),(9,-57),(4,-52),(5,-46),(0,-49),(-5,-46),(-4,-52),(-9,-57),(-2,-58)])
    star(d,x,y-54*z,z*(4+sin(t*31)*2),Y,W)
def globe(d,x,y,z,t):
    if z<.1:return
    oval(d,x,y,20*z,20*z,ICE,K,2)
    oval(d,x,y,17*z,17*z,'#197ca9')
    oval(d,x+3*z,y-1*z,14*z,14*z,'#55c6e8')
    pine(d,x,y+11*z,.43*z,t)
    for j in range(14):
        a=1.83*j+t*4
        r=(5+j%6*1.9)*z
        oval(d,x+cos(a)*r,y+sin(a+t*7)*r,z,z,W)
    oval(d,x,y+12*z,12*z,4*z,SNOW)
    path(d,[(x-14*z,y-6*z),(x-12*z,y-10*z),(x-8*z,y-13*z)],W,2)
    star(d,x+12*z,y-12*z,4.5*z,W)
    rect(d,x,y+18*z,16*z,5*z,RED,K,2)
    rect(d,x,y+20*z,14*z,z,G)
    oval(d,x,y+17*z,3*z,3*z,G,CR)
    oval(d,x,y+17*z,1.5*z,1.5*z,JADE)
    if z>.75:star(d,x-z,y+16*z,1.5*z,W)
def penguin(d,x,y,z,t):
    if z<.04:return
    for s in (-1,1):
        w=5*sin(t*36)
        path(d,[(x+s*7*z,y),(x+s*15*z,y+z*w)],K,max(1,round(5*z)))
        oval(d,x+s*5*z,y+10*z,4*z,2*z,OR,K)
    oval(d,x,y,10*z,11*z,NV,K,2)
    oval(d,x,y+4*z,7*z,6*z,W)
    for s in [-1,1]:
        oval(d,x+3*s*z,y-2*z,4*z,5*z,W)
        rect(d,x+3*s*z,y-2*z,z,z,K)
        rect(d,x+5*s*z,y+1*z,z,.6*z,PN)
    poly(d,[(x-3*z,y),(x+3*z,y),(x,y+3*z)],OR)
    poly(d,[(x-9*z,y-8*z),(x+1*z,y-19*z),(x+10*z,y-18*z),(x+7*z,y-14*z),(x+9*z,y-7*z)],RED)
    rect(d,x,y-8*z,10*z,2*z,W,K)
    oval(d,x+10*z,y-16*z,3*z,3*z,W,K)
def lid(x,y,z,t):
    f=H(t,.265,.424,.648,.759)
    return f,x+f*41*z,y-z*(9+10*f+10*sin(pi*f))
def present(d,x,y,z,t):
    if z<.04:return
    f,tx,ytop=lid(x,y,z,t)
    if f>.05:
        for j in range(5):oval(d,x+z*sin(j*2)*3,y-j*f*z*4,5*z,1.6*z,G,K)
        penguin(d,x,y-z*(6+f*14+1.8*sin(t*36)),z*f,t)
        for j in range(2):burst(d,x+(-1 if not j else 1)*20,y-24,(t-.32-j*.045)/.34,True,.89)
    rect(d,x,y+3*z,20*z,13*z,CR,K,2)
    rect(d,x-1*z,y+3*z,16*z,10*z,RED)
    rect(d,x,y+3*z,4*z,11*z,G)
    rect(d,x-1*z,y+3*z,z,11*z,Y)
    rect(d,tx,ytop,22*z,4*z,JADE,K,2)
    rect(d,tx,ytop-2*z,20*z,z,LIME)
    rect(d,tx,ytop,4*z,3*z,G)
    bow(d,tx,ytop-5*z,.8*z)
def bell(d,x,y,z,t):
    if z<.12:return
    # The handle ends inside the fist, even when the bell materialises.
    sway=sin(t*30)*2.25
    for w,c in [(6,K),(3,Y)]:
        path(d,[(x,y),(x+sway*z,y+12*z)],c,max(1,round(w*z)))
    x+=sway*z;y+=17*z
    def shape(c,xy):poly(d,[(x+i*z,y+j*z) for i,j in xy],c)
    oval(d,x+sway*1.7*z,y+9*z,3.6*z,4*z,OR,K,2)
    shape(K,[(-12,8),(-12,5),(-9,2),(-8,-5),(-5,-9),(0,-11),(5,-9),(8,-5),(9,2),(12,5),(12,8)])
    shape(OR,[(-10,6),(-7,2),(-6,-5),(-3,-8),(2,-8),(6,-5),(7,2),(10,6)])
    shape(G,[(-8,5),(-6,1),(-5,-5),(0,-8),(3,-5),(4,2),(7,5)])
    path(d,[(x-4*z,y+z),(x-3*z,y-3*z),(x-z,y-5*z)],Y,max(1,round(2*z)))
    rect(d,x,y+6*z,12*z,2*z,OR,K,1)
    rect(d,x-z,y+5*z,9*z,.6*z,Y)
    bow(d,x,y-8*z,.66*z)
def snowman(d,x,y,z,t):
    if z<.1:return
    for j in (-1,1):
        path(d,[(x+10*j*z,y-17*z),(x+20*j*z,y-27*z+4*z*sin(t*35+j))],CO,2)
    for r,dy in [(16,-16),(13,-39)]:
        oval(d,x,y+dy*z,r*z,r*z,ICE,K,2)
        oval(d,x-z,y+(dy-1)*z,(r-3)*z,(r-3)*z,W)
    for j in (-1,1):
        oval(d,x+4*j*z,y-40*z,1.4*z,1.8*z,K)
        oval(d,x+7*j*z,y-37*z,1.3*z,.7*z,PN)
        oval(d,x,y+(-16+j*4)*z,1.5*z,1.5*z,K)
    poly(d,[(x-z,y-38*z),(x+10*z,y-37*z),(x-z,y-35*z)],OR)
    rect(d,x,y-28*z,12*z,3*z,RED,K)
    path(d,[(x-5*z,y-27*z),(x-14*z,y-17*z),(x-18*z,y-19*z)],RED,round(4*z))
    rect(d,x,y-54*z,9*z,6*z,NV,K)
    rect(d,x,y-49*z,14*z,2*z,K)
    rect(d,x,y-53*z,8*z,1*z,R)
    star(d,x+5*z,y-54*z,3*z,G)
def frame(k,t):
    a=H(t,.012,.185,.81,.978);z=H(t,.055,.222,.759,.927)
    h=sin(tau*t*4);sh=sin(tau*t*3);sw=cos(tau*t*3)
    f='open' if a<.55 else 'glee' if .426<t<.71 else 'right'
    x,y=81,106
    if k=='parcel':
        y=116+1.2*h
        free,tx,top=lid(x,y,z,t)
        lift=H(t,.195,.265,.759,.827)
        edge=8+9*z
        grips=[(x-edge,y+2),(x+edge+free*8,y+2+(top-y)*lift)]
        f='surprise' if .325<t<.453 else 'glee' if .455<t<.75 else 'open'
    elif k=='snowglobe':
        x=81+4.3*sh*z;y=102+2*h+3*(1-z)
        edge=8+6.5*z
        grips=[(x-edge,y+9),(x+edge,y+9)]
        f='closed' if .37<t<.498 else 'glee' if .49<t<.725 else 'open'
    elif k=='bells':
        grips=[(53+2.4*sw,89+9*h),(109+2.4*sw,89-9*h)]
    elif k=='candycane':
        grips=[(65+4*sw,101+4*sh),(110+5*sw,90+7*h)]
    elif k=='tree':
        grips=[(70-3*h,99+3*sw),(111+3*sw,93+4*h)]
    else:
        # Reach out as the snowman grows, then pat his brim twice.
        pat=P(t,.314,.14)+P(t,.537,.138)
        grips=[(63+3*sw,108-6*pat),(112+2*pat,95+7*pat+13*(1-z))]
    im,points=perform(k,t,lambda: actor('elf',t,f,grips,a,-1.75*sh*z,1.75*h*z,-1.8*sh*z,1.7*a))
    d=ImageDraw.Draw(im)
    if k in ('snowglobe','snowbuddy','candycane'):snow(d,t,z)
    if k in ('snowglobe','parcel'):
        (globe if k=='snowglobe' else present)(d,x,y,z,t)
        if z>.06:
            for j,pt in enumerate(points):grip(im,j,pt)
    elif k=='tree':
        pine(d,130,151,z,t)
        xx,yy=points[1]
        if z>.12:
            # A comet of lights travels from her fingertip to the star.
            for j in range(4):
                u=(t*3.8+j*.25)%1
                star(d,xx+4+u*(126-xx),yy+(151-54*z-yy)*u-6*sin(pi*u),
                     z*(1+2*sin(pi*u)),Y if j%2 else W)
            grip(im,1,(xx,yy),'point')
        burst(d,129,94,(t-.17)/.312,True)
        for j in (-1,1):star(d,130+16*j,81-6*cos(t*23+j),4*z,G)
        snow(d,t,z*.76)
    elif k=='snowbuddy':
        snowman(d,131,152,z,t)
        heart(d,133,78+5*h,z*(6+sh),RED)
        if z>.1:grip(im,1,points[1],'wave' if pat<.25 else 'rest')
    elif k=='bells':
        for j,(xx,yy) in enumerate(points):
            bell(d,xx,yy,z,t+j*.2)
            if z>.05:
                grip(im,j,(xx,yy))
                for l in (0,1):
                    u=(t*4+j*.5+l*.41)%1
                    tx=xx+(1 if j else -1)*(15+u*8)
                    ty=yy-11-26*u
                    r=3*z*sin(pi*u)
                    if r>1:
                        path(d,[(tx,ty),(tx,ty-8),(tx+4,ty-6)],NV,2)
                        oval(d,tx-2,ty,r,.8*r,RED if j else JADE,K)
    else:
        x,y=points[1]
        if z>.1:
            track=[(x-4*z,y+15*z),(x+7*z,y-17*z),(x+10*z,y-22*z),(x+16*z,y-23*z),(x+20*z,y-19*z),(x+20*z,y-13*z)]
            for w,c in [(10,K),(7,W)]:path(d,track,c,max(1,round(w*z)))
            for l in range(5):
                u=l/5; x0=x-4*z+u*11*z;y0=y+15*z-32*z*u
                path(d,[(x0-2*z,y0-1*z),(x0+3*z,y0+3*z)],RED,max(1,round(3*z)))
            path(d,[(x+9*z,y-19*z),(x+14*z,y-25*z)],RED,max(1,round(3*z)))
            path(d,[(x+17*z,y-17*z),(x+23*z,y-19*z)],RED,max(1,round(3*z)))
            bow(d,x+6*z,y-10*z,.65*z);grip(im,1,(x,y))
            for l in range(3):burst(d,133,46,(t-.21-l*.17)/.22,True)
    return fit(im)
def frames(k):
    n=CLIPS[k][1]
    for i in range(n):
        yield cast('elf').render('stand',0) if i in (0,n-1) else frame(k,i/(n-1))
