"""Registration of the four hand-pixelled costumes. Positions in 160×160 stage coordinates."""
from functools import lru_cache
from pathlib import Path
from math import hypot
import numpy as np
from PIL import Image,ImageDraw,ImageColor
import elf,standing as st,standfun,affection,stunts,cards,arms
from home.acting import EYES
from arms import shift,mix,disk,stroke
from collection import MOUNT
import showtime,signature
K='#13021b'; G='#ffc936'; IV='#fff5df'
# hair, catchlight, bodice, skirt, tights, tights shadow, hardware
DYES={
 'heartseeker':('#ff7ab1','#ffe2ed','#702457','#c80c58','#79234e','#491532','#ffcb33'),
 'star':('#e10e48','#ff5574','#562955','#d6083a','#572c6c','#391939','#ffb926'),
 'crimson':('#930238','#ff67bc','#311c3d','#fff2db','#fff2dc','#e8b765','#e9ba54'),
 'firecracker':('#d4001e','#ff423d','#cf0713','#b30516','#bb0018','#770118','#ffbf24')}
def rgb(s):return ImageColor.getrgb(s)
class Look(elf.Elf):
    def __init__(self,s):
        self.wardrobe=s
        self.hair,self.shine,top,hem,_,_,self.gold=DYES[s]
        self.art=a=Image.open(Path(__file__).parent/'base/standing'/f'{s}.png').convert('RGBA')
        self.skin=a.getpixel((82,55))
        self.shoulders=[(72,85),(92,85)];self.elbows=[(67,97),(97,97)];self.palms=[(63,112),(101,112)]
        self.layers={k:st.blank() for k in ('head','plaitL','plaitR','armL','armR','chest','legL','legR')}
        # The spiral ends of the hair are separate from the toes. Grow a
        # seam under each lowered arm so that the hem is continuous on a reach.
        for y in range(160):
            lo,hi=next((l,r) for yy,l,r in [(83,68,95),(86,66,97),(90,65,98),(94,63,100),(99,61,101),(103,59,102),(115,56,105),(160,60,102)] if y<=yy)
            if y==80:lo=71
            if y==81:lo=70
            for x in range(160):
                c=a.getpixel((x,y))
                if not c[3]:continue
                if y<80:key='head'
                elif x<lo:key='plaitL'
                elif x>=hi:key='plaitR'
                elif y>=123:key='legL' if x<80 else 'legR'
                elif y<116 and x<(74 if y<85 else 73 if y<94 else 72 if y<101 else 70-(y-101)//3):key='armL'
                elif y<116 and x>=(90 if y<85 else 91 if y<94 else 92 if y<101 else 93+(y-101)//3):key='armR'
                elif y==116 and (x<64 or x>98):continue
                else:key='chest'
                self.layers[key].putpixel((x,y),c)
        torso=st.blank();d=ImageDraw.Draw(torso)
        wide={'heartseeker':17,'star':14,'crimson':15,'firecracker':16}[s]
        base=115 if s=='star' else 119
        d.polygon([(74,81),(90,81),(93,90),(92,98),(82+wide,base-2),(80+wide,base),(81-wide,base),(81-wide,base-2),(71,99),(70,90)],K)
        d.polygon([(75,82),(89,82),(91,89),(73,89)],self.skin)
        d.polygon([(74,90),(90,90),(90,99),(81+wide-2,base-2),(83-wide,base-2),(73,99)],top)
        d.polygon([(72,104),(91,104),(81+wide-2,base-2),(83-wide,base-2)],hem)
        if s!='crimson':d.line((82-wide,base-2,80+wide,base-2),self.gold if s!='heartseeker' else IV,2)
        st.put(torso,self.layers['chest']);self.layers['dress']=torso
        # Remove ink from a resting hand which straddled the source
        # matte. Assign each moving plate just its connected components.
        for part in ('dress','plaitL','plaitR'):
            page=self.layers[part]
            left=set(zip(*np.nonzero(np.asarray(page)[:,:,3])))
            while left:
                islands=[left.pop()]
                for y,x in islands:
                    for v in range(y-1,y+2):
                        for u in range(x-1,x+2):
                            if (v,u) in left:
                                left.remove((v,u));islands.append((v,u))
                if len(islands)<12:
                    for y,x in islands:page.putpixel((int(x),int(y)),(0,0,0,0))
        if s in ('crimson','firecracker'):torso.putpixel((96,113),(*rgb(K),255))
        self.rows={k:np.array(v) for k,v in self.layers.items()}
        # A face is a moving set of registered eyelids, gazes and mouth cels.
        # Import only the contact areas; keep the original tiara and hairline.
        self.faces={}
        for name,ref in st.rig().faces.items():
            h=self.layers['head'].copy()
            for j,(l,y1,r,y2) in enumerate([(62,51,80,69),(87,48,105,65),(78,65,94,76)]):
                eye=('#204389','#229dea') if s=='crimson' and j==0 else EYES[s]
                color={(139,1,53):rgb(eye[0]),(251,5,106):rgb(eye[1]),(135,9,71):rgb(eye[0]),(241,25,116):rgb(eye[1]),(252,205,182):self.skin[:3]}
                for x in range(l,r):
                    for y in range(y1,y2):
                        p=ref.getpixel((x,y))
                        if p[3] and p[:3] not in [(0,109,252),(1,45,123),(0,250,253)]:
                            h.putpixel((x,y),(*color.get(p[:3],p[:3]),255))
            self.faces[name]=h
        self.neutral=self.assemble(0,0,0,0,0,[(0,0)]*2,[(0,0)]*2,'open',0,0,0,[0,0])[0]
    def render(self,k,t):
        u=t*48/(st.CLIPS[k][1]-1)
        if u<=0 or u>=.99999999:return self.neutral.copy()
        return self.perform(k,u,lambda:st.Rig.render(self,k,t))
    def perform(self,k,u,draw):
        token=elf._scene.set({'key':k,'t':u})
        try:return draw()
        finally:elf._scene.reset(token)
    def stocking(self,im,j,a,c,b):
        d=ImageDraw.Draw(im);s=self.wardrobe
        r=6 if s=='star' else 8
        for p,q in ((a,c),(c,b)):stroke(d,p,q,r,K)
        for p,q in ((a,c),(c,b)):stroke(d,p,q,r-2,DYES[s][4])
        stroke(d,shift(c,-3),shift(b,-3),1,DYES[s][5])
        if s=='crimson':
            stroke(d,shift(c,-4),shift(c,4),1,G)
            disk(d,shift(c,0,2),2,self.gold)
        if s=='heartseeker':
            for sign in (-1,1):d.line([tuple(map(round,shift(c,sign*4))),tuple(map(round,shift(b,-sign*4)))],DYES[s][5],2)
    def sleeve(self,im,j,sh,el,h,kind='rest'):
        d=ImageDraw.Draw(im);s=self.wardrobe;skin=self.skin
        def at(a,b,t,v=0):
            x,y=b[0]-a[0],b[1]-a[1];m=max(.2,hypot(x,y))
            return shift(mix(a,b,t),-y*v/m,x*v/m)
        def stripe(a,b,t,v,c,w=2):
            d.line([tuple(map(round,at(a,b,t,k))) for k in (-v,v)],c,w)
        def f(t,v=0):return at(el,h,t,v)
        def u(t,v=0):return at(sh,el,t,v)
        for a,b in ((sh,el),(el,h)):stroke(d,a,b,5,K)
        for a,b in ((sh,el),(el,h)):stroke(d,a,b,3,skin)
        if s=='firecracker':
            if j==0:
                d.line([tuple(map(round,p)) for p in [u(.18,-1),u(.35,2),u(.56,1),u(.48,-2),u(.66,-1),u(.79,1)]],'#7cc309',2)
                disk(d,u(.16,1),1,'#94dc1c')
            stroke(d,f(.36),f(.68),4,'#24162b')
            stripe(el,h,.37,4,G,2);stripe(el,h,.62,3,'#412b53',1)
        elif s=='heartseeker':
            stroke(d,u(.51),f(.64),4,K);stroke(d,u(.54),f(.57),3,'#6c2154')
            stripe(sh,el,.4,3,self.gold);stripe(sh,el,.52,3,IV)
            stripe(el,h,.56,4,G);disk(d,f(.57),2,'#e20a42');disk(d,f(.54,1),1,'#ff6fa2')
        elif s=='star':
            stroke(d,u(.5),u(.84),4,K);stroke(d,u(.56),u(.81),3,'#582862')
            stripe(sh,el,.48,4,self.gold);stripe(sh,el,.54,3,'#fff7c4',1)
            stroke(d,f(.28),f(.62),4,K);stroke(d,f(.32),f(.62),3,'#572d71')
            stripe(el,h,.34,4,'#ffbc45',2);disk(d,f(.37),1,IV)
        else:
            stroke(d,u(.51),f(.73),4,'#39223e');stroke(d,u(.78),f(.65),3,'#f5ddc7')
            stripe(sh,el,.56,4,self.gold,2);disk(d,u(.62),1,'#5d3659')
            stroke(d,f(.08,1),f(.57,1),1,IV);stripe(el,h,.67,4,self.gold,2)
        disk(d,h,5,K);disk(d,h,3,'#f48d7b');disk(d,shift(h,0,-1),3,skin)
        disk(d,shift(h,1 if not j else -1,-1),2,skin)
        d.point(tuple(map(round,shift(h,-1,-3))),IV)
@lru_cache(None)
def rig(s):return Look(s)
def frame(s,k,i):
    m=rig(s)
    if k in st.CLIPS:return m.render(k,i/48)
    u=i/(standfun.CLIPS[k][1]-1)
    return m.perform(k,u,lambda:standfun.draw(k,u,m))
def library(s):
    import signature
    spec=signature.listing(s)
    clips={**elf.CLIPS,**cards.listing(s),**stunts.listing(s),**showtime.CLIPS,**affection.listing(s),**spec}
    clips['ride']=(MOUNT[s],*clips['ride'][1:])
    def frames(k):
        if k in spec:return signature.frames(s,k)
        if k in elf.CLIPS:return (cards.clean_card(cards.fit(frame(s,k,i))) for i in range(clips[k][1]))
        if k in showtime.CLIPS:
            n=clips[k][1];m=rig(s);fn=getattr(showtime,k)
            return (m.neutral if i in (0,n-1) else cards.clean_card(cards.fit(fn(i,s))) for i in range(n))
        if k in cards.DUR:return cards.frames_for(s,k)
        if k in stunts.PICK:return (cards.clean_card(im) for im in stunts.frames_for(s,k))
        return affection.render(s,k)
    return clips,frames,spec
PICK={**signature.PICK,**elf.PICK,**cards.PICK,**stunts.PICK,**showtime.PICK,**affection.PICK}
PATHS={**cards.PATHS,**stunts.PATHS}
