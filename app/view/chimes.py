"""Three quiet, original wind-and-bell cues for the wardrobe spin."""
from pathlib import Path
import math, wave
import numpy as np
RATE=48000
TIMES=(7,19,29)
CUES=Path(__file__).resolve().parent/'sfx'
def wav(path,samples):
    with wave.open(str(path),'wb') as out:
        out.setnchannels(1);out.setframerate(RATE);out.setsampwidth(2)
        out.writeframes(samples.astype('<i2').tobytes())
def generate():
    rng=np.random.default_rng(506)
    for i,n in enumerate([.315,.359,.532]):
        t=np.arange(round(n*RATE))/RATE
        x=t/n
        def air(length):
            return np.convolve(noise,np.ones(length)/length,'same')
        noise=rng.standard_normal(len(x))
        wash=(air(14)-air(42))*np.sin(math.pi*x)**2
        def chirp(a,b):
            ln=math.log(b/a)
            return np.sin(math.tau*a*n*np.expm1(ln*x)/ln)
        def bell(note,start):
            s=np.maximum(0,t-start)
            return (1-np.exp(-160*s))*np.exp(-10*s)*(np.sin(math.tau*note*s)+.22*np.sin(math.tau*note*2.006*s))
        if i<2:
            out=.078*wash+(.048*chirp(349+142*i,1396+320*i)+.016*chirp(527+212*i,2092+460*i))*np.sin(math.pi*x)**1.7
        else:
            out=.038*wash+.094*bell(880,.013)+.08*bell(1318.51,.092)+.021*bell(1760,.129)
        out*=np.clip((n-t)*19,0,1)
        assert np.max(np.abs(out))<.36
        wav(CUES/('swirl%d.wav'%i),np.rint(out*32767))
def soundtrack(file,frames,starts,notes=()):
    out=np.zeros(frames*(RATE//48),dtype=np.int32)
    for i,offset in enumerate(TIMES):
        with wave.open(str(CUES/('swirl%d.wav'%i)),'rb') as sound:
            a=np.frombuffer(sound.readframes(sound.getnframes()),dtype='<i2')
        for start in starts:
            at=(start+offset)*(RATE//48)
            out[at:at+len(a)]+=a
    for at,f,slide in notes:
        start=round(at*RATE/48)
        dur=.21 if slide else .47
        end=min(len(out),start+round(dur*RATE))
        t=np.arange(end-start)/RATE
        phase=math.tau*f*(t-.018*(1-np.exp(-t*24))*slide)
        volume=(1-np.exp(-295*t))*np.exp(-t*(19 if slide else 9))*np.clip((dur-t)/.042,0,1)
        note=volume*(np.sin(phase)+.15*np.sin(2.005*phase)+.055*np.sin(3.012*phase))
        out[start:end]+=np.rint(2650*note).astype(np.int32)
    assert max(abs(out))<32767
    wav(file,np.clip(out,-32768,32767))
if __name__=='__main__':
    CUES.mkdir(exist_ok=True)
    generate()
