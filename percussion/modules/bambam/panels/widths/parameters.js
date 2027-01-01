// The assignment menus, encoder browser and live reference share this list.
// Only expose parameters the engine implements for a given source. In
// particular, the per-channel defaults include unused C scan and A/B colour.
// The switch gates the clean path in the renderer. Its pot keeps the
// recalled position even if Dry / Dist moves with Clean sub switched off.
function subGain(b){
 return b.subLevel??(b.direct?b.levels[0]:0);
}
// Latching switches are the source of truth. They remain in the map,
// but never appear in a selector or a restored assignment.
const levers=new Set(['@fonderie','@splitGrind','@sagRoute','@stereoFX']);
const isSwitchTarget=k=>k==='1anchor'||k.endsWith('voiceOn')||k.endsWith('fxOn');
define('1subLevel','Sub level',0,100,'%','Clean mono sine following B pitch, glide, attack, decay and level. Independent of Dry / Dist. Moving to a positive level enables Clean sub.');
defs['1anchor'].tip='On restores the clean mono sine at the stored Sub Level. Off uses the original processed B on Dry and keeps the Sub Level setting.';
define('r5','Bite cut',-18,0,' dB','Cut the emphasis after clipping in Fonderie.');
define('@profile','Profile',0,driveProfiles.length-1,'','Choose the Fonderie drive and filter profile.',false,driveProfiles.map(d=>d[0]));
define('@bpm','Tempo',100,260,' BPM','Set the internal clock for the loop, Gap and glide.');
define('@fonderie','Fold mode',0,1,'','Switch the Reanimator circuit, keeping the five knob positions.',false,['Classic','Fonderie']);
define('@splitGrind','Grind mode',0,1,'','Switch Grind circuits, keeping the five knob positions.',false,['Classic','Split']);
define('@stereoFX','Stereo FX',0,1,'','Mono sends preserve the original sound. Stereo feeds both processors with left and right voices. Press Side twice for FX Side and SAG Link. Width still controls the final image.',false,['Mono','Stereo']);
define('@sagLink','SAG Link',0,100,'%','Blend independent SAG gains toward one gain from the louder channel of each bus. At 100% L and R move together. Fold and Grind stay independent. Requires Stereo FX and nonzero SAG.');
define('@sagRoute','SAG route',0,2,'','Apply SAG before Fold, after Fold or to the emphasis band.',false,['Pre','Post','Band']);
for(let i=0;i<3;i++){
 define(i+'fxSide','FX Side',0,100,'%','Scale this voice’s Spread and Widen in the stereo sends. Zero sends the centre. Requires Stereo FX, some Spread or Widen, and an active send. Dry width is independent.');
 defs[i+'widen'].tip='A parallel copy goes through Side Drive, then Widen. Dry gain scales the result. At full Dist the dry width vanishes. Stereo FX can still use this copy on the sends. The mono voice output stays unchanged.';
 define(i+'mix','Dry / Dist',0,100,'%','Left is direct. Noon keeps direct and distortion full. Right is distortion only.');
 define(i+'balance','Fold / Grind',0,100,'%','Left is Fold. Noon sends to both processors at full strength. Right is Grind.');
 define(i+'voiceOn','ON',0,1,'','Mute or restore the voice, including its sends.',false,['Muted','On']);
 define(i+'fxOn','FX',0,1,'','Bypass or restore both effects for this voice.',false,['Dry','On']);
}
const parameterGroups=groups.map((keys,i)=>[letters[i]+' · '+layers[i],[
 ...keys.filter(k=>k[1]!=='+'),
 ...[0,1,2,3,4].map(n=>'abc'[i]+n).filter(k=>!keys.includes(k)),
 ...(i===2?['2fold']: [i+'scan.start']),
 i+'drive',i+'mix',i+'balance',i+'voiceOn',i+'fxOn',
 ...(i===1?['1subLevel','1anchor']:[])
]]);
parameterGroups.push(
 ['B · Formants',moreRows[0]],['B · Glide',moreRows[1].slice(0,3)],
 ['C · Envelope',moreRows[2]],['C · Choke',moreRows[3].slice(0,2)],
 ['SAG',[...sagKeys,'@sagRoute']],
 ['Fold',['@fonderie','f0','f1','f3','f2','f4','f5']],
 ['Fonderie',['r0','r1','r2','r3','r4','r5','@profile']],
 ['Grind',['@splitGrind','g0','g1','g2','g3','g4','g5']],
 ['Split',['h0','h1','h2','h3','h4']],
 ['Stereo FX',['@stereoFX','0fxSide','1fxSide','2fxSide','@sagLink']],
 ['Output & clock',['s1','s0','@bpm']]
);
const settings=parameterGroups.flatMap(([,keys])=>keys);
const assignableGroups=parameterGroups.map(([name,keys])=>[name,keys.filter(k=>!levers.has(k))]);
const targets=settings.filter(k=>!levers.has(k));
function mapLabel(k){
 if(k.startsWith('@'))return defs[k].label;
 if(k==='1+slide')return 'B Pitch mode';
 if(k==='2+tail')return 'C Noise tail';
 if(k==='h1')return 'Split frequency';
 if(k==='s1')return 'FX Detune';
 if(k==='s0')return 'Width';
 if(k.endsWith('scan.start'))return letters[owner(k)]+' Position';
 const prefix={f:'Fold',r:'Fonderie',g:'Grind',h:'Split'}[k[0]];
 if(prefix)return k==='f0'?'Classic Fold':prefix+' '+defs[k].label;
}
const slotColor=k=>tones[owner(k)]||cool;
const cvInputs={a1:'A SWP',b0:'V/OCT',b1:'GAP',b2:'B ATTACK','0scan.start':'A POS','1scan.start':'B POS',
 c0:'C RING',c3:'C DEC',s0:'WIDTH',f0:'FOLD',r0:'FOLD',f1:'MOTION',r2:'MOTION',f3:'FOCUS / BITE',r3:'FOCUS / BITE',
 '0+sag':'SAG','0+sagUs':'TIME',g0:'PUSH',h0:'PUSH',g2:'PEAK / SPLIT',h1:'PEAK / SPLIT','@bpm':'CLOCK'};
function fixedControl(k){
 const fixed={'@stereoFX':'Stereo FX switch','1subLevel':'Output · Sub Level',s1:'Output · FX Detune',s0:'Output · Width',
   '@fonderie':'Fold switch','@splitGrind':'Grind switch','@sagRoute':'SAG switch'};
 if(fixed[k])return fixed[k];
 if(k==='f5'||k==='g5')return (k==='f5'?'Fold':'Grind')+' Level pot';
 if(k==='r5')return '';
 if(/^[frgh]/.test(k))return ({f:'Classic',r:'Fonderie',g:'Classic',h:'Split'})[k[0]]+' · '+defs[k].label+' pot';
 if(sagKeys.includes(k))return k===sagKeys[0]?'SAG pot':'Time pot';
 if(k.endsWith('voiceOn')||k.endsWith('fxOn'))return 'Voice key · '+defs[k].label;
 if(k.endsWith('fold'))return 'Pre-fold pot';
 if(k.endsWith('scan.start'))return 'Position pot';
 return '';
}
function mapRange(k){
 const d=defs[k];
 if(k===sagKeys[1])return '20 µs – 2 s';
 if(k.endsWith('scan.start')||k.endsWith('scan.end'))return '0–100% / 0–64 frames';
 return d.options?d.options.join(' / '):d.min+'–'+d.max+d.unit;
}
// Keep the first nine stored IDs stable across the earlier five-encoder
// studies and Matrix. The original fifth favourite stays on Shift + 4.
const macroSlots=[5,6,7,8],shiftedPlay=[9,10,11,4];
const playSlots=()=>matrixActive()?[0,1,2,3,...shiftedPlay]:[0,1,2,3,4];
const playLabel=i=>i<4||!matrixActive()?String(i+1):'Shift + '+(shiftedPlay.indexOf(i)+1);
const destinationName=i=>macroSlots.includes(i)?slotLabel(i):'Play '+playLabel(i).replace('Shift + ','⇧');
function syncDestinations(){
 const dest=$('#destination'),previous=dest.value,ids=[...macroSlots,...playSlots()];
 dest.replaceChildren(...ids.map(i=>new Option(destinationName(i),i)));
 if(previous&&ids.includes(+previous))dest.value=previous;
}
// The six physical keys cycle through their own family. The touchscreen
// links to the very same pages directly. Keep saved Play slot IDs intact.
const globalPages=[0,5,setupPage,sagPage,stereoPage];
const voicePages=[1,2,3,4,6,7,12,13,8,14];
const availablePage=(layer,n)=>n===0||!!pages[layer].rows[n-1];
function nextEncoderPage(i,repeated){
 if(!repeated)return i;
 // Five-encoder comparison layouts keep Setup on Shape.
 const family=!matrixActive()&&i===2?[2,13,setupPage]:pageFamilies[i];
 const cycle=family.filter(n=>availablePage(edit,n)&&(matrixActive()||n!==setupPage||i===2));
 return cycle[(cycle.indexOf(bank)+1)%cycle.length];
}
function openEncoderPage(n){
 selectBank(n);
 const tab=toolPages.indexOf(bank);
 if(tab>=0&&(bank!==3||edit===2)&&!$('#voiceTools .vbody').hidden)tools.page(tab,true,false);
}
const pageTitle=(n,i)=>n===3&&i===2?'Envelope':n===sagPage?'SAG':names[n];
// Eight controls per 64 HP page, in E1–4 order, then Shift + E1–4.
// The earlier five-encoder panels still read their original rows.
const encoderPages=pages.map(({rows},i)=>{
 const voice=(...keys)=>keys.map(k=>i+k);
 const map=[];
 // Where the five-encoder layout already has the desired first four,
 // keep its fifth setting on Shift + 4.
 function extend(n,...extra){
   const row=rows[n-1];
   if(row)map[n]=[...row.slice(0,4),...extra,row[4]];
 }
 extend(1,'abc'[i]+'4','abc'[i]+'3',i===2?'c0':i+'scan.start');
 extend(2,...voice('drive','mix','balance'));
 if(i===2)extend(3,'c0','c1','c3');
 else map[3]=voice('scan.mode','scan.start','scan.end','scan.time','shape','scan.target','fold','clip');
 extend(4,...voice('fxSide','cents',i===2?'stack':'count'));
 extend(5,'a2','a3','b2');
 extend(6,'1drive','1fold','1clip');
 extend(7,'b2','b3','1subLevel');
 extend(8,'c2','c3','2+rattle');
 map[sagPage]=['0levels.0','1levels.0','2levels.0',sagKeys[0],'0mix','1mix','2mix',sagKeys[1]];
 map[setupPage]=['@bpm','1subLevel','s0','s1','f5','g5','@profile','r5'];
 extend(stereoPage,'0widen','1widen','2widen');
 extend(12,'c0','c1','2color');
 extend(13,'2color','2+attack','2+tail');
 extend(14,'c0','2inharm','2damping');
 return map;
});
function encoderRowKeys(layer,n,alt){
 if(!n)return (alt?shiftedPlay:[0,1,2,3]).map(id=>slots[id]);
 const offset=alt?4:0,row=encoderPages[layer][n].slice(offset,offset+4);
 // A bank already owns all its frames. Target only works on two-wave morphs.
 if(n===3&&layer<2&&alt&&p.channels[layer].shape>=brownShape)row[1]=layer+'drive';
 return row;
}
// Generate the reference from the actual two rows, including voice-specific
// pages. Global controls should appear only once in the reference.
const shortcuts=new Map();
encoderPages.forEach((map,i)=>map.forEach((row,n)=>{
 if(!row||i&&globalPages.includes(n))return;
 const key=pageFamilies.findIndex(f=>f.includes(n)),cycle=pageFamilies[key].filter(page=>availablePage(i,page));
 const pos=cycle.indexOf(n)+1;
 const page=(globalPages.includes(n)?'':letters[i]+' ')+names[key]+(pos>1?' ×'+pos:'');
 function add(k,j,note=''){
   if(!shortcuts.has(k))shortcuts.set(k,[]);
   shortcuts.get(k).push(page+' '+(j<4?'E'+(j+1):'⇧'+(j-3))+note);
 }
 row.forEach((k,j)=>{
   if(k.endsWith('scan.target')){
     add(k,j,' (morph)');add(i+'drive',j,' (bank)');
   }else add(k,j);
 });
}));
const controlLocation=k=>[fixedControl(k),...(shortcuts.get(k)||[])].filter(Boolean).join(' · ')||'Voice pot · '+defs[k].label;
const mappedTo=key=>levers.has(key)?'Switch only':[...playSlots(),...macroSlots].filter(i=>slots[i]===key).map(destinationName).join(' · ');
function mapRows(){
 return parameterGroups.flatMap(([section,keys])=>keys.map(k=>[k,section,slotName(k),controlLocation(k),mapRange(k),format(k),fieldInfo(k),cvInputs[k]||'',mappedTo(k)]));
}
function initParameterMap(){
 const panel=$('#parameterMap'),rows=$('#parameterRows'),search=$('#findParameter'),dest=$('#destination');
 const sections=$('#parameterSection');
 for(const [name] of parameterGroups)sections.add(new Option(name,name));
 function filter(){
   const q=search.value.trim().toLowerCase();
   let count=0;
   for(const tr of rows.children){
     tr.hidden=!!(sections.value&&tr.dataset.section!==sections.value||!tr.dataset.match.includes(q));
     if(!tr.hidden)count++;
   }
   $('#mapCount').textContent=count+' / '+settings.length;
 }
 search.oninput=sections.onchange=filter;
 dest.onchange=syncParameterMap;
 panel.ontoggle=()=>{
   if(!panel.open)return;
   rows.replaceChildren();
   for(const [key,section,label,where,range,,tip,cv] of mapRows()){
     const tr=rows.insertRow();
     tr.dataset.key=key;tr.dataset.section=section;
     tr.dataset.match=[section,label,where,range,key,tip,cv].join(' ').toLowerCase();
     const name=tr.insertCell();
     const small=document.createElement('small');small.textContent=section;
     name.append(small,label);
     const location=tr.insertCell();
     location.textContent=where;
     if(cv){
       const jack=document.createElement('small');jack.textContent='Jack · '+cv;
       location.append(jack);
     }
     const limits=tr.insertCell();
     limits.textContent=range;
     const pick=document.createElement('select');
     pick.className='example';
     pick.setAttribute('aria-label','Load example for '+label);
     pick.add(new Option('Load example…',''));
     const choices=presetExamples[key];
     choices.forEach((slot,i)=>{
       const mode=choices.length>1?(defs[key].options?.[i]??i+defs[key].min)+' · ':'';
       pick.add(new Option(mode+slot+' '+soundNames[slot-1],slot));
     });
     pick.onchange=()=>{
       if(!pick.value)return;
       choose(+pick.value-1);
       pick.value='';
       $('#device').scrollIntoView({block:'center'});
     };
     limits.append(pick);
     tr.insertCell();
     if(levers.has(key)){
       tr.insertCell().textContent='Switch only';
       continue;
     }
     const assign=document.createElement('button');
     assign.textContent='Assign';
     assign.setAttribute('aria-label','Assign '+label);
     assign.onclick=()=>{
       const el=$('#assign select[data-slot="'+dest.value+'"]');
       el.value=key;el.onchange();
       syncParameterMap();
     };
     tr.insertCell().append(assign,document.createElement('small'));
   }
   filter();syncParameterMap();
 };
 $('#exportMap').onclick=()=>{
   const data=[['ID','Section','Parameter','64 HP control','Range','Value','Description','Jack','Assigned to'],...mapRows()];
   const csv=data.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));
   a.download='BAMBAM-parameters.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 };
 function showMap(){
   if(location.hash!=='#parameters')return;
   panel.open=true;
   requestAnimationFrame(()=>panel.scrollIntoView());
 }
 window.addEventListener('hashchange',showMap);
 showMap();
}
function syncParameterMap(){
 if(!$('#parameterMap').open||!p)return;
 const target=slots[+$('#destination').value];
 for(const row of $('#parameterRows').children){
   const key=row.dataset.key,cell=row.cells[3],text=format(key);
   if(cell.textContent!==text)cell.textContent=text;
   if(levers.has(key))continue;
   const button=row.cells[4].firstChild,active=target===key;
   const saved=row.cells[4].lastChild,bindings=mappedTo(key);
   if(saved.textContent!==bindings)saved.textContent=bindings;
   if(button.disabled!==active){button.disabled=active;button.textContent=active?'Mapped':'Assign'}
 }
}
