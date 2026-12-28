// Run from the repository with Playwright available on NODE_PATH.
// --write also captures the panel and the input to the printable sheets.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const out=path.resolve(__dirname,'../../../../tmp/pdfs/bambam');
const html=path.join(__dirname,'index.html'),editor=path.join(__dirname,'../plus.html');
const write=process.argv.includes('--write');
const source=file=>fs.readFileSync(file,'utf8').match(/<script id="synth">[\s\S]*?<\/script>/)[0];
assert.equal(source(html),source(editor));
async function checkLibrary(page,file){
 const panel=file===html;
 const idle=()=>page.waitForFunction(()=>!!sound&&!(typeof queued==='number'?queued:pending));
 const click=async selector=>{await page.click(selector);await idle()};
 await page.setViewportSize({width:1190,height:960});
 await page.goto(pathToFileURL(file).href+'#jaw-drop');
 await idle();
 assert(await page.evaluate(()=>p.name==='Jaw drop'&&soundNames.length===80));
 await page.evaluate(()=>{p.b[0]=59;refresh()});
 await idle();
 await click(panel?'#repeat':'#loop');
 await page.waitForFunction(()=>player.current?.source.loop);
 await click('.browse');
 assert.equal(await page.locator('[data-sound]').count(),80);
 await click('[data-family="Brostep"]');
 assert.equal(await page.locator('[data-sound]').count(),20);
 await click('[data-sound="59"]');
 assert.match(await page.textContent('#s-limit'),/formant/);
 await page.mouse.move(0,0);
 if(!panel&&write)await page.locator('#sounds').screenshot({path:path.join(__dirname,'../docs/images/library.png')});
 await click('#s-loop');
 assert.equal(await page.textContent('#s-loop'),'Stop');
 await click('[data-sound="67"]');
 assert.equal(await page.textContent('.s-info strong'),'Ratio dive');
 assert(await page.evaluate(()=>!player.current&&p.b[0]===59));
 await page.keyboard.press('Escape');
 await page.waitForFunction(()=>!document.querySelector('#sounds').open&&player.current?.source.loop);
 assert(await page.evaluate(()=>p.name==='Jaw drop'&&p.b[0]===59));
 await click(panel?'#repeat':'#loop');
 await click('.browse');await click('#onlyLimits');
 assert.equal(await page.locator('[data-sound]').count(),14);
 await page.fill('#sounds input','missing-sound');
 assert(!await page.locator('#s-load').isVisible());
 await click('.s-empty button');
 await click('[data-family="Cymbals"]');
 assert.equal(await page.locator('[data-sound]').count(),8);
 await page.fill('#sounds input','big crash');
 assert.equal(await page.locator('[data-sound]').count(),1);
 await click('[data-sound="34"]');
 for(const width of [1440,840,651,390,320]){
   await page.setViewportSize({width,height:width===320?640:850});
   assert(await page.evaluate(()=>['#sounds','.s-top','.s-list','.s-info','.s-actions'].every(q=>{
     const el=document.querySelector(q);return el.scrollWidth<=el.clientWidth+1;
   })),'library overflow '+width);
 }
 await click('#s-load');
 assert.match(await page.textContent('#soundStrip .context'),/300 ms/);
 assert(await page.evaluate(()=>p.name==='Big crash'&&p.c[3]===300));
 if(panel)assert(await page.evaluate(()=>edit===2&&bank===2));
 await click('[aria-label="Next patch"]');
 assert(await page.evaluate(()=>p.name==='Backsplash'));
 await click('[aria-label="Previous patch"]');
 if(!panel){
   await click('[data-mode=original]');
   assert(await page.evaluate(()=>original().preset.name==='Big crash'));
   const download=page.waitForEvent('download');await click('#save');
   const file=await download;
   assert.equal(file.suggestedFilename(),'bambam-big-crash-108.wav');
   assert.equal(fs.readFileSync(await file.path()).length,44+4*Math.round(48000*60/108));
 }
 await page.goto(pathToFileURL(file).href+'#limits');
 await page.waitForFunction(()=>document.querySelector('#sounds').open);
 assert.equal(await page.locator('[data-sound]').count(),14);
 await click('#s-close');
 await page.goto(pathToFileURL(file).href+'#dubstep');
 await page.waitForFunction(()=>document.querySelector('#sounds').open);
 assert.equal(await page.locator('[data-sound]').count(),12);
 await click('#s-close');
 console.log(panel?'Panel':'Editor','library preview, loop, cancel, load, search, limits, navigation and phone widths passed.');
}

async function checkSideEditor(page){
  await page.setViewportSize({width:1320,height:1120});
  await page.goto(pathToFileURL(editor).href+'#reanimated');
  const idle=()=>page.waitForFunction(()=>!pending&&sound);
  const click=async selector=>{await page.click(selector);await idle()};
  await idle();
  assert(await page.evaluate(()=>patchIndex===16&&p.fx[4]===3&&p.b[0]===49&&p.channels[1].fold===92));
  assert.equal(await page.locator('.sideRow input').count(),6);
  if(write){
    await page.mouse.move(0,0);
    await page.screenshot({path:path.join(__dirname,'../docs/images/plus.png'),fullPage:true});
  }
  await click('#loop');
  await page.waitForFunction(()=>looping&&ac.currentTime>.05);
  await page.evaluate(()=>{window.initialMix=sound});
  await click('#muteSide');
  assert(await page.evaluate(()=>p.muteSide&&!sound.localSide&&sound.side.some(Boolean)&&
    sound.audio.every((x,j)=>x===initialMix.audio[j])&&sound.side.some((x,j)=>x!==initialMix.side[j])));
  await click('#muteSide');
  await click('[data-mode=side]');
  assert(await page.evaluate(()=>player.current.source.buffer.getChannelData(0).every((x,j)=>x===initialMix.side[j])));
  const download=page.waitForEvent('download');
  await click('#save');
  const file=await download;
  assert(fs.readFileSync(await file.path()).equals(fs.readFileSync(path.join(__dirname,'../audio/reanimated.wav'))));
  await click('[data-mode=mono]');
  for(const name of ['Punch','Bass','Texture']){
    for(const field of ['Widen','Side drive']){
      const el=page.getByLabel(name+' '+field,{exact:true});
      await el.press('End');await idle();
      assert.equal(await el.inputValue(),'100');
      assert(await page.evaluate(()=>player.current.source.buffer.getChannelData(1).every((x,j)=>x===initialMix.audio[j])));
    }
  }
  await click('#reset');
  assert(await page.evaluate(()=>sound.side.every((x,j)=>x===initialMix.side[j])));
  await click('#classic');await click('#sideBank');
  for(let i=1;i<=4;i++){
    await click('.patches button:nth-child('+i+')');
    assert(await page.evaluate(n=>patchIndex===15+n&&sound.localSide.some(Boolean),i));
  }
  await click('#loop');
  for(const width of [1141,896,821,651,390,320]){
    await page.setViewportSize({width,height:855});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&
      [...document.querySelectorAll('.sideRow,.banks,.path')].every(e=>e.scrollWidth<=e.clientWidth+1)),'editor '+width);
    const labels=page.getByRole('slider',{name:/^Punch (Pitch )?Decay$/}).locator('.lbl');
    const [pitch,amp]=await labels.evaluateAll(els=>els.map(e=>e.getBoundingClientRect().toJSON()));
    assert(pitch.right<amp.left,'Pitch Decay overlaps Decay at '+width);
  }
  console.log('Side editor, single-voice widening, bypass, monitor, WAV download, bank, reset and layout passed.');
}
function metrics(m){
 const list=m.controls,knobs=list.filter(c=>c.type==='pot'||c.type==='encoder'),jacks=list.filter(c=>c.type==='jack'),keys=list.filter(c=>c.type==='key'||c.type==='switch'||c.type==='display'),windows=list.filter(c=>c.type==='window');
 function gap(a,b){
   let best=Infinity,near='';
   for(const u of a)for(const v of b)if(u!==v){
     const x=Math.abs(u.x-v.x),y=Math.abs(u.y-v.y);
     const d=Math.hypot(Math.max(0,x-((u.w||0)+(v.w||0))/2),Math.max(0,y-((u.h||0)+(v.h||0))/2))-
       ((u.w?0:u.d)+(v.w?0:v.d))/2;
     if(d<best){best=d;near=[u.label||u.key,v.label||v.key].join(' / ')}
   }
   return {d:Number(best.toFixed(3)),near};
 }
 return {k:knobs.length,j:jacks.length,b:keys.filter(c=>c.type==='key').length,kk:gap(knobs,knobs),kp:gap(knobs,jacks),pp:gap(jacks,jacks),kb:gap(knobs,keys),bb:gap(keys,keys),window:windows.length?gap(windows,list):null,all:gap(list,list)};
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:940}});
  const errors=[];
  page.on('pageerror',err=>{errors.push(err.message);console.error(err)});
  page.on('request',req=>assert(req.url().startsWith('file:')));
  page.setDefaultTimeout(4500);
  const idle=()=>page.waitForFunction(()=>!queued);
  const click=async selector=>{await page.click(selector);await idle()};
  const ctl=(label)=>'#device [aria-label="'+label+'"]';
  // The expanded plate owns all three FX switches. Include their bat travel in clearance checks.
  await page.setViewportSize({width:1720,height:1100});
  await page.goto(pathToFileURL(html).href+'#sag-pots');
  await page.reload();await page.waitForFunction(()=>sagPots&&p.sag===160);await idle();
  assert(await page.evaluate(()=>p.fonderie&&bank===0&&p.sagUs===3200));
  for(const [layout,i] of await page.evaluate(()=>printModels())){
    if(i)continue;
    const stats=metrics(layout);
    assert(stats.kk.d>=9&&stats.pp.d>=2&&stats.kp.d>=12&&stats.bb.d>=4&&stats.kb.d>=5);
    assert.equal(layout.width,(layout.big?82:68)*5.08-.3);
    const fx=layout.controls.filter(c=>c.plate===1);
    assert.equal(fx.filter(c=>c.type==='pot').length,20);
    assert(fx.filter(c=>c.type==='pot').every(c=>c.d===11));
    const toggles=fx.filter(c=>c.type==='switch');
    assert.equal(toggles.length,3);
    for(const t of toggles)for(const c of fx)if(t!==c){
      const gap=Math.hypot(t.x-c.x,t.y-c.y)-(t.d+c.d)/2;
      assert(gap>=5,t.label+' near '+c.label);
    }
    const knobs=fx.filter(c=>c.key?.startsWith('0+sag'));
    assert.equal(knobs.length,2);
    for(const k of knobs){
      const neighbors=fx.filter(c=>c.type==='pot'&&c!==k);
      const gap=Math.min(...neighbors.map(c=>Math.hypot(k.x-c.x,k.y-c.y)-(c.d+k.d)/2));
      assert(gap>=9.66);
    }
  }
  const amount=page.locator(ctl('Shared · sag')),time=page.locator(ctl('Shared · time'));
  await click('#repeat');
  await page.evaluate(()=>window.lateSend=sound.send);
  const order=ctl('SAG position');
  const setPosition=pos=>click(order+' [data-position="'+pos+'"]');
  await setPosition(0);
  assert(await page.evaluate(()=>p.sagRoute===0&&running&&lateSend.some((v,i)=>v!==sound.send[i])));
  await setPosition(1);
  assert(await page.evaluate(()=>p.sagRoute===1&&lateSend.every((v,i)=>v===sound.send[i])));
  const pos=await amount.boundingBox();
  await page.mouse.move(pos.x+pos.width/2,pos.y+pos.height/2);
  await page.mouse.down();await page.mouse.move(pos.x+pos.width/2,pos.y+pos.height/2+12);await page.mouse.up();await idle();
  assert(await page.evaluate(()=>p.sag>0&&p.sag<160&&!document.querySelector('#device').textContent.includes('NaN')));
  await amount.dblclick();await idle();assert.equal(await page.inputValue('#sagAmount'),'0');
  await time.press('End');await idle();assert.equal(await page.evaluate(()=>p.sagUs),2000000);
  await time.dblclick();await idle();assert.equal(await page.evaluate(()=>p.sagUs),120000);
  await click(ctl('Play'));await click(ctl('Play'));
  const encoder=page.locator('#device [data-type=encoder]').first();
  await encoder.press('ArrowUp');await idle();assert.equal(await amount.getAttribute('aria-valuenow'),'1');
  await amount.press('ArrowDown');await idle();assert.equal(await encoder.getAttribute('aria-valuenow'),'0');
  await click('#compact');await setPosition(2);await click('#sagPots');
  assert(await page.evaluate(()=>p.sagRoute===2&&m.plates[1].hp===24&&running));
  await click('#sagRoute [data-stop="1"]');await click('#sagPots');
  assert.equal(await page.getAttribute(order,'aria-valuetext'),'Post Fold');
  assert(!await page.locator('#sagRoute').isVisible());
  assert(!await page.locator('[data-f="0"]').isVisible());
  await page.selectOption('#circuits select:first-of-type >> nth=0','sag-chain');await idle();
  const switches=['Reanimator','Grind'].map(ctl);
  const versions=new Set(),top=(await page.locator(switches[0]).boundingBox()).y;
  // Cycle each pair of processors with SAG before Fold, after Fold and on the band.
  await page.evaluate(()=>window.firstSend=sound.send);
  for(const stop of [0,2,1]){
    await setPosition(stop);
    for(const toggle of [0,1,0,1]){
      await click(switches[toggle]);
      const y=(await page.locator(switches[0]).boundingBox()).y;
      assert(Math.abs(y-top)<1,'Toggle moved from '+top+' to '+y);
      const bits=await page.evaluate(()=>{
        if(!running||!player.current.source.loop)throw Error('Playback stopped');
        if(m.controls.some(c=>c.plate===1&&c.type==='pot'&&c.d!==11))throw Error('Fracas cap changed');
        const reference=renderMix(p,{cycle:true});
        if(!sound.left.every((x,i)=>x===reference.left[i]&&sound.right[i]===reference.right[i]))throw Error('Stale switch audio');
        return [p.fonderie,p.splitGrind,p.sagRoute];
      });
      assert.equal(bits[2],stop);
      const checked=await Promise.all(switches.map(x=>page.getAttribute(x,'aria-checked')));
      assert.deepEqual(checked,bits.slice(0,2).map(String));
      const band=bits[0]?'Bite only':'Focus only';
      assert.equal(await page.getAttribute(order,'aria-valuetext'),['Pre Fold','Post Fold',band][stop]);
      const summary=await page.textContent('#paths');
      assert(summary.includes(bits[0]?'F · Fonderie':'F · Classic'));
      assert(summary.includes(bits[1]?'G · Split':'G · Classic'));
      assert(summary.includes(['SAG → Fold','Fold → SAG','SAG on '+band][stop]));
      versions.add(bits.join());
    }
  }
  assert.equal(versions.size,12);
  assert(await page.evaluate(()=>firstSend.every((v,i)=>sound.send[i]===v)));
  await page.locator(order).press('ArrowDown');await idle();
  assert.equal(await page.getAttribute(order,'aria-valuenow'),'2');
  await page.keyboard.press('Space');await idle();
  assert.equal(await page.getAttribute(order,'aria-valuenow'),'0');
  // Press the lever rather than the direct-select legends.
  const lever=await page.locator(order).boundingBox();
  await page.mouse.click(lever.x+lever.width*.22,lever.y+lever.height*.55);await idle();
  assert.equal(await page.getAttribute(order,'aria-valuenow'),'1');
  await page.selectOption('#circuits select:first-of-type >> nth=0','sag-bite');await idle();
  assert.equal(await page.getAttribute(order,'aria-valuetext'),'Bite only');
  await click('#repeat');await click('#wide');
  await page.evaluate(()=>printSheets());
  assert.equal(await page.locator('#sheet .proof').last().locator('text').filter({hasText:'POST FOLD'}).count(),1);
  if(write){
    await page.mouse.move(0,0);
    const plate=await page.locator('#device svg.face').boundingBox();
    const start=await page.evaluate(()=>m.plates[1].x/m.width);
    await page.screenshot({path:path.join(__dirname,'sag-pots.png'),clip:{x:plate.x+plate.width*start,y:plate.y,width:plate.width*(1-start),height:plate.height}});
  }
  await page.setViewportSize({width:320,height:780});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  console.log('Fracas 28 HP geometry, pots, reset, encoders, all 12 switch settings, loop, print and phone layout passed.');
  await page.setViewportSize({width:1380,height:940});
  const classicPlate=pathToFileURL(html).href+'?fracas=24';
  await page.goto(classicPlate);
  await idle();

  const models=await page.evaluate(()=>printModels());
  const sheets=models.map(([layout,i,name])=>{
    const controls=layout.controls.filter(c=>c.plate===i),count=type=>controls.filter(c=>c.type===type).length;
    return {plate:layout.plates[i],name,pots:count('pot'),encoders:count('encoder'),stats:metrics({controls})};
  });
  assert.deepEqual(sheets.map(s=>[s.pots,s.encoders,s.stats.b,s.stats.j]),[[22,5,15,16],[22,5,15,16],[18,0,6,10]]);
  for(const [m,i] of models){
    if(i!==0)continue;
    const stats=metrics(m);
    console.log(m.big?'Scope':'Compact','closest edges in mm',stats);
    assert(stats.kk.d>=9&&stats.pp.d>=2&&stats.kp.d>=12&&stats.bb.d>=4&&stats.kb.d>=5);
    assert.equal(m.width,(m.big?78:64)*5.08-.3);
    assert(Math.abs(m.plates[1].x+m.plates[1].w-m.width)<1e-6);
    for(const c of m.controls){
      const f=m.plates[c.plate];
      const halfWidth=(c.w||c.d)/2,halfHeight=(c.h||c.d)/2;
      assert(c.x-halfWidth>=f.x&&c.x+halfWidth<=f.x+f.w);
      assert(c.y-halfHeight>6&&c.y+halfHeight<122);
      for(const x of [7.5,7.5+(f.hp-3)*5.08])for(const y of [3,125.5]){
        const dx=Math.abs(c.x-x-f.x),dy=Math.abs(c.y-y);
        const gap=c.w?Math.hypot(Math.max(0,dx-halfWidth),Math.max(0,dy-halfHeight)):Math.hypot(dx,dy)-c.d/2;
        assert(gap>3.5,c.label+' overlaps mounting hardware');
      }
    }
    assert.equal(stats.window,null);
    assert.equal(m.controls.filter(c=>c.type==='display').length,1);
    const screen=m.controls.find(c=>c.type==='display');
    const pageDials=m.controls.filter(c=>c.dial==='slot'),performance=m.controls.filter(c=>c.dial==='macro');
    assert.equal(pageDials.length,5);
    assert.deepEqual(pageDials.map(c=>c.type),Array(5).fill('encoder'));
    assert(performance.every(c=>c.type==='pot'&&c.d===(m.big?15:12)));
    assert(m.controls.filter(c=>c.action==='page').every(c=>c.y>pageDials[0].y+10));
    assert.equal(m.controls.filter(c=>c.action==='map').length,0);
    if(m.big)for(const [i,dial] of pageDials.entries()){
      assert.equal(dial.x,screen.x-screen.w/2+(i+.5)*screen.w/5);
    }
    assert.equal(performance.length,4);
    assert.equal(m.controls.filter(c=>c.action==='view').length,1);
    assert(pageDials.every(c=>c.y-c.d/2>screen.y+screen.h/2&&c.x>performance.at(-1).x));
    assert.deepEqual(m.controls.filter(c=>c.action==='page').map(c=>c.label),['Play','Tune','Voice','Shape','Scan','Side']);
    const fixed=m.controls.filter(c=>c.plate===0&&c.type==='pot'&&!c.dial);
    assert.equal(fixed.length,18);
    assert(fixed.every(c=>c.d===12));
    for(const key of ['a2','a3','b3','c3']){
      assert.equal(fixed.find(c=>c.key===key).label,key==='a2'?'Pitch Decay':'Decay');
    }
    assert(m.controls.filter(c=>c.key==='g5'||c.key==='f5').every(c=>c.label==='Level'));
  }
  // Check every destination on every M knob. A page switch can never
  // displace one of those assignments, or leave stale fields on the row.
  const tests=await page.evaluate(()=>{
    let checks=0;
    const pots=m.controls.filter(c=>c.type==='pot'&&!c.dial).map(c=>c.key);
    const fixed=[...pots,'1anchor'];
    p=reference(0);
    const keys=fixed.concat(targets);
    if(targets.length!==68)throw Error('Missing target');
    const macros=m.controls.filter(c=>c.dial==='macro'),encoders=m.controls.filter(c=>c.dial==='slot');
    for(const k of targets){
      slots.fill(k,pageSize);
      for(edit=0;edit<3;edit++){
        const reached=new Set();
        for(bank=1;bank<names.length;bank++){
          if(!pages[edit].rows[bank-1])continue;
          const row=encoders.map(assigned);
          if(macros.some(c=>assigned(c)!==k))throw Error('Performance knob changed');
          if(new Set(row).size!==pageSize||row.some(key=>!defs[key]||bank!==5&&bank<9&&owner(key)!==edit))throw Error('Stale page field');
          for(const key of row)reached.add(key);
        }
        if(!groups[edit].every(key=>reached.has(key)))throw Error('Unreachable field '+edit);
      }
    }
    // A pot can start either side of the parameter. Test pickup and full
    // travel on every scale, including tables, switch choices and pitch.
    const initial=shafts.slice();
    for(const k of targets){
      slots.fill(k,pageSize);
      const {min,max}=defs[k];
      for(const {slot} of macros){
        shafts[slot-pageSize]=0;
        set(k,max);
        movePot(slot,.1);
        if(get(k)!==max)throw Error('Jump while waiting for '+k);
        movePot(slot,1);movePot(slot,0);
        if(get(k)!==min)throw Error('Low stop '+k);
        set(k,max);movePot(slot,1);set(k,min);movePot(slot,.9);
        if(get(k)!==min)throw Error('Reverse pickup '+k);
        movePot(slot,0);movePot(slot,1);
        if(get(k)!==max)throw Error('High stop '+k);
      }
    }
    shafts=initial;bank=0;slots=home.slice();
    if(new Set(keys).size!==keys.length)throw Error('Shared assignments');
    if(m.controls.some(c=>c.type==='jack'&&!jackInfo[c.label]))throw Error('Missing socket definition');
    for(const k of keys){
      const {min,max}=defs[k];
      for(const v of [min,max]){
        set(k,v);
        if(get(k)!==v||!format(k)||!Number.isFinite(position(k)))throw Error('Binding '+k);
        checks++;
      }
      p=reference(0);
    }
    if(soundNames.length!==80||document.querySelectorAll('#preset option').length!==80)throw Error('Patch count');
    for(let i=0;i<soundNames.length;i++){
      p=reference(i);
      if(i>=20)for(const k of Object.keys(defs)){
        const v=get(k);
        if(!Number.isFinite(v)||v<defs[k].min||v>defs[k].max)throw Error('Out of range '+p.name+' '+k);
      }
      const before=render(patchAt(i)),after=render(reference(i),null,true);
      if(!after.taps.every(a=>a.length===after.audio.length&&a.every(Number.isFinite)))throw Error('Tap dimensions');
      if(after.taps[1].slice(0,Math.floor(after.delay*rate)).some(Boolean))throw Error('Bass ahead of Gap');
      for(const key of ['audio','unison','send','localSide']){
        if(!before[key]&&!after[key])continue;
        if(before[key].some((x,n)=>x!==after[key][n]))throw Error('Changed '+key+' in patch '+i);
      }
    }
    choose(12);
    return checks;
  });
  console.log(tests,'endpoint checks, 68 destinations and pickup on each performance pot, all 80 reference renders match BAMBAM+');
  await idle();
  // Width reuses the filtered Side, FX detune reuses the layers, and a
  // simultaneous envelope edit takes priority over either stereo control.
  await page.evaluate(()=>{
    selectBank(5);drawFace();
    const turn=(key,v)=>modify(m.controls.find(c=>assigned(c)===key&&c.dial!=='macro'),v);
    const face=document.querySelector('#device .face'),first=sound;
    const traces=()=>document.querySelectorAll('#device .trace polyline').length;
    turn('s0',0);rebuild();
    if(sound.wide!==first.wide||sound.audio!==first.audio||traces()!==1)throw Error('Width at zero');
    turn('s1',15);turn('s0',100);rebuild();
    if(sound.wide===first.wide||sound.taps!==first.taps||traces()!==2)throw Error('Detune and width');
    turn('b1',50);turn('s1',7);turn('s0',67);rebuild();
    if(document.querySelector('#device .face')!==face)throw Error('Control replaced the panel');
    if(sound.taps===first.taps||sound.delay!==.15)throw Error('Gap was lost');
    const full=renderMix(p);
    for(const k of ['left','right'])if(sound[k].some((x,i)=>x!==full[k][i]))throw Error('Stale stereo mix');
    choose(12);
  });
  await idle();
  await click('#repeat');
  await page.waitForFunction(()=>running&&audioCtx.currentTime>0&&player.current.source.loop);
  const checkSignal=async()=>assert(await page.evaluate(()=>sound.left.some(Boolean)&&sound.left.every((x,j)=>Number.isFinite(x)&&Math.abs(x)<=.981&&Math.abs((x+sound.right[j])/2-sound.audio[j])<1e-6)));
  await checkSignal();
  // Reading and switching the display must not restart audio or change the editor.
  await page.evaluate(()=>{window.firstVoice=player.current;window.unedited=JSON.stringify(p)});
  const needle=()=>page.locator('#device .needle').getAttribute('transform');
  const start=await needle();
  await page.waitForFunction(t=>document.querySelector('#device .needle').getAttribute('transform')!==t,start);
  await click(ctl('View'));
  assert(await page.evaluate(()=>duration()===.05&&view===1));
  await click(ctl('View'));
  assert.equal(await page.locator('#device .trace polyline').count(),3);
  assert(await page.evaluate(()=>sound.taps.every(t=>t.some(Boolean))));
  await click(ctl('View'));
  const box=await page.locator('#device .trace').boundingBox();
  const scrub=async f=>{await page.mouse.click(box.x+box.width*(22+716*f)/760,box.y+box.height*.25)};
  await scrub(.50);
  assert(await page.evaluate(()=>Math.abs(cursor-.15)<.002));
  const curve=()=>page.locator('#device .curve polyline').getAttribute('points');
  const before=await curve();
  await scrub(.9);
  assert.notEqual(await curve(),before);
  assert.equal(await page.locator('#device .curve circle').count(),6);
  await click('#openReader');
  assert.match(await page.textContent('#reader .stamp'),/HOLD 27[01] ms/);
  await page.locator('#reader .trace').press('Enter');
  assert(await page.evaluate(()=>cursor===null));
  await click('#nextView');assert(await page.evaluate(()=>view===0));
  await click('#shut');
  await scrub(.50);await scrub(.50);
  assert(await page.evaluate(()=>cursor===null));
  await click('#compact');
  await click(ctl('View'));
  assert(await page.evaluate(()=>view===1&&document.querySelector('.scope .trace').textContent.includes('ATTACK')));
  assert(await page.evaluate(()=>!large&&m.plates[0].hp===40&&player.current===window.firstVoice));
  await click('#wide');
  for(let n=0;n<3;n++)await click(ctl('View'));
  assert(await page.evaluate(()=>view===0));
  assert(await page.evaluate(()=>large&&player.current===window.firstVoice&&JSON.stringify(p)===window.unedited));
  await click(ctl('Bass → Grind'));
  assert(await page.evaluate(()=>p.channels[1].grind&&p.send[1]&&p.channels[1].direct));
  await click(ctl('Bass → Direct'));
  assert(await page.evaluate(()=>!p.channels[1].direct&&p.send[1]));
  await click(ctl('Bass → Direct'));
  const rotate=async (selector,delta=38,oneTurn=false)=>{
    const loc=page.locator(selector),box=await loc.boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const prev=await loc.getAttribute('aria-valuenow');
    await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x,y-delta,{steps:5});await page.mouse.up();
    await idle();if(!oneTurn)assert.notEqual(await loc.getAttribute('aria-valuenow'),prev);
  };

  const press=async (label,key)=>{await page.locator(ctl(label)).press(key);await idle()};
  const pointers=()=>page.evaluate(()=>Array.from(document.querySelectorAll('#device [data-type=pot]')).filter(c=>!m.controls[c.dataset.n].dial).map(c=>[c.getAttribute('aria-label'),c.getAttribute('aria-valuenow')]));
  const labels=await pointers();
  assert.equal(labels.length,36);
  const state=await page.evaluate(()=>JSON.stringify(p));
  await click(ctl('Edit A'));await click(ctl('Scan'));
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['0scan.mode','0scan.end','0scan.time','0scan.target','0shape']);
  await click(ctl('Edit C'));
  assert(await page.evaluate(()=>bank===3&&pageKeys().includes('2+tail')));
  await click(ctl('Play'));
  await click(ctl('Encoder 1 · A Stack'));await click(ctl('Edit B'));
  await press('Encoder 1 · B Source','ArrowUp');
  assert(await page.evaluate(()=>mapping.key==='1count'));
  await click(ctl('Encoder 1 · B Voices'));
  assert(await page.evaluate(()=>!mapping&&slots[0]==='1count'));
  await click(ctl('Encoder 1 · B Voices'));await click(ctl('Edit A'));await click(ctl('Play'));
  assert(await page.evaluate(()=>!mapping&&slots[0]==='1count'));
  await click('#assign summary');
  await page.selectOption('[aria-label="Assign 5"]','0scan.time');
  assert(await page.evaluate(()=>slots[4]==='0scan.time'));
  assert.equal(await page.evaluate(()=>JSON.stringify(p)),state);
  await press('Encoder 1 · B Voices','ArrowUp');
  assert.equal(await page.evaluate(()=>p.channels[1].count),7);
  await press('Encoder 5 · A Time','ArrowUp');
  assert.equal(await page.evaluate(()=>p.channels[0].scan.time),56);
  await click('#defaults');await click('#assign summary');
  await click(ctl('Edit A'));await click(ctl('Scan'));
  const hold=async name=>{
    const b=await page.locator(ctl(name)).boundingBox();
    await page.mouse.move(b.x+b.width/2,b.y+b.height/2);await page.mouse.down();
    await page.waitForFunction(()=>learning());await page.mouse.up();
    assert(await page.evaluate(()=>learning()&&!document.querySelector('#number').open));
  };
  await hold('Encoder 3 · A Time');await click(ctl('Cancel assignment'));
  assert(await page.evaluate(()=>!mapping&&slots[5]==='0stack'));
  await press('Encoder 1 · A Mode','ArrowUp');
  assert(await page.evaluate(()=>p.channels[0].scan.mode==='sweep'));
  const unaltered=await page.evaluate(()=>JSON.stringify([p,shafts]));
  await hold('Encoder 3 · A Time');await click(ctl('Assign to M1'));
  assert(await page.evaluate(state=>slots[5]==='0scan.time'&&!mapping&&JSON.stringify([p,shafts])===state,unaltered));
  await press('M1 · A Time','ArrowUp');
  assert.equal(await page.locator(ctl('Encoder 3 · A Time')).getAttribute('aria-valuenow'),'56');
  assert.match(await page.textContent('#device .trace'),/→/);
  await rotate(ctl('M1 · A Time'),38);
  assert(await page.evaluate(()=>get('0scan.time')>56&&!pickup(5)));
  await press('M1 · A Time','Home');
  assert.equal(await page.locator(ctl('Encoder 3 · A Time')).getAttribute('aria-valuenow'),'1');
  await click('[data-mode=full]');await click(ctl('Voice'));
  assert(await page.evaluate(()=>pageKeys().every(k=>k[0]==='0')));
  await press('Encoder 3 · A Stack','ArrowUp');
  assert(await page.evaluate(()=>p.channels[0].stack===1&&bank===1));
  await click('[data-mode=once]');await click(ctl('Edit C'));await click(ctl('Shape'));
  await rotate(ctl('Encoder 2 · C Color'),19,true);
  assert(await page.evaluate(()=>bank===0&&p.channels[2].color===1));
  await click('[data-mode=full]');await click(ctl('Tune'));
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['a0','a1','b0','b1','c2']);
  const cells=page.locator('#device .encoderRow [data-value]');
  assert.equal(await cells.count(),5);
  for(let i=0;i<5;i++){
    const [cell,knob]=await Promise.all([cells.nth(i).boundingBox(),page.locator('#device [data-type=encoder]').nth(i).boundingBox()]);
    assert(Math.abs(cell.x+cell.width/2-knob.x-knob.width/2)<1);
  }
  await click(ctl('Encoder 1 · A Pitch'));await page.fill('#hz','120');
  await click('#numeric [type=submit]');assert(await page.evaluate(()=>p.a[0]===55&&document.querySelector('#number').open));
  await page.fill('#hz','63');await click('#numeric [type=submit]');
  await click(ctl('Encoder 3 · B Pitch'));await page.fill('#hz','48.4');await click('#numeric [type=submit]');
  await press('Encoder 2 · A Sweep','ArrowUp');await press('Encoder 3 · B Pitch','ArrowDown');
  assert(await page.evaluate(()=>p.a[0]===63&&p.b[0]===48.3&&p.a[1]===201));
  await click(ctl('Encoder 5 · C Delay'));assert.equal(await page.textContent('#unit'),'ms');
  await page.fill('#hz','37');await click('#numeric [type=submit]');
  assert(await page.evaluate(()=>p.c[2]===37&&sound.taps[2].slice(0,Math.floor(.037*rate)).every(x=>x===0)));
  assert.equal(await cells.nth(4).textContent(),'37 ms');
  assert(await page.evaluate(()=>{
    const mark=document.querySelector('#device .textureOnset');
    return mark&&Math.abs(mark.transform.baseVal.getItem(0).matrix.e-traceX(.037))<.001;
  }));
  await press('Encoder 5 · C Delay','Shift+Enter');await click(ctl('Assign to M4'));
  await click(ctl('Voice'));
  await press('M4 · C Delay','Home');await press('M4 · C Delay','ArrowUp');
  assert(await page.evaluate(()=>bank===1&&p.c[2]===1&&slots[8]==='c2'));
  await click(ctl('Tune'));
  assert.equal(await cells.nth(4).textContent(),'1 ms');
  const angle=async label=>page.locator(ctl(label)+' .pointer').getAttribute('transform');
  const beforeGap=await angle('M2 · B Gap');
  await click(ctl('Encoder 4 · B Gap'));assert.equal(await page.textContent('#unit'),'%');
  await page.fill('#hz','50');await click('#numeric [type=submit]');
  assert(await page.evaluate(()=>p.b[1]===50&&sound.delay===.15&&pickup(6)===1));
  assert.equal(await angle('M2 · B Gap'),beforeGap);
  assert.match(await page.textContent('#device .trace'),/GAP 50% \/ 150 ms/);
  await rotate(ctl('M2 · B Gap'),-12);
  assert(await page.evaluate(()=>p.b[1]===50&&bank===5&&pickup(6)===1));
  await rotate(ctl('M2 · B Gap'),48);
  assert(await page.evaluate(()=>p.b[1]>50&&pickup(6)===0));
  const beforePitch=await angle('M3 · B Widen');
  await hold('Encoder 1 · A Pitch');await click(ctl('Assign to M3'));
  assert(await page.evaluate(()=>!mapping&&slots[7]==='a0'&&get('a0')===63&&!document.querySelector('#number').open));
  assert.equal(await angle('M3 · A Pitch'),beforePitch);
  await press('M3 · A Pitch','ArrowUp');
  assert.equal(await cells.nth(0).textContent(),'63 Hz');
  await press('M3 · A Pitch','End');await press('M3 · A Pitch','ArrowDown');
  assert.equal(await cells.nth(0).textContent(),'114.9 Hz');
  assert.match(await page.textContent('#device .trace'),/TUNE\s+M3 A PITCH\s+114.9 Hz/);
  assert.equal(await page.locator('#device [data-macro]').count(),0);
  assert.deepEqual(await pointers(),labels);
  await click('[data-mode=once]');await click(ctl('Shape'));
  await rotate(ctl('M2 · B Gap'),12);
  assert(await page.evaluate(()=>bank===2));
  await press('Encoder 2 · C Color','ArrowUp');
  await rotate(ctl('Texture · ring'),12);
  await page.waitForFunction(()=>bank===0&&p.channels[2].color===2);
  await click('[data-mode=full]');
  await rotate(ctl('Bass · position'));
  assert(await page.evaluate(()=>p.channels[1].scan.start>3/64));
  await click(ctl('B clean sub'));assert(!await page.evaluate(()=>p.channels[1].anchor));
  await click(ctl('B clean sub'));
  await rotate(ctl('Grind · b send'),-46);
  const level=await page.evaluate(()=>p.channels[1].levels[2]);
  assert(level>0&&level<100);
  await click(ctl('Bass → Grind'));await click(ctl('Bass → Grind'));
  assert(await page.evaluate(v=>p.channels[1].grind&&p.channels[1].levels[2]===v,level));
  await press('Stereo · width','Home');
  assert(await page.evaluate(()=>!sound.side.some(Boolean)&&sound.left.every((x,j)=>x===sound.right[j])));
  await press('Stereo · width','End');
  await checkSignal();
  await click('#link');assert(await page.evaluate(()=>!linked&&!sound.send.some(Boolean)));
  await click('#link');assert(await page.evaluate(()=>linked&&sound.send.some(Boolean)));
  await click('#mono');assert(await page.evaluate(()=>player.current.source.buffer.getChannelData(1).every((v,i)=>v===sound.audio[i])));
  await click('#mono');
  await page.evaluate(async()=>{
    // Queue an edit and trigger in the same frame. Only the hit may start a source.
    const create=audioCtx.createBufferSource;
    let starts=0;
    audioCtx.createBufferSource=function(){starts++;return create.call(this)};
    try{
      modify(m.controls.find(c=>c.key==='s0'),65);
      await hit();
      if(starts!==1||!player.current.source.loop)throw Error('Double retrigger');
    }finally{delete audioCtx.createBufferSource}
  });
  await click('#repeat');
  await click('#strike');await page.waitForFunction(()=>player.current&&!running);
  await page.evaluate(()=>{
    const origin=player.current.origin;
    document.querySelector('#mono').click();
    if(Math.abs(player.current.origin-origin)>1e-6)throw Error('Mono restarted a hit');
    for(const channel of [0,1]){
      const samples=player.current.source.buffer.getChannelData(channel);
      if(samples.some((v,i)=>v!==sound.audio[i]))throw Error('Mono and scope disagree');
    }
    document.querySelector('#mono').click();
    if(player.current.source.loop)throw Error('One-shot became a loop');
  });
  await page.waitForFunction(()=>!player.current);
  await click('#plugs');await click(ctl('B IN jack'));
  assert.match(await page.textContent('#detail'),/rear B/);
  await click('#plugs');await click('#reset');

  // Simulate two fingertips on the performance pot and a page encoder with Chrome touch input.
  const touch=await page.context().newCDPSession(page);
  await touch.send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:2});
  await click('#assign summary');await page.selectOption('[aria-label="Assign M1"]','1stack');
  await click('#assign summary');
  const points=await Promise.all(['M1 · B Stack','Encoder 5 · B Detune'].map(async(label,id)=>{
    const {x,y,width,height}=await page.locator(ctl(label)).boundingBox();
    return {x:x+width/2,y:y+height/2,id};
  }));
  const gesture=(type,touchPoints)=>touch.send('Input.dispatchTouchEvent',{type,touchPoints});
  await gesture('touchStart',points);
  await gesture('touchMove',points.map(pt=>({...pt,y:pt.y-40})));
  await gesture('touchEnd',[]);await idle();
  assert(await page.evaluate(()=>p.channels[1].stack>0&&p.channels[1].cents>23&&!drags.size));
  await touch.send('Emulation.setTouchEmulationEnabled',{enabled:false});
  await touch.detach();
  await page.selectOption('#preset','16');await idle();
  await click(ctl('Side'));
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['1widen','1sideDrive','1pan','1levels.0','1stack']);
  await page.evaluate(()=>{window.reanimated=sound});
  await press('Encoder 1 · B Widen','Home');
  await press('Encoder 2 · B Side drive','End');
  await rotate(ctl('Encoder 1 · B Widen'));
  assert(await page.evaluate(()=>p.channels[1].sideDrive===100&&p.channels[1].widen>0&&
    sound.audio.every((x,j)=>x===window.reanimated.audio[j])&&sound.side.some((x,j)=>x!==window.reanimated.side[j])));
  await click('#compact');await click(ctl('Edit C'));await click(ctl('Side'));
  await press('Encoder 2 · C Side drive','End');
  await click(ctl('Edit A'));await press('Encoder 1 · A Widen','Home');
  await click('#wide');
  assert(await page.evaluate(()=>bank===4&&p.channels[0].widen===0&&p.channels[2].sideDrive===100));
  await click('#assign summary');await page.selectOption('[aria-label="Assign 3"]','2color');
  await page.reload();await idle();
  assert(await page.evaluate(()=>slots[2]==='2color'&&slots[5]==='1stack'&&slots[7]==='a0'));
  await page.evaluate(()=>{
    localStorage.removeItem(storeKey);
    localStorage.setItem('bambam.play.v1',JSON.stringify([...slots.slice(0,5),'2cents',...slots.slice(5)]));
  });
  await page.reload();await idle();
  assert(await page.evaluate(()=>slots.length===9&&slots[2]==='2color'&&slots[5]==='1stack'&&slots[7]==='a0'));
  await page.evaluate(()=>localStorage.setItem('bambam.play.v1',JSON.stringify([...slots.slice(0,5),'2cents'])));
  await page.reload();await idle();
  assert(await page.evaluate(()=>slots[2]==='2color'&&slots.length===9&&slots[5]===home[5]));
  await click('#assign summary');await click('#defaults');
  for(const width of [1440,1000,861,820,601,390,320]){
    await page.setViewportSize({width,height:855});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+width);
  }
  await click('#openReader');await click('#nextView');await click('#nextView');
  await click('#scopeLoop');await page.waitForFunction(()=>running&&player.current.source.loop);
  await click('#scopeLoop');assert(!await page.evaluate(()=>running));
  assert(await page.evaluate(()=>view===2&&document.querySelector('#reader svg').clientWidth<=innerWidth));
  await click('#shut');
  await click('#assign summary');await click('#zoom');assert(await page.evaluate(()=>document.querySelector('.rack').scrollWidth>=1800));
  await click('#zoom');await page.evaluate(()=>printSheets());
  assert.equal(await page.locator('.proof').count(),3);
  assert.deepEqual(errors,[]);
  console.log('Scope, compact, cursor, taps, assignments, routing, stereo playback, mobile and print layouts passed.');
  if(write){
    fs.mkdirSync(out,{recursive:true});
    fs.writeFileSync(path.join(out,'panels.json'),JSON.stringify(sheets,null,2));
    await page.setViewportSize({width:1720,height:940});
    await page.goto(classicPlate+'#reanimated');await page.reload();await idle();
    assert(await page.evaluate(()=>preset===16&&bank===4));
    await click(ctl('Tune'));
    await page.mouse.move(0,0);
    await page.addStyleTag({content:'header,aside,.foot,details,.toolbar,#hint,#modes,#soundStrip,#voiceTools{display:none}.top:after{content:"36 FIXED POTS   /   4 PERFORMANCE POTS   /   5 ENCODERS   /   78 HP";font:15px Menlo;color:#475c58;letter-spacing:1px}main{width:100%;margin:0;padding:30px 36px 36px}.top{margin:0 0 24px}.rack{border-radius:8px}'});
    await page.locator('main').screenshot({path:path.join(__dirname,'lineup.png')});
    // Snapshot the real SVG views, with the same held time on Fold.
    await page.evaluate(()=>{
      const gallery=document.createElement('div');
      gallery.style='display:grid;grid-template-columns:1fr 1fr;width:1580px;background:#20363a;gap:14px;padding:22px';
      gallery.id='gallery';
      document.body.append(gallery);
      for(let i=0;i<4;i++){
        view=i;
        const el=document.createElementNS('http://www.w3.org/2000/svg','svg');
        el.setAttribute('viewBox','0 0 760 432');
        el.innerHTML=scopeMarkup(false);
        gallery.append(el);
        refreshCursor(el.querySelector('.trace'),i===3 ? .175 : null);
      }
      view=0;paintScreen();
    });
    await page.locator('#gallery').screenshot({path:path.join(__dirname,'scope-views.png')});
    await page.setViewportSize({width:3400,height:1670});
    await page.evaluate(()=>printSheets());
    await page.addStyleTag({content:'main{display:none}#sheet{display:block}.proof{margin:0}.proof>*:not(div:first-of-type){display:none}.proof>div:first-of-type{transform:none}'});
    for(const [i,s] of sheets.entries()){
      const item=page.locator('.proof svg.face').nth(i);
      await item.evaluate((svg,w)=>svg.parentElement.style.width=w+'px',s.plate.w*12);
      await item.screenshot({path:path.join(out,s.name+'.png')});
    }
  }
  await checkSideEditor(page);
  for(const file of [html,editor])await checkLibrary(page,file);
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
