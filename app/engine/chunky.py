"""48 Hz desktop cels from the user's chunky E1–E4 artwork.

Geometry uses the 80-unit drawing grid.  Raster pieces are moved at 2x,
including offset joints, fringe, hair ties and the two independent braids.
All keyed motion uses time in frames.  No alpha blends or frame resampling.
"""
import math
import numpy as np
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent/'base'))
from rig import load, paint
import cast_e as e

CLIPS = {
    'seat':       ('并脚坐', 240, 'seat',  'seat',  'pose'),
    'cross':      ('盘腿坐', 240, 'cross', 'cross', 'pose'),
    'knees':      ('抱膝坐', 240, 'knees', 'knees', 'pose'),
    'seat-cross': ('盘起腿', 42, 'seat', 'cross', 'transition'),
    'seat-knees': ('抱起膝盖', 38, 'seat', 'knees', 'transition'),
    'pet':        ('摸摸头', 112, 'seat', 'seat', 'action'),
    'pout':       ('鼓鼓脸', 104, 'seat', 'seat', 'action'),
    'hello':      ('招招手', 108, 'seat', 'seat', 'action'),
    'heart':      ('送你小心心', 124, 'seat', 'seat', 'action'),
    'monkey':     ('抱紧小猴', 150, 'seat', 'seat', 'action'),
    'bounce':     ('开心弹两下', 82, 'seat', 'seat', 'action'),
    'bubble':     ('吹泡泡糖', 138, 'seat', 'seat', 'action'),
    'peek':       ('躲猫猫', 144, 'seat', 'seat', 'action'),
    'lie':        ('趴着看你', 178, 'seat', 'seat', 'action'),
    'music':      ('跟着哼歌', 164, 'cross', 'cross', 'action'),
    'star':       ('接住星星', 138, 'cross', 'cross', 'action'),
    'doze':       ('抱膝打盹', 210, 'knees', 'knees', 'action'),
    'shy':        ('害羞偷看', 128, 'knees', 'knees', 'action'),
}
FPS = 48
S = math.sin
C = math.cos
TAU = math.tau
K, SKIN, W, P = e.K, e.SKIN, e.WHITE, e.PINK
B, CY, NAVY, GOLD, TROU, BOOT, LACE, TAT, SHADE, FUR, CREAM = (
    (*bytes.fromhex(s),255) for s in ('086eff','00efff','042f83','ffd331','a82367',
    '423a59','5f5375','5d82c9','2b1e40','914e43','ffcd98'))
PALETTE = dict(zip('#sbB+%*@^xyz~afnt', (K, SKIN, B,NAVY,GOLD,TROU,P,W,BOOT,LACE,TAT,SHADE,CY,FUR,CREAM,
                                            (255,133,168,255),(255,224,235,255))))
E1 = e.E1
E2, E3, E4 = (load('E'+str(k)) for k in (2,3,4))


def ease(i, a, b):
    u = max(0, min(1, (i-a)/(b-a)))
    return u*u*(3-2*u)


def hold(i,a,b,c,d):
    return ease(i,a,b)*(1-ease(i,c,d))


def bump(i,a,b):
    return S(math.pi*max(0,min(1,(i-a)/(b-a))))**2


def mix(a,b,k):
    return a+(b-a)*k


def blend(a,b,k):
    return tuple(mix(x,y,k) for x,y in zip(a,b))


def sheet():
    return Image.new('RGBA',(160,160))


def stamp(im,piece,dx=0,dy=0):
    im.paste(piece,(round(2*dx),round(2*dy)),piece)


def tile(pts):
    im=Image.new('RGBA',(80,80))
    for pos,col in pts.items():
        im.putpixel(pos,col)
    return im.resize((160,160),Image.Resampling.NEAREST)


@lru_cache(None)
def block(rows):
    w=max(len(r) for r in rows)
    im=Image.new('RGBA',(w,len(rows)))
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            if c in PALETTE:
                im.putpixel((x,y),PALETTE[c])
    return im.resize((2*w,2*len(rows)), Image.Resampling.NEAREST)


def decal(im,rows,x,y,scale=1):
    if scale<=.04: return
    p=block(rows)
    if scale!=1:
        p=p.resize((max(1,round(p.width*scale)),max(1,round(p.height*scale))),Image.Resampling.NEAREST)
    stamp(im,p,x-p.width/4,y-p.height/4)


def q(p):
    return tuple(round(2*k) for k in p)


def rect(d,x,y,w,h,col):
    d.rectangle((round(x*2),round(y*2),round((x+w)*2)-1,round((y+h)*2)-1),col)


def segment(d,pts,r,col):
    """Stepped, block-ended brush used on the raspberry trousers and long sleeves."""
    for a,b in zip(pts,pts[1:]):
        n=max(1,round(max(abs(a[0]-b[0]),abs(a[1]-b[1]))))
        for j in range(n+1):
            x,y=q(blend(a,b,j/n))
            w=round(2*r)
            h=round(w*.63)
            d.rectangle((x-w,y-h,x+w-1,y+h-1),col)
            d.rectangle((x-h,y-w,x+h-1,y+w-1),col)
            if w>=7:
                v=round(w*.82)
                d.rectangle((x-v,y-v,x+v-1,y+v-1),col)


# Face cels are drawn on a skin-only patch. Do not let a remnant of an
# open-eyed smile peek through a new eyelid or the corner of a smaller mouth.
# Coordinates of these micro cels are in the final 160 x 160 sprite.
BERRY=(90,27,55,255)
ROSE=(242,70,108,255)
BLUSH=(255,110,137,255)
_LIGHT=(255,152,168,255)
_FACE={'#':K, 'm':BERRY, 'r':ROSE, 'p':P, 't':_LIGHT, 'w':W, 'y':GOLD, 'b':BLUSH}
_LIPS={
    'cat':('.....mm.....', 'mm...mm...mm', 'mm..mmmm..mm', '.mmmm..mmmm.', '..mm....mm..'),
    'smile':('mm......mm', 'mmm....mmm', '.mmmmmmmm.', '..mmmmmm..'),
    'grin':('.mmmmmmmmmm.', 'mmmmmmmmmmmm', 'mmrrrrrrrrmm', '.mrrrtttrrm.', '.mmrtttttmm.', '..mmmmmmmm..', '...mmmmmm...'),
    'giggle':('.mmmmmmmm.', 'mmmmmmmmmm', '.mrrrrrrm.', '.mmrtttmm.', '..mmmmmm..'),
    'sing':('..mmmmmm..', '.mmmmmmmm.', 'mmrrrrrrmm', 'mmrrrrrrmm', '.mrttttrm.', '.mmttttmm.', '..mmmmmm..', '...mmmm...'),
    'pout':('...mmmm...', '..mmmmmm..', '.mmm..mmm.', '.mm....mm.'),
    'o':('..mmm..', '.mmmmm.', 'mmrrrmm', 'mmrtrmm', '.mmmmm.', '..mmm..'),
    'tiny':('.mmmm.', 'mmrrmm', 'mmttmm', '.mmmm.'),
    'kiss':('..r..r..', '.rrrrrr.', '.rttttr.', '..rrrr..', '...rr...'),
}
_EYEKEYS={
    'happy':('.....####.....','...########...','..####..####..','.###......###.','###........###','##..........##'),
    'closed':('##..........##','###........###','.############.','...########...'),
    'squint':('..##..........','..#####.......','....######....','.......#####..','.........####.','......######..','...######.....','.#####........','.##...........'),
    'sleepy':('.############.', '##############','.##ww#######..','.##ww#######..','..###pppp###..','...##pppp##...','.....pppp.....'),
    'pout':('##............','####........##','.#############','.##ww########.','.##ww#######..','..##########..','..###pppp###..','...##pppp##...','.....pppp.....'),
    'love':('..pppp..pppp..', '.pppppppppppp.', 'ppwwpppppppppp','ppwwpppppppppp','pppppppppppppp','.pppppppppppp.','..pppppppppp..','...pppppppp...','....pppppp....','.....pppp.....','......pp......'),
    'star':('....######....','..##########..','.#####yy#####.','.#####yy#####.','####yyyyyy####','##yyywwwwyyy##','##yyywwwwyyy##','####yyyyyy####','.#####yy#####.','.#####yy#####.','..##########..','...##pppp##...','....pppppp....')
}


def micro(im,rows,cx,cy,mirror=False):
    x0=cx-len(rows[0])//2
    y0=cy-len(rows)//2
    px=im.load()
    for v,row in enumerate(rows):
        for u,c in enumerate(row[::-1] if mirror else row):
            if c in _FACE: px[x0+u,y0+v]=_FACE[c]


@lru_cache(None)
def head(kind):
    h=dict(e.PARTS['head'])
    # E1's left iris starts two rows higher than its original blink mask.
    # Clear only the ink, keeping the fringe and the earring pristine.
    for x,y in list(h):
        if ((40<=x<=47 and 39<=y<=43) or (32<=x<=36 and 43<=y<=45)
              or (51<=x<=55 and 39<=y<=40)):
            h[x,y]=SKIN
    eye={
        'half':'sleepy','sleepy':'sleepy','closed':'closed','blow':'closed',
        'dream':'closed','kiss':'closed','nibble':'closed','starblow':'star','pinch':'squint','puff':'squint',
        'hug':'squint','pout':'pout','happy':'happy','soft':'happy',
        'bashful':'happy','sing':'happy','star':'star','love':'love',
    }.get(kind,'open')
    styles=('happy','open') if kind=='taunt' else ('open','squint') if kind=='wink' else (eye,eye)
    for j,(x0,y0,x1,y1) in enumerate(((33,31,39,41),(45,28,52,38))):
        if styles[j]!='open':
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    if h.get((x,y)) in e.EYE_INK: h[x,y]=SKIN
    im=tile(h)
    for j,(cx,cy) in enumerate(((73,74),(99,67))):
        style=styles[j]
        if style=='open':
            # Keep both highlights wholly inside their iris, even for glances.
            dx={'left':-1,'right':2}.get(kind,0)
            px=im.load()
            for x in range(cx-8,cx+8):
                for y in range(cy-10,cy+6):
                    if px[x,y]==W: px[x,y]=K
            d=ImageDraw.Draw(im)
            d.rectangle((cx-3+dx,cy-6,cx+dx,cy-3),W)
            if kind=='gasp':
                d.rectangle((cx+1,cy+3,cx+3,cy+5),W)
        else:
            off={'closed':3,'sleepy':3,'pout':1,'happy':1,'squint':0}.get(style,0)
            micro(im,_EYEKEYS[style],cx,cy+off,mirror=bool(j and style in ('squint','pout')))
    d=ImageDraw.Draw(im)
    flush=kind in ('soft','pout','puff','love','hug','bashful','kiss','happy','wink','star','starblow','nibble')
    for j,(x,y) in enumerate(((68,87),(107,80))):
        r=4 if flush else 3
        d.rectangle((x-r,y-1,x+r-1,y+1),BLUSH if flush else P)
        if flush:
            for f in (-2,1):d.rectangle((x+f,y-1,x+f,y+1),P)
    mouth={
        'half':'cat','closed':'cat','soft':'cat','happy':'grin',
        'taunt':'giggle','sing':'sing','dream':'tiny','blow':'tiny',
        'kiss':'kiss','pinch':'giggle','hug':'grin','puff':'pout',
        'pout':'pout','love':'giggle','star':'grin','gasp':'o','wow':'o',
        'sleepy':'tiny','wink':'cat','bashful':'cat','nibble':'o','starblow':'tiny',
    }.get(kind,'cat')
    micro(im,_LIPS[mouth],88,83)
    return im


# Carry only the first few pixels of each braid on the head layer. Both lower
# plaits have two real bands and a curl. Advect strips with a single continuous
# map, overlapping by one pixel on a stretch. The outer curls lag by 90°.
def plait_side(x,y):
    if y<48: return 0
    if x< (33 if y<51 else 30 if y<54 else 27 if y==54 else 23 if y<65 else 26): return -1
    if x>= (54 if y<52 else 56 if y<55 else 60 if y<66 else 55): return 1
    return 0


PLAIT={side:tile({p:c for p,c in E1.items() if plait_side(*p)==side}) for side in (-1,1)}
STRIPS={side:[(y,PLAIT[side].crop((0,y,160,y+5))) for y in range(96,150,4)] for side in (-1,1)}
TORSO=tile({(x,y):c for (x,y),c in E1.items() if 48<=y<=60 and 37<=x<47 and
            (y<51 or (40<=x<=47 or (38<=x<=47 and y>=57)))})
SEATLOW=tile({(x,y):c for (x,y),c in E1.items() if y>=60 and
              ((y>=66 and 30<=x<55) or (64<=y<66 and 32<=x<54) or (61<=y<64 and 33<=x<52))})


def plaits(im,hx,hy,t,energy,spread=0,flick=0,fall=0):
    for j in (-1,1):
        phase=t+j*.46
        anchor=27 if j<0 else 58
        segment(ImageDraw.Draw(im),[(anchor+hx,46+hy),(anchor+hx,50+hy)],3.8,K)
        last=None
        for y,strip in STRIPS[j]:
            a=min(1,(y-96)/41)
            b=ease(a,0,1)
            ripple=energy*(1.30*S(phase-1.68*a)+.57*j*S(phase*1.5-2*a))
            dx=hx*(1-b)+a*(ripple+j*spread)+a*a*j*flick
            dy=hy*(1-b)+b*min(.55,.50*energy*C(phase-1.8*a)+fall)
            # Map the top of the next block to the bottom of this one.
            ay=y+round(2*dy)
            ax=round(2*dx)
            if last is not None:
                ax=max(last[0]-2,min(last[0]+2,ax))
                ay=max(last[1]+1,min(last[1]+5,ay))
            last=ax,ay
            im.paste(strip,(ax,ay),strip)


# Boots are redrawn in profile as each ankle turns away from the viewer.
BOOT_FACE = (
   '...######...', '..########..', '.##xxxxxx##.', '.##xxxxxx##.',
   '##^^^^^^^^##','##^^^^^^^^##','##^^^^^^^^##','##^^^^^^^^##',
   '.##^^^^^^##.', '.##########.', '...######...')
BOOT_DIAG = (
   '..######....', '.##xxxx##...', '.##xxxxx##..','##^^^^^^^##.',
   '##^^^^^^^^##','##^^^^^^^^##','.##^^^^^^^##','.##^^^^^^##.',
   '..#########.', '...#######..')
BOOT_SIDE = (
   '..######.....','..##xx^###...','..##xxxx###..','..##^^^^^^##.',
   '.##^^^^^^^^##','##^^^^^^^^^##','##zzzzzzzzz##','.###########.',
   '...########..')


def boot(im,x,y,j,turn):
    shape=BOOT_FACE if turn<.32 else BOOT_DIAG if turn<.74 else BOOT_SIDE
    if j<0: shape=tuple(r[::-1] for r in shape)
    decal(im,shape,x,y-len(shape)*.5)


def pants(d,points,wide=4.8,shade=False):
    segment(d,points,wide,K)
    segment(d,points,wide-1.7,TROU)
    x,y=points[0]
    if shade:
        rect(d,x-1.5,y-2.5,3.5,1.5,P)


def legs(im,c,k,lift,spread,side=0,ledge=0,kick=0):
    d=ImageDraw.Draw(im)
    if max(c,k,spread,side,ledge)<.025:
        rect(d,31,64,2,4,K)
        stamp(im,SEATLOW)
        return
    hips=[(36,65),(46,65)]
    # The hip stays connected behind both moving knees.
    segment(d,[(36.5,64.5),(46.5,64.5)],3.35,K if c<.24 else TROU)
    knees=[]
    boots=[]
    for idx,j in enumerate((-1,1)):
        x,y=hips[idx]
        kn=(x+j*(.5+7.7*c+spread*2+.3*k),64-2.5*c-10.5*k-1.2*lift)
        # The second foot sweeps behind the first one. The two heels ground
        # independently as the left shin settles on top of the right one.
        bx=x+(.5+j*.1)-j*c*(13 if j<0 else 14.35)+j*spread*3
        by=76+(0 if j<0 else -.5)*c-lift*(4.2 if j>0 else 0)
        if side:
            kn=blend(kn,(31+idx*2,64+idx*5),side)
            bx=mix(bx,51-idx*5,side)
            by=mix(by,70+idx*6,side)
        if ledge:
            bx+=j*ledge*(2.2+kick)
            by-=ledge*(1+max(0,kick*j)*2.3)
            kn=(kn[0]+j*ledge,kn[1]-3*ledge)
        knees.append(kn)
        boots.append((bx,by))
        pants(d,[(x,64),kn],5.2)
    if c<.24:
        # The inner contour belongs to both trouser legs. Painting an outline
        # twice made a near-black square as the heels separated. Fit the cloth
        # between the knees before placing the boots in front.
        bridge=(98,26,72,255)
        paths=[]
        for idx,j in enumerate((-1,1)):
            bx,by=boots[idx]
            last=(bx+j*3.8*c,by-4.9-1.5*c)
            xx,yy=knees[idx]
            track=[(xx,yy),(xx+j*.1,yy+2+c),last]
            segment(d,track,5,K)
            paths.append(track)
        rect(d,38.3,62.4,5.8,3.9,bridge)
        rect(d,40.4,62.2,1.35,3.65,SHADE)
        for idx,j in enumerate((-1,1)):
            xx,yy=knees[idx]
            track=paths[idx]
            segment(d,[(x-.32*j,y) for x,y in track],3.52,TROU)
            # A narrow fold by the seam and a short step of pink at each knee.
            segment(d,[(x-2.9*j,y+1.1) for x,y in track],.66,bridge)
            rect(d,xx-1.5,yy-2.45,3.1,1.35,P if k>.23 else (196,43,111,255))
        for idx in (1,0):
            bx,by=boots[idx]
            boot(im,bx,by,1 if side else 1-2*idx,max(side,c))
        return
    for idx in (1,0):
        j=2*idx-1
        bx,by=boots[idx]
        kx,ky=knees[idx]
        ankle=(bx+j*3.8*c,by-4.9-1.5*c)
        pants(d,[(kx,ky),(kx+j*.1,ky+2+1*c),ankle],5.05,k>.22 or c>.22)
        if c>.5:
            rect(d,ankle[0]+j*.5-1.5,ankle[1]-2.7,2.5,4.8,SHADE)
        if c<.53 or idx==0:
            boot(im,bx,by,-j,c)
    if c>=.53:
        boot(im,*boots[1],-1,c)


# The thumb curls inward. The ochre lower edge separates the fingers from
# the arm, even over a bare cheek or a similarly coloured prop.
_HAND={
    '#':K, 's':SKIN, 'a':(245,146,128,255), 'h':(255,230,202,255)
}
@lru_cache(None)
def mitten(side,wave):
    palm=(
        '....######....',
        '..##########..',
        '.###hhsssss##.',
        '.##hhssssss##.',
        '##sssssssa###.',
        '##ssssss####..',
        '##ssssssaa###.',
        '##sssssssss##.',
        '.##ssssssss##.',
        '.###assssa###.',
        '..##########..',
        '....######....')
    if wave:
        palm=(
            '....###..###....',
            '...##########...',
            '...##s####s##...',
            '...##ss##ss##...',
            '...##ss##ss##...',
            '...##ssasss##...',
            '..###ssssss####.',
            '.##hsssssssaa##.',
            '.##hsssssssss##.',
            '.##sssssssss##..',
            '.###sssssssa##..',
            '..###aassaa##...',
            '...##########...',
            '.....######.....')
    part=Image.new('RGBA',(len(palm[0]),len(palm)))
    for y,row in enumerate(palm):
        for x,c in enumerate(row if side<0 else row[::-1]):
            if c in _HAND:part.putpixel((x,y),_HAND[c])
    return part


def palm(im,x,y,j,gesture=0):
    part=mitten(j,gesture>.38)
    im.paste(part,(round(x*2)-part.width//2,round(y*2)-part.height//2),part)


def grasp(im,hands,sides=(-1,1)):
    """Re-expose the actual palms in front of the object they are holding."""
    for j,(x,y) in zip((-1,1),hands):
        if j in sides:palm(im,x,y,j)


def upper_arm(im,a,b,j):
    d=ImageDraw.Draw(im)
    segment(d,[a,b],3.35,K)
    segment(d,[a,b],2.18,SKIN)
    if j<0:
        for t in (.3,.74):
            x,y=blend(a,b,t)
            rect(d,x-1.08,y-.87,2,1.8,TAT)
    else:
        segment(d,[blend(a,b,.32),blend(a,b,.45)],2,P)


def forearm(im,b,h,j,gesture=0,shoulder=None):
    d=ImageDraw.Draw(im)
    tint=SKIN if j<0 else TROU
    # A single rim around the joint, a tattoo on one side, and a bright
    # wrist band on the other. The wrist is underneath the gripping hand.
    segment(d,[b,h],3.02,K)
    segment(d,[b,h],1.98,tint)
    if shoulder:
        # Cross the inner elbow line with a narrow wedge of skin or cloth.
        # The outer border is continuous, even when the joint is folded.
        reach=math.hypot(shoulder[0]-b[0],shoulder[1]-b[1])
        mid=blend(b,shoulder,min(.48,3.35/max(.01,reach)))
        segment(d,[b,mid],1.72,tint)
    if j<0:
        x,y=b
        rect(d,x-1,y-1,2,2,TAT)
    else:
        segment(d,[blend(b,h,.25),blend(b,h,.32)],1.87,P)
    palm(im,*h,j,gesture)


def limb(im,shoulder,elbow,hand,j,gesture=0):
    upper_arm(im,shoulder,elbow,j)
    forearm(im,elbow,hand,j,gesture,shoulder)


def pose(im,face='open',hx=0,hy=0,t=0,energy=0,c=0,k=0,lift=0,spread=0,
         arms=None,flick=0,fall=0,prop=None,side=0,ledge=0,kick=0):
    # Anchors are not transformed by an overall rotate/scale. Keep both
    # soles and the tail curls on the floor while the cheek descends.
    offx=.26*hx
    offy=.31*hy
    # Rear of the collar, behind both shoulder joints. Add the occluded
    # pixels before translating the plaits so they never expose a pinhole.
    segment(ImageDraw.Draw(im),[(29+hx,48+hy),(41+offx,48+offy),(55+hx,48+hy)],3.6,K)
    plaits(im,hx,hy,t,energy,1.7*c+.5*k+spread,flick,fall)
    d=ImageDraw.Draw(im)
    segment(d,[(41.5+offx,48+offy),(41.5,62)],7.7,K)
    segment(d,[(41.5+offx,50+offy),(41.5,61)],5.8,SHADE)
    stamp(im,TORSO,offx,offy)
    legs(im,c,k,lift,spread,side,ledge,kick)
    roots=[(36.5+offx,51+offy),(50+offx-k,51+offy)]
    # Visible overlap under the hairline makes the neckline continuous.
    segment(d,[(33+offx,48+offy),(50+offx,48+offy)],2.6,K)
    joints=[]
    for idx,j in enumerate((-1,1)):
        start=roots[idx]
        elbow,hand = ((33,57),(28.5,62)) if j<0 else ((51,57),(56,62))
        elbow=blend(elbow,((31,56),(53,56))[idx],c)
        hand=blend(hand,((33.5,61.5),(50,61.5))[idx],c)
        elbow=blend(elbow,((29.5,59),(53.5,59))[idx],k)
        hand=blend(hand,((38.5,60.5),(45,60.5))[idx],k)
        if side:hand=blend(hand,((34,63),(42,65))[idx],side)
        g=0
        if arms and arms[idx]:
            data=arms[idx]
            w,el,ha=data[:3]
            elbow=blend(elbow,el,w)
            hand=blend(hand,ha,w)
            if len(data)>3: g=data[3]
        elbow=(elbow[0]+offx*.55,elbow[1]+offy*.5)
        hand=(hand[0]+offx*.3,hand[1]+offy*.35)
        joints.append((elbow,hand,j,g))
        upper_arm(im,start,elbow,j)
    stamp(im,face if isinstance(face,Image.Image) else head(face),hx,hy)
    if k>.34:
        # The tops of the knees come forward behind the wrapping forearms.
        knee_mask=sheet()
        legs(knee_mask,0,k,lift,spread)
        for j in (-1,1):
            x=(36 if j<0 else 46)+j*(.5+spread*2+.3*k)
            y=64-10.5*k-1.2*lift
            xx=round(2*x)-11
            yy=round(2*y)-11
            extent=round(20*ease(k,.34,.93))
            if extent:
                a=knee_mask.crop((xx,yy,xx+22,yy+extent))
                im.paste(a,(xx,yy),a)
    for idx,joint in enumerate(joints):
        forearm(im,*joint,shoulder=roots[idx] if k<.45 else None)
    if prop is not None:prop(im)
    return tuple(joint[1] for joint in joints)


def blink(i,start):
    a=i-start
    if 0<=a<12:
        return 'half' if a<3 or a>=9 else 'closed'
    return None


def rest(i,n,c,k):
    im=sheet()
    a=i*TAU/(n-1)
    f=blink(i,39+int(17*k)) or blink(i,165-int(20*c)) or ('right' if 88<=i<127 else 'open')
    w=hold(i,75,98,118,145)
    energy=hold(i,0,26,n-25,n-1)
    pose(im,f,.9*w+.3*S(a),-.84*S(2*a)+.14*S(4*a)+.35*w,2*a,energy,c,k)
    return im


def fold(i,n,knees):
    im=sheet()
    t=i/(n-1)
    u=ease(t,.1,.88)
    a=bump(t,.05,.85)
    b=bump(t,.7,1)
    f=blink(i,10) or 'open'
    pose(im,f,-.8*a,1.7*a-.75*b,t*TAU,a,0 if knees else u,u if knees else 0,
        a,.75*a,arms=((a,(29,55),(25,56)),(a,(54,55),(59,56))),flick=a*1.4)
    return im


def close_seams(im):
    """Fill only tiny enclosed pinholes at joints, never the outer contour.

    Require closed diagonals and opposite opaque endpoints. The small
    centre window excludes effects above the face and outside the body.
    """
    a=np.asarray(im.getchannel('A'))==0
    gap=a[74:156,19:141]
    inner=gap[1:-1,1:-1]
    # Only one- and two-pixel holes qualify for filling.
    north=gap[:-2,1:-1]
    south=gap[2:,1:-1]
    west=gap[1:-1,:-2]
    east=gap[1:-1,2:]
    bounded=inner & ~(north&south) & ~(east&west)
    holes=bounded & ~((north|south)&(east|west))
    holes &= ~(gap[:-2,:-2]|gap[:-2,2:]|gap[2:,:-2]|gap[2:,2:])
    for y,x in zip(*np.nonzero(holes)):
        if not a[y+73,x+20] and not a[y+77,x+20] and not a[y+75,x+18] and not a[y+75,x+22]:
            im.putpixel((int(x+20),int(y+75)),K)


def frames(key):
    _,n,_,end,kind=CLIPS[key]
    for i in range(n):
        if kind=='pose':
            im=rest(i,n,key=='cross',key=='knees')
        elif kind=='transition':
            im=fold(i,n,end=='knees')
        else:
            im=action(key,i,n)
        close_seams(im)
        # Put both heels on y=153 on the 160 grid.
        out=sheet()
        stamp(out,im,0,1)
        yield out

# Props. Two colours of pink on the heart, a white highlight, and a dark
# perimeter where a prop can pass over the face or a light wallpaper.
HEART = (
   '..***...***..',
   '.*****.*****.',
   '**@@*********',
   '**@**********',
   '*************',
   '.***********.',
   '..*********..',
   '...*******...',
   '....*****....',
   '.....***.....',
   '......*......')
GLOVE = (
   '....#######..',
   '..##########.',
   '.##@@@@@@@@##',
   '##@@@@@tt@@##',
   '##@t@@t@@t@##',
   '##@t@@t@@t@##',
   '.#tt@@t@@t##.',
   '.##########..',
   '...##bbbbb#..',
   '...##BBBBB#..',
   '...########..')
FLASH = ('...+...','...+...','..+++..','+++@+++','..+++..','...+...','...+...')

def glint(im,x,y,size,col='+'):
    if size>.02:
        decal(im,tuple(r.replace('+',col) for r in FLASH),x,y,size)


def float_heart(im,t,x,y,dx,dy,scale=1):
    if 0<t<1:
        s=hold(t,0,.22,.67,1)
        decal(im,HEART,x+t*dx+1.1*S(TAU*t),y+dy*t,scale*s)


def small_sparkles(im,i,s,pairs):
    for j,(x,y) in enumerate(pairs):
        glint(im,x,y, (.54+j%2*.2)*bump(i,s+j*6,s+j*6+25),['+','~','n'][j%3])


def pat(im,i,n):
    a=hold(i,1,17,85,n-2)
    s=hold(i,9,20,83,99)
    p=(i-16)*TAU/32
    touch=s*(.5+.5*C(2*p))
    x=-1.2*a+1.45*S(p)*s
    y=.28*s+1.5*touch-.42*S(p)*s
    f='soft' if 13<=i<=89 else 'half' if 9<=i<=92 else 'open'
    arms=((s,(29,54),(32,46.8+y)),(s,(55,54),(55,43.5+y)))
    pose(im,f,x,y,p*.8,s,arms=arms,flick=(1.5+.55*C(p))*s)
    if a>0:
        # The hand travels along the actual contour of the fringe.
        tx=13+(17+5.5*S(p))*a
        ty=6+(1.6-2*S(p)+y)*a
        decal(im,GLOVE,tx,ty,a*1.12)
    float_heart(im,(i-18)/43,64,32,6,-17,.71)
    float_heart(im,(i-41)/47,13,40,-4,-20,.55)
    float_heart(im,(i-65)/34,64,32,2,-13,.44)


def pout(im,i,n):
    a=hold(i,3,19,72,n-5)
    tap=bump(i,14,28)+bump(i,27,40)
    p=i*TAU/35
    f='puff' if 12<=i<29 else 'pout' if 29<=i<78 else 'closed' if 8<=i<82 else 'open'
    arms=((a,(30,57),(47,57)),(a,(54,57),(36.5,54)))
    pose(im,f,-1.25*a+.55*S(p*2)*tap,1.3*a+.75*tap+.5*S(p)*a,p,.8*a,arms=arms,flick=a+tap)
    pop=hold(i,15,22,48,64)
    m=('..**..**..','..**..**..','***....***','***....***',
       '..........','***....***','***....***','..**..**..','..**..**..')
    decal(im,m,65+tap,14-1.55*tap,pop*(.86+.25*tap))
    for x,j in [(12,-1),(69,1)]:
        b=bump(i,25,39)+bump(i,45,57)
        y=41-1.5*b
        decal(im,('..###..','.#####.','##@@@##','#@@@@@#','##@@@##','.#####.'),x+j*2.4*b,y,b*.79)


def hello(im,i,n):
    a=hold(i,3,23,77,n-4)
    p=(i-16)*TAU/24
    w=S(p)*a
    f='wink' if 17<=i<44 else 'happy' if 44<=i<80 else 'half' if 14<=i<=83 else 'open'
    arms=((a,(30,58),(24,60)),(a,(57.5,53+w*.8),(63+3.1*w,43.5+1.2*C(p)),a))
    pose(im,f,-1.2*a,.55*w-.35*a,p*.6,a,arms=arms,flick=a)
    small_sparkles(im,i,18,[(68,32),(72,38),(70,27)])
    small_sparkles(im,i,49,[(70,34),(73,40)])


def heart(im,i,n):
    a=hold(i,3,22,74,n-8)
    hold_heart=hold(i,7,25,43,57)
    launch=ease(i,42,101)
    send=hold(i,36,55,67,93)
    f='love' if 19<=i<46 else 'kiss' if 46<=i<71 else 'happy' if 71<=i<99 else 'open'
    hands=(
        (a,(31+5*send,57-2*send),(37+12*send,58-9*send)),
        (a,(53+3*send,56-3*send),(48+12*send,58-9*send)))
    s=hold(i,12,34,84,109)
    bob=.65*S(TAU*i/36)*a
    grips=pose(im,f,-1.25*hold_heart+send,bob+hold_heart-send,TAU*i/73,a,arms=hands,flick=send)
    # Hand-off: the heart starts between both palms and follows a high arc.
    t=ease(i,43,99)
    x=42.5+13*send*(1-launch)+26*launch
    y=54-40*t-5*send*(1-t)+bob
    decal(im,HEART,x,y,s*(1.05+.45*bump(i,25,47)+.19*bump(i,58,83)))
    if i<53:grasp(im,grips)
    float_heart(im,(i-56)/53,55,48,16,-17,.55)
    float_heart(im,(i-68)/40,57,38,-1,-23,.41)
    small_sparkles(im,i,74,[(68,25),(57,15),(72,11)])


def monkey_sprite():
    """Keep E3's tilted face, the peach ear insides and little smile."""
    toy=Image.new('RGBA',(30,29))
    d=ImageDraw.Draw(toy)
    for x,y,r in ((6,10,5),(22,6,5),(14,10,8)):
        d.ellipse((x-r-1,y-r-1,x+r+1,y+r+1),K)
        d.ellipse((x-r,y-r,x+r,y+r),FUR)
    for (x,y),col in E3.items():
        if 30<=x<=54 and 45<=y<=57 and (col in (FUR,CREAM) or
               (37<=x<=47 and 51<=y<=56 and col==K)):
            toy.putpixel((x-28,y-43),col)
    # E3 only has half the ears behind the fingers, restore the inner curves.
    d.ellipse((3,7,8,13), CREAM)
    d.ellipse((21,4,25,9), CREAM)
    d.ellipse((8,6,20,15), CREAM)
    d.rectangle((10,9,11,10),K)
    d.rectangle((18,8,19,9),K)
    d.rectangle((12,13,15,13), K)
    d.point((11,12),K)
    d.point((16,12),K)
    d.rectangle((13,11,14,11), FUR)
    d.rectangle((9,11,10,11),(251,139,140,255))
    d.rectangle((18,10,19,10),(251,139,140,255))
    d.rectangle((8,16,22,28),(0,0,0,0))
    d.rectangle((9,15,20,22),K)
    d.rectangle((10,16,19,21),FUR)
    d.ellipse((12,16,17,21), CREAM)
    for x in (9,16):
        d.rectangle((x,21,x+5,26),K)
        d.rectangle((x+1,21,x+4,25),FUR)
        d.rectangle((x+1,24,x+4,25), CREAM)
    d.rectangle((11,15,18,15),K)
    return toy.resize((60,58),Image.Resampling.NEAREST)


MONKEY=monkey_sprite()


def hug(im,i,n):
    a=hold(i,5,29,111,n-9)
    t=TAU*(i-27)/47
    squeeze=a*(.5-.5*C(t))
    f='hug' if squeeze>.41 else 'soft' if a>.72 else 'closed' if a>.51 else 'open'
    x=1.5*a*S(t)
    y=.9*squeeze+.25*a
    toy_in=hold(i,9,31,116,137)
    def prop(dest):
        if not toy_in: return
        mid_x=42+.8*x
        mid_y=61-1.8*toy_in-1.2*squeeze
        size=round(55*toy_in)
        if size>=1:
            toy=MONKEY.resize((size,size),Image.Resampling.NEAREST)
            stamp(dest,toy,mid_x-size*.25,mid_y-size*.25)
    arms=((a,(30,58),(33+x+.75*squeeze,62-1.35*squeeze)),
          (a,(54,57),(51+x-.75*squeeze,62-1.35*squeeze)))
    grips=pose(im,f,x,y,t,.85*a,spread=1.0*a,flick=.6*squeeze,arms=arms,prop=prop)
    grasp(im,grips)
    for j,s in enumerate([24,46,70,95]):
        float_heart(im,(i-s)/43,(63,14)[j%2],39,5*(-1)**j,-20,(.59,.76)[j%2])


def bounce(im,i,n):
    # Foot lift is ballistic, with a short crouch on both contacts.
    jump=0
    for start,duration,height in [(12,23,3.8),(44,21,3.15)]:
        t=max(0,min(1,(i-start)/duration))
        jump+=4*t*(1-t)*height
    crouch=bump(i,1,15)+bump(i,32,46)+.65*bump(i,62,78)
    v=jump/3.8
    a=hold(i,4,19,62,n-4)
    f='happy' if jump>.72 else 'pinch' if crouch>.62 else 'soft' if a>.3 else 'open'
    arms=((v,(29,49),(22,44)),(v,(56,49),(62,44)))
    tmp=sheet()
    pose(tmp,f,.62*a*S(TAU*i/27),1.75*crouch+.3*v,i*TAU/33,.75*a,
         spread=v*.6,flick=2.55*v,fall=.5*v,arms=arms)
    stamp(im,tmp,0,-jump)
    for j,start in enumerate([8,37]):
        small_sparkles(im,i,start,[(13,37),(66,28),(10,28),(70,19)])
        for q0 in (-1,1):
            t=(i-start-22)/17
            if 0<t<1:
                decal(im,('..++..','++++++','..++..'),41+q0*(14+12*t),73-2*S(math.pi*t),S(math.pi*t))


def bubble(im,i,n):
    t=i*TAU/45
    a=hold(i,11,30,90,n-12)
    inflate=hold(i,19,83,84,87)
    shock=bump(i,83,107)
    f='blow' if 16<=i<83 else 'pinch' if 83<=i<91 else 'gasp' if 91<=i<109 else 'soft' if 110<=i<124 else 'open'
    hx=-1.2*a+1.2*shock
    hy=.6*a*S(t)+.9*shock
    arms=((a,(30,55),(25,51)),(a,(53,55),(59,51)))
    pose(im,f,hx,hy,t,a,arms=arms,flick=shock*2)
    if inflate>.04:
        r=1.6+12*inflate+.37*S(2*t)
        x=44+hx+2*inflate
        y=41.5+hy+3*inflate
        tiled=Image.new('RGBA',(32,32))
        d=ImageDraw.Draw(tiled)
        for rr,col in [(15,P),(13,(255,143,186,255)),(10,(255,179,216,255))]:
            d.ellipse((16-rr,16-rr,15+rr,15+rr),col)
        d.rectangle((8,8,11,12),W)
        d.rectangle((10,6,14,9),W)
        d.rectangle((20,20,22,22),(255,213,233,255))
        size=max(1,round(r*4))
        b=tiled.resize((size,size),Image.Resampling.NEAREST)
        stamp(im,b,x-size/4,y-size/4)
    if 85<=i<115:
        u=(i-85)/30
        for j in range(10):
            phi=j*TAU/10+.4
            dist=9+ease(u,0,1)*(13+j%3*3)
            x=45+C(phi)*dist
            y=44+S(phi)*dist+2.5*u*u
            glint(im,x,y,(1-u)*(.76+j%3*.26),['*','t','n'][j%3])


def peek(im,i,n):
    # Slide the fingertips onto the top edge as the pillow rises.
    # A sleepy cat cushion sits on the same floor as the boots.
    emerge=hold(i,4,33,108,139)
    tuck=bump(i,29,67)+.8*bump(i,92,123)
    t=i*TAU/45
    f='wink' if 63<=i<94 else 'closed' if tuck>.42 else 'half' if tuck>.15 else 'open'
    y=1.1*emerge+6*tuck
    x=1.15*S(t)*emerge
    rim=62-9*emerge-2*tuck
    grips=pose(im,f,x,y,t,.68*emerge,arms=((emerge,(30,55),(33,rim)),(emerge,(53,55),(50,rim))))
    if emerge>.02:
        toy=Image.new('RGBA',(46,29))
        d=ImageDraw.Draw(toy)
        for a,col in [(0,K),(2,CREAM)]:
            d.polygon([(1+a,12),(2+a,a),(6+a,a),(14+a,6+a),(31-a,6+a),(39-a,a),
                       (43-a,a),(44-a,12),(44-a,23-a),(39-a,28-a),(6+a,28-a),(1+a,23-a)],col)
        for x in (7,38):
            d.polygon([(x-2,8),(x+2,8),(x+(-2 if x<20 else 2),4)],(255,142,144,255))
        for x in (14,31):
            d.line([(x-3,14),(x-1,16),(x+1,16),(x+3,14)],FUR,2)
            d.rectangle((x-2,18,x+2,19),(252,131,136,255))
        d.line([(19,18),(21,20),(23,18),(25,20),(27,18)],FUR,2)
        d.rectangle((22,16,23,17),TROU)
        h=round(29*2*emerge)+round(4*tuck)
        w=round(46*2*emerge)
        toy=toy.resize((max(2,w),max(2,h)),Image.Resampling.NEAREST)
        stamp(im,toy,41-w/4,76-h/2)
        grasp(im,grips)
    small_sparkles(im,i,64,[(67,37),(70,29),(65,22)])


def music(im,i,n):
    a=hold(i,5,20,136,n-7)
    t=(i-15)*TAU/43
    beat=C(2*t)
    f='sing' if 19<=i<139 and beat<.24 else 'soft' if a>.56 else 'open'
    wave=1.7*a*S(t)
    arms=((a,(29,56),(27,51+5*C(t))),(a,(54,56),(57,51-5*C(t))))
    pose(im,f,wave,(.72*beat-.21)*a,t,a,c=1,arms=arms,flick=.7*beat*a)
    for j in range(6):
        u=(i-11-19*j)/43
        if 0<u<1:
            z=hold(u,0,.19,.72,1)
            x=68+3*u+2*S(5*u) if j%2==0 else 10-2*u-2*S(5*u)
            y=40-27*u
            score=('...####','...####','...##..','...##..','...##..','.####..','#####..','.###...')
            decal(im,tuple(r.replace('#',['*','b','+'][j%3]) for r in score),x,y,z*(1-.24*(j%2)))
            glint(im,x+(3 if j%2==0 else -3),y+6,z*.57,'+')


STAR=(
    '.......++.......',
    '......++++......',
    '......++++......',
    '.....++@@++.....',
    '++++++@@@@++++++',
    '+++@@@@@@@@@@+++',
    '.+++@@@@@@@@+++.',
    '..+++@@@@@@+++..',
    '...++@@@@@@++...',
    '...++@@@@@@++...',
    '...++@@++@@++...',
    '..+++@++++@+++..',
    '..+++++..+++++..',
    '..+++......+++..')


def catch_star(im,i,n):
    a=hold(i,13,40,94,n-7)
    t=TAU*i/60
    tuck=hold(i,49,76,99,123)
    x=2.05*a-1.32*tuck
    y=.55*a*S(t)+1.16*tuck
    f='right' if 9<=i<38 else 'star' if 38<=i<82 else 'soft' if 82<=i<109 else 'open'
    hands=((a,(35,56),(48-10*tuck,54+6*tuck)),(a,(56,56),(63-15*tuck,54+6*tuck)))
    grips=pose(im,f,x,y,t,a,c=1,arms=hands)
    s=hold(i,5,36,91,117)
    u=ease(i,7,47)
    sx=68-11*u-14*tuck
    sy=8+43*u+4*tuck+.72*S(t)
    decal(im,STAR,sx,sy,s*(1+.16*C(2*t)))
    grasp(im,grips)
    for j in range(4):
        glint(im,sx+C(j*TAU/4+t)*11,sy+S(j*TAU/4+t)*11,s*.59*bump(i,26+j*12,59+j*12),['~','+'][j%2])
    small_sparkles(im,i,93,[(36,51),(51,47),(43,42)])


def doze(im,i,n):
    a=hold(i,1,44,159,203)
    p=TAU*(i-31)/91
    f='closed' if 32<=i<167 else 'sleepy' if (13<=i<32 or 167<=i<178) else 'wow' if 178<=i<191 else 'open'
    x=(-1.25+.65*S(p))*a
    y=(2.3+.72*C(p))*a-1.4*bump(i,173,190)
    pose(im,f,x,y,p,.42*a,k=1)
    for j in range(4):
        u=(i-36-31*j)/55
        if 0<u<1:
            z=hold(u,0,.2,.73,1)
            x=65+5*u+.9*S(TAU*u)
            y=32-23*u
            letter=('bbbbbbb','bbbbbbb','....bb.','...bb..','..bb...','.bb....','bbbbbbb','bbbbbbb')
            decal(im,letter,x,y,z*(.56+.64*u))


def shy(im,i,n):
    a=hold(i,4,23,93,120)
    peek=hold(i,40,51,68,80)
    t=TAU*i/40
    x=.95*S(t)*a-peek
    y=1.9*a-peek
    f='wink' if 48<=i<73 else 'bashful' if 13<=i<101 else 'soft' if 101<=i<116 else 'open'
    hands=((a,(30,48),(35-7.4*peek+x,38+y+4.7*peek)),
           (a,(55,48),(50+x,35+y)))
    pose(im,f,x,y,t,.8*a,k=1,arms=hands)
    float_heart(im,(i-44)/46,64,33,5,-19,.62)
    float_heart(im,(i-63)/40,68,36,3,-13,.39)


def action(key,i,n):
    im=sheet()
    action_fn={'pet':pat,'pout':pout,'hello':hello,'heart':heart,'monkey':hug,'bounce':bounce,
               'bubble':bubble,'peek':peek,'music':music,'star':catch_star,'doze':doze,'shy':shy,'lie':prone}
    action_fn[key](im,i,n)
    return im


# Extract the folded boot in E4, including the mauve heel highlight.
TIP = tile({(x,y):c for (x,y),c in E4.items() if 4<=x<17 and 38<=y<=48}).crop((8,76,34,98))


def prone(im,i,n):
    """Roll left onto elbows, kick the two heels behind, spring back to sit."""
    a=hold(i,9,42,134,168)
    swing=hold(i,7,37,138,171)
    t=TAU*(i-42)/47
    prep=bump(i,1,17)+bump(i,156,n-1)
    squash=bump(i,34,54)+bump(i,124,145)
    f=blink(i,22) or blink(i,89) or blink(i,141) or ('soft' if 51<=i<78 else 'open')
    if a==0 and swing==0:
        pose(im,f,-prep*.5,1.55*prep,t,prep)
        return
    d=ImageDraw.Draw(im)
    x=a*(6+.59*S(t*.54))-.55*prep
    y=14.3*a+.5*a*S(t)+squash+1.55*prep
    hip=blend((41,65),(27,67.5),swing)
    shoulder=blend((42,51),(50,66),a)
    waist=blend((41,61),(39,68.5),swing)
    segment(d,[hip,waist,shoulder],7.5,K)
    segment(d,[hip,waist],5,TROU)
    segment(d,[waist,shoulder],5,SHADE)
    rect(d,waist[0],waist[1]-1,4,3,SKIN)
    rect(d,waist[0]-1,waist[1]-1,2.5,5,GOLD)
    # The heels lead the roll and leave the floor one after the other.
    # Keep both in front of the thighs until the ankles are turned.
    boots=[]
    for j in (1,-1):
        s=1 if j>0 else -1
        kx,ky=blend((41+j*5,64),(15+4*s,70),swing)
        bx=mix(41.5+j*5,15+4*s,swing)
        rise=ease(swing,.14-.06*j,.94)
        by=mix(70.5,52+s*3.4+1.55*s*S(t),rise)-1.42*bump(swing,.13,.97)
        elbow=blend((kx,ky-1),(kx+1,by+6),swing)
        pants(d,[hip,(kx,ky),elbow],5.3,False)
        if swing>.61:stamp(im,TIP,bx-6.5,by-5.5)
        else:boots.append((bx,by))
    for bx,by in boots:boot(im,bx,by+5.5,-1,swing)
    if swing<.028:legs(im,0,0,0,0)
    if a<.38:
        stamp(im,TORSO,a,4*a)
    else:
        badge=(('.++..++.', '...++...', '..++++..', '...++...', '.++..++.'))
        decal(im,badge,shoulder[0]+1,shoulder[1]+1)
    # As the braids meet the floor, the bottom curls stay wide; only the
    # hanging links are foreshortened, with their tips folding outwards.
    for j in (-1,1):
        for row,strip in STRIPS[j]:
            h=(row-96)/52
            dx=mix(x,(5.7 if j<0 else 3.55)*a,h)+a*h*.62*S(t-h+j*.45)
            dy=min(mix(y,ease(swing,0,.03),h),1 if row==148 else (147-row)/2)
            stamp(im,strip,dx,row/2+dy)
    stamp(im,head(f),x,y)
    for idx,j in enumerate((-1,1)):
        p=blend(((36.5,51),(50,51))[idx],((42,61.7),(55,61.7))[idx],a)
        el=blend(((33,57),(51,57))[idx],((39,71.85),(57,71.85))[idx],a)
        ha=blend(((28.5,62),(56,62))[idx],((35+x,46.5+y),(53+x,43.5+y))[idx],a)
        ha=(ha[0]+j*2*bump(a,0,1),ha[1]+3*bump(a,0,1))
        limb(im,p,el,ha,j)
    float_heart(im,(i-41)/53,66,35,5,-17,.72)
    float_heart(im,(i-78)/49,66,36,3,-13,.46)
    small_sparkles(im,i,103,[(70,34),(67,26)])
