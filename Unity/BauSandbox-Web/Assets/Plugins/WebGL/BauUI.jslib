// Brücke zur Bedienoberfläche der Seite (window.BauUI in index.html): Joysticks, Tastatur,
// Wischgesten und Knöpfe kommen als Zahlen und Ereignisse herein, Messwerte und Meldungen gehen hinaus.
mergeInto(LibraryManager.library, {
  BauUI_Input: function (ptr, n) {
    var s = window.BauUI ? window.BauUI.poll() : null;
    if (!s) return 0;
    var base = ptr >> 2;
    for (var i = 0; i < n && i < s.length; i++) HEAPF32[base + i] = s[i];
    return 1;
  },
  BauUI_Events: function () {
    var e = window.BauUI ? window.BauUI.takeEvents() : '';
    if (!e) return 0;
    var size = lengthBytesUTF8(e) + 1;
    var buf = _malloc(size);
    stringToUTF8(e, buf, size);
    return buf;
  },
  // Grafikstufe der Seite („hoch“, „mittel“, „niedrig“); leer, wenn die Seite keine setzt
  BauUI_Quality: function () {
    var q = (window.BauUI && window.BauUI.quality) || '';
    var size = lengthBytesUTF8(q) + 1;
    var buf = _malloc(size);
    stringToUTF8(q, buf, size);
    return buf;
  },
  BauUI_Send: function (cmd, arg) {
    if (window.BauUI) window.BauUI.recv(UTF8ToString(cmd), UTF8ToString(arg));
  },
});
