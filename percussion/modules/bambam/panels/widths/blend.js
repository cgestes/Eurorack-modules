// A balance law for parallel distortion inputs. Preserve the stronger input
// through the centre. Reducing both at noon would also change the clipping.
const blendActive=()=>matrixActive()&&matrixStudy.pattern==='blend';
const blendMemory=new WeakMap();
function splitGain(gain,x){
 return [gain*Math.min(1,(100-x)/50),gain*Math.min(1,x/50)];
}
function balanceOf(a,b){
 return a===b?50:a>b?50*b/a:100-50*a/b;
}
function blendState(patch,i){
 const c=patch.channels[i];
 if(!blendMemory.has(c)){
   const [dry,fold,grind]=c.parkedFX||c.levels.map((v,j)=>[c.direct,patch.send[i],c.grind][j]?v:0);
   const dist=Math.max(fold,grind);
   blendMemory.set(c,{mix:balanceOf(dry,dist),balance:balanceOf(fold,grind),trim:Math.max(dry,dist),fx:!c.parkedFX});
 }
 return blendMemory.get(c);
}
function blendGains({mix,balance,trim,fx}){
 const [dry,dist]=splitGain(trim,fx?mix:0);
 return [dry,...splitGain(dist,balance)].map(v=>Math.round(v*1e8)/1e8);
}
// Keep the player's original signals and switches as the common interchange.
// Merely inspecting a patch leaves muted send memories and the audio untouched.
function applyBlend(i){
 const c=p.channels[i];
 // Freeze the recalled sine gain before the first balance edit. Unedited
 // patches and the earlier dry-switch panels retain their original signal.
 if(i===1&&matrixStudy.voice==='mixer')c.subLevel??=subGain(c);
 c.levels=blendGains(blendState(p,i));
 delete c.parkedFX;
 [c.direct,p.send[i],c.grind]=c.levels.map(Boolean);
}
function blendReadout(i){
 const b=blendState(p,i),[d,f,g]=blendGains(b).map(Math.round);
 return letters[i]+(!p.on[i]?'  MUTED':!b.fx?'  DRY ONLY':'  DRY '+d+'  F '+f+'  G '+g);
}
function blendField(key){
 return key.endsWith('levels.0')?'trim':key.endsWith('mix')?'mix':key.endsWith('balance')?'balance':key.endsWith('fxOn')?'fx':null;
}
const trimHelp='Scale all three paths after the voice. This preserves quieter patches. The two balances stay where you left them.';
function blendLevelHelp(key){
 return 'Set the voice level before the two balances.'+(key==='b4'?' This also scales the clean sub.':'');
}
function blendHelp(c){
 const {key,action,i,j}=c;
 if(action==='route'){
   if(!j)return {name:layers[i]+' · Voice',value:p.on[i]?'On':'Muted',help:'Switch the whole layer on or off. Both mix knobs stay put.'};
   const b=blendState(p,i);
   return {name:letters[i]+' FX',value:b.fx?'On':'Dry',help:
     b.fx&&!b.mix?'FX is enabled, but Dry / Dist is fully dry. Turn it clockwise to feed the processors.':
     'Bypass both sends for this voice and restore its dry sound. Tap again to resume the mix.'};
 }
 if(key&&blendField(key)){
   const n=+key[0],b=blendState(p,n);
   const gains=blendGains(b).map(v=>Math.round(v)+'%');
   return {name:letters[n]+' · '+defs[key].label,value:format(key),help:
     (!p.on[n]?'Voice muted. ':!b.fx?'FX bypassed. ':'')+
     'Dry '+gains[0]+' · Fold '+gains[1]+' · Grind '+gains[2]+'. '+defs[key].tip};
 }
 if(key&&/^[abc]4$/.test(key))return {name:layers['abc'.indexOf(key[0])]+' · level',value:format(key),help:blendLevelHelp(key)};
 if(action==='page'&&i===2)return bank===setupPage?
   {name:'Shape',value:'Setup',help:'Tempo, Profile, Bite Cut and Width. Shift + 4 adjusts FX Detune. Profile and Bite Cut affect Fonderie only.'}:
   {name:'Shape',value:layers[edit],help:'Clip, '+(edit===2?'noise colour':'pre-fold')+', spread and route trim. Shift + 4 selects '+(edit===1?'Clean sub.':'the source.')+' Press Shape twice for Setup.'};
 if(action==='page'&&i===0)return {name:'Play',value:'Favorites',help:'Shift + 4 recalls your fifth Play assignment. Press Play twice for SAG, Time and the three route trims.'};
}
function blendKey(i,j){
 if(!j)p.on[i]=!p.on[i];
 else{
   const b=blendState(p,i);
   b.fx=!b.fx;
   applyBlend(i);
 }
}
// Keep six pots in three identical triangles, away from the sockets.
function blendFX(geom){
 for(const part of geom.parts){
   const {id,type}=part;
   if(type==='key')Object.assign(part,{x:18.28+38.1*id,y:72.4,d:10,caption:letters[id]+' FX'});
   if(type!=='knob'||id<14)continue;
   const i=(id-14)%3,right=id>=17;
   const legend=right?'FOLD / GRIND':'DRY / DIST';
   Object.assign(part,{x:8.755+38.1*i+19.05*Number(right),y:83.95,d:9,legend,legendY:7.38,
     caption:letters[i]+' '+(right?'Fold / Grind':'Dry / Dist')});
 }
}
function blendFXArt(){
 let out=MA.path('M37.33 69V91.5 M75.43 69V91.5',.25);
 for(let i=0;i<3;i++){
   const x=18.28+38.1*i;
   out+=MA.type(x-9.525,73.35,'FX',2.55,MA.gold)+MA.path('M'+(x+6.6)+' 72.4h6',.22);
 }
 return out;
}

// The keys use the space beneath the higher knob and between the two
// shafts. Keep both keys clear of the fully patched CV row.
const mixerLayout={
 inset:3,editX:85.6,x:105,pitch:19.25,stripPitch:41,stagger:-4.5,
 rows:[19.05,38.15,57.25,76.35],keyY:87.2,keyCap:9,keyOffset:[9.7,4.95],dryLabelX:-.95,
 processor:{x:226.35,pitch:18.1,rows:[35.25,54.45],stagger:6.2},
 copy:'Use Edit beside the screen to select a voice. Follow its strip down to Dry / Dist and Fold / Grind. ON switches the voice. FX switches its processing.',
 test:'Try Bass Level and both balances with all jacks patched. Check the reach from Texture to Fold.'
};
const mixerKeyX=(col,s)=>matrixX(col,s)+s.keyOffset[col%2];
function stripGaps(s){
 const vertical=Math.min(...s.rows.slice(1).map((y,i)=>y-s.rows[i]))-s.cap;
 const across=Math.hypot(s.pitch,s.stagger)-s.cap;
 return 'Voice knob gaps '+vertical.toFixed(1)+' mm vertically and '+across.toFixed(2)+' mm within each pair';
}
const outputX=i=>230.65+27.5*i;
const outputY=81.65;
function mixerControls(s,find,control){
 for(let i=0;i<3;i++){
   Object.assign(control('route',i),{x:mixerKeyX(2*i,s),y:s.keyY,d:s.keyCap,symbol:'ON'});
   Object.assign(control('edit',i),{y:32.1+17.4*i,d:s.keyCap});
 }
 Object.assign(control('view'),{y:84,d:s.keyCap,legendY:7.6});
 for(const [i,c] of [find('1subLevel'),find('s1'),find('s0'),control('monitor')].entries()){
   Object.assign(c,{x:outputX(i),y:outputY,d:s.cap,legendY:8.5});
 }
}
function mixerFX(geom,s){
 geom.mid=matrixX(2.5,s.processor)-fxOrigin;
 geom.parts.push({type:'lever',id:3,d:8.5,caption:'Stereo FX',style:'vertical'});
 for(const part of geom.parts){
   const {id,type}=part;
   if(type==='key')Object.assign(part,{x:mixerKeyX(2*id+1,s)-fxOrigin,y:s.keyY,d:s.keyCap,symbol:'FX',caption:letters[id]+' FX'});
   if(type==='lever'){
     part.x=[263.9,279.5,248.3,295.1][id]-fxOrigin;
     if(id!==2)Object.assign(part,{y:15.05,style:'vertical',title:['FOLD','GRIND',null,'FX'][id]});
     if(id===2)part.compactLabel=true;
   }
   if(type!=='knob')continue;
   part.d=s.cap;
   if(id<12){
     // Fold and Grind have only two rows and can still use a stagger.
     const byRow=s.effects==='rows';
     const col=byRow?id%6:part.bank*3+id%3,row=byRow?part.bank:Math.floor(id%6/3);
     part.x=matrixX(col,s.processor)-fxOrigin;
     part.y=matrixY(row,col,s.processor);
     continue;
   }
   if(id===12)part.x=228.65-fxOrigin;
   if(id<14)continue;
   const i=(id-14)%3,right=id>=17,col=2*i+Number(right);
   // Dry / Dist sits lower. Point its pins up to clear the ON switch.
   Object.assign(part,{x:matrixX(col,s)-fxOrigin,y:matrixY(3,col,s),legendY:7.8,
     pinsUp:!right,legendX:right?0:s.dryLabelX,legend:right?'FOLD / GRIND':'DRY / DIST',caption:letters[i]+(right?' Fold / Grind':' Dry / Dist')});
 }
}
function mixerArt(s){
 let out=MA.wave(93,93.15,229,.34,2);
 for(let i=0;i<=3;i++)out+=stripRule(s,i);
 for(let i=0;i<3;i++)out+=voiceLink(i,matrixX(2*i,s)+s.dryLabelX,s.keyY+1.25,0);
 out+=MA.wave(219,70.6,42,.35,2)+MA.type(outputX(1.5),71.55,'OUTPUT',2.8,MA.gold)+MA.wave(280,70.6,43,.35,2);
 out+='<g class="outputLink">'+MA.node(outputX(1.5),outputY)+'</g>';
 return out;
}
