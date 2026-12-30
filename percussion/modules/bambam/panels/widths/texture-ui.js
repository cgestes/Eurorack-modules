function textureTab(i){
  if(!texturePreset(i))return 0;
  if(additions[i-20].tab!=null)return additions[i-20].tab;
  return i>=firstTextureSound+10?2:Math.floor((i-firstTextureSound)/2);
}
function initTextureLab(){
 const lab=$('#textureLab'),patch=$('#txPatch'),modules=$('#txModules'),fields=$('#txFields');
 const canvas=$('#txWave'),ctx=canvas.getContext('2d');
 const toggles=['2filterType','2material','2modType','2noiseSide','2vary'];
 const pages=['C · Shape ×2 / ⇧4 time','C · Voice ×2','C · Tune ×2','C · Side ⇧4','C · Voice ×2 E4'];
 const descriptions=[
   'The envelope starts at C Delay. Positive Env sweeps down to Cutoff. Negative sweeps up.',
   'Ring tunes eight vibrating modes per head. Raise Damping to shorten the bright overtones.',
   'AM moves the gain. Ring multiplies the strike. FM bends the metal. Use a sine source to change Ratio.',
   'Air side adds a second noise stream before Drive. Width controls the output. Stereo FX carries it through distortion.',
   'Loop to hear changes in pitch, strike level, noise and decay. The clock, A and B stay fixed.'
 ];
 const controls=[['c1'],['c0','c1','c3'],['c0','c1'],['c1','s0','2fxSide'],['c0','c1','c3']];
 let tab,parked;
 function reset(i){
   tab=textureTab(i);
   parked=[2,1,2,85,65];
 }
 function trace(){
   if(!lab.open||!sound)return;
   const w=canvas.width,h=canvas.height;
   let peak=.12;
   for(let j=0;j<sound.audio.length;j++)peak=Math.max(peak,Math.abs(sound.audio[j]),Math.abs(sound.side[j]));
   const gain=.93/peak;
   ctx.clearRect(0,0,w,h);
   ctx.fillStyle='#213737';
   for(let j=1;j<16;j++)ctx.fillRect(j*w/16,0,1,h);
   ctx.fillRect(0,h/2,w,1);
   for(const [a,ink] of [[sound.audio,'#ffcb71'],[sound.side,'#77e4c4']]){
     if(mono&&a===sound.side)continue;
     ctx.beginPath();ctx.strokeStyle=ink;ctx.lineWidth=1.8;
     for(let i=0;i<w;i++){
       let lo=1,hi=-1;
       for(let j=Math.floor(i*a.length/w);j<(i+1)*a.length/w;j++){
         lo=Math.min(lo,a[j]);hi=Math.max(hi,a[j]);
       }
       ctx.moveTo(i,(1-hi*gain)*h/2);ctx.lineTo(i,(1-lo*gain)*h/2);
     }
     ctx.stroke();
   }
 }
 function sync(){
   if(!lab.open)return;
   function mark(id,on,text){
     const el=typeof id==='string'?$(id):id;
     el.setAttribute('aria-pressed',String(on));
     if(text)el.textContent=text;
   }
   const bypass=!!p.textureBypass;
   mark('#txOriginal',bypass);mark('#txEdit',!bypass);
   mark('#txLoop',running,running?'■ Stop':'▶ Loop');
   mark('#txFX',p.stereoFX,p.stereoFX?'Stereo FX':'Mono FX');
   mark('#txMono',mono);
   for(const [i,row] of [...modules.children].entries()){
     const on=!!get(toggles[i]);
     row.classList.toggle('active',i===tab);
     row.firstChild.setAttribute('aria-current',String(i===tab));
     mark(row.lastChild,on,on?'On':'Off');
   }
   for(const el of fields.querySelectorAll('[data-tex]')){
     const k=el.dataset.tex;
     el.value=el.tagName==='SELECT'?get(k):Math.round(position(k)*10000);
     el.setAttribute('aria-valuetext',format(k));
     const out=el.parentElement.querySelector('output');
     if(out)out.value=format(k);
     el.disabled=k==='2modRatio'&&get('2modSource')<2;
   }
   const warning=!p.on[2]||!p.c[4]?'C is muted. Raise Level and enable C on the panel.':
     (tab===0||tab===3)&&!p.c[1]?'Raise Noise to hear the noise path.':
     tab===1&&p.c[1]===100?'Lower Noise to hear the material.':
     tab===2&&get('2modType')&&(!(get('2modSource')%2?p.on[0]&&p.a[4]:p.on[1]&&p.b[4]))?'This source is silent. Enable it or choose another voice.':
     tab===2&&get('2modType')===3&&p.c[1]===100?'Lower Noise to hear FM on the metal.':
     tab===3&&(!p.stereo[0]||mono)?'Raise Width and turn off Mono to hear stereo noise.':'';
   $('#txHint').textContent=warning||descriptions[tab];
   $('#txState').textContent=bypass?'A · All five additions bypassed':p.bpm+' BPM · '+(preset>=firstTextureSound?notes[preset]:'Edits stay on the panel.');
 }
 function change(key,v){
   p.textureBypass=false;
   set(key,v);
   panelWipers.delete(shaftID(key));
   drawFace();refresh();
 }
 function display(i){
   tab=i;
   const [,title,bank,keys]=textureGroups[i];
   edit=2;selectBank(bank);previousPage=-1;
   if(i===3&&matrixActive())shifted=true;
   drawFace();
   $('#txEditor h3').textContent=title;
   $('#txEditor .txTitle span').textContent=pages[i];
   fields.replaceChildren();
   for(const key of [...keys.map(k=>'2'+k),...controls[i]]){
     const d=defs[key],label=document.createElement('label');
     const name=key==='2fxSide'?'C FX Side':key==='2inharm'?'Inharmonicity':key==='2qRes'?'Resonance':key==='2envTime'?'Env decay':key==='2vary'?'Variation':d.label;
     const text=document.createElement('span');text.textContent=name;
     const el=document.createElement(d.options?'select':'input');
     if(d.options){
       d.options.forEach((v,j)=>el.add(new Option(v,j)));
       el.onchange=()=>change(key,+el.value);
     }else{
       text.append(document.createElement('output'));
       el.type='range';el.min=0;el.max=10000;
       el.oninput=()=>change(key,shaftValue(key,+el.value/10000));
     }
     el.dataset.tex=key;el.setAttribute('aria-label',name);
     label.append(text,el);fields.append(label);
   }
   sync();trace();
 }
 textureGroups.forEach(([name,title],i)=>{
    const row=document.createElement('div'),select=document.createElement('button'),power=document.createElement('button');
    select.innerHTML='<small>0'+(i+1)+'</small>'+name;
    select.onclick=()=>display(i);
    power.className='txEnable';
    power.setAttribute('aria-label','Enable '+title);
    power.onclick=()=>{
      const k=toggles[i],v=get(k);
      if(v)parked[i]=v;
      change(k,v?0:parked[i]);display(i);
    };
    row.append(select,power);modules.append(row);
 });
 function options(){
   patch.replaceChildren();
   if(!texturePreset(preset))patch.add(new Option(p.name+' · panel',preset));
   for(let i=firstTextureSound;i<afterTexture;i++)patch.add(new Option((i+1)+' · '+soundNames[i],i));
   patch.value=preset;
 }
 function load(i){choose(i);options();display(tab)}
 patch.onchange=()=>load(+patch.value);
 $('#txNext').onclick=()=>load(!texturePreset(preset)||preset===afterTexture-1?firstTextureSound:preset+1);
 $('#txPrev').onclick=()=>load(!texturePreset(preset)||preset===firstTextureSound?afterTexture-1:preset-1);
 $('#txReset').onclick=()=>load(preset);
 $('#txHit').onclick=()=>hit();
 $('#txLoop').onclick=()=>hit(true);
 $('#txMono').onclick=()=>{$('#mono').click();sync();trace()};
 $('#txFX').onclick=()=>{$('#stereoFX').click();sync()};
 function compare(bypass){p.textureBypass=bypass;refresh()}
 $('#txOriginal').onclick=()=>compare(true);
 $('#txEdit').onclick=()=>compare(false);
 $('#txPanel').onclick=()=>lab.close();
 lab.onclose=()=>{if(p.textureBypass)compare(false);drawFace()};
 function open(){
   if(document.documentElement.classList.contains('stageMenu'))$('#stageMore').click();
   options();if(!lab.open)lab.showModal();display(tab);lab.scrollTop=0;
 }
 $('#textureOpen').onclick=open;
 reset(preset);
 const requested=demoFX.get('texture')==='1';
 if(requested&&(!location.hash||soundFromHash(-1)>=0))open();
 // Two shared links can differ only by their fragment. The library has
 // already recalled the new program when this listener runs.
 window.addEventListener('hashchange',()=>{
   if(soundFromHash(-1)<0){if(lab.open)lab.close();return}
   applyDemoFX();
   if(requested||lab.open)open();
 });
 return {sync,trace,reset};
}
