#!/usr/bin/env python3
"""Calculations and small SPICE models of the Doseur family. Run with Python 3 and ngspice.

Component values come from shared/tools/values.py. Amplifiers are ideal, so noise and distortion are not covered.
"""
from pathlib import Path
import csv, itertools, math, re, subprocess, sys, tempfile
assert __debug__, "Do not disable assertions."
here = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(here.parents[1]/'tools'))
import values as v
from projects import PRODUCTS, set_job
from stress_check import phone_load, detector_cases
from values import num
assert (here/'values.inc').read_text() == v.spice(), 'values.inc is stale. Run shared/tools/update_kicad.py.'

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
assert -22.4 < a['phones_db_32'] < -21.4 and -18.6 < a['phones_db_250'] < -17.6
assert a['phones_bass_32'] > a['phones_db_32']-0.10
# Normalize to the actual bus. The two ngspice load cases share an ideal voltage source.
for load in (32, 250):
    demand = v.BUS_CLIP*10**((a[f'phones_db_{load}']-a['bus_db'])/20)/load
    assert math.isclose(demand, phone_load(v.BUS_CLIP, 'sine', load)[0], rel_tol=.001)
clip, watts, tj = phone_load(v.BUS_CLIP, 'square', 32)
high, _, hot = phone_load(v.BUS_CLIP, 'square', 32, 1.20)
assert high < .035 and hot < 135, (high, hot)  # regression bounds for this specific screening case
show('Phones', f"{a['phones_db_32']:.1f} dB into 32 ohm ({a['phones_bass_32']:.1f} at 20 Hz), {a['phones_db_250']:.1f} dB into 250 ohm at maximum.")
show('Phones', f"Both channels, {v.BUS_CLIP} Vpk square bus, 32 ohm each, 40 C ambient. Estimated {1e3*clip:.1f} mA/side, {watts:.3f} W package, Tj {tj:.1f} C. "
     f"With +20% pot: {1e3*high:.1f} mA/side, Tj {hot:.1f} C. Verify on hardware.")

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

# 3. Mute ramp and the fast Doseur CV path
m = run('mute')
for key, start, lo, hi, text in [('to_20', 1, 0.5, 2.5, 'open to -20 dB'), ('to_3', 1, 4, 10, 'open to -3 dB'), ('to_1', 1, 12, 30, 'open to -1 dB'),
                                 ('close_20', 51, 2.5, 5, 'close to -20 dB'), ('close_60', 51, 10, 18, 'close to -60 dB')]:
    solo, linked = [1000*m[x+'_'+key]-start for x in ('bare', 'fit')]
    assert lo < solo < hi and lo < linked < hi, (key, solo, linked)
    show('Mute', f'{text} {solo:.2f} ms alone, {linked:.2f} ms with Doseur CV')
idle = [m[x+'_idle']/v.VC_LAW for x in ('bare', 'fit')]
assert max(idle) < 0.25, idle
show('Mute', f'attenuation left 49 ms after opening: {idle[0]:.2f} dB alone, {idle[1]:.2f} dB with Doseur CV')
boot = [-m[f'boot_{ms}']/v.VC_LAW for ms in (1, 10, 50)]
assert -8 < boot[0] < -5 and boot[1] < -45 and boot[2] < -90
show('Startup', f'Empty mute capacitor, step command: {boot[0]:.1f} dB after 1 ms, {boot[1]:.1f} after 10 ms, {boot[2]:.1f} after 50 ms.')
for target in (60, 90):
    step, slow = (1000*m[f'{edge}_{target}']-1 for edge in ('boot', 'slow'))
    assert 0 < step < slow < 40 and 2 < slow-step < 3
    show('Startup', f'Time to -{target} dB: {step:.1f} ms with step, {slow:.1f} ms with 5 ms ramp. Rail sequencing excluded.')
rise, fall = (m['fast_rise']-0.020)*1e6, (m['fast_fall']-0.025)*1e6
assert 5 < rise < 100 and 5 < fall < 100
show('Doseur CV path', f'step response 0 to 90% {rise:.0f} us, 100 to 10% {fall:.0f} us')

# 4. Left/right match and a Doseur CV driving an unpowered Doseur
offset = 2*0.0016/v.VC_LAW
fault = 5.25/(num(v.R_CVF)+num(v.R_LEG))
assert offset < 0.10 and fault < 1e-4
show('Tracking', f'TLV9064 offset adds at most {offset:.3f} dB per side. The SSI2164 adds about 0.07 dB typical. Current into an unpowered Doseur input {1e6*fault:.0f} uA.')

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
    preloads = 2 if module == 'B-CV' else 1
    logic = IQ['TLV9064']*n['TLV9064']+1e3*(knobs+preloads*v.VCC/load)+6             # 6 mA for the regulator itself
    show('Supply', f'{v.DISPLAY[module]} idle, typical: {audio+logic:.0f} mA on +12 V'+(f', {audio:.0f} mA on -12 V' if audio else ''))

# Doseur CV P2. Check the actual order, including both independent minimum loads.
with (set_job(PRODUCTS['B-CV'])/'BOM.csv').open(encoding='utf-8') as f:
    cv_order = {ref: (row['Comment'], row['Footprint'], row['JLCPCB Part #'])
                for row in csv.DictReader(f) for ref in row['Designator'].split(',')}
for i in range(1,7):
    assert cv_order[f'R{i}02'] == (v.R_CLAMP, 'R_0402_1005Metric', 'C7209894'), 'Review CV clamp rating'
    # The common-mode calculation below relies on the ordered 0.1% grades.
    for j in (4,7,8):
        assert cv_order[f'R{i}{j:02}'] == (v.R_K, 'R_0402_1005Metric', 'C852472')
    for j in (3,5,6,9,22,23):
        assert cv_order[f'R{i}{j:02}'] == (v.R_PANF, 'R_0402_1005Metric', 'C7431048')
for ref in ('R706','R707'):
    assert cv_order[ref] == (v.R_PRELOAD, 'R_0603_1608Metric', 'C23179')
assert (num(v.R_CLAMP),load) == (2200,470)
# Bound both polarities without assuming any diode drop or amplifier quiescent current.
r_min = num(v.R_CLAMP)*.99
rating = .125  # Yageo AC0402FR-7W2K2L
power = 12**2/r_min
pushed = 6e3*(12-4.75)/r_min
sink = 2e3*4.75/(load*1.01)
preload_power = 5.25**2/(load*.99)
assert power < .6*rating and pushed < sink and preload_power < .100, (power,pushed,sink,preload_power)
show('Doseur CV clamps', f'-12 V, -1% R, zero diode drop: {1000*power:.2f} mW per 125 mW 0402. '
     f'Six +12 V inputs at +4.75 V feed at most {pushed:.3f} mA. R706 and R707 alone draw at least {sink:.3f} mA. '
     f'At 5.25 V and -1% each dissipates {1000*preload_power:.2f} mW per 100 mW 0603.')

# Bound the balance pins at saturation as well as in closed loop. GL- tracks
# VMID in the linear region. Its low extreme occurs with GL driven high.
# GR+ is a passive divider. GR- always lies between ground and the rail.
assert num(v.R_K)*2 == num(v.R_BAL) == num(v.R_PANF) == 200000
low, high = math.inf, -math.inf
for rail, k, bal, *res in itertools.product((4.75,5.25),(0,1),(-5,5),
        *[rng(num(r),.001) for r in (v.R_K,v.R_BAL,v.R_PANF)]):
    def divider(third):
        return sum(x/r for x,r in zip((k*rail,bal,third),res))/sum(1/r for r in res)
    # Allow 100 mV output swing loss at either end of the GL amplifier.
    gr = divider(rail)
    low = min(low,gr,divider(rail-.1))
    high = max(high,gr-rail,divider(.1)-rail)
assert low > -.1 and high < .1, (low,high)
show('Doseur CV balance', f'BAL +/-5 V, rail 4.75 to 5.25 V, 0.1% resistors and 100 mV swing allowance. '
     f'Pin limits {low:.4f} V to VCC+{high:.4f} V, inside the 100 mV input allowance.')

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
# Start each pulse with a discharged envelope. A previous loud signal can mask a slow attack.
cases = [(sign, f'PULSE(0 {sign*10.5} 1m 1u 1u 100u 100m)') for sign in (-1, 1)]
short_pulses = list(detector_cases(v.R_MOUT, cases))
assert len(short_pulses) == 2 and all(m > .010 and h < 1.0 for _, m, h in short_pulses), short_pulses
show('Peak warning', f"Isolated +/-10.5 V, 100 us pulses. Minimum comparator margin {1e3*min(x[1] for x in short_pulses):.1f} mV, "
     f"worst HOLD minimum {max(x[2] for x in short_pulses):.3f} V in the nominal model.")
for supply in (4.75, 5.25):
    pulses = [(pk, f'PULSE(0 {pk} 1m 1u 1u 100u 100m)') for pk in (5, 10.5, v.BUS_CLIP)]
    low, near, full = detector_cases(v.R_MOUT, pulses, supply)
    assert low[1] < 0 and low[2] > supply-.1 and full[1] > .01 and full[2] < 1
    show('Peak warning', f'{supply} V rail, 100 us. Comparator margin {1e3*near[1]:+.1f} mV at 10.5 V and '
         f'{1e3*full[1]:+.1f} mV at {v.BUS_CLIP} V. Negative means no trip.')
print('PASS')
