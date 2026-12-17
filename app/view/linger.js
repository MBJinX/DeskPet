// A take is fixed for the entire performance, including paused frames and seeks.
// Different poses of the same expression share a duration history.
const lastTakes=new Map();
let take=null,takeIndex=-1;
function totalFrames(){return take?.length??clips[cur.id].frames}
function atlasCell(f){
 const c=clips[cur.id];
 if(closing&&f===frame)return closing.cells[closing.cursor];
 return take?.[f]??(cur.rev?c.frames-1-f:f)
}
function stayLength(c,track){
 return c.linger.stop-c.linger.start+track.length-c.frames
}
function staySeconds(c,track){return (stayLength(c,track)/DATA.fps).toFixed(1)}
function rollTake(){
 const c=clips[cur.id],area=$('#holdTime'),replay=$('#replayButton');
 take=null;takeIndex=-1;
 if(c.linger){
   const kind=cur.id.split('-').at(-1),prior=lastTakes.get(kind),tracks=c.linger.tracks;
   const choices=tracks.map((_,i)=>i).filter(i=>prior==null?i>=3&&i<=9:Math.abs(i-prior)>=3);
   takeIndex=choices[Math.floor(Math.random()*choices.length)]??Math.floor(Math.random()*tracks.length);
   lastTakes.set(kind,takeIndex);take=tracks[takeIndex];
   area.querySelector('span').textContent='停留 '+staySeconds(c,take)+' 秒';
   area.title='按原速计算的停留时间。重播会换一个时长。';
 }
 area.hidden=!take;
 replay.title=take?'重播，换个停留时长':'重播当前片段';
 $('#seek').max=totalFrames()-1
}
function restartTake(){
 closing=null;swooshStep=0;elapsed=0;frame=-1;rollTake()
}
// Reassemble the selected lossless WebP from shared change rectangles.
// Timestamps are rounded at absolute frame boundaries to prevent drift.
function timedWebp(patches,index){
 const [prefix,content,offsets,rows]=patches;
 const unpack=s=>Uint8Array.from(atob(s),ch=>ch.charCodeAt(0));
 const row=rows[index],bits=unpack(content),head=unpack(prefix);
 const parts=[new Uint8Array([82,73,70,70,0,0,0,0,87,69,66,80]),head];
 let bytes=4+head.length;
 for(let j=0;j<row.length-1;j+=2){
    const id=row[j],chunk=bits.slice(offsets[id],offsets[id+1]);
    const stop=row[j+3]??row.at(-1);
    const span=Math.round(stop*1000/DATA.fps)-Math.round(row[j+1]*1000/DATA.fps);
    chunk[20]=span&255;chunk[21]=(span>>8)&255;chunk[22]=(span>>16)&255;
    bytes+=chunk.length;parts.push(chunk);
 }
 new DataView(parts[0].buffer).setUint32(4,bytes,true);
 return new Blob(parts,{type:'image/webp'})
}
