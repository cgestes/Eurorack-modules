"""Check Valmorification current-steering direction from native KiCad pin nets.

This is a DC half-cycle test with generic complementary BJTs and ideal voltage
sources. It tests control direction, not oscillation, timing accuracy or TL074
behaviour. Run after exporting modules/valmorification/electronics/valmorification.net.
"""
from pathlib import Path
import hashlib
import json
import math
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]


def main():
    native=ROOT/'modules/valmorification/electronics/valmorification.net'
    xml=ET.parse(native).getroot()
    refs=('Q1','Q2','Q3','Q4')
    values={c.attrib['ref']:c.findtext('value') for c in xml.findall('./components/comp')}
    pins={}
    for net in xml.findall('./nets/net'):
        for node in net.findall('node'):
            pins[node.attrib['ref'],node.attrib['pin']]=net.attrib['name']
    actual={r:values[r] for r in refs}
    assert actual=={'Q1':'BC857','Q2':'BC847','Q3':'BC857','Q4':'BC847'},actual
    assert values['D2']=='1N4148W'
    assert pins['D2','1']==pins['D1','2'] and pins['D2','2']==pins['D1','1']=='GND','LED protection must be antiparallel'
    out=ROOT/'modules/valmorification/validation/current-steering';out.mkdir(exist_ok=True)
    result={'native_netlist_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
            'method':'DC half-cycles: servo held at +/-8 V through 10k; summing node held at 0 V; one control base raised by 20 mV.',
            'models':'Generic complementary BJT models: IS=1e-14 A, BF=200, VAF=100 V. Not manufacturer models.',
            'limitations':'Control-current direction only; no full oscillator, op-amp, leakage, noise, timing or hardware qualification.',
            'native_transistor_values':actual,'variants':{}}
    for variant,types in [('original_A0',{'Q1':'BC847','Q2':'BC857','Q3':'BC847','Q4':'BC857'}),('corrected',actual)]:
        measurements={}
        for phase,servo in [('rise',-8),('fall',8)]:
            raw={}
            for control,node in [('rest',None),('FREQ','RATE_B'),('RISE','RISE_B'),('FALL','FALL_B')]:
                lines=['Valmorification qualitative current steering',f'VSERVO SERVO 0 {servo}',
                       'RDRIVE SERVO DRIVE 10k','VSUM INT_SUM 0 0']
                for n in ('RATE_B','RISE_B','FALL_B'):lines.append(f'V{n} {n} 0 {0.02 if node==n else 0}')
                for ref in refs:
                    terminals=[pins[ref,str(i)] for i in (3,1,2)]
                    terminals=['0' if n=='GND' else n for n in terminals]
                    lines.append(ref+' '+' '.join(terminals)+(' NTYPE' if types[ref]=='BC847' else ' PTYPE'))
                lines+=['.model NTYPE NPN(IS=1e-14 BF=200 VAF=100)',
                        '.model PTYPE PNP(IS=1e-14 BF=200 VAF=100)',
                        '.control','op','print i(VSUM)','quit','.endc','.end']
                deck=out/f'{variant}-{phase}-{control.lower()}.cir';deck.write_text('\n'.join(lines)+'\n')
                completed=subprocess.run(['ngspice','-b',str(deck)],capture_output=True,text=True,check=True)
                found=re.search(r'i\(vsum\)\s*=\s*([-+\d.eE]+)',completed.stdout,re.I)
                assert found,completed.stdout
                raw[control]=-float(found.group(1))
            expected_sign=1 if phase=='rise' else -1
            assert all(v*expected_sign>0 for v in raw.values()),(variant,phase,raw)
            measurements[phase]={'integrator_current_A':raw,
                                 'relative_slope_magnitude':{k:round(abs(v/raw['rest']),6) for k,v in raw.items()}}
        result['variants'][variant]=measurements
    good=result['variants']['corrected'];old=result['variants']['original_A0']
    for phase in ('rise','fall'):
        assert good[phase]['relative_slope_magnitude']['FREQ']>1.1
        assert old[phase]['relative_slope_magnitude']['FREQ']<.9
    assert good['rise']['relative_slope_magnitude']['RISE']<.9
    assert good['fall']['relative_slope_magnitude']['FALL']<.9
    assert math.isclose(good['rise']['relative_slope_magnitude']['FALL'],1,abs_tol=1e-5)
    assert math.isclose(good['fall']['relative_slope_magnitude']['RISE'],1,abs_tol=1e-5)
    result['expected_control_directions_pass']=True
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({v:{p:d['relative_slope_magnitude'] for p,d in phases.items()}
                      for v,phases in result['variants'].items()},indent=2))


if __name__=='__main__':main()
