// Feuerwehr-Simulator – Fahrzeuge
// Typenkatalog (Daten nach DIN-Normen) und detaillierte prozedurale 3D-Modelle:
// Fahrerhaus mit Innenraum und öffnenden Türen, Aufbau mit Rollläden und beladenen
// Geräteräumen, Pumpenstand, Dachbeladung, Sondersignal, Konturmarkierung.
// Lokale Achsen: +z = Fahrzeugfront, +x = Fahrerseite (links), y = oben.
'use strict';
(function(){
const FW=window.FW,{lin,M,MP,MT,ctex,txt,FC,FB,T,regMat,mergeInto}=FW;

/* ---------- Typenkatalog ---------- */
const TYPES={
  hlf20:{name:'HLF 20',full:'Hilfeleistungslöschgruppenfahrzeug 20',norm:'DIN 14530-27',kind:'truck',cab:'gruppe',L:8.4,W:2.5,wb:4.2,fo:1.35,bodyH:3.12,awd:false,
    crew:'1/8 (Gruppe)',water:'2.000 l',pump:'FPN 10-2000 (Heckpumpe)',mass:'16 t',power:'290 PS',drive:'4x2',price:520000,upkeep:85,callNo:'40/1',
    roof:['schieb','steck','mast','saug'],fill:{l:['gen','pa','hose','arm'],r:['thl','thl2','hose','misc']},
    load:['Hydraulischer Rettungssatz (Spreizer, Schneidgerät, Rettungszylinder)','4 Pressluftatmer in der Mannschaftskabine','Stromerzeuger 13 kVA mit pneumatischem Lichtmast','Dreiteilige Schiebleiter und vierteilige Steckleiter','Schnellangriffseinrichtung mit formstabilem Schlauch','Wärmebildkamera, Motorkettensäge, Tauchpumpe'],
    desc:'Das Standardfahrzeug für Brandbekämpfung und technische Hilfe. Rückgrat der meisten Stadtfeuerwehren.'},
  lf10:{name:'LF 10',full:'Löschgruppenfahrzeug 10',norm:'DIN 14530-5',kind:'truck',cab:'gruppe',L:7.5,W:2.45,wb:3.8,fo:1.3,bodyH:3.0,awd:false,
    crew:'1/8 (Gruppe)',water:'1.200 l',pump:'FPN 10-1000 (Heckpumpe)',mass:'13,5 t',power:'252 PS',drive:'4x2',price:340000,upkeep:60,callNo:'42/1',
    roof:['steck','saug','box'],fill:{l:['pa','hose','arm'],r:['gen','hose','misc']},
    load:['4 Pressluftatmer','Vierteilige Steckleiter','Tauchpumpe und Wassersauger','Wärmebildkamera','Stromerzeuger mit Flutlichtstrahlern'],
    desc:'Kompaktes Löschfahrzeug für kleinere Gemeinden und als zweites Fahrzeug im Löschzug.'},
  lf20:{name:'LF 20',full:'Löschgruppenfahrzeug 20',norm:'DIN 14530-11',kind:'truck',cab:'gruppe',L:8.2,W:2.5,wb:4.2,fo:1.35,bodyH:3.12,awd:false,
    crew:'1/8 (Gruppe)',water:'2.000 l',pump:'FPN 10-2000 (Heckpumpe)',mass:'15 t',power:'290 PS',drive:'4x2',price:450000,upkeep:78,callNo:'41/1',
    roof:['schieb','steck','saug','box'],fill:{l:['gen','pa','hose','arm'],r:['water','hose','hose','misc']},
    load:['Dreiteilige Schiebleiter, vierteilige Steckleiter','4 Pressluftatmer','Stromerzeuger mit Flutlichtstrahlern','Schaummittel 120 l mit Zumischer','Erweiterte Schlauchbeladung'],
    desc:'Großes Löschfahrzeug mit umfangreicher Schlauch- und Löschbeladung, ohne hydraulischen Rettungssatz.'},
  mlf:{name:'MLF',full:'Mittleres Löschfahrzeug',norm:'DIN 14530-25',kind:'truck',cab:'staffel',L:7.2,W:2.4,wb:3.8,fo:1.25,bodyH:2.95,awd:false,
    crew:'1/5 (Staffel)',water:'1.000 l',pump:'FPN 10-1000 (Heckpumpe)',mass:'10 t',power:'220 PS',drive:'4x2',price:265000,upkeep:48,callNo:'44/1',
    roof:['steck','saug'],fill:{l:['pa','hose','arm'],r:['gen','hose','misc']},
    load:['2 Pressluftatmer in der Mannschaftskabine','Vierteilige Steckleiter','Feuerlöschkreiselpumpe FPN 10-1000 im Heck','Stromerzeuger mit Flutlicht','Schnellangriff 30 m'],
    desc:'Löschfahrzeug mit Staffelbesatzung für Ortsteile und kleinere Gemeinden, zwischen TSF-W und LF 10.'},
  tlf3000:{name:'TLF 3000',full:'Tanklöschfahrzeug 3000',norm:'DIN 14530-22',kind:'truck',cab:'staffel',L:7.6,W:2.5,wb:3.9,fo:1.35,bodyH:3.15,awd:true,
    crew:'1/2 (Trupp), Kabine 1/5',water:'3.000 l',pump:'FPN 10-2000 (Heckpumpe)',mass:'14,5 t',power:'290 PS',drive:'4x4',price:430000,upkeep:72,callNo:'21/1',
    roof:['monitor','saug'],fill:{l:['hose','arm'],r:['pa','misc']},
    load:['Dachwasserwerfer 2.400 l/min','Schaummittel 300 l','2 Pressluftatmer','Schnellangriff 60 m','Wassertank 3.000 l'],
    desc:'Allradgetriebenes Tanklöschfahrzeug mit großem Wassertank, ideal für Wald- und Vegetationsbrände.'},
  dlk23:{name:'DLK 23',full:'Drehleiter mit Korb 23-12',norm:'DIN EN 14043',kind:'dlk',cab:'trupp',L:10.0,W:2.5,wb:4.7,fo:1.6,bodyH:2.15,awd:false,
    crew:'1/2 (Trupp)',water:'–',pump:'–',mass:'16 t',power:'320 PS',drive:'4x2',price:880000,upkeep:120,callNo:'30/1',
    roof:[],fill:{l:['misc','med'],r:['gen','misc']},
    load:['Rettungshöhe 23 m bei 12 m Ausladung','Rettungskorb 3 Personen / 270 kg','Krankentragenlagerung','Wenderohr am Korb','Stromerzeuger und Flutlicht am Korb'],
    desc:'Hubrettungsfahrzeug zur Menschenrettung aus Obergeschossen und für den Löschangriff von oben.'},
  elw1:{name:'ELW 1',full:'Einsatzleitwagen 1',norm:'DIN 14507-2',kind:'van',vroof:'high',L:5.95,W:2.02,wb:3.66,fo:.95,H:2.82,
    crew:'1/2',water:'–',pump:'–',mass:'3,5 t',power:'163 PS',drive:'4x2',price:180000,upkeep:35,callNo:'12/1',
    load:['Zwei Funkarbeitsplätze mit Digitalfunk','Lagekarten und Führungsmittel','Laptop mit Einsatzleitsoftware','Absperrmaterial','Erste-Hilfe-Ausstattung'],
    desc:'Führungsfahrzeug der Einsatzleitung mit Funk- und Kommunikationstechnik.'},
  rw:{name:'RW',full:'Rüstwagen',norm:'DIN 14555-3',kind:'truck',cab:'staffel',L:8.6,W:2.55,wb:4.5,fo:1.4,bodyH:3.25,awd:true,
    crew:'1/2 (Trupp), Kabine 1/5',water:'–',pump:'–',mass:'18 t',power:'360 PS',drive:'4x4',price:610000,upkeep:95,callNo:'61/1',
    roof:['mast','box','box2'],winch:true,fill:{l:['gen','thl','misc','misc'],r:['thl2','water','med','misc']},
    load:['Frontseilwinde 50 kN','Schwerer hydraulischer Rettungssatz','Hebekissen-Satz','Stromerzeuger 22 kVA mit Lichtmast','Mehrzweckzug, Plasmaschneider, Ölbindemittel'],
    desc:'Spezialfahrzeug für schwere technische Hilfeleistung, etwa bei Lkw-Unfällen.'},
  mtf:{name:'MTF',full:'Mannschaftstransportfahrzeug',norm:'DIN 14507-5',kind:'van',vroof:'mid',L:5.99,W:2.04,wb:3.64,fo:.92,H:2.6,
    crew:'1/8',water:'–',pump:'–',mass:'3,5 t',power:'140 PS',drive:'4x2',price:85000,upkeep:30,callNo:'14/1',
    load:['9 Sitzplätze','Verkehrsabsicherung (Leitkegel, Warnleuchten)','Erste-Hilfe-Rucksack','Handfunkgeräte'],
    desc:'Transportiert Einsatzkräfte und dient als Führungsfahrzeug für kleinere Lagen.'},
  gwl:{name:'GW-L',full:'Gerätewagen Logistik 2',norm:'DIN SPEC 14555-21',kind:'truck',cab:'staffel',L:8.4,W:2.55,wb:4.5,fo:1.4,bodyH:3.3,awd:false,
    crew:'1/2 (Trupp), Kabine 1/5',water:'–',pump:'–',mass:'15 t',power:'290 PS',drive:'4x2',price:300000,upkeep:55,callNo:'56/1',
    roof:[],box:true,lift:true,fill:{l:['cont','cont'],r:['cont','cont']},
    load:['Ladebordwand 1.500 kg','Sechs Rollcontainer (Schlauch, Wasser, Ölschaden, Sandsäcke, Verpflegung, Atemschutz)','Schlauchmaterial 1.000 m B-Schlauch','Verkehrsabsicherung'],
    desc:'Transportiert Material in Rollcontainern zum Einsatzort, etwa Schläuche, Sandsäcke oder Verpflegung.'},
  gwa:{name:'GW-A',full:'Gerätewagen Atemschutz',norm:'nach Länderrichtlinie',kind:'truck',cab:'trupp',L:7.4,W:2.5,wb:3.9,fo:1.35,bodyH:3.1,awd:false,
    crew:'1/2 (Trupp)',water:'–',pump:'–',mass:'12 t',power:'252 PS',drive:'4x2',price:280000,upkeep:50,callNo:'59/1',
    roof:['box'],fill:{l:['cyl','pa','cyl'],r:['cyl','pa','misc']},
    load:['20 Pressluftatmer','60 Reserve-Atemluftflaschen','Atemschutzüberwachung','Chemikalienschutzanzüge','Mobile Atemluftflaschen-Füllanlage'],
    desc:'Versorgt größere Einsatzstellen mit Atemschutzgeräten und Reserveflaschen.'},
};
const ORDER=['hlf20','lf10','lf20','mlf','tlf3000','dlk23','elw1','rw','mtf','gwl','gwa'];

/* ---------- Texturen ---------- */
const VT={
  grille:ctex(256,128,(g,w,h)=>{g.fillStyle='#0c0d0f';g.fillRect(0,0,w,h);g.strokeStyle='#2b2f33';g.lineWidth=2;const r=7;for(let y=0;y<h+r;y+=r*1.5)for(let x=0;x<w+r;x+=r*1.74){const ox=((y/(r*1.5))%2)*r*.87;g.beginPath();for(let k=0;k<6;k++){const a=Math.PI/3*k+Math.PI/6;g.lineTo(x+ox+Math.cos(a)*r*.9,y+Math.sin(a)*r*.9)}g.closePath();g.stroke()}}),
  shut:ctex(64,256,(g,w,h)=>{for(let y=0;y<h;y+=8){const gr=g.createLinearGradient(0,y,0,y+8);gr.addColorStop(0,'#f2f4f6');gr.addColorStop(.55,'#c2c7cc');gr.addColorStop(.85,'#8a9198');gr.addColorStop(1,'#5b6168');g.fillStyle=gr;g.fillRect(0,y,w,8)}}),
  rear:ctex(256,64,(g,w,h)=>{g.fillStyle='#f6d21a';g.fillRect(0,0,w,h);g.fillStyle='#d4161b';for(let x=-80;x<w+80;x+=48){g.beginPath();g.moveTo(x,h);g.lineTo(x+24,h);g.lineTo(x+24+h,0);g.lineTo(x+h,0);g.fill()}}),
  rearV:ctex(64,256,(g,w,h)=>{g.fillStyle='#f6d21a';g.fillRect(0,0,w,h);g.fillStyle='#d4161b';for(let y=-80;y<h+80;y+=48){g.beginPath();g.moveTo(0,y);g.lineTo(0,y+24);g.lineTo(w,y+24+w);g.lineTo(w,y+w);g.fill()}}),
  cluster:ctex(512,200,(g,w,h)=>{g.fillStyle='#08090b';g.fillRect(0,0,w,h);const dial=(cx,lab,max,step)=>{g.strokeStyle='#cfd6dd';g.lineWidth=3;g.beginPath();g.arc(cx,100,78,Math.PI*.75,Math.PI*2.25);g.stroke();g.fillStyle='#fff';g.font='600 14px '+FB;g.textAlign='center';for(let k=0;k<=max;k+=step){const a=Math.PI*.75+Math.PI*1.5*k/max;g.fillRect(cx+Math.cos(a)*70-1,100+Math.sin(a)*70-1,3,3);g.fillText(k,cx+Math.cos(a)*56,104+Math.sin(a)*56)}g.fillStyle='#9aa3ad';g.fillText(lab,cx,150);g.strokeStyle='#ff5a2a';g.lineWidth=4;g.beginPath();g.moveTo(cx,100);g.lineTo(cx+Math.cos(Math.PI*.78)*60,100+Math.sin(Math.PI*.78)*60);g.stroke()};dial(96,'km/h',120,20);dial(416,'U/min x100',30,5);g.fillStyle='#132233';g.fillRect(196,36,120,128);g.fillStyle='#7fd0ff';g.font='700 22px '+FC;g.textAlign='center';g.fillText('BEREIT',256,72);g.font='600 16px '+FB;g.fillStyle='#cfe8ff';g.fillText('Tank 100 %',256,104);g.fillText('AdBlue 92 %',256,128);g.fillText('Luft 8,5 bar',256,152)},false),
  pump:ctex(512,320,(g,w,h)=>{g.fillStyle='#3a3f45';g.fillRect(0,0,w,h);g.fillStyle='#20242a';g.fillRect(20,20,w-40,110);[[90,'Eingang'],[210,'Ausgang'],[330,'Tank']].forEach(([x,l])=>{g.fillStyle='#f4f4f2';g.beginPath();g.arc(x,75,44,0,Math.PI*2);g.fill();g.strokeStyle='#c41a1a';g.lineWidth=3;g.beginPath();g.arc(x,75,36,Math.PI*.8,Math.PI*1.4);g.stroke();g.fillStyle='#111';g.font='600 14px '+FB;g.textAlign='center';g.fillText(l,x,108)});g.fillStyle='#0a3a1c';g.fillRect(392,40,96,70);g.fillStyle='#64ff9a';g.font='700 26px '+FC;g.fillText('10,0',440,84);g.fillStyle='#d9dde0';g.font='600 18px '+FB;g.textAlign='left';g.fillText('Feuerlöschkreiselpumpe FPN 10-2000',24,170);['Pumpe EIN','Drehzahl +','Drehzahl −','Tank → Pumpe','Schaum','Entleeren'].forEach((l,i)=>{const x=24+(i%3)*160,y=196+Math.floor(i/3)*58;g.fillStyle=i===0?'#2e9e4f':'#5b6168';g.fillRect(x,y,148,44);g.fillStyle='#fff';g.font='600 16px '+FB;g.textAlign='center';g.fillText(l,x+74,y+28)})},false),
  dlkPanel:ctex(256,160,(g,w,h)=>{g.fillStyle='#2a2e33';g.fillRect(0,0,w,h);g.fillStyle='#0b1a2c';g.fillRect(14,14,140,90);g.strokeStyle='#7fd0ff';g.lineWidth=2;g.beginPath();g.moveTo(30,92);g.lineTo(130,30);g.stroke();g.fillStyle='#7fd0ff';g.font='600 13px '+FB;g.fillText('Höhe 0,0 m',30,40);g.fillStyle='#c41a1a';g.beginPath();g.arc(200,60,24,0,7);g.fill();g.fillStyle='#bbb';g.beginPath();g.arc(70,134,14,0,7);g.arc(130,134,14,0,7);g.fill()},false),
};
// Wappen (fiktiv): Linde über blauem Wellenbalken, darunter Schriftzug
function crestDraw(g,x,y,s){g.save();g.translate(x,y);g.scale(s,s);g.beginPath();g.moveTo(0,0);g.lineTo(100,0);g.lineTo(100,62);g.quadraticCurveTo(100,112,50,128);g.quadraticCurveTo(0,112,0,62);g.closePath();g.fillStyle='#f4f4f2';g.fill();g.save();g.clip();g.fillStyle='#1f57a8';g.fillRect(0,78,100,60);g.strokeStyle='#f4f4f2';g.lineWidth=6;for(let k=0;k<2;k++){g.beginPath();for(let i=0;i<=100;i+=5)g.lineTo(i,92+k*18+Math.sin(i/9)*4);g.stroke()}g.fillStyle='#2f7a3a';g.beginPath();g.ellipse(50,34,26,24,0,0,7);g.fill();g.fillStyle='#6b4a2a';g.fillRect(46,48,8,24);g.restore();g.strokeStyle='#111';g.lineWidth=4;g.beginPath();g.moveTo(0,0);g.lineTo(100,0);g.lineTo(100,62);g.quadraticCurveTo(100,112,50,128);g.quadraticCurveTo(0,112,0,62);g.closePath();g.stroke();g.restore()}
const town=()=>(FW.G?FW.G().name:'Lindenbach');
VT.crest=ctex(512,224,(g,w,h)=>{crestDraw(g,14,24,1.35);g.fillStyle='#fff';g.textAlign='left';g.textBaseline='middle';g.font='700 64px '+FC;g.fillText('FEUERWEHR',172,80);let fs=52;const n=town().toUpperCase();g.font='600 '+fs+'px '+FC;while(fs>20&&g.measureText(n).width>w-180){fs-=2;g.font='600 '+fs+'px '+FC}g.fillText(n,172,150)},false,true);
VT.crestOnly=ctex(128,160,(g)=>crestDraw(g,10,10,1.08),false,true);
// Türwappen mit Ortsname (Ortsteilwehren), je Name einmal erzeugt
const crestM={};
function crestFor(ort){if(!ort)return VM.crest;if(!crestM[ort]){const t=ctex(512,224,(g,w,h)=>{crestDraw(g,14,24,1.35);g.fillStyle='#fff';g.textAlign='left';g.textBaseline='middle';g.font='700 64px '+FC;g.fillText('FEUERWEHR',172,80);let fs=52;const n=ort.toUpperCase();g.font='600 '+fs+'px '+FC;while(fs>20&&g.measureText(n).width>w-180){fs-=2;g.font='600 '+fs+'px '+FC}g.fillText(n,172,150)},false,true);crestM[ort]=regMat(new THREE.MeshStandardMaterial({map:t,transparent:true,roughness:.35}))}return crestM[ort]}
const fwTex=txt('FEUERWEHR',512,96,84,'#ffffff');

/* ---------- Materialien ---------- */
const DS=THREE.DoubleSide;
const VM={
  red:FW.MAT.red,
  white:MP('#f1f1ec',{roughness:.3}),rim:M('#ecebe4',{roughness:.35,metalness:.25}),hub:M('#9ba1a7',{roughness:.3,metalness:.85}),
  tire:M('#121212',{roughness:.93}),black:M('#17191b',{roughness:.55}),blackDS:M('#101112',{roughness:.7,side:DS}),rubber:M('#0d0e0f',{roughness:.9}),
  chrome:M('#d9dcdf',{roughness:.1,metalness:1}),alu:M('#b7bcc1',{roughness:.3,metalness:.85}),aluD:M('#8a9096',{roughness:.4,metalness:.8}),
  shut:MT(VT.shut,{roughness:.28,metalness:.8}),grille:MT(VT.grille,{roughness:.5,metalness:.3}),checker:MT(T.checker,{roughness:.35,metalness:.8}),
  glass:regMat(new THREE.MeshPhysicalMaterial({color:lin('#22303a'),roughness:.04,metalness:.1,transparent:true,opacity:.38,depthWrite:false,clearcoat:1,side:DS})),
  glassDark:regMat(new THREE.MeshPhysicalMaterial({color:lin('#0d1318'),roughness:.05,metalness:.2,transparent:true,opacity:.86,clearcoat:1})),
  inGrey:M('#5b6168',{roughness:.8}),inDark:M('#2b2f34',{roughness:.75}),seat:M('#2c3642',{roughness:.95}),dash:M('#1f2225',{roughness:.65}),
  orange:M('#e8650f',{roughness:.45}),paY:M('#e3bd16',{roughness:.4,metalness:.2}),yellow:M('#f0c419',{roughness:.45}),cone:M('#f26b1d',{roughness:.6}),
  amber:M('#b86400',{emissive:'#ff9a1a',emissiveIntensity:.25,roughness:.3}),tail:M('#5a0000',{emissive:'#ff1a0a',emissiveIntensity:.35,roughness:.3}),rev:M('#e8e8e8',{roughness:.2}),
  refl:M('#f6f6f2',{roughness:.25,metalness:.1}),rearW:MT(VT.rear,{roughness:.4}),rearV:MT(VT.rearV,{roughness:.4}),
  compIn:M('#7a8188',{roughness:.5,metalness:.55}),genR:M('#c21d1d',{roughness:.5}),hoseW:M('#ebe7dc',{roughness:.75}),grey:M('#6e757c',{roughness:.6}),greenB:M('#2c6e3f',{roughness:.6}),
  pump:MT(VT.pump,{roughness:.6}),dlkP:MT(VT.dlkPanel,{roughness:.6}),
  cluster:MT(VT.cluster,{emissive:'#ffffff',emissiveMap:VT.cluster,emissiveIntensity:.55}),
  screen:M('#0e2033',{emissive:'#2a6fb0',emissiveIntensity:.55,roughness:.2}),
  fw:regMat(new THREE.MeshStandardMaterial({map:fwTex,transparent:true,roughness:.35})),
  piano:MP('#08090b',{roughness:.12,metalness:.2}),
  lens:regMat(new THREE.MeshPhysicalMaterial({color:lin('#e4ecf2'),roughness:.02,transparent:true,opacity:.2,depthWrite:false,clearcoat:1})),
  tint:regMat(new THREE.MeshStandardMaterial({color:lin('#0a1622'),roughness:.1,transparent:true,opacity:.5,depthWrite:false})),
  crest:regMat(new THREE.MeshStandardMaterial({map:VT.crest,transparent:true,roughness:.35})),
};

/* ---------- Bauhilfen ---------- */
const UB=new THREE.BoxGeometry(1,1,1),UC=new THREE.CylinderGeometry(1,1,1,18),UC8=new THREE.CylinderGeometry(1,1,1,8),US=new THREE.SphereGeometry(1,14,10);
function mk(geo,m,p,x,y,z,sx,sy,sz){const me=new THREE.Mesh(geo,m);me.position.set(x,y,z);me.scale.set(sx,sy,sz);me.castShadow=true;me.receiveShadow=true;p.add(me);return me}
const B=(p,m,w,h,d,x,y,z)=>mk(UB,m,p,x,y,z,w,h,d);
// Quader mit gerundeten Kanten (Geometrie je Maß zwischengespeichert)
const RBG={};function RB(p,m,w,h,d,x,y,z,r){const k=w+','+h+','+d+','+r;return mk(RBG[k]||(RBG[k]=new THREE.RoundedBoxGeometry(w,h,d,2,r)),m,p,x,y,z,1,1,1)}
// Zylinder entlang Achse a
function C(p,m,r,len,x,y,z,a='y',lo){const me=mk(lo?UC8:UC,m,p,x,y,z,r,len,r);if(a==='x')me.rotation.z=Math.PI/2;else if(a==='z')me.rotation.x=Math.PI/2;return me}
// Fläche mit Blickrichtung ry (0: +z, PI/2: +x, -PI/2: -x, PI: -z)
function D(p,m,w,h,x,y,z,ry=0){const me=new THREE.Mesh(new THREE.PlaneGeometry(w,h),m);me.position.set(x,y,z);me.rotation.y=ry;me.receiveShadow=true;p.add(me);return me}
const ryS=sx=>sx>0?Math.PI/2:-Math.PI/2;
// Gestrichelte Konturmarkierung entlang z
function dashZ(p,x,y,z0,z1,sx,len=.32,gap=.1,h=.05){const a=Math.min(z0,z1),b=Math.max(z0,z1);for(let z=b-.02;z-len>=a;z-=len+gap)B(p,VM.refl,.012,h,len,x+sx*.006,y,z-len/2)}
function dashY(p,x,y0,y1,z,sx,len=.22,gap=.08,w=.05){for(let y=y1-.02;y-len>=y0;y-=len+gap)B(p,VM.refl,.012,len,w,x+sx*.006,y-len/2,z)}
// Prisma aus Grundriss (x,z) mit gerundeten Kanten
function prismY(pts,y0,y1,bev=.03){const sh=new THREE.Shape();pts.forEach(([x,z],i)=>i?sh.lineTo(x,-z):sh.moveTo(x,-z));const ge=new THREE.ExtrudeGeometry(sh,{depth:y1-y0-2*bev,bevelEnabled:bev>0,bevelThickness:bev,bevelSize:bev,bevelSegments:2,curveSegments:6});ge.rotateX(-Math.PI/2);ge.translate(0,y0+bev,0);return ge}
function rrect(x0,x1,z0,z1,rf,rr){const p=[],arc=(cx,cz,r,a0)=>{for(let k=0;k<=5;k++){const a=a0+k/5*Math.PI/2;p.push([cx+Math.cos(a)*r,cz+Math.sin(a)*r])}};arc(x1-rf,z1-rf,rf,0);arc(x0+rf,z1-rf,rf,Math.PI/2);arc(x0+rr,z0+rr,rr,Math.PI);arc(x1-rr,z0+rr,rr,Math.PI*1.5);return p}
// Reifen und Felgen (Drehkörper)
const tireG=(()=>{const P=[[.56,-.27],[.8,-.29],[.93,-.27],[.99,-.2],[1,-.12],[1,.12],[.99,.2],[.93,.27],[.8,.29],[.56,.27]].map(([r,y])=>new THREE.Vector2(r,y));const ge=new THREE.LatheGeometry(P,30);ge.rotateZ(-Math.PI/2);return ge})();
const rimG=(()=>{const P=[[0,.2],[.15,.2],[.19,.16],[.43,.13],[.5,.18],[.555,.25],[.56,.3]].map(([r,y])=>new THREE.Vector2(r,y));const ge=new THREE.LatheGeometry(P,24);ge.rotateZ(-Math.PI/2);return ge})();
function wheel(p,x,z,r,sx,o={}){const w=o.w||1;const t=mk(tireG,VM.tire,p,x,r,z,r*w,r,r);if(sx<0)t.rotation.y=Math.PI;
  if(o.inner)return;const rm=mk(rimG,o.rimM||VM.rim,p,x,r,z,r,r,r);if(sx<0)rm.rotation.y=Math.PI;
  C(p,VM.hub,r*.17,.05,x+sx*r*.2,r,z,'x');
  // Radbolzen als eigene Gruppe: dreht sich beim Fahren (Reifen und Felge sind rotationssymmetrisch)
  const bg=new THREE.Group();bg.position.set(x+sx*r*.21,r,z);bg.userData.dyn=true;bg.userData.r=r;p.add(bg);
  for(let k=0;k<10;k++){const a=k/10*Math.PI*2;C(bg,VM.hub,.017,.05,0,Math.cos(a)*r*.14,Math.sin(a)*r*.14,'x',1)}
  mergeInto(bg);(p.userData.wh||(p.userData.wh=[])).push(bg)}
// Halbschale über dem Rad (Kotflügel)
function fender(p,x,z,y,r,w,m=VM.blackDS){const ge=new THREE.CylinderGeometry(r,r,w,18,1,true,0,Math.PI);const me=new THREE.Mesh(ge,m);me.rotation.z=Math.PI/2;me.position.set(x,y,z);me.castShadow=true;p.add(me);return me}

/* ---------- Geräteraum-Beladung ---------- */
// b: {sx, xo (Außenkante), xi (Rückwand), y0, y1, z0 (vorn), z1 (hinten)}
function fillComp(p,kind,b){
  const sx=b.sx,d=Math.abs(b.xo-b.xi),xm=(b.xo+b.xi)/2,w=b.z0-b.z1,zm=(b.z0+b.z1)/2,h=b.y1-b.y0;
  const shelf=y=>B(p,VM.alu,d-.04,.025,w-.04,xm,y,zm);
  const at=(fx)=>b.xi+sx*d*fx;
  if(kind==='gen'){B(p,VM.genR,d*.7,.55,Math.min(.9,w*.7),at(.5),b.y0+.3,zm);B(p,VM.black,d*.72,.04,Math.min(.92,w*.72),at(.5),b.y0+.58,zm);B(p,VM.grey,.02,.25,.35,at(.86),b.y0+.32,zm);shelf(b.y0+.82);[-1,1].forEach(k=>{C(p,VM.genR,.17,.12,at(.45),b.y0+1.0,zm+k*w*.25,'x');C(p,VM.black,.06,.14,at(.45),b.y0+1.0,zm+k*w*.25,'x')});if(h>1.6){shelf(b.y0+1.3);B(p,VM.yellow,d*.5,.25,.3,at(.5),b.y0+1.45,zm-w*.2);B(p,VM.yellow,d*.5,.25,.3,at(.5),b.y0+1.45,zm+w*.2)}}
  else if(kind==='thl'||kind==='thl2'){B(p,VM.grey,d*.6,.35,Math.min(.8,w*.6),at(.45),b.y0+.2,zm);B(p,VM.orange,d*.62,.05,Math.min(.82,w*.62),at(.45),b.y0+.4,zm);
    const tool=(y,z,big)=>{B(p,VM.yellow,.16,.18,big?.55:.45,at(.55),y,z);B(p,VM.black,.1,.1,big?.4:.3,at(.55),y,z+(big?.45:.36));C(p,VM.black,.035,.5,at(.55),y,z-(big?.4:.35),'z')};
    tool(b.y0+.75,zm-w*.18,kind==='thl');tool(b.y0+1.1,zm+w*.15,kind!=='thl');C(p,VM.yellow,.07,Math.min(.9,w*.7),at(.5),b.y0+1.45,zm,'z');if(h>1.7)B(p,VM.orange,d*.5,.2,w*.5,at(.5),b.y0+1.7,zm)}
  else if(kind==='hose'){const n=Math.max(1,Math.floor(w/.5));for(let i=0;i<n;i++){const z=b.z0-.05-(i+.5)*(w-.1)/n;for(let k=0;k<2;k++){const yb=b.y0+.06+k*.62;if(yb+.55>b.y1)break;B(p,VM.grey,d*.8,.04,(w-.1)/n-.04,at(.5),yb,z);for(let r=0;r<2;r++)C(p,VM.hoseW,.2,.09,at(.32+r*.36),yb+.24,z,'z')}}}
  else if(kind==='arm'){shelf(b.y0+.6);C(p,VM.alu,.05,.9,at(.5),b.y0+.5,zm-w*.3,'y');B(p,VM.alu,.18,.12,.3,at(.5),b.y0+.7,zm+w*.1);C(p,VM.alu,.045,.25,at(.5),b.y0+.7,zm+w*.1,'x');[0,1,2].forEach(k=>{C(p,VM.alu,.03,.45,at(.4),b.y0+.92+k*.16,zm+w*.2,'z');C(p,VM.black,.032,.1,at(.4),b.y0+.92+k*.16,zm+w*.2+.25,'z')});if(h>1.5){shelf(b.y0+1.3);B(p,VM.genR,d*.6,.22,w*.4,at(.5),b.y0+1.42,zm)}}
  else if(kind==='pa'){for(let i=0;i<Math.max(1,Math.floor(w/.42));i++){const z=b.z0-.25-i*.42;if(z<b.z1+.15)break;B(p,VM.black,.05,.6,.32,at(.25),b.y0+.85,z);C(p,VM.paY,.085,.58,at(.45),b.y0+.85,z,'y');B(p,VM.black,.1,.12,.14,at(.55),b.y0+1.22,z)}shelf(b.y0+.42);B(p,VM.grey,d*.6,.3,w*.6,at(.5),b.y0+.2,zm)}
  else if(kind==='water'){C(p,VM.grey,.15,.5,at(.5),b.y0+.25,zm-w*.25,'y');C(p,VM.black,.17,.04,at(.5),b.y0+.5,zm-w*.25,'y');B(p,VM.greenB,d*.5,.5,.4,at(.5),b.y0+.25,zm+w*.2);shelf(b.y0+.8);for(let k=0;k<3;k++)C(p,VM.black,.13,.25,at(.5),b.y0+.95,zm-w*.3+k*.32,'y')}
  else if(kind==='misc'){for(let k=0;k<3;k++){const z=b.z1+.25+k*.28;if(z>b.z0-.15)break;mk(new THREE.ConeGeometry(.15,.5,12),VM.cone,p,at(.5),b.y0+.25,z,1,1,1)}B(p,VM.genR,d*.5,.25,.4,at(.5),b.y0+.13,b.z0-.35);shelf(b.y0+.7);B(p,VM.orange,d*.4,.2,.45,at(.5),b.y0+.82,zm);B(p,VM.yellow,.15,.15,.15,at(.5),b.y0+.8,zm+.4);if(h>1.4){shelf(b.y0+1.25);B(p,VM.black,d*.6,.2,w*.5,at(.5),b.y0+1.36,zm)}}
  else if(kind==='med'){B(p,VM.genR,d*.55,.4,.5,at(.5),b.y0+.22,zm-w*.2);B(p,VM.greenB,d*.45,.3,.3,at(.5),b.y0+.17,zm+w*.25);B(p,VM.orange,.06,1.2,.45,at(.25),b.y0+.8,zm)}
  else if(kind==='cyl'){for(let r=0;r<2;r++)for(let i=0;i<Math.floor((w-.1)/.2);i++){const y=b.y0+.04+r*.75;if(y+.65>b.y1)break;C(p,VM.paY,.08,.62,at(.3+(i%2)*.35),y+.31,b.z0-.12-i*.2,'y')}}
  else if(kind==='cont'){const n=Math.max(1,Math.floor(w/.9));for(let i=0;i<n;i++){const z=b.z0-.05-(i+.5)*(w-.1)/n,ww=(w-.1)/n-.08;B(p,VM.aluD,d*.85,h*.85,ww,at(.5),b.y0+h*.43,z);B(p,[VM.hoseW,VM.yellow,VM.genR,VM.greenB][i%4],d*.7,h*.5,ww*.8,at(.5),b.y0+h*.4,z)}}
}

/* ---------- Fahrerhaus Lkw ---------- */
function seat(p,x,y,z,f,pa){B(p,VM.inDark,.36,.3,.36,x,y+.15,z);B(p,VM.seat,.48,.12,.48,x,y+.38,z);B(p,VM.seat,.48,.62,.12,x,y+.74,z-f*.22);B(p,VM.seat,.28,.18,.1,x,y+1.14,z-f*.24);if(pa){C(p,VM.paY,.085,.52,x,y+.78,z-f*.31,'y');B(p,VM.black,.34,.5,.05,x,y+.78,z-f*.27)}}
// Fahrerhausfront nach Referenz (moderne Lkw-Kabine, ohne Herstellerzeichen):
// weißer Stoßfänger mit Scheinwerfereinheiten, schwarz glänzende Grillblende mit Wabengitter,
// Chromspange mit Mittelnase, sechs LED-Frontblitzer, Schriftzug, Windleitbleche, Frontscheibe mit Dichtrahmen.
function cabFront(g,v,P){
  const {hw,zF,zf,ybelt,ywt,lift:L}=P,rc=.16;
  RB(g,VM.white,2*hw-.02,.4,.3,0,.77+L,zF-.15,.06);
  RB(g,VM.black,2*hw-.24,.17,.26,0,.5+L,zF-.14,.04);D(g,VM.grille,1.1,.11,0,.5+L,zF-.008);
  B(g,VM.checker,.66,.025,.2,0,.98+L,zF-.13);
  [-1,1].forEach((sx,k)=>{const x=sx*(hw-.34),y=.84+L;
    RB(g,VM.black,.5,.2,.06,x,y,zF-.012,.025);
    [-.09,.09].forEach(dx=>{C(g,VM.chrome,.068,.02,x+dx,y+.01,zF+.012,'z');C(g,v.head,.042,.024,x+dx,y+.01,zF+.014,'z')});
    B(g,v.head,.34,.022,.02,x-sx*.03,y-.075,zF+.012);B(g,VM.amber,.07,.13,.02,x+sx*.2,y,zF+.012);
    D(g,VM.lens,.48,.18,x,y,zF+.03);
    C(g,VM.chrome,.05,.02,sx*(hw-.3),.5+L,zF+.002,'z');C(g,v.head,.036,.024,sx*(hw-.3),.5+L,zF+.004,'z');
    B(g,VM.black,.16,.06,.02,sx*(hw-.6),.5+L,zF+.002);B(g,v.blue[k],.12,.035,.02,sx*(hw-.6),.5+L,zF+.01)});
  D(g,v.plate,.52,.11,0,.7+L,zF+.003);
  const yb1=.97+L;
  B(g,VM.red,2*(hw-rc),ybelt-.05-yb1,.05,0,(ybelt-.05+yb1)/2,zf-.025);
  RB(g,VM.piano,1.72,.72,.05,0,1.355+L,zf,.07);
  D(g,VM.grille,1.28,.17,0,1.5+L,zf+.026);D(g,VM.grille,1.0,.15,0,1.21+L,zf+.026);D(g,VM.grille,.6,.09,0,1.06+L,zf+.026);
  B(g,VM.chrome,1.62,.045,.03,0,1.69+L,zf+.03);RB(g,VM.chrome,.34,.15,.05,0,1.645+L,zf+.032,.03);B(g,VM.black,.24,.07,.012,0,1.64+L,zf+.058);
  [[-.66,1.42],[-.3,1.47],[.3,1.47],[.66,1.42],[-.42,1.14],[.42,1.14]].forEach(([x,y],i)=>{B(g,VM.black,.2,.06,.02,x,y+L,zf+.03);B(g,v.blue[(i+(x>0?1:0))%2],.15,.035,.02,x,y+L,zf+.04)});
  D(g,VM.fw,1.6,.27,0,1.85+L,zf+.004);
  [-1,1].forEach(sx=>{const ge=new THREE.CylinderGeometry(rc,rc,ybelt-yb1,10,1,true,sx>0?0:-Math.PI/2,Math.PI/2);const me=new THREE.Mesh(ge,VM.red);me.position.set(sx*(hw-rc),(ybelt+yb1)/2,zf-rc);me.castShadow=true;g.add(me);
    const cx=sx*(hw-rc+rc*.72),cz=zf-rc+rc*.72;for(let k=0;k<6;k++){const sl=B(g,VM.black,.1,.02,.012,cx,1.2+k*.075+L,cz);sl.rotation.y=sx*Math.PI/4}});
  // Frontscheibe mit Dichtrahmen und getöntem Blendstreifen, A-Säulen, Sonnenblende
  const ws0=[ybelt-.04,zf-.03],ws1=[ywt+.02,zf-.2],dy=ws1[0]-ws0[0],dz=ws0[1]-ws1[1],wl=Math.hypot(dy,dz),wa=-Math.atan2(dz,dy),gw=2*hw-.22;
  const wf=new THREE.Group();wf.position.set(0,(ws0[0]+ws1[0])/2,(ws0[1]+ws1[1])/2);wf.rotation.x=wa;g.add(wf);
  D(wf,VM.glass,gw,wl,0,0,0);D(wf,VM.tint,gw-.04,.16,0,wl/2-.1,.004);
  B(wf,VM.rubber,gw+.04,.045,.03,0,wl/2,0);B(wf,VM.rubber,gw+.04,.045,.03,0,-wl/2,0);[-1,1].forEach(sx=>B(wf,VM.rubber,.045,wl,.03,sx*gw/2,0,0));
  [-1,1].forEach(sx=>{B(wf,VM.red,.12,wl,.12,sx*(hw-.07),0,-.02)});
  const sv=B(g,VM.piano,2*hw-.16,.025,.26,0,ywt+.07,zf-.13);sv.rotation.x=.12;
}
// Außenspiegel: Hauptspiegel und Weitwinkelspiegel an zwei Auslegern
function mirror(g,xs,sx,z,ybelt,ywt){
  B(g,VM.black,.36,.035,.035,xs+sx*.17,ywt-.06,z);B(g,VM.black,.36,.035,.035,xs+sx*.17,ybelt-.08,z);C(g,VM.black,.018,ywt-ybelt+.1,xs+sx*.34,(ywt+ybelt)/2-.07,z,'y',1);
  RB(g,VM.black,.26,.46,.12,xs+sx*.37,ybelt+.42,z-.02,.04);D(g,VM.chrome,.22,.4,xs+sx*.37,ybelt+.42,z-.081,Math.PI);
  RB(g,VM.black,.24,.2,.11,xs+sx*.37,ybelt+.05,z-.02,.04);D(g,VM.chrome,.2,.16,xs+sx*.37,ybelt+.05,z-.076,Math.PI)}
// LED-Kennleuchte in Flachbauweise
function beacon(g,m,x,y,z){RB(g,VM.black,.32,.07,.3,x,y+.035,z,.03);mk(US,m,g,x,y+.07,z,.13,.1,.13);C(g,VM.chrome,.135,.012,x,y+.074,z)}
// Fahrgestell: seitlicher Unterfahrschutz, Kraftstofftank, Batteriekasten, Druckluftbehälter, Auspuff
function chassis(g,t,v,P){
  const {hw,lift:L,zA1,zA2,rT,zr}=P,zs=Math.min(zr-.1,zA1-rT-.4),ze=zA2+rT+.3;
  if(zs-ze<.5)return;
  [-1,1].forEach(sx=>{const xs=sx*(hw-.1);
    [.34,.54].forEach(y=>RB(g,VM.alu,.04,.1,zs-ze,xs,y+L,(zs+ze)/2,.015));
    for(let z=zs-.1;z>ze;z-=1.1)B(g,VM.black,.12,.34,.05,xs-sx*.08,.5+L,z)});
  const zt=(zs+ze)/2;
  RB(g,VM.alu,.46,.46,Math.min(.9,zs-ze-.2),hw-.42,.6+L,zt,.1);[-.25,.25].forEach(d=>B(g,VM.black,.48,.48,.04,hw-.42,.6+L,zt+d));
  RB(g,VM.black,.46,.38,.5,-hw+.42,.6+L,zs-.35,.04);
  [-1,1].forEach(sx=>C(g,VM.aluD,.1,.8,sx*.24,.36+L,zt-.1,'z'));
}
function cabTruck(g,t,v,P){
  const {hw,zF,zf,zr,yc0,ybelt,ywt,yr,lift,zA1,rT}=P,rc=.16,cabL=zf-zr;
  cabFront(g,v,P);
  B(g,VM.red,2*hw-.04,yr-.12-ywt,.12,0,(yr-.12+ywt)/2+.01,zf-.24);
  B(g,VM.black,2*hw-.3,.04,.04,0,ybelt-.06,zf-.02);
  [[-.4,.08],[.45,-.08]].forEach(([x,r])=>{const wp=B(g,VM.black,.75,.025,.025,x,ybelt-.01,zf-.05);wp.rotation.z=r});
  const roof=new THREE.Mesh(prismY(rrect(-hw+.01,hw-.01,zr,zf-.18,.22,.05),yr-.14,yr,.04),VM.red);roof.castShadow=true;g.add(roof);
  B(g,VM.red,2*hw-.06,yr-.1-yc0,.05,0,(yr-.1+yc0)/2,zr+.025);
  // Seitenteile: Türen sind eigene drehbare Gruppen
  const zd1a=zf-rc-.02,zd1b=zd1a-.98,crew=t.cab!=='trupp',zd2a=zd1b-.15,zd2b=zd2a-(t.cab==='gruppe'?.92:.78);
  v.doors=[];
  [-1,1].forEach(sx=>{const xs=sx*hw;
    // Einstieg vorn
    B(g,VM.black,.08,.3,.36,xs-sx*.06,.98+lift,zd1a-.2);[.5,.8].forEach(y=>B(g,VM.checker,.2,.03,.34,xs-sx*.08,y+lift,zd1a-.22));
    fender(g,xs-sx*.2,zA1,rT+lift*.3,rT+.1,.4);
    // B-Säule
    B(g,VM.red,.05,ywt-yc0,zd1b-zd2a,xs-sx*.025,(ywt+yc0)/2,(zd1b+zd2a)/2);B(g,VM.inGrey,.02,ybelt-yc0,zd1b-zd2a,xs-sx*.08,(ybelt+yc0)/2,(zd1b+zd2a)/2);
    // obere Seitenleiste
    B(g,VM.red,.06,yr-.1-ywt,cabL-.22,xs-sx*.03,(yr-.1+ywt)/2,(zf-.22+zr)/2);
    let zb=zd1b-.15;
    if(crew){zb=zd2b;[.45,.75].forEach(y=>B(g,VM.checker,.22,.03,.7,xs-sx*.12,y+lift,(zd2a+zd2b)/2));B(g,VM.black,.05,.45,.8,xs-sx*.1,.62+lift,(zd2a+zd2b)/2)}
    // Seitenteil hinten
    const rl=zb-zr;if(rl>.05){B(g,VM.red,.05,ybelt-yc0,rl,xs-sx*.025,(ybelt+yc0)/2,(zb+zr)/2);B(g,VM.inGrey,.02,ybelt-yc0,rl,xs-sx*.08,(ybelt+yc0)/2,(zb+zr)/2);
      if(t.cab==='gruppe'){B(g,VM.red,.05,ywt-ybelt,.12,xs-sx*.025,(ywt+ybelt)/2,zb-.06);B(g,VM.red,.05,ywt-ybelt,.1,xs-sx*.025,(ywt+ybelt)/2,zr+.05);D(g,VM.glass,rl-.24,ywt-ybelt-.06,xs-sx*.02,(ywt+ybelt)/2,(zb-.12+zr+.1)/2,ryS(sx))}
      else B(g,VM.red,.05,ywt-ybelt,rl,xs-sx*.025,(ywt+ybelt)/2,(zb+zr)/2)}
    dashY(g,xs,ybelt-.5,yr-.18,zr+.06,sx,.18,.07,.06);
    // Spiegel
    mirror(g,xs,sx,zf-.3,ybelt,ywt);
    // Haltegriff am Einstieg
    B(g,VM.black,.035,.6,.035,sx*(hw+.01),ybelt-.32,zf-.08);
    // Türen
    v.doors.push(door(g,sx,zd1a,zd1b,1.16+lift,P,true,v.crest));
    if(crew)v.doors.push(door(g,sx,zd2a,zd2b,yc0-.04,P,false,v.crest));
  });
  B(g,VM.black,.25,.04,.04,-hw+.15,yr+.0,zf-.15);B(g,VM.black,.04,.25,.16,-hw+.1,yr-.12,zf-.08);
  // Dach: Kennleuchten, Lautsprecher, Antenne
  [-1,1].forEach((sx,k)=>beacon(g,v.blue[k],sx*(hw-.3),yr,zf-.42));
  B(g,VM.black,.5,.14,.18,0,yr+.07,zf-.45);D(g,VM.grey,.44,.1,0,yr+.07,zf-.359);
  C(g,VM.black,.008,.6,-.5,yr+.3,zr+.35,'y',1);C(g,VM.black,.03,.04,-.5,yr+.02,zr+.35,'y',1);
  // Innenraum
  const yfl=yc0+.22,zm=(zf+zr)/2;
  B(g,VM.inDark,2*hw-.14,.04,cabL-.22,0,yfl,zm-.05);
  B(g,VM.inDark,.75,.32,1.0,0,yfl+.16,zf-.85);
  B(g,VM.dash,2*hw-.18,.44,.42,0,ybelt-.16,zf-.42);B(g,VM.dash,2*hw-.2,.06,.2,0,ybelt+.06,zf-.3);
  B(g,VM.dash,.6,.12,.18,.55,ybelt+.13,zf-.58);D(g,VM.cluster,.52,.2,.55,ybelt+.04,zf-.632,Math.PI);
  D(g,VM.screen,.26,.16,0,ybelt-.02,zf-.632,Math.PI);B(g,VM.black,.3,.08,.04,0,ybelt-.2,zf-.63);
  const sw=new THREE.Mesh(new THREE.TorusGeometry(.22,.024,8,28),VM.dash);sw.position.set(.55,ybelt+.04,zf-.78);sw.rotation.x=-2.1;g.add(sw);
  const sc=C(g,VM.dash,.04,.5,.55,ybelt-.12,zf-.66);sc.rotation.x=-.55;C(g,VM.dash,.06,.06,.55,ybelt+.04,zf-.78).rotation.x=-2.1+Math.PI/2;
  seat(g,.55,yfl,zf-1.08,1);seat(g,-.55,yfl,zf-1.08,1);if(!crew)seat(g,0,yfl+.25,zf-1.08,1);
  B(g,VM.black,2*hw-.3,.1,cabL-.3,0,yc0-.03,zm);
  if(t.cab==='gruppe'){[-.72,0,.72].forEach(x=>seat(g,x,yfl,zf-1.82,-1));[-.86,-.29,.29,.86].forEach(x=>seat(g,x*.92,yfl,zr+.42,1,true))}
  else if(t.cab==='staffel')[-.62,-.21,.21,.62].forEach(x=>seat(g,x*1.1,yfl,zr+.4,1,true));
  const ceil=new THREE.Mesh(new THREE.PlaneGeometry(2*hw-.1,cabL-.3),VM.inGrey);ceil.rotation.x=Math.PI/2;ceil.position.set(0,yr-.15,zm-.05);g.add(ceil);
  B(g,v.inLight,.5,.02,.1,0,yr-.16,zf-.9);if(crew)B(g,v.inLight,.8,.02,.1,0,yr-.16,zr+.7);
  if(crew){[-1,1].forEach(sx=>{const b=B(g,VM.orange,.03,.03,zd2a-zr-.3,sx*(hw-.25),yr-.25,(zd2a+zr)/2);B(g,VM.orange,.03,.55,.03,sx*(hw-.1),ybelt+.3,zd2a-.05)})}
}
function door(g,sx,za,zb,yb,P,front,crest){
  const {hw,ybelt,ywt}=P,dl=za-zb,pv=new THREE.Group();pv.position.set(sx*hw,0,za);pv.userData.dyn=true;g.add(pv);
  B(pv,VM.red,.05,ybelt-yb,dl,-sx*.025,(ybelt+yb)/2,-dl/2);B(pv,VM.inGrey,.03,ybelt-yb-.04,dl-.06,-sx*.065,(ybelt+yb)/2,-dl/2);
  B(pv,VM.red,.05,.07,dl,-sx*.025,ywt-.035,-dl/2);B(pv,VM.red,.05,ywt-ybelt,.07,-sx*.025,(ywt+ybelt)/2,-.035);B(pv,VM.red,.05,ywt-ybelt,.06,-sx*.025,(ywt+ybelt)/2,-dl+.03);
  D(pv,VM.glass,dl-.13,ywt-ybelt-.07,-sx*.02,(ywt+ybelt)/2-.01,-dl/2-.005,ryS(sx));
  B(pv,VM.black,.03,.045,.2,sx*.006,ybelt-.13,-dl+.22);
  if(front)D(pv,crest||VM.crest,.7,.306,sx*.003,yb+(ybelt-yb)*.52,-dl/2,ryS(sx));
  else D(pv,VM.fw,.82,.15,sx*.003,ybelt-.3,-dl/2,ryS(sx));
  dashZ(pv,0,yb+.06,-.04,-dl+.04,sx,.2,.06,.04);
  return{pv,sx,o:0,t:0,front};
}

/* ---------- Aufbau Lkw ---------- */
function bodyTruck(g,t,v,P){
  const {hw,zb0,zb1,ybb,ybt,lift,zA2,rT,twin}=P,len=zb0-zb1,zm=(zb0+zb1)/2,rearDep=t.box?0:.85;
  // Grundkörper: Stirnwand, Dach mit gerundeten Kanten
  B(g,VM.red,2*hw,ybt-ybb,.05,0,(ybt+ybb)/2,zb0-.025);
  B(g,VM.red,2*hw-.12,.06,len,0,ybt-.03,zm);[-1,1].forEach(sx=>C(g,VM.red,.06,len,sx*(hw-.06),ybt-.06,zm,'z'));
  // Unterbau und Fahrgestell
  B(g,VM.black,1.3,.3,len-.2,0,ybb-.05,zm);[-1,1].forEach(sx=>B(g,VM.black,.08,.26,P.L-1.2,sx*.43,.82+lift,0));
  // Geräteräume je Seite
  const arch0=zA2+(twin?.78:.72),arch1=zA2-(twin?.78:.72),archTop=rT+.75+lift;
  const segs=[];const rearEnd=zb1+(rearDep||.06);
  [[zb0-.06,arch0,'full'],[arch0,arch1,'arch'],[arch1,rearEnd,'full']].forEach(([a,b,k])=>{const L=a-b;if(L<.3)return;const n=L>1.95?2:1;for(let i=0;i<n;i++)segs.push([a-i*L/n,a-(i+1)*L/n,k])});
  v.shutters=[];const yt=ybt-.3;
  const fills=t.fill||{l:[],r:[]};
  [1,-1].forEach(sx=>{const xs=sx*hw,dep=t.box?.9:.62,list=sx>0?fills.l:fills.r;let fi=0;
    B(g,VM.red,.05,ybt-yt-.06,len,xs-sx*.025,(ybt-.06+yt)/2,zm);
    segs.forEach(([a,b,k],i)=>{
      const z0=a-.04,z1=b+.04,w=z0-z1,zc=(z0+z1)/2,y0=k==='arch'?archTop:ybb+.12,y1=yt;
      // Pfosten
      B(g,VM.red,.06,yt-ybb,.08,xs-sx*.03,(yt+ybb)/2,a);
      if(i===segs.length-1)B(g,VM.red,.06,yt-ybb,.08,xs-sx*.03,(yt+ybb)/2,b);
      // Innenraum
      const xi=xs-sx*dep;B(g,VM.compIn,.02,y1-y0,w,xi,(y0+y1)/2,zc);B(g,VM.compIn,dep,.02,w,xs-sx*dep/2,y0,zc);B(g,VM.compIn,dep,.02,w,xs-sx*dep/2,y1,zc);
      B(g,VM.compIn,dep,y1-y0,.02,xs-sx*dep/2,(y0+y1)/2,z0);B(g,VM.compIn,dep,y1-y0,.02,xs-sx*dep/2,(y0+y1)/2,z1);
      B(g,v.led,.02,.02,w-.1,xs-sx*.08,y1-.03,zc);
      fillComp(g,list[fi++%Math.max(1,list.length)]||'misc',{sx,xo:xs-sx*.06,xi,y0,y1,z0,z1});
      // Schürze unter dem Geräteraum bzw. Radlauf
      if(k==='full')B(g,VM.red,.05,y0-ybb,w,xs-sx*.025,(y0+ybb)/2,zc);
      else{fender(g,xs-sx*.32,zA2,rT+lift*.4,rT+.12,twin?.62:.45,VM.blackDS);B(g,VM.red,.05,.1,w,xs-sx*.025,y0-.05,zc);B(g,VM.black,.02,y0-ybb+.1,w+.08,xs-sx*.72,(y0+ybb)/2,zc)}
      // Rollladen
      const sh=y1-y0,ge=FW.uvS(new THREE.BoxGeometry(.03,sh,w),1,sh/.5);ge.translate(0,-sh/2,0);
      const m=new THREE.Mesh(ge,VM.shut);m.position.set(xs+sx*.005,y1,zc);m.castShadow=true;m.userData.dyn=true;g.add(m);
      const bar=B(g,VM.alu,.05,.05,w-.08,xs+sx*.03,y0+.05,zc);bar.userData.dyn=true;
      let step=null;if(k==='full'&&y0<1.1&&!t.box){step=new THREE.Group();step.position.set(xs+sx*.02,y0-.02,zc);step.userData.dyn=true;g.add(step);B(step,VM.checker,.24,.03,w-.12,sx*.12,0,0);step.rotation.z=-sx*Math.PI/2}
      v.shutters.push({m,bar,y0,y1,step,sx});
    });
    // Seitenteil am Pumpenraum
    if(rearDep>.1){B(g,VM.red,.05,ybt-ybb,rearDep,xs-sx*.025,(ybt+ybb)/2,zb1+rearDep/2);dashY(g,xs,ybb+.1,ybt-.1,zb1+.08,sx)}
    // Konturmarkierung
    dashZ(g,xs,ybb+.07,zb0-.1,zb1+.08,sx);dashZ(g,xs,yt+.2,zb0-.08,zb0-.5,sx,.4,.1,.05);dashZ(g,xs,yt+.2,zb1+.5,zb1+.08,sx,.4,.1,.05);
    dashY(g,xs,ybb+.1,yt+.18,zb0-.07,sx);if(rearDep<.1)dashY(g,xs,ybb+.1,yt+.18,zb1+.07,sx);
    // Seitenmarkierungsleuchten (gelb) und Umfeldbeleuchtung an den Aufbauecken
    for(let z=zb0-.35;z>zb1+.2;z-=1.45){if(Math.abs(z-zA2)<1)continue;B(g,VM.amber,.03,.05,.1,xs+sx*.012,ybb+.015,z)}
    [zb0-.25,zb1+.25].forEach(z=>B(g,v.led,.04,.04,.24,xs+sx*.02,ybt-.13,z));
    // Schriftzug und Funkrufname
    D(g,VM.fw,1.6,.2,xs+sx*.004,yt+.11,zb0-1.45,ryS(sx));
    D(g,v.call,1.4,.15,xs+sx*.004,yt+.11,zb1+(rearDep||0)+1.3,ryS(sx));
  });
  // Heck
  const zR=zb1;
  if(t.box){bodyBoxRear(g,t,v,P)}
  else{
    // Pumpenraum
    const y0=ybb+.14,y1=yt,w=2*hw-.24,zi=zR+rearDep;
    B(g,VM.pump,w,y1-y0,.02,0,(y0+y1)/2,zi);D(g,VM.pump,w-.1,(y1-y0)*.55,0,y0+(y1-y0)*.62,zi+.012);
    B(g,VM.compIn,w,.02,rearDep,0,y0,zR+rearDep/2);B(g,VM.compIn,w,.02,rearDep,0,y1,zR+rearDep/2);
    [-1,1].forEach(sx=>{B(g,VM.compIn,.02,y1-y0,rearDep,sx*w/2,(y0+y1)/2,zR+rearDep/2);[0,1].forEach(k=>{C(g,VM.alu,.075,.18,sx*(.35+k*.38),y0+.35,zi-.09,'z');C(g,VM.chrome,.085,.04,sx*(.35+k*.38),y0+.35,zi-.18,'z')})});
    C(g,VM.genR,.32,.32,0,y1-.42,zi-.3,'x');C(g,VM.black,.33,.08,0,y1-.42,zi-.3,'x');
    B(g,v.led,w-.2,.02,.02,0,y1-.04,zR+.08);
    const sh=y1-y0,ge=FW.uvS(new THREE.BoxGeometry(w,sh,.03),w/.5,sh/.5);ge.translate(0,-sh/2,0);
    // Rollladen hinten: Textur quer
    const m=new THREE.Mesh(ge,VM.shut);m.position.set(0,y1,zR-.005);m.userData.dyn=true;m.castShadow=true;g.add(m);
    const bar=B(g,VM.alu,w-.1,.05,.05,0,y0+.05,zR-.03);bar.userData.dyn=true;
    v.shutters.push({m,bar,y0,y1,step:null,sx:0,rear:true});
    [-1,1].forEach(sx=>{B(g,VM.red,.1,ybt-ybb,.06,sx*(hw-.05),(ybt+ybb)/2,zR+.03);D(g,VM.rearV,.08,ybt-ybb-.1,sx*(hw-.05),(ybt+ybb)/2,zR-.002,Math.PI)});
    B(g,VM.red,2*hw,ybt-yt,.06,0,(ybt+yt)/2,zR+.03);B(g,VM.red,2*hw,y0-ybb,.06,0,(y0+ybb)/2,zR+.03);
    // Heckleiter rechts
    [-.06,.3].forEach(dx=>B(g,VM.alu,.03,ybt-ybb+.3,.03,-hw+.2+dx,(ybt+ybb)/2+.15,zR-.07));for(let y=ybb+.2;y<ybt+.3;y+=.3)C(g,VM.alu,.014,.36,-hw+.32,y,zR-.07,'x',1);
  }
  // Heckstoßfänger und Leuchten
  B(g,VM.black,2*hw-.1,.2,.18,0,.5+lift,zR-.06);D(g,VM.rearW,2*hw-.3,.16,0,.5+lift,zR-.152,Math.PI);
  [-1,1].forEach((sx,k)=>{B(g,v.tail,.18,.12,.03,sx*(hw-.2),.72+lift,zR-.03);B(g,VM.amber,.12,.12,.03,sx*(hw-.38),.72+lift,zR-.03);B(g,VM.rev,.1,.12,.03,sx*(hw-.52),.72+lift,zR-.03);
    B(g,v.blue[1-k],.2,.09,.05,sx*(hw-.22),ybt-.14,zR-.03);B(g,VM.black,.24,.12,.03,sx*(hw-.22),ybt-.14,zR-.01)});
  D(g,v.plate,.52,.11,.55,.5+lift,zR-.155,Math.PI);
  // Arbeitsscheinwerfer und Rückfahrkamera am Heck
  [-1,1].forEach(sx=>{RB(g,VM.black,.24,.09,.06,sx*(hw-.62),ybt-.12,zR-.03,.02);B(g,v.led,.2,.05,.01,sx*(hw-.62),ybt-.12,zR-.062)});
  RB(g,VM.black,.12,.09,.1,0,ybt-.12,zR-.04,.02);C(g,VM.glassDark,.025,.02,0,ybt-.13,zR-.09,'z');
  // Dach: Geländer, Laufsteg, Beladung
  const yr=ybt;
  [-1,1].forEach(sx=>{C(g,VM.alu,.02,len-.3,sx*(hw-.1),yr+.28,zm,'z',1);for(let z=zb0-.2;z>zb1+.1;z-=1.1)C(g,VM.alu,.016,.28,sx*(hw-.1),yr+.14,z,'y',1)});
  B(g,VM.checker,.6,.02,len-.4,0,yr+.01,zm);
  roofLoad(g,t,v,P,yr,zb0,zb1);
}
function bodyBoxRear(g,t,v,P){
  const {hw,zb1,ybb,ybt,lift}=P,zR=zb1;
  B(g,VM.red,2*hw,ybt-ybb,.06,0,(ybt+ybb)/2,zR+.03);
  [-1,1].forEach(sx=>{D(g,VM.rearV,.1,ybt-ybb-.1,sx*(hw-.06),(ybt+ybb)/2,zR-.004,Math.PI);B(g,VM.black,.02,ybt-ybb-.3,.02,sx*.01,(ybt+ybb)/2,zR-.01)});
  // Ladebordwand (hochgeklappt)
  if(t.lift){B(g,VM.aluD,2*hw-.3,1.6,.08,0,ybb+.7,zR-.12);D(g,VM.checker,2*hw-.4,1.5,0,ybb+.7,zR-.162,Math.PI);D(g,VM.rearW,2*hw-.4,.12,0,ybb+1.42,zR-.165,Math.PI);B(g,VM.black,2*hw-.2,.12,.3,0,ybb-.04,zR-.15)}
}
function ladderPart(p,len,w,x,y,z,deep=.08){[-1,1].forEach(s=>B(p,VM.alu,.035,deep,len,x+s*w/2,y,z));for(let k=.15;k<len;k+=.28)C(p,VM.aluD,.014,w,x,y,z+len/2-k,'x',1)}
function roofLoad(g,t,v,P,yr,zb0,zb1){
  const {hw}=P,len=zb0-zb1;let zc=zb0-.2;
  (t.roof||[]).forEach(r=>{
    if(r==='steck'){for(let k=0;k<4;k++)ladderPart(g,2.7,.42,.55,yr+.08+k*.07,zb0-1.6,.06);}
    else if(r==='schieb'){for(let k=0;k<3;k++)ladderPart(g,Math.min(4.4,len-.4),.5,-.5,yr+.1+k*.09,(zb0+zb1)/2,.09);B(g,VM.black,.7,.08,.12,-.5,yr+.04,zb0-.4);B(g,VM.black,.7,.08,.12,-.5,yr+.04,zb1+.4)}
    else if(r==='saug'){for(let k=0;k<4;k++){C(g,VM.rubber,.06,1.6,.45+(k%2)*.15,yr+.08+Math.floor(k/2)*.13,zb1+1.05,'z');[-1,1].forEach(e=>C(g,VM.alu,.07,.08,.45+(k%2)*.15,yr+.08+Math.floor(k/2)*.13,zb1+1.05+e*.82,'z'))}}
    else if(r==='mast'){C(g,VM.aluD,.06,2.2,0,yr+.14,zb0-1.3,'z');B(g,VM.black,.24,.24,.24,0,yr+.14,zb0-2.4);const hd=new THREE.Group();hd.position.set(0,yr+.22,zb0-.2);g.add(hd);[-1,1].forEach(s=>{B(hd,VM.black,.34,.22,.16,s*.2,0,0);D(hd,v.head,.28,.16,s*.2,0,.082)});B(hd,VM.aluD,.1,.1,.4,0,-.06,-.2)}
    else if(r==='box'){B(g,VM.aluD,.9,.32,1.4,.55,yr+.18,zb1+.9);B(g,VM.alu,.92,.02,1.42,.55,yr+.35,zb1+.9)}
    else if(r==='box2'){B(g,VM.aluD,.9,.32,1.6,-.55,yr+.18,zb1+1.0);B(g,VM.alu,.92,.02,1.62,-.55,yr+.35,zb1+1.0)}
    else if(r==='monitor'){C(g,VM.genR,.12,.3,0,yr+.15,zb0-.55);C(g,VM.chrome,.06,.35,0,yr+.42,zb0-.45,'z').rotation.x=1.2;C(g,VM.black,.08,.18,0,yr+.5,zb0-.22,'z').rotation.x=1.3;B(g,VM.checker,1.2,.02,1.2,0,yr+.02,zb0-.6)}
  });
  if(t.winch){B(g,VM.black,.9,.35,.3,0,.75+P.lift,P.zF+.12);C(g,VM.aluD,.12,.6,0,.75+P.lift,P.zF+.18,'x');B(g,VM.chrome,.08,.1,.06,0,.62+P.lift,P.zF+.3)}
}

/* ---------- Drehleiter ---------- */
function bodyDLK(g,t,v,P){
  const {hw,zb0,zb1,ybb,ybt,lift,zA2,rT,zF}=P,len=zb0-zb1,zm=(zb0+zb1)/2,dep=.55;
  // Kern, Dach, Unterbau
  B(g,VM.red,2*hw-2*dep,ybt-ybb,len,0,(ybt+ybb)/2,zm);B(g,VM.red,2*hw,.06,len,0,ybt-.03,zm);
  B(g,VM.black,1.2,.3,len,0,ybb-.05,zm);B(g,VM.red,2*hw,ybt-ybb,.05,0,(ybt+ybb)/2,zb0-.025);
  v.shutters=[];v.jacks=[];
  const archTop=rT+.75+lift,a0=zA2+.8,a1=zA2-.8,y0=ybb+.12,y1=ybt-.14;
  [1,-1].forEach(sx=>{const xs=sx*hw;
    B(g,VM.red,.05,ybt-y1-.06,len,xs-sx*.025,(ybt-.06+y1)/2,zm);
    [[zb0-.12,a0],[a1,zb1+.12]].forEach(([z0,z1],i)=>{const w=z0-z1,zc=(z0+z1)/2;if(w<.4)return;
      const xi=xs-sx*dep;B(g,VM.compIn,.02,y1-y0,w,xi,(y0+y1)/2,zc);B(g,VM.compIn,dep,.02,w,xs-sx*dep/2,y0,zc);B(g,VM.compIn,dep,.02,w,xs-sx*dep/2,y1,zc);
      B(g,VM.compIn,dep,y1-y0,.02,xs-sx*dep/2,(y0+y1)/2,z0);B(g,VM.compIn,dep,y1-y0,.02,xs-sx*dep/2,(y0+y1)/2,z1);
      B(g,VM.red,.06,y1-ybb,.08,xs-sx*.03,(y1+ybb)/2,z0+.04);B(g,VM.red,.06,y1-ybb,.08,xs-sx*.03,(y1+ybb)/2,z1-.04);
      B(g,VM.red,.05,y0-ybb,w,xs-sx*.025,(y0+ybb)/2,zc);
      fillComp(g,(sx>0?t.fill.l:t.fill.r)[i]||'misc',{sx,xo:xs-sx*.06,xi,y0,y1,z0,z1});
      const sh=y1-y0,ge=FW.uvS(new THREE.BoxGeometry(.03,sh,w),1,sh/.5);ge.translate(0,-sh/2,0);const m=new THREE.Mesh(ge,VM.shut);m.position.set(xs+sx*.005,y1,zc);m.userData.dyn=true;m.castShadow=true;g.add(m);
      const bar=B(g,VM.alu,.05,.05,w-.08,xs+sx*.03,y0+.05,zc);bar.userData.dyn=true;v.shutters.push({m,bar,y0,y1,sx});B(g,v.led,.02,.02,w-.1,xs-sx*.08,y1-.03,zc)});
    // Radlauf
    B(g,VM.red,.05,y1-archTop,a0-a1,xs-sx*.025,(y1+archTop)/2,zA2);B(g,VM.black,.02,archTop-ybb+.1,a0-a1,xs-sx*.7,(archTop+ybb)/2,zA2);
    fender(g,xs-sx*.32,zA2,rT+lift*.4,rT+.12,.62);
    dashZ(g,xs,ybb+.07,zb0-.1,zb1+.08,sx);dashY(g,xs,ybb+.1,ybt-.1,zb0-.07,sx);dashY(g,xs,ybb+.1,ybt-.1,zb1+.07,sx);
    D(g,v.call,1.4,.15,xs+sx*.004,ybt-.1,zA2,ryS(sx));
    // Abstützungen
    [zb0-.3,zb1+.5].forEach(z=>{const o=new THREE.Group();o.position.set(xs-sx*.15,ybb+.2,z);o.userData.dyn=true;g.add(o);B(o,VM.black,.3,.18,.22,0,0,0);D(o,VM.rearW,.28,.14,sx*.002,0,.112);const leg=B(o,VM.black,.12,.5,.12,sx*.12,-.2,0);leg.userData.base=-.2;v.jacks.push({o,sx,leg})});
  });
  // Drehkranz mit Hauptbedienstand
  const zt=zb1+1.5,yT=ybt;
  C(g,VM.black,.95,.18,0,yT+.09,zt);C(g,VM.red,.9,.12,0,yT+.24,zt);
  const turn=new THREE.Group();turn.position.set(0,yT+.3,zt);turn.userData.dyn=true;g.add(turn);
  B(turn,VM.red,1.3,.5,1.6,0,.25,0);B(turn,VM.black,.4,.7,.5,hw-.45,.4,-.4);D(turn,VM.dlkP,.3,.2,hw-.24,.62,-.4,Math.PI/2);B(turn,VM.seat,.35,.1,.35,hw-.62,.28,-.4);
  // Leiterpark: fünf Leiterteile, ineinander geschoben
  const pivot=new THREE.Group();pivot.position.set(0,.6,.5);pivot.userData.dyn=true;turn.add(pivot);
  const pz=zt+.5,L0=zF+.05-pz,secs=[];
  for(let k=0;k<5;k++){const s=new THREE.Group();s.userData.dyn=true;pivot.add(s);const w=.92-k*.09,h=.36-k*.035,y=.02+k*.045,ln=L0-k*.06;
    [-1,1].forEach(e=>{B(s,VM.alu,.05,.06,ln,e*w/2,y,ln/2);B(s,VM.alu,.035,.035,ln,e*w/2,y+h,ln/2);for(let z=.3;z<ln-.2;z+=.6){const d=B(s,VM.aluD,.025,Math.hypot(h,.6),.025,e*w/2,y+h/2,z);d.rotation.x=Math.atan2(.6,h)*((z/.6|0)%2?1:-1)}});
    for(let z=.25;z<ln;z+=.28)C(s,VM.aluD,.016,w,0,y,z,'x',1);mergeInto(s);secs.push(s)}
  // Rettungskorb vor dem Fahrerhaus, über einen Gelenkarm an der Leiterspitze
  const basket=new THREE.Group();basket.position.set(0,0,L0);basket.userData.dyn=true;pivot.add(basket);
  B(basket,VM.aluD,.16,1.0,.16,0,-.5,.08);
  const yb=-1.95;B(basket,VM.aluD,1.5,.06,.85,0,yb,.5);
  [-1,1].forEach(e=>{B(basket,VM.alu,.04,1.05,.04,e*.73,yb+.52,.1);B(basket,VM.alu,.04,1.05,.04,e*.73,yb+.52,.9);B(basket,VM.alu,.04,.04,.84,e*.73,yb+1.04,.5);B(basket,VM.alu,.04,.04,.84,e*.73,yb+.55,.5)});
  B(basket,VM.alu,1.5,.04,.04,0,yb+1.04,.9);B(basket,VM.red,1.5,.4,.03,0,yb+.25,.91);D(basket,VM.fw,1.1,.2,0,yb+.25,.93);B(basket,v.head,.3,.1,.06,-.45,yb+1.1,.9);B(basket,VM.alu,1.5,.04,.04,0,yb+1.04,.1);
  mergeInto(basket);
  v.dlk={turn,pivot,secs,basket,el:0,elT:0,rot:0,rotT:0,ext:0,extT:0,jk:0,jkT:0,L0};
  // Leiterauflage hinter dem Fahrerhaus
  B(g,VM.black,.6,ybt+.9-ybt,.2,0,ybt+.45,P.zr-.25);B(g,VM.black,1.0,.06,.3,0,ybt+.9,P.zr-.25);
  // Heck
  const zR=zb1;B(g,VM.red,2*hw,ybt-ybb,.06,0,(ybt+ybb)/2,zR+.03);
  [-1,1].forEach(sx=>D(g,VM.rearV,.1,ybt-ybb-.08,sx*(hw-.06),(ybt+ybb)/2,zR-.004,Math.PI));
  B(g,VM.black,2*hw-.1,.2,.18,0,.5+lift,zR-.06);D(g,VM.rearW,2*hw-.3,.16,0,.5+lift,zR-.152,Math.PI);
  [-1,1].forEach((sx,k)=>{B(g,v.tail,.18,.12,.03,sx*(hw-.2),.72+lift,zR-.03);B(g,VM.amber,.12,.12,.03,sx*(hw-.38),.72+lift,zR-.03);B(g,v.blue[1-k],.2,.09,.05,sx*(hw-.22),ybt-.12,zR-.03)});
  D(g,v.plate,.52,.11,.55,.5+lift,zR-.155,Math.PI);
  mergeInto(turn);
}

/* ---------- Transporter (MTF, ELW 1) ---------- */
function buildVan(g,t,v){
  const L=t.L,W=t.W,hw=W/2,H=t.H,zF=L/2,zR=-L/2,rT=.36,zA1=zF-t.fo,zA2=zA1-t.wb;
  const yS=.42,yH=1.05,yB=1.22,zWs=zF-.95,zWt=zF-1.72,yR=H-.1;
  v.shutters=[];v.doors=[];
  // Seitenwand als Form mit Fensteröffnungen und Radausschnitten
  const zB=zWs-1.05;
  const fw=[[zWs-.1,yB+.06],[zWt+.08,yR-.15],[zB+.05,yR-.15],[zB+.05,yB+.06]];
  const rw=[];if(t.vroof==='mid'){let z=zB-.12;while(z-.85>zR+.25){rw.push([z,z-.85]);z-=1.0}}else rw.push([zB-.12,zB-.8]);
  const side=(sx)=>{const sh=new THREE.Shape();const P=[[zR+.05,yS]];
    const arc=(za)=>{const r=rT+.08;for(let k=0;k<=10;k++){const a=Math.PI-k/10*Math.PI;P.push([za+Math.cos(a)*r,Math.max(yS,rT+Math.sin(a)*r)])}};
    arc(zA2);arc(zA1);P.push([zF-.12,yS+.1],[zF-.1,yH-.05],[zWs,yB-.02],[zWt,yR-.02],[zR+.05,yR-.02]);
    P.forEach(([z,y],i)=>i?sh.lineTo(z,y):sh.moveTo(z,y));
    const hole=(pts)=>{const h=new THREE.Path();pts.slice().reverse().forEach(([z,y],i)=>i?h.lineTo(z,y):h.moveTo(z,y));sh.holes.push(h)};
    hole(fw);rw.forEach(([a,b])=>hole([[a,yB+.08],[a,yR-.2],[b,yR-.2],[b,yB+.08]]));
    const ge=new THREE.ExtrudeGeometry(sh,{depth:.04,bevelEnabled:false,curveSegments:4});ge.rotateY(-Math.PI/2);
    const me=new THREE.Mesh(ge,VM.red);me.position.x=sx>0?hw:-hw+.04;me.castShadow=true;g.add(me);
    // Glas
    const gl=new THREE.Shape();fw.forEach(([z,y],i)=>i?gl.lineTo(z,y):gl.moveTo(z,y));const gg=new THREE.ShapeGeometry(gl);gg.rotateY(-Math.PI/2);const gm=new THREE.Mesh(gg,VM.glass);gm.position.x=sx*(hw-.02);g.add(gm);
    rw.forEach(([a,b])=>D(g,t.vroof==='mid'?VM.glass:VM.glassDark,a-b,yR-yB-.28,sx*(hw-.015),(yR-.2+yB+.08)/2,(a+b)/2,ryS(sx)));
  };
  [-1,1].forEach(sx=>{side(sx);const xs=sx*hw;
    D(g,VM.fw,1.3,.22,xs+sx*.004,yB-.25,zR+1.5,ryS(sx));D(g,v.crest,.62,.27,xs+sx*.004,yB-.28,zWs-.42,ryS(sx));
    dashZ(g,xs,yS+.12,zR+.15,zA2-.5,sx,.28,.08,.04);dashZ(g,xs,yR-.08,zR+.15,zWt-.1,sx,.32,.1,.04);
    B(g,VM.black,.02,yR-yS-.25,.02,xs+sx*.003,(yR+yS)/2-.05,zB);if(sx<0)B(g,VM.black,.02,yR-yS-.25,.02,xs+sx*.003,(yR+yS)/2-.05,zB-1.3);
    B(g,VM.black,.2,.035,.035,xs+sx*.1,yB+.1,zWs-.1);RB(g,VM.black,.2,.32,.1,xs+sx*.22,yB+.26,zWs-.12,.035);D(g,VM.chrome,.17,.27,xs+sx*.22,yB+.26,zWs-.171,Math.PI);
    fender(g,xs-sx*.12,zA1,rT,rT+.06,.25);fender(g,xs-sx*.12,zA2,rT,rT+.06,.25);
    wheel(g,xs-sx*.2,zA1,rT,sx,{w:.85,rimM:VM.alu});wheel(g,xs-sx*.2,zA2,rT,sx,{w:.85,rimM:VM.alu});
    B(g,VM.black,.06,.1,L-1.2,xs-sx*.02,yS+.02,0);
  });
  // Dach mit gerundeten Kanten
  const rs=new THREE.Shape();rs.moveTo(-hw,0);rs.lineTo(-hw,.02);rs.quadraticCurveTo(-hw,.14,-hw+.14,.14);rs.lineTo(hw-.14,.14);rs.quadraticCurveTo(hw,.14,hw,.02);rs.lineTo(hw,0);rs.lineTo(-hw,0);
  const rg=new THREE.ExtrudeGeometry(rs,{depth:zWt-zR-.02,bevelEnabled:false,curveSegments:6});const rm=new THREE.Mesh(rg,VM.red);rm.position.set(0,yR-.04,zR+.03);rm.castShadow=true;g.add(rm);
  // Front: Haube, Scheibe, Maske
  const hd=B(g,VM.red,W-.08,.06,Math.hypot(zF-.12-zWs,yB-yH)+.04,0,(yB+yH)/2,(zF-.12+zWs)/2);hd.rotation.x=Math.atan2(yB-yH,zF-.12-zWs);
  const wl=Math.hypot(zWs-zWt,yR-yB),ws=D(g,VM.glass,W-.16,wl,0,(yB+yR)/2-.03,(zWs+zWt)/2);ws.rotation.x=-Math.atan2(zWs-zWt,yR-yB);
  [-1,1].forEach(sx=>{const a=B(g,VM.red,.07,wl,.08,sx*(hw-.05),(yB+yR)/2-.03,(zWs+zWt)/2-.01);a.rotation.x=-Math.atan2(zWs-zWt,yR-yB)});
  // Dichtrahmen der Frontscheibe
  const wf=new THREE.Group();wf.position.set(0,(yB+yR)/2-.03,(zWs+zWt)/2);wf.rotation.x=ws.rotation.x;g.add(wf);
  B(wf,VM.rubber,W-.12,.04,.025,0,wl/2,0);B(wf,VM.rubber,W-.12,.04,.025,0,-wl/2,0);[-1,1].forEach(sx=>B(wf,VM.rubber,.04,wl,.025,sx*(hw-.08),0,0));D(wf,VM.tint,W-.2,.12,0,wl/2-.08,.004);
  // Bug mit gerundeten Ecken, Grill, gepfeilte Scheinwerfer, zweiteiliger Stoßfänger
  const nose=new THREE.Mesh(prismY(rrect(-hw+.02,hw-.02,zF-.55,zF-.06,.24,.02),yS+.2,yH,.03),VM.red);nose.castShadow=true;g.add(nose);
  RB(g,VM.piano,W-.9,.26,.04,0,.86,zF-.05,.04);D(g,VM.grille,W-.98,.2,0,.86,zF-.028);B(g,VM.chrome,W-.96,.02,.02,0,.94,zF-.026);
  [-1,1].forEach((sx,k)=>{const x=sx*(hw-.27);
    // gepfeilte Scheinwerfereinheit: Projektoren, Tagfahrlicht-Leiste, Blinker, seitlich herumgezogen
    RB(g,VM.black,.44,.15,.12,x+sx*.01,.97,zF-.1,.04);RB(g,VM.black,.06,.13,.34,sx*(hw-.035),.97,zF-.26,.025);
    [-.1,.03].forEach(dx=>{C(g,VM.chrome,.036,.02,x+sx*dx,.98,zF-.04,'z');C(g,v.head,.024,.022,x+sx*dx,.98,zF-.038,'z')});
    B(g,v.head,.36,.014,.01,x,.915,zF-.04);B(g,VM.amber,.08,.05,.01,x+sx*.15,.985,zF-.04);B(g,VM.amber,.012,.05,.14,sx*(hw-.003),.97,zF-.3);
    D(g,VM.lens,.42,.13,x+sx*.01,.97,zF-.033);
    B(g,v.blue[k],.14,.035,.02,sx*.3,.8,zF-.02);
    C(g,VM.chrome,.04,.02,sx*(hw-.28),.45,zF-.002,'z');C(g,v.head,.028,.022,sx*(hw-.28),.45,zF,'z')});
  RB(g,VM.red,W-.02,.2,.22,0,.62,zF-.1,.06);RB(g,VM.black,W-.06,.16,.2,0,.44,zF-.1,.05);D(g,v.plate,.52,.11,0,.62,zF+.012);
  // Heck mit Türen
  B(g,VM.red,W-.04,yR-yS,.05,0,(yR+yS)/2,zR+.025);B(g,VM.black,.02,yR-yS-.15,.02,0,(yR+yS)/2,zR-.004);
  if(t.vroof==='mid')[-1,1].forEach(sx=>D(g,VM.glass,.62,.55,sx*.42,yR-.55,zR-.003,Math.PI));
  [-1,1].forEach((sx,k)=>{B(g,v.tail,.12,.5,.03,sx*(hw-.08),1.0,zR-.01);B(g,v.blue[1-k],.18,.08,.04,sx*(hw-.2),yR-.02,zR+.02);D(g,VM.rearV,.12,1.0,sx*(hw-.2),yS+.75,zR-.006,Math.PI)});
  B(g,VM.grey,W-.02,.2,.14,0,.42,zR-.05);D(g,v.plate,.52,.11,0,.62,zR-.004,Math.PI);D(g,VM.fw,1.0,.18,0,yR-.25,zR-.004,Math.PI);
  // Dach: Lichtbalken, Antennen
  B(g,VM.black,1.3,.08,.3,0,yR+.14,zWt-.25);[-1,1].forEach((sx,k)=>{B(g,v.blue[k],.5,.09,.26,sx*.36,yR+.22,zWt-.25)});B(g,VM.white,.2,.09,.26,0,yR+.22,zWt-.25);
  C(g,VM.black,.008,.45,-.4,yR+.36,zR+.6,'y',1);if(t.vroof==='high'){C(g,VM.black,.008,.8,.4,yR+.52,zR+1.2,'y',1);C(g,VM.black,.05,.05,.4,yR+.14,zR+1.2)}
  // Innenraum
  const yfl=.62;B(g,VM.inDark,W-.1,.04,L-1.3,0,yfl,-.4);
  B(g,VM.dash,W-.14,.32,.4,0,yB-.08,zWs-.25);D(g,VM.cluster,.42,.16,.48,yB+.04,zWs-.452,Math.PI);
  const sw=new THREE.Mesh(new THREE.TorusGeometry(.19,.022,8,24),VM.dash);sw.position.set(.48,yB+.05,zWs-.62);sw.rotation.x=-2.2;g.add(sw);
  seat(g,.48,yfl,zWs-.98,1);seat(g,-.3,yfl,zWs-.98,1);seat(g,-.74,yfl,zWs-.98,1);
  if(t.vroof==='mid'){[-1,0,1].forEach(k=>{seat(g,k*.6,yfl,zWs-1.9,1);seat(g,k*.6,yfl,zWs-2.75,1)})}
  else{B(g,FW.MAT.woodL,W-.3,.04,.7,0,yfl+.72,zR+.9);B(g,VM.grey,W-.3,.7,.05,0,yfl+.36,zR+.6);[-1,1].forEach(s=>{seat(g,s*.45,yfl,zR+1.7,-1);B(g,VM.black,.5,.32,.03,s*.45,yfl+1.1,zR+.6);D(g,VM.screen,.46,.28,s*.45,yfl+1.1,zR+.62)})}
  B(g,v.inLight,.6,.02,.12,0,yR-.06,-.2);const cl=new THREE.Mesh(new THREE.PlaneGeometry(W-.1,L-1.8),VM.inGrey);cl.rotation.x=Math.PI/2;cl.position.set(0,yR-.05,-.45);g.add(cl);
  return{L,W,seat:{x:.48,y:yfl+1.2,z:zWs-1.0}};
}

/* ---------- Gesamtfahrzeug ---------- */
function plateTex(no){return ctex(256,56,(g,w,h)=>{g.fillStyle='#f4f4f2';g.fillRect(0,0,w,h);g.strokeStyle='#111';g.lineWidth=3;g.strokeRect(2,2,w-4,h-4);g.fillStyle='#1f3d99';g.fillRect(4,4,26,h-8);g.fillStyle='#ffcc00';for(let k=0;k<12;k++){const a=k/12*Math.PI*2;g.fillRect(17+Math.cos(a)*7-1,19+Math.sin(a)*7-1,2,2)}g.fillStyle='#fff';g.font='700 13px '+FB;g.textAlign='center';g.fillText('D',17,46);
  const n=town().replace(/[^A-Za-zÄÖÜäöü]/g,'').toUpperCase(),code=(n.slice(0,2)||'FW');g.fillStyle='#111';let fs=40;g.font='700 '+fs+'px '+FC;const s=code+'-FW '+no;while(fs>16&&g.measureText(s).width>w-46){fs-=2;g.font='700 '+fs+'px '+FC}g.textAlign='center';g.textBaseline='middle';g.fillText(s,w/2+14,h/2+2)},false,true)}
const built=[];
function build(id,o={}){
  const t=TYPES[id];if(!t)throw new Error('Unbekannter Fahrzeugtyp '+id);
  const g=new THREE.Group();g.userData.dyn=true;
  const blue=[0,1].map(()=>M('#1238d0',{emissive:'#2a5cff',emissiveIntensity:.05,roughness:.15}));
  const v={id,t,g,blue,head:M('#f4f7fa',{emissive:'#fff6dd',emissiveIntensity:.15,roughness:.1,metalness:.3}),tail:M('#5a0000',{emissive:'#ff1a0a',emissiveIntensity:.3,roughness:.3}),
    led:M('#ffffff',{emissive:'#f2f6ff',emissiveIntensity:0}),inLight:M('#f4f4f0',{emissive:'#fff4e0',emissiveIntensity:.1}),
    call:new THREE.MeshStandardMaterial({map:txt(()=>'Florian '+(o.ort||town())+' '+(o.call||t.callNo),512,64,44,'#ffffff'),transparent:true,roughness:.35}),
    crest:crestFor(o.ort),
    plate:regMat(new THREE.MeshStandardMaterial({map:plateTex(o.plate||String(100+ORDER.indexOf(id)*11)),roughness:.4})),
    shutT:0,shutO:0,flash:0,doors:[],shutters:[],sig:false};
  regMat(v.call);
  if(t.kind==='van'){const r=buildVan(g,t,v);v.L=r.L;v.W=r.W;v.seat=r.seat}
  else{
    const W=t.W,hw=W/2,L=t.L,awd=!!t.awd,lift=awd?.15:0,rT=awd?.56:.52,zF=L/2,zf=zF-.12;
    const cabL={gruppe:3.15,staffel:2.55,trupp:1.95}[t.cab],zr=zf-cabL,zA1=zF-t.fo,zA2=zA1-t.wb;
    const yr=(t.kind==='dlk'?2.86:3.02)+lift;
    const P={L,W,hw,zF,zf,zr,lift,rT,zA1,zA2,yc0:1.0+lift,ybelt:2.0+lift,yr,ywt:yr-.2,twin:!awd,
      zb0:zr-.08,zb1:-L/2,ybb:.6+lift,ybt:t.bodyH+lift};
    cabTruck(g,t,v,P);
    if(t.kind==='dlk')bodyDLK(g,t,v,P);else bodyTruck(g,t,v,P);
    // Räder und Achsen
    [-1,1].forEach(sx=>{const xs=sx*hw;wheel(g,xs-sx*.2,zA1,rT,sx,{w:awd?1.25:1});
      if(awd)wheel(g,xs-sx*.2,zA2,rT,sx,{w:1.25});else{wheel(g,xs-sx*.17,zA2,rT,sx);wheel(g,xs-sx*.5,zA2,rT,sx,{inner:true})}
      B(g,VM.rubber,.52,.42,.02,xs-sx*.32,.36+lift,zA2-rT-.3)});
    chassis(g,t,v,P);
    [zA1,zA2].forEach(z=>{C(g,VM.black,.07,2*hw-.5,0,rT,z,'x');B(g,VM.black,.3,.3,.3,0,rT,z)});
    C(g,VM.aluD,.05,1.2,-.2,.34+lift,zA2+1.2,'z');
    v.L=L;v.W=W;v.seat={x:.55,y:P.yc0+.22+1.2,z:zf-1.12};v.P=P;
  }
  mergeInto(g);
  g.traverse(o=>{if(o.isMesh&&o.material===VM.glass)o.castShadow=false});
  built.push(v);if(FW.VEH.onBuild)FW.VEH.onBuild(v);
  return v;
}
// Animation: Rollläden, Türen, Sondersignal, Drehleiter
function update(v,dt,now){
  const d=v.shutT-v.shutO;v.shutO+=Math.sign(d)*Math.min(Math.abs(d),dt/1.4);
  const o=v.shutO;
  v.shutters.forEach(s=>{const k=1-o*.92;s.m.scale.y=k;if(s.bar)s.bar.position.y=s.y1-(s.y1-s.y0)*k+.05;if(s.step)s.step.rotation.z=-s.sx*Math.PI/2*(1-ss01(o*1.4-.3))});
  v.led.emissiveIntensity=o>.03?2.2:0;
  v.doors.forEach(dr=>{const e=dr.t-dr.o;dr.o+=Math.sign(e)*Math.min(Math.abs(e),dt/.8);dr.pv.rotation.y=(dr.base||0)-dr.sx*1.25*ss01(dr.o)});
  const on=v.flash>0||v.sig;if(v.flash>0)v.flash-=dt;
  if(on){const p=(now%.5)/.5,A=(p<.1)||(p>.18&&p<.28),Bf=(p>.5&&p<.6)||(p>.68&&p<.78);v.blue[0].emissiveIntensity=A?7:.05;v.blue[1].emissiveIntensity=Bf?7:.05;v.head.emissiveIntensity=1.6}
  else{v.blue[0].emissiveIntensity=v.blue[1].emissiveIntensity=.05;v.head.emissiveIntensity=.15}
  v.blueOn=on?(v.blue[0].emissiveIntensity>1||v.blue[1].emissiveIntensity>1):false;
  if(v.dlk){const L=v.dlk;const ap=(k,r)=>{const e=L[k+'T']-L[k];L[k]+=Math.sign(e)*Math.min(Math.abs(e),dt*r)};
    // Reihenfolge: abstützen -> aufrichten -> drehen/ausfahren; Rückweg umgekehrt
    const up=L.elT>0;
    if(up){ap('jk',.5);if(L.jk>.99){ap('el',.25);if(L.el>.3){ap('rot',.18);ap('ext',.12)}}}
    else{ap('ext',.15);ap('rot',.2);if(L.ext<.01&&Math.abs(L.rot)<.01){ap('el',.3);if(L.el<.01)ap('jk',.5)}}
    (v.jacks||[]).forEach(j=>{j.o.position.x=j.sx*(v.W/2-.15+L.jk*.9);j.leg.scale.y=1+L.jk*.7;j.leg.position.y=j.leg.userData.base-L.jk*.17});
    L.turn.rotation.y=L.rot*1.1;L.pivot.rotation.x=-L.el*1.15;L.secs.forEach((s,k)=>s.position.z=L.ext*k*(L.L0-1.2)*.98/4);
    L.basket.position.z=L.L0+.4+L.ext*4*(L.L0-1.2)*.98/4;L.basket.rotation.x=L.el*1.15}
}
const ss01=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
// Räder drehen: Strecke in Metern (rückwärts negativ)
function roll(v,d){(v.g.userData.wh||[]).forEach(w=>{w.rotation.x+=d/w.userData.r})}
function setDoor(v,open,all){v.doors.forEach(d=>{if(all||d.front&&d.sx>0)d.t=open?1:0})}
FW.VEH={TYPES,ORDER,build,update,setDoor,roll,VM,built};
})();
