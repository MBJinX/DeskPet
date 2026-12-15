"""Render a synchronized short using only the exported atlas and custom pixel stage."""
from pathlib import Path
from functools import lru_cache
import os,sys,subprocess,glob,json,math,hashlib
from PIL import Image,ImageDraw,ImageFont
from sky import scene
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'engine'))
import standing
from build import at
from skylark import unpack
INK='#282043'
MUTED='#6d637c'
PAPER='#fffdf6'
FACE=os.environ.get('CJK_FONT') or next(iter(glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/*/PingFang.ttc')),None)
@lru_cache(None)
def font(sz,medium=False):
    ix=(7 if medium else 11) if FACE and FACE.endswith('PingFang.ttc') else 0
    return ImageFont.truetype(FACE or 'msyh.ttc',sz,index=ix)
@lru_cache(None)
def mono(sz):
    return ImageFont.truetype(os.environ.get('MONO_FONT','/System/Library/Fonts/SFNSMono.ttf'),sz)
meta=json.load(open(ROOT/'atlas'/'index.json',encoding='utf8'))
def clip(s,k):return meta['swaps'][k] if s=='swaps' else meta['skins'][s]['clips'][k]
def label(s,k):
    c=clip(s,k)
    if c.get('group')=='小心情' and c['from'] not in ('seat','stand'):
        return {'cross':'盘腿','knees':'抱膝','side':'侧坐','ledge':'卡片'}[c['from']]+' · '+{'tilt':'歪头','cheeks':'托腮','beaming':'微笑'}[k.split('-')[-1]]
    return '站立' if k=='stand' else c['label']
@lru_cache(4)
def grid(s,k):return Image.open(ROOT/'atlas'/clip(s,k)['file']).convert('RGBA')
def cel(s,k,i):return at(grid(s,k),i,clip(s,k)['cols'])
def key(s,k):return cel(s,k,clip(s,k)['thumb'])
def pixelheart(r):
    icon=Image.new('RGBA',(27,24));standing.bean(ImageDraw.Draw(icon),13,12,1.95)
    return icon.resize((27*r,24*r),0)
def txt(d,xy,s,sz,color=INK,anchor='mm',medium=False):
    d.text(xy,s,fill=color,font=font(sz,medium),anchor=anchor)
def framebase(w,h):
    pic=Image.new('RGB',(w,h),'#f6f2e9')
    d=ImageDraw.Draw(pic)
    for y in range(9,h,17):
        for x in range(9,w,17):d.rectangle((x,y,x+1,y+1),'#e6dedd')
    return pic
def border(d,x,y,w,h,fill,rad=20):
    d.rounded_rectangle((x+6,y+6,x+w+6,y+h+6),rad,INK)
    d.rounded_rectangle((x,y,x+w,y+h),rad,fill,INK,3)
def actions(path,s):
    keys=[k for k,c in meta['skins'][s]['clips'].items() if c['kind']=='action']
    ncol=5; nrow=math.ceil(len(keys)/ncol)
    pic=framebase(1550,163+nrow*352);d=ImageDraw.Draw(pic)
    icon=pixelheart(2);pic.paste(icon,(52,45),icon)
    txt(d,(131,68),meta['skins'][s]['label']+'的互动动作',42,anchor='lm')
    txt(d,(1496,68),str(len(keys))+' 个动作   /   48 FPS',24,MUTED,'rm',True)
    for j,k in enumerate(keys):
        row,col=divmod(j,ncol)
        x=47+col*293;y=134+row*352
        border(d,x,y,275,329,PAPER,16)
        img=key(s,k)
        img=img.crop(img.getbbox())
        scale=min(250/img.width,230/img.height)
        img=img.resize((round(img.width*scale),round(img.height*scale)),0)
        pic.paste(img,(x+138-img.width//2,y+252-img.height),img)
        txt(d,(x+138,y+290),label(s,k),24)
        if clip(s,k)['group']=='小心情':
            d.rounded_rectangle((x+12,y+12,x+52,y+42),7,'#ffd4e2')
            txt(d,(x+32,y+26),'新',19,'#992a55')
    pic.save(path)


def header(pic,title,info):
    d=ImageDraw.Draw(pic);heart=pixelheart(2);pic.paste(heart,(48,46),heart)
    txt(d,(118,69),title,40,anchor='lm')
    txt(d,(pic.width-48,70),info,25,MUTED,'rm',True)
    return d
def sequence(s,path):
    for k in path.split():
        rev=k[0]=='<';k=k.lstrip('<');c=clip(s,k)
        if rev:assert c['kind']=='transition' and k!='swap'
        for i in range(c['frames']):
            yield (s,k,c['frames']-1-i if rev else i)
HUES={'classic':'#c8efff','chunky':'#ffdae5','elf':'#c7efda'}
A,B,C='classic','chunky','elf'
def gallery(path,holiday=False):
    rows=[(A,'stand tilt cheeks beaming card-beaming'),(B,'seat tilt cross-cheeks knees-beaming beaming'),(C,'ledge card-tilt card-cheeks card-beaming beaming')]
    if holiday:rows=[(C,'parcel tree snowglobe'),(C,'bells candycane snowbuddy')]
    w=1512;h=437 if holiday else 362
    pic=framebase(w,156+h*len(rows));d=header(pic,*(['圣诞精灵的冬日小剧场','6 个节日互动   /   48 FPS'] if holiday else ['金克丝的桌边日常','3 套造型   /   225 个互动   /   48 FPS']))
    for r,(s,items) in enumerate(rows):
        y=130+r*h
        keys=items.split()
        border(d,46,y,w-96,h-26,PAPER,23)
        dx=0 if holiday else 153
        if not holiday:
            d.rounded_rectangle((62,y+14,201,y+h-41),16,HUES[s])
            title=meta['skins'][s]['label']
            txt(d,(132,y+115),title[:2],39)
            txt(d,(132,y+164),title[2:],39)
            n=sum(v['kind']=='action' for v in meta['skins'][s]['clips'].values())
            txt(d,(132,y+226),str(n)+' 个动作',22,MUTED)
        span=(w-126-dx)/len(keys)
        for j,k in enumerate(keys):
            x=round(62+dx+(j+.5)*span)
            v=key(s,k);v=v.crop(v.getbbox())
            scale=min((span-10)/v.width,(h-121)/v.height)
            v=v.resize((round(v.width*scale),round(v.height*scale)),0)
            pic.paste(v,(x-v.width//2,y+h-95-v.height),v)
            txt(d,(x,y+h-60),label(s,k),29 if holiday else 24)
    pic.save(path)
@lru_cache(None)
def night(w,h):
    im=Image.new('RGB',(w,h),'#393267')
    im.paste(scene(True,w),(0,h-208));d=ImageDraw.Draw(im)
    def cord(x):return round((h-208)*.28*math.sin(x*math.pi/192)**2+11*math.sin(x*math.pi/160)**2)
    for x in range(w):
        y=cord(x)
        d.line((x,y,x,y+1),'#211c44')
        if x%20==9:
            c=['#ff6e94','#ffcf63','#82eaca','#a69fff'][(x//20)%4]
            d.rectangle((x-1,y+1,x+1,y+3),'#30214f')
            d.rectangle((x-1,y+4,x+1,y+8),c);d.rectangle((x-2,y+5,x+2,y+7),c)
            d.rectangle((x-1,y+5,x,y+6),'#fff8d7')
    return im
def draw(w,h,t,team):
    im=night(w,h).copy()
    d=ImageDraw.Draw(im)
    for i in range(w//6):
        angle=math.tau*(i/29+t)
        x=(i*83+round(math.sin(angle)*9))%w
        y=round(((i*.381966+t*(1+i%2))%1)*(h-61))
        a=i%7==0
        d.rectangle((x,y,x+a,y+a),'#fffcfa' if i%3 else '#c4c8ff')
    for j,(s,k,f) in enumerate(team):
        c=clip(s,k)
        dx,dy=c['path'][f] if 'path' in c else (0,0)
        if c.get('direction') and k!='turn':
            u=max(0,min(1,(f-c['moveStart'])/(c['moveEnd']-c['moveStart'])))-.5
            dx=round(u*c['travelX'])/.49
            dy=round(u*c['travelY'])
        x=round(w*(j+.5)/len(team)+dx*.49)
        y=h-184
        r=round((44 if s==B or c['from'] in ('seat','knees','cross') else 35)*max(.5,1+dy/120))
        ground=dy if c.get('direction') else 0
        d.ellipse((x-r,y+150+ground,x+r,y+156+ground),'#77577f' if dy>-10 else '#8d688d')
        if 'light' in c and len(team)==1:
            fx=unpack(c,f);im.paste(fx,(x-160,y+dy-24),fx)
        v=cel(s,k,f);im.paste(v,(x-80,y+dy),v)
    return im
def loop(out):
    paths=[(A,'tilt beaming'),('swaps','classic-chunky'),(B,'cheeks beaming'),('swaps','chunky-elf'),(C,'tilt beaming'),('swaps','elf-classic')]
    seq=[q for s,p in paths for q in sequence(s,p)]
    n=len(seq)
    frames=(draw(320,208,i/n,[q]).resize((640,416),0) for i,q in enumerate(seq))
    save_webp(out,n,frames)

def walkloop(out):
    dirs=['profile-left','profile-right','approach','depart']
    n=max(clip(A,k)['frames'] for k in dirs)
    def images():
        for half,order in enumerate([dirs,[dirs[1],dirs[0],dirs[3],dirs[2]]]):
            for i in range(n):
                team=[]
                for k in order:
                    length=clip(A,k)['frames']
                    team.append((A,k,max(0,min(i-(n-length)//2,length-1))))
                scene=draw(896,226,(half*n+i)/(n*2),team)
                if i==46 and (ROOT/'check').is_dir():scene.save(ROOT/'check'/('walk%d.png'%half))
                yield scene.resize((1792,452),0)
    save_webp(out,2*n,images())

def save_webp(out,n,frames):
    ts=[round(i*1000/48) for i in range(n+1)]
    next(frames).save(out,format='WEBP',save_all=True,append_images=frames,method=2,duration=[y-x for x,y in zip(ts,ts[1:])],lossless=True,loop=0)
    with Image.open(out) as check:
        total=0
        for i in range(check.n_frames):
            check.seek(i);check.load();total+=check.info['duration']
        assert total==ts[-1]
    print('loop',n,total,flush=True)
def story():
    for team,paths in [
        ((A,B,C),['shoulder','monkey fishhug','parcel']),
        ((A,B,C),['powpow','seat-cross musicbox <seat-cross','tea']),
        (('swaps',)*3,['classic-chunky','chunky-elf','elf-classic']),
        ((B,C,A),['seat-knees snowjar <seat-knees','vault','vault']),
        ((B,C,A),['seat-cross arcade <seat-cross','tree','skyhop']),
        (('swaps',)*3,['chunky-classic','elf-chunky','classic-elf']),
        ((A,B,C),['spring','fishhug','bells'])
    ]:
        tracks=[list(sequence(s,path)) for s,path in zip(team,paths)]
        span=max(map(len,tracks))
        yield span,tracks
@lru_cache(24)
def caption(names):
    out=Image.new('RGB',(1728,108),INK)
    d=ImageDraw.Draw(out)
    for i,(s,k,rev) in enumerate(names):
        if s=='swaps':s=clip(s,k)['target'];title='星环换装'
        elif rev:title='换个坐姿' if s==B else '轻轻起身'
        else:title=label(s,k)
        left=576*i
        d.rounded_rectangle((left+77,26,left+223,76),13,HUES[s])
        txt(d,(left+150,50),meta['skins'][s]['label'],28)
        txt(d,(left+252,50),title,33,'#fffcf5','lm')
    return out
def film(out):
    import tempfile
    from chimes import soundtrack
    parts=list(story());starts=[];num=0;notes=[]
    # Tie soft, pitched cues to the actual beats in the character tracks.
    cues={
        'shoulder':[(35,523,1),(89,784,0),(137,988,0),(145,1319,0),(168,1175,0),(174,1568,0),(210,659,1)],
        'powpow':[(49,392,1),(82,523,0),(94,659,0),(105,784,0),(116,988,0),(127,1175,0),(137,1319,0),(146,1568,0),(204,784,1),(213,1046,0),(266,1319,0)],
        'parcel':[(76,880,1),(106,1175,0)],'tea':[(91,523,1),(106,659,1)],
        'vault':[(27,392,0),(57,659,1),(79,1319,0),(102,440,0),(132,523,1),(167,784,1),(194,988,0),(203,1319,0)],
        'skyhop':[(35,523,1),(68,659,0),(97,784,1),(127,880,0),(165,988,1),(191,1319,0),(207,1568,0)],
        'spring':[(31,330,1),(55,440,1),(82,587,1),(117,784,1),(145,330,0),(175,880,0),(187,988,0),(199,1175,0),(222,784,0)],
        'bells':[(75,1319,0),(106,1568,0)]}
    for n,tracks in parts:
        if tracks[0][0][0]=='swaps':starts.append(num)
        for track in tracks:
            for index,(s,k,f) in enumerate(track):
                if k=='vault' and s==C:continue
                for tick,pitch,slide in cues.get(k,()):
                    if f==tick: notes.append((num+(n-len(track))//2+index,pitch,slide))
        num+=n
    with tempfile.TemporaryDirectory() as tmp:
        score=Path(tmp)/'chimes.wav'
        soundtrack(score,num,starts,notes)
        args=[os.environ.get('FFMPEG','ffmpeg'),'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','1728x972','-framerate','48','-i','-','-i',str(score),
            '-c:v','libx264','-crf','13','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-b:a','128k',str(out)]
        ff=subprocess.Popen(args,stdin=subprocess.PIPE)
        step=0
        for part,(span,tracks) in enumerate(parts):
            print('shot',part,span,flush=True)
            for i in range(span):
                team=[track[max(0,min(len(track)-1,i-(span-len(track))//2))] for track in tracks]
                im=draw(576,288,step/num,team).resize((1728,864),0)
                names=tuple((s,k,k in ('seat-cross','seat-knees','on-edge') and i>span//2) for s,k,f in team)
                bar=caption(names).copy()
                ImageDraw.Draw(bar).rectangle((0,102,round(1727*step/(num-1)),107),'#ff548b')
                ff.stdin.write(im.tobytes());ff.stdin.write(bar.tobytes())
                if i==span//2 and (ROOT/'check').is_dir():
                    snap=Image.new('RGB',(1728,972));snap.paste(im);snap.paste(bar,(0,864))
                    snap.resize((960,540),0).save(ROOT/'check'/('scene%d.png'%part))
                step+=1
        ff.stdin.close();assert ff.wait()==0
        print('video',num,num/48)
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'proof'
    out.mkdir(exist_ok=True,parents=True)
    gallery(out/'三套造型.png')
    gallery(out/'圣诞精灵.png',True)
    for s in (A,B,C):actions(out/(meta['skins'][s]['label']+'互动.png'),s)
    if '--film' in sys.argv:film(out/'三套同屏.mp4')
    walkloop(out/'四向走路.webp')
    loop(out/'三套连看.webp')
