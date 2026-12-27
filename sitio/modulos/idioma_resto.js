// 05-12-2026 · Germán: «debes revisar las traducciones de Portugués, Francés y Alemán, porque están incompletas (con frases en español
// entremedio)». Qué hace, en peras y manzanas:
//  · El traductor de cada edición cambia lo que trae su diccionario del día. Lo que agrega el sitio después (horóscopo, eventos,
//    proyecciones, banners, gráficos, notas de vuelos…) no estaba en ese diccionario y quedaba en español.
//  · Este módulo, apenas se elige EN, PT, FR o DE, busca lo que sigue en español: a) las unidades que el propio traductor reconoce como
//    pendientes (window.__trRestos) y b) los textos de las secciones que el traductor salta (data-no-tr).
//  · Los pide a /i18n/resto (diccionario revisado a mano, memoria y, si es nuevo, IA de Cloudflare) y los pone en la página. Las
//    unidades pasan por el mismo traductor de la edición (conserva enlaces y negritas); los textos sueltos se cambian en su lugar.
//  · Nombres propios (lugares, equipos, instituciones) no se mandan: se reconocen por las mayúsculas.
//  · Al volver a español todo queda como estaba. Lo que aparece después (pestañas, «Ver más», gráficos) se traduce al aparecer.
(function () {
  "use strict";
  if (window.__cnResto) return;
  window.__cnResto = 1;
  var D = document, MAPA = {}, CACHE = { en: {}, pt: {}, fr: {}, de: {} }, PEDIDO = { en: {}, pt: {}, fr: {}, de: {} }, RAPIDO = { en: {}, pt: {}, fr: {}, de: {} };
  var ORIG = new WeakMap(), HECHOS = [], lang = "es", propio = false, escribiendo = false, tRun = null, ultUnid = 0, enVuelo = {}, obs = null;

  // 1) el diccionario del día (pt, fr, de) que baja el traductor: se guarda la referencia para sumarle lo que falte
  var f0 = window.fetch;
  if (f0) window.fetch = function (u) {
    var p = f0.apply(this, arguments);
    try {
      var s = typeof u === "string" ? u : (u && u.url) || "", m = s.match(/\/i18n\/\d{4}-\d\d-\d\d\/(pt|fr|de)\.json/);
      if (m) return p.then(function (r) {
        var j0 = r.json.bind(r);
        r.json = function () { return j0().then(function (j) { if (j && typeof j === "object") { if (!j.mapa || typeof j.mapa !== "object") j.mapa = {}; var X = (window.__trExtra || {})[m[1]]; if (X) for (var k in X) if (!(k in j.mapa)) j.mapa[k] = X[k]; MAPA[m[1]] = j.mapa; } return j; }); };
        return r;
      });
    } catch (e) {}
    return p;
  };
  function mapaDe(l) { return l === "en" ? window.__EN : MAPA[l]; }

  // 2) ¿este texto sigue en español? (se descuentan los nombres propios: palabras con mayúscula y sus «de», «la», «y»)
  function set(s) { var o = {}; s.split(" ").forEach(function (w) { o[w] = 1; }); return o; }
  var ES = set("de del la las los el una unas unos un con y en por para que se su sus más según hoy año años mes meses día días semana también desde hasta cuando donde está están es son fue fueron hay muy pero sin sobre entre cada como cómo qué cuál ver todo todos toda todas este esta estos estas lo al le les ya puede pueden nuestro nuestra tu tus mi mis tiene tienen ese esa ocultar mostrar leer pasa toca cifras fuente fuentes promedio crecimiento inflación desempleo noticias comienza curso aquí mañana tarde noche nuevo nueva otros otras otro otra vez est vía salud amor dinero trabajo familia energía");
  var COMPARTE = { pt: set("de que para por se como sobre entre cada desde todo todos toda todas este esta estes estas ver mais sem amor"), fr: set("de la que en le les une est son tu"), de: set("es"), en: set("") };
  var OT = { de: set("und der die das von mit für im ist nach zu den des auf wird wurde ein eine nicht bei über aus dem sich auch als noch oder"),
    fr: set("et le les des du pour avec une est dans au aux sur qui pas ce cette plus ou leur sont été par"),
    pt: set("e o os do da dos das com em uma no na é ao pelo pela não são mais seu sua ou foi"),
    en: set("the and of to in for with on is are by from this that at as or be was were it its an") };
  var CONEC = set("de del la las los y e el san santa");
  var PAL = /[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+/g;
  function pareceEs(t, l) {
    if (!t || t.length < 2) return false;
    var w = [], m; PAL.lastIndex = 0;
    while ((m = PAL.exec(t))) w.push({ p: m[0], b: m[0].toLowerCase(), i: m.index });
    if (!w.length) return false;
    var n = w.length, nom = [], C = COMPARTE[l] || {}, O = OT[l] || {};
    for (var i = 0; i < n; i++) {
      var cap = /^[A-ZÁÉÍÓÚÜÑ]/.test(w[i].p), ini = i === 0 || /[.:;!?¿¡(·•—–-]\s*$/.test(t.slice(w[i - 1].i + w[i - 1].p.length, w[i].i));
      nom[i] = cap && !(ini && ES[w[i].b]);
      if (w[i].p.length > 1 && w[i].p === w[i].p.toUpperCase() && /[A-Z]/.test(w[i].p)) nom[i] = true;   // siglas: INE, FMI, UF
    }
    for (i = 1; i < n - 1; i++) if (!nom[i] && CONEC[w[i].b] && nom[i - 1] && nom[i + 1]) nom[i] = true;
    var es = /[¿¡]/.test(t) ? 2 : 0, ot = 0;
    for (i = 0; i < n; i++) {
      if (/ci[oó]n(es)?$/.test(w[i].b) && !/^(concepci|asunci|encarnaci)/.test(w[i].b)) { es++; continue; }   // «Proyección», «Inflación»
      if (nom[i]) continue;
      if (ES[w[i].b] && !C[w[i].b]) es++;
      if (O[w[i].b]) ot++;
    }
    return es >= 1 && es > ot && (es >= 2 || n <= 4);
  }

  // En las secciones que el traductor salta, los módulos escriben en español o en inglés (nunca en pt, fr ni de) y lo que el sitio
  // ya tradujo lleva su atributo lang: ahí basta con que el texto tenga palabras comunes (con minúscula), no solo nombres propios.
  // 05-12-2026: textos cortos que el detector no reconoce como español (una sola palabra) pero que tienen traducción fija.
  var SIEMPRE = set("¡Suscríbete! Español Inglés Portugués Francés Alemán");   // 07-12-2026 (regla 171): los idiomas del anuncio del libro
  function candidato(t, l, el) {
    if (l === "en") return pareceEs(t, l);
    if (SIEMPRE[t]) return true;
    var g = el && el.closest && el.closest("[lang]");
    if (g && g !== D.documentElement && String(g.getAttribute("lang")).slice(0, 2) === l) return false;   // la raíz <html lang> no cuenta
    if (pareceEs(t, l)) return true;
    var w = t.match(/(^|[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ])[a-záéíóúüñ]{3,}/g);
    if (!w || !w.some(function (x) { return !CONEC[x.replace(/^[^a-záéíóúüñ]/, "")]; })) return false;
    var O = OT[l] || {}, ot = 0; (t.toLowerCase().match(PAL) || []).forEach(function (x) { if (O[x]) ot++; });
    return ot < 2;
  }

  // 3) dónde buscar textos sueltos: las secciones que el traductor salta, sin el selector de idioma ni Turismo (que trae los suyos)
  var NO = ".cn-favb,.cn-fav,.cn-ocultas,#turismo-sec,#tur-slot,[class*=\"cn-voz\"],.cnl-menu,.cnl-lista,#cnIdioma,#btnIdioma,.cn-saltar,#cnLangs,.cnl-sug,script,style,noscript,template,textarea,[data-no-resto]";
  function raices() {
    return [].filter.call(D.querySelectorAll("[data-no-tr],[translate=\"no\"]"), function (e) {
      var p = e.parentElement; return !(p && p.closest("[data-no-tr],[translate=\"no\"]"));
    });
  }
  var esc = function (s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); };
  var des = function (s) { return String(s).replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&"); };
  var norm = function (s) { return String(s).replace(/\s+/g, " ").trim(); };
  function salta(el, l) {
    if (!el || el.closest(NO)) return true;
    if (l === "en" ? el.closest(".cn-es") : el.closest(".cn-en")) return true;
    var s = el.closest("svg"); if (s && !s.closest("#proyw")) return true;   // en los gráficos solo los nombres son texto: se dejan
    return false;
  }
  function origen(n) { var o = ORIG.get(n); if (o && n.nodeValue === o.puesto) return o.es; if (o) ORIG.delete(n); return n.nodeValue; }
  var ATR = ["aria-label", "title", "alt", "placeholder"];

  function juntar(l) {
    var nodos = [], atrs = [], unid = [];
    raices().forEach(function (r) {
      if (salta(r, l)) return;
      var w = D.createTreeWalker(r, NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) {
        var p = n.parentElement; if (!p || salta(p, l)) continue;
        var o = origen(n), t = norm(o);
        if (t.length > 1 && t.length <= 2500 && candidato(t, l, p)) nodos.push([n, o, esc(t)]);
      }
      [r].concat([].slice.call(r.querySelectorAll("[aria-label],[title],[alt],[placeholder]"))).forEach(function (e) {
        if (!e.getAttribute || salta(e, l)) return;
        ATR.forEach(function (a) {
          var v = e.getAttribute(a); if (!v) return;
          var k = "data-cnr-" + a, o = e.getAttribute(k);
          var es = o !== null && e.getAttribute("data-cnr-p-" + a) === v ? o : v;
          if (candidato(norm(es), l, e)) atrs.push([e, a, es, esc(norm(es))]);
        });
      });
    });
    var ahora = Date.now();
    if (typeof window.__trRestos === "function" && mapaDe(l) && ahora - ultUnid > 4000) {
      ultUnid = ahora;
      try {
        window.__trRestos(D.body).forEach(function (k) {
          var pl = des(k.replace(/<\/?\d+\/?>/g, " "));
          if (k.length <= 2500 && (pareceEs(norm(pl), l) || SIEMPRE[norm(pl)])) unid.push(k);
        });
      } catch (e) {}
    }
    return { nodos: nodos, atrs: atrs, unid: unid };
  }

  function aplicar(l, J) {
    var C = CACHE[l], sumadas = 0, M = mapaDe(l);
    escribiendo = true;
    try {
      J.nodos.forEach(function (x) {
        var n = x[0], tr = C[x[2]]; if (tr === undefined || !n.parentNode) return;
        var pre = x[1].match(/^\s*/)[0], pos = x[1].match(/\s*$/)[0], v = pre + des(tr) + pos;
        if (n.nodeValue === v) return;
        n.nodeValue = v; ORIG.set(n, { es: x[1], puesto: v }); HECHOS.push(n);
      });
      J.atrs.forEach(function (x) {
        var e = x[0], a = x[1], tr = C[x[3]]; if (tr === undefined) return;
        var v = des(tr); e.setAttribute("data-cnr-" + a, x[2]); e.setAttribute("data-cnr-p-" + a, v); e.setAttribute(a, v); HECHOS.push(e);
      });
      if (M && window.__trHash) J.unid.forEach(function (k) {
        var tr = C[k]; if (tr === undefined) return;
        var h = window.__trHash(k); if (M[h] === undefined) { M[h] = tr; sumadas++; }
      });
    } finally { escribiendo = false; if (obs) obs.takeRecords(); }
    if (sumadas && typeof window.__trPoner === "function" && lang === l) {
      propio = true;
      try { window.__trPoner(l, true); } catch (e) {}
      propio = false;
      if (obs) obs.takeRecords();
    }
  }

  // Regla 527 (22-12-2026, Agente reparador): la primera vista de cada idioma quedaba con párrafos en español aunque tuvieran traducción
  // fija o guardada («Calculado por Cofrade News con el voto…» en de-1280, fr-1280, pt-1280): los pedidos normales van de a uno (enVuelo)
  // y cada uno puede esperar a la IA hasta ~4 s, así que lo que venía al final de la lista llegaba después de 30 s o más. Ahora, antes de
  // esos pedidos, se manda una pasada rápida en paralelo (rapido: 1, sin IA) con todo lo que falta; lo que vuelve se pinta al tiro y los
  // pedidos normales solo llevan lo que sigue sin traducción.
  function barrer(l, ks) {
    var C = CACHE[l], R = RAPIDO[l], nuevos = ks.filter(function (k) { return C[k] === undefined && !R[k]; });
    if (!nuevos.length) return Promise.resolve();
    nuevos.forEach(function (k) { R[k] = 1; });
    var ps = [];
    for (var i = 0; i < nuevos.length; i += 200) (function (parte) {
      ps.push((f0 || window.fetch).call(window, "/i18n/resto", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ l: l, t: parte, rapido: 1 }) })
        .then(function (r) { return (r.ok || r.status === 429) ? r.json() : null; })
        .then(function (j) { var t = (j && j.tr) || {}; for (var k in t) if (typeof t[k] === "string") C[k] = t[k]; }, function () {}));
    })(nuevos.slice(i, i + 200));
    return Promise.all(ps).then(function () { if (lang === l) { try { aplicar(l, juntar(l)); } catch (e) {} } }, function () {});
  }

  function pedir(l, lista, vuelta) {
    lista = lista.filter(function (k) { return CACHE[l][k] === undefined; });   // regla 527: lo que trajo la pasada rápida no se pide de nuevo
    if (!lista.length || enVuelo[l]) return;
    enVuelo[l] = true;
    var parte = lista.slice(0, 200);
    parte.forEach(function (k) { PEDIDO[l][k] = 1; });
    (f0 || window.fetch).call(window, "/i18n/resto", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ l: l, t: parte }) })
      .then(function (r) { return r.ok ? r.json() : (r.status === 429 ? r.json().then(function (x) { if (x) x.__limite = 1; return x; }, function () { return null; }) : null); })
      .then(function (j) {
        enVuelo[l] = false;
        // Regla 525: con el freno (429) el sitio igual entrega lo que tiene traducción fija o en memoria; se aplica y el resto se reintenta.
        if (j && j.__limite) {
          var t5 = j.tr || {};
          for (var k5 in t5) if (typeof t5[k5] === "string") CACHE[l][k5] = t5[k5];
          if (lang === l) { try { aplicar(l, juntar(l)); } catch (e) {} }   // se pinta ya, sin pedir de nuevo antes del reintento
          reintentar(l, parte, vuelta); return;
        }
        // Regla 519 (22-12-2026): si el sitio no respondió (429 por el freno de pedidos, error), esos textos quedaban marcados como
        // pedidos y nunca se volvían a pedir: la vista quedaba con cientos de frases en español. Ahora se liberan y se reintenta.
        if (!j) { reintentar(l, parte, vuelta); return; }
        var tr = (j && j.tr) || {};
        for (var k in tr) if (typeof tr[k] === "string") CACHE[l][k] = tr[k];
        var resto = lista.slice(200);
        if (j && j.faltan > 0 && vuelta < 8) {   // no alcanzaron a traducirse en esta vuelta: se vuelven a pedir
          parte.forEach(function (k) { if (CACHE[l][k] === undefined) delete PEDIDO[l][k]; });
        }
        if (lang === l) correr(0);
        if (resto.length) setTimeout(function () { pedir(l, resto, vuelta); }, 300);
        else if (j && j.faltan > 0 && vuelta < 8) setTimeout(function () { if (lang === l) correr(0, vuelta + 1); }, 2500);
      })
      .catch(function () { enVuelo[l] = false; reintentar(l, parte, vuelta); });
  }
  function reintentar(l, parte, vuelta) {
    parte.forEach(function (k) { if (CACHE[l][k] === undefined) delete PEDIDO[l][k]; });
    if ((vuelta || 0) < 8) setTimeout(function () { if (lang === l) correr(0, (vuelta || 0) + 1); }, 3000 * ((vuelta || 0) + 1));
  }

  // Regla 616 (27-12-2026): «Tu comuna hoy» y «Tendencias y Datos» traen sus traducciones en <script type="application/json"
  // data-cn-trfijo>. Se cargan en la memoria del traductor (misma llave que /i18n/resto) y se pintan sin pedir nada a la red.
  function semillas() {
    var L = D.querySelectorAll("script[data-cn-trfijo]:not([data-hecho])");
    for (var i = 0; i < L.length; i++) {
      var el = L[i]; el.setAttribute("data-hecho", "1");
      try {
        var j = JSON.parse(el.textContent || "{}");
        for (var l in j) if (CACHE[l] && j[l]) for (var k in j[l]) { var kk = esc(norm(k)); if (CACHE[l][kk] === undefined && typeof j[l][k] === "string") CACHE[l][kk] = esc(j[l][k]); }
      } catch (e) {}
    }
  }
  function correr(espera, vuelta) {
    clearTimeout(tRun);
    tRun = setTimeout(function () {
      var l = lang; if (l === "es" || !CACHE[l]) return;
      semillas();   // regla 616: traducciones que el sitio ya trae dentro de la página
      var J = juntar(l);
      aplicar(l, J);
      var falta = {}, C = CACHE[l], P = PEDIDO[l];
      J.nodos.forEach(function (x) { if (C[x[2]] === undefined && !P[x[2]]) falta[x[2]] = 1; });
      J.atrs.forEach(function (x) { if (C[x[3]] === undefined && !P[x[3]]) falta[x[3]] = 1; });
      J.unid.forEach(function (k) { if (C[k] === undefined && !P[k]) falta[k] = 1; });
      var vis = {};
      J.nodos.forEach(function (x) { var p = x[0].parentElement; if (p && p.offsetParent) vis[x[2]] = 1; });
      J.unid.forEach(function (k) { vis[k] = 1; });
      var ks = Object.keys(falta);
      ks.sort(function (a, b) { return (vis[b] ? 1 : 0) - (vis[a] ? 1 : 0); });   // lo que se ve primero
      barrer(l, ks).then(function () { if (lang === l) pedir(l, ks, vuelta || 0); });   // regla 527
    }, espera);
  }

  function restaurar() {
    escribiendo = true;
    try {
      HECHOS.forEach(function (n) {
        if (n.nodeType === 3) { var o = ORIG.get(n); if (o && n.nodeValue === o.puesto) n.nodeValue = o.es; ORIG.delete(n); return; }
        ATR.forEach(function (a) {
          var o = n.getAttribute("data-cnr-" + a); if (o === null) return;
          if (n.getAttribute(a) === n.getAttribute("data-cnr-p-" + a)) n.setAttribute(a, o);
          n.removeAttribute("data-cnr-" + a); n.removeAttribute("data-cnr-p-" + a);
        });
      });
      HECHOS = [];
    } finally { escribiendo = false; if (obs) obs.takeRecords(); }
  }

  function observar() {
    if (obs || !window.MutationObserver || !D.body) return;
    obs = new MutationObserver(function () { if (!escribiendo && lang !== "es") correr(900); });
    obs.observe(D.body, { childList: true, subtree: true, characterData: true });
  }

  function idioma(l) {
    l = String(l || "es").slice(0, 2);
    if (!/^(es|en|pt|fr|de)$/.test(l)) return;
    if (l !== lang && lang !== "es") restaurar();
    lang = l;
    if (l === "es") { restaurar(); if (obs) { obs.disconnect(); obs = null; } return; }
    observar(); ultUnid = 0;
    correr(1200);
    setTimeout(function () { ultUnid = 0; correr(0); }, 4500);
  }
  window.__cnRestoEstado = function () { var l = lang, J = l === "es" ? { nodos: [], atrs: [], unid: [] } : juntar(l); return { l: l, cache: Object.keys(CACHE[l] || {}).length, pedidos: Object.keys(PEDIDO[l] || {}).length, sinTr: J.nodos.filter(function (x) { return (CACHE[l] || {})[x[2]] === undefined; }).map(function (x) { return x[2]; }).concat(J.unid.filter(function (k) { return (CACHE[l] || {})[k] === undefined; })) }; };
  D.addEventListener("cofrade-idioma", function (e) { if (!propio) idioma(e && e.detail); });
  D.addEventListener("cofrade-idioma-listo", function () { if (lang !== "es") { ultUnid = 0; correr(500); } });
})();
