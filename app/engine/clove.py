"""Clove, animated at 48 fps from the supplied local pixel illustration.
All movements begin on the supplied, already inclined face. Every
clip returns to its exact start cel, except the one-way card transition."""
from clovebody import *
import affection,standfun
from home.perch import JUMPS
from affection import blink
from math import sqrt
ROWS=[
('stand','眨眨眼睛',288,.0),('ledge','卡片坐',193,.0),('on-edge','坐到卡片边',53,.56),
('pet','蹭蹭手心',136,.365),('pet-ledge','摸头冒蝴蝶',139,.46),('hello','嗨，来看我啦',128,.38),
('heart','送你一颗心',147,.558),('pout','不开心跺跺脚',145,.36),('shy','指缝里偷看',165,.572),
('wink','猫猫比耶',106,.405),('joy','开心兔子跳',122,.368),('lift','拎起来',112,.48),
('stretch','伸个大懒腰',177,.44),('dance','蝴蝶舞步',218,.412),('snack','草莓马卡龙',191,.32),
('tea','珍珠奶茶',176,.488),('bubble','泡泡变蝴蝶',171,.53),
('cotton','尝尝棉花糖',190,.239),('catpaw','变身小猫',174,.465),('shades','戴上墨镜',164,.53),
('solo','闪亮开麦',212,.46),('fan','小风扇吹吹',178,.49),('pancake','抛松饼',221,.50),
('balloon','爱心气球',212,.486),('rain','彩云心雨',216,.576),
('butterfly','指尖停蝶',222,.46),('mist','暮色迷雾',212,.552),('revive','破茧复苏',247,.644),
('orb','捧起星云',194,.502),('wings','绽放蝶翼',217,.48),('orbital','星轨漫游',230,.576),
('moth','抱抱小飞蛾',218,.442),('butterfly-kiss','蝴蝶亲亲',204,.49),('ride','乘蝶巡游',384,.367),
('walk-left','向左走',169,.399),('walk-right','向右走',169,.412),('approach','走近一点',145,.433),
('jump-up','起跳追蝶',107,.46),('jump-down','落叶小跳',99,.467),('card-kick','荡荡脚丫',140,.42),
('card-wink','坐着比耶',118,.44),('card-laugh','忍不住笑了',144,.565),('card-doze','打盹冒泡',223,.38),
('card-bubble','吹颗爱心泡',178,.503),('card-magic','萤火小夜灯',222,.531)]
for pref in ('','card-'):
    ROWS.extend((pref+note,*data) for note,data in affection.NOTES.items())
def info(k,title,n,pick):
    card=k.startswith('card-') or k in ('jump-up','jump-down','ride','ledge','pet-ledge')
    src='ledge' if card else 'stand'
    return title,n,src,'ledge' if k=='on-edge' else src,'transition' if k=='on-edge' else 'pose' if k==src else 'action'
CLIPS={k:info(k,name,n,pick) for k,name,n,pick in ROWS}
PICK={k:at for k,name,n,at in ROWS}
PATHS={k:cards.PATHS[k] for k in ('jump-up','jump-down','ride')}
TRAVEL={k:dict(travelX=x,travelY=y,moveStart=12,moveEnd=CLIPS[k][1]-13) for k,x,y in (
    ('walk-left',-72,0),('walk-right',72,0),('approach',0,36))}
MAGIC=('butterfly','mist','revive','orb','wings','orbital','moth','butterfly-kiss','ride','card-magic','bubble','card-bubble')
@lru_cache(2)
def neutral(pose):
    return finish(body(int(pose=='ledge'))[0])
def idle(seat,u):
    phase=tau*u
    a=sin(phase);s=sin(phase*2)
    swing=sin(3*phase)*seat
    tilt=.62*a+.17*s
    dx=.35*sin(phase*2);dy=-1.12*s
    look=blink(u,.205,.75) if u<.42 else blink(u,.747,.7)
    if .366<u<.457:look='left'
    if .55<u<.667:look='right'
    feet=((-2*swing,-2*swing,-5*swing),(-1.5*swing,-1.15*swing,-3*swing))
    hands=[hand(((59 if j<0 else 100)+j*(2*seat+.75*s)),112+1.5*seat-.85*s,.82*abs(s),arc=.16) for j in (-1,1)]
    im,_=body(seat,dx,dy,tilt,look,ch=-.8*s,hands=hands,feet=feet,wind=1.18*sin(phase*3))
    return im
def paint(pose,note,u,act,clock):
    """The player can lengthen the held smile with independent breathing."""
    seat=int(pose=='ledge')
    tilt,dy,ch,look,warm,smile,hands,guard=act
    p=tau*u
    # The smile link may start at any held cheek cel. At contact, both
    # clips sample the same range of angles and use the same wrist socket.
    angle=tilt*7.24
    both=min(hands)
    if note=='cheeks':angle*=1-.41*both
    if note=='beaming':angle+=3.25*H(u,.263,.317,.345,.453)
    dx=-.88*tilt+.33*sin(p*2)
    if both:dx=-.122*angle+.33*sin(p*2)*(1-.93*both)
    goals=[touch(j,dx,dy-2*seat,angle,w) for j,w in enumerate(hands)]
    swing=guard*sin(p*2)*seat*(1-.72*both)
    feet=((-1.17*swing,-1.84*swing,-4*swing),(-.71*swing,.51*swing,-1.53*swing))
    im,_=body(seat,dx,dy,angle,look,'laugh' if smile else 'cat',warm,
              ch,hx=-.33*tilt,hands=goals,wind=guard*sin(p*2-.5),feet=feet)
    if clock<1:affection.dust(im,'clove',pose,note,clock)
    return finish(im)
def costume(t,sign):
    if t<=0:return neutral('stand').copy()
    g=E(t,0,31)
    dy=2.3*F(t,0,19)-1.5*g
    arms=[hand(80+s*34,80-6*s*sign,g,'wave',4) for s in (-1,1)]
    feet=[(s*g,-9*g*(s==sign),10*s*g*(s==sign)) for s in (-1,1)]
    f=blink(t/90,.138,.94) if t<20 else 'wink' if sign>0 else 'winkl'
    im,_=body(dx=-sign*g,dy=dy,tilt=6*g*sign,look=f,lips='laugh' if g>.79 else 'cat',
              hands=arms,feet=feet,wind=g*sign,ch=.66*dy,warm=.5*g)
    return finish(im)
def sparkle(im,u,x,y,dx,dy,r=6,col=HOT,shape=0):
    if not 0<u<1:return
    x+=dx*u+sin(tau*u)*2
    y+=dy*u
    size=r*sin(pi*u)**.66
    fn=heart if shape else star
    fn(ImageDraw.Draw(im),x,y,size,col)
from clovewalk import walk
def card(k,i,n):
    u=i/(n-1)
    p=tau*u;g=H(u,.008,.164,.836,.992);a=H(u,.05,.304,.682,.95)
    if k=='on-edge':
        seat=E(u,.19,.811)
        dip=F(u,.044,.469)+.62*F(u,.542,.394)
        lift=F(u,.245,.413)
        leg=F(u,.384,.506)
        # Brace with the original jacket sleeves. Keep the wrists relative
        # to the descending shoulders, including the small rebound.
        chest = 2.9*dip-1.6*lift
        goals=[hand(x+1.25*dip+3.7*s,110+chest-1.7*seat,g,'rest',.65)
               for x,s in ((59,-1),(100,1))]
        feet=((-6*leg,-9*leg,-9*leg),(-3*lift,-5*lift,4*lift))
        return body(seat,2.21*dip,3.23*dip-1.9*lift,3.4*g,blink(u,.29,.54),
                    ch=chest,hy=chest,hands=goals,feet=feet,wind=1.5*sin(p)*g)[0]
    if k in JUMPS:
        from clovemagic import fly
        begin,end,_,_,side=JUMPS[k]
        sign=1 if side>0 else -1
        t=E(i,begin,end)
        air=H(i,begin-5,begin+14,end-14,end+2)
        toss=H(i,begin-8,begin+10,end-6,end+11)
        dip=F(i,2,begin-1)+.81*F(i,end-5,23)
        hands=[];feet=[]
        for j,s in enumerate((-1,1)):
            high=sign==s
            hands.append(hand(80+s*(36 if high else 38),65 if high else 90,toss,'greet' if high else 'present',5))
            feet.append((s*(4+sign*s*3)*air,(-4-8*(not high))*air,-8*s*air))
        look='glee' if air>.78 and sign<0 else 'right' if air>.14 and sign>0 else blink(u,.79,.77)
        im,palms=body(1,sign*(3*air-2*dip),5*dip,sign*(5*dip-6*air),look,
              'laugh' if air>.71 else 'cat',.62*air,ch=3.5*dip,hx=sign*(air-dip),
              hands=hands,feet=feet,wind=1.8*sin(p)*g)
        scale=H(u,.146,.282,.704,.889)
        fly(im,80+sign*(53+5*cos(2*p)),50+8*cos(3*p),12*scale,p*7,-12*sign)
        for j in range(5):
            sparkle(im,(u-.123-j*.102)/.317,80+sign*(46+2*j),77,10*sign,-25,5,(SUN,MINT,P)[j%3])
        return im
    swing=sin(3*p)*a
    if k=='card-kick':
        feet=[(-3*swing,-6*swing-5*a,-17*swing),(-3*swing,6*swing-7*a,-12*swing)]
        hands=[hand(80+26*s,113,a,'flat',1) for s in (-1,1)]
        im,_=body(1,swing,1.7*swing,-5*swing,'glee' if .29<u<.625 else blink(u,.716),warm=.4*a,
                  hands=hands,feet=feet,wind=1.6*swing)
        for j in range(4):
            s=2*(j%2)-1
            sparkle(im,(u-.077-j*.163)/.321,80+s*34,144,s*12,-20,5,SUN if j%2 else MINT)
        return im
    if k=='card-doze':
        drowse=H(u,.034,.198,.739,.815)
        fall=F(u,.209,.257)+F(u,.464,.278)
        pop=F(u,.715,.189)
        angle=5*drowse+6*fall-3*pop
        h=touch(0,-1.5*drowse,1*drowse+3*fall-2,angle,drowse)
        look='closed' if .228<u<.767 else 'half' if .141<u<.228 else 'surprise' if .767<=u<.833 else blink(u,.882)
        im,_=body(1,-1.5*drowse,drowse+3*fall,angle,look,'oh' if fall>.68 else 'cat',
                  ch=1.44*fall,hands=(h,hand(100,112,a)),feet=[(fall,3*fall,5*fall),(0,0)],wind=swing)
        d=ImageDraw.Draw(im)
        for j in range(3):
            x=(u-.17-.115*j)/.407
            if not 0<x<1:continue
            r=round((6-j*.57)*sin(pi*x)**.72)
            cx=123+round(16*x);cy=70-round(58*x)
            if r>=2:
                coords=[(cx-r,cy-r),(cx+r,cy-r),(cx-r,cy+r),(cx+r,cy+r)]
                line(d,coords,DARK,4);line(d,coords,('#ca9dff',MINT,P)[j],2)
        sparkle(im,(u-.737)/.16,128,54,5,-18,9,SUN)
        return im
    raise KeyError(k)
class Props:
    """Prop sockets for the small portable scenes, keyed to this body."""
    elbows=((63,99),(97,99));palms=((58,113),(102,113))
    def __init__(self,k,u):self.key=k;self.u=u
    def glasses(self,im,x,y,fall):
        # The left pupil is three rows below the right one.
        tile=blank((56,26))
        d=ImageDraw.Draw(tile)
        for j in (-1,1):
            cx=28+j*12
            standfun.poly(d,[(cx+xx*fall,13+yy*fall) for xx,yy in [(-13,-7),(13,-7),(13,-3),(11,-3),(10,4),(6,8),(-5,8),(-10,4),(-11,-3),(-13,-3)]],standfun.K)
            standfun.rect(d,cx,13,8*fall,4*fall,standfun.NV)
            for t in (0,5):
                standfun.path(d,[(cx+(t-6)*fall,13+4*fall),(cx+(t+1)*fall,13-4*fall)],standfun.A if not t else standfun.W,2)
        put(im,tile.rotate(7*fall,resample=Image.Resampling.NEAREST),x-28,y-13-2*fall)
        if fall>.97:star(ImageDraw.Draw(im),x+22,y-9,7*F(self.u,.376,.236),W)

    def assemble(self,dx,dy,hx,hy,ch,feet,hands,face,phase,g,spread,pull,armPath=None):
        k=self.key;u=self.u
        p=tau*u;a=H(u,.02,.235,.73,.977);b=H(u,.08,.27,.685,.87);w=sin(p*3)*a
        angle=0;warm=0
        left=hand(51,107,a,arc=1)
        right=hand(114,99,a,arc=2)
        look={'happy':'glee','taunt':'half','sip':'closed','blow':'soft','bashful':'glee'}.get(face,face)
        lips={'laugh':'laugh','blow':'oh','sip':'sip','surprise':'oh'}.get(face,'cat')
        if k=='tea':
            hold=H(u,.05,.168,.832,.95)
            lift=H(u,.219,.394,.638,.784)
            warm=.57*lift
            left=hand(71,120-22*lift,hold,'grip',.42)
            right=hand(91,117-22*lift,hold,'grip',.42)
            dy+=1.93*lift
        elif k=='cotton':
            eat=H(u,.319,.403,.576,.68);a=H(u,.028,.151,.782,.947)
            chew=F(u,.365,.116)+F(u,.491,.118)
            right=hand(114-29*eat,103-11*eat+dy+1.43*chew,a,'grip',2)
            angle=-3*a*(1-eat)
            if .343<u<.614:lips='chew' if chew>.63 else 'oh'
            warm=.72*eat
        elif k=='shades':
            adjust=F(u,.21,.337)+F(u,.59,.34)
            right=hand(105+dx,61+dy,adjust,'point',8)
            left=hand(63,103,a,'rest',3)
        elif k=='solo':
            beat=sin(p*5)*a
            angle=3*w
            right=hand(86+dx,88+dy+1.2*beat,H(u,.04,.163,.778,.926),'grip',6)
            left=hand(44,93-16*beat,a,'greet',2)
            warm=.5*a;look='glee' if .332<u<.56 else 'open' if face=='blow' else look
        elif k=='catpaw':
            left=hand(52+w*3,87+4*w,a,arc=4);right=hand(108+w*3,87-4*w,a,arc=4)
        elif k=='fan':
            right=hand(114,100+1.6*w,a,'grip',2);angle=5*b
        elif k=='pancake':
            fling=F(u,.173,.198)+F(u,.678,.172)
            right=hand(111,102-13*fling,H(u,.04,.149,.784,.94),'grip',2);angle=-3*w
        elif k=='balloon':
            rise=H(u,.245,.403,.639,.776)
            right=hand(115,93-11*rise,a,'grip',3);angle=4*rise
            left=hand(46,106-12*rise,a,'flat',3)
        elif k=='rain':
            left=hand(41,91-3*w,a,'flat',3);right=hand(119,91+3*w,a,'flat',3)
            angle=5*w
        elif k=='chick':
            left=hand(45,91-6*w,a,'wave');right=hand(115,91+6*w,a,'wave')
        elif k=='bloom':
            right=hand(119,93+1.5*w,a,'flat');angle=-3.3*a
        elif k=='ribbon':
            right=hand(112+5*w,97+9*w,a,'grip');left=hand(49,93-10*w,a,'wave')
        elif k=='party':
            right=hand(117,90+3*w,a,'grip');left=hand(43,92-5*w,a,'flat')
        elif k=='bee':
            right=hand(116,94+1.6*w,a,'flat');left=touch(0,dx,dy,0,F(u,.495,.18))
        elif k=='rope':
            swing=sin(tau*3*max(0,min(1,(u-.12)/.75)))
            left=hand(49,103-5*swing,a,'grip');right=hand(112,103-5*swing,a,'grip')
        elif k=='hoop':
            left=hand(47,85+5*w,a,'wave');right=hand(113,85-5*w,a,'wave')
            angle=4*w
        elif k=='basket':
            right=hand(116,95+2*w,a,'point');left=hand(55,98,a,'rest')
        elif k=='dandelion':
            blow=H(u,.20,.38,.62,.78)
            right=hand(113-19*blow,102-14*blow,a,'grip')
            if blow>.7:lips='blow'
        elif k=='skate':
            left=hand(43,96-7*w,a,'flat');right=hand(116,91+6*w,a,'flat')
            angle=5*w
        return body(0,dx,dy,angle,look,lips,warm,ch,hx,hy,(left,right),feet,wind=1.43*w)
def frame(k,i):
    title,n,src,dst,kind=CLIPS[k]
    if i==0 or i==n-1:return neutral(src if not i else dst).copy()
    u=i/(n-1)
    note=k.split('-')[-1]
    if note in affection.NOTES:return paint(src,note,u,affection.timing('stand',note,u),u)
    if kind=='pose':im=idle(int(k=='ledge'),u)
    elif k in TRAVEL:im=walk(k,i,n)
    elif k in MAGIC:
        from clovemagic import scene
        im=scene(k,i,n)
    elif k in ('jump-up','jump-down','card-kick','card-doze','on-edge'):im=card(k,i,n)
    elif k in standfun.CLIPS:im=standfun.draw(k,u,Props(k,u))
    else:
        from cloveplay import play
        im=play(k,u)
    return finish(im)
def frames(k):
    for i in range(CLIPS[k][1]):yield frame(k,i)
