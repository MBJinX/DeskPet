"""Playful wardrobe-specific variations on the portable and ledge acts."""
from math import sin, cos, tau, pi
from PIL import ImageDraw
import cards, chunky, clove, clovebody, pocket, showtime, standfun, stunts
from sitfun import Pen, W, K, GOLD, SKY, MINT, PINK
from standing import span, ease, pulse
from souvenirs import THEMES, token

PICK={**standfun.PICK,**showtime.PICK,**stunts.PICK,**cards.PICK}
PATHS={**cards.PATHS,**stunts.PATHS}


def listing_for_build(skin):
    if skin=='elf':
        return {k:(title,*showtime.CLIPS[k][1:]) for k,title in
                [('shoulder','肩上小鲨放雪花'),('powpow','圣诞糖果大暴走')]}
    home='seat' if skin=='chunky' else 'stand'
    items={}
    if skin=='chunky':
        for k,(title,n,*_) in standfun.CLIPS.items():
            items[k]=(title,n,home,home,'action')
    edge=cards.listing('classic')
    for k in ('fire','fire-left','parachute','jump-up','jump-down','ride'):
        if skin=='clove' and k in clove.CLIPS:continue
        name={'fire':'向右撒星','fire-left':'向左撒星','ride':'方糖飞毯巡游','parachute':'彩伞飘降',
              'jump-up':'向右摘星','jump-down':'向左蹦跳'}[k]
        if skin=='clove':name=name.replace('撒星','放蝶').replace('彩伞','蝶伞')
        items[k]=(name,*edge[k][1:])
    for k,title in [('fishbones','星光喷泉'),('chomp','小精灵吃糖'),('orb','弹力方糖'),
                    ('skyhop','追逃小星星'),('spring','弹簧急刹'),('vault','飞越小伙伴'),
                    ('shoulder','肩头小伙伴'),('powpow','糖果大暴走')]:
        if skin=='clove' and k in clove.CLIPS:continue
        specs=showtime.CLIPS if k in showtime.CLIPS else stunts.listing('classic')
        items[k]=(title,specs[k][1],home,home,'action')
    return items


class PocketProps:
    elbows=((64,114),(102,114))
    palms=((57,126),(112,126))

    def __init__(self,key,u):
        self.key,self.u=key,u

    def assemble(self,dx,dy,hx,hy,ch,feet,hands,face,phase,g,spread,pull,armPath=None):
        im=chunky.sheet()
        a=tau*self.u
        moving=span(self.u,.026,.19,.78,.96)
        right=(119,106+3*sin(a*3))
        left=(49,108-3*sin(a*3))
        if self.key in ('cotton','dandelion','solo'):
            near=span(self.u,.17,.36,.64,.81)
            right=(116-22*near,110-15*near)
        if self.key=='catpaw':left=(60,97+4*sin(3*a));right=(110,96-4*sin(3*a))
        if self.key=='basket':right=(117,100)
        if self.key=='pancake':right=(113,108-12*(pulse(self.u,.17,.2)+pulse(self.u,.68,.17)))
        if self.key=='shades':right=(112,77)
        if armPath:
            left,right=(armPath[0][1],armPath[1][1])
        arms=[pocket.reach(j,moving,end) for j,end in enumerate((left,right))]
        pts=pocket.body(im,'seat',face,dx,dy,phase,spread,arms,lift=max(0,-feet[0][1]*.13))
        return pocket.finish(im),[(round(x*2),round(y*2+2)) for x,y in pts]


def draw(skin,key,i,n,pose):
    u=i/(n-1)
    a=tau*u
    g=span(u,.025,.18,.81,.976)
    swing=sin(a*3)*g
    main,dark,light=THEMES[skin][:3]
    edge=pose=='ledge'
    direction=-1 if key in ('fire-left','jump-down') else 1
    height=0
    if key in ('spring','skyhop','vault','jump-up','jump-down'):
        height=abs(sin(a*(1 if key=='vault' else 1.5)))*g
    left=(49,100+5*swing-15*height)
    right=(113,100-5*swing-15*height)
    if key.startswith('fire'):
        if direction<0:left=(48,92+4*swing)
        else:right=(117,92+4*swing)
    if key=='parachute':left,right=(49,76),(116,74)
    if key in ('chomp','fishbones','orb','powpow'):right=(103,109+4*swing)
    mood='wink' if .39<u<.5 else 'happy' if g>.5 else 'open'
    if skin=='chunky':
        stage=chunky.sheet()
        goals=[pocket.reach(j,g,pt) for j,pt in enumerate((left,right))]
        pocket.body(stage,pose,mood,2*swing,-2*height,a*2,swing,goals,kick=2*swing,lift=.9*height)
        im=pocket.finish(stage)
    else:
        goals=[clovebody.hand(*pt,g,'present') for pt in (left,right)]
        feet=tuple((sign*3*height,-4*height,12*height*sign) for sign in (-1,1))
        im=clovebody.body(int(edge),1.6*swing,-1.7*height,4*swing,
                          'glee' if mood=='happy' else mood,hands=goals,feet=feet)[0]
    if key in ('parachute','ride','vault','spring','skyhop','jump-up','jump-down'):
        z=1-g*(.34 if key=='parachute' else .31 if key=='ride' else .18)
        im=cards.fit(im,z,(80,80),(80+6*swing,80+20*g-27*height))
    d=ImageDraw.Draw(im)
    if key=='ride':
        p=Pen(d,80+6*swing,143-4*abs(swing),g)
        p.poly(main,(-48,-7),(-38,-4),(37,-4),(49,-9),(41,2),(31,6),(-32,6),(-43,2))
        p.path(dark,3,(-39,1),(38,1))
        for j in range(5):p.star(-25+j*13,0,3,light)
    elif key=='parachute':
        p=Pen(d,80+5*swing,38+4*swing,g)
        for sign in (-1,1):
            p.path(dark,2,(sign*52,0),(sign*24,57))
        for j,color in enumerate((dark,main,light,main,dark)):
            x=-52+j*21
            p.poly(color,(0,-24),(x,-14+abs(j-2)*4),(x,1),(x+10,-4),(x+21,1),(x+21,-13+abs(j-2)*4))
        p.star(0,-12,7,W)
    elif key in ('fire','fire-left','fishbones','powpow'):
        for j in range(7):
            z=(u*2.4+j/7)%1
            x=82+direction*(30+30*z)
            y=96-58*sin(pi*z*.73)+9*sin(a+j)
            size=g*sin(pi*z)
            p=Pen(d,x,y,.66*size,.2*sin(a))
            if key=='powpow':
                p.oval((PINK,GOLD,MINT)[j%3],0,0,7)
                p.path(W,2,(-4,0),(0,-4),(4,0),(0,4))
            elif key=='fishbones':p.star(0,0,10,main if j%2 else light)
            else:token(skin,p,a+j)
    elif key in ('chomp','orb','shoulder'):
        x=128+5*swing
        y=89-10*g if key=='shoulder' else 126-45*abs(sin(3*a))*g
        p=Pen(d,x,y,1.35*g,.12*swing)
        token(skin,p,a)
        if key=='chomp':
            z=(u*3)%1
            Pen(d,x-24*(1-z),y+5*sin(pi*z),g*(1-z*z)).oval(GOLD,0,0,6)
        elif key=='shoulder':
            for j in range(4):
                z=(u*2+j/4)%1
                Pen(d,x+9*cos(tau*z),y-12-29*z,g*sin(pi*z)).star(0,0,5,light)
    else:
        x=80+(47 if key!='vault' else 62*cos(a))*direction
        y=136 if key=='vault' else 51+15*swing
        token(skin,Pen(d,x,y,g*.95),a)
        for j in range(3):Pen(d,x-11*j*direction,y+10+5*sin(a+j),g).star(0,0,4-j,light)
    return cards.fit(im)


def frames_for(skin,key):
    _,n,pose,_,_=listing_for_build(skin)[key]
    if skin=='elf':base=cards.cast('elf').neutral
    elif skin=='chunky':base=pocket.rest(pose)
    else:base=clove.neutral(pose)
    for i in range(n):
        if i in (0,n-1):yield base;continue
        if skin=='elf':im=cards.fit(getattr(showtime,key)(i,skin))
        elif key in standfun.CLIPS:
            u=i/(n-1)
            im=cards.fit(standfun.draw(key,u,PocketProps(key,u)))
        else:im=draw(skin,key,i,n,pose)
        yield cards.clean_card(im)
