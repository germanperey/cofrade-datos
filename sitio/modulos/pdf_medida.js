// 10-12-2026 · Regla 187 · «Descargar PDF» a la medida de cada lector.
// Germán: «El PDF descargable de "Cofrade News" solo mostrará los contenidos del diario que no están ocultos, ni comprimidos y no están
// en otras hojas, para aliviar el peso del archivo, y para que su extensión o tamaño sea menor, más acotado». Eligió «PDF a la medida».
// Antes el botón tenía una carrera: si se tocaba mientras la edición (9 MB) cargaba, imprimía la edición ENTERA con todos los
// desplegables abiertos (cientos de páginas). Ahora:
//  1) este código va en el <head> y atrapa el toque antes que nadie (captura en document): nunca más imprime la edición entera;
//  2) el PDF se arma en el teléfono del lector con lo que él tiene a la vista: sin las secciones o temas que ocultó (ojo del Índice,
//     «Mis secciones»), sin lo que está dentro de un desplegable cerrado ni en las páginas 2, 3... de una lista; en el idioma que lee;
//  3) solo texto con fuentes estándar (Helvetica y Times, sin incrustar): pesa decenas de KB. Los gráficos quedan en la edición web;
//  4) si algo falla, entrega el PDF resumen general del día (nunca la impresión completa).
(function () {
  if (window.__cnPdfMedida) return; window.__cnPdfMedida = 1;
  var D = document, LIB = '/lib/pdf-lib-1.17.1.min.js', ocupado = false;
  var T = {
    es: { prep: 'Preparando tu PDF…', listo: 'Listo: tu PDF a la medida', nota: 'PDF a tu medida: solo lo que tienes a la vista en la edición.', abrir: 'Abrir la edición completa', ver: 'Ver la sección completa', pag: 'Página', de: 'de', mas: 'y más en la edición web', err: 'No pudimos armar tu PDF; te damos el resumen general.' },
    en: { prep: 'Preparing your PDF…', listo: 'Done: your custom PDF', nota: 'Your custom PDF: only what you have visible in the edition.', abrir: 'Open the full edition', ver: 'See the full section', pag: 'Page', de: 'of', mas: 'and more in the web edition', err: 'We could not build your PDF; here is the general summary.' },
    pt: { prep: 'Preparando seu PDF…', listo: 'Pronto: seu PDF personalizado', nota: 'PDF personalizado: só o que você tem visível na edição.', abrir: 'Abrir a edição completa', ver: 'Ver a seção completa', pag: 'Página', de: 'de', mas: 'e mais na edição web', err: 'Não foi possível montar seu PDF; aqui está o resumo geral.' },
    fr: { prep: 'Préparation de votre PDF…', listo: 'Prêt : votre PDF sur mesure', nota: 'PDF sur mesure : seulement ce que vous avez visible dans l’édition.', abrir: 'Ouvrir l’édition complète', ver: 'Voir la section complète', pag: 'Page', de: 'sur', mas: 'et plus dans l’édition web', err: 'Impossible de créer votre PDF ; voici le résumé général.' },
    de: { prep: 'Ihr PDF wird erstellt…', listo: 'Fertig: Ihr persönliches PDF', nota: 'Ihr persönliches PDF: nur, was in der Ausgabe sichtbar ist.', abrir: 'Vollständige Ausgabe öffnen', ver: 'Ganzen Abschnitt ansehen', pag: 'Seite', de: 'von', mas: 'und mehr in der Webausgabe', err: 'Ihr PDF konnte nicht erstellt werden; hier ist die allgemeine Zusammenfassung.' }
  };
  function L() { var l = String(D.documentElement.lang || 'es').slice(0, 2); return T[l] || T.es; }
  function fecha() { var t = D.querySelector('.fecha-rep time'); var f = t && t.getAttribute('datetime'); return /^\d{4}-\d{2}-\d{2}$/.test(f || '') ? f : ''; }
  function aviso(txt, ms) {
    var a = D.getElementById('cnPdfAviso');
    if (!a) { a = D.createElement('div'); a.id = 'cnPdfAviso'; a.setAttribute('role', 'status'); a.setAttribute('aria-live', 'polite'); a.setAttribute('data-no-tr', '');
      a.style.cssText = 'position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:10001;max-width:92vw;padding:12px 18px;border-radius:14px;background:#0B1F3A;color:#F4EEDF;font:600 14px/1.35 system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.35);border:1px solid #C9A14A';
      (D.body || D.documentElement).appendChild(a); }
    a.textContent = txt; a.hidden = false; clearTimeout(a.__t); if (ms) a.__t = setTimeout(function () { a.hidden = true; }, ms);
  }
  function ev(n) { try { window.cnEv && window.cnEv(n); } catch (e) {} }
  function general() { var f = fecha(); if (f) location.href = '/edicion/' + f + '/resumen.pdf'; }

  // ---------- qué está a la vista ----------
  var FUERA = 'script,style,noscript,template,svg,canvas,button,select,textarea,input,nav,.chart,.cn-gcw,.cnb-caja,.cnb-dlg,.cn-ocultas,.cn-favb,.fuente-graf,[aria-hidden="true"],[data-no-pdf]';
  function visible(el) {
    if (!el || !el.getClientRects || !el.getClientRects().length) return false;          // display:none propio o de un padre (páginas 2, 3...)
    if (el.closest('.cn-oculta,.cn-oculta-sub,[hidden]')) return false;                  // lo que el lector ocultó
    var d = el.closest('details');                                                        // dentro de un desplegable cerrado
    while (d) { if (!d.open && !el.closest('summary')) return false; d = d.parentElement && d.parentElement.closest('details'); }
    var cs = getComputedStyle(el); return cs.visibility !== 'hidden' && cs.opacity !== '0';
  }
  // Texto que de verdad se muestra. No se usa innerText: en las secciones fuera de la pantalla (content-visibility) el navegador entrega
  // el texto de los dos idiomas (cn-es y cn-en). Se recorre texto por texto y se salta todo lo que tiene display:none o está oculto.
  var VISTO = new WeakMap();
  function seVe(e, tope) {
    var cad = [];
    while (e && e !== tope.parentElement) {
      if (VISTO.has(e)) { var v = VISTO.get(e); cad.forEach(function (x) { VISTO.set(x, v); }); return v; }
      cad.push(e);
      var cs = getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || e.hidden || (e.matches && e.matches(FUERA))) { cad.forEach(function (x) { VISTO.set(x, false); }); return false; }
      e = e.parentElement;
    }
    return true;
  }
  function txt(el) {
    if (!el) return '';
    var w = D.createTreeWalker(el, NodeFilter.SHOW_TEXT), n, out = '', antes = null;
    while ((n = w.nextNode())) {
      var pe = n.parentElement; if (!pe || !seVe(pe, el)) continue;
      if (antes && antes !== pe && out && !/\s$/.test(out) && getComputedStyle(pe).display !== 'inline') out += ' ';
      out += n.nodeValue; antes = pe;
    }
    return demoji(out.replace(/\s+/g, ' ').trim());
  }
  function demoji(s) {   // «ToltÃ©n» → «Toltén» (texto UTF-8 leído como Latin-1 por una fuente sin charset)
    return String(s).replace(/(?:[\u00C2\u00C3][\u0080-\u00BF])+/g, function (m) { try { return decodeURIComponent(escape(m)); } catch (e) { return m; } });
  }
  var AYUDA = /\b(toca|toque|pasa el cursor|haz clic|clic en|desliza|tap|hover|click|clique|touchez|survolez|cliquez|tippen|klicken)\b/i;
  function corta(t, n) { return t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t; }
  function piezas(sec) {
    var out = [], tomados = [], n = { nota: 0, li: 0, p: 0, fila: 0 };
    var cands = sec.querySelectorAll('h3, li, .kpi, .chip60, table tr, p');
    for (var i = 0; i < cands.length; i++) {
      var el = cands[i];
      if (el.closest(FUERA) || tomados.some(function (t) { return t.contains(el); }) || !visible(el)) continue;
      if (el.tagName === 'H3') { var h = txt(el); if (h) out.push({ t: 'h3', a: corta(h, 120) }); continue; }
      if (el.classList.contains('kpi') || el.classList.contains('chip60')) {
        var kn = el.querySelector('.kn,.t60'), kv = el.querySelector('.kv,.v60'), kf = el.querySelector('.kf');
        if (kn && kv) { out.push({ t: 'kpi', a: txt(kn), b: corta(txt(kv), 60), c: kf ? txt(kf) : '' }); tomados.push(el); }
        continue;
      }
      if (el.tagName === 'TR') {
        if (n.fila >= 8) continue; var cs = [].map.call(el.children, txt).filter(Boolean);
        if (cs.length) { out.push({ t: el.querySelector('th') ? 'th' : 'tr', a: corta(cs.join('  ·  '), 200) }); n.fila++; tomados.push(el); }
        continue;
      }
      if (el.tagName === 'LI') {
        var st = el.querySelector('strong');
        if (st && visible(st)) {
          if (n.nota >= 5) { tomados.push(el); continue; }
          var sp = el.querySelector('span'), fu = el.querySelector('em.fuente');
          out.push({ t: 'nota', a: corta(txt(st), 200), b: sp && visible(sp) && !sp.closest('em') ? corta(txt(sp), 260) : '', c: fu ? txt(fu) : '' });
          n.nota++; tomados.push(el); continue;
        }
        if (n.li >= 6) continue; var l = txt(el); if (l.length > 2) { out.push({ t: 'li', a: corta(l, 300) }); n.li++; tomados.push(el); }
        continue;
      }
      if (el.tagName === 'P' && !el.closest('li,td,th,.kpi,.chip60')) {
        if (n.p >= 2 || el.classList.contains('fuente')) continue; var p = txt(el); if (p.length > 25 && !AYUDA.test(p)) { out.push({ t: 'p', a: corta(p, 520) }); n.p++; }
      }
    }
    return out;
  }
  function contenido() {
    var bloques = [];
    var tres = D.querySelector('section.tres');
    if (tres && visible(tres)) {
      var lis = [].filter.call(tres.querySelectorAll('li'), visible).map(txt).filter(Boolean);
      if (lis.length) bloques.push({ id: 'cnInicio', h: txt(tres.querySelector('h2')) || 'Lo que mueve la aguja hoy', items: lis.map(function (x, i) { return { t: 'bala', a: (i + 1) + '. ' + x }; }) });
    }
    var s60 = D.querySelector('section.sesenta');
    if (s60 && visible(s60)) { var it = piezas(s60); if (it.length) bloques.push({ id: '', h: txt(s60.querySelector('h2')) || 'Hoy en 60 segundos', items: it }); }
    [].forEach.call(D.querySelectorAll('section.sec[id]'), function (s) {
      var h2 = s.querySelector('h2'); if (!h2 || !visible(s)) return;
      var it = piezas(s); if (it.length) bloques.push({ id: s.id, h: txt(h2), items: it });
    });
    return bloques;
  }

  // ---------- PDF ----------
  var CP = '€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ';
  function limpio(s) {   // solo lo que cabe en WinAnsi (fuentes estándar del PDF); lo demás se cambia o se quita
    return demoji(s).replace(/[−‐‑‒]/g, '-').replace(/[→↗➜]/g, '>').replace(/≈/g, '~').replace(/≥/g, '>=').replace(/≤/g, '<=').replace(/[   ]/g, ' ')
      .replace(/[^\x20-\x7E\xA0-\xFF]/g, function (c) { return CP.indexOf(c) >= 0 ? c : ''; }).replace(/\s+/g, ' ').trim();
  }
  function cargarLib() {
    return new Promise(function (ok, mal) {
      if (window.PDFLib) return ok(window.PDFLib);
      var s = D.createElement('script'); s.src = LIB; s.async = true;
      s.onload = function () { window.PDFLib ? ok(window.PDFLib) : mal(new Error('sin PDFLib')); }; s.onerror = mal; D.head.appendChild(s);
    });
  }
  function armar(P, bloques) {
    var t = L(), f = fecha(), url = 'https://www.cofrad.es/edicion/' + f;
    return P.PDFDocument.create().then(function (doc) {
      doc.setTitle('Cofrade News ' + f); doc.setAuthor('Cofrade News'); doc.setCreator('www.cofrad.es'); doc.setProducer('Cofrade News');
      return Promise.all([doc.embedFont(P.StandardFonts.Helvetica), doc.embedFont(P.StandardFonts.HelveticaBold), doc.embedFont(P.StandardFonts.TimesRomanBold)]).then(function (F) {
        var R = F[0], B = F[1], S = F[2], W = 595.28, H = 841.89, M = 42, ancho = W - 2 * M;
        var NAVY = P.rgb(0.043, 0.122, 0.227), ORO = P.rgb(0.788, 0.635, 0.153), GRIS = P.rgb(0.36, 0.39, 0.45), TINTA = P.rgb(0.11, 0.14, 0.19), CLARO = P.rgb(0.97, 0.973, 0.98);
        var pag, y, paginas = [];
        function nueva() { pag = doc.addPage([W, H]); paginas.push(pag); y = H - M; }
        function enlace(x, y0, w, h, u) {
          var a = doc.context.obj({ Type: 'Annot', Subtype: 'Link', Rect: [x, y0, x + w, y0 + h], Border: [0, 0, 0], A: { Type: 'Action', S: 'URI', URI: P.PDFString.of(u) } });
          pag.node.addAnnot(doc.context.register(a));
        }
        function lineas(texto, fuente, tam, w) {
          var pal = limpio(texto).split(' '), out = [], cur = '';
          pal.forEach(function (p) { var prueba = cur ? cur + ' ' + p : p; if (fuente.widthOfTextAtSize(prueba, tam) <= w || !cur) cur = prueba; else { out.push(cur); cur = p; } });
          if (cur) out.push(cur); return out;
        }
        function espacio(h) { if (y - h < M + 24) nueva(); }
        function escribir(texto, fuente, tam, color, sangria, despues) {
          var ls = lineas(texto, fuente, tam, ancho - (sangria || 0)), alto = tam * 1.32;
          ls.forEach(function (l) { espacio(alto); pag.drawText(l, { x: M + (sangria || 0), y: y - tam, size: tam, font: fuente, color: color }); y -= alto; });
          y -= despues || 0;
        }
        nueva();
        // portada
        var alto0 = 112; pag.drawRectangle({ x: M, y: y - alto0, width: ancho, height: alto0, color: NAVY });
        pag.drawText('Cofrade', { x: M + 18, y: y - 40, size: 26, font: S, color: P.rgb(1, 1, 1) });
        pag.drawText('News', { x: M + 18 + S.widthOfTextAtSize('Cofrade ', 26), y: y - 40, size: 26, font: S, color: ORO });
        var ft = D.querySelector('.fecha-rep time'); pag.drawText(limpio(ft ? txt(ft) : f), { x: M + 18, y: y - 60, size: 10.5, font: R, color: P.rgb(0.87, 0.89, 0.93) });
        pag.drawText(limpio(t.nota), { x: M + 18, y: y - 76, size: 8.6, font: R, color: P.rgb(0.79, 0.82, 0.87) });
        var bt = limpio(t.abrir + '  >'), bw = B.widthOfTextAtSize(bt, 9.5) + 18;
        pag.drawRectangle({ x: M + 18, y: y - 103, width: bw, height: 19, color: ORO }); pag.drawText(bt, { x: M + 27, y: y - 97, size: 9.5, font: B, color: NAVY });
        enlace(M + 18, y - 103, bw, 19, url); y -= alto0 + 16;
        bloques.forEach(function (bl) {
          espacio(60);
          var tl = lineas(bl.h, S, 13.5, ancho);
          tl.forEach(function (l) { pag.drawText(l, { x: M, y: y - 13.5, size: 13.5, font: S, color: NAVY }); y -= 17; });
          pag.drawLine({ start: { x: M, y: y - 2 }, end: { x: M + ancho, y: y - 2 }, thickness: 1.2, color: ORO }); y -= 10;
          var kpis = [];
          function soltarKpis() {
            if (!kpis.length) return; var col = 3, g = 6, cw = (ancho - g * (col - 1)) / col, ch = 40;
            for (var i = 0; i < kpis.length; i += col) {
              espacio(ch + g);
              kpis.slice(i, i + col).forEach(function (k, j) {
                var x = M + j * (cw + g);
                pag.drawRectangle({ x: x, y: y - ch, width: cw, height: ch, color: CLARO, borderColor: P.rgb(0.87, 0.89, 0.92), borderWidth: 0.8 });
                pag.drawText(limpio(corta(k.a.toUpperCase(), 34)), { x: x + 6, y: y - 11, size: 7, font: R, color: GRIS });
                pag.drawText(limpio(corta(k.b, 30)), { x: x + 6, y: y - 24, size: 10.5, font: B, color: NAVY });
                if (k.c) pag.drawText(limpio(corta(k.c, 44)), { x: x + 6, y: y - 35, size: 6.8, font: R, color: GRIS });
              });
              y -= ch + g;
            }
            kpis = []; y -= 2;
          }
          bl.items.forEach(function (it) {
            if (it.t === 'kpi') { kpis.push(it); return; }
            soltarKpis();
            if (it.t === 'h3') { espacio(28); y -= 3; escribir(it.a, B, 10.5, NAVY, 0, 2); }
            else if (it.t === 'bala') escribir(it.a, R, 10.2, TINTA, 0, 4);
            else if (it.t === 'nota') { espacio(30); escribir('• ' + it.a, B, 9.8, TINTA, 0, 0); if (it.b) escribir(it.b, R, 9, TINTA, 9, 0); if (it.c) escribir(it.c, R, 7.8, GRIS, 9, 0); y -= 4; }
            else if (it.t === 'th') escribir(it.a, B, 8.4, NAVY, 0, 1);
            else if (it.t === 'tr') escribir(it.a, R, 8.4, TINTA, 0, 1);
            else if (it.t === 'li') escribir('• ' + it.a, R, 9.2, TINTA, 0, 2);
            else escribir(it.a, R, 9.3, TINTA, 0, 4);
          });
          soltarKpis();
          if (bl.id) { espacio(14); var vt = limpio(t.ver + '  >'); pag.drawText(vt, { x: M, y: y - 9, size: 8.6, font: B, color: P.rgb(0.54, 0.43, 0.07) }); enlace(M, y - 11, B.widthOfTextAtSize(vt, 8.6), 12, url + '#' + bl.id); y -= 16; }
          y -= 8;
        });
        paginas.forEach(function (p, i) {
          var pie = limpio('Cofrade News · www.cofrad.es · ' + t.pag + ' ' + (i + 1) + ' ' + t.de + ' ' + paginas.length);
          p.drawLine({ start: { x: M, y: M + 6 }, end: { x: W - M, y: M + 6 }, thickness: 0.5, color: P.rgb(0.87, 0.89, 0.92) });
          p.drawText(pie, { x: M, y: M - 6, size: 7.6, font: R, color: GRIS });
        });
        return doc.save({ useObjectStreams: true });
      });
    });
  }
  function bajar(bytes) {
    var f = fecha(), blob = new Blob([bytes], { type: 'application/pdf' }), u = URL.createObjectURL(blob);
    var a = D.createElement('a'); a.href = u; a.download = 'Cofrade-News-' + f + '.pdf'; a.rel = 'noopener';
    (D.body || D.documentElement).appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 60000);
  }
  function hacer() {
    if (ocupado) return; ocupado = true; aviso(L().prep);
    var listo = D.readyState === 'complete' ? Promise.resolve() : new Promise(function (r) { window.addEventListener('load', r, { once: true }); setTimeout(r, 15000); });
    listo.then(function () { return cargarLib(); }).then(function (P) {
      var b = contenido(); if (!b.length) throw new Error('nada visible');
      return armar(P, b);
    }).then(function (bytes) { bajar(bytes); aviso(L().listo + ' · ' + Math.max(1, Math.round(bytes.length / 1024)) + ' KB', 4000); ev('pdf_medida'); })
      .catch(function () { aviso(L().err, 5000); ev('pdf_medida_error'); general(); })
      .then(function () { ocupado = false; });
  }
  window.__cnPdfHacer = hacer;
  D.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest('#btnPdf'); if (!b) return;
    e.preventDefault(); e.stopImmediatePropagation(); hacer();
  }, true);
})();
