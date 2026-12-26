// Indexed by EnvShape and OscShape from shapes.h. The signal comes from WASM.
const shapesFor=mode=>mode===0?['Classic','Fold','Steps','FM','Morph','Drift']:['Classic','Bend','Double','Ratchet','Bounce','Vary'];
const valueFor=(mode,model,n)=>{
 if(mode!==0&&model===3)return (2+Math.round(.06*n))+' hits';
 if(mode===0&&model===2)return n?(16-Math.round(Math.max(0,n-5)*14/95))+' levels':'Off';
 return n+'%';
};
const amountName=(mode,k)=>(mode===0?['Phase','Drive','Steps','FM depth','Sweep','Drift']:['Curve','Bend','Second peak','Count','Rebound','Variation'])[k];
