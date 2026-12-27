"""Common front coordinates, millimetres from top left."""
W,H=40.3,128.5
x=(6.45,20.95,33.85)
y=(26.,44.,65.,87.,107.)
names=('CLK','RESET','RUN','TAP','-1','+1','TEMPO','BARS','RAMP','G','H','I','J','K','L')
jacks={f'J{i+2}':(x[i%3],y[i//3]) for i in range(15)}
leds={f'D{i+21}':(x[i%3]+(-2.6 if i%3==0 else 2.6), y[3+i//3]-10.75) for i in range(6)}
slots=[(a,b) for a in [7.50,32.90] for b in [3.,125.5]]
header=(13.70,87.0)
