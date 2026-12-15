"""Blue-haired walk cels. The cuff pivots on the wrist, separately from the
upper sleeve. Left/right are anatomical: -1 is the cloud tattoo side.
"""
from math import sin, cos, pi, radians, hypot
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import yaw


# Each row is a native 1 px strip. The thumb sits over the curled fingers.
# The three different projections share a graphite fingerless glove heel.
PALMS={
    'easy':(
        '.lllcc.',
        '.sssss.',
        'swsstss',
        'sssstst',
        'ssshst.',
        'tssst..',
        '.tstt..',
        '..tt...'),
    'front':(
        '...llc..',
        '.cssss..',
        '.swsssh.',
        'sssshsts',
        'ssshtstt',
        'tssthst.',
        '.tsthst.',
        '..ttt...'),
    'brush':(
        '..llcc.',
        '.sssss.',
        'sswssst',
        'sssshst',
        'tsshsts',
        '.sststt',
        '.tstst.',
        '..ttt..'),
}


@lru_cache(None)
def shades(far):
    p=yaw.colors(0)
    p.update(t='#f69c89',w='#ffe9ce',h='#ffbf9f',v='#526eae',
             z='#77628b',j='#fa4a8e',o='#542041',q='#ff88a1',i='#ffe68a')
    if far:
        p.update(s='#e6a18b',t='#c27078',w='#ffd2b0',h='#f6b398',u='#536eaa',
                 v='#394a84',r='#761043',j='#ce2e72',o='#4a1837',
                 q='#ed5f86',z='#584969',g='#dd9d16',i='#ffcf75')
    return p


@lru_cache(None)
def fingers(kind,sgn,far):
    rows=PALMS[kind]
    out=Image.new('RGBA',(len(rows[0]),len(rows)))
    d=ImageDraw.Draw(out)
    p=shades(far)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            if c!='.':d.point((x,y),p[c])
    return out if sgn>0 else yaw.flip(out)


def edge(im,black):
    """One pixel diagonally, two on straight edges, as on the original cel."""
    alpha=im.getchannel('A')
    cross=ImageChops.lighter(alpha.filter(ImageFilter.MaxFilter(3)),
                            alpha.filter(ImageFilter.Kernel((5,5),
                              [0,0,1,0,0, 0,0,1,0,0, 1,1,1,1,1,
                               0,0,1,0,0, 0,0,1,0,0],scale=1)))
    out=Image.new('RGBA',im.size,black)
    out.putalpha(cross)
    yaw.put(out,im)
    return out


def sketch(im,j,pose,deg,far=False):
    """Deltoid, bicep, elbow pit, tapered forearm, angled cuff and bent hand."""
    root,el,palm,depth=pose
    origin=(round(min(root[0],el[0],palm[0]))-9,round(min(root[1],el[1],palm[1]))-9)
    width,height=(round(max(q[i] for q in pose[:3]))-origin[i]+11 for i in range(2))
    layer=Image.new('RGBA',(width,height))
    d=ImageDraw.Draw(layer)
    colors=shades(far)
    def xy(x,y):return round(x)-origin[0],round(y)-origin[1]
    def axes(p,q):
        vx,vy=q[0]-p[0],q[1]-p[1]
        n=max(.01,hypot(vx,vy))
        vx,vy=vx/n,vy/n
        def at(a,b=0):
            return xy(p[0]+vx*a+vy*b,p[1]+vy*a-vx*b)
        return n,at
    L,U=axes(root,el)
    M,F=axes(el,palm)
    def paint(at,ink,*pts):
        d.polygon([at(*pt) for pt in pts],fill=colors[ink])
    def band(at,ink,a,b,r=3):
        paint(at,ink,(a,-r),(a,r),(b,r),(b,-r))
    def stitch(at,ink,*pts):
        d.line([at(*pt) for pt in pts],colors[ink])
    def pin(at,ink,a,b):
        d.point(at(a,b),colors[ink])
    # The shoulder starts round, then the outer contour draws in above
    # the elbow. A warm reflected edge and a highlight wrap around the cap.
    paint(U,'t',(-3,-2),(-2,-3),(2,-3.7),(L*.57,-3.0),(L+1,-2.8),
          (L+2,0),(L+1,2.8),(L*.58,3.1),(2,3.65),(-2,3),(-3,2))
    paint(U,'s',(-3,-1),(-2,-3),(2,-3.5),(L*.56,-3),(L,-2.7),
          (L+.9,1.5),(L*.64,2.5),(3,3),(-1,2.5))
    stitch(U,'w',(-1,-1),(0,-2),(2,-2))
    if j<0:
        # The pair of blue curls are carried by two separate bones. Their
        # small gaps are skin, so the drawing stays readable as the arm folds.
        paint(U,'u',(2,-1),(3,-2),(5,-2),(5,-1),(6,0),(5,1),(7,1),
              (8,2),(7,3),(5,3),(4,2),(2,2),(2,1),(4,1),(4,0),(2,0))
        paint(U,'u',(L-5,-3),(L-3,-3),(L-3,-1),(L-1,0),
              (L-1,2),(L-2,2),(L-3,1),(L-4,0),(L-5,0))
        pin(U,'v',5,2)
    else:
        # Pink ribbing starts above the elbow and runs down to the glove.
        band(U,'r',L-5.3,L+1)
        band(U,'j',L-3.3,L-1.4)
        stitch(U,'q',(L-3.3,-2),(L-2,-2))
    # Keep the elbow visible even when the forearm points at the viewer.
    col='r' if j>0 else 's'
    shade='o' if j>0 else 't'
    paint(F,shade,(-2,-2),(-1,-3),(M*.27,-3.25),(M*.70,-2.3),
          (M-2,2.35),(M*.40,3),(1,3.3),(-2,2))
    paint(F,col,(-2,-1),(-1,-2.7),(M*.24,-3.05),(M*.68,-2),
          (M-2,2),(M*.3,2.3),(-1,2))
    if j>0:
        # The front stripe foreshortens into the glove at the top of the arc.
        band(F,'j',1,min(3.1,M-5.1),2.8)
        if M>12:
            band(F,'j',M-9,M-7,2.5)
        stitch(F,'q',(1,-2),(2.5,-2))
    else:
        stitch(F,'u',(-.6,-1),(1,-1),(2,1),(3,1))
        pin(F,'u',1,0)
        if M>12:stitch(F,'w',(4,-2),(5,-2))
    # A seam belongs inside the bent elbow; the exposed outside remains
    # continuous. Set its length from the angle between the bones.
    cross=((el[0]-root[0])*(palm[1]-el[1])-(el[1]-root[1])*(palm[0]-el[0]))/(L*M)
    if abs(cross)>.53:
        inner=-1 if cross>0 else 1
        stitch(F,shade,(1.9,2.45*inner),(3.65,2.5*inner))
    # Flared leather cuff, slate inset, light-catching tab and brass stud.
    # Angle the seam towards the hand to keep both bands visible as it lifts.
    a=max(.5,M-7)
    b=M-2
    paint(F,'k',(a-.4,-3),(a-.3,3),(a+1,3.65),(b,3.3),(b+.5,-3.1),(a+1,-3.65))
    paint(F,'l',(a+.4,-2.7),(a+.4,2.7),(b-.25,2.7),(b-.25,-2.8))
    band(F,'z' if j<0 else 'c',a+.6,.62*a+.38*b,2.8)
    stitch(F,'g',(a+1,-1),(a+1,0),(a+2,0))
    pin(F,'i',a+1,-1)
    # The fingers turn towards the hip as the arm travels inward.
    # The same fingers and the exposed thumb turn inward on the frontal cel.
    direction=-j if deg==0 else j
    kind='easy' if depth<.25 else 'front' if deg==0 else 'brush'
    stamp=fingers(kind,direction,far)
    px,py=xy(*palm)
    yaw.put(layer,stamp,px-stamp.width//2,py-stamp.height//2)
    yaw.put(im,edge(layer,colors['k']),*origin)


def joints(x,top,j,deg,phase,go,spin=0):
    """Two short alternating accents, with both mitts outside the hips."""
    side=j if deg==0 else -j
    # Contacts are a half cycle apart. The wrist overlaps the foot contact
    # by a frame. No arm ever switches sides of the torso during the step.
    swing=side*cos(phase-.14)*go
    bounce=sin(phase)**2*go
    high=max(0,swing)
    low=max(0,-swing)
    root=(x+side*(11.2+.55*low),top+5.1-.55*swing)
    elbow=(x+side*(15.2+1.3*high+.65*low+.8*bounce+2*spin),
           top+16.6-1.3*high+.25*low-2*spin)
    palm=(x+side*(19.5+1.3*low-1.2*high+2.0*bounce+5*spin),
          top+32.6-4.9*high+.75*low+.8*bounce-4.5*spin)
    return root,elbow,palm,swing

def paint(im,poses,deg,behind):
    # A simple top-down sprite reads best as two independent outside contours.
    if behind:return
    for j,pose in poses.items():sketch(im,j,pose,deg)
