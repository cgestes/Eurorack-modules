"""Locked SMT purchasing choices, shared by human BOMs and JLCPCB exports.

Catalogue stock is a dated observation, never a reservation or qualification.
Mechanical parts are assembled manually after reflow and require a dry fit.
"""
from functools import lru_cache
from pathlib import Path
import json
from output_resistors import MPN as OUTPUT_MPN

ROOT=Path(__file__).resolve().parents[1]

@lru_cache(None)
def catalog():return json.loads((ROOT/'assembly-parts.json').read_text())

def key(part):
    k,v=part['kind'],part['value']
    if k=='R' and part.get('manufacturer_part_number')==OUTPUT_MPN:return 'R|1k|1206|0.25W'
    if k=='TL074':return k+'|'+('TSSOP' if 'TSSOP' in part['footprint'] else 'SOIC')
    return k+'|'+v

def selection(part):
    if part.get('manual_smd'):return None
    return catalog()['parts'].get(key(part))

def manual(part,slug):
    k,v=part['kind'],part['value']
    result={'manufacturer':'','mpn':'','supplier_code':'','assembly':'Manual after reflow'}
    if part.get('manual_smd') and v=='CD40193BNSR':
        return {'manufacturer':'Texas Instruments','mpn':'CD40193BNSR','supplier_code':'Mouser 595-CD40193BNSR','assembly':'Manual SMD after reflow (user-sourced)'}
    if k=='TP':return {**result,'assembly':'Bare test pad; no purchase'}
    if k=='JACK':result.update(manufacturer='Thonk',mpn='PJ301M-12',supplier_code='Thonkiconn PJ301M-12')
    elif k=='POT':
        if part['footprint'].endswith('A4729'):mpn,code='RD901F-40-15K-B100K','Tayda A-4729'
        elif v=='B10k':mpn,code='RD901F-40-15R1-B10K','Tayda A-1847'
        else:mpn,code='RD901F-40-15R1-B100K-00D','Tayda A-1848'
        result.update(manufacturer='Alpha',mpn=mpn,supplier_code=code)
    elif k=='SWITCH':result.update(manufacturer='Tayda supplied',mpn='MTS-103' if v=='ON-OFF-ON' else 'MTS-102',supplier_code='Tayda A-5108' if v=='ON-OFF-ON' else 'Tayda A-4567')
    elif k=='TRIM':result.update(manufacturer='Bourns',mpn='3296W-1-'+('103LF' if v.startswith('10k') else '104LF'))
    elif k=='BBD':result.update(manufacturer='Coolaudio',mpn='V3207D')
    elif k=='VACTROL':result.update(manufacturer='Advanced Photonix',mpn='NSL-32')
    elif k=='LED3':result.update(manufacturer='Kingbright',mpn='L-934SRC-H' if slug=='lets-splosh' else 'L-934ID')
    elif k=='LED5':result.update(manufacturer='Kingbright',mpn='L-53HD')
    elif k=='BILED':result.update(manufacturer='Kingbright',mpn='L-57EGW')
    elif k=='POWER':
        if 'UNSHROUDED' in v:result.update(manufacturer='Harwin',mpn='M20-9980546')
        else:result.update(mpn='2x5 2.54mm keyed box header; 0.64mm pins',supplier_code='Supplier lock pending physical fit')
    return result
