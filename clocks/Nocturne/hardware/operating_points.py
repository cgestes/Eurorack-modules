"""Resistive, DC design checks only. Run after verify.py. No semiconductor models."""
from pathlib import Path
import math
import csv
import json

root = Path(__file__).parent
bom = {ref: row for row in csv.DictReader(open(root/'BOM.csv')) for ref in row['Designators'].split()}
def r(index):
    val=bom[f'R{index}']['Value'].split()[0]
    return float(val.replace('k','.'))*1000 if 'k' in val else float(val.rstrip('R'))

# Use extremes of the 1% passives independently. The headroom must cover
# active parts, cable charging and transitions. These allowances are not loads.
high, low = 5.25, 3.465
checks={}
def record(key, value):
    checks[key] = round(value,6)
def current_ma(v,ohms):
    return 1000*v/(ohms*.99)
def divider(a,b):
    return b/(a+b)

for i in range(6):
    assert [r(n+i) for n in (10,16,22,28,50,56)]==[27000,27000,10000,1000,100000,2200]
    assert [r(n+2*i) for n in (62,63)]==[1000,1000]
    assert all(bom[f'R{n+2*i}']['JLCPCB']=='C4410' for n in (62,63))
for i in range(3):
    assert [r(n+i) for n in (40,43,46)]==[100000,27000,100]
    assert bom['C'+str(7+i)]['Value']=='10n'
top,bottom = r(40), r(43)
tau=1e-8/(1/top+1/bottom)
record('cv_impedance_kohm',(top+bottom)/1000)
record('cv_tau_us',tau*1e6)
record('cv_cutoff_hz',1/(2*math.pi*tau))
record('cv_adc_10v_low_v',10*divider(1.01*top,.99*bottom))
record('cv_adc_10v_nominal_v',10*divider(top,bottom))
record('cv_adc_10v_high_v',10*divider(.99*top,1.01*bottom))
record('cv_adc_12v_high_v',12*divider(.99*top,1.01*bottom))
# Conservative current through the input resistor, assuming clamp at zero.
record('cv_minus_12v_clamp_bound_ma',current_ma(12,top))
record('trig_minus_12v_clamp_bound_ma',current_ma(12,r(10)))
record('trig_series_at_12v_mw',12*current_ma(12,r(10)))
record('trig_base_3v3_assuming_vbe_0v8_ua',1e6*((3.3-.8)/(r(10)*1.01)-.8/(r(16)*.99)))

# Give LEDs zero forward voltage and ignore supply diode drops for upper
# bounds. Include the X pulldowns even though Tapage drives them directly.
series = r(62)+r(63)
record('short_to_gnd_per_channel_ma',current_ma(high, series))
record('opposing_minus12_per_channel_ma', current_ma(high+12,series))
record('opposing_minus12_per_resistor_mw',checks['opposing_minus12_per_channel_ma']**2*r(62)*1.01/1000)
record('ideal_driver_100k_receiver_fraction',divider(series,100000))
record('ideal_driver_10k_receiver_fraction',divider(series,10000))
record('v5_six_shorts_lamps_bleed_x_bound_ma',
       6*(current_ma(high,series)+current_ma(high,r(56))+current_ma(high,r(50)))+current_ma(high,r(1)))
record('v3_six_collectors_and_bleed_bound_ma',6*current_ma(low,r(22))+current_ma(low,r(2)))
assert checks['v5_six_shorts_lamps_bleed_x_bound_ma']<50
assert checks['v3_six_collectors_and_bleed_bound_ma']<25
assert checks['opposing_minus12_per_resistor_mw'] < 125
assert checks['trig_series_at_12v_mw'] < 31.25
(root/'checks/operating_points.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Resistive bounds passed. Still qualify active loads, injection and driver stress.')
