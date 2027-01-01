// Bundle the 64 HP manual from the player's actual panel labels, patch values and balances.
// node guide.cjs --write   or   node guide.cjs   to check offline in Chrome.
const {measurements,checkSag}=require('./verify.cjs');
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
      p=reference(i);linkFracasPots(p);
      return {name,slug:soundId(i),compare:stereoPreset(i)||undefined,values:settings.map(format),routes:p.channels.map((_,j)=>({...blendState(p,j),on:p.on[j],level:p['abc'[j]][4]}))};
    });
    return {fields,patches,frenchcoreDrive,law:splitGain.toString()};
  });
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try {
    const page=await browser.newPage({offline:true,viewport:{width:1540,height:970},deviceScaleFactor:1});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    const {fields,patches,frenchcoreDrive,law}=await collect(page);
    assert.equal(fields.length,136);
    assert.equal(patches.length,204);
    assert(patches.every(p=>p.values.every(v=>v&&!/undefined|NaN/.test(v))));
    checkSag();
    const study=measurements();
    assert.equal(study.length,patches.length);
    assert(study.every(row=>row.factory[1][1]===null));
    assert.deepEqual(study[96].wet,Array(3).fill(study[96].wet[0])); // Warehouse 92, no local width
    console.log('Factory patches with a changed centre under stereo distortion',study.filter(r=>r.factory[2][1]!=null).length);
    const html=read(path.join(__dirname,'manual.html'))
      .replace('/*DEPTH_JS*/',()=>read(path.join(__dirname,'depth.js')))
      .replace('/*DEPTH_CSS*/',()=>read(path.join(__dirname,'depth.css')))
      .replace('/*PLAYER_DATA*/',()=>{
        const data=JSON.stringify({fields,patches,frenchcoreDrive,study}).replaceAll('<','\\u003c');
        return law+'\nconst {fields,patches,frenchcoreDrive,study}='+data+';';
      });
    if(write)fs.writeFileSync(target,html);
    else assert(read(target)===html,'Stale 64 HP guide. Run guide.cjs --write.');

    // Compare the drawing with measured signals, independently of its routing logic.
    const bank=await page.evaluate(()=>{
      const active=buf=>!!buf?.some(v=>Math.abs(v)>1e-8);
      return soundNames.map((name,i)=>{
        p=reference(i);
        const hit=renderMix(p,{cycle:true});
        if(!hit.audio.every((m,j)=>Math.abs((hit.left[j]+hit.right[j])*.5-m)<1e-7))
          throw Error(name+' failed the mono sum');
        // The Mono FX overview labels the dry Widen path. Stereo FX also
        // adds half the wet L/R difference to localSide, even at full Dist.
        const mono=p.stereoFX?renderMix({...p,stereoFX:false},{cycle:true}):hit;
        if(stereoPreset(i)&&!hit.localSide.some((x,j)=>Math.abs(x-(mono.localSide?.[j]??0))>1e-6))
          throw Error(name+' has no wet stereo difference');
        return [hit.unison,mono.localSide,hit.send,hit.side].map(active);
      });
    });
    const probes=await page.evaluate(()=>{
      const same=(a,b)=>a.every((v,i)=>v===b[i]);
      const peak=a=>a?.reduce((max,x)=>Math.max(max,Math.abs(x)),0)??0;
      return [0,1,2].map(i=>{
        p=reference(16);
        p.on=p.on.map((_,j)=>i===j);
        const render=()=>renderMix(p,{captureLayers:true});
        const ch=p.channels[i];
        ch.count=5;
        ch.stack=60;
        ch.pan=100;
        ch.widen=0;
        const panned=render();
        ch.pan=0;
        const centre=render();
        ch.pan=100;
        if(i===2){
          const noise=p.c[1];
          p.c[1]=100;
          ch.widen=100;
          const air=render();
          if(peak(air.unison)||!peak(air.localSide))throw Error('Pure noise must widen without panning');
          p.c[1]=noise;
        }
        ch.stack=0;
        ch.widen=100;
        ch.sideDrive=65;
        const full=render();
        ch.widen=0;
        const narrow=render();
        ch.widen=100;
        ch.stack=60;
        const both=render();
        ch.sideDrive=0;
        const clean=render();
        p.stereo[1]=0;
        const state=blendState(p,i);
        state.mix=100;state.balance=50;applyBlend(i);
        const wet=render();
        p.stereo[0]=0;
        const mono=render();
        return {
          tap:peak(full.taps[i])>0&&same(full.taps[i],narrow.taps[i])&&same(panned.taps[i],wet.taps[i]),
          mid:same(full.audio,narrow.audio),
          pan:peak(panned.unison)>0&&!peak(centre.unison)&&!peak(full.unison)&&!peak(wet.unison),
          centre:same(panned.audio,centre.audio)&&same(panned.taps[i],centre.taps[i])&&same(panned.send,centre.send),
          side:peak(full.localSide)>0&&!peak(narrow.localSide)&&!peak(wet.localSide),
          parallel:same(panned.unison,both.unison)&&same(both.unison,clean.unison)&&!same(both.localSide,clean.localSide),
          wet:peak(wet.send)>0&&peak(wet.side)>0,
          width:same(mono.left,mono.right)&&same(mono.left,wet.audio)
        };
      });
    });
    for(const result of probes)assert.deepEqual(result,{tap:true,mid:true,pan:true,centre:true,side:true,parallel:true,wet:true,width:true});
    const bass=await page.evaluate(()=>{
      p=reference(123); // Chromium has both local paths running on B.
      p.on=[false,true,false];
      const b=p.channels[1];
      function test(formant,anchor,subLevel){
        p.mods.formant=formant;
        Object.assign(b,{anchor,subLevel});
        return renderMix(p,{captureLayers:true});
      }
      const plain=test(0,false,0),vocal=test(100,false,0),anchored=test(100,true,0),sub=test(100,true,100);
      const same=(a,b)=>a.every((v,i)=>v===b[i]);
      return {
        formant:!same(plain.taps[1],vocal.taps[1])&&!same(plain.localSide,vocal.localSide)&&same(plain.unison,vocal.unison),
        anchor:same(vocal.taps[1],anchored.taps[1])&&!same(vocal.localSide,anchored.localSide)&&same(vocal.unison,anchored.unison),
        level:!same(anchored.audio,sub.audio)&&same(anchored.wide,sub.wide)&&same(anchored.send,sub.send)
      };
    });
    assert.deepEqual(bass,{formant:true,anchor:true,level:true});
    await page.goto(pathToFileURL(target).href);
    if(errors.length)throw Error(errors.join('\n'));
    await page.waitForSelector('[data-id="widen"]',{timeout:3000});
    const counts=await page.evaluate(()=>[Object.keys(nodes).length,new Set(Object.values(nodes).flatMap(n=>n.keys)).size]);
    assert.equal(counts[1],136);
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
    await page.selectOption('#patch','92');
    await page.fill('#find','B Spread');
    await page.locator('#matches button').first().click();
    assert.equal(await page.getAttribute('#inspector','data-current'),'spread');
    assert.equal(await page.evaluate(()=>lane),1);
    assert.match(await page.innerText('#explain'),/Spread feeds Side even with Widen at zero/);
    await page.locator('#sweep').fill('100');
    assert.match(await page.innerText('#explain'),/Dry is zero/);
    assert.equal(await page.locator('#chain .end').count(),1);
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
    const bad=await page.evaluate(bank=>{
      const out=[];
      for(let i=0;i<patches.length;i++){
        load(i);
        const active=id=>!document.querySelector('#drawing [data-id="'+id+'"]').classList.contains('faint');
        const status=['spread','widen','detune','width'].map(active);
        if(status.some((on,j)=>on!==bank[i][j]))out.push([patches[i].name,status,bank[i]]);
        for(const t of document.querySelectorAll('#drawing [data-fit]')){
          if(t.getComputedTextLength()>Number(t.dataset.fit)+.1)out.push([i,t.textContent,t.getComputedTextLength(),t.dataset.fit]);
        }
      }
      load(16);select('widen');lane=1;trace();
      return out;
    },bank);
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
    await page.goto(pathToFileURL(target).href+'#169/stereoFX/stereo');
    await page.waitForFunction(()=>patch===168&&view==='stereo');
    assert.equal(await page.getAttribute('#depth a[href*="#compare-"]','href'),'bambam-widths.html#compare-double-piston');
    // Deep links open the exact balance measured by the offline listening study.
    await page.goto(pathToFileURL(target).href+'#160/stereoFX/stereo');
    await page.waitForFunction(()=>patch===159&&view==='stereo');
    assert.match(await page.innerText('#depth tr.chosen'),/Stereo distortion/);
    assert.equal(await page.evaluate(()=>value('@sagLink')),'76%');
    await page.click('[data-experiment=current]');
    assert.equal(await page.evaluate(()=>value('@stereoFX')),'Mono');
    await page.goto(pathToFileURL(target).href+'#140/src2/c');
    await page.waitForFunction(()=>patch===139&&view==='c');
    for(const text of ['Variation 63%','Clang FM resonators','Comb -78%','Burst 44%','Filter HP','Crush 36%','Air side 93%'])
      assert((await page.innerText('#depth')).includes(text),text);
    await page.goto(pathToFileURL(target).href+'#124/wet/stereo/twin/wet');
    await page.waitForSelector('#depth .readings');
    assert.match(await page.innerText('#depth tr.chosen'),/Stereo distortion.*-11.16/);
    assert.match(await page.getAttribute('.study-links a','href'),/patch=124&route=twin&balance=wet/);
    assert.equal(await page.getAttribute('.study-links .live','href'),'bambam-widths.html?stereo=1&wet=B#chromium');
    assert.equal(await page.evaluate(()=>gains(1)[0]),0);
    for(const mode of ['current','hold','twin']){
      await page.click('[data-experiment="'+mode+'"]');
      const pairs=await page.locator('#depth .stage.lr').count();
      assert.equal(pairs>1,mode==='twin');
      const gain=await page.innerText('#depth [data-id="local"]');
      assert.match(gain,mode==='hold'?/B 76%/:/B 0%/);
    }
    await page.click('#depth [data-id=stereoFX].ctrl');
    assert.equal(await page.innerText('#detail [data-key="@stereoFX"] summary span'),'Stereo');
    assert.equal(await page.innerText('#detail [data-key="@sagLink"] summary span'),'0%');
    await page.click('[data-case=factory]');
    assert.match(await page.innerText('#depth tr.chosen'),/-11.86/);
    await page.click('.tabs [data-view=fold]');
    for(const mode of ['Classic','Fonderie']){
      await page.selectOption('[data-switch="@fonderie"]',mode);
      for(const pos of ['Pre','Post','Band']){
        await page.selectOption('[data-switch="@sagRoute"]',pos);
        assert.equal(await page.locator('#depth [data-id=sag]').count(),1);
        assert.equal(await page.locator('#depth .fork [data-id=sag]').count(),pos==='Band'?1:0);
        const chain=await page.locator('#depth .flow>.stage').evaluateAll(ns=>ns.map(n=>n.dataset.id));
        assert.equal(chain.indexOf('sag'),({Pre:1,Post:2,Band:-1})[pos]);
      }
    }
    await page.click('.tabs [data-view=grind]');
    for(const mode of ['Classic','Split']){
      await page.selectOption('[data-switch="@splitGrind"]',mode);
      assert.equal(await page.locator('#depth .flow>.stage').nth(1).getAttribute('data-id'),'sagG');
      assert.equal(await page.locator('[data-switch="@sagRoute"]').count(),0);
    }
    await page.click('.tabs [data-view=stereo]');
    assert.equal(await page.locator('#depth table').count(),0,'do not show measurements after a switch edit');
    await page.click('#reset');
    for(const width of [320,390,844,1390]){
      await page.setViewportSize({width,height:844});
      for(const view of ['a','b','c','fold','grind','output','stereo']){
        await page.click('.tabs [data-view='+view+']');
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+view+' at '+width);
        assert.doesNotMatch(await page.innerText('#depth'),/undefined|NaN/);
      }
    }
    await page.click('.tabs [data-view=map]');
    await page.click('#larger');
    assert(await page.evaluate(()=>$('#drawing').clientWidth>$('.scroll').clientWidth));
    await page.click('#fit');
    assert(await page.evaluate(()=>$('#drawing').clientWidth===$('.scroll').clientWidth));
    assert.deepEqual(errors,[]);
    console.log(counts[0]+' blocks, '+counts[1]+' fields, '+patches.length+' renders · Spread, Widen, FX, mono sums and A/B/C taps · offline Chrome passed');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
