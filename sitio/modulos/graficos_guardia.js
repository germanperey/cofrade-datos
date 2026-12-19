// 19-12-2026 · Regla 425 · Guardia de gráficos (auditoría pedida por Germán, 08:46: «auditar absolutamente todo el newsletter... que todo
// funcione bien»). El gráfico «Impacto económico de cada gobierno» (#gGobMacro) quedaba en blanco aunque el lector llegara a él: el
// dibujo diferido (lento.js dibuja cada gráfico recién cuando se acerca a la pantalla) a veces no lo despertaba, y la galería de la
// portada no podía fotografiarlo desde el 22-11. Esta guardia mira cada 1,5 s y al desplazarse: un gráfico que está en pantalla, que
// ya tiene su gráfico registrado y que sigue vacío en dos miradas seguidas se dibuja de inmediato. Sirve para cualquier gráfico.
(function () {
  var W = window, D = document;
  if (W.__cnGraf) return; W.__cnGraf = 1;
  var vistos = typeof WeakSet === 'function' ? new WeakSet() : null;
  function reparar(todos) {
    if (!W.echarts) return 0;
    var vh = W.innerHeight || 800, n = 0;
    [].forEach.call(D.querySelectorAll('.chart'), function (c) {
      if (c.children.length) return;
      var r = c.getBoundingClientRect();
      if (!todos && (r.bottom < -300 || r.top > vh + 300 || !r.width)) return;   // solo lo que está en pantalla o a punto de verse
      var g = W.echarts.getInstanceByDom(c);
      if (!g) return;
      if (!todos && vistos && !vistos.has(c)) { vistos.add(c); return; }       // espera una mirada más: el dibujo normal suele llegar solo
      try { if (g.getWidth) g.getWidth(); n++; W.__cnGrafReparados = (W.__cnGrafReparados || 0) + 1; } catch (e) { /* queda como estaba */ }
    });
    return n;
  }
  setInterval(function () { if (!D.hidden) reparar(false); }, 1500);
  var t = 0;
  W.addEventListener('scroll', function () { clearTimeout(t); t = setTimeout(function () { reparar(false); }, 600); }, { passive: true });
  W.__cnGrafReparar = function () { return reparar(true); };
})();
