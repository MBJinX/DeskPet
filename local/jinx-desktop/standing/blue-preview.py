import json,sys,zipfile,io,subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,'tools/jinx-sprite')
from peek import frame
root=Path('local/jinx-desktop')
path=root/'Classic'
meta=json.loads((root/'build/stand.json').read_text())
source=Image.open(root/'build/stand.png')
def seq(name):
    spec=meta['clips'][name]
    for i in range(spec['start'],spec['start']+spec['frames']):
        x=i%24*160
        y=i//24*160
        yield source.crop((x,y,x+160,y+160)).convert('RGBA')
anims={name:list(seq(name)) for name in meta['clips']}
def as_webp(items):
    buf=io.BytesIO()
    timing=[round((i+1)*1000/24)-round(i*1000/24) for i in range(len(items))]
    items[0].save(buf,format='WEBP',save_all=True,append_images=items[1:],duration=timing,lossless=True,method=4,background=(0,0,0,0),loop=0)
    return buf.getvalue()
with zipfile.ZipFile(path/'Classic-Motions.zip','w') as z:
    for k,v in anims.items():z.writestr(k+'.webp',as_webp(v))
    z.writestr('stand-up.webp',as_webp(list(reversed(anims['sit-down']))))

# YourPet's cell size, animation length and per-frame timing limits.
pet={'version':1,'name':'Jinx Classic','atlas':'spritesheet.png','cellWidth':160,'cellHeight':160,'animations':[],
     'idle':[{'animation':'stand','minMs':12000,'maxMs':22000},{'animation':'sit','minMs':5000,'maxMs':9000}],
     'walk':{'left':'walk-left','right':'walk-right'},'jump':'joy'}
cells=[]
def add(id,name,clip):
    n=len(clip)
    k=min(64,n)
    frames=[]
    for i in range(k):
        idx=round(i*n/k)
        nextidx=round((i+1)*n/k)
        f=len(cells)
        cells.append(clip[idx])
        frames.append({'col':f%25,'row':f//25,'ms':round(nextidx*1000/24)-round(idx*1000/24)})
    pet['animations'].append({'id':id,'label':name,'frames':frames})
for name,label in zip(anims,['站立','小生气','挥手','往左走','往右走','东张西望','伸懒腰','欢跳','坐下','拎起来']):
    add('transition:stand:sit' if name=='sit-down' else name,label,anims[name])
add('sit','坐姿',[frame('d','open',i) for i in range(48)])
add('wink','比耶',[frame('d','wink',i) for i in range(50)])
add('hearts','爱心派对',[frame('d','fire',i) for i in range(76)])
atlas=Image.new('RGBA',(4000,160*((len(cells)+24)//25)))
for i,cell in enumerate(cells):
    assert cell.getchannel('A').getextrema()==(0,255)
    atlas.paste(cell,(160*(i%25),160*(i//25)))
assert max(atlas.size)<=4096
buf=io.BytesIO();atlas.save(buf,format='PNG')
with zipfile.ZipFile(path/'Jinx-Classic.pet','w',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('spritesheet.png',buf.getvalue())
    z.writestr('pet.json',json.dumps(pet,ensure_ascii=False,separators=(',',':')).encode('utf8'))
print(len(cells),atlas.size)
title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',22)
num=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',17)
def page(i,still=False):
    art=Image.new('RGB',(960,402),'#fcfaf7')
    d=ImageDraw.Draw(art)
    for j,(id,name,accent) in enumerate([('stand','站立待机','#0773db'),('pout','小生气','#cb1c61'),('hello','挥挥手','#7654c9')]):
        x=160+j*320
        if j:d.line((j*320,25,j*320,374),'#e8e2e4',1)
        f=[0,23,18][j] if still else [i%144, min(75,(i+19)%144),min(55,(i+14)%72)][j]
        if not still and j==1 and f==75:
            id='stand';f=round(((i+19)%144-75)*143/68)
        im=anims[id][f].resize((320,320),0)
        d.line((x-87,329,x+87,329),'#e2dce6',2)
        d.line((x-20,329,x+20,329),accent,2)
        art.paste(im,(x-160,23),im)
        d.text((x-53,364),'0'+str(j+1),font=num,fill=accent,anchor='mm')
        d.text((x+16,364),name,font=title,fill='#261a40',anchor='mm')
    return art
page(0,True).save(path/'Classic.png')
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x402','-r','24','-i','-','-filter_complex','split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none','-loop','0',str(path/'Classic.gif')]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(144):
    p.stdin.write(page(i).tobytes())
p.stdin.close();assert p.wait()==0
