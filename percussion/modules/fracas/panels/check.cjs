// Offline browser checks and inputs for fit.py. Run with Chrome and playwright-core.
const { chromium }=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
const browser=await chromium.launch({channel:'chrome'});
const root=path.resolve(__dirname,'../../../..');
const output=path.join(root,'tmp/pdfs/fracas');
fs.mkdirSync(output,{recursive:true});
try{
 const page=await browser.newPage({offline:true,viewport:{width:1540,height:1090}});
 const errors=[];
 page.on('pageerror',err=>errors.push(err.message));
 await page.goto(pathToFileURL(path.join(root,'percussion/prototypes/fracas-widths.html')).href);
 const measures=await page.evaluate(()=>models.map(m=>({hp:m.hp,title:m.title,w:m.w,copy:m.copy,test:m.test,
   caps:closest(m,'knob','knob'),plugs:closest(m,'jack','jack'),lever:closest(m,'lever','knob'),keys:closest(m,'key','jack'),
   parts:m.parts})));
 for(const m of measures){
   const parts=m.parts;
   assert(parts.filter(p=>p.type==='knob'&&p.id<12).every(p=>p.d===11));
   for(const [type,count] of Object.entries({knob:20,key:6,lever:3,jack:10})){
     assert.deepEqual(parts.filter(p=>p.type===type).map(p=>p.id).sort((a,b)=>a-b),Array.from({length:count},(_,i)=>i));
   }
   for (const a of parts) {
     assert(a.x>=a.d/2&&a.x+a.d/2<=m.w&&a.y>=a.d/2&&a.y+a.d/2<=128.5);
     for(const b of parts)if(a!==b)assert(Math.hypot(a.x-b.x,a.y-b.y)>(a.d+b.d)/2);
     for(const x of [7.5,7.5+(m.hp-3)*5.08])for(const y of [3,125.5])assert(Math.hypot(a.x-x,a.y-y)>3+a.d/2);
   }
   // Provisional 2D fit in a centred 110 mm window. Use the rectangular extents of
   // hardware/Panel.pretty/{Alpha_T18_single,PJ301M12,DW9} plus 9 mm square key bodies.
   // Pot pins face down except on sends. Both audio and CV rows turn sideways on the
   // smaller plates. Keep all five lower jacks facing right, including C In.
   const bounds=parts.map(p=>{
     const [l,t,r,b]=p.type==='knob'?(p.id>=14?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65]):
        p.type==='jack'?(m.hp>=24?[4.75,7.8,4.75,6.25]:(p.y>110||p.x<m.w/2)?[6.25,4.75,7.8,4.75]:[7.8,4.75,6.25,4.75]):
        p.type==='lever'?(p.style==='across'?[4.35,2.8,4.35,2.8]:[2.8,4.35,2.8,4.35]):[4.5,4.5,4.5,4.5];
     return {name:p.type+p.id,l:p.x-l,t:p.y-t,r:p.x+r,b:p.y+b}
   });
   for(const a of bounds) {
     if(a.l<=0||a.t<9.25||a.r>=m.w||a.b>119.25)assert.fail('outside '+a.name);
     for (const b of bounds)if(a.name<b.name&&a.l<b.r&&a.r>b.l&&a.t<b.b&&a.b>b.t)assert.fail('overlap '+m.hp+' '+a.name+' '+b.name);
   }
   console.log(m.hp,'HP',m.w,'mm. Caps, plugs, switches to knobs, keys to plugs',m.caps,m.plugs,m.lever,m.keys);
 }
 await page.click('#sends');
 const paired=await page.evaluate(()=>models.filter(m=>m.byLayer).map(m=>({hp:m.hp,parts:m.parts})));
 assert.deepEqual(paired.map(m=>m.hp),[22,18]);
 for(const m of paired){
   const original=measures.find(t=>t.hp===m.hp);
   // The six physical positions stay fixed and the two banks interleave.
   for(const type of ['key','knob']){
     const offset=type==='key'?0:14;
     const order=parts=>parts.filter(p=>p.type===type&&p.id>=offset).sort((a,b)=>a.x-b.x);
     const positions=parts=>order(parts).map(({x,y,d})=>[x,y,d]);
     assert.deepEqual(positions(m.parts),positions(original.parts));
     assert.deepEqual(order(m.parts).map(p=>p.id-offset),[0,3,1,4,2,5]);
   }
 }
 await page.click('#sends');
 fs.writeFileSync(output+'/measurements.json',JSON.stringify(measures));
 assert.equal(await page.locator('article:visible').count(),3);
 await page.click('#reference');
 assert.equal(await page.locator('article:visible').count(),4);
 await page.locator('#plugs').click();
 assert.equal(await page.locator('svg .jack circle[r="5"]').count(),40);
 await page.locator('#hp18').scrollIntoViewIfNeeded();
 const k=page.locator('#hp18 .knob[data-id="1"]');
 const edge=await k.boundingBox();
 await page.mouse.move(edge.x+edge.width/2,edge.y+edge.height/2);
 await page.mouse.down();await page.mouse.move(edge.x+edge.width/2,edge.y+edge.height/2-29);await page.mouse.up();
 assert.deepEqual(await page.locator('.knob[data-id="1"]').evaluateAll(list=>list.map(x=>x.getAttribute('aria-valuenow'))),['80','80','80','80']);
 const angles=()=>page.locator('.needle').evaluateAll(lst=>lst.map(x=>x.getAttribute('transform')));
 const before=await angles();
 const tap=async(id)=>page.locator('#hp18 .lever[data-id="'+id+'"] circle.focusRing').click();
 const seen=new Set();
 for(let i=0;i<2;i++){
  await tap(0);
  for(let j=0;j<2;j++){
    await tap(1);
    for(let n=0;n<3;n++){
      await tap(2);
      const opts=await page.locator('#hp18 .lever').evaluateAll(lst=>lst.map(x=>x.getAttribute('aria-label')));
      seen.add(opts.join(','));
      assert.deepEqual(await angles(),before);
      const collisions=await page.evaluate(()=>[...document.querySelectorAll('svg')].flatMap(svg=>{
        const words=[...svg.querySelectorAll('text')],out=[];
        for (const a of words)for(const b of words)if(a!==b){
          const x=a.getBoundingClientRect(),y=b.getBoundingClientRect();
          if(Math.min(x.right,y.right)>Math.max(x.left,y.left)+.5&&Math.min(x.bottom,y.bottom)>Math.max(x.top,y.top)+.5)out.push([svg.parentElement.id,a.textContent,b.textContent]);
        }
        return out;
      }));
      assert.deepEqual(collisions,[]);
    }
  }
 }
 assert.equal(seen.size,12);
 await page.locator('#hp22 .key[data-id="2"]').click();
 assert.equal(await page.locator('.key[data-id="2"][aria-pressed=true]').count(),4);
 await k.press('ArrowDown');
 assert.equal(await k.getAttribute('aria-valuenow'),'75');
 await page.click('#reference');
 assert.equal(await page.locator('article:visible').count(),3);
 await page.click('#plugs');
 await page.setViewportSize({width:390,height:844});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 for (const hp of [22,18,24]){
   await page.click('[data-hp="'+hp+'"]');
   const bounds=await page.locator('#hp'+hp).boundingBox();
   assert(bounds.x>=0&&bounds.x+bounds.width<=390);
 }
 await page.reload();
 await page.emulateMedia({media:'print'});
 const prints=await page.locator('article:visible svg').evaluateAll(nodes=>nodes.map(el=>el.getBoundingClientRect().height));
 assert.equal(prints.length,3);
 for(const height of prints)assert(Math.abs(height*25.4/96-128.5)<.01);
 await page.emulateMedia({media:'screen'});
 await page.setViewportSize({width:1660,height:1100});
 await page.addStyleTag({content:'header,.legend,footer,.print{display:none!important} #panels{padding:9px 0 15px;border:none} body,main{background:#141e1e} main{padding:22px;width:100%;} h2{font-size:23px} h2 small,.measures{font-size:14px}.copy,.info{font-size:16px}'});
 await page.locator('main').screenshot({path:output+'/widths.png'});
 await page.evaluate(()=>document.querySelector('#hp28').hidden=false);
 await page.addStyleTag({content:'main,#panels{width:auto;display:block;padding:0;overflow:visible} article{width:calc(var(--mm) * 14px)}.face{border-radius:0;box-shadow:none}h2,.info,.copy,.measures{display:none}'});
 await page.setViewportSize({width:2100,height:2000});
 for(const m of measures)await page.locator('#hp'+m.hp+' svg').screenshot({path:output+'/'+m.hp+'.png'});
 await page.evaluate(()=>document.querySelector('#sends').click());
 for(const m of paired)await page.locator('#hp'+m.hp+' svg').screenshot({path:output+'/'+m.hp+'-pairs.png'});
 assert.deepEqual(errors,[]);
 console.log('Offline Chrome OK on all four layouts, twelve switch combinations, plug simulation, mouse, keys, mobile and print.');
}finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
