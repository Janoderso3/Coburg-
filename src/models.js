// Feuerwehr-Simulator – lizenzierte Fahrzeugmodelle (GLB/glTF)
// Liest assets/vehicles/modelle.json und ersetzt das Äußere der prozeduralen Typmodelle durch die
// eingetragenen Dateien. Ohne Eintrag, ohne Datei oder beim Öffnen über file:// bleibt das Typmodell.
// Knotennamen im Modell (Groß-/Kleinschreibung egal):
//   Tuer…/Door…            Tür, Drehpunkt am Scharnier, dreht um die Hochachse
//   Rollladen…/Shutter…    Rollladen, Ursprung an der Oberkante, wird nach oben eingerollt
//   Rad…/Wheel…            Rad, dreht beim Fahren um die Querachse
//   Blaulicht…/Kennleuchte…/Frontblitzer…  blinkt im Wechsel, Scheinwerfer…/Rueckleuchte… leuchten mit
'use strict';
(function(){
const FW=window.FW,VEH=FW.VEH,VM=VEH.VM;
const DIR='assets/vehicles/',MODELS={},info={status:'keine Liste',list:[]};
// Innenraum des Typmodells bleibt sichtbar (Fahrerhausansicht), sofern das Modell keinen eigenen mitbringt
const INNER=new Set([VM.inDark,VM.seat,VM.dash,VM.cluster,VM.screen,VM.inGrey]);
const RX={door:/^(tuer|tür|door)/i,shut:/^(rollladen|shutter)/i,wheel:/^(rad|wheel)/i,blue:/(blaulicht|kennleuchte|frontblitzer|beacon|blue)/i,head:/(scheinwerfer|headlight)/i,tail:/(rueckleuchte|rückleuchte|taillight)/i};

function loadScript(src){return new Promise((ok,no)=>{const s=document.createElement('script');s.src=src;s.onload=ok;s.onerror=no;document.head.appendChild(s)})}

// Modell auf Fahrzeugmaße bringen: Länge entlang z, Boden auf y = 0, Mitte auf x = z = 0
function normalize(scene,e,t){
  scene.rotation.y=(e.drehungGrad||0)*Math.PI/180;scene.updateMatrixWorld(true);
  const bb=new THREE.Box3().setFromObject(scene),sz=bb.getSize(new THREE.Vector3());
  const s=e.massstab||((e.laenge||t.L)/Math.max(sz.z,1e-3));
  const wrap=new THREE.Group();wrap.add(scene);wrap.scale.setScalar(s);
  const c=bb.getCenter(new THREE.Vector3()),o=e.versatz||[0,0,0];
  scene.position.set(-c.x,-bb.min.y,-c.z);wrap.position.set(o[0],o[1],o[2]);
  wrap.traverse(m=>{if(m.isMesh){m.castShadow=true;m.receiveShadow=true;if(m.material)[].concat(m.material).forEach(x=>{if(x.map)x.map.anisotropy=4;FW.regMat&&FW.regMat(x)})}});
  return wrap;
}

// Äußeres des Typmodells ausblenden und das Modell mit seinen beweglichen Teilen anbinden
function apply(v){
  const M=MODELS[v.id];if(!M||v.model)return;
  const e=M.e,root=M.root.clone(true),ownIn=e.innenraum==='modell',keep=new Set();
  if(v.dlk){keep.add(v.dlk.turn);(v.jacks||[]).forEach(j=>keep.add(j.o))}
  v.g.children.forEach(ch=>{if(keep.has(ch))return;if(ch.isMesh&&!ch.userData.dyn&&!ownIn&&INNER.has(ch.material))return;if(ch.isMesh&&ch.material===v.inLight&&!ownIn)return;ch.visible=false});
  v.g.add(root);v.model=root;v.lic=e.lizenz||'';
  const doors=[],shut=[],wh=[];let nb=0;
  root.traverse(o=>{const n=o.name||'';
    if(RX.door.test(n))doors.push({pv:o,sx:o.position.x>=0?1:-1,o:0,t:0,front:/vorn|front|fahrer|driver/i.test(n)||doors.length<2,base:o.rotation.y});
    else if(RX.shut.test(n))shut.push({m:o,bar:null,y0:0,y1:1,step:null,sx:o.position.x>=0?1:-1});
    else if(RX.wheel.test(n)){const bb=new THREE.Box3().setFromObject(o);o.userData.r=Math.max(.2,(bb.max.y-bb.min.y)/2);wh.push(o)}
    if(o.isMesh){const mn=(o.material&&o.material.name)||'';
      if(RX.blue.test(n)||RX.blue.test(mn))o.material=v.blue[nb++%2];
      else if(RX.head.test(n)||RX.head.test(mn))o.material=v.head;
      else if(RX.tail.test(n)||RX.tail.test(mn))o.material=v.tail}});
  v.doors=doors;v.shutters=shut;v.g.userData.wh=wh;
}

function start(){
  fetch(DIR+'modelle.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).then(cfg=>{
    const list=(cfg&&cfg.modelle||[]).filter(e=>e&&e.typ&&e.datei&&VEH.TYPES[e.typ]);
    info.status=list.length?'lädt':'keine Modelle eingetragen';if(!list.length)return;
    return loadScript('vendor/GLTFLoader.js').then(()=>{const L=new THREE.GLTFLoader();
      list.forEach(e=>{const it={typ:e.typ,datei:e.datei,lizenz:e.lizenz||'',status:'lädt'};info.list.push(it);
        L.load(DIR+e.datei,gl=>{MODELS[e.typ]={e,root:normalize(gl.scene,e,VEH.TYPES[e.typ])};it.status='geladen';VEH.built.filter(v=>v.id===e.typ).forEach(apply);FW.emit('models',e.typ)},
          undefined,err=>{it.status='Fehler';console.warn('Fahrzeugmodell nicht geladen: '+e.datei,err&&err.message||err)})});
      info.status='eingetragen: '+list.length})}).catch(()=>{info.status='nicht verfügbar (Seite über Webserver öffnen)'});
}
VEH.onBuild=apply;
FW.MODELS={info,apply,has:id=>!!MODELS[id]};
start();
})();
