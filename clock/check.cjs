// node check.cjs            timing model and panel geometry
// node check.cjs --page     also drives the page in Chrome (needs Playwright) and writes Cadenceur.png
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const html=fs.readFileSync(path.join(__dirname,'Cadenceur.html'),'utf8'),block=id=>html.split(`id="${id}">`)[1].split('</script>')[0];
const{Clock,MODES}=new Function(block('engine')+';return{Clock,MODES}')();
const near=(a,b,e,m)=>assert(Math.abs(a-b)<=e,`${m}: ${a} vs ${b}`);
const mk=o=>{const c=new Clock();Object.assign(c,o);c.play();return c};
const to=(c,n)=>{while(c.running&&c.n<n)c.tick()};
{const c=mk({bpm:120});to(c,384*4);near(c.t,8,1e-9,'4 bars at 120');}
for(const[q,at]of[['beat',192],['bar',384],['pattern',1536]]){ // staged on beat 2
 const c=mk({bpm:120});to(c,100);c.turn(10);to(c,150);assert.equal(c.bpm,120,'staging alone changes nothing');
 c.launch(q);to(c,at);assert.equal(c.bpm,120);c.tick();assert.equal(c.bpm,130,q)}
{const c=mk({bpm:120,glide:4});to(c,10);c.turn(12);c.launch('bar');to(c,384);const t0=c.t;to(c,384*5);
 near(c.t-t0,60*16/12*Math.log(132/120),1e-5,'glide duration');c.tick();assert.equal(c.bpm,132);assert.equal(c.ramp,null)}
{const c=mk({glide:1});to(c,10);c.turn(5);c.launch('beat');to(c,97);assert.equal(c.ramp.end,768,'glide from beat 2 ends on a bar line')}
{const c=mk({glide:4});to(c,10);c.turn(6);c.launch('beat');to(c,500);const v=c.bpmAt(c.n);c.turn(-20);c.now();c.tick();near(c.ramp.from,v,.001,'a new glide starts from the current tempo')}
{const c=mk({});to(c,500);c.one();c.launch('beat');to(c,576);const e=c.tick();assert.equal(e.n,0);assert(e.fire.includes('RESET')&&e.fire.includes('PATT'))}
{const c=mk({glide:4});to(c,10);c.turn(6);c.launch('beat');to(c,200);c.one();c.now();c.tick();assert.equal(c.ramp.end%384,0,'glide still lands on a bar after ONE')}
{const c=mk({length:2});to(c,300);c.play();c.launch('pattern');let e;while(c.running){e=c.tick()}assert(e.stopped);near(e.t,60/124*8,1e-9,'stop at pattern end');assert.deepEqual(e.fire,[])}
{const c=mk({});to(c,50);c.turn(3);c.launch('bar');c.launch('bar');assert(!c.hasStaged&&!c.armed,'second press cancels')}
{const c=mk({bpm:120,swing:58,outs:MODES.map((_,i)=>i).slice(0,4)});const seen={};for(let i=0;i<384;i++)for(const f of c.tick().fire)(seen[f]??=[]).push(i);
 assert.deepEqual(['1','2','3','4','MIDI','BAR'].map(k=>seen[k].length),[96,32,24,16,96,1]);assert.deepEqual(seen[4].slice(0,3),[0,28,48],'swing')}
{const c=mk({outs:[4,6,8,9]}),seen={};for(let i=0;i<384;i++)for(const f of c.tick().fire)(seen[f]??=[]).push(i);assert.deepEqual([seen[2],seen[3],seen[4]],[[48,144,240,336],[96,288],[0,192]])}
{const c=mk({bpm:120});c.bend=1;to(c,96);near(c.t,.5/1.04,1e-9,'bend');}
{const c=mk({});for(let i=0;i<5;i++)c.tap(i*.48);assert.equal(c.bpm,125)}
console.log('timing: pass');
// Boxes relative to the control centre, in mm. Pot and jacks: courtyards in hardware/Panel.pretty.
// Key and EC11E: the Mini Rastouille check. LCD: Waveshare 1.9inch outline, 51.2 x 27.3.
const G=JSON.parse(block('geometry')),B={},add=(n,[x,y],bs)=>B[n]=bs.map(([l,t,r,b])=>[x+l,y+t,x+r,y+b]);
add('lcd',G.lcd,[[-25.6,-13.65,25.6,13.65]]);add('tempo',G.tempo,[[-9,-7.1,8.5,7.1]]);add('glide',G.glide,[[-8.65,-7.15,5.1,7.15]]);
for(const k in G.keys)add('key '+k,G.keys[k],[[-3.75,-3.75,3.75,3.75]]);
for(const k in G.jacks){const w=k==='MIDI'?5.25:4.75;add('jack '+k,G.jacks[k],[[-w,-4.75,w,6.25],[-1.6,-7.8,1.6,-4.75]])}
let min=[1e9];const N=Object.keys(B),gap=(a,b)=>Math.hypot(Math.max(a[0]-b[2],b[0]-a[2],0),Math.max(a[1]-b[3],b[1]-a[3],0));
N.forEach((a,i)=>{for(const r of B[a])assert(r[0]>=.3&&r[2]<=G.width-.3&&r[1]>=G.pcbTop&&r[3]<=G.pcbTop+G.pcbHeight,a+' outside the 110 mm board');
 for(const b of N.slice(i+1))for(const p of B[a])for(const q of B[b]){const d=gap(p,q);assert(d>0,`${a} overlaps ${b}`);if(d<min[0])min=[d,a,b]}});
console.log(`geometry: pass, closest courtyards ${min[0].toFixed(2)} mm (${min[1]}, ${min[2]})`);
if(process.argv.includes('--page'))(async()=>{
 const{chromium}=require('playwright'),b=await chromium.launch({channel:'chrome'}),p=await b.newPage({viewport:{width:740,height:760},deviceScaleFactor:2}),errs=[];
 p.on('pageerror',e=>errs.push(e.message));await p.goto('file://'+path.join(__dirname,'Cadenceur.html'));
 const ev=f=>p.evaluate(f),bpm=()=>ev(()=>cadenceur.bpm);
 await p.locator('#tempo').hover();await p.mouse.wheel(0,-180); /* halved at 2x density */ await p.waitForFunction(()=>cadenceur.staged.bpm===127,null,{timeout:3000});assert.equal(await bpm(),124);
 await p.locator('#tempo').click();await p.waitForFunction(()=>cadenceur.ramp?.to===127);
 await p.locator('#minus').hover();await p.mouse.down();assert.equal(await ev(()=>cadenceur.bend),-1);await p.mouse.up();assert.equal(await ev(()=>cadenceur.bend),0);
 await p.keyboard.press('m');await p.waitForTimeout(80);await p.locator('#panel').screenshot({path:process.env.SHOTS?process.env.SHOTS+'/menu.png':'/dev/null',type:"png"});await p.keyboard.press('Escape');
 await p.locator('#sound').click();await p.waitForTimeout(400);assert(await ev(()=>cadenceur.running&&cadenceur.n>0));const n=await ev(()=>cadenceur.n);await p.waitForTimeout(400);assert(await ev(()=>cadenceur.n)>n,'clock runs with sound on');await p.locator('#sound').click();
 await p.locator('[data-demo=stop]').click();await p.locator('#play').click();await p.waitForFunction(()=>!cadenceur.running);
 await p.locator('#play').click();await p.waitForFunction(()=>cadenceur.n>384*2+100,null,{timeout:9000});await p.locator('[data-demo=ramp]').click();await p.waitForFunction(()=>cadenceur.n>384*3+110);
 await p.screenshot({path:path.join(__dirname,'Cadenceur.png')});
 await p.setViewportSize({width:380,height:900});assert(await ev(()=>document.documentElement.scrollWidth<=innerWidth),'narrow layout');
 assert.deepEqual(errs,[]);await b.close();console.log('page: pass')
})().catch(e=>{console.error(e);process.exit(1)});
