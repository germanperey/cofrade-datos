#!/usr/bin/env python3
"""Cofrade News · datos oficiales del día.

Pide los datos por las puertas OFICIALES para programas (API y servicios de datos abiertos), una vez al día,
con un nombre que se identifica y con pausas entre intentos. No imita a una persona ni salta ningún bloqueo:
si una fuente responde con error, se anota en datos/estado.json y la Skill usa su fuente de respaldo.

Archivos que deja en datos/:
  uv.csv              índice UV de 8 días por ciudad (Open-Meteo, uso no comercial, CC BY 4.0)   ciudad,fecha,uv
  clima-openmeteo.json  01-11-2026: pronóstico por hora de 8 días de las 9 ciudades (Open-Meteo): tercera fuente del clima
  imacec.csv          IMACEC del año (mindicador.cl, datos del Banco Central)                    mes,var
  indicadores.json    respuesta completa de https://mindicador.cl/api
  camara-mes.json     votaciones de la Sala de la Cámara del mes (datos abiertos de la Cámara)
  camara-nominal.json voto de cada diputado en TODAS las votaciones de los últimos 62 días (acumulado)
  camara-materias.json qué se votó en cada votación de un proyecto (artículo o indicación, en general o en particular; 17-11-2026)
  descubrimiento.json operaciones que publica cada servicio oficial de la Cámara
  camara-asistencia.json  asistencia de cada diputado a las sesiones de Sala de los últimos 62 días (resumen)
  vuelos-ayer.json    salidas y llegadas de AYER en los 5 aeropuertos (OpenSky Network, gratis)
  liga-primera.json   tabla completa del Campeonato Nacional (API de Wikipedia, inglés o español) y los últimos
                      partidos jugados (TheSportsDB, API gratuita)
  titulares.json      31-10-2026: titulares de las últimas horas de cada sección, leídos de los RSS PÚBLICOS de los medios
  conflictos-radar.json 17-11-2026: países con titulares de guerra que no son de los 4 conflictos de la edición (posible conflicto nuevo)
                      (BBC, El País, DW, France 24, La Tercera, Xataka, NASA, ESA, ESO, ScienceDaily…) y de Google News,
                      solo donde el robots.txt del sitio lo permite
  mercados.json       31-10-2026: último CIERRE del IPSA, S&P 500, Nasdaq, Dow Jones, Brent, cobre Comex y bitcoin (con su fecha)
  estado.json         qué respondió, a qué hora y con qué error
"""
import argparse
import datetime as dt
import io
import json
import html
import glob
import os
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import parse_qs, quote, urlsplit

import requests

TZ = dt.timezone(dt.timedelta(hours=-3))
UA = "CofradeNews/1.0 (boletin gratuito sin fines de lucro de la Cofradia de oficiales navales de Chile; github.com/cofrade-datos)"
PAUSAS = (0, 60, 180)   # tres intentos: de inmediato, al minuto y a los 3 minutos

CIUDADES = [   # las mismas coordenadas del Paso 2 de la Skill
    ("arica", -18.48, -70.31), ("iquique", -20.21, -70.15),   # 02-12-2026 (Germán: «agrega la ciudad de Iquique»)
    ("calama", -22.46, -68.93),   # 10-12-2026 (Germán: «Agrega 4 ciudades adicionales… altamente pobladas y visitadas»): Calama, Rancagua, Chillán y Valdivia
    ("antofagasta", -23.65, -70.40), ("la-serena", -29.90, -71.25),
    ("valparaiso-y-vina-del-mar", -33.05, -71.61), ("santiago", -33.45, -70.67), ("rancagua", -34.17, -70.74),
    ("chillan", -36.61, -72.10), ("concepcion", -36.83, -73.05),
    ("temuco", -38.74, -72.59), ("valdivia", -39.81, -73.25), ("puerto-montt", -41.47, -72.94), ("punta-arenas", -53.16, -70.92),
]
CAMARA = "https://opendata.camara.cl/camaradiputados/WServices/WSLegislativo.asmx"
CAMARA_FICHA = "https://camara.cl/legislacion/sala_sesiones/votacion_detalle.aspx?prmIdVotacion={}"


def ahora():
    return dt.datetime.now(TZ)


_SECRETO = re.compile(r"(?i)\b(api_key|apikey|key|pass|password|user|token|client_secret)=([^&\s'\"]+)")


def ocultar(t):
    """01-11-2026: las claves de las cuentas gratuitas (FRED, Banco Central) viajan en la dirección: nunca quedan escritas."""
    return _SECRETO.sub(lambda m: m.group(1) + "=***", str(t or ""))


def pedir(url, estado, clave, como="json", espera=PAUSAS, sesion=None, cabeceras=None, limite=60):
    """GET con hasta 3 intentos y pausas. Anota el resultado en estado[clave]. → contenido o None."""
    s = sesion or requests.Session()
    error = ""
    for i, p in enumerate(espera):
        if p:
            time.sleep(p)
        try:
            r = s.get(url, headers=dict({"User-Agent": UA, "Accept": "application/json, text/xml, text/html"}, **(cabeceras or {})), timeout=limite)
            if r.status_code == 200 and r.content:
                estado[clave] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": ocultar(url), "intentos": i + 1}
                return r.json() if como == "json" else r.text
            error = f"HTTP {r.status_code}"
            if r.status_code in (401, 403, 404, 451):
                break   # rechazo explícito: insistir no cambia nada
        except (requests.RequestException, ValueError) as ex:
            error = ocultar(f"{type(ex).__name__}: {str(ex)[:160]}")[:160]
    estado[clave] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": ocultar(url), "error": error, "intentos": i + 1}
    return None


# ---------- UV (Open-Meteo) ----------
def uv(estado):
    lat = ",".join(str(c[1]) for c in CIUDADES)
    lon = ",".join(str(c[2]) for c in CIUDADES)
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&daily=uv_index_clear_sky_max&timezone=America%2FSantiago&forecast_days=8")
    j = pedir(url, estado, "uv")
    if j is None:
        return ""
    return uv_csv(j)


def uv_csv(j):
    lista = j if isinstance(j, list) else [j]
    filas = []
    for (nombre, _, _), x in zip(CIUDADES, lista):
        d = (x or {}).get("daily") or {}
        for f, v in zip(d.get("time") or [], d.get("uv_index_clear_sky_max") or []):
            if v is not None:
                filas.append(f"{nombre},{f},{round(float(v), 1)}")
    return "\n".join(filas) + ("\n" if filas else "")


# ---------- Pronóstico de 8 días por hora (Open-Meteo) ----------
# 01-11-2026 (Germán: «Arica solo muestra 2 días»): tercera fuente del pronóstico, leída aquí en GitHub y no por el modelo, para que
# ninguna ciudad salga con menos de 7 días. Mismas columnas que la lectura de MET Norway: time (UTC), temp, hr, viento (m/s), dir, simbolo.
WMO_SIMBOLO = {0: "clearsky", 1: "fair", 2: "partlycloudy", 3: "cloudy", 45: "fog", 48: "fog", 51: "lightrain", 53: "lightrain",
               55: "rain", 56: "sleet", 57: "sleet", 61: "lightrain", 63: "rain", 65: "heavyrain", 66: "sleet", 67: "sleet",
               71: "snow", 73: "snow", 75: "snow", 77: "snow", 80: "rainshowers", 81: "rainshowers", 82: "heavyrainshowers",
               85: "snow", 86: "snow", 95: "thunder", 96: "thunder", 99: "thunder"}


def clima(estado, hoy):
    lat = ",".join(str(c[1]) for c in CIUDADES)
    lon = ",".join(str(c[2]) for c in CIUDADES)
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,weather_code"
           "&wind_speed_unit=ms&timezone=GMT&forecast_days=8")
    j = pedir(url, estado, "clima")
    return clima_json(j, hoy) if j is not None else None


def clima_json(j, hoy):
    lista = j if isinstance(j, list) else [j]
    ciudades = {}
    for (nombre, _, _), x in zip(CIUDADES, lista):
        h = (x or {}).get("hourly") or {}
        filas = []
        for i, t in enumerate(h.get("time") or []):
            def v(k):
                L = h.get(k) or []
                return L[i] if i < len(L) else None
            if v("temperature_2m") is None:
                continue
            filas.append({"time": str(t) + ":00Z" if len(str(t)) == 16 else str(t), "temp": v("temperature_2m"),
                          "hr": v("relative_humidity_2m"), "viento": v("wind_speed_10m"), "dir": v("wind_direction_10m"),
                          "simbolo": WMO_SIMBOLO.get(v("weather_code"), "")})
        if filas:
            ciudades[nombre] = filas
    if not ciudades:
        return None
    return {"fecha": hoy.isoformat(), "fuente": "Open-Meteo (open-meteo.com, CC BY 4.0)", "ciudades": ciudades}


# ---------- IMACEC e indicadores (mindicador.cl) ----------
# 24-11-2026 (Germán: un gráfico «no se actualizó el último mes (esto es gravisimo, porque debes actualizar todo permanentemente y
# para eso debes monitorear cada contenido)»). mindicador.cl guarda la cifra PRELIMINAR de cada mes y no recoge las revisiones que el
# Banco Central publica con las Cuentas Nacionales (el 18-11-2026 el tercer trimestre pasó de −0,8 % a −1,1 %). Desde hoy la fuente
# es la Base de Datos Estadísticos del Banco Central: el índice del Imacec (serie original, 2018=100) y su variación a 12 meses, igual
# que la publica el Banco Central. mindicador.cl queda solo de respaldo si el Banco Central no responde.
IMACEC_BCCH = "F032.IMC.IND.Z.Z.EP18.Z.Z.0.M"


def imacec_bcch_csv(obs, anio):
    """[(AAAA-MM-DD, índice)] → «AAAA-MM,var» de cada mes de `anio`: variación anual del índice, con 1 decimal."""
    ind = {f[:7]: v for f, v in obs}
    out = []
    for m in range(1, 13):
        k, k0 = f"{anio}-{m:02d}", f"{anio - 1}-{m:02d}"
        if k in ind and ind.get(k0):
            out.append(f"{k},{round((ind[k] / ind[k0] - 1) * 100 + 1e-9, 1)}\n")
    return "".join(out)


def imacec(estado, anio):
    auth = _bcch_auth()
    if auth:
        url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={IMACEC_BCCH}&firstdate={anio - 2}-01-01&lastdate={anio}-12-31"
        if robots_permite(url, estado):
            obs = cierres_bcch(pedir(url, estado, "imacec", espera=(0, 30), limite=45), ahora().date() + dt.timedelta(days=1))
            txt = imacec_bcch_csv(obs, anio)
            # los últimos 13 meses también van a historia.json (gráfico emergente del indicador en la sección 9)
            _BCCH["imacec_hist"] = [[f"{k}-01", float(v)] for ln in (imacec_bcch_csv(obs, anio - 1) + txt).splitlines()
                                    for k, v in [ln.split(",")]][-13:]
            if txt:
                estado["imacec_fuente"] = {"ok": True, "fuente": "Banco Central de Chile (Base de Datos Estadísticos)", "serie": IMACEC_BCCH,
                                           "ultimo": txt.strip().splitlines()[-1], "hora": ahora().isoformat(timespec="seconds")}
                return txt
    j = pedir(f"https://mindicador.cl/api/imacec/{anio}", estado, "imacec")
    if j:
        estado["imacec_fuente"] = {"ok": True, "fuente": "Banco Central de Chile (vía mindicador.cl, cifras preliminares)", "hora": ahora().isoformat(timespec="seconds")}
    return imacec_csv(j) if j else ""


def imacec_oficial_en_indicadores(ind, csv_txt):
    """30-11-2026: la tarjeta «IMACEC (último)» de Indicadores económicos salió con 0,2 % para septiembre (cifra preliminar del 02-11
    que mindicador.cl no corrige) cuando el Banco Central ya la había revisado a −0,1 % el 18-11 con las Cuentas Nacionales. El dato de
    la tarjeta pasa a ser el último mes de imacec.csv (serie oficial del Banco Central con sus revisiones), salvo que mindicador traiga
    un mes más nuevo. Un hecho, un dueño: la tarjeta y la sección «Crecimiento de Chile» leen la misma cifra."""
    if not isinstance(ind, dict) or not csv_txt:
        return ind
    filas = [ln.split(",") for ln in str(csv_txt).splitlines() if re.match(r"^\d{4}-\d{2},-?\d", ln)]
    if not filas:
        return ind
    mes, val = filas[-1][0], filas[-1][1]
    im = ind.get("imacec") if isinstance(ind.get("imacec"), dict) else {}
    if str(im.get("fecha") or "")[:7] > mes:
        return ind
    ind["imacec"] = dict(im, codigo="imacec", nombre=im.get("nombre") or "Imacec", unidad_medida="Porcentaje",
                         fecha=f"{mes}-01T04:00:00.000Z", valor=float(val), fuente="Banco Central de Chile (serie con revisiones)")
    return ind


def imacec_csv(j):
    meses = {}
    for p in (j or {}).get("serie") or []:
        f, v = str(p.get("fecha") or "")[:7], p.get("valor")
        if re.match(r"^\d{4}-\d{2}$", f) and isinstance(v, (int, float)):
            meses[f] = v
    return "".join(f"{m},{meses[m]}\n" for m in sorted(meses))


# ---------- Cámara de Diputadas y Diputados (datos abiertos) ----------
def _sin_ns(t):
    return t.rsplit("}", 1)[-1].lower()


def _texto(el):
    if el is None:
        return ""
    t = (el.text or "").strip()
    if not t:   # <Resultado Codigo="1"><Nombre>Aprobado</Nombre></Resultado>
        for h in el.iter():
            if h is not el and (h.text or "").strip():
                return h.text.strip()
    return t


def _hijo(el, *patrones):
    for h in el:
        n = _sin_ns(h.tag)
        if any(re.search(p, n) for p in patrones):
            return h
    return None


def _entero(t):
    m = re.search(r"-?\d+", str(t or ""))
    return int(m.group(0)) if m else None


def camara_votaciones(xml_txt, mes):
    """Votaciones de la Sala del mes «AAAA-MM» en el formato de congreso.camara_mes de la Skill."""
    raiz = ET.fromstring(xml_txt)
    out = []
    for v in raiz.iter():
        if _sin_ns(v.tag) != "votacion":
            continue
        idv = _texto(_hijo(v, r"^id$"))
        fecha = _texto(_hijo(v, r"^fecha"))
        if not idv or not fecha.startswith(mes):
            continue
        out.append({
            "id": idv, "fecha": fecha[:16],
            "descripcion": _texto(_hijo(v, r"^descripcion")),
            "tipo": _texto(_hijo(v, r"^tipo")),
            "resultado": _texto(_hijo(v, r"^resultado")),
            "si": _entero(_texto(_hijo(v, r"afirmativ", r"^totalsi$", r"^si$"))),
            "no": _entero(_texto(_hijo(v, r"negativ", r"^totalno$", r"^no$"))),
            "abst": _entero(_texto(_hijo(v, r"abstenc"))),
            "quorum": _texto(_hijo(v, r"^quorum")),
            "url": CAMARA_FICHA.format(idv),
        })
    return sorted(out, key=lambda x: x["fecha"], reverse=True)


VOTO = {"afirmativo": "Sí", "si": "Sí", "en contra": "No", "negativo": "No", "no": "No", "abstencion": "Abstención",
        "abstención": "Abstención", "pareo": "Pareo"}


def camara_nominal(xml_txt):
    """[{nombre «Apellido Apellido, Nombre», partido "", voto Sí/No/Abstención/Pareo}] (sin «No vota» ni dispensados)."""
    raiz = ET.fromstring(xml_txt)
    out = []
    for v in raiz.iter():
        op = _hijo(v, r"^opcionvoto$")
        if op is None:
            continue
        voto = VOTO.get(_texto(op).strip().lower())
        if not voto:
            continue
        d = _hijo(v, r"^diputado$")
        d = v if d is None else d   # ojo: un elemento XML sin hijos es «falso»
        nom = _texto(_hijo(d, r"^nombre$"))
        ap = " ".join(x for x in (_texto(_hijo(d, r"apellidopaterno")), _texto(_hijo(d, r"apellidomaterno"))) if x)
        nombre = f"{ap}, {nom}" if ap and nom else (ap or nom)
        if nombre:
            out.append({"nombre": nombre, "partido": "", "voto": voto})
    return out


# ---------- 13-11-2026: control del padrón (la Cámara empezó a devolver nombres de un período anterior) ----------
def _norm_nombre(t):
    import unicodedata
    t = unicodedata.normalize("NFD", (t or "").lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").replace("-", " ").split())


def _padron_apellidos():
    """Apellidos normalizados de los 155 diputados del período vigente (datos/padron-camara.json)."""
    for ruta in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "padron-camara.json"),
                 os.path.join("datos", "padron-camara.json")):
        try:
            return {_norm_nombre(d["apellidos"]) for d in json.load(open(ruta, encoding="utf-8"))["camara"]}
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return set()


def lista_vigente(filas, padron=None, minimo=0.6):
    """True si al menos `minimo` de los nombres («Apellido Apellido, Nombre») son diputados del período vigente.
    Sin padrón no se bloquea nada (no hay con qué comparar)."""
    padron = _padron_apellidos() if padron is None else padron
    if not padron or not filas:
        return True
    ok = sum(1 for x in filas if _norm_nombre((x.get("nombre") or "").split(",")[0]) in padron)
    return ok >= minimo * len(filas)


def camara_votaciones_todas(xml_txt):
    """Todas las votaciones del año {id: fecha AAAA-MM-DD} (para saber cuáles son de los últimos 62 días)."""
    raiz = ET.fromstring(xml_txt)
    out = {}
    for v in raiz.iter():
        if _sin_ns(v.tag) == "votacion":
            idv, f = _texto(_hijo(v, r"^id$")), _texto(_hijo(v, r"^fecha"))
            if idv and f:
                out[idv] = f[:10]
    return out


def camara_mes_con_previo(cam, prev):
    """Regla 558 (24-12-2026): la lista del año de la Cámara a veces llega sin las votaciones del mes (05:55 y 06:55 UTC trajo 0,
    06:26 trajo las del 23-12). Una votación ya publicada no desaparece: se juntan las del archivo anterior del mismo mes con las
    nuevas (las nuevas mandan si el id se repite). Si la Cámara no respondió (cam None), queda el archivo anterior tal cual."""
    if not isinstance(cam, dict) or not isinstance(prev, dict) or prev.get("mes") != cam.get("mes"):
        return cam
    filas = {str(v.get("id")): v for v in prev.get("camara_mes") or [] if isinstance(v, dict) and v.get("id")}
    filas.update({str(v.get("id")): v for v in cam.get("camara_mes") or [] if isinstance(v, dict) and v.get("id")})
    mes = sorted(filas.values(), key=lambda x: str(x.get("fecha") or ""), reverse=True)
    control = dict(cam.get("control") or {})
    control.update(total_mes=len(mes), ultima_oficial=mes[0]["fecha"][:10] if mes else "")
    return {**cam, "camara_mes": mes, "control": control}


def camara(estado, hoy, previo=None, maximo=110):
    """Votaciones del mes + voto de cada diputado de TODAS las votaciones de los últimos 62 días (28-10-2026, Germán: «las 4 leyes
    del 21-10 sin votación por diputado»). Lo ya bajado en corridas anteriores se conserva y solo se piden las que faltan
    (máximo `maximo` por corrida, de a una y con 3 segundos entre cada una)."""
    s = requests.Session()
    txt = pedir(f"{CAMARA}/retornarVotacionesXAnno?prmAnno={hoy.year}", estado, "camara", como="texto", sesion=s)
    if not txt:
        return None, None
    try:
        mes = camara_votaciones(txt, hoy.strftime("%Y-%m"))
        todas = camara_votaciones_todas(txt)
    except ET.ParseError as ex:
        estado["camara"].update(ok=False, error=f"XML ilegible: {ex}")
        return None, None
    if hoy.month == 1:   # en enero, las de diciembre vienen en el año anterior
        t2 = pedir(f"{CAMARA}/retornarVotacionesXAnno?prmAnno={hoy.year - 1}", estado, "camara_anterior", como="texto", sesion=s)
        try:
            todas.update(camara_votaciones_todas(t2) if t2 else {})
        except ET.ParseError:
            pass
    desde = (hoy - dt.timedelta(days=62)).isoformat()
    vigentes = {i for i, f in todas.items() if f >= desde}
    padron = _padron_apellidos()
    nominal = {i: v for i, v in (previo or {}).items() if i in vigentes and v and lista_vigente(v, padron)}
    descartadas = []
    faltan = sorted((i for i in vigentes if i not in nominal), key=lambda i: todas[i], reverse=True)
    for idv in faltan[:maximo]:
        time.sleep(3)   # de a una, con calma
        t = pedir(f"{CAMARA}/retornarVotacionDetalle?prmVotacionId={idv}", estado, f"camara_detalle_{idv}",
                  como="texto", espera=(0, 30), sesion=s)
        if t:
            try:
                filas = camara_nominal(t)
                if filas and lista_vigente(filas, padron):
                    nominal[idv] = filas
                elif filas:   # nombres de otro período: no se guarda y se vuelve a pedir en la próxima corrida
                    descartadas.append(idv)
            except ET.ParseError:
                pass
    estado["camara"]["nominal"] = {"guardadas": len(nominal), "pendientes": max(0, len(faltan) - maximo),
                                   "descartadas_otro_periodo": len(descartadas),
                                   "ejemplo_descartada": descartadas[0] if descartadas else ""}
    control = {"total_mes": len(mes), "fuente": f"{CAMARA}/retornarVotacionesXAnno?prmAnno={hoy.year}",
               "ultima_oficial": mes[0]["fecha"][:10] if mes else ""}
    return {"mes": hoy.strftime("%Y-%m"), "camara_mes": mes, "control": control}, nominal


# ---------- 17-11-2026: qué se votó en cada votación de un proyecto (materia) ----------
# Germán (17-11-2026): «409 votaciones de la Cámara cuya materia no se pudo leer desde la tarea». La lista del año solo dice
# «Boletín N° 18702-05», «1-Otros» o «5-Cambio de Trámite», y la ficha de camara.cl responde 403 «Just a moment» (desafío de
# Cloudflare) a GitHub y a la tarea: no se usa ni se rodea. Los datos abiertos de la Cámara sí lo traen: retornarVotacionesXProyectoLey
# entrega, por cada votación del proyecto, si fue en general o en particular, el artículo o la indicación votada y el trámite.
# Con eso la descripción de la fila queda legible y la Skill la usa tal cual como título (sin cambiar la Skill).
CAMARA_VOT_PROY = CAMARA + "/retornarVotacionesXProyectoLey?prmNumeroBoletin={b}"
_GENERICA_CAM = re.compile(r"^\s*(\d+\s*-\s*)?(Otros|Cambio de Tr[aá]mite|Bolet[ií]n\s*N?°?\s*[\d-]+)\s*$", re.I)
_BOLETIN_CAM = re.compile(r"Bolet[ií]n\s*N?°?\s*(\d{3,6}-\d{1,2})", re.I)
_MINUSCULA = re.compile(r"^(Artículos?|Numeral(es)?|Admisibilidad|Indicaci[oó]n(es)?|Partidas?|Letras?|Incisos?|Cap[ií]tulos?|T[ií]tulos?|"
                        r"Glosas?|N[uú]meros?|P[aá]rrafos?|Renovaci[oó]n|Solicitud|Reclamaci[oó]n|Proposici[oó]n|Informe|La|El|Los|Las)\b")


def _articulo_limpio(t):
    """«Artículo 3, … y que consta en las páginas 10 a 13 del comparado.» → sin la referencia a las páginas del comparado."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    t = re.sub(r",?\s*(y\s+)?que\s+consta(n)?\s+en\s+(la|las)\s+p[aá]ginas?\s+[\d\sya,]+del\s+comparado", "", t, flags=re.I)
    return t.strip(" .;,")


def materias_proyecto(xml_txt):
    """XML de retornarVotacionesXProyectoLey → (nombre del proyecto, {id: {votacion, articulo, tramite}})."""
    raiz = ET.fromstring(xml_txt)
    nombre = next((_texto(h) for h in raiz if _sin_ns(h.tag) == "nombre"), "")
    out = {}
    for v in raiz.iter():
        if _sin_ns(v.tag) != "votacionproyectoley":
            continue
        idv = _texto(_hijo(v, r"^id$"))
        if idv:
            out[idv] = {"votacion": _texto(_hijo(v, r"^tipovotacionproyectoley$")), "articulo": _articulo_limpio(_texto(_hijo(v, r"^articulo$"))),
                        "tramite": _texto(_hijo(v, r"^tramiteconstitucional$"))}
    return re.sub(r"\s+", " ", nombre).strip().rstrip("."), out


_PARTIDA_NOMBRE = re.compile(r"\bPartida\s+(\d{1,2})\s+[\"“]?((?:MINISTERIO|PRESIDENCIA|CONGRESO|PODER JUDICIAL|CONTRALOR[IÍ]A|TESORO|SERVICIO|"
                             r"GOBIERNOS)[^,;:\"”]{2,80}?)(?=\s+Cap[ií]tulo\b|\s+Programa\b|\s+Votaci|\s+Indicaci|\s*[,;:\"”(]|\s*$)", re.I)
_MENORES = {"de", "del", "y", "e", "la", "las", "los", "el", "al", "en", "para", "con", "a"}
_MAYUSCULAS = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{3,}(?:,?\s+(?:DE|DEL|Y|E|LA|LAS|LOS|EL|EN|PARA|[A-ZÁÉÍÓÚÑ]{3,})\b)+")
_CODIGO_PARTIDA = re.compile(r"\bPart\s+(\d{1,2})(?:\s+-\s+(?:Cap|Prog|Sub|Item|Ítem)\s+\d+)*\s*")


def _nombre_propio(t):
    """«MINISTERIO DE VIVIENDA Y URBANISMO» → «Ministerio de Vivienda y Urbanismo»."""
    t = re.sub(r"\s+", " ", t).strip()
    if t.upper() != t:
        return t
    return " ".join(w if (i and w in _MENORES) else w[:1].upper() + w[1:] for i, w in enumerate(t.lower().split()))


def partidas_de(articulos):
    """Partida → nombre oficial, aprendido de los textos del mismo proyecto («Partida 18 MINISTERIO DE VIVIENDA…»)."""
    out = {}
    for a in articulos:
        for m in _PARTIDA_NOMBRE.finditer(a or ""):
            out.setdefault(m.group(1).zfill(2), _nombre_propio(m.group(2)))
    return out


def _autor_indicacion(a):
    m = re.match(r"^(?:\([^)]*\)\s*)?(del Ejecutivo|del diputado|de la diputada|de los diputados|de las diputadas)\b\s*(.*?)"
                 r"(?=\s+-\s+|\s+Part\b|\s+Partida\b|\s*[\"“]|\s+Para\b|\s+Votaci|$)", a)
    if not m:
        return ""
    quien, nom = m.group(1), m.group(2).strip()
    if quien == "del Ejecutivo" or not nom:
        return quien
    otros = " y otros" if nom.endswith(" y otros") else ""
    nom = nom[:-8] if otros else nom
    w = nom.split()
    if len(w) == 2:   # «Brito Jorge» → «Jorge Brito»
        nom = f"{w[1]} {w[0]}"
    return f"{quien} {nom}{otros}"


def _materia_corta(a, partidas=None):
    """Qué se votó, en una frase completa y corta. Las indicaciones de la Ley de Presupuestos traen el texto entero de la glosa
    (hasta 2.600 letras): quedan como «indicación del diputado X en la Partida 16 (Ministerio de Salud)»."""
    a = re.sub(r"^(Articulado|Aprobada)\s+-\s+(En votaci[oó]n\s+)?", "", a)
    a = re.sub(r"\s*\((?:los|las|quienes) que votan[^)]*\)?", "", a).strip(" .")   # la explicación del voto no es la materia
    a = re.sub(r"^Partida\s+(\d+)\s+Indicaci[oó]n(es)?\s+([\d.,\sy]+?)\s+-\s+En votaci[oó]n\s+(la|el)\s+",
               lambda m: f"indicación{'es' if m.group(2) else ''} {m.group(3).strip()} de la Partida {m.group(1)}: {m.group(4)} ", a)
    estructurada = re.match(r"^(?:\([^)]*\)\s*)?(Votaci[oó]n Separada|del |de la |de los |de las )", a)
    a = _MAYUSCULAS.sub(lambda m: _nombre_propio(m.group(0)), a)   # «MINISTERIO DE SALUD» → «Ministerio de Salud»
    mcod = _CODIGO_PARTIDA.search(a)
    if mcod and re.match(r"^(?:\([^)]*\)\s*)?(del |de la |de los |de las )", a):
        # «del diputado X Part 32 - Cap 01 - Prog 01 - Sub 22 En el literal b) reemplázase …»: autor, partida y lo que cambia
        p = mcod.group(1).zfill(2)
        resto = a[mcod.end():].strip(" -\"“”")
        cab = f"indicación {_autor_indicacion(a)} en la Partida {p}" + (f" ({(partidas or {}).get(p)})" if (partidas or {}).get(p) else "")
        if resto and len(cab) + len(resto) <= 230 and not re.match(r"^(Para agregar|Agr[eé]g|Incorp|“|\")", resto):
            return f"{cab}: {resto[:1].lower() + resto[1:]}"
        return cab
    if len(a) <= 200 and not re.search(r"Votaci[oó]n Separada", a, re.I):
        return a
    mp = re.search(r"\bPart(?:ida)?\.?\s+(\d{1,2})\b", a)
    if estructurada and mp:
        p = mp.group(1).zfill(2)
        mn = _PARTIDA_NOMBRE.search(a)
        minis = _nombre_propio(mn.group(2)) if mn else (partidas or {}).get(p, "")
        mc = re.search(r"\bCap[ií]tulo\s+\d+\s+(.{3,70}?)(?=\s+Programa\b|\s+Subt[ií]tulo\b|\s*$)", a)
        cap = mc.group(1).strip() if mc and len(mc.group(1).strip()) <= 60 else ""
        tipo = "votación separada" if re.search(r"Votaci[oó]n Separada", a, re.I) else "indicación"
        autor = _autor_indicacion(a)
        detalle = ", ".join(x for x in (minis, cap) if x and (x != cap or cap.lower() not in minis.lower()))
        s = f"{tipo}{' ' + autor if autor else ''} en la Partida {p}" + (f" ({detalle})" if detalle else "")
        mi = re.search(r"Indicaciones?:?\s*((?:\d+(?:\.\d+)?)(?:\s*(?:,|y)\s*\d+(?:\.\d+)?)*)", a)
        return s + (f", indicaciones {mi.group(1)}" if mi and tipo == "votación separada" else "")
    if len(a) <= 200:
        return a
    corte = max(a.rfind(", ", 0, 200), a.rfind("; ", 0, 200))   # hasta la última cláusula completa
    t = a[:corte] if corte >= 60 else ""
    if t.count("(") > t.count(")"):   # nunca un paréntesis abierto
        t = t[:t.rfind("(")].rstrip(" ,;")
    return t if len(t) >= 60 else "votación en particular"


def descripcion_votacion(boletin, proyecto, m, partidas=None):
    """Qué se votó, en una frase que se entiende sola: «<proyecto> (Boletín N° X), en particular: artículo 3 …»."""
    nombre = re.sub(r"^Ley de Presupuestos (?:para el|del) Sector P[uú]blico (?:correspondiente al|para el) año (\d{4})$", r"Ley de Presupuestos \1",
                    proyecto or "")   # se repite en cientos de votaciones: la forma corta se entiende igual
    if len(nombre) > 140 and len(nombre.split(", y ")[0]) >= 40:   # nombres muy largos: hasta su primera cláusula completa
        nombre = nombre.split(", y ")[0]
    base = f"{nombre} (Boletín N° {boletin})" if nombre else f"Boletín N° {boletin}"
    vot, art = str(m.get("votacion") or "").strip().lower(), _materia_corta(str(m.get("articulo") or "").strip(), partidas)
    if art:
        art = art[:1].lower() + art[1:] if _MINUSCULA.match(art) else art
        pre = {"general": "en general: ", "particular": "en particular: ", "única": "votación única: ", "unica": "votación única: "}
        det = next((v for k, v in pre.items() if vot.startswith(k)), "") + art
    elif vot.startswith("general"):
        det = "votación en general"
    elif vot.startswith("particular"):
        det = "votación en particular"
    else:
        det = "votación del proyecto"
    tr = str(m.get("tramite") or "").strip()
    if tr and not re.match(r"primer", tr, re.I):
        det += f" ({tr.lower()})"
    return f"{base}, {det}"


def camara_materias(estado, cam, previo=None, maximo=12):
    """Completa las filas de `camara_mes` que solo dicen «Boletín N° …», «1-Otros» o «5-Cambio de Trámite» con lo que se votó
    (datos abiertos de la Cámara, una lectura por proyecto). Lo ya leído se conserva; un proyecto se vuelve a pedir solo si tiene
    votaciones del mes que todavía no están. Modifica `cam` en su lugar. → lo guardado para la próxima corrida (o None)."""
    filas = (cam or {}).get("camara_mes") or []
    guard = dict((previo or {}).get("proyectos") or {}) if isinstance(previo, dict) else {}
    genericas = [v for v in filas if _GENERICA_CAM.match(str(v.get("descripcion") or ""))]
    if not genericas and not guard:
        return None
    por_bol = {}
    for v in genericas:
        m = _BOLETIN_CAM.search(str(v.get("descripcion") or ""))
        if m:
            por_bol.setdefault(m.group(1), set()).add(str(v.get("id")))
    pedidos, fallas = 0, []
    s = requests.Session()
    for b, ids in sorted(por_bol.items(), key=lambda kv: -len(kv[1])):
        ya = set(((guard.get(b) or {}).get("votaciones") or {}).keys())
        if ids <= ya or pedidos >= maximo:
            continue
        if pedidos:
            time.sleep(2)   # de a una, con calma
        pedidos += 1
        tmp = {}
        txt = pedir(CAMARA_VOT_PROY.format(b=b), tmp, "x", como="texto", espera=(0, 10), sesion=s, limite=90)
        try:
            nombre, vots = materias_proyecto(txt) if txt else ("", {})
        except ET.ParseError:
            nombre, vots = "", {}
        if vots:
            guard[b] = {"nombre": nombre or (guard.get(b) or {}).get("nombre", ""), "votaciones": vots, "leido": ahora().isoformat(timespec="seconds")}
        else:
            fallas.append(f"{b}: {(tmp.get('x') or {}).get('error') or 'sin votaciones en la respuesta'}")
    donde = {idv: (b, p.get("nombre") or "") for b, p in guard.items() for idv in (p.get("votaciones") or {})}
    partidas = {b: partidas_de([x.get("articulo") for x in (p.get("votaciones") or {}).values()]) for b, p in guard.items()}
    hechas = 0
    for v in genericas:
        idv = str(v.get("id"))
        if idv not in donde:
            continue
        b, nombre = donde[idv]
        m = guard[b]["votaciones"][idv]
        v["descripcion_oficial"] = v.get("descripcion")
        v["descripcion"] = descripcion_votacion(b, nombre, m, partidas.get(b))
        v["materia"] = m.get("articulo") or ""
        v["votacion"] = m.get("votacion") or ""
        v["boletin"] = b
        hechas += 1
    estado["camara_materias"] = {"ok": not fallas or bool(hechas), "hora": ahora().isoformat(timespec="seconds"),
                                 "url": CAMARA_VOT_PROY.format(b="N"), "proyectos_leidos": pedidos, "con_materia": hechas,
                                 "sin_materia": len(genericas) - hechas, "fallas": fallas[:6]}
    return {"actualizado": ahora().isoformat(timespec="seconds"), "proyectos": guard} if guard else None


# ---------- Qué ofrecen los servicios oficiales (para sumar asistencia y otros datos con nombres verificados) ----------
SERVICIOS = ("WSLegislativo", "WSSala", "WSDiputado", "WSComun")


def descubrir(estado):
    """Lista las operaciones que publica cada servicio de datos abiertos de la Cámara (su página de ayuda): así el próximo
    ajuste usa solo nombres verificados (asistencia, sesiones, diputados con su partido), nunca supuestos."""
    out = {}
    for sv in SERVICIOS:
        t = pedir(f"https://opendata.camara.cl/camaradiputados/WServices/{sv}.asmx", estado, f"servicio_{sv}", como="texto", espera=(0,))
        if t:
            out[sv] = sorted(set(re.findall(r"\?op=(\w+)", t)))
    params = {}
    for sv, op in (("WSSala", "retornarSesionesXAnno"), ("WSSala", "retornarSesionAsistencia"), ("WSDiputado", "retornarDiputadosPeriodoActual")):
        t = pedir(f"https://opendata.camara.cl/camaradiputados/WServices/{sv}.asmx?op={op}", estado, f"servicio_{op}", como="texto", espera=(0,))
        if t:
            params[op] = sorted(set(re.findall(r"\b(prm\w+)", t)))
    if params:
        out["_parametros"] = params
    return out


# ---------- Asistencia oficial a las sesiones de Sala (WSSala: retornarSesionesXAnno + retornarSesionAsistencia) ----------
def _nombre_diputado(el):
    d = _hijo(el, r"^diputado$")
    d = el if d is None else d
    nom = _texto(_hijo(d, r"^nombre$"))
    ap = " ".join(x for x in (_texto(_hijo(d, r"apellidopaterno")), _texto(_hijo(d, r"apellidomaterno"))) if x)
    return f"{ap}, {nom}" if ap and nom else (ap or nom)


def sesiones_xml(xml_txt, desde, hasta):
    """[{id, fecha, tipo}] de las sesiones de Sala entre dos fechas (AAAA-MM-DD)."""
    out = []
    for v in ET.fromstring(xml_txt).iter():
        if _sin_ns(v.tag) != "sesion":
            continue
        idv, f = _texto(_hijo(v, r"^id$")), _texto(_hijo(v, r"^fecha"))
        if idv and f and desde <= f[:10] <= hasta:
            out.append({"id": idv, "fecha": f[:10], "tipo": _texto(_hijo(v, r"^tipo"))})
    return out


def asistencia_xml(xml_txt):
    """[{nombre, estado: asiste|no_asiste, justificacion}] de una sesión."""
    out = []
    for el in ET.fromstring(xml_txt).iter():
        if _hijo(el, r"^diputado$") is None:
            continue
        nombre = _nombre_diputado(el)
        tipo = _texto(_hijo(el, r"asistencia$", r"^tipoasistencia", r"^asistencia"))
        just = _texto(_hijo(el, r"justificaci"))
        if not nombre or not tipo:
            continue
        t = tipo.lower()
        no = bool(re.search(r"no\s*asist|inasist|ausen|no\s*presente", t))
        out.append({"nombre": nombre, "estado": "no_asiste" if no else "asiste", "justificacion": just})
    return out


def asistencia(estado, hoy, previo=None, maximo=25):
    """Asistencia de cada diputado a las sesiones de Sala de los últimos 62 días, acumulada entre corridas (solo se piden las
    sesiones que faltan). → {"sesiones": {id: {fecha, tipo, asistencia: [...]}}}"""
    base = "https://opendata.camara.cl/camaradiputados/WServices/WSSala.asmx"
    txt = pedir(f"{base}/retornarSesionesXAnno?prmAnno={hoy.year}", estado, "asistencia", como="texto")
    if not txt:
        return None
    desde = (hoy - dt.timedelta(days=62)).isoformat()
    try:
        ses = sesiones_xml(txt, desde, hoy.isoformat())
    except ET.ParseError as ex:
        estado["asistencia"].update(ok=False, error=f"XML ilegible: {ex}")
        return None
    prev = (previo or {}).get("sesiones") or {}
    padron = _padron_apellidos()
    out = {i: v for i, v in prev.items() if v.get("fecha", "") >= desde and v.get("asistencia")
           and lista_vigente(v["asistencia"], padron)}
    faltan = [x for x in sorted(ses, key=lambda x: x["fecha"], reverse=True) if x["id"] not in out]
    for x in faltan[:maximo]:
        time.sleep(3)
        t = pedir(f"{base}/retornarSesionAsistencia?prmSesionId={x['id']}", estado, f"asistencia_{x['id']}", como="texto", espera=(0, 30))
        if t:
            try:
                filas = asistencia_xml(t)
            except ET.ParseError:
                filas = []
            if filas and lista_vigente(filas, padron):
                out[x["id"]] = {"fecha": x["fecha"], "tipo": x["tipo"], "asistencia": filas}
    estado["asistencia"]["sesiones"] = {"con_asistencia": len(out), "del_periodo": len(ses)}
    return {"desde": desde, "hasta": hoy.isoformat(), "sesiones": out}


def asistencia_resumen(a):
    """Resumen chico para la Skill: por diputado, sesiones a las que asistió, faltó con y sin justificación."""
    if not a or not a.get("sesiones"):
        return None
    por = {}
    for s in a["sesiones"].values():
        for x in s.get("asistencia") or []:
            r = por.setdefault(x["nombre"], {"nombre": x["nombre"], "asiste": 0, "justificada": 0, "no_justificada": 0})
            if x["estado"] == "asiste":
                r["asiste"] += 1
            elif x.get("justificacion"):
                r["justificada"] += 1
            else:
                r["no_justificada"] += 1
    fechas = sorted(s["fecha"] for s in a["sesiones"].values())
    return {"sesiones": len(a["sesiones"]), "desde": fechas[0], "hasta": fechas[-1], "diputados": sorted(por.values(), key=lambda r: r["nombre"])}


# ---------- Vuelos realizados ayer (OpenSky Network, red abierta de receptores ADS-B; gratis y sin clave) ----------
AEROPUERTOS_ICAO = {"SCL": "SCEL", "ANF": "SCFA", "CCP": "SCIE", "PMC": "SCTE", "PUQ": "SCCI"}
ICAO_IATA = {   # aerolíneas que operan en los 5 aeropuertos (código OACI del indicativo → código IATA del vuelo)
    "LAN": "LA", "LXP": "LU", "LPE": "LP", "TAM": "JJ", "LNE": "XL", "SKU": "H2", "SKX": "H2", "JAT": "JA", "JES": "WJ", "JAP": "JZ",
    "ARG": "AR", "AAL": "AA", "DAL": "DL", "UAL": "UA", "IBE": "IB", "AFR": "AF", "KLM": "KL", "CMP": "CM", "AVA": "AV", "ACA": "AC",
    "QFA": "QF", "AMX": "AM", "BAW": "BA", "DLH": "LH", "UAE": "EK", "QTR": "QR", "AZU": "AD", "GLO": "G3", "DAP": "V5", "BOV": "OB",
    "AEA": "UX", "ITY": "AZ", "FBZ": "FO", "ANZ": "NZ", "CPA": "CX", "THY": "TK", "LAP": "PZ", "TPU": "T0"}


def vuelo_iata(callsign):
    c = re.sub(r"\s+", "", str(callsign or "")).upper()
    m = re.match(r"^([A-Z]{3})(\d{1,4}[A-Z]?)$", c)
    if not m or m.group(1) not in ICAO_IATA:
        return ""
    return ICAO_IATA[m.group(1)] + m.group(2).lstrip("0")


OPENSKY_TOKEN = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"


def opensky_token(estado):
    """Desde el 18-03-2026 OpenSky pide una cuenta (gratuita) con «API client» (OAuth2, client credentials). Sin cuenta rechaza a los
    servidores de GitHub (HTTP 403, visto el 29-10-2026). Los dos datos van como secretos del repositorio: OPENSKY_CLIENT_ID y
    OPENSKY_CLIENT_SECRET. → token o None (si no hay secretos, se intenta igual sin cuenta)."""
    cid, sec = os.environ.get("OPENSKY_CLIENT_ID", "").strip(), os.environ.get("OPENSKY_CLIENT_SECRET", "").strip()
    if not cid or not sec:
        estado["opensky_cuenta"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "error": "sin secretos OPENSKY_CLIENT_ID / OPENSKY_CLIENT_SECRET (cuenta gratuita)"}
        return None
    try:
        r = requests.post(OPENSKY_TOKEN, data={"grant_type": "client_credentials", "client_id": cid, "client_secret": sec},
                          headers={"User-Agent": UA}, timeout=60)
        tok = r.json().get("access_token") if r.status_code == 200 else None
    except (requests.RequestException, ValueError) as ex:
        tok, r = None, None
        estado["opensky_cuenta"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "error": f"{type(ex).__name__}"}
        return None
    estado["opensky_cuenta"] = {"ok": bool(tok), "hora": ahora().isoformat(timespec="seconds")} | ({} if tok else {"error": f"HTTP {r.status_code}"})
    return tok


def vuelos_ayer(estado, hoy):
    """Salidas y llegadas de AYER en los 5 aeropuertos (hora de despegue o aterrizaje observada, en hora de Chile)."""
    tok = opensky_token(estado)
    cab = {"Authorization": f"Bearer {tok}"} if tok else None
    ayer = hoy - dt.timedelta(days=1)
    ini = int(dt.datetime.combine(ayer, dt.time(0, 0), tzinfo=TZ).timestamp())
    fin = ini + 86400
    out = {"fecha": ayer.isoformat(), "fuente": "OpenSky Network", "aeropuertos": {}}
    for iata, icao in AEROPUERTOS_ICAO.items():
        for tipo, ep, clave_t, otro in (("salidas", "departure", "firstSeen", "estArrivalAirport"), ("llegadas", "arrival", "lastSeen", "estDepartureAirport")):
            j = pedir(f"https://opensky-network.org/api/flights/{ep}?airport={icao}&begin={ini}&end={fin}", estado, f"vuelos_{iata}_{tipo}",
                      espera=(0, 30), cabeceras=cab)
            filas = []
            for v in j if isinstance(j, list) else []:
                cod = vuelo_iata(v.get("callsign"))
                t = v.get(clave_t)
                if not cod or not isinstance(t, (int, float)):
                    continue
                filas.append({"vuelo": cod, "hora": dt.datetime.fromtimestamp(t, TZ).strftime("%H:%M"), "otro_icao": v.get(otro) or ""})
            out["aeropuertos"].setdefault(iata, {})[tipo] = sorted({f["vuelo"]: f for f in filas}.values(), key=lambda f: f["hora"])
            time.sleep(2)
    return out if any(x for a in out["aeropuertos"].values() for x in a.values()) else None


# ---------- Campeonato Nacional (Wikipedia, API oficial; en inglés y en español) ----------
def _num(x):
    m = re.search(r"-?\d+", str(x).replace("\u2212", "-").replace("\u2013", "-"))
    return int(m.group(0)) if m else None


COLS = {   # columna de la Skill → nombres posibles en Wikipedia (inglés / español)
    "pos": ("pos", "pos.", "posición"), "equipo": ("team", "equipo", "club"), "pj": ("pld", "pj", "pts.j"),
    "pg": ("w", "pg", "g"), "pe": ("d", "pe", "e"), "pp": ("l", "pp", "p"), "gf": ("gf",), "gc": ("ga", "gc"),
    "dif": ("gd", "dif", "dif.", "+/-", "dg"), "pts": ("pts", "pts."),
}


def liga_tabla(html, url_pagina, fuente="Wikipedia (en)", fecha=""):
    import pandas as pd
    try:
        tablas = pd.read_html(io.StringIO(html))
    except ValueError:
        return None
    for t in tablas:
        cols = [str(c[-1] if isinstance(c, tuple) else c).strip() for c in t.columns]
        bajo = [c.lower() for c in cols]
        mapa = {}
        for k, nombres in COLS.items():
            for idx, c in enumerate(bajo):
                if c in nombres or (k == "equipo" and c.startswith(nombres)):
                    mapa.setdefault(k, idx)
        if not {"equipo", "pj", "pg", "pe", "pp", "gf", "gc", "pts"} <= set(mapa) or not 12 <= len(t) <= 20:
            continue
        filas = []
        for i in range(len(t)):
            r = t.iloc[i]
            nombre = re.sub(r"\[.*?\]", "", str(r.iloc[mapa["equipo"]]))
            nombre = re.sub(r"\s*\((?:[A-Z]{1,2})\)\s*$", "", nombre).strip()
            f = {k: _num(r.iloc[mapa[k]]) for k in ("pj", "pg", "pe", "pp", "gf", "gc", "pts")}
            if None in f.values():
                return None
            f["pos"] = (_num(r.iloc[mapa["pos"]]) if "pos" in mapa else None) or i + 1
            f["equipo"] = nombre
            f["dif"] = f["gf"] - f["gc"]
            filas.append({k: f[k] for k in ("pos", "equipo", "pj", "pg", "pe", "pp", "gf", "gc", "dif", "pts")})
        if not fecha:
            m = re.search(r"[Uu]pdated to match(?:\(es\)|es)? played on (\d{1,2} \w+ \d{4})", html)
            if m:
                try:
                    fecha = dt.datetime.strptime(m.group(1), "%d %B %Y").date().isoformat()
                except ValueError:
                    fecha = ""
        return {"tabla": filas, "tabla_fecha": fecha, "tabla_fuente": fuente, "tabla_url": url_pagina}
    return None


def liga_es(estado, hoy):
    """Respaldo en español: se busca el artículo de la temporada con la API de búsqueda de Wikipedia (el nombre cambia
    de un año a otro) y su fecha es la de la última edición del artículo."""
    api = "https://es.wikipedia.org/w/api.php"
    j = pedir(f"{api}?action=query&list=search&format=json&srlimit=5&srsearch=" +
              requests.utils.quote(f"Primera División Chile {hoy.year} campeonato"), estado, "liga_es_busqueda")
    titulos = [x.get("title", "") for x in (((j or {}).get("query") or {}).get("search") or [])]
    titulo = next((t for t in titulos if str(hoy.year) in t and re.search(r"Primera|Liga", t)), "")
    if not titulo:
        return None
    t_url = titulo.replace(" ", "_")
    rev = pedir(f"{api}?action=query&prop=revisions&rvprop=timestamp&format=json&titles=" + requests.utils.quote(titulo),
                estado, "liga_es_fecha")
    fecha = ""
    for p in (((rev or {}).get("query") or {}).get("pages") or {}).values():
        fecha = str(((p.get("revisions") or [{}])[0]).get("timestamp") or "")[:10]
    html = pedir("https://es.wikipedia.org/api/rest_v1/page/html/" + requests.utils.quote(t_url, safe=""), estado, "liga_es", como="texto")
    if not html or not fecha:
        return None
    return liga_tabla(html, "https://es.wikipedia.org/wiki/" + requests.utils.quote(t_url, safe="()_"), "Wikipedia (es)", fecha)


def partidos_liga(estado):
    """Últimos partidos jugados de la Liga de Primera (TheSportsDB, API gratuita con su clave pública de prueba): sirven
    para sumar a la tabla completa los resultados posteriores a su fecha (la Skill lo hace sola)."""
    for clave in ("123", "3"):
        j = pedir(f"https://www.thesportsdb.com/api/v1/json/{clave}/eventspastleague.php?id=4627", estado, "partidos", espera=(0, 30))
        if j and j.get("events"):
            return partidos_csv(j)
    return None


def partidos_csv(j):
    out = []
    for e in (j or {}).get("events") or []:
        gl, gv = _num(e.get("intHomeScore")), _num(e.get("intAwayScore"))
        if gl is None or gv is None or not e.get("dateEvent"):
            continue
        if str(e.get("strStatus") or "Match Finished").lower() not in ("match finished", "ft", "aet", "pen", "finished"):
            continue
        out.append({"local": e.get("strHomeTeam"), "visita": e.get("strAwayTeam"), "gl": gl, "gv": gv,
                    "fecha": str(e.get("dateEventLocal") or e["dateEvent"])[:10],   # fecha de Chile, no la UTC
                    "competencia": "Liga de Primera", "fuente": "TheSportsDB"})
    return sorted(out, key=lambda x: x["fecha"])


def _dia_chile(iso):
    """«2026-11-21T00:30Z» (UTC) → fecha de Chile (2026-11-20). None si no se entiende."""
    try:
        t = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(TZ).date()
    except (TypeError, ValueError):
        return None


def proxima_liga(estado, hoy, tabla_fecha=None):
    """15-11-2026 (Germán: «el gráfico del fútbol no está actualizado desde hace varios días»): la tabla del 08-11 SÍ estaba al día
    (la fecha 28 se juega del 20 al 22-11), pero el pie no lo decía. → día de Chile en que COMIENZA la próxima jornada, o None.
    Fuente: el calendario de la temporada del marcador de ESPN (días con partidos). Diagnóstico del 15-11 (sonda): ESPN rechaza el
    rango de fechas (HTTP 400) y TheSportsDB tenía la fecha 28 corrida (22-11 en vez de 20-11): por eso solo ESPN.
    Auditoría del 15-11: los días de una jornada van seguidos (3 días o menos entre uno y otro). Si hoy cae DENTRO de una jornada que
    empezó antes de hoy (sábado con el viernes ya jugado), o si hubo días de partido entre la tabla y la próxima jornada, la tabla
    no está «al día» y no se informa próxima fecha."""
    j = pedir("https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/scoreboard", estado, "liga_proxima", espera=(0, 20))
    if not isinstance(j, dict):
        return None
    dias = set()
    for lg in j.get("leagues") or []:
        for c in (lg.get("calendar") or []) if isinstance(lg, dict) else []:
            f = _dia_chile(c.get("startDate") if isinstance(c, dict) else c)
            if f:
                dias.add(f)
    for ev in j.get("events") or []:
        f = _dia_chile(ev.get("date")) if isinstance(ev, dict) else None
        if f:
            dias.add(f)
    dias = sorted(dias)
    futuros = [d for d in dias if d >= hoy]
    if not futuros:
        return None
    inicio = futuros[0]
    k = dias.index(inicio)
    while k > 0 and (dias[k] - dias[k - 1]).days <= 3:   # el comienzo real de la jornada a la que pertenece ese día
        k -= 1
    if dias[k] < hoy:
        return None   # jornada en curso: empezó antes de hoy
    inicio = dias[k]
    tf = None
    try:
        tf = dt.date.fromisoformat(str(tabla_fecha)[:10]) if tabla_fecha else None
    except ValueError:
        tf = None
    if tf and any(tf < d < inicio for d in dias):
        return None   # hubo partidos después de la tabla: no está al día
    return inicio.isoformat()


def _liga_pj(t):
    return max((f["pj"] for f in t["tabla"]), default=0) if t and t.get("tabla_fecha") else -1


def _liga_anno(estado, anno):
    titulo = f"{anno}_Liga_de_Primera"
    html = pedir(f"https://en.wikipedia.org/api/rest_v1/page/html/{titulo}", estado, "liga", como="texto")
    en = liga_tabla(html, f"https://en.wikipedia.org/wiki/{titulo}") if html else None
    es = liga_es(estado, dt.date(anno, 1, 1))
    return es if _liga_pj(es) > _liga_pj(en) else (en if _liga_pj(en) >= 0 else None)   # la más avanzada en partidos jugados


def liga(estado, hoy, leer=None):
    """Regla 738 (01-01-2027): el 1 de enero Wikipedia ya trae la tabla de la temporada nueva, con todos en cero. Mientras la
    temporada nueva no parta (nadie ha jugado), el lector ve la tabla FINAL de la temporada anterior, marcada como tal."""
    leer = leer or _liga_anno
    t = leer(estado, hoy.year)
    if hoy.month <= 4 and _liga_pj(t) <= 0:
        previa = leer(estado, hoy.year - 1)
        if _liga_pj(previa) > 0:
            previa["temporada_anterior"] = hoy.year - 1
            return previa
    return t


# ---------- titulares: RSS públicos de los medios (31-10-2026, Germán: «aplica absolutamente todos los medios existentes») ----------
# Desde la tarea de la mañana muchos medios rechazan la lectura (client_error). Desde GitHub se leen sus RSS PÚBLICOS: el formato que
# los medios publican justamente para que otros programas lean sus titulares. Antes de cada sitio se lee su robots.txt y se
# respeta: si el sitio no permite la lectura automática, NO se lee y queda anotado. Cada nota guarda su medio y su enlace.
# 14-11-2026: se quitaron las 74 direcciones de Google Noticias. Su robots.txt dice «Disallow: /» (solo deja la portada,
# /topics/ y /stories/; ver datos/robots.json) y por eso nunca se leyeron: llenaban estado.json de fallas. Bing Noticias sí lo permite.
FEEDS = {   # 31-10-2026: las mismas direcciones RSS/JSON de la Skill (assets/fuentes-noticias.json) + feeds públicos de los medios
    # 14-11-2026 (informe: Perspectivas 2050 con 1 proyecto nuevo; Google News y DF rechazan a la tarea): megaproyectos de los últimos
    # 7 días, leídos aquí, con enlace y fecha → titulares-perspectivas.json
    "perspectivas": [
        ("Bing Noticias · SEA aprueba proyectos", "https://www.bing.com/news/search?q=SEA%20aprueba%20proyecto%20inversi%C3%B3n%20Chile&format=rss&cc=CL&setlang=es", "rss"),
        ("Bing Noticias · Comité de Ministros", "https://www.bing.com/news/search?q=Comit%C3%A9%20de%20Ministros%20aprueba%20proyecto%20Chile&format=rss&cc=CL&setlang=es", "rss"),
        ("Bing Noticias · Licitaciones MOP", "https://www.bing.com/news/search?q=licitaci%C3%B3n%20concesi%C3%B3n%20MOP%20Chile%20millones&format=rss&cc=CL&setlang=es", "rss"),
        ("Bing Noticias · Inversión minera", "https://www.bing.com/news/search?q=proyecto%20minero%20Chile%20inversi%C3%B3n%20millones%20de%20d%C3%B3lares&format=rss&cc=CL&setlang=es", "rss"),
        ("Bing Noticias · Energía e hidrógeno verde", "https://www.bing.com/news/search?q=proyecto%20energ%C3%ADa%20hidr%C3%B3geno%20verde%20Chile%20inversi%C3%B3n&format=rss&cc=CL&setlang=es", "rss"),
        ("Bing Noticias · Infraestructura y puertos", "https://www.bing.com/news/search?q=proyecto%20puerto%20aeropuerto%20tren%20Chile%20inversi%C3%B3n&format=rss&cc=CL&setlang=es", "rss"),
        ("Minería Chilena (RSS)", "https://www.mch.cl/feed/", "rss"),
        ("Revista Electricidad (RSS)", "https://www.revistaei.cl/feed/", "rss"),
    ],
    "economia/chile": [
        ("Diario Financiero (RSS)", "https://www.df.cl/noticias/site/list/port/rss.xml", "rss"),
        ("Revista Capital (RSS)", "https://www.capital.cl/feed/", "rss"),
        ("El Dínamo · Negocios (RSS)", "https://www.eldinamo.cl/feed/", "rss"),
        ("Chócale (RSS)", "https://chocale.cl/feed/", "rss"),
        ("El Mostrador (RSS)", "https://www.elmostrador.cl/feed/", "rss"),
        ("Infobae · Economía (RSS)", "https://www.infobae.com/arc/outboundfeeds/rss/category/economia/", "rss"),
        ("La Tercera · Pulso (RSS)", "https://www.latercera.com/arc/outboundfeeds/rss/category/pulso/?outputType=xml", "rss"),
        ("El Mostrador · Mercados (RSS)", "https://www.elmostrador.cl/mercados/feed/", "rss"),
        ("Cooperativa (RSS)", "https://www.cooperativa.cl/noticias/site/tax/port/all/rss_3___1.xml", "rss"),
    ],
    "economia/mundo": [
        ("BBC News · Business (RSS, inglés)", "https://feeds.bbci.co.uk/news/business/rss.xml", "rss"),
        ("France 24 · Economía (RSS)", "https://www.france24.com/es/econom%C3%ADa/rss", "rss"),
        ("Al Jazeera · Economía (RSS, inglés)", "https://www.aljazeera.com/xml/rss/all.xml", "rss"),
        ("BBC Mundo · Economía (RSS)", "https://feeds.bbci.co.uk/mundo/temas/economia/rss.xml", "rss"),
        ("El País · Economía (RSS)", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada", "rss"),
        ("DW en español (RSS)", "https://rss.dw.com/xml/rss-sp-all", "rss"),
    ],
    "politica/chile": [
        ("La Tercera · Nacional (RSS)", "https://www.latercera.com/arc/outboundfeeds/rss/category/nacional/?outputType=xml", "rss"),
        ("El Desconcierto (RSS)", "https://www.eldesconcierto.cl/feed/", "rss"),
        ("The Clinic (RSS)", "https://www.theclinic.cl/feed/", "rss"),
        ("Interferencia (RSS)", "https://interferencia.cl/rss.xml", "rss"),
        ("Cooperativa · País (RSS)", "https://www.cooperativa.cl/noticias/site/tax/port/all/rss_3_1__1.xml", "rss"),
        ("La Tercera · Política (RSS)", "https://www.latercera.com/arc/outboundfeeds/rss/category/politica/?outputType=xml", "rss"),
        ("El Mostrador · País (RSS)", "https://www.elmostrador.cl/noticias/pais/feed/", "rss"),
        ("CIPER (RSS)", "https://www.ciperchile.cl/feed/", "rss"),
        ("Ex-Ante (RSS)", "https://www.ex-ante.cl/feed/", "rss"),
        ("Radio U. de Chile (RSS)", "https://radio.uchile.cl/feed/", "rss"),
    ],
    "politica/mundo": [
        ("BBC News · World (RSS, inglés)", "https://feeds.bbci.co.uk/news/world/rss.xml", "rss"),
        ("DW · América Latina (RSS)", "https://rss.dw.com/xml/rss-sp-al", "rss"),
        ("La Tercera · Mundo (RSS)", "https://www.latercera.com/arc/outboundfeeds/rss/category/mundo/?outputType=xml", "rss"),
        ("BBC Mundo (RSS)", "https://feeds.bbci.co.uk/mundo/rss.xml", "rss"),
        ("France 24 en español (RSS)", "https://www.france24.com/es/rss", "rss"),
        ("El País · Internacional (RSS)", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada", "rss"),
        ("Infobae (RSS)", "https://www.infobae.com/arc/outboundfeeds/rss/", "rss"),
        ("Al Jazeera (RSS, inglés)", "https://www.aljazeera.com/xml/rss/all.xml", "rss"),
    ],
    "emprendimiento": [
        ("El Mostrador · Emprendedor (RSS)", "https://www.elmostrador.cl/categoria/emprendedor/feed/", "rss"),
        ("Ecosistema Startup (RSS)", "https://ecosistemastartup.com/feed/", "rss"),
        ("Emprende Pyme (RSS)", "https://www.emprendepyme.net/feed", "rss"),
        ("Chócale · Emprendimiento (RSS)", "https://chocale.cl/categoria/emprendimiento/feed/", "rss"),
        ("TechCrunch · Venture (RSS)", "https://techcrunch.com/category/venture/feed/", "rss"),
        ("El Dínamo (RSS)", "https://www.eldinamo.cl/feed/", "rss"),
        ("Contxto (RSS)", "https://contxto.com/es/feed/", "rss"),
        ("LatamList (RSS)", "https://latamlist.com/feed/", "rss"),
        ("TechCrunch · Startups (RSS)", "https://techcrunch.com/category/startups/feed/", "rss"),
        ("Start-Up Chile (RSS)", "https://startupchile.org/feed/", "rss"),
    ],
    "tecnologia": [
        ("FayerWayer (RSS)", "https://www.fayerwayer.com/arc/outboundfeeds/rss/?outputType=xml", "rss"),
        ("Wired (RSS, inglés)", "https://www.wired.com/feed/rss", "rss"),
        ("Xataka (RSS)", "https://www.xataka.com/feedburner.xml", "rss"),
        ("Genbeta (RSS)", "https://www.genbeta.com/feedburner.xml", "rss"),
        ("Hipertextual (RSS)", "https://hipertextual.com/feed", "rss"),
        ("TechCrunch (RSS)", "https://techcrunch.com/feed/", "rss"),
        ("The Verge (RSS)", "https://www.theverge.com/rss/index.xml", "rss"),
        ("Ars Technica (RSS)", "https://feeds.arstechnica.com/arstechnica/index", "rss"),
    ],
    "inmobiliario": [
        ("Plataforma Urbana (RSS)", "https://www.plataformaurbana.cl/feed/", "rss"),
        ("Chócale · Vivienda (RSS)", "https://chocale.cl/categoria/vivienda/feed/", "rss"),
        ("Revista Capital · Inmobiliario (RSS)", "https://www.capital.cl/category/inmobiliario/feed/", "rss"),
        ("La Tercera · Pulso (RSS, inmobiliario)", "https://www.latercera.com/arc/outboundfeeds/rss/category/pulso/?outputType=xml", "rss"),
        ("El Mostrador · Mercados (RSS)", "https://www.elmostrador.cl/categoria/mercados/feed/", "rss"),
        ("Diario Financiero (RSS, inmobiliario)", "https://www.df.cl/noticias/site/list/port/rss.xml", "rss"),
    ],
    "deportes": [
        ("ESPN · Golf (RSS)", "https://www.espn.com/espn/rss/golf/news", "rss"),
        ("ESPN · Tenis (RSS)", "https://www.espn.com/espn/rss/tennis/news", "rss"),
        ("ESPN · Fórmula 1 (RSS)", "https://www.espn.com/espn/rss/f1/news", "rss"),
        ("ESPN · NBA (RSS)", "https://www.espn.com/espn/rss/nba/news", "rss"),
        # 14-11-2026 (informe del 14-11: la NBA salió con 2 notas porque ESPN solo traía previas): NBA en español, con fecha (sonda: al día)
        ("AS · NBA en español (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/baloncesto/subsection/nba/", "rss"),
        # 08-12-2026 · Regla 176 (Germán: «En Deportes mostrar varias disciplinas»): casi todo lo que no es fútbol llegaba en inglés y no
        # se publica. Más secciones de AS en español, con el mismo formato de feeds.as.com que ya usamos (fútbol, F1 y NBA).
        ("AS · Tenis (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/tenis/portada/", "rss"),
        ("AS · Baloncesto (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/baloncesto/portada/", "rss"),
        ("AS · Motor (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/motor/portada/", "rss"),
        ("AS · Ciclismo (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/ciclismo/portada/", "rss"),
        ("AS · Más deporte (RSS)", "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/masdeporte/portada/", "rss"),
        ("La Tercera · El Deportivo (RSS)", "https://www.latercera.com/arc/outboundfeeds/rss/category/el-deportivo/?outputType=xml", "rss"),
        ("BBC Sport · Fútbol (RSS, inglés)", "https://feeds.bbci.co.uk/sport/football/rss.xml", "rss"),
        ("Golf Digest (RSS, inglés)", "https://www.golfdigest.com/feed/rss", "rss"),
        ("ESPN · Tenis ATP (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/tennis/atp/news", "json"),
        ("ESPN · Tenis WTA (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/tennis/wta/news", "json"),
        ("ESPN · Fórmula 1 (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/racing/f1/news", "json"),
        ("ESPN · NBA (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news", "json"),
        # 13-11-2026: tercera disciplina de «Otros deportes» con tabla (NFL y NHL en temporada)
        ("ESPN · NFL (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news", "json"),
        ("ESPN · NHL (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/news", "json"),
        ("ESPN · Golf PGA (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/golf/pga/news", "json"),
        ("ESPN · Fútbol chileno (noticias con fecha)", "https://site.api.espn.com/apis/site/v2/sports/soccer/chi.1/news", "json"),
        ("BBC Sport · Golf (RSS, inglés)", "https://feeds.bbci.co.uk/sport/golf/rss.xml", "rss"),
        ("BBC Sport · Tenis (RSS, inglés)", "https://feeds.bbci.co.uk/sport/tennis/rss.xml", "rss"),
        ("BBC Sport · Fórmula 1 (RSS, inglés)", "https://feeds.bbci.co.uk/sport/formula1/rss.xml", "rss"),
    ],
    "ciencia": [
        ("ScienceDaily · Ciencia (RSS)", "https://www.sciencedaily.com/rss/top/science.xml", "rss"),
        ("ScienceDaily · Salud y medicina (RSS)", "https://www.sciencedaily.com/rss/top/health.xml", "rss"),
        ("phys.org · Biología (RSS)", "https://phys.org/rss-feed/biology-news/", "rss"),
        ("Medical Xpress (RSS)", "https://medicalxpress.com/rss-feed/", "rss"),
        ("NIH News (RSS)", "https://www.nih.gov/news-releases/feed.xml", "rss"),
        ("SINC · Ciencia (RSS)", "https://www.agenciasinc.es/var/ezwebin_site/storage/rss/rss_portada.xml", "rss"),
        ("New Scientist (RSS)", "https://www.newscientist.com/feed/home/", "rss"),
        ("MIT Technology Review (RSS)", "https://www.technologyreview.com/feed/", "rss"),
    ],
    "astronomia": [
        ("NASA · Noticias (RSS)", "https://www.nasa.gov/news-release/feed/", "rss"),
        ("ESA · Noticias (RSS)", "https://www.esa.int/rssfeed/Our_Activities/Space_Science", "rss"),
        ("ESO · Comunicados (RSS)", "https://www.eso.org/public/news/feed/", "rss"),
        ("NOIRLab (RSS)", "https://noirlab.edu/public/news/feed/", "rss"),
        ("Space.com (RSS)", "https://www.space.com/feeds/all", "rss"),
        ("SpaceNews (RSS)", "https://spacenews.com/feed/", "rss"),
        ("Sky & Telescope (RSS)", "https://skyandtelescope.org/feed/", "rss"),
        ("phys.org · Espacio (RSS)", "https://phys.org/rss-feed/space-news/", "rss"),
    ],
}

def _bing(q):
    return "https://www.bing.com/news/search?q=" + quote(q) + "&format=rss&cc=CL&setlang=es"


INMO = "rss|inmobiliari|vivienda|arriendo|hipotecari|construcción de viviendas|permisos de edificación|subsidio habitacional|departamentos en|venta de departamentos|minvu|cchc|plusvalía|bienes raíces|vacancia"
FEEDS_EXTRA = {   # 01-11-2026 (Germán: «al menos 3 fuentes y más formas de conectarse»): Bing Noticias (enlace directo al medio)
    # y más diarios con RSS propio. Cada dirección pasa por el robots.txt de su sitio: la que no lo permita queda anotada en robots.json.
    "economia/chile": [("Bing Noticias · Economía Chile", _bing("economía Chile"), "rss"),
                       ("Bing Noticias · IPSA y Bolsa de Santiago", _bing("IPSA Bolsa de Santiago"), "rss"),
                       ("Ex-Ante (RSS)", "https://www.ex-ante.cl/feed/", "rss"),
                       ("CNN Chile (RSS)", "https://www.cnnchile.com/feed/", "rss")],
    "economia/mundo": [("Bing Noticias · Economía mundial", _bing("economía mundial mercados"), "rss")],
    "politica/chile": [("Bing Noticias · Política Chile", _bing("política Chile Gobierno Congreso"), "rss"),
                       ("Radio Universidad de Chile (RSS)", "https://radio.uchile.cl/feed/", "rss"),
                       ("El Líbero (RSS)", "https://ellibero.cl/feed/", "rss"),
                       ("Ex-Ante (RSS)", "https://www.ex-ante.cl/feed/", "rss"),
                       ("CNN Chile (RSS)", "https://www.cnnchile.com/feed/", "rss")],
    "politica/mundo": [("Bing Noticias · Internacional", _bing("internacional noticias mundo"), "rss"),
                       # 03-11-2026 (informe de la tarea: Sudán solo con Al Jazeera): más fuentes para los conflictos de África
                       ("Bing Noticias · Sudán", _bing("Sudán guerra El Fasher RSF"), "rss"),
                       ("Bing Noticias · Conflictos en África", _bing("conflicto armado África Sahel Congo"), "rss"),
                       ("Noticias ONU · África (RSS)", "https://news.un.org/feed/subscribe/es/news/region/africa/feed/rss.xml", "rss"),
                       ("France 24 · África (RSS)", "https://www.france24.com/es/%C3%A1frica/rss", "rss"),
                       ("Sudan Tribune (RSS, inglés)", "https://sudantribune.com/feed/", "rss"),
                       ("Europa Press · Internacional (RSS)", "https://www.europapress.es/rss/rss.aspx?ch=00069", "rss"),
                       # 08-11-2026: Gaza, Ucrania e Irán también con varias fuentes cada día
                       ("Noticias ONU · Oriente Medio (RSS)", "https://news.un.org/feed/subscribe/es/news/region/middle-east/feed/rss.xml", "rss"),
                       ("Noticias ONU · Europa (RSS)", "https://news.un.org/feed/subscribe/es/news/region/europe/feed/rss.xml", "rss")],
    "inmobiliario": [  # 13-11-2026 (control: «Inmobiliario quedó con 2 notas»; Google Noticias prohíbe la lectura automática)
                     ("La Tercera (RSS general, filtrado: vivienda e inmobiliario)", "https://www.latercera.com/arc/outboundfeeds/rss/?outputType=xml", INMO),
                     ("BioBioChile (RSS general, filtrado: vivienda e inmobiliario)", "https://www.biobiochile.cl/static/feed-rss", INMO),
                     ("Ex-Ante (RSS, filtrado: vivienda e inmobiliario)", "https://www.ex-ante.cl/feed/", INMO),
                     ("Bing Noticias · Arriendos", _bing("arriendo departamentos Chile"), "rss"),
                     ("Bing Noticias · Permisos de edificación", _bing("permisos de edificación INE Chile"), "rss"),
                     ("Bing Noticias · Cámara Chilena de la Construcción", _bing("Cámara Chilena de la Construcción viviendas"), "rss"),
                     ("Bing Noticias · Subsidio habitacional", _bing("subsidio habitacional Minvu"), "rss"),
                     ("Bing Noticias · Oficinas y vacancia", _bing("oficinas vacancia Santiago arriendo comercial"), "rss"),
                     ("Bing Noticias · Mercado inmobiliario", _bing("mercado inmobiliario Chile"), "rss"),
                     ("Bing Noticias · Vivienda y CChC", _bing("viviendas Chile CChC"), "rss"),
                     ("Bing Noticias · Créditos hipotecarios", _bing("crédito hipotecario Chile"), "rss")],
    "emprendimiento": [("Bing Noticias · Emprendimiento Chile", _bing("emprendimiento Chile"), "rss"),
                       ("Bing Noticias · Startups Chile", _bing("startup Chile inversión"), "rss"),
                       ("Bing Noticias · Pymes y Corfo", _bing("pymes Corfo Chile"), "rss"),
                       ("Start-Up Chile (RSS)", "https://startupchile.org/feed/", "rss")],
    "tecnologia": [("Bing Noticias · Tecnología", _bing("tecnología inteligencia artificial"), "rss")],
    "deportes": [("Bing Noticias · Fútbol chileno", _bing("fútbol chileno Liga de Primera"), "rss"),
                 ("Bing Noticias · Tenis chileno", _bing("tenis chileno ATP"), "rss"),
                 ("Bing Noticias · Golf", _bing("golf PGA Tour"), "rss"),
                 ("Bing Noticias · Equitación", _bing("equitación salto Chile"), "rss"),
                 # 13-11-2026 (control: «equitación con 2 notas»): más fuentes directas de salto ecuestre
                 ("Jumper News (RSS, salto ecuestre latinoamericano)", "https://jumpernews.com/category/news/feed/", "rss"),
                 ("World of Showjumping (RSS)", "https://www.worldofshowjumping.com/documents.rdf?idz=32&cid=9664", "rss"),
                 ("The Plaid Horse (RSS)", "https://www.theplaidhorse.com/feed/", "rss"),
                 ("Bing Noticias · Global Champions Tour", _bing("Longines Global Champions Tour salto"), "rss"),
                 ("Bing Noticias · Copa de Naciones ecuestre", _bing("Copa de Naciones salto ecuestre FEI"), "rss"),
                 # 08-11-2026 (equitación con 2 de 3 notas; NBA con 1): más búsquedas de noticias
                 ("Bing Noticias · Equitación internacional", _bing("salto ecuestre FEI Longines Global Champions"), "rss"),
                 ("Bing Noticias · Hípica y polo Chile", _bing("Federación Ecuestre de Chile concurso salto Club Hípico"), "rss"),
                 # 08-11-2026: fuentes directas de equitación (Google Noticias prohíbe la lectura automática en su robots.txt; Bing Noticias
                 # la permite en /news/search: 14-11-2026, sus 38 direcciones respondían desde el 08-11)
                 ("FEI · Federación Ecuestre Internacional (RSS, inglés)", "https://inside.fei.org/rss.xml", "rss"),
                 ("Ecuestre.es · Revista Ecuestre (RSS)", "https://www.ecuestre.es/feed/", "rss"),
                 ("Bing Noticias · NBA", _bing("NBA resultados partido"), "rss"),
                 # 03-11-2026 (informe de la tarea: rugby con solo 2 notas)
                 ("BBC Sport · Rugby (RSS, inglés)", "https://feeds.bbci.co.uk/sport/rugby-union/rss.xml", "rss"),
                 ("Bing Noticias · Rugby Chile", _bing("rugby Chile Cóndores"), "rss"),
                 ("Bing Noticias · Rugby internacional", _bing("rugby test match Pumas All Blacks Springboks"), "rss")],
    "ciencia": [("Bing Noticias · Avances médicos", _bing("avance científico medicina estudio"), "rss")],
    "astronomia": [("Bing Noticias · Astronomía", _bing("astronomía telescopio Chile"), "rss")],
}


def redes(ruta="redes.json"):
    """Cuentas OFICIALES de redes sociales que Germán elija (archivo redes.json del repositorio), leídas por su RSS público:
    YouTube (canal), Bluesky (perfil) y Mastodon (perfil o etiqueta). Sin cuentas, sin claves y sin saltarse nada."""
    try:
        R = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for x in R.get("youtube") or []:
        if isinstance(x, dict) and re.fullmatch(r"UC[A-Za-z0-9_-]{22}", str(x.get("channel_id") or "")):
            out.setdefault(x.get("seccion") or "politica/chile", []).append(
                (f"YouTube · {x.get('nombre') or x['channel_id']}", f"https://www.youtube.com/feeds/videos.xml?channel_id={x['channel_id']}", "rss"))
    for x in R.get("bluesky") or []:
        if isinstance(x, dict) and re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", str(x.get("handle") or "")):
            out.setdefault(x.get("seccion") or "politica/chile", []).append(
                (f"Bluesky · {x.get('nombre') or x['handle']}", f"https://bsky.app/profile/{x['handle']}/rss", "rss"))
    for x in R.get("mastodon") or []:
        if isinstance(x, dict) and re.match(r"^https://[^\s]+\.rss$", str(x.get("rss") or "")):
            out.setdefault(x.get("seccion") or "politica/chile", []).append((f"Mastodon · {x.get('nombre') or x['rss']}", x["rss"], "rss"))
    return out


# 14-11-2026 (auditoría): las 54 búsquedas de Bing Noticias del radar de la Skill (assets/fuentes-noticias.json, antes de Google
# Noticias) se leen aquí con la MISMA dirección, así la tarea no tiene que pedirlas con web_fetch (fuentes.py plan salta lo que GitHub
# ya leyó). Solo las lee «Datos oficiales» (pulso.py usa radar=False para no multiplicar los pedidos a Bing).
FEEDS_RADAR = {
    "economia/chile": [
        ("Bing Noticias · Economía Chile", _bing("economía Chile"), "rss"),
        ("Bing Noticias · Bolsa de Santiago", _bing("IPSA OR \"Bolsa de Santiago\""), "rss"),
        ("Bing Noticias · Cobre y minería", _bing("cobre OR Codelco OR minería Chile"), "rss"),
        ("Bing Noticias · Empresas Chile", _bing("empresas Chile (utilidades OR inversión OR exportaciones)"), "rss"),
        ("Bing Noticias · Hacienda y presupuesto", _bing("Hacienda OR presupuesto OR \"Banco Central\" Chile"), "rss"),
        ("Bing Noticias · Banco Central / IPC / dólar", _bing("(\"Banco Central\" OR IPC OR dólar OR IMACEC) Chile"), "rss"),
        ("Bing Noticias · Inversiones y proyectos en Chile", _bing("inversión proyecto Chile \"millones de dólares\""), "rss"),
    ],
    "economia/mundo": [
        ("Bing Noticias · Economía mundial", _bing("economía mundial OR Fed OR mercados"), "rss"),
        ("Bing Noticias · Europa economía", _bing("BCE OR eurozona economía"), "rss"),
        ("Bing Noticias · Petróleo", _bing("petróleo OR Brent OR OPEP"), "rss"),
        ("Bing Noticias · China y comercio", _bing("China economía OR aranceles"), "rss"),
        ("Bing Noticias · Reserva Federal", _bing("\"Reserva Federal\" OR Wall Street"), "rss"),
        ("Bing Noticias · Economía Estados Unidos", _bing("economía \"Estados Unidos\" (inflación OR empleo OR PIB)"), "rss"),
        ("Bing Noticias · FMI y Banco Mundial", _bing("(FMI OR \"Banco Mundial\" OR OCDE) economía"), "rss"),
        ("Bing Noticias · Economía América Latina", _bing("economía (Argentina OR Brasil OR México OR Perú OR Colombia)"), "rss"),
        ("Bing Noticias · Bolsas y mercados mundiales", _bing("(bolsas OR \"Wall Street\" OR mercados) cierre"), "rss"),
        ("Bing Noticias · Comercio internacional", _bing("(comercio internacional OR exportaciones OR aranceles) economía mundial"), "rss"),
    ],
    "politica/chile": [
        ("Bing Noticias · Política Chile", _bing("política Chile (gobierno OR Congreso OR Senado OR Cámara)"), "rss"),
    ],
    "politica/mundo": [
        ("Bing Noticias · Internacional", _bing("internacional"), "rss"),
        ("Bing Noticias · Medio Oriente", _bing("Israel OR Gaza OR Irán"), "rss"),
        ("Bing Noticias · Europa", _bing("Unión Europea OR Europa gobierno"), "rss"),
        ("Bing Noticias · América Latina", _bing("América Latina gobierno OR elecciones"), "rss"),
        ("Bing Noticias · Mundo (EE. UU.)", _bing("Estados Unidos Casa Blanca"), "rss"),
    ],
    "emprendimiento": [
        ("Bing Noticias · Emprendimiento Chile", _bing("(emprendimiento OR startup OR \"capital de riesgo\") Chile"), "rss"),
        ("Bing Noticias · Innovación pymes", _bing("pymes innovación Chile"), "rss"),
        ("Bing Noticias · Fintech Chile", _bing("fintech Chile"), "rss"),
        ("Bing Noticias · Corfo", _bing("Corfo emprendimiento OR startups"), "rss"),
        ("Bing Noticias · Startups Latinoamérica", _bing("startup Latinoamérica ronda inversión"), "rss"),
        ("Bing Noticias · Startups Chile (semana)", _bing("startups Chile"), "rss"),
        ("Bing Noticias · Rondas de inversión Latinoamérica", _bing("(\"ronda de inversión\" OR \"levantó\" OR \"serie A\") startup Latinoamérica"), "rss"),
        ("Bing Noticias · Emprendedores Chile", _bing("emprendedores Chile"), "rss"),
        ("Bing Noticias · Capital de riesgo Latinoamérica", _bing("(\"capital de riesgo\" OR \"venture capital\") Latinoamérica"), "rss"),
        ("Bing Noticias · Innovación y empresas Chile", _bing("innovación empresas Chile (Corfo OR ANID OR \"Start-Up Chile\")"), "rss"),
    ],
    "tecnologia": [
        ("Bing Noticias · Tecnología", _bing("tecnología (IA OR chips OR Apple OR Google OR Microsoft OR Nvidia)"), "rss"),
        ("Bing Noticias · Inteligencia artificial", _bing("\"inteligencia artificial\" (OpenAI OR Anthropic OR Google OR Meta OR Nvidia)"), "rss"),
        ("Bing Noticias · Ciberseguridad", _bing("ciberseguridad OR hackeo OR ciberataque"), "rss"),
        ("Bing Noticias · Tecnología en Chile", _bing("tecnología Chile (startup OR innovación OR digital)"), "rss"),
    ],
    "inmobiliario": [
        ("Bing Noticias · Inmobiliario Chile", _bing("(inmobiliario OR viviendas OR \"crédito hipotecario\") Chile"), "rss"),
        ("Bing Noticias · Construcción", _bing("construcción CChC OR inmobiliarias Chile"), "rss"),
        ("Bing Noticias · Tasas hipotecarias", _bing("\"tasa hipotecaria\" OR \"créditos hipotecarios\" Chile"), "rss"),
        ("Bing Noticias · Permisos y viviendas", _bing("\"permisos de edificación\" OR \"venta de viviendas\" Chile"), "rss"),
    ],
    "deportes": [
        ("Bing Noticias · Deportes Chile", _bing("deportes Chile"), "rss"),
        ("Bing Noticias · Golf", _bing("golf (Niemann OR Pereira OR PGA)"), "rss"),
        ("Bing Noticias · Fútbol chileno", _bing("\"Liga de Primera\" OR \"Colo-Colo\" OR \"Universidad de Chile\""), "rss"),
        ("Bing Noticias · Equitación", _bing("equitación OR ecuestre OR \"salto ecuestre\""), "rss"),
        ("Bing Noticias · Tenis chileno", _bing("tenis (Tabilo OR Jarry OR Garin OR Barrios)"), "rss"),
        ("Bing Noticias · Fórmula 1", _bing("\"Fórmula 1\""), "rss"),
        ("Bing Noticias · NBA", _bing("NBA"), "rss"),
        ("Bing Noticias · Equitación en Chile (Sudamericano, Federación Ecuestre)", _bing("\"Federación Ecuestre de Chile\" OR \"Sudamericano de Salto\" OR \"salto ecuestre\" Chile"), "rss"),
        ("Bing Noticias · Fórmula 1 (Gran Premio)", _bing("\"Gran Premio\" (F1 OR \"Fórmula 1\")"), "rss"),
        ("Bing Noticias · Fórmula 1 pilotos", _bing("(Colapinto OR Verstappen OR Antonelli OR Norris OR Piastri OR Leclerc) Fórmula 1"), "rss"),
        ("Bing Noticias · NBA resultados", _bing("NBA (resultados OR triunfo OR derrota OR puntos)"), "rss"),
        ("Bing Noticias · NBA figuras", _bing("NBA (LeBron OR Curry OR Doncic OR Jokic OR Antetokounmpo OR Wembanyama)"), "rss"),
        ("Bing Noticias · Rally y automovilismo Chile", _bing("(rally OR RallyMobil OR WRC OR automovilismo) Chile"), "rss"),
    ],
}


DIRECTORIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "fuentes-directorio.json")


def directorio(ruta=None):
    """15-11-2026 (Germán: «centenares de nuevas fuentes ... siempre sitios habilitados»): fuentes que herramientas/verificar_fuentes.py
    comprobó desde GitHub (robots.txt, RSS válido, notas recientes). Sin archivo o con uno roto: {} (nunca bota la corrida)."""
    try:
        j = json.load(open(ruta or DIRECTORIO, encoding="utf-8"))
        return {sec: [tuple(x[:3]) for x in L if isinstance(x, list) and len(x) >= 3 and str(x[1]).startswith(("https://", "http://"))]
                for sec, L in (j.get("secciones") or {}).items() if isinstance(L, list)}
    except (OSError, ValueError, AttributeError):
        return {}


def todas_las_fuentes(ruta_redes="redes.json", radar=True, ruta_directorio=None):
    """FEEDS + FEEDS_EXTRA + redes.json (+ FEEDS_RADAR si radar=True) + el directorio verificado, sin repetir una dirección dentro
    de la misma sección."""
    out = {k: list(v) for k, v in FEEDS.items()}
    for extra in (FEEDS_EXTRA, redes(ruta_redes)) + ((FEEDS_RADAR,) if radar else ()) + (directorio(ruta_directorio),):
        for sec, L in extra.items():
            vistas = {u for _, u, _ in out.setdefault(sec, [])}
            out[sec] += [x for x in L if x[1] not in vistas]
    return out


VENTANA_H = { "perspectivas": 168,   # 14-11-2026: megaproyectos de los últimos 7 días
   "ciencia": 240, "astronomia": 240, "emprendimiento": 120, "inmobiliario": 120,
   # 15-11-2026: secciones nuevas del directorio de fuentes (titulares-<sección>.json para la tarea)
   "industrias": 120, "entretenimiento": 168, "chilenos-mundo": 240}   # el resto (también «conflictos»): 72 horas
TOPE_SECCION = 90
# 13-11-2026 (Germán: equitación 2/3): en «deportes» el fútbol llenaba el tope y la equitación (que publica menos) quedaba fuera.
# Cada disciplina con reserva tiene su propia ventana y un mínimo de cupos dentro del tope.
RESERVA = {"deportes": [(re.compile(r"equitaci|ecuestre|salto ecuestre|show ?jumping|jumper|horse|\bFEI\b|Global Champions|"
                                    r"Copa de Naciones|Nations Cup|Club H[íi]pico|polo\b", re.I), 10, 240),
                        (re.compile(r"\bNFL\b|\bNHL\b", re.I), 6, 72)],
           # 18-11-2026 (revisión de conflictos: Sudán salió el 16, el 17 y el 18-11 con solo 2 notas). En «politica/mundo» las 90 notas
           # más nuevas eran casi todas de Infobae, y las de Sudán (Bing Noticias · Sudán, France 24 · África: 12 y 30 leídas el 18-11)
           # quedaban fuera aunque fueran de las últimas 72 h. Sudán tiene ahora su cupo dentro del tope; Sudán del Sur no entra en él.
           "politica/mundo": [(re.compile(r"(?<!south )\bsud[áa]n(?!\s+del\s+sur)|darfur|el fasher|jartum|khartoum|kordof[áa]n|"
                                          r"fuerzas de apoyo r[áa]pido|rapid support forces", re.I), 8, 72)]}
FILTRO = {   # 01-11-2026: en secciones temáticas, de un diario general solo entran las notas del tema
    # 13-11-2026: «departament», «construcci», «propiedad» y «urban» dejaban pasar el Departamento de Estado, antenas y autos robados
    "inmobiliario": re.compile(r"inmobiliari|vivienda|(?<!el )(?<!del )departamentos? (?:en venta|en arriendo|nuevos|usados|se (?:vende|arrienda|renta))|venta de departamentos|arriendo|"
                               r"hipotecari|CChC|C[áa]mara Chilena de la Construcci|sector construcci|construcci[óo]n de viviendas|"
                               r"subsidio habitacional|subsidio DS|\bDS ?(?:1|19|49)\b|DFL ?2|contribuciones|permisos de edificaci|"
                               r"Minvu|plusval|oficinas (?:premium|clase)|vacancia|suelo urbano|plan regulador|bienes ra[íi]ces|"
                               r"corredora? de propiedades|precio de (?:las )?propiedades|ordenanza general de urbanismo|loteo|condominio", re.I),
    "emprendimiento": re.compile(r"emprend|startup|pyme|Corfo|capital de riesgo|venture|fintech|ronda de inversi|financiamiento|"
                                 r"unicornio|aceleradora|incubadora|innovaci", re.I)}
_ROBOTS = {}
_SIN_ROBOTS = set()   # sitios cuyo robots.txt no respondió (no se leen: no se sabe si lo permiten)


AGENTE_ROBOTS = "cofradenews"
ROBOTS_VISTOS = {}   # sitio → {"estado", "reglas"}: queda en datos/robots.json para revisar qué permite cada sitio


class Robots:
    """robots.txt según el estándar RFC 9309 (01-11-2026): manda la regla más larga que calce y, si empatan, «Allow»; entiende «*» y
    «$»; un grupo con nuestro nombre manda sobre «*». El 31-10 Google News (/rss/search) y la API de ESPN prohibían la lectura
    automática en su robots.txt: no se leen, y cada sección tiene ahora al menos 6 fuentes directas de los medios."""

    def __init__(self, texto=None, todo=None):
        self.todo, self.reglas = todo, []
        if texto is not None:
            self.reglas = self._grupo(texto)

    @staticmethod
    def _grupo(texto):
        grupos, agentes, reglas, en_reglas = [], [], [], False
        for linea in str(texto).splitlines():
            linea = linea.split("#", 1)[0].strip()
            if ":" not in linea:
                continue
            k, v = (x.strip() for x in linea.split(":", 1))
            k = k.lower()
            if k == "user-agent":
                if en_reglas:
                    grupos.append((agentes, reglas))
                    agentes, reglas, en_reglas = [], [], False
                agentes.append(v.lower())
            elif k in ("allow", "disallow") and agentes:
                en_reglas = True
                if v or k == "allow":
                    reglas.append((k == "allow", v))
        if agentes:
            grupos.append((agentes, reglas))
        propios = [r for a, r in grupos if any(x != "*" and x and AGENTE_ROBOTS.startswith(x) for x in a)]
        elegidos = propios or [r for a, r in grupos if "*" in a]
        return [x for r in elegidos for x in r if x[1]]

    @staticmethod
    def _calza(patron, ruta):
        fin = patron.endswith("$")
        rx = "".join(".*" if c == "*" else re.escape(c) for c in (patron[:-1] if fin else patron))
        return re.match(rx + ("$" if fin else ""), ruta) is not None

    def permite(self, url):
        if self.todo is not None:
            return self.todo
        u = urlsplit(url)
        ruta = (u.path or "/") + (("?" + u.query) if u.query else "")
        if ruta == "/robots.txt":
            return True
        mejor = None
        for permitir, patron in self.reglas:
            if self._calza(patron, ruta):
                largo = len(patron)
                if mejor is None or largo > mejor[0] or (largo == mejor[0] and permitir):
                    mejor = (largo, permitir)
        return True if mejor is None else mejor[1]


# ---------- 08-11-2026 · oleaje de toda la costa (Open-Meteo Marine, gratis, sin clave) ----------
PUERTOS_OLEAJE = (("arica", -18.4694, -70.3247), ("iquique", -20.2161, -70.16), ("tocopilla", -22.0872, -70.1997),
                  ("mejillones", -23.0975, -70.4478), ("antofagasta", -23.6436, -70.4075), ("taltal", -25.4014, -70.4828),
                  ("chanaral", -26.3397, -70.6231), ("caldera", -27.0722, -70.8603), ("huasco", -28.4631, -71.2194),
                  ("coquimbo", -29.9342, -71.3428), ("los-vilos", -31.9089, -71.5108), ("quintero", -32.7806, -71.5358),
                  ("valparaiso", -33.0347, -71.6231), ("san-antonio", -33.5881, -71.6244), ("pichilemu", -34.3861, -72.0231),
                  ("constitucion", -35.3183, -72.4286), ("talcahuano", -36.7361, -73.1625), ("coronel", -37.0383, -73.1481),
                  ("lebu", -37.6031, -73.6575), ("corral", -39.8881, -73.4317), ("puerto-montt", -41.4808, -72.9525),
                  ("ancud", -41.8494, -73.8231), ("castro", -42.4828, -73.7581), ("quellon", -43.1219, -73.6194),
                  ("puerto-chacabuco", -45.4694, -72.8197), ("puerto-natales", -51.7328, -72.5147), ("punta-arenas", -53.1625, -70.8525),
                  ("puerto-williams", -54.9325, -67.6067), ("rapa-nui", -27.1492, -109.4344), ("juan-fernandez", -33.6306, -78.8064))
# 08-11-2026: marine-api.open-meteo.com publica «Disallow: /» en su robots.txt: no se usa (ver oleaje_costa).


ERDDAP_OLAS = "https://upwell.pfeg.noaa.gov/erddap/griddap/NWW3_Global_Best.json"


def _olas_punto(estado, slug, lat, lon, t1, t2):
    """WaveWatch III (NOAA) en la celda de mar más cercana al puerto, hacia el oeste (la grilla es de 0,5°: la celda del puerto
    puede caer en tierra). → [(hora_utc, ola_m, periodo_s, direccion)]"""
    la = round(lat * 2) / 2
    lo = (lon % 360)
    lo1, lo2 = (round(lo * 2) / 2) - 1.0, round(lo * 2) / 2
    rango = f"[({t1}):3:({t2})][(0.0)][({la})][({lo1}):({lo2})]"
    url = ERDDAP_OLAS + "?" + ",".join(v + rango for v in ("Thgt", "Tper", "Tdir"))
    j = pedir(url, estado, f"oleaje_{slug}", espera=(0, 15), limite=60) or {}
    tabla = j.get("table") or {}
    cols, filas = tabla.get("columnNames") or [], tabla.get("rows") or []
    if not cols or not filas:
        return []
    ix = {c: k for k, c in enumerate(cols)}
    mejor = {}   # hora → (longitud, ola, per, dir): la celda de mar más al este (más cerca de la costa)
    for r in filas:
        h, lon_r = r[ix["time"]], r[ix["longitude"]]
        ola = r[ix["Thgt"]]
        if not isinstance(ola, (int, float)) or ola != ola:   # NaN: tierra
            continue
        if h not in mejor or lon_r > mejor[h][0]:
            mejor[h] = (lon_r, ola, r[ix["Tper"]], r[ix["Tdir"]])
    return [(h, v[1], v[2], v[3]) for h, v in sorted(mejor.items())]


def oleaje_costa(estado, dias=6):
    """Ola máxima del día, su período y dirección en los 30 puertos (los mismos de assets/puertos-costa.json de la Skill).
    08-11-2026: Open-Meteo marino tiene «Disallow: /» en su robots.txt (no se lee); se usa el modelo WaveWatch III de NOAA
    (dominio público de EE.UU.) por su servidor ERDDAP, que sí lo permite.
    → {"fuente", "url", "generado", "puertos": {slug: [{fecha, ola_max_m, periodo_s, direccion_grados}]}} o None."""
    if not robots_permite(ERDDAP_OLAS, estado):
        estado["oleaje"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": ERDDAP_OLAS, "error": "robots.txt no lo permite"}
        return None
    from zoneinfo import ZoneInfo
    cl = ZoneInfo("America/Santiago")
    t0 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=3)
    t1, t2 = t0.strftime("%Y-%m-%dT%H:00:00Z"), (t0 + dt.timedelta(days=dias)).strftime("%Y-%m-%dT%H:00:00Z")
    out, fallas = {}, 0
    for slug, lat, lon in PUERTOS_OLEAJE:
        if fallas >= 4:   # el servidor no responde: no insistir con los 30 puertos
            break
        try:
            serie = _olas_punto(estado, slug, lat, lon, t1, t2)
        except Exception:   # noqa: BLE001
            serie = []
        if not serie:
            fallas += 1
            continue
        dia = {}
        for h, ola, per, dire in serie:
            try:
                f = dt.datetime.fromisoformat(str(h).replace("Z", "+00:00")).astimezone(cl).date().isoformat()
            except ValueError:
                continue
            if f not in dia or ola > dia[f][0]:
                dia[f] = (ola, per, dire)
        filas = [{"fecha": f, "ola_max_m": round(v[0], 1),
                  "periodo_s": round(v[1], 1) if isinstance(v[1], (int, float)) and v[1] == v[1] else None,
                  "direccion_grados": round(v[2]) if isinstance(v[2], (int, float)) and v[2] == v[2] else None}
                 for f, v in sorted(dia.items())]
        if filas:
            out[slug] = filas
        time.sleep(0.4)   # cortesía con el servidor público
    estado["oleaje"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": ERDDAP_OLAS, "n": len(out),
                        "error": "" if out else "sin datos"}
    if not out:
        return None
    return {"fuente": "NOAA, modelo WaveWatch III (ola significativa máxima del día)",
            "url": "https://upwell.pfeg.noaa.gov/erddap/griddap/NWW3_Global_Best.html",
            "generado": ahora().isoformat(timespec="minutes"), "puertos": out}


# ---------- 08-11-2026 · efeméride naval del día (Armada de Chile) ----------
MESES_ES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def efemeride_naval(estado, hoy, salida):
    """Lee el índice del mes de las efemérides navales de la Armada, busca la(s) del día y guarda su texto en paginas/armada-efemeride-*.txt.
    → {"fecha", "listas": [{url, titulo, archivo}]} o None."""
    mes = MESES_ES[hoy.month - 1]
    base = f"https://www.armada.cl/tradicion-e-historia/efemerides-navales/{mes}"
    if not robots_permite(base, estado):
        return None
    # 08-11-2026: el índice del mes da 404; primero las direcciones conocidas del día (scripts/armada-efemerides.json, copiado de la
    # Skill) y, si no hay, el índice del mes (por si la Armada lo repone).
    try:
        idx = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "armada-efemerides.json"), encoding="utf-8")).get("urls") or {}
    except (OSError, ValueError):
        idx = {}
    candidatos = [(u, "") for u in (idx.get(f"{hoy.month:02d}-{hoy.day:02d}") or [])]
    if not candidatos:
        h = pedir(base, estado, "efemeride_naval_indice", como="text", espera=(0, 10), limite=40) or ""
        patron = re.compile(rf'href="([^"]*/efemerides-navales/{mes}/{hoy.day}-de-{mes}[^"]*)"[^>]*>(.*?)</a>', re.I | re.S)
        candidatos = [(m.group(1) if m.group(1).startswith("http") else "https://www.armada.cl" + m.group(1), m.group(2)) for m in patron.finditer(h)]
    out, vistos = [], set()
    os.makedirs(os.path.join(salida, "paginas"), exist_ok=True)
    for u, tit in candidatos:
        if u in vistos or len(out) >= 3:
            continue
        vistos.add(u)
        t = pedir(u, estado, "efemeride_naval", como="text", espera=(0, 10), limite=40)
        texto = html_a_texto(t or "")
        if len(texto) < 200:
            continue
        nombre = f"armada-efemeride-{len(out) + 1}.txt"
        _gz(os.path.join(salida, "paginas", nombre + ".gz"), texto)
        if not tit:
            m_t = re.search(r"<title>(.*?)</title>", t or "", re.I | re.S)
            tit = m_t.group(1) if m_t else u.rsplit("/", 1)[-1].replace("-", " ")
        out.append({"url": u, "titulo": re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", tit))).strip()[:160], "archivo": nombre})
    return {"fecha": hoy.isoformat(), "listas": out} if out else None


# ---------- 08-11-2026 · indicadores oficiales de los conflictos (mínimo 2 por conflicto, con fuente y fecha) ----------
def _unhcr(estado, iso3):
    # 08-11-2026: sin coa_all (que lista UN país de asilo por fila: salía «4.959 refugiados» de Ucrania). Sin él, ACNUR entrega el
    # total del país de origen por año; igual se suman las filas de cada año por si vinieran separadas.
    url = f"https://api.unhcr.org/population/v1/population/?limit=100&yearFrom=2022&yearTo={ahora().year}&coo={iso3}"
    if not robots_permite(url, estado):
        return []
    j = pedir(url, estado, f"unhcr_{iso3}", espera=(0, 20), limite=40) or {}
    num = lambda v: int(str(v).replace(",", "").strip()) if str(v or "").replace(",", "").strip().isdigit() else None   # noqa: E731
    por_ano = {}
    for it in (j.get("items") or []):
        if isinstance(it, dict) and str(it.get("year") or "").isdigit():
            acc = por_ano.setdefault(int(it["year"]), {"refugees": 0, "idps": 0})
            for k in acc:
                acc[k] += num(it.get(k)) or 0
    if not por_ano:
        return []
    y = max(por_ano)
    x = por_ano[y]
    fecha = f"{y}-12-31" if y < ahora().year else f"{y}-06-30"
    out = []
    if num(x.get("refugees")):
        out.append({"nombre": "Refugiados fuera del país (ACNUR)", "valor": num(x.get("refugees")), "unidad": "personas",
                    "fuente": "ACNUR (Agencia de la ONU para los Refugiados)", "url": "https://www.unhcr.org/refugee-statistics/", "fecha": fecha})
    if num(x.get("idps")):
        out.append({"nombre": "Desplazados internos (ACNUR)", "valor": num(x.get("idps")), "unidad": "personas",
                    "fuente": "ACNUR (Agencia de la ONU para los Refugiados)", "url": "https://www.unhcr.org/refugee-statistics/", "fecha": fecha})
    return out


def _fred_ultimo(estado, serie, nombre, unidad, url_pub):
    k = os.environ.get("FRED_API_KEY", "").strip()
    desde = (ahora().date() - dt.timedelta(days=120)).isoformat()
    if k:
        j = pedir(f"https://api.stlouisfed.org/fred/series/observations?series_id={serie}&api_key={quote(k)}&file_type=json"
                  f"&observation_start={desde}", estado, f"fred_{serie}", espera=(0, 20), limite=30) or {}
        obs = [o for o in (j.get("observations") or []) if re.match(r"^-?\d", str(o.get("value") or ""))]
    else:
        obs = []
    if not obs:
        return []
    o = obs[-1]
    return [{"nombre": nombre, "valor": round(float(o["value"]), 2), "unidad": unidad,
             "fuente": "FRED (Reserva Federal de St. Louis)", "url": url_pub, "fecha": str(o["date"])[:10]}]


def _gaza(estado):
    for v in ("v3", "v2"):
        url = f"https://data.techforpalestine.org/api/{v}/summary.json"
        if not robots_permite(url, estado):
            return []
        j = pedir(url, estado, f"gaza_{v}", espera=(0, 15), limite=30)
        g = (j or {}).get("gaza") if isinstance(j, dict) else None
        if isinstance(g, dict):
            f = str(g.get("last_update") or (j or {}).get("last_update") or "")[:10]
            out = []
            for k, nom in (("killed", "Muertos en Gaza (Ministerio de Salud de Gaza)"), ("injured", "Heridos en Gaza (Ministerio de Salud de Gaza)")):
                x = g.get(k)
                val = x.get("total") if isinstance(x, dict) else x
                if isinstance(val, (int, float)) and re.match(r"^\d{4}-\d{2}-\d{2}$", f):
                    out.append({"nombre": nom, "valor": int(val), "unidad": "personas", "fuente": "Ministerio de Salud de Gaza (compilado por Tech for Palestine)",
                                "url": "https://data.techforpalestine.org/docs/summary/", "fecha": f})
            if out:
                return out
    return []


def indicadores_conflictos(estado):
    """→ {clave de assets/conflictos-base.json: [indicadores]} con datos oficiales y su fecha. Lo que no responde, simplemente no está."""
    out = {"rusia-ucrania": _unhcr(estado, "UKR") + _fred_ultimo(estado, "PWHEAMTUSDM", "Precio mundial del trigo (efecto de la guerra)",
                                                                   "US$ por tonelada", "https://fred.stlouisfed.org/series/PWHEAMTUSDM"),
           "israel-gaza": _gaza(estado),
           "iran-regional": _fred_ultimo(estado, "DCOILBRENTEU", "Petróleo Brent (riesgo en Ormuz)", "US$ por barril",
                                         "https://fred.stlouisfed.org/series/DCOILBRENTEU"),
           "sudan": _unhcr(estado, "SUD")}   # 08-11-2026: ACNUR usa su propio código para Sudán (SUD, no SDN)
    out = {k: v for k, v in out.items() if v}
    estado["conflictos_indicadores"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": "ACNUR · FRED · Tech for Palestine",
                                        "n": sum(len(v) for v in out.values())}
    return out or None


# ---------- 08-11-2026 · autores desde la Cámara (opendata) cuando el Senado no responde ----------
CAMARA_PROYECTO = CAMARA + "/retornarProyectoLey?prmNumeroBoletin={b}"


def leer_proyecto_camara(txt):
    """XML de WSLegislativo.retornarProyectoLey → {titulo, iniciativa, autores} o None (formato tolerante)."""
    if not txt or "<" not in txt:
        return None
    tit = next((t for t in _xml_textos(txt, "Nombre") + _xml_textos(txt, "Titulo") if len(t) > 20), "")
    ini = next((t for t in _xml_textos(txt, "TipoIniciativa") + _xml_textos(txt, "Iniciativa") if t), "")
    bloque = re.search(r"<Autores\b[^>]*>(.*?)</Autores>", txt, re.S | re.I)
    aut = []
    if bloque:
        for b in re.findall(r"<(?:Autor|ParlamentarioAutor|Diputado|Senador|Parlamentario)\b[^>]*>(.*?)</(?:Autor|ParlamentarioAutor|Diputado|Senador|Parlamentario)>",
                            bloque.group(1), re.S | re.I):
            partes = [(_xml_textos(b, k) or [""])[0] for k in ("Nombre", "ApellidoPaterno", "ApellidoMaterno")]
            n = re.sub(r"\s+", " ", " ".join(p for p in partes if p)).strip()
            if n and n not in aut:
                aut.append(n)
    if not aut and re.search(r"mensaje", ini, re.I):
        aut = ["Mensaje presidencial"]
    if not (tit or aut):
        return None
    return {"titulo": re.sub(r"\s+", " ", tit)[:400], "iniciativa": ini, "autores": aut[:40]}


SENADO_TRAM = "https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin={n}"


def _xml_textos(txt, etiqueta):
    return [html.unescape(re.sub(r"<[^>]+>", " ", m)).strip() for m in re.findall(rf"<{etiqueta}\b[^>]*>(.*?)</{etiqueta}>", txt or "", re.S | re.I)]


def leer_tramitacion(txt):
    """XML del servicio público del Senado (tramitacion.php?boletin=N) → {titulo, iniciativa, autores[]} o None.
    Vale para proyectos de ambas cámaras: el Senado publica la ficha de todo boletín."""
    if not txt or "<" not in txt:
        return None
    tit = next((t for t in _xml_textos(txt, "titulo") if t), "")
    ini = next((t for t in _xml_textos(txt, "iniciativa") if t), "")
    aut = [re.sub(r"\s+", " ", a) for a in _xml_textos(txt, "PARLAMENTARIO") if a.strip()]
    if not aut:
        aut = [re.sub(r"\s+", " ", a) for a in _xml_textos(txt, "autor") if a.strip() and len(a) < 120]
    if not aut and re.match(r"mensaje", ini, re.I):
        aut = ["Mensaje presidencial"]
    if not (tit or aut):
        return None
    out = {"titulo": re.sub(r"\s+", " ", tit)[:400], "iniciativa": ini, "autores": aut[:40]}
    # 14-11-2026 (Germán: cada votación debe explicar de qué trata el proyecto): etapa, estado y documento de origen
    for k, et in (("fecha_ingreso", "fecha_ingreso"), ("camara_origen", "camara_origen"), ("etapa", "etapa"), ("subetapa", "subetapa"),
                  ("estado", "estado"), ("ley", "leynro"), ("urgencia", "urgencia_actual"), ("url_mocion", "link_mensaje_mocion")):
        v = next((re.sub(r"\s+", " ", t).strip() for t in _xml_textos(txt, et) if t.strip()), "")
        if v:
            out[k] = v[:300]
    return out


# ---------- 13-11-2026 · votaciones de Sala del Senado (el servicio tramitacion.senado.cl no responde fuera de Chile) ----------
SENADO_API = "https://web-back.senado.cl/api"
SENADO_COPIA = "https://raw.githubusercontent.com/tres-ases/open-data-scraping/master/senado/data/normalized"


def _senado_resultado(tema, si, no):
    t = (tema or "").lower()
    if re.search(r"\baprobad|\bse aprob", t):
        return "Aprobado"
    if re.search(r"\brechazad|\bse rechaz", t):
        return "Rechazado"
    # 30-11-2026 (Germán: «que no falte ninguna»): un empate (14-14) también es una votación de Sala; antes quedaba sin resultado y
    # el diario la saltaba (27 de noviembre fuera del conteo)
    return "Aprobado" if si > no else "Rechazado" if no > si else ("Empate" if si else "")


SENADO_PUENTE = "https://www.cofrad.es"   # 30-11-2026: el sitio pasa tal cual el XML oficial del Senado (GitHub no llega a senado.cl)
SENADO_WS_PAGINA = "https://tramitacion.senado.cl/appsenado/index.php?ac=ultimos_vistos&mo=tramitacion"
_SV_VOTO = {"si": "si", "sí": "si", "no": "no", "abstencion": "abstencion", "abstención": "abstencion", "pareo": "pareo"}


def _sv_txt(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", str(s or ""), flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def senado_ws_votos(xml, desde, boletin):
    """30-11-2026 · XML oficial del servicio público del Senado (tramitacion.senado.cl/wspublico/votaciones.php?boletin=N) → votaciones
    desde `desde` en el formato común [{id, fecha, tema, quorum, boletin, si:[nombres], no, abstencion, pareo}]. Los nombres vienen como
    «Kuschel S., Carlos Ignacio» y se dejan «Carlos Ignacio Kuschel S.» (el cruce con el padrón acepta los dos)."""
    out, cuenta = [], {}
    m = re.match(r"\d{3,6}", str(boletin))
    num = m.group(0) if m else ""
    for p in re.split(r"<votacion>", str(xml or ""), flags=re.I)[1:]:
        tag = lambda k: _sv_txt((re.search(rf"<{k}>(.*?)</{k}>", p, flags=re.S) or [None, ""])[1])
        f = re.match(r"(\d{2})/(\d{2})/(\d{4})", tag("FECHA"))
        if not f:
            continue
        fecha = f"{f.group(3)}-{f.group(2)}-{f.group(1)}"
        if fecha < desde:
            continue
        lis = {"si": [], "no": [], "abstencion": [], "pareo": []}
        for nom, sel in re.findall(r"<VOTO>\s*<PARLAMENTARIO>(.*?)</PARLAMENTARIO>\s*<SELECCION>(.*?)</SELECCION>\s*</VOTO>", p, flags=re.S):
            k, n = _SV_VOTO.get(_sv_txt(sel).lower()), _sv_txt(nom)
            if "," in n:
                n = f"{n.split(',', 1)[1].strip()} {n.split(',', 1)[0].strip()}"
            if k and n:
                lis[k].append(n)
        ses = tag("SESION")
        base = f"{fecha}|{ses}"
        cuenta[base] = cuenta.get(base, 0) + 1
        out.append({"id": f"W{num}-{fecha.replace('-', '')}-{re.sub(r'[^0-9]+', '', ses.split('/')[0])}-{cuenta[base]}", "fecha": fecha,
                    "tema": tag("TEMA"), "quorum": tag("QUORUM"), "boletin": str(boletin), **lis})
    return out


# 30-11-2026 · boletines votados en Sala entre el 22-10 y el 09-11 (antes de que el sitio guardara las decisiones de Sala en D1): los
# encontró el cruce con quieneseljefe.cl (votaciones 11440 a 11451 del Senado). Se leen igual del servicio oficial; el sitio de
# terceros solo sirvió para saber qué boletín pedir.
SENADO_BOLETINES_EXTRA = ("18551-04", "18623-07", "18236-18", "18442-07")


SENADO_MANUAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "senado-ws-manual")


def senado_ws_manual(boletin, carpeta=None):
    """12-12-2026 (regla 251): mientras el Senado bloquea la lectura automática (regla 249), Germán abre en su navegador el XML oficial
    tramitacion.senado.cl/wspublico/votaciones.php?boletin=N (una persona sí pasa la verificación) y lo sube tal cual. Se guarda en
    datos/senado-ws-manual/N.xml y se usa igual que si lo hubiera entregado el servicio. → texto XML o None."""
    num = (re.match(r"\d{3,6}", str(boletin)) or [None])[0]
    if not num:
        return None
    try:
        t = open(os.path.join(carpeta or SENADO_MANUAL, f"{num}.xml"), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    return t if "<votacion" in t.lower() else None


def senado_votos_oficiales(estado, hoy, desde, previo=None, maximo=60):
    """Votaciones de Sala con el voto de cada senador desde el servicio público del Senado, vía el puente del sitio. Boletines: los
    que tuvieron movimiento de Sala en la ventana (cofrad.es/senado-sala.json, también oficial), los ya conocidos y los de
    SENADO_BOLETINES_EXTRA. Deja en estado["senado_ws"]["leidos_lista"] los boletines que sí se leyeron. → lista o None."""
    sala = pedir(f"{SENADO_PUENTE}/senado-sala.json", estado, "senado_sala_puente", espera=(0, 10), limite=40) or {}
    bols = {}
    # 16-12-2026 (regla 378): la lista de Sala que trae Exa (herramientas/senado_exa.py → datos/senado-sala.json) se suma a la del sitio,
    # que desde el 01-12 no puede leer el Senado por la verificación humana
    try:
        loc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "senado-sala.json"), encoding="utf-8"))
        sala = {"filas": ((sala.get("filas") or []) if isinstance(sala, dict) else []) + (loc.get("filas") or [])}
    except (OSError, ValueError):
        pass
    for f in (sala.get("filas") or []) if isinstance(sala, dict) else []:
        if isinstance(f, dict) and str(f.get("fecha", "")) >= desde and re.match(r"\d{3,6}-\d{2}$", str(f.get("boletin", ""))):
            bols[f["boletin"]] = max(bols.get(f["boletin"], ""), f["fecha"])
    for v in ((previo or {}).get("votaciones") or []):
        b = str(v.get("boletin") or "")
        if re.match(r"\d{3,6}-\d{2}$", b) and str(v.get("fecha", "")) >= desde:
            bols.setdefault(b, v["fecha"])
    for b in SENADO_BOLETINES_EXTRA:
        bols.setdefault(b, desde)
    try:   # regla 251: los boletines que Germán subió a mano también se leen aunque no salgan en la lista de Sala
        for f in os.listdir(SENADO_MANUAL):
            m = re.match(r"(\d{3,6})\.xml$", f)
            if m and not any(k.split("-")[0] == m.group(1) for k in bols):
                bols[m.group(1)] = desde
    except OSError:
        pass
    votos, lista = [], []
    for b in sorted(bols, key=lambda k: bols[k], reverse=True)[:maximo]:
        xml = pedir(f"{SENADO_PUENTE}/senado-ws/{b.split('-')[0]}", estado, "senado_ws", como="texto", espera=(2.1, 8), limite=60)
        if not (isinstance(xml, str) and "<votacion" in xml.lower()):
            xml = senado_ws_manual(b) or xml
        if isinstance(xml, str) and "<votacion" in xml.lower():
            lista.append(b)
            votos += senado_ws_votos(xml, desde, b)
    causa = ""
    if not lista and bols:   # 12-12-2026 (regla 249): se anota POR QUÉ no se leyó (12 días con «leidos 0» sin causa a la vista)
        try:
            rr = requests.get(f"{SENADO_PUENTE}/senado-ws/{next(iter(bols)).split('-')[0]}", headers={"User-Agent": UA}, timeout=40)
            causa = f"HTTP {rr.status_code}: {rr.text.strip()[:120]}"
        except requests.RequestException as ex:
            causa = type(ex).__name__
    estado["senado_ws"] = {"ok": bool(lista), "hora": ahora().isoformat(timespec="seconds"), "url": SENADO_WS_PAGINA, "boletines": len(bols),
                           "leidos": len(lista), "leidos_lista": lista, "votaciones": len(votos), **({"error": causa} if causa else {})}
    return votos if lista else None


def senado_votaciones(estado, hoy, dias=62):
    """Votaciones de Sala del Senado de los últimos `dias`, con el voto de cada senador. Primero la API oficial del sitio nuevo
    del Senado (web-back.senado.cl); si no responde (suele rechazar a los servidores en la nube), la copia pública de esos mismos
    datos oficiales que mantiene el proyecto abierto tres-ases/open-data-scraping (se actualiza cada pocos días; se dice su fecha).
    → {"fuente", "url", "actualizado", "votaciones": [{id, fecha, descripcion, boletin, quorum, resultado, si, no, abst, nominal}]} o None."""
    desde = (hoy - dt.timedelta(days=dias)).isoformat()
    votos, nombres, fuente, url_f = None, {}, "", ""
    u = f"{SENADO_API}/votes?id_legislatura=507&limit=100&offset=0"
    if robots_permite(u, estado):
        j = pedir(u, estado, "senado_api_votos", espera=(0, 10), limite=40)
        L = ((j or {}).get("data") or {}).get("data") if isinstance(j, dict) else None
        if isinstance(L, list) and L:
            pj = pedir(f"{SENADO_API}/parliamentarians?id_legislatura=507&limit=1000", estado, "senado_api_senadores", espera=(0, 10), limite=40) or {}
            for x in ((pj.get("data") or {}).get("data") or []) if isinstance(pj, dict) else []:
                if isinstance(x, dict) and x.get("PARLID"):
                    nombres[x["PARLID"]] = " ".join(str(x.get(k) or "").strip() for k in ("NOMBRE", "APELLIDO_PATERNO", "APELLIDO_MATERNO")).strip()
            votos = [{"id": x.get("ID_VOTACION"), "fecha": str(x.get("FECHA_VOTACION") or "")[:10], "tema": x.get("TEMA"), "quorum": x.get("QUORUM"),
                      "boletin": x.get("BOLETIN"), **{k.lower(): [v.get("PARLID") for v in ((x.get("VOTACIONES") or {}).get(k) or []) if isinstance(v, dict)]
                                                    for k in ("SI", "NO", "ABSTENCION", "PAREO")}} for x in L if isinstance(x, dict)]
            fuente, url_f = "Senado de Chile (web-back.senado.cl, datos oficiales)", "https://www.senado.cl/actividad-legislativa/sala"
    oficiales, vivo, conservadas = None, votos is not None, 0
    if votos is None:   # 30-11-2026: servicio público del Senado (vía el puente del sitio); la copia solo completa lo que no trae
        previo = _senado_previo()
        oficiales = senado_votos_oficiales(estado, hoy, desde, previo) or []
        vivo = bool((estado.get("senado_ws") or {}).get("ok"))
        # 30-11-2026: lo oficial ya leído antes de un boletín que hoy no se pudo pedir no se pierde (antes, con el tope de 30 boletines,
        # un boletín que quedaba fuera perdía todas sus votaciones)
        leidos = set((estado.get("senado_ws") or {}).get("leidos_lista") or [])
        ids, conservadas = {x["id"] for x in oficiales}, 0
        for v in ((previo or {}).get("votaciones") or []):
            if (str(v.get("id") or "").startswith("SW") and v.get("boletin") not in leidos and str(v.get("fecha") or "") >= desde
                    and v["id"][1:] not in ids):
                nom = {k: [n.get("nombre") for n in (v.get("nominal") or []) if isinstance(n, dict) and n.get("voto") == voto]
                       for k, voto in (("si", "Sí"), ("no", "No"), ("abstencion", "Abstención"), ("pareo", "Pareo"))}
                oficiales.append({"id": v["id"][1:], "fecha": v["fecha"], "tema": v.get("descripcion"), "quorum": v.get("quorum"),
                                  "boletin": v.get("boletin"), **nom})
                conservadas += 1
        oficiales = oficiales or None
    if votos is None:
        uc = f"{SENADO_COPIA}/votaciones.json"
        if robots_permite(uc, estado):
            L = pedir(uc, estado, "senado_copia_votos", espera=(0, 10), limite=60)
            S = pedir(f"{SENADO_COPIA}/senadores.json", estado, "senado_copia_senadores", espera=(0, 10), limite=40) or []
            if isinstance(L, list):
                nombres = {x.get("id"): x.get("nombre") for x in S if isinstance(x, dict)} if isinstance(S, list) else {}
                votos = [{"id": x.get("id"), "fecha": str(x.get("fecha") or "")[:10], "tema": x.get("tema"), "quorum": x.get("quorum"),
                          "boletin": x.get("boletin"), "si": x.get("si") or [], "no": x.get("no") or [], "abstencion": x.get("abstencion") or [],
                          "pareo": x.get("pareo") or []} for x in L if isinstance(x, dict)]
                fuente = "Senado de Chile (datos oficiales; copia pública de tres-ases/open-data-scraping)"
                url_f = "https://github.com/tres-ases/open-data-scraping"
                vivo = True
    if oficiales:
        ya = {(x["boletin"], x["fecha"]) for x in oficiales}
        resto = [x for x in (votos or []) if (str(x.get("boletin") or ""), x.get("fecha")) not in ya]
        nombres.update({n: n for x in oficiales for k in ("si", "no", "abstencion", "pareo") for n in x[k]})
        votos = oficiales + resto
        fuente = "Senado de Chile (servicio público de Tramitación, tramitacion.senado.cl)" + (
            "; fechas anteriores, copia pública de tres-ases/open-data-scraping" if resto else "")
        url_f = SENADO_WS_PAGINA
    if not votos:
        estado["senado_votos"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": u, "error": "ni la API del Senado ni la copia respondieron"}
        return None
    out = []
    for x in votos:
        if not x["fecha"] or x["fecha"] < desde:
            continue
        si, no, ab = len(x.get("si") or []), len(x.get("no") or []), len(x.get("abstencion") or [])
        nominal = [{"nombre": nombres.get(pid) or "", "voto": voto} for k, voto in (("si", "Sí"), ("no", "No"), ("abstencion", "Abstención"),
                                                                                    ("pareo", "Pareo")) for pid in (x.get(k) or [])]
        out.append({"id": f"S{x['id']}", "fecha": x["fecha"], "descripcion": re.sub(r"\s+", " ", str(x.get("tema") or "")).strip(" -")[:400],
                    "boletin": str(x.get("boletin") or ""), "quorum": str(x.get("quorum") or ""), "resultado": _senado_resultado(x.get("tema"), si, no),
                    "si": si, "no": no, "abst": ab, "nominal": [n for n in nominal if n["nombre"]]})
    out.sort(key=lambda v: v["fecha"], reverse=True)
    ult = max((v["fecha"] for v in votos if v.get("fecha")), default="")
    # «ok» solo si hoy respondió una fuente: lo conservado de corridas anteriores se escribe igual, pero no cuenta como lectura fresca
    estado["senado_votos"] = {"ok": vivo, "hora": ahora().isoformat(timespec="seconds"), "url": url_f, "n": len(out), "ultima": ult, "fuente": fuente,
                              "conservadas": conservadas, **({} if vivo else {"error": "ninguna fuente respondió hoy; se conserva lo oficial ya leído"})}
    return {"fuente": fuente, "url": url_f, "actualizado": ult, "votaciones": out}


def _senado_previo():
    """La última senado-votaciones.json escrita (para no perder lo oficial ya leído). Separada para que las pruebas la reemplacen."""
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "senado-votaciones.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def senado_mes(sv, previo, hoy):
    """30-11-2026 (Germán: «revisa que la cantidad de votaciones en el mes sea correcta… que no falte ninguna, y tampoco duplicidades»):
    resumen chico de las votaciones de Sala del Senado por mes, para que el sitio corrija los contadores de la edición (el diario
    juntaba en una sola las votaciones del mismo boletín y día con los mismos votos: 404 de noviembre quedaban en 280). Una fila por
    votación oficial [fecha, boletín, resultado A/R/E]; los meses que ya salieron de la ventana de 62 días se conservan tal cual."""
    if not isinstance(sv, dict) or not sv.get("votaciones"):
        return None
    desde = (hoy - dt.timedelta(days=62)).isoformat()
    meses, vistos = {}, set()
    for v in sv["votaciones"]:
        if v.get("id") in vistos or not v.get("fecha"):
            continue
        vistos.add(v.get("id"))
        r = {"Aprobado": "A", "Rechazado": "R", "Empate": "E"}.get(v.get("resultado") or "", "")
        meses.setdefault(v["fecha"][:7], []).append([v["fecha"], str(v.get("boletin") or ""), r])
    for mes in [m for m in meses if f"{m}-01" < desde]:
        del meses[mes]   # un mes que la ventana ve a medias no se publica: el sitio lo tomaría como el total del mes
    for mes, filas in ((previo or {}).get("meses") or {}).items():
        # solo si ese mes cabía entero en la ventana de la corrida anterior (su «desde» era anterior al día 1 del mes)
        if f"{mes}-01" < desde and f"{mes}-01" >= str((previo or {}).get("desde") or "9999") and isinstance(filas, list) and filas:
            meses[mes] = filas   # mes que ya no cabe entero en la ventana: queda lo que se contó cuando sí cabía
    for f in meses.values():
        f.sort()
    return {"generado": ahora().isoformat(timespec="seconds"), "fuente": sv.get("fuente"), "url": sv.get("url"), "desde": desde,
            "nota": "Una fila por votación de Sala con registro oficial: [fecha, boletín, A aprobado / R rechazado / E empate]",
            "meses": dict(sorted(meses.items()))}


MEMORIA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memoria")   # copias diarias de la memoria del diario


def autores_boletines(estado, cam, previo, maximo=40):
    """Boletines votados este mes en la Cámara → autores y título oficiales (Senado, servicio público). Lo ya leído se conserva
    (no cambia); solo se piden los nuevos, de a uno con 2 s entre cada uno, máximo `maximo` por corrida."""
    out = {k: v for k, v in (previo or {}).items() if isinstance(v, dict) and (v.get("autores") or v.get("titulo"))}
    bols, completos = [], {}
    # 14-11-2026: también «boletines 18282-07 y 18590-07», minúsculas y los boletines que el diario ya guardó en su memoria (memoria/)
    textos = [str(v.get("descripcion") or "") + " " + str(v.get("materia") or "") for v in (cam or {}).get("camara_mes") or []]
    try:
        mems = sorted(glob.glob(os.path.join(MEMORIA_DIR, "cofrade-cache-*.json")))[-2:]
        textos += [open(f, encoding="utf-8").read() for f in mems]
    except Exception:   # noqa: BLE001
        pass
    for t in textos:
        for m in re.finditer(r"(?i)bolet[ií]n(?:es)?\b[^0-9]{0,12}((?:\d{3,6}-\d{1,2}(?:[\s,y]+)?)+)|\"boletin\"\s*:\s*\"(\d{3,6}-\d{1,2})\"", t):
            for n_, s_ in re.findall(r"(\d{3,6})-(\d{1,2})", m.group(1) or m.group(2) or ""):
                if n_ not in out and n_ not in bols:
                    bols.append(n_)
                    completos[n_] = f"{n_}-{s_}"
    hechos, fallas, seguidas, t0, muestras, senado_caido = 0, 0, 0, time.monotonic(), [], False
    for n in bols[:maximo]:
        if seguidas >= 3 or time.monotonic() - t0 > 300:   # el Senado no responde: no se gasta la corrida (tope de 5 min)
            break
        url = SENADO_TRAM.format(n=n)
        if not robots_permite(url, estado):
            estado["autores_boletines"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": url, "error": "robots.txt no lo permite"}
            return out or None
        tmp = {}
        f, txt = None, ""
        bol_completo = completos.get(n, n)
        tc = ""
        if not senado_caido:   # 14-11-2026: el Senado trae la ficha completa (título, etapa, estado y moción); la sonda confirmó que responde
            txt = pedir(url, tmp, "x", como="text", espera=(0, 5), limite=30)
            f = leer_tramitacion(txt)
            if not txt and "imeout" in str((tmp.get("x") or {}).get("error")):
                senado_caido = True   # el Senado no responde: no se le insiste en esta corrida
        if not (f and f.get("titulo")):
            tc = pedir(CAMARA_PROYECTO.format(b=bol_completo), tmp, "c", como="text", espera=(0, 5), limite=30)
            fc = leer_proyecto_camara(tc)
            if fc:
                f, url = fc, CAMARA_PROYECTO.format(b=bol_completo)
        if not f and tc and len(muestras) < 2:
            muestras.append({"url": CAMARA_PROYECTO.format(b=bol_completo), "error": (tmp.get("c") or {}).get("error", ""),
                             "inicio": re.sub(r"\s+", " ", str(tc))[:300]})
        if not f and len(muestras) < 2:   # para diagnosticar un cambio de formato del servicio del Senado
            muestras.append({"url": url, "error": (tmp.get("x") or {}).get("error", ""), "inicio": re.sub(r"\s+", " ", str(txt or ""))[:300]})
        if f:
            out[n] = dict(f, fecha=ahora().date().isoformat(), url=url)
            hechos, seguidas = hechos + 1, 0
        else:
            fallas, seguidas = fallas + 1, seguidas + 1
        time.sleep(2)
    estado["autores_boletines"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": SENADO_TRAM.format(n="N"),
                                   "nuevos": hechos, "sin_ficha": fallas, "total": len(out), "pendientes": max(0, len(bols) - maximo),
                                   "muestras": muestras}
    return out or None


def robots_permite(url, estado):
    """True si el robots.txt del sitio permite leer esa dirección (RFC 9309). Se lee una vez por sitio. 200: se aplican sus reglas;
    4xx (no existe o no se publica): se puede leer, como dice el estándar; 5xx o sin respuesta: no se lee."""
    u = urlsplit(url)
    sitio = f"{u.scheme}://{u.netloc}"
    if sitio not in _ROBOTS:
        try:
            r = requests.Session().get(sitio + "/robots.txt", headers={"User-Agent": UA}, timeout=20)
            if r.status_code == 200:
                rb = Robots(r.text)
            elif 400 <= r.status_code < 500:
                rb = Robots(todo=True)
            else:
                rb = Robots(todo=False)
                _SIN_ROBOTS.add(sitio)
            ROBOTS_VISTOS[u.netloc] = {"estado": r.status_code, "reglas": [("Allow: " if a else "Disallow: ") + p for a, p in rb.reglas][:60]}
        except requests.RequestException as ex:
            rb = Robots(todo=False)
            _SIN_ROBOTS.add(sitio)
            ROBOTS_VISTOS[u.netloc] = {"estado": type(ex).__name__, "reglas": []}
            estado["robots_" + u.netloc] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": sitio + "/robots.txt",
                                           "error": f"{type(ex).__name__}"}
        _ROBOTS[sitio] = rb
    return _ROBOTS[sitio].permite(url)


def _limpio(t, n=320):
    t = re.sub(r"<[^>]+>", " ", unescape(str(t or "")))
    t = re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"\s+", " ", unescape(t))).strip()
    if len(t) <= n:
        return t
    k = t.rfind(" ", 0, n - 1)
    return t[:k if k > n // 2 else n - 1].rstrip(" ,;:.") + "…"


def _fecha_feed(t):
    """Fecha de un ítem (RFC 822 de RSS o ISO 8601 de Atom) → datetime en hora de Chile, o None."""
    t = str(t or "").strip()
    if not t:
        return None
    try:
        f = parsedate_to_datetime(t)
    except (TypeError, ValueError, IndexError):
        try:
            f = dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
        except ValueError:
            return None
    if f.tzinfo is None:
        f = f.replace(tzinfo=dt.timezone.utc)
    return f.astimezone(TZ)


def leer_feed(texto, fuente):
    """RSS 2.0, Atom o RDF → [{fuente, titulo, fecha "AAAA-MM-DD HH:MM", url, resumen, medio}]. En Google News el medio real va
    en <source> y el título trae « - Medio» al final: la nota se atribuye a ese medio (vía Google News)."""
    try:
        raiz = ET.fromstring(texto.encode("utf-8") if isinstance(texto, str) else texto)
    except ET.ParseError:
        return None
    out = []
    for it in raiz.iter():
        tag = _sin_ns(it.tag)
        if tag not in ("item", "entry"):
            continue
        h = {}
        for c in it:
            ct = _sin_ns(c.tag)
            if ct == "link":
                h.setdefault("link", (c.get("href") if c.get("rel") in (None, "alternate") else None) or (c.text or "").strip())
            elif ct.lower() == "source":
                h["medio"] = (c.text or "").strip()
            elif ct not in h:
                h[ct] = c.text or ""
        titulo = _limpio(h.get("title"), 220)
        url = (h.get("link") or h.get("guid") or "").strip()
        if not titulo or not url.startswith("http"):
            continue
        medio = h.get("medio") or ""
        agregador = "news.google.com" in url or "bing.com/news" in url or str(fuente).startswith(("Google News", "Bing"))
        if not agregador or re.match(r"(?i)https?://|www\.", medio) or re.search(r"[/?=]", medio):
            medio = ""   # 01-11-2026: Space.com y SpaceNews traen una imagen o un código en <source>: en un medio directo, el medio es el feed
        if medio and titulo.endswith(" - " + medio):
            titulo = titulo[: -len(" - " + medio)].strip()
        directo = False
        if "bing.com/news/apiclick" in url:   # 01-11-2026: Bing Noticias trae el enlace del medio dentro del suyo
            real = (parse_qs(urlsplit(url).query).get("url") or [""])[0]
            if real.startswith("http"):
                url, directo = real, True
        f = _fecha_feed(h.get("pubdate") or h.get("published") or h.get("updated") or h.get("date"))
        out.append({"fuente": (medio if (medio and directo) else f"{medio} (vía Google News)" if medio else fuente), "titulo": titulo,
                    "fecha": f.strftime("%Y-%m-%d %H:%M") if f else "", "url": url,
                    "resumen": _limpio(h.get("description") or h.get("summary") or h.get("encoded") or h.get("content"))})
    return out


def leer_espn(j, fuente):
    """API pública de noticias de ESPN (site.api.espn.com/apis/site/v2/.../news) → mismas notas que un RSS."""
    out = []
    for a in (j.get("articles") if isinstance(j, dict) else None) or []:
        if not isinstance(a, dict):
            continue
        url = (((a.get("links") or {}).get("web") or {}).get("href") or "").strip()
        f = _fecha_feed(a.get("published") or a.get("lastModified"))
        if a.get("headline") and url.startswith("http"):
            out.append({"fuente": fuente, "titulo": _limpio(a["headline"], 220), "fecha": f.strftime("%Y-%m-%d %H:%M") if f else "",
                        "url": url, "resumen": _limpio(a.get("description"))})
    return out


def _motivo_robots(url):
    u = urlsplit(url)
    return "robots.txt no respondió" if f"{u.scheme}://{u.netloc}" in _SIN_ROBOTS else "robots.txt no lo permite"


def _un_feed(args):
    """Nunca se cae: un feed raro (formato inesperado) queda anotado como falla y se sigue con los demás."""
    try:
        return _un_feed_(args)
    except Exception as ex:   # noqa: BLE001
        sec, fuente, url, tipo, estado, clave = args
        estado[clave] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": url, "error": f"{type(ex).__name__}"}
        return sec, {"fuente": fuente, "url": url, "ok": False, "n": 0, "error": type(ex).__name__}, []


import threading as _hilos   # noqa: E402
_GDELT = {"lock": _hilos.Lock(), "ultimo": 0.0}


def _turno_gdelt(url):
    """GDELT pide no más de una consulta cada 5 segundos: sus consultas van de a una, con 6 s entre ellas."""
    if "api.gdeltproject.org" not in url:
        return None
    _GDELT["lock"].acquire()
    espera = 6.0 - (time.time() - _GDELT["ultimo"])
    if espera > 0:
        time.sleep(espera)
    return _GDELT["lock"]


def _un_feed_(args):
    sec, fuente, url, tipo, estado, clave = args
    lk = _turno_gdelt(url)
    try:
        return _un_feed_leer(sec, fuente, url, tipo, estado, clave)
    finally:
        if lk:
            _GDELT["ultimo"] = time.time()
            lk.release()


def _un_feed_leer(sec, fuente, url, tipo, estado, clave):
    if not robots_permite(url, estado):
        m = _motivo_robots(url)
        estado[clave] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": url, "error": m}
        return sec, {"fuente": fuente, "url": url, "ok": False, "n": 0, "error": m}, []
    x = pedir(url, estado, clave, como="json" if tipo.split("|")[0] == "json" else "texto", espera=(0,), limite=20,
              cabeceras={"Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, application/json"})
    if x is None:
        return sec, {"fuente": fuente, "url": url, "ok": False, "n": 0, "error": estado[clave].get("error", "")}, []
    notas = leer_espn(x, fuente) if tipo.split("|")[0] == "json" else leer_feed(x, fuente)
    if notas is not None and "|" in tipo:   # 13-11-2026: feed general de un medio grande, filtrado por palabras de la sección
        claves = [k for k in tipo.split("|")[1:] if k]
        notas = [n for n in notas if any(k in (str(n.get("titulo") or "") + " " + str(n.get("resumen") or n.get("texto") or "")).lower()
                                         for k in claves)]
    if notas is None:
        estado[clave] = dict(estado[clave], ok=False, error="no es un RSS válido")
        return sec, {"fuente": fuente, "url": url, "ok": False, "n": 0, "error": "no es un RSS válido"}, []
    return sec, {"fuente": fuente, "url": url, "ok": True, "n": len(notas)}, notas


def _norm(t):
    return re.sub(r"[^a-z0-9áéíóúñü ]", "", str(t).lower())[:90]


# ---------- 17-11-2026: radar de conflictos nuevos ----------
# Germán (17-11-2026): «debes procurar que diariamente se actualicen las últimas Noticias relacionadas a los 4 conflictos bélicos
# vigentes (junto con verificar si surge algún otro conflicto bélico nuevo, para agregarlo también)». Con los RSS de Mundo y de
# Conflictos que ya se leen (BBC, NYT, The Guardian, France 24, El País, Infobae, Crisis Group, Long War Journal…), cuenta por país los
# titulares de guerra de las últimas 72 h que NO son de los 4 conflictos de la edición y marca «revisar» cuando un país junta varios
# medios y sube fuerte frente a su promedio. La tarea diaria lo verifica con fuentes y decide si lo agrega: aquí no se decide nada.
RADAR_NOTAS = []
_PAISES_TXT = (
    "AF:Afganistán|Afghanistan|talibán|taliban;AL:Albania;DZ:Argelia|Algeria;AO:Angola;AR:Argentina;AM:Armenia;AZ:Azerbaiyán|Azerbaijan;"
    "BD:Bangladés|Bangladesh;BF:Burkina Faso;BI:Burundi;BJ:Benín|Benin;BO:Bolivia;BA:Bosnia;BR:Brasil|Brazil;CF:República Centroafricana|"
    "Central African Republic;CL:Chile;CM:Camerún|Cameroon;CN:China|Pekín|Beijing;CO:Colombia;CD:Congo|RDC|DRC|Kinshasa|M23|Goma;"
    "CG:República del Congo|Congo-Brazzaville;CU:Cuba;CY:Chipre|Cyprus;DJ:Yibuti|Djibouti;EC:Ecuador;EG:Egipto|Egypt;ER:Eritrea;"
    "ET:Etiopía|Ethiopia|Tigray|Amhara;GE:Georgia;GH:Ghana;GN:Guinea;GT:Guatemala;GW:Guinea-Bisáu|Guinea-Bissau;GY:Guyana|Esequibo|Essequibo;"
    "HN:Honduras;HT:Haití|Haiti;IN:India|Cachemira|Kashmir;ID:Indonesia|Papúa|Papua;IQ:Irak|Iraq;JO:Jordania|Jordan;KE:Kenia|Kenya;"
    "KP:Corea del Norte|North Korea|Pyongyang;KR:Corea del Sur|South Korea|Seúl|Seoul;KG:Kirguistán|Kyrgyzstan;KH:Camboya|Cambodia;"
    "LA:Laos;LY:Libia|Libya|Trípoli|Tripoli;ML:Malí|Mali;MM:Myanmar|Birmania|Burma;MX:México|Mexico;MZ:Mozambique|Cabo Delgado;"
    "NE:Níger|Niger;NG:Nigeria|Boko Haram;NI:Nicaragua;PK:Pakistán|Pakistan|Baluchistán|Balochistan;PA:Panamá|Panama;PE:Perú|Peru;"
    "PH:Filipinas|Philippines;PY:Paraguay;RS:Serbia;RW:Ruanda|Rwanda;SN:Senegal;SO:Somalia|Al Shabab|Al Shabaab|al-Shabaab;SS:Sudán del Sur|"
    "South Sudan;SY:Siria|Syria|Damasco|Damascus;TD:Chad;TH:Tailandia|Thailand;TJ:Tayikistán|Tajikistan;TN:Túnez|Tunisia;"
    "TR:Turquía|Turkey|Türkiye|PKK;TW:Taiwán|Taiwan;UG:Uganda;VE:Venezuela|Caracas;VN:Vietnam;XK:Kosovo;ZW:Zimbabue|Zimbabwe;"
    "MD:Moldavia|Moldova|Transnistria;ZA:Sudáfrica|South Africa;SA:Arabia Saudita|Saudi Arabia;AE:Emiratos|Emirates|UAE;"
    "QA:Catar|Qatar;KW:Kuwait;BH:Baréin|Bahrain;OM:Omán|Oman;GR:Grecia|Greece;PL:Polonia|Poland;"
    "LT:Lituania|Lithuania;LV:Letonia|Latvia;EE:Estonia;FI:Finlandia|Finland;DK:Groenlandia|Greenland;JP:Japón|Japan;"
    "LK:Sri Lanka;NP:Nepal;MG:Madagascar;MR:Mauritania;TG:Togo;CI:Costa de Marfil|Ivory Coast|Côte d'Ivoire;SL:Sierra Leona|Sierra Leone;"
    "LR:Liberia;GQ:Guinea Ecuatorial|Equatorial Guinea;PG:Papúa Nueva Guinea|Papua New Guinea;SV:El Salvador;DO:República Dominicana|"
    "Dominican Republic;EH:Sahara Occidental|Western Sahara|Polisario;MA:Marruecos|Morocco;UZ:Uzbekistán|Uzbekistan;TM:Turkmenistán|"
    "Turkmenistan;KZ:Kazajistán|Kazakhstan;MN:Mongolia")
PAISES_RADAR = {}
for _x in _PAISES_TXT.split(";"):
    _iso, _nombres = _x.split(":", 1)
    PAISES_RADAR[_iso] = _nombres.split("|")
# Más largo primero: «Sudán del Sur» antes que «Sudán», «Guinea-Bisáu» antes que «Guinea», «Corea del Norte» antes que «Corea».
_RADAR_NOMBRES = sorted(((n, iso) for iso, ns in PAISES_RADAR.items() for n in ns), key=lambda t: -len(t[0]))
_RADAR_RX = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n, _ in _RADAR_NOMBRES) + r")(?![\w-])", re.I)
_RADAR_ISO = {n.lower(): iso for n, iso in _RADAR_NOMBRES}
# Los 4 conflictos que ya salen todos los días (assets/conflictos-base.json de la Skill): un titular sobre ellos no es un conflicto nuevo.
RADAR_CONOCIDOS = re.compile(r"Ucrania|Ukrain|Rusia\b|Russia|Kremlin|Kyiv|Kiev|Mosc[úu]|Moscow|Crimea|Donbas|Donb[áa]s|Zelensk|Putin|Gaza|Ham[áa]s|"
                             r"Israel|Cisjordania|West Bank|Palestin|Ir[áa]n\b|Teher[áa]n|Tehran|hut[íi]es|Houthi|Hezbol|L[íi]bano|Lebanon|Yemen|"
                             r"Ormuz|Hormuz|Bab el|(?<!South )Sud[áa]n(?! del Sur)|\bRSF\b|Apoyo R[áa]pido|Rapid Support|Darfur|Kordof|El Fasher|Jartum|"
                             r"Khartoum", re.I)
RADAR_BELICO = re.compile(r"guerra|b[ée]lic|combates?\b|enfrentamientos armados|ofensiva|bombarde|ataques? a[ée]reos?|ataques? con (?:drones|misiles|"
                          r"cohetes)|misil|artiller[íi]a|invasi[óo]n|invad|tropas|ej[ée]rcito|militares|insurgent|rebeldes|milicia|yihadist|"
                          r"alto el fuego|cese al fuego|conflicto armado|\bwar\b|wartime|offensive|air ?strikes?|airstrikes?|shelling|missiles?\b|"
                          r"drone (?:strike|attack)s?|fighting|clashes|invasion|invade|troops|\barmy\b|insurgen|rebels?\b|militias?\b|jihadist|"
                          r"ceasefire|frontline|armed conflict|killed in (?:attack|strike|fighting)", re.I)


RADAR_FIGURADO = re.compile(r"guerra (?:comercial|arancelaria|cultural|fr[íi]a|de (?:chips|precios|palabras|aranceles|divisas|talentos|"
                            r"streaming|las consolas))|guerra contra el narco|(?:trade|price|chip|tariff|culture|currency|cold|streaming|"
                            r"console) wars?|war of words|war on (?:drugs|crime|terror)|wars? for talent", re.I)   # «guerra» que no es guerra


def radar_conflictos(notas, previo=None, hoy=None, ventana_h=72):
    """Titulares de guerra por país en las últimas `ventana_h` horas, sin los 4 conflictos conocidos.
    `revisar`: 5 o más titulares de 3 o más medios y el doble de su promedio de los 7 días anteriores (o sin historia)."""
    hoy = hoy or ahora().date()
    limite = ahora() - dt.timedelta(hours=ventana_h)
    vistos, por = set(), {}
    crisis = []
    for n in notas or []:
        t = RADAR_FIGURADO.sub(" ", f"{n.get('titulo', '')} {n.get('resumen', '')}")
        if not n.get("fecha") or n.get("url") in vistos:
            continue
        try:
            f = dt.datetime.strptime(n["fecha"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        except ValueError:
            continue
        if f < limite:
            continue
        vistos.add(n.get("url"))
        fuente = re.sub(r"\s*\(.*$", "", str(n.get("fuente") or "")).strip()
        if "crisis group" in fuente.lower() and re.search(r"CrisisWatch|alert|deteriorat|risk", t, re.I):
            crisis.append({"titulo": n.get("titulo"), "url": n.get("url"), "fecha": n["fecha"]})
        if not RADAR_BELICO.search(t) or RADAR_CONOCIDOS.search(t):
            continue
        for iso in {_RADAR_ISO[m.group(1).lower()] for m in _RADAR_RX.finditer(t)}:
            x = por.setdefault(iso, {"n": 0, "medios": set(), "ejemplos": []})
            x["n"] += 1
            x["medios"].add(fuente)
            if len(x["ejemplos"]) < 5:
                x["ejemplos"].append({"titulo": n.get("titulo"), "fuente": fuente, "url": n.get("url"), "fecha": n["fecha"]})
    hist = dict(((previo or {}).get("historia") or {})) if isinstance(previo, dict) else {}
    hist[hoy.isoformat()] = {iso: x["n"] for iso, x in por.items()}
    hist = {k: v for k, v in sorted(hist.items())[-15:]}
    antes = [v for k, v in hist.items() if k < hoy.isoformat()][-7:]
    cand = []
    for iso, x in sorted(por.items(), key=lambda kv: (-len(kv[1]["medios"]), -kv[1]["n"])):
        prom = round(sum(v.get(iso, 0) for v in antes) / len(antes), 1) if antes else 0
        cand.append({"iso2": iso, "pais": PAISES_RADAR[iso][0], "titulares_72h": x["n"], "medios": len(x["medios"]), "prom_7d": prom,
                     "revisar": x["n"] >= 5 and len(x["medios"]) >= 3 and (not antes or x["n"] >= 2 * max(prom, 1)),
                     "ejemplos": x["ejemplos"]})
    return {"generado": ahora().isoformat(timespec="seconds"), "ventana_h": ventana_h,
            "excluidos": "Rusia–Ucrania, Gaza, Irán y frente regional y Sudán (ya salen todos los días)",
            "candidatos": cand[:15], "crisis_group": crisis[:6], "historia": hist}


def titulares(estado, feeds=None, hilos=8):
    """{"generado", "secciones": {sec: {"consultadas": [...], "notas": [...]}}} en el formato candidatos/<sección>.json de la Skill."""
    feeds = feeds or todas_las_fuentes()
    tareas, secs, unicas_url = [], {}, {}
    for sec, lista in feeds.items():
        secs[sec] = {"consultadas": [], "notas": []}
        for i, (fuente, url, tipo) in enumerate(lista):
            if url not in unicas_url:   # 01-11-2026: una dirección que sirve a dos secciones se lee UNA vez
                unicas_url[url] = len(tareas)
                tareas.append((sec, fuente, url, tipo, estado, f"rss_{sec.replace('/', '_')}_{i}"))
    with ThreadPoolExecutor(max_workers=hilos) as ex:
        leidas = list(ex.map(_un_feed, tareas))
    res = []
    for sec, lista in feeds.items():
        for fuente, url, tipo in lista:
            _, cons, notas = leidas[unicas_url[url]]
            res.append((sec, dict(cons, fuente=fuente), [dict(n, fuente=fuente) if n["fuente"] == leidas[unicas_url[url]][1]["fuente"] else n for n in notas]))
    limite = ahora()
    RADAR_NOTAS[:] = [n for sec, _, notas in res if sec in ("conflictos", "politica/mundo") for n in notas]   # 17-11-2026: radar
    for sec, cons, notas in res:
        secs[sec]["consultadas"].append(cons)
        h0 = VENTANA_H.get(sec, 72)
        filtro = FILTRO.get(sec)
        for n in notas:
            n = dict(n, titulo=sin_mojibake(n["titulo"]), resumen=sin_mojibake(n["resumen"]))   # regla 187: RSS sin charset correcto
            if filtro and not filtro.search(n["titulo"] + " " + n["resumen"]):
                continue
            h = max([h0] + [hr for rx, _, hr in RESERVA.get(sec, []) if rx.search(n["titulo"] + " " + n["resumen"] + " " + n["fuente"])])
            if n["fecha"]:
                f = dt.datetime.strptime(n["fecha"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
                if not (limite - dt.timedelta(hours=h) <= f <= limite + dt.timedelta(hours=2)):
                    continue
            secs[sec]["notas"].append(n)
    for sec, v in secs.items():
        vistos, unicas = set(), []
        for n in sorted(v["notas"], key=lambda n: n["fecha"], reverse=True):
            k1, k2 = n["url"], _norm(n["titulo"])
            if k1 in vistos or k2 in vistos:
                continue
            vistos.update((k1, k2))
            unicas.append(n)
        elegidas = []
        for rx, cupo, _ in RESERVA.get(sec, []):
            elegidas += [n for n in unicas if n not in elegidas and rx.search(n["titulo"] + " " + n["resumen"] + " " + n["fuente"])][:cupo]
        elegidas += [n for n in unicas if n not in elegidas][:max(0, TOPE_SECCION - len(elegidas))]
        v["notas"] = sorted(elegidas, key=lambda n: n["fecha"], reverse=True)
    ok = sum(1 for _, c, _ in leidas if c["ok"])
    estado["titulares"] = {"ok": ok > 0, "hora": ahora().isoformat(timespec="seconds"), "url": "RSS públicos de los medios",
                           "error": "" if ok else "ningún RSS respondió", "intentos": 1, "feeds_ok": ok, "feeds": len(leidas)}
    return {"generado": ahora().isoformat(timespec="seconds"), "secciones": secs}


# ---------- vuelos de HOY con AeroDataBox (01-11-2026; cuenta gratuita de RapidAPI, secreto AERODATABOX_KEY) ----------
# Flightradar24 rechaza la lectura automática; AeroDataBox es un servicio hecho para programas. Plan gratuito: cupo mensual
# limitado → una sola lectura al día (la primera corrida), con tope mensual que se cuida solo (datos/aerodatabox-uso.json).
ADB_HOST = "aerodatabox.p.rapidapi.com"
# 01-11-2026: plan Basic gratuito = 400 unidades al mes y la consulta FIDS cuesta 2 → 6 consultas al día (12 unidades; 372 en un mes
# de 31 días). Santiago el día completo (2 ventanas de 12 h, el máximo por consulta); los 4 regionales, de 06:00 a 17:59 (el resto del día
# lo completan las demás fuentes y el itinerario habitual).
ADB_PLAN = [("SCL", "00:00", "11:59"), ("SCL", "12:00", "23:59"), ("PMC", "06:00", "17:59"), ("CCP", "06:00", "17:59"),
            ("ANF", "06:00", "17:59"), ("PUQ", "06:00", "17:59")]


def _adb_hora(t):
    m = re.search(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})", str(t or ""))
    return (m.group(1), m.group(2)) if m else ("", "")


ADB_LUGAR = {"MHC": "Mocopulli (Dalcahue, Chiloé)"}   # 03-11-2026 (Germán): AeroDataBox la rotula «Makmakhon-Kemp»


def _adb_tramos(x, sentido):
    """→ (aquí, allá): el movimiento en el aeropuerto consultado (su hora) y el del otro extremo (su aeropuerto).
    Sin tramo (withLeg=false) AeroDataBox entrega «movement»: el aeropuerto del otro extremo con la hora de aquí.
    Con tramo (withLeg=true) entrega «departure» y «arrival» completos (03-11-2026)."""
    if isinstance(x.get("movement"), dict):
        return x["movement"], x["movement"]
    dep, arr = x.get("departure") or {}, x.get("arrival") or {}
    return (dep, arr) if sentido == "departures" else (arr, dep)


def adb_filas(j, sentido):
    """Respuesta de AeroDataBox (departures / arrivals) → filas {vuelo, aerolinea, iata, lugar, fecha, hora_programada,
    hora_estimada, estado} en hora local, sin vuelos de carga."""
    out = []
    for x in (j or {}).get(sentido) or []:
        if not isinstance(x, dict) or x.get("isCargo"):
            continue
        mv, otro = _adb_tramos(x, sentido)
        ap = otro.get("airport") or {}
        fe, hp = _adb_hora((mv.get("scheduledTime") or {}).get("local"))
        _, he = _adb_hora((mv.get("revisedTime") or mv.get("runwayTime") or {}).get("local"))
        num = re.sub(r"\s+", "", str(x.get("number") or ""))
        if not (num and fe and hp):
            continue
        out.append({"vuelo": num, "aerolinea": str((x.get("airline") or {}).get("name") or ""),
                    "iata": str(ap.get("iata") or "")[:3], "lugar": ADB_LUGAR.get(str(ap.get("iata") or "")[:3], str(ap.get("municipalityName") or ap.get("name") or "")),
                    "fecha": fe, "hora_programada": hp, "hora_estimada": he if he != hp else "", "estado": str(x.get("status") or "")})
    return out


ADB_NOMBRE = {"SCL": "Santiago"}


def adb_desde_santiago(j, regional, hoy, desde="06:00", hasta="17:59"):
    """03-11-2026 (Germán: mejorar los vuelos). El cupo gratuito alcanza para leer los aeropuertos regionales de 06:00 a 17:59; los
    vuelos de la tarde y la noche quedaban fuera. Casi todos van o vienen de Santiago, y Santiago se lee el día completo con su tramo
    (withLeg=true): una salida de Santiago a Puerto Montt ES una llegada a Puerto Montt, con su hora allá. Sin costo extra de cupo.
    → {"salidas": [...], "llegadas": [...]} del aeropuerto `regional`, solo de hoy y fuera de la ventana ya leída."""
    out = {"salidas": [], "llegadas": []}
    for sentido, destino in (("departures", "llegadas"), ("arrivals", "salidas")):
        for x in (j or {}).get(sentido) or []:
            if not isinstance(x, dict) or x.get("isCargo") or isinstance(x.get("movement"), dict):
                continue
            aqui, alla = _adb_tramos(x, sentido)
            if str((alla.get("airport") or {}).get("iata") or "")[:3] != regional:
                continue
            fe, hp = _adb_hora((alla.get("scheduledTime") or {}).get("local"))
            _, he = _adb_hora((alla.get("revisedTime") or alla.get("runwayTime") or {}).get("local"))
            num = re.sub(r"\s+", "", str(x.get("number") or ""))
            if not (num and fe == hoy.isoformat() and hp) or desde <= hp <= hasta:
                continue
            out[destino].append({"vuelo": num, "aerolinea": str((x.get("airline") or {}).get("name") or ""), "iata": "SCL", "lugar": "Santiago",
                                 "fecha": fe, "hora_programada": hp, "hora_estimada": he if he != hp else "", "estado": str(x.get("status") or ""),
                                 "via": "tablero de Santiago"})
    return out


def vuelos_hoy(estado, hoy, previo=None, uso=None):
    """→ ({fecha, fuente, aeropuertos: {IATA: {salidas, llegadas}}} o None, uso del mes actualizado)."""
    k = os.environ.get("AERODATABOX_KEY", "").strip()
    mes = hoy.strftime("%Y-%m")
    uso = uso if isinstance(uso, dict) and uso.get("mes") == mes else {"mes": mes, "unidades": 0, "llamadas": 0}
    if not k:
        estado["vuelos_hoy"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "AeroDataBox",
                                "error": "sin secreto AERODATABOX_KEY (cuenta gratuita de RapidAPI)"}
        return None, uso
    if isinstance(previo, dict) and previo.get("fecha") == hoy.isoformat() and previo.get("aeropuertos"):
        estado["vuelos_hoy"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": "AeroDataBox",
                                "nota": "ya leído hoy (una lectura al día para cuidar el cupo gratuito)"}
        return previo, uso
    unidades = int(os.environ.get("AERODATABOX_UNIDADES", "2") or 2)   # costo de cada consulta en el plan
    tope = int(os.environ.get("AERODATABOX_TOPE_MES", "390") or 390)   # plan Basic: 400 (tope duro), con margen
    aer, faltan, scl = {}, [], []
    cab = {"X-RapidAPI-Key": k, "X-RapidAPI-Host": ADB_HOST}
    # Regla 738 (01-01-2027): con «HTTP 429» el cupo real de RapidAPI está lleno (no se reinicia el día 1, sino en la fecha
    # de la suscripción). Antes cada vuelta (cada 30 min) repetía las 6 consultas y gastaba el cupo propio en rechazos, hasta
    # dejar el mes entero sin vuelos. Ahora al primer 429 se corta la vuelta, no se cuenta como gasto y se espera 6 horas.
    pausa = str(uso.get("pausa_hasta") or "")
    if pausa and ahora().isoformat(timespec="seconds") < pausa:
        estado["vuelos_hoy"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "AeroDataBox",
                                "error": f"cupo de RapidAPI lleno (HTTP 429); próximo intento después de {pausa[:16]}",
                                "cupo_mes": f"{uso['unidades']} de {tope}"}
        return None, uso
    uso.pop("pausa_hasta", None)
    for c, d, h in ADB_PLAN:
        if uso.get("pausa_hasta"):
            faltan.append(f"{c} {d}-{h} (cupo de RapidAPI lleno)")
            continue
        if uso["unidades"] + unidades > tope:
            faltan.append(f"{c} {d}-{h} (cupo del mes)")
            continue
        url = (f"https://{ADB_HOST}/flights/airports/iata/{c}/{hoy.isoformat()}T{d}/{hoy.isoformat()}T{h}"
               f"?withLeg={'true' if c == 'SCL' else 'false'}&direction=Both&withCancelled=true&withCodeshared=true&withCargo=false&withPrivate=false&withLocation=false")
        # 01-11-2026: aquí NO se consulta el robots.txt. Ese archivo es para los robots que recorren páginas públicas; esta es una
        # API con contrato: Germán se suscribió al plan gratuito y cada consulta va con su clave personal (RapidAPI pone
        # «Disallow: /» a todos sus servidores de API, lo que dejaría la API pagada o gratuita inservible).
        j = pedir(url, estado, f"adb_{c}_{d[:2]}", espera=(0,), cabeceras=cab, limite=40)   # un solo intento: cada intento gasta cupo
        err = str(estado.get(f"adb_{c}_{d[:2]}", {}).get("error", "")) if j is None else ""
        if "429" in err:   # regla 738: cupo lleno, no es gasto; pausa de 6 horas
            uso["pausa_hasta"] = (ahora() + dt.timedelta(hours=6)).isoformat(timespec="seconds")
        else:
            uso["unidades"] += unidades
            uso["llamadas"] += 1
        if j is None:
            faltan.append(f"{c} {d}-{h}: {estado.get(f'adb_{c}_{d[:2]}', {}).get('error', '')}")
            continue
        a = aer.setdefault(c, {"salidas": [], "llegadas": []})
        a["salidas"] += adb_filas(j, "departures")
        a["llegadas"] += adb_filas(j, "arrivals")
        if c == "SCL":
            scl.append(j)
    # la tarde y la noche de los regionales, desde el tablero de Santiago (sin gastar cupo)
    for c, d, h in ADB_PLAN:
        if c == "SCL" or c not in aer:
            continue
        for j in scl:
            extra = adb_desde_santiago(j, c, hoy, d, h)
            for k in ("salidas", "llegadas"):
                ya = {(f["vuelo"], f["hora_programada"]) for f in aer[c][k]}
                aer[c][k] += [f for f in extra[k] if (f["vuelo"], f["hora_programada"]) not in ya]
                aer[c][k].sort(key=lambda f: f["hora_programada"])
        aer[c]["ventana"] = f"{d} a {h} (tablero propio) y el resto del día con los vuelos desde y hacia Santiago"
    n = sum(len(v) for a in aer.values() for v in a.values() if isinstance(v, list))
    estado["vuelos_hoy"] = {"ok": n > 0, "hora": ahora().isoformat(timespec="seconds"), "url": "AeroDataBox", "n": n,
                            "error": "; ".join(faltan[:6]), "cupo_mes": f"{uso['unidades']} de {tope}"}
    return ({"fecha": hoy.isoformat(), "fuente": "AeroDataBox", "aeropuertos": aer} if n else None), uso


# ---------- mercados y bitcoin (31-10-2026: el IPSA salía atrasado y el bitcoin faltaba) ----------
MERCADOS = [("^IPSA", "IPSA"), ("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"),
            ("BZ=F", "Petróleo Brent"), ("HG=F", "Cobre Comex"), ("BTC-USD", "Bitcoin")]
STOOQ = {"^IPSA": "^ipsa", "^GSPC": "^spx", "^IXIC": "^ndq", "^DJI": "^dji", "BZ=F": "cb.f", "HG=F": "hg.f", "BTC-USD": "btcusd"}
CNBC = {"^IPSA": ".IPSA", "^GSPC": ".SPX", "^IXIC": ".IXIC", "^DJI": ".DJI", "BZ=F": "@LCO.1", "HG=F": "@HG.1", "BTC-USD": "BTC.CM="}   # 3.ª fuente


def cierre_cnbc(j, hoy):
    """Servicio público de cotizaciones de CNBC → [(fecha, cierre)] con el último valor SOLO si es de un día anterior a hoy
    (fuera de horario es el cierre); con su variación del día como cierre previo calculado."""
    try:
        q = j["FormattedQuoteResult"]["FormattedQuote"][0]
        v = float(str(q.get("last") or "").replace(",", ""))
        f = dt.datetime.fromisoformat(str(q.get("last_time"))[:19]).date()
        pct = float(str(q.get("change_pct") or "0").replace("%", "").replace("+", "").replace(",", "") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    if f >= hoy or v <= 0:
        return []
    return [((f - dt.timedelta(days=1)).isoformat(), v / (1 + pct / 100.0)), (f.isoformat(), v)]


def cierres_yahoo(j, hoy):
    """Respuesta de la API de gráficos → [(fecha, cierre)] de días ANTERIORES a hoy (el de hoy puede estar abierto: no es cierre)."""
    r = ((j or {}).get("chart") or {}).get("result") or []
    if not r:
        return []
    r = r[0]
    off = int((r.get("meta") or {}).get("gmtoffset") or 0)
    ts = r.get("timestamp") or []
    cl = (((r.get("indicators") or {}).get("quote") or [{}])[0].get("close")) or []
    out = []
    for t, c in zip(ts, cl):
        if c is None:
            continue
        f = (dt.datetime.fromtimestamp(t, dt.timezone.utc) + dt.timedelta(seconds=off)).date()
        if f < hoy:
            out.append((f.isoformat(), float(c)))
    return out


def cierres_stooq(csv_txt, hoy):
    out = []
    for ln in (csv_txt or "").strip().splitlines()[1:]:
        p = ln.split(",")
        if len(p) >= 5 and re.match(r"\d{4}-\d{2}-\d{2}$", p[0]) and p[0] < hoy.isoformat():
            try:
                out.append((p[0], float(p[4])))
            except ValueError:
                pass
    return out


# 01-11-2026 · Yahoo, Stooq y CNBC prohíben por robots.txt la lectura automática: se suman fuentes OFICIALES hechas para programas.
FRED = {"^GSPC": "SP500", "^IXIC": "NASDAQCOM", "^DJI": "DJIA", "BZ=F": "DCOILBRENTEU"}   # Reserva Federal de St. Louis
BCCH_URL = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"   # Banco Central de Chile (cuenta gratuita)
BCCH_BUSCAR = {"^IPSA": r"\bIPSA\b|selectivo de acciones", "^GSPC": r"S\s*&\s*P\s*500|Standard\s*(&|and|y)\s*Poor", "^IXIC": r"nasdaq",
               "^DJI": r"dow\s*jones", "BZ=F": r"brent",
               "HG=F": r"precio.{0,40}cobre|cobre.{0,40}(BML|Londres|LME|refinado|US\$|d[oó]lar|libra)"}
BCCH_FUERA = re.compile(r"variaci|var\.|%|promedio|mensual|trimestral|anual|tasa|futuro|exporta|import|volumen|monto|"
                        r"encuesta|expectativ|factor|incidencia|operadores|proyecci", re.I)   # 01-11: «encuesta… factores: cobre» no es un precio
BCCH_DIAG = re.compile(r"ipsa|acciones|burs[aá]til|bolsa|dow|nasdaq|s\s*&\s*p|standard|brent|petr[oó]leo|wti|cobre", re.I)
_BCCH = {}


def cierres_fred_api(j, hoy):
    """API de FRED → [(fecha, valor)] de días anteriores a hoy (los días sin dato vienen con «.»)."""
    out = []
    for o in (j or {}).get("observations") or []:
        try:
            f, v = str(o.get("date"))[:10], float(o.get("value"))
        except (TypeError, ValueError):
            continue
        if re.match(r"\d{4}-\d{2}-\d{2}$", f) and f < hoy.isoformat():
            out.append((f, v))
    return sorted(out)


def cierres_fred_csv(txt, hoy):
    out = []
    for ln in (txt or "").strip().splitlines()[1:]:
        p = ln.split(",")
        if len(p) >= 2 and re.match(r"\d{4}-\d{2}-\d{2}$", p[0]) and p[0] < hoy.isoformat():
            try:
                out.append((p[0], float(p[1])))
            except ValueError:
                pass
    return sorted(out)


def cierres_bcch(j, hoy, negativos=False):
    """Servicio del Banco Central (SIETE) → [(fecha, valor)]; fechas «dd-mm-aaaa», solo observaciones con estado OK."""
    out = []
    for o in (((j or {}).get("Series") or {}).get("Obs") or []):
        m = re.match(r"(\d{2})-(\d{2})-(\d{4})$", str(o.get("indexDateString") or ""))
        if not m or str(o.get("statusCode", "OK")).upper() != "OK":
            continue
        try:
            v = float(str(o.get("value")).replace(",", "."))
        except (TypeError, ValueError):
            continue
        f = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        if f < hoy.isoformat() and (v > 0 or negativos):
            out.append((f, v))
    return sorted(out)


def bcch_elegir(infos):
    """Catálogo de series DIARIAS del Banco Central → {símbolo: (id, título)}: la primera serie cuyo título calza y no es una
    variación, un promedio ni un monto. Lo elegido queda en estado.json para revisarlo."""
    out = {}
    for sym, patron in BCCH_BUSCAR.items():
        for x in infos or []:
            t = f"{x.get('spanishTitle') or ''} {x.get('englishTitle') or ''}"
            if re.search(patron, t, re.I) and not BCCH_FUERA.search(t) and x.get("seriesId"):
                out[sym] = (x["seriesId"], (x.get("spanishTitle") or x.get("englishTitle") or "")[:120])
                break
    return out


def _bcch_auth():
    """El servicio REST del Banco Central pide el «API Key Token» de «Mi Cuenta» (vale un año); usuario y clave quedan como
    respaldo para cuentas antiguas. → texto para la dirección, o "" si no hay cuenta."""
    t = os.environ.get("BCCH_TOKEN", "").strip()
    if t:
        return "token=" + quote(t)
    u, pw = os.environ.get("BCCH_USER", "").strip(), os.environ.get("BCCH_PASS", "").strip()
    return f"user={quote(u)}&pass={quote(pw)}" if (u and pw) else ""


def bcch_series(estado):
    if "mapa" in _BCCH:
        return _BCCH["mapa"]
    auth = _bcch_auth()
    mapa = {}
    if auth:
        url = f"{BCCH_URL}?{auth}&function=SearchSeries&frequency=DAILY"
        if robots_permite(url, estado):
            infos = (pedir(url, estado, "bcch_catalogo", espera=(0, 30), limite=60) or {}).get("SeriesInfos") or []
            mapa = bcch_elegir(infos)
            _BCCH["infos"] = infos
            _BCCH["catalogo"] = [{"id": x.get("seriesId"), "titulo": x.get("spanishTitle"), "ultima": x.get("lastObservation")}
                                 for x in infos if isinstance(x, dict) and BCCH_DIAG.search(f"{x.get('spanishTitle')} {x.get('englishTitle')}")][:400]
        estado["bcch_series"] = {"ok": bool(mapa), "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central (catálogo)",
                                 "error": "" if mapa else "sin series que calcen", "elegidas": {k: list(v) for k, v in mapa.items()}}
    _BCCH["mapa"] = mapa
    return mapa


# ---------- historia diaria del Banco Central para los gráficos de www.cofrad.es (13-11-2026) ----------
# Germán: «agrega gráficos a la portada» y Dashboard Financiero de socios. Fuente: Base de Datos Estadísticos del Banco Central
# (sus términos permiten «consultar, reproducir, difundir, publicar o adaptar» la BDE citando la fuente). Cada serie trae su id
# conocido y, si ese id no responde, se busca en el catálogo diario por su título.
HISTORIA_BCCH = [
    ("dolar", "Dólar observado", "$", 2, "F073.TCO.PRE.Z.D", r"d[oó]lar observado"),
    ("uf", "Unidad de Fomento", "$", 2, "F073.UFF.PRE.Z.D", r"unidad de fomento"),
    ("euro", "Euro", "$", 2, "F072.CLP.EUR.N.O.D", r"\beuro\b"),
    ("yuan", "Yuan chino", "$", 2, "F072.CLP.CNY.N.O.D", r"yuan|renminbi"),   # 21-11-2026: mismo Banco Central que el dólar y el euro
    ("cobre", "Cobre (US$/libra)", "US$", 2, "F019.PPB.PRE.100.D", r"precio del cobre refinado"),
    ("tpm", "Tasa de Política Monetaria", "", 2, "F022.TPM.TIN.D001.NO.Z.D", r"tasa de pol[ií]tica monetaria"),
    # 20-11-2026 (Germán: al tocar un indicador de la sección 9, un gráfico con sus variaciones): series MENSUALES del mismo Banco Central
    # que da las cifras de esas tarjetas. Pueden ser negativas (IPC de un mes), por eso no pasan por el filtro «v > 0» de los diarios.
    ("utm", "Unidad Tributaria Mensual", "$", 0, "F073.UTR.PRE.Z.M", r"unidad tributaria mensual"),
    ("ipc", "IPC, variación mensual", "", 1, "F074.IPC.VAR.Z.Z.C.M", r"^IPC.*variaci[oó]n mensual"),
    # 02-12-2026 (regla 130, Germán: «Los "Indicadores económicos" están incompletos, faltan varios..... Esto es un error gravisimo»):
    # IPC 12 meses del mismo Banco Central, para que el sitio complete la tarjeta si la edición la pierde.
    # La búsqueda de respaldo va al catálogo MENSUAL (abajo) y excluye los subíndices (sin volátiles, bienes, servicios, alimentos...).
    # Serie oficial confirmada en el catálogo mensual del Banco Central el 02-12-2026: «General (empalme BCCh) | IPC Analíticos,
    # variación anual empalmada BCCh, base 2023 = 100» (última observación 01-10-2026). La base 2018 (F074...) dejó de actualizarse en 2023.
    ("ipc12", "IPC, variación en 12 meses", "", 1, "G073.IPC.V12.2023.M",
     r"^(?!.*(sin |SAE|vol[aá]til|bienes|servicios|transable|alimento|energ|subyacente|regi[oó]n|divisi|grupo|producto|fruta|verdura|combustible|tarifa|vivienda|transporte|salud|educaci))(IPC|[IÍ]ndice de precios al consumidor|General \(empalme).*(12 meses|anual|interanual)"),
    # (el IMACEC ya va en la historia por su propio camino: _BCCH["imacec_hist"], más abajo)
    # 22-12-2026 (regla 533, Germán: «En la sección N°9 de "Indicadores económicos" no está cargando el gráfico del "Desempleo"»):
    # era el único sin serie propia y dependía de mindicador.cl, que dejó de entregar los 13 meses. Ahora sale del mismo Banco
    # Central (tasa de desocupación nacional del INE, serie original, mensual). Sin id fijo: se busca en el catálogo mensual por su
    # título, solo la NACIONAL (fuera regiones, género, grupos de edad y series desestacionalizadas).
    # Serie confirmada en el catálogo mensual el 22-12-2026: «Tasa de desocupación, total (Desempleo) | No Ajustada | INE | Mensual |
    # Porcentaje», última observación 01-10-2026. Si deja de responder, se busca por el título y se valida contra la cifra del INE.
    ("desempleo", "Tasa de desocupación nacional (INE)", "", 1, "F049.DES.TAS.INE9.10.M",
     # (el título del catálogo puede traer un prefijo «Mercado laboral | …», por eso la búsqueda no exige que empiece ahí)
     r"^(?!.*(regi[oó]n|hombre|mujer|g[eé]nero|edad|a[nñ]os|j[oó]venes|desestacionaliz|ajustada estacional|\bsa\b|urbano|rural|gran santiago|desocupados|ocupados|fuerza)).*tasa de desocupaci[oó]n"),
]
HISTORIA_MENSUAL = {"utm", "ipc", "ipc12", "desempleo"}
HISTORIA_RANGO = {"desempleo": (2.0, 25.0)}   # regla 533: una tasa fuera de rango es otra serie, no se publica
# 21-11-2026 (Germán, sábado 09:32: «Hoy no se actualizaron los valores del Dólar, Euro y Yuan»): el Banco Central publica cada tarde
# el tipo de cambio que rige el día hábil siguiente (el viernes publica el del lunes, calculado con las operaciones del viernes).
# Para estas monedas se aceptan fechas futuras de hasta 5 días: así el sábado y el domingo se ve el valor nuevo, con su fecha.
HISTORIA_FUTURO = {"dolar", "euro", "yuan"}


def _titulo_hist(clave, x):
    """Regla 533: para el desempleo la búsqueda mira solo el NOMBRE de la serie (antes del «;»); lo que sigue describe el cuadro
    («Tasa de desocupación, nacional y por región, INE») y antes hacía descartar la serie nacional."""
    t = str(x.get("spanishTitle") or "")
    return re.split(r"[;|]", t)[0].strip() + (" | ajustada estacionalmente" if re.search(r"(?<!no )ajustada estacional", t, re.I) else "") \
        if clave == "desempleo" else t


def _ref_ine():
    try:
        t = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "indicadores.json"), encoding="utf-8")).get("tasa_desempleo") or {}
        return (str(t.get("fecha") or "")[:7], float(t.get("valor")))
    except Exception:
        return None


def desempleo_calza(datos, ref="?"):
    """Regla 533: la cifra del mes de la tarjeta (INE vía datos/indicadores.json) calza a ±0,15 puntos con la serie."""
    ref = _ref_ine() if ref == "?" else ref
    mes = {f[:7]: v for f, v in datos}
    return bool(ref and ref[0] in mes and abs(mes[ref[0]] - ref[1]) <= 0.15)


def desempleo_validado(cand, auth, estado, hoy):
    """Regla 533: → (seriesId, datos) de la primera candidata cuya cifra del mes de la tarjeta (datos/indicadores.json, INE) calza
    a ±0,15 puntos. Sin cifra de referencia no se publica nada: mejor sin gráfico que con la serie equivocada."""
    ref = _ref_ine()
    probadas = []
    for x in cand:
        sid = x.get("seriesId")
        url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={quote(sid)}&firstdate={(hoy - dt.timedelta(days=760)).isoformat()}&lastdate={hoy.isoformat()}"
        datos = cierres_bcch(pedir(url, estado, "historia_desempleo", espera=(0, 30), limite=45), hoy + dt.timedelta(days=1), True)
        mes = {f[:7]: v for f, v in datos}
        ok = desempleo_calza(datos, ref)
        probadas.append(f"{sid} · {(x.get('spanishTitle') or '')[:90]} · {ref and mes.get(ref[0])} vs {ref and ref[1]} · {'OK' if ok else 'no'}")
        if ok:
            estado["historia_desempleo_validacion"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central", "probadas": probadas}
            return sid, datos
    estado["historia_desempleo_validacion"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central",
                                               "error": "ninguna candidata calza con la cifra del INE" if ref else "sin cifra de referencia del INE", "probadas": probadas}
    return "", []


def historia_bcch(estado, hoy, dias=400):
    """→ {"fecha", "fuente", "series": {clave: {"nombre", "prefijo", "decimales", "id", "datos": [[fecha, valor], ...]}}}"""
    auth = _bcch_auth()
    if not auth:
        estado["historia_bcch"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central", "error": "sin BCCH_TOKEN"}
        return None
    desde = (hoy - dt.timedelta(days=dias)).isoformat()
    infos = None
    out = {}
    for clave, nombre, pre, dec, sid, patron in HISTORIA_BCCH:
        datos = []
        for intento in ((sid,) if sid else ()) + (None,):
            if intento is None:
                if clave in HISTORIA_MENSUAL:   # 02-12-2026 (regla 130): una serie mensual nunca está en el catálogo diario
                    if "infos_m" not in _BCCH:
                        url_m = f"{BCCH_URL}?{auth}&function=SearchSeries&frequency=MONTHLY"
                        _BCCH["infos_m"] = ((pedir(url_m, estado, "bcch_catalogo_mensual_hist", espera=(0, 30), limite=90) or {}).get("SeriesInfos") or []) \
                            if robots_permite(url_m, estado) else []
                    fuente_cat = _BCCH["infos_m"]
                else:
                    if infos is None:
                        bcch_series(estado)
                        infos = _BCCH.get("infos") or []
                    fuente_cat = infos
                cand = [x for x in fuente_cat if re.search(patron, _titulo_hist(clave, x), re.I)
                        and (clave in HISTORIA_MENSUAL or not BCCH_FUERA.search(x.get("spanishTitle") or ""))
                        and x.get("seriesId") and x.get("seriesId") != sid]
                _ult = lambda x: "-".join(reversed(str(x.get("lastObservation") or "01-01-1900")[:10].split("-")))
                cand.sort(key=_ult, reverse=True)   # 02-12-2026: primero la serie vigente (la base 2018 dejó de actualizarse)
                if clave == "desempleo":   # regla 533: primero «nacional», luego las que no vienen de un cuadro por edad o género
                    cand.sort(key=lambda x: ("nacional" not in str(x.get("spanishTitle") or "").lower(),
                                             bool(re.search(r"edad|g[eé]nero|sexo", str(x.get("spanishTitle") or ""), re.I))))
                cand = [x for x in cand if _ult(x) >= (hoy - dt.timedelta(days=120)).isoformat()] or cand
                estado[f"historia_{clave}_catalogo"] = ({"ok": bool(cand), "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central (catálogo)",
                                                                 "candidatos": [f"{x.get('seriesId')} · {x.get('spanishTitle')} · {x.get('lastObservation')}" for x in cand[:8]],
                                                                 "ipc_en_catalogo": [f"{x.get('seriesId')} · {x.get('spanishTitle')} · {x.get('lastObservation')}"
                                                                                     for x in fuente_cat if re.search(r"\bIPC\b|precios al consumidor", x.get("spanishTitle") or "", re.I)][:60],
                                                                 # regla 533: qué títulos de desocupación trae el catálogo, para corregir la búsqueda sin adivinar
                                                                 "desocupacion_en_catalogo": [f"{x.get('seriesId')} · {x.get('spanishTitle')} · {x.get('lastObservation')}"
                                                                                              for x in fuente_cat if re.search(r"tasa.{0,30}desocupa|desocupa.{0,30}tasa", x.get("spanishTitle") or "", re.I)][:40]})
                if not cand:
                    break
                if clave == "desempleo":   # regla 533: se prueban hasta 6 candidatas y queda la que calza con la cifra oficial del INE
                    intento, datos = desempleo_validado(cand[:6], auth, estado, hoy)
                    if datos:
                        sid = intento
                    break
                intento = cand[0]["seriesId"]
            desde_k = (hoy - dt.timedelta(days=760)).isoformat() if clave in HISTORIA_MENSUAL else desde   # 25 meses: el IPC a 12 meses se calcula con 24
            url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={quote(intento)}&firstdate={desde_k}&lastdate={hoy.isoformat()}"
            datos = cierres_bcch(pedir(url, estado, f"historia_{clave}", espera=(0, 30), limite=45), hoy + dt.timedelta(days=6 if clave in HISTORIA_FUTURO else 1), clave in HISTORIA_MENSUAL)
            if datos and clave == "desempleo" and not desempleo_calza(datos):   # regla 533: el id conocido también se valida
                estado["historia_desempleo_validacion"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central",
                                                           "error": f"{intento}: no calza con la cifra del INE, se busca en el catálogo"}
                datos = []
            if datos:
                sid = intento
                break
        if datos and clave in HISTORIA_RANGO:
            lo, hi = HISTORIA_RANGO[clave]
            if not all(lo <= v <= hi for _, v in datos):
                estado[f"historia_{clave}_rango"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central",
                                                     "error": f"{sid}: valores fuera de {lo}-{hi}, no se publica"}
                datos = []
        if datos:
            out[clave] = {"nombre": nombre, "prefijo": pre, "decimales": dec, "id": sid, "datos": [[f, round(v, 4)] for f, v in datos]}
    if _BCCH.get("imacec_hist"):   # 24-11-2026: variación anual del Imacec, calculada en imacec() con la serie del Banco Central
        out["imacec"] = {"nombre": "Imacec, variación anual", "prefijo": "", "decimales": 1, "id": IMACEC_BCCH, "datos": _BCCH["imacec_hist"]}
    estado["historia_bcch"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central (historia diaria)",
                               "error": "" if out else "ninguna serie respondió", "series": {k: len(v["datos"]) for k, v in out.items()}}
    return {"fecha": hoy.isoformat(), "fuente": "Banco Central de Chile (Base de Datos Estadísticos)", "series": out} if out else None


# ---------- tasas mensuales del Banco Central (03-11-2026; Germán: «Créditos hipotecarios: septiembre 2026 · ¿noviembre?») ----------
# La hipotecaria, el consumo, el BCU-10 y la TPM son promedios MENSUALES que el Banco Central publica ~6 semanas después. Con la
# cuenta gratuita (BCCH_TOKEN) se leen solas cada día: el mes nuevo aparece el mismo día que se publica, sin depender de la tarea.
TASAS_BUSCAR = {
    "hipotecaria": re.compile(r"vivienda.*(UF|reajustable)|(UF|reajustable).*vivienda|hipotecari", re.I),
    "consumo": re.compile(r"consumo", re.I),
    "bcu10": re.compile(r"(BCU|BTU).{0,40}10|10.{0,10}a[nñ]os.*(UF|BCU|BTU)", re.I),
    "tpm": re.compile(r"pol[ií]tica monetaria|\bTPM\b", re.I),
}
TASAS_DIAG = re.compile(r"vivienda|hipotec|consumo|pol[ií]tica monetaria|\bTPM\b|BCU|BTU|tasa", re.I)


TASAS_SERIES = {   # elegidas del catálogo oficial el 03-11-2026 (datos/tasas-bcch-catalogo.json)
    "hipotecaria": ("F022.VIV.TIP.MA03.UF.Z.M", "Tasa de interés promedio créditos de vivienda, más de 3 años (UF)"),
    "consumo": ("F022.CON.TIP.Z.NO.Z.M", "Tasa de interés promedio créditos de consumo, total (en pesos)"),
}
EEE_TPM = {0: "F089.TPM.TAS.11.M", 5: "F089.TPM.TAS.26.M", 11: "F089.TPM.TAS.14.M", 23: "F089.TPM.TAS.15.M"}   # Encuesta de Expectativas


def _mas_meses(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) + n
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


def tasas_bcch(estado, hoy):
    """Promedios MENSUALES oficiales (hipotecaria UF y consumo, últimos 24 meses) y la TPM esperada de la Encuesta de Expectativas
    Económicas (en el mes y a 5, 11 y 23 meses), con la cuenta gratuita del Banco Central. → dict o None."""
    auth = _bcch_auth()
    if not auth:
        return None
    desde = f"{hoy.year - 2}-01-01"
    out = {"fecha": hoy.isoformat(), "fuente": "Banco Central de Chile (Base de Datos Estadísticos)", "series": {}}
    for k, (sid, nombre) in TASAS_SERIES.items():
        url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={sid}&firstdate={desde}&lastdate={hoy.isoformat()}"
        obs = cierres_bcch(pedir(url, estado, f"tasas_{k}", espera=(0, 30), limite=60), hoy + dt.timedelta(days=1))
        if obs:
            out["series"][k] = {"id": sid, "nombre": nombre, "datos": [[f[:7], round(v, 2)] for f, v in obs]}
    eee = {}
    for h, sid in EEE_TPM.items():
        url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={sid}&firstdate={hoy.year - 1}-01-01&lastdate={hoy.isoformat()}"
        obs = cierres_bcch(pedir(url, estado, f"tasas_eee_{h}", espera=(0, 30), limite=60), hoy + dt.timedelta(days=1))
        if obs:
            eee[h] = obs[-1]
    if eee:
        mes = max(f for f, _ in eee.values())[:7]
        out["tpm_esperada"] = {"encuesta": mes, "trayectoria": [[_mas_meses(mes, h), round(v, 2)] for h, (f, v) in sorted(eee.items()) if f[:7] == mes],
                               "fuente": "Encuesta de Expectativas Económicas (Banco Central de Chile)",
                               "url": "https://www.bcentral.cl/web/banco-central/areas/encuestas-economicas/encuesta-expectativas-economicas"}
    return out if (out["series"] or eee) else None


def tasas_catalogo(estado):
    """Catálogo MENSUAL del Banco Central → las series candidatas de cada tasa (diagnóstico en datos/tasas-bcch-catalogo.json)."""
    auth = _bcch_auth()
    if not auth:
        return []
    url = f"{BCCH_URL}?{auth}&function=SearchSeries&frequency=MONTHLY"
    if not robots_permite(url, estado):
        return []
    infos = (pedir(url, estado, "bcch_catalogo_mensual", espera=(0, 30), limite=90) or {}).get("SeriesInfos") or []
    sale = [{"id": x.get("seriesId"), "titulo": x.get("spanishTitle"), "ultima": x.get("lastObservation")}
            for x in infos if isinstance(x, dict) and (TASAS_DIAG.search(f"{x.get('spanishTitle')}") or str(x.get("seriesId") or "").startswith("F089."))]
    return sorted(sale, key=lambda x: not str(x["id"] or "").startswith("F089."))   # 19-11-2026: la Encuesta de Expectativas primero (no la corta el tope)


CATALOGO_DESDE = "2026-11-19"   # el catálogo de antes de esta fecha no traía las series de la Encuesta de Expectativas (PIB)


def catalogo_viejo(salida):
    try:
        f = str((json.load(open(os.path.join(salida, "tasas-bcch-catalogo.json"), encoding="utf-8")) or {}).get("fecha") or "")
    except (OSError, ValueError):
        return True
    return f < CATALOGO_DESDE


def cierres_mindicador(j, hoy):
    out = []
    for o in (j or {}).get("serie") or []:
        f = str(o.get("fecha") or "")[:10]
        try:
            v = float(o.get("valor"))
        except (TypeError, ValueError):
            continue
        if re.match(r"\d{4}-\d{2}-\d{2}$", f) and f < hoy.isoformat():
            out.append((f, v))
    return sorted(out)


# 23-11-2026 · Germán: «Los mercados (o bolsas mundiales) no se actualizaron hoy, tienen datos del 20 de Noviembre (este error es
# gravísimo...)». A las 07:00 del lunes FRED aún no publicaba el cierre del viernes del S&P 500 ni del Nasdaq (salieron con el del 19-11).
# LarrainVial (robots.txt lo permite) muestra el último valor y su variación: con la Bolsa de Nueva York CERRADA ese valor es el cierre
# del último día hábil de Nueva York. Abierta, no se usa (sería un valor en curso, no un cierre).
LV_NOMBRE = {"^GSPC": "S&P 500", "^IXIC": "NASDAQ COMP"}
FERIADOS_NY = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
               "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}
_LV = {}


def _habil_ny(f):
    return f.weekday() < 5 and f.isoformat() not in FERIADOS_NY


def cierre_larrainvial(sym, estado, clave):
    """[(fecha anterior, cierre anterior), (fecha, cierre)] del S&P 500 o el Nasdaq, solo con Nueva York cerrada."""
    from zoneinfo import ZoneInfo
    ny = dt.datetime.now(ZoneInfo("America/New_York"))
    hm = ny.strftime("%H:%M")
    if _habil_ny(ny.date()) and "09:30" <= hm < "16:15":
        return []
    f = ny.date() if (_habil_ny(ny.date()) and hm >= "16:15") else ny.date() - dt.timedelta(days=1)
    for _ in range(10):
        if _habil_ny(f):
            break
        f -= dt.timedelta(days=1)
    if "t" not in _LV:
        h = pedir("https://mercados.larrainvial.com/", estado, clave + "_larrainvial", como="text", espera=(0, 15), limite=40)
        _LV["t"] = re.sub(r"\s+", " ", html_a_texto(h or "").replace("&amp;", "&"))
    m = re.search(r"(?<![A-Z&])" + re.escape(LV_NOMBRE[sym]) + r"[\s|]+(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?)[\s|%]+([+\-−]?\s?\d{1,2},\d{1,2})(?!\d)", _LV["t"])
    if not m:
        return []
    v = float(m.group(1).replace(".", "").replace(",", "."))
    pct = float(m.group(2).replace("−", "-").replace(" ", "").replace(",", "."))
    if v <= 0 or abs(pct) >= 25:
        return []
    a = f - dt.timedelta(days=1)
    while not _habil_ny(a):
        a -= dt.timedelta(days=1)
    return [(a.isoformat(), v / (1 + pct / 100.0)), (f.isoformat(), v)]


def _fuentes_mercado(sym, hoy, estado, clave):
    """La cascada de cada índice, en orden: (nombre de la fuente, función que trae los cierres). Las cuentas gratuitas solo
    se usan si su secreto está guardado en GitHub; todas pasan por el robots.txt del sitio."""
    L = [("Yahoo Finance", lambda u: cierres_yahoo(pedir(u, estado, clave, espera=(0, 30), limite=30), hoy),
          f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(sym)}?range=10d&interval=1d")]
    if sym in STOOQ:
        L.append(("Stooq", lambda u: cierres_stooq(pedir(u, estado, clave + "_stooq", como="texto", espera=(0, 30), limite=45), hoy),
                  f"https://stooq.com/q/d/l/?s={quote(STOOQ[sym])}&i=d"))
    if sym in CNBC:
        L.append(("CNBC", lambda u: cierre_cnbc(pedir(u, estado, clave + "_cnbc", espera=(0, 30), limite=30), hoy),
                  f"https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols={quote(CNBC[sym])}"
                  "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1"))
    if sym in LV_NOMBRE:
        L.append(("LarrainVial", lambda u, s_=sym: cierre_larrainvial(s_, estado, clave), "https://mercados.larrainvial.com/"))
    desde = (hoy - dt.timedelta(days=15)).isoformat()
    k = os.environ.get("FRED_API_KEY", "").strip()
    if sym in FRED and k:
        L.append(("FRED (Reserva Federal de St. Louis)", lambda u: cierres_fred_api(pedir(u, estado, clave + "_fred", espera=(0, 30), limite=30), hoy),
                  f"https://api.stlouisfed.org/fred/series/observations?series_id={FRED[sym]}&api_key={quote(k)}&file_type=json"
                  f"&observation_start={desde}"))
    if sym in FRED:
        L.append(("FRED (Reserva Federal de St. Louis)", lambda u: cierres_fred_csv(pedir(u, estado, clave + "_fredcsv", como="texto", espera=(0, 30), limite=30), hoy),
                  f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={FRED[sym]}&cosd={desde}"))
    auth = _bcch_auth()
    if sym in BCCH_BUSCAR and auth:
        def _bc(u=None):
            sid = (bcch_series(estado).get(sym) or ("", ""))[0]
            if not sid:
                return []
            return cierres_bcch(pedir(f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={quote(sid)}"
                                      f"&firstdate={desde}&lastdate={hoy.isoformat()}", estado, clave + "_bcch", espera=(0, 30), limite=45), hoy)
        L.append(("Banco Central de Chile", _bc, f"{BCCH_URL}?function=GetSeries"))
    if sym == "HG=F":
        L.append(("Banco Central de Chile (vía mindicador.cl)",
                  lambda u: cierres_mindicador(pedir(u, estado, clave + "_mindicador", espera=(0, 30), limite=30), hoy),
                  "https://mindicador.cl/api/libra_cobre"))
    return L


def mercados(estado, hoy):
    """[{nombre, valor, variacion_pct, fecha (último CIERRE), fuente}]. Cada índice recorre su cascada (hasta 7 fuentes) y se
    queda con la primera que trae dos cierres; si dos fuentes traen fechas distintas, gana la más reciente."""
    out, usadas, intentadas = [], set(), []
    for sym, nom in MERCADOS:
        clave = "mercado_" + re.sub(r"[^a-z0-9]", "", sym.lower())
        mejor = None
        for fuente, traer, u0 in _fuentes_mercado(sym, hoy, estado, clave):
            intentadas.append(fuente)
            if not robots_permite(u0, estado):
                estado.setdefault(clave, {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": ocultar(u0), "error": _motivo_robots(u0)})
                continue
            try:
                c = traer(u0)
            except Exception as ex:   # noqa: BLE001 — una fuente rota pasa a la siguiente
                estado[clave + "_error"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": fuente, "error": type(ex).__name__}
                c = []
            if len(c) >= 2 and (not mejor or c[-1][0] > mejor[1][-1][0]):
                mejor = (fuente, c)
                if c[-1][0] >= (hoy - dt.timedelta(days=1)).isoformat():
                    break   # ya es el cierre de ayer: no hace falta seguir
        if mejor:
            fuente, c = mejor
            (f0, v0), (f1, v1) = c[-2], c[-1]
            # 01-11-2026: el cobre del Banco Central (directo o vía mindicador) es el de Londres, no el de Comex
            nombre = "Cobre (Bolsa de Metales de Londres)" if (sym == "HG=F" and "Banco Central" in fuente) else nom
            out.append({"nombre": nombre, "valor": round(v1, 2), "variacion_pct": round((v1 / v0 - 1) * 100, 2), "fecha": f1, "fuente": fuente})
            usadas.add(fuente)
    estado["mercados"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": " / ".join(dict.fromkeys(intentadas)) or "mercados",
                          "error": "" if out else "sin cierres", "intentos": 1, "n": len(out), "fuentes_usadas": sorted(usadas)}
    return out


def con_anteriores(nuevos, previo, hoy, dias=6):
    """01-11-2026: si una fuente se cae en esta corrida (FRED respondió HTTP 500 de madrugada), no se pierde el cierre que trajo una
    corrida anterior: se conserva con SU fecha (el diario muestra la fecha de cada cierre), si no tiene más de «dias» días."""
    nuevos = list(nuevos or [])
    tengo = {x.get("nombre") for x in nuevos}
    for x in ((previo or {}).get("mercados") or []):
        if isinstance(x, dict) and x.get("nombre") not in tengo and str(x.get("fecha") or "") >= (hoy - dt.timedelta(days=dias)).isoformat():
            nuevos.append(dict(x, conservado=True))
    return nuevos


def bitcoin(estado, hoy):
    """Precio del bitcoin en dólares: Coinbase (precio spot) y, si falla, CoinGecko. → {bitcoin_usd, bitcoin_fecha, bitcoin_fuente}"""
    j = pedir("https://api.coinbase.com/v2/prices/BTC-USD/spot", estado, "bitcoin", espera=(0, 30), limite=30)
    try:
        v = float(((j or {}).get("data") or {}).get("amount"))
        return {"bitcoin_usd": round(v, 2), "bitcoin_fecha": hoy.isoformat(), "bitcoin_fuente": "Coinbase"}
    except (TypeError, ValueError):
        pass
    j = pedir("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_last_updated_at=true",
              estado, "bitcoin_coingecko", espera=(0, 30), limite=30)
    try:
        b = j["bitcoin"]
        f = dt.datetime.fromtimestamp(int(b["last_updated_at"]), TZ).date()
        return {"bitcoin_usd": round(float(b["usd"]), 2), "bitcoin_fecha": f.isoformat(), "bitcoin_fuente": "CoinGecko"}
    except (KeyError, TypeError, ValueError):
        return None




# ---------- 02-11-2026: sismos, calidad del aire y Fórmula 1 ----------
# Ese día la tarea programada no pudo leer NINGUNA página (web_fetch pedía un permiso que nadie aprueba de madrugada): estas
# tres quedaron sin dato. GitHub las lee de APIs abiertas y gratuitas, respetando el robots.txt de cada sitio.
AIRE_CIUDADES = (("santiago", "Santiago"), ("concepcion", "Concepción"), ("temuco", "Temuco"), ("puerto-montt", "Puerto Montt"),
                 # 03-11-2026 (Germán marcó «Aire: sin medición publicada» en Arica, Antofagasta y La Serena): las 9 ciudades del pronóstico
                 ("arica", "Arica"), ("iquique", "Iquique"), ("antofagasta", "Antofagasta"), ("la-serena", "La Serena"), ("valparaiso-y-vina-del-mar", "Valparaíso"),
                 ("punta-arenas", "Punta Arenas"),
                 # 10-12-2026: las 4 ciudades nuevas del pronóstico (Calama, Rancagua, Chillán y Valdivia)
                 ("calama", "Calama"), ("rancagua", "Rancagua"), ("chillan", "Chillán"), ("valdivia", "Valdivia"))


def _km(a, b, c, d):
    import math
    r = math.radians
    x = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 12742 * math.asin(min(1.0, math.sqrt(x)))


def aire_waqi(estado, token=None):
    """03-11-2026: calidad del aire MEDIDA (estaciones del SINCA del Ministerio del Medio Ambiente, publicadas por el Índice Mundial
    de Calidad del Aire, aqicn.org) con la clave gratuita de Germán (secreto WAQI_TOKEN). Sin clave, nada. Solo una estación a
    menos de 25 km de la ciudad. Es una API con contrato y clave personal (como AeroDataBox): su robots.txt no aplica."""
    token = (token if token is not None else os.environ.get("WAQI_TOKEN", "")).strip()
    if "token=" in token:   # 03-11-2026: si se pegó la dirección completa, se usa solo lo que va después de «token=»
        token = token.split("token=", 1)[1]
    token = re.split(r"[&\s/]", token)[0]
    if not token:
        estado["aire_waqi"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "api.waqi.info",
                               "error": "sin secreto WAQI_TOKEN (clave gratuita de aqicn.org)"}
        return None
    out, malas = [], []
    for slug, la, lo in [c for c in CIUDADES if c[0] in dict(AIRE_CIUDADES)]:
        j = pedir(f"https://api.waqi.info/feed/geo:{la};{lo}/?token={token}", estado, f"aire_waqi_{slug}", espera=(0, 5))
        estado.get(f"aire_waqi_{slug}", {}).pop("url", None)   # la dirección lleva la clave: no se guarda
        x = waqi_ciudad(j, slug, la, lo)
        if not x:   # 03-11-2026: la búsqueda «más cercana» devolvió Lima para Santiago; se busca por nombre y se exige < 25 km
            nom = dict(AIRE_CIUDADES)[slug]
            js = pedir(f"https://api.waqi.info/search/?keyword={quote(nom.split(' ')[0] if slug != 'punta-arenas' else nom)}&token={token}",
                       estado, f"aire_waqi_busca_{slug}", espera=(0, 5))
            estado.get(f"aire_waqi_busca_{slug}", {}).pop("url", None)
            cand = []
            for r in ((js or {}).get("data") or []) if isinstance(js, dict) and js.get("status") == "ok" else []:
                uid = r.get("uid") if isinstance(r, dict) else None
                st = (r.get("station") or {}) if isinstance(r, dict) else {}
                try:
                    km = _km(la, lo, float(st["geo"][0]), float(st["geo"][1]))
                except (KeyError, TypeError, ValueError, IndexError):
                    continue
                if uid and km <= 25:
                    cand.append((km, uid))
            estado.setdefault(f"aire_waqi_busca_{slug}", {})["cerca"] = len(cand)
            for _, uid in sorted(cand)[:3]:
                ju = pedir(f"https://api.waqi.info/feed/@{uid}/?token={token}", estado, f"aire_waqi_uid_{slug}", espera=(0,))
                x = waqi_ciudad(ju, slug, la, lo)
                estado.get(f"aire_waqi_uid_{slug}", {}).pop("url", None)
                if not x:
                    estado.setdefault(f"aire_waqi_uid_{slug}", {}).setdefault("motivos", []).append(waqi_motivo(ju, la, lo))
                if x:
                    break
        (out.append(x) if x else malas.append(dict(AIRE_CIUDADES)[slug]))
        if not x and f"aire_waqi_{slug}" in estado:   # 03-11-2026: por qué no sirvió (sin la clave), para revisarlo en estado.json
            estado[f"aire_waqi_{slug}"]["motivo"] = waqi_motivo(j, la, lo)
    estado["aire_waqi"] = {"ok": bool(out), "hora": ahora().isoformat(timespec="seconds"), "url": "api.waqi.info",
                           "n": len(out), "error": ("sin estación cercana o sin dato: " + ", ".join(malas)) if malas else ""}
    if not out:
        return None
    # 04-12-2026 (regla 145): la Skill del diario busca la calidad del aire como «aire» en estado.json; desde el cambio a aqicn.org el
    # robot solo la anotaba como «aire_waqi» y la edición se quedaba sin el aire de las ciudades ni el KPI «Aire en Santiago».
    estado["aire"] = {"ok": True, "hora": estado["aire_waqi"]["hora"], "url": "api.waqi.info", "origen": "WAQI", "n": len(out)}
    return {"fecha": ahora().date().isoformat(), "fuente": "SINCA (Ministerio del Medio Ambiente) vía Índice Mundial de Calidad del Aire (aqicn.org)",
            "ciudades": out}


def waqi_motivo(j, la, lo):
    """Explicación corta de por qué una respuesta de aqicn.org no se usó (la clave nunca aparece)."""
    if not isinstance(j, dict):
        return "sin respuesta"
    if j.get("status") != "ok":
        return ocultar(f"estado {j.get('status')}: {str(j.get('data') or j.get('message') or '')[:80]}")
    d = j.get("data") if isinstance(j.get("data"), dict) else {}
    geo = (d.get("city") or {}).get("geo")
    try:
        km = round(_km(la, lo, float(geo[0]), float(geo[1])))
    except (TypeError, ValueError, IndexError):
        km = None
    return f"aqi={d.get('aqi')!r} · estación «{(d.get('city') or {}).get('name')}» a {km} km · medición {(d.get('time') or {}).get('s')}"


def waqi_ciudad(j, slug, la, lo):
    d = (j or {}).get("data") if isinstance(j, dict) and j.get("status") == "ok" else None
    if not isinstance(d, dict) or not isinstance(d.get("aqi"), (int, float)):
        return None
    geo = ((d.get("city") or {}).get("geo") or [None, None])
    try:
        if _km(la, lo, float(geo[0]), float(geo[1])) > 25:
            return None
    except (TypeError, ValueError, IndexError):
        return None
    hora = str((d.get("time") or {}).get("s") or "")
    if hora[:10] and hora[:10] < (ahora().date() - dt.timedelta(days=1)).isoformat():   # medición vieja: no sirve como «hoy»
        return None
    aqi = int(round(d["aqi"]))
    return {"nombre": dict(AIRE_CIUDADES)[slug], "aqi_us": aqi, "categoria": _categoria_aqi(aqi), "pm25": None,
            "hora": hora[11:16], "medido": hora[:16], "estacion": str((d.get("city") or {}).get("name") or ""),
            "url": str((d.get("city") or {}).get("url") or "https://aqicn.org/")}


def _no_permitido(url, estado, clave):
    if robots_permite(url, estado):
        return False
    estado[clave] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": url, "error": "robots.txt no lo permite"}
    return True


CSN_CATALOGO = "https://www.sismologia.cl/sismicidad/catalogo/{f:%Y/%m}/{f:%Y%m%d}.html"
_RX_CSN = re.compile(r'<tr[^>]*>\s*<td>\s*<a[^>]*>\s*(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s*</a>\s*<br\s*/?>\s*([^<]*?)\s*</td>\s*'
                     r'<td>[^<]*</td>\s*<td>\s*(-?\d+(?:\.\d+)?)\s*<br\s*/?>\s*(-?\d+(?:\.\d+)?)\s*</td>\s*'
                     r'<td>\s*(\d+(?:\.\d+)?)\s*km\s*</td>\s*<td[^>]*>\s*(\d+(?:\.\d+)?)', re.S)


def sin_mojibake(t):
    """10-12-2026 (regla 187): la página del CSN no declara su codificación y llegaba «ToltÃ©n» en vez de «Toltén»."""
    def arreglar(m):
        try:
            return m.group(0).encode("latin-1").decode("utf-8")
        except UnicodeError:
            return m.group(0)
    return re.sub(r"(?:[\u00c2\u00c3][\u0080-\u00bf])+", arreglar, t or "")


def csn_filas(html):
    """Tabla «Sismos por día» del Centro Sismológico Nacional → [(fecha_local, ref, lat, lon, prof, mag)]."""
    import html as _h
    return [(f, " ".join(sin_mojibake(_h.unescape(ref)).replace(",", " ").split()), float(la), float(lo), float(pr), float(mg))
            for f, ref, la, lo, pr, mg in _RX_CSN.findall(html or "")]


def sismos(estado, momento=None):
    """04-12-2026 (Germán: «no ha registrado ningún sismo en Chile los últimos 3 días»): desde el 01-12 el catálogo del USGS dejó de
    recibir los sismos de Chile (0 en 3 días, mientras el Centro Sismológico Nacional registraba decenas) y el boletín decía «No hubo
    sismos». La fuente principal es ahora el catálogo oficial del CSN (Universidad de Chile), páginas por día UTC de hoy, ayer y
    anteayer (cubren 30 horas); el USGS queda solo de respaldo. → CSV fecha_local,lat,lon,profundidad_km,magnitud,referencia."""
    momento = momento or ahora()
    utc = momento.astimezone(dt.timezone.utc)
    desde_local = (utc - dt.timedelta(hours=30)).astimezone(TZ).strftime("%Y-%m-%d %H:%M:%S")
    filas, leidas = {}, 0
    for k in range(3):
        f = (utc - dt.timedelta(days=k)).date()
        url = CSN_CATALOGO.format(f=f)
        if _no_permitido(url, estado, "sismos_csn"):
            break
        h = pedir(url, estado, f"sismos_csn_{k}", como="texto")
        if h is None:
            continue
        leidas += 1
        for fl, ref, la, lo, pr, mg in csn_filas(h):
            if fl >= desde_local and mg >= 2.5:
                filas[(fl, la, lo)] = f"{fl},{la:.3f},{lo:.3f},{pr:.1f},{mg:.1f},{ref}"
    if leidas:
        estado["sismos"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": CSN_CATALOGO.format(f=utc.date()),
                            "origen": "CSN", "paginas": leidas, "filas": len(filas)}
        return "fecha_local,lat,lon,profundidad_km,magnitud,referencia\n" + "".join(v + "\n" for _, v in sorted(filas.items(), reverse=True))
    # respaldo: catálogo mundial del USGS (no trae los sismos menores de Chile y puede atrasarse)
    desde = (utc - dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%S")
    url = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&orderby=time&minmagnitude=2.5"
           f"&minlatitude=-57&maxlatitude=-17&minlongitude=-80&maxlongitude=-65&starttime={desde}")
    if _no_permitido(url, estado, "sismos"):
        return None
    j = pedir(url, estado, "sismos")
    if j is None:
        return None
    estado["sismos"]["origen"] = "USGS"
    return sismos_csv(j)


def sismos_csv(j):
    filas = ["fecha_local,lat,lon,profundidad_km,magnitud,referencia"]
    for f in (j or {}).get("features") or []:
        p, c = f.get("properties") or {}, (f.get("geometry") or {}).get("coordinates") or []
        if len(c) < 3 or not isinstance(p.get("time"), (int, float)) or not isinstance(p.get("mag"), (int, float)):
            continue
        t = dt.datetime.fromtimestamp(p["time"] / 1000, dt.timezone.utc).astimezone(TZ)
        filas.append(f"{t:%Y-%m-%d %H:%M:%S},{c[1]:.3f},{c[0]:.3f},{float(c[2] or 0):.1f},{p['mag']:.1f},")
    return "\n".join(filas) + "\n"


def _categoria_aqi(v):
    for tope, nombre in ((50, "Buena"), (100, "Moderada"), (150, "Dañina para grupos sensibles"), (200, "Dañina"), (300, "Muy dañina")):
        if v <= tope:
            return nombre
    return "Peligrosa"


def aire(estado):
    """Índice de calidad del aire (escala US) y PM2,5 de ahora, del modelo europeo CAMS vía Open-Meteo (gratis, sin clave)."""
    sel = [c for c in CIUDADES if c[0] in dict(AIRE_CIUDADES)]
    url = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=" + ",".join(str(c[1]) for c in sel)
           + "&longitude=" + ",".join(str(c[2]) for c in sel) + "&current=us_aqi,pm2_5&timezone=America%2FSantiago")
    if _no_permitido(url, estado, "aire"):
        return None
    j = pedir(url, estado, "aire")
    return aire_json(j, sel) if j is not None else None


def aire_json(j, sel):
    lista = j if isinstance(j, list) else [j]
    out = []
    for (slug, _, _), x in zip(sel, lista):
        cur = (x or {}).get("current") or {}
        aqi, pm = cur.get("us_aqi"), cur.get("pm2_5")
        if not isinstance(aqi, (int, float)):
            continue
        out.append({"nombre": dict(AIRE_CIUDADES)[slug], "aqi_us": int(round(aqi)), "categoria": _categoria_aqi(aqi),
                    "pm25": round(pm, 1) if isinstance(pm, (int, float)) else None, "hora": str(cur.get("time") or "")[11:16],
                    "url": "https://open-meteo.com/en/docs/air-quality-api"})
    if not out:
        return None
    return {"fecha": ahora().date().isoformat(), "fuente": "Open-Meteo (modelo CAMS de Copernicus, estimación)", "ciudades": out}


def f1(estado, hoy):
    """Campeonato de pilotos (top 10) con la fecha de la última carrera, de Jolpica (continuación abierta de la base Ergast)."""
    base = f"https://api.jolpi.ca/ergast/f1/{hoy.year}"
    if _no_permitido(base + "/driverstandings.json", estado, "f1"):
        return None
    j = pedir(base + "/driverstandings.json", estado, "f1")
    try:
        L = j["MRData"]["StandingsTable"]["StandingsLists"][0]
        ronda, ds = L["round"], L["DriverStandings"]
    except (TypeError, KeyError, IndexError):
        if j is not None:
            estado["f1"].update(ok=False, error="sin tabla en la respuesta")
        return None
    fecha = ""
    r = pedir(f"{base}/{ronda}/races.json", estado, "f1_carrera")
    try:
        carrera = r["MRData"]["RaceTable"]["Races"][0]
        fecha, gp = carrera["date"], carrera.get("raceName", "")
    except (TypeError, KeyError, IndexError):
        gp = ""
    filas = []
    for x in ds[:10]:
        d = x.get("Driver") or {}
        eq = ((x.get("Constructors") or [{}])[0] or {}).get("name", "")
        filas.append([str(x.get("position", "")), f"{d.get('givenName', '')} {d.get('familyName', '')}".strip(), eq, str(x.get("points", ""))])
    if len(filas) < 3 or not fecha:
        return None
    return {"nombre": "Fórmula 1", "tablas": [{"nombre": f"Campeonato de pilotos · top 10 (tras la ronda {ronda})", "columnas": ["Pos", "Piloto", "Equipo", "Puntos"],
            "valor_col": 3, "fuente": "Jolpica F1 (base de datos abierta Ergast)", "url": base + "/driverstandings/", "fecha": fecha,
            "gp": gp, "filas": filas}]}

# ---------- 14-11-2026 · «7 pilares»: gasto del Gobierno Central por función (DIPRES, pesos de 2025), una vez al mes ----------
DIPRES_FUNCIONAL = "https://www.dipres.gob.cl/598/articles-45401_doc_pdf_Funcional2.pdf"


def gasto_funcional(estado, salida, hoy):
    """PDF oficial de la DIPRES (no publica planilla) → datos/gasto-funcional.json {anios: {año: {código: millones}}, nombres}.
    Se lee una vez al mes (la DIPRES suma un año a mediados de año). Si algo falla, queda el archivo anterior."""
    ruta = os.path.join(salida, "gasto-funcional.json")
    try:
        prev = json.load(open(ruta, encoding="utf-8"))
        if str(prev.get("consultado") or "")[:7] == hoy.isoformat()[:7]:
            estado["gasto_funcional"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": DIPRES_FUNCIONAL, "nota": "ya leído este mes"}
            return None
    except Exception:   # noqa: BLE001
        prev = None
    if _no_permitido(DIPRES_FUNCIONAL, estado, "gasto_funcional"):
        return None
    try:
        import io
        import pdfplumber
        r = requests.get(DIPRES_FUNCIONAL, headers={"User-Agent": UA}, timeout=60)
        r.raise_for_status()
        anios, nombres = {}, {}
        fila = re.compile(r"^(7\d{0,3})\s+(.+?)\s+((?:-?[\d.]+\s+){5,}-?[\d.]+)\s*$")
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            for pg in pdf.pages:
                cols = []
                for ln in (pg.extract_text() or "").split("\n"):
                    ln = ln.strip()
                    if re.fullmatch(r"(?:(?:19|20)\d\d\s+){3,}(?:19|20)\d\d", ln):
                        cols = [int(x) for x in ln.split()]
                        continue
                    m = fila.match(ln)
                    if not (m and cols):
                        continue
                    vals = [int(x.replace(".", "")) if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})*|-?\d+", x) else None for x in m.group(3).split()]
                    if len(vals) != len(cols) or None in vals:
                        continue
                    nombres.setdefault(m.group(1), re.sub(r"\s+", " ", m.group(2)).strip())
                    for a_, v in zip(cols, vals):
                        anios.setdefault(str(a_), {})[m.group(1)] = v
        clave = ("7", "707", "709", "7102", "7045", "7046", "7104", "706", "7106", "7105", "7041")   # 14-11: 7046 entra a Conectividad
        if len(anios) < 30 or not all(all(c in v for c in clave) for v in anios.values()):
            raise ValueError(f"PDF con {len(anios)} años o sin las partidas de los 7 pilares")
        estado["gasto_funcional"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": DIPRES_FUNCIONAL,
                                     "desde": min(anios), "hasta": max(anios)}
        return {"fuente": "Dirección de Presupuestos (DIPRES), Clasificación funcional de erogaciones del Gobierno Central Total, millones de pesos de 2025",
                "url": DIPRES_FUNCIONAL, "unidad": "millones de pesos de 2025", "desde": min(anios), "hasta": max(anios),
                "consultado": hoy.isoformat(), "anios": dict(sorted(anios.items())), "nombres": nombres}
    except Exception as ex:   # noqa: BLE001
        estado["gasto_funcional"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": DIPRES_FUNCIONAL,
                                     "error": f"{type(ex).__name__}: {str(ex)[:160]}"}
        return None


# ---------- 16-11-2026: avisos PAGADOS del Panel de www.cofrad.es ----------
# Germán registra en el Panel a las empresas que pagan publicidad. El sitio publica los avisos vigentes (solo datos públicos: nunca
# contacto, email, teléfono, RUT ni montos) en /publicidad.json; aquí se copian a datos/publicidad.json para que la Skill los sume a
# los banners del diario. Solo pasan los avisos cuyos botones cuentan el clic en el sitio (/ir/…).
PUBLICIDAD_PANEL = "https://www.cofrad.es/publicidad.json"
RE_IR_PANEL = re.compile(r"^https://www\.cofrad\.es/ir/[a-z0-9][a-z0-9-]{0,60}\?b=[12]&o=diario$")


def publicidad_panel(estado):
    j = pedir(PUBLICIDAD_PANEL, estado, "publicidad_panel", espera=(0, 20))
    if not isinstance(j, dict) or not isinstance(j.get("avisos"), list) or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(j.get("fecha") or "")):
        if isinstance(estado.get("publicidad_panel"), dict) and estado["publicidad_panel"].get("ok"):
            estado["publicidad_panel"].update(ok=False, error="respuesta sin el formato esperado")
        return None
    avisos = [a for a in j["avisos"] if isinstance(a, dict) and RE_IR_PANEL.match(str(a.get("boton1_web") or ""))][:40]
    estado["publicidad_panel"]["n"] = len(avisos)
    return {"fecha": j["fecha"], "generado": str(j.get("generado") or "")[:30], "avisos": avisos}


def escribir(ruta, contenido):
    if contenido is None or contenido == "":
        return False
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False, indent=1))
    return True


# ---------- ESPEJO DE LECTURAS (05-11-2026; Germán: «agrega un LOOP… e itera con varias páginas alternativas») ----------
# En la tarea programada, web_fetch rechaza casi todas las direcciones fijas (PROVENANCE_REQUIRED) y el código de la tarea no tiene
# red. GitHub sí la tiene: lee aquí, respetando el robots.txt de cada sitio, lo mismo que la tarea necesita y lo deja en datos/:
#   · fixtures/: las respuestas JSON que `recolectar.py --fixtures` ya sabe interpretar (ESPN golf/tenis/F1/NBA/fútbol, MET Norway,
#     Wikipedia «un día como hoy», mindicador, Yahoo Finanzas del IPSA…): mismo nombre que usa recolectar (sha256 de la dirección).
#   · paginas/: el TEXTO de las páginas fijas (Armada, IQAir, Flight-Status, Banco Central, Senado…) y de las que la tarea anotó como
#     fallidas el día anterior (pedidos/ultimo.json): la tarea las lee con Read en vez de web_fetch.
import gzip
import hashlib

ESPN_S = "https://site.api.espn.com/apis/site/v2/sports"
LIGAS = ("chi.1", "chi.copa_chi", "conmebol.libertadores", "conmebol.sudamericana", "fifa.worldq.conmebol", "uefa.champions", "eng.1", "esp.1", "ita.1")
MET = ((-18.48, -70.31), (-23.65, -70.40), (-29.90, -71.25), (-33.05, -71.61), (-33.45, -70.67), (-36.83, -73.05), (-38.74, -72.59), (-41.47, -72.94),
       (-53.16, -70.92))


def urls_recolectar(f):
    """Las direcciones exactas que pide `recolectar.py` para la fecha f (deben calzar letra por letra: el nombre del archivo es su hash)."""
    u = [f"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat={la:.2f}&lon={lo:.2f}" for la, lo in MET]
    u += [f"https://mindicador.cl/api/{x}/{f.year}" for x in ("dolar", "euro", "uf", "utm")] + ["https://mindicador.cl/api"]
    ini = (f.replace(day=1) - dt.timedelta(days=1)).replace(day=1)   # 06-11-2026: yuan (serie_cny), primer día del mes anterior
    u.append(f"https://api.frankfurter.dev/v1/{ini - dt.timedelta(days=7)}..{f}?base=USD&symbols=CNY")
    u.append(f"https://api.wikimedia.org/feed/v1/wikipedia/es/onthisday/all/{f:%m}/{f:%d}")
    u += [f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=5d&interval=1d"
          for s in ("%5EIPSA", "%5EGSPC", "%5EIXIC", "%5EDJI", "BZ%3DF", "HG%3DF", "BTC-USD")]
    u += [f"{ESPN_S}/golf/{t}/scoreboard" for t in ("pga", "eur", "liv", "lpga")]
    u += [f"{ESPN_S}/tennis/{t}/rankings" for t in ("atp", "wta")]
    u += ["https://site.api.espn.com/apis/v2/sports/racing/f1/standings", "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings",
          # 13-11-2026: tercera disciplina con tabla (NFL de septiembre a enero, NHL de octubre a abril)
          "https://site.api.espn.com/apis/v2/sports/football/nfl/standings", "https://site.api.espn.com/apis/v2/sports/hockey/nhl/standings"]
    u += [f"{ESPN_S}/tennis/{t}/scoreboard" for t in ("atp", "wta")]
    for d in (f - dt.timedelta(days=3 if f.weekday() == 0 else 2), f - dt.timedelta(days=7)):
        u += [f"{ESPN_S}/soccer/{l}/scoreboard?dates={d:%Y%m%d}-{f:%Y%m%d}" for l in LIGAS]
    return list(dict.fromkeys(u))


def nombre_fixture(url):
    return hashlib.sha256(url.encode()).hexdigest()[:16] + ".json"


# ---------- GOLF: siempre el último torneo TERMINADO (19-11-2026) ----------
# Germán, 19-11 18:00 (captura): «falta el gráfico de Golf». A las 07:30 el torneo de la semana (The RSM Classic) estaba programado,
# todos en E, y `recolectar.py` tomó ese torneo: gráfico vacío y posiciones 1, 2, 3 que no existían. La regla de Germán (control de
# calidad, 22-10 y 31-10) es el resultado FINAL del último torneo terminado y, desde la ronda 2, el marcador «tras la ronda N».
# Si el torneo del marcador de ESPN no sirve así, el espejo deja en su lugar el último terminado del calendario de ESPN
# (scoreboard?dates=AAAAMMDD de su primer día) y datos/golf.json con las posiciones con empate («T4»), como las publica el PGA Tour.
GOLF_TOURS = {"pga": "PGA Tour", "eur": "DP World Tour", "liv": "LIV Golf", "lpga": "LPGA"}


def _golf_ev(data):
    evs = (data or {}).get("events") if isinstance(data, dict) else None
    ev = evs[0] if isinstance(evs, list) and evs and isinstance(evs[0], dict) else {}
    comp = (ev.get("competitions") or [{}])[0] if isinstance(ev.get("competitions"), list) and ev.get("competitions") else {}
    comp = comp if isinstance(comp, dict) else {}
    stat = comp.get("status") or ev.get("status") or {}
    st = stat.get("type") if isinstance(stat, dict) else None
    return ev, comp, st if isinstance(st, dict) else {}


def golf_terminado(data):
    ev, comp, st = _golf_ev(data)
    return bool(ev) and bool(comp.get("competitors")) and (st.get("completed") is True or st.get("state") == "post")


def golf_publicable(data):
    """Terminado, o en pausa con una ronda 2 o posterior completa («Round 2 - Play Complete»). Nunca programado ni a medias."""
    if golf_terminado(data):
        return True
    ev, comp, st = _golf_ev(data)
    m = re.search(r"round\s*(\d)\s*-\s*play complete", str(st.get("description") or ""), re.I)
    return bool(ev) and bool(comp.get("competitors")) and st.get("state") == "in" and bool(m) and int(m.group(1)) >= 2


def _iso_utc(t):
    try:
        x = dt.datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        return x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def golf_ultimo_terminado(data, pedir_json, momento):
    """El último torneo del calendario de ESPN que ya terminó (el más reciente primero; si ese no terminó, por lluvia, el anterior).
    pedir_json(fecha_inicio) → JSON del scoreboard de esa semana o None. → (json, None) o (None, motivo)."""
    ev, _, _ = _golf_ev(data)
    ligas = (data or {}).get("leagues") if isinstance(data, dict) else None
    cal = (ligas[0] or {}).get("calendar") if isinstance(ligas, list) and ligas and isinstance(ligas[0], dict) else None
    cands = []
    for c in cal if isinstance(cal, list) else []:
        if not isinstance(c, dict) or str(c.get("id")) == str(ev.get("id")):
            continue
        ini, fin = _iso_utc(c.get("startDate")), _iso_utc(c.get("endDate"))
        if ini and fin and fin <= momento:
            cands.append((fin, ini, str(c.get("id"))))
    if not cands:
        return None, "sin torneos terminados en el calendario de ESPN"
    for fin, ini, cid in sorted(cands, reverse=True)[:3]:
        j = pedir_json(ini)
        if j and golf_terminado(j) and str(_golf_ev(j)[0].get("id")) == cid:
            return j, None
    return None, "el calendario no entregó un torneo terminado"


def _a_par(s):
    s = str(s or "").strip().upper()
    if s in ("E", "PAR", "EVEN"):
        return 0
    m = re.fullmatch(r"([+-]?)(\d{1,3})", s)
    return (-int(m.group(2)) if m.group(1) == "-" else int(m.group(2))) if m else None


def golf_posiciones(competidores, terminado):
    """Filas ordenadas con su posición como la publica el PGA Tour: empates «T4»; con el torneo terminado el ganador es 1 aunque
    haya ganado en desempate (los que perdieron el desempate quedan 2 o «T2»). Solo cuentan los que jugaron todas las rondas, en
    bloque desde el primero; los demás: «CUT» (2 rondas de 4) o «—» (retiro o descalificación)."""
    filas = []
    for c in competidores if isinstance(competidores, list) else []:
        if not isinstance(c, dict):
            continue
        a = c.get("athlete") if isinstance(c.get("athlete"), dict) else {}
        sc = c.get("score")
        sc = sc.get("displayValue") if isinstance(sc, dict) else sc
        rondas = sum(1 for l in (c.get("linescores") or []) if isinstance(l, dict) and (l.get("value") is not None or l.get("displayValue")))
        orden = c.get("order") or c.get("sortOrder") or 999
        pais = ((a.get("flag") or {}).get("alt") if isinstance(a.get("flag"), dict) else "") or ""
        filas.append({"orden": int(orden) if str(orden).isdigit() else 999, "jugador": a.get("displayName") or a.get("fullName") or "?",
                      "pais": "CHI" if pais.lower() == "chile" else pais, "score": str(sc if sc is not None else ""), "par": _a_par(sc), "rondas": rondas})
    filas.sort(key=lambda x: x["orden"])
    maxr = max((x["rondas"] for x in filas), default=0)
    bloque = []
    for x in filas:
        if maxr and x["rondas"] == maxr and x["par"] is not None:
            bloque.append(x)
        else:
            break
    gan = bloque[0] if terminado and bloque else None
    for x in filas:
        if any(x is y for y in bloque):
            if x is gan:
                x["pos"] = "1"
                continue
            mejores = 1 if gan is not None and x["par"] == gan["par"] else sum(1 for y in bloque if y["par"] < x["par"])
            iguales = sum(1 for y in bloque if y["par"] == x["par"] and y is not gan)
            x["pos"] = f"T{mejores + 1}" if iguales > 1 else str(mejores + 1)
        else:
            x["pos"] = "CUT" if x["rondas"] == 2 and maxr >= 4 else "—"
    return filas


def golf_resumen(data, tour):
    """Lo que la tarea necesita del torneo de un JSON de ESPN: nombre, fechas, estado y marcador (10 primeros con sus empates, más
    los chilenos), sin pasar de 12 filas por empates largos."""
    ev, comp, st = _golf_ev(data)
    if not ev:
        return None
    term = golf_terminado(data)
    filas = golf_posiciones(comp.get("competitors"), term)
    num = lambda p: int(re.sub(r"\D", "", p) or 999)
    top = [x for x in filas if x["pos"] not in ("CUT", "—") and num(x["pos"]) <= 10]
    if len(top) > 12:
        top = top[:10]
    chilenos = [x for x in filas if x["pais"] == "CHI" and not any(x is y for y in top)]
    fecha = lambda t: (_iso_utc(t).date().isoformat() if _iso_utc(t) else None)
    url = next((l.get("href") for l in ev.get("links") or [] if isinstance(l, dict) and l.get("href")), "")
    return {"torneo": ev.get("name") or "", "tour": GOLF_TOURS.get(tour, tour), "id": str(ev.get("id") or ""), "inicio": fecha(ev.get("date")),
            "fin": fecha(ev.get("endDate")), "estado": st.get("description") or "", "terminado": term,
            "campeon": (top[0]["jugador"] if term and top and top[0]["pos"] == "1" else None),
            "leaderboard": [{k: x[k] for k in ("pos", "jugador", "pais", "score")} for x in top + chilenos],
            "fuente": "ESPN", "url": url}


def golf_fixture(url, txt, pedir_texto, momento):
    """Para el scoreboard de golf de un circuito: si el torneo no es publicable, el fixture pasa a ser el del último terminado.
    → (texto_para_el_fixture, resumen_para_golf.json)."""
    tour = url.rstrip("/").split("/")[-2]
    try:
        data = json.loads(txt)
    except ValueError:
        return txt, None
    semana = golf_resumen(data, tour)
    if golf_publicable(data):
        return txt, {"semana": semana, "ultimo_final": semana if golf_terminado(data) else None, "fixture": "el torneo de la semana"}

    def pedir_json(ini):
        t = pedir_texto(f"{url}?dates={ini:%Y%m%d}")
        try:
            return json.loads(t or "")
        except ValueError:
            return None
    alt, motivo = golf_ultimo_terminado(data, pedir_json, momento)
    if alt is None:
        return txt, {"semana": semana, "ultimo_final": None, "fixture": "el torneo de la semana (sin reemplazo)", "motivo": motivo}
    return json.dumps(alt, ensure_ascii=False), {"semana": semana, "ultimo_final": golf_resumen(alt, tour), "fixture": "el último torneo terminado"}


ESPEJO = [   # (archivo, dirección, qué es) · las direcciones fijas que Germán autorizó y que web_fetch rechaza en la tarea
    ("armada-avisos", "https://meteoarmada.directemar.cl/", "Avisos de marejadas y temporales de la Armada"),
    ("directemar-marejadas", "https://www.directemar.cl/aviso-de-marejadas-0", "Aviso de marejadas vigente: vigencia, horas de mayor intensidad y recomendaciones (DIRECTEMAR)"),
    ("bcentral-inicio", "https://www.bcentral.cl/inicio", "Banco Central: portada (TPM, indicadores, publicaciones)"),
    ("larrainvial-mercados", "https://mercados.larrainvial.com/", "IPSA y mercados (LarrainVial)"),
    ("fmi-pib-chile", "https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/CHL", "FMI: crecimiento del PIB de Chile"),
    ("espn-nba-noticias", "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news", "NBA: noticias (ESPN)"),
    ("espn-tenis-noticias", "https://site.api.espn.com/apis/site/v2/sports/tennis/atp/news", "Tenis: noticias (ESPN)"),
    ("espn-golf-noticias", "https://site.api.espn.com/apis/site/v2/sports/golf/pga/news", "Golf: noticias (ESPN, PGA Tour)"),
    ("espn-rugby-noticias", "https://site.api.espn.com/apis/site/v2/sports/rugby/164205/news", "Rugby: noticias (ESPN, Mundial)"),
    ("espn-wta-noticias", "https://site.api.espn.com/apis/site/v2/sports/tennis/wta/news", "Tenis femenino: noticias (ESPN)"),
] + [(f"iqair-{s}", u, f"Calidad del aire: {n}") for s, n, u in (
    ("arica", "Arica", "https://www.iqair.com/chile/arica-y-parinacota/arica"),
    ("iquique", "Iquique", "https://www.iqair.com/chile/tarapaca/iquique"),
    ("antofagasta", "Antofagasta", "https://www.iqair.com/chile/antofagasta/antofagasta"),
    ("la-serena", "La Serena", "https://www.iqair.com/chile/coquimbo/la-serena"),
    ("valparaiso", "Valparaíso y Viña del Mar", "https://www.iqair.com/chile/valparaiso/vina-del-mar"),
    ("santiago", "Santiago", "https://www.iqair.com/chile/santiago-metropolitan/santiago"),
    ("concepcion", "Concepción", "https://www.iqair.com/chile/biobio/concepcion"),
    ("temuco", "Temuco", "https://www.iqair.com/chile/araucania/temuco"),
    ("puerto-montt", "Puerto Montt", "https://www.iqair.com/chile/los-lagos/puerto-montt"),
    ("punta-arenas", "Punta Arenas", "https://www.iqair.com/chile/magallanes/punta-arenas"),
    ("calama", "Calama", "https://www.iqair.com/chile/antofagasta/calama"),   # 10-12-2026: ciudades nuevas del pronóstico
    ("rancagua", "Rancagua", "https://www.iqair.com/chile/o-higgins/rancagua"),
    ("chillan", "Chillán", "https://www.iqair.com/chile/biobio/chillan"),
    ("valdivia", "Valdivia", "https://www.iqair.com/chile/los-rios/valdivia"))
] + [(f"flight-status-{c}-{t}", f"https://flight-status.com/airport/{c}-{t}/", f"Vuelos {c.upper()} ({'salidas' if t == 'departures' else 'llegadas'})")
     for c in ("scl", "anf", "ccp", "pmc", "puq") for t in ("departures", "arrivals")]
PEDIDOS_MAX = 40
LENTOS = ("iqair.com",)
LENTOS_PAUSA = 15
PAUSA_SITIO = {"tablademareas.com": 2}   # 08-11-2026: 30 páginas de oleaje seguidas: una cada 2 s


MESES_CORTOS = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12}
RUMBOS = {"N": 0, "NNE": 22, "NE": 45, "ENE": 68, "E": 90, "ESE": 112, "SE": 135, "SSE": 158, "S": 180, "SSW": 202, "SW": 225, "WSW": 248,
          "W": 270, "WNW": 292, "NW": 315, "NNW": 338}


def oleaje_de_texto(texto, hoy):
    """Del texto de la página de oleaje de tablademareas (bloques «08 NOV · Domingo … OLEAJE MÁXIMO | 2,1 m … 0 h SW 2,1 m …»)
    → [{fecha, ola_max_m, direccion, direccion_grados}] desde hoy, o []."""
    out = []
    partes = re.split(r"\n\s*(\d{1,2}) (ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)\s*\n", "\n" + str(texto or ""))
    for i in range(1, len(partes) - 2, 3):
        dia, mes, cuerpo = int(partes[i]), MESES_CORTOS[partes[i + 1]], partes[i + 2]
        m = re.search(r"OLEAJE M[ÁA]XIMO\s*\|\s*(\d+(?:[.,]\d+)?)\s*m", cuerpo)
        if not m:
            continue
        anio = hoy.year + (1 if mes < hoy.month - 6 else 0) - (1 if mes > hoy.month + 6 else 0)
        try:
            f = dt.date(anio, mes, dia)
        except ValueError:
            continue
        if f < hoy:
            continue
        rumbos = re.findall(r"\n\s*\d{1,2} h\s*\n\s*([NSEW]{1,3})\s*\n", cuerpo)
        dom = max(set(rumbos), key=rumbos.count) if rumbos else None
        fila = {"fecha": f.isoformat(), "ola_max_m": round(float(m.group(1).replace(",", ".")), 1)}
        if dom in RUMBOS:
            fila.update(direccion=dom, direccion_grados=RUMBOS[dom])
        if 0 < fila["ola_max_m"] < 20 and all(x["fecha"] != fila["fecha"] for x in out):
            out.append(fila)
    return out


def oleaje_desde_espejo(estado, salida, hoy):
    """08-11-2026: con las páginas de oleaje del espejo arma oleaje.json (los 30 puertos), si el modelo marino no se pudo leer."""
    carpeta = os.path.join(salida, "paginas")
    out = {}
    for n in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else []:
        mm = re.match(r"^oleaje-([a-z0-9-]+)\.txt\.gz$", n)
        if not mm:
            continue
        try:
            import gzip
            filas = oleaje_de_texto(gzip.open(os.path.join(carpeta, n), "rt", encoding="utf-8").read(), hoy)
        except (OSError, ValueError):
            filas = []
        if filas:
            out[mm.group(1)] = filas
    if not out:
        return None
    estado["oleaje"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": "https://tablademareas.com (páginas de oleaje)",
                        "n": len(out), "nota": "modelo marino no permitido por robots.txt: se usan las páginas de tablademareas"}
    return {"fuente": "tablademareas.com (pronóstico de oleaje, leído por GitHub)", "url": "https://tablademareas.com/cl",
            "generado": ahora().isoformat(timespec="minutes"), "puertos": out}


# 20-11-2026 05:34 · Germán: un lector, marino, avisó que DIRECTEMAR publicaba un aviso de marejadas (https://www.directemar.cl/aviso-de-marejadas-0)
# y la edición del 19-11 decía «Sin avisos de marejadas vigentes»: el aviso salió el 18-11 a las 10:30 para el 20 al 23-11 y la tarea solo mostraba
# los que ya estaban en curso. Desde hoy GitHub deja en datos/marejadas.json cada aviso de la portada de meteoarmada (sector, tipo, emisión y enlace)
# con el texto del aviso de DIRECTEMAR (número, días, horas de mayor intensidad y recomendaciones), y la tarea publica todo aviso que no haya terminado.
MAREJADA_RX = re.compile(r"marejada|bravez|temporal|oleaje", re.I)
FECHA_AVISO_RX = re.compile(r"^(\d{2})/(\d{2})/(\d{4})\s+(\d{1,2}):(\d{2})$")
DIA_MES_RX = re.compile(r"\b(\d{1,2})\s+de\s+(" + "|".join(MESES_ES) + r")\b", re.I)
DIA_SEMANA_RX = re.compile(r"\b(lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s+(\d{1,2})\b", re.I)


def _norm_aviso(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).split()


def _fecha_cercana(dia, mes, hoy):
    """El día «dia» del mes «mes» (1 a 12) más cercano a hoy (un aviso de fines de diciembre puede seguir en enero)."""
    mejor = None
    for anio in (hoy.year - 1, hoy.year, hoy.year + 1):
        try:
            f = dt.date(anio, mes, dia)
        except ValueError:
            continue
        if mejor is None or abs((f - hoy).days) < abs((mejor - hoy).days):
            mejor = f
    return mejor


def _dias_del_aviso(texto, hoy):
    """Días que nombra el texto del aviso («viernes 20 de noviembre», «lunes 23»): → (desde, hasta) o (None, None)."""
    dias = []
    for m in DIA_MES_RX.finditer(texto):
        f = _fecha_cercana(int(m.group(1)), MESES_ES.index(m.group(2).lower()) + 1, hoy)
        if f:
            dias.append(f)
    meses = [f.month for f in dias] or [hoy.month]
    for m in DIA_SEMANA_RX.finditer(texto):   # «lunes 23» sin mes: el mes de los otros días del aviso (o el siguiente si el día es menor)
        d = int(m.group(2))
        cands = [_fecha_cercana(d, mm, hoy) for mm in set(meses + [meses[-1] % 12 + 1])]
        cands = [c for c in cands if c and (not dias or abs((c - min(dias)).days) <= 15)]
        if cands:
            dias.append(min(cands, key=lambda c: abs((c - (min(dias) if dias else hoy)).days)))
    dias = sorted(set(d for d in dias if abs((d - hoy).days) <= 40))
    return (dias[0], dias[-1]) if dias else (None, None)


def marejadas_de_texto(armada, directemar, hoy, ahora_iso=None):
    """Avisos de marejadas desde el texto de la portada de meteoarmada y de la página de DIRECTEMAR. → dict para datos/marejadas.json."""
    avisos = []
    lineas = [x.strip() for x in (armada or "").splitlines()]
    for i, l in enumerate(lineas):
        m = FECHA_AVISO_RX.match(l)
        if not m:
            continue
        try:
            emitido = dt.datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), int(m.group(4)), int(m.group(5)))
        except ValueError:
            continue
        if not 0 <= (hoy - emitido.date()).days <= 10:   # solo avisos de los últimos 10 días (uno viejo no se publica como vigente)
            continue
        cerca = [lineas[k] for k in range(max(0, i - 2), min(len(lineas), i + 3)) if k != i and lineas[k]]
        tipo = next((x for x in cerca if MAREJADA_RX.search(x) and len(x) < 90 and not x.startswith("Ver ")), None)
        if not tipo:
            continue
        sector = next((x for x in cerca if x != tipo and not MAREJADA_RX.search(x) and not x.lower().startswith(("ver ", "avisos ")) and 4 < len(x) < 140), "")
        url = next((u for x in lineas[i + 1:i + 4] for u in re.findall(r"\[(https?://[^\]\s]+)\]", x)), None)
        tipo_l = tipo[:1].upper() + tipo[1:].lower()
        clave = (" ".join(_norm_aviso(tipo_l)), " ".join(_norm_aviso(sector)))
        previo = next((a for a in avisos if (a["_k"][0], a["_k"][1]) == clave), None)
        if previo:   # el mismo aviso aparece dos veces en la portada (avisos y alertas, y avisos meteorológicos)
            previo["url"] = previo["url"] or url
            continue
        avisos.append({"_k": clave, "tipo": tipo_l, "sector": sector.rstrip("."), "emitido": emitido.isoformat(timespec="minutes"),
                       "url": url, "fuente": "Servicio Meteorológico de la Armada (meteoarmada.directemar.cl)"})
    det = re.sub(r"\s+", " ", directemar or "").strip()
    k = det.lower().find("aviso de marejadas")
    if k >= 0:
        cuerpo = det[k:k + 1600]
        tit = re.split(r"\s(?:1\.|1\)|Área|Inicio|Término)\s", cuerpo)[0][:200]   # «Arch. Juan Fernández.»: el punto de una abreviatura no corta el título
        num = re.search(r"\bMET\w*\s+(\d{1,3}/\d{4})\b", det)
        desde, hasta = _dias_del_aviso(cuerpo, hoy)
        pal = set(_norm_aviso(tit)) - {"aviso", "de", "marejadas", "marejada", "anormales", "desde", "hasta", "y", "arch"}
        par = max(avisos, key=lambda a: len(pal & set(a["_k"][1].split())), default=None) if avisos else None
        if par is None or not pal & set(par["_k"][1].split()):
            par = {"_k": ("", ""), "tipo": "Aviso de marejadas", "sector": re.sub(r"(?i)^aviso de marejadas(?: anormales)?\s*(desde\s*)?", "", tit).rstrip("."),
                   "emitido": None, "url": None, "fuente": "DIRECTEMAR"}
            avisos.append(par)
        par.update({"titulo": tit.rstrip("."), "numero": num.group(1) if num else None, "url_directemar": "https://www.directemar.cl/aviso-de-marejadas-0",
                    "detalle": cuerpo[:1200], "desde": desde.isoformat() if desde else None, "hasta": hasta.isoformat() if hasta else None})
    for a in avisos:
        a.pop("_k", None)
        h = a.get("hasta")
        a["estado"] = ("terminado" if h and h < hoy.isoformat() else "por empezar" if a.get("desde") and a["desde"] > hoy.isoformat()
                       else "vigente" if h else "emitido, sin fechas en el texto")
    return {"fecha": hoy.isoformat(), "generado": ahora_iso, "revisadas": ["https://meteoarmada.directemar.cl/", "https://www.directemar.cl/aviso-de-marejadas-0"],
            "avisos": avisos, "nota": "Se publican todos los avisos que no han terminado, también los que empiezan en los próximos días."}


def marejadas_desde_espejo(estado, salida, hoy):
    """Lee del espejo la portada de meteoarmada y el aviso de DIRECTEMAR y arma datos/marejadas.json (None si no hay ninguna de las dos)."""
    carpeta = os.path.join(salida, "paginas")

    def leer(n):
        try:
            return gzip.open(os.path.join(carpeta, n + ".txt.gz"), "rt", encoding="utf-8").read()
        except OSError:
            return None
    armada, dire = leer("armada-avisos"), leer("directemar-marejadas")
    if armada is None and dire is None:
        estado["marejadas"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "meteoarmada y DIRECTEMAR", "error": "ninguna de las dos páginas se pudo leer"}
        return None
    out = marejadas_de_texto(armada, dire, hoy, ahora().isoformat(timespec="minutes"))
    estado["marejadas"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": "meteoarmada y DIRECTEMAR", "n": len(out["avisos"]),
                           "nota": "" if armada and dire else ("falta la página de DIRECTEMAR" if armada else "falta la portada de meteoarmada")}
    return out


def paginas_oleaje():
    """08-11-2026 (controles del 07 y 08-11: sin oleaje de Arica, Valparaíso, San Antonio y Juan Fernández con aviso de marejadas;
    Open-Meteo marino y NOAA ERDDAP prohíben la lectura automática en su robots.txt): el pronóstico de oleaje de tablademareas de los
    30 puertos (si su robots.txt lo permite) → [(archivo, dirección, qué es)]."""
    try:
        P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "puertos-oleaje.json"), encoding="utf-8")).get("puertos") or {}
    except (OSError, ValueError):
        return []
    return [(f"oleaje-{k}", v["oleaje"], f"Pronóstico de oleaje de {v.get('nombre') or k} (tablademareas)") for k, v in P.items()
            if isinstance(v, dict) and str(v.get("oleaje") or "").startswith("https://")]


def paginas_sii(anio=None):
    """19-11-2026 (Germán: «no me sigan pidiendo los mismos permisos»; corrección 30 de la tarea: confirmar el dólar y la UF del día
    con el SII): las tablas del año del SII las lee GitHub (si su robots.txt lo permite), así la tarea no las pide con web_fetch.
    → [(archivo, dirección, qué es)]."""
    a = int(anio or ahora().year)
    return [("sii-dolar", f"https://www.sii.cl/valores_y_fechas/dolar/dolar{a}.htm",
             f"SII: dólar observado de cada día de {a} (para confirmar el dólar de hoy)"),
            ("sii-uf", f"https://www.sii.cl/valores_y_fechas/uf/uf{a}.htm",
             f"SII: valor de la UF de cada día de {a} (para confirmar la UF de hoy)")]


# ---------- 19-11-2026: «Proyección de crecimiento en Chile durante los próximos 4 años» (Germán: «basándote en el Banco Central de
# Chile y junto con los principales Organismos internacionales… gráficos y noticias que detallen cuál es la tendencia y los indicadores
# esperados»). El FMI se lee solo de su base de datos oficial (datamapper); las demás instituciones vienen de proyecciones-instituciones.json
# (cada cifra con su fecha y enlace, verificadas); las noticias salen de los titulares que GitHub ya leyó. Lo dibuja el sitio.
FMI_API = "https://www.imf.org/external/datamapper/api/v1"
FMI_IND = (("pib", "NGDP_RPCH"), ("inflacion", "PCPIPCH"), ("desempleo", "LUR"), ("cuenta_corriente", "BCA_NGDPD"), ("deuda", "GGXWDG_NGDP"))
PROY_TEMA = re.compile(r"proyecci[oó]n(es)?\b.{0,30}(crecimiento|PIB|econ|inflaci|desempleo|tasa)|"
                       r"crecimiento (econ[oó]mico|de la econom|del PIB|de Chile|del pa[ií]s|potencial|tendencial)|crecer[aá]n?\b|\bPIB\b|IPoM|\bFMI\b|"
                       r"Banco Mundial|\bOCDE\b|\bCepal\b|expectativas|Finanzas P[uú]blicas|perspectivas econ|Imacec|recesi[oó]n|desaceleraci|inflaci[oó]n|"
                       r"Banco Central|\bTPM\b|tasa de pol[ií]tica|econom[ií]a chilena|desempleo|Consejo Fiscal", re.I)
PROY_INVERSION = re.compile(r"inversi[oó]n|inversiones", re.I)   # segunda prioridad: la inversión empuja el crecimiento que viene
PROY_VACIAS = {"para", "como", "tras", "desde", "entre", "sobre", "pero", "este", "esta", "estos", "estas", "segun", "hasta", "ante", "cual",
               "cuando", "donde", "porque", "durante", "mientras", "tiene", "tienen", "sera", "seria", "millones", "chile", "chilena", "chileno"}
PROY_SIGLAS = {"fmi", "pib", "ipc", "tpm", "bid", "cmf", "sii", "ine", "bce", "fed"}   # siglas de 3 letras que sí distinguen una noticia
PROY_MESES = {"enero": "@ene", "febrero": "@feb", "marzo": "@mar", "abril": "@abr", "mayo": "@may", "junio": "@jun", "julio": "@jul",
              "agosto": "@ago", "septiembre": "@sep", "setiembre": "@sep", "octubre": "@oct", "noviembre": "@nov", "diciembre": "@dic"}


def proy_palabras(t):
    """Huella de un titular: raíces de 6 letras de las palabras con contenido (más FMI, PIB, IPC…), las cifras («#111149» para
    «111.149», «#84.5» para «84,5») y los meses («@sep»). Sin tildes. → conjunto."""
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    o = set()
    for n in re.findall(r"\d+(?:[.,]\d+)*", t):
        o.add("#" + re.sub(r"[.](?=\d{3}(?!\d))", "", n).replace(",", "."))
    for w in re.split(r"[^a-z0-9]+", t):
        if w in PROY_MESES:
            o.add(PROY_MESES[w])
        elif w and not w.isdigit() and (len(w) >= 4 or w in PROY_SIGLAS) and w not in PROY_VACIAS:
            o.add(w[:6])
    return o


def proy_parecidas(a, b):
    """¿Dos titulares cuentan la misma noticia? Si nombran años distintos o meses distintos, no (2026 y 2027; septiembre y octubre).
    Sí, si comparten un mismo monto (que no sea un año) y 2 palabras; o 3 palabras que sean al menos el 40 % de las del más corto."""
    na, nb = {x for x in a if x[:1] == "#"}, {x for x in b if x[:1] == "#"}
    ya, yb = {x for x in na if re.match(r"#(19|20)\d\d$", x)}, {x for x in nb if re.match(r"#(19|20)\d\d$", x)}
    ma, mb = {x for x in a if x[:1] == "@"}, {x for x in b if x[:1] == "@"}
    if (ya and yb and not ya & yb) or (ma and mb and not ma & mb):
        return False
    pa, pb = a - na - ma, b - nb - mb
    c = len(pa & pb)
    if c >= 2 and any(len(x) >= 4 and x not in ya for x in na & nb):
        return True
    return c >= 3 and c / max(1, min(len(pa), len(pb))) >= 0.4


PROY_CHILE = re.compile(r"\bChile\b|chilen|Banco Central(?!\s+(de|del)\s+(?!Chile))(?!\s+Europeo)|Hacienda|\bIPoM\b|Imacec|Codelco|Cochilco|"
                        r"Consejo Fiscal", re.I)   # «Banco Central de Brasil» no cuenta como Chile
PROY_FUERA = re.compile(r"\b(Brasil|Argentina|Per[uú]|Uruguay|Paraguay|Bolivia|Colombia|M[eé]xico|Ecuador|Venezuela|Estados Unidos|EE\.? ?UU|"
                        r"China|Europa|Reino Unido|Alemania|Espa[nñ]a|Francia|Jap[oó]n|India|Canad[aá]|Centroam[eé]rica|Rusia|Ucrania)\b|"
                        r"Banco Central Europeo|Reserva Federal|\bFed\b", re.I)   # un titular de otro país no entra, salvo que nombre a Chile


def num_proy(t):
    """«0,25 a 0,75» → 0.5 (centro del rango); «2,4» o «2.4» → 2.4; «−1,8» → −1.8; «2-3» → 2.5 (rango); otra cosa → None."""
    s = str(t if t is not None else "").replace("\u2212", "-").replace("\u2013", "-")
    s = re.sub(r"(?<=\d)\s*-\s*(?=\d)", " a ", s)   # «2-3» es un rango, no 2 y −3
    xs = re.findall(r"-?\d+(?:[.,]\d+)?", s)
    try:
        v = [float(x.replace(",", ".")) for x in xs[:2]]
    except ValueError:
        return None
    return round(sum(v) / len(v), 3) if v else None


MESES_ES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
MESES_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
EEE_URL = "https://www.bcentral.cl/web/banco-central/areas/encuestas-economicas/encuesta-expectativas-economicas"
EEE_PIB_FUERA = re.compile(r"minero|trimestr|sector|resto|demanda|consumo|inversi|export|import|gasto|regi[oó]n|m[ií]nimo|m[aá]ximo|"
                           r"promedio|percentil|desviaci|cuartil|dispersi|tendencial|potencial|per c[aá]pita|brecha|horizonte", re.I)


def coma(v):
    """2.70 → «2,7»; 3.0 → «3»; 0.0 → «0»; -0.5 → «-0,5»."""
    t = f"{float(v):.2f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t.replace(".", ",")


def obs_bcch(j, hoy):
    """Como cierres_bcch, pero acepta ceros y negativos: una expectativa de crecimiento puede ser 0 % o menos."""
    out = []
    for o in (((j or {}).get("Series") or {}).get("Obs") or []):
        m = re.match(r"(\d{2})-(\d{2})-(\d{4})$", str(o.get("indexDateString") or ""))
        if not m or str(o.get("statusCode", "OK")).upper() != "OK":
            continue
        try:
            v = float(str(o.get("value")).replace(",", "."))
        except (TypeError, ValueError):
            continue
        f = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        if f < hoy.isoformat() and v == v and abs(v) < 50:
            out.append((f, v))
    return sorted(out)


def eee_pib_series(catalogo, hoy):
    """Catálogo mensual del Banco Central → {año: id} de la Encuesta de Expectativas Económicas (PIB, variación anual, mediana) para el año
    en curso y los dos siguientes. Si un año tiene más de una candidata, queda fuera: mejor la cifra copiada a mano que una serie equivocada."""
    por_anio = {}
    for x in catalogo or []:
        i, t = str((x or {}).get("id") or ""), str((x or {}).get("titulo") or "")
        if not i.startswith("F089.") or not re.search(r"\bPIB\b", t) or EEE_PIB_FUERA.search(t):
            continue
        m = re.search(r"\.(20\d\d)\.M$", i) or re.search(r"\b(20\d\d)\b", t)
        if m and hoy.year <= int(m.group(1)) <= hoy.year + 2:
            por_anio.setdefault(int(m.group(1)), []).append(i)
    return {a: L[0] for a, L in sorted(por_anio.items()) if len(L) == 1}


def eee_pib(estado, hoy, catalogo):
    """→ {mes «aaaa-mm», pib {año: «2,7»}, series} de la última Encuesta de Expectativas, o None (sin cuenta, sin series o con menos de 2 años)."""
    auth = _bcch_auth()
    ids = eee_pib_series(catalogo, hoy) if auth else {}
    leidas = {}
    for a, sid in ids.items():
        url = f"{BCCH_URL}?{auth}&function=GetSeries&timeseries={sid}&firstdate={hoy.year - 1}-01-01&lastdate={hoy.isoformat()}"
        obs = obs_bcch(pedir(url, estado, f"proy_eee_{a}", espera=(0, 30), limite=60), hoy + dt.timedelta(days=1))
        if obs and abs(obs[-1][1]) <= 10:   # una expectativa de crecimiento fuera de ±10 % es otra serie o un error: no se usa
            leidas[str(a)] = obs[-1]
    if not leidas:
        return None
    mes = max(f for f, _ in leidas.values())[:7]
    pib = {a: coma(v) for a, (f, v) in sorted(leidas.items()) if f[:7] == mes}
    return {"mes": mes, "pib": pib, "series": {a: ids[int(a)] for a in pib}} if len(pib) >= 2 else None


def fmi_anterior(base, hoy):
    """Las series del FMI de la última foto que las trae (datos/proyecciones/AAAA-MM-DD.json o el archivo del día), con la fecha en que se
    leyeron, si no tienen más de 200 días. El FMI publica sus Perspectivas en abril y octubre: entre medio, las cifras no cambian."""
    cands = []
    d = os.path.join(base, "datos", "proyecciones")
    if os.path.isdir(d):
        cands += [os.path.join(d, f) for f in sorted(os.listdir(d), reverse=True) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", f) and f[:10] <= hoy.isoformat()]
    cands.append(os.path.join(base, "datos", "proyecciones-chile.json"))
    for f in cands:
        try:
            j = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        fm = (j.get("fmi") or {}) if isinstance(j, dict) else {}
        ser, leido = fm.get("series") or {}, str(fm.get("leido") or (j.get("generado") or "")[:10])
        if ser.get("pib") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", leido) and (hoy - dt.date.fromisoformat(leido)).days <= 200:
            return ser, leido
    return {}, hoy.isoformat()


def proyecciones_chile(estado, hoy, base=None, titulares=None, catalogo=None, tpm=None):
    """→ {fmi, instituciones, promedio (año en curso y los 4 siguientes), noticias} para datos/proyecciones-chile.json, o None.
    catalogo = series del catálogo mensual del Banco Central (datos/tasas-bcch-catalogo.json), para leer la Encuesta de Expectativas sola."""
    base = base or os.path.dirname(os.path.abspath(__file__))
    try:
        cur = json.load(open(os.path.join(base, "proyecciones-instituciones.json"), encoding="utf-8"))
    except (OSError, ValueError):
        cur = {}
    inst = [dict(x) for x in (cur.get("instituciones") or []) if isinstance(x, dict) and x.get("clave")]
    fmi = {}
    for clave, ind in FMI_IND:
        url = f"{FMI_API}/{ind}/CHL"
        if _no_permitido(url, estado, f"proy_fmi_{clave}"):
            continue
        j = pedir(url, estado, f"proy_fmi_{clave}", espera=(0, 10), limite=40)
        v = ((((j or {}).get("values") or {}).get(ind) or {}).get("CHL")) if isinstance(j, dict) else None
        serie = {}
        for k, x in (v or {}).items():
            if re.match(r"^\d{4}$", str(k)) and hoy.year - 3 <= int(k) <= hoy.year + 5 and isinstance(x, (int, float)):
                serie[str(k)] = round(float(x), 1)
        if serie:
            fmi[clave] = serie
    fmi_leido, fmi_fresco = hoy.isoformat(), bool(fmi)
    if not fmi:   # 20-11-2026 (Germán: faltaba el gráfico del FMI): sin respuesta del FMI, su última lectura buena (sale 2 veces al año)
        fmi, fmi_leido = fmi_anterior(base, hoy)
    eee = eee_pib(estado, hoy, catalogo) if catalogo is not None else None
    for x in inst:   # la Encuesta de Expectativas leída del Banco Central manda sobre lo copiado a mano (llega sola cada mes)
        if x.get("clave") == "bcch_eee" and eee:
            anio, mes = int(eee["mes"][:4]), int(eee["mes"][5:7])
            x.update(pib=dict(eee["pib"]), fecha=eee["mes"] + "-01", fecha_texto=f"{MESES_ES[mes - 1]} de {anio}", fecha_texto_en=f"{MESES_EN[mes - 1]} {anio}",
                     informe=f"Encuesta de Expectativas Económicas de {MESES_ES[mes - 1]} de {anio} (mediana)",
                     informe_en=f"Economic Expectations Survey, {MESES_EN[mes - 1]} {anio} (median)", url=EEE_URL,
                     fuente_datos="base de datos del Banco Central", series=eee["series"])
            x.pop("via", None)
            if x.get("inflacion") and str((x.get("inflacion") or {}).get("mes") or "") != eee["mes"]:
                x["inflacion"] = dict(x["inflacion"], nota="de la encuesta publicada antes", nota_en="from the previous survey")
    for x in inst:   # el FMI de la base oficial manda sobre lo copiado a mano (su edición nueva llega sola)
        if x.get("api") == "fmi" and fmi.get("pib"):
            x.setdefault("edicion", str(x.get("fecha") or "")[:10])   # regla 392: la fecha de su informe, no la de lectura
            x["pib"] = {k: str(v).replace(".", ",") for k, v in fmi["pib"].items()}
            if fmi.get("inflacion"):
                x["inflacion"] = dict(x.get("inflacion") or {}, **{k: str(v).replace(".", ",") for k, v in fmi["inflacion"].items()})
            x.update(fuente_datos="base de datos oficial del FMI", fecha=hoy.isoformat(),   # sus cifras son de hoy: no envejece
                     fecha_texto=f"leída el {hoy.day} de {MESES_ES[hoy.month - 1]} de {hoy.year}",
                     fecha_texto_en=f"read on {MESES_EN[hoy.month - 1]} {hoy.day}, {hoy.year}",
                     informe="Perspectivas de la Economía Mundial (WEO), última edición en su base de datos oficial",
                     informe_en="World Economic Outlook, latest edition in its official database")
    for x in inst:   # una proyección de hace más de ~6 meses ya no se muestra ni entra al promedio (el sitio usa esta misma marca)
        try:
            x["activo"] = 0 <= (hoy - dt.date.fromisoformat(str(x.get("fecha"))[:10])).days <= 200
        except ValueError:
            x["activo"] = False
    anios = [str(a) for a in range(hoy.year + 1, hoy.year + 5)]
    promedio = {}
    def reciente(x, dias=45):
        try:
            return 0 <= (hoy - dt.date.fromisoformat(str(x.get("edicion") or x.get("fecha"))[:10])).days <= dias
        except ValueError:
            return False
    for a in [str(hoy.year)] + anios:
        vals = []
        for x in inst:
            v = num_proy((x.get("pib") or {}).get(a))
            if v is not None and x["activo"]:   # solo proyecciones de los últimos ~6 meses
                vals.append(v)
        # regla 392 (17-12-2026): el año que termina se resume con los informes de los últimos 45 días. Con todos, el 17-12 el
        # resumen decía «después de 0,6 % en 2026» mientras el IPoM, la OCDE, la CEPAL y la encuesta del Banco Central ya veían una caída.
        if a == str(hoy.year):
            nuevos = [num_proy((x.get("pib") or {}).get(a)) for x in inst if x["activo"] and reciente(x)]
            nuevos = [v for v in nuevos if v is not None]
            if len(nuevos) >= 2:
                vals = nuevos
        if vals:
            promedio[a] = {"valor": round(sum(vals) / len(vals), 1), "min": round(min(vals), 2), "max": round(max(vals), 2), "n": len(vals)}
    noticias, vistos, parecidas = [], set(), []
    secs = ((titulares or {}).get("secciones") or {}) if isinstance(titulares, dict) else {}
    for sec in ("economia/chile", "perspectivas", "economia/mundo"):
        for n in (secs.get(sec) or {}).get("notas") or []:
            t, u, f = str(n.get("titulo") or "").strip(), str(n.get("url") or ""), str(n.get("fecha") or "")[:10]
            if not t or not u.startswith("https://") or not re.match(r"^\d{4}-\d{2}-\d{2}$", f):   # el sitio solo enlaza https
                continue
            try:
                if not 0 <= (hoy - dt.date.fromisoformat(f)).days <= 14:
                    continue
            except ValueError:
                continue
            clave_t = re.sub(r"\W+", " ", t.lower()).strip()[:80]
            nivel = 0 if PROY_TEMA.search(t) else 1 if PROY_INVERSION.search(t) else None
            pal = proy_palabras(t)
            if PROY_FUERA.search(t) and not re.search(r"\bChile\b|chilen", t, re.I):
                continue
            if nivel is not None and PROY_CHILE.search(t + " " + str(n.get("resumen") or "")) and u not in vistos and clave_t not in vistos \
                    and not any(proy_parecidas(pal, q) for q in parecidas):   # la misma noticia en otro medio: va una sola vez
                vistos.update((u, clave_t))
                parecidas.append(pal)
                noticias.append({"titulo": t, "fuente": re.sub(r"\s*\((RSS|Atom)\)\s*$", "", str(n.get("fuente") or "")), "url": u, "fecha": f, "_n": nivel})
    noticias.sort(key=lambda n: n["fecha"], reverse=True)
    noticias.sort(key=lambda n: n.pop("_n"))   # primero las de proyecciones e indicadores; después, las de inversión (cada grupo, de la más nueva)
    revisar = [x["clave"] for x in inst if str(x.get("revisar_desde") or "9999") <= hoy.isoformat()]
    err = ([] if fmi_fresco else [f"el FMI no respondió (se usa su lectura del {fmi_leido})" if fmi else "el FMI no respondió (quedan las cifras verificadas del archivo)"]) + (["revisar informe nuevo: " + ", ".join(revisar)] if revisar else [])
    estado["proyecciones"] = {"ok": fmi_fresco, "hora": ahora().isoformat(timespec="seconds"), "url": FMI_API, "n": len(inst),
                              "fmi": sorted(fmi), "eee": bool(eee), "error": "; ".join(err)}
    if not inst and not fmi:
        return None
    return {"generado": ahora().isoformat(timespec="minutes"), "anio_base": hoy.year, "anios": anios,
            "fmi": {"series": fmi, "leido": fmi_leido, "fuente": "Fondo Monetario Internacional, base de datos de Perspectivas de la Economía Mundial",
                    "url": "https://www.imf.org/external/datamapper/profile/CHL"} if fmi else None,
            "instituciones": inst, "promedio": promedio, "noticias": noticias[:6], "revisar": revisar, "nota": cur.get("nota") or "",
            "tpm_esperada": tpm if isinstance(tpm, dict) and tpm.get("trayectoria") else None, "tpm_vigente": tpm_vigente(base)}


def tpm_vigente(base):
    """Regla 392: la TPM de hoy y desde cuándo rige (datos/historia.json), para no repetir una encuesta hecha antes de un cambio."""
    try:
        s = json.load(open(os.path.join(base, "datos", "historia.json"), encoding="utf-8"))["series"]["tpm"]["datos"]
        s = [(str(f)[:10], float(v)) for f, v in s if v is not None]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not s:
        return None
    v, desde = s[-1][1], s[-1][0]
    for f, x in reversed(s):
        if abs(x - v) > 1e-9:
            break
        desde = f
    return {"valor": v, "desde": desde}


class _SinEspejo(Exception):
    pass


def toca_espejo(salida, hoy, hora=None):
    """El espejo corre en la primera corrida del día y de nuevo entre las 05:00 y las 08:00 de Santiago (lo más fresco para la
    tarea de las 07:30). Así no se repiten ~120 lecturas en cada una de las 16 corridas, ni se carga a los sitios. A mano, siempre."""
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        return True
    try:
        if json.load(open(os.path.join(salida, "paginas.json"), encoding="utf-8")).get("fecha") != hoy.isoformat():
            return True
    except (OSError, ValueError, AttributeError):
        return True
    h = ahora().hour if hora is None else hora
    return 5 <= h < 8


def html_a_texto(h, limite=180_000):
    """Texto legible de una página: sin scripts ni estilos, filas de tabla con « | », enlaces como «texto [dirección]»."""
    h = re.sub(r"(?is)<(script|style|noscript|svg|head)\b.*?</\1>", " ", h or "")
    h = re.sub(r'(?is)<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', lambda m: f"{m.group(2)} [{m.group(1)}]" if re.sub(r"<[^>]+>", "", m.group(2)).strip() else " ", h)
    h = re.sub(r"(?i)</t[dh]>", " | ", h)
    h = re.sub(r"(?i)<(br|/p|/tr|/li|/h[1-6]|/div|/section|/article)\b[^>]*>", "\n", h)
    t = unescape(re.sub(r"<[^>]+>", " ", h))
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()[:limite]


def _gz(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    # mtime=0 y sin nombre: el mismo texto da los mismos bytes, así git no guarda copias repetidas (el repo no engorda)
    with open(ruta, "wb") as fh, gzip.GzipFile(filename="", mode="wb", fileobj=fh, compresslevel=9, mtime=0) as g:
        g.write(texto.encode("utf-8"))


def fixtures(estado, f, salida):
    """Baja las respuestas que usa recolectar.py y las deja comprimidas en <salida>/fixtures/. → índice."""
    carpeta = os.path.join(salida, "fixtures")
    if os.path.isdir(carpeta):
        for n in os.listdir(carpeta):
            os.remove(os.path.join(carpeta, n))
    ok, mal, tmp, golf = [], [], {}, {}
    for url in urls_recolectar(f):
        if not robots_permite(url, estado):
            mal.append({"url": url, "error": "robots.txt no lo permite"})
            continue
        txt = pedir(url, tmp, "x", como="text", espera=(0, 8), limite=40)
        try:
            json.loads(txt or "")
        except ValueError:
            mal.append({"url": url, "error": tmp.get("x", {}).get("error") or "respuesta que no es JSON"})
            continue
        if re.fullmatch(r"https://site\.api\.espn\.com/apis/site/v2/sports/golf/[a-z]+/scoreboard", url):   # 19-11-2026: golf terminado
            def _texto(u, tmp=tmp):
                return pedir(u, tmp, "g", como="text", espera=(0, 8), limite=40) if robots_permite(u, estado) else None
            txt, info = golf_fixture(url, txt, _texto, ahora().astimezone(dt.timezone.utc))
            if info:
                golf[url.split("/")[-2]] = info
        _gz(os.path.join(carpeta, nombre_fixture(url) + ".gz"), txt)
        ok.append({"url": url, "archivo": nombre_fixture(url)})
    estado["fixtures"] = {"ok": bool(ok), "hora": ahora().isoformat(timespec="seconds"), "url": "recolectar.py --fixtures",
                          "n": len(ok), "error": f"{len(mal)} sin respuesta" if mal else ""}
    if golf:
        escribir(os.path.join(salida, "golf.json"), {"generado": ahora().isoformat(timespec="seconds"), "tours": golf})
    return {"fecha": f.isoformat(), "listas": ok, "fallidas": mal}


def espejo(estado, salida, pedidos=()):
    """Texto de las páginas fijas y de las pedidas por la tarea (máximo 40), comprimido en <salida>/paginas/. → índice."""
    carpeta = os.path.join(salida, "paginas")
    if os.path.isdir(carpeta):
        for n in os.listdir(carpeta):
            os.remove(os.path.join(carpeta, n))
    lista = list(ESPEJO) + paginas_oleaje() + paginas_sii()
    vistos = {u for _, u, _ in lista}
    for p in list(pedidos)[:PEDIDOS_MAX]:
        u = str((p or {}).get("url") if isinstance(p, dict) else p or "").strip()
        if re.match(r"^https?://", u) and u not in vistos and len(u) < 400:
            vistos.add(u)
            lista.append(("pedido-" + hashlib.sha256(u.encode()).hexdigest()[:12], u, str((p or {}).get("que") if isinstance(p, dict) else "") or "pedida por la tarea"))
    ok, mal, tmp, ok_lento, frenados = [], [], {}, [False], set()
    for nombre, url, que in lista:
        if not robots_permite(url, estado):
            mal.append({"url": url, "que": que, "error": "robots.txt no lo permite"})
            continue
        lento = next((d for d in LENTOS if d in url), "")
        if lento and lento in frenados:   # el sitio ya pidió bajar el ritmo (429): no se insiste hoy con ese sitio
            mal.append({"url": url, "que": que, "error": f"{lento} pidió esperar (HTTP 429): se deja para la próxima corrida"})
            continue
        if lento and ok_lento[0]:
            time.sleep(LENTOS_PAUSA)   # 06-11-2026: IQAir respondió 429 (demasiadas seguidas): una cada 15 s, como un lector humano
        ok_lento[0] = ok_lento[0] or lento
        pausado = next((k for k in PAUSA_SITIO if k in url), "")
        if pausado and pausado in frenados:   # 08-11-2026: el mismo freno al 429 para los sitios con muchas páginas (tablademareas)
            mal.append({"url": url, "que": que, "error": f"{pausado} pidió esperar (HTTP 429): se deja para la próxima corrida"})
            continue
        if pausado:
            time.sleep(PAUSA_SITIO[pausado])
        txt = pedir(url, tmp, "x", como="text", espera=(0, 20) if lento else (0, 8), limite=30 if lento else 40)
        if not txt:
            err = tmp.get("x", {}).get("error") or "sin respuesta"
            if (lento or pausado) and "429" in err:
                frenados.add(lento or pausado)
            mal.append({"url": url, "que": que, "error": err})
            continue
        es_json = txt.lstrip()[:1] in "{["
        cuerpo = txt[:400_000] if es_json else html_a_texto(txt)
        if len(cuerpo) < 200:
            mal.append({"url": url, "que": que, "error": "página casi vacía (se arma con JavaScript)"})
            continue
        _gz(os.path.join(carpeta, nombre + (".json" if es_json else ".txt") + ".gz"), cuerpo)
        ok.append({"url": url, "que": que, "archivo": nombre + (".json" if es_json else ".txt"), "hora": ahora().isoformat(timespec="minutes")})
    estado["espejo"] = {"ok": bool(ok), "hora": ahora().isoformat(timespec="seconds"), "url": "páginas leídas por GitHub",
                        "n": len(ok), "error": f"{len(mal)} sin texto" if mal else ""}
    try:   # 08-11-2026: la efeméride naval del día (la tarea no pudo leerla el 07 y el 08-11)
        ef = efemeride_naval(estado, ahora().date(), salida)
        for x in (ef or {}).get("listas") or []:
            ok.append({"url": x["url"], "que": "Efeméride naval del día (Armada de Chile): " + x["titulo"], "archivo": x["archivo"],
                       "hora": ahora().isoformat(timespec="minutes")})
    except Exception as ex:   # noqa: BLE001
        mal.append({"url": "armada.cl/efemerides-navales", "que": "efeméride naval", "error": f"{type(ex).__name__}"})
    return {"fecha": ahora().date().isoformat(), "listas": ok, "fallidas": mal}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="datos")
    a = ap.parse_args(argv)
    os.makedirs(a.salida, exist_ok=True)
    hoy = ahora().date()
    estado = {}
    escribir(os.path.join(a.salida, "uv.csv"), uv(estado))
    cl = clima(estado, hoy)   # compacto: ~1.700 horas de 9 ciudades
    escribir(os.path.join(a.salida, "clima-openmeteo.json"), json.dumps(cl, ensure_ascii=False, separators=(",", ":")) if cl else None)
    im_txt = imacec(estado, hoy.year)
    escribir(os.path.join(a.salida, "imacec.csv"), im_txt)
    escribir(os.path.join(a.salida, "indicadores.json"), imacec_oficial_en_indicadores(pedir("https://mindicador.cl/api", estado, "indicadores"), im_txt))
    try:   # lo bajado en corridas anteriores (queda en el repositorio)
        previo = json.load(open(os.path.join(a.salida, "camara-nominal.json"), encoding="utf-8"))
    except (OSError, ValueError):
        previo = {}
    cam, nom = camara(estado, hoy, previo if isinstance(previo, dict) else {})
    try:   # regla 558: no perder votaciones del mes cuando la Cámara responde una lista sin ellas
        cam = camara_mes_con_previo(cam, json.load(open(os.path.join(a.salida, "camara-mes.json"), encoding="utf-8")))
    except (OSError, ValueError):
        pass
    try:   # 17-11-2026: qué se votó en cada votación de un proyecto (antes: 409 filas que solo decían «Boletín N° …»)
        try:
            prev_m = json.load(open(os.path.join(a.salida, "camara-materias.json"), encoding="utf-8"))
        except (OSError, ValueError):
            prev_m = {}
        escribir(os.path.join(a.salida, "camara-materias.json"), camara_materias(estado, cam, prev_m if isinstance(prev_m, dict) else {}))
    except Exception as ex:   # noqa: BLE001
        estado["camara_materias"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    escribir(os.path.join(a.salida, "camara-mes.json"), cam)
    escribir(os.path.join(a.salida, "camara-nominal.json"), nom or None)
    escribir(os.path.join(a.salida, "descubrimiento.json"), descubrir(estado) or None)
    for nombre, fn in (("oleaje.json", lambda: oleaje_costa(estado)), ("conflictos-oficiales.json", lambda: indicadores_conflictos(estado))):
        try:   # 08-11-2026: oleaje de toda la costa e indicadores oficiales de los conflictos
            escribir(os.path.join(a.salida, nombre), fn())
        except Exception as ex:   # noqa: BLE001
            estado[nombre] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": nombre, "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    try:   # 06-11-2026: autores y título de cada boletín votado (fichas automáticas decían «Presentado por: —»)
        try:
            prev_b = json.load(open(os.path.join(a.salida, "autores-boletines.json"), encoding="utf-8"))
        except (OSError, ValueError):
            prev_b = {}
        escribir(os.path.join(a.salida, "autores-boletines.json"), autores_boletines(estado, cam, prev_b if isinstance(prev_b, dict) else {}))
        try:   # 13-11-2026: votaciones de Sala del Senado con el voto de cada senador
            sv = senado_votaciones(estado, hoy)
            escribir(os.path.join(a.salida, "senado-votaciones.json"), sv)
            try:
                prev_m = json.load(open(os.path.join(a.salida, "senado-mes.json"), encoding="utf-8"))
            except (OSError, ValueError):
                prev_m = {}
            escribir(os.path.join(a.salida, "senado-mes.json"), senado_mes(sv, prev_m if isinstance(prev_m, dict) else {}, hoy))
        except Exception as ex:   # noqa: BLE001
            estado["senado_votos"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    except Exception as ex:   # noqa: BLE001
        estado["autores_boletines"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "senado", "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    try:
        previo_a = json.load(open(os.path.join(a.salida, "camara-asistencia-sesiones.json"), encoding="utf-8"))
    except (OSError, ValueError):
        previo_a = {}
    asis = asistencia(estado, hoy, previo_a if isinstance(previo_a, dict) else {})
    escribir(os.path.join(a.salida, "camara-asistencia-sesiones.json"), asis)
    escribir(os.path.join(a.salida, "camara-asistencia.json"), asistencia_resumen(asis))
    escribir(os.path.join(a.salida, "vuelos-ayer.json"), vuelos_ayer(estado, hoy))
    try:   # 01-11-2026: vuelos de HOY (AeroDataBox, opcional)
        try:
            pv = json.load(open(os.path.join(a.salida, "vuelos-hoy.json"), encoding="utf-8"))
        except (OSError, ValueError):
            pv = None
        try:
            us = json.load(open(os.path.join(a.salida, "aerodatabox-uso.json"), encoding="utf-8"))
        except (OSError, ValueError):
            us = None
        vh, us = vuelos_hoy(estado, hoy, pv, us)
        escribir(os.path.join(a.salida, "vuelos-hoy.json"), vh)
        escribir(os.path.join(a.salida, "aerodatabox-uso.json"), us)
    except Exception as ex:   # noqa: BLE001
        estado["vuelos_hoy"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "AeroDataBox", "error": type(ex).__name__}
    tabla = liga(estado, hoy)
    if tabla:
        tabla["partidos"] = partidos_liga(estado) or []
        try:   # 15-11-2026: inicio de la próxima fecha (para que el pie diga que la tabla está al día)
            px = proxima_liga(estado, hoy, tabla.get("tabla_fecha"))
            if px and px > str(tabla.get("tabla_fecha") or "")[:10]:
                tabla["proxima_fecha"] = px
        except Exception as ex:   # noqa: BLE001 — nunca impide guardar la tabla
            estado["liga_proxima"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "ESPN/TheSportsDB", "error": type(ex).__name__}
    escribir(os.path.join(a.salida, "liga-primera.json"), tabla)
    try:
        escribir(os.path.join(a.salida, "titulares.json"), titulares(estado))
    except Exception as ex:   # noqa: BLE001 — los titulares nunca impiden guardar lo demás
        estado["titulares"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "RSS", "error": type(ex).__name__}
    try:   # 17-11-2026: radar de conflictos nuevos (lo verifica la tarea diaria)
        try:
            prev_r = json.load(open(os.path.join(a.salida, "conflictos-radar.json"), encoding="utf-8"))
        except (OSError, ValueError):
            prev_r = {}
        rad = radar_conflictos(RADAR_NOTAS, prev_r if isinstance(prev_r, dict) else {}, hoy)
        escribir(os.path.join(a.salida, "conflictos-radar.json"), rad)
        estado["conflictos_radar"] = {"ok": bool(RADAR_NOTAS), "hora": ahora().isoformat(timespec="seconds"), "url": "RSS de Mundo y Conflictos",
                                      "candidatos": len(rad["candidatos"]), "revisar": [c["pais"] for c in rad["candidatos"] if c["revisar"]],
                                      **({} if RADAR_NOTAS else {"error": "sin titulares de Mundo ni de Conflictos"})}
    except Exception as ex:   # noqa: BLE001
        estado["conflictos_radar"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "RSS", "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    try:
        mer = mercados(estado, hoy)
    except Exception as ex:   # noqa: BLE001
        mer = []
        estado["mercados"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "mercados", "error": type(ex).__name__}
    try:
        btc = bitcoin(estado, hoy)
    except Exception as ex:   # noqa: BLE001
        btc = None
        estado["bitcoin"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "bitcoin", "error": type(ex).__name__}
    try:
        mer = con_anteriores(mer, json.load(open(os.path.join(a.salida, "mercados.json"), encoding="utf-8")), hoy)
    except (OSError, ValueError):
        pass
    if mer and isinstance(estado.get("mercados"), dict):
        estado["mercados"].update(ok=True, n=len(mer), error="")
    escribir(os.path.join(a.salida, "mercados.json"), {"fecha": hoy.isoformat(), "mercados": mer, "bitcoin": btc} if (mer or btc) else None)
    try:   # 03-11-2026: tasas mensuales oficiales + TPM esperada (Encuesta de Expectativas); el catálogo, solo los lunes (diagnóstico)
        escribir(os.path.join(a.salida, "tasas-bcch.json"), tasas_bcch(estado, hoy))
        escribir(os.path.join(a.salida, "historia.json"), historia_bcch(estado, hoy))
        escribir(os.path.join(a.salida, "gasto-funcional.json"), gasto_funcional(estado, a.salida, hoy))   # 14-11-2026: «7 pilares»
        if hoy.weekday() == 0 or catalogo_viejo(a.salida):   # 19-11-2026: también si es de antes de sumar la Encuesta de Expectativas
            cat = tasas_catalogo(estado)
            if cat:
                escribir(os.path.join(a.salida, "tasas-bcch-catalogo.json"), {"fecha": hoy.isoformat(), "series": cat[:2500]})
    except Exception as ex:   # noqa: BLE001
        estado["bcch_catalogo_mensual"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "Banco Central",
                                           "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    escribir(os.path.join(a.salida, "bcch-catalogo.json"), {"fecha": hoy.isoformat(), "series": _BCCH["catalogo"]} if _BCCH.get("catalogo") else None)
    try:   # 05-11-2026: lo que la tarea no puede leer, lo lee GitHub (fixtures de recolectar.py y texto de páginas)
        if not toca_espejo(a.salida, hoy):
            raise _SinEspejo
        escribir(os.path.join(a.salida, "fixtures.json"), fixtures(estado, hoy, a.salida))
        try:
            ped = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.salida)), "pedidos", "ultimo.json"), encoding="utf-8"))
            ped = ped.get("pedidos") if isinstance(ped, dict) else ped
        except (OSError, ValueError):
            ped = []
        escribir(os.path.join(a.salida, "paginas.json"), espejo(estado, a.salida, ped if isinstance(ped, list) else []))
        if not (estado.get("oleaje") or {}).get("ok"):   # 08-11-2026: oleaje de los 30 puertos desde las páginas recién leídas
            escribir(os.path.join(a.salida, "oleaje.json"), oleaje_desde_espejo(estado, a.salida, hoy))
        try:   # 20-11-2026: avisos de marejadas de la Armada, ordenados (nunca detiene lo demás)
            escribir(os.path.join(a.salida, "marejadas.json"), marejadas_desde_espejo(estado, a.salida, hoy))
        except Exception as ex:   # noqa: BLE001
            estado["marejadas"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "marejadas", "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    except _SinEspejo:
        estado["espejo"] = {"ok": True, "hora": ahora().isoformat(timespec="seconds"), "url": "espejo",
                            "nota": "ya hecho hoy; se refresca entre las 05:00 y las 08:00 de Santiago"}
    except Exception as ex:   # noqa: BLE001
        estado["espejo"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": "espejo", "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    escribir(os.path.join(a.salida, "robots.json"), {"fecha": hoy.isoformat(), "sitios": ROBOTS_VISTOS} if ROBOTS_VISTOS else None)
    try:   # 16-11-2026: avisos pagados del Panel (nunca detiene lo demás)
        escribir(os.path.join(a.salida, "publicidad.json"), publicidad_panel(estado))
    except Exception as ex:   # noqa: BLE001
        estado["publicidad_panel"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": PUBLICIDAD_PANEL, "error": type(ex).__name__}
    for nombre, fn in (("sismos.csv", lambda: sismos(estado)), ("aire.json", lambda: aire_waqi(estado) or aire(estado)), ("f1.json", lambda: f1(estado, hoy))):
        try:   # 02-11-2026: ninguna de estas tres detiene a las demás
            escribir(os.path.join(a.salida, nombre), fn())
        except Exception as ex:   # noqa: BLE001
            estado[nombre.split(".")[0]] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": nombre, "error": type(ex).__name__}
    try:   # 19-11-2026: proyección de crecimiento a 4 años (FMI oficial + instituciones verificadas + noticias del día); nunca detiene lo demás
        try:
            tit = json.load(open(os.path.join(a.salida, "titulares.json"), encoding="utf-8"))
        except (OSError, ValueError):
            tit = None
        try:
            cat = (json.load(open(os.path.join(a.salida, "tasas-bcch-catalogo.json"), encoding="utf-8")) or {}).get("series")
        except (OSError, ValueError):
            cat = None
        try:
            tpm = (json.load(open(os.path.join(a.salida, "tasas-bcch.json"), encoding="utf-8")) or {}).get("tpm_esperada")
        except (OSError, ValueError):
            tpm = None
        pr = proyecciones_chile(estado, hoy, titulares=tit, catalogo=cat, tpm=tpm)
        escribir(os.path.join(a.salida, "proyecciones-chile.json"), pr)
        if pr:   # la foto del día: cada edición muestra las proyecciones de su fecha, no las de hoy (las ediciones pasadas no cambian)
            os.makedirs(os.path.join(a.salida, "proyecciones"), exist_ok=True)
            escribir(os.path.join(a.salida, "proyecciones", f"{hoy.isoformat()}.json"), pr)
    except Exception as ex:   # noqa: BLE001
        estado["proyecciones"] = {"ok": False, "hora": ahora().isoformat(timespec="seconds"), "url": FMI_API, "error": f"{type(ex).__name__}: {str(ex)[:120]}"}
    resumen = {"fecha": hoy.isoformat(), "generado": ahora().isoformat(timespec="seconds"), "fuentes": estado}
    escribir(os.path.join(a.salida, "estado.json"), resumen)
    for k, v in estado.items():
        if not k.startswith(("camara_detalle_", "servicio_", "asistencia_", "vuelos_", "rss_", "robots_")):
            print(("OK   " if v.get("ok") else "FALLA"), k, v.get("error", ""))   # 24-11-2026: una anotación sin «ok» ya no bota la corrida
    rss = [v for k, v in estado.items() if k.startswith("rss_")]
    print(f"RSS de los medios: {sum(1 for v in rss if v['ok'])} de {len(rss)} respondieron; "
          f"{sum(1 for v in rss if 'no lo permite' in str(v.get('error')))} no permitidos por su robots.txt")
    return 0   # una fuente caída no detiene a las demás


if __name__ == "__main__":
    sys.exit(main())
