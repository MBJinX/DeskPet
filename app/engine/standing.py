"""Classic, 48 exposures/s. All distances are authored in the native 160-pixel grid.
Re-register the native layers once, keeping the eye and mouth drawings intact.
"""
import math, sys, balance
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent/'base'))
from motions import Standing
from acting import blank, curve as ease, span, pulse, heart, star, line, dot, expression
from cast_d import put
from math import sin, cos, pi, tau, radians

INK='#0e0422'; SKIN='#fccdb6'; LIGHT='#fff9f3'; ROSE='#ff427e'; AQUA='#00fafd'; GOLD='#fdd20b'
CLIPS={k:(label,count,'stand','stand','pose' if k=='stand' else 'action') for k,label,count in (
    ('stand','轻轻呼吸',288), ('pet','摸摸头',112), ('heart','送你颗心',126),
    ('braid','甩甩辫子',120), ('hello','挥手问好',112), ('wink','眨眼比耶',94),
    ('shy','捂脸偷看',134), ('pout','鼓脸跺脚',152), ('joy','开心跳跳',96),
    ('butterfly','蝴蝶停一下',202), ('snack','偷吃冰棒',176), ('dance','踩点小舞',176),
    ('stretch','伸懒腰',152), ('peek-around','左顾右盼',168),
    ('walk-left','向左走',144), ('walk-right','向右走',144), ('lift','拎起来',80)
)}

def unroll(t,keys):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if a<=t<=b: return x+(y-x)*ease(t,a,b)
    return keys[-1][1] if t>=keys[-1][0] else keys[0][1]

def rot(point,center,a):
    x,y=point[0]-center[0],point[1]-center[1]
    return center[0]+x*cos(a)+y*sin(a),center[1]-x*sin(a)+y*cos(a)

def blink(t,c):
    f=abs(t-c)
    return 'closed' if f<.024 else 'low' if f<.042 else 'half' if f<.059 else 'soft' if f<.079 else 'open'

Y,X=np.indices((160,160))
SAMPLE=Image.Resampling.NEAREST
def rgba(arr):
    return Image.fromarray(np.ascontiguousarray(arr,dtype='uint8'))

class Rig(Standing):
    def __init__(self):
        super().__init__()
        # Assign three isolated edge fragments to the seam they actually touch.
        for a,b,pts in [('armL','plaitL',[(62,89)]),('armR','plaitR',[(106,103)]),
                        ('plaitR','armR',[(94,81),(94,82),(94,83),(95,83)])]:
            for p in pts:
                self.layers[b].putpixel(p,self.layers[a].getpixel(p))
                self.layers[a].putpixel(p,(0,0,0,0))
        self.rows={key:np.array(v) for key,v in self.layers.items()}

        self.shoulders=[(72,85),(92,85)];self.elbows=[(69,96),(95,96)];self.palms=[(63,112),(101,112)]
        # Draw the hidden side seams of the shirt, waistband and trousers.
        chest=self.layers['chest'].copy()
        under=blank();d=ImageDraw.Draw(under)
        d.polygon([(73,80),(92,80),(93,97),(96,109),(97,116),(65,116),(68,105),(71,96)],INK)
        d.polygon([(73,82),(91,82),(91,94),(73,94)],'#2d2433')
        d.rectangle((75,96,89,100),SKIN)
        d.rectangle((72,101,91,105),'#342834')
        d.polygon([(70,108),(91,108),(94,110),(95,116),(67,116)],'#cd2169')
        put(under,chest)
        self.rows['coat']=np.array(under)
        self.faces['glee']=self.faces['closed'].copy()
        # Match the small cat smile and blush of the original cel.
        src=self.faces['open']
        for key in ('closed','soft','half','low','right','left','glee'):
            self.faces[key].paste(src.crop((80,65,92,73)),(80,65))
        for key in ('giggle','squeeze','blow','chew'):
            v=src.copy();put(v,expression('classic',key,self.art.getpixel((84,57))));self.faces[key]=v
        self.faces['bashful']=self.faces['glee'].copy()
        self.faces['peek']=self.faces['closed'].copy()
        self.faces['peek'].paste(src.crop((86,45,109,66)),(86,45))
        for key in ('bashful','peek','glee'):
            d=ImageDraw.Draw(self.faces[key])
            for x,y in ((70,72),(102,66)):
                for j in (-3,0,3):
                    d.line((x+j,y-2,x+j-1,y+1),'#ff6b85',2)
        self.faces['glee'].paste(self.faces['happy'].crop((60,49,80,69)),(60,49))
        self.faces['glee'].paste(self.faces['happy'].crop((86,46,108,65)),(86,46))
        for key in ('closed','bashful','peek','sleep','low','half','soft','glee','happy','laugh','wink','taunt','squeeze','giggle','chew'):
            # Clean the single dark edge at the outer corners left by the D1 eye mask.
            if key in ('closed','bashful','peek','sleep','glee','happy','laugh','taunt','squeeze','giggle'):
                ImageDraw.Draw(self.faces[key]).rectangle((62,66,64,68),SKIN)
            if key in ('closed','bashful','sleep','glee','happy','laugh','wink','squeeze','giggle'):
                ImageDraw.Draw(self.faces[key]).line((94,64,103,64),SKIN)

        import classicface
        classicface.refine(self.faces)
        self.faces['sip']=self.faces['closed'].copy()
        self.faces['sip'].paste(self.faces['blow'].crop((79,65,93,74)),(79,65))
        put(self.art,self.faces['open'])

    def braid(self,im,j,dx,dy,phase,amount,spread,pull):
        s=2*j-1
        # Inverse sample each destination row. First link follows the skull,
        # weights and curls follow later. Never displace four-row blocks.
        src=self.rows['plait'+'LR'[j]]
        v=np.arange(78,155,dtype=float)
        r=np.clip((v-80-dy)/55,0,1)
        lag=sin(phase-1.75) if j==0 else sin(phase-1.45)
        bend=amount*(np.sin(phase-1.6*r+j*.35)*2.65+1.28*np.sin(.5*phase-.9*r+j))
        lift=(amount*lag*.87 - abs(pull)*.25)
        src_y=np.rint(v-(dy*(1-r*.9)+r*lift)).astype(int)
        r=np.clip((src_y-80)/56,0,1)
        offset=np.rint(dx*(1-.86*r)+(bend+s*spread)*r+pull*r**1.45).astype(int)
        src_y=np.maximum(80,src_y)
        start=max(0,2+dy-1)
        # Rigid tip avoids shrinking the spiral as the braid swishes.
        arr=src[src_y[:,None],(np.arange(160)[None,:]-offset[:,None])%160].copy()
        arr[:start,:]=0
        if dy==0:arr[:2]=0
        put(im,rgba(arr),0,78)
    def legs(self,im,hx,hy,feet):
        for j,(dx,dy) in enumerate(feet):
            s=2*j-1
            src=self.rows['leg'+'LR'[j]]
            v=np.arange(117+hy,153+dy)
            r=np.clip((v-(117+hy))/max(1.,16+dy-hy),0,1)
            sy=np.where(r<1,np.round(117+r*16),v-dy).astype(int)
            offset=np.rint(hx*(1-r)+dx*r+s*max(0,-dy+hy*.6)*r*(1-r)).astype(int)
            rows=src[sy[:,None],(np.arange(160)[None,:]-offset[:,None])%160]
            put(im,rgba(rows),0,int(v[0]))

    def arm(self,im,j,angle,bend,ox,oy):
        """Transform each source sleeve once around its own pivot."""
        a,b=radians(angle),radians(bend)
        el,sh=self.elbows[j],self.shoulders[j]
        pt=rot(rot(self.palms[j],el,b),sh,a)
        if abs(angle)<.001 and abs(bend)<.001:
            put(im,self.layers['arm'+'LR'[j]],ox,oy)
            pt=self.palms[j]
        else:
            e=rot(el,sh,a)
            self.moving_sleeve(im,j,(e[0]+ox,e[1]+oy),(pt[0]+ox,pt[1]+oy),ox,oy)
        return round(pt[0])+ox,round(pt[1])+oy

    def moving_sleeve(self,im,j,elbow,palm,ox,oy):
        """Open the master sleeve from cuff to shoulder as the wrist lifts."""
        import arms
        sh = arms.shift(self.shoulders[j],ox,oy)
        rest = arms.shift(self.palms[j],ox,oy)
        elbow0 = arms.shift(self.elbows[j],ox,oy)
        reach = max(math.dist(palm,rest),math.dist(elbow,elbow0))
        if reach>=7:
            arms.sleeve(im,j,sh,elbow,palm)
            return
        # Keep the original ink on the portion that hasn't rotated yet.
        limit = round(oy+119-40*ease(reach,0,7))
        plate = self.layers['arm'+'LR'[j]]
        put(im,plate.crop((0,0,160,limit-oy)),ox,oy)
        if reach>.2:
            moving = blank()
            arms.sleeve(moving,j,sh,elbow,palm)
            put(im,moving.crop((0,limit,160,160)),0,limit)

    def render(self,key,t):
        # t is in seconds. Ease to the original still before returning control.
        n=CLIPS[key][1]; u=t*48/(n-1); p=tau*u
        if t<=0 or u>=.99999999: return balance.align(self.art)
        guard=span(u,0,.10,.88,1)
        phase=p*2
        amp=guard
        dx=dy=hx=hy=ch=spread=lift=0
        face='open'; feet=[(0,0),(0,0)]; hands=[(0,0),(0,0)]; pull=[0,0]; front=False
        if key=='stand':
            breath=sin(phase)+.19*sin(phase*2)
            sway=.43*sin(phase-.1)*guard
            hx=dx=sway
            dy=-1.29*breath; ch=-.8*breath
            face=blink(t,1.53) if t<3 else blink(t,4.63)
            hands=[(-2.5*sin(phase-.28)*guard-1.2*sway,1.2*sin(phase)*guard),
                   (2.4*sin(phase-.51)*guard-1.2*sway,.7*sin(phase)*guard)]
            hands=[(0,0),(0,0)]
            amp=.77*guard
        elif key=='peek-around':
            l=span(u,.03,.21,.32,.45);r=span(u,.47,.62,.76,.97)
            dx=-3*l+1.65*r; hx=dx*.65;dy=1.4*sin(phase);ch=.8*sin(phase)
            face='left' if .055<u<.41 else 'right' if .48<u<.85 else blink(t,1.56)
            hands=[(-7*r+4*l,0),(8*l-3*r,2*l)]
            feet=[(0,-2*r),(0,-2*l)]
        elif key=='pout':
            a=span(u,.03,.2,.75,.95)
            stomp=pulse(u,.26,.13)+pulse(u,.43,.13)
            recoil=pulse(u,.38,.08)+pulse(u,.55,.09)
            face='pout' if .13<u<.8 else blink(t,.34 if u<.5 else 2.58)
            dx=hx=-1.4*a; dy=(2.6+.9*sin(phase))*a+recoil; ch=hy=1.15*a+recoil
            hands=[(-14*a,-5*a),(14*a,5*a)]
            feet=[(0,0),(round(2*a),-6*stomp)]
            spread=2*a+recoil
        elif key in ('hello','wink','braid','butterfly'):
            if key=='hello':
                a=span(u,.025,.24,.73,.98)
                wob=sin((u-.235)*tau*5)*span(u,.18,.255,.70,.81)
                hands=[(-8*a,-1*a),(a*66+5*wob,76*a+14*wob)]
                face='wink' if .226<u<.48 else 'happy' if .48<=u<.77 else 'open'
                hx=dx=-2*a;dy=1.2*wob;ch=.65*wob
                feet=[(0,0),(2*a,-3*a)]
                spread=2*a
            if key=='wink':
                a=span(u,.01,.27,.72,.975)
                hands=[(-62*a,-79*a),(13*a,3*a)]
                face='taunt' if a>.86 else blink(t,.33)
                hx=-1.2*a;dx=-2*a;dy=1.5*a+1.3*float(pulse(u,.29,.26));ch=1.2*a
                feet=[(-2*a,-3*a),(0,0)]
            if key=='braid':
                a=span(u,.04,.24,.41,.75)
                b=unroll(u,[(0,0),(.18,1),(.33,7),(.45,19),(.56,10),(.68,-4),(.80,4),(.93,0),(1,0)])
                pull[0]=-b;pull[1]=2.3*sin(p*2)*guard
                dx=-2.3*a;dy=-sin(phase)*1.65;ch=hy=-sin(phase)
                hands=[(-18*a-1.55*b,-9*a-1.35*b),(7*a,-2*a)]
                face='left' if .07<u<.34 else 'wink' if .34<=u<.61 else 'glee' if .61<=u<.84 else 'open'
                feet=[(-a,-3*a),(0,0)]
            if key=='butterfly':
                a=span(u,.127,.356,.674,.94)
                hands=[(-6*a,0),(42*a,53*a+3*sin(p*3)*a)]
                dx=1.5*a;dy=1.28*sin(phase)+1.22*a;ch=.92*sin(phase);hx=a
                face='right' if .10<u<.4 or .61<u<.9 else 'glee' if .4<=u<=.61 else blink(t,3.86)
        elif key in ('pet','shy','heart','snack'):
            if key=='pet':
                a=span(u,.025,.192,.744,.99)
                rub=(sin((u-.1)*tau*2.32)*.94+.15)*a
                ch=1.3*a;hy=.95*a;dx=-a+1.95*rub;dy=(3.2+.9*cos(p*3))*a
                hands=[(-41*a-5*rub,-113*a),(42*a-4*rub,112*a)]
                hx=-a;spread=a
                face='glee' if .14<u<.82 else blink(t,.242 if u<.5 else 2.00)
            if key=='shy':
                a=span(u,.04,.254,.73,.98)
                peek=span(u,.395,.51,.628,.765)
                dx=hx=-1.7*a;dy=3.5*a-2.5*peek;ch=hy=1.6*a-.9*peek
                hands=[(-76*a,-115*a),(78*a-47*peek,111*a+21*peek)]
                face='peek' if peek>.34 else 'bashful' if a>.55 else 'open'
                feet=[(0,0),(a,-2*peek)]
            if key=='heart':
                a=span(u,.018,.275,.62,.89)
                cast=span(u,.35,.47,.565,.72)
                dx=-1.5*a;dy=2*a-3*cast;ch=hy=a-1.9*cast
                hands=[(-68*a-18*cast,152*a-136*cast),(68*a+18*cast,-152*a+136*cast)]
                face='glee' if .20<u<.36 else 'laugh' if .36<=u<.625 else 'wink' if .625<=u<.825 else 'open'
                spread=cast*3
            if key=='snack':
                a=span(u,.085,.35,.617,.9)
                bite=pulse(u,.34,.096)+.78*pulse(u,.516,.096)
                dy=1.5*a+3.2*bite;dx=a;hx=-a;ch=bite
                hands=[(-11*a,0),(72*a+12*sin(a*pi),-145*a-13*bite-10*ease(u,.402,.524)*a-17*span(u,.476,.532,.55,.59))]
                face='right' if .06<u<.277 else 'blow' if .277<=u<.38 or .495<=u<.558 else 'chew' if .38<=u<.496 else 'glee' if .54<=u<.8 else 'open'
        elif key=='stretch':
            a=span(u,.075,.34,.61,.91)
            yawn=pulse(u,.035,.21)+pulse(u,.743,.21)
            dx=hx=-1.5*sin(phase)*a
            ch=hy=-2.4*a+1.8*yawn;dy=-2.5*a+2.2*yawn
            hands=[(-97*a-8*a*sin(phase),-39*a),(99*a-8*a*sin(phase),39*a)]
            face='sleep' if .23<u<.61 else 'closed' if .095<u<.722 else 'soft' if .044<u<.807 else 'open'
            spread=2.1*a
        elif key=='joy':
            a=pulse(u,.097,.32)+.78*pulse(u,.484,.29)
            crouch=pulse(u,0,.205)+pulse(u,.334,.209)+.8*pulse(u,.70,.19)
            dy=3.3*crouch;ch=hy=2.5*crouch;lift=5.7*a
            hands=[(-88*a,-17*a),(89*a,18*a)]
            feet=[(-3*a,-4*a),(3*a,-6*a)]
            face='laugh' if a>.32 else 'happy' if .09<u<.83 else 'open'
            spread=5*a;pull=[-3*sin(phase)*guard,3*sin(phase)*guard]
        elif key=='dance':
            beat=4*p
            w=sin(beat)*guard;hop=sin(beat*2-pi/2)*guard
            hx=3.4*w;dx=2.35*sin(beat-.47)*guard;dy=1.76*hop;ch=hy=1.55*hop
            hands=[((-41-39*w)*guard,-54*guard-28*w),((40-39*w)*guard,54*guard-28*w)]
            feet=[(-3*abs(w),-5*max(0,-w)),(3*abs(w),-5*max(0,w))]
            face='wink' if .12<u<.31 else 'happy' if .31<=u<.66 else 'taunt' if .66<=u<.881 else 'open'
            spread=3*guard;phase=beat;pull=[-3.5*w,-3.5*w]
        elif key.startswith('walk-'):
            direction=1 if key=='walk-right' else -1
            # Three 24px strides. Start and finish with both feet planted.
            # During contact the foot cancels exactly the player's travel.
            def stride(s):
                pos=72*u
                segments=[(6,18,0,24),(30,42,24,48),(54,66,48,72)] if s==0 else [
                    (0,6,0,12),(18,30,12,36),(42,54,36,60),(66,72,60,72)]
                for start,stop,x0,x1 in segments:
                    if pos<=stop:
                        z=ease(pos,start,stop)
                        return (x0+(x1-x0)*z-pos)*direction,-6.4*sin(pi*z)*min(1,(stop-start)/9)
                return (72-pos)*direction,0
            feet=[stride(0),stride(1)]
            hx=direction*guard+.98*sin(3*p);dx=hx
            dy=-1.95*abs(cos(3*p))*guard;ch=hy=-1.8*abs(cos(3*p))*guard
            face=('right' if direction==1 else 'left') if .057<u<.94 else 'open'
            w=direction*cos(3*p-.15)
            hands=[((-11-14*w)*guard,(-16+11*w)*guard),((11-14*w)*guard,(16+11*w)*guard)]
            phase=3*p;pull=[-4.5*direction*guard]*2
        elif key=='lift':
            w=sin(phase)*guard
            face='surprise' if .097<u<.899 else 'open'
            dy=w;lift=3*guard
            hands=[(-29*guard-8*w,-14*guard),(29*guard-8*w,14*guard)]
            feet=[(-2*guard,-4*guard+3*w),(2*guard,-4*guard-3*w)]
            spread=5*guard
        im,palms=self.assemble(dx,dy,hx,hy,ch,feet,hands,face,phase,amp,spread,pull)
        effects(im,key,u,round(dx)-2,round(dy),palms)
        if round(lift):
            high=blank();put(high,im,0,-min(round(lift),im.getbbox()[1]-getattr(self,"crown",0)));im=high
        return im

    def assemble(self,dx,dy,hx,hy,ch,feet,hands,face,phase,amp,spread,pull,arm_path=None):
        dx,dy,hx,hy,ch=map(round,(dx,dy,hx,hy,ch))
        feet=[(round(a),round(b)) for a,b in feet]
        im=blank()
        for j in range(2):
            self.braid(im,j,dx,dy,phase,amp,spread,pull[j])
        self.legs(im,hx,hy,feet)
        if dy!=ch or dx!=hx:
            d=ImageDraw.Draw(im);line(d,[(81+dx,77+dy),(81+hx,85+ch)],INK,10)
        coat='coat' if arm_path or any(abs(a)>=.001 or abs(b)>=.001 for a,b in hands) else 'chest'
        torso=rgba(self.rows[coat][np.rint(np.linspace(80,116,37+hy-ch)).astype(int)])
        put(im,torso,hx,80+ch)
        put(im,self.faces[face],dx,dy)
        if arm_path:
            palms=[]
            for j,(el,pt) in enumerate(arm_path):
                self.moving_sleeve(im,j,el,pt,hx,ch)
                palms.append(pt)
        else:
            palms=[self.arm(im,j,a,b,hx,ch) for j,(a,b) in enumerate(hands)]
        # Remove single pixels cast off by a rotating cuff, before drawing sparkles.
        data=np.asarray(im).copy()
        a=data[:,:,3].astype(bool)
        neigh=np.zeros_like(a)
        for yy,xx in ((1,0),(0,1),(1,1),(1,-1)):
            both=np.roll(a,(yy,xx),axis=(0,1))
            neigh |= both | np.roll(a,(-yy,-xx),axis=(0,1))
        data[a&~neigh]=0
        return balance.align(rgba(data),dx,dy),[balance.palm(pt,dx) for pt in palms]

@lru_cache(maxsize=1)
def rig():
    return Rig()

def frames(key):
    for i in range(CLIPS[key][1]):
        yield rig().render(key,i/48)

def bean(d,x,y,s=1):
    # Reflective candy heart, bevel on the lower left.
    bit=(
       '..kkk...kkk..',
       '.kpppk.kpppk.',
       'kpwwppkpppppk',
       'kpwpppppppppk',
       'kpppppppppppk',
       'krppppppppprk',
       '.krppppppprk.',
       '..krppppprk..',
       '...krppprk...',
       '....krprk....',
       '.....krk.....',
       '......k......')
    pal={'k':'#801446','r':'#e61157','p':'#ff5186','w':'#fffef5'}
    r=round(6.5*s)
    if r<2:return
    if r<5:return heart(d,x,y,r,ROSE)
    for j in range(2*r):
        row=bit[min(11,int(j*12/(2*r)))]
        for i in range(2*r+1):
            c=row[round(i*12/(2*r))]
            if c!='.':d.point((round(x)+i-r,round(y)+j-r),pal[c])

def glints(d,t,items):
    for a,b,x,y,r,col in items:
        star(d,x,y-4*ease(t,a,b),r*pulse(t,a,b-a),col)
def pop(d,t,sx,sy,start,duration,col):
    f=(t-start)/duration
    if not 0<f<1:return
    for j in range(7):
        a=j*tau/7
        r=(9+14*(1-(1-f)**2))
        x=round(sx+.95*r*cos(a)); y=round(sy+r*sin(a)*.74+7*f*f)
        star(d,x,y,(1-f)*(4 if j%2==0 else 3),col if j%2==0 else LIGHT)
def fingers(d,x,y,op,dir=0):
    if op<.16:return
    tips=[(-2,-5),(-1,-7),(1,-6),(3,-4)] if dir else [(-5,-10),(3,-10)]
    for c,w in [(INK,5 if dir else 6),(SKIN,2 if dir else 3)]:
        for off,vert in tips:
            line(d,[(x+round(off*.46),y-1),(x+round((off+dir)*op),y+round(vert*op))],c,w)
    dot(d,x,y,3,SKIN)
    d.line((x-2,y-1,x,y-2),'#fff1dc',1)

def notes(d,x,y,shade):
    x=round(x);y=round(y)
    for c,sz in ((INK,4),(shade,2)):
        line(d,[(x,y),(x,y-10),(x+7,y-12),(x+7,y-3)],c,sz)
        for dx,dy in ((-2,0),(5,-3)):
            d.ellipse((x+dx-sz,y+dy-sz+1,x+dx+sz,y+dy+sz-1),c)
    d.line((x,y-8,x+7,y-10),shade,2)

def butterfly(d,x,y,u,amount):
    x,y=round(x),round(y)
    spread=.70+.25*sin(u*18*tau)+.055*cos(u*31*tau)
    z=amount*spread
    if amount<=.10:return
    for k in (-1,1):
        def wing(points,c):
            d.polygon([(x+round(k*z*xx),y+round(yy*amount)) for xx,yy in points],c)
        wing([(0,0),(2,-5),(8,-9),(11,-9),(11,-3),(8,0),(8,5),(5,6),(1,4)],INK)
        wing([(1,-1),(3,-5),(8,-7),(9,-7),(9,-4),(5,-1)],'#ff8c26')
        wing([(2,-2),(5,-5),(8,-6),(7,-3),(5,-2)],'#fff253')
        wing([(2,1),(6,0),(6,3),(4,4),(2,3)],'#ff6786')
        if z>.5: d.point((x+round(k*6*z),y-round(4*amount)),LIGHT)
    if amount>.53:
        for k in (-1,1):
            d.line((x,y-1,x+k*3,y-6),INK)
        d.rectangle((x-1,y-2,x+1,y+3),INK)
        d.line((x,y,x,y+2),'#c782ff')
def icecream(d,x,y,u):
    a=span(u,.06,.135,.741,.875)
    if a<.1:return
    start=1 if u>=.388 else 0
    end=1 if u>=.551 else 0
    x-=1;y-=1
    def ice(points,c):
        d.polygon([(x+round((i-.20*j)*a),y-round(j*a)) for i,j in points],c)
    ice([(-2,0),(-2,10),(2,10),(2,0)],INK)
    ice([(-1,1),(-1,7),(1,7),(1,1)],'#ffce84')
    if end==1:return
    edge=([(-7,7),(-7,11),(-4,11),(-3,14),(1,14),(1,16),(5,16),(7,14),(7,7),(5,5),(-5,5)]
        if start else [(-7,7),(-7,19),(-5,22),(-3,23),(3,23),(5,22),(7,19),(7,7),(5,5),(-5,5)])
    ice(edge,INK)
    ice([(i-(1 if i>0 else -1),j-(1 if j>9 else -1)) for i,j in edge],'#d43576')
    if not start:
        ice([(-5,11),(-5,18),(-2,21),(3,21),(5,18),(5,10),(1,10),(-1,8),(-2,10)],'#ffaccf')
        ice([(-4,15),(-4,18),(-2,20),(-1,20),(-3,17),(-3,15)],'#fff7df')
        ice([(2,14),(3,14),(3,16),(2,16)],'#fe4378')
    else:
        ice([(-3,10),(-2,12),(2,12),(2,14),(4,14),(5,10),(1,10),(0,8)],'#ffd1d9')
def effects(im,key,u,dx,dy,palms):
    d=ImageDraw.Draw(im)
    (lx,ly),(rx,ry)=palms
    if key=='pet':
        for t,x,y in ((.14,33,44),(.35,131,52),(.54,38,28)):
            f=(u-t)/.35
            if 0<f<1: bean(d,x+sin(f*tau)*2,y-f*24,1.03*sin(pi*f)**.7)
        glints(d,u,[(.11,.4,23,61,5,GOLD),(.44,.83,136,39,5,GOLD),(.5,.8,116,16,4,AQUA)])
    elif key=='heart':
        takeoff=ease(u,.378,.652)
        size=1.85*span(u,.166,.316,.688,.752)*(1+.09*sin((u-.24)*tau*6))
        x=81+dx*(1-takeoff)+51*takeoff;y=87-55*ease(u,.428,.813)+4*sin(pi*takeoff)
        bean(d,x,y,size)
        if size>1.7:
            star(d,x+9,y-9,pulse(u,.32,.29)*5,LIGHT)
        pop(d,u,132,37,.708,.212,ROSE)
        for t,x,y in ((.565,121,75),(.62,142,65),(.685,119,41)):
            f=(u-t)/.24
            if 0<f<1:heart(d,x+sin(f*pi)*3,y-18*f,5*sin(pi*f),ROSE)
    elif key=='braid':
        glints(d,u,[(.3,.6,28,100,6,GOLD),(.42,.725,16,116,5,AQUA),
                     (.53,.84,27,134,5,GOLD),(.37,.59,33,77,4,LIGHT)])
    elif key=='hello':
        a=span(u,.15,.225,.741,.82)
        fingers(d,rx,ry,a,round(1.5*sin((u-.235)*tau*5))+1 or 1)
        glints(d,u,[(.167,.406,133,68,6,GOLD),(.284,.504,143,53,4,AQUA),
                    (.45,.75,131,53,6,GOLD),(.583,.832,139,39,4,AQUA)])
    elif key=='wink':
        fingers(d,lx,ly,span(u,.163,.257,.737,.825))
        glints(d,u,[(.18,.53,32,60,6,GOLD),(.32,.66,24,47,4,AQUA),(.44,.772,123,63,5,LIGHT)])
    elif key=='shy':
        a=span(u,.155,.249,.73,.828)
        for j,(x,y) in enumerate(palms):
            peek=span(u,.395,.51,.628,.765) if j else 0
            for c,w in [(INK,5),(SKIN,3)]:
                for i in (-1,0,1):
                    h=round((10-abs(i)*2)*a*(1-.55*peek))
                    if h>1:line(d,[(x+i*2,y),(x+i*3,y-h)],c,w)
            if a>.32: dot(d,x,y-1,3,SKIN)
        glints(d,u,[(.42,.747,126,55,6,GOLD),(.50,.775,135,42,4,ROSE)])
    elif key=='pout':
        # Pixel steam puff and two impacts, kept away from the face.
        for start in (.15,.44):
            f=(u-start)/.34
            if 0<f<1:
                x=round(123+13*f);y=round(40-14*f+2*sin(f*tau))
                r=round(5*sin(pi*f)**.6)
                if r:
                    for col,border in (('#92324c',1),('#fff9df',0)):
                        for a,b,m in ((0,0,1),(-1,0,.73),(.4,-.84,.82),(.9,.2,.87)):
                            dot(d,x+a*r,y+b*r,round(m*r)+border,col)
                    if f<.7:dot(d,x-r-6,y+6,2,'#fff0cf')
        for start in (.389,.56):
            q=(u-start)/.103
            if 0<q<1:
                for k in range(3):
                    x=105+7*k+round(8*q);y=148-round((1+k*.5)*7*sin(q*pi))
                    dot(d,x,y,round(2.4*(1-q)),'#ed9291' if k!=1 else GOLD)
    elif key=='joy':
        for j,(x,y) in enumerate(((128,69),(138,56),(36,58),(22,73))):
            f=(u-(.14,.21,.46,.57)[j])/.28
            if 0<f<1: bean(d,x+2*sin(pi*f),y-18*f,sin(pi*f)**.75*(1.12-.30*(j%2)))
    elif key=='butterfly':
        a=span(u,.035,.133,.831,.931)
        x=unroll(u,[(0,141),(.13,133),(.251,144),(.392,rx+2),(.64,rx+2),(.72,140),(.80,130),(.93,141)])
        y=unroll(u,[(0,21),(.132,37),(.232,59),(.392,ry-8),(.64,ry-8),(.756,52),(.851,33),(.95,14)])
        flap=span(u,.038,.116,.26,.395)+span(u,.645,.724,.829,.93)
        butterfly(d,x+sin(21*pi*u)*2*flap,y+3*flap*cos(23*pi*u),u,a)
        glints(d,u,[(.31,.52,137,89,5,GOLD),(.401,.602,131,73,4,ROSE),(.54,.73,140,85,5,GOLD)])
    elif key=='snack':
        icecream(d,rx,ry,u)
        if .099<u<.84:
            import arms
            arms.grip(d,rx,ry)
        glints(d,u,[(.113,.353,126,79,5,GOLD),(.52,.75,124,60,5,ROSE),(.58,.79,131,49,5,GOLD)])
        for start in (.39,.551):
            f=(u-start)/.134
            if 0<f<1:
                for k in range(3):
                    dot(d,82+dx+round((k-1)*10*f),70+dy+round(11*f*f)+k,round(1.6*(1-f)),(ROSE,'#ffb6c8',LIGHT)[k])
    elif key=='dance':
        for j in range(6):
            t=(u-.023-j*.1333)/.246
            if .05<t<.945:
                notes(d,(22 if j%2 else 130)+4*sin(tau*t),74-39*t,(GOLD,ROSE,AQUA)[j%3])
    elif key=='stretch':
        glints(d,u,[(.22,.5,36,69,5,GOLD),(.33,.68,125,57,5,AQUA),(.41,.66,133,44,4,GOLD)])
