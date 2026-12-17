// Browser timings are in foreground milliseconds, independent of playback speed.
// A due invitation waits for a resting pose instead of interrupting an action.
function createVisitPlanner(scenes, roster, random=Math.random) {
  const choose=options=>options[Math.floor(random()*options.length)];
  const seen=new Map();
  let previous=null, remaining=(5+5*random())*60000;
  function advance(dt,available,idle) {
    if (!available) return false;
    remaining=Math.max(0,remaining-dt);
    return idle && remaining===0;
  }
  function favorite(host) {return host==='clove'?'classic':'clove';}
  function invite(host,requested,atSill=false) {
    const preferred=favorite(host);
    const others=roster.filter(k=>k!==host&&k!==previous?.guest);
    // Alternating a familiar face with another friend keeps Clove at about
    // half the visits, without her appearing twice in a row.
    const guest=requested|| (others.includes(preferred)?preferred:choose(others));
    if(!roster.includes(guest)||guest===host)return;
    const unique=scenes.find(s=>s.visitor===guest);
    const shared=scenes.filter(s=>s.visitor==='*'&&s.motion!=='still'&&s!==previous?.scene&&s!==seen.get(guest));
    const scene=atSill?scenes.find(s=>s.motion==='still'):seen.get(guest)===unique?choose(shared):unique;
    previous={guest,scene};
    if(!atSill)seen.set(guest,scene);
    remaining=(20+20*random())*60000;
    return previous;
  }
  return {advance,invite,favorite};
}

// Stage coordinates always refer to 320 × 208. The host's real sprite,
// including its saved seat, is left where the player put it.
function visitPositions(t,anchor) {
  const side=anchor.x>160?-1:1, from=160+220*side, peek=160+150*side;
  const prog=(a,b)=>Math.max(0,Math.min(1,(t-a)/(b-a)));
  const smooth=u=>u*u*(3-2*u);
  const blend=(a,b,u)=>a+(b-a)*u;
  const hop=u=>4*u*(1-u);
  const step=prog(1080,2270), returning=prog(8660,9890);
  const offset=smooth(prog(1080,2270))-smooth(prog(8660,9380));
  const h=160-70*side, g=160+70*side;
  const host={
    x:blend(anchor.x,h,offset),
    y:blend(anchor.y,112,offset)-hop(offset)*2,
    size:blend(160,138,offset)
  };
  const guest={
    x:blend(blend(blend(from,peek,smooth(prog(0,530))),g,smooth(step)),from,smooth(returning)),
    y:112+2*hop(prog(530,1070))-2*hop(step)-2*hop(returning),
    size:138
  };
  return {host,guest,side,offset};
}

// The sill extends from the host's existing seat. Both seated poses have
// their hip joint 40 pixels below center on a 160-pixel frame.
function sillPositions(t,anchor){
  const side=anchor.x>160?-1:1;
  function progress(a,b){
    const u=Math.max(0,Math.min(1,(t-a)/(b-a)));
    return u*u*(3-2*u);
  }
  const mix=(a,b,u)=>a+(b-a)*u;
  // Reach the edge just before the visitor steps in, then make room on
  // the same side when it is time to leave.
  const open=progress(0,760)-progress(9480,10000);
  const lip=20*(progress(0,440)-progress(1030,1740)+progress(8650,9380)-progress(9560,10000));
  const hostOffset=progress(590,1760)-progress(8660,9860);
  const y=anchor.y+40;
  const size=160-24*hostOffset;
  const host={x:mix(anchor.x,160-66*side,hostOffset),y:y-size/4,size};
  const near=mix(221,151,progress(0,610));
  const step=mix(near,66,progress(960,1880));
  const sit=progress(1880,2500)-progress(8180,8850);
  const guest={x:160+side*mix(step,221,progress(8850,9960)),
               y:Math.max(67,y-34-28*(1-sit)),size:136};
  const left=mix(anchor.x-63,20,open)-(side<0?lip:0);
  const right=mix(anchor.x+63,300,open)+(side>0?lip:0);
  return {host,guest,side,y,left,width:right-left};
}

function createFloatingBubbles(){
  let bubbles=[],last=null;
  function reset(){
    last=null;
    bubbles=[];
  }
  function tick(clip,dt,x,y){
    if(clip!==last)reset();
    if(!clip)return bubbles;
    if(!last){
      last=clip;
      const side=x>160?-1:1;
      bubbles=[0,1,2].map(i=>({t:-390-i*530,reach:side*[97,-84,69][i],size:[25,28,21][i]}));
    }
    bubbles=bubbles.filter(b=>{
      b.t+=dt;
      if(b.t<0)return true;
      if(b.pop!=null)return b.t-b.pop<410;
      b.x=Math.max(17,Math.min(303,x+b.reach*(1-Math.exp(-b.t/625))+5*Math.sin(b.t/225)));
      b.y=y-b.t*.038;
      return b.t<3100&&b.y>12;
    });
    return bubbles;
  }
  function pop(x,y){
    const b=bubbles.slice().reverse().find(b=>b.t>=0&&b.pop==null&&Math.hypot(b.x-x,b.y-y)<b.size/2+5);
    if(!b)return false;
    b.pop=b.t;
    return true;
  }
  return {reset,tick,pop};
}
if(typeof module!=='undefined'&&module.exports)module.exports={createVisitPlanner,visitPositions,sillPositions,createFloatingBubbles};
