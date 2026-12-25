#!/usr/bin/env python3
"""Directorio municipal (22-12-2026, pedido de Germán: invitar a cada alcalde a «Tu Comuna Hoy»).

Por cada una de las 345 municipalidades reúne, con su fuente:
  - alcalde o alcaldesa en ejercicio: Wikidata (jefe de gobierno vigente) y lo que dice el propio sitio municipal;
  - un correo INSTITUCIONAL publicado en el sitio oficial (alcaldía, oficina de partes, contacto...). Nunca correos con
    forma de persona (nombre.apellido): Ley 21.719, solo cuentas de cargo o de oficina.
No se sube al repositorio (es público): sale como artefacto del flujo directorio-municipal.yml.
"""
import concurrent.futures as cf, html, json, os, re, sys, time, unicodedata, urllib.parse
import requests

PROFUNDO = os.environ.get("PROFUNDO") == "1"   # 23-12-2026: segunda pasada para las comunas sin correo
UA = {"User-Agent": "Mozilla/5.0 (compatible; CofradeNewsDirectorio/1.0; +https://www.cofrad.es)", "Accept-Language": "es-CL,es;q=0.9"}
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower().strip()


def get(url, t=20, tipo="html"):
    try:
        r = requests.get(url, headers=UA, timeout=t, allow_redirects=True)
        if r.status_code == 200 and tipo in r.headers.get("Content-Type", tipo):
            r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
            return r.url, r.text
    except Exception:  # noqa: BLE001
        pass
    return None, ""


def variantes(base):
    """23-12-2026 (segunda pasada, 181 comunas sin correo; 51 sitios no respondieron): la misma dirección con y sin «www» y por
    http, con más espera. Siempre con la identidad honesta de Cofrade News (UA) y respetando robots.txt: nunca se salta un bloqueo."""
    u = urllib.parse.urlparse(base if "://" in base else "https://" + base)
    h = u.hostname or ""
    hs = [h, h[4:] if h.startswith("www.") else "www." + h]
    out = []
    for esq in ("https", "http"):
        for x in hs:
            v = f"{esq}://{x}{u.path or '/'}"
            if v not in out:
                out.append(v)
    return out


def permitido(u0):
    """robots.txt del sitio: si prohíbe a todos los robots o al nuestro, no se rastrea."""
    import urllib.robotparser
    try:
        pu = urllib.parse.urlparse(u0)
        _, txt = get(f"{pu.scheme}://{pu.netloc}/robots.txt", 10, tipo="text")
        if not txt:
            return True
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(txt.splitlines())
        return rp.can_fetch(UA["User-Agent"], u0)
    except Exception:  # noqa: BLE001
        return True


# ---------------- Wikidata: alcalde vigente por comuna ----------------
SPARQL = """SELECT ?c ?cLabel ?p ?pLabel ?gen ?ini ?fin WHERE {
  ?c wdt:P31 wd:Q25412763 .
  OPTIONAL { ?c p:P6 ?st . ?st ps:P6 ?p . OPTIONAL { ?st pq:P580 ?ini } OPTIONAL { ?st pq:P582 ?fin } OPTIONAL { ?p wdt:P21 ?gen } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "es". } }"""


def wikidata():
    try:
        r = requests.get("https://query.wikidata.org/sparql", params={"query": SPARQL, "format": "json"}, headers=UA, timeout=90)
        filas = r.json()["results"]["bindings"]
    except Exception as ex:  # noqa: BLE001
        print("AVISO wikidata:", ex)
        return {}
    out = {}
    for f in filas:
        n = sa(f["cLabel"]["value"])
        if "p" not in f or "fin" in f:
            continue
        ini = f.get("ini", {}).get("value", "")
        if ini and ini < "2024-12-01":
            continue
        gen = f.get("gen", {}).get("value", "")
        out.setdefault(n, []).append({"nombre": f["pLabel"]["value"], "genero": "f" if gen.endswith("Q6581072") else ("m" if gen.endswith("Q6581097") else ""), "inicio": ini[:10]})
    return out


# ---------------- Wikipedia: ficha de cada comuna (alcalde) ----------------
WAPI = "https://es.wikipedia.org/w/api.php"


def wiki_titulos():
    """Artículo de cada comuna, desde «Anexo:Comunas de Chile» (enlaces de la tabla)."""
    try:
        r = requests.get(WAPI, params={"action": "parse", "page": "Anexo:Comunas de Chile", "prop": "links", "format": "json", "formatversion": 2},
                         headers=UA, timeout=60).json()
        return [l["title"] for l in r["parse"]["links"] if l.get("ns") == 0]
    except Exception as ex:  # noqa: BLE001
        print("AVISO wikipedia anexo:", ex)
        return []


def wiki_alcalde(titulos):
    """{nombre normalizado de la comuna: (alcalde, título del artículo)} leyendo dirigentes_cargos/dirigentes_nombres de la ficha."""
    out = {}
    for i in range(0, len(titulos), 40):
        lote = titulos[i:i + 40]
        try:
            r = requests.get(WAPI, params={"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "titles": "|".join(lote),
                                           "redirects": 1, "format": "json", "formatversion": 2}, headers=UA, timeout=60).json()
        except Exception:  # noqa: BLE001
            continue
        for pg in r.get("query", {}).get("pages", []):
            try:
                w = pg["revisions"][0]["slots"]["main"]["content"]
            except (KeyError, IndexError):
                continue
            if "Ficha" not in w[:3000] or not re.search(r"\bcomuna\b", w[:6000], re.I):
                continue
            nombre = None
            for k in ("", "1", "2", "3"):
                c = re.search(r"\|\s*dirigentes_cargos" + k + r"\s*=\s*([^\n|]*)", w)
                n = re.search(r"\|\s*dirigentes_nombres" + k + r"\s*=\s*([^\n]*)", w)
                if c and n and re.search(r"alcald", c.group(1), re.I):
                    nombre = n.group(1)
                    break
            if not nombre:
                m = re.search(r"\|\s*alcalde\s*=\s*([^\n]*)", w)
                nombre = m.group(1) if m else None
            if not nombre:
                continue
            nombre = re.sub(r"<[^>]+>|\{\{[^}]*\}\}|\([^)]*\)", " ", nombre)
            nombre = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", nombre).split("<br")[0]
            nombre = re.sub(r"\s+", " ", nombre).strip(" ,;-")
            t = re.sub(r"\s*\((?:comuna|Chile|ciudad)[^)]*\)", "", pg["title"])
            if 4 < len(nombre) < 60:
                out[sa(t)] = (nombre, pg["title"])
    return out


# ---------------- sitio municipal: correos y nombre del alcalde ----------------
RX_MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RX_ALC = re.compile(r"\b(Alcaldesa|Alcalde)\s*(?:de\s+[A-ZÁÉÍÓÚÑ][\wáéíóúñ ]{2,30}?[,:]\s*)?((?:[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+|[A-ZÁÉÍÓÚÑ]\.)(?:\s+(?:de\s+la\s+|del\s+|de\s+)?[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+){1,3})")
ROL = [(r"alcald|gabinete|despacho", 6), (r"partes|oficinadepartes|ofpartes|oficina\.partes", 5), (r"^contacto|^informacion|^informaciones|^muni|^municipalidad|^consultas|^atencion", 4),
       (r"^info$|^info[._-]?muni|^recepcion|^ventanilla|^oficina|^secretaria", 3),   # 23-12-2026: cuentas generales que faltaban
       (r"comunicaci|prensa|relacionespublicas|rrpp", 3), (r"oirs|transparencia|secretariamunicipal|secmu", 2)]
PERSONA = re.compile(r"^[a-z]+[._-][a-z]+\d*$|^[a-z]\.?[a-z]{3,}\d*$")
DESCARTE = re.compile(r"\.(png|jpe?g|gif|webp|svg)$|example|sentry|wixpress|godaddy|domain|tusitio|email@|correo@|usuario@", re.I)
# Regla 585 (25-12-2026, rebotes de 26 invitaciones): los correos gratuitos (gmail, yahoo, hotmail...) que traen SINIM o
# sitios viejos estaban casi todos muertos o llenos. Una municipalidad se escribe solo a su dominio institucional.
GRATIS = re.compile(r"@(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|msn|icloud|me|aol|proton(mail)?)\.", re.I)
REBOTADOS = os.path.join(RAIZ, "datos", "correos-rebotados.json")   # solo huellas sha256: el repositorio es público


def huella(c):
    import hashlib
    return hashlib.sha256((c or "").strip().lower().encode()).hexdigest()


def rebotados():
    try:
        return set(json.load(open(REBOTADOS, encoding="utf-8")).get("huellas", []))
    except Exception:  # noqa: BLE001
        return set()


def descartar(c, malos=None):
    """True si el correo no se debe usar nunca: gratuito, ya rebotó o es basura."""
    c = (c or "").strip().lower()
    return (not c or "@" not in c or bool(DESCARTE.search(c)) or bool(GRATIS.search(c))
            or huella(c) in (rebotados() if malos is None else malos))


def entregable(c, resolver=None):
    """Regla 585: el dominio debe recibir correo (registro MX, o al menos A). Dos invitaciones rebotaron porque el
    dominio publicado en el sitio oficial ya no existe (munipica.cl, munilota.cl). None = no se pudo comprobar."""
    import subprocess
    d = c.split("@", 1)[1]
    def dig(t):
        try:
            return subprocess.run(["dig", "+short", t, d], capture_output=True, text=True, timeout=12).stdout.split()
        except Exception:  # noqa: BLE001
            return None
    resolver = resolver or dig
    mx = resolver("MX")
    if mx is None:
        return None
    return bool(mx) or bool(resolver("A"))


def cfemail(h):
    try:
        b = bytes.fromhex(h); k = b[0]
        return "".join(chr(x ^ k) for x in b[1:])
    except Exception:  # noqa: BLE001
        return ""


def dominio(u):
    h = urllib.parse.urlparse(u).hostname or ""
    p = h.split(".")
    return ".".join(p[-3:]) if h.endswith(".gob.cl") or h.endswith(".gov.cl") else ".".join(p[-2:])


def correos(txt):
    t = html.unescape(txt)
    s = set(m.group(0).strip(".").lower() for m in RX_MAIL.finditer(t))
    s |= {cfemail(h).lower() for h in re.findall(r'data-cfemail="([0-9a-f]+)"', t)}
    s |= {urllib.parse.unquote(m).split("?")[0].lower() for m in re.findall(r'mailto:([^"\'>\s]+)', t)}
    return {x for x in s if "@" in x and not DESCARTE.search(x)}


def mismo_municipio(d, dom, comuna):
    if d == dom or d.endswith("." + dom) or dom.endswith("." + d):
        return True
    if not d.endswith(".cl"):
        return False
    tok = lambda x: set(t for t in re.split(r"[^a-z]+", x.replace("muni", " muni ")) if len(t) >= 4) - {"muni", "gob", "gov", "www"}
    c = re.sub(r"[^a-z]", "", sa(comuna))
    base = d.split(".")[-2]
    return bool(tok(d) & tok(dom)) or (len(c) >= 4 and c[:6] in base)


def puntaje(mail, dom, comuna=""):
    if descartar(mail):
        return 0
    loc, d = mail.split("@", 1)
    if not mismo_municipio(d, dom, comuna):
        return 0
    for rx, p in ROL:
        if re.search(rx, loc):
            return p
    return 0   # cualquier otra cuenta (posible persona) no se usa


def sitio(m):
    base = m.get("sitio") or ""
    r = {"id": m["id"], "comuna": m["nombre"], "region": m["region"], "sitio": base, "correos": [], "alcalde_sitio": [], "paginas": 0}
    if not base:
        return r
    u0, t0 = None, ""
    for v in (variantes(base) if PROFUNDO else [base]):
        u0, t0 = get(v, 35 if PROFUNDO else 20)
        if t0:
            break
    if not t0:
        r["motivo"] = "sin respuesta"
        return r
    if PROFUNDO and not permitido(u0):
        r["motivo"] = "robots.txt no permite"
        return r
    dom = dominio(u0)
    pags = [(u0, t0)]
    links = re.findall(r'href="([^"#]+)"[^>]*>(.*?)</a>', t0, re.S | re.I)
    quiero = []
    for h, txt in links:
        k = sa(re.sub("<[^>]+>", " ", txt) + " " + h)
        if re.search(r"contact|partes|transparencia|alcald|autoridad|municipio|directorio|oirs|nosotros|gabinete|telefon|atencion|quienes", k):
            full = urllib.parse.urljoin(u0, h)
            if dominio(full) == dom and full not in quiero and not re.search(r"\.(pdf|jpg|png|docx?|xlsx?)$", full, re.I):
                quiero.append(full)
    for ruta in ("/contacto", "/contactos", "/oficina-de-partes", "/transparencia", "/alcalde", "/alcaldia"):
        full = urllib.parse.urljoin(u0, ruta)
        if full not in quiero:
            quiero.append(full)
    if PROFUNDO:   # segunda pasada: más rutas típicas, el mapa del sitio y un nivel más de enlaces
        for ruta in ("/contactenos", "/contacto/", "/municipio/contacto", "/guia-telefonica", "/telefonos", "/directorio", "/directorio-municipal",
                     "/transparencia-activa", "/oirs", "/municipalidad/contacto", "/la-municipalidad", "/alcaldia/", "/gabinete"):
            full = urllib.parse.urljoin(u0, ruta)
            if full not in quiero:
                quiero.append(full)
        _, sm = get(urllib.parse.urljoin(u0, "/sitemap.xml"), 15, tipo="xml")
        for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sm or "")[:400]:
            if re.search(r"contact|partes|transparen|alcald|gabinete|telefon|directorio|oirs|atencion|unidades|departamento|funcionari", sa(loc)) and dominio(loc) == dom and loc not in quiero:
                quiero.append(loc)
    for full in quiero[:(40 if PROFUNDO else 14)]:
        u, t = get(full, 20 if PROFUNDO else 15)
        if t:
            pags.append((u, t))
            if PROFUNDO and len(pags) < 45:   # un nivel más: enlaces de contacto dentro de las páginas de contacto
                for h, txt in re.findall(r'href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S | re.I):
                    k = sa(re.sub("<[^>]+>", " ", txt) + " " + h)
                    f2 = urllib.parse.urljoin(u, h)
                    if re.search(r"contact|partes|telefon|directorio|gabinete|alcald|unidades|departamento", k) and dominio(f2) == dom and f2 not in quiero \
                            and not re.search(r"\.(pdf|jpg|png|docx?|xlsx?)$", f2, re.I):
                        quiero.append(f2)
    vistos = {}
    for u, t in pags:
        for c in correos(t):
            p = puntaje(c, dom, m["nombre"])
            if p and (c not in vistos or vistos[c][0] < p):
                vistos[c] = (p, u)
        plano = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
        for g, n in RX_ALC.findall(plano):
            if len(n.split()) >= 2 and not re.search(r"Concejo|Municipal|Secretar|Noticias|Ilustre|Director|Organigrama|Concejal|Tr[aá]mite|Cuenta|Noviembre|Diciembre|Octubre|Enero|Comuna|Regi[oó]n", n):
                r["alcalde_sitio"].append([g.lower(), n.strip(), u])
    r["paginas"] = len(pags)
    r["correos"] = [{"correo": c, "puntaje": p, "fuente": u} for c, (p, u) in sorted(vistos.items(), key=lambda x: -x[1][0])][:5]
    return r


# ---------------- 23-12-2026: directorios que cubren todas las municipalidades ----------------
# SINIM (SUBDERE, oficial): la ficha comunal trae «Email:». AChM (Asociación Chilena de Municipalidades): «Correo».
# Se consultan antes que el sitio; cada correo queda con su fuente para revisarlo.
def sinim_codigos():
    _, t = get("https://datos.sinim.gov.cl/datos_municipales.php", 40)
    cod = {}
    for v, n in re.findall(r'<option[^>]*value="(\d{4,5})"[^>]*>\s*([^<]+?)\s*</option>', t or ""):
        cod.setdefault(sa(n), v.zfill(5))
    return cod


def sinim_correo(cut):
    if not cut:
        return ""
    _, t = get(f"https://datos.sinim.gov.cl/impresion_ficha_comunal.php?municipio={cut}", 30)
    plano = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or "")))
    m = re.search(r"Email:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", plano)
    return m.group(1).lower() if m else ""


def achm_correo(mid):
    _, t = get(f"https://www.achm.cl/municipios/{mid}", 30)
    plano = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or "")))
    m = re.search(r"Correo\s*:?\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", plano)
    return m.group(1).lower() if m else ""


def directorios(r, cod):
    """Suma los correos de SINIM y AChM: 5 si son del dominio municipal (o su sitio no respondió), 3 si son de otro dominio."""
    dom = dominio(r.get("sitio") or "") if r.get("sitio") else ""
    for fuente, c in (("SINIM (SUBDERE)", sinim_correo(cod.get(sa(r["comuna"])))), ("AChM", achm_correo(r["id"]))):
        if not c or descartar(c) or any(x["correo"] == c for x in r["correos"]):
            continue
        d = c.split("@", 1)[1]
        # regla 585: SINIM y AChM están desactualizados (3 de los rebotes salieron de ahí): van bajo lo que publica el sitio
        p = 2 if (not dom or mismo_municipio(d, dom, r["comuna"])) else 0
        if not p:
            continue
        r["correos"].append({"correo": c, "puntaje": p, "fuente": fuente})
    r["correos"].sort(key=lambda x: -x["puntaje"])


def main():
    mun = json.load(open(os.path.join(RAIZ, "datos", "municipios.json"), encoding="utf-8"))["municipios"]
    if len(sys.argv) > 1:
        mun = [m for m in mun if m["id"] in sys.argv[1:]]
    wd = wikidata()
    print("wikidata comunas con alcalde vigente:", len(wd))
    wk = wiki_alcalde(wiki_titulos())
    print("wikipedia comunas con alcalde en la ficha:", len(wk))
    res = []
    cod = sinim_codigos() if PROFUNDO else {}
    print("códigos SINIM:", len(cod))
    with cf.ThreadPoolExecutor(12) as ex:
        for i, r in enumerate(ex.map(sitio, mun)):
            r["alcalde_wikidata"] = wd.get(sa(r["comuna"]), [])
            r["alcalde_wikipedia"] = wk.get(sa(r["comuna"]))
            if PROFUNDO:
                directorios(r, cod)
            res.append(r)
            if i % 25 == 0:
                print(i, r["comuna"], r["correos"][:1], r["alcalde_sitio"][:1], r["alcalde_wikidata"][:1], flush=True)
    for r in res:   # regla 585: solo quedan correos cuyo dominio recibe correo
        for x in r["correos"]:
            x["entregable"] = entregable(x["correo"])
        r["correos"] = [x for x in r["correos"] if x["entregable"] is not False]
    os.makedirs("salida", exist_ok=True)
    json.dump({"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "municipios": res}, open("salida/directorio-municipal.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("con correo:", sum(1 for r in res if r["correos"]), "de", len(res), "· con alcalde en el sitio:", sum(1 for r in res if r["alcalde_sitio"]),
          "· con alcalde en wikidata:", sum(1 for r in res if r["alcalde_wikidata"]), "· en wikipedia:", sum(1 for r in res if r["alcalde_wikipedia"]))


if __name__ == "__main__":
    main()
