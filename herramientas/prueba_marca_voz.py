"""Regla 411 (18-12-2026): ¿el lector enmarca en la página el párrafo que está leyendo, en cada idioma? Abre la edición como un
Android, pide varias secciones y cuenta si hay un elemento visible con la marca .cn-voz-lee. Uso: prueba_marca_voz.py F [idiomas=es,fr]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN
from playwright.sync_api import sync_playwright

JS = """() => { const m = document.querySelectorAll('.cn-voz-lee'); const e = m[0];
  const r = e ? e.getBoundingClientRect() : null;
  return { marcas: m.length, texto: e ? (e.textContent || '').trim().slice(0, 70) : '', alto: r ? Math.round(r.height) : 0,
           estado: (window.__cnVozAPI && __cnVozAPI.estado) ? __cnVozAPI.estado() : null }; }"""


def main(f, idiomas):
    with sync_playwright() as p:
        nav = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        for l in idiomas:
            ctx = nav.new_context(user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36",
                                  viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.add_init_script("try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'no', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); } catch (e) {}" % l)
            pg = ctx.new_page()
            VN.abrir_con_voz(pg, f"{VN.SITIO}/edicion/{f}" + ("" if l == "es" else f"?l={l}"))
            pg.wait_for_timeout(int(os.environ.get("ESPERA", "8000")))
            pg.evaluate("() => __cnVozAPI.encender(false)")
            if os.environ.get("MODO") == "todo":   # lectura de corrido, como una radio (lo que hace Germán)
                pg.wait_for_timeout(4000)
                pg.evaluate("() => __cnVozAPI.ordenar({ tipo: 'todo' })")
                for k in range(int(os.environ.get("MUESTRAS", "60"))):
                    pg.wait_for_timeout(3000)
                    r = pg.evaluate(JS)
                    est = r.get("estado") or {}
                    print(f"{l.upper()} t={3 * (k + 1)}s {r['marcas']}:{r['alto']}px modo={est.get('modo')} i={est.get('i')} j={est.get('j')} «{r['texto'][:45]}»", flush=True)
                pg.evaluate("() => __cnVozAPI.apagar()")
                ctx.close()
                continue
            pg.wait_for_timeout(12000)
            for o in [{"tipo": "tres"}, {"tipo": "sec", "k": 1}, {"tipo": "sec", "k": 2}, {"tipo": "sec", "k": 4}, {"tipo": "sec", "k": 8}]:
                pg.evaluate("o => __cnVozAPI.ordenar(o)", o)
                vistos = []
                for _ in range(6):
                    pg.wait_for_timeout(2500)
                    r = pg.evaluate(JS)
                    est = r.get("estado") or {}
                    vistos.append(f"{r['marcas']}:{r['alto']}px i={est.get('i')} j={est.get('j')} «{r['texto'][:40]}»")
                print(f"{l.upper()} {json.dumps(o)}", flush=True)
                for v in vistos:
                    print("    ", v, flush=True)
            pg.evaluate("() => __cnVozAPI.apagar()")
            ctx.close()
        nav.close()


if __name__ == "__main__":
    main(sys.argv[1], (sys.argv[2].split("=", 1)[1] if len(sys.argv) > 2 else "es,fr").split(","))
