// Feuerwehr-Simulator – Alarmierung und Einsätze (Phase 5, Teile von Phase 3 und 6)
// Zufällige Einsätze mit Stichwort und Alarm- und Ausrückeordnung, Gong und Durchsage,
// Alarmmonitor, Tore mit Alarmautomatik, Personal läuft zu den Fahrzeugen, Ausrücken über den
// Vorplatz, Statusmeldungen, Mitfahren als Einheitsführer mit Einsatzentscheidung, Rückkehr mit
// Rückwärtseinparken, Einsatzberichte, Kostenersatz und Verdienstausfall.
'use strict';
(function(){
const FW=window.FW,{$,esc,S,clamp,fmtE,pad}=FW,V=FW.V,VEH=FW.VEH,CR=FW.crew,has=CR.has;
const G=()=>FW.G();

/* ---------- Ton: Gong, Martinshorn, Motor, Rückfahrwarner, Durchsage ---------- */
const AU={c:null};
function actx(){if(!S.snd)return null;try{if(!AU.c){const C=window.AudioContext||window.webkitAudioContext;if(!C)return null;const c=AU.c=new C();
  AU.out=c.createGain();AU.out.gain.value=.8;AU.out.connect(c.destination);
  // Martinshorn: Folgetonhorn a1/d2 (440/587 Hz) nach DIN 14610
  AU.sir=c.createOscillator();AU.sir.type='sawtooth';AU.sir.frequency.value=440;const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=2400;AU.sirG=c.createGain();AU.sirG.gain.value=0;AU.sir.connect(lp);lp.connect(AU.sirG);AU.sirG.connect(AU.out);AU.sir.start();
  // Dieselmotor
  AU.eng=c.createOscillator();AU.eng.type='sawtooth';AU.eng.frequency.value=38;const el=c.createBiquadFilter();el.type='lowpass';el.frequency.value=180;AU.engG=c.createGain();AU.engG.gain.value=0;AU.eng.connect(el);el.connect(AU.engG);AU.engG.connect(AU.out);AU.eng.start();
  // Rückfahrwarner
  AU.bp=c.createOscillator();AU.bp.type='square';AU.bp.frequency.value=1150;AU.bpG=c.createGain();AU.bpG.gain.value=0;AU.bp.connect(AU.bpG);AU.bpG.connect(AU.out);AU.bp.start()}
  if(AU.c.state==='suspended')AU.c.resume();return AU.c}catch(e){return null}}
addEventListener('pointerdown',()=>actx(),{passive:true});addEventListener('keydown',()=>actx());
function gong(){const c=actx();if(!c)return;const t0=c.currentTime+.05;
  for(let r=0;r<2;r++)[[784,0],[659.3,.5],[523.3,1]].forEach(([f,d])=>{const t=t0+r*2.1+d,o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),g2=c.createGain();
    o.frequency.value=f;o2.frequency.value=f*2.76;g2.gain.value=.18;o.connect(g);o2.connect(g2);g2.connect(g);g.connect(AU.out);
    g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.42,t+.012);g.gain.exponentialRampToValueAtTime(.001,t+1.7);o.start(t);o2.start(t);o.stop(t+1.75);o2.stop(t+1.75)})}
function say(t){if(!S.snd||!S.voice||!window.speechSynthesis)return;try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='de-DE';u.rate=.98;const vo=speechSynthesis.getVoices().find(x=>/^de/i.test(x.lang));if(vo)u.voice=vo;speechSynthesis.speak(u)}catch(e){}}
let sirT=0,sirHi=false,bpT=0;
function sound(dt){if(!AU.c||AU.c.state!=='running')return;const c=AU.c,cp=FW.cam.position,now=c.currentTime;
  if(!S.snd){AU.sirG.gain.setTargetAtTime(0,now,.05);AU.engG.gain.setTargetAtTime(0,now,.05);AU.bpG.gain.setTargetAtTime(0,now,.02);return}
  let sg=0,eg=0,bg=0;const P=FW.P;
  const all=FW.nbVeh?V.concat(FW.nbVeh()):V;
  all.forEach(v=>{if(!v.g.visible)return;const inV=!v.nb&&P.seat===v.bay;const d=inV?6:Math.hypot(v.g.position.x-cp.x,v.g.position.z-cp.z);
    if(v.horn)sg=Math.max(sg,inV?.1:.35*Math.max(0,1-d/260)**2);
    if(v.run)eg=Math.max(eg,(inV?.1:.22)*Math.max(0,1-d/90)*(.6+Math.min(1,(v.mv?v.mv.sp:0)/12)*.4));
    if(v.mv&&v.mv.kind==='rev'&&v.mv.sp>.05)bg=Math.max(bg,.08*Math.max(0,1-d/45))});
  sirT-=dt;if(sirT<=0){sirT=.62;sirHi=!sirHi;AU.sir.frequency.setTargetAtTime(sirHi?587:440,now,.012)}
  bpT=(bpT+dt)%1;
  AU.sirG.gain.setTargetAtTime(sg,now,.08);AU.engG.gain.setTargetAtTime(eg,now,.2);AU.bpG.gain.setTargetAtTime(bpT<.5?bg:0,now,.01);
  const mv=all.find(v=>v.mv&&v.run);if(mv)AU.eng.frequency.setTargetAtTime(36+Math.min(1,mv.mv.sp/14)*30,now,.3)}

/* ---------- Einsatzarten ---------- */
// rq: agt (Atemschutzgeräteträger), pa (Pressluftatmer auf den Fahrzeugen), n (Kräfte), tf (Trupp- oder Gruppenführer),
//     dev (Gerät nicht über der Prüffrist), veh (Fahrzeugtyp vor Ort), load (Material auf den Fahrzeugen)
// use: Verbrauch, der nach dem Einsatz nachgerüstet wird; dev: benutzte Geräte (danach Prüfung fällig)
const IT=[
 {k:'b1',sw:'B 1',n:'Kleinbrand',w:16,pref:['lf10','hlf20'],nv:1,urg:1,pl:'ort',tr:'bb',
  msg:['Brennender Müllcontainer an der Grundschule','Brennende Hecke, der Anrufer versucht selbst zu löschen','Rauch aus einem Altpapiercontainer'],
  lage:'Offene Flammen und starker Rauch. Keine Personen in Gefahr, das Feuer droht auf einen Carport überzugreifen.',
  o:[{t:'Schnellangriff unter Atemschutz',d:'Ein Trupp unter Atemschutz löscht mit dem Schnellangriffsschlauch aus dem Löschwassertank.',rq:{agt:2,pa:2},p:.95,dur:35,use:{pa:2},ok:'Das Feuer ist nach wenigen Minuten gelöscht. Einsatzstelle an die Polizei übergeben.',bad:'Der Brand greift auf den Carport über, bevor er gelöscht ist.'},
     {t:'Löschen ohne Atemschutz',d:'Schnell, aber der Trupp arbeitet im Brandrauch.',rq:{n:2},p:.62,dur:25,use:{},ok:'Das Feuer ist gelöscht, der Trupp hatte Glück mit der Windrichtung.',bad:'Ein Feuerwehrangehöriger atmet Brandrauch ein und wird vom Rettungsdienst untersucht.',rep:-1},
     {t:'Ablöschen und mit Wärmebildkamera nachkontrollieren',d:'Gründlich: Brandgut auseinanderziehen, Glutnester mit der Wärmebildkamera suchen.',rq:{agt:2,pa:2,dev:'wbk'},p:.99,dur:55,use:{pa:2,hose:1},dev:['wbk'],ok:'Gelöscht und alle Glutnester gefunden, keine Rückzündung.',bad:'Trotz Nachkontrolle glimmt der Container später erneut.'}]},
 {k:'b3',sw:'B 3',n:'Wohnungsbrand, Person in Gefahr',w:5,pref:['hlf20','lf10','mtf'],nv:3,urg:1,pl:'ort',tr:'as',
  msg:['Rauch aus dem Fenster im 1. Obergeschoss, Bewohnerin noch in der Wohnung','Küchenbrand im Mehrfamilienhaus, eine Person wird vermisst'],
  lage:'Dichter Rauch aus einem Fenster im 1. Obergeschoss. Nachbarn berichten von einer Person in der Wohnung. Die Drehleiter der Nachbarwehr ist alarmiert.',
  o:[{t:'Innenangriff mit Menschenrettung',d:'Angriffstrupp unter Atemschutz mit C-Rohr sucht die Person, Sicherheitstrupp steht bereit (FwDV 7).',rq:{agt:4,pa:4,tf:1},p:.88,dur:95,use:{pa:4,hose:6,decke:1},ok:'Die Person wird nach vier Minuten gefunden, gerettet und an den Rettungsdienst übergeben. Brand in der Küche gelöscht.',bad:'Die Person wird gerettet, hat aber eine schwere Rauchgasvergiftung. Die Wohnung brennt aus.'},
     {t:'Menschenrettung über die Drehleiter',d:'Die Drehleiter der Nachbarwehr rettet die Person über den Korb, der Angriffstrupp löscht von innen.',rq:{veh:'dlk23',agt:2,pa:2},p:.94,dur:90,use:{pa:2,hose:4,decke:1},ok:'Die Person wird über den Korb der Drehleiter gerettet und dem Rettungsdienst übergeben. Brand gelöscht.',bad:'Die Rettung über die Drehleiter gelingt, die Person hat aber bereits Rauchgas eingeatmet.'},
     {t:'Rettung über tragbare Leiter, Außenangriff',d:'Die Person wird über die Steckleiter aus dem Fenster gerettet, Brandbekämpfung von außen.',rq:{agt:2,pa:2,dev:'ltr'},p:.72,dur:105,use:{pa:2,hose:4,decke:1},ok:'Rettung über die Steckleiter gelingt. Der Brand wird von außen niedergeschlagen.',bad:'Die Rettung über die Leiter dauert zu lange, die Person wird mit Verletzungen in die Klinik gebracht.'},
     {t:'Riegelstellung, auf Drehleiter warten',d:'Ausbreitung verhindern und die Drehleiter der Nachbarwehr abwarten.',rq:{n:3},p:.35,dur:120,use:{hose:4},ok:'Die Drehleiter trifft schnell ein, die Person wird gerettet.',bad:'Bis zum Eintreffen der Drehleiter vergehen wertvolle Minuten. Die Person wird schwer verletzt gerettet.',rep:-1}]},
 {k:'bma',sw:'B BMA',n:'Brandmeldeanlage',w:12,pref:['hlf20','lf10'],nv:2,urg:1,pl:'bma',tr:'as',fire:.22,
  msg:['Brandmeldeanlage hat ausgelöst, Meldergruppe 4','Rauchmelder der Brandmeldeanlage hat ausgelöst'],
  lage:'Die Brandmelderzentrale zeigt eine ausgelöste Meldergruppe. Der Betreiber ist vor Ort, Rauch ist von außen nicht zu sehen.',
  o:[{t:'Erkundung unter Atemschutz mit Feuerwehrlaufkarte',d:'Ein Trupp unter Atemschutz erkundet den Melderbereich mit Kleinlöschgerät.',rq:{agt:2,pa:2},p:.97,dur:40,use:{pa:2},ok:'Täuschungsalarm durch Staub. Anlage zurückgestellt und an den Betreiber übergeben.',okf:'Entstehungsbrand in einem Technikraum, sofort mit dem Feuerlöscher gelöscht.',bad:'Ein Schwelbrand im Lager wird spät entdeckt, Rauchschaden im Gebäude.'},
     {t:'Erkundung ohne Atemschutz',d:'Schneller, aber ohne Schutz, falls es doch brennt.',rq:{n:2},p:.75,pf:.45,dur:30,use:{},ok:'Täuschungsalarm durch Wasserdampf. Anlage zurückgestellt.',okf:'Ein kleiner Brand wird gefunden und gelöscht.',bad:'Der Trupp gerät in Rauch und muss sich zurückziehen. Erst der zweite Trupp kann löschen.',rep:-1},
     {t:'Auf den Betreiber warten',d:'Der Betreiber prüft den Melder selbst, die Feuerwehr bleibt in Bereitstellung.',rq:{},p:.9,pf:.2,dur:55,use:{},ok:'Täuschungsalarm. Der Betreiber stellt die Anlage zurück.',okf:'Der Betreiber findet einen Kleinbrand, der dann gelöscht wird.',bad:'Während des Wartens breitet sich ein Brand im Lager aus.',rep:-1}],fee:380,feeNote:'Kostenersatz Täuschungsalarm an den Betreiber'},
 {k:'oel',sw:'THL 1',n:'Ölspur',w:14,pref:['lf10','hlf20'],nv:1,urg:0,pl:'str',
  msg:['Ölspur über etwa 400 m nach einem Unfall','Landwirtschaftliche Zugmaschine verliert Hydrauliköl'],
  lage:'Eine Ölspur zieht sich über die Fahrbahn, mehrere Zweiradfahrer sind bereits ins Rutschen geraten.',
  o:[{t:'Ölbindemittel ausbringen und aufnehmen',d:'Absichern, Bindemittel einarbeiten, aufkehren und entsorgen.',rq:{load:{bind:4}},p:.95,dur:75,use:{bind:4,hand:1},ok:'Die Fahrbahn ist wieder sicher befahrbar. Gebundenes Öl entsorgt.',bad:'Das Bindemittel reicht auf der langen Strecke nicht ganz, die Straßenmeisterei muss nachreinigen.',fee:420},
     {t:'Absichern und Fachfirma für Nassreinigung anfordern',d:'Gründlich, dauert aber, bis die Fachfirma eintrifft.',rq:{load:{leit:4}},p:.97,dur:120,use:{},ok:'Die Fachfirma reinigt die Fahrbahn rückstandsfrei.',bad:'Die Fachfirma lässt lange auf sich warten.',fee:180},
     {t:'Nur absichern und an die Straßenmeisterei übergeben',d:'Kurzer Einsatz, die Gefahr bleibt bis zur Reinigung bestehen.',rq:{},p:.7,dur:30,use:{},ok:'Die Straßenmeisterei übernimmt zügig.',bad:'Bis die Straßenmeisterei kommt, stürzt ein Motorradfahrer.',rep:-1}]},
 {k:'tuer',sw:'THL 1',n:'Türöffnung, Person hilflos',w:10,pref:['hlf20','lf10'],nv:1,urg:1,pl:'ort',tr:'eh',
  msg:['Ältere Person reagiert nicht, Nachbarn hören Hilferufe','Hausnotruf ausgelöst, der Bewohner öffnet nicht'],
  lage:'Hinter der Wohnungstür im Erdgeschoss sind leise Hilferufe zu hören. Der Rettungsdienst wartet vor der Tür.',
  o:[{t:'Tür mit Türöffnungswerkzeug öffnen',d:'Schonend mit dem Spezialwerkzeug vom Hilfeleistungslöschfahrzeug.',rq:{veh:'hlf20'},p:.88,dur:30,use:{hand:1},ok:'Die Tür ist nach zwei Minuten offen. Die gestürzte Bewohnerin wird an den Rettungsdienst übergeben.',bad:'Das Schloss ist verstärkt, die Öffnung dauert deutlich länger.',fee:150},
     {t:'Zugang über ein Fenster mit Steckleiter',d:'Ein gekipptes Fenster im Obergeschoss wird über die Leiter geöffnet.',rq:{dev:'ltr'},p:.9,dur:35,use:{},ok:'Über das gekippte Fenster gelangt ein Trupp in die Wohnung und öffnet von innen.',bad:'Das Fenster lässt sich nicht öffnen, am Ende muss doch die Tür geöffnet werden.',fee:150},
     {t:'Tür gewaltsam aufbrechen',d:'Am schnellsten, aber die Tür ist danach zerstört.',rq:{n:2},p:.98,dur:20,use:{},ok:'Die Tür ist sofort offen, die Person wird versorgt. Der Schaden an der Tür ist erheblich.',bad:'Die Tür hält stand, der Zugang dauert.',rep:-1,fee:150}]},
 {k:'baum',sw:'THL 1',n:'Baum auf Fahrbahn',w:9,pref:['hlf20','lf10'],nv:1,urg:0,pl:'str',tr:'th',
  msg:['Baum nach einer Sturmböe quer über der Fahrbahn','Großer Ast blockiert die Ortsverbindungsstraße'],
  lage:'Ein Baum liegt quer über beiden Fahrspuren. Erste Fahrzeuge stauen sich.',
  o:[{t:'Mit der Motorkettensäge zerkleinern',d:'Absichern, Baum zersägen, Fahrbahn räumen und kehren. Schnittschutzausrüstung erforderlich.',rq:{dev:'mks',n:3},p:.95,dur:60,use:{hand:1},dev:['mks'],ok:'Die Straße ist nach einer Stunde wieder frei.',bad:'Der Baum steht unter Spannung, das Sägen dauert lange.'},
     {t:'Mit der Seilwinde von der Fahrbahn ziehen',d:'Die Seilwinde des Hilfeleistungslöschfahrzeugs zieht den Baum an den Rand.',rq:{veh:'hlf20'},p:.86,dur:45,use:{},ok:'Der Baum liegt sicher neben der Fahrbahn, der Bauhof holt ihn ab.',bad:'Der Stamm bricht beim Ziehen, ein Teil muss doch gesägt werden.'},
     {t:'Absichern und den Bauhof anfordern',d:'Die Feuerwehr sperrt ab, der Bauhof räumt.',rq:{},p:.8,dur:90,use:{},ok:'Der Bauhof räumt die Straße.',bad:'Der Bauhof braucht lange, die Straße bleibt über eine Stunde gesperrt.',rep:-1}]},
 {k:'vu',sw:'THL 3',n:'Verkehrsunfall, Person eingeklemmt',w:5,pref:['hlf20','lf10'],nv:2,urg:1,pl:'str',tr:'th',
  msg:['Pkw gegen Baum, der Fahrer ist eingeklemmt','Zusammenstoß zweier Pkw, eine Person eingeklemmt'],
  lage:'Ein Pkw ist frontal gegen einen Baum geprallt. Der Fahrer ist ansprechbar, aber im Fußraum eingeklemmt. Notarzt ist vor Ort.',
  o:[{t:'Große Seitenöffnung mit Rettungssatz',d:'Fahrzeug stabilisieren, Glas managen, B-Säule und Türen mit Schere und Spreizer entfernen.',rq:{veh:['hlf20','rw'],dev:'hrs',n:6},p:.9,dur:80,use:{hand:1,decke:1,pa:2},dev:['hrs'],ok:'Der Fahrer ist nach 25 Minuten patientengerecht befreit und an den Notarzt übergeben.',bad:'Die Befreiung zieht sich, der Notarzt drängt zur Eile.'},
     {t:'Dach abnehmen, patientengerechte Rettung',d:'Mehr Platz für die Rettung mit Spineboard, dauert länger.',rq:{veh:['hlf20','rw'],dev:'hrs',n:6},p:.95,dur:100,use:{hand:1,decke:1,pa:2},dev:['hrs'],ok:'Der Patient wird schonend über das Heck auf dem Spineboard gerettet.',bad:'Das Dach ist verstärkt, die Rettung dauert sehr lange.'},
     {t:'Sofortrettung ohne Gerät',d:'Nur wenn Lebensgefahr besteht: Patient mit Rettungsgriff herausziehen.',rq:{n:2},p:.5,dur:35,use:{hand:1,decke:1},ok:'Der Patient lässt sich befreien, ohne weitere Verletzungen.',bad:'Bei der Sofortrettung wird die Wirbelsäule des Patienten zusätzlich belastet.',rep:-2}],fee:640,feeNote:'Kostenersatz Hilfeleistung Verkehrsunfall'},
 {k:'wasser',sw:'THL 1',n:'Wasser im Keller',w:10,pref:['lf10','hlf20'],nv:1,urg:0,pl:'ort',
  msg:['Wasserrohrbruch, der Keller steht 20 Zentimeter unter Wasser','Nach Starkregen läuft Wasser in den Keller'],
  lage:'Im Keller steht das Wasser knöcheltief, die Heizungsanlage ist in Gefahr.',
  o:[{t:'Keller mit Tauchpumpe auspumpen',d:'Strom abschalten lassen, Tauchpumpe setzen, Wasser abführen.',rq:{dev:'tp'},p:.95,dur:80,use:{hose:2},dev:['tp'],ok:'Der Keller ist leer gepumpt, die Heizung bleibt trocken.',bad:'Die Pumpe saugt Schlamm an und muss mehrmals gereinigt werden.',fee:260},
     {t:'Sandsäcke legen und Wassersauger einsetzen',d:'Zulauf mit Sandsäcken stoppen, Rest absaugen.',rq:{load:{sand:20}},p:.85,dur:100,use:{sand:20},ok:'Der Zulauf ist gestoppt und der Keller trocken.',bad:'Das Wasser drückt unter den Sandsäcken durch.',fee:260},
     {t:'Haupthahn schließen, an Fachfirma verweisen',d:'Kurzer Einsatz, der Eigentümer kümmert sich selbst.',rq:{},p:.8,dur:25,use:{},ok:'Der Eigentümer organisiert eine Fachfirma.',bad:'Der Eigentümer ist mit der Lage überfordert und beschwert sich bei der Gemeinde.',rep:-1}]},
 {k:'gas',sw:'ABC 1',n:'Gasgeruch in Gebäude',w:6,pref:['hlf20','lf10'],nv:2,urg:1,pl:'ort',tr:'as',
  msg:['Starker Gasgeruch im Treppenhaus','Bewohner riecht Gas im Keller, die Heizung ist ausgefallen'],
  lage:'Im Treppenhaus riecht es deutlich nach Gas. Mehrere Bewohner sind noch in ihren Wohnungen.',
  o:[{t:'Räumen, Gas absperren, Messung unter Atemschutz',d:'Gebäude räumen, Zündquellen vermeiden, Hauptabsperreinrichtung schließen, mit dem Mehrgasmessgerät messen.',rq:{veh:'hlf20',agt:2,pa:2},p:.95,dur:60,use:{pa:2},ok:'Undichte Leitung im Keller gefunden, Gas abgesperrt, Gebäude gelüftet und an den Netzbetreiber übergeben.',bad:'Die Messung zeigt hohe Werte, die Räumung dauert, ein Bewohner verweigert das Verlassen.'},
     {t:'Räumen, lüften und Netzbetreiber abwarten',d:'Ohne eigene Messung, der Netzbetreiber übernimmt.',rq:{n:3},p:.82,dur:80,use:{},ok:'Der Netzbetreiber findet das Leck. Niemand wurde verletzt.',bad:'Bis der Netzbetreiber kommt, bleibt das Gebäude lange gesperrt.'},
     {t:'Erkundung ohne Atemschutz',d:'Schnell, aber gefährlich bei hoher Gaskonzentration.',rq:{n:2},p:.6,dur:40,use:{},ok:'Ein offener Gashahn am Herd war die Ursache.',bad:'Der Trupp bekommt Kopfschmerzen und muss vom Rettungsdienst untersucht werden.',rep:-2}]},
 {k:'tier',sw:'THL 1',n:'Tier in Notlage',w:6,pref:['lf10','hlf20'],nv:1,urg:0,pl:'ort',
  msg:['Katze sitzt seit zwei Tagen hoch im Baum','Reh hat sich im Gartenzaun verfangen'],
  lage:'Das Tier ist verängstigt und kommt nicht von selbst frei.',
  o:[{t:'Rettung mit tragbarer Leiter',d:'Steckleiter anstellen, Tier mit Handschuhen sichern.',rq:{dev:'ltr'},p:.86,dur:45,use:{hand:1},ok:'Das Tier ist unverletzt gerettet und beim Besitzer.',bad:'Das Tier flüchtet weiter hinauf, die Rettung dauert.'},
     {t:'Mit Decke sichern, Tierarzt verständigen',d:'Das Tier wird mit einer Decke beruhigt und befreit.',rq:{load:{decke:1}},p:.82,dur:50,use:{decke:1},ok:'Der Tierarzt übernimmt das Tier.',bad:'Das Tier verletzt sich beim Befreien leicht.'},
     {t:'Abwarten',d:'Viele Tiere befreien sich selbst, die Feuerwehr bleibt kurz vor Ort.',rq:{},p:.5,dur:20,use:{},ok:'Das Tier klettert von selbst herunter.',bad:'Der Anrufer ist verärgert, dass nicht geholfen wurde.',rep:-1}]},
];
const PROBE={k:'probe',sw:'Probealarm',n:'Alarmübung',pref:['hlf20','lf10'],nv:2,urg:0,pl:'ort',msg:['Alarmübung zur Überprüfung der Ausrückzeit'],lage:'Übungsalarm.',o:[]};
// Priorität der Leitstelle: 1 Menschenleben in Gefahr, 2 dringend, 3 nicht zeitkritisch
const PRIO={b1:2,b3:1,bma:2,oel:2,tuer:1,baum:2,vu:1,wasser:3,gas:1,tier:3,probe:3};
const prio=t=>PRIO[t.k]||2;
const PAC={hlf20:4,lf10:4,lf20:4,mlf:2,tlf3000:2,rw:2,gwa:0,mtf:0,elw1:0,dlk23:0,gwl:0};
const capOf=v=>{const m=[...v.t.crew.matchAll(/(\d)\/(\d)/g)].pop();return m?+m[1]+ +m[2]:3};

/* ---------- Einsatzorte ---------- */
const STR=['Hauptstraße','Bahnhofstraße','Schulstraße','Gartenstraße','Lindenweg','Am Mühlbach','Bergstraße','Kirchplatz','Rosenauer Straße','Waldweg','Am Sportplatz','Brunnengasse','Ahornweg','Ringstraße'];
const OT=['Oberlinden','Mühlhausen','Eichenrod','Neuses'];
const OBJ=['Seniorenheim Lindenhof','Kunststoffwerk im Gewerbegebiet','Grundschule','Möbelmarkt am Kreisel','Mehrzweckhalle'];
const RD=['Kreisstraße 12','Staatsstraße 2205','Ortsverbindung nach Eichenrod','Bundesstraße, Abfahrt Mühlhausen'];
const pick=a=>a[(Math.random()*a.length)|0];
function place(t){const town=G().name,r=Math.random();
  if(t.pl==='bma')return{addr:pick(OBJ)+', '+pick(STR)+' '+(2+(Math.random()*40|0))+', '+town,dist:.8+Math.random()*2};
  if(t.pl==='str'){const a=pick(RD);return{addr:a+(r<.5?', zwischen '+town+' und '+pick(OT):', Höhe '+pick(OT)),dist:2+Math.random()*5}}
  if(r<.7)return{addr:pick(STR)+' '+(1+(Math.random()*48|0))+', '+town,dist:.5+Math.random()*2.2};
  return{addr:pick(STR)+' '+(1+(Math.random()*30|0))+', '+town+'-'+pick(OT),dist:3+Math.random()*3.5}}

/* ---------- Zustand ---------- */
let A=null;
FW.alarmActive=()=>!!A;
function initG(g){if(!g.al)g.al={next:g.min+40+Math.random()*30,rep:50,list:[],don:Math.floor(g.min/1440)+1}}
initG(G());
FW.on('fresh',initG);
FW.on('snap',(s,g)=>{s.al=Object.assign({},g.al);if(A&&A.t.k!=='probe')s.al.pend={k:A.t.k,mi:A.mi,addr:A.addr,dist:A.dist,t0:A.t0,arr:A.arr,pr:A.pr,q:A.q,wait:A.wait,nach:A.nach.map(v=>v.nbName),crew:A.veh.map(v=>[v.bay,v.crewM.map(m=>m.id)])}});
FW.on('load',(g,s)=>{abort();if(s.al)g.al=Object.assign({},s.al);initG(g);const pd=g.al.pend;delete g.al.pend;if(pd)setTimeout(()=>concludeSaved(pd),50);
  if(g.al.next<g.min+5)g.al.next=g.min+5+Math.random()*20});
FW.on('reset',()=>abort());
function scheduleNext(){const RATE=[0,1/1100,1/480,1/210][S.inc|0];const g=G();if(!RATE){g.al.next=1e12;return}
  let t=g.min;for(let k=0;k<20;k++){t+=-Math.log(1-Math.random())/RATE;const h=Math.floor(((t%1440)+1440)%1440/60);if(h>=6&&h<23||Math.random()<.35)break}
  g.al.next=t}
FW.on('settings',()=>{if(!A&&G().al.next>1e11)scheduleNext();if(!S.inc)G().al.next=1e12;if(!S.snd&&window.speechSynthesis)try{speechSynthesis.cancel()}catch(e){}});
// Ruhen oder Arbeiten endet, wenn währenddessen alarmiert wird
FW.cutWork=(m0,d)=>{const n=G().al.next;if(!A&&S.inc&&n>m0&&n<m0+d)return Math.max(0,n-m0);return d};

/* ---------- Alarmierung ---------- */
const nowM=()=>G().min;
function mmss(min){const s=Math.max(0,Math.round(min*60));return pad(Math.floor(s/60))+':'+pad(s%60)}
function callName(v){return'Florian '+G().name+' '+v.f.call}
// Funkspruch: von einem Fahrzeug (v), der Wache (v = 'wache') oder der Leitstelle (v = null)
function radio(t,v){if(A)A.log.push([nowM(),t]);if(!FW.funk){FW.toast(t);return}if(v==='wache')FW.funk({f:'Florian '+G().name,n:'Wache '+G().name},t);else if(v)FW.funkV(v,t);else FW.funk(null,t)}
// pre: vorgegebener Einsatzort aus der Warteschlange der Leitstelle {addr,dist,mi,t0}
const free=v=>v.home&&!v.off;
function startAlarm(t,pre){if(A)return;const g=G();
  const veh=[];t.pref.forEach(id=>{const v=V.find(x=>x.id===id&&free(x)&&!veh.includes(x));if(v&&veh.length<t.nv)veh.push(v)});
  if(t.k!=='probe')V.forEach(v=>{if(veh.length<t.nv&&free(v)&&!veh.includes(v)&&PAC[v.id]>0)veh.push(v)});
  const mi=pre&&pre.mi!=null?pre.mi:(Math.random()*t.msg.length)|0,pl=pre||place(t);
  if(!veh.length){g.al.list.unshift({d:FW.day(),c:FW.clock(),sw:t.sw,n:t.n,addr:pl.addr,msg:t.msg[mi],veh:[],crew:0,ok:false,txt:'Kein Fahrzeug einsatzbereit. Die Leitstelle hat die Nachbarwehr alarmiert.',rep:-4});g.al.rep=clamp(g.al.rep-4,0,100);FW.toast('Alarm '+t.sw+', aber kein Fahrzeug einsatzbereit: Die Nachbarwehr übernimmt');FW.emit('nbTakeover',t,pl);scheduleNext();return}
  A={t,mi,addr:pl.addr,dist:pl.dist,dir:Math.random()<.5?-1:1,t0:nowM(),veh,pend:[],log:[],dep0:null,player:null,ride:null,lastDep:-99,real:0,n0:0,pr:prio(t),q:pre&&pre.t0!=null?pre.t0:null,nach:[],wait:0,hold:null};
  veh.forEach(v=>{v.alarm=true;v.crewM=[];v.coming=0;v.ma=false;v.lead=false;v.cap=capOf(v);v.gone=false;v.shutT=0;FW.gates[v.bay].target=1});
  FW.tsOverride=1/10;
  if(FW.state()==='panel')FW.resume();
  gong();const who=veh.map(v=>v.f.call.replace('1/','').replace('-',' ')).join(', ');
  setTimeout(()=>{if(A&&A.t===t)say((t.k==='probe'?'Achtung, Probealarm. ':'Alarm für Florian '+G().name+' '+who+'. ')+'Einsatzstichwort '+t.sw.replace('THL','T H L').replace('BMA','B M A').replace('ABC','A B C')+', '+t.n+'. '+pl.addr+'. '+t.msg[mi]+'.')},4300);
  // Personal: Anwesende sofort, Ehrenamtliche nach Anfahrt
  const rs=CR.responders();A.n0=rs.length;
  rs.forEach(r=>{if(r.a)send(r.a);else A.pend.push({r,at:A.t0+r.eta*(t.k==='probe'?.8:1)})});
  // Spieler sitzt schon im Fahrzeug
  const P=FW.P;if(P.seat>=0){const v=V[P.seat];if(veh.includes(v)&&g.gear){P.pass=true;A.player=v}}
  if(t.k!=='probe')FW.emit('alarm',A);
  FW.drawAM();hud();
  FW.toast((t.k==='probe'?'Probealarm':'Alarm '+t.sw+' · '+t.n)+' · '+pl.addr);
  setTimeout(()=>{if(A&&!A.player)FW.toast(FW.G().gear?'Zum Fahrzeug gehen und an der Tür aufsitzen, um als Einheitsführer mitzufahren':'Zum Mitfahren: Einsatzkleidung an der Ostwand der Halle anlegen, dann am Fahrzeug aufsitzen')},3200);
  if(!pre)scheduleNext()}
// Einsatzkraft einem Fahrzeug zuteilen: zuerst Maschinisten, dann Führungskräfte, dann Mannschaft
function pickVeh(m){const open=A.veh.filter(v=>!v.gone&&v.crewM.length+v.coming<v.cap);
  if(has(m,'MA')&&has(m,'C')){const v=open.find(v=>!v.ma);if(v)return v}
  if(has(m,'GF')||has(m,'TF')){const v=open.find(v=>!v.lead);if(v)return v}
  if(has(m,'C')){const v=open.find(v=>!v.ma&&v.id==='mtf');if(v)return v}
  // erst jedes Löschfahrzeug auf Staffelstärke (6) bringen, dann auffüllen
  const nn=v=>v.crewM.length+v.coming;
  return open.find(v=>v.id!=='mtf'&&nn(v)<6)||open.find(v=>v.id!=='mtf')||open[0]||null}
function send(a){if(!A){a.role='alarm';CR.standbyEnd();return}const m=a.m,v=pickVeh(m);
  if(!v){CR.standby(a,A.real++%14);return}
  v.coming++;if(has(m,'C')&&(has(m,'MA')||v.id==='mtf'))v.ma=v.ma||true;if(has(m,'GF')||has(m,'TF'))v.lead=true;
  CR.toVehicle(a,v,b=>{v.coming--;if(!A||v.gone||!v.home){b.veh=null;b.role='alarm';if(A&&A.veh.some(x=>!x.gone))send(b);else CR.standbyEnd();return}v.crewM.push(b.m);VEH.setDoor(v,true,true);v.doorT=1.3;v.run=true;FW.drawAM()})}
function strength(v){const n=v.crewM.length+(A&&A.player===v?1:0),l=(A&&A.player===v)||v.crewM.some(m=>has(m,'GF')||has(m,'TF'))?1:0;return l+'/'+(n-l)}
function ready(v,el){const n=v.crewM.length+(A.player===v?1:0),ma=v.crewM.some(m=>has(m,'C')&&(has(m,'MA')||v.id==='mtf')),lead=A.player===v||v.crewM.some(m=>has(m,'GF')||has(m,'TF'));
  if(!ma||v.coming>0&&n<v.cap&&el<7)return false;
  if(v.id==='mtf')return n>=Math.min(v.cap,4)&&A.veh.filter(x=>x!==v).every(x=>x.gone)||el>=9&&n>=2;
  return n>=v.cap||(lead&&n>=6)||(el>=8&&n>=3)}

/* ---------- Fahrwege ---------- */
const LANE_E=26.9,LANE_W=21.6,FAR=300;
const P3=(x,z)=>new THREE.Vector3(x,0,z);
function curve(pts){const c=new THREE.CatmullRomCurve3(pts.map(([x,z])=>P3(x,z)),false,'centripetal');c.arcLengthDivisions=500;return c}
function outPath(v,d){const x=v.x,z=v.z;return d>0?curve([[x,z],[x,z+3],[x,10],[x,15.2],[x+2.2,20],[x+7,25.6],[x+14,LANE_E],[x+40,LANE_E],[FAR,LANE_E]])
  :curve([[x,z],[x,z+3],[x,10],[x,15.2],[x-1.8,19.4],[x-6,21.3],[x-12,LANE_W],[x-40,LANE_W],[-FAR,LANE_W]])}
function inPath(v,d){const x=v.x;return d>0?curve([[FAR,LANE_W],[x+60,LANE_W],[x+20,LANE_W],[x-9,LANE_W]]):curve([[-FAR,LANE_E],[x-60,LANE_E],[x-20,LANE_E],[x+9,LANE_E]])}
function revPath(v,d){const x=v.x,z=v.z;return d>0?curve([[x-9,LANE_W],[x-5,21.1],[x-1.6,18.2],[x,14],[x,9.5],[x,z+2],[x,z]]):curve([[x+9,LANE_E],[x+5,25.6],[x+1.6,19],[x,14],[x,9.5],[x,z+2],[x,z]])}
function setMove(v,kind,c){v.mv={kind,c,len:c.getLength(),s:0,sp:kind==='in'?13:0,done:false}}
function drive(v,dt){const m=v.mv;if(!m||m.done)return;if(m.wait>0){m.wait-=dt;return}const rem=m.len-m.s,gp=v.g.position;let vt;
  if(m.kind==='out')vt=m.s<38?(gp.z<7?3.2:5):15;else if(m.kind==='in')vt=Math.min(14,Math.sqrt(2*2.2*rem)+.25);else vt=Math.min(1.9,Math.sqrt(2*.8*rem)+.06);
  const gate=v.gate||FW.gates[v.bay];
  if(m.kind==='out'&&gp.z<6.8&&gate.open<.97){gate.target=1;vt=0}
  if(m.kind==='rev'&&gp.z>5&&gp.z<12.5&&gate.open<.97){gate.target=1;vt=0}
  m.sp+=clamp(vt-m.sp,-3.2*dt,(m.kind==='rev'?.9:2.3)*dt);if(vt===0&&m.sp<.05)m.sp=0;
  const ds=Math.max(0,m.sp)*dt;m.s=Math.min(m.len,m.s+ds);
  const u=m.s/m.len,p=m.c.getPointAt(u),t=m.c.getTangentAt(u);
  gp.set(p.x,0,p.z);v.g.rotation.y=Math.atan2(t.x,t.z)+(m.kind==='rev'?Math.PI:0);VEH.roll(v,m.kind==='rev'?-ds:ds);
  if(m.s>=m.len-.005)m.done=true}
// Bewegte Fahrzeuge schieben den Spieler beiseite
const prevPush=FW.pushP;
FW.pushP=P=>{prevPush&&prevPush(P);for(const v of V){if(v.home||!v.g.visible||P.seat>=0)continue;const ry=v.g.rotation.y,c=Math.cos(ry),s=Math.sin(ry),dx=P.x-v.g.position.x,dz=P.z-v.g.position.z;
  let lx=dx*c-dz*s,lz=dx*s+dz*c;const hx=v.W/2+.35,hz=v.L/2+.35;if(Math.abs(lx)>=hx||Math.abs(lz)>=hz)continue;
  if(hx-Math.abs(lx)<hz-Math.abs(lz))lx=Math.sign(lx||1)*hx;else lz=Math.sign(lz||1)*hz;P.x=v.g.position.x+lx*c+lz*s;P.z=v.g.position.z-lx*s+lz*c}};

/* ---------- Ablauf je Fahrzeug ---------- */
function depart(v){const P=FW.P;
  if(P.seat===v.bay&&A.player!==v){FW.leaveSeat(false,true);FW.toast('Du bist ausgestiegen: Ohne Einsatzkleidung fährst du nicht mit')}
  v.gone=true;v.home=false;v.fms=3;v.sig=true;v.horn=!!A.t.urg;v.run=true;v.lock='Alarmfahrt · Sondersignal';VEH.setDoor(v,false,true);v.shutT=0;
  setMove(v,'out',outPath(v,A.dir));v.depAt=nowM();A.lastDep=A.real;if(A.dep0===null)A.dep0=nowM();
  CR.agents.forEach(a=>{if(a.veh===v)a.p.visible=false});
  radio('Mit '+strength(v)+' besetzt, ausgerückt zum Einsatz '+A.t.sw,v);FW.drawAM();FW.hudUpd()}
function tickTurnout(dt){const el=nowM()-A.t0;
  // Ehrenamtliche treffen am Parkplatz ein
  A.pend=A.pend.filter(p=>{if(nowM()<p.at)return true;if(A.veh.every(v=>v.gone))return false;CR.arrive(p.r,send);return false});
  A.veh.forEach(v=>{if(v.gone)return;if(A.real-A.lastDep<5)return;if(ready(v,el)){depart(v);return}
    // Niemand mit Fahrerlaubnis: Fahrzeug bleibt stehen
    if(el>=14&&!v.crewM.length&&!v.coming){v.gone=true;v.alarm=false;v.fail=true;FW.gates[v.bay].target=0;radio(v.t.name+' '+v.f.call+' kann mangels Besatzung nicht ausrücken','wache')}
    else if(el>=16&&!v.mv){v.gone=true;v.alarm=false;v.fail=true;FW.gates[v.bay].target=0;CR.unload(v,v.crewM);v.crewM=[];radio(v.t.name+' '+v.f.call+' kann ohne Maschinist nicht ausrücken','wache')}});
  if(A.veh.every(v=>v.gone)){A.pend=[];if(!A.veh.some(v=>v.gone&&!v.fail)){fail();return}A.phase='away';CR.standbyEnd()}}
function fail(){const g=G();const r={d:FW.day(),c:FW.clock(A.t0),sw:A.t.sw,n:A.t.n,addr:A.addr,msg:A.t.msg[A.mi],veh:[],crew:0,ok:false,txt:'Die Wache konnte nicht ausrücken. Die Leitstelle hat die Nachbarwehr alarmiert.',rep:-6,aus:null};
  if(A.t.k!=='probe'){g.al.list.unshift(r);g.al.rep=clamp(g.al.rep-6,0,100);FW.emit('nbTakeover',A.t,{addr:A.addr,dist:A.dist})}A.veh.forEach(v=>{v.alarm=false;FW.gates[v.bay].target=0});CR.standbyEnd();FW.toast('Nicht ausgerückt: Die Nachbarwehr übernimmt den Einsatz');end()}
// Fahrzeuge unterwegs (Hin- und Rückfahrt)
// Solange Fahrzeuge sichtbar auf dem Gelände fahren, läuft die Spielzeit langsam (Fahrt in Echtzeitnähe)
function tickVeh(dt){const P=FW.P,L=A.veh.slice();
  L.forEach(v=>{if(!A||!v.mv)return;drive(v,dt);const m=v.mv,gp=v.g.position;
    if(m.kind==='out'){if(gp.z>16&&FW.gates[v.bay].target&&!A.veh.some(x=>x.bay===v.bay&&x.mv&&x.mv.kind!=='out'))FW.gates[v.bay].target=0;
      if(A.player===v&&!A.ride&&m.s>m.len-200){rideArrive();return}
      if(m.done){v.mv=null;v.away=true;if(A.player!==v)v.g.visible=false;v.arrAt=Math.max(nowM(),v.depAt+A.dist/52*60);v.horn=false;v.sig=false;v.run=false}}
    else if(m.kind==='in'){if(Math.abs(gp.x-v.x)<70)FW.gates[v.bay].target=1;if(m.done){setMove(v,'rev',revPath(v,A.dir));v.mv.wait=.8}}
    else if(m.kind==='rev'&&m.done){park(v)}});
  // Rückfahrten gestaffelt starten
  // nacheinander einfahren: erst wenn kein anderes Fahrzeug mehr auf der Anfahrt ist
  if(!A)return;
  const vis=A.veh.some(v=>v.mv&&v.g.visible);if(A.veh.every(v=>v.gone))FW.tsOverride=vis?1/10:null;
  A.veh.forEach(v=>{if(v.retAt!=null&&nowM()>=v.retAt&&!v.mv&&!v.home&&!A.veh.some(x=>x.mv&&x.mv.kind==='in')){v.retAt=null;v.away=false;v.g.visible=true;setMove(v,'in',inPath(v,A.dir));v.run=true;v.fms=1;v.lock='Rückfahrt zur Wache';FW.hudUpd();FW.drawAM()}})}
function park(v){v.mv=null;v.g.position.set(v.x,0,v.z);v.g.rotation.y=0;v.home=true;v.fms=2;v.lock=null;v.run=false;v.alarm=false;
  setTimeout(()=>{if(v.home)FW.gates[v.bay].target=0},6000);
  CR.unload(v,v.crewM);
  // Besatzung rüstet das Fahrzeug aus den Beständen der Wache nach
  if(v.need&&FW.ops.restock(v))FW.toast(v.t.name+' wieder vollständig bestückt');else if(v.need)FW.toast(v.t.name+' nur teilweise nachgerüstet: '+FW.needTxt(v.need)+' fehlen');
  if(FW.P.seat===v.bay)FW.toast('Zurück auf der Wache · E zum Aussteigen');
  if(A&&A.veh.every(x=>x.home||x.fail))end()}

/* ---------- Einsatz: Lage, Entscheidung, Ergebnis ---------- */
function onScene(){const own=A.veh.filter(v=>v.gone&&!v.fail);return FW.nbOnScene?own.concat(FW.nbOnScene(nowM())):own}
function crewOf(vs){return vs.flatMap(v=>v.crewM)}
function paOn(vs){return vs.reduce((a,v)=>a+Math.max(0,(PAC[v.id]||0)-((v.need&&v.need.pa)||0)),0)}
function loadOk(vs,k,n){return vs.some(v=>!(v.need&&v.need[k]>0))&&(G().inv[k]>=0)}
function check(o,vs,player){const c=crewOf(vs),r=o.rq,why=[];
  const agt=c.filter(m=>has(m,'AGT')).length,n=c.length+(player?1:0);
  if(r.agt&&agt<r.agt)why.push('nur '+agt+' Atemschutzgeräteträger vor Ort');
  if(r.pa&&paOn(vs)<r.pa)why.push('nur '+paOn(vs)+' Pressluftatmer auf den Fahrzeugen');
  if(r.n&&n<r.n)why.push('zu wenige Einsatzkräfte');
  if(r.tf&&!player&&!c.some(m=>has(m,'TF')||has(m,'GF')))why.push('kein Truppführer');
  if(r.veh){const rv=[].concat(r.veh);if(!vs.some(v=>rv.includes(v.id)))why.push(rv.map(id=>VEH.TYPES[id].name).join(' oder ')+' nicht vor Ort')}
  if(r.dev){const D=FW.DEV.find(d=>d[0]===r.dev);if(G().dev[r.dev]<=FW.day())why.push(D[1]+': Prüffrist abgelaufen')}
  if(r.load)Object.keys(r.load).forEach(k=>{if(!loadOk(vs,k,r.load[k]))why.push('kein '+({bind:'Ölbindemittel',sand:'Sandsäcke',decke:'Decken',leit:'Leitkegel'}[k]||k)+' auf den Fahrzeugen')});
  return why}
function chance(o,vs,player,arr,fire){const g=G(),c=crewOf(vs);let p=fire&&o.pf!=null?o.pf:o.p;
  if(A.t.tr)p+=Math.min(4,g.train[A.t.tr]||0)*.012;
  if(player||c.some(m=>has(m,'GF')))p+=.03;
  if(c.length)p+=Math.min(.04,c.reduce((a,m)=>a+m.exp,0)/c.length*.001);
  if(A.t.urg&&arr>10)p-=.08;
  if(A.wait)p-=Math.min(.18,A.wait*({1:.006,2:.002}[A.pr]||0));return clamp(p,.05,.99)}
function aiPick(vs,arr){const opts=A.t.o.map((o,i)=>({o,i,why:check(o,vs,false)})).filter(x=>!x.why.length);if(!opts.length)return A.t.o.length-1;
  const sc=x=>chance(x.o,vs,false,arr)+(x.o.rep||0)*.06-x.o.dur/2500;opts.sort((a,b)=>sc(b)-sc(a));return opts[0].i}
// Ergebnis berechnen und buchen
function resolve(i,player){const g=G(),vs=onScene(),o=A.t.o[i],arr=A.arr-A.t0,fire=A.t.fire?Math.random()<A.t.fire:false;
  const why=check(o,vs,player);let p=chance(o,vs,player,arr,fire);if(why.length)p*=.4;
  // Brandmeldeanlage: meist Täuschungsalarm, dann gelingt jede Maßnahme
  const ok=A.t.fire&&!fire?true:Math.random()<p;const txt=ok?(fire&&o.okf?o.okf:o.ok):o.bad;
  let rep=ok?2:-4;if(o.rep)rep+=o.rep;if(A.t.urg&&arr<=10)rep+=1;if(A.t.urg&&arr>10)rep-=1;
  // Verbrauch: Fahrzeuge brauchen danach Nachschub; benutzte Schläuche und Atemschutz gehen in die Pflege
  const use=Object.assign({},o.use);const t=g.tech,own=vs.filter(v=>!v.nb);
  if(use.pa){let k=use.pa;own.forEach(v=>{const cap=PAC[v.id]||0;if(!cap||k<=0)return;const u=Math.min(k,cap-((v.need&&v.need.pa)||0));if(u<=0)return;k-=u;v.need=v.need||{};v.need.pa=(v.need.pa||0)+u;t.pa.chk+=u;t.fl.empty+=u})}
  const v0=own.find(v=>PAC[v.id]>0)||own[0]||vs[0];
  ['hose','bind','sand','decke','hand','schaum','leit'].forEach(k=>{if(use[k]){v0.need=v0.need||{};v0.need[k]=(v0.need[k]||0)+use[k];if(k==='hose')t.hose.dirty+=use[k]}});
  (o.dev||[]).forEach(id=>{g.dev[id]=Math.min(g.dev[id],FW.day())});
  const fee=!ok?0:A.t.fire?(fire?0:A.t.fee):(o.fee!=null?o.fee:A.t.fee||0);
  const dur=Math.round(o.dur*(ok?1:1.35)*(.9+Math.random()*.2));
  return{i,ok,txt,rep,fee,dur,fire,why}}
function book(res,note){const g=G(),vs=onScene(),c=crewOf(vs),drive=A.dist/52*60;
  const total=(A.arr-A.t0)+(A.wait||0)+res.dur+drive,wd=((FW.day()-1)%7)<5,h=Math.floor(((A.t0%1440)+1440)%1440/60);
  const vols=c.filter(m=>!m.paid&&!m.nb).length,lohn=wd&&h>=7&&h<17?Math.round(vols*total/60*26):0,fuel=Math.round(vs.filter(v=>!v.nb).length*A.dist*2*1.4);
  if(lohn)FW.spend(lohn,'Verdienstausfall '+vols+' Ehrenamtliche · '+A.t.sw);if(fuel)FW.spend(fuel,'Kraftstoff Einsatz '+A.t.sw);
  if(res.fee)FW.earn(res.fee,(A.t.feeNote&&!A.t.o[res.i].fee?A.t.feeNote:'Kostenersatz')+' · '+A.t.n);
  g.al.rep=clamp(g.al.rep+res.rep,0,100);g.stats.eins++;
  c.forEach(m=>{if(!m.nb){m.eins++;m.exp+=2}});
  g.al.list.unshift({d:FW.day(A.t0),c:FW.clock(A.t0),sw:A.t.sw,n:A.t.n,addr:A.addr,msg:A.t.msg[A.mi],veh:vs.map(v=>(v.nbName||v.t.name)+' ('+strength(v)+')'),crew:c.filter(m=>!m.nb).length+(A.player?1:0),
    aus:A.dep0!=null?A.dep0-A.t0:null,arr:A.arr-A.t0,opt:A.t.o[res.i].t,ok:res.ok,txt:res.txt+(note||''),dur:res.dur,cost:lohn+fuel,fee:res.fee,rep:res.rep,me:!!A.player,pr:A.pr,nach:A.nach.map(v=>v.nbName),q:A.q!=null?FW.clock(A.q):null,wait:A.wait?Math.round(A.wait):0});
  g.al.list=g.al.list.slice(0,60)}

/* ---------- Ohne Spieler: Leitstelle und Funk ---------- */
function tickAway(){const vs=onScene();if(!vs.length)return;
  const own=vs.filter(v=>!v.nb),lead=own[0];
  if(!A.arr&&own.every(v=>v.away&&nowM()>=v.arrAt)){A.arr=Math.max(...own.map(v=>v.arrAt));own.forEach(v=>v.fms=4);
    lage(lead,A.t.k==='probe'?'Übungsobjekt erreicht':firstSentence(A.t.lage));FW.drawAM();
    if(A.t.k==='probe'){A.res={i:-1,ok:true,dur:5,rep:0,fee:0,txt:'Übung beendet.'};A.endAt=nowM()+5}
    else{const h=aiNach(vs,lead);if(h!=null){A.hold=h;setTimeout(()=>{if(A&&A.hold!=null)radio('Lage wird gehalten, wir warten auf die nachgeforderten Kräfte',lead)},7600)}else aiDecide(lead)}}
  if(A.hold!=null&&nowM()>=A.hold){const h=aiNach(vs,lead,true);if(h!=null&&h>A.hold&&h-A.arr<=25)A.hold=h;else{A.wait=nowM()-A.arr;A.hold=null;aiDecide(lead)}}
  if(A.arr&&A.endAt&&nowM()>=A.endAt&&!A.back){A.back=true;
    if(A.t.k==='probe')probeBook();else{book(A.res);radio('Einsatzstelle '+(A.res.ok?'abgearbeitet':'übergeben')+', Rückfahrt zur Wache',lead)}
    const tr=A.dist/52*60;vs.filter(v=>!v.nb).forEach((v,k)=>{v.fms=1;v.retAt=nowM()+tr+k*.6});FW.emit('alarmBack',A);FW.drawAM()}}
function aiDecide(lead){const vs=onScene(),i=aiPick(vs,A.arr-A.t0);A.res=resolve(i,false);A.endAt=nowM()+A.res.dur;setTimeout(()=>{if(A&&A.res)radio(A.t.o[i].t+' eingeleitet',lead)},3500)}
// Erster Satz der Lage (Punkt nach Ziffern wie „1. Obergeschoss“ ist kein Satzende)
const firstSentence=t=>{const m=t.match(/^(.*?[^\d\s])\.(\s|$)/);return m?m[1]:t};
// Lagemeldung über Status 5 (Sprechwunsch) und Sprechaufforderung der Leitstelle
function lage(v,t){if(FW.funkLage)FW.funkLage(v,t);else radio('Lage: '+t,v)}

/* ---------- Nachforderung über die Leitstelle ---------- */
// Probe: ein Fahrzeug der Nachbarwehr mit seiner Besatzung, als stünde es schon an der Einsatzstelle
const probeV=u=>({id:u.id,crewM:FW.nb.crewFor(u),need:null});
function enables(u,vs,player){const w=vs.concat([probeV(u)]);return A.t.o.filter(o=>check(o,vs,player).length&&!check(o,w,player).length).map(o=>o.t)}
function enroute(vs){return FW.nb?FW.nb.U.filter(v=>v.job&&v.job.A===A&&!vs.includes(v)):[]}
function waitFor(vs){const m=nowM(),e=enroute(vs).map(v=>FW.nb.etaOf(v)-m);return e.length?Math.max(1,Math.ceil(Math.max(...e))):0}
// delay (ms): Funkspruch erst nach der Lagemeldung absetzen
function nachReq(u,from,delay){const eta=FW.nb.request(u,A);A.nach.push(u);const m=Math.max(1,Math.round(eta-nowM())),sw=A.t.sw,d=delay||0;
  setTimeout(()=>radio('Nachforderung für '+sw+': '+u.t.name,from||'wache'),d);
  setTimeout(()=>{if(FW.funk)FW.funk(null,'Verstanden. '+u.nbName+' ist alarmiert, Eintreffen in etwa '+m+' Minuten')},d+1800);
  FW.drawAM();return eta}
const canNach=()=>!!(A&&FW.nb&&A.t.k!=='probe'&&!A.back&&(!A.arr||A.hold!=null||A.ride==='decide'));
// KI-Einsatzleiter: wartet auf bereits nachgeforderte Kräfte oder fordert nach, wenn eine deutlich bessere Maßnahme nur so möglich ist
// Rückgabe: Spielminute, bis zu der er die Lage hält, oder null (sofort entscheiden)
function aiNach(vs,lead,onlyEn){if(!FW.nb)return null;const m=nowM(),pen={1:.006,2:.002}[A.pr]||0,lim=A.pr===3?40:15;
  const bp=A.t.o[aiPick(vs,A.arr-A.t0)].p,better=(o,w,d)=>check(o,vs,false).length>0&&o.p-d*pen>bp+.05&&!check(o,w,false).length;
  // mitalarmierte oder nachgeforderte Kräfte auf der Anfahrt
  const en=enroute(vs).filter(v=>FW.nb.etaOf(v)-m<=lim);
  if(en.length){const w=vs.concat(en.map(v=>v.crewM.length?v:probeV(v))),d=Math.max(...en.map(v=>FW.nb.etaOf(v)))-m;if(A.t.o.some(o=>better(o,w,d)))return m+Math.max(.5,d)}
  if(onlyEn)return null;
  let best=null;A.t.o.forEach(o=>FW.nb.free().forEach(u=>{const d=FW.nb.eta(u,A.dist,A.addr);if(d>lim)return;if(better(o,vs.concat([probeV(u)]),d)&&(!best||d<best.d))best={u,d}}));
  return best?nachReq(best.u,lead,4200):null}
// Hinweis bei einer nicht möglichen Maßnahme: welche freien Fahrzeuge der Nachbarwehren sie möglich machen
function fixBy(o,vs){if(!FW.nb)return'';const u=FW.nb.free().filter(x=>!check(o,vs.concat([probeV(x)]),true).length);return u.length?`<div class="note pos">Möglich mit Nachforderung: ${esc(u.map(x=>x.nbName).join(', '))}</div>`:''}
function nachHtml(vs){if(!FW.nb)return'';const m=nowM(),en=enroute(vs),fr=FW.nb.free();
  let h='<h3>Kräfte nachfordern</h3>';
  if(en.length)h+=en.map(v=>`<div class="st warn"><i>3</i>${esc(v.nbName)} nachgefordert · Eintreffen in etwa ${Math.max(1,Math.ceil(FW.nb.etaOf(v)-m))} Minuten</div>`).join('')+`<div class="btns"><button class="b" data-wait="1">Lage halten und warten (${waitFor(vs)} Minuten)</button></div>`;
  h+=fr.length?fr.map(v=>{const e=enables(v,vs,true);return`<div class="row nrow"><span>${esc(v.nbName)} · ${esc(v.t.crew)}${e.length?'<br><small class="pos">ermöglicht: '+esc(e.join(', '))+'</small>':''}</span><span><button class="mini" data-nach="${FW.nb.U.indexOf(v)}">Nachfordern · ${Math.round(FW.nb.eta(v,A.dist,A.addr))} min</button></span></div>`}).join(''):'<p class="note">Alle Fahrzeuge der Nachbarwehren sind im Einsatz.</p>';
  if(A.pr===1)h+='<p class="note">Priorität 1: Solange Menschen in Gefahr sind, kostet jede Minute Wartezeit Erfolgsaussicht.</p>';
  return h}
function probeBook(){const g=G(),vs=onScene();g.al.list.unshift({d:FW.day(A.t0),c:FW.clock(A.t0),sw:'Probealarm',n:'Alarmübung',addr:'Feuerwache '+g.name,msg:'Überprüfung der Ausrückzeit',veh:vs.map(v=>v.t.name+' ('+strength(v)+')'),crew:crewOf(vs).length+(A.player?1:0),aus:A.dep0!=null?A.dep0-A.t0:null,ok:true,txt:'Alarmübung beendet.',probe:true,rep:0,cost:0,fee:0});
  crewOf(vs).forEach(m=>m.exp++)}

/* ---------- Mit dem Spieler: Mitfahrt als Einheitsführer ---------- */
FW.boardLabel=(v,pass)=>{if(!A||!A.veh.includes(v)||v.gone)return null;return'Aufsitzen als Einheitsführer · '+v.t.name+(G().gear?'':' (Einsatzkleidung fehlt)')};
FW.board=(v,pass)=>{if(!A||!A.veh.includes(v)||v.gone)return false;
  if(!G().gear){FW.toast('Erst Einsatzkleidung anlegen: Ständer an der Ostwand der Halle');return true}
  if(A.player&&A.player!==v){FW.toast('Du bist bereits auf dem '+A.player.t.name+' eingeteilt');return true}
  A.player=v;FW.enterVeh(v.bay,true,'Aufgesessen als Einheitsführer auf dem '+v.t.name+'. Ausgerückt wird, sobald Maschinist und Mannschaft da sind.');hud();return true};
// Spieler verlässt das Fahrzeug vor dem Ausrücken
FW.on('tick',()=>{if(A&&A.player&&FW.P.seat!==A.player.bay&&!A.player.gone)A.player=null});
function rideArrive(){A.ride='arrive';const v=A.player;
  FW.fade(()=>{
    // Wer bis jetzt nicht ausgerückt ist, folgt sofort oder bleibt auf der Wache
    A.veh.forEach(x=>{if(x.gone)return;const n=x.crewM.length;if(n>=3&&x.crewM.some(m=>has(m,'C'))){x.gone=true;x.home=false;x.fms=3;x.mv=null;x.away=true;x.g.visible=false;FW.gates[x.bay].target=0}else{x.gone=true;x.fail=true;x.alarm=false;FW.gates[x.bay].target=0;CR.unload(x,x.crewM);x.crewM=[]}});
    A.pend=[];A.phase='away';CR.standbyEnd();FW.tsOverride=null;
    if(A.dep0===null)A.dep0=nowM();
    v.mv=null;v.away=true;v.sig=false;v.horn=false;v.run=false;v.g.position.set(A.dir*FAR,0,A.dir>0?LANE_E:LANE_W);v.g.rotation.y=A.dir*Math.PI/2;
    const tr=A.dist/52*60;FW.work(Math.max(1,tr));A.arr=nowM();onScene().forEach(x=>{x.fms=4;x.away=true});FW.drawAM();
    if(A.t.k!=='probe')lage(v,firstSentence(A.t.lage));
    decide()})}
function decide(){A.ride='decide';const vs=onScene(),arr=A.arr-A.t0,c=crewOf(vs),agt=c.filter(m=>has(m,'AGT')).length;
  if(A.t.k==='probe'){probeBook();FW.dlg('Alarmübung beendet','<p>Die Fahrzeuge sind ausgerückt. Ausrückzeit '+mmss((A.dep0||nowM())-A.t0)+' Minuten.</p>',[{t:'Zurück zur Wache',p:true,fn:()=>retRide(5)}]);return}
  const box=document.createElement('div');
  box.innerHTML=`<div class="st warn"><i>4</i>Am Einsatzort · ${esc(A.addr)}</div><p><b>${esc(A.t.sw)} · ${esc(A.t.n)}.</b> ${esc(A.t.msg[A.mi])}. ${esc(A.t.lage)}</p>
  ${FW.row('Eintreffen',mmss(arr)+' Minuten nach Alarm'+(A.t.urg?(arr<=10?' · Hilfsfrist eingehalten':' · <span class="neg">Hilfsfrist überschritten</span>'):''))}
  ${FW.row('Kräfte vor Ort',vs.map(v=>(v.nbName||v.t.name)+' '+strength(v)).join(', '))}${FW.row('Atemschutzgeräteträger',agt)}${FW.row('Pressluftatmer auf den Fahrzeugen',paOn(vs))}${A.wait?FW.row('Gewartet auf Nachforderung',Math.round(A.wait)+' Minuten'):''}
  <h3>Deine Entscheidung als Einheitsführer</h3>`+A.t.o.map((o,i)=>{const why=check(o,vs,true),p=chance(o,vs,true,arr);
    return`<div class="vc"><h3>${esc(o.t)}</h3><div class="note">${esc(o.d)} · Dauer etwa ${o.dur} min</div>${why.length?`<div class="st warn"><i>!</i>Nicht möglich: ${esc(why.join(', '))}</div>${fixBy(o,vs)}`:`<div class="note">Erfolgsaussicht ${p>.9?'sehr gut':p>.75?'gut':p>.55?'mittel':'gering'}</div>`}<div class="btns"><button class="b${why.length?'':' p'}" data-opt="${i}"${why.length?' disabled':''}>Anordnen</button></div></div>`}).join('')+nachHtml(vs);
  box.onclick=e=>{const n=e.target.closest('button[data-nach]');if(n){nachReq(FW.nb.U[+n.dataset.nach],A.player);decide();return}
    if(e.target.closest('button[data-wait]')){const w=waitFor(vs);FW.fade(()=>{FW.work(w);A.wait+=w;decide()});return}
    const b=e.target.closest('button[data-opt]');if(!b||b.disabled)return;const res=resolve(+b.dataset.opt,true);A.res=res;
    FW.fade(()=>{FW.work(res.dur);book(res);result(res)})};
  FW.dlg('Einsatz · '+A.t.sw+' '+A.t.n,box,[])}
function result(res){A.ride='result';const o=A.t.o[res.i];
  FW.dlg(res.ok?'Einsatz erfolgreich':'Einsatz mit Problemen',`<div class="st ${res.ok?'':'warn'}"><i>${res.ok?'✓':'!'}</i>${esc(o.t)}</div><p>${esc(res.txt)}</p>${FW.row('Einsatzdauer vor Ort',res.dur+' Minuten')}${res.fee?FW.row('Kostenersatz',fmtE(res.fee)):''}${FW.row('Ansehen in der Gemeinde',(res.rep>0?'+':'')+res.rep)}<p class="note">Benutztes Material wird nach der Rückkehr aus den Beständen der Wache nachgerüstet. Verbrauchte Atemschutzgeräte und Schläuche kommen in die Werkstätten.</p>`,
    [{t:'Einsatzstelle übergeben, Rückfahrt',p:true,fn:()=>retRide(0)}])}
function retRide(extra){A.ride='return';FW.fade(()=>{FW.work(extra+Math.max(1,A.dist/52*60*.6));
  const vs=onScene().filter(v=>!v.nb);vs.forEach((v,k)=>{v.fms=1;v.retAt=nowM()+(v===A.player?0:.4+k*.5)});A.back=true;FW.emit('alarmBack',A);FW.drawAM()})}
FW.on('tick',()=>{if(A&&A.ride==='decide'&&FW.state()==='play')decide();else if(A&&A.ride==='result'&&FW.state()==='play')result(A.res)});

/* ---------- Gespeicherter laufender Einsatz ---------- */
function concludeSaved(pd){const t=IT.find(x=>x.k===pd.k);if(!t)return;const g=G();
  const vs=pd.crew.map(([b,ids])=>({v:V[b],c:ids.map(i=>g.crew.m[i]).filter(Boolean)})).filter(x=>x.v&&x.c.length>=2);
  if(!vs.length)return;
  A={t,mi:pd.mi||0,addr:pd.addr,dist:pd.dist,dir:1,t0:pd.t0,veh:vs.map(x=>{x.v.crewM=x.c;x.v.gone=true;return x.v}),pend:[],log:[],dep0:null,player:null,
    arr:pd.arr!=null?pd.arr:pd.t0+8,pr:pd.pr||prio(t),q:pd.q!=null?pd.q:null,wait:pd.wait||0,nach:(pd.nach||[]).map(n=>({nbName:n})),hold:null};
  const res=resolve(aiPick(onScene(),A.arr-A.t0),false);book(res,' (abgeschlossen, während das Spiel geschlossen war)');
  vs.forEach(x=>{x.v.crewM=[];x.v.gone=false;x.v.alarm=false;if(x.v.need)FW.ops.restock(x.v)});A=null;FW.drawAM();FW.toast('Der laufende Einsatz wurde abgeschlossen und im Einsatzbericht eingetragen')}

/* ---------- Abschluss ---------- */
function end(){if(!A)return;const g=G();FW.emit('alarmEnd',A);if(g.al.next<nowM()+45)g.al.next=nowM()+45+Math.random()*90;A.veh.forEach(v=>{v.alarm=false;v.gone=false;v.fail=false;v.crewM=[];v.mv=null;v.retAt=null;v.away=false;v.lock=null;v.horn=false;v.sig=false;v.run=false});
  FW.tsOverride=null;A=null;CR.standbyEnd();$('#aBar').hidden=true;FW.drawAM();FW.hudUpd();FW.renderBook()}
function abort(){if(!A)return;const P=FW.P;if(P.seat>=0)FW.leaveSeat(true,true);
  A.veh.forEach(v=>{v.mv=null;v.home=true;v.fms=2;v.g.visible=true;v.g.position.set(v.x,0,v.z);v.g.rotation.y=0;FW.gates[v.bay].target=0});end()}

/* ---------- Anzeige: Alarmleiste und Alarmmonitor ---------- */
function hud(){const b=$('#aBar');if(!A){b.hidden=true;return}b.hidden=false;const el=nowM()-A.t0;
  const st=A.veh.map(v=>v.t.name+' '+(v.fail?'nicht ausgerückt':v.home&&!v.gone?(v.crewM.length+(A.player===v?1:0))+'/'+v.cap+' besetzt':'Status '+v.fms)).join(' · ');
  b.innerHTML=`<b>${A.t.k==='probe'?'PROBEALARM':'ALARM '+esc(A.t.sw)}</b> ${esc(A.t.n)} · ${esc(A.addr)}<br><span>${A.t.k==='probe'?'':'Priorität '+A.pr+(A.t.urg?' · Sondersignal':'')+' · '}${mmss(el)} seit Alarm · ${st}${FW.nbHud?FW.nbHud():''}</span>`}
let amT=0;setInterval(()=>{if(A&&(FW.state()==='play'||FW.state()==='panel')){hud();if(++amT%5===0)FW.drawAM()}},400);
// Kartenausschnitt: schematische Straßen, Wache, Einsatzort und Anfahrtsweg
function miniMap(g,x,y,w,h){g.fillStyle='#e8e4da';g.fillRect(x,y,w,h);let s=7;const r=()=>(s=(s*16807)%2147483647)/2147483647;
  g.strokeStyle='#ffffff';g.lineWidth=7;for(let i=0;i<7;i++){g.beginPath();const yy=y+r()*h;g.moveTo(x,yy);g.bezierCurveTo(x+w*.3,yy+r()*40-20,x+w*.6,yy+r()*40-20,x+w,yy+r()*30-15);g.stroke()}
  for(let i=0;i<6;i++){g.beginPath();const xx=x+r()*w;g.moveTo(xx,y);g.lineTo(xx+r()*40-20,y+h);g.stroke()}
  g.fillStyle='#b9d39a';g.fillRect(x+w*.62,y+h*.08,w*.2,h*.22);g.fillStyle='#a9cbe6';g.fillRect(x+w*.08,y+h*.7,w*.22,h*.12);
  const sx=x+w*.5,sy=y+h*.55,k=Math.min(1,A.dist/7),tx=sx+A.dir*k*w*.42,ty=y+h*(.2+((A.mi*37+A.addr.length*13)%60)/100);
  g.strokeStyle='#c8102e';g.lineWidth=5;g.setLineDash([12,8]);g.beginPath();g.moveTo(sx,sy);g.quadraticCurveTo((sx+tx)/2,sy,tx,ty);g.stroke();g.setLineDash([]);
  g.fillStyle='#1d2126';g.fillRect(sx-12,sy-12,24,24);g.fillStyle='#fff';g.font='700 16px '+FW.FC;g.textAlign='center';g.fillText('FW',sx,sy+6);
  g.fillStyle='#c8102e';g.beginPath();g.arc(tx,ty-14,14,Math.PI,0);g.lineTo(tx,ty+8);g.closePath();g.fill();g.fillStyle='#fff';g.beginPath();g.arc(tx,ty-14,5,0,7);g.fill();
  g.strokeStyle='#4a5461';g.lineWidth=2;g.strokeRect(x,y,w,h);g.textAlign='left'}
FW.alarmAM=(g,m)=>{if(!A)return false;const FC=FW.FC,FB=FW.FB,el=m-A.t0;
  g.fillStyle='#0d1014';g.fillRect(0,0,1024,576);g.fillStyle=(Math.floor(performance.now()/600)%2&&el<3)?'#e0182a':'#b3121c';g.fillRect(0,0,1024,88);
  g.fillStyle='#fff';g.font='600 46px '+FC;g.textBaseline='alphabetic';g.textAlign='left';g.fillText(A.t.k==='probe'?'PROBEALARM':'ALARM · Feuerwache '+G().name,28,60);g.textAlign='right';g.fillText(FW.clock(m),996,60);g.textAlign='left';
  g.fillStyle='#ffcf3a';g.font='700 58px '+FC;g.fillText(A.t.sw,28,156);const w0=g.measureText(A.t.sw).width;g.fillStyle='#fff';g.font='600 40px '+FC;let n=A.t.n;while(g.measureText(n).width>540-w0&&n.length>8)n=n.slice(0,-2);g.fillText(n,48+w0,154);
  g.font='600 30px '+FB;let ad=A.addr;while(g.measureText(ad).width>560&&ad.length>8)ad=ad.slice(0,-2);g.fillText(ad,28,204);
  g.fillStyle='#c9d1d9';g.font='24px '+FB;const words=A.t.msg[A.mi].split(' ');let line='',y=244;words.forEach(wd=>{if(g.measureText(line+wd).width>560){g.fillText(line,28,y);y+=30;line=''}line+=wd+' '});g.fillText(line,28,y);
  g.fillStyle='#8a939e';g.font='24px '+FB;g.fillText('Alarm '+FW.clock(A.t0)+' Uhr · seit '+mmss(el)+' min'+(A.t.k==='probe'?'':' · Priorität '+A.pr),28,y+40);if(FW.nbAM&&y+72<312)FW.nbAM(g,28,y+70);
  miniMap(g,620,104,376,196);
  V.forEach((v,i)=>{const yy=318+i*82,on=A.veh.includes(v);g.fillStyle='#1b2027';g.fillRect(28,yy,968,70);g.fillStyle=({1:'#2e9e4f',2:'#2e9e4f',3:'#d08a12',4:'#c4361b'})[v.fms]||'#6b7480';g.fillRect(28,yy,70,70);
    g.fillStyle='#fff';g.font='700 46px '+FC;g.textAlign='center';g.fillText(String(v.fms),63,yy+51);g.textAlign='left';g.font='600 32px '+FB;g.fillText(v.t.name+'  ·  '+v.f.call,118,yy+46);
    g.textAlign='right';g.font='28px '+FB;g.fillStyle=on?'#ffcf8a':'#8a939e';g.fillText(on?(v.fail?'nicht ausgerückt':v.home&&!v.gone?'alarmiert · '+(v.crewM.length+(A.player===v?1:0))+' von '+v.cap+' besetzt':FW.FMS[v.fms]):'nicht alarmiert',980,yy+45);g.textAlign='left'});
  return true};

/* ---------- Wachenbuch: Einsätze ---------- */
function tab(){const g=G(),L=g.al.list,real=L.filter(r=>!r.probe),aus=L.filter(r=>r.aus!=null),hf=real.filter(r=>r.arr!=null);
  const avg=aus.length?aus.reduce((a,r)=>a+r.aus,0)/aus.length:null;
  return`<p>Einsätze kommen zufällig über die Leitstelle. Die Häufigkeit lässt sich in den Einstellungen wählen (zurzeit: ${['aus','selten','normal','häufig'][S.inc|0]}).</p>
  ${FW.row('Einsätze bisher',g.stats.eins)}${FW.row('Ansehen in der Gemeinde',g.al.rep+' von 100')}${FW.row('Mittlere Ausrückzeit',avg!=null?mmss(avg)+' min':'noch keine Daten')}${FW.row('Hilfsfrist 10 min eingehalten',hf.length?Math.round(hf.filter(r=>r.arr<=10).length/hf.length*100)+' %':'noch keine Daten')}
  <p class="note">Ein hohes Ansehen bringt jeden Sonntag eine Spende des Fördervereins. Schnelle Ausrückzeiten hängen davon ab, wie viele Ehrenamtliche verfügbar sind und wie nah sie wohnen.</p>
  <div class="btns"><button class="b" data-probe="1"${A?' disabled':''}>Probealarm auslösen</button></div>
  <h3>Einsatzberichte</h3>${L.length?L.map(r=>`<div class="vc"><h3>${esc(r.sw)} · ${esc(r.n)}</h3><div class="note">Tag ${r.d}, ${r.c} Uhr · ${esc(r.addr)}</div><div class="note">${esc(r.msg)}</div>
    ${r.pr?FW.row('Priorität',r.pr):''}${r.q?FW.row('Gemeldet',r.q+' Uhr, aus der Warteschlange der Leitstelle'):''}${r.veh.length?FW.row('Fahrzeuge',esc(r.veh.join(', '))):''}${r.nach&&r.nach.length?FW.row('Nachgefordert',esc(r.nach.join(', '))+(r.wait?' · '+r.wait+' min gewartet':'')):''}${r.aus!=null?FW.row('Ausrückzeit',mmss(r.aus)+' min'):''}${r.arr!=null?FW.row('Eintreffen nach',mmss(r.arr)+' min'):''}${r.opt?FW.row('Maßnahme',esc(r.opt)+(r.me?' (deine Entscheidung)':'')):''}
    <div class="st ${r.ok?'':'warn'}"><i>${r.ok?'✓':'!'}</i>${esc(r.txt)}</div>${r.cost||r.fee?FW.row('Kosten · Einnahmen',fmtE(r.cost||0)+' · '+fmtE(r.fee||0)):''}</div>`).join(''):'<p>Noch keine Einsätze.</p>'}`}
FW.bookTab('eins','Einsätze',tab,b=>{if(b.dataset.probe&&!A){FW.resume();setTimeout(()=>startAlarm(PROBE),300)}});
FW.ovRows=()=>FW.row('Einsätze bisher',G().stats.eins)+FW.row('Ansehen in der Gemeinde',G().al.rep+' von 100');

/* ---------- Takt ---------- */
function pickType(){const s=IT.reduce((a,t)=>a+t.w,0);let r=Math.random()*s;for(const x of IT){r-=x.w;if(r<=0)return x}return IT[0]}
FW.on('tick',dt=>{const g=G();
  if(A){A.real+=dt;if(A.veh.some(v=>!v.gone))tickTurnout(dt);if(A)tickVeh(dt);if(A&&A.phase==='away'&&!A.ride)tickAway()}
  else if(S.inc&&g.min>=g.al.next)startAlarm(pickType());
  // Förderverein: Spende jeden Sonntag nach dem Ansehen
  const d=FW.day();if(d>g.al.don){g.al.don=d;if(((d-1)%7)===6&&g.al.rep>55){const a=(g.al.rep-50)*40;FW.earn(a,'Spende Förderverein (Ansehen '+g.al.rep+')');FW.toast('Der Förderverein spendet '+fmtE(a))}}});
FW.on('frame',dt=>{sound(dt);if(A&&A.ride==='return'&&A.player&&A.player.home&&FW.P.seat<0)A.player=null});
FW.alarmPaths={outPath,inPath,revPath,setMove,drive,LANE_E,LANE_W,FAR};
FW.alarm={start:k=>startAlarm(k==='probe'?PROBE:IT.find(t=>t.k===k)||IT[0]),startQ:(t,pre)=>startAlarm(t,pre),get:()=>A,IT,end,abort,
  prio,place,pickType,callName,canNach,nach:u=>nachReq(u,'wache'),enroute:()=>A?enroute(onScene()):[],free:()=>V.some(free),RATE:()=>[0,1/1100,1/480,1/210][S.inc|0]};
FW.actx=actx;
window.__fw.alarm=FW.alarm;
})();
