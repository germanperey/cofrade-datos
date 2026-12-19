"""Diagnóstico (solo informa): ¿se ve el botón flotante «Índice» (#cnFab) en cada idioma? Abre la edición como Android con ?l=<idioma>
y cambiando el idioma desde el menú, y reporta la caja del botón, su estilo y qué elemento queda encima."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN
from playwright.sync_api import sync_playwright

JS = """() => {
  const f = document.getElementById('cnFab'); if (!f) return {fab: 'NO EXISTE'};
  const r = f.getBoundingClientRect(), c = getComputedStyle(f);
  const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  const cad = []; let n = f; while (n && n !== document.documentElement) { const k = getComputedStyle(n);
    if (k.display === 'none' || k.visibility !== 'visible' || +k.opacity < 1 || k.transform !== 'none' || k.translate !== 'none') cad.push(n.tagName + '#' + n.id + '.' + String(n.className).slice(0, 30) + ' disp=' + k.display + ' vis=' + k.visibility + ' op=' + k.opacity + ' tr=' + k.transform.slice(0, 40) + ' tl=' + k.translate);
    n = n.parentElement; }
  return {lang: document.documentElement.lang, html: document.documentElement.className.slice(0, 200), padre: f.parentElement && (f.parentElement.tagName + '#' + f.parentElement.id),
    caja: [r.left, r.top, r.width, r.height].map(Math.round).join(','), vh: innerHeight, disp: c.display, vis: c.visibility, op: c.opacity, z: c.zIndex, tr: c.transform, tl: c.translate,
    encima: e ? (f.contains(e) ? 'OK' : e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 40)) : 'nada (fuera de pantalla)', cadena: cad,
    vars: ['--cn-conth', '--cn-vozh', '--cn-radh'].map(v => v + '=' + getComputedStyle(document.documentElement).getPropertyValue(v)).join(' ')}; }"""


def ver(pg, rot):
    pg.wait_for_timeout(5000)
    print(rot, pg.evaluate(JS))
    pg.mouse.wheel(0, 2500); pg.wait_for_timeout(2500)
    print(rot, "(tras bajar)", pg.evaluate(JS))


def contexto(nav, extra=""):
    ctx = nav.new_context(user_agent=VN.UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    ctx.add_init_script("try { localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); localStorage.setItem('cn-voz', JSON.stringify({ e: 'no' }));" + extra + " } catch (e) {}")
    return ctx


def main(f):
    with sync_playwright() as p:
        nav = p.chromium.launch()
        os.makedirs("capturas-diag", exist_ok=True)
        for etiqueta, extra in ():   # ya revisado el 19-12: el botón sigue visible
          for _ in (("lector nuevo", ""), ("lector con voz", " localStorage.setItem('cn-voz', JSON.stringify({ e: 'si' }));")):
            ctx = nav.new_context(user_agent=VN.UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
            ctx.add_init_script("try {" + extra + " } catch (e) {}")
            pg = ctx.new_page()
            pg.goto(f"{VN.SITIO}/edicion/{f}", wait_until="load", timeout=120000)
            ver(pg, f"[{etiqueta}, español]")
            for l in ("de", "fr"):
                r = pg.evaluate("""(l) => { const b = document.querySelector('#cnLangs .cnl-b'); if (!b) return 'sin menú'; b.click();
                  const it = [...document.querySelectorAll('#cnLangs [role=menuitemradio]')].find(x => (x.getAttribute('data-l') || x.getAttribute('lang') || x.textContent).toLowerCase().includes(l));
                  if (!it) return 'sin opción ' + l; it.click(); return 'elegido ' + l; }""", l)
                print(r); ver(pg, f"[{etiqueta} → {l}]")
                print(f"[{etiqueta} → {l}] fijos", pg.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => { const c = getComputedStyle(e); return c.position === 'fixed' && e.offsetWidth > 30 && e.offsetHeight > 20 && c.display !== 'none' && c.visibility === 'visible'; })
                    .map(e => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 30) + ' «' + (e.textContent || '').trim().slice(0, 25) + '» y=' + Math.round(e.getBoundingClientRect().top) + ' h=' + Math.round(e.getBoundingClientRect().height)).slice(0, 15)"""))
                pg.screenshot(path=f"capturas-diag/{etiqueta.replace(' ', '-')}-{l}.png")
            ctx.close()
        for l in ():   # portada (ya revisada: no tiene botón Índice en ningún idioma)
            ctx = contexto(nav, f" localStorage.setItem('cofrade-idioma', '{l}');")
            pg = ctx.new_page()
            pg.goto(f"{VN.SITIO}/", wait_until="load", timeout=120000)
            pg.wait_for_timeout(12000)
            print(f"[portada {l}]", pg.evaluate("""() => ({fab: !!document.getElementById('cnFab'), menu: !!document.getElementById('cnMenu'), idx: !!document.getElementById('cnIdx'),
              lang: document.documentElement.lang, fijos: [...document.querySelectorAll('body *')].filter(e => { const c = getComputedStyle(e); return c.position === 'fixed' && e.offsetWidth > 30 && e.offsetHeight > 20 && c.display !== 'none' && c.visibility === 'visible'; })
                .map(e => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 30) + ' «' + (e.textContent || '').trim().slice(0, 25) + '» ' + Math.round(e.getBoundingClientRect().top)).slice(0, 15),
              scripts: [...document.scripts].map(s => (s.src || '').replace(/^https?:..[^/]+/, '')).filter(Boolean).slice(0, 25)})"""))
            ctx.close()
        for l in ():
            for pre, url in ():
                ctx = contexto(nav, f" localStorage.setItem('cofrade-idioma', '{l}');" if "guardado" in pre else "")
                pg = ctx.new_page()
                pg.goto(url, wait_until="load", timeout=120000)
                ver(pg, f"[{pre} {l}]")
                ctx.close()
        for l in ("es", "en", "pt", "fr", "de"):
            ctx = nav.new_context(user_agent=VN.UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
            ctx.add_init_script("try { localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); localStorage.setItem('cn-voz', JSON.stringify({ e: 'no' })); } catch (e) {}")
            pg = ctx.new_page()
            pg.goto(f"{VN.SITIO}/edicion/{f}?l={l}", wait_until="load", timeout=120000)
            ver(pg, f"[?l={l}]")
            pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(6000)
            print(f"[?l={l}] texto en bucle (regla 426):", pg.evaluate(r"""() => { const t = document.body.innerText, m = t.match(/([A-Za-zÀ-ÿ]{2,25}?)\1{4,}/g) || [];
              return m.length + (m.length ? ' · ' + m.slice(0, 3).map(x => x.slice(0, 40)).join(' | ') : ''); }"""))
            ctx.close()
        ctx = nav.new_context(user_agent=VN.UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx.add_init_script("try { localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); localStorage.setItem('cn-voz', JSON.stringify({ e: 'no' })); } catch (e) {}")
        pg = ctx.new_page()
        pg.goto(f"{VN.SITIO}/edicion/{f}", wait_until="load", timeout=120000)
        ver(pg, "[menú, antes]")
        for l in ("de", "fr", "es"):
            r = pg.evaluate("""(l) => { const b = document.querySelector('#cnLangs .cnl-b'); if (!b) return 'sin menú'; b.click();
              const it = [...document.querySelectorAll('#cnLangs [role=menuitemradio]')].find(x => (x.getAttribute('data-l') || x.getAttribute('lang') || x.textContent).toLowerCase().includes(l));
              if (!it) return 'sin opción ' + l; it.click(); return 'elegido ' + l; }""", l)
            print(r); ver(pg, f"[menú → {l}]")
        for l in ("de", "fr", "pt", "es"):   # desde el selector de idioma DENTRO del Índice (lo que hace el lector en el celular)
            r = pg.evaluate("""(l) => { const f = document.getElementById('cnFab'); if (!f) return 'sin cnFab'; f.click();
              const b = document.querySelector('#cnLangsIdx .cnl-ib'); if (!b) return 'sin selector dentro del índice'; b.click();
              const it = [...document.querySelectorAll('#cnLangsIdx [role=menuitemradio]')].find(x => (x.getAttribute('data-l') || x.getAttribute('lang') || x.textContent).toLowerCase().includes(l));
              if (!it) return 'sin opción ' + l; it.click(); const M = document.getElementById('cnMenu');
              return 'elegido en el índice ' + l + ' · menú ' + (M ? (M.hidden ? 'cerrado' : 'abierto') : '?') + ' · body ' + document.body.className.slice(0, 120) + ' · overflow ' + getComputedStyle(document.body).overflow; }""", l)
            print(r); ver(pg, f"[índice → {l}]")
            pg.evaluate("() => { const M = document.getElementById('cnMenu'); if (M && !M.hidden) { const x = M.querySelector('[data-cerrar]'); if (x) x.click(); } }")
            pg.wait_for_timeout(1500); print(f"[índice → {l}] (tras cerrar)", pg.evaluate(JS))


if __name__ == "__main__":
    main(sys.argv[1])
