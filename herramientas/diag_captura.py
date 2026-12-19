"""Diagnóstico (19-12-2026): por qué la captura «gobiernos» (#gGobMacro) no se dibuja en la galería de la portada. Solo informa."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capturas
from playwright.sync_api import sync_playwright
sitio = "https://www.cofrad.es"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1100, "height": 1000}, user_agent=capturas.UA)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: errs.append("console " + m.type + ": " + m.text[:200]) if m.type in ("error", "warning") else None)
    pg.goto(f"{sitio}/edicion/{sys.argv[1]}", wait_until="load", timeout=120000)
    pg.wait_for_timeout(2500)
    for gid in ("gGobMacro", "gGobAvance", "gMercados"):
        el = pg.query_selector("#" + gid)
        if el:
            el.scroll_into_view_if_needed()
        pg.wait_for_timeout(6000)
        info = pg.evaluate("""id => { const e = document.getElementById(id); if (!e) return {existe: false};
          const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
          let p = e, oculto = []; while (p) { const s = getComputedStyle(p); if (s.display === 'none' || s.visibility === 'hidden' || p.hidden) oculto.push(p.tagName + '#' + p.id + '.' + p.className); p = p.parentElement; }
          return {existe: true, w: r.width, h: r.height, hijos: e.children.length, html: e.innerHTML.slice(0, 200), canvas: !!e.querySelector('canvas,svg'),
                  echarts: !!window.echarts, inst: !!(window.echarts && echarts.getInstanceByDom(e)), display: cs.display, oculto: oculto.slice(0, 4)}; }""", gid)
        print("DIAG", gid, json.dumps(info, ensure_ascii=False))
    print("GUARDIA", pg.evaluate("() => ({hay: !!window.__cnGraf, rep: window.__cnGrafReparados || 0, fn: typeof window.__cnGrafReparar})"))
    if pg.evaluate("() => typeof window.__cnGrafReparar") == "function":
        pg.evaluate("() => window.__cnGrafReparar()"); pg.wait_for_timeout(1500)
        print("TRAS REPARAR", pg.evaluate("() => { const e = document.getElementById('gGobMacro'); return {hijos: e.children.length, rep: window.__cnGrafReparados || 0}; }"))
        pg.wait_for_timeout(4000)
        print("4 S DESPUES", pg.evaluate("() => { const e = document.getElementById('gGobMacro'); return {hijos: e.children.length}; }"))
    pg.evaluate("() => window.__cnTodos && window.__cnTodos()"); pg.wait_for_timeout(3000)
    print("TRAS TODOS", pg.evaluate("""() => { const e = document.getElementById('gGobMacro'); const g = echarts.getInstanceByDom(e);
        let op = null; try { op = g && g.getOption && g.getOption(); } catch (x) { op = 'err ' + x; }
        return {hijos: e.children.length, disp: g && g.isDisposed && g.isDisposed(), series: op && op.series ? op.series.length : String(op).slice(0, 80)}; }"""))
    print("SCRIPTS", pg.evaluate("() => [...document.scripts].map(s => (s.src || s.textContent.slice(0, 60)).replace(/\\s+/g, ' ')).filter(x => /cnGraf|cnFlot|data-cn-pod/.test(x)).length"))
    print("ERRORES", json.dumps(errs[:15], ensure_ascii=False))
    b.close()
