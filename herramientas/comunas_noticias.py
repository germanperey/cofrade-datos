#!/usr/bin/env python3
"""«Tu comuna hoy»: noticias de servicio de las 345 municipalidades de Chile (regla 434, 20-12-2026).

Cada mañana (05:40 de Chile) y dos veces más en el día lee la página oficial de cada municipalidad (datos/municipios.json):
la API de WordPress, su canal RSS o los enlaces de noticias de su portada, respetando robots.txt. Para cada nota nueva:
  1. Descarta de entrada lo policial, lo electoral, los duelos y las notas sin fecha (no se puede saber si siguen vigentes).
  2. La IA gratis (Gemini y, de respaldo, Workers AI) decide si es de servicio (obras, trámites, agenda, beneficios, prevención),
     escribe el titular, el resumen de una o dos frases, el titular hablado («En Temuco, hay 18 ferias…»), hasta cuándo vale (vence)
     y qué tan útil es para un vecino (1 a 5). Solo con lo que dice la nota.
  3. Revisión sin IA: toda cifra del resumen está en la nota; el titular hablado parte con «En <comuna>»; nada vencido (regla 432:
     fecha de término pasada, o un «este sábado 19» que ya ocurrió); máximo 14 días de antigüedad si no tiene fecha de término.
Deja datos/comunas-hoy.json (lo que muestra el sitio) y datos/comunas-cache.json (lo ya revisado, para no gastar IA dos veces).

Uso:  TZ=America/Santiago python3 herramientas/comunas_noticias.py [--sin-ia] [--solo id1,id2]
"""
import concurrent.futures as cf
import datetime as dt
import collections
import email.utils
import html as H
import importlib.util
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buscadores as B  # noqa: E402  regla 442
import ia_gratis  # noqa: E402
import municipios as M  # noqa: E402

RAIZ = M.RAIZ
SALIDA = os.path.join(RAIZ, "datos", "comunas-hoy.json")
CACHE = os.path.join(RAIZ, "datos", "comunas-cache.json")
DIAS_MAX = 14            # sin fecha de término, una nota vale hasta 14 días
POR_COMUNA = 4
DESTACADAS = 10
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_SEM = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
FUERA = re.compile(r"detenid|delincuen|\brobo|homicid|carabiner|\bpdi\b|fiscal[ií]a|balacera|asalt|narco|droga|incautac|portonazo|crimen|asesin|"
                   r"baleado|disparo|femicid|violaci|abuso|muert[eo]s?\b|falleci|condolenc|\bluto\b|velorio|funeral|candidat|elecci[oó]n|electoral|"
                   r"campaña pol|primarias|plebiscit|concejal.*(electo|candid)", re.I)

PEDIDO = """Eres editor de «Tu comuna hoy», la sección de Cofrade News con noticias de servicio de cada municipalidad de Chile.
Te doy notas publicadas por municipalidades. Para CADA nota decide y escribe, usando SOLO lo que dice la nota:
- "publicable": true solo si sirve a un vecino: obras, trámites, servicios, agenda o actividades abiertas al público, ferias, cursos,
  beneficios, subsidios, postulaciones, salud, prevención (calor, incendios, tránsito, emergencias), cortes, cambios de recorrido.
  false si es policial, elogio o agenda protocolar de autoridades (visitas, saludos, reuniones, ceremonias sin beneficio concreto),
  electoral, duelo, opinión, o si no se entiende qué gana el vecino. También false si cuenta algo que YA OCURRIÓ (un encendido del
  árbol, una ceremonia, un acto, una actividad que ya se realizó) y no deja nada que el vecino pueda hacer o aprovechar desde hoy:
  solo vale lo que viene, lo que está abierto o lo que sigue funcionando.
- "categoria": una de Obras, Servicios, Agenda, Beneficios, Prevención, Salud, Educación, Cultura, Deporte, Medio ambiente, Turismo, Ciudad.
- "titular": máximo 90 caracteres, claro y concreto, sin nombrar autoridades salvo que sea indispensable, sin signos de exclamación.
- "hablado": el titular para decirlo en voz alta, que parta EXACTAMENTE con «En <nombre de la comuna>,» seguido de lo que pasa,
  como una frase natural («En Temuco, hay 18 ferias navideñas con más de mil emprendedores, hasta el 3 de enero.»).
- "resumen": una o dos frases completas, entre 80 y 240 caracteres, con lo útil: qué, dónde (lugar exacto), cuándo (fecha y
  hora si la nota las dice) y requisito o costo. Sin elogios ni adjetivos. Nunca una frase sin verbo ni un resumen que solo repita el titular.
- "vence": la última fecha en que el anuncio sirve (AAAA-MM-DD): el último día de la feria, actividad o plazo, SOLO si la nota
  escribe esa fecha. null si es una obra, un aviso permanente o la nota no la dice (no la supongas). Usa el año que corresponde
  según la fecha de publicación.
- "util": de 1 a 5, cuánto le sirve a un vecino hoy (5 = actividad o plazo próximo con lugar y fecha; 1 = informativo menor).
  Sube un punto lo de la temporada que mueve público y comercio: ferias navideñas, celebración de Año Nuevo, actividades de verano
  y vacaciones (piscinas, playas, festivales, panoramas), porque traen visitantes y ventas a la comuna.
- "motivo": si no es publicable, en 5 palabras.
Si una nota trae "medio", viene de la prensa y solo tiene el titular: publícala solo si el titular deja claro un anuncio de
servicio de la municipalidad o de la comuna, y escribe el resumen solo con lo que dice ese titular.
No inventes cifras, fechas, lugares ni nombres. Responde solo JSON: {"notas": [{"id": "...", "publicable": true, ...}, ...]}"""


# Germán (20-12 01:01): destacar lo de la temporada (ferias navideñas, Año Nuevo, verano y vacaciones), porque trae público, ventas,
# turismo y visibiliza a las comunas. Cada tema vale entre esas fechas (mes-día); lo que calza sube en «Lo más destacado».
TEMPORADAS = [
    ("11-20", "01-06", r"navidad|navide|pesebre|pascuero|año nuevo|ano nuevo|fin de año|fuegos artificiales|pirotec|cena navide|juguetes|regalos"),
    ("12-10", "03-15", r"verano|estival|vacaciones|piscina|playa|balneario|colonias? de verano|escuelas? de verano|campamento|festival|"
                       r"cine al aire libre|carnaval|plan verano|temporada de cruceros|turismo"),
    ("09-01", "09-25", r"fiestas patrias|fondas?|ramadas?|cueca|dieciocho|18 de septiembre"),
    ("02-15", "03-20", r"útiles escolares|utiles escolares|vuelta a clases|matrícula|matricula"),
]


def temporada(texto, hoy):
    md = hoy.strftime("%m-%d")
    for ini, fin, rx in TEMPORADAS:
        dentro = ini <= md <= fin if ini <= fin else (md >= ini or md <= fin)
        if dentro and re.search(rx, texto or "", re.I):
            return True
    return False


def b(s):
    return M.base(s or "")


def limpiar(h):
    h = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", h or "", flags=re.S | re.I)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def fecha_de(s):
    if not s:
        return None
    s = str(s).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    try:
        return email.utils.parsedate_to_datetime(s).date()
    except Exception:  # noqa: BLE001
        pass
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return None
    m = re.search(r"(\d{1,2}) de (" + "|".join(MESES) + r")(?: de|,)? (\d{4})", s, re.I)
    if m:
        return dt.date(int(m[3]), MESES.index(m[2].lower()) + 1, int(m[1]))
    return None


# ---------- lectura de cada municipalidad ----------
def leer_wp(f):
    u = f["url"] + "?per_page=8&_fields=date,link,title,excerpt,content"
    if not M.permitido(u):
        return []
    _, st, _, raw = M.pedir(u, timeout=20, maximo=3000000)
    out = []
    for x in json.loads(M.texto(raw)) if st == 200 else []:
        out.append({"url": x.get("link", ""), "titulo": limpiar((x.get("title") or {}).get("rendered", "")),
                    "fecha": (x.get("date") or "")[:10], "texto": limpiar((x.get("content") or {}).get("rendered", "")
                                                                         or (x.get("excerpt") or {}).get("rendered", ""))[:4000]})
    return out


def leer_rss(f):
    if not M.permitido(f["url"]):
        return []
    _, st, _, raw = M.pedir(f["url"], timeout=20, maximo=3000000)
    t = M.texto(raw)
    out = []
    for it in re.findall(r"<(?:item|entry)\b.*?</(?:item|entry)>", t, flags=re.S | re.I)[:8]:
        def campo(n):
            m = re.search(rf"<{n}\b[^>]*>(.*?)</{n}>", it, flags=re.S | re.I)
            v = (m.group(1) if m else "").strip()
            return re.sub(r"^<!\[CDATA\[|\]\]>$", "", v).strip()
        link = campo("link") or (re.search(r'<link[^>]+href="([^"]+)"', it) or [None, ""])[1]
        cuerpo = campo("content:encoded") or campo("content") or campo("description") or campo("summary")
        out.append({"url": H.unescape(link), "titulo": limpiar(campo("title")), "fecha": (fecha_de(campo("pubDate") or campo("published")
                                                                                                  or campo("updated") or campo("dc:date")) or ""),
                    "texto": limpiar(cuerpo)[:4000]})
    for x in out:
        x["fecha"] = x["fecha"].isoformat() if isinstance(x["fecha"], dt.date) else ""
    return out


def articulo(url):
    """Título, fecha y texto de una nota suelta (para municipalidades sin API ni RSS)."""
    if not M.permitido(url):
        return None
    _, st, _, raw = M.pedir(url, timeout=15, maximo=1500000)
    h = M.texto(raw)
    def meta(p):
        m = re.search(rf'<meta[^>]+(?:property|name|itemprop)=["\']{p}["\'][^>]+content=["\']([^"\']+)', h, re.I) or \
            re.search(rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name|itemprop)=["\']{p}["\']', h, re.I)
        return H.unescape(m.group(1)) if m else ""
    titulo = meta("og:title") or limpiar((re.search(r"<h1\b[^>]*>(.*?)</h1>", h, re.S | re.I) or [None, ""])[1])
    f = fecha_de(meta("article:published_time") or meta("datePublished") or meta("date")
                 or (re.search(r'<time[^>]+datetime=["\']([^"\']+)', h, re.I) or [None, ""])[1])
    cuerpo = limpiar(" ".join(re.findall(r"<p\b[^>]*>(.*?)</p>", h, re.S | re.I)))
    if not f:   # fecha escrita en el texto de la nota, cerca del comienzo
        f = fecha_de(cuerpo[:600]) or fecha_de(limpiar(h)[:3000])
    return {"url": url, "titulo": titulo.strip(), "fecha": f.isoformat() if f else "", "texto": (meta("og:description") + " " + cuerpo)[:4000]}


def leer_html(f):
    final, st, _, raw = M.pedir(f["url"], timeout=20)
    h = M.texto(raw)
    host = urllib.parse.urlsplit(final).netloc
    vistos, out = set(), []
    for href, txt in re.findall(r'<a\b[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h, flags=re.S | re.I):
        u = urllib.parse.urljoin(final, H.unescape(href))
        t = limpiar(txt)
        if urllib.parse.urlsplit(u).netloc != host or u in vistos or len(t) < 25:
            continue
        if not re.search(r"noticia|noticias|news|prensa|actualidad|/\d{4}/\d{2}/", u, re.I):
            # portada sin sección «noticias» reconocible: vale un enlace interno con título largo y dirección de nota («/la-feria-de-…»)
            if not (f.get("tipo") == "portada" and len(t) >= 35 and urllib.parse.urlsplit(u).path.count("-") >= 3):
                continue
        vistos.add(u)
        if len(vistos) > 6:
            break
        try:
            a = articulo(u)
            if a and a["titulo"]:
                out.append(a)
        except Exception:  # noqa: BLE001
            continue
    return out


def leer_prensa(m):
    """Respaldo para municipalidades sin página legible (o sin notas recientes): Google Noticias, búsqueda «Municipalidad de X»
    de los últimos 7 días, si su robots.txt lo permite. La fuente es el medio que publicó la nota (no la municipalidad)."""
    q = urllib.parse.quote(f'"Municipalidad de {m["nombre"]}" when:7d')
    u = f"https://news.google.com/rss/search?q={q}&hl=es-419&gl=CL&ceid=CL:es-419"
    if not M.permitido(u):
        return []
    _, st, _, raw = M.pedir(u, timeout=20, maximo=2000000)
    t = M.texto(raw)
    out = []
    for it in re.findall(r"<item\b.*?</item>", t, flags=re.S | re.I)[:5]:
        def campo(n):
            mm = re.search(rf"<{n}\b[^>]*>(.*?)</{n}>", it, flags=re.S | re.I)
            return re.sub(r"^<!\[CDATA\[|\]\]>$", "", (mm.group(1) if mm else "").strip()).strip()
        medio = limpiar(campo("source"))
        tit = limpiar(campo("title"))
        if medio and tit.endswith(" - " + medio):
            tit = tit[: -len(medio) - 3]
        f = fecha_de(campo("pubDate"))
        if not b(m["nombre"]) in b(tit + " " + limpiar(campo("description"))):
            continue
        out.append({"url": H.unescape(campo("link")), "titulo": tit, "fecha": f.isoformat() if f else "", "texto": tit, "medio": medio})
    return out


# ---------- Exa: páginas municipales que no se dejan leer (regla 436) ----------
# Germán (20-12 02:23): «también te pido que utilices Exa [...] para que a nivel de código también puedas buscar en la página de esos
# municipios alguna otra noticia que pueda ser de utilidad». Exa lee el sitio por nosotros, solo dentro del dominio de la municipalidad
# y solo notas de los últimos 14 días. Es gratis hasta US$10 al mes, compartidos con el Pulso (US$6) y el conector de Claude: esta
# sección usa como máximo US$0,08 al día y US$2 al mes, y nunca deja que el total del mes pase de US$9. Con eso alcanza para unas
# 8 municipalidades por día: se turnan (primero las que nunca se leyeron o hace más días), así cada una se revisa cada semana.
EXA_DIA, EXA_MES, EXA_TOTAL = 0.08, 2.0, 9.0
EXA_USO = os.path.join(RAIZ, "datos", "exa-comunas.json")


def exa_uso(hoy):
    try:
        u = json.load(open(EXA_USO, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        u = {}
    if u.get("mes") != hoy.strftime("%Y-%m"):
        u = {"mes": hoy.strftime("%Y-%m"), "gasto": 0.0, "dias": {}, "ultimo": u.get("ultimo", {})}
    u.setdefault("dias", {})
    u.setdefault("ultimo", {})
    return u


def exa_puede(u, hoy, costo=0.012):
    try:   # lo que ya gastó el resto del sitio este mes (Pulso y conector), para no pasar el cupo gratis
        otro = json.load(open(os.path.join(RAIZ, "datos", "exa-uso.json"), encoding="utf-8"))
        otro = otro.get("gasto", 0.0) if otro.get("mes") == hoy.strftime("%Y-%m") else 0.0
    except Exception:  # noqa: BLE001
        otro = 0.0
    d = hoy.isoformat()
    return (u["dias"].get(d, 0) + costo <= EXA_DIA and u["gasto"] + costo <= EXA_MES and otro + u["gasto"] + costo <= EXA_TOTAL)


def leer_exa(m, hoy, u):
    clave = os.environ.get("EXA_API_KEY", "").strip()
    host = urllib.parse.urlsplit(m.get("sitio") or "").netloc.replace("www.", "")
    if not clave or not host or not exa_puede(u, hoy):
        return []
    cuerpo = {"query": f"noticias de la Municipalidad de {m['nombre']}: actividades, ferias, panoramas, obras, trámites y avisos para vecinos",
              "includeDomains": [host], "startPublishedDate": (hoy - dt.timedelta(days=DIAS_MAX)).isoformat() + "T00:00:00.000Z",
              "numResults": 4, "type": "auto", "contents": {"text": {"maxCharacters": 2500}}}
    req = urllib.request.Request("https://api.exa.ai/search", data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"x-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            j = json.loads(r.read().decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        print("  Exa", m["nombre"], type(ex).__name__)
        return []
    costo = float((j.get("costDollars") or {}).get("total") or 0.012)
    d = hoy.isoformat()
    u["gasto"] = round(u["gasto"] + costo, 6)
    u["dias"][d] = round(u["dias"].get(d, 0) + costo, 6)
    u["ultimo"][m["id"]] = d
    out = []
    for x in j.get("results") or []:
        url = x.get("url", "")
        if host not in urllib.parse.urlsplit(url).netloc:
            continue   # solo notas del sitio oficial de esa municipalidad
        f = fecha_de(x.get("publishedDate") or "")
        out.append({"url": url, "titulo": limpiar(x.get("title") or ""), "fecha": f.isoformat() if f else "",
                    "texto": limpiar(x.get("text") or "")[:4000], "via": "exa", "comuna": m["id"]})
    return out


def con_exa(munis, leidos, hoy, vigentes_por_comuna):
    """Elige a quién leer con Exa: municipalidades con sitio que no se pudo leer o sin noticias vigentes, por turno."""
    u = exa_uso(hoy)
    sin_lectura = {m["id"] for m, notas, e in leidos if e or not notas}
    cand = [m for m in munis if m.get("sitio") and not m.get("atiende")
            and ((m.get("noticias") or {}).get("tipo") in ("ninguna", "portada") or m["id"] in sin_lectura)
            and not vigentes_por_comuna.get(m["id"]) and u["ultimo"].get(m["id"]) != hoy.isoformat()]
    cand.sort(key=lambda m: (u["ultimo"].get(m["id"], ""), (m.get("noticias") or {}).get("tipo") != "ninguna"))
    notas, leidas, otros = [], 0, 0
    for m in cand:
        if exa_puede(u, hoy):
            notas += leer_exa(m, hoy, u)
            leidas += 1
            continue
        # Regla 442: cuando se acaba el cupo del día de Exa, siguen Tavily y Firecrawl (cupos gratis propios)
        host = urllib.parse.urlsplit(m.get("sitio") or "").netloc.replace("www.", "")
        r = B.buscar(f"noticias Municipalidad de {m['nombre']} actividades avisos vecinos", host, DIAS_MAX, 4, permitido=M.permitido)
        if not r and not (B.puede("tavily", 1) or B.puede("firecrawl", 5)):
            break
        u["ultimo"][m["id"]] = hoy.isoformat()
        otros += 1
        for x in r:
            f = fecha_de(x.get("fecha") or "")
            notas.append({"url": x["url"], "titulo": limpiar(x["titulo"]), "fecha": f.isoformat() if f else "",
                          "texto": limpiar(x["texto"])[:4000], "via": x["via"], "comuna": m["id"]})
    if otros:
        print(f"TAVILY/FIRECRAWL · municipalidades leídas {otros} · {B.resumen()}")
    json.dump(u, open(EXA_USO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"EXA · municipalidades leídas {leidas} de {len(cand)} pendientes · notas {len(notas)} · US${u['dias'].get(hoy.isoformat(), 0):.3f} hoy, "
          f"US${u['gasto']:.3f} en el mes")
    return notas


def leer(m):
    f = m.get("noticias") or {}
    try:
        if f.get("tipo") == "wp":
            notas = leer_wp(f)
        elif f.get("tipo") == "rss":
            notas = leer_rss(f)
        elif f.get("tipo") in ("html", "portada"):
            notas = leer_html(f)
        else:
            notas = []
    except Exception as ex:  # noqa: BLE001
        notas, err = [], f"{type(ex).__name__}"
    else:
        err = ""
    hoy = dt.date.today()
    if not any(n.get("fecha") and (hoy - dt.date.fromisoformat(n["fecha"])).days <= DIAS_MAX for n in notas) and not m.get("atiende"):
        try:   # ninguna comuna queda fuera: si su municipalidad no tiene notas recientes legibles, se busca en la prensa
            notas += leer_prensa(m)
        except Exception:  # noqa: BLE001
            pass
    for n in notas:
        n["comuna"] = m["id"]
    return m, notas, err


# ---------- revisión ----------
def cifras(t):
    return set(re.sub(r"[.\s]", "", x) for x in re.findall(r"\d[\d.\s]*\d|\d", t or ""))


def cifras_ok(resumen, fuente):
    f = cifras(fuente)
    return all(c in f or c in ("1",) for c in cifras(resumen))


_P = None


def puerta():
    global _P
    if _P is None:
        sp = importlib.util.spec_from_file_location("puerta", os.path.join(RAIZ, "herramientas", "puerta.py"))
        _P = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(_P)
    return _P


def vigencia_txt(v, hoy):
    if not v:
        return ""
    d = dt.date.fromisoformat(v)
    if d == hoy:
        return "Solo hoy"
    if (d - hoy).days <= 6:
        return f"Hasta el {DIAS_SEM[d.weekday()]} {d.day}"
    return f"Hasta el {d.day} de {MESES[d.month - 1]}"


def hablado_ok(h, nombre, titular):
    h = (h or "").strip()
    if b(h).startswith("en " + b(nombre)):
        return h if h.endswith((".", "!", "?")) else h + "."
    t = (titular or "").strip().rstrip(".")
    return f"En {nombre}, {t[:1].lower() + t[1:]}." if t else ""


PASADO = re.compile(r"\b(hubo|se realiz[oó]|se realizaron|se llev[oó] a cabo|encendi[oó]|celebr[oó]|celebraron|culmin[oó]|finaliz[oó]|"
                    r"se desarroll[oó]|participaron|asistieron|recibieron|inaugur[oó]|disfrutaron|vivieron|reuni[oó])\b", re.I)


def fecha_en_texto(v, texto):
    """¿La nota escribe esa fecha? («3 de enero», «03/01», «3-1»). Si no, la fecha de término es una suposición y no se usa."""
    d = dt.date.fromisoformat(v)
    t = (texto or "").lower()
    return bool(re.search(rf"\b0?{d.day}\s+de\s+{MESES[d.month - 1]}", t) or re.search(rf"\b0?{d.day}[/-]0?{d.month}\b", t)
                or re.search(rf"\b{DIAS_SEM[d.weekday()]}\s+0?{d.day}\b", t))


def basico(item):
    """Controles sin IA que se vuelven a aplicar en cada corrida (también a lo ya guardado)."""
    if PASADO.search((item.get("hv") or "") + " " + (item.get("p") or "")):
        return "cuenta algo que ya ocurrió"
    if len(item.get("p") or "") < 60 or len((item.get("p") or "").split()) < 9:
        return "resumen pobre"
    return ""


def revisar(nota, ia, nombre, hoy):
    """→ (item o None, motivo)."""
    if not ia or not ia.get("publicable"):
        return None, (ia or {}).get("motivo") or "no es de servicio"
    fuente = nota["titulo"] + " " + nota["texto"]
    titular, resumen = (ia.get("titular") or "").strip(), (ia.get("resumen") or "").strip()
    if not titular or not resumen:
        return None, "sin titular o resumen"
    if not cifras_ok(titular + " " + resumen + " " + (ia.get("hablado") or ""), fuente):
        return None, "cifra que la nota no dice"
    v = ia.get("vence")
    if v:
        try:
            if dt.date.fromisoformat(str(v)[:10]) < hoy:
                return None, "vencida"
            v = str(v)[:10]
            if not fecha_en_texto(v, fuente):
                v = None   # la nota no escribe esa fecha: no se muestra «Hasta el…» supuesto
        except ValueError:
            v = None
    if puerta().eventos_vencidos(titular + ". " + resumen, hoy):
        return None, "anuncia algo que ya pasó"
    pub = dt.date.fromisoformat(nota["fecha"])
    return {"c": nota["comuna"], "t": ia.get("categoria") or "Ciudad", "d": pub.strftime("%d-%m-%Y"), "f": nota["fecha"],
            "h": titular[:110], "hv": hablado_ok(ia.get("hablado"), nombre, titular), "p": resumen[:300], "u": nota["url"],
            "v": v, "util": utilidad(ia.get("util")), "tem": temporada(titular + " " + resumen, hoy),
            **({"fu": nota["medio"]} if nota.get("medio") else {})}, ""


def revisar_todo(nota, ia, nombre, hoy):
    item, motivo = revisar(nota, ia, nombre, hoy)
    if item:
        m = basico(item)
        if m:
            return None, m
    return item, motivo


def utilidad(x):
    try:
        return max(1, min(5, int(float(x))))
    except (TypeError, ValueError):
        return 2


def vigente(item, hoy):
    if item.get("v"):
        return dt.date.fromisoformat(item["v"]) >= hoy
    return (hoy - dt.date.fromisoformat(item["f"])).days <= DIAS_MAX


def destacar(items, regiones, n=DESTACADAS, previas=None, hoy=None):
    """Regla 517: «Lo más destacado» rota entre comunas: la que salió destacada ayer baja 2,5 puntos y la de anteayer 1,5;
    lo publicado ayer u hoy sube 1. Así cada día aparecen comunas distintas, sin dejar fuera lo realmente útil."""
    previas = previas or {}
    ayer = set(previas.get("ayer", [])); antes = set(previas.get("antes", []))
    reciente = (hoy - dt.timedelta(days=1)).isoformat() if hoy else "9999"

    def puntos(x):
        p = x["util"] + (1.5 if x.get("tem") else 0) + (1 if x["f"] >= reciente else 0)
        return p - (2.5 if x["c"] in ayer else 1.5 if x["c"] in antes else 0)
    orden = sorted(items, key=lambda x: (-puntos(x), -int(x["f"].replace("-", "")), x["c"]))
    sale, por_c, por_r = [], {}, {}
    for x in orden:
        r = regiones.get(x["c"], "")
        if por_c.get(x["c"]) or por_r.get(r, 0) >= 2:
            continue
        sale.append(x)
        por_c[x["c"]] = 1
        por_r[r] = por_r.get(r, 0) + 1
        if len(sale) >= n:
            break
    return sale


# Regla 586 (25-12-2026, Agente reparador): en EN, PT, FR y DE quedaban 10 párrafos de «Tu Comuna Hoy» en español casi todo el día.
# El sitio los traducía a pedido (/i18n/resto con la IA de Cloudflare), pero ese cupo diario se llena en la tarde y lo que llega
# después espera hasta las 00:00 UTC (reglas 569, 570 y 582). Ahora se traducen aquí, al generarlos, con la IA gratis de este robot,
# y quedan en comunas-hoy.json («tr»: idioma → texto → traducción). El sitio los entrega al tiro, sin gastar su cupo.
# Las claves van como las manda la página: espacios juntados y &, <, > escapados (idioma_resto.js, esc(norm(t))).
IDIOMAS_TR = ("en", "pt", "fr", "de")
TOPE_TR = 180     # textos nuevos por corrida (destacadas primero); lo demás en la corrida siguiente o lo hace el sitio
LOTE_TR = 15
PEDIDO_TR = """Traduce cada texto del español al inglés (en), al portugués de Brasil (pt), al francés (fr) y al alemán (de).
Son noticias de servicio de municipalidades de Chile para el diario Cofrade News.
Reglas: 1) traduce todo el sentido con frases naturales; 2) los nombres propios (comunas, calles, playas, recintos, instituciones,
programas) quedan como están; 3) cifras, fechas, horas, montos y porcentajes iguales a los del original, sin agregar ni quitar datos;
4) sin explicaciones ni comillas extra.
Responde solo JSON: {"t":[{"id":"...","en":"...","pt":"...","fr":"...","de":"..."}]} con el mismo id de cada texto."""


def clave_tr(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tr_valida(es, tr):
    """La traducción sirve si no está vacía, no es el mismo español (salvo textos cortos) y conserva los mismos dígitos."""
    if not isinstance(tr, str) or not tr.strip():
        return False
    tr = tr.strip()
    if tr == es and len(es.split()) >= 4:
        return False
    if not 0.4 <= len(tr) / max(1, len(es)) <= 2.5:
        return False
    return collections.Counter(re.findall(r"\d", tr)) == collections.Counter(re.findall(r"\d", es))


def textos_a_traducir(salida, nombres):
    """Titular, frase hablada y bajada de cada nota (destacadas primero), sin repetir."""
    vistos, orden = set(), []
    for x in list(salida.get("destacadas") or []) + [y for v in (salida.get("noticias") or {}).values() for y in v]:
        n = nombres.get(x.get("c"), x.get("c", ""))
        for s in (x.get("h"), x.get("hv") or (f"En {n}, {x.get('h', '')}." if x.get("h") else ""), x.get("p")):
            k = clave_tr(s)
            if len(k) > 1 and k not in vistos:
                vistos.add(k)
                orden.append(k)
    return orden


def traducir_lista(textos, previo, pedir=None, tope=TOPE_TR):
    """→ {idioma: {texto: traducción}} solo con los textos dados; reusa lo ya traducido y pide lo nuevo (hasta «tope»)."""
    pedir = pedir or ia_gratis.pedir_json
    vig = set(textos)
    tr = {l: {k: v for k, v in ((previo or {}).get(l) or {}).items() if k in vig} for l in IDIOMAS_TR}
    faltan = [k for k in textos if any(k not in tr[l] for l in IDIOMAS_TR)][:tope]
    for i in range(0, len(faltan), LOTE_TR):
        lote = faltan[i:i + LOTE_TR]
        out, mot = pedir(PEDIDO_TR, {"textos": [{"id": str(j), "es": H.unescape(s)} for j, s in enumerate(lote)]},
                         lambda o: isinstance(o, dict) and isinstance(o.get("t"), list))
        if out is None:
            print("Traducción al generar (regla 586): la IA no respondió:", mot)
            break
        por_id = {str(x.get("id")): x for x in out["t"] if isinstance(x, dict)}
        for j, s in enumerate(lote):
            for l in IDIOMAS_TR:
                v = (por_id.get(str(j)) or {}).get(l)
                if s not in tr[l] and tr_valida(H.unescape(s), v):
                    tr[l][s] = clave_tr(H.unescape(v))
    return tr


def traducir_comunas(salida, nombres, previo, pedir=None):
    """→ {idioma: {texto: traducción}} con lo que sigue vigente de «Tu comuna hoy»."""
    return traducir_lista(textos_a_traducir(salida, nombres), previo, pedir)


def main(argv):
    hoy = dt.date.fromisoformat(argv[argv.index("--hoy") + 1]) if "--hoy" in argv else dt.date.today()
    reg = json.load(open(os.path.join(RAIZ, "datos", "municipios.json"), encoding="utf-8"))
    munis = reg["municipios"]
    if "--solo" in argv:
        solo = set(argv[argv.index("--solo") + 1].split(","))
        munis = [m for m in munis if m["id"] in solo]
    nombres = {m["id"]: m["nombre"] for m in reg["municipios"]}
    regiones = {m["id"]: m["region"] for m in reg["municipios"]}
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    if "--rearmar" in argv:   # solo vuelve a armar la salida desde lo guardado (sin leer sitios ni usar IA)
        leidos = []
    else:
        with cf.ThreadPoolExecutor(16) as ex:
            leidos = list(ex.map(leer, [m for m in munis if not m.get("atiende")]))
    errores = {m["id"]: e for m, _, e in leidos if e}
    if leidos and "--sin-exa" not in argv:
        ya = {}
        for x in cache.values():
            if x.get("item") and vigente(x["item"], hoy):
                ya.setdefault(x["item"]["c"], []).append(x["item"])
        extra = con_exa(munis, leidos, hoy, ya)
        if extra:
            leidos.append(({"id": "_exa"}, extra, ""))
    nuevas, vistas = [], 0
    for m, notas, _ in leidos:
        for n in notas:
            if not n.get("url") or not n.get("titulo"):
                continue
            vistas += 1
            if n["url"] in cache:
                continue
            if not n.get("fecha"):
                cache[n["url"]] = {"no": "sin fecha", "visto": hoy.isoformat()}
                continue
            if (hoy - dt.date.fromisoformat(n["fecha"])).days > DIAS_MAX:
                cache[n["url"]] = {"no": "antigua", "visto": hoy.isoformat()}
                continue
            if FUERA.search(n["titulo"]):
                cache[n["url"]] = {"no": "policial, electoral o duelo", "visto": hoy.isoformat()}
                continue
            nuevas.append(n)
    motor = "sin IA"
    if nuevas and "--sin-ia" not in argv:
        motores = set()
        for i in range(0, len(nuevas), 8):
            lote = nuevas[i:i + 8]
            datos = {"hoy": hoy.isoformat(), "notas": [{"id": str(k), "comuna": nombres.get(n["comuna"], n["comuna"]), "publicada": n["fecha"],
                                                         "titulo": n["titulo"], "texto": n["texto"][:2500], **({"medio": n["medio"]} if n.get("medio") else {})}
                                                        for k, n in enumerate(lote)]}
            out, mot = ia_gratis.pedir_json(PEDIDO, datos, lambda o: isinstance(o, dict) and isinstance(o.get("notas"), list))
            if out is None:
                print("IA no respondió para un lote:", mot)
                break   # sin IA no se publica nada nuevo; se reintenta en la próxima corrida
            motores.add(mot)
            por_id = {str(x.get("id")): x for x in out["notas"] if isinstance(x, dict)}
            for k, n in enumerate(lote):
                item, motivo = revisar_todo(n, por_id.get(str(k)), nombres.get(n["comuna"], n["comuna"]), hoy)
                cache[n["url"]] = {"item": item, "visto": hoy.isoformat()} if item else {"no": motivo, "visto": hoy.isoformat()}
        motor = ", ".join(sorted(motores)) or "IA no disponible"
    for u, x in cache.items():   # lo ya aceptado vuelve a pasar los controles sin IA (por si las reglas cambiaron)
        if x.get("item"):
            m = basico(x["item"])
            if m:
                cache[u] = {"no": m, "visto": x.get("visto", hoy.isoformat())}
    # lo vigente, de la caché (incluye lo de días anteriores que sigue valiendo)
    items = [x["item"] for x in cache.values() if x.get("item") and vigente(x["item"], hoy)]
    por_comuna = {}
    for x in sorted(items, key=lambda x: (-x["util"], x["f"]), reverse=False):
        por_comuna.setdefault(x["c"], []).append(x)
    for c in por_comuna:
        por_comuna[c] = sorted(por_comuna[c], key=lambda x: (-(x["util"] + (1.5 if x.get("tem") else 0)), -int(x["f"].replace("-", ""))))[:POR_COMUNA]
        for x in por_comuna[c]:
            x["vt"] = vigencia_txt(x.get("v"), hoy)
    todas = [x for v in por_comuna.values() for x in v]
    try:   # regla 517: comunas destacadas de los días anteriores, para rotar
        hist = dict(json.load(open(SALIDA, encoding="utf-8")).get("rotacion") or {})
    except (OSError, ValueError):
        hist = {}
    dias = sorted(f for f in hist if f < hoy.isoformat())
    previas = {"ayer": hist[dias[-1]] if dias else [], "antes": hist[dias[-2]] if len(dias) > 1 else []}
    corte = (hoy - dt.timedelta(days=45)).isoformat()
    cache = {u: x for u, x in cache.items() if x.get("visto", "") >= corte}
    salida = {"fecha": hoy.isoformat(), "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "motor": motor,
              "cobertura": {"comunas": len(reg["municipios"]), "con_sitio": reg.get("con_sitio"), "leidas": len([x for x in leidos if x[0].get("id") != "_exa"]),
                            "con_noticias": len(por_comuna), "notas_vistas": vistas, "nuevas_revisadas": len(nuevas), "errores": len(errores)},
              "destacadas": destacar(todas, regiones, previas=previas, hoy=hoy), "noticias": por_comuna}
    try:   # regla 586: lo ya traducido en la corrida anterior no se vuelve a pedir
        previo_tr = json.load(open(SALIDA, encoding="utf-8")).get("tr") or {}
    except (OSError, ValueError):
        previo_tr = {}
    if "--sin-ia" in argv:
        salida["tr"] = traducir_comunas(salida, nombres, previo_tr, pedir=lambda *a: (None, "sin IA"))
    else:
        salida["tr"] = traducir_comunas(salida, nombres, previo_tr)
    hist[hoy.isoformat()] = [x["c"] for x in salida["destacadas"]]
    salida["rotacion"] = {f: hist[f] for f in sorted(hist)[-7:]}
    salida["cobertura"]["errores_tipo"] = dict(collections.Counter((e or "?").split(":")[0][:40] for e in errores.values()).most_common(8))
    json.dump(salida, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"TU COMUNA {hoy} · {motor} · municipalidades leídas {len(leidos)} · notas {vistas} · nuevas {len(nuevas)} · "
          f"comunas con noticias {len(por_comuna)} · destacadas {len(salida['destacadas'])} · errores {len(errores)} {salida['cobertura']['errores_tipo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
