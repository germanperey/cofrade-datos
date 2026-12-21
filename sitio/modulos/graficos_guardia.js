// 19-12-2026 · Regla 425 · Guardia de gráficos (auditoría pedida por Germán, 08:46: «auditar absolutamente todo el newsletter... que todo
// funcione bien»). El gráfico «Impacto económico de cada gobierno» (#gGobMacro) quedaba en blanco aunque el lector llegara a él: el
// dibujo diferido (lento.js dibuja cada gráfico recién cuando se acerca a la pantalla) a veces no lo despertaba, y la galería de la
// portada no podía fotografiarlo desde el 22-11. Esta guardia mira cada 1,5 s y al desplazarse: un gráfico que está en pantalla, que
// ya tiene su gráfico registrado y que sigue vacío en dos miradas seguidas se dibuja de inmediato. Sirve para cualquier gráfico.
(function () {
  var W = window, D = document;
  if (W.__cnGraf) return; W.__cnGraf = 1;
  var vistos = typeof WeakSet === 'function' ? new WeakSet() : null;
  // Regla 475 (21-12-2026, Germán: «termina de comprobar y reparar el cambio de idioma»). Medido con un perfil del navegador: esta
  // guardia preguntaba la posición (getBoundingClientRect) de cada gráfico vacío cada 1,5 s. Mientras se traduce la página, cada
  // pregunta obligaba al navegador a recalcular el dibujo de toda la edición (11 MB): 4,5 s de los 7,8 s del cambio de idioma. Ahora
  // el navegador avisa solo qué gráficos entran a la pantalla (IntersectionObserver, sin recalcular nada) y la guardia no mira
  // mientras hay una traducción en curso (window.__trPendiente). Sin IntersectionObserver funciona como antes.
  var enVista = new Set(), marcados = typeof WeakSet === 'function' ? new WeakSet() : null;
  var io = W.IntersectionObserver && marcados ? new W.IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) enVista.add(e.target); else enVista.delete(e.target); });
  }, { rootMargin: '300px 0px' }) : null;
  function observar() {
    if (!io) return;
    [].forEach.call(D.querySelectorAll('.chart'), function (c) { if (!marcados.has(c)) { marcados.add(c); io.observe(c); } });
  }
  function reparar(todos) {
    if (!W.echarts) return 0;
    if (!todos && W.__trPendiente > 0) return 0;   // traduciendo: no se toca nada
    observar();
    var vh = W.innerHeight || 800, n = 0, lista = (todos || !io) ? D.querySelectorAll('.chart') : Array.from(enVista);
    [].forEach.call(lista, function (c) {
      if (c.children.length || !c.isConnected) return;
      if (!todos && !io) {
        var r = c.getBoundingClientRect();
        if (r.bottom < -300 || r.top > vh + 300 || !r.width) return;   // solo lo que está en pantalla o a punto de verse
      }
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
