// Feuerwehr-Simulator – Feuerwache (Phase 2)
// Fahrzeughalle, Sozialtrakt mit Erd- und Obergeschoss, Treppenhaus, Technikflügel
// mit Atemschutzwerkstatt, Schlauchpflege, Schlauchturm, Werkstatt und Lager.
// Begehbare Innenräume mit Türen, Einrichtung, Beleuchtung und Arbeitsstationen.
'use strict';
(function(){
const FW=window.FW,{bx,pl,fl,ceil,col,cyl,wallX,wallZ,win,MAT,M,MT,acts,lamp,world,WT,txt,ctex,lin,FC,FB}=FW;

/* ---------- Maße ---------- */
const H_HALL=6.5,EG=3.4,OGH=3.0,TOP=6.9,TECH=3.6;
const BAYX=[-2,6,14];
FW.BAYX=BAYX;

/* ---------- Räume (für HUD, Wachenbuch, Lageplan) ---------- */
// [name, x0,x1,z0,z1, ebene, beschreibung, spawn:[x,z,yaw]]
const ROOMS=[
  ['Fahrzeughalle',-6,18,-14,6,0,'Drei Stellplätze, Rolltore, Abgasabsaugung, Einsatzkleidung',[2,4.8,-.45]],
  ['Aufenthaltsraum',-12,-6,-2,6,0,'Küche mit Kaffeemaschine, Esstisch und Sofaecke',[-9,-.6,Math.PI]],
  ['Wachbüro',-12,-6,-14,-4,0,'Alarmmonitor, Schreibtisch mit Wachenbuch, Funkplatz',[-9,-5,0]],
  ['Verbindungsgang',-12,-6,-4,-2,0,'Kürzester Weg vom Flur in die Fahrzeughalle',[-10,-3,-Math.PI/2]],
  ['Flur und Treppenhaus',-16,-12,-14,6,0,'Haupteingang, Aushang, Treppe ins Obergeschoss',[-14,4.6,0]],
  ['Umkleide',-22,-16,-14,-4,0,'Spinde für Dienst- und Privatkleidung',[-17,-6.5,Math.PI/2]],
  ['Sanitär Herren',-22,-16,-4,1,0,'Waschbecken, Toiletten, Dusche',[-17,-1.5,Math.PI/2]],
  ['Sanitär Damen',-22,-16,1,6,0,'Waschbecken, Toiletten, Dusche',[-17,3.5,Math.PI/2]],
  ['Atemschutzwerkstatt',-6,0,-22,-14,0,'Prüfstand, Atemluftkompressor, Flaschenlager',[-3,-15,0]],
  ['Schlauchpflege',0,6,-22,-14,0,'Schlauchwaschanlage und Zugang zum Schlauchturm',[3,-15,0]],
  ['Schlauchturm',1.5,4.5,-25,-22,0,'Trocknung der gewaschenen Schläuche',[3,-22.6,0]],
  ['Werkstatt',6,12,-22,-14,0,'Werkbänke, Werkzeugwand, Gerätewartung',[9,-15,0]],
  ['Lager',12,18,-22,-14,0,'Verbrauchsmaterial und Reserven',[15,-15,0]],
  ['Flur Obergeschoss',-16,-12,-14,6,1,'Treppenhaus mit Galerie',[-14,-7.5,Math.PI]],
  ['Wachleitung',-12,-6,-14,-6,1,'Büro der Wachleitung mit Blick in die Halle',[-10.5,-7.2,0]],
  ['Schulungsraum',-12,-6,-6,6,1,'Unterrichtsraum mit Beamer, Blick in die Halle',[-10.5,4.5,0]],
  ['Ruheraum',-22,-16,-14,-4,1,'Betten für Bereitschaftszeiten',[-17,-6.5,Math.PI/2]],
  ['Kleiderkammer',-22,-16,-4,6,1,'Persönliche Schutzausrüstung auf Vorrat',[-17,-3.3,Math.PI*.82]],
];
FW.ROOMS=ROOMS;
FW.zoneAt=(x,z,y)=>{const lv=y>2.4?1:0;for(const r of ROOMS){if(r[5]===lv&&x>=r[1]&&x<=r[2]&&z>=r[3]&&z<=r[4])return r}return null};

/* ---------- Hilfen ---------- */
const lampPanel=(x,y,z,w=1.2,d=.6)=>bx(w,.05,d,MAT.lamp,x,y-.03,z,{cs:false});
function legs(x,y,z,w,d,h,m=MAT.metal){[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.05,h,.05,m,x+a*(w/2-.06),y+h/2,z+b*(d/2-.06),{cs:false}))}
function table(x,z,w,d,y=0,m=MAT.woodL){bx(w,.05,d,m,x,y+.75,z,{col:true});legs(x,y,z,w,d,.73)}
function chair(x,z,ry,y=0){const g=new THREE.Group();g.position.set(x,y,z);g.rotation.y=ry;world.add(g);bx(.46,.06,.46,MAT.char,0,.46,0,{p:g});bx(.46,.5,.05,MAT.char,0,.74,-.21,{p:g});[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.035,.44,.035,MAT.metal,a*.2,.22,b*.2,{p:g,cs:false}))}
function shelfRack(x,z,w,d,h,y=0,lv=4,m=MAT.metal,items){[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.05,h,.05,m,x+a*(w/2-.03),y+h/2,z+b*(d/2-.03),{cs:false}));for(let k=0;k<lv;k++){const yy=y+.12+k*(h-.2)/(lv-1);bx(w,.03,d,m,x,yy,z,{cs:false});if(items&&k<lv-1)items(yy,k)}col(x-w/2,x+w/2,z-d/2,z+d/2,{y0:y,y1:y+h})}
function monitor(x,y,z,ry,on=true){const g=new THREE.Group();g.position.set(x,y,z);g.rotation.y=ry;world.add(g);bx(.56,.34,.04,MAT.dark,0,.3,0,{p:g});pl(.52,.3,on?FW.MB('#3a6ea8'):MAT.screenOff,0,.3,.021,0,g);bx(.06,.16,.06,MAT.dark,0,.08,-.02,{p:g});bx(.24,.02,.18,MAT.dark,0,.01,0,{p:g})}
function bed(x,z,y=0,along='z'){const w=along==='z'?.95:2.05,d=along==='z'?2.05:.95;bx(w,.35,d,MAT.metal,x,y+.2,z,{col:true});bx(w-.06,.16,d-.06,MAT.bed,x,y+.45,z,{cs:false});bx(w-.08,.06,(d-.08)*.72,MAT.blanket,x,y+.56,along==='z'?z+.2:z,{cs:false});if(along==='z')bx(.6,.1,.35,MAT.bed,x,y+.6,z-.78,{cs:false})}
function extinguisher(x,y,z){cyl(.09,.55,FW.M('#c81e1e',{roughness:.4}),x,y+.3,z);cyl(.03,.12,MAT.dark,x,y+.62,z)}
function exitSign(x,y,z,ry){const t=ctex(256,96,(g,w,h)=>{g.fillStyle='#1c9a49';g.fillRect(0,0,w,h);g.fillStyle='#fff';g.font='700 40px '+FC;g.textAlign='center';g.textBaseline='middle';g.fillText('NOTAUSGANG',w/2,h/2+2)},false);pl(.5,.18,FW.MB('#ffffff',{map:t}),x,y,z,ry)}
function sign(text,x,y,z,ry,w=1.1,bg='#1d2126',fg='#ffffff'){const t=txt(text,512,96,58,fg,bg);pl(w,w*96/512,new THREE.MeshStandardMaterial({map:t,roughness:.6}),x,y,z,ry);return t}
// Raumschild neben Türen
function doorSign(text,x,y,z,ry){sign(text,x,y,z,ry,.62,'#f1f3f5','#1d2126')}

/* ---------- Innentüren (öffnen automatisch beim Annähern) ---------- */
const DOORS=[];
const doorLeafM=FW.M('#e8e6e0',{roughness:.5}),frameM=FW.M('#9aa0a6',{roughness:.4,metalness:.5});
// axis 'x': Tür in Wand entlang x (Normale z); axis 'z': Wand entlang z
function idoor(x,z,axis,w=1.0,y=0,h=2.1,m=doorLeafM){
  const g=new THREE.Group();g.userData.dyn=true;world.add(g);
  const hx=axis==='x'?x-w/2:x,hz=axis==='z'?z-w/2:z;g.position.set(hx,y,hz);
  const leaf=new THREE.Group();g.add(leaf);
  if(axis==='x'){bx(w-.04,h-.02,.045,m,w/2,h/2,0,{p:leaf});bx(.12,.03,.05,MAT.metal,w-.12,1.05,.05,{p:leaf,cs:false});bx(.12,.03,.05,MAT.metal,w-.12,1.05,-.05,{p:leaf,cs:false})}
  else{bx(.045,h-.02,w-.04,m,0,h/2,w/2,{p:leaf});bx(.05,.03,.12,MAT.metal,.05,1.05,w-.12,{p:leaf,cs:false});bx(.05,.03,.12,MAT.metal,-.05,1.05,w-.12,{p:leaf,cs:false})}
  // Zarge
  if(axis==='x'){bx(.06,h,WT+.04,frameM,x-w/2-.03,y+h/2,z,{cs:false});bx(.06,h,WT+.04,frameM,x+w/2+.03,y+h/2,z,{cs:false});bx(w+.12,.06,WT+.04,frameM,x,y+h+.03,z,{cs:false})}
  else{bx(WT+.04,h,.06,frameM,x,y+h/2,z-w/2-.03,{cs:false});bx(WT+.04,h,.06,frameM,x,y+h/2,z+w/2+.03,{cs:false});bx(WT+.04,.06,w+.12,frameM,x,y+h+.03,z,{cs:false})}
  const d={x,z,y,axis,leaf,a:0,t:0,s:1};DOORS.push(d);return d;
}
// L: Spieler und Figuren ({x,y,z}); die Tür öffnet vom Nächsten weg
function updDoors(dt,L){if(!Array.isArray(L))L=[L];for(const d of DOORS){let P=null,bd=1.9;for(const q of L){if(Math.abs(q.y-d.y)>=1.5)continue;const e=Math.hypot(q.x-d.x,q.z-d.z);if(e<bd){bd=e;P=q}}const near=!!P;
  if(near&&d.t===0){const side=d.axis==='x'?Math.sign(P.z-d.z):Math.sign(P.x-d.x);d.s=-(side||1)}
  d.t=near?1:0;d.a+=(d.t-d.a)*Math.min(1,dt*7);const ang=d.a*1.45*d.s;
  d.leaf.rotation.y=d.axis==='x'?-ang:ang}}
FW.DOORS=DOORS;FW.updDoors=updDoors;

/* ---------- Böden und Decken ---------- */
fl(24,20,MAT.hallF,6,.035,-4,[6,5]);
for(const x of [2,10]){fl(.14,18,MAT.yel,x,.04,-4.5)}
for(const x of BAYX){fl(4.4,.14,MAT.yel,x,.04,4.2);fl(.3,9,MAT.dark,x,.04,-1.5)}
// Sozialtrakt EG
fl(4,20,MAT.tile,-14,.035,-4,[4,20]);
fl(6,8,MAT.woodT,-9,.035,2,[3,4]);fl(6,10,MAT.lino,-9,.035,-9,[3,5]);fl(6,2,MAT.tile,-9,.035,-3,[6,2]);
fl(6,10,MAT.lino,-19,.035,-9,[3,5]);fl(6,10,MAT.wtile,-19,.035,1,[12,20]);
// Technik
fl(24,8,MAT.conc,6,.035,-18,[6,2]);fl(3,3,MAT.conc,3,.035,-23.5,[1,1]);
// Obergeschoss: Decke (begehbar) mit Treppenauge
[[-22,-16,-14,6],[-12,-6,-14,6],[-16,-12,-9,6]].forEach(([x0,x1,z0,z1])=>{bx(x1-x0,.2,z1-z0,MAT.ceilM,(x0+x1)/2,EG-.1,(z0+z1)/2,{col:true,walk:true,cs:false})});
fl(6,20,MAT.lino,-19,EG+.005,-4,[3,10]);fl(6,12,MAT.woodT,-9,EG+.005,0,[3,6]);fl(6,8,MAT.lino,-9,EG+.005,-10,[3,4]);fl(4,15,MAT.lino,-14,EG+.005,-1.5,[2,7.5]);
// Decken
ceil(16,20,MAT.ceilM,-14,6.4,-4);
ceil(24,8,MAT.ceilM,6,TECH-.01,-18);ceil(3,3,MAT.ceilM,3,TECH-.01,-23.5);
ceil(24,20,FW.M('#d9dbdc',{roughness:.9,emissive:'#b9bbbc',emissiveIntensity:.25}),6,H_HALL-.01,-4);

/* ---------- Fahrzeughalle ---------- */
wallX(6,-6,18,H_HALL,BAYX.map(x=>[x,4.6,4.6]),MAT.plas,{cl:MAT.brick,cs:1});
wallZ(18,-14,6,H_HALL,[],MAT.plas,{cl:MAT.brick,cs:1});
wallX(-14,-6,18,H_HALL,[[-3,1.2,2.2],[3,1.2,2.2],[9,1.2,2.2],[15,2.0,2.4]],MAT.plas);
bx(24.1,H_HALL-TECH-.3,.04,MAT.brick,6,(H_HALL+TECH+.3)/2,-14-WT/2-.02,{uv:[24,(H_HALL-TECH)*2],cs:false});
wallZ(-6,-14,6,H_HALL,[[-3,1.2,2.3],[-10,1.6,5.8,4.4],[-1,2.2,5.8,4.4],[3.5,2.2,5.8,4.4]],MAT.plas);
// Sockelanstrich innen
const sockel=FW.M('#5d646b',{roughness:.7});
[[-5.8,-4.4],[.4,3.6],[8.4,11.6],[16.4,17.8]].forEach(([a,b])=>bx(b-a,1.2,.02,sockel,(a+b)/2,.6,6-WT/2-.012,{cs:false}));bx(.02,1.2,19.6,sockel,18-WT/2-.012,.6,-4,{cs:false});
[[-5.8,-3.7],[-2.3,2.3],[3.7,8.3],[9.7,13.9],[16.1,17.8]].forEach(([a,b])=>bx(b-a,1.2,.02,sockel,(a+b)/2,.6,-14+WT/2+.012,{cs:false}));
[[-13.8,-3.7],[-2.3,5.8]].forEach(([a,b])=>bx(.02,1.2,b-a,sockel,-6+WT/2+.012,.6,(a+b)/2,{cs:false}));
// Dach
bx(24.5,.35,20.5,MAT.roof,6,H_HALL+.175,-4);bx(24.7,.14,20.7,MAT.roofTop,6,H_HALL+.42,-4,{cs:false});
// Stahlträger
for(let z=-12;z<=4;z+=4){bx(24,.4,.18,MAT.steel,6,H_HALL-.22,z,{cs:false});bx(24,.03,.3,MAT.steel,6,H_HALL-.42,z,{cs:false})}
// Rolltore
const signTex=txt(()=>('Feuerwehr '+(FW.G?FW.G().name:'')).toUpperCase(),1024,128,92,'#fff','#b3121c');
pl(15,1.6,new THREE.MeshStandardMaterial({map:signTex,roughness:.5}),6,5.6,6+WT/2+.06);
const gates=BAYX.map((x,i)=>{const ge=new THREE.BoxGeometry(4.6,4.6,.08);ge.translate(0,-2.3,0);const m=new THREE.Mesh(ge,MAT.doorM);m.position.set(x,4.6,6);m.castShadow=true;m.receiveShadow=true;m.userData.dyn=true;world.add(m);
  bx(4.9,.5,.5,MAT.metal,x,4.85,5.55,{cs:false});[-1,1].forEach(s=>bx(.1,4.6,.14,MAT.metal,x+s*2.36,2.3,5.82,{cs:false}));
  const d={i,x,m,open:0,target:0};col(x-2.3,x+2.3,5.9,6.1,{on:()=>d.open<.85});
  bx(.14,.22,.06,MAT.dark,x+2.75,1.4,6-WT/2-.03);const led=bx(.05,.05,.02,M('#2aff6a',{emissive:'#2aff6a',emissiveIntensity:1.5}),x+2.75,1.44,6-WT/2-.065,{cs:false});led.userData.dyn=true;
  bx(.14,.22,.06,MAT.metal,x+2.75,1.4,6+WT/2+.07);d.led=led;
  sign(String(i+1),x,5.3,-14+WT/2+.02,0,.7,'#b3121c');
  acts.push({x:x+2.75,z:6,r:2.2,label:()=>'Tor '+(i+1)+(d.target?' schließen':' öffnen'),run:()=>{d.target=d.target?0:1;FW.toast('Tor '+(i+1)+(d.target?' öffnet':' schließt'))}});
  return d});
FW.gates=gates;
// Abgasabsaugung und Ladeerhaltung je Stellplatz
const hoseY=FW.M('#2b2b2b',{roughness:.8}),cableY=FW.M('#e6b512',{roughness:.6});
BAYX.forEach(x=>{bx(.12,.12,12,MAT.steel,x-1.6,H_HALL-.5,-4,{cs:false});
  const c=new THREE.CatmullRomCurve3([new THREE.Vector3(x-1.6,H_HALL-.6,-1.4),new THREE.Vector3(x-1.75,3.6,-2.1),new THREE.Vector3(x-1.5,1.4,-2.8),new THREE.Vector3(x-1.42,.75,-3.0)]);
  const m=new THREE.Mesh(new THREE.TubeGeometry(c,20,.07,8),hoseY);m.castShadow=true;world.add(m);
  const c2=new THREE.CatmullRomCurve3([new THREE.Vector3(x+1.9,H_HALL-.4,-1.6),new THREE.Vector3(x+1.95,3.5,-1.2),new THREE.Vector3(x+1.6,1.6,-.7),new THREE.Vector3(x+1.33,1.35,-.6)]);
  world.add(new THREE.Mesh(new THREE.TubeGeometry(c2,16,.015,6),cableY));
});
// Einsatzkleidung (Ständer an der Ostwand)
for(let z=-10.5;z<=1;z+=.66){bx(.56,2,.56,MAT.locker,17.55,1,z);cyl(.16,.14,MAT.helmet,17.45,1.95,z);bx(.32,.75,.36,MAT.jacketB,17.45,1.25,z,{cs:false});bx(.33,.06,.37,MAT.refl,17.45,1.05,z,{cs:false});bx(.33,.06,.37,MAT.yel,17.45,1.12,z,{cs:false});bx(.3,.6,.3,MAT.jacketB,17.45,.45,z,{cs:false});bx(.3,.18,.32,MAT.dark,17.45,.09,z,{cs:false})}
col(17.2,17.88,-10.9,1.4,{y1:2.1});
acts.push({x:17.1,z:-5,r:2,label:()=>FW.G().gear?'Einsatzkleidung ablegen':'Einsatzkleidung anlegen',run:()=>FW.toggleGear()});
// Wandausstattung Halle
extinguisher(-5.7,.4,-9);extinguisher(17.7,.4,3.5);extinguisher(10.3,.4,-13.75);
exitSign(-6+WT/2+.013,2.6,-3,Math.PI/2);
bx(1.2,1.6,.3,MAT.locker,11.8,.8,-13.7,{col:true});sign('Erste Hilfe',11.8,1.75,-13.53,0,.9,'#1c9a49');
// Hallenuhr (zeigt Spielzeit)
function clockTex(){return ctex(128,128,(g,w,h)=>{const m=FW.G?FW.G().min:420,hh=(m/60)%12,mm=m%60;g.fillStyle='#f6f6f2';g.beginPath();g.arc(64,64,62,0,7);g.fill();g.strokeStyle='#222';g.lineWidth=5;g.stroke();g.fillStyle='#222';for(let k=0;k<12;k++){const a=k/12*Math.PI*2;g.fillRect(64+Math.sin(a)*50-2,64-Math.cos(a)*50-5,4,10)}const hand=(a,l,wd)=>{g.lineWidth=wd;g.beginPath();g.moveTo(64,64);g.lineTo(64+Math.sin(a)*l,64-Math.cos(a)*l);g.stroke()};g.strokeStyle='#111';hand(hh/12*Math.PI*2,30,6);hand(mm/60*Math.PI*2,46,4);g.strokeStyle='#c41a1a';g.fillStyle='#c41a1a';g.beginPath();g.arc(64,64,4,0,7);g.fill()},false,true)}
const clocks=[clockTex()];FW.clocks=clocks;
const clockM=new THREE.MeshStandardMaterial({map:clocks[0],roughness:.4});
pl(.7,.7,clockM,11.5,4.9,-14+WT/2+.02,0);pl(.42,.42,clockM,-6-WT/2-.012,2.4,0,-Math.PI/2);
// Beleuchtung Halle
for(const x of BAYX)for(const z of [-9,-1]){bx(.3,.08,4.2,MAT.lamp,x,H_HALL-.06,z,{cs:false});lamp(x,H_HALL-.6,z,1.15,16)}

/* ---------- Sozialtrakt: Außenwände ---------- */
wallX(6,-22,-6,TOP,[[-14,1.8,2.4]],MAT.plas,{cl:MAT.render,cs:1});
wallX(-14,-22,-6,TOP,[],MAT.plas,{cl:MAT.render,cs:-1});
wallZ(-22,-14,6,TOP,[],MAT.plas,{cl:MAT.render,cs:-1});
bx(16.5,.3,20.5,MAT.roof,-14,TOP-.15,-4);bx(16.7,.12,20.7,MAT.roofTop,-14,TOP+.06,-4,{cs:false});
// Gesims zwischen den Geschossen
bx(16.3,.12,.06,FW.M('#b9b2a4'),-14,EG,6+WT/2+.07,{cs:false});bx(.06,.12,20.3,FW.M('#b9b2a4'),-22-WT/2-.07,EG,-4,{cs:false});
// Eingang mit Vordach und Schiebetür
bx(3.2,.16,1.8,MAT.dark,-14,2.8,7,{});[-1,1].forEach(s=>cyl(.05,2.75,MAT.metal,-14+s*1.45,1.38,7.75));
const entTex=txt('Feuerwache · Eingang',512,64,40,'#1d2126');pl(2.2,.28,new THREE.MeshStandardMaterial({map:entTex,transparent:true}),-14,3.05,6.2);
const slide=[-1,1].map(s=>{const g=new THREE.Group();g.userData.dyn=true;world.add(g);g.position.set(-14+s*.45,0,6);bx(.9,2.35,.04,MAT.glassI,0,1.18,0,{p:g,cs:false});bx(.9,.06,.06,MAT.metal,0,2.33,0,{p:g});bx(.04,2.35,.06,MAT.metal,s*.43,1.18,0,{p:g});return{g,s}});
let slideO=0;FW.updSlide=(dt,L)=>{if(!Array.isArray(L))L=[L];const near=L.some(P=>Math.abs(P.x+14)<1.5&&Math.abs(P.z-6)<2.2&&P.y<1);slideO+=((near?1:0)-slideO)*Math.min(1,dt*6);slide.forEach(o=>o.g.position.x=-14+o.s*(.45+slideO*.85))};
// Fenster EG/OG
[-10.6,-7.6].forEach(x=>{win(x,1.65,6,0,1,1.8,1.3);win(x,EG+1.6,6,0,1,1.8,1.3)});
[-20.3,-17.7].forEach(x=>{win(x,2.3,6,0,1,1,.5);win(x,EG+1.6,6,0,1,1.4,1.2)});
win(-14,EG+1.7,6,0,1,1.4,1.4);
[-11,-7,-1,3].forEach(z=>{win(-22,2.3,z,-1,0,1.2,.5);win(-22,EG+1.6,z,-1,0,1.4,1.2)});
win(-9,1.65,-14,0,-1,2,1.3);win(-19,2.3,-14,0,-1,1.4,.5);win(-9,EG+1.6,-14,0,-1,2,1.3);win(-19,EG+1.6,-14,0,-1,1.6,1.2);win(-14,EG*.75,-14,0,-1,1.2,2.6);
[-10,-4,2].forEach(z=>win(18,5.1,z,1,0,3.2,.9));
[0,8].forEach(x=>win(x,5.1,-14,0,-1,3.2,.9));

/* ---------- Sozialtrakt EG: Innenwände ---------- */
wallZ(-16,-14,6,EG,[[-6.5,1,2.1],[-1.5,1,2.1],[3.5,1,2.1]],MAT.plas);
wallZ(-12,-14,6,EG,[[-3,2,2.4],[1,1,2.1]],MAT.plas);
wallX(-4,-12,-6,EG,[[-9,1,2.1]],MAT.plas);
wallX(-2,-12,-6,EG,[],MAT.plas);
wallX(1,-22,-16,EG,[],MAT.plas);
idoor(-16,-6.5,'z');idoor(-16,-1.5,'z');idoor(-16,3.5,'z');idoor(-12,1,'z');idoor(-9,-4,'x');idoor(-6,-3,'z',1.2,0,2.25,FW.M('#c8ccd0',{roughness:.4,metalness:.4}));
doorSign('Umkleide',-16+WT/2+.01,1.6,-7.4,Math.PI/2);doorSign('Herren',-16+WT/2+.01,1.6,-2.4,Math.PI/2);doorSign('Damen',-16+WT/2+.01,1.6,2.6,Math.PI/2);
doorSign('Aufenthalt',-12-WT/2-.01,1.6,1.9,-Math.PI/2);doorSign('Wachbüro',-9.9,1.6,-4+WT/2+.01,0);doorSign('Fahrzeughalle',-6-WT/2-.01,2.45,-3,-Math.PI/2);
// Fliesenspiegel Sanitär
[[-22+WT/2+.012,1],[-16-WT/2-.012,-1]].forEach(([x,s])=>bx(.02,2.0,9.6,MAT.wtile,x,1.0,1,{cs:false,uv:[19,4]}));
// Deckenleuchten EG
[[-9,2.5],[-9,-.6],[-9,-9],[-9,-12],[-14,3],[-14,-3],[-14,-8],[-19,-9],[-19,-12],[-19,-1.5],[-19,3.5]].forEach(([x,z])=>lampPanel(x,EG-.2,z));
lamp(-9,2.8,2.5,.9,9);lamp(-9,2.8,-3,.5,5);lamp(-9,2.8,-9.5,.9,9);lamp(-14,2.8,2,.7,8);lamp(-14,2.8,-6,.6,8);lamp(-19,2.8,-9,.8,9);lamp(-19,2.8,-1.5,.6,6);lamp(-19,2.8,3.5,.6,6);

/* ---------- Treppenhaus ---------- */
const stairM=FW.M('#8c9196',{roughness:.6}),nose=FW.M('#2c2f33',{roughness:.5}),railM=FW.M('#c41a1a',{roughness:.4,metalness:.3});
const RISE=.17,RUN=.28;
for(let k=1;k<=10;k++){const z1=-9-(k-1)*RUN,z0=-9-k*RUN,h=k*RISE;bx(1.4,h,RUN,stairM,-15.3,h/2,(z0+z1)/2,{col:true,walk:true});bx(1.4,.02,.04,nose,-15.3,h+.01,z1-.03,{cs:false})}
bx(4,1.7,2.2,stairM,-14,.85,-12.9,{col:true,walk:true});
for(let k=1;k<=10;k++){const z0=-11.8+(k-1)*RUN,z1=-11.8+k*RUN,h=1.7+k*RISE;bx(1.4,h,RUN,stairM,-12.7,h/2,(z0+z1)/2,{col:true,walk:true});bx(1.4,.02,.04,nose,-12.7,h+.01,z1-.03,{cs:false})}
bx(1.2,EG+1.0,2.8,MAT.plas,-14,(EG+1.0)/2,-10.4,{col:true});
// Geländer
const rail=(x0,y0,z0,x1,y1,z1)=>{const len=Math.hypot(x1-x0,y1-y0,z1-z0),m=new THREE.Mesh(FW.cylG,railM);m.scale.set(.025,len,.025);m.position.set((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3(x1-x0,y1-y0,z1-z0).normalize());world.add(m)};
rail(-14.65,1.0,-9,-14.65,2.7,-11.8);rail(-13.35,2.7,-11.8,-13.35,4.4,-9);rail(-15.95,1.0,-9,-15.95,2.7,-11.8);rail(-12.05,2.7,-11.8,-12.05,4.4,-9);
rail(-16,EG+1,-9,-13.4,EG+1,-9);for(let x=-15.8;x<-13.4;x+=.4)rail(x,EG,-9,x,EG+1,-9);
col(-16,-13.4,-9.05,-8.95,{y0:EG,y1:EG+1});
bx(2.6,1.0,.02,MAT.glassI,-14.7,EG+.5,-9,{cs:false});

/* ---------- Sozialtrakt OG: Innenwände ---------- */
wallZ(-16,-14,6,OGH,[[-6.5,1,2.1],[-1,1,2.1]],MAT.plas,{y:EG});
wallZ(-12,-14,6,OGH,[[-7.5,1,2.1],[-4.5,1,2.1],[4.5,1,2.1]],MAT.plas,{y:EG});
wallX(-6,-12,-6,OGH,[],MAT.plas,{y:EG});
wallX(-4,-22,-16,OGH,[],MAT.plas,{y:EG});
idoor(-16,-6.5,'z',1,EG);idoor(-16,-1,'z',1,EG);idoor(-12,-7.5,'z',1,EG);idoor(-12,-4.5,'z',1,EG);idoor(-12,4.5,'z',1,EG);
doorSign('Ruheraum',-16+WT/2+.01,EG+1.6,-7.4,Math.PI/2);doorSign('Kleiderkammer',-16+WT/2+.01,EG+1.6,-1.9,Math.PI/2);
doorSign('Wachleitung',-12-WT/2-.01,EG+1.6,-8.4,-Math.PI/2);doorSign('Schulungsraum',-12-WT/2-.01,EG+1.6,-3.6,-Math.PI/2);
// Innenfenster zur Halle
[[-10,1.6],[-1,2.2],[3.5,2.2]].forEach(([z,w])=>{bx(.02,1.4,w,MAT.glassI,-6,5.1,z,{cs:false});bx(.3,.06,w+.1,frameM,-6,4.4,z,{cs:false});bx(.3,.06,w+.1,frameM,-6,5.8,z,{cs:false})});
col(-6.15,-5.85,-14,6,{y0:EG,y1:EG+3});
[[-9,4],[-9,0],[-9,-4],[-9,-10],[-9,-12.5],[-14,2],[-14,-4],[-14,-11.5],[-19,-12],[-19,-7],[-19,1],[-19,4]].forEach(([x,z])=>lampPanel(x,6.4,z));
lamp(-9,6.0,2,.9,9);lamp(-9,6.0,-3,.8,9);lamp(-9,6.0,-10.5,.8,9);lamp(-14,6.0,-1,.6,9);lamp(-14,6.0,-11.5,.7,7);lamp(-19,6.0,-9,.6,9);lamp(-19,6.0,1,.7,9);

/* ---------- Technikflügel ---------- */
wallX(-22,-6,18,TECH+.3,[[3,1.0,2.1]],MAT.plas,{cl:MAT.brick,cs:-1});
wallZ(-6,-22,-14,TECH+.3,[],MAT.plas,{cl:MAT.brick,cs:-1});
wallZ(18,-22,-14,TECH+.3,[[-18,1.6,2.3]],MAT.plas,{cl:MAT.brick,cs:1});
[0,6,12].forEach(x=>wallZ(x,-22,-14,TECH,[],MAT.plas));
bx(24.5,.3,8.5,MAT.roof,6,TECH+.15,-18);bx(24.7,.12,8.7,MAT.roofTop,6,TECH+.36,-18,{cs:false});
idoor(-3,-14,'x',1.2,0,2.2,FW.M('#c8ccd0',{roughness:.4,metalness:.4}));idoor(3,-14,'x',1.2,0,2.2,FW.M('#c8ccd0',{roughness:.4,metalness:.4}));idoor(9,-14,'x',1.2,0,2.2,FW.M('#c8ccd0',{roughness:.4,metalness:.4}));
idoor(3,-22,'x',1,0,2.1,FW.M('#c8ccd0',{roughness:.4,metalness:.4}));idoor(18,-18,'z',1.6,0,2.3,FW.M('#7d868f',{roughness:.4,metalness:.5}));
doorSign('Atemschutz',-3,2.55,-14+WT/2+.01,0);doorSign('Schlauchpflege',3,2.55,-14+WT/2+.01,0);doorSign('Werkstatt',9,2.55,-14+WT/2+.01,0);doorSign('Lager',15,2.7,-14+WT/2+.01,0);
[-3,3,9,15].forEach(x=>win(x,2.1,-22,0,-1,1.6,1.0));win(-6,2.1,-18,-1,0,1.4,1.0);
[[-3,-18],[3,-18],[9,-18],[15,-18]].forEach(([x,z])=>{lampPanel(x,TECH-.02,z,1.4,.4);lamp(x,TECH-.4,z,.95,9)});
// Schlauchturm
const TW=16;
wallZ(1.5,-25,-22,TW,[],MAT.plas,{cl:MAT.brick,cs:-1});wallZ(4.5,-25,-22,TW,[],MAT.plas,{cl:MAT.brick,cs:1});wallX(-25,1.5,4.5,TW,[],MAT.plas,{cl:MAT.brick,cs:-1});
bx(3.4,TW-TECH-.3,.04,MAT.brick,3,(TW+TECH+.3)/2,-22+WT/2+.02,{cs:false,uv:[3.4,(TW-TECH)*2]});bx(3.4,TW-TECH,.24,MAT.plas,3,(TW+TECH)/2,-22,{cs:false});
bx(3.4,.3,3.4,MAT.roofTop,3,TW+.15,-23.5);
for(let y=4.5;y<15;y+=3.2)pl(.5,1.4,MAT.glass,3,y,-25-WT/2-.07,Math.PI);
for(let x=1.8;x<=4.2;x+=.4)bx(.06,.12,3,MAT.steel,x,TW-1,-23.5,{cs:false});
lamp(3,3,-23.5,.7,8);lamp(3,10,-23.5,.5,9);lampPanel(3,TW-.3,-23.5,1.0,.4);

/* ---------- Einrichtung EG ---------- */
// Aufenthaltsraum: Küche, Esstisch, Sofa, Fernseher
bx(3.6,.9,.62,MAT.white,-9.6,.45,-1.6,{col:true});bx(3.64,.04,.66,MAT.dark,-9.6,.92,-1.6);bx(3.6,.7,.36,MAT.white,-9.6,2.15,-1.72);
bx(.32,.42,.36,MAT.dark,-11,1.15,-1.62);cyl(.08,.18,MAT.glass,-11,1.04,-1.5);bx(.6,.02,.4,MAT.metal,-8.6,.95,-1.6);
bx(.7,1.9,.66,MAT.white,-6.55,.95,-1.6,{col:true});bx(.02,.5,.03,MAT.metal,-6.88,1.3,-1.25,{cs:false});
table(-9.4,2.4,2.6,1.1);[-10.3,-9.4,-8.5].forEach(x=>{chair(x,1.5,0);chair(x,3.3,Math.PI)});
bx(2.2,.45,.9,MAT.sofa,-7.4,.23,5.3,{col:true});bx(2.2,.5,.2,MAT.sofa,-7.4,.6,5.65);bx(.9,.4,.5,MAT.woodL,-7.4,.2,4.2,{col:true});
bx(.06,.72,1.25,MAT.dark,-6.15,1.6,3.6);
acts.push({x:-11,z:-1.2,r:1.6,label:()=>'Kaffee kochen',run:()=>{const G=FW.G();G.stats.kaffee++;G.min+=4;FW.toast('Kaffee ist durchgelaufen ('+G.stats.kaffee+'. Kanne)')}});
// Wachbüro: Alarmmonitor, Schreibtisch, Funkplatz, Regal
bx(1.8,.05,.8,MAT.wood,-9,.74,-12.9,{col:true});legs(-9,0,-12.9,1.8,.8,.72);monitor(-9,.77,-13.1,0);chair(-9,-12.1,Math.PI);
bx(.4,2,1.6,MAT.woodL,-11.6,1,-10,{col:true});for(let i=0;i<4;i++)bx(.3,.3,1.4,i%2?MAT.red:MAT.char,-11.6,.35+i*.48,-10,{cs:false});
bx(1.6,.05,.7,MAT.woodL,-10.6,.74,-5.0,{col:true});legs(-10.6,0,-5,1.6,.7,.72);bx(.42,.16,.3,MAT.dark,-10.9,.85,-5.05);bx(.08,.2,.05,MAT.dark,-10.6,.85,-5.1);monitor(-10.2,.77,-5.2,0);chair(-10.6,-5.7,0);
const am=document.createElement('canvas');am.width=1024;am.height=576;const amTex=new THREE.CanvasTexture(am);amTex.encoding=THREE.sRGBEncoding;
bx(.05,1,1.72,MAT.dark,-6-WT/2-.03,1.8,-9);pl(1.6,.9,new THREE.MeshBasicMaterial({map:amTex,toneMapped:false}),-6-WT/2-.06,1.8,-9,-Math.PI/2);
FW.am={canvas:am,tex:amTex};
acts.push({x:-6.4,z:-9,r:2.2,label:()=>'Alarmmonitor ansehen',run:()=>FW.showAM()});
acts.push({x:-9,z:-12.4,r:1.5,label:()=>'Wachenbuch am Schreibtisch öffnen',run:()=>FW.openBook('ov')});
// Flur: Aushang, Bank, Pflanze
const boardTex=ctex(512,384,(g,w,h)=>{g.fillStyle='#b48a5a';g.fillRect(0,0,w,h);g.fillStyle='#fff';g.fillRect(24,24,220,300);g.fillStyle='#fff6c8';g.fillRect(270,40,210,150);g.fillStyle='#fff';g.fillRect(280,210,190,140);g.fillStyle='#222';g.font='700 26px '+FB;g.fillText('Dienstplan',40,62);g.fillText('Übung',290,76);g.font='18px '+FB;for(let i=0;i<9;i++)g.fillRect(40,90+i*24,170-(i*13)%60,4);for(let i=0;i<4;i++)g.fillRect(290,100+i*20,150,4);for(let i=0;i<5;i++)g.fillRect(296,240+i*20,150-(i*17)%50,4)},false);
pl(1.6,1.2,new THREE.MeshStandardMaterial({map:boardTex,roughness:.8}),-12-WT/2-.01,1.6,3.8,-Math.PI/2);
acts.push({x:-12.6,z:3.8,r:1.6,label:()=>'Aushang lesen',run:()=>FW.dlg('Aushang',`<h3>Dienstbetrieb</h3><div class="row"><span>Übungsdienst</span><span>Mittwoch, 19:00 Uhr</span></div><div class="row"><span>Atemschutzübung</span><span>Erster Samstag im Monat</span></div><div class="row"><span>Fahrzeugpflege</span><span>Nach jedem Einsatz</span></div><h3>Hinweise</h3><ul><li>Fahrzeuge nach der Rückkehr sofort wieder einsatzbereit machen.</li><li>Gebrauchte Atemschutzgeräte in die Atemschutzwerkstatt, verschmutzte Schläuche in die Schlauchpflege.</li><li>Einsatzkleidung gehört an die Haken in der Fahrzeughalle.</li><li>Tore nach dem Ausrücken schließen.</li></ul>`)});
bx(.4,.45,1.4,MAT.woodL,-15.6,.23,4.6,{col:true});cyl(.22,.4,FW.M('#6b4a2a'),-12.5,.2,5.6);FW.cyl(.4,.6,FW.M('#3f6a2b',{roughness:.95}),-12.5,.75,5.6);
extinguisher(-15.75,.4,0);exitSign(-14,2.55,6-WT/2-.012,Math.PI);
// Umkleide
for(let z=-13.6;z<-4.6;z+=.56){bx(.5,1.9,.53,MAT.locker,-21.6,.95,z);pl(.46,1.8,(Math.round(z*10))%2?MAT.locker:MAT.lockerR,-21.6+.252,.95,z,Math.PI/2)}
col(-21.88,-21.34,-13.9,-4.4,{y1:2});
for(let x=-20.6;x<-16.6;x+=.56){bx(.53,1.9,.5,MAT.locker,x,.95,-13.6);pl(.46,1.8,MAT.locker,x,.95,-13.6+.252,0)}
col(-21,-16.4,-13.88,-13.34,{y1:2});
bx(.42,.44,4,MAT.wood,-19,.22,-9,{col:true});
acts.push({x:-21.2,z:-9,r:1.8,label:()=>FW.G().gear?'Dienstkleidung anziehen':'Einsatzkleidung anlegen',run:()=>FW.toggleGear()});
// Sanitär
const wcM=MAT.white,partM=FW.M('#6f7b86',{roughness:.5});
[[-3.2,-2.0],[2.0,3.2]].forEach(zs=>zs.forEach(z=>{bx(.5,.14,.42,wcM,-21.6,.85,z);pl(.5,.7,MAT.glass,-21.87,1.6,z,Math.PI/2)}));col(-21.88,-21.3,-3.5,-1.7);col(-21.88,-21.3,1.7,3.5);
[[-.2,.6],[4.6,5.4]].forEach(([a,b])=>{bx(1.8,2,.05,partM,-21.1,1,a,{col:true});bx(1.8,2,.05,partM,-21.1,1,b,{col:true});bx(.42,.42,.6,wcM,-21.55,.21,(a+b)/2+.2)});
[-3.05,5.05].forEach(z=>bx(1.3,2,.03,MAT.glassI,-16.8,1,z,{cs:false}));
[-3.6,5.6].forEach(z=>{bx(1.1,.05,.95,MAT.wtile,-16.9,.06,z);cyl(.04,.3,MAT.metal,-16.4,2.05,z)});
// Feuerlöscher Sozialtrakt
extinguisher(-12.25,.4,-8.4);

/* ---------- Einrichtung OG ---------- */
const Y=EG;
// Schulungsraum
const slideTex=ctex(1024,576,(g,w,h)=>FW.drawSlide&&FW.drawSlide(g,w,h),false,true);
bx(3.2,1.9,.04,MAT.dark,-9,Y+1.85,-6+WT/2+.04,{cs:false});pl(3.0,1.7,new THREE.MeshBasicMaterial({map:slideTex,toneMapped:false}),-9,Y+1.85,-6+WT/2+.07,0);
FW.slideTex=slideTex;
bx(.4,.2,.4,MAT.dark,-9,Y+2.8,0,{cs:false});bx(.03,.2,.03,MAT.dark,-9,Y+2.9,0,{cs:false});
bx(.6,1.1,.45,MAT.woodL,-7.4,Y+.55,-5.1,{col:true});bx(.64,.04,.5,MAT.dark,-7.4,Y+1.12,-5.1);
for(let r=0;r<4;r++)[-10.2,-7.8].forEach(x=>{const z=-3.2+r*2.1;table(x,z,1.6,.6,Y,MAT.white);chair(x-.4,z+.65,Math.PI,Y);chair(x+.4,z+.65,Math.PI,Y)});
bx(.04,1.2,2.4,MAT.white,-12+WT/2+.03,Y+1.6,1.5,{cs:false});
acts.push({x:-7.4,z:-4.6,y:Y,r:1.6,label:()=>'Unterricht abhalten',run:()=>FW.openTraining()});
// Wachleitung
bx(1.8,.05,.9,MAT.wood,-9,Y+.74,-12.6,{col:true});legs(-9,Y,-12.6,1.8,.9,.72);monitor(-9.3,Y+.77,-12.85,0);chair(-9,-11.8,Math.PI,Y);chair(-8.6,-13.6+.0,0,Y);
bx(1.6,2.0,.4,MAT.woodL,-10.6,Y+1,-13.65,{col:true});for(let i=0;i<4;i++)bx(1.4,.3,.3,i%2?MAT.blueM:MAT.char,-10.6,Y+.35+i*.48,-13.62,{cs:false});
const planTex=ctex(512,320,(g,w,h)=>{g.fillStyle='#fbfbf8';g.fillRect(0,0,w,h);g.fillStyle='#1d2126';g.font='700 30px '+FB;g.fillText('Dienstplan Woche',20,42);g.font='18px '+FB;['Mo','Di','Mi','Do','Fr','Sa','So'].forEach((d,i)=>{g.fillStyle='#1d2126';g.fillText(d,24,86+i*32);g.fillStyle=['#2f5ea6','#c41a1a','#2e7d4f'][i%3];g.fillRect(80,72+i*32,120+((i*53)%200),16)})},false);
pl(2.0,1.25,new THREE.MeshStandardMaterial({map:planTex,roughness:.7}),-12+WT/2+.02,Y+1.6,-9.8,Math.PI/2);
acts.push({x:-9,z:-12,y:Y,r:1.6,label:()=>'Wachenbuch der Wachleitung öffnen',run:()=>FW.openBook('ov')});
acts.push({x:-11.4,z:-9.8,y:Y,r:1.4,label:()=>'Dienstplan ansehen',run:()=>FW.showRoster()});
// Ruheraum
[-12.6,-10.4,-8.2,-6].forEach(z=>bed(-20.9,z,Y,'x'));
for(let z=-13.6;z<-12.4;z+=.56){bx(.53,1.9,.5,MAT.locker,-16.6,Y+.95,z,{col:true})}
bx(.6,.6,.6,MAT.woodL,-17.6,Y+.3,-5.2,{col:true});
acts.push({x:-20,z:-9.3,y:Y,r:2.4,label:()=>'Ausruhen',run:()=>FW.openRest()});
// Kleiderkammer
for(let r=0;r<2;r++){const x=-20.8+r*2.6;shelfRack(x,1,.6,8,2.1,Y,4,MAT.metal,(yy,k)=>{for(let z=-2.8;z<4.8;z+=.55){if(k===0)bx(.4,.25,.4,MAT.dark,x,yy+.14,z,{cs:false});else if(k===1)cyl(.15,.14,MAT.helmet,x,yy+.08,z);else bx(.45,.22,.4,MAT.jacketB,x,yy+.12,z,{cs:false})}})}
acts.push({x:-18.9,z:1,y:Y,r:2.4,label:()=>'Bestand Kleiderkammer prüfen',run:()=>FW.openStock('psa')});
// OG-Flur
bx(.4,.45,1.4,MAT.woodL,-15.6,Y+.23,3,{col:true});extinguisher(-12.25,Y+.4,0);

/* ---------- Einrichtung Technik ---------- */
// Atemschutzwerkstatt
bx(2.6,.9,.75,MAT.char,-3,.45,-21.4,{col:true});bx(2.64,.05,.79,MAT.woodL,-3,.92,-21.4);
monitor(-2.2,.95,-21.6,0);bx(.4,.7,.06,MAT.dark,-3.6,1.35,-21.5);cyl(.085,.55,MAT.paY,-3.6,1.33,-21.38);bx(.22,.2,.18,MAT.dark,-3.6,1.72,-21.36);
bx(1.4,1.6,.9,FW.M('#2f5ea6',{roughness:.45,metalness:.3}),-5.2,.8,-15.0,{col:true});bx(.6,.4,.02,MAT.dark,-5.2,1.2,-14.54);
const compLed=bx(.06,.06,.02,M('#30ff70',{emissive:'#30ff70',emissiveIntensity:0}),-4.75,1.48,-14.54,{cs:false});compLed.userData.dyn=true;
bx(.6,1.0,.6,MAT.white,-.6,.5,-21.5,{col:true});bx(.7,2.0,.6,MAT.white,-.6,1.0,-15,{col:true});
// Flaschenregal: Füllstand sichtbar (gelb = gefüllt, grau = leer)
bx(.5,.05,3.2,MAT.metal,-5.55,1.2,-18.5,{cs:false});bx(.5,.05,3.2,MAT.metal,-5.55,.05,-18.5,{cs:false});col(-5.85,-5.25,-20.1,-16.9,{y1:1.3});
const bottleFull=MAT.paY,bottleEmpty=FW.M('#5f666d',{roughness:.5,metalness:.4});
const bottles=[];for(let i=0;i<20;i++){const r=i<10?0:1,k=i%10;const m=cyl(.085,.6,bottleFull,-5.65+r*.2,.35,-19.85+k*.3);m.userData.dyn=true;bottles.push(m)}
acts.push({x:-3,z:-20.6,r:1.7,label:()=>{const t=FW.G().tech;return t.pa.chk>0?'Pressluftatmer prüfen ('+t.pa.chk+' offen)':'Prüfstand: alle Pressluftatmer geprüft'},run:()=>FW.tech.checkPA()});
acts.push({x:-5.0,z:-15.8,r:1.6,label:()=>{const t=FW.G().tech;return t.comp.on?'Kompressor läuft ('+t.fl.empty+' Flaschen offen)':t.fl.empty>0?'Atemluftflaschen füllen ('+t.fl.empty+' leer)':'Kompressor: alle Flaschen gefüllt'},run:()=>FW.tech.fill()});
// Schlauchpflege
bx(.9,1.0,4.0,FW.M('#8b939b',{roughness:.4,metalness:.6}),.6,.5,-19.2,{col:true});bx(.95,.08,4.0,MAT.steel,.6,1.04,-19.2);bx(.9,1.2,.5,MAT.dark,.6,1.1,-21.45,{col:true});bx(.02,.2,.3,FW.M('#30ff70',{emissive:'#30ff70',emissiveIntensity:.8}),1.06,1.45,-21.45,{cs:false});for(let k=0;k<6;k++)cyl(.05,.85,MAT.steel,.6,1.12,-17.6-k*.6,world,0,Math.PI/2);
shelfRack(5.6,-17,.6,4,2.2,0,4,MAT.metal,(yy,k)=>{for(let z=-18.6;z<-15.4;z+=.48)cyl(.2,.1,MAT.hose,5.6,yy+.21,z,world,0,Math.PI/2)});
bx(1.2,.14,1.0,MAT.wood,1.6,.07,-15.9,{col:true});
const dirtyM=FW.M('#7a6a52',{roughness:.95});const dirty=[];for(let i=0;i<10;i++){const m=cyl(.22,.09,dirtyM,1.35+(i%2)*.5,.19+Math.floor(i/2)*.1,-15.9);m.userData.dyn=true;dirty.push(m)}
acts.push({x:1.5,z:-19.2,r:1.8,label:()=>{const t=FW.G().tech;return t.hose.dirty>0?'Schläuche waschen und prüfen ('+t.hose.dirty+' verschmutzt)':'Schlauchwaschanlage: keine verschmutzten Schläuche'},run:()=>FW.tech.wash()});
// Schlauchturm: hängende Schläuche
const wetM=FW.M('#e3ded2',{roughness:.6}),wet=[];
for(let i=0;i<12;i++){const x=1.85+(i%6)*.45,z=-23.5+(i<6?-.35:.35);const m=bx(.09,11.5,.012,wetM,x,TW-1-5.75,z,{cs:false});m.userData.dyn=true;wet.push(m)}
acts.push({x:3,z:-23.4,r:1.6,label:()=>{const t=FW.G().tech;return t.hose.wet>0?(FW.G().min>=t.hose.wetAt?'Trockene Schläuche abnehmen ('+t.hose.wet+')':'Schläuche trocknen noch'):'Schlauchturm: leer'},run:()=>FW.tech.takeDry()});
// Werkstatt
bx(2.8,.9,.8,MAT.char,9.2,.45,-21.4,{col:true});bx(2.84,.06,.84,MAT.woodL,9.2,.93,-21.4);bx(.2,.18,.25,MAT.blueM,8.1,1.05,-21.2);
const toolTex=ctex(512,256,(g,w,h)=>{g.fillStyle='#d9dde0';g.fillRect(0,0,w,h);g.fillStyle='#9aa3ad';for(let y=10;y<h;y+=16)for(let x=10;x<w;x+=16)g.fillRect(x,y,3,3);const tl=[[40,40,14,110],[80,30,10,130],[120,50,40,16],[180,40,12,120],[230,60,60,14],[320,40,16,100],[370,30,24,24],[420,50,14,120],[60,180,120,14],[220,170,80,40],[340,180,120,16]];tl.forEach(([x,y,ww,hh],i)=>{g.fillStyle=['#c41a1a','#2f5ea6','#222','#e8650f'][i%4];g.fillRect(x,y,ww,hh)})},false);
pl(2.6,1.3,new THREE.MeshStandardMaterial({map:toolTex,roughness:.7}),9.2,1.75,-22+WT/2+.02,0);
cyl(.06,1.6,MAT.steel,11.4,.8,-19.5);bx(.5,.1,.5,MAT.steel,11.4,.05,-19.5);bx(.35,.4,.45,MAT.greenM,11.4,1.45,-19.5);col(11.1,11.7,-19.8,-19.2,{y1:1.8});
bx(.8,1.8,.5,MAT.lockerR,6.5,.9,-15,{col:true});bx(.8,.55,.6,FW.M('#c21d1d'),7.6,.28,-15.1,{col:true});bx(.82,.04,.62,MAT.dark,7.6,.57,-15.1);
bx(.5,.22,.18,FW.M('#e8650f'),10,1.07,-21.3);bx(.45,.04,.06,MAT.steel,10.4,1.05,-21.3);
acts.push({x:9.2,z:-20.6,r:1.8,label:()=>{const n=FW.tech.dueCount();return n?'Gerätewartung ('+n+' fällig)':'Gerätewartung (nichts fällig)'},run:()=>FW.openMaint()});
// Lager
[[13.4,-18.9],[16.6,-18.9]].forEach(([x,z])=>shelfRack(x,z,.9,5,2.6,0,4,FW.M('#2f5ea6',{roughness:.5,metalness:.3}),(yy,k)=>{for(let zz=z-2.15;zz<z+2.2;zz+=.6){const c=[MAT.white,MAT.yel,FW.M('#7a6a52'),MAT.red][(k+Math.round(zz*3))&3];bx(.6,.32,.45,c,x,yy+.18,zz,{cs:false})}}));
bx(1.2,.14,1.0,MAT.wood,13.3,.07,-15.1,{col:true});for(let i=0;i<6;i++)bx(.5,.14,.32,FW.M('#d8d2c2'),13.05+(i%2)*.5,.21+Math.floor(i/2)*.14,-15.1,{cs:false});
acts.push({x:15,z:-17.6,r:2.2,label:()=>'Lagerbestand prüfen',run:()=>FW.openStock('lager')});
extinguisher(-.3,.4,-14.4);extinguisher(17.7,.4,-14.4);

/* ---------- Dynamische Anzeigen ---------- */
FW.stationVis=function(){const t=FW.G().tech;
  bottles.forEach((b,i)=>b.material=i<t.fl.full?bottleFull:bottleEmpty);
  dirty.forEach((m,i)=>m.visible=i<t.hose.dirty);
  wet.forEach((m,i)=>m.visible=i<Math.min(12,t.hose.wet));
  compLed.material.emissiveIntensity=t.comp.on?2:0;
};
})();
