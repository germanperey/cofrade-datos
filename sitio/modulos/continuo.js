// 15-12-2026 · Regla 364 (Germán, 06:30 y 06:33): «cuando un usuario se cambia de página... si la "Radio" está abierta funcionando no
// debería cerrarse el reproductor, porque estamos navegando dentro de cofrad.es» y «si el usuario tiene abierto el "Podcast" debiese ser
// exactamente lo mismo, agregando un icono flotante... desde donde el usuario puede cerrar esa aplicación o regresar». Germán eligió
// «Sin cortes» (06:40): al cambiar de página el navegador borra la anterior y con ella el audio, así que mientras algo suena la página que
// suena se queda viva y la nueva se muestra encima, en un marco a pantalla completa de cofrad.es (la dirección de arriba cambia igual y
// «Atrás» funciona). La radio sigue con su propia barra; el podcast, el resumen o la lectura en voz, con la cápsula flotante (pausar,
// volver a la página que suena para cambiar de programa, o cerrar). Sitios ajenos: pestaña nueva. Si una página no se deja mostrar en el
// marco, se abre normal (el audio se corta solo en ese caso).
(function () {
  var W = window, D = document, R = D.documentElement;
  if (W.__cnCont) return;
  var marco = false;
  try { marco = W.top !== W; } catch (e) { marco = true; }
  if (marco) return;   // dentro del marco manda la página de arriba
  var PUBLICADO = false;
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { return null; } }
  if (/[?&]v=continuo0\b/.test(location.search)) ls("cn-continuo", null); else if (/[?&]v=continuo\b/.test(location.search)) ls("cn-continuo", "1");
  if (!PUBLICADO && ls("cn-continuo") !== "1") return;
  var C = W.__cnCont = {};
  function en() { return /^en/i.test(R.lang || ""); }
  function tx(es, ing) { return en() ? ing : es; }

  // 1. todo audio que suena en esta página (también los creados con new Audio(), que no están en la página)
  var MED = [], ult = null, F = null, B = null, orig = "", tit0 = "", ultUrl = "", oculta = false;
  var P = W.HTMLMediaElement && HTMLMediaElement.prototype, op = P && P.play;
  if (op) P.play = function () {
    var a = this;
    if (MED.indexOf(a) < 0) { MED.push(a); ["play", "pause", "ended", "emptied"].forEach(function (n) { a.addEventListener(n, function () { setTimeout(pinta, 0); }); }); }
    if (!a.muted) { ult = a; oculta = false; }
    var r = op.apply(a, arguments); setTimeout(pinta, 0); return r;
  };
  function radio() { try { var s = W.cnRadio && W.cnRadio.estado(); return s && s.abierto ? s : null; } catch (e) { return null; } }
  function esRadio(a) { return !!(a && a.__cnRadio); }   // el audio de la radio lo marca el reproductor (modulos/radios.js)
  function voz() { try { return W.speechSynthesis && speechSynthesis.speaking; } catch (e) { return false; } }
  function sonando() {
    var r = radio(); if (r && (r.on || r.est === "con")) return true;
    for (var i = 0; i < MED.length; i++) { var a = MED[i]; if (!a.paused && !a.ended && !a.muted) return true; }
    return voz() && !speechSynthesis.paused;
  }
  function callar() {   // algo empezó a sonar dentro del marco: lo de arriba se calla para no oír dos cosas
    try { if (W.cnRadio) W.cnRadio.pausar(); } catch (e) {}
    MED.forEach(function (a) { try { if (!a.paused) a.pause(); } catch (e) {} });
    try { if (voz()) speechSynthesis.cancel(); } catch (e) {}
    oculta = true; pinta();
  }

  var st = D.createElement("style");
  st.textContent = "#cnCont{position:fixed;inset:0;width:100%;height:100%;border:0;margin:0;padding:0;z-index:2147483000;background:var(--fondo,#FAF7F0);display:block}"
    + "html.cn-cont,html.cn-cont body{overflow:hidden!important}html.cn-cont #cnRadio{z-index:2147483100!important}"
    + ".cns{position:fixed;z-index:2147483100;left:50%;bottom:max(12px,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(520px,calc(100% - 20px));box-sizing:border-box;display:flex;align-items:center;gap:8px;padding:7px 7px 7px 14px;border-radius:22px;color:#fff;background:rgba(11,31,58,.86);-webkit-backdrop-filter:blur(16px) saturate(1.4);backdrop-filter:blur(16px) saturate(1.4);border:1px solid rgba(217,174,82,.65);box-shadow:0 18px 40px -12px rgba(4,12,26,.55),0 2px 8px rgba(4,12,26,.25);font-family:var(--sans,system-ui,-apple-system,'Segoe UI',sans-serif);animation:cns-in .24s cubic-bezier(.2,.8,.2,1)}"
    + ".cns[hidden]{display:none}@keyframes cns-in{from{opacity:0;transform:translate(-50%,14px)}to{opacity:1;transform:translate(-50%,0)}}"
    + ".cns button{flex:none;display:inline-flex;align-items:center;justify-content:center;gap:6px;margin:0;padding:0;border:0;cursor:pointer;font:inherit;-webkit-tap-highlight-color:transparent}.cns button:focus-visible{outline:3px solid #F2D48C;outline-offset:2px}"
    + ".cns-pp{width:48px;height:48px;border-radius:50%;background:#D9AE52;color:#1A1406;box-shadow:0 6px 16px -6px rgba(217,174,82,.9);transition:transform .16s cubic-bezier(.2,.8,.2,1)}.cns-pp:active{transform:scale(.94)}.cns-pp svg{width:22px;height:22px;display:block}"
    + ".cns .cns-v{height:40px;padding:0 14px 0 10px;border-radius:999px;background:rgba(255,255,255,.1);border:1px solid rgba(217,174,82,.55);color:#FFFDF8;font-weight:600;font-size:14px}.cns-v svg{width:18px;height:18px;color:#F2D48C}"
    + ".cns-x{width:40px;height:40px;border-radius:50%;background:transparent;color:#C9D3E3}.cns-x svg{width:20px;height:20px}.cns .cns-x:hover,.cns .cns-v:hover{background:rgba(255,255,255,.18)}"
    + ".cns-info{flex:1;min-width:0;display:grid;gap:2px}.cns-k{font-weight:700;font-size:11px;line-height:1.2;letter-spacing:.12em;text-transform:uppercase;color:#F2D48C;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    + ".cns-t{font:600 16px/1.2 var(--display,Georgia,serif);color:#FFFDF8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    + ".cns-eq{flex:none;display:inline-flex;align-items:flex-end;gap:3px;height:18px;width:18px}.cns-eq i{flex:1;height:30%;border-radius:1px;background:#D9AE52;animation:cns-eq 1s ease-in-out infinite}.cns-eq i:nth-child(2){animation-delay:-.35s}.cns-eq i:nth-child(3){animation-delay:-.7s}"
    + ".cns[data-est=pau] .cns-eq i{animation:none}@keyframes cns-eq{0%,100%{height:25%}50%{height:100%}}"
    + "@media (max-width:420px){.cns .cns-v span{display:none}.cns .cns-v{width:40px;padding:0}.cns{gap:5px;padding-left:10px}.cns-t{font-size:15px}}"
    + "@media (prefers-reduced-motion:reduce){.cns,.cns-pp{animation:none;transition:none}.cns-eq i{animation:none;height:60%}}@media print{.cns{display:none!important}}";
  (D.head || R).appendChild(st);
  // 2. el marco
  var CSS_IN = "html.cn-cont-in #cnFab,html.cn-cont-in #cnSubir,html.cn-cont-in .cnr-fab,html.cn-cont-in #cnRadioFab,html.cn-cont-in .cn-voz-dock{translate:0 calc(-1 * var(--cn-conth,70px) - 10px)}"
    + "html.cn-cont-in body{padding-bottom:calc(var(--cn-conth,70px) + 24px)}";
  function interno(href, base) {
    var u; try { u = new URL(href, base || location.href); } catch (e) { return null; }
    if (!/^https?:$/.test(u.protocol) || u.origin !== location.origin) return null;
    if (/\.(pdf|png|jpe?g|webp|gif|svg|ico|mp3|mp4|webm|zip|json|xml|txt|csv|ics|js|css)$/i.test(u.pathname)) return null;
    if (/^\/(ir|api)\//.test(u.pathname)) return null;
    return u;
  }
  W.addEventListener("click", function (e) {
    if (F || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest("a[href]"); if (!a || a.hasAttribute("download")) return;
    if (a.target && a.target !== "_self" && a.target !== "_top") return;
    var u = interno(a.getAttribute("href")); if (!u) return;
    if (u.pathname === location.pathname && u.search === location.search) return;   // salto dentro de la misma página
    if (!sonando()) return;
    e.preventDefault(); orig = location.href; tit0 = D.title; abrir(u.href, true);
  });
  function abrir(url, nueva) {
    orig = orig || location.href; tit0 = tit0 || D.title; ultUrl = url;
    if (nueva) { try { history.pushState({ cnCont: url }, "", url); } catch (e) {} }
    if (!F) {
      F = D.createElement("iframe"); F.id = "cnCont"; F.setAttribute("allow", "autoplay; microphone; fullscreen; clipboard-write; web-share");
      F.title = "Cofrade News"; F.addEventListener("load", cargo); F.src = url; D.body.appendChild(F); R.classList.add("cn-cont");
      try { W.cnEv && W.cnEv("continuo_abrir"); } catch (e) {}
    } else { try { F.contentWindow.location.href = url; } catch (e) { F.src = url; } }
    pinta();
  }
  function cerrar() {
    if (!F) return; F.remove(); F = null; R.classList.remove("cn-cont");
    if (tit0) D.title = tit0; pinta();
  }
  function sinc() {
    try {
      var w = F.contentWindow, l = w.location, url = l.pathname + l.search + l.hash;
      if (location.pathname + location.search + location.hash !== url) history.replaceState({ cnCont: l.href }, "", url);
      if (w.document.title) D.title = w.document.title;
    } catch (e) {}
  }
  function cargo() {
    if (!F) return;
    var w, d, l;
    try { w = F.contentWindow; d = w.document; l = w.location.href; } catch (e) { location.href = ultUrl || F.src; return; }   // no se deja mostrar en el marco
    if (!l || l === "about:blank") return;
    if (new URL(l).origin !== location.origin) { location.href = l; return; }
    sinc();
    try { w.addEventListener("hashchange", sinc); w.addEventListener("popstate", sinc); } catch (e) {}
    try {
      d.addEventListener("click", function (e) {
        if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
        var u; try { u = new URL(a.getAttribute("href"), w.location.href); } catch (_) { return; }
        if (!/^https?:$/.test(u.protocol)) return;
        var t = a.target || "";
        if (u.origin !== location.origin) { if (!t || t === "_self" || t === "_top" || t === "_parent") { e.preventDefault(); W.open(u.href, "_blank", "noopener"); } return; }
        ultUrl = u.href;
        if (t === "_top" || t === "_parent") { e.preventDefault(); w.location.href = u.href; }
      });
    } catch (e) {}
    try { var ip = w.HTMLMediaElement.prototype, iop = ip.play; if (!ip.__cnCont) { ip.__cnCont = 1; ip.play = function () { if (!this.muted) callar(); return iop.apply(this, arguments); }; } } catch (e) {}
    try { var s = d.createElement("style"); s.textContent = CSS_IN; (d.head || d.documentElement).appendChild(s); } catch (e) {}
    alto();
  }
  W.addEventListener("popstate", function (e) {
    var s = e.state;
    if (s && s.cnCont) { if (!F) abrir(s.cnCont, false); return; }
    if (F) cerrar();
  });

  // 3. la cápsula flotante (podcast, resumen, lectura en voz); la radio usa su propia barra, que queda por encima del marco
  var IC = {
    pa: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/><rect x="13.5" y="5" width="4" height="14" rx="1.2" fill="currentColor"/></svg>',
    pl: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z" fill="currentColor"/></svg>',
    vu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/></svg>',
    x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'
  };
  function capsula() {
    if (B) return B;
    B = D.createElement("div"); B.id = "cnSigue"; B.className = "cns"; B.hidden = true; B.setAttribute("role", "region"); B.setAttribute("data-no-tr", ""); B.setAttribute("translate", "no");
    B.innerHTML = '<span class="cns-eq" aria-hidden="true"><i></i><i></i><i></i></span><span class="cns-info"><span class="cns-k"></span><span class="cns-t"></span></span>'
      + '<button type="button" class="cns-pp" data-a="pp"></button><button type="button" class="cns-v" data-a="volver">' + IC.vu + '<span></span></button><button type="button" class="cns-x" data-a="x">' + IC.x + "</button>";
    B.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("button[data-a]"); if (!b) return; var q = b.getAttribute("data-a");
      if (q === "pp") {
        if (ult) { if (ult.paused) ult.play().catch(function () {}); else ult.pause(); }
        else if (voz()) { if (speechSynthesis.paused) speechSynthesis.resume(); else speechSynthesis.pause(); }
      } else if (q === "x") {
        if (ult) try { ult.pause(); } catch (_) {}
        try { if (voz()) speechSynthesis.cancel(); } catch (_) {}
        oculta = true;
      } else if (q === "volver") {
        var a = ult, vuelta = orig;
        cerrar(); try { history.pushState(null, "", vuelta); } catch (_) {}
        if (a && a.closest && a.closest("#cnPod")) setTimeout(function () {   // al podcast del Índice, para cambiar de programa
          var M = D.getElementById("cnMenu"), f = D.getElementById("cnFab"); if (M && M.hidden && f) f.click();
          var pb = D.querySelector("button[aria-controls=cnPod]"); if (pb && pb.getAttribute("aria-pressed") !== "true") pb.click();
        }, 60);
        else if (a && a.isConnected && a.scrollIntoView) try { a.closest("section,div").scrollIntoView({ block: "center" }); } catch (_) {}
      }
      setTimeout(pinta, 0);
    });
    D.body.appendChild(B);
    return B;
  }
  function titulo() {
    var k = "Audio", t = "";
    try { var m = navigator.mediaSession && navigator.mediaSession.metadata; if (m) { t = m.title || ""; } } catch (e) {}
    if (ult && ult.closest && ult.closest("#cnPod")) k = "Podcast · Radio Cofradía";
    else if (ult && ult.closest && ult.closest(".cn-res")) k = tx("Resumen de la edición", "Edition summary");
    else if (!ult && voz()) k = tx("Lectura en voz", "Read aloud");
    return [k, t];
  }
  function pinta() {
    var hay = !!F && !oculta && ((ult && !ult.ended && !esRadio(ult)) || (!ult && voz()));
    if (!hay && !B) { alto(); return; }
    capsula(); B.hidden = !hay;
    if (hay) {
      var p = ult ? ult.paused : speechSynthesis.paused, x = titulo();
      B.setAttribute("data-est", p ? "pau" : "on");
      B.querySelector(".cns-k").textContent = x[0]; B.querySelector(".cns-t").textContent = x[1] || tx(p ? "En pausa" : "Sonando", p ? "Paused" : "Playing");
      var pp = B.querySelector(".cns-pp"); pp.innerHTML = p ? IC.pl : IC.pa; pp.setAttribute("aria-label", p ? tx("Seguir escuchando", "Resume") : tx("Pausar", "Pause")); pp.title = pp.getAttribute("aria-label");
      var v = B.querySelector(".cns-v"); v.querySelector("span").textContent = tx("Volver", "Back");
      v.title = ult && ult.closest && ult.closest("#cnPod") ? tx("Volver al Podcast para cambiar de programa", "Back to the Podcast to change shows") : tx("Volver a la página que suena", "Back to the page that is playing");
      v.setAttribute("aria-label", v.title);
      var cx = B.querySelector(".cns-x"); cx.setAttribute("aria-label", tx("Cerrar el audio", "Close the audio")); cx.title = cx.getAttribute("aria-label");
      B.setAttribute("aria-label", x[0]);
    }
    alto();
  }
  function alto() {   // las botoneras flotantes de la página de abajo suben lo justo para no quedar tapadas
    var h = 0, rb = D.getElementById("cnRadio");
    if (F) { if (rb && !rb.hidden) h = rb.offsetHeight; else if (B && !B.hidden) h = B.offsetHeight; }
    try { var d = F && F.contentDocument; if (d) { d.documentElement.classList.toggle("cn-cont-in", h > 0); d.documentElement.style.setProperty("--cn-conth", h + "px"); } } catch (e) {}
  }
  setInterval(function () { if (F) pinta(); }, 1500);   // la radio y la voz no avisan todos sus cambios
  W.addEventListener("resize", alto);
  C.abrir = abrir; C.cerrar = cerrar; C.callar = callar; C.activo = function () { return !!F; };
})();
