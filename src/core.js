// Feuerwehr-Simulator – Kern
// Hilfsfunktionen, Einstellungen, Renderer, Texturen, Materialien, Bauhilfen,
// Kollision, Interaktionen, Lichtpool und Geometrie-Zusammenführung.
// Alle Module teilen sich den Namensraum window.FW.
'use strict';
(function(){
const FW=window.FW={};
const $=s=>document.querySelector(s);
const $$=s=>[...document.querySelectorAll(s)];
if(!window.THREE){$('#bootT').textContent='Die 3D-Engine konnte nicht geladen werden. Bitte Seite neu laden.';throw new Error('THREE fehlt')}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const coarse=matchMedia('(pointer:coarse)').matches;
const fmtE=n=>new Intl.NumberFormat('de-DE',{style:'currency',currency:'EUR',maximumFractionDigits:0}).format(n);
const pad=n=>String(n).padStart(2,'0');
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const ss=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}}};
Object.assign(FW,{$,$$,esc,coarse,fmtE,pad,clamp,ss,store,SAVE:'fwsim_save_v1',SETK:'fwsim_set_v1'});
// Ereignisse zwischen den Modulen: FW.on('tick',fn), FW.emit('tick',dt)
const HOOKS={};
FW.on=(k,f)=>{(HOOKS[k]||(HOOKS[k]=[])).push(f)};
FW.emit=(k,...a)=>{(HOOKS[k]||[]).forEach(f=>{try{f(...a)}catch(e){console.error(k,e)}})};

/* ---------- Einstellungen ---------- */
// post: Leuchteffekte (Bloom, Kantenglättung), snd: Ton, voice: Sprachdurchsage, funk: Funksprüche vorlesen, inc: Einsatzhäufigkeit (0 aus, 1 selten, 2 normal, 3 häufig)
const DEF={q:coarse?'mittel':'hoch',sh:1,sens:1,fov:72,ts:2,post:coarse?0:1,snd:1,voice:1,funk:1,inc:2};
const S=Object.assign({},DEF,store.get(FW.SETK)||{});
Object.assign(FW,{DEF,S,TS:[1/60,.5,1,2]});

/* ---------- Renderer ---------- */
const cv=$('#c');
let R;
try{R=new THREE.WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance'})}catch(e){$('#boot').hidden=true;$('#err').hidden=false;throw e}
R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1.05;
R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;
const scene=new THREE.Scene();
const lin=c=>new THREE.Color(c).convertSRGBToLinear();
scene.background=lin('#8fbbe0');scene.fog=new THREE.Fog(scene.background.clone(),90,330);
const cam=new THREE.PerspectiveCamera(S.fov,1,.05,700);cam.rotation.order='YXZ';
const hemi=new THREE.HemisphereLight(lin('#cfe0ff'),lin('#4d4638'),.6);scene.add(hemi);
const sun=new THREE.DirectionalLight(lin('#fff1dc'),2.4);
Object.assign(sun.shadow.camera,{left:-46,right:46,top:46,bottom:-46,near:1,far:260});
sun.shadow.bias=-.0004;sun.shadow.normalBias=.03;scene.add(sun,sun.target);
Object.assign(FW,{cv,R,scene,cam,hemi,sun,lin});

// Umgebungskarte für Spiegelungen (Lack, Glas, Metall): einfache Himmel/Hallen-Kuppel
(function(){
  const es=new THREE.Scene();
  const c=document.createElement('canvas');c.width=16;c.height=256;const g=c.getContext('2d');
  const gr=g.createLinearGradient(0,0,0,256);gr.addColorStop(0,'#cfe2f7');gr.addColorStop(.45,'#9fb7cf');gr.addColorStop(.52,'#6e6a62');gr.addColorStop(1,'#2e2b27');
  g.fillStyle=gr;g.fillRect(0,0,16,256);
  const t=new THREE.CanvasTexture(c);t.encoding=THREE.sRGBEncoding;
  es.add(new THREE.Mesh(new THREE.SphereGeometry(50,32,16),new THREE.MeshBasicMaterial({map:t,side:THREE.BackSide})));
  const pm=new THREE.PMREMGenerator(R);
  FW.envMap=pm.fromScene(es,.02).texture;pm.dispose();
  scene.environment=FW.envMap;
})();

function resize(){R.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()}
addEventListener('resize',resize);
function applyQ(){
  const dpr=devicePixelRatio||1;
  R.setPixelRatio(S.q==='hoch'?Math.min(dpr,2):S.q==='mittel'?Math.min(dpr,1.5):Math.min(dpr,1));
  const on=!!S.sh&&S.q!=='niedrig',ms=S.q==='hoch'?2048:1024;
  if(sun.shadow.mapSize.x!==ms){sun.shadow.mapSize.set(ms,ms);if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null}}
  if(R.shadowMap.enabled!==on||sun.castShadow!==on){R.shadowMap.enabled=on;sun.castShadow=on;FW.allMats().forEach(m=>m.needsUpdate=true)}
  FW.lightPool&&FW.lightPool.setSize(S.q==='hoch'?8:S.q==='mittel'?6:4);
  cam.fov=S.fov;resize();
}
FW.applyQ=applyQ;FW.resize=resize;

/* ---------- Texturen ---------- */
const TXT=[];
function ctex(w,h,f,rep=true,dyn=false){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');f(g,w,h);const t=new THREE.CanvasTexture(c);t.userData=t.userData||{};t.encoding=THREE.sRGBEncoding;if(rep)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=Math.min(8,R.capabilities.getMaxAnisotropy());if(dyn){t.userData.f=()=>{g.clearRect(0,0,w,h);f(g,w,h);t.needsUpdate=true};TXT.push(t)}t.userData.canvas=c;return t}
function grain(g,w,h,amp,n,s=2){for(let i=0;i<n;i++){const v=(Math.random()-.5)*amp;g.fillStyle=v>0?'rgba(255,255,255,'+v+')':'rgba(0,0,0,'+(-v)+')';g.fillRect(Math.random()*w,Math.random()*h,s,s)}}
const fill=(c,amp,n,s)=>(g,w,h)=>{g.fillStyle=c;g.fillRect(0,0,w,h);grain(g,w,h,amp,n,s)};
const FC='"Barlow Condensed","Arial Narrow",Arial,sans-serif',FB='Barlow,Arial,sans-serif';
// Textfeld: str darf eine Funktion sein (wird bei Spielstart/Laden neu gezeichnet)
function txt(str,w,h,size,col='#fff',bg=null,weight=700,font=FC){return ctex(w,h,(g)=>{if(bg){g.fillStyle=bg;g.fillRect(0,0,w,h)}g.fillStyle=col;const st=typeof str==='function'?str():str;let fs=size;g.font=weight+' '+fs+'px '+font;while(fs>10&&g.measureText(st).width>w*.92){fs-=2;g.font=weight+' '+fs+'px '+font}g.textAlign='center';g.textBaseline='middle';g.fillText(st,w/2,h/2+3)},false,true)}
const T={
  grass:ctex(256,256,fill('#5b7838',.3,9000,3)),
  asph:ctex(256,256,fill('#47494c',.22,12000,2)),
  conc:ctex(256,256,(g,w,h)=>{fill('#b3b1ab',.12,6000,2)(g,w,h);g.strokeStyle='rgba(0,0,0,.2)';g.lineWidth=2;g.strokeRect(0,0,w,h)}),
  pave:ctex(128,128,(g,w,h)=>{g.fillStyle='#8f8c86';g.fillRect(0,0,w,h);for(let i=0;i<4;i++)for(let j=0;j<4;j++){const l=165+Math.random()*25|0;g.fillStyle=`rgb(${l},${l-3},${l-8})`;g.fillRect(i*32+1,j*32+1,30,30)}}),
  plas:ctex(128,128,fill('#ecebe6',.05,1500,2)),
  render:ctex(128,128,fill('#e6dfcf',.08,2500,2)),
  hallF:ctex(256,256,(g,w,h)=>{fill('#8e949a',.07,5000,2)(g,w,h);g.strokeStyle='rgba(0,0,0,.18)';g.lineWidth=2;g.strokeRect(0,0,w,h)}),
  tile:ctex(128,128,(g,w,h)=>{g.fillStyle='#b9bdbe';g.fillRect(0,0,w,h);for(let i=0;i<2;i++)for(let j=0;j<2;j++){const l=198+Math.random()*14|0;g.fillStyle=`rgb(${l},${l+2},${l+3})`;g.fillRect(i*64+2,j*64+2,60,60)}}),
  wtile:ctex(128,128,(g,w,h)=>{g.fillStyle='#c9cdd0';g.fillRect(0,0,w,h);for(let i=0;i<4;i++)for(let j=0;j<4;j++){const l=236+Math.random()*10|0;g.fillStyle=`rgb(${l},${l},${l+2})`;g.fillRect(i*32+1,j*32+1,30,30)}}),
  lino:ctex(256,256,fill('#7d8a8f',.05,3000,2)),
  wood:ctex(256,256,(g,w,h)=>{g.fillStyle='#a77d55';g.fillRect(0,0,w,h);for(let i=0;i<60;i++){g.strokeStyle=`rgba(70,40,20,${.05+Math.random()*.12})`;g.lineWidth=1+Math.random()*2;g.beginPath();const y=Math.random()*h;g.moveTo(0,y);g.bezierCurveTo(w*.3,y+Math.random()*8-4,w*.6,y+Math.random()*8-4,w,y+Math.random()*6-3);g.stroke()}}),
  brick:ctex(256,128,(g,w,h)=>{g.fillStyle='#c6beb2';g.fillRect(0,0,w,h);const bw=64,bh=h/6;for(let r=0;r<6;r++)for(let i=-1;i<5;i++){const x=i*bw+(r%2?bw/2:0),l=120+Math.random()*42;g.fillStyle=`rgb(${l|0},${l*.42|0},${l*.31|0})`;g.fillRect(x+2,r*bh+2,bw-4,bh-3)}grain(g,w,h,.16,3000,2)}),
  door:ctex(256,256,(g,w,h)=>{g.fillStyle='#b3121c';g.fillRect(0,0,w,h);for(let i=1;i<5;i++){g.fillStyle='rgba(0,0,0,.38)';g.fillRect(0,i*51,w,3);g.fillStyle='rgba(255,255,255,.14)';g.fillRect(0,i*51+3,w,2)}for(let k=0;k<5;k++){g.fillStyle='#dfe3e6';g.fillRect(10+k*49,62,42,30);g.fillStyle='#24313d';g.fillRect(13+k*49,65,36,24)}grain(g,w,h,.05,1500,2)},false),
  checker:ctex(128,128,(g,w,h)=>{g.fillStyle='#a9aeb3';g.fillRect(0,0,w,h);for(let y=0;y<h;y+=16)for(let x=0;x<w;x+=16){g.save();g.translate(x+8,y+8);g.rotate(((x+y)/16)%2?.7:-.7);g.fillStyle='rgba(255,255,255,.55)';g.fillRect(-6,-1.5,12,3);g.fillStyle='rgba(0,0,0,.25)';g.fillRect(-6,1.5,12,1);g.restore()}}),
  flagD:ctex(96,64,(g)=>{['#111','#d0021b','#ffce00'].forEach((c,i)=>{g.fillStyle=c;g.fillRect(0,i*21.4,96,22)})},false),
};
const facF=lit=>(g,w,h)=>{g.fillStyle=lit?'#000':'#f3f1ec';g.fillRect(0,0,w,h);if(!lit)grain(g,w,h,.06,1500,2);for(let k=0;k<4;k++){const x=k*128+38,y=h*.26,ww=52,hh=h*.44;if(!lit){g.fillStyle='#fafafa';g.fillRect(x-5,y-5,ww+10,hh+10);g.fillStyle='#34414e';g.fillRect(x,y,ww,hh);g.fillStyle='#fafafa';g.fillRect(x+ww/2-2,y,4,hh)}else if(Math.random()<.55){g.fillStyle='#ffcf8a';g.fillRect(x,y,ww,hh)}}};
T.fac=ctex(512,128,facF(false));T.facL=ctex(512,128,facF(true));
Object.assign(FW,{TXT,ctex,grain,fill,txt,T,FC,FB});

/* ---------- Materialien ---------- */
const MATS=new Set();
const reg=m=>{MATS.add(m);m.userData.env=m.envMapIntensity;return m};
const M=(c,o={})=>{const m=new THREE.MeshStandardMaterial(Object.assign({roughness:.8},o));m.color=lin(c);if(o.emissive)m.emissive=lin(o.emissive);return reg(m)};
const MP=(c,o={})=>{const m=new THREE.MeshPhysicalMaterial(Object.assign({roughness:.3,clearcoat:1,clearcoatRoughness:.12},o));m.color=lin(c);if(o.emissive)m.emissive=lin(o.emissive);return reg(m)};
const MT=(t,o={})=>{const m=new THREE.MeshStandardMaterial(Object.assign({map:t,roughness:.85},o));if(o.color)m.color=lin(o.color);if(o.emissive)m.emissive=lin(o.emissive);return reg(m)};
const MB=(c,o={})=>{const m=new THREE.MeshBasicMaterial(o);m.color=lin(c);return reg(m)};
const MAT={
  grass:MT(T.grass,{roughness:1,envMapIntensity:.3}),asph:MT(T.asph,{roughness:.95}),conc:MT(T.conc),pave:MT(T.pave),plas:MT(T.plas,{roughness:.9,envMapIntensity:.5}),render:MT(T.render),
  hallF:MT(T.hallF,{roughness:.38,metalness:.05}),tile:MT(T.tile,{roughness:.35}),wtile:MT(T.wtile,{roughness:.25}),lino:MT(T.lino,{roughness:.55}),brick:MT(T.brick,{roughness:.92}),
  woodT:MT(T.wood,{roughness:.55}),checker:MT(T.checker,{roughness:.35,metalness:.8}),
  roof:M('#c8cac6'),roofTop:M('#6d706f'),line:M('#f2f2f0'),yel:M('#e0b20f',{roughness:.5}),wood:M('#9a7452',{roughness:.6}),woodL:M('#c9a77c',{roughness:.6}),
  dark:M('#25282c',{roughness:.55}),char:M('#3a3f46',{roughness:.7}),metal:M('#8e959c',{roughness:.38,metalness:.7}),steel:M('#5d646b',{roughness:.45,metalness:.6}),white:M('#f2f2ef',{roughness:.45}),
  grey:M('#9aa1a7',{roughness:.6}),blueM:M('#2f5ea6',{roughness:.5}),greenM:M('#2e7d4f',{roughness:.5}),
  lamp:M('#ffffff',{emissive:'#fff8ea',emissiveIntensity:1.5}),
  winO:M('#2a3846',{roughness:.12,metalness:.5,emissive:'#ffd6a0',emissiveIntensity:0}),
  winI:MB('#8fbbe0'),frame:M('#eeeeec',{roughness:.5}),
  glassI:reg(Object.assign(new THREE.MeshStandardMaterial({color:lin('#c9dbe6'),roughness:.05,metalness:.1,transparent:true,opacity:.22,depthWrite:false}))),
  slamp:M('#fff4d8',{emissive:'#ffe2a8',emissiveIntensity:0}),
  locker:M('#7f8a94',{roughness:.45,metalness:.4}),lockerR:M('#a8141e',{roughness:.45,metalness:.3}),
  red:MP('#b3121b'),tire:M('#141414',{roughness:.95}),rim:M('#b8bcc1',{roughness:.3,metalness:.8}),
  glass:M('#18222d',{roughness:.06,metalness:.65}),
  doorM:MT(T.door,{roughness:.5,metalness:.2}),helmet:M('#f2f2ee',{roughness:.35}),jacket:M('#c7a865',{roughness:.9}),jacketB:M('#1f2b44',{roughness:.9}),refl:M('#d9dde0',{roughness:.3,metalness:.5}),hose:M('#eae7df',{roughness:.7}),
  fabric:M('#38404a',{roughness:.95}),sofa:M('#5a3f36',{roughness:.95}),bed:M('#e9e6df',{roughness:.95}),blanket:M('#41566e',{roughness:.95}),
  paY:M('#e3bd16',{roughness:.4,metalness:.2}),paG:M('#7d8388',{roughness:.35,metalness:.7}),
  exit:M('#1c9a49',{emissive:'#1c9a49',emissiveIntensity:1.2}),
  screenOff:M('#0b0d10',{roughness:.2,metalness:.3}),
  // Decken: leichte Eigenhelligkeit ersetzt das indirekte Licht von unten
  ceilM:M('#f1f1ed',{roughness:.9,emissive:'#d9d9d4',emissiveIntensity:.32}),
};
const houseMats=[];
const houseMat=c=>{const m=reg(new THREE.MeshStandardMaterial({map:T.fac,emissiveMap:T.facL,roughness:.9}));m.color=lin(c);m.emissive=lin('#ffd39a');m.emissiveIntensity=0;houseMats.push(m);return m};
FW.allMats=()=>[...MATS];
Object.assign(FW,{M,MP,MT,MB,MAT,houseMats,houseMat,regMat:reg});

/* ---------- Bauhilfen ---------- */
const world=new THREE.Group();scene.add(world);
const cols=[],acts=[];
function uvS(ge,sx,sy){const u=ge.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*sx,u.getY(i)*sy);return ge}
// Kollisionsbox. o: Funktion (aktiv?) oder {y0,y1,on,walk}. walk=true: begehbare Oberseite (Treppenstufe, Decke)
function col(x0,x1,z0,z1,o){const c={x0:Math.min(x0,x1),x1:Math.max(x0,x1),z0:Math.min(z0,z1),z1:Math.max(z0,z1),y0:0,y1:50,on:null,walk:false};if(typeof o==='function')c.on=o;else if(o)Object.assign(c,o);cols.push(c);return c}
function bx(w,h,d,m,x,y,z,o={}){const ge=new THREE.BoxGeometry(w,h,d);if(o.uv)uvS(ge,o.uv[0],o.uv[1]);const me=new THREE.Mesh(ge,m);me.position.set(x,y,z);if(o.ry)me.rotation.y=o.ry;me.castShadow=o.cs!==false;me.receiveShadow=true;(o.p||world).add(me);if(o.col)col(x-w/2,x+w/2,z-d/2,z+d/2,{y0:y-h/2,y1:y+h/2,on:o.on||null,walk:!!o.walk});return me}
function pl(w,h,m,x,y,z,ry=0,p=world){const me=new THREE.Mesh(new THREE.PlaneGeometry(w,h),m);me.position.set(x,y,z);me.rotation.y=ry;me.receiveShadow=true;p.add(me);return me}
function fl(w,d,m,x,y,z,u=[1,1],p=world){const ge=uvS(new THREE.PlaneGeometry(w,d),u[0],u[1]);ge.rotateX(-Math.PI/2);const me=new THREE.Mesh(ge,m);me.position.set(x,y,z);me.receiveShadow=true;p.add(me);return me}
function ceil(w,d,m,x,y,z,u=[1,1]){const ge=uvS(new THREE.PlaneGeometry(w,d),u[0],u[1]);ge.rotateX(Math.PI/2);const me=new THREE.Mesh(ge,m);me.position.set(x,y,z);world.add(me);return me}
const WT=.24;
// Wandabschnitte mit Öffnungen: gaps = [[mitte, breite, oberkante, brüstung]]
function segs(a1,a2,h,gaps){const s=[];let c=a1;(gaps||[]).slice().sort((p,q)=>p[0]-q[0]).forEach(([m,w,top,sill=0])=>{const a=m-w/2,b=m+w/2;if(a>c)s.push([c,a,0,h]);if(sill>0)s.push([a,b,0,sill]);if(top<h)s.push([a,b,top,h]);c=b});if(c<a2)s.push([c,a2,0,h]);return s}
// o: {y:basis, cl:verkleidung, cs:seite(+1/-1), in:innenverkleidung (andere Seite), nc:keine Kollision}
function wallX(z,x1,x2,h,gaps,m,o={}){const y0=o.y||0;segs(x1,x2,h,gaps).forEach(([a,b,ya,yb])=>{const w=b-a,hh=yb-ya,cx=(a+b)/2,cy=y0+(ya+yb)/2;bx(w,hh,WT,m,cx,cy,z,{col:!o.nc,uv:[w/2,hh/2]});if(o.cl)bx(w,hh,.04,o.cl,cx,cy,z+o.cs*(WT/2+.02),{uv:[w,hh*2],cs:false});if(o.in)bx(w,hh,.02,o.in,cx,cy,z-o.cs*(WT/2+.01),{uv:[w,hh],cs:false})})}
function wallZ(x,z1,z2,h,gaps,m,o={}){const y0=o.y||0;segs(z1,z2,h,gaps).forEach(([a,b,ya,yb])=>{const w=b-a,hh=yb-ya,cz=(a+b)/2,cy=y0+(ya+yb)/2;bx(WT,hh,w,m,x,cy,cz,{col:!o.nc,uv:[w/2,hh/2]});if(o.cl)bx(.04,hh,w,o.cl,x+o.cs*(WT/2+.02),cy,cz,{uv:[w,hh*2],cs:false});if(o.in)bx(.02,hh,w,o.in,x-o.cs*(WT/2+.01),cy,cz,{uv:[w,hh],cs:false})})}
// Fenster als Flächen auf der Wand (außen spiegelnd, innen Himmelsfarbe)
function win(x,y,z,nx,nz,w,h,inner=true){const ry=Math.atan2(nx,nz),o=WT/2+.07;pl(w+.14,h+.14,MAT.frame,x+nx*(o-.008),y,z+nz*(o-.008),ry);pl(w,h,MAT.winO,x+nx*o,y,z+nz*o,ry);if(inner){pl(w+.1,h+.1,MAT.frame,x-nx*(WT/2+.006),y,z-nz*(WT/2+.006),ry+Math.PI);pl(w,h,MAT.winI,x-nx*(WT/2+.012),y,z-nz*(WT/2+.012),ry+Math.PI)}}
const cylG=new THREE.CylinderGeometry(1,1,1,20);
function cyl(r,h,m,x,y,z,p=world,rx=0,rz=0){const me=new THREE.Mesh(cylG,m);me.scale.set(r,h,r);me.position.set(x,y,z);me.rotation.set(rx,0,rz);me.castShadow=true;me.receiveShadow=true;p.add(me);return me}
Object.assign(FW,{world,cols,acts,uvS,col,bx,pl,fl,ceil,WT,segs,wallX,wallZ,win,cylG,cyl});

/* ---------- Spieler-Kollision mit Stockwerken ---------- */
const STEP=.45,BODY=1.75;
// Höchste begehbare Fläche unter (x,z), die von Höhe y aus erreichbar ist
function floorAt(x,z,y){let best=0;for(const c of cols){if(!c.walk||c.y1>y+STEP||c.y1<=best)continue;if(x<c.x0||x>c.x1||z<c.z0||z>c.z1)continue;if(c.on&&!c.on())continue;best=c.y1}return best}
function collideXZ(p,r){for(let k=0;k<2;k++)for(const c of cols){if(c.walk){if(c.y1<=p.y+STEP||c.y0>=p.y+BODY)continue}else if(c.y1<=p.y+.05||c.y0>=p.y+BODY)continue;if(c.on&&!c.on())continue;const cx=clamp(p.x,c.x0,c.x1),cz=clamp(p.z,c.z0,c.z1),dx=p.x-cx,dz=p.z-cz,d2=dx*dx+dz*dz;if(d2>=r*r)continue;if(d2<1e-9){const a=[p.x-c.x0,c.x1-p.x,p.z-c.z0,c.z1-p.z],m=Math.min(...a),i=a.indexOf(m);if(i===0)p.x=c.x0-r;else if(i===1)p.x=c.x1+r;else if(i===2)p.z=c.z0-r;else p.z=c.z1+r}else{const d=Math.sqrt(d2);p.x=cx+dx/d*r;p.z=cz+dz/d*r}}}
Object.assign(FW,{floorAt,collideXZ,STEP});

/* ---------- Lichtpool: wenige echte Lichter wandern zu den nächstgelegenen Leuchten ---------- */
const lamps=[];
// night=true: Leuchte brennt nur bei Dunkelheit (Straßenlaternen, Außenstrahler)
function lamp(x,y,z,i=1,d=9,c='#fff3e2',night=false){lamps.push({x,y,z,i,d,c:lin(c),night})}
FW.lamp=lamp;FW.lamps=lamps;
FW.lightPool=(function(){
  const MAX=8,pool=[];let n=8,t=0;
  for(let k=0;k<MAX;k++){const l=new THREE.PointLight(0xffffff,0,9,1.4);l.userData={src:null,cur:0};scene.add(l);pool.push(l)}
  // Unsichtbare Lichter zählen im Shader nicht mit: weniger Lichter = schnellere Shader auf Mobilgeräten
  function setSize(k){n=Math.max(0,Math.min(MAX,k));pool.forEach((l,i)=>{l.visible=i<n;if(i>=n)l.userData.src=null})}
  function update(dt,px,py,pz,nf=1){
    t-=dt;
    if(t<=0){t=.2;
      const sc=lamps.filter(L=>!L.night||nf>.05).map(L=>{const dy=Math.abs(L.y-(py+1.2));return[(L.x-px)**2+(L.z-pz)**2+(dy*3)**2,L]}).sort((a,b)=>a[0]-b[0]).slice(0,n).map(e=>e[1]);
      const keep=new Set();pool.forEach((l,i)=>{if(i<n&&l.userData.src&&sc.includes(l.userData.src))keep.add(l.userData.src);else l.userData.src=null});
      const free=sc.filter(L=>!keep.has(L));
      pool.forEach((l,i)=>{if(i<n&&!l.userData.src&&free.length){const L=free.shift();l.userData.src=L;l.userData.cur=0;l.position.set(L.x,L.y,L.z);l.distance=L.d;l.color.copy(L.c)}});
    }
    pool.forEach(l=>{const L=l.userData.src;const tgt=L?L.i*(L.night?nf:1):0;l.userData.cur+=(tgt-l.userData.cur)*Math.min(1,dt*6);l.intensity=l.userData.cur});
  }
  return{setSize,update,pool};
})();

/* ---------- Geometrie zusammenführen (weniger Draw Calls) ---------- */
// Führt alle statischen Meshes unter root je Material zu einem Mesh zusammen.
// Objekte mit userData.dyn (und ihre Kinder) bleiben unverändert.
function mergeInto(root){
  root.updateMatrixWorld(true);
  const inv=new THREE.Matrix4().copy(root.matrixWorld).invert(),buckets=new Map(),old=[];
  (function walk(o){for(const ch of o.children){if(ch.userData.dyn)continue;if(ch.isMesh&&!ch.isInstancedMesh&&!Array.isArray(ch.material)&&!ch.userData.keep){const k=ch.material.uuid+(ch.castShadow?'1':'0');if(!buckets.has(k))buckets.set(k,{m:ch.material,cs:ch.castShadow,list:[]});buckets.get(k).list.push(ch);old.push(ch)}walk(ch)}})(root);
  const tmp=new THREE.Matrix4();
  for(const b of buckets.values()){
    let n=0;const parts=b.list.map(me=>{let ge=me.geometry.index?me.geometry.toNonIndexed():me.geometry.clone();tmp.multiplyMatrices(inv,me.matrixWorld);ge.applyMatrix4(tmp);n+=ge.attributes.position.count;return ge});
    const pos=new Float32Array(n*3),nor=new Float32Array(n*3),uv=new Float32Array(n*2);let o=0;
    parts.forEach(ge=>{const c=ge.attributes.position.count;pos.set(ge.attributes.position.array,o*3);if(ge.attributes.normal)nor.set(ge.attributes.normal.array,o*3);if(ge.attributes.uv)uv.set(ge.attributes.uv.array,o*2);o+=c;ge.dispose()});
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('normal',new THREE.BufferAttribute(nor,3));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.computeBoundingSphere();g.computeBoundingBox();
    const me=new THREE.Mesh(g,b.m);me.castShadow=b.cs;me.receiveShadow=true;root.add(me);
  }
  old.forEach(me=>{me.parent&&me.parent.remove(me)});
  return root;
}
FW.mergeInto=mergeInto;
})();
