"""Encode the lossless WebP patches shared by the twelve offline downloads."""
import base64, io, struct
from PIL import Image,ImageChops
from build import at

def u24(n):
    return int(n).to_bytes(3,'little')

def export_set(path,clip):
    with Image.open(path) as src:
        sheet=src.convert('RGBA')
    images=[at(sheet,i,clip['cols']) for i in range(clip['linger']['cells'])]
    images.append(Image.new('RGBA',(160,160)))
    offsets=[0]
    blob=bytearray()
    keys={}
    seq=[]
    for track in clip['linger']['tracks']:
        last=-1;row=[]
        for i,cell in enumerate(track):
            pair=(last,cell)
            if pair not in keys:
                # For same-alpha frames include changes to the RGB channels, too.
                delta=ImageChops.difference(images[last],images[cell])
                r=delta.getbbox(alpha_only=False)
                if r is None:
                    keys[pair]=-1
                else:
                    left,top,x,y=r
                    left&=~1;top&=~1
                    f=io.BytesIO()
                    images[cell].crop((left,top,x,y)).save(f,'WEBP',lossless=True,method=1)
                    raw=f.getvalue()[12:]
                    assert raw[:4]==b'VP8L'
                    data=b''.join(map(u24,(left//2,top//2,x-left-1,y-top-1,0)))+b'\x02'+raw
                    keys[pair]=len(offsets)-1
                    blob.extend(b'ANMF'+struct.pack('<I',len(data))+data)
                    offsets.append(len(blob))
            k=keys[pair]
            if k>=0:
                row.extend([k,i])
            last=cell
        row.append(len(track))
        seq.append(row)
    header=b'VP8X'+struct.pack('<I',10)+b'\x12\0\0\0'+u24(159)*2+b'ANIM'+struct.pack('<I',6)+bytes(6)
    return [base64.b64encode(v).decode('ascii') for v in (header,blob)]+[offsets,seq]
