"""Pixel registration for the standing rig, with a fixed stance at x=80.5.
The eyes, smile, and boot soles are deliberately on three rigid spans.
"""
import numpy as np
from functools import lru_cache
from PIL import Image

@lru_cache(maxsize=90)
def lookup(dx=0,dy=0,amount=48):
    y,x=np.indices((160,160))
    scale=amount/48
    # Re-register the chest, waistband and head against the midpoint of the boots.
    sx=x+np.rint(scale*np.interp(y,[0,76,85,94,107,118],[3,3,2,2,1,0])).astype(int)
    # Preserve each pupil, catchlight and the cat smile. Level change is confined
    # to bangs, the bridge of the nose and the outer sides of the head.
    shift=np.interp(sx-dx,[0,38,58,64,77,80,87,90,104,116,160],[-3,-3,-2,-1,-1,0,0,2,2,3,3])
    # The cheek correction must not shear the right cusp of the card smile.
    shift[(sx-dx>=79)&(sx-dx<=90)&(y-dy>=65)&(y-dy<=73)]=0
    sy=y-np.rint(scale*shift*np.clip((91-y+dy)/17,0,1)).astype(int)
    return (sy.clip(0,159)*160+sx.clip(0,159)).astype(np.int32)

def align(pic,dx=0,dy=0,amount=1):
    if amount<=0: return pic
    a=np.asarray(pic).view('uint32').reshape(-1)
    out=a[lookup(dx,dy,round(48*amount))].view('uint8').reshape(160,160,4)
    return Image.fromarray(out)

def palm(pt,dx=0):
    x,y=pt
    v=round(np.interp(y,[0,76,85,94,107,118],[3,3,2,2,1,0]))
    up=round(np.interp(x-dx,[0,38,58,64,77,80,87,90,104,116,160],[-3,-3,-2,-1,-1,0,0,2,2,3,3])*np.clip((91-y)/17,0,1))
    return x-v,y+up
