"""Red velvet mittens and ivory cuffs, drawn in the holiday sprite's own palette."""
from math import hypot
from functools import lru_cache
from PIL import Image,ImageDraw
from arms import stroke,disk,mix,shift
INK='#13021b'
CHERRY='#dc0c41'
DARK='#94042e'
FUR='#fcf4fa'
LILAC='#dbc9e5'
BRASS='#fcc52b'
SKIN='#fcccb6'
ROSE='#fc9c93'
COLOR={'#':INK,'r':CHERRY,'x':DARK,'s':'#6c0122','p':'#ff5871','h':'#ffb59f','a':'#fb0c44','*':BRASS,
       'w':FUR,'i':LILAC,'j':'#fdfb9b','b':'#bc7323','t':'#f98b86'}
# Thumbs lie to the inside of a relaxed hand. For holding a handle the
# curled fingertips and the thumb lie on opposite faces of the object.
GRIP=(
 '...#####....',
 '..##rrr##...',
 '.##rpaaar##.',
 '.#rphaarra##',
 '##raaarxpar#',
 '#aarrxxspar#',
 '#arxxssrrrx#',
 '#rrrraarxxs#',
 '##xrrrxxss##',
 '.##xxxxss##.',
 '..##sss###..',
 '...#####....')
REST=(
 '...#####....',
 '..##rrr##...',
 '.##xaaar##..',
 '.#rappaarr#.',
 '##rapharr###',
 '#raaarrrxar#',
 '#rrrrrxsrrx#',
 '#xrrrxxrrxs#',
 '.#xxxxxxs##.',
 '.##xssss##..',
 '..######....',
 '....##......')
WAVE=(
 '....####.....',
 '...##aa##....',
 '..##rppar#...',
 '..#rpaaar##..',
 '..#raararr#..',
 '.##raararr#..',
 '.#raaarrxr##.',
 '.#raarrrxrr#.',
 '.#raarrrsrx#.',
 '.#rarrxrxrx#.',
 '.#rrrrrrxxs#.',
 '.##xrraxxs##.',
 '..##xxxxs##..',
 '...######....')
CUP=(
 '....####....',
 '...##aa##...',
 '..##appa##..',
 '..#rapaar#..',
 '.##rarrrr##.',
 '.#aaaarrrr#.',
 '.#raarrrxx#.',
 '##arrrrsxx#.',
 '#rrrxxsxrx#.',
 '#rxrxxrrxx#.',
 '#xxrxrrxxs#.',
 '.#ssxxxxs##.',
 '..##sss###..',
 '....###.....')
PEACE=(
 '.###.....###.',
 '##r##...##r##',
 '#rap#...#prr#',
 '#rar##.##rrx#',
 '##rar#.#rrx##',
 '.#rar###rxs#.',
 '.##rar#rrx##.',
 '..#raarrrx#..',
 '..#arrrsxx##.',
 '.##arrxrrrx#.',
 '.#raarrssxx#.',
 '.#rrxxrrrxs#.',
 '.##xrrraxs##.',
 '..##xxxxs##..',
 '...######....')
POINT=(
 '.......###..',
 '......##a##.',
 '......#par#.',
 '.....##arx#.',
 '.....#rar##.',
 '....##rrx#..',
 '...##rrrx#..',
 '..##aarrx##.',
 '.##rpaarra##',
 '.#aarrxxrrx#',
 '.#arrsrxxxs#',
 '.#rrrrrrxs##',
 '.##xxrrxs##.',
 '..##xxxx##..',
 '...######...')
@lru_cache(None)
def handtile(mode,j):
    rows={'grip':GRIP,'rest':REST,'wave':WAVE,'cup':CUP,'peace':PEACE,'point':POINT}[mode]
    im=Image.new('RGBA',(len(rows[0]),len(rows)));d=ImageDraw.Draw(im)
    for y,row in enumerate(rows):
        for x,k in enumerate(row[::-1] if (j and mode!='point') else row):
            if k in COLOR:d.point((x,y),COLOR[k])
    return im
def grip(im,j,xy,mode='grip'):
    """Re-expose only the front mitten on a held object at its actual contact."""
    part=handtile(mode,j)
    x,y=map(round,xy)
    im.paste(part,(x-part.width//2,y-part.height+6),part)

def unit(a,b):
    vx,vy=b[0]-a[0],b[1]-a[1]
    r=hypot(vx,vy)
    if r<.2:return (0,1)
    return vx/r,vy/r


def place(p,d,along,side):
    return (p[0]+along*d[0]-side*d[1],p[1]+along*d[1]+side*d[0])


def at(p,d,u,v):
    return tuple(map(round,place(p,d,u,v)))


def band(d,p,axis,along,radius,ink,width=1):
    d.line([at(p,axis,along,-radius),at(p,axis,along,radius)],ink,width)


def shoulder_cap(d,j,sh,el):
    # Small, gathered shoulder to match the hem. The nearer fold sits in
    # front of the chest. The two gold pixels face the front at every angle.
    axis=unit(sh,el)
    p=place(sh,axis,2.6,0)
    disk(d,p,6,INK)
    disk(d,p,4,DARK)
    disk(d,shift(p,-.6,-1),3,CHERRY)
    disk(d,shift(p,-1.7,-2),1,'#ff5573')
    band(d,p,axis,3,3.6,'#6c0122',2)
    band(d,p,axis,2.3,3.3,LILAC,2)
    for side in (-3,0,3):
        disk(d,at(p,axis,2.3 if side else 2.9,side),1,FUR)
    x,y=at(p,axis,-1,2 if j else -2)
    d.rectangle((x-1,y-1,x+1,y+1),'#6c0122')
    d.rectangle((x-1,y-1,x,y),BRASS)
    d.point((x-1,y-1),'#fdfb9b')


def cuff(d,el,h):
    # A rolled fleece cuff. Draw the entire shape in forearm coordinates
    # so the seam follows the wrist all the way around a raised arm.
    axis=unit(el,h)
    p=place(h,axis,-6.6,0)
    stroke(d,place(p,axis,0,-3.3),place(p,axis,0,3.3),4,INK)
    stroke(d,place(p,axis,0,-3.4),place(p,axis,0,3.4),2,LILAC)
    for off in (-3.6,-1.4,1.2,3.6):
        a=at(p,axis,-.78 if abs(off)>2 else -1.18,off)
        disk(d,a,1,FUR)
    band(d,p,axis,-.5,4,FUR,2)
    band(d,p,axis,1.3,3.25,'#ba9bbc')
    band(d,p,axis,2.3,2.8,'#6c0122',1)


def mitten(im,j,shoulder,elbow,hand,mode='rest'):
    d=ImageDraw.Draw(im)
    ax=unit(shoulder,elbow)
    bx=unit(elbow,hand)
    wrist=place(hand,bx,-3,0)
    # The arm narrows at the elbow and then again towards the wrist.
    # A bend can fold the sleeve over the shoulder without a dark hinge.
    u=mix(shoulder,elbow,.54)
    stroke(d,shoulder,u,5,INK)
    stroke(d,u,elbow,4,INK)
    stroke(d,elbow,wrist,4,INK)
    stroke(d,shoulder,u,3,ROSE)
    stroke(d,u,elbow,2,ROSE)
    stroke(d,elbow,wrist,2,ROSE)
    stroke(d,shift(shoulder,-.55,-.45),shift(elbow,-.55,-.45),2,SKIN)
    stroke(d,shift(elbow,-.55,-.45),shift(wrist,-.55,-.45),2,SKIN)
    d.line((at(u,ax,0,.5 if j else -.5),at(elbow,ax,-1,.5 if j else -.5)),'#ffdebf')
    shoulder_cap(d,j,shoulder,elbow)
    if hypot(elbow[0]-shoulder[0],elbow[1]-shoulder[1])<10:
        # An arm coming toward the viewer hides part of the shoulder.
        stroke(d,elbow,wrist,3,INK)
        stroke(d,elbow,wrist,2,SKIN)
    cuff(d,elbow,hand)
    grip(im,j,hand,mode)
