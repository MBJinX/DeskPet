"""Face cels registered on the 160 px indexed Clove master.

The original head is already tilted. Zero pose means the native angle,
including the original stepped highlights, ear and asymmetrical lashes.
"""
from math import sin,cos,radians
from functools import lru_cache
from PIL import Image,ImageDraw
import numpy as np
from cloveplates import CROWN,INDEX,PL
def blank(size=(160,160)):return Image.new('RGBA',size)
def pt(x,y):return round(x),round(y)
def put(im,v,x=0,y=0):im.paste(v,pt(x,y),v)
def line(d,p,c,w=1):d.line([pt(*u) for u in p],c,max(1,round(w)),joint='curve')
def poly(d,p,c):d.polygon([pt(*u) for u in p],c)
def box(d,x,y,dx,dy,c):d.rectangle((round(x),round(y),round(x+dx-1),round(y+dy-1)),c)
def oval(d,x,y,w,h,c):d.ellipse((*pt(x-w,y-h),*pt(x+w,y+h)),c)
def dot(d,x,y,r,c):oval(d,x,y,r,r,c)
K='#0d0417';BAR='#21152a';HAIR='#2c273f';DARK='#3b2f56';NAV='#413e85'
SK='#fcccb4';SH='#fca695';HI='#ffe3bd';P='#f972b8';HOT='#f62a6b';B='#7f4abd';W='#faf9fb'
L='#c0aded';MILK='#ede5f3';BLUE='#24b2e3';SUN='#f9ee0f';MINT='#6afada'
# Ranges trace the original outline. No redrawing of the open face.
EYES=[(50,[(61,71),(59,72),(58,72),(58,72),(56,73),(53,73),(55,74),(55,74),(56,74),(57,74),(57,74),(57,74),(58,74),(58,73),(59,72),(60,65)]),
      (45,[(90,97),(87,99),(85,100),(84,104),(84,102),(84,101),(85,101),(85,101),(85,101),(85,101),(85,101),(85,101),(85,101),(85,101),(86,101),(86,100),(88,93)])]
CORNERS=[(67,58),(92,54)]
def inclination(deg):
    # Positive rotation adds to the reference's existing 7-degree lean.
    # Round only the moving head, never the untouched master.
    return round(max(-7.5,min(6,deg*(.53 if deg>0 else .82)))*2)*.5
def pivot(x,y,deg):
    a=radians(inclination(deg))
    return pt(80+(x-80)*cos(a)+(y-76)*sin(a),76-(x-80)*sin(a)+(y-76)*cos(a))

def trace(d,j,mood,gaze):
    cx,cy=CORNERS[j];side=j*2-1
    y0,rows=EYES[j]
    def arc(points,color,width=1):
        line(d,[(cx+u*side,cy+v-round(u*side*.13))for u,v in points],color,width)
    if mood in ('open','surprise','left','right','pout'):
        if not gaze:return
        # Shift just the iris group, inside the original aperture. Square
        # reflections remain a piece of the iris, and move by whole pixels.
        for y,(l,r) in enumerate(rows,y0):
            if y<y0+2:continue
            main=[x for x in range(l,r+1) if INDEX[y,x] in (11,12,19,26,27)]
            if len(main)<2:continue
            low,high=min(main),max(main)
            white=MILK if y<y0+5 else W
            left,right=low,high
            while left>l and INDEX[y,left-1] in (4,24,37,38):left-=1
            while right<r and INDEX[y,right+1] in (4,24,37,38):right+=1
            for x in range(left,right+1):
                u=x-gaze
                if low<=u<=high:d.point((x,y),tuple(int(k) for k in PL[INDEX[y,u]]))
                elif low<=x<=high:d.point((x,y),white)
        return
    # Only the lash and iris mask changes during a blink.
    for y,(l,r) in enumerate(rows,y0):
        if y==55 and j==0:
            d.line((l,y,56,y),K);l=57
        if y==48 and j==1:
            d.line((101,y,r,y),K);r=100
        d.line((l,y,r,y),SK)
    if mood=='starry':
        dot(d,cx,cy,8,K);dot(d,cx,cy,6.5,'#033447')
        for i in range(-6,7):
            w=round(4.5*(1-abs(i)/6)**2);d.line((cx-w,cy+i,cx+w,cy+i),SUN)
        box(d,cx-1,cy-1,3,3,W);return
    if mood in ('glee','laugh'):
        arc([(-7,2),(-5,0),(-2,-2),(2,-2),(5,0),(7,3)],K,2)
        arc([(-5,-1),(-2,-3),(2,-3),(5,-1),(8,2)],K,2)
        arc([(4,-2),(7,0),(10,-1)],'#9a2ba0',2)
        arc([(6,1),(9,1),(11,0)],K,1);return
    if mood=='squeeze':
        arc([(6,-4),(-4,0),(6,4)],K,3);return
    if mood=='closed':
        arc([(-7,0),(-5,2),(-1,3),(3,3),(6,2),(8,0)],K,2)
        arc([(6,2),(9,2),(10,1)],K)
        arc([(7,1),(9,0),(10,-1)],'#9a2ba0',2);return
    if mood in ('soft','half','low'):
        depth={'soft':-5,'half':-2,'low':1}[mood]
        top=cy+depth
        # The original pupil is occluded from the top down by the lid.
        for y,(l,r) in enumerate(rows,y0):
            for x in range(l,r+1):
                if y>top+round(((x-cx)/8)**2*1.75-(x-cx)*.14) and abs(x-cx)<=8:
                    d.point((x,y),tuple(int(k) for k in PL[INDEX[y,x]]))
        arc([(-7,depth+2),(-4,depth),(-1,depth),(4,depth),(7,depth+2),(8,depth+3)],K,3)
        arc([(5,depth-1),(9,depth+1),(11,depth)],'#9a2ba0',2)
        arc([(7,depth+2),(10,depth+2),(11,depth+1)],K,1)

def lips(d,style):
    if style in ('cat','grin','soft'):return
    # Clean the nine-pixel W before inserting a different mouth.
    d.rectangle((77,64,85,67),SK)
    if style in ('oh','sip','blow'):
        tile=('.###.','#rrr#','#rpp#','.###.')
    elif style=='pout':tile=('..###..','.##.##.','##...##')
    elif style=='chew':tile=('#.....#','##.#.##','.#####.')
    elif style=='kiss':tile=('###.','..##','.##.','###.')
    elif style in ('laugh','delight'):tile=('#...#...#','#########','.#wrrrr#.','.#rpppr#.','..#php#..','...###...')
    else:tile=('#.......#','##..#..##','.#######.','..##.##..')
    palette={'#':K,'r':'#862342','p':'#fa6796','h':'#ffd3e3','w':W}
    for v,row in enumerate(tile):
        for p,key in enumerate(row):
            if key in palette:
                q=p-len(row)//2;d.point((81+q,65+v-int(q>=3)),palette[key])

@lru_cache(144)
def expression(mood,warm,style,gaze):
    face=CROWN.copy();d=ImageDraw.Draw(face)
    for j in (0,1):
        local=mood
        if mood in ('wink','winkl'):local='glee' if j==int(mood=='wink') else 'open'
        if local not in ('open','surprise') or gaze:
            trace(d,j,local,{'left':-1,'right':1}.get(mood,gaze))
    if mood=='pout':
        for (x,y),s in zip(((68,44),(87,41)),(-1,1)):
            line(d,[(x-s*2,y),(x-s*5,y+3)],K,2)
    if warm:
        # Enrich the original hatching only. Keep the dots on the nose.
        for x,y in ((65,69),(97,65)):
            for a in range(x-5,x+6):
                for b in range(y-2,y+2):
                    if INDEX[b,a]==2 and abs(a-x)+abs(b-y)<6:
                        d.point((a,b),('#ffb39e','#ffa093','#ff918b')[warm-1])
    lips(d,style)
    return face
@lru_cache(60)
def headmap(pitch):
    # Shadows and the front fringe follow the skull, lids and lips stay
    # registered on whole pixel spans so tiny features never disintegrate.
    deg=inclination(pitch*.5)
    a=radians(deg);x0,y0=80,76
    yy,xx=np.indices((91,160))
    x=np.rint(x0+(xx-x0)*cos(a)-(yy-y0)*sin(a)).astype(int)
    y=np.rint(y0+(xx-x0)*sin(a)+(yy-y0)*cos(a)).astype(int)
    for u,v,r,h in ((81,66,5,3),(68,58,8,6),(92,54,8,6)):
        q,z=pivot(u,v,pitch*.5)
        ax=abs(xx-q);ay=abs(yy-z)
        weight=np.clip(np.minimum((r+3-ax)/3,(h+3-ay)/3),0,1)
        x=np.rint(x+(xx+u-q-x)*weight).astype(int)
        y=np.rint(y+(yy+v-z-y)*weight).astype(int)
    return y.clip(0,90),x.clip(0,159)
@lru_cache(500)
def head(pitch,mood,warm,style,ear,eye_shift=0):
    original=expression(mood,warm,style,eye_shift)
    if not pitch:return original
    return Image.fromarray(np.asarray(original)[headmap(pitch)])
