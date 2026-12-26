"""Export both KiCad projects with working sheet links and a combined outline."""
import subprocess, tempfile
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from verify import cli,here
out=here/'output/pdf/Rastouille-S6.1.pdf'
out.parent.mkdir(parents=True,exist_ok=True)
sections={
 'Core':['Interface','Power and reference','Converter power and reset','Pico 2 and serial buses','16-bit CV inputs','16-bit CV outputs','Protected jack drivers','Trigger receivers','Core test points'],
 'Panel':['Interface','Pots and ADC buses','Keys, encoder and display','CV jack inputs','Trigger plugs and outputs','Plug detectors','Plug and key readout','Panel test points']}
with tempfile.TemporaryDirectory() as work:
    writer=PdfWriter()
    for board,titles in sections.items():
        name='Rastouille-'+board
        dst=Path(work)/(name+'.pdf')
        subprocess.run([cli,'sch','export','pdf','--exclude-pdf-property-popups','-o',str(dst),str(here/name/(name+'.kicad_sch'))],check=True)
        start=len(writer.pages)
        writer.append(str(dst),import_outline=False)
        parent=writer.add_outline_item('Rastouille  /  '+board,start)
        for i,title in enumerate(titles):writer.add_outline_item(title,start+i,parent=parent)
    writer.add_metadata({'/Title':'Rastouille S6.1  /  Core and panel schematics','/Author':'MODUL.ARCORE'})
    with out.open('wb') as f:writer.write(f)
pdf=PdfReader(out)
assert len(pdf.pages)==17
for base,n in [(0,9),(9,8)]:
    links=[a.get_object().get('/Dest') for a in pdf.pages[base].get('/Annots',[])]
    targets={d[0].idnum for d in links if d}
    assert {pdf.pages[base+i].indirect_reference.idnum for i in range(1,n)}<=targets
print(out,'17 pages and 15 sheet destinations verified')
