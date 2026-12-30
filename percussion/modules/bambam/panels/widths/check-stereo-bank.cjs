// Exercise the library in Chrome, or --webkit for touch. --live checks Pages.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const live=process.argv.includes('--live'),mobile=process.argv.includes('--webkit');
const base=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html?v='+Date.now():
  pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
(async()=>{
  const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try{
    const t=await browser.newPage({offline:!live,isMobile:mobile,hasTouch:mobile,viewport:mobile?{width:844,height:390}:{width:1420,height:910}});
    const errors=[];
    t.on('pageerror',e=>errors.push(e.message));
    t.setDefaultTimeout(15000);
    // Inspect the buffers actually reaching Web Audio, including start phase.
    if(!mobile)await t.addInitScript(()=>{
      window.starts=[];
      const start=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(at,offset,...args){
        if(this.loop&&this.buffer.numberOfChannels===2)starts.push({at,offset,buf:this.buffer});
        return start.call(this,at,offset,...args);
      };
    });
    const press=q=>mobile?t.tap(q):t.click(q);
    await t.goto(base+'#bank-stereo');
    await t.waitForSelector('#sounds[open] .s-compare');
    assert.equal(await t.locator('#sounds [data-sound]').count(),20);
    const original=await t.evaluate(()=>p.name);
    await t.goto(base+'#compare-double-piston');
    await t.waitForFunction(()=>$('#sounds .s-info strong').textContent==='Double piston');
    const selected=()=>t.locator('.s-routes [aria-pressed=true]').textContent();
    assert.equal(await selected(),'Link 100%');
    const route=n=>'.s-routes button:nth-child('+n+')';
    if(mobile){
      for(const [width,height] of [[390,844],[320,640],[667,320],[844,390]]){
        await t.setViewportSize({width,height});
        assert(await t.evaluate(()=>{
          const panel=$('#sounds').getBoundingClientRect();
          return [...document.querySelectorAll('#sounds .s-routes button,#sounds .s-actions button')].every(b=>{
            const r=b.getBoundingClientRect();
            return r.width>=48&&r.height>=34&&r.bottom<=panel.bottom&&r.right<=panel.right;
          });
        }),'buttons clipped at '+width);
      }
    }else{
      await press('#s-loop');
      await t.waitForFunction(()=>starts.length===1&&audioCtx.currentTime>starts[0].at);
    }
    await press(route(1));
    assert.equal(await selected(),'Mono FX');
    await press(route(2));
    assert.equal(await selected(),'Link 0%');
    if(!mobile){
      await t.waitForFunction(()=>starts.length===3);
      assert(await t.evaluate(()=>{
        const refs=stereoAuditions(patchAt(168));
        return starts.every(({at,offset,buf},i)=>{
          const w=refs[[2,0,1][i]];
          const turns=(at-offset-starts[0].at)/buf.duration;
          return Math.abs(turns-Math.round(turns))<1e-5&&
            [w.left,w.right].every((ch,n)=>buf.getChannelData(n).every((v,j)=>v===ch[j]));
        });
      }),'matched samples and continuous loop phase');
      await press('#s-loop');
    }
    assert.equal(await t.evaluate(()=>p.name),original);
    await press('#s-load');
    assert.deepEqual(await t.evaluate(()=>[p.name,p.stereoFX,p.sagLink,bank===stereoPage]),['Double piston',true,100,true]);
    await t.goto(base+'#compare-volet');
    await t.waitForFunction(()=>$('#sounds .s-info strong').textContent==='Volet');
    assert.equal(await selected(),'Link 72%');
    await press('#sounds [data-family="Live"]');
    assert.equal(await t.locator('#sounds .s-compare').isVisible(),false);
    await press('#s-close');
    assert.equal(await t.evaluate(()=>p.name),'Double piston');
    assert.deepEqual(errors,[]);
    console.log(mobile?'WebKit portrait, landscape and touch':'Chrome matched audio, loop phase and recall',live?'online':'offline');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
