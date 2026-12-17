const test=require('node:test');
const assert=require('node:assert/strict');
const {reverseForTarget,sillProgress,smoothUnit,releaseCells,exitPlan,exitCursor}=require('./switches.js');
const fps=48;
const edge={kind:'transition',frames:53,from:'cross',to:'ledge'};

test('reversals and redirects use the same displayed cell, including near the midpoint',()=>{
 for(const rev of [false,true]){
   for(let f=0;f<edge.frames;f++){
     assert.equal(reverseForTarget(edge,rev,f,rev?'ledge':'cross'),true);
     assert.equal(reverseForTarget(edge,rev,f,rev?'cross':'ledge'),false);
     assert.equal(reverseForTarget(edge,rev,f,'knees'),f<26);
     const mirror=edge.frames-1-f;
     assert(Math.abs(sillProgress(edge,rev,f)-sillProgress(edge,!rev,mirror))<1e-10);
   }
 }
});
test('the sill tracks either endpoint of every ledge transition',()=>{
 for(const pose of ['stand','seat','cross','side','knees']){
   for(const [from,to] of [[pose,'ledge'],['ledge',pose]]){
     const c={...edge,from,to};
     for(const rev of [false,true]){
       const up=(to==='ledge')!==rev;
       assert.equal(sillProgress(c,rev,0),up?0:1);
       assert.equal(sillProgress(c,rev,c.frames-1),up?1:0);
     }
   }
 }
 assert.equal(sillProgress({...edge,to:'side'},false,32),0);
 assert.equal(sillProgress({kind:'action',from:'ledge'},false,10),1);
});
test('releases follow the actual held cell, including drawings absent from this take',()=>{
 const c={frames:6,linger:{cells:10},releaseNext:[0,0,1,4,5,5,8,1,9,4]};
 const take=[0,1,2,6,6,7,3,4,5];
 const p=exitPlan(c,4,take,fps);
 assert.deepEqual(p.cells,[6,8,9,4,5]);
 assert.deepEqual(p.frames,[4,4,4,7,8]);
 assert.deepEqual(releaseCells(c,7),[7,1,0]);
 assert.equal(exitPlan(c,0,take,fps),null);
 assert.equal(exitPlan(c,take.length-1,take,fps),null);
 assert.equal(exitPlan(c,-1,take,fps),null);
});
test('a cyclic, invalid or old index falls back to original frames of the current take',()=>{
 const take=[0,1,5,5,2,3,4];
 for(const releaseNext of [undefined,[0,0],[0,0,3,2,4,5],[0,0,-1,2,4,-1],[0,0,6,2,4,6]]){
   const c={frames:5,linger:{cells:6},releaseNext};
   assert.deepEqual(exitPlan(c,2,take,fps).cells,[5,1,0]);
   assert.deepEqual(exitPlan(c,4,take,fps).cells,[2,3,4]);
 }
 assert.deepEqual(exitPlan({frames:220},7,null,fps).cells,[7,6,5,4,3,2,1,0]);
 assert.deepEqual(exitPlan({frames:220},216,null,fps).cells,[216,217,218,219]);
});
test('release speed is bounded and fractional samples visit every original drawing',()=>{
 for(const length of [2,5,18,28,29,31,84,152,260]){
   const c={frames:length+1,releaseNext:Array.from({length:length+1},(_,i)=>i===0?0:Math.min(i+1,length))};
   const p=exitPlan(c,1,null,fps);
   assert(p.cells.length/p.duration<=1.5);
   const seen=new Set();
   for(let t=0;t<=p.duration;t+=.5){
     p.spent=t;
     const i=exitCursor(p);
     assert(i>=0&&i<p.cells.length&&Number.isInteger(i));seen.add(p.cells[i]);
   }
   assert.deepEqual([...seen],p.cells);
 }
 assert.equal(smoothUnit(-1),0);
 assert.equal(smoothUnit(.5),.5);
 assert.equal(smoothUnit(2),1);
});
