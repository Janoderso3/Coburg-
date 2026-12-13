// Feuerwehr-Simulator – Spiel
// Spielzustand, Fuhrpark in der Halle, Arbeitsstationen der Wache, Oberfläche,
// Wachenbuch, Fahrzeugkatalog, Speichern mit Migration, Eingabe, Spieler und Hauptschleife.
'use strict';
(function(){
const FW=window.FW,{$,$$,esc,coarse,fmtE,pad,clamp,ss,store,S,DEF,TS,R,scene,cam,hemi,sun,lin,MAT,houseMats,acts,col,TXT,VEH}=FW;
const EG=3.4;

/* ---------- Spielzustand ---------- */
// Prüffristen der Geräte in Tagen und Materialkosten je Wartung
const DEV=[
  ['mks','Motorkettensäge','Kette schärfen, Kettenbremse und Schmierung prüfen',30,45],
  ['sg','Stromerzeuger','Probelauf unter Last, Isolationsprüfung',90,30],
  ['tp','Tauchpumpe','Probelauf, Laufrad und Dichtungen prüfen',90,25],
  ['hrs','Hydraulischer Rettungssatz','Sichtprüfung, Funktionsprüfung, Hydrauliköl',365,160],
  ['wbk','Wärmebildkamera','Akkus laden, Funktionstest, Reinigung',30,0],
  ['lm','Pneumatischer Lichtmast','Auszugsprüfung, Leuchten testen',180,20],
  ['ltr','Tragbare Leitern','Belastungsprobe und Sichtprüfung',365,0],
  ['hf','Handfunkgeräte','Akkus tauschen, Sprechprobe',30,35],
];
const INV={
  lager:{title:'Lager',items:[
    ['bind','Ölbindemittel','Sack',10,14,10,180],
    ['schaum','Schaummittel','Kanister 20 l',8,10,4,260],
    ['sand','Sandsäcke','Stück',100,120,50,90],
    ['bschl','B-Druckschläuche 20 m','Stück',6,6,4,720],
    ['decke','Rettungsdecken','Stück',20,16,20,60],
    ['hand','Einweghandschuhe','Karton',6,4,10,95],
    ['akku','Akkus Handlampen','Stück',10,9,10,240],
    ['leit','Leitkegel','Stück',12,12,6,75],
  ]},
  psa:{title:'Kleiderkammer',items:[
    ['jacke','Einsatzjacken','Stück',6,7,2,780],
    ['hose','Einsatzhosen','Stück',6,7,2,520],
    ['helm','Feuerwehrhelme','Stück',4,4,2,640],
    ['stief','Feuerwehrstiefel','Paar',4,3,2,290],
    ['hsch','Feuerwehrhandschuhe','Paar',10,8,10,450],
    ['haube','Flammschutzhauben','Stück',8,10,5,160],
  ]},
};
const TOPICS=[
  ['as','Atemschutz','FwDV 7: Anlegen, Atemschutzüberwachung, Rückzugsweg, Notfalltraining',{pa:4,fl:4}],
  ['th','Technische Hilfe','Verkehrsunfall: Sichern, Stabilisieren, Öffnen mit hydraulischem Rettungssatz',{dev:'hrs'}],
  ['bb','Brandbekämpfung','FwDV 3: Einheiten im Lösch- und Hilfeleistungseinsatz, Innenangriff',{hose:6,schaum:1}],
  ['eh','Erste Hilfe','Patientenversorgung bis zum Eintreffen des Rettungsdienstes',{hand:1,decke:2}],
  ['fu','Sprechfunk','FwDV 810: Funkdisziplin, Statusmeldungen, Gesprächsabwicklung',{}],
];
const WD=['Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag'];
function fresh(name,cmdr,diff){const b=[400000,250000,150000][diff];
  const dev={};DEV.forEach(([id,,,iv],i)=>dev[id]=i===0||i===4?1:1+Math.round(iv*(.25+((i*37)%60)/100)));
  const inv={};Object.values(INV).forEach(g=>g.items.forEach(([id,,,,have])=>inv[id]=have));
  const g={name,cmdr,diff,min:7*60,budget:b,log:[{d:1,t:'Haushaltsmittel der Gemeinde',a:b}],gear:false,stats:{kaffee:0,eins:0,unt:0,wart:0},lastDay:1,
    tech:{pa:{ok:10,chk:2},fl:{full:14,empty:6},comp:{on:false,acc:0},hose:{ok:34,dirty:8,wet:0,wetAt:0,miss:0}},dev,inv,train:{},slide:null};
  FW.emit('fresh',g);return g}
let G=fresh('Lindenbach','',1);
FW.G=()=>G;
const day=(m=G.min)=>Math.floor(m/1440)+1;
const clock=(m=G.min)=>{const x=Math.floor(((m%1440)+1440)%1440);return pad(Math.floor(x/60))+':'+pad(x%60)};
const wday=(d=day())=>WD[(d-1)%7];
// seat: Fahrzeugindex (-1 = zu Fuß), pass: Beifahrersitz (Einheitsführer)
const P={x:2,z:4.8,y:0,vy:0,yaw:0,pitch:-.05,bob:0,seat:-1,pass:false,eyeY:1.68};
Object.assign(FW,{P,day,clock,wday,WD,DEV,INV,TOPICS});

/* ---------- Fuhrpark in der Fahrzeughalle ---------- */
const FLEET=[{id:'lf10',call:'1/42-1',plate:'142',km:48210},{id:'hlf20',call:'1/46-1',plate:'146',km:21460},{id:'mtf',call:'1/19-1',plate:'119',km:63820}];
// v.home: steht auf dem Stellplatz (Kollision und Interaktionen nur dann aktiv), v.fms: Fahrzeugstatus
const V=FLEET.map((f,i)=>{const v=VEH.build(f.id,{call:f.call,plate:f.plate});v.f=f;v.bay=i;v.home=true;v.fms=2;v.need=null;
  const x=FW.BAYX[i],z=3.0-v.L/2;v.g.position.set(x,0,z);scene.add(v.g);v.x=x;v.z=z;
  v.g.traverse(o=>{if(o.isMesh){o.castShadow=o.castShadow!==false;o.receiveShadow=true}});
  const hw=v.W/2,on=()=>v.home;col(x-hw-.02,x+hw+.02,z-v.L/2,z+v.L/2,{y0:0,y1:3.4,on});
  acts.push({x,z:z+v.L/2+.55,r:1.5,veh:true,on,label:()=>v.t.name+' · Fahrzeugdaten',run:()=>vDlg(v)});
  acts.push({x,z:z-v.L/2-.55,r:1.5,veh:true,on,label:()=>v.t.name+' · Fahrzeugdaten',run:()=>vDlg(v)});
  acts.push({x:x+hw+.45,z:z+v.seat.z,r:1.3,veh:true,on,label:()=>(FW.boardLabel&&FW.boardLabel(v))||'Einsteigen · '+v.t.name,run:()=>{if(!(FW.board&&FW.board(v)))enterVeh(i)}});
  if(v.doors.length>1)acts.push({x:x-hw-.45,z:z+v.seat.z,r:1.3,veh:true,on,label:()=>(FW.boardLabel&&FW.boardLabel(v,true))||'Beifahrerseite einsteigen · '+v.t.name,run:()=>{if(!(FW.board&&FW.board(v,true)))enterVeh(i,true)}});
  if(v.need!==undefined)acts.push({x:x-hw-.5,z:z-v.L*.18,r:2.3,veh:true,on:()=>v.home&&!!v.need,label:()=>v.t.name+' · Fahrzeug nachrüsten (20 min)',run:()=>{ops.restock(v,true);work(20)}});
  [-1,1].forEach(s=>acts.push({x:x+s*(hw+.5),z:z-v.L*.18,r:2.3,veh:true,on:()=>v.shutters.length>0&&on(),label:()=>v.t.name+' · Geräteräume '+(v.shutT?'schließen':'öffnen'),run:()=>{v.shutT=v.shutT?0:1}}));
  return v});
FW.V=V;
const BASE=420,TECHC=65;
const crewCost=()=>FW.crew?FW.crew.dailyCost():0;
const dailyCost=()=>BASE+TECHC+V.reduce((a,v)=>a+v.t.upkeep,0)+crewCost();
// Fahrzeugstatus (FMS)
const FMS={1:'Einsatzbereit über Funk',2:'Einsatzbereit auf Wache',3:'Einsatz übernommen',4:'Am Einsatzort',6:'Nicht einsatzbereit',7:'Patient aufgenommen',8:'Am Zielort'};
const fmsTxt=v=>v.off&&v.home?'Abgemeldet, außer Dienst':v.need&&v.fms===2?'Auf Wache · nachrüsten':FMS[v.fms];
FW.FMS=FMS;FW.fmsTxt=fmsTxt;

/* ---------- Oberfläche ---------- */
let state='boot',cur=null,setBack='menu',helpBack='menu',catBack='menu',suppress=false;
function show(id){$$('.scr').forEach(e=>e.hidden=e.id!==id);cur=id}
function hideAll(){$$('.scr').forEach(e=>e.hidden=true);cur=null}
function unlock(){if(document.pointerLockElement){suppress=true;document.exitPointerLock()}}
function toPanel(id){unlock();state='panel';show(id);vis()}
function resume(){hideAll();state='play';vis();hudUpd()}
function vis(){const inGame=state==='play'||state==='panel';$('#hud').hidden=!inGame;$('#touch').hidden=!(coarse&&state==='play');$('#lockHint').hidden=coarse||state!=='play'||!!document.pointerLockElement}
let tt;function toast(s){const t=$('#toast');t.textContent=s;t.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>t.classList.remove('on'),2800)}
const row=(a,b)=>`<div class="row"><span>${a}</span><span>${b}</span></div>`;
// Dialog. btns: [{t,p,fn,keep}] – keep:true lässt den Dialog offen (fn zeichnet ihn neu)
function dlg(title,body,btns){$('#dT').textContent=title;const b=$('#dB');b.innerHTML='';if(typeof body==='string')b.innerHTML=body;else b.append(body);
  const f=$('#dF');f.innerHTML='';(btns||[{t:'Schließen',p:true}]).forEach(x=>{const e=document.createElement('button');e.className='b'+(x.p?' p':'');e.textContent=x.t;if(x.dis)e.disabled=true;e.onclick=()=>{if(x.fn)x.fn();if(!x.keep&&cur==='dlg')resume()};f.append(e)});
  if(state==='play'||state==='panel')toPanel('dlg');else show('dlg')}
function spend(a,t){G.budget-=a;G.log.push({d:day(),t,a:-a});hudUpd()}
function earn(a,t){G.budget+=a;G.log.push({d:day(),t,a});hudUpd()}
Object.assign(FW,{toast,dlg,row,spend,earn,resume,toPanel,state:()=>state});

function vDlg(v){const t=v.t;
  dlg(t.name+' · '+t.full,`<div class="st ${v.need?'warn':''}"><i>${v.fms}</i>${fmsTxt(v)}</div>${v.need?'<p class="note">Nach dem letzten Einsatz fehlt Material: '+esc(needTxt(v.need))+'</p>':''}${row('Funkrufname','Florian '+esc(G.name)+' '+v.f.call)}${row('Norm',t.norm)}${row('Besatzung',t.crew)}${row('Löschwasser',t.water)}${row('Feuerlöschpumpe',t.pump)}${row('Antrieb',t.drive+' · '+t.power)}${row('Zulässige Gesamtmasse',t.mass)}${row('Kilometerstand',v.f.km.toLocaleString('de-DE')+' km')}${row('Stellplatz','Fahrzeughalle, Stellplatz '+(v.bay+1))}${row('Unterhalt',fmtE(t.upkeep)+' pro Tag')}<h3>Beladung (Auszug)</h3><ul>${t.load.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul>`,
    [...(v.shutters.length?[{t:v.shutT?'Geräteräume schließen':'Geräteräume öffnen',fn:()=>{v.shutT=v.shutT?0:1}}]:[]),{t:v.flash>0?'Blaulicht aus':'Blaulicht testen',fn:()=>{v.flash=v.flash>0?0:12}},{t:'Einsteigen',fn:()=>enterVeh(v.bay)},{t:'Schließen',p:true}])}

/* ---------- Arbeitsstationen der Wache ---------- */
function toggleGear(){G.gear=!G.gear;toast(G.gear?'Einsatzkleidung angelegt: Jacke, Hose, Stiefel, Helm':'Dienstkleidung angezogen');hudUpd()}
FW.toggleGear=toggleGear;
// Zeit vergeht durch eine Tätigkeit. Ein Alarm in dieser Zeit unterbricht sie (FW.cutWork).
function work(min){const m=FW.cutWork?FW.cutWork(G.min,min):min;G.min+=m;techTick();FW.emit('worked',m);hudUpd();return m}
FW.work=work;
const tech={
  checkPA(){const p=G.tech.pa;if(!p.chk){toast('Alle Pressluftatmer sind geprüft und einsatzbereit');return}
    p.chk--;p.ok++;G.stats.wart++;work(20);toast('Pressluftatmer geprüft: Dichtprüfung und Warnsignal in Ordnung ('+p.ok+' von '+(p.ok+p.chk)+' einsatzbereit)')},
  fill(){const t=G.tech;if(t.comp.on){toast('Der Kompressor füllt noch '+t.fl.empty+' Flaschen');return}
    if(!t.fl.empty){toast('Alle Atemluftflaschen sind gefüllt');return}
    t.comp.on=true;t.comp.acc=0;toast('Kompressor gestartet: Eine Flasche dauert etwa 8 Minuten')},
  wash(){const h=G.tech.hose;if(!h.dirty){toast('Keine verschmutzten Schläuche vorhanden');return}
    if(h.wet&&G.min<h.wetAt){toast('Der Schlauchturm ist noch belegt, die Schläuche trocknen bis '+clock(h.wetAt)+' Uhr');return}
    const n=h.dirty;let bad=0;for(let i=0;i<n;i++)if(Math.random()<.08)bad++;
    h.dirty=0;h.wet+=n-bad;h.wetAt=G.min+40+8*60;G.stats.wart++;
    let msg=(n-bad)+' Schläuche gewaschen, druckgeprüft und in den Schlauchturm gehängt';
    if(bad){const use=Math.min(bad,G.inv.bschl);G.inv.bschl-=use;h.ok+=use;h.miss+=bad-use;msg+='. '+bad+' Schlauch'+(bad>1?'e':'')+' bei der Druckprüfung ausgesondert'+(use?', '+use+' aus dem Lager ersetzt':'')+(bad-use?', '+(bad-use)+' fehlen: Ersatz im Lager bestellen':'')}
    work(40);toast(msg)},
  takeDry(){const h=G.tech.hose;if(!h.wet){toast('Im Schlauchturm hängen keine Schläuche');return}
    if(G.min<h.wetAt){toast('Die Schläuche trocknen noch bis '+clock(h.wetAt)+' Uhr (Tag '+day(h.wetAt)+')');return}
    h.ok+=h.wet;toast(h.wet+' trockene Schläuche gerollt und ins Regal gelegt');h.wet=0;work(15)},
  dueCount:()=>DEV.filter(([id])=>G.dev[id]<=day()).length,
};
FW.tech=tech;
// Material, das nach einem Einsatz auf einem Fahrzeug fehlt: {pa, hose, bind, sand, decke, hand}
const NEED_N={pa:'Pressluftatmer',hose:'B-Schläuche',bind:'Ölbindemittel',sand:'Sandsäcke',decke:'Rettungsdecken',hand:'Einweghandschuhe',schaum:'Schaummittel',leit:'Leitkegel'};
function needTxt(n){return Object.entries(n||{}).filter(([,c])=>c>0).map(([k,c])=>c+' '+NEED_N[k]).join(', ')}
FW.needTxt=needTxt;
// Arbeitsschritte ohne Zeitverbrauch: für Gerätewarte und das Nachrüsten nach Einsätzen
const ops={
  // Fahrzeug aus den Beständen der Wache wieder bestücken; Benutztes geht in die Pflege
  restock(v,loud){const n=v.need;if(!n)return true;const t=G.tech;
    if(n.pa){const k=Math.min(n.pa,t.pa.ok,t.fl.full);t.pa.ok-=k;t.fl.full-=k;n.pa-=k}
    if(n.hose){const k=Math.min(n.hose,t.hose.ok);t.hose.ok-=k;n.hose-=k}
    ['bind','sand','decke','hand','schaum','leit'].forEach(id=>{if(n[id]){const k=Math.min(n[id],G.inv[id]);G.inv[id]-=k;n[id]-=k}});
    const rest=needTxt(n);if(!rest){v.need=null;if(v.fms===6)v.fms=2}
    if(loud)toast(rest?v.t.name+' teilweise nachgerüstet. Es fehlen noch: '+rest:v.t.name+' ist wieder vollständig bestückt');
    FW.stationVis();hudUpd();return !rest},
  paCheck(){const p=G.tech.pa;if(!p.chk)return false;p.chk--;p.ok++;G.stats.wart++;return true},
  fillStart(){const t=G.tech;if(t.comp.on||!t.fl.empty)return false;t.comp.on=true;t.comp.acc=0;return true},
  wash(){const h=G.tech.hose;if(!h.dirty||(h.wet&&G.min<h.wetAt))return false;const n=h.dirty;let bad=0;for(let i=0;i<n;i++)if(Math.random()<.08)bad++;
    h.dirty=0;h.wet+=n-bad;h.wetAt=G.min+8*60;G.stats.wart++;if(bad){const u=Math.min(bad,G.inv.bschl);G.inv.bschl-=u;h.ok+=u;h.miss+=bad-u}FW.stationVis();return true},
  takeDry(){const h=G.tech.hose;if(!h.wet||G.min<h.wetAt)return false;h.ok+=h.wet;h.wet=0;FW.stationVis();return true},
  maint(id){const D=DEV.find(x=>x[0]===id);if(!D||G.dev[id]>day())return false;G.dev[id]=day()+D[3];if(D[4])spend(D[4],'Wartungsmaterial '+D[1]);G.stats.wart++;return true},
};
FW.ops=ops;
// Kompressor und Trocknung laufen mit der Spielzeit weiter
let lastTech=null;
function techTick(){if(lastTech===null)lastTech=G.min;const dm=G.min-lastTech;lastTech=G.min;if(dm<=0)return;
  const t=G.tech;if(t.comp.on){t.comp.acc+=dm;while(t.comp.acc>=8&&t.fl.empty>0){t.comp.acc-=8;t.fl.empty--;t.fl.full++}
    if(!t.fl.empty){t.comp.on=false;t.comp.acc=0;if(state==='play')toast('Kompressor: Alle Atemluftflaschen gefüllt')}}
  FW.stationVis()}
function openMaint(){const d=day();
  const h=DEV.map(([id,n,what,iv,cost])=>{const due=G.dev[id],od=due<=d;return`<div class="vc"><h3>${n}</h3><div class="note">${what} · Prüffrist ${iv} Tage${cost?' · Material '+fmtE(cost):''}</div><div class="st ${od?'warn':''}"><i>${od?'!':'✓'}</i>${od?'Prüfung fällig':'Nächste Prüfung an Tag '+due}</div><div class="btns"><button class="b" data-dev="${id}"${od?'':' disabled'}>Prüfen und warten (30 min)</button></div></div>`}).join('');
  const box=document.createElement('div');box.innerHTML='<p>Geräte nach Prüffrist warten. Fällige Prüfungen erscheinen auch auf dem Dienstplan.</p>'+h;
  box.onclick=e=>{const b=e.target.closest('button[data-dev]');if(!b)return;const D=DEV.find(x=>x[0]===b.dataset.dev);G.dev[D[0]]=day()+D[3];if(D[4])spend(D[4],'Wartungsmaterial '+D[1]);G.stats.wart++;work(30);toast(D[1]+' geprüft und gewartet');openMaint()};
  dlg('Werkstatt · Gerätewartung',box)}
function openStock(k){const g=INV[k];
  const low=g.items.filter(([id,,,min])=>G.inv[id]<min);
  const h=g.items.map(([id,n,u,min,,pack,price])=>{const have=G.inv[id],ok=have>=min;return`<div class="row"><span>${n}<br><small class="note">${u} · Mindestbestand ${min}</small></span><span><b class="${ok?'pos':'neg'}">${have}</b><button class="mini" data-buy="${id}">+${pack} für ${fmtE(price)}</button></span></div>`}).join('');
  const miss=k==='lager'&&G.tech.hose.miss?`<p class="note">${G.tech.hose.miss} B-Schläuche fehlen auf den Fahrzeugen. Nachbestellte Schläuche werden zuerst dort eingesetzt.</p>`:'';
  const box=document.createElement('div');box.innerHTML=`<p>Kontostand ${fmtE(G.budget)}. ${low.length?low.length+' Artikel unter Mindestbestand.':'Alle Artikel über Mindestbestand.'}</p>${miss}${h}`;
  const buy=id=>{const it=g.items.find(x=>x[0]===id);spend(it[6],'Bestellung '+it[1]);let n=it[5];
    if(id==='bschl'&&G.tech.hose.miss){const u=Math.min(n,G.tech.hose.miss);G.tech.hose.miss-=u;G.tech.hose.ok+=u;n-=u}G.inv[id]+=n};
  box.onclick=e=>{const b=e.target.closest('button[data-buy]');if(!b)return;buy(b.dataset.buy);toast('Bestellung eingegangen und eingelagert');openStock(k)};
  dlg(g.title+' · Bestand',box,[{t:'Alles unter Mindestbestand auffüllen',dis:!low.length,keep:true,fn:()=>{low.forEach(([id,,,min])=>{while(G.inv[id]<min)buy(id)});toast('Fehlbestände nachbestellt');openStock(k)}},{t:'Schließen',p:true}])}
FW.openStock=openStock;FW.openMaint=openMaint;
function openTraining(){
  const box=document.createElement('div');
  box.innerHTML='<p>Eine Ausbildungseinheit mit Theorie und praktischem Teil dauert 2 Stunden. Benutztes Gerät muss danach wieder einsatzbereit gemacht werden.</p>'+TOPICS.map(([id,n,d,use])=>{const parts=[];if(use.pa)parts.push(use.pa+' Pressluftatmer und Flaschen');if(use.hose)parts.push(use.hose+' Schläuche');if(use.dev)parts.push('Rettungssatz prüfen');if(use.hand)parts.push('Verbrauchsmaterial');return`<div class="vc"><h3>${n}</h3><div class="note">${d}</div><div class="note">Bisher ${G.train[id]||0} Einheiten${parts.length?' · Danach: '+parts.join(', '):''}</div><div class="btns"><button class="b" data-tr="${id}">Unterricht beginnen</button></div></div>`}).join('');
  box.onclick=e=>{const b=e.target.closest('button[data-tr]');if(!b)return;runTraining(b.dataset.tr)};
  dlg('Schulungsraum',box)}
function runTraining(id){const [,n,,use]=TOPICS.find(x=>x[0]===id),t=G.tech;
  if(use.pa&&t.pa.ok<use.pa){toast('Zu wenige einsatzbereite Pressluftatmer für den praktischen Teil');return}
  if(use.pa&&t.fl.full<use.fl){toast('Zu wenige gefüllte Atemluftflaschen für den praktischen Teil');return}
  if(use.schaum&&G.inv.schaum<use.schaum){toast('Kein Schaummittel im Lager');return}
  G.slide=id;FW.slideTex.userData.f();
  if(use.pa){t.pa.ok-=use.pa;t.pa.chk+=use.pa;t.fl.full-=use.fl;t.fl.empty+=use.fl}
  if(use.hose){const k=Math.min(use.hose,t.hose.ok);t.hose.ok-=k;t.hose.dirty+=k}
  if(use.dev)G.dev[use.dev]=Math.min(G.dev[use.dev],day());
  ['schaum','hand','decke'].forEach(k=>{if(use[k])G.inv[k]=Math.max(0,G.inv[k]-use[k])});
  G.train[id]=(G.train[id]||0)+1;G.stats.unt++;
  fade(()=>{work(120);toast('Ausbildung '+n+' abgeschlossen'+(use.pa||use.hose||use.dev?' · Gerät wieder einsatzbereit machen':''))});resume()}
FW.openTraining=openTraining;
FW.drawSlide=function(g,w,h){const id=G&&G.slide,tp=id&&TOPICS.find(x=>x[0]===id);
  g.fillStyle='#f4f5f6';g.fillRect(0,0,w,h);g.fillStyle='#b3121c';g.fillRect(0,0,w,96);g.fillStyle='#fff';g.font='600 52px '+FW.FC;g.textBaseline='middle';g.fillText(tp?'Ausbildung · '+tp[1]:'Feuerwache '+(G?G.name:''),40,50);
  g.fillStyle='#1d2126';g.font='600 40px '+FW.FB;
  const lines=tp?tp[2].split(/[:,]/).map(s=>s.trim()).filter(Boolean):['Schulungsraum','Ausbildungsplan siehe Aushang','Unterricht am Pult starten'];
  lines.forEach((l,i)=>{g.fillStyle='#b3121c';g.fillRect(48,160+i*84,14,14);g.fillStyle='#1d2126';g.fillText(l,82,168+i*84)});
  g.fillStyle='#8a939e';g.font='28px '+FW.FB;g.fillText('Feuerwehr '+(G?G.name:''),40,h-36)};
function openRest(){const m=((G.min%1440)+1440)%1440,toSix=(6*60-m+1440)%1440||1440;
  dlg('Ruheraum','<p>Während der Bereitschaft darfst du ruhen. Die Wache bleibt einsatzbereit, laufende Arbeiten wie Kompressor und Schlauchtrocknung gehen weiter.</p>'+row('Aktuelle Zeit',wday()+', '+clock()+' Uhr'),
    [{t:'1 Stunde ausruhen',fn:()=>fade(()=>{work(60);toast('Eine Stunde geruht · '+clock()+' Uhr')})},{t:'Schlafen bis 06:00 Uhr',fn:()=>fade(()=>{work(toSix);toast('Guten Morgen · '+wday()+', '+clock()+' Uhr')})},{t:'Abbrechen',p:true}])}
FW.openRest=openRest;
FW.fade=fade;
function fade(fn){const f=$('#fade');f.classList.add('on');setTimeout(()=>{fn();checkDay();setTimeout(()=>f.classList.remove('on'),250)},450)}
function showRoster(){const d=day(),dueDev=DEV.filter(([id])=>G.dev[id]<=d).map(x=>x[1]),t=G.tech;
  const tasks=[];
  if(t.pa.chk)tasks.push(['Atemschutzwerkstatt',t.pa.chk+' Pressluftatmer prüfen']);
  if(t.fl.empty)tasks.push(['Atemschutzwerkstatt',t.fl.empty+' Atemluftflaschen füllen'+(t.comp.on?' (Kompressor läuft)':'')]);
  if(t.hose.dirty)tasks.push(['Schlauchpflege',t.hose.dirty+' Schläuche waschen']);
  if(t.hose.wet&&G.min>=t.hose.wetAt)tasks.push(['Schlauchturm',t.hose.wet+' trockene Schläuche abnehmen']);
  if(dueDev.length)tasks.push(['Werkstatt','Prüfung fällig: '+dueDev.join(', ')]);
  Object.entries(INV).forEach(([k,g])=>{const low=g.items.filter(([id,,,min])=>G.inv[id]<min).map(x=>x[1]);if(low.length)tasks.push([g.title,'Nachbestellen: '+low.join(', ')])});
  const week=WD.map((n,i)=>{const dd=d-((d-1)%7)+i;const plan=i===2?'Übungsdienst 19:00 Uhr':i===5?'Fahrzeug- und Gerätepflege':i===6?'Bereitschaft':'Tagdienst 07:00 bis 16:00 Uhr';const due=DEV.filter(([id])=>G.dev[id]===dd&&dd>d).map(x=>x[1]);return row((dd===d?'<b>'+n+' (heute)</b>':n)+' · Tag '+dd,plan+(due.length?'<br><small class="note">Prüfung: '+due.join(', ')+'</small>':''))}).join('');
  dlg('Dienstplan',`<h3>Offene Aufgaben</h3>${tasks.length?tasks.map(([a,b])=>row(a,b)).join(''):'<p>Keine offenen Aufgaben. Die Wache ist vollständig einsatzbereit.</p>'}<h3>Diese Woche</h3>${week}`)}
FW.showRoster=showRoster;

/* ---------- Alarmmonitor ---------- */
function drawAM(m){const c=FW.am.canvas,g=c.getContext('2d'),FC=FW.FC,FB=FW.FB;
  if(FW.alarmAM&&FW.alarmAM(g,m)){FW.am.tex.needsUpdate=true;return}
  g.fillStyle='#0d1014';g.fillRect(0,0,1024,576);g.fillStyle='#b3121c';g.fillRect(0,0,1024,88);g.fillStyle='#fff';g.font='600 46px '+FC;g.textBaseline='alphabetic';g.textAlign='left';g.fillText('Alarmmonitor · Feuerwache '+G.name,28,60);g.textAlign='right';g.fillText(clock(m),996,60);g.textAlign='left';
  g.fillStyle='#8a939e';g.font='28px '+FB;g.fillText('Einsatzlage · '+wday(day(m))+', Tag '+day(m),28,138);g.fillStyle='#fff';g.font='600 52px '+FC;g.fillText('Kein laufender Einsatz',28,196);
  const t=G.tech;g.fillStyle='#8a939e';g.font='24px '+FB;g.fillText('Atemschutz '+t.pa.ok+'/'+(t.pa.ok+t.pa.chk)+' einsatzbereit · Flaschen '+t.fl.full+'/'+(t.fl.full+t.fl.empty)+' gefüllt · Schläuche '+t.hose.ok+' im Regal',28,238);
  g.font='28px '+FB;g.fillText('Fahrzeugstatus',28,288);
  FW.amFleet(g,304);
  FW.am.tex.needsUpdate=true}
// Fahrzeugstatus-Zeilen (auch für die Alarmansicht)
const FMSC={1:'#2e9e4f',2:'#2e9e4f',3:'#d08a12',4:'#c4361b',6:'#6b7480'};
FW.amFleet=function(g,y0,h=76){const FC=FW.FC,FB=FW.FB;V.forEach((v,i)=>{const y=y0+i*h;g.fillStyle='#1b2027';g.fillRect(28,y,968,h-14);g.fillStyle=FMSC[v.fms]||'#2e9e4f';g.fillRect(28,y,62,h-14);g.fillStyle='#fff';g.font='700 42px '+FC;g.textAlign='center';g.fillText(String(v.fms),59,y+(h-14)/2+15);g.textAlign='left';g.font='600 32px '+FB;g.fillText(v.t.name+'  ·  Florian '+G.name+' '+v.f.call,110,y+(h-14)/2+11);g.fillStyle=v.fms<=2?'#9fd8b0':'#ffcf8a';g.textAlign='right';g.font='28px '+FB;g.fillText(fmsTxt(v),980,y+(h-14)/2+10);g.textAlign='left'})};
FW.drawAM=()=>drawAM(G.min);
FW.showAM=function(){drawAM(G.min);const d=document.createElement('div');const c=FW.am.canvas;const img=document.createElement('img');img.src=c.toDataURL();img.alt='Alarmmonitor';img.style.cssText='width:100%;height:auto;border-radius:6px;display:block';d.append(img);d.insertAdjacentHTML('beforeend','<p class="note" style="margin-top:10px">Fahrzeugstatus nach FMS: 1 einsatzbereit über Funk, 2 einsatzbereit auf der Wache, 3 Einsatz übernommen, 4 am Einsatzort, 6 nicht einsatzbereit.</p>');dlg('Alarmmonitor',d)};

/* ---------- Hauptmenü ---------- */
function refreshMenu(){const s=store.get(FW.SAVE);const b=$('#mCont');b.disabled=!s;$('#mContInfo').textContent=s?('Wache '+s.name+' · Tag '+day(s.min)+', '+clock(s.min)):'Kein Spielstand'}
function toMenu(){unlock();state='menu';show('menu');refreshMenu();vis();menuMin=16.8*60}
$('#mNew').onclick=()=>{$('#nWarn').textContent=store.get(FW.SAVE)?'Der vorhandene Spielstand wird beim Dienstantritt überschrieben.':'';show('newg')};
$('#mCont').onclick=()=>{const s=store.get(FW.SAVE);if(s){applySnap(s);resume();toast('Willkommen zurück auf der Feuerwache '+G.name)}};
$('#mCat').onclick=()=>openCat('menu');$('#mCat small').textContent=VEH.ORDER.length+' Fahrzeugtypen';
$('#mSet').onclick=()=>{setBack='menu';openSet()};
$('#mHelp').onclick=()=>{helpBack='menu';show('help')};
$('#mAbout').onclick=()=>show('about');
$('#nBack').onclick=()=>show('menu');$('#aBack').onclick=()=>show('menu');
$('#hBack').onclick=()=>{if(helpBack==='menu')show('menu');else show('pause')};
let diff=1;$('#nDiff').onclick=e=>{const b=e.target.closest('button');if(!b)return;diff=+b.dataset.v;$$('#nDiff button').forEach(x=>x.classList.toggle('on',x===b))};
function resetWorld(){FW.emit('reset');FW.gates.forEach(d=>{d.open=d.target=0});V.forEach(v=>{v.shutT=v.shutO=0;v.flash=0;v.sig=false;v.need=null;v.fms=2;v.home=true;v.lock=null;v.g.visible=true;v.g.position.set(v.x,0,v.z);v.g.rotation.set(0,0,0);VEH.setDoor(v,false,true)});Object.assign(P,{x:2,z:4.8,y:0,vy:0,yaw:-.45,pitch:-.05,seat:-1,pass:false});P.eyeY=1.68}
$('#nGo').onclick=()=>{const n=$('#nName').value.trim().replace(/\s+/g,' ')||'Lindenbach';G=fresh(n,$('#nCmdr').value.trim(),diff);lastTech=G.min;
  resetWorld();FW.emit('load',G,{});TXT.forEach(t=>t.userData.f());FW.stationVis();save(true);resume();toast('Dienstbeginn 07:00 Uhr · Feuerwache '+G.name)};
const PH=[['Phase 1','Grundspiel, Spielmenü und erste Feuerwache','umgesetzt'],['Phase 2','Begehbare Wache: Obergeschoss, Werkstatt, Schlauchpflege mit Schlauchturm, Atemschutzwerkstatt, Lager; Fahrzeugkatalog mit elf Fahrzeugtypen','umgesetzt'],['Phase 3','Stellplätze, Garagentore mit Alarmautomatik, Ausrücken und Rückwärtseinparken; neue Grafik mit Himmel, Wolken, Spiegelungen und Leuchteffekten','umgesetzt, lizenzierte Modelle lassen sich über assets/vehicles/modelle.json einbinden'],['Phase 4','Feuerwehrpersonal mit Namen, Dienstgraden, Qualifikationen, Lehrgängen, Tagesablauf und KI-Bewegungen','umgesetzt'],['Phase 5','Alarmierung mit Gong, Durchsage, Alarmmonitor, zufälligen Einsätzen, Ausrücken und Einsatzentscheidungen','umgesetzt'],['Phase 6','Leitstelle, Funk, Statusmeldungen, Einsatzstichwörter und Prioritäten','umgesetzt: Funkverkehr, Paralleleinsätze, Warteschlange, Nachforderung'],['Phase 7','Fahrzeugsteuerung und Einsatzmechaniken','geplant'],['Phase 8','Wirtschaft, Personalverwaltung und Fuhrpark','geplant'],['Phase 9','Weitere Wachen, Städte und Einsatzarten','teilweise: Nachbarwachen Mühlhausen und Oberlinden'],['Phase 10','Optimierung, Fehlerbehebung und Qualitätskontrolle','geplant']];
$('#phases').innerHTML=PH.map(([a,b,c])=>row(a+' · '+b,c)).join('');

/* ---------- Einstellungen ---------- */
function openSet(){syncSet();show('set')}
const SEG=['sSh:sh','sPost:post','sSnd:snd','sVoice:voice','sFunk:funk','sInc:inc'];
function syncSet(){$$('#sQ button').forEach(b=>b.classList.toggle('on',b.dataset.v===S.q));SEG.forEach(x=>{const[id,k]=x.split(':');$$('#'+id+' button').forEach(b=>b.classList.toggle('on',+b.dataset.v===+S[k]))});$$('#sTs button').forEach(b=>b.classList.toggle('on',+b.dataset.v===+S.ts));$('#sFov').value=S.fov;$('#sFovV').textContent=S.fov+'°';$('#sSens').value=S.sens;$('#sSensV').textContent=(+S.sens).toFixed(1)}
function setChanged(){store.set(FW.SETK,S);FW.applyQ();FW.gfx.resizePost();FW.emit('settings',S);syncSet()}
$('#sQ').onclick=e=>{const b=e.target.closest('button');if(b){S.q=b.dataset.v;setChanged()}};
SEG.forEach(x=>{const[id,k]=x.split(':');$('#'+id).onclick=e=>{const b=e.target.closest('button');if(b){S[k]=+b.dataset.v;setChanged()}}});
$('#sTs').onclick=e=>{const b=e.target.closest('button');if(b){S.ts=+b.dataset.v;setChanged()}};
$('#sFov').oninput=e=>{S.fov=+e.target.value;setChanged()};
$('#sSens').oninput=e=>{S.sens=+e.target.value;setChanged()};
$('#sReset').onclick=()=>{Object.assign(S,DEF);setChanged()};
$('#sBack').onclick=()=>{if(setBack==='menu')show('menu');else show('pause')};

/* ---------- Pause ---------- */
function openPause(){toPanel('pause');$('#pInfo').textContent='Feuerwache '+G.name+' · '+wday()+', Tag '+day()+', '+clock()+' Uhr'}
$('#pRes').onclick=resume;$('#pBook').onclick=()=>openBook('ov');
$('#pSave').onclick=()=>save(true);
$('#pSet').onclick=()=>{setBack='pause';openSet()};
$('#pHelp').onclick=()=>{helpBack='pause';show('help')};
$('#pMenu').onclick=()=>{save(false);leaveSeat(true,true);toMenu()};

/* ---------- Wachenbuch ---------- */
let bookTab='ov',planLv=0;
function openBook(t){bookTab=t||bookTab;toPanel('book');renderBook()}
// Weitere Reiter aus anderen Modulen: FW.bookTab(schlüssel, titel, inhalt(), klick(button))
const XT=[];FW.bookTab=(k,l,r,c)=>XT.push({k,l,r,c});
FW.openBook=openBook;FW.renderBook=()=>{if(cur==='book')renderBook()};FW.bookCur=()=>cur==='book'?bookTab:null;
function stTag(ok,txt){return`<div class="st ${ok?'':'warn'}"><i>${ok?'✓':'!'}</i>${txt}</div>`}
function renderBook(){
  $('#bTabs').innerHTML=[['ov','Übersicht'],['veh','Fahrzeuge'],...XT.map(x=>[x.k,x.l]),['tech','Technik'],['fin','Haushalt'],['room','Räume']].map(([k,l])=>`<button data-t="${k}" class="${k===bookTab?'on':''}">${l}</button>`).join('');
  let h='';const t=G.tech;
  if(bookTab==='ov'){const z=FW.zoneAt(P.x,P.z,P.y);h=row('Wache','Feuerwache '+esc(G.name))+(G.cmdr?row('Wachleitung',esc(G.cmdr)):'')+row('Dienstzeit',wday()+', Tag '+day()+', '+clock()+' Uhr')+row('Standort',z?z[0]+(z[5]?' (Obergeschoss)':''):'Außengelände')+row('Haushalt',fmtE(G.budget))+row('Laufende Kosten',fmtE(dailyCost())+' pro Tag')+row('Fahrzeuge',V.filter(v=>v.home&&!v.need).length+' von '+V.length+' einsatzbereit auf Wache')+(FW.ovRows?FW.ovRows():'')+row('Tore geöffnet',FW.gates.filter(d=>d.target).length+' von 3')+row('Bekleidung',G.gear?'Einsatzkleidung':'Dienstkleidung')+row('Offene Wartungsarbeiten',openTasks())+row('Ausbildungseinheiten',G.stats.unt)+row('Kaffee gekocht',G.stats.kaffee+' Kannen')}
  else if(XT.some(x=>x.k===bookTab))h=XT.find(x=>x.k===bookTab).r();
  else if(bookTab==='veh'){h=V.map((v,i)=>`<div class="vc"><h3>${v.t.name} · Florian ${esc(G.name)} ${v.f.call}</h3><div class="st ${v.home&&!v.need?'':'warn'}"><i>${v.fms}</i>${fmsTxt(v)}</div>${v.need?'<div class="note">Fehlt: '+esc(needTxt(v.need))+'</div>':''}<div class="note">${v.t.full} · Besatzung ${v.t.crew} · Wasser ${v.t.water} · ${v.f.km.toLocaleString('de-DE')} km</div><div class="btns"><button class="b" data-go="${i}">Zum Fahrzeug gehen</button>${v.shutters.length?`<button class="b" data-sh="${i}">${v.shutT?'Geräteräume schließen':'Geräteräume öffnen'}</button>`:''}<button class="b" data-bl="${i}">${v.flash>0?'Blaulicht aus':'Blaulicht testen'}</button></div></div>`).join('')+`<div class="btns"><button class="b" data-cat="1">Fahrzeugkatalog öffnen</button></div>`}
  else if(bookTab==='tech'){const due=DEV.filter(([id])=>G.dev[id]<=day());
    h=`<h3>Atemschutz</h3>${stTag(!t.pa.chk,'Pressluftatmer: '+t.pa.ok+' einsatzbereit'+(t.pa.chk?', '+t.pa.chk+' zu prüfen':''))}${stTag(!t.fl.empty,'Atemluftflaschen: '+t.fl.full+' gefüllt'+(t.fl.empty?', '+t.fl.empty+' leer'+(t.comp.on?' (Kompressor läuft)':''):''))}
    <h3>Schläuche</h3>${stTag(!t.hose.dirty&&!t.hose.miss,'B-Schläuche im Regal: '+t.hose.ok+(t.hose.dirty?', '+t.hose.dirty+' verschmutzt':'')+(t.hose.wet?', '+t.hose.wet+' im Schlauchturm'+(G.min>=t.hose.wetAt?' (trocken)':' (trocknen bis '+clock(t.hose.wetAt)+' Uhr)'):'')+(t.hose.miss?', '+t.hose.miss+' fehlen':''))}
    <h3>Geräteprüfungen</h3>${stTag(!due.length,due.length?due.length+' Prüfungen fällig: '+due.map(x=>x[1]).join(', '):'Alle Prüfungen erledigt')}
    ${DEV.map(([id,n,,iv])=>row(n,G.dev[id]<=day()?'<span class="neg">fällig</span>':'Tag '+G.dev[id]+' · alle '+iv+' Tage')).join('')}
    <h3>Ausbildung</h3>${TOPICS.map(([id,n])=>row(n,(G.train[id]||0)+' Einheiten')).join('')}
    <p class="note">Arbeiten werden direkt in den Räumen erledigt: Prüfstand und Kompressor in der Atemschutzwerkstatt, Waschanlage in der Schlauchpflege, Werkbank in der Werkstatt, Pult im Schulungsraum.</p>`}
  else if(bookTab==='fin'){h=`<div class="note">Kontostand</div><div class="big ${G.budget<0?'neg':''}">${fmtE(G.budget)}</div><h3>Laufende Kosten pro Tag</h3>${row('Gebäude, Energie, Versicherung',fmtE(BASE))}${row('Technikflügel und Schlauchturm',fmtE(TECHC))}${crewCost()?row('Hauptamtliche Gerätewarte',fmtE(crewCost())):''}${V.map(v=>row('Unterhalt '+v.t.name,fmtE(v.t.upkeep))).join('')}${row('<b>Summe</b>','<b>'+fmtE(dailyCost())+'</b>')}<p class="note">Die Kosten werden jeweils um Mitternacht gebucht. Bestellungen und Wartungsmaterial werden sofort gebucht.</p><h3>Buchungen</h3>${G.log.slice().reverse().slice(0,30).map(l=>row('Tag '+l.d+' · '+esc(l.t),`<span class="${l.a<0?'neg':'pos'}">${(l.a>0?'+':'')+fmtE(l.a)}</span>`)).join('')}`}
  else{h=`<div class="seg" id="lvSeg"><button data-lv="0" class="${planLv?'':'on'}">Erdgeschoss</button><button data-lv="1" class="${planLv?'on':''}">Obergeschoss</button></div><canvas id="plan" width="900" height="560" class="plan"></canvas><p class="note">Auf einen Raum im Plan tippen, um dorthin zu gehen.</p>`+FW.ROOMS.map((r,i)=>r[5]!==planLv?'':`<div class="vc"><h3>${r[0]}</h3><div class="note">${r[6]}</div><div class="btns"><button class="b" data-room="${i}">Hingehen</button></div></div>`).join('')+(planLv?'':`<div class="vc"><h3>Vorplatz</h3><div class="note">Ausfahrt vor den Toren, Fahnenmasten, Parkplatz</div><div class="btns"><button class="b" data-room="out">Hingehen</button></div></div>`)}
  $('#bBody').innerHTML=h;
  if(bookTab==='room')drawPlan();
}
function openTasks(){const t=G.tech;return(t.pa.chk?1:0)+(t.fl.empty?1:0)+(t.hose.dirty?1:0)+(t.hose.wet&&G.min>=t.hose.wetAt?1:0)+tech.dueCount()}
// Lageplan: Räume der gewählten Ebene, eigene Position als Punkt
const PB={x0:-23,x1:19,z0:-26,z1:7};
function planXY(x,z,c){const s=Math.min((c.width-20)/(PB.x1-PB.x0),(c.height-20)/(PB.z1-PB.z0));return[10+(x-PB.x0)*s,10+(z-PB.z0)*s,s]}
function drawPlan(){const c=$('#plan');if(!c)return;const g=c.getContext('2d');g.fillStyle='#0f1215';g.fillRect(0,0,c.width,c.height);
  const zr=FW.zoneAt(P.x,P.z,P.y);
  FW.ROOMS.forEach(r=>{if(r[5]!==planLv)return;const[a,b,s]=planXY(r[1],r[3],c),[e,f]=planXY(r[2],r[4],c);g.fillStyle=r===zr?'#5a1520':'#1f252d';g.fillRect(a,b,e-a,f-b);g.strokeStyle='#4a5461';g.lineWidth=2;g.strokeRect(a,b,e-a,f-b);
    g.fillStyle='#e8ecef';g.font='600 '+Math.max(11,Math.min(17,(e-a)/9))+'px '+FW.FB;g.textAlign='center';g.textBaseline='middle';const words=r[0].split(' ');words.forEach((w,i)=>g.fillText(w,(a+e)/2,(b+f)/2+(i-(words.length-1)/2)*18))});
  if(!planLv){g.fillStyle='#9aa3ad';g.font='600 15px '+FW.FB;g.textAlign='center';FW.BAYX.forEach((x,i)=>{const[a,b]=planXY(x,5.2,c);g.fillText('Tor '+(i+1),a,b)});const[a,b]=planXY(6,6.6,c);g.fillText('Vorplatz und Straße',a,b+8)}
  if(((P.y>2.4)?1:0)===planLv){const[a,b]=planXY(P.x,P.z,c);g.fillStyle='#ff3b4e';g.beginPath();g.arc(a,b,7,0,7);g.fill();g.strokeStyle='#fff';g.lineWidth=2;g.beginPath();g.moveTo(a,b);g.lineTo(a-Math.sin(P.yaw)*18,b-Math.cos(P.yaw)*18);g.stroke()}
  c.onclick=e=>{const rc=c.getBoundingClientRect(),x=(e.clientX-rc.left)*c.width/rc.width,y=(e.clientY-rc.top)*c.height/rc.height,[,,s]=planXY(0,0,c),wx=PB.x0+(x-10)/s,wz=PB.z0+(y-10)/s;
    const i=FW.ROOMS.findIndex(r=>r[5]===planLv&&wx>=r[1]&&wx<=r[2]&&wz>=r[3]&&wz<=r[4]);if(i>=0)goRoom(i)}}
function goRoom(i){if(P.seat>=0&&!V[P.seat].home){toast('Während der Alarmfahrt nicht möglich');resume();return}leaveSeat(true,true);if(i==='out'){Object.assign(P,{x:6,z:14,y:0,vy:0,yaw:Math.PI,pitch:-.05})}else{const r=FW.ROOMS[i];Object.assign(P,{x:r[7][0],z:r[7][1],y:r[5]?EG:0,vy:0,yaw:r[7][2],pitch:-.05})}P.eyeY=P.y+1.68;resume()}
$('#book').onclick=e=>{const b=e.target.closest('button');if(!b)return;
  if(b.dataset.t){bookTab=b.dataset.t;renderBook()}
  else if(b.dataset.lv){planLv=+b.dataset.lv;renderBook()}
  else if(b.dataset.go){const v=V[+b.dataset.go];if(!v.home||(P.seat>=0&&!V[P.seat].home)){toast('Das Fahrzeug ist nicht auf der Wache');return}leaveSeat(true,true);Object.assign(P,{x:v.x+v.W/2+1.1,z:v.z+v.L/2-2,y:0,vy:0,yaw:Math.PI/2,pitch:-.05});P.eyeY=1.68;resume()}
  else if(b.dataset.sh){const v=V[+b.dataset.sh];v.shutT=v.shutT?0:1;renderBook()}
  else if(b.dataset.bl){const v=V[+b.dataset.bl];v.flash=v.flash>0?0:12;renderBook()}
  else if(b.dataset.cat){openCat('book')}
  else if(b.dataset.room){goRoom(b.dataset.room==='out'?'out':+b.dataset.room)}
  else{const x=XT.find(t=>t.k===bookTab);if(x&&x.c)x.c(b)}};
$('#bClose').onclick=resume;

/* ---------- Fahrzeug: Einsteigen und Aussteigen ---------- */
function enterVeh(i,pass,msg){const v=V[i];if(!v)return;P.seat=i;P.pass=!!pass;if(pass)v.doors.forEach(d=>{if(d.front&&d.sx<0)d.t=1});else VEH.setDoor(v,true);v.doorT=1.3;P.yaw=Math.PI;P.pitch=-.08;v.inLight.emissiveIntensity=1.4;if(state!=='play')resume();toast(msg||v.t.name+': '+(pass?'Beifahrersitz':'Fahrersitz')+' · E zum Aussteigen')}
// force: auch während einer Alarmfahrt (Laden, Menü)
function leaveSeat(quiet,force){if(P.seat<0)return;const v=V[P.seat];
  if(!force&&!v.home){toast('Während der Fahrt bleibst du sitzen');return}
  if(!force&&v.lock){toast(v.lock);return}
  P.seat=-1;v.inLight.emissiveIntensity=.1;const sx=P.pass?-1:1;if(P.pass)v.doors.forEach(d=>{if(d.front&&d.sx<0)d.t=1});else VEH.setDoor(v,true);v.doorT=1.3;
  Object.assign(P,{x:v.x+sx*(v.W/2+.75),z:v.z+v.seat.z,y:0,vy:0,yaw:-sx*Math.PI/2});P.pass=false;P.eyeY=1.68;if(!quiet)toast('Ausgestiegen')}
Object.assign(FW,{enterVeh,leaveSeat});

/* ---------- Fahrzeugkatalog ---------- */
const CS=new THREE.Scene();CS.background=lin('#1b1f24');CS.environment=FW.envMap;
(function(){const h=new THREE.HemisphereLight(lin('#dfe8f2'),lin('#3a3631'),.55);CS.add(h);
  const d=new THREE.DirectionalLight(lin('#fff4e6'),2.2);d.position.set(8,14,10);d.castShadow=true;Object.assign(d.shadow.camera,{left:-8,right:8,top:8,bottom:-8,near:1,far:40});d.shadow.mapSize.set(1024,1024);d.shadow.bias=-.0005;CS.add(d,d.target);
  const d2=new THREE.DirectionalLight(lin('#cfe0ff'),.7);d2.position.set(-10,6,-8);CS.add(d2);
  const fl=new THREE.Mesh(new THREE.CircleGeometry(14,64),FW.M('#3a3f46',{roughness:.55,metalness:.1}));fl.rotation.x=-Math.PI/2;fl.receiveShadow=true;CS.add(fl);
  const ring=new THREE.Mesh(new THREE.RingGeometry(7.6,7.75,96),FW.M('#c8102e',{roughness:.5}));ring.rotation.x=-Math.PI/2;ring.position.y=.005;CS.add(ring);
  const wall=new THREE.Mesh(new THREE.CylinderGeometry(30,30,18,64,1,true),FW.M('#22272e',{roughness:.95,side:THREE.BackSide}));wall.position.y=9;CS.add(wall)})();
const catV={};let catI=0,catCur=null,catInt=false;
const CO={yaw:.75,pitch:.18,dist:13,ty:1.5,lyaw:Math.PI,lpitch:-.08};
function catVeh(id){if(!catV[id]){catV[id]=VEH.build(id);catV[id].g.traverse(o=>{if(o.isMesh){o.receiveShadow=true}})}return catV[id]}
function openCat(back){catBack=back;catOff=null;unlock();state='cat';show('cat');vis();$('#catInfo').hidden=innerWidth<=760;FW.allMats().forEach(m=>{if(m.userData.env!==undefined&&m.envMapIntensity!==undefined)m.envMapIntensity=m.userData.env});envT=0;catShow(catI)}
function catShow(i){catI=(i+VEH.ORDER.length)%VEH.ORDER.length;if(catCur)CS.remove(catCur.g);catCur=catVeh(VEH.ORDER[catI]);CS.add(catCur.g);catInt=false;
  CO.dist=catCur.t.kind==='van'?8:catCur.t.kind==='dlk'?13:10.5;CO.ty=catCur.t.kind==='van'?1.2:1.5;catUI()}
function catUI(){const v=catCur,t=v.t;
  $('#cName').textContent=t.name;$('#cFull').textContent=t.full+' · '+t.norm;$('#cIdx').textContent=(catI+1)+' / '+VEH.ORDER.length;
  $('#cBody').innerHTML=`<p>${esc(t.desc)}</p>${row('Besatzung',t.crew)}${row('Löschwasser',t.water)}${row('Pumpe',t.pump)}${row('Antrieb',t.drive+' · '+t.power)}${row('Gesamtmasse',t.mass)}${row('Länge × Breite',t.L.toFixed(1).replace('.',',')+' m × '+t.W.toFixed(2).replace('.',',')+' m')}${row('Richtpreis',fmtE(t.price))}${row('Unterhalt',fmtE(t.upkeep)+' pro Tag')}<h3>Beladung</h3><ul>${t.load.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul><p class="note">${v.model?'Lizenziertes Fahrzeugmodell'+(v.lic?': '+esc(v.lic):''):'Prozedurales Typmodell nach Norm, ohne Herstellerlogos. Lizenzierte Modelle werden als GLB-Datei in assets/vehicles/ eingetragen (modelle.json) und ersetzen dann dieses Modell.'}</p>`;
  const sb=$('#cShut');sb.hidden=!v.shutters.length;sb.textContent=v.shutT?'Geräteräume schließen':'Geräteräume öffnen';
  $('#cBlue').textContent=v.sig?'Blaulicht aus':'Blaulicht an';
  const db=$('#cDoor');db.hidden=!v.doors.length;db.textContent=v.doors.some(d=>d.t)?'Türen schließen':'Türen öffnen';
  const lb=$('#cDlk');lb.hidden=!v.dlk;if(v.dlk)lb.textContent=v.dlk.elT?'Leiter ablegen':'Leiter aufrichten';
  $('#cView').textContent=catInt?'Außenansicht':'Fahrerhaus innen';if(catInt)$('#catInfo').hidden=true;
  $('#cZin').hidden=$('#cZout').hidden=catInt}
$('#cPrev').onclick=()=>catShow(catI-1);$('#cNext').onclick=()=>catShow(catI+1);
$('#cShut').onclick=()=>{catCur.shutT=catCur.shutT?0:1;catUI()};
$('#cBlue').onclick=()=>{catCur.sig=!catCur.sig;catUI()};
$('#cDoor').onclick=()=>{const o=!catCur.doors.some(d=>d.t);VEH.setDoor(catCur,o,true);catUI()};
$('#cDlk').onclick=()=>{const L=catCur.dlk;if(!L)return;const up=!L.elT;L.jkT=L.elT=L.extT=up?1:0;L.rotT=up?.55:0;if(up){CO.dist=Math.max(CO.dist,19);CO.ty=5}else{CO.dist=15;CO.ty=1.6}catUI()};
$('#cView').onclick=()=>{catInt=!catInt;CO.lyaw=Math.PI;CO.lpitch=-.08;catUI()};
$('#cZin').onclick=()=>{CO.dist=clamp(CO.dist-2,6,26)};$('#cZout').onclick=()=>{CO.dist=clamp(CO.dist+2,6,26)};
$('#cBack').onclick=()=>{envT=0;cam.clearViewOffset();if(catBack==='book'){state='panel';updP(0);show('book');renderBook();vis()}else toMenu()};
$('#cInfo').onclick=()=>{const i=$('#catInfo');i.hidden=!i.hidden};
function catLook(dx,dy){if(catInt){CO.lyaw-=dx*.004;CO.lpitch=clamp(CO.lpitch-dy*.004,-1.2,1.0)}else{CO.yaw-=dx*.006;CO.pitch=clamp(CO.pitch+dy*.004,-.05,1.25)}}
function catCam(dt,now){const v=catCur;VEH.update(v,dt,now);
  if(catInt){const s=v.seat;cam.position.set(s.x,s.y,s.z);cam.rotation.set(CO.lpitch,CO.lyaw,0)}
  // Bei geöffneter Datentafel das Fahrzeug in den freien Bildbereich rücken
  const off=!$('#catInfo').hidden&&innerWidth>760?-Math.min(200,innerWidth*.16):0;if(off!==catOff){catOff=off;if(off)cam.setViewOffset(innerWidth,innerHeight,off,0,innerWidth,innerHeight);else cam.clearViewOffset()}
  // Hochformat: weiter weg, damit das ganze Fahrzeug ins Bild passt
  if(!catInt){const asp=innerWidth/innerHeight,d=CO.dist*Math.max(1,1.3/asp);cam.position.set(Math.sin(CO.yaw)*Math.cos(CO.pitch)*d,CO.ty+Math.sin(CO.pitch)*d,Math.cos(CO.yaw)*Math.cos(CO.pitch)*d);cam.lookAt(0,CO.ty,0);if(!catDrag)CO.yaw+=dt*.08}}
let catDrag=false,catOff=0;
addEventListener('resize',()=>{catOff=null});

/* ---------- Speichern ---------- */
// v3: Personal (crew), Einsatzberichte und Ansehen (alarm), Fahrzeugmaterial (need)
const SAVE_V=3;
function snap(){const s=snapBase();s.need=V.map(v=>v.need);FW.emit('snap',s,G);return s}
function snapBase(){return{v:SAVE_V,name:G.name,cmdr:G.cmdr,diff:G.diff,min:G.min,budget:G.budget,log:G.log.slice(-80),gear:G.gear,stats:G.stats,lastDay:G.lastDay,
  p:[P.x,P.z,P.yaw,P.pitch,P.y],doors:FW.gates.map(d=>d.target),shut:V.map(v=>v.shutT),tech:G.tech,dev:G.dev,inv:G.inv,train:G.train,slide:G.slide,at:Date.now()}}
function save(loud){const ok=store.set(FW.SAVE,snap());if(loud)toast(ok?'Spielstand gespeichert':'Speichern nicht möglich: Der Browser erlaubt hier keinen Speicher');return ok}
// Spielstände aus Phase 1 (v1) werden übernommen: Wache, Zeit, Haushalt, Buchungen, Tore, Geräteräume.
// Die Position wird auf die Fahrzeughalle gesetzt, weil sich der Grundriss geändert hat.
// v2 -> v3: Personal und Einsatzberichte werden neu angelegt
function migrate(s){s=Object.assign({},s);if(!s.v||s.v<2){s.p=null;s.v=2}if(s.v<3){s.v=3}return s}
function applySnap(raw){const s=migrate(raw),f=fresh(s.name||'Lindenbach',s.cmdr||'',s.diff??1);
  G=Object.assign(f,{min:s.min??f.min,budget:s.budget??f.budget,log:s.log||f.log,gear:!!s.gear,stats:Object.assign(f.stats,s.stats),lastDay:s.lastDay||day(s.min??f.min),
    tech:s.tech?{pa:Object.assign(f.tech.pa,s.tech.pa),fl:Object.assign(f.tech.fl,s.tech.fl),comp:Object.assign(f.tech.comp,s.tech.comp),hose:Object.assign(f.tech.hose,s.tech.hose)}:f.tech,
    dev:Object.assign(f.dev,s.dev),inv:Object.assign(f.inv,s.inv),train:Object.assign({},s.train),slide:s.slide||null});
  lastTech=G.min;resetWorld();(s.need||[]).forEach((n,i)=>{if(V[i]){V[i].need=n&&FW.needTxt(n)?n:null}});FW.emit('load',G,s);
  if(s.p){Object.assign(P,{x:s.p[0],z:s.p[1],yaw:s.p[2],pitch:s.p[3],y:s.p[4]||0});P.eyeY=P.y+1.68}
  (s.doors||[]).forEach((t,i)=>{const d=FW.gates[i];if(d)d.open=d.target=t});(s.shut||[]).forEach((t,i)=>{if(V[i])V[i].shutT=V[i].shutO=t});
  TXT.forEach(t=>t.userData.f());FW.stationVis()}
addEventListener('pagehide',()=>{if(state==='play'||state==='panel')save(false)});

/* ---------- Eingabe ---------- */
const K={};let drag=false,runT=false;
const cv=FW.cv;
function look(dx,dy){P.yaw-=dx*.0022*S.sens;P.pitch=clamp(P.pitch-dy*.0022*S.sens,-1.45,1.45)}
function act(){if(state!=='play')return;if(P.seat>=0){leaveSeat();return}const a=findAct();if(a)a.run()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;K[e.code]=true;
  if(state==='play'){if(e.code==='KeyE')act();else if(e.code==='Tab'||e.code==='KeyB'){e.preventDefault();openBook()}else if(e.code==='Escape'&&!document.pointerLockElement)openPause()}
  else if(state==='cat'){if(e.code==='Escape')$('#cBack').click();else if(e.code==='ArrowLeft')catShow(catI-1);else if(e.code==='ArrowRight')catShow(catI+1)}
  else if(e.code==='Escape'||(e.code==='Tab'&&cur==='book')){e.preventDefault();back()}});
addEventListener('keyup',e=>{K[e.code]=false});addEventListener('blur',()=>{for(const k in K)K[k]=false;drag=false;catDrag=false});
function back(){if(cur==='dlg'||cur==='book'||cur==='pause')resume();else if(cur==='set')$('#sBack').click();else if(cur==='help')$('#hBack').click();else if(cur==='newg'||cur==='about')show('menu')}
cv.addEventListener('mousedown',e=>{if(state!=='play'||coarse||e.button!==0)return;drag=true;if(!document.pointerLockElement){try{const r=cv.requestPointerLock();if(r&&r.catch)r.catch(()=>{})}catch(err){}}});
addEventListener('mouseup',()=>{drag=false});
document.addEventListener('mousemove',e=>{if(state==='play'&&!coarse&&(document.pointerLockElement===cv||drag))look(e.movementX,e.movementY)});
document.addEventListener('pointerlockchange',()=>{if(!document.pointerLockElement){if(suppress){suppress=false}else if(state==='play')openPause()}vis()});
const lt={id:null,x:0,y:0};
cv.addEventListener('pointerdown',e=>{if(state==='cat'){catDrag=true;lt.id=e.pointerId;lt.x=e.clientX;lt.y=e.clientY;try{cv.setPointerCapture(e.pointerId)}catch(err){}return}
  if(e.pointerType!=='touch'||state!=='play')return;lt.id=e.pointerId;lt.x=e.clientX;lt.y=e.clientY;try{cv.setPointerCapture(e.pointerId)}catch(err){}});
cv.addEventListener('pointermove',e=>{if(e.pointerId!==lt.id)return;const dx=e.clientX-lt.x,dy=e.clientY-lt.y;lt.x=e.clientX;lt.y=e.clientY;if(state==='cat')catLook(dx,dy);else look(dx*1.5,dy*1.5)});
['pointerup','pointercancel'].forEach(t=>cv.addEventListener(t,e=>{if(e.pointerId===lt.id){lt.id=null;catDrag=false}}));
cv.addEventListener('wheel',e=>{if(state!=='cat'||catInt)return;e.preventDefault();CO.dist=clamp(CO.dist+Math.sign(e.deltaY)*1.2,6,26)},{passive:false});
const joy={x:0,y:0,id:null,cx:0,cy:0},ring=$('#ring'),knob=$('#knob');
function jm(e){let dx=e.clientX-joy.cx,dy=e.clientY-joy.cy;const l=Math.hypot(dx,dy),m=48;if(l>m){dx*=m/l;dy*=m/l}joy.x=dx/m;joy.y=-dy/m;knob.style.transform=`translate(${dx}px,${dy}px)`}
$('#joy').addEventListener('pointerdown',e=>{joy.id=e.pointerId;joy.cx=e.clientX;joy.cy=e.clientY;ring.style.left=(e.clientX-60)+'px';ring.style.top=(e.clientY-60)+'px';ring.style.bottom='auto';try{e.currentTarget.setPointerCapture(e.pointerId)}catch(err){}jm(e)});
$('#joy').addEventListener('pointermove',e=>{if(e.pointerId===joy.id)jm(e)});
['pointerup','pointercancel'].forEach(t=>$('#joy').addEventListener(t,e=>{if(e.pointerId!==joy.id)return;joy.id=null;joy.x=joy.y=0;knob.style.transform='';ring.style.left='';ring.style.top='';ring.style.bottom=''}));
$('#tAct').onclick=()=>act();$('#tMenu').onclick=openPause;$('#tBook').onclick=()=>openBook();
$('#tRun').onclick=e=>{runT=!runT;e.currentTarget.classList.toggle('on',runT)};

/* ---------- Spieler ---------- */
const seatV=new THREE.Vector3();
function updP(dt){
  if(P.seat>=0){const v=V[P.seat],s=v.seat;seatV.set(P.pass?-s.x:s.x,s.y,s.z);v.g.updateMatrixWorld();v.g.localToWorld(seatV);cam.position.copy(seatV);cam.rotation.set(P.pitch,P.yaw+v.g.rotation.y,0);return}
  let mx=(K.KeyD||K.ArrowRight?1:0)-(K.KeyA||K.ArrowLeft?1:0)+joy.x,mz=(K.KeyW||K.ArrowUp?1:0)-(K.KeyS||K.ArrowDown?1:0)+joy.y;const l=Math.hypot(mx,mz);if(l>1){mx/=l;mz/=l}
  const run=K.ShiftLeft||K.ShiftRight||runT,sp=run?5.6:2.9,fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
  // in kleinen Schritten bewegen, damit Treppenstufen sauber erkannt werden
  const n=Math.max(1,Math.ceil(sp*dt/.12));
  for(let k=0;k<n;k++){P.x+=(fx*mz+rx*mx)*sp*dt/n;P.z+=(fz*mz+rz*mx)*sp*dt/n;FW.collideXZ(P,.32);const f=FW.floorAt(P.x,P.z,P.y);if(f>P.y)P.y=f}
  if(FW.pushP)FW.pushP(P);
  P.x=clamp(P.x,-230,230);P.z=clamp(P.z,-90,90);
  const f=FW.floorAt(P.x,P.z,P.y);
  if(P.y>f+.001){P.vy-=9.81*dt;P.y=Math.max(f,P.y+P.vy*dt);if(P.y===f)P.vy=0}else P.vy=0;
  const mv=Math.min(1,l);P.bob+=dt*sp*2.4*mv;
  const ty=P.y+1.68;P.eyeY+=(ty-P.eyeY)*Math.min(1,dt*(ty>P.eyeY?14:30));
  cam.position.set(P.x,P.eyeY+Math.sin(P.bob)*.03*mv,P.z);cam.rotation.set(P.pitch,P.yaw,0)}
let curAct=null;
function findAct(){if(P.seat>=0)return null;const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);let best=null,bd=1e9;
  for(const a of acts){if(Math.abs((a.y||0)-P.y)>1.6)continue;if(a.on&&!a.on())continue;let d,tx,tz;if(a.dist){[d,tx,tz]=a.dist(P)}else{tx=a.x;tz=a.z;d=Math.hypot(P.x-tx,P.z-tz)}if(d>a.r)continue;
    const vx=tx-P.x,vz=tz-P.z,vl=Math.hypot(vx,vz)||1,dot=(vx*fx+vz*fz)/vl;if(d>.9&&dot<.35)continue;const sc=d-dot;if(sc<bd){bd=sc;best=a}}return best}

/* ---------- Welt-Update: Tag und Nacht, Tore, Fahrzeuge ---------- */
const skyN=lin('#0a1020'),skyD=lin('#8fbbe0'),skyK=lin('#e39068'),sunW=lin('#fff1dc'),sunK=lin('#ffad72'),moonC=lin('#a6b8ff'),hemD=lin('#cfe0ff'),hemN=lin('#3a4a78'),tc=new THREE.Color(),sp=new THREE.Vector3(),foc=new THREE.Vector3();
let envT=0,nfNow=0;
function env(min,dt,now){
  const f=(((min%1440)+1440)%1440)/1440,a=(f-.25)*Math.PI*2,e=Math.sin(a);
  const dayF=ss(-.1,.22,e),dusk=Math.max(0,1-Math.abs(e-.03)/.2);
  tc.copy(skyN).lerp(skyD,dayF).lerp(skyK,dusk*.55);scene.background.copy(tc);scene.fog.color.copy(tc);MAT.winI.color.copy(tc);
  sp.set(Math.cos(a)*90,Math.sin(a)*90,45);
  foc.set(Math.round(cam.position.x),0,Math.round(cam.position.z));
  if(e>-.02){sun.position.copy(foc).add(sp);sun.intensity=2.5*ss(-.02,.16,e);sun.color.copy(sunW).lerp(sunK,dusk)}
  else{sun.position.copy(foc).sub(sp);sun.position.y=Math.abs(sun.position.y-foc.y)+foc.y;sun.intensity=.32*ss(.02,.2,-e);sun.color.copy(moonC)}
  sun.target.position.copy(foc);
  FW.gfx.setSky(sp,dayF,dusk,now);
  hemi.intensity=.16+.5*dayF;hemi.color.copy(hemN).lerp(hemD,dayF);
  const nf=1-dayF;nfNow=nf;MAT.winO.emissiveIntensity=nf*1.25;MAT.slamp.emissiveIntensity=nf*3.2;houseMats.forEach(m=>m.emissiveIntensity=nf*1.1);
  FW.expo=1.05+nf*.25;
  // Spiegelungen der Umgebungskarte nachts abschwächen
  envT-=dt;if(envT<=0){envT=.5;const k=.18+.82*dayF;FW.allMats().forEach(m=>{if(m.userData.env!==undefined&&m.envMapIntensity!==undefined)m.envMapIntensity=m.userData.env*k})}
  FW.gates.forEach(d=>{const dir=Math.sign(d.target-d.open);d.open=clamp(d.open+dir*dt/5.5,0,1);d.m.scale.y=1-d.open*.95;d.led.material.emissive.setHex(d.open>.02&&d.open<.98?0xffa000:d.target?0xff3030:0x22ff66)});
  let flashV=null;V.forEach(v=>{if(v.doorT>0){v.doorT-=dt;if(v.doorT<=0)VEH.setDoor(v,false,true)}VEH.update(v,dt,now);if(v.blueOn)flashV=v});
  FW.updWorld(now,nf,flashV);
}

/* ---------- Hauptschleife ---------- */
let last=performance.now(),menuMin=16.8*60,lastM=-1,autoT=0;
const hint=$('#hint'),tAct=$('#tAct');
function loop(nowMs){requestAnimationFrame(loop);const dt=Math.min(.05,(nowMs-last)/1000);last=nowMs;const now=nowMs/1000;
  if(state==='cat'){catCam(dt,now);FW.gfx.render(CS,cam);return}
  step(dt,now);FW.gfx.render(scene,cam)}
// Ein Simulationsschritt ohne Zeichnen (auch für automatische Tests: __fw.sim)
function step(dt,now){let m;
  // FW.tsOverride: während der Alarmierung läuft die Zeit langsamer (Ausrücken in Echtzeitnähe)
  if(state==='play'){G.min+=dt*(FW.tsOverride!=null?FW.tsOverride:TS[S.ts]);techTick();checkDay();FW.emit('tick',dt);updP(dt);autoT+=dt;if(autoT>120){autoT=0;if(!(FW.alarmActive&&FW.alarmActive())&&save(false))toast('Automatisch gespeichert')}m=G.min}
  else if(state==='panel'){m=G.min}
  else{menuMin+=dt*.6;m=menuMin;const a=now*.045;cam.position.set(2+Math.cos(a)*44,11+Math.sin(a*.7)*2,2+Math.sin(a)*30+8);cam.lookAt(0,2.4,-6)}
  env(m,dt,now);
  const py=state==='menu'||state==='boot'?0:P.y;
  FW.lightPool.update(dt,cam.position.x,py,cam.position.z,nfNow);
  if(state==='play'||state==='menu'){const L=FW.actors?[P,...FW.actors()]:[P];FW.updDoors(dt,L);FW.updSlide(dt,L)}
  FW.emit('frame',dt,now);
  if(state==='play'||state==='panel'){const mm=Math.floor(G.min);if(mm!==lastM){lastM=mm;drawAM(G.min);FW.clocks.forEach(t=>t.userData.f());hudUpd()}
    if(state==='play'){curAct=findAct();const h=P.seat>=0?(V[P.seat].home&&!V[P.seat].lock?(coarse?'Benutzen: ':'<kbd>E</kbd>')+'Aussteigen':esc(V[P.seat].lock||'Alarmfahrt')):curAct?(coarse?'':'<kbd>E</kbd>')+esc(curAct.label()):'';if(h!==hint.innerHTML)hint.innerHTML=h;tAct.classList.toggle('dim',!curAct&&P.seat<0)}else if(hint.innerHTML)hint.innerHTML=''}}
let hudZone='';
function hudUpd(){$('#hName').textContent='Feuerwache '+G.name;$('#hTime').textContent=wday()+', Tag '+day()+' · '+clock()+' Uhr';$('#hMoney').textContent=fmtE(G.budget);$('#hGear').textContent=G.gear?'In Einsatzkleidung':'In Dienstkleidung';
  const z=P.seat>=0?V[P.seat].t.name+' · Fahrerhaus':(FW.zoneAt(P.x,P.z,P.y)||['Außengelände'])[0];if(z!==hudZone){hudZone=z;$('#hZone').textContent=z}
  const n=openTasks();$('#hTask').textContent=n?n+' offene Arbeiten in der Wache':'Wache vollständig einsatzbereit';$('#hTask').className=n?'warn':'';
  const away=V.filter(v=>!v.home).length,nd=V.filter(v=>v.home&&v.need).length,off=V.filter(v=>v.home&&v.off).length,hs=$('#hStat');
  hs.textContent=away?away+' Fahrzeug'+(away>1?'e':'')+' im Einsatz':nd?nd+' Fahrzeug'+(nd>1?'e':'')+' nachrüsten':off?off+' Fahrzeug'+(off>1?'e':'')+' abgemeldet':'Alle Fahrzeuge einsatzbereit';hs.className=away?'al':nd||off?'warn':''}
FW.hudUpd=hudUpd;
function checkDay(){const d=day();while(G.lastDay<d){G.lastDay++;const c=dailyCost();G.budget-=c;G.log.push({d:G.lastDay,t:'Laufende Kosten Wache und Fuhrpark',a:-c});toast('Neuer Diensttag · Laufende Kosten '+fmtE(c)+' gebucht');hudUpd()}}
setInterval(()=>{if(state==='play')hudUpd()},500);

/* ---------- Start ---------- */
FW.mergeInto(FW.world);
// Neue Grafik: Oberflächenstruktur und Spiegelung der echten Umgebung (einmalig bei Tageslicht aufgenommen)
FW.gfx.applyNormals();
env(12.5*60,0,0);FW.gfx.captureEnv(new THREE.Vector3(6,2.2,12));
// Alle Materialien erfassen, damit die Umgebungsspiegelung nachts gedimmt wird
scene.traverse(o=>{if(o.material&&!Array.isArray(o.material)&&!('env' in o.material.userData))FW.regMat(o.material)});
FW.applyQ();TXT.forEach(t=>t.userData.f());drawAM(G.min);FW.stationVis();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{TXT.forEach(t=>t.userData.f());drawAM(G.min)});
$('#boot').hidden=true;toMenu();
requestAnimationFrame(loop);
window.__fw={P,G:()=>G,V,gates:FW.gates,act,state:()=>state,openCat,catShow,cat:()=>catCur,catCO:CO,save,applySnap,snap,findAct,FW,sim:(sec,dt=.05)=>{let t=performance.now()/1000;for(let k=0;k<sec/dt;k++){t+=dt;step(dt,t)}}};
})();
