"""One assembly view for the shared projects and the original Bongo capture."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]

def load(slug):
    if slug!='bongo-fury':return json.loads((ROOT/slug/'design.json').read_text())
    parts=json.loads((ROOT/slug/'components.json').read_text());controls=[]
    for ref,part in parts.items():
        value=part['value']
        kind=('POT' if ref.startswith('RV') else 'R' if ref.startswith('R') else
              'C' if ref.startswith('C') else 'TL072' if ref.startswith('U') else
              'POWER' if ref=='J1' else 'JACK' if ref.startswith('J') else
              'SCHOTTKY' if ref in ('D1','D2') else 'LED5' if value=='5mm RED' else
              'Z' if value.startswith('ZMM') else 'D')
        part['kind']=kind
        if kind in ('POT','JACK','LED5'):
            voice=int(''.join(c for c in ref if c.isdigit()))//100
            which=int(''.join(c for c in ref if c.isdigit()))%100
            if kind=='POT':x=(10.15,30.15)[which-1];y=(24.,58.,92.)[voice-1];label=('ENV','FREQ')[which-1];hole=7.5
            elif kind=='JACK':x=(5.5,15.2,34.8)[which-1];y=(41.,75.,109.)[voice-1];label=('TRIG','CV','OUT')[which-1];hole=6.4
            else:x=25.1;y=(41.,75.,109.)[voice-1];label='';hole=5.2
            controls.append(dict(ref=ref,kind={'POT':'pot','JACK':'jack','LED5':'led'}[kind],x=x,y=y,label=label,hole=hole,output=kind=='JACK' and which==3))
    output_nets={parts[c['ref']]['pins']['T'] for c in controls if c['kind']=='jack' and c['output']}
    for p in parts.values():
        if p['kind']=='R' and p['value']=='1k' and set(p['pins'].values()) & output_nets:
            p.update(power_rating_w=.5,manufacturer_part_number='CRCW08051K00FKEAHP')
    return dict(slug=slug,name='BONGO FURY',hp=8,width=40.3,height=128.5,board=[.7,10.,38.9,108.5],
                credit='Andrew Fitch / Nonlinearcircuits',parts=parts,controls=controls,
                notes=['Three Twin-T voices; voice 3 clipping diodes are DNP, with no paste apertures.',
                       'Corrected Alpha bracket slots; local bypassing and dual-rail protection.'])
