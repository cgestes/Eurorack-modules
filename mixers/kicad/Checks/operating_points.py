#!/usr/bin/env python3
"""Calculations and small SPICE models of B:MIX and B:SEND. Run with Python 3 and ngspice.

Component values come from tools/values.py. Amplifiers are ideal, so noise and distortion are not covered.
"""
from pathlib import Path
import csv, itertools, math, re, subprocess, sys, tempfile
assert __debug__, "Do not disable assertions."
here = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(here.parents[1]/'tools'))
import values as v
from values import num
assert (here/'values.inc').read_text() == v.spice(), 'values.inc is stale. Run tools/update_kicad.py.'

def run(stem):
    with tempfile.TemporaryDirectory() as td:
        s = subprocess.run(['ngspice', '-b', str(here/(stem+'.cir'))], cwd=td, stderr=subprocess.STDOUT, stdout=subprocess.PIPE, text=True, check=True).stdout
    assert not re.search(r'failed|aborted|fatal|error:', s, re.I), s
    return {k: float(x) for k, x in re.findall(r'(?m)^([a-z][a-z_0-9]*)\s+=\s+([-+.\deE]+)', s)}
def rng(x, t):
    return [x*(1-t), x*(1+t)]
def par(*r):
    return 1/sum(1/x for x in r)
def show(label, s):
    print(label+'  '+s)

# 1. Audio path and headphones
a = run('audio')
assert -0.40 < a['unity_db'] < -0.20 and a['bass_db'] > a['unity_db']-0.05 and a['high_db'] > a['unity_db']-0.20
assert abs(a['bus_phase']) < 0.1, a['bus_phase']     # radians: the bus has the polarity of the input
show('Audio', f"main output {a['unity_db']:.3f} dB at 1 kHz into 100k, {a['bass_db']:.3f} at 20 Hz, {a['high_db']:.3f} at 20 kHz. Same polarity as the input.")
assert -15.5 < a['phones_db_32'] < -14.5 and -11.6 < a['phones_db_250'] < -10.6 and a['phones_bass_32'] > a['phones_db_32']-0.10
peak = lambda volts, load: volts*10**(a[f'phones_db_{load}']/20)/load
clip, warn = peak(v.BUS_CLIP, 32), peak(9.9, 32)
assert clip < 0.9*v.IOUT_PHONES, clip
assert v.IOUT_PHONES**2*num(v.R_PHO) < 0.25
show('Phones', f"{a['phones_db_32']:.1f} dB into 32 ohm ({a['phones_bass_32']:.1f} at 20 Hz), {a['phones_db_250']:.1f} dB into 250 ohm at maximum. "
     f"Peak current into 32 ohm: {1e3*warn:.0f} mA at 9.9 V on the bus, {1e3*clip:.0f} mA at clipping ({v.BUS_CLIP} V). OPA1688 limit {1e3*v.IOUT_PHONES:.0f} mA. "
     f"Shorted output: {1e3*v.IOUT_PHONES**2*num(v.R_PHO):.0f} mW in the {v.R_PHO} resistor.")

# 2. Level knob: linear track with a wiper shunt, then the gain-control sum
track, shunt = num(v.POT_LEVEL), num(v.R_TAPER)
gain = (1+num(v.R_SUMG)/num(v.R_SUMG))/3
def level(rot):
    low = par(track*(1-rot)+1e-6, shunt)
    volts = v.VCC*low/(low+track*rot)
    return volts, (v.VCC-volts)/(track*rot) if rot else v.VCC/par(track, shunt)
law = [-level(n/100)[0]*gain/v.VC_LAW for n in range(101)]
assert all(x < y for x, y in zip(law, law[1:]))
assert law[0] < -100 and -16 < law[50] < -13 and -6 < law[90] < -4.5 and abs(law[100]) < 0.001
current = max(level(n/1000)[1] for n in range(1001))
heat = current**2*track                    # a short piece of track at this current, scaled to the full track
assert heat < 0.05*2/3, heat               # Alpha 9 mm linear: 50 mW
show('Level knob', ', '.join(f'{n}% {law[n]:.1f} dB' for n in (0, 25, 50, 75, 90, 100))+f'. At most {1e3*current:.2f} mA in the track, {1e3*heat:.0f} mW equivalent of 50 mW.')

# 3. Mute ramp and the fast B:CV path
m = run('mute')
for key, start, lo, hi, text in [('to_20', 1, 0.5, 2.5, 'open to -20 dB'), ('to_3', 1, 4, 10, 'open to -3 dB'), ('to_1', 1, 12, 30, 'open to -1 dB'),
                                 ('close_20', 51, 2.5, 5, 'close to -20 dB'), ('close_60', 51, 10, 18, 'close to -60 dB')]:
    solo, linked = [1000*m[x+'_'+key]-start for x in ('bare', 'fit')]
    assert lo < solo < hi and lo < linked < hi, (key, solo, linked)
    show('Mute', f'{text} {solo:.2f} ms alone, {linked:.2f} ms with B:CV')
idle = [m[x+'_idle']/v.VC_LAW for x in ('bare', 'fit')]
assert max(idle) < 0.25, idle
show('Mute', f'attenuation left 49 ms after opening: {idle[0]:.2f} dB alone, {idle[1]:.2f} dB with B:CV')
tau = num(v.R_CLOSE)*num(v.C_SLEW)
boot = [-v.VCC*gain*(1-math.exp(-t/tau))/v.VC_LAW for t in (0.010, 0.050)]
assert boot[0] < -45 and boot[1] < -90
show('Mute', f'muted channel at power-up: {boot[0]:.0f} dB after 10 ms, {boot[1]:.0f} dB after 50 ms')
rise, fall = (m['fast_rise']-0.020)*1e6, (m['fast_fall']-0.025)*1e6
assert 5 < rise < 100 and 5 < fall < 100
show('B:CV path', f'step response 0 to 90% {rise:.0f} us, 100 to 10% {fall:.0f} us')

# 4. Left/right match and a B:CV driving an unpowered B:MIX
offset = 2*0.0016/v.VC_LAW
fault = 5.25/(num(v.R_CVF)+num(v.R_LEG))
assert offset < 0.10 and fault < 1e-4
show('Tracking', f'TLV9064 offset adds at most {offset:.3f} dB per side. The SSI2164 adds about 0.07 dB typical. Current into an unpowered B:MIX input {1e6*fault:.0f} uA.')

# 5. Left to right leak through the shared UP_REF node, with no cable from the row above
bus_gain = v.GBW['OPA1679']/20e3
leak = 20*math.log10(par(num(v.R_REFPD), num(v.R_BUS))/num(v.R_BUS)/bus_gain)
assert leak < -90, leak
show('Crosstalk', f'{leak:.0f} dB between left and right at 20 kHz through UP_REF. Board layout adds its own.')

# 6. Send knob loading
def drop(f, pot, rs):
    return -20*math.log10(1+pot*f*(1-f)/rs)
pot, rs = num(v.POT_AUDIO), num(v.R_SEND)
show('Send knob', f'loss at the electrical midpoint {drop(.5, pot, rs):.2f} dB, {drop(.5, 1.2*pot, .999*rs):.2f} dB with a +20% pot')

# 7. Output short circuit, regulator preload
short = 12.5**2/(num(v.R_OUT)*.99)
assert short < 0.40
show('Output', f'sustained short at 12.5 V: {1e3*short:.0f} mW in the {v.R_OUT} resistor')
load = num(v.R_PRELOAD)
assert 4.75/(load*1.01) > .009 and 5.25**2/(load*.99) < .065
show('Regulator', f'preload at least {4750/(load*1.01):.1f} mA, {5250*5.25/(load*.99):.0f} mW in the resistor')

# Idle supply current from typical datasheet figures and the parts list. LEDs and headphones come on top.
IQ = {'OPA1679': 8.0, 'OPA1688': 3.2, 'SSI2164': 6.0, 'TLV9064': 2.15}      # mA per chip
with open(here.parent/'Parts-review.csv', encoding='utf-8') as f:
    parts = list(csv.DictReader(f))
for module, knobs in (('B-MIX', 6*v.VCC/(track+shunt)), ('B-SEND', 0), ('B-CV', 6*v.VCC/num(v.POT_BAL))):
    n = {r['value']: int(r['quantity']) for r in parts if r['module'] == module and r['refs'][0] == 'U'}
    audio = sum(IQ[k]*n.get(k, 0) for k in ('OPA1679', 'OPA1688', 'SSI2164'))
    logic = IQ['TLV9064']*n['TLV9064']+1e3*(knobs+v.VCC/load)+6             # 6 mA for the regulator itself
    show('Supply', f'{module} idle, typical: {audio+logic:.0f} mA on +12 V'+(f', {audio:.0f} mA on -12 V' if audio else ''))

# B:CV clamps: six VCA inputs at +12 V must not push +5 V up; -12 V must stay inside 0603 resistor rating.
pushed = 6e3*(12-v.VCC-0.35)/num(v.R_CLAMP)
used = 6*IQ['TLV9064']*0.8+1e3*(v.VCC/load+6*v.VCC/num(v.POT_BAL))
clamp_neg_w = (12-0.35)**2/num(v.R_CLAMP)
assert pushed < used and clamp_neg_w < 0.08, (pushed, used, clamp_neg_w)
show('B:CV clamps', f'six VCA inputs at +12 V feed {pushed:.0f} mA into +5 V (module uses >= {used:.0f} mA); -12 V puts {1e3*clamp_neg_w:.0f} mW in {v.R_CLAMP} (< 100 mW 0603).')

# 8. LEDs: dark at idle in every corner, current set by the emitter resistor
corners = list(itertools.product([4.75, 5.25], rng(num(v.R_DARK), .01), rng(num(v.R_EMIT), .01), rng(num(v.R_DIVT), .01), rng(num(v.R_DIVB), .01), [-.0016, .0016]))
turn_on = []
for supply, pull, emitter, top, bottom, off in corners:
    margin = supply*emitter/(pull+emitter)-off
    assert margin > .008
    turn_on.append(margin*(top+bottom)/bottom)
assert .040 < min(turn_on) and max(turn_on) < .085
ratio = num(v.R_DIVB)/(num(v.R_DIVT)+num(v.R_DIVB))
lit = lambda peak: (peak-0.35)*ratio/num(v.R_EMIT)
assert lit(v.BUS_CLIP) < 0.0025, lit(v.BUS_CLIP)     # inside the 74HC14 drive rating and the 0402 LED rating
show('LEDs', f'{len(corners)} idle corners stay dark. Turn-on {1e3*min(turn_on):.0f} to {1e3*max(turn_on):.0f} mV after the diode. '
     f'Current {1e3*lit(5):.1f} mA at 5 V peak and {1e3*lit(v.BUS_CLIP):.1f} mA at clipping, set by the {v.R_EMIT} emitter resistor.')

# 9. Peak warning
trip = v.VCC*num(v.R_TRIPB)/(num(v.R_TRIPT)+num(v.R_TRIPB))/ratio
bus = trip+0.35+num(v.R_MOUT)*(trip/(num(v.R_DIVT)+num(v.R_DIVB))+trip/(num(v.R_MATT)+num(v.R_DIVT)+num(v.R_DIVB)))
below = 20*math.log10(v.BUS_CLIP/bus)
hold = math.log(2)*num(v.R_HOLD)*num(v.C_HOLD)
assert 9.7 < bus < 10.2 and .014 < hold < .017
show('Peak warning', f'{trip:.2f} V at the detector, about {bus:.1f} V on the bus, {below:.1f} dB below clipping. The hold node recovers to half in {1e3*hold:.0f} ms.')
p = run('peak')
assert p['low_level'] > 4.9 and max(p['warning'], p['positive']) < .1
assert min(p['clear'], p['final_clear']) > 4.5
assert .010 < p['red_on'] < .0115 and .030 < p['red_off'] < .045
show('Peak warning', f"a 5 V pulse stays green. A 4 ms, 10.5 V pulse of either sign lights red for {1000*(p['red_off']-p['red_on']):.0f} ms.")
print('PASS')
