// MODUL.ARCORE fitted previews in panel mm. The builder embeds the actual master
// without its black preview rectangle. These marks are for a grip study only.
const MA=(()=>{
 const black='#101112',gold='#f2c168',white='#f7f5eb';
 const logo=`/* FAMILY MARK */`;
 const wrap=(x,y,s)=>`<g transform="translate(${x} ${y})">${s}</g>`;
 const path=(d,weight=.25,col=gold)=>`<path d="${d}" stroke="${col}" stroke-width="${weight}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>`;
 const ring=(r,col=gold,weight=.25)=>`<circle r="${r}" fill="none" stroke="${col}" stroke-width="${weight}"/>`;
 const box=(x,y,w,h,fill=black,r=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
 const type=(x,y,label,size=2.5,color=white)=>`<text x="${x}" y="${y}" text-anchor="middle" fill="${color}" font-size="${size}">${label}</text>`;
 // Keep a 0.48 mm pitch between the wave traces. Leave the centre
 // of the plate clear for the title and repeat the gesture at the signal buses.
 function wave(x,y,length,amp=1,lanes=5,rotate=0){
   const lines=[];
   for(let i=0;i<lanes;i++){
     const a=amp,step=length/8,k=(i-(lanes-1)/2)*.48;
     lines.push(path(`M0 ${k} C${step} ${k} ${step} ${k-a} ${step*2} ${k-a} S${step*3} ${k+a} ${step*4} ${k+a} S${step*5} ${k-a} ${step*6} ${k-a} S${step*7} ${k} ${length} ${k}`,.21,i===lanes-2?white:gold));
   }
   return wrap(x,y,`<g transform="rotate(${rotate})">${lines.join('')}</g>`);
 }
 function brand(w,name){
   const m=w/2,end=name==='FRACAS'?14.8:15.8;
   return '<g class="identity">'+type(m,6.55,name,5.75)+wave(14,4.35,m-end-14,.87)+
    wave(m+end,4.35,m-end-14,.87)+wrap(m-14,118,logo)+'</g>';
 }
 function scale(d,hatched=false){
   const r=d/2+.92,pt=(a,z)=>[Math.sin(a*Math.PI/180)*z,-Math.cos(a*Math.PI/180)*z].map(n=>n.toFixed(3)).join(' ');
   let out=path('M'+pt(-135,r)+' A'+r+' '+r+' 0 1 1 '+pt(135,r),.25);
   for(let a=-135;a<=135;a+=15){
     const big=(a+135)%30===0;
     out+=path('M'+pt(a,r-(big?.47:.25))+' L'+pt(a,r+(a===0?.85:big?.51:.08)),.24,a===0?white:gold);
   }
   if(hatched){
     for(let i=10;i<135;i+=5)out+=path('M'+pt(i,r+.12)+' L'+pt(i-2,r+1.01),.2);
     out+=path('M'+pt(8,r+1)+' A'+(r+1)+' '+(r+1)+' 0 0 1 '+pt(134,r+1),.23);
   }
   return '<g class="graduations">'+out+'</g>';
 }
 function socket(name,out,compact=false){
   const y=compact?-6.65:-7.1;
   if(!out)return type(0,y+.87,name,2.4);
   const width=Math.max(7,name.length*1.35+1.4);
   // With two rows the tag sits between a 10 mm plug and the outer ring.
   const h=compact?1.99:2.55,mid=compact?-6.71:y;
   return '<g class="outputTag">'+ring(4.97)+ring(5.43)+box(-width/2,mid-h/2,width,h,gold,.15)+
     type(0,mid+(compact?.74:.86),name,compact?2.12:2.36,black)+'</g>';
 }
 // A node between two neighboring controls indicates a common strip.
 function node(x,y,horizontal=true){
   return wrap(x,y,path(horizontal?'M-2.3 0H2.3':'M0 -2.3V2.3')+'<circle r=".51" fill="'+gold+'"/>');
 }
 return {black,gold,white,wrap,path,ring,box,type,brand,scale,wave,socket,node};
})();
