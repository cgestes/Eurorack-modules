from arrange import *

class A2(Study):
    def part(self,key,kind,x,y,name,body,r,visual,more='',hole=3.2):
        if kind=='jack' and key.startswith('in'):more=f'data-ch="{key[2]}"'
        if key=='phones':body=(-8.65,-6.41,13.75,12.82)
        if key=='hpjack':body=(-5.25,-4.6,10.5,11.05)   # the jack body. Above it only the 2.5 mm wide sleeve pin sticks out
        super().part(key,kind,x,y,name,body,r,visual,more,hole)
    def led(self,key,x,y,name,muted=False,level=100):
        power=math.sqrt(level/100)
        v=circle(0,0,1.30,'#111513','#856e47',.19)+circle(0,0,1.01,'#25272a' if key.startswith('sig') else '#273b35')
        v+=f'<g class="lit" opacity="{fmt(power if not muted else 0)}">'+circle(0,0,2.48,gr('glow'))+circle(0,0,.98,gr('lamp'))+'</g>'
        if key.startswith('sig'):
            v+=f'<g class="muted" opacity="{fmt(power if muted else 0)}">'+circle(0,0,2.48,gr('redglow'))+circle(0,0,.98,gr('redlamp'))+'</g>'
        self.part(key,'led',x,y,name,(-.8,-1.45,1.6,2.9),1.25,v,more=f'data-ch="{key[-1]}"' if key.startswith("sig") else '',hole=1.25)
    def controls(self):
        a=self.art.append
        l,r,x,g=self.l,self.r,MODE,self.g   # J703 under the toggles: clear of the second pin row of the dual pot
        mid=(l+r)/2
        a(path('M1.25 58h47.98','#9b8256',.18))
        for n,y in enumerate(Y,1):
            self.pair(l,r,y)
            a(label(mid,y+2.76,str(n),2.33,1.95,G))
            a(label(self.number,y,str(n),3.52,2.91))
            muted=n in [3,5]
            self.led(f'sig{n}',self.light,y-4.73,f'Input {n} · pre-mute L/R level · green open / red muted / dark silent',muted,[100,16,100,0,16,100][n-1])
            for pos,side in [(l,'L'),(r,'R')]:
                self.jack(f'in{n}{side}',pos,y,f'AC input {n} · '+('L / mono' if side=='L' else side))
            self.switch(n,y,int(muted))
            self.knob(f'vol{n}',g,y,'level',[68,51,60,37,48,74][n-1],f'Channel {n} level',n)
        # Each top arc leads to its own light, the two lower arcs tie the pair together.
        for xx,side in [(l,'L'),(r,'R')]:
            for rad in [5.55,6.25]:
                a(path(f'M{xx-.44*rad:.3f} {P-.898*rad:.3f}a{rad} {rad} 0 0 1 {rad*1.145:.3f} {rad*.189:.3f}',G,.27))
            self.jack('main'+side,xx,P,'Mix output '+side)
            self.led('meter'+side,round(xx+5.91,2),106.40,'OUT '+side+' · signal')
            a(label(xx,121.47,side,2.12,1.83,G))
        for rad in [5.55,6.25]:
            a(path(f'M{l-.77*rad:.3f} {P+.638*rad:.3f}A{rad} {rad} 0 0 0 {l} {P+rad}H{r}A{rad} {rad} 0 0 0 {r+.77*rad:.3f} {P+.638*rad:.3f}',G,.27))
        a(label(mid,121.47,'OUT',1.92,5.85))
        self.jack('hpjack',x,P,'Headphones · 3.5 mm stereo TRS',True)
        a(circle(x,P,5.25,'none',G,.3))
        a(use('stereoicon',x,121.34))
        self.knob('phones',g,P,'phones',26,'Headphone volume')
        a(label(g-.54,121.5,'PHONES',2.05,10.48,G))
        a(path(f'M{x+3} 121.47H37.71',G,.24))
    def finish(self):
        self.k='A2'
        super().finish()
        defs2=lin('redlamp',['ffe7cb','ff7464','fa3730'],'radial','cx=".36" cy=".26" r=".82"')
        defs2+='<radialGradient id="redglow"><stop stop-color="#ff5144" stop-opacity=".62"/><stop offset="1" stop-color="#ff4940" stop-opacity="0"/></radialGradient>'
        self.svg=self.svg.replace('</defs>',defs2+'</defs>').replace('Proposed layout.','A2. Each input LED follows the greater of the left and right input levels before the switch and gain controls. It is dark at silence, green when ON or held TEMP and red when muted. Brightness follows level in both colours. OUT L and OUT R have independent signal lights. PHONES uses a compact control for linked stereo gain.')
        ET.fromstring(self.svg)
