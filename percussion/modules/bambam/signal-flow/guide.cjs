// Bundle the 64 HP manual from the player's actual panel labels, patch values and balances.
// node guide.cjs --write   or   node guide.cjs   to check offline in Chrome.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../../../prototypes');
const target=path.join(root,'bambam-64-flow.html');
const write=process.argv.includes('--write');
const read=f=>fs.readFileSync(f,'utf8');
async function collect(page){
  await page.goto(pathToFileURL(path.join(root,'bambam-widths.html')).href);
  await page.waitForSelector('#device .trace');
  return page.evaluate(()=>{
    // Take neutral help text before applying the patch-specific Brown Noise hints.
    p=reference(0);
    const fields=mapRows().map(([id,section,label,where,range,,tip,cv])=>({id,section,label,where,range,tip,cv}));
    const patches=soundNames.map((name,i)=>{
      p=reference(i);
      return {name,values:settings.map(format),routes:p.channels.map((_,j)=>({...blendState(p,j),on:p.on[j],level:p['abc'[j]][4]}))};
    });
    return {fields,patches,law:splitGain.toString()};
  });
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try {
    const page=await browser.newPage({offline:true,viewport:{width:1540,height:970},deviceScaleFactor:1});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    const {fields,patches,law}=await collect(page);
    assert.equal(fields.length,120);
    assert.equal(patches.length,128);
    assert(patches.every(p=>p.values.every(v=>v&&!/undefined|NaN/.test(v))));
    const html=read(path.join(__dirname,'manual.html')).replace('/*PLAYER_DATA*/',()=>{
      const data=JSON.stringify({fields,patches}).replaceAll('<','\\u003c');
      return law+'\nconst {fields,patches}='+data+';';
    });
    if(write)fs.writeFileSync(target,html);
    else assert(read(target)===html,'Stale 64 HP guide. Run guide.cjs --write.');

    // Prove the tap positions against rendered samples, separate from the drawing.
    const probes=await page.evaluate(()=>{
      const same=(a,b)=>a.every((v,i)=>v===b[i]);
      const peak=a=>a?.reduce((max,x)=>Math.max(max,Math.abs(x)),0)??0;
      return [0,1,2].map(i=>{
        p=reference(16);
        p.on=p.on.map((_,j)=>i===j);
        const render=()=>renderMix(p,{captureLayers:true});
        const ch=p.channels[i];
        ch.stack=0;
        ch.widen=100;
        ch.sideDrive=65;
        const full=render();
        ch.widen=0;
        const narrow=render();
        ch.widen=100;
        const state=blendState(p,i);
        state.mix=100;state.balance=50;applyBlend(i);
        const wet=render();
        return {
          tap:peak(full.taps[i])>0&&same(full.taps[i],narrow.taps[i])&&same(full.taps[i],wet.taps[i]),
          mid:same(full.audio,narrow.audio),
          side:peak(full.localSide)>0&&!peak(narrow.localSide)&&!peak(wet.localSide),
          wet:peak(wet.send)>0&&peak(wet.side)>0
        };
      });
    });
    for(const result of probes)assert.deepEqual(result,{tap:true,mid:true,side:true,wet:true});
    await page.goto(pathToFileURL(target).href);
    if(errors.length)throw Error(errors.join('\n'));
    await page.waitForSelector('[data-id="widen"]',{timeout:3000});
    const counts=await page.evaluate(()=>[Object.keys(nodes).length,new Set(Object.values(nodes).flatMap(n=>n.keys)).size]);
    assert.equal(counts[1],120);
    const links=page.locator('#drawing [data-id]');
    const ids=await links.evaluateAll(xs=>xs.map(n=>n.dataset.id));
    assert.deepEqual([...new Set(ids)].sort(),await page.evaluate(()=>Object.keys(nodes).sort()));
    for(const id of ids){
      await page.locator('#drawing [data-id="'+id+'"]').first().click();
      assert.equal(await page.getAttribute('#inspector','data-current'),id);
      assert((await page.locator('#inspector .field').count())>0,id);
    }
    await page.locator('[data-id="widen"]').first().focus();
    await page.keyboard.press('Enter');
    assert.equal(await page.getAttribute('#inspector','data-current'),'widen');
    await page.fill('#find','side drive');
    assert.equal(await page.locator('#matches button').count(),3);
    await page.locator('#matches button').nth(1).click();
    assert.equal(await page.getAttribute('#inspector','data-current'),'widen');
    await page.selectOption('#patch','0');
    await page.fill('#find','B Target');
    await page.locator('#matches button').first().click();
    assert.match(await page.innerText('[data-key="1scan.target"] p'),/destination/);
    assert.equal(await page.innerText('#patch option:checked'),'001 Frenchcore');
    await page.selectOption('#patch','16');
    await page.locator('[data-id="mix1"]').first().click();
    await page.locator('#inspector input[type=range]').first().fill('100');
    assert.equal(await page.evaluate(()=>gains(1)[0]),0);
    assert.match(await page.innerText('#explain'),/Dry is zero/);
    await page.locator('[data-lane="2"]').click();
    await page.locator('#sweep').fill('87');
    assert.equal(await page.evaluate(()=>lane),2);
    assert.deepEqual(await page.evaluate(()=>gains(2)),[26,100,100]);
    await page.locator('#reset').click();
    assert(await page.evaluate(()=>gains(1)[0]>0));
    const bad=await page.evaluate(()=>{
      const out=[];
      for(let i=0;i<patches.length;i++){
        load(i);
        for(const t of document.querySelectorAll('#drawing [data-fit]')){
          if(t.getComputedTextLength()>Number(t.dataset.fit)+.1)out.push([i,t.textContent,t.getComputedTextLength(),t.dataset.fit]);
        }
      }
      load(16);select('widen');lane=1;trace();
      return out;
    });
    assert.deepEqual(bad.slice(0,5),[]);
    for(const [width,height] of [[1540,970],[1180,800],[820,1100],[390,844]]){
      await page.setViewportSize({width,height});
      await page.evaluate(()=>window.scrollTo(0,0));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow at '+width);
      if(write&&width===1540)await page.screenshot({path:path.join(__dirname,'BAMBAM-64-flow.png'),fullPage:true});
      if(width===390){
        await page.locator('#jump').selectOption('out');
        assert.equal(await page.getAttribute('#inspector','data-current'),'out');
      }
    }
    if(write){
      await page.goto(pathToFileURL(target).href);
      await page.setViewportSize({width:1540,height:970});
      await page.reload();
      await page.pdf({path:path.join(__dirname,'BAMBAM-64-flow.pdf'),preferCSSPageSize:true,printBackground:true});
    }
    await page.goto(pathToFileURL(target).href+'#97/grind');
    await page.reload();
    assert.equal(await page.evaluate(()=>patch),96);
    assert.equal(await page.getAttribute('#inspector','data-current'),'grind');
    assert.deepEqual(errors,[]);
    console.log(counts[0]+' blocks, '+counts[1]+' fields, 128 patches · A/B/C mono taps and wet width · offline Chrome passed');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
