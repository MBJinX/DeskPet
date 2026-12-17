// Run with Playwright and Chrome against an isolated build of the offline page.
// node app/view/switches.browser.cjs /path/to/index.html [--all] [--legacy]
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
const assert=require('node:assert/strict');

async function exercise({all,legacy}){
  const stats={directions:0,interruptions:0,indexed:0,extended:0,pixelsCompared:0,costumes:0,visits:0,naps:0};
  const halfFrame=500/DATA.fps;
  const check=(ok,description)=>{
    if(!ok)throw Error([description,name,cur.id,frame,'goal '+goal,queue.map(x=>x.id)].join(' | '));
  };
  const load=async id=>{
    await getImage(id).decode();
    if(cur.id===id)draw();
  };
  // Compare the complete RGBA buffer on every sample, even between ticks
  // drawing the same cel. Reuse only the pristine reference, never the screen.
  const reference=document.createElement('canvas');
  reference.width=reference.height=160;
  const brush=reference.getContext('2d',{willReadFrequently:true});
  const read=source=>new Uint32Array(source.getImageData(0,0,160,160).data.buffer);
  let lastImage,lastIndex,expected;
  const original=(i=atlasCell(frame),image=getImage(cur.id),cols=clips[cur.id].cols,shown=ctx)=>{
    if(image!==lastImage||i!==lastIndex){
      brush.clearRect(0,0,160,160);
      brush.drawImage(image,i%cols*160,Math.floor(i/cols)*160,160,160,0,0,160,160);
      lastImage=image;lastIndex=i;expected=read(brush);
    }
    const rendered=read(shown);
    for(let k=0;k<rendered.length;k++)if(rendered[k]!==expected[k])check(false,'non-original pixel '+k+' in cell '+i);
    stats.pixelsCompared+=rendered.length;
  };
  const advance=async(ms=halfFrame)=>{
    if(!getImage(cur.id).naturalWidth)await load(cur.id);
    tick(previous+ms);
    if(frame<0)await load(cur.id);
    original();
  };
  const reach=async(id,look=name)=>{
    for(let step=0;step<1200;step++){
      if(name===look&&cur.id===id&&!queue.length&&!closing&&!costume){
        await load(id);return;
      }
      await advance(closing||clips[cur.id].kind==='transition'?halfFrame:84);
    }
    check(false,'did not reach '+look+'/'+id);
  };
  const put=async(id,at,rev=false)=>{
    returnPose=null;queue=[];restLife();pause(false);visits.stop();left(0,0);
    const c=clips[id];
    selectedPose=rev?c.from:c.to;
    goal=c.kind==='transition'?selectedPose:id;
    start({id,rev});
    await load(id);
    elapsed=at;draw();
  };
  const same=()=>{
    const was=read(ctx);
    return ()=>{
      draw();
      original();
      const now=read(ctx);
      check(now.every((px,i)=>px===was[i]),'changed pixels while accepting the request');
    };
  };
  const sample=new Set(['stand','seat','ledge','nap','card-doze','doze','cheeks','hello','tea','card-kick',
    'skyhop','jump-up','spring','ride','parachute','profile-left','shoulder','lift','card-beaming']);
  free.enabled=false;
  for(const look of order){
    choose(look);
    const ids=Object.keys(clips),poses=ids.filter(k=>clips[k].kind==='pose');
    check(poses.length===5,'pose count');
    for(const from of poses)for(const toPose of poses){
      if(from===toPose)continue;
      const path=route(from,toPose);
      check(path.length===1,'indirect route '+from+' to '+toPose);
      const [{id,rev}]=path,third=poses.find(k=>k!==from&&k!==toPose);
      await put(id,5.91,rev);
      const unchanged=same();
      request(from);unchanged();
      check(to()===from&&queue.length===1,'reverse');
      request(toPose);unchanged();
      request(third);unchanged();
      check(to()===from&&queue.length===2&&queue[0].id===route(from,third)[0].id,'wrong early redirect');
      await reach(third);
      await put(id,clips[id].frames-5.3,rev);
      request(third);
      check(to()===toPose&&queue[0].id===route(toPose,third)[0].id,'wrong late redirect');
      await reach(third);
      check(sill.hidden===(third!=='ledge'),'sill left in wrong state');
      stats.directions++;
    }
    for(const id of ids){
      const c=clips[id];
      if(c.kind==='transition'||(!all&&!sample.has(id)))continue;
      if(legacy)delete c.releaseNext;
      else check(c.releaseNext?.length===(c.linger?.cells??c.frames),'unindexed clip '+id);
      const dest=poses.find(k=>k!==c.from),next=ids.find(k=>k!==id&&clips[k].kind==='action'&&clips[k].from===c.from);
      await put(id,Math.floor(c.frames*.4)+.6);
      if(c.linger){
        // Force interruption on a nonstandard cell from a variable hold.
        if(!take.some(i=>i>=c.frames)){
          takeIndex=c.linger.tracks.length-1;take=c.linger.tracks[takeIndex];
        }
        elapsed=take.findLastIndex(i=>i>=c.frames)+.5;frame=-1;draw();
        check(atlasCell(frame)>=c.frames,'ordinary frame instead of an extended hold');
        stats.extended++;
      }
      const unchanged=same(),x=shift,y=height,first=atlasCell(frame);
      request(dest);unchanged();
      const release=closing;
      check(release&&release.cells[0]===first,'wrong release cell');
      check(release.cells.length/release.duration<=1.5,'release ran too fast');
      check([0,c.frames-1].includes(release.cells.at(-1)),'no contact frame');
      if(c.releaseNext){
        check(release.cells.every((cell,i,path)=>!i||c.releaseNext[path[i-1]]===cell),'wrong release path');
        stats.indexed++;
      }
      request(skin.home);request(next);unchanged();
      check(closing===release&&queue.length===1&&queue[0].id===next,'lost release or stale request');
      let old=flightPosition;
      let cursor=0;
      for(let j=0;j<release.duration*2+3&&closing;j++){
        await advance();
        if(closing){
          check(closing.cursor>=cursor&&closing.cursor<=cursor+1,'skipped release cell');
          cursor=closing.cursor;
          check(atlasCell(frame)===release.cells[cursor],'scrubber displaced release cell');
        }
        check(shift===x&&height===y,'walk moved after cancellation');
        if(old&&flightPosition)check(Math.hypot(old[0]-flightPosition[0],old[1]-flightPosition[1])<90,'flight jumped');
        old=flightPosition;
      }
      check(cursor===release.cells.length-1&&cur.id===next&&!closing,'missed release deadline');
      stats.interruptions++;
    }
    await put('cross-edge',8.8);
    const target=later(look);
    edgePin=true;changeCostume(target);
    check(cur.rev&&queue.at(-1).id==='@swap','swap ignored nearest endpoint');
    await reach('ledge',target);
    check(edgePin&&!sill.hidden,'swap lost sill');
    edgePin=false;
    stats.costumes++;
  }
  choose('classic');
  for(const [a,b] of [['tea','hello'],['sit-down','cross']]){
    await put(a,clips[a].frames-2);
    await load(b);
    request(b);await advance(21);
    check(frame===totalFrames()-1,'not on the final frame');
    toggle();toggle();await advance(21);
    check(cur.id===b,'pause at the contact frame restarted the previous clip');
  }
  await put('shoulder',122);
  changeCostume('clove');
  check(closing&&closing.cells[0]===122&&!costume.speed,'cannon jump or costume rush');
  await reach('stand','clove');
  stats.costumes++;
  choose('classic');
  await put('cheeks',86);
  const smile=clips.cheeks.smileLink[atlasCell(frame)];
  playMood('beaming');
  check(smile&&cur.id==='beaming'&&elapsed===smile&&!closing,'lost matched smile');
  await put('stand',54);
  drag={moved:true};request('lift');left(32,4);
  check(closing&&goal==='lift'&&shift===32,'drag did not carry the active gesture');
  drag=null;request('stand');
  check(queue.every(node=>node.id!=='lift'),'short drag did not cancel lift');
  await reach('stand');
  drag={moved:true};request('lift');
  await reach('lift');
  elapsed=46;draw();
  drag=null;request('stand');
  check(closing?.cells[0]===46,'dropping skipped the lift release');
  await reach('stand');
  free.enabled=true;
  await put('ledge',32);
  const glance=quiet.sheet(name,'ledge'),layer=$('#glance');
  await glance.decode();
  const box=canvas.getBoundingClientRect();
  stage.dispatchEvent(new PointerEvent('pointermove',{
    pointerType:'mouse',clientX:box.x+box.width*.25,clientY:box.y+box.height*.5
  }));
  quiet.tick(350);
  check(closing&&layer.hidden,'glance interrupted swinging feet');
  await reach('ledge');
  check(quiet.looking&&frame===0&&!layer.hidden,'glance missed its starting pose');
  for(let i=0;i<16;i++){
    check(getComputedStyle(canvas).opacity==='0','sprite crossfaded with glance');
    original(i,glance,8,layer.getContext('2d'));
    quiet.tick(1400/16);
  }
  check(layer.hidden&&getComputedStyle(canvas).opacity==='1','glance did not cleanly exit');
  for(const [look,pose,nap] of [['classic','side','nap'],['chunky','cross','doze'],['clove','ledge','card-doze']]){
    choose(look);free.enabled=true;
    await put(pose,24);
    quiet.tick(180001);
    await reach(nap);
    check(quiet.napping&&returnPose===pose,'nap destination lost');
    elapsed=100;draw();
    request('cross');
    check(closing&&!quiet.napping&&queue.length<=2,'wake inserted an old pose');
    await reach('cross');
    free.enabled=false;
    stats.naps++;
  }
  for(const [pose,action] of [['cross','bubble'],['ledge','card-laugh']]){
    choose('classic');await put(action,54);
    $('#visitNow').click();
    check(visits.active&&!visits.ready&&closing,'guest cut into action');
    await reach(pose);
    for(let n=0;n<200&&!visits.ready;n++){
      await new Promise(r=>setTimeout(r,12));await advance(20);
    }
    check(visits.ready,'guest sheets did not load');
    const hostFrame=frame;
    await advance();
    check(frame===hostFrame,'idle loop advanced behind guest animation');
    visits.tick(5000);visits.tick(5100);
    check(!visits.active&&cur.id===pose&&selectedPose===pose,'visit failed to restore host');
    stats.visits++;
  }
  return stats;
}

(async()=>{
  const [file,...options]=process.argv.slice(2);
  if(!file)throw Error('Provide an offline player .html path');
  const browser=await chromium.launch({headless:true,channel:'chrome'});
  try{
    const page=await browser.newPage({viewport:{width:1366,height:900}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    // Only the test controls time. Atlas decode and local file loads stay real.
    await page.addInitScript(()=>{window.requestAnimationFrame=()=>0});
    await page.goto(pathToFileURL(resolve(file)).href);
    const stats=await page.evaluate(exercise,{all:options.includes('--all'),legacy:options.includes('--legacy')});
    assert.deepEqual(errors,[]);
    console.log(stats);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
