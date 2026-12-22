from pathlib import Path
import re, csv, html, itertools, math
from math import cos, sin, radians, hypot
import json
style=json.loads(Path(__file__).with_name('style.json').read_text(encoding='utf-8'))
W,H=70.8,128.5
Y=[18+16*i for i in range(6)]
X=[12.6,35.4,58.2]
LEFT,RIGHT,MODE,GAIN=5.75,17.57,28.05,44.60
MID=11.66
P=112.58
G='#f2c168'; F='#f7f5eb'; K='#101112'
def fmt(n):
    return str(round(n,4)) if not isinstance(n,str) else n
glyphs=style['glyphs']
glyphs.update(X='M12 0H151L278 245L404 0H548L351 369L538 718H398L278 487L162 718H17L204 369Z',V='M8 718H137L284 162L422 718H554L348 0H218Z',H='M62 0H185V319H412V0H535V718H412V444H185V718H62Z',J='M316 718V202Q316 111 227 111Q144 111 144 202V265H22V198Q22 -19 228 -19Q439 -19 439 197V718Z',Y=glyphs['Y'])
glyphs['/']='M-20 -50H49L280 743H206Z'
widths=dict(zip('ABCD EHIJLMNOPRSTUVXY'.replace(' ',''),[592,592,592,592,546,597,228,495,501,683,592,638,547,592,547,501,592,562,560,550]))
glyphs['F']='M62 718H505V593H185V417H464V291H185V0H62Z'
widths['F']=525
widths.update({str(i):456 for i in range(10)})
widths.update({'.':228,':':273,' ':228,'+':479,'−':479,'×':479,'/':265})
def use(key,x=0,y=0,attr=''):
    return f'<use xlink:href="#{key}" x="{fmt(x)}" y="{fmt(y)}" {attr}/>'
def label(x,y,s,h,w=None,col=F,space=50):
    span=sum(widths[c]+space for c in s)-space
    if w is None:w=span*h/718
    el=f'<g aria-label="{s}" fill="{col}" transform="translate({fmt(x-w/2)} {fmt(y+h/2)}) scale({w/span:.8f} {-h/718:.8f})">'
    xx=0
    for c in s:
        if c!=' ':el+=use('letter'+str(ord(c)),xx)
        xx+=widths[c]+space
    return el+'</g>'
def path(d,c=G,w=.28,f='none',attr=''):
    return f'<path d="{d}" fill="{f}" stroke="{c}" stroke-width="{w}" {attr}/>'
def circle(x,y,r,f,s='none',w=.16,attr=''):
    return f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{w}" {attr}/>'
def rect(x,y,w,h,r,f,s='none',st=.2,attr=''):
    return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{st}" {attr}/>'
def polar(a,r):
    return f'{r*sin(radians(a)):.3f} {-r*cos(radians(a)):.3f}'
def lin(key,stops,mode='linear',orientation='x1="0" x2="0.32" y1="0" y2="1"'):
    ss=''.join(f'<stop offset="{i/(len(stops)-1):.4f}" stop-color="#{c}"/>' for i,c in enumerate(stops))
    return f'<{mode}Gradient id="{key}" {orientation}>{ss}</{mode}Gradient>'
def gr(i):return 'url(#'+i+')'
def defs():
    s=style['defs']
    for c,d in glyphs.items():
        s+=f'<path id="letter{ord(c)}" d="{d}"/>'
    s+='<g id="bal-scale">'+path('M-2.775 4.806 A5.55 5.55 0 1 1 2.775 4.806',G,.28)
    for a in range(-150,151,15):
        if a==0:
            s+=path('M-.6 -7.58H.6L0 -5.95Z',F,.1,F)
        else:
            s+=path('M'+polar(a,5.92)+'L'+polar(a,6.24 if abs(a)==90 else 6.94 if a%30==0 else 6.38),F if a%30==0 else G,.30)
    s+='</g>'
    s+=lin('nickel',['898c90','ffffff','87898a','c8c8c4','5a5a59','f5f2e9','94908b'],orientation='x1="0" x2="0.91" y1="0" y2=".45"')
    s+=lin('steel',['faf9f0','b3b4b1','67686b','d2cfc8','636469'])
    s+=lin('brass',['fff0bf','f6ca7d','a4712e','ffe2a5','93652f'])
    s+=lin('knurled',['444549','191a1d','090909'])
    s+=lin('washer',['575755','242628','0a0a0a'])
    s+=lin('lever',['52514f','bebdb7','fcf9eb','c9c8c4','727270'],orientation='x1="0" x2="1" y1="0" y2="0"')
    s+=lin('panel',['161719','111214','0f1012'])
    s+=lin('dial',['47494b','2b2d2f','1e1f21'],'radial','cx=".36" cy=".2" r=".84"')
    s+=lin('ivory',['fffcf4','e7e2d4','b7b1a3'],'radial','cx=".36" cy=".2" r=".84"')
    s+=lin('honey',['ffe6ad','f0bb62','b47a2c'],'radial','cx=".36" cy=".2" r=".84"')
    s+=lin('lamp',['e7ffeb','8affbc','37dd8d'],'radial','cx=".36" cy=".26" r=".82"')
    s+=lin('shade',['000000','000000','101112'],'radial','cx=".5" cy=".5" r=".5"')
    s+='<radialGradient id="glow"><stop stop-color="#62ff9c" stop-opacity=".48"/><stop offset="1" stop-color="#44ec9b" stop-opacity="0"/></radialGradient>'
    s+='<g id="skirt">'+circle(0,.40,5.22,'#060608')+circle(0,0,4.94,gr('knurled'),'#0b0b0c',.12)
    for angle in range(0,360,9):
        s+=path(f'M{polar(angle,4.3)}L{polar(angle,4.84)}','#727275' if angle<68 or angle>275 else '#474849',.123)
    s+=circle(0,0,4.32,'#08090a')+circle(0,0,4.08,gr('dial'),'#4b4c4a',.10)+'</g>'
    for variant,cap in [('balance','dial'),('level','ivory'),('send','dial'),('phones','honey')]:
        s+=f'<g id="{variant}-knob">'+use('skirt')
        if cap!='dial':
            s+=circle(0,0,4.04,gr(cap),'#f8ebce' if cap=='ivory' else G,.12)
        else:
            s+=circle(0,0,3.8,'none','#272829',.11)
        s+=path('M0 -4.46V-1.42' if cap=='dial' else 'M0 -3.72V-1.14',F if cap=='dial' else '#161719',.63)+'</g>'
    for key,metal in [('jack','steel'),('phones-jack','brass')]:
        s+=f'<g id="{key}">'+circle(0,.23,5.02,'#07080a')+circle(0,0,4.91,gr(metal),'#777672',.12)
        s+=circle(0,0,4.49,gr('washer'),'#1a1b1b',.07)
        s+=path('M-4.45 0L-2.225 -3.854H2.225L4.45 0L2.225 3.854H-2.225Z','#eae6d9',.09,gr('nickel' if metal=='steel' else 'brass'))
        s+=circle(0,0,3.37,'#303130','#716f65',.10)+circle(0,0,3.12,gr(metal),'#101010',.14)+circle(0,0,2.52,'#252526')
        s+=circle(0,0,2.18,'#040506','#74736f',.09)+path('M-1.42 1.08A1.78 1.78 0 0 0 1.33 1.14','#313332',.19)+'</g>'
    s+='<g id="toggle">'+circle(0,.20,4.62,'#020304')+circle(0,0,4.47,gr('washer'),'#616164',.18)
    s+=path('M-4.11 0L-2.05 -3.56H2.05L4.11 0L2.05 3.56H-2.05Z','#d4d0c7',.14,gr('nickel'))
    s+=circle(0,0,3.01,gr('steel'),'#50504c',.14)+circle(0,0,2.39,'#171819','#d1d1c5',.15)+circle(0,0,1.66,gr('knurled'))+'</g>'
    s+='<g id="tiptoggle">'+circle(0,.02,1.51,gr('steel'),'#424341',.12)+circle(0,0,1.31,'#ebe9dc','#faf7e6',.08)+'</g>'
    s+='<g id="stereoicon">'+path('M-1.9 .67V-.12a1.9 1.9 0 1 1 3.8 0V.67',G,.43)+rect(-2,.0,1.14,1.68,.37,G)+rect(.86,0,1.14,1.68,.37,G)+'</g>'
    s+=lin('metalbolt',['d0cfcc','888784','504f4c','b7b6b2','5b5b59'])
    s+='<g id="bolt">'+circle(0,.1,2.59,'#0c0c0d')+circle(0,0,2.48,gr('metalbolt'),'#363637',.1)+circle(0,0,2.06,gr('steel'),'#f7f5eb',.06)+path('M-.98 0L-.49 -.85H.49L.98 0L.49 .85H-.49Z','#c7c6ba',.12,'#242528')+'</g>'
    s+='</defs>'
    return s
def braid(a,b,y=3.63):
    el=''
    for p in (0,120,240):
        pts=[f'{a+(b-a)*i/72:.3f} {y+1.24*sin(radians(i*6+p)):.3f}' for i in range(73)]
        el+=path('M'+'L'.join(pts),G,.24)
    return el
def group(id_,content,more=''):return f'<g id="{id_}" {more}>\n'+''.join(content)+'\n</g>'
def wordmark(kind,w):
    # Same 17.6 × 3.35 mm lettering across the family. The 8 HP face
    # sets the limit, with slots ending at x=9.96 and starting at x=30.36.
    mid=w/2
    assert mid-8.8-9.96 >= 1.3
    if kind=='mix':
        return (label(mid,3.52,'DOSEUR',3.35,17.6)
                +braid(11.04,mid-9.85,3.52)+braid(mid+9.85,w-11.04,3.52))
    sub='CV' if kind=='cv' else 'SEND'
    half=1.65 if kind=='cv' else 3.28
    art=label(mid,2.60,'DOSEUR',3.35,17.6)
    art+=label(mid,5.64,sub,1.52,2*half,G,space=145)
    art+=path(f'M{mid-8.57} 5.64H{mid-half-1}M{mid+half+1} 5.64H{mid+8.57}',G,.22)
    if kind=='send':
        art+=braid(11.60,mid-10.4)+braid(mid+10.4,w-11.60)
    return art

rows=[]
class Panel:
    def __init__(self,id_):
        self.kind=id_
        self.mix=id_=='mix'
        self.cv=id_=='cv'
        self.name={'mix':'Doseur','cv':'Doseur CV','send':'Doseur Send'}[id_]
        self.w=40.32 if self.cv else 50.48 if self.mix else 70.8
        self.hp=8 if self.cv else 10 if self.mix else 14
        self.inset=.60 if self.mix else .90
        self.art=[]
        self.hard=[]
        self.open=[]
        self.box=[]
        self.locations=[]
        self.header()
        self.controls()
        self.finish()
    def header(self):
        a=self.art.append
        W=self.w
        a(wordmark(self.kind,W))
        if self.cv:
            a(label(6.76,8.48,'BAL',2.22,6.25))
            for x,t in [(23.15,'BAL CV'),(34.1,'VCA CV')]:
                a(label(x,8.47,t,1.99,9.42,G))
        if self.mix:
            for x,txt,w in [(LEFT,'L/M',5),(RIGHT,'R',2),(30.30,'MODE',8.5),(GAIN-.45,'LEVEL',9.75)]:
                a(label(x,8.48,txt,2.22,w,G if x<30 else F))
            a(label(MID,8.48,'AC',1.72,3.21,F))
            a(path('M8.68 8.48H9.4M13.95 8.48H15.88',G,.25)+path('M14.99 7.94l.89 .54 -.89 .54',G,.23))
        elif not self.cv:
            for x,s in zip(X,'ABC'):
                a(label(x,8.44,s,2.88,2.75))
                for k in [-1,1]:
                    a(path(f'M{fmt(x+2.55*k)} 8.44h{fmt(5.2*k)}',G,.29))
        for x in [7.46,W-7.46]:
            for y in [3,125.5]:
                self.hard.append(f'<g class="bolts" transform="translate({x} {y}) rotate({(x*11+y*3)%59})">'+use('bolt')+'</g>')
                self.open.append(rect(x-2.5,y-1.6,5,3.2,1.6,'#d7d4ca','#000',.16))
        if self.cv:
            a(label(W/2,125.98,'MODUL.ARCORE',1.91,15.78))
            return
        if self.mix:
            a(label(W/2,125.98,'MODUL.ARCORE',1.97,16.3))
            for y in [124.82,125.97,127.12]:a(circle(15.33,y,.39,G))
            a(path('M34.51 126.4h1.3l1.2 -1.2',G,.24)+circle(37.32,124.91,.4,'none',G,.24))
            a(path('M11.25 126H13.61M38.64 126H39.38',G,.24))
            return
        a(label(35.4,125.98,'MODUL.ARCORE',1.97,16.3))
        for y in [124.82,125.97,127.12]:a(circle(25.47,y,.39,G))
        a(path('M44.7 126.4h1.3l1.2 -1.2',G,.24)+circle(47.51,124.91,.4,'none',G,.24))
        a(path('M12.15 126H23.3M49.7 126H58.65',G,.24))
    def part(self,key,kind,x,y,name,body,r,visual,more='',hole=3.2):
        desc=html.escape(name)
        self.hard.append(f'<g id="{key}" class="part {kind}" data-name="{desc}" data-x="{x}" data-y="{y}" transform="translate({x} {y})" {more}><title>{desc}</title>{visual}</g>\n')
        self.open.append(circle(x,y,hole,'#090a0d','#66625b',.13, f'data-axis="{key}" class="opening"'))
        xx,yy,ww,hh=body
        bounds=[x+xx,y+yy,x+xx+ww,y+yy+hh]
        self.locations.append([key,kind,x,y,r,bounds])
        rows.append([self.name,key,name,kind,fmt(x),fmt(y),fmt(2*r),*[fmt(p) for p in bounds]])
        col={'pot':'#ffd489','switch':'#c3abff','led':'#68ffbc','jack':'#82c9ff'}[kind]
        self.box.append(rect(x+xx,y+yy,ww,hh,.3,col,col,.14,'fill-opacity=".11"'))
        self.box.append(path(f'M{x-1.35} {y}h2.7M{x} {y-1.35}v2.7',col,.15))
    def jack(self,key,x,y,name,phones=False):
        self.part(key,'jack',x,y,name,(-5.25,-6.93,10.5,13.38) if phones else (-5,-7.90,10,14.4),5,use('phones-jack' if phones else 'jack'),more=f'data-ch="{key[-1]}"' if self.cv else '',hole=3.25)
    def led(self,key,x,y,name):
        l=circle(0,0,1.30,'#111513','#856e47',.19)+circle(0,0,1.01,'#273b35')
        l+='<g class="lit">'+circle(0,0,2.34,gr('glow'))+circle(0,0,.98,gr('lamp'))+'</g>'
        self.part(key,'led',x,y,name,(-.8,-1.45,1.6,2.9),1.25,l,hole=1.25)
    def knob(self,key,x,y,style,v,name,channel=0):
        size=.9 if self.mix else 1
        if self.mix:
            arc=path('M-2.55 4.417 A5.10 5.10 0 0 1 0 -5.10',G,.26)
            for a in range(-150,1,15):
                arc+=path('M'+polar(a,5.62)+'L'+polar(a,6.64 if a%30==0 else 6.05),F if a%30==0 else G,.29)
            arc+=path('M0 -5.1 C3.02 -5.1 4.98 -3.19 4.98 0 C4.98 2.44 3.80 4.17 2.55 4.42 L3.48 6.03 C4.82 4.60 5.37 2.39 5.37 0 C5.37 -4.59 3.42 -6.94 .56 -6.94 L.44 -5.08Z',G,.24,gr('hatch'))
            self.art.append(f'<g transform="translate({x} {y})">'+arc+'</g>')
        else:
            self.art.append(f'<g transform="translate({x} {y}) scale({min(1.05,size)})">'+use('bal-scale' if style=='balance' else 'scale')+'</g>')
        angle=v*3-150
        knob=f'<g transform="scale({size})"><g class="rotor" transform="rotate({angle})">'+use(style+'-knob')+'</g></g>'+circle(0,0,6.6*size,'transparent','none',0,'class="target"')
        self.part(key,'pot',x,y,name,(-5.1,-6.36,16.25,12.72) if self.cv else (-11.15,-6.36,16.25,12.72),5*size,knob,f'data-control="{style}" data-v="{v}" data-ch="{channel}"',3.6)
    def switch(self,n,y,v):
        x=MODE
        self.art.append(circle(x,y,4.76,'none',G,.23))
        for k,t in enumerate(['ON','OFF','TEMP']):
            width=[3.26,4.04,5.49][k]
            self.art.append(label(35.30,y+(k-1)*4.02,t,1.8,width,G if k==2 else F))
        dy=(v-1)*3.5
        svg=use('toggle')+f'<rect class="shaft" x="-1.25" y="{min(0,dy)-.5}" width="2.5" height="{abs(dy)+1}" rx=".48" fill="url(#lever)"/><g class="tip" transform="translate(0 {dy})">'+use('tiptoggle')+'</g>'
        svg+=rect(-5.01,-6.03,15.38,12.06,1,'transparent',attr='class="target"')
        self.part('mode'+str(n),'switch',x,y,f'Channel {n} · ON / OFF / TEMP',(-3.4,-6.5,6.8,13),4.65,svg,f'data-ch="{n}" data-v="{v}"')
    def pair(self,x0,x1,y,output=False):
        if self.mix:
            for r in ([5.55,6.25] if output else [5.93]):
                for sign in (-1,1):
                    endX=r*.77
                    endY=r*(1-.77**2)**.5
                    sweep=int(sign<0)
                    d=f'M{fmt(x0-endX)} {fmt(y+sign*endY)}A{r} {r} 0 0 {sweep} {x0} {fmt(y+sign*r)}H{x1}A{r} {r} 0 0 {sweep} {fmt(x1+endX)} {fmt(y+sign*endY)}'
                    self.art.append(path(d,G,.28 if output else .36))
            return
        for r in ([5.40,6.08] if output else [6.02]):
            self.art.append(rect(x0-r,y-r,x1-x0+2*r,2*r,r,'none',G,.30 if output else .36))
    def controls(self):
        for n,y in enumerate(Y,1):
            a=self.art.append
            if self.mix:
                self.pair(LEFT,RIGHT,y)
                for x,s in [(LEFT,'L'),(RIGHT,'R')]:
                    self.jack(f'in{n}{s}',x,y,f'AC input {n} · '+('L / mono' if s=='L' else s))
                self.led(f'sig{n}',MID,y-3.18,f'Input {n} · pre-mute signal')
                a(label(MID,y+2.91,str(n),2.72,2.15))
                self.switch(n,y,[0,0,1,0,1,0][n-1])
                self.knob(f'vol{n}',GAIN,y,'level',[68,51,60,37,48,74][n-1],f'Channel {n} level',n)
            elif self.cv:
                self.knob(f'bal{n}',6.76,y,'balance',[50,39,68,47,50,59][n-1],f'Channel {n} balance',n)
                a(label(15.71,y,str(n),2.53,1.96))
                for x,key,name in [(23.15,'bcv','BAL CV'),(34.1,'vca','VCA CV')]:
                    self.jack(key+str(n),x,y,f'Channel {n} · {name}')
                    for d in (-1,1):
                        a(path(f'M{x-3.85} {y+4.05*d}a5.59 5.59 0 0 {0 if d==1 else 1} 7.70 0',G,.36))
            else:
                a(label(2.85,y,str(n),2.62,2.12))
                a(path(f'M66.7 {y}h2.58',G,.32))
                for j,x in enumerate(X):
                    k='ABC'[j]
                    self.knob(f'aux{n}{k}',x,y,'send',[[54,0,20],[0,62,43],[26,22,0],[0,34,72],[49,0,0],[17,53,35]][n-1][j],f'Channel {n} → send {k}',n)
                for m in [24,46.8]:
                    a(path(f'M{m-2.8} {y}h5.6','#a78754',.24))
                    a(circle(m,y,.43,G))
        if self.mix:
            self.pair(LEFT,RIGHT,P,True)
            for x,s in [(LEFT,'L'),(RIGHT,'R')]:
                self.jack('main'+s,x,P,'Mix output '+s)
                a(label(x,121.47,s,2.12,1.83,G))
            a(label(MID,121.47,'OUT',1.92,5.85))
            self.led('meter',MID,116.48,'Mix output signal')
            self.jack('hpjack',MODE,P,'Headphones · 3.5 mm stereo TRS',True)
            a(path('M24.75 108.03A5.62 5.62 0 1 1 24.75 117.13',G,.3))
            a(use('stereoicon',MODE,121.34))
            a(path('M31.00 121.47H37.71',G,.24))
            self.knob('phones',GAIN,P,'phones',26,'Headphone volume')
            a(label(GAIN-.54,121.5,'PHONES',2.05,10.48,G))
        elif self.cv:
            a(path('M2.3 106.3H38.02',G,.24))
            a(label(6.76,110.07,'L   R',1.91,10.1))
            a(path('M4.6 110.08H8.9M5.51 109.47L4.6 110.08 5.51 110.69M7.99 109.47L8.9 110.08 7.99 110.69',G,.23))
            a(label(23.15,110.07,'−   +',2.53,8.37))
            a(label(34.10,110.07,'+',2.53,2.57))
            a(path('M23.15 109.32v1.5',G,.21))
            a(path('M6.76 113.1v2.05l1.75 1.75h27.95M23.15 113.1v3.8M34.10 113.1v3.8M35.05 115.51l1.41 1.39 -1.41 1.39',G,.29))
            for xx in (6.76,23.15,34.1):a(circle(xx,113.1,.42,G))
            for xx in (23.15,34.1):a(circle(xx,116.9,.45,G))
            a(label(20.16,121.3,'TO DOSEUR',2.04,16.3))
        else:
            self.pair(6.7,64.1,P,True)
            for x,s in zip(X,'ABC'):
                for dx,side in [(-5.9,'L'),(5.9,'R')]:
                    self.jack(f'out{s}{side}',round(x+dx,2),P,f'Send {s} output {side}')
                    a(label(x+dx,121.52,side,2.14,1.92,G))
                self.led('meter'+s,x,116.62,f'Send {s} signal')
                a(label(x,121.48,s,2.62,2.46))
            for x in (24,46.8):a(path(f'M{x} 120.45v2.1',G,.28))
    def finish(self):
        W=self.w
        s=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" stroke-linecap="round" stroke-linejoin="round" class="face" data-model="{self.kind}">\n'
        s+=f'<title>{self.name} · '+('Six-channel stereo mixer' if self.mix else 'Balance and VCA control expander' if self.cv else '6 × 3 stereo send matrix')+f' · {self.hp} HP</title><desc>Gold Hatch panel study. Front in millimetres. Hide hardware for the faceplate. Opening sizes are illustrative. No fabrication data.</desc>\n'
        s+=defs()+rect(.02,.02,W-.04,H-.04,.24,gr('panel'),'#555658',.04)
        s+=group('artwork',self.art)+group('openings',self.open)+group('hardware',self.hard)
        s+=group('footprints',[rect(self.inset,9.25,W-2*self.inset,110,.14,'none','#eff0ed',.15,'stroke-dasharray=".8 .65"'),*self.box],'style="display:none"')
        s+='</svg>'
        self.svg=s
    def check(self):
        W=self.w
        gap=[];rear=[]
        for (u,u0,x,y,r,a),(v,v0,X,Y,R,b) in itertools.combinations(self.locations,2):
            c=hypot(x-X,y-Y)-r-R
            gap.append((round(c,4),u,v))
            d=max(b[0]-a[2],a[0]-b[2]);e=max(b[1]-a[3],a[1]-b[3])
            rear.append((round(max(d,e),4),u,v))
        edge=min((round(min(a[0]-self.inset,a[1]-9.25,W-self.inset-a[2],119.25-a[3]),4),u) for u,_,x,y,r,a in self.locations)
        print(self.name,len(self.locations),'front',sorted(gap)[:3],'rear envelopes',sorted(rear)[:3],'edge',edge)
        assert min(gap)[0]>0 and min(rear)[0]>0 and edge[0]>=0
