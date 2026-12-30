#!/usr/bin/env python3
"""Pulso del día de Cofrade News (06-11-2026; Germán: «optimizar las actualizaciones de las noticias en varias instancias a lo
largo de cada día»).

En peras y manzanas: la edición completa sale una vez al día (07:30). Entre medio, cada 2 horas, GitHub arma este «pulso»:
dólar, euro, UF, UTM y cobre (Banco Central vía mindicador.cl), IPSA en puntos (LarrainVial), bolsas del mundo y bitcoin,
los sismos de las últimas 24 horas, la calidad del aire medida y los titulares de las últimas horas de los medios (solo los que
están en español). Lo deja en datos/pulso.json y la portada de www.cofrad.es lo muestra en la franja «En vivo».
Gratis: no usa Claude ni ninguna cuenta de pago. Respeta el robots.txt de cada sitio (las mismas reglas de bajar.py).

  python pulso.py --salida datos
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bajar as B  # noqa: E402

SECCIONES = (("politica/chile", "Chile"), ("economia/chile", "Economía"), ("politica/mundo", "Mundo"),
             ("economia/mundo", "Economía mundial"), ("tecnologia", "Tecnología"), ("deportes", "Deportes"),
             ("ciencia", "Ciencia"), ("emprendimiento", "Emprendimiento"))
POR_SECCION = 5
HORAS_TITULARES = 12
# 17-11-2026 (Germán: «En el Landing page de www.cofrad.es está incompleta la cantidad de Indicadores económicos»): desde el 16-11
# mindicador.cl falla de día cuando lo pide GitHub (13 de 18 pulsos entre el 16-11 09:07 y el 17-11 17:07 salieron sin dólar, euro,
# UF, UTM ni cobre) y la franja «En vivo» quedaba sin ellos. Ahora cada indicador recorre una cascada y solo falta si no hay ningún
# dato confiable de sus últimos días: (1) mindicador.cl, (2) la API oficial del Banco Central (cuenta gratuita de GitHub), (3) lo que
# GitHub bajó en la mañana (datos/indicadores.json y datos/historia.json) y (4) el último pulso bueno. Cada cifra lleva su fecha.
INDICADORES = (   # clave, nombre, prefijo, sufijo, decimales, serie del Banco Central, días que vale el dato
    ("dolar", "Dólar observado", "$", "", 2, "F073.TCO.PRE.Z.D", 6),
    ("euro", "Euro", "$", "", 2, "F072.CLP.EUR.N.O.D", 6),
    ("yuan", "Yuan chino", "$", "", 2, "F072.CLP.CNY.N.O.D", 6),   # 21-11-2026: lo publica el Banco Central junto al dólar
    ("uf", "UF", "$", "", 2, "F073.UFF.PRE.Z.D", 3),
    ("utm", "UTM", "$", "", 0, "F073.UTR.PRE.Z.M", 40),
    ("tpm", "TPM", "", " %", 2, "F022.TPM.TIN.D001.NO.Z.D", 10),
    ("libra_cobre", "Cobre (libra)", "US$", "", 2, "F019.PPB.PRE.100.D", 6),
)
HISTORIA_CLAVE = {"dolar": "dolar", "euro": "euro", "yuan": "yuan", "uf": "uf", "tpm": "tpm", "libra_cobre": "cobre"}   # datos/historia.json
LUGARES = (("Arica", -18.48, -70.31), ("Iquique", -20.21, -70.15), ("Calama", -22.46, -68.93), ("Antofagasta", -23.65, -70.40),
           ("Copiapó", -27.37, -70.33), ("La Serena", -29.90, -71.25), ("Valparaíso", -33.05, -71.61), ("Santiago", -33.45, -70.67),
           ("Rancagua", -34.17, -70.74), ("Talca", -35.43, -71.66), ("Concepción", -36.83, -73.05), ("Temuco", -38.74, -72.59),
           ("Valdivia", -39.81, -73.25), ("Puerto Montt", -41.47, -72.94), ("Coyhaique", -45.57, -72.07), ("Punta Arenas", -53.16, -70.92),
           ("Ollagüe", -21.22, -68.25), ("San Pedro de Atacama", -22.91, -68.20), ("Ovalle", -30.60, -71.20), ("Chillán", -36.61, -72.10))


def _km(a, b, c, d):
    r = math.pi / 180
    x = math.sin((c - a) * r / 2) ** 2 + math.cos(a * r) * math.cos(c * r) * math.sin((d - b) * r / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))


def referencia(lat, lon):
    """«45 km al O de Iquique», con la ciudad más cercana de la lista y el rumbo en 8 direcciones."""
    nom, la, lo = min(LUGARES, key=lambda c: _km(lat, lon, c[1], c[2]))
    d = _km(la, lo, lat, lon)
    if d < 8:
        return f"cerca de {nom}"
    ang = (math.degrees(math.atan2((lon - lo) * math.cos(math.radians(la)), lat - la)) + 360) % 360
    rumbo = ("N", "NE", "E", "SE", "S", "SO", "O", "NO")[int((ang + 22.5) // 45) % 8]
    return f"{round(d)} km al {rumbo} de {nom}"


def _vigente(fecha, hoy, dias):
    """¿El dato es de hoy o de los `dias` anteriores? (nunca del futuro: la UF se publica con semanas de anticipación)."""
    try:
        f = dt.date.fromisoformat(str(fecha)[:10])
    except ValueError:
        return False
    return 0 <= (hoy - f).days <= dias


def _leer(carpeta, nombre):
    try:
        return json.load(open(os.path.join(carpeta, nombre), encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None


def indicadores(estado, carpeta=None):
    """→ lista de indicadores en el orden de INDICADORES. `carpeta` (datos/) habilita los respaldos guardados por GitHub."""
    hoy = B.ahora().date()
    out, origen = {}, {}

    def poner(k, valor, fecha, fuente, de):
        t = next(x for x in INDICADORES if x[0] == k)
        if k in out or not isinstance(valor, (int, float)) or isinstance(valor, bool) or valor <= 0 or not _vigente(fecha, hoy, t[6]):
            return
        out[k] = {"clave": k, "nombre": t[1], "valor": valor, "prefijo": t[2], "sufijo": t[3], "decimales": t[4],
                  "fecha": str(fecha)[:10], "fuente": fuente}
        origen[k] = de

    j = B.pedir("https://mindicador.cl/api", estado, "indicadores", espera=(0, 20))   # 1) mindicador.cl
    for t in INDICADORES:
        x = (j or {}).get(t[0]) or {}
        poner(t[0], x.get("valor"), x.get("fecha"), "Banco Central de Chile (vía mindicador.cl)", "mindicador")
    auth = B._bcch_auth()   # 2) API oficial del Banco Central, solo para lo que falta
    if auth and len(out) < len(INDICADORES) and B.robots_permite(B.BCCH_URL, estado):
        for t in INDICADORES:
            if t[0] in out:
                continue
            desde = (hoy - dt.timedelta(days=t[6] + 3)).isoformat()
            url = f"{B.BCCH_URL}?{auth}&function=GetSeries&timeseries={t[5]}&firstdate={desde}&lastdate={hoy.isoformat()}"
            obs = B.cierres_bcch(B.pedir(url, estado, f"pulso_bcch_{t[0]}", espera=(0, 10), limite=40), hoy + dt.timedelta(days=1))
            if obs:
                poner(t[0], round(obs[-1][1], 4), obs[-1][0], "Banco Central de Chile", "banco_central")
    if carpeta:   # 3) lo que GitHub bajó en la mañana y 4) el último pulso bueno
        m = _leer(carpeta, "indicadores.json") or {}
        for t in INDICADORES:
            x = m.get(t[0]) if isinstance(m.get(t[0]), dict) else {}
            poner(t[0], x.get("valor"), x.get("fecha"), "Banco Central de Chile (vía mindicador.cl, lectura de la mañana)", "manana")
        h = ((_leer(carpeta, "historia.json") or {}).get("series")) or {}
        for k, hk in HISTORIA_CLAVE.items():
            d = (h.get(hk) or {}).get("datos") if isinstance(h.get(hk), dict) else None
            if isinstance(d, list) and d and isinstance(d[-1], list) and len(d[-1]) == 2:
                poner(k, d[-1][1], d[-1][0], "Banco Central de Chile", "manana")
        for x in (_leer(carpeta, "pulso.json") or {}).get("indicadores") or []:
            if isinstance(x, dict) and x.get("clave") in {t[0] for t in INDICADORES}:
                poner(x["clave"], x.get("valor"), x.get("fecha"), x.get("fuente") or "Banco Central de Chile", "pulso_anterior")
    # 21-11-2026 (Germán: «Hoy no se actualizaron los valores del Dólar, Euro y Yuan... Es importantísimo»): el Banco Central publica
    # cada tarde el valor que rige el día hábil siguiente; el sábado ya está el del lunes, calculado con el mercado del viernes.
    # mindicador.cl y el filtro «nunca del futuro» lo dejaban fuera. Para el dólar, el euro y el yuan se pide siempre al Banco Central
    # hasta 6 días adelante y, si trae una fecha más nueva que la elegida, gana esa, marcada con «rige» (la fecha en que rige).
    if auth and B.robots_permite(B.BCCH_URL, estado):
        for t in INDICADORES:
            if t[0] not in ("dolar", "euro", "yuan"):
                continue
            desde = (hoy - dt.timedelta(days=t[6] + 3)).isoformat()
            url = (f"{B.BCCH_URL}?{auth}&function=GetSeries&timeseries={t[5]}&firstdate={desde}"
                   f"&lastdate={(hoy + dt.timedelta(days=6)).isoformat()}")
            obs = B.cierres_bcch(B.pedir(url, estado, f"pulso_bcch_rige_{t[0]}", espera=(0, 10), limite=40), hoy + dt.timedelta(days=7))
            if obs and obs[-1][1] > 0 and (t[0] not in out or obs[-1][0] > out[t[0]]["fecha"]):
                out[t[0]] = {"clave": t[0], "nombre": t[1], "valor": round(obs[-1][1], 4), "prefijo": t[2], "sufijo": t[3], "decimales": t[4],
                             "fecha": obs[-1][0], "fuente": "Banco Central de Chile"}
                if obs[-1][0] > hoy.isoformat():
                    out[t[0]]["rige"] = obs[-1][0]
                    out[t[0]]["publicado"] = (obs[-2][0] if len(obs) > 1 else hoy.isoformat())
                origen[t[0]] = "banco_central_rige"
    faltan = [t[1] for t in INDICADORES if t[0] not in out]
    estado["indicadores_cascada"] = {"ok": not faltan, "hora": B.ahora().isoformat(timespec="seconds"), "origen": origen,
                                     "error": ("sin dato: " + ", ".join(faltan)) if faltan else ""}
    return [out[t[0]] for t in INDICADORES if t[0] in out]


def ipsa(estado):
    """Puntos y variación del IPSA desde la página de mercados de LarrainVial (su robots.txt lo permite)."""
    url = "https://mercados.larrainvial.com/"
    if not B.robots_permite(url, estado):
        return None
    h = B.pedir(url, estado, "ipsa", como="text", espera=(0, 15), limite=40)
    if not h:
        return None
    t = B.html_a_texto(h)
    m = re.search(r"\bIPSA\b(.{0,160})", t, re.S)
    nums = re.findall(r"[+\-−]?\d{1,3}(?:\.\d{3})*,\d{1,2}", m.group(1)) if m else []
    if not nums:
        return None
    valor = float(nums[0].replace(".", "").replace(",", "."))
    if not 1000 <= valor <= 100000:
        return None
    out = {"nombre": "IPSA", "valor": valor, "fuente": "LarrainVial (Bolsa de Santiago)", "url": url,
           "hora": B.ahora().isoformat(timespec="minutes")}
    if len(nums) > 1:
        v = float(nums[1].replace("−", "-").replace(".", "").replace(",", "."))
        if abs(v) < 25:   # variación del día en %, nunca otra cifra de la página
            out["variacion_pct"] = v
    return out


# 23-11-2026 · Germán: «Los mercados (o bolsas mundiales) no se actualizaron hoy, tienen datos del 20 de Noviembre (este error es
# gravísimo...)». La edición de las 07:00 trae el último cierre (lunes = viernes), y FRED publica con un día de atraso (S&P 500 y
# Nasdaq salieron con el cierre del 19-11). LarrainVial (su robots.txt lo permite) publica todas las bolsas al instante: el pulso las
# lee cada 2 horas y la edición del día las actualiza en el gráfico «Mercados, variación diaria».
BOLSAS = [("IPSA", "IPSA"), ("IGPA", "IGPA"), ("S&P 500", "S&P 500"), ("NASDAQ COMP", "Nasdaq"), ("NASDAQ 100", "Nasdaq 100"),
          ("BOVESPA", "Bovespa"), ("MERVAL", "Merval"), ("FTSE 100", "FTSE 100"), ("DAX", "DAX"), ("IBEX 35", "IBEX 35"),
          ("NIKKEI 225", "Nikkei 225"), ("HANG SENG", "Hang Seng"), ("CSI 300", "CSI 300")]


def bolsas_de_texto(t):
    """Texto de la página de LarrainVial → [{nombre, valor, variacion_pct}] (solo cifras con forma de índice y variación creíble)."""
    t = re.sub(r"\s+", " ", str(t or "").replace("&amp;", "&"))
    out = []
    for clave, nombre in BOLSAS:
        m = re.search(r"(?<![A-Z&])" + re.escape(clave) + r"[\s|]+(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?)[\s|%]+([+\-−]?\s?\d{1,2},\d{1,2})(?!\d)", t)
        if not m:
            continue
        try:
            v = float(m.group(1).replace(".", "").replace(",", "."))
            pct = float(m.group(2).replace("−", "-").replace(" ", "").replace(",", "."))
        except ValueError:
            continue
        if 100 <= v <= 10_000_000 and abs(pct) < 25:
            out.append({"nombre": nombre, "valor": v, "variacion_pct": pct})
    return out


def bolsas(estado):
    url = "https://mercados.larrainvial.com/"
    if not B.robots_permite(url, estado):
        return None
    h = B.pedir(url, estado, "bolsas", como="text", espera=(0, 15), limite=40)
    if not h:
        return None
    t = B.html_a_texto(h)
    lista = bolsas_de_texto(t)
    if len(lista) < 5:   # la página cambió de forma: mejor nada que cifras dudosas (se guarda un trozo del texto para revisar)
        i = max(0, t.find("IGPA") - 120)
        estado["bolsas"] = {"ok": False, "hora": B.ahora().isoformat(timespec="seconds"), "url": url, "error": f"solo {len(lista)} bolsas",
                            "muestra": t[i:i + 500]}
        return None
    estado["bolsas"] = {"ok": True, "hora": B.ahora().isoformat(timespec="seconds"), "url": url, "n": len(lista), "error": ""}
    return {"lista": lista, "hora": B.ahora().isoformat(timespec="minutes"), "fuente": "LarrainVial", "url": url}


def sismos(estado, horas=24, maximo=5):
    csv = B.sismos(estado)
    out = []
    for fila in (csv or "").splitlines()[1:]:
        p = fila.split(",")
        try:
            f = dt.datetime.fromisoformat(p[0]).replace(tzinfo=B.TZ)
            lat, lon, prof, mag = float(p[1]), float(p[2]), float(p[3]), float(p[4])
        except (ValueError, IndexError):
            continue
        if B.ahora() - f <= dt.timedelta(hours=horas):
            out.append({"hora": f.isoformat(timespec="minutes"), "magnitud": mag, "profundidad_km": prof,
                        "referencia": referencia(lat, lon)})
    out.sort(key=lambda x: (-x["magnitud"], x["hora"]))
    return {"n": len(out), "mayores": out[:maximo], "fuente": "Servicio Geológico de EE. UU. (USGS)",
            "url": "https://earthquake.usgs.gov/earthquakes/map/"}


ES = set("de la el en los las del que por con para una un se su al y es más tras sobre sus ante entre como pero sin desde hasta este esta "
         "año años chile gobierno nuevo nueva".split())
EN = set("the of and to in for on with as by is are after how new from at its an be has have will why what who this that".split())


def arreglar(t):
    """«IrÃ¡n» → «Irán»: algunos RSS (Europa Press) llegan con la codificación doble."""
    t = str(t or "")
    if re.search(r"Ã[\x80-\xBF¡-ÿ]|Â[\xA0-\xBF]", t):
        try:
            return t.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return t


def es_espanol(titulo):
    """06-11-2026: todo título que ve el lector va en español (regla de Germán). Las notas en inglés se dejan fuera del pulso."""
    w = re.findall(r"[a-záéíóúñü]+", str(titulo or "").lower())
    es, en = sum(x in ES for x in w), sum(x in EN for x in w)
    return es > en or (en == 0 and bool(re.search(r"[áéíóúñ¿¡]", str(titulo or "").lower())))


def _en_espanol(n):
    f = str(n.get("fuente") or "").lower()
    return "inglés" not in f and "english" not in f and es_espanol(arreglar(n.get("titulo")))


# 26-11-2026 (Germán, con una revisión externa: «en Deportes aparece la gala de Miss Universo y un robo de camiones; en Economía Mundial
# sale duplicada una nota policial del padre de Meghan Markle; y en Ciencia se coló política electoral española y una oferta de Xiaomi.
# Un filtro rápido con IA antes de publicar, que reclasifique, descarte farándula y elimine duplicados»). Dos capas:
# (1) aquí, reglas fijas y seguras: horóscopo, farándula, concursos de belleza, ofertas y descuentos, sorteos, y la misma nota en dos
#     secciones (queda solo en la primera); (2) en el sitio, Workers AI reclasifica o descarta cada titular (sitio/modulos/curaduria.js),
#     por eso cada sección lleva además «extra»: hasta 7 candidatas que reemplazan a las que la IA saque.
DESCARTE = re.compile(
    r"hor[oó]scopo|signo zodiacal|\bzodiaco\b|\btarot\b|\bmiss (?:universo|universe|chile|mundo|world)\b|reina de belleza|certamen de belleza"
    r"|far[aá]ndula|\breality\b|\bmeghan markle\b|pr[ií]ncipe harry|kardashian|\bcelebrity\b|telenovela|\bchisme"
    r"|descuentos? de hasta|ofert[oó]n|\ben oferta\b|\bofertas? (?:de|en|para) (?:navidad|black|cyber|verano)|black friday|cyber ?(?:day|monday)"
    r"|\bcup[oó]n|precio m[aá]s bajo|a mitad de precio|rebajad[oa]s?\b|chollo|\bresultados? del (?:loto|kino|sorteo)|\bloter[ií]a\b"
    r"|¿sabr[ií]as distinguir|\btest (?:visual|de personalidad)|\bseg[uú]n los psic[oó]logos",
    re.I)
POR_SECCION_EXTRA = 7
CANDIDATOS = 30
# 08-12-2026 · Regla 174 (Germán, con capturas de la portada: «No publicamos crímenes y robos», «No publicamos criminología»; en
# Economía salió «Mujer en riesgo vital tras ser baleada en Conchalí» y en Mundo «Prisión para el detenido por la muerte de un
# compañero»). La crónica policial no se publica en ninguna sección, venga de donde venga. Regla fija, sin IA.
CRIMEN = re.compile(
    r"asesin|homicid|femicid|feminicid|parricid|\bbale(?:o|ad[oa]s?|aron|an)\b|balacera|tiroteo|\bdisparos?\b|apu[nñ]al|acuchill|sicari"
    r"|\bdetenid[oa]s?\b|\bdetienen\b|\bcapturad[oa]s?\b|\bprisi[oó]n (?:preventiva|para)\b|formalizad|\bimputad[oa]s?\b|\bcondenad[oa]s? a \d"
    r"|\brob(?:o|os|an|aron|ado|ada)\b|\basalt(?:o|an|aron|ante)|portonazo|encerrona|turbazo|\bnarco|secuestr|violaci[oó]n|abuso sexual"
    r"|\bcrimen(?:es)?\b|\bcriminal(?:es)?\b|delincuen|\bcad[aá]ver|\bsin vida\b|riesgo vital|\bmat[oó] a\b|\bmataron\b|ataque armado"
    r"|extorsi[oó]n|allanamiento|\bmuerte de un[ao]?\b|\bmurieron\b|\bv[ií]ctima fatal|\bacusad[oa]s? (?:por|de)\b|lavado de (?:dinero|activos)"
    r"|pr[oó]fug|escaparon|se fugaron|\bfugad[oa]s?\b|accidente fatal|\bmuerte de\b|\bfallecid[oa]s?\b|tragedia",
    re.I)


def descartable(titulo):
    t = str(titulo or "")
    return bool(DESCARTE.search(t) or CRIMEN.search(t) or re.match(r"Caso [A-ZÁÉÍÓÚÑ]\w+ [A-ZÁÉÍÓÚÑ]\w+", t))   # «Caso Nombre Apellido:» = crónica policial


# 08-12-2026 · Revisión fija de secciones (regla 174). La curaduría con Workers AI del sitio queda sin cuota desde media mañana (el
# audio y las traducciones gastan las 10.000 neuronas diarias gratuitas) y GitHub Models ya no existe (GitHub lo retiró el 30-07-2026).
# Por eso cada titular pasa además por estas reglas, que no dependen de ninguna IA: (1) lo que no es noticia para el lector se descarta
# en cualquier sección; (2) cada sección exige su vocabulario (un titular de «Deportes» sin nada de deporte no se publica ahí);
# (3) la salud y la longevidad que llegan a Tecnología pasan a Ciencia, y un club o un DT que llega a Chile pasa a Deportes.
# Ante la duda, se descarta: es mejor una sección con 3 titulares sólidos que con 5 flojos (criterio de la curaduría del 26-11-2026).
FUERA_DE_TEMA = re.compile(
    r"\bfalleci[oó]\b|^muere\b|\bmurió\b|mu[ñn]ec[oa]|\bbarbie\b|juguete|furor en (?:las )?redes|\bviral\b|influencer|\bestreno|pel[ií]cula"
    r"|\bavengers\b|\bserie de\b|concierto|villancic|\bfestival|\bfieles\b|santuario|\bmisa\b|procesi[oó]n|el lado b\b|\bperformance\b"
    r"|\bsalsero|\bcantante|\bactor\b|\bactriz\b|\brapero|\brap\b|tops? del a[nñ]o|\b(?:canci[oó]n|[aá]lbum)\b|m[uú]sica docta"
    r"|matrimonio pierde|\bvecinos?\b.*\b(?:port[oó]n|finca|terreno)|\bfinca\b|\bherencia\b|recusaci|\bjuicio contra\b"
    r"|precio de remate|cae de precio|a precio de|\bchollo|\bcalderilla\b|\btesoro\b|hurgaron|bolsas de basura"
    r"|\bse estrena|\btemporada \d|prime video|netflix|\breality|participante de|colisi[oó]n|\bchoque\b|volcamiento|atropell"
    r"|lesiones graves|\b(?:hombre|mujer|joven|ni[nñ]o|ni[nñ]a) muere|decomis|incautac|situaci[oó]n irregular|se victimiz",
    re.I)
VOCAB = {
    "Deportes": re.compile(
        r"partido|\bliga\b|\bcopa\b|campeonato|torneo|\bgol(?:es)?\b|fichaj|entrenador|\bDT\b|t[eé]cnico|selecci[oó]n|champions|libertadores"
        r"|sudamericana|primera (?:divisi[oó]n|b)\b|\btenis|\batp\b|\bwta\b|\bgolf|f[oó]rmula ?1|\bnba\b|\bnfl\b|mundial|ol[ií]mpic|\bclub\b"
        r"|en directo|en vivo|marcador|\bgan[oó]\b|derrota|victoria|empate|clasific|plantel|jugador|f[uú]tbol|b[aá]squet|rugby|ciclismo"
        r"|atletismo|\bvs\.?\b|expulsi[oó]n|\bvar\b|\bárbitro|\barbitr|lesi[oó]n|\bpiloto|\bcarrera\b|medalla|\bde la uc\b|colo[- ]colo|\bu\. de chile"
        r"|\bF1\b|motogp|gran premio|\bGP\b|ferrari|mclaren|red bull|\brally|dakar|ciclis|\bboxeo|\bufc\b|b[eé]isbol|\bmlb\b|hockey|p[aá]del",
        re.I),
    "Tecnología": re.compile(
        r"tecnolog|inteligencia artificial|\bIA\b|\bAI\b|software|\bapps?\b|aplicaci[oó]n|\bchips?\b|semiconductor|smartphone|celular|android"
        r"|iphone|\bios\b|apple|google|microsoft|\bmeta\b|nvidia|openai|chatgpt|ciberseg|hacker|ciberataque|internet|\b5g\b|robot|datos"
        r"|digital|computador|\bpc\b|\bgpu\b|\bnube\b|cloud|algoritmo|quick share|airdrop|wifi|bluetooth|sat[eé]lite|starlink|tesla|amazon"
        r"|cloudflare|procesador|videojuego|consola|realidad (?:virtual|aumentada)|blockchain|cripto",
        re.I),
    "Emprendimiento": re.compile(
        r"emprend|startup|start-up|\bpymes?\b|innovaci[oó]n|\binversi[oó]n|\bfondos?\b|capital de riesgo|venture|aceleradora|incubadora|corfo"
        r"|sercotec|\bronda\b|financiamiento|unicornio|fundador|levant[aó]|\bseed\b|crowdfunding|scale-?up",
        re.I),
    "Economía": re.compile(
        r"econom|mercado|\bbolsa|\bipsa\b|d[oó]lar|\bpeso\b|inflaci|\bipc\b|imacec|banco|\btasas?\b|empleo|desempleo|\bcobre|\blitio|miner"
        r"|export|import|inversi|empresa|financ|fiscal|presupuesto|impuesto|tribut|\bsii\b|\bcmf\b|\bafp|pensi[oó]n|pensiones|precios?\b"
        r"|salario|sueldo|\bpib\b|crecimiento|comercio|retail|industria|energ|codelco|\bsqm\b|\bbci\b|wall street|acciones|\bbonos?\b|deuda"
        r"|cr[eé]dito|hipotec|\buf\b|arancel|superintendencia|regulaci|anglo american|antofagasta minerals|ventas|utilidades|ganancias"
        r"|quiebra|insolvencia|licitaci|concesi|puerto|aduana|salmon|agro|vino|turismo|aerol[ií]nea|latam|sky airline",
        re.I),
}
FUERA_CANCHA = re.compile(r"\bdenuncia|\bhotel|pol[eé]mica|barras? bravas?|\bhinchas?\b|incidentes|condiciones del|\bmoho\b|\bdenunci[oó]", re.I)
EXTRANJERO = re.compile(r"argentin|milei|brasil|lula|per[uú]\b|m[eé]xico|\bee\.? ?uu\b|eeuu|estados unidos|espa[nñ]a|china\b|europa|\bue\b", re.I)
CHILE = re.compile(r"chile|chilen|santiago|\bips\b|\bsii\b|\bcmf\b|codelco|\bipsa\b|banco central de chile|kast|boric|la moneda|\bafp", re.I)
TEC_FUERTE = re.compile(r"inteligencia artificial|\bIA\b|microsoft|google|apple|openai|nvidia|chatgpt|ciberataque|ciberseg|software|\bchips?\b", re.I)
POLITICA = re.compile(r"ultraderecha|extrema (?:derecha|izquierda)|elecci[oó]n|elecciones|\bdimite|\bministr[oa]\b|parlament|\bllega al poder|\bpartido\b|corrupci[oó]n", re.I)
MERCADO = re.compile(r"bolsa|acciones|ibex|wall street|futuros|mercado|inversi|arancel|petr[oó]leo|cobre|productividad|inflaci|banco central|\btasas?\b|empresa|ventas|presupuesto|deuda|\bpib\b", re.I)
# 08-12-2026 · Regla 176 (Germán: «En Deportes mostrar varias disciplinas deportivas»; «Las noticias de política deben ser relevantes»,
# sobre «alcalde de Coronel… TC» y «Gremios… atención primaria del Limarí»).
DISCIPLINAS = (
    ("motor", r"f[oó]rmula ?1|\bF1\b|gran premio|\bGP\b|motogp|\brally|dakar|nascar|indycar|\bpilotos?\b|mclaren|ferrari|red bull|verstappen|colapinto|hadjar"),
    ("tenis", r"\btenis|\batp\b|\bwta\b|roland garros|wimbledon|us open|open de australia|copa davis|jarry|tabilo|gar[ií]n|alcaraz|sinner|djokovic"),
    ("básquetbol", r"\bnba\b|b[aá]squet|baloncesto|euroliga|\bacb\b"),
    ("golf", r"\bgolf|\bpga\b|ryder|niemann"),
    ("rugby", r"\brugby|los c[oó]ndores|seis naciones"),
    ("ciclismo", r"ciclis|tour de francia|\bgiro\b|vuelta a espa|pogacar|vingegaard|evenepoel"),
    ("otros", r"atletismo|marat[oó]n|ol[ií]mpic|panamerican|nataci|\bboxeo|\bufc\b|v[oó]ley|hockey|b[eé]isbol|\bmlb\b|\bnfl\b|\besqu[ií]|\bsurf|regata|\bvela\b|esgrima|balonmano|handball|p[aá]del|ecuestre|h[ií]pic"),
)
NO_EQUIPO = set("Champions League Liga Copa Premier Serie LaLiga Primera Mundial Final Real Club Fútbol Partido Hoy Directo Vivo Resumen Goles".split())


def disciplina(t, medio=""):
    t = f"{t} {medio}"   # el medio también cuenta: «AS · Tenis» es tenis aunque el título no lo diga
    for nombre, rx in DISCIPLINAS:
        if re.search(rx, t, re.I):
            return nombre
    return "fútbol"


def _equipos(t):
    return {w for w in re.findall(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}\b", t) if w not in NO_EQUIPO}


def variar_deportes(lista):
    """Quita el mismo partido contado dos veces y arma los 5 visibles con varias disciplinas: primero una de cada una, después
    hasta 2 por disciplina, y solo si no alcanza, lo que quede (por hora, la más reciente primero)."""
    unicas = []
    for n in lista:
        if any(len(_equipos(n["titulo"]) & _equipos(m["titulo"])) >= 2 for m in unicas):
            continue
        unicas.append(n)
    vis, cuenta = [], {}
    for tope in (1, 2, 99):
        for n in unicas:
            if len(vis) >= POR_SECCION:
                break
            d = disciplina(n["titulo"], n.get("medio") or "")
            if n not in vis and cuenta.get(d, 0) < tope:
                vis.append(n)
                cuenta[d] = cuenta.get(d, 0) + 1
    vis.sort(key=lambda n: unicas.index(n))
    return vis + [n for n in unicas if n not in vis]


# Chile: política nacional relevante. Fuera lo municipal y provincial, los recursos individuales en tribunales y la causa de DDHH de
# la dictadura (regla 169). Primero los medios nacionales; los regionales solo completan.
CHILE_LOCAL = re.compile(
    r"\balcalde|\balcaldesa|concejal|\bconcejo municipal|municipalidad|\bmunicipal\b|\bmunicipio|\bcomuna\b|junta de vecinos|\bgremios?\b"
    r"|atenci[oó]n primaria|\bcesfam\b|requerimiento de|\brecurso de protecci|\bddhh\b|derechos humanos|dictadura|pinochet|allende"
    r"|exmilitares|lesa humanidad|punta peuco|colonia dignidad", re.I)
MEDIO_NACIONAL = re.compile(r"la tercera|ex-ante|adn|the clinic|interferencia|publimetro|emol|el mercurio|biobio|bío-bío|cooperativa"
                            r"|el mostrador|diario financiero|\bdf\b|cnn chile|t13|24 ?horas|meganoticias|chvnoticias|la naci[oó]n|el l[ií]bero", re.I)


def ordenar_chile(lista):
    buenas = [n for n in lista if not CHILE_LOCAL.search(n["titulo"])]
    return [n for n in buenas if MEDIO_NACIONAL.search(n.get("medio") or "")] + [n for n in buenas if not MEDIO_NACIONAL.search(n.get("medio") or "")]


SALUD = re.compile(r"\bsalud\b|longev|centenari|\b100 a[nñ]os\b|enfermedad|m[eé]dic|c[aá]ncer|vacuna|alzheimer|dieta|nutrici", re.I)


def afinar(lista, estado=None):
    """Aplica las reglas fijas a la salida de titulares(): descarta, mueve y vuelve a armar cada sección (5 visibles + extras)."""
    por, movidas, fuera = {}, 0, 0
    for s in lista:
        for n in (s.get("notas") or []) + (s.get("extra") or []):
            t, sec = n["titulo"], s["seccion"]
            if FUERA_DE_TEMA.search(t) or descartable(t):
                fuera += 1
                continue
            nueva = sec
            if (sec == "Tecnología" and SALUD.search(t)) or (sec in ("Chile", "Mundo") and SALUD.search(t) and not POLITICA.search(t)):
                nueva = "Ciencia"
            elif sec == "Economía" and EXTRANJERO.search(t) and not CHILE.search(t):
                nueva = "Economía mundial"
            elif sec in ("Mundo", "Chile") and TEC_FUERTE.search(t) and not POLITICA.search(t):
                nueva = "Tecnología"
            elif sec == "Economía mundial" and POLITICA.search(t) and not MERCADO.search(t):
                nueva = "Mundo"
            elif sec in ("Chile", "Mundo", "Economía") and (VOCAB["Deportes"].search(t) or re.search(r"conmebol|\bfifa\b|\banfp\b", t, re.I)) and re.search(r"\bclub\b|\bDT\b|fichaj|entrenador|f[uú]tbol|plantel|selecci[oó]n|conmebol|\bfifa\b|\banfp\b", t, re.I):
                nueva = "Deportes"
            if (nueva in VOCAB and not VOCAB[nueva].search(t)) or (nueva == "Deportes" and FUERA_CANCHA.search(t)):
                fuera += 1
                continue
            movidas += nueva != sec
            por.setdefault(nueva, []).append(n)
    if por.get("Deportes"):
        por["Deportes"] = variar_deportes(por["Deportes"])
    if "Chile" in por:
        por["Chile"] = ordenar_chile(por["Chile"])
    orden = [n for _, n in SECCIONES]
    out = [{"seccion": s, "notas": por[s][:POR_SECCION], "extra": por[s][POR_SECCION:POR_SECCION + POR_SECCION_EXTRA]} for s in orden if por.get(s)]
    if estado is not None:
        estado["revision_secciones"] = {"ok": True, "descartadas": fuera, "movidas": movidas}
    return out


def titulares(estado, horas=HORAS_TITULARES):
    t = B.titulares(estado, feeds=B.todas_las_fuentes(radar=False)) or {}   # 14-11-2026: sin las 54 búsquedas del radar (solo «Datos oficiales»)
    sec = t.get("secciones") or {}
    limite = (B.ahora() - dt.timedelta(hours=horas)).strftime("%Y-%m-%d %H:%M")
    out, vistos, urls = [], set(), set()   # 26-11-2026: «vistos» y «urls» cruzan las secciones (una nota, un solo lugar)
    for clave, nombre in SECCIONES:
        notas = [n for n in (sec.get(clave) or {}).get("notas") or [] if isinstance(n, dict) and _en_espanol(n)
                 and str(n.get("fecha") or "") >= limite and re.match(r"^https?://", str(n.get("url") or "")) and n.get("titulo")
                 and not descartable(arreglar(n.get("titulo")))]
        notas.sort(key=lambda n: n.get("fecha") or "", reverse=True)
        elegidas, medios = [], {}
        for n in notas:
            k = re.sub(r"[\W_]+", "", arreglar(n["titulo"]).lower())[:40]   # 26-11-2026: 40 letras (antes 70): la misma nota de dos medios
            u = str(n["url"]).split("#")[0].rstrip("/")
            medio = re.sub(r"\s*\(.*?\)\s*$", "", str(n.get("fuente") or "")).strip()
            if k in vistos or u in urls or medios.get(medio, 0) >= 2:   # sin repetir y sin que un medio llene la sección
                continue
            vistos.add(k)
            urls.add(u)
            medios[medio] = medios.get(medio, 0) + 1
            elegidas.append({"titulo": arreglar(n["titulo"])[:220], "medio": arreglar(medio), "url": n["url"], "hora": str(n.get("fecha") or "")[11:16]})
            if len(elegidas) >= CANDIDATOS:   # 08-12-2026: 30 candidatos (antes 12); afinar() deja 5 visibles + 7 extras
                break
        if elegidas:
            out.append({"seccion": nombre, "notas": elegidas[:POR_SECCION], "extra": elegidas[POR_SECCION:]})
    return out


def aire(estado):
    r = B.aire_waqi(estado) or {}
    out = []
    for x in (r.get("ciudades") if isinstance(r, dict) else None) or []:
        if isinstance(x, dict) and isinstance(x.get("aqi_us"), (int, float)):
            out.append({"ciudad": x.get("nombre"), "aqi": x["aqi_us"], "estado": x.get("categoria"), "estacion": x.get("estacion"),
                        "hora": x.get("hora"), "url": x.get("url")})
    return {"ciudades": out, "fuente": r.get("fuente")} if out else None


# 25-11-2026 (Germán, 00:40: «el Auditor que revisa cada 3 horas debe también actualizar los vuelos aéreos (Salidas y Llegadas)
# colocando el status actualizado de cada vuelo y el horario confirmado»). La edición sale a las 07:00 con el estado de esa hora; el
# pulso relee cada 2 horas el tablero público de Flight-Status de los 5 aeropuertos (su robots.txt lo permite; las mismas 10 páginas
# que bajar.py ya lee de madrugada) y deja datos/vuelos-vivo.json: por vuelo y hora programada, la hora confirmada y el estado. El
# sitio lo aplica sobre la tabla de la edición del día (sitio/modulos/vuelos_vivo.js) y el vigía revisa que esté al día.
VUELOS_AEROP = ("scl", "anf", "ccp", "pmc", "puq")
RX_VUELO = re.compile(r"^[A-Z0-9]{2}\d{1,4}[A-Z]?$")
RX_HORA = re.compile(r"^\d{2}:\d{2}$")


def vuelo_viejo(st, act):
    """Regla 668: la columna «Updated» de Flight-Status dice hace cuánto cambió el estado. Un estado de hace un día o más es de otro
    día, y un estado activo (en puerta, en vuelo, aterrizado…) que no cambia hace 12 horas o más es el vuelo de ayer a la misma hora."""
    a = (act or "").replace("\xa0", " ").lower()
    if not a:
        return False
    if re.search(r"\b(day|days|week|weeks|month|months|year|years)\b", a):
        return True
    h = re.match(r"(\d+)\s*hours?", a)
    return bool(h and int(h.group(1)) >= 12 and not re.search(r"scheduled|expected|on time|estimated", (st or "").lower()))


def vuelos_de_texto(t, hoy_iso):
    """Texto de una página de Flight-Status (salidas o llegadas) → {«VUELO|HH:MM»: {"c": hora confirmada, "e": estado}} solo de hoy.
    Regla 668 (28-12-2026): desde el 20-12 la página trae «No. | Programado | Destino | Terminal | Estado | Actualizado», sin la columna
    de hora confirmada. El lector antiguo tomaba «Actualizado» («2 minutes») como estado y la página no podía aplicar nada. Ahora se
    reconoce cada forma por la columna del lugar («( IAH ) Houston, TX») y se guarda el estado verdadero."""
    toks = [x.strip() for x in (t or "").split("|")]
    out = {}
    for i, x in enumerate(toks):
        x = x.split("\n")[-1].strip()
        if not RX_VUELO.match(x) or i + 5 >= len(toks):
            continue
        c = [z.split("\n")[0].strip() for z in toks[i + 1:i + 6]]
        prog = c[0]
        if not RX_HORA.match(prog):
            continue
        if re.match(r"\(\s*[A-Z]{3}\s*\)", c[1]):   # forma nueva: programado, lugar, terminal, estado, actualizado
            est, _lugar, st, act = "", c[1], c[3], c[4]
        else:                                          # forma antigua: programado, confirmado, lugar, terminal, estado
            est, _lugar, st, act = c[1], c[2], c[4], ""
        if not st or st.lower() == "unknown" or re.match(r"^\d+\s", st.replace("\xa0", " ")):
            continue
        m = re.match(r"(.*?)\s+on\s+(\d{4}-\d{2}-\d{2})$", st)
        if m:
            if m.group(2) != hoy_iso:   # «Scheduled on <mañana>» o «Arrived on <ayer>»: no es el vuelo de hoy
                continue
            st = m.group(1)
        if vuelo_viejo(st, act):
            continue
        lu = re.match(r"\(\s*([A-Z]{3})\s*\)\s*(.*)$", _lugar)   # «( IAH ) Houston, TX»: el otro aeropuerto del vuelo
        out[f"{x}|{prog}"] = {"c": est if RX_HORA.match(est) else "", "e": st[:40], **({"i": lu.group(1), "l": lu.group(2)[:40]} if lu else {})}
    return out


def vuelo_estado(st, tabla):
    """Regla 668: Flight-Status dice «In Gate» en las dos tablas. En llegadas significa que el avión ya llegó a su puerta (Arribado);
    en salidas, que está en la puerta (En puerta). «Out Gate» en salidas es que ya dejó la puerta (En ruta)."""
    s = (st or "").strip().lower()
    if tabla == "llegadas" and s in ("in gate", "at gate"):
        return "Arrived"
    if tabla == "salidas" and s == "out gate":
        return "Departed"
    return st


def vuelos_reconocibles(filas):
    """Regla 668: proporción de filas cuyo estado es una palabra de estado (no un tiempo como «2 minutes»)."""
    if not filas:
        return 0.0
    ok = sum(1 for v in filas.values() if re.search(r"[a-z]", (v.get("e") or "").lower()) and not re.match(r"^\d", (v.get("e") or "").strip()))
    return ok / len(filas)


# Regla 551 (23-12-2026, Germán: «para los Vuelos Nacionales e Internacionales (las Salidas y Llegadas) si no logras conectarte puedes
# extraer la información de los sitios utilizando "EXA" y "Parallel Search"... Guárdalo como una regla, para que nunca nos falte información
# por actualizar»). Si la página de Flight-Status no se puede leer directo (o viene sin filas), se lee la MISMA página por Exa (/contents,
# en vivo) y, si tampoco, por Parallel (/v1/extract, modo fast). Solo páginas que robots.txt permite, con tope mensual dentro del cupo
# gratis (herramientas/buscadores.py: «exa_vuelos» y «parallel»). Las claves son secretos de GitHub (EXA_API_KEY, PARALLEL_API_KEY):
# sin clave ese camino simplemente no se usa.
RX_MD_FILA = re.compile(r"^\|\s*\[?([A-Z0-9]{2}\d{1,4}[A-Z]?)\]?(?:\([^)]*\))?\s*\|\s*(\d{2}:\d{2})\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|")


def vuelos_de_markdown(t):
    """Tabla en markdown de Flight-Status (como la entregan Exa y Parallel): «| LA9 | 15:47 | (CCP) Concepcion, Chile | 1 - Gate B6 |
    Scheduled | 0 minutes |». No trae hora confirmada ni fecha: se descartan los estados «Unknown» y los que no se actualizan hace un día o más."""
    out = {}
    for linea in (t or "").splitlines():
        m = RX_MD_FILA.match(linea.strip())
        if not m:
            continue
        vuelo, prog, lugar, _term, st, act = (x.strip() for x in m.groups())
        if not st or st.lower() == "unknown" or vuelo_viejo(st, act):
            continue
        lu = re.match(r"\(\s*([A-Z]{3})\s*\)\s*(.*)$", lugar)
        out[f"{vuelo}|{prog}"] = {"c": "", "e": st[:40], **({"i": lu.group(1), "l": lu.group(2)[:40]} if lu else {})}
    return out


def _json_post(url, cuerpo, cabeceras, timeout=60):
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode("utf-8"), method="POST", headers={"Content-Type": "application/json", **cabeceras})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def vuelos_respaldo(url, post=_json_post):
    """Texto de la página por Exa y, si no, por Parallel. Devuelve (texto, "exa"|"parallel") o ("", "")."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
    import buscadores as BU
    clave = os.environ.get("EXA_API_KEY", "").strip()
    if clave and BU.puede("exa_vuelos", 1):
        try:
            j = post("https://api.exa.ai/contents", {"urls": [url], "text": {"maxCharacters": 200000}, "maxAgeHours": 0, "livecrawlTimeout": 15000},
                     {"x-api-key": clave})
            BU.anotar("exa_vuelos", 1)
            tx = "\n".join((r.get("text") or "") for r in (j.get("results") or []))
            if vuelos_de_markdown(tx):
                return tx, "exa"
        except Exception as ex:   # noqa: BLE001
            print("  Exa vuelos:", type(ex).__name__)
    clave = os.environ.get("PARALLEL_API_KEY", "").strip()
    if clave and BU.puede("parallel", 1):
        try:
            j = post("https://api.parallel.ai/v1/extract", {"urls": [url], "advanced_settings": {"full_content": {"max_chars_per_result": 200000},
                     "fetch_policy": {"max_age_seconds": 900}}}, {"x-api-key": clave})
            BU.anotar("parallel", 1)
            tx = "\n".join((r.get("full_content") or "") for r in (j.get("results") or []))
            if vuelos_de_markdown(tx):
                return tx, "parallel"
        except Exception as ex:   # noqa: BLE001
            print("  Parallel vuelos:", type(ex).__name__)
    return "", ""


VUELOS_REINTENTO_SEG = 120   # regla 531
VUELOS_MAX_HORAS = 3         # regla 548: el mismo plazo con que el Vigía exige vuelos frescos


def vuelos_edad_horas(ruta):
    """Horas desde la última lectura buena guardada en vuelos-vivo.json (campo «generado»), o None si no se puede saber."""
    try:
        g = dt.datetime.fromisoformat(json.load(open(ruta, encoding="utf-8"))["generado"])
        ahora = B.ahora()
        if g.tzinfo is None and ahora.tzinfo is not None:
            g = g.replace(tzinfo=ahora.tzinfo)
        return max(0.0, (ahora - g).total_seconds() / 3600)
    except Exception:   # noqa: BLE001
        return None


def vuelos_vivo(estado):
    hoy = B.ahora().date().isoformat()
    aer, n, fallas, respaldo = {}, 0, [], []
    for c in VUELOS_AEROP:
        for tipo, k in (("departures", "salidas"), ("arrivals", "llegadas")):
            url = f"https://flight-status.com/airport/{c}-{tipo}/"
            if not B.robots_permite(url, estado):
                fallas.append(f"{c}-{tipo}: robots.txt")
                continue
            forzar = os.environ.get("VUELOS_FORZAR_RESPALDO") == "1"   # regla 551: prueba manual del respaldo (Ejecutar flujo → probar_respaldo)
            h = None if forzar else B.pedir(url, estado, f"vuelos_vivo_{c}_{tipo}", como="text", espera=(0, 10), limite=40)
            filas = vuelos_de_texto(B.html_a_texto(h, limite=3_000_000), hoy) if h else {}
            if filas and vuelos_reconocibles(filas) < 0.8:   # regla 668: si la página cambió de forma, no se guarda basura
                fallas.append(f"{c}-{tipo}: forma desconocida")
                filas = {}
            if not filas:   # regla 551: la misma página por Exa o Parallel
                tx, via = vuelos_respaldo(url)
                if tx:
                    filas = vuelos_de_markdown(tx)
                    respaldo.append(f"{c}-{tipo}:{via}")
            if filas:
                filas = {kk: {**vv, "e": vuelo_estado(vv.get("e"), k)} for kk, vv in filas.items()}
                aer.setdefault(c, {})[k] = filas
                n += len(filas)
            else:
                fallas.append(f"{c}-{tipo}: sin filas")
            time.sleep(2)   # una página cada 2 segundos: trato amable al sitio
    estado["vuelos_vivo"] = {"ok": n > 0, "hora": B.ahora().isoformat(timespec="seconds"), "n": n, "error": "; ".join(fallas[:10]),
                             "respaldo": respaldo}
    if not n:
        return None
    return {"generado": B.ahora().isoformat(timespec="minutes"), "fecha": hoy, "fuente": "Flight-Status (flight-status.com)",
            "aeropuertos": aer, **({"respaldo": respaldo} if respaldo else {})}


def armar(estado, carpeta=None):
    """`carpeta`: la de datos/ (respaldos de los indicadores). Sin ella, el pulso solo usa lo que responde ahora."""
    p = {"generado": B.ahora().isoformat(timespec="minutes"), "proxima": None}
    for nombre, fn in (("indicadores", lambda e: indicadores(e, carpeta)), ("ipsa", ipsa), ("bolsas", bolsas), ("sismos", sismos), ("titulares", titulares),
                       ("aire", aire)):
        try:
            p[nombre] = fn(estado)
        except Exception as ex:   # noqa: BLE001 — un bloque roto no detiene a los demás
            estado[nombre] = {"ok": False, "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
            p[nombre] = None
    if p.get("titulares"):
        crudo = p["titulares"]
        try:
            p["titulares"] = afinar(crudo, estado)
        except Exception as ex:   # noqa: BLE001 — si algo falla, queda la primera capa
            estado["revision_secciones"] = {"ok": False, "error": type(ex).__name__}
        try:   # 10-12-2026 · Regla 179: Exa completa las secciones cortas; lo nuevo pasa otra vez por todas las reglas de afinar()
            import exa_radar as X
            if X.completar(crudo, p["titulares"], estado, carpeta, B.ahora(), [n for _, n in SECCIONES], POR_SECCION, es_espanol, disciplina):
                p["titulares"] = afinar(crudo, estado)
        except Exception as ex:   # noqa: BLE001 — Exa nunca bota el pulso
            estado["exa"] = {"ok": False, "error": type(ex).__name__}
        p["revision_secciones"] = estado.get("revision_secciones")
        p["exa"] = estado.get("exa")
    try:
        hoy = B.ahora().date()
        p["mercados"] = [m for m in (B.mercados(estado, hoy) or []) if isinstance(m, dict)]
        p["bitcoin"] = B.bitcoin(estado, hoy)
    except Exception as ex:   # noqa: BLE001
        estado["mercados"] = {"ok": False, "error": type(ex).__name__}
    h = B.ahora()
    siguiente = h.replace(minute=17, second=0, microsecond=0) + dt.timedelta(hours=2 - h.hour % 2)
    p["proxima"] = siguiente.strftime("%H:%M") if 7 <= siguiente.hour <= 23 else "07:17"
    if not p.get("bolsas") and isinstance(estado.get("bolsas"), dict):
        p["bolsas_estado"] = estado["bolsas"]   # 23-11-2026: diagnóstico visible si LarrainVial cambia de forma
    p["fuentes_ok"] = sum(1 for v in estado.values() if isinstance(v, dict) and v.get("ok"))
    p["indicadores_origen"] = (estado.get("indicadores_cascada") or {}).get("origen") or {}   # 17-11-2026: de dónde salió cada cifra
    return p


def vuelos_completar(vv, salida, estado):
    """Regla 714: memoria del día (estados finales de las lecturas anteriores) y segunda fuente ADS-B (adsb.lol) para los vuelos que
    Flight-Status no trae. Nunca bota la lectura: si algo falla, queda la de Flight-Status tal cual."""
    if not vv:
        return vv
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
        import vuelos_adsb as VA
        try:
            previo = json.load(open(os.path.join(salida, "vuelos-vivo.json"), encoding="utf-8"))
        except (OSError, ValueError):
            previo = None
        aviones = {} if os.environ.get("VUELOS_ADSB", "0") != "1" else VA.leer_adsb(
            lambda u: B.pedir(u, estado, "adsb_" + u.split("/point/")[-1][:12], espera=(0,), limite=30))
        av_ok = av_conf = av_nuevos = av_corr = 0
        if os.environ.get("VUELOS_AVIONIO", "0") == "1":   # regla 715: tercera fuente y confirmación cruzada
            import vuelos_avionio as AVI
            def _pedir_avionio(u):
                return B.pedir(u, estado, "avionio_" + u.rsplit("/", 2)[-2] + "_" + u.rsplit("/", 1)[-1][:3], como="text", espera=(0,), limite=30) \
                    if B.robots_permite(u, estado) else None
            otra = AVI.leer(_pedir_avionio, B.ahora().date(), pausa=lambda: time.sleep(2))
            av_ok = sum(len(t) for a in otra.values() for t in a.values())
            av_conf, av_nuevos, av_corr = AVI.confirmar(vv, otra, "Avionio")
            # Regla 717: el mismo vuelo LATAM con código LA (cancelado) y LU (operó), y la hora confirmada vuelo a vuelo
            n_lu = sum(AVI.unir_codigos(t) for a_ in vv.get("aeropuertos", {}).values() for t in a_.values() if isinstance(t, dict))
            n_h = AVI.completar_horas(vv, lambda u: B.pedir(u, estado, "avionio_vuelo_" + u.rsplit("/", 1)[-1][:12], como="text", espera=(0,), limite=30)
                                      if B.robots_permite(u, estado) else None, B.ahora(), tope=int(os.environ.get("VUELOS_TOPE_HORAS", "30")),
                                      pausa=lambda: time.sleep(1.5), atras=int(os.environ.get("VUELOS_ATRAS_MIN", "180")))
            print(f"VUELOS · {n_lu} vuelos LA «cancelados» que volaron como LU · {n_h} horas confirmadas nuevas leídas vuelo a vuelo")
            print(f"VUELOS · Avionio: {av_ok} vuelos leídos; {av_conf} confirman a Flight-Status, {av_nuevos} nuevos, {av_corr} corregidos al estado más avanzado")
        n_mem, n_adsb = VA.completar(vv, previo, aviones, VA.hora_local(B.ahora()))
        try:   # regla 717: segunda pasada LA/LU, por si la memoria del día trajo una cancelación LA de una lectura anterior
            import vuelos_avionio as AVI2
            for a_ in vv.get("aeropuertos", {}).values():
                for t in a_.values():
                    if isinstance(t, dict):
                        AVI2.unir_codigos(t)
        except Exception:   # noqa: BLE001
            pass
        vista = sum(len(x) for x in aviones.values())
        estado["vuelos_adsb"] = {"ok": bool(aviones), "aeropuertos": len(aviones), "aviones": vista, "memoria": n_mem, "adsb": n_adsb,
                                 "avionio": av_ok, "confirmados": av_conf}
        print(f"VUELOS · memoria del día: {n_mem} estados finales · ADS-B: {vista} aviones de aerolínea vistos en {len(aviones)} aeropuertos, "
              f"{n_adsb} estados agregados")
    except Exception as ex:   # noqa: BLE001
        print("VUELOS · memoria/ADS-B: falla", type(ex).__name__, ex)
    return vv


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="datos")
    ap.add_argument("--solo-vuelos", action="store_true", help="regla 511: solo el estado en vivo de los vuelos (flujo vuelos-vivo.yml, cada hora)")
    a = ap.parse_args(argv)
    estado = {}
    if a.solo_vuelos:
        os.makedirs(a.salida, exist_ok=True)
        vv = vuelos_vivo(estado)
        if not vv:   # regla 531: Flight-Status a veces responde vacío un rato; un solo reintento amable antes de fallar
            print(f"VUELOS EN VIVO: 0 vuelos; reintento en {VUELOS_REINTENTO_SEG} s")
            time.sleep(VUELOS_REINTENTO_SEG)
            vv = vuelos_vivo(estado)
        vv = vuelos_completar(vv, a.salida, estado)   # regla 714
        if vv:
            json.dump(vv, open(os.path.join(a.salida, "vuelos-vivo.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"VUELOS EN VIVO: {(estado.get('vuelos_vivo') or {}).get('n', 0)} vuelos · {(estado.get('vuelos_vivo') or {}).get('error', '')}")
        if vv:
            return 0
        # regla 548 (23-12-2026, Germán: «Revisar urgente», correos de GitHub «Run failed: Vuelos en vivo» del 22 y 23-12 a las 17:53):
        # Flight-Status responde vacío unos minutos alrededor de las 17:50 de Chile (dos días seguidos, todos los aeropuertos a la vez).
        # Si la última lectura buena tiene menos de 3 horas (el mismo plazo del Vigía), se deja esa y el flujo NO falla; la próxima hora
        # vuelve a leer. Solo es falla de verdad si los vuelos del sitio ya tienen 3 horas o más.
        edad = vuelos_edad_horas(os.path.join(a.salida, "vuelos-vivo.json"))
        if edad is not None and edad < VUELOS_MAX_HORAS:
            print(f"VUELOS EN VIVO: la fuente vino vacía; queda la lectura anterior (hace {edad:.1f} h, menos de {VUELOS_MAX_HORAS} h). Sin falla.")
            return 0
        return 1
    p = armar(estado, a.salida)
    os.makedirs(a.salida, exist_ok=True)
    json.dump(p, open(os.path.join(a.salida, "pulso.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:   # 01-12-2026: tendencia mensual de cada mercado para la ventana del gráfico «Mercados, variación diaria» (mercados_mes.py)
        import mercados_mes as MM
        mm = MM.armar(B, estado, a.salida, B.ahora().date())
        print(f"MERCADOS POR MES: {len(mm['mercados'])} mercados · {estado.get('mercados_mes')}")
    except Exception as ex:   # noqa: BLE001 — nunca bota el pulso
        print("MERCADOS POR MES: falla", type(ex).__name__, ex)
    try:   # 25-11-2026: vuelos con su estado y hora confirmada (archivo aparte; si falla, queda el anterior)
        vv = vuelos_completar(vuelos_vivo(estado), a.salida, estado)   # regla 714
        if vv:
            json.dump(vv, open(os.path.join(a.salida, "vuelos-vivo.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"VUELOS EN VIVO: {(estado.get('vuelos_vivo') or {}).get('n', 0)} vuelos · {(estado.get('vuelos_vivo') or {}).get('error', '')}")
    except Exception as ex:   # noqa: BLE001 — los vuelos nunca botan el pulso
        print("VUELOS EN VIVO: falla", type(ex).__name__, ex)
    n_tit = sum(len(s["notas"]) for s in p.get("titulares") or [])
    cas = estado.get("indicadores_cascada") or {}
    print(f"PULSO {p['generado']}: {len(p.get('indicadores') or [])} de {len(INDICADORES)} indicadores "
          f"({', '.join(f'{k}: {v}' for k, v in (cas.get('origen') or {}).items())}{'; ' + cas['error'] if cas.get('error') else ''}), IPSA {'sí' if p.get('ipsa') else 'no'}, "
          f"{len(p.get('mercados') or [])} mercados, {(p.get('sismos') or {}).get('n', 0)} sismos, {n_tit} titulares, "
          f"{len((p.get('aire') or {}).get('ciudades') or [])} ciudades con aire")
    return 0


if __name__ == "__main__":
    sys.exit(main())
