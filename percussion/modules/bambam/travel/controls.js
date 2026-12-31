const $ = selector => document.querySelector(selector);
const pads=$('.pads'), clock=$('#clock'), plot=$('canvas'), launch=$('#launch');
const cursor=$('#cursor'), beats=[...$('#beats').children], depth=$('#depth');
const kitSelect=$('#kit'), loop=$('#loop'), guide=$('#guide');
const spec={mode:0, bars:1, sync:2, reverse:false, grit:false, club:false, chaos:false, route:0};
let ctx, player=null, kit=data.kits[1], mono=false, starting=false, lastShot=null;
const swatches=['#ffbe61','#82e4d3','#ada4ff','#f59279','#8dc3ff','#f2a0cb','#f2a0cb','#82e4d3','#ada4ff'];
const glyphs=[
  'M2 16H13L17 10H22L28 21H33L40 9H47L53 24H60L68 5H75L83 28H89L95 16H102',
  'M2 16C22 16 22 3 48 3C57 3 47 29 58 29C85 29 79 16 102 16',
  'M2 16C14 16 14 4 25 4S37 28 50 28S62 4 75 4S89 16 102 16',
  'M2 16C40 16 62 3 102 3M2 16C40 16 62 29 102 29',
  'M2 3C49 3 56 16 89 16H102M2 29C49 29 56 16 89 16',
  'M2 16C15 16 22 3 33 3S48 29 59 29S75 3 83 3S92 16 102 16M2 16C15 16 22 29 33 29S48 3 59 3S75 29 83 29S92 16 102 16',
  'M8 16C8 -3 73 -2 89 14S42 34 17 21S49 -3 81 7S82 31 44 29S25 5 54 11S43 26 44 15',
  'M3 2L38 12V20L3 30M101 2L66 12V20L101 30M22 8V24M82 8V24M45 13H59V19H45Z',
  'M4 13V19M12 9V23M20 2V30M28 6V26M36 13V19M43 10V22M50 5V27M56 3V29M62 7V25M67 11V21M72 12V20M77 9V23M82 6V26M87 8V24M92 12V20M97 14V18',
  'M8 16C8 -3 98 -3 98 16S24 31 24 16S84 5 84 16S39 24 39 16S66 13 61 17',
  'M3 11Q28 11 45 26C61 31 52 3 68 3Q84 7 101 17M72 23L101 17 81 4',
  'M3 16H101M11 16C11 1 36 2 52 16S93 31 93 16S68 1 52 16S11 31 11 16',
  'M2 5L32 27L55 5L77 27L98 5M2 27L32 5L55 27L77 5L98 27M17 16L25 29M44 16L50 2M66 16L73 29M88 16L92 2',
  'M7 3V29M23 7V25M36 10V22M46 13V19M58 13V19M68 10V22M81 7V25M97 3V29',
  'M3 16Q13 -6 25 16T42 16T54 16T64 16T72 16T79 16T85 16T91 16T97 16',
  'M9 10Q-2 16 9 22M19 6Q5 16 19 26M30 3Q13 16 30 29M37 16H43L47 4L54 28L60 8L64 16H69M74 3Q91 16 74 29M85 6Q99 16 85 26M95 10Q106 16 95 22',
  'M3 4H24M25 28H41M42 8H55M56 21H69M70 4H80M81 28H88M89 12H95M96 19H102',
  'M2 16L19 3L35 29L51 3L64 29L75 3L85 29L94 3L101 23',
  'M2 16C14 16 12 3 28 3H54C64 3 58 29 69 29H83C96 29 90 16 102 16',
  'M2 16V4H26V28H51V4H77V28H102V16',
  'M2 16V4H30V28H55V4H69V28H81V4H88V28H95V4H102',
  'M2 16C12 16 6 3 15 3S21 16 27 16S33 29 39 29S46 16 52 16S58 3 64 3S71 16 77 16S82 29 90 29S96 16 102 16',
  'M2 16L43 3V29L2 16M60 16L101 3V29L60 16',
  'M2 3V29L43 16L2 3M60 3V29L101 16L60 3',
  'M2 16H9L13 12L17 16H28L32 12L36 16H47L51 12L55 16H68L76 3L94 29L102 16',
  'M2 3L27 29L52 3L77 29L102 3M2 29L27 3L52 29L77 3L102 29',
  'M2 16Q16 -9 29 16T54 16T79 16T102 16M2 16H19Q32 37 44 16T68 16T92 16',
  'M2 16C6 16 6 4 11 4H94C99 4 98 16 102 16'
];
const lengthText = b => (b===.5?'½':b)+(b<=1?' bar':' bars');
const two = n => String(n).padStart(2,'0');
const pressed = (element,yes) => element.setAttribute('aria-pressed',String(yes));
const level = () => depth.value/100;

for(const k of data.kits)kitSelect.add(new Option(k.name,k.i));
kitSelect.value=kit.i;
function selectMode(i) {
  if(player?.current()||waiting)return;
  lastModes[Number(isListener(i))]=i;
  selected.set(currentPage,i);
  if(!listening()||!isListener(i))spec.bars=phrases[i][1];
  spec.mode=i;
  if(widthMove(i))spec.reverse=false;
  refresh();
}
function group(el, choices, select) {
  choices.forEach((value,i)=>{
    const button=document.createElement('button');
    if(el===pads)button.className="pad";
    button.innerHTML=value;
    button.onclick=()=>select(i);
    el.appendChild(button);
  });
}
const listening=()=>isListener(spec.mode);
const routes=$('#routes'),balanceRoutes=$('#balanceRoutes'),pager=$('#pages');
let requested=null, prepared=null, busy=false, waiting=false, geometry=null;
const lastModes=[0,6],selected=new Map();
let currentPage;
function chooseBank(listener,mode=lastModes[Number(listener)]) {
  if(player?.current()||waiting)return;
  const pages=listener?listenerPages:stereoPages;
  const page=pages.find(p=>p.ids.includes(mode));
  if(!page)return;
  if(currentPage===page&&mode===spec.mode)return;
  currentPage=page;
  pager.replaceChildren();
  group(pager,pages.map(p=>p.name),i=>{
    const next=pages[i];
    chooseBank(listener,selected.get(next)??next.ids[0]);
  });
  [...pager.children].forEach((el,i)=>pressed(el,pages[i]===page));
  pads.replaceChildren();
  group(pads,page.ids.map((j,i)=>
    '<span class="num" aria-hidden="true">0'+(i+1)+'</span><svg aria-hidden="true" viewBox="0 0 104 32" style="--accent:'+swatches[j%swatches.length]+'"><path d="'+glyphs[j]+'"/></svg>'+phrases[j][0]
  ),i=>selectMode(page.ids[i]));
  routes.hidden=!listener;
  balanceRoutes.hidden=!isBalance(mode);
  pads.append(routes,balanceRoutes);
  document.body.classList.toggle('routed',page.ids.length<6);
  document.body.classList.toggle('balance',isBalance(mode));
  document.body.classList.toggle('listening',listener);
  $('#numbers').textContent='1–'+page.ids.length;
  pressed($('#stereo'),!listener);
  pressed($('#listenerBank'),listener);
  plot.setAttribute('aria-label',listener?'Head and moving sources beside the left and right ear signals':
    'Planned stereo movement from left through centre to right');
  selectMode(mode);
}
function openLink() {
  const name=location.hash.slice(1).toLowerCase();
  const id=phrases.findIndex(([title])=>title.toLowerCase().replaceAll(' ','-')===name);
  const page=[...stereoPages,...listenerPages].find(p=>p.name.toLowerCase()===name);
  const mode=id>=0?id:page?.ids[0]??(name==='listener'?6:0);
  if(!currentPage&&mode!==0)depth.value=100;
  chooseBank(isListener(mode),mode);
}

// Only one offline context renders at a time. Rapid changes supersede
// earlier jobs. The loop stays on its own uninterrupted audio clock.
function prepare() {
  const key=listening()?[kit.i,spec.mode,spec.bars,spec.grit,spec.chaos].join('/'):'';
  if(key===(requested?.key||''))return;
  requested=key?{key,kit,spec:{...spec}}:null;
  prepared=null;
  $('#failure').hidden=true;
  if(!busy&&requested)buildScene();
}
async function buildScene() {
  busy=true;
  while(requested&&!prepared) {
    const job=requested;
    try {
      const take=await renderRoom(data,job.kit,job.spec,()=>job!==requested);
      if(job!==requested)continue;
      prepared=take;
      if(waiting&&player) {
        waiting=false;
        player.launch({...spec},prepared);
      }
    } catch(e) {
      if(job!==requested)continue;
      console.error(e);
      requested=null;
      waiting=false;
      $('#failure').hidden=false;
    }
  }
  busy=false;
  draw();
  update();
}

const mapWidth=()=>Math.min(plot.clientWidth*.38,plot.clientHeight*1.35);
function drawHead(u) {
  const c=plot.getContext('2d'), w=mapWidth()-6, h=plot.clientHeight;
  const r=Math.min(w,h)*.47, flip=spec.reverse?-1:1;
  c.save();
  c.translate(w*.5,h*.5);
  c.clearRect(-w*.5,-h*.5,w,h);
  c.beginPath();c.rect(-w*.5,-h*.5,w,h);c.clip();
  c.lineWidth=1;
  function circle(x,y,r,colour,fill) {
    c.beginPath();c.arc(x,y,r,0,Math.PI*2);
    if(fill){c.fillStyle=colour;c.fill()}
    else {c.strokeStyle=colour;c.stroke()}
  }
  for(const size of [1,.67,.34])circle(0,0,r*size,'#324b46');
  c.beginPath();c.moveTo(-r,0);c.lineTo(r,0);c.moveTo(0,-r);c.lineTo(0,r);
  c.strokeStyle='#293f3b';c.stroke();
  const {head,yaw,sources}=geometry;
  const [hx,,hz]=head(u);
  const factor=({7:.103,10:.078,15:.15,16:.235})[spec.mode]??.32;
  // Plan view. The nose shows the listener's heading in the room.
  for(const [j,obj] of sources.entries()) {
    const [x,,z]=obj.pos(u);
    if(Math.hypot(x-hx,z-hz)*factor>1.14)continue;
    const colour=['#ffbf59','#73e2c1','#b2a1ff','#ff9e86','#f2a0cb'][j%5];
    if(spec.mode!==7) {
      c.beginPath();
      for(let i=12;i>=0;i--) {
        const [tx,,tz]=obj.pos(clamp(u-i*.0025));
        c.lineTo((tx-hx)*flip*r*factor,(tz-hz)*r*factor);
      }
      c.strokeStyle=colour+'77';c.lineWidth=1.6;c.stroke();
    }
    const gain=obj.level(u);
    if(gain>.01)circle((x-hx)*flip*r*factor,(z-hz)*r*factor,1.9+gain*2,colour,true);
  }
  c.rotate(yaw(u)*flip);
  const size=Math.max(4,r*.10);
  circle(0,0,size,'#edf5e6',true);
  c.beginPath();c.moveTo(-size*.6,-size*.6);c.lineTo(0,-size*1.8);
  c.lineTo(size*.6,-size*.6);c.fill();
  c.restore();
}

function drawRoom(c,w,h) {
  geometry=room(spec,kit);
  drawHead(.25);
  const start=mapWidth()+16, width=w-start-5, b=spec.bars*4;
  const height=h-15;
  c.textBaseline='middle';
  c.font='10px ui-monospace,Menlo,monospace';
  for(let i=0;i<b;i+=b>16?4:1) {
    const x=start+width*i/b;
    c.fillStyle=i%4?'#263c37':'#3e5b54';
    c.fillRect(x,2,1,height);
    if(i%(b>32?16:b>16?8:4)===0) {
      c.fillStyle='#afc6c0';
      c.fillText('B'+(1+i/4),x,h-5);
    }
  }
  for(const ch of [0,1]) {
    const y=height*(.26+.5*ch);
    c.fillStyle=ch?'#73e2c1':'#ffbf59';
    c.fillText(ch?'R':'L',start-14,y);
    c.fillRect(start,y,width,1);
    if(!prepared)continue;
    const m=prepared.mid.getChannelData(0),s=prepared.side.getChannelData(0);
    const dir=(ch===0)!==spec.reverse?1:-1;
    const frames=kit.n*b,step=frames/width;
    const first=prepared.half+Math.round((lastShot?.shift||0)*frames);
    for(let i=0;i<Math.floor(width);i+=2) {
      let peak=0;
      const end=first+Math.min(frames,Math.floor((i+2)*step));
      for(let j=first+Math.floor(i*step);j<end;j+=Math.max(1,Math.floor(step/56)))
        peak=Math.max(peak,Math.abs(m[j]+dir*s[j]));
      const size=peak*height*.46*fadeAt(spec,i/width);
      c.fillRect(start+i,y-size,1.45,2*size);
    }
  }
}

group($('#length'),lengths.map(b=>b===.5?'½':b),i=>{spec.bars=lengths[i];refresh()});
group($('#sync'),rates,i=>{spec.sync=i;refresh()});

const fadeEditor=$('#fadeEditor'),fades=$('#fades');
const presets=[
  ['Off',0,0],['Rise',8,0],['Fall',0,8],['Both',4,4],['Swell',8,8]
];
function setFades(inSteps,outSteps) {
  spec.fadeIn=inSteps/16;
  spec.fadeOut=outSteps/16;
}
const requestedFade=new URLSearchParams(location.search).get('fade');
const initial=presets.find(([name])=>name.toLowerCase()===requestedFade)||presets[0];
setFades(initial[1],initial[2]);

function fadeTime(fraction) {
  const beats=spec.bars*4*fraction;
  if(!beats)return 'Off';
  if(beats%4===0)return lengthText(beats/4);
  const part=['','⅛','¼','⅜','½','⅝','¾','⅞'][beats*8%8];
  return (Math.floor(beats)||'')+part+(beats<=1?' beat':' beats');
}
function drawFades() {
  const {fadeIn,fadeOut,bars}=spec;
  const x=u=>10+460*u;
  const grid=bars>4?bars:bars*4;
  $('#fadeLength').textContent=lengthText(bars);
  $('#fadeGrid').setAttribute('d',Array.from({length:grid+1},(_,i)=>'M'+x(i/grid)+' 10V90').join(''));
  const line=Array.from({length:129},(_,i)=>
    (i?'L':'M')+x(i/128)+' '+(90-80*fadeAt(spec,i/128))).join('');
  $('#fadeFill').setAttribute('d',line+'V90H10Z');
  $('#fadeCurve').setAttribute('d',line);
  $('#fadeMarks').setAttribute('d',[fadeIn,1-fadeOut].filter(t=>t>0&&t<1).map(t=>'M'+x(t)+' 10V90').join(''));
  [...$('#fadePresets').children].forEach((el,i)=>{
    const [,up,down]=presets[i];
    pressed(el,up===fadeIn*16&&down===fadeOut*16);
  });
  for(const [slider,label,fraction] of [[$('#fadeIn'),$('#inTime'),fadeIn],[$('#fadeOut'),$('#outTime'),fadeOut]]) {
    slider.value=fraction*16;
    slider.style.setProperty('--pct',fraction*200+'%');
    label.value=fadeTime(fraction);
    slider.setAttribute('aria-valuetext',label.value);
  }
}
function editFades(up,down) {
  setFades(up,down);
  drawFades();
  refresh();
}
group($('#fadePresets'),presets.map(([name])=>name),i=>editFades(presets[i][1],presets[i][2]));
for(const slider of [$('#fadeIn'),$('#fadeOut')])
  slider.oninput=()=>editFades(+$('#fadeIn').value,+$('#fadeOut').value);
fades.onclick=()=>{drawFades();fadeEditor.showModal()};
$('#fadeDone').onclick=()=>fadeEditor.close();

function draw() {
  const w=plot.clientWidth, h=plot.clientHeight, ratio=Math.min(3,devicePixelRatio);
  plot.width=Math.round(w*ratio);
  plot.height=Math.round(h*ratio);
  const c=plot.getContext('2d');
  c.scale(ratio,ratio);
  if(listening())return drawRoom(c,w,h);
  const left=21,right=w-5,n=right-left,b=spec.bars*4;
  const mid=(h-14)/2, reach=mid-12, steps=Math.ceil(n*2);
  const widthOnly=widthMove(spec.mode);
  const split=splitMove(spec.mode)||isBalance(spec.mode);
  const stroke=(color,lineWidth=1)=>{c.strokeStyle=color;c.lineWidth=lineWidth;c.stroke()};
  const point=(x,y)=>c.lineTo(x,y);
  c.textBaseline='middle';
  c.font='11px ui-monospace,Menlo,monospace';
  c.fillStyle='#92aba4';
  for(let i=-1;i<=1;i++) {
    const y=mid+i*reach;
    c.fillText(['L','C','R'][1+i],1,y);
    c.beginPath();c.moveTo(left,y);point(right,y);
    stroke(i?'#2a403b':'#49615a');
  }
  const span=b>16?4:1;
  for(let i=0;i<b;i+=span) {
    const x=left+n*i/b;
    c.setLineDash(i%4?[2,5]:[]);
    c.beginPath();c.moveTo(x,3);point(x,h-16);stroke(i%4?'#36514b':'#466259');
    c.setLineDash([]);
    if(i%4===0 || b<=8) {
      c.fillStyle=i%4?'#789089':'#afc6c0';
      c.fillText(i%4===0?'B'+(i/4+1):String(i%4+1),x,h-6);
    }
  }
  // Draw the same envelopes heard by the mixer, including a mid-beat start.
  const pan=[],grind=[],upper=[],lower=[];
  const phase=lastShot?.phase||0;
  const d=level();
  for(let j=0;j<=steps;j++) {
    const u=j/steps,m=movement(spec.mode,u,b,phase,kit,spec.route);
    const x=left+u*n;
    const sign=spec.reverse?-1:1;
    const amount=m.amount*d*fadeAt(spec,u);
    const strength=amount*(1-m.collapse);
    const at=mid+sign*m.f*strength*reach*.86;
    const radius=(kit.trim*(1-amount)+strength*m.width)*reach*(widthOnly ? .61 : .24);
    pan.push([x,at]);
    grind.push([x,mid+sign*m.g*strength*reach*.86]);
    upper.push([x,at-radius]);
    lower.push([x,at+radius]);
  }
  const path=points=>{c.beginPath();for(const p of points)point(...p)};
  if(!split) {
    path([...upper,...lower.slice().reverse()]);
    c.fillStyle='#66ddbc26';c.fill();
    for(const edge of [upper,lower]) {
      path(edge);stroke(widthOnly?'#7ce6c5':'#63c7aaad',widthOnly?2:1.2);
    }
  } else {
    path(grind);stroke('#73e2c1',isBalance(spec.mode)&&!spec.route?5:2.2);
  }
  path(pan);stroke(widthOnly?'#efb755aa':'#ffc364',widthOnly?1.2:2.5);
}

function refresh() {
  prepare();
  $('#name').textContent=phrases[spec.mode][0];
  $('#source').textContent=kit.name;
  $('#bpm').textContent=kit.bpm+' BPM';
  $('#quant').textContent=['Immediate','Next beat','Next bar'][spec.sync];
  $('#panKey').textContent=listening()?'Left':isBalance(spec.mode)?'Dry':splitMove(spec.mode)?'Fold':'FX pan';
  $('#widthKey').textContent=listening()?'Right':isBalance(spec.mode)?'FX':splitMove(spec.mode)?'Grind':'Width';
  $('#description').textContent=mono?'Mono check is on. Turn Mono off to hear the stereo movement.':phrases[spec.mode][2];
  $('#pct').value=depth.value+'%';
  depth.style.setProperty('--pct',depth.value+'%');
  $('#loop span').textContent=player?'Stop loop':'Play loop';
  pressed(loop,!!player);
  for(const [parent,key] of [[pads,currentPage.ids.indexOf(spec.mode)],[balanceRoutes,spec.route],[$('#length'),lengths.indexOf(spec.bars)],[$('#sync'),spec.sync]]) {
    [...parent.children].filter(el=>el.tagName==='BUTTON').forEach((el,i)=>pressed(el,i===key));
  }
  pressed(fades,!!(spec.fadeIn||spec.fadeOut));
  fades.title='Fade in '+fadeTime(spec.fadeIn)+' · Fade out '+fadeTime(spec.fadeOut);
  pressed($('#phones'),!spec.club);
  pressed($('#club'),spec.club);
  pressed($('#chaos'),spec.chaos);
  pressed($('#mono'),mono);
  pressed($('#grit'),spec.grit);
  pressed($('#reverse'),spec.reverse);
  $('#reverse').disabled=!!lastShot||waiting||widthMove(spec.mode);
  draw();
  update();
}
function changeLock(run) {
  lastShot=run;
  run=run||waiting;
  document.body.classList.toggle('locked',!!run);
  for(const el of document.querySelectorAll('.pad,.rail button,.routing button,#fades,#grit,#reverse,#kit'))el.disabled=!!run;
  $('#reverse').disabled=!!run||widthMove(spec.mode);
  draw();
}
function put(el,text) {
  if(el.textContent!==text)el.textContent=text;
}
function update() {
  const run=player?.current()||null,now=ctx?.currentTime||0;
  if(run!==lastShot||document.body.classList.contains('locked')!==!!(run||waiting))changeLock(run);
  const beat=player?Math.max(0,player.beatAt(now)):0;
  const tick=Math.floor(beat);
  put(clock,'BAR '+two(1+Math.floor(tick/4)));
  beats.forEach((el,i)=>el.classList.toggle('on',!!player&&i===tick%4));
  const queued=run&&now<run.start;
  const status=waiting?'loading':run?.releasing?'ending':queued?'queued':run?'live':'ready';
  if(launch.dataset.status!==status) {
    launch.dataset.status=$('#state').dataset.status=status;
    put(launch.querySelector('strong'),{ready:'TRAVEL',loading:'CANCEL',queued:'CANCEL',live:'RELEASE',ending:'ENDING'}[status]);
  }
  const building=requested&&!prepared;
  put($('#state'),{ready:building?'Preparing':'Ready',loading:'Preparing',live:'Live',queued:'Queued',ending:'Ending'}[status]);
  const length=lengthText(spec.bars);
  const fraction=run?clamp((now-run.start)/run.duration):0;
  const left=listening()?mapWidth()+16:21;
  const cursorX=left+(plot.clientWidth-left-5)*fraction;
  if(listening()&&run&&!queued)drawHead(clamp(fraction+run.shift));
  cursor.hidden=!run||queued;
  if(!cursor.hidden)cursor.style.left=cursorX+'px';
  const remain=run?Math.ceil(Math.max(0,run.beat-beat)):0;
  const countdown=remain+(remain===1?' beat':' beats');
  const bar=1+Math.floor(fraction*spec.bars);
  const step=spec.bars===.5?'½ bar':'Bar '+bar+' / '+spec.bars;
  const time=run?(queued?'In '+countdown:step):length+' · '+(240*spec.bars/kit.bpm).toFixed(2)+' s';
  put($('#time'),time);
  put($('#progress'),queued?'Bar '+two(Math.floor(run.beat/4)+1)+' · Beat '+(run.beat%4+1):
    run?Math.round(fraction*100)+'%':(mono?'Mono':listening()?(spec.club?'Club':'Headphones')+(spec.grit?' + Grit':''):spec.grit?'Stereo + Grit':'Stereo'));
  const progress=queued?1-clamp((run.beat-beat)/(spec.sync===2?4:1)):fraction;
  $('#meter').style.transform='scaleX('+progress+')';
  const liveHint=run?.releasing||fraction>1-spec.fadeOut?'Fading out':
    fraction<spec.fadeIn?'Fading in':'Return to original';
  put(launch.querySelector('small'),waiting?'Preparing scene':queued?'Starts in '+countdown:run?liveHint:length+' · '+['Now','Next beat','Next bar'][spec.sync]);
  put($('#hint'),waiting?'Travel will launch when the scene is ready. Tap Cancel to stay on the original.':run?queued?'Queued for the next '+(spec.sync===2?'bar':'beat')+'. Cancel to keep the loop unchanged.':'Ride Depth while the movement plays. It ends automatically.':
    player?'Original loop playing. Tap Travel for one pass.':'Start the loop, then tap Travel to fire the effect once.');
}
function frame() {
  if(player)update();
  requestAnimationFrame(frame);
}

function stop() {
  waiting=false;
  player?.stop();
  player=null;
  $('#msg').hidden=true;
  refresh();
}
async function start(fire) {
  if(starting)return;
  starting=true;
  $('#msg').hidden=true;
  try {
    requestBambamPlayback();
    ctx||=new AudioContext({sampleRate:data.rate});
    const time=ctx.currentTime;
    setTimeout(()=>{
      if((starting||player)&&ctx.currentTime===time)$('#msg').hidden=false;
    },1800);
    if(ctx.state!=='running')await ctx.resume();
    player=transport(ctx,data,kit,level(),mono);
    if(fire)fireOnce();
    refresh();
  } catch(e) {
    stop();
    $('#msg').hidden=false;
    console.error(e);
  } finally {starting=false}
}
function fireOnce() {
  if(listening()&&!prepared) {
    waiting=true;
    prepare();
  } else player.launch({...spec},prepared);
}
function cancel() {
  waiting=false;
  player?.release();
  update();
}
function trigger() {
  if(!player)return start(true);
  if(player.current()||waiting)return cancel();
  fireOnce();
  update();
}
[...balanceRoutes.children].forEach((button,i)=>{
  button.onclick=()=>{spec.route=i;refresh()};
});
$('#stereo').onclick=()=>chooseBank(false);
$('#listenerBank').onclick=()=>chooseBank(true);
$('#phones').onclick=()=>{spec.club=false;refresh()};
$('#club').onclick=()=>{spec.club=true;refresh()};
$('#chaos').onclick=()=>{spec.chaos=!spec.chaos;refresh()};
loop.onclick=()=>player?stop():start(false);
launch.onclick=trigger;
kitSelect.onchange=()=>{
  kit=data.kits[kitSelect.selectedIndex];
  if(player){stop();start(false)}
  else refresh();
};
$('#reverse').onclick=()=>{spec.reverse=!spec.reverse;refresh()};
$('#grit').onclick=()=>{spec.grit=!spec.grit;refresh()};
$('#mono').onclick=()=>{mono=!mono;player?.mono(mono);refresh()};
depth.oninput=()=>{player?.depth(level());refresh()};
$('#help').onclick=()=>guide.showModal();
$('#close').onclick=()=>guide.close();
document.addEventListener('keydown',e=>{
  if(guide.open || fadeEditor.open || e.ctrlKey || e.metaKey || e.altKey || e.target===kitSelect)return;
  if(!['Space','KeyT','Escape'].includes(e.code)&&!/^[1-6]$/.test(e.key))return;
  e.preventDefault();
  if(e.repeat)return;
  if(e.code==='Space')loop.click();
  else if(e.code==='KeyT')trigger();
  else if(e.code==='Escape')cancel();
  else if(Number(e.key)<=currentPage.ids.length)selectMode(currentPage.ids[Number(e.key)-1]);
});

// Optional external trigger. No access is requested on page load.
let midi=null;
function note({data:[status,key,value]}) {
  if((status&240)===144 && value>0 && player && !fadeEditor.open && !waiting && !player.current())trigger();
  if((status&240)===176 && key===1) {
    depth.value=Math.round(value*100/127);
    depth.oninput();
  }
}
function connectInputs() {
  for(const port of midi.inputs.values())port.onmidimessage=note;
  $('#midiState').textContent=midi.inputs.size+' inputs · Start the loop, then send a note. CC1 sets Depth.';
}
$('#midiRow').hidden=!navigator.requestMIDIAccess;
$('#midi').onclick=async()=>{
  if(midi) {
    midi.onstatechange=null;
    for(const port of midi.inputs.values())port.onmidimessage=null;
    midi=null;
    $('#midi').textContent='Enable MIDI';
    $('#midiState').textContent='Note on fires Travel. CC1 sets Depth.';
    return;
  }
  try {
    midi=await navigator.requestMIDIAccess();
    midi.onstatechange=connectInputs;
    connectInputs();
    $('#midi').textContent='Disable MIDI';
  }catch{ $('#midiState').textContent='MIDI unavailable. Use T or tap Travel.' }
};
window.addEventListener('pagehide',stop);
new ResizeObserver(draw).observe(plot);
window.addEventListener('hashchange',openLink);
openLink();
frame();
