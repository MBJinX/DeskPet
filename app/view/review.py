"""Build an offline, searchable strip of poses and high-change frames."""
from pathlib import Path
from PIL import Image
import json,sys,base64,io
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'engine'))
from build import at
data=json.loads((root/'atlas/index.json').read_text(encoding='utf8'))
priority='stand tilt cheeks beaming ledge card-tilt card-cheeks card-beaming cross-tilt cross-cheeks cross-beaming knees-tilt knees-cheeks knees-beaming side-tilt side-cheeks side-beaming depart approach on-edge card-kick card-wink card-laugh pet-ledge jump-up jump-down parachute wink seat cross knees profile-left profile-right ride shoulder powpow fire fire-left tea parcel hello bells fishhug musicbox snowjar'.split()
def row(s,k,c):
    stat=json.loads((root/'stats'/s/(k+'.json')).read_text(encoding='utf8'))
    n=c['frames'];p=stat['delta_at']
    ts=[min(n-1,round(t*(n-1))) for t in (.105,.231,.378,.519,.659,.798,.91)]+[p-1,p]
    if s=='swaps':ts=[0,11,21,28,37,47,63,31,32]
    im=Image.open(root/'atlas'/c['file']).convert('RGBA')
    strip=Image.new('RGBA',(160*len(ts),160))
    for j,f in enumerate(ts):strip.paste(at(im,f,c['cols']),(160*j,0))
    b=io.BytesIO();strip.save(b,format='PNG',compress_level=6)
    tag=data['skins'][s]['label'] if s!='swaps' else '换装'
    label=c['label'] if s!='swaps' else ' → '.join(data['skins'][v]['label'] for v in k.split('-'))
    pos='正面换装' if s=='swaps' else '常驻姿势' if c['kind']=='pose' else '姿势过渡' if c['kind']=='transition' else '站立' if c['from']=='stand' else data['skins'][s]['clips'][c['from']]['label']
    return [s,k,tag,label,pos,n,[i+1 for i in ts],base64.b64encode(b.getvalue()).decode()]
items=[]
for s in ['clove',*(s for s in data['skins'] if s!='clove'),'swaps']:
    clips=data['skins'][s]['clips'] if s!='swaps' else data['swaps']
    for k in sorted(clips,key=lambda k:priority.index(k) if k in priority else 999):
        items.append(row(s,k,clips[k]))
html=(here/'review.html').read_text(encoding='utf8').replace('@@INDEX@@',json.dumps(items,ensure_ascii=False,separators=(',',':')))
dst=Path(sys.argv[1]) if len(sys.argv)>1 else root/'proof/全动作分镜.html'
dst.parent.mkdir(parents=True,exist_ok=True)
dst.write_text(html)
print(len(items),'storyboards',dst.stat().st_size)
