// Feuerwehr-Simulator – Grafik
// Physikalischer Himmel mit Wolken und Sternen, Oberflächenstruktur (Normalmaps aus den
// Texturen), Umgebungsspiegelung aus der echten Szene und Nachbearbeitung (Leuchteffekte).
'use strict';
(function(){
const FW=window.FW,{R,scene,cam,MAT,S}=FW;
const GL2=R.capabilities.isWebGL2;

/* ---------- Himmel ---------- */
const sky=new THREE.Sky();sky.scale.setScalar(560);sky.material.depthWrite=false;sky.renderOrder=-10;sky.frustumCulled=false;scene.add(sky);
// Helligkeitsfaktor für den Himmel: nachts dunkel statt grau (das Himmelsmodell hebt dunkle Werte stark an)
sky.material.uniforms.skyK={value:1};
sky.material.fragmentShader='uniform float skyK;\n'+sky.material.fragmentShader.replace('gl_FragColor = vec4( retColor, 1.0 );','gl_FragColor = vec4( retColor*skyK, 1.0 );');
const su=sky.material.uniforms;su.turbidity.value=4.5;su.rayleigh.value=1.0;su.mieCoefficient.value=.0045;su.mieDirectionalG.value=.82;
// Sterne
const sp=[];for(let i=0;i<1500;i++){const y=Math.random()*.95+.05,a=Math.random()*Math.PI*2,s=Math.sqrt(1-y*y),r=250;sp.push(Math.cos(a)*s*r,y*r,Math.sin(a)*s*r)}
const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.Float32BufferAttribute(sp,3));
const starM=new THREE.PointsMaterial({color:0xffffff,size:1.7,sizeAttenuation:false,transparent:true,opacity:0,fog:false,depthWrite:false});
const stars=new THREE.Points(sg,starM);stars.renderOrder=-9;stars.frustumCulled=false;scene.add(stars);
// Wolkenschicht: prozedurales Rauschen im Shader, zum Rand hin ausgeblendet
const cloudM=new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:false,
  uniforms:{t:{value:0},off:{value:new THREE.Vector2()},col:{value:new THREE.Color(1,1,1)},op:{value:.8},cov:{value:.52}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec2 vUv;uniform float t,op,cov;uniform vec2 off;uniform vec3 col;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return v;}
void main(){vec2 p=(vUv+off)*7.+vec2(t*.012,t*.005);float c=smoothstep(cov,cov+.28,fbm(p));float r=length(vUv-.5)*2.;float fade=1.-smoothstep(.35,1.,r);
float shade=.82+.18*smoothstep(cov,cov+.5,fbm(p+vec2(.08,.05)));gl_FragColor=vec4(col*shade,c*fade*op);}`});
const clouds=new THREE.Mesh(new THREE.PlaneGeometry(1300,1300),cloudM);clouds.rotation.x=Math.PI/2;clouds.position.y=170;clouds.renderOrder=-8;clouds.frustumCulled=false;scene.add(clouds);
const cDay=new THREE.Color(1,1,1),cDusk=new THREE.Color(1,.72,.55),cNight=new THREE.Color(.09,.1,.13);
// Wird von der Tageszeit-Steuerung aufgerufen: Sonnenrichtung, Tagesanteil, Dämmerung
function setSky(sunPos,dayF,dusk,now){
  su.sunPosition.value.copy(sunPos);
  sky.position.copy(cam.position);stars.position.copy(cam.position);
  starM.opacity=Math.max(0,1-dayF*2.2)*.9;
  su.skyK.value=.025+.975*Math.pow(dayF,1.6)+dusk*.12;
  // Leuchteffekt: tagsüber nur sehr helle Quellen (Blaulicht, Reflexe), nachts auch Fenster und Laternen
  if(bloom)bloom.threshold=1.05+1.6*dayF;
  clouds.visible=S.q!=='niedrig';
  clouds.position.x=cam.position.x;clouds.position.z=cam.position.z;cloudM.uniforms.off.value.set(cam.position.x/1300,-cam.position.z/1300);
  cloudM.uniforms.t.value=now;cloudM.uniforms.col.value.copy(cNight).lerp(cDay,dayF).lerp(cDusk,dusk*.6);
}

/* ---------- Oberflächenstruktur ---------- */
// Normalmap aus der Helligkeit einer Canvas-Textur (dunkle Fugen liegen tiefer)
function nmap(tex,str=2,inv=false){
  const c=tex&&tex.userData&&tex.userData.canvas;if(!c)return null;
  const w=c.width,h=c.height,src=c.getContext('2d').getImageData(0,0,w,h).data;
  const o=document.createElement('canvas');o.width=w;o.height=h;const g=o.getContext('2d'),img=g.createImageData(w,h),d=img.data;
  const L=(x,y)=>{x=(x+w)%w;y=(y+h)%h;const i=(y*w+x)*4,v=(src[i]*.3+src[i+1]*.59+src[i+2]*.11)/255;return inv?1-v:v};
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const dx=(L(x+1,y)-L(x-1,y))*str,dy=(L(x,y+1)-L(x,y-1))*str,l=Math.hypot(dx,dy,1),i=(y*w+x)*4;
    d[i]=(-dx/l*.5+.5)*255;d[i+1]=(dy/l*.5+.5)*255;d[i+2]=(1/l*.5+.5)*255;d[i+3]=255}
  g.putImageData(img,0,0);const t=new THREE.CanvasTexture(o);t.wrapS=tex.wrapS;t.wrapT=tex.wrapT;t.anisotropy=tex.anisotropy;return t}
function applyNormals(){
  [[MAT.brick,5,true],[MAT.tile,4],[MAT.wtile,4],[MAT.pave,4],[MAT.asph,2],[MAT.conc,1.6],[MAT.hallF,1.2],[MAT.grass,1.4],[MAT.woodT,1.2],[MAT.render,1.5],[MAT.plas,.8]].forEach(([m,s,inv])=>{
    const t=nmap(m.map,s,inv);if(!t)return;m.normalMap=t;m.normalScale.set(.85,.85);m.needsUpdate=true});
  const hf=nmap(FW.T.fac,3);if(hf)FW.houseMats.forEach(m=>{m.normalMap=hf;m.normalScale.set(.9,.9);m.needsUpdate=true});
}

/* ---------- Umgebungsspiegelung aus der Szene ---------- */
// Einmalige Würfelaufnahme vom Vorplatz: Lack, Glas und Metall spiegeln Himmel, Wache und Umgebung.
function captureEnv(pos){
  const rt=new THREE.WebGLCubeRenderTarget(256,{format:THREE.RGBAFormat,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,encoding:THREE.sRGBEncoding});
  const cc=new THREE.CubeCamera(.5,450,rt);cc.position.copy(pos);scene.add(cc);
  const envOld=scene.environment;scene.environment=FW.envMap;
  sky.position.copy(pos);stars.position.copy(pos);
  cc.update(R,scene);scene.remove(cc);
  const pm=new THREE.PMREMGenerator(R);const env=pm.fromCubemap(rt.texture).texture;pm.dispose();rt.dispose();
  scene.environment=env;return env||envOld;
}

/* ---------- Nachbearbeitung ---------- */
// HDR-Kette: Szene linear in ein Gleitkomma-Ziel (mit Kantenglättung), Leuchten nur über Helligkeit 1
// (Lampen, Blaulicht, Sonnenreflexe), danach Tonwertabbildung (ACES), sRGB und leichte Vignette.
const FinalShader={uniforms:{tDiffuse:{value:null},vig:{value:.28},exposure:{value:1}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`uniform sampler2D tDiffuse;uniform float vig,exposure;varying vec2 vUv;
vec3 RRTAndODTFit(vec3 v){vec3 a=v*(v+0.0245786)-0.000090537;vec3 b=v*(0.983729*v+0.4329510)+0.238081;return a/b;}
vec3 aces(vec3 c){const mat3 I=mat3(vec3(0.59719,0.07600,0.02840),vec3(0.35458,0.90834,0.13383),vec3(0.04823,0.01566,0.83777));
const mat3 O=mat3(vec3(1.60475,-0.10208,-0.00327),vec3(-0.53108,1.10813,-0.07276),vec3(-0.07367,-0.00605,1.07602));
c*=exposure/0.6;c=I*c;c=RRTAndODTFit(c);c=O*c;return clamp(c,0.,1.);}
vec3 srgb(vec3 c){return mix(pow(c,vec3(0.41666))*1.055-vec3(0.055),c*12.92,vec3(lessThanEqual(c,vec3(0.0031308))));}
void main(){vec4 t=texture2D(tDiffuse,vUv);vec3 c=srgb(aces(t.rgb));vec2 d=vUv-.5;c*=1.-vig*dot(d,d)*1.5;gl_FragColor=vec4(c,1.);}`};
let comp=null,rpass=null,bloom=null,fin=null;
const HDR=GL2&&R.extensions.has('EXT_color_buffer_float');
function makeComp(){
  const pr=R.getPixelRatio(),w=Math.round(innerWidth*pr),h=Math.round(innerHeight*pr);
  const pars={minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,format:THREE.RGBAFormat,type:THREE.HalfFloatType};
  const rt=new THREE.WebGLMultisampleRenderTarget(w,h,pars);rt.samples=4;
  comp=new THREE.EffectComposer(R,rt);rpass=new THREE.RenderPass(scene,cam);comp.addPass(rpass);
  bloom=new THREE.UnrealBloomPass(new THREE.Vector2(w,h),.42,.45,1.0);comp.addPass(bloom);
  fin=new THREE.ShaderPass(FinalShader);comp.addPass(fin);
}
const postOn=()=>HDR&&!!S.post&&S.q!=='niedrig';
function resizePost(){if(!comp)return;const pr=R.getPixelRatio();comp.setSize(Math.round(innerWidth*pr),Math.round(innerHeight*pr))}
addEventListener('resize',resizePost);
// Tonwertabbildung im Material (direkte Ausgabe) oder im letzten Durchgang (HDR-Kette): Materialien neu übersetzen, wenn sich das ändert
function useTM(sc,tm){R.toneMapping=tm;if(sc.userData.tm!==tm){sc.userData.tm=tm;sc.traverse(o=>{const m=o.material;if(m)(Array.isArray(m)?m:[m]).forEach(x=>x.needsUpdate=true)})}}
function render(sc,c){
  if(postOn()){if(!comp)makeComp();useTM(sc,THREE.NoToneMapping);rpass.scene=sc;rpass.camera=c;fin.uniforms.exposure.value=FW.expo||1.05;comp.render()}
  else{useTM(sc,THREE.ACESFilmicToneMapping);R.toneMappingExposure=FW.expo||1.05;R.render(sc,c)}
}
FW.gfx={setSky,applyNormals,captureEnv,render,resizePost,nmap,sky};
})();
