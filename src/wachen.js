// Feuerwehr-Simulator – Nachbarwachen der Gemeinde
// Stützpunktfeuerwehr Mühlhausen (DLK 23, RW, TLF 3000, ELW 1) und Ortsteilfeuerwehr Oberlinden (MLF, MTF):
// begehbare Fahrzeughallen mit Rolltoren, eigene Fahrzeuge mit Status, Mitalarmierung durch die Leitstelle
// nach Alarm- und Ausrückeordnung, Übernahme, wenn die eigene Wache nicht ausrücken kann, und eigene Einsätze.
'use strict';
(function(){
const FW=window.FW,{bx,pl,fl,col,cyl,MAT,M,txt,esc,acts,scene}=FW,VEH=FW.VEH,AP=FW.alarmPaths,G=()=>FW.G();
const nowM=()=>G().min,rnd=(a,b)=>a+Math.random()*(b-a),pick=a=>a[(Math.random()*a.length)|0];
const BW=5.4,FZ=6,BZ=-8,HD=FZ-BZ,H=6.2;

/* ---------- Stammdaten ---------- */
// side: Lage des Sozialtrakts (-1 westlich, +1 östlich der Halle); km: Entfernung zur Hauptwache
const ST=[
  {id:'mh',ort:'Mühlhausen',art:'Stützpunktfeuerwehr',first:'tlf3000',km:3.2,staerke:34,side:-1,tower:true,aus:[4.5,7.5],rate:1/640,
   units:[['dlk23','30/1','230'],['rw','61/1','261'],['tlf3000','21/1','221'],['elw1','12/1','212']]},
  {id:'ol',ort:'Oberlinden',art:'Ortsteilfeuerwehr',first:'mlf',km:2.4,staerke:19,side:1,aus:[5,9],rate:1/1500,
   units:[['mlf','44/1','344'],['mtf','14/1','314']]}];
// Alarm- und Ausrückeordnung: Sonderfahrzeuge zu Einsätzen der Hauptwache
const AAO={b3:['dlk23','elw1'],vu:['rw'],gas:['elw1']};
// Einsatzarten, bei denen die Ortsteilwehr im eigenen Ortsteil mitalarmiert wird
const LOCAL=['b1','b3','bma','vu','oel','baum','wasser','tuer'];
// Keine Nachbarwehr frei: Die Leitstelle alarmiert eine Wehr aus der Nachbargemeinde
const ls=t=>FW.funk?FW.funk(null,t):FW.toast('Leitstelle: '+t);
function outside(t,pl){const g=G();g.nb.log.unshift({d:FW.day(),c:FW.clock(),ort:'der Nachbargemeinde',sw:t.sw,n:t.n,addr:pl.addr||'',veh:[],txt:'Alle Fahrzeuge der Gemeinde im Einsatz oder nicht besetzt. Übernommen durch eine Feuerwehr der Nachbargemeinde.'});g.nb.log=g.nb.log.slice(0,40);
  ls(t.sw+' '+t.n+': Keine Wehr der Gemeinde verfügbar, eine Feuerwehr der Nachbargemeinde übernimmt')}
// Eigene Einsätze der Nachbarwehren
const OWN=[
  {sw:'B 1',n:'Mülltonnenbrand',u:['tlf3000','mlf'],dur:[25,45],urg:1},
  {sw:'B 1',n:'Flächenbrand, Böschung',u:['tlf3000','mlf'],dur:[40,80],urg:1},
  {sw:'THL 1',n:'Baum auf Fahrbahn',u:['rw','mlf'],dur:[35,60],urg:0},
  {sw:'THL 1',n:'Ölspur',u:['tlf3000','mlf'],dur:[40,70],urg:0},
  {sw:'THL 1',n:'Tragehilfe für den Rettungsdienst',u:['dlk23'],dur:[30,50],urg:1},
  {sw:'THL 2',n:'Verkehrsunfall, auslaufende Betriebsstoffe',u:['rw','mlf'],dur:[45,80],urg:1},
  {sw:'B BMA',n:'Brandmeldeanlage, Täuschungsalarm',u:['tlf3000','mlf'],dur:[20,35],urg:1}];
const STR=['Hauptstraße','Dorfstraße','Am Anger','Kirchweg','Mühlenweg','Lindenstraße','Am Bach','Feldweg'];
const QN={dlk23:3,rw:3,tlf3000:3,elw1:3,mlf:6,mtf:6};

/* ---------- Gebäude ---------- */
function building(st){
  const g=new THREE.Group();FW.world.add(g);const B=(w,h,d,m,x,y,z,o={})=>bx(w,h,d,m,x,y,z,Object.assign({p:g},o));
  const n=st.units.length,cx=st.x,x0=st.x0,x1=st.x1,W=x1-x0,zc=(FZ+BZ)/2;
  fl(W-.3,HD-.3,MAT.hallF,cx,.02,zc,[W/4,HD/4],g);
  fl(W+6,13,MAT.conc,cx,.03,12.5,[(W+6)/4,3.25],g);
  // Außenwände in Klinker, innen verputzt
  B(W,H,.3,MAT.brick,cx,H/2,BZ,{col:true,uv:[W,H*2]});
  [x0,x1].forEach(x=>B(.3,H,HD,MAT.brick,x,H/2,zc,{col:true,uv:[HD,H*2]}));
  for(let i=0;i<=n;i++){const a=i===0?x0:st.gx(i-1)+2.3,b=i===n?x1:st.gx(i)-2.3;B(b-a,H,.3,MAT.brick,(a+b)/2,H/2,FZ,{col:true,uv:[b-a,H*2]})}
  B(W,H-4.6,.3,MAT.brick,cx,4.6+(H-4.6)/2,FZ,{uv:[W,(H-4.6)*2]});
  pl(W-.32,H,MAT.plas,cx,H/2,BZ+.16,0,g);pl(HD-.3,H,MAT.plas,x0+.16,H/2,zc,Math.PI/2,g);pl(HD-.3,H,MAT.plas,x1-.16,H/2,zc,-Math.PI/2,g);
  pl(W-.32,H-4.6,MAT.plas,cx,4.6+(H-4.6)/2,FZ-.16,Math.PI,g);
  pl(W-.32,1.1,MAT.char,cx,.55,BZ+.17,0,g);pl(HD-.3,1.1,MAT.char,x0+.17,.55,zc,Math.PI/2,g);pl(HD-.3,1.1,MAT.char,x1-.17,.55,zc,-Math.PI/2,g);
  // Dach, Decke, Träger, Leuchten
  B(W+.5,.4,HD+.6,MAT.roof,cx,H+.2,zc);B(W+.7,.14,HD+.8,MAT.roofTop,cx,H+.47,zc,{cs:false});
  const ce=new THREE.Mesh(new THREE.PlaneGeometry(W-.3,HD-.3),MAT.plas);ce.rotation.x=Math.PI/2;ce.position.set(cx,H-.01,zc);g.add(ce);
  for(let z=BZ+2;z<FZ-1;z+=4)B(W-.32,.36,.16,MAT.steel,cx,H-.2,z,{cs:false});
  for(let i=0;i<n;i++){const x=st.gx(i);B(.3,.06,3.4,MAT.lamp,x,H-.45,zc,{cs:false});FW.lamp(x,H-.7,zc,1.0,12)}
  // Schriftzug über den Toren
  const sm=FW.regMat(new THREE.MeshStandardMaterial({map:txt('FEUERWEHR '+st.ort.toUpperCase(),1024,128,86,'#fff','#b3121c'),roughness:.5}));
  pl(Math.min(W-1.2,15),1.1,sm,cx,5.4,FZ+.16,0,g);
  // Rolltore mit Schlüsseltastern innen und außen
  st.gates=[];
  for(let i=0;i<n;i++){const x=st.gx(i),ge=new THREE.BoxGeometry(4.6,4.6,.08);ge.translate(0,-2.3,0);
    const m=new THREE.Mesh(ge,MAT.doorM);m.position.set(x,4.6,FZ);m.castShadow=true;m.receiveShadow=true;m.userData.dyn=true;g.add(m);
    B(4.9,.5,.5,MAT.metal,x,4.85,FZ-.45,{cs:false});[-1,1].forEach(s=>B(.1,4.6,.14,MAT.metal,x+s*2.36,2.3,FZ-.18,{cs:false}));
    const d={x,m,open:0,target:0};col(x-2.3,x+2.3,FZ-.1,FZ+.1,{on:()=>d.open<.85});
    [1,-1].forEach(s=>{B(.14,.22,.06,s>0?MAT.metal:MAT.dark,x+2.75,1.4,FZ+s*.19,{cs:false});
      acts.push({x:x+2.75,z:FZ+s*.7,r:1.6,label:()=>'Tor '+(i+1)+' '+st.ort+(d.target?' schließen':' öffnen'),run:()=>{d.target=d.target?0:1}})});
    st.gates.push(d)}
  // Spinde an den Seitenwänden, Bank, Funktisch mit Statusanzeige
  [x0+.45,x1-.45].forEach((x,k)=>{for(let z=BZ+.8;z<FZ-2.4;z+=.62){B(.5,1.9,.58,MAT.locker,x,.95,z);B(.02,1.7,.02,MAT.dark,x+(k?-.26:.26),1.0,z)}});
  B(.4,.45,3,MAT.wood,x0+1.1,.23,FZ-1.4);
  const dx=st.gx(n-1);B(1.6,.05,.7,MAT.woodT,dx,.78,BZ+.55);[-1,1].forEach(s=>B(.05,.76,.6,MAT.char,dx+s*.75,.38,BZ+.55,{cs:false}));B(.22,.12,.3,MAT.dark,dx-.5,.87,BZ+.5);
  col(dx-.8,dx+.8,BZ+.2,BZ+.9,{y1:.8});
  const cv=document.createElement('canvas');cv.width=512;cv.height=256;st.disp={cv,tex:new THREE.CanvasTexture(cv),key:''};st.disp.tex.encoding=THREE.sRGBEncoding;
  pl(1.5,.75,FW.regMat(new THREE.MeshStandardMaterial({map:st.disp.tex,emissive:new THREE.Color(1,1,1),emissiveMap:st.disp.tex,emissiveIntensity:.6,roughness:.4})),dx,1.85,BZ+.215,0,g);
  B(1.6,.85,.05,MAT.dark,dx,1.85,BZ+.18,{cs:false});
  acts.push({x:dx,z:BZ+1.4,r:1.6,label:()=>'Funktisch · Feuerwehr '+st.ort,run:()=>stDlg(st)});
  // Sozialtrakt mit Schulungsraum und Umkleide (nicht begehbar), Eingang mit Vordach
  const aw=st.tower?9:8,ah=st.tower?7:3.8,ax=st.side<0?x0-aw/2-.15:x1+aw/2+.15,az=0;
  B(aw,ah,12,MAT.render,ax,ah/2,az,{col:true,uv:[aw/3,ah/3]});B(aw+.3,.35,12.3,MAT.roofTop,ax,ah+.17,az,{cs:false});B(aw+.04,.5,12.04,MAT.brick,ax,.25,az,{uv:[aw,1],cs:false});
  const wins=(y)=>{for(let k=-1;k<=1;k++){const wx=ax+k*2.6;pl(1.5,1.2,MAT.frame,wx,y,6.07,0,g);pl(1.36,1.06,MAT.winO,wx,y,6.08,0,g)}};
  wins(1.7);if(ah>5)wins(4.9);
  const ex=ax+(st.side<0?-1:1)*(aw/2+.01);for(let k=-1;k<=1;k++){const wz=k*3.2;pl(1.6,1.2,MAT.frame,ex,1.7,wz,st.side<0?-Math.PI/2:Math.PI/2,g);pl(1.46,1.06,MAT.winO,ex+(st.side<0?-.01:.01),1.7,wz,st.side<0?-Math.PI/2:Math.PI/2,g)}
  const doorX=ax-st.side*(aw/2-1.2);pl(1.2,2.3,MAT.glass,doorX,1.15,6.08,0,g);pl(1.36,2.42,MAT.frame,doorX,1.2,6.07,0,g);B(2,.12,1.2,MAT.steel,doorX,2.7,6.6,{cs:false});
  acts.push({x:doorX,z:6.9,r:1.4,label:()=>'Eingang Feuerwehrhaus '+st.ort,run:()=>stDlg(st)});
  if(st.tower){const tx=st.side<0?x1-1.8:x0+1.8,tz=BZ-1.7;B(3.2,15,3.2,MAT.brick,tx,7.5,tz,{col:true,uv:[3.2,30]});B(3.6,.35,3.6,MAT.roofTop,tx,15.17,tz,{cs:false});
    for(let y=4;y<14;y+=3.2){pl(.5,1.4,MAT.winO,tx,y,tz+1.61,0,g)}}
  // Parkplatz der Einsatzkräfte; Fahrzeuge stehen nur dort, wenn die Wehr alarmiert ist
  const px=st.side<0?x1+8:x0-8;fl(12,11,MAT.asph,px,.03,10.5,[3,3],g);for(let k=0;k<5;k++)fl(.12,4.6,MAT.line,px-5+k*2.5,.035,8.4,[1,1],g);
  const cars=new THREE.Group();cars.visible=false;scene.add(cars);st.cars=cars;
  ['#3d4c63','#a7aaad','#6b1f24','#2f3a2f'].forEach((c,k)=>{const x=px-3.75+k*2.5,cm=M(c,{roughness:.3,metalness:.4});
    bx(1.8,.7,4.3,cm,x,.62,8.6,{p:cars,cs:true});bx(1.6,.55,2.2,MAT.glass,x,1.24,8.4,{p:cars});[[1,1.35],[1,-1.35],[-1,1.35],[-1,-1.35]].forEach(([a,b])=>cyl(.32,.22,MAT.tire,x+a*.82,.32,8.6+b,cars,0,Math.PI/2))});
  // Straßenlaternen an der Zufahrt
  [-1,1].forEach(s=>{const lx=cx+s*(W/2+4);cyl(.07,6,MAT.char,lx,3,18.9,g);B(.08,.08,1.2,MAT.char,lx,6,19.45,{cs:false});B(.3,.12,.5,MAT.slamp,lx,5.92,20,{cs:false});col(lx-.1,lx+.1,18.8,19);FW.lamp(lx,5.6,20,1.4,18,'#ffd9a0',true)});
  FW.mergeInto(g);
}

/* ---------- Fahrzeuge ---------- */
const U=[];
function units(st){
  st.u=st.units.map(([id,call,plate],i)=>{const v=VEH.build(id,{call,plate,ort:st.ort}),x=st.gx(i),z=3-v.L/2;
    Object.assign(v,{nb:true,st,nbName:v.t.name+' '+st.ort,call:'Florian '+st.ort+' '+call,fms:2,home:true,crewM:[],gate:st.gates[i],x,z,ph:'home',job:null});
    v.g.position.set(x,0,z);scene.add(v.g);v.g.traverse(o=>{if(o.isMesh)o.receiveShadow=true});
    const hw=v.W/2;col(x-hw-.02,x+hw+.02,z-v.L/2,z+v.L/2,{y0:0,y1:3.4,on:()=>v.home});
    [z+v.L/2+.55,z-v.L/2-.55].forEach(zz=>acts.push({x,z:zz,r:1.5,veh:true,on:()=>v.home,label:()=>v.nbName+' · Fahrzeugdaten',run:()=>vDlg(v)}));
    U.push(v);return v})}
function vDlg(v){const t=v.t;
  FW.dlg(v.nbName+' · '+t.full,`<div class="st ${v.fms===2?'':'warn'}"><i>${v.fms}</i>${esc(FW.FMS[v.fms]||'')}</div>${FW.row('Funkrufname',esc(v.call))}${FW.row('Standort',esc(v.st.art+' '+v.st.ort))}${FW.row('Norm',t.norm)}${FW.row('Besatzung',t.crew)}${FW.row('Löschwasser',t.water)}${FW.row('Feuerlöschpumpe',t.pump)}${FW.row('Antrieb',t.drive+' · '+t.power)}${FW.row('Zulässige Gesamtmasse',t.mass)}<h3>Beladung (Auszug)</h3><ul>${t.load.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul>`,
    [...(v.shutters.length?[{t:v.shutT?'Geräteräume schließen':'Geräteräume öffnen',fn:()=>{v.shutT=v.shutT?0:1}}]:[]),{t:v.flash>0?'Blaulicht aus':'Blaulicht testen',fn:()=>{v.flash=v.flash>0?0:12}},{t:'Schließen',p:true}])}

/* ---------- Zustand und Speichern ---------- */
function initG(g){if(!g.nb)g.nb={log:[],next:{}};ST.forEach(st=>{if(g.nb.next[st.id]==null)g.nb.next[st.id]=g.min+rnd(.3,1)/st.rate})}
function homeAll(){U.forEach(v=>{v.mv=null;v.job=null;v.ph='home';v.home=true;v.fms=2;v.sig=false;v.horn=false;v.run=false;v.crewM=[];v.g.position.set(v.x,0,v.z);v.g.rotation.y=0;v.gate.target=v.gate.open=0});ST.forEach(st=>st.cars.visible=false)}
FW.on('fresh',g=>{initG(g);homeAll()});
FW.on('reset',homeAll);
FW.on('snap',(s,g)=>{s.nb={log:g.nb.log,next:g.nb.next,away:U.map((v,i)=>v.job&&v.ph!=='home'&&v.ph!=='turnout'?{i,sw:v.job.sw,n:v.job.n,dir:v.job.dir,ret:v.job.ret!=null?v.job.ret:nowM()+20}:null).filter(Boolean)}});
FW.on('load',(g,s)=>{homeAll();if(s.nb)g.nb={log:s.nb.log||[],next:s.nb.next||{}};else delete g.nb;initG(g);
  ((s.nb&&s.nb.away)||[]).forEach(a=>{const v=U[a.i];if(!v)return;v.job={k:'own',sw:a.sw,n:a.n,dir:a.dir||1,ret:a.ret,eta:nowM()};v.ph='away';v.home=false;v.fms=a.ret>nowM()?4:1;v.st.cars.visible=true})});

/* ---------- Alarmierung und Fahrt ---------- */
// Fahrzeit (Minuten): im eigenen Ort kurz, sonst über die Hauptwache hinaus
const travel=(v,dist,addr)=>(addr&&addr.includes(v.st.ort)?1.4:Math.max(.5,dist)+v.st.km)/52*60;
function anonCrew(v){const n=QN[v.id]||3,q=[['MA','C','AGT'],['GF','TF','AGT'],['AGT','TF'],['AGT'],['AGT'],[]];
  return Array.from({length:n},(_,k)=>({id:'nb'+v.st.id+k,n:'Feuerwehr '+v.st.ort,q:q[k]||[],exp:60,eins:0,nb:true,paid:false}))}
function alarmUnit(v,job){v.job=job;v.ph='turnout';job.dep=nowM()+rnd(v.st.aus[0],v.st.aus[1]);v.gate.target=1;v.st.cars.visible=true}
function depart(v){const j=v.job;v.ph='out';v.home=false;v.fms=3;v.sig=true;v.horn=!!j.urg;v.run=true;v.crewM=anonCrew(v);v.shutT=0;
  AP.setMove(v,'out',AP.outPath(v,j.dir));j.eta=j.dep+travel(v,j.dist,j.addr);if(j.dur)j.ret=j.eta+j.dur}
// Nach einem Zeitsprung (Arbeiten, Warten am Einsatzort) Fahrzeuge auf den Stand der Uhr bringen
function catchUp(v){const j=v.job;if(!j)return;if(v.ph==='turnout'&&nowM()>=j.dep){depart(v);if(FW.lsWatch)FW.lsWatch()}
  if(v.ph==='out'&&nowM()>=j.eta-1){v.mv=null;v.ph='away';v.sig=false;v.horn=false;v.run=false;if(!v.st.u.some(x=>x.ph==='out'))v.gate.target=0}
  if(v.ph==='away'&&v.fms!==4&&nowM()>=j.eta)v.fms=4}
const etaOf=v=>{const j=v.job;return j?(j.eta!=null?j.eta:j.dep+travel(v,j.dist,j.addr)):null};
function goBack(v){const j=v.job;if(!j)return;if(v.ph==='turnout'){v.job=null;v.ph='home';v.gate.target=0;stCars(v.st);return}
  const tr=travel(v,j.dist||1,j.addr)*.9;if(j.ret==null||j.ret>nowM()+tr)j.ret=nowM()+tr}
function park(v){v.mv=null;v.g.position.set(v.x,0,v.z);v.g.rotation.y=0;v.home=true;v.fms=2;v.ph='home';v.run=false;v.sig=false;v.horn=false;v.crewM=[];v.job=null;
  setTimeout(()=>{if(v.home)v.gate.target=0},6000);stCars(v.st)}
function stCars(st){st.cars.visible=st.u.some(v=>v.ph!=='home')}
function tickUnit(v,dt){const j=v.job;if(!j)return;
  if(v.ph==='turnout'){if(nowM()>=j.dep)depart(v);return}
  if(v.ph==='out'){AP.drive(v,dt);if(v.g.position.z>16&&!v.st.u.some(x=>x!==v&&x.gate===v.gate&&x.mv))v.gate.target=0;
    if(v.mv&&v.mv.done){v.mv=null;v.ph='away';v.sig=false;v.horn=false;v.run=false}return}
  if(v.ph==='away'){if(v.fms!==4&&j.eta!=null&&nowM()>=j.eta)v.fms=4;
    if(j.ret!=null&&nowM()>=j.ret&&!v.st.u.some(x=>x!==v&&(x.ph==='in'||x.ph==='rev'))){v.ph='in';v.fms=1;v.run=true;AP.setMove(v,'in',AP.inPath(v,j.dir))}return}
  if(v.ph==='in'){AP.drive(v,dt);if(Math.abs(v.g.position.x-v.x)<70)v.gate.target=1;if(v.mv.done){AP.setMove(v,'rev',AP.revPath(v,j.dir));v.mv.wait=.8;v.ph='rev'}return}
  if(v.ph==='rev'){AP.drive(v,dt);if(v.mv.done)park(v)}}
const near=(st,r)=>{const P=FW.P;return Math.abs(P.x-st.x)<r&&Math.abs(P.z)<r};
function find(id,pref){const c=U.filter(v=>v.id===id&&v.ph==='home');return c.find(v=>v.st===pref)||c[0]}
function log(st,j,list,txt){const g=G();g.nb.log.unshift({d:FW.day(),c:FW.clock(),ort:st.ort,sw:j.sw,n:j.n,addr:j.addr,veh:list.map(v=>v.t.name),txt});g.nb.log=g.nb.log.slice(0,40)}
// Mitalarmierung zu einem Einsatz der Hauptwache
FW.on('alarm',A=>{const k=A.t.k,req=(AAO[k]||[]).slice(),loc=ST.find(st=>A.addr.includes(st.ort));
  if(loc&&LOCAL.includes(k)&&!req.includes(loc.first))req.unshift(loc.first);
  const got=[],miss=[];req.forEach(id=>{const v=find(id,loc);if(v&&!got.includes(v)){alarmUnit(v,{k:'A',A,sw:A.t.sw,n:A.t.n,addr:A.addr,dist:A.dist,dir:A.dir,urg:!!A.t.urg});got.push(v)}else if(!v)miss.push(VEH.TYPES[id].name)});
  if(got.length)setTimeout(()=>ls('Zum Einsatz '+A.t.sw+' mitalarmiert: '+got.map(v=>v.nbName).join(', ')),6500);
  if(miss.length)setTimeout(()=>ls(miss.join(', ')+' der Nachbarwehren im Einsatz, nicht verfügbar'),8500)});
FW.on('alarmBack',A=>U.forEach(v=>{if(v.job&&v.job.A===A)goBack(v)}));
FW.on('alarmEnd',A=>U.forEach(v=>{if(v.job&&v.job.A===A)goBack(v)}));
// Hauptwache kann nicht ausrücken: Nachbarwehr übernimmt
function take(t,pl,txt){const fire=/^B/.test(t.sw),ids=fire?['tlf3000','mlf']:t.k==='vu'?['rw','mlf','tlf3000']:['mlf','tlf3000','rw'];
  const loc=ST.find(st=>pl.addr&&pl.addr.includes(st.ort));let v=null;for(const id of ids){v=find(id,loc);if(v)break}
  if(!v){outside(t,pl);return null}
  const o=t.o[0],j={k:'take',sw:t.sw,n:t.n,addr:pl.addr,dist:pl.dist||2,dir:Math.random()<.5?-1:1,urg:!!t.urg,dur:Math.round(o.dur*rnd(.9,1.2))};
  alarmUnit(v,j);log(v.st,j,[v],txt);ls(t.sw+' '+t.n+', '+pl.addr+': '+v.nbName+' übernimmt den Einsatz');return v}
FW.on('nbTakeover',(t,pl)=>take(t,pl,'Übernommen für die Feuerwache '+G().name+'.'));
// Eigene Einsätze der Nachbarwehren
function ownAlarm(st){const free=OWN.filter(o=>o.u.some(id=>st.u.some(v=>v.id===id&&v.ph==='home')));if(!free.length)return;
  const o=pick(free),v=st.u.find(x=>o.u.includes(x.id)&&x.ph==='home'),j={k:'own',sw:o.sw,n:o.n,addr:pick(STR)+' '+(1+(Math.random()*40|0))+', '+G().name+'-'+st.ort,dist:rnd(.5,3)-st.km,dir:Math.random()<.5?-1:1,urg:o.urg,dur:Math.round(rnd(o.dur[0],o.dur[1]))};
  alarmUnit(v,j);log(st,j,[v],'Einsatz der Feuerwehr '+st.ort+'.');
  ls('Alarm für Florian '+st.ort+': '+o.sw+' '+o.n+', '+j.addr)}
FW.on('tick',dt=>{const g=G();if(!g.nb)initG(g);
  const k=[0,.5,1,2][FW.S.inc|0];
  ST.forEach(st=>{if(g.min>=g.nb.next[st.id]){if(k)ownAlarm(st);g.nb.next[st.id]=g.min+(k?-Math.log(1-Math.random())/(st.rate*k):720)}});
  U.forEach(v=>tickUnit(v,dt))});
FW.on('worked',()=>U.forEach(catchUp));

/* ---------- Darstellung je Bild ---------- */
FW.on('frame',(dt,now)=>{const cp=FW.cam.position;
  ST.forEach(st=>{st.gates.forEach(d=>{const s=Math.sign(d.target-d.open);d.open=Math.min(1,Math.max(0,d.open+s*dt/5.5));d.m.scale.y=1-d.open*.95});
    const close=Math.abs(cp.x-st.x)<95&&Math.abs(cp.z)<95;
    st.u.forEach(v=>{v.g.visible=v.ph==='away'?false:close||!v.home;if(v.g.visible)VEH.update(v,dt,now)});
    if(close)drawDisp(st)})});
// Fahrende Nachbarfahrzeuge schieben den Spieler beiseite
const prevPush=FW.pushP;
FW.pushP=P=>{prevPush&&prevPush(P);if(P.seat>=0)return;for(const v of U){if(v.home||!v.g.visible)continue;const ry=v.g.rotation.y,c=Math.cos(ry),s=Math.sin(ry),dx=P.x-v.g.position.x,dz=P.z-v.g.position.z;
  let lx=dx*c-dz*s,lz=dx*s+dz*c;const hx=v.W/2+.35,hz=v.L/2+.35;if(Math.abs(lx)>=hx||Math.abs(lz)>=hz)continue;
  if(hx-Math.abs(lx)<hz-Math.abs(lz))lx=Math.sign(lx||1)*hx;else lz=Math.sign(lz||1)*hz;P.x=v.g.position.x+lx*c+lz*s;P.z=v.g.position.z-lx*s+lz*c}};
// Statusanzeige am Funktisch
const FMSC={1:'#2e9e4f',2:'#2e9e4f',3:'#d08a12',4:'#c4361b'};
function drawDisp(st){const key=st.u.map(v=>v.fms+v.ph+(v.job?v.job.sw:'')).join('|')+FW.clock();if(key===st.disp.key)return;st.disp.key=key;
  const g=st.disp.cv.getContext('2d'),j=st.u.map(v=>v.job).find(Boolean);
  g.fillStyle='#0d1014';g.fillRect(0,0,512,256);g.fillStyle=j?'#b3121c':'#1d2a36';g.fillRect(0,0,512,52);g.fillStyle='#fff';g.font='600 28px '+FW.FC;g.textAlign='left';g.fillText('Feuerwehr '+st.ort,16,36);g.textAlign='right';g.fillText(FW.clock(),496,36);
  g.textAlign='left';g.font='22px '+FW.FB;g.fillStyle=j?'#ffcf3a':'#8a939e';g.fillText(j?(j.sw+' · '+j.n).slice(0,40):'Keine laufenden Einsätze',16,84);
  st.u.forEach((v,i)=>{const y=104+i*36;const al=v.ph==='turnout';g.fillStyle=al?'#d08a12':FMSC[v.fms]||'#6b7480';g.fillRect(16,y,34,30);g.fillStyle='#fff';g.font='700 24px '+FW.FC;g.textAlign='center';g.fillText(String(v.fms),33,y+24);g.textAlign='left';g.font='22px '+FW.FB;g.fillText(v.t.name+' · '+(al?'Alarmiert, Besatzung rückt an':FW.FMS[v.fms]||''),62,y+23)});
  st.disp.tex.needsUpdate=true}

/* ---------- Schnittstellen für Alarmierung, Ton und Anzeige ---------- */
FW.nbVeh=()=>U;
FW.nbOnScene=m=>{const A=FW.alarm.get();return U.filter(v=>v.job&&v.job.k==='A'&&v.job.A===A&&(v.ph==='out'||v.ph==='away')&&v.job.eta!=null&&v.job.eta<=m+4)};
const mine=()=>{const A=FW.alarm.get();return A?U.filter(v=>v.job&&v.job.A===A):[]};
FW.nbHud=()=>mine().map(v=>' · '+esc(v.nbName)+' '+(v.ph==='turnout'?'alarmiert':'Status '+v.fms)).join('');
FW.nbAM=(g,x,y)=>{const L=mine();if(!L.length)return;g.fillStyle='#ffcf8a';g.font='22px '+FW.FB;let s='Nachbarwehr: '+L.map(v=>v.nbName+' ('+(v.ph==='turnout'?'alarmiert':v.fms)+')').join(', ');while(g.measureText(s).width>570&&s.length>12)s=s.slice(0,-2);g.fillText(s,x,y)};
const z0=FW.zoneAt;FW.zoneAt=(x,z,y)=>{const r=z0(x,z,y);if(r)return r;const st=ST.find(s=>x>=s.x0&&x<=s.x1&&z>=BZ&&z<=FZ);return st?['Fahrzeughalle '+st.ort,st.x0,st.x1,BZ,FZ,0]:null};

/* ---------- Wachenbuch: alle Wachen der Gemeinde ---------- */
function stBody(st){const w=G().nb.log.filter(r=>r.ort===st.ort&&r.d>FW.day()-7).length;
  return`${FW.row('Standort',esc(G().name+'-'+st.ort)+', '+String(st.km).replace('.',',')+' km von der Hauptwache')}${FW.row('Aktive Einsatzkräfte',st.staerke)}${FW.row('Einsätze in den letzten 7 Tagen',w)}
  ${st.u.map(v=>`<div class="st ${v.fms===2&&v.ph==='home'?'':'warn'}"><i>${v.fms}</i>${esc(v.t.name)} · ${esc(v.call)} · ${esc(v.ph==='turnout'?'Alarmiert, Besatzung rückt an':FW.FMS[v.fms]||'')}${v.job&&v.ph!=='home'?' · '+esc(v.job.sw+' '+v.job.n):''}</div>`).join('')}`}
function stDlg(st){FW.dlg(st.art+' '+st.ort,stBody(st),[{t:'Schließen',p:true}])}
function goTo(x,label){const P=FW.P;if(FW.alarmActive()){FW.toast('Während eines Einsatzes nicht möglich');return}if(P.seat>=0){FW.toast('Erst aussteigen');return}
  const d=Math.abs(P.x-x)/1000,min=Math.max(3,Math.round(d/40*60+2));FW.resume();
  FW.fade(()=>{Object.assign(P,{x,z:14,y:0,vy:0,yaw:0,pitch:-.05});P.eyeY=1.68;FW.work(min);FW.toast(label+' · Fahrzeit '+min+' Minuten')})}
FW.bookTab('wachen','Wachen',()=>{const g=G(),V=FW.V,there=ST.find(s=>Math.abs(FW.P.x-s.x)<40);
  return`<p>Die Gemeinde unterhält drei Feuerwehrhäuser. Die Leitstelle alarmiert nach der Alarm- und Ausrückeordnung: Drehleiter, Rüstwagen und Einsatzleitwagen kommen von der Stützpunktfeuerwehr Mühlhausen, bei Einsätzen in einem Ortsteil wird die örtliche Feuerwehr mitalarmiert. Kann die Hauptwache nicht ausrücken, übernimmt eine Nachbarwehr.</p>
  <div class="vc"><h3>Feuerwache ${esc(g.name)} · Hauptwache</h3>${V.map(v=>`<div class="st ${v.home&&!v.need?'':'warn'}"><i>${v.fms}</i>${esc(v.t.name)} · Florian ${esc(g.name)} ${esc(v.f.call)} · ${esc(FW.FMS[v.fms]||'')}</div>`).join('')}
  ${FW.row('Einsatzkräfte',g.crew?g.crew.m.length:'–')}${there?`<div class="btns"><button class="b" data-nbgo="main">Zur Hauptwache fahren</button></div>`:''}</div>
  ${ST.map(st=>`<div class="vc"><h3>${esc(st.art)} ${esc(st.ort)}</h3>${stBody(st)}${there===st?'':`<div class="btns"><button class="b" data-nbgo="${st.id}">Hinfahren</button></div>`}</div>`).join('')}
  <h3>Einsätze der Nachbarwehren</h3>${g.nb.log.length?g.nb.log.slice(0,15).map(r=>`<div class="vc"><h3>${esc(r.sw)} · ${esc(r.n)}</h3><div class="note">Tag ${r.d}, ${r.c} Uhr · Feuerwehr ${esc(r.ort)} · ${esc(r.addr)}</div><div class="note">${r.veh.length?esc(r.veh.join(', '))+' · ':''}${esc(r.txt)}</div></div>`).join(''):'<p>Noch keine Einsätze der Nachbarwehren.</p>'}`},
  b=>{const id=b.dataset.nbgo;if(!id)return;if(id==='main')goTo(2,'Feuerwache '+G().name);else{const st=ST.find(s=>s.id===id);goTo(st.x,'Feuerwehrhaus '+st.ort)}});

/* ---------- Aufbau ---------- */
ST.forEach(st=>{st.x=FW.SITES[st.id];const n=st.units.length;st.x0=st.x-n*BW/2-.3;st.x1=st.x+n*BW/2+.3;st.gx=i=>st.x+(i-(n-1)/2)*BW;building(st);units(st)});
initG(G());
FW.nb={ST,U,take,etaOf,crewFor:anonCrew,
  free:()=>U.filter(v=>v.ph==='home'),
  // Dauer bis zum Eintreffen (Minuten): mittlere Ausrückzeit und Fahrt
  eta:(v,dist,addr)=>(v.st.aus[0]+v.st.aus[1])/2+travel(v,dist,addr),
  request:(v,A)=>{alarmUnit(v,{k:'A',A,sw:A.t.sw,n:A.t.n,addr:A.addr,dist:A.dist,dir:A.dir,urg:!!A.t.urg,nach:true});return etaOf(v)}};
})();
