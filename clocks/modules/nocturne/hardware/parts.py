"""NOCTURNE N1.0 / selected supply lines. BOM is aggregated from placed schematic symbols."""
from pathlib import Path
import json

root = Path(__file__).parent
stock = json.loads((root/'jlc.json').read_text())
parts = {}
def part(key, value, fp, source, spec='', url=''):
    if source in stock:
        j = stock[source]
        mfr, mpn = j['componentBrandEn'], j['componentModelEn']
        url = 'https://jlcpcb.com/partdetail/'+source
    else:
        mfr,mpn = source.split('|')
        source = ''
    parts[key]=dict(value=value,footprint=fp,maker=mfr,mpn=mpn,code=source,spec=spec,url=url)

for value,code in [('100R','C25076'),('1k','C11702'),('2k2','C25879'),('10k','C25744'),('27k','C25771'),('100k','C25741')]:
    part(value,value,'Resistor_SMD:R_0402_1005Metric',code,'1% 62.5mW')
part('tip','1k / 250mW','Resistor_SMD:R_1206_3216Metric','C4410','1% 250mW at 70C. Design ceiling 125mW. Two per output')
for key,code,package,note in [('10n','C15195','0402_1005','X7R 50V'),('100n','C307331','0402_1005','X7R 50V'),('1u','C15849','0603_1608','X5R 50V')]:
    part(key,key,'Capacitor_SMD:C_'+package+'Metric',code,note)
part('D','SS14','Diode_SMD:D_SMA','C2480','40V 1A. Cathode 1')
part('Q','MMBT3904','Package_TO_SOT_SMD:SOT-23','C20526','1 B, 2 E, 3 C')
part('clamp','BAT54S','Package_TO_SOT_SMD:SOT-23','C47546','1 GND, 2 logic rail, 3 junction')
pkg='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
part('hex','74AHC14PW',pkg,'C138310','AHC Schmitt. Do not substitute AHCT')
part('quad','TLV9004',pkg,'C2058050','RRIO, unity gain stable')
part('idc','WR-BHD 26','Nocturne:Wurth_61202621621','Würth Elektronik|61202621621','Keyed 2x13. Mate to Tapage J2','https://www.we-online.com/components/products/datasheet/61202621621.pdf')
part('jack','PJ301M12','Nocturne:PJ301M12','Thonk|PJ301M-12','Thonkiconn, TN open','https://www.thonk.co.uk/shop/thonkiconn/')
part('led','Yellow','LED_THT:LED_D3.0mm','Kingbright|L-934LYD','Low current 3 mm. Cathode 1. Set height through panel','https://leds-and-more.de/mediafiles/Sonstiges/3mm/Kingbright_L-934LYD.pdf')
parts['tp']=dict(value='TP',footprint='TestPoint:TestPoint_Pad_D1.0mm',maker='',mpn='',code='',spec='',url='')
