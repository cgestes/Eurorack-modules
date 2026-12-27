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
from assembly_data import load
from output_resistors import (MPN, LCSC, FOOTPRINT, RATING_W, RAIL_ENVELOPE_V,
                              TOLERANCE, REVIEW_AMBIENT_C, available_power)

ROOT=Path(__file__).resolve().parents[1]

def check():
    result={}
    expected={'hypster':8,'triple-sloth':11,'bongo-fury':3,'lets-splosh':16,
              'choral-generator':4,'razors':2,'valmorification':2,
              'beat-freqs':16,'bindubba':21,'divide-and-conquer':14}
    selected_count=0
    for slug,count in expected.items():
        root=ROOT/'modules'/slug;netfile=root/'electronics'/(slug+'.net')
        tree=ET.parse(netfile).getroot();pins=defaultdict(dict)
        values={c.attrib['ref']:c.findtext('value') for c in tree.findall('./components/comp')}
        for net in tree.findall('./nets/net'):
            for n in net.findall('node'):pins[n.attrib['ref']][n.attrib['pin']]=net.attrib['name']
        with (root/'bom.csv').open() as f:
            bom={ref:row for row in csv.DictReader(f) for ref in row['References'].split(',')}
        design=load(slug);outputs=[]
        jacks=[c['ref'] for c in design['controls'] if c['kind']=='jack' and c.get('output')]
        assert len(jacks)==count,(slug,jacks,count)
        for jack in jacks:
            out=pins[jack]['T']
            series=[r for r,p in pins.items() if r.startswith('R') and out in p.values() and 'GND' not in p.values() and values[r] in ('1k','2k2','4k7')]
            assert len(series)==1,(slug,jack,series)
            ref=series[0];resistance={'1k':1000,'2k2':2200,'4k7':4700}[values[ref]]
            assert (slug=='beat-freqs' and resistance==2200) or (slug=='triple-sloth' and resistance in (1000,4700)) or (slug not in ('beat-freqs','triple-sloth') and resistance==1000)
            worst=RAIL_ENVELOPE_V**2/(resistance*(1-TOLERANCE))
            if resistance==1000:
                part=design['parts'][ref]
                assert part['manufacturer_part_number']==MPN and part['power_rating_w']==RATING_W
                assert part['footprint']==FOOTPRINT==bom[ref]['Footprint']
                assert next(c for c in tree.findall('./components/comp') if c.attrib['ref']==ref).findtext('footprint')==FOOTPRINT
                assert MPN in bom[ref]['Notes'] and '0.25 W' in bom[ref]['Notes'] and bom[ref]['LCSC Part #']==LCSC
                assert worst<available_power(REVIEW_AMBIENT_C);selected_count+=1
                rating=RATING_W
            else:
                # Beat's 2k2 and Sloth's four 4k7 outputs retain 0.125 W parts.
                rating=.125;assert worst<rating
            outputs.append({'jack':jack,'series_resistor':ref,'resistance_ohms':resistance,
                            'short_to_ground_bound_w':round(worst,6),'specified_rating_w':rating})
        result[slug]={'native_netlist_sha256':hashlib.sha256(netfile.read_bytes()).hexdigest(),
                      'bom_sha256':hashlib.sha256((root/'bom.csv').read_bytes()).hexdigest(),
                      'outputs':outputs}
    with (ROOT/'collection-bom.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if MPN in r['Notes']]
    assert len(rows)==1 and rows[0]['Value']=='1k' and int(rows[0]['Total quantity'])==selected_count==77
    assert '>=0.125 W' not in rows[0]['Notes'],'Do not merge the higher-rated series parts with ordinary 1k resistors'
    output={'rail_envelope_v':RAIL_ENVELOPE_V,'resistor_tolerance_fraction':TOLERANCE,
            'method':'V^2 / (R * (1 - tolerance)); ignores beneficial driver and protection drops.',
            'limits':'Ground shorts only; the 85 C review envelope is not a measured temperature. Qualify real resistor/driver/board temperature and other faults on hardware.',
            'output_1k_part':{'mpn':MPN,'lcsc':LCSC,'footprint':FOOTPRINT,'rating_w':RATING_W,
                              'full_power_through_ambient_c':70,'zero_power_at_ambient_c':155,
                              'review_ambient_c':REVIEW_AMBIENT_C,'derated_power_w':available_power(REVIEW_AMBIENT_C)},
            'hardware_verified':False,'higher_rated_parts':selected_count,'modules':result}
    (ROOT/'validation/rhythm-output-ratings.json').write_text(json.dumps(output,indent=2)+'\n')
    print('97 output series resistors checked; 77 x 1k use the specified 1206 0.25 W part and pass the 85 C derating calculation.')

if __name__=='__main__':check()
