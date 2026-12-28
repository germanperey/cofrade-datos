"""Lectura completa de prueba (26-12-2026): lee TODA la edición del día como un Android, sin sonido y a alta velocidad, y anota cada
frase que no está en la grabación (sonaría con la voz del aparato). Germán, 26-12-2026 17:59: «no se mantiene constante la misma voz
seleccionada... en algunos párrafos aparece una voz distinta». La prueba de uso del Auditor de voces solo escuchaba 25 segundos.

  python3 herramientas/lectura_completa.py es en pt fr de      escribe lectura-completa.json con lo que faltó por idioma
  CN_BOLSILLO=1 python3 herramientas/lectura_completa.py es    lo mismo, pero con la pantalla «apagada» apenas parte la lectura
                                                                (regla 629: debe leer todas las secciones sin esperar respuestas)
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN   # noqa: E402

SITIO = os.environ.get("SITIO", "https://www.cofrad.es")
UA = "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Mobile Safari/537.36 cofradenews-lectura"
RAPIDO = """
  (function () {
    var P = HTMLMediaElement.prototype;
    P.play = function () { var a = this; setTimeout(function () { a.dispatchEvent(new Event('playing')); setTimeout(function () { a.dispatchEvent(new Event('ended')); }, 15); }, 5); return Promise.resolve(); };
    P.pause = function () {};
    window.__cnVozPrueba = 1;   // sin silencios entre frases
    try {
      var S = window.speechSynthesis;
      S.speak = function (u) { window.__cnAparato = (window.__cnAparato || 0) + 1; setTimeout(function () { u.onstart && u.onstart(); setTimeout(function () { u.onend && u.onend(); }, 10); }, 5); };
      S.cancel = function () {};
    } catch (e) {}
  })();
"""


BOLSILLO = os.environ.get("CN_BOLSILLO") == "1"
APAGAR = """() => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); }"""


def leer(nav, f, l, limite=900):
    ctx = nav.new_context(user_agent=UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    try:
        from aligerar import aligerar
        aligerar(ctx)
    except Exception:   # noqa: BLE001
        pass
    ctx.add_init_script(RAPIDO + """
      try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'no', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); } catch (e) {}
    """ % l)
    pg = ctx.new_page()
    x = {"l": l}
    try:
        VN.abrir_con_voz(pg, f"{SITIO}/edicion/{f}" + ("" if l == "es" else f"?l={l}"))
        t0 = time.time()
        while time.time() - t0 < 40 and not pg.evaluate("() => __cnVozAPI.neuro().frases > 0"):
            pg.wait_for_timeout(500)
        pg.wait_for_timeout(4000)   # la traducción de la página termina de asentarse
        VN.preparar(pg, l)          # como quien escucha: el Turismo y el Congreso ya cargados
        pg.evaluate("() => __cnVozAPI.encender(false)")
        ult, quieto, t0 = -1, 0, time.time()
        apagada, esperas, oido = False, 0, 0
        if BOLSILLO:   # regla 629: se apaga la pantalla apenas suena la primera frase
            while time.time() - t0 < 60 and pg.evaluate("() => __cnVozAPI.neuro().uso") < 1:
                pg.wait_for_timeout(300)
            pg.evaluate(APAGAR)
            apagada = True
        while time.time() - t0 < limite:
            pg.wait_for_timeout(3000)
            if apagada:
                e = pg.evaluate("() => __cnVozAPI.estado()")
                esperas += 1 if e.get("espera") else 0
                oido += 1 if e.get("oido") else 0
            n = pg.evaluate("() => __cnVozAPI.neuro()")
            tot = n["uso"] + n["falta"]
            quieto = quieto + 1 if tot == ult else 0
            ult = tot
            if quieto >= 8 and tot > 20:
                break
        n = pg.evaluate("() => __cnVozAPI.neuro()")
        x.update({"indice": n["frases"], "grabadas": n["uso"], "otra_voz": n["falta"], "dato_anterior": n.get("aprox", 0), "faltan": n["faltan"], "aparato": n["aparato"],
                  "segundos": round(time.time() - t0)})
        if apagada:
            e = pg.evaluate("() => __cnVozAPI.estado()")
            x.update({"pantalla_apagada": True, "secciones": len(pg.evaluate("() => __cnVozAPI.secciones()")), "ultima_seccion": e.get("i"),
                      "modo_final": e.get("modo"), "esperas_vistas": esperas, "microfono_abierto": oido})
    except Exception as e:   # noqa: BLE001
        x["error"] = str(e)[:300]
    ctx.close()
    return x


def main(a):
    from playwright.sync_api import sync_playwright
    import datetime as dt
    try:
        from zoneinfo import ZoneInfo
        f = dt.datetime.now(ZoneInfo("America/Santiago")).date().isoformat()
    except Exception:   # noqa: BLE001
        f = dt.date.today().isoformat()
    f = os.environ.get("FECHA") or f
    salida = "lectura-completa.json"
    if len(a) > 2 and a[1] == "--salida":   # regla 672: el Auditor de voces lee cada idioma en su propio proceso, con tope
        salida, a = a[2], [a[0]] + a[3:]
    out = {"fecha": f, "idiomas": {}}
    with sync_playwright() as p:
        nav = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for l in (a[1:] or ["es", "en", "pt", "fr", "de"]):
            x = leer(nav, f, l)
            out["idiomas"][l] = x
            print(f"[{l}] grabadas {x.get('grabadas')} (con dato anterior {x.get('dato_anterior')}) · con otra voz {x.get('otra_voz')} · {x.get('segundos')} s {x.get('error', '')}", flush=True)
            if x.get("pantalla_apagada"):
                print(f"   PANTALLA APAGADA {l}: llegó a la sección {(x.get('ultima_seccion') or 0) + 1} de {x.get('secciones')} (modo {x.get('modo_final')}) · esperas {x.get('esperas_vistas')} · micrófono abierto {x.get('microfono_abierto')}", flush=True)
            for t in (x.get("faltan") or [])[:60]:
                print(f"   FALTA {l}: {t[:160]}", flush=True)
            for t in (x.get("aparato") or [])[:20]:
                print(f"   NO SONO {l}: {t[:160]}", flush=True)
    json.dump(out, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
