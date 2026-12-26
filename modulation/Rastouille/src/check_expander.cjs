// Run with the same Playwright installation as check_player.cjs.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const {join}=require('node:path'),{pathToFileURL}=require('node:url');
const out=process.env.PREVIEW_DIR||require('node:fs').mkdtempSync(join(require('node:os').tmpdir(),'rastouille-x-'));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-audio-output','--use-fake-device-for-media-stream']});
 try{
 const p=await browser.newPage({viewport:{width:1250,height:1130}}),errors=[];
 p.on('pageerror',e=>errors.push(String(e)));
 p.setDefaultTimeout(4000);
 const sibling=join(__dirname,'..','..','Rastouille-X');
 const base=require('node:fs').existsSync(join(sibling,'hardware'))?sibling:join(__dirname,'..');
 await p.goto(pathToFileURL(join(base,'Rastouille-X.html')).href);
 const click=s=>p.locator(s).click(),src=()=>p.evaluate(()=>ids.map(i=>read(i,28)));
 const wait=()=>p.waitForTimeout(140),notes=()=>p.evaluate(()=>ids.map(i=>read(i,22)));
 await wait();
 assert.equal(await p.locator('[data-i]').count(),16);
 assert.deepEqual(await src(),[1,1,1,1]);
 assert.deepEqual(await notes(),[3,7,4,9]);
 await p.screenshot({path:out+'/expander.png',fullPage:true});
 await p.locator('#panel').screenshot({path:out+'/front.png'});
 await click('#xjack1');await wait();
 assert.deepEqual(await src(),[1,1,2,2]);
 assert.deepEqual(await notes(),[3,7,7,12]); // an inserted zero is electrically present
 await click('#xt0');await wait();
 assert.deepEqual(await src(),[2,2,2,2]);
 await p.locator('#xv1').evaluate(e=>{e.value=1;e.dispatchEvent(new Event('input'))});await wait();
 assert.deepEqual(await notes(),[6,10,1,6]);
 await p.locator('#xs0').selectOption({label:'CV 5'});await wait();
 assert.deepEqual(await src(),[0,2,2,2]);
 assert.equal((await notes())[0],0);
 await click('#unplug');await wait();
 assert.deepEqual(await src(),[0,0,0,0]);
 await p.locator('#xs0').selectOption({label:'+1 V'});
 const mod=p.locator('[data-i="0"][data-j="3"]');
 for(const [key,n] of [['End',12],['Home',-12]]){
  await mod.press(key);await wait();assert.equal((await notes())[0],n);
 }
 await click('[data-s7="1"]:not([data-x])');await wait();assert.equal((await notes())[0],0);
 assert.equal(await p.locator('[data-i]').count(),12);
 await click('[data-x]');await wait();assert.equal((await notes())[0],-12);
 await click('#restart');await wait();assert.deepEqual(await notes(),[3,7,4,9]);
 for(const width of [1110,1011,930,826,780,390,360]){
   await p.setViewportSize({width,height:900});await wait();
   assert.equal(await p.evaluate(()=>document.body.scrollWidth),width);
   const v=await p.locator('#panel').boundingBox();
   assert.ok(v.x>=0&&v.x+v.width<=width);
 }
 await p.emulateMedia({media:'print'});
 const rect=await p.locator('#panel').boundingBox();
 console.log("CSS print width in mm",rect.width*25.4/96);
 assert.ok(Math.abs(rect.width*25.4/96-101.3)<.03);
 assert.ok(Math.abs(rect.height*25.4/96-128.5)<.03);
 assert.deepEqual(errors,[]);
 console.log('PASS Chrome X, auto routing, grounded CV6, inversion, override, unplug, reset, mobile and print geometry');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
