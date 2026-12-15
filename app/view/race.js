// The tiny car and airborne cels use the same artwork as the desktop clip.
// The player decides when to jump. All positioning is in the 320x208 stage.
const racers=@@RACE_ASSETS@@;
const racersLoaded={};
function raceImages(k) {
 if(!racersLoaded[k]){
    const pair={};
    for(const [slot,uri] of Object.entries(racers[k])){
      const im=new Image();im.src=uri;pair[slot]=im;
    }
    racersLoaded[k]=pair
 }
 return racersLoaded[k];
}
function startRace(g){
 g.ouch=clips.pout?'pout':skin.home;
 if(name!=='chunky'){getImage(g.ouch);getImage('stand')}
 // The older sheets have dedicated race cels. Newcomers jump with
 // their own airborne frames, preserving their clothes and silhouette.
 if(brandNew(name)){
    g.jump=['skyhop','joy','vault','lift','stand'].find(id=>clips[id]?.from===skin.home);
    getImage(g.jump)
 }
 g.pack=raceImages(name==='elf'?'elf':'classic');g.sitting=name==='chunky';
 g.round=0;g.at=1000;g.lift=-4000;g.frozen=-4000;g.pass=null;g.points=[];
 g.stage='racing';g.ready=false;
 for(const b of document.querySelectorAll('.controls button:not(#toggle),#seek,#speed'))b.disabled=true;
}
function raceTap(g){
 if(g.stage!=='racing'||g.time-g.lift<930||g.time-g.frozen<415)return;
 g.lift=g.time
}
function raceFX(x,y,t,ok){
 if(t<0||t>1)return;
 for(let j=0;j<15;j++){
    let an=j*2.4,rr=(28+(j%4)*6)*(1-(1-t)**3);
    box(x+Math.cos(an)*rr,y+Math.sin(an)*rr*.9+6*t,Math.max(1,4*(1-t)),Math.max(1,4*(1-t)),ok?[gold,cream,pink,aqua][j%4]:[cream,pink][j%2])
 }
}
function raceShadow(x,y,w) {
 gc.fillStyle='rgba(49,28,81,.24)';
 for(let i=-2;i<=2;i++){
    const dx=Math.round(w*Math.sqrt(1-i*i/7));
    gc.fillRect(Math.round(x)-dx,y+i,dx*2,1);
 }
}
function raceTick(g){
 const seated=g.sitting;
 if(!Object.values(g.pack).every(im=>im.complete&&im.naturalWidth)||g.jump&&!getImage(g.jump).naturalWidth) {g.at=g.time+650;tell('准备出发');return}
 stage.classList.add('racing');
 let t=g.time,dt=t-g.at,v=[.117,.137,.16,.18,.195][g.round],cx=seated?111:99;
 let judge=cx+(seated?52:0),car=334-v*dt,when=(car-judge)/v;
 if(g.pass===null&&when<=0){
   // Evaluate at the crossing instant, independent of monitor refresh rate.
   const age=t+when-g.lift;g.impact=t+when;
   g.pass=seated?(age>=45&&age<885):(age>=198&&age<879);
   if(g.pass)g.hits++;else g.frozen=t;
   g.points.push(g.pass);
 }
 let age=t-g.lift,phase=cut((age-140)/780),air=4*phase*(1-phase),d=t-(g.impact||0),ouch=t-g.frozen;
 if(g.pass!==null){
    if(seated||!g.pass)car=judge+v*d*1.2;
 }
 let floor=182,warning=when<815&&when>225;
 let zone1=Math.round(judge+v*225),zone2=Math.min(315,Math.round(judge+v*815));
 if(g.pass===null){
    const active=warning?'#fff8ad':'#e9d5f7';
    box(zone1-2,floor+4,zone2-zone1+4,7,ink);
    box(zone1,floor+6,zone2-zone1,3,warning?gold:'#bcaddd');
    for(let xp=zone1;xp<=zone2-6;xp+=12)box(xp,floor+6,5,3,active);
    for(let xp of [zone1,zone2]){box(xp-2,floor,4,10,ink);box(xp-1,floor+1,2,6,active)}
 }
 if(g.pass===null){
   tell(t<g.at?'小车来了！进色带时点画面':warning?(seated?'现在！点一下放爱心':'现在！点一下起跳'):(seated?'小车进色带时点一下':'进色带时点画面 / 按空格'))
 }else tell(g.pass?(seated?'弹回去啦！':'漂亮！跃过去了'):'哎呀，差一点！');
 for(let j=0;j<5;j++){
   let x=18+17*j,y=15;
   box(x-6,y-5,12,10,ink);box(x-4,y-7,8,14,ink);
   if(g.points[j]){box(x-4,y-3,8,6,gold);box(x-3,y-5,6,10,gold);box(x-2,y-3,2,3,cream)}
   else if(g.points[j]===false){for(let f=-3;f<=3;f++){box(x+f,y+f,2,2,pink);box(x+f,y-f,2,2,pink)}}
   else {box(x-4,y-3,8,6,'#81679a');box(x-3,y-5,6,10,'#81679a')}
 }
 let kick=ouch>=0&&ouch<375?Math.sin(Math.PI*ouch/375):0;
 let x=Math.round(cx-8*kick),y=Math.round(floor-(seated?0:47*air)-5*kick);
 raceShadow(cx,floor,seated?44:32-13*air);
 if(seated)gc.drawImage(canvas,0,0,160,160,x-72,y-139,144,144);
 else{
    let q=Math.min(59,Math.max(0,Math.floor(age*.048)));
    if(q===59||g.jump){
       let slot=ouch<360?g.ouch:q<59?g.jump:'stand',im=getImage(slot),m=clips[slot];
       let f=slot==='stand'?Math.floor(t*.048)%m.frames:slot===g.ouch?Math.min(m.frames-1,Math.floor(47+ouch*.039)):Math.round(q*(m.frames-1)/59);
       if(im.naturalWidth)gc.drawImage(im,f%m.cols*160,Math.floor(f/m.cols)*160,160,160,x-60,y-115,120,120);
       else gc.drawImage(canvas,0,0,160,160,x-60,y-115,120,120)
    }else gc.drawImage(g.pack.actions,(q%10)*160,Math.floor(q/10)*160,160,160,x-60,y-115,120,120);
 }
 if(seated&&age>=0&&age<945){
    let rad=Math.round(19*Math.min(1,age/100,(945-age)/165));
    for(let a=0;a<44;a++){
      let q=a*Math.PI/22;
      let xx=judge-9+Math.round(rad*Math.sin(q)**3);
      let yy=153-Math.round(rad*(13*Math.cos(q)-5*Math.cos(q*2)-2*Math.cos(q*3)-Math.cos(q*4))/16);
      box(xx-2,yy-2,5,5,'#b52364');box(xx-1,yy-1,3,3,pink);box(xx,yy,1,1,cream)
    }
 }else if(!seated&&age<1080)raceFX(cx,floor,(age-895)/221,true);
 // Draw wheels and moving key above the runway line.
 if(car>-30&&car<356){
   let idx=Math.floor(t*.048)%36,
       jump=g.pass!==null&&(seated||!g.pass)?Math.round(Math.max(0,Math.sin(Math.PI*cut(d/530)))*32):0;
   let xx=Math.round(car),yy=floor-34-jump;
   raceShadow(xx,floor,17);
   gc.save();gc.translate(xx,yy);if(g.pass!==null&&(seated||!g.pass))gc.scale(-1,1);
   gc.drawImage(g.pack.car,idx%9*60,Math.floor(idx/9)*50,60,50,-19,0,44,37);gc.restore();
   if(dt>0&&g.pass===null)for(let h=0;h<3;h++)box(xx+22+(h*5+Math.floor(t/16))%8,yy+19+h*5,6+h,2,[pink,cream,aqua][h]);
 }
 if(g.pass!==null)raceFX(judge,156,d/470,g.pass);
 if(g.pass!==null&&d>Math.max(1080,142/v)){
    if(g.round===4){
       g.stage='finish';g.until=t+3200;g.ok=g.hits>=3;
       stage.classList.remove('racing');gc.clearRect(0,0,320,208);
       g.reward=true;
       request(g.ok?(seated?'monkey':'heart'):'pout',false,true);
       g.reward=false;
       return
    }
    g.round++;g.at=t+250;g.pass=null;
 }
}
