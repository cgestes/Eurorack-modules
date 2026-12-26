"""TAPAGE M2.0 / selected supply lines. BOM is aggregated from placed schematic symbols."""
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

for value,code in [('100R','C25076'),('1k','C11702'),('2k2','C25879'),('10k','C25744'),('100k','C25741')]:
    part(value,value,'Resistor_SMD:R_0402_1005Metric',code,'1% 62.5mW')
part('tip','1k / 250mW','Resistor_SMD:R_1206_3216Metric','C4410','1% 250mW at 70C • 125mW design limit • two per output')
part('BL','150R / 250mW','Resistor_SMD:R_1206_3216Metric','C17917','1% 250mW at 70C • LCD backlight • verify derating above 70C')
for key,code,package,note in [('10n','C15195','0402_1005','X7R 50V'),('100n','C307331','0402_1005','X7R 50V'),
        ('1u','C15849','0603_1608','X5R 50V'),('10u','C700527','1210_3225','X7R 25V bulk • verify DC bias')]:
    part(key,key,'Capacitor_SMD:C_'+package+'Metric',code,note)
part('led','Yellow','LED_SMD:LED_0603_1608Metric','C2986063','0603 • cathode pad 1')
part('D','SS14','Diode_SMD:D_SMA','C2480','40V 1A • stripe on K, pad 1')
part('Q','MMBT3904','Package_TO_SOT_SMD:SOT-23','C20526','1 B, 2 E, 3 C')
for model,code in [('74AHCT595','C554707'),('74HC165','C80696')]:
    part(model,model+'PW','Package_SO:TSSOP-16_4.4x5mm_P0.65mm',code,'Nexperia • '+('5V TTL input' if 'AHCT' in model else '3V3 CMOS'))
part('lcd','FH12A-12S-0.5SH','Tapage:Hirose_FH12A-12S-0.5SH_1x12-1MP_P0.50mm_Horizontal','C596811','Top contacts • 12 circuits • 0.3 mm tail')
part('glass','LCD assembly','', 'EastRising|ER-TFT018-3','1.8 inch • no touch • ST7735S • 12-pin',
     'https://www.buydisplay.com/128x160-1-8-inch-color-tft-lcd-display-with-st7735-controller-spi')
part('pico','Pico 2 / SC1632','Module:RaspberryPi_Pico_Common_THT','Raspberry Pi|SC1632','RP2350 A4 • installed headers • solder into Engine',
     'https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html')
part('buck','R-78E5.0-0.5','Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT','RECOM|R-78E5.0-0.5','500mA SIP-3',
     'https://recom-power.com/en/products/switching-regulators/switching-regulators-sip/rec-p-R-78E5.0-0.5.html')
for pins in (10,26):
    mpn=f'6120{pins}21621'
    part('idc'+str(pins),'WR-BHD '+str(pins),f'Tapage:Wurth_{mpn}',
         'Würth Elektronik|'+mpn,'Box header keyed vertical 2.54 mm','https://www.we-online.com/components/products/datasheet/'+mpn+'.pdf')
for tag,kind,mpn in [('plug','PinHeader','TSW-116-07-G-S'),('socket','PinSocket','SSW-116-01-G-S')]:
    part(tag,mpn,f'Connector_{kind}_2.54mm:{kind}_1x16_P2.54mm_Vertical','Samtec|'+mpn,'Vertical 1x16 • pin 1 toward top rail',
         'https://www.samtec.com/products/'+mpn.lower())
part('jack','PJ301M12','Tapage:PJ301M12','Thonk|PJ301M-12','Mono Thonkiconn • sleeve S, tip T, TN open',
     'https://www.thonk.co.uk/shop/thonkiconn/')
part('key','Thonk LP yellow','Tapage:SW_Tact_Low_Profile_LED_ExtraHoles','Thonk|Low-Profile LED Button - YELLOW',
     'Momentary • Ø5.5 actuator • locate all 3 feet','https://www.thonk.co.uk/shop/low-profile-led-buttons/')
part('enc','PEC12R-3220F-S0024','Tapage:RotaryEncoder_Bourns_Vertical_PEC12R-3220F-S0024','Bourns|PEC12R-3220F-S0024',
     '24 pulses, 24 detents, 6 mm D, axial leads • use wave process per Bourns','https://www.bourns.com/docs/product-datasheets/pec12r.pdf')
part('knob','White D shaft','', 'Thonk|KNOB_1900h_White_NO_LINE_D-SHAFT','Ø12 base, 16 tall • verify engagement',
     'https://www.thonk.co.uk/shop/white-no-line/')
parts['tp']=dict(value='TP',footprint='TestPoint:TestPoint_Pad_D1.0mm',maker='',mpn='',code='',spec='',url='')
