"""Dress the original seated skeleton with the supplied outfit and Clove plates."""
from contextlib import contextmanager
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
import seated as s
import affection, cards, clove, clovebody, cloveplates, cloveface, elfhands
import sitfun, patclassic, standfun
from arms import disk, stroke, shift, mix
from legwear import Legwear

POSES = ('cross', 'knees', 'side')
INK = '#130b25'
# Braid shadow, body, tie, wrist trim and hem.
COLORS = {
    'elf': ('#ad5421','#ffc254','#e52245','#fff3df','#a60e3b'),
    'heartseeker': ('#c43670','#ff8dc0','#ffd150','#ffd26f','#d21458'),
    'star': ('#8c0b49','#f51553','#ffd260','#f9bf4e','#a82b67'),
    'crimson': ('#5e0d37','#bb1858','#ffd482','#ffd670','#eac092'),
    'firecracker': ('#68121a','#eb152f','#ffc92d','#ffcb29','#b40624'),
    'clove': ('#26203e','#61539a','#e899f3','#f5519a','#9978b7'),
}
PICK = {**sitfun.PICK, **patclassic.PICK, **affection.PICK, **standfun.PICK,
        'bubble':.47,'nap':.49,'kitten':.52,'giggle':.43}
PICK.update({'sit-'+k:v for k,v in list(PICK.items())})


def source_key(key):
    return key[4:] if key.startswith('sit-') and key!='sit-down' else key


@lru_cache(None)
def listing_for_build(skin):
    # Names such as "bubble" already belong to certain standing performances.
    from build import BANK
    import importlib
    existing = {k for mod in BANK[skin][2] if mod not in ('floorpack','souvenirs','extras')
                for k in importlib.import_module(mod).CLIPS}
    specs={**s.CLIPS, **sitfun.CLIPS, **patclassic.CLIPS}
    for key,clip in affection.listing('classic').items():
        if clip[2] in POSES:specs[key]=clip
    if skin=='clove':
        specs.update({k:c for k,c in standfun.CLIPS.items() if k not in existing})
    return {('sit-'+k if k in existing else k):c for k,c in specs.items()}


class Outfit:
    def __init__(self,name):
        self.name=name
        self.hair=COLORS[name][:3]
        self.trim,self.hem=COLORS[name][3:]
        if name=='clove':
            self.art=clove.neutral('stand')
            self.layers={'armL':cloveplates.ARMS[0],'armR':cloveplates.ARMS[1]}
            for j,side in enumerate('LR'):
                self.layers['leg'+side]=cloveplates.take(cloveplates.LEGS & ((cloveplates.x>=80)==j))
            self.faces={f:self.expression(f) for f in set(s.classic_rig().faces)|{'glee'}}
        else:
            self.actor=cards.cast(name)
            self.layers=self.actor.layers
            self.faces=self.actor.faces
            self.art=self.actor.neutral
        self.legwear=Legwear(name,self.layers)

    def expression(self,look,pitch=1,warm=0,smile=False):
        if self.name=='clove':
            mood={'happy':'glee','squeeze':'closed','sleep':'closed','giggle':'glee',
                  'blow':'soft','chew':'half','laugh':'glee','taunt':'half'}.get(look,look)
            mouth='laugh' if smile or look in ('laugh','giggle') else (
                'oh' if look=='surprise' else look if look in ('blow','chew','pout') else 'cat')
            return cloveface.head(round((pitch-1)*13),mood,round(warm*3),mouth,0)
        import classicface
        face=self.faces[look].copy()
        classicface.cat(face,pitch,smile,self.name)
        affection.flush(ImageDraw.Draw(face),round(warm*3))
        raw=np.asarray(face).view('uint32').reshape(-1)
        return Image.fromarray(raw[affection.headmap(round(24*pitch),True)].view('uint8').reshape(88,160,4))

    def lower(self,im,offset,feet):
        # Keep the original footwear in contact with the floor before folding.
        for j,part in enumerate(('legL','legR')):
            if self.name=='clove':
                clovebody.leg(im,j,0,0,(0,0),0,0,0)
            else:s.put(im,self.layers[part],feet[j][0],0)

    def cloth(self,im,shoulder,hip,tuck):
        if self.name=='clove':
            s.put(im,cloveplates.SHORTS,hip[0],104+hip[1])
            s.put(im,cloveplates.COAT,shoulder[0],76+shoulder[1])
        else:
            dress=self.layers['dress']
            s.put(im,dress.crop((0,80,160,102)),shoulder[0],80+shoulder[1])
            # Tuck the skirt behind raised knees so the old hem cannot
            # peek out past the sides of the boots as detached white dots.
            inset=round(6*tuck)
            s.put(im,dress.crop((58+inset,99,104-inset,123)),58+inset+hip[0],99+hip[1])

    def base(self,d,hip,seat,tuck):
        x,y=hip
        if seat>.12:
            bottom=min(151,round(y+128-11*tuck))
            d.rounded_rectangle((round(65+x),round(108+y-8*tuck),round(97+x),bottom),
                                7,self.hem,INK,2)

    def arm(self,im,j,joints,forearm):
        sh,el,palm=joints
        if self.name=='clove':
            if forearm:clovebody.lower(im,j,el,palm)
            else:clovebody.upper(im,j,sh,el)
            return
        d=ImageDraw.Draw(im)
        if not forearm:
            stroke(d,sh,el,5,INK)
            stroke(d,sh,el,3,getattr(self.actor,'skin','#fcccb6'))
            if self.name=='elf':elfhands.shoulder_cap(d,j,sh,el)
            else:disk(d,mix(sh,el,.33),3,self.trim)
        elif self.name=='elf':
            # Match the exposed arm, cuff and mitten of the standing rig.
            stroke(d,el,palm,4,elfhands.INK)
            stroke(d,el,palm,2,elfhands.ROSE)
            stroke(d,shift(el,-.55,-.45),shift(palm,-.55,-.45),2,elfhands.SKIN)
            elfhands.cuff(d,el,palm)
        else:
            tone={'star':'#56386e','heartseeker':'#74244a',
                  'crimson':'#fff1df','firecracker':'#49203b'}[self.name]
            stroke(d,el,palm,5,INK);stroke(d,el,palm,3,tone)
            stroke(d,mix(el,palm,.54),mix(el,palm,.63),3,self.trim)
            disk(d,shift(mix(el,palm,.58),-1,-1),1,'#fff3c4')

    def hand(self,im,j,palm,gripping):
        mode='grip' if gripping else 'rest'
        if self.name=='elf':elfhands.grip(im,j,palm,mode)
        else:clovebody.fingers(im,j,palm,mode)


@lru_cache(None)
def outfit(skin):
    return Outfit(skin)


@contextmanager
def dressed(skin):
    token=s.costume.set(outfit(skin))
    try:yield
    finally:s.costume.reset(token)


def frames_for(skin,key):
    label,n,start,end,kind=listing_for_build(skin)[key]
    k=source_key(key)
    if k in standfun.CLIPS:
        for i in range(n):
            u=i/(n-1)
            yield clove.neutral('stand') if i in (0,n-1) else clove.finish(standfun.draw(k,u,clove.Props(k,u)))
        return
    if k in s.CLIPS:source=s.frames(k)
    elif k in sitfun.CLIPS:source=sitfun.frames(k)
    elif k in patclassic.CLIPS:source=patclassic.frames(k)
    else:source=affection.render(skin,k)
    for i,im in enumerate(source):
        if i==0 and start=='stand':yield outfit(skin).art
        else:yield cards.clean_card(im)
