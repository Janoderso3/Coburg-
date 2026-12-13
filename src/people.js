// Feuerwehr-Simulator – Personen
// Gegliederte Figuren (Hüfte, Wirbelsäule, Kopf, Schultern, Ellbogen, Hüftgelenke, Knie) mit
// Dienst- und Einsatzkleidung. Alle Figuren teilen sich instanzierte Meshes je Körperteil:
// wenige Draw Calls, auch bei 30 Personen.
'use strict';
(function(){
const FW=window.FW,{scene,lin}=FW;
const MAX=40;

/* ---------- Geometrien (Gelenk liegt im Ursprung) ---------- */
const g=(ge,f)=>{f&&f(ge);ge.computeVertexNormals();return ge};
const taper=(r0,r1,h,s=10,sz=1)=>g(new THREE.CylinderGeometry(r0,r1,h,s,1),ge=>{ge.translate(0,-h/2,0);ge.scale(1,1,sz)});
// zwei Geometrien zu einer zusammenfügen (ohne Index)
function join(a,b){a=a.toNonIndexed();b=b.toNonIndexed();const ge=new THREE.BufferGeometry();['position','normal'].forEach(k=>{const x=a.attributes[k].array,y=b.attributes[k].array,z=new Float32Array(x.length+y.length);z.set(x);z.set(y,x.length);ge.setAttribute(k,new THREE.BufferAttribute(z,3))});return ge}
const eye=x=>{const ge=new THREE.SphereGeometry(.015,8,6);ge.scale(1,.8,.6);ge.translate(x,.19,.104);return ge};
const GEO={
  shoulder:g(new THREE.SphereGeometry(.064,12,8),ge=>ge.scale(1,.9,.85)),
  eyes:join(eye(.036),eye(-.036)),
  torso:g(new THREE.CylinderGeometry(.2,.155,.54,14,3),ge=>{ge.translate(0,.27,0);ge.scale(1,1,.62);const p=ge.attributes.position;for(let i=0;i<p.count;i++){const y=p.getY(i);if(y>.5)p.setX(i,p.getX(i)*.86)}}),
  pelvis:g(new THREE.CylinderGeometry(.165,.15,.2,12),ge=>{ge.translate(0,-.06,0);ge.scale(1,1,.66)}),
  head:g(new THREE.SphereGeometry(.105,16,12),ge=>{ge.scale(1,1.16,1.06);ge.translate(0,.175,.005)}),
  neck:g(new THREE.CylinderGeometry(.05,.056,.1,8),ge=>ge.translate(0,.03,0)),
  nose:g(new THREE.ConeGeometry(.018,.045,6),ge=>{ge.rotateX(Math.PI/2);ge.translate(0,.165,.11)}),
  hair:g(new THREE.SphereGeometry(.112,14,10,0,Math.PI*2,0,Math.PI*.52),ge=>{ge.scale(1,1.12,1.08);ge.translate(0,.19,-.006)}),
  helmet:g(new THREE.SphereGeometry(.135,16,10,0,Math.PI*2,0,Math.PI*.5),ge=>{ge.scale(1,1.02,1.12);ge.translate(0,.2,0)}),
  brim:g(new THREE.CylinderGeometry(.15,.155,.02,16),ge=>{ge.scale(1,1,1.14);ge.translate(0,.2,-.01)}),
  upper:taper(.055,.047,.31),fore:taper(.047,.037,.27),hand:g(new THREE.SphereGeometry(.045,8,6),ge=>{ge.scale(.8,1.15,.5);ge.translate(0,-.31,0)}),
  thigh:taper(.078,.06,.45),shin:taper(.06,.047,.44),
  foot:g(new THREE.BoxGeometry(.1,.07,.26),ge=>{ge.translate(0,-.475,.05)}),
  band:g(new THREE.CylinderGeometry(1,1,1,14,1,true)),
};
// Instanzierte Meshes je Teil; n = Instanzen pro Person
const PARTS={};
function part(k,geo,rough,n=1,o={}){const m=new THREE.MeshStandardMaterial(Object.assign({roughness:rough,color:0xffffff},o));FW.regMat(m);
  const im=new THREE.InstancedMesh(geo,m,MAX*n);im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);im.castShadow=true;im.receiveShadow=true;im.frustumCulled=false;
  // Farbpuffer für alle Instanzen anlegen (r128 legt ihn in der Größe von count an), danach leer starten
  im.setColorAt(0,new THREE.Color());im.instanceColor.setUsage(THREE.DynamicDrawUsage);im.count=0;scene.add(im);PARTS[k]={im,n};return im}
part('torso',GEO.torso,.85);part('shoulder',GEO.shoulder,.85,2);part('eyes',GEO.eyes,.3);part('pelvis',GEO.pelvis,.85);part('head',GEO.head,.6);part('neck',GEO.neck,.7);part('nose',GEO.nose,.6);
part('hair',GEO.hair,.9);part('helmet',GEO.helmet,.3,1,{metalness:.1});part('brim',GEO.brim,.4);
part('upper',GEO.upper,.85,2);part('fore',GEO.fore,.85,2);part('hand',GEO.hand,.7,2);part('thigh',GEO.thigh,.85,2);part('shin',GEO.shin,.85,2);part('foot',GEO.foot,.6,2);
part('band',GEO.band,.25,10,{metalness:.55});

/* ---------- Farben ---------- */
const C=c=>lin(c);
const SKIN=['#f1c7a5','#e0ac85','#c98e66','#a8724e','#7c5236','#f5d2b8'].map(C),HAIR=['#2b1d14','#4a3020','#6b4a2e','#a77b4d','#d9c08a','#1a1a1a','#8a8a8a','#5a2a18'].map(C);
const OUT={
  dienst:{torso:C('#1c2638'),upper:C('#1c2638'),fore:null,pelvis:C('#23272e'),thigh:C('#23272e'),shin:C('#23272e'),foot:C('#141414'),hand:null},
  einsatz:{torso:C('#1f2b44'),upper:C('#1f2b44'),fore:C('#1f2b44'),pelvis:C('#1f2b44'),thigh:C('#1f2b44'),shin:C('#1f2b44'),foot:C('#101010'),hand:C('#2a2a2a')},
};
const EYE=C('#1d1a18'),BAND_Y=C('#d9c21a'),BAND_S=C('#c9ced2'),HELM={w:C('#f2f2ee'),r:C('#c41a1a'),y:C('#e8d21c')};

/* ---------- Person ---------- */
const persons=[];
const N=()=>new THREE.Object3D();
// look: {skin, hair, bald, helm:'w'|'r'|'y', scale}
function create(look={}){
  const root=N(),hips=N(),spine=N(),head=N(),shL=N(),shR=N(),elL=N(),elR=N(),hpL=N(),hpR=N(),knL=N(),knR=N();
  root.add(hips);hips.position.y=.96;hips.add(spine);spine.position.y=.03;spine.add(head);head.position.y=.53;
  [[shL,1],[shR,-1]].forEach(([s,k])=>{spine.add(s);s.position.set(k*.198,.465,0);s.rotation.z=k*.06});shL.add(elL);shR.add(elR);elL.position.y=elR.position.y=-.31;
  [[hpL,1],[hpR,-1]].forEach(([h,k])=>{hips.add(h);h.position.set(k*.095,-.02,0)});hpL.add(knL);hpR.add(knR);knL.position.y=knR.position.y=-.45;
  const sc=look.scale||1;root.scale.setScalar(sc);
  const p={root,hips,spine,head,shL,shR,elL,elR,hpL,hpR,knL,knR,look,outfit:'dienst',visible:true,ph:Math.random()*6,mode:'idle',blend:0,
    skin:look.skin!=null?SKIN[look.skin%SKIN.length]:SKIN[0],hair:HAIR[(look.hair||0)%HAIR.length],idx:persons.length};
  persons.push(p);return p;
}
function remove(p){const i=persons.indexOf(p);if(i>=0)persons.splice(i,1)}
function setOutfit(p,o){p.outfit=o}

/* ---------- Animation ---------- */
// mode: idle, walk, run, sit, work, stand
const lerp=(a,b,k)=>a+(b-a)*k;
function animate(p,mode,dt,speed=1){
  p.mode=mode;const k=Math.min(1,dt*8);
  const R=(o,ax,v)=>{o.rotation[ax]=lerp(o.rotation[ax],v,k)};
  let hipY=.96,lean=0,aL=0,aR=0,eL=-.12,eR=-.12,lL=0,lR=0,kL=0,kR=0,nod=0;
  if(mode==='walk'||mode==='run'){
    const run=mode==='run',amp=run?1:.62;p.ph+=dt*speed*(run?2.6:3.6);const s=Math.sin(p.ph),c=Math.cos(p.ph);
    lL=-s*.55*amp;lR=s*.55*amp;kL=Math.max(0,c)*1.0*amp+.08;kR=Math.max(0,-c)*1.0*amp+.08;
    aL=s*.5*amp;aR=-s*.5*amp;eL=eR=run?-1.25:-.3;lean=run?.18:.04;hipY=.96-Math.abs(c)*.035*amp;
  }else if(mode==='sit'){hipY=.5;lL=lR=-1.5;kL=kR=1.45;aL=aR=-.55;eL=eR=-.75;lean=-.04}
  else if(mode==='work'){p.ph+=dt*2.2;aL=-.95+Math.sin(p.ph)*.12;aR=-1.0+Math.sin(p.ph+1.7)*.14;eL=eR=-.55;lean=.16;nod=.25}
  else{p.ph+=dt*1.2;aL=aR=.02+Math.sin(p.ph)*.015;nod=Math.sin(p.ph*.5)*.03}
  p.hips.position.y=lerp(p.hips.position.y,hipY,k);
  R(p.spine,'x',lean);R(p.head,'x',nod);
  R(p.shL,'x',aL);R(p.shR,'x',aR);R(p.elL,'x',eL);R(p.elR,'x',eR);
  R(p.hpL,'x',lL);R(p.hpR,'x',lR);R(p.knL,'x',kL);R(p.knR,'x',kR);
}

/* ---------- Instanzen schreiben ---------- */
const Z=new THREE.Matrix4().makeScale(0,0,0),tm=new THREE.Matrix4(),bm=new THREE.Matrix4();
const cnt={};
function put(k,m,col){const P=PARTS[k],i=cnt[k]++;P.im.setMatrixAt(i,m);if(col)P.im.setColorAt(i,col)}
function band(mw,y,r,h,col){bm.makeScale(r,h,r*.66);bm.setPosition(0,y,0);tm.multiplyMatrices(mw,bm);put('band',tm,col)}
function bandL(mw,y,r,h,col){bm.makeScale(r,h,r);bm.setPosition(0,y,0);tm.multiplyMatrices(mw,bm);put('band',tm,col)}
function flush(){
  for(const k in PARTS)cnt[k]=0;
  for(const p of persons){
    if(!p.visible)continue;p.root.updateMatrixWorld(true);
    const o=OUT[p.outfit],E=p.outfit==='einsatz';
    put('torso',p.spine.matrixWorld,o.torso);put('pelvis',p.hips.matrixWorld,o.pelvis);
    put('head',p.head.matrixWorld,p.skin);put('eyes',p.head.matrixWorld,EYE);put('neck',p.head.matrixWorld,E?o.torso:p.skin);put('nose',p.head.matrixWorld,p.skin);
    if(E){put('helmet',p.head.matrixWorld,HELM[p.look.helm||'w']);put('brim',p.head.matrixWorld,HELM[p.look.helm||'w']);put('hair',Z,p.hair)}
    else{put('helmet',Z,p.skin);put('brim',Z,p.skin);put('hair',p.look.bald?Z:p.head.matrixWorld,p.hair)}
    [[p.shL,p.elL],[p.shR,p.elR]].forEach(([s,e])=>{put('shoulder',s.matrixWorld,o.torso);put('upper',s.matrixWorld,o.upper);put('fore',e.matrixWorld,o.fore||p.skin);put('hand',e.matrixWorld,o.hand||p.skin)});
    [[p.hpL,p.knL],[p.hpR,p.knR]].forEach(([h,kn])=>{put('thigh',h.matrixWorld,o.thigh);put('shin',kn.matrixWorld,o.shin);put('foot',kn.matrixWorld,o.foot)});
    if(E){// Reflexstreifen gelb-silber-gelb an Jacke, Ärmeln und Hose
      band(p.spine.matrixWorld,.12,.19,.035,BAND_Y);band(p.spine.matrixWorld,.165,.2,.03,BAND_S);band(p.spine.matrixWorld,.21,.205,.035,BAND_Y);
      bandL(p.elL.matrixWorld,-.12,.05,.05,BAND_S);bandL(p.elR.matrixWorld,-.12,.05,.05,BAND_S);
      bandL(p.knL.matrixWorld,-.2,.06,.06,BAND_S);bandL(p.knR.matrixWorld,-.2,.06,.06,BAND_S);
      bandL(p.knL.matrixWorld,-.27,.058,.03,BAND_Y);bandL(p.knR.matrixWorld,-.27,.058,.03,BAND_Y);
      band(p.spine.matrixWorld,.48,.19,.035,BAND_Y);
    }
  }
  for(const k in PARTS){const P=PARTS[k];P.im.count=cnt[k];P.im.instanceMatrix.needsUpdate=true;if(P.im.instanceColor)P.im.instanceColor.needsUpdate=true}
}
FW.PEOPLE={create,remove,setOutfit,animate,flush,persons,SKIN,HAIR};
})();
