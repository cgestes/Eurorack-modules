const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 try {
 const page=await browser.newPage({viewport:{width:1250,height:1010}}); const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.setDefaultTimeout(5000);
 await page.goto('file://'+process.cwd()+'/review/Rastouille-routing.html');
 await page.waitForSelector('svg');
 assert.equal(await page.locator('svg').count(),3);
 await page.screenshot({path:process.cwd()+'/review/routing.png',fullPage:true});
 const click=async txt=>page.getByRole('button',{name:txt,exact:true}).click();
 await page.locator('#find').fill('v15');
 assert.match(await page.locator('#info').innerText(),/V15/);
 await page.locator('#find').fill('TRIG1');
 assert.match(await page.locator('#info').innerText(),/J102.1/);
 await page.locator('#find').fill('XD5');
 for (let ref of ['J6.7','U105.9','J201.7']) assert.ok((await page.locator('#info').innerText()).includes(ref));
 for(const [net,pads] of Object.entries({
   GATE6:['U18.14','U22.3','U24.5'], PAR6:['U22.5','U23.5'],
   CAP_DATA:['U23.9','A1.10'], POT_S0:['U108.5','U101.11','U102.11']
 })) {
   await page.locator('#find').fill(net);
   const info=await page.locator('#info').innerText();
   for(const pad of pads)assert.ok(info.includes(pad),info);
 }
 await click('X');
 assert.equal(await page.locator('svg').getAttribute('viewBox'),'0 0 19.42 110');
 await click('Zoom in');await click('Reset');
 await click('Core'); await click('Parts');await click('Rear');
 await page.locator('#find').fill('D12');
 assert.match(await page.locator('#info').innerText(),/PMEG3030EP/);
 await click('Zoom in');
 assert.notEqual(await page.locator('svg').getAttribute('viewBox'),'0 0 80.38 110');
 await click('Reset');
 await click('Panel');await click('In2');
 assert.equal(await page.locator('svg').count(),1);
 await click('Reset');
 await page.setViewportSize({width:390,height:844});
 assert.equal(await page.evaluate(()=>document.body.scrollWidth),390);
 assert.deepEqual(errors,[]);console.log('PASS Chrome desktop, net/ref lookup, board, side and layer selection, zoom, reset and mobile width');
 } finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
