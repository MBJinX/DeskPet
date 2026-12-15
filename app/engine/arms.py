"""Joint-centred outline brushes. Contacts are measured on the native grid."""
from math import hypot
from PIL import ImageDraw
K='#0e0422'; SKIN='#fccdb6'; SH='#f88f83'; TAT='#6d92cd'; ROSE='#8a164c';PINK='#fa4a8e'
def mix(p,q,t):return tuple(a+(b-a)*t for a,b in zip(p,q))
def shift(p,dx=0,dy=0):return p[0]+dx,p[1]+dy
def disk(d,p,r,c):
    x,y=map(round,p);d.ellipse((x-r,y-r,x+r,y+r),c)
def stroke(d,p,q,w,c):
    a=tuple(map(round,p));b=tuple(map(round,q))
    d.line([a,b],c,w*2+1)
    disk(d,p,w,c);disk(d,q,w,c)
def sleeve(im,j,shoulder,elbow,hand):
    """Two tapered volumes, then a fitted sleeve and a little curled thumb.
    The line at the inside elbow tucks under the outside edge of the forearm.
    All three anchors are in the same projection as the costume plates.
    """
    d=ImageDraw.Draw(im)
    s=2*j-1
    def axes(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        mag=max(1,hypot(dx,dy))
        return dx/mag,dy/mag
    def P(x):return tuple(map(round,x))
    def cross(q,u,v,w):return shift(q,-v*w,u*w)
    def line(a,b,col,w=1):d.line([P(a),P(b)],col,w)
    def taper(a,b,r0,r1,col):
        i,h=axes(a,b)
        ring=[cross(a,i,h,-r0),cross(b,i,h,-r1),cross(b,i,h,r1),cross(a,i,h,r0)]
        d.polygon([P(q) for q in ring],col)
        disk(d,a,round(r0),col);disk(d,b,round(r1),col)
    m,n=axes(shoulder,elbow);u,v=axes(elbow,hand)
    def high(t,g=0):return cross(mix(shoulder,elbow,t),m,n,g)
    def low(t,g=0):return cross(mix(elbow,hand,t),u,v,g)
    # Continuous shoulder cap and snug wrist. The bicep gets a soft bottom
    # plane, with the ink of the cloud tattoos kept on the left arm.
    taper(shoulder,elbow,5.35,4.5,K)
    taper(elbow,low(.86),4.6,3.85,K)
    taper(shoulder,elbow,3.8,3.0,'#eb9189')
    taper(shift(shoulder,-.45,-.66),shift(elbow,-.3,-.6),3,2.8,SKIN)
    line(high(.03,1.55),high(.27,1.65),'#ffe6ca',1)
    if not j:
        line(high(.13,2.35),high(.16,-1.2),TAT,2)
        line(high(.16,-1.2),high(.46,-2.38),TAT,2)
        line(high(.46,-2.38),high(.6,-.4),TAT,2)
        line(high(.6,-.4),high(.42,.9),TAT,2)
        line(high(.59,2.6),high(.83,1.2),'#6884be',2)
        taper(elbow,low(.73),3,2.2,'#e88b7c')
        taper(shift(elbow,0,-.85),shift(low(.73),0,-.6),2,1.65,SKIN)
        line(low(.04,2.43),low(.28,1.1),TAT,2)
    else:
        taper(high(.68),elbow,3.55,3.1,'#762054')
        line(high(.61,-3.25),high(.61,3.25),'#4e1644',2)
        line(high(.71,-3.1),high(.71,3.12),PINK,2)
        taper(elbow,low(.74),3.14,2.42,ROSE)
        for a in (.05,.41):
            line(low(a,-2.45),low(a+.12,2.61),'#cc296e',3)
            line(low(a,-1.91),low(a+.12,2.58),PINK,2)
        line(low(.11,1.86),low(.29,2.1),'#ff91ad')
    # A dark leather wristband worn over the narrowest part of the sleeve.
    t=1-min(.45,5.9/max(1,hypot(hand[0]-elbow[0],hand[1]-elbow[1])))
    for tt,w,c,b in [(t,3.04,K,3.2),(t-.03,1.94,'#443354',2.8),(t-.045,.7,'#736088',2.2)]:
        stroke(d,low(tt,-b),low(tt,b),round(w),c)
    disk(d,low(t+.04,-1.65*s),1,'#d99a44')
    disk(d,low(t,-1.6*s),0,'#fff3bf')
    # Knuckles, warm lower edge, thumb and a single highlight.
    thumb=low(.962,2.45*s)
    taper(low(.9),shift(hand,.44*u,.44*v),4,4,K)
    disk(d,thumb,2,K)
    disk(d,hand,3,'#e48982')
    disk(d,shift(hand,-.45,-.6),2,SKIN)
    line(low(.948,-1.78*s),shift(hand,u*1.3,v*1.3),SKIN,3)
    disk(d,thumb,1,SKIN)
    line(low(.899,.45*s),low(.977,.72*s),'#ffefd2')
def grip(d,x,y):
    """Near fingers curl over a handle, thumb resting one pixel higher."""
    x,y=round(x),round(y)
    for y0,l,r in ((-4,-1,1),(-3,-3,2),(-2,-4,3),(-1,-4,4),(0,-4,4),(1,-4,4),(2,-3,3),(3,-2,2),(4,-1,1)):
        d.line((x+l,y+y0,x+r,y+y0),K)
        if abs(y0)<4:d.line((x+l+1,y+y0,x+r-1,y+y0),SKIN)
    d.line((x-2,y-2,x,y-2),'#fff1db')
    d.line((x-3,y,x-1,y),SH)
    d.line((x-2,y+2,x,y+2),SH)
    d.line((x+2,y-2,x+2,y-1),SH)
