"""Generate the paired offline instrument from the working Tapage prototype."""
import sys
from pathlib import Path
from html import escape
root=Path(__file__).parent
sys.path.insert(0,str(root/'hardware'))
from geometry_n import jacks,leds,names
page=(root.parent/'Tapage/Tapage.html').read_text()
def replace(a,b):
    global page
    assert a in page,a
    page=page.replace(a,b)
def cut(a,b,s):
    global page
    start=page.index(a)
    page=page[:start]+s+page[page.index(b,start+1):]

# Keep Tapage's transport and binary display. Give it six more independent phases.
replace('Tapage — MODUL.ARCORE performance clock','Tapage + Nocturne · MODUL.ARCORE')
replace("const DEFAULTS = ['×1','×2','×4','×24','×3','÷2'];","const DEFAULTS = ['×1','×2','×4','×24','×3','÷2','÷4','÷8','÷16','3:2','5:4','7:4'];")
replace("JACKS.filter(j=>j.length===1)","JACKS.filter(j=>j.length===1).concat(Array.from('GHIJKL'))")
replace("mesure.outputs.v1","tapage.nocturne.outputs.v1")
replace('A–F','A–L')
replace('Each of the six clocks','Each of the twelve clocks')
replace('Playing Tapage','Playing Tapage + Nocturne')
replace('<h1>Tapage</h1>','<h1>Tapage <em>+</em> Nocturne</h1>')
replace('Performance clock &amp; trigger','Performance clock &amp; expander')
replace("const sockets=all('.port')","const sockets=all('#ports .port')")
replace('let when =','let ext=false, tapAt=null;\nlet when =')
replace('let outMode = false, selected = 0','let outMode = false, selected = 6')
replace("t.clocks.map((c,i)=>CLOCK_NAMES[i]+","t.clocks.slice(selected<6?0:6,selected<6?6:12).map((c,i)=>CLOCK_NAMES[i+(selected<6?0:6)]+")
replace(":'▶ INT · BPM'",":ext?'▶ EXT · BPM':'▶ INT · BPM'")
replace("  const events = outputs(t,reset);","""  const events = outputs(t,reset);
  for(let i=6;i<12;i++)if(t.pulse(i)) extraLit[i-6]=at+Math.min(85,30000*t.clocks[i].ratio.period/GRID/t.bpm);""")
replace("  paintScreen(highlight);","  paintScreen(highlight);\n  showFollower();")
replace('  fn();\n  if (retime)', '  fn();\n  if(ext) lockTempo();\n  if (retime)')
replace("  if (e.metaKey||", "  if (e.target.tagName==='INPUT')return;\n  if (e.metaKey||")
cut('const narrow = matchMedia','const lit =','')
# The paired preview is silent. The control pane is reserved for the patch.
cut('// The monitor predicts','function act(','')
cut("    if (monitor!=='off' && audio)",'  }\n  display();','')
cut("setInterval(()=>{if (monitor!=='off')",'run(); frame();','')
replace('  if (retime) {silence(); schedule()}','')
replace('  silence(true);','')
replace('  history=[]; lit.fill(-Infinity);','  history=[]; lit.fill(-Infinity); extraLit.fill(-Infinity);')
replace('Only the six owners mutate.','Only the clock owners mutate.')
cut('<p>The demo starts silently.', '<h3>Set an output', '<p>This preview is silent. The six yellow lamps are stretched on screen to make short pulses visible.</p>\n')
replace('or use the buttons beside the panel','or move the BARS slider')
replace('The two example ramps use the selected boundary. ','')
replace('The 16 HP study keeps its larger reference screen for comparison. Print the selected panel','Print the pair')
replace('RUN stays high during playback. RESET marks start','On Tapage, RUN stays high during playback and RESET marks start')
replace('run(); frame();', (root/'follower.js').read_text()+'\nrun(); frame();')
art=(root/'hardware/Artwork.svg').read_text().replace('style="background:#101112"','class="art"')
face=['<div id="exp"><div id="night">',art]
for c in ('','r','b','b r'):face.append(f'<div class="bolt {c}"></div>')
descs=['Connect a 24 PPQN source','Reset pattern, bar and beat','Toggle the run gate','Tap quarter notes','Queue −1 BPM','Queue +1 BPM','Set tempo CV','Set bars per pattern CV','Set ramp time CV']
for i,((r,(x,y)),n) in enumerate(zip(jacks.items(),names)):
    label=descs[i] if i<9 else 'Select clock '+n
    data=f'data-input="{i}"' if i<9 else f'data-jack="{i-3}"'
    face.append(f'<button class="port" {data} aria-label="{label}" title="{label}" style="--short-x:{x}em;--short-y:{y}em;--tilt:{(i*43+11)%100}deg"><span class="socket"><span class="nut"></span><span class="jack"></span></span></button>')
for x,y in leds.values():
    face.append(f'<i class="dome" style="left:{x}em;top:{y}em"></i>')
face.append('</div></div>')
replace('<div id="rack">','<div id="pair"><div id="rack">')
replace('<aside aria-label="Prototype controls">',''.join(face)+'</div><aside aria-label="Prototype controls">')
replace('<section id="rhythm">','''<section id="patch">
<div class="legend"><span>Trigger inputs</span><span id="event" aria-live="polite">Internal clock</span></div>
<div class="group" id="trigs">'''+''.join(f'<button data-gate="{i}" title="{descs[i]}">{n}</button>' for i,n in enumerate(names[:6]))+'''</div>
<label id="external" hidden>24 PPQN<input id="extBpm" type="range" min="40" max="240" value="140"><output id="extVal"></output></label>
<div class="legend"><span>Control voltage</span><span>0 – 10 V</span></div>
'''+''.join(f'<label class="volts">{n.title()}<input type="range" id="cv{i}" aria-label="{n} voltage" min="0" max="10" step=".01" value="{v}"><output id="value{i}"></output></label>' for i,(n,v) in enumerate(zip(names[6:9],[4.4,5.84,0])))+'''
</section>
<section id="rhythm">''')
replace('<section>\n    <div class="legend"><span>Tempo path','<section id="path">\n    <div class="legend"><span>Tempo path')
replace('<h2>Playing Tapage + Nocturne</h2>','''<h2>Playing Tapage + Nocturne</h2>
<p>Click the six upper jacks to send a signal. CLK connects an ideal 24 PPQN source. Disconnect CLK for manual tempo, tap or tempo CV. RUN is a gate. RESET returns to 01 / 01 / 1 and clears queued commands. Click a CV jack to focus its slider. Disconnecting CLK retains the last BPM.</p>
<p>The three sliders send voltage changes. RAMP sets the duration of the next tempo move. BARS selects the next pattern length. TEMPO commits a BPM target at the selected beat, bar or pattern. The screen follows the selected bank of six outputs.</p>''')
replace('<main>','''<div id="printN" hidden>MODUL.ARCORE  /  18 HP  /  N1.0<h1>Tapage + Nocturne</h1>Print at 100%. Check the 50 mm line before testing jack clearance.<div>50 mm</div><p>Patch all three CV inputs and six clocks. Try pulling the centre plug with both neighbours in place. Check the visibility of the amber lamps and clock labels from your playing position.</p></div><main>''')
replace('</style>',(root/'pair.css').read_text()+'\n</style>')
(root/'Nocturne.html').write_text(page)
