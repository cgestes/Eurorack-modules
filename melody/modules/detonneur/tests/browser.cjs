// node melody/modules/detonneur/tests/browser.cjs [--write] : plays Detonneur, Derailleur and Dynamiteur in Chrome through Playwright.
// --write also refreshes the pictures and the recordings of all three modules. The recordings need afconvert, from macOS.
// Needs playwright or playwright-core (set PLAYWRIGHT to its folder if Node cannot find it).
const path=require('path'),fs=require('fs'),assert=require('assert');
const {chromium}=require(process.env.PLAYWRIGHT||'playwright');
const write=process.argv.includes('--write'),home=path.resolve(__dirname,'..'),second=path.resolve(home,'../derailleur'),third=path.resolve(home,'../dynamiteur'),root=path.resolve(home,'../../..'),PAGE='file://'+path.join(root,'melody/prototypes/detonneur.html'),shots=process.env.SHOTS||'';
async function open(browser){
 const page=await browser.newPage({viewport:{width:1500,height:1200},deviceScaleFactor:1.5});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>m.type()==='error'&&errors.push(m.text()));
 await page.goto(PAGE);
 const ev=(f,a)=>page.evaluate(f,a),ok=(name,x)=>{assert(x,name);console.log('ok   '+name)};
 const id=(type,key,i)=>ev(([type,key,i])=>controls.find(c=>c.type===type&&(key?c.key===key||c.act===key:true)&&(i===null||c.i===i)).n,[type,key,i??null]);
 const middle=async n=>ev(n=>{const m=controls[n].el.getScreenCTM();return {x:m.e,y:m.f}},n);
 const drag=async(n,dy)=>{const p=await middle(n);await page.mouse.move(p.x,p.y);await page.mouse.down();for(let i=1;i<=10;i++)await page.mouse.move(p.x,p.y-dy*i/10);await page.mouse.up()};
 const click=async(n,o)=>{const p=await middle(n);if(o)await page.keyboard.down(o);await page.mouse.click(p.x,p.y);if(o)await page.keyboard.up(o)};

 return {page,errors,ev,ok,id,middle,drag,click};
}
async function controlsPart(browser){
 const {page,errors,ev,ok,id,middle,drag,click}=await open(browser);
 // Drill pattern: caps, sockets and keys against the panel edge and each other.
 const fit=await ev(()=>{let gap=99,who='';for(const a of controls)for(const b of controls)if(a.n<b.n&&a.face===b.face){const g=Math.hypot(a.x-b.x,a.y-b.y)-a.d/2-b.d/2;if(g<gap&&a.type!=='key'&&b.type!=='key'){gap=g;who=a.label+' / '+b.label}}
  return {gap,who,count:Object.fromEntries(['pot','macro','encoder','key','switch','jack'].map(t=>[t,controls.filter(c=>c.type===t).length]))}});
 console.log('     '+JSON.stringify(fit));ok('plugs clear by 3 mm or more',fit.gap>=3);
 const caps=await ev(()=>{let gap=99;const live=controls.filter(c=>c.type!=='jack');for(const a of live)for(const b of live)if(a.n<b.n&&a.face===b.face)gap=Math.min(gap,Math.hypot(a.x-b.x,a.y-b.y)-a.d/2-b.d/2);return gap});
 console.log('     closest knobs or keys '+caps.toFixed(2)+' mm');ok('knobs and keys clear by 4.5 mm or more',caps>=4.5);
 const reach=await ev(()=>Math.min(...controls.filter(c=>c.type==='jack').flatMap(j=>controls.filter(c=>c.type!=='jack'&&c.face===j.face).map(c=>Math.hypot(c.x-j.x,c.y-j.y)-c.d/2-5))));
 console.log('     closest knob or key to a plug '+reach.toFixed(2)+' mm');
 const clip=await ev(()=>[...document.querySelectorAll('svg.face text, svg.face path')].filter(t=>{if(t.closest('defs'))return false;const b=t.getBoundingClientRect(),d=t.closest('svg.face').getBoundingClientRect();return b.left<d.left-1||b.right>d.right+1||b.top<d.top-1||b.bottom>d.bottom+1}).length);
 ok('no lettering or art leaves the panel',clip===0);

 const dens=await id('pot','1.density');const before=await ev(()=>state.v[1].density);await drag(dens,40);
 ok('a pot drags',await ev(b=>state.v[1].density>b,before));
 await click(await id('key','edit',2));await click(await id('key','page',4));
 ok('a number key and Pitch move the encoders to voice 3',await ev(()=>pageKeys()[0]==='2.line'));
 const e1=await id('encoder',null,0);const l0=await ev(()=>state.v[2].line);await drag(e1,60);ok('an encoder turns',await ev(l=>state.v[2].line!==l,l0));
 // Hold encoder 5, release, press 3: M3 becomes 3 Register and waits for pickup.
 const e2=await id('encoder',null,4),p2=await middle(e2);await page.mouse.move(p2.x,p2.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();
 ok('holding an encoder starts Assign',await ev(()=>learn==='2.register'));
 await click(await id('encoder',null,2));ok('M3 takes the setting',await ev(()=>slots.macro[2]==='2.register'));
 await ev(()=>{shafts[2]=0;put('2.register',2);rebuild();paint()});
 const m3=await id('macro',null,2);await drag(m3,30);ok('M3 waits below the value',await ev(()=>state.v[2].register===2&&pickup(2)===1));
 await drag(m3,150);ok('M3 picks up and passes',await ev(()=>state.v[2].register===3));

 const form=await id('key','page',2);await click(form);ok('a page brings its picture',await ev(()=>VIEWS[view]==='Form'));
 for(let i=0;i<3;i++){if(shots)await page.screenshot({path:path.join(shots,'view'+i+'.png')});await click(form)}
 ok('controls: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
async function shiftPart(browser){
 const {page,errors,ev,ok,id,middle,drag,click}=await open(browser);
 const key=await id('key','shift'),s=await middle(key),e4=await id('encoder',null,3),row=()=>ev(()=>pageKeys().join()),strip=()=>page.locator('#screen').textContent();
 await click(await id('key','page',5));const first=await row(),tune=await ev(()=>JSON.stringify(song.lanes.map(l=>[l.onsets,[...l.midi]])));
 await click(key);ok('a tap locks SHIFT',await row()==='1.transform,1.landings,1.lead,1.doubles,1.evolve'&&(await strip()).includes('2 LANDINGS')&&await ev(()=>controls.find(c=>c.act==='shift').el.getAttribute('aria-pressed')==='true'));
 ok('and changes nothing by itself',await ev(()=>JSON.stringify(song.lanes.map(l=>[l.onsets,[...l.midi]])))===tune);
 await click(await id('key','page',3));await ev(()=>{state.v[1].rhythm=0;rebuild();paint()});await drag(e4,60);ok('the encoders turn the second row',await ev(()=>get('1.clump')>10&&state.v[1].figure===0));
 ok('it stays when the page changes',await row()==='1.shift,1.loose,1.anticipate,1.clump,1.kick');await click(await id('key','page',5));
 await click(key);ok('a second tap lets go',await row()===first);await click(await id('key','page',3));const rhythm=await row();
 ok('a dot and the glowing key show what is turned behind it',await ev(()=>behind().join()==='false,false,false,true,false'&&lamp(controls.find(c=>c.act==='shift'))[0]==='dim'));
 await page.mouse.move(s.x,s.y);await page.mouse.down();const during=await row();await page.waitForTimeout(450);await page.mouse.up();ok('held, it lasts as long as the hold',during!==rhythm&&await row()===rhythm);
 // Two pointers: SHIFT under one, encoder 4 under the other. The turn outlives the press.
 await ev(()=>{put('1.clump',0);rebuild();paint()});const p=await middle(e4);
 const point=(type,n,at)=>ev(([type,n,at])=>{const el=type==='pointerdown'?document.elementFromPoint(at.x,at.y):$('.rack');el.dispatchEvent(new PointerEvent(type,{pointerId:n,pointerType:'touch',clientX:at.x,clientY:at.y,bubbles:true,cancelable:true}))},[type,n,at]);
 await ev(()=>{$('.rack').setPointerCapture=()=>{}});
 await point('pointerdown',21,s);await point('pointerdown',22,p);await point('pointermove',22,{x:p.x,y:p.y-30});const mid=await ev(()=>get('1.clump'));await point('pointerup',21,s);
 await point('pointermove',22,{x:p.x,y:p.y-60});await point('pointerup',22,p);
 ok('a quick hold and turn goes back to the first row',await row()===rhythm);ok('a turn ends on the setting it began with',mid>5&&await ev(m=>get('1.clump')>m&&state.v[1].figure===0,mid));
 await page.mouse.move(s.x,s.y);await page.mouse.down();await ev(()=>dispatchEvent(new Event('blur')));ok('leaving the window lets go',await row()===rhythm);await page.mouse.up();ok('and the late release does nothing',await row()===rhythm);
 // A second row setting on M1, and finer turns on Play.
 await click(key);const e5=await id('encoder',null,4),q=await middle(e5);await page.mouse.move(q.x,q.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();await click(await id('encoder',null,0));
 ok('Assign takes a setting of the second row',await ev(()=>slots.macro[0]==='1.kick'));
 await click(key);await click(await id('key','page',0));await ev(()=>{slots.play[0]='1.density';put('1.density',20);paint()});const e1=await id('encoder',null,0);await drag(e1,60);const coarse=await ev(()=>get('1.density')-20);
 await click(key);await ev(()=>{put('1.density',20);paint()});await drag(e1,60);const fine=await ev(()=>get('1.density')-20);ok('on Play it makes the encoders finer',fine>3&&coarse>2*fine);
 await page.click('[data-try=hands]');ok('two voices share a tune',await ev(()=>shifted&&song.lanes[2].onsets.length>8&&song.lanes[2].onsets.every(t=>!song.lanes[1].on[t])));
 let still=[];for(const pg of [1,2,3,4,5,6]){await click(await id('key','page',pg));for(let i=0;i<5;i++){const [k,was,top]=await ev(i=>{const k=pageKeys()[i];return [k,get(k),defs[k][2]]},i);await drag(await id('encoder',null,i),was===top?-60:60);if(await ev(k=>get(k),k)===was)still.push(k)}}
 assert.deepStrictEqual(still,[]);ok('all 30 settings of the second row turn',true);
 ok('SHIFT: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
// Every engine brings its own settings to the encoders beside it, and a figure can be drawn by hand.
async function enginesPart(browser){
 const {page,errors,ev,ok,id,middle,drag,click}=await open(browser);
 const enc=[];for(let i=0;i<5;i++)enc.push(await id('encoder',null,i));
 const row=()=>ev(()=>pageKeys().join()),tune=()=>ev(()=>JSON.stringify(song.lanes[1].onsets.map(t=>[t,song.lanes[1].midi[t],song.lanes[1].vel[t]])));
 await ev(()=>{for(const q of state.v)Object.assign(q,{ending:0});Object.assign(state.v[1],{density:55,contrast:0,loose:0})});
 let still=[],n=0;
 for(const [pg,kind,count] of [[3,'rhythm',7],[4,'line',6]]){
  await click(await id('key','page',pg));await ev(k=>{put('1.'+k,0);rebuild();paint()},kind);
  for(let e=0;e<count;e++){
   if(e)await ev(([k,e])=>{put('1.'+k,e);rebuild();paint()},[kind,e]);
   const own=await ev(([k,e])=>OWN[k][e],[kind,e]),keys=(await row()).split(',');assert.deepStrictEqual(keys.slice(1,4),[0,1,2].map(i=>own[i]?'1.'+own[i]:'-'));
   for(let i=1;i<4;i++){
    const k=keys[i],was=await ev(k=>[get(k),defs[k][2]],k),before=await tune();await drag(enc[i],was[0]===was[1]?-60:60);
    if(k==='-'){assert.equal(await tune(),before);continue}
    n++;if(await ev(k=>get(k),k)===was[0])still.push(k);
   }
  }
 }
 assert.deepStrictEqual(still,[]);ok('all '+n+' settings of the thirteen engines turn',n===34);
 // Each over its whole range, from where it has something to do. Place only moves the cursor.
 const mute=await ev(()=>{const out=[],needs={where:{beat:1,other:6},move:{motif:3,plan:2},weight:{place:7}},plain=JSON.stringify(state.v[1]),now=()=>{rebuild();const l=song.lanes[1];return JSON.stringify(l.onsets.map(t=>[t,l.midi[t],l.alter[t],l.vel[t]]))};
  for(const kind of ['rhythm','line'])OWN[kind].forEach((names,e)=>names.forEach(name=>{const k='1.'+name,d=defs[k];if(name==='place')return;state.v[1]={...JSON.parse(plain),...base,density:55,loose:0,contrast:0,span:60,pull:0,ending:0,rhythm:0,line:0,[kind]:e,...needs[name]};const heard=new Set();for(let x=d[1];x<=d[2];x+=Math.max(1,(d[2]-d[1])/20)){put(k,x);heard.add(now())}if(heard.size<2)out.push(name+' '+heard.size)}));
  state.v[1]=JSON.parse(plain);rebuild();paint();return out});
 assert.deepStrictEqual(mute,[]);ok('and each of them changes the tune',true);
 // Draw a figure: a place, a weight, and a press to shut or open the step.
 await ev(()=>{choose(0);edit=1;Object.assign(state.v[1],{rhythm:0,figure:8,density:100,loose:0,ending:0,steps:16});rebuild();paint()});await click(await id('key','page',3));
 const played=()=>ev(()=>song.lanes[1].onsets.filter(t=>t<16).join());ok('Clave plays its five steps',await played()==='0,3,6,10,12');
 await ev(()=>{put('1.place',3);rebuild();paint()});await drag(enc[3],60);ok('turning Weight opens a step and makes the figure your own',await played()==='0,2,3,6,10,12'&&await ev(()=>state.v[1].figure===DRAWN&&/Own/.test($('#screen').textContent)));
 await click(enc[3]);ok('a press shuts it',await played()==='0,3,6,10,12');await click(enc[3]);ok('and another opens it',await played()==='0,2,3,6,10,12');
 ok('the figure you drew it from is as it was',await ev(()=>FIGURES[8][1].join()==='15,0,0,13,0,0,12,0,0,0,14,0,12,0,0,0'&&PRESETS.every(p=>p.v.every(q=>q.drawn.join()===FIGURES[2][1].join()))));
 await ev(()=>{put('1.rhythm',6);rebuild();paint()});const p=await middle(enc[2]);await page.mouse.move(p.x,p.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();ok('an empty place cannot be assigned',await ev(()=>learn===null));
 // On Play a setting brings its engine with it.
 await click(await id('key','page',0));ok('a setting of another engine waits in grey',await ev(()=>pageKeys()[2]==='1.figure'&&idle('1.figure')));await drag(enc[2],40);ok('turning it switches to that engine',await ev(()=>state.v[1].rhythm===0&&!idle('1.figure')));
 await page.click('[data-try=figure]');ok('Change the figure opens on Rhythm',await ev(()=>PAGES[page].name==='Rhythm'&&get('1.figure')===8));
 await page.click('[data-try=motif]');ok('Choose a motif opens on Pitch',await ev(()=>PAGES[page].name==='Pitch'&&song.lanes[1].onsets.slice(0,4).map(t=>song.lanes[1].degree[t]).join()==='0,1,2,3'));
 ok('engines: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
async function transportPart(browser){
 const {page,errors,ev,ok,id,middle,click}=await open(browser);
 await ev(()=>choose(0));await page.click('#play');await page.waitForTimeout(1200);
 ok('the clock runs',await ev(()=>running&&shown>4));
 const seed=await ev(()=>state.seeds[1]),fresh=await id('key','new',1);await click(fresh);
 const wait=await ev(s=>queued[1]!==null&&state.seeds[1]===s,seed);await page.waitForTimeout(2300);
 ok('NEW waits for the bar, then lands',wait&&await ev(s=>queued[1]===null&&state.seeds[1]!==s,seed));
 const pn=await middle(fresh);await page.mouse.move(pn.x,pn.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();await page.waitForTimeout(2300);
 ok('holding NEW restores the tune before',await ev(s=>state.seeds[1]===s,seed));
 const sec=await id('key','section',1);await click(sec);await page.waitForTimeout(6200);
 ok('a section key stays on its section',await ev(()=>state.only===1&&song.parts.length===1&&song.parts[0].name==='B'));
 if(shots)await page.screenshot({path:path.join(shots,'playing.png')});
 await click(sec);await page.waitForTimeout(2300);ok('the same key returns to the form',await ev(()=>state.only===null&&song.parts.length===4));
 await page.click('#play');
 ok('transport: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
async function effectsPart(browser){
 const {page,errors,ev,ok,id,middle,drag,click}=await open(browser);
 const on=k=>ev(k=>[0,1,2].map(v=>+rack.on(X[k],v)).join(''),k),pad=k=>ev(k=>controls.find(c=>c.act==='fx'&&c.i===X[k]).n,k);
 const until=(f,a)=>page.waitForFunction(f,a,{timeout:5000,polling:20}),screen=()=>page.locator('#screen').innerHTML();
 await ev(()=>choose(0));const plain=await screen();await click(await pad('hinge'));
 ok('with the clock stopped, a tapped pad shows its notes',await on('hinge')==='111'&&await screen()!==plain);
 await click(await pad('hinge'));ok('a second tap brings the tune back',await screen()===plain);
 await page.click('#play');await page.waitForTimeout(400);
 const p=await middle(await pad('gather'));await page.mouse.move(p.x,p.y);await page.mouse.down();
 await until(()=>rack.on(X.gather,0));await page.waitForTimeout(500);ok('a pad works for as long as it is held',await on('gather')==='111');
 ok('the screen names the effect',(await page.locator('#screen').textContent()).includes('GATHER'));
 await page.mouse.up();await until(()=>!rack.any());ok('and lets go',true);
 await click(await id('key','aim',0));await click(await pad('reach'));await until(()=>rack.on(X.reach,1));await page.waitForTimeout(700);
 ok('a tap stays, on the voices aimed at',await on('reach')==='011');
 if(shots)await page.screenshot({path:path.join(shots,'held.png')});
 await click(await id('key','clear'));await until(()=>!rack.any());ok('Clear turns every pad off',true);await click(await id('key','aim',0));
 await page.keyboard.down('KeyR');await until(()=>rack.on(X.borrow,1));await page.waitForTimeout(350);await page.keyboard.up('KeyR');await until(()=>!rack.any());ok('the computer keyboard plays the pads',true);
 const sw=await id('switch'),q=await middle(sw);
 for(const [dx,want] of [[14,2],[-14,0]]){await page.mouse.click(q.x+dx,q.y);ok('the switch reads '+['Step','','Bar'][want],await ev(w=>fx.grid===w,want))}
 const amount=await id('pot','f.reach'),m0=await middle(amount);await drag(amount,-90);ok('an effect knob turns through the centre',await ev(()=>fx.reach<0));
 await page.mouse.dblclick(m0.x,m0.y);ok('a double click centres it',await ev(()=>fx.reach===0));
 const dice=await id('key','dice');await click(dice);ok('Dice throws',await ev(()=>rack.dice.length===2));
 const d=await middle(dice);await page.mouse.move(d.x,d.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();ok('holding Dice takes the throw back',await ev(()=>rack.dice.length===1));
 await click(await pad('slip'));await until(()=>rack.on(X.slip,1));await page.waitForTimeout(300);const keep=await id('key','keep');await click(keep);
 ok('Keep stores the moves of this section',await ev(()=>Object.values(rack.kept)[0]?.some(m=>m&&m.some(Boolean))));
 const m=await middle(keep);await page.mouse.move(m.x,m.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();ok('holding Keep forgets them',await ev(()=>Object.keys(rack.kept).length===0));
 for(const t of ['tour','set']){await page.click(`[data-try=${t}]`);await until(()=>rack.any());ok('the '+t+' button plays by itself',await ev(()=>running&&demo!==null))}
 await page.click('#play');ok('Stop ends it',await ev(()=>!running&&!rack.any()&&demo===null));
 ok('effects: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
async function fillsPart(browser){
 const {page,errors,ev,ok,id,middle,drag,click}=await open(browser);
 const pad=k=>ev(k=>controls.find(c=>c.act==='cell'&&CELLS[c.i][0]===k).n,k),until=(f,a)=>page.waitForFunction(f,a,{timeout:5000,polling:15}),screen=()=>page.locator('#screen').innerHTML();
 const now=()=>ev(()=>boom.now&&CELLS[boom.now.cell][0]);
 await ev(()=>choose(0));const plain=await screen(),stop=await pad('Stop');await click(stop);
 ok('with the clock stopped, a tapped pad shows its fill',await screen()!==plain&&await now()==='Stop');
 await click(stop);ok('a second tap takes it back',await screen()===plain);
 await click(stop);await page.click('#play');await until(()=>count&&boom.now);ok('a pad tapped before Play is the first bar',await ev(()=>boom.now.cell===9&&count<=17));
 await until(()=>!boom.now);ok('a tap ends with its bar',await ev(()=>!boom.hand()));
 const p=await middle(await pad('Eighths'));await page.mouse.move(p.x,p.y);await page.mouse.down();await until(()=>boom.now);await page.waitForTimeout(2200);
 ok('a held pad goes on over the bar line',await now()==='Eighths');ok('the screen names the fill',(await page.locator('#screen').textContent()).includes('EIGHTHS'));
 await page.mouse.up();await until(()=>!boom.now);ok('and lets go',true);
 await page.keyboard.down('KeyT');await until(()=>boom.hand()?.cell===0);await page.waitForTimeout(350);await page.keyboard.up('KeyT');await until(()=>!boom.hand());ok('the computer keyboard plays the pads',true);
 for(const code of ['KeyB','Comma']){await page.keyboard.press(code);await until(c=>boom.hand()?.cell===c,code==='KeyB'?8:11);await until(()=>!boom.hand())}ok('down to the last row',true);
 const sw=await id('switch','b.pads'),q=await middle(sw);await page.mouse.click(q.x,q.y);ok('the middle of the toggle is Fill',await ev(()=>blow.pads===1));
 await click(await pad('Roll 4'));await click(await pad('Drop'));ok('then the pads choose what the dice may pick',await ev(()=>boom.pools[0].join()==='4,8'&&!boom.hand()));
 await page.mouse.click(q.x+14,q.y);await click(await pad('Silent'));ok('and Break has its own choice',await ev(()=>blow.pads===2&&boom.pools[1].join()==='11'&&boom.pools[0].length===2));
 await page.mouse.click(q.x-14,q.y);
 await ev(()=>{put('b.every',1);put('b.chance',100);paint()});await until(()=>boom.now);ok('the dice play the chosen fills',['Roll 4','Drop'].includes(await now()));
 const lane=await id('key','lane',1);await click(lane);ok('a voice joins the fills',await ev(()=>hits.join()==='false,true,false,true'));
 const dice=await id('key','throw');await click(dice);ok('Dice throws',await ev(()=>boom.dice.length===2));
 const d=await middle(dice);await page.mouse.move(d.x,d.y);await page.mouse.down();await page.waitForTimeout(650);await page.mouse.up();ok('holding Dice takes the throw back',await ev(()=>boom.dice.length===1));
 const step=await id('pot','b.step'),s0=await middle(step);await drag(step,60);ok('a knob turns',await ev(()=>blow.step>0));await page.mouse.dblclick(s0.x,s0.y);ok('a double click centres it',await ev(()=>blow.step===0));
 const land=await middle(await id('switch','b.land'));await page.mouse.click(land.x+8,land.y);ok('the kick follows the chords',await ev(()=>blow.land===1));
 await page.click('[data-try=fills]');await until(()=>boom.now);ok('the fills button plays by itself',await ev(()=>running&&demo!==null&&state.name==='Tuned kick'));
 if(shots)await page.screenshot({path:path.join(shots,'fill.png')});
 await page.click('#play');ok('Stop ends it and gives the knobs back',await ev(()=>!running&&!boom.now&&demo===null&&blow.every===3&&blow.break===70));
 await page.click('[data-try=phrases]');ok('the dice show the fills to come',await ev(()=>boom.plan(song,3,blow)!==null&&!running));
 ok('fills: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
async function filesPart(browser){
 const {page,errors,ev,ok}=await open(browser);
 const midi=await ev(()=>PRESETS.map((_,i)=>{choose(i);return [...midiFile()]}));
 for(const m of midi){const b=Buffer.from(m);let at=14,tracks=0,on=0,off=0;while(at<b.length){assert.equal(b.toString('latin1',at,at+4),'MTrk');const end=at+8+b.readUInt32BE(at+4);let p=at+8;while(p<end){while(b[p++]&128);if(b[p]===255)p+=3+b[p+2];else{if((b[p]&240)===144)on++;else off++;p+=3}}assert.equal(p,end);at=end;tracks++}assert.equal(tracks,b.readUInt16BE(10));assert(on>0&&on===off)}
 ok('every patch saves as MIDI and every note ends',midi.length===8);
 const audio=await ev(async()=>{const all=[],jobs=[...PRESETS.map((p,i)=>[p.name,i]),['Every effect',0,DEMOS.tour],['A short set',0,DEMOS.set],['Every fill',6,DEMOS.fills],['Tuned kick, 16 bars',6,null,16]];for(const [name,i,demo,bars] of jobs){const b=await renderAudio(i,bars||8,demo),l=b.getChannelData(0),r=b.getChannelData(1);let peak=0,sum=0;for(let k=0;k<l.length;k++){peak=Math.max(peak,Math.abs(l[k]),Math.abs(r[k]));sum+=(l[k]**2+r[k]**2)/2}
   const pcm=new Int16Array(l.length*2);for(let k=0;k<l.length;k++){pcm[2*k]=Math.max(-1,Math.min(1,l[k]*.8))*32767;pcm[2*k+1]=Math.max(-1,Math.min(1,r[k]*.8))*32767}
   const u=new Uint8Array(pcm.buffer);let s='';for(let k=0;k<u.length;k+=32768)s+=String.fromCharCode(...u.subarray(k,k+32768));all.push({name,file:i===6?'fills':i===7?'':demo?'effects':'six-patches',peak:peak*.8,rms:Math.sqrt(sum/l.length)*.8,sec:b.duration,data:btoa(s)})}return all});
 let t=0;for(const a of audio){console.log('     '+t.toFixed(1)+' s  '+a.name+'  peak '+a.peak.toFixed(2)+'  rms '+a.rms.toFixed(3));t+=a.sec}
 ok('every patch makes sound without clipping',audio.every(a=>a.rms>.02&&a.peak<.99));
 if(write){
  for(const [folder,file] of [[home,'six-patches'],[second,'effects'],[third,'fills']]){
   const pcm=Buffer.concat(audio.filter(a=>a.file===file&&a.name!=='Tuned kick').map(a=>Buffer.from(a.data,'base64'))),h=Buffer.alloc(44);h.write('RIFF',0);h.writeUInt32LE(36+pcm.length,4);h.write('WAVEfmt ',8);h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(2,22);h.writeUInt32LE(44100,24);h.writeUInt32LE(176400,28);h.writeUInt16LE(4,32);h.writeUInt16LE(16,34);h.write('data',36);h.writeUInt32LE(pcm.length,40);
   const wav=path.join(require('os').tmpdir(),'detonneur-'+file+'.wav');fs.writeFileSync(wav,Buffer.concat([h,pcm]));
   require('child_process').execFileSync('afconvert',['-f','m4af','-d','aac','-b','160000',wav,path.join(folder,file+'.m4a')]);fs.unlinkSync(wav); // macOS
  }
 }
 for(const t of ['figure','motif','density','pull','duet','canon','hands']){await page.click(`[data-try=${t}]`);if(shots)await page.screenshot({path:path.join(shots,'try-'+t+'.png')})}
 await page.setViewportSize({width:800,height:800});if(shots)await page.screenshot({path:path.join(shots,'narrow.png')});
 ok('files: no page errors'+(errors.length?' '+errors.join(' | '):''),errors.length===0);
}
// The three fronts at three times their size on screen, then the two rows they fill: Tapage and a 2 HP blank with the
// first two, BAMBAM with Dynamiteur.
async function pictures(browser){
 const page=await browser.newPage({viewport:{width:1500,height:900},deviceScaleFactor:3});await page.goto(PAGE);
 await page.evaluate(()=>{choose(0);edit=1;view=0;page=1;shown=22;running=false;paint();describe(controls[1])});
 for(const [face,folder] of [['#device',home],['#device2',second],['#device3',third]])await page.locator(face+' svg.face').screenshot({path:path.join(folder,'panel.png')});
 await page.click('[data-try=figure]');await page.evaluate(()=>{put('1.place',7);paint()});await page.locator('#screen').screenshot({path:path.join(home,'figure.png')});
 const row=await browser.newPage({viewport:{width:2900,height:940}}),panels=path.join(root,'rack/panels');
  const src=f=>'data:image/'+path.extname(f).slice(1)+';base64,'+fs.readFileSync(f).toString('base64');
 for(const [folder,faces] of [[home,[path.join(panels,'tapage.webp'),path.join(home,'panel.png'),path.join(second,'panel.png'),path.join(panels,'big-kick-2hp.webp')]],[third,[path.join(third,'panel.png'),path.join(panels,'bambam.webp')]]]){
 await row.setContent('<div style="display:inline-flex;gap:3px;padding:16px 3px;background:#2b2d31">'+faces.map(f=>'<img height="900" src="'+src(f)+'">').join('')+'</div>',{waitUntil:'load'});
 await row.locator('div').screenshot({path:path.join(folder,'rack.png')})}
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--autoplay-policy=no-user-gesture-required','--disable-audio-output']});
 await Promise.all([controlsPart(browser),shiftPart(browser),enginesPart(browser),transportPart(browser),effectsPart(browser),fillsPart(browser),filesPart(browser)]);
 if(write)await pictures(browser);
 await browser.close();
})().catch(e=>{console.error('FAIL '+e.message);process.exit(1)});
