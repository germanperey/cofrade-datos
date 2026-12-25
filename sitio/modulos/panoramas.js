// 16-12-2026 (regla 377) · Panoramas que cambian cada día, 6 por ciudad, gratis y de pago.
// Germán, 13:28: «Tampoco veo una actualización de los "Panoramas" en cada ciudad.... Estos debería cambiar cada 1 o 2 días, para que las
// personas vean panoramas variados, con distintas opciones (Pagadas y Gratuitas)... Deberías mostrar 6 opciones de Panoramas por cada
// ciudad... y se actualice la información diariamente».
// Por qué no cambiaban: la edición trae los mismos 5 panoramas permanentes por ciudad desde el 01-12-2026.
// Qué hace: GitHub arma cada mañana datos/panoramas-ciudades.json (herramientas/panoramas_ciudades.py) con los panoramas CON FECHA que el
// guionista de «Panoramas» de Radio Cofradía verificó en sitios oficiales, ya traducidos. Aquí cada ciudad muestra 6: hasta 4 con fecha
// (los más próximos) y el resto con los permanentes de la edición, que rotan cada 2 días. Si entre los 6 no hay uno gratis o uno de pago y
// existe alguno, se cambia el último por él. También se rehacen los contadores de cada ciudad y el gráfico «por tipo de actividad».
// Sin datos válidos la sección queda tal cual salió (nunca vacía). En los 5 idiomas: un panorama sin traducción a ese idioma no se muestra.
const PANORAMAS_RAW = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/datos/panoramas-ciudades.json";
async function panoramasJson() {
  try {
    const r = await fetch(PANORAMAS_RAW, { cf: { cacheTtl: 600, cacheEverything: true }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) return new Response("{}", { status: 200, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=120" } });
    return new Response(await r.text(), { headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=600" } });
  } catch {
    return new Response("{}", { headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=120" } });
  }
}
const PANORAMAS_JS = "(" + function () {
  var D = document, sec = D.getElementById("entretenimiento");
  if (!sec || !window.fetch || !/\d{4}-\d{2}-\d{2}/.test(location.pathname)) return;
  var TX = {
    es: { tipo: { concierto: "concierto", "teatro y danza": "teatro y danza", feria: "feria", "exposición": "exposición", deporte: "deporte", cine: "cine", festival: "festival", familia: "familia", evento: "evento" },
      fecha: "Fecha", valor: "Valor", desde: "desde", hasta: "Hasta", a: "al", gratis: "GRATIS", pago: "DE PAGO", hoy: "HOY",
      nota: "Los panoramas con fecha se renuevan cada mañana con datos de sitios oficiales (equipo de «Panoramas» de Radio Cofradía) y los permanentes rotan cada 2 días. Confirma horarios y precios antes de ir." },
    en: { tipo: { concierto: "concert", "teatro y danza": "theater & dance", feria: "fair", "exposición": "exhibition", deporte: "sport", cine: "film", festival: "festival", familia: "family", evento: "event" },
      fecha: "Date", valor: "Price", desde: "from", hasta: "Until", a: "to", gratis: "FREE", pago: "PAID", hoy: "TODAY",
      nota: "Dated events are refreshed every morning from official sources (Radio Cofradía’s «Panoramas» team) and permanent attractions rotate every 2 days. Check times and prices before you go." },
    pt: { tipo: { concierto: "show", "teatro y danza": "teatro e dança", feria: "feira", "exposición": "exposição", deporte: "esporte", cine: "cinema", festival: "festival", familia: "família", evento: "evento" },
      fecha: "Data", valor: "Valor", desde: "a partir de", hasta: "Até", a: "a", gratis: "GRÁTIS", pago: "PAGO", hoy: "HOJE",
      nota: "Os eventos com data são renovados todas as manhãs com dados de sites oficiais (equipe do «Panoramas» da Rádio Cofradía) e as atrações permanentes mudam a cada 2 dias. Confirme horários e preços antes de ir." },
    fr: { tipo: { concierto: "concert", "teatro y danza": "théâtre et danse", feria: "foire", "exposición": "exposition", deporte: "sport", cine: "cinéma", festival: "festival", familia: "famille", evento: "événement" },
      fecha: "Date", valor: "Prix", desde: "à partir de", hasta: "Jusqu’au", a: "au", gratis: "GRATUIT", pago: "PAYANT", hoy: "AUJOURD’HUI",
      nota: "Les sorties datées sont mises à jour chaque matin à partir de sources officielles (équipe « Panoramas » de Radio Cofradía) et les attractions permanentes changent tous les 2 jours. Vérifiez horaires et prix avant d’y aller." },
    de: { tipo: { concierto: "Konzert", "teatro y danza": "Theater & Tanz", feria: "Markt", "exposición": "Ausstellung", deporte: "Sport", cine: "Kino", festival: "Festival", familia: "Familie", evento: "Veranstaltung" },
      fecha: "Datum", valor: "Preis", desde: "ab", hasta: "Bis", a: "bis", gratis: "GRATIS", pago: "KOSTENPFLICHTIG", hoy: "HEUTE",
      nota: "Termine werden jeden Morgen aus offiziellen Quellen aktualisiert (Team «Panoramas» von Radio Cofradía), feste Ausflugsziele wechseln alle 2 Tage. Zeiten und Preise bitte vor dem Besuch prüfen." } };
  var LOC = { es: "es-CL", en: "en-US", pt: "pt-BR", fr: "fr-FR", de: "de-DE" };
  var COL = ["#2F6EA5", "#B8892B", "#1E7B4F", "#8A3B2B", "#7D5BA6", "#6B7F99", "#C0392B", "#3D8B8B", "#A8326E", "#5E6B5A"];
  var DATOS = null;
  function hoyCL() { return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date()); }
  function esc(t) { var d = D.createElement("div"); d.textContent = t == null ? "" : String(t); return d.innerHTML; }
  function urlOk(u) { return /^https?:\/\/[^\s"'<>]+$/.test(String(u || "")) ? String(u) : ""; }
  // 16-12-2026: una traducción automática rota (un trozo repetido, sin espacios) nunca se muestra; ese panorama queda fuera en ese idioma
  function sano(t, es) { t = String(t || ""); return !!t && (t === es || (!/(.{2,12}?)\1{3,}/.test(t) && (t.length < 15 || / /.test(t)))); }
  // Regla 482 (21-12-2026): el contador «N gratis» de cada ciudad lo escribe este módulo en el idioma elegido. Antes cambiaba la cifra
  // sobre el texto ya traducido y, al volver a español, quedaba «5 gratuites», «5 kostenlos»… (el traductor ya no lo reconocía).
  var GRN = { es: function () { return "gratis"; }, en: function () { return "free"; }, pt: function () { return "grátis"; },
    fr: function (n) { return n === 1 ? "gratuite" : "gratuites"; }, de: function () { return "kostenlos"; } };
  function lang() { var l = String(D.documentElement.lang || "es").slice(0, 2); return TX[l] ? l : "es"; }
  function dia(iso, l) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || ""); if (!m) return "";
    try { return new Intl.DateTimeFormat(LOC[l], { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]))); } catch (e) { return m[3] + "-" + m[2]; }
  }
  function rango(x, l, hoy) {
    var T = TX[l];
    if (x.inicio === x.fin) return (x.inicio === hoy ? T.hoy + " · " : "") + dia(x.inicio, l);
    if (x.inicio <= hoy) return T.hasta + " " + dia(x.fin, l);
    return dia(x.inicio, l) + " " + T.a + " " + dia(x.fin, l);
  }
  function pago(card) { var v = [].filter.call(card.querySelectorAll(".pano-datos li"), function (li) { return /^\s*(Valor|Price|Valeur|Prix|Preis)/i.test(li.textContent); })[0]; return !!(v && /\$\s?\d/.test(v.textContent)) && !card.querySelector(".chip-gratis"); }
  function tarjeta(x, l, hoy) {
    var T = TX[l], u = urlOk(x.url), chip = x.gratis ? '<span class="chip-gratis">' + T.gratis + "</span>" : x.pago ? '<span class="chip-gratis cnp-pago">' + T.pago + "</span>" : "";
    var li = "<li><b>" + T.fecha + ":</b> " + esc(rango(x, l, hoy)) + "</li>" + (x.precio && !x.gratis ? "<li><b>" + T.valor + ":</b> " + T.desde + " " + esc(x.precio) + "</li>" : "");
    return '<div class="pano cnp" data-cnp="1" data-no-tr translate="no" lang="' + l + '"><span class="chip-tipo">' + esc(T.tipo[x.tipo] || T.tipo.evento) + "</span>" + chip
      + '<p class="pano-tit">' + esc(x.t[l]) + "</p>" + (x.d && sano(x.d[l], x.d.es) ? "<p>" + esc(x.d[l]) + "</p>" : "") + "<ul class='pano-datos'>" + li + "</ul>"
      + (u ? "<p class='fuente'><a href=\"" + esc(u) + '" target="_blank" rel="noopener">' + esc(x.fuente || u.replace(/^https?:\/\/(www\.)?/, "").split("/")[0]) + "</a></p>" : "") + "</div>";
  }
  function poner() {
    if (!DATOS || !DATOS.ciudades) return;
    if (!D.getElementById("cnPanoCss")) { var st = D.createElement("style"); st.id = "cnPanoCss"; st.textContent = ".chip-gratis.cnp-pago{background:#8A3B2B!important;color:#fff!important}"; D.head.appendChild(st); }
    var l = lang(), hoy = hoyCL(), giro = Math.floor(Date.parse(hoy + "T12:00:00Z") / 864e5 / 2), cuenta = {};
    [].forEach.call(sec.querySelectorAll('.panel-ciudad[data-grupo="ocio"]'), function (pan) {
      var k = pan.getAttribute("data-k"), caja = pan.querySelector(".panos"); if (!caja) return;
      [].forEach.call(caja.querySelectorAll("[data-cnp]"), function (e) { e.remove(); });
      var pool = [].slice.call(caja.querySelectorAll(".pano")); pool.forEach(function (e) { e.hidden = false; });
      function panoFix(x, l) {   // regla 588: lo traducido por el traductor local (marca «local») se cambia por el inglés o el original
        var L = (x && x.local) || []; if (L.indexOf(l) < 0) return x;
        var y = JSON.parse(JSON.stringify(x)), en = L.indexOf("en") < 0;
        ["t", "d"].forEach(function (c) { if (y[c]) y[c][l] = (en && y[c].en) || y[c].es; });
        return y;
      }
      var ev = (DATOS.ciudades[k] || []).map(function (x) { return panoFix(x, l); }).filter(function (x) { return x && x.fin >= hoy && x.t && sano(x.t[l], x.t.es) && x.url; });
      var nEv = Math.min(ev.length, pool.length ? 4 : 6), selE = ev.slice(0, nEv), resto = ev.slice(nEv);
      var n = pool.length, rot = n ? pool.map(function (_, i) { return pool[(i + giro) % n]; }) : [], selP = rot.slice(0, Math.max(0, 6 - selE.length)), sobraP = rot.slice(selP.length);
      if (selE.length + selP.length < 6) { var mas = resto.splice(0, 6 - selE.length - selP.length); selE = selE.concat(mas); }
      function hay(f) { return selE.some(function (x) { return f === "g" ? x.gratis : x.pago; }) || selP.some(function (c) { return f === "g" ? !!c.querySelector(".chip-gratis") : pago(c); }); }
      ["g", "p"].forEach(function (f) {    // mezcla garantizada: al menos uno gratis y uno de pago si existen
        if (hay(f)) return;
        var e = resto.filter(function (x) { return f === "g" ? x.gratis : x.pago; })[0], c = sobraP.filter(function (c) { return f === "g" ? !!c.querySelector(".chip-gratis") : pago(c); })[0];
        if (c && selP.length) selP[selP.length - 1] = c; else if (e && selE.length) selE[selE.length - 1] = e; else if (e && selP.length) { selP.pop(); selE.push(e); }
      });
      pool.forEach(function (c) { c.hidden = selP.indexOf(c) < 0; });
      selP.forEach(function (c) { caja.appendChild(c); });
      caja.insertAdjacentHTML("afterbegin", selE.map(function (x) { return tarjeta(x, l, hoy); }).join(""));
      var vis = [].filter.call(caja.querySelectorAll(".pano"), function (c) { return !c.hidden; });
      var gr = vis.filter(function (c) { return !!c.querySelector(".chip-gratis:not(.cnp-pago)"); }).length;
      var b = sec.querySelector('.ciudad-btn[data-grupo="ocio"][data-k="' + k + '"]');
      if (b) { var mv = b.querySelector(".mv"), mf = b.querySelector(".mf"); if (mv) mv.textContent = vis.length; if (mf) { mf.setAttribute("data-no-tr", ""); mf.setAttribute("translate", "no"); mf.setAttribute("lang", l); mf.textContent = gr + " " + (GRN[l] || GRN.es)(gr); } }
      vis.forEach(function (c) { var t = (c.querySelector(".chip-tipo") || {}).textContent || ""; if (t) cuenta[t] = (cuenta[t] || 0) + 1; });
    });
    grafico(cuenta);
    if (!D.getElementById("cnPanoNota")) { var nt = D.createElement("p"); nt.id = "cnPanoNota"; nt.className = "fuente"; nt.setAttribute("data-no-tr", ""); nt.setAttribute("translate", "no"); var ref = sec.querySelector("p.sub.tabtit"); if (ref) sec.insertBefore(nt, ref); else sec.appendChild(nt); }
    D.getElementById("cnPanoNota").textContent = TX[l].nota;
  }
  function grafico(cuenta) {
    var el = D.getElementById("gOcio"), c = el && window.echarts && echarts.getInstanceByDom && echarts.getInstanceByDom(el);
    var ord = Object.keys(cuenta).map(function (k) { return [k, cuenta[k]]; }).sort(function (a, b) { return a[1] - b[1]; });
    if (!c || !ord.length) return;
    var tot = ord.reduce(function (a, t) { return a + t[1]; }, 0);
    el.style.height = Math.max(160, 38 * ord.length + 30) + "px";
    c.setOption({ tooltip: { formatter: function (p) { var t = ord[p.dataIndex]; return t ? "<b>" + esc(t[0]) + "</b>: " + t[1] : ""; } }, yAxis: { data: ord.map(function (t) { return t[0]; }) },
      series: [{ data: ord.map(function (t, i) { return { value: t[1], itemStyle: { color: COL[i % COL.length], borderRadius: [0, 6, 6, 0] } }; }),
        label: { formatter: function (p) { return p.value + " · " + Math.round(100 * p.value / tot) + "%"; } } }] });
    try { c.resize(); } catch (e) {}
  }
  fetch("/panoramas-ciudades.json").then(function (r) { return r.json(); }).then(function (j) {
    if (!j || !j.ciudades) return;
    DATOS = j; poner();
    D.addEventListener("cofrade-idioma", function () { setTimeout(poner, 80); });
    D.addEventListener("cofrade-idioma-listo", function () { setTimeout(poner, 80); });
  }).catch(function () {});
} + ")();";
