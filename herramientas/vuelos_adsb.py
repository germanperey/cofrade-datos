"""Regla 714 (30-12-2026, Germán 14:54: «Aquellos vuelos que tengan la etiqueta "Itinerario habitual" actualizar su estado y si
no lo encuentras busca otra fuente desde donde puedas obtener la información»).

Dos arreglos para los vuelos que quedaban con «Itinerario habitual»:

1. Memoria del día. Flight-Status solo muestra el estado de los vuelos que actualizó hace menos de 12 horas, y un vuelo que ya
   salió o llegó desaparece del tablero horas después. Ahora cada lectura conserva los estados FINALES de las lecturas anteriores
   del mismo día (salió, llegó, cancelado, desviado), así ningún vuelo de la mañana vuelve a «Itinerario habitual» en la tarde.

2. Segunda fuente: los transpondedores de los aviones (ADS-B) de adsb.lol, datos abiertos con licencia ODbL, sin clave y gratis
   (500 consultas al día por IP; aquí se usan 5 por lectura, 240 al día con lecturas cada media hora). Cada avión transmite su
   indicativo (LAN123 = LA123), su altura y si está en tierra. Con eso se marca, solo para los vuelos que Flight-Status no trae:
   «En ruta» si está en el aire cerca del aeropuerto y «Arribado» si está en tierra en el aeropuerto de llegada. Nada se adivina:
   si el avión no se ve, el vuelo queda como estaba. Se guarda con la llave «VUELO|*» (sin hora) y la hora en que se vio, y la
   página lo aplica al vuelo del mismo número cuya hora calce con esa observación.
"""
import datetime as dt
import json
import math
import re

# Aeropuerto → (latitud, longitud) del centro de la pista, de las cartas públicas (OurAirports, dominio público)
AEROP = {"scl": (-33.3930, -70.7858), "anf": (-23.4445, -70.4451), "ccp": (-36.7727, -73.0631),
         "pmc": (-41.4389, -73.0940), "puq": (-53.0026, -70.8546)}
RADIO_NM = 60          # alrededor de cada aeropuerto (adsb.lol permite hasta 250)
TIERRA_KM = 4          # en tierra a menos de esto del aeropuerto = está en ese aeropuerto
# Indicativo OACI de la aerolínea → códigos IATA con que se vende el vuelo
OACI = {"LAN": ["LA"], "LXP": ["LA"], "LPE": ["LA", "LP"], "TAM": ["LA", "JJ"], "LNE": ["LA", "XL"], "LCO": ["UC"],
        "SKU": ["H2"], "JAT": ["JA"], "JAP": ["JZ"], "JES": ["WJ"], "DAP": ["V5"], "ARG": ["AR"], "AVA": ["AV"],
        "CMP": ["CM"], "AAL": ["AA"], "DAL": ["DL"], "UAL": ["UA"], "IBE": ["IB"], "AFR": ["AF"], "KLM": ["KL"],
        "BAW": ["BA"], "QFA": ["QF"], "ANZ": ["NZ"], "AMX": ["AM"], "GLO": ["G3"], "ACA": ["AC"], "ETH": ["ET"],
        "AZU": ["AD"], "BOV": ["OB"], "GTI": ["5Y"], "THY": ["TK"], "UAE": ["EK"], "AEA": ["UX"], "PUE": ["PU"],
        "DLH": ["LH"], "ARE": ["4C"], "SKX": ["H8"], "LAP": ["PZ"], "AEW": ["SM"], "FDX": ["FX"], "UPS": ["5X"]}
RX_CS = re.compile(r"^([A-Z]{3})0*(\d{1,4})([A-Z]?)$")
FINAL = {"salidas": re.compile(r"in air|departed|en ?route|airborne|landed|arriv|cancel|divert", re.I),
         "llegadas": re.compile(r"arriv|landed|cancel|divert", re.I)}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def vuelos_de_indicativo(cs):
    """«LAN123 » → ["LA123"]; «LPE2374» → ["LA2374", "LP2374"]; lo que no sea aerolínea conocida → []."""
    m = RX_CS.match((cs or "").strip().upper())
    if not m or m.group(1) not in OACI:
        return []
    return [f"{i}{m.group(2)}{m.group(3)}" for i in OACI[m.group(1)]]


def leer_adsb(pedir):
    """pedir(url) → dict JSON o None. → {aeropuerto: [aviones]} (solo los que tienen indicativo de aerolínea)."""
    out = {}
    for c, (la, lo) in AEROP.items():
        j = pedir(f"https://api.adsb.lol/v2/point/{la}/{lo}/{RADIO_NM}")
        if isinstance(j, dict):
            out[c] = [x for x in (j.get("ac") or []) if isinstance(x, dict) and vuelos_de_indicativo(x.get("flight"))]
    return out


def estados_adsb(aviones, hora):
    """{aeropuerto: [aviones]} → {aeropuerto: {"salidas"|"llegadas": {"VUELO|*": {"e", "t", "f"}}}}. En tierra en el aeropuerto: llegó
    (llegadas). En el aire cerca: en ruta (en salidas y en llegadas; la página decide por la hora cuál de las dos calza)."""
    res = {}
    for c, lista in (aviones or {}).items():
        base = AEROP[c]
        for x in lista:
            try:
                pos = (float(x["lat"]), float(x["lon"]))
            except (KeyError, TypeError, ValueError):
                continue
            tierra = x.get("alt_baro") == "ground"
            if tierra and km(pos, base) > TIERRA_KM:
                continue   # en tierra en otro aeródromo cercano: no dice nada de este
            for v in vuelos_de_indicativo(x.get("flight")):
                dato = {"t": hora, "f": "adsb"}
                if tierra:
                    res.setdefault(c, {}).setdefault("llegadas", {})[f"{v}|*"] = {**dato, "e": "Arrived"}
                else:
                    for tb in ("salidas", "llegadas"):
                        res.setdefault(c, {}).setdefault(tb, {})[f"{v}|*"] = {**dato, "e": "In Air"}
    return res


def _heredar(y, x, tb=""):
    """Regla 718: y = dato nuevo del mismo vuelo, x = el de una lectura anterior de hoy. Si el nuevo no trae hora confirmada y el
    anterior sí, la hereda (siempre que el estado no haya retrocedido de categoría de un modo que la contradiga); si el anterior ya
    había despegado, llegado o se canceló y el nuevo dice algo menos avanzado, se queda el anterior. → 1 si heredó algo."""
    import vuelos_avionio as AV
    cy, cx = AV.categoria(y.get("e")), AV.categoria(x.get("e"))
    cambio = 0
    if cx and AV.RANGO.get(cx, -1) > AV.RANGO.get(cy, -1) and cx in ("ruta", "arribado", "cancelado", "desviado"):
        if not (cx == "cancelado" and cy in ("ruta", "arribado")):
            y["e"] = x["e"]
            cy = cx
            cambio = 1
    llegada_estimada = cx == "programado" and cy == "ruta" and tb == "llegadas"   # la hora estimada de llegada sigue valiendo en vuelo
    if not y.get("c") and x.get("c") and (cx == cy or cx in ("ruta", "arribado") or llegada_estimada):
        y["c"] = x["c"]
        cambio = 1
    if x.get("fs"):
        lst = y.setdefault("fs", [])
        for z in x["fs"]:
            if z not in lst:
                lst.append(z)
        y["n"] = max(int(y.get("n") or 1), int(x.get("n") or 1))
    for z in ("nota",):
        if x.get(z) and not y.get(z):
            y[z] = x[z]
    return cambio


def completar(vv, previo, aviones, hora):
    """Junta en vv (lectura nueva de Flight-Status, o None) la memoria del día (estados finales de previo) y lo visto por ADS-B.
    Flight-Status manda; luego la memoria; ADS-B solo llena lo que falta, y un «Arribado» por ADS-B pisa un «En ruta» anterior."""
    if not vv:
        return 0, 0
    fecha = vv.get("fecha")
    aer = vv.setdefault("aeropuertos", {})
    n_mem = n_adsb = 0
    if isinstance(previo, dict) and previo.get("fecha") == fecha:
        for c, a in (previo.get("aeropuertos") or {}).items():
            for tb, filas in (a or {}).items():
                if tb not in FINAL or not isinstance(filas, dict):
                    continue
                dest = aer.setdefault(c, {}).setdefault(tb, {})
                for k, x in filas.items():
                    if not isinstance(x, dict):
                        continue
                    if k in dest:   # regla 718: el vuelo vuelve a venir, pero sin la hora confirmada que ya teníamos
                        n_mem += _heredar(dest[k], x, tb)
                        continue
                    if FINAL[tb].search(str(x.get("e") or "")):
                        dest[k] = x
                        n_mem += 1
    for c, a in estados_adsb(aviones, hora).items():
        for tb, filas in a.items():
            dest = aer.setdefault(c, {}).setdefault(tb, {})
            fs = {k.split("|")[0] for k, x in dest.items() if not k.endswith("|*")}
            for k, x in filas.items():
                if k.split("|")[0] in fs:
                    # Regla 715: otra fuente ya trae ese vuelo; si el avión confirma el mismo estado, suma una confirmación
                    import vuelos_avionio as AV
                    for kk, y in dest.items():
                        if kk.split("|")[0] == k.split("|")[0] and not kk.endswith("|*") and AV.categoria(y.get("e")) == AV.categoria(x["e"]):
                            lst = y.setdefault("fs", [{"avionio": "Avionio"}.get(y.get("f"), "Flight-Status")])
                            if "ADS-B (adsb.lol)" not in lst:
                                lst.append("ADS-B (adsb.lol)")
                                y["n"] = int(y.get("n") or 1) + 1
                    continue
                viejo = dest.get(k)
                if viejo and FINAL[tb].search(str(viejo.get("e") or "")) and not FINAL[tb].search(x["e"]):
                    continue   # ya llegó (o salió): no vuelve a «en ruta»
                if viejo and viejo.get("e") == x["e"] and FINAL[tb].search(x["e"]):
                    continue   # se queda la primera vez que se vio (un avión estacionado sigue transmitiendo horas)
                dest[k] = x
                n_adsb += 1
    if n_adsb or any(k.endswith("|*") for a in aer.values() for f in a.values() if isinstance(f, dict) for k in f):
        vv["fuente2"] = "ADS-B abierto (adsb.lol, ODbL)"
        if "ADS-B (adsb.lol)" not in vv.setdefault("fuentes", ["Flight-Status"]):
            vv["fuentes"].append("ADS-B (adsb.lol)")
    return n_mem, n_adsb


def hora_local(ahora):
    return (ahora or dt.datetime.now()).strftime("%H:%M")


if __name__ == "__main__":   # prueba manual: python3 herramientas/vuelos_adsb.py archivo_adsb.json
    import sys
    print(json.dumps(estados_adsb({"scl": json.load(open(sys.argv[1])).get("ac", [])}, "12:00"), indent=1)[:2000])
