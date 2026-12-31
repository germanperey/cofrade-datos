#!/usr/bin/env python3
"""Registro de las municipalidades de Chile para «Tu comuna hoy» (regla 434, 20-12-2026).

Germán (20-12 00:55): «es importante que te cerciores y verifiques bien de que tengamos alguna fuente para extraer noticias de todas
las comunas de Chile, para que ninguna de ellas se sienta excluida. Son 346 comunas [...] islas como Juan Fernández, Isla de Pascua,
está la Antártida [...] tenemos que tratar de hacer el máximo esfuerzo por encontrar alguna página que represente a ese municipio».

Para cada una de las 346 comunas (sitio/modulos/comunas_cl.json) busca el sitio oficial de su municipalidad, en este orden:
  1. Wikidata (propiedad P856, «sitio web oficial»), con una sola consulta.
  2. Nombres de dominio habituales de los municipios chilenos (munixxx.cl, municipalidadxxx.cl, xxx.cl…), solo si responden y la
     portada dice «municipalidad» o «municipio» y el nombre de la comuna.
  3. Exa (búsqueda web), solo para las que sigan sin sitio, con tope de gasto.
Luego detecta de dónde leer sus noticias: la API de WordPress (/wp-json/wp/v2/posts), un canal RSS, o la portada.
Antártica no tiene municipalidad propia: la atiende la de Cabo de Hornos (Puerto Williams).
Respeta robots.txt de cada sitio. Deja datos/municipios.json y un resumen de cobertura.

Uso: python3 herramientas/municipios.py [--sin-exa] [--solo id1,id2]
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "datos", "municipios.json")
UA = "CofradeNews-Comunas/1.0 (+https://www.cofrad.es; noticias de servicio de cada municipalidad)"
ATIENDE = {"antartica": "cabo-de-hornos"}
# 20-12-2026 (regla 435): sitios que hablan de muchas comunas y no son de una municipalidad (Exa los dio para Isla de Pascua,
# Cauquenes, Treguaco y La Higuera). Nunca cuentan como sitio de una comuna.
GENERICOS = ("achm.cl", "amuch.cl", "munitel", "subdere", "sinim", "bcn.cl", "gore", "wikipedia", "facebook", "instagram", "biobiochile",
             "emol", "latercera", "cooperativa", "t13", "24horas", "chilecompra", "mercadopublico", "portaltransparencia")   # comuna sin municipalidad propia → la que la administra


def slug(n):
    s = "".join(ch for ch in unicodedata.normalize("NFD", n.lower()) if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def base(n):
    return slug(n).replace("-", " ")


def comunas():
    d = json.load(open(os.path.join(RAIZ, "sitio", "modulos", "comunas_cl.json"), encoding="utf-8"))
    return [{"id": slug(c[0]), "nombre": c[0], "region": d["regiones"][c[1]], "lat": c[2], "lon": c[3]} for c in d["comunas"]]


def pedir(url, timeout=15, maximo=600000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json,application/xml;q=0.9,*/*;q=0.5",
                                               "Accept-Language": "es-CL,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.geturl(), r.status, r.headers.get("Content-Type", ""), r.read(maximo)


def texto(b):
    for enc in ("utf-8", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", "ignore")


ROBOTS = {}


def permitido(url):
    p = urllib.parse.urlsplit(url)
    raiz = f"{p.scheme}://{p.netloc}"
    if raiz not in ROBOTS:
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, st, _, b = pedir(raiz + "/robots.txt", timeout=10, maximo=200000)
            rp.parse(texto(b).splitlines() if st == 200 else [])
        except Exception:  # noqa: BLE001  sin robots.txt: se permite
            rp.parse([])
        ROBOTS[raiz] = rp
    return ROBOTS[raiz].can_fetch(UA, url)


# ---------- 1. Wikidata ----------
SPARQL = """SELECT ?item ?nombre ?web WHERE {
  ?item wdt:P17 wd:Q298 ; wdt:P856 ?web .
  ?item wdt:P31 ?clase . ?clase rdfs:label ?claseN FILTER(lang(?claseN) = "es")
  FILTER(CONTAINS(LCASE(?claseN), "comuna") || CONTAINS(LCASE(?claseN), "municipalidad"))
  ?item rdfs:label ?nombre FILTER(lang(?nombre) = "es")
}"""


def wikidata():
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(SPARQL)
    try:
        _, _, _, b = pedir(url, timeout=60, maximo=5000000)
        filas = json.loads(texto(b))["results"]["bindings"]
    except Exception as ex:  # noqa: BLE001
        print("Wikidata no respondió:", type(ex).__name__, str(ex)[:120])
        return {}
    out = {}
    for f in filas:
        n = base(re.sub(r"^(municipalidad|ilustre municipalidad|comuna) de ", "", f["nombre"]["value"], flags=re.I))
        out.setdefault(n, []).append(f["web"]["value"])
    print("Wikidata:", len(filas), "filas,", len(out), "nombres")
    return out


# ---------- 2. verificar un sitio ----------
def es_municipal(html, nombre):
    t = base(re.sub(r"<[^>]+>", " ", html[:400000]))
    n = base(nombre)
    return ("municipal" in t or "municipio" in t or "alcald" in t) and n in t


def es_cl(url):
    return (urllib.parse.urlsplit(url or "").hostname or "").endswith(".cl")


def probar(url, nombre):
    # Regla 735: fuera de .cl, un sitio solo entra verificado a mano (municipios-manual.json). Wikidata apuntaba Loncoche a un sitio
    # de apuestas y Lonquimay a un linktr.ee personal.
    if not es_cl(url):
        return None
    try:
        final, st, ct, b = pedir(url, timeout=12)
        if not es_cl(final):
            return None
        if st != 200 or "html" not in ct.lower():
            return None
        h = texto(b)
        return final if es_municipal(h, nombre) else None
    except Exception:  # noqa: BLE001
        return None


def candidatos(c):
    s = c["id"]
    s2 = s.replace("-", "")
    sin_art = re.sub(r"^(la|el|los|las|san|santa|santo)-", "", s).replace("-", "")
    nombres = {s2, s, sin_art}
    urls = []
    for x in nombres:
        for pat in ("https://www.muni{x}.cl", "https://www.muni{x}.cl", "https://www.municipalidad{x}.cl", "https://www.municipalidadde{x}.cl",
                    "https://www.{x}.cl", "https://{x}.cl", "https://www.imunicipalidad{x}.cl", "https://www.i{x}.cl", "https://www.muni-{x}.cl"):
            u = pat.format(x=x)
            if u not in urls:
                urls.append(u)
    return urls


# ---------- 3. Exa ----------
def exa_buscar(c, gasto):
    clave = os.environ.get("EXA_API_KEY", "").strip()
    if not clave:
        return None
    cuerpo = {"query": f"sitio web oficial de la Ilustre Municipalidad de {c['nombre']}, región de {c['region']}, Chile",
              "numResults": 5, "type": "auto"}
    req = urllib.request.Request("https://api.exa.ai/search", data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"x-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            j = json.loads(r.read().decode("utf-8"))
        gasto[0] += float((j.get("costDollars") or {}).get("total") or 0.005)
    except Exception as ex:  # noqa: BLE001
        print("  Exa:", c["nombre"], type(ex).__name__)
        return None
    for x in j.get("results") or []:
        u = x.get("url", "")
        host = urllib.parse.urlsplit(u).netloc
        if not host.endswith(".cl") or any(k in host for k in GENERICOS) or ("gob.cl" in host and "muni" not in host):
            continue
        raiz = f"https://{host}"
        ok = probar(raiz, c["nombre"]) or probar(u, c["nombre"])
        if ok:
            return raiz
        # Algunos municipios bloquean o tardan con los servidores de GitHub: se acepta si Exa lo vio como sitio de esa municipalidad
        tit = base(x.get("title") or "")
        if ("municipal" in tit or "muni" in host) and base(c["nombre"]) in (tit + " " + base(host.replace(".", " "))):
            return raiz
    return None


# ---------- 4. de dónde leer las noticias ----------
def fuente_noticias(sitio):
    p = urllib.parse.urlsplit(sitio)
    raiz = f"{p.scheme}://{p.netloc}"
    wp = raiz + "/wp-json/wp/v2/posts?per_page=3&_fields=date,link,title"
    try:
        if permitido(wp):
            _, st, ct, b = pedir(wp, timeout=12)
            j = json.loads(texto(b))
            if st == 200 and isinstance(j, list) and j and "link" in j[0]:
                return {"tipo": "wp", "url": raiz + "/wp-json/wp/v2/posts", "ultima": j[0].get("date", "")[:10]}
    except Exception:  # noqa: BLE001
        pass
    try:
        final, st, ct, b = pedir(raiz, timeout=12)
        h = texto(b)
    except Exception:  # noqa: BLE001
        return {"tipo": "ninguna"}
    rss = re.findall(r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]*>', h, flags=re.I)
    feeds = []
    for l in rss:
        m = re.search(r'href=["\']([^"\']+)', l)
        if m:
            feeds.append(urllib.parse.urljoin(final, m.group(1)))
    feeds += [raiz + "/feed/", raiz + "/rss", raiz + "/index.php/noticias?format=feed&type=rss", raiz + "/noticias/feed/"]
    for f in feeds:
        if "comments" in f:
            continue
        try:
            if not permitido(f):
                continue
            _, st, ct, b = pedir(f, timeout=12)
            t = texto(b)
            if st == 200 and ("<item" in t or "<entry" in t):
                return {"tipo": "rss", "url": f}
        except Exception:  # noqa: BLE001
            continue
    enlaces = re.findall(r'href=["\']([^"\'#]*(?:noticia|noticias|news|prensa|actualidad)[^"\'#]*)["\']', h, flags=re.I)
    if enlaces:
        return {"tipo": "html", "url": final, "enlaces": len(set(enlaces))}
    return {"tipo": "portada", "url": final}


def main(argv):
    lista = comunas()
    if "--solo" in argv:
        solo = set(argv[argv.index("--solo") + 1].split(","))
        lista = [c for c in lista if c["id"] in solo]
    previo = {}
    try:
        previo = {m["id"]: m for m in json.load(open(SALIDA, encoding="utf-8"))["municipios"]}
    except Exception:  # noqa: BLE001
        pass
    wd = wikidata()
    gasto = [0.0]
    tope_exa = float(os.environ.get("TOPE_EXA", "0.8"))

    try:   # sitios verificados a mano (documentos oficiales de la municipalidad: cuentas públicas, correos @dominio, bases)
        manual = json.load(open(os.path.join(RAIZ, "datos", "municipios-manual.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        manual = {}

    def resolver(c):
        if c["id"] in ATIENDE:
            return c, None, "atendida por " + ATIENDE[c["id"]]
        if manual.get(c["id"], {}).get("sitio"):
            return c, manual[c["id"]]["sitio"], "manual"
        p = previo.get(c["id"])
        if p and p.get("sitio") and probar(p["sitio"], c["nombre"]):
            return c, p["sitio"], p.get("origen", "anterior")
        for u in wd.get(base(c["nombre"]), []):
            ok = probar(u, c["nombre"])
            if ok:
                return c, ok, "wikidata"
        for u in candidatos(c):
            ok = probar(u, c["nombre"])
            if ok:
                return c, ok, "dominio"
        return c, None, ""

    with cf.ThreadPoolExecutor(16) as ex:
        res = list(ex.map(resolver, lista))
    if "--sin-exa" not in argv:
        for i, (c, sitio, origen) in enumerate(res):
            if sitio or origen.startswith("atendida"):
                continue
            if gasto[0] >= tope_exa:
                print("Exa: tope de gasto alcanzado", round(gasto[0], 3))
                break
            u = exa_buscar(c, gasto)
            if u:
                res[i] = (c, u, "exa")
            time.sleep(0.4)

    def fuente(t):
        c, sitio, origen = t
        m = dict(c)
        m.update({"sitio": sitio, "origen": origen, "revisado": dt.date.today().isoformat()})
        if c["id"] in ATIENDE:
            m["atiende"] = ATIENDE[c["id"]]
        fija = manual.get(c["id"], {}).get("noticias") if origen == "manual" else None   # regla 735: sitios en una subcarpeta (Lonquimay)
        m["noticias"] = dict(fija) if fija else fuente_noticias(sitio) if sitio else {"tipo": "ninguna"}
        return m

    hosts = {}
    for c, sitio, origen in res:
        if sitio:
            hosts.setdefault(urllib.parse.urlsplit(sitio).netloc.replace("www.", ""), []).append(c["id"])
    compartidos = {h for h, L in hosts.items() if len(L) > 1}
    res = [(c, None, "sitio compartido descartado") if sitio and urllib.parse.urlsplit(sitio).netloc.replace("www.", "") in compartidos
           else (c, sitio, origen) for c, sitio, origen in res]
    res = [(c, None, "sitio genérico descartado") if sitio and any(k in urllib.parse.urlsplit(sitio).netloc for k in GENERICOS)
           else (c, sitio, origen) for c, sitio, origen in res]
    with cf.ThreadPoolExecutor(12) as ex:
        muni = list(ex.map(fuente, res))
    if "--solo" in argv and previo:
        nuevos = {m["id"]: m for m in muni}
        muni = [nuevos.get(i, m) for i, m in previo.items()]
    cuenta = {}
    for m in muni:
        cuenta[m["noticias"]["tipo"]] = cuenta.get(m["noticias"]["tipo"], 0) + 1
    con_sitio = sum(1 for m in muni if m.get("sitio"))
    sin = [m["nombre"] for m in muni if not m.get("sitio") and not m.get("atiende")]
    out = {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "comunas": len(muni), "con_sitio": con_sitio,
           "por_tipo": cuenta, "sin_sitio": sin, "gasto_exa": round(gasto[0], 3), "municipios": muni}
    json.dump(out, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if gasto[0]:   # regla 436: el gasto en Exa del registro también cuenta en la cuenta de «Tu comuna hoy»
        ruta = os.path.join(RAIZ, "datos", "exa-comunas.json")
        try:
            e = json.load(open(ruta, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            e = {}
        mes = dt.date.today().strftime("%Y-%m")
        if e.get("mes") != mes:
            e = {"mes": mes, "gasto": 0.0, "dias": {}, "ultimo": e.get("ultimo", {})}
        e["gasto"] = round(e.get("gasto", 0) + gasto[0], 6)
        json.dump(e, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"MUNICIPIOS · {len(muni)} comunas · con sitio {con_sitio} · tipos {cuenta} · Exa US${gasto[0]:.3f}")
    print("SIN SITIO:", ", ".join(sin))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
