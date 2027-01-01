// Optional Chrome interaction checks. Run with --export to regenerate the study.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const file = name=>path.join(__dirname,name);
const url = pathToFileURL(file('Tapage.html')).href;
const viewport = {width:1320,height:908};

// Show the same instant at the same scale on both panels. Freeze the rendered
// markup so the second view cannot advance while the first one is captured.
async function panelSnapshot(page,scale) {
  return page.evaluate(scale=>{
    const root=document.documentElement.cloneNode(true);
    const img=document.createElement('img');
    img.id='lcd';
    img.src=document.getElementById('lcd').toDataURL();
    root.querySelector('#lcd').replaceWith(img);
    root.querySelectorAll('script,.print,aside,dialog,#exit').forEach(e=>e.remove());
    const css=document.createElement('style');
    css.textContent=':root{color-scheme:light}body{background:transparent}body:before,body>.noise{display:none}'+
      'main{padding:19px 0 0;min-height:0}#rack{width:calc(var(--width) * '+scale+'px);min-width:0}';
    root.querySelector('head').append(css);
    return root.outerHTML;
  },scale);
}

async function compare(browser,page) {
  const html=await panelSnapshot(page,6);
  const view=await browser.newPage();
  await view.setViewportSize({width:960,height:884});
  await view.setContent(`<style>
    body{margin:0;display:flex;justify-content:center;gap:15px;background:radial-gradient(ellipse at 30% 20%,#363e3e,#121516)}
    section{margin-top:24px}header{margin:auto;display:flex;justify-content:space-between;align-items:center;
    color:#f0f0eb;font:bold 19px Arial}span{font:13px monospace;color:#c3cecb}
    iframe{height:832px;border:0;display:block}
    </style>`);
  await view.evaluate(async snapshot=>{
    for (const [hp,width] of [[10,50.5],[16,81]]) {
      const el=document.createElement('section');
      el.innerHTML='<header style="width:'+width*6+'px">'+hp+' HP <span>'+width.toFixed(1)+' mm</span></header>';
      const frame=document.createElement('iframe');
      frame.width=width*6+64;
      const loaded=new Promise(done=>frame.onload=done);
      frame.srcdoc=snapshot.replace('<body data-hp="10"','<body data-hp="'+hp+'"');
      el.append(frame); document.body.append(el);
      await loaded;
      assertSize(frame.contentDocument.querySelector('#face').getBoundingClientRect(),width);
      const screen=frame.contentDocument.querySelector('#lcd').getBoundingClientRect();
      if(Math.abs(screen.width-(hp===10?35.04:54)*6)>.1) throw Error('wrong panel in comparison');
    }
    function assertSize(box,width) {
      if(Math.abs(box.width-width*6)>.1||Math.abs(box.height-771)>.1) throw Error('different comparison scales');
    }
  },html);
  await view.screenshot({path:file('Comparison.png')});
  await view.close();
}

// Optional family portrait. Read the unmodified reference faces from the two
// checkouts, and fit them on a common 5.08 mm rack pitch with Tapage.
async function family(browser,page,toil) {
  const scale=7;
  const snapshot=await panelSnapshot(page,scale);
  // The blank catalogue stores three material channels. Use its J1 renderer.
  const finishes=await browser.newPage();
  await finishes.goto(pathToFileURL(file('../../../blanks/prototypes/finishes.html')).href);
  const spin=await finishes.evaluate(async()=>{
    const blank=await panel('grinder-4hp',0,1);
    return blank.querySelector('canvas').toDataURL();
  });
  await finishes.close();
  const svg=src=>'data:image/svg+xml;base64,'+fs.readFileSync(src).toString('base64');
  const panels=[
    [8,40.3,svg(file('../../../NLC/modules/divide-and-conquer/preview/panel-assembled.svg'))],
    [4,20,spin],
    [10,50.5,null],
    [12,60.71985,svg(path.join(toil,'CLONK/PanelDesign/clonk-fitted.svg'))]
  ];
  const view=await browser.newPage({viewport:{width:1274,height:970}});
  await view.setContent(`<style>
    body{margin:0;display:grid;place-items:center;min-height:100vh;background:#171819}
    main{display:flex;align-items:center;background:linear-gradient(#646663,#282927 6%,#0a0a0a 6%,#0a0a0a 94%,#262724 94%,#666864);box-shadow:0 6px 22px #000b}
    section{position:relative;display:grid;place-items:center;overflow:hidden}
    iframe{border:0;position:absolute;top:-19px;width:460px;height:960px}
    img{display:block;height:100%;background:#e8e5db}
    </style><main></main>`);
  await view.evaluate(async({scale,snapshot,panels})=>{
    const height=128.5*scale;
    for (const [hp,width,src] of panels) {
      const holder=document.createElement('section');
      holder.style.cssText='height:'+height+'px;width:'+hp*5.08*scale+'px';
      document.querySelector('main').append(holder);
      if (src) {
        const img=new Image();
        img.src=src;
        img.style.width=width*scale+'px';
        holder.append(img);
        await img.decode();
      } else {
        const frame=document.createElement('iframe');
        const ready=new Promise(done=>frame.onload=done);
        frame.srcdoc=snapshot;
        holder.append(frame);
        await ready;
        const face=frame.contentDocument.querySelector('#face').getBoundingClientRect();
        if (Math.abs(face.height-height)>.1 || Math.abs(face.y-19)>.1) throw Error('wrong panel scale');
      }
    }
  },{scale,snapshot,panels});
  await view.screenshot({path:file('Rack.png')});
  await view.close();
}

// Read the rendered front centres in millimetres. This checks a possible
// envelope only. Flex, component depths and mounting hardware still need CAD.
async function checkEnvelope(page,hp) {
  const compact = hp===10, width=compact?50.5:81;
  const {lcd,lamps,jacks,keys,knob,bolts,labels,panelWidth,lightLabels,frames,ring,legends}=await page.evaluate(()=>{
    const face=document.querySelector('#face').getBoundingClientRect();
    const unit=face.height/128.5;
    function measure(selector) {
      return [...document.querySelectorAll(selector)].map(e=>{
        const b=e.getBoundingClientRect();
        return {x:(b.x+b.width/2-face.x)/unit,y:(b.y+b.height/2-face.y)/unit,
          w:b.width/unit,h:b.height/unit};
      });
    }
    const plate='.plate'+document.body.dataset.hp;
    return {frames:measure(plate+' .output-frame'),ring:measure(plate+' .balance circle')[0],
      legends:measure('.pinlabel use'),lamps:measure('.pinlabel .lamp'),lcd:measure('#lcd')[0],jacks:measure('.port'),keys:measure('.pad'),panelWidth:face.width/unit,
      knob:measure('#encoder')[0],bolts:measure('.bolt'),labels:measure('.pinlabel'),
      lightLabels:[...document.querySelectorAll('.pinlabel')].map(e=>e.scrollWidth-e.clientWidth)};
  });
  const footprint=fs.readFileSync(file('hardware/Tapage.pretty/PJ301M12.kicad_mod'),'utf8');
  const corners=[...footprint.matchAll(/\(start ([-.\d]+) ([-.\d]+)\).*"F.CrtYd"/g)];
  const ys=corners.map(m=>Number(m[2])),xs=corners.map(m=>Number(m[1]));
  assert.ok(ys.length>0);
  assert.ok(Math.abs(panelWidth-width)<.02);
  assert.equal(jacks.length,10);
  assert.equal(labels.length,10);
  assert.equal(frames.length,10);
  assert.equal(legends.length,10);
  assert.ok(Math.hypot(knob.x-ring.x,knob.y-ring.y)<.02,'dial and clock scale must be concentric');
  for (const [i,j] of jacks.entries()) {
    const f=frames[i],l=legends[i];
    assert.ok(Math.hypot(j.x-f.x,j.y-f.y)<.02,'offset output frame '+i);
    assert.ok(l.h>1.6 && l.y+l.h/2 < f.y-f.h/2-.45,'hidden or crowded output label '+i);
  }
  assert.equal(await page.locator('.plate:visible').count(),1);
  assert.equal(await page.locator('.plate:visible use[href="#signature"]').count(),1);
  assert.ok(lightLabels.every(x=>x<=0),'illuminated jack label overflow');
  assert.equal(keys.length,8);
  assert.equal(bolts.length,4);
  for (const x of [7.5,7.5+(hp-3)*5.08]) for (const y of [3,125.5]) {
    assert.ok(bolts.some(b=>Math.hypot(b.x-x,b.y-y)<.02));
  }
  const [aaW,aaH,glassW,glassH,offset]=compact?[35.04,28.03,42.5,33,2.24]:[54,43.2,69.2,50,4.85];
  assert.ok(Math.abs(lcd.w-aaW)<.02 && Math.abs(lcd.h-aaH)<.02);
  assert.ok(Math.abs(lcd.x-width/2)<.02,'screen must be centred');
  assert.ok(keys.every(k=>Math.abs(k.w-5.5)<.02 && Math.abs(k.h-5.5)<.02));
  assert.ok(Math.abs(knob.w-12)<.02);
  if(compact) {
    // Match to the independent front-projection mechanical study, not its artwork.
    const rows=fs.readFileSync(file('hardware/Centres.csv'),'utf8').trim().split('\n').slice(1);
    const centres=new Map(rows.map(row=>{const [key,x,y]=row.split(',');return [key,[+x,+y]]}));
    function at(ref,p) {
      const [x,y]=centres.get(ref);
      assert.ok(Math.hypot(p.x-x,p.y-y)<.025,ref+' mechanical centre mismatch '+JSON.stringify(p));
    }
    at('AA',lcd);
    at('SW109',knob);
    keys.forEach((key,i)=>at('SW'+(101+i),key));
    assert.equal(lamps.length,10);
    lamps.forEach((lamp,i)=>at('D'+(101+i),lamp));
    jacks.forEach((jack,i)=>at('J'+(110+i),jack));
  }
  const top=lcd.y-aaH/2-(compact?2.49:3.4), bottom=Math.max(...jacks.map(j=>j.y))+Math.max(...ys);
  const left=lcd.x-lcd.w/2-offset,flexSpace=width-left-glassW;
  assert.ok(top>=9.25 && bottom<=119.25 && left>=.5 && flexSpace>=2);
  assert.ok(top+glassH<Math.min(...keys.map(k=>k.y-k.h/2)));
  assert.ok(Math.min(...jacks.map(j=>j.y))+Math.min(...ys)>Math.max(...keys.map(k=>k.y+k.h/2)));
  const gap=(p,k,r)=>Math.hypot(Math.max(0,Math.abs(p.x-k.x)-k.w/2),Math.max(0,Math.abs(p.y-k.y)-k.h/2))-r;
  const capGap=Math.min(...keys.map(k=>gap(knob,k,knob.w/2)));
  const cableGap=Math.min(...jacks.map(j=>Math.hypot(knob.x-j.x,knob.y-j.y)))-knob.w/2-5;
  const plugToLabel=Math.min(...jacks.flatMap(j=>labels.map(l=>gap(j,l,5))));
  const sideClearance=Math.min(knob.x,width-knob.x)-knob.w/2;
  const courtyardW=Math.max(...xs)-Math.min(...xs),courtH=Math.max(...ys)-Math.min(...ys);
  let pitch=Infinity;
  for (const [i,a] of jacks.entries()) {
    assert.ok(a.x+Math.min(...xs)>.5 && a.x+Math.max(...xs)<width-.5);
    for (const b of jacks.slice(i+1)) {
      const dx=Math.abs(a.x-b.x),dy=Math.abs(a.y-b.y);
      assert.ok(dx>courtyardW || dy>courtH,'overlap of jack courtyards');
      pitch=Math.min(pitch,Math.hypot(dx,dy));
    }
  }
  console.log(hp+' HP, projected mm',{top,bottom,left,flexSpace,capGap,cableGap,sideClearance,pitch,plugToLabel});
  assert.ok(pitch>=10 && plugToLabel>=0 && capGap>=6 && cableGap>=9);
}

async function check(browser) {
  const page = await browser.newPage({viewport});
  const errors = [];
  page.on('pageerror',err=>{errors.push(err.message);if(errors.length<=4)console.error(err.message)});
  const read = id=>page.locator('#'+id).textContent();
  const click = selector=>page.locator(selector).click({timeout:3000});
  const active = selector=>page.getAttribute(selector,'aria-pressed');
  await page.clock.install({time:new Date('2026-01-01T10:00:00Z')});
  await page.clock.pauseAt(new Date('2026-01-01T10:00:01Z'));
  await page.goto(url);
  await checkEnvelope(page,10);
  const advance = ms=>page.clock.fastForward(ms);
  const live=()=>Promise.all(Array.from('ABCDEF',n=>read('live'+n)));
  assert.deepEqual(await live(),['×1','×2','×4','×24','×3','÷2']);
  await click('[data-jack="1"]');
  assert.equal(await read('clockName'),'Clock B');
  await advance(6210);
  await click('[data-ratio="5:4"]');
  await advance(35743); // 89.5 beats from start
  assert.deepEqual(await Promise.all(['pattern','bar','beat'].map(read)),['03','07','2']);
  assert.equal(await active('[data-ratio="5:4"]'),'true');
  assert.equal(await page.locator('#selectedPulses rect').count(),5);
  await click('[data-when=ptn]');
  await click('#rise');
  await click('#out');
  await click('#plus');
  assert.equal(await read('clockName'),'Clock C');
  await click('[data-fast="÷2"]');
  await click('#minus');
  await click('[data-fast="×2"]');
  assert.equal(await page.locator('#channels .waiting').count(),2);
  assert.deepEqual(await Promise.all(['toB','toC'].map(read)),['→×2','→÷2']);
  assert.deepEqual(await live(),['×1','5:4','×4','×24','×3','÷2']);
  assert.equal(await read('destination'),'CH B');
  assert.equal(await read('target'),'5:4 → ×2');
  assert.equal(await read('message'),'ARMED ×2 · PTN IN 2 BARS');
  assert.equal(await page.evaluate(()=>t.queued.target),136);
  const snapshot = ()=>Promise.all(['pattern','bar','beat','target','message'].map(read));
  const before=await snapshot();
  await click('[data-size="16"]');
  await checkEnvelope(page,16);
  assert.deepEqual(await snapshot(),before);
  await click('[data-size="10"]');
  assert.deepEqual(await snapshot(),before);
  await click('#lcd');
  assert.equal(await page.locator('#pixelView').isVisible(),true);
  for (const z of [1,2,3]) {
    await click('[data-zoom="'+z+'"]');
    assert.equal((await page.locator('#pixelCanvas').boundingBox()).width,160*z);
  }
  if (process.argv.includes('--export')) await page.locator('#pixelCanvas').screenshot({path:file('LCD-3x.png')});
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#lcd').evaluate(e=>e===document.activeElement),false);
  if (process.argv.includes('--export')) {
    await page.screenshot({path:file('Preview.png')});
    // A fitted 10 HP view without the browser controls, at 8 pixels per mm.
    const zoom=await page.addStyleTag({content:'#rack{width:404px}'});
    await page.locator('#face').screenshot({path:file('Tapage-10HP.png')});
    await zoom.evaluate(el=>el.remove());
    fs.writeFileSync(file('LCD-160x128.png'),Buffer.from(await page.locator('#lcd').evaluate(e=>e.toDataURL().split(',')[1]),'base64'));
    fs.mkdirSync(file('output/pdf'),{recursive:true});
    await page.pdf({path:file('output/pdf/Tapage-1-to-1.pdf'),preferCSSPageSize:true,printBackground:true});
    await compare(browser,page);
    if (process.env.TOIL_PANELS) await family(browser,page,process.env.TOIL_PANELS);
  }
  await advance(1400);
  assert.match(await read('next'),/PTN 04 IN 4 BEATS/);
  await advance(1700);
  assert.equal(await read('pattern'),'04');
  assert.equal(await active('[data-ratio="×2"]'),'true');
  assert.equal(await read('destination'),'CH B');
  assert.equal(await read('target'),'×2');
  assert.deepEqual(await live(),['×1','×2','÷2','×24','×3','÷2']);
  assert.equal(await page.locator('#channels .waiting').count(),0);
  await click('#out');
  assert.match(await read('destination'),/RAMP/);
  await advance(7400);
  assert.equal(await read('bpm'),'136.0');
  await click('#ramp'); await click('#ramp'); await click('#ramp');
  assert.equal(await read('target'),'STEP');
  await click('[data-when=beat]');
  await click('#minus'); await click('#minus');
  assert.equal(await read('bpm'),'136.0');
  await advance(500); assert.equal(await read('bpm'),'134.0');
  await page.locator('#plus').hover();
  await page.mouse.down(); await advance(260);
  assert.equal(await read('bpm'),'138.0');
  await page.mouse.up(); await advance(500);
  assert.equal(await read('bpm'),'134.0');
  const box=await page.locator('#encoder').boundingBox();
  const x=box.x+box.width/2, y=box.y+box.height/2;
  await page.mouse.move(x,y); await page.mouse.down();
  await page.mouse.move(x,y-48,{steps:10}); await page.mouse.up();
  assert.match(await read('target'),/142.0/);
  assert.match(await read('message'),/PUSH TO ARM/);
  await click('#encoder');
  assert.match(await read('message'),/ARMED/);
  await click('#encoder');
  await advance(500); assert.equal(await read('bpm'),'134.0');
  await click('#out');
  for (const label of ['÷2','÷4','×4','×2']) {
    await click('[data-fast="'+label+'"]');
    assert.ok((await read('message')).includes('ARMED '+label+' · BEAT'));
    await advance(500);
    assert.equal(await active('[data-ratio="'+label+'"]'),'true');
    assert.equal(await read('bpm'),'134.0');
  }
  await click('#encoder');
  for(let i=0;i<4;i++) await page.keyboard.press('ArrowDown');
  await click('#encoder'); await advance(500);
  assert.equal(await active('[data-ratio="×1"]'),'true');
  await click('[data-fast="÷4"]'); await click('[data-fast="÷4"]');
  assert.doesNotMatch(await read('message'),/ARMED/);
  await click('#encoder');
  await page.keyboard.press('ArrowUp');
  assert.equal(await read('target'),'5:4');
  await click('#encoder'); await advance(500);
  assert.equal(await active('[data-ratio="5:4"]'),'true');
  await page.keyboard.press('q');
  await page.keyboard.press('2');
  await page.keyboard.press('f');
  assert.match(await read('message'),/→ ×2 · BAR/);
  await page.keyboard.press('Space');
  assert.equal(await active('#run'),'false');
  assert.equal(await active('[data-ratio="5:4"]'),'true');
  await click('[data-ratio="7:4"]');
  assert.equal(await active('[data-ratio="7:4"]'),'true');
  await click('[data-bars="32"]'); await click('#run');
  await click('[data-when=ptn]'); await click('#fall'); await click('[data-ratio="2:3"]');
  await click('[data-bars="16"]');
  assert.equal(await read('length'),'32 BARS → 16');
  const checkLabels = ()=>page.evaluate(()=>{
    const lcd=document.getElementById('lcd');
    const errors=[];
    if(lcd.width!==160||lcd.height!==128)errors.push('framebuffer dimensions');
    if(screenDriver.render())errors.push('renderer overflow or unsupported glyph');
    const image=lcd.getContext('2d').getImageData(0,0,160,128).data;
    for(let i=0;i<rgb565.length;i++){
      const c=(image[4*i]>>3)<<11|(image[4*i+1]>>2)<<5|image[4*i+2]>>3;
      if(c!==rgb565[i]){errors.push('wrong pixel '+i);break;}
    }
    return errors;
  });
  assert.deepEqual(await checkLabels(),[]);
  await click('[data-when=beat]'); await click('#ramp'); await click('#ramp'); await click('#plus');
  assert.deepEqual(await checkLabels(),[]);
  await click('#out'); await page.keyboard.press('ArrowUp');
  assert.deepEqual(await checkLabels(),[]);
  await page.keyboard.press('Escape');
  await click('#out');
  await click('#focus');
  assert.equal(await page.locator('aside').isVisible(),false);
  await click('#exit'); await click('#guide');
  assert.equal(await page.locator('#help').isVisible(),true);
  await page.keyboard.press('Escape');
  for(const [width,height] of [[1280,768],[920,760],[390,844],[320,660]]) {
    await page.setViewportSize({width,height});
    await advance(100);
    assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),'overflow at '+width);
    assert.equal(await page.locator('#monitor:visible').count(),1);
    assert.equal(await page.locator('#ratios button:visible').count(),18);
    assert.deepEqual(await checkLabels(),[]);
    await click('[data-size="16"]');
    assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),'wide panel overflow at '+width);
    assert.deepEqual(await checkLabels(),[]);
    await click('[data-size="10"]');
  }
  // A heavily patched display still fits with a pending change on each output.
  await page.setViewportSize(viewport);
  await click('#run');
  for (let i=0;i<6;i++) {
    await click('[data-channel="'+i+'"]');
    await click('[data-ratio="÷16"]');
  }
  await click('#run');
  await click('[data-when=ptn]');
  for (let i=0;i<6;i++) {
    await click('[data-channel="'+i+'"]');
    await click('[data-ratio="OFF"]');
  }
  assert.equal(await page.locator('#channels .waiting').count(),6);
  for (const width of [320,390,920,1320]) {
    await page.setViewportSize({width,height:908});
    assert.ok(await page.evaluate(()=>[...document.querySelectorAll('#channels button')].every(b=>b.scrollWidth<=b.clientWidth)),'queued clock label at '+width);
  }
  assert.deepEqual(await checkLabels(),[]);
  await click('#out');
  await click('#plus');
  assert.equal(await read('clockName'),'Clock A');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#channels .waiting').count(),5);
  await click('#minus');
  assert.equal(await read('clockName'),'Clock F');
  assert.deepEqual(await checkLabels(),[]);
  await click('#run');
  assert.equal(await page.locator('#channels .waiting').count(),0);
  await click('[data-ratio="OFF"]');
  assert.equal(await page.locator('#selectedPulses rect').count(),0);
  await click('[data-channel="0"]'); await click('[data-ratio="×24"]');
  assert.equal(await page.locator('#selectedPulses rect').count(),96);
  await click('#run');
  await click('[data-ratio="OFF"]');
  assert.equal(await page.locator('#channels .waiting').count(),1);
  await page.reload();
  assert.deepEqual(await live(),['×24','÷16','÷16','÷16','÷16','OFF']);
  assert.equal(await page.locator('#channels .waiting').count(),0);
  // Exercise the real transport formatter, glyph widths and every ratio pair.
  const draws=await page.evaluate(()=>{
    let frames=0;
    for(const boundary of ['beat','bar','ptn'])for(const a of RATIOS)for(const b of RATIOS) {
      when=boundary;
      t.rewind();
      t.setLength(32);
      for(let i=0;i<6;++i)t.setOutput(i,a.label);
      t.start();
      t.setLength(16);
      for(let i=0;i<6;++i)t.setOutput(i,b.label,boundary);
      outMode=true; display();
      outMode=false; t.arm(240,boundary,16); display();
      frames+=2;
    }
    return frames;
  });
  assert.equal(draws,1944);
  console.log(draws,'live LCD combinations passed');
  assert.deepEqual(errors,[]);
  await page.close();
  console.log('Chrome passed display, controls, timing and viewport checks');
}

async function monitor(browser) {
  const page=await browser.newPage({viewport});
  // Meter the browser graph silently. Headless Chrome can report "running"
  // while its device clock is stalled, e.g. when there is no active output.
  await page.addInitScript(()=>{
    window.AudioContext=class extends window.AudioContext {
      constructor(options) {super({...options,sinkId:{type:'none'}})}
    };
  });
  await page.goto(url);
  await page.click('#run');
  await page.click('[data-ratio="7:4"]');
  await page.click('#run');
  for (const mode of ['click','groove','off']) {
    await page.click('[data-sound='+mode+']');
    // Confirm that the graph is processing before opening the measurement window.
    await page.waitForFunction(()=>audio?.state==='running' && audio.currentTime>.05,null,{timeout:5000});
    if (mode==='off') {
      assert.equal(await page.evaluate(()=>voices.size),0,'active sources after Off');
    }
    const peak=await page.evaluate(async()=>{
      const meter=audio.createAnalyser();
      master.connect(meter);
      // A time-domain read spans fftSize recent samples. Measure Off over
      // complete windows after the stop command reaches the render thread.
      const firstWindow=audio.currentTime+(meter.fftSize+128)/audio.sampleRate;
      let peak=0;
      const a=new Float32Array(meter.fftSize);
      for(let i=0;i<85;i++) {
        await new Promise(resolve=>setTimeout(resolve,16));
        if (monitor==='off' && audio.currentTime<firstWindow) continue;
        meter.getFloatTimeDomainData(a);
        peak=Math.max(peak,...a.map(Math.abs));
      }
      if (audio.currentTime<firstWindow) throw Error("stalled Web Audio monitor");
      master.disconnect(meter);
      return peak;
    });
    console.log(mode,peak.toFixed(4));
    assert.ok(mode==='off'?peak<0.0001:peak>0.01);
  }
  // Count hat and kick calls from the actual scheduler over one bar using
  // a fixed 20 ms poll interval, independent of host CPU load.
  const starts = await page.evaluate(()=>{
    const savedVoice=voice, savedAudio=audio;
    const result=[];
    monitor='groove';
    t.rewind();
    t.arm(120,'bar',0);
    t.start();
    scheduled=0;
    voice=(at,hz)=>{if(hz===5800 || hz===160) result.push([hz,at+t.phase/2])};
    playStep(t,0);
    audio={state:'running',currentTime:0};
    for(let i=0;i<100;i++) {schedule();t.advance(.02)}
    voice=savedVoice;
    audio=savedAudio;
    monitor='off';
    return result.filter(([hz,at])=>at<1.999);
  });
  for (const [hz,count] of [[5800,7],[160,4]]) {
    const times=starts.filter(([f])=>f===hz).map(([,at])=>at);
    assert.equal(times.length,count);
    times.forEach((at,i)=>assert.ok(Math.abs(at-2*i/count)<1e-8));
  }
  await page.close();
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {await check(browser); await monitor(browser)}
  finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
