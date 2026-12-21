"""Check output resistor purchasing requirements against native KiCad nets.

This is a conservative short-to-ground resistor-power calculation, not a
simulation of transistor/op-amp current limiting or a hardware thermal test.
"""
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
MPN='CRCW08051K00FKEAHP'
RAIL_ENVELOPE_V=12.6
TOLERANCE=.01

def check():
    result={}
    expected={'beat-freqs':(16,[],2200),
              'bindubba':(16,list(range(21,26)),1000),
              'divide-and-conquer':(14,[],1000)}
    selected_count=0
    for slug,(gates,analogue,resistance) in expected.items():
        root=ROOT/slug;netfile=root/'electronics'/(slug+'.net')
        tree=ET.parse(netfile).getroot();pins=defaultdict(dict)
        values={c.attrib['ref']:c.findtext('value') for c in tree.findall('./components/comp')}
        for net in tree.findall('./nets/net'):
            for n in net.findall('node'):pins[n.attrib['ref']][n.attrib['pin']]=net.attrib['name']
        with (root/'bom.csv').open() as f:
            bom={ref:row for row in csv.DictReader(f) for ref in row['References'].split(',')}
        design=json.loads((root/'design.json').read_text());outputs=[]
        for jack in [f'J{100+n}' for n in range(1,gates+1)]+[f'J{n}' for n in analogue]:
            out=pins[jack]['T']
            series=[r for r,p in pins.items() if r.startswith('R') and out in p.values() and 'GND' not in p.values()]
            assert len(series)==1,(slug,jack,series)
            ref=series[0];assert values[ref]==('2k2' if resistance==2200 else '1k')
            worst=RAIL_ENVELOPE_V**2/(resistance*(1-TOLERANCE))
            if resistance==1000:
                part=design['parts'][ref]
                assert part['manufacturer_part_number']==MPN and part['power_rating_w']==.5
                assert MPN in bom[ref]['Notes'] and '0.5 W' in bom[ref]['Notes']
                assert worst<part['power_rating_w'];selected_count+=1
                rating=.5
            else:
                # Beat Freqs retains its 2k2 divider and >=0.125 W parts.
                rating=.125;assert worst<rating
            outputs.append({'jack':jack,'series_resistor':ref,'resistance_ohms':resistance,
                            'short_to_ground_bound_w':round(worst,6),'specified_rating_w':rating})
        result[slug]={'native_netlist_sha256':hashlib.sha256(netfile.read_bytes()).hexdigest(),
                      'bom_sha256':hashlib.sha256((root/'bom.csv').read_bytes()).hexdigest(),
                      'outputs':outputs}
    with (ROOT/'collection-bom.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if MPN in r['Notes']]
    assert len(rows)==1 and rows[0]['Value']=='1k' and int(rows[0]['Total quantity'])==selected_count==35
    assert '>=0.125 W' not in rows[0]['Notes'],'Do not merge the higher-rated series parts with ordinary 1k resistors'
    output={'rail_envelope_v':RAIL_ENVELOPE_V,'resistor_tolerance_fraction':TOLERANCE,
            'method':'V^2 / (R * (1 - tolerance)); ignores beneficial driver and protection drops.',
            'limits':'Ground shorts only; resistor thermal derating and real driver/board temperature require bench checks.',
            'hardware_verified':False,'higher_rated_parts':selected_count,'modules':result}
    (ROOT/'validation/rhythm-output-ratings.json').write_text(json.dumps(output,indent=2)+'\n')
    print('51 output series resistors checked; 35 x 1k use the specified 0.5 W part and remain separate in the combined BOM.')

if __name__=='__main__':check()
