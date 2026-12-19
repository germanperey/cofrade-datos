// 19-12-2026 · Regla 425 · Guardia de gráficos (auditoría pedida por Germán, 08:46: «auditar absolutamente todo el newsletter... que todo
// funcione bien»). El gráfico «Impacto económico de cada gobierno» (#gGobMacro) quedaba en blanco para los lectores: se dibujaba y
// después otra parte de la página rehacía su contenedor, que quedaba vacío con el gráfico «huérfano» (la galería de la portada no podía
// fotografiarlo desde el 22-11). Esta guardia revisa a los 2,5 s, 8 s y al cargar todo: si un gráfico tiene su gráfico registrado pero el
// contenedor está vacío, lo vuelve a dibujar con las mismas opciones. Sirve para cualquier gráfico al que le pase lo mismo.
(function () {
  var W = window, D = document;
  if (W.__cnGraf) return; W.__cnGraf = 1;
  function reparar() {
    if (!W.echarts) return;
    [].forEach.call(D.querySelectorAll('.chart'), function (c) {
      if (c.children.length) return;
      var g = W.echarts.getInstanceByDom(c), o;
      if (!g) return;
      try { o = g.getOption(); } catch (e) { return; }
      try { g.dispose(); } catch (e) { /* ya no estaba */ }
      c.removeAttribute('_echarts_instance_');
      try { var n = W.echarts.init(c, null, { renderer: 'svg' }); n.setOption(o); W.__cnGrafReparados = (W.__cnGrafReparados || 0) + 1; } catch (e) { /* queda como estaba */ }
    });
  }
  setTimeout(reparar, 2500); setTimeout(reparar, 8000);
  W.addEventListener('load', function () { setTimeout(reparar, 1500); });
  W.__cnGrafReparar = reparar;
})();
