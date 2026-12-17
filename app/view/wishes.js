// Stage-only surprises. The character and the transparent exports keep their
// original silhouettes. Anchors come from the same prop transforms as the cels.
const wishes=$('#wishes'),fx=wishes.getContext('2d');
const props=@@PROP_POINTS@@;
const special={shoulder:['star','点天空放烟花，连点三次试试'],powpow:['candy','点画面空白处，接住飞来的彩糖'],parcel:['snow','点礼盒旁的天空，下一场小雪'],snowglobe:['snow','点天空，和她一起摇出雪花'],snowjar:['snow','点天空，给水晶球添一场雪'],musicbox:['note','点画面空白处，和八音盒合奏'],bells:['note','点画面空白处，和铃铛轮流演奏']};
const signaturesFX={
 clove:['moth','轻点天空，让蝴蝶飞向指尖'],
 heartseeker:['heart','轻点天空，送一颗糖果爱心'],
 star:['star','轻点天空，点亮一颗星星'],
 crimson:['crown','轻点天空，撒下金色小王冠'],
 firecracker:['lantern','轻点天空，放一盏小灯笼']
};
let wishesOn=[],wishCount=0,wishClock=0,lastWish=-3000;
function currentSpecial(){
 if(visits.active||costume||drag||stage.dataset.scene==='grid')return;
 return clips[cur.id]?.group==='专属互动'&&signaturesFX[name]||special[cur.id]
}
function tone(f,high=false){
 if(!sound||!ac||ac.state!=='running')return;
 const t=ac.currentTime;
 for(let n=0;n<(high?3:1);n++){
    const at=t+n*.073,o=ac.createOscillator(),v=ac.createGain();
    o.type='sine';o.frequency.value=f*[1,1.25,1.5][n];
    v.gain.setValueAtTime(.0001,at);v.gain.exponentialRampToValueAtTime(.072,at+.009);
    v.gain.exponentialRampToValueAtTime(.0001,at+.34);
    o.connect(v);v.connect(ac.destination);o.start(at);o.stop(at+.35)
 }
}
const motifs={
 moth:['kk.......kk','kvkk...kkvk','kwvvk.kvvwk','kvpvkkkvpvk','.kvcckccvk.','..kkbkbkk..','.kccvkvuuk.','.kwvkkkvwk.','..kk...kk..'],
 crown:['.....k.....','k...kwk...k','kwk.kyk.kwk','kyykyyykyyk','.kyyyryyyk.','.koyyyyyok.','.kwwyoyyok.','..kkkkkkk..'],
 lantern:['....k....','..kkkkk..','.koyyyok.','krppppprk','krwpppprk','krwpppprk','.krrrrrk.','..kyyyk..','...kkk...','....o....','....y....'],
 heart:['.kk.kk.','kwwkrpk','kwppprk','kpppprk','.kpprk.','..krk..','...k...'],
 star:['....k....','...kwk...','...kyk...','kkkyyykkk','kwwyyyyyk','.kkyyokk.','..kyyyk..','..kykyk..','.kkk.kkk.'],
 candy:['...kkkkk...','k.kwwppok.k','kckwppwokck','kbkpwwpokbk','kckwwppokck','k.kpppork.k','...kkkkk...'],
 snow:['....b....','.w..c..w.','..b.c.b..','...wcw...','bccwwwccb','...wcw...','..b.c.b..','.w..c..w.','....b....'],
 note:['...kkkkk','...kccck','...kbkkk','...kck..','...kck..','.kkkck..','kwpprk..','kppprk..','.kkkk...']
};
const tones=['#ff4f94','#fdc034','#42defb','#ae95ff','#70ffdb'];
function pixelSign(k,x,y,z=1,n=0){
 if(z<1)return;
 const pal={v:'#ba7bfd',u:'#4acee8',k:'#311d4e',w:'#fffdeb',p:tones[n%5],r:'#cd2568',c:'#6dfcf9',b:'#418aea',o:'#ff943b',y:'#ffe059'};
 if(k==='lantern')pal.p='#ff5338';if(k==='moth')pal.p='#eaaffd';
 const rows=motifs[k];x=Math.round(x-rows[0].length*z/2);y=Math.round(y-rows.length*z/2);
 rows.forEach((row,j)=>{for(let i=0;i<row.length;i++)if(pal[row[i]]){
   fx.fillStyle=pal[row[i]];fx.fillRect(x+i*z,y+j*z,z,z)
 }})
}
stage.addEventListener('pointerdown',e=>{
 const kind=currentSpecial();
 if(!kind||paused||e.shiftKey||e.button!==0)return;
 const p=coords(e);
 const toy=props[cur.id]?.[frame];
 if(e.target===canvas&&ctx.getImageData(Math.floor(p.x),Math.floor(p.y),1,1).data[3]&&
    !(toy&&p.x>106&&p.y>42&&p.y<116))return;
 if(e.target!==stage&&e.target!==canvas)return;
 e.preventDefault();e.stopPropagation();
 const r=stage.getBoundingClientRect(),tx=(e.clientX-r.left)*320/r.width,ty=(e.clientY-r.top)*208/r.height;
 let x=Math.max(13,Math.min(307,tx)),y=Math.max(15,Math.min(193,ty));
 const [sx,sy]=toy||[80,102];
 const a=80+shift+sx,b=24+height+sy;
 if(Math.abs(tx-160-shift)<47&&ty<173+height&&ty>25+height){
   x=160+shift+(shift>0?-1:1)*98;y=33+Math.random()*39
 }
 if(wishClock-lastWish<90)return;
 if(wishClock-lastWish>1900)wishCount=0;
 lastWish=wishClock;
 const n=wishCount++,love=n%3===2;
 if(wishesOn.length>=10)wishesOn.shift();
 wishesOn.push({a,b,x,y,k:kind[0],start:wishClock,n,love,dur:220+Math.hypot(x-a,y-b)*.74});
 tone([523.25,659.26,783.99,880,1046.5,880,784,659.26][n%8],love)
},true);
function wishTick(dt){
 const spec=currentSpecial();
 stage.classList.toggle('wishing',!!spec&&!paused);
 if(!spec){wishesOn.length=0;wishCount=0;lastWish=-3000}
 if(!wishesOn.length){wishes.hidden=true;return}
 wishes.hidden=false;
 if(!paused&&!document.hidden)wishClock+=dt;
 fx.clearRect(0,0,320,208);
 wishesOn=wishesOn.filter(u=>wishClock-u.start<u.dur+1060);
 for(const {a,b,x,y,k,start,dur,n,love} of wishesOn){
   const age=wishClock-start;
   if(age<dur){
      for(let m=5;m>=0;m--){
        const t=(age-m*24)/dur;if(t<0)continue;
        const u=a+(x-a)*t,v=b+(y-b)*t-Math.min(45,Math.min(y,b)*.7)*4*t*(1-t);
        if(!m)pixelSign(k,u,v,1,n);else{fx.fillStyle=tones[(m+n)%5];fx.fillRect(Math.round(u),Math.round(v),m<3?3:2,2)}
      }
      continue
   }
   const t=(age-dur)/1060,s=1-(1-t)**4,N=love?23:14;
   for(let j=0;j<N;j++){
      const q=j*Math.PI*2/N+.17*n,h=(21+6*(j%3))*s;
      let u=x+Math.cos(q)*h,v=y+Math.sin(q)*h+22*t*t;
      if(love){
         u=x+38*s*Math.sin(q)**3;
         v=y-2.2*s*(13*Math.cos(q)-5*Math.cos(2*q)-2*Math.cos(3*q)-Math.cos(4*q))+13*t*t
      }
      const z=(1-t)*(3+j%3);if(z<.6)continue;
      if(j%4===0&&t>.085&&t<.71)pixelSign(k,u,v,1,n+j);
      else{
        fx.fillStyle=tones[(n+j)%5];
        const xx=Math.round(u),yy=Math.round(v),zz=Math.round(z);
        fx.fillRect(xx-zz,yy,2*zz+1,1);fx.fillRect(xx,yy-zz,1,2*zz+1);
        fx.fillStyle='#fff5d2';fx.fillRect(xx,yy,2,2)
      }
   }
   const z=t<.15?Math.round(t*18):t<.55?2:t<.83?1:0;
   pixelSign(love?'heart':k,x,y-11*t,z,love?0:n)
 }
}
