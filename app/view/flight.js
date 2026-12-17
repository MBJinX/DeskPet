// Browser flight is confined to the current viewport. Display-aware native
// players use exactly the same normalized, per-frame trajectory.
const flight=$('#flight'),comet=$('#comet'),launchBtn=$('#launch');
const ship=comet.getContext('2d'),spark=flight.getContext('2d');
const showLights=$('#lights'),lightBrush=showLights.getContext('2d');
let inAir=false,flightPosition=null;
const routeIcons={
  classic:'M7 13C10 6 15 3 21 3c0 6-3 11-10 14zM9 9H5l-3 4h5m8 2v4l-4 3v-5M3 21l3-3M16 8h.2',
  elf:'M5 16V6h2V3h4v3h2v6h6V6h-3V4h6v2h-1v10zM8 9h2M4 17h17M5 17a3 3 0 1 0 6 0m3 0a3 3 0 1 0 6 0',
  heartseeker:'M12 20l-8-8C-2 5 7 0 12 7c5-7 14-2 8 5zM3 21l10-10M3 17v4h4',
  star:'M12 2l2.9 6.2L22 9l-5.2 5.1L18 21l-6-3.5L6 21l1.3-6.9L2 9l7-.8z',
  crimson:'M12 19C7 19 3 14 2 5c5 4 7 1 10 6 3-5 5-2 10-6-1 9-5 14-10 14zM12 11v8M6 11l3 2m6 0 3-2',
  firecracker:'M12 3C17 10 3 12 8 17c2 2 5 1 6-4 3 3 2 8-3 8-6 0-9-5-8-9 2 2 4 0 4-3 0-2 2-5 5-6zM16 7c5 4 7 11 0 13',
  clove:'M12 12C7 4 1 1 2 8c0 3 2 5 5 5-6 6 0 10 5 2 5 8 11 4 5-2 3 0 5-2 5-5 1-7-5-4-10 4zm0 0q0-6-3-8m3 8q0-6 3-8m-3 8v5',
  stop:'M5 5h14v14H5z'
};
function deckButton(){
 launchBtn.hidden=!clips.ride||!!costume;
 launchBtn.classList.toggle('opposite',cur.id==='fire-left'||(!clips[cur.id].light&&shift<-30&&height>=-4));
 const on=goal==='ride'||cur.id==='ride';
 launchBtn.setAttribute('aria-pressed',String(on));
 const icon=on?'stop':name;
 if(launchBtn.dataset.icon!==icon){
   launchBtn.dataset.icon=icon;
   launchBtn.querySelector('svg').innerHTML='<path d="'+(routeIcons[icon]||routeIcons.classic)+'"/>'
 }
 const label=on?'结束巡游':palette(name)[4]?palette(name)[4]+'巡游':clips.ride?.label||'巡游';
 launchBtn.querySelector('span').textContent=label;
 launchBtn.title=on?'结束巡游并回到原位 (Esc)':label+' · 飞出舞台，环游窗口再回来 (F)'
}
function goFly(){
 if(costume||drag||!clips.ride)return;
 if(goal==='ride'||cur.id==='ride'){
    if(reel)exitReel();else request(returnPose||selectedPose);
    return;
 }
 request('ride',false,true);
}
launchBtn.onclick=goFly;
function settle(){
 inAir=false;flightPosition=null;flight.hidden=comet.hidden=true;
 stage.classList.remove('inFlight');
}
function airXY(c,i,box){
 let [ax,dx,ay,dy]=c.air[i].map(a=>a*.0001);
 let {x,y,w,h,flip}=box;
 x=ax*(flip?w-x:x)+w*dx;
 return [Math.round(flip?w-x:x),Math.round(y*ay+h*(y<h*.38?1-ay-dy:dy))]
}
function flightTick(c,i){
 if(!c.air||drag||stage.dataset.scene==='grid'){if(inAir)settle();return}
 const r=canvas.getBoundingClientRect();
 const ww=window.innerWidth,hh=window.innerHeight;
 // Re-evaluate the actual card rectangle on every frame so that scrolling,
 // zoom changes and narrow windows never leave a detached copy of the pet.
 const size=Math.round(Math.min(r.width,ww*.54,hh*.60));
 const x=Math.min(ww-size,Math.max(0,Math.round(r.x+(r.width-size)/2))),
       y=Math.min(hh-size,Math.max(0,Math.round(r.y+(r.width-size)/2)));
 const dims={x,y,w:ww-size,h:hh-size,flip:x>(ww-size)/2};
 inAir=true;stage.classList.add('inFlight');
 flight.hidden=comet.hidden=false;
 if(flight.width!==Math.ceil(ww/2)||flight.height!==Math.ceil(hh/2)){
    flight.width=Math.ceil(ww/2);flight.height=Math.ceil(hh/2);
 }
 const returning=closing?.flight;
 const u=returning?smoothUnit(closing.spent/closing.duration):0;
 let [tx,ty]=returning?[Math.round(returning[0]*(1-u)+x*u),Math.round(returning[1]*(1-u)+y*u)]:airXY(c,i,dims);
 const facing=dims.flip&&i>=17&&i<c.frames-17;
 flightPosition=[tx,ty];
 comet.style.width=comet.style.height=size+'px';comet.style.transform='translate('+tx+'px,'+ty+'px)';
 ship.setTransform(1,0,0,1,0,0);ship.clearRect(0,0,160,160);
 if(facing)ship.setTransform(-1,0,0,1,160,0);
 ship.drawImage(canvas,0,0);
 spark.clearRect(0,0,flight.width,flight.height);
 if(returning)return;
 let colors=name==='classic'?['#ff378e','#ffe671','#43e5ff','#fff2e2']:name==='elf'?['#2ca989','#ffe860','#ff5072','#fff7cc']:[palette(name)[3],'#ffe860',palette(name)[1],name==='clove'?'#58f7f0':'#fff7cc'];
 for(let j=0;j<19;j++){
    let n=i-((i%3)+j*3);
    if(n<24||i>c.frames-19)continue;
    let [px,py]=airXY(c,n,dims);
    let u=(i-n)/58,xx=Math.round((px+size*.5)/2),yy=Math.round((py+size*.62)/2+Math.sin(n*.62)*7-9*u);
    if(Math.hypot(xx-(tx+size*.5)/2,yy-(ty+size*.62)/2)<size*.21)continue;
    let z=Math.round((1-u)*3.5+.7);
    spark.fillStyle=colors[(n/3)%4];spark.fillRect(xx-z,yy,1+2*z,2);spark.fillRect(xx,yy-z,2,1+2*z);
    spark.fillStyle='#fffece';spark.fillRect(xx,yy,2,2)
 }
}
function lightPan(c,i){
 if(!c.light)return [0,0];
 let v=.5-.5*Math.cos(Math.PI*Math.min(1,i/26,(c.frames-1-i)/26));
 return [Math.round((cur.id==='fire-left'?Math.max(0,-shift):Math.min(0,-shift))*v),Math.round(-height*v)]
}
function lightTick(c,i){
 const lines=c.light?.[i];
 if(!lines?.length){
    if(!showLights.hidden){lightBrush.clearRect(0,0,320,208);showLights.hidden=true}
    return;
 }
 showLights.hidden=false;
 lightBrush.clearRect(0,0,320,208);
 // The last sparkles stay where they were released while she shifts back.
 const [dx,dy]=lightPan(c,Math.min(i,c.frames-27));let col=-1;
 for(let v of lines){
    let id=v>>>22;
    if(id!==col){col=id;lightBrush.fillStyle='#'+c.colors[id].toString(16).padStart(6,'0')}
    lightBrush.fillRect((v&511)+shift+dx,((v>>>9)&255)+height+dy,(v>>>17)&31,1)
 }
}
function updateSpace(){
 if(!cur||frame<0)return;
 const c=clips[cur.id],i=atlasCell(frame);
 flightTick(c,i);lightTick(c,i)
}
window.addEventListener('resize',updateSpace);window.addEventListener('scroll',updateSpace,{passive:true});
