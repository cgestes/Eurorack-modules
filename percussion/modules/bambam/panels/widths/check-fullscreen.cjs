// Run with --webkit for WebKit layout and --live for the deployed site.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const live=process.argv.includes('--live'),safari=process.argv.includes('--webkit');
const url=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html':
  pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
async function screenControls(page){
 const touch=safari?null:await page.context().newCDPSession(page);
 const slide=async(locator,dx,dy)=>{
  const box=await locator.boundingBox(),x=box.x+box.width/2,y=box.y+box.height/2;
  if(touch){
   const send=(type,a=0,b=0)=>touch.send('Input.dispatchTouchEvent',{type:'touch'+type,
     touchPoints:type==='End'?[]:[{x:x+a,y:y+b,id:1}]});
   await send('Start');await send('Move',dx,dy);await send('End');
  }else{
   await page.mouse.move(x,y);await page.mouse.down();
   await page.mouse.move(x+dx,y+dy,{steps:5});await page.mouse.up();
  }
 };
 const key=name=>page.locator('#reader').getByRole('button',{name,exact:true}).tap();
 const slot=i=>page.locator('#readerSlots .control').nth(i);
 const macro=i=>page.locator('#readerMacros .control').nth(i);
 const state=()=>page.evaluate(()=>JSON.stringify(p));
 await page.tap('#stagePlay');await page.waitForFunction(()=>running&&player.current);
 const original=await state();
 await slide(page.locator('#device .trace'),30,0);
 assert(await page.evaluate(()=>cursor!==null&&!$('#reader').open));
 await page.tap('#device .trace');await page.waitForSelector('#reader[open]');
 assert.equal(await state(),original);
 for(const [width,height] of [[390,844],[568,255],[844,390]]){
  await page.setViewportSize({width,height});
  assert(await page.locator('#reader').evaluate(d=>d.scrollWidth===d.clientWidth&&d.scrollHeight===d.clientHeight));
 }
 assert.deepEqual(await page.locator('#reader button').allTextContents(),
   ['×','Edit A','Edit B','Edit C','View','Shift','Travel','Tune','Voice','Shape','Scan','Side']);
 if(touch){
   // A thumb on Shift and a second finger on Travel must act once, even
   // when the browser never synthesizes a click for the second finger.
   const chord=async(root,expected)=>{
     const point=async(name,id)=>{
       const {x,y,width,height}=await page.locator(root+' [aria-label="'+name+'"]').boundingBox();
       return {id,x:x+width/2,y:y+height/2};
     };
     const thumb=await point('Shift',1),finger=await point('Travel',2);
     const send=(type,...touchPoints)=>touch.send('Input.dispatchTouchEvent',{type:'touch'+type,touchPoints});
     await send('Start',thumb);await send('Start',thumb,finger);
     assert.deepEqual(await page.evaluate(()=>[library.open,shifted]),[expected,false]);
     await send('End',finger);await send('End');
     assert.deepEqual(await page.evaluate(()=>[library.open,shifted]),[expected,false]);
   };
   await chord('#reader',true);await page.tap('#shut');
   await chord('#device',false);await page.tap('#device .trace');
 }
 await key('Travel');
 const move=page.locator('#readerMode .control');
 await slide(move,26,0);
 assert.deepEqual(await page.evaluate(()=>[travel.name(),!!travel.active()]),['Alternate',false]);
 await slide(move,-26,0);
 assert.deepEqual(await page.evaluate(()=>[travel.name(),!!travel.active()]),['Ping Pong',false]);
 await key('Edit A');
 assert(await page.evaluate(()=>travel.open&&edit===0));
 await key('Tune');
 const row=()=>page.locator('#readerSlots .control').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('aria-label')));
 assert.deepEqual((await row()).slice(0,2),['A PITCH','A SWEEP']);
 await slot(0).tap();await page.fill('#hz','74.5');await page.press('#hz','Enter');
 assert(await page.evaluate(()=>get('a0')===74.5&&$('#reader').open));
 await slide(slot(0),0,-60);assert(await page.evaluate(()=>get('a0')>74.5));
 await key('Edit B');
 assert.deepEqual((await row()).slice(0,2),['B PITCH','B GAP']);
 await key('Tune');
 assert.deepEqual((await row()).slice(0,3),['B PITCH MODE','B INTVL','B GLIDE']);
 assert.equal(await slot(3).getAttribute('aria-disabled'),'true');
 const patch=await state();
 await slide(slot(3),0,-60);await slot(3).tap({force:true});
 assert.equal(await state(),patch);
 assert(await page.evaluate(()=>!mapping&&!$('#number').open));
 const pitch=await page.evaluate(()=>get('a0'));
 await slot(2).press('Home');await slide(slot(2),55,0);
 assert(await page.evaluate(v=>get('1+glide')>defs['1+glide'].min&&get('a0')===v,pitch));
 await key('Edit C');
 assert.equal(await page.evaluate(()=>names[bank]),'Tune');
 assert.deepEqual((await row()).slice(0,2),['C VARY','C DELAY']);
 const before=await page.evaluate(()=>get('c2'));
 await slide(slot(1),before>50?-70:70,0);
 assert(await page.evaluate(v=>get('c2')!==v,before));
 // Edit preserves the page key and depth, even through a voice without that depth.
 for(const [letter,n] of [['A',5],['B',7],['C',5],['B',7]]){
   await key('Edit '+letter);
   assert.equal(await page.evaluate(()=>bank),n);
 }
 await key('Edit C');
 await key('Voice');await key('Voice');
 for(const [letter,n] of [['C',11],['A',1],['B',1],['C',11]]){
   await key('Edit '+letter);
   assert.equal(await page.evaluate(()=>bank),n);
 }
 for(const [label,n] of [['Travel',0],['Travel',9],['Side',4],['Side',10]]){
   await key(label);await key('Shift');
   const globalRow=await row();
   for(const letter of 'ABC'){
     await key('Edit '+letter);
     assert.deepEqual(await page.evaluate(()=>[travel.open?0:bank,shifted,letters[edit]]),[n,true,letter]);
     if(n===4){
       assert.deepEqual((await row()).slice(0,2),['WIDEN','SIDE DRIVE'].map(k=>letter+' '+k));
       assert.equal(await slot(2).getAttribute('aria-disabled'),'true');
       assert.equal(await slot(3).getAttribute('aria-disabled'),String(letter!=='C'));
     }
     else assert.deepEqual(await row(),globalRow);
   }
   await key('Shift');
 }
 const shaft=await page.evaluate(()=>shafts[0]);
 await macro(0).press('Home');
 await slide(macro(0),60,0);
 assert(await page.evaluate(v=>get(slots[pageSize])>0&&shafts[0]===v,shaft));
 // The same physical key must step its whole family, in the same order,
 // including the voice-dependent Scan and Tune pages.
 for(const layer of [0,1,2]){
   await key('Edit '+'ABC'[layer]);
   const families={
     Travel:[0,9],Tune:[[5],[5,7],[5]][layer],
     Voice:layer===2?[1,11]:[1],Shape:layer===2?[2,12]:[2],
     Scan:[[3],[3,6],[3,8]][layer],Side:[4,10]
   };
   for(const [label,pages] of Object.entries(families)){
     for(const n of pages){
       await key(label);
       assert.deepEqual(await page.evaluate(()=>[edit,travel.open?0:bank,shifted]),[layer,n,false]);
       assert.equal(await page.textContent('#readerPages [data-action=page][aria-pressed=true]'),label);
       const normal=await row();
       if(n===1)assert.deepEqual(normal,['VOICES','STACK','DETUNE','SPREAD'].map(s=>'ABC'[layer]+' '+s));
       if(n===5){
         assert.equal(normal[2],'ABC'[layer]+' SOURCE');
         assert.equal(await slot(3).getAttribute('aria-disabled'),'true');
       }
       await key('Shift');
       const alt=await row();
       const extra=n===6?['B FORMANT','1+formant']:n===12?['C ENV TIME','2envTime']:
         n===3&&layer===2?['C RATTLE','2+rattle']:null;
       if(n===0)assert.equal(new Set([...normal,...alt]).size,8);
       else assert.deepEqual(alt,extra?[...normal.slice(0,3),extra[0]]:normal);
       if(extra){
         const id=extra[1];
         const [original,min,base]=await page.evaluate(k=>[get(k),defs[k].min,encoderRowKeys(edit,bank,false).map(x=>get(x))],id);
         await slot(3).press(original===min?'End':'Home');
         assert.notEqual(await page.evaluate(k=>get(k),id),original);
         assert.deepEqual(await page.evaluate(()=>encoderRowKeys(edit,bank,false).map(x=>get(x))),base);
       }
       await key('Shift');
       assert.deepEqual(await row(),normal);
     }
     await key(label);
     assert.deepEqual(await page.evaluate(()=>[travel.open?0:bank,shifted]),[pages[0],false]);
   }
 }
 for(const [width,height] of [[320,568],[375,667],[568,255],[844,390]]){
   await page.setViewportSize({width,height});
   assert(await page.locator('#reader').evaluate(d=>d.scrollWidth===d.clientWidth&&d.scrollHeight===d.clientHeight));
 }
 await key('Voice');await key('Voice');
 assert.equal(await page.evaluate(()=>names[bank]),'Sculpt');
 const viewBefore=await page.evaluate(()=>view);
 await key('View');await slide(page.locator('#reader svg'),55,0);
 assert(await page.evaluate(v=>view!==v&&bank===11&&cursor!==null&&running,viewBefore));
 assert.match(await page.textContent('#readerHelp'),/release/);
 await page.locator('#reader .trace').press('Enter');
 assert(await page.evaluate(()=>cursor===null));
 assert.match(await page.textContent('#readerHelp'),/Sculpt/);
 const final=await state();
 await page.tap('#shut');await page.waitForSelector('#reader',{state:'hidden'});
 assert.equal(await state(),final);await check(page);
 // Continue a cycle started in the reader on the physical key and back.
 await page.tap('#device [aria-label="Voice"]');
 await page.tap('#device .trace');
 await key('Voice');
 assert.equal(await page.evaluate(()=>names[bank]),'Sculpt');
 await page.tap('#shut');
 await page.tap('#stageMore');
 const physical=()=>page.evaluate(()=>[...settings.filter(k=>!targets.includes(k)).map(k=>get(k)),...shafts,...slots,preset,mono]);
 const positions=await physical();
 await page.tap('#initEncoders');
 assert.deepEqual(await physical(),positions);
 assert(await page.evaluate(()=>running&&targets.every(k=>get(k)===encoderDefaults()[k])));
 await page.tap('#stageMore');await page.tap('#stagePlay');
 if(touch)await touch.detach();
 console.log('Screen tap, trace drag, macros, assignment pages, numeric entry, shifted value and transport passed');
}
async function check(page){
  await page.waitForSelector('html.stage .face');
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const issues=await page.evaluate(()=>{
    const errors=[];
    const box=el=>el.getBoundingClientRect();
    const panel=$('#device svg.face'),plate=panel.viewBox.baseVal;
    const rack=box($('.rack'));
    const {a,d}=panel.getScreenCTM();
    const phone=matchMedia('(orientation:landscape) and (max-height:540px)').matches;
    const fullHeight=phone?innerHeight:Math.min(rack.height,rack.width*.54);
    if(Math.abs(a*plate.width-Math.min(rack.width,rack.height*2.95))>1||
       Math.abs(d*plate.height-fullHeight)>1||(phone&&Math.abs(box(panel).top)>1))errors.push('panel fit');
    const pot=$('#device [data-type=pot]').getScreenCTM();
    if(Math.abs(pot.a-pot.d)>.002)errors.push('oval knob');
    const landscape=innerWidth>innerHeight;
    const buttons=document.querySelectorAll('.stagePair button');
    if([...buttons].map(b=>b.id).join()!=='stagePlay,expandStage,stageMore')errors.push('unexpected transport');
    const macros=[...panel.querySelectorAll('.control')].filter(el=>m.controls[el.dataset.n].dial==='macro');
    const hit=el=>box(el.querySelector(':scope > rect[fill="transparent"]')||el);
    const firstRow=Math.min(...macros.map(el=>hit(el).top));
    if(matrixStudy.voice==='mixer'){
      const local=panel.getScreenCTM().inverse();
      const output=[['Bass · sub level',227.4,76.9],['Stereo · fx detune',245.8,82.7],
        ['Stereo · width',264.2,76.9],['Mono check',281.15,84.4],['Travel mode',298.1,76.9],['Fire',315.05,84.4]];
      for(const [name,x,y] of output){
        const el=panel.querySelector('[aria-label="'+name+'"]');
        const {e,f}=local.multiply(el.getScreenCTM());
        if(Math.hypot(e-x,f-y)>.01)errors.push('moved '+name);
        const b=hit(el);
        if(getComputedStyle(el).visibility!=='visible'||(!document.documentElement.classList.contains('stageMenu')&&
           !el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))))errors.push('covered '+name);
      }
    }
    for(const key of buttons){
      if(key.hidden)continue;
      const {bottom,width,height}=box(key);
      if(landscape&&bottom>firstRow)errors.push('overlaps macro row '+key.id);
      if(phone&&box(panel).width>=710&&innerHeight>=280&&(width<44||height<44))errors.push('small '+key.id);
      for(const part of [key,...key.children]){
        const b=box(part);
        if(!key.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)))errors.push('covered '+key.id);
      }
    }
    for(const el of document.querySelectorAll('.toolbar button,#preset,#vol,#device .control,.stagePair button')){
      // Rotated pointers have oversized SVG bounds. Check the actual hit rectangle.
      const {x,y,right,bottom,width,height}=hit(el);
      if(!width&&!height&&(el.hidden||el.closest('.toolbar')))continue;
      if(x<-.5||y<-.5||right>innerWidth+.5||bottom>innerHeight+.5||!width||!height)errors.push(el.id||el.getAttribute('aria-label'));
    }
    if(document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)errors.push('overflow');
    return errors;
  });
  assert.deepEqual(issues,[],JSON.stringify(page.viewportSize()));
}
(async()=>{
  const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try{
    const page=await browser.newPage({offline:!live,isMobile:true,hasTouch:true,viewport:{width:390,height:844}});
    page.setDefaultTimeout(5000);
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    const size=(width,height)=>page.setViewportSize({width,height});
    const stage=()=>page.locator('html.stage').count();
    await page.goto(url);
    assert.equal(await stage(),0);
    if(!safari){
      await page.tap('#repeat');
      await page.waitForFunction(()=>running&&player.current);
      await page.evaluate(()=>{window.firstSource=player.current.source});
    }
    await size(844,390);
    await check(page);
    const selector=page.locator('#device [aria-label="Travel mode"]');
    if(!safari){
      const {x,y,width,height}=await selector.boundingBox();
      const touch=await page.context().newCDPSession(page);
      for(const [type,dy] of [['Start',0],['Move',-40],['End',0]]){
        await touch.send('Input.dispatchTouchEvent',{type:'touch'+type,
          touchPoints:type==='End'?[]:[{x:x+width/2,y:y+height/2+dy,id:1}]});
      }
      await touch.detach();
      assert(await page.evaluate(()=>travel.name()==='Bloom'&&!travel.open&&!travel.active()));
      for(let i=0;i<3;i++)await selector.press('ArrowDown');
    }
    await selector.tap();
    assert(await page.evaluate(()=>travel.open&&!travel.active()));
    await selector.tap();
    assert(await page.evaluate(()=>!travel.open&&!travel.active()));
    if(!safari)assert(await page.evaluate(()=>running&&player.current.source===window.firstSource));
    // Switching the monitor intentionally replaces the audio source.
    // Check continuity through rotation and Mode before doing that.
    const panelKey=name=>page.locator('#device [aria-label="'+name+'"]');
    await panelKey('Mono check').tap();
    assert(await page.evaluate(()=>mono&&!travel.active()));
    await panelKey('Mono check').tap();
    assert(await page.evaluate(()=>!mono&&!travel.active()));
    assert.equal(await page.getAttribute('#stagePlay','aria-pressed'),String(!safari));
    const face=page.locator('#device svg.face'),before=await face.boundingBox();
    assert(await page.isHidden('#transportBar'));
    await page.tap('#stageMore');
    assert(await page.isVisible('#vol'));
    assert(await page.isVisible('#exitStage'));
    assert(await page.isVisible('#mono'));
    assert(await panelKey('Travel').isVisible());
    assert(await panelKey('Mono check').isVisible());
    assert.deepEqual(await face.boundingBox(),before);
    await check(page);
    const first=await page.inputValue('#preset');
    await page.tap('#nextPatch');
    assert.notEqual(await page.inputValue('#preset'),first);
    await page.tap('#prevPatch');
    assert.equal(await page.inputValue('#preset'),first);
    await page.tap('#stageMore');
    assert(await page.isHidden('#transportBar'));
    if(!safari){
      await page.tap('#stagePlay');
      await page.waitForFunction(()=>!running);
      await page.tap('#stagePlay');
      await page.waitForFunction(()=>running&&player.current);
      const mix=page.locator('#device [aria-label="B Dry / Dist"]');
      const {x,y,width,height}=await mix.boundingBox();
      const touch=await page.context().newCDPSession(page);
      const slide=async(dx,dy)=>{
        const send=(type,a=0,b=0)=>touch.send('Input.dispatchTouchEvent',{type:'touch'+type,
          touchPoints:type==='End'?[]:[{x:x+width/2+a,y:y+height/2+b,id:1}]});
        await send('Start');
        await send('Move',dx,dy);
        await send('End');
      };
      await slide(165,0);
      assert.equal(await page.evaluate(()=>get('1mix')),100);
      assert(await page.locator('#playingValue').isVisible());
      await slide(-165,0);
      assert.equal(await page.evaluate(()=>get('1mix')),0);
      await slide(0,-95);
      assert(await page.evaluate(()=>get('1mix')>0));
      await touch.detach();
    }
    const settings=await page.evaluate(()=>JSON.stringify(p));
    for(const [w,h] of [[568,255],[667,320],[812,295],[712,390],[932,430]]){
      await size(w,h);
      await check(page);
      await page.tap('#stageMore');
      await check(page);
      await page.tap('#stageMore');
    }
    await size(390,844);
    await page.waitForSelector('html:not(.stage) #showStage');
    assert(await page.isVisible('#mono'));
    assert(await page.isVisible('#device [aria-label="Mono check"]'));
    assert.equal(await page.evaluate(()=>JSON.stringify(p)),settings);
    if(!safari){
      assert(await page.evaluate(()=>running&&player.current));
      await page.tap('#repeat');
    }
    // A denied native request must still leave a working viewport-sized player.
    await page.evaluate(()=>{
      Object.defineProperty(document,'fullscreenEnabled',{value:true});
      document.documentElement.requestFullscreen=()=>Promise.reject(new Error('web view'));
    });
    await page.tap('#showStage');
    await page.waitForSelector('#fullscreenHelp[open]');
    await page.tap('#fullscreenHelp button');
    assert(await page.isVisible('#expandStage'));
    await check(page);
    await size(844,390);
    await check(page);
    await page.tap('#stageMore');
    await page.tap('#exitStage');
    await page.waitForSelector('html:not(.stage) #showStage');
    assert.equal(await page.evaluate(()=>JSON.stringify(p)),settings);
    await page.goto(url+'?fullscreen=1#jawbreaker');
    await check(page);
    assert.match(await page.textContent('#preset option:checked'),/Jawbreaker/);
    await page.tap('#stageMore');
    await page.keyboard.press('Escape');
    assert.equal(await stage(),1);
    assert(await page.isHidden('#transportBar'));
    await page.keyboard.press('Escape');
    assert.equal(await stage(),0);
    if(!safari){
      await page.goto(url+'?fullscreen=0');
      await page.tap('#showStage');
      await page.waitForFunction(()=>document.fullscreenElement===document.documentElement);
      await check(page);
      await page.tap('#stageMore');
      await page.tap('#exitStage');
      await page.waitForFunction(()=>!document.fullscreenElement);
      assert.equal(await stage(),0);
    }
    await page.goto(url+'?fullscreen=1');
    assert(await page.isVisible('#expandStage'));
    if(!safari){
      await page.tap('#expandStage');
      await page.waitForFunction(()=>document.fullscreenElement===document.documentElement&&$('#expandStage').hidden);
      await check(page);
      await page.tap('#stageMore');await page.tap('#exitStage');
      await page.waitForFunction(()=>!document.fullscreenElement);
      assert.equal(await stage(),0);
    }
    await page.goto(url+'?fullscreen=1&grip=grid');
    await page.evaluate(()=>{
      Object.defineProperty(navigator,'userAgent',{value:'iPhone Safari'});
      Object.defineProperty(document,'fullscreenEnabled',{value:false});
    });
    await page.tap('#expandStage');
    await page.waitForSelector('#fullscreenHelp[open] #safariHelp:visible');
    await page.tap('#fullscreenHelp button');
    await check(page);
    await page.tap('#stageMore');
    await check(page);
    // The first touch outside the drawer must also operate the panel.
    await page.goto(url+'?fullscreen=1#chromium');
    // Model an iPhone cutout and home indicator in desktop browser engines.
    await size(812,375);
    await page.evaluate(()=>{
      for(const rule of document.querySelectorAll('head style')){
        if(rule.textContent.includes('env(safe-area-inset-'))rule.textContent=rule.textContent
          .replaceAll('env(safe-area-inset-bottom)','20px')
          .replace(/env\(safe-area-inset-(left|right)\)/g,'50px');
      }
    });
    await check(page);
    assert.equal((await face.boundingBox()).width,712);
    await page.tap('#device .trace');
    assert(await page.evaluate(()=>$('#readerPages').getBoundingClientRect().bottom<=innerHeight-20));
    await page.tap('#shut');
    // A cold device may refuse the first start. Exercise recovery and a
    // persistent failure without playing audio through the test machine.
    await page.evaluate(()=>{
      $('#vol').value=0;
      window.originalConnect=connectAudio;
      window.starts=0;
      connectAudio=()=>({context:{state:'suspended',resume(){
        starts++;
        return Promise.reject(new Error('Audio device unavailable'));
      }}});
    });
    await page.tap('#stagePlay');
    await page.waitForFunction(()=>starts===2&&!$('#stagePlay').hasAttribute('aria-busy'));
    assert.match(await page.innerText('#playingValue'),/Tap Loop again/);
    assert.equal(await page.evaluate(()=>running),false);
    await page.evaluate(()=>{
      const ctx={state:'suspended',async resume(){
        if(++starts===3)return new Promise(()=>{});
        connectAudio=originalConnect;
        this.state='running';
      }};
      connectAudio=()=>({context:ctx});
    });
    await page.tap('#stagePlay');
    assert.equal(await page.textContent('#stagePlay span'),'Wait');
    assert(await page.isHidden('#playingValue'));
    await page.waitForFunction(()=>running&&player.current);
    assert.equal(await page.evaluate(()=>starts),4);
    await page.tap('#stagePlay');
    await page.waitForFunction(()=>!running);
    await page.tap('#stageMore');
    assert(await page.evaluate(()=>$('#transportBar').getBoundingClientRect().bottom<=innerHeight-20));
    await page.tap('#device [aria-label="Shape"]');
    assert(await page.isHidden('#transportBar'));
    assert(await page.isVisible('#device [aria-label="Encoder 2 · B Trim"]'));
    await page.goto(url+'?fullscreen=1');
    await screenControls(page);
    await page.goto(url+'#panel-only');
    await page.waitForSelector('#parameterMap[open] #parameterRows tr:visible');
    assert.equal(await stage(),0);
    assert.equal(await page.textContent('#mapCount'),'61 / 136');
    assert.equal(await page.locator('#parameterRows tr:visible').count(),61);
    for(const [w,h] of [[390,844],[844,390]]){
      await size(w,h);
      await page.waitForFunction(()=>!document.documentElement.classList.contains('stage')&&
        Math.abs($('#parameterMap').getBoundingClientRect().top)<3);
    }
    await page.goto(url+'#parameters');
    await page.waitForFunction(()=>$('#mapCount').textContent==='136 / 136');
    await page.goto(url+'?core=42');
    assert.equal(await stage(),0);
    assert.equal(await page.locator('#showStage').isVisible(),false);
    await size(390,844);
    await page.addInitScript(()=>Object.defineProperty(navigator,'standalone',{value:true}));
    await page.goto(url+'?installed=1');
    await check(page);
    assert(await page.isHidden('#expandStage'));
    assert.deepEqual(errors,[]);
    console.log((safari?'WebKit':'Chrome')+' landscape passed. Rotation, fit, patch changes, fullscreen fallback, exit and earlier panels.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
