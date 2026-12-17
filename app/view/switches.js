// Pose transitions reverse on the displayed cell. Gesture releases use a
// different timeline: the original drawings may be outside the active take.
function reverseForTarget(clip,rev,frame,target){
 const origin=rev?clip.to:clip.from,destination=rev?clip.from:clip.to;
 if(target===destination)return false;
 if(target===origin)return true;
 return frame<clip.frames-1-frame;
}
function sillProgress(clip,rev,frame){
 if(clip.kind!=='transition')return clip.from==='ledge'?1:0;
 if(clip.from!=='ledge'&&clip.to!=='ledge')return 0;
 const p=Math.max(0,Math.min(1,frame/(clip.frames-1)));
 return (clip.to==='ledge')!==!!rev?p:1-p;
}
function smoothUnit(u){
 u=Math.max(0,Math.min(1,u));
 return u*u*(3-2*u);
}
function releaseCells(c,cell){
 const count=c.linger?.cells??c.frames,next=c.releaseNext;
 if(!Array.isArray(next)||next.length!==count)return null;
 const cells=[cell];
 // Bound the walk even for a damaged or mismatched local motion pack.
 while(cell!==0&&cell!==c.frames-1){
   cell=next[cell];
   if(!Number.isInteger(cell)||cell<0||cell>=count||cells.length>=count)return null;
   cells.push(cell);
 }
 return cells;
}
function exitPlan(c,f,track,fps){
 const length=track?.length??c.frames;
 if(f<0||f>=length)return null;
 const cell=track?.[f]??f;
 if(cell===0||cell===c.frames-1)return null;
 let cells=releaseCells(c,cell),frames;
 if(!cells){
   // Older sheets can run the selected take to the nearer endpoint.
   // Stay on that take so extended expression cells also work offline.
   const end=f<length-1-f?0:length-1;
   frames=Array.from({length:Math.abs(end-f)+1},(_,i)=>f+i*Math.sign(end-f));
   cells=track?frames.map(i=>track[i]):frames;
 }else if(track){
   // Keep the scrubber on the take. Some release cells belong to another
   // variation, so leave its time alone until the next shared drawing.
   let time=f;
   frames=cells.map((id,i)=>{
     const next=i?track.indexOf(id):f;
     if(next>=0)time=next;
     return time;
   });
 }else frames=cells;
 const skip=cells.some((id,i)=>i&&Math.abs(id-cells[i-1])>1);
 const n=cells.length;
 const duration=Math.max(Math.ceil(n/1.5),Math.min(n,Math.round(fps*.6)));
 return {cells,frames,skip,duration,spent:0,cursor:0};
}
function exitCursor(plan){
 return Math.min(plan.cells.length-1,Math.floor(plan.spent*plan.cells.length/plan.duration));
}
let closing=null,projection=[0,0,1];
function finishGesture(){
 const c=clips[cur.id],plan=exitPlan(c,frame,take,DATA.fps);
 if(!plan)return false;
 // Freeze a walk where interrupted. A skipped arc or a flight still lands
 // at its launch point, independently of the single unmodified sprite cel.
 walk0=walk1=shift;depth0=depth1=height;
 if(plan.skip&&(projection[0]||projection[1]||projection[2]!==1)){
   plan.projection=projection;
   plan.duration=Math.max(plan.duration,Math.round(.45*DATA.fps));
 }
 if(plan.skip&&c.air&&flightPosition){
   plan.flight=flightPosition;
   plan.duration=Math.max(plan.duration,Math.round(.9*DATA.fps));
 }
 elapsed=frame;closing=plan;
 return true;
}
function advanceFrame(amount){
 if(!closing){elapsed+=amount;return}
 closing.spent+=amount;
 const cursor=exitCursor(closing);
 closing.changed=cursor!==closing.cursor||!!(closing.projection||closing.flight);
 closing.cursor=cursor;
 const extra=closing.spent-closing.duration;
 elapsed=extra>=0?totalFrames()+extra:closing.frames[cursor];
}
function joinMotion(node){
 const c=clips[cur.id],target=clips[node.id].from;
 const transition=c.kind==='transition'&&elapsed<totalFrames();
 if(transition&&reverseForTarget(c,cur.rev,Math.floor(elapsed),target)){
   // Mirror the displayed frame. Mirroring the fractional time skips one cell.
   elapsed=Math.max(0,totalFrames()-1-Math.floor(elapsed));
   cur={id:cur.id,rev:!cur.rev};frame=-1;
   draw();
 }
 queue=[...route(to(),target),node];
 if(!transition){
   const immediate=node.at||elapsed>=totalFrames();
   if(immediate||(!closing&&!finishGesture()))return start(queue.shift());
 }
 // Retarget an in-progress release, keeping its original deadline. Only
 // the last request survives, even when the next atlas is still loading.
 mark();getImage(queue[0].id);
}
if(typeof module!=='undefined'&&module.exports)
 module.exports={reverseForTarget,sillProgress,smoothUnit,releaseCells,exitPlan,exitCursor};
