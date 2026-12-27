"""Export three S7.5 KiCad projects into a combined 23-sheet PDF (uses pypdf if present, else pdfunite)."""
import shutil, subprocess, tempfile
from pathlib import Path
from projects import project
from verify import cli,here

out=here/'review/Rastouille-S7.5.pdf'
out.parent.mkdir(parents=True,exist_ok=True)
sections={
 'Core':['Interface','Power and reference','Converter power and reset','Pico 2, SPI0, shift bus and I2C',
         'Pitch buffers','16-bit CV, CLK and RST inputs','16-bit CV outputs','Protected CV and EOR drivers','Trigger receivers','X cable and buffers','Gate comparators','Edge memory and scan','Core test points'],
 'Panel':['Interface','Pots and ADC buses','Illuminated buttons, encoder and display','CV1-4, CLK and RST jack inputs',
          'TRIG, OUT and EOR jacks','Ten clamped 1% plug detectors','2x 74HCS165 digital readout','X presence and control inputs','Panel test points'],
 'X':['Four wipers and CV5-6']}

with tempfile.TemporaryDirectory() as work:
    pdfs=[]
    for board in sections:
        name='Rastouille-'+board
        dst=Path(work)/(name+'.pdf')
        subprocess.run([cli,'sch','export','pdf','--exclude-pdf-property-popups','-o',str(dst),str(project(name)/(name+'.kicad_sch'))],check=True,stderr=subprocess.DEVNULL)
        pdfs.append((board,dst))
    try:
        from pypdf import PdfReader, PdfWriter
        writer=PdfWriter()
        for board,dst in pdfs:
            start=len(writer.pages)
            writer.append(str(dst),import_outline=False)
            parent=writer.add_outline_item('Rastouille S7.5  /  '+board,start)
            for i,title in enumerate(sections[board]):writer.add_outline_item(title,start+i,parent=parent)
        writer.add_metadata({'/Title':'Rastouille S7.5  /  Core, Panel and X schematics','/Author':'MODUL.ARCORE'})
        with out.open('wb') as f:writer.write(f)
        pdf=PdfReader(out)
        assert len(pdf.pages)==23
        print(out,'23 pages merged with pypdf outline')
    except ImportError:
        unite=shutil.which('pdfunite')
        assert unite,'Install pypdf or pdfunite to merge PDFs'
        subprocess.run([unite,*[str(d) for _,d in pdfs],str(out)],check=True)
        print(out,'23 pages merged with pdfunite')
