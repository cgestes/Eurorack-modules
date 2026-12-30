// Run with --webkit for mobile touch or --live to exercise the Pages copy.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const file=path.resolve(__dirname,'../../../../prototypes/bambam-widths.html');
const live=process.argv.includes('--live'),mobile=process.argv.includes('--webkit');
const base=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html':pathToFileURL(file).href;
const src=fs.readFileSync(file,'utf8').split('<script id="synth">')[1].split('</script>')[0];
const {patchAt,renderMix,textureDefaults,firstTextureSound,afterTexture,soundNames,soundId,textureFrame}=Function(src+';return {patchAt,renderMix,textureDefaults,firstTextureSound,afterTexture,soundNames,soundId,textureFrame}')();
const same=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
const effects=['filterType','material','modType','noiseSide','vary'];
function audio(){
  assert.equal(firstTextureSound,128);
  assert.equal(afterTexture,160);
  assert.equal(soundNames.length,184);
  const combinations=new Set(),ratios=new Set();
  const hits=new Set();
  for(let i=128;i<afterTexture;i++){
    const p=patchAt(i),q=p.channels[2];
    if(i<140)assert.deepEqual(effects.filter(k=>q[k]),i<138?[effects[(i-128)>>1]]:effects);
    if(q.modType){
      combinations.add(q.modSource+'-'+q.modType);
      if(q.modSource>=2)ratios.add(q.modSource+'-'+q.modRatio);
    }
    const render=opts=>renderMix({...p,...opts},{captureLayers:true,cycle:true});
    const dry=render({textureBypass:true}),wet=render(),second=render({textureHit:1});
    hits.add(Buffer.from(wet.left.buffer).toString('base64'));
    assert(!same(wet.left,dry.left),p.name+' bypass');
    assert.equal(same(wet.left,second.left),!q.vary,p.name+' variation');
    assert.equal(wet.period,second.period);
    for(const n of [0,1]){
      assert(same(wet.taps[n],dry.taps[n]));
      assert(same(wet.taps[n],second.taps[n]));
    }
    for(const k of effects.filter(k=>q[k])){
      const value=q[k];q[k]=0;
      assert(!same(wet.left,render().left),p.name+' inactive '+k);
      q[k]=value;
    }
    for(const hit of [wet,second,render({stereoFX:true,sagLink:100})]){
      assert(hit.audio.every((x,j)=>Math.abs(x-.5*(hit.left[j]+hit.right[j]))<1e-7));
      assert(hit.left.every((v,j)=>Math.max(Math.abs(v),Math.abs(hit.right[j]))<=.981));
    }
    Object.assign(q,textureDefaults);
    assert(same(render().left,dry.left));
    assert.deepEqual(render().right,dry.right);
    assert.deepEqual(renderMix(patchAt(i),{cycle:true}).left,wet.left);
  }
  assert.equal(hits.size,32);
  assert.equal(combinations.size,12);
  assert.equal(ratios.size,16);
  for(let i=160;i<164;i++){
    const p=patchAt(i),m=renderMix(p);
    assert(m.left.every((x,j)=>Math.max(Math.abs(x),Math.abs(m.right[j]))<=.981));
    assert(!hits.has(Buffer.from(m.left.buffer).toString('base64')));
    hits.add(Buffer.from(m.left.buffer).toString('base64'));
    if(i===163){
      assert(p.stereoFX&&p.sagLink);
      for(const k of effects){
        const copy=patchAt(i);copy.channels[2][k]=0;
        assert(!same(m.left,renderMix(copy).left),p.name+' inactive '+k);
      }
    }
  }
  const p=patchAt(134),q=p.channels[2];
  const air=textureFrame(q,2910,80,1,0);
  let ll=0,lr=0,rr=0;
  for(let j=0;j<32000;j++){
    air.tick(j/192000,0,0,0,0,0,0);
    const l=air.hiss+air.diff,r=air.hiss-air.diff;
    ll+=l*l;rr+=r*r;lr+=l*r;
  }
  assert(Math.abs(lr/Math.sqrt(ll*rr))<.05);
  const wide=renderMix(p);
  assert(wide.side.some(v=>Math.abs(v)>.001));
  q.direct=false;q.grind=true;
  const mono=renderMix(p),wet=renderMix({...p,stereoFX:true});
  assert(!same(wet.side,mono.side));
  p.stereo[0]=0;
  const zero=renderMix({...p,stereoFX:true});
  assert(same(zero.left,zero.right)); // +0 and −0 are the same audio sample.
  const rotor=patchAt(132);
  rotor.on[1]=false;
  assert(renderMix(rotor,{captureLayers:true}).taps[2].every(v=>v===0),'Ring with no modulator');
  rotor.channels[2].modType=3;
  const isolated=renderMix(rotor);
  rotor.channels[2].modType=0;
  assert(same(isolated.audio,renderMix(rotor).audio),'No FM shift without a source');
  const extreme=patchAt(139),c=extreme.channels[2];
  Object.assign(c,{modType:3,modDepth:100,damping:0,inharm:100,qRes:100,noiseSide:100,vary:100,envAmt:100,cutoff:16000});
  extreme.c[0]=4200;
  const modes=new Set();
  for(let material=1;material<8;material++){
    c.material=material;c.filterType=1+material%4;
    const w=renderMix({...extreme,stereoFX:true,textureHit:7});
    assert(w.audio.every(Number.isFinite));
    modes.add(Buffer.from(w.left.buffer).toString('base64'));
  }
  assert.equal(modes.size,7);
  console.log('36 distinct programs, 12 modulation combinations, 16 sine ratios, five independent bypasses, variation, source isolation, seven materials, noise correlation and mono sums passed.');
}
async function ui(){
  const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try{
    const t=await browser.newPage({offline:!live,isMobile:mobile,hasTouch:mobile,viewport:mobile?{width:844,height:390}:{width:1460,height:910}});
    const errors=[];
    t.on('pageerror',e=>errors.push(e.message));
    t.setDefaultTimeout(7500);
    const press=selector=>mobile?t.tap(selector):t.click(selector);
    const control=label=>'#device .control[aria-label="'+label+'"]';
    await t.goto(base+'?texture=1&stereo=1&v='+Date.now()+'#forge-froide');
    await t.waitForSelector('#textureLab[open]');
    assert.equal(await t.locator('#txPatch option').count(),32);
    assert.equal(await t.locator('#txModules [aria-pressed=true]').count(),5);
    assert.equal(await t.getAttribute('#txFX','aria-pressed'),'true');
    const active=()=>t.evaluate(()=>[p.name,p.textureBypass||false,...p.channels.map(q=>q.material??0)]);
    await press('#txOriginal');assert.deepEqual(await active(),['Forge froide',true,0,0,1]);
    await press('#txEdit');assert.deepEqual(await active(),['Forge froide',false,0,0,1]);
    for(let i=0;i<5;i++){
      const button='#txModules>div:nth-child('+(i+1)+') .txEnable';
      for(const value of ['false','true']){
        await press(button);assert.equal(await t.getAttribute(button,'aria-pressed'),value);
      }
    }
    await press('#txFX');assert.equal(await t.evaluate(()=>p.stereoFX),false);
    await press('#txMono');assert.equal(await t.evaluate(()=>mono),true);
    await press('#txMono');
    for(let i=128;i<afterTexture;i++){
      await t.selectOption('#txPatch',String(i));
      assert.equal(await t.evaluate(()=>p.name),soundNames[i]);
      assert.equal(await t.locator('#txModules .active .txEnable').getAttribute('aria-pressed'),'true');
      assert(await t.evaluate(()=>$('#textureLab').scrollWidth<=$('#textureLab').clientWidth));
    }
    await t.evaluate(()=>location.hash='machinerie');
    await t.waitForFunction(()=>p.name==='Machinerie'&&p.stereoFX&&$('#txPatch').value==='139');
    await press('#txNext');assert.equal(await t.inputValue('#txPatch'),'140');
    await t.selectOption('#txPatch','159');
    assert.deepEqual(await t.evaluate(()=>[p.name,p.stereoFX,p.sagLink,...p.channels.map(q=>q.fxSide)]),['Broyage',true,76,41,68,92]);
    await press('#txNext');assert.equal(await t.inputValue('#txPatch'),'128');
    await t.selectOption('[data-tex="2filterType"]','4');
    await t.locator('[data-tex="2envAmt"]').fill('10000');
    assert.deepEqual(await t.evaluate(()=>[p.channels[2].filterType,get('2envAmt')]),[4,100]);
    await press('#txPanel');
    for(const [name,index] of [['Voice',12],['Shape',13],['Tune',14]]){
      await press(control(name));await press(control(name));
      assert.equal(await t.evaluate(()=>bank),index);
    }
    await press(control('Side'));await press(control('Shift'));
    assert.match(await t.textContent('#device .encoderRow'),/AIR SIDE/);
    if(mobile)await press('#stageMore');
    await press('#textureOpen');
    await t.selectOption('#txPatch','136');
    assert.equal(await t.evaluate(()=>p.channels[2].filterType),0);
    if(!mobile){
      await press('#txLoop');
      await t.waitForFunction(()=>running&&p.textureHit>=3);
      const old=await t.evaluate(()=>p.textureHit);
      await press('#txOriginal');
      await t.waitForFunction(()=>!queued&&p.textureBypass);
      const frozen=await t.evaluate(()=>p.textureHit);
      await t.waitForTimeout(425);
      assert.equal(await t.evaluate(()=>p.textureHit),frozen);
      await press('#txEdit');
      await t.waitForFunction(last=>p.textureHit>last,Math.max(old,frozen));
      await press('#txLoop');
      assert(await t.evaluate(()=>!running&&!player.current));
    }else{
      for(const [width,height] of [[390,844],[320,640],[667,320],[844,390]]){
        await t.setViewportSize({width,height});
        assert(await t.evaluate(()=>$('#textureLab').scrollWidth<=$('#textureLab').clientWidth));
      }
    }
    assert.deepEqual(errors,[]);
    console.log(mobile?'WebKit landscape, portrait and touch passed.':'Chrome A/B, controls and loop scheduling passed.',live?'Pages':'offline');
  }finally{await browser.close()}
}
(async()=>{if(!live&&!mobile)audio();await ui()})().catch(err=>{console.error(err);process.exitCode=1});
