"""Single source for panel and control PCB coordinates (mm, front view)."""
WIDTH, HEIGHT = 40.3, 128.5
BOARD = (0.7, 10.0, 38.9, 108.5)
POT_X = (10.15, 30.15)
JACK_X = (5.5, 15.2, 34.8)
LED_X = 25.1
POT_Y = (24.0, 58.0, 92.0)
JACK_Y = (41.0, 75.0, 109.0)
MOUNTS = [(x,y) for y in (3.0,125.5) for x in (7.45,32.85)]

def holes():
    out = [('rail', x,y,5.0,3.25) for x,y in MOUNTS]
    for i,(py,jy) in enumerate(zip(POT_Y,JACK_Y),1):
        out += [(f'{i}-{n}',x,py,7.5,7.5) for n,x in zip(('ENV','FREQ'),POT_X)]
        out += [(f'{i}-{n}',x,jy,6.4,6.4) for n,x in zip(('TRIG','CV','OUT'),JACK_X)]
        out.append((f'{i}-LED',LED_X,jy,5.2,5.2))
    return out
