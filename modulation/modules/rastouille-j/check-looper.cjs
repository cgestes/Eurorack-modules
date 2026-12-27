const { chromium }=require('playwright-core');
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({offline:true,viewport:{width:1280,height:1040}});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(pathToFileURL(join(__dirname,'Rastouille-J.html')).href);
  const clip=await p.evaluate(async()=>{
    function assert(b,s){if(!b)throw Error(s)}
    function set(id,v){$(id).value=v;$(id).dispatchEvent(new Event('change'))}
    function el(id){return $(id)}
    set('length',64);loop();assert(mode==='armed','arm');
    pump(nextBeat+30);assert(mode==='record','beat');
    s=[.5,.25,1,0];
    pump(clockTime+128000);
    assert(mode==='play'&&tape.size()===32000&&tape.barCount()===64,'64 bars');
    loop();reset();
    set('bpm',60);set('length',64);assert(+el('length').value===32,'limit');
    set('length',0);set('bpm',120);loop();
    s=[-.70,.45,0,0];pump(clockTime+64000);s=[.5,.5,.75,0];pump(clockTime+64000);
    assert(mode==='play'&&tape.size()===32000,'capacity');
    const before=frameBytes().slice();
    const xyz=[tape.trace(12,0),tape.trace(12,1),tape.trace(12,2)];
    setMap(false);setMap(true);
    assert(before.every((v,i)=>frameBytes()[i]===v),'remap altered recording');
    $('dir').selectedIndex=1;rate();replay();assert(tape.indexOfFrame()===31998,'reverse');
    $('dir').selectedIndex=2;rate();replay();pump(clockTime+128000);
    assert(tape.indexOfFrame()===31997,'bounce');
    $('dir').selectedIndex=0;$('speed').selectedIndex=1;rate();replay();pump(clockTime+800);
    assert(tape.indexOfFrame()===100,'half speed');
    latch();pump(clockTime+1000);assert(tape.indexOfFrame()===100,'freeze');
    latch();$('offset').click();s=[.1,.2,0,0];pump(clockTime+40);
    assert(Math.abs(tape.output(0)-xyz[0]-.1)<.001,'live offset');
    assert(before.every((v,i)=>frameBytes()[i]===v),'offset changed take');
    $('offset').click();$('speed').selectedIndex=2;rate();replay();
    $('dub2').click();s[2]=-.9;pump(clockTime+120);$('dub2').click();
    assert(tape.trace(12,0)===xyz[0]&&tape.trace(12,1)===xyz[1]&&Math.abs(tape.trace(12,2)+.9)<.001,'Z overdub');
    assert(tape.trace(100,2)===xyz[2],'overdub escaped punch');
    loop();
    for(let i=1;i<=12;i++){
      set('slot',i);await access(true);assert($('note').textContent.includes('Saved slot '+i),'save '+i+' '+$('note').textContent);
    }
    reset();example();await access(true);assert(pending===12,'overwrite needs confirmation');
    return [tape.size(),(await storeSlot(12)).bytes.length];
  });
  assert.deepEqual(clip,[1250,160000]);
  await p.reload();await p.selectOption('#slot','12');await p.click('#load');
  await p.waitForFunction(()=>document.querySelector('#note').textContent.includes('Playing slot 12'));
  assert.equal(await p.evaluate(()=>tape.size()),32000);
  await p.click('#loop');await p.click('#replay');await p.waitForTimeout(300);
  assert.equal(await p.textContent('#live'),'Looping');
  for(const w of [320,390,768,885,1280]){
    await p.setViewportSize({width:w,height:820});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+w);
  }
  assert.deepEqual(errors,[]);
  console.log('PASS Chrome, 128 s free and 64 bars, reverse/bounce/rate, axis punch, offset, freeze, all 12 full slots, overwrite guard and reload');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
