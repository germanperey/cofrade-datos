"""Buscadores de respaldo junto a Exa: Tavily y Firecrawl (regla 442, 20-12-2026).

Germán, 04:10: «buscar otros 2 buscadores más, además de Exa, para ir maximizando y acelerando la búsqueda de contenido, en el caso de
las municipalidades y también para las otras secciones».

Ambos tienen un cupo gratis mensual sin tarjeta (noviembre de 2026): Tavily 1.000 créditos (búsqueda básica = 1 crédito) y Firecrawl
1.000 créditos (búsqueda = 2 créditos por cada 10 resultados y 1 crédito por cada página leída). Aquí se usa como máximo el 90 % de
cada cupo, repartido por día, y el gasto queda en datos/buscadores-uso.json. Sin su clave (TAVILY_API_KEY, FIRECRAWL_API_KEY) cada
buscador simplemente no se usa.

Respeto: Firecrawl solo lee el texto completo de una página si su robots.txt lo permite (municipios.permitido); si no, se queda con el
título y la descripción que da el buscador.

Uso: buscar(consulta, dominio=None, dias=14, maximo=4) -> lista de {url, titulo, fecha, texto, via}
"""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USO = os.path.join(RAIZ, "datos", "buscadores-uso.json")
TOPE_MES = {"tavily": 900, "firecrawl": 900,   # créditos (90 % del cupo gratis)
            "exa_vuelos": 600, "parallel": 900}   # regla 551: páginas de vuelos de respaldo (US$1 por 1.000 en cada uno)


def _hoy():
    return dt.date.today()


def uso():
    try:
        u = json.load(open(USO, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        u = {}
    mes = _hoy().strftime("%Y-%m")
    if u.get("mes") != mes:
        u = {"mes": mes, "creditos": {}, "dias": {}}
    u.setdefault("creditos", {})
    u.setdefault("dias", {})
    return u


def guardar(u):
    os.makedirs(os.path.dirname(USO), exist_ok=True)
    json.dump(u, open(USO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def tope_dia(nombre, hoy=None):
    """Créditos para hoy: lo que quedaba del mes al empezar el día, repartido entre los días que faltan (lo no usado se arrastra)."""
    hoy = hoy or _hoy()
    fin = (hoy.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    dias = max(1, (fin - hoy).days)
    u = uso()
    hoy_gasto = u["dias"].get(hoy.isoformat(), {}).get(nombre, 0)
    al_empezar = TOPE_MES[nombre] - (u["creditos"].get(nombre, 0) - hoy_gasto)
    return max(0, al_empezar // dias)


def puede(nombre, costo, hoy=None):
    hoy = hoy or _hoy()
    u = uso()
    hoy_gasto = u["dias"].get(hoy.isoformat(), {}).get(nombre, 0)
    return u["creditos"].get(nombre, 0) + costo <= TOPE_MES[nombre] and hoy_gasto + costo <= tope_dia(nombre, hoy)


def anotar(nombre, costo, hoy=None):
    hoy = (hoy or _hoy()).isoformat()
    u = uso()
    u["creditos"][nombre] = u["creditos"].get(nombre, 0) + costo
    u["dias"].setdefault(hoy, {})
    u["dias"][hoy][nombre] = u["dias"][hoy].get(nombre, 0) + costo
    u["dias"] = {d: v for d, v in u["dias"].items() if d.startswith(u["mes"])}
    guardar(u)


def _post(url, cuerpo, clave, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {clave}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def tavily(consulta, dominio=None, dias=14, maximo=4, pedir=_post, dominios=None, noticias=False):
    clave = os.environ.get("TAVILY_API_KEY", "").strip()
    if not clave or not puede("tavily", 1):
        return []
    hoy = _hoy()
    cuerpo = {"query": consulta, "search_depth": "basic", "max_results": maximo, "include_raw_content": "text",
              "start_date": (hoy - dt.timedelta(days=dias)).isoformat()}
    if noticias:
        cuerpo["topic"] = "news"   # trae la fecha de publicación
    if dominio or dominios:
        cuerpo["include_domains"] = [dominio] if dominio else list(dominios)[:300]
    try:
        j = pedir("https://api.tavily.com/search", cuerpo, clave)
    except Exception as ex:  # noqa: BLE001
        print("  Tavily:", type(ex).__name__)
        return []
    anotar("tavily", 1)
    out = []
    for x in j.get("results") or []:
        if dominio and dominio not in urllib.parse.urlsplit(x.get("url", "")).netloc:
            continue
        out.append({"url": x.get("url", ""), "titulo": x.get("title") or "", "fecha": x.get("published_date") or "",
                    "texto": (x.get("raw_content") or x.get("content") or "")[:4000], "via": "tavily"})
    return out


def firecrawl(consulta, dominio=None, dias=14, maximo=3, pedir=_post, permitido=None):
    clave = os.environ.get("FIRECRAWL_API_KEY", "").strip()
    costo = 2 + maximo   # búsqueda + hasta 3 páginas leídas
    if not clave or not puede("firecrawl", costo):
        return []
    q = f"{consulta} site:{dominio}" if dominio else consulta
    tbs = "qdr:w" if dias <= 7 else "qdr:m"
    # se pide primero solo la búsqueda; el texto completo se lee aparte únicamente donde robots.txt lo permite
    try:
        j = pedir("https://api.firecrawl.dev/v2/search", {"query": q, "limit": maximo, "tbs": tbs}, clave)
    except Exception as ex:  # noqa: BLE001
        print("  Firecrawl:", type(ex).__name__)
        return []
    gasto = 2
    datos = j.get("data") or {}
    lista = datos.get("web") if isinstance(datos, dict) else datos
    out = []
    for x in (lista or [])[:maximo]:
        url = x.get("url", "")
        if dominio and dominio not in urllib.parse.urlsplit(url).netloc:
            continue
        texto = x.get("description") or ""
        if permitido and permitido(url):
            try:
                p = pedir("https://api.firecrawl.dev/v2/scrape", {"url": url, "formats": ["markdown"], "onlyMainContent": True}, clave)
                texto = ((p.get("data") or {}).get("markdown") or texto)
                gasto += 1
            except Exception:  # noqa: BLE001
                pass
        out.append({"url": url, "titulo": x.get("title") or "", "fecha": "", "texto": texto[:4000], "via": "firecrawl"})
    anotar("firecrawl", gasto)
    return out


def buscar(consulta, dominio=None, dias=14, maximo=4, permitido=None):
    """Primero Tavily (más barato); si no dio nada útil, Firecrawl."""
    r = tavily(consulta, dominio, dias, maximo)
    if r:
        return r
    return firecrawl(consulta, dominio, dias, min(3, maximo), permitido=permitido)


def resumen():
    u = uso()
    return {n: {"usados": u["creditos"].get(n, 0), "tope": TOPE_MES[n], "hoy_max": tope_dia(n)} for n in TOPE_MES}
