const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 try{
 const p=await b.newPage({offline:true});
 await p.goto(pathToFileURL(__dirname+'/Rastouille-J.html').href);
 const t=Date.now();await p.click('#loop');
 console.log('Recording real wall clock');
 await p.evaluate(()=>{window.stepTimer=setInterval(()=>{let a=performance.now()/400; s=[Math.sin(a),Math.cos(a),Math.cos(a*.5),0];},32)});
 await p.waitForFunction(()=>tape.size()===32000&&mode==='play',null,{timeout:145000});
 console.log('Auto playback at',Date.now()-t,'ms');
 await p.evaluate(()=>clearInterval(window.stepTimer));
 await p.click('#save');await p.waitForFunction(()=>$('note').textContent.startsWith('Saved slot'));
 await p.reload();await p.click('#load');await p.waitForFunction(()=>mode==='play');
 const v=await p.evaluate(()=>[tape.size(),tape.trace(50,0),tape.trace(31950,0),tape.trace(24000,2),tape.indexOfFrame()]);
 console.log('Reloaded frames, early X, late X, twist and position',v);
 if(v[0]!==32000||v[1]===v[2])throw Error('Wrong file');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
