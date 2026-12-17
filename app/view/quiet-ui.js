// Glance atlases are deliberately outside the catalogue. The normal sprite
// continues to own pointer hits and the transparent PNG/WebP downloads.
const quiet=(function(atlases){
  const clock=createQuietClock(),sheets=new Map();
  const layer=$('#glance'),brush=layer.getContext('2d');
  let lastCell=-1,sleep=null,settling=false;
  function sheet(look,pose){
    const key=look+'-'+pose;
    if(!sheets.has(key)){
      const im=new Image();
      im.src=atlases[key];
      sheets.set(key,im);
      if(sheets.size>4)sheets.delete(sheets.keys().next().value);
    }
    return sheets.get(key);
  }
  function clear(){
    if(lastCell===-1)return;
    layer.hidden=true;lastCell=-1;
    delete stage.dataset.glance;
  }
  function render(look){
    const im=sheet(name,cur.id);
    if(!im.naturalWidth)return;
    const f=glanceCell(look.ms,look.direction);
    if(f===lastCell)return;
    lastCell=f;
    brush.clearRect(0,0,160,160);
    brush.drawImage(im,f%8*160,Math.floor(f/8)*160,160,160,0,0,160,160);
    if(layer.hidden){
      layer.style.left=canvas.style.left;
      layer.style.top=canvas.style.top;
      layer.hidden=false;
      stage.dataset.glance=look.direction<0?'left':'right';
    }
  }
  function available(){return free.enabled&&!paused&&!lifeBlocked()&&!clicks;}
  function idle(){
    return !sleep&&!free.active&&!free.stop&&!free.wanted&&!queue.length&&!returnPose&&
      frame>=0&&clips[cur.id].kind==='pose';
  }
  function touch(){
    settling=false;clock.touch();clear();
  }
  function finishNap(){
    const pose=sleep;
    sleep=null;delete stage.dataset.nap;
    return pose;
  }
  function interrupt(){
    touch();
    return sleep&&finishNap();
  }
  function wake(){
    const pose=interrupt();
    if(pose&&!costume){
      const frozen=paused;
      request(pose,true);
      if(frozen)pause(true);
    }
    return pose;
  }
  function tick(dt){
    if(sleep&&cur.id===sleep&&!queue.length&&!returnPose)finishNap();
    const running=available(),ready=running&&idle();
    if(ready)sheet(name,cur.id);
    // A glance replaces the sprite, never dissolves into a moving idle.
    // Wait for its contact cel before starting the 1.4 second timer.
    if(settling){
      if(running&&queue.length)return;
      settling=false;
      if(ready&&clock.look){render(clock.look);return}
    }
    const previous=clock.look;
    const action=clock.tick(dt,running,ready);
    if(clock.look&&!previous){
      joinMotion({id:cur.id});
      if(queue.length){settling=true;return}
    }
    if(clock.look)render(clock.look);else clear();
    if(action==='nap'){
      const id=napClip(name,cur.id);
      sleep=cur.id;
      stage.dataset.nap=id;
      restLife(2800);
      request(id,true,true);
      returnPose=sleep;
    }
  }
  // A pointer already resting on the page at launch does not count. Only
  // moves inside the stage are observed. Touch input still goes to the pet.
  stage.addEventListener('pointermove',e=>{
    if(e.pointerType!=='mouse'||e.buttons)return;
    const p=coords(e);
    clock.move(p.x,p.y,available()&&idle());
  },{passive:true});
  stage.addEventListener('pointerleave',clock.leave);
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){settling=false;clock.cancelLook();clock.leave();clear();}
  });
  for(const button of document.querySelectorAll('#newBeat,#auto,#reel,#tour,#home')){
    button.addEventListener('click',wake,true);
  }
  for(const event of ['pointerdown','keydown','input']){
    document.addEventListener(event,touch,{capture:true,passive:true});
  }
  return {tick,wake,interrupt,sheet,get focused(){return clock.focused},
          get looking(){return !!clock.look&&!settling},get napping(){return !!sleep}};
})(@@GLANCES@@);
