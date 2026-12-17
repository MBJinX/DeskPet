"""Build a file:// player. Keep preview-data beside the (renameable) page.

Each local script contains one motion, its transparent download, and any
variable-duration patches. Data URLs keep the canvas origin-clean locally.
"""
import base64, io, json, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'engine'))
from wide import export
from exposures import export_set
from build import at
import standing


def js(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')


def pic(data):
    if isinstance(data,Path):
        typ=data.suffix[1:];raw=data.read_bytes()
    else:
        typ='png';buf=io.BytesIO();data.save(buf,format='png');raw=buf.getvalue()
    return f'data:image/{typ};base64,'+base64.b64encode(raw).decode()


def visits():
    room=ROOT/'visits'
    rules=json.loads((room/'visits.json').read_text('utf8'))
    icons={key:pic(room/(key+'.png')) for key in rules['icons']}
    return ((HERE/'visits.js').read_text('utf8')+'\n'+(HERE/'visits-ui.js').read_text('utf8')) \
        .replace('@@VISIT_SCENES@@',js(rules['scenes'])).replace('@@VISIT_ICONS@@',js(icons))


def quiet(data):
    room=ROOT/'glances'
    atlases={f'{look}-{pose}':pic(room/f'{look}-{pose}.png')
             for look,skin in data['skins'].items()
             for pose,c in skin['clips'].items() if c['kind']=='pose'}
    script=(HERE/'quiet.js').read_text('utf8')+'\n'+(HERE/'quiet-ui.js').read_text('utf8')
    return script.replace('@@GLANCES@@',js(atlases))


def wishes(data):
    from showtime import shark_pose,carousel_pose
    points={}
    for key,pose,xy in [('shoulder',shark_pose,(34,2)),('powpow',carousel_pose,(36,-3))]:
        clip=data['skins'].get('classic',{}).get('clips',{}).get(key)
        if clip:
            points[key]=[list(map(round,pose(i)[0].at(*xy))) for i in range(clip['frames'])]
    return (HERE/'wishes.js').read_text('utf8').replace('@@PROP_POINTS@@',js(points))


def write_clip(directory,slot,clip,packed):
    # Keep a boolean marker in the index. The long RGB run tables are only
    # needed while playing the associated exposure sheet.
    if 'light' in clip:
        packed.update(light=clip['light'],colors=clip.pop('colors'))
        clip['light']=[]
    dest=directory/(slot+'.js')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text('putMotion('+js(slot)+','+js(packed)+');\n',encoding='utf-8')


def library(data,directory,reuse_wide=False):
    import numpy as np
    images={}
    for skin,v in data['skins'].items():
        for k,m in v['clips'].items():
            slot=skin+'/'+k
            item=images[slot]={}
            source=ROOT/'atlas'/m['file']
            packed={'atlas':pic(source)}
            if m['kind']=='pose':
                with Image.open(source) as im:
                    def pixels(i):
                        return np.asarray(at(im,i,m['cols'])).view(np.uint32)
                    home=pixels(0)
                    m['restDelta']=[int(np.count_nonzero(pixels(i)!=home)) for i in range(m['frames'])]
            if m['kind']!='transition':
                packed['webp']=pic(ROOT/'webp'/skin/(k+'.webp'))
                if 'light' in m:
                    wide=Path(skin)/(k+'.webp')
                    cached=ROOT/'wide'/wide
                    if not reuse_wide or not cached.exists():
                        cached=export(m,directory.parent/'wide'/wide)
                    packed['wide']=pic(cached)
                with Image.open(ROOT/'keys'/m['file']) as im:
                    key=im.convert('RGBA')
                item['thumb']=pic(key)
                if 'linger' in m:
                    packed['patches']=export_set(source,m)
                if m['group']=='小心情' and m['from']==v['home']:
                    box=(26,0,134,108) if skin!='chunky' else (8,0,144,136)
                    item['moodPic']=pic(key.crop(box))
                if v['home']==k:
                    box=(30,1,130,101) if skin!='chunky' else (12,0,148,136)
                    item['face']=pic(key.crop(box))
            if k==v['home']:
                item.update(packed)
            else:
                item['pack']=slot
                write_clip(directory,slot,m,packed)
        print(skin,len(v['clips']),'clips',flush=True)
    for pair,c in data['swaps'].items():
        slot='swaps/'+pair
        images[slot]={'pack':slot}
        packed={'atlas':pic(ROOT/'atlas'/c['file']),'webp':pic(ROOT/'webp'/'swaps'/(pair+'.webp'))}
        write_clip(directory,slot,c,packed)
    return images


def page(data,images,destination):
    icon=Image.new('RGBA',(27,24))
    standing.bean(ImageDraw.Draw(icon),13,12,1.91)
    star=Image.new('RGBA',(17,17));d=ImageDraw.Draw(star)
    d.polygon([(7,0),(9,0),(11,5),(16,7),(16,9),(11,11),(9,16),(7,16),(5,11),(0,9),(0,7),(5,5)],'#30214f')
    d.polygon([(8,2),(10,6),(14,8),(10,10),(8,14),(6,10),(2,8),(6,6)],'#ffd737')
    d.rectangle((7,7,9,9),'#ffffb5')
    shadow=Image.new('RGBA',(80,8));d=ImageDraw.Draw(shadow)
    d.ellipse((0,0,79,7),'#c48191')
    template=(HERE/'player.html').read_text('utf8')
    sounds=[base64.b64encode((HERE/'sfx'/('swirl%d.wav'%i)).read_bytes()).decode() for i in range(3)]
    for k,sub in [('LINGER',(HERE/'linger.js').read_text('utf8')),('DAILY',(HERE/'daily.js').read_text('utf8')),('FLIGHT',(HERE/'flight.js').read_text('utf8')),('WISHES',wishes(data)),('CHIMES',js(sounds)),('VISITS',visits()),('QUIET',quiet(data)),('VISIT_CSS',(HERE/'visits.css').read_text('utf8')),('HEART',pic(icon)),('STAR',pic(star)),('SHADOW',pic(shadow)),('NIGHT',pic(HERE/'night.png')),('DAY',pic(HERE/'day.png')),('DATA',js(data)),('ASSETS',js(images))]:
        template=template.replace('@@'+k+'@@',sub)
    destination.write_text(template,'utf8')
    print(destination,destination.stat().st_size,'bytes,',sum('pack' in r for r in images.values()),'motion packs')


def generate(destination):
    data=json.loads((ROOT/'atlas/index.json').read_text('utf8'))
    images=library(data,destination.parent/'preview-data')
    page(data,images,destination)


if __name__=='__main__':
    generate(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'preview.html')
