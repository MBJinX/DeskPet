"""Two small pixel sets for the offline animation player."""
from PIL import Image, ImageDraw
from math import sin,cos,pi
from pathlib import Path
import random
def scene(night=False,width=320):
    gap=width-320
    random.seed(722)
    pic=Image.new('RGB',(width,208))
    d=ImageDraw.Draw(pic)
    def c(day,moon):return '#'+(moon if night else day)
    def box(x,y,w,h,color):
        d.rectangle((x,y,x+w-1,y+h-1),color)
    def bar(x,y,w,color):box(x,y,w,1,color)
    def spark(x,y,z,color):
        bar(x-z,y,2*z+1,color)
        box(x,y-z,1,z*2+1,color)
        if z>2:box(x-1,y-1,3,3,color)
    def grad(y,z,col1,col2,n):
        a,b=bytes.fromhex(col1),bytes.fromhex(col2)
        for j in range(y,z):
            t=round((j-y)/(z-y-1)*n)/n
            bar(0,j,width,tuple(round(r*(1-t)+s*t) for r,s in zip(a,b)))
    grad(0,94,*(['393267','926ca2'] if night else ['8fccf8','daf6fc']),14)
    grad(94,151,*(['926ca2','f498a8'] if night else ['daf6fc','fff0d4']),10)
    high=c('fffdf2','aa9ed8')
    mist=c('e0efff','826fae')
    deep=c('cee6ff','7266a1')
    if night:
        for _ in range(150):
            x=random.randrange(width);y=random.randrange(7,130)
            if random.randrange(4)==0: spark(x,y,1,random.choice(('#ebcefa','#fff4c3')))
            else:bar(x,y,1,random.choice(('#afb3f7','#fffbd4','#cb93d0')))
        sky=pic.copy()
        d.ellipse((249+gap,23,281+gap,55),'#ffea9f')
        cut=Image.new('1',pic.size)
        ImageDraw.Draw(cut).ellipse((257+gap,17,286+gap,48),1)
        pic.paste(sky,(0,0),cut)
        for x,y in [(41,42),(83,12),(230,31),(273,52),(202,9)]:spark(x,y,2,'#fff4b4')
    else:
        d.ellipse((247+gap,22,286+gap,61),'#fff9dd')
        d.ellipse((249+gap,24,284+gap,59),'#ffeb95')
        for y,x,w in [(32,258,5),(34,255,4),(39,253,2)]:bar(x+gap,y,w,'#fff8d0')
    def cloud(x,y,u):
        def pix(a,b,v,w,t):box(x+round(a*u),y+round(b*u),max(1,round(v*u)),max(1,round(w*u)),t)
        for a,b,w in [(0,1,87),(6,-2,76),(14,-5,62),(22,-8,46),(21,-12,21),(25,-15,15),(44,-13,17),(43,-19,13),(46,-22,7),(57,-10,9),(65,-6,6)]:
            pix(a,b,w,3-b,mist)
        for a,b,w in [(-6,-1,92),(6,-3,71),(11,-6,60),(22,-9,42),(20,-13,21),(24,-16,15),(41,-14,17),(43,-20,12),(46,-23,7),(56,-11,9),(61,-8,9)]:
            pix(a,b,w,-b,high)
        for a,b,w in [(5,5,59),(44,8,32),(-9,3,14),(88,1,5),(71,5,7),(-11,-4,9)]:pix(a,b,w,1,high)
        for a,b,w in [(23,-6,8),(31,-4,15),(44,-2,20),(60,-5,4),(53,-8,4),(19,-8,4)]:pix(a,b,w,2,mist)
    cloud(-33,53,1.08);cloud(35,66,.48);cloud(226+gap,66,.72);cloud(266+gap,54,1.26)
    cloud(-18,104,1.3);cloud(66,106,.52);cloud(179+gap,100,.69);cloud(260+gap,111,1.18)
    if gap:
        cloud(125+gap//3,72,.96);cloud(144+gap//5,115,1.1)
    for x,y,s in [(78,29,1),(61,39,2),(301,88,2),(249+gap,78,1),(29,75,1),(95,87,2)]:
        spark(x,y,s,c('fffef3','ffefbe'))
    # Gliding gulls.
    for x,y in [(50,81),(60,77),(66,83)]:
        hue=c('6299d4','dbc0eb')
        for j in range(3):bar(x+j*2,y+min(j,2-j),2,hue)
    for level in (0,1,2):
        col=[c('d0def3','8d78b0'),c('b2c9ea','635993'),c('96b4e2','484476')][level]
        light=[c('e5eafa','dd9ebc'),c('c4daf1','ffc6a9'),c('c7e0f5','ffdf9c')][level]
        x=-4
        while x<width:
            w=random.randint(8,23)
            y=random.randint(98+level*13,123+level*10)+round(max(0,12-abs(x-width/2)/10))
            if random.random()<.45:
                h=random.randint(3,8);box(x+2,y-h,w-6,h,col)
                if random.random()<.55:box(x+4,y-h-8,1,9,col)
            box(x,y,w,159-y,col)
            for tx in range(x+2,x+w-3,4):
                for ty in range(y+3,149,5):
                    if random.random()<(.26 if night else .65):box(tx,ty,2,3,light)
            x+=w+random.randrange(1,4)
    # Pane sill and warm maple desk.
    box(0,145,width,2,c('717bb4','333361'))
    box(0,147,width,3,c('fff9e2','ceb0d9'))
    box(0,150,width,6,c('e9b8c2','906f9c'))
    box(0,152,width,2,c('b7839d','53416a'))
    base=c('ffdfb7','9c7695');sheen=c('fff0cf','c094ae');edge=c('f5c39d','856687')
    box(0,154,width,54,base)
    for _ in range(63):
        x=random.randrange(width)
        y=random.randrange(155,208)
        bar(x,y,random.randrange(3,18),random.choice((sheen,edge)))
    for y in (166,191):
        bar(0,y,width,edge);bar(0,y+1,width,sheen)
    for x,y in ((72,154),(220,168),(112,193)):
        d.line((x,y,x+(x-width/2)//16,y+(13 if y!=168 else 22)),edge)
    # Cast shadows. Books and a tiny succulent.
    def shade(x,y,r,h):d.ellipse((x-r,y-h,x+r,y+h),c('d48e91','64476e'))
    outline=c('694e76','392e55')
    shade(24,169,31,4)
    for i,(x,y,w,col) in enumerate([(-4,161,49,'#f66f91'),(-5,154,44,'#65a4d9'),(-6,147,39,'#fdc64f')]):
        box(x,y,w,8,outline)
        box(x,y+1,w-2,6,col)
        box(x+1,y+2,w-4,4,c('fff7d8','f6c8c0'))
        bar(x+2,y+4,w-10,c('efc5b6','c999a0'))
        box(x+10,y+2,3,6,'#ff83a8')
    def leaf(x,y,dx,dy):
        col=c('37b48e','289c8f')
        d.line((x,y,x+dx,y+dy),outline,6)
        d.line((x,y,x+dx,y+dy),col,4)
        d.line((x-1,y,x+dx-1,y+dy),c('8bdca3','5ad1ad'),2)
    for v in [(-9,-9),(-1,-15),(7,-13),(11,-6),(-11,-3),(4,-6)]:
        leaf(17,133,*v)
    for x,y in [(8,119),(26,116)]:
        box(x-2,y-4,5,9,'#fffbed');box(x-4,y-2,9,5,'#fffbed');box(x-2,y-2,5,5,'#ffae30')
    box(6,132,22,6,outline);box(8,138,18,9,outline)
    box(8,133,18,3,c('ffaf8b','ec97ac'));box(10,138,14,7,c('fff7e1','ebc2c3'))
    box(13,141,2,2,outline);box(20,141,2,2,outline);bar(16,143,3,outline)
    # A glazed mug with a tiny pixel-heart.
    shade(300+gap,171,22,4)
    box(300+gap,145,15,18,outline);box(302+gap,147,11,14,'#ffc4ce');box(304+gap,149,7,10,outline);box(305+gap,151,5,6,c('d9afbb','8f7396'))
    box(273+gap,142,33,23,outline);box(275+gap,164,29,4,outline);box(278+gap,167,23,3,outline)
    box(275+gap,144,29,19,c('ff99b1','d879a3'));box(277+gap,163,25,3,c('ff99b1','d879a3'));box(280+gap,166,19,2,'#dd6083')
    box(275+gap,143,29,3,'#fff6ee');box(277+gap,147,2,12,'#ffd9d0')
    for j,row in enumerate(['.ww..ww.','wwwwwwww','wwwwwwww','.wwwwww.','..wwww..','...ww...']):
        for i,k in enumerate(row):
            if k=='w':box(282+gap+i*2,151+j*2,2,2,'#fff7dd')
    for j in (0,1):
        x=285+gap+j*10
        for i in range(8):bar(x+round(2*sin(i*.7)),137-i*2-j*4,2,c('fff6e1','f1c9da'));bar(x+round(2*sin(i*.7)),136-i*2-j*4,2,c('fff6e1','f1c9da'))
    for x,y in ((49,183),(258,183),(63,175),(227,197),(288,193)):
        spark(x,y,2,c('fff8e2','fbd0a3'))
    return pic
if __name__=='__main__':
    path=Path(__file__).parent
    for i,k in enumerate(('day','night')):
        im=scene(i);im.save(path/(k+'.png'))
        img=Image.open(path.parent/'keys'/'classic'/'butterfly.png')
        im.paste(img,(80,24),img);im.resize((960,624),0).save(path.parent/'check'/(k+'.png'))
