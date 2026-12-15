"""Twenty-seven 48fps pixel stories for the chunky E1 desktop puppet.
All coordinates use the 80-unit drawing grid. Prop and facial palettes stay
discrete at every intermediate exposure, including the first and last cel.
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import chunky as c
from chunky import S, C, TAU, K, W, GOLD, CY
from chunky import ease as E, hold as H, bump as U, mix as M, blend, sheet, stamp, glint, float_heart

_SEQUENCE = [
    ('seat', [
        ('yoyo', '玩溜溜球', 156, .48),
        ('rainbow','吹出彩虹', 156, .51),
        ('juggle','三球杂耍', 190, .31),
        ('static','静电炸毛', 150, .56),
        ('duck','口哨喊小鸭', 188, .59),
        ('robot','发条机器人', 196, .53),
        ('jack','惊喜弹簧盒', 166, .58),
    ]),
    ('cross', [
        ('arcade','迷你街机', 194, .32),
        ('magic','礼帽变兔子', 172, .62),
        ('melon','啃西瓜', 174, .29),
        ('burger','叠汉堡', 194, .741),
        ('fish','捞金鱼', 180, .59),
        ('plane','折纸飞机', 168, .58),
        ('donut','甜甜圈', 154, .43),
        ('accordion','拉手风琴', 176, .47),
        ('capsule','扭蛋机', 214, .4),
        ('comet','望远镜看彗星', 186, .54),
    ]),
    ('knees', [
        ('dino','恐龙破壳', 204, .63),
        ('shell','钻进蛋壳', 188, .64),
        ('pillow','枕头大战', 160, .701),
        ('ghost','小幽灵来啦', 178, .49),
        ('book','书里飞出蝴蝶', 202, .632),
        ('snowman','围巾和雪人', 204, .68),
        ('frog','荷叶躲雨', 198, .54),
        ('lantern','萤火虫提灯', 212, .59),
        ('cocoa','棉花糖可可', 176, .35),
        ('kitten','猫咪蹭脸', 198, .59),
    ]),
]
CLIPS={key:(title,count,p,p,'action') for p,group in _SEQUENCE for key,title,count,thumb in group}
PICK={key:thumb for p,group in _SEQUENCE for key,title,count,thumb in group}
FPS=48
PALETTE=dict(c.PALETTE)
PALETTE.update({key:(*bytes.fromhex(hexstr),255) for key,hexstr in {
    'v':'914ad8','V':'573085','l':'d6aaff','o':'fc793f','O':'cc4336','g':'4ac977','G':'148166',
    'q':'abed74','u':'84eeff','w':'fff5ce','h':'ffb153','j':'825073','r':'ff4766','e':'573535',
    'd':'e8edf6','i':'a5b8e7','m':'27bcb5','M':'2a628a','R':'af2849','Y':'e5a418',
}.items()})


def color(x): return PALETTE[x] if isinstance(x,str) else x


def xy(x,y): return round(x*2),round(y*2)


def box(im,x,y,w,h,col):
    if w>.1 and h>.1:
        X,Y=xy(x,y)
        ImageDraw.Draw(im).rectangle((X,Y,X+max(1,round(2*w))-1,Y+max(1,round(2*h))-1),color(col))


def disk(im,x,y,r,col,ry=None):
    if r<=.1:return
    ry=r if ry is None else ry
    if ry<=.1:return
    X,Y=xy(x,y)
    a,b=max(1,round(r*2)),max(1,round(ry*2))
    ImageDraw.Draw(im).ellipse((X-a,Y-b,X+a-1,Y+b-1),color(col))


def path(im,pts,col,w=1):
    ImageDraw.Draw(im).line([xy(x,y) for x,y in pts],fill=color(col),width=max(1,round(2*w)),joint='curve')


def poly(im,pts,col):
    ImageDraw.Draw(im).polygon([xy(x,y) for x,y in pts],fill=color(col))


def cord(im,pts,col,w=1.4):
    path(im,pts,K,w+1.6)
    path(im,pts,col,w)


def rows(data):
    return tuple(data.strip().split()) if isinstance(data,str) else tuple(data)


@lru_cache(None)
def artwork(data):
    im=Image.new('RGBA',(max(map(len,data)),len(data)))
    for y,r in enumerate(data):
        for x,ch in enumerate(r):
            if ch in PALETTE:im.putpixel((x,y),PALETTE[ch])
    return im


def art(im,data,x,y,s=1,sx=1,sy=1,flip=False,spin=0):
    if s<.04 or abs(sx)<.015 or abs(sy)<.015:return
    token=artwork(rows(data))
    token=token.resize((max(1,round(2*token.width*s*abs(sx))),max(1,round(2*token.height*s*abs(sy)))),Image.Resampling.NEAREST)
    if flip or sx<0: token=token.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if spin: token=token.rotate(round(spin),resample=Image.Resampling.NEAREST,expand=True)
    stamp(im,token,x-token.width/4,y-token.height/4)


def shape(im,x,y,r,main,shine='@',border='#'):
    if r<.4:return
    disk(im,x,y,r,border)
    disk(im,x,y,r*.77,main)
    disk(im,x-r*.25,y-r*.32,r*.21,shine)


def heart(im,t,a,b,x,y,dx=3,dy=-14,s=.62):
    float_heart(im,(t-a)/(b-a),x,y,dx,dy,s)


def clear_smile(x,y):
    """Ease free-floating effects away from the moving mouth."""
    return E(max(abs(x-44)/8,abs(y-42)/6),.96,1.56)


def spark(im,t,a,b,x,y,dx=0,dy=-2,s=.83,col='+'):
    r=U(t,a,b)
    if r>.025:
        u=(t-a)/(b-a)
        xx,yy=x+dx*u,y+dy*u
        glint(im,xx,yy,r*s*clear_smile(xx,yy),col)


def amt(t):return H(t,0,.12,.86,1)


def beat(t,c,d):return U(t,c-d,c+d)


def face(t,*seq):
    for a,b,f in seq:
        if a<=t<b:return f
    return 'open'


def arm(ex,ey,x,y,v=1,g=0):
    return v,(ex,ey),(x,y),g


def lap(x,y,width=9,v=1):
    return (arm(30,57,x-width,y+1,v),arm(54,57,x+width,y+1,v))


def offset(t,dx,dy,pace=2):
    g=amt(t)
    h=TAU*(pace*t+.03)
    return g*(dx+.25*S(h*.6)),g*(dy+.36*S(h))


def lips(t,dx,dy):
    # The sprite renderer rounds head displacement to the nearest half
    # grid unit. Snap cup, whistle and bites to that same cell.
    x,y=offset(t,dx,dy)
    return 44+.5*round(2*x),41.5+.5*round(2*y)


def actor(im,t,p,f='open',dx=0,dy=0,hands=(None,None),flick=0,lift=0,spread=0,pace=2,force=1):
    g=amt(t)
    h=TAU*(pace*t+.03)
    if t<.025 or t>.977:f='open'
    arms=[]
    for a in hands:
        if not a:arms.append(None)
        else:
            v,e,b,k=a
            arms.append((g*v,e,b,k*g))
    return c.pose(im,f,*offset(t,dx,dy,pace),h,g*force,p=='cross',p=='knees',
           lift=lift*g,spread=spread*g,arms=arms,flick=flick*g)


def frames(key):
    _,count,p,_,_=CLIPS[key]
    fn=globals()[key]
    for i in range(count):
        im=sheet()
        fn(im,i/(count-1),p)
        c.close_seams(im)
        raster=sheet()
        stamp(raster,im,0,1)
        yield raster


def yoyo(im,t,p):
    ready=H(t,.03,.17,.82,.97)
    s=H(t,.05,.15,.83,.94)
    u=(t-.14)/.228
    fall=(.5-.5*C(u*TAU))*H(t,.12,.18,.76,.84)
    follow=S(u*TAU)
    hx=61+1.5*follow
    hy=42+2.4*follow+1.5*fall
    f=face(t,(.1,.37,'right'),(.37,.58,'wink'),(.58,.79,'happy'),(.79,.84,'gasp'))
    grips=actor(im,t,p,f,-.7+1.5*fall,1.1*follow,(arm(31,56,33,58,ready),arm(56,51,hx,hy,ready)),lift=.28*fall)
    if s<.16:return
    hand=grips[1]
    x=hand[0]+4.9+3*fall*S(u*TAU*.68)
    y=hand[1]+5.5+15.7*fall
    path(im,[hand,(x,y)],K,1.65)
    path(im,[hand,(x,y)],W,.78)
    c.grasp(im,grips,(1,))
    shape(im,x,y,6.2*s,'v','l')
    disk(im,x,y,3.6*s,'~')
    arm_ang=u*TAU*2.45
    path(im,[(x+2.6*s*C(arm_ang),y+2.6*s*S(arm_ang)),(x-2.6*s*C(arm_ang),y-2.6*s*S(arm_ang))],'B',1.4*s)
    disk(im,x,y,1.2*s,W)
    for a in (.24,.47,.70):spark(im,t,a-.055,a+.08,72,58,0,4,.78,'+')


CLOUD='....####.... ..##@@@@##.. .#@@@@@@@##. #@@@@@@@@@@# #@@#@@@@#@@# #n@@@@@@@@n# .##dddddd##. ...######...'


def rainbow(im,t,p):
    s=H(t,.08,.18,.797,.925)
    v=H(t,.19,.51,.64,.804)
    f=face(t,(.08,.14,'wow'),(.14,.598,'blow'),(.598,.837,'starblow'),(.837,.91,'soft'))
    x=-1.6*v
    y=.8*S(TAU*3*t)
    mx,my=lips(t,x,y)
    grips=actor(im,t,p,f,x,y,(arm(33,55,37,47,s),arm(54,54,mx+6.5,my+2.84,s)),flick=1.5*v)
    if s>.03:
        X,Y=blend((grips[1][0]-5.1*s,grips[1][1]-2*s),(mx+1.5,my),E(s,.8,1))
        path(im,[(X,Y),(X+7.6*s,Y)],'e',2.75*s)
        path(im,[(X,Y),(X+7.6*s,Y)],'+',1.4*s)
        for j in (2.7,5.3):
            box(im,X+j*s,Y-.71*s,1.14*s,1.66*s,'*')
        c.grasp(im,grips,(1,))
        for j,col in enumerate(['*','o','+','q','~','l']):
            pts=[]
            for m in range(round(25*v)+1):
                a=math.pi*m/25
                pts.append((X+7.6*s+9.6*(1-C(a)),Y-(18-j*1.6)*S(a)-.3*j))
            if len(pts)>1:path(im,pts,col,1.8)
        art(im,CLOUD,69.5,Y-1,H(t,.415,.54,.64,.77)*1.18)
        spark(im,t,.32,.61,62,17,3,-3,.77)
        spark(im,t,.43,.73,72,25,-1,-5,.72,'~')
        spark(im,t,.58,.8,52,29,-2,-8,.65,'+')


def juggle(im,t,p):
    s=H(t,.07,.22,.77,.91)
    k=(t-.14)*3.45
    clock=TAU*k
    pulse=S(3*clock)
    f=face(t,(.08,.26,'left'),(.26,.58,'wow'),(.58,.73,'happy'),(.73,.83,'gasp'),(.83,.9,'soft'))
    hands=(arm(29,55,22,50+2.6*pulse),arm(55,55,62,50-2.6*pulse))
    actor(im,t,p,f,1.2*S(clock),.5*pulse,hands,.65*C(3*clock),lift=.2*(1+C(clock)),pace=3)
    for j,col in enumerate(('*','+','~')):
        ftime=(k+j/3)%1
        u=(ftime*2)%1
        if ftime>=.5:u=1-u
        x=42-21.8*C(math.pi*u)
        y=47-37*(4*u*(1-u))
        X,Y=blend(((22,48),(62,48),(25,54))[j],(x,y),s)
        shape(im,X,Y,4.6*s,col,W,'#')
        if s>.8 and u>.27 and u<.73:
            glint(im,X+(-6 if ftime<.5 else 6),Y+3,U(u,.27,.73)*.53,'+')


BOLT='....###. ...#++#. ..#++#.. .#++###. #++++++# ###+@+#. ..#++#.. .#++#... .#+#.... .##.....'


def static(im,t,p):
    charge=H(t,.09,.23,.41,.48)
    shock=H(t,.409,.468,.65,.78)
    s=H(t,.02,.155,.395,.53)
    wig=S(TAU*9*t)
    jolt=S(TAU*16*t)
    f=face(t,(.1,.39,'soft'),(.39,.46,'puff'),(.46,.66,'gasp'),(.66,.82,'pout'),(.82,.92,'wink'))
    hands=(arm(29,52,22,40+5*charge*wig-1.8*shock),arm(55,53,60,55-14*shock,shock+.23,shock))
    grips=actor(im,t,p,f,.8*charge*wig+.77*shock*jolt,-1.1*shock+.8*charge*wig,hands,3.9*shock,
          spread=.47*shock,pace=3,force=1+.4*shock)
    if s>.05:
        x,y=blend(grips[0],(16-4*E(t,.39,.52),27+4*charge*wig-13*E(t,.39,.52)),s if t<.39 else 1)
        if s>.31:
            path(im,[grips[0],(x,y+5*s)],W,1)
            c.grasp(im,grips,(-1,))
        disk(im,x,y,9.4*s,K,11.5*s);disk(im,x,y,8*s,'*',10*s)
        disk(im,x-2*s,y-4*s,3*s,'n',4*s);disk(im,x-3*s,y-5*s,1.5*s,W,2*s)
        art(im,'.**. ****',x,y+11*s,s)
    if shock:
        for j,(x,y,angle) in enumerate(((14,13,20),(64,14,-23),(10,42,25),(70,39,-10))):
            b=shock*(.9+.14*S(TAU*12*t+j))
            art(im,BOLT,x,y,b*1.16,flip=j%2==0,spin=angle)
        for j in range(4):
            x=26+j*8
            path(im,[(x-2,12),(x,7),(x+2,10),(x+4,5+1.1*jolt)],CY,1.1*shock)
        for j in (-1,1):
            path(im,[(40+j*23,55),(40+j*29,53+2*jolt),(40+j*28,58),(40+j*32,56)],GOLD,1.55*shock)


DUCK='.....#####.... ....#+++++#... ...#++@++++#.. ...#+++++#o##. ...#++++++ooo# .#..#+++++##.. #+##++++++#... #+++hhh++++#.. #+++hh+++++#.. .#++++++hh#... ..#hhhhhh#.... ...######.....'
NOTE='...**** ...**** ...**.. ...**.. ...**.. .****.. *****.. .***...'


def duck(im,t,p):
    call=H(t,.06,.2,.38,.46)
    arrive=H(t,.28,.54,.71,.94)
    w=TAU*6*t
    f=face(t,(.08,.36,'kiss'),(.36,.53,'left'),(.53,.73,'happy'),(.73,.87,'wink'))
    actor(im,t,p,f,-1.7*arrive,.52*C(w),(
        arm(29,54,38-16*arrive,45+11*arrive,call+arrive),
        arm(54,54,51+7*arrive,44+8*arrive,call+arrive)),flick=.55*arrive)
    for j in range(3):
        u=(t-.09-j*.076)/.235
        if 0<u<1:
            art(im,NOTE.replace('*',['+','*','~'][j]),36-22*u,42-16*u+1.1*S(9*u),H(u,0,.14,.66,1)*.88)
    for j in range(2):
        a=H(t,.23+j*.11,.503+j*.1,.69+j*.08,.87+j*.08)
        scale=(1.18-.36*j)*H(t,.23+j*.11,.344+j*.11,.786+j*.08,.873+j*.08)
        x=M(8,24-12*j,a)
        y=76-6*scale-abs(S(7*TAU*t+j*2))*(1.6+1.2*j)
        direction=-1 if t>.706+j*.077 else 1
        art(im,DUCK,x,y,scale,flip=direction<0)
        disk(im,x+direction*.74*scale,y-3.4*scale,1.02*scale,K)
    heart(im,t,.51,.79,17,57,-2,-15,.62)


BOT='......###...... ......#*#...... ......###...... ..###########.. .#uuuuuuuuuum#. .#u#########m#. .#u#@~###@~#m#. .#u#~~###~~#m#. .#u#########m#. .#uummmmmmmmm#. ..###########.. ...#mmm+mmm#... ...#u+***+m#... ...#um***mm#... ...#########...'
KEY='.##..##. #++##++# #+####+# .#+##+#. ..#++#.. ...++...'


def robot(im,t,p):
    wind=H(t,.09,.2,.32,.4)
    go=H(t,.32,.59,.74,.91)
    s=H(t,.04,.17,.87,.969)
    x=39+23*go
    y=55+8*go-5.3*U(t,.37,.55)-6*U(t,.74,.9)-1.15*abs(S(8*TAU*t))*go
    f=face(t,(.12,.31,'wink'),(.31,.49,'wow'),(.49,.7,'right'),(.7,.835,'soft'))
    grips=actor(im,t,p,f,-.5+2*go,.9*wind*S(TAU*9*t),
          (arm(31,56,31.5,58+5*go,s),arm(54,55,51+6*go,52+1.45*wind*C(8*TAU*t)-4*go,s)),flick=go*.47)
    if s<.1:return
    for j in (-1,1):
        kick=S(TAU*8*t)*j*go
        box(im,x+(j*3.8-2.5)*s,y+6*s,5*s,(4+kick)*s,'#')
        box(im,x+(j*3.8-1.4)*s,y+(7.5+kick)*s,3*s,1.75*s,'Y')
        cord(im,[(x+4*j*s,y+3*s),(x+8*j*s,y+(4-2*go+2*kick)*s)],'~',1.9*s)
    art(im,BOT,x,y,s*1.15)
    art(im,KEY,x+8*s,y-3,1.08*s,sx=.8+.2*C(12*TAU*t),spin=35+wind*65*S(TAU*7*t))
    c.grasp(im,grips,(-1,))
    if go>.5:heart(im,t,.49,.78,x,52,5,-17,.61)


BOX='################## #+o+o+o+o+o+o+o+o# #++++++++++++++++# ################## .#vvlvvvllvvvlvv#. .#vvlll++++llvvv#. .#vv++@@@@@@++vv#. .#vvv++@@@@++vvv#. .#vvv++@@@@++vvv#. .#vvv++v++v++vvv#. .#vvv+vvvvvv+vvv#. .#VVVVVVVVVVVVVV#. ..##############..'
CLOWN='....#*###*#.... ...#**+++**#... ..#*++@+@++*#.. .#############. #*#@@@@@@@@@#*# #*#@@##@@##@#*# #*#@@#@@@#@@#*# .##@n@@rr@n@##. ..#@@#@@@#@@#.. ...#@@###@@#... ....#######.... ..#**#+*+#**#.. ..#**#+++#**#.. ...###...###...'


def jack(im,t,p):
    s=H(t,.03,.155,.84,.942)
    a=H(t,.393,.49,.69,.803)
    pop=U(t,.39,.526)+.38*U(t,.54,.639)
    twist=S(TAU*7*t)*H(t,.08,.2,.36,.41)
    x=49+2*twist+4*a
    y=62+1.35*twist
    f=face(t,(.12,.33,'right'),(.33,.432,'closed'),(.432,.551,'gasp'),(.551,.74,'pinch'),(.74,.87,'soft'))
    grips=actor(im,t,p,f,-2.1*a,1.34*twist-1.7*pop,(arm(31,54,37-9*a,61-17*a),
          arm(55,54,58+2*twist,58+2*twist-8*a)),1.6*pop,lift=pop*.28,spread=.5*pop)
    if s<.1:return
    if a>.02:
        cx=x+a*(8+1.93*S(TAU*7*t))
        cy=y-4-17*a-6*pop
        wire=[(M(x,cx,j/9)+(2*j%4-1)*2.7*a,M(y-3,cy+5,j/9)) for j in range(10)]
        cord(im,wire,'d',1.27)
        art(im,CLOWN,cx,cy,1.18*a,spin=8*S(TAU*5*t))
    art(im,BOX,x,y,s*1.12)
    c.grasp(im,grips,(-1,))
    if a<.32:c.grasp(im,grips,(1,))
    for j in range(6):
        spark(im,t,.4+j*.029,.61+j*.029,60,41,C(j*TAU/6)*13,S(j*TAU/6)*13,.91,['+','~','*'][j%3])


def arcade(im,t,p):
    s=H(t,.045,.158,.789,.924)
    win=H(t,.568,.642,.755,.859)
    play=H(t,.135,.21,.55,.601)
    move=S(TAU*5*t)
    x,y=41,60
    f=face(t,(.08,.293,'left'),(.293,.409,'right'),(.41,.54,'wow'),(.54,.59,'half'),(.59,.747,'star'),(.747,.875,'happy'))
    grips=actor(im,t,p,f,.84*play*move-1.18*win,.82*play*C(TAU*9*t)-1.33*win,(
        arm(28,56,32.1+2.55*move-6*win,64-17*win,s),arm(56,56,51.7+5*win,65.3+1.1*move-18*win,s)),
        flick=1.52*win,lift=U(t,.592,.71))
    if s<.08:return
    # A cabinet with a working joystick, bouncing ball and moving paddle.
    def r(xx,yy,w,h,col):box(im,x+s*xx,y+s*yy,s*w,s*h,col)
    r(-14,-13,28,26,'#');r(-12,-12,24,23,'R')
    r(-14,-12,28,4,'r')
    for a in range(5):r(-11+4.8*a,-11,3,1.5,'+' if (a+int(t*17))%3 else '@')
    r(-11,-7.8,22,12,'u');r(-10,-7,20,10,'B')
    for a in range(5):
        if t<.18+.081*a:r(-8.7+3.6*a,-6,2.7,1.5,['*','~','+','q','r'][a])
    if win<.15:
        r(-3+move*6,1.2,6,1,'~')
        r(6*S(TAU*4*t),-4+3*abs(move),2,2,'@')
    else:
        art(im,'######### #h+++++h# #h+++++h# .#h+++h#. ..#h+h#.. ...#+#... ..#+++#.. .#######.',x,y-2*s,.96*s*win)
    r(-14,5,28,5,'r');r(-13,10,26,2,'O')
    r(-10,6,9,2,'#')
    jx=x+s*(-5.5+2.7*move)
    path(im,[(x-5*s,y+6*s),(jx,y+4*s)],'#',1.7*s)
    shape(im,jx,y+4*s,2.4*s,'+')
    for j in (0,1):
        disk(im,x+(4+j*4)*s,y+(7+(j-.5)*move)*s,1.8*s,K)
        disk(im,x+(4+j*4)*s,y+(7+(j-.5)*move)*s,1.05*s,('~','+')[j])
    c.grasp(im,grips)
    for j in (1,-1):
        spark(im,t,.55,.765,x+17*j,52,3*j,-17,.98,'+')
        spark(im,t,.625,.827,x+20*j,51,6*j,-11,.67,'~')


RABBIT='..###...###.. .#@@@#.#@@@#. .#@n@#.#@n@#. .#@n@#.#@n@#. .#@n@#.#@n@#. .#@d@@#@@d@#. .#@@@@@@@@@#. #@@@@@@@@@@@# #@@#@@@@@#@@# #@@#@@n@@#@@# #@n@@###@@n@# .#@@@@@@@@d#. ..##d@@@d##.. ..#@#@@@#@#.. ..###ddd###..'


def magic(im,t,p):
    s=H(t,.04,.175,.817,.94)
    pop=H(t,.4,.529,.732,.826)
    b=U(t,.431,.558)
    wag=S(TAU*6*t)
    x=29+1.1*wag*pop
    y=60+1.12*b
    flick=H(t,.11,.241,.422,.55)
    f=face(t,(.08,.24,'left'),(.24,.388,'wink'),(.388,.47,'closed'),(.47,.69,'gasp'),(.69,.85,'happy'))
    grips=actor(im,t,p,f,-1.45*pop,.47*wag-1.3*b,(
        arm(27,56,24,63,s),arm(55,53,53+3*wag*flick,48-4*wag*flick,s)),flick=1.1*b)
    if s<.16:return
    wx,wy=grips[1]
    tipx=42-10*flick
    tipy=50-4.5*flick-1.08*wag*flick
    cord(im,[(wx,wy),(tipx,tipy)],'l',1.65*s)
    c.grasp(im,grips,(1,))
    art(im,c.STAR,tipx,tipy,.45*s)
    if pop>.02:
        art(im,RABBIT,x+.7*wag,55-9*pop-2.1*b,1.13*pop,sy=1+.05*wag)
    # The brim stays in front of the emerging bunny.
    art(im,'#################### #xxxxxxxxxxxxxxxxxx# #################### ..#vvvvvvvvvvvvvv#.. ..#lllll++++lllll#.. ..#vvvvv+@@+vvvvv#.. ..#vvvvv++++vvvvv#.. ...#zzzzzzzzzzzz#... ...#zzzzzzzzzzzz#... ...#zzzzzzzzzzzz#... ...#xxxxxxxxxxxx#... ....############....',x,y,s*1.18)
    c.grasp(im,grips,(-1,))
    for j in range(6):
        a=j*TAU/6
        spark(im,t,.368+j*.022,.625+j*.022,x,51,16*C(a),14*S(a)-8,1.12,['+','~','*'][j%3])
    heart(im,t,.638,.84,22,40,-6,-10,.47)


def melon(im,t,p):
    s=H(t,.042,.169,.829,.958)
    bites=(U(t,.225,.431),U(t,.47,.66),U(t,.683,.837))
    nib=sum(bites)
    # Each fresh bite is centred on the lower lip. The changing head bob
    # is shared by the hands and fruit, including the third, smaller bite.
    dx,dy=S(3*t*TAU),1.3*nib
    mx,my=lips(t,dx,dy)
    x=M(43+dx,mx,nib)-bites[0]+4*bites[1]-5*bites[2]
    y=M(56.9,my+6.5,nib)
    f=face(t,(.12,.255,'love'),(.255,.32,'wow'),(.32,.41,'pinch'),(.41,.515,'soft'),(.515,.57,'wow'),(.57,.655,'hug'),(.655,.728,'soft'),(.728,.81,'pinch'),(.81,.906,'happy'))
    if any(a-.034<t<a for a in (.329,.565,.759)):f='nibble'
    grips=actor(im,t,p,f,dx,dy,lap(x,y,11.25,s),flick=.59*nib)
    if s<.08:return
    piece=sheet()
    for r,col in [(13.4,K),(12,'G'),(10,'q'),(8.9,'w'),(7.84,'r')]:
        disk(piece,x,y-4*s,r*s,col)
    box(piece,x-15*s,15,31*s,y-4*s-15,(0,0,0,0))
    box(piece,x-13.4*s,y-5*s,26.8*s,1.42*s,'e')
    for dx,dy in [(-5.5,-2),(0,-1.2),(5,-2),(-2.8,1.2),(2.8,1.2)]:
        box(piece,x+dx*s,y+dy*s,1*s,1.4*s,'#')
    for a,dx in [(.329,1),(.565,-4),(.759,5)]:
        if t>=a:
            if s>.26:
                arc=[(x+(dx+3.35*C(m*math.pi/12))*s,y+(-4+3.35*S(m*math.pi/12))*s) for m in range(13)]
                path(piece,arc,'R',1.48*s)
            disk(piece,x+dx*s,y-4*s,3.12*s,(0,0,0,0))
            for sign in (1,-1):
                h=U(t,a,a+.117)
                if h>.04:disk(im,mx+sign*(4.8+4.2*h),y-5-3*h,1.1*h,'r')
    stamp(im,piece)
    c.grasp(im,grips)
    heart(im,t,.36,.606,64,38,5,-19,.62)
    heart(im,t,.73,.89,22,39,-5,-13,.55)


BUN='.....##########..... ...##hhhhhhhhhh##... ..#hhwhehhwhhhwhh#.. .#hhhhhhhhhhwhhhhh#. #hhhhhhwhhhhhhhwhhh# #hhhhhhhhhhhhhhhhhh# #oooooooooooooooooo# .##################.'
BURGER=[
    '.##################. #hhhhhhhhhhhhhhhhhh# #oooooooooooooooooo# .##################.',
    '.##################. #ffffffefeffffffeff# #eeeeeeeeeeeeeeeeee# .##################.',
    '#################### .#+++++++w++++++++#. ..###+++++###+++##.. .....##++#...###....',
    '.##################. #rrrrrRrrrrrrRrrrrr# .#RRRRRRRRRRRRRRRR#.',
    '.###.####.###.#####. #qqq#qqqq#qqq#qqqqq# #gggggggggggggggggg# .###.###.####.#####.',
    BUN,
]


def burger(im,t,p):
    s=H(t,.035,.12,.816,.955)
    finale=H(t,.6,.712,.817,.94)
    balance=S(TAU*4*t)*finale
    phase=TAU*(t-.103)/.101
    x=42+balance
    y=68+.49*balance
    f=face(t,(.085,.205,'left'),(.205,.401,'right'),(.401,.55,'wow'),(.55,.701,'gasp'),(.701,.83,'love'),(.83,.914,'soft'))
    items=[]
    hands=[(30.5,61),(53.5,61)]
    for j,item in enumerate(BURGER):
        start=.045+j*.104
        u=E(t,start,start+.127)
        if u<=.012:continue
        side=2*(j%2)-1
        xx=x+21*(1-u)*side+balance*.44*j
        drop=-(7*(1-u)+6*U(t,start,start+.124))*(1-.146*j)
        yy=y-j*3.16*s-(1.95*s if j==5 else 0)+drop+U(t,start+.124,start+.17)
        grip=H(t,start,start+.043,start+.091,start+.161)
        if grip:
            index=j%2
            px=xx+side*min(9.9,4*u+6)
            hands[index]=blend(hands[index],(max(20,min(px,64)),yy+1.05),grip)
        items.append((item,xx,yy,s*min(1,2*u)*1.09,-13*(1-u)*side))
    grips=actor(im,t,p,f,.77*S(3*TAU*t),-1.23*finale+.58*C(phase),
         (arm(28,55,*hands[0],s),arm(54,55,*hands[1],s)),flick=finale)
    if s<.045:return
    disk(im,x,y+3.6*s,14*s,K,2.52*s)
    disk(im,x,y+3.4*s,12.9*s,'@',1.47*s)
    for item,xx,yy,size,spin in items:
        art(im,item,xx,yy,size,spin=spin)
    c.grasp(im,grips)
    spark(im,t,.65,.85,60,49,5,-10,1.12)
    spark(im,t,.69,.88,24,54,-6,-15,.77,'~')


GOLDFISH='...........##. ....######.#o# ..##oooohh#oo# .#oo@oooohhoo# #oo#ooohhhho#. #ooooowwwhho#. .#rhhwwwhh#oo# ..##hhhhh#.#o# ....#####..##.'


def fish(im,t,p):
    s=H(t,.04,.169,.838,.951)
    scoop=H(t,.196,.531,.64,.818)
    cast=H(t,.09,.294,.35,.5)
    release=E(t,.61,.821)
    x=27-8*cast-4.1*scoop
    y=58+7*cast-14*scoop
    f=face(t,(.09,.295,'left'),(.295,.414,'half'),(.414,.58,'gasp'),(.58,.722,'happy'),(.722,.882,'soft'))
    grips=actor(im,t,p,f,-1.74*cast-1.1*scoop,1.44*cast-1.12*scoop,(
        arm(30,55,35-3.6*scoop,55-4*scoop,s),arm(54,56,48,61-4*scoop,s)),flick=.63*scoop)
    if s<.1:return
    # A glass bowl, with a landing splash as the goldfish dives back in.
    X,Y=25,67
    disk(im,X,Y,14*s,'#',9*s);disk(im,X,Y,12.7*s,'u',7.5*s)
    disk(im,X,Y+2*s,11.5*s,'m',5.7*s)
    disk(im,X,Y-3*s,12.7*s,'~',2.6*s)
    disk(im,X-8*s,Y,1.6*s,'@')
    cord(im,[grips[0],(x+1,y)],'h',1.8*s)
    disk(im,x,y,8*s,K,5.2*s);disk(im,x,y,7*s,'n',4.2*s)
    disk(im,x,y,5.9*s,'d',3.2*s)
    fx=M(26+4*S(3*TAU*t),x,scoop)+7.5*release*(1-release)
    fy=M(66,y-3*scoop,scoop)-7*U(t,.632,.78)
    art(im,GOLDFISH,fx,fy,s*1.1,flip=t>.666,spin=21*U(t,.355,.547)-27*U(t,.663,.827))
    c.grasp(im,grips,(-1,))
    for a in (.34,.755):
        for j in (-1,1):
            u=(t-a)/.155
            if 0<u<1:
                shape(im,24+j*(5+8*u),63-8*S(math.pi*u),1.63*S(math.pi*u),'~')
    spark(im,t,.465,.664,17,37,-3,-9,.97,'+')


AIRPLANE='.............### ..........###@@# .......###@@@@i# ....###@@@@@ii#. .###@@@@@@iiid#. #wwwwwwdiiidd#.. .###iiidd@@d#... ....#ii#@@@d#... ....#i###@d#.... ....##...##.....'


def plane(im,t,p):
    s=H(t,.038,.154,.826,.934)
    fly=H(t,.32,.54,.674,.84)
    u=E(t,.295,.881)
    x=42-28*S(TAU*u)
    y=54-42*S(math.pi*u)
    f=face(t,(.098,.271,'wink'),(.271,.459,'left'),(.459,.657,'wow'),(.657,.762,'right'),(.762,.902,'happy'))
    grips=actor(im,t,p,f,-1.36*S(TAU*u),-1.21*fly,(
        arm(29,56,36-13*fly,56-11*fly,s),arm(54,55,49+12*fly,56-10*fly,s)),flick=1.24*fly)
    if s<.16:return
    if t<.297:
        v=E(t,.11,.297)
        def paper(xx,yy):return (42+(xx-42)*s,55.5+(yy-55.5)*s)
        pts=[paper(33,50),paper(51,50),paper(51,61),paper(33+13*v,61)]
        poly(im,pts,'d');path(im,pts+[pts[0]],K,1.2)
        poly(im,[pts[0],paper(42+6*v,51),pts[3]],'@')
        path(im,[pts[0],pts[2]],'i',1.6*s)
        c.grasp(im,grips)
    else:
        for j in range(1,5):
            w=max(0,u-j*.029)
            if .025<u<.98:disk(im,42-28*S(TAU*w),54-42*S(math.pi*w),(.98-.12*j)*fly,'@')
        # Align the folded nose with the tangent of the flight arc.
        heading=math.degrees(math.atan2(42*C(math.pi*u),-56*C(TAU*u)))
        art(im,AIRPLANE,x,y,s*1.08,spin=heading-37)
    spark(im,t,.427,.676,49,12,6,-4,.85,'+')


def donut(im,t,p):
    s=H(t,.04,.17,.833,.96)
    look=H(t,.157,.309,.486,.615)
    bite=U(t,.602,.804)
    dx,dy=-.42*look,.5*S(3*TAU*t)
    mx,my=lips(t,dx,dy)
    x=M(43-6.9*look,mx-4.8,bite)
    y=M(58.3-21*look,my+12.75,bite)
    f=face(t,(.086,.227,'love'),(.227,.522,'wink'),(.522,.649,'wow'),(.649,.773,'pinch'),(.773,.9,'soft'))
    if .661<t<=.703:f='nibble'
    grips=actor(im,t,p,f,dx,dy,(
        arm(28,54-5*look,x-9.8,y+4.3,s),arm(54,53-3*look,x+9.8,y+4.3,s)))
    if s<.04:return
    ring=sheet()
    for r,dy,col in [(12,0,'#'),(10.8,.2,'h'),(10.2,-.65,'*'),(9.85,-1,'n'),(5.64,0,'O'),(5.1,0,'#'),(4.1,0,(0,0,0,0))]:
        disk(ring,x,y+dy*s,r*s,col)
    for j in range(12):
        theta=j*TAU/12
        dx=7.7*C(theta);dy=7.7*S(theta)
        path(ring,[(x+s*dx,y+s*(dy-1)),(x+s*(dx+1),y+s*(dy-1+(-1)**j))],['+','~','@','v'][j%4],1.1*s)
    if t>.703:
        for dx,dy in ((3,-10.8),(6.2,-9.7),(9,-7.4)):
            disk(ring,x+dx*s,y+dy*s,3.02*s,(0,0,0,0))
        for j in (-1,1):
            u=U(t,.706,.792)
            if u>.1:disk(im,mx+j*(4.4+3.8*u),my+2.3-1.2*u,1.12*u,'h')
    stamp(im,ring)
    c.grasp(im,grips)
    heart(im,t,.348,.584,60,36,10,-17,.56)
    heart(im,t,.718,.945,22,40,-8,-13,.72)


def accordion(im,t,p):
    s=H(t,.029,.161,.84,.961)
    phase=TAU*(3.32*t-.314)
    wave=S(phase)
    x=42+1.6*C(phase)
    y=56+.93*wave
    span=11+4*wave
    f=face(t,(.102,.243,'soft'),(.243,.39,'sing'),(.39,.549,'happy'),(.549,.706,'sing'),(.706,.859,'soft'))
    grips=actor(im,t,p,f,1.44*C(phase),.66*S(phase*2),lap(x,y,span+3.45,s),flick=.84*wave,lift=.34*abs(wave))
    if s<.085:return
    box(im,x-span*s,y-6.6*s,2*span*s,13.3*s,'#')
    for j in range(8):
        xx=x+span*s*(-1+j/4)
        box(im,xx,y-5.17*s,span*s/4-.9,10.31*s,'v' if j%2 else 'l')
        box(im,xx,y-.62*s,span*s/4-.9,1.32*s,'+')
    for j in (-1,1):
        xx=x+span*s*j
        box(im,xx-3.6*s,y-8*s,7.2*s,16*s,'#')
        box(im,xx-2.5*s,y-6.7*s,5*s,13.4*s,'*')
        for k in range(5):
            if j>0:box(im,xx-1.6*s,y+(2.4*k-5.6)*s,3.2*s,1.8*s,'@')
            else:disk(im,xx+(-1)**k*.67*s,y+(2.35*k-4.6)*s,.97*s,'+')
    c.grasp(im,grips)
    for j in range(6):
        u=(t-.087-j*.094)/.317
        if 0<u<1:
            dx=63+6*u if j%2==0 else 14-5*u
            art(im,NOTE.replace('*',['*','+','~'][j%3]),dx,49-31*u,S(math.pi*u)*1.28,spin=9*S(8*u))


def capsule(im,t,p):
    s=H(t,.037,.156,.656,.813)
    turn=H(t,.143,.253,.383,.514)
    emerge=H(t,.46,.621,.728,.856)
    crack=H(t,.628,.71,.802,.93)
    w=TAU*7*t
    f=face(t,(.126,.383,'left'),(.383,.519,'wink'),(.519,.699,'wow'),(.699,.831,'star'),(.831,.927,'happy'))
    grips=actor(im,t,p,f,-1.32*s,1.09*turn*S(w)-crack,(
        arm(30,56,27.5+turn*1.5*C(6*TAU*t)+9.5*emerge,63+1.75*turn*S(6*TAU*t)-4*emerge),
        arm(53,57,49+4*emerge,60-4*emerge)),flick=.71*crack)
    x=23;y=61
    if s>.08:
        box(im,x-11*s,y-3*s,22*s,17*s,'#')
        box(im,x-9.5*s,y-2*s,19*s,14*s,'r')
        box(im,x-6*s,y+6*s,12*s,6*s,'#')
        disk(im,x,y-10*s,12.8*s,'#')
        disk(im,x,y-10*s,11.6*s,'u')
        for j,(dx,dy,col) in enumerate(((-7,-10,'*'),(-3,-14,'+'),(4,-13,'~'),(7,-8,'v'),(1,-7,'g'),(-5,-5,'h'))):
            shape(im,x+dx*s,y+(dy+turn*S(w+j))*s,3.66*s,col)
        box(im,x-7*s,y-24*s,14*s,4*s,'#')
        box(im,x-6*s,y-23*s,12*s,2.6*s,'r')
        disk(im,x,y+2*s,4.4*s,K);disk(im,x,y+2*s,3.2*s,'w')
        path(im,[(x-2.7*s*C(6*TAU*t),y+2*s-2.7*s*S(6*TAU*t)),
             (x+2.7*s*C(6*TAU*t),y+2*s+2.7*s*S(6*TAU*t))],'O',1.56*s)
    c.grasp(im,grips,(-1,))
    if emerge>.05:
        u=E(t,.451,.621)
        X,Y=23+20*u,70-11*u
        r=5.78*emerge
        disk(im,X,Y,r,K)
        disk(im,X,Y,r*.82,'@')
        disk(im,X-2*crack,Y-1.75*crack,r*.82,'*',r*.82*(1-crack*.76))
        box(im,X-r,Y,r*2,1,'#')
    if crack>.04:
        art(im,'.##...##...##. #++#.#++#.#++# #+@+#+@@+#+@+# .#++++++++++#. .#++rr++rr++#. ..#++++++++#.. ..##########..',42,54-4*crack,crack*1.17)
        spark(im,t,.644,.903,50,49,5,-7,.85)
        spark(im,t,.655,.891,31,51,-6,-10,.74,'~')


def comet(im,t,p):
    s=H(t,.04,.201,.723,.884)
    a=E(t,.219,.792)
    angle=-.19-.49*a
    f=face(t,(.098,.232,'right'),(.232,.63,'taunt'),(.63,.733,'gasp'),(.733,.896,'star'))
    grips=actor(im,t,p,f,1.1*s,-.57*a,(
        arm(34,55,40,48,s),arm(56,47,58,39-2*a,s)),pace=2)
    if s>.11:
        X,Y=blend(grips[1],(50,33),s)
        def at(x):return (X+x*C(angle)*s,Y+x*S(angle)*s)
        end=at(22)
        cord(im,[at(0),at(22)],'v',5.7*s)
        for v in (2,10,17):
            path(im,[at(v),at(v+2)],'+',5.8*s)
        disk(im,*end,5.2*s,K);disk(im,*end,4*s,'~');disk(im,end[0]-.92*s,end[1]-1.2*s,1.6*s,W)
        cord(im,[at(10),grips[1]],'v',1.47*s)
        c.grasp(im,grips,(1,))
    for j in range(8):
        spark(im,t,.093+j*.079,.31+j*.079,9+8*j,11+(j*7)%16,0,-3,.78,'+' if j%2 else '~')
    if .225<t<.815:
        u=(t-.225)/.59
        z=H(u,0,.21,.76,1)
        X=67-52*u
        Y=8+18*u*u
        for j in range(3):
            path(im,[(X,Y+j),(X+min(11,68-X),Y-3+j)],['+','o','*'][j],z*2)
        art(im,c.STAR,X,Y,z*.94,spin=25*S(TAU*u))


DINO='.....#o#.#o#...... ...###o##oo##..... ..#gggggggggg#.... .#gqqqqggggggg#... .#gqqqqqqggggg###. .#gggggggggggggo#. .#gg##gggggg##g#.. #ggg##gggggg##gg#. #gnhwhhhhhhhhwnn#. #gww#wwwwww#wwgg#. .#gww######wwgg#.. ..#gggwwwwgggg#... .#gg#wwwwww#gg#... .#gg#wwwwww#gg##.. ..##gwwwwwwg##gg#. ...#ggwwwwggggg#.. ....###########...'


def dino(im,t,p):
    s=H(t,.04,.181,.812,.95)
    hatch=H(t,.386,.529,.74,.865)
    crack=H(t,.241,.36,.778,.864)
    bounce=U(t,.386,.552)+.49*U(t,.555,.689)
    shake=S(TAU*10*t)*H(t,.183,.347,.396,.468)
    x=28+1.85*shake
    y=62+.41*shake
    f=face(t,(.099,.286,'left'),(.286,.404,'wow'),(.404,.483,'pinch'),(.483,.656,'star'),(.656,.798,'soft'),(.798,.87,'left'))
    grips=actor(im,t,p,f,-1.31*s+.8*shake,.56*shake-1.35*bounce,(
        arm(26,55,x-10,63+2*hatch,s),arm(49,56,x+10.9,63-1.5*hatch,s)),
        flick=1.21*bounce)
    if s<.08:return
    # The whole shell is below the hatching dinosaur. Its jagged front
    # rim is redrawn on top so that only the face and two paws peek out.
    if hatch<.885:
        upper=1-H(t,.421,.515,.734,.811)
        disk(im,x,y,11.9*s,K,13.4*s*upper)
        disk(im,x,y,10.7*s,'w',12.1*s*upper)
        if upper>.72:
            disk(im,x+5*s,y-5*s,2.17*s,'g')
            disk(im,x-3*s,y-8*s,1.76*s,'m')
        if crack:
            path(im,[(x-4,y-7*crack),(x-1,y-5*crack),(x-3,y-3*crack),(x,y),(x+2,y-2*crack),(x+5,y)],K,1.13*crack)
    if hatch>.02:
        dx=x+.45*S(TAU*5*t)
        dy=y-8*hatch-3.6*bounce
        # The crest and pointed tail give the hatchling a readable side
        # silhouette even next to the green frog in the rain story.
        for j in range(3):
            xx,yy=dx+(8+1.25*j)*hatch,dy+(-8+4*j)*hatch
            poly(im,[(xx-3*hatch,yy+4*hatch),(xx,yy-2*hatch),(xx+3*hatch,yy+4*hatch)],K)
            poly(im,[(xx-2*hatch,yy+3*hatch),(xx,yy),(xx+2*hatch,yy+3*hatch)],'o')
        art(im,DINO.replace('g','m').replace('q','u'),dx,dy,hatch*1.23)
        if hatch>.75:
            for j in (-1,1):
                box(im,dx+1.8*j-.5,dy-.25,1,1,K)
                box(im,dx+3.8*j-.5,dy+1.8,1.53,1.5,W)
                disk(im,x+j*6,y,1.75*hatch,'m')
        art(im,'...####.. ..#wwww#. .#wgwww## #wwww##w# .##.#...#',dx,dy-9,1.04*hatch,spin=13*S(TAU*3*t))
    part=sheet()
    disk(part,x,y,11.9*s,K,13.4*s);disk(part,x,y,10.6*s,'w',12.2*s)
    for dx,dy,col,r in [(-5,5,'g',2.47),(5,4,'m',2),(1,9,'g',1.81)]:
        disk(part,x+dx*s,y+dy*s,r*s,col)
    ridge=[(x+s*j,y+(-1 if j%6==0 else 1)*s*crack) for j in range(-12,13,3)]
    poly(part,ridge+[(x+16,39),(x-16,39)],(0,0,0,0))
    if crack>.22:path(part,ridge,K,1.25*s)
    stamp(im,part)
    for j in (1,-1):
        disk(im,x+j*6*s,y,2.58*hatch,K)
        disk(im,x+j*6*s,y,1.68*hatch,'u')
        spark(im,t,.425,.628,x+j*9,50,6*j,-13,.81)
    c.grasp(im,grips)
    heart(im,t,.61,.821,20,43,-5,-14,.54)


def shell(im,t,p):
    s=H(t,.049,.221,.805,.938)
    close=H(t,.18,.35,.466,.56)
    tuck=H(t,.22,.362,.462,.618)
    cap=H(t,.33,.562,.753,.862)
    jig=S(TAU*7*t)*close
    x=42+.81*jig
    f=face(t,(.097,.216,'wow'),(.216,.369,'half'),(.369,.523,'closed'),(.523,.717,'wink'),(.717,.841,'happy'))
    grips=actor(im,t,p,f,.59*jig,7.23*tuck+1.6*close,(
        arm(27,57,26+4*tuck,54-13*cap-5*close,s),arm(54,58,58-4*tuck,54-14*cap-5*close,s)),flick=1.45*cap)
    if s<.05:return
    x0=42.3+.7*jig
    y=76-23*s
    part=sheet()
    for r,col in ((23,'#'),(21.4,'w')):
        disk(part,x0,y,r*s,col,r*s)
    for dx,dy,k in ((-13,9,3.4),(2,14,3),(15,5,2.7),(-6,4,1.95)):
        disk(part,x0+dx*s,y+dy*s,k*s,'n')
    ridge=[(x0+j*4.53*s,y+(-2.44 if j%2 else 1.5)*s) for j in range(-5,6)]
    poly(part,ridge+[(x0+26,15),(x0-26,15)],(0,0,0,0))
    path(part,ridge,'#',1.61*s)
    stamp(im,part)
    c.grasp(im,grips)
    if max(cap,close)>.03:
        w=max(cap,close)
        rx=17+7*close
        ry=11+31*close
        yb=17+36*close
        top=sheet()
        disk(top,x0,yb,rx*w,'#',ry*w)
        disk(top,x0,yb,(rx-1.55)*w,'w',(ry-1.6)*w)
        for j in range(3):disk(top,x0+(j-1)*8*w,yb-(4+3*(j%2))*w,2.05*w,'n')
        rim=[(x0+j*rx*.2*w,yb+(-1.9 if j%2 else 1.32)*w) for j in range(-5,6)]
        poly(top,rim+[(x0+28,84),(x0-28,84)],(0,0,0,0));path(top,rim,K,1.53*w)
        stamp(im,top)
        if close>.4:
            for j in (-1,1):
                disk(im,x0+j*6,yb-16*close,1.82*close,K,2.86*close)
                disk(im,x0+j*11,yb-12*close,2.25*close,'n',1.49*close)
            art(im,'..####.. .#hhhh#. #oooooo# .######.',x0,yb-11*close,close)
    for j in (-1,1):spark(im,t,.486,.733,42+20*j,23,8*j,-12,1.06,'+')


PILLOW='#..............# ##..########..## #u##@@@@@@@@##u# .#@@@@@@@@@@@@#. .#@@@@@@@@@@@@#. .#@@@@@++@@@@@#. .#@@@++++++@@@#. .#@@@@++++@@@@#. .#@@@@+@@+@@@@#. .#@@@@@@@@@@@@#. .#@dddddddddd@#. #u##dddddddd##u# ##..########..## #..............#'


def pillow(im,t,p):
    s=H(t,.05,.148,.802,.958)
    hit=U(t,.162,.357)+U(t,.534,.716)
    dodge=U(t,.343,.532)
    v=H(t,.19,.306,.659,.799)
    phase=S(TAU*7*t)
    x=28+28*hit-4*dodge
    y=57-6.3*hit-8*dodge
    f=face(t,(.11,.22,'wink'),(.22,.298,'pinch'),(.298,.399,'right'),(.399,.512,'puff'),(.512,.687,'happy'),(.687,.86,'soft'))
    grips=actor(im,t,p,f,1.92*hit-2.4*dodge,1.7*dodge-.78*hit,
          (arm(31+6.6*hit,53,x-1-7.8*hit,y+6-3.8*hit,s),arm(56,54,51+11*hit,56-9*hit,s)),
          flick=1.21*(hit+dodge),pace=4)
    art(im,PILLOW,x,y,1.27*s,spin=-18+56*hit-31*dodge)
    c.grasp(im,grips,(-1,))
    art(im,PILLOW.replace('u','*').replace('@','t').replace('d','n'),63+2*v-7.6*dodge,53-21*dodge+3*phase,v*1.28,flip=True,spin=17-45*dodge+39*hit)
    for j in range(10):
        u=(t-(.206+.188*(j//4)+.019*(j%4)))/.265
        if 0<u<1:
            x0=52+(13*(j%3)-15)*u
            y0=42-20*S(math.pi*u)+9*u
            art(im,'...dd ..d@@ .d@@d d@@d. .dd..',x0,y0,S(math.pi*u)*1.18,spin=130*u)


BOO='....#######.... ...#@@@@@@@#... ..#@@@@@@@@@#.. .#@@@@@@d@@@@#. .#@@@@@@@@@@@#. #@@##@@@@@##@@# #@@##@@@@@##@@# #@n@@@###@@@n@# #@@@@@#*#@@@@@# #d@@@@@#@@@@@d# #d@@@@@@@@@@@d# #id@@@@@@@@@di# #ii@@@d@d@@@ii# #d###dd#dd###d# ##...##.##...##'


def ghost(im,t,p):
    s=H(t,.061,.206,.823,.95)
    approach=H(t,.22,.45,.552,.74)
    bob=S(TAU*4.38*t)
    fright=U(t,.378,.588)
    x=66-6*approach
    y=46-13*approach+3*bob
    f=face(t,(.075,.282,'sleepy'),(.282,.396,'right'),(.396,.56,'gasp'),(.56,.702,'kiss'),(.702,.87,'happy'))
    actor(im,t,p,f,-2.62*fright+1.18*approach,-1.37*fright,(
        arm(28,52,29-3*fright,55-13*fright,s),arm(56,53,54+4*approach,54-10*approach,s)),flick=1.44*fright)
    if s>.08:
        boo=BOO
        if t>.592:boo=boo.replace('#@@##@@@@@##@@#','#@#@@#@@@#@@#@#').replace('#@@@@@#*#@@@@@#','#@@@@@***@@@@@#')
        art(im,boo,x,y,1.25*s,spin=6*bob)
        for j in (-1,1):
            art(im,'.###. #@@d# #@@d# .###.',x+7.5*j*s,y+3.6*s+1.4*j*bob,s)
    for j in range(3):
        spark(im,t,.1+.09*j,.35+.08*j,70-4*j,54,-2,-21,1.02,'~')
    heart(im,t,.618,.887,65,31,3,-16,.72)


def butterfly(im,x,y,scale,t):
    if scale<.03:return
    flap=.35+.65*abs(C(TAU*8*t))
    for j in (-1,1):
        art(im,'..###.. .#nnn#. #nn@n*# #nnn**# .#***#. ..#v#. .#vlv#. .#vvv#. ..###..',
            x+3.44*scale*flap*j,y,scale,sx=flap,flip=j>0,spin=-5*j)
    box(im,x-.86*scale,y-3*scale,1.7*scale,7.6*scale,K)
    for j in (-1,1):path(im,[(x,y-2*scale),(x+1.6*j*scale,y-4.7*scale)],K,.81*scale)


def book(im,t,p):
    s=H(t,.038,.168,.818,.941)
    turn=H(t,.138,.232,.404,.472)
    emerge=H(t,.354,.476,.738,.859)
    u=E(t,.36,.817)
    y=60+1.12*S(TAU*3*t)
    x=42
    f=face(t,(.081,.237,'left'),(.237,.38,'right'),(.38,.52,'wow'),(.52,.621,'star'),(.621,.783,'soft'),(.783,.857,'wink'))
    grips=actor(im,t,p,f,1.3*emerge,.94*turn-.87*emerge,lap(x,y,14.7,s),flick=.45*emerge)
    if s<.08:return
    for j in (-1,1):
        def verts(pts):return [(x+j*u*s,y+v*s) for u,v in pts]
        for w,yy,col in ((16,-7,'#'),(15,-6,'v'),(13.7,-5.8,'w')):
            poly(im,verts([(0,yy+2),(w*.66,yy-1),(w,yy),(w,-yy),(0,-yy+3)]),col)
        for a in range(3):
            path(im,verts([(3,-1+a*2.65),(10,-3+a*2.65),(12,-2.7+a*2.65)]),'i',1*s)
    path(im,[(x,y-5*s),(x,y+8*s)],'V',1.3*s)
    if turn:
        a=math.pi*((t-.14)*7%1)
        xx=12*C(a)*turn;h=9*S(a)*turn
        poly(im,[(x,y-4),(x+xx,y-5-h),(x+xx,y+5-h),(x,y+7)],'d')
        path(im,[(x,y-4),(x+xx,y-5-h),(x+xx,y+5-h)],'i',1)
    c.grasp(im,grips)
    if emerge:
        bx=43+22*S(min(u*math.pi*1.18,1.57))+4*U(u,0,.33)
        by=53-38*S(u*1.76)
        butterfly(im,bx,by,1.29*emerge,t)
        for j in (0,1,2):
            spark(im,t,.396+.095*j,.575+.096*j,bx-5,by+7,-7,-3,.71,'+')


SCARF='######################## #rrr+++rrrrrrrr+++rrrrr# #rrr+++rrrrrrrr+++rrrrr# #RRRhhoRRRRRRRRhhoRRRRR# ######################## ...............#rrr##... ...............#+++r#... ...............#rrro#... ...............#rRrr#... ...............#######..'


def snowman(im,t,p):
    s=H(t,.064,.213,.8,.96)
    build=H(t,.282,.499,.809,.942)
    finish=H(t,.467,.589,.775,.865)
    wiggle=S(4*TAU*t)
    x=18+1.25*C(TAU*t*2)
    f=face(t,(.127,.29,'sleepy'),(.29,.484,'left'),(.484,.597,'wink'),(.597,.756,'happy'),(.756,.892,'soft'))
    actor(im,t,p,f,-1.47*build,.88*wiggle,(
        arm(28,54,22,59-12*build,s),arm(53,55,48,54-.76*wiggle,s)),flick=.72*s)
    if s>.037:
        art(im,SCARF,42-1.47*build,52+.66*wiggle,s*1.02)
        for side in (-1,1):
            path(im,[(x+side*7*s,76-8*s),(x+13*s*side,76-12*s),(x+14*s*side,76-15*s)],'e',1.34*s)
            path(im,[(x+side*12*s,76-11*s),(x+14*s*side,76-12*s)],'e',1.06*s)
        disk(im,x,76-9*s,10.55*s,K,9*s)
        disk(im,x,76-9*s,9.32*s,'d',7.7*s)
        disk(im,x,76-10*s,8.46*s,'@',6.7*s)
        for j in range(2):disk(im,x,76-(11-j*4)*s,1*s,'B')
    if build>.17 and s>.3:
        yy=76-10*s-12*build-4*U(t,.297,.5)
        disk(im,x,yy,8.75*build,K);disk(im,x,yy,7.34*build,'@')
        for j in (-1,1):
            disk(im,x+3.4*j*build,yy-.5,1*build,K)
            disk(im,x+4.66*j*build,yy+1.65,1.22*build,'n')
        poly(im,[(x,yy+1),(x+6*build,yy+2),(x,yy+3)],'o')
        art(im,'....###.... ...#@@@#... ...#@@@#... ..#rrrrr#.. .#rrrrrrr#. .#RRrrrrr#. #wwwwwwwww# ###########',x,yy-8,1.16*finish)
        art(im,SCARF,x,yy+9,.711*finish)
    for j in range(14):
        u=(t*2.17+j*.197)%1
        X=6+(13*j)%66+1.22*C(8*u);Y=4+63*u
        r=H(u,0,.18,.822,1)*s*clear_smile(X,Y)
        if j%3==0:glint(im,X,Y,.62*r,'@')
        else:disk(im,X,Y,1.02*r,'@')


FROG='..###....###.. .#qqq#..#qqq#. .#@#@####@#@#. #g@#@qqqq@#@g# #ggggqqqqgggg# #gnq#qqqq#qng# .#gqq####qqg#. ..##qwwwwq##.. .#g#wwwwww#g#. #ggg#wwww#ggg# .###########..'


def frog(im,t,p):
    s=H(t,.056,.209,.803,.947)
    rain=H(t,.073,.269,.675,.836)
    hop=H(t,.304,.505,.674,.855)
    jump=U(t,.324,.508)+U(t,.686,.818)
    a=S(3*TAU*t)
    f=face(t,(.08,.221,'pout'),(.221,.36,'right'),(.36,.504,'gasp'),(.504,.699,'happy'),(.699,.85,'wink'))
    grips=actor(im,t,p,f,1.12*a,-.7*jump,(
        arm(31,53,36,56,s),arm(54,54,57.5,47,s)),flick=.94*jump)
    if s>.069:
        x=47+2.43*a
        y=11+.91*C(4*TAU*t)
        start=grips[1]
        # Open beside the cheek, clear the fringe and finally swing over
        # the head. Reverse the same arc while folding the leaf away.
        outside=H(s,.04,.31,.39,.79)
        end=(M(start[0],x+10,E(s,.19,.88))*(1-outside)+71*outside,
             M(start[1],y,E(s,.10,.63)))
        join=blend(start,end,.76)
        join=(join[0]+5.6*E(s,.35,.68),join[1])
        cord(im,[start,join,end],'G',1.75*s)
        c.grasp(im,grips,(1,))
        leaf=sheet()
        disk(leaf,x,y,23*s,K,8.9*s)
        disk(leaf,x,y,21.5*s,'g',7.72*s)
        for j in range(-2,3):
            path(leaf,[(x+8*s,y-1),(x+j*8*s,y+5.2*s-abs(j))],'G',1.02*s)
        path(leaf,[(x-15*s,y-3*s),(x-7*s,y-5*s),(x+3*s,y-5*s)],'q',1.8*s)
        poly(leaf,[(x-24*s,y+1),(x-15*s,y+1),(x-23*s,y+5)],(0,0,0,0))
        stamp(im,leaf,end[0]-x-10*s,end[1]-y)
    for j in range(10):
        u=(t*2.37+j*.73)%1
        X=(9+6*(j%3) if j<6 else 65+3*(j%4))-u*4
        Y=5+56*u
        if rain>.1:path(im,[(X+1,Y),(X,Y+5*rain)],'u',1.31*rain)
    v=H(t,.169,.284,.82,.934)
    x=17+18*hop
    y=69-13*hop-16*jump
    art(im,FROG,x,y,v*1.16,sy=1-.15*jump)
    heart(im,t,.497,.753,23,44,-5,-10,.55)


LAMP='....#####.... ...#hhhhh#... ..#hh###hh#.. ..#h#...#h#.. .###########. .#YYhhhhhYY#. ############# #o#ooooooo#o# #o#+++++++#o# #o#+wwwww+#o# #o#+wwwww+#o# #o#+wwwww+#o# #o#+wwwww+#o# #o#+++++++#o# #o#ooooooo#o# ############# .#hhYhhhYhh#. ..#########.. .....#r#..... ....#rrr#.... ....#r#r#....'


def lantern(im,t,p):
    s=H(t,.045,.198,.799,.935)
    light=H(t,.297,.462,.709,.882)
    a=S(TAU*2.47*t)
    x=58+4.22*a
    y=60+1.43*C(4.94*TAU*t)
    f=face(t,(.097,.285,'right'),(.285,.424,'wow'),(.424,.647,'star'),(.647,.805,'soft'))
    grips=actor(im,t,p,f,.71*a,1.28*light,(
        arm(31,55,36,57,s),arm(53,51,58,45,s)),flick=.36*s)
    if s>.094:
        cord(im,[grips[1],(x,y-8*s)],'Y',.84*s)
        c.grasp(im,grips,(1,))
        pattern=LAMP if light>.42 else LAMP.replace('w','M').replace('+','u').replace('o','j')
        art(im,pattern,x,y,s*1.12,spin=8*a)
        if light>.25:glint(im,x,y-1,1.18*light,'+')
    for j in range(9):
        u=(t*1.68+j*.112)%1
        q=H(u,0,.18,.8,1)*light
        phi=TAU*(j*.248+u*.38)
        X=M(x,40+31*C(phi),u)
        Y=M(y-5,7+18*(j%3),u)+3.5*S(11*u+j)
        q*=clear_smile(X,Y)*E(math.hypot(X-grips[1][0],Y-grips[1][1]),3.1,7.5)
        if q>.12:
            disk(im,X,Y,2.32*q,'Y');disk(im,X,Y,1.71*q,'+')
            glint(im,X,Y,.79*q,'@')


MUG=(
    '..##############.......',
    '.#nnnnnnnnnnnnnn#......',
    '#nn************nn####..',
    '#ntt************n#nnn#.',
    '#ntt************n###n#.',
    '#ntt**@@**@@****n#.#n#.',
    '#nt**@@@@@@@@***n#.#n#.',
    '#nn**@@@@@@@@***n#.#n#.',
    '#nn***@@@@@@****n###n#.',
    '#nn****@@@@*****n#nnn#.',
    '.#n*****@@*****n#####..',
    '.#Rn**********nR#......',
    '..#RRnnnnnnnnRR#.......',
    '...############........')
PUFF='..#####.. .#@@@@@#. #@@@@@@d# #@#@@#@d# #n@@@@nd# .#ddddd#. ..#####..'


def cocoa(im,t,p):
    s=H(t,.053,.196,.822,.968)
    sip=H(t,.518,.628,.705,.808)
    dunk=U(t,.237,.476)
    dx,dy=-1+.68*S(TAU*3*t)+1.05*sip,1.06*sip
    mx,my=lips(t,dx,dy)
    x=M(43.5+dx,mx,sip)
    y=M(60,my+9.5,sip)
    f=face(t,(.11,.247,'blow'),(.247,.451,'wow'),(.451,.526,'happy'),(.526,.745,'blow'),(.745,.883,'soft'))
    # One hand cups the warm bowl, the other grips the handle. The handle,
    # hands and elbows follow the same arc all the way up to the mouth.
    hands=(arm(30,57-3*sip,x-8.7,y+1.4,s),arm(55.6,57-3*sip,x+11.45,y+.1,s))
    grips=actor(im,t,p,f,dx,dy,hands,flick=.52*dunk)
    if s<.048:return
    for j in (-1,1):
        for k in range(3):
            u=(t*3.1+k/3+j*.21)%1
            a=H(u,0,.24,.63,1)*s*(1-E(sip,.04,.56))*(1-.65*dunk)
            if a>.09:
                X=x+6*j+1.29*S(10*u)
                Y=y-7-u*9
                disk(im,X,Y,1.38*a,'d');disk(im,X+.5,Y-.5,.95*a,'@')
    art(im,MUG,x+2.5*s,y,s)
    disk(im,x,y-6*s,9*s,'#',2.35*s)
    disk(im,x,y-6*s,7.75*s,'n',1.7*s)
    disk(im,x,y-5.7*s,6.85*s,'e',1.22*s)
    disk(im,x+3*s,y-5.56*s,1.96*s,'f',.52*s)
    puff=H(t,.18,.233,.478,.552)
    # Keep the flying marshmallow clear of the smile during its hop.
    art(im,PUFF,x-1-6.7*dunk,y-6.6-7.2*dunk,puff,spin=12*S(TAU*3*t))
    c.grasp(im,grips)
    foam=H(t,.717,.767,.815,.873)
    if foam>.08:
        disk(im,mx+4.2,my+1.45,1.24*foam,'@')
        disk(im,mx+5.87,my+.77,.79*foam,'@')
    heart(im,t,.709,.922,64,40,5,-17,.64)


CAT_HEAD='#............# #h#........#h# #hn########nh# #hhhhw@@whhhh# #hohhw@@whhoh# #hhhhw@@whhhh# #h##h@@@@h##h# #hnn@@rr@@nnh# #@@@#@##@#@@@# .#@@@#@@#@@@#. ..##@@@@@@##.. ....######....'


def kitten(im,t,p):
    s=H(t,.053,.173,.813,.949)
    climb=H(t,.211,.438,.718,.887)
    jump=U(t,.214,.415)+U(t,.738,.864)
    snuggle=H(t,.43,.523,.699,.791)
    purr=S(TAU*5.34*t)
    x=16+11*climb+1.9*snuggle
    y=64-11*climb-4.9*snuggle-7.64*jump
    f=face(t,(.084,.316,'left'),(.316,.463,'wow'),(.463,.616,'soft'),(.616,.736,'wink'),(.736,.873,'happy'))
    actor(im,t,p,f,-1.8*snuggle+.45*purr,.92*snuggle*purr,(
        arm(28,55,22,61-8*climb,s),arm(52,56,43-4*snuggle,61-9*climb,s)),flick=.62*climb)
    if s<.06:return
    # Curl the striped tail behind the two paws, then rub a cheek.
    tail=[(x-2*s,y+7*s),(x-7*s,y+9*s),(x-10*s,y+5*s),(x-10*s+2*purr,y-.3*s)]
    cord(im,tail,'h',2.35*s)
    disk(im,*tail[-1],2*s,K);disk(im,*tail[-1],1.23*s,'w')
    disk(im,x,y+5*s,6.6*s,K,6.24*s)
    disk(im,x,y+5*s,5.57*s,'h',5*s)
    disk(im,x,y+6*s,3.77*s,'w')
    pattern=CAT_HEAD if snuggle<.28 else CAT_HEAD.replace('#hnn@@rr@@nnh#','#n@@n@rr@n@@n#')
    art(im,pattern,x+1.42*purr*snuggle,y-2.4*s+.65*purr,s*1.21,spin=6*purr*snuggle)
    for j in (-1,1):
        disk(im,x+j*3.34*s,y+9.27*s,2.4*s,K)
        disk(im,x+j*3.34*s,y+9.27*s,1.5*s,'@')
    heart(im,t,.449,.723,20,39,-7,-18,.75)
    heart(im,t,.604,.824,28,39,-3,-13,.47)
