"""Small eye-contact scenes for the three existing pixel puppets.
The head, hands, plait roots, pelvis and feet have separate anchors. All drawing
is at 1:1. The neck is the pivot for the cheek and the tangent for the hair.
"""
import math
from math import sin,cos,pi,tau,atan2,hypot
from functools import lru_cache
from PIL import Image, ImageDraw
import numpy as np
import standing as st, seated as floor, elf, chunky as big, arms, elfhands, balance, cards, classicface as lips
from arms import shift,mix
from standing import blank,put,span as hold,pulse,ease
from home.perch import chain
POSES={'classic':('stand','ledge','cross','knees','side'),'chunky':('seat','cross','knees'),'elf':('stand','ledge')}
from collection import NEW
POSES.update({s:('stand','ledge') for s in NEW})
NOTES={'tilt':('歪头看你',169,.414),'cheeks':('双手托腮',203,.468),'beaming':('捧脸微笑',229,.573)}
PREFIX={'stand':'','ledge':'card-','cross':'cross-','knees':'knees-','side':'side-','seat':''}
def listing(skin):
    return {PREFIX[p]+k:(title,n,p,p,'action') for p in POSES[skin] for k,(title,n,_) in NOTES.items()}
PICK={pref+k:at for pref in PREFIX.values() for k,(_,_,at) in NOTES.items()}

def blink(u,when,width=1):
    d=abs(u-when)*180/width
    return 'closed' if d<2.75 else 'low' if d<4.2 else 'half' if d<5.8 else 'soft' if d<7.2 else 'open'
def timing(pose,key,u):
    # Follow a glance by a little intake of breath, then let the neck relax.
    # The trailing hand settles some six frames later than the leading hand.
    guard=hold(u,.0,.15,.84,1)
    p=tau*u; breath=-sin(p*2)*.93+.13*sin(p*4)
    reach=[0.,0.];warm=0.;smile=False
    if key=='tilt':
        q=hold(u,.125,.355,.68,.945)
        tilt=q*1.50+.17*pulse(u,.25,.22)-.12*pulse(u,.48,.23)
        lift=1.75*pulse(u,.07,.235)+.54*q-1.4*pulse(u,.665,.227)
        look=blink(u,.127,.8) if u<.4 else blink(u,.69,1.13)
        if .043<u<.109:look='right'
        warm=hold(u,.31,.48,.685,.831)*.58
    elif key=='cheeks':
        reach=[hold(u,.064+i*.036,.274+i*.037,.748+i*.035,.927+i*.035) for i in (0,1)]
        q=hold(u,.229,.395,.69,.879)
        tilt=.47*q+.59*pulse(u,.365,.355)
        lift=-2.13*q+.72*pulse(u,.135,.167)+.97*pulse(u,.709,.161)
        look=blink(u,.266,.94) if u<.39 else blink(u,.652,1.2)
        warm=hold(u,.22,.41,.696,.83)*.84
    else:
        reach=[hold(u,.081-i*.022,.287-i*.024,.771-i*.029,.955-i*.023) for i in (0,1)]
        q=hold(u,.18,.39,.662,.85)
        tilt=.32*q+1.06*hold(u,.37,.577,.63,.807)
        lift=.58*pulse(u,.09,.2)-2.38*q+.98*pulse(u,.438,.247)+1.1*pulse(u,.691,.152)
        look=blink(u,.247,.68) if u<.30 else blink(u,.724,.86)
        if .338<=u<=.718:look='glee'
        elif .307<u<.338:look='soft' if u<.32 else 'half' if u<.328 else 'closed'
        if .712<u<.738:look='glee' if u<.727 else 'closed'
        smile=.36<=u<=.715
        warm=hold(u,.209,.371,.72,.889)
    dy=breath*(.96-.53*q)-lift
    ch=.56*breath-.35*lift
    if pose in ('knees','cross','side'):
        # In the seated source the eyes are already on a diagonal.
        tilt=1+(tilt*.62-.58*pulse(u,.025,.311) if key=='tilt' else tilt*.52-.75*q)
    return (tilt,dy,ch,look,warm,smile,reach,guard)

def flush(d,level):
    # Soft peach outer cheek with two hand-inked hatching strokes.
    for x,y in [(70,71),(101,66)]:
        if level>=1:
            for v,r in [(-1,4),(0,5),(1,5),(2,4)]:
                d.line((x-r,y+v,x+r,y+v),'#ffa18e' if level<3 else '#ff908d')
            d.line((x-3,y+1,x+3,y+1),'#ff7e86')
            for dx in (-3,0,3):
                d.line((x+dx,y-1,x+dx-1,y+1),'#ff587b' if level<3 else '#f73c6a',1)
            if level>1:d.line((x-3,y,x-2,y-1),'#fff7e4')

@lru_cache(96)
def headmap(pitch,floor_pose):
    # Horizontal registration is constant across both eyes. The tufts above
    # the fringe lean farther than the jaw. Each iris moves on a single row
    # offset throughout the tip, without stretching the pupils or eyelashes.
    a=pitch/24
    y,x=np.indices((88,160))
    lev=1-a
    bias=np.rint(np.interp(y,[0,76,85,94],[3,3,2,2])).astype(int) if not floor_pose else 0
    extra=(a-1 if floor_pose else a)
    sx=x+bias+np.rint(extra*np.interp(y,[0,32,44,73,80],[4.2,2.45,.5,0,0])).astype(int)
    rise=np.interp(sx,[0,38,58,64,77,80,87,90,104,116,160],[-3,-3,-2,-1,-1,0,0,2,2,3,3])
    rise[(sx>=79)&(sx<=90)&(y>=65)&(y<=73)]=0
    sy=y-np.rint(lev*rise*np.clip((91-y)/17,0,1)).astype(int)
    return (sy.clip(0,159)*160+sx.clip(0,159)).astype(np.int32)
@lru_cache(128)
def head(skin,pose_floor,look,pitch,warm,smile):
    m=cards.cast(skin)
    model=floor.rig() if pose_floor and look!='glee' else m
    h=model.faces[look].copy()
    if not pose_floor and pitch:
        # The raised braid needs its first link exposed under the jaw.
        # Extend the upper portion of that real link underneath the cut.
        band=m.layers['plaitR'].crop((0,80,160,81))
        for j in range(min(4,1+pitch//11)):put(h,band,0,80+j)
    lips.cat(h,pitch/24,smile,skin)
    flush(ImageDraw.Draw(h),warm)
    raw=np.asarray(h).view('uint32').reshape(-1)
    ret=raw[headmap(pitch,pose_floor)].view('uint8').reshape(88,160,4)
    return Image.fromarray(ret)

# Both thumbs curl under the jaw. Outer fingers lie along the outline of
# the cheek, where they can read separately from the flush behind them.
PALM=('..###......','.##hl#.....','.#lhs##....','##lhs##....','#hlhsh#....',
      '#lhsshl#...','#shsssl###.','#shhssssh##','#sshsssssh#','.xssssssh##',
      '.#xssssh##.','..#xxsh##..','...####....')
@lru_cache(2)
def fingers(j):
    colors={'#':'#180b29','s':'#ffc9ad','h':'#f28a7e','l':'#fff1ce','x':'#bf5360'}
    pic=Image.new('RGBA',(11,len(PALM)));d=ImageDraw.Draw(pic)
    for y,row in enumerate(PALM):
        for x,c in enumerate(row[::-1] if j else row):
            if c in colors:d.point((x,y),colors[c])
    return pic

def joint_arc(j,base,target,w):
    if w<=0:return base
    s=j*2-1
    sh,e,p=base
    # Move each elbow in front of the ribs before the forearm sweeps up.
    # Interpolate the angle in local coordinates, so both forearms point
    # outward in the middle of their arc and never cross over one another.
    stop=(target[0]+s*2.0,target[1]+15.45)
    mid=mix(e,stop,ease(w,.015,.944))
    mid=shift(mid,s*1.55*sin(pi*w),-1.15*sin(pi*w))
    start=atan2(p[1]-e[1],s*(p[0]-e[0]))
    end=atan2(target[1]-stop[1],s*(target[0]-stop[0]))
    turn=start+(end-start)*(.94*w+.06*ease(w,0,1))
    r=math.dist(e,p)*(1-w)+math.dist(stop,target)*w
    # The elbow approaches the camera as she folds her forearms.
    # Its projected length is shortest when the hand passes the waist.
    reach=1-.61*sin(pi*w)**2
    at=shift(mid,s*r*reach*cos(turn),r*(1-.34*sin(pi*w)**2)*sin(turn))
    return sh,mid,at

def goal(j,x,y,tilt,skin,w):
    side=2*j-1
    return (x+84+side*(16.2+(1.4 if skin=='elf' else 0)-w*.85)+tilt*.72,
            y+74.8+(.86 if skin=='elf' else 0)-side*(.72+1.53*tilt)+w*.69)

def sit(pose,u,key,act):
    a,y,ch,look,warm,smile,hands,guard=act
    p=tau*u;drift=-2.6*(a-1)+.39*sin(p)
    dx,dy=floor.add(floor.BODY[pose][1],(drift,y))
    style=floor.costume.get()
    plate=(style.expression(look,a,warm,smile) if style else
           head('classic',True,look,round(24*a),round(warm*3),smile))
    joints=[]
    for j,h in enumerate(hands):
        sh,el,palm=floor.ARMS[pose][j]
        sh=shift(sh,.45*drift,ch)
        el=shift(el,.3*drift,ch*.45)
        at=goal(j,dx,dy,a,'classic',warm)
        joints.append(joint_arc(j,(sh,el,palm),at,h))
    pic=floor.compose(pose,wave=2*p,face=plate,breath=ch/.6,nod=y-ch/.6,
             sway=drift,flick=1.1*guard*sin(2*p-.7),joints=joints)
    for j,h in enumerate(hands):
        if h>.73:
            pt=joints[j][2]
            if style and style.name=='elf':elfhands.grip(pic,j,pt,'cup')
            else:put(pic,fingers(j),pt[0]-5,pt[1]-7)
    return pic

def half(skin,pose,u,key,act):
    a,y,ch,look,warm,smile,hands,guard=act
    m=cards.cast(skin);card=pose=='ledge';custom=skin in NEW;holiday=skin=='elf' or custom;p=2*tau*u
    # Counter-sway travels to the curls late. The hip remains on its support.
    dx=round(-2.14*a+.26*sin(p))
    dy=round(y);ch=round(ch)
    slide=round(-.42*a);armsUp=max(hands)>0
    lag=guard*(sin(p-.73)*1.15-.78*sin(p*.5))
    plaits=[lag-.7*sin(p),lag+.7*sin(p)]
    if card:
        model=cards.doll(skin)
        pic,_=model.draw(None,(dx,dy),(slide,ch),0,None,[],p,.67+.17*guard,3.7,
                 [1.05*sin(p-j*.71)+lag for j in (0,1)],seated=(p,0))
    else:
        pic=blank()
        for j in (0,1):m.braid(pic,j,dx,dy,p,.71*guard,guard,plaits[j])
        if holiday:
            for s in 'LR':
                leg=m.rows['leg'+s]
                v=np.arange(121,153)
                r=np.clip((v-121)/12,0,1)
                sy=np.where(r<1,np.rint(123+10*r),v).astype(int)
                put(pic,st.rgba(leg[sy]),0,121)
            body,last='dress',122
        else:
            m.legs(pic,0,0,[(0,0)]*2)
            body,last='coat' if armsUp else 'chest',116
        if dx!=slide or dy!=ch:
            arms.stroke(ImageDraw.Draw(pic),(81+dx,77+dy),(81+slide,85+ch),4,'#13021b')
        coat=m.rows[body][np.rint(np.linspace(80,last,last-79-ch)).astype(int)]
        put(pic,st.rgba(coat),slide,80+ch)
        if not armsUp and not holiday:
            for j in ('L','R'):put(pic,m.layers['arm'+j],slide,ch)
        pic=balance.align(pic,dx,dy)
    plate=head(skin,False,look,round(a*24),round(warm*3),smile)
    put(pic,plate,dx,dy)
    if not card and not holiday and not armsUp:return pic
    for j,w in enumerate(hands):
        s=j*2-1
        sh,el,palm=[shift(pos,slide,ch) for pos in (m.shoulders[j],m.elbows[j],m.palms[j])]
        if card:
            el,palm=chain(sh,el,palm,(82+23*s,111),.96,s)
        elif holiday:
            from elfpose import solve
            el,palm,_=solve(m,j,'',0,sh,slide,ch,(dx,dy),(0,0),None)
        base=tuple(balance.palm(pos,dx) for pos in (sh,el,palm))
        if card:base=(*base[:2],tuple(map(round,base[2])))
        at=goal(j,dx-3,dy,a,skin,warm)
        sh,el,h=joint_arc(j,base,at,w)
        if custom:
            m.sleeve(pic,j,sh,el,h)
            if w>.73:put(pic,fingers(j),h[0]-5,h[1]-7)
        elif holiday:elfhands.mitten(pic,j,sh,el,h,'cup' if w>.71 else 'rest')
        else:
            arms.sleeve(pic,j,sh,el,h)
            if w>.73:put(pic,fingers(j),h[0]-5,h[1]-7)
    return pic

@lru_cache(96)
def bigface(look,pitch,warm,smile):
    # The big block head uses 2-pixel hair steps and its own facial grid.
    # Each full eye and the adjacent cheek travel as one small group.
    h=big.head(look).copy()
    d=ImageDraw.Draw(h)
    if warm:
        for cx,cy in ((68,87),(107,80)):
            d.rectangle((cx-4,cy-1,cx+4,cy+1),big.BLUSH)
            if warm>1:
                for x in (-3,0,3):d.line((cx+x,cy-1,cx+x-1,cy+1),big.P)
                d.point((cx-2,cy-1),big.W)
    if smile or pitch>=10:
        d.rectangle((81,80,94,86),big.SKIN)
        rows=('.m....mm....m.','mm...mmmm...mm','.mm..m..m..mm.','..mmmm..mmmm..','...mm....mm...') if smile else big._LIPS['cat']
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                if c=='m':d.point((88+x-len(row)//2,81+y-int(pitch>=10 and x>len(row)//2)),big.BERRY)
    y,x=np.indices((106,160));a=pitch/16
    b=np.interp(y,[8,32,58,94,96],[6,4,1,1,0])
    sx=x+np.rint(a*b).astype(int)
    rise=np.interp(sx,[10,30,50,65,79,81,94,96,112,135],[-5,-4,-3,-1,-1,0,0,1,1,4])
    sy=y+np.rint(a*rise).astype(int)
    sy[y<3]=-1
    return Image.fromarray(np.asarray(h)[sy.clip(0,159),sx.clip(0,159)])

def small(pose,u,key,act):
    a,y,ch,look,warm,smile,hands,guard=act
    a=min(1,a*.65)
    dx=-1.44*a-.22*sin(tau*u)
    dy=y*.47
    look={'low':'closed','soft':'half','glee':'soft'}.get(look,look)
    h=bigface(look,round(16*a),round(3*warm),smile)
    c=int(pose=='cross');k=int(pose=='knees')
    limbs=[]
    for j,w in enumerate(hands):
        s=2*j-1
        el=((29.5,59),(53.5,59))[j] if k else ((31,56),(53,56))[j] if c else ((33,57),(51,57))[j]
        palm=((38.5,60.5),(45,60.5))[j] if k else ((33.5,61.5),(50,61.5))[j] if c else ((28.5,62),(56,62))[j]
        if pose=='side':
            palm=((34,63),(42,65))[j]
        target=(43.35+s*(10.1-.56*warm)+dx*.922,44.93+dy*.9-s*(1.76+.55*a))
        mid=shift(mix(el,(target[0]+s*1.5,target[1]+7.85),ease(w)),1.05*s*sin(pi*w),0)
        bend=atan2(palm[1]-el[1],s*(palm[0]-el[0]))
        turn=bend+(-1.7595-bend)*(.91*w+.09*ease(w))
        r=math.dist(el,palm)*(1-w)+7.99*w
        at=shift(mid,s*r*(1-.51*sin(pi*w)**2)*cos(turn),r*(1-.14*sin(pi*w)**2)*sin(turn))
        limbs.append((1,mid,at))
    im=big.sheet()
    big.pose(im,h,dx,dy,tau*u*2,guard*.7,c,k,arms=limbs,flick=.53*guard*sin(tau*u),
             side=int(pose=='side'),ledge=int(pose=='ledge'))
    big.close_seams(im);out=big.sheet();big.stamp(out,im,0,1)
    return out

@lru_cache(48)
def blossom(kind,n):
    rim,body,low=('#752059','#ff5586','#e52576') if kind==0 else ('#673548','#ffd56c','#ff8c54')
    tile=blank((15,13))
    pal={'#':rim,'p':body,'m':low,'w':'#fff8e3'}
    for y,row in enumerate(('..####...####..','.##pp#####pp##.','##ppppp#ppppp##','#pwwwppppppppp#',
        '#pwppppppppppp#','#ppppppppppppm#','.#ppppppppppm#.','..#ppppppppm#..','...#ppppppm#...',
        '....#ppppm#....','.....#ppm#.....','......#m#......','.......#.......')):
        for x,c in enumerate(row):
            if c in pal:tile.putpixel((x,y),tuple(bytes.fromhex(pal[c][1:]))+(255,))
    return tile.resize((n,max(3,round(n*13/15))),0)
def dust(im,skin,pose,key,u):
    d=ImageDraw.Draw(im)
    floor_y=18 if pose in ('cross','knees','side') and skin!='chunky' else 0
    x=135 if skin!='chunky' else 143
    def twinkle(x,y,size,color):
        a=round(size)
        x,y=round(x),round(y)
        if a<=0:return
        for j in range(-a,a+1):
            r=round(a*.43*(1-abs(j/a))**3)
            d.line((x-r,y+j,x+r,y+j),color)
            d.line((x+j,y-r,x+j,y+r),color)
        if a>=2:d.rectangle((x-1,y-1,x+1,y+1),'#fffef2')
    gold='#ffc12c';pink='#ff5488';mint='#38e6c4' if skin=='elf' else '#49d7fd'
    if key=='tilt':
        twinkle(x-2,49+floor_y-11*ease(u,.3,.64),5.4*pulse(u,.302,.258),gold)
        twinkle(x+7,59+floor_y-6*ease(u,.39,.66),3.1*pulse(u,.421,.264),mint)
    elif key=='beaming':
        for j,(sx,sy,when,lifetime,scale,sgn) in enumerate([(x-10,56,.328,.398,15,1),(29,66,.485,.308,11,-1),(x+5,66,.553,.272,8,1)]):
            z=(u-when)/lifetime
            if not 0<z<1:continue
            n=round(scale*hold(z,0,.29,.54,1))
            xx=round(sx+sgn*(8*z+3.6*sin(z*tau-.24))); yy=round(floor_y+sy-37*z)
            if n>=5:
                tile=blossom(int(j==1 and skin=='elf'),n)
                put(im,tile,xx-n//2,yy-tile.height//2)
            else:twinkle(xx,yy,n*.43,pink)
            twinkle(xx+sgn*9,yy+3,3*pulse(z,.13,.36),mint if j else gold)
    return im
def base(s,pose):
    if s=='chunky':return next(big.frames(pose))
    if pose=='stand':return cards.cast(s).render('stand',0)
    if pose=='ledge':return cards.frame(s,pose,0)
    return floor.frame(pose,0)
def sample(s,pose,key,u):
    act=timing('seat' if s=='chunky' else pose,key,u)
    if s=='chunky':im=small(pose,u,key,act)
    elif pose in ('stand','ledge'):im=half(s,pose,u,key,act)
    else:im=sit(pose,u,key,act)
    dust(im,s,pose,key,u)
    return cards.clean_card(im)
def render(s,k):
    _,n,pose,_,_=listing('classic' if floor.costume.get() else s)[k]
    note=k.split('-')[-1]
    first=base(s,pose)
    for i in range(n):
        yield first if i in (0,n-1) else sample(s,pose,note,i/(n-1))
