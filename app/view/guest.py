"""Eight-second flight of the guest companion with a landing platform."""
from director import backdrop,cel,clip,locate,perch,ImageDraw,save_webp,ROOT
from math import cos,sin
from standing import star,span
def tour():
    w,h=624,312
    start,y0=66,129
    s='clove';k='ride';c=clip(s,k);air=c['air']
    def xy(i):return locate(air[i],start,y0,w-160,h-160)
    for i in range(c['frames']):
        a=backdrop(w,i)
        d=ImageDraw.Draw(a)
        x,y=xy(i)
        # The home seat stays in place throughout the round trip.
        perch(a,s,k,i,start+80,y0)
        for j in range(i-i%2,max(0,i-47),-2):
            if not 16<j<366:continue
            q=(i-j)/47
            x0,y1=xy(j)
            if abs(x0-x)+abs(y1-y)<66:continue
            p=x0+80+q*10*sin(j*.22);v=y1+80+q*14*cos(j*.3)
            star(d,p,v,round(4.4*(1-q)),['#ff88be','#53ffe7','#fde980','#b98df4'][(j//2)%4])
        f=cel(s,k,i);a.paste(f,(x,y),f)
        yield a
if __name__=='__main__':
    save_webp(ROOT/'proof/Clove乘蝶巡游.webp',384,tour())
