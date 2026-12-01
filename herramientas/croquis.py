"""Croquis animados al pie de una sección de la edición (30-11-2026, Germán: «agregar debajo de los textos ... un banner blanco con un
GIF de 7 a 8 segundos que muestre una secuencia de un croqui ... Como las Historietas que dibujan los niños en el borde de las hojas
de un cuaderno»; «Ahora agrégalo al Newsletter, para ver cómo se visualiza»).

El dibujo se genera con herramientas/croquis_dibujo.py (todo por código, personaje propio) y se guarda en sitio/croquis/; el worker lo
sirve en /croquis/<clave>.gif y /croquis/<clave>-quieto.png con un año de caché (CROQUIS_V lo renueva). Aquí solo se inserta el banner:
al final de la sección, antes del bloque «Crecimiento de Chile» si está. Idempotente: si ya está, no hace nada.
Quien tiene activado «reducir movimiento» ve el cuadro quieto (picture + prefers-reduced-motion)."""
import re

VERSION = "3"   # 2: fondo y tinta mimetizados con la edición · 3: versión nocturna, sin hoja crema en modo oscuro
CROQUIS = {   # sección → (clave del archivo, texto alternativo, bloque ante el que va)
    "economia": ("economia", "Croquis animado: un cofrade lee el diario de economía, se sorprende con un gráfico que sube, corre con un "
                             "saco de dinero al hombro y echa una moneda a una alcancía que dice AHORRO.", '<div class="cr-bloque"'),
    # 30-11-2026 (Germán: «mostrar al personaje hablando arriba de un podio moviendo las manos y mostrar una audiencia que lo aplaude
    # y celebra con banderas»): banderas de Chile, sin partidos ni consignas
    "politica": ("politica", "Croquis animado: el cofrade de gorra da un discurso en un atril con un ancla y saluda; el público lo "
                             "aplaude y agita banderas de Chile mientras cae papel picado.", '<div class="congreso"'),
    # 01-12-2026 (Germán: «una animación similar a las dos anteriores ... con el mismo personaje, pero que muestre algo relacionado a la
    # "Tecnología, Tendencias e Innovación"»): entre la última noticia y «En cifras»
    "tecnologia": ("tecnologia", "Croquis animado: el cofrade de gorra pilotea un dron con un control remoto, en un notebook suben las "
                                 "barras de las tendencias, se le enciende una ampolleta con una idea y un robot lo celebra con señal de wifi.",
                   '<div class="cifras"'),
    # 01-12-2026 (Germán aprobó «La primera venta»): el cofrade abre su carrito, primera clienta y ¡ka-ching!
    "emprendimiento": ("emprendimiento", "Croquis animado: el cofrade abre su carrito Café Cofrade, una clienta llega caminando, le "
                                         "compra un café, la moneda cae en la caja con un ka-ching y él celebra su primera venta.",
                       '<div class="cifras"'),
    # 01-12-2026 (Germán, captura: al final, bajo «Fuentes científicas y médicas…»): el laboratorio del cofrade. None = al final de la sección
    "ciencia": ("ciencia", "Croquis animado: el cofrade mira por un microscopio y en un globo se ve una célula que se divide y la doble "
                           "hélice del ADN; grita ¡Eureka! con su matraz en alto, el monitor de pulso sube y el esqueleto de la sala lo saluda.",
                None),
    # 01-12-2026 (Germán aprobó «El edificio que crece» y marcó en captura el lugar: bajo el gráfico de «En cifras», antes de las tasas)
    "inmobiliario": ("inmobiliario", "Croquis animado: con el plano en la mano, el cofrade ve crecer un edificio piso a piso colgado de una "
                                     "grúa mientras pasan los días; en los tijerales se iza la bandera de Chile, de noche se encienden las "
                                     "ventanas y el letrero SE VENDE recibe el timbre VENDIDO.",
                     '<div class="ts-bloque" id="tasw"'),
}
CSS = ('<style id="cnCroquis" data-v="3">.cn-croquis{margin:22px 0 6px;padding:0;background:none;border:0}'
       '.cn-croquis img{display:block;width:100%;height:auto}.cn-croquis .cnq-noche{display:none}'
       ':root[data-theme="dark"] .cn-croquis .cnq-dia{display:none}:root[data-theme="dark"] .cn-croquis .cnq-noche{display:block}'
       '@media print{.cn-croquis{display:none}}</style>')


def _pic(archivo, quieto, alt, clase):
    return (f'<picture class="{clase}"><source media="(prefers-reduced-motion: reduce)" srcset="/croquis/{quieto}.png?v={VERSION}">'
            f'<img src="/croquis/{archivo}.gif?v={VERSION}" width="860" height="220" loading="lazy" decoding="async" alt="{alt}"></picture>')


def banner(clave, alt):
    """Dos versiones del mismo dibujo con el papel y la tinta de la edición: la de día y la nocturna. Solo se descarga la visible."""
    return (f'<figure class="cn-croquis" id="cnCroquis-{clave}" data-croquis="{VERSION}" data-no-tr translate="no">'
            + _pic(clave, f"{clave}-quieto", alt, "cnq-dia") + _pic(f"{clave}-noche", f"{clave}-quieto-noche", alt, "cnq-noche") + '</figure>')


def aplicar(h):
    """→ (html, correcciones, avisos)."""
    corr, avisos = [], []
    for sec, (clave, alt, antes) in CROQUIS.items():
        if f'id="cnCroquis-{clave}" data-croquis="{VERSION}"' in h:
            continue
        h = re.sub(rf'<figure class="cn-croquis" id="cnCroquis-{clave}".*?</figure>', "", h, flags=re.S)   # versión anterior
        m = re.search(rf'<section class="sec[^"]*" id="{sec}">', h)   # Ciencia trae class="sec ca-sec"
        if not m:
            avisos.append(f"croquis: no encontré la sección {sec}")
            continue
        fin = h.find("</section>", m.end())
        cr = h.find(antes, m.end(), fin) if antes else -1
        pos = cr if cr != -1 else fin
        h = h[:pos] + banner(clave, alt) + h[pos:]
        corr.append(f"croquis animado al pie de la sección {sec}")
    if corr or ('id="cnCroquis-' in h and CSS not in h):
        h = re.sub(r'<style id="cnCroquis"[^>]*>.*?</style>', "", h, flags=re.S)
        h = h.replace("</head>", CSS + "</head>", 1) if "</head>" in h else CSS + h
    return h, corr, avisos
