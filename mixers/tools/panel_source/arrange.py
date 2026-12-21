from panels import *
import json,base64,zipfile
from xml.etree import ElementTree as ET
W=50.48
# x positions for the row and its corresponding outputs, then the input LED and row index
cols={'A':(5.75,17.57,28.05,44.60,32.45,35.27),
      'B':(5.75,17.57,44.54,29.52,48.88,37.51),
      'C':(16.39,28.19,5.96,44.71,1.63,10.55),
      'D':(5.75,17.57,28.05,44.60,32.45,35.27),
      'E':(5.75,17.57,28.05,44.60,32.45,35.27),
      'F':(5.75,16.06,29.85,44.60,25.30,36.69),
      'O':(5.75,17.57,28.05,44.60,11.66,11.66)}
def words(x,y,name,h,w,color=F):return label(x,y,name,h,w,color)
def legend(x,y,span):
    g=''
    ratio=span/17.6
    for off,wd,t in [(1.3,2.77,'ON'),(6.6,3.55,'OFF'),(12.69,4.76,'TEMP')]:
        xx=x+off*ratio
        g+=label(xx+wd*ratio/2,y,t,1.66,wd*ratio,G if t=='TEMP' else F)
    for off,sgn in [(.5,-1),(5.72,0),(11.87,1)]:
        xx=x+off*ratio
        if sgn==0:g+=path(f'M{xx-.42} {y}h.84',G,.23)
        else:g+=path(f'M{xx-.45} {y-sgn*.27}l.45 {sgn*.62} .45 {-sgn*.62}',G,.25)
    return g
def jack_marks(l,r,y):
    # broken rings leave a gap where washers nearly meet
    g=''
    for x in [l,r]:
        for d in (-1,1):
            g+=path(f'M{x-4.16} {y+4.09*d}a5.837 5.837 0 0 {0 if d==1 else 1} 8.32 0',G,.28)
    return g
class Study(Panel):
    def __init__(self,k):
        self.k=k
        self.l,self.r,self.m,self.g,self.light,self.number=cols[k]
        super().__init__('mix')
    def header(self):
        a=self.art.append
        a(label(W/2,3.52,'B:MIX',4.48,13.8))
        for x0 in [11.05,33.24]:
            for phase in [0,120,240]:
                a(path('M'+'L'.join(f'{x0+6.18*i/60:.3f} {3.55+1.10*sin(radians(phase+4.4*i)):.3f}' for i in range(61)),G,.235))
        for x in [7.46,W-7.46]:
            for y in [3,125.5]:
                self.hard.append(f'<g class="bolts" transform="translate({x} {y}) rotate({(x*11+y*3)%59})">'+use('bolt')+'</g>')
                self.open.append(rect(x-2.5,y-1.6,5,3.2,1.6,'#d7d4ca','#000',.16))
        a(label(W/2,125.98,'MODUL.ARCORE',1.97,16.3))
        for y in [124.82,125.97,127.12]:a(circle(15.33,y,.39,G))
        a(path('M34.51 126.4h1.3l1.2 -1.2',G,.24)+circle(37.32,124.91,.4,'none',G,.24))
        a(path('M11.25 126H13.61M38.64 126H39.38',G,.24))
        mid=(self.l+self.r)/2
        a(label(self.l,8.42,'L/M',2.03,4.44,G)+label(self.r,8.42,'R',2.03,1.87,G))
        a(label(mid+.28,8.46,'AC',1.55,3.02,F))
        if self.k!='F':a(path(f'M{mid-3.1} 8.45h1.10M{mid+2.36} 8.45h1.76l-.72 -.52m.72 .52l-.72 .52',G,.19))
        if self.k in 'ADEF':
            a(legend(20,8.45,17.7))
            if self.k in 'DEF':
                a(circle(39.89,8.36,1.08,F))
                a(path('M39.89 8.36l.61 -.61',K,.32))
                a(label(45.29,8.46,'LEVEL',1.85,7.88))
            else:a(label(self.g-.44,8.46,'LEVEL',2.04,9.12))
        elif self.k=='B':
            a(label(25.62,8.43,'LEVEL',2.01,8.20))
            a(legend(31.52,8.46,18.05))
        else:
            a(legend(.61,8.42,12.58))
            a(label(self.g-.51,8.46,'LEVEL',2.08,9.15))
            a(path('M30.92 8.5h5.72',G,.25))
    def switch(self,n,y,v):
        x=self.m
        a=self.art.append
        a(circle(x,y,4.82,'none',G,.24))
        # triangle denotes the momentary direction. One line for latch, two for the second half
        a(path(f'M{x-1.09} {y-6.22}h2.18',F,.36))
        a(path(f'M{x-1.06} {y+5.78}l1.06 .88 1.06 -.88Z',G,.14,G))
        dy=(v-1)*3.5
        svg=use('toggle')+f'<rect class="shaft" x="-1.25" y="{min(0,dy)-.5}" width="2.5" height="{abs(dy)+1}" rx=".48" fill="url(#lever)"/><g class="tip" transform="translate(0 {dy})">'+use('tiptoggle')+'</g>'
        svg+=rect(-5.3,-7.3,10.6,14.6,1,'transparent',attr='class="target"')
        self.part('mode'+str(n),'switch',x,y,f'Channel {n} · ON / OFF / TEMP',(-3.4,-6.5,6.8,13),4.65,svg,f'data-ch="{n}" data-v="{v}"')
    def knob(self,key,x,y,style,v,name,channel=0):
        arc=path('M-2.55 4.417 A5.10 5.10 0 0 1 0 -5.10',G,.26)
        for a in range(-150,1,15):
            if ((self.k=='B' and not channel) or (self.k=='D' and channel%2==0 and channel)) and -136<a<-44:continue
            arc+=path('M'+polar(a,5.62)+'L'+polar(a,6.41 if a%30==0 else 6.05),F if a%30==0 else G,.29)
        arc+=path('M0 -5.1 C3.02 -5.1 4.98 -3.19 4.98 0 C4.98 2.44 3.80 4.17 2.55 4.42 L3.48 6.03 C4.82 4.60 5.37 2.39 5.37 0 C5.37 -4.59 3.42 -6.94 .56 -6.94 L.44 -5.08Z',G,.24,gr('hatch'))
        self.art.append(f'<g transform="translate({x} {y})">'+arc+'</g>')
        knob=f'<g transform="scale(.9)"><g class="rotor" transform="rotate({v*3-150})">'+use(style+'-knob')+'</g></g>'+circle(0,0,6.0,'transparent','none',0,'class="target"')
        self.part(key,'pot',x,y,name,(-5.1 if (self.k=='B' or (self.k in 'DEF' and channel and channel%2==0)) else -11.15,-6.36,16.25,12.72),4.5,knob,f'data-control="{style}" data-v="{v}" data-ch="{channel}"',3.6)
    def controls(self):
        a=self.art.append
        l,r,x,g=self.l,self.r,self.m,self.g
        mid=(l+r)/2
        a(path('M1.25 58H20.3L29.85 56.8L44.60 58.8H49.23' if self.k=='F' else 'M1.25 58h47.98','#9b8256',.18))
        for n,y in enumerate(Y,1):
            if self.k in 'DEF':
                odd=bool(n%2)
                left=28.05 if self.k=='D' or (self.k=='E' and odd) else 29.85
                right=44.60
                self.m=left if odd else right
                level=right if odd else left
                ly,ry=(y-1.20,y+.80) if self.k=='F' else (y,y)
                sy,ky=(ly,ry) if odd else (ry,ly)
                if self.k=='F':
                    self.pair(l,r,y)
                    xnum=36.46 if odd else 37.57
                    a(label(xnum,y-.14,str(n),3.22,2.47))
                    a(path(f'M{xnum-1.08} {y+2.26}l2.16 .3',G,.29))
                    a(path(f'M{xnum-1.08} {y-2.87}l2.16 .3',G,.29))
                else:
                    self.pair(l,r,y)
                    a(label(mid,y+2.76,str(n),2.33,1.95,G))
                    numX=35.28 if odd else (37.06 if self.k=='D' else 37.55)
                    a(label(numX,y,str(n),3.35,2.73))
                    if self.k=='E':
                        if not odd:a(path(f'M36.38 {y+2.54}h2.34',G,.28))
                        else:a(path(f'M34.11 {y+2.54}h2.34',G,.28))
                light=(self.light if odd else 48.94)
                self.led(f'sig{n}',light,sy-4.87,f'Input {n} · pre-mute signal')
                for pos,side in [(l,'L'),(r,'R')]:
                    self.jack(f'in{n}{side}',pos,y,f'AC input {n} · '+('L / mono' if side=='L' else side))
                self.switch(n,sy,[0,0,1,0,1,0][n-1])
                self.knob(f'vol{n}',level,ky,'level',[68,51,60,37,48,74][n-1],f'Channel {n} level',n)
                continue
            if self.k=='C':
                a(jack_marks(l,r,y))
                a(circle(r+6.53,y,.28,G))
                a(label(36.95,y,str(n),3.12,2.39))
                a(label(self.number,y+5.43,str(n),2.29,1.95))
            else:
                if self.k=='B':a(jack_marks(l,r,y))
                else:self.pair(l,r,y)
                a(label(mid,y+2.76,str(n),2.33,1.95,G))
                a(label(self.number,y,str(n),3.52,2.91))
            self.led(f'sig{n}',self.light,y-4.73,f'Input {n} · pre-mute signal')
            for pos,side in [(l,'L'),(r,'R')]:
                self.jack(f'in{n}{side}',pos,y,f'AC input {n} · '+('L / mono' if side=='L' else side))
            self.switch(n,y,[0,0,1,0,1,0][n-1])
            self.knob(f'vol{n}',g,y,'level',[68,51,60,37,48,74][n-1],f'Channel {n} level',n)
        if self.k=='F':x=28.10
        if self.k=='B':g=27.98
        if self.k=='F':
            a(path('M1.4 108.85 Q3.02 106.58 5.75 106.58 H16.06 Q19.3 106.58 20.86 109.14 M1.44 116.09 Q3.12 118.47 5.75 118.47 H16.06 Q18.81 118.47 20.04 117.12',G,.36))
            a(path('M1.87 109.34 Q3.25 107.24 5.75 107.24H16.06 Q18.86 107.24 20.24 109.53M2.08 116.04Q3.5 117.85 5.75 117.85H16.06 Q18.41 117.85 19.67 116.51',G,.22))
        else:self.pair(l,r,P,True)
        for xx,side in [(l,'L'),(r,'R')]:
            self.jack('main'+side,xx,P,'Mix output '+side)
            a(label(xx,121.47,side,2.12,1.83,G))
        a(label(mid,121.47,'OUT',1.92,5.85))
        self.led('meter',21.95 if self.k=='F' else mid,116.48,'Mix output signal')
        self.jack('hpjack',x,P,'Headphones · 3.5 mm stereo TRS',True)
        if self.k=='B':a(circle(x,P,5.49,'none',G,.28))
        elif self.k=='C':a(path(f'M{x+3.3} 108.03A5.62 5.62 0 1 0 {x+3.3} 117.13',G,.3))
        elif self.k=='F':a(path(f'M{x-2.8} 107.7A5.62 5.62 0 1 1 {x-2.8} 117.46',G,.3))
        else:a(path(f'M{x-3.3} 108.03A5.62 5.62 0 1 1 {x-3.3} 117.13',G,.3))
        a(use('stereoicon',x,121.34))
        self.knob('phones',g,P,'phones',26,'Headphone volume')
        a(label(g-.54,121.5,'PHONES',2.05,10.48,G))
        if self.k in 'ADEF':a(path('M31.00 121.47H37.71',G,.24))
        elif self.k=='B':a(path('M33.62 121.47H41.8',G,.24))
    def finish(self):
        s=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" stroke-linecap="round" stroke-linejoin="round" class="face" data-model="mix">'
        s+=f'<title>B:MIX · arrangement {self.k} · 10 HP</title><desc>Proposed layout. Millimetres from top left. All mounting and opening sizes are provisional.</desc>'
        s+=defs()+rect(.02,.02,W-.04,H-.04,.24,gr('panel'),'#555658',.04)
        s+=group('artwork',self.art)+group('openings',self.open)+group('hardware',self.hard)
        s+=group('footprints',[rect(self.inset,9.25,W-2*self.inset,110,.14,'none','#eff0ed',.15,'stroke-dasharray=".8 .65"'),*self.box],'style="display:none"')
        self.svg=s+'</svg>'
