"""Small, stationary toys for each of the three E1 resting poses."""
from math import sin,cos,pi,tau
from PIL import ImageDraw
import bigfun as b,chunky as c
from standing import span as H, pulse as P, star,heart,put,blank
from stunts import shark
from festive import snow,globe,penguin,rect,oval,RED,G,W,K,JADE,CR
CLIPS={k:(l,n,p,p,'action') for k,l,n,p in [
 ('fishhug','抱抱小鲨鱼',184,'seat'),('musicbox','企鹅八音盒',216,'cross'),('snowjar','抱膝看初雪',198,'knees')]}
PICK={'fishhug':.58,'musicbox':.47,'snowjar':.5}
def frame(k,t):
    p=CLIPS[k][2]
    im=c.sheet()
    a=H(t,.04,.24,.77,.93);z=H(t,.086,.254,.732,.899)
    wave=sin(tau*t*3);f='open' if a<.34 else 'soft' if a>.94 else 'half'
    if k=='fishhug':
        hug=H(t,.275,.47,.65,.809)
        x=42+2*wave;y=60-5*hug
        f='hug' if hug>.8 else f
        grips=b.actor(im,t,p,f,1.2*wave,1.6*hug,b.lap(x,y+2,10.4,a),flick=wave)
        if z>.1:
            put(im,shark(2*x,2*y,.9*z,2*max(0,wave),happy=hug>.4))
            for j in range(3):
                u=(t-.331-j*.087)/.28
                if 0<u<1:heart(ImageDraw.Draw(im),124+8*j,112-47*u,6*sin(pi*u),'#ff4287')
    elif k=='musicbox':
        x=42;y=63
        f='star' if .31<t<.54 else 'happy' if .55<t<.702 else f
        grips=b.actor(im,t,p,f,-.7*wave,-1.25*a,b.lap(x,y,11,a),flick=wave)
        if z>.1:
            d=ImageDraw.Draw(im)
            rect(d,84,126,23*z,10*z,CR,K,2);rect(d,84,124,20*z,6*z,RED)
            rect(d,84,119,22*z,3*z,JADE,K,2)
            oval(d,84,127,z*4,z*4,G,K)
            w=H(t,.2,.35,.663,.776)
            penguin(d,84+5*wave,116-10*w+1.6*cos(33*t),w,t)
            for j in (-1,1):
                u=(t*3+.24*j)%1
                star(d,84+j*(28+12*u),115-u*20,6*w*sin(pi*u),G)
    else:
        x=42+2.2*wave;y=55+1.15*wave
        grips=b.actor(im,t,p,'soft' if .42<t<.59 else 'right' if z>.4 else 'open',
                  1.2*wave,-1.15*a,b.lap(x,y+5,8,a),flick=-wave)
        d=ImageDraw.Draw(im)
        snow(d,t,z)
        if z>.1:globe(d,x*2,y*2,z*.96,t)
    if a>.37:c.grasp(im,grips)
    c.close_seams(im);out=c.sheet();c.stamp(out,im,0,1)
    return out
def frames(k):
    n=CLIPS[k][1]
    for i in range(n):yield frame(k,i/(n-1))
