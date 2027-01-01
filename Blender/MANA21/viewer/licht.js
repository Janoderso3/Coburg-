// Gerechnetes Licht: jeder Punkt des Modells trägt drei Beleuchtungsstärken (R Tageslicht, G Lampen im Fahrgastraum, B Lampen am Fahrerplatz; gespeichert ist die Wurzel).
// Sie ersetzen Himmels- und Umgebungslicht der Stoffe. Sonne mit Schatten und Spiegelungen rechnet weiter der Browser.
import * as T from 'three';

const satz = () => ({ uTag: { value: new T.Color() }, uBoden: { value: new T.Color() }, uRaum: { value: new T.Color() }, uFahrer: { value: new T.Color() }, uSonne: { value: 1 }, uKurve: { value: 2 }, uGlanz: { value: new T.Vector3(1, 0, 0) } });
export const INNEN = satz(), AUSSEN = satz(), TUER = satz();             // Türen gehören je nach Standort des Betrachters zu innen oder außen
INNEN.uKurve.value = 1.4;                                              // 2 = wie gerechnet; kleiner hellt dunkle Ecken auf, wie es das Auge im Bus tut

// art: 'innen' | 'aussen' | 'tuer'; schwelle: Aufdrucke leuchten, ihr dunkler Grund nicht
export function belichte(m, art, schwelle = false) {
  const U = { innen: INNEN, aussen: AUSSEN, tuer: TUER }[art];
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = 'attribute vec4 licht;\nvarying vec3 vLicht;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n\tvLicht = licht.rgb;');
    s.fragmentShader = 'uniform vec3 uTag, uBoden, uRaum, uFahrer, uGlanz;\nuniform float uSonne, uKurve;\nvarying vec3 vLicht;\n' + s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
	{
		vec3 l = pow( vLicht, vec3( uKurve ) );
		float oben = inverseTransformDirection( geometryNormal, viewMatrix ).y * .5 + .5;
		irradiance = l.r * mix( uBoden, uTag, oben ) + l.g * uRaum + l.b * uFahrer;
		iblIrradiance = vec3( 0. );
		radiance *= clamp( dot( vLicht, uGlanz ), .06, 1. );
	}`).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n\treflectedLight.directDiffuse *= uSonne; reflectedLight.directSpecular *= uSonne;');
    if (schwelle) s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
	totalEmissiveRadiance *= smoothstep( .10, .42, max( emissiveColor.r, max( emissiveColor.g, emissiveColor.b ) ) );`);
  };
  m.customProgramCacheKey = () => schwelle ? 'licht-schwelle' : 'licht';
}

// Spiegelung der Umgebung an einer Stelle im Bus aufnehmen: Fenster hell, Ecken dunkel
export class Umfeld {
  constructor(R, pmrem) { this.R = R; this.pmrem = pmrem; this.ziel = new T.WebGLCubeRenderTarget(128, { type: T.HalfFloatType }); this.auge = new T.CubeCamera(.12, 300, this.ziel); this.alt = new Map(); }
  nimm(name, szene, ort) { this.auge.position.copy(ort); this.auge.updateMatrixWorld(true); this.auge.update(this.R, szene); const t = this.pmrem.fromCubemap(this.ziel.texture); this.alt.get(name)?.dispose(); this.alt.set(name, t); return t.texture; }
}
