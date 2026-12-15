"""Clean, small mouth cels. Coordinates are in the face layer before stance registration."""
from PIL import Image,ImageDraw
from pathlib import Path
from home.acting import expression as home_expression
from home.acting import INK as HOME_INK

def original_smirk():
    # The page's idle line sits on top of the hand-painted card. Both
    # layers contribute pixels at the two corners of the cat's mouth.
    src=Path(__file__).parent/'home/stills/hd/classic.png'
    with Image.open(src) as asset: master=asset.convert('RGBA')
    master.alpha_composite(home_expression("classic","open",master.getpixel((84,57))))
    nib=master.crop((81,67,91,72))
    dark=tuple(bytes.fromhex(HOME_INK[1:]))
    return [(x,y) for y in range(nib.height) for x in range(nib.width)
            if nib.getpixel((x,y))[:3]==dark]
CAT=original_smirk()
# Each row is authored at the native scale. The two wells in the upright
# mouth share a baseline. The intermediate has only a one-pixel step.
LEVEL = ('#...#...#','##.###.##','.###.###.')
INCLINE = ('........#','#...##.##','##.#####.','.###.....')
SOFT = ('#....#....#','##..###..##','.####.####.','..##...##..')
CAT_FACES={'open','left','right','half','soft','closed','low','glee','peek','wink','bashful'}
def cat(im,amount=0,bloom=False,skin='classic',cx=84):
    draw=ImageDraw.Draw(im)
    tone={'elf':'#fcccb6','heartseeker':'#fcccb3','star':'#fcd1bd','crimson':'#fccdbb','firecracker':'#fdccb6'}.get(skin,'#fccdb6')
    draw.rectangle((cx-5,66,cx+6,72),tone)
    if amount>=.71 and not bloom:
        for x,y in CAT:draw.point((cx-3+x,67+y),HOME_INK)
        return
    shift=(1 if amount>=.35 else 0)
    glyph=SOFT if bloom else INCLINE if shift else LEVEL
    for y,row in enumerate(glyph):
        for x,b in enumerate(row):
            if b=='#':
                line=68+y-int(bloom and amount>=.35 and x>5)
                draw.point((cx-len(row)//2+x+shift,line),HOME_INK)
    return


SKIN='#fccdb6'; INK='#301333'
COL={'k':INK,'b':'#872341','p':'#ff7989','r':'#e44a72','l':'#ffb299','w':'#fff7df'}
LIPS={
 'smile':(68,['k.....k','kk...kk','.kkkkk.']),
 'kitten':(68,['k...k...k','kk.kkk.kk','.kkk.kkk.']),
 'happy':(67,['kkkkkkk','kbbbbbk','kkrrrkk','.kpppk.','..kkk..']),
 'laugh':(67,['kkkkkkkk','kbbbbbbk','kbbrrbbk','.krpprk.','.kppppk.','..kkkk..']),
 'pout':(69,['..kkk..','.kkkkk.','kk...kk']),
 'purse':(68,['.kk.','kppk','krrk','.kk.']),
 'round':(67,['.kkk.','kbbbk','kbrrk','kpppk','.kkk.']),
 'sleep':(69,['k...k','.kkk.']),
 'chew':(69,['kk..kk','.kkkk.']),
 'taunt':(68,['k.....k','kkkkkkk','..kppk.','..brrb.','...bb..']),
 'squeeze':(68,['.kk.kk.','kk.k.kk']),
 'wink':(68,['......k','k....kk','.kkkkk.'])
}
def lip(im,kind,cx=84,top=None):
    if kind=='cat':
        cat(im,0,cx=cx)
        return
    y0,art=LIPS[kind]
    x0=cx-len(art[0])//2
    d=ImageDraw.Draw(im)
    for j,row in enumerate(art):
        for i,v in enumerate(row):
            if v in COL:d.point((x0+i,(y0 if top is None else top)+j),COL[v])
def refine(faces,tilted=False):
    original=faces['open'].copy()
    # Repaint the *whole* mouth field, including the tongue of older taunt cels.
    # Restore the jawline from its source instead of eroding the contour.
    for name,im in faces.items():
        d=ImageDraw.Draw(im)
        im.paste(original.crop((79,66,94,78)),(79,66))
        d.rectangle((79,65,93,72),SKIN)
        d.rectangle((80,73,91,75),SKIN)
        if name not in ('open','pout'):
            d.rectangle((92,64,103,64),SKIN)
            d.rectangle((77,68,79,69),SKIN)
            if name not in ('peek',):d.point((106,64),SKIN)
        # Don't expose the old lower eyelid while smiling, looking sideways or blinking.
        if name in ('happy','wink','taunt','laugh','giggle','squeeze','glee','closed','peek','bashful','sleep','low','half','chew','soft','left','right','blow','surprise'):
            d.point((106,64),SKIN)
            d.point((106,63),SKIN)
            d.rectangle((91,64,98,64),SKIN)
            if name not in ('peek','taunt'):
                d.point((105,64),SKIN)
        if name in ('blow','surprise','wink'):
            im.paste(original.crop((60,51,79,69)),(60,51))
        if name in ('blow','surprise','taunt','peek'):
            im.paste(original.crop((87,46,107,65)),(87,46))
        mode={'happy':'happy','glee':'cat','taunt':'taunt','giggle':'happy','blow':'purse',
              'laugh':'laugh','pout':'pout','sleep':'sleep','chew':'chew','surprise':'round',
              'squeeze':'squeeze','wink':'cat','bashful':'cat','peek':'cat','angry':'pout'}.get(name,'cat')
        if tilted and mode=='cat':cat(im,1)
        else:lip(im,mode)
