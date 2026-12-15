from motion import SWAP_N,swap
from collection import HOME,LABEL
CLIPS={f'{a}-{b}':('星环换装 · '+LABEL[b],SWAP_N,HOME[a],HOME[b],'transition') for a in HOME for b in HOME if a!=b}
PICK={k:.44 for k in CLIPS}
def frames(key):
    a,b=key.split('-')
    for i in range(SWAP_N):yield swap(a,b,i)
