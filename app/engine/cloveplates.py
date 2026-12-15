"""Extract unscaled 160-square cels from the supplied indexed Clove master.
All coordinates, including the eye line, are in the original image space.
"""
from pathlib import Path
import numpy as np
from PIL import Image
MASTER=Path(__file__).parent/'clove_art'/'clove.png'
with Image.open(MASTER) as art:
    assert art.size==(160,160) and art.mode=='P' and art.info['transparency']==0
    PROMPT=art.text['Prompt']
    PL=np.array(art.getpalette(),dtype=np.uint8).reshape((-1,3))
    INDEX=np.asarray(art)
    ORIGINAL=art.convert('RGBA')
RGBA=np.asarray(ORIGINAL)
y,x=np.indices((160,160))
# Preserve the sweep of the two loose locks behind the shoulders. The
# necklace and hood move with the body. Each sleeve owns its outside seam.
HEAD=(y<76)|((y==76)&((x<69)|(x>=92)))|((y==77)&((x<=67)|(x>=93)))|(((y>=78)&(y<82))&((x<68)|(x>=95)))
lo=np.interp(y,[76,82,85,89,94,99,102,108,109,110,114,116],[56,70,68,68,68,68,68,66,66,65,64,63])
hi=np.interp(y,[76,82,85,90,94,99,102,108,111,116],[109,92,94,94,94,94,94,94,95,96])
ARM=(y>=82)&(y<=116)&((x<np.rint(lo))|(x>=np.rint(hi)))
LEGS=y>=123
CLOTHES=~(HEAD|ARM|LEGS)
def take(mask):
    return Image.fromarray(np.where(mask[:,:,None],RGBA,0).astype('uint8'))
CROWN=take(HEAD).crop((0,0,160,91))
COAT=take(CLOTHES&(y<104)).crop((0,76,160,104))
SHORTS=take(CLOTHES&(y>=104)).crop((0,104,160,123))
ARMS=[take(ARM & ((x>=80)==j)) for j in range(2)]
BOOTS=[take((y>=134)&((x>=80)==j)).crop((center-15,128,center+16,159)) for j,center in enumerate([68,90])]
SOCK=[np.array(take(LEGS & ((x>=80)==j))) for j in range(2)]
