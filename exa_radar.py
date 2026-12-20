"""Cofrade News · Radar Exa (regla 179, 10-12-2026).

Germán: «Integra EXA a nuestro proyecto "Cofrade News" para buscar información, y sácale el mayor rendimiento posible Gratis».

Qué hace: después de afinar() el pulso, mira qué secciones quedaron cortas (menos de 5 titulares visibles, o Deportes con menos de
3 disciplinas) y le pide a Exa (búsqueda «lite», la más barata: US$4 por 1.000) notas de las últimas 12 horas solo en medios
serios en español. Lo que llega entra como candidato y pasa por TODAS las reglas de siempre (sin crónica policial, cada nota en su
sección, Chile solo política nacional). Exa solo descubre el enlace: en la portada va el título del propio medio, su nombre y su
enlace, nunca texto generado por Exa (sus términos, §4.2(a), limitan reproducir lo obtenido por el servicio).

Gratis y con freno (clave EXA_API_KEY creada por Germán el 10-12-2026): el plan Starter de Exa da US$10 al mes (más US$10 una vez al terminar el registro) sin tarjeta, y al agotarse
responde 402 (no cobra). Este radar se gasta como máximo US$6 al mes y US$0,20 al día, y 6 búsquedas por corrida; lo demás queda
para el conector de Exa en Claude. Cada gasto se anota con el costo que informa Exa en datos/exa-uso.json. Sin la clave
EXA_API_KEY no hace nada y el pulso sigue igual.
"""
import datetime as dt
import json
import os
import re

URL = "https://api.exa.ai/search"
TOPE_MES = 6.00          # US$ del mes para el pulso (de US$10 gratis); el resto, para el conector de Claude
TOPE_DIA = 0.20          # US$ por día (unas 50 búsquedas lite)
POR_CORRIDA = 6          # búsquedas por corrida del pulso (9 corridas al día)
COSTO_LITE = 0.004       # si Exa no informa el costo
HORAS = 12
ARCHIVO = "exa-uso.json"

CHILE = ["latercera.com", "emol.com", "biobiochile.cl", "cooperativa.cl", "df.cl", "elmostrador.cl", "ex-ante.cl",
         "adnradio.cl", "cnnchile.com", "t13.cl", "24horas.cl", "theclinic.cl", "ciperchile.cl", "eldinamo.cl", "elmercurio.com"]
MUNDO = ["infobae.com", "france24.com/es", "dw.com/es", "elpais.com", "bbc.com/mundo", "efe.com", "cnnespanol.cnn.com",
         "rtve.es", "elmundo.es", "lavanguardia.com"]
DOMINIOS = {
    "Chile": CHILE,
    "Economía": ["df.cl", "latercera.com/pulso", "emol.com", "elmostrador.cl/mercados", "biobiochile.cl", "ex-ante.cl", "cooperativa.cl"],
    "Mundo": MUNDO,
    "Economía mundial": ["cincodias.elpais.com", "expansion.com", "eleconomista.es", "bloomberglinea.com", "infobae.com", "dw.com/es",
                         "elpais.com/economia", "france24.com/es"],
    "Tecnología": ["xataka.com", "fayerwayer.com", "hipertextual.com", "genbeta.com", "elpais.com/tecnologia", "infobae.com/tecno",
                   "latercera.com", "biobiochile.cl", "wwwhatsnew.com"],
    "Ciencia": ["agenciasinc.es", "muyinteresante.com", "nationalgeographic.com.es", "elpais.com/ciencia", "bbc.com/mundo",
                "latercera.com", "biobiochile.cl", "dw.com/es", "theconversation.com/es"],
    "Emprendimiento": ["df.cl", "ecosistemastartup.com", "elmostrador.cl", "latercera.com", "emol.com", "pymempresario.com",
                       "bloomberglinea.com", "contxto.com", "forbes.cl"],
    "Deportes": ["latercera.com/el-deportivo", "as.com", "marca.com", "biobiochile.cl", "cooperativa.cl", "adnradio.cl",
                 "emol.com", "mundodeportivo.com", "espn.com", "redgol.cl", "elgrafico.cl"],
}
CONSULTA = {
    "Chile": "Noticia de hoy de un medio chileno sobre política nacional de Chile, el Gobierno, el Congreso o una ley",
    "Economía": "Noticia de hoy de un medio chileno sobre la economía de Chile, empresas, mercado o Banco Central",
    "Mundo": "Noticia internacional de hoy en español sobre política, diplomacia o conflictos en el mundo",
    "Economía mundial": "Noticia de hoy en español sobre mercados, bolsas, comercio o economía internacional",
    "Tecnología": "Noticia de hoy en español sobre tecnología, inteligencia artificial, software o dispositivos",
    "Ciencia": "Noticia de hoy en español sobre un descubrimiento científico, salud, espacio o medio ambiente",
    "Emprendimiento": "Noticia de hoy en español sobre emprendimiento, startups, inversión o pymes en Chile o Latinoamérica",
    "Deportes": "Noticia deportiva de hoy en español sobre tenis, básquetbol, automovilismo, ciclismo, golf, rugby o atletismo",
}
NOMBRES = {"latercera.com": "La Tercera", "emol.com": "Emol", "biobiochile.cl": "BioBioChile", "cooperativa.cl": "Cooperativa",
           "df.cl": "Diario Financiero", "elmostrador.cl": "El Mostrador", "ex-ante.cl": "Ex-Ante", "adnradio.cl": "ADN Radio Chile",
           "cnnchile.com": "CNN Chile", "t13.cl": "T13", "24horas.cl": "24 Horas", "theclinic.cl": "The Clinic",
           "ciperchile.cl": "CIPER", "eldinamo.cl": "El Dínamo", "elmercurio.com": "El Mercurio", "infobae.com": "Infobae",
           "france24.com": "France 24 en español", "dw.com": "DW en español", "elpais.com": "El País", "bbc.com": "BBC Mundo",
           "efe.com": "EFE", "cnnespanol.cnn.com": "CNN en Español", "rtve.es": "RTVE", "elmundo.es": "El Mundo",
           "lavanguardia.com": "La Vanguardia", "cincodias.elpais.com": "Cinco Días", "expansion.com": "Expansión",
           "eleconomista.es": "El Economista", "bloomberglinea.com": "Bloomberg Línea", "xataka.com": "Xataka",
           "fayerwayer.com": "FayerWayer", "hipertextual.com": "Hipertextual", "genbeta.com": "Genbeta",
           "wwwhatsnew.com": "WWWhatsnew", "agenciasinc.es": "Agencia SINC", "muyinteresante.com": "Muy Interesante",
           "nationalgeographic.com.es": "National Geographic España", "theconversation.com": "The Conversation",
           "ecosistemastartup.com": "Ecosistema Startup", "pymempresario.com": "PyMEmpresario", "contxto.com": "Contxto",
           "forbes.cl": "Forbes Chile", "as.com": "AS", "marca.com": "Marca", "mundodeportivo.com": "Mundo Deportivo",
           "espn.com": "ESPN", "redgol.cl": "RedGol", "elgrafico.cl": "El Gráfico Chile"}


# Lo que llega por Exa exige aquí un vocabulario de sección (en Emprendimiento, más estricto que afinar()): una nota que Exa trae para «Ciencia» debe hablar de ciencia.
ENCAJE = {
    "Ciencia": re.compile(r"cient[ií]f|investigador|estudio|descubr|especie|\bnasa\b|espacio|planeta|astr[oó]n|\bclima|calentamiento"
                          r"|\bsalud\b|enfermedad|c[aá]ncer|vacuna|m[eé]dic|gen[eé]tic|\bf[ií]sica|qu[ií]mica|biolog|oc[eé]ano|glaciar"
                          r"|volc[aá]n|f[oó]sil|dinosaur|cerebro|neuro|\bluna\b|\bmarte\b|sat[eé]lite|ecosistema|biodiversidad", re.I),
    "Mundo": re.compile(r"gobierno|president|elecci|guerra|\bataque|ucrania|rusia|israel|gaza|\bonu\b|\botan\b|cumbre|ministr"
                        r"|parlament|diplom|sanci[oó]n|frontera|acuerdo|tregua|\bpapa\b|trump|\bue\b|europa|china|ir[aá]n|venezuela"
                        r"|argentin|brasil|m[eé]xico|per[uú]\b|colombia|estados unidos|eeuu|alemania|francia|reino unido|jap[oó]n|india", re.I),
    "Chile": re.compile(r"\bchile|gobierno|senado|c[aá]mara|diputad|senador|ministr|congreso|proyecto de ley|\bley\b|president"
                        r"|la moneda|kast|boric|contralor|fiscal nacional|tribunal constitucional|reforma|subsecretar", re.I),
    "Emprendimiento": re.compile(r"emprend|startup|start-up|\bpymes?\b|fundador|aceleradora|incubadora|corfo|sercotec|\bronda\b"
                                r"|capital de riesgo|venture|unicornio|scale-?up|innovaci|crowdfunding|\bseed\b", re.I),   # una megainversión minera no es emprendimiento
    "Economía mundial": re.compile(r"econom|mercado|bolsa|acciones|wall street|inflaci|\btasas?\b|banco central|\bfed\b|\bbce\b"
                                   r"|arancel|comercio|petr[oó]leo|\bpib\b|deuda|d[oó]lar|euro\b|empresa|inversi|exporta", re.I),
}


def encaja(seccion, titulo):
    rx = ENCAJE.get(seccion)
    return bool(rx.search(titulo)) if rx else True


def _host(url):
    h = re.sub(r"^https?://", "", str(url)).split("/")[0].lower()
    return h[4:] if h.startswith("www.") else h


def medio(url):
    h = _host(url)
    for dom in sorted(NOMBRES, key=len, reverse=True):
        if h == dom or h.endswith("." + dom):
            return NOMBRES[dom]
    return h


def limpiar_titulo(t, nombre):
    """Quita la cola « | La Tercera» o « - Emol» que algunos medios ponen en el título de la página."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    partes = re.split(r"\s+[|–—-]\s+", t)
    clave = nombre.split()[0].lower() if nombre else ""
    if len(partes) > 1 and clave and clave in partes[-1].lower() and len(partes[-1]) <= 40:
        t = " ".join(partes[:-1]).strip()
    return t


def _clave(t):
    return re.sub(r"[\W_]+", "", str(t).lower())[:40]


def faltan(afinadas, secciones, por_seccion, disciplina=None):
    """Secciones cortas, de la más corta a la menos corta. Deportes también cuenta si tiene menos de 3 disciplinas visibles."""
    vis = {s["seccion"]: s.get("notas") or [] for s in afinadas or []}
    out = []
    for nombre in secciones:
        n = len(vis.get(nombre, []))
        deficit = por_seccion - n
        if nombre == "Deportes" and disciplina and n:
            dis = {disciplina(x["titulo"], x.get("medio") or "") for x in vis[nombre]}
            deficit = max(deficit, 3 - len(dis))
        if deficit > 0 and nombre in CONSULTA:
            out.append((deficit, nombre))
    return [s for _, s in sorted(out, key=lambda x: -x[0])]


def leer_uso(carpeta, hoy):
    try:
        u = json.load(open(os.path.join(carpeta, ARCHIVO), encoding="utf-8"))
    except Exception:   # noqa: BLE001 — archivo nuevo o dañado: se parte de cero
        u = {}
    mes = hoy[:7]
    if u.get("mes") != mes:
        u = {"mes": mes, "gasto": 0.0, "llamadas": 0, "dias": {}, "agotado": False}
    u.setdefault("dias", {})
    u["dias"] = {d: v for d, v in u["dias"].items() if d.startswith(mes)}
    return u


def guardar_uso(carpeta, u):
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
        json.dump(u, open(os.path.join(carpeta, ARCHIVO), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _pedir_http(cuerpo, clave):
    import requests
    r = requests.post(URL, json=cuerpo, headers={"x-api-key": clave, "Content-Type": "application/json"}, timeout=20)
    datos = {}
    try:
        datos = r.json()
    except Exception:   # noqa: BLE001
        pass
    return r.status_code, datos


def _hora_local(fecha, tz):
    """'2026-12-10T13:05:00.000Z' → ('2026-12-10 10:05', '10:05') en hora de Chile. Medianoche exacta en UTC suele ser «solo
    fecha»: se descarta porque no se sabe si la nota es de hoy."""
    s = str(fecha or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", s) or re.match(r"^\d{4}-\d{2}-\d{2}T00:00:00(\.0+)?Z?$", s):
        return None
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    d = d.astimezone(tz)
    return d.strftime("%Y-%m-%d %H:%M"), d.strftime("%H:%M")


def _respaldo_tavily(secs, crudo, urls, vistos, ahora, es_espanol, info):
    """Regla 442: Tavily (cupo gratis de 1.000 créditos al mes, tope en herramientas/buscadores.py) para las secciones cortas."""
    try:
        import sys as _s
        _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
        import buscadores as B
        import email.utils as eu
    except Exception:   # noqa: BLE001
        return 0
    sumadas = 0
    for sec in secs:
        res = B.tavily(CONSULTA[sec], dias=2, maximo=8, dominios=DOMINIOS[sec], noticias=True)
        nuevas = []
        for r in res:
            url, nombre = r["url"], medio(r["url"])
            titulo = limpiar_titulo(r["titulo"], nombre)
            try:
                f = eu.parsedate_to_datetime(r["fecha"]) if "," in r["fecha"] else dt.datetime.fromisoformat(r["fecha"].replace("Z", "+00:00"))
                if f.tzinfo is None:
                    f = f.replace(tzinfo=dt.timezone.utc)
                f = f.astimezone(ahora.tzinfo)
            except Exception:   # noqa: BLE001 — sin hora no entra (el pulso muestra la hora de cada nota)
                continue
            if (ahora - f).total_seconds() > HORAS * 3600:
                continue
            u = url.split("#")[0].rstrip("/")
            if not (re.match(r"^https?://", url) and len(titulo) >= 20 and es_espanol(titulo) and encaja(sec, titulo)):
                continue
            if u in urls or _clave(titulo) in vistos:
                continue
            urls.add(u)
            vistos.add(_clave(titulo))
            nuevas.append({"titulo": titulo[:220], "medio": nombre, "url": url, "hora": f.strftime("%H:%M"), "via": "tavily"})
        if nuevas:
            s = next((x for x in crudo if x["seccion"] == sec), None)
            if s is None:
                crudo.append({"seccion": sec, "notas": [], "extra": []})
                s = crudo[-1]
            s["extra"] = (s.get("extra") or []) + nuevas
            sumadas += len(nuevas)
        info.setdefault("tavily", []).append({"seccion": sec, "nuevas": len(nuevas)})
    return sumadas


def completar(crudo, afinadas, estado, carpeta, ahora, secciones, por_seccion, es_espanol, disciplina=None, clave=None, pedir=None):
    """Busca en Exa candidatos para las secciones cortas y los suma a `crudo` (la lista antes de afinar). Devuelve cuántos sumó.
    `pedir(cuerpo, clave) -> (status, json)` se puede cambiar en las pruebas. Nunca lanza errores hacia el pulso."""
    clave = clave if clave is not None else os.environ.get("EXA_API_KEY", "").strip()
    info = {"ok": False, "llamadas": 0, "agregadas": 0, "secciones": []}
    estado["exa"] = info
    if not clave:
        info["motivo"] = "sin clave EXA_API_KEY"
        cortas = faltan(afinadas, secciones, por_seccion, disciplina)
        urls = {str(n.get("url", "")).split("#")[0].rstrip("/") for s in crudo for n in (s.get("notas") or []) + (s.get("extra") or [])}
        vistos = {_clave(n.get("titulo", "")) for s in crudo for n in (s.get("notas") or []) + (s.get("extra") or [])}
        return _respaldo_tavily(cortas[:POR_CORRIDA], crudo, urls, vistos, ahora, es_espanol, info)
    hoy = ahora.strftime("%Y-%m-%d")
    uso = leer_uso(carpeta, hoy) if carpeta else {"mes": hoy[:7], "gasto": 0.0, "llamadas": 0, "dias": {}, "agotado": False}
    if uso.get("agotado"):
        info["motivo"] = "saldo gratis del mes agotado (402)"
        info["gasto_mes"] = round(uso["gasto"], 4)
        return 0
    pedir = pedir or _pedir_http
    cortas = faltan(afinadas, secciones, por_seccion, disciplina)
    urls = {str(n.get("url", "")).split("#")[0].rstrip("/") for s in crudo for n in (s.get("notas") or []) + (s.get("extra") or [])}
    vistos = {_clave(n.get("titulo", "")) for s in crudo for n in (s.get("notas") or []) + (s.get("extra") or [])}
    desde = (ahora.astimezone(dt.timezone.utc) - dt.timedelta(hours=HORAS)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    sumadas = 0
    for sec in cortas[:POR_CORRIDA]:
        if uso["gasto"] + COSTO_LITE > TOPE_MES or uso["dias"].get(hoy, 0) + COSTO_LITE > TOPE_DIA:
            info["motivo"] = "tope de gasto alcanzado (US$%.2f al mes, US$%.2f al día)" % (TOPE_MES, TOPE_DIA)
            break
        cuerpo = {"query": CONSULTA[sec], "type": "lite", "numResults": 10, "includeDomains": DOMINIOS[sec],
                  "startPublishedDate": desde, "userLocation": "CL"}
        try:
            status, datos = pedir(cuerpo, clave)
        except Exception as ex:   # noqa: BLE001 — sin red o Exa caído: el pulso sigue con lo que tenía
            info["error"] = type(ex).__name__
            break
        info["llamadas"] += 1
        if status == 402:
            uso["agotado"] = True
            info["motivo"] = "saldo gratis del mes agotado (402)"
            break
        if status in (401, 403):
            info["motivo"] = "clave rechazada (%d)" % status
            break
        if status != 200:
            info["error"] = "HTTP %d" % status
            continue
        costo = float(((datos or {}).get("costDollars") or {}).get("total") or COSTO_LITE)
        uso["gasto"] = round(uso["gasto"] + costo, 6)
        uso["llamadas"] += 1
        uso["dias"][hoy] = round(uso["dias"].get(hoy, 0) + costo, 6)
        nuevas = []
        for r in (datos or {}).get("results") or []:
            url = str(r.get("url") or "")
            hora = _hora_local(r.get("publishedDate"), ahora.tzinfo)
            nombre = medio(url)
            titulo = limpiar_titulo(r.get("title"), nombre)
            u = url.split("#")[0].rstrip("/")
            if not (re.match(r"^https?://", url) and hora and len(titulo) >= 20 and es_espanol(titulo) and encaja(sec, titulo)):
                continue
            if u in urls or _clave(titulo) in vistos:
                continue
            urls.add(u)
            vistos.add(_clave(titulo))
            nuevas.append({"titulo": titulo[:220], "medio": nombre, "url": url, "hora": hora[1], "fecha": hora[0], "via": "exa"})
        if nuevas:
            nuevas.sort(key=lambda n: n["fecha"], reverse=True)
            for n in nuevas:
                n.pop("fecha", None)
            s = next((x for x in crudo if x["seccion"] == sec), None)
            if s is None:
                crudo.append({"seccion": sec, "notas": [], "extra": []})
                s = crudo[-1]
            s["extra"] = (s.get("extra") or []) + nuevas
            sumadas += len(nuevas)
        info["secciones"].append({"seccion": sec, "nuevas": len(nuevas)})
    # Regla 442: si Exa no pudo (sin clave, sin saldo o tope del día), las secciones cortas que quedaron se completan con Tavily
    if info.get("motivo") or info.get("error") or not info["llamadas"]:
        hechas = {x["seccion"] for x in info["secciones"]}
        sumadas += _respaldo_tavily([s_ for s_ in cortas[:POR_CORRIDA] if s_ not in hechas], crudo, urls, vistos, ahora, es_espanol, info)
    info.update(ok=info["llamadas"] > 0 and "error" not in info and not uso.get("agotado"), agregadas=sumadas,
                gasto_mes=round(uso["gasto"], 4), gasto_hoy=round(uso["dias"].get(hoy, 0), 4))
    if info["llamadas"] or uso.get("agotado"):
        guardar_uso(carpeta, uso)
    return sumadas
