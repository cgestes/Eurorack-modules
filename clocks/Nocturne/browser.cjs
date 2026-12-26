const {chromium}=require('playwright'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url'),path=require('node:path');
process.chdir(__dirname);
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
 const page=await browser.newPage({viewport:{width:1344,height:920}});
 const errors=[];
 page.on('pageerror',err=>{errors.push(err.message);if(errors.length<4)console.error(err.message)});
 await page.clock.install({time:new Date('2026-01-02T00:00:00Z')});
 await page.clock.pauseAt(new Date('2026-01-02T00:00:01Z'));
 await page.goto(pathToFileURL(path.resolve('Nocturne.html')).href);
 const advance=ms=>page.clock.fastForward(ms);
 const click=s=>page.locator(s).click({timeout:2600});
 const cv=(i,v)=>page.locator('#cv'+i).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},v);
 const state=()=>page.evaluate(()=>({run:t.running,bpm:t.bpm,goal:t.goal,raw:t.base,bar:t.bar,beat:t.beat,pattern:t.pattern,bars,len:t.length,next:t.nextLength,ext,sel:selected,clock:current().ratio.label,queued:current().pending?.ratio.label}));
 await advance(12000);
 await page.screenshot({path:'Preview.png'});
 assert.deepEqual(await page.evaluate(()=>{
   const trial=new Transport(120),counts=trial.clocks.map(()=>0);
   const count=src=>counts.forEach((v,i)=>{if(src.pulse(i))counts[i]++});
   trial.start(count);trial.advance(15.999,count);return counts;
 }),[32,64,128,768,96,16,8,4,2,48,40,56]);
 assert.equal(await page.locator('[data-channel]').count(),12);
 await page.emulateMedia({media:'print'});
 const fit=await page.evaluate(()=>{
    const box=q=>document.querySelector(q).getBoundingClientRect();
    const m=box('#face'),n=box('#night'),mm=x=>x*25.4/96;
    return [mm(m.width),mm(m.height),mm(n.width),mm(n.height),mm(n.left-m.right),
      ...[...document.querySelectorAll('#night .port, #night .dome')].flatMap(e=>{
        const b=e.getBoundingClientRect();
        return [mm(b.left+.5*b.width-n.left),mm(b.top+.5*b.height-n.top)];
      })];
 });
 const holes=require('node:fs').readFileSync('hardware/Centres.csv','utf8').trim().split('\n').slice(1).flatMap(r=>r.split(',').slice(2,4).map(Number));
 const mm=[50.5,128.5,40.3,128.5,.4,...holes];
 assert.ok(fit.length===mm.length && mm.every((n,i)=>Math.abs(n-fit[i])<.025),JSON.stringify(fit));
 await page.emulateMedia({media:'screen'});
 assert.deepEqual(errors,[]);
 await page.locator('#night').screenshot({path:'Nocturne-8HP.png'});
 await page.locator('#pair').screenshot({path:'Duo.png'});
 await page.emulateMedia({media:"print"});
 await page.pdf({path:'output/pdf/Nocturne-1-to-1.pdf',preferCSSPageSize:true,printBackground:true});
 await page.emulateMedia({media:"screen"});
 await click('[data-input="1"]'); assert.equal((await state()).bar,1);
 assert.equal(await page.locator('.dome.fired').count(),6);
 for(let i=6;i<9;i++){
   await click('[data-input="'+i+'"]');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'cv'+(i-6));
 }
 await click('[data-input="2"]');assert.equal((await state()).run,false);
 for(let i=0;i<12;i++){
   await click('[data-jack="'+i+'"]');
   assert.equal((await state()).sel,i);
 }
 await click('[data-jack="11"]');assert.equal((await state()).sel,11);
 await click('[data-ratio="7:4"]');assert.equal((await state()).clock,'7:4');
 await click('[data-input="2"]');
 await click('[data-when="bar"]');await click('[data-ratio="×4"]');
 assert.equal((await state()).queued,'×4');
 await advance(1900);assert.equal((await state()).clock,'×4');
 await click('[data-input="4"]');assert.equal((await state()).goal,127);
 await click('[data-input="5"]');assert.equal((await state()).goal,128);
 await click('[data-input="3"]');await advance(500);await click('[data-input="3"]');
 assert.equal((await state()).goal,120);
 await cv(2,5.2);assert.equal((await state()).bars,4);
 await cv(0,6);assert.equal((await state()).goal,160);
 await cv(1,1.9);assert.equal((await state()).next,2);
 await advance(3500);assert.ok((await state()).bpm>128&&(await state()).bpm<160);
 await advance(12000);assert.equal((await state()).len,2);
 await click('[data-gate="0"]');assert.equal((await state()).bpm,140);
 await page.locator('#extBpm').evaluate(e=>{e.value=150;e.dispatchEvent(new Event('input'))});
 assert.equal((await state()).bpm,150);
 assert.equal(await page.locator('#cv0').isDisabled(),true);
 await click('[data-input="0"]');assert.equal((await state()).ext,false);
 await click('[data-when="ptn"]');await click('[data-ratio="OFF"]');
 assert.equal((await state()).queued,'OFF');
 await advance(3300);assert.equal((await state()).clock,'OFF');
 await click('[data-when="beat"]');await click('[data-ratio="×2"]');
 await advance(410);assert.equal((await state()).clock,'×2');
 await click('#out');await click('#plus');assert.equal((await state()).sel,0);
 await click('#minus');assert.equal((await state()).sel,11);await click('#out');
 for (const [width,height] of [[1280,768],[920,730],[390,844],[320,680]]){
  await page.setViewportSize({width,height});await advance(55);
  const result=await page.evaluate(()=>{
   const box=q=>document.querySelector(q).getBoundingClientRect();
   const n=box('#night'),m=box('#face');
   return [document.body.scrollWidth-innerWidth,Math.abs(n.height-m.height),Math.abs(n.width/n.height-40.3/128.5),document.querySelectorAll('#night .port').length];
  });
  assert.ok(result[0]<=0&&result[1]<.3&&result[2]<.001&&result[3]===15,JSON.stringify([width,...result]));
 }
 assert.deepEqual(errors,[]);
 console.log('Chrome passed 15 jacks, 12 clocks, timing, controls and 4 viewports.');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
