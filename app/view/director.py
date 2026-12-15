"""A 48 fps screening of the delivered assets, with desktop motion included."""
from preview import *
from skylark import locate
from chimes import soundtrack
from math import sin,cos,pi
import tempfile
AUX=ROOT/'check'
def backdrop(w,t,snow=False):
    h=w//2; pic=night(w,h).copy()
    d=ImageDraw.Draw(pic)
    for i in range(w//5):
        if snow:
            x=(i*27+int(7*sin((i+t/42)*2)))%w
            y=(i*43+int(t*(1+i%3)/6))%(h-48)
            if i%5==0:d.line((x-2,y,x+2,y),fill='#ddffff');d.line((x,y-2,x,y+2),fill='#ddffff')
        else:
            x=(i*283+17)%w;y=(i*137+23)%(h-137)
            z=max(0,round(2.25*cos(7*i+t*.058)**8)-i%4)
            if z:d.line((x-z,y,x+z,y),fill='#ebc8ff');d.line((x,y-z,x,y+z),fill='#ebc8ff')
        if snow or sin(i+t*.04)>-.35:d.point((x,y),'#ffffce' if not snow and i%4 else '#c8eeff')
    return pic
def flightframe(s,i,w=768):
    ice=s==C; h=w//2
    im=backdrop(w,i,ice);d=ImageDraw.Draw(im)
    c=clip(s,'ride');a=c['air']
    start=round((w-160)*(.17 if ice else .83));base=h-184
    def point(f):return locate(a[f],start,base,w-160,h-160)
    x,y=point(i)
    if i<55 or i>330:
        r=round(39*max(0,1-(base-y)*.018))
        if r>2:d.ellipse((start+80-r,base+150,start+80+r,base+155),'#77577f')
    palette=('#67f9cb','#ffeb6b','#ff6874','#fff4d9') if ice else ('#ff378e','#ffe671','#43e5ff','#fff2e2')
    for n in range(i-i%3,i-59,-3):
        if n<24 or i>=c['frames']-17:continue
        a1,b1=point(n);u=(i-n)/60.
        if (a1-x)**2+(b1-y)**2<83**2:continue
        xx=a1+77;yy=b1+100+round(7*sin(n*.62)-u*9);z=round(3*(1-u)+.4)
        shade=palette[(n//3)%4]
        d.line((xx-z,yy,xx+z,yy),shade);d.line((xx,yy-z,xx,yy+z),shade)
        d.point((xx,yy),'#ffffdf')
    f=cel(s,'ride',i)
    if start>(w-160)/2 and 17<=i<len(a)-17:f=f.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im.paste(f,(x,y),f)
    return im
def paint(im,s,k,i,x,base=None):
    c=clip(s,k);d=ImageDraw.Draw(im)
    if base is None:base=im.height-184
    dx,dy=c['path'][i] if 'path' in c else (0,0)
    ground=0
    if c.get('direction') and k!='turn':
        u=max(0,min(1,(i-c['moveStart'])/(c['moveEnd']-c['moveStart'])))-.5
        dx=round(u*c['travelX']);dy=ground=round(u*c['travelY'])
    x+=dx;y=base+dy
    r=round((44 if s==B or c['from'] in ('seat','knees','cross') else 35)*max(.43,1+(dy-ground)/120))
    d.ellipse((x-r,base+150+ground,x+r,base+155+ground),'#77577f' if dy-ground>-10 else '#986e90')
    if c.get('light'):
        fx=unpack(c,i);im.paste(fx,(x-160,y-24),fx)
    f=cel(s,k,i);im.paste(f,(x-80,y),f)
def perch(im,s,k,i,x,base):
    c=clip(s,k)
    if s==B or not (k=='on-edge' or c['from']=='ledge'):return
    u=max(0,min(1,(i/(c['frames']-1)-.07)/.6)) if k=='on-edge' else 1
    r=round(63*(1-(1-u)**3))
    if r<3:return
    d=ImageDraw.Draw(im)
    y=base+120+round(12*(1-u));a=x-r;b=x+r-1
    ink='#302341'
    rim,body,glint=('#15634f','#3fbd93','#cfffd6') if s==C else ('#654774','#af79bb','#ffefca')
    if r>5:
        d.rectangle((a+4,y+4,b-4,y+12),ink);d.rectangle((a+5,y+6,b-5,y+11),rim)
    d.rectangle((a,y,b,y+8),ink);d.line((a+1,y-1,b-1,y-1),ink)
    d.rectangle((a+1,y+1,b-1,y+6),body);d.rectangle((a+2,y+1,b-2,y+2),glint)
    d.line((a+1,y+6,b-1,y+6),rim)
    if r>30:
        for q in (x-r+8,x+r-8):
            d.line((q-2,y+4,q+2,y+4),ink);d.rectangle((q-1,y+3,q+1,y+5),ink)
            d.point((q,y+4),'#ffdc6f');d.rectangle((q-1,y+9,q+1,y+10),'#f9c774')
def respond(s,pose,cell):
    contact=pose+'cheeks'
    cue=clip(s,contact)['smileLink'][cell]
    assert cue>0
    return list(sequence(s,contact))[:cell+1]+list(sequence(s,pose+'beaming'))[cue:]
def motion(s,path):
    track=[]
    for key in path.split():
        if '@' in key:
            pos,at=key.split('@')
            track+=respond(s,pos,int(at))
        else:track+=list(sequence(s,key))
    return track
def fullscene(cast,span,i,w=512,snow=False):
    # The window ledge belongs behind both braids and both boots.
    bg=backdrop(w,i,snow)
    for track,x in cast:
        pad=(span-len(track))//2
        f=max(0,min(len(track)-1,i-pad))
        s,k,t=track[f]
        if s!=B and (clip(s,k)['from']=='ledge' or k=='on-edge'):
            perch(bg,s,k,t,x,w//2-184)
            layer=cel(s,k,t);bg.paste(layer,(x-80,w//2-184),layer)
        else:paint(bg,s,k,t,x)
    return bg
def trio(out):
    group=[(motion(A,'card-tilt card-@115'),88),
           (motion(B,'@101 tilt'),245),(motion(C,'beaming tilt'),402)]
    n=max(len(t) for t,_ in group)
    def frames():
        for i in range(n):
            stage=fullscene(group,n,i,488)
            im=stage.crop((0,20,488,244))
            if AUX.is_dir() and i in (0,75,125,242,333):im.save(AUX/f'trio{i}.png')
            yield im.resize((976,448),0)
    save_webp(out,n,frames())
def portrait(s,track,i):
    # One native pixel maps to exactly six pixels in the 1536-wide shot.
    scene=night(320,208).copy()
    for j in range(21):
        x=8+(j*131)%304;y=41+j*31%96
        if abs(x-160)<68:continue
        f=round(2.25*sin(.035*i+j*4)**10)
        d=ImageDraw.Draw(scene)
        if f>0:
            d.line((x-f,y,x+f,y),'#fff3b8');d.line((x,y-f,x,y+f),'#fff3b8')
    who,k,at=track[i];pic=cel(who,k,at)
    scene.paste(pic,(80,42),pic)
    return scene.crop((32,34,288,162))
def blocks():
    def scene(title,sub,who,cast,notes):
        tracks=[(motion(s,path),x) for s,path,x in cast]
        length=max(len(t) for t,_ in tracks)
        return (title,sub,who,length,tracks,notes)
    yield scene('歪头看你','她眨了眨眼，悄悄往这边靠了一点',A,[(A,'tilt',0)],[(17,392),(41,659),(67,988),(81,1319),(124,784),(155,659)])
    yield scene('双手托腮','等她托好脸，轻轻点一下脸颊',A,[(A,'@116',0)],[(13,523),(42,659),(61,784),(116,1047),(128,1319),(141,1568),(180,1319),(205,988),(231,784),(257,523)])
    yield scene('坐在窗边','晃晃脚，笑着看你',C,[(A,'on-edge card-kick card-beaming',131),(C,'on-edge card-beaming card-kick',381)],[(14,392),(37,523),(57,784),(93,659),(141,784),(155,988),(208,523),(242,784),(259,1319),(271,1568),(309,988)])
    yield scene('坐着陪你','盘腿歪头，抱膝托腮，并腿侧坐微笑',A,[(A,'cross-tilt',90),(A,'knees-cheeks',256),(A,'side-beaming',422)],[(23,659),(57,784),(81,988),(106,1175),(128,1319),(152,988),(194,784)])
    yield scene('大头方块','三种坐姿，三个小表情',B,[(B,'beaming',90),(B,'cross-tilt',256),(B,'knees-cheeks',422)],[(15,392),(34,523),(59,659),(78,784),(106,987),(123,659),(164,523),(189,659),(216,988)])
    yield scene('圣诞精灵','手套暖暖的，连脸颊都红了',C,[(C,'@96',0)],[(22,523),(44,659),(62,784),(96,988),(114,1319),(130,1568),(158,1319),(175,988),(208,659),(239,784)])
    yield scene('一起笑吧','歪过头，再把这颗心送给你',A,[(A,'tilt beaming',90),(B,'tilt beaming',256),(C,'tilt beaming',422)],[(22,523),(33,784),(64,1046),(101,784),(121,1175),(172,659),(211,988),(233,1319),(272,988),(304,1175),(341,784),(360,659),(378,523)])
def shot(j,b):
    title,sub,s,n,cast,notes=b
    for f in range(n):
        if j in (0,1,5):
            yield portrait(s,cast[0][0],f)
        else:yield fullscene(cast,n,f,512,j==2)
def subtitle(j,b):
    title,sub,s,n,cast,notes=b
    bar=Image.new('RGB',(1536,96),INK);d=ImageDraw.Draw(bar)
    d.rounded_rectangle((37,17,274,74),14,HUES[s])
    txt(d,(155,45),title,32);txt(d,(311,46),sub,31,'#fffaf3','lm')
    for m in range(7):
        x=1225+39*m
        if m==j:
            icon=pixelheart(1);bar.paste(icon,(x-14,34),icon)
        else:d.rectangle((x-5,41,x+4,50),'#e494c5' if m<j else '#645b80')
    return bar
def make(out):
    parts=list(blocks());num=0;tone=[]
    for b in parts:
        for i,pitch in b[-1]:tone.append((num+i,pitch,int(pitch<550)))
        num+=b[3]
    with tempfile.TemporaryDirectory() as tmp:
        score=Path(tmp)/'chimes.wav'
        soundtrack(score,num,[],tone)
        args=[os.environ.get('FFMPEG','ffmpeg'),'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','1536x864','-framerate','48','-i','-','-i',str(score),
            '-c:v','libx264','-crf','13','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-b:a','128k',str(out)]
        ff=subprocess.Popen(args,stdin=subprocess.PIPE)
        step=0
        for j,b in enumerate(parts):
            bar=subtitle(j,b)
            print('shot',j,b[:4],flush=True)
            for i,scene in enumerate(shot(j,b)):
                im=scene.resize((1536,768),0)
                ImageDraw.Draw(bar).rectangle((0,90,round(1535*step/(num-1)),95),'#ff548b')
                ff.stdin.write(im.tobytes());ff.stdin.write(bar.tobytes())
                if i==[74,169,209,111,131,136,287][j] and AUX.is_dir():
                    snap=Image.new('RGB',(1536,864));snap.paste(im);snap.paste(bar,(0,768))
                    snap.resize((768,432),0).save(AUX/f'cut{j}.png')
                step+=1
        ff.stdin.close();assert ff.wait()==0 and step==num
        print(num,num/48)
if __name__=='__main__':
    out=ROOT/'proof';out.mkdir(exist_ok=True)
    if '--loop' in sys.argv:
        save_webp(out/'桌面巡游.webp',384,(flightframe(A,i) for i in range(384)))
    elif '--moods' in sys.argv:trio(out/'歪头与捧脸.webp')
    else:make(out/'歪头与捧脸微笑.mp4')
