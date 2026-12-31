// Two playable takes per bank. Each pair puts the same pitched table on
// opposite sides of the hit. Start and End are frame numbers, not percentages.
function waveBanks(){
 const scan=(time,start,end,mode='sweep')=>[mode,time,null,start,end];
 const pair=(name,punch,bass)=>[punch,bass].map((s,i)=>{
  const layer=i?'b':'a';
  s[layer][5]=name;
  // Echo the first frame in the supporting voice. On the attack it fades
  // out fast. On the tail it comes in behind the fundamental.
  const reply=s[i?'a':'b'];
  reply[6]??={};
  reply[6].scan??=i?['sweep',29,name,27,0]:['sweep',Math.round(reply[3]*.58),name,0,26];
  s.tip=name+' on '+(i?'Bass. ':'Punch. ')+s.tip;
  return s;
 });
 return [
  ['Waves','Lift and snap',[
   ...pair('Climbing Band',
    {name:'Flare gun',bpm:204,
     a:[55,354,10,106,94,null,{scan:scan(63,5,55),g:53,widen:41}],
     b:[49,22,6,212,71,'Sine',{sat:['Warm',14]}],sub:77,
     grind:[32,14,1440,37,7600,31],stereo:[62,3],
     tip:'The rising band cuts across a falling pitch. Shorten Scan Time for a tight flash.'},
    {name:'Lift shaft',bpm:158,
     a:[52,230,17,119,72,'Triangle',{sat:['Diode',17]}],
     b:[43,24,42,267,78,null,{scan:scan(231,49,6,'return'),voices:[3,42,14,88],f:41,widen:78}],sub:79,
     fx:[29,-55,9,1470,16,24],stereo:[84,4],
     tip:'The bass dips into a hollow middle and climbs back out. Raise Gap to delay its answer.'}),
   ...pair('Chirp Fold',
    {name:'Needle kick',bpm:222,
     a:[68,372,7,82,92,null,{scan:scan(32,59,9),sat:['Clip',19]}],
     b:[56,15,4,162,72,'Triangle',{f:44,widen:36}],sub:79,
     c:[3100,68,0,17,23,'Twin',{color:'White',widen:84}],
     fx:[38,62,-8,850,14,34],stereo:[65,6],
     tip:'A fast descending chirp sits over a short triangle. Raise Start to sharpen the tick.'},
    {name:'Rubber wheel',bpm:142,
     a:[46,179,24,163,75,'Sine',{g:37}],
     b:[42,34,25,253,95,null,{scan:scan(179,12,56,'return'),widen:68,sideDrive:18}],sub:73,
     grind:[28,39,640,18,3900,24],stereo:[81,8],
     tip:'The chirp doubles back around a clean 42 Hz sine. Reduce End to soften the rebound.'})
  ]],
  ['Waves','Steel and throat',[
   ...pair('Body Band Sparse',
    {name:'Foil stamp',bpm:177,
     a:[78,144,14,146,97,null,{scan:scan(75,9,54),voices:[3,32,21,76],widen:53}],
     b:[48,25,7,206,70,'Sine',{sat:['Warm',21]}],sub:76,
     c:[950,16,51,99,19,'Plate',{widen:78}],stereo:[69,2],
     tip:'The pitched strike leaves room for a quiet plate. Mute C to hear the sparse partials alone.'},
    {name:'Rail scrape',bpm:169,
     a:[51,318,12,101,83,'Triangle',{sat:['Clip',12]}],
     b:[58,19,24,272,69,null,{scan:scan(221,58,8),g:36,widen:54,voices:[3,17,11,89]}],sub:69,
     grind:[28,14,1450,24,4900,30],stereo:[71,4],
     tip:'A long backwards scrape comes in just behind the attack. Turn Grind down for a glassier tail.'}),
   ...pair('Riddim Growl',
    {name:'Reed knock',bpm:148,
     a:[62,94,29,213,93,null,{scan:scan(136,3,44),f:38,widen:38}],
     b:[41,27,9,226,65,'Sine'],sub:70,
     c:[1280,84,7,32,27,'Twin',{color:'Pink',widen:87}],
     fx:[26,39,14,1150,18,27],stereo:[68,5],
     tip:'A shallow pitch drop preserves the first vowel. Move Start into the middle for a different mouth shape.'},
    {name:'Back talk',bpm:139,
     a:[48,296,15,126,76,'Sine',{sat:['Diode',23]}],
     b:[43,30,15,289,88,null,{scan:scan(266,7,60,'return'),g:43,widen:72,sideDrive:27}],sub:85,
     grind:[28,18,984,41,5100,29],stereo:[91,7],
     tip:'The growl speaks twice after the gap. Turn Side Drive up to roughen only the edges.'})
  ]],
  ['Waves','Stepped tails',[
   ...pair('Square Phrase',
    {name:'Ratchet key',bpm:186,
     a:[57,164,18,159,86,null,{scan:scan(113,6,60),sat:['Warm',11],widen:44}],
     b:[50,36,13,173,68,'Triangle',{f:35}],sub:76,
     fx:[24,38,-19,720,22,27],stereo:[72,6],
     tip:'The phrase races down the attack. Stretch Scan Time to separate the little pitch steps.'},
    {name:'Skip tooth',bpm:155,
     a:[57,319,11,101,82,'Triangle',{sat:['Fuzz',12]}],
     b:[39,33,40,248,76,null,{scan:scan(214,60,2),voices:[3,35,11,94],widen:65,g:33}],sub:82,
     grind:[28,8,1210,24,6200,29],stereo:[85,4],
     tip:'The reversed steps climb out of a soft onset. Reduce Attack on B to hear the first step.'}),
   ...pair('Kick Steps Free',
    {name:'Double sole',bpm:196,
     a:[49,243,22,183,94,null,{scan:scan(131,3,47),g:49,widen:37}],
     b:[48,44,4,144,68,'Sine',{sat:['Warm',18]}],sub:66,
     grind:[46,42,800,31,5130,31],stereo:[67,6],
     tip:'The stepped punch hands off to a second low knock. Use Gap to place the second impact.'},
    {name:'Ghost pedal',bpm:171,
     a:[53,270,11,112,79,'Sine',{f:42}],
     b:[47,37,4,202,99,null,{scan:scan(152,49,6),sat:['Warm',21],widen:86,sideDrive:27}],sub:63,
     c:[2300,76,151,51,32,'Bell',{color:'Pink',widen:72}],
     fx:[33,42,11,850,31,25],stereo:[85,7],
     tip:'The quiet end of the table runs backwards into an offbeat thump. Raise Start to leave more air.'})
  ]],
  ['Waves','Round and hollow',[
   ...pair('Tanh Body',
    {name:'Soft mallet',bpm:128,
     a:[48,148,32,267,98,null,{scan:scan(156,57,1),sat:['Warm',10]}],
     b:[47,28,21,294,53,'Triangle',{widen:23,scan:['sweep',112,'Tanh Body',0,62]}],sub:52,
     c:[1730,88,0,53,34,'Twin',{color:'Pink',widen:88}],stereo:[64,3],
     tip:'A saturated front relaxes into a round tone. Turn Start down for a softer mallet.'},
    {name:'Hot cushion',bpm:194,
     a:[62,365,8,101,84,'Triangle',{g:38}],
     b:[51,23,56,223,88,null,{scan:scan(186,2,63),f:59,widen:64,voices:[3,38,10,90]}],sub:76,
     fx:[46,-49,-9,695,25,36],grind:[29,18,1340,39,6120,24],stereo:[84,4],
     tip:'The bass grows more square after the attack. Lower Fold to follow the saturation on its own.'}),
   ...pair('Flange Chain Damped',
    {name:'Chain slap',bpm:175,
     a:[65,228,16,142,95,null,{scan:scan(85,51,7),widen:68,g:41}],
     b:[44,23,12,208,65,'Sine'],sub:70,
     c:[760,21,31,85,31,'Spring',{widen:90}],grind:[38,29,1660,26,6900,30],stereo:[89,7],
     tip:'A hollow sweep leads a short spring reflection. Solo Punch and reverse the scan to hear the teeth open.'},
    {name:'Long bore',bpm:153,
     a:[47,320,14,116,76,'Sine',{sat:['Clip',19]}],
     b:[45,15,23,320,94,null,{scan:scan(266,4,60),voices:[3,31,16,94],f:47,widen:85}],sub:72,
     fx:[36,63,-7,1230,15,29],stereo:[83,5],
     tip:'The damped comb travels under a long fold sweep. Set Motion to zero to isolate the scan.'})
  ]],
  ['Waves','Pressure and teeth',[
   ...pair('Riddim Growl II',
    {name:'Jaw tap',bpm:163,
     a:[58,156,18,185,93,null,{scan:scan(106,14,55,'return'),g:47,widen:43}],
     b:[42,33,13,206,67,'Triangle',{sat:['Warm',14]}],sub:73,
     grind:[29,12,1170,53,5700,37],stereo:[63,4],
     tip:'Two quick formant peaks sit inside a single knock. Shorten Time for a tighter bite.'},
    {name:'Feral gap',bpm:150,
     a:[53,324,9,101,81,'Triangle',{f:40}],
     b:[41,31,18,266,85,null,{scan:scan(219,61,4),g:54,widen:77,sideDrive:36}],sub:86,
     fx:[37,54,10,920,17,28],grind:[42,25,890,41,6100,32],stereo:[83,6],
     tip:'A reverse growl lands behind a dry centre. Increase Gap for a deeper break between the two.'}),
   ...pair('Saw Teeth',
    {name:'Steel toe',bpm:211,
     a:[54,377,12,126,94,null,{scan:scan(84,4,47),g:64,sat:['Clip',16]}],
     b:[52,28,16,181,70,'Sine',{f:58,widen:64}],sub:81,
     c:[2800,73,3,23,24,'Twin',{color:'White',widen:74}],
     fx:[48,-56,-9,695,25,34],grind:[49,27,1270,48,6700,40],stereo:[77,4],
     tip:'The teeth move through a rapid pitch fall. Lower Push to separate the corners from the clipped attack.'},
    {name:'Afterburner',bpm:200,
     a:[51,369,8,97,82,'Sine',{sat:['Diode',18]}],
     b:[49,34,37,191,81,null,{scan:scan(172,57,6),voices:[5,49,19,97],widen:77,f:54,sideDrive:30}],sub:88,
     fx:[57,74,7,1280,21,41],stereo:[92,6],
     tip:'The offbeat tail widens as the teeth move back up. Reduce Stack to bring the bass into focus.'})
  ]]
 ];
}
