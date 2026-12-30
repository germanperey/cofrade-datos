#!/usr/bin/env python3
"""Prueba de ida y vuelta de idiomas en la edición publicada (regla 482, 21-12-2026).

Germán, 11:22: «ingresé al índice, cambié al idioma francés y cuando quise regresar y seleccionar nuevamente el idioma español, el
índice quedó mezclado con algunas secciones en español y algunas secciones escritas en francés... que cuando yo selecciono un idioma,
ese cambio sea rápido, pero que sea completo, que no hayan cambios parciales».

Qué hace, en peras y manzanas: abre la edición del día en un celular simulado, toma una «foto» de todos los textos (Índice y página),
cambia de idioma con los mismos botones que usa un lector (el selector del Índice), espera a que termine y vuelve a español. Después
compara la foto nueva con la original: cualquier texto que no volvió a su español original es una falla. También cuenta cuánto tarda
cada idioma en quedar completo y qué textos quedan en español dentro del idioma elegido.

  python3 herramientas/probar_idiomas.py [/edicion/hoy] [--salida datos/idiomas-prueba.json]
"""
import json
import os
import re
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aligerar import aligerar   # regla 592

SITIO = os.environ.get("SITIO", "https://www.cofrad.es")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# foto: todos los textos visibles o no del Índice y de la página, en orden, con su ruta (para decir dónde quedó la falla)
FOTO = r"""(() => {
  const out = [], esc = (e) => e.closest('script,style,noscript,template,#cnLangs,#cnLangsIdx,.cnl-sug,.cnl-vivo,svg,time,[data-reloj],.cn-hora,.cn-viaje');
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n, i = 0;
  while ((n = w.nextNode())) {
    const p = n.parentElement; if (!p || esc(p)) continue;
    const t = n.nodeValue.replace(/\s+/g, ' ').trim(); if (t.length < 3 || !/[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}/.test(t)) continue;
    const m = p.closest('#cnMenu') ? 'indice' : ((p.closest('section[id]') || {}).id || 'otro');
    out.push([m, t, i++]);
  }
  return out;
})()"""

# espera a que el idioma pedido esté completo: traductor de la edición sin pendientes y el «resto» sin pedidos en vuelo
LISTO = r"""(l) => {
  const h = String(document.documentElement.lang || '').slice(0, 2);
  const pend = window.__trPendiente || 0;
  let r = null; try { r = window.__cnRestoEstado && window.__cnRestoEstado(); } catch (e) {}
  return { h, pend, resto: r ? { l: r.l, sinTr: (r.sinTr || []).length } : null };
}"""


def sin_numeros(t):
    return re.sub(r"\d+([.,:]\d+)*", "#", t)


def comparar(antes, despues):
    """Textos que estaban en español y ya no están (por zona). Se ignoran cifras que cambian solas (horas, contadores)."""
    from collections import Counter
    a = Counter((z, sin_numeros(t)) for z, t, _ in antes)
    d = Counter((z, sin_numeros(t)) for z, t, _ in despues)
    faltan = a - d     # español que desapareció
    sobran = d - a     # texto nuevo que no estaba (casi siempre el idioma anterior que quedó pegado)
    return [{"zona": z, "texto": t[:160]} for (z, t), k in sobran.items() for _ in range(k)], \
           [{"zona": z, "texto": t[:160]} for (z, t), k in faltan.items() for _ in range(k)]


RECORRER = r"""async () => { const H = document.documentElement.scrollHeight; for (let y = 0; y < H; y += 900) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); await new Promise(r => setTimeout(r, 1500)); return document.documentElement.scrollHeight; }"""

# Índice: cada tema (lo que el lector toca), en orden
INDICE = r"""() => [...document.querySelectorAll('#cnMenu .cn-hoja a, #cnMenu .cn-hoja button')].filter(e => !e.closest('#cnLangsIdx') && e.offsetParent !== null)
  .map(e => e.textContent.replace(/\s+/g, ' ').trim()).filter(t => /[A-Za-zÁÉÍÓÚáéíóú]{3}/.test(t))"""

MARCAS = {"fr": r"\b(les|des|du|aux|avec|pour|semaine|aujourd|gratuit\w*|sondages?|votes?|lecteurs|dans|cette|être)\b",
          "de": r"\b(und|der|die|das|mit|für|kostenlos|heute|woche|nicht|eine|einen|über|wird)\b",
          "pt": r"\b(grátis|hoje|semana|não|você|são|uma|dos|das|pelo|pela|também|notícias)\b",
          "en": r"\b(the|and|with|for|today|week|free|this|that|from|news)\b"}


def elegir(pg, l):
    """Con los botones del lector: abre el Índice si está cerrado, abre su selector de idioma y elige."""
    if pg.evaluate("document.getElementById('cnMenu') && document.getElementById('cnMenu').hidden"):
        pg.click("#cnFab")
        pg.wait_for_timeout(400)
    pg.click("#cnLangsIdx .cnl-ib")
    pg.wait_for_timeout(200)
    pg.click(f"#cnLangsIdx [role=menuitemradio][data-l={l}]")


def esperar(pg, l, tope=45):
    t0 = time.time(); ult = None; quietos = 0
    while time.time() - t0 < tope:
        e = pg.evaluate(LISTO, l)
        ok = e["h"] == l and e["pend"] == 0
        if l != "es" and e["resto"] is not None:
            ok = ok and e["resto"]["l"] == l
        clave = json.dumps(e, sort_keys=True)
        quietos = quietos + 1 if (ok and clave == ult) else 0
        ult = clave
        if quietos >= 6:   # 6 lecturas seguidas iguales (1,5 s) con todo listo
            return round(time.time() - t0 - 1.5, 2), e
        pg.wait_for_timeout(250)
    return None, pg.evaluate(LISTO, l)


def escenario(b, url, ruta, rapido=False):
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, locale="es-CL",
                        user_agent="Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 comprobar-url probar-idiomas")
    aligerar(ctx)   # regla 592: idiomas sin imágenes, fuentes ni medición
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)[:200]))
    pg.goto(url, wait_until="load", timeout=120000)
    try:
        pg.wait_for_function("() => typeof window.__cnElegirIdioma === 'function' && document.getElementById('cnFab')", timeout=60000)
    except Exception:
        raise RuntimeError(f"la página no cargó la edición: {pg.title()[:80]} · {pg.url}")
    pg.wait_for_timeout(2500)
    pg.evaluate(RECORRER)
    try:   # regla 540: Ciencia y Astronomía cargan sus días anteriores aparte; la foto inicial espera a que estén (si no, «sobran» textos)
        pg.wait_for_function("() => window.__cnCaListo || !(document.getElementById('ciencia') || document.getElementById('astronomia'))", timeout=25000)
        pg.wait_for_timeout(800)
    except Exception:
        pass
    pg.click("#cnFab"); pg.wait_for_timeout(600)          # como Germán: primero entra al Índice
    foto0 = pg.evaluate(FOTO)
    idx0 = pg.evaluate(INDICE)
    resto_resp = []
    pg.on("response", lambda r: resto_resp.append([r.status, r.url.split("cofrad.es")[-1][:60]]) if "/i18n/" in r.url else None)
    pasos = []
    for l in ruta:
        t0 = time.time()
        elegir(pg, l)
        if rapido and l != "es":
            pg.wait_for_timeout(900)   # vuelve antes de que termine la traducción
            pasos.append({"l": l, "seg": None, "nota": "vuelta rápida"})
            continue
        seg, est = esperar(pg, l)
        paso = {"l": l, "seg": seg, "estado": est, "clic_ms": round((time.time() - t0) * 1000)}
        if l != "es":
            try:
                r = pg.evaluate("window.__cnRestoEstado ? window.__cnRestoEstado().sinTr.slice(0, 15) : []")
            except Exception:   # noqa: BLE001
                r = []
            idx_es = pg.evaluate(r"""(l) => [...document.querySelectorAll('#cnMenu a, #cnMenu button, #cnMenu b, #cnMenu span')]
                .filter(e => !e.children.length && !e.closest('#cnLangsIdx'))
                .map(e => e.textContent.trim()).filter(t => /\b(de la|del|las|los|para|según|semana|hoy|qué|cómo|votaciones|noticias)\b/i.test(t)).slice(0, 15)""", l)
            paso["en_espanol"] = r
            paso["indice_en_espanol"] = idx_es
            idx = pg.evaluate(INDICE)
            paso["indice_igual_al_espanol"] = [t for t in idx if t in idx0 and re.search(r"[a-záéíóú]{4}", t)][:30]
            paso["indice"] = idx[:80]
        pasos.append(paso)
    pg.wait_for_timeout(2500)
    pg.evaluate(RECORRER)
    if pg.evaluate("document.getElementById('cnMenu').hidden"):
        pg.click("#cnFab"); pg.wait_for_timeout(600)
    foto1 = pg.evaluate(FOTO)
    idx1 = pg.evaluate(INDICE)
    sobran, faltan = comparar(foto0, foto1)
    otros = [l for l in ruta if l != "es"]
    mal = [x for x in sobran if any(re.search(MARCAS[l], x["texto"], re.I) for l in otros)]
    ctx.close()
    distintos = [x for x in sobran if x["zona"] in ("efemerides",)][:10]   # regla 540: cómo quedó lo que no volvió igual
    return {"ruta": ruta, "rapido": rapido, "pasos": pasos, "quedaron_mal": mal[:60], "n_mal": len(mal), "distintos_efemerides": distintos,
            "indice_cambio": [t for t in idx1 if t not in idx0][:30], "otros_cambios": len(sobran) - len(mal),
            "no_volvieron": faltan[:20], "errores_js": errores[:10], "textos": len(foto0), "i18n": resto_resp[-30:]}


# Regla 486: el detalle de las votaciones del Congreso llega a pedido. Se abre con la página ya en otro idioma (el trozo nuevo debe
# traducirse al llegar) y se vuelve al español (debe quedar como estaba).
CG_TEXTOS = r"""(id) => { const d = document.getElementById(id); if (!d) return null;
  return [...d.querySelectorAll('.ley-tit,.ley-tog .lt-tx,.ley-pista,.tabtit b,.chip-res')].slice(0, 40).map(x => x.textContent.replace(/\s+/g, ' ').trim()).filter(t => t.length > 2); }"""
CG_ABRIR = r"""async (id) => { const b = document.querySelector('.cg-tog[aria-controls="' + id + '"]'); if (!b) return 'sin botón';
  b.scrollIntoView({block: 'center'}); if (b.getAttribute('aria-expanded') !== 'true') b.click();
  const t0 = performance.now(); while (document.querySelector('#' + id + ' .cg-det-in[data-cg-lazy]') && performance.now() - t0 < 20000) await new Promise(r => setTimeout(r, 100));
  return document.querySelector('#' + id + ' .cg-det-in[data-cg-lazy]') ? 'no llegó' : Math.round(performance.now() - t0); }"""
ES_MARCA = r"\b(votaci[oó]n|votaciones|proyecto|toca o haz clic|aprobado|rechazado|partido)\b"


def escenario_congreso(b, url, l):
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, locale="es-CL",
                        user_agent="Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 comprobar-url probar-idiomas")
    aligerar(ctx)   # regla 592: idiomas sin imágenes, fuentes ni medición
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)[:200]))
    pg.goto(url, wait_until="load", timeout=120000)
    pg.wait_for_function("() => typeof window.__cnElegirIdioma === 'function' && document.getElementById('cnFab')", timeout=60000)
    pg.wait_for_timeout(2500)
    ids = pg.evaluate("[...document.querySelectorAll('#cgw .cg-tog[aria-controls]')].map(b => b.getAttribute('aria-controls'))")
    if len(ids) < 2:
        ctx.close()
        return {"ruta": ["congreso", l], "n_mal": 0, "nota": "la edición no trae dos detalles del Congreso", "errores_js": errores[:10]}
    a, z = ids[0], ids[1]
    ms_es = pg.evaluate(CG_ABRIR, a)
    es0 = pg.evaluate(CG_TEXTOS, a) or []
    elegir(pg, l)
    seg, _ = esperar(pg, l)
    ms_l = pg.evaluate(CG_ABRIR, z)
    pg.wait_for_timeout(2000)
    seg2, _ = esperar(pg, l)
    nuevo = pg.evaluate(CG_TEXTOS, z) or []
    viejo = pg.evaluate(CG_TEXTOS, a) or []
    mal = [t for t in nuevo + viejo if re.search(ES_MARCA, t, re.I) and not re.search(MARCAS.get(l, r"$^"), t, re.I)]
    elegir(pg, "es")
    esperar(pg, "es")
    es1 = pg.evaluate(CG_TEXTOS, a) or []
    no_volvio = [t for t, u in zip(es0, es1) if sin_numeros(t) != sin_numeros(u)]
    ctx.close()
    return {"ruta": ["congreso", l, "es"], "abrir_ms": [ms_es, ms_l], "seg": [seg, seg2], "textos": len(nuevo),
            "quedaron_mal": [{"zona": "congreso", "texto": t[:160]} for t in mal[:20]], "n_mal": len(mal) + len(no_volvio) + (0 if isinstance(ms_l, int) else 1),
            "no_volvieron": no_volvio[:20], "errores_js": errores[:10]}


def ruta_de_hoy(ahora_cl, leer_ultima):
    """Regla 697 (30-12-2026): qué edición probar cuando se pide «hoy». Primero la última publicada (/edicion lleva a ella, regla 539),
    con 3 intentos. Si el sitio no responde (el 30-12 a las 00:42 dio 503), antes de las 9:00 de Chile se prueba la de ayer: la de hoy
    aún no sale (se genera cerca de las 7:00) y pedirla daba «Edición no encontrada» en las 9 pruebas."""
    import datetime as dt
    import time
    for i in range(3):
        try:
            u = leer_ultima()
            if "/edicion/" in u:
                return "/edicion/" + u.rstrip("/").rsplit("/", 1)[-1][:10]
            break
        except Exception as e:
            print("no se pudo leer la última edición:", e)
            if i < 2:
                time.sleep(10)
    dia = ahora_cl.date() - (dt.timedelta(days=1) if ahora_cl.hour < 9 else dt.timedelta(0))
    return "/edicion/" + dia.isoformat()


def main(argv):
    ruta = argv[1] if len(argv) > 1 and argv[1].startswith("/") else "/edicion/hoy"
    if ruta == "/edicion/hoy":   # la edición se pide por fecha (con «hoy» puede salir la página de espera)
        import datetime as dt
        import urllib.request
        from zoneinfo import ZoneInfo

        def leer():
            with urllib.request.urlopen(urllib.request.Request(SITIO + "/edicion", headers={"User-Agent": "CofradeNews-Vigia"}), timeout=30) as r:
                return r.geturl()
        ruta = ruta_de_hoy(dt.datetime.now(ZoneInfo("America/Santiago")), leer)
    salida = argv[argv.index("--salida") + 1] if "--salida" in argv else os.path.join(RAIZ, "datos", "idiomas-prueba.json")
    from playwright.sync_api import sync_playwright
    url = SITIO + ruta
    casos = [(["fr", "es"], False), (["fr", "es"], True), (["en", "es"], False), (["pt", "es"], False), (["de", "es"], False),
             (["fr", "de", "en", "es"], False), (["fr", "es", "fr", "es"], False)]
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for r, rap in casos:
            try:
                x = escenario(b, url, r, rap)
            except Exception as ex:   # noqa: BLE001
                x = {"ruta": r, "rapido": rap, "error": f"{type(ex).__name__}: {str(ex)[:300]}", "n_mal": -1}
            res.append(x)
            print(json.dumps({k: x.get(k) for k in ("ruta", "rapido", "n_mal", "error", "errores_js")}, ensure_ascii=False))
            for m in (x.get("quedaron_mal") or [])[:12]:
                print("   QUEDÓ MAL:", m["zona"], "·", m["texto"])
            print("   índice distinto al volver:", x.get("indice_cambio"))
            for s in x.get("pasos") or []:
                print("   paso", s.get("l"), "seg", s.get("seg"), "índice sin traducir:", s.get("indice_igual_al_espanol"))
            print("   /i18n:", x.get("i18n"))
        for l in ("fr", "de"):   # regla 486: detalle del Congreso abierto en otro idioma y vuelta al español
            try:
                x = escenario_congreso(b, url, l)
            except Exception as ex:   # noqa: BLE001
                x = {"ruta": ["congreso", l], "error": f"{type(ex).__name__}: {str(ex)[:300]}", "n_mal": -1}
            res.append(x)
            print(json.dumps({k: x.get(k) for k in ("ruta", "n_mal", "abrir_ms", "seg", "textos", "error", "errores_js", "no_volvieron")}, ensure_ascii=False))
            for m in (x.get("quedaron_mal") or [])[:12]:
                print("   QUEDÓ MAL:", m["zona"], "·", m["texto"])
        b.close()
    ok = all(x.get("n_mal") == 0 and not x.get("indice_cambio") and not x.get("errores_js") for x in res)
    out = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "url": url, "ok": ok, "casos": res}
    json.dump(out, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("IDIOMAS IDA Y VUELTA:", "OK" if ok else "CON FALLAS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
