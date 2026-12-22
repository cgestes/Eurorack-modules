// All panel coordinates in millimetres. Original vector studies for real 3U aspect ratios.
const designs=[['BRU(I)TALE','Trash in / Noise out',14,70.8,'Resonance'],['COMPACTOR','Dynamic range is waste',12,60.6,'Compression'],['JACKHAMMER','Subtlety removed',8,40.3,'Impact']];
const pi=Math.PI, sin=Math.sin,cos=Math.cos,abs=Math.abs,exp=Math.exp,pow=Math.pow;
let idx=0;
function art(i,back=false){
 const [name,motto,hp,w,reverse]=designs[i],c=w/2,h=128.5,id='b'+(++idx);
 let s='', defs='',n=0;
 const num=x=>Math.round(x*1000)/1000,pt=(x,y)=>num(x)+' '+num(y);
 const C='cu',G='au',W='ink',K='base';
 function style(col,z=0,fill='none'){
   return ' stroke="'+(z?'var(--'+col+')':'none')+'" stroke-width="'+z+'" fill="'+(fill==='none'?'none':'var(--'+fill+')')+'"';
 }
 function path(d,col=G,z=.35,f='none'){s+='<path d="'+d+'"'+style(col,z,f)+'/>'}
 function line(a,b,x,y,col=G,z=.35){path('M'+pt(a,b)+'L'+pt(x,y),col,z)}
 function rect(x,y,a,b,f='none',col=G,z=0,r=0){s+='<rect x="'+x+'" y="'+y+'" width="'+a+'" height="'+b+'" rx="'+r+'"'+style(col,z,f)+'/>'}
 function oval(x,y,a,b,f='none',col=G,z=0){s+='<ellipse cx="'+x+'" cy="'+y+'" rx="'+a+'" ry="'+b+'"'+style(col,z,f)+'/>'}
 function dot(x,y,r,f=G,col=G,z=0){oval(x,y,r,r,f,col,z)}
 function ring(x,y,r,col=G,z=.35,f='none'){dot(x,y,r,f,col,z)}
 function group(t){s+='<g transform="'+t+'">'}
 function end(){s+='</g>'}
 function shift(x,y){group('translate('+x+' '+y+')')}
 function turn(a,x=0,y=0){group('rotate('+a+' '+x+' '+y+')')}
 function clip(d){let key=id+'c'+n++;defs+='<clipPath id="'+key+'"><path d="'+d+'"/></clipPath>';s+='<g clip-path="url(#'+key+')">'}
 function curve(N,fn,cl=false){let d='';for(let j=0;j<=N;j++)d+=(j?'L':'M')+pt(...fn(j/N));return d+(cl?'Z':'')}
 function label(t,x,y,size,width,col=W,face='din'){s+='<text x="'+x+'" y="'+y+'" class="'+face+'" font-size="'+size+'" text-anchor="middle" fill="var(--'+col+')" textLength="'+width+'" lengthAdjust="spacingAndGlyphs">'+t+'</text>'}
 function screw(x,y,r=.92){ring(x,y,r,G,.26,K);line(x-.44*r,y+.44*r,x+.44*r,y-.44*r,G,.23)}
 function spark(x,y,r){shift(x,y);for(let a=0;a<4;a++){turn(a*45);const b=a%2?r*.56:r;path('M0 '+(-b)+'L.36 0 0 '+b+' -.36 0Z',G,0,G);end()}end()}
 function motif(x,y){for(let j=-1;j<2;j++)dot(x,y+j*1.35,.49,G)}
 function brand(){
  const bw=back?13.6:16.5;
  motif(c-bw/2-2.1,120.8);label('MODUL.ARCORE',c,121.94,3.55,bw,back?C:W);
  path('M'+pt(c+bw/2+1.3,121.1)+'h1.75l1.45 -1.45',G,.27);ring(c+bw/2+4.6,119.54,.48,G,.27);
 }
 function title(){
   label(name,c,12.95,i===2?6.65:7.8,[30,33,30.5][i],W);
   label(motto.toUpperCase(),c,17.2,2.4,[25.4,32.2,25][i],G,'small');
 }
 function ribbedCan(){
   shift(c,0);
   // Shadow beneath the can and two stamped casters.
   for(let j=0;j<4;j++)line(-23+j*3,111.4+j*.79,23-j*3,111.4+j*.79,C,.29);
   for(let x of [-16.7,16.7]){
     rect(x-2.4,101,4.8,5,C,G,.42,.55);ring(x,107.1,3.6,G,.56,K);ring(x,107.1,2.37,C,.46);dot(x,107.1,.96,G);
     line(x-1.6,104.1,x-.6,106.9,G,.45)
   }
   const body='M-24 38.1Q0 41.3 24 38.1L20.7 100.2Q0 105.4 -20.7 100.2Z';
   path(body,G,.55,K);clip(body);
   for(let x of [-21.2,-17.4,-12.1,-6.2,0,6.2,12.1,17.4,21.2]){
     let b=x*.88;let width=abs(x)>20?1.7:abs(x)>15?2.45:3.28;
     let d='M'+pt(x-width/2,46)+'q'+pt(width/2,-3.6)+' '+pt(width,0)+'L'+pt(b+width/2,96.3)+'q'+pt(-width/2,3.2)+' '+pt(-width,0)+'Z';
     path(d,C,.45);line(x-width/2+.24,46.6,b-width/2+.24,96,G,.27);
     line(x+width/2+.6,46,b+width/2+.6,96,C,.6)
   }
   for(let j=0;j<9;j++){let x=22.9-j*.42;line(x,40,x-3.1,102,C,.21)}
   for(let j=0;j<5;j++)path('M-25 '+(39.3+j*.58)+'q25 4.1 50 0',C,.25);
   end();
   path('M-21.7 98.1Q0 103.3 21.7 98.1L21.7 101.1Q0 106.3 -21.7 101.1Z',G,.45,K);
   path('M-21.5 99.3Q0 104.5 21.5 99.3',C,.72);
   path('M-23.9 40Q0 43.5 23.9 40',G,.27);
   // Lid and bail.
   turn(-5,0,34);
   path('M-7 29V25Q-7 22.8 -4.8 22.8H4.8Q7 22.8 7 25V29H5V25.3Q5 24.7 4.2 24.7H-4.2Q-5 24.7 -5 25.3V29Z',G,.47,K);
   path('M-24 34Q-22 26 0 26.4Q22 26 24 34Z',G,.55,K);
   for(let j=0;j<7;j++)path('M-22 '+(32+j*.52)+'Q0 '+(25.8+j*.51)+' 22 '+(32+j*.52),j===0?G:C,.27);
   path('M-26 33.25Q0 29.35 26 33.25V37Q0 40.9 -26 37Z',G,.5,K);
   path('M-25.7 34.6Q0 31 25.7 34.6V36.2Q0 33.1 -25.7 36.2Z',C,0,C);
   for(let x of [-20,-18.9,-17.8,9.7,10.8,11.9,13])line(x,33.8,x-.42,36.4,G,.33);
   path('M21 36.8l1.1 3.7q1.7 1.8 4 0l1.2 -1.9 -2.6 -2.1Z',G,.43,K);screw(24.4,38.5,.87);end();
   spark(-22.8,31.2,5.75);spark(-17.7,25.9,1.9);
   // Loudspeaker surround.
   shift(0,70.9);
   ring(0,0,25.45,C,.38,K);ring(0,0,24.25,G,.67);ring(0,0,22.95,C,1.12);ring(0,0,21.45,G,.37);
   for(let a=0;a<360;a+=45){turn(a);screw(0,-23,1.17);end()}
   for(let j=0;j<23;j++){
     let t=j/22;let r=4.2+16.1*t;
     path(curve(240,u=>{let a=u*2*pi;let v=r+sin(pi*t)*(1.55*sin(5*a+3.1*t)+.85*cos(3*a-2.8*t)+.46*sin(11*a-4*t));return [v*cos(a),v*sin(a)]},true),j%6===0?G:W,j%6===0?.36:.225);
   }
   ring(0,0,3.47,G,.32,G);ring(0,0,2.05,K,.33);dot(0,0,.7,K);end();end();
 }
 function press(){
   shift(c,0);
   // Pillars and stops.
   for(let a of [-1,1]){group('scale('+a+' 1)');
    rect(19.15,31,3.8,75.6,K,G,.4);
    rect(20.1,31,1.18,75.6,C);
    for(let j=0;j<38;j++){let y=32.8+j*1.9;line(23.9,y,j%5===0?26.4:25.1,y,j%5===0?G:C,.31)}
    for(let y of [31.8,50.7,92.9,105.6])rect(18.35,y-2.2,5.35,4.4,K,G,.45,.5);
    end()}
   // Hydraulic piston.
   rect(-6.48,28,12.96,19.1,K,G,.54,.35);rect(-5.4,29.3,2.1,17.3,C);
   rect(2.4,30.8,1.1,16.3,G);
   for(let j=0;j<11;j++)line(-5.99,32.5+j*1.3,6,33.85+j*1.3,C,.42);
   path('M-11 24L-7.9 21.5H7.9L11 24V30H-11Z',G,.52,K);
   rect(-10,25,20,2.4,C);line(-10.6,28.5,10.6,28.5,G,.34);
   for(let a of [-1,1]){screw(7.7*a,26.2,1.05);line(a*11.1,24.5,a*15.3,24.5,C,.32);line(a*11.1,26.4,a*13.4,26.4,C,.32)}
   rect(-10.5,44.3,21,5.3,K,G,.53,.45);rect(-9.45,45.55,18.9,2.4,C);
   function jaw(y,dir){
     shift(0,y);group('scale(1 '+dir+')');
     path('M-25 0V-7.3L-22.8 -9.5H22.8L25 -7.3V0Z',G,.5,K);
     rect(-24.4,-7.12,48.8,6.47,C);
     clip('M-24.4 -7.11H24.4V-.65H-24.4Z');
     for(let j=-29;j<31;j+=7.05)path('M'+pt(j,-7.65)+'l5.2 7.7h3.74l-5.2 -7.7Z',K,0,K);
     for(let j=-29;j<31;j+=7.05)line(j+4.2,-7.6,j+9.4,.15,G,.43);
     end();
     rect(-20.1,.15,40.2,1.46,G);line(-19.9,2.5,19.9,2.5,G,.35);
     for(let x of [-20,20])screw(x,-8.25,.78);end();end()
   }
   jaw(56,1);jaw(87,-1);
   // A corrugated wave buckles at the centre.
   for(let j=0;j<19;j++){
     let t=j/18;path(curve(170,v=>{let x=(v-.5)*35.6,p=exp(-x*x/98);return [x,71.5+(t-.5)*(19.4-11.45*p)+p*(4.4*sin(.61*x-.75*t)+1.85*sin(1.34*x-.38*t))]}),j===9?G:j%3===0?W:C,j===9?.59:.27);
   }
   for(let x of [-12.7,-8.45,8.45,12.7])line(x,97.1,x,104.3,C,.43);
   rect(-24.6,104.25,49.2,5.7,K,G,.48,.65);rect(-23.2,105.46,46.4,1.3,C);
   for(let x of [-21,-17,17,21])screw(x,107.25,1.03);
   for(let j=0;j<3;j++)line(-19+j*4,111.6+j*1.18,19-j*4,111.6+j*1.18,C,.33);
   end();
 }
 function hammer(){
  shift(c,0);
  for(let a of [-1,1]){group('scale('+a+' 1)');
   path('M4 26.8H14.6Q17.3 26.8 17.3 29.5V33Q17.3 34.3 15.9 34.3H13.8V31.5H4Z',G,.48,K);
   rect(7.1,26.15,8.7,5.96,C,G,.36,.95);for(let j=0;j<6;j++)line(8.15+j*1.3,26.8,8.15+j*1.3,31.3,K,.51);
   line(12.4,39,12.4,47,C,.4);line(14.55,37,14.55,42.5,G,.33);
   line(9.7,60,9.7,68.6,C,.33);line(7.75,65.6,7.75,70.6,G,.36);
   end()}
  path('M-6.64 35V25.4Q-6.64 22.5 -4.2 22.5H4.2Q6.64 22.5 6.64 25.4V35Z',G,.48,K);
  for(let j=0;j<4;j++)line(-4.4,25+j*1.9,4.4,25+j*1.9,C,.72);
  path('M-8.8 34H8.8V45.2L6.2 49.2V58L3.8 63.5H-3.8L-6.2 58V49.2L-8.8 45.2Z',G,.56,K);
  rect(-7.3,36.5,14.6,7.5,C);screw(-5.55,40,1.1);screw(5.55,40,1.1);
  path('M1.25 36.8L-2 40.5H-.15L-1.5 43.6L2.6 39H.48Z',K,0,K);
  for(let x of [-4.6,-3.1,-1.6,-.1,1.4,2.9,4.4])line(x,49.2,x,57.4,abs(x)<2?C:G,.51);
  rect(-6.3,58.4,12.6,2.3,K,G,.44,.28);
  rect(-3.7,63.5,7.4,4.7,C,G,.35,.74);
  path('M-1.58 68.2H1.58V81.2L0 86.8L-1.58 81.2Z',G,.4,K);
  line(-.72,68.5,-.72,81.7,C,.65);
  for(let a of [-1,1]){group('scale('+a+' 1)');
    for(let j=0;j<8;j++){let ang=.15+j*.195;let r=4.6+1.2*cos(j*2.15),b=8.5+4.6*pow(sin(j*2.3),2);line(r*cos(ang),87.5-r*sin(ang),b*cos(ang),87.5-b*sin(ang),j%3===0?W:G,j%3===0?.45:.31)}
    end()}
  for(let j=0;j<25;j++)path(curve(186,u=>{let x=(u-.5)*34;let a=exp(-j*.101)*exp(-x*x/101);return [x,90+j*.97-(4.8*pow(sin(1.19*x+.12*j),4)+1.55*sin(.77*x+.18*j))*a + 2.85*sin(x*.59-j*.245)*sin(j*pi/24)*exp(-x*x/160)]}),j<3?G:j%6<2?C:W,j===0?.48:.254);
  end()
 }
 function field(){
  shift(c,0);
  if(i===0){
   // Interlocked, eccentrically modulated loops with a generous void.
   for(let j=0;j<65;j++){
    let t=j/64,b=t*2*pi;
    let d=curve(254,u=>{let a=u*2*pi, r=19.5+6.6*cos(a*3+b*2)+3.6*sin(a*2-b);
      return [r*cos(a+.31*sin(b))+4.55*sin(b),62.8+1.46*r*sin(a+.31*sin(b))+9.8*cos(b)]},true);
    path(d,j%16===0?W:j%16<6?G:C,j%16===0?.38:.255);
   }
  }else if(i===1){
   for(let j=0;j<92;j++){
    let t=j/91;path(curve(144,u=>{let x=(u-.5)*51.6;
     let z=sin(pi*u),v=sin(t*pi),k=x*.16+6.85*t;
     return [x+2.8*v*z*sin(10*t+u*5),11.5+102*t+v*pow(z,1.15)*(9.3*sin(k+2.25*t)+4.2*cos(2.45*k-5.7*t))]}), j%13===0?G:j%13<5?C:W,j%13===0?.5:.27)
   }
  }else{
   for(let k=0;k<2;k++)for(let j=0;j<25;j++){
    let t=j/24,a=(t-.5)*2;
    path(curve(250,u=>{
     let b=(u*2.67+.12)*pi+k*pi;
     return [(10.45+5.25*a)*sin(b+.525*a)+1.33*sin(2*b),11+102*u+2.35*a*cos(b)]}),k===0?(j%8===0?G:W):(j%7===0?G:C),j%8===0?.34:.24)
   }
  }
  end()
 }
 if(back)field();else {title();[ribbedCan,press,hammer][i]()}
 brand();
 const dx=(w-(hp-3)*5.08)/2;
 let holes='';
 for(let x of [dx,w-dx])for(let y of [3,h-3])holes+='<rect x="'+(x-2.5)+'" y="'+(y-1.625)+'" width="5" height="3.25" rx="1.625" fill="black"/>';
 return '<svg class="board" viewBox="0 0 '+w+' '+h+'" style="aspect-ratio:'+w+'/'+h+'" role="img" aria-label="'+name+' '+(back?reverse+' reverse':'front')+'"><defs>'+defs+'<mask id="'+id+'"><rect width="100%" height="100%" fill="white"/>'+holes+'</mask></defs><g mask="url(#'+id+')" stroke-linecap="round" stroke-linejoin="round"><rect width="100%" height="100%" fill="var(--base)"/>'+s+'</g></svg>'
}
