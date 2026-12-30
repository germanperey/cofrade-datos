"""Regla 715 (30-12-2026, Germán 15:58 y 15:59: «si te faltan más fuentes de respaldo o verificación, busca más fuentes nuevas
adicionales… Lo importante es que siempre tengas muchas fuentes de verificación y confirmación»).

Tercera fuente de los vuelos: el tablero público de Avionio (avionio.com/en/airport/<iata>/departures y /arrivals). Su robots.txt
permite esas páginas (solo prohíbe las direcciones con «?», así que se lee la ventana actual, sin paginar) y su aviso no prohíbe
leerlas. Trae estados frescos con hora real («Departed 15:19», «Estimated 16:10», «Landed», «Cancelled»).

Revisadas y DESCARTADAS el 30-12-2026 por sus condiciones: Airportia y Airportinfo.live (prohíben leerlas con programas; Airportia
cobra hasta US$1.000 por consulta), OpenSky (uso operativo exige licencia escrita), adsb.fi y airplanes.live (solo uso personal
no comercial o de pago), Aviationstack y AirLabs gratis (uso personal, 100 consultas al mes), Flightradar24 (regla de Germán).

Cada fuente que coincide con otra en el estado de un vuelo suma una confirmación (campo «n»); si discrepan, se queda el estado más
avanzado (un avión que ya despegó no vuelve a «programado»), porque es el que trae la información más nueva.
"""
import datetime as dt
import html as _h
import re

AEROP = ("scl", "anf", "ccp", "pmc", "puq")
RX_TR = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S | re.I)
RX_TD = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.S | re.I)
RX_VUELO = re.compile(r"^[A-Z0-9]{2}\d{1,4}[A-Z]?$")
RX_HORA = re.compile(r"^\d{2}:\d{2}$")
RX_FECHA = re.compile(r"^(\d{1,2})\s+([A-Za-z]{3})$")
MESES = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
RX_ESTADO = re.compile(r"^(scheduled|estimated|departed|landed|arrived|delayed|cancell?ed|diverted|boarding|gate closed|"
                       r"check-?in|en route|in air|expected|unknown)\b\s*(\d{2}:\d{2})?", re.I)


def _txt(c):
    return re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", c or ""))).strip()


def filas(html, hoy):
    """HTML del tablero → {«VUELO|HH:MM»: {"e": estado, "c": hora real o estimada, "f": "avionio"}} solo de la fecha hoy (date)."""
    out = {}
    for tr in RX_TR.findall(html or ""):
        cel = [_txt(c) for c in RX_TD.findall(tr)]
        if len(cel) < 4:
            continue
        hora = next((c for c in cel if RX_HORA.match(c)), "")
        vuelo = next((c for c in cel if RX_VUELO.match(c)), "")
        est = next((RX_ESTADO.match(c) for c in reversed(cel) if RX_ESTADO.match(c)), None)
        fe = next((RX_FECHA.match(c) for c in cel if RX_FECHA.match(c)), None)
        if not (hora and vuelo and est):
            continue
        if fe and (MESES.get(fe.group(2).lower()) != hoy.month or int(fe.group(1)) != hoy.day):
            continue   # vuelo de ayer o de mañana
        palabra = est.group(1).strip()
        if palabra.lower() == "unknown":
            continue
        out[f"{vuelo}|{hora}"] = {"e": palabra.title()[:40], "c": est.group(2) or "", "f": "avionio"}
    return out


def leer(pedir, hoy, pausa=None):
    """pedir(url) → texto HTML o None. → {aeropuerto: {"salidas": {...}, "llegadas": {...}}}"""
    res = {}
    for c in AEROP:
        for tipo, tb in (("departures", "salidas"), ("arrivals", "llegadas")):
            h = pedir(f"https://www.avionio.com/en/airport/{c}/{tipo}")
            f = filas(h, hoy) if h else {}
            if f:
                res.setdefault(c, {})[tb] = f
            if pausa:
                pausa()
    return res


# --- confirmación entre fuentes ---
def categoria(e):
    t = str(e or "").lower()
    for k, rx in (("cancelado", r"cancel"), ("desviado", r"divert"), ("arribado", r"arriv|landed"),
                  ("ruta", r"in air|en ?route|airborne|departed|out gate"), ("embarcando", r"board|gate clos|final call|in gate|at gate"),
                  ("retrasado", r"delay"), ("checkin", r"check.?in"), ("programado", r"scheduled|expected|estimated|on time")):
        if re.search(rx, t):
            return k
    return None


RANGO = {"programado": 0, "retrasado": 1, "checkin": 1, "embarcando": 2, "ruta": 3, "cancelado": 3, "arribado": 4, "desviado": 4}


def confirmar(vv, otra, nombre):
    """Junta en vv una fuente más ({aeropuerto: {tabla: {llave: dato}}}). → (confirmados, nuevos, corregidos)."""
    if not vv or not otra:
        return 0, 0, 0
    aer = vv.setdefault("aeropuertos", {})
    conf = nuevos = corr = 0
    for c, a in otra.items():
        for tb, f in a.items():
            dest = aer.setdefault(c, {}).setdefault(tb, {})
            for k, x in f.items():
                y = dest.get(k)
                if not y:
                    dest[k] = {**x, "n": 1, "fs": [nombre]}
                    nuevos += 1
                    continue
                fs = y.setdefault("fs", [{"adsb": "ADS-B (adsb.lol)", "avionio": "Avionio"}.get(y.get("f"), "Flight-Status")])
                if nombre in fs:
                    continue
                cy, cx = categoria(y.get("e")), categoria(x.get("e"))
                if cy and cy == cx:
                    y["n"] = int(y.get("n") or 1) + 1
                    fs.append(nombre)
                    if not y.get("c") and x.get("c"):
                        y["c"] = x["c"]
                    conf += 1
                elif cx and RANGO.get(cx, -1) > RANGO.get(cy, -1):
                    y.update({"e": x["e"], "c": x.get("c") or y.get("c", ""), "n": 1, "fs": [nombre], "antes": f"{fs[0]}: {y.get('e')}"[:60]})
                    corr += 1
    vv.setdefault("fuentes", ["Flight-Status"])
    if nuevos or conf or corr:
        if nombre not in vv["fuentes"]:
            vv["fuentes"].append(nombre)
    return conf, nuevos, corr
