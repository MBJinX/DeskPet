"""Three-quarter side steps. The supporting foot stays still on the
desktop for the duration of its half stride. A raised shoe turns as a
single drawing with a heel, a laced upper and a silver toe."""
from clovebody import *
from affection import blink
@lru_cache(30)
def yaw_map(tick):
    y,x=np.indices((91,160))
    side=1 if tick>0 else -1
    a=abs(tick)/12
    # A cheek at the far temple compresses against its ear. The corner
    # clips rotate with the hair while the earring keeps its own hinge.
    shift=np.interp((x-80)*side,[-42,-33,-24,-16,0,12,17,23,30,40],
                    [0,1,2.4,5.4,7.3,6.8,6.1,4.9,1.4,0])
    rise=np.interp(y,[0,16,37,66,75,81],[.0,.55,.92,1,.81,.38])
    xx=x-np.rint(shift*a*rise*side).astype(int)
    yy=y-np.rint(a*np.interp((x-80)*side,[-37,-20,-7,9,23,35],[0,.72,.28,0,-1.03,0])).astype(int)
    return yy.clip(0,90),xx.clip(0,159)
@lru_cache(150)
def glance(tick,angle,mood,wind):
    face=head(angle,mood,0,'cat',wind)
    if tick:return Image.fromarray(np.asarray(face)[yaw_map(tick)])
    return face
@lru_cache(144)
def step_shoe(j,angle,tick):
    # Three-quarter sneakers with a wider toe box and a shortened tongue.
    if not tick:return shoe(j,angle)
    sign=1 if tick>0 else -1
    amount=abs(tick)/4
    tile=shoe(j,0)
    y,x=np.indices((31,31))
    delta=np.interp(y,[0,8,12,15,18,22,24,31],[0,1,1.8,2.1,3,4,4,2])
    yy=y.copy()
    xx=15+np.rint((x-15-delta*amount*sign)/(1+np.clip((y-11)/10,0,1)*amount*.17)).astype(int)
    patch=Image.fromarray(np.asarray(tile)[yy,xx.clip(0,30)])
    if abs(tick)>2:
        d=ImageDraw.Draw(patch)
        cx=15+2*sign
        for v in range(3):line(d,[(cx-2,11+v*2),(cx+2,10+v*2)],W)
        x=15-sign*4
        for s in (-1,1):line(d,[(x-2,16-s*2),(x+2,16+s*2)],'#9f76bf',1)
    return patch.rotate(angle,resample=Image.Resampling.NEAREST,center=(15,15)) if angle else patch
def walk(k,i,n):
    direction=1 if k=='walk-right' else -1 if k=='walk-left' else 0
    sign=direction or 1
    go=H(i,2,16,n-17,n-3)
    side=H(i,2,19,n-20,n-3)
    t=max(0,min(3,3*(i-12)/(n-25)))
    p=tau*t
    sway=sin(p)
    bounce=sway*sway
    feet=[];hands=[]
    for s in (-1,1):
        # The outside foot leads. On the return half-stride the trailing
        # shoe catches up and both heels arrive together for a soft stop.
        first=s==sign
        a=(t+(0 if first else .5))%1
        move=2*a if a<.5 else 0
        high=max(0,sin(a*tau))
        travel=12*E(move)-6*move if a<.5 else 12*(1-a)
        if not first:travel-=6
        if direction:
            feet.append((travel*direction,-7.66*high,round(-direction*10*high*cos(move*pi))))
        else:
            feet.append((s*.97*high,-7*high,s*5.21*high))
        light=1 if first else -1
        handx=80+s*(22+1.94*go)-2.86*sign*light*sway
        handy=111.8+light*4.69*sin(p-.78)*go
        hands.append(hand(handx,handy,go,'rest',.8))
    mood=blink(i/n,.736,.92)
    if direction and .04<i/n<.892 and mood=='open':mood='right' if direction>0 else 'left'
    lean=.52*sway-.32*cos(p)*go
    tilt=-2.72*direction*go+2.47*lean
    portrait=glance(round(direction*side*12),round(tilt*2),mood,round(go*cos(p)))
    im,_=body(0,1.62*direction*go+1.37*lean,-2.76*bounce,tilt,mood,
        ch=-1.96*bounce,hx=1.82*lean,hy=-1.82*bounce,feet=feet,hands=hands,
        portrait=portrait,shoe_turn=round(direction*side*4))
    return im
