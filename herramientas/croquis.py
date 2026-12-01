"""Croquis animados al pie de una sección de la edición (30-11-2026, Germán: «agregar debajo de los textos ... un banner blanco con un
GIF de 7 a 8 segundos que muestre una secuencia de un croqui ... Como las Historietas que dibujan los niños en el borde de las hojas
de un cuaderno»; «Ahora agrégalo al Newsletter, para ver cómo se visualiza»).

El dibujo se genera con herramientas/croquis_dibujo.py (todo por código, personaje propio) y se guarda en sitio/croquis/; el worker lo
sirve en /croquis/<clave>.gif y /croquis/<clave>-quieto.png con un año de caché (CROQUIS_V lo renueva). Aquí solo se inserta el banner:
al final de la sección, antes del bloque «Crecimiento de Chile» si está. Idempotente: si ya está, no hace nada.
Quien tiene activado «reducir movimiento» ve el cuadro quieto (picture + prefers-reduced-motion)."""
import re

VERSION = "2"   # 2: fondo y tinta mimetizados con la edición (papel crema, tinta azul marino)
CROQUIS = {   # sección → (clave del archivo, texto alternativo)
    "economia": ("economia", "Croquis animado: un cofrade lee el diario de economía, se sorprende con un gráfico que sube, corre con un "
                             "saco de dinero al hombro y echa una moneda a una alcancía que dice AHORRO."),
}
CSS = ('<style id="cnCroquis" data-v="2">.cn-croquis{margin:22px 0 6px;padding:0;background:var(--papel,#FBF8F1);border:0}'
       '.cn-croquis img{display:block;width:100%;height:auto}'
       ':root[data-theme="dark"] .cn-croquis{background:#FBF8F1;border-radius:12px;padding:8px 10px}'   # tinta oscura: hoja crema
       '@media print{.cn-croquis{display:none}}</style>')


def banner(clave, alt):
    return (f'<figure class="cn-croquis" id="cnCroquis-{clave}" data-croquis="{VERSION}" data-no-tr translate="no">'
            f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="/croquis/{clave}-quieto.png?v={VERSION}">'
            f'<img src="/croquis/{clave}.gif?v={VERSION}" width="860" height="220" loading="lazy" decoding="async" alt="{alt}"></picture></figure>')


def aplicar(h):
    """→ (html, correcciones, avisos)."""
    corr, avisos = [], []
    for sec, (clave, alt) in CROQUIS.items():
        if f'id="cnCroquis-{clave}" data-croquis="{VERSION}"' in h:
            continue
        h = re.sub(rf'<figure class="cn-croquis" id="cnCroquis-{clave}".*?</figure>', "", h, flags=re.S)   # versión anterior
        m = re.search(rf'<section class="sec" id="{sec}">', h)
        if not m:
            avisos.append(f"croquis: no encontré la sección {sec}")
            continue
        fin = h.find("</section>", m.end())
        cr = h.find('<div class="cr-bloque"', m.end(), fin)
        pos = cr if cr != -1 else fin
        h = h[:pos] + banner(clave, alt) + h[pos:]
        corr.append(f"croquis animado al pie de la sección {sec}")
    if corr or ('id="cnCroquis-' in h and CSS not in h):
        h = re.sub(r'<style id="cnCroquis"[^>]*>.*?</style>', "", h, flags=re.S)
        h = h.replace("</head>", CSS + "</head>", 1) if "</head>" in h else CSS + h
    return h, corr, avisos
