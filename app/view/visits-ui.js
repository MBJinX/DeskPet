// Visits and the poppable bubbles live on their own transparent layer.
// The original player still owns poses, touch gestures and all downloads.
const visits=(function(scenes,art){
  const planner=createVisitPlanner(scenes,order);
  const layer=$('#visitors'), brush=layer.getContext('2d');
  const trigger=$('#visitNow'), choice=$('#visitFriend'), toggle=$('#visitToggle');
  const bubbles=createFloatingBubbles();
  const preference='jinx.visits.26';
  let enabled=true,visit=null,bubbleFrame=-1,returning=[];
  try{enabled=localStorage.getItem(preference)!=='off'}catch{}
  toggle.setAttribute('aria-pressed',enabled);
  toggle.onclick=()=>{
    enabled=!enabled;
    toggle.setAttribute('aria-pressed',enabled);
    try{localStorage.setItem(preference,enabled?'on':'off')}catch{}
    if(!enabled)stop();
  };
  choice.onchange=()=>{
    const friend=choice.value;
    $('#invite img').src=ASSETS[friend+'/'+DATA.skins[friend].home].face;
    trigger.title='请'+lookTitle(friend)+'来串门';
  };
  function choose(host){
    bubbles.reset();layer.hidden=true;
    choice.replaceChildren();
    for(const key of order)if(host!==key)choice.add(new Option(lookTitle(key),key));
    choice.value=planner.favorite(host);
    choice.onchange();
  }

  const icons={};
  for(const [key,uri] of Object.entries(art)){
    icons[key]=new Image();
    icons[key].src=uri;
  }
  brush.imageSmoothingEnabled=false;
  function stamp(key,x,y,size,flip=false){
    const im=icons[key];
    if(!im.naturalWidth)return;
    brush.save();brush.translate(Math.round(x),Math.round(y));
    if(flip)brush.scale(-1,1);
    const a=-Math.floor(size/2);
    brush.drawImage(im,a,a,size,size);
    brush.restore();
  }
  function preload(v,look,id){
    const key=look+'/'+id;
    if(v.sheets.has(key))return;
    const im=new Image();
    v.sheets.set(key,im);
    loadMotion(key).then(data=>{
      if(visit!==v)return;
      im.src=data.atlas;
      return im.decode();
    }).catch(()=>{if(visit===v){stop();errorPanel.hidden=false;}});
  }
  // Use the same transition graph as the catalogue. A part can begin or end
  // in any of the five seated/standing poses, and each leg uses the real cels.
  function makeTrack(v,look,guest){
    const {scene,anchor}=v;
    const {home,clips:catalog}=DATA.skins[look];
    const role=guest?scene.guest:scene.host;
    const side=anchor.x>160?-1:1,mirror=guest&&side>0;
    const track=[];
    function add(id,a,b,rev=false){
      track.push({id,a,b,rev});
      if(id==='@glance')v.sheets.set(look+'/'+id,quiet.sheet(look,'ledge'));
      else preload(v,look,id);
    }
    function bridge(from,to,a,b){
      const path=route(from,to,catalog);
      if(!path.length)return add(to,a,b);
      const duration=(b-a)/path.length;
      path.forEach(({id,rev},i)=>add(id,a+i*duration,a+(i+1)*duration,rev));
    }
    const moving=guest||Math.abs(anchor.x-(160-70*side))>12;
    const walking=dir=>!moving?home:look==='chunky'?'bounce':dir>0?'walk-right':'walk-left';
    if(scene.motion==='still'){
      if(guest){
        add('tilt',0,960);
        add(walking(1),960,1880);
        bridge(home,'ledge',1880,2500);
        add(role,2500,3870);
        add('@glance',3870,5270);
        add('ledge',5270,6690);
        add(role,6690,8180);
        bridge('ledge',home,8180,8850);
        add(walking(-1),8850,10000);
      }else{
        add(role,810,3360);
        add('@glance',3360,4760);
        add('ledge',4760,5790);
        add('card-kick',5790,7290);
        add(role,7290,9340);
      }
    }else{
      if(guest)add('tilt',0,1080);
      else bridge(selectedPose,home,410,1080);
      const dir=guest?1:-side;
      add(walking(dir),1080,2270);
      if(scene.id==='moth'&&guest){
        // Clove's own drawing contains the first part of the flight.
        add(role,2270,4830);
        add('beaming',4830,7440);
      }else{
        const first=scene.id==='moth'?4040:guest?2780:2980;
        bridge(home,catalog[role].from,2270,first);
        add(role,first,6890);
        bridge(catalog[role].to,home,6890,7440);
      }
      add('hello',7440,8660);
      add(walking(-dir),8660,guest?10000:9380);
      if(!guest)bridge(home,selectedPose,9380,9970);
    }
    return (p,t)=>{
      const part=track.find(k=>t>=k.a&&t<k.b);
      if(!part){
        brush.drawImage(canvas,Math.round(p.x)-80,Math.round(p.y)-80);
        return;
      }
      const u=(t-part.a)/(part.b-part.a);
      const lean=part.id==='tilt'?-.12*side*Math.sin(u*Math.PI):0;
      const sample=part.id==='@glance'?glanceCell(u*1400,guest?-side:side,mirror):
                   part.id==='ledge'&&scene.motion==='still'?0:part.rev?1-u:u;
      actor(look,part.id,p,sample,mirror,lean);
    };
  }
  function actor(look,id,p,progress,mirror=false,lean=0){
    const meta=id==='@glance'?{cols:8}:DATA.skins[look].clips[id];
    const im=visit.sheets.get(look+'/'+id);
    if(!im?.naturalWidth)return;
    const f=id==='@glance'?progress:Math.round(Math.max(0,Math.min(1,progress))*(meta.frames-1));
    const size=Math.round(p.size),origin=-Math.floor(size/2);
    brush.save();
    brush.translate(Math.round(p.x),Math.round(p.y));
    if(lean)brush.rotate(lean);
    if(mirror)brush.scale(-1,1);
    brush.drawImage(im,f%meta.cols*160,Math.floor(f/meta.cols)*160,160,160,origin,origin,size,size);
    brush.restore();
  }
  function shadow(x,y,w){
    brush.fillStyle='#a7546b52';
    brush.fillRect(Math.round(x-w*.5),Math.round(y),w,4);
    brush.fillRect(Math.round(x-w*.42),Math.round(y-1),Math.floor(w*.84),6);
  }
  function spark(x,y,u){
    if(u<0||u>1)return;
    for(let n=0;n<6;n++){
      const a=n*Math.PI/3+.14,r=8+13*u;
      const size=Math.ceil(9*(1-u));
      stamp('spark',x+Math.cos(a)*r,y+Math.sin(a)*r+9*u*u,size);
    }
  }
  function exchange(scene,u,h,g,side){
    if(u<0||u>1)return;
    const mid=(h.x+g.x)/2;
    const wave=Math.sin(u*Math.PI*2);
    const appear=Math.min(1,u*9,(1-u)*8);
    const id=scene.icon;
    if(scene.motion==='flutter'){
      if(id==='snow'){
        for(let i=0;i<11;i++){
          const v=(u*1.45+i/11)%1;
          const x=mid-114+(i*67)%228+9*Math.sin(v*7);
          stamp(id,x,18+152*v,Math.ceil((12+i%3*4)*appear*Math.sin(v*Math.PI)));
        }
      }else{
        const v=Math.min(1,u*1.55),path=v*v*(3-2*v);
        // The atlas butterfly leaves the raised hand around 90% of its
        // take. Pick it up there, then settle just above the host's hair.
        const origin=g.x-51*side;
        const x=origin+(h.x+3*side-origin)*path+5*Math.sin(4*Math.PI*v);
        const y=58-16*path-15*Math.sin(v*Math.PI)+3*Math.sin(8*Math.PI*v)+wave;
        for(let n=1;n<=3;n++)stamp('spark',x+side*(10+n*7),y+4*Math.sin(v*18+n)+4,Math.max(1,9-n*2));
        stamp(id,x,y,Math.ceil(appear*(22+3*Math.sin(17*u*Math.PI))),side<0);
        if(u>.65)stamp('heart',h.x+side*36,54-18*(u-.65),Math.ceil(17*Math.sin((u-.65)/.35*Math.PI)));
      }
    }else if(scene.motion==='pass'){
      const v=1-Math.abs(1-u*2);
      const x=g.x+(h.x-g.x)*v+side*(2*v-1)*22;
      const y=112-(id==='plane'?66:42)*4*v*(1-v);
      stamp(id,x,y,Math.ceil(36*appear),(u<.5)===(side>0));
      spark(h.x+side*20,102,(u-.44)*8);
    }else if(scene.motion==='rise'){
      for(let n=0;n<5;n++){
        const v=(u*1.35+n/5)%1;
        const x=mid+Math.sin(v*6+n)*18+(n%2?1:-1)*v*83;
        const y=134-v*120;
        stamp(id,x,y,Math.ceil((n%2?23:29)*Math.sin(v*Math.PI)*appear));
      }
    }else {
      const bounce=Math.abs(Math.sin(u*4*Math.PI));
      const x=mid-12*wave,y=120-30*bounce;
      if(id==='pizza'){
        brush.strokeStyle='#ffce65';brush.lineWidth=2;brush.beginPath();
        brush.moveTo(h.x+side*34,123);brush.lineTo(x,y);brush.lineTo(g.x-side*34,123);brush.stroke();
      }
      stamp(id,x,y,Math.ceil(35*appear));
      if(bounce<.35)spark(x,y,bounce/.35);
    }
  }
  function drawVisit(v){
    const {scene,t,anchor}=v;
    const seated=scene.motion==='still';
    const p=seated?sillPositions(t,anchor):visitPositions(t,anchor);
    const {host:h,guest:g,side}=p;
    brush.clearRect(0,0,320,208);
    if(seated){
      drawSill(brush,Math.round(p.left),p.y,Math.round(p.width));
      v.drawHost(h,t);
      v.drawGuest(g,t);
      if(t>4440&&t<5660){
        const u=(t-4440)/1220;
        stamp(scene.icon,160,p.y-73-14*u,Math.ceil(15*Math.sin(u*Math.PI)));
      }
    }else{
      const frac=(a,b)=>(t-a)/(b-a);
      shadow(h.x,anchor.y+69+(172-anchor.y-69)*p.offset,64);
      shadow(g.x,172,63);
      v.drawHost(h,t);
      v.drawGuest(g,t);
      exchange(scene,scene.id==='moth'?frac(4560,6960):frac(2870,6880),h,g,side);
      if(t>=7410&&t<8720){
        const u=frac(7410,8720);
        stamp('heart',160,99-46*u,Math.ceil(26*Math.sin(Math.PI*u)));
      }
    }
    v.host=h;
    const ms=Math.floor(t);
    const seek=$('#seek');
    seek.max='10000';seek.value=ms;
    seek.style.setProperty('--value',ms/100+'%');
    $('#counter').textContent='0:0'+Math.floor(t/1000)+' / 0:10';
  }

  const locked=[...document.querySelectorAll('#saveFrame,#saveClip,#prev,#next,#seek,#speed')];
  function replay(){
    if(!visit)return;
    visit.t=0;
    pause(false);
  }
  function cancelReturn(){
    for(const motion of returning)motion.cancel();
    returning=[];
  }
  // Leaving mid-scene: the actor may be a whole seat away from the saved
  // anchor. Return the sprite there while the newly requested clip starts.
  // Individual translate/scale properties leave jump transforms untouched.
  function returnHome({host,anchor,t}){
    if(!host||t>=9900||!canvas.animate)return;
    const dx=host.x-anchor.x,dy=host.y-anchor.y;
    if(Math.hypot(dx,dy)<1)return;
    const motion={duration:270,easing:'ease-in-out'};
    returning=[canvas.animate([
      {translate:dx*100/160+'% '+dy*100/160+'%',scale:String(host.size/160)},
      {translate:'0% 0%',scale:'1'}
    ],motion),$('#shade').animate([
      {translate:dx*100/80+'% 0%'},{translate:'0% 0%'}
    ],motion)];
  }
  function stop(){
    if(!visit)return;
    returnHome(visit);
    visit=null;
    stage.classList.remove('visiting');
    trigger.textContent='请朋友来';trigger.setAttribute('aria-pressed','false');
    choice.disabled=false;choice.onchange();
    layer.hidden=true;
    for(const b of locked)b.disabled=false;
    $('#seek').max=totalFrames()-1;
    frame=-1;
    restLife(3800);mark();draw();
  }
  function begin(requested){
    if(costume||drag||document.hidden||visit)return;
    cancelReturn();
    const pairing=planner.invite(name,requested,selectedPose==='ledge'||edgePin);
    if(!pairing)return;
    if(requested)quiet.interrupt();
    stopTour();stopReel();auto(false);restLife();
    clearTimeout(clickTimer);clicks=0;
    pause(false);
    // Settle even an animated idle before the host's first entrance cel.
    request(selectedPose,true);
    bubbles.reset();layer.hidden=true;
    const v=visit={...pairing,t:0,sheets:new Map(),anchor:{x:160+shift,y:104+height}};
    const {guest}=v;
    v.drawHost=makeTrack(v,name,false);
    v.drawGuest=makeTrack(v,guest,true);
    for(const b of locked)b.disabled=true;
    $('#current').textContent=lookTitle(guest)+' 来串门';
    $('#counter').textContent='0:00 / 0:10';
    $('#seek').value=0;
    $('#seek').style.setProperty('--value','0%');
    choice.value=guest;choice.onchange();choice.disabled=true;
    trigger.textContent='先道别';trigger.setAttribute('aria-pressed','true');
    trigger.title='提前送朋友回家 (Esc)';
    updateTray();describeLife();
    if(requested){
      const r=stage.getBoundingClientRect();
      if(r.top<0||r.bottom>innerHeight)stage.scrollIntoView({block:'nearest',behavior:'instant'});
    }
  }
  trigger.onclick=()=>visit?stop():begin(choice.value);
  function blowing(){
    return !visit&&!costume&&!drag&&stage.dataset.scene!=='grid'&&['bubble','sit-bubble','card-bubble'].includes(cur?.id);
  }
  function tick(dt){
    const running=!paused&&!document.hidden;
    if(visit){
      if(!running)return;
      if(!visit.ready){
        if(cur.id!==selectedPose||queue.length||frame<0||![...visit.sheets.values()].every(im=>im.naturalWidth))return;
        visit.ready=true;stage.classList.add('visiting');layer.hidden=false;
      }
      visit.t+=dt;
      if(visit.t>=10000)stop();
      else drawVisit(visit);
      return;
    }
    const auto=running&&free.enabled&&enabled&&!lifeBlocked()&&!clicks;
    const idle=!quiet.focused&&!quiet.napping&&clips[cur.id].kind==='pose'&&!free.active&&!free.wanted&&!free.stop&&!returnPose&&!queue.length&&
        free.age>550&&(free.wait<10000||free.age>=free.wait-650);
    if(planner.advance(dt,auto,idle))return begin();
    if(!blowing()){
      if(bubbleFrame!==-1){bubbles.reset();bubbleFrame=-1;layer.hidden=true;}
      return;
    }
    if(frame<0)return;
    if(frame<bubbleFrame)bubbles.reset();
    bubbleFrame=frame;
    const list=bubbles.tick(cur,running?dt*rate:0,160+shift,116+height);
    layer.hidden=!list.length;
    if(!list.length)return;
    brush.clearRect(0,0,320,208);
    for(const b of list){
      if(b.t<0)continue;
      if(b.pop!=null)spark(b.x,b.y,(b.t-b.pop)/410);
      else stamp('bubble',b.x,b.y,Math.ceil(b.size*Math.min(1,(b.t+20)/180)));
    }
  }
  stage.addEventListener('pointerdown',e=>{
    if(e.button!==0||!e.isPrimary||(!visit&&!blowing()))return;
    const r=stage.getBoundingClientRect();
    const x=(e.clientX-r.x)*320/r.width,y=(e.clientY-r.y)*208/r.height;
    if(visit){
      const h=visit.host||visit.anchor;
      stop();
      e.stopImmediatePropagation();
      if(Math.abs(x-h.x)<54&&Math.abs(y-h.y)<66)touchPet(e,{x:80+x-h.x,y:80+y-h.y});
    }else if(!paused&&bubbles.pop(x,y)){
      e.preventDefault();e.stopImmediatePropagation();tone(832);
    }
  },true);
  for(const b of document.querySelectorAll('#life,#newBeat,[data-mode=grid],#saved,[data-filter]')){
    b.addEventListener('click',stop,true);
  }
  $('#category').addEventListener('change',stop,true);
  return {choose,tick,stop,replay,blowing,cancelReturn,get active(){return !!visit},get ready(){return !!visit?.ready},
          get title(){return visit?lookTitle(visit.guest)+' 来串门':'';},
          get line(){return visit?visit.scene.title:'';}};
})(@@VISIT_SCENES@@,@@VISIT_ICONS@@);
