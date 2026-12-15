"""Head choreography. Four discrete headings, independent hair, cheeks,
ears and expressions. Main cels use the supplied character's exact tile maps.
The far side has the long fringe, while the near ear carries two gold studs.
"""
from math import sin,cos,radians,pi
from functools import lru_cache
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFilter
import standing as st
import chunky, balance
K='#0e0422'; B='#006dfc'; N='#022e7d'; C='#00fafd'
G='#fdd20b'; P='#fc2373'; S='#fccdb6'; R='#ff7c82'; W='#fffcff'
def m(a,b,f):return a+(b-a)*f
def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def E(x,a,b):return smooth((x-a)/(b-a))
def keys(x,vals):
    for (p,v),(q,w) in zip(vals,vals[1:]):
        if x<=q:return m(v,w,min(1,max(0,(x-p)/(q-p))))
    return vals[-1][1]
def blank():return Image.new('RGBA',(160,160))
def put(im,p,dx=0,dy=0):im.paste(p,(round(dx),round(dy)),p)
def flip(im):return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
def inkoutline(img,ink,r=1):
    mask=img.getchannel('A').filter(ImageFilter.MaxFilter(2*r+1))
    out=Image.new('RGBA',img.size);out.paste(ink,(0,0,*img.size),mask);put(out,img)
    return out
BASE=Path(__file__).parent/'angles'
PALETTE=json.loads((BASE/'palette.json').read_text('utf-8'))
def name(b):return 'chunky' if b else 'classic'
def colors(b):return {k:'#'+v for k,v in PALETTE[name(b)].items()}
@lru_cache(None)
def tiles(big,view):
    return (BASE/(name(big)+'_'+view+'.txt')).read_text(encoding='utf8').splitlines()
def cel(big,view,select):
    # Compile a layer directly from pixel cells at their original pixel pitch.
    rows=tiles(big,view);n=len(rows);im=Image.new('RGBA',(n,n))
    pal=colors(big);d=ImageDraw.Draw(im)
    for y,row in enumerate(rows):
        for x,k in enumerate(row):
            if k!='.' and select(x,y,k): d.point((x,y),pal[k])
    return im
def upscale(img,b):
    return img.resize((160,160),0) if b else img

@lru_cache(None)
def front(big,mood='open'):
    if big:
        return chunky.head(dict(blink='closed',glad='soft',look='right',left='left',open='open').get(mood,'open')).copy()
    return balance.align(st.rig().faces[dict(blink='closed',glad='glee',look='right',left='left',open='open').get(mood,'open')])

def brush(im,b,forward=0):
    p=colors(b);d=ImageDraw.Draw(im)
    def coord(x,y):
        if b:
            # A frontal turn retains the taller chunky fringe and lower eyes.
            return (round((40+(x-80)*(.576+.052*forward))),round((y-7)*(.535+.063*forward)+5))
        return (round(x),round(y))
    def plane(k,points):
        d.polygon([coord(x,y) for x,y in points],p[k])
    def pen(k,points,w=2):
        d.line([coord(x,y) for x,y in points],p[k],max(1,round(w/(b+1))),joint='curve')
    return coord,plane,pen

@lru_cache(None)
def back(b):
    def keep(x,y,k):
        if b:return y<=33 or (y<=35 and (x<27 or 32<x<47)) or (y<=39 and 35<=x<=44)
        return y<=61 or (y<=64 and (x<57 or 71<=x<=88 or x>=103)) or (y<=72 and 73<=x<=86)
    im=cel(b,'back',keep)
    return upscale(im,b)

def strand(im,b,amount=1):
    # Long lock which hangs over the tattoo side. Only visible from that side.
    xy,plane,pen=brush(im,b)
    edge=Image.new('RGBA',im.size)
    _,plane,pen=brush(edge,b)
    tip=40+amount*32
    x=86-5*amount
    def shape(pts):return [(u+x,35+(v-35)*(tip-35)/37) for u,v in pts]
    plane('d',shape([(-3,30),(12,30),(17,36),(17,50),(12,64),(4,72),(1,72),(4,63),(-2,50),(-2,42),(-7,35)]))
    plane('b',shape([(-5,32),(13,30),(13,46),(9,59),(6,65),(7,58),(1,48),(0,40)]))
    plane('a',shape([(-1,34),(9,35),(11,43),(10,48),(6,43),(2,40)]))
    border=inkoutline(edge,colors(b)['k'],1 if b else 2)
    # The root is part of the temple, with ink only on the hanging edge.
    put(im,border.crop((0,xy(0,43)[1],im.width,im.height)),0,xy(0,43)[1])
    put(im,edge)
    _,plane,pen=brush(im,b)
    plane('b',[(x,34),(x+12,30),(x+17,29),(x+10,37),(x+3,39)])

@lru_cache(None)
def side(b,right,mood):
    def keep(x,y,k):
        if b:return y<=33 or (y<=37 and x<=46) or (38<=y<=39 and 38<=x<=43)
        return y<=61 or (y<=68 and x<=92) or (y<=72 and (x<=58 or 73<=x<=83))
    im=cel(b,'profile',keep);p=colors(b)
    d=ImageDraw.Draw(im)
    if mood in ('blink','glad'):
        if not b:
            for y in range(44,59):
                for x in range(61,77):
                    if tiles(b,'profile')[y][x] in 'ekiw':d.point((x,y),p['s'])
            d.line([(62,51),(64,53),(70,53),(74,50)] if mood=='blink' else [(62,53),(65,50),(71,50),(74,53)],p['k'],3,joint='curve')
        else:
            d.rectangle((32,24,37,31),p['s'])
            d.line([(32,28),(33,29),(36,29),(37,28)] if mood=='blink' else [(32,29),(33,28),(36,28),(37,29)],p['k'],1)
    if right:
        # Her other ear has no earrings.
        if b:
            d.rectangle((46,30,51,34),p['d'])
        else:
            d.rectangle((87,56,96,63),p['d'])
        strand(im,b)
        im=flip(im)
    return upscale(im,b)

@lru_cache(None)
def head(deg,b,mood='open'):
    if b:raise ValueError("Seated sprites never face away")
    if deg==0:return front(0,mood)
    if abs(deg)==90:return side(0,deg>0,mood)
    if abs(deg)==180:return back(0)
    raise ValueError("No in-between headings")
