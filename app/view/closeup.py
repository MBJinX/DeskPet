"""A single-file comparison player for the indexed source and motion plates."""
from pathlib import Path
from PIL import Image
import numpy as np
import json,base64,html,shutil
from preview import ROOT,clip,cel
HERE=ROOT/'view'
OUT=ROOT/'proof'
OUT.mkdir(exist_ok=True)
def enc(path):return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
src=ROOT/'engine/clove_art/clove.png'
before=HERE/'clove21.png'
with Image.open(src) as im:
    ref=np.asarray(im.convert('RGBA'))
    prompt=im.text['Prompt']
def delta(img):return int(np.any(np.asarray(img.convert('RGBA'))!=ref,axis=2).sum())
assert delta(cel('clove','stand',0))==0
former=delta(Image.open(before))
motions={}
for k,title in [('stand','眨眼'),('tilt','歪头'),('cheeks','托腮'),('beaming','捧脸笑'),('hello','招手'),('wink','比耶'),('butterfly','指尖停蝶'),('snack','马卡龙'),('shades','戴墨镜'),('tea','喝奶茶'),('wings','蝶翼'),('card-beaming','坐着笑')]:
    c=clip('clove',k)
    motions[k]=dict(label=title,src=enc(ROOT/'atlas'/c['file']),cols=c['cols'],n=c['frames'])
page=(HERE/'closeup.html').read_text(encoding='utf8')
for tag,value in {'ORIGIN':enc(src),'FORMER':enc(before),'COUNT':f'{former:,}','PROMPT':html.escape(prompt),'ACTIONS':json.dumps(motions,ensure_ascii=False,separators=(',',':'))}.items():
    page=page.replace('@@'+tag+'@@',value)
(OUT/'Clove原画对照.html').write_text(page)
shutil.copyfile(src,OUT/'Clove原图.png')
(OUT/'Clove原图提示词.txt').write_text(prompt,encoding='utf8')
