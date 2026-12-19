// 18-12-2026 · Regla 416 · Aviso flotante durante el podcast (Germán, 21:23 a 22:14, piloto aprobado: «súbelo al tiro, publícalo»).
// Solo para el Patrocinador Principal (UF 25) y los Patrocinadores de Sección (UF 7). Mientras suena el podcast y la pantalla está
// encendida, cada 2 minutos de escucha hay una pausa publicitaria: 8 segundos el aviso de una sección (al azar, sin repetir la misma dos
// veces seguidas) e inmediatamente 8 segundos el del Patrocinador Principal; luego se desvanece. Todo el aviso va en el idioma en que se
// escucha el podcast y, en el libro, el botón de ese idioma va en rojo. Pie en una línea: «Auspiciador sección: <nombre en blanco>».
// Mientras no haya Patrocinador Principal sale el aviso «Cupo disponible» con «Publica tu marca» (lleva a /auspicia#principal).
// La cruz cierra la pausa completa; con el dedo o el mouse encima el aviso se queda quieto. Mide vistas, clics y cierres (flot_v_, flot_c_,
// flot_x_) para el informe mensual de cada auspiciador.
(function () {
  var W = window, D = document;
  if (W.__cnFlot) return; W.__cnFlot = 1;
  var CADA = 120, DURA = 8;   // 18-12-2026 22:35 (Germán): 8 segundos cada aviso
  if (/[?&]flot=prueba\b/.test(location.search)) CADA = 15;   // para revisar en vivo sin esperar 2 minutos
  var IMG = function (id) { return 'https://lh3.googleusercontent.com/d/' + id; };
  var RESP = function (id) { return 'https://drive.google.com/thumbnail?id=' + id + '&sz=w400'; };
  var HOT = { es: 'https://go.hotmart.com/V106832007C', en: 'https://go.hotmart.com/S106833653F', pt: 'https://go.hotmart.com/L106834288T', fr: 'https://go.hotmart.com/J106962782I', de: 'https://go.hotmart.com/Y106962747R' };
  var TX = {
    es: { cerrar: 'Cerrar el aviso', aus: 'Auspiciador sección:',
      libro: { etq: 'Libro de Lex &amp; Co.', tit: '100 Historias de Éxito tras la Adversidad', baj: 'Cómpralo en Hotmart, en el idioma que prefieras:', alt: 'Portada del libro 100 Historias de Éxito tras la Adversidad', sec: 'Chilenos que triunfan en el mundo',
        idi: { es: 'Español', en: 'Inglés', pt: 'Portugués', fr: 'Francés', de: 'Alemán' } },
      caddie: { etq: 'Diseñada en Chile · Gratis', tit: 'Caddie Golf: la app de golf más completa del mundo', baj: 'Te recomienda el palo con tus distancias reales, el viento y el clima.', b1: 'Jugar gratis en la app', b2: 'Visitar Caddie Golf', sec: 'Deportes' },
      principal: { etq: 'Patrocinador Principal · Cupo disponible', tit: 'Este espacio puede ser de tu marca', baj: 'Sale en todas las pausas del podcast, cada 2 minutos, y en la cabecera de cada edición.', b: 'Publica tu marca', marca: 'Tu<br>marca<br>aquí', pie: 'Patrocinador Principal de Cofrade News' } },
    en: { cerrar: 'Close the ad', aus: 'Section sponsor:',
      libro: { etq: 'A book by Lex &amp; Co.', tit: '100 Stories of Success After Adversity', baj: 'Buy it on Hotmart in the language you prefer:', alt: 'Cover of the book 100 Stories of Success After Adversity', sec: 'Chileans Who Triumph Abroad',
        idi: { es: 'Spanish', en: 'English', pt: 'Portuguese', fr: 'French', de: 'German' } },
      caddie: { etq: 'Designed in Chile · Free', tit: 'Caddie Golf: the most complete golf app in the world', baj: 'It recommends your club using your real distances, the wind and the weather.', b1: 'Play free in the app', b2: 'Visit Caddie Golf', sec: 'Sports' },
      principal: { etq: 'Main Sponsor · Spot available', tit: 'This space can belong to your brand', baj: 'It appears in every podcast break, every 2 minutes, and at the top of every edition.', b: 'Publish your brand', marca: 'Your<br>brand<br>here', pie: 'Main Sponsor of Cofrade News' } }
  };
  var TAPA = { es: '127u4taDp2idZ_rQRvTNvZyjMPr4ZB8HD', en: '1a8_UqxNuzkBkv48fh5AzzIJwUZukEnuu' };
  var SECCIONES = ['libro', 'caddie'];   // Patrocinadores de Sección con aviso flotante
  var img = function (id, alt, cls) { return '<img' + (cls ? ' class="' + cls + '"' : '') + ' src="' + IMG(id) + '" data-r="' + RESP(id) + '" alt="' + alt + '" referrerpolicy="no-referrer" onerror="if(this.dataset.r&&this.src!==this.dataset.r){this.src=this.dataset.r}else{this.style.visibility=\'hidden\'}">'; };
  var a = function (h, txt, cls, id) { return '<a' + (cls ? ' class="' + cls + '"' : '') + ' href="' + h + '" target="_blank" rel="noopener" data-flot="' + id + '">' + txt + '</a>'; };
  function aviso(id, l) {
    var x = TX[l], y = x[id], h;
    if (id === 'libro') h = '<div class="cf-c">' + img(TAPA[l] || TAPA.es, y.alt, 'cf-tapa') + '<div><div class="cf-e">' + y.etq + '</div><div class="cf-t">' + y.tit + '</div><p class="cf-b">' + y.baj + '</p><div class="cf-libros">' +
      ['es', 'en', 'pt', 'fr', 'de'].map(function (k) { return a(HOT[k], y.idi[k], k === l ? 'oye' : '', id); }).join('') + '</div></div></div><div class="cf-p">' + x.aus + ' <b>' + y.sec + '</b></div>';
    else if (id === 'caddie') h = '<div class="cf-c">' + img('1dyBZ2tjuIzgDEUiWFC_w9DxDGIFGj98q', 'Caddie Golf', 'cf-logo') + '<div><div class="cf-e">' + y.etq + '</div><div class="cf-t">' + y.tit + '</div><p class="cf-b">' + y.baj + '</p><div class="cf-dos">' +
      a('https://app.caddiegolf.cl/?utm_source=cofrade-news&amp;utm_medium=podcast&amp;utm_campaign=flotante', y.b1, 'cf-cta', id) + a('https://www.caddiegolf.cl/?utm_source=cofrade-news&amp;utm_medium=podcast&amp;utm_campaign=flotante', y.b2, 'cf-cta cf-sec', id) + '</div></div></div><div class="cf-p">' + x.aus + ' <b>' + y.sec + '</b></div>';
    else h = '<div class="cf-c"><div class="cf-marca">' + y.marca + '</div><div><div class="cf-e">' + y.etq + '</div><div class="cf-t">' + y.tit + '</div><p class="cf-b">' + y.baj + '</p><div class="cf-dos">' + a('/auspicia#principal', y.b, 'cf-cta', id) + '</div></div></div><div class="cf-p">◆ ' + y.pie + '</div>';
    return '<div class="cf-tarj"><button type="button" class="cf-x" aria-label="' + x.cerrar + '"><span>×</span></button>' + h + '<div class="cf-tiempo"><i></i></div></div>';
  }
  var st = D.createElement('style');
  st.textContent = '#cnFlot{position:fixed;left:50%;bottom:calc(96px + env(safe-area-inset-bottom));z-index:2147483200;width:min(440px,calc(100vw - 24px));transform:translate(-50%,24px);opacity:0;pointer-events:none;transition:opacity .32s ease-out,transform .32s cubic-bezier(.2,.8,.2,1);font-family:var(--sans,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif);line-height:1.5;text-align:left}'
    + '#cnFlot.ver{opacity:1;transform:translate(-50%,0);pointer-events:auto}#cnFlot[hidden]{display:none}'
    + '@media (min-width:900px){#cnFlot{left:auto;right:24px;transform:translateY(24px)}#cnFlot.ver{transform:none}}'
    + '@media (prefers-reduced-motion:reduce){#cnFlot{transition:opacity .2s linear;transform:translate(-50%,0)}}'
    + '#cnFlot .cf-tarj{position:relative;border-radius:16px;overflow:hidden;box-shadow:0 18px 44px rgba(11,31,58,.32),0 2px 6px rgba(0,0,0,.12)}'
    + '#cnFlot .cf-x{position:absolute;top:4px;right:4px;width:44px;height:44px;border:0;background:transparent;display:grid;place-items:center;z-index:2;padding:0;cursor:pointer}'
    + '#cnFlot .cf-x span{width:28px;height:28px;border-radius:50%;background:rgba(0,0,0,.45);color:#fff;font-size:18px;line-height:28px;text-align:center}'
    + '#cnFlot .cf-x:focus-visible span{outline:3px solid #C9A14A;outline-offset:2px}'
    + '#cnFlot .cf-c{display:flex;gap:14px;padding:14px 52px 12px 14px;align-items:center}'
    + '#cnFlot .cf-e{font-size:11px;letter-spacing:.8px;text-transform:uppercase;opacity:.85;margin-bottom:6px}'
    + '#cnFlot .cf-t{font-family:var(--serif,Georgia,serif);font-size:18px;font-weight:700;line-height:1.2;margin:2px 0 6px}'
    + '#cnFlot .cf-b{font-size:13.5px;line-height:1.35;margin:0 0 8px}'
    + '#cnFlot a{text-decoration:none}#cnFlot .cf-dos{display:grid;grid-template-columns:1fr;gap:6px}'
    + '#cnFlot .cf-cta{display:flex;align-items:center;justify-content:center;text-align:center;min-height:36px;padding:0 12px;border-radius:999px;font-size:13px;font-weight:600}'
    + '#cnFlot .cf-libros{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}'
    + '#cnFlot .cf-libros a{display:flex;align-items:center;justify-content:center;min-height:36px;padding:0 2px;border-radius:999px;font-size:11.5px;font-weight:600;border:1.5px solid #D2443C;background:transparent;color:#fff}'
    + '#cnFlot .cf-libros a.oye{background:#D2443C}#cnFlot a:focus-visible{outline:3px solid #fff;outline-offset:1px}'
    + '#cnFlot .cf-p{padding:9px 12px;font-size:12.5px;font-weight:600;letter-spacing:-.1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#cnFlot .cf-p b{color:#fff;font-weight:700}'
    + '#cnFlot .cf-tiempo{height:3px}#cnFlot .cf-tiempo i{display:block;height:100%;width:100%;transform-origin:left;transform:scaleX(1)}'
    + '#cnFlot.libro .cf-tarj{background:#2A2A2C;color:#fff}#cnFlot.libro .cf-tapa{width:82px;height:123px;border-radius:4px;flex:none;object-fit:cover;box-shadow:0 6px 16px rgba(0,0,0,.4)}'
    + '#cnFlot.libro .cf-e{color:#F08A84}#cnFlot.libro .cf-p{background:#1E1E20;color:#F5D7D4}#cnFlot.libro .cf-tiempo i{background:#D2443C}'
    + '#cnFlot.caddie .cf-tarj{background:#0F3B2E;color:#fff}#cnFlot.caddie .cf-logo{width:72px;height:72px;border-radius:16px;flex:none;object-fit:cover;background:#fff}'
    + '#cnFlot.caddie .cf-e{color:#A9E3C3}#cnFlot.caddie .cf-cta{background:#3DD68C;color:#0B2A20}#cnFlot.caddie .cf-cta.cf-sec{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.5)}'
    + '#cnFlot.caddie .cf-p{background:#0A2B21;color:#CFF2DF}#cnFlot.caddie .cf-tiempo i{background:#3DD68C}'
    + '#cnFlot.principal .cf-tarj{background:linear-gradient(180deg,#0B1F3A,#13294B);color:#fff;border:2px solid #C9A14A}'
    + '#cnFlot.principal .cf-marca{width:72px;height:72px;border-radius:14px;flex:none;border:2px dashed #C9A14A;display:grid;place-items:center;color:#C9A14A;font-family:var(--serif,Georgia,serif);font-size:13px;text-align:center;line-height:1.1}'
    + '#cnFlot.principal .cf-e{color:#C9A14A}#cnFlot.principal .cf-cta{background:#C9A14A;color:#0B1F3A}#cnFlot.principal .cf-p{background:#081629;color:#C9A14A}#cnFlot.principal .cf-tiempo i{background:#C9A14A}'
    + '@media (max-width:380px){#cnFlot .cf-c{gap:10px}#cnFlot.libro .cf-tapa{width:66px;height:99px}#cnFlot .cf-t{font-size:16.5px}}';
  D.head.appendChild(st);
  var flota = null, escucha = 0, desde = 0, ultima = null, visible = false, quieto = false, restante = 0, cola = [], actual = '';
  function ev(n) { try { if (W.cnEv) W.cnEv(n); } catch (e) { /* sin métrica */ } }
  function caja() {
    if (flota) return flota;
    flota = D.createElement('div'); flota.id = 'cnFlot'; flota.setAttribute('role', 'complementary'); flota.setAttribute('aria-hidden', 'true');
    flota.setAttribute('translate', 'no'); flota.setAttribute('data-no-tr', ''); flota.setAttribute('data-no-resto', '');
    flota.addEventListener('pointerenter', function () { if (visible) { quieto = true; barra(); } });
    flota.addEventListener('pointerleave', function () { if (visible) { quieto = false; barra(); } });
    flota.addEventListener('focusin', function () { if (visible) { quieto = true; barra(); } });
    flota.addEventListener('focusout', function () { if (visible) { quieto = false; barra(); } });
    flota.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('a[data-flot],.cf-x') : null; if (!t) return;
      if (t.classList.contains('cf-x')) { ev('flot_x_' + actual); cola = []; ocultar(); } else ev('flot_c_' + actual);
    });
    D.body.appendChild(flota); return flota;
  }
  function audioPod() { return D.querySelector('audio[data-cn-pod]'); }
  function idioma() { var au = audioPod(), l = au && au.getAttribute('data-l'); if (!l) l = /^es/i.test(D.documentElement.lang || 'es') ? 'es' : 'en'; return TX[l] ? l : (l === 'es' ? 'es' : 'en'); }
  function suena() { var au = audioPod(); return !!(au && !au.paused && !au.ended && au.currentTime > 0); }
  function calza() { var p = flota.querySelector('.cf-p'); if (!p) return; for (var s = 12.5; s > 10.5 && p.scrollWidth > p.clientWidth; s -= 0.25) p.style.fontSize = s + 'px'; }
  function barra() { var i = flota && flota.querySelector('.cf-tiempo i'); if (!i) return; i.style.transition = 'none'; i.style.transform = 'scaleX(' + (restante / DURA) + ')'; void i.offsetWidth; i.style.transition = quieto ? 'none' : 'transform ' + restante + 's linear'; if (!quieto) i.style.transform = 'scaleX(0)'; }
  function pintar(id) {
    var l = idioma(); caja(); actual = id;
    flota.className = id; flota.setAttribute('lang', l); flota.setAttribute('aria-label', l === 'es' ? 'Aviso de un patrocinador' : 'Sponsor message');
    flota.innerHTML = aviso(id, l); calza(); void flota.offsetWidth;
    flota.classList.add('ver'); flota.setAttribute('aria-hidden', 'false'); visible = true; quieto = false; restante = DURA; barra(); ev('flot_v_' + id);
  }
  function seccion() { var b = SECCIONES.filter(function (x) { return x !== ultima; }); if (!b.length) b = SECCIONES; var x = b[Math.floor(Math.random() * b.length)]; ultima = x; return x; }
  function ocultar() { if (!flota || !visible) return; visible = false; flota.classList.remove('ver'); flota.setAttribute('aria-hidden', 'true'); }
  function siguiente() { if (cola.length) { var id = cola.shift(); ocultar(); setTimeout(function () { if (suena()) pintar(id); else cola = []; }, 260); } else { cola = []; ocultar(); } }
  setInterval(function () {
    if (D.visibilityState !== 'visible' || !suena()) { if (visible) { cola = []; ocultar(); } return; }
    escucha += 1;
    if (visible) { if (!quieto) { restante -= 1; if (restante <= 0) siguiente(); } return; }
    if (cola.length) return;
    if (escucha - desde >= CADA) { desde = escucha; cola = [seccion(), 'principal']; pintar(cola.shift()); }
  }, 1000);
  D.addEventListener('keydown', function (e) { if (e.key === 'Escape' && visible) { cola = []; ocultar(); } });
  W.__cnFlotPrueba = { aviso: aviso, pausa: function () { cola = [seccion(), 'principal']; pintar(cola.shift()); } };
})();
