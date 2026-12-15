// Pocket games use their own 320 x 208 pixel foreground; exported character
// frames and their transparent alpha channels are never painted over.
const gameLayer=$('#arcade'),gc=gameLayer.getContext('2d'),msg=$('#gameText');
gc.imageSmoothingEnabled=false;
const cut=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),smooth=x=>(x=cut(x),x*x*(3-2*x));
function box(x,y,w,h,c){gc.fillStyle=c;gc.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))}
let ink='#302047',cream='#fff8dd',gold='#ffdb39',pink='#ff5581',aqua='#7ff3f2';
function gem(x,y,blink=0){
 gc.save();gc.translate(Math.round(x),Math.round(y));
 let palette={b:ink,y:gold,w:'#fffdcf',o:'#f99524'};
 let rows=['......b......','.....byb.....','.....bwb.....','....byyyb....','bbbbbyyybbbbb','byyyywyyyyyyb','.boyywyyyyob.','..byyyyyyyb..','...byyyyyb...','..boyyyyyob..','..byyoboyyb..','..bobb.bbob..','..bb.....bb..'];
 for(let j=0;j<13;j++)for(let i=0;i<13;i++){
   let c=palette[rows[j][i]];if(c)box((i-6)*2-1,(j-6)*2-1,2,2,c)
 }
 if(blink){box(-4,-2,2,3,ink);box(2,-2,2,3,ink);box(-1,2,2,1,ink)}
 gc.restore()
}
function mint(x,y){
 gc.save();gc.translate(Math.round(x),Math.round(y));
 for(let j of [-1,1]){
   for(let i=0;i<8;i++){box(j*(14-i),-5+i*.55,2,11-i,ink);if(i>0)box(j*(14-i),-3+i*.44,2,7-i*.55,aqua)}
 }
 for(let [c,r] of [[ink,8],[pink,6]]){
  for(let i=-r;i<=r;i++){let l=Math.floor(Math.sqrt(r*r-i*i));box(-l,i,l*2+1,1,c)}
 }
 box(-5,-3,4,2,cream);box(-1,-5,2,2,cream);box(-1,0,5,2,cream);box(2,-1,2,5,cream);gc.restore()
}
function cup(x,y,chosen){
 gc.save();gc.translate(Math.round(x),Math.round(y));
 let color=chosen?'#54dfda':'#ff77a3',deep=chosen?'#258bab':'#d33273';
 for(let i=-1;i<=1;i+=2){
   for(let j=0;j<9;j++){box(10*i-j,-34+j,2*j+1,2,ink);if(j>=3)box(10*i-j+2,-34+j,2*j-3,1,color)}
 }
 box(-13,-28,26,6,ink);
 for(let j=0;j<6;j++){
   box(-14-j,-26+4*j,28+j*2,5,ink);
   box(-12-j,-26+4*j,24+j*2,4,deep);box(-12-j,-26+4*j,20+j*2,4,color)
 }
 box(-8,-24,11,2,cream);box(-11,-23,3,4,cream);
 for(let i of [-1,1]){box(6*i-1,-17,3,4,ink);box(10*i-2,-13,4,2,cream)}
 box(-3,-11,3,1,ink);box(1,-11,3,1,ink);box(0,-12,1,1,ink);
 box(-21,-5,42,7,ink);box(-19,-3,38,3,cream);box(-17,-2,34,2,gold);gc.restore()
}
function tell(t){if(msg.textContent!==t)msg.textContent=t}
function endGame(){
 if(game?.type==='rush'){
   stage.classList.remove('racing');
   for(const b of document.querySelectorAll('.controls button:not(#toggle),#seek,#speed'))b.disabled=false;
 }
 game=null;if(cur){deckButton();describeLife();paintSeat()}gameLayer.hidden=true;tell('');gc.clearRect(0,0,320,208);
 for(let el of document.querySelectorAll('[data-game]')){
  el.setAttribute('aria-pressed','false');el.lastChild.textContent=el.dataset.game==='stars'?'追星星':el.dataset.game==='rush'?(name==='chunky'?'挡小车':'躲小车'):'猜糖果'
 }
}
function launch(type){
 stopTour();restLife();edgePin=false;
 const old=game?.type;endGame();if(old===type)return;
 clearTimeout(clickTimer);clicks=0;auto(false);left(0,0);
 request(selectedPose,true);
 const order=[0,1,2],moves=[],target=Math.floor(Math.random()*3);
 let prev='';
 for(let j=0;j<5;j++){
   let a,b;do{a=Math.floor(3*Math.random());b=(a+1+Math.floor(Math.random()*2))%3}while([a,b].sort().join()===prev);
   prev=[a,b].sort().join();moves.push({a,b,map:order.slice()});[order[a],order[b]]=[order[b],order[a]]
 }
 game={type,time:0,stage:'start',hits:0,target,moves,order,stars:[],sparks:[],count:0,reward:false,home:selectedPose};
 if(type==='rush')startRace(game);
 describeLife();paintSeat();gameLayer.hidden=false;gameLayer.focus({preventScroll:true});
 const el=$('[data-game="'+type+'"]');el.setAttribute('aria-pressed','true');el.lastChild.textContent='结束';
 gameTick(0)
}
for(let el of document.querySelectorAll('[data-game]'))el.onclick=()=>launch(el.dataset.game);
function prize(ok){
 let g=game;
 g.reward=true;g.ok=ok;g.stage='result';g.until=g.time+2850;
 const keys=name!=='chunky'?{ledge:'card-laugh',stand:'joy',cross:'pet-cross',knees:'pet-knees',side:'giggle'}:{seat:'bounce',cross:'pet-cross',knees:'pet-knees'};
 let id=ok?keys[g.home]:(clips['pet-'+g.home]?'pet-'+g.home:'pet');
 request(clips[id]?id:pat(),false,true);g.reward=false;
}
function gameTap(x,y,key){
 if(!game||paused)return;
 let g=game;
 if(g.stage==='racing')return raceTap(g);
 if(g.stage==='finish'||g.stage==='result'){if(g.time>g.until-2100){let type=g.type;endGame();launch(type)}return}
 if(g.type==='cups'){
   let pos=key??Math.round((x-72)/88);
   if(g.stage!=='pick'||pos<0||pos>2||y<132||Math.abs(x-72-pos*88)>35)return;
   g.chosen=pos;g.at=g.time;g.stage='open';
 }else{
   let stars=g.stars.filter(s=>key!=null?s.lane===key:Math.hypot(x-s.x,y-s.y)<22);
   stars.sort((a,b)=>b.y-a.y);
   if(!stars.length)return;
   let s=stars[0];g.sparks.push({x:s.x,y:s.y,t:g.time});
   g.stars=g.stars.filter(a=>a!==s);g.hits++;
   if(g.hits===6)prize(true)
 }
}
gameLayer.addEventListener('pointerdown',e=>{
 if(e.button!==0)return;
 const r=gameLayer.getBoundingClientRect();gameTap((e.clientX-r.x)*320/r.width,(e.clientY-r.y)*208/r.height)
});
function gameTick(dt){
 let g=game;if(!g)return;
 if(clips[cur.id].kind==='transition'){tell('等我换个姿势');return}
 g.time+=dt;let t=g.time;
 gc.clearRect(0,0,320,208);
 if(g.type==='rush'){
    if(g.stage==='finish'){
       tell((g.ok?'过关啦！':'再来一次？')+' '+g.hits+' / 5　·　点画面重玩');
       if(t>g.until)endGame();return
    }
    return raceTick(g)
 }
 if(g.stage==='result'){
    tell((g.ok?g.type==='stars'?'集齐 6 颗星！':'猜中啦！':g.type==='stars'?'点亮了 '+g.hits+' 颗':'糖在另一边呀')+'　·　点画面再玩');
    if(g.ok)for(let i=0;i<21;i++){
      let v=((2850+t-g.until)/1960+i*.219)%1;
      box((i*73+13)%300+9*Math.sin(6*v),v*213,2+Math.sin(34*v),4,[pink,gold,aqua][i%3])
    }
    if(t>g.until)endGame();
    return
 }
 if(g.type==='cups'){
   let lift=1-smooth((t-1010)/437),start=1580,step=594;
   let mix=(t-start)/step,idx=Math.floor(mix),active=mix>=0&&idx<g.moves.length;
   let move=active?g.moves[idx]:null,f=smooth(mix-idx);
   if(t<start)tell('记住糖果的位置');
   else if(active)tell('跟紧小猫杯　'+(idx+1)+' / 5');
   else if(g.stage!=='open'){g.stage='pick';tell('糖藏在哪儿？点杯子或按 1、2、3')}
   const up=g.stage==='open'?smooth((t-g.at)/355):0;
   if(g.stage==='open'){
     let ok=g.order[g.chosen]===g.target;
     tell(ok?'找到了！':'呀，在这里！');
     if(t-g.at>1170){prize(ok);return}
   }
   const cups=[];
   for(let j=0;j<3;j++){
     let slot=active?move.map.indexOf(j):mix<0?j:g.order.indexOf(j);
     let dest=active&&slot===move.a?move.b:active&&slot===move.b?move.a:slot;
     let path=slot===dest?0:Math.sign(dest-slot)*Math.sin(Math.PI*f);
     cups.push({j,slot,x:72+88*(slot+(dest-slot)*f),y:185+path*12})
   }
   if(t<start)mint(72+g.target*88,175);
   if(g.stage==='open')mint(72+g.order.indexOf(g.target)*88,175-Math.sin(up*Math.PI)*5)
   for(let {x,y,slot} of cups.sort((a,b)=>a.y-b.y)){
     let chosen=g.chosen===slot;
     box(x-21,y-1,42,3,'#af6d83');cup(x,y-42*(lift+up),chosen);
     if(g.stage==='pick'){box(x-4,y+8+2*Math.sin(t*.006),8,2,cream)}
   }
 }else{
   if(t<950)tell('点亮 6 颗星　·　点星星或按 1、2、3');
   else tell('点亮 '+g.hits+' / 6　·　还剩 '+(12-g.count+g.stars.length)+' 颗');
   if(t>=940+g.count*890&&g.count<12){
     let lane=Math.floor(Math.random()*3);
     if(lane===g.last)lane=(lane+1+Math.floor(Math.random()*2))%3;
     g.last=lane;g.stars.push({lane,t,x:72+88*lane,y:0,seed:g.count++});
   }
   for(let s of g.stars){
     let v=(t-s.t)/(2430-52*s.seed);
     s.x=72+s.lane*88+21*Math.sin(5*v+s.seed);
     s.y=10+199*v;
     box(s.x-2,s.y-27,4,16,cream);box(s.x+6,s.y-18,2,8,gold);gem(s.x,s.y,true);
   }
   g.stars=g.stars.filter(s=>s.y<208);
   g.sparks=g.sparks.filter(s=>t-s.t<440);
   for(let s of g.sparks)for(let j=0;j<8;j++){
     let v=(t-s.t)/440;box(s.x+Math.cos(j*Math.PI/4)*28*v,s.y+Math.sin(j*Math.PI/4)*28*v,4-3*v,4-3*v,j%2?cream:pink)
   }
   if(g.count===12&&!g.stars.length)prize(false);
 }
}
