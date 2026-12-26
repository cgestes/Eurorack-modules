const {chromium}=require("playwright-core"), assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1250,height:800}});
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  page.setDefaultTimeout(5000);
  await page.goto(pathToFileURL(process.cwd()+"/review/Rastouille-capture.html").href);
  const counters=()=>page.locator("#counts").innerText();
  assert.deepEqual(errors,[]);
  assert.match(await counters(),/3 \/ 0 \/ 0 \/ 0/);
  await page.screenshot({path:"review/capture.png",fullPage:true});
  for(let i=0;i<8;i++){
   await page.selectOption("#jack",{index:i});
   await page.click("#send");
   for(let j=0;j<5;j++)for(let r=0;r<3;r++) {
    await page.selectOption("#volts",{index:j});
    await page.selectOption("#ohm",{index:r});
    assert.match(await counters(),/^Rises +3 /);
   }
  }
  await page.click("#reset");
  await page.selectOption("#ch3",{index:5});
  assert.match(await counters(),/3 \/ 0 \/ 0 \/ 3/);
  await page.fill("#cursor","295");
  assert.match(await counters(),/1 \/ 0 \/ 0 \/ 1/);
  await page.fill("#cursor","699");
  await page.fill("#phase","124");
  assert.match(await counters(),/3 \/ 0 \/ 0 \/ 3/);
  await page.selectOption("#ch3",{index:0});
  await page.selectOption("#jack",{index:6});
  assert.match(await counters(),/0 \/ 3 \/ 0 \/ 3/);
  await page.setViewportSize({width:360,height:840});
  assert.equal(await page.evaluate(()=>document.body.scrollWidth),360);
  assert.deepEqual(errors,[]);
  console.log("PASS offline Chrome, 8 jacks x 5 voltage pairs x 3 source impedances, LCD counters, cursor, phase, auto and manual routes, reset and mobile width");
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
