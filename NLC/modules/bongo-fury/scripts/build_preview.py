"""Offline HTML design review and true-size mechanical PDF."""
from pathlib import Path
import base64
import csv
import html
import json
from collections import defaultdict
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.utils import ImageReader
from design import *
ROOT=Path(__file__).resolve().parents[1]

def data(name): return 'data:image/svg+xml;base64,'+base64.b64encode((ROOT/'preview'/name).read_bytes()).decode()

def bom():
    import sys
    sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
    from assembly_data import load
    from review import bom as shared_bom
    d=load('bongo-fury');shared_bom(d)
    return d['parts']

def pdf():
    import sys
    sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
    from assembly_data import load
    from review import fit
    fit(load('bongo-fury'))

def main():
    parts=bom();pdf()
    template=(ROOT/'scripts/preview.template.html').read_text()
    mapping={'ASSEMBLED':data('panel-assembled.svg'),'BARE':data('panel-bare.svg'),'COPPER':data('pcb-copper.svg')}
    mapping['HOLES']=json.dumps([{'label':n,'x':x,'y':y,'w':w,'h':h} for n,x,y,w,h in holes()])
    mapping['DRC']=json.dumps({name:json.loads((ROOT/'validation'/f'{name}.json').read_text()) for name in ('erc','pcb-drc','panel-drc')})
    for key,value in mapping.items():template=template.replace('@@'+key+'@@',value)
    (ROOT/'preview/index.html').write_text(template)
    print('Wrote offline browser preview, BOM and 1:1 fit-check PDF.')

if __name__=='__main__':main()
