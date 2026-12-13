// Feuerwehr-Simulator – Phase 1
// Gesamte Spiellogik (Three.js r128, globales THREE).
{
const $=s=>document.querySelector(s);
const $$=s=>[...document.querySelectorAll(s)];
if(!window.THREE){$('#bootT').textContent='Die 3D-Engine konnte nicht geladen werden. Bitte Seite neu laden.';throw new Error('THREE fehlt')}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const coarse=matchMedia('(pointer:coarse)').matches;
const fmtE=n=>new Intl.NumberFormat('de-DE',{style:'currency',currency:'EUR',maximumFractionDigits:0}).format(n);
const pad=n=>String(n).padStart(2,'0');
const ss=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)};
const store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}}};
const SAVE='fwsim_save_v1',SETK='fwsim_set_v1';

/* ---------- Einstellungen ---------- */
const DEF={q:coarse?'mittel':'hoch',sh:1,sens:1,fov:72,ts:2};
const S=Object.assign({},DEF,store.get(SETK)||{});
const TS=[1/60,.5,1,2];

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

function resize(){R.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()}
addEventListener('resize',resize);
function applyQ(){
  const dpr=devicePixelRatio||1;
  R.setPixelRatio(S.q==='hoch'?Math.min(dpr,2):S.q==='mittel'?Math.min(dpr,1.5):Math.min(dpr,1));
  const on=!!S.sh&&S.q!=='niedrig',ms=S.q==='hoch'?2048:1024;
  if(sun.shadow.mapSize.x!==ms){sun.shadow.mapSize.set(ms,ms);if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null}}
  if(R.shadowMap.enabled!==on||sun.castShadow!==on){R.shadowMap.enabled=on;sun.castShadow=on;scene.traverse(o=>{if(o.material)[].concat(o.material).forEach(m=>m.needsUpdate=true)})}
  cam.fov=S.fov;resize();
}

/* ---------- Texturen ---------- */
const TXT=[];
function ctex(w,h,f,rep=true,txt=false){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');f(g,w,h);const t=new THREE.CanvasTexture(c);t.encoding=THREE.sRGBEncoding;if(rep)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=Math.min(8,R.capabilities.getMaxAnisotropy());if(txt){t.userData=t.userData||{};t.userData.f=()=>{g.clearRect(0,0,w,h);f(g,w,h);t.needsUpdate=true};TXT.push(t)}return t}
function grain(g,w,h,amp,n,s=2){for(let i=0;i<n;i++){const v=(Math.random()-.5)*amp;g.fillStyle=v>0?'rgba(255,255,255,'+v+')':'rgba(0,0,0,'+(-v)+')';g.fillRect(Math.random()*w,Math.random()*h,s,s)}}
const fill=(c,amp,n,s)=>(g,w,h)=>{g.fillStyle=c;g.fillRect(0,0,w,h);grain(g,w,h,amp,n,s)};
const FC='"Barlow Condensed","Arial Narrow",Arial,sans-serif',FB='Barlow,Arial,sans-serif';
function txt(str,w,h,size,col='#fff',bg=null,weight=700){return ctex(w,h,(g)=>{if(bg){g.fillStyle=bg;g.fillRect(0,0,w,h)}g.fillStyle=col;const st=typeof str==='function'?str():str;let fs=size;g.font=weight+' '+fs+'px '+FC;while(fs>10&&g.measureText(st).width>w*.92){fs-=2;g.font=weight+' '+fs+'px '+FC}g.textAlign='center';g.textBaseline='middle';g.fillText(st,w/2,h/2+3)},false,true)}
const T={
  grass:ctex(256,256,fill('#5b7838',.3,9000,3)),
  asph:ctex(256,256,fill('#47494c',.22,12000,2)),
  conc:ctex(256,256,(g,w,h)=>{fill('#b3b1ab',.12,6000,2)(g,w,h);g.strokeStyle='rgba(0,0,0,.2)';g.lineWidth=2;g.strokeRect(0,0,w,h)}),
  pave:ctex(128,128,(g,w,h)=>{g.fillStyle='#8f8c86';g.fillRect(0,0,w,h);for(let i=0;i<4;i++)for(let j=0;j<4;j++){const l=165+Math.random()*25|0;g.fillStyle=`rgb(${l},${l-3},${l-8})`;g.fillRect(i*32+1,j*32+1,30,30)}}),
  plas:ctex(128,128,fill('#ecebe6',.05,1500,2)),
  render:ctex(128,128,fill('#e6dfcf',.08,2500,2)),
  hallF:ctex(256,256,fill('#90969c',.07,5000,2)),
  tile:ctex(128,128,(g,w,h)=>{g.fillStyle='#b9bdbe';g.fillRect(0,0,w,h);for(let i=0;i<2;i++)for(let j=0;j<2;j++){const l=198+Math.random()*14|0;g.fillStyle=`rgb(${l},${l+2},${l+3})`;g.fillRect(i*64+2,j*64+2,60,60)}}),
  brick:ctex(256,128,(g,w,h)=>{g.fillStyle='#c6beb2';g.fillRect(0,0,w,h);const bw=64,bh=h/6;for(let r=0;r<6;r++)for(let i=-1;i<5;i++){const x=i*bw+(r%2?bw/2:0),l=120+Math.random()*42;g.fillStyle=`rgb(${l|0},${l*.42|0},${l*.31|0})`;g.fillRect(x+2,r*bh+2,bw-4,bh-3)}grain(g,w,h,.16,3000,2)}),
  shut:ctex(64,128,(g,w,h)=>{for(let y=0;y<h;y+=16){const gr=g.createLinearGradient(0,y,0,y+16);gr.addColorStop(0,'#eef1f3');gr.addColorStop(.7,'#b9bec4');gr.addColorStop(1,'#6c727a');g.fillStyle=gr;g.fillRect(0,y,w,16)}}),
  door:ctex(256,256,(g,w,h)=>{g.fillStyle='#b3121c';g.fillRect(0,0,w,h);for(let i=1;i<5;i++){g.fillStyle='rgba(0,0,0,.38)';g.fillRect(0,i*51,w,3);g.fillStyle='rgba(255,255,255,.14)';g.fillRect(0,i*51+3,w,2)}for(let k=0;k<5;k++){g.fillStyle='#dfe3e6';g.fillRect(10+k*49,62,42,30);g.fillStyle='#24313d';g.fillRect(13+k*49,65,36,24)}grain(g,w,h,.05,1500,2)},false),
  comp:ctex(128,256,(g,w,h)=>{g.fillStyle='#2a2e33';g.fillRect(0,0,w,h);g.fillStyle='#5b6067';[70,150,225].forEach(y=>g.fillRect(0,y,w,6));const c=['#d3a91a','#c42020','#e9e9e9','#2c62b4','#3a3a3a','#e0701c'];for(let i=0;i<12;i++){g.fillStyle=c[i%6];const y=[20,100,178][i%3],hh=[46,46,44][i%3];g.fillRect(8+(i*29)%104,y+(i%2)*6,22,hh-(i%2)*6)}},false),
  rear:ctex(256,256,(g,w,h)=>{const y0=h*.74;for(let y=0;y<y0;y+=8){g.fillStyle=(y/8)%2?'#c4c9ce':'#9ca2a8';g.fillRect(0,y,w,8)}g.fillStyle='#f0d21a';g.fillRect(0,y0,w,h-y0);g.fillStyle='#d4161b';for(let x=-80;x<w+80;x+=44){g.beginPath();g.moveTo(x,h);g.lineTo(x+22,h);g.lineTo(x+22+(h-y0),y0);g.lineTo(x+(h-y0),y0);g.fill()}},false),
  flagD:ctex(96,64,(g)=>{['#111','#d0021b','#ffce00'].forEach((c,i)=>{g.fillStyle=c;g.fillRect(0,i*21.4,96,22)})},false),
};
const facF=lit=>(g,w,h)=>{g.fillStyle=lit?'#000':'#f3f1ec';g.fillRect(0,0,w,h);if(!lit)grain(g,w,h,.06,1500,2);for(let k=0;k<4;k++){const x=k*128+38,y=h*.26,ww=52,hh=h*.44;if(!lit){g.fillStyle='#fafafa';g.fillRect(x-5,y-5,ww+10,hh+10);g.fillStyle='#34414e';g.fillRect(x,y,ww,hh);g.fillStyle='#fafafa';g.fillRect(x+ww/2-2,y,4,hh)}else if(Math.random()<.55){g.fillStyle='#ffcf8a';g.fillRect(x,y,ww,hh)}}};
T.fac=ctex(512,128,facF(false));T.facL=ctex(512,128,facF(true));

/* ---------- Materialien ---------- */
const M=(c,o={})=>{const m=new THREE.MeshStandardMaterial(Object.assign({roughness:.8},o));m.color=lin(c);if(o.emissive)m.emissive=lin(o.emissive);return m};
const MT=(t,o={})=>new THREE.MeshStandardMaterial(Object.assign({map:t,roughness:.85},o));
const MAT={
  grass:MT(T.grass,{roughness:1}),asph:MT(T.asph,{roughness:.95}),conc:MT(T.conc),pave:MT(T.pave),plas:MT(T.plas,{roughness:.9}),render:MT(T.render),
  hallF:MT(T.hallF,{roughness:.42,metalness:.05}),tile:MT(T.tile,{roughness:.35}),brick:MT(T.brick,{roughness:.92}),
  roof:M('#c8cac6'),roofTop:M('#6d706f'),line:M('#f2f2f0'),yel:M('#e0b20f',{roughness:.5}),wood:M('#9a7452',{roughness:.6}),woodL:M('#c9a77c',{roughness:.6}),
  dark:M('#25282c',{roughness:.55}),char:M('#3a3f46',{roughness:.7}),metal:M('#8e959c',{roughness:.38,metalness:.7}),white:M('#f2f2ef',{roughness:.45}),
  lamp:M('#ffffff',{emissive:'#fff8ea',emissiveIntensity:1.5}),
  winO:M('#2a3846',{roughness:.12,metalness:.5,emissive:'#ffd6a0',emissiveIntensity:0}),
  winI:new THREE.MeshBasicMaterial({color:0x8fbbe0}),frame:M('#eeeeec',{roughness:.5}),
  slamp:M('#fff4d8',{emissive:'#ffe2a8',emissiveIntensity:0}),
  locker:M('#7f8a94',{roughness:.45,metalness:.4}),lockerR:M('#a8141e',{roughness:.45,metalness:.3}),
  red:M('#b80f1a',{roughness:.3,metalness:.25}),tire:M('#141414',{roughness:.95}),rim:M('#b8bcc1',{roughness:.3,metalness:.8}),
  glass:M('#18222d',{roughness:.06,metalness:.65}),head:M('#ffffff',{emissive:'#fff6dd',emissiveIntensity:.5}),tail:M('#5a0000',{emissive:'#ff2010',emissiveIntensity:.25}),
  alu:MT(T.shut,{roughness:.32,metalness:.85}),comp:MT(T.comp,{roughness:.8}),rear:MT(T.rear,{roughness:.5,metalness:.3}),
  doorM:MT(T.door,{roughness:.5,metalness:.2}),helmet:M('#f2f2ee',{roughness:.35}),jacket:M('#c7a865',{roughness:.9}),hose:M('#eae7df',{roughness:.7}),
};
const houseMats=[];
const houseMat=c=>{const m=new THREE.MeshStandardMaterial({map:T.fac,emissiveMap:T.facL,roughness:.9});m.color=lin(c);m.emissive=lin('#ffd39a');m.emissiveIntensity=0;houseMats.push(m);return m};

/* ---------- Bauhilfen ---------- */
const world=new THREE.Group();scene.add(world);
const cols=[],acts=[];
function uvS(ge,sx,sy){const u=ge.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*sx,u.getY(i)*sy);return ge}
function bx(w,h,d,m,x,y,z,o={}){const ge=new THREE.BoxGeometry(w,h,d);if(o.uv)uvS(ge,o.uv[0],o.uv[1]);const me=new THREE.Mesh(ge,m);me.position.set(x,y,z);me.castShadow=o.cs!==false;me.receiveShadow=true;(o.p||world).add(me);if(o.col)cols.push({x0:x-w/2,x1:x+w/2,z0:z-d/2,z1:z+d/2,on:o.on});return me}
function pl(w,h,m,x,y,z,ry=0,p=world){const me=new THREE.Mesh(new THREE.PlaneGeometry(w,h),m);me.position.set(x,y,z);me.rotation.y=ry;me.receiveShadow=true;p.add(me);return me}
function fl(w,d,m,x,y,z,u=[1,1]){const ge=uvS(new THREE.PlaneGeometry(w,d),u[0],u[1]);ge.rotateX(-Math.PI/2);const me=new THREE.Mesh(ge,m);me.position.set(x,y,z);me.receiveShadow=true;world.add(me);return me}
const col=(x0,x1,z0,z1,on)=>cols.push({x0,x1,z0,z1,on});
const WT=.24;
function segs(a1,a2,h,gaps){const s=[];let c=a1;(gaps||[]).slice().sort((p,q)=>p[0]-q[0]).forEach(([m,w,dh])=>{const a=m-w/2,b=m+w/2;if(a>c)s.push([c,a,0,h]);if(dh<h)s.push([a,b,dh,h]);c=b});if(c<a2)s.push([c,a2,0,h]);return s}
function wallX(z,x1,x2,h,gaps,m,cl,cs){segs(x1,x2,h,gaps).forEach(([a,b,y0,y1])=>{const w=b-a,hh=y1-y0,cx=(a+b)/2,cy=(y0+y1)/2;bx(w,hh,WT,m,cx,cy,z,{col:y0===0,uv:[w/2,hh/2]});if(cl)bx(w,hh,.04,cl,cx,cy,z+cs*(WT/2+.02),{uv:[w,hh*2],cs:false})})}
function wallZ(x,z1,z2,h,gaps,m,cl,cs){segs(z1,z2,h,gaps).forEach(([a,b,y0,y1])=>{const w=b-a,hh=y1-y0,cz=(a+b)/2,cy=(y0+y1)/2;bx(WT,hh,w,m,x,cy,cz,{col:y0===0,uv:[w/2,hh/2]});if(cl)bx(.04,hh,w,cl,x+cs*(WT/2+.02),cy,cz,{uv:[w,hh*2],cs:false})})}
function win(x,y,z,nx,nz,w,h,inner=true){const ry=Math.atan2(nx,nz),o=WT/2+.07;pl(w+.14,h+.14,MAT.frame,x+nx*(o-.008),y,z+nz*(o-.008),ry);pl(w,h,MAT.winO,x+nx*o,y,z+nz*o,ry);if(inner){pl(w+.1,h+.1,MAT.frame,x-nx*(WT/2+.006),y,z-nz*(WT/2+.006),ry+Math.PI);pl(w,h,MAT.winI,x-nx*(WT/2+.012),y,z-nz*(WT/2+.012),ry+Math.PI)}}
const cylG=new THREE.CylinderGeometry(1,1,1,20);
function cyl(r,h,m,x,y,z,p=world,rx=0,rz=0){const me=new THREE.Mesh(cylG,m);me.scale.set(r,h,r);me.position.set(x,y,z);me.rotation.set(rx,0,rz);me.castShadow=true;me.receiveShadow=true;p.add(me);return me}

/* ---------- Spielzustand ---------- */
function fresh(name,cmdr,diff){const b=[400000,250000,150000][diff];return{name,cmdr,diff,min:7*60,budget:b,log:[{d:1,t:'Haushaltsmittel der Gemeinde',a:b}],gear:false,stats:{kaffee:0,eins:0},lastDay:1}}
let G=fresh('Lindenbach','',1);
const day=(m=G.min)=>Math.floor(m/1440)+1;
const clock=(m=G.min)=>{const x=Math.floor(((m%1440)+1440)%1440);return pad(Math.floor(x/60))+':'+pad(x%60)};
const P={x:2,z:4.8,yaw:0,pitch:-.05,bob:0};

/* ---------- Gelände und Straße ---------- */
fl(500,500,MAT.grass,0,0,0,[125,125]);
fl(500,7.5,MAT.asph,0,.02,24.25,[125,2]);
fl(500,1.5,MAT.pave,0,.025,19.75,[250,.75]);fl(500,1.5,MAT.pave,0,.025,28.75,[250,.75]);
for(let x=-246;x<250;x+=6)fl(3,.15,MAT.line,x,.03,24.25);
fl(24,13,MAT.conc,6,.03,12.5,[6,3.25]);
fl(4,13,MAT.pave,-14,.03,12.5,[2,6.5]);
fl(16,12,MAT.asph,-32,.03,12.5,[4,3]);
for(let i=0;i<6;i++)fl(.12,5,MAT.line,-39.5+i*2.8,.035,10);
fl(6,13,MAT.conc,-25,.03,-4,[1.5,3]);
fl(28,6,MAT.conc,6,.03,-17,[7,1.5]);

/* ---------- Feuerwache ---------- */
fl(24,20,MAT.hallF,6,.035,-4,[6,5]);
fl(16,20,MAT.tile,-14,.035,-4,[16,20]);
for(const x of [2,10]){fl(.14,18,MAT.yel,x,.04,-4.5)}
for(const x of [-2,6,14]){fl(4.4,.14,MAT.yel,x,.04,4.2)}
const BAYX=[-2,6,14];
wallX(6,-6,18,6.5,BAYX.map(x=>[x,4.6,4.6]),MAT.plas,MAT.brick,1);
wallX(-14,-6,18,6.5,[],MAT.plas,MAT.brick,-1);
wallZ(18,-14,6,6.5,[],MAT.plas,MAT.brick,1);
wallZ(-6,-14,6,6.5,[[0,1.2,2.2]],MAT.plas);
bx(.04,3,20.2,MAT.brick,-6-WT/2-.02,5,-4,{uv:[20,6],cs:false});
wallX(6,-22,-6,3.2,[[-14,1.6,2.3]],MAT.plas,MAT.render,1);
wallX(-14,-22,-6,3.2,[],MAT.plas,MAT.render,-1);
wallZ(-22,-14,6,3.2,[],MAT.plas,MAT.render,-1);
wallZ(-16,-14,6,3.2,[[-9,1.1,2.2],[1,1.1,2.2]],MAT.plas);
wallZ(-12,-14,6,3.2,[[-9,1.1,2.2],[1,1.1,2.2]],MAT.plas);
wallX(-4,-22,-16,3.2,[],MAT.plas);wallX(-4,-12,-6,3.2,[],MAT.plas);
bx(16.5,.3,20.5,MAT.roof,-14,3.35,-4);bx(16.7,.12,20.7,MAT.roofTop,-14,3.56,-4,{cs:false});
bx(24.5,.35,20.5,MAT.roof,6,6.675,-4);bx(24.7,.14,20.7,MAT.roofTop,6,6.92,-4,{cs:false});
bx(2.8,.14,1.5,MAT.dark,-14,2.62,6.9);
const entTex=txt('Feuerwache · Eingang',512,64,40,'#1d2126');pl(2.2,.28,new THREE.MeshStandardMaterial({map:entTex,transparent:true}),-14,2.9,6.2);
// Fenster
[-10.6,-7.6].forEach(x=>win(x,1.65,6,0,1,1.8,1.3));
[-20.3,-17.7].forEach(x=>win(x,2.3,6,0,1,1,.5));
[-11,-7,-1].forEach(z=>win(-22,2.3,z,-1,0,1.2,.5));
win(-9,1.65,-14,0,-1,2,1.3);win(-19,2.3,-14,0,-1,1.4,.5);
[-10,-4,2].forEach(z=>win(18,5.1,z,1,0,3.2,.9));
[0,8].forEach(x=>win(x,5.1,-14,0,-1,3.2,.9));
// Schild
const signTex=txt(()=>('Feuerwehr '+G.name).toUpperCase(),1024,128,92,'#fff','#b3121c');
pl(15,1.6,new THREE.MeshStandardMaterial({map:signTex,roughness:.5}),6,5.6,6+WT/2+.06);
// Schlauchturm
bx(3,16,3,MAT.brick,-23.6,8,-10,{col:true,uv:[3,32]});bx(3.4,.3,3.4,MAT.roofTop,-23.6,16.15,-10);
for(let y=4;y<15;y+=3.2){pl(.5,1.4,MAT.glass,-23.6,y,-10+1.51);}
// Rolltore
const doors=BAYX.map((x,i)=>{const ge=new THREE.BoxGeometry(4.6,4.6,.08);ge.translate(0,-2.3,0);const m=new THREE.Mesh(ge,MAT.doorM);m.position.set(x,4.6,6);m.castShadow=true;m.receiveShadow=true;world.add(m);
  bx(4.9,.5,.5,MAT.metal,x,4.85,5.55,{cs:false});
  const d={i,x,m,open:0,target:0};col(x-2.3,x+2.3,5.9,6.1,()=>d.open<.85);
  bx(.14,.22,.06,MAT.dark,x+2.75,1.4,6-WT/2-.03);const led=bx(.05,.05,.02,M('#2aff6a',{emissive:'#2aff6a',emissiveIntensity:1.5}),x+2.75,1.44,6-WT/2-.065,{cs:false});
  bx(.14,.22,.06,MAT.metal,x+2.75,1.4,6+WT/2+.07);d.led=led;
  acts.push({x:x+2.75,z:6,r:2.2,label:()=>'Tor '+(i+1)+(d.target?' schließen':' öffnen'),run:()=>{d.target=d.target?0:1;toast('Tor '+(i+1)+(d.target?' öffnet':' schließt'))}});
  return d});
// Beleuchtung innen
const PL=[];
[[-2,6,-4,1.2,18],[6,6,-4,1.2,18],[14,6,-4,1.2,18],[-9,3,1,.9,9],[-9,3,-9,.9,9],[-19,3,-9,.8,9],[-19,3,1,.8,9],[-14,3,-4,.7,10]].forEach(([x,y,z,i,d])=>{const l=new THREE.PointLight(lin('#fff3e2'),i,d,1.4);l.position.set(x,y-.4,z);scene.add(l);PL.push(l)});
for(const x of [-2,6,14])for(const z of [-9,-1])bx(.3,.08,4.2,MAT.lamp,x,6.44,z,{cs:false});
[[-9,1],[-9,-9],[-19,-9],[-19,1],[-14,-8],[-14,0]].forEach(([x,z])=>bx(1.2,.05,.6,MAT.lamp,x,3.17,z,{cs:false}));
// Flutlicht Vorplatz
const spots=[0,12].map(x=>{const s=new THREE.SpotLight(lin('#fff1d6'),0,34,.95,.55,1.2);s.position.set(x,6.3,6.7);s.target.position.set(x,0,15);scene.add(s,s.target);bx(.5,.25,.35,MAT.dark,x,6.3,6.4,{cs:false});return s});

/* ---------- Einrichtung ---------- */
function table(x,z,w,d){bx(w,.06,d,MAT.woodL,x,.75,z);[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.06,.72,.06,MAT.metal,x+a*(w/2-.1),.36,z+b*(d/2-.1)));col(x-w/2,x+w/2,z-d/2,z+d/2)}
function chair(x,z,ry){const g=new THREE.Group();g.position.set(x,0,z);g.rotation.y=ry;world.add(g);bx(.46,.06,.46,MAT.char,0,.46,0,{p:g});bx(.46,.5,.05,MAT.char,0,.74,-.21,{p:g});[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.035,.44,.035,MAT.metal,a*.2,.22,b*.2,{p:g,cs:false}))}
// Aufenthaltsraum
table(-9.2,2.4,2.6,1.1);[-10.1,-9.2,-8.3].forEach(x=>{chair(x,1.5,0);chair(x,3.3,Math.PI)});
bx(3.2,.9,.62,MAT.white,-9.4,.45,-3.55,{col:true});bx(3.24,.04,.66,MAT.dark,-9.4,.92,-3.55);bx(3.2,.7,.36,MAT.white,-9.4,2.15,-3.7);
bx(.32,.42,.36,MAT.dark,-10.6,1.15,-3.6);bx(.6,.02,.4,MAT.metal,-8.4,.95,-3.55);
bx(.06,.72,1.25,MAT.dark,-11.85,1.7,4.3);
bx(.9,.85,.6,MAT.white,-6.55,.43,4.9,{col:true});
acts.push({x:-10.6,z:-3.2,r:1.6,label:()=>'Kaffee kochen',run:()=>{G.stats.kaffee++;G.min+=4;toast('Kaffee ist durchgelaufen ('+G.stats.kaffee+'. Kanne)')}});
// Büro
bx(1.8,.05,.8,MAT.wood,-9,.74,-12.9);[[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([a,b])=>bx(.05,.72,.05,MAT.metal,-9+a*.82,.36,-12.9+b*.33));col(-9.9,-8.1,-13.3,-12.5);
bx(.56,.34,.04,MAT.dark,-9,1.05,-13.15);pl(.52,.3,new THREE.MeshBasicMaterial({color:lin('#3a6ea8')}),-9,1.05,-13.125);bx(.06,.2,.06,MAT.dark,-9,.85,-13.18);
chair(-9,-12.1,Math.PI);
bx(.4,2,1.6,MAT.woodL,-11.6,1,-11,{col:true});
for(let i=0;i<4;i++)bx(.3,.3,1.4,i%2?MAT.red:MAT.char,-11.6,.35+i*.48,-11,{cs:false});
const am=document.createElement('canvas');am.width=1024;am.height=576;const ag=am.getContext('2d');const amTex=new THREE.CanvasTexture(am);amTex.encoding=THREE.sRGBEncoding;
bx(.05,1,1.72,MAT.dark,-6-WT/2-.03,1.8,-9);pl(1.6,.9,new THREE.MeshBasicMaterial({map:amTex,toneMapped:false}),-6-WT/2-.06,1.8,-9,-Math.PI/2);
acts.push({x:-6.4,z:-9,r:2.2,label:()=>'Alarmmonitor ansehen',run:showAM});
acts.push({x:-9,z:-12.4,r:1.5,label:()=>'Wachenbuch am Schreibtisch öffnen',run:()=>openBook('ov')});
// Flur: Aushang
const boardTex=ctex(512,384,(g,w,h)=>{g.fillStyle='#b48a5a';g.fillRect(0,0,w,h);g.fillStyle='#fff';g.fillRect(24,24,220,300);g.fillStyle='#fff6c8';g.fillRect(270,40,210,150);g.fillStyle='#fff';g.fillRect(280,210,190,140);g.fillStyle='#222';g.font='700 26px '+FB;g.fillText('Dienstplan',40,62);g.fillText('Übung',290,76);g.font='18px '+FB;for(let i=0;i<9;i++)g.fillRect(40,90+i*24,170-(i*13)%60,4);for(let i=0;i<4;i++)g.fillRect(290,100+i*20,150,4);for(let i=0;i<5;i++)g.fillRect(296,240+i*20,150-(i*17)%50,4)},false);
pl(1.6,1.2,new THREE.MeshStandardMaterial({map:boardTex,roughness:.8}),-12-WT/2-.01,1.6,-1.2,-Math.PI/2);
acts.push({x:-12.6,z:-1.2,r:1.6,label:()=>'Aushang lesen',run:()=>dlg('Aushang',`<h3>Dienstbetrieb</h3><div class="row"><span>Übungsdienst</span><span>Mittwoch, 19:00 Uhr</span></div><div class="row"><span>Atemschutzübung</span><span>Erster Samstag im Monat</span></div><div class="row"><span>Fahrzeugpflege</span><span>Nach jedem Einsatz</span></div><h3>Hinweise</h3><ul><li>Fahrzeuge nach der Rückkehr sofort wieder einsatzbereit machen.</li><li>Einsatzkleidung gehört an den Haken in der Fahrzeughalle.</li><li>Tore nach dem Ausrücken schließen.</li></ul>`)});
// Umkleide
for(let z=-13.6;z<-4.3;z+=.56){bx(.5,1.9,.53,MAT.locker,-21.6,.95,z);pl(.46,1.8,(Math.round(z*10))%2?MAT.locker:MAT.lockerR,-21.6+.252,.95,z,Math.PI/2)}
col(-21.88,-21.34,-13.9,-4.1);
bx(.42,.44,4,MAT.wood,-19,.22,-9,{col:true});
acts.push({x:-21.2,z:-9,r:1.8,label:()=>G.gear?'Dienstkleidung anziehen':'Einsatzkleidung anlegen',run:toggleGear});
// Sanitär
[-2.6,-1.2].forEach(z=>{bx(.5,.14,.42,MAT.white,-21.6,.85,z);pl(.5,.7,MAT.glass,-21.87,1.6,z,Math.PI/2)});col(-21.88,-21.3,-3,-.8);
[2.2,4.2].forEach(z=>bx(1.6,2,.05,MAT.char,-21.1,1,z,{col:true}));
[3.2,5.2].forEach(z=>{bx(.42,.42,.6,MAT.white,-21.55,.21,z);col(-21.88,-21.3,z-.3,z+.3)});
// Halle: Werkstatt, Schlauchpflege, Lager, Einsatzkleidung
bx(2.6,.9,.7,MAT.char,1.5,.45,-13.45,{col:true});bx(2.64,.05,.74,MAT.wood,1.5,.92,-13.45);bx(2.4,1.2,.03,MAT.metal,1.5,1.8,-13.86);
for(let i=0;i<5;i++)bx(.06,.32,.04,MAT.dark,.6+i*.45,1.75,-13.82,{cs:false});
bx(2.8,2.1,.5,MAT.metal,-3.6,1.05,-13.6,{col:true});
for(let r=0;r<3;r++)for(let k=0;k<5;k++)cyl(.22,.12,MAT.hose,-4.7+k*.55,.45+r*.65,-13.3,world,Math.PI/2);
for(let s=0;s<2;s++){bx(4.2,2.4,.6,MAT.metal,12.4+s*.0,1.2,-13.55,{col:true});}
const crate=[M('#2f5ea6'),M('#c9a21a'),M('#7a7f86'),M('#b3121c')];
for(let r=0;r<3;r++)for(let k=0;k<6;k++)bx(.55,.5,.45,crate[(r+k)%4],10.6+k*.68,.4+r*.78,-13.4,{cs:false});
for(let z=-10.5;z<=1;z+=.66){bx(.56,2,.56,MAT.locker,17.55,1,z);const hz=z;cyl(.16,.14,MAT.helmet,17.45,1.95,hz);bx(.32,.75,.36,MAT.jacket,17.45,1.25,hz,{cs:false});bx(.3,.6,.3,M('#2b3a55'),17.45,.45,hz,{cs:false})}
col(17.2,17.88,-10.9,1.4);
acts.push({x:17.1,z:-5,r:2,label:()=>G.gear?'Einsatzkleidung ablegen':'Einsatzkleidung anlegen',run:toggleGear});
function toggleGear(){G.gear=!G.gear;toast(G.gear?'Einsatzkleidung angelegt: Jacke, Hose, Stiefel, Helm':'Dienstkleidung angezogen');hudT=-1}

/* ---------- Fahrzeuge ---------- */
const fwTex=txt('FEUERWEHR',512,96,80,'#ffffff');const fwMat=new THREE.MeshStandardMaterial({map:fwTex,transparent:true,roughness:.4});
function wheel(p,x,z,r,w){cyl(r,w,MAT.tire,x,r,z,p,0,Math.PI/2);cyl(r*.56,w+.02,MAT.rim,x,r,z,p,0,Math.PI/2)}
function blueMats(){return[0,1].map(()=>M('#1238d0',{emissive:'#2a5cff',emissiveIntensity:.05,roughness:.2}))}
function mkTruck(s){
  const g=new THREE.Group(),L=s.len,W=s.wid,C=s.cab,H=s.bodyH,y0=.95,o={p:g},bm=blueMats(),blues=[],shut=[];
  bx(W-.5,.42,L-.8,MAT.dark,0,.78,0,o);
  [L/2-1.45,-L/2+1.75].forEach(z=>[-1,1].forEach(sx=>wheel(g,sx*(W/2-.27),z,.52,.38)));
  bx(W,2.2,C,MAT.red,0,y0+1.1,L/2-C/2,o);
  const zf=L/2+.006;
  pl(W-.3,.95,MAT.glass,0,y0+1.6,zf,0,g);pl(W-.6,.45,MAT.dark,0,y0+.55,zf,0,g);
  pl(1.5,.27,fwMat,0,y0+2.0+.12,zf+.002,0,g).position.y=y0+2.05;
  bx(W+.04,.3,.24,MAT.dark,0,y0+.02,L/2+.07,o);
  bx(W-.3,.1,.34,MAT.dark,0,y0+2.25,L/2-.45,o);
  [-1,1].forEach((sx,k)=>{
    bx(.34,.16,.04,MAT.head,sx*(W/2-.34),y0+.34,zf+.01,o);
    blues.push(bx(.18,.07,.03,bm[k],sx*.55,y0+.82,zf+.01,o));
    blues.push(bx(.52,.15,.3,bm[k],sx*(W/2-.5),y0+2.37,L/2-.45,o));
    pl(.95,.8,MAT.glass,sx*(W/2+.006),y0+1.6,L/2-.62,sx*Math.PI/2,g);
    if(C>2.3)pl(C-1.55,.72,MAT.glass,sx*(W/2+.006),y0+1.62,L/2-(C+1)/2-.1,sx*Math.PI/2,g);
    pl(1.25,.24,fwMat,sx*(W/2+.007),y0+.82,L/2-.72,sx*Math.PI/2,g);
    bx(.08,.36,.2,MAT.dark,sx*(W/2+.28),y0+1.6,L/2-.25,o);bx(.3,.03,.03,MAT.dark,sx*(W/2+.14),y0+1.74,L/2-.25,o);
  });
  const BL=L-C-.1,bz=-L/2+BL/2;
  bx(W,H,BL,MAT.red,0,y0+H/2,bz,o);
  const n=s.n,gap=.07,z0=-L/2+.18,span=BL-.36,sw=(span-gap*(n-1))/n,sh=H-.52;
  for(let i=0;i<n;i++){const zc=z0+sw/2+i*(sw+gap);[-1,1].forEach(sx=>{pl(sw,sh,MAT.comp,sx*(W/2+.004),y0+.12+sh/2,zc,sx*Math.PI/2,g);const ge=uvS(new THREE.BoxGeometry(.035,sh,sw),1,sh/.6);ge.translate(0,-sh/2,0);const m=new THREE.Mesh(ge,MAT.alu);m.position.set(sx*(W/2+.022),y0+.12+sh,zc);m.castShadow=true;g.add(m);shut.push(m)})}
  const callTex=txt(s.call,256,64,46,'#ffffff');const cm=new THREE.MeshStandardMaterial({map:callTex,transparent:true});
  [-1,1].forEach((sx,k)=>{bx(.02,.09,L-.3,MAT.white,sx*(W/2+.045),y0+.04,0,{p:g,cs:false});pl(1,.25,cm,sx*(W/2+.006),y0+H-.2,bz,sx*Math.PI/2,g);
    blues.push(bx(.22,.22,.22,bm[1-k],sx*(W/2-.2),y0+H+.11,-L/2+.18,o));bx(.18,.3,.04,MAT.tail,sx*(W/2-.2),y0+.35,-L/2-.02,o)});
  pl(W-.06,H-.1,MAT.rear,0,y0+H/2+.02,-L/2-.006,Math.PI,g);
  [-1,1].forEach(sx=>bx(.04,.04,BL-.3,MAT.rim,sx*(W/2-.08),y0+H+.25,bz,o));
  if(s.ladder){[-.36,.36].forEach(x=>bx(.06,.07,L*.6,MAT.rim,x,y0+H+.2,bz+.3,o));for(let k=0;k<13;k++)bx(.72,.03,.04,MAT.rim,0,y0+H+.2,bz+.3-L*.3+k*L*.6/12,{p:g,cs:false})}
  else{bx(.5,.18,2.6,MAT.dark,.5,y0+H+.09,bz-.3,o);[0,1].forEach(k=>cyl(.07,1.1,MAT.metal,-.45+k*.2,y0+H+.1,bz+1,g,Math.PI/2))}
  return{g,bm,blues,shut};
}
function mkVan(s){
  const g=new THREE.Group(),L=s.len,W=s.wid,y0=.42,H=2.25,o={p:g},bm=blueMats(),blues=[];
  bx(W,H,L-.95,MAT.red,0,y0+H/2,-.475,o);bx(W-.06,.82,.95,MAT.red,0,y0+.41,L/2-.475,o);
  const zf=L/2-.95+.006;
  pl(W-.2,1.0,MAT.glass,0,y0+1.42,zf,0,g);
  [L/2-.62,-L/2+1].forEach(z=>[-1,1].forEach(sx=>wheel(g,sx*(W/2-.2),z,.36,.26)));
  bx(W,.22,.18,MAT.dark,0,y0+.12,L/2+.05,o);
  bx(W-.3,.1,.3,MAT.dark,0,y0+H+.05,zf-.4,o);
  [-1,1].forEach((sx,k)=>{
    bx(.3,.12,.04,MAT.head,sx*(W/2-.3),y0+.58,L/2+.004,o);
    blues.push(bx(.42,.14,.28,bm[k],sx*(W/2-.4),y0+H+.16,zf-.4,o));
    blues.push(bx(.16,.06,.03,bm[k],sx*.4,y0+.4,L/2+.01,o));
    pl(L-2.3,.6,MAT.glass,sx*(W/2+.006),y0+1.6,-.75,sx*Math.PI/2,g);
    pl(.75,.6,MAT.glass,sx*(W/2+.006),y0+1.6,zf-.55,sx*Math.PI/2,g);
    bx(.02,.08,L-.4,MAT.white,sx*(W/2+.03),y0+.55,0,{p:g,cs:false});
    pl(1.2,.23,fwMat,sx*(W/2+.007),y0+.95,-.6,sx*Math.PI/2,g);
    bx(.06,.24,.16,MAT.dark,sx*(W/2+.14),y0+1.45,zf-.15,o);
    bx(.16,.26,.04,MAT.tail,sx*(W/2-.12),y0+.8,-L/2-.02,o);
  });
  pl(W-.1,H-.15,MAT.rear,0,y0+H/2,-L/2-.006,Math.PI,g);
  return{g,bm,blues,shut:[]};
}
const VS=[
  {id:'lf10',name:'LF 10',full:'Löschgruppenfahrzeug 10',call:'1/42-1',bay:0,zc:-4,len:7.4,wid:2.4,cab:2.5,bodyH:2.15,n:3,crew:'1/8 (Gruppe)',water:'1.200 l',pump:'FPN 10-1000',km:48210,load:['4 Pressluftatmer','Vierteilige Steckleiter','Tauchpumpe','Wärmebildkamera','Stromerzeuger']},
  {id:'hlf20',name:'HLF 20',full:'Hilfeleistungslöschgruppenfahrzeug 20',call:'1/46-1',bay:1,zc:-3.6,len:9,wid:2.5,cab:2.7,bodyH:2.35,n:4,crew:'1/8 (Gruppe)',water:'2.000 l',pump:'FPN 10-2000',km:21460,ladder:true,load:['Hydraulischer Rettungssatz (Schere, Spreizer, Zylinder)','4 Pressluftatmer','Stromerzeuger mit Lichtmast','Dreiteilige Schiebleiter','Vierteilige Steckleiter','Wärmebildkamera']},
  {id:'mtf',name:'MTF',full:'Mannschaftstransportfahrzeug',call:'1/19-1',bay:2,zc:-4,van:true,len:6,wid:2.05,crew:'1/8',water:'–',pump:'–',km:63820,load:['Verkehrsabsicherung (Leitkegel, Warnleuchten)','Erste-Hilfe-Rucksack','Handfunkgeräte']},
];
const UPKEEP={lf10:60,hlf20:85,mtf:30},BASE=420;
const dailyCost=()=>BASE+VS.reduce((a,s)=>a+UPKEEP[s.id],0);
const blueL=new THREE.PointLight(lin('#3060ff'),0,16,1.6);scene.add(blueL);
const V=VS.map(s=>{const b=s.van?mkVan(s):mkTruck(s);const x=BAYX[s.bay];b.g.position.set(x,0,s.zc);world.add(b.g);b.g.traverse(o=>{if(o.isMesh){o.castShadow=o.castShadow!==false}});
  const v=Object.assign({s,x,shutT:0,shutO:0,flash:0},b);
  const x0=x-s.wid/2-.05,x1=x+s.wid/2+.05,z0=s.zc-s.len/2-.05,z1=s.zc+s.len/2+.1;col(x0,x1,z0,z1);
  acts.push({dist:p=>{const cx=Math.max(x0,Math.min(p.x,x1)),cz=Math.max(z0,Math.min(p.z,z1));return[Math.hypot(p.x-cx,p.z-cz),cx,cz]},r:1.3,label:()=>s.name+' ansehen',run:()=>vDlg(v)});
  return v});

/* ---------- Umgebung ---------- */
function house(x,z,w,d,h,c,rc){bx(w,h,d,houseMat(c),x,h/2,z,{col:true,uv:[w/10,h/2.8]});const sh=new THREE.Shape(),ow=w/2+.45,rh=w*.42;sh.moveTo(-ow,0);sh.lineTo(ow,0);sh.lineTo(0,rh);sh.lineTo(-ow,0);const ge=new THREE.ExtrudeGeometry(sh,{depth:d+.7,bevelEnabled:false});ge.translate(0,0,-(d+.7)/2);const r=new THREE.Mesh(ge,M(rc,{roughness:.75}));r.position.set(x,h,z);r.castShadow=true;r.receiveShadow=true;world.add(r);
  bx(1.1,2.1,.1,doorH,x,1.05,z+(z>0?-(d/2+.05):d/2+.05),{cs:false});}
const doorH=M('#5a4636');const HC=['#efe8da','#e6d3b3','#dfe4e6','#f1e0c8','#d9cfc2','#ece6dc'],RC=['#7a3b2a','#3b3e43','#8a4630','#4a4c52'];
let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
const houses=[];
for(let x=-92;x<=96;x+=20){const w=8+rnd()*3,d=9+rnd()*3;houses.push([x+rnd()*3,39+d/2-4.5,w,d]);house(x,39+d/2-4.5,w,d,rnd()<.7?5.8:3.2,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}
for(let x=-88;x<=92;x+=22){if(x>-46&&x<32)continue;const w=8+rnd()*3,d=9+rnd()*2;house(x,-2,w,d,5.8,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}
for(let x=-60;x<=60;x+=24){const w=9+rnd()*2;house(x,-42,w,10,5.8,HC[(rnd()*6)|0],RC[(rnd()*4)|0])}
// Bäume
const tr=[];const avoid=(x,z)=>(z>16&&z<32)||(x>-44&&x<24&&z>-22&&z<22)||(z>32&&z<48&&Math.abs(((x+92)%20+20)%20-10)>3.5&&false);
for(let x=-120;x<=120;x+=7){[-24,-30,33,50,-55].forEach(z=>{const xx=x+rnd()*4,zz=z+rnd()*4;if(!avoid(xx,zz)&&!(z===33&&Math.abs(((xx+92)%20+20)%20-10)<6)&&!(z===-30&&Math.abs(xx%24)<7)&&rnd()<.75)tr.push([xx,zz,.8+rnd()*.6])})}
for(let i=0;i<70;i++){const a=rnd()*Math.PI*2,r=130+rnd()*110;tr.push([Math.cos(a)*r,Math.sin(a)*r,1+rnd()*.8])}
const trunkI=new THREE.InstancedMesh(cylG,M('#5b4331'),tr.length),crownI=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,1),M('#3f6a2b',{roughness:.95}),tr.length);
const dm=new THREE.Object3D();tr.forEach(([x,z,s],i)=>{dm.position.set(x,1.4*s,z);dm.scale.set(.18*s,2.8*s,.18*s);dm.rotation.set(0,0,0);dm.updateMatrix();trunkI.setMatrixAt(i,dm.matrix);dm.position.set(x,4.2*s,z);dm.scale.set(2.3*s,2.7*s,2.3*s);dm.rotation.y=rnd()*3;dm.updateMatrix();crownI.setMatrixAt(i,dm.matrix);if(Math.abs(z)<60&&Math.abs(x)<80)col(x-.25,x+.25,z-.25,z+.25)});
[trunkI,crownI].forEach(m=>{m.castShadow=true;m.receiveShadow=true;world.add(m)});
// Straßenlaternen
for(let x=-110;x<=110;x+=22){[[18.9,1],[29.6,-1]].forEach(([z,s])=>{const xx=x+(s<0?11:0);cyl(.07,6,MAT.char,xx,3,z);bx(.08,.08,1.2,MAT.char,xx,6,z+s*.55);bx(.3,.12,.5,MAT.slamp,xx,5.92,z+s*1.1,{cs:false});col(xx-.1,xx+.1,z-.1,z+.1)})}
// Parkplatz-Autos
[[-38.1,10.5,'#3d4c63'],[-35.3,10.2,'#a7aaad'],[-29.7,10.6,'#6b1f24']].forEach(([x,z,c])=>{const g=new THREE.Group();g.position.set(x,0,z);world.add(g);bx(1.8,.7,4.3,M(c,{roughness:.3,metalness:.4}),0,.62,0,{p:g});bx(1.6,.55,2.2,MAT.glass,0,1.24,-.2,{p:g});[[1,1.35],[1,-1.35],[-1,1.35],[-1,-1.35]].forEach(([a,b])=>wheel(g,a*.82,b,.32,.22));col(x-.95,x+.95,z-2.2,z+2.2)});
// Fahnenmasten
const flags=[];[[-20.5,T.flagD],[-18.8,txt('FEUERWEHR',192,128,46,'#fff','#b3121c')]].forEach(([x,t])=>{cyl(.05,8,MAT.metal,x,4,17);const f=pl(1.5,1,new THREE.MeshStandardMaterial({map:t,side:THREE.DoubleSide,roughness:.8}),x+.75,7.3,17);const g=new THREE.Group();g.position.set(x,7.3,17);world.add(g);world.remove(f);f.position.set(.75,0,0);g.add(f);flags.push(g);col(x-.1,x+.1,16.9,17.1)});

/* ---------- Alarmmonitor ---------- */
function drawAM(m){const g=ag;g.fillStyle='#0d1014';g.fillRect(0,0,1024,576);g.fillStyle='#b3121c';g.fillRect(0,0,1024,88);g.fillStyle='#fff';g.font='600 46px '+FC;g.textBaseline='alphabetic';g.textAlign='left';g.fillText('Alarmmonitor · Feuerwache '+G.name,28,60);g.textAlign='right';g.fillText(clock(m),996,60);g.textAlign='left';
  g.fillStyle='#8a939e';g.font='28px '+FB;g.fillText('Einsatzlage · Tag '+day(m),28,142);g.fillStyle='#fff';g.font='600 56px '+FC;g.fillText('Kein laufender Einsatz',28,204);
  g.fillStyle='#8a939e';g.font='28px '+FB;g.fillText('Fahrzeugstatus',28,278);
  V.forEach((v,i)=>{const y=300+i*76;g.fillStyle='#1b2027';g.fillRect(28,y,968,62);g.fillStyle='#2e9e4f';g.fillRect(28,y,62,62);g.fillStyle='#fff';g.font='700 42px '+FC;g.textAlign='center';g.fillText('2',59,y+46);g.textAlign='left';g.font='600 32px '+FB;g.fillText(v.s.name+'  ·  Florian '+G.name+' '+v.s.call,110,y+42);g.fillStyle='#9fd8b0';g.textAlign='right';g.font='28px '+FB;g.fillText('Einsatzbereit auf Wache',980,y+41);g.textAlign='left'});
  amTex.needsUpdate=true}
function showAM(){drawAM(G.min);const d=document.createElement('div');am.style.cssText='width:100%;height:auto;border-radius:6px;display:block';d.append(am);d.insertAdjacentHTML('beforeend','<p class="note" style="margin-top:10px">Statusmeldungen: Status 2 bedeutet einsatzbereit auf der Wache.</p>');dlg('Alarmmonitor',d)}

/* ---------- UI-Steuerung ---------- */
let state='boot',cur=null,setBack='menu',helpBack='menu',suppress=false,hudT=-1;
function show(id){$$('.scr').forEach(e=>e.hidden=e.id!==id);cur=id}
function hideAll(){$$('.scr').forEach(e=>e.hidden=true);cur=null}
function unlock(){if(document.pointerLockElement){suppress=true;document.exitPointerLock()}}
function toPanel(id){unlock();state='panel';show(id);vis()}
function resume(){hideAll();state='play';vis()}
function vis(){const inGame=state==='play'||state==='panel';$('#hud').hidden=!inGame;$('#touch').hidden=!(coarse&&state==='play');$('#lockHint').hidden=coarse||state!=='play'||!!document.pointerLockElement}
let tt;function toast(s){const t=$('#toast');t.textContent=s;t.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>t.classList.remove('on'),2600)}
const row=(a,b)=>`<div class="row"><span>${a}</span><span>${b}</span></div>`;
function dlg(title,body,btns){$('#dT').textContent=title;const b=$('#dB');b.innerHTML='';if(typeof body==='string')b.innerHTML=body;else b.append(body);const f=$('#dF');f.innerHTML='';(btns||[{t:'Schließen',p:true}]).forEach(x=>{const e=document.createElement('button');e.className='b'+(x.p?' p':'');e.textContent=x.t;e.onclick=()=>{if(x.fn)x.fn();if(cur==='dlg')resume()};f.append(e)});toPanel('dlg')}
function vDlg(v){const s=v.s;dlg(s.name+' · '+s.full,`<div class="st"><i>2</i>Einsatzbereit auf Wache</div>${row('Funkrufname','Florian '+esc(G.name)+' '+s.call)}${row('Besatzung',s.crew)}${row('Löschwasser',s.water)}${row('Feuerlöschpumpe',s.pump)}${row('Kilometerstand',s.km.toLocaleString('de-DE')+' km')}${row('Kraftstoff','100 %')}${row('Stellplatz','Fahrzeughalle, Stellplatz '+(s.bay+1))}${row('Unterhalt',fmtE(UPKEEP[s.id])+' pro Tag')}<h3>Beladung (Auszug)</h3><ul>${s.load.map(x=>'<li>'+x+'</li>').join('')}</ul>`,
  [...(v.shut.length?[{t:v.shutT?'Geräteräume schließen':'Geräteräume öffnen',fn:()=>{v.shutT=v.shutT?0:1}}]:[]),{t:v.flash>0?'Blaulicht aus':'Blaulicht testen',fn:()=>{v.flash=v.flash>0?0:12}},{t:'Schließen',p:true}])}

// Hauptmenü
function refreshMenu(){const s=store.get(SAVE);const b=$('#mCont');b.disabled=!s;$('#mContInfo').textContent=s?('Wache '+s.name+' · Tag '+day(s.min)+', '+clock(s.min)):'Kein Spielstand'}
function toMenu(){unlock();state='menu';show('menu');refreshMenu();vis();menuMin=16.8*60}
$('#mNew').onclick=()=>{$('#nWarn').textContent=store.get(SAVE)?'Der vorhandene Spielstand wird beim Dienstantritt überschrieben.':'';show('newg')};
$('#mCont').onclick=()=>{const s=store.get(SAVE);if(s){applySnap(s);resume();toast('Willkommen zurück auf der Feuerwache '+G.name)}};
$('#mSet').onclick=()=>{setBack='menu';openSet()};
$('#mHelp').onclick=()=>{helpBack='menu';show('help')};
$('#mAbout').onclick=()=>show('about');
$('#nBack').onclick=()=>show('menu');$('#aBack').onclick=()=>show('menu');
$('#hBack').onclick=()=>{if(helpBack==='menu')show('menu');else show('pause')};
let diff=1;$('#nDiff').onclick=e=>{const b=e.target.closest('button');if(!b)return;diff=+b.dataset.v;$$('#nDiff button').forEach(x=>x.classList.toggle('on',x===b))};
$('#nGo').onclick=()=>{const n=$('#nName').value.trim().replace(/\s+/g,' ')||'Lindenbach';G=fresh(n,$('#nCmdr').value.trim(),diff);
  doors.forEach(d=>{d.open=d.target=0});V.forEach(v=>{v.shutT=v.shutO=0;v.flash=0});Object.assign(P,{x:2,z:4.8,yaw:0,pitch:-.05});
  TXT.forEach(t=>t.userData.f());save(true);resume();toast('Dienstbeginn 07:00 Uhr · Feuerwache '+G.name)};
const PH=[['Phase 1','Grundspiel, Spielmenü und erste Feuerwache','umgesetzt'],['Phase 2','Begehbare Wache mit eigener Werkstatt, Schlauchpflege, Atemschutzwerkstatt und Lager','als Nächstes'],['Phase 3','Fahrzeuge, Stellplätze und Garagentore mit Alarmautomatik','geplant'],['Phase 4','Feuerwehrpersonal und KI-Bewegungen','geplant'],['Phase 5','Alarmierungssystem und zufällige Einsätze','geplant'],['Phase 6','Leitstelle, Funk und Einsatzabläufe','geplant'],['Phase 7','Fahrzeugsteuerung und Einsatzmechaniken','geplant'],['Phase 8','Wirtschaft, Personalverwaltung und Fuhrpark','geplant'],['Phase 9','Weitere Wachen, Städte und Einsatzarten','geplant'],['Phase 10','Optimierung, Fehlerbehebung und Qualitätskontrolle','geplant']];
$('#phases').innerHTML=PH.map(([a,b,c])=>row(a+' · '+b,c)).join('');

// Einstellungen
function openSet(){syncSet();show('set')}
function syncSet(){$$('#sQ button').forEach(b=>b.classList.toggle('on',b.dataset.v===S.q));$$('#sSh button').forEach(b=>b.classList.toggle('on',+b.dataset.v===+S.sh));$$('#sTs button').forEach(b=>b.classList.toggle('on',+b.dataset.v===+S.ts));$('#sFov').value=S.fov;$('#sFovV').textContent=S.fov+'°';$('#sSens').value=S.sens;$('#sSensV').textContent=(+S.sens).toFixed(1)}
function setChanged(){store.set(SETK,S);applyQ();syncSet()}
$('#sQ').onclick=e=>{const b=e.target.closest('button');if(b){S.q=b.dataset.v;setChanged()}};
$('#sSh').onclick=e=>{const b=e.target.closest('button');if(b){S.sh=+b.dataset.v;setChanged()}};
$('#sTs').onclick=e=>{const b=e.target.closest('button');if(b){S.ts=+b.dataset.v;setChanged()}};
$('#sFov').oninput=e=>{S.fov=+e.target.value;setChanged()};
$('#sSens').oninput=e=>{S.sens=+e.target.value;setChanged()};
$('#sReset').onclick=()=>{Object.assign(S,DEF);setChanged()};
$('#sBack').onclick=()=>{if(setBack==='menu')show('menu');else show('pause')};

// Pause
function openPause(){toPanel('pause');$('#pInfo').textContent='Feuerwache '+G.name+' · Tag '+day()+', '+clock()+' Uhr'}
$('#pRes').onclick=resume;$('#pBook').onclick=()=>openBook('ov');
$('#pSave').onclick=()=>save(true);
$('#pSet').onclick=()=>{setBack='pause';openSet()};
$('#pHelp').onclick=()=>{helpBack='pause';show('help')};
$('#pMenu').onclick=()=>{save(false);toMenu()};

// Wachenbuch
let bookTab='ov';
const ROOMS=[['Fahrzeughalle','Drei Stellplätze, Werkbank, Schlauchregal, Lagerregal und Einsatzkleidung',2,4.8,0],['Aufenthaltsraum','Küchenzeile mit Kaffeemaschine und Besprechungstisch',-8,5,.5],['Büro','Alarmmonitor und Schreibtisch mit Wachenbuch',-9,-5,-.5],['Umkleide','Spinde und Sitzbank',-18,-5.2,.7],['Sanitärbereich','Waschbecken und Toiletten',-17.5,-2.5,2.4],['Flur','Haupteingang und Aushang',-14,4.5,0],['Vorplatz','Ausfahrt vor den Toren',6,15,0]];
function openBook(t){bookTab=t||bookTab;toPanel('book');renderBook()}
function renderBook(){
  $('#bTabs').innerHTML=[['ov','Übersicht'],['veh','Fahrzeuge'],['fin','Haushalt'],['room','Räume']].map(([k,l])=>`<button data-t="${k}" class="${k===bookTab?'on':''}">${l}</button>`).join('');
  let h='';
  if(bookTab==='ov'){h=row('Wache','Feuerwache '+esc(G.name))+(G.cmdr?row('Wachleitung',esc(G.cmdr)):'')+row('Dienstzeit','Tag '+day()+', '+clock()+' Uhr')+row('Haushalt',fmtE(G.budget))+row('Laufende Kosten',fmtE(dailyCost())+' pro Tag')+row('Fahrzeuge',V.length+' von '+V.length+' einsatzbereit')+row('Tore geöffnet',doors.filter(d=>d.target).length+' von 3')+row('Bekleidung',G.gear?'Einsatzkleidung':'Dienstkleidung')+row('Einsätze bisher',G.stats.eins)+row('Kaffee gekocht',G.stats.kaffee+' Kannen')}
  else if(bookTab==='veh'){h=V.map((v,i)=>`<div class="vc"><h3>${v.s.name} · Florian ${esc(G.name)} ${v.s.call}</h3><div class="st"><i>2</i>Einsatzbereit auf Wache</div><div class="note">${v.s.full} · Besatzung ${v.s.crew} · Wasser ${v.s.water} · ${v.s.km.toLocaleString('de-DE')} km</div><div class="btns"><button class="b" data-go="${i}">Zum Fahrzeug gehen</button>${v.shut.length?`<button class="b" data-sh="${i}">${v.shutT?'Geräteräume schließen':'Geräteräume öffnen'}</button>`:''}</div></div>`).join('')}
  else if(bookTab==='fin'){h=`<div class="note">Kontostand</div><div class="big ${G.budget<0?'neg':''}">${fmtE(G.budget)}</div><h3>Laufende Kosten pro Tag</h3>${row('Gebäude, Energie, Versicherung',fmtE(BASE))}${V.map(v=>row('Unterhalt '+v.s.name,fmtE(UPKEEP[v.s.id]))).join('')}${row('<b>Summe</b>','<b>'+fmtE(dailyCost())+'</b>')}<p class="note">Die Kosten werden jeweils um Mitternacht gebucht.</p><h3>Buchungen</h3>${G.log.slice().reverse().slice(0,30).map(l=>row('Tag '+l.d+' · '+esc(l.t),`<span class="${l.a<0?'neg':'pos'}">${(l.a>0?'+':'')+fmtE(l.a)}</span>`)).join('')}`}
  else{h=ROOMS.map((r,i)=>`<div class="vc"><h3>${r[0]}</h3><div class="note">${r[1]}</div><div class="btns"><button class="b" data-room="${i}">Hingehen</button></div></div>`).join('')+'<p class="note">Werkstatt, Schlauchpflege, Atemschutzwerkstatt und Lager stehen in Phase 1 als Arbeitsbereiche in der Fahrzeughalle und bekommen in Phase 2 eigene Räume.</p>'}
  $('#bBody').innerHTML=h}
$('#book').onclick=e=>{const b=e.target.closest('button');if(!b)return;
  if(b.dataset.t){bookTab=b.dataset.t;renderBook()}
  else if(b.dataset.go){const v=V[+b.dataset.go];Object.assign(P,{x:v.x+v.s.wid/2+1.2,z:v.s.zc+1,yaw:Math.PI/2,pitch:-.05});resume()}
  else if(b.dataset.sh){const v=V[+b.dataset.sh];v.shutT=v.shutT?0:1;renderBook()}
  else if(b.dataset.room){const r=ROOMS[+b.dataset.room];Object.assign(P,{x:r[2],z:r[3],yaw:r[4],pitch:-.05});resume()}};
$('#bClose').onclick=resume;

/* ---------- Speichern ---------- */
function snap(){return{v:1,name:G.name,cmdr:G.cmdr,diff:G.diff,min:G.min,budget:G.budget,log:G.log.slice(-80),gear:G.gear,stats:G.stats,lastDay:G.lastDay,p:[P.x,P.z,P.yaw,P.pitch],doors:doors.map(d=>d.target),shut:V.map(v=>v.shutT),at:Date.now()}}
function save(loud){const ok=store.set(SAVE,snap());if(loud)toast(ok?'Spielstand gespeichert':'Speichern nicht möglich: Der Browser erlaubt hier keinen Speicher');return ok}
function applySnap(s){G=Object.assign(fresh(s.name||'Lindenbach',s.cmdr||'',s.diff??1),{min:s.min,budget:s.budget,log:s.log||[],gear:!!s.gear,stats:Object.assign({kaffee:0,eins:0},s.stats),lastDay:s.lastDay||day(s.min)});
  if(s.p)Object.assign(P,{x:s.p[0],z:s.p[1],yaw:s.p[2],pitch:s.p[3]});(s.doors||[]).forEach((t,i)=>{if(doors[i])doors[i].open=doors[i].target=t});(s.shut||[]).forEach((t,i)=>{if(V[i])V[i].shutT=V[i].shutO=t});TXT.forEach(t=>t.userData.f())}
addEventListener('pagehide',()=>{if(state==='play'||state==='panel')save(false)});

/* ---------- Eingabe ---------- */
const K={};let drag=false,runT=false;
function look(dx,dy){P.yaw-=dx*.0022*S.sens;P.pitch=Math.max(-1.45,Math.min(1.45,P.pitch-dy*.0022*S.sens))}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;K[e.code]=true;
  if(state==='play'){if(e.code==='KeyE')act();else if(e.code==='Tab'||e.code==='KeyB'){e.preventDefault();openBook()}else if(e.code==='Escape'&&!document.pointerLockElement)openPause()}
  else if(e.code==='Escape'||(e.code==='Tab'&&cur==='book')){e.preventDefault();back()}});
addEventListener('keyup',e=>{K[e.code]=false});addEventListener('blur',()=>{for(const k in K)K[k]=false;drag=false});
function back(){if(cur==='dlg'||cur==='book'||cur==='pause')resume();else if(cur==='set')$('#sBack').click();else if(cur==='help')$('#hBack').click();else if(cur==='newg'||cur==='about')show('menu')}
cv.addEventListener('mousedown',e=>{if(state!=='play'||coarse||e.button!==0)return;drag=true;if(!document.pointerLockElement){try{const r=cv.requestPointerLock();if(r&&r.catch)r.catch(()=>{})}catch(err){}}});
addEventListener('mouseup',()=>{drag=false});
document.addEventListener('mousemove',e=>{if(state==='play'&&!coarse&&(document.pointerLockElement===cv||drag))look(e.movementX,e.movementY)});
document.addEventListener('pointerlockchange',()=>{if(!document.pointerLockElement){if(suppress){suppress=false}else if(state==='play')openPause()}vis()});
const lt={id:null,x:0,y:0};
cv.addEventListener('pointerdown',e=>{if(e.pointerType!=='touch'||state!=='play')return;lt.id=e.pointerId;lt.x=e.clientX;lt.y=e.clientY;try{cv.setPointerCapture(e.pointerId)}catch(err){}});
cv.addEventListener('pointermove',e=>{if(e.pointerId!==lt.id)return;look((e.clientX-lt.x)*1.5,(e.clientY-lt.y)*1.5);lt.x=e.clientX;lt.y=e.clientY});
['pointerup','pointercancel'].forEach(t=>cv.addEventListener(t,e=>{if(e.pointerId===lt.id)lt.id=null}));
const joy={x:0,y:0,id:null,cx:0,cy:0},ring=$('#ring'),knob=$('#knob');
function jm(e){let dx=e.clientX-joy.cx,dy=e.clientY-joy.cy;const l=Math.hypot(dx,dy),m=48;if(l>m){dx*=m/l;dy*=m/l}joy.x=dx/m;joy.y=-dy/m;knob.style.transform=`translate(${dx}px,${dy}px)`}
$('#joy').addEventListener('pointerdown',e=>{joy.id=e.pointerId;joy.cx=e.clientX;joy.cy=e.clientY;ring.style.left=(e.clientX-60)+'px';ring.style.top=(e.clientY-60)+'px';ring.style.bottom='auto';try{e.currentTarget.setPointerCapture(e.pointerId)}catch(err){}jm(e)});
$('#joy').addEventListener('pointermove',e=>{if(e.pointerId===joy.id)jm(e)});
['pointerup','pointercancel'].forEach(t=>$('#joy').addEventListener(t,e=>{if(e.pointerId!==joy.id)return;joy.id=null;joy.x=joy.y=0;knob.style.transform='';ring.style.left='';ring.style.top='';ring.style.bottom=''}));
$('#tAct').onclick=()=>act();$('#tMenu').onclick=openPause;$('#tBook').onclick=()=>openBook();
$('#tRun').onclick=e=>{runT=!runT;e.currentTarget.classList.toggle('on',runT)};

/* ---------- Spieler ---------- */
function collide(){const r=.32;for(let k=0;k<2;k++)for(const c of cols){if(c.on&&!c.on())continue;const cx=Math.max(c.x0,Math.min(P.x,c.x1)),cz=Math.max(c.z0,Math.min(P.z,c.z1)),dx=P.x-cx,dz=P.z-cz,d2=dx*dx+dz*dz;if(d2>=r*r)continue;if(d2<1e-9){const a=[P.x-c.x0,c.x1-P.x,P.z-c.z0,c.z1-P.z],m=Math.min(...a),i=a.indexOf(m);if(i===0)P.x=c.x0-r;else if(i===1)P.x=c.x1+r;else if(i===2)P.z=c.z0-r;else P.z=c.z1+r}else{const d=Math.sqrt(d2);P.x=cx+dx/d*r;P.z=cz+dz/d*r}}P.x=Math.max(-140,Math.min(140,P.x));P.z=Math.max(-90,Math.min(90,P.z))}
function updP(dt){let mx=(K.KeyD||K.ArrowRight?1:0)-(K.KeyA||K.ArrowLeft?1:0)+joy.x,mz=(K.KeyW||K.ArrowUp?1:0)-(K.KeyS||K.ArrowDown?1:0)+joy.y;const l=Math.hypot(mx,mz);if(l>1){mx/=l;mz/=l}
  const run=K.ShiftLeft||K.ShiftRight||runT,sp=run?5.6:2.9,fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
  P.x+=(fx*mz+rx*mx)*sp*dt;P.z+=(fz*mz+rz*mx)*sp*dt;collide();const mv=Math.min(1,l);P.bob+=dt*sp*2.4*mv;
  cam.position.set(P.x,1.68+Math.sin(P.bob)*.03*mv,P.z);cam.rotation.set(P.pitch,P.yaw,0)}
let curAct=null;
function findAct(){const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);let best=null,bd=1e9;for(const a of acts){let d,tx,tz;if(a.dist){[d,tx,tz]=a.dist(P)}else{tx=a.x;tz=a.z;d=Math.hypot(P.x-tx,P.z-tz)}if(d>a.r)continue;const vx=tx-P.x,vz=tz-P.z,vl=Math.hypot(vx,vz)||1,dot=(vx*fx+vz*fz)/vl;if(d>.9&&dot<.35)continue;const sc=d-dot;if(sc<bd){bd=sc;best=a}}return best}
function act(){if(state!=='play')return;const a=findAct();if(a)a.run()}

/* ---------- Welt-Update ---------- */
const skyN=lin('#0a1020'),skyD=lin('#8fbbe0'),skyK=lin('#e39068'),sunW=lin('#fff1dc'),sunK=lin('#ffad72'),moonC=lin('#a6b8ff'),hemD=lin('#cfe0ff'),hemN=lin('#3a4a78'),tc=new THREE.Color(),sp=new THREE.Vector3(),foc=new THREE.Vector3();
function env(min,t){
  const f=(((min%1440)+1440)%1440)/1440,a=(f-.25)*Math.PI*2,e=Math.sin(a);
  const dayF=ss(-.1,.22,e),dusk=Math.max(0,1-Math.abs(e-.03)/.2);
  tc.copy(skyN).lerp(skyD,dayF).lerp(skyK,dusk*.55);scene.background.copy(tc);scene.fog.color.copy(tc);MAT.winI.color.copy(tc);
  sp.set(Math.cos(a)*90,Math.sin(a)*90,45);
  foc.set(Math.round(cam.position.x),0,Math.round(cam.position.z));
  if(e>-.02){sun.position.copy(foc).add(sp);sun.intensity=2.5*ss(-.02,.16,e);sun.color.copy(sunW).lerp(sunK,dusk)}
  else{sun.position.copy(foc).sub(sp);sun.position.y=Math.abs(sun.position.y-foc.y)+foc.y;sun.intensity=.32*ss(.02,.2,-e);sun.color.copy(moonC)}
  sun.target.position.copy(foc);
  hemi.intensity=.16+.5*dayF;hemi.color.copy(hemN).lerp(hemD,dayF);
  const nf=1-dayF;MAT.winO.emissiveIntensity=nf*1.25;MAT.slamp.emissiveIntensity=nf*3.2;houseMats.forEach(m=>m.emissiveIntensity=nf*1.1);spots.forEach(s=>s.intensity=nf*1.9);
  R.toneMappingExposure=1.05+nf*.25;
  doors.forEach(d=>{const dir=Math.sign(d.target-d.open);d.open=Math.max(0,Math.min(1,d.open+dir*t.dt/5.5));d.m.scale.y=1-d.open*.95;d.led.material.emissive.setHex(d.open>.02&&d.open<.98?0xffa000:d.target?0xff3030:0x22ff66)});
  let fl=null;V.forEach(v=>{v.shutO+=Math.sign(v.shutT-v.shutO)*Math.min(Math.abs(v.shutT-v.shutO),t.dt/1.6);v.shut.forEach(m=>m.scale.y=1-v.shutO*.9);
    if(v.flash>0){v.flash-=t.dt;const ph=(t.now*7)|0;v.bm[0].emissiveIntensity=ph%4<2&&ph%2===0?6:.05;v.bm[1].emissiveIntensity=ph%4>=2&&ph%2===0?6:.05;fl=v}else{v.bm[0].emissiveIntensity=v.bm[1].emissiveIntensity=.05}});
  if(fl){blueL.position.set(fl.x,3.6,fl.s.zc+fl.s.len/2);blueL.intensity=((t.now*7)|0)%2===0?2.2:0}else blueL.intensity=0;
  flags.forEach((g,i)=>g.rotation.y=Math.sin(t.now*1.7+i)*.18+.3);
}

/* ---------- Hauptschleife ---------- */
let last=performance.now(),menuMin=16.8*60,lastM=-1,autoT=0;
function loop(now){requestAnimationFrame(loop);const dt=Math.min(.05,(now-last)/1000);last=now;const t={dt,now:now/1000};let m;
  if(state==='play'){updP(dt);G.min+=dt*TS[S.ts];checkDay();autoT+=dt;if(autoT>120){autoT=0;if(save(false))toast('Automatisch gespeichert')}m=G.min}
  else if(state==='panel'){m=G.min}
  else{menuMin+=dt*.6;m=menuMin;const a=now/1000*.045;cam.position.set(4+Math.cos(a)*40,10+Math.sin(a*.7)*2,4+Math.sin(a)*26+6);cam.lookAt(3,2.4,-2)}
  env(m,t);
  if(state==='play'||state==='panel'){const mm=Math.floor(G.min);if(mm!==lastM){lastM=mm;drawAM(G.min);hudUpd()}if(state==='play'){curAct=findAct();const h=curAct?(coarse?'':'<kbd>E</kbd>')+esc(curAct.label()):'';if(h!==hint.innerHTML)hint.innerHTML=h;tAct.classList.toggle('dim',!curAct)}else if(hint.innerHTML)hint.innerHTML=''}
  R.render(scene,cam)}
const hint=$('#hint'),tAct=$('#tAct');
function hudUpd(){$('#hName').textContent='Feuerwache '+G.name;$('#hTime').textContent='Tag '+day()+' · '+clock()+' Uhr';$('#hMoney').textContent=fmtE(G.budget);$('#hGear').textContent=G.gear?'In Einsatzkleidung':'In Dienstkleidung'}
function checkDay(){const d=day();while(G.lastDay<d){G.lastDay++;const c=dailyCost();G.budget-=c;G.log.push({d:G.lastDay,t:'Laufende Kosten Wache und Fuhrpark',a:-c});toast('Neuer Diensttag · Laufende Kosten '+fmtE(c)+' gebucht');hudUpd()}}

/* ---------- Start ---------- */
applyQ();drawAM(G.min);
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{TXT.forEach(t=>t.userData.f());drawAM(G.min)});
$('#boot').hidden=true;toMenu();
requestAnimationFrame(loop);
window.__fw={P,G:()=>G,V,doors,act,state:()=>state};
}
