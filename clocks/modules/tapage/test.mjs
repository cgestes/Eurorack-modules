// Run the exact transport embedded in the offline prototype with stock Node.
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { test } from 'node:test';
import { strict as assert } from 'node:assert';

const html = readFileSync(new URL('./Tapage.html',import.meta.url),'utf8');
const code = html.split('<script id="transport">')[1].split('</script>')[0];
const {Transport, outputs, GRID, LENGTHS, DURATIONS, RATIOS} = runInNewContext(
  code+';({Transport,outputs,GRID,LENGTHS,DURATIONS,RATIOS})');
function near(a,b) { assert.ok(Math.abs(a-b)<1e-7, a+' != '+b) }
function playing(bpm=120, length=8) {
  const t = new Transport(bpm,length);
  t.start();
  return t;
}

test('two 4-bar patterns have exact clock ratios, gate, reset and downbeats',()=>{
  const t = new Transport(120,4), counts = Array(10).fill(0);
  function observe(s,offset,reset) {
    outputs(s,reset).forEach((on,i)=>{if(on) counts[i]++});
  }
  t.start(observe);
  t.advance(16-1e-5,observe);
  assert.deepEqual(counts,[32,64,128,768,1,768,96,16,8,2]);
  t.advance(.00001);
  assert.deepEqual([t.pattern,t.bar,t.beat],[3,1,1]);
});

test('each boundary is strictly future even on beat one, including an edit just before it',()=>{
  for (const [when,beats] of [['beat',1],['bar',4],['ptn',32]]) {
    const t=playing();
    t.arm(108,when,0);
    t.advance(beats/2-.00001);
    near(t.bpm,120);
    t.arm(119,when,0);
    t.advance(.00001);
    near(t.bpm,119);
    assert.equal(t.edge(when),beats*2);
  }
});

test('a length change leaves the scheduled output change and ramp at the original end',()=>{
  for (const length of LENGTHS) {
    const t=playing(120,length);
    t.advance(.6);
    t.arm(132,'ptn',2);
    t.setOutput(0,'5:4','ptn');
    t.setLength(1);
    t.advance(2*length-.6);
    assert.equal(t.clocks[0].ratio.label,'5:4');
    assert.equal(t.clocks[0].origin,4*length*GRID);
    assert.deepEqual([t.pattern,t.bar,t.beat,t.length],[2,1,1,1]);
    assert.equal(t.glide.start,4*length);
    assert.equal(t.nextPattern,4*length+4);
  }
});

test('linear-in-beat ramps land on the requested downbeat over the full BPM range',()=>{
  for(const bars of DURATIONS.slice(1)) for (const [a,b] of [[40,240],[240,40],[128,128.1],[128,120]]) {
    const t=playing(a);
    t.arm(b,'bar',bars);
    const seconds=60*4*bars/(b-a)*Math.log(b/a);
    const total=240/a+seconds;
    let last=-1,edges=0;
    // Feed irregular wall-clock slices to catch lost edges across late frames.
    let time=0;
    while (time<total) {
      const dt=Math.min(total-time,[.007,.019,.27,.005,.033][edges%5]);
      t.advance(dt,(s,offset)=>{
        assert.ok(time+offset>last);
        last=time+offset;
        edges++;
        if(s.phase===4+2*bars) near(s.bpm,(a+b)/2);
      });
      time+=dt;
    }
    near(t.phase,4+4*bars); near(t.bpm,b); near(last,total);
    assert.equal(t.glide,null);
    assert.equal(edges,(4+4*bars)*24);
  }
});

test('one jack and tempo can be armed and cancelled independently',()=>{
  const t=playing();
  t.setOutput(0,'÷4','beat'); t.arm(136,'bar',4); t.setOutput(0,'×1','ptn');
  assert.equal(t.clocks[0].pending,null);
  assert.equal(t.queued.target,136);
  t.setOutput(0,'×4','ptn'); t.cancelTempo();
  assert.equal(t.queued,null); assert.equal(t.clocks[0].pending.at,32);
});

test('a later ramp takes over from the sounding value, cancelling holds instantaneous BPM',()=>{
  const t=playing();
  t.arm(136,'bar',4);
  t.advance(2.6);
  t.arm(100,'bar',1);
  t.advance(2,(s)=>{
    if(s.phase===8) {near(s.bpm,124); assert.equal(s.glide.target,100)}
  });
  const held=t.bpm;
  assert.ok(held>100 && held<124);
  t.cancelTempo();
  t.advance(8); near(t.bpm,held);
});

test('temporary bends retain phase correction, leave the base and queued target intact',()=>{
  for(const sign of [-1,1]) {
    const t=playing();
    t.arm(140,'bar',1);
    t.bend=sign;
    t.advance(1);
    near(t.phase,2*(1+.03*sign));
    t.bend=0;
    near(t.bpm,120);
    t.advance((4-t.phase)/2);
    assert.equal(t.glide.start,4);
    assert.equal(t.glide.target,140);
  }
});

test('stop rewinds and drops all pending output, stopped edits are safe, start retriggers once',()=>{
  const t=playing();
  t.advance(1); t.arm(130,'beat',0); t.setOutput(0,'3:2','beat'); t.setLength(2);
  t.rewind();
  t.advance(3,()=>assert.fail('stopped edge'));
  assert.equal(t.clocks[0].pending,null); assert.equal(t.queued,null);
  assert.deepEqual([t.phase,t.bar,t.beat,t.pattern,t.length],[0,1,1,1,2]);
  t.arm(500,'ptn',1); near(t.bpm,240);
  t.arm(10,'beat',1); near(t.bpm,40);
  let starts=0; const count=()=>starts++;
  t.start(count); t.start(count); assert.equal(starts,1);
});

test('pattern number wraps cleanly after ninety-nine and a queued output edit still lands',()=>{
  const t=playing(120,1);
  t.advance(196); assert.equal(t.pattern,99);
  t.setOutput(0,'÷2','ptn');
  t.advance(2,(s,_,reset)=>assert.equal(reset,false));
  assert.equal(t.pattern,1); assert.equal(t.clocks[0].ratio.label,'÷2'); assert.equal(t.nextPattern,400);
  assert(t.running);
});

const slots=[0,1,2,5,6,7];
test('all six jacks support every ratio with exact pulse spacing across pattern wraps',()=>{
  const counts={'OFF':0,'÷16':3,'÷8':6,'÷4':12,'÷2':24,'2:3':32,'×1':48,'5:4':60,'3:2':72,
    '7:4':84,'×2':96,'×3':144,'×4':192,'×6':288,'×8':384,'×12':576,'×16':768,'×24':1152};
  assert.equal(RATIOS.length,Object.keys(counts).length);
  for (const [label,total] of Object.entries(counts)) {
    const t=new Transport(120,1), log=Array.from({length:10},()=>[]);
    for (let i=0;i<6;i++) t.setOutput(i,label,'bar');
    function collect(s,time,reset) {
      outputs(s,reset).forEach((on,i)=>{if(on) log[i].push(time)});
    }
    t.start(collect); t.advance(24-.0001,collect);
    for (const slot of slots) {
      assert.equal(log[slot].length,total,label);
      log[slot].forEach((dt,i)=>near(dt,i*24/total));
    }
    assert.deepEqual([log[4].length,log[8].length,log[9].length],[1,12,12]);
    near(t.bpm,120);
    assert.equal(t.pattern,12);
    t.rewind();
    assert.ok(t.clocks.every(c=>c.ratio.label===label));
    t.start();
    assert.ok(slots.every((_,i)=>t.pulse(i)===(total>0)));
  }
});

test('each pair of settings switches once on a beat with a simultaneous tempo step',()=>{
  for (const old of RATIOS) for (const target of RATIOS) {
    if (old===target) continue;
    const t=new Transport(120);
    t.setOutput(5,old.label,'beat'); t.start();
    t.advance(.4999); t.setOutput(5,target.label,'beat');
    t.arm(96,'beat',0);
    let changes=0, triggers=0;
    t.advance(.625,(s,elapsed,reset)=>{
      const e=outputs(s,reset);
      if(s.phase===1) {
        changes++;
        near(elapsed,.0001);
        assert.ok(e[0]&&e[1]&&e[2]&&e[3]&&!e[4]&&e[5]&&e[6]&&!e[8]&&!e[9]);
        assert.equal(e[7],target.n>0);
        assert.equal(s.clocks[5].ratio.label,target.label);
        near(s.bpm,96);
      }
      if(e[7]) triggers++;
    });
    assert.equal(changes,1);
    assert.equal(triggers,Math.ceil(target.n/target.d));
  }
});

test('independent edits can land on three boundaries, with no reset of a running 2:3',()=>{
  const t=new Transport(120,2);
  t.setOutput(0,'2:3'); t.start();
  t.setOutput(1,'×4','beat');
  t.setOutput(2,'5:4','bar');
  t.setOutput(3,'OFF','ptn');
  t.setOutput(4,'×16','beat');
  t.setOutput(4,'7:4','ptn');
  t.setOutput(5,'×8','bar');
  t.setOutput(5,'÷2','beat');
  const pulses=[];
  t.advance(4.6,(s,elapsed,reset)=>{
    if (s.pulse(0)) pulses.push(s.phase);
    const check=labels=>assert.deepEqual(Array.from(s.clocks,c=>c.ratio.label),labels);
    if (s.phase===1) check(['2:3','×4','×4','×24','×3','÷2']);
    if (s.phase===4) check(['2:3','×4','5:4','×24','×3','÷2']);
    if (s.phase===8) {
      check(['2:3','×4','5:4','OFF','7:4','÷2']);
      assert.deepEqual([...outputs(s,reset)],[false,true,true,true,false,false,true,true,true,true]);
    }
  });
  assert.deepEqual(pulses,[1.5,3,4.5,6,7.5,9]);
  assert.ok(t.clocks.every(c=>!c.pending));
});

test('forecasting queued changes leaves live clocks and their pending edits untouched',()=>{
  const t=playing();
  t.advance(.46);
  t.setOutput(3,'7:4','beat'); t.setOutput(0,'OFF','beat');
  const before=JSON.stringify(t), forecast=t.preview();
  forecast.advance(.09);
  assert.equal(forecast.clocks[3].ratio.label,'7:4');
  assert.equal(forecast.clocks[0].ratio.label,'OFF');
  assert.equal(JSON.stringify(t),before);
  t.advance(.09);
  assert.equal(JSON.stringify(t),JSON.stringify(forecast));
});

test('5:4 and 7:4 follow exact ramp time through irregular frames alongside 24 PPQN',()=>{
  const t=playing(120);
  t.setOutput(0,'5:4','bar'); t.setOutput(1,'7:4','bar'); t.arm(136,'bar',4);
  let seconds=0,last=-1,quints=0,sevens=0,clocks=0;
  while (t.phase<20) {
    const dt=seconds<2?.093:.017;
    t.advance(dt,(s,offset)=>{
      const time=seconds+offset;
      assert.ok(time>last);
      last=time;
      if(s.phase<4 || s.phase>=20) return;
      const e=outputs(s,false);
      const check=beat=>near(time,2+60*Math.log1p(beat/120));
      if(e[5]) check(clocks++/24);
      if(e[0]) check(quints++*4/5);
      if(e[1]) check(sevens++*4/7);
    });
    seconds+=dt;
  }
  assert.deepEqual([quints,sevens,clocks],[20,28,384]);
  near(t.bpm,136);
});

test('meter changes latch at the old pattern edge and rebase bars without resetting clocks',()=>{
  const t=new Transport(120), bars=[], patterns=[], reset=[], sync=[];
  t.setMeter(5,3);
  const observe=(s,_,start)=>{
    const event=outputs(s,start);
    if(event[8]) bars.push(s.phase);
    if(event[9]) patterns.push([s.phase,s.pattern]);
    if(event[4]) reset.push(s.phase);
    if(event[7]) sync.push(s.phase);
  };
  t.start(observe);
  t.advance(2.4,observe);
  assert.deepEqual([t.beat,t.bar,t.edge('bar'),t.nextPattern],[5,1,5,15]);
  t.setOutput(0,'5:4','ptn');
  t.setMeter(7,2);
  assert.deepEqual([t.beats,t.length,t.nextPattern],[5,3,15]);
  const forecast=t.preview();
  forecast.advance(5.1);
  assert.deepEqual([forecast.beats,forecast.pattern,forecast.nextPattern],[7,2,29]);
  assert.equal(t.nextPattern,15);
  t.advance(5.1,observe);
  assert.deepEqual([t.pattern,t.bar,t.beat,t.edge('bar'),t.nextPattern],[2,1,1,22,29]);
  assert.equal(t.clocks[0].origin,15*GRID);
  t.advance(7,observe);
  assert.deepEqual(bars,[0,5,10,15,22,29]);
  assert.deepEqual(patterns,[[0,1],[15,2],[29,3]]);
  assert.deepEqual(reset,[0]);
  assert.deepEqual(sync,Array.from({length:15},(_,i)=>i*2));
});

test('queued ramps take the incoming meter, and stop accepts the entire pending structure',()=>{
  const t=playing(120,1);
  t.arm(160,'ptn',2);
  t.setMeter(3,5);
  t.advance(2);
  assert.deepEqual([t.glide.start,t.glide.end,t.pattern,t.bar,t.beat],[4,10,2,1,1]);
  t.advance(60*Math.log(160/120)/(40/6));
  near(t.phase,10);
  near(t.bpm,160);
  assert.equal(t.bar,3);
  t.setMeter(16,32);
  t.setLength(9);
  t.rewind();
  assert.deepEqual([t.beats,t.length,t.nextPattern],[16,9,144]);
  assert.deepEqual([t.nextBeats,t.nextLength],[null,null]);
  for(const meter of [[0,2],[17,2],[1,1.5],[1,33],[1,0],[1,NaN]])
    assert.throws(()=>t.setMeter(...meter),/clock structure/);
});
