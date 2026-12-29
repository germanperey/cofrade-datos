"""Revisión visual de la edición en 5 idiomas, desde GitHub (regla 241, 11-12-2026).

Germán (22:36) mandó la captura del Panel: «Revisión visual en 5 idiomas · 10 sin revisar por el límite diario de Cloudflare».
Causa: la revisión usaba el navegador de Cloudflare (Browser Rendering), que en el plan gratis trae pocos minutos al día; la tercera
vuelta (16:49) los encontró agotados (HTTP 429) y las 10 vistas quedaron sin revisar.
Arreglo: la misma revisión (herramientas/auditor_visual.js, sin cambios) corre aquí, en el Chromium de GitHub Actions, que es gratis
y sin ese límite. Abre la edición más nueva en ES, EN, PT, FR y DE, en computador (1280 px) y celular (390 px), le inyecta el auditor
y deja el resultado en datos/auditor-visual-gh.json (regla 256: el de Cloudflare sigue en auditor-visual.json y el Panel combina ambos). Una vista que no carga se reintenta una vez.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aligerar import aligerar   # regla 592

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITIO = os.environ.get("SITIO", "https://www.cofrad.es")
IDIOMAS = ["es", "en", "pt", "fr", "de"]
ANCHOS = [1280, 390]
JS = open(os.path.join(RAIZ, "herramientas", "auditor_visual.js"), encoding="utf-8").read()
# Regla 389 (17-12-2026): a las 09:30 UTC es-1280, es-390 y en-1280 fallaron por «carga a medias» en ambos intentos, que iban
# pegados (11 s cada uno); la vuelta de las 09:45 salió 10 de 10. El sitio tardó unos 2 minutos en servir la edición completa, así
# que antes de repetir una vista se espera ESPERA_REINTENTO segundos.
ESPERA_REINTENTO = 45
# Regla 683 (29-12-2026, Agente reparador): entre las 04:38 y las 06:41 de Chile una vista al azar (pt-390, de-1280, de-390) falló por
# «carga a medias» en los DOS intentos y la vuelta siguiente salía bien; el reparador la relanzó 3 veces. Ahora hay un tercer intento,
# más tarde (ESPERA_REINTENTO × intento), y la vista anota qué pedidos de red fallaron para ver la causa la próxima vez.
INTENTOS = 3


def reintentar(r, intento):
    """True si la vista quedó a medias y aún quedan intentos (regla 683)."""
    return intento < INTENTOS and sin_cargar(r)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 CofradeNews-AuditorVisual/1.0"


def sin_cargar(r):
    """Regla 373 (16-12-2026): la vista se leyó antes de que la edición terminara de cargar. Firma: el idioma pedido no se aplicó o el
    gráfico de monedas no existía todavía (D null). Pasó al azar en vistas distintas en cada vuelta (01:55: es-390, en-1280, en-390,
    pt-390; 02:06: solo de-390; 19:06: todo bien), así que se repite la vista una vez antes de anotarla como problema."""
    probs = r.get("problemas") or []
    if any(x.get("tipo") == "idioma" or "reading 'series'" in x.get("detalle", "") for x in probs):
        return True
    # Regla 681 (29-12-2026, Agente reparador): el traductor en vivo no alcanzó a contestar nada (en-390 a las 02:31: 241 de 250 textos
    # sin traducción, incluso los que la página trae ya traducidos dentro). Es la misma carga a medias: se repite la vista una vez.
    st = r.get("resto") or {}
    ped, sin = st.get("pedidos") or 0, st.get("sin_tr") or 0
    return any(x.get("tipo") == "idioma_mezclado" for x in probs) and ped >= 50 and sin >= 0.9 * ped


def una_vista(nav, l, ancho):
    movil = ancho < 600
    c = nav.new_context(viewport={"width": ancho, "height": 900 if not movil else 844}, device_scale_factor=1 if not movil else 2,
                        is_mobile=movil, has_touch=movil, user_agent=UA, locale={"es": "es-CL", "en": "en-US", "pt": "pt-BR", "fr": "fr-FR", "de": "de-DE"}[l])
    aligerar(c, fuentes=True)   # regla 592: sin imágenes ni medición, con la letra real
    try:
        pg = c.new_page()
        red = []   # regla 683: pedidos que fallaron (código 4xx/5xx o sin respuesta), para diagnosticar la carga a medias
        pg.on("response", lambda x: red.append(f"{x.status} {x.url[:90]}") if x.status >= 400 and len(red) < 8 else None)
        pg.on("requestfailed", lambda x: red.append(f"falló {x.url[:90]}") if len(red) < 8 else None)
        fe = os.environ.get("FECHA", "")   # solo para probar en el arnés local; en GitHub, la edición más nueva
        pg.goto(f"{SITIO}/edicion{'/' + fe if fe else ''}?voz=0&l={l}", wait_until="load", timeout=120000)
        fecha = (re.search(r"/edicion/(\d{4}-\d{2}-\d{2})", pg.url) or [None, ""])[1]
        pg.add_script_tag(content=JS)
        pg.wait_for_selector("#cnAudit", state="attached", timeout=150000)
        r = json.loads(pg.eval_on_selector("#cnAudit", "e => e.textContent"))
        out = {"ok": bool(r.get("ok")), "problemas": r.get("problemas") or [], "segundos": r.get("segundos")}
        for k in ("espanol", "resto"):   # regla 468: lista completa de párrafos en español y estado del traductor en vivo
            if r.get(k):
                out[k] = r[k]
        if red and not out["ok"]:
            out["red"] = red
        return fecha, out
    finally:
        c.close()


def main():
    from playwright.sync_api import sync_playwright   # regla 682: solo aquí, para que pruebas.py corra sin Playwright
    casos, fechas = {}, set()
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for l in IDIOMAS:
            for a in ANCHOS:
                k = f"{l}-{a}"
                for intento in range(1, INTENTOS + 1):
                    try:
                        f, r = una_vista(nav, l, a)
                        fechas.add(f); casos[k] = r
                        if reintentar(r, intento):
                            time.sleep(ESPERA_REINTENTO * intento)   # reglas 389 y 683: dar tiempo a que el sitio termine de servir la edición
                            continue   # regla 373: carga a medias, se revisa otra vez
                        break
                    except Exception as e:   # noqa: BLE001
                        casos[k] = {"ok": None, "problemas": [{"tipo": "no_revisado", "detalle": f"la vista no cargó: {str(e)[:120]}"}]}
                print(k, "OK" if casos[k]["ok"] else casos[k]["problemas"][:2], flush=True)
        nav.close()
    ahora = dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago"))
    pend = [f"{k}: {x['tipo']} · {x['detalle']}" for k, v in casos.items() if v["ok"] is False for x in v["problemas"]][:30]
    out = {"fecha": max((f for f in fechas if f), default=ahora.date().isoformat()), "hora": ahora.strftime("%H:%M"), "motor": "GitHub Actions (Chromium)",
           "casos": casos, "reparado_cache": [], "pendientes": pend}
    # 12-12-2026 (regla 256, Germán: «deja activa la revisión visual de Cloudflare, porque sirve como una segunda verificación después de
    # GitHub»): cada revisor escribe su propio archivo y el Panel los combina; así uno nunca borra lo que vio el otro.
    json.dump(out, open(os.path.join(RAIZ, "datos", "auditor-visual-gh.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sinv = sum(1 for v in casos.values() if v["ok"] is None)
    malos = sum(1 for v in casos.values() if v["ok"] is False)
    print(f"{len(casos) - sinv - malos} bien · {malos} con problemas · {sinv} sin revisar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
