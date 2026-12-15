// Each line is one beat of activity. The ordinary route planner connects
// poses, so face cels and the seat both reach their endpoints before the cut.
const skits={
 both:[
  'tilt beaming','cheeks wink','hello tilt heart','catpaw beaming',
  'card-tilt card-kick','card-cheeks card-doze','card-kick card-beaming','card-tilt card-beaming',
  'hello wink heart','stretch rope joy','peek-around butterfly bloom','fan tea wink',
  'chomp fishbones shy','basket hoop dance','shades solo party','catpaw braid wink',
  'bee dandelion butterfly','rain fan bloom','chick snack heart','pancake tea stretch',
  'ribbon dance joy','balloon skyhop wink','vault spring pout','snack cotton shy',
  'rope tea heart','skate dance shades','orb butterfly hello','braid catpaw heart',
  'card-kick jump-up card-wink','card-bubble card-laugh card-kick',
  'card-doze card-wink','card-wink card-kick','card-kick card-doze','jump-down jump-up parachute','card-kick fire-left card-laugh',
  'card-kick fire card-wink','card-wink card-bubble card-laugh','jump-up parachute card-doze'
 ],
 classic:[
  'cross-tilt kitten','cross-cheeks ukulele','kitten cross-beaming',
  'knees-tilt story','knees-cheeks nap','blanket knees-beaming',
  'side-tilt pinwheel','side-cheeks letter','airmail side-beaming',
  'shoulder chomp heart','fishbones powpow wink','powpow party dance','peek-around shoulder joy',
  'bubble kitten sketch','gamepad pizza spinner','ukulele drums camera','blocks sketch camera',
  'kitten bubble ukulele','spinner blocks gamepad','ukulele kitten blanket',
  'lantern fireflies nap','story cocoa blanket','snowglobe penguin bunny','cocoa story nap',
  'bunny fireflies lantern','blanket nap stretch','letter airmail pinwheel','water fish kite',
  'pinwheel kite giggle','yarn sundae giggle','sundae letter airmail','sketch letter airmail'
 ],
 elf:[
  'tilt bells','cheeks snowglobe','parcel beaming',
  'tree bells parcel','snowglobe snowbuddy heart','candycane tea wink','parcel joy dance',
  'snowbuddy snowglobe bells','tree candycane parcel','bells solo party','snowbuddy chomp heart'
 ],
 chunky:[
  'tilt beaming','cheeks fishhug','hello tilt','duck beaming',
  'cross-tilt musicbox','cross-cheeks music','accordion cross-beaming',
  'knees-tilt kitten','knees-cheeks doze','snowjar knees-beaming',
  'hello duck bubble','monkey jack bounce','robot static pout','fishhug heart',
  'juggle yoyo rainbow','peek bubble hello','lie bounce fishhug','monkey robot peek',
  'musicbox music accordion','arcade burger star','capsule magic comet','plane fish melon',
  'donut accordion musicbox','music star magic','plane comet snowjar','book kitten pillow',
  'lantern ghost shy','frog cocoa doze','snowman snowjar kitten','dino shell book','pillow doze',
  'frog lantern snowjar','kitten pillow doze'
 ]
};
// Give every signature its own entrance and exit on its native pose.
for(const key of order){
 const catalog=DATA.skins[key].clips;
 const lines=skits[key]??=[];
 for(const id of specials(key)){
   const m=catalog[id];
   if(m.from==='stand')lines.push('tilt '+id,id+' beaming',id+' wink heart');
   else if(m.from==='ledge')lines.push('card-tilt '+id,id+' card-beaming',id+' card-laugh');
 }
 const pair=specials(key).filter(k=>catalog[k].from==='stand');
 if(pair.length>=2)lines.push(pair.slice(0,2).join(' ')+' joy')
}
const lifeButton=$('#life'),lifeNote=$('#beat'),newBeat=$('#newBeat');
const enabledKey='jinx.freePlay.18';
const free={enabled:true,age:0,wait:4500,active:null,index:0,next:null,stop:false,wanted:false,
            recent:[],poses:[],dealt:[],notice:'',release:false};
let edgePin=false,hoverSeat=false,edgeOrigin='stand';
try{free.enabled=localStorage.getItem(enabledKey)!=='off'}catch{}
function planBeat(){
 const candidates=[...(name==='chunky'?[]:skits.both),...skits[name]].map(s=>s.split(' '));
 const usable=candidates.filter(q=>q.every(id=>clips[id]?.kind==='action'&&!clips[id].air&&
   !clips[id].direction&&(!edgePin||id.startsWith('card-'))));
 if(!usable.length)return null;
 if(!free.dealt.length&&free.age>=3500&&selectedPose===skin.home&&!edgePin&&clips.tilt&&clips.beaming)return ['tilt','beaming'];
 const last=free.recent, tail=last[last.length-1];
 const grade=a=>{
   const pos=clips[a[0]].from;
   let score=Math.random()*4;
   if(a.some(id=>clips[id].group==='专属互动')&&!last.slice(-4).some(id=>clips[id]?.group==='专属互动'))score+=1.65;
   if(!edgePin){
      if(free.poses.at(-1)===pos)score-=5;
      if(free.poses.at(-2)===pos)score-=1.8;
      if(!last.length&&pos===selectedPose)score+=7;
      if(route(to(),pos).length>1)score-=1.5;
   }
   for(const k of a)if(last.includes(k))score-=2.7;
   if(a.some(id=>clips[id].group==='小心情')&&last.slice(-5).some(k=>clips[k]?.group==='小心情'))score-=5;
   if(free.dealt.includes(a.join(' ')))score-=11;
   if(a[0]===cur.id||a[0]===tail)score-=40;
   return score
 };
 return usable.map(a=>[grade(a),a]).sort((a,b)=>b[0]-a[0])[0][1]
}
function lifeBlocked(){
 return !!(game||tour||reel||autoplay||costume||drag||document.hidden||stage.dataset.scene==='grid');
}
function describeLife(){
 if(!cur)return;
 markMood();
 const running=free.enabled, a=free.active;
 lifeButton.setAttribute('aria-pressed',String(running));
 lifeButton.title=running?'关闭自由活动，保留手动播放':'自动衔接动作和姿势，不会自行换装或巡游';
 const blocked=lifeBlocked();
 newBeat.disabled=!!(game||tour||reel||autoplay||costume||drag||stage.dataset.scene==='grid');
 let note='',long='',later='';
 if(blocked)note=stage.dataset.scene==='grid'?'透明底 · 手动看动作':game?'小游戏进行中':drag?'拖到舞台边缘松手':costume?'正在换装':autoplay?'按筛选顺序轮播':'正在连播';
 else if(free.wanted)note='这段结束后换一组';
 else if(paused)note='已暂停';
 else if(a){
    long=a.map(k=>clips[k].label).join(' → ');
    later=a[free.index+1]?'接着 '+clips[a[free.index+1]].label:'最后一段';
    note=String(free.index+1)+' / '+a.length+'   '+later
 }else if(!running)note='手动播放';
 else if(edgePin)note='已坐稳 · 只玩卡片动作';
 else if(free.age<free.wait&&free.wait>6000)note='稍后继续自由活动';
 else note=name==='chunky'?'随机串联坐姿互动':'随机串联动作和姿势';
 const stamp=note+'|'+long;
 if(stamp!==free.notice){
    free.notice=stamp; lifeNote.replaceChildren();lifeNote.title=long||note;
    if(long){
       let short=document.createElement('span');short.className='shortBeat';short.textContent=note;lifeNote.append(short);
       let full=document.createElement('span');full.className='longBeat';lifeNote.append(full);
       a.forEach((k,i)=>{let h=document.createElement('span');h.textContent=clips[k].label;
         if(i===free.index)h.className='inBeat';
         if(i)full.append('  ›  ');full.append(h)
       })
    }else lifeNote.textContent=note;
 }
}
function restLife(wait=11000){
 free.active=free.next=null; free.stop=free.wanted=false;free.index=0;
 free.age=0;free.wait=wait;free.restFrame=null;describeLife()
}
function playBeat(){
 let id=free.active[free.index];
 if(!id||!clips[id]){restLife(2800);return}
 free.recent.push(id);free.recent=free.recent.slice(-10);
 request(id,true);returnPose=null;
 if(free.active[free.index+1])getImage(free.active[free.index+1]);
 describeLife()
}
function beginBeat(){
 if(lifeBlocked()||!free.enabled||paused)return false;
 let q=free.next||planBeat();
 if(!q)return false;
 free.active=q;free.next=null;free.wanted=free.stop=false;free.index=0;free.age=0;
 free.dealt.push(q.join(' '));free.dealt=free.dealt.slice(-10);
 free.poses.push(clips[q[0]].from);free.poses=free.poses.slice(-3);
 playBeat();return true
}
function beatBoundary(){
 if(lifeBlocked())return false;
 if(free.stop||free.active&&!free.enabled){
    let target=to();restLife();request(target,true);return true
 }
 if(!free.enabled)return false;
 if(free.wanted)return beginBeat();
 if(free.active){
    if(++free.index<free.active.length){playBeat();return true}
    let target=to();restLife(1550+Math.random()*2250);
    request(target,true);return true
 }
 if(free.age>=free.wait)return beginBeat();
 return false
}
function lifeTick(dt){
 if(!free.enabled||lifeBlocked()||paused||clicks||free.active||free.stop||returnPose||queue.length)return;
 free.age+=dt;
 if(free.age>=free.wait-600&&!free.next){
    free.next=planBeat();if(free.next)getImage(free.next[0])
 }
 const pose=clips[cur.id];
 if(pose.kind!=='pose'||(!free.wanted&&free.age<free.wait))return;
 // Pick the nearest quiet return to the entry drawing, even during a blink.
 if(!free.wanted&&pose.restDelta&&free.wait>0){
    if(free.restFrame==null){
       const here=Math.floor(elapsed),end=Math.min(pose.frames-1,here+Math.ceil(.6*DATA.fps*rate));
       let best=here;
       for(let i=here+1;i<=end;i++)
          if(pose.restDelta[i]+(i-here)*.8<pose.restDelta[best]+(best-here)*.8)best=i;
       free.restFrame=best;free.deadline=free.age+640
    }
    if(elapsed<free.restFrame&&free.age<free.deadline)return
 }
 beginBeat()
}
function setLiving(on){
 free.enabled=on;try{localStorage.setItem(enabledKey,on?'on':'off')}catch{}
 if(!on){
    const active=!!free.active;restLife();free.stop=active
 }else {
    restLife(0);
    if(!lifeBlocked()&&!paused&&clips[cur.id].kind==='pose')beginBeat()
 }
 describeLife()
}
lifeButton.onclick=()=>setLiving(!free.enabled);
newBeat.onclick=()=>{
 if(lifeBlocked())return;
 if(!free.enabled){pause(false);setLiving(true);return}
 pause(false);free.next=planBeat();free.wanted=true;
 if(clips[cur.id].kind==='pose'&&!queue.length)beginBeat();
 else describeLife()
};
document.addEventListener('visibilitychange',()=>{previous=performance.now();describeLife()});
// A short pixel ledge at the sit bones, behind the boots and plaits.
const sill=$('#sill'),board=sill.getContext('2d'),seatHint=$('#seatHint');let drawnSill='';
function paintSeat(){
 const key=cur.id, c=clips[key],p=key==='on-edge'?(cur.rev?1-frame/(c.frames-1):frame/(c.frames-1)):c.from==='ledge'?1:0;
 let cue=hoverSeat&&drag?.moved;
 const help=cue&&stage.dataset.scene!=='grid'&&!!clips.ledge;
 seatHint.hidden=!help;
 const shown=!game&&!!clips.ledge&&stage.dataset.scene!=='grid'&&(p>0||help);
 const u=help?1:Math.max(0,Math.min(1,(p-.07)/.6));
 const radius=Math.round(63*(1-Math.pow(1-u,3)));
 const x=160+shift,y=24+height+120+Math.round(12*(1-u));
 const stamp=[shown,help,x,y,radius,stage.dataset.scene,name].join('/');
 if(stamp===drawnSill)return;
 drawnSill=stamp;sill.hidden=!shown||radius<3;stage.classList.toggle('onSill',!sill.hidden);
 board.clearRect(0,0,320,208);if(sill.hidden)return;
 const night=stage.dataset.scene==='night',elf=name==='elf';
 const ink='#302341',edge=elf?'#15634f':brandNew(name)?palette(name)[3]:'#654774',main=elf?'#3fbd93':brandNew(name)?palette(name)[1]:night?'#af79bb':'#e59ab0';
 const glint=elf?'#cfffd6':'#ffefca';let L=x-radius,W=radius*2,Y=y;
 const r=(a,b,w,h,color)=>{if(w>0&&h>0){board.fillStyle=color;board.fillRect(Math.round(a),Math.round(b),w,h)}};
 board.globalAlpha=help?.72:1;
 r(L+4,Y+4,W-8,9,ink); r(L+5,Y+6,W-10,6,edge);
 r(L,Y,W,9,ink);r(L+1,Y-1,W-2,1,ink);r(L+1,Y+1,W-2,6,main);
 r(L+2,Y+1,W-4,2,glint);r(L+1,Y+6,W-2,1,edge);
 if(radius>30)for(let side of [-1,1]){
   let xx=x+side*(radius-8);
   r(xx-2,Y+4,5,1,ink);r(xx-1,Y+3,3,3,ink);r(xx,Y+4,1,1,'#ffdc6f');
   r(xx-1,Y+9,3,2,'#f9c774');
 }
 if(help)for(let j=L+3;j<L+W-5;j+=7)r(j,Y-4,4,2,'#fffde2');
 board.globalAlpha=1;
}

// One set of controls maps to a different arm drawing for each pose.
const moodButtons=[...document.querySelectorAll('[data-mood]')];
const moodPrefix={stand:'',seat:'',cross:'cross-',knees:'knees-',ledge:'card-',side:'side-'};
function markMood(){
 for(const button of moodButtons){
    const key=button.dataset.mood;
    if(button.dataset.costume!==name){
       const swatch=ASSETS[name+'/'+key];
       button.querySelector('img').src=swatch?.moodPic||swatch?.thumb||ASSETS[name+'/'+skin.home].face;
       button.dataset.costume=name
    }
    button.disabled=!!(game||costume||drag||!clips[moodPrefix[selectedPose]+key]);
    button.setAttribute('aria-pressed',String(goal===moodPrefix[selectedPose]+key))
 }
}
function playMood(key){
 if(!cur||costume||drag||game)return;
 const id=moodPrefix[selectedPose]+key,source=clips[cur.id];
 if(!clips[id])return;
 let arrival=0;
 if(key==='beaming'&&source.smileLink&&source.from===selectedPose){
    arrival=source.smileLink[atlasCell(frame)]||0
 }
 clearTimeout(clickTimer);clicks=0;
 request(id,false,true);
 returnPose=selectedPose;
 if(arrival&&cur.id===id){
    elapsed=arrival;frame=-1;draw()
 }
}
for(let b of moodButtons)b.onclick=()=>playMood(b.dataset.mood);
