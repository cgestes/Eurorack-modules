// node melody/modules/detonneur/tests/fullscreen.cjs [--webkit] [--live] [--write] : plays the phone view with touches.
// --webkit checks the layout in Safari's engine, --live the published page against this one, --write refreshes phone.png.
// Needs playwright or playwright-core (set PLAYWRIGHT to its folder if Node cannot find it).
const path=require('path'),fs=require('fs'),assert=require('assert');
const {chromium,webkit}=require(process.env.PLAYWRIGHT||'playwright');
const has=x=>process.argv.includes('--'+x),safari=has('webkit'),live=has('live');
const home=path.resolve(__dirname,'..'),file=path.resolve(home,'../../prototypes/detonneur.html');
const PAGE=live?'https://cgestes.github.io/Eurorack-modules/prototypes/melody/detonneur.html':'file://'+file;
const ok=(name,x=true)=>{assert(x,name);console.log('ok   '+name)};
// iPhone SE, SE with Safari's bars, 13 mini, 16 Pro in Safari and from the Home Screen, 16 Pro Max.
const PHONES=[[568,255],[667,331],[812,331],[874,338],[874,402],[956,440]];
async function open(browser,query='',w=390,h=760){
 const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:w,height:h},deviceScaleFactor:2});
 page.setDefaultTimeout(8000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const res=await page.goto(PAGE+query);if(live)assert((await res.body()).equals(fs.readFileSync(file)),'the published page differs from this one');
 const ev=(f,a)=>page.evaluate(f,a),size=async(width,height)=>{await page.setViewportSize({width,height});await ev(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))};
 const at=(type,name,i)=>ev(([type,name,i])=>{const c=controls.find(c=>c.type===type&&(c.key===name||c.act===name||c.label===name)&&(i===null||c.i===i)),m=c.el.getScreenCTM();return {x:m.e,y:m.f}},[type,name,i??null]);
 const tap=async(...a)=>{const p=await at(...a);await page.touchscreen.tap(p.x,p.y)};
 return {page,errors,ev,size,at,tap};
}
// Everything a finger needs is on the screen, round, uncovered and large enough.
async function fits(p,name){
 const bad=await p.ev(()=>{
  const bad=[],pads=page0.classList.contains('pads'),phone=innerWidth>innerHeight,menu=page0.classList.contains('stageMenu'),bar=$('.bar').getBoundingClientRect();
  const faces=[...document.querySelectorAll(pads?'#expanders svg.face':'#device svg.face')];
  for(const f of faces){const b=f.getBoundingClientRect();if(phone&&(Math.abs(b.top)>1||Math.abs(b.bottom-innerHeight)>1))bad.push('panel height');if(b.left<-.5||b.right>$('#stageKeys').getBoundingClientRect().right+.5)bad.push('panel width')}
  let small=99;
  for(const c of controls){
   if((c.face>0)!==pads)continue;
   const m=c.el.getScreenCTM();if(Math.abs(m.a-m.d)>.002)bad.push('oval '+c.label);
   if(m.e<0||m.e>innerWidth||m.f<0||m.f>innerHeight)bad.push('outside '+c.label);
   if(menu&&m.f>bar.top-1)continue;
   const hit=document.elementFromPoint(m.e,m.f)?.closest('.control');if(hit!==c.el)bad.push('covered '+c.label+' by '+hit?.getAttribute('aria-label'));
   if(c.type==='jack')continue;
   const reach=Math.max(...[...c.el.querySelectorAll(':scope>rect[fill=transparent]')].map(r=>{const b=r.getBoundingClientRect();return Math.min(b.width,b.height)}));small=Math.min(small,reach);
  }
  for(const b of document.querySelectorAll('#stageKeys button')){const r=b.getBoundingClientRect();if(r.width<44||r.height<44)bad.push('small '+b.id);if(!b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))bad.push('covered '+b.id)}
  if(menu)for(const b of document.querySelectorAll('.bar button,.bar select,.bar input')){const r=b.getBoundingClientRect();if(!r.width)continue;if(r.left<bar.left||r.right>bar.right+.5||r.top<0||r.bottom>innerHeight||r.height<40||!b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))bad.push('menu '+b.id)}
  if(menu&&phone){const row=s=>Math.round($(s).getBoundingClientRect().top/8);if(row('#preset')!==row('#kick')||row('#bpm')!==row('#vol')||row('#bpm')!==row('#exitStage')||row('#bpm')===row('#kick'))bad.push('menu rows')}
  if(document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)bad.push('page scrolls');
  return {bad,small};
 });
 assert.deepStrictEqual(bad.bad,[],name);return bad.small;
}
async function layoutPart(browser){
 const p=await open(browser),{page,ev,size}=p,settings=()=>ev(()=>JSON.stringify([state,blow,fx,slots]));
 const before=await settings();ok('upright, the page stays a page',await ev(()=>!inStage()));
 ok('upright, nothing is wider than the screen',await ev(()=>document.documentElement.scrollWidth<=innerWidth));
 for(const [w,h] of PHONES){
  await size(w,h);assert(await ev(()=>inStage()),'turning opens fullscreen');let small=99;
  for(let i=0;i<2;i++){small=Math.min(small,await fits(p,w+'x'+h));await page.tap('#stageMore');await fits(p,w+'x'+h+' menu');await page.tap('#stageMore');await page.tap('#stagePads')}
  ok(`${w} x ${h}: both screens and the menu fit, smallest target ${small.toFixed(0)} px`,small>=(w<600?22:28));
 }
 await size(390,760);ok('turning back returns to the page, unchanged',await ev(()=>!inStage()&&!document.querySelector('.control').getAttribute('transform').includes('scale'))&&await settings()===before);
 // The cutout on both sides and the home indicator, which desktop engines do not have.
 await ev(()=>{for(const r of document.querySelectorAll('head style'))r.textContent=r.textContent.replaceAll('env(safe-area-inset-bottom)','20px').replace(/env\(safe-area-inset-(left|right)\)/g,'62px')});
 for(const h of [338,402]){
  await size(874,h);await fits(p,'cutout');await page.tap('#stageMore');
  ok('874 x '+h+' with a cutout: panel, strip and menu stay clear of it',await ev(()=>{const all=['#device svg.face','#stageKeys','.bar'].map(s=>$(s).getBoundingClientRect());return all.every(b=>b.left>=61.5&&b.right<=innerWidth-61.5)&&all[2].bottom<=innerHeight-20&&$('#stageMore span').getBoundingClientRect().bottom<=innerHeight-20}));
  await page.tap('#stageMore');
 }
 assert.deepStrictEqual(p.errors,[]);await page.close();
}
async function touchPart(browser){
 const p=await open(browser,'?fullscreen=1',844,390),{page,ev,at,tap}=p;
 await tap('pot','1.span');ok('a touched knob shows its value',/2 Span/.test(await page.innerText('#playingValue')));
 await tap('jack','CLOCK');ok('a touched jack says what it is for',/Tapage/.test(await page.innerText('#playingValue')));
 await ev(()=>{page=3;paint()});await tap('key','shift');ok('a tap on SHIFT names the second row',/Clump/.test(await page.innerText('#playingValue'))&&await ev(()=>shifted));await tap('key','shift');ok('a second tap goes back',await ev(()=>!shifted));
 await ev(()=>{edit=1;put('1.figure',8);put('1.place',4);rebuild();paint()});await tap('encoder','Encoder 4');ok('a tap on Weight shuts a step of the figure',/Weight/.test(await page.innerText('#playingValue'))&&await ev(()=>get('1.weight')===0&&state.v[1].figure===DRAWN));
 const first=await page.inputValue('#preset');await page.tap('#stageMore');await page.tap('#nextPatch');
 ok('More changes the patch',await page.inputValue('#preset')!==first);await page.tap('#prevPatch');assert.equal(await page.inputValue('#preset'),first);
 await tap('key','edit',2);ok('the first touch on the panel closes the menu and plays',await ev(()=>edit===2&&!page0.classList.contains('stageMenu')));
 await page.tap('#stagePads');ok('Pads shows the two expanders',await page.isVisible('#device2')&&await page.isVisible('#device3')&&await page.isHidden('#device svg.face'));
 await tap('switch','b.pads');ok('a tap in the middle of a three-way switch',await ev(()=>blow.pads===1));await ev(()=>{blow.pads=0;paint()});
 await tap('key','fx',1);ok('a tapped effect stays on',await ev(()=>rack.on(1,1)));await tap('key','fx',1);
 if(!safari){
  const cdp=await page.context().newCDPSession(page),fingers=new Map();
  const send=async(type,id,x,y)=>{ // an End lists the finger that leaves, the others list all that touch
   const lift=fingers.get(id);if(type==='End')fingers.delete(id);else fingers.set(id,{id,x,y});
   await cdp.send('Input.dispatchTouchEvent',{type:'touch'+type,touchPoints:type==='End'?[lift]:[...fingers.values()]})};
  const slide=async(c,dx,dy)=>{const {x,y}=await at(...c);await send('Start',1,x,y);for(let i=1;i<=8;i++)await send('Move',1,x+dx*i/8,y+dy*i/8);await send('End',1)};
  await page.tap('#stagePads');await ev(()=>{put('0.density',50);rebuild();paint()});
  await slide(['pot','0.density'],50,4);const right=await ev(()=>get('0.density'));await slide(['pot','0.density'],-100,3);const left=await ev(()=>get('0.density'));await slide(['pot','0.density'],2,-60);
  ok('a knob turns sideways as well as up and down',right>70&&left<right-50&&await ev(l=>get('0.density')>l+30,left));
  await ev(()=>{page=1;put('g.key',0);rebuild();paint()});await slide(['encoder','Encoder 1'],70,0);ok('so does an encoder',await ev(()=>get('g.key')>2));
  await ev(()=>{page=3;put('1.clump',0);put('1.rhythm',0);edit=1;rebuild();paint()});const up=await at('key','shift'),turned=await at('encoder','Encoder 4');
  await send('Start',1,up.x,up.y);await send('Start',2,turned.x,turned.y);for(let i=1;i<=6;i++)await send('Move',2,turned.x+i*8,turned.y);await send('End',2);await send('End',1);
  ok('SHIFT under one finger, an encoder under another',await ev(()=>get('1.clump')>10&&get('1.figure')===0&&!shifted));
  // Two pads under two fingers, one of them held while the other screen is open.
  await page.tap('#stagePads');const a=await at('key','fx',3),b=await at('key','cell',4);
  await send('Start',1,a.x,a.y);await send('Start',2,b.x,b.y);await page.waitForTimeout(350);
  ok('two pads play under two fingers',await ev(()=>rack.want[3].down&&boom.hand()?.cell===4));
  await send('End',2);const s=await page.locator('#stagePads').boundingBox();await send('Start',2,s.x+s.width/2,s.y+s.height/2);await send('End',2);
  ok('a held pad keeps playing while you flip screens',await ev(()=>!page0.classList.contains('pads')&&rack.want[3].down&&!boom.hand()&&$('#stagePads').classList.contains('busy')));
  await send('End',1);ok('and stops when the finger leaves',await ev(()=>!rack.want[3].down&&!rack.want[3].on));
 }
 await page.tap('#stageMore');await page.keyboard.press('Escape');ok('Escape closes the menu first',await ev(()=>inStage()&&!page0.classList.contains('stageMenu')));
 await ev(()=>dispatchEvent(new Event('beforeprint')));ok('printing gets the true 1:1 drawing',await ev(()=>![...document.querySelectorAll('.control,.mount')].some(e=>e.getAttribute('transform').includes('scale'))));await ev(()=>dispatchEvent(new Event('afterprint')));
 await fits(p,'after printing');await page.tap('#stageMore');await page.tap('#exitStage');ok('Exit returns to the page',await ev(()=>!inStage()));
 assert.deepStrictEqual(p.errors,[]);await page.close();
}
async function soundPart(browser){
 const p=await open(browser),{page,ev,size}=p;
 await page.tap('#play');await page.waitForFunction(()=>running&&count>3);await ev(()=>{window.first=ctx});await size(844,390);
 ok('turning the phone does not interrupt the tune',await ev(()=>running&&ctx===window.first)&&await page.innerText('#stagePlay')==='STOP');
 await ev(()=>ctx.suspend());await ev(()=>document.dispatchEvent(new Event('visibilitychange')));
 const n=await ev(()=>count);await page.waitForFunction(n=>count>n+4,n);ok('coming back to the page picks the tune up again',await ev(()=>ctx.state==='running'));await page.tap('#stagePlay');ok('Stop stops',await ev(()=>!running));
 // A phone may refuse or stall the first start.
 await ev(()=>{window.tries=0;ctx={state:'suspended',currentTime:0,close:async()=>{},resume(){tries++;return Promise.reject(new Error('device unavailable'))}}});
 await page.tap('#stagePlay');await page.waitForFunction(()=>tries===2&&!starting);
 ok('a refused start is tried twice, then says so',await ev(()=>!running&&ctx===null)&&/Tap Play again/.test(await page.innerText('#playingValue')));
 await ev(()=>{ctx={state:'suspended',currentTime:0,close:async()=>{},resume:()=>new Promise(()=>{})}});
 await page.tap('#stagePlay');ok('while a start hangs, the button says Wait',await page.innerText('#stagePlay')==='WAIT');
 await page.waitForFunction(()=>!starting);ok('it gives up after four seconds',await ev(()=>!running));
 await page.tap('#stagePlay');await page.waitForFunction(()=>running&&count>3);ok('and the next tap plays');await page.tap('#stagePlay');
 assert.deepStrictEqual(p.errors,[]);await page.close();
}
async function linkPart(browser){
 let p=await open(browser,'?fullscreen=1&pads#tuned-kick',844,390);
 ok('a link opens the pads with a patch',await p.ev(()=>inStage()&&page0.classList.contains('pads')&&state.name==='Tuned kick'));await p.page.close();
 p=await open(browser,'?fullscreen=0',844,390);ok('?fullscreen=0 keeps the page when the phone turns',await p.ev(()=>!inStage()));
 await p.ev(()=>{Object.defineProperty(document,'fullscreenEnabled',{value:true,configurable:true});page0.requestFullscreen=()=>Promise.reject(new Error('no'))});
 await p.page.tap('#showStage');await fits(p,'refused');ok('a browser that refuses fullscreen still gets the full panel');await p.page.close();
 p=await open(browser,'?fullscreen=1',390,760);await fits(p,'upright');await p.page.tap('#stageMore');await fits(p,'upright menu');ok('upright fullscreen fits and asks to turn the phone',await p.page.isVisible('#turnHint'));await p.page.close();
 if(!safari){
  p=await open(browser,'?fullscreen=0',844,390);await p.page.tap('#showStage');await p.page.waitForFunction(()=>document.fullscreenElement===page0);await fits(p,'native');
  await p.page.tap('#stageMore');await p.page.tap('#exitStage');await p.page.waitForFunction(()=>!document.fullscreenElement&&!inStage());ok('where the browser allows it, its bars go away too');await p.page.close();
 }
}
async function picture(browser){ // both screens, one above the other
 const p=await open(browser,'?fullscreen=1',812,393),{page,ev}=p,shot=async()=>'data:image/png;base64,'+(await page.screenshot()).toString('base64');
 await ev(()=>{shown=22;paint()});const a=await shot();await page.tap('#stagePads');await ev(()=>{rack.press(0,[1,1,1]);rack.release(0,true);still();paint()});const b=await shot();
 const sheet=await browser.newPage({viewport:{width:1000,height:1000},deviceScaleFactor:1});
 await sheet.setContent(`<div style="display:inline-grid;gap:18px;padding:18px;background:#e9e7dd">${[a,b].map(s=>`<img width="812" style="border-radius:26px" src="${s}">`).join('')}</div>`,{waitUntil:'load'});
 await sheet.locator('div').screenshot({path:path.join(home,'phone.png')});await sheet.close();await page.close();
}
(async()=>{
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{await Promise.all([layoutPart,touchPart,linkPart,...safari?[]:[soundPart]].map(f=>f(browser)));if(has('write'))await picture(browser);console.log((safari?'WebKit':'Chrome')+' phone view passed')}
 finally{await browser.close()}
})().catch(e=>{console.error('FAIL '+e.message);process.exit(1)});
