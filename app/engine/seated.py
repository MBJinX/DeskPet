"""Grounded blue-haired desktop actions, evaluated at 48 fps on a 160px grid.

All resting poses share the original standing master. Hand-drawn silhouettes for
folded trousers, boots, and fingers are built around the moving joints. The
switches are reversible and frame 0 of each loop doubles as its rest key.
"""
from pathlib import Path
import math
from functools import lru_cache
from contextvars import ContextVar
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent / 'base'))
from acting import blank, curve, span, pulse, expression, bubble, star, heart, line, dot, LIGHT
from cast_d import put
import motions
import balance
import stance

FPS = 48
CLIPS = {
    'cross': ('盘腿坐', 264, 'cross','cross','pose'),
    'knees': ('抱膝坐', 240, 'knees','knees','pose'),
    'side': ('并腿侧坐', 252, 'side','side','pose'),
    'bubble': ('吹泡泡', 160, 'cross','cross','action'),
    'nap': ('抱膝打盹', 246, 'knees','knees','action'),
    'giggle': ('捧脸偷笑', 144, 'side','side','action'),
    'kitten': ('小猫蹭蹭', 216, 'cross','cross','action'),
    'sit-down': ('坐下来', 56, 'stand','cross','transition'),
    'knees-down': ('屈膝坐下', 56, 'stand','knees','transition'),
    'side-down': ('屈膝侧坐', 60, 'stand','side','transition'),
    'fold-knees': ('收腿抱膝', 40, 'cross','knees','transition'),
    'fold-side': ('转身侧坐', 48, 'cross','side','transition'),
    'knees-side': ('松手侧坐', 48, 'knees','side','transition'),
    'cross-edge': ('舒腿坐到卡片边', 56, 'cross','ledge','transition'),
    'knees-edge': ('松手坐到卡片边', 54, 'knees','ledge','transition'),
    'side-edge': ('转身坐到卡片边', 60, 'side','ledge','transition'),
}

# Exact palette sampled from the standing cel.
K, SKIN, PINK, ROSE, STRIPE = '#0e0422', '#fccdb6', '#cd2169', '#8a164c', '#fa4a8e'
INK, VIOLET, GOLD, GLINT = '#2d2433', '#5b4e6d', '#fdd20b', '#fdf2c3'
BLUE, NAVY, ICE = '#006dfc', '#012d7b', '#00fafd'
pi = math.pi
tau = math.tau
sin, cos = math.sin, math.cos


def point(x, y):
    return round(x), round(y)


def mix(a, b, u):
    if isinstance(a, tuple):
        return tuple(mix(x, y, u) for x, y in zip(a, b))
    return a + (b - a) * u


def add(p, q):
    return p[0] + q[0], p[1] + q[1]


def polygon(d, color, vertices):
    d.polygon([point(x, y) for x, y in vertices], color)


def trace(d, col, pts, width):
    line(d, [point(x,y) for x,y in pts], col, width)


costume = ContextVar('floor_costume', default=None)


def rig():
    return costume.get() or classic_rig()


@lru_cache(None)
def classic_rig():
    h = motions.Standing()
    # Correct the few original edge pixels shared by sleeves and braids. Do this
    # before cutting the arms at their joints so no stray flecks can move away.
    for src,dst,pts in (
        ('armL','plaitL',[(62,89)]), ('armR','plaitR',[(106,103)]),
        ('plaitR','armR',[(94,81),(94,82),(94,83),(95,83)])
    ):
        for p in pts:
            h.layers[dst].putpixel(p,h.layers[src].getpixel(p))
            h.layers[src].putpixel(p,(0,0,0,0))
    for f in ('chew','blow','squeeze','giggle'):
        cel = h.layers['head'].copy()
        put(cel, expression('classic', f, h.art.getpixel((84,57))))
        h.faces[f] = cel
    # Keep the source smile exactly still through half-blinks and glances.
    mouth = h.faces['open'].crop((80,65,92,73))
    for f in ('closed','soft','half','low','right','left'):
        h.faces[f].paste(mouth,(80,65))
    for f in ('closed','sleep','happy','laugh','squeeze','giggle'):
        ImageDraw.Draw(h.faces[f]).rectangle((62,66,64,68),SKIN)
    for f in ('closed','sleep','happy','laugh','wink','squeeze','giggle'):
        ImageDraw.Draw(h.faces[f]).line((94,64,103,64),SKIN)
    import classicface
    classicface.refine(h.faces,tilted=True)
    # Retain the exact standing face until the head rolls into the seated pose.
    neutral=h.faces['open'].copy()
    classicface.cat(neutral)
    h.art.paste(neutral, (0,0), neutral)
    return h


# Shoulder plane, offsets for head / hips. The shoulder line settles toward
# the supporting leg in the side pose. The garment's belt stays on the hips.
BODY = {
    'stand': ((0,0),(0,0),(0,0)),
    'ledge': ((0,0),(0,0),(0,-2)),
    'cross': ((0,21),(0,21),(0,21)),
    'knees': ((0,24),(0,25),(0,23)),
    'side': ((-5,24),(-6,24),(-1,24)),
}
# Leg keys (hip, knee, ankle, boot direction: -1 left, 0 front, +1 right).
# Floor contact is y152. The shin in front passes over the opposite boot.
LEGS = {
    'stand': (((73,113),(70,123),(71,136),0), ((89,113),(91,123),(90,136),0)),
    'ledge': (((73,111),(68,111),(66,124),0), ((89,111),(92,121),(91,135),0)),
    'cross': (((73,133),(56,131),(82,145),1), ((89,133),(104,132),(70,145),-1)),
    'knees': (((72,131),(71,117),(70,136),0), ((90,131),(90,116),(91,136),0)),
    'side':  (((75,135),(61,134),(96,138),1), ((86,137),(62,140),(89,144),1))
}
# Shoulder, elbow and palm centres. Arms are not stretched to reach props.
ARMS = {
    'stand': (((72,85),(69,96),(63,112)), ((92,85),(94,96),(101,112))),
    'ledge': (((72,85),(62,97),(59,111)), ((92,85),(101,97),(105,111))),
    'cross': (((72,106),(63,117),(68,131)), ((92,106),(100,117),(94,131))),
    'knees': (((70,109),(57,122),(76,128)), ((93,109),(104,122),(86,128))),
    'side':  (((67,109),(60,121),(69,132)), ((87,109),(94,122),(82,134)))
}


def boot(d, ankle, direction, side):
    """Fitted boot profiles. The toe lengthens as it turns out from under the cuff."""
    x, y = ankle
    u = abs(direction)
    s = 1 if direction > 0 else -1
    # Both toe profiles are mirrored from the positive silhouette.
    def shape(c, front, turned):
        pts = []
        for (ax,ay), (bx,by) in zip(front,turned):
            pts.append((x+s*mix(ax,bx,u), y+mix(ay,by,u)))
        polygon(d,c,pts)
    shape(K,[(-7,-3),(6,-3),(7,2),(7,6),(9,8),(9,13),(7,16),
             (-7,16),(-9,14),(-9,9),(-7,7),(-7,3)],
            [(-3,-7),(6,-7),(8,-6),(9,-4),(14,-4),(17,-1),(17,5),
             (15,7),(3,7),(0,6),(-2,5),(-3,1)])
    shape(INK,[(-5,-2),(5,-2),(5,5),(7,9),(7,13),(6,14),(-6,14),(-7,12),(-7,9),(-5,6)],
              [(-2,-6),(5,-6),(8,-3),(13,-2),(15,0),(15,5),(3,5),(0,4),(-1,4),(-1,0)])
    shape(STRIPE,[(-3,-1),(2,-1),(2,4),(-3,4)],
                 [(-1,-5),(4,-5),(4,2),(-1,2)])
    shape(VIOLET,[(-3,4),(2,4),(2,6),(-3,6)],
                 [(4,-5),(6,-5),(6,3),(4,3)])
    shape(GOLD,[(4,2),(5,2),(5,5),(4,5)],
               [(4,-5),(6,-5),(6,-3),(4,-3)])
    shape(GOLD,[(-6,2),(-5,2),(-5,5),(-6,5)],
               [(4,2),(6,2),(6,4),(4,4)])
    shape(VIOLET,[(-7,10),(-4,8),(4,8),(7,10),(7,12),(4,12),(2,11),(-6,11)],
                 [(7,0),(9,-2),(13,-2),(15,0),(15,3),(13,2),(11,1),(8,3)])


def leg(im, key, k, fold=1.):
    """Bell-shaped cuff, curved piped seam and a torn patch on the right knee."""
    if costume.get():
        return costume.get().legwear.draw(im,key,k,fold)
    d=ImageDraw.Draw(im)
    hip, knee, ankle, direction = key
    a, b = knee
    u, v = ankle[0]-a, ankle[1]-b
    length = max(1, math.hypot(u,v))
    # Unit vectors along the shin, and across it.
    u,v = u/length,v/length
    def local(w,z):
        return (a+u*w-v*z, b+v*w+u*z)
    def path(col, pts):
        polygon(d, col, [local(*q) for q in pts])
    def hem(col, r):
        path(col, [(-5,-r+1),(0,-r),(length*.60,-r+1),(length-5,-r+1),
                   (length-2,-r+2),(length,-r+3),(length-1,-3),(length-1,3),(length,r-3),
                   (length-3,r-2),(length-6,r-.5),(length*.5,r),(0,r),(-5,r-1)])
    # Behind the shin: tucked thigh beneath the belt.
    # As a knee comes up, its thigh is behind its own shin. Narrow that
    # hidden profile rather than letting two outlines meet between the boots.
    tucked = 1-curve(b,119,126)
    r = 19-2*round(3*tucked)
    trace(d, K, [hip,knee], r)
    trace(d, ROSE, [hip,knee], r-4)
    trace(d, PINK, [add(hip,(0,-4)),add(knee,(0,-4))], 6)
    boot(d, ankle,direction,k)
    # One continuous perimeter around knee and cuff. Draw the dark piping
    # from the top of the round knee through to the ankle.
    radius = round(8+2*fold)
    dot(d,a,b,radius,K)
    hem(K,9)
    dot(d,a,b,radius-2,PINK)
    hem(PINK,7)
    if fold<1:
        # As her thighs pivot outward, expose the overlap at each knee.
        width = round(13*(1-fold))
        if width:
            trace(d,PINK,[hip,knee],width)
            if width>3:
                trace(d,ROSE,[hip,knee],max(1,width//2))
    for x,y in [(length-3,0),(length-4,-4),(length-4,4)]:
        dot(d,*local(x,y),2,PINK)
    s = 1 if (direction>=0 and k==1) or direction>0 else -1
    path(ROSE,[(-7,s),(-5,4*s),(0,5*s),(length-8,4*s),(length-4,1*s),
               (length-8,2*s),(0,-1*s),(-4,-2*s)])
    if k:
        polygon(d,SKIN,[(a-4,b-4),(a+1,b-4),(a+2,b-5),(a+5,b-4),(a+5,b-2),
                        (a+6,b),(a+2,b),(a+1,b+1),(a-3,b),(a-5,b-1)])
        d.line((round(a-1),round(b-4),round(a+2),round(b-4)),'#fd9c93',1)


def cloth(im, shoulder, hip, tuck=0.):
    """A shirt with hidden outlines restored; only the abdominal cloth yields."""
    if costume.get():
        return costume.get().cloth(im,shoulder,hip,tuck)
    h = rig()
    chest = h.layers['chest']
    d = ImageDraw.Draw(im)
    sx,sy = shoulder
    hx,hy = hip
    # The source chest is already outlined. A solid backing here is visible
    # whenever she raises her arms, especially between the elbow and the belt.
    # Rebuild only the covered shoulder straps and the narrow sides of the belt.
    for j in (-1,1):
        polygon(d,K,[(82+sx+j*k,v+sy) for k,v in
                     ((2,80),(10,80),(11,84),(8,90),(8,94),(4,94))])
        polygon(d,INK,[(82+sx+j*k,v+sy) for k,v in
                     ((3,81),(8,81),(8,84),(6,89),(6,93),(3,93))])
    polygon(d,K,[(x+hx,y+hy) for x,y in
                ((73,100),(90,100),(94,106),(95,114),(68,114),(69,106))])
    polygon(d,ROSE,[(x+hx,y+hy) for x,y in
                   ((72,107),(92,107),(93,114),(69,114))])
    for y in range(80,117-round(5*tuck)):
        r = curve(y,91,105)
        dx,dy = mix(shoulder,hip,r)
        strip = chest.crop((0,y,160,y+2))
        put(im,strip,dx,y+dy)


TATTOO = '#6d92cd'
SKIN_SHADE = '#ed9487'
SKIN_LIGHT = '#ffe4c7'


def local_axes(start,end):
    x,y = start
    vx,vy = end[0]-x,end[1]-y
    length = max(.01,math.hypot(vx,vy))
    vx,vy = vx/length,vy/length
    def pt(a,b=0):
        return x+vx*a-vy*b,y+vy*a+vx*b
    return length,pt


def band(d,pt,col,start,end,r=3):
    polygon(d,col,[pt(start,-r),pt(start,r),pt(end,r),pt(end,-r)])


def arm(im,j,key,forearm,fingers=True):
    """Two painted profiles with a single continuous elbow, cuff and thumb.

    Only the forearm changes depth. This keeps the back of the elbow rounded
    even with a foreshortened reach, with no resampling of the old cut edge.
    """
    if costume.get():
        return costume.get().arm(im,j,key,forearm)
    shoulder,elbow,palm = key
    d = ImageDraw.Draw(im)
    if not forearm:
        n,p = local_axes(shoulder,elbow)
        for c,r in ((K,5),(SKIN,3)):
            band(d,p,c,0,n,r)
            dot(d,*elbow,r,c)
            dot(d,*shoulder,r,c)
        if j:
            # A high, turned-back cuff on the arm with the striped sleeve.
            band(d,p,ROSE,max(0,n-4.5),n)
            band(d,p,STRIPE,max(0,n-3.5),max(0,n-2))
            dot(d,*elbow,3,ROSE)
        else:
            # Blue cloud wrapping from the deltoid over the outer arm.
            t=max(1,min(n*.29,4))
            polygon(d,TATTOO,[p(a+t,b) for a,b in
                ((-2,0),(-1,-2),(1,-2),(2,-1),(3,-1),(3,1),(5,1),(5,3),
                 (2,3),(1,2),(2,1),(0,1),(0,0))])
            dot(d,*p(t,-.5),1,TATTOO)
        return
    n,p = local_axes(elbow,palm)
    c = ROSE if j else SKIN
    # Lay the rounded cap around, then across the elbow joint. Restore only
    # the small part of the inside bend shared by both segments.
    band(d,p,K,0,n,5)
    dot(d,*elbow,5,K)
    band(d,p,c,0,n,3)
    dot(d,*elbow,3,c)
    m,q = local_axes(elbow,shoulder)
    if m>5:
        band(d,q,c,0,min(6.25,m))
    if j:
        if n>10:
            band(d,p,STRIPE,.4,2.6)
        if n>15:
            band(d,p,STRIPE,5.3,7.2)
    else:
        polygon(d,TATTOO,[p(a,b) for a,b in
                 ((-1,-2),(0,-2),(1,0),(3,1),(3,2),(1,2),(0,1),(-1,0))])
    # Wide bracelet with a lighter external bevel, separate from the palm.
    a = max(.6,n-8)
    clasp = ROSE if j else VIOLET
    rim = STRIPE if j else '#9685ae'
    if n>=8:
        band(d,p,K,a,n-2,5)
        band(d,p,INK,a+.7,n-2)
        band(d,p,clasp,a+1,n-4)
        band(d,p,rim,a+1,a+2.2)
    else:
        # An end-on wrist has a circular cuff around the foreshortened palm.
        dot(d,*p(n*.46),5,K)
        dot(d,*p(n*.46),3,clasp)
        if n>4: band(d,p,rim,.7,1.9,2)
    if fingers:
        hand(im,j,key)


def hand(im,j,key,grip=False):
    """A folded finger profile. The thumb always turns toward the object."""
    if costume.get():
        return costume.get().hand(im,j,key[2],grip)
    _,elbow,palm = key
    d = ImageDraw.Draw(im)
    flip = 1 if j else -1
    # Thumb and knuckles go on top of a handle or writing implement. The
    # bright two-pixel crescent gives the finger pads a readable front edge.
    x,y=point(*palm)
    def points(c,vs):
        polygon(d,c,[(x+a*flip,y+b) for a,b in vs])
    points(K,[(-5,-2),(-3,-4),(2,-4),(4,-2),(4,2),(2,4),
              (-2,4),(-4,2),(-5,0)])
    points(SKIN,[(-4,-1),(-2,-3),(1,-3),(3,-1),(3,1),(1,3),
                 (-2,3),(-3,2),(-4,1)])
    if grip:
        points(SKIN_SHADE,[(-4,-1),(-2,-1),(-1,-2),(0,-2),(-2,0),(-4,0)])
        d.line((x-3*flip,y+1,x-flip,y+1),SKIN_SHADE)
        d.line((x-3*flip,y-2,x-flip,y-2),SKIN_LIGHT)
    else:
        d.line((x-3*flip,y,x-flip,y-1),SKIN_SHADE)
        d.line((x-2*flip,y-2,x,y-2),SKIN_LIGHT)


# Top knots and banded curls follow the contour as the long braids spread out.
BRAIDS = (
    ((60,84),(54,92),(49,100),(46,108),(42,116),(39,125),(39,133)),
    ((103,82),(107,90),(111,98),(114,106),(116,114),(121,123),(121,133))
)
GROUNDED = (
    ((60,83),(53,90),(45,96),(37,100),(30,104),(24,110),(22,116)),
    ((103,81),(109,88),(117,94),(125,99),(132,104),(137,110),(138,116))
)


@lru_cache(None)
def _braid_knots(h, idx):
    """Cut rigid locks from the standing master, including the hooked end."""
    master = h.layers['plait'+'LR'[idx]]
    pivots = BRAIDS[idx]
    pieces = [blank() for _ in pivots]
    for pos, color in enumerate(master.getdata()):
        if not color[3]:
            continue
        y,x = divmod(pos, master.width)
        # The seam between two links follows the slant of the plait.
        j = min(range(len(pivots)), key=lambda k:
                (x-pivots[k][0])**2 + (y-pivots[k][1])**2)
        pieces[j].putpixel((x,y),color)
    result = []
    for (x,y),piece in zip(pivots,pieces):
        box = piece.getbbox()
        result.append((piece.crop(box),box[0]-x,box[1]-y))
    return result


def braid(im, idx, head, spread, wave, flick):
    h = rig()
    if costume.get() and h.name in ('clove','chunky'):
        return
    s = idx*2-1
    t = spread
    dx,dy = head
    nodes = []
    for j, src in enumerate(BRAIDS[idx]):
        r = j/6
        gx,gy = GROUNDED[idx][j]
        bend = (sin(wave-r*1.3+idx*.6) - sin(-r*1.3+idx*.6)) * r * (1-.45*r)
        tail = (flick * r**1.4 + t * 1.9 * bend) * s
        x = mix(src[0],gx,t) + dx*(1-.65*r) + tail
        # The last four rows of the curl lie gently on the desktop.
        y = mix(src[1],gy+21,t) + (dy-21*t)*(1-r**1.6)
        nodes.append((x,y))
    if not t and not dx and not dy and not flick:
        put(im,h.layers['plait'+'LR'[idx]])
        return
    d = ImageDraw.Draw(im)
    prev = (59+dx,77+dy) if idx==0 else (103+dx,76+dy)
    # The outside strand turns first at the bend. Locks on the inside
    # retain their original facets longer. Both plaits flex independently.
    # The Firecracker left clasp sits one lock lower on the standing
    # drawing. Slide this one clasp up the bend as the strand turns.
    low_clasp = idx==0 and getattr(h,'name',None)=='firecracker'
    sliding = low_clasp and t<.62
    turns = (.28,.58,.17,.32 if low_clasp else .68,.36,.49,.42)
    standing = _braid_knots(h,idx) if t<.73 else None
    bend = curve(t,.04,.56)
    if bend<1:
        prev = mix(nodes[0],prev,bend)
    width = 3+2*round(4*bend)
    trace(d,K,[prev] + nodes,width)
    dark,main,band_color=(h.hair if costume.get() else (NAVY,BLUE,GOLD))
    trace(d,dark,[prev] + nodes,max(1,width-4))
    for j,(x,y) in enumerate(nodes):
        turn = turns[j]+idx*.043
        if standing and t < turn:
            lock,ox,oy = standing[j]
            put(im,lock,round(x)+ox,round(y)+oy)
            if j==6:
                return  # The original clasp and curl are a single rigid piece.
            continue
        if j!=6 and (j!=2+idx or sliding):
            dot(d,x,y,6,K)
            dot(d,x,y,4,main)
            # Faceted overlap where the two strands meet.
            polygon(d,dark,[(x-3,y+2),(x+1,y+4),(x-2,y+4)])
            if not (sliding and j==3):
                continue
            x,y = mix(nodes[3],nodes[2],curve(t,.32,.62))
        d.rounded_rectangle((round(x)-6,round(y)-4,round(x)+6,round(y)+4),3,K)
        d.rounded_rectangle((round(x)-4,round(y)-2,round(x)+4,round(y)+2),1,band_color)
        d.rectangle((round(x)-2,round(y)-2,round(x),round(y)),GLINT)
    curl = h.layers['plait'+'LR'[idx]].crop((0,132,160,149))
    if idx==0: curl.paste((0,0,0,0),(0,0,45,4))
    else: curl.paste((0,0,0,0),(116,0,160,4))
    dx = nodes[-1][0] - BRAIDS[idx][-1][0]
    dy = nodes[-1][1] - BRAIDS[idx][-1][1]
    put(im,curl,dx,132+dy)


def seat_base(d,hip,seat=1.,tuck=0.):
    if costume.get():
        return costume.get().base(d,hip,seat,tuck)
    # A shallow fabric fold where the heel lifts during a change of pose.
    # This shares its lower contour with the trouser seam at full extension.
    hx,hy=hip
    if seat>.65:
        u=curve(seat,.65,1)
        x,y=point(80+hx,140+12*u-15*tuck)
        for color,w,h in ((K,13,0),(ROSE,11,2)):
            polygon(d,color,[(x-w,y-14),(x+w,y-14),(x+w,y-h-5),
                             (x+w-4,y-h-1),(x+5,y-h),(x-5,y-h),
                             (x-w+4,y-h-1),(x-w,y-h-5)])
    if seat>.2:
        hy-=tuck*10
        d.rounded_rectangle((round(65+hx),round(110+hy),round(97+hx),round(124+hy)),8,K)
        d.rounded_rectangle((round(67+hx),round(111+hy),round(95+hx),round(122+hy)),7,ROSE)


def folded_seam(d,amount):
    if costume.get():
        return
    if amount<.75:
        return
    width=round(3*curve(amount,.75,.95))
    if width:
        polygon(d,ROSE,[(81-width,121),(81+width,121),(81+width,135),
                         (81-width,135)])
        d.line((81,122,81,134),PINK,1)
        d.line((81-width,136,81+width,136),K,1)


def neck(d,head,shoulders):
    start,end=add((82,76),head),add((82,83),shoulders)
    trace(d,K,[start,end],10)
    trace(d,SKIN_SHADE,[start,end],6)


def compose(pose, into=None, progress=0, breath=0, wave=0, nod=0, sway=0, flick=0,
            face='open', cup=0, squeeze=0, offset=0, arc=0, hug=0, pet=None, joints=None, contact=False):
    h = rig()
    if costume.get() and h.name=='chunky':
        return h.compose(pose,face,sway,nod+breath+offset,wave,flick,cup,hug,squeeze,pet)
    im = blank()
    into = into or pose
    v = progress
    descending = pose in ('stand', 'ledge')
    seat = v if descending else 1
    shoulders,head,hip = mix(BODY[pose],BODY[into],v)
    if pose=='ledge' and costume.get() and h.name=='clove':
        head = add(head,(0,-2*(1-v)))
    shoulders = add(shoulders,(sway*.45,offset+breath*.6))
    head = add(head,(sway,offset+breath+nod))
    hip = add(hip,(0,offset*.4))
    d = ImageDraw.Draw(im)
    if pet and pet[0]=='behind':
        put(im,pet[1])
    for j in range(2):
        if pose=='ledge' and seat < .08 and getattr(h,'name',None)!='clove':
            # The two plaits hang wider at the sill. Ease that spread out
            # around the roots before the moving knots take the load.
            import cards
            actor = cards.cast(getattr(h,'name','classic'))
            brace = 1-curve(seat,0,.08)
            actor.braid(im,j,round(head[0]),round(head[1]),0,.67*brace,
                        3.7*brace,1.05*sin(-j*.71)*brace)
        else:
            braid(im, j, head,seat,wave,flick)
    if contact:
        back = im.copy()
    # Seat and shirt, then the two folded legs.
    hx,hy = hip
    seat_base(d,hip,seat,mix(float(pose=='knees'),float(into=='knees'),v))
    neck(d,head,shoulders)
    cloth(im,shoulders,hip,mix(float(pose=='knees'),float(into=='knees'),v))
    arms = []
    for j in range(2):
        a,b,c = mix(ARMS[pose][j],ARMS[into][j],v)
        a = add(a,(sway*.45,offset+.6*breath))
        b = add(b,((1-2*j)*squeeze,offset*.5+.3*breath))
        c = add(c,((1-2*j)*squeeze,-arc*.5))
        s = 2*j-1
        if cup:
            # The hands take an arc across her chest, pivoting at each elbow.
            p = add((81+s*20,90),head)
            q = add((84+s*17,74-2*s),head)
            radius = mix(math.dist(b,c),math.dist(p,q),cup)
            start = math.atan2(c[1]-b[1],c[0]-b[0])
            stop = math.atan2(q[1]-p[1],q[0]-p[0])
            a0 = start + cup * ((stop-start+pi) % tau - pi)
            b = add(mix(b,p,cup),(4*s*sin(pi*cup),0))
            c = add(b,(cos(a0)*radius,sin(a0)*radius))
        if hug:
            b = mix(b,(81+21*s,117+breath*.5),hug)
            c = mix(c,(81+11*s,125+breath*.5),hug)
        if joints is not None:a,b,c=joints[j]
        arms.append((a,b,c))
        arm(im,j,arms[-1],False)
    # The shins pass one another only when folding the legs across the body.
    planted = pose=='stand' and into=='knees'
    legs = [None, None]
    turning = into=='side' and pose!=into
    for j in ((0,1) if pose=='side' else (1,0)):
        z = v
        if descending or into=='knees':
            z = .27*v+.73*curve(v,.12,.96) if descending else v
            z = min(1,max(0,z+(.065 if j else -.065)*sin(pi*z)))
        base,knee,ankle,direction = mix(LEGS[pose][j],LEGS[into][j],z)
        if descending:
            # Hip and knee start to flex before the lifted shoe swings in.
            base = mix(LEGS[pose][j][0],LEGS[into][j][0],v)
            knee = mix(LEGS[pose][j][1],LEGS[into][j][1],v)
        knee = add(knee,((1-2*j)*squeeze,-arc*.45))
        if turning and j==1:
            knee = add(knee,(0,-5*sin(pi*v)))
            # A forward-facing boot starts on the floor. Lift it only as
            # weight transfers, not by nine pixels on the first drawing.
            lift = 1-abs(direction) if pose=='cross' else sin(pi*v)**2
            ankle = add(ankle,(5*sin(pi*v),-9*lift))
        # The rear shoe passes behind its partner. Swing that ankle a
        # little higher to keep both toes visible at the crossing.
        if j==1 and not planted and (descending or into=='knees' and pose!=into):
            ankle=add(ankle,(1.6*sin(pi*z),-4.3*sin(pi*z)**2))
        if not planted and costume.get() and j==1 and pose!=into:
            # The decorated boots are wider than the original trouser
            # cuffs. Raise the far foot before the ankles cross.
            ankle=add(ankle,(0,-6*sin(pi*z)**2))
        # The undersides of the shoes follow a shallow arc while folding.
        if j and not planted:ankle = add(ankle,(0,-arc))
        key = (base,knee,ankle,direction)
        legs[j] = key
        fold = curve(seat,.12,.37)
        if turning and j==1 and v>.4:
            # The nearer foot rolls over the far shin from toe to knee.
            # Advance the overlap along the calf instead of swapping the
            # depth of two whole trouser legs on a single exposure.
            near = blank()
            leg(near,key,j,fold)
            put(im,near)
        else:
            leg(im,key,j,fold)
    if turning and v>.4:
        # Only the overlap changes depth. Pivot the occlusion at the
        # moving toe, then carry it along the calf towards the knee.
        _,knee,ankle,_ = legs[1]
        toe = add(ankle,(8,2))
        if v < .86:
            hidden = Image.new('L',near.size,255)
            radius = (math.dist(toe,knee)+15)*curve(v,.40,.86)
            dot(ImageDraw.Draw(hidden),*toe,round(radius),0)
            near.paste((0,0,0,0),(0,0,160,160),hidden)
        put(im,near)
    folded_seam(d,mix(float(pose=='knees'),float(into=='knees'),v))
    # Clavicle is behind the original head, which always keeps its own angle.
    if isinstance(face,Image.Image):
        plate=face
    else:
        plate=h.faces[face]
        if descending and not costume.get():
            import classicface
            if face in classicface.CAT_FACES:
                plate=plate.copy()
                classicface.cat(plate,v)
    put(im,plate,*head)
    if pet and pet[0]=='lap':
        put(im,pet[1])
    for j in range(2):
        arm(im,j,arms[j],True,False)
    for j in range(2):
        hand(im,j,arms[j],hug>.35)
    if contact:
        return im, back, anchors(arms,legs,shoulders,hip)
    if pet and pet[0]=='front':
        put(im,pet[1])
    return im


def blink(frame, close, n=1):
    d = abs(frame-close)/n
    return 'closed' if d < 1.9 else 'low' if d < 2.9 else 'half' if d < 4 else 'soft' if d < 5 else 'open'


def rests(pose, i, p):
    # Two quiet breathing cycles. The curls answer the shoulders a beat later.
    breath = -1.25*sin(2*p)+.36*sin(4*p)
    first, second = {'cross':(53,183), 'knees':(76,183), 'side':(88,193)}[pose]
    f = blink(i,first) if i<120 else blink(i,second,1.1)
    sway, pinch, dip = .55*sin(p),0,0
    if pose=='knees':
        pinch = .8*pulse(i,126,65)
        dip = 1.3*pulse(i,138,59)
    elif pose=='side':
        sway -= .9*pulse(i,80,87)
        dip = .8*pulse(i,137,54)
    elif pose=='cross':
        dip = 1.1*pulse(i,44,20)
    return compose(pose,wave=p*2,breath=breath,sway=sway,face=f,squeeze=pinch,nod=dip)


@lru_cache(None)
def edge_rest(skin):
    # The card has its own lap, hands and raised left heel. Keep its original
    # registration instead of treating it as a second standing pose.
    if skin == 'clove':
        import clove
        return clove.neutral('ledge')
    import cards
    return cards.doll(skin).idle(0)


def anchors(arms, legs, shoulder, hip):
    return (arms[0] + arms[1] + legs[0][:3] + legs[1][:3] +
            (add((81,94),shoulder), add((81,108),hip)))


@lru_cache(None)
def rest_back(skin, edge):
    im = blank()
    if skin == 'clove':
        return im
    import cards
    m = cards.cast(skin)
    for j in range(2):
        if edge:
            m.braid(im,j,0,0,0,.67,3.7,1.05*sin(-j*.71))
        else:
            put(im,m.layers['plait'+'LR'[j]])
    return balance.align(im)


def lower_to_floor(pose, t, source='stand'):
    """A reversible bend, either on both feet or braced against the sill."""
    h = rig()
    edge = source == 'ledge'
    skin = h.name if costume.get() else 'classic'
    if edge:
        upright = edge_rest(skin)
    else:
        upright = h.art if costume.get() else balance.align(h.art)
    if t == 0:
        return upright.copy()
    v = curve(t, .015, .835)
    tuck = pose == 'knees'
    # On rising, let go of the shins before taking weight on the feet.
    # Reverse the same gesture to close the arms after landing.
    release = curve(t, .31, .91) if tuck else curve(t, .18, .83) if edge else v
    reach = pulse(t, .04, .79)
    dip = 1.25*pulse(t, .65, .24) - .55*pulse(t, .82, .17)
    brace = pulse(t, .015, .52) if edge else 0
    joints = []
    for j, side in enumerate((-1, 1)):
        sh, elbow, palm = ARMS[source][j]
        target = ARMS[pose][j]
        joints.append((add(mix(sh,target[0],v), (0,dip)),
                       add(mix(elbow,target[1],v), (side*3*reach, .5*dip)),
                       add(mix(palm,target[2],release), (side*(4*reach+3*brace), 3*brace-1.4*reach))))
    contact = v < stance.END
    frame = compose(source,pose,v,offset=dip,nod=-1.1*pulse(t,.20,.46),
                    flick=2.3*pulse(t,.29,.56),arc=2.1*reach,face=blink(t,.54,.041),
                    joints=joints,contact=contact)
    align = 0 if skin=='clove' else 1-curve(t,.13,.78)
    if not contact:
        return balance.align(frame,amount=align)
    im,back,current = frame
    rest = anchors(ARMS[source], LEGS[source], BODY[source][0], BODY[source][2])
    return stance.fit(balance.align(im,amount=align), upright, rest, current, v,
                      balance.align(back,amount=align), rest_back(skin,edge))


def shift(key,i,n):
    _,_,src,dst,_ = CLIPS[key]
    t = i/(n-1)
    if dst=='ledge':
        return lower_to_floor(src,1-t,'ledge')
    if src=='stand':
        return lower_to_floor(dst,t)
    else:
        u = curve(t,.045,.86)
        tuck = key=='fold-knees'
        head = -2.5*pulse(t,.07,.59) + 1.0*pulse(t,.68,.24)
        off = -1.3*pulse(t,.13,.56)
        sway = (1.2 if tuck else -2)*pulse(t,.14,.66)
        joints = None
        if src=='knees':
            # Clear the knees before swinging the shins to one side.
            joints = []
            for j,side in enumerate((-1,1)):
                sh,el,palm = mix(ARMS[src][j], ARMS[dst][j], curve(t,.015,.84))
                free = pulse(t,.02,.72)
                joints.append((add(sh,(sway*.45,off)),add(el,(side*free*3,off)),
                               add(palm,(side*8*free,-6*free))))
        return compose(src,dst,u,offset=off,nod=head,flick=1.9*pulse(t,.13,.77),
                       sway=sway,arc=(3 if tuck else 4)*pulse(t,.12,.71),face=blink(t,.52,.042),
                       joints=joints)


def gum(i,n,p):
    t = i*72/(n-1)
    nod = pulse(t,4,7)+pulse(t,10,7)-2*span(t,29,42,43,47)+2*pulse(t,46,6)
    flick = 4*pulse(t,42,13)
    f = ('open' if t<3 or t>=64 else 'chew' if t<14 and t%6<4 else 'soft' if t<14
         else 'blow' if t<43 else 'squeeze' if t<47 else 'surprise' if t<55
         else 'closed' if t<58 else 'wink' if t<63 else 'soft')
    hop = -2.1*pulse(t,42,7)
    breath = -.94*sin(2*p)
    sway = .9*span(t,15,32,40,47)-.9*pulse(t,44,14)
    im = compose('cross',face=f,nod=nod,offset=hop,wave=p,flick=flick,
                 breath=breath,sway=sway,squeeze=1.2*pulse(t,43,14))
    bubble(ImageDraw.Draw(im),t,84+round(sway),90+round(nod+hop+breath),'#56eeff')
    return im


def sleepy(i,n,p):
    sink = span(i,12,84,169,188)
    start = pulse(i,174,22)
    f = ('open' if i<6 or i>=228 else 'soft' if i<13 else 'half' if i<19 else 'low' if i<30
         else 'sleep' if i<178 else 'surprise' if i<197 else 'open' if i<210
         else 'low' if i<216 else 'closed' if i<220 else 'soft')
    im = compose('knees',wave=p*2,face=f,sway=-1.6*sink,nod=4*sink-2.9*start,
                 breath=1.3*sin(2*p),squeeze=1.2*sink,flick=3.5*start)
    d = ImageDraw.Draw(im)
    for j,begin in enumerate((42,84,124)):
        t = (i-begin)/61
        if 0<t<1:
            q = sin(pi*t)
            x,y = point(121+18*t+3.5*sin(t*tau),72-38*t)
            r = round((6+1.5*j)*q**.6)
            if r:
                pts = [(x-r//2,y),(x+r//2+1,y),(x-r//2,y+r),(x+r//2+1,y+r)]
                line(d,pts,K,4)
                line(d,pts,'#beeaff',2)
                star(d,x-10,y+4+sin(pi*t)*5,r/2,'#9d81ff')
    for j in range(2):
        a = pulse(i,177+j*4,15)
        if a>.04:
            trace(d,'#ffbe24',[(120+j*4,52+j*6),(120+j*4+8*a,52+j*6-5*a)],3)
    return im


def glee(i,n,p):
    cup = span(i,6,32,105,138)
    beat = sin(tau*(i-30)/24)*span(i,21,33,92,111)
    f = ('open' if i<10 or i>131 else 'soft' if i<20 else 'happy' if i<32
         else 'giggle' if beat>.28 else 'laugh' if i<101 else 'happy' if i<117 else 'wink')
    im = compose('side',wave=p*2,face=f,cup=cup,nod=1.9*beat,breath=beat,
                 sway=-1.1*cup,flick=1.8*beat)
    d = ImageDraw.Draw(im)
    for j in range(4):
        t = (i-(23+j*19))/45
        if 0<t<1:
            s = 1-2*(j%2)
            x,y = point(76+s*(49+14*t),80-33*t-3*cos(t*tau))
            heart(d,x,y,round(6*sin(t*pi)), '#ff467c' if j%2 else '#f451a4')
            star(d,x+s*7,y+10,round(4*sin(t*pi)),GOLD)
    return im


def frame(key, i):
    _,n,pose,_,kind = CLIPS[key]
    p = tau*i/(n-1)
    if kind=='transition':
        return shift(key,i,n)
    if kind=='pose':
        return rests(pose,i,p)
    if key=='bubble':
        return gum(i,n,p)
    if key=='nap':
        return sleepy(i,n,p)
    if key=='giggle':
        return glee(i,n,p)
    if key=='kitten':
        return kitten(i,n,p)
    raise KeyError(key)


def frames(key):
    for i in range(CLIPS[key][1]):
        yield frame(key,i)


# A small calico with one ginger ear and a turquoise collar. Feet, paws, whiskers
# and tail have separate tracks so it can settle inside the crossed arms.
def calico(i, x, floor, spring, rub, eyes, crouch):
    im = blank()
    d = ImageDraw.Draw(im)
    x,y = point(x,floor)
    fur, sand, orange, blush, soot, ash = '#fff9ed','#f4d5b4','#ffa338','#ff9395','#2b193a','#727097'
    # A bent tail with a pale tip cycling a few frames behind the body.
    wag = sin((i-7)*tau/46)
    pts = [(x-4,y-5),(x-10,y-5),(x-14,y-8),
           (x-16+wag,y-13+3*spring),(x-15+3*wag,y-17+4*spring+2*wag)]
    trace(d,soot,pts,7)
    trace(d,orange,pts,4)
    dot(d,*pts[-1],2,fur)
    # Spine and tiny paws. The hind feet trail in flight.
    h = round(16+3*spring-crouch-2*rub)
    d.rounded_rectangle((x-8,y-h,x+8,y),6,soot)
    d.rounded_rectangle((x-6,y-h+1,x+6,y-2),5,sand)
    d.ellipse((x-5,y-h+3,x+5,y-2),fur)
    for side in (-1,1):
        px = round(x+side*4-spring*3)
        py = round(y-2+spring*2*(1-side))
        d.rounded_rectangle((px-3,py-3,px+3,py+2),2,soot)
        d.rounded_rectangle((px-2,py-2,px+2,py+1),2,fur)
    d.rectangle((x-6,y-h+5,x+6,y-h+7),'#18c8d0')
    dot(d,x,y-h+7,2,soot)
    dot(d,x,y-h+7,1,GOLD)
    # Head leans forward during the jump, then rubs against her chin.
    x += round(spring*3+rub*2)
    y -= h+3
    tilt = round(rub)
    def poly(c,points):
        polygon(d,c,[(x+u,y+v+round(.14*u*tilt)) for u,v in points])
    # Move each ear tip a little when it pricks up.
    for side in (-1,1):
        twitch = round(1.7*pulse(i%83,15+(side+1)*10,10))
        poly(soot, [(side*3,-5),(side*(10+twitch),-11+twitch),(side*11,-10),
                    (side*12,-1),(side*5,1)])
        poly(orange if side<0 else ash,[(side*5,-4),(side*(9+twitch),-9+twitch),
                                       (side*10,-2),(side*5,0)])
        poly(blush,[(side*6,-3),(side*9,-7+twitch),(side*9,-3)])
    poly(soot,[(-10,-4),(-6,-6),(-3,-7),(4,-7),(8,-5),(11,-3),
               (12,0),(12,4),(9,7),(5,8),(-5,8),(-9,7),(-12,4),(-12,0)])
    poly(fur,[(-10,-3),(-6,-5),(-3,-6),(3,-6),(8,-4),(10,-2),
              (11,0),(10,4),(7,6),(-7,6),(-10,4),(-11,0)])
    poly(orange,[(-10,-3),(-6,-5),(-3,-6),(-1,-6),(-2,-3),(-5,0),(-10,1)])
    poly(ash,[(3,-6),(8,-4),(10,-2),(10,0),(6,0),(3,-2)])
    for side in (-1,1):
        cx,cy = x+side*5,y+1+side*tilt
        if eyes:
            d.line((cx-2,cy+1,cx,cy-1,cx+2,cy+1),soot,2)
        else:
            d.rounded_rectangle((cx-1,cy-2,cx+1,cy+1),1,soot)
            d.point((cx,cy-1),fur)
        d.line((cx+side,cy+2,cx+3*side,cy+2),blush,1)
        d.line((cx+4*side,cy+1,cx+8*side,cy),soot,1)
    d.line((x-2,y+3,x-1,y+4,x,y+3,x+1,y+4,x+2,y+3),soot,1)
    d.point((x,y+2),'#f56782')
    return im


def kitten(i,n,p):
    # Two brief floor glints let the visitor appear on a transparent desktop.
    # The first hop lands on her lap. She hugs the kitten before it hops away.
    enter = curve(i,8,23)
    depart = curve(i,192,208)
    first = curve(i,38,66)
    last = curve(i,151,179)
    x = 33+48*first+45*last
    spring = sin(pi*first) + sin(pi*last)
    level = 152 - (first-last)*17 - 25*spring + (1-enter+depart)*34
    cuddle = span(i,52,72,144,161)
    rub = sin((i-75)*tau/38)*span(i,69,82,137,150)
    level += 1.5*rub
    squat = 3*(pulse(i,29,14)+pulse(i,62,12)+pulse(i,139,15)+pulse(i,175,13))
    eyes = 31<=i<39 or 74<i<143 or 180<i<187
    cel = calico(i,x,level,spring,rub,eyes,squat)
    cel.paste((0,0,0,0),(0,153,160,160))
    if i<28 or i>186:
        # Keep the whiskers inside a compact ring while the cat steps through.
        d = ImageDraw.Draw(cel)
        a = span(i,1,10,18,29)+span(i,184,192,203,214)
        if a>.02:
            w = round(a*16)
            d.ellipse((round(x)-w,149,round(x)+w,152),'#2563d6')
            d.ellipse((round(x)-w,149,round(x)+w,151),'#3ff5ff')
            d.line((round(x)-w//2,150,round(x)+w//2,150),LIGHT)
            for j in (-1,1):
                star(d,round(x+j*(w+2)),145+3*j,4*a,STRIPE if j<0 else GOLD)
    mood = ('open' if i<7 or i>=209 else 'left' if i<42 else 'surprise' if i<59
            else 'soft' if i<65 else 'happy' if i<85 else 'laugh' if i<109
            else 'happy' if i<145 else 'wink' if i<161 else 'right' if i<200 else 'closed' if i<205 else 'soft')
    layer = 'lap' if 56<=i<155 else 'front'
    im = compose('cross',face=mood,wave=p*2,nod=1.6*cuddle+.85*rub,
                 breath=1.15*sin(2*p),sway=-2*span(i,10,26,39,63)+1.7*span(i,149,173,194,212),
                 flick=1.8*spring,hug=cuddle,pet=(layer,cel))
    d = ImageDraw.Draw(im)
    for j in range(3):
        a = (i-65-j*21)/48
        if 0<a<1:
            side = 1-2*(j%2)
            ux = 81+side*(29+23*curve(a))
            uy = 111-41*a
            heart(d,ux,uy,round((6 if j!=1 else 5)*sin(a*pi)),'#ff4f8a')
            star(d,ux+7*side,uy+6,round(4*sin(a*pi)),GOLD)
    return im
