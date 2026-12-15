"""Ambitious Elf. Use the original standing pixel master and articulated mittens."""
from pathlib import Path
from math import tau
from contextvars import ContextVar
from functools import lru_cache
from PIL import Image, ImageDraw
import numpy as np
import standing as st, balance, standfun
from standing import blank,put,rgba
from arms import shift,stroke
from elfhands import mitten,grip
from elfpose import solve
K='#13021b'; RED='#dc0c41'; R='#94042e'; ICE='#fcf4fa'; PALE='#dbc9e5'; Y='#fcc52b'; SK='#fcccb6'
CLIPS={**st.CLIPS,**standfun.CLIPS}
PICK={**standfun.PICK,'heart':.56,'hello':.33,'dance':.56,'pet':.32,'wink':.44,'pout':.34,'joy':.32,'braid':.5,'snack':.24,'butterfly':.456,'peek-around':.335,'walk-left':.21,'walk-right':.29,'lift':.3,'shy':.58}

_scene=ContextVar('elf_scene',default=None)


def perform(key,u,draw):
    # Keep the contact coordinates local to this render. An action can be
    # rendered out of sequence without borrowing a hand from another cel.
    scene={'key':key,'t':u}
    token=_scene.set(scene)
    try:
        im=draw()
    finally:
        _scene.reset(token)
    if 'points' not in scene:return im
    p=scene['points']
    if key in ('hello','wink','shy'):
        # The shared classic action draws exposed fingers. Restore the
        # holiday glove underneath, retaining all independent sparkles.
        for j,(x,y) in enumerate(p):
            if (key=='hello' and j==0) or (key=='wink' and j==1):continue
            region=x-10,y-14,x+10,y+7
            im.paste(scene['before'].crop(region),region[:2])
    elif key=='basket':
        x,y=p[1]
        if st.span(u,.158,.253,.708,.802)>.17:
            region=x-6,y-10,x+7,y+6
            im.paste(scene['before'].crop(region),region[:2])
            grip(im,1,(x,y),'point')
    elif key=='tea':
        if st.span(u,.082,.158,.842,.918)>.45 and st.span(u,.05,.168,.832,.95)>.56:
            for j,xy in enumerate(p):grip(im,j,xy)
    elif key=='snack':
        if .099<u<.84:grip(im,1,p[1])
    elif key=='heart':
        if .216<u<.422:
            for j,pt in enumerate(p):grip(im,j,pt)
    elif key in ('solo','fan','dandelion','cotton','ribbon','party','pancake','balloon','bloom'):
        if st.span(u,.036,.145,.794,.935)>.28:
            lift=0
            if key=='party':lift=round(4.5*st.pulse(u,.24,.27))
            elif key=='balloon':lift=round(5*st.span(u,.245,.403,.639,.776))
            grip(im,1,shift(p[1],0,-lift))
    return im


class Elf(st.Rig):
    crown=2
    sleeve=staticmethod(mitten)
    def __init__(self):
        art=Image.open(Path(__file__).parent/'base/standing/elf.png').convert('RGBA')
        self.art=art
        self.layers={k:blank() for k in ['head','plaitL','plaitR','legL','legR','chest','armL','armR']}
        for y in range(160):
            for x in range(160):
                c=art.getpixel((x,y))
                if not c[3]:continue
                if y<80:key='head'
                elif x<(69 if y<=83 else 66 if y<=88 else 63 if y<=93 else 61 if y<=98 else 57 if y<=120 else 60):key='plaitL'
                elif x>=(94 if y<=83 else 97 if y<=87 else 101 if y<=92 else 103 if y<=101 else 106 if y<=120 else 102):key='plaitR'
                elif y>=123:key='legL' if x<80 else 'legR'
                elif y<115 and x<(74 if y<86 else 72 if y<92 else 73 if y<97 else 72 if y<103 else 70-(y-103)//2):key='armL'
                elif y<115 and x>=(90 if y<86 else 92 if y<92 else 91 if y<101 else 92 if y<103 else 93+(y-103)//2):key='armR'
                elif y==115 and (x<64 or x>98):continue
                elif y==116 and (x<61 or x>100):continue
                else:key='chest'
                self.layers[key].putpixel((x,y),c)
        self.shoulders=[(72,85),(92,85)]
        self.elbows=[(67,97),(97,97)]
        self.palms=[(63,112),(101,112)]
        # Complete the sides of the original dress under the hands once.
        # This layer stays put when a wrist swings away from the hem.
        torso=blank();d=ImageDraw.Draw(torso)
        d.polygon([(73,81),(90,81),(93,90),(92,98),(102,115),(96,119),(66,119),(61,115),(71,98),(70,90)],K)
        d.polygon([(74,82),(89,82),(91,89),(72,89)],SK)
        d.polygon([(74,91),(90,91),(90,99),(99,115),(64,115),(73,98)],R)
        d.polygon([(72,103),(94,103),(98,113),(64,113)],RED)
        for x in (66,96):d.rectangle((x-2,111,x+2,115),R)
        d.line((63,116,99,116),ICE,3)
        put(torso,self.layers['chest'])
        self.layers['dress']=torso
        self.rows={k:np.array(v) for k,v in self.layers.items()}
        self.faces={}
        master=st.rig()
        # Match blinking, gaze and smile keys; never replace the bow, bangs or ears.
        for name,h in master.faces.items():
            im=self.layers['head'].copy()
            for y in range(45,76):
                for x in range(60,107):
                    if not ((62<=x<=79 and 51<=y<=68) or (87<=x<=105 and 48<=y<=64) or (78<=x<=93 and 65<=y<=75)):continue
                    rgb=h.getpixel((x,y))
                    if rgb[3] and rgb[:3] not in [(0,109,252),(1,45,123),(0,250,253)]:
                        if im.getpixel((x,y))[:3] in [(253,193,85),(132,66,21),(155,85,28),(211,138,37)]:continue
                        im.putpixel((x,y),(252,204,182,255) if rgb[:3]==(252,205,182) else rgb)
            self.faces[name]=im
        put(self.art,self.faces['open'])
        self.neutral=self.assemble(0,0,0,0,0,[(0,0)]*2,[(0,0)]*2,'open',0,0,0,[0,0])[0]

    def render(self,key,t):
        u=t*48/(st.CLIPS[key][1]-1)
        if u<=0 or u>=.99999999:return self.neutral.copy()
        return perform(key,u,lambda:st.Rig.render(self,key,t))

    def assemble(self,dx,dy,hx,hy,ch,feet,hands,face,phase,amp,spread,pull,arm_path=None):
        dx,dy,hx,hy,ch=map(round,(dx,dy,hx,hy,ch))
        im=blank()
        for j in range(2):
            self.braid(im,j,dx,dy,phase,amp,spread,pull[j])
        for j,(fx,fy) in enumerate(feet):
            leg=self.rows['leg'+'LR'[j]]
            fx,fy=round(fx),round(fy)
            v=np.arange(121+hy,153+fy)
            r=np.clip((v-121-hy)/max(1,12+fy-hy),0,1)
            sy=np.where(r<1,np.rint(123+10*r),v-fy).astype(int)
            off=np.rint(hx*(1-r)+fx*r+(j*2-1)*max(0,-fy)*r*(1-r)).astype(int)
            put(im,rgba(leg[sy[:,None],(np.arange(160)[None,:]-off[:,None])%160]),0,v[0])
        if dx!=hx or dy!=ch:
            stroke(ImageDraw.Draw(im),(81+hx,82+ch),(81+dx,77+dy),4,K)
        body=self.rows['dress']
        put(im,rgba(body[np.rint(np.linspace(80,122,43+hy-ch)).astype(int)]),hx,80+ch)
        put(im,self.faces[face],dx,dy)
        im=balance.align(im,dx,dy)
        scene=_scene.get()
        key,t=(scene['key'],scene['t']) if scene else ('',0)
        palms=[]
        for j in range(2):
            shoulder=shift(self.shoulders[j],hx,ch)
            el,end,kind=solve(self,j,key,t,shoulder,hx,ch,(dx,dy),hands[j],arm_path)
            sh,el,end=[balance.palm(pt,dx) for pt in (shoulder,el,end)]
            pt=tuple(map(round,end))
            self.sleeve(im,j,sh,el,pt,kind)
            palms.append(pt)
        if scene is not None:
            scene['points']=palms
            if key in ('hello','wink','shy','basket'):scene['before']=im.copy()
        return im,palms


@lru_cache(None)
def rig():return Elf()


def frame(k,i):
    if k in st.CLIPS:return rig().render(k,i/48)
    u=i/(CLIPS[k][1]-1)
    if i in (0,CLIPS[k][1]-1):return rig().neutral.copy()
    doll=rig()
    return perform(k,u,lambda:standfun.draw(k,u,doll))


def frames(k):
    for i in range(CLIPS[k][1]):yield frame(k,i)
