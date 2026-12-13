// Feuerwehr-Simulator – Personal (Phase 4)
// Mitglieder mit Dienstgrad, Qualifikationen und Verfügbarkeit, Wegenetz durch die Wache,
// Figuren mit Tagesablauf: hauptamtliche Gerätewarte arbeiten selbstständig, Ehrenamtliche
// kommen zum Übungsdienst und bei Alarm über den Parkplatz in die Wache.
'use strict';
(function(){
const FW=window.FW,{$,esc,MAT,M,col,acts,clamp}=FW,PE=FW.PEOPLE,EG=3.4;
FW.alarmActive=FW.alarmActive||(()=>false);

/* ---------- Mitglieder ---------- */
const FN_M=['Andreas','Michael','Thomas','Stefan','Christian','Markus','Tobias','Florian','Matthias','Daniel','Sebastian','Jonas','Lukas','Felix','Maximilian','Johannes','Simon','Patrick','Benedikt','Kevin','Martin','Dominik'];
const FN_F=['Anna','Julia','Laura','Katharina','Sarah','Lisa','Miriam','Sabine','Theresa','Lena','Franziska','Carina'];
const LN=['Müller','Schmidt','Schneider','Fischer','Weber','Meyer','Wagner','Becker','Hofmann','Schäfer','Koch','Bauer','Richter','Klein','Wolf','Schröder','Neumann','Schwarz','Zimmermann','Braun','Hartmann','Lange','Krause','Lehmann','Huber','Kaiser','Fuchs','Scholz','Engel','Vogel','Seidel','Brandt'];
const QN={AGT:'Atemschutzgeräteträger',MA:'Maschinist',C:'Führerschein C',TF:'Truppführer',GF:'Gruppenführer'};
const COURSE={AGT:{d:4,c:0,req:[]},C:{d:12,c:2800,req:[]},MA:{d:5,c:0,req:['C']},TF:{d:8,c:0,req:['AGT']},GF:{d:10,c:0,req:['TF']}};
function rank(q){return q.includes('GF')?'Hauptlöschmeister':q.includes('TF')?'Löschmeister':q.includes('MA')?'Hauptfeuerwehrmann':q.includes('AGT')?'Oberfeuerwehrmann':'Feuerwehrmann'}
function rankF(r,f){return f?r.replace('mann','frau').replace('meister','meisterin'):r}
function freshCrew(){let s=1234;const r=()=>(s=(s*16807)%2147483647)/2147483647;const m=[];const used=new Set();
  const mk=(paid,q)=>{const f=!paid&&r()<.28;let n;do{n=(f?FN_F:FN_M)[r()*(f?FN_F:FN_M).length|0]+' '+LN[r()*LN.length|0]}while(used.has(n));used.add(n);
    return{id:m.length,n,f,paid,q,eins:0,exp:Math.round(r()*40),day:paid?1:+(.15+r()*.45).toFixed(2),off:paid?1:+(.55+r()*.35).toFixed(2),eta:paid?0:+(3+r()*6).toFixed(1),course:null,
      look:{skin:r()*6|0,hair:r()*8|0,bald:!f&&r()<.15,scale:f?.95+r()*.04:.98+r()*.06}}};
  m.push(mk(true,['AGT','MA','C','TF']),mk(true,['AGT','MA','C']));
  const Q=[['AGT','MA','C','TF','GF'],['AGT','TF','GF'],['AGT','MA','C','TF','GF'],['AGT','MA','C'],['AGT','MA','C'],['AGT','MA','C'],['AGT','TF'],['AGT','TF'],['AGT','TF'],['AGT','C'],['AGT'],['AGT'],['AGT'],['AGT'],['AGT'],['AGT'],['C'],['MA','C'],[],[],[],['AGT'],['AGT','TF'],['AGT'],[],['AGT']];
  Q.forEach(q=>m.push(mk(false,q.slice())));m.forEach(x=>x.r=rankF(rank(x.q),x.f));return{m,cars:0}}
FW.on('fresh',G=>{G.crew=freshCrew()});
if(!FW.G().crew)FW.G().crew=freshCrew();
FW.on('load',(G,s)=>{if(s.crew&&s.crew.m)G.crew=s.crew;if(!G.crew)G.crew=freshCrew();agents.slice().forEach(despawn);busy.clear()});
FW.on('snap',(s,G)=>{s.crew=G.crew});
const G=()=>FW.G(),mem=()=>G().crew.m;
const has=(m,q)=>m.q.includes(q);
const isWorkday=()=>((FW.day()-1)%7)<5;
const hm=()=>((G().min%1440)+1440)%1440;
const onCourse=m=>m.course&&FW.day()<m.course.until;

/* ---------- Wegenetz ---------- */
const N={
  h_fw:[-4.5,4.5],h_f1:[2,4.5],h_f2:[10,4.5],h_fe:[16.2,4.5],h_w:[-4.5,-3],h_m1:[2,-3],h_m2:[10,-3],h_e:[16.2,-3],
  h_bw:[-4.5,-11.5],h_bas:[-3,-11.5],h_b1:[2,-11.5],h_bsp:[3,-11.5],h_bws:[9,-11.5],h_b2:[10,-11.5],h_bla:[15,-11.5],h_be:[16.2,-11.5],
  t_as:[-3,-12.9],t_sp:[3,-12.9],t_ws:[9,-12.9],t_la:[15,-12.9],
  as_d:[-3,-15.3],as_m:[-3,-18.3],sp_d:[3,-15.3],sp_m:[2.6,-18],sp_t:[3,-21.1],tw:[3,-23.2],ws_d:[9,-15.3],ws_m:[9,-19.3],la_d:[15,-15.3],la_m:[15,-17],
  vg_e:[-7,-3],vg_m:[-9,-3],vg_w:[-11,-3],wb_d:[-9,-5],wb_m:[-8.6,-8.6],
  fl_0:[-14,-8.3],fl_u:[-14,-6.5],fl_m:[-14,-3],fl_h:[-14,-1.5],fl_a:[-14,1],fl_d:[-14,3.5],fl_s:[-14,4.7],
  au_d:[-11.1,1],au_m:[-9,.4],au_s:[-8.3,4.3],um_d:[-17,-6.5],um_m:[-18.4,-9],sh_d:[-17,-1.5],sd_d:[-17,3.5],
  ent_o:[-14,7.6],ent_p:[-14,12.4],pk2:[-24,12.6],pk:[-30.5,12.9],sw:[-14,19.6],
  s1:[-15.3,-8.75],s2:[-15.3,-11.85,1.7],s3:[-14,-12.9,1.7],s4:[-12.7,-11.85,1.7],s5:[-12.7,-8.75,EG],
  o_m:[-14,-7.6,EG],o_a:[-14,-6.5,EG],o_b:[-14,-4.5,EG],o_c:[-14,-1,EG],o_d:[-14,4.5,EG],
  rr_d:[-17,-6.5,EG],rr_m:[-18.5,-9,EG],kk_d:[-17,-1,EG],wl_d:[-11,-7.5,EG],wl_m:[-9.6,-10.2,EG],sr_d:[-11,-4.5,EG],sr_m:[-9,-1.6,EG],sr_e:[-11,4.5,EG],
};
const E='h_fw-h_f1 h_f1-h_f2 h_f2-h_fe h_fw-h_w h_w-h_bw h_f1-h_m1 h_m1-h_b1 h_f2-h_m2 h_m2-h_b2 h_fe-h_e h_e-h_be h_bw-h_bas h_bas-h_b1 h_b1-h_bsp h_bsp-h_bws h_bws-h_b2 h_b2-h_bla h_bla-h_be '+
  'h_bas-t_as h_bsp-t_sp h_bws-t_ws h_bla-t_la t_as-as_d as_d-as_m t_sp-sp_d sp_d-sp_m sp_m-sp_t sp_t-tw t_ws-ws_d ws_d-ws_m t_la-la_d la_d-la_m '+
  'h_w-vg_e vg_e-vg_m vg_m-vg_w vg_m-wb_d wb_d-wb_m vg_w-fl_m fl_0-fl_u fl_u-fl_m fl_m-fl_h fl_h-fl_a fl_a-fl_d fl_d-fl_s fl_s-ent_o ent_o-ent_p ent_p-pk2 pk2-pk ent_p-sw '+
  'fl_a-au_d au_d-au_m au_m-au_s fl_u-um_d um_d-um_m fl_h-sh_d fl_d-sd_d fl_0-s1 s1-s2 s2-s3 s3-s4 s4-s5 s5-o_m o_m-o_a o_a-o_b o_b-o_c o_c-o_d '+
  'o_a-rr_d rr_d-rr_m o_c-kk_d o_m-wl_d wl_d-wl_m o_b-sr_d sr_d-sr_m o_d-sr_e sr_e-sr_m';
const ADJ={};for(const k in N){N[k]=[N[k][0],N[k][1],N[k][2]||0];ADJ[k]=[]}
E.split(' ').forEach(e=>{const[a,b]=e.split('-');const d=Math.hypot(N[a][0]-N[b][0],N[a][1]-N[b][1],(N[a][2]-N[b][2])*2);ADJ[a].push([b,d]);ADJ[b].push([a,d])});
function route(a,b){if(a===b)return[a];const D={[a]:0},prev={},Q=new Set(Object.keys(N));
  while(Q.size){let u=null,bd=1e9;for(const k of Q)if((D[k]??1e9)<bd){bd=D[k];u=k}if(u===null||u===b)break;Q.delete(u);for(const[v,w]of ADJ[u]){const nd=bd+w;if(nd<(D[v]??1e9)){D[v]=nd;prev[v]=u}}}
  if(!(b in prev))return null;const p=[b];while(p[0]!==a)p.unshift(prev[p[0]]);return p}
// Arbeits- und Aufenthaltsorte: [knoten, x, z, y, blickrichtung, haltung]
const SPOT={
  kaffee:['au_m',-11,-.9,0,Math.PI,'work'],tisch1:['au_m',-10.3,1.45,0,0,'sit'],tisch2:['au_m',-9.4,3.35,0,Math.PI,'sit'],tisch3:['au_m',-8.5,1.45,0,0,'sit'],tisch4:['au_m',-10.3,3.35,0,Math.PI,'sit'],sofa:['au_s',-7.4,5.25,0,Math.PI,'sit'],
  buero:['wb_m',-9,-12.05,0,Math.PI,'sit'],funk:['wb_d',-10.6,-5.62,0,0,'sit'],monitor:['wb_m',-6.9,-9,0,Math.PI/2,'idle'],
  pruef:['as_m',-3,-20.55,0,Math.PI,'work'],komp:['as_d',-5.2,-15.95,0,0,'work'],wasch:['sp_m',1.45,-19.2,0,-Math.PI/2,'work'],turm:['tw',3,-23.3,0,Math.PI,'work'],
  bank:['ws_m',9.2,-20.55,0,Math.PI,'work'],lager:['la_m',15.6,-17.6,0,Math.PI/2,'work'],spind:['um_m',-20.9,-9,0,-Math.PI/2,'work'],
  wleit:['wl_m',-9,-11.8,EG,Math.PI,'sit'],
};
const dist2=(a,x,z)=>(a[0]-x)**2+(a[1]-z)**2;
function nearNode(x,z,y){let b=null,bd=1e9;for(const k in N){const n=N[k];if(Math.abs(n[2]-y)>1)continue;const d=dist2(n,x,z);if(d<bd){bd=d;b=k}}return b}

/* ---------- Autos der Ehrenamtlichen ---------- */
const SLOTS=[[-32.5,10.5],[-26.9,10.5],[-38.1,15.4],[-35.3,15.4],[-32.5,15.4],[-29.7,15.4],[-26.9,15.4]].map(([x,z],i)=>{
  const g=new THREE.Group();g.position.set(x,0,z);g.rotation.y=i<2?0:Math.PI;g.visible=false;g.userData.dyn=true;FW.scene.add(g);
  const c=['#5b6470','#2d3e5c','#8a1d22','#d9d9d4','#2f4a35','#1c1c1c','#7a6a52'][i];
  FW.bx(1.8,.7,4.3,M(c,{roughness:.3,metalness:.5}),0,.62,0,{p:g});FW.bx(1.62,.55,2.2,MAT.glass,0,1.24,-.2,{p:g});
  [[1,1.35],[1,-1.35],[-1,1.35],[-1,-1.35]].forEach(([a,b])=>FW.cyl(.32,.22,MAT.tire,a*.82,.32,b,g,0,Math.PI/2));
  FW.mergeInto(g);const s={x,z,g,used:null};col(x-.95,x+.95,z-2.2,z+2.2,{on:()=>!!s.used});return s});

/* ---------- Figuren ---------- */
const agents=[];
function spawn(m,at,opt={}){let a=agents.find(x=>x.m===m);if(a)return a;
  const n=N[at];const p=PE.create(m.look);a={m,p,x:n[0],z:n[1],y:n[2],h:0,node:at,path:[],cb:null,mode:'idle',until:0,task:null,role:opt.role||'',veh:null,car:null,spot:null,speed:1.4};
  if(opt.car){const s=SLOTS.find(s=>!s.used);if(s){s.used=m.id;s.g.visible=true;a.car=s;a.x=s.x+1.3;a.z=s.z}}
  agents.push(a);acts.push(a.act={dist:P=>{const d=Math.hypot(P.x-a.x,P.z-a.z);return[d,a.x,a.z]},get y(){return a.y},r:1.6,on:()=>a.p.visible&&!a.veh,label:()=>'Ansprechen · '+m.n,run:()=>talk(a)});
  return a}
function despawn(a){const i=agents.indexOf(a);if(i<0)return;agents.splice(i,1);PE.remove(a.p);const k=acts.indexOf(a.act);if(k>=0)acts.splice(k,1);if(a.car){a.car.used=null;a.car.g.visible=false}}
// Weg zu einem Knoten, optional weiter zu einem Punkt [x,z,y]
function go(a,node,pt,cb,run=false){const r=route(a.node||nearNode(a.x,a.z,a.y),node);a.path=(r||[node]).map(k=>N[k]);if(pt)a.path.push(pt);a.node=node;a.cb=cb||null;a.mode=run?'run':'walk';a.speed=run?3.6:1.4;a.spot=null}
function goSpot(a,k,cb,run){const s=SPOT[k];go(a,s[0],[s[1],s[2],s[3]],()=>{a.h=s[4];a.mode=s[5];a.spot=k;cb&&cb()},run)}
function stepAgent(a,dt){
  if(a.path.length){const t=a.path[0],dx=t[0]-a.x,dz=t[1]-a.z,d=Math.hypot(dx,dz),st=a.speed*dt;
    if(d<=st||d<.02){a.x=t[0];a.z=t[1];a.y=t[2];a.path.shift();if(!a.path.length){a.mode='idle';const cb=a.cb;a.cb=null;cb&&cb()}}
    else{const k=st/d,dy=t[2]-a.y;a.x+=dx*k;a.z+=dz*k;a.y+=dy*Math.min(1,k);const th=Math.atan2(dx,dz);let e=th-a.h;e=Math.atan2(Math.sin(e),Math.cos(e));a.h+=e*Math.min(1,dt*9)}}
  const p=a.p;p.visible=!a.veh;p.root.position.set(a.x,a.y,a.z);p.root.rotation.y=a.h;
  if(a.mode==='sit'){const f=Math.sin(a.h),c=Math.cos(a.h);p.root.position.x-=f*.12;p.root.position.z-=c*.12}
  PE.animate(p,a.mode,dt,1);
}

/* ---------- Gerätewarte: Tagesablauf und Aufgaben ---------- */
const busy=new Set();
function pickTask(a){const t=G().tech,ops=FW.ops;
  const V=FW.V,need=V.find(v=>v.home&&v.need&&!busy.has('rs'+v.bay));
  if(need)return{k:'rs'+need.bay,spot:null,veh:need,min:20,label:'Fahrzeug '+need.t.name+' nachrüsten',run:()=>ops.restock(need)};
  if(t.pa.chk>0&&!busy.has('pa'))return{k:'pa',spot:'pruef',min:25,label:'Pressluftatmer prüfen',run:()=>ops.paCheck()};
  if(t.fl.empty>0&&!t.comp.on&&!busy.has('fl'))return{k:'fl',spot:'komp',min:3,label:'Kompressor starten',run:()=>ops.fillStart()};
  if(t.hose.dirty>0&&!(t.hose.wet&&G().min<t.hose.wetAt)&&!busy.has('ws'))return{k:'ws',spot:'wasch',min:40,label:'Schläuche waschen',run:()=>ops.wash()};
  if(t.hose.wet>0&&G().min>=t.hose.wetAt&&!busy.has('dr'))return{k:'dr',spot:'turm',min:15,label:'Schläuche abnehmen',run:()=>ops.takeDry()};
  const due=FW.DEV.find(([id])=>G().dev[id]<=FW.day()&&!busy.has('dv'+id));
  if(due)return{k:'dv'+due[0],spot:'bank',min:30,label:due[1]+' warten',run:()=>ops.maint(due[0])};
  return null}
const IDLE=['kaffee','buero','funk','monitor','bank','lager','tisch1','sofa'];
function brainPaid(a,now){
  if(a.busyT)return;const m=hm(),work=isWorkday()&&m>=420&&m<960;
  if(!work){if(a.task){busy.delete(a.task.k);a.task=null}if(a.role!=='home'){a.role='home';go(a,'pk',null,()=>despawn(a))}return}
  if(a.path.length)return;
  if(a.task){if(G().min>=a.until){const t=a.task;a.task=null;busy.delete(t.k);const ok=t.run();if(t.veh)t.veh.shutT=0;
    const P=FW.P;if(ok!==false&&Math.hypot(P.x-a.x,P.z-a.z)<14&&Math.abs(P.y-a.y)<2)FW.toast(a.m.n+': '+t.label+' erledigt');FW.hudUpd()}return}
  if(m>=720&&m<750&&a.spot!=='tisch'+(a.m.id+1)){goSpot(a,'tisch'+(a.m.id+1));a.until=G().min+30;return}
  if(G().min<a.until)return;
  const t=pickTask(a);
  if(t){busy.add(t.k);a.task=t;a.until=1e12;
    const start=()=>{a.until=G().min+t.min};
    if(t.veh){const v=t.veh;go(a,['h_m1','h_m2','h_e'][v.bay],[v.x+v.W/2+.55,v.z-v.L*.18,0],()=>{a.h=-Math.PI/2;a.mode='work';v.shutT=1;start()})}
    else goSpot(a,t.spot,start);return}
  const k=IDLE[(Math.random()*IDLE.length)|0];goSpot(a,k);a.until=G().min+15+Math.random()*30}

/* ---------- Übungsdienst (Mittwoch 19 bis 21 Uhr) ---------- */
const FORM=[];for(let r=0;r<3;r++)for(let c=0;c<7;c++)FORM.push([1+c*1.4,-8.4-r*1.3]);
function trainingNow(){const m=hm();return((FW.day()-1)%7)===2&&m>=1110&&m<1265}
let trainDone=-1;
function brainTrain(a){
  const m=hm();if(a.path.length||a.busyT)return;
  if(!trainingNow()||m>=1250){if(a.role!=='leave'){a.role='leave';dress(a,'dienst',()=>go(a,'pk',a.car?[a.car.x+1.3,a.car.z,0]:null,()=>despawn(a)))}return}
  if(a.p.outfit!=='einsatz'){dress(a,'einsatz');return}
  if(G().min<a.until)return;
  const i=a.slot??(a.slot=agents.filter(x=>x.role==='train').indexOf(a));
  if(m<1150||Math.random()<.4){const f=FORM[i%FORM.length];go(a,'h_b1',[f[0],f[1],0],()=>{a.h=0;a.mode='idle'});a.until=G().min+20}
  else{const v=FW.V[i%3];if(!v.home){a.until=G().min+5;return}const sx=i%2?1:-1;go(a,sx>0?['h_m1','h_m2','h_e'][v.bay]:['h_w','h_m1','h_m2'][v.bay],[v.x+sx*(v.W/2+.6),v.z-1+((i*.7)%3),0],()=>{a.h=-sx*Math.PI/2;a.mode='work'});a.until=G().min+25;v.shutT=1}
}
function trainingTick(){
  const m=hm(),d=FW.day();
  if(((d-1)%7)===2&&m>=1110&&m<1140&&trainDone!==d*10){trainDone=d*10;
    mem().filter(x=>!x.paid&&!onCourse(x)&&!agents.some(a=>a.m===x)&&Math.random()<x.off).slice(0,18).forEach((x,i)=>setTimeout(()=>{if(FW.state()==='menu')return;const a=spawn(x,'pk',{role:'train',car:i<7});a.role='train';a.until=0;go(a,'ent_p')},400+i*700));
    FW.toast('Übungsdienst: Die Ehrenamtlichen treffen in der Wache ein')}
  if(((d-1)%7)===2&&m>=1250&&trainDone===d*10){trainDone=d*10+1;const t=G().tech,k=Math.min(4,t.hose.ok);t.hose.ok-=k;t.hose.dirty+=k;
    mem().forEach(x=>{if(agents.some(a=>a.m===x&&a.role==='train'))x.exp++});FW.V.forEach(v=>v.shutT=0);FW.toast('Übungsdienst beendet · '+k+' Schläuche zur Schlauchpflege')}
}

/* ---------- Umziehen ---------- */
// Zu den Haken in der Halle, Kleidung wechseln
function dress(a,o,cb,run){if(a.p.outfit===o){cb&&cb();return}const z=-10.4+((a.m.id*5)%18)*.62;
  go(a,'h_e',[16.5,z,0],()=>{a.h=Math.PI/2;a.mode='work';a.busyT=true;setTimeout(()=>{PE.setOutfit(a.p,o);a.busyT=false;cb&&cb()},run?2600:3800)},run)}

/* ---------- Alarm: Ausrücken und Rückkehr ---------- */
// Wer kommt? Anwesende sofort, Ehrenamtliche nach Verfügbarkeit mit Anfahrtszeit (Spielminuten)
function responders(){const m=hm(),day=isWorkday()&&m>=420&&m<1020;
  return mem().filter(x=>!onCourse(x)).map(x=>{const here=agents.find(a=>a.m===x&&a.p.visible&&!a.veh&&a.role!=='leave'&&a.role!=='home');
    if(here)return{m:x,eta:0,a:here};if(x.paid)return null;const pr=day?x.day:x.off;if(Math.random()>pr)return null;
    return{m:x,eta:x.eta*(.8+Math.random()*.5)*(m<360||m>=1320?1.25:1)}}).filter(Boolean)}
// Figur zum Fahrzeug schicken; board(): Ankunft an der Tür
function toVehicle(a,v,board){a.role='alarm';a.task&&busy.delete(a.task.k);a.task=null;a.busyT=false;
  dress(a,'einsatz',()=>{const sx=a.m.id%2?1:-1,lane=sx>0?['h_m1','h_m2','h_e'][v.bay]:['h_w','h_m1','h_m2'][v.bay];
    go(a,lane,[v.x+sx*(v.W/2+.5),v.z+v.seat.z-(a.m.id%3)*.9,0],()=>{a.veh=v;board(a)},true)},true)}
function arrive(r,assign){const a=spawn(r.m,'pk',{role:'alarm',car:true});a.role='alarm';go(a,'ent_p',null,()=>assign(a),true)}
// Rückkehr: Besatzung steigt aus, legt Einsatzkleidung ab; Ehrenamtliche fahren nach Hause
function unload(v,list){list.forEach((m,i)=>{let a=agents.find(x=>x.m===m);if(!a)a=spawn(m,'h_m1',{});a.veh=null;const sx=i%2?1:-1;
  a.x=v.x+sx*(v.W/2+.5);a.z=v.z+v.seat.z-(i%3)*.9;a.y=0;a.node=null;a.path=[];a.role='back';a.until=0;
  setTimeout(()=>dress(a,'dienst',()=>{if(m.paid){a.role='';a.until=0}else go(a,'pk',a.car?[a.car.x+1.3,a.car.z,0]:null,()=>despawn(a))}),400+i*500)})}
// Reserve: wer zu spät kommt, wartet in der Halle
function standby(a,i){a.role='alarm';dress(a,'einsatz',()=>go(a,'h_b1',[-1.5+i*.85,-12.7,0],()=>{a.h=0;a.mode='idle'}),true)}
function standbyEnd(){agents.filter(a=>a.role==='alarm'&&!a.veh).forEach(a=>{a.role='back';dress(a,'dienst',()=>{if(a.m.paid){a.role=''}else go(a,'pk',a.car?[a.car.x+1.3,a.car.z,0]:null,()=>despawn(a))})})}

/* ---------- Ansprechen ---------- */
function talk(a){const m=a.m,t=a.task;
  const info=`<div class="st"><i>${m.paid?'H':'E'}</i>${m.paid?'Hauptamtlicher Gerätewart':'Ehrenamtliche Einsatzkraft'}</div>${FW.row('Dienstgrad',m.r)}${FW.row('Qualifikationen',m.q.map(q=>QN[q]).join(', ')||'Grundausbildung')}${FW.row('Einsätze',m.eins)}${FW.row('Tätigkeit',a.veh?'Im Fahrzeug':t?t.label:a.role==='train'?'Übungsdienst':a.role==='alarm'?'Alarm':'Bereitschaft')}`;
  const btn=[];
  if(m.paid&&a.role!=='alarm'){
    btn.push({t:'Freie Aufgabe wählen lassen',fn:()=>{a.until=0;FW.toast(m.n+': „Ich schaue, was ansteht.“')}});
    btn.push({t:'Pause im Aufenthaltsraum',fn:()=>{if(a.task)busy.delete(a.task.k);a.task=null;goSpot(a,'sofa');a.until=G().min+30;FW.toast(m.n+' macht eine halbe Stunde Pause')}})}
  btn.push({t:'Schließen',p:true});
  FW.dlg(m.n,info+(m.paid?'<p class="note">Gerätewarte arbeiten offene Aufgaben selbstständig ab: Fahrzeuge nachrüsten, Pressluftatmer prüfen, Flaschen füllen, Schläuche waschen, Geräte warten.</p>':''),btn)}

/* ---------- Personalverwaltung im Wachenbuch ---------- */
function avail(m){if(onCourse(m))return'Lehrgang bis Tag '+m.course.until;if(m.paid)return'Mo bis Fr 07 bis 16 Uhr';return'tagsüber '+Math.round(m.day*100)+' %, abends '+Math.round(m.off*100)+' %'}
function crewTab(){const ms=mem(),cnt=q=>ms.filter(m=>has(m,q)&&!onCourse(m)).length;
  return`<p>${ms.length} Mitglieder, davon ${ms.filter(m=>m.paid).length} hauptamtliche Gerätewarte. Ehrenamtliche werden bei Alarm über Meldeempfänger gerufen und kommen je nach Tageszeit unterschiedlich zahlreich.</p>
  ${FW.row('Atemschutzgeräteträger',cnt('AGT'))}${FW.row('Maschinisten',cnt('MA'))}${FW.row('Truppführer',cnt('TF'))}${FW.row('Gruppenführer',cnt('GF'))}${FW.row('Lehrgänge laufend',ms.filter(onCourse).length+' von 2 Plätzen')}
  <h3>Mitglieder</h3>`+ms.map(m=>{const here=agents.find(a=>a.m===m);const can=Object.keys(COURSE).filter(k=>!has(m,k)&&COURSE[k].req.every(r=>has(m,r)));
    return`<div class="vc"><h3>${esc(m.n)}</h3><div class="note">${m.r} · ${m.q.map(q=>QN[q]).join(', ')||'Grundausbildung'}</div><div class="note">Verfügbarkeit ${avail(m)} · ${m.eins} Einsätze${here?' · <b>in der Wache</b>':''}</div>${!onCourse(m)&&can.length?`<div class="btns">${can.map(k=>`<button class="b" data-crs="${m.id}:${k}">Lehrgang ${QN[k]} (${COURSE[k].d} Tage${COURSE[k].c?', '+FW.fmtE(COURSE[k].c):''})</button>`).join('')}</div>`:''}</div>`}).join('')}
function crewClick(b){const v=b.dataset.crs;if(!v)return;const[id,k]=v.split(':'),m=mem()[+id],c=COURSE[k];
  if(mem().filter(onCourse).length>=2){FW.toast('Alle Lehrgangsplätze sind belegt');return}
  if(c.c)FW.spend(c.c,'Lehrgang '+QN[k]+' · '+m.n);m.course={k,until:FW.day()+c.d};FW.toast(m.n+' ist zum Lehrgang '+QN[k]+' angemeldet');FW.renderBook()}
FW.bookTab('crew','Personal',crewTab,crewClick);
function courseTick(){mem().forEach(m=>{if(m.course&&FW.day()>=m.course.until){m.q.push(m.course.k);FW.toast(m.n+' hat den Lehrgang '+QN[m.course.k]+' bestanden');m.course=null;m.r=rankF(rank(m.q),m.f)}})}

/* ---------- Aktualisierung ---------- */
let lastSpawnCheck=0;
function tick(dt){
  courseTick();trainingTick();
  // Gerätewarte zum Dienst
  const m=hm();if(isWorkday()&&m>=420&&m<950&&!FW.alarmActive()){mem().filter(x=>x.paid&&!onCourse(x)).forEach(x=>{if(!agents.some(a=>a.m===x)){const a=spawn(x,'pk',{car:true});a.role='';a.until=0}})}
  for(const a of agents.slice()){if(!a.veh){if(a.role===''||a.role==='home')brainPaid(a);else if(a.role==='train'||(a.role==='leave'))brainTrain(a)}stepAgent(a,dt)}
}
FW.on('tick',tick);
FW.on('frame',()=>PE.flush());
FW.on('reset',()=>{agents.slice().forEach(despawn);busy.clear()});
// Spieler kann nicht durch Figuren laufen
FW.pushP=P=>{for(const a of agents){if(!a.p.visible||Math.abs(a.y-P.y)>1)continue;const dx=P.x-a.x,dz=P.z-a.z,d=Math.hypot(dx,dz),r=.62;if(d<r&&d>1e-4){P.x=a.x+dx/d*r;P.z=a.z+dz/d*r}}};
FW.actors=()=>agents.filter(a=>a.p.visible);
FW.crew={agents,mem,has,QN,responders,toVehicle,arrive,unload,standby,standbyEnd,spawn,despawn,onCourse,dailyCost:()=>mem().filter(m=>m.paid).length*165};
})();
