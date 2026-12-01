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


def aplicar(h):
    corr, avisos = [], []
    h, c, a = monedas(h)
    corr += c
    avisos += a
    h, c = efemeride_repetida(h)
    corr += c
    return h, corr, avisos
