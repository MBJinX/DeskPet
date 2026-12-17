const test = require('node:test');
const assert = require('node:assert/strict');
const {createVisitPlanner,visitPositions,sillPositions,createFloatingBubbles} = require('./visits.js');
const {scenes} = require('../visits/visits.json');
const roster = scenes.filter(s=>s.visitor!=='*').map(s=>s.visitor);
const minute=60000;

test('only foreground time counts and due invitations wait for an idle pose',()=>{
  for(const fraction of [0,.25,.75,.999]){
    const p=createVisitPlanner(scenes,roster,()=>fraction);
    for(const delay of [(5+5*fraction)*minute,(20+20*fraction)*minute]){
      assert.equal(p.advance(60*minute,false,true),false);
      assert.equal(p.advance(delay-1,true,true),false);
      assert.equal(p.advance(2,true,false),false);
      assert.equal(p.advance(0,false,true),false);
      assert.equal(p.advance(0,true,true),true);
      p.invite('classic');
    }
  }
});
test('all eight hosts welcome the preferred friend first, alternating guests and stories',()=>{
  assert.equal(new Set(roster).size,8);
  for(const host of roster){
    let seed=243;
    const p=createVisitPlanner(scenes,roster,()=>((seed=seed*37%997)/997));
    const favorite=host==='clove'?'classic':'clove';
    let last=null;
    const seen=new Set();
    for(let i=0;i<100;i++){
      const v=p.invite(host);
      assert.notEqual(v.scene.motion,"still");
      assert.notEqual(v.guest,host);
      assert.notEqual(v.guest,last?.guest);
      assert.notEqual(v.scene.id,last?.scene.id);
      assert.equal(v.guest===favorite,i%2===0);
      if(!seen.has(v.guest))assert.equal(v.scene.visitor,v.guest);
      if(v.guest==='clove'&&!seen.has('clove'))assert.equal(v.scene.id,'moth');
      seen.add(v.guest);
      last=v;
    }
    assert.equal(seen.size,7);
  }
});
test('manual previews work for any other look and cannot invite the host',()=>{
  const p=createVisitPlanner(scenes,roster,()=>.5);
  assert.equal(p.invite('classic','classic'),undefined);
  assert.equal(p.invite('clove','bad-key'),undefined);
  for(const guest of roster){
    const host=guest==='classic'?'elf':'classic';
    assert.equal(p.invite(host,guest).scene.visitor,guest);
    assert.equal(p.invite(host,guest).scene.visitor,'*');
  }
});
test('guests enter from the emptier side and leave the host on its original anchor',()=>{
  for(const x of [81,130,160,207,239]){
    for(const y of [83,104,125]){
      const anchor={x,y};
      const opening=visitPositions(0,anchor),pair=visitPositions(4100,anchor);
      assert.equal(opening.side,x>160?-1:1);
      assert.deepEqual(opening.host,{x,y,size:160});
      assert.deepEqual(visitPositions(9999,anchor),opening);
      assert.equal(Math.abs(pair.guest.x-pair.host.x),140);
      assert.equal(pair.host.y,pair.guest.y);
      assert.equal(pair.host.y+Math.round(pair.host.size*73/160),175);
      for(let t=0;t<=10000;t+=50){
        const pos=visitPositions(t,anchor);
        assert(pos.host.x>=80&&pos.host.x<=240);
        assert.equal(Math.sign(pos.guest.x-pos.host.x),opening.side);
      }
    }
  }
});
test('three decorative bubbles drift, pause, pop once each and clear with the clip',()=>{
  const b=createFloatingBubbles(),clip={id:'bubble'};
  assert.equal(b.pop(100,100),false);
  const born=b.tick(clip,500,160,116);
  assert.equal(born.length,3);
  assert.equal(born.filter(q=>q.t>=0).length,1);
  const {x,y}=born[0];
  b.tick(clip,500,160,116);
  assert(born[0].x>x&&born[0].y<y);
  const shown=b.tick(clip,800,160,116);
  const paused=JSON.stringify(shown);
  assert.equal(JSON.stringify(b.tick(clip,0,160,116)),paused);
  for(const point of shown){
    assert(b.pop(point.x,point.y));
    assert.equal(b.pop(point.x,point.y),false);
  }
  assert.deepEqual(b.tick(clip,411,160,116),[]);
  assert.deepEqual(b.tick(clip,1000,160,116),[]);
  assert.equal(b.tick({id:'card-bubble'},480,180,114).length,3);
  assert.deepEqual(b.tick(null,10,180,114),[]);
});

test('a night background or local night hours favor quiet routines',()=>{
  const {readFileSync}=require('node:fs');
  const {runInNewContext}=require('node:vm');
  const daily=readFileSync(require.resolve('./daily.js'),'utf8');
  // The daily controller wires controls once, before the first pose starts.
  const browser={order:[],$:()=>({getContext(){}}),document:{addEventListener(){},querySelectorAll(){return []}}};
  runInNewContext(daily,browser);
  const routines=runInNewContext("Object.values(skits).flat().join(' ')",browser);
  assert.doesNotMatch(routines,/(^| )(nap|doze|card-doze)( |$)/);
  for(const [hour,scene,night] of [[5,'day',true],[6,'day',false],[16,'night',true],[21,'day',false],[22,'day',true]]){
    const preferred=browser.dailyFavorites(hour,scene);
    assert.equal(preferred.has('blanket'),night);
    assert.equal(preferred.has('story'),night);
    assert.equal(preferred.has('sketch'),!night);
    assert.equal(preferred.has('airmail'),!night);
  }
});

test('the sill is a separate invitation and never consumes a signature scene',()=>{
  const p=createVisitPlanner(scenes,roster,()=>.9);
  assert.equal(p.invite('classic',null,true).scene.id,'sill');
  assert.equal(p.invite('classic','clove',false).scene.id,'moth');
  assert.equal(p.invite('classic','clove',true).scene.id,'sill');
  const next=p.invite('classic','clove');
  assert.equal(next.scene.visitor,'*');
  assert.notEqual(next.scene.motion,'still');
  for(const key of roster){
    const host=key==='classic'?'clove':'classic';
    assert.equal(p.invite(host,key,true).scene.motion,'still');
  }
});

test('both sit bones meet the same wide sill and the host returns to its own seat',()=>{
  for(const x of [81,160,239])for(const y of [83,104,125]){
    const anchor={x,y},start=sillPositions(0,anchor);
    assert.deepEqual(start,sillPositions(10000,anchor));
    assert.equal(start.width,126);
    assert.deepEqual(start.host,{...anchor,size:160});
    for(let time=2500;time<=8180;time+=40){
      const p=sillPositions(time,anchor);
      assert.equal(p.width,280);
      assert.equal(p.y,y+40);
      assert.equal(p.host.y+p.host.size/4,p.y);
      assert.equal(p.guest.y+p.guest.size/4,p.y);
      assert.equal((p.guest.x-p.host.x)*p.side,132);
      for(const actor of [p.host,p.guest]){
        assert.ok(actor.x-actor.size/2>=p.left);
        assert.ok(actor.x+actor.size/2<=p.left+p.width);
      }
    }
  }
});
