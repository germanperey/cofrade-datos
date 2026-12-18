"""Regla 412: ¿el menú de idiomas queda tapado por el contenido? Abre la edición como Android, abre el menú y revisa qué elemento
queda encima de cada opción (elementFromPoint) y la cadena de capas (z-index, position, transform) de sus antepasados."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN
from playwright.sync_api import sync_playwright

JS = """() => {
  const b = document.querySelector('#cnLangs .cnl-b'); if (!b) return 'sin botón #cnLangs';
  b.click();
  const ul = document.querySelector('#cnLangs ul'); const out = {};
  out.ul = ul ? getComputedStyle(ul).backgroundColor + ' op=' + getComputedStyle(ul).opacity : 'sin ul';
  out.items = [...document.querySelectorAll('#cnLangs [role=menuitemradio]')].map(x => {
    const r = x.getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width * 0.7, r.top + r.height / 2);
    return (x.textContent || '').trim().slice(0, 12) + ' → ' + (e ? (x.contains(e) ? 'OK' : e.tagName + '.' + (e.className || '') + '#' + (e.id || '') + ' en ' + (e.closest('section,header,div[id]') || {}).id) : 'nada');
  });
  const cad = []; let n = ul;
  while (n && n !== document.documentElement) { const c = getComputedStyle(n);
    if (c.zIndex !== 'auto' || c.position !== 'static' || c.transform !== 'none' || c.filter !== 'none' || c.isolation !== 'auto' || c.contain !== 'none' || (c.backdropFilter && c.backdropFilter !== 'none') || c.contentVisibility !== 'visible' || parseFloat(c.opacity) < 1)
      cad.push(n.tagName + '#' + n.id + '.' + String(n.className).slice(0, 40) + ' z=' + c.zIndex + ' pos=' + c.position + ' tr=' + c.transform.slice(0, 20) + ' op=' + c.opacity + ' cont=' + c.contain + ' cv=' + c.contentVisibility);
    n = n.parentElement; }
  out.capas = cad;
  return out; }"""


def main(f):
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(user_agent=VN.UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx.add_init_script("try { localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); localStorage.setItem('cn-voz', JSON.stringify({ e: 'no' })); } catch (e) {}")
        pg = ctx.new_page()
        for url in (f"{VN.SITIO}/edicion/{f}", f"{VN.SITIO}/"):
            pg.goto(url, wait_until="load", timeout=120000)
            pg.wait_for_timeout(6000)
            r = pg.evaluate(JS)
            print("URL", url)
            if isinstance(r, str):
                print("  ", r); continue
            print("  fondo del menú:", r["ul"])
            for x in r["items"]:
                print("  ", x)
            for c in r["capas"]:
                print("   capa:", c)
            pg.screenshot(path=f"/tmp/menu-{'portada' if url.endswith('/') else 'edicion'}.png")
        nav.close()


if __name__ == "__main__":
    main(sys.argv[1])
