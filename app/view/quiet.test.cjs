const test=require('node:test');
const assert=require('node:assert/strict');
const {createQuietClock,glanceCell,napClip}=require('./quiet.js');

test('a glance needs a live pointer entry, a quiet pose and 350 ms of dwell',()=>{
  const q=createQuietClock();
  q.tick(30000,true,true);
  assert.equal(q.focused,false);
  q.move(40,78,false);
  q.tick(500,true,true);
  assert.equal(q.focused,false);
  q.leave();
  q.move(40,78,true);
  q.tick(310,true,true);
  q.move(28,80,true);
  q.tick(349,true,true);
  assert.equal(q.look,null);
  q.tick(1,true,true);
  assert.deepEqual(q.look,{direction:-1,ms:0});
  q.tick(1399,true,true);
  assert.ok(q.look);
  q.tick(1,true,true);
  assert.equal(q.look,null);
  assert.equal(q.focused,false);
});

test('lingering, re-entering too early or interrupting cannot produce a second look',()=>{
  const q=createQuietClock();
  q.move(45,70,true);q.tick(350,true,true);
  assert.equal(q.look.direction,-1);
  q.touch();
  assert.equal(q.look,null);
  q.tick(24999,true,true);
  q.leave();q.move(110,70,true);q.tick(600,true,true);
  assert.equal(q.look,null);
  q.move(125,80,true);q.tick(500,true,true);
  assert.equal(q.look,null);
  q.move(220,80,true);q.move(125,80,true);q.tick(350,true,true);
  assert.equal(q.look.direction,1);
  q.tick(10,false,true);
  assert.equal(q.look,null);
});

test('glance cells span exactly sixteen frames and mirror for opposite seats',()=>{
  for(let f=0;f<16;f++){
    const ms=f*1400/16;
    assert.equal(glanceCell(ms,-1),f);
    assert.equal(glanceCell(ms,1),f+16);
    assert.equal(glanceCell(ms,-1,true),f+16);
    assert.equal(glanceCell(ms,1,true),f);
  }
  assert.equal(glanceCell(1400,1),31);
});

test('the first nap waits three foreground minutes, then waits for a free pose',()=>{
  const q=createQuietClock();
  assert.equal(q.tick(180000,false,true),undefined);
  assert.equal(q.tick(179999,true,true),undefined);
  assert.equal(q.tick(3000,true,false),undefined);
  assert.equal(q.tick(0,true,true),'nap');
  assert.equal(q.tick(0,true,true),undefined);
  assert.equal(napClip('classic','stand'),'nap');
  assert.equal(napClip('chunky','seat'),'doze');
  assert.equal(napClip('chunky','ledge'),'card-doze');
  assert.equal(napClip('clove','ledge'),'card-doze');
});

test('automatic skits do not postpone naps, user activity restarts the idle timer',()=>{
  for(const rand of [0,.4,.999]){
    const q=createQuietClock(()=>rand);
    q.tick(179999,true,true);q.touch();
    assert.equal(q.tick(1,true,true),undefined);
    assert.equal(q.tick(179998,true,false),undefined);
    assert.equal(q.tick(1,true,true),'nap');
    assert.equal(q.tick((8+rand*4)*60000-1,true,true),undefined);
    assert.equal(q.tick(2,true,true),'nap');
  }
});
