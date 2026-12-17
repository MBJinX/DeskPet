"""Rebuild the transparent desktop animation library. Python 3.9+, Pillow and NumPy."""
import argparse, collections, importlib, json, math, sys, hashlib, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, features
import release
HERE=Path(__file__).resolve().parent
FPS,SIZE=48,160
BANK={'classic':('蓝发原版','stand',['standing','standfun','seated','sitfun','patclassic','move_classic','cards_classic','stunts_classic','showtime','tender_classic']),'chunky':('大头方块','seat',['chunky','bigfun','patbig','surprises','tender_chunky']),'elf':('圣诞精灵','stand',['elf','cards_elf','stunts_elf','festive','tender_elf'])}
from collection import NEW
for s,label in NEW.items():BANK[s]=(label,'stand',['look_'+s])
BANK['clove']=('Clove','stand',['clove'])
for skin in ('elf',*NEW,'clove'):
    BANK[skin][2].append('floorpack')
BANK['chunky'][2].append('pocket')
for skin in ('clove','chunky','elf'):
    BANK[skin][2].append('extras')
for _,_,modules in BANK.values():
    modules.append('souvenirs')
PICK={'elf':{},'swaps':{},'classic':{'stand':0,'pet':.32,'pout':.322,'braid':.456,'hello':.3,'wink':.45,'shy':.574,'heart':.576,
       'joy':.265,'butterfly':.458,'snack':.241,'dance':.572,'stretch':.442,'peek-around':.22,'lift':.3,
       'walk-left':.16,'walk-right':.326,'bubble':.535,'nap':.408,'giggle':.287,'kitten':.50},
      'chunky':{'pet':.314,'pout':.427,'heart':.315,'monkey':.46,'peek':.56,'lie':.63,'bounce':.323,
       'hello':.324,'bubble':.51,'music':.5,'star':.591,'shy':.538,'doze':.46}}
def group(key):
    if key.split('-')[-1] in ('tilt','cheeks','beaming'):return '小心情'
    if key in ('snowglobe','tree','parcel','bells','candycane','snowbuddy'):return '圣诞'
    if key.startswith('card-') or key in ('fire','fire-left','parachute','ride','jump-up','jump-down'):return '个人主页'
    if key in ('vault','shoulder','powpow','fishbones','chomp','orb','skyhop','spring','snowjar','fishhug','musicbox'):return '新互动'
    if key in 'pizza cocoa sundae snack melon burger donut cotton pancake tea'.split(): return '吃点心'
    if key in 'kitten butterfly bunny penguin fish chick bee monkey duck dino ghost frog magic'.split(): return '小伙伴'
    if key.startswith('pet') or key in 'heart shy pout hello wink joy giggle static catpaw shades'.split(): return '小表情'
    if key in 'nap doze lie yarn story blanket shell stretch fireflies light lantern book fan rain dandelion'.split(): return '放松'
    if key in ('profile-left','profile-right','approach','depart','turn','walk-left','walk-right','lift'):return '走动'
    return '玩一会'
def at(pic,n,c):
    x,y=n%c*SIZE,n//c*SIZE
    return pic.crop((x,y,x+SIZE,y+SIZE)).convert('RGBA')
def digest(img):
    return hashlib.sha256(img.tobytes()).hexdigest()
def pack(fs,path,cols):
    # Map exact RGBA values, hard transparent edges, no approximated palette.
    rows=math.ceil(len(fs)/cols)
    buf=np.zeros((rows*SIZE,cols*SIZE,4),dtype=np.uint8)
    for i,f in enumerate(fs):
        x,y=i%cols*SIZE,i//cols*SIZE
        buf[y:y+SIZE,x:x+SIZE]=np.asarray(f)
    w=buf.view(np.uint32).reshape(buf.shape[:2])
    palette=np.unique(w)
    if len(palette)<257:
        indices=np.searchsorted(palette,w).astype(np.uint8)
        image=Image.fromarray(indices).convert('P')
        image.putpalette(palette.view(np.uint8).reshape(-1,4)[:,:3].flatten().tobytes())
        image.save(path,transparency=int(np.where(palette==0)[0][0]),compress_level=7)
    else:
        Image.fromarray(buf).save(path,compress_level=7)
    with Image.open(path) as packed:
        packed=packed.convert('RGBA')
        assert max(packed.size)<=4096
        for i,f in enumerate(fs): assert at(packed,i,cols).tobytes()==f.tobytes(),(path,i)
def animate(fs,path):
    # Quantize absolute timestamps, rather than rounding each frame's duration.
    times=[round(i*1000/FPS) for i in range(len(fs)+1)]
    lengths=[b-a for a,b in zip(times,times[1:])]
    fs[0].save(path,format='WEBP',save_all=True,append_images=fs[1:],lossless=True,method=3,minimize_size=False,
               duration=lengths,loop=0,allow_mixed=False)
    with Image.open(path) as decoded:
        t=j=0
        for i in range(decoded.n_frames):
            decoded.seek(i); pic=decoded.convert('RGBA'); t+=decoded.info['duration']
            while j<len(fs) and times[j]<t:
                assert fs[j].tobytes()==pic.tobytes(),(path,i,j,t,times[j])
                j+=1
        assert j==len(fs) and t==times[-1],(path,t,times[-1])
        return decoded.n_frames
def generate(request):
    if request[2] in ('floorpack','pocket','souvenirs'):
        with importlib.import_module(request[2]).dressed(request[1]):
            info=generate_clip(request)
    else:
        info=generate_clip(request)
    # Also refresh routes for --skip builds that reuse older PNGs and stats.
    clip=info['clip']
    if clip['kind'] in ('action','pose'):
        clip['releaseNext']=release.plan(request[0]/'atlas'/clip['file'],clip)
    return info

def generate_clip(request):
    root,skin,mod,k,clips,skip=request
    title,n,src,dst,kind=clips
    rel=f'{skin}/{k}.png'; web=f'{skin}/{k}.webp'
    png=root/'atlas'/rel;webp=root/'webp'/web
    meta=root/'stats'/skin/(k+'.json')
    if skip and meta.is_file() and png.is_file() and webp.is_file():
        return json.loads(meta.read_text(encoding='utf-8'))
    data=importlib.import_module(mod)
    fs=list(data.frames_for(skin,k) if hasattr(data,'listing_for_build') else data.frames(k))
    if k=='ride' and skin not in ('clove','chunky'):
        from skylark import turn_cels
        fs=turn_cels(fs,skin)
    assert len(fs)==n,(k,n,len(fs))
    boxes=[]
    for i,im in enumerate(fs):
        assert im.mode=='RGBA' and im.size==(SIZE,SIZE),(skin,k,i,im.size,im.mode)
        b=im.getbbox()
        assert b and min(*b[:2],SIZE-b[2],SIZE-b[3])>0,(skin,k,i,b)
        assert all(a in (0,255) for _,a in im.getchannel('A').getcolors()),(skin,k,i)
        boxes.append(b)
    unique=len(set(map(digest,fs)))
    changed=sum(a.tobytes()!=b.tobytes() for a,b in zip(fs,fs[1:]))
    deltas=[int(np.count_nonzero(np.asarray(a).view(np.uint32)!=np.asarray(b).view(np.uint32))) for a,b in zip(fs,fs[1:])]
    bank,linger=fs,None
    if k.split('-')[-1] in ('tilt','cheeks','beaming'):
        from linger import extend
        bank,linger=extend(skin,k,src,fs)
        for cel in bank[n:]:
            x,y,u,v=cel.getbbox()
            assert x>0 and y>0 and u<SIZE and v<SIZE
            assert all(a in (0,255) for _,a in cel.getchannel('A').getcolors())
        assert max(max(row) for row in linger['tracks']) < len(bank)
    cols=max(16,math.ceil(len(bank)/25))
    assert cols<=25,(skin,k,len(bank))
    pack(bank,png,cols)
    wn=animate(fs,webp)
    thumb=round((n-1)*getattr(data,'PICK',{}).get(k,PICK.get(skin,{}).get(k,0 if kind=='pose' else .5)))
    fs[thumb].save(root/'keys'/rel)
    entry={'label':title,'from':src,'to':dst,'kind':kind,'frames':n,'cols':cols,'file':rel,'thumb':thumb}
    if linger:entry['linger']=linger
    if k in getattr(data,'TRAVEL',{}):entry.update(data.TRAVEL[k])
    if hasattr(data,'PATHS') and k in data.PATHS:
        entry['path']=data.PATHS[k]
        assert len(entry['path'])==n and entry['path'][0]==entry['path'][-1]==(0,0)
    if k=='ride' or (k in ('shoulder','fishbones','powpow','fire','fire-left') and skin not in ('clove','chunky')):
        from skylark import enrich
        enrich(skin,k,entry)
    if skin=='swaps':entry['source'],entry['target']=k.split('-')
    info={'skin':skin,'id':k,'clip':entry,'unique':unique,'changes':changed,'webp_frames':wn,
        'first':digest(fs[0]),'last':digest(fs[-1]),'delta_max':max(deltas),'delta_at':int(np.argmax(deltas))+1,
        'bbox':[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)],
        'base':[min(b[3] for b in boxes),max(b[3] for b in boxes)]}
    meta.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print(skin,k,title,n,'frames',unique,'unique',changed,'changes',wn,'WebP',info['base'],'peak',info['delta_max'],'at',info['delta_at'],flush=True)
    return info
def smile_start(root,a,b):
    # At 48 fps the two hands arrive at different times. Compare the
    # skin, wrist, face, and outline of each held pose and jump into
    # the smile at the closest exposed drawing, before the eyes close.
    import numpy as np
    def cells(info):
        sheet=Image.open(root/'atlas'/info['file']).convert('RGBA')
        return np.asarray([np.asarray(at(sheet,i,info["cols"]))[28:139:2,28:134:2].view(np.uint32).ravel()
                           for i in range(info.get('linger',{}).get('cells',info['frames']))])
    src=cells(a); dst=cells(b)
    from_frame=round(.29*a['frames']); through=round(.75*a['frames'])
    # Clearing her smile leaves a final beat of eye contact.
    indices=list(range(64,72))
    best=[min(indices,key=lambda f:np.count_nonzero(src[i]!=dst[f])) for i in range(from_frame,through+1)]
    # Additional atlas cells are all drawn with the hands touching the cheeks.
    extra=[min(indices,key=lambda f:np.count_nonzero(src[i]!=dst[f]))
           for i in range(a['frames'],len(src))]
    return [0]*from_frame+best+[0]*(a['frames']-through-1)+extra
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',default=str(HERE.parent),help='Directory for atlas/, webp/, keys/ and stats/')
    ap.add_argument('--modules',nargs='*',default=[m for _,_,mods in BANK.values() for m in mods]+["dress"])
    ap.add_argument('--keys',nargs='*',default=[])
    ap.add_argument('--skip',action='store_true',help='Use previously generated clips if available')
    ap.add_argument('--jobs',type=int,default=4)
    args=ap.parse_args()
    assert features.check('webp_anim'), 'Animated WebP support required'
    root=Path(args.out).resolve()
    res={'fps':FPS,'size':SIZE,'skins':{}};tasks=[]
    for skin,(label,home,mods) in BANK.items():
        for folder in ('atlas','webp','keys','stats'):(root/folder/skin).mkdir(parents=True,exist_ok=True)
        for mod in mods:
            if mod not in args.modules:continue
            m=importlib.import_module(mod)
            specs=m.listing_for_build(skin) if hasattr(m,'listing_for_build') else m.CLIPS
            for k,item in specs.items():
                if args.keys and k not in args.keys:continue
                res['skins'].setdefault(skin,{'label':label,'home':home,'clips':{}})
                tasks.append((root,skin,mod,k,item,args.skip))
    if 'dress' in args.modules:
        for folder in ('atlas','webp','keys','stats'):(root/folder/'swaps').mkdir(parents=True,exist_ok=True)
        for source,clip in importlib.import_module('dress').CLIPS.items():
            if not args.keys or source in args.keys:
                tasks.append((root,'swaps','dress',source,clip,args.skip))
    with ProcessPoolExecutor(args.jobs) as pool:
        stats=list(pool.map(generate,tasks))
    for info,task in zip(stats,tasks):
        if info['skin']=='swaps':
            res.setdefault('swaps',{})[info['id']]=info['clip']
            continue
        info['clip'].update(debut=task[2].startswith('tender_') or info['id'] in ('shoulder','powpow','vault','skyhop','spring') or (info['skin']=='elf' and task[2]=='festive'), group=group(info['id']) if info['clip']['kind']=='action' else '', fresh=(task[2] not in ('standing','seated','chunky') and (task[2]!='elf' or info['id'] in importlib.import_module('standfun').CLIPS)),direction=task[2].startswith('move_'))
        ident=info['id']
        if task[2]=='extras':
            info['clip'].update(group=group(ident),fresh=True,debut=True)
        elif task[2]=='souvenirs':
            info['clip'].update(group='专属互动',fresh=True,debut=True)
        elif task[2] in ('floorpack','pocket'):
            from floorpack import source_key
            if info['clip']['kind']=='action':
                info['clip'].update(group=group(source_key(ident)),fresh=True)
        elif info['skin'] in NEW or info['skin']=='clove':
            unique=ident in (('mist','revive','orb','wings','orbital','moth','butterfly-kiss','card-magic','butterfly') if info['skin']=='clove' else importlib.import_module(task[2]).SPECIAL)
            info['clip']['fresh']=ident not in ('pet','heart','braid','hello','wink','shy','pout','joy','snack','dance','stretch','peek-around','walk-left','walk-right','approach','lift','ledge','on-edge','stand','pet-ledge','card-kick','card-wink','card-laugh','card-doze')
            if unique:info['clip'].update(group='专属互动',debut=True)
            if ident.endswith(('tilt','cheeks','beaming')):info['clip'].update(debut=True,group='小心情')
            if ident in ('walk-left','walk-right') and 'travelX' not in info['clip']:
                info['clip'].update(travelX=-72 if ident=='walk-left' else 72,travelY=0,moveStart=0,moveEnd=info['clip']['frames']-1)
            if ident in ('walk-left','walk-right','approach','depart'):info['clip'].update(direction=True)
        result=res['skins'][info['skin']]['clips']
        assert info['id'] not in result
        result[info['id']]=info['clip']
    if not args.keys:
        for model in res['skins'].values():
            clips=model['clips']
            for k,c in clips.items():
                if k.endswith('cheeks') and k[:-6]+'beaming' in clips:
                    c['smileLink']=smile_start(root,c,clips[k[:-6]+'beaming'])
        (root/'atlas'/'index.json').write_text(json.dumps(res,separators=(",",":"),ensure_ascii=False),encoding='utf8')
        print('compiled',len(stats),'clips',sum(i['clip']['frames'] for i in stats),'frames')
        poses={(i['skin'],i['id']):i['first'] for i in stats if i['clip']['kind']=='pose'}
        for i in stats:
            for endpoint,direction in [('first','from'),('last','to')]:
                src=i['skin']
                if src=='swaps':src=i['clip']['source' if endpoint=='first' else 'target']
                k=(src,i['clip'][direction])
                if k in poses: assert i[endpoint]==poses[k],('seam',i['skin'],i['id'],endpoint,k)
        if 'standing' in args.modules:
            import standing
            assert poses['classic','stand']==digest(standing.rig().render('stand',0))
        if poses:
            import glances
            glances.export(root, res['skins'])
if __name__=='__main__':
    main()
