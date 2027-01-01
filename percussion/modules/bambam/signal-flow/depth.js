// Expanded maps. A column is a series connection. Forks are parallel branches,
// with the rail at the top or bottom only where the signal actually splits or sums.
const tabs={map:'Overview',a:'A · Punch',b:'B · Bass',c:'C · Texture',fold:'Fold',grind:'Grind',output:'Output',stereo:'Stereo lab'};
const modes={current:'Mono FX',hold:'Parallel width',twin:'Stereo distortion'};
const types={m:'Mono',side:'Side',lr:'Stereo L/R',ctrl:'Control',detector:'Mono · SAG'};
const wire=()=>'<div class="wire"></div>';
const stem='<div class="stem"></div>';
const series=(...stages)=>stages.filter(Boolean).join(wire());
function parallel(columns,fan=true,join=true){
 return (fan?stem:'')+'<div style="--n:'+columns.length+'" class="fork '+(fan?'fan ':'')+(join?'join ':'')+(columns.length===3?'three':'')+'">'+
 columns.map(c=>'<div class="column">'+(fan?wire():'')+c+(join?stem:'')+'</div>').join('')+'</div>'+(join?wire():'');
}
function card(type,id,title,note,on=true,badge=''){
 return '<button class="stage '+type+(on?'':' idle')+'" data-id="'+id+'" aria-pressed="'+(current===id)+'"><small>'+
  esc((badge||types[type])+(on?'':' · idle'))+'</small><b>'+esc(title)+'</b><span>'+esc(note)+'</span></button>';
}
const intro=(part,title,body)=>'<div class="overline">'+esc(part)+'</div><h2>'+esc(title)+'</h2><p>'+esc(body)+'</p>';
const flow=s=>'<div class="flow">'+s+'</div>';
const info=(title,...paras)=>'<details><summary>'+esc(title)+'</summary>'+paras.map(s=>'<p>'+esc(s)+'</p>').join('')+'</details>';
const links=(...ids)=>'<div class="links-depth">'+ids.map(id=>'<button data-view="'+id+'">'+tabs[id]+' ↗</button>').join('')+'</div>';
function inspectLinks(id){
 const target=/^(src|shape|tap|mix)[012]$/.test(id)?'abc'[+id.at(-1)]:
    ['fold','sag','fjack'].includes(id)?'fold':['grind','sagG','gjack'].includes(id)?'grind':
    ['sub','dry','spread','widen','local'].includes(id)?'abc'[lane]:'output';
 return links(...[target,'stereo','map'].filter(k=>k!==view));
}
function voiceMap(i,state){
 const l=letters[i],k='abc'[i],v=state.voices[i],on=!!(routes[i].level&&routes[i].on);
 const src='src'+i,shape='shape'+i,mix='mix'+i;
 const get=key=>value(i+key),param=j=>value(k+j);
 const b=i===1,c=i===2;
 const timing=[
   'Pitch '+param(0)+' + Sweep '+param(1)+' falling over '+param(2)+', plus a fixed 1.3 ms snap.',
   'Gap '+param(1)+' → '+param(0)+' · '+value('1+slide')+'. The clean sine follows the same pitch and envelope.',
   'Delay '+param(2)+' → Ring '+param(0)+'. Metal and noise start together. Noise can fade in separately.'
 ][i];
 const scan=c?'':get('scan.start').startsWith('Frame ')?get('shape')+' · scan its own frames':
   get('scan.mode')==='Hold'&&number(i+'scan.start')===0?get('shape'):get('shape')+' → '+get('scan.target');
 const air=c&&v.air;
 const source=c?({Twin:'Partial ratios 1, 1.467',Bell:'Partial ratios 1, 2.01, 3.76',Plate:'Partial ratios 1, 1.59, 2.71',Spring:'Partial ratios 1, 1.071, 2.49','Square 6':'Six-oscillator TR-808 metallic square cluster','Clang FM':'Two-operator inharmonic metallic FM'})[get('shape')]:
   scan+' · '+get('scan.mode')+' from '+get('scan.start')+(get('scan.mode')==='Hold'?'':' to '+get('scan.end')+' in '+get('scan.time'));
 const start=series(card('ctrl',src,b?'Trigger → Gap → pitch':c?'Trigger → Delay':'Trigger → pitch sweep',timing,on),
   c&&card('ctrl',src,'Variation '+get('vary'),'Each new hit can change strike level, pitch, noise grain, burst timing and decay. The clock stays fixed.',on&&!!number('2vary')),
   c&&card('ctrl',src,'Bend '+get('bend'),'Exponential pitch sweep into Ring at the strike. Tuned noise follows the sweep.',on&&!!number('2bend')),
   card('m',src,c?get('shape')+' resonators':'Wavetable per head',source,on&&!v.noiseOnly),
   card('m',shape,'Stack '+get('stack')+' · Pre-fold '+get('fold'),(v.stack?get('count')+' heads at up to '+get('cents'):'Centre head only')+'. Pre-fold acts per head before summing.',on&&!v.noiseOnly));
 const noise=c&&series(card(air?'lr':'m',src,get('color')+' noise · '+param(1),'Seeded burst. This source is independent of the pitched Brown Noise table.',on&&!!number('c1')),
   card(air?'lr':'m',src,'Air side '+get('noiseSide'),'Two seeded noise streams form a centre and a difference. Air side also widens Comb and Burst.',on&&air),
   card('ctrl',shape,'Noise envelope','Attack '+value('2+attack')+' · Curve '+value('2+curve')+' · Tail '+value('2+tail')+' · Rattle '+value('2+rattle'),on&&!!number('c1')));
 const amp='Decay '+param(3)+' · '+(b?'Attack '+param(2):c?'Metal '+value('2+metal')+' · Close '+value('2+closeat')+' · Choke '+value('2+choke'):'0.28 ms attack');
 const clip='Drive '+get('drive')+' · '+get('clip');
 const anchor=b&&value('1anchor')==='On';
 const mid=series(card('m',shape,'Centre sum m',c?'Normalised resonators × metal mix + the noise centre.':'Normalised sum of all heads. Pan does not change m.',on),
   card('m',shape,clip+' → Level '+param(4),'Envelope × drive(m). '+amp+'.',on),
   b?card('m',shape,'Formants '+value('1+formant'),number('1+formant')?'Two tracking bands → soft clip → blend with centre.':'Bypassed. B keeps its shaped centre.',on):'');
 const diff=series(card('side','spread','Spread '+get('pan')+(air?' + Air side':'')+' → p','Signed pan weights on the extra heads.'+(air?' Add the independent noise difference before Drive.':''),on&&(air||v.stack&&!!number(i+'pan'))),
   card('side',shape,air?'Stack + noise difference U':'Unison difference U','½ [drive(m + p) − drive(m − p)] × envelope × Level. '+(b?'Skips formants and Clean Sub.':'Uses the same Drive curve as the centre.'),on&&(air||v.stack&&!!number(i+'pan'))));
 const sculpt=c?series(
   card(air?'lr':'m',shape,'Burst '+get('burst'),'Multi-hit clap, flam and ratchet strikes before the tail. Air side adds L/R spread.',on&&!!number('2burst')),
   card(air?'lr':'m',shape,'Comb '+get('comb')+' · Damp '+get('combDamp'),'Tuned feedback resonator pitched at Ring. Positive builds steel; negative builds hollow pipes.',on&&!!number('2comb')),
   card(air?'lr':'m',shape,'Filter '+get('filterType')+' · '+get('cutoff'),'Whole-C resonant SVF · Res '+get('qRes')+' · Env '+get('envAmt')+' · '+get('envTime')+'.',on&&get('filterType')!=='Off'),
   card(air?'lr':'m',shape,'Crush '+get('crush'),'Sample-rate decimation before Drive, with bit-step grit above 50%.',on&&!!number('2crush'))
 )+wire():'';
 const sourcePair=parallel([mid,diff],true,false);
 const drySource=anchor?'V = sine + HP₂(HP₁(B − sine)). Both high-pass stages run at 155 Hz.':'V = '+l+' centre after local processing.';
 const phaseBranch=series(card('m','widen','Copy of V before Dry','Two 150 Hz high-pass sections → all-pass at 250, 700, 2k and 5.6k Hz.',v.widen),
   card('side','widen','Side Drive '+get('sideDrive')+' → Widen '+get('widen'),'Shape the phase copy, scale it, then apply Dry '+percent(v.dry)+'%.',v.widen));
 return intro('64 HP / mono FX · '+(on?'voice on':'voice silent'),tabs[k], 'Follow the two sums separately. The centre feeds the jack, dry copy and effects. Spread has its own difference signal.')+
   flow((c?parallel([start,noise],false,true):start+wire())+sculpt+card('m',src,c?'Metal + air · split the sums':'Split the stack into two sums',air?'The independent noise stream also feeds p.':'Each head contributes to m. With Air side off, only extra heads can contribute to p.',on)+
   sourcePair+'<div class="branchLabel">From the mono centre · three parallel taps</div>'+
   parallel([card('m','tap'+i,l+' OUT','Before Dry and FX'+(b?' and before Clean Sub.':'.'),on),
     card('m',mix,'Fold '+gains(i)[1]+'%','Mono send to F.',!!gains(i)[1]),
     card('m',mix,'Grind '+gains(i)[2]+'%','Mono send to G.',!!gains(i)[2])],false,false)+
   '<div class="branchLabel">Dry copy V · from the same centre</div>'+
   card('m',b?'sub':'dry','Voice copy V',drySource,on)+parallel([
    card('m',mix,'Dry '+percent(v.dry)+'% → Mid',anchor?'Mid adds 0.84 × (Sub Level − Dry) × sine. Sub Level '+value('1subLevel')+'.':'Voice coefficient × Dry × V.',!!v.dry||on&&anchor&&number('1subLevel')),
    phaseBranch],true,false)+
   '<div class="branchLabel">Separate path · from U above</div>'+
   card('side','local','U × Dry '+percent(v.dry)+'% → Side','The voice coefficient scales both local paths. U skips Side Drive and Widen.',v.spread))+
   info('Inside the voice · gains, envelopes and saturation',
     'The voice coefficient is '+['0.93','0.84','0.52'][i]+' on Dry and both local Side paths. Sends use their own gains. Dry / Dist and Fold / Grind keep both sides at full gain at noon. FX off restores the dry route. ON off mutes the voice.',
     'Extra heads start at fixed phase offsets. Each weighs 0.008 × Stack in percent. Within a pair, the two pitch offsets have opposite signs. Spread alternates the pan direction between pairs. Normalisation divides by √(1 + number of extras × weight²). Spread scales signed pan weights and never moves the centre head.',
     'At Drive zero, '+['A uses tanh(2.4x).','B passes the input.','C uses tanh(1.7x).'][i]+' Drive blends toward hard clip, asymmetric diode, gated fuzz or warm saturation with a square-root blend.',
     b?'With Glide or Legato the four-beat audition changes pitch at 1 and 2.5 beats after trigger. Glide restarts the envelope, Legato maintains it. Formants morph through U, O, A, E and I after Level.':
     c?'Noise colour is Tuned band-pass, White low-pass, Pink octave poles or Brown leaky integration. Metal and air have independent envelope weights before the shared Drive. Close attenuates both. At 100% noise both Air side and Widen can still create local width.':
     'Pitch Decay controls the exponential sweep. Decay controls amplitude. Hold freezes Position, a one-way scan stops at End and Return scans back.')+links('fold','grind','output','stereo');
}
function lever(k,title,choices){
 return '<label>'+title+'<select data-switch="'+k+'">'+choices.map(t=>'<option'+(value(k)===t?' selected':'')+'>'+t+'</option>').join('')+'</select></label>';
}
function detector(f,active){
 const id=f?'sag':'sagG',name=f?'F · '+value('@sagRoute'):'G · fixed input';
 const sag=number('0+sag'),zero=!sag;
 const noBoost=f&&value('@sagRoute')==='Band'&&value('@fonderie')==='Fonderie'&&!number('r4');
 const msg=zero?'0% · bypass':noBoost?'Heat is zero. The Bite boost is silent.':(sag<0?'Choke ':'Lift ')+value('0+sag')+' · '+value('0+sagUs');
 return card('detector',id,'SAG '+name,msg,!!(active&&sag&&!noBoost));
}
function effectMap(f,state){
 const id=f?'fold':'grind',active=f?state.f:state.g,key=f?'@fonderie':'@splitGrind',mode=value(key),alt=mode!=='Classic',name=f?'F':'G';
 const knob=j=>value((f?alt?'r':'f':alt?'h':'g')+j);
 const position=value('@sagRoute'),level=value(f?'f5':'g5');
 const part=(title,note)=>card('m',id,title,note,active);
 const input=part(name+' · Sum of mono sends',state.mix.map((g,i)=>letters[i]+' '+percent(g[f?1:2])+'%').join('   +   '));
 const controls='<div class="switches">'+lever(key,tabs[id],['Classic',f?'Fonderie':'Split'])+(f?lever('@sagRoute','SAG F',['Pre','Post','Band']):'')+'</div>';
 let chain,foot;
 if(f){
   const [,boost,q,hz]=driveProfiles.find(([profile])=>profile===value('@profile'));
   const shape=alt?part('Fonderie · Fold '+knob(0)+' → ramp','Four alternating thresholds · Motion '+knob(2)+' · Slope '+knob(1)+'. The largest weighted envelope supplies pitch, age and level.'):
     part('Classic · Fold '+knob(0)+' → reflection','Bias '+knob(2)+' before folding, removed after. Motion '+knob(1)+' moves three threshold pairs.');
   const boostBranch=series(part((alt?'Bite ':'Focus ')+knob(3),'Band-pass · Q '+(alt?q:2.1)),position==='Band'?detector(true,active):'',
     part('Emphasis '+(alt?'+'+(boost*Math.min(1,number('r4')/6)).toFixed(1)+' dB':'× 3.6'),alt?'Band gain = linear boost − 1. Heat brings it in over 0–6 dB.':'Only the resonant component is boosted.'));
   const post=alt?series(part('Heat '+knob(4)+' → tanh','Clip the sum, then apply Bite Cut '+value('r5')+' with a second band-pass.'),
     part('Second tanh · '+Math.round(Math.max(0,Math.min(1,(number('r4')-12)/6))*100)+'%','Crossfade from 12 to 18 dB Heat → '+value('@profile')+' low-pass '+hz+' Hz.')):
     part('Drive '+knob(4)+' → tanh','Soft clip → 6.8 kHz low-pass.');
   chain=series(input,position==='Pre'?detector(true,active):'',shape,position==='Post'?detector(true,active):'')+
     parallel([part('Broadband branch','Pass straight to the summing point.'),boostBranch])+
     series(part('Recombine','Broadband + emphasis band.'),post);
   foot=alt?'The largest of the three send-weighted envelopes controls the ramp. Thresholds start at 0.35, 1.3, 2.2 and 3.1, with alternating motion. Each sample moves by at most 2 × Slope × pitch / 192000. Fold fades the ramp in from 0 to 8%.':
    'Classic scales input by 0.5 + 0.075 × Fold, offsets by 0.005 × Bias and reflects at ±(1 + 0.32m), ±(3 − 0.60m), ±(5 + 0.70m). Motion m follows the B window if B feeds F, otherwise the A/C window. Drive gain is 0.65 + 0.058 × Drive.';
 }else{
   chain=series(input,detector(false,active));
   if(alt){
     chain+=wire()+part('52 Hz high-pass → Split '+knob(1),'One-pole low-pass creates the body. Upper band = input after high-pass − body. Push '+knob(0)+' drives both.')+
       parallel([part('Body '+knob(2),'Low band → tanh → asymmetric weighting.'),part('Teeth '+knob(3),'Residual → tanh → blend with sine fold.')])+
       part('Recombine','Weighted Body + 0.83 × Teeth → Tone '+knob(4)+' low-pass.');
     foot='Push gain is 10^(0.014 × Push). With Body b and Teeth t scaled to 0–1, the low tanh input is scaled by 0.5 + 1.5b, the residual by 1 + 2t. Body adds a quadratic term. Only Teeth folds.';
   }else{
     chain+=wire()+part('Rectify '+knob(1)+' → 82 Hz high-pass','Blend original with its absolute value before removing lows.')+
       parallel([part('Broadband branch','Keep the high-passed signal.'),part('Peak '+knob(2)+' · Res '+knob(3),'Band-pass × 4.4 · Q '+(.65+.082*parseFloat(knob(3))).toFixed(2))])+
       series(part('Recombine → Push '+knob(0),'Scale the sum, then hard clip at ±1.'),part('Tone '+knob(4),'Low-pass after clipping.'));
     foot='Classic scales the recombined signal by 0.85 + 0.077 × Push. Rectify creates octave content. Peak and Res set the frequency and Q before clipping.';
   }
 }
 const tail=part('2 × HP '+(f?120:145)+' Hz → '+tabs[id]+' Level '+level,'Return gain = '+(f?'0.0088':'0.0075')+' × Level in percent.');
 return intro('64 HP / mono FX · '+(active?'active bus':'idle bus'),tabs[id]+' · '+mode,f?'One movable SAG stage. Band puts it inside the emphasis branch only.':'SAG G stays ahead of both Grind circuits. Fold’s position switch has no effect here.')+controls+
   flow(chain+wire()+tail+parallel([card('m',f?'fjack':'gjack',name+' OUT · mono','Proposed post-Level tap.',active),card('m','wet','F + G → Mid and FX Detune','The two returns add in parallel.',active)],true,false))+
   info('Inside SAG · amount, release and memory',
     'F and G have separate peak and envelope states, reset per render. The shared controls are '+value('0+sag')+' and '+value('0+sagUs')+'. Zero amount bypasses both. Each detector sees only its own signal at the position shown.',
     'The absolute peak holds for two seconds then decays toward the input. The envelope rises immediately and follows decreases with the Time setting. Positive SAG raises low-level material relative to that held peak. Negative SAG attenuates the tail below one quarter of the peak.',
     'For a signed fraction a and peak P (floor 0.0001), positive gain is 1 + a × (clamp(P / envelope, 1, ceiling) − 1), with ceiling 2^(4 + 2 × max(1,a)). Negative gain is max(0, 1 + a × (1 − min(1, 4 × envelope / P)²)).')+
   info('Inside '+mode+' '+tabs[id],foot,'The switches here follow the player’s paired knob positions. Changing modes leaves the physical angles and the output Level in place.')+links(f?'grind':'fold','output','stereo');
}
function outputMap(state){
 const phase=card('side','widen','Widen × Dry','Per voice, 150 Hz high-pass pair → four all-pass stages → Side Drive → Widen. Sum weighted copies.',state.widen);
 const stack=card('side','spread',state.voices[2].air?'Spread + Air side × Dry':'Spread × Dry','Sum weighted differences U. The read position compensates 600 samples, fading in over 2.5 ms.',state.spread);
 const shift=series(card('m','wet','FX = F + G','Tap after return levels, before the final mix.',state.wet),
    card('side','detune','FX Detune '+value('s1'),'0.60 × (down − up). Offset = larger of 8 ms or 1.2% of the render. Even 0 ct can widen.',state.wet));
 const mid=series(card('m','mid','Mid = weighted Dry + B correction + F + G','Coefficients A 0.93, B 0.84, C 0.52. With Clean Sub, B correction is 0.84 × (Sub Level − Dry gain) × sine.'),
   card('m','mid','DC cut 14 Hz → LP pair 15.8 kHz','Decimate 4:1 → clamp ±2.36 → pad × 0.40 and 4 ms end fade.'));
 const side=series(card('side','width','Side sum → 6 ms tail fade','Spread + Widen + FX difference. LP pairs at 15.8 kHz, 4:1 decimation and × 0.40 on each source before the time shifts.',state.spread||state.widen||state.wet),
   card('side','width','1,201-tap high-pass → headroom trim → Width '+value('s0'),'Stopband through 240 Hz, transition midpoint 400 Hz. One trim protects both outputs.',state.side));
 return intro('64 HP / mono FX · 192 → 48 kHz','Mid / Side → stereo','The two branches are single signals. Only the decoder produces the main left and right channels.')+
   flow('<div class="branchLabel">Centre branch</div>'+mid+'<div class="branchLabel">Three independent sources of Side</div>'+parallel([stack,phase,shift],false,true)+side+
    '<div class="branchLabel">Decode both branches</div>'+
    parallel([card('m','mid','Mid M','The mono mix.'),card('side','width','Side S','Filtered difference × trim × Width.',state.side)],false,true)+
    card('lr','out','L = M + S     /     R = M − S','Average L and R to recover M. With Width at zero both outputs equal M. Hardware plan for L/M alone is Mid.'))+
   info('Travel · live 64 HP loop',
    'Travel reads the current Dry, Fold and Grind signals. Balance moves the dry kick and returns together, delayed or opposed. Scissors crosses the returns separately. The source taps follow knob edits.',
    'Only the change in Side passes through the phrase fades, Depth, Width and a second copy of the 1,201-tap filter. It adds to L and subtracts from R. Mid, the five mono taps and the stored patch stay unchanged. Mono checks the sum while Travel runs. The static examples below describe the kick with Travel idle.')+
   info('Timing, bass and real-time implementation',
    'The browser builds the whole hit. The symmetric Side filter has 600 samples (12.5 ms) of group delay. Widen and FX follow that delay. Spread reads ahead by 600 samples before filtering. The side sources end 1,201 samples early so the filter response fits inside the hit.',
    'Each Widen circuit high-passes its voice at 150 Hz (Q 0.5412 and 1.3066), then passes it through four all-pass stages. With fractional Side Drive d and Widen w, its output is 0.65w × [(1 − d)x + d × tanh((1 + 9d)x)]. This does not saturate Spread.',
    'FX reads the combined return at i / r and (i − offset) × r with linear interpolation, where r = 2^(cents / 1200). The common Side trim is the smallest of 1 and (0.98 − |Mid|) / |filtered Side| across the hit, ignoring zeros.',
    'This timing describes the browser engine. Teensy uses a streaming approximation, including a different Side filter and alignment. The stereo sends are live in the 64 HP player. Parallel width remains a listening experiment.')+links('b','fold','grind','stereo');
}
const lab=()=>view==='stereo',twin=()=>lab()&&experiment==='twin',held=()=>lab()&&experiment==='hold';
function describe(id){
 const n=nodes[id];
 if(!lab()||experiment==='current')return n;
 const note=held()?'Parallel width keeps the mono sends intact. Both local Side contributions now follow the maximum of the three route gains.':
   'Stereo distortion feeds each bus with the sum of weighted voice pairs. Left and right have independent processing. Local Side still follows Dry. The two wet returns also yield a difference. The comparison uses 100% FX Side per voice and 0% SAG Link.';
 const changed={
   local:held()?'Local Side × route trim':'Local Side × Dry',
   wet:twin()?'Stereo returns':'Mono returns',
   mid:twin()?'Average of the two mixes':'Unchanged Mid',
   fold:twin()?'Fold · two channels':'Fold · mono',
   grind:twin()?'Grind · two channels':'Grind · mono',
   out:'Stereo output',width:'Width · bass protection',widen:'Widen · phase',spread:'Spread · stack',
   sag:'SAG · Fold',sagG:'SAG · Grind',detune:'FX Detune'
 };
 if(['fjack','gjack','insert','tap0','tap1','tap2'].includes(id)){
   return {...n,part:'64 HP / proposed hardware',tip:'The stereo listening experiment does not simulate sockets. A mono average per return would keep the current panel.'};
 }
 if(id==='stereoFX'&&twin())return {...n,part:'Stereo lab / Stereo FX on',text:note,
   tip:'Press Side twice in the player. E1–3 scale A, B and C independently. E4 blends independent SAG gains toward the gain from the louder channel of each bus. The two buses never share a detector.'};
 if(!changed[id]&&!id.startsWith('mix'))return n;
 const tip=twin()?'The listening study models no separate output sockets. Width zero removes Side, but any change to the averaged centre remains.':'Sub Level still adjusts the centre only. The mono sum is identical to Mono FX.';
 const extra={
   sag:' Each Fold chain has one movable detector.',
   sagG:' Each Grind chain keeps SAG ahead of rectification or the band split.',
   spread:' The unison difference U comes from the signed pan weights of the extra heads.',
   widen:' W is high-passed, phase-shifted and driven before its Widen gain.',
   detune:' FX Detune reads the wet average in stereo distortion and the mono sum otherwise.',
   width:' The 240 Hz stopband still applies to all Side sources.'
 };
 return {...n,title:changed[id]||n.title,part:'Stereo lab / '+modes[experiment],text:note+(extra[id]||''),tip};
}
function studyReadout(){
 const data=study[patch],original=patches[patch],matches=routes.every((r,i)=>r.balance===original.routes[i].balance&&r.mix===original.routes[i].mix);
 const full=data.wet&&routes.every((r,i)=>r.balance===original.routes[i].balance&&r.mix===(i===data.lane?100:original.routes[i].mix));
 const sameSwitches=['@sagRoute','@splitGrind','@fonderie'].every(k=>value(k)===original.values[index[k]]);
 const result=sameSwitches&&(full?data.wet:matches?data.factory:null);
 const db=v=>v.toFixed(2)+' dB';
 const href='bambam-stereo.html?audio=phone'+(data.wet&&result?'&amp;patch='+(patch+1)+'&amp;route='+experiment+'&amp;balance='+(full?'wet':'factory'):'');
 const live='bambam-widths.html?stereo=1'+(full?'&amp;wet='+letters[data.lane]:'')+'#'+original.slug;
 const listenLink=original.compare?'<a class="live" href="bambam-widths.html#compare-'+original.slug+'" target="_blank" rel="noopener">Compare SAG Link ↗</a>':
   patch>=128?'<a href="bambam-widths.html?texture=1#'+original.slug+'" target="_blank" rel="noopener">Play Texture ↗</a>':'';
 const buttons='<div class="study-links">'+listenLink+'<button data-case="factory">Factory</button>'+
   (data.wet?'<button data-case="wet">'+letters[data.lane]+' full Dist</button>':'<button data-case="example">Try Chromium at full Dist</button>')+
   '<a href="'+href+'" target="_blank" rel="noopener">'+(data.wet&&result?'Hear this setting':'Listen to six examples')+' ↗</a>'+
   (result&&twin()?'<a class="live" href="'+live+'" target="_blank" rel="noopener">Play &amp; edit Stereo FX ↗</a>':'')+'</div>';
 if(!result)return '<div class="readings"><p>Routing preview only. Restore a measured balance for the comparison.</p>'+buttons+'</div>';
 const table='<table><thead><tr><th>One hit · '+(full?letters[data.lane]+' full Dist':'factory')+'</th><th>Side / Mid</th><th>Mid change</th></tr></thead><tbody>'+
  Object.keys(modes).map((k,i)=>{
   const [ratio,delta]=result[i];
   return '<tr class="'+(k===experiment?'chosen':'')+'"><th>'+modes[k]+'</th><td>'+(ratio==null?'Silent':db(ratio))+'</td><td>'+(i===0?'Reference':delta==null?'Identical':db(delta))+'</td></tr>';
  }).join('')+'</tbody></table>';
 return '<div class="readings">'+table+'<p>Side / Mid compares RMS levels. Mid change measures the difference waveform relative to Mono FX Mid. A larger difference means more of the waveform changed.</p>'+buttons+'</div>';
}
function stereoMap(state){
 const dual=twin(),keep=held(),sag=number('0+sag')!==0;
 const {voices,mix,f,g,wet}=state;
 const gainsAt=i=>keep?Math.max(...mix[i]):mix[i][0];
 const gainsText=voices.map((_,i)=>letters[i]+' '+percent(gainsAt(i))+'%').join(' · ');
 const spreadAt=i=>voices[i].air||voices[i].stack&&number(i+'pan')>0;
 const localActive=voices.some((v,i)=>gainsAt(i)&&(spreadAt(i)||number(i+'widen')));
 const stereoInput=voices.some((v,i)=>(mix[i][1]&&f||mix[i][2]&&g)&&(spreadAt(i)||number(i+'widen')));
 const enabled=stereoInput&&dual;
 const heading=keep?'Keep local width parallel to the effects':dual?'Move width into the distortion sends':'Build Side around a mono centre';
 const note=keep?'The dry centre still fades out. Spread and Widen keep their route trim all the way to full Dist.':dual?'Each voice feeds L/R pairs into Fold and Grind. Nonlinear processing can change the centre even at Width zero.':'The dry gain controls Spread and Widen. At full Dist only the combined FX return can create width for that voice.';
 const options='<div class="options">'+Object.entries(modes).map(([k,v])=>'<button data-experiment="'+k+'" aria-pressed="'+(experiment===k)+'">'+v+'</button>').join('')+'</div>';
 const voice=card('m','dry','A / B / C · mono centres','Each voice splits before Dry / Dist. B feeds the sends after any formants and before Clean Sub.');
 const input=dual?series(card('side','stereoFX','FX Side × (U + W) per voice','E1–3 scale the pre-Dry stack difference + phase copy. B takes W before Clean Sub. The comparison uses 100% on all three.',enabled),
   card('lr','wet','Centre ± FX Side × (U + W)','Weight each pair by its Fold and Grind send gains. '+(enabled?'The two processors receive L/R buses.':'Without an active local source in the sends, L and R coincide.'),wet)):
   card('m','wet','Mono sends × 3','Each centre has separate Fold and Grind gains. Both sends exclude U and W.',wet);
 const fx=(isF,active)=>{
   const mode=value(isF?'@fonderie':'@splitGrind'),letter=isF?'F':'G';
   const order=isF?'SAG F · '+value('@sagRoute'):'SAG G · input';
   return card(dual?'lr':'m',isF?'fold':'grind',letter+' · '+mode,order+(sag?' '+value('0+sag'):' bypass')+' · Level '+value(isF?'f5':'g5'),active);
 };
 const returns=dual?series(card('lr','wet','Wet L = Fₗ + Gₗ    /    Wet R = Fᵣ + Gᵣ','Each channel has its own distortion. The return knobs control both channels together.',wet),
   card('side','wet','New Side source · ½ (Wet L − Wet R)','Join local Widen before the final Side filter. FX Detune still reads the average wet tap.',enabled)):
   card('m','wet','F + G · mono','One return of each type. Same mono blend as the 64 HP instrument.',wet);
 const link=card('ctrl','stereoFX','SAG Link '+value('@sagLink')+' · Side ×2 E4','0% uses independent gains. 100% uses the larger instantaneous absolute input to drive one gain for the pair. Between them, blend the gains. Each bus has its own link detector.',sag&&wet);
 const effects=(dual?link+'<div class="branchLabel">Audio · stereo sends</div>':'')+input+parallel([fx(true,f),fx(false,g)])+returns;
 const middle=dual?'Average both completed centre passes after filtering, clamping, pad and fade.':'Dry + B correction + mono F + G. The centre is identical to Mono FX.';
 const side='Local U and W + FX Detune from '+(dual?'the average wet tap + the wet half-difference.':'the mono return sum.');
 const integration=keep?'Use the largest active gain of Dry, Fold and Grind for both local Side paths. Keep those generators running when Dry reaches zero. The mono effects, detectors and jacks stay as designed.':
  dual?'On the 64 HP panel, switch FX from Mono to Stereo. Press Side twice for A / B / C FX Side and SAG Link. The five individual sockets remain mono in the proposed hardware.':
  'Use the fourth lever between SAG and Time to switch between Mono and Stereo FX.';
 return intro('Stereo lab / '+(keep?'offline experiment':dual?'Stereo FX on':'Stereo FX off'),heading,note)+options+studyReadout()+
  flow(voice+'<div class="branchLabel">Direct path · two independent branches</div>'+
   parallel([card('m','dry','Dry centres × Dry','Add the separate clean sine correction to Mid.'),
    card('side','local','Local (U + W) × '+(keep?'route trim':'Dry'),gainsText+'. U = Spread and C Air side, W = phase copy after Side Drive. B uses its dry copy after optional Clean Sub.',localActive)],false,false)+
   '<div class="branchLabel">Effect path · from the original voice centres</div>'+effects+
   '<div class="branchLabel">Combine direct and effect paths</div>'+
   parallel([card('m','mid','Mid M',middle),card('side','width','Side S',side+' Bass cut → trim → Width '+value('s0')+'.',!!number('s0')&&(localActive||wet))],false,true)+
   card('lr','out','L = M + S    /    R = M − S','The final high-pass protects bass in Side. '+(dual?'It cannot undo changes to Mid.':'Averaging left and right recovers the original centre.')))+
  '<p class="plan"><b>Integration</b> · '+esc(integration)+'</p>'+
  info('What changed in the prototype?','Parallel width uses max(Dry, Fold, Grind) for each voice. It never feeds Side into a nonlinear shared processor. Stereo distortion forms independent sends for each channel. The fourth lever selects Mono FX or Stereo FX in the live player. Parallel width is only available in the listening study.',
  'For stereo distortion, keep the direct dry weighting on both U and W. The sends use a separate pre-anchor phase copy. The wet difference enters with the normal Widen timing. The original FX Detune runs on the wet average. The final Side high-pass, headroom trim and Width remain common.',
  'Across the '+patches.length+' factory renders, Parallel width preserved Mid exactly. Stereo distortion changed it on '+study.filter(row=>row.factory[2][1]!=null).length+' patches. Changes to the centre can reach the bass even though the final Side filter still rejects low frequencies.',
  'A real-time build needs a CPU and memory benchmark at maximum stack and both wet buses, gain matching, mono and bass tests, and an explicit policy for mono inserts and F/G outputs. The live player shares the oscillators and envelopes across channels. The comparison checks the independent channels in two passes with Link at zero, then measures each programmed Link value in the player.')+
  links('output','fold','grind');
}
function scaleDrawing(){
 const svg=$('#drawing');
 svg.style.minWidth=zoom?'0':'';
 svg.style.width=zoom?zoom+'%':'';
 $('.scroll').classList.toggle('enlarged',zoom>100);
 $('#fit').textContent=zoom?zoom+'%':'Fit';
 $('#fit').setAttribute('aria-label',zoom===100?'Restore initial size':'Fit diagram');
}
function drawDepth(state){
 const overview=view==='map',i=['a','b','c'].indexOf(view);
 $('.scroll').hidden=$('.zoom').hidden=!overview;
 $('#depth').hidden=overview;
 $('.sheetFoot').hidden=!overview;
 $('.trace').hidden=!overview;
 for(const el of document.querySelectorAll('.tabs [data-view]'))el.setAttribute('aria-pressed',el.dataset.view===view);
 $('#hint').textContent=!lab()&&value('@stereoFX')==='Stereo'?'Stereo FX recalled · See Stereo lab for L/R sends. Other diagrams show the mono reference.':overview?'Mono FX overview · See Stereo lab for L/R sends.':'Select a stage for controls. Changes affect the drawing only.';
 $('#depth').innerHTML=overview?'':i>=0?voiceMap(i,state):lab()?stereoMap(state):view==='output'?outputMap(state):effectMap(view==='fold',state);
}
function goView(next,scroll=true){
 view=next;
 const i=['a','b','c'].indexOf(view);
 if(i>=0)lane=i;
 const id=i>=0?'src'+i:({fold:'fold',grind:'grind',output:'out',stereo:held()?'local':'wet'})[view]||current;
 draw();select(id,'',false,false);
 if(scroll)$('.tabs').scrollIntoView({block:'start'});
}
function wetExample(){
 const data=study[patch];
 if(!data.wet)return;
 lane=data.lane;
 routes[lane].mix=100;values[index[lane+'mix']]='100%';edited=true;
 draw();select(current,'',false,false);
}
function openGuide(){
 const [slot,initial,section,mode,balance]=location.hash.slice(1).split('/');
 view=Object.hasOwn(tabs,section)?section:'map';
 current=Object.hasOwn(nodes,initial)?initial:'widen';
 const i=['a','b','c'].indexOf(view);
 if(i>=0)lane=i;
 load(+slot>0&&+slot<=patches.length&&Number.isInteger(+slot)?+slot-1:16,mode);
 if(lab()&&balance==='wet')wetExample();
}
$('.tabs').onclick=e=>{if(e.target.dataset.view)goView(e.target.dataset.view,false)};
$('#return').onclick=()=>$('.tabs').scrollIntoView({block:'start'});
$('#detail').addEventListener('click',e=>{if(e.target.dataset.view){
 if(current==='stereoFX'&&e.target.dataset.view==='stereo')experiment='twin';
 goView(e.target.dataset.view);
}});
$('#depth').onclick=e=>{
 const b=e.target.closest('button');
 if(!b)return;
 const {id,view:next,experiment:mode,case:which}=b.dataset;
 if(next)goView(next);
 if(id)select(id,'',true);
 if(mode){
   experiment=mode;goView('stereo',false);
   $('#depth [data-experiment="'+mode+'"]').focus({preventScroll:true});
 }
 if(which){
   load(which==='example'?123:patch,experiment);
   if(which!=='factory')wetExample();
   $('#depth [data-case="'+(which==='factory'?'factory':'wet')+'"]').focus({preventScroll:true});
 }
};
$('#depth').onchange=e=>{
 const k=e.target.dataset.switch;
 if(!k)return;
 values[index[k]]=e.target.value;edited=true;
 draw();select(view,'',false,false);
 $('#depth [data-switch="'+k+'"]').focus({preventScroll:true});
};
for(const [id,delta] of [['smaller',-25],['larger',25],['fit',0]]){
 $('#'+id).onclick=()=>{
   const pane=$('.scroll'),ratio=$('#drawing').getBoundingClientRect().width/pane.clientWidth;
   const x=(pane.scrollLeft+pane.clientWidth/2)/ratio;
   zoom=delta?Math.max(100,Math.min(500,Math.round(ratio*4)*25+delta)):zoom===100?0:100;
   scaleDrawing();
   pane.scrollLeft=x*$('#drawing').getBoundingClientRect().width/pane.clientWidth-pane.clientWidth/2;
 };
}
