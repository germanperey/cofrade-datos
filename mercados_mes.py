"""Tendencia mensual de los mercados (01-12-2026, Germán: «en el gráfico de "Mercados, variación diaria" cuando pase el cursor encima
debería mostrarme una ventana emergente con la tendencia de los Mercados a lo largo de los Meses del Año»).

Para cada mercado del gráfico: el cierre del último día hábil de cada mes desde diciembre del año anterior (la base del año) hasta hoy.
Solo fuentes que lo permiten en su robots.txt y que publican la historia gratis:
  · S&P 500, Nasdaq, Dow Jones, Nikkei 225, petróleo Brent y Bitcoin: Reserva Federal de St. Louis (FRED, archivo CSV público;
    el Bitcoin es el precio de Coinbase, serie CBBTCUSD, con respaldo en la API pública de Kraken).
  · Cobre: Banco Central de Chile (vía mindicador.cl, la misma serie diaria de la tarjeta del cobre).
  · Bovespa: B3, la bolsa de São Paulo (estadística oficial del índice, cierre de cada día del año).
  · IPSA, IGPA, DAX, IBEX 35 y FTSE 100: ninguna fuente gratuita permite leer su historia (Yahoo, Stooq, CNBC, WSJ y MarketWatch lo
    prohíben en su robots.txt; Investing bloquea; la Bolsa de Santiago solo responde a su propio sitio; FT es de pago). Para ellos se
    lleva un REGISTRO PROPIO con los cierres que ya publica el boletín (LarrainVial vía el pulso, cada 2 horas, y las ediciones desde
    el 16-11-2026). La ventana dice desde cuándo hay registro: nunca rellena meses que no tenemos.
Archivos: datos/mercados-registro.json (cierres diarios propios) y datos/mercados-mes.json (lo que lee la ventana).
"""
import base64
import csv
import datetime as dt
import io
import json
import os
from zoneinfo import ZoneInfo

FRED = {"S&P 500": "SP500", "Nasdaq": "NASDAQCOM", "Dow Jones": "DJIA", "Nikkei 225": "NIKKEI225", "Petróleo Brent": "DCOILBRENTEU",
        "Bitcoin": "CBBTCUSD"}   # 23-12-2026 (regla 538): Bitcoin (precio de Coinbase en FRED); respaldo: Kraken, API pública
COBRE = "Cobre (Bolsa de Metales de Londres)"
PROPIOS = ("IPSA", "IGPA", "DAX", "IBEX 35", "FTSE 100")
BOLSA = {"IPSA": ("America/Santiago", "16:00"), "IGPA": ("America/Santiago", "16:00"), "DAX": ("Europe/Berlin", "17:30"),
         "IBEX 35": ("Europe/Madrid", "17:30"), "FTSE 100": ("Europe/London", "16:30"), "Bovespa": ("America/Sao_Paulo", "18:00"),
         "S&P 500": ("America/New_York", "16:00"), "Nasdaq": ("America/New_York", "16:00"), "Nikkei 225": ("Asia/Tokyo", "15:30")}
FERIADOS = {"America/New_York": {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15"},
            "Asia/Tokyo": {"2026-11-23", "2026-12-31", "2027-01-01", "2027-01-11"},
            "America/Santiago": {"2026-12-08", "2026-12-25", "2026-12-31", "2027-01-01"},
            "America/Sao_Paulo": {"2026-11-20", "2026-12-24", "2026-12-25", "2026-12-31", "2027-01-01"},
            "Europe/London": {"2026-12-25", "2026-12-28", "2027-01-01"},
            "Europe/Berlin": {"2026-12-24", "2026-12-25", "2026-12-31", "2027-01-01"},
            "Europe/Madrid": {"2026-12-24", "2026-12-25", "2026-12-31", "2027-01-01"}}
FUENTES = {**{k: ("Reserva Federal de St. Louis (FRED)", f"https://fred.stlouisfed.org/series/{v}") for k, v in FRED.items()},
           COBRE: ("Banco Central de Chile", "https://si3.bcentral.cl/siete"),
           "Bovespa": ("B3, bolsa de São Paulo", "https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/ibovespa.htm")}


def _habil(tz, f):
    return f.weekday() < 5 and f.isoformat() not in FERIADOS.get(tz, set())


ABRE = {"America/Santiago": "09:30", "America/New_York": "09:30", "America/Sao_Paulo": "10:00", "Asia/Tokyo": "09:00"}


def cierre_vigente(nombre, ahora=None):
    """Fecha del último cierre de esa bolsa si AHORA está cerrada; None si está abierta (un valor en curso no es un cierre)."""
    if nombre not in BOLSA:
        return None
    tz, cierra = BOLSA[nombre]
    t = (ahora or dt.datetime.now(dt.timezone.utc)).astimezone(ZoneInfo(tz))
    f, hm = t.date(), t.strftime("%H:%M")
    if _habil(tz, f):
        if ABRE.get(tz, "08:00") <= hm < cierra:
            return None
        if hm >= cierra:
            return f.isoformat()
    f -= dt.timedelta(days=1)
    for _ in range(10):
        if _habil(tz, f):
            return f.isoformat()
        f -= dt.timedelta(days=1)
    return None


def registrar(reg, bolsas, ahora=None):
    """Suma al registro propio el cierre de cada bolsa que hoy esté cerrada. → cuántos cierres nuevos."""
    n = 0
    for b in bolsas or []:
        nom, v = b.get("nombre"), b.get("valor")
        if nom not in PROPIOS or not isinstance(v, (int, float)) or v <= 0:
            continue
        f = cierre_vigente(nom, ahora)
        if f and reg.setdefault(nom, {}).get(f) != round(v, 2):
            reg[nom][f] = round(v, 2)
            n += 1
    lim = ((ahora or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=420)).date().isoformat()
    for nom in reg:
        reg[nom] = {f: v for f, v in sorted(reg[nom].items()) if f >= lim}
    return n


def por_mes(puntos, desde):
    """[(fecha, valor)] diarios → [(fecha del último cierre de cada mes, valor)] desde el mes `desde` (AAAA-MM)."""
    m = {}
    for f, v in sorted(puntos):
        if f[:7] >= desde and isinstance(v, (int, float)):
            m[f[:7]] = (f, round(float(v), 2))
    return [list(m[k]) for k in sorted(m)]


def fred_csv(txt):
    out = []
    for fila in csv.reader(io.StringIO(txt or "")):
        if len(fila) == 2 and fila[0][:2] == "20":
            try:
                out.append((fila[0], float(fila[1])))
            except ValueError:
                continue
    return out


def kraken_ohlc(j):
    """OHLC diario público de Kraken → [(fecha UTC, cierre)]. Respaldo del Bitcoin si FRED no responde (regla 538)."""
    out = []
    for k, filas in ((j or {}).get("result") or {}).items():
        if k == "last" or not isinstance(filas, list):
            continue
        for f in filas:
            try:
                out.append((dt.datetime.fromtimestamp(int(f[0]), dt.timezone.utc).date().isoformat(), float(f[4])))
            except (TypeError, ValueError, IndexError):
                continue
    return out


def b3_anual(j, anio):
    """Estadística diaria oficial del Ibovespa de un año (B3): results[día].rateValue<mes> = cierre de ese día."""
    out = []
    for r in (j or {}).get("results") or []:
        d = r.get("day")
        for mes in range(1, 13):
            v = r.get(f"rateValue{mes}")
            if d and v:
                try:
                    out.append((f"{anio}-{mes:02d}-{int(d):02d}", float(str(v).replace(".", "").replace(",", "."))))
                except ValueError:
                    continue
    return out


def armar(B, estado, carpeta, hoy):
    desde = f"{hoy.year - 1}-12"
    reg_ruta = os.path.join(carpeta, "mercados-registro.json")
    try:
        reg = json.load(open(reg_ruta, encoding="utf-8")).get("cierres") or {}
    except (OSError, ValueError):
        reg = {}
    try:
        bolsas = (json.load(open(os.path.join(carpeta, "pulso.json"), encoding="utf-8")).get("bolsas") or {}).get("lista") or []
    except (OSError, ValueError):
        bolsas = []
    nuevos = registrar(reg, bolsas)
    json.dump({"actualizado": B.ahora().isoformat(timespec="minutes"), "nota": "Cierres diarios que publica Cofrade News (LarrainVial vía el pulso y ediciones).",
               "cierres": reg}, open(reg_ruta, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    out = {}
    cosd = f"{hoy.year - 1}-12-01"
    for nom, serie in FRED.items():
        u = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}&cosd={cosd}"
        if B.robots_permite(u, estado):
            p = por_mes(fred_csv(B.pedir(u, estado, "mes_" + serie.lower(), como="texto", espera=(0, 20), limite=40)), desde)
            if len(p) >= 2:
                out[nom] = {"puntos": p}
    if "Bitcoin" not in out:   # respaldo del Bitcoin: Kraken publica gratis los últimos 720 cierres diarios
        u = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440"
        if B.robots_permite(u, estado):
            p = por_mes(kraken_ohlc(B.pedir(u, estado, "mes_bitcoin_kraken", espera=(0, 20), limite=40)), desde)
            if len(p) >= 2:
                out["Bitcoin"] = {"puntos": p, "fuente": "Kraken (cierre diario en dólares)", "url": "https://www.kraken.com/prices/bitcoin", "propio": False}
    cob = []
    auth = B._bcch_auth()   # 1) servicio oficial del Banco Central (cuenta gratuita en los secretos de GitHub)
    if auth:
        j = B.pedir(f"{B.BCCH_URL}?{auth}&function=GetSeries&timeseries=F019.PPB.PRE.100.D&firstdate={cosd}&lastdate={hoy.isoformat()}",
                    estado, "mes_cobre_bcch", espera=(0, 20), limite=45)
        cob = B.cierres_bcch(j, hoy + dt.timedelta(days=1))
    for anio in ((hoy.year - 1, hoy.year) if len(cob) < 20 else ()):   # 2) respaldo: la misma serie vía mindicador.cl
        u = f"https://mindicador.cl/api/libra_cobre/{anio}"
        if B.robots_permite(u, estado):
            j = B.pedir(u, estado, f"mes_cobre_{anio}", espera=(0, 20), limite=40) or {}
            cob += [(str(x.get("fecha"))[:10], x.get("valor")) for x in j.get("serie") or [] if isinstance(x.get("valor"), (int, float))]
    if len(por_mes(cob, desde)) >= 2:
        out[COBRE] = {"puntos": por_mes(cob, desde)}
    bov = []
    for anio in (hoy.year - 1, hoy.year):
        par = base64.b64encode(json.dumps({"index": "IBOV", "language": "pt-br", "year": str(anio)}, separators=(",", ":")).encode()).decode()
        u = f"https://sistemaswebb3-listados.b3.com.br/indexStatisticsProxy/IndexCall/GetPortfolioDay/{par}"
        if B.robots_permite(u, estado):
            bov += b3_anual(B.pedir(u, estado, f"mes_bovespa_{anio}", espera=(0, 20), limite=40), anio)
    if len(por_mes(bov, desde)) >= 2:
        out["Bovespa"] = {"puntos": por_mes(bov, desde)}
    for nom, (f, u) in FUENTES.items():
        if nom in out and "fuente" not in out[nom]:
            out[nom].update({"fuente": f, "url": u, "propio": False})
    for nom in PROPIOS:
        dias = sorted((f, v) for f, v in (reg.get(nom) or {}).items() if f[:7] >= desde)
        p = por_mes(dias, desde)
        diario = len(p) < 3   # con menos de 3 meses de registro, la ventana muestra cada cierre diario (y lo dice)
        if diario:
            p = [[f, round(float(v), 2)] for f, v in dias]
        if p:
            out[nom] = {"puntos": p, "fuente": "Registro de Cofrade News (cierres publicados por LarrainVial)", "url": "https://mercados.larrainvial.com/",
                        "propio": True, "diario": diario, "desde": min((reg.get(nom) or {"": 0}).keys())}
    res = {"generado": B.ahora().isoformat(timespec="minutes"), "anio": hoy.year, "mercados": out}
    json.dump(res, open(os.path.join(carpeta, "mercados-mes.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    estado["mercados_mes"] = {"ok": len(out) >= 6, "n": len(out), "nuevos_cierres_propios": nuevos,
                              "sin_historia": [m for m in ("S&P 500", "Nasdaq", "Dow Jones", "Petróleo Brent", COBRE, "Bitcoin", "IPSA", "IGPA") if m not in out]}
    return res
