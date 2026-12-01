"""Ajustes de la edición que hace la puerta antes de publicar (01-12-2026).

Germán, 01-12-2026 10:42: «3 observaciones que detecté en la edición de Hoy: (1.) El gráfico "Monedas: variación en un mes" está
incompleto; (2.) Hay 2 Efemérides que se repiten; (3.) Hay una "Feria" y un "Evento" que se iniciaron hoy, por lo tanto hay que
destacarlos». El punto 3 se resuelve en el sitio (sitio/modulos/eventos_empr.js); aquí van el 1 y el 2.

1. Monedas: el diario compara contra el MISMO día del mes anterior. Cuando ese día no tuvo dato (el 1-11-2026 fue domingo y el dólar, el
   euro y el yuan no se publican en fin de semana), la moneda quedaba «sin dato previo» y fuera del gráfico. Regla: si no hay dato ese día
   ni antes, se usa el primer dato hábil siguiente, siempre que esté a 4 días o menos. Se corrigen el gráfico (D.var_monedas) y las
   tarjetas de monedas.
2. Historia Naval: si «Hoy se conmemora» trae la misma persona o hecho que la «Efeméride naval del día», se deja una sola ficha (la de la
   Armada, más completa) y la fuente de la otra se suma a su pie («más de una fuente por noticia»).
3. Regla 119 (01-12-2026 11:12): «Uno de los titulares del Newsletter hay que corregirlo cambiándolo por otro, dado que la Alerta de
   Marejadas ya aparece con una etiqueta en el Header». Si la franja roja de alerta trae un tema (marejadas, tsunami, incendio...), ese
   tema sale de «Lo que mueve la aguja hoy» y su lugar lo toma la primera noticia de Chile (Economía, Política, Emprendimiento) que no
   repite a otra bala. Se descartan titulares con «hoy» que no sean del día, porque el «hoy» de ayer es falso hoy.
4. Regla 125 (01-12-2026 20:06): «Esta votación no está mostrando el gráfico que muestra la votación por cada Partido político y sus
   Parlamentarios». La Cámara respondió 503 al armar la edición y la ficha salió solo con el total. Si una ficha de la Cámara viene sin
   partidos y la lista oficial (datos/camara-nominal.json) ya trae una votación con los mismos Sí, No y abstenciones (una sola), la
   puerta lo avisa para rehacer la ficha ese mismo día con el generador. No inventa nada: solo avisa.
"""
import calendar
import datetime as dt
import json
import re
import unicodedata

DIAS_MAX = 4


def _num_cl(x, dec=2):
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v):
    return ("+" if v > 0 else "") + _num_cl(v, 2) + "%"


def variacion_mes(puntos):
    """→ (var %, fecha base) contra el mismo día del mes anterior o el primer dato hábil siguiente (≤ 4 días); None si no hay base."""
    pts = sorted((p for p in (puntos or []) if isinstance(p, (list, tuple)) and len(p) >= 2 and isinstance(p[1], (int, float))),
                 key=lambda p: str(p[0]))
    if len(pts) < 2:
        return None
    f, v = pts[-1]
    y, m, d = (int(x) for x in str(f)[:10].split("-"))
    y0, m0 = (y, m - 1) if m > 1 else (y - 1, 12)
    obj = dt.date(y0, m0, min(d, calendar.monthrange(y0, m0)[1]))
    previos = [p for p in pts if str(p[0])[:10] <= obj.isoformat()]
    if previos:
        f0, v0 = previos[-1]
    else:
        sig = [p for p in pts if str(p[0])[:10] > obj.isoformat() and str(p[0])[:10] < str(f)[:10]]
        if not sig or (dt.date.fromisoformat(str(sig[0][0])[:10]) - obj).days > DIAS_MAX:
            return None
        f0, v0 = sig[0]
    if not v0:
        return None
    return (v / v0 - 1) * 100, str(f0)[:10]


def _objeto_d(h):
    i = h.find("const D={")
    if i < 0:
        return None, -1, -1
    ini = i + len("const D=")
    try:
        obj, fin = json.JSONDecoder().raw_decode(h, ini)
    except ValueError:
        return None, -1, -1
    return obj, ini, fin


def monedas(h):
    corr, avisos = [], []
    D, ini, fin = _objeto_d(h)
    if not D or not isinstance(D.get("series"), dict):
        return h, corr, avisos
    nuevas, arreglos = [], {}
    for k, s in D["series"].items():
        if not isinstance(s, dict):
            continue
        r = variacion_mes(s.get("puntos"))
        if r is None:
            continue
        nuevas.append({"nombre": s.get("nombre", k), "var": round(r[0], 2)})
        arreglos[k] = r
    antes = {x.get("nombre") for x in D.get("var_monedas") or [] if isinstance(x, dict)}
    faltaban = [x["nombre"] for x in nuevas if x["nombre"] not in antes]
    if faltaban:
        viejo = '"var_monedas":' + json.dumps(D.get("var_monedas") or [], ensure_ascii=False, separators=(",", ":"))
        bloque = h[ini:fin]
        if viejo in bloque:
            bloque = bloque.replace(viejo, '"var_monedas":' + json.dumps(nuevas, ensure_ascii=False, separators=(",", ":")), 1)
            h = h[:ini] + bloque + h[fin:]
            corr.append("Monedas: el gráfico «variación en un mes» suma " + ", ".join(faltaban)
                        + " (el día base del mes anterior no tuvo dato; se usa el primer día hábil siguiente)")
        else:
            avisos.append("Monedas: no encontré var_monedas en los datos del gráfico para completarlo")
    # tarjetas «sin dato previo»
    for k, (var, f0) in arreglos.items():
        rx = re.compile(r'(<button type="button" class="moneda" data-k="' + re.escape(k) + r'"[^>]*>(?:(?!</button>).)*?)'
                        r'<span class="mf">al (\d\d-\d\d) · sin dato previo</span>', re.S)
        m = rx.search(h)
        if not m:
            continue
        cls = "sube" if var > 0 else ("baja" if var < 0 else "")
        nuevo = (f'{m.group(1)}<span class="md {cls}">{_pct(var)} en 1 mes</span>'
                 f'<span class="mf">al {m.group(2)} · vs {f0[8:10]}-{f0[5:7]}</span>')
        h = h[:m.start()] + nuevo + h[m.end():]
        corr.append(f"Monedas: la tarjeta «{k}» ahora muestra su variación del mes ({_pct(var)}, vs {f0[8:10]}-{f0[5:7]})")
    return h, corr, avisos


def _palabras(s):
    s = unicodedata.normalize("NFKD", re.sub(r"<[^>]+>", " ", s)).encode("ascii", "ignore").decode()
    return [w for w in re.findall(r"[A-Z][a-z]{2,}", s) if w not in {"Nace", "Natalicio", "Muere", "Combate", "Hoy", "Armada", "Chile"}]


def efemeride_repetida(h):
    corr = []
    m = re.search(r'<div class="card naval-dia">(.*?)</div>', h, re.S)
    if not m:
        return h, corr
    dia = m.group(1)
    tit = re.search(r"<h3>(.*?)</h3>", dia, re.S)
    if not tit:
        return h, corr
    claves = set(_palabras(tit.group(1)))
    rx = re.compile(r'<div class="card naval"><p class="etq">Hoy se conmemora[^<]*</p>\s*<h3>(.*?)</h3>(.*?)</div>', re.S)
    for c in list(rx.finditer(h)):
        comunes = claves & set(_palabras(c.group(1)))
        if len(comunes) < 2:          # dos nombres propios en común (por ejemplo «Patricio» y «Lynch»)
            continue
        fuente = re.search(r'<p class="fuente">(.*?)</p>', c.group(2), re.S)
        h = h[:c.start()] + h[c.end():]
        if fuente:
            m2 = re.search(r'(<div class="card naval-dia">.*?<p class="fuente">)(.*?)(</p>)', h, re.S)
            if m2 and fuente.group(1) not in m2.group(2):
                h = h[:m2.start()] + m2.group(1) + m2.group(2) + " · " + fuente.group(1) + m2.group(3) + h[m2.end():]
        corr.append("Historia Naval: «Hoy se conmemora» repetía la efeméride del día (" + " ".join(sorted(comunes))
                    + "); queda una sola ficha con las dos fuentes")
        break
    return h, corr


TEMAS_ALERTA = ("marejad", "tsunami", "incendio", "sistema frontal", "ola de calor", "temporal", "erupci")
_VACIAS = set("para como tras sobre entre desde hasta hacia contra porque cuando donde este esta estos estas pero sus los las del una unos unas que con por".split())


def _sin_tilde(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _palabras(t):
    return {w for w in re.findall(r"[a-z0-9ñ]{4,}", _sin_tilde(re.sub(r"<[^>]+>", " ", t))) if w not in _VACIAS}


def _candidatas(h, hoy_ddmm):
    """Titulares de Chile en Economía, Política y Emprendimiento, en ese orden."""
    for sec in ("economia", "politica", "emprendimiento"):
        m = re.search(r'<section class="sec[^"]*" id="%s">(.*?)</section>' % sec, h, re.S)
        if not m:
            continue
        cuerpo = m.group(1)
        mundo = re.search(r"<h3[^>]*>\s*Mundo\s*</h3>", cuerpo)
        if mundo:
            cuerpo = cuerpo[:mundo.start()]
        for li in re.findall(r"<li>(.*?)</li>", cuerpo, re.S):
            t = re.search(r"<strong>(.*?)</strong>", li, re.S)
            f = re.search(r'<time class="fnota">(\d\d-\d\d)</time>', li)
            if not t:
                continue
            titulo = re.sub(r"<[^>]+>", "", t.group(1)).strip()
            if re.search(r"\bhoy\b", _sin_tilde(titulo)) and (not f or f.group(1) != hoy_ddmm):
                continue
            yield titulo


def tres_sin_alerta(h):
    """Regla 119: lo que ya anuncia la franja roja no se repite como bala de «Lo que mueve la aguja hoy»."""
    al = re.search(r'<div class="alerta roja"[^>]*>(.*?)</div>', h, re.S)
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if not al or not tres:
        return h, []
    temas = [t for t in TEMAS_ALERTA if t in _sin_tilde(al.group(1))]
    if not temas:
        return h, []
    balas = re.findall(r"<li>(.*?)</li>", tres.group(2), re.S)
    quedan = [b for b in balas if not any(t in _sin_tilde(b) for t in temas)]
    if len(quedan) == len(balas):
        return h, []
    f = re.search(r'class="fecha-rep"><time datetime="\d{4}-(\d\d)-(\d\d)"', h)
    hoy_ddmm = f"{f.group(2)}-{f.group(1)}" if f else ""
    usadas = [_palabras(b) for b in quedan]
    nuevas = []
    for titulo in _candidatas(h, hoy_ddmm):
        if len(quedan) + len(nuevas) >= len(balas):
            break
        p = _palabras(titulo)
        if any(t in _sin_tilde(titulo) for t in temas) or any(len(p & u) >= 3 for u in usadas):
            continue
        usadas.append(p)
        nuevas.append(titulo.rstrip(".") + ".")
    # La bala nueva entra donde estaba la repetida, para no desordenar las demás.
    salida, it = [], iter(nuevas)
    for b in balas:
        if any(t in _sin_tilde(b) for t in temas):
            n = next(it, None)
            if n:
                salida.append(n)
        else:
            salida.append(b)
    ol = "".join(f"<li>{b}</li>" for b in salida)
    h = h[:tres.start(2)] + ol + h[tres.end(2):]
    base = f"«Lo que mueve la aguja»: sale la bala que repetía la alerta ({', '.join(temas)})"
    return h, [f"{base}; entra «{n}»" for n in nuevas] or [base]


def voto_tardio(h, ruta="datos/camara-nominal.json"):
    """Regla 125: fichas de la Cámara sin gráfico por partido cuya lista oficial ya llegó. → avisos (no cambia la edición)."""
    d, _, _ = _objeto_d(h)
    leyes = ((d or {}).get("v38") or {}).get("leyes") or []
    faltan = [x for x in leyes if isinstance(x, dict) and x.get("principal") and str(x.get("cam") or "").startswith("c")
              and not x.get("partidos")]
    if not faltan:
        return []
    try:
        nom = json.load(open(ruta, encoding="utf-8")) or {}
    except (OSError, ValueError):
        return []
    tot = {}
    for idv, filas in nom.items():
        if isinstance(filas, list):
            v = [str(f.get("voto")) for f in filas if isinstance(f, dict)]
            tot.setdefault((v.count("Sí"), v.count("No"), v.count("Abstención")), []).append(str(idv))
    avisos = []
    for x in faltan:
        ids = tot.get((x.get("si"), x.get("no"), x.get("abst")), [])
        if len(ids) == 1:
            avisos.append(f"regla 125: «{str(x.get('titulo'))[:70]}» salió sin gráfico por partido y la lista oficial ya llegó "
                          f"(votación {ids[0]}): rehacer la ficha con el generador")
    return avisos


def aplicar(h):
    corr, avisos = [], []
    h, c, a = monedas(h)
    corr += c
    avisos += a
    h, c = efemeride_repetida(h)
    corr += c
    h, c = tres_sin_alerta(h)
    corr += c
    avisos += voto_tardio(h)
    return h, corr, avisos
