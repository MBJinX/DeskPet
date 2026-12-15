"""Compose the extra transparent 320×208 WebP plates used by the player."""
from pathlib import Path
import sys,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from skylark import unpack
from build import at,animate
def export(c,out):
    sheet=Image.open(ROOT/'atlas'/c['file']).convert('RGBA')
    frames=[]
    for i in range(c['frames']):
        plate=unpack(c,i);cel=at(sheet,i,c['cols'])
        plate.paste(cel,(80,24),cel);frames.append(plate)
    out.parent.mkdir(exist_ok=True,parents=True)
    animate(frames,out)
    return out
if __name__=='__main__':
    meta=json.loads((ROOT/'atlas/index.json').read_text(encoding='utf8'))
    for s,info in meta['skins'].items():
        for k,c in info['clips'].items():
            if 'light' in c: print(export(c,ROOT/'wide'/s/(k+'.webp')))
