const {data,png,hex,boxes}=require('./io.cjs')
const palettes={
 A:'081646 005ed7 003995 00a4fa 3df3ff ffe3d9 ff889b f54a60 cb243e 770a32 ecb5b8 ffdc3a fff9b8 7b2c20 ffffff',
 B:'090d46 003997 005ecc 00aaf5 78faff ffe3d8 ffb8ba 9d1247 ff5984 b75468 ffffff e72e6b',
 C:'1faaff 166ad1 144e9b 68ecff ffdacb ffa39b 081539 293968 2b407f 48559e 2c1d34 140e24 f78909 ffbc12 1c2345 662252 c03b85 95504a fbb98b 4a252d 432849 3bdcfc ffffff ada6b6 ddd3dc c45366 7e90b8',
 D:'006fff 0b0e36 ffcdbb 00e8ff 013594 c43379 ffd147 2b2240 832054 584d70 ffffff f94897 790747 ffa8c6 ff92a2 7795d9 f6567c ed247a 827ba4 390d32 482f50',
 E:'120e36 086eff ffcdb9 00efff 042f83 ffd331 a82367 423a59 f02675 ffcd98 5f5375 914e43 ffffff 5d82c9 2b1e40'
}
function split(c){return [(c>>16)&255,(c>>8)&255,c&255]}
function convert({id,w,h,p,l,r,t,b},sz=72,ofsX=0,ofsY=0){
 const out=new Uint32Array(6400)
 const family=id[0],colors=palettes[family].split(' ').map(s=>parseInt(s,16)),rgb=colors.map(split)
 const ratio=Math.max(r-l+1,b-t+1)/sz
 const xmid=(l+r)/2+ofsX*ratio,ymid=(t+b)/2+ofsY*ratio
 const lookup=new Map()
 function best(c){
  const key=c&0xfcfcfc
  if(lookup.has(key))return lookup.get(key)
  let [r,g,b]=split(c)
  let win=0,err=Infinity
  for(let n=0;n<rgb.length;n++){
   let [R,G,B]=rgb[n],d=(r-R)**2+1.1*(g-G)**2+.93*(b-B)**2
   if(d<err){win=n;err=d}
  }
  lookup.set(key,win)
  return win
 }
 const votes=new Float64Array(colors.length)
 for(let y=0;y<80;y++)for(let x=0;x<80;x++){
  let ix=xmid+(x-39.5)*ratio,iy=ymid+(y-39.5)*ratio
  let weight=0,alpha=0
  votes.fill(0)
  for(let v=Math.ceil(iy-.55*ratio);v<=iy+.55*ratio;v++)for(let u=Math.ceil(ix-.55*ratio);u<=ix+.55*ratio;u++){
   let c=(u>=0&&u<w&&v>=0&&v<h)?p[w*v+u]:0
   const f=Math.exp(-4.1*((u-ix)**2+(v-iy)**2)/(ratio*ratio))
   weight+=f
   const a=(c>>>24)/255
   alpha+=f*a
   if(a>.28)votes[best(c)]+=f*a
  }
  if(alpha<weight*.419)continue
  let win=0,max=0
  for(let n=0;n<votes.length;n++){
    const [r,g,b]=rgb[n],value=votes[n]*((r+g+b<190)?1.14:(r+g+b>=750)?1.23:1)
    if(value>max){win=n;max=value}
  }
  out[x+y*80]=0xff000000|colors[win]
 }
 const glyphs={
  B1:[[39,46,'b55555b','5bbbbb5']],
  B3:[[40,52,'b5555b','5bbbb5']],
  B4:[[28,45,'5bb5','b66b','b66b','5bb5']],
  C1:[[33,39,'p444444','4ppp44p','4444pp4']],
  A4:[[60,43,'555','555','555','555','555']],
  C2:[[33,49,'   6m6   ','  3lm03  ',' 3llm003 ','m33lml33m','3ll3m3003','3lllm0003',' 3llm003 ','  3lm03  ','   3m3   '],[36,44,'4pp4','p55p','4pp4']],
  C3:[[38,36,'ppp444','p55ppp','p5555p','p5555p','4p55p4','44pp44']],
  C4:[[35,40,'444444p','p44p4p4','4pp4p44'],[32,48,'iiiiiib','ibiiiii','iiibibi','iiiibii']],
  D1:[[39,33,'2222221','1221212','2112122'],[43,25,'1ccaac11','1ccaaca1','acccccaa','ahhahah1','2hhhhaa1','2ahhha24','22hh222e'],[32,28,'11caac2','1ccaac2','accccc2','aahhahh','aahhhah','2ahhhh2']],
  D2:[[62,22,'...1...','..161..','.11611.','16a6a61','.16a61.','..161..','...1...'],[46,24,'11122','22212'],[37,34,'211112','1gggg1','21gg12','221122'],[33,27,'caac1','caacc','ccccc']],
  D3:[[44,20,'111'],[40,30,'222112','211gg1','1gggg1','1gggg1','21gg12','221122']],
  D4:[[42,18,'1111'],[37,30,'222bbb222','22bdddb22','2bdaaddb2','bddaadddb','bdddddddb','bdddddddb','2bdddddb2','22bdddb22','222bbb211']],
  E1:[[46,29,'0000022','00cc002','00cc002','2000000','2000000','2000000','2000000','2088800','2088800','2288822'],[41,39,'22222202','02222202','00222002','20000022']],
  E3:[[39,52,'999999009','009999009','009990999','009000999','999999999']]
 }
 for(const [x,y,...rows] of glyphs[id]||[])rows.forEach((row,dy)=>[...row].forEach((ch,dx)=>{if(ch!==' ')out[x+dx+80*(y+dy)]=ch==='.'?0:0xff000000|colors[parseInt(ch,36)]}))
 return out
}
const K=3,gap=8,a=80*K+gap,board=new Uint32Array(4*a*5*a).fill(0xfffbfbfe)
const settings={}
for(const [j,k] of [...'ABCDE'].entries()){
 for(const [i,box] of boxes(k,data(k)).entries()){
  let im=convert(box,...(settings[box.id]||[72]))
  png('../jinx-picks/80px/'+box.id+'.png',im,80)
  for(let y=0;y<80*K;y++)for(let x=0;x<80*K;x++){
    const idx=i*a+x+4+(j*a+y+4)*(a*4)
    board[idx]=im[(x/K|0)+80*(y/K|0)]||board[idx]
  }
 }
}
png('detail.png',board,4*a,5*a)

