// 04-12-2026 18:21 · Germán: «en la traducción del Newsletter no solo cambie a inglés, sino que de la opción de los idiomas: español;
// inglés; portugués; francés; alemán.... Y en los 5 idiomas siempre sea una voz femenina muy cálida... Ten presente que debes mostrar una
// opción de saltar directamente al idioma deseado, y considera cómo las personas NO videntes pueden elegir el idioma». Eligió las siglas
// ES · EN · PT · FR · DE y el portugués de Brasil.
// Qué hace, en peras y manzanas:
//  · El botón redondo del encabezado (EN/ES) pasa a ser un selector: muestra el idioma actual y abre una lista con los 5, cada uno escrito
//    en su propio idioma (Español, English, Português, Français, Deutsch), para saltar directo al que se quiere, sin pasar por los otros.
//  · Personas no videntes: el primer elemento al apretar Tab es «Elegir idioma» dicho en los 5 idiomas (enlace de salto); el botón dice
//    su función en los 5 idiomas al lector de pantalla; la lista se maneja con flechas, Inicio, Fin, Escape o la letra inicial; cada idioma
//    lleva su atributo lang (el lector lo pronuncia con su acento); al cambiar, se anuncia en voz alta en el idioma nuevo; y Alt+Mayús+L
//    abre el selector desde cualquier parte de la página.
//  · Quien llega con el navegador en inglés, portugués, francés o alemán ve una invitación discreta, en su idioma, para leer en él.
//  · La elección queda guardada en el equipo (la misma clave que ya usaba el botón EN/ES).
// El cambio de idioma lo hace el traductor de cada edición (window.__trPoner). Si una edición todavía no trae un idioma, la lista lo
// muestra como «disponible desde la edición de mañana» y no lo aplica a medias.
(function () {
  "use strict";
  if (window.__cnIdiomas) return;
  window.__cnIdiomas = 1;
  var L = [
    { c: "es", s: "ES", n: "Español", h: "es-CL", di: "Español seleccionado", ok: "Ahora en español", sug: "¿Leer en español?", si: "Sí", no: "No" },
    { c: "en", s: "EN", n: "English", h: "en-US", di: "English selected", ok: "Now in English", sug: "Read Cofrade News in English?", si: "Yes", no: "No, thanks" },
    { c: "pt", s: "PT", n: "Português", h: "pt-BR", di: "Português selecionado", ok: "Agora em português", sug: "Ler o Cofrade News em português?", si: "Sim", no: "Não, obrigado" },
    { c: "fr", s: "FR", n: "Français", h: "fr-FR", di: "Français sélectionné", ok: "Maintenant en français", sug: "Lire Cofrade News en français ?", si: "Oui", no: "Non, merci" },
    { c: "de", s: "DE", n: "Deutsch", h: "de-DE", di: "Deutsch ausgewählt", ok: "Jetzt auf Deutsch", sug: "Cofrade News auf Deutsch lesen?", si: "Ja", no: "Nein, danke" },
  ];
  var CLAVE = "cofrade-idioma", NOSUG = "cofrade-idioma-sug";
  var ROT = "Idioma · Language · Idioma · Langue · Sprache";
  var SALTO = "Elegir idioma · Choose language · Escolher idioma · Choisir la langue · Sprache wählen";
  var FALTA = { es: "Disponible desde la edición de mañana", en: "Available from tomorrow's edition", pt: "Disponível a partir da edição de amanhã",
    fr: "Disponible à partir de l'édition de demain", de: "Verfügbar ab der morgigen Ausgabe" };
  var por = function (c) { for (var i = 0; i < L.length; i++) if (L[i].c === c) return L[i]; return L[0]; };
  var actual = function () { var l = String(window.__lang || document.documentElement.lang || "es").slice(0, 2).toLowerCase(); return por(l).c; };
  // un idioma está disponible si el traductor de la edición lo trae (español siempre; inglés en todas las ediciones con botón)
  var hay = function (c) {
    if (c === "es") return true;
    if (typeof window.__trPoner !== "function") return false;
    if (c === "en") return true;
    var d = window.__trIdiomas;   // portugués, francés y alemán: solo ediciones con el traductor nuevo y con su mapa publicado
    return typeof window.__trCargar === "function" && Array.isArray(d) && d.indexOf(c) >= 0;
  };
  // qué idiomas tiene publicados esta edición (los mapas de PT, FR y DE llegan después del correo de las 7:00)
  function disponibles(listo) {
    var t = document.querySelector(".fecha-rep time[datetime]"), f = t && t.getAttribute("datetime");
    // regla 473: desde la regla 469 este módulo parte justo después de #cnMenu, ANTES del traductor de la edición; si aún no existe
    // __trCargar se espera a que termine de leerse la página y se pregunta otra vez (si no, PT, FR y DE quedaban sin activar).
    if (f && window.fetch && typeof window.__trCargar !== "function" && document.readyState === "loading" && !listo.__espera) {
      listo.__espera = 1; document.addEventListener("DOMContentLoaded", function () { disponibles(listo); }); return;
    }
    if (!f || typeof window.__trCargar !== "function" || !window.fetch) return;
    fetch("/i18n/" + f + "/disp.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j || !Array.isArray(j.idiomas)) return;
      var d = window.__trIdiomas = Array.isArray(window.__trIdiomas) ? window.__trIdiomas : ["en"];
      j.idiomas.forEach(function (l) { if (d.indexOf(l) < 0) d.push(l); });
      listo();
    }).catch(function () {});
  }

  // 04-12-2026 18:32 · Germán: «Pensando en las personas "NO videntes" cada vez que se clickea el icono de idioma y se selecciona alguno,
  // debería decir en voz alta el idioma seleccionado». Además del aviso al lector de pantalla, se dice en voz alta («Português
  // selecionado») con una voz de mujer nativa de ese idioma (regla 143: nunca una voz de hombre si el equipo tiene una de mujer).
  var MASC = /\b(?:jorge|diego|juan|lorenzo|[aá]lvaro|pablo|ra[uú]l|carlos|enrique|tom[aá]s|alex|andr[eé]s|gerardo|guy|david|mark|ryan|christopher|eric|brian|daniel|ricardo|alonso|gonzalo|antonio|fernando|andrew|roger|tony|jason|davis|brandon|benjamin|thomas|william|george|oliver|henri|antoine|paul|claude|remy|jean|yves|conrad|killian|stefan|hans|markus|florian|ralf|jonas|kasper|bernd|donato|fabio|julio|humberto|duarte|valerio|nicolau|leandro|male|masculin\w*|hombre|homem|homme|mann)\b/i;
  var FEMV = /\b(?:female|femenin\w*|mujer|mulher|femme|frau|catalina|dalia|paloma|elvira|paulina|m[oó]nica|francisca|thalita|raquel|leticia|giovanna|denise|eloise|vivienne|brigitte|celeste|amelie|katja|seraphina|amala|gisela|marlene|ava|emma|jenny|aria|samantha|zira|libby|sonia|luciana|helena|hortense|hedda|anna|petra|marie|julie|camila|ines|in[eê]s)\b/i;
  function vozMujer(h) {
    var vs = (window.speechSynthesis && speechSynthesis.getVoices()) || [], l2 = h.slice(0, 2), mejor = null, pm = -1e9;
    vs.forEach(function (v) {
      var l = String(v.lang || "").replace("_", "-").toLowerCase(), n = v.name || "";
      if (l.slice(0, 2) !== l2) return;
      var p = 0;
      if (l === h.toLowerCase()) p += 20;
      if (/natural|neural|online|premium|enhanced|wavenet|studio|network/i.test(n + " " + (v.voiceURI || ""))) p += 100;
      if (v.localService === false) p += 40;
      if (FEMV.test(n)) p += 15;
      if (MASC.test(n) && !FEMV.test(n)) p -= 300;
      if (p > pm) { pm = p; mejor = v; }
    });
    return mejor;
  }
  function decir(x) {
    try {
      if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) return;
      speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(x.di), v = vozMujer(x.h);
      u.lang = x.h; if (v) { try { u.voice = v; } catch (e) {} u.__voz = v.name; } u.rate = 1; u.pitch = 1.05; u.volume = 1;
      speechSynthesis.speak(u);
    } catch (e) {}
  }
  if (window.speechSynthesis) { try { speechSynthesis.getVoices(); speechSynthesis.addEventListener("voiceschanged", function () {}); } catch (e) {} }

  var css = "#cnLangs{position:relative;display:inline-flex}"
    + "#cnLangs .cnl-b{min-width:54px;height:42px;padding:0 12px;border-radius:21px;display:inline-flex;align-items:center;gap:6px;justify-content:center;"
    + "font:800 13px/1 var(--sans,system-ui);letter-spacing:.6px;border:1.5px solid var(--oro,#B8892B);background:transparent;color:var(--tinta,#1b2333);cursor:pointer;"
    + "transition:background-color .2s ease,color .2s ease;-webkit-tap-highlight-color:transparent}"
    // 21-12-2026 · Regla 499 (Germán, captura): el botón de idiomas lleva un destello dorado que lo cruza cada 4 s, como «Diario de hoy».
    + "#cnLangs .cnl-b{position:relative;overflow:hidden;isolation:isolate;flex-shrink:0}"
    + "#cnLangs .cnl-b::after{content:'';position:absolute;inset:0;z-index:-1;border-radius:inherit;background:linear-gradient(110deg,transparent 28%,rgba(226,190,106,.55) 44%,rgba(255,250,232,.95) 50%,rgba(226,190,106,.55) 56%,transparent 72%);transform:translateX(-130%);animation:cnSecIdi 7.2s linear infinite;pointer-events:none}"
    // 22-12-2026 04:25 (regla 523): secuencia común de 7,2 s; primero los botones dorados, luego el plateado y al final el de idiomas
    + "@keyframes cnSecIdi{0%,17.99%{transform:translateX(-130%)}18%{transform:translateX(-52%)}27%{transform:translateX(52%)}27.01%,100%{transform:translateX(130%)}}"
    + "@media (prefers-reduced-motion:reduce){#cnLangs .cnl-b::after{animation:none;display:none}}"
    + "#cnLangs .cnl-b:hover{background:rgba(184,137,43,.16)}#cnLangs .cnl-b[aria-expanded=true]{background:var(--oro,#B8892B);color:#fff}"
    + "#cnLangs .cnl-b:focus-visible,#cnLangs [role=menuitemradio]:focus-visible,.cn-saltar:focus,.cnl-sug button:focus-visible{outline:3px solid var(--oro,#B8892B);outline-offset:2px}"
    + "#cnLangs .cnl-b svg{width:15px;height:15px;flex:none}"
    + "#cnLangs ul{position:absolute;right:0;top:calc(100% + 8px);z-index:9999;list-style:none;margin:0;padding:6px;min-width:236px;border-radius:14px;"
    + "background:var(--papel,#fffdf8);border:1px solid rgba(184,137,43,.45);box-shadow:0 14px 36px rgba(11,31,58,.18)}"
    + "#cnLangs ul[hidden]{display:none}"
    + "#cnLangs li{margin:0}#cnLangs [role=menuitemradio]{display:flex;align-items:center;gap:12px;width:100%;padding:11px 12px;border:0;border-radius:10px;"
    + "background:transparent;color:var(--tinta,#1b2333);font:600 15px/1.2 var(--sans,system-ui);text-align:left;cursor:pointer}"
    + "#cnLangs [role=menuitemradio]:hover{background:rgba(184,137,43,.12)}"
    + "#cnLangs [role=menuitemradio] .s{flex:none;width:34px;height:26px;border-radius:13px;display:inline-flex;align-items:center;justify-content:center;"
    + "font:800 12px/1 var(--sans,system-ui);letter-spacing:.5px;border:1.5px solid var(--oro,#B8892B)}"
    + "#cnLangs [aria-checked=true]{background:rgba(184,137,43,.14)}#cnLangs [aria-checked=true] .s{background:var(--oro,#B8892B);color:#fff}"
    + "#cnLangs [aria-checked=true]::after{content:'✓';margin-left:auto;color:var(--oro,#B8892B);font-weight:800}"
    + "#cnLangs [aria-disabled=true]{opacity:.55;cursor:not-allowed}#cnLangs [aria-disabled=true] small{display:block;font-weight:500;font-size:12px;opacity:.9}"
    + "#cnLangs .cnl-pie{padding:8px 12px 4px;font:500 11.5px/1.35 var(--sans,system-ui);color:var(--gris,#5b6575);border-top:1px solid rgba(184,137,43,.25);margin-top:4px}"
    + ".cn-saltar{position:absolute;left:8px;top:-60px;z-index:10000;padding:12px 16px;border-radius:10px;background:var(--tinta,#0B1F3A);color:#fff;"
    + "font:700 14px/1.3 var(--sans,system-ui);text-decoration:none;transition:top .15s ease}.cn-saltar:focus{top:8px}"
    + ".cnl-vivo{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
    + ".cnl-sug{position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:9998;width:max-content;display:flex;align-items:center;gap:10px;flex-wrap:wrap;justify-content:center;"
    + "max-width:calc(100vw - 24px);padding:12px 14px;border-radius:14px;background:var(--papel,#fffdf8);color:var(--tinta,#1b2333);"
    + "border:1px solid rgba(184,137,43,.5);box-shadow:0 12px 30px rgba(11,31,58,.22);font:600 14.5px/1.3 var(--sans,system-ui)}"
    + ".cnl-sug span{flex:1 1 100%;text-align:center}.cnl-sug button{padding:8px 14px;border-radius:18px;border:1.5px solid var(--oro,#B8892B);background:transparent;color:inherit;font:700 13.5px/1 var(--sans,system-ui);cursor:pointer}"
    + ".cnl-sug button.si{background:var(--oro,#B8892B);color:#fff}"
    + "html[data-theme=dark] #cnLangs ul,html[data-theme=dark] .cnl-sug{background:#152238;color:#e9eef6}html[data-theme=dark] #cnLangs [role=menuitemradio],html[data-theme=dark] #cnLangs .cnl-b{color:#e9eef6}"
    + "@media (prefers-color-scheme:dark){html:not([data-theme=light]) #cnLangs ul,html:not([data-theme=light]) .cnl-sug{background:#152238;color:#e9eef6}html:not([data-theme=light]) #cnLangs [role=menuitemradio]{color:#e9eef6}}"
    // 05-12-2026 (regla 162): el mismo selector, compacto, en la cabecera del Índice
    + "#cnLangsIdx{position:relative;display:inline-flex;align-items:center;margin-right:8px}"
    + "#cnLangsIdx .cnl-ib{height:34px;min-width:58px;padding:0 10px;border-radius:17px;display:inline-flex;align-items:center;gap:5px;justify-content:center;"
    + "font:800 12.5px/1 var(--sans,system-ui);letter-spacing:.5px;border:1.5px solid #C9A14A;background:#C9A14A;color:#0B1F3A;cursor:pointer;box-shadow:0 2px 8px rgba(184,137,43,.35);-webkit-tap-highlight-color:transparent}"
    // 05-12-2026 22:27 (Germán: «destacar el botón del idioma (en el Índice) de color dorado para que esté más visible»): relleno dorado con texto marino, como «Claro»
    + "#cnLangsIdx .cnl-ib:hover{background:#D9AE52;border-color:#D9AE52}#cnLangsIdx .cnl-ib[aria-expanded=true]{background:#B8892B;border-color:#B8892B;color:#0B1F3A}#cnLangsIdx .cnl-ib svg{width:14px;height:14px;flex:none}"
    + "#cnLangsIdx .cnl-ib:focus-visible,#cnLangsIdx [role=menuitemradio]:focus-visible{outline:3px solid var(--oro,#B8892B);outline-offset:2px}"
    + "#cnLangsIdx ul{position:absolute;right:0;top:calc(100% + 8px);z-index:20;list-style:none;margin:0;padding:6px;min-width:212px;border-radius:14px;"
    + "background:var(--papel,#fffdf8);border:1px solid rgba(184,137,43,.45);box-shadow:0 14px 36px rgba(11,31,58,.22);text-align:left}#cnLangsIdx ul[hidden]{display:none}"
    + "#cnLangsIdx li{margin:0}#cnLangsIdx [role=menuitemradio]{display:flex;align-items:center;gap:12px;width:100%;padding:10px 12px;border:0;border-radius:10px;"
    + "background:transparent;color:var(--tinta,#1b2333);font:600 15px/1.2 var(--sans,system-ui);text-align:left;cursor:pointer}#cnLangsIdx [role=menuitemradio]:hover{background:rgba(184,137,43,.12)}"
    + "#cnLangsIdx [role=menuitemradio] .s{flex:none;width:34px;height:26px;border-radius:13px;display:inline-flex;align-items:center;justify-content:center;font:800 12px/1 var(--sans,system-ui);letter-spacing:.5px;border:1.5px solid var(--oro,#B8892B)}"
    + "#cnLangsIdx [aria-checked=true]{background:rgba(184,137,43,.14)}#cnLangsIdx [aria-checked=true] .s{background:var(--oro,#B8892B);color:#fff}#cnLangsIdx [aria-checked=true]::after{content:'✓';margin-left:auto;color:var(--oro,#B8892B);font-weight:800}"
    + "#cnLangsIdx [aria-disabled=true]{opacity:.55;cursor:not-allowed}#cnLangsIdx [aria-disabled=true] small{display:block;font-weight:500;font-size:12px;opacity:.9}"
    + "html[data-theme=dark] #cnLangsIdx ul{background:#152238;color:#e9eef6}html[data-theme=dark] #cnLangsIdx [role=menuitemradio]{color:#e9eef6}"
    + "@media (prefers-color-scheme:dark){html:not([data-theme=light]) #cnLangsIdx ul{background:#152238}html:not([data-theme=light]) #cnLangsIdx [role=menuitemradio]{color:#e9eef6}}"
    // regla 412 (18-12-2026, Germán 13:34: «al seleccionar el icono de idiomas se ve transparente»): en la edición el menú quedaba
    // debajo de «Lo que mueve la aguja hoy» (la fila de botones crea su propia capa y las secciones se pintan después). Con el menú
    // abierto, la cabecera sube por encima del contenido; y en la portada el aviso de idioma se esconde para no tapar «Español».
    + ":is(header,.cabecera,.cab):has(#cnLangs ul:not([hidden])){z-index:9000!important}"
    + "body:has(#cnLangs ul:not([hidden])) .cnl-sug{display:none!important}"
    + "@media (prefers-reduced-motion:reduce){.cn-saltar,#cnLangs .cnl-b{transition:none}}@media print{#cnLangs,.cn-saltar,.cnl-sug{display:none!important}}";

  var GLOBO = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    + '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>';

  function armar() {
    var viejo = document.getElementById("btnIdioma") || document.getElementById("idioma");
    var temprano = document.querySelector("#cnLangs[data-temprano]");   // regla 327 b: el que armó la cabecera se reemplaza por el completo
    if (!viejo || (document.getElementById("cnLangs") && !temprano)) return;
    var st = document.createElement("style"); st.id = "cnLangsCss"; st.textContent = css; document.head.appendChild(st);
    // regla 523: alinea en el mismo reloj los destellos de la secuencia (dorados, plateado e idiomas), aunque aparezcan en momentos distintos
    try {
      var secSync = function () {
        if (!document.getAnimations) return;
        document.getAnimations().forEach(function (a) { if (a.animationName && /^cnSec/.test(a.animationName) && a.startTime !== 0) a.startTime = 0; });
      };
      secSync(); [150, 400, 1000, 2000, 4000, 6000, 10000].forEach(function (t) { setTimeout(secSync, t); });
      document.addEventListener("visibilitychange", function () { if (!document.hidden) setTimeout(secSync, 60); });
    } catch (e) {}
    var caja = document.createElement("div"); caja.id = "cnLangs"; caja.setAttribute("data-no-tr", ""); caja.setAttribute("translate", "no");
    var b = document.createElement("button"); b.type = "button"; b.className = "cnl-b"; b.id = "cnLangsBtn";
    b.setAttribute("aria-haspopup", "menu"); b.setAttribute("aria-expanded", "false"); b.setAttribute("aria-controls", "cnLangsMenu");
    b.setAttribute("aria-keyshortcuts", "Alt+Shift+L");
    var ul = document.createElement("ul"); ul.id = "cnLangsMenu"; ul.setAttribute("role", "menu"); ul.setAttribute("aria-label", ROT); ul.hidden = true;
    L.forEach(function (x) {
      var li = document.createElement("li"); li.setAttribute("role", "none");
      var o = document.createElement("button"); o.type = "button"; o.setAttribute("role", "menuitemradio"); o.setAttribute("lang", x.h);
      o.setAttribute("data-l", x.c); o.tabIndex = -1;
      o.innerHTML = '<span class="s" aria-hidden="true">' + x.s + "</span><span>" + x.n + "</span>";
      o.addEventListener("click", function () { elegir(x.c, true); });
      li.appendChild(o); ul.appendChild(li);
    });
    var pie = document.createElement("li"); pie.setAttribute("role", "none"); pie.className = "cnl-pie"; pie.setAttribute("aria-hidden", "true");
    pie.textContent = "Alt + Shift + L"; ul.appendChild(pie);
    var vivo = document.createElement("div"); vivo.className = "cnl-vivo"; vivo.setAttribute("aria-live", "polite"); vivo.id = "cnLangsVivo";
    caja.appendChild(b); caja.appendChild(ul); caja.appendChild(vivo);
    // los botones EN/ES de antes quedan ocultos (siguen ahí para que el traductor de la edición los encuentre)
    var ocultar = function () { ["btnIdioma", "cnIdioma", "idioma"].forEach(function (i) { var v = document.getElementById(i); if (v && v !== b) { v.hidden = true; v.style.display = "none"; v.setAttribute("aria-hidden", "true"); v.tabIndex = -1; } }); };
    ocultar(); setTimeout(ocultar, 1500);
    if (temprano) { temprano.parentNode.insertBefore(caja, temprano); temprano.remove(); } else viejo.parentNode.insertBefore(caja, viejo);
    // enlace de salto: lo primero que encuentra quien navega con el teclado o un lector de pantalla
    var a = document.createElement("a"); a.href = "#cnLangs"; a.className = "cn-saltar"; a.textContent = SALTO; a.setAttribute("data-no-tr", "");
    a.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); caja.scrollIntoView({ block: "center" }); abrir(true); });
    var primero = function () { if (document.body.firstChild !== a) document.body.insertBefore(a, document.body.firstChild); };
    primero(); window.addEventListener("load", primero); setTimeout(primero, 1500);   // otros módulos agregan cosas al inicio después

    function pintar() {
      var c = actual(), x = por(c);
      [b, document.querySelector("#cnLangsIdx .cnl-ib")].forEach(function (bb) {
        if (!bb) return;
        bb.innerHTML = GLOBO + '<span aria-hidden="true">' + x.s + "</span>";
        bb.setAttribute("aria-label", ROT + ": " + x.n);
        bb.setAttribute("title", ROT);
      });
      Array.prototype.forEach.call(document.querySelectorAll("#cnLangsMenu [role=menuitemradio],#cnLangsIdxMenu [role=menuitemradio]"), function (o) {
        var l = o.getAttribute("data-l"), dis = !hay(l);
        o.setAttribute("aria-checked", String(l === c));
        o.setAttribute("aria-disabled", String(dis));
        var sm = o.querySelector("small");
        if (dis && !sm) { sm = document.createElement("small"); o.lastChild.appendChild(sm); }
        if (sm) sm.textContent = dis ? FALTA[l] : "";
        if (!dis && sm) sm.remove();
      });
    }
    function items() { return Array.prototype.slice.call(ul.querySelectorAll("[role=menuitemradio]")); }
    function abrir(foco) {
      pintar(); ul.hidden = false; b.setAttribute("aria-expanded", "true");
      var it = items(), i = it.findIndex(function (o) { return o.getAttribute("aria-checked") === "true"; });
      if (foco !== false) (it[i >= 0 ? i : 0]).focus();
    }
    function cerrar(volver) { ul.hidden = true; b.setAttribute("aria-expanded", "false"); if (volver) b.focus(); }
    function elegir(c, anunciar, quieto) {
      if (!hay(c)) { vivo.textContent = FALTA[c]; if (anunciar) decir({ di: FALTA[c], h: por(c).h }); return; }
      cerrar(!quieto);   // elegido desde el Índice: el foco se queda en el Índice
      var sg = document.querySelector(".cnl-sug"); if (sg) { sg.remove(); try { localStorage.setItem(NOSUG, "1"); } catch (e) {} }   // ya eligió: la invitación sobra
      if (anunciar) decir(por(c));   // en voz alta, en el idioma elegido
      try { localStorage.setItem(CLAVE, c); } catch (e) {}
      if (c !== actual() && typeof window.__trPoner === "function") window.__trPoner(c);
      setTimeout(function () { pintar(); if (anunciar) vivo.textContent = por(c).ok; }, 0);
    }
    window.__cnElegirIdioma = elegir;   // también lo usa la voz («en português», «auf Deutsch»…)
    b.addEventListener("click", function (e) { e.stopPropagation(); if (ul.hidden) abrir(true); else cerrar(true); });
    b.addEventListener("keydown", function (e) { if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); abrir(true); } });
    ul.addEventListener("keydown", function (e) {
      var it = items(), i = it.indexOf(document.activeElement);
      if (e.key === "ArrowDown") { e.preventDefault(); it[(i + 1) % it.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); it[(i - 1 + it.length) % it.length].focus(); }
      else if (e.key === "Home") { e.preventDefault(); it[0].focus(); }
      else if (e.key === "End") { e.preventDefault(); it[it.length - 1].focus(); }
      else if (e.key === "Escape") { e.preventDefault(); cerrar(true); }
      else if (e.key === "Tab") { cerrar(false); }
      else if (/^[a-zA-Z]$/.test(e.key)) {
        var k = e.key.toLowerCase(), j = it.findIndex(function (o) { return o.textContent.replace(/^[A-Z]{2}/, "").trim().toLowerCase().charAt(0) === k || o.getAttribute("data-l") === k + (k === "e" ? "s" : ""); });
        if (j >= 0) it[j].focus();
      }
    });
    document.addEventListener("click", function (e) { if (!ul.hidden && !caja.contains(e.target)) cerrar(false); });
    document.addEventListener("keydown", function (e) {
      if (e.altKey && e.shiftKey && (e.key === "L" || e.key === "l" || e.code === "KeyL")) { e.preventDefault(); if (ul.hidden) abrir(true); else cerrar(true); }
    });
    document.addEventListener("cofrade-idioma", function () { setTimeout(pintar, 0); });
    // 05-12-2026 (regla 162, Germán 21:49: «En el "Índice" falta el botón para cambiar el idioma»): el botón EN/ES que tenía la
    // cabecera del Índice quedó oculto el 04-12 al llegar este selector; ahora va ahí una copia compacta del selector de 5 idiomas.
    function enIndice() {
      var cab = document.querySelector("#cnMenu .cn-cab-d");
      if (!cab || document.getElementById("cnLangsIdx")) return;
      var w = document.createElement("span"); w.id = "cnLangsIdx"; w.setAttribute("data-no-tr", ""); w.setAttribute("translate", "no");
      var bi = document.createElement("button"); bi.type = "button"; bi.className = "cnl-ib";
      bi.setAttribute("aria-haspopup", "menu"); bi.setAttribute("aria-expanded", "false"); bi.setAttribute("aria-controls", "cnLangsIdxMenu");
      var ui = document.createElement("ul"); ui.id = "cnLangsIdxMenu"; ui.setAttribute("role", "menu"); ui.setAttribute("aria-label", ROT); ui.hidden = true;
      var cerrarI = function (volver) { ui.hidden = true; bi.setAttribute("aria-expanded", "false"); if (volver) bi.focus(); };
      var its = function () { return Array.prototype.slice.call(ui.querySelectorAll("[role=menuitemradio]")); };
      L.forEach(function (x) {
        var li = document.createElement("li"); li.setAttribute("role", "none");
        var o = document.createElement("button"); o.type = "button"; o.setAttribute("role", "menuitemradio"); o.setAttribute("lang", x.h);
        o.setAttribute("data-l", x.c); o.tabIndex = -1;
        o.innerHTML = '<span class="s" aria-hidden="true">' + x.s + "</span><span>" + x.n + "</span>";
        o.addEventListener("click", function (e) { e.stopPropagation(); if (hay(x.c)) cerrarI(true); elegir(x.c, true, true); });
        li.appendChild(o); ui.appendChild(li);
      });
      w.appendChild(bi); w.appendChild(ui);
      cab.insertBefore(w, cab.querySelector(".cn-x"));
      bi.addEventListener("click", function (e) {
        e.stopPropagation();
        if (!ui.hidden) return cerrarI(true);
        pintar(); ui.hidden = false; bi.setAttribute("aria-expanded", "true");
        var it = its(), i = it.findIndex(function (o) { return o.getAttribute("aria-checked") === "true"; }); (it[i >= 0 ? i : 0]).focus();
      });
      w.addEventListener("keydown", function (e) {
        if (ui.hidden) return;
        var it = its(), i = it.indexOf(document.activeElement);
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); cerrarI(true); }   // Esc cierra la lista, no el Índice
        else if (e.key === "ArrowDown") { e.preventDefault(); it[(i + 1) % it.length].focus(); }
        else if (e.key === "ArrowUp") { e.preventDefault(); it[(i - 1 + it.length) % it.length].focus(); }
        else if (e.key === "Tab") cerrarI(false);
      }, true);
      document.addEventListener("click", function (e) { if (!ui.hidden && !w.contains(e.target)) cerrarI(false); });
    }
    enIndice(); setTimeout(enIndice, 1500);
    pintar();
    // 05-12-2026 (regla 165): «?l=fr» abre la edición en ese idioma (enlaces para compartir y el Auditor visual diario, que revisa los 5)
    function deUrl() { var m = /[?&]l=(es|en|pt|fr|de)(?:&|$)/.exec(location.search); if (m && m[1] !== actual() && hay(m[1])) elegir(m[1], false, true); }
    deUrl(); window.addEventListener("load", function () { setTimeout(deUrl, 300); });
    disponibles(function () { pintar(); sugerir(); deUrl(); });
    sugerir();
  }

  // invitación en el idioma del navegador (una sola vez por equipo, nunca si ya eligió)
  function sugerir() {
    var guardado = null, vista = null;
    try { guardado = localStorage.getItem(CLAVE); vista = localStorage.getItem(NOSUG); } catch (e) {}
    if (guardado || vista || document.querySelector(".cnl-sug")) return;
    if (String(document.documentElement.lang || "es").slice(0, 2) !== "es") return;   // regla 588: la página ya viene en su idioma (/en/chile-today...)
    var nav = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "es"]).map(function (x) { return String(x).slice(0, 2).toLowerCase(); });
    var c = nav[0];
    if (!c || c === "es" || !por(c) || por(c).c !== c || !hay(c)) return;
    var x = por(c), d = document.createElement("div");
    d.className = "cnl-sug"; d.setAttribute("role", "region"); d.setAttribute("aria-label", x.sug); d.setAttribute("lang", x.h); d.setAttribute("data-no-tr", "");
    d.innerHTML = '<span aria-live="polite">' + x.sug + '</span><button type="button" class="si">' + x.si + '</button><button type="button" class="no">' + x.no + "</button>";
    var fin = function () { try { localStorage.setItem(NOSUG, "1"); } catch (e) {} d.remove(); };
    d.querySelector(".si").addEventListener("click", function () { fin(); window.__cnElegirIdioma(c, true); });
    d.querySelector(".no").addEventListener("click", fin);
    document.body.appendChild(d);
  }

  // Textos que agrega el propio sitio en dos idiomas (<span class="cn-es">…</span><span class="cn-en">…</span>): en portugués, francés y
  // alemán se reemplaza el texto en español por el del diccionario del sitio (/i18n/sitio/<idioma>.json). Las cifras se sacan antes de
  // buscar ({1}, {2}…) y se devuelven después, así un conteo que cambia cada día igual se traduce. Al volver, se repone el original.
  var BILD = {}, NUM = /\d+(?:[.,]\d+)*/g;
  function bilCargar(l, listo) {
    if (BILD[l]) return listo();
    if (!window.fetch) return;
    fetch("/i18n/sitio/" + l + ".json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j && typeof j === "object") { BILD[l] = j; listo(); } }).catch(function () {});
  }
  function bil() {
    var l = actual(), otro = l === "pt" || l === "fr" || l === "de";
    var hacer = function () {
      var D = BILD[l] || {};
      [].forEach.call(document.querySelectorAll(".cn-es"), function (e) {
        if (e.__cnEs === undefined) { if (!otro) return; e.__cnEs = e.innerHTML; }
        if (!otro) { e.innerHTML = e.__cnEs; return; }
        var nums = [], k = e.__cnEs.replace(/\s+/g, " ").trim().replace(NUM, function (x) { nums.push(x); return "{" + nums.length + "}"; });
        var t = D[k];
        e.innerHTML = t ? t.replace(/\{(\d+)\}/g, function (x, i) { return nums[+i - 1] !== undefined ? nums[+i - 1] : x; }) : e.__cnEs;
        e.setAttribute("lang", t ? por(l).h : "es");
      });
    };
    if (otro) bilCargar(l, hacer); else hacer();
  }
  document.addEventListener("cofrade-idioma", function () { [0, 800, 3000].forEach(function (t) { setTimeout(bil, t); }); });
  setTimeout(bil, 1200);

  // Regla 482 (21-12-2026, Germán 11:22: «el índice quedó mezclado... que no hayan cambios parciales»): temas del Índice que el sitio
  // agrega después de armar el diccionario de la edición (su número cambia cada día, por eso el diccionario no los reconoce). Se cambia
  // solo el texto del tema, se recuerda el español y se repone al volver.
  var IDX = {
    "Juegos": { en: "Games", pt: "Jogos", fr: "Jeux", de: "Spiele" },
    // Regla 646 (27-12-2026, Germán: «Corregir las 2 traducciones a inglés... aplicarlas en las respectivas secciones y en el Indice»)
    "Tendencias y Datos": { en: "Trends & Tips", pt: "Tendências & Dicas", fr: "Tendances & Astuces", de: "Trends & Tipps" },
    "¡Sé-tantos! Felices y Plenos": { en: "Counting Age! Happy & Full", pt: "A Idade Conta! Felizes & Plenos", fr: "L\u2019âge compte\u202f! Heureux & Comblés", de: "Alter zählt! Glücklich & Erfüllt" },
    "Tu Comuna Hoy": { en: "Your town today", pt: "Sua comuna hoje", fr: "Votre commune aujourd\u2019hui", de: "Ihre Gemeinde heute" },
    "Congreso: votaciones del mes": { en: "Congress: votes of the month", pt: "Congresso: votações do mês", fr: "Congrès : votes du mois", de: "Kongress: Abstimmungen des Monats" },
    "Onomástico": { en: "Name days", pt: "Onomástico", fr: "Fête du jour", de: "Namenstag" },
    "Ferias, eventos y concursos": { en: "Fairs, events and contests", pt: "Feiras, eventos e concursos", fr: "Salons, événements et concours", de: "Messen, Veranstaltungen und Wettbewerbe" }
  };
  var IDXT = {}; for (var kx in IDX) for (var lx in IDX[kx]) IDXT[IDX[kx][lx]] = kx;   // traducción → español (por si el tema nace ya traducido)
  function indice5() {
    var m = document.getElementById("cnMenu"); if (!m) return;
    var l = actual(), w = document.createTreeWalker(m, NodeFilter.SHOW_TEXT), n, lista = [];
    while ((n = w.nextNode())) lista.push(n);
    lista.forEach(function (x) {
      if (x.parentElement && x.parentElement.closest("#cnLangsIdx,.cn-preg,script,style")) return;
      var t = x.nodeValue.trim(), es = x.__cnIdxEs || (IDX[t] ? t : IDXT[t]);
      if (!es || !IDX[es]) return;
      x.__cnIdxEs = es;
      var v = l === "es" ? es : (IDX[es][l] || es), pre = x.nodeValue.match(/^\s*/)[0], pos = x.nodeValue.match(/\s*$/)[0];
      if (x.nodeValue !== pre + v + pos) x.nodeValue = pre + v + pos;
    });
  }
  document.addEventListener("cofrade-idioma", function () { [0, 300, 1200, 3000].forEach(function (t) { setTimeout(indice5, t); }); });
  document.addEventListener("cofrade-idioma-listo", function () { setTimeout(indice5, 50); });
  window.__cnIndice5 = indice5;

  if (document.readyState === "loading" && !window.__cnContenido) document.addEventListener("DOMContentLoaded", armar); else armar();   // regla 469
})();
