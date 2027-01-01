function textureTab(i){
  if(!texturePreset(i))return 0;
  if(additions[i-20].tab!=null)return additions[i-20].tab;
  const offset=i-firstTextureSound;
  return offset>=12?1:Math.floor(offset/2);
}
function initTextureLab(){
 const lab=$('#textureLab'),patch=$('#txPatch'),modules=$('#txModules'),fields=$('#txFields');
 const canvas=$('#txWave'),ctx=canvas.getContext('2d');
 const toggles=[['2filterType'],['2comb'],['2bend','2burst'],['2crush'],['2noiseSide'],['2vary']];
 const descriptions=[
   'Filters the full C voice (metal, noise and comb) before Drive. Positive Env sweeps down to Cutoff; negative sweeps up.',
   'Tuned feedback resonator pitched at Ring. Positive builds steel and strings; negative builds hollow odd-harmonic pipes.',
   'Bend sweeps C pitch at the strike (snares, toms, zaps). Burst adds rapid clap, flam and ratchet strikes before the tail.',
   'Sample-rate decimation before Drive, with subtle bit-step grit above 50%. Keeps stereo noise and stereo comb wide.',
   'Air side adds an independent noise stream before Drive and widens Comb and Burst. Width controls the output; Stereo FX carries it wet.',
   'Loop to hear changes in pitch, strike level, noise, burst timing and decay. The clock, A and B stay fixed.'
 ];
 const controls=[['c1','2shape'],['c0','c1','c3'],['c0','c1','2shape'],['c1','2color'],['c1','s0','2fxSide'],['c0','c1','c3']];
 let tab,parked;
 function reset(i){
   tab=textureTab(i);
   parked=[[2],[72],[-18,52],[45],[85],[65]];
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
 function moduleActive(i){return toggles[i].some(k=>!!get(k))}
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
     const on=moduleActive(i);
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
   }
   const warning=!p.on[2]||!p.c[4]?'C is muted. Raise Level and enable C on the panel.':
     tab===4&&!p.c[1]&&!get('2comb')&&!get('2burst')?'Raise Noise (or enable Comb or Burst) to hear Air side.':
     tab===2&&get('2bend')&&!get('2burst')&&p.c[1]===100&&p.channels[2].color!==0?'Lower Noise or pick Tuned noise to hear Pitch Bend.':
     tab===4&&(!p.stereo[0]||mono)?'Raise Width and turn off Mono to hear stereo noise.':'';
   $('#txHint').textContent=warning||descriptions[tab];
   $('#txState').textContent=bypass?'A · All texture stages bypassed':p.bpm+' BPM · '+(preset>=firstTextureSound?notes[preset]:'Edits stay on the panel.');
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
   drawFace();
   $('#txEditor h3').textContent=title;
   $('#txEditor .txTitle span').textContent=controlLocation(toggles[i][0]);
   fields.replaceChildren();
   for(const key of [...keys.map(k=>'2'+k),...controls[i]]){
     const d=defs[key],label=document.createElement('label');
     const name=key==='2fxSide'?'C FX Side':key==='2combDamp'?'Comb damp':key==='2qRes'?'Resonance':key==='2envTime'?'Env decay':key==='2vary'?'Variation':d.label;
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
      const keys=toggles[i],on=moduleActive(i);
      if(on){
        parked[i]=keys.map(k=>get(k));
        for(const k of keys)set(k,0);
      }else{
        const restore=parked[i].some(Boolean)?parked[i]:keys.map((_,j)=>j?0:50);
        keys.forEach((k,j)=>set(k,restore[j]));
      }
      p.textureBypass=false;
      for(const k of keys)panelWipers.delete(shaftID(k));
      drawFace();refresh();display(i);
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
