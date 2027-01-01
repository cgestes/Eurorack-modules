// The six X bits share the same scheduler, latch boundary and reset as A-F.
const extraLit=Array(6).fill(-Infinity), domes=all('.dome'), gateButtons=all('[data-gate]'), inputs=all('[data-input]');
const volts=all('.volts input'), extBpm=$('extBpm');
function lockTempo(){
  t.base=Number(extBpm.value); t.glide=t.queued=null; t.bend=0;
  if (!outMode) draft=null;
}
function showFollower(){
  domes.forEach((lamp,i)=>{
    const on=t.running && extraLit[i]>now;
    lamp.classList.toggle('fired',on);
    jacks[i+6].classList.toggle('on',on);
  });
  for (const i of [0,2]) for(const b of [inputs[i],gateButtons[i]])pressed(b,i===0?ext:t.running);
  $('external').hidden=!ext;
  put('extVal',extBpm.value+' BPM');
  volts[0].disabled=ext;
  for(const i of [3,4,5])gateButtons[i].disabled=inputs[i].disabled=ext;
  put('value0',ext?'External':t.goal.toFixed(1)+' BPM');
  put('value1',(t.nextLength?'→ ':'')+duration(t.nextLength??t.length).toLowerCase());
  put('value2',duration(bars).toLowerCase());
  // Display the applied state, unless a voltage is currently being adjusted.
  // A custom bar count can lie between two of the six hardware CV presets.
  const length=t.nextLength??t.length;
  const slot=LENGTHS.reduce((a,n,i)=>Math.abs(n-length)<Math.abs(LENGTHS[a]-length)?i:a,0);
  const refs=[(t.goal-40)/20,(slot+.5)*10/6,(DURATIONS.indexOf(bars)+.5)*10/6];
  volts.forEach((v,i)=>{if(document.activeElement!==v)v.value=refs[i]});
}
function notice(s){put('event',s)}
function trigger(i) {
  if(ext && i>=3)return;
  for(const b of [gateButtons[i],inputs[i]]) {
    b.classList.add('triggered');
    setTimeout(()=>b.classList.remove('triggered'),160);
  }
  if(i===0){
    act(()=>{ext=!ext; tapAt=null},true);
    notice(ext?'External · 24 PPQN':'Internal clock');
  } else if (i===1){
    const wasPlaying=t.running;
    act(()=>{
      draft=ratioDraft=null;
      t.rewind(); history=[]; lit.fill(-Infinity); extraLit.fill(-Infinity);
      if(wasPlaying){
        monitorOutput?.stop();
        t.start(edge);
        monitorOutput?.start();
      }
    });
    notice('Reset · 01 / 01 / 1');
  } else if(i===2){
    extraLit.fill(-Infinity); run(); notice(t.running?'Run gate high':'Run gate low');
  } else if(i===3){
    const at=performance.now(),dt=at-tapAt;
    if(tapAt!==null && dt>=250 && dt<=1500) {
      act(()=>{draft=null;t.arm(60000/dt,when,bars)},true);
      notice('Tap · '+t.goal.toFixed(1)+' BPM');
    }else notice('Tap again');
    tapAt=at;
  } else {
    armDelta(i===4?-1:1);
    notice((i===4?'−1':'+1')+' · '+t.goal.toFixed(1)+' BPM');
  }
}
gateButtons.forEach((b,i)=>inputs[i].onclick=b.onclick=()=>trigger(i));
extBpm.oninput=()=>act(lockTempo,true);
volts.forEach((v,i)=>{
  inputs[i+6].onclick=()=>{if(v.disabled)return;v.focus();notice(['Tempo','Pattern length','Ramp length'][i]+' CV')};
  v.oninput=()=>{
    if(v.disabled)return;
    const value=Number(v.value), slot=Math.min(5,Math.floor(value*.6));
    act(()=>{
      if(i===0){draft=null;t.arm(40+20*value,when,bars)}
      if(i===1)t.setLength(LENGTHS[slot]);
      if(i===2)bars=DURATIONS[slot];
    },true);
    notice(v.getAttribute('aria-label').split(' ')[0]+' · '+value.toFixed(2)+' V');
  };
});
