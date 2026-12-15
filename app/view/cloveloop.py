"""Three simultaneous 48 fps takes, placed on a clean flat surface."""
from preview import ROOT,clip,cel,save_webp,Image
def strip():
    for frame in range(288):
        board=Image.new('RGB',(426,178),'#f2eeff')
        for slot,(key,offset) in enumerate((('stand',0),('beaming',124),('butterfly',87))):
            pos=min(clip('clove',key)['frames']-1,(frame+offset)%288)
            layer=cel('clove',key,pos)
            board.paste(layer,(-10+141*slot,9),layer)
        yield board.resize((852,356),Image.Resampling.NEAREST)
if __name__=='__main__':
    out=ROOT/'proof';out.mkdir(exist_ok=True)
    save_webp(out/'Clove小表情.webp',288,strip())
