"""An eight-look lobby print, a silent loop and a short with the in-game bell cues."""
from preview import *
from director import backdrop,perch
from chimes import soundtrack
from functools import lru_cache
from math import sin,pi
from collection import LABEL
from tempfile import TemporaryDirectory
TEAM=['clove','classic','chunky','elf','heartseeker','star','crimson','firecracker']
COLORS=['#dedaff','#bef3ff','#ffe3b4','#c6f1e3','#ffdaeb','#ded5ff','#ffe4c6','#e3f4bb']
PANEL=['wings','wink','fishhug','parcel','rose','twins','cup','lantern']
C='#342552'
def tile(s,k,i=None):
    return cel(s,k,i if i is not None else clip(s,k)['thumb'])
def pixel(d,box,col,c=4):
    a,b,x,y=box
    d.rectangle((a+c,b,x-c,y),col);d.rectangle((a,b+c,x,y-c),col)
    d.rectangle((a+c//2,b+c//2,x-c//2,y-c//2),col)
def labelbox(d,box,fill):
    x,y,r,b=box
    pixel(d,(x+5,y+7,r+5,b+7),C,18)
    pixel(d,box,C,18)
    pixel(d,(x+4,y+4,r-4,b-4),fill,16)
def poster(out,testing=False):
    w,h=1552,1116
    pic=framebase(w,h)
    d=ImageDraw.Draw(pic)
    icon=pixelheart(3);pic.paste(icon,(58,52),icon)
    txt(d,(159,85),'金克丝  ×  Clove',57,C,'lm',True)
    txt(d,(w-60,84),'桌边小剧场    /    八套造型',33,C,'rm',True)
    d.line((57,150,w-57,150),C,4)
    for j,(s,k) in enumerate(zip(TEAM,PANEL)):
        r,c=divmod(j,4)
        color=COLORS[j];x=55+c*365;y=183+472*r
        labelbox(d,(x,y,x+342,y+433),color)
        for q in range(18):
            a=x+21+((q*181+j*7)%300);b=y+26+(q*81+13*j)%261
            size=(1+q%3)*2
            d.line((a-size,b,a+size,b),'#fffdf8',3);d.line((a,b-size,a,b+size),'#fffdf8',3)
        if k not in meta['skins'][s]['clips']:k='tilt'
        im=tile(s,k).resize((320,320),0)
        if s=='chunky':offset=296-im.getbbox()[3]
        else:offset=0
        d.ellipse((x+96,y+310,x+246,y+327),'#7b6499' if s=='crimson' else '#b598b6')
        pic.paste(im,(x+11,y+15+offset),im)
        d.line((x+4,y+343,x+338,y+343),C,4)
        pixel(d,(x+4,y+348,x+338,y+429),'#fffdf7',15)
        d.rectangle((x+4,y+347,x+338,y+371),'#fffdf7')
        txt(d,(x+171,y+373),LABEL[s],31,C,'mm',True)
        txt(d,(x+171,y+408),clip(s,k)['label'],21,'#736180','mm')
    pic.save(out)
def cliplist(s,k):
    return [(s,k,i) for i in range(clip(s,k)['frames'])]
CHAPTERS=[
 [('classic','wink'),('clove','wings'),('chunky','fishhug')],
 [('heartseeker','letter'),('star','twins'),('crimson','cup')],
 [('elf','parcel'),('clove','moth'),('firecracker','koi')],
 [('elf','card-beaming'),('clove','card-magic'),('firecracker','card-lion')],
 [('crimson','card-tiger'),('star','card-moon'),('heartseeker','card-cupid')],
 [('classic','beaming'),('clove','butterfly-kiss'),('chunky','tilt')]]
def timeline():
    scenes=[];bells=[];beats=[];pos=0
    old=None
    for idx,cast in enumerate(CHAPTERS):
        show=[cliplist(*v) for v in cast]
        if old:
            lanes=[]
            for j,((s,k),(a,b)) in enumerate(zip(old,cast)):
                was=clip(s,k)['from']=='ledge'
                now=clip(a,b)['from']=='ledge'
                track=[]
                if was:track+=list(reversed(cliplist(s,'on-edge')))
                if s!=a:track+=cliplist('swaps',s+'-'+a)
                if now:track+=cliplist(a,'on-edge')
                lanes.append(track)
            n=max(map(len,lanes));assert all(len(v)==n for v in lanes)
            if old[0][0]!=cast[0][0]:bells.append(pos+int(clip(*old[0])['from']=='ledge')*53)
            for f in range(n):scenes.append((pos+f,[a[f] for a in lanes],old if f<n//2 else cast))
            pos+=n
        n=max(map(len,show))
        for f in range(n):
            arr=[a[max(0,min(len(a)-1,f-(n-len(a))//2))] for a in show]
            scenes.append((pos+f,arr,cast))
        for j in range(3):
            scale=(392,494,587,784,880,988,1175,1318)
            beats.append((pos+round(n*(.22+.098*j)),scale[(idx+j+1)%7],j==1))
        pos+=n;old=cast
    return scenes,bells,beats
@lru_cache(32)
def band(s,k,w):
    pane=Image.new('RGBA',(w,117))
    d=ImageDraw.Draw(pane);color=COLORS[TEAM.index(s)]
    labelbox(d,(9,9,w-16,100),color)
    txt(d,(w//2,34),LABEL[s],29,C,medium=True)
    txt(d,(w//2,74),clip(s,k)['label'],25,C)
    return pane
def cinema(scene1):
    t,arr,cast=scene1
    pic=backdrop(512,t);d=ImageDraw.Draw(pic)
    for x,(s,k,f) in zip((95,256,417),arr):
        if k=='on-edge' or clip(s,k)['from']=='ledge':perch(pic,s,k,f,x,54)
        else:d.ellipse((x-33,205,x+33,212),'#92678c')
        im=cel(s,k,f)
        pic.paste(im,(x-80,54),im)
    canvas=Image.new('RGB',(1536,864),'#30234b')
    canvas.paste(pic.resize((1536,768),0),(0,0))
    for x,(s,k) in zip((95,256,417),cast):
        badge=band(s,k,374);canvas.paste(badge,(x*3-187,710),badge)
    return canvas
def movie(out):
    story,bells,notes=timeline()
    print('shots',len(story),len(story)/48,flush=True)
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/'bells.wav';soundtrack(file,len(story),bells,notes)
        writer=subprocess.Popen([os.getenv('FFMPEG','ffmpeg'),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1536x864','-r','48','-i','pipe:0','-i',str(file),'-c:v','libx264','-crf','15','-threads','5','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
        for entry in story:writer.stdin.write(cinema(entry).tobytes())
        writer.stdin.close();assert not writer.wait()
def loop(out):
    sel=[('heartseeker','rose'),('classic','beaming'),('clove','wings'),('star','twins')]
    sky=scene(False,708)
    d=ImageDraw.Draw(sky);xs=(103,269,435,601)
    for x in xs:d.ellipse((x-39,174,x+39,182),'#d39493')
    n=253
    def render():
        for f in range(n):
            p=sky.copy()
            for x,(s,k) in zip(xs,sel):
                dur=clip(s,k)['frames'];i=min(dur-1,max(0,f-(n-dur)//2))
                im=cel(s,k,i);p.paste(im,(x-80,26),im)
            yield p
    save_webp(out,n,render())
if __name__=='__main__':
    out=ROOT/'proof';out.mkdir(exist_ok=True)
    poster(out/'八套造型.png')
    if 'test' not in sys.argv:
        loop(out/'蝴蝶与双星.webp')
        movie(out/'桌边小剧场.mp4')
