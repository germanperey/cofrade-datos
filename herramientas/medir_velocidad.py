#!/usr/bin/env python3
"""Mide cuánto tarda la edición en un celular de gama media (regla 466, pedido de Germán 21-12-2026 06:07: «el índice y el botón
del reproductor tardan 2-3 segundos; el cambio de idioma 1 a 1,5 segundos»).

Celular simulado: 412x915, procesador 4 veces más lento, red 4G (20 Mbps, 40 ms). Para cada carga mide:
  primera pintura, cuándo aparece el botón Índice (#cnFab), cuándo aparece el reproductor de voz, fin del documento, peso
  transferido, y cuánto tarda el cambio de idioma (español → inglés) hasta que los títulos cambian.
Uso: python3 herramientas/medir_velocidad.py [ruta=/edicion/hoy] [vueltas=3]   → imprime y guarda datos/velocidad.json
"""
import json
import os, statistics, sys, time
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

SITIO = "https://www.cofrad.es"
VIGIA = r"""
(() => {
  const T = window.__cnT = {};
  const vis = (e) => e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const mira = () => {
    const now = performance.now();
    if (!T.indice && vis(document.getElementById('cnFab'))) T.indice = now;
    if (!T.voz) { const v = document.querySelector('.cn-voz-dock, .cn-voz-b, .cn-voz-a, [data-cn-voz-btn]'); if (vis(v)) T.voz = now; }
    if (!T.idiomas && vis(document.getElementById('cnLangsBtn'))) T.idiomas = now;
  };
  new MutationObserver(mira).observe(document, { childList: true, subtree: true, attributes: true });
  const tic = () => { mira(); if (!(T.indice && T.voz && T.idiomas)) requestAnimationFrame(tic); };
  requestAnimationFrame(tic);
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') T.fcp = e.startTime; })
        .observe({ type: 'paint', buffered: true }); } catch (e) {}
})();
"""
CAMBIO = r"""
async () => {
  const h = document.querySelector('section#economia h2') || document.querySelector('section h2');
  const antes = h ? h.textContent : '';
  const t0 = performance.now();
  if (typeof window.__cnElegirIdioma === 'function') window.__cnElegirIdioma('en', false, true);
  else if (typeof window.__trPoner === 'function') window.__trPoner('en');
  else return { error: 'sin selector de idioma' };
  let visible = null, fin = null;
  for (let i = 0; i < 400; i++) {
    await new Promise(r => setTimeout(r, 10));
    if (visible === null && h && h.textContent !== antes) visible = performance.now() - t0;
    if (visible !== null) { await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); fin = performance.now() - t0; break; }
  }
  if (typeof window.__cnElegirIdioma === 'function') window.__cnElegirIdioma('es', false, true); else window.__trPoner('es');
  return { visible: visible && Math.round(visible), estable: fin && Math.round(fin) };
}
"""


PERFIL = os.environ.get("PERFIL") == "si"


def resumir_perfil(perfil):
    """Suma el tiempo propio de cada función (muestras x intervalo) y las ordena de mayor a menor."""
    nodos = {n["id"]: n for n in perfil.get("nodes", [])}
    propio = {}
    for nid, dt in zip(perfil.get("samples", []), perfil.get("timeDeltas", [])):
        cf = nodos.get(nid, {}).get("callFrame", {})
        url = (cf.get("url") or "")[-30:]
        k = f'{cf.get("functionName") or "(anónima)"} @{url}:{cf.get("lineNumber", 0) + 1}:{cf.get("columnNumber", 0) + 1}'
        propio[k] = propio.get(k, 0) + dt / 1000
    return sorted(((v, k) for k, v in propio.items()), reverse=True)


def una(pw, ruta, caliente):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2.6, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 (medir-velocidad)",
                        locale="es-CL")
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": 20e6 / 8, "uploadThroughput": 5e6 / 8})
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.add_init_script(VIGIA)
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)[:150]))   # regla 469: un error de script deja botones muertos
    if caliente:   # una visita previa: el navegador ya tiene en caché lo que se puede guardar
        pg.goto(SITIO + ruta, wait_until="load", timeout=180000)
        pg.wait_for_timeout(1500)
    pg.goto(SITIO + ruta, wait_until="load", timeout=180000)
    pg.wait_for_timeout(2500)
    nav = pg.evaluate("(() => { const n = performance.getEntriesByType('navigation')[0]; return { ttfb: n.responseStart, dcl: n.domContentLoadedEventEnd, carga: n.loadEventEnd, kb: Math.round(n.transferSize/1024), kb_html: Math.round(n.decodedBodySize/1024) }; })()")
    t = pg.evaluate("window.__cnT || {}")
    abre = pg.evaluate("(() => { const f = document.getElementById('cnFab'), m = document.getElementById('cnMenu'); if (!f || !m) return null;"
                       " f.click(); const ok = !m.hidden; if (ok) { const x = m.querySelector('[data-cerrar]'); if (x) x.click(); } return ok; })()")
    if PERFIL:   # regla 469: qué funciones gastan el tiempo del cambio de idioma (perfil de CPU del navegador)
        cdp.send("Profiler.enable"); cdp.send("Profiler.setSamplingInterval", {"interval": 200}); cdp.send("Profiler.start")
    idioma = pg.evaluate(CAMBIO)
    if PERFIL:
        perfil = cdp.send("Profiler.stop")["profile"]
        print("PERFIL CAMBIO DE IDIOMA (ms propios, funciones más pesadas):")
        for ms, nombre in resumir_perfil(perfil)[:25]:
            print(f"  {ms:8.1f}  {nombre}")
    b.close()
    r = {k: round(v) for k, v in nav.items() if isinstance(v, (int, float))}
    r.update({k: round(v) for k, v in t.items() if isinstance(v, (int, float))})
    r["indice_abre"] = 1 if abre else 0
    r["errores_js"] = len(errores)
    if errores:
        print("  ERRORES JS:", " | ".join(errores[:3]))
    r["idioma_ms"] = idioma.get("visible") if isinstance(idioma, dict) else None
    r["idioma_estable_ms"] = idioma.get("estable") if isinstance(idioma, dict) else None
    return r


def main(argv):
    ruta = argv[1] if len(argv) > 1 else "/edicion/hoy"
    if ruta == "/edicion/hoy":   # la edición se pide por fecha
        from zoneinfo import ZoneInfo
        ruta = "/edicion/" + datetime.now(ZoneInfo("America/Santiago")).strftime("%Y-%m-%d")
    vueltas = int(argv[2]) if len(argv) > 2 else 3
    out = {"ruta": ruta, "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "perfil": "celular gama media, CPU x4, 4G 20 Mbps/40 ms"}
    with sync_playwright() as pw:
        for modo, cal in (("primera_visita", False), ("visita_repetida", True)):
            filas = []
            for i in range(vueltas):
                try:
                    filas.append(una(pw, ruta, cal))
                except Exception as ex:   # noqa: BLE001
                    print(f"  vuelta {i + 1} falló: {type(ex).__name__} {str(ex)[:150]}")
            claves = sorted({k for f in filas for k in f})
            med = {k: round(statistics.median([f[k] for f in filas if f.get(k) is not None])) for k in claves if any(f.get(k) is not None for f in filas)}
            out[modo] = {"mediana": med, "vueltas": filas}
            print(f"VELOCIDAD {modo.upper()} · " + " · ".join(f"{k} {v}" for k, v in med.items()))
    json.dump(out, open("datos/velocidad.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)
