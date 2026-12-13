// Baut dist/index.html für die Online-Version (claude.ai-Artefakt).
// Die Seite lädt three.js r128 und die Zusatzmodule unverändert vom npm-CDN statt aus vendor/,
// alle übrigen Dateien (css/, src/, assets/) werden unter ihrem eigenen Pfad mitveröffentlicht.
const fs=require('fs'),path=require('path');
const ROOT=path.join(__dirname,'..'),CDN='https://cdn.jsdelivr.net/npm/three@0.128.0/';
const ADDONS=['shaders/CopyShader.js','shaders/LuminosityHighPassShader.js','postprocessing/EffectComposer.js',
  'postprocessing/RenderPass.js','postprocessing/ShaderPass.js','postprocessing/UnrealBloomPass.js',
  'objects/Sky.js','geometries/RoundedBoxGeometry.js'];
const tag=src=>'<script src="'+src+'"></script>';
let html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
const swap=(from,to)=>{if(!html.includes(from))throw new Error('Nicht gefunden: '+from);html=html.replace(from,to)};
swap(tag('vendor/three.min.js'),tag(CDN+'build/three.min.js'));
swap(tag('vendor/three-addons.js'),ADDONS.map(f=>tag(CDN+'examples/js/'+f)).join('\n'));
fs.mkdirSync(path.join(ROOT,'dist'),{recursive:true});
fs.writeFileSync(path.join(ROOT,'dist','index.html'),html);
console.log('dist/index.html geschrieben');
