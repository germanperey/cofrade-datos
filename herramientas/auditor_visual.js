// Auditor visual de Cofrade News (regla 165, 05-12-2026). Germán: «no esperes a que las cosas fallen para darme una solución...
// Primero debes anticiparte a los errores». Corre DENTRO de la página (Browser Rendering de Cloudflare la inyecta con addScriptTag
// en https://www.cofrad.es/edicion/<fecha>?voz=0&l=<idioma>), espera a que el sitio termine de pintar, la recorre entera y deja
// el resultado como JSON en <pre id="cnAudit">. Revisa lo que hoy se escapó a los guardianes de datos: título en dos líneas,
// textos sin traducir, gráfico de monedas que no calza con su tarjeta, imágenes rotas, banners sin imagen, desbordes y huecos.
(function () {
  "use strict";
  var D = document, R = D.documentElement, T0 = Date.now();
  function esperar(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function vis(e) { return !!(e && e.offsetParent); }
  async function correr() {
    await esperar(7000);
    // Regla 606 (26-12-2026): con 7 s fijos, a veces se revisaba la edición a medio cargar (idioma sin aplicar y gráfico sin datos,
    // en vistas al azar, aun tras el reintento). Ahora espera hasta 45 s más a que los datos (D global) y el idioma pedido estén listos.
    var pide = (location.search.match(/[?&]l=(\w\w)/) || [])[1];
    for (var t = 0; t < 45 && !((0, eval)("typeof D !== 'undefined' && D !== null") && (!pide || String(R.lang || "es").slice(0, 2) === pide)); t++) await esperar(1000);
    for (var y = 0; y < D.body.scrollHeight; y += 1400) { scrollTo(0, y); await esperar(150); }
    scrollTo(0, 0); await esperar(4000);
    var o = { idioma: R.lang, ancho: innerWidth, problemas: [] };
    function mal(tipo, detalle) { o.problemas.push({ tipo: tipo, detalle: String(detalle).slice(0, 160) }); }
    var l = String(R.lang || "es").slice(0, 2), quiero = (location.search.match(/[?&]l=(\w\w)/) || [])[1];
    if (quiero && quiero !== l) mal("idioma", "pedí " + quiero + " y la página quedó en " + R.lang);
    if (R.scrollWidth - innerWidth > 2) mal("desborde", "la página se sale " + (R.scrollWidth - innerWidth) + " px por el costado");
    var h = D.querySelector(".cabecera h1");
    if (h && innerWidth >= 641) { var fs = parseFloat(getComputedStyle(h).fontSize); if (h.getBoundingClientRect().height > fs * 1.6) mal("titulo", "«Cofrade News» quedó en dos líneas"); }
    [].forEach.call(D.images, function (i) { if (i.complete && i.getAttribute("src") && !/^data:/.test(i.src) && i.naturalWidth === 0 && vis(i)) mal("imagen", "imagen rota: " + i.src); });
    [].forEach.call(D.querySelectorAll(".cnb"), function (b) { var i = b.querySelector("img.cnb-img"); if (!i) mal("banner", b.getAttribute("data-cnb") + " sin imagen"); else if (i.complete && !i.naturalWidth) mal("banner", b.getAttribute("data-cnb") + " con la imagen rota"); });
    try {   // los datos que dibuja el gráfico de monedas (D.series): su último punto debe ser el valor de la tarjeta
      var sel = D.querySelector("#monedas .moneda[aria-pressed=true]"), S = (0, eval)("typeof D !== 'undefined' ? D : null").series;   // D global de la edición (eval indirecto: aquí D es document)
      var pts = S[sel.getAttribute("data-k")].puntos.slice().sort(function (a, b) { return a[0] < b[0] ? -1 : 1; }), ult = pts[pts.length - 1];
      var t = sel.querySelector(".mv").textContent.replace(/[^\d]/g, ""), v = String(Math.round(ult[1] * 100));
      if (t && t.replace(/^0+/, "") !== v && t.replace(/^0+/, "") !== String(Math.round(ult[1]))) mal("grafico", "el gráfico de monedas termina en " + ult[1] + " (" + ult[0] + ") y la tarjeta dice " + sel.querySelector(".mv").textContent.trim());
    } catch (e) { mal("grafico", "no pude leer el gráfico de monedas: " + e.message); }
    [].forEach.call(D.querySelectorAll(".chart"), function (c) { if (vis(c) && !c.closest("details:not([open])") && c.getBoundingClientRect().height < 40 && !c.querySelector(".vacio")) mal("grafico", "gráfico sin alto: " + c.id); });
    if (l !== "es") {   // botones y títulos fijos que nunca deben quedar en español
      var ES = /^(Mis secciones|Descargar PDF|Modo oscuro|Modo claro|Índice|Escuchar|Índice del boletín|Hoy en el boletín|Indicadores y monedas|Compartir gráfico|¡Suscríbete!|Cómo llegar|Dónde alojar|Lo que más recomiendan los viajeros)$/;
      [].forEach.call(D.querySelectorAll("button,h2,h3,h4,.cn-fab-tx,#cnMenuTit"), function (e) {
        if (!vis(e)) return; var x = e.textContent.replace(/[☰✕]/g, "").trim();
        if (ES.test(x) && !(l === "pt" && x === "Índice")) mal("traduccion", "en " + l + " sigue en español: «" + x + "»");
      });
      // 06-12-2026 (regla 170): párrafos enteros que quedaron en español (Germán: «traduce parcialmente algunos párrafos y deja otros
      // en español»). Cuenta las palabras que solo usa el español; los nombres propios sueltos no alcanzan el umbral.
      var SOLO_ES = /\b(el|los|las|del|según|también|mientras|tras|hoy|aún|después|están|hacia)\b/gi, esp = [];
      [].forEach.call(D.querySelectorAll("p,li,td,dd,figcaption,.lead,.bajada"), function (e) {
        if (!vis(e) || e.closest("[translate=no],.notranslate,pre,code")) return;
        var x = e.textContent.replace(/\s+/g, " ").trim(); if (x.length < 40) return;
        var n = (x.match(SOLO_ES) || []).length, w = x.split(" ").length;
        if (n >= 3 && n / w > 0.12) esp.push(x.slice(0, 70));
      });
      if (esp.length > 3) mal("idioma_mezclado", "en " + l + " quedan " + esp.length + " párrafos en español, por ejemplo «" + esp[0] + "»");
      // 21-12-2026 (regla 468): el detalle se corta en 160 letras y solo mostraba el primero; la lista completa y lo que el traductor
      // en vivo (/i18n/resto) dejó sin traducir van aparte, para encontrar la causa sin abrir la página.
      if (esp.length > 3) {
        o.espanol = esp.slice(0, 12);
        try { var st = window.__cnRestoEstado && window.__cnRestoEstado(); if (st) o.resto = { cache: st.cache, pedidos: st.pedidos, sin_tr: (st.sinTr || []).length, ejemplos: (st.sinTr || []).slice(0, 8).map(function (s) { return String(s).slice(0, 90); }) }; } catch (e) { o.resto = { error: e.message }; }
      }
    }
    var tur = D.querySelectorAll("#turismo-sec .tur-ficha .tur-grid");
    [].forEach.call(tur, function (gr) {
      if (!vis(gr)) return;
      var cs = [].filter.call(gr.children, function (c) { return vis(c) && !c.classList.contains("tur-costo"); }), filas = {};
      cs.forEach(function (c) { var r = c.getBoundingClientRect(), k = Math.round(r.top); filas[k] = (filas[k] || 0) + r.width; });
      var ks = Object.keys(filas).map(Number).sort(function (a, b) { return a - b; }), W = gr.getBoundingClientRect().width;
      ks.slice(0, -1).forEach(function (k) { if (filas[k] < W * 0.9) mal("turismo", "hueco en la grilla de " + gr.closest(".tur-ficha").id); });
    });
    var ix = D.getElementById("cnMenu");
    if (ix && !D.getElementById("cnLangsIdx")) mal("indice", "el Índice no tiene el botón de idioma");
    [].forEach.call(D.querySelectorAll("body *"), function (e) {
      if (e.children.length || !vis(e) || /SCRIPT|STYLE/.test(e.tagName)) return;
      if (/\b(undefined|NaN)\b|\[object |\bN\/D\b/.test(e.textContent)) mal("texto", "texto roto: «" + e.textContent.trim() + "»");
    });
    o.segundos = Math.round((Date.now() - T0) / 1000);
    o.ok = !o.problemas.length;
    var p = D.createElement("pre"); p.id = "cnAudit"; p.textContent = JSON.stringify(o); D.body.appendChild(p);
  }
  correr().catch(function (e) { var p = D.createElement("pre"); p.id = "cnAudit"; p.textContent = JSON.stringify({ ok: false, problemas: [{ tipo: "auditor", detalle: e.message }] }); D.body.appendChild(p); });
})();
