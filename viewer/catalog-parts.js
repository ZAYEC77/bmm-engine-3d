// Standalone illustrations in relative units. Never used as assembly coordinates.
function catalogIllustration(id) {
 const group=new THREE.Group(), V=THREE.Vector3, tau=Math.PI*2;
 const alloy=0xb6c1ca, steel=0x768492, dark=0x343e48, rubber=0x23292f,
       brass=0xc89552, orange=0xff8626, blue=0x1764bc, white=0xdde2df;
 const finishes=new Map();
 function add(geometry,color,x=0,y=0,z=0){
  if(!finishes.has(color)){
   const metallic=[alloy,steel,brass].includes(color);
   finishes.set(color,new THREE.MeshStandardMaterial({color,metalness:metallic?.52:.06,roughness:metallic?.31:.56,side:2}));
  }
  const m=new THREE.Mesh(geometry,finishes.get(color));
  m.position.set(x,y,z);group.add(m);return m;
 }
 function box(w,d,h,c=steel,x=0,y=0,z=0){
  const f=Math.min(w,d,h)*.09;
  function loop(a,b,k){
   return [[a-f,-b,k],[a,-b+f,k],[a,b-f,k],[a-f,b,k],[-a+f,b,k],[-a,b-f,k],[-a,-b+f,k],[-a+f,-b,k]];
  }
  const center=k=>Array.from({length:8},()=>[0,0,k]);
  const a=w/2,b=d/2,t=h/2;
  const m=grid([center(-t),loop(a-f,b-f,-t),loop(a,b,-t+f),loop(a,b,t-f),loop(a-f,b-f,t),center(t)],8,c);
  m.position.set(x,y,z);return m;
 }
 function ball(r,c,x,y,z){return add(new THREE.SphereGeometry(r,36,22),c,x,y,z)}
 function grid(rows,n,c){
  const g=new THREE.BufferGeometry(), faces=[], points=[];
  rows.forEach((row,i)=>row.forEach((p,j)=>{
   points.push(...p);
   if(i){const a=(i-1)*n+j,b=(i-1)*n+(j+1)%n;faces.push(a,b,a+n,b,b+n,a+n)}
  }));
  g.setAttribute('position',new THREE.Float32BufferAttribute(points,3));
  g.setIndex(faces);g.computeVertexNormals();return add(g,c);
 }
 function turn(profile,c=alloy,x=0,y=0,n=64){
  const m=grid(profile.map(([r,z])=>Array.from({length:n},(_,i)=>[r*Math.cos(tau*i/n),r*Math.sin(tau*i/n),z])),n,c);
  m.position.set(x,y,0);if(n<12)m.material.flatShading=true;return m;
 }
 function sleeve(r,h,z,c=alloy,bore=0,x=0,y=0,n=64){
  const a=-h/2,b=h/2,f=Math.min(h*.12,(r-bore)*.13,.055);
  const m=turn([[bore,a+f],[bore+f,a],[r-f,a],[r,a+f],[r,b-f],[r-f,b],[bore+f,b],[bore,b-f],[bore,a+f]],c,x,y,n);
  m.position.z=z;return m;
 }
 function path(points,r,c=steel,n=16){
  const pts=points.map(p=>new V(...p));
  let u=new V(1,0,0);
  return grid(pts.map((p,i)=>{
   const t=pts[Math.min(i+1,pts.length-1)].clone().sub(pts[Math.max(i-1,0)]).normalize();
   if(Math.abs(u.dot(t))>.99)u.set(0,1,0);
   u.addScaledVector(t,-t.dot(u)).normalize();
   const v=new V().crossVectors(t,u);
   return Array.from({length:n},(_,j)=>p.clone().addScaledVector(u,r*Math.cos(tau*j/n)).addScaledVector(v,r*Math.sin(tau*j/n)).toArray());
  }),n,c);
 }
 function coil(r,w,z,h,count,c=steel,span=tau*count){
  const steps=Math.ceil(Math.abs(span)*10);
  return path(Array.from({length:steps+1},(_,i)=>[r*Math.cos(span*i/steps),r*Math.sin(span*i/steps),z+h*i/steps]),w,c);
 }
 function repeat(n,r,fn){
  for(let i=0;i<n;i++){const a=tau*i/n;fn(r*Math.cos(a),r*Math.sin(a),a,i)}
 }
 function thread(r,h,z){sleeve(r,h,z,steel);coil(r,.037,z-h/2+.04,h-.08,Math.round(h*6),alloy)}
 function bolt(h,r=.38,stud=false){
  thread(r,h*.62,-h*.69);sleeve(r,h*.4,-h*.2);
  sleeve(r*1.85,.14,.07,steel,r*.8);sleeve(r*1.55,r*1.2,.13+r*.6,alloy,stud?r*.94:0,0,0,6);
  if(stud)thread(r,1.4,.7);
 }
 function bearing(r=1){
  sleeve(r,.62,0,steel,r*.82);sleeve(r*.58,.62,0,alloy,r*.4);
  repeat(12,r*.7,(x,y)=>ball(.125*r,alloy,x,y,0));
 }
 function seal(r=1){
  sleeve(r,.33,0,dark,r*.66);sleeve(r*.77,.12,.16,rubber,r*.64);
  coil(r*.84,.035,.17,0,1,steel);
 }
 function connector(x,y,z,w=.78){
  box(w,.65,.7,dark,x,y,z);box(w+.1,.74,.1,rubber,x,y,z+.33);
  box(w-.08,.54,.04,0x101418,x,y,z+.385);
  for(const s of [-1,1])box(.07,.16,.14,brass,x+s*w*.2,y,z+.44);
  box(w*.46,.16,.32,steel,x,y-.35,z);
 }
 function sender(length,c,hex=true){
  sleeve(.19,length,-length/2,c);sleeve(.36,.65,-.3,brass);
  if(hex)bolt(.78,.32);else {sleeve(.53,.16,0,dark);coil(.37,.064,-.35,0,1,rubber)}
  sleeve(.43,.68,.66,dark);connector(0,0,1.22);
 }
 function rotor(n,r,c,angle=.42){
  sleeve(.31*r,.64,0,c,.115*r);
  repeat(n,r*.62,(x,y,a)=>{box(.76*r,.12*r,.26,c,x,y).rotation.set(.34,0,a+angle)});
 }
 function exchanger(w,h,d,n){
  box(w,d,h,dark);
  for(let i=0;i<n;i++)box(.044,d+.05,h,alloy,(i/(n-1)-.5)*w);
  for(const s of [-1,1]){
   box(.44,d+.22,h+.2,steel,s*(w/2+.22));
   sleeve(.21,.78,.29*h*s,alloy,.15,s*(w/2+.2),-.5*d-.27).rotation.x=Math.PI/2;
  }
 }
 function bracket(w,h,c=steel){
  box(w,.6,.22,c);box(.28,.6,h,c,-w/2,0,h/2);
  for(const [x,z] of [[-w/2,h],[w/2,0]])sleeve(.48,.6,z,c,.24,x).rotation.x=Math.PI/2;
  box(Math.hypot(w*.6,h*.7),.12,.19,c,-w*.2,0,h*.35).rotation.y=Math.atan2(h*.7,w*.6);
 }
 function gasket(w,d,c=rubber){
  const p=[];
  for(let i=0;i<=96;i++){
   const a=tau*i/96;
   const edge=v=>Math.sign(v)*Math.pow(Math.abs(v),.38);
   p.push([w*edge(Math.cos(a)),d*edge(Math.sin(a)),0]);
  }
  path(p,.085,c);
  for(const s of [-1,1])for(const t of [-1,1])sleeve(.19,.15,0,c,.098,s*w*.76,t*(d+.13));
 }
 function line(r,c,bend,offset=0){
  const p=[[-3,offset,-1],[-1.8,offset,-1]];
  for(let i=1;i<=24;i++){
   const t=i/24,k=t*t*(3-2*t);
   p.push([-1.8+3.6*t,offset+bend*Math.sin(Math.PI*t),-1+2*k]);
  }
  p.push([3,offset,1]);path(p,r,c);
  for(const s of [-1,1]){
   sleeve(r*1.23,.43,s,steel,r*.91,2.81*s,offset).rotation.y=Math.PI/2;
   sleeve(r*1.33,.08,s,alloy,r*.9,2.65*s,offset).rotation.y=Math.PI/2;
  }
 }
 const [family,num]=id.split('.'), index=Number(num);
 switch(id){
 case 'block.017':case 'head.006':
  for(const z of [-1,1])coil(1,.075,z*(index===17?.03:.42),0,1,brass,Math.PI);
  for(let i=0;i<48;i++){
   const a=(i+.5)*Math.PI/48;
   box(index===17?.44:.09,.084,index===17?.14:.85,alloy,Math.cos(a),Math.sin(a)).rotation.z=a;
  }break;
 case 'block.020':case 'block.021':case 'head.007':seal(index===21?1.45:1);break;
 case 'block.022':case 'block.023':
  sleeve(1.62,.42,0,alloy,.98);seal();
  repeat(6,1.67,(x,y)=>sleeve(.31,.42,0,alloy,.14,x,y));
  box(3.5,.4,.47,steel,0,-1.52);break;
 case 'block.024':case 'timing.023':case 'block.025':{
  const fly=index===25,n=fly?112:family==='block'?60:8;
  sleeve(2,fly?.75:.16,0,steel,1.38);sleeve(1.45,.15,0,alloy,.43);
  if(fly){sleeve(1.92,.1,.4,alloy,1.18);sleeve(.67,.5,0,steel,.32)}
  repeat(n,2.03,(x,y,a,i)=>{if(fly||i<n-2)box(.19,fly?.07:6/n,fly?.28:.38,steel,x,y).rotation.z=a});
  repeat(6,.89,(x,y)=>sleeve(.13,.02,.08,dark,0,x,y));break;
 }
 case 'block.026':case 'head.008':case 'head.020':
 case 'pd.012':case 'pd.013':case 'pd.015':case 'pd.024':case 'pd.032':case 'pd.033':
 case 'timing.008':case 'timing.009':case 'timing.010':case 'timing.011':case 'timing.016':
 case 'timing.021':case 'timing.022':case 'timing.025':case 'oil.020':case 'oil.021':
 case 'oil.034':case 'oil.042':case 'air_exhaust.015':case 'cooling.011':
 case 'accessory.019':case 'accessory.020':
  bolt(1.7+index%4*.45,index===33?.29:.38,['timing.010','air_exhaust.015','pd.013'].includes(id));break;
 case 'block.027':sleeve(1,.12,0);sleeve(1,.4,.21,steel,.92);break;
 case 'block.028':case 'block.033':case 'pd.017':case 'oil.041':bolt(.66,.51);coil(.72,.064,.01,0,1,brass);break;
 case 'block.029':case 'block.030':case 'oil.033':case 'head.016':case 'head.029':
  sleeve(.5,index===29?3.4:2.25,0,alloy,.31);if(family==='head')sleeve(.58,.17,.62,brass,.31);break;
 case 'block.031':
  sleeve(.45,.45,0,brass,.24);
  path([[.32,0,0],[1,0,0],[1.25,0,.12],[1.4,0,.4],[1.7,0,1.4],[1.65,0,1.6],[1.35,0,1.93]],.115,brass);break;
 case 'head.005':
  for(let i=0;i<36;i++){
   const a=(i+.5)*Math.PI/36;
   box(.36,.9,.09,alloy,.75*Math.cos(a),0,.75*Math.sin(a)).rotation.y=-a;
  }
  for(const sign of [-1,1])sleeve(.41,.55,.275,steel,.18,sign*1.06);
  break;
 case 'pd.011':
  sleeve(.68,.53,0,steel,.28);box(1.06,.88,.54,steel,-.85);
  for(const sign of [-1,1])box(1.36,.32,.47,steel,.91,sign*.36).rotation.z=sign*.14;
  break;
 case 'head.015':sleeve(.54,.78,0,steel,.32);seal(.51);sleeve(.46,.36,.49,rubber,.29);coil(.46,.04,.54,0,1);break;
 case 'head.017':turn([[.8,0],[1,0],[1,.29],[.89,.29],[.8,.18],[.8,0]],steel);break;
 case 'head.019':gasket(3.8,1.3);break;
 case 'pd.020':case 'oil.026':case 'oil.032':gasket(1.55,1.12,index===20?steel:rubber);break;
 case 'head.023':case 'head.025':case 'remote.045':
  sleeve(1,.64,0,index===45?blue:dark);sleeve(.74,.58,-.56,rubber,.49);
  repeat(24,1,(x,y,a)=>{box(.13,.08,.53,index===45?blue:dark,x,y).rotation.z=a});
  if(index!==45)sleeve(.23,1,0,dark,.15,1.28).rotation.y=Math.PI/2;break;
 case 'head.026':
  // Reference envelope 97 mm, M10x1. Shoulder and terminal lengths estimated.
  turn([[0,-4.85],[.15,-4.8],[.22,-4.68],[.22,-2.05],[.39,-1.95],
        [.43,-1.79],[.43,2.6],[.21,2.7],[.21,4.65],[.17,4.85],[0,4.85]],alloy);
  coil(.455,.045,-1.64,1.7,17,steel);
  sleeve(.577,.82,2.18,steel,0,0,0,6);
  sleeve(.33,.31,2.73,dark);sleeve(.244,.37,4.42,steel);
  break;
 case 'pd.006':case 'pd.007':case 'pd.031':
  turn([[0,-2],[.13,-1.88],[.13,-.97],[.31,-.84],[.31,.95],[.21,1],[.21,1.63],[0,1.67]],alloy);
  if(index===31)ball(.42,steel,0,0,1.6);
  if(index===6)sleeve(.48,.9,.26,steel);break;
 case 'head.022':case 'head.030':case 'pd.010':case 'pd.027':case 'pd.028':
 case 'timing.020':case 'oil.019':case 'oil.024':case 'oil.025':case 'oil.029':
 case 'air_exhaust.032':case 'air_exhaust.035':case 'cooling.004':case 'cooling.006':
 case 'cooling.012':case 'cooling.016':case 'remote.051':
  coil(1,.085+.018*(index%4),0,0,1,rubber);break;
 case 'pd.029':case 'oil.004':case 'oil.040':
  sleeve(1,.16,0,brass,.63);break;
 case 'pd.014':sleeve(1,.89,0,alloy,.49,0,0,6);break;
 case 'pd.030':case 'cooling.013':
  if(index===13)path([[-1,0,0],[-.8,.2,0],[-.8,1.6,0],[-.6,2,0],[.6,2,0],[.8,1.6,0],[.8,.2,0],[1,0,0]],.09);
  else coil(1,.071,0,0,1,steel,5.81);break;
 case 'pd.009':case 'oil.035':case 'accessory.018':
  coil(.76,.088,0,index===9?3:1.7,7);if(index===18)sleeve(.58,2.1,.85,alloy,.34);break;
 case 'pd.016':case 'remote.036':case 'remote.040':
  path([[-3,0,0],[3,0,0]],.145,rubber);
  for(const x of [-2.55,-.85,.85,2.55]){
   path([[x,0,0],[x,-.4,.12],[x,-.6,.5],[x,-.6,.86]],.088,dark);
   if(index===40)sleeve(.22,.9,1.1,rubber,.12,x,-.6);else connector(x,-.6,1);
  }break;
 case 'pd.021':case 'pd.022':case 'accessory.016':
  rotor(index===22?2:6,1.34,steel);sleeve(.22,2.3,0,alloy);sleeve(1.44,.22,-.22,alloy,.23);break;
 case 'block.032':case 'pd.023':case 'oil.018':case 'oil.039':case 'remote.044':
  sleeve(.53,.86,0,index===44?dark:brass);sleeve(.6,.13,0,steel);
  for(const s of [-1,1])sleeve(.24,.72,.76*s,index===44?rubber:alloy,.14);
  if(index!==44)thread(.28,.5,-.81);break;
 case 'timing.007':sleeve(1.4,.28,0,steel,.41);sleeve(.64,1.27,.23,alloy,.4);
  repeat(3,1,(x,y)=>sleeve(.22,.08,.17,dark,.14,x,y));break;
 case 'timing.012':case 'timing.013':case 'timing.014':case 'timing.015':{
  const h=index===15?6:index===12?2.6:index===13?2:1.4,c=dark;
  box(3,.64,h,c);
  if(index!==13)sleeve(1.5,.64,index===14?-h/2:h/2,c).rotation.x=Math.PI/2;
  if(index===15||index===14)sleeve(.78,.21,-h/2,c,.48,0,-.4).rotation.x=Math.PI/2;
  if(index===12||index===15)coil(1.25,.05,0,0,1,steel,Math.PI).rotation.x=Math.PI/2;
  if(index===12||index===15)group.children.at(-1).position.set(0,-.33,h/2);
  for(const s of [-1,1]){
   box(.09,.16,h+.43,c,1.13*s,-.34,.18);
   for(const z of [-h*.4,h*.45])sleeve(.21,.62,z,c,.11,1.61*s).rotation.x=Math.PI/2;
  }
  for(let i=-2;i<=2;i++)box(.07,.13,h*.68,c,i*.38,-.33).rotation.y=.22;
  break;
 }
 case 'oil.022':
  box(5.6,2.7,.1,alloy);
  for(const x of [-2.73,2.73])box(.12,2.7,.43,steel,x,0,.16);
  for(const y of [-1.3,1.3])box(5.6,.1,.45,steel,0,y,.17);
  for(let i=-3;i<=3;i++)box(.39,2.08,.09,steel,i*.68,0,.16).rotation.y=.5;
  break;
 case 'air_exhaust.016':
  for(let i=0;i<32;i++){
   const a=(i+.5)*Math.PI/32;
   box(4.8,.11,.17,alloy,0,1.55*Math.cos(a),1.55*Math.sin(a)).rotation.x=a;
  }
  for(const sign of [-1,1]){
   box(4.8,.34,.12,steel,0,sign*1.64);
   for(const x of [-1.85,1.85])sleeve(.22,.12,0,steel,.1,x,sign*1.92);
  }
  break;
 case 'timing.017':
  sleeve(1.15,1.33,0,alloy,.43);sleeve(1.57,.24,.27,steel,.36);
  repeat(3,1.62,(x,y)=>sleeve(.34,.28,.27,alloy,.16,x,y));
  sleeve(.39,2.15,0,steel);seal(.52);break;
 case 'timing.018':rotor(8,1.55,dark);sleeve(1.5,.13,-.21,dark,.2);break;
 case 'timing.019':case 'accessory.014':case 'air_exhaust.012':
  bearing();if(family!=='accessory')sleeve(.81,.09,.33,rubber,.52);break;
 case 'timing.024':seal();sleeve(1,.1,-.35,rubber,.64);sleeve(.83,.4,-.2,rubber,.64);break;
 case 'oil.023':case 'remote.053':
  for(let i=0;i<11;i++)box(3.1,2,.12,i%2?steel:alloy,0,0,i*.14);
  for(const s of [-1,1])sleeve(.32,.68,1.74,alloy,.22,s*.87);break;
 case 'oil.027':case 'oil.028':case 'oil.036':
  if(index===27){box(.14,.05,6,steel);coil(.53,.13,3.77,0,1,orange);sleeve(.19,.6,3.04,orange)}
  else{const h=index===28?5:1.6;sleeve(.23,h,0,index===28?steel:orange,.16);turn([[.23,h/2-.3],[.45,h/2+.45],[.38,h/2+.45],[.16,h/2-.3]],orange)}
  break;
 case 'oil.030':case 'cooling.005':case 'cooling.017':case 'remote.058':
  sender(1.43,brass,family==='oil');break;
 case 'oil.031':
  sleeve(1,.25,0,alloy);sleeve(.53,1.96,.96,dark);connector(0,-.63,-.45);
  repeat(3,1,(x,y)=>sleeve(.26,.25,0,steel,.13,x,y));break;
 case 'oil.037':case 'oil.038':case 'air_exhaust.031':case 'air_exhaust.037':
 case 'air_exhaust.038':case 'accessory.021':case 'accessory.022':case 'accessory.023':
  bracket(index===21?1:2.8,index%2?1.9:1.32);break;
 case 'air_exhaust.013':sleeve(.12,4,0);thread(.15,1,1.51);sleeve(.41,.33,-2.25,steel,.22).rotation.x=Math.PI/2;break;
 case 'air_exhaust.014':case 'air_exhaust.036':
  sleeve(.42,1.54,0,steel,.21);sleeve(.72,.49,.92,alloy,.21,0,0,6);coil(.49,.085,.56,0,1,brass);break;
 case 'air_exhaust.029':sleeve(1,.12,0,alloy,.78);coil(.86,.04,.06,0,1,steel);break;
 case 'air_exhaust.039':case 'cooling.010':case 'remote.012':
  sleeve(1,.36,0,alloy,.93);box(.68,.23,.29,steel,0,-1);sleeve(.09,1.22,0,alloy,0,0,-1.06).rotation.y=Math.PI/2;
  if(index===12)coil(.93,.08,.27,0,1,rubber);break;
 case 'cooling.001':case 'cooling.003':case 'cooling.015':
  sleeve(.68,1.95,0,dark,.49);sleeve(.77,.14,.8,dark,.49);
  sleeve(.41,1.3,.06,dark,.3,1).rotation.y=Math.PI/2;
  if(index!==15){sleeve(1,.24,-.88,dark,.49);for(const s of [-1,1])sleeve(.27,.24,-.88,dark,.14,s*1.08)}
  else sleeve(.44,1.4,.1,dark,.33,-1).rotation.y=Math.PI/2;
  break;
 case 'cooling.002':
  sleeve(1.18,.14,0,alloy,.74);sleeve(.91,.13,.13,steel);
  sleeve(.31,1.83,-.41,brass);coil(.57,.059,-1.12,1.12,6);sleeve(.74,.13,-1.2,alloy);
  path([[-.83,0,0],[-.58,0,.57],[-.37,0,.68],[.37,0,.68],[.58,0,.57],[.83,0,0]],.081);break;
 case 'cooling.007':case 'cooling.008':case 'cooling.009':case 'cooling.014':case 'cooling.018':
 case 'remote.018':case 'remote.023':case 'remote.027':case 'remote.028':case 'remote.030':
 case 'remote.033':case 'remote.042':case 'remote.049':case 'remote.050':{
  const metal=[7,14,18,30,33,42].includes(index),r=index===30?.54:[18,27,28,33,42].includes(index)?.105:.32;
  line(r,metal?alloy:rubber,index%2?1:-1);
  if([18,33,42].includes(index))line(r,metal?steel:rubber,index%2?1:-1,.45);break;
 }
 case 'accessory.013':sleeve(1.24,.87,0,steel,.94);repeat(24,1.01,(x,y,a)=>{box(.33,.17,1.15,brass,x,y).rotation.z=a});break;
 case 'accessory.015':sleeve(1,.3,0,alloy,.69);repeat(6,.86,(x,y)=>sleeve(.12,.36,.05,dark,0,x,y));connector(0,-.7,.39);break;
 case 'accessory.024':case 'air_exhaust.021':case 'remote.017':case 'remote.054':
  sleeve(.94,2.62,0,dark);for(const s of [-1,1])sleeve(1,.32,s*1.25,alloy);
  sleeve(.59,.72,1.68,steel);sleeve(.31,.75,2,alloy);
  if(index===24){sleeve(.49,1.88,0,steel,0,1.27);sleeve(.16,.48,-1.08,brass,0,1.27);repeat(11,.32,(x,y,a)=>{box(.14,.11,.44,steel,x,y,2.15).rotation.z=a})}
  else connector(0,0,-1.64);break;
 case 'pd.008':case 'accessory.017':case 'remote.025':case 'remote.026':
  sleeve(.61,1.53,0,dark);sleeve(.67,.24,-.53,steel);connector(0,0,1);
  sleeve(.21,.83,-1.09,brass,.11);if(family==='remote')for(const s of [-1,1])sleeve(.13,.9,-.35,dark,.08,s*.91).rotation.y=Math.PI/2;break;
 case 'remote.006':box(2.5,1.62,.72,dark);box(2.28,.08,.51,0x101214,0,-.82);sleeve(.54,2,0,rubber,.44,0,1.47).rotation.x=Math.PI/2;break;
 case 'remote.013':case 'remote.032':case 'remote.037':case 'remote.038':case 'remote.063':case 'remote.064':
  box(1.1,.8,.78,dark);connector(0,0,.65);sleeve(.26,1.2,-.8,rubber);
  sleeve(.36,.22,0,dark,.17,.74);
  if(index===32)for(const s of [-1,1])sleeve(.123,1,-.77,steel,.075,.41*s);break;
 case 'remote.019':case 'remote.020':case 'remote.052':exchanger(6,index===20?3.8:2,index===52?1.3:.59,52);break;
 case 'remote.021':case 'remote.024':
  ball(1.34,index===21?white:dark,0,0,0).scale.z=.79;sleeve(1.39,.12,0,steel);
  sleeve(.44,.28,1.09,index===21?blue:dark);
  sleeve(.17,.85,0,dark,.11,1.57).rotation.y=Math.PI/2;break;
 case 'remote.022':
  for(const s of [-1,1]){
   sleeve(1.57,.45,0,dark,1.43,1.55*s);
   for(const t of [-1,1])box(.12,3.1,.25,dark,1.55*s).rotation.z=t*.78;
   box(6.28,.16,.35,dark,0,s*1.56);
  }break;
 case 'remote.029':
  turn([[.47,-2.5],[.47,-1.9],[1,-1.4],[1,1.4],[.47,1.9],[.47,2.5],[.4,2.5],[.4,-2.5],[.47,-2.5]],steel);
  for(const s of [-1,1]){sleeve(1.05,.12,s*1.38,alloy,.92);sleeve(.14,.59,s,brass,.08,1.17).rotation.y=Math.PI/2}break;
 case 'remote.031':case 'remote.034':case 'remote.055':case 'remote.056':case 'remote.057':
  sender(index===34?1.51:2.35,alloy);
  path([[0,0,1.5],[0,0,2.4],[.29,0,2.71],[1.6,0,3.2]],.11,rubber);break;
 case 'remote.066':
  box(4,2.8,.65,rubber);
  for(let i=0;i<4;i++)box(.79,1,1,dark,i*.93-1.4,.64,.65);
  for(let i=0;i<10;i++)for(let j=0;j<2;j++)box(.26,.42,.47,[blue,orange,0x903328][(i+j)%3],i*.36-1.62,-.37-j*.54,.49);
  break;
 case 'remote.067':
  box(4,.9,.31,steel);for(let i=-2;i<=2;i++)connector(i*.76,0,.46,.57);
  break;
 case 'remote.035':case 'remote.039':case 'remote.048':
  box(3.8,2.7,.84,index===35?alloy:dark);
  for(let i=-6;i<=6;i++)box(.09,2.3,.18,index===35?steel:rubber,i*.26,0,.49);
  for(const s of [-1,1])connector(s*.89,-1.44,.13,1.45);break;
 case 'remote.041':case 'remote.043':
  sleeve(1.6,1.32,0,rubber);sleeve(1.69,.18,0,steel);sleeve(.53,.26,.7,dark);thread(.16,1.3,1.29);
  if(index===43)repeat(4,1.1,(x,y)=>sleeve(.1,.81,-.95,alloy,0,x,y));break;
 case 'remote.046':case 'remote.047':{
  // Twisted airfoil sections with swept tips terminating in the outer ring.
  const blades=index===46?9:7;
  repeat(blades,0,(_,__,a)=>{
   const rows=Array.from({length:22},(_,i)=>{
    const t=i/21,r=.74+1.75*t,chord=.41+.47*t;
    return Array.from({length:24},(_,j)=>{
     const phi=tau*j/24,u=Math.cos(phi),v=Math.sin(phi);
     const angle=a+.46*t*t+u*chord/(2*r);
     const height=(.16-.06*t)*u+.06*(1-u*u)+.024*v;
     return [r*Math.cos(angle),r*Math.sin(angle),height];
    });
   });
   grid(rows,24,dark);
  });
  sleeve(.82,.68,0,dark);sleeve(.53,.1,.35,steel);
  repeat(3,.39,(x,y)=>sleeve(.065,.06,.42,alloy,0,x,y,6));
  sleeve(2.53,.38,0,rubber,2.44);break;
 }
 case 'remote.059':case 'remote.060':case 'remote.061':
  box(1.4,1.4,1.4,dark);box(1.54,1.54,.13,rubber,0,0,-.7);
  for(const x of [-.41,.41])for(const y of [-.41,.41])box(.24,.06,.62,brass,x,y,-1.03);break;
 case 'remote.062':
  box(.32,.35,3,dark).rotation.y=.28;box(1.1,.41,2.29,rubber,-.43,0,-1.51);
  for(let i=-4;i<=4;i++)box(.99,.09,.07,dark,-.43,-.23,-1.51+i*.23);
  sleeve(.6,.89,1.4,steel,0,.41).rotation.x=Math.PI/2;connector(.41,0,2);break;
 case 'remote.065':box(3,.24,1.54,rubber);coil(.37,.052,0,1.85,3,orange).rotation.y=Math.PI/2;
  group.children[1].position.set(-.92,-.54,0);break;
 default:throw new Error('Missing catalog illustration: '+id);
 }
 return group;
}

// Allocate the second WebGL canvas only while the modal inspection is active.
let inspectingPart=false;
function inspectIllustration(part){
 const dialog=document.createElement('dialog');
 dialog.style.cssText='background:#111923;color:#e4edf6;border:1px solid #46596b;border-radius:16px;width:min(760px,94vw);padding:16px;max-height:94dvh;overflow:auto';
 dialog.setAttribute('aria-label',part.name);
 const bar=document.createElement('div');
 bar.style.cssText='display:flex;align-items:center;gap:12px;justify-content:space-between';
 dialog.append(bar);
 appendText(bar,'strong',part.id+' · '+part.name);
 const close=appendText(bar,'button','Закрити');
 close.type='button';close.onclick=()=>dialog.close();
 const stage=document.createElement('div');
 stage.style.cssText='height:clamp(180px,56dvh,570px);margin:12px 0;border-radius:10px;overflow:hidden;background:radial-gradient(ellipse at 50% 38%,#405267,#151f2b 78%)';
 dialog.append(stage);
 appendText(dialog,'small','Окрема 3D-ілюстрація · Пропорції орієнтовні. Поза збіркою CAD.');
 appendText(dialog,'p','Тягніть для обертання. Масштаб змінюється колесом або двома пальцями.');
 document.body.append(dialog);dialog.showModal();
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(34,1,.01,100);
 const model=catalogIllustration(part.id);
 const bounds=new THREE.Box3().setFromObject(model).getBoundingSphere(new THREE.Sphere());
 model.position.copy(bounds.center).multiplyScalar(-1/bounds.radius);
 model.scale.setScalar(1/bounds.radius);scene.add(model);
 scene.add(new THREE.HemisphereLight(0xf3f8ff,0xc8d4df,1.65));
 for(const [x,y,z,intensity] of [[3,-4,5,2.5],[-3,2,2,3],[-2,-3,-2,1.1]]){
  const light=new THREE.DirectionalLight(0xffffff,intensity);
  light.position.set(x,y,z);scene.add(light);
 }
 let renderer;
 try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:true})}
 catch(error){stage.textContent='Не вдалося запустити WebGL 2';dialog.addEventListener('close',()=>dialog.remove());return}
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));stage.append(renderer.domElement);
 camera.up.set(0,0,1);camera.position.set(3,-5,3);
 const orbit=new THREE.OrbitControls(camera,renderer.domElement);
 orbit.enablePan=false;orbit.minDistance=1.1;orbit.maxDistance=24;
 const draw=()=>renderer.render(scene,camera);
 function resize(){
  const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;
  renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();
  camera.position.setLength(1.1/Math.sin(Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1))));
  orbit.update();draw();
 }
 orbit.addEventListener('change',draw);
 inspectingPart=true;
 const observer=new ResizeObserver(resize);observer.observe(stage);resize();
 dialog.addEventListener('close',()=>{
  inspectingPart=false;observer.disconnect();orbit.dispose();
  for(const child of model.children)child.geometry.dispose();
  for(const mat of new Set(model.children.map(child=>child.material)))mat.dispose();
  renderer.dispose();renderer.forceContextLoss();dialog.remove();
 },{once:true});
}
