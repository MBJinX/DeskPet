const fs=require('node:fs'),zlib=require('node:zlib'),W=1254;
const data=k=>new Uint32Array(fs.readFileSync(k+'.bgra').buffer)
const hex=p=>('000000'+(p&0xffffff).toString(16)).slice(-6)
function chunk(name,buf){
 const b=Buffer.alloc(buf.length+12)
 b.writeUInt32BE(buf.length,0); b.write(name,4);buf.copy(b,8);
 b.writeUInt32BE(zlib.crc32(b.subarray(4,-4)),b.length-4);return b
}
function png(name,im,w,h=w){
 const head=Buffer.alloc(13)
 head.writeUInt32BE(w,0);head.writeUInt32BE(h,4);head[8]=8; head[9]=6;
 const pixels=Buffer.alloc((4*w+1)*h);
 for(let i=0,b=0;i<w*h;i++){
  if(i%w===0)b++
  let c=im[i]
  pixels[b++]=(c>>16)&255;pixels[b++]=(c>>8)&255;pixels[b++]=c&255;pixels[b++]=c>>>24
 }
 fs.writeFileSync(name,Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',head),chunk('IDAT',zlib.deflateSync(pixels,{level:9})),chunk('IEND',Buffer.alloc(0))]))
}
function boxes(k,source,save=false){
 const xcut={A:599,B:621,C:627,D:627,E:613}[k],ycut=627
 let ret=[]
 for(let n=0;n<4;n++){
  let x1=n%2?xcut:0,x2=n%2?W:xcut,y1=n<2?0:ycut,y2=n<2?ycut:W, id=k+(n+1)
  let w=x2-x1,h=y2-y1,p=new Uint32Array(w*h),l=w,r=0,t=h,b=0
  for(let y=0;y<h;y++){
   p.set(source.subarray((y1+y)*W+x1,(y1+y)*W+x2),y*w)
   for(let x=0;x<w;x++){
    if((p[y*w+x]>>>24)>95){l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y)}
   }
  }
  if(save) png('../jinx-picks/png/'+id+'.png',p,w,h)
  console.log(id,l,r,t,b,'border',Math.min(l,t,w-r-1,h-b-1))
  ret.push({id,w,h,p,l,r,t,b})
 }
 return ret
}
module.exports={data,png,hex,boxes}
