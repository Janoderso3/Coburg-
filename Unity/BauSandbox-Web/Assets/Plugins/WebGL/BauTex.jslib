// Leinwand-Texturen (Zielanzeige, Kennzeichen, Kombiinstrument …): window.BauTex[kind] in index.html zeichnet
// mit dem 2D-Canvas wie die Browser-Fassung, das Bild geht direkt in die WebGL-Textur von Unity.
mergeInto(LibraryManager.library, {
  BauTex_Draw: function (tex, kind, arg, w, h) {
    var T = window.BauTex, k = UTF8ToString(kind);
    if (!T || !T[k] || typeof GLctx === 'undefined' || !GL.textures || !GL.textures[tex]) return 0;
    var c = T._canvas || (T._canvas = document.createElement('canvas'));
    if (c.width !== w) c.width = w;
    if (c.height !== h) c.height = h;
    var g = c.getContext('2d');
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha = 1;
    g.clearRect(0, 0, w, h);
    try { T[k](g, w, h, UTF8ToString(arg)); } catch (e) { console.warn('BauTex', k, e); return 0; }
    var gl = GLctx, gl2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
    var prev = gl.getParameter(gl.TEXTURE_BINDING_2D);
    var pub = gl2 ? gl.getParameter(gl.PIXEL_UNPACK_BUFFER_BINDING) : null;
    var rl = gl2 ? gl.getParameter(gl.UNPACK_ROW_LENGTH) : 0, sp = gl2 ? gl.getParameter(gl.UNPACK_SKIP_PIXELS) : 0, sr = gl2 ? gl.getParameter(gl.UNPACK_SKIP_ROWS) : 0;
    if (gl2) {
      if (pub) gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
      gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
    }
    gl.bindTexture(gl.TEXTURE_2D, GL.textures[tex]);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, c);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.bindTexture(gl.TEXTURE_2D, prev);
    if (gl2) {
      gl.pixelStorei(gl.UNPACK_ROW_LENGTH, rl); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, sp); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, sr);
      if (pub) gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, pub);
    }
    return 1;
  },
});
