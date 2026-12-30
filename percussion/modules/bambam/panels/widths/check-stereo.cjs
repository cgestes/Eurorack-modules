// Exercise the actual embedded renderer and the 64 HP controls. Use --live for
// Pages or --webkit for touch in a landscape mobile viewport.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const file=path.resolve(__dirname,'../../../../prototypes/bambam-widths.html');
const live=process.argv.includes('--live'),mobile=process.argv.includes('--webkit');
const base=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html':pathToFileURL(file).href;
const src=fs.readFileSync(file,'utf8').split('<script id="synth">')[1].split('</script>')[0];
const {sagPair,sagStage,patchAt,renderMix}=Function(src+';return {sagPair,sagStage,patchAt,renderMix}')();

function detectors(){
  assert.equal(sagPair(0,1000,100),null);
  for(const amount of [-100,135])for(const link of [0,37,100]){
    const process=sagPair(amount,800,link);
    const [left,right,common]=[0,1,2].map(()=>sagStage(amount,800));
    let delta=0;
    for(let i=0;i<4096;i++){
      const l=i%301===0?-1:.01*Math.sin(i/34);
      const r=i%149===0?.8:i%7?-.13:0;
      const mag=Math.max(Math.abs(l),Math.abs(r));
      const gain=common(mag)/(mag||1),a=left(l),b=right(r);
      const pair={l,r};
      process(pair);
      assert(Math.abs(pair.l-(a+(gain*l-a)*link/100))<1e-10);
      assert(Math.abs(pair.r-(b+(gain*r-b)*link/100))<1e-10);
      if(!r)assert(pair.r===0); // Linked gain must never copy the other channel's audio.
      delta+=Math.abs(pair.r-b)+Math.abs(pair.l-a);
    }
    assert.equal(delta>0,link>0);
  }
  console.log('SAG gain matches independent and louder-input detectors at 0, 37 and 100% for both polarities.');
}
function audio(){
  const p=patchAt(118); // Scrubber sends B to both buses and C to Grind.
  const play=opts=>renderMix({...p,...opts});
  const equal=(a,b)=>{for(const k of ['audio','left','right','side'])assert.deepEqual(a[k],b[k],k)};
  const changed=(a,b)=>assert(a.send.some((v,i)=>Math.abs(v-b.send[i])>1e-5));
  assert.equal(p.stereoFX,false);
  const old=play();
  p.stereoFX=true;
  const noSide=p.channels.map(q=>({...q,fxSide:0}));
  equal(old,play({channels:noSide,sagLink:100}));
  equal(play({sag:0}),play({sag:0,sagLink:100}));
  equal(play({muteGrind:true,bypass:true}),play({muteGrind:true,bypass:true,channels:noSide,sagLink:100}));
  const mono=play({stereo:[0,13],sagLink:75});
  assert.deepEqual(mono.left,mono.right);
  for(const splitGrind of [true,false]){
    const g=play({splitGrind,bypass:true,sagLink:100});
    changed(g,play({splitGrind,bypass:true,sagLink:0}));
    for(const fonderie of [true,false])for(const sagRoute of [0,1,2]){
      const opts={splitGrind,fonderie,sagRoute,sagLink:100};
      const both=play(opts),f=play({...opts,muteGrind:true});
      changed(f,play({...opts,muteGrind:true,sagLink:0}));
      equal(g,play({...opts,bypass:true}));
      assert(both.send.every((v,i)=>Math.abs(v-f.send[i]-g.send[i])<1e-6));
      assert(both.audio.every((x,i)=>Math.abs(x-.5*(both.left[i]+both.right[i]))<1e-7));
    }
  }
  console.log('Both folders, both grinders and all SAG positions passed. Sends sum independently and dry width is preserved.');
}

async function controls(){
  const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try{
    const page=await browser.newPage({offline:!live,isMobile:mobile,hasTouch:mobile,
      viewport:mobile?{width:844,height:390}:{width:1600,height:940}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.setDefaultTimeout(6000);
    await page.goto(base+'?stereo=1&wet=B&link=37&v='+Date.now()+'#chromium');
    const part=name=>page.locator('#device .control[aria-label="'+name+'"]');
    const hit=el=>mobile?el.tap():el.click();
    const row=page.locator('#device .encoderRow');
    const enc=page.locator('#device [data-type=encoder]');
    const state=()=>page.evaluate(()=>[p.stereoFX,...p.channels.map(q=>q.fxSide),p.sagLink]);
    assert.deepEqual(await state(),[true,100,100,100,37]);
    assert.deepEqual(await page.evaluate(()=>[p.name,get('1mix')]),['Chromium',100]);
    assert.match(await row.textContent(),/SAG LINK37%/);
    if(!mobile){
      await page.click('#repeat');
      await page.waitForFunction(()=>running&&player.current);
    }
    await hit(part('Side'));
    assert.doesNotMatch(await row.textContent(),/SAG LINK/);
    await hit(part('Side'));
    assert.match(await row.textContent(),/SAG LINK/);
    for(let i=0;i<4;i++)await enc.nth(i).press(i===3?'End':'Home');
    assert.deepEqual(await state(),[true,0,0,0,100]);
    await hit(part('Stereo FX'));
    assert.deepEqual(await state(),[false,0,0,0,100]);
    await hit(part('Stereo FX'));
    assert.deepEqual(await state(),[true,0,0,0,100]);
    if(!mobile){
      await page.locator('[data-fx-width="1fxSide"]').fill('73');
      await page.locator('[data-fx-width="@sagLink"]').fill('45');
      await page.click('#stereoFX');
      assert.deepEqual(await state(),[false,0,73,0,45]);
      await page.click('#stereoFX');
      await page.waitForFunction(()=>!queued&&running&&player.current);
      assert.match(await row.textContent(),/B FX SIDE73%.*SAG LINK45%/);
      await page.click('#repeat');
      await page.click('#parameters');
      await page.selectOption('#destination','8');
      await page.click('#parameterRows [data-key="@sagLink"] button');
      assert.equal(await page.inputValue('#macros select[data-slot="8"]'),'@sagLink');
      const m4=page.locator('#device [aria-label^="M4 ·"]');
      await m4.press('Home'); // Cross the pickup point before sweeping to full link.
      await m4.press('End');
      assert.equal(await page.evaluate(()=>p.sagLink),100);
    }
    await page.evaluate(()=>choose(0));
    assert.deepEqual(await state(),[false,100,100,100,0]);
    assert.deepEqual(errors,[]);
    console.log(mobile?'WebKit landscape touch passed.':'Chrome loop, live editing and SAG Link on M4 passed.',live?'Pages':'offline');
  }finally{await browser.close()}
}
(async()=>{
  if(!live&&!mobile){detectors();audio()}
  await controls();
})().catch(err=>{console.error(err);process.exitCode=1});
