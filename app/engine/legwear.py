"""Leg and shoe cels for the floor poses in the supplied 160 px wardrobe.

The ankle is the pivot. Stocking seams follow the shin; the shoe rolls out
independently and its sole stays on the support line during a foot plant.
"""
from functools import lru_cache
from math import hypot
from PIL import Image, ImageDraw
from arms import disk, mix, shift, stroke

# Source cuts: first shoe row, ankle centres, stocking radius, outline and fabric.
CUTS = {
    'elf':         (132, (71,89), 7, '#13021b', '#2e6342'),
    'heartseeker': (134, (70,90), 7, '#1b0222', '#8c356b'),
    'star':        (130, (71,90), 6, '#190225', '#592d6e'),
    'crimson':     (135, (72,89), 7, '#1c0222', '#f5e2d5'),
    'firecracker': (134, (71,90), 8, '#15041a', '#bc0a1e'),
    'clove':       (134, (68,90), 6, '#0d0417', '#2c273f'),
}


def point(x,y):
    return round(x),round(y)


class Legwear:
    def __init__(self,name,layers):
        self.name=name
        cut,self.centres,self.radius,self.ink,self.cloth=CUTS[name]
        self.front=[]
        for side,x in zip('LR',self.centres):
            # Keep each original asymmetric toe, trim and buckle, including
            # the tiny butterfly sneaker laces. Don't mirror the front view.
            self.front.append(layers['leg'+side].crop((x-16,cut,x+17,154)))
        self.cut=cut

    def stocking(self,d,a,b,side,shin=True):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        if length<2:return
        def at(t,offset=0):
            x,y=mix(a,b,t)
            return point(x+dy*offset/length,y-dx*offset/length)
        def seam(c,x0,x1,width=1,start=0,end=1):
            d.line((at(start,x0),at(end,x1)),c,width)
        if self.name=='elf':
            # The two red stripes run *along* the dark green stocking.
            # Keep green gutters visible even on the short flexed knee.
            sign=1 if side==0 else -1
            stroke(d,at(0,-sign),at(1,-sign),1,'#dc0c41')
            seam('#bc0b3b',3*sign,3*sign,2,.04,.96)
        elif self.name=='heartseeker':
            # Fishnet diamonds preserve their spacing on longer shins.
            panels=max(1,round(length/9))
            for i in range(panels):
                for sign in (-1,1):
                    seam('#5b1a45',-4*sign,4*sign,2,i/panels,(i+1)/panels)
        elif self.name=='crimson':
            seam('#ad9492',0,0,1)
            if shin:
                d.polygon([at(0,-4),at(0,4),at(.26)],'#251a3b')
                d.polygon([at(0,-2),at(0,2),at(.14)],'#fccdbb')
                for sign in (-1,1):
                    seam('#ebc35c',sign*5,0,2,.06,.27)
                disk(d,at(.26),1,'#fdeca3')
        elif self.name=='firecracker':
            seam('#fc232b',-2,-2,4,0,.59)
            seam('#fc232b',2,2,2,.08,.48)
        elif self.name=='clove':
            for t,off in ((.08,1),(.51,-1)):
                if length*(1-t)<6:continue
                x,y=at(t,off)
                for j in (-1,1):
                    d.polygon([(x,y),(x+3*j,y-2),(x+2*j,y),(x+2*j,y+2)],'#7f4abd')
                d.point((x,y),'#756491')
        # Star Guardian wears solid violet stockings up to the winged cuff.

    def draw(self,im,key,j,fold):
        hip,knee,ankle,turn=key
        u=abs(turn)
        # Give the far toe a visible silhouette under the near calf. The
        # offset drops to zero at the start and end of a forward-facing step.
        ankle=shift(ankle,(3 if j==0 else -4)*u)
        d=ImageDraw.Draw(im)
        r=self.radius
        # The thigh is tucked beneath the hem. Do not draw a stocking
        # over the skirt as the torso descends from the upright stance.
        root=mix(hip,knee,.85-.62*fold)
        stroke(d,root,knee,r,self.ink)
        stroke(d,root,knee,r-2,self.cloth)
        if fold>.5:self.stocking(d,root,knee,j,False)
        # Stop the calf inside the back of the cuff. A round knee-sized
        # cap here would protrude through the sole when the foot turns out.
        cuff=mix(ankle,knee,.13*u)
        stroke(d,knee,cuff,r,self.ink)
        stroke(d,knee,cuff,r-2,self.cloth)
        self.stocking(d,knee,cuff,j)
        x,y=point(*ankle)
        if u<.14:
            shoe=self.front[j]
            im.paste(shoe,(x-16,y+self.cut-136),shoe)
        else:
            shoe=self.profile(round(turn*32))
            im.paste(shoe,(x-24,y-16),shoe)

    @lru_cache(maxsize=512)
    def profile(self,angle):
        side=1 if angle>0 else -1
        u=abs(angle)/32
        ink=self.ink
        pic=Image.new('RGBA',(49,36))
        d=ImageDraw.Draw(pic)
        def pos(x,y):
            return point(24+side*x,16+y)
        def vertex(v):
            a,b,c,e=v
            return pos(a+(c-a)*u,b+(e-b)*u)
        def shape(color,*pts):
            d.polygon([vertex(p) for p in pts],color)
        def stripe(color,width,*pts):
            d.line([vertex(p) for p in pts],color,width,joint='curve')
        def stud(anchor,w,h,fill,border):
            cx,cy=vertex(anchor)
            d.rectangle((cx-w,cy-h,cx+w,cy+h),fill,border)
        # Toe break, heel and welt have separate trajectories. The original
        # short sneakers and the higher winter boots land at different heights.
        top,base,sole,edge={
            'elf':(-3,'#dc0c41','#433c4a','#94042e'),
            'heartseeker':(-2,'#ad134a','#4a0c2e','#fc5395'),
            'star':(-5,'#e4154e','#b9a3c3','#840331'),
            'crimson':(-2,'#f5e2d5','#352d52','#c3acab'),
            'firecracker':(-2,'#392c43','#392c43','#fcc32b'),
            'clove':(-2,'#ede5f3','#af9fc6','#c0aded'),
        }[self.name]
        shape(ink,(-7,top,-6,-6),(6,top,5,-9),(7,5,9,-5),(9,9,15,-4),
              (9,14,18,0),(7,16,18,5),(-7,16,15,7),(-9,14,-2,7),(-9,9,-5,5),(-7,5,-6,1))
        shape(base,(-5,top+1,-4,-5),(4,top+1,4,-7),(5,6,8,-3),(7,9,14,-2),
              (7,13,16,0),(5,14,16,4),(-6,14,14,5),(-7,13,-1,5),(-7,9,-3,4),(-5,6,-4,1))
        shape(sole,(-7,12,-2,3),(7,12,16,2),(6,14,15,5),(-6,14,0,5))
        if self.name=='elf':
            stripe(ink,1,(-7,12,-2,3),(-4,11,7,2),(4,11,14,1),(7,12,16,2))
            shape(edge,(-5,2,-4,-3),(5,2,4,-5),(5,7,7,0),(-6,8,-2,3))
            # Fur cuff folds around the ankle instead of following the toe.
            shape(ink,(-9,-3,-7,-5),(-5,-5,-4,-9),(7,-5,2,-10),(9,-3,5,-7),
                  (8,2,1,1),(4,4,-3,6),(-6,4,-7,5),(-9,1,-9,1))
            shape('#dbc9e5',(-7,-2,-6,-5),(-4,-3,-3,-7),(6,-3,1,-8),(7,-2,3,-7),
                  (6,1,-1,1),(3,2,-4,4),(-5,2,-6,3),(-7,0,-7,0))
            stripe('#fcf4fa',3,(-6,-1,-6,1),(-2,-2,-4,-3),(1,-1,-3,-4),(6,-2,0,-7))
            stud((0,5,5,-1),3,2,'#fcc52b','#541401')
        elif self.name=='heartseeker':
            stripe('#fccb2b',3,(-6,0,-3,1),(0,4,4,2),(6,0,3,-6))
            stripe(edge,2,(0,6,8,-2),(4,7,13,-1))
        elif self.name=='star':
            shape(ink,(-8,-5,-8,-6),(0,-7,-2,-10),(8,-5,6,-9),
                  (7,1,4,-2),(0,4,2,2),(-7,1,-6,5))
            shape('#faf2fa',(-6,-3,-6,-5),(0,-5,-2,-8),(6,-3,4,-7),
                  (5,0,3,-3),(0,2,1,0),(-5,0,-5,3))
            stripe('#faf2fa',4,(-6,10,3,2),(0,9,9,0),(6,10,14,0))
            x,y=vertex((0,1,4,-3))
            for r,c in [(4,'#532513'),(3,'#fbc54b'),(1,'#e4154e')]:
                d.polygon([(x,y-r-1),(x+r,y),(x,y+r+1),(x-r,y)],c)
        elif self.name=='crimson':
            stripe('#ad9492',2,(0,0,-1,-6),(1,4,4,-1))
            stripe(edge,2,(-5,4,-2,3),(0,2,2,-2),(5,4,5,-6))
            stripe('#ebc35c',2,(-7,11,-2,2),(0,11,9,1),(7,11,15,0))
            stud((0,1,4,-2),2,2,'#fdeca3','#ebc35c')
        elif self.name=='firecracker':
            stripe(ink,4,(-6,5,-2,4),(0,4,1,-2),(6,5,4,-6))
            stripe(edge,2,(-6,5,-2,4),(0,4,1,-2),(6,5,4,-6))
            stud((0,3,4,-2),3,2,edge,ink)
            stripe(edge,2,(-7,13,-2,3),(0,12,7,2),(7,13,16,2))
        elif self.name=='clove':
            shape('#d6d0e1',(-6,2,-4,-5),(0,0,1,-7),(5,3,7,-4),
                  (5,7,9,0),(-6,7,0,3))
            stripe('#5a4972',2,(-6,9,1,1),(0,8,8,0),(6,9,15,0))
            stripe('#faf9fb',2,(-6,10,1,3),(0,10,7,2),(6,10,15,2))
            stud((0,4,5,-2),3,2,'#f355a8','#21152a')
        return pic
