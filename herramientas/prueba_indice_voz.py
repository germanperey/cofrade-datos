"""Regla 407 (18-12-2026): recorre el lector como un celular Android que pide secciones por el índice y anota cada frase que
saldría con la voz del teléfono (no grabada) o que estaba grabada pero no sonó. Uso: python3 herramientas/prueba_indice_voz.py F [l=es]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN
from playwright.sync_api import sync_playwright

ORDENES = [({"tipo": "indice"}, 30), ({"tipo": "sec", "k": 2}, 14), ({"tipo": "sig"}, 12), ({"tipo": "sec", "k": 6}, 12),
           ({"tipo": "sec", "s": 1}, 12), ({"tipo": "tres"}, 12), ({"tipo": "mas"}, 10), ({"tipo": "ant"}, 10),
           ({"tipo": "indice"}, 12), ({"tipo": "sec", "k": 9}, 12), ({"tipo": "sigue"}, 10), ({"tipo": "repite"}, 10)]


def main(f, l="es"):
    with sync_playwright() as p:
        nav = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        ctx = nav.new_context(user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36",
                              viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_init_script("try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'no', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); } catch (e) {}" % l)
        pg = ctx.new_page()
        err = []
        pg.on("pageerror", lambda e: err.append(str(e)[:160]))
        VN.abrir_con_voz(pg, f"{VN.SITIO}/edicion/{f}" + ("" if l == "es" else f"?l={l}"))
        t0 = time.time()
        while time.time() - t0 < 30 and not pg.evaluate("() => __cnVozAPI.neuro().frases > 0"):
            pg.wait_for_timeout(500)
        print("GRABACION DEL DIA:", pg.evaluate("() => __cnVozAPI.neuro().frases"), "frases", flush=True)
        pg.evaluate("() => __cnVozAPI.encender(false)")
        pg.wait_for_timeout(15000)
        for o, s in ORDENES:
            antes = pg.evaluate("() => __cnVozAPI.neuro().falta")
            pg.evaluate("o => __cnVozAPI.ordenar(o)", o)
            pg.wait_for_timeout(s * 1000)
            n = pg.evaluate("() => __cnVozAPI.neuro()")
            print(f"ORDEN {json.dumps(o)} · grabadas {n['uso']} · sin grabar {n['falta']} (+{n['falta'] - antes})", flush=True)
        n = pg.evaluate("() => __cnVozAPI.neuro()")
        print("SIN GRABAR (voz del teléfono):")
        for t in n.get("faltan") or []:
            print("  -", t[:160])
        print("GRABADAS QUE NO SONARON:", n.get("aparato"))
        print("ERRORES JS:", err[:5])
        json.dump(n, open("/tmp/indice-voz.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        nav.close()


if __name__ == "__main__":
    main(sys.argv[1], (sys.argv[2].split("=", 1)[1] if len(sys.argv) > 2 else "es"))
