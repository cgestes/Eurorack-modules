const textureRatios=[.25,.5,1,1.5,2,3,4,8];
// Browser-only studies. Leave the 128 MIDI programs and bench bank in place.
// One new block per pair, then two patches with the complete chain.
function textureBanks(){
  return [
    ['Texture','Air & metal',[
      {name:'Guillotine',bpm:204,c:[3500,96,0,68,94,'Twin',{color:'White'}],
       tex:{filterType:2,cutoff:1850,qRes:80,envAmt:53,envTime:15},stereo:[74,0],
       tip:'A closed hat falls from the top octave into a narrow whistle. Reverse Env to make it rise.'},
      {name:'Vapeur',bpm:172,c:[1450,94,12,250,93,'Plate',{color:'Pink',widen:54}],
       mods:{attack:38,tail:115,metal:28},tex:{filterType:1,cutoff:11500,qRes:69,envAmt:-87,envTime:75},stereo:[94,0],
       tip:'A pink noise wash opens slowly. Cutoff sets where it ends. Shorten Env time for an earlier burst.'},
      {name:'Porcelaine',bpm:126,c:[936,8,0,295,91,'Bell',{widen:29}],
       tex:{material:2,inharm:50,damping:13},stereo:[63,0],
       tip:'Strike the rim of a glass. Turn Inharm down to hear the partials lock to a harmonic series.'},
      {name:'Ferraille',bpm:185,c:[480,29,0,245,88,'Spring',{voices:[3,42,26,88],g:42,sat:['Diode',13]}],
       tex:{material:7,inharm:83,damping:44},grind:[47,66,1820,42,8200,26],stereo:[84,8],
       tip:'A low sheet of loose scrap through Grind. Compare Chain with Steel, then raise Damping.'}
    ]],
    ['Texture','Cross & space',[
      {name:'Rotor',bpm:146,a:[56,212,7,82,60,'Sine'],
       b:[44,9,10,295,84,'Saw',{fold:16,sat:['Warm',22],dry:65}],sub:62,
       c:[1160,32,41,278,96,'Spring',{color:'Pink',g:46}],grind:[34,28,2320,40,6300,26],
       tex:{modSource:0,modType:2,modDepth:100},stereo:[65,6],
       tip:'The shaped B saw multiplies the metal tail. Move B Gap beyond the strike to cut a hole in it.'},
      {name:'Torsion',bpm:202,a:[57,325,15,113,91,'Triangle',{g:34}],sub:0,
       c:[1970,12,0,121,90,'Plate',{f:44,widen:23}],fx:[28,28,-5,2370,20,30],
       tex:{modSource:3,modType:3,modDepth:84,modRatio:4},stereo:[78,4],
       tip:'A pitch-tracking sine bends C through the punch. Change Ratio from 2× to ½× for a slower tearing sound.'},
      {name:'Poussiere',bpm:190,c:[2910,100,0,81,92,'Twin',{color:'White'}],
       tex:{noiseSide:100},stereo:[100,0],
       tip:'Two independent noise components make a short hat. Widen, Stack and the effects are silent. Compare with Mono.'},
      {name:'Embruns',bpm:132,c:[1640,94,0,296,87,'Plate',{color:'Tuned'}],
       mods:{attack:76,tail:124,metal:32},tex:{noiseSide:82},stereo:[96,0],
       tip:'A delayed, wide cymbal swell. Sweep Air side while the swell plays, then tune the band with Ring.'}
    ]],
    ['Texture','Movement & hybrids',[
      {name:'Cliquet',bpm:223,c:[1690,19,0,59,95,'Bell',{sat:['Warm',11]}],
       tex:{vary:80},stereo:[55,0],
       tip:'Loop the ratchet. The pitch, impact and tail change each time. Set Vary to zero to lock the strike.'},
      {name:'Braises',bpm:158,c:[2440,91,0,179,93,'Plate',{widen:41,color:'Pink'}],
       mods:{metal:21,rattle:53},tex:{vary:92},stereo:[83,0],
       tip:'A loose shaker with a new noise grain on every hit. Turn Variation off to hear the rattle repeat exactly.'},
      {name:'Forge froide',bpm:202,a:[55,354,11,101,96,'Sine',{sat:['Clip',22],g:73}],
       b:[48,43,6,155,90,'Triangle',{dry:49,f:83,fold:9}],sub:90,
       c:[1210,57,4,162,64,'Twin',{color:'White',g:56,f:24}],stereo:[89,9],
       tex:{filterType:2,cutoff:2160,envAmt:51,envTime:27,qRes:65,material:1,damping:27,inharm:74,
         modSource:1,modType:1,modDepth:78,noiseSide:78,vary:43},
       ramp:[44,9,78,980,12,-7],profile:1,fx:[0,0,0,740,0,44],split:[55,800,33,74,8600],grind:[0,0,920,0,7400,27],
       sag:82,sagUs:5100,sagRoute:2,
       tip:'Frenchcore. A shakes a steel strike above the offbeat tail. Try Stereo FX and raise SAG Link.'},
      {name:'Machinerie',bpm:145,a:[52,285,12,115,91,'Sine',{g:65}],
       b:[42,15,22,319,87,'Saw',{fold:12,f:45,g:24,dry:70}],sub:84,
       c:[705,37,78,284,82,'Spring',{color:'White',f:62,g:38}],stereo:[92,12],
       mods:{formant:72,vstart:15,vend:83,vtime:249,resonance:60},
       tex:{filterType:3,cutoff:1480,envAmt:58,envTime:81,qRes:38,material:4,damping:26,inharm:56,
         modSource:0,modType:2,modDepth:92,noiseSide:93,vary:63},
       fx:[34,64,5,1310,30,31],grind:[42,63,760,41,6600,30],sag:66,sagUs:7600,sagRoute:1,
       tip:'Brostep. The moving B vowel multiplies the springs. Compare Ring with AM and try the full chain in stereo.'}
    ]]
  ];
}

// Each pair of sine sources covers the full ratio dial. Audio sources
// ignore Ratio, so the last page uses the actual A and B waveforms.
function extendedBanks(){
  const modal=(material,damping,inharm)=>({material,damping,inharm});
  const filter=(filterType,cutoff,qRes,envAmt,envTime)=>({filterType,cutoff,qRes,envAmt,envTime});
  const mod=(modSource,modType,modDepth,ratio=1)=>({modSource,modType,modDepth,modRatio:textureRatios.indexOf(ratio)});
  const pair=(fxSide,sagLink,sag,sagUs,sagRoute=1)=>({fxSide,sagLink,sag,sagUs,sagRoute});
  const drive=(profile,level,...ramp)=>({profile,ramp,fx:[0,0,0,740,0,level]});
  const split=(level,...split)=>({split,grind:[0,0,920,0,7400,level]});
  const texture=[
    ['Texture','Struck surfaces',[
      {name:'Maillons',bpm:193,a:[68,258,9,119,63,'Pulse',{scan:['return',95,'Square',4,97],sat:['Fuzz',19]}],
       c:[1160,26,3,155,97,'Spring',{voices:[3,42,19,70],g:51,color:'White'}],
       mods:{rattle:78,metal:133,tail:54},tex:{...modal(3,34,72),...mod(3,1,86,.25),vary:42},
       grind:[41,37,1380,66,8900,22],stereo:[84,4],tab:1,
       tip:'Chain links chatter against the punch. Shorten Metal, then turn Rattle up to separate the impacts.'},
      {name:'Beton',bpm:139,b:[74,0,1,168,74,'Triangle',{anchor:false,scan:['sweep',103,'Brown Noise',0,78],f:48}],
       c:[255,18,0,172,99,'Plate',{f:62,sat:['Warm',28],color:'Brown'}],
       tex:{...modal(5,79,41),...mod(2,3,52,.5)},...drive(5,33,19,4,36,480,8,-3),tab:1,
       tip:'A concrete tom with the clean sub off. Half-speed B sine bends the impact as the triangle turns to pitched Brown Noise.'},
      {name:'Charley',bpm:172,a:[104,71,4,97,28,'Square',{scan:['sweep',32,'Pulse',14,84]}],
       c:[1790,47,0,244,99,'Plate',{color:'White',f:56,widen:32,sat:['Warm',57]}],
       mods:{closeat:86,choke:9},tex:{...modal(6,24,64),...filter(3,5460,39,-43,12),...mod(3,2,68),noiseSide:86,vary:57},
       ...drive(7,34,27,18,33,6810,9,-5),stereo:[91,0],tab:1,
       tip:'A choked cymbal with the Hat drive profile. Set Close at to zero for the open sound.'},
      {name:'Eclipse',bpm:134,b:[51,0,18,397,57,'Sine',{widen:19}],sub:57,
       c:[970,90,25,298,100,'Bell',{color:'Pink',f:51}],mods:{attack:134,curve:4,tail:102},
       tex:{...filter(4,720,8,90,113),...mod(2,1,71,1.5),noiseSide:83},...drive(4,24,17,5,51,1210,7,-4),tab:0,
       tip:'A moving notch cuts through the swelling air above a techno bass. Set Filter to Off to hear the missing band.'}
    ]],
    ['Texture','Four beats',[
      {name:'Ascenseur',bpm:148,a:[52,285,11,101,83,'Triangle',{g:46}],
       b:[42,16,6,453,90,'Saw',{voices:[5,55,18,80],scan:['return',301,'Vowel',7,97],f:72,dry:44,widen:41}],sub:89,
       c:[764,33,96,264,83,'Spring',{g:33,color:'Pink'}],mods:{slide:1,glide:142,interval:7},
       tex:{...modal(4,51,47),...mod(2,1,88,.25),noiseSide:42},
       ...pair([100,73,53],67,93,4300),...split(35,47,690,65,58,6600),stereo:[86,13],
       tip:'Loop four beats. B climbs a fifth and comes home with a fresh attack. C pulses at a quarter of B pitch.'},
      {name:'Sous sol',bpm:142,a:[61,213,14,92,78,'Sine',{g:44}],
       b:[66,4,43,465,83,'FM growl',{voices:[7,39,23,70],f:64,dry:58,widen:22}],sub:71,
       c:[576,29,60,237,86,'Twin',{f:39,color:'Tuned'}],
       mods:{slide:2,interval:-12,glide:318,formant:77,vstart:88,vend:9,vtime:893,resonance:68},
       tex:{...filter(1,2820,50,53,60),...mod(2,2,77),vary:51},
       ...drive(3,32,31,9,85,1180,12,-7),...pair([87,79,44],100,81,17200,2),stereo:[84,7],
       tip:'Legato holds the growl through a slow octave dive. Compare Glide on B to hear three separate envelopes.'},
      {name:'Portique',bpm:183,a:[53,367,9,104,89,'Saw',{scan:['sweep',66,'Octave',5,99],sat:['Diode',17],g:72}],
       b:[47,35,3,236,96,'Pulse',{scan:['sweep',184,'Hard sync',13,99],f:78,dry:30}],sub:92,
       c:[830,26,127,162,94,'Bell',{g:28}],mods:{slide:1,interval:12,glide:87},
       tex:{...modal(1,29,55),...mod(2,3,65,2)},...drive(0,39,49,6,97,801,9,-7),stereo:[65,12],
       tip:'A steel strike follows the first bass attack. Glide repeats the pulse an octave up, then back down.'},
      {name:'Tunnel',bpm:157,b:[41,3,66,476,91,'Octave',{f:52,g:29,dry:61,sideDrive:35,widen:55}],sub:82,
       c:[490,49,93,294,88,'Plate',{color:'Brown',f:31}],
       mods:{slide:2,interval:19,glide:628,attack:93,curve:3,tail:312,metal:400},
       tex:{...modal(7,17,82),...filter(2,3150,63,-74,179),...mod(2,2,76,3),noiseSide:72,vary:45},
       ...pair([100,63,89],44,-65,37000,0),stereo:[94,8],
       tip:'A long legato climb under rustling metal. The 3× ring modulator tracks the bend. Lower Glide for a sharper turn.'}
    ]],
    ['Texture','Wide punches',[
      {name:'Enclume',bpm:210,a:[49,371,9,128,98,'Triangle',{voices:[7,68,31,66],scan:['return',105,'Vowel',3,89],g:77,widen:52,sideDrive:37}],
       b:[49,45,5,151,87,'Sine',{f:86,dry:12}],sub:95,c:[1160,30,0,81,87,'Plate',{f:29}],
       tex:{...modal(5,41,38),...mod(3,3,91,.5),vary:29},...drive(0,48,42,12,81,900,12,-8),
       ...pair([81,38,100],82,101,3400,0),stereo:[83,6],
       tip:'Frenchcore. Seven punches spread out over the slow FM knock. Lower A FX Side to keep the attack narrow in Grind.'},
      {name:'Essaim',bpm:199,a:[61,322,12,142,88,'Saw',{voices:[9,66,41,81],scan:['sweep',86,'Brown Noise',7,81],f:48,g:48,widen:56}],
       b:[47,41,6,158,87,'Triangle',{g:64,dry:54}],sub:91,c:[2130,61,6,101,82,'Twin',{color:'White',g:46}],
       tex:{...filter(4,3200,17,-72,37),...mod(3,1,80,1.5),noiseSide:79,vary:55},
       ...pair([68,100,81],55,77,1900,2),...split(36,52,1190,47,79,8150),stereo:[89,11],tab:0,
       tip:'Nine saws dissolve into a grainy punch. Notch climbs through the white noise. Press Side twice to narrow A in both effects.'},
      {name:'Butoir',bpm:182,a:[57,284,14,147,97,'Octave',{voices:[3,61,32,80],scan:['return',110,'Triangle',5,100],g:78,sat:['Clip',29]}],
       b:[50,15,2,263,85,'Saw',{g:64,dry:45,anchor:false}],c:[618,17,0,129,94,'Bell',{f:64,widen:45}],
       tex:{...modal(2,38,64),...mod(3,2,87,3)},...drive(8,28,44,8,62,1710,13,-8),
       ...pair([78,100,65],32,-78,8700),stereo:[73,5],
       tip:'A gabber kick with a glass rim. A sine at 3× pitch cuts through the distorted saw. Try Clean sub on B.'},
      {name:'Arc bleu',bpm:227,a:[69,391,6,104,93,'Hard sync',{voices:[9,44,24,76],scan:['sweep',56,'Saw',0,96],g:62,widen:44}],
       b:[53,48,7,128,87,'Square',{f:71,dry:45}],sub:84,c:[1280,24,2,99,86,'Spring',{g:56,f:37,voices:[5,58,35,85]}],
       tex:{...modal(3,18,87),...mod(3,3,74,4),noiseSide:48,vary:22},...drive(2,41,62,8,98,1730,15,-9),
       ...pair([92,100,75],100,116,2700,2),...split(32,50,970,35,85,9150),stereo:[95,14],
       tip:'Fast FM tears through the chain strike. Compare SAG Link at zero and full while the two distortion buses are wide.'}
    ]],
    ['Texture','Harmonic grit',[
      {name:'Grillage',bpm:144,a:[58,245,8,90,75,'Sine',{scan:['return',74,'FM growl',9,79],g:52}],
       b:[44,11,14,346,90,'Saw',{voices:[5,64,16,76],widen:54,dry:39,f:82,g:42}],sub:86,
       c:[650,47,63,254,94,'Twin',{color:'Brown',g:65}],
       mods:{formant:84,vstart:14,vend:92,vtime:275,resonance:77},
       tex:{...modal(3,14,68),...filter(2,1970,58,-42,49),...mod(2,1,87,4),noiseSide:72,vary:51},
       ...pair([100,51,84],58,89,4800),...split(28,57,750,39,86,7400),stereo:[80,12],
       tip:'Brostep. B sings through the moving vowel while a 4× sine chops the chain. Change Mod src to B audio for a rougher rhythm.'},
      {name:'Turbine',bpm:150,a:[49,305,11,93,76,'Triangle',{g:52}],
       b:[45,7,9,355,86,'Vowel',{scan:['return',315,'Brown Noise',3,95],widen:71,sideDrive:47,f:60,dry:52}],sub:89,
       c:[530,22,44,274,93,'Plate',{widen:33,g:57}],tex:{...modal(4,17,57),...mod(2,3,68,8),noiseSide:44},
       ...pair([100,74,63],36,-104,24100,2),...drive(1,38,38,9,86,960,10,-8),stereo:[91,9],
       tip:'8× bass FM scrapes a spring. The modulator stays pure while the audible bass morphs from Vowel to Brown Noise.'},
      {name:'Lames',bpm:180,a:[92,109,15,168,63,'Pulse',{scan:['return',125,'FM growl',0,87],f:41}],
       c:[2020,58,4,236,99,'Plate',{color:'White',f:49,widen:30}],
       mods:{metal:125,tail:65,rattle:65},tex:{...modal(6,43,59),...filter(3,2920,33,63,26),...mod(3,1,80,8),noiseSide:90,vary:40},
       ...drive(7,28,21,31,53,5920,6,-3),...pair([100,100,75],100,74,6100),stereo:[98,2],
       tip:'A fast 8× buzz follows the pitch fall above a cymbal wash. Lower Depth to leave just the rattle.'},
      {name:'Diapason',bpm:121,a:[86,135,13,276,66,'Sine',{widen:45,f:51}],
       c:[688,9,7,281,93,'Bell',{f:44,voices:[3,42,19,64]}],
       tex:{...modal(2,26,48),...mod(3,2,94,2)},...drive(5,24,16,3,35,1350,5,-4),stereo:[90,5],
       tip:'Ring shifts the rim into two bands either side of 688 Hz. Set Depth to zero to hear the original glass.'}
    ]],
    ['Texture','Audio rate',[
      {name:'Guillotine double',bpm:198,a:[56,310,9,122,87,'Hard sync',{fold:25,scan:['sweep',103,'Square',4,83],g:53}],
       b:[51,46,2,145,86,'Triangle',{f:81,dry:36}],sub:92,
       c:[1330,54,3,108,99,'Twin',{color:'White',widen:58,g:43,f:47}],
       tex:{...modal(1,18,57),...filter(4,1630,14,69,48),...mod(1,2,97),noiseSide:71,vary:46},
       ...pair([100,100,82],75,98,4600),...drive(0,39,63,11,88,1020,10,-6),stereo:[78,6],
       tip:'The hard-sync punch gates a steel blade through Ring. Change A Position while it loops to reshape the cut.'},
      {name:'Marteau',bpm:187,a:[59,361,12,139,92,'Square',{scan:['return',89,'Pulse',4,75],widen:52,sat:['Clip',34],g:82}],
       b:[49,18,4,221,90,'Triangle',{dry:22,g:76}],sub:83,
       c:[448,21,0,162,94,'Twin',{color:'Pink',g:44,f:59}],
       tex:{...modal(5,20,49),...filter(1,1270,61,64,23),...mod(1,3,71),noiseSide:53,vary:34},
       ...pair([67,100,51],100,78,5800,0),...drive(8,27,42,9,66,760,12,-4),...split(39,69,650,71,79,8200),stereo:[83,6],
       tip:'Gabber. The clipped square bends the concrete strike. Move A Drive and listen for the attack to change twice.'},
      {name:'Soufflet',bpm:203,a:[58,376,9,96,92,'Triangle',{g:64}],
       b:[46,42,39,169,88,'Saw',{voices:[7,58,26,92],f:84,dry:31,widen:48}],sub:93,
       c:[1860,75,116,169,95,'Plate',{color:'Pink',g:62}],mods:{attack:47,curve:4,tail:72,metal:87},
       tex:{...modal(6,59,76),...filter(3,2120,37,41,38),...mod(0,1,97),noiseSide:92,vary:61},
       ...pair([100,61,77],66,105,7200,2),...drive(0,44,51,9,89,860,11,-7),stereo:[96,7],
       tip:'Frenchcore. A reverse saw pumps a late cymbal on the offbeat. Slide C Delay back to zero to pull it ahead of the bass.'},
      {name:'Broyage',bpm:143,a:[54,311,10,104,89,'Pulse',{voices:[7,54,17,62],widen:49,g:66,sat:['Warm',17]}],
       b:[43,9,17,344,86,'FM growl',{voices:[5,71,26,86],scan:['return',290,'Vowel',7,92],widen:58,f:67,dry:44,g:39}],sub:88,
       c:[735,39,51,290,92,'Spring',{voices:[3,33,24,77],color:'White',f:48,g:42,widen:39,sat:['Diode',20]}],
       mods:{formant:77,vstart:10,vend:91,vtime:226,resonance:64,attack:30,metal:92,tail:77,rattle:27},
       tex:{...modal(7,26,63),...filter(2,3140,61,-57,94),...mod(0,3,68),noiseSide:82,vary:41},
       ...pair([41,68,92],76,93,6800,2),...drive(3,38,46,11,89,1410,13,-8),...split(34,61,820,34,73,7900),stereo:[93,10],
       tip:'Brostep. B vowel FM tears through scrap. All five stages, stereo Fold and Split Grind are live. Try bypass, then isolate FM.'}
    ]]
  ];
  const live=[
    ['Live','Drop switches',[
      {name:'Decollage',bpm:206,muted:0,dryOnly:1,
       a:[52,344,8,99,94,'Triangle',{sat:['Clip',29],g:78}],b:[48,43,8,150,86,'Saw',{voices:[5,39,21,76],f:93,dry:25}],sub:89,
       c:[2670,83,0,54,87,'Twin',{color:'White',widen:55,g:24}],tex:{...filter(3,5010,46,-46,17),vary:43},
       ...drive(0,46,45,9,79,720,13,-9),stereo:[87,8],
       tip:'An offbeat and a hat. Press A ON to drop the kick, then B FX to push the saw through Fonderie.'},
      {name:'Suspension',bpm:146,muted:1,dryOnly:2,
       a:[58,244,10,113,85,'Sine',{g:63}],b:[45,12,7,334,84,'Vowel',{g:71,widen:38,dry:51}],sub:77,
       c:[865,39,126,207,90,'Spring',{color:'Pink',f:73,dry:26,widen:52}],tex:{...modal(4,14,79),noiseSide:69,vary:32},
       ...drive(1,45,46,11,92,2130,10,-4),stereo:[86,4],
       tip:'Punch and spring with space for a bass drop. Press B ON, then C FX to fold the spring.'},
      {name:'Retenue',bpm:184,muted:2,dryOnly:0,
       a:[48,314,13,139,94,'Sine',{f:72,dry:38}],b:[50,18,7,234,86,'Square',{g:69,widen:28}],sub:87,
       c:[1720,72,8,127,82,'Plate',{color:'White',f:35,widen:43}],tex:{...modal(6,42,47),noiseSide:85},
       ...drive(8,45,51,6,92,923,16,-7),stereo:[74,6],
       tip:'A dry kick against a crushed tail. C ON adds the missing cymbal. A FX feeds the punch into the folder.'},
      {name:'Pleine charge',bpm:204,
       a:[54,354,11,116,96,'Triangle',{voices:[7,48,17,62],scan:['return',78,'Octave',5,79],widen:49,g:70,sat:['Diode',21]}],
       b:[49,44,6,152,91,'Saw',{voices:[9,56,31,94],scan:['sweep',117,'Brown Noise',4,89],g:38,f:82,dry:28,widen:43}],sub:93,
       c:[1290,48,10,231,96,'Plate',{color:'White',voices:[5,56,22,83],f:54,g:49,widen:35}],
       mods:{metal:72,tail:91,attack:18,curve:2,closeat:181,choke:14,rattle:47},
       tex:{...modal(3,41,65),...filter(4,1350,11,71,73),...mod(3,2,83,1.5),noiseSide:89,vary:55},
       ...pair([52,73,89],85,106,4500,0),...drive(0,46,58,9,92,890,15,-9),...split(31,53,780,48,82,9100),stereo:[95,9],
       tip:'Frenchcore. All three stacks and both stereo effects. Compare SAG Link at 0 and 100%, then switch C FX off.'}
    ]]
  ];
  return {texture,live};
}
