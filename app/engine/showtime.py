"""Two little magic shows.  Cosplay props have independent joints, facial
expressions, highlights and contact points in the original 160 px drawing."""
from math import sin, cos, pi, tau, sqrt, hypot
from PIL import ImageDraw
from standing import rig, blank, unroll, ease as E, span as H, pulse as P, star, heart, INK as K, AQUA as A, ROSE as R, GOLD as G, LIGHT as W
from standfun import oval, path, q
import arms, balance

CLIPS={'shoulder':('肩上小鲨放烟花',312,'stand','stand','action'),
       'powpow':('转轮糖果大暴走',324,'stand','stand','action')}
PICK={'shoulder':.526,'powpow':.49}

NAVY='#1a1643'; STEEL='#383976'; SEA='#1476ce'; CY='#3bcafb'; ICE='#a2f8ff'
VIO='#70369d'; PUR='#b973fe'; DR='#8c1450'; PINK='#ff2285'; BLUSH='#ff94bd'
BR='#a94d37'; OR='#ff8a18'; Y='#ffef8c'
SWATCH=(G,R,A,PUR,OR,BLUSH,CY)

def key(i,*pairs):return unroll(i,pairs)

class Pen:
    def __init__(self,d,x,y,r=0,z=1):
        self.d=d;self.x=x;self.y=y;self.r=r;self.z=z;self.c=z*cos(r);self.s=z*sin(r)
    def at(self,x,y):return self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y
    def local(self,x,y,r=0,z=1):return Pen(self.d,*self.at(x,y),self.r+r,self.z*z)
    def points(self,xy):return [q(*self.at(x,y)) for x,y in xy]
    def fill(self,c,xy,edge=None,w=1):
        a=self.points(xy)
        self.d.polygon(a,c)
        if edge:self.d.line(a+a[:1],edge,max(1,round(w*self.z)),joint='curve')
    def line(self,c,w,*xy):
        self.d.line(self.points(xy),c,max(1,round(w*self.z)),joint='curve')
    def disc(self,x,y,w,h,c,edge=None,ew=1):
        n=20 if w+h>9 else 12
        self.fill(c,[(x+w*cos(tau*k/n),y+h*sin(tau*k/n)) for k in range(n)],edge,ew)
    def medal(self,x,y,r,c=G,edge=K,ang=0):
        self.fill(c,[(x+v*r*sin(ang+.2*pi*k),y-v*r*cos(ang+.2*pi*k)) for k in range(10) for v in [(.5 if k%2 else 1)]],edge)
        if self.z*r>3.3:self.line(W,1,(x-1,y-1),(x,y-2))

def player(look):
    if not look:return rig()
    from cards import cast
    return cast(look)

def actor(i,head,waist,chest,feet,targets,reach,face,amp,spread,lag,*,snow=False,over=None,look=None):
    # Solve the two elbows around the contact points; balance.palm moves the
    # resulting finger sprites with the sleeve when the upper body leans.
    snow=snow or look=='elf'
    if snow:
        import elf, elfhands, elfpose
        hero=elf.rig()
    elif look:
        import elfpose
        hero=player(look)
    else:hero=rig()
    limbs=[]
    for j,(x,y) in enumerate(targets):
        a,b=arms.shift(hero.shoulders[j],round(waist[0]),round(chest))
        vx,vy=x+2-a,y-b
        d=max(1,hypot(vx,vy));along=(12**2-15**2+d*d)/(2*d)
        width=sqrt(max(0,12**2-along**2))
        if j and vx<6: width*=max(-1,min(1,vx/4))
        elbow=a+(along*vx-width*vy)/d,b+(along*vy+width*vx)/d
        if j and over is not None:
            # Foreshortened far arm reaches across the top of the toy.
            # Its cuff must stay above the rim, never in the painted panel.
            # As the prop folds away the hand passes close to the
            # shoulder. Swing the elbow out of sight below the rim,
            # so the cuff never turns inside out on a compressed arm.
            around=E(vx,8,21)
            guide=(a+3+6*around,b+12-9.5*around)
            turn=1-E(vx,1,12)
            guide=arms.mix(guide,(a+11.3,b+4.8),turn)
            elbow=arms.mix(elbow,guide,max(over,turn*E(vx,-7,-3)))
        hx,hy=round(waist[0]),round(chest)
        limbs.append((arms.mix(arms.shift(hero.elbows[j],hx,hy),elbow,reach),
                      arms.mix(arms.shift(hero.palms[j],hx,hy),(x+2,y),reach)))
    im,palms=hero.assemble(*head,*waist,chest,feet,[(0,0)]*2,face,i*tau/92,amp,spread,lag,arm_path=limbs if reach>.004 else None)

    if round(head[1]) < -2:
        bridge=blank();d=ImageDraw.Draw(bridge)
        for px in [56,100]:
            xx=px+round(head[0]);yy=77+round(head[1])
            path(d,[(xx,yy),(xx,82)],K,10)
            path(d,[(xx,yy),(xx,82)],'#ffc254' if snow else hero.hair if look else '#0046ce',6)
        bridge.alpha_composite(im);im=bridge
    # Reproduce the near limb on its own plate. The other stays baked into
    # the doll, behind the entire toy. Its palm is revealed by the silhouette.
    layer=blank()
    if reach>.004:
        shoulder=arms.shift(hero.shoulders[0],round(waist[0]),round(chest))
        if snow or look:
            el,pt,kind=elfpose.solve(hero,0,'',0,shoulder,round(waist[0]),round(chest),head,(0,0),limbs)
            sh,el,pt=[balance.palm(point,round(head[0])) for point in (shoulder,el,pt)]
            hero.sleeve(layer,0,sh,el,tuple(map(round,pt)),kind)
        else:
            arms.sleeve(layer,0,shoulder,*limbs[0])
            layer=balance.align(layer,round(head[0]),round(head[1]))
    return im,palms,layer

def hold(im,palms,near,scale,over=True,snow=False,tuck=0):
    """The near forearm crosses the plate. Only the far fingertips curl
    around its lip. The heel of that hand is already in the back cel."""
    im.alpha_composite(near)
    if scale<.4:return
    d=ImageDraw.Draw(im)
    if snow:
        import elfhands
        elfhands.grip(im,0,palms[0])
    else:arms.grip(d,*palms[0])
    if scale<.7:return
    x,y=palms[1]
    finger=Pen(d,x,y,0,1.16 if snow else 1)
    v=1 if over else -1
    lo='#910432' if snow else '#ec8b7c'
    mid='#eb1249' if snow else '#fccdb6'
    hi='#ff6778' if snow else '#fff1d5'
    if not over:
        # The back wrist is already visible below the fin. Add just the
        # curled pinkie and fingertips on the lip, never a second palm.
        if tuck>.7:
            finger.fill(K,[(-4,3),(-4,0),(-2,-2),(2,-2),(3,-1),(3,3),(1,4),(-2,4)])
            finger.fill(lo,[(-3,2),(-3,0),(-2,-1),(2,-1),(2,3),(-2,3)])
            for k in (-2,0,2):finger.line(mid,1,(k,-1),(k,2))
            return
        finger.fill(K,[(-4,-2),(-3,-5),(1,-5),(3,-4),(4,-1),(3,2),(1,4),(-2,3),(-4,1)])
        finger.fill(lo,[(-3,-2),(-2,-4),(1,-4),(2,-3),(3,0),(2,2),(0,3),(-2,2)])
        finger.fill(mid,[(-3,-1),(-2,-4),(1,-4),(2,-3),(2,1),(-2,1)])
        finger.line(hi,1,(-2,-3),(0,-3))
        finger.line(lo,1,(-1,-2),(-1,-4))
        finger.line(lo,1,(1,-2),(1,-4))
        return
    finger.fill(lo,[(-4,0),(-4,3*v),(-2,5*v),(2,5*v),(4,3*v),(4,0),(2,-2*v),(-2,-2*v)],K)
    finger.fill(mid,[(-3,0),(-3,3*v),(-1,4*v),(2,4*v),(3,2*v),(2,-1*v),(-2,-1*v)])
    finger.line(hi,1,(-2,v),(0,v))
    for u in (-1,1):finger.line(lo,1,(u,3*v),(u,4*v))

def bubble(d,x,y,r,c=CY):
    if r<.6:return
    oval(d,x,y,r,r,None,c)
    if r<3:return
    path(d,[(x-r*.85,y-r*.3),(x-r*.47,y-r*.8),(x-r*.16,y-r*.85)],ICE,2)
    path(d,[(x+r*.6,y+r*.58),(x+r*.15,y+r*.91),(x-r*.3,y+r*.87)],BLUSH,1)
    oval(d,x-r*.43,y-r*.47,.8,.8,W)

def sparks(d,i,start,x,y,r,n=9,speed=31,turn=0):
    for j in range(n):
        u=(i-start-j%3)/(speed+(j%4)*2)
        if not 0<u<1:continue
        a=turn+tau*j/n;h=(1-(1-u)**2)*r*(.77+.23*(j%2))
        rx=max(0,min(r,150-x if cos(a)>0 else x-10))
        ry=max(0,min(r,150-y if sin(a)>0 else y-10))
        if x<100 and y<40 and sin(a)>0:ry=min(ry,41-y)
        xx=x+h*cos(a)*rx/r
        yy=y+h*sin(a)*ry/r+u*u*r*(.14 if x<100 and y<40 else .44)
        c=SWATCH[j%7];size=(2.1+j%4)*sin(pi*u)**.6
        if xx<6 or xx>153 or yy<6 or yy>153:continue
        if j%3==0 and u<.66:
            path(d,[(xx-size*cos(a),yy-size*sin(a)),(xx,yy)],c,2)
        else:star(d,xx,yy,size,c)
        if j%2==1 and .18<u<.75:star(d,xx-5*cos(a),yy-5*sin(a),1.3,c)

def shark(p,i,gape,grin,flap,lift):
    # A two-tone wind-up shark with glass visor, folded enamel fins,
    # floppy tail and independent upper / lower smiles.
    ext=9+22*lift
    tail=p.local(-23-ext,0,flap)
    tail.fill(STEEL,[(-1,-6),(-8,-7),(-20,-14),(-19,-6),(-16,0),(-20,10),(-18,13),(-7,8),(-2,7)],K,2)
    tail.fill(R,[(-17,-10),(-8,-5),(-11,-2),(-16,-5)])
    tail.fill(PINK,[(-16,9),(-12,2),(-7,5)])
    tail.line(ICE,1,(-17,-10),(-11,-7))
    tail.line(PUR,2,(-14,-2),(-10,1),(-14,4))
    p.fill(NAVY,[(-29-ext,-8),(-10,-9),(-8,9),(-29-ext,8)],K,2)
    p.fill(STEEL,[(-28-ext,-6),(-14,-6),(-14,1),(-28-ext,1)])
    p.line(CY,1,(-28-ext,-6),(-22,-6))
    p.line(VIO,1,(-28-ext,5),(-22,5))
    stripe=p.local(-23-.5*ext,0,0,min(1,ext*.065))
    stripe.line(PINK,3,(-5,-4),(5,4))
    stripe.line(PINK,3,(-5,4),(5,-4))
    stripe.line(BLUSH,1,(-5,-4),(-2,-2))
    for x in (-28-ext,-21):
        p.fill(OR,[(x,-8),(x+3,-8),(x+3,8),(x,8)],K)
        p.line(Y,2,(x+1,-6),(x+1,-3))
        p.line(G,1,(x+1,-2),(x+1,3))
    fin=p.local(-5+10*lift,-9,.34+.64*E(lift,.24,.9)+.68*P(lift,.03,.89)+.1*sin(i*.17))
    fin.fill(DR,[(-8,1),(-10,-15),(-3,-13),(9,-2),(8,1)],K,2)
    fin.fill(PINK,[(-7,-11),(-3,-10),(3,-3),(-6,-2)])
    fin.line(BLUSH,1,(-7,-11),(-3,-9),(1,-4))
    p.fill(STEEL,[(-19,-7),(-13,-12),(5,-14),(16,-12),(24,-8),(31,-2),(24,9),(10,14),(-12,12),(-19,7)],K,2)
    p.fill(SEA,[(-16,-6),(-11,-10),(6,-12),(18,-9),(21,-7),(7,-1),(-17,-1)])
    p.fill(NAVY,[(-17,4),(3,5),(14,11),(-11,11),(-16,8)])
    p.line(CY,2,(-15,-6),(-10,-9),(2,-10))
    p.line(ICE,1,(-12,-8),(-8,-9),(-3,-9))
    # Inner mouth fans out under the enamel faceplate.
    jaw=p.local(8,1,.33*gape-.02)
    lid=p.local(8,1,-.18*gape)
    p.fill(K,[(3,-3),(15,-3),(35,-4*gape-1),(32,4+9*gape),(16,9+4*gape),(5,7)])
    p.fill(DR,[(7,1),(27,-2*gape),(31,3+6*gape),(16,8+2*gape)])
    if gape>.28:
        p.fill(R,[(15,6),(19,3),(22,2),(27,3),(29,7+gape*3),(20,7)])
        p.line(BLUSH,1,(20,4),(23,3),(25,4))
    jaw.fill(SEA,[(-5,3),(5,5),(26,2),(24,7),(19,10),(3,12),(-6,9)],K,2)
    jaw.fill(CY,[(-3,6),(9,8),(22,6),(18,8),(3,10),(-3,8)])
    jaw.line(ICE,1,(10,9),(18,8))
    for x in (7,16):
        jaw.fill(W,[(x-1,6),(x+3,-.4),(x+8,5)],K)
    lid.fill(NAVY,[(-8,-6),(-5,-14),(5,-14),(17,-11),(24,-7),(29,-2),(28,0),(-5,1)],K,2)
    lid.fill(SEA,[(-6,-7),(-3,-12),(6,-12),(17,-9),(22,-6),(25,-3),(3,-3)])
    lid.fill(CY,[(-4,-12),(6,-12),(17,-9),(21,-6),(11,-8),(1,-9),(-3,-9)])
    lid.line(ICE,1,(-3,-12),(5,-12),(14,-10))
    lid.line(K,2,(21,-5),(23,-4))
    for x in (2,11,20):
        lid.fill(W,[(x,-1),(x+8,-1),(x+4,5 if x<20 else 4)],K)
        lid.line(ICE,1,(x+1,0),(x+6,0))
    lid.fill(K,[(-7,-12),(9,-9),(12,-7),(8,-2),(-2,-2),(-6,-5)])
    if grin:
        lid.line(Y,2,(-3,-5),(0,-8),(4,-8),(7,-5))
    else:
        lid.fill(OR,[(-4,-10),(9,-7),(6,-4),(-1,-4)])
        lid.line(G,2,(-2,-8),(6,-6))
        lid.line(K,2,(4,-8),(4,-5))
        lid.line(W,1,(2,-8),(3,-8))
    p.line(NAVY,2,(-6,-8),(-9,-3),(-9,1))
    p.line(NAVY,2,(-2,-8),(-5,-3),(-5,0))
    p.line(ICE,1,(-8,-6),(-10,-2))
    p.disc(0,3,5,5,BR,K,2)
    p.disc(0,3,3,3,G)
    p.disc(0,3,1,1,NAVY)
    p.line(Y,1,(-2,1),(0,0),(2,1))
    # A stationary little belly pad carries the weight while the pink
    # side fin flaps above the supporting wrist. The hand never follows
    # the moving tip of that fin.
    p.fill(NAVY,[(-22,5),(-18,12),(-14,16),(-8,16),(-3,12),(-1,7)],K,2)
    p.line(SEA,2,(-19,8),(-16,12),(-10,14))
    p.line(OR,2,(-17,12),(-14,14),(-9,14))
    p.line(Y,1,(-17,11),(-15,13))
    fin=p.local(-5,5,.24*sin(.15*i)+.13*gape)
    fin.fill(DR,[(1,-1),(-9,1),(-15,11),(-4,10),(2,5)],K,2)
    fin.fill(PINK,[(-1,1),(-8,3),(-12,9),(-6,7)])
    fin.line(BLUSH,1,(-8,3),(-2,1))

def shark_pose(i):
    active=H(i,0,25,285,311); reach=H(i,4,35,275,306)
    lift=H(i,57,89,229,256)
    z=key(i,(21,0),(44,1.02),(52,.94),(87,1),(249,.94),(266,.87),(282,0))
    catch=P(i,37,31);dip=P(i,97,28);sneeze=P(i,118,25);skip=P(i,145,28)
    happy=P(i,192,24);down=P(i,234,30)
    swing=sin(.123*i)*lift
    shrug=P(i,75,17)+P(i,117,12)+P(i,148,12)
    dx=2*reach-14*lift-2*sneeze-2*skip+dip-2*shrug
    dy=3*catch+3*dip-3*sneeze-2*skip-2*happy+4*down+active*sin(.132*i)
    hx=-3*lift-2*sneeze-skip
    x=86+11*min(z,1)+17*lift-3*sneeze-2*skip+5*P(i,55,36)+3*P(i,227,35)
    y=98+1.5*min(z,1)-37*lift+dy+.7*swing+dip-2*shrug
    r=.09-.5*lift-.09*sneeze-.07*skip+.028*swing-.04*shrug
    p=Pen(None,x,y,r,z)
    return p,active,reach,lift,z,sneeze,skip,dx,dy,hx,shrug

def shoulder(i,look=None):
    p,active,reach,lift,z,sneeze,skip,dx,dy,hx,shrug=shark_pose(i)
    l=p.at(-26-13*lift,-1+10*lift);rhand=p.at(1-14*lift,9+6*lift)
    face='open'
    for a,b,f in [(7,30,'right'),(30,45,'surprise'),(45,72,'right'),(72,81,'closed'),(81,107,'right'),(107,121,'pout'),(121,137,'squeeze'),(137,152,'surprise'),(152,176,'taunt'),(176,192,'right'),(192,220,'laugh'),(220,244,'glee'),(244,268,'right'),(268,283,'surprise'),(283,300,'glee')]:
        if a<=i<b:face=f;break
    im,palms,foreground=actor(i,(dx,dy),(hx,dy*.45),dy*.75,[(0,0),(5*lift,-3*P(i,57,32)-3*P(i,230,28))],[l,rhand],reach,face,active,2*active+4*sneeze+5*skip,[-7*lift-5*sneeze,-2*lift+6*skip],look=look)
    d=ImageDraw.Draw(im);p.d=d

    if lift>.36 and not look:
        # A narrow folded edge of the distant sleeve appears between the
        # collar and the toy, tucked behind both the head and the near arm.
        sx,sy=balance.palm((92+round(hx),85+round(dy*.75)),round(dx))
        crease=Pen(d,sx,sy,.15,1)
        crease.fill('#812059',[(-4,-4),(3,-4),(7,-1),(7,3),(2,5),(-3,4)],K)
        crease.line('#e92e85',2,(1,4),(4,1),(5,-2))
        crease.line('#ff93ab',1,(1,3),(2,2))
    if z>.09:
        gape=key(i,(25,.17),(47,.42),(56,0),(82,.15),(94,.65),(103,.12),(117,.01),(127,1),(140,.61),(151,.27),(158,1),(177,.12),(197,.67),(210,.36),(238,.12),(251,.72),(262,.12))
        shark(p,i,gape,94<=i<103 or 122<=i<138 or 153<=i<170 or 192<=i<231,.19*sin(i*.17),lift)
        # The entire head, including the ear and earring, sits in front
        # of the raised fish. Keep both silhouettes intact on the way up.
        facepiece=blank()
        facepiece.paste(player(look).faces[face],(round(dx),round(dy)))
        im.alpha_composite(balance.align(facepiece,round(dx),round(dy)))
    if 22<=i<284:
        hold(im,palms,foreground,z,over=False,tuck=1-lift,snow=look=='elf')
    # A brief outward twinkle stays inside the pocket cel. The player
    # continues the same curve outside the square, from the exact lip.
    for start in (18,266):sparks(d,i,start,126,102,18,6,22)
    for j in range(3):
        u=(i-13-j*4)/33
        if 0<u<1:bubble(d,120+j*8+5*sin(u*4),107-j*3-28*u,(4+j%2*2)*sin(u*pi)**.6)
    for j,s in enumerate((120,128,151,157)):
        u=(i-s)/19
        if not 0<u<1:continue
        x0,y0=shark_pose(s)[0].at(34,2)
        x=x0+(149-x0)*E(u,0,.9)
        y=y0-18*u
        a=sin(pi*u)**.63
        path(d,[(x-3*a,y+5*a),(x,y)],(Y,BLUSH,ICE,Y)[j],2)
        if j%2:heart(d,x,y,4*a,R)
        else:Pen(d,x,y).medal(0,0,5*a,G,BR,u*2)
        if .25<u<.88:star(d,x-6,y+4,3*a,(G,BLUSH,A,W)[j])
    for j in range(4):
        s=174+9*j;u=(i-s)/37
        if 0<u<1:
            sx,sy=shark_pose(s)[0].at(34,2)
            bx=sx+(148-sx)*sin(u*pi*.75);by=sy-28*u;sz=sin(u*pi)**.56
            bubble(d,bx,by,(5+2*(j%2))*sz)
            if j%2:heart(d,bx,by,3*sz)
    return im

def candy(p,c=R):
    # Tiny wrapped bonbon. Highlights tumble along with the cellophane.
    if p.z<.12:return
    for s in (-1,1):
        p.fill(c,[(s*2,-1),(s*8,-4),(s*7,0),(s*8,4),(s*2,1)],K)
        p.line(W,1,(s*5,0),(s*6,-1))
    p.disc(0,0,4,4,c,K)
    p.line(W,2,(-2,2),(1,-2))

def band(p,x,y,r,w):
    # Bent ribbons of warm metal with alternating rim and reflected sky.
    p=p.local(x,y)
    rim=[(0,-r),(-4,-r+4),(-6,-5),(-6,4),(-4,r-4),(0,r)]
    p.fill(BR,rim+[(u+w,v) for u,v in rim[::-1]],K,2)
    p.fill(OR,[(-1,-r+2),(-4,-5),(-4,4),(-2,r-4),(w-2,r-4),(w-4,5),(w-4,-6),(w-2,-r+2)])
    p.fill(G,[(0,-r+1),(-3,-6),(-4,1),(w-5,1),(w-4,-6),(w-1,-r+1)])
    p.line(Y,2,(-2,-r+4),(w-3,-r+4))
    p.line(Y,1,(-5,-2),(-5,2),(-3,r-4))
    for u,v in [(-1,-r+3),(-4,2),(-1,r-3)]:
        p.disc(u+w*.5-1.5,v,1.2,1.3,BR)
        p.line(W,1,(u+w*.5-2,v-1),(u+w*.5-1,v-1))

def spinner(p,i,turn,spin):
    # A carousel of faceted sweets around a sugar star. Front and rear
    # ellipses give each bead a distinct arc and depth order.
    p.disc(-30,0,10,14,NAVY,K,2)
    p.fill(STEEL,[(-39,-5),(-35,-11),(-29,-13),(-29,10),(-36,8),(-39,4)])
    p.line(PUR,2,(-38,-4),(-35,-9),(-32,-10))
    p.line(PINK,3,(-37,-3),(-35,5))
    p.fill(NAVY,[(-28,-15),(3,-15),(9,-10),(10,11),(5,16),(-27,15),(-33,11),(-35,1),(-33,-10)],K,2)
    p.fill(STEEL,[(-26,-13),(5,-14),(-1,-6),(-3,6),(-27,5),(-30,-7)])
    p.fill(SEA,[(-26,-12),(3,-13),(-1,-6),(-26,-3)])
    p.line(CY,2,(-24,-12),(0,-13))
    p.line(ICE,1,(-19,-11),(-14,-11))
    p.line(VIO,2,(-22,11),(-3,12))
    band(p,-28,0,16,6)
    # A painted pink X, crossed-out eyes, and an enamel monkey sticker.
    p.line(PINK,3,(-23,-6),(-14,3),(-19,6))
    p.line(PINK,3,(-15,-7),(-23,4))
    p.line(BLUSH,1,(-22,-6),(-20,-4))
    p.disc(-12,3,3,3,DR,K)
    p.disc(-2,3,3,3,DR,K)
    p.disc(-7,3,6,6,PINK,K)
    p.line(BLUSH,2,(-10,0),(-7,-1),(-4,0))
    p.line(K,1,(-11,2),(-9,4));p.line(K,1,(-11,4),(-9,2))
    p.line(K,1,(-6,2),(-4,4));p.line(K,1,(-6,4),(-4,2))
    p.line(K,1,(-9,6),(-7,7),(-5,6))
    p.line(ICE,2,(-11,-6),(-7,-9),(-6,-6),(-4,-8))
    band(p,5,0,18,7)
    p.disc(11,0,5,17,NAVY,K,2)
    gems=sorted([(cos(a),sin(a),j) for j in range(6) for a in [turn+j*tau/6]])
    tones=(PINK,R,PUR,PINK,R,CY);lights=(BLUSH,BLUSH,'#dbc4ff',BLUSH,BLUSH,ICE)
    for c,s,j in gems:
        t=12*s;u=7*c
        p.line(K,11,(12+u*.52,t),(27+u*.64,t))
        p.line(DR,8,(12+u*.52,t),(27+u*.64,t))
        p.line(tones[j],5,(12+u*.52,t-1),(27+u*.64,t-1))
        p.line(lights[j],2,(12+u*.52,t-3),(26+u*.64,t-3))
        p.line(BLUSH if j!=5 else W,2,(14+u*.52,t+2),(17+u*.52,t-3))
    # Polished double edge around the rotating candy face.
    band(p,26,0,18,8)
    p.disc(34,0,12,18,BR,K,2)
    p.disc(34,0,11,17,OR)
    p.disc(35,0,10,16,G)
    p.disc(35,0,9,15,NAVY,K)
    for c,s,j in gems:
        x=35+6.8*c;y=11.2*s
        p.disc(x,y,4.4,5.5,DR,K)
        p.disc(x+.4,y-.6,3.2,3.8,tones[j])
        p.line(lights[j],2,(x-2,y-1),(x,y-3),(x+1,y-3))
        p.line(Y if j%2 else W,1,(x-1,y-2),(x,y-2))
        p.line(NAVY,1,(x+2,y+1),(x+1,y+3))
    p.disc(36,0,5,7,BR,K)
    p.medal(37,0,6.4+spin*.6,G,K,turn*.65)
    p.disc(37,0,1.4,1.5,W)
    if spin>.1:
        for k in range(2):
            t=turn*1.7+k*pi
            p.line(ICE if k else Y,2,*[(34+14*cos(t+j*.17),21*sin(t+j*.17)) for j in range(6)])
        x,y=p.at(5,-13)
        star(p.d,x,y,5*spin*P(i%27,0,27),G)

def bow(p):
    if p.z<.08:return
    for s in (-1,1):
        p.fill(DR,[(s*2,1),(s*6,1),(s*12,15),(s*6,12),(s*3,16)],K,2)
        p.line(R,2,(s*4,2),(s*5,8),(s*9,11))
        p.fill(DR,[(0,0),(s*10,-9),(s*16,-10),(s*19,-6),(s*18,7),(s*13,10),(s*4,5)],K,2)
        p.fill(PINK,[(s*3,0),(s*12,-7),(s*15,-7),(s*16,-4),(s*15,6),(s*13,6),(s*4,3)])
        p.line(BLUSH,2,(s*7,-2),(s*12,-6),(s*15,-6))
        p.line(DR,2,(s*3,0),(s*10,-2))
        p.line(R,2,(s*4,2),(s*13,4))
        p.line(W,1,(s*12,-6),(s*14,-6))
    p.disc(0,0,6,6,OR,K,2)
    p.medal(0,0,5,Y,BR)

def streamer(d,i,hub,anchor):
    # One loose ribbon traces a loop before curling into the hair bow.
    if not 158<=i<227:return
    x,y=hub;xx,yy=anchor
    w=E(i,158,205);cut=E(i,185,226)
    trail=[]
    for k in range(58):
        f=cut+(w-cut)*k/57
        a=f*tau
        xp=x+(xx-x)*f**1.58+19*sin(pi*f)+6*sin(2*a)
        yp=y+(yy-y)*(1-(1-f)**2.1)+7*sin(2*a+f*pi)+2*sin(3*a)
        trail.append((xp,yp))
    for col,size in [(DR,5),(R,3),(BLUSH,1)]:path(d,trail,col,size)
    for k in range(0,57,8):
        x,y=trail[k];star(d,x,y,2,G)
    if i<207:
        star(d,*trail[-1],5,W,G)

def shower(d,i):
    # A single outward stream. Avoid crossing the hair, face and costume.
    for j,s in enumerate(range(76,180,7)):
        u=(i-s)/(22+3*(j%3))
        if not 0<u<1:continue
        sx,sy=carousel_pose(s)[0].at(36,-3)
        x=sx+(149-sx)*E(u,0,.75)
        y=sy-(25+9*(j%3))*u-8*sin(pi*u)
        if u<.43:star(d,sx+5,sy-4,5*P(u,0,.43),G)
        r=H(u,0,.23,.66,1)
        p=Pen(d,x,y,u*4+j*.5,r)
        if j%2:candy(p,(PINK,A,PUR,OR)[j//2%4])
        elif r>.2:p.medal(0,0,6,(G,R,A)[j%3],K)
        if .1<u<.87:
            star(d,x-5*sin(6*u),y+7,3*sin(u*pi),SWATCH[j%7])

def carousel_pose(i):
    a=H(i,0,29,301,323);reach=H(i,5,29,286,318)
    z=key(i,(19,0),(43,1.04),(53,.95),(69,.96),(82,1.04),(91,1),(222,1),(250,.96),(269,.97),(290,0))
    lift=H(i,47,78,183,224);brace=H(i,30,59,247,286)
    spin=H(i,56,91,162,211)
    beat=sum(P(i,t,19) for t in (72,93,114,135,156,177))
    flinch=P(i,196,22);laugh=P(i,232,23)+P(i,253,22)
    dx=-4*brace-4*lift-3*beat+3*P(i,46,24)+2*flinch
    dy=3*P(i,34,22)+4*P(i,53,25)-3*beat+sin(.133*i)*a-3*flinch-2*laugh
    hx=-2*brace-2*lift-1.5*beat
    swing=sin(i*.092)*lift
    x=84+14*brace-4*lift-2*beat+2*swing
    y=103+4*brace-3*lift+dy*.8+1.8*swing
    r=.105*brace-.215*lift-.05*beat+.056*swing+.105*P(i,189,33)
    p=Pen(None,x,y,r,z)
    return p,a,reach,z,lift,brace,spin,beat,dx,dy,hx

def powpow(i,look=None):
    p,a,reach,z,lift,brace,spin,beat,dx,dy,hx=carousel_pose(i)
    turn=-.86*E(i,34,65)+sum(.21*H(j,59,94,160,214) for j in range(59,min(i,214)))
    l=p.at(-26,-7);right=p.at(9,-18)
    face='open'
    for start,end,f in [(6,24,'right'),(24,45,'surprise'),(45,60,'right'),(60,74,'pout'),(74,88,'squeeze'),(88,117,'taunt'),(117,144,'laugh'),(144,166,'taunt'),(166,182,'right'),(182,198,'surprise'),(198,211,'squeeze'),(211,230,'surprise'),(230,239,'peek'),(239,267,'glee'),(267,286,'laugh'),(286,307,'bashful')]:
        if start<=i<end:face=f;break
    feet=[(-3*brace,-2*P(i,30,30)-2*P(i,248,35)),(6*brace,-4*P(i,58,26)-3*P(i,228,24))]
    im,palms,foreground=actor(i,(dx,dy),(hx,dy*.51),dy*.82,feet,[l,right],reach,face,a,2*brace+6*beat+2*spin,[-10*lift-4*beat,4*lift+2*beat],over=H(z,.2,.8,2,3),look=look)
    d=ImageDraw.Draw(im);p.d=d
    if z>.09:spinner(p,i,turn,spin)
    if 16<=i<296:
        hold(im,palms,foreground,z,snow=look=='elf')
    for start in (18,269):sparks(d,i,start,124,104,20,7,24)
    if i<32:
        candy(Pen(d,85+14*P(i,0,30),106-14*P(i,0,30),i*.13,H(i,6,16,23,31)),PINK)
    shower(d,i)
    anchor=(52+dx,24+dy)
    streamer(d,i,p.at(36,-3),anchor)
    bz=key(i,(191,0),(210,1.23),(219,.95),(228,1),(259,1),(270,1.12),(284,0))
    bow(Pen(d,*anchor,-.27+.16*sin(i*.28)*H(i,198,205,264,281),bz))
    for start in (197,266):star(d,anchor[0]-10,anchor[1]-5,6*P(i,start,18),G)
    if 235<i<286:
        u=(i-235)/51
        heart(d,132+6*sin(u*4),57-u*34,8*sin(u*pi)**.68)
    return im

def frames(k):
    draw={'shoulder':shoulder,'powpow':powpow}[k]
    n=CLIPS[k][1]
    for i in range(n):
        yield rig().render('stand',0) if i==0 or i==n-1 else draw(i)
