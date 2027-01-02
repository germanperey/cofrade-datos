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
5. Regla 135 (02-12-2026 18:29): «En modo Nocturno no se aprecian bien las líneas del gráfico, y cuando pasas el cursor por encima de
   alguna de las líneas del gráfico debes marcar en la ventana emergente el nombre de la ciudad con una marca de agua detrás en toda la
   línea horizontal». «Máximas de la semana en todas las ciudades» (gClimaTodas): líneas más gruesas, cuadrícula tenue en modo nocturno,
   guía vertical fina en vez del bloque sombreado, y la ciudad más cercana al cursor se resalta en el gráfico (las demás se atenúan) y
   en la ventana emergente con una franja de su color en toda la fila.
6. Regla 136 (misma fecha): «En "Proyección de tasas a 12 meses" el texto que antecede al gráfico tiene fondo blanco; debe tener el
   mismo color de fondo del Newsletter». El recuadro .ts-kpi queda sin fondo propio (conserva la línea dorada).
7. Regla 137 (misma fecha): «En "Chile en la astronomía mundial" hay varias etiquetas, pero están desordenadas por fecha». Las tarjetas
   se ordenan por año, de la más antigua a la más reciente; «Hoy» va con el año en curso, después de las de ese año.
8. Regla 140 (04-12-2026 13:03, Germán: «verifica si la sección "Sismos de las últimas 24 horas" funciona bien, porque no ha registrado
   ningún Sismo en Chile los últimos 3 días»). Desde el 01-12 el catálogo del USGS dejó de recibir los sismos de Chile y el boletín
   dijo «No hubo sismos» tres días, mientras el CSN registraba decenas. El robot lee ahora el catálogo oficial del CSN; si la edición
   salió sin sismos o con el USGS, la puerta rehace la sección, el dato del mapa y la ficha de «Hoy en 60 segundos» con el CSN.
9. Regla 141 (04-12-2026 13:11, Germán, con captura marcada «MODIFICAR»): la franja bajo los botones («Reporte del viernes 4 de
   diciembre de 2026 · Generado: 06:03 (hora de Santiago)») dice ahora «Chile, país de paisajes y oportunidades para disfrutar e
   invertir» (en inglés: «Chile, a land of landscapes and opportunities to enjoy and invest in»). La fecha queda guardada en
   data-fecha porque la voz la lee de ahí.
"""
import calendar
import datetime as dt
import json
import html as H
import re
import os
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


# Regla 185 (10-12-2026 10:32, Germán: «Recuerda que al comienzo siempre debe nombrar las 5 noticias principales del día, y sólo muestra
# 3»). La tarea de la mañana escribió 3 balas y la puerta solo frenaba bajo 3. Si «Lo que mueve la aguja hoy» trae menos de 5, la puerta
# la completa con titulares de la misma edición, en el orden de la regla 49: economía de Chile, emprendimiento, tecnología, ciencia,
# política y economía mundial. Cada bala nueva lleva su medio entre paréntesis, no repite a otra (3 palabras en común) ni el tema de
# la franja roja, y no usa titulares con «hoy» que no sean del día. Se prefieren las notas de hoy o de ayer.
AGUJA_N = 5
AGUJA_FUENTES = (("economia", True), ("emprendimiento", True), ("tecnologia", False), ("ciencia", False), ("politica", True),
                 ("economia", None))


def _notas_aguja(h, sec, chile, hoy_ddmm, ayer_ddmm):
    m = re.search(r'<section class="sec[^"]*" id="%s">(.*?)</section>' % sec, h, re.S)
    if not m:
        return []
    cuerpo = m.group(1)
    mundo = re.search(r"<h3[^>]*>\s*Mundo\s*</h3>", cuerpo)
    if mundo and chile is True:
        cuerpo = cuerpo[:mundo.start()]
    elif chile is None:
        cuerpo = cuerpo[mundo.end():] if mundo else ""
    out = []
    for li in re.findall(r"<li>(.*?)</li>", cuerpo, re.S):
        t = re.search(r"<strong>(.*?)</strong>", li, re.S)
        f = re.search(r'<time class="fnota">(\d\d-\d\d)</time>', li)
        a = re.search(r'<em class="fuente">.*?<a [^>]*>(.*?)</a>', li, re.S)
        if not t or not f or f.group(1) not in (hoy_ddmm, ayer_ddmm):
            continue
        titulo = H.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip().rstrip(".")
        if re.search(r"\bhoy\b", _sin_tilde(titulo)) and f.group(1) != hoy_ddmm:
            continue
        medio = H.unescape(re.sub(r"<[^>]+>", "", a.group(1))).strip() if a else ""
        out.append((f.group(1) != hoy_ddmm, (titulo, medio)))
    return [x[1] for x in sorted(out, key=lambda x: x[0])]   # primero las de hoy, en su orden


def _raices(t):
    """Regla 366: raíces (5 letras) de las palabras con contenido, incluidas siglas como IFE; «aprueba» y «aprobó» cuentan igual."""
    t = _sin_tilde(re.sub(r"<[^>]+>", " ", H.unescape(t)))
    t = re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\.?\s*$", "", t.strip())   # sin el medio del final
    return {w[:5] for w in re.findall(r"[a-z0-9ñ]{3,}", t) if w not in _VACIAS and w not in ("hoy", "ayer", "tras", "anuncia", "anuncio")}


def _cifras_bala(t):
    t = re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\.?\s*$", "", re.sub(r"<[^>]+>", " ", H.unescape(t)).strip())
    return set(re.findall(r"\d+(?:[.,]\d+)?", t))


def _mismo_hecho(a, b):
    na, nb = _cifras_bala(a), _cifras_bala(b)
    if na and nb and not (na & nb):   # las dos traen cifras y ninguna coincide: son hechos distintos
        return False
    ra, rb = _raices(a), _raices(b)
    comun = ra & rb
    return len(comun) >= 3 or (len(comun) >= 2 and len(comun) >= 0.4 * min(len(ra), len(rb)))


def _bala_limpia(li):
    """Regla 366: deshace envolturas repetidas «<span><span>…</span> (Medio)</span> (Medio)» que dejaba una corrección aplicada dos veces."""
    x = li
    for _ in range(6):
        m = re.fullmatch(r"\s*<span>(.*)</span>\s*(\((?:[^()]|\([^()]*\))+\)\.?)\s*", x, re.S)
        if not m or "<span>" not in m.group(1):
            break
        x = m.group(1)
    return x


def aguja_sin_repetidas(h):
    """Regla 366 (15-12-2026, Germán: «Hoy muestra 3 noticias en vez de 5»): limpia balas envueltas dos veces y saca la bala que cuenta
    el mismo hecho que otra anterior (después aguja_cinco la reemplaza por otra noticia)."""
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if not tres:
        return h, []
    balas = re.findall(r"<li>(.*?)</li>", tres.group(2), re.S)
    corr, quedan = [], []
    for b in balas:
        lb = _bala_limpia(b)
        if lb != b:
            corr.append("«Lo que mueve la aguja»: bala con el medio repetido, limpiada")
        if any(_mismo_hecho(lb, q) for q in quedan):
            corr.append(f"«Lo que mueve la aguja»: sale una bala que repetía otra («{texto_li(lb)[:60]}…»)")
            continue
        quedan.append(lb)
    if not corr:
        return h, []
    return h[:tres.start(2)] + "".join(f"<li>{b}</li>" for b in quedan) + h[tres.end(2):], corr


def texto_li(li):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", li))).strip()


# Regla 440 (20-12-2026 03:06, Germán: «para las 5 principales noticias del día, ahí nunca vamos a colocar una noticia de una comuna,
# porque no es algo que le atañe y que sea de interés general para toda la audiencia... salvo que fuera algo muy inusitado... por
# ejemplo, falleció el alcalde»). Una bala que cuenta una actividad municipal (feria, concierto, taller, operativo, entrega a vecinos)
# sale de «Lo que mueve la aguja hoy» y aguja_cinco la reemplaza por una noticia nacional. Lo de alto impacto (muerte, destitución,
# tragedia, emergencia) sí puede quedar.
_RX_MUNI = re.compile(r"\b(municipalidad|municipio|municipal|alcalde|alcaldesa|concejo municipal|concejal)", re.I)
_RX_LOCAL_ACT = re.compile(r"\b(feria|ferias|taller|talleres|operativo|actividad|actividades|concierto|plaza|plazas|festival|celebraci|fiesta|"
                           r"panorama|juguetes|junta de vecinos|juntas de vecinos|cicletada|corrida|pasacalle|encendido|show|campeonato|"
                           r"navide|pesebre|cine al aire|teatro|exposici|muestra|inscripci|postulaci|beneficio|subsidio comunal|"
                           r"operativos|vacunaci|limpieza|poda|bacheo|pavimentaci|obras de|corte de calles|cortes de calles|aniversario)", re.I)
_RX_ALTO_IMPACTO = re.compile(r"\b(falleci|fallece|muere|murio|murió|muerte|asesin|destitu|renuncia|formaliz|detenid|tragedia|catastrofe|"
                              r"catástrofe|terremoto|sismo|tsunami|aluvi|incendio forestal|evacua|emergencia|alerta roja|muertos|"
                              r"heridos|desaparecid)", re.I)
_COMUNAS = None


def _comunas():
    global _COMUNAS
    if _COMUNAS is None:
        try:
            d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sitio", "modulos", "comunas_cl.json"), encoding="utf-8"))
            # se excluyen las 16 capitales regionales y Santiago: aparecen en noticias nacionales
            grandes = {"santiago", "valparaiso", "concepcion", "antofagasta", "temuco", "rancagua", "talca", "arica", "iquique",
                       "la serena", "puerto montt", "punta arenas", "coyhaique", "valdivia", "chillan", "copiapo"}
            _COMUNAS = [c[0] for c in d.get("comunas", []) if _sin_tilde(c[0]).lower() not in grandes and len(c[0]) > 3]
        except Exception:  # noqa: BLE001
            _COMUNAS = []
    return _COMUNAS


def es_noticia_comunal(t):
    """Regla 440: ¿la bala cuenta algo local de una comuna (actividad, servicio municipal) y no algo de alto impacto?"""
    t = texto_li(t) if "<" in t else t
    if _RX_ALTO_IMPACTO.search(t) or not _RX_LOCAL_ACT.search(t):
        return False
    if _RX_MUNI.search(t):
        return True
    st = _sin_tilde(t).lower()
    return any(re.search(r"\b" + re.escape(_sin_tilde(c).lower()) + r"\b", st) for c in _comunas())


def aguja_sin_comunas(h):
    """Regla 440: saca de «Lo que mueve la aguja hoy» las noticias de una comuna (después aguja_cinco completa las 5)."""
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if not tres:
        return h, []
    balas = re.findall(r"<li>(.*?)</li>", tres.group(2), re.S)
    quedan = [b for b in balas if not es_noticia_comunal(b)]
    if len(quedan) == len(balas):
        return h, []
    corr = [f"«Lo que mueve la aguja»: sale una noticia comunal, no es de interés nacional («{texto_li(b)[:60]}…»)" for b in balas if b not in quedan]
    return h[:tres.start(2)] + "".join(f"<li>{b}</li>" for b in quedan) + h[tres.end(2):], corr


AGUJA_VIEJA = re.compile(r"(<h2[^>]*>)\s*Las (?:3|tres) (?:noticias )?(?:principales )?del d[ií]a\s*(</h2>)", re.I)


def aguja_titulo(h):
    """Regla 640 (27-12-2026, Germán): la sección se llama «Lo que mueve la aguja hoy» y trae las 5 noticias principales; «Las 3 del día» no existe."""
    h2, n = AGUJA_VIEJA.subn(lambda m: m.group(1) + "Lo que mueve la aguja hoy" + m.group(2), h)
    return h2, (["regla 640: el título «Las 3 del día» pasa a «Lo que mueve la aguja hoy»"] if n else [])


def aguja_cinco(h):
    """Regla 185: «Lo que mueve la aguja hoy» siempre con 5 balas."""
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if not tres:
        return h, []
    balas = re.findall(r"<li>(.*?)</li>", tres.group(2), re.S)
    if len(balas) >= AGUJA_N:
        return h, []
    f = re.search(r'class="fecha-rep"><time datetime="(\d{4})-(\d\d)-(\d\d)"', h)
    if not f:
        return h, []
    import datetime as _dt
    d = _dt.date(int(f.group(1)), int(f.group(2)), int(f.group(3)))
    hoy_ddmm, ayer_ddmm = d.strftime("%d-%m"), (d - _dt.timedelta(days=1)).strftime("%d-%m")
    al = re.search(r'<div class="alerta roja"[^>]*>(.*?)</div>', h, re.S)
    temas = [t for t in TEMAS_ALERTA if al and t in _sin_tilde(al.group(1))]
    usadas = [_palabras(b) for b in balas]
    nuevas = []
    for sec, chile in AGUJA_FUENTES:
        for titulo, medio in _notas_aguja(h, sec, chile, hoy_ddmm, ayer_ddmm):
            if len(balas) + len(nuevas) >= AGUJA_N:
                break
            p = _palabras(titulo)
            if es_noticia_comunal(titulo):   # regla 440: tampoco entra al completar
                continue
            if any(t in _sin_tilde(titulo) for t in temas) or any(len(p & u) >= 3 for u in usadas) \
                    or any(_mismo_hecho(titulo, b) for b in balas + [t for t, _ in nuevas]):   # regla 366
                continue
            usadas.append(p)
            nuevas.append((titulo, medio))
            break   # una por sección, para que las 5 cubran temas distintos
    if not nuevas:
        return h, []
    # El titular va solo dentro de su <span>: así encuentra la traducción que la edición ya trae para esa nota (en los 5 idiomas);
    # el medio queda fuera, igual en todos los idiomas.
    ol = tres.group(2) + "".join(f"<li><span>{H.escape(t, quote=False)}</span>" + (f" ({H.escape(m, quote=False)})." if m else ".") + "</li>"
                                 for t, m in nuevas)
    h = h[:tres.start(2)] + ol + h[tres.end(2):]
    return h, [f"«Lo que mueve la aguja»: traía {len(balas)} balas; entra «{t}» ({m})" for t, m in nuevas]


# Regla 214 (11-12-2026 07:57, Germán: «Nuevamente los Auditores y el Centinela no están funcionando adecuadamente, porque no se
# anticipan a los errores, y tampoco los reparan oportunamente»). La tarea de la mañana escribió las 5 balas de «Lo que mueve la aguja
# hoy» sin su medio entre paréntesis. La puerta lo detectó pero solo lo anotó como grave, y una bala que terminaba en «(−1,38%).»
# pasaba como si tuviera medio. Ahora la puerta repara: busca en la misma edición la nota de donde sale cada bala (al menos 3 palabras
# en común, o 2 si una es un nombre propio) y le agrega el medio de esa nota. El texto de la bala queda intacto dentro de su <span>,
# así conserva su traducción en los 5 idiomas. Si no encuentra la nota con seguridad, no inventa: deja la bala y la puerta avisa.
MEDIO_RE = re.compile(r"\(((?:[^()]|\([^()]{1,30}\)){2,70})\)\.?(?:\s*\+\s*[^()]{2,120})?$")   # regla 366: admite «(La Tercera (Pulso))»


def bala_con_medio(b):
    """True si la bala termina con un medio entre paréntesis (no una cifra como «(−1,38%)»)."""
    m = MEDIO_RE.search(b.strip())
    return bool(m) and bool(re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{2,}", m.group(1))) and "%" not in m.group(1)


def _notas_con_medio(h):
    out = []
    for li in re.findall(r"<li>(.*?)</li>", h, re.S):
        a = re.search(r'<em class="fuente">.*?<a [^>]*>(.*?)</a>', li, re.S)
        t = re.search(r"<strong>(.*?)</strong>", li, re.S)
        if not a or not t:
            continue
        medio = H.unescape(re.sub(r"<[^>]+>", "", a.group(1))).strip()
        medio = re.sub(r",\s*\d{1,2}-[a-z]{3}-\d{4}$", "", medio)
        if not medio or len(medio) > 60:
            continue
        cuerpo = H.unescape(re.sub(r"<[^>]+>", " ", t.group(1) + " " + (re.search(r"</strong>\s*<span>(.*?)</span>", li, re.S) or [None, ""])[1]))
        out.append((H.unescape(re.sub(r"<[^>]+>", " ", t.group(1))), cuerpo, medio))
    return out


def _datos_con_medio(h):
    """Regla 246 (12-12-2026 07:30, Germán con el Semáforo en rojo: «Corregir urgente!!»). Una bala de cifras (por ejemplo «El petróleo
    Brent cayó 6% y cerró en US$84,77…») no viene de una noticia con <strong> y <em class="fuente">, sino de una tabla de indicadores
    o de los datos de mercados de la edición. Aquí se juntan esas filas con su medio: filas de tabla con enlace y los datos JSON con
    «fuente». Solo se usan si la bala comparte con la fila una cifra exacta y un nombre propio."""
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        a = re.findall(r"<a [^>]*>(.*?)</a>", tr, re.S)
        if not a:
            continue
        medio = H.unescape(re.sub(r"<[^>]+>", "", a[-1])).strip()
        if medio and len(medio) <= 40 and not re.search(r"^(ver|fuente|link|enlace)$", medio, re.I):
            out.append((H.unescape(re.sub(r"<[^>]+>", " ", tr)), medio))
    for m in re.finditer(r'\{"nombre":"([^"]{2,60})","valor":([\d.]+)[^{}]*?"fuente":"([^"]{2,60})"', h):
        v = m.group(2)
        out.append((f"{m.group(1)} {v} {v.replace('.', ',')}", m.group(3)))
    return out


def _cifras(t):
    return {x.replace(".", ",") for x in re.findall(r"\d+[.,]\d+", t) if len(x) >= 4}


def _medio_en_titulares(pb, propios, ruta=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos", "titulares.json")):
    try:
        T = json.load(open(ruta, encoding="utf-8")).get("secciones") or {}
    except (OSError, ValueError):
        return None
    mejor, puntos = None, 0
    for v in T.values():
        for x in (v or {}).get("notas") or []:
            t = (x.get("titulo") or "") + " " + (x.get("resumen") or "")[:300]
            comun = pb & _palabras(t)
            if len(comun) >= 4 and any(_sin_tilde(w) in comun for w in propios) and len(comun) > puntos:
                medio = re.sub(r"\s*\(.*?\)\s*$", "", x.get("fuente") or "").split(" · ")[0].strip()
                if medio and len(medio) <= 40 and not re.search(r"\b(RSS|Bing|Google|GitHub|Exa)\b", medio):
                    mejor, puntos = medio, len(comun)
    return mejor


def aguja_medios(h):
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if not tres:
        return h, []
    notas = _notas_con_medio(h)
    corr, ol = [], tres.group(2)
    for li in re.findall(r"<li>(.*?)</li>", tres.group(2), re.S):
        texto = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", li))).strip()
        if len(texto) <= 20 or bala_con_medio(texto):
            continue
        cuerpo = texto.split(":", 1)[1] if ":" in texto[:25] else texto
        pb = _palabras(cuerpo)
        propios = {w for w in re.findall(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{4,}", cuerpo)}
        mejor, puntos = None, 0
        for titulo, todo, medio in notas:
            comun = pb & _palabras(todo)
            p = len(comun) + (1 if any(w in titulo for w in propios) else 0)
            if (len(comun) >= 3 or (len(comun) >= 2 and any(_sin_tilde(w) in comun for w in propios))) and p > puntos:
                mejor, puntos = medio, p
        if not mejor:   # regla 246: bala de cifras; se busca la misma cifra y el mismo nombre en tablas y datos de mercados
            cif = _cifras(cuerpo)
            for fila, medio in (_datos_con_medio(h) if cif else []):
                if cif & _cifras(fila) and any(_sin_tilde(w).lower() in _sin_tilde(fila).lower() for w in propios):
                    mejor = medio
                    break
        if not mejor:   # regla 246, último recurso: el mismo hecho en los titulares que GitHub leyó esa mañana (más de 400 medios)
            mejor = _medio_en_titulares(pb, propios)
        if not mejor:
            continue
        nuevo = (li if li.lstrip().startswith("<span>") and li.rstrip().endswith("</span>") else f"<span>{li.strip()}</span>") + f" ({H.escape(mejor, quote=False)})"
        ol = ol.replace(f"<li>{li}</li>", f"<li>{nuevo}</li>", 1)
        corr.append(f"«Lo que mueve la aguja»: la bala «{cuerpo.strip()[:50]}…» recibe su medio ({mejor})")
    if not corr:
        return h, []
    return h[:tres.start(2)] + ol + h[tres.end(2):], corr


# Regla 186 (10-12-2026 10:36, Germán: «si una noticia tiene más de una fuente, ojalá citar 2 o 3 fuentes, porque eso le da mayor sustento
# y también es una forma de inhibir de que esa fuente el día de mañana nos bloqueen»). Cada noticia de la edición se cruza con los
# titulares que se leyeron esa mañana (datos/titulares.json, más de 400 medios). Si otro medio publicó la MISMA noticia, su enlace se
# suma al pie (hasta 3 medios en total). Para no atribuirle a un medio algo que no publicó, el cruce es estricto: al menos 3 palabras
# del titular coinciden con el titular del otro medio, y al menos la mitad de las palabras del titular están en su titular o bajada.
# Mismo dominio no cuenta como otra fuente. Las balas de «Lo que mueve la aguja hoy» citan los mismos medios que su noticia.
FUENTES_MAX = 3
SECS_FUENTES = ("economia", "politica", "emprendimiento", "tecnologia", "ciencia", "inmobiliario", "deportes", "conflictos",
                "entretenimiento", "astronomia", "industrias", "chilenos-mundo")


def _dominio(u):
    from urllib.parse import urlparse
    d = urlparse(u or "").netloc.lower()
    return d[4:] if d.startswith("www.") else d


MEDIO_NOMBRE = {"infobae": "Infobae", "la discusion": "La Discusión", "yahoo finanzas": "Yahoo Finanzas", "bbc news": "BBC News"}


def _medio(fuente):
    m = re.sub(r"\s*\([^)]*\)", "", str(fuente or "").split(" · ")[0]).strip()
    k = _sin_tilde(m)
    for pre, nombre in MEDIO_NOMBRE.items():
        if k.startswith(pre):
            return nombre
    return m


def _cruzar(titulo, bajada, propio, notas):
    w, ws = _palabras(titulo), _palabras(titulo + " " + bajada)
    if len(w) < 3:
        return []
    out, vistos = [], {propio}
    for wt, wr, n in notas:
        d = _dominio(n.get("url"))
        if not d or d in vistos:
            continue
        k = len(w & wr)
        if k >= 3 and k / len(w) >= 0.5 and len(ws & wt) >= 3:
            out.append((k / len(w), d, _medio(n.get("fuente")), n["url"]))
    out.sort(key=lambda x: -x[0])
    res, medios = [], set()
    for _, d, m, u in out:
        if m and m.lower() not in medios and d not in {x[1] for x in res}:
            medios.add(m.lower())
            res.append((m, d, u))
    return res


def fuentes_cruzadas(h, datos="datos"):
    """Regla 186: hasta 3 medios por noticia cuando otros publicaron la misma."""
    try:
        T = json.load(open(os.path.join(datos, "titulares.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return h, []
    notas = [n for v in (T.get("secciones") or {}).values() for n in (v.get("notas") or []) if n.get("url") and n.get("titulo")]
    notas = [(_palabras(n["titulo"]), _palabras(n["titulo"] + " " + (n.get("resumen") or "")), n) for n in notas]
    if not notas:
        return h, []
    corr, por_titulo = [], {}

    def li_nuevo(mm):
        li = mm.group(0)
        if 'class="f2"' in li:
            return li
        t = re.search(r"<strong>(.*?)</strong>", li, re.S)
        a = re.search(r'(<em class="fuente">.*?<a href="([^"]+)"[^>]*>(.*?)</a>)', li, re.S)
        if not t or not a:
            return li
        titulo = H.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip()
        sp = re.search(r"<span>(.*?)</span>", li, re.S)
        bajada = H.unescape(re.sub(r"<[^>]+>", "", sp.group(1))) if sp else ""
        propio = H.unescape(re.sub(r"<[^>]+>", "", a.group(3))).strip()
        otros = [x for x in _cruzar(titulo, bajada, _dominio(a.group(2)), notas) if x[0].lower() != propio.lower()][:FUENTES_MAX - 1]
        if not otros:
            return li
        por_titulo[titulo] = [propio] + [x[0] for x in otros]
        extra = "".join(f' · <a class="f2" href="{H.escape(u)}" target="_blank" rel="noopener">{H.escape(m)}</a>' for m, _, u in otros)
        corr.append(f"regla 186: «{titulo[:60]}» suma {', '.join(x[0] for x in otros)}")
        return li[:a.end(1)] + extra + li[a.end(1):]

    for sec in SECS_FUENTES:
        m = re.search(r'(<section class="sec[^"]*" id="%s">)(.*?)(</section>)' % re.escape(sec), h, re.S)
        if not m:
            continue
        cuerpo = re.sub(r"<li><strong>.*?</li>", li_nuevo, m.group(2), flags=re.S)
        h = h[:m.start(2)] + cuerpo + h[m.end(2):]
    # las balas citan los medios de su noticia
    tres = re.search(r'(<section class="tres">.*?<ol>)(.*?)(</ol>)', h, re.S)
    if tres and por_titulo:
        def bala(mb):
            b = mb.group(1)
            if 'class="f2b"' in b:
                return mb.group(0)
            plano = H.unescape(re.sub(r"<[^>]+>", "", b)).strip()
            pm = re.search(r"\(([^()]{2,60})\)\.?$", plano)
            if not pm or "," in pm.group(1):
                return mb.group(0)
            wb = _palabras(plano)
            mejor = max(por_titulo.items(), key=lambda kv: len(wb & _palabras(kv[0])))
            if len(wb & _palabras(mejor[0])) < 4 or mejor[1][0].lower() != pm.group(1).strip().lower():
                return mb.group(0)
            corr.append(f"regla 186: bala «{plano[:50]}» cita también {', '.join(mejor[1][1:])}")
            # el texto de la bala no se toca (conserva su traducción en los 5 idiomas): los medios extra van aparte, en letra chica
            interior = b if b.startswith("<span>") and b.count("<span") == 1 else f"<span>{b}</span>"
            return f'<li>{interior} <small class="f2b">+ {H.escape(", ".join(mejor[1][1:]))}</small></li>'
        ol = re.sub(r"<li>(.*?)</li>", bala, tres.group(2), flags=re.S)
        h = h[:tres.start(2)] + ol + h[tres.end(2):]
    return h, corr


# Regla 725 (31-12-2026, Germán: «cuando citemos a cada noticia en cada sección, no solamente coloquemos una sola fuente para el lector,
# sino que coloquemos ojalá al menos dos, para que vean que hay respaldos que sostienen y sustentan cada información que publicamos»).
# El cruce con los titulares del día (regla 186) solo encuentra la segunda fuente si otro medio de nuestra lista publicó lo mismo: el 31-12
# quedaron 15 de 72 noticias (21 %) con dos o más medios. Esto busca el mismo hecho en Bing Noticias (su robots.txt permite /news/search
# y ya lo usa bajar.py), con las palabras del título, y suma hasta 2 medios distintos solo si el título y la bajada calzan con la misma
# exigencia de la regla 186 (3 palabras clave o más y la mitad del título). Una noticia que no encontró respaldo queda marcada (<!--f2b-->)
# para no volver a buscarla en las corridas siguientes del mismo día. Corre solo con CN_BUSCAR_FUENTES=1 (la puerta en GitHub).
BUSQUEDA_TOPE, BUSQUEDA_SEG = 45, 150
# regla 743 (01-01-2027): el tope y el tiempo se pueden probar en la gemela sin tocar el robot (CN_BUSQUEDA_TOPE, CN_BUSQUEDA_SEG)
BUSQUEDA_TOPE = int(os.environ.get("CN_BUSQUEDA_TOPE") or BUSQUEDA_TOPE)
BUSQUEDA_SEG = int(os.environ.get("CN_BUSQUEDA_SEG") or BUSQUEDA_SEG)


def _consulta(titulo):
    """Hasta 8 palabras con significado del título, en su orden (sin comillas: Bing junta mejor las variantes)."""
    ws = [w for w in re.findall(r"[\wÁÉÍÓÚÑáéíóúñü%]+", titulo) if len(w) >= 3 and _sin_tilde(w.lower()) not in _VACIAS]
    return " ".join(ws[:8])


def _bing_rss(q):
    from urllib.parse import quote
    return "https://www.bing.com/news/search?q=" + quote(q) + "&format=rss&cc=CL&setlang=es"


def _leer_bing(xml):
    """RSS de Bing Noticias → [{titulo, resumen, url (la del medio), fuente, fecha}]."""
    import xml.etree.ElementTree as ET
    from urllib.parse import parse_qs, urlsplit
    from email.utils import parsedate_to_datetime
    out = []
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:
        return out
    for it in raiz.iter("item"):
        d = {(c.tag.split("}")[-1]).lower(): (c.text or "").strip() for c in it}
        url = d.get("link") or ""
        if "bing.com/news/apiclick" in url:
            url = (parse_qs(urlsplit(url).query).get("url") or [""])[0]
        if not url.startswith("http") or not d.get("title"):
            continue
        try:
            fe = parsedate_to_datetime(d.get("pubdate")).date().isoformat() if d.get("pubdate") else ""
        except (TypeError, ValueError):
            fe = ""
        out.append({"titulo": H.unescape(d["title"]), "resumen": H.unescape(re.sub(r"<[^>]+>", " ", d.get("description") or "")),
                    "url": url, "fuente": d.get("source") or _dominio(url), "fecha": fe})
    return out


def _pedir_texto(url, limite=15):
    import urllib.request
    rq = urllib.request.Request(url, headers={"User-Agent": "CofradeNews/1.0 (+https://www.cofrad.es/robots)", "Accept": "application/rss+xml, text/xml"})
    with urllib.request.urlopen(rq, timeout=limite) as r:
        return r.read().decode("utf-8", "replace")


# Medios reconocidos (además de los dominios de datos/fuentes-directorio.json y de los titulares del día): un respaldo de un sitio
# desconocido no da confianza al lector. Prueba gemela del 31-12: sin este filtro entraban «Cryptopolitan», «sabes» y blogs locales.
MEDIOS_CONOCIDOS = {
    "latercera.com", "emol.com", "biobiochile.cl", "cooperativa.cl", "df.cl", "elmostrador.cl", "adnradio.cl", "t13.cl", "24horas.cl",
    "cnnchile.com", "lacuarta.com", "publimetro.cl", "theclinic.cl", "ex-ante.cl", "eldinamo.cl", "elmercurio.com", "lun.com", "ciperchile.cl",
    "chilevision.cl", "meganoticias.cl", "lanacion.cl", "elperiodista.cl", "pauta.cl", "radioagricultura.cl", "eldesconcierto.cl",
    "efe.com", "reuters.com", "apnews.com", "afp.com", "bbc.com", "bbc.co.uk", "cnn.com", "cnnespanol.cnn.com", "elpais.com",
    "elmundo.es", "abc.es", "lavanguardia.com", "infobae.com", "clarin.com", "lanacion.com.ar", "excelsior.com.mx", "jornada.com.mx",
    "eluniversal.com.mx", "eltiempo.com", "elcomercio.pe", "france24.com", "dw.com", "rfi.fr", "euronews.com", "bloomberg.com",
    "bloomberglinea.com", "ft.com", "wsj.com", "nytimes.com", "washingtonpost.com", "theguardian.com", "cincodias.elpais.com",
    "expansion.com", "eleconomista.es", "marca.com", "as.com", "mundodeportivo.com", "espn.com", "espndeportes.espn.com", "olympics.com",
    "elfinanciero.com.mx", "forbes.com", "cnbc.com", "aljazeera.com", "nature.com", "science.org", "nasa.gov", "esa.int"}
NOMBRES_CONOCIDOS = {"la tercera", "emol", "biobiochile", "cooperativa", "diario financiero", "el mostrador", "adn", "t13", "24 horas",
                     "cnn chile", "la cuarta", "publimetro", "the clinic", "ex-ante", "el dinamo", "el mercurio", "efe", "reuters", "ap",
                     "associated press", "afp", "bbc", "bbc news", "cnn", "cnn en espanol", "el pais", "diario el pais", "el mundo",
                     "infobae", "clarin", "la nacion", "excelsior", "la jornada", "el universal", "france 24", "dw", "rfi", "euronews",
                     "bloomberg", "bloomberg linea", "financial times", "the new york times", "the guardian", "cinco dias", "expansion",
                     "el economista", "marca", "marca usa", "as", "mundo deportivo", "espn", "forbes", "cnbc", "al jazeera"}


def _nombre_lindo(nombre, url):
    """«sabes» (así lo trae Bing) → «Sabes.cl»; un nombre con mayúsculas queda igual."""
    if nombre and nombre == nombre.lower() and " " not in nombre:
        d = _dominio(url)
        return (d[:1].upper() + d[1:]) if d and not d.endswith("msn.com") else nombre.capitalize()
    return nombre


def _sin_msn(nombre):
    return re.sub(r"\s+on MSN$", "", str(nombre or "")).strip()


def _confiable(nombre, url, propios):
    d = _dominio(url)
    if any(d == x or d.endswith("." + x) for x in propios | MEDIOS_CONOCIDOS):
        return True
    n = _sin_tilde(_sin_msn(nombre).lower()).strip()
    n = re.sub(r"\.(cl|com|es|mx|ar|net|org)$", "", n)
    return n in NOMBRES_CONOCIDOS or any(n.replace(" ", "") + "." + t in propios | MEDIOS_CONOCIDOS for t in ("cl", "com", "es"))


def _dominios_propios(datos="datos"):
    out = set()
    try:
        T = json.load(open(os.path.join(datos, "titulares.json"), encoding="utf-8"))
        out |= {_dominio(n.get("url")) for v in (T.get("secciones") or {}).values() for n in (v.get("notas") or [])}
    except (OSError, ValueError):
        pass
    try:
        txt = open(os.path.join(datos, "fuentes-directorio.json"), encoding="utf-8").read()
        out |= {_dominio(u) for u in re.findall(r'https?://[^"\s]+', txt)}
    except OSError:
        pass
    out -= {"", "news.google.com", "bing.com", "api.gdeltproject.org", "msn.com"}
    return out


def _clave_medio(n):
    d = _dominio(n.get("url"))
    return ("msn:" + _sin_tilde(n.get("fuente", "").lower())) if d.endswith("msn.com") else d


def _cruzar_busqueda(titulo, bajada, propio_dom, propio_nombre, res):
    """Como _cruzar (regla 186), pero cada medio cuenta una vez aunque venga alojado en MSN."""
    w, ws = _palabras(titulo), _palabras(titulo + " " + bajada)
    if len(w) < 3:
        return []
    cand = []
    for n in res:
        wr, wt = _palabras(n["titulo"]), _palabras(n["titulo"] + " " + n["resumen"])
        k = len(w & wr)
        if k >= 3 and k / len(w) >= 0.5 and len(ws & wt) >= 3:
            cand.append((k / len(w), n))
    cand.sort(key=lambda x: -x[0])
    out, vistos = [], {propio_dom, "nombre:" + _sin_tilde(propio_nombre.lower())}
    for _, n in cand:
        c, nom = _clave_medio(n), "nombre:" + _sin_tilde(n["fuente"].lower())
        if c in vistos or nom in vistos:
            continue
        vistos |= {c, nom}
        out.append((n["fuente"], c, n["url"]))
    return out


def fuentes_buscadas(h, hoy=None, pedir=None, tope=None, segundos=None):
    if pedir is None and os.environ.get("CN_BUSCAR_FUENTES") != "1":
        return h, []
    import time as _t
    pedir = pedir or _pedir_texto
    tope = BUSQUEDA_TOPE if tope is None else tope
    lim = _t.time() + (BUSQUEDA_SEG if segundos is None else segundos)
    f = re.search(r'class="fecha-rep"><time datetime="(\d{4}-\d{2}-\d{2})"', h)
    hoy = hoy or (dt.date.fromisoformat(f.group(1)) if f else dt.date.today())
    corr, cuenta = [], [0]
    propios = _dominios_propios()

    def li_nuevo(mm):
        li = mm.group(0)
        if 'class="f2"' in li or 'class="tambien"' in li or "<!--f2b-->" in li or cuenta[0] >= tope or _t.time() > lim:
            return li
        t = re.search(r"<strong>(.*?)</strong>", li, re.S)
        a = re.search(r'(<em class="fuente">.*?<a href="([^"]+)"[^>]*>(.*?)</a>)', li, re.S)
        if not t or not a:
            return li
        titulo = H.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip()
        q = _consulta(titulo)
        if len(q.split()) < 3:
            return li
        cuenta[0] += 1
        try:
            res = _leer_bing(pedir(_bing_rss(q)))
        except Exception:   # noqa: BLE001 · una búsqueda caída nunca bota la edición
            return li
        sp = re.search(r"<span>(.*?)</span>", li, re.S)
        bajada = H.unescape(re.sub(r"<[^>]+>", "", sp.group(1))) if sp else ""
        propio = H.unescape(re.sub(r"<[^>]+>", "", a.group(3))).strip()
        recientes = [n for n in res if not n["fecha"] or (hoy - dt.timedelta(days=4)).isoformat() <= n["fecha"] <= (hoy + dt.timedelta(days=1)).isoformat()]
        recientes = [dict(n, fuente=_nombre_lindo(_sin_msn(n["fuente"]), n["url"])) for n in recientes if _confiable(n["fuente"], n["url"], propios)]
        otros = _cruzar_busqueda(titulo, bajada, _dominio(a.group(2)), propio, recientes)[:FUENTES_MAX - 1]
        if not otros:
            return li[:-5] + "<!--f2b--></li>" if li.endswith("</li>") else li
        extra = "".join(f' · <a class="f2" href="{H.escape(u)}" target="_blank" rel="noopener">{H.escape(m)}</a>' for m, _, u in otros)
        corr.append(f"regla 725: «{titulo[:60]}» suma {', '.join(x[0] for x in otros)} (búsqueda)")
        return li[:a.end(1)] + extra + li[a.end(1):]

    for sec in SECS_FUENTES:
        m = re.search(r'(<section class="sec[^"]*" id="%s">)(.*?)(</section>)' % re.escape(sec), h, re.S)
        if not m:
            continue
        cuerpo = re.sub(r"<li><strong>.*?</li>", li_nuevo, m.group(2), flags=re.S)
        h = h[:m.start(2)] + cuerpo + h[m.end(2):]
    return h, corr


# ---------- Regla 762 (02-01-2027, Germán 10:51: «en las noticias de Economía, Política, Emprendimiento y crecimiento Inmobiliario
# estás citando muy pocas fuentes por cada noticia... reforzarlo, mejorarlo, ampliarlo, con varias fuentes adicionales»).
# Medido el 02-01: economía 3 de 10, política 6 de 9, emprendimiento 1 de 4 e inmobiliario 1 de 5 noticias con dos o más medios.
# Causas encontradas en la versión 1 (regla 725): una sola búsqueda por noticia con las 8 primeras palabras del título (si el título
# está redactado distinto, no calza), un solo buscador (Bing), una lista de medios reconocidos sin los medios económicos,
# inmobiliarios y de emprendimiento de Chile ni las fuentes oficiales, y la marca <!--f2b--> que impide volver a buscar en las
# corridas siguientes del día (la noticia puede aparecer en otros medios horas después). La versión 2:
#   1. parte por las 4 secciones que pidió Germán (el cupo se gastaba en deportes);
#   2. hace hasta 3 búsquedas por noticia: título, nombres propios y cifras, y Google Noticias de los últimos 4 días (su robots.txt
#      permite /rss/search; el enlace lleva al medio);
#   3. suma medios económicos, inmobiliarios y de emprendimiento de Chile y las fuentes oficiales (Banco Central, CMF, Hacienda,
#      INE, Senado, Gobierno, Minvu, CChC, Corfo) a los reconocidos;
#   4. reintenta hasta 3 veces en el día (<!--f2b-->, <!--f2b2-->, <!--f2b3-->);
#   5. mantiene la exigencia de la regla 186 para no atribuirle a un medio algo que no publicó (3 palabras clave o más, la mitad del
#      título, y 3 en común con la bajada).
# Corre solo con CN_FUENTES_V2=1 hasta que la prueba gemela la apruebe (regla 627).
SECS_PRIORIDAD = ("economia", "politica", "emprendimiento", "inmobiliario")
MEDIOS_CONOCIDOS_V2 = MEDIOS_CONOCIDOS | {
    "estrategia.cl", "diarioestrategia.cl", "americaeconomia.com", "ellibero.cl", "lasegunda.com", "radiouchile.cl", "tvn.cl",
    "mega.cl", "cnnchile.com", "interferencia.cl", "elmostrador.cl", "duna.cl", "radiobiobio.cl", "tercerapc.cl", "chocale.cl",
    "emprendedores.cl", "mercadoyempresas.cl", "plataformaurbana.cl", "portalinmobiliario.com", "archdaily.cl", "eleconomistaamerica.cl",
    "bnamericas.com", "mch.cl", "reporteminero.cl", "elpulso.cl", "fundssociety.com", "sabes.cl", "elsur.cl", "soychile.cl",
    "bcentral.cl", "cmfchile.cl", "hacienda.cl", "ine.gob.cl", "ine.cl", "senado.cl", "gob.cl", "minvu.gob.cl", "minvu.cl", "cchc.cl",
    "corfo.cl", "sii.cl", "prochile.gob.cl", "sernac.cl", "dipres.gob.cl", "cochilco.cl", "bolsadesantiago.com", "fne.gob.cl",
    "economia.gob.cl", "sofofa.cl", "cnc.cl", "cpc.cl", "imf.org", "worldbank.org", "cepal.org", "oecd.org",
    # regionales de Chile y medios extranjeros serios que la prueba del 02-01 encontró con la misma noticia (regla 762)
    "diarioeldia.cl", "araucanianoticias.cl", "elheraldoaustral.cl", "australtemuco.cl", "australosorno.cl", "australvaldivia.cl",
    "elllanquihue.cl", "estrellaconce.cl", "estrellaiquique.cl", "estrellaarica.cl", "mercuriovalpo.cl", "mercurioantofagasta.cl",
    "diarioconcepcion.cl", "elrepuertero.cl", "laprensaaustral.cl", "elpinguino.com", "eldivisadero.cl", "diariolatribuna.cl",
    "europapress.es", "yahoo.com", "telemundo.com", "radiomitre.com.ar", "valoraanalitik.com", "portafolio.co", "larepublica.co",
    "elcolombiano.com", "eluniverso.com", "primicias.ec", "gestion.pe", "ambito.com", "iprofesional.com", "xataka.com",
    "hipertextual.com", "genbeta.com", "tennisworldes.com", "diarioconstitucional.cl", "portalinnova.cl", "ex-ante.cl"}
NOMBRES_CONOCIDOS_V2 = NOMBRES_CONOCIDOS | {
    "diario estrategia", "estrategia", "america economia", "el libero", "la segunda", "radio universidad de chile", "tvn", "mega",
    "24horas", "interferencia", "duna", "radio bio bio", "chocale", "emprendedores", "plataforma urbana", "portal inmobiliario",
    "archdaily", "bnamericas", "mch", "reporte minero", "el sur", "soychile", "banco central de chile", "cmf", "ministerio de hacienda",
    "ine", "senado", "gobierno de chile", "minvu", "camara chilena de la construccion", "corfo", "sii", "sernac", "cochilco",
    "bolsa de santiago", "sofofa", "cepal", "fmi", "ocde", "banco mundial", "la tercera pulso", "pulso", "radio duna", "biobio chile",
    "diario el dia", "araucania noticias", "el heraldo austral", "el austral de temuco", "diario concepcion", "la prensa austral",
    "el pinguino", "europa press", "yahoo noticias", "yahoo finanzas", "yahoo sports", "telemundo", "radio mitre", "valora analitik",
    "portafolio", "la republica", "el colombiano", "el universo", "primicias", "gestion", "ambito", "xataka", "hipertextual",
    "diario constitucional", "portal innova", "tennis world es"}


def _confiable_v2(nombre, url, propios):
    d = _dominio(url)
    if any(d == x or d.endswith("." + x) for x in propios | MEDIOS_CONOCIDOS_V2):
        return True
    n = _sin_tilde(_sin_msn(nombre).lower()).strip()
    n = re.sub(r"\.(cl|com|es|mx|ar|net|org)$", "", n)
    return n in NOMBRES_CONOCIDOS_V2 or any(n.replace(" ", "") + "." + t in propios | MEDIOS_CONOCIDOS_V2 for t in ("cl", "com", "es"))


def _consulta_nombres(titulo, bajada):
    """Nombres propios, siglas y cifras del título y la bajada (hasta 6): lo que cualquier medio repite aunque redacte distinto."""
    ws = []
    for m in re.finditer(r"\b(?:[A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñü]{2,}|[A-ZÑ]{2,6}|\d[\d.,]*%?)", titulo + " " + bajada):
        w = m.group(0)
        if _sin_tilde(w.lower()) in _VACIAS or w in ws or (m.start() == 0 and not w.isupper() and not any(c.isdigit() for c in w) and w.lower() in ("el", "la", "los", "las")):
            continue
        ws.append(w)
    return " ".join(ws[:6])


def _google_rss(q):
    from urllib.parse import quote
    return "https://news.google.com/rss/search?q=" + quote(q + " when:4d") + "&hl=es-419&gl=CL&ceid=CL:es-419"


def _leer_google(xml):
    """RSS de Google Noticias → mismo formato que _leer_bing. La fuente es el medio (<source url=…>); el enlace lleva a su nota."""
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    out = []
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:
        return out
    for it in raiz.iter("item"):
        tit = (it.findtext("title") or "").strip()
        src = it.find("source")
        medio = (src.text or "").strip() if src is not None else ""
        sitio = src.get("url", "") if src is not None else ""
        if medio and tit.endswith(" - " + medio):
            tit = tit[: -len(medio) - 3]
        url = (it.findtext("link") or "").strip()
        if not url.startswith("http") or not tit or not sitio:
            continue
        try:
            fe = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat() if it.findtext("pubDate") else ""
        except (TypeError, ValueError):
            fe = ""
        out.append({"titulo": H.unescape(tit), "resumen": H.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or "")),
                    "url": url, "sitio": sitio, "fuente": medio or _dominio(sitio), "fecha": fe})
    return out


_ROBOTS_GN = {}


def _google_permitido(u):
    if "ok" not in _ROBOTS_GN:
        import urllib.robotparser
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(_pedir_texto("https://news.google.com/robots.txt", 10).splitlines())
            _ROBOTS_GN["ok"] = rp
        except Exception:   # noqa: BLE001 · sin robots.txt legible no se usa Google Noticias (prudencia)
            _ROBOTS_GN["ok"] = None
    rp = _ROBOTS_GN["ok"]
    return bool(rp and rp.can_fetch("CofradeNews", u))


def _cruzar_v2(titulo, bajada, propio_dom, propio_nombre, res):
    """Regla 186 con la clave del medio real (en Google Noticias el enlace es de Google; el medio viene en «sitio")."""
    w, ws = _palabras(titulo), _palabras(titulo + " " + bajada)
    if len(w) < 3:
        return []
    cand = []
    for n in res:
        wr, wt = _palabras(n["titulo"]), _palabras(n["titulo"] + " " + n["resumen"])
        k = len(w & wr)
        # regla 762: con 0,4 del título basta si además comparten 4 palabras clave con la bajada (la prueba del 02-01 mostró notas
        # idénticas redactadas con otras palabras, por ejemplo 0,43 en «La Serena sumó 109 días de calor» con Diario El Día)
        if k >= 3 and len(ws & wt) >= 3 and (k / len(w) >= 0.5 or (k / len(w) >= 0.4 and len(ws & wt) >= 4)):
            cand.append((k / len(w), n))
    cand.sort(key=lambda x: -x[0])
    out, vistos = [], {propio_dom, "nombre:" + _sin_tilde(propio_nombre.lower())}
    for _, n in cand:
        dom = _dominio(n.get("sitio") or n["url"])
        c = ("msn:" + _sin_tilde(n.get("fuente", "").lower())) if dom.endswith("msn.com") else dom
        nom = "nombre:" + _sin_tilde(n["fuente"].lower())
        if c in vistos or nom in vistos:
            continue
        vistos |= {c, nom}
        out.append((n["fuente"], c, n["url"]))
    return out


def _intento_f2b(li):
    m = re.search(r"<!--f2b(\d?)-->", li)
    return 0 if not m else int(m.group(1) or 1)


def fuentes_buscadas_v2(h, hoy=None, pedir=None, tope=None, segundos=None, secs=None):
    """Regla 762. → (html, correcciones). Igual contrato que fuentes_buscadas; `tope` cuenta pedidos a los buscadores."""
    if pedir is None and os.environ.get("CN_BUSCAR_FUENTES") != "1":
        return h, []
    import time as _t
    pedir = pedir or _pedir_texto
    tope = int(os.environ.get("CN_BUSQUEDA_TOPE_V2") or 90) if tope is None else tope
    lim = _t.time() + (int(os.environ.get("CN_BUSQUEDA_SEG_V2") or 240) if segundos is None else segundos)
    f = re.search(r'class="fecha-rep"><time datetime="(\d{4}-\d{2}-\d{2})"', h)
    hoy = hoy or (dt.date.fromisoformat(f.group(1)) if f else dt.date.today())
    corr, cuenta = [], [0]
    propios = _dominios_propios()
    desde, hasta = (hoy - dt.timedelta(days=4)).isoformat(), (hoy + dt.timedelta(days=1)).isoformat()

    def buscar(url, lector):
        if cuenta[0] >= tope or _t.time() > lim:
            return []
        cuenta[0] += 1
        try:
            return lector(pedir(url))
        except Exception:   # noqa: BLE001 · una búsqueda caída nunca bota la edición
            return []

    def li_nuevo(mm):
        li = mm.group(0)
        n_prev = _intento_f2b(li)
        ya = len(re.findall(r'class="f2"', li))
        if 'class="tambien"' in li or ya >= FUENTES_MAX - 1 or n_prev >= 3 or cuenta[0] >= tope or _t.time() > lim:
            return li
        t = re.search(r"<strong>(.*?)</strong>", li, re.S)
        a = re.search(r'(<em class="fuente">.*?<a href="([^"]+)"[^>]*>(.*?)</a>)', li, re.S)
        if not t or not a:
            return li
        titulo = H.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip()
        sp = re.search(r"<span>(.*?)</span>", li, re.S)
        bajada = H.unescape(re.sub(r"<[^>]+>", "", sp.group(1))) if sp else ""
        propio = H.unescape(re.sub(r"<[^>]+>", "", a.group(3))).strip()
        ya_doms = {_dominio(u) for u in re.findall(r'class="f2" href="([^"]+)"', li)} | {_dominio(a.group(2))}
        encontrados, vistos_url = [], set()
        consultas = []
        q1, q2 = _consulta(titulo), _consulta_nombres(titulo, bajada)
        if len(q1.split()) >= 3:
            consultas.append((_bing_rss(q1), _leer_bing))
        if len(q2.split()) >= 2 and q2 != q1:
            consultas.append((_bing_rss(q2), _leer_bing))
        gq = q2 if len(q2.split()) >= 2 else q1
        if len(gq.split()) >= 2 and _google_permitido(_google_rss(gq)):
            consultas.append((_google_rss(gq), _leer_google))
        diag = []
        for url, lector in consultas:
            res = buscar(url, lector)
            n_bruto = len(res)
            res = [n for n in res if not n["fecha"] or desde <= n["fecha"] <= hasta]
            if os.environ.get("CN_DIAG") == "1" and False:
                w = _palabras(titulo)
                mejor = max(((len(w & _palabras(n["titulo"])) / max(1, len(w)), n["fuente"], n["titulo"][:70],
                              _confiable_v2(n["fuente"], n.get("sitio") or n["url"], propios)) for n in res), default=None)
                diag.append(f"{'G' if 'google' in url else 'B'}:{n_bruto}/{len(res)} mejor={mejor}")
            res = [dict(n, fuente=_nombre_lindo(_sin_msn(n["fuente"]), n.get("sitio") or n["url"])) for n in res
                   if _confiable_v2(n["fuente"], n.get("sitio") or n["url"], propios)]
            for m_, dom, u_ in _cruzar_v2(titulo, bajada, _dominio(a.group(2)), propio, res):
                if u_ in vistos_url or dom in ya_doms or any(dom == x[3] for x in encontrados):
                    continue
                vistos_url.add(u_)
                encontrados.append((m_, dom, u_, dom))
            if ya + len(encontrados) >= FUENTES_MAX - 1:
                break
        encontrados = encontrados[: max(0, FUENTES_MAX - 1 - ya)]
        if os.environ.get("CN_DIAG") == "1":
            print(f"DIAG «{titulo[:60]}» → {len(encontrados)}: {', '.join(x[0] for x in encontrados)} · consultas {len(consultas)}")
        li = re.sub(r"<!--f2b\d?-->", "", li)
        if not encontrados:
            marca = "<!--f2b-->" if n_prev == 0 else f"<!--f2b{n_prev + 1}-->"
            return li[:-5] + marca + "</li>" if li.endswith("</li>") else li
        extra = "".join(f' · <a class="f2" href="{H.escape(u)}" target="_blank" rel="noopener">{H.escape(m)}</a>' for m, _, u, _ in encontrados)
        a2 = re.search(r'(<em class="fuente">.*?<a href="[^"]+"[^>]*>.*?</a>(?:\s*·\s*<a class="f2"[^>]*>.*?</a>)*)', li, re.S)
        corr.append(f"regla 762: «{titulo[:60]}» suma {', '.join(x[0] for x in encontrados)}")
        return li[:a2.end(1)] + extra + li[a2.end(1):] if a2 else li

    orden = list(secs or SECS_PRIORIDAD) + [x for x in SECS_FUENTES if x not in (secs or SECS_PRIORIDAD)]
    for sec in orden:
        m = re.search(r'(<section class="sec[^"]*" id="%s">)(.*?)(</section>)' % re.escape(sec), h, re.S)
        if not m:
            continue
        cuerpo = re.sub(r"<li><strong>.*?</li>", li_nuevo, m.group(2), flags=re.S)
        h = h[:m.start(2)] + cuerpo + h[m.end(2):]
    return h, corr


def cobertura_fuentes(h):
    """Regla 732 (31-12-2026, Germán: «cita al menos dos fuentes por noticia en cada sección»): cuántas noticias de las secciones
    con fuentes traen dos o más medios. → {"noticias": n, "con_dos": k, "pct": %, "por_seccion": {sec: [k, n]}}."""
    total = dos = 0
    por = {}
    for sec in SECS_FUENTES:
        m = re.search(r'<section class="sec[^"]*" id="%s">(.*?)</section>' % re.escape(sec), h, re.S)
        if not m:
            continue
        lis = [li for li in re.findall(r"<li><strong>.*?</li>", m.group(1), re.S) if 'class="fuente"' in li]
        k = sum(1 for li in lis if 'class="f2"' in li or 'class="tambien"' in li)
        if lis:
            por[sec] = [k, len(lis)]
            total += len(lis)
            dos += k
    return {"noticias": total, "con_dos": dos, "pct": round(100 * dos / total) if total else 0, "por_seccion": por}


RX_MOJIBAKE = re.compile(r"(?:[\u00c2\u00c3][\u0080-\u00bf])+")


def sin_mojibake(h):
    """Regla 187 (10-12-2026): «ToltÃ©n» en «Hoy en 60 segundos» y en Sismos (texto UTF-8 leído como Latin-1). Se arregla en toda
    la edición, también en los datos de los gráficos; solo cambia secuencias que vuelven a ser UTF-8 válido."""
    n = [0]

    def arreglar(m):
        try:
            t = m.group(0).encode("latin-1").decode("utf-8")
        except UnicodeError:
            return m.group(0)
        n[0] += 1
        return t
    h = RX_MOJIBAKE.sub(arreglar, h)
    return h, ([f"regla 187: {n[0]} textos con tildes mal leídas («Ã©» → «é»)"] if n[0] else [])


RX_NO_LEIDO = re.compile(r"(?:(?<=\.) |(?<=>))[A-ZÁÉÍÓÚÑ][^.<>]{0,160}? no (?:se )?pud(?:o|ieron) leer(?:se)? hoy\.")
RX_NO_LEIDO_EN = re.compile(r"(?:(?<=\.) |(?<=>))[A-Z][^.<>]{0,160}? could not be read today\.")


def sin_no_leido(h):
    """Regla 605 (26-12-2026): la edición publicó al pie del ranking WTA «El ranking ATP con puntos no se pudo leer hoy.» (nota
    interna) y la puerta la dejó en rojo todo el día. Se borra toda frase completa que termine en «no se pudo leer hoy.» fuera de los
    scripts; si el bloque tenía inglés en el diccionario, se borra también la frase inglesa y se guarda con la huella nueva."""
    import limpiar_edicion as L
    corte = h.find('<script id="trMapa">')
    cuerpo, resto = (h[:corte], h[corte:]) if corte >= 0 else (h, "")
    trozos = re.split(r"(<script\b.*?</script>)", cuerpo, flags=re.S | re.I)
    hall = [m.group(0) for i, t in enumerate(trozos) if i % 2 == 0 for m in RX_NO_LEIDO.finditer(t)]
    if not hall:
        return h, []
    en, _, _ = L.leer_mapa(h)
    if en:
        for i, t in enumerate(trozos):
            if i % 2:
                continue
            base = sum(len(x) for x in trozos[:i])
            for m in RX_NO_LEIDO.finditer(t):
                for a, b in L.contenedores(cuerpo, base + m.start())[:3]:
                    k = L.clave(cuerpo[a:b])
                    k2 = L.clave(RX_NO_LEIDO.sub("", cuerpo[a:b]))
                    for viejo, nuevo in ((k, k2), (L.plantilla(k), L.plantilla(k2))):
                        if L.cyrb53(viejo) in en:
                            en[L.cyrb53(nuevo)] = RX_NO_LEIDO_EN.sub("", en[L.cyrb53(viejo)]).strip()
    cuerpo = "".join(x if i % 2 else RX_NO_LEIDO.sub("", x) for i, x in enumerate(trozos))
    h = cuerpo + resto
    if en:
        _, i2, f2 = L.leer_mapa(h)
        if i2 is not None:
            h = h[:i2] + json.dumps(en, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + h[f2:]
    return h, [f"regla 605: nota interna quitada «{x.strip()[:70]}»" for x in hall]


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


# ---------------------------------------------------------------- regla 130 · los 11 indicadores siempre completos
# 02-12-2026 (Germán, 05:20: «Los "Indicadores económicos" están incompletos, faltan varios..... Esto es un error gravisimo de las
# auditorías y del centinela»). La edición del 01-12 (rehecha a las 14:11) salió con 6 de las 11 tarjetas: faltaban Libra de cobre,
# IPC (último mes), IPC 12 meses, IMACEC (último) y Desempleo. Aquí se completan con el dato oficial guardado por el robot de datos
# (Banco Central: datos/historia.json; desempleo del INE vía mindicador.cl: datos/indicadores.json), con su fecha y su fuente.
# Nunca se inventa: si el dato falta, es viejo o sale de rango, no se pone y queda el aviso para la puerta.
IND_ORDEN = ("UF", "Dólar observado", "Euro", "UTM", "Libra de cobre", "TPM", "IPC (último mes)", "IPC 12 meses", "IMACEC (último)", "Desempleo", "Bitcoin")


def _clave_ind(nombre):
    n = str(nombre or "").strip().lower()
    if "cobre" in n: return "Libra de cobre"
    if n.startswith("ipc"): return "IPC 12 meses" if re.search(r"12\s*m|anual", n) else "IPC (último mes)"
    if n.startswith("imacec"): return "IMACEC (último)"
    if n.startswith(("desempleo", "desocup", "tasa de desempleo")): return "Desempleo"
    for k in IND_ORDEN:
        if n.startswith(k.lower().split(" ")[0]): return k
    return None


def _num_es(v, dec):
    t = f"{abs(v):,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("\u2212" if v < 0 else "") + t


def _ultimo(serie, hoy, dias, rango):
    pts = [p for p in (serie or {}).get("datos") or [] if isinstance(p, list) and len(p) >= 2 and isinstance(p[1], (int, float))
           and str(p[0])[:10] <= hoy.isoformat()]
    if not pts:
        return None
    f, v = max(pts, key=lambda p: str(p[0])[:10])
    fd = dt.date.fromisoformat(str(f)[:10])
    return (fd, float(v)) if (hoy - fd).days <= dias and rango[0] <= v <= rango[1] else None


def indicadores_completos(h, datos="datos", hoy=None):
    """Regla 130. → (html, correcciones, avisos)."""
    i = h.find('<section class="sec" id="indicadores">')
    if i < 0:
        i = h.find('id="indicadores"')
    a = h.find('<div class="kpis">', i) if i >= 0 else -1
    b = h.find('<p class="fuente">', a) if a >= 0 else -1
    if a < 0 or b < 0 or not h[a:b].endswith("</div>"):
        return h, [], (["regla 130: no encontré las tarjetas de «Indicadores económicos»"] if i >= 0 else [])
    cuerpo = h[a + len('<div class="kpis">'):b - len("</div>")]
    tarjetas = re.findall(r'<div class="kpi">(?:(?!</div>).)*</div>', cuerpo, re.S)
    if "".join(tarjetas) != cuerpo:
        return h, [], ["regla 130: las tarjetas de indicadores tienen otro formato; no las toqué"]
    hay = {_clave_ind(re.search(r'<span class="kn">([^<]*)</span>', t).group(1) if re.search(r'<span class="kn">', t) else ""): t for t in tarjetas}
    faltan = [k for k in IND_ORDEN if k not in hay]
    if not faltan:
        return h, [], []
    hoy = hoy or dt.date.today()
    try:
        S = json.load(open(os.path.join(datos, "historia.json"), encoding="utf-8")).get("series") or {}
    except (OSError, ValueError):
        S = {}
    try:
        M = json.load(open(os.path.join(datos, "indicadores.json"), encoding="utf-8"))
    except (OSError, ValueError):
        M = {}
    nuevos, puestos, sin = {}, [], []
    for k in faltan:
        x = None
        if k == "Libra de cobre":
            x = _ultimo(S.get("cobre"), hoy, 7, (1, 20)); x = x and (f"US$ {_num_es(x[1], 2)}", x[0], "Banco Central")
        elif k == "IPC (último mes)":
            x = _ultimo(S.get("ipc"), hoy, 75, (-5, 5)); x = x and (f"{_num_es(x[1], 1)}%", x[0], "Banco Central")
        elif k == "IPC 12 meses":
            x = _ultimo(S.get("ipc12"), hoy, 75, (-10, 50)); x = x and (f"{_num_es(x[1], 1)}%", x[0], "Banco Central")
        elif k == "IMACEC (último)":
            x = _ultimo(S.get("imacec"), hoy, 100, (-30, 30)); x = x and (f"{_num_es(x[1], 1)}%", x[0], "Banco Central")
        elif k == "Desempleo":
            d = M.get("tasa_desempleo") or {}
            try:
                fd = dt.date.fromisoformat(str(d.get("fecha"))[:10]); v = float(d.get("valor"))
                x = (f"{_num_es(v, 1)}%", fd, "INE (vía mindicador.cl)") if (hoy - fd).days <= 100 and 1 <= v <= 30 else None
            except (TypeError, ValueError):
                x = None
        if not x:
            sin.append(k)
            continue
        val, fd, fu = x
        nuevos[k] = (f'<div class="kpi"><span class="kn">{k}</span><span class="kv">{val}</span><span class="kf">{fd.strftime("%d-%m-%Y")}</span>'
                     f'<span class="kf">Fuente: {fu}</span></div>')
        puestos.append(f"{k} {val} ({fd.strftime('%d-%m-%Y')}, {fu})")
    orden = [hay[k] if k in hay else nuevos.get(k) for k in IND_ORDEN] + [t for k, t in hay.items() if k not in IND_ORDEN]
    nuevo = '<div class="kpis">' + "".join(t for t in orden if t) + "</div>"
    nota = ""
    if puestos:
        nota = ('<p class="fuente">Completado con el dato oficial más reciente: ' + "; ".join(puestos)
                + ". Valores informativos, no constituyen recomendación de inversión.</p>")
    h = h[:a] + nuevo + h[b:]
    if nota:
        fin = h.find("</p>", h.find('<p class="fuente">', a)) + 4
        h = h[:fin] + nota + h[fin:]
    corr = [f"regla 130: indicador completado · {p}" for p in puestos]
    avisos = [f"GRAVE regla 130: falta el indicador «{k}» y no hay dato oficial reciente para completarlo" for k in sin]
    return h, corr, avisos


# ---------------------------------------------------------------- regla 131 · onomástico en «Hoy en 60 segundos»
# 02-12-2026 (Germán, 05:46: «En "Hoy en 60 segundos" falta incluir una tarjeta con el "Onomástico" del dia»). La tarjeta se arma con
# la sección «Onomástico» de la MISMA edición (un dato, un dueño): nunca dice un santo distinto al de la sección.
def onomastico_60(h):
    """→ (html, correcciones, avisos)."""
    i = h.find('<section class="sesenta">')
    a = h.find('<div class="chips60">', i) if i >= 0 else -1
    if a < 0:
        return h, [], []
    b = h.find("</div>", a)
    if b < 0 or re.search(r'<span class="t60">Onom[aá]stico', h[a:b]):
        return h, [], []
    o = h.find('id="onomastico"')
    m = re.search(r'<p class="ono">(.*?)</p>', h[o:h.find("</section>", o)], re.S) if o >= 0 else None
    santo = re.search(r"se (?:celebra|recuerda|festeja|conmemora) (?:a |al |a la )?(.+?)\.?\s*$", re.sub(r"<[^>]+>", "", m.group(1)).strip()) if m else None
    if not santo or not (2 < len(santo.group(1)) < 90):
        return h, [], ["regla 131: no encontré el santo del día en la sección «Onomástico» para «Hoy en 60 segundos»"]
    nombre = santo.group(1).strip()
    chip = (f'<a class="chip60" href="#onomastico"><span class="i60">✿</span><span class="t60">Onomástico</span>'
            f'<span class="v60"><b>{nombre}</b></span></a>')
    naval = h.find('<a class="chip60" href="#naval">', a, b)
    if 0 <= naval:   # justo después de «Hoy se conmemora»: las dos fechas del día, juntas
        fin = h.find("</a>", naval) + 4
    else:
        fin = b
    return h[:fin] + chip + h[fin:], [f"regla 131: onomástico en «Hoy en 60 segundos» · {nombre}"], []



CLIMA_TODAS_JS = r"""/*regla135*/const osc2=document.documentElement.getAttribute('data-theme')==='dark';
 const pal2=osc2?['#3987e5','#d95926','#199e70','#c98500','#d55181','#0ca30c','#9085e9','#e66767']:['#2a78d6','#eb6834','#1baf7a','#eda100','#e87ba4','#008300','#6250d6','#e34948'];
 o.yAxis.splitLine={lineStyle:{color:osc2?'rgba(255,255,255,0.09)':'rgba(11,31,58,0.09)'}};
 let cerca=-1;
 o.tooltip={trigger:'axis',confine:true,backgroundColor:osc2?'#0E1522':'#ffffff',borderColor:osc2?'rgba(255,255,255,0.18)':'rgba(11,31,58,0.15)',
  textStyle:{color:osc2?'#E8EDF5':'#0B1F3A'},axisPointer:{type:'line',lineStyle:{color:osc2?'rgba(255,255,255,0.35)':'rgba(11,31,58,0.30)',width:1}},
  formatter:ps=>{let s='<div style="font-weight:700;margin-bottom:4px">'+(ps.length?ps[0].axisValueLabel:'')+'</div>';
   ps.forEach(p=>{const on=p.seriesIndex===cerca;
    s+='<div style="display:flex;justify-content:space-between;gap:18px;padding:2px 8px;margin:1px -8px;border-radius:6px;'+(on?'background:'+p.color+(osc2?'40':'2e')+';box-shadow:inset 4px 0 0 '+p.color+';font-weight:700':'')+'">'
     +'<span>'+p.marker+p.seriesName+'</span><span>'+fmt(p.value)+'°</span></div>'});return s}};
 o.series=ck.map((k,i)=>({name:CL[k].nombre,type:'line',smooth:true,data:CL[k].dias.map(x=>x[2]),itemStyle:{color:pal2[i%pal2.length]},
  lineStyle:{width:osc2?3:2.5,type:i>=pal2.length?'dashed':'solid'},symbol:i>=pal2.length?'triangle':'circle',symbolSize:i>=pal2.length?9:7,
  emphasis:{focus:'series',lineStyle:{width:4.5},itemStyle:{borderWidth:2}},blur:{lineStyle:{opacity:0.18},itemStyle:{opacity:0.18}}}));
 mk('gClimaTodas',o);
 {const el=document.getElementById('gClimaTodas'),gc=el&&window.echarts&&echarts.getInstanceByDom(el);
  if(gc){const zr=gc.getZr();
   const marcar=i=>{if(i===cerca)return;if(cerca>=0)gc.dispatchAction({type:'downplay',seriesIndex:cerca});cerca=i;if(i>=0)gc.dispatchAction({type:'highlight',seriesIndex:i})};
   zr.on('mousemove',e=>{const q=gc.convertFromPixel({seriesIndex:0},[e.offsetX,e.offsetY]);if(!q)return;const xi=Math.round(q[0]);let m=-1,bd=1e9;
    ck.forEach((k,i)=>{const d=CL[k].dias[xi];if(!d||d[2]==null)return;const py=gc.convertToPixel({seriesIndex:i},[xi,d[2]]);if(!py)return;const dd=Math.abs(py[1]-e.offsetY);if(dd<bd){bd=dd;m=i}});
    const n=bd<=36?m:-1;if(n!==cerca){marcar(n);gc.dispatchAction({type:'showTip',x:e.offsetX,y:e.offsetY})}});
   zr.on('globalout',()=>marcar(-1));}}}"""


def clima_todas(h):
    """Regla 135 → (html, correcciones). Reemplaza el armado de las series de gClimaTodas (generador viejo o nuevo)."""
    if "/*regla135*/" in h:
        return h, []
    i = h.find("o.series=ck.map((k,i)=>({name:CL[k].nombre")
    fin_txt = "mk('gClimaTodas',o);}"
    j = h.find(fin_txt, i) if i >= 0 else -1
    if i < 0 or j < 0 or j - i > 2000:
        return h, []
    return h[:i] + CLIMA_TODAS_JS + h[j + len(fin_txt):], ["regla 135: «Máximas de la semana» legible en modo nocturno y ciudad resaltada al pasar el cursor"]


ESTILO_DIA = "html body .ts-kpi{background:transparent}"


def tasas_fondo(h):
    """Regla 136 → (html, correcciones)."""
    if 'id="cnAjustesDia"' in h or 'class="ts-kpi"' not in h or "</head>" not in h:
        return h, []
    return h.replace("</head>", f'<style id="cnAjustesDia">{ESTILO_DIA}</style></head>', 1), ["regla 136: recuadro de «Proyección de tasas» con el fondo del boletín"]


def _anio_clave(span, anio_hoy):
    t = re.sub(r"<[^>]+>", "", span).strip().lower()
    m = re.search(r"(1[89]|20)\d\d", t)
    if m:
        return float(m.group(0))
    return anio_hoy + 0.5 if t.startswith("hoy") else 9999.0


def astro_orden(h, hoy=None):
    """Regla 137 → (html, correcciones). Ordena las tarjetas de «Chile en la astronomía mundial» por año (orden estable)."""
    a = h.find('<div class="ch-grid">')
    if a < 0:
        return h, []
    ini = a + len('<div class="ch-grid">')
    items, k = [], ini
    while h.startswith('<div class="ch-it">', k):
        f = h.find("</div>", k)
        if f < 0:
            return h, []
        items.append(h[k:f + 6]); k = f + 6
    if len(items) < 2 or not h.startswith("</div>", k):
        return h, []
    anio = (hoy or dt.date.today()).year
    claves = [_anio_clave((re.search(r'<span class="ch-a">(.*?)</span>', x) or re.search("()", "")).group(1), anio) for x in items]
    orden = [x for _, _, x in sorted(zip(claves, range(len(items)), items))]
    if orden == items:
        return h, []
    return h[:ini] + "".join(orden) + h[k:], ["regla 137: «Chile en la astronomía mundial» ordenada por año"]



def _num1(v, dec=1):
    return f"{v:.{dec}f}".replace(".", ",")


def _esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def sismos_csn(h, datos="datos", hasta=None):
    """Regla 140 → (html, correcciones). Con el catálogo del CSN que bajó el robot (datos/sismos.csv, origen CSN, de menos de
    30 horas), rehace «Sismos de las últimas 24 horas» si la edición dice que no hubo, que no hay registro o cita al USGS."""
    import csv, io
    a = h.find('"sismos"><h2>')
    if a < 0:
        return h, []
    b = h.find("</h2>", a) + 5
    c = h.find("</section>", b)
    if b < 5 or c < 0:
        return h, []
    actual = h[b:c]
    if not ("No hubo sismos" in actual or "Sin registro de sismos" in actual or "USGS" in actual):
        return h, []
    try:
        est = (json.load(open(os.path.join(datos, "estado.json"), encoding="utf-8")).get("fuentes") or {}).get("sismos") or {}
        txt = open(os.path.join(datos, "sismos.csv"), encoding="utf-8").read()
    except (OSError, ValueError):
        return h, []
    if est.get("origen") != "CSN" or not est.get("ok"):
        return h, []
    tz = dt.timezone(dt.timedelta(hours=-3))
    try:
        leido = dt.datetime.fromisoformat(str(est.get("hora")))
    except ValueError:
        return h, []
    fin = hasta or dt.datetime.now(tz).replace(tzinfo=None)
    if leido.tzinfo:
        leido = leido.astimezone(tz).replace(tzinfo=None)
    if abs((fin - leido).total_seconds()) > 30 * 3600:
        return h, []
    L = []
    for f in csv.DictReader(io.StringIO(txt)):
        try:
            t = dt.datetime.strptime(f["fecha_local"], "%Y-%m-%d %H:%M:%S")
            x = {"t": t, "lat": float(f["lat"]), "lon": float(f["lon"]), "prof": float(f["profundidad_km"] or 0), "mag": float(f["magnitud"]),
                 "ref": (f.get("referencia") or "").strip()}
        except (KeyError, ValueError):
            continue
        if fin - dt.timedelta(hours=24) <= t <= fin + dt.timedelta(minutes=5):
            L.append(x)
    url = est.get("url") or "https://www.sismologia.cl/"
    fte = f'<a href="{_esc(url)}" target="_blank" rel="noopener">Centro Sismológico Nacional, Universidad de Chile</a>'
    hoy = fin.date()

    def cuando(x):
        rel = {0: "hoy ", 1: "ayer "}.get((hoy - x["t"].date()).days, "")
        return f'{rel}{x["t"]:%d-%m} · {x["t"]:%H:%M}'
    if not L:
        nuevo = f"<p>No hubo sismos registrados en las últimas 24 horas. Fuente: {fte}.</p>"
    else:
        my = max(L, key=lambda x: x["mag"])
        m4 = sum(1 for x in L if x["mag"] >= 4)
        top = sorted(L, key=lambda x: -x["mag"])[:10]
        filas = "".join(f'<tr><td class="mk">{_esc(cuando(x))}</td><td><b>{_num1(x["mag"])}</b></td><td>{_esc(x["ref"])}</td>'
                        f'<td>{_num1(x["prof"], 0)}&nbsp;km</td></tr>' for x in top)
        nuevo = (f'<div class="kpis"><div class="kpi"><span class="kn">Sismos registrados</span><span class="kv">{len(L)}</span><span class="kf">últimas 24 horas</span></div>'
                 f'<div class="kpi"><span class="kn">Mayor magnitud</span><span class="kv">{_num1(my["mag"])}</span><span class="kf">{_esc(my["ref"])} · {_esc(cuando(my))}</span></div>'
                 f'<div class="kpi"><span class="kn">Magnitud 4 o más</span><span class="kv">{m4}</span><span class="kf">perceptibles en general</span></div></div>'
                 '<div class="dos sismos"><div class="chart" id="gSismos" data-h="560" role="img" aria-label="Mapa de los sismos de las últimas 24 horas"></div>'
                 '<div><p class="sub"><b>Los de mayor magnitud</b> (hora local)</p><div class="tabla"><table><thead><tr><th>Fecha y hora</th><th>Mag.</th><th>Referencia</th><th>Prof.</th></tr></thead>'
                 f'<tbody>{filas}</tbody></table></div><p class="sub">El tamaño del punto indica la magnitud y el color la profundidad (rojo: superficial; azul: profundo).</p></div></div>'
                 f'<p class="fuente">Fuente: {fte}. Magnitudes locales preliminares de 2,5 o más; ante un sismo fuerte en la costa, seguir las instrucciones de SENAPRED y del SHOA.</p>')
    h = h[:b] + nuevo + h[c:]
    # dato del mapa (D.v39.sismos)
    datos_mapa = json.dumps([[x["lon"], x["lat"], x["mag"], x["prof"], x["ref"], cuando(x)] for x in sorted(L, key=lambda x: x["t"], reverse=True)], ensure_ascii=False)
    v = h.find('"v39":{')
    if v >= 0:
        k = h.find('"sismos":[', v)
        if k >= 0:
            fin_k, prof = k + len('"sismos":'), 0
            for j in range(fin_k, len(h)):
                prof += {"[": 1, "]": -1}.get(h[j], 0)
                if prof == 0:
                    break
            h = h[:fin_k] + datos_mapa + h[j + 1:]
        else:
            h = h[:v + 7] + '"sismos":' + datos_mapa + "," + h[v + 7:]
        # sin sismos el generador no incluye el contorno de Chile para el mapa: se toma el guardado (Natural Earth, el mismo del generador)
        if L and h.find('"mapa":[["', v, v + 3000000) < 0:
            try:
                geo = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa-sismos.json"), encoding="utf-8").read().strip()
                h = h[:v + 7] + '"mapa":' + geo + "," + h[v + 7:]
            except OSError:
                pass
    # ficha de «Hoy en 60 segundos»
    h = re.sub(r'<a class="chip60" href="#sismos">.*?</a>', "", h, count=1, flags=re.S)
    if L:
        chip = (f'<a class="chip60" href="#sismos"><span class="i60">◎</span><span class="t60">Sismo mayor 24 h</span>'
                f'<span class="v60"><b>M {_num1(my["mag"])}</b> · {_esc(my["ref"])}</span></a>')
        m = h.find('<a class="chip60" href="#mar">')
        if m < 0:
            m = h.find('<a class="chip60" href="#onomastico">')
        if m >= 0:
            h = h[:m] + chip + h[m:]
    return h, [f"regla 140: sismos de las últimas 24 horas desde el Centro Sismológico Nacional ({len(L)})"]



LEMA_ES = "Chile, país de paisajes y oportunidades para disfrutar e invertir"
LEMA_EN = "Chile, a land of landscapes and opportunities to enjoy and invest in"
LEMA_PT = "Chile, país de paisagens e oportunidades para aproveitar e investir"
LEMA_FR = "Chili, terre de paysages et d’opportunités où profiter et investir"
LEMA_DE = "Chile, ein Land voller Landschaften und Chancen zum Genießen und Investieren"
# 04-12-2026 (ajuste 62): el lema en los 5 idiomas del selector; cada uno se ve solo con su idioma
LEMA_CSS = (".franja.lema{justify-content:center;text-align:center;font-style:italic;letter-spacing:.01em;font-size:16px;line-height:1.4;padding:8px 0;display:block;text-wrap:balance}"   # 04-12 13:37: letra un poco mayor
            ".franja.lema .lema-en,.franja.lema .lema-pt,.franja.lema .lema-fr,.franja.lema .lema-de{display:none}"
            "html[lang|=en] .franja.lema .lema-es,html[lang|=pt] .franja.lema .lema-es,html[lang|=fr] .franja.lema .lema-es,html[lang|=de] .franja.lema .lema-es{display:none}"
            "html[lang|=en] .franja.lema .lema-en,html[lang|=pt] .franja.lema .lema-pt,html[lang|=fr] .franja.lema .lema-fr,html[lang|=de] .franja.lema .lema-de{display:inline}")
LEMA_OTROS = (f'<span class="lema-pt" data-no-tr lang="pt-BR">{LEMA_PT}</span><span class="lema-fr" data-no-tr lang="fr">{LEMA_FR}</span>'
              f'<span class="lema-de" data-no-tr lang="de">{LEMA_DE}</span>')


def franja_lema(h):
    """Regla 141 → (html, correcciones)."""
    m = re.search(r'<div class="franja"><span>((?:Reporte del|Report for|Report of)[^<]*)</span><span>[^<]*</span></div>', h)
    corr = []
    if m:
        nuevo = (f'<div class="franja lema" data-fecha="{m.group(1)}"><span class="lema-es" data-no-tr>{LEMA_ES}</span>'
                 f'<span class="lema-en" data-no-tr lang="en">{LEMA_EN}</span>{LEMA_OTROS}</div>')
        h = h[:m.start()] + nuevo + h[m.end():]
        corr.append("regla 141: franja con el lema «Chile, país de paisajes y oportunidades para disfrutar e invertir»")
    if 'class="franja lema"' in h and 'id="cnLema"' not in h and "</head>" in h:   # también si el lema ya vino del generador
        h = h.replace("</head>", f'<style id="cnLema">{LEMA_CSS}</style></head>', 1)
    return h, corr


def lema_estilo(h):
    """Regla 141 (13:37): actualiza el estilo del lema en una edición que ya lo tiene."""
    corr = []
    if 'class="lema-en"' in h and 'class="lema-pt"' not in h:   # ajuste 62: portugués, francés y alemán
        h = re.sub(r'(<span class="lema-en"[^>]*>[^<]*</span>)', lambda x: x.group(1) + LEMA_OTROS, h, count=1)
        corr.append("ajuste 62: lema en portugués, francés y alemán")
    m = re.search(r'<style id="cnLema">([^<]*)</style>', h)
    if not m or m.group(1) == LEMA_CSS:
        return h, corr
    return h[:m.start(1)] + LEMA_CSS + h[m.end(1):], corr + ["regla 141: estilo del lema al día"]





def _aqi_color(a):
    return "#3A9D5D" if a <= 50 else "#D9AE52" if a <= 100 else "#E07B24" if a <= 150 else "#C0392B" if a <= 200 else "#7D3C98"


def _slug(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def aire_github(h, datos="datos", hasta=None):
    """Regla 145 → (html, correcciones). 04-12-2026 17:58 (Germán: «En el encabezado ... "Hoy en 60 segundos" faltó el KPI del
    "Indice en Santiago"»): la calidad del aire que el robot baja cada día (datos/aire.json, SINCA vía aqicn.org) no llegaba a la
    edición porque la Skill la buscaba con un nombre viejo («aire») en estado.json. Si una tarjeta de ciudad quedó solo con el enlace
    a IQAir y aire.json trae esa ciudad medida hace menos de 30 horas, pone su medición; y agrega el KPI «Aire en Santiago»."""
    if '"uvc"' not in h and "chips60" not in h:
        return h, []
    try:
        A = json.load(open(os.path.join(datos, "aire.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return h, []
    tz = dt.timezone(dt.timedelta(hours=-3))
    fin = hasta or dt.datetime.now(tz).replace(tzinfo=None)
    med = {}
    for c in A.get("ciudades") or []:
        try:
            m = dt.datetime.fromisoformat(str(c.get("medido"))[:16].replace(" ", "T"))
        except ValueError:
            continue
        if isinstance(c.get("aqi_us"), (int, float)) and -2 * 3600 <= (fin - m).total_seconds() <= 30 * 3600:
            med[_slug(c["nombre"])] = c
    if not med:
        return h, []
    corr = []

    def texto(c):
        m = str(c.get("medido"))
        return (f'<span class="semaforo" style="background:{_aqi_color(c["aqi_us"])}"></span>Aire: <b>{_esc(c.get("categoria", ""))}</b> '
                f'(ICA {int(c["aqi_us"])}' + (f', MP2,5 {int(round(c["pm25"]))} µg/m³' if isinstance(c.get("pm25"), (int, float)) else "")
                + f') <small>· medido {m[8:10]}-{m[5:7]} {m[11:16]}</small>')

    def tarjeta(mt):
        nombre = mt.group(1)
        c = med.get(_slug(nombre.split(" y ")[0])) or med.get(_slug(nombre))
        if not c:
            return mt.group(0)
        corr.append(nombre)
        return mt.group(0)[:mt.start(2) - mt.start(0)] + texto(c) + mt.group(0)[mt.end(2) - mt.start(0):]
    h = re.sub(r'<div class="uvc"><span class="mn">([^<]+)</span>(?:(?!</div>).)*?<span class="uva">(<a href="https://www\.iqair\.com[^"]*"[^>]*>Calidad del aire en vivo \(IQAir\) ↗</a>)</span></div>',
               tarjeta, h, flags=re.S)
    out = ["regla 145: calidad del aire de GitHub en " + ", ".join(corr)] if corr else []
    s = med.get("santiago")
    if s and "chips60" in h and "Aire en Santiago" not in h:
        chip = (f'<a class="chip60" href="#clima"><span class="i60">≋</span><span class="t60">Aire en Santiago</span>'
                f'<span class="v60"><b>{_esc(s.get("categoria", ""))}</b> (ICA {int(s["aqi_us"])})</span></a>')
        k = h.find('<a class="chip60" href="#sismos">')
        if k < 0:
            k = h.find('<a class="chip60" href="#mar">')
        if k > 0:
            h = h[:k] + chip + h[k:]
            out.append("regla 145: KPI «Aire en Santiago» en Hoy en 60 segundos")
    return h, out


# Regla 192 (10-12-2026 16:16, Germán: «Agrega 4 ciudades adicionales para el "Pronóstico del Tiempo", pero que sean altamente pobladas y
# visitadas»; 16:55: «Aplica los cambios»). Calama, Rancagua, Chillán y Valdivia (Censo 2024 y ocupación de Sernatur). La Skill las trae
# desde el ajuste 63; mientras ese paquete no esté subido, la puerta las agrega con lo que el robot ya baja (Open-Meteo por hora, UV de
# cielo despejado y aire). Si la edición ya las trae, no hace nada.
CIUDADES_192 = (("calama", "Calama", -22.4560, -68.9293, "antofagasta"), ("rancagua", "Rancagua", -34.1708, -70.7444, "concepcion"),
                ("chillan", "Chillán", -36.6066, -72.1034, "concepcion"), ("valdivia", "Valdivia", -39.8142, -73.2459, "puerto-montt"))
ORDEN_192 = ["arica", "iquique", "calama", "antofagasta", "la-serena", "valparaiso-y-vina-del-mar", "santiago", "rancagua", "chillan",
             "concepcion", "temuco", "valdivia", "puerto-montt", "punta-arenas"]
_DIAS_192 = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
_DESC_192 = (("thunder", "Tormenta"), ("snow", "Nieve"), ("sleet", "Aguanieve"), ("heavyrain", "Lluvia intensa"), ("lightrain", "Lluvia débil"),
             ("rainshowers", "Chubascos"), ("rain", "Lluvia"), ("fog", "Niebla"), ("partlycloudy", "Parcialmente nublado"),
             ("fair", "Mayormente despejado"), ("clearsky", "Despejado"), ("cloudy", "Nublado"))


def _n192(v):
    return "—" if v is None else f"{v:,.0f}".replace(",", ".")


def _sol192(fecha, lat, lon, altitud, salida):
    """Hora local de amanecer u ocaso (altitud −0,833°) o fin del crepúsculo civil (−6°), algoritmo NOAA (±2 min)."""
    import math
    from zoneinfo import ZoneInfo
    g = 2 * math.pi / 365 * (fecha.timetuple().tm_yday - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    la = math.radians(lat)
    c = math.cos(math.radians(90 - altitud)) / (math.cos(la) * math.cos(decl)) - math.tan(la) * math.tan(decl)
    if abs(c) > 1:
        return "—"
    ha = math.degrees(math.acos(c))
    m = 720 - 4 * (lon + (ha if salida else -ha)) - eqt
    t = dt.datetime(fecha.year, fecha.month, fecha.day, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=m)
    return t.astimezone(ZoneInfo("America/Santiago")).strftime("%H:%M")


def _dias192(filas, desde, uv):
    """Filas por hora de Open-Meteo (UTC) → 7 días locales, igual que el generador (mín/máx, humedad media, viento máximo, rumbo medio,
    cielo cerca de las 13:00)."""
    import math
    from zoneinfo import ZoneInfo
    z, por = ZoneInfo("America/Santiago"), {}
    for f in filas:
        try:
            t = dt.datetime.fromisoformat(str(f["time"]).replace("Z", "+00:00")).astimezone(z)
        except (KeyError, ValueError):
            continue
        if f.get("temp") is not None:
            por.setdefault(t.date(), []).append((t, f))
    out = []
    for i in range(7):
        d = desde + dt.timedelta(days=i)
        L = por.get(d) or []
        if not L:
            continue
        tt = [float(f["temp"]) for _, f in L]
        hr = [float(f["hr"]) for _, f in L if f.get("hr") is not None]
        vs = [(float(f["viento"]), float(f["dir"])) for _, f in L if f.get("viento") is not None and f.get("dir") is not None]
        sim = str(min(L, key=lambda x: abs(x[0].hour - 13))[1].get("simbolo") or "").lower()
        sx, cx = sum(v * math.sin(math.radians(a)) for v, a in vs), sum(v * math.cos(math.radians(a)) for v, a in vs)
        out.append({"fecha": d.isoformat(), "tmin": round(min(tt), 1), "tmax": round(max(tt), 1), "humedad": round(sum(hr) / len(hr)) if hr else None,
                    "viento": round(max(v for v, _ in vs) * 3.6) if vs else None,
                    "dir": ["N", "NE", "E", "SE", "S", "SO", "O", "NO"][int((math.degrees(math.atan2(sx, cx)) % 360) / 45 + 0.5) % 8] if vs else "",
                    "desc": next((t for k, t in _DESC_192 if k in sim), "—"), "uv": uv.get(d.isoformat())})
    return out


def ciudades_192(h, datos="datos"):
    """Regla 192 → (html, correcciones)."""
    if 'class="monedas tira-ciudades"' not in h:
        return h, []
    faltan = [c for c in CIUDADES_192 if f'data-grupo="clima" data-k="{c[0]}"' not in h]
    if not faltan:
        return h, []
    m = re.search(r'name="cofrade-memoria" content="\{&quot;fecha&quot;:&quot;(\d{4}-\d{2}-\d{2})', h) or re.search(r'Cofrade-News-(\d{4}-\d{2}-\d{2})', h)
    try:
        if not m:
            return h, []
        hoy = dt.date.fromisoformat(m.group(1))
        J = json.load(open(os.path.join(datos, "clima-openmeteo.json"), encoding="utf-8"))
        if abs((dt.date.fromisoformat(J["fecha"]) - hoy).days) > 1:
            return h, []
    except (OSError, ValueError, KeyError):
        return h, []
    uv = {}
    try:
        for ln in open(os.path.join(datos, "uv.csv"), encoding="utf-8"):
            p = ln.strip().split(",")
            if len(p) == 3:
                uv.setdefault(p[0], {})[p[1]] = round(float(p[2]), 1)
    except (OSError, ValueError):
        pass
    D, ini, fin = _objeto_d(h)
    if D is None or not isinstance((D.get("v38") or {}).get("clima"), dict):
        return h, []
    hechas = []
    for slug, nombre, lat, lon, _ in faltan:
        dias = _dias192(J.get("ciudades", {}).get(slug) or [], hoy, uv.get(slug, {}))
        if len(dias) < 7 or dias[0]["fecha"] != hoy.isoformat():
            continue
        for x in dias:
            f = dt.date.fromisoformat(x["fecha"])
            x["amanecer"], x["ocaso"], x["crep_v"] = _sol192(f, lat, lon, -0.833, True), _sol192(f, lat, lon, -0.833, False), _sol192(f, lat, lon, -6, False)
        hechas.append((slug, nombre, dias))
    if not hechas:
        return h, []

    def antes_de(slug, patron):
        """Posición del elemento de la ciudad que sigue a «slug» en el orden norte-sur (o −1)."""
        for k in ORDEN_192[ORDEN_192.index(slug) + 1:]:
            i = h.find(patron.format(k))
            if i >= 0:
                return i
        return -1

    for slug, nombre, dias in hechas:
        x0 = dias[0]
        boton = (f'<button type="button" class="moneda ciudad-btn" data-grupo="clima" data-k="{slug}" aria-pressed="false">'
                 f'<span class="mn">{_esc(nombre)}</span><span class="mv">{_n192(x0["tmax"])}° / {_n192(x0["tmin"])}°</span>'
                 f'<span class="mf">hoy · {_esc(x0["desc"])}</span></button>')
        filas = "".join(
            f"<tr><td class='mk'>{_DIAS_192[dt.date.fromisoformat(x['fecha']).weekday()]} {x['fecha'][8:10]}-{x['fecha'][5:7]}</td>"
            f"<td>{_esc(x['desc'])}</td><td>{_n192(x['tmin'])}°</td><td><b>{_n192(x['tmax'])}°</b></td><td>{_n192(x['humedad'])}%</td>"
            f"<td>{_n192(x['viento'])} km/h {_esc(x['dir'])}</td><td>{_n192(x['uv']) if x['uv'] is not None else '—'}</td>"
            f"<td>{x['amanecer']}</td><td>{x['ocaso']}</td><td>{x['crep_v']}</td></tr>" for x in dias)
        panel = (f'<div class="panel-ciudad" data-grupo="clima" data-k="{slug}"><h3 class="ciudad-tit">{_esc(nombre)}</h3><div class="tabla"><table><thead><tr>'
                 '<th>Día</th><th>Cielo</th><th>Mín</th><th>Máx</th><th>Humedad</th><th>Viento máx.</th><th>UV máx.</th><th>Amanecer</th><th>Ocaso</th>'
                 f'<th>Fin crepúsculo</th></tr></thead><tbody>{filas}</tbody></table></div></div>')
        i = antes_de(slug, '<button type="button" class="moneda ciudad-btn" data-grupo="clima" data-k="{}"')
        if i < 0:
            continue
        h = h[:i] + boton + h[i:]
        i = antes_de(slug, '<div class="panel-ciudad" data-grupo="clima" data-k="{}"')
        if i >= 0:
            h = h[:i] + panel + h[i:]
        u = x0["uv"]
        if u is not None and '<div class="uvc">' in h:
            ur = round(u)
            cat, col = (("Bajo", "#2E7D4A") if ur < 3 else ("Moderado", "#E8C35A") if ur < 6 else ("Alto", "#A84E0A") if ur < 8
                        else ("Muy alto", "#C0392B") if ur < 11 else ("Extremo", "#7D3C98"))
            iq = {"calama": "antofagasta/calama", "rancagua": "o-higgins/rancagua", "chillan": "biobio/chillan", "valdivia": "los-rios/valdivia"}[slug]
            tarjeta = (f'<div class="uvc"><span class="mn">{_esc(nombre)}</span><span class="uvv">UV {ur}</span>'
                       f'<span class="uvk" style="background:{col};color:{"#3B2A00" if col == "#E8C35A" else "#FFFFFF"}">{cat}</span>'
                       f'<span class="uva"><a href="https://www.iqair.com/chile/{iq}" target="_blank" rel="noopener">Calidad del aire en vivo (IQAir) ↗</a></span></div>')
            for k in ORDEN_192[ORDEN_192.index(slug) + 1:]:
                nom_k = {"valparaiso-y-vina-del-mar": "Valparaíso y Viña del Mar", "la-serena": "La Serena", "puerto-montt": "Puerto Montt",
                         "punta-arenas": "Punta Arenas", "concepcion": "Concepción"}.get(k, k.capitalize())
                j = h.find(f'<div class="uvc"><span class="mn">{nom_k}</span>')
                if j >= 0:
                    h = h[:j] + tarjeta + h[j:]
                    break
    # datos de los gráficos, en el orden norte-sur
    D, ini, fin = _objeto_d(h)
    cl = dict(D["v38"]["clima"])
    for slug, nombre, dias in hechas:
        cl[slug] = {"nombre": nombre, "dias": [[x["fecha"], x["tmin"], x["tmax"], x["humedad"], x["viento"], x["dir"], x["desc"]] for x in dias]}
    D["v38"]["clima"] = {k: cl[k] for k in sorted(cl, key=lambda k: ORDEN_192.index(k) if k in ORDEN_192 else 99)}
    if isinstance((D.get("v39") or {}).get("uv"), list):
        L = [x for x in D["v39"]["uv"] if x and x[0] not in {n for _, n, _ in hechas}]
        L += [[n, round(d[0]["uv"])] for _, n, d in hechas if d[0]["uv"] is not None]
        pos = {"Valparaíso y Viña del Mar": "valparaiso-y-vina-del-mar"}
        D["v39"]["uv"] = sorted(L, key=lambda x: ORDEN_192.index(pos.get(x[0], _slug(x[0]))) if pos.get(x[0], _slug(x[0])) in ORDEN_192 else 99)
    h = h[:ini] + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + h[fin:]
    # fuentes honestas y gráficos legibles con 14 ciudades (lo mismo que trae el ajuste 63)
    nombres = ", ".join(n for _, n, _ in hechas)
    nota = f" {nombres}: Open-Meteo (open-meteo.com, CC BY 4.0), con UV de cielo despejado."
    k = h.find('<p class="fuente">', h.find('id="gClimaTodas"'))
    if k >= 0:
        e = h.find("</p>", k)
        h = h[:e] + nota + h[e:]
    k = h.find('<p class="fuente">UV: MET Norway (CC BY 4.0).')
    if k >= 0:
        k += len('<p class="fuente">UV: MET Norway (CC BY 4.0).')
        h = h[:k] + f" {nombres}: Open-Meteo (CC BY 4.0)." + h[k:]
    h = h.replace(" const o=base();o.legend={type:'scroll',top:0,textStyle:{color:css('--gris')}};o.grid={left:40,right:16,top:52,bottom:30,containLabel:true};",
                  " const o=base();const anchoT=(document.getElementById('gClimaTodas')||{}).clientWidth||0,dosF=ck.length>10&&anchoT>=700;"
                  "o.legend={type:dosF?'plain':'scroll',top:0,itemGap:dosF?12:10,textStyle:{color:css('--gris')}};"
                  "o.grid={left:40,right:16,top:dosF?78:52,bottom:30,containLabel:true};", 1)
    h = h.replace("rotate:document.getElementById('gUV')&&document.getElementById('gUV').clientWidth<600?40:0}",
                  "rotate:(e=>e&&(e.clientWidth<600||e.clientWidth/Math.max(1,V9.uv.length)<95)?40:0)(document.getElementById('gUV'))}", 1)
    return h, ["regla 192: pronóstico, UV y aire de " + nombres]


# Regla 145 (04-12-2026 17:58, Germán: «faltó el KPI del "Indice en Santiago"... ninguno de los Agentes Auditores y el Centinela fue
# capaz de detectar»): las tarjetas que «Hoy en 60 segundos» debe traer SIEMPRE. Las revisan la puerta (antes de enviar), el Vigía
# (cada 3 horas, lo leen los auditores) y el control de calidad de la Skill. «a|b» = cualquiera de las dos.
OBLIGATORIOS_60 = ("Santiago hoy", "Índice UV", "Dólar", "IPSA", "Aire en Santiago", "Sismo mayor 24 h", "Pleamar Valparaíso", "Marejadas",
                   "Próximo feriado", "Próxima conmemoración naval|Hoy se conmemora", "Onomástico", "Conflictos en seguimiento")


def _area_marejada(a):
    t = a.get("sector") or a.get("titulo") or ""
    m = re.search(r"ÁREA COSTERA AFECTADA:\s*(.+?)\.?\s*\d\.", t) or re.search(r"sector\s+(.+?)\.\s*\d\.", t)
    t = (m.group(1) if m else t).strip(" .-<>")
    return re.sub(r"\bArch\.\s*", "Archipiélago ", t)[:110]


def marejadas_60(h, datos="datos", hoy=None):
    """Regla de la puerta (28-12-2026, puerta en rojo: «Hoy en 60 segundos» sin la tarjeta «Marejadas»). El aviso 54/2026 terminó el
    27-12 y el generador dejó fuera la tarjeta en vez de poner «Sin avisos vigentes». Si falta, se arma desde datos/marejadas.json
    (DIRECTEMAR): aviso vigente hoy → «Aviso vigente · zona»; aviso que empieza después → «Aviso desde el DD-MM»; si no, «Sin avisos
    vigentes». Solo con el archivo de hace 2 días o menos: con datos viejos no se afirma nada."""
    a = h.find('<div class="chips60">')
    b = h.find("</div>", a) if a >= 0 else -1
    if b < 0 or re.search(r'<span class="t60">Marejadas</span>', h[a:b]):
        return h, []
    try:
        M = json.load(open(os.path.join(datos, "marejadas.json"), encoding="utf-8"))
        hoy = hoy or dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
        if (dt.date.fromisoformat(hoy) - dt.date.fromisoformat(M["fecha"][:10])).days > 2:
            return h, []
    except (OSError, ValueError, KeyError, TypeError):
        return h, []
    vig, prox = [], []
    for x in M.get("avisos") or []:
        if str(x.get("estado", "")).lower() in ("terminado", "vencido", "cancelado") or (x.get("hasta") or "9999") < hoy:
            continue
        (prox if (x.get("desde") or "") > hoy else vig).append(x)
    if vig:
        v = f'<b>Aviso vigente</b> · {_esc(_area_marejada(vig[0]))}'
        i60 = "⚠"
    elif prox:
        d = min(x["desde"] for x in prox)
        v = f'<b>Aviso desde el {d[8:10]}-{d[5:7]}</b> · {_esc(_area_marejada(prox[0]))}'
        i60 = "⚠"
    else:
        v, i60 = "Sin avisos vigentes", "≈"
    chip = f'<a class="chip60" href="#mar"><span class="i60">{i60}</span><span class="t60">Marejadas</span><span class="v60">{v}</span></a>'
    k = h.find('<a class="chip60" href="#feriados">', a, b)
    if k < 0:
        k = h.find('<a class="chip60" href="#onomastico">', a, b)
    if k < 0:
        k = b
    return h[:k] + chip + h[k:], ["Tarjeta «Marejadas» agregada a «Hoy en 60 segundos» (DIRECTEMAR, datos/marejadas.json)"]


def kpis60_faltantes(h):
    """Edición completa → lista de lo que falta en «Hoy en 60 segundos» y en el aire de las tarjetas de ciudades (vacía = completo)."""
    a = h.find('class="chips60"')
    if a < 0:
        return ["no está el bloque «Hoy en 60 segundos»"]
    b = h.find("</div>", a)
    tit = {re.sub(r"\s+", " ", t).strip() for t in re.findall(r'<span class="t60">([^<]+)</span>', h[a:b])}
    sin_sismos = "No hubo sismos registrados" in h
    falta = [f"«Hoy en 60 segundos» sin la tarjeta «{k.split('|')[0]}»" for k in OBLIGATORIOS_60
             if not (k == "Sismo mayor 24 h" and sin_sismos) and not any(x in tit for x in k.split("|"))]
    n, con = h.count('<div class="uvc">'), len(re.findall(r'<span class="uva">(?:<span class="semaforo"[^>]*></span>)?Aire:', h))
    if n >= 5 and con < (n + 1) // 2:
        falta.append(f"calidad del aire: solo {con} de {n} ciudades traen su medición")
    return falta


def precio_carrusel(h, crecer="sitio/modulos/crecer.js"):
    """Regla 242 (11-12-2026 23:03, Germán: «En el Newsletter dice que la publicidad en el carrusel cuesta UF1 y debería decir UF3...
    Corregir URGENTE!!»). El aviso propio «Publicite su empresa aquí» trae el precio fijo del generador; la puerta lo cambia por el del
    plan «Aviso en carrusel» (sitio/modulos/crecer.js, AUSPICIO) para que el correo, el PDF y Telegram digan lo mismo que /auspicia.
    El sitio, al servir la edición, pone además el precio que Germán haya editado en el Panel."""
    try:
        m = re.search(r'id: "carrusel"[^}]*?\buf: ([\d.]+)', open(crecer, encoding="utf-8").read())
    except OSError:
        return h, []
    if not m:
        return h, []
    uf = m.group(1).rstrip("0").rstrip(".") if "." in m.group(1) else m.group(1)
    uf = uf.replace(".", ",")
    n = [0]

    def cambia(x):
        if x.group(2) == uf:
            return x.group(0)
        n[0] += 1
        return f'{x.group(1)}Tarifa: UF {uf} /mes"><span class="pp-c">UF {uf}</span>'
    h = re.sub(r'(class="pub-precio" aria-label=")Tarifa: UF ([\d,]+) /mes"><span class="pp-c">UF [\d,]+</span>', cambia, h)
    return h, ([f"Precio del aviso en carrusel corregido a UF {uf} ({n[0]} carruseles)"] if n[0] else [])


def cifras_datos(h):
    """D.cifras de la edición → {sección: cantidad de cifras}. Vacío si no se puede leer."""
    i = h.find('"cifras":{')
    if i < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(h[i + 9:])
        return {k: len(v) for k, v in obj.items() if isinstance(v, list)}
    except ValueError:
        return {}


def cifras_con_grafico(h):
    """Regla 277 (13-12-2026, Vigía en rojo por gCif_economia). El gráfico «Cifras de la sección» se dibuja solo con 2 cifras o más
    (con una sola, el script de la edición lo salta). Si la sección trae 2 o más cifras en D.cifras y su recuadro «En cifras» quedó
    sin lienzo, se agrega; si trae menos de 2 y quedó un lienzo, se quita (un recuadro vacío se ve roto)."""
    corr, n = [], cifras_datos(h)
    for k, cant in n.items():
        lienzo = f'<div class="chart chico" id="gCif_{k}" role="img" aria-label="Cifras de la sección"></div>'
        if cant < 2:
            if lienzo in h:
                h = h.replace(lienzo, "", 1)
                corr.append(f"Lienzo vacío de «Cifras de la sección» de {k} quitado (trae {cant} cifra; el gráfico pide 2 o más)")
            continue
        if f'id="gCif_{k}"' in h:
            continue
        m = re.search(r'</div><figure class="cn-croquis"[^>]*?id="cnCroquis-' + k + '"', h)
        if not m:
            continue
        ini = h.rfind('<div class="cifras">', max(0, m.start() - 30000), m.start())
        if ini < 0 or 'class="chart' in h[ini:m.start()] or '<figure' in h[ini:m.start()]:
            continue
        h = h[:m.start()] + lienzo + h[m.start():]
        corr.append(f"Gráfico «Cifras de la sección» de {k} agregado (los datos estaban, faltaba el lienzo)")
    return h, corr


def aplicar(h):
    corr, avisos = [], []
    h, c, a = monedas(h)
    corr += c
    avisos += a
    h, c = efemeride_repetida(h)
    corr += c
    h, c = tres_sin_alerta(h)
    corr += c
    h, c = sin_mojibake(h)   # regla 187
    corr += c
    h, c = sin_no_leido(h)   # regla 605
    corr += c
    h, c = aguja_sin_repetidas(h)   # regla 366
    corr += c
    h, c = aguja_sin_comunas(h)   # regla 440
    corr += c
    h, c = aguja_titulo(h)   # regla 640
    corr += c
    h, c = aguja_cinco(h)   # regla 185
    corr += c
    h, c = aguja_medios(h)   # regla 214
    corr += c
    h, c = fuentes_cruzadas(h)   # regla 186
    corr += c
    h, c = (fuentes_buscadas_v2 if os.environ.get("CN_FUENTES_V2") == "1" else fuentes_buscadas)(h)   # reglas 725 y 762
    corr += c
    avisos += voto_tardio(h)
    h, c, a = indicadores_completos(h)
    corr += c
    avisos += a
    h, c, a = onomastico_60(h)
    corr += c
    avisos += a
    for f in (precio_carrusel, cifras_con_grafico, ciudades_192, clima_todas, tasas_fondo, astro_orden, sismos_csn, franja_lema, lema_estilo, aire_github, marejadas_60):
        h, c = f(h)
        corr += c
    return h, corr, avisos
