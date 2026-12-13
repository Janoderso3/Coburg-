// Feuerwehr-Simulator – Umgebung
// Gelände, Straße, Vorplatz, Wohnhäuser, Bäume, Straßenlaternen, Parkplatz, Fahnenmasten
// und Außenstrahler über den Toren.
'use strict';
(function(){
const FW=window.FW,{bx,pl,fl,col,cyl,cylG,MAT,M,T,txt,world,lin,scene,houseMat}=FW;

// Standorte der Nachbarwachen (Mitte der Fahrzeughalle in x, Torebene z = 6), gebaut in wachen.js
FW.SITES={mh:-170,ol:150};
const nearSite=(x,z,m=0)=>Object.values(FW.SITES).some(sx=>Math.abs(x-sx)<30+m&&z>-34&&z<19+m);
/* ---------- Gelände und Straße ---------- */
fl(500,500,MAT.grass,0,0,0,[125,125]);
fl(500,7.5,MAT.asph,0,.02,24.25,[125,2]);
fl(500,1.5,MAT.pave,0,.025,19.75,[250,.75]);fl(500,1.5,MAT.pave,0,.025,28.75,[250,.75]);
for(let x=-246;x<250;x+=6)fl(3,.15,MAT.line,x,.03,24.25);
// Vorplatz vor den Toren und Zufahrt zum Hof
fl(30,13,MAT.conc,9,.03,12.5,[7.5,3.25]);
fl(6,30,MAT.conc,21,.03,-9,[1.5,7.5]);
fl(4,13,MAT.pave,-14,.03,12.5,[2,6.5]);
// Parkplatz für Einsatzkräfte
fl(16,12,MAT.asph,-32,.03,12.5,[4,3]);
for(let i=0;i<6;i++){fl(.12,5,MAT.line,-39.5+i*2.8,.035,10);fl(.12,5,MAT.line,-39.5+i*2.8,.035,15.4)}
fl(6,13,MAT.conc,-25,.03,-4,[1.5,3]);
// Bordstein entlang der Straße mit abgesenkter Ausfahrt
const curb=M('#b9b6ae',{roughness:.85});
(()=>{let segs=[[-250,-40],[-24,-16],[-12,-6],[24,250]];
  Object.values(FW.SITES).forEach(sx=>{const g0=sx-18,g1=sx+18;segs=segs.flatMap(([a,b])=>b<=g0||a>=g1?[[a,b]]:[[a,g0],[g1,b]].filter(([p,q])=>q-p>.5))});
  segs.forEach(([a,b])=>bx(b-a,.12,.18,curb,(a+b)/2,.06,19,{cs:false}))})();
bx(500,.12,.18,curb,0,.06,29.5,{cs:false});
// Fahrbahnmarkierung „Feuerwehrzufahrt“ und Sperrfläche vor der Ausfahrt
for(let x=-5;x<=23;x+=1.4){const m=fl(.35,6.6,MAT.line,x,.032,24.25);m.rotation.y=.6}
fl(28.4,.15,MAT.line,9,.033,21);fl(28.4,.15,MAT.line,9,.033,27.5);
// Verkehrszeichen: Feuerwehrausfahrt
const exitT=FW.ctex(256,160,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);g.strokeStyle='#111';g.lineWidth=8;g.strokeRect(6,6,w-12,h-12);g.fillStyle='#c8102e';g.fillRect(18,18,w-36,44);g.fillStyle='#fff';g.font='700 34px '+FW.FC;g.textAlign='center';g.textBaseline='middle';g.fillText('FEUERWEHR',w/2,42);g.fillStyle='#111';g.font='700 40px '+FW.FC;g.fillText('AUSFAHRT',w/2,90);g.font='600 26px '+FW.FC;g.fillText('freihalten',w/2,128)},false);
[-6.6,24.6].forEach(x=>{cyl(.04,2.6,MAT.metal,x,1.3,19.3);pl(.8,.5,new THREE.MeshStandardMaterial({map:exitT,roughness:.6}),x,2.35,19.34);bx(.82,.52,.02,MAT.metal,x,2.35,19.32,{cs:false});col(x-.08,x+.08,19.22,19.38)});

/* ---------- Wohnhäuser ---------- */
const doorH=M('#5a4636');
function house(x,z,w,d,h,c,rc){
  bx(w,h,d,houseMat(c),x,h/2,z,{col:true,uv:[w/10,h/2.8]});
  const sh=new THREE.Shape(),ow=w/2+.45,rh=w*.42;sh.moveTo(-ow,0);sh.lineTo(ow,0);sh.lineTo(0,rh);sh.lineTo(-ow,0);
  const ge=new THREE.ExtrudeGeometry(sh,{depth:d+.7,bevelEnabled:false});ge.translate(0,0,-(d+.7)/2);
  const r=new THREE.Mesh(ge,M(rc,{roughness:.75}));r.position.set(x,h,z);r.castShadow=true;r.receiveShadow=true;world.add(r);
  bx(1.1,2.1,.1,doorH,x,1.05,z+(z>0?-(d/2+.05):d/2+.05),{cs:false});
}
const HC=['#efe8da','#e6d3b3','#dfe4e6','#f1e0c8','#d9cfc2','#ece6dc'],RC=['#7a3b2a','#3b3e43','#8a4630','#4a4c52'];
let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
for(let x=-92;x<=96;x+=20){const w=8+rnd()*3,d=9+rnd()*3;rnd();house(x,39+d/2-4.5,w,d,rnd()<.7?5.8:3.2,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}
for(let x=-88;x<=92;x+=22){if(x>-50&&x<36)continue;const w=8+rnd()*3,d=9+rnd()*2;house(x,-2,w,d,5.8,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}
for(let x=-60;x<=60;x+=24){const w=9+rnd()*2;house(x,-42,w,10,5.8,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}

/* ---------- Bäume ---------- */
const tr=[];
// Freihalten: Straße, Wache mit Technikflügel und Schlauchturm, Hof
const avoid=(x,z)=>(z>16&&z<32)||(x>-46&&x<28&&z>-30&&z<22)||nearSite(x,z,4);
for(let x=-120;x<=120;x+=7){[-24,-30,33,50,-55].forEach(z=>{const xx=x+rnd()*4,zz=z+rnd()*4;if(!avoid(xx,zz)&&!(z===33&&Math.abs(((xx+92)%20+20)%20-10)<6)&&!(z===-30&&Math.abs(xx%24)<7)&&rnd()<.75)tr.push([xx,zz,.8+rnd()*.6])})}
for(let i=0;i<70;i++){const a=rnd()*Math.PI*2,r=130+rnd()*110,x=Math.cos(a)*r,z=Math.sin(a)*r,s=1+rnd()*.8;if(!avoid(x,z))tr.push([x,z,s])}
const trunkI=new THREE.InstancedMesh(cylG,M('#5b4331'),tr.length),crownI=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,1),M('#3f6a2b',{roughness:.95}),tr.length);
const dm=new THREE.Object3D();
tr.forEach(([x,z,s],i)=>{dm.position.set(x,1.4*s,z);dm.scale.set(.18*s,2.8*s,.18*s);dm.rotation.set(0,0,0);dm.updateMatrix();trunkI.setMatrixAt(i,dm.matrix);
  dm.position.set(x,4.2*s,z);dm.scale.set(2.3*s,2.7*s,2.3*s);dm.rotation.y=rnd()*3;dm.updateMatrix();crownI.setMatrixAt(i,dm.matrix);
  if(Math.abs(z)<60&&Math.abs(x)<80)col(x-.25,x+.25,z-.25,z+.25)});
[trunkI,crownI].forEach(m=>{m.castShadow=true;m.receiveShadow=true;world.add(m)});

/* ---------- Straßenlaternen ---------- */
for(let x=-110;x<=110;x+=22){[[18.9,1],[29.6,-1]].forEach(([z,s])=>{const xx=x+(s<0?11:0);
  cyl(.07,6,MAT.char,xx,3,z);bx(.08,.08,1.2,MAT.char,xx,6,z+s*.55);bx(.3,.12,.5,MAT.slamp,xx,5.92,z+s*1.1,{cs:false});col(xx-.1,xx+.1,z-.1,z+.1);
  if(Math.abs(xx)<60)FW.lamp(xx,5.6,z+s*1.1,1.4,18,'#ffd9a0',true)})}

/* ---------- Parkplatz-Autos ---------- */
function carWheel(p,x,z,r,w){cyl(r,w,MAT.tire,x,r,z,p,0,Math.PI/2);cyl(r*.56,w+.02,MAT.rim,x,r,z,p,0,Math.PI/2)}
[[-38.1,10.5,'#3d4c63'],[-35.3,10.2,'#a7aaad'],[-29.7,10.6,'#6b1f24']].forEach(([x,z,c])=>{
  const g=new THREE.Group();g.position.set(x,0,z);world.add(g);
  bx(1.8,.7,4.3,M(c,{roughness:.3,metalness:.4}),0,.62,0,{p:g});bx(1.6,.55,2.2,MAT.glass,0,1.24,-.2,{p:g});
  [[1,1.35],[1,-1.35],[-1,1.35],[-1,-1.35]].forEach(([a,b])=>carWheel(g,a*.82,b,.32,.22));col(x-.95,x+.95,z-2.2,z+2.2)});

/* ---------- Fahnenmasten ---------- */
const flags=[];
[[-20.5,T.flagD],[-18.8,txt('FEUERWEHR',192,128,46,'#fff','#b3121c')]].forEach(([x,t])=>{
  cyl(.05,8,MAT.metal,x,4,17);
  const g=new THREE.Group();g.position.set(x,7.3,17);g.userData.dyn=true;world.add(g);
  const f=new THREE.Mesh(new THREE.PlaneGeometry(1.5,1),new THREE.MeshStandardMaterial({map:t,side:THREE.DoubleSide,roughness:.8}));f.position.set(.75,0,0);f.castShadow=true;g.add(f);
  flags.push(g);col(x-.1,x+.1,16.9,17.1)});

/* ---------- Hof hinter der Wache ---------- */
// Fahrradständer und Bank am Eingang
for(let k=0;k<5;k++){const x=-19.4+k*.7;bx(.04,.7,.6,MAT.metal,x,.35,8.4,{cs:false})}
col(-19.7,-16.4,8.1,8.7,{y1:.8});
bx(1.8,.08,.45,MAT.wood,-10.5,.46,7.4,{col:true});[-1,1].forEach(s=>bx(.06,.44,.4,MAT.char,-10.5+s*.8,.22,7.4,{cs:false}));
// Übungshydrant auf dem Hof
cyl(.14,.9,FW.M('#c41a1a',{roughness:.45}),22,.45,-3);cyl(.18,.08,FW.M('#c41a1a',{roughness:.45}),22,.92,-3);cyl(.06,.3,MAT.metal,22,.6,-2.82,world,Math.PI/2);col(21.82,22.18,-3.18,-2.82,{y1:1});

/* ---------- Außenstrahler über den Toren ---------- */
const spots=[0,12].map(x=>{const s=new THREE.SpotLight(lin('#fff1d6'),0,34,.95,.55,1.2);s.position.set(x,6.25,6.7);s.target.position.set(x,0,15);scene.add(s,s.target);bx(.5,.22,.35,MAT.dark,x,6.25,6.42,{cs:false});return s});

/* ---------- Blaulicht-Reflex in der Umgebung ---------- */
const blueL=new THREE.PointLight(lin('#3060ff'),0,16,1.6);scene.add(blueL);

FW.updWorld=function(now,nf,flashV){
  flags.forEach((g,i)=>g.rotation.y=Math.sin(now*1.7+i)*.18+.3);
  spots.forEach(s=>s.intensity=nf*.85);
  if(flashV&&flashV.blueOn){const p=flashV.g.position;blueL.position.set(p.x,3.4,p.z+flashV.L/2);blueL.intensity=2.4}else blueL.intensity=0;
};
})();
