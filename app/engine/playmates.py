"""Clockwork racers and one unruly shooting star.
The 2D shapes share the protagonist's palette and integer pixel grid.
"""
from math import sin,cos,pi,tau
from PIL import Image,ImageDraw
from standing import blank,star,heart,put,ease as E,span as H,pulse as P
from standfun import q,rect,oval,path,poly,K,G,Y,R,PN,W,A,NV,LI,OR,GR,MG,TE,BL
D='#472048'; PINK='#df277a'; MUL='#9a1656'; COB='#2d427f'; TEAL='#0879a3'; BERRY='#ba1849'

def racer(s,i,hug=False):
    """Twisting brass key, running wheels, independently bouncing passenger."""
    ice=s=='elf'
    out=Image.new('RGBA',(60,50));d=ImageDraw.Draw(out)
    w=tau*i/18; i=round(i)
    c0,c1,c2=('#9d1238','#ff2854','#ff9588') if ice else ('#6f1962','#fa319c','#fcadce')
    y=20-round(sin(w)*.9);x=25
    if not hug:
        # A gold key oscillates behind the body.
        path(d,[(36,28),(42,28),(47,17)],K,5)
        path(d,[(36,28),(42,28),(47,17)],G,2)
        for j in (-1,1):
            z=1.8+2.5*abs(cos(w))
            oval(d,47+j*(z-.2),15,z+1,5,G,D,1)
            if z>2.75:oval(d,47+j*(z-.2),15,z-2,2,D)
            rect(d,46+j*(z-.2),13,1,.5,W)
        for a in (13,38):
            oval(d,a,40,7,7,NV,K,2);oval(d,a,40,4.2,4.2,TEAL)
            oval(d,a,40,2.4,2.4,A)
            rect(d,a+3.4*cos(w),40+3.4*sin(w),1,1,W)
    if ice:
        # The scarf streams behind the wheels.
        poly(d,[(28,23),(41,22),(45,19),(46,23),(43,27),(32,29)],K)
        path(d,[(29,24),(41,24),(44,22)],'#f1294f',3)
        oval(d,25,y+5,13,13,NV,K,2)
        oval(d,25,y+9,9,8,'#d5efff')
        oval(d,x,y-5,11.5,11.5,NV,K,2)
        oval(d,x-1,y-4,9,8,W)
        rect(d,x+7,y-4,2,2,'#b7d5ff')
        rect(d,x,y+4,9.5,2.3,BERRY,K)
        rect(d,x,y+3,8,1,'#fa1943')
        for j in (-1,1):
            oval(d,x+j*10,y-5,3.5,5,c1,K)
            rect(d,x-1+10*j,y-7,1,1,c2)
        oval(d,x,y-13,11,5,TE,K,2)
        rect(d,x,y-12,9,2,'#33c79b')
        rect(d,x,y-10,11,2,W,D,1)
        oval(d,x+4,y-17,3,2.5,'#fff7da',D)
        for j in (-1,1):
            if hug or i%77 in range(51,55):path(d,[(x+j*4-2,y-3),(x+j*4,y-5),(x+j*4+1,y-4)],K,1)
            else:oval(d,x+j*4,y-4,1,2,K)
            rect(d,x+j*6,y-1,1.2,.5,'#ff9098')
        poly(d,[(x-3,y-2),(x+3,y-2),(x,y+1)],'#e88621')
    else:
        for j in (-1,1):
            oval(d,x+j*12,y-7,5,6,'#6a3662',K,2)
            oval(d,x+j*12,y-7,3,3,'#ffa276')
        oval(d,x,y+6,9,10,PINK,K,2)
        rect(d,x,y+5,4,4,'#ffdd9e')
        oval(d,x,y-7,12.8,10.8,'#82475d',K,2)
        path(d,[(x-7,y-15),(x-2,y-15),(x+1,y-12),(x+5,y-16),(x+9,y-11)],'#ca7058',2)
        oval(d,x-5,y-7,5,6,'#ffcc96')
        oval(d,x+5,y-7,5,6,'#ffcc96')
        oval(d,x,y-2,9,4,'#ffdfac')
        if not hug and i%77 not in range(51,55):
            for j in (-1,1):
                oval(d,x+5*j,y-8,1.5,2.3,D)
                d.point((x+5*j,y-9),W)
        else:
            for j in (-1,1):path(d,[(x+5*j-2,y-7),(x+5*j,y-9),(x+5*j+2,y-7)],K,2)
        for j in (-1,1):rect(d,x+j*8,y-4,1,.6,'#ff8265')
        rect(d,x,y-4,1,.6,'#b45c46')
        path(d,[(x-3,y-2),(x-1,y),(x+2,y),(x+4,y-2)],D,1)
        if i%36<14 or hug:rect(d,x,y-1,1,.5,'#fa5265')
        # Two small brass cymbals clap on the beat.
        for j in (-1,1):
            o=(3+6*(1+sin(w))*.5)*j
            path(d,[(x+8*j,y+6),(x+o,y+9)],K,6)
            path(d,[(x+8*j,y+6),(x+o,y+9)],'#bb596c',3)
            oval(d,x+o,y+9,2.5,5,G,D,1)
            rect(d,x+o-1,y+7,.7,1.5,'#fff9bc')
    if not hug:
        poly(d,[(2,30),(9,28),(11,32),(38,32),(41,28),(48,28),(46,38),(6,38)],K)
        rect(d,25,34,19,2,c0)
        path(d,[(5,31),(10,34),(39,34),(44,31)],c1,3)
        rect(d,12,33,4,1,c2)
        for x in (20,26,32):path(d,[(x-1,33),(x+1,34),(x-1,35)],Y)
        rect(d,5,33,2,2,'#fbcc3c',K)
        rect(d,5,32,1,1,W)
    else:
        for j in (-1,1):oval(d,25+j*6,y+15,4,3,'#ffbd57' if ice else '#f7b291',K,1)
    return out

def starling(d,x,y,t,z=1,ice=False,blink=False):
    if z<.13:return
    flap=3.3*sin(t*.49)
    def draw(c,pts):poly(d,[(x+u*z,y+v*z) for u,v in pts],c)
    for j in (-1,1):
        draw(K,[(j*a,b) for a,b in [(6,-1),(13,-3),(17,-7+flap),(19,-6+flap),(19,-2+flap),(16,2+flap*.43),(17,3),(14,6),(7,6)]])
        draw('#b4eafa',[(j*a,b) for a,b in [(8,0),(14,-2),(17,-5+flap),(17,-2+flap),(14,2),(15,3),(12,5),(7,5)]])
        draw(W,[(j*a,b) for a,b in [(8,0),(14,-2),(17,-5+flap),(17,-3+flap),(14,0),(9,2)]])
    edge=[(0,-13),(5,-5),(13,-4),(13,-1),(8,4),(9,12),(6,12),(0,9),(-6,12),(-9,12),(-8,4),(-13,-1),(-13,-4),(-5,-5)]
    draw(D,edge)
    draw('#409ab9' if ice else '#ee8126',[(a*.87,b*.87) for a,b in edge])
    draw('#80f6ff' if ice else '#ffda29',[(a*.76,b*.76-1) for a,b in edge])
    draw(W,[(-8,-2),(-3,-3),(0,-9),(0,-5),(-2,-1)])
    if z>.47:
        for j in (-1,1):
            xx=x+j*4*z
            if blink:path(d,[(xx-1.6,y+1),(xx,y-.6),(xx+1.6,y+1)],K,1)
            else:oval(d,xx,y+.5,z,z*1.35,K)
            rect(d,x+6*z*j,y+3*z,z,.65*z,'#fb7176')
        path(d,[(x-1,y+3),(x,y+4),(x+1,y+3)],D,1)
