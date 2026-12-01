"""Sonda de fuentes (diagnóstico, 14-11-2026): revisa robots.txt y prueba fuentes oficiales nuevas desde GitHub, donde la conexión
es normal. Solo lee lo que robots.txt permite. Deja cada respuesta en sonda/ y un resumen en sonda/resumen.json."""
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.robotparser

import requests

UA = "CofradeNews/1.0 (boletin gratuito sin fines de lucro de la Cofradia de oficiales navales de Chile; github.com/cofrade-datos)"
HOY = dt.date.today()
D0, D1 = HOY.strftime("%Y%m%d"), (HOY - dt.timedelta(days=1)).strftime("%Y%m%d")
OBJETIVOS = [   # 01-12-2026 (Germán: «en el gráfico de "Mercados, variación diaria" cuando pase el cursor encima debería mostrarme una
    # ventana emergente con la tendencia de los Mercados a lo largo de los Meses del Año»): fuentes legales del cierre de cada mes.
    # Yahoo, Stooq y quote.cnbc.com prohíben la lectura en su robots.txt; el Banco Central no publica índices bursátiles diarios.
    ("fred_nikkei", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NIKKEI225&cosd=2025-12-01"),
    ("fred_sp500", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2025-12-01"),
    ("larrainvial", "https://mercados.larrainvial.com/"),
    ("bolsa_santiago", "https://www.bolsadesantiago.com/"),
    ("b3_ibov_2026", "https://sistemaswebb3-listados.b3.com.br/indexStatisticsProxy/IndexCall/GetPortfolioDay/eyJpbmRleCI6IklCT1YiLCJsYW5ndWFnZSI6InB0LWJyIiwieWVhciI6IjIwMjYifQ=="),
    ("boerse_frankfurt_dax", "https://api.boerse-frankfurt.de/v1/data/price_history?limit=400&offset=0&isin=DE0008469008&mic=XETR&minDate=2025-12-01&maxDate=2026-12-01"),
    ("wsj_dax", "https://www.wsj.com/market-data/quotes/index/DX/DAX/historical-prices/download?num_rows=400&range_days=400&startDate=12/01/2025&endDate=12/01/2026"),
    ("marketwatch_ukx", "https://www.marketwatch.com/investing/index/ukx/downloaddatapartial?startdate=12/01/2025%2000:00:00&enddate=12/01/2026%2000:00:00&daterange=d30&frequency=p1m&csvdownload=true&downloadpartial=false&newdates=false&countrycode=uk"),
    ("ft_ftse", "https://markets.ft.com/data/indices/tearsheet/historical?s=FTSE:FSI"),
    ("cnbc_tsapi_dax", "https://ts-api.cnbc.com/harmony/app/charts/1Y.json?symbol=.GDAXI"),
    ("investing_ipsa", "https://www.investing.com/indices/ipsa-historical-data"),
    ("bme_ibex", "https://www.bolsasymercados.es/bme-exchange/es/Indices/Ibex/Ibex-35"),
    ("bcs_controller_js", "https://www.bolsadesantiago.com/dist/bcs-controller.min.js?r=1"),
    ("bcs_services_js", "https://www.bolsadesantiago.com/app/lb-services.js?r=29"),
    ("bme_ticker_js", "https://www.bolsasymercados.es/etc.clientlibs/bme/components/dynamic/index-ticker/clientlibs.min.ACSHASH2e0cf17fad790c04f6ef7a73d980fda6.js"),
    ("bme_apiweb_robots", "https://apiweb.bolsasymercados.es/robots.txt"),
]
EXTRA_JS = {"larrainvial", "bolsa_santiago"}   # páginas donde se buscan las direcciones de sus datos
os.makedirs("sonda", exist_ok=True)
robots, resumen = {}, {}


def permitido(url):
    p = urllib.parse.urlsplit(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=20)
            texto = r.text if r.status_code == 200 else ""
            open(f"sonda/robots_{p.netloc}.txt", "w", encoding="utf-8").write(f"HTTP {r.status_code}\n{texto[:20000]}")
            rp.parse(texto.splitlines()) if r.status_code == 200 else rp.parse([])
            robots[base] = (rp, r.status_code)
        except Exception as ex:
            rp.parse([])
            robots[base] = (rp, f"error {ex.__class__.__name__}")
    rp, st = robots[base]
    return rp.can_fetch(UA, url) and rp.can_fetch("*", url), st


for nombre, url in OBJETIVOS:
    ok, st_rob = permitido(url)
    fila = {"url": url, "robots_txt": st_rob, "permitido": ok}
    if ok:
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Accept": "*/*"}, timeout=40)
            ct = r.headers.get("Content-Type", "")
            ext = "pdf" if "pdf" in ct or url.endswith(".pdf") else "json" if "json" in ct else "xml" if "xml" in ct else "html"
            cuerpo = r.content if ext == "pdf" else r.content[:3_000_000]
            open(f"sonda/{nombre}.{ext}", "wb").write(cuerpo)
            fila.update({"http": r.status_code, "tipo": ct, "bytes": len(r.content)})
            if ext != "pdf":
                t = r.text
                fila["inicio"] = re.sub(r"\s+", " ", t[:400])
                fechas = sorted(set(re.findall(r"20\d\d-\d\d-\d\d|\d\d/\d\d/20\d\d|\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d\d \w{3} 20\d\d", t)))
                fila["fechas_vistas"] = fechas[-6:]
        except Exception as ex:
            fila["error"] = f"{ex.__class__.__name__}: {str(ex)[:200]}"
    resumen[nombre] = fila
    print(nombre, json.dumps(fila, ensure_ascii=False)[:300])
for nombre in EXTRA_JS:
    f = f"sonda/{nombre}.html"
    if not os.path.exists(f):
        continue
    base = resumen[nombre]["url"]
    html = open(f, encoding="utf-8", errors="replace").read()
    apis = set()
    for i, src in enumerate(re.findall(r'<script[^>]+src="([^"]+)"', html)[:8]):
        u = urllib.parse.urljoin(base, src)
        ok, _ = permitido(u)
        if not ok:
            continue
        try:
            js = requests.get(u, headers={"User-Agent": UA}, timeout=40).text
            apis |= set(re.findall(r'https?://[a-zA-Z0-9.-]+(?:/[A-Za-z0-9_./?=&%-]*)?(?:api|json|itinerar|horario|ruta|tramo|estacion|calidad|medic)[A-Za-z0-9_./?=&%-]*', js))
            apis |= set("REL " + x for x in re.findall(r'["\'](/(?:api|v\d)[A-Za-z0-9_./-]{2,80})["\']', js))
        except Exception as ex:
            apis.add(f"error {u}: {ex.__class__.__name__}")
    resumen[nombre]["apis"] = sorted(apis)[:80]
    print(nombre, "APIS", json.dumps(sorted(apis)[:80], ensure_ascii=False)[:3000])
json.dump(resumen, open("sonda/resumen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 17-11-2026: prueba EN VIVO del radar de conflictos nuevos (bajar.titulares + bajar.radar_conflictos), sin tocar main.
try:
    import sys as _sys
    _sys.path.insert(0, os.getcwd())
    import bajar as _B
    _e = {}
    _B.titulares(_e)
    _r = _B.radar_conflictos(_B.RADAR_NOTAS, {}, _B.ahora().date())
    json.dump({"notas": len(_B.RADAR_NOTAS), "titulares": _e.get("titulares"), "radar": _r},
              open("sonda/conflictos-radar-en-vivo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("radar en vivo:", len(_B.RADAR_NOTAS), "notas;", [(c["pais"], c["titulares_72h"], c["medios"], c["revisar"]) for c in _r["candidatos"][:8]])
except Exception as _ex:   # noqa: BLE001
    open("sonda/conflictos-radar-en-vivo.json", "w", encoding="utf-8").write(json.dumps({"error": f"{type(_ex).__name__}: {_ex}"}))
    print("radar en vivo: ERROR", _ex)

# 01-12-2026: historia oficial de los índices de la Bolsa de Santiago (botón «Descargar historia» de cada índice, servicio público
# del sitio; la sección Premium no se usa). Para la tendencia mensual de IPSA e IGPA en «Mercados, variación diaria».
for _n, _cuerpo in (("bcs_indices", {}), ("bcs_hist_ipsa_N", {"symbol": "IPSA", "condividendo": "N"}),
                    ("bcs_hist_ipsa_S", {"symbol": "IPSA", "condividendo": "S"}), ("bcs_hist_igpa_N", {"symbol": "IGPA", "condividendo": "N"})):
    _u = "https://www.bolsadesantiago.com/api/RV_Indices/" + ("getIndicesBursatiles" if _n == "bcs_indices" else "getIndiceHistoryDescarga")
    try:
        _r = requests.post(_u, json=_cuerpo, headers={"User-Agent": UA, "Accept": "application/json", "Origin": "https://www.bolsadesantiago.com",
                                                     "Referer": "https://www.bolsadesantiago.com/"}, timeout=60)
        open(f"sonda/{_n}.json", "w", encoding="utf-8").write(_r.text[:3_000_000])
        print(_n, _r.status_code, len(_r.text), _r.text[:300])
    except Exception as _ex:   # noqa: BLE001
        print(_n, "ERROR", _ex)
