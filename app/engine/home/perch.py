"""Continuous contact and gesture layers for the two card performers."""
from math import sin,cos,pi,tau,sqrt,hypot,atan2,degrees
import numpy as np
from PIL import Image,ImageDraw
import standing as st, arms, balance
from elfhands import mitten
from .cast_d import Doll
from .travel import canopy
from .acting import star,heart,curve as E,pulse as P,span as H,line,blank,INK
from standing import put,rgba,unroll as keys
from arms import mix,shift

# Motion of the seat contact, independent of the 160 px character tile.
JUMPS={'jump-up':(23,77,107,68,53),'jump-down':(21,69,99,56,-53),'parachute':(22,138,167,72,0)}
def path(name,i):
    off,land,n,h,dist=JUMPS[name]
    u=min(1,max(0,(i-off)/(land-off)))
    if name=='parachute':
        # A short impulse is followed by a slow pendulum; the downward
        # velocity carries the pelvis into the soft landing.
        v=min(1,max(0,(i-off)/29))
        fall=min(1,max(0,(i-off-29)/(land-off-29)))
        y=-h*(2*v-v*v)*(1-fall**1.35)
        x=37*sin(tau*u*1.05+.22)*sin(pi*u)**.8
    else:
        y=-h*4*u*(1-u)
        x=dist*sin(pi*u)
    return round(x),round(y)

def joint(a,b,t):
    return tuple(round(v) for v in mix(a,b,t))
def chain(sh,el,pal,target,amount,side,fold=1):
    # Restore the changing bend, rather than scaling the whole arm.
    # The elbow stays on one side of the reach for the entire sweep.
    dx,dy=target[0]-sh[0],target[1]-sh[1]
    distance=hypot(dx,dy)
    angle=atan2(dy,side*dx)
    base=atan2(pal[1]-sh[1],side*(pal[0]-sh[0]))
    angle=base+amount*(angle-base)
    reach=hypot(pal[0]-sh[0],pal[1]-sh[1])
    reach+=(min(29,distance)-reach)*amount
    radius=sqrt(max(0,14.55**2-.25*reach**2))
    palm=shift(sh,side*reach*cos(angle),reach*sin(angle))
    aim=shift(mix(sh,palm,.5),-side*fold*radius*sin(angle),fold*radius*cos(angle))
    return mix(el,aim,min(1,amount*2.45)),palm

class Perch(Doll):
    def __init__(self,skin,model):
        super().__init__(skin)
        self.model=model
        self.custom=hasattr(model,'wardrobe')
        self.elf=skin=='elf' or self.custom
        self.heads.update({k:v.crop((0,0,160,80)) for k,v in model.faces.items()})
        self.clothes=model.rows['dress' if self.elf else 'coat']
        # The illustrated side view holds the prop across the lap. Separate
        # its handle and front grip so the hands can raise it during the turn.
        mask = Image.new('L',(160,160))
        ImageDraw.Draw(mask).polygon([(72,103),(90,92),(117,92),(121,105),
                                     (148,114),(148,149),(104,145),(96,131),
                                     (87,122),(74,117)],fill=255)
        self.handheld = blank()
        self.handheld.paste(self.g1.core,(0,0),mask)
        # Preserve the original D1 leg artwork. Mask the old hands out of the
        # lap, keeping the source trouser pleats / fur hem and the lifted sole.
        self.lap=blank()
        for y in range(100,120):
            if self.elf:
                lo=(73,72,71,71,70,70,70,69,69,68,67,66,64,63,61,60,59,59,59,59)[y-100]
                hi=(96,96,97,98,99,100,100,101,101,102,103,104,105,106,107,108,108,108,107,107)[y-100]
            else:
                lo=(74,74,73,73,72,71,70,69,68,68,67,67,66,66,64,62,60,59,59,59)[y-100]
                hi=(95,96,97,97,97,97,97,97,98,99,99,100,100,100,101,101,101,102,102,102)[y-100]
            frag=self.layers['body'].crop((lo,y,hi,1+y))
            self.lap.paste(frag,(lo,y))
        self.boot=[]
        self.cut=132 if self.elf else 136
        for j,side in enumerate('LR'):
            layer=model.layers['leg'+side]
            self.boot.append(layer.crop((46+j*20,self.cut,94+j*20,154)))
    def legs_at(self,pic,hx,hip,feet):
        # Only the calf bends. The toe, sole, cuff and clasp remain a
        # rigid foot whose pitch follows the knee, not the torso bob.
        d=ImageDraw.Draw(pic)
        for j,(fx,fy,pitch) in enumerate(feet):
            sx=2*j-1;xx=70+20*j
            x,y=round(fx),round(fy)
            pivot=self.cut+y
            # A bent knee is a volume in front of the thigh. Keep the
            # striped stockings and the folds above each ankle intact.
            fold=E(-fy,0,12)
            a=(xx+hx,113+hip)
            b=(xx+x,pivot+2)
            knee=(xx+hx*.55+x*.45+sx*1.8*fold,118+hip-3.6*fold)
            def tube(start,end,r,col):
                arms.stroke(d,start,end,r,col)
            if self.custom:
                self.model.stocking(pic,j,a,knee,b)
            elif self.elf:
                tube(a,b,7,'#13021b')
                tube(a,b,5,'#2e6342')
                tube(shift(a,-2),shift(b,-1),2,'#dc0c41')
                tube(shift(a,2),shift(b,3),1,'#bc0b3b')
            else:
                ink='#0e0422';base='#cd2169';shadow='#8a164c'
                tube(a,knee,9,ink);tube(knee,b,9,ink)
                tube(a,knee,7,base);tube(knee,b,7,base)
                tube(shift(a,-sx*3),shift(knee,-sx*3),2,shadow)
                tube(shift(knee,-sx*3),shift(b,-sx*4),2,shadow)
                if j:
                    gap=mix(knee,b,.36)
                    tube(shift(gap,3,-.6),shift(gap,5,1),2,'#fccdb6')
                mid=mix(knee,b,.7)
                tube(shift(mid,-4,1),shift(mid,4,-1),1,shadow)
                tube(shift(mid,-1,-1),shift(mid,3,-2),1,'#fa4a8e')
            shoe=self.boot[j]
            if abs(pitch)>.5:
                stage=blank((48,52));put(stage,shoe,0,16)
                shoe=stage.rotate(round(pitch),resample=Image.Resampling.NEAREST,center=(24,19))
                put(pic,shoe,xx-24+x,pivot-16)
            else:put(pic,shoe,xx-24+x,pivot)
    def draw(self,face,head,chest,hip,feet,targets,phase,weight,spread,pull,riding=False,seated=None):
        m=self.model
        dx,dy=map(round,head);hx,ch=map(round,chest);hy=round(hip)
        pic=blank()
        if not riding:
            for j in range(2):
                m.braid(pic,j,dx,dy,phase,weight,spread,pull[j])
        if self.elf and seated is None:self.legs_at(pic,hx,hy,feet)
        if dy!=ch or hx!=dx:
            arms.stroke(ImageDraw.Draw(pic),(81+hx,82+ch),(81+dx,77+dy),4,'#13021b')
        last=122 if self.elf else 116
        rows=np.rint(np.linspace(80,last,last-79+hy-ch)).astype(int)
        body=self.clothes[rows].copy()
        if self.elf and seated is None:
            # The fur hem lifts just above a raised boot.
            X=np.arange(160)
            lift=sum(max(0,-fy-6)*.29*np.exp(-((X-(70+20*j+fx*.67))/10)**2) for j,(fx,fy,_) in enumerate(feet))
            Y=np.arange(len(rows))[:,None]
            sample=Y+np.rint(lift*np.clip((Y-25)/14,0,1)).astype(int)
            body=np.concatenate([body,np.zeros_like(body[:8])])[sample,X]
        if seated is not None:
            # Register the original knees to the seat, not the bobbing chest.
            # The card artist drew the toes forward and the left sole in view.
            # Doll.legs also carries the original delayed stocking movement.
            put(pic,rgba(body[:21+hy-ch]),hx,80+ch)
            old=blank()
            self.legs(old,*seated)
            put(old,self.lap)
            put(pic,old,0,hy)
        else:
            put(pic,rgba(body),hx,80+ch)
            if not self.elf:self.legs_at(pic,hx,hy,feet)
        if face is not None:put(pic,self.heads[face],dx,dy)
        pic=balance.align(pic,dx,dy)
        hands=[]
        for j,(pt,g,style,bend) in enumerate(targets):
            sh,e0,h0=[shift(t,hx,ch) for t in (m.shoulders[j],m.elbows[j],m.palms[j])]
            el,h=chain(sh,e0,h0,pt,g,2*j-1,bend)
            shoulder,el,h=[balance.palm(v,dx) for v in (sh,el,h)]
            palm=tuple(map(round,h))
            if self.elf and not self.custom:mitten(pic,j,shoulder,el,palm,style if g>.65 else 'rest')
            else:
                (self.model.sleeve if self.custom else arms.sleeve)(pic,j,shoulder,el,palm)
                d=ImageDraw.Draw(pic)
                if style in ('peace','wave','point') and g>.5:
                    st.fingers(d,*palm,E(g,.5,.94)*(.82 if style=='point' else 1),0 if style=='peace' else 1)
                elif style=='grip' and g>.56:arms.grip(d,*palm)
            hands.append(palm)
        return pic,hands
    def seat(self,face='open',phase=0,nod=0,kick=0,flick=0,gesture='',amount=0,bob=0,hop=0,riding=False):
        dx=1.12*sin(phase)*(.5+amount*.5)
        kick=max(-4.5,min(kick,5))
        feet=None
        targets=[]
        for j,s in enumerate((-1,1)):
            point=(82+23*s,111);g=.96;style='rest';bend=1
            if gesture=='cup' or gesture=='carry' or gesture=='peace' and not j or gesture=='wave' and j:
                if gesture=='cup':goal=(83+20*s,73+bob+nod*.64)
                elif gesture=='peace':goal=(56,70+bob+nod)
                elif gesture=='wave':goal=(112+bob,74)
                else:goal=(82+12*s,104+nod*.4)
                # The outside arc stays clear of skirt and shoulders.
                point=shift(mix(point,goal,amount),s*9*sin(amount*pi),0)
                if amount>.54:
                    style={'peace':'peace','wave':'wave','cup':'cup','carry':'grip'}[gesture]
                if gesture=='carry':bend=1-2*amount
            targets.append((point,g,style,bend))
        pic,_=self.draw(face,(dx,nod),(dx*.5,nod*.42),0,feet,targets,phase,.67,3.7+.5*flick,[1.05*sin(phase-u*.71) for u in range(2)],riding,(phase,kick))
        if round(hop):
            out=blank();put(out,pic,0,-min(round(hop),pic.getbbox()[1]-2));pic=out
        return pic
    frame=seat
    def sit(self,i,n):
        # One support foot stays down. The free knee leads, the toe rolls
        # forward and the wrists take the weight before the pelvis lands.
        t=i/(n-1);w=E(t,.08,.73);lean=P(t,0,.56)
        sink=P(t,.42,.4);rise=P(t,.62,.34)
        touch=P(t,.26,.53)
        left=E(t,.155,.69)
        # Shift weight across the feet before the free heel lifts.
        rock=P(t,.02,.36)
        brace=.96*w+.98*(1-w)*lean
        face='closed' if .336<t<.52 else 'half' if .27<t<.565 else 'glee' if .585<t<.81 else 'open'
        dx=2.5*lean-1.2*sink
        hx,ch,hy=map(round,(dx*.76,2.5*lean+2*sink,1.6*lean))
        dx,dy=map(round,(dx,4.2*lean+4*sink-1.5*rise))
        phase=-2.6*(1-w)
        kick=-1.8*sink+.8*rise
        m=self.model
        pic=blank()
        for j in range(2):
            m.braid(pic,j,dx,dy,phase,.67*w,3.7*w+4.6*touch,(0,-.69*w)[j])

        # Keep the ankle, sole and toe together. Only the stocking between
        # knee and cuff foreshortens as the foot approaches the viewer.
        top=(121 if self.elf else 117)+hy
        start=123 if self.elf else 117
        cut=133
        fold=(E(t,.31,.61),E(t,.48,.79))
        for j,side in enumerate('LR'):
            leg=m.rows['leg'+side]
            ankle=133 if j else 123
            x=round((2*j-1)*(1.7*sin(-.38*j)+.32*kick))
            lift=round((1-2*j)*(2.5*(1-cos(-.38*j))+kick))
            fx=round(.7*w+.3*lean if j else -2.7*left-.8*touch)
            fy=round(-.8*w if j else -12.5*left-2.1*touch)
            roll=fold[j]
            ox=round(fx*(1-roll)+x*roll)
            pivot=round((cut+fy)*(1-roll)+(ankle+hy+lift)*roll)
            if roll<(.34,.46)[j]:
                y=np.arange(top,pivot)
                u=np.clip((y-top)/max(1,pivot-top),0,1)
                src=np.rint(start+(cut-start)*u).astype(int)
                off=np.rint(hx*(1-u)+ox*u+(2*j-1)*max(0,-fy)*u*(1-u)).astype(int)
                stocking=leg[src[:,None],(np.arange(160)-off[:,None])%160]
                put(pic,rgba(stocking),0,top)
            else:
                boot=self.boots[j]
                knee=123 if j else 120
                shin=boot.crop((0,knee-120,160,ankle-120))
                put(pic,shin.resize((160,max(1,pivot-knee-hy)),0),ox,knee+hy)
            # The outside hem of the supporting knee hangs below the
            # chair. Keep it with the thigh until the stocking swings out.
            if j and roll>=.34:
                put(pic,self.boots[j].crop((0,0,160,3)),ox,120+hy)
            pitch=round((6 if j else -10)*sin(pi*roll)+(3 if j else -4)*rock)
            overlap=2 if pitch else 0
            shoe=rgba(leg[cut-overlap:]) if roll<.54 else self.boots[j].crop((0,ankle-120-overlap,160,40))
            if pitch:
                foot=blank()
                put(foot,shoe,ox,pivot-overlap)
                put(pic,foot.rotate(pitch,center=(70+20*j+ox,pivot),resample=Image.Resampling.NEAREST))
            else:
                put(pic,shoe,ox,pivot)

        if dy!=ch or hx!=dx:
            arms.stroke(ImageDraw.Draw(pic),(81+hx,82+ch),(81+dx,77+dy),4,'#13021b')
        last=122 if self.elf else 116
        rows=np.rint(np.linspace(80,last,last-79+hy-ch)).astype(int)
        body=self.clothes[rows]
        # The belt follows the shoulders while the two panels below
        # it turn with their respective thighs about the waist seam.
        put(pic,rgba(body[:21+hy-ch]),hx,80+ch)
        for j,(lo,hi) in enumerate(((0,81),(81,160))):
            if fold[j]<.34:
                put(pic,rgba(body[21+hy-ch:,lo:hi]),hx+lo,101+hy)
            else:
                put(pic,self.lap.crop((lo,100,hi,120)),hx+lo,100+hy)
        put(pic,self.heads[face],dx,dy)
        pic=balance.align(pic,dx,dy)
        # Release each original sleeve as a unit when its wrist pushes
        # away from the hip, then solve shoulder, elbow and palm together.
        for j,s in enumerate((-1,1)):
            if not self.elf and t<(.08,.13)[j]:
                put(pic,balance.align(m.layers['arm'+'LR'[j]],dx,dy),hx,ch)
                continue
            sh,el,palm=[shift(v,hx,ch) for v in (m.shoulders[j],m.elbows[j],m.palms[j])]
            pt=(82+s*(23+5.3*touch),111-4*touch)
            el,h=chain(sh,el,palm,pt,brace,s)
            shoulder,el,h=[balance.palm(v,dx) for v in (sh,el,h)]
            (m.sleeve if self.elf else arms.sleeve)(pic,j,shoulder,el,tuple(map(round,h)))
        return pic
    def leap(self,k,i):
        """One set of hands, footwear and plaits, from push-off to settling."""
        off,land,n,_,direction=JUMPS[k]
        silk=k=='parachute';up=k=='jump-up'
        s=1 if direction>=0 else -1
        t=max(0,min(1,(i-off)/(land-off)))
        prep=P(i,1,off-1)
        push=P(i,off-9,18)
        sink=P(i,land-2,14)
        recoil=P(i,land+7,13)
        drift=H(i,0,off,land,n-1)
        fly=H(i,off-6,off+9,land-6,land+10)
        reach=H(i,off-5,off+14,land-13,land+5)
        tuck=sin(pi*t)**1.5
        touch=P(i,land-9,25)
        w=sin(pi*2*t)
        phase=(i-off)*.106
        shake=sin(phase-.4)
        fill=H(i,20,46,116,142) if silk else 0
        if silk:
            air=H(i,off-5,off+12,land-8,land+8)
            held=H(i,off-2,off+17,land-12,land+5)
            dx=-3*prep+air*(3*cos(phase*.64)+1.4*shake)
            nod=4.6*prep-2.5*push+4*P(i,32,21)+1.4*air*shake+4.2*sink-1.6*recoil
            spread=3.7+7*P(i,20,39)+3*air+6*touch
            pulls=[-6.2*air*sin(phase*.65-j*.33) for j in range(2)]
        else:
            dx=s*(-2.6*prep+3.2*push+4.1*tuck+2.1*sin(2*pi*t)-2.8*sink+1.4*recoil)
            nod=5.65*prep-2.2*push-1.5*tuck+5.05*sink-1.7*recoil
            spread=3.7+2.2*prep+5.5*tuck+8.2*touch-1.7*recoil
            pulls=[-s*(6.6*sin(2*pi*t-.26*j)*fly-3.7*sink) for j in range(2)]
        # A second stagger at the boots makes the supporting leg readable.
        # First crouch, then extend the rear foot; reverse that order on landing.
        axle=1.6*prep+1.4*sink-.8*tuck
        ch=.55*nod-.7*tuck
        feet=[];targets=[]
        for j,side in enumerate((-1,1)):
            if silk:
                fx=side*(1.5+air*(.8+1.35*sin(.74*phase+side)))
                fy=-5.8+side*5.7*cos(.81*phase)
                pitch=side*(5+shake*8)
            elif side==s:
                fx=side*(1.5+2.8*tuck+1.45*w)
                fy=-1.4-11.8*tuck-1.6*w
                pitch=side*(4+12*tuck)
            else:
                fx=side*(1.2+1.9*tuck-.95*w)
                fy=.7-6.7*tuck+2.8*w
                pitch=side*(3-6.5*w)
            rest=((-3,-12,0),(.75,-.6,0))[j]
            step=mix(rest,(fx,fy,pitch),fly)
            foot=(step[0]+side*(.5*prep+.45*sink),
                  step[1]-prep*(3.7 if not j else 1.5)+push*(2.7 if j else 1)-2.5*sink+1.3*recoil,
                  step[2]+side*(8*prep-6*sink))
            feet.append(foot)
            p=(82+23*side,111)
            if silk:
                goal=(82+side*(36+1.5*shake),76+side*3*shake)
                a=held;style='grip'
            elif up:
                # Catch and carry the star back down. The trailing arm
                # keeps the shoulders level, then opens for the landing.
                goal=(117+2.6*w,65+10*E(t,.5,.84)) if j else (50,91+9*cos(t*pi))
                a=reach;style='point' if j else 'rest'
            else:
                goal=(49+2.5*w,74-7*tuck+8*t) if not j else (115,96-14*t)
                a=reach;style='wave' if not j else 'rest'
            shoulder=(72+20*j+dx*.61,85+ch)
            # Blend directions instead of crossing the forearm over its
            # elbow. Keep each tip near its natural distance from the joint.
            r=atan2(p[1]-shoulder[1],side*(p[0]-shoulder[0]))
            end=atan2(goal[1]-shoulder[1],side*(goal[0]-shoulder[0]))
            angle=r+(end-r)*a-.18*push-.14*touch
            mag=28.6-3.8*prep-2.6*sink-1.6*a
            target=shift(shoulder,side*cos(angle)*mag,sin(angle)*mag)
            targets.append((mix(p,target,drift+.9*prep*(1-drift)+.9*touch*(1-drift)),.96,style if a>.65 else 'rest',1))
        if i<off-2:
            face='half' if prep>.63 else ('right' if up else 'left') if i>=6 else 'open'
        elif i>=land:
            face='closed' if i<land+6 else 'glee' if i<land+15 else 'soft' if i<land+18 else 'open'
        elif silk:
            face='surprise' if i<39 else 'closed' if i<48 else 'right' if i<65 else 'glee' if i<99 else 'left' if i<121 else 'happy'
        elif up:face='right' if t<.31 else 'wink' if t<.64 else 'laugh'
        else:face='surprise' if t<.28 else 'laugh' if t<.77 else 'happy'
        tail=H(i,0,off+3,land+1,n-1)
        phase=(phase+.5)*tail
        pulls[1]-=.69*(1-tail)
        lap=(0,-2.1*prep+1.3*push-1.8*sink+.6*recoil) if i<off-4 or i>land+6 else None
        pic,hands=self.draw(face,(dx,nod),(dx*.61,ch),axle,feet,targets,phase,.67+.33*tail,spread,pulls,seated=lap)
        if silk:
            # Register the hips while changing depth, so the opening
            # of the canopy doesn't drag her boots down through the card.
            big=blank((256,280))
            origin=(48,110)
            grips=[shift(p,*origin) for p in hands]
            if fill>.01:
                canopy(big,self.skin,origin,grips,fill,phase*.65)
            put(big,pic,*origin)
            if fill>.29:
                # Extend the straps in front of the outer braid, keeping
                # the fingertips and the plane of the face unobstructed.
                d=ImageDraw.Draw(big)
                for j,(x,y) in enumerate(grips):
                    side=2*j-1
                    dy=round(17*E(fill,.29,.86))
                    if not dy:continue
                    end=(x+side*4,y-5-dy)
                    for color,w in [(INK,4),('#ffca42',2)]:
                        line(d,[(x,y-3),end],color,w)
                    if self.elf and not self.custom:
                        from elfhands import grip
                        grip(big,j,(x,y))
                    else:arms.grip(d,x,y)
            from cards import fit
            z=1-.404*H(i,11,42,120,151)
            pic=fit(big,z,source=(128,226),target=(80,116+9*fill))
        else:
            d=ImageDraw.Draw(pic)
            if up:
                x,y=hands[1]
                light=H(i,off,off+17,land-12,land+3)
                distance=1-E(t,.08,.48)
                x+=8+14*distance;y-=10+13*distance
                r=9.7*light
                if r>1:
                    star(d,x,y,r+1.6,'#db7132')
                    star(d,x,y,r,'#ffd023')
                    star(d,x,y,r*.52,'#fff898')
                    for j in range(3):
                        phase=t*tau*1.5+j*tau/3
                        star(d,x+12*cos(phase),y+12*sin(phase),3.8*light,self.tint)
            else:
                for j,pt in enumerate(hands):
                    u=(t-.32-.14*j)/.47
                    if 0<u<1:
                        heart(d,pt[0]+(2*j-1)*(6+12*u),pt[1]-10-21*u,6.3*sin(u*pi))
            # Landing accents start low beside the boots, then fan out.
        d=ImageDraw.Draw(pic)
        for side in (-1,1):
            for j in range(3):
                u=(i-land-2*j)/16
                if 0<u<1:
                    star(d,80+side*(25+u*(20+7*j)),113-(8+j*6)*sin(pi*u),4.7*sin(pi*u),self.tint if j%2 else '#ffbb22')
        return pic
    def cruiser(self,i,ready,opening,t):
        # Let the very same two braids that hang beside the card trail
        # back in the wind, separately hinged at their original roots.
        from .flight import mount
        from .cast_d import RIDE
        phase=tau*i/36
        launch=E(t,0,15)
        k=launch*(1-ready)
        posephase=.13*t*k+atan2(sin(phase),cos(phase))*ready
        lift=round(2.6*k+ready*1.5*sin(phase))
        pic=blank((288,192))
        ox=RIDE[2]*2
        for j in (1,0):
            tuft=blank()
            self.model.braid(tuft,j,0,lift,posephase,.67+.32*ready,3.7*(1-ready),1.05*sin(posephase-.71*j))
            tuft=balance.align(tuft,0,lift)
            root=(ox+(65 if not j else 95),81+lift)
            u=blank(pic.size);put(u,tuft,ox,0)
            deg=-(72+4*sin(phase*2+.36) if not j else 124+5*sin(phase*2-1.2))*ready
            if abs(deg)>.5:
                u=u.rotate(round(deg),center=root,resample=Image.Resampling.NEAREST)
            # Additional links emerge from behind the head as she turns.
            # The ends retain the painted curl and the coloured hair tie.
            length=E(ready,.3,.98)
            xshift=-round((27 if not j else 45)*length)
            yshift=round((-6 if not j else -27)*length)
            d=ImageDraw.Draw(pic)
            count=1+int(abs(xshift)/8)
            if xshift:
                for m in range(count+1):
                    pos=(root[0]+xshift*m/count,root[1]+yshift*m/count)
                    arms.disk(d,pos,6,'#13021b' if self.elf else '#0e0422')
                    arms.disk(d,pos,4,self.model.hair if self.custom else '#ffbd43' if self.elf else '#006dfc')
                    arms.disk(d,shift(pos,-1,-2),1,self.model.shine if self.custom else '#fff5a4' if self.elf else '#00fafd')
            put(pic,u,xshift,yshift)
        if ready>.035:
            asset=mount(self.skin,i,36)
            w,h=max(1,round(asset.width*ready)),max(1,round(asset.height*ready))
            put(pic,asset if ready>=.999 else asset.resize((w,h),0),
                round((asset.width-w)*.5),round((asset.height-h)*.73))
        state='happy' if 14<=i<24 else 'soft' if 13<=i<14 or 24<=i<25 else 'open'
        if t<13:state='open' if t<10 else 'half'
        elif ready<.5:state='closed'
        amt=ready*H(i,3,10,25,32)
        pose=self.seat(state,posephase,lift,1.7*k+2*sin(phase)*ready,0,
                       'wave' if ready>.63 else 'carry',amt if ready>.63 else k*(1-E(ready,.03,.63)),round(2*sin(phase*2)),riding=True)
        put(pic,pose,ox,0)
        return pic
    def bridge(self,direction,amount):
        # A closed-eye inbetween gives the head a lead on the shoulders.
        # The same curls swing behind the shoulder before the change of pose.
        out=blank()
        acc=E(amount,.22,1)
        for j in (1,0):
            tuft=blank()
            self.model.braid(tuft,j,0,2,1.65,.8,3.1,-.8)
            tuft=balance.align(tuft,0,2)
            root=(60 if not j else 100,82)
            far=(j==1)==(direction==1)
            angle=-direction*(100 if far else 57)*acc
            if far:
                stage=blank()
                put(stage,tuft,round(-direction*19*acc),0)
                tuft=stage
                root=(round(root[0]-direction*19*acc),82)
            tuft=tuft.rotate(round(angle),center=root,resample=Image.Resampling.NEAREST)
            put(out,tuft)
        hands=[((82+side*12+direction*7*acc,104-4*acc),.96,'grip',-1) for side in [-1,1]]
        torso,_=self.draw(None,(direction*3,2),(direction*1.45,1),0,
                          [(-5.5-direction*5*acc,-12,-23),(2-direction*6*acc,-1.5,-3)],hands,0,0,0,(0,0),True,(0,-2*acc))
        d=ImageDraw.Draw(out)
        if amount>=.61:
            # Restore the braid roots hidden under the source profile.
            anchor=(80-17*direction,71)
            root=(80-24*direction,85)
            arms.stroke(d,anchor,root,7,'#13021b' if self.elf else '#0e0422')
            arms.stroke(d,anchor,root,5,self.model.hair if self.custom else '#ffbd43' if self.elf else '#006dfc')
        put(out,torso)
        # Foreshorten the prop towards the torso, then swing its tip out
        # before the head settles. The fingers travel with the handle.
        size = round(160*amount)
        if size:
            prop = self.handheld.rotate(round(15*(1-amount)),center=(80,105),
                                        resample=Image.Resampling.NEAREST)
            prop = prop.resize((size,size), Image.Resampling.NEAREST)
            if direction<0:prop=prop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            put(out,prop,80-size*.5-2*direction*amount,105-size*105/160)
        if amount<.61:
            head=balance.align(self.model.faces['closed'])
            head=head.rotate(-direction*round(12*amount),center=(80,70),resample=Image.Resampling.NEAREST)
            put(out,head,round(direction*4*amount),1)
        else:
            head=self.g1.blink.copy()
            ImageDraw.Draw(head).rectangle((37,73,48,78),(0,0,0,0))
            if direction<0:head=head.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            put(out,head,round(direction*(1-3*amount)),round(-2*amount))
        return out
    def side_view(self,i,n,left):
        # Anticipation and follow-through bracket the supplied illustrated
        # profile. The feet tuck and gaze leads the quick swivel.
        sign=-1 if left else 1
        side=16<=i<136
        phase=min(i,151-i)
        tuck=H(phase,4,15,16,26)
        if side:
            img=self.pose('fire',i/2)
            if left:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        elif phase>9:
            img=self.bridge(sign,E(phase,9,16))
        else:
            f=min(i,n-1-i)
            face='open' if f<3 else ('left' if left else 'right') if f<9 else 'half'
            gather=E(f,2,10)
            img=self.seat(face,f*.13,3*gather,1.65*P(f,2,11),3*gather,'carry',gather)
        if not tuck:return img
        # The shoulder passes in front of the far cheek during the turn.
        # Cels meet edge-on at the fastest instant of the blink.
        speed=H(phase,8,15.7,15.7,23)
        width=round(160*(1-.078*speed))
        out=blank()
        dst=(160-width)//2+round(sign*(1 if side else 2)*tuck)
        dy=round(-1.5*speed)
        put(out,img.resize((width,160),0),dst,dy)
        if speed>.06:
            d=ImageDraw.Draw(out)
            # Two short sweeps have different lengths and follow the hands.
            for j in (0,1):
                a=(phase-16)*.24+j*pi
                points=[]
                for q in range(13):
                    p=a+(q-6)*.129*speed
                    points.append((round(80+sign*(48+9*j)*sin(p)),round(96+(14+3*j)*cos(p)+j*13)))
                line(d,points,self.tint if j==0 else '#ff6193',2)
                line(d,points[4:10],'#fffde4',1)
                star(d,*points[-1],7*speed,'#fff282')
        return out
