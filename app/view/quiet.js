// Both small behaviours share the foreground clock. Automatic skits count
// towards the nap timer, but only a quiet, unoccupied pose may react.
function createQuietClock(random=Math.random) {
  let near=false,dwell=null,look=null,cooldown=0,napIn=180000;
  function cancelLook(){
    dwell=null;look=null;
  }
  function touch(){
    cancelLook();
    napIn=180000;
  }
  function leave(){
    near=false;dwell=null;
  }
  function move(x,y,idle){
    const distance=Math.hypot((x-80)/100,(y-80)/92);
    if(distance>(near?1.09:1))return leave();
    if(!near&&idle&&!cooldown&&!look)dwell={x,y,ms:0};
    near=true;
    if(dwell&&Math.hypot(x-dwell.x,y-dwell.y)>5)dwell={x,y,ms:0};
  }
  function tick(dt,running,idle){
    if(!running){cancelLook();return;}
    napIn=Math.max(0,napIn-dt);
    cooldown=Math.max(0,cooldown-dt);
    if(!idle){cancelLook();return;}
    if(look){
      look.ms+=dt;
      if(look.ms>=1400)look=null;
      return;
    }
    if(dwell){
      dwell.ms+=dt;
      if(dwell.ms>=350){
        look={direction:dwell.x<80?-1:1,ms:0};
        dwell=null;cooldown=25000;
      }
      return;
    }
    if(napIn===0){
      napIn=(8+4*random())*60000;
      return 'nap';
    }
  }
  return {move,leave,touch,tick,cancelLook,get look(){return look},get focused(){return !!(look||dwell)}};
}
function glanceCell(ms,direction,mirror=false){
  const right=mirror?direction<0:direction>0;
  return (right?16:0)+Math.max(0,Math.min(15,Math.floor(ms*16/1400)));
}
function napClip(look,pose){
  return pose==='ledge'?'card-doze':look==='chunky'?'doze':'nap';
}
if(typeof module!=='undefined'&&module.exports)module.exports={createQuietClock,glanceCell,napClip};
