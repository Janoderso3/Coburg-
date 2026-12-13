// Feuerwehr-Simulator – Integrierte Leitstelle (Phase 6)
// Funkverkehr mit Protokoll, Funkton und Vorlesen; Statusmeldungen (FMS) aller Fahrzeuge; Prioritäten;
// Paralleleinsätze, während die Hauptwache gebunden ist (Nachbarwehr oder Warteschlange); Nachforderung;
// Fahrzeuge ab- und anmelden (Status 6); Funkplatz im Wachbüro und Abschnitt „Leitstelle“ im Wachenbuch.
'use strict';
(function(){
const FW=window.FW,{$,esc,S,acts}=FW,V=FW.V,AL=FW.alarm,G=()=>FW.G();
const nowM=()=>G().min;
FW.FMS[5]='Sprechwunsch';FW.FMS[0]='Dringender Sprechwunsch';
const PRT={1:'Menschenleben in Gefahr, Anfahrt mit Sondersignal',2:'Dringend, Anfahrt je nach Lage mit Sondersignal',3:'Nicht zeitkritisch, wird zurückgestellt, wenn die Wache gebunden ist'};

/* ---------- Zustand und Speichern ---------- */
// G.ls: log (Funkprotokoll), q (Warteschlange), par (Paralleleinsätze), next (nächster Paralleleinsatz), qAt, off (abgemeldete Stellplätze)
function initG(g){if(!g.ls)g.ls={};const l=g.ls;['log','q','par','off'].forEach(k=>{if(!Array.isArray(l[k]))l[k]=[]});if(l.next===undefined)l.next=null;if(l.qAt===undefined)l.qAt=null}
function applyOff(g){V.forEach(v=>{v.off=g.ls.off.includes(v.bay);if(v.home)v.fms=v.off?6:v.fms===6?2:v.fms})}
const last=new Map(),recent=[];
function clear(){last.clear();recent.length=0;draw()}
FW.on('fresh',g=>{initG(g);applyOff(g);clear()});
FW.on('snap',(s,g)=>{s.ls=g.ls});
FW.on('load',(g,s)=>{g.ls=s.ls||null;initG(g);applyOff(g);clear()});
FW.on('reset',clear);

/* ---------- Funk ---------- */
const sender=v=>v.nb?{f:v.call,n:v.nbName}:{f:AL.callName(v),n:v.t.name};
const wache=()=>({f:'Florian '+G().name,n:'Wache '+G().name});
// Funkspruch eintragen. from: {f: Funkrufname, n: Kurzname} oder null für die Leitstelle.
// o.k: 'ls' (Leitstelle), 'fz' (Fahrzeug, Wache), 'fms' (Statusmeldung); o.hud: im Spielbild zeigen; o.mute: nicht vorlesen
function funk(from,t,o={}){const g=G();if(!g||!g.ls)return;const f=from||{f:'Leitstelle',n:'Leitstelle'},k=o.k||(from?'fz':'ls');
  const e={d:FW.day(),c:FW.clock(),f:f.f,n:f.n,t,k};g.ls.log.unshift(e);if(g.ls.log.length>150)g.ls.log.length=150;
  if(o.hud!==false){recent.push({e,at:performance.now()});if(recent.length>8)recent.shift();draw()}
  if(k!=='fms'&&listening()){beep();if(!o.mute)speak(e)}
  if(FW.bookCur&&FW.bookCur()==='ls')FW.renderBook()}
FW.funk=funk;FW.funkV=(v,t,o)=>funk(sender(v),t,o);
// Lagemeldung: Status 5, Sprechaufforderung der Leitstelle, dann die Meldung
FW.funkLage=(v,t)=>{watch();const s=sender(v);funk(s,'Status 5 · '+FW.FMS[5],{k:'fms'});setTimeout(()=>funk(null,s.f+', kommen'),1400);setTimeout(()=>funk(s,'Lagemeldung: '+t),3000)};
// Mithören im Fahrzeug und in den Gebäuden (Funkmeldeempfänger, Funkplatz)
function listening(){const P=FW.P;if(FW.state()!=='play'&&FW.state()!=='panel')return false;return P.seat>=0||!!FW.zoneAt(P.x,P.z,P.y)}
function beep(){if(!S.snd||!FW.actx)return;const c=FW.actx();if(!c||c.state!=='running')return;const t0=c.currentTime+.02;
  // Rauschsperre öffnet (kurzes Rauschen), danach Quittungston
  const b=c.createBuffer(1,(c.sampleRate*.12)|0,c.sampleRate),d=b.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=(Math.random()*2-1)*(1-i/d.length);
  const n=c.createBufferSource(),bp=c.createBiquadFilter(),gn=c.createGain();n.buffer=b;bp.type='bandpass';bp.frequency.value=1800;bp.Q.value=.8;gn.gain.value=.05;n.connect(bp);bp.connect(gn);gn.connect(c.destination);n.start(t0);
  const o=c.createOscillator(),og=c.createGain();o.frequency.value=1250;og.gain.setValueAtTime(0,t0);og.gain.setValueAtTime(.03,t0+.13);og.gain.setValueAtTime(0,t0+.21);o.connect(og);og.connect(c.destination);o.start(t0+.1);o.stop(t0+.26)}
const spoken=e=>((e.k==='ls'?'Leitstelle. ':e.f+' für Leitstelle. ')+e.t).replace(/(\d+)\/(\d+)-(\d+)/g,'$1 $2 $3').replace(/(\d+)\/(\d+)/g,'$1 $2')
  .replace(/THL/g,'T H L').replace(/BMA/g,'B M A').replace(/ABC/g,'A B C').replace(/\bDLK\b/g,'Drehleiter').replace(/\bRW\b/g,'Rüstwagen').replace(/\bELW\b/g,'E L W').replace(/ · /g,', ');
function speak(e){if(!S.snd||!S.funk||!window.speechSynthesis)return;try{if(speechSynthesis.pending)return;const u=new SpeechSynthesisUtterance(spoken(e));u.lang='de-DE';u.rate=1.08;u.pitch=e.k==='ls'?.85:1.1;u.volume=.85;
  const vo=speechSynthesis.getVoices().filter(x=>/^de/i.test(x.lang));if(vo.length)u.voice=vo[e.k==='ls'?0:vo.length-1];speechSynthesis.speak(u)}catch(_){}}
FW.on('settings',()=>{if(!S.funk&&window.speechSynthesis)try{speechSynthesis.cancel()}catch(_){}});
// Funkzeilen im Spielbild
const box=document.createElement('div');box.id='funk';$('#hud').append(box);
function draw(){const now=performance.now();while(recent.length&&now-recent[0].at>15000)recent.shift();
  box.innerHTML=recent.slice(-4).map(r=>`<div class="fk ${r.e.k}" style="opacity:${Math.min(1,(15000-(now-r.at))/1500).toFixed(2)}"><b>${esc(r.e.n)}</b>${esc(r.e.t)}</div>`).join('')}
setInterval(()=>{if(recent.length||box.firstChild)draw()},500);

/* ---------- Statusmeldungen (FMS) aller Fahrzeuge ---------- */
const all=()=>FW.nbVeh?V.concat(FW.nbVeh()):V;
function watch(){const A=AL.get(),P=FW.P;
  all().forEach(v=>{if(!v.nb&&v.off&&v.home&&v.fms!==6)v.fms=6;const f=v.fms,p=last.get(v);last.set(v,f);if(p===undefined||p===f)return;
    const rel=!v.nb||(A&&v.job&&v.job.A===A)||Math.abs(P.x-v.st.x)<120;
    funk(sender(v),'Status '+f+' · '+(FW.FMS[f]||''),{k:'fms',hud:rel})})}

/* ---------- Alarmierung der Hauptwache ---------- */
FW.on('alarm',A=>{funk(null,'Alarm für Florian '+G().name+': '+A.t.sw+' '+A.t.n+', '+A.addr+' · Priorität '+A.pr,{mute:true});schedPar(G())});
FW.on('alarmEnd',()=>{G().ls.qAt=nowM()+4});

/* ---------- Paralleleinsätze, während die Hauptwache gebunden ist ---------- */
function schedPar(g){const r=AL.RATE();g.ls.next=r?g.min-Math.log(1-Math.random())/r:null}
function par(){const g=G(),A=AL.get();if(!A||!S.inc||g.ls.next==null||g.min<g.ls.next)return;schedPar(g);
  const t=AL.pickType(),pl=AL.place(t),pr=AL.prio(t),mi=(Math.random()*t.msg.length)|0;
  const rec={d:FW.day(),c:FW.clock(),sw:t.sw,n:t.n,addr:pl.addr,pr,how:''};
  funk(null,'Neuer Einsatz '+t.sw+' '+t.n+', '+pl.addr+'. Florian '+g.name+' ist im Einsatz gebunden');
  if(pr===3){g.ls.q.push({k:t.k,addr:pl.addr,dist:pl.dist,mi,t0:g.min,pr});rec.how='Zurückgestellt, bis die Feuerwache '+g.name+' wieder frei ist';
    setTimeout(()=>funk(null,t.sw+' '+t.n+' ist nicht zeitkritisch und wird zurückgestellt'),2500)}
  else{const v=FW.nb?FW.nb.take(t,pl,'Paralleleinsatz, die Feuerwache '+g.name+' war im Einsatz gebunden.'):null;rec.how=v?'Übernommen durch '+v.nbName:'Übernommen durch eine Feuerwehr der Nachbargemeinde'}
  g.ls.par.unshift(rec);if(g.ls.par.length>30)g.ls.par.length=30}

/* ---------- Warteschlange ---------- */
const typeOf=it=>AL.IT.find(x=>x.k===it.k);
function qDrop(it){const q=G().ls.q,i=q.indexOf(it);if(i>=0)q.splice(i,1)}
function qHand(it,txt){qDrop(it);const t=typeOf(it);if(t&&FW.nb)FW.nb.take(t,it,txt)}
function qStart(it){const t=typeOf(it);qDrop(it);if(!t)return;G().ls.qAt=null;
  funk(null,'Florian '+G().name+', Einsatz aus der Warteschlange: '+t.sw+' '+t.n+', '+it.addr);AL.startQ(t,it)}
function queue(){const g=G(),q=g.ls.q;if(!q.length)return;
  // zu lange zurückgestellt: Nachbarwehr übernimmt
  q.slice().forEach(it=>{if(g.min-it.t0>120)qHand(it,'Aus der Warteschlange der Leitstelle übernommen, die Feuerwache '+g.name+' war zu lange gebunden.')});
  if(!q.length||AL.get()||!AL.free())return;if(g.ls.qAt==null)g.ls.qAt=g.min+2;if(g.min>=g.ls.qAt)qStart(q[0])}
// Ruhen oder Arbeiten endet, wenn ein zurückgestellter Einsatz ansteht
const cut0=FW.cutWork;FW.cutWork=(m0,d)=>{let r=cut0(m0,d);const g=G();if(g.ls&&g.ls.q.length&&!AL.get()&&AL.free()){const at=g.ls.qAt!=null?g.ls.qAt:m0+2;r=Math.min(r,Math.max(0,at-m0))}return r};

/* ---------- Fahrzeuge ab- und anmelden ---------- */
function setOff(v,on){const g=G();v.off=on;g.ls.off=V.filter(x=>x.off).map(x=>x.bay);if(v.home)v.fms=on?6:2;
  funk(wache(),v.t.name+' '+v.f.call+(on?' außer Dienst, nicht einsatzbereit':' wieder einsatzbereit'));FW.hudUpd()}

/* ---------- Takt ---------- */
FW.on('tick',()=>{const g=G();if(!g.ls)initG(g);watch();par();queue()});
FW.on('worked',()=>{watch();par();queue()});

/* ---------- Wachenbuch: Leitstelle ---------- */
const st=(n,txt,warn)=>`<div class="st ${warn?'warn':''}"><i>${n}</i>${txt}</div>`;
function mainCard(A){const m=nowM(),own=A.veh.map(v=>v.t.name+' '+(v.fail?'nicht ausgerückt':v.home&&!v.gone?'alarmiert':'Status '+v.fms)),nb=FW.nb?FW.nb.U.filter(v=>v.job&&v.job.A===A).map(v=>v.nbName+' '+(v.ph==='turnout'?'alarmiert':'Status '+v.fms)):[];
  return`<div class="vc"><h3>${esc(A.t.sw)} · ${esc(A.t.n)}</h3><div class="note">${esc(A.addr)} · Alarm ${FW.clock(A.t0)} Uhr</div>${FW.row('Priorität',A.pr+' · '+PRT[A.pr])}${FW.row('Kräfte',esc(own.concat(nb).join(', ')))}${A.hold!=null?FW.row('Lage','Einsatzleiter wartet auf nachgeforderte Kräfte, noch etwa '+Math.max(1,Math.ceil(A.hold-m))+' min'):''}</div>`}
function nbCards(){if(!FW.nb)return'';const jobs=new Map();FW.nb.U.forEach(v=>{if(v.job&&v.ph!=='home'&&v.job.k!=='A'){if(!jobs.has(v.job))jobs.set(v.job,[]);jobs.get(v.job).push(v)}});
  return[...jobs].map(([j,vs])=>`<div class="vc"><h3>${esc(j.sw)} · ${esc(j.n)}</h3><div class="note">${esc(j.addr||'')}</div>${FW.row('Kräfte',esc(vs.map(v=>v.nbName+' '+(v.ph==='turnout'?'alarmiert':'Status '+v.fms)).join(', ')))}</div>`).join('')}
function qCards(){const g=G(),A=AL.get(),can=!A&&AL.free();
  return g.ls.q.map((it,i)=>{const t=typeOf(it);if(!t)return'';return`<div class="vc"><h3>${esc(t.sw)} · ${esc(t.n)} · zurückgestellt</h3><div class="note">${esc(it.addr)} · gemeldet ${FW.clock(it.t0)} Uhr · wartet seit ${Math.round(nowM()-it.t0)} min</div>${FW.row('Priorität',it.pr+' · '+PRT[it.pr])}
    <div class="btns"><button class="b" data-ls="qnow:${i}"${can?'':' disabled'}>Jetzt übernehmen</button><button class="b" data-ls="qnb:${i}">An Nachbarwehr abgeben</button></div></div>`}).join('')}
function nachCard(A){if(!A||A.t.k==='probe'||A.player||!FW.nb)return'';const m=nowM();
  if(!AL.canNach())return`<h3>Kräfte nachfordern</h3><p class="note">Der Einsatzleiter vor Ort hat seine Maßnahme bereits gewählt.</p>`;
  const en=AL.enroute(),fr=FW.nb.free();
  return`<h3>Kräfte nachfordern</h3><p class="note">Nachgeforderte Kräfte zählen, wenn sie eintreffen, bevor der Einsatzleiter entscheidet. Er hält die Lage und wartet auf anfahrende Kräfte, wenn sie eine deutlich bessere Maßnahme ermöglichen.</p>
  ${en.map(v=>st(3,esc(v.nbName)+' nachgefordert · Eintreffen in etwa '+Math.max(1,Math.ceil(FW.nb.etaOf(v)-m))+' min',true)).join('')}
  ${fr.length?fr.map(v=>`<div class="row nrow"><span>${esc(v.nbName)} · ${esc(v.t.crew)}</span><span><button class="mini" data-ls="nach:${FW.nb.U.indexOf(v)}">Nachfordern · ${Math.round(FW.nb.eta(v,A.dist,A.addr))} min</button></span></div>`).join(''):'<p class="note">Alle Fahrzeuge der Nachbarwehren sind im Einsatz.</p>'}`}
function vehCard(){const g=G();return`<h3>Fahrzeuge der Feuerwache ${esc(g.name)}</h3>`+V.map(v=>{const btn=v.home&&!v.alarm?`<button class="mini" data-ls="${v.off?'on':'off'}:${v.bay}">${v.off?'Anmelden · Status 2':'Abmelden · Status 6'}</button>`:'';
  return`<div class="row nrow"><span><span class="fmsb f${v.fms}">${v.fms}</span>${esc(v.t.name)} · ${esc(AL.callName(v))} · ${esc(FW.fmsTxt(v)||'')}</span><span>${btn}</span></div>`}).join('')+
  (FW.nb?'<h3>Fahrzeuge der Nachbarwehren</h3>'+FW.nb.U.map(v=>FW.row(`<span class="fmsb f${v.fms}">${v.fms}</span>${esc(v.nbName)} · ${esc(v.call)}`,esc(v.ph==='turnout'?'Alarmiert, Besatzung rückt an':FW.FMS[v.fms]||''))).join(''):'')}
function render(){const g=G(),A=AL.get(),L=g.ls.log;
  const run=(A&&A.t.k!=='probe'?mainCard(A):'')+nbCards()+qCards();
  return`<p>Die Integrierte Leitstelle nimmt Notrufe an, vergibt Einsatzstichwort und Priorität und alarmiert nach der Alarm- und Ausrückeordnung. Ist die Feuerwache gebunden, übernimmt sie neue Einsätze mit der Nachbarwehr oder stellt nicht zeitkritische Einsätze zurück.</p>
  ${FW.row('Priorität 1',PRT[1])}${FW.row('Priorität 2',PRT[2])}${FW.row('Priorität 3',PRT[3])}
  <h3>Laufende Einsätze</h3>${run||'<p>Zurzeit keine laufenden Einsätze.</p>'}
  ${nachCard(A)}${vehCard()}
  <h3>Funkprotokoll</h3>${L.length?'<div class="flog">'+L.slice(0,40).map(e=>`<div class="fl ${e.k}"><span>Tag ${e.d}, ${e.c}</span><b>${esc(e.f)}</b>${esc(e.t)}</div>`).join('')+'</div>':'<p>Noch kein Funkverkehr.</p>'}
  <h3>Paralleleinsätze</h3>${g.ls.par.length?g.ls.par.slice(0,12).map(r=>`<div class="vc"><h3>${esc(r.sw)} · ${esc(r.n)}</h3><div class="note">Tag ${r.d}, ${r.c} Uhr · ${esc(r.addr)} · Priorität ${r.pr}</div><div class="note">${esc(r.how)}</div></div>`).join(''):'<p>Noch keine Einsätze, während die Wache gebunden war.</p>'}`}
function click(b){const a=b.dataset.ls;if(!a)return;const[k,x]=a.split(':'),i=+x,g=G();
  if(k==='off'||k==='on'){const v=V[i];if(v&&v.home&&!v.alarm)setOff(v,k==='off')}
  else if(k==='nach'){const u=FW.nb.U[i];if(u&&u.ph==='home'&&AL.canNach())AL.nach(u)}
  else if(k==='qnb'){const it=g.ls.q[i];if(it)qHand(it,'Von der Wachleitung an die Nachbarwehr abgegeben.')}
  else if(k==='qnow'){const it=g.ls.q[i];if(it&&!AL.get()&&AL.free()){FW.resume();setTimeout(()=>qStart(it),300);return}}
  FW.renderBook()}
FW.bookTab('ls','Leitstelle',render,click);

/* ---------- Funkplatz im Wachbüro, Taste L ---------- */
acts.push({x:-10.6,z:-5.9,r:1.3,label:()=>'Funkplatz · Leitstelle und Funkverkehr',run:()=>FW.openBook('ls')});
addEventListener('keydown',e=>{if(e.code==='KeyL'&&FW.state()==='play'&&!e.repeat)FW.openBook('ls')});

initG(G());
FW.lsWatch=watch;
FW.ls={funk,setOff,queue:()=>G().ls.q,qStart,par,schedPar};
})();
