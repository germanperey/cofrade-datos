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


# --- Regla 717 (30-12-2026, Germán 18:53: «casi ningún vuelo muestra la "Hora confirmada" siendo que es el dato más sensible e
# importante de incluir… Resolver este problema urgente»). Dos arreglos:
# 1. LATAM figura hoy con dos códigos para el mismo vuelo: «LA284 Cancelled» y, a la misma hora, «LU284 Landed 18:23». El vuelo
#    voló con el código LU. Si el LA dice cancelado y el LU (mismo número y hora) no, el LA toma el estado y la hora del LU.
# 2. Hora confirmada vuelo a vuelo: el tablero solo muestra la ventana actual, así que a los vuelos sin hora confirmada más cercanos
#    a la hora actual se les lee su página propia en Avionio (avionio.com/en/flight/la-427, permitida por su robots.txt), con un
#    tope por lectura para no recargar el sitio.
PARES = (("LA", "LU"),)


def unir_codigos(f):
    """{llave: dato} de una tabla. → cuántos vuelos LA «cancelados» se corrigieron con su gemelo LU (o al revés) que sí operó."""
    n = 0
    for a, b in PARES:
        for k in list(f):
            for x, y in ((a, b), (b, a)):
                if not k.startswith(x):
                    continue
                g = y + k[len(x):]
                p, q = f.get(k), f.get(g)
                if not (p and q):
                    continue
                if categoria(p.get("e")) == "cancelado" and categoria(q.get("e")) not in (None, "cancelado"):
                    f[k] = {**q, "nota": f"opera como {g.split('|')[0]}", "antes": f"cancelado como {k.split('|')[0]}"}
                    n += 1
    return n


RX_CELDA_HORA = re.compile(r"(\d{2}:\d{2})\s+([A-Z]{3})\b")
RX_FECHA_LARGA = re.compile(r"^(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})$")


def fila_de_hoy(html, aeropuerto, tabla, hoy):
    """Página de un vuelo en Avionio → {"e", "c"} de HOY para ese aeropuerto, o None. En salidas solo vale como hora confirmada
    la de despegue (Departed/Estimated antes de despegar); en llegadas, la de aterrizaje (Landed/Estimated después de despegar)."""
    ap = aeropuerto.upper()
    for tr in RX_TR.findall(html or ""):
        cel = [_txt(c) for c in RX_TD.findall(tr)]
        if len(cel) < 4:
            continue
        fe = RX_FECHA_LARGA.match(cel[0])
        if not fe or MESES.get(fe.group(2).lower()) != hoy.month or int(fe.group(1)) != hoy.day or int(fe.group(3)) != hoy.year:
            continue
        o, d = RX_CELDA_HORA.search(cel[1]), RX_CELDA_HORA.search(cel[2])
        if not (o and d) or (tabla == "salidas" and o.group(2) != ap) or (tabla == "llegadas" and d.group(2) != ap):
            continue
        est = RX_ESTADO.match(cel[3])
        if not est:
            return None
        pal, hora = est.group(1).title(), est.group(2) or ""
        cat = categoria(pal)
        if tabla == "salidas" and cat == "arribado":
            hora = ""            # aterrizó: la hora es la de llegada, no la de salida
        if tabla == "llegadas" and cat == "ruta":
            hora = ""            # despegó: la hora es la de salida, no la de llegada
        if hora and cat == "programado":   # «Estimated HH:MM» puede ser de la salida o de la llegada: vale la más cercana
            mm = lambda t: int(t[:2]) * 60 + int(t[3:])
            d_sal, d_lle = abs(mm(hora) - mm(o.group(1))), abs(mm(hora) - mm(d.group(1)))
            if (tabla == "salidas") != (d_sal <= d_lle):
                hora = ""
        return {"e": pal, "c": hora, "f": "avionio"}
    return None


def completar_horas(vv, pedir, ahora, tope=15, pausa=None, atras=180):
    """A los vuelos sin hora confirmada más cercanos a ahora (de 3 horas antes a 2 horas después), les lee su página en Avionio.
    → cuántos quedaron con hora confirmada."""
    if not vv:
        return 0
    hoy, m_ahora = ahora.date(), ahora.hour * 60 + ahora.minute
    cand = []
    for c, a in (vv.get("aeropuertos") or {}).items():
        for tb, f in (a or {}).items():
            if tb not in ("salidas", "llegadas"):
                continue
            for k, x in f.items():
                v, _, h = k.partition("|")
                if h == "*" or x.get("c"):
                    continue
                if categoria(x.get("e")) in ("cancelado", "desviado") and not v.startswith("LA"):
                    continue   # las cancelaciones LA sí se revisan: pueden haber volado como LU
                m = re.match(r"(\d{2}):(\d{2})$", h)
                if not m:
                    continue
                d = int(m.group(1)) * 60 + int(m.group(2)) - m_ahora
                if -atras <= d <= 120:
                    cand.append((abs(d), c, tb, k, v))
    n = 0
    for _, c, tb, k, v in sorted(cand)[:tope]:
        mv = re.match(r"^([A-Z0-9]{2})(\d+[A-Z]?)$", v)
        if not mv:
            continue
        html = pedir(f"https://www.avionio.com/en/flight/{mv.group(1).lower()}-{mv.group(2).lower()}")
        r = fila_de_hoy(html, c, tb, hoy) if html else None
        if r and categoria(r["e"]) == "cancelado" and mv.group(1) == "LA":   # regla 717: probar el gemelo LU antes de creer la cancelación
            h2 = pedir(f"https://www.avionio.com/en/flight/lu-{mv.group(2).lower()}")
            r2 = fila_de_hoy(h2, c, tb, hoy) if h2 else None
            if r2 and categoria(r2["e"]) not in (None, "cancelado"):
                r = {**r2, "nota": f"opera como LU{mv.group(2)}"}
        if pausa:
            pausa()
        if not r:
            continue
        x = vv["aeropuertos"][c][tb][k]
        cx, cr = categoria(x.get("e")), categoria(r["e"])
        if cr and RANGO.get(cr, -1) >= RANGO.get(cx, -1):
            x["e"] = r["e"]
        if r.get("c"):
            x["c"] = r["c"]
            n += 1
        if r.get("nota"):
            x["nota"] = r["nota"]
        lst = x.setdefault("fs", [{"adsb": "ADS-B (adsb.lol)", "avionio": "Avionio"}.get(x.get("f"), "Flight-Status")])
        if "Avionio" not in lst:
            lst.append("Avionio")
            if cx and cx == cr:
                x["n"] = int(x.get("n") or 1) + 1
    return n
