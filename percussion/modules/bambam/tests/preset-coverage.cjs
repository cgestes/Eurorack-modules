// Verify the live controls against recalled programs, including each selector
// position. Run with --write to refresh the parameter map's listening index.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const player=path.resolve(__dirname,'../../../prototypes/bambam-widths.html');
const index=path.resolve(__dirname,'../panels/widths/examples.json');
async function coverage(){
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{
   const page=await browser.newPage({offline:true});
   await page.goto(pathToFileURL(player).href);
   await page.waitForSelector('#device .trace');
   if(!process.argv.includes('--write')){
     await page.evaluate(()=>$('#parameterMap').open=true);
     await page.waitForSelector('#parameterRows .example');
     assert.equal(await page.locator('#parameterRows .example').count(),137);
     await page.locator('#parameterRows [data-key="2shape"] .example').selectOption('129');
     assert.deepEqual(await page.evaluate(()=>[p.name,get('2shape')]),['Guillotine',4]);
   }
   await page.evaluate(()=>{
     for(let i=0;i<3;i++){
       choose(160+i);
       const muted=i+'voiceOn',fx=(i+1)%3+'fxOn';
       if(get(muted)||get(fx)||!p.on[edit])throw Error(p.name+' initial switches');
       const base=renderMix(p);
       for(const key of [muted,fx]){
         set(key,1);
         const active=renderMix(p);
         if(active.left.every((x,j)=>x===base.left[j]))throw Error(p.name+' inactive '+key);
         set(key,0);
         const restored=renderMix(p);
         if(!['left','right'].every(ch=>restored[ch].every((x,j)=>x===base[ch][j])))throw Error(p.name+' restore '+key);
       }
     }
   });
   const {examples,missing,tests,probes}=await page.evaluate(regenerate=>{
     const patches=soundNames.map((_,i)=>reference(i));
     const examples={},missing=[],renders=new Map();
     let tests=0,probes=0;
     function delta(i,k,alt){
       p=reference(i);
       if(!renders.has(i))renders.set(i,renderMix(p));
       const original=renders.get(i);
       set(k,alt);
       const changed=renderMix(p);
       probes++;
       let power=0,diff=0;
       for(const side of ['left','right']){
         const a=original[side],b=changed[side];
         for(let j=0;j<Math.max(a.length,b.length);j++){
           power+=(a[j]??0)**2;
           diff+=((a[j]??0)-(b[j]??0))**2;
         }
       }
       return diff/power;
     }
     for(const k of settings){
       const {min,max,options}=defs[k];
       const values=options?options.map((_,i)=>i):k==='2+curve'?[1,2,3,4]:[null];
       examples[k]=values.map(value=>{
         tests++;
         const candidates=[];
         for(const [i,patch] of patches.entries()){
           const x=get(k,patch);
           if(value!==null&&x!==value)continue;
           if(value===null&&(x===0||k.endsWith('fxSide')&&x===100))continue;
           const lane=+k[0],q=patch.channels[lane];
           if(q&&!k.endsWith('voiceOn')&&(!patch.on[lane]||!patch['abc'[lane]][4]))continue;
           if(k.endsWith('scan.target')&&(q.shape>=brownShape||q.shape===x||(!q.scan.start&&q.scan.mode==='hold')))continue;
           if((k==='1+glide'||k==='1+interval')&&!patch.mods.slide)continue;
           if((k.endsWith('scan.time')||k.endsWith('scan.end'))&&q.scan.mode==='hold')continue;
           if(k.endsWith('sideDrive')&&!q.widen)continue;
           if(k.endsWith('clip')&&!q.drive||k.endsWith('count')&&!q.stack)continue;
           if(k==='2combDamp'&&!q.comb)continue;
           if((k==='2cutoff'||k==='2qRes'||k==='2envAmt'||k==='2envTime')&&!q.filterType)continue;
           if(k==='2envTime'&&!q.envAmt)continue;
           if(k==='@profile'&&!patch.fonderie)continue;
           if((k==='@sagLink'||k.endsWith('fxSide'))&&!patch.stereoFX)continue;
           if(k.startsWith('r')&&!patch.fonderie||/^f[0-4]/.test(k)&&patch.fonderie)continue;
           if(k.startsWith('h')&&!patch.splitGrind||/^g[0-4]/.test(k)&&patch.splitGrind)continue;
           let alt=x===min?max:min;
           if(k.endsWith('scan.target'))alt=q.shape;
           if(k==='2+closeat')alt=0;
           if(k==='1+interval'||k==='2envAmt'||k==='2comb'||k==='2bend'||k==='0+sag')alt=0;
           if(k==='@bpm')alt=x>160?125:220;
           candidates.push({i,alt});
         }
         // Use the first factory sound with at least 1% relative stereo RMS
         // difference when only this control moves. A silent tap cannot qualify.
         const selected=regenerate?null:presetExamples[k][values.indexOf(value)];
         const found=candidates.find(({i,alt})=>(regenerate||i+1===selected)&&delta(i,k,alt)>=1e-4);
         if(!found){missing.push([k,options?.[value]??value]);return null}
         return found.i+1;
       });
     }
     return {examples,missing,tests,probes};
   },process.argv.includes('--write'));
   console.log(Object.keys(examples).length+' controls, '+tests+' examples, '+probes+' comparisons',missing);
   assert.deepEqual(missing,[]);
   const json='{\n'+Object.entries(examples).map(([k,v])=>'  '+JSON.stringify(k)+': '+JSON.stringify(v)).join(',\n')+'\n}\n';
   if(process.argv.includes('--write'))fs.writeFileSync(index,json);
   else assert.equal(fs.readFileSync(index,'utf8'),json,'Refresh examples with --write and rebuild the player.');
 }finally{await browser.close()}
}
coverage().catch(e=>{console.error(e.message);process.exitCode=1});
