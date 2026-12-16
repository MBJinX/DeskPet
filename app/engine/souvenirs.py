"""Original pocket performances, one per resting posture in each wardrobe."""
from contextlib import nullcontext
from math import cos, sin, tau, pi
import seated as floor
from sitfun import Scene, Pen, GOLD, W, K, PINK, MINT, INDIGO, LEAF, rise, bump
from standing import span
import cards, floorpack, pocket

# Primary / shadow / highlight, followed by the three titles.
THEMES={
    'classic':('#27dcff','#2851c7','#fff252','拧紧小齿轮','电弧围巾','放飞发条鸟'),
    'chunky':('#74ebff','#3457c9','#ff6ba8','拼出像素心','方糖下落','小方块弹跳'),
    'elf':('#fc455e','#1b916c','#e5ffff','摇响驯鹿铃','接住初雪','雪橇送礼'),
    'heartseeker':('#ff6898','#bd2158','#ffdf82','玫瑰绽放','花瓣心雨','心信飞吻'),
    'star':('#ffe47a','#724cce','#ff8dd8','掌心小星系','连成星座','放飞流星'),
    'crimson':('#ffce55','#a61947','#fff5dc','捧起冠军杯','金色彩带雨','冠军旗迎风'),
    'firecracker':('#fa3f35','#89172f','#ffd84a','醒狮点头','灯会祈福','舞动小金龙'),
    'clove':('#d98bff','#6643c6','#67ffe4','晶茧化蝶','蝶影星河','指尖放蝶'),
}
PICK={'keepsake':.52,'wish':.50,'send-off':.51}


def listing_for_build(skin):
    return {k:(label,n,pose,pose,'action') for k,pose,label,n in zip(
        PICK,('cross','knees','side'),THEMES[skin][3:],(204,216,224))}


def dressed(skin):
    if skin=='classic':return nullcontext()
    if skin=='chunky':return pocket.dressed(skin)
    return floorpack.dressed(skin)


def token(name,p,t):
    col,shade,light=THEMES[name][:3]
    if name=='classic':
        for j in range(8):
            a=j*tau/8+t
            p.oval(shade,8*cos(a),8*sin(a),2.8)
        p.oval(col,0,0,8);p.oval(shade,0,0,4);p.dot(light,0,0,2)
    elif name=='chunky':
        p.box(shade,-8,-8,8,8,2)
        p.box(col,-6,-6,6,5,1,edge=None)
        p.heart(0,0,5,light);p.dot(W,-5,-5,1)
    elif name=='elf':
        p.oval(light,0,1,9,8)
        p.oval(GOLD,0,1,7,6,edge=None)
        p.path(shade,2,(-7,1),(7,1));p.dot(K,0,4,1)
        for side in (-1,1):p.oval(col,side*4,-7,5,3)
        p.dot(W,-3,-2,2)
    elif name=='heartseeker':
        for i in range(6):
            a=i*tau/6+t*.35
            p.oval(col,5*cos(a),5*sin(a),5)
        p.oval(shade,0,0,5);p.heart(0,0,4,light)
    elif name=='star':
        p.oval(shade,0,0,9);p.oval(col,-1,-1,7,edge=None)
        p.path(K,4,(-13,4),(-5,4),(8,0),(13,-5))
        p.path(light,2,(-13,4),(-5,4),(8,0),(13,-5))
        p.star(-3,-4,3,W)
    elif name=='crimson':
        for side in (-1,1):
            p.oval(col,7*side,-3,5,5)
            p.oval(shade,8*side,-3,2,2)
        p.box(col,-2,2,2,9)
        p.poly(col,(-9,-9),(9,-9),(6,1),(0,5),(-6,1))
        p.box(shade,-7,8,7,11);p.star(0,-3,4,light)
    elif name=='firecracker':
        p.oval(col,0,1,10,8)
        for side in (-1,1):
            p.oval(light,side*6,-4,6)
            p.oval(W,side*6,-3,4)
            p.dot(K,side*6,-3,2)
        p.oval(shade,0,4,6,2+sin(3*t));p.dot(light,0,-9,3)
    else:
        width=2+9*abs(cos(3*t))
        for side in (-1,1):
            p.oval(col,side*width*.54,-4,width*.53,7)
            p.oval(shade,side*width*.44,4,width*.4,4)
            p.dot(light,side*width*.67,-5,2)
        p.path(K,2,(0,-5),(0,5))
        for side in (-1,1):p.path(K,1,(0,-3),(side*3,-9))


def held(sc,name,u,a,g):
    col,shade,light=THEMES[name][:3]
    wave=sin(4*a)*g
    x,y=81+3*wave,125-g*9-abs(wave)*3
    sc.pair(g,(x-13,y+6),(x+13,y+6))
    p=Pen(sc.h,x,y,g)
    if name=='heartseeker':
        p.path(LEAF,3,(0,9),(0,-7))
        for j in (-1,1):p.poly(MINT,(0,4),(10*j,-2),(8*j,4))
        y-=7
    elif name=='clove':
        split=rise(u,.24,.48)
        for j in (-1,1):p.poly(shade,(0,11),(j*8,4),(j*7,-4),(j*13*split,-12),(0,0))
        y-=12*split
    elif name=='chunky':
        for j in (-1,1):
            tile=Pen(sc.h,x+19*j,y-12*abs(sin(a*2)),g*.56)
            token(name,tile,a)
    elif name=='star':
        for j in (-1,1):
            Pen(sc.h,x+21*cos(2*a)*j,y+10*sin(2*a)*j,g).star(0,0,5,light)
    elif name=='elf':
        for j in (-1,1):
            p.path(shade,3,(j*8,7),(j*18,-7),(j*14,-14))
            p.path(shade,2,(j*18,-7),(j*23,-10))
    elif name=='classic':
        token(name,Pen(sc.h,x+14,y-7,g*.64),-a*4)
    if name=='crimson':y-=5*g
    angle=wave*(.45 if name in ('elf','firecracker') else .13)
    token(name,Pen(sc.h,x,y,g*1.2,angle),a*2)
    for j in (-1,1):
        Pen(sc.f,x+22*j,y-10+wave*3*j,g).star(0,0,3+2*abs(wave),light)
    return sc.end('happy' if .34<u<.68 else 'open',wave,1.5*wave,flick=wave)


def wish(sc,name,u,a,g):
    col,shade,light=THEMES[name][:3]
    hand=111+4*sin(3*a)*g,101+3*sin(2*a)*g
    sc.reach(1,g,hand,arc=3)
    points=[]
    for j in range(12):
        z=(u*1.56+j/12)%1
        width=45+19*sin(pi*z)
        x=80+width*cos(tau*z)
        y=71+50*sin(tau*z)
        if name in ('elf','crimson','heartseeker','chunky'):
            x=15+(j*37)%128+6*sin(2*a+j)
            y=12+128*z
        if name=='firecracker':
            x=17+(j*23)%126;y=143-129*z
        if name=='clove':
            x=81+56*cos(tau*z);y=66+43*sin(tau*z*2)
        size=g*sin(pi*z)
        points.append((x,y))
        p=Pen(sc.b if 36<x<126 and y>29 else sc.f,x,y,size,a+j)
        if name=='elf':
            for n in range(3):p.path('#57bfff',2,(-6*cos(n*pi/3),-6*sin(n*pi/3)),(6*cos(n*pi/3),6*sin(n*pi/3)))
            p.dot(W,0,0,2)
        elif name=='heartseeker':p.heart(0,0,6,col)
        elif name=='firecracker':
            p.oval(col,0,0,6,7);p.box(light,-3,-7,3,-5);p.path(light,2,(0,4),(0,10))
        elif name=='crimson':p.poly(col if j%2 else shade,(-2,-6),(2,-4),(1,6),(-2,4))
        elif name=='clove':token(name,Pen(p.d,x,y,size*.62),a+j)
        elif name=='chunky':p.box(col if j%2 else light,-4,-4,4,4,1)
        else:p.star(0,0,6,col)
    if name in ('star','classic') and g>.2:
        for j in range(11):
            if j%4:sc.b.line((points[j],points[j+1]),shade if name=='star' else col,1)
    Pen(sc.f,*hand,g).star(1,-7,6,light)
    return sc.end('wink' if .44<u<.6 else 'right' if g>.4 else 'open',2*g,-g,flick=sin(a)*g)


def release(sc,name,u,a,g):
    col,shade,light=THEMES[name][:3]
    t=rise(u,.19,.82)
    x=107+30*sin(pi*t)
    y=113-66*sin(pi*t)**2
    sc.reach(1,g,(105,113-12*sin(pi*t)),arc=4)
    if name=='chunky':y=123-44*abs(sin(3*pi*t))
    if name=='crimson':
        p=Pen(sc.h,105,113,g,.18*sin(a*3))
        p.path(K,3,(0,12),(0,-45))
        p.poly(shade,(0,-44),(19,-41+sin(a*3)*4),(35,-45),(33,-24),(18,-20+sin(a*3)*4),(0,-24))
        p.star(15,-32,7,col)
    elif name=='firecracker':
        for j in range(9,0,-1):
            angle=pi*t-j*.11
            dx=107+28*sin(angle)
            dy=113-66*sin(angle)**2+6*sin(4*a-j*.7)
            p=Pen(sc.h,dx,dy,g)
            p.oval(col,0,0,5);p.dot(light,0,-1,3)
    elif name=='heartseeker':
        p=Pen(sc.h,109,114,g,.12)
        p.box(W,-14,-10,14,9);p.poly('#ffc6dd',(-13,-9),(0,1),(13,-9));p.heart(0,1,4,col)
    elif name=='elf':
        p=Pen(sc.h,x,y+7,g)
        p.path(shade,3,(-13,6),(13,6),(16,2));p.box(col,-11,-4,10,4);p.path(light,2,(0,-5),(0,4))
    if name=='classic':
        for j in (-1,1):
            p=Pen(sc.h,x,y,g)
            p.poly(light,(0,0),(j*16,-10*sin(a*8)),(j*10,4))
    if name!='crimson':
        token(name,Pen(sc.h,x,y,g*(.7 if name=='elf' else 1),.24*sin(2*a)),a)
    for j in range(4):
        Pen(sc.f,x-11-j*5,y+15+6*sin(5*a+j),g).star(0,0,4-j*.65,light)
    return sc.end('right' if g>.3 else 'open',g*3,-sin(pi*t)*2,flick=g*sin(2*a))


def frames_for(skin,key):
    _,n,pose,_,_=listing_for_build(skin)[key]
    base=pocket.rest(pose) if skin=='chunky' else floor.frame(pose,0)
    draw={'keepsake':held,'wish':wish,'send-off':release}[key]
    for i in range(n):
        if i in (0,n-1):
            yield base
            continue
        u=i/(n-1)
        yield cards.clean_card(draw(Scene(pose,u),skin,u,tau*u,span(u,.035,.23,.78,.97)))
