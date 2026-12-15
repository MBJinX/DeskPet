const fs = require('node:fs');
const {data,png,hex}=require('../../jinx-picks-work/io.cjs');
const src = fs.readFileSync('../../jinx-picks-work/px.cjs','utf8')
const palettes={}
const cvt=new Function('palettes',src.slice(src.indexOf('function split'),src.indexOf(' const glyphs=')).replaceAll('39.5','79.5').replaceAll('6400','25600').replaceAll('80','160').replace('79.5','79.5').replace('1.14:', '1.10:')+' return out\n}\nreturn convert')(palettes)
const names=fs.readdirSync('.').filter(q=>q.endsWith('.bgra')).sort().map(f=>f.slice(0,-5))
const w=1254, h=w
function sq(x){return x*x}
function err(a,b){return sq((a>>16)-(b>>16))+sq((a>>8&255)-(b>>8&255))+sq((a&255)-(b&255))}
function getPalette(p){
 const bins=new Map()
 let x0=w,x1=0,y0=h,y1=0
 for(let j=0;j<p.length;j++){
  let a=p[j]>>>24
  if(a<128)continue
  let x=j%w,y=j/w|0
  x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1)
  if(a<245||j%3)continue
  let c=p[j]&0xffffff, id=c&0xf8f8f8
  let bin=bins.get(id)
  if(!bin){bin=[0,0,0,0];bins.set(id,bin)}
  bin[0]++;bin[1]+=c>>16;bin[2]+=c>>8&255;bin[3]+=c&255
 }
 const top=[...bins.values()].sort((a,b)=>b[0]-a[0])
 const win=[]
 for(let [k,r,g,b] of top){
  let c=Math.round(r/k)<<16 | Math.round(g/k)<<8 | Math.round(b/k)
  if(k<40||win.length>44)break
  if(win.every(m=>err(m,c)>29*29))win.push(c)
 }
 console.log(x0,y0,x1,y1,win.length)
 return win.map(hex).join(' ')
}
const variants=names.map((name,i)=>{
 const p=data(name),id=String(i)
 palettes[id]=getPalette(p)
 return {name,id,p,w,h,l:0,r:w-1,t:0,b:h-1}
})

const files=['classic','elf','heartseeker','star','crimson','firecracker']
const board=new Uint32Array(480*320)
for(let i=0;i<variants.length;i++){
 let o=cvt(variants[i],152,0,0)
 png('../../../tools/jinx-desktop/standing/'+variants[i].name+'.png',o,160)
 for(let y=0;y<160;y++)for(let x=0;x<160;x++)board[(y+160*(i/3|0))*480+x+i%3*160]=o[y*160+x]||0xfff9f8fc
}
let out=new Uint32Array(480*320*9)
for(let y=0;y<960;y++)for(let x=0;x<1440;x++)out[y*1440+x]=board[(y/3|0)*480+(x/3|0)]
png('import.png',out,1440,960)
