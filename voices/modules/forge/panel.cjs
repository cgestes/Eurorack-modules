// Take measurements and printable images from the actual standalone instrument.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs'),assert=require('node:assert/strict');
const player=pathToFileURL(join(__dirname,'../../prototypes/forge.html')).href;
const write=process.argv.includes('--write');
const fields=['id','type','title','model','x','y','w','h','cw','ch','rw','rh','dx','dy','action'];
function parameterReference(groups){
 const settings=groups.flatMap(g=>g.rows);
 assert.deepEqual(new Set(settings.map(s=>s.id)),new Set([...Array.from({length:56},(_,i)=>i).filter(i=>![50,51,52,54].includes(i)),160,161,162,163,164,165,166,167,'mod','ring','drive','noise','ab','tone']));
 assert.equal(settings.length,66);
 assert.equal(settings.filter(s=>s.cv!=='—').length,39);
 assert.equal(settings.filter(s=>!['—','Virtual'].includes(s.cv)).length,9);
 const file=join(__dirname,'docs/parameters.md'),source=fs.readFileSync(file,'utf8');
 const intro=source.split('\n### Faders\n')[0].trimEnd();
 const tables=groups.map(({title,rows})=>[
  '### '+title,'','| Position | Setting | Range or choices | CV | Function |','|---|---|---|---|---|',
  ...rows.map(r=>'| '+[r.where,r.name,r.options,r.cv,r.detail].join(' | ')+' |')
 ].join('\n'));
 const doc=[intro,...tables].join('\n\n')+'\n';
 if(write)fs.writeFileSync(file,doc);
 else assert.equal(source,doc,'Parameter reference out of date');
 console.log('66 front-panel settings, 39 destinations, nine fixed and four assignable CV jacks checked');
}
function checkMap(rows){
 const check=(v,msg)=>assert(v,msg);
 const mins={edge:Infinity,rear:Infinity};
 const rects=[];
 const width=274.02;
 assert.equal(rows.length,75);
 assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
 const bank=rows.filter(r=>r.type==='fader');
 assert.equal(bank.length,9);
 for(const [j,f] of bank.entries()){
  assert.equal(f.x-bank[0].x,j*12,'Alpha fader pitch');
  assert.equal(f.y,bank[0].y);
  assert.equal(f.rw,10,'2 mm between adjacent rear reserves');
 }
 for(const obj of rows){
  const {id,type,x,y,w,h,cw,ch,rw,rh,dx,dy}=obj;
  check(x>=cw/2+.6&&x+cw/2<=width-.6&&y>=ch/2+.6&&y+ch/2<=128.5-.6,id+' aperture');
  if(type==='mount'){
   check(Math.abs((x-7.5)/5.08-Math.round((x-7.5)/5.08))<1e-8,'rail grid');
   check((y===3||y===125.5)&&cw===5&&ch===3.25,'rail slot');continue;
  }
  if(type==='fader')check(w===7.4&&h===34&&cw>=2.6&&ch>=26.6,'6 x 2 blade through 20 mm stroke');
  if(type==='route')check(cw===5.2&&obj.action.split(' / ').length===3,'DW2 stops');
  const box={id,l:x+dx-rw/2,r:x+dx+rw/2,t:y+dy-rh/2,b:y+dy+rh/2};
  const edge=Math.min(box.l-.5,width-.5-box.r,box.t-9.25,119.25-box.b);
  check(edge>=.2,id+' exits 110 mm card');
  mins.edge=Math.min(mins.edge,edge);
  for(const other of rects){
   const gap=Math.hypot(Math.max(0,box.l-other.r,other.l-box.r),Math.max(0,box.t-other.b,other.t-box.b));
   check(gap>=.4,other.id+' vs '+id+' rear gap '+gap);
   if(gap<mins.rear){mins.rear=gap;mins.pair=other.id+' / '+id}
  }
  rects.push(box);
 }
 console.log('Nominal rear gaps, mm',mins.rear.toFixed(2),mins.pair,'· card edge',mins.edge.toFixed(2));
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const p=await browser.newPage({offline:true,viewport:{width:2800,height:1320}});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(player+'#panel');
  await p.waitForFunction(()=>info.routing?.peaks.every(v=>v>0)&&info.routing.peaks.length===6&&traceData);
  const rows=await p.evaluate(()=>rackUI.fit.map(o=>{
   const el=$(o.id);
   let action='';
   if(o.type==='route')action=wiringControls[o.id.slice(7)].caps.join(' / ');
   if(o.type==='jack')action=['RAW A','RAW B','RES OUT','UPPER','SUB','MIX'].includes(o.title)?'output':'input';
   if(o.type==='jack'&&/^CV [1-4]$/.test(o.title))action='input / '+el.querySelector('tspan').textContent;
   if(o.type==='fader')action='20 mm travel';
   if(o.type==='encoder')action='push';
   if(o.type==='key')action=({SHIFT:'hold or tap to lock',VOICE:'unison and pitch / Shift chords / Shift + Voice recall',CHOKE:'clear both tails',
    ENV:'VCA then ENV 1 and 2',CV:'depth / Shift destination / push restore',VIEW:'cycle displays',WAVE:'banks A B C / again for XMOD',
    BODY:'resonators / Shift EQ and drive',PATH:'noise and levels / Shift 1 B mute'})[o.title];
   if(el&&el.dataset.part){
    const t=el.transform.baseVal.getItem(0).matrix;
    if(Math.hypot(o.x-t.e,o.y-t.f)>.001)throw Error('Control centre '+o.id);
   }
   return {...o,action};
  }));
  assert.deepEqual(rows.filter(o=>o.type==='jack'&&/^CV [1-4]$/.test(o.title)).map(o=>o.title),['CV 1','CV 2','CV 3','CV 4']);
  assert.deepEqual(rows.filter(o=>o.action.startsWith('input / ')).map(o=>o.action),
   ['input / PD A','input / PD B','input / FOLD','input / DRIVE']);
  checkMap(rows);
  parameterReference(await p.evaluate(()=>rackUI.parameterMap()));
  const csv=[fields.join(','),...rows.map(r=>fields.map(k=>{
   const value=r[k];assert(!/[,"\n]/.test(String(value)));
   return typeof value==='number'?value.toFixed(3):value;
  }).join(','))].join('\n')+'\n';
  const file=join(__dirname,'control-map.csv');
  if(write)fs.writeFileSync(file,csv);
  else assert.equal(csv,fs.readFileSync(file,'utf8'),'Control map out of date');
  // Snap the origin and capture to whole pixels at 10 px/mm. Avoid the
  // extra rim from rounding a fractional DOM bounding box outwards.
  await p.addStyleTag({content:'#plate{position:fixed;left:0;top:0;width:2740.2px;border-radius:0;box-shadow:none;z-index:9999}'});
  await p.mouse.move(2780,1300);
  const bounds=await p.locator('#plate').boundingBox();
  assert(bounds.x===0&&bounds.y===0&&Math.abs(bounds.width-2740.2)<.02&&Math.abs(bounds.height-1285)<.02);
  for(const face of ['assembled','bare']){
   if(face==='bare')await p.evaluate(()=>$('barePanel').click());
   if(write)await p.screenshot({path:join(__dirname,'panel-'+face+'.png'),clip:{x:0,y:0,width:2740,height:1285}});
  }
  const issues=await p.evaluate(()=>{
   const labels=[...$('metal').querySelectorAll('text')],errors=[];
   const boxes=labels.map(el=>{
    const t=el.getCTM(),b=el.getBBox(),inv=$('metal').getCTM().inverse();
    const m=inv.multiply(t);
    return {s:el.textContent,l:m.e+b.x,r:m.e+b.x+b.width,t:m.f+b.y,b:m.f+b.y+b.height};
   });
   for(const [j,x] of boxes.entries()){
    for(const y of boxes.slice(j+1)){
     if(Math.min(x.r,y.r)-Math.max(x.l,y.l)>.01&&Math.min(x.b,y.b)-Math.max(x.t,y.t)>.05)errors.push([x.s,y.s]);
    }
    for(const h of rackUI.fit){
     const gap=Math.max(x.l-h.x-h.cw/2,h.x-h.cw/2-x.r,x.t-h.y-h.ch/2,h.y-h.ch/2-x.b);
     const front=Math.max(x.l-h.x-h.w/2,h.x-h.w/2-x.r,x.t-h.y-h.h/2,h.y-h.h/2-x.b);
     if(gap<0||front<0)errors.push([x.s,h.id,gap,front]);
    }
   }
   return errors;
  });
  assert.deepEqual(issues,[]);assert.deepEqual(errors,[]);
  console.log('75 axes including four rail slots, control map and legends passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
