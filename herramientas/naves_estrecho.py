"""Naves del Estrecho de Magallanes (Punta Arenas), al día y con varias fuentes. Regla 361.

15-12-2026 · Germán: «Verifica que las Naves o Buques que cruzan el "Estrecho de Magallanes" se actualice diariamente, en forma autónoma y
automática (porque hace varios días que no se aprecian cambios ni variaciones), y debes tener más de una fuente».
Encontrado: el 13 y 14-12 hubo cruceros en Punta Arenas (Viking Jupiter; Celebrity Equinox y Costa Serena), pero la edición decía «Sin
naves informadas hoy»: la tarea diaria del boletín no lograba leer su única fuente de cruceros. Ahora este programa corre solo en GitHub
(3 veces al día), junta las escalas de CUATRO calendarios públicos de cruceros y las naves en puerto de una fuente aparte, cruza los datos
(una escala vale si la confirma al menos una fuente; se anota cuántas la confirman) y guarda datos/estrecho-naves.json. El sitio pone esos
datos sobre la tabla «Naves del día por tipo» de cada edición. Respeta robots.txt de cada sitio y se identifica como Cofrade News.

Uso:
  python3 herramientas/naves_estrecho.py            # junta y guarda
  python3 herramientas/naves_estrecho.py --crudo D  # además deja el HTML descargado en la carpeta D (para revisar los lectores)
"""
import datetime as dt
import html as H
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO = os.path.join(RAIZ, "datos", "estrecho-naves.json")
UA = "CofradeNews/1.0 (+https://www.cofrad.es; boletin diario de Chile)"
TZ = dt.timezone(dt.timedelta(hours=-3))   # Punta Arenas: UTC-3 todo el año
MESES = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
MESES_LARGOS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                                  "october", "november", "december"])}
MILITAR = re.compile(r"\b(armada|navy|naval|warship|patrol|guardacostas|coast guard|AP-?\d|OPV|fragata|frigate|submarin|hesperides)\b|^[AP] ?\d{1,3}\b", re.I)
TRANSBORDADORES = re.compile(r"\b(pathagon|kaweskar|crux australis|cruz australis|yaghan|fueguino|pionero|melinka|patagonia|bahia azul|anan|ferry)\b", re.I)
CRUDO = None
DEPURA = "--depura" in sys.argv
_robots = {}


def permitido(url):
    p = urllib.parse.urlsplit(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:
            rp = None   # sin robots.txt legible: se permite (norma habitual)
        _robots[base] = rp
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(UA, url)


def bajar(url, nombre):
    if not permitido(url):
        print(f"  robots.txt no permite {url}: se omite")
        return None
    for intento in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,es;q=0.8"})
            with urllib.request.urlopen(req, timeout=30) as r:
                t = r.read().decode("utf-8", "replace")
            if CRUDO:
                open(os.path.join(CRUDO, nombre + ".html"), "w", encoding="utf-8").write(t)
            return t
        except urllib.error.HTTPError as e:
            print(f"  {url}: {e} → {e.headers.get('Location')}")
            time.sleep(3)
        except Exception as e:
            print(f"  {url}: {e}")
            time.sleep(3)
    return None


def texto(h):
    h = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|td|th|h\d|a|span)>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = H.unescape(h)
    return "\n".join(re.sub(r"[ \t\xa0]+", " ", l).strip() for l in h.splitlines() if l.strip())


def limpio(n):
    n = re.sub(r"\s+", " ", (n or "")).strip(" -·|")
    n = re.sub(r"^(ms|m/s|mv|m/v)\s+", "", n, flags=re.I)
    return n


def clave(n):
    return re.sub(r"[^a-z0-9]", "", limpio(n).lower())


# ---------- Fuentes de cruceros (cada una devuelve [{nombre, fecha, llegada, salida, linea}]) ----------
def f_crewcenter(hoy):
    t = bajar("https://crew-center.com/punta-arenas-chile-cruise-ship-schedule", "crew-center")
    if not t:
        return None
    s = texto(t)
    out = []
    # «ms Oosterdam Holland America Line 2.429 passengers ... 11 Dec 2026 - 06:00»
    for m in re.finditer(r"([A-Z][\w'’ .&-]{2,40}?)\s*\n?(?:([A-Z][\w'’ .&-]{2,40}?)\s*\n)?\s*([\d.,]+)\s*passengers\s*\n?\s*(\d{1,2}) (\w{3}) (\d{4}) - (\d{2}:\d{2})", s):
        nombre, linea, d, mo, y, hh = m.group(1), m.group(2), m.group(4), m.group(5).lower()[:3], m.group(6), m.group(7)
        if mo in MESES:
            out.append({"nombre": limpio(nombre), "linea": limpio(linea or ""), "fecha": f"{y}-{MESES[mo]:02d}-{int(d):02d}", "llegada": hh})
    if not out and DEPURA:
        i = s.find("passengers")
        print("  crew-center muestra:", repr(s[max(0, i - 400):i + 400]))
    return out


def f_cruisedig(hoy):
    t1 = bajar("https://cruisedig.com/ports/punta-arenas-chile", "cruisedig")
    t2 = bajar("https://cruisedig.com/ports/punta-arenas-chile/departures", "cruisedig-salidas")
    if not t1 and not t2:
        return None
    out = []
    for t, campo in ((t1, "llegada"), (t2, "salida")):
        if not t:
            continue
        s = texto(t)
        for m in re.finditer(r"([A-Z][\w'’ .&-]{2,40}?)\s*\n\s*([A-Z][\w'’ .&-]{2,40}?)\s*\n\s*([\d.,]+)\s*passengers\s*\n?\s*(\d{1,2}) (\w{3}) (\d{4})\s*-?\s*\n?\s*(\d{2}:\d{2})", s):
            mo = m.group(5).lower()[:3]
            if mo in MESES:
                out.append({"nombre": limpio(m.group(1)), "linea": limpio(m.group(2)), "fecha": f"{m.group(6)}-{MESES[mo]:02d}-{int(m.group(4)):02d}", campo: m.group(7)})
    # El resumen de la página confirma el día de hoy y la próxima escala: «No cruise ships are scheduled in Punta Arenas today, Tuesday
    # 15 December 2026. The next is Majestic Princess on Thursday 17 December.»
    if t1:
        s1 = texto(t1)
        m = re.search(r"The next is (?:ms |m/s )?([^\n]+?) on \w+ (\d{1,2}) (\w+)", s1)
        if m and m.group(3).lower() in MESES_LARGOS:
            mo = MESES_LARGOS[m.group(3).lower()]
            y = hoy.year + (1 if mo < hoy.month else 0)
            out.append({"nombre": limpio(m.group(1)), "fecha": f"{y}-{mo:02d}-{int(m.group(2)):02d}"})
        if re.search(r"No cruise ships are scheduled in Punta Arenas today", s1):
            out.append({"nombre": "", "fecha": hoy.isoformat(), "ninguno": True})
    if not out and DEPURA:
        i = (s.find("passengers"))
        print("  cruisedig muestra:", repr(s[max(0, i - 400):i + 400]))
    return out


def f_cruisemapper(hoy):
    out = []
    algo = False
    for k in range(2):   # este mes y el siguiente
        y, mo = hoy.year + (hoy.month + k - 1) // 12, (hoy.month + k - 1) % 12 + 1
        t = bajar(f"https://www.cruisemapper.com/ports/punta-arenas-port-431?month={y}-{mo:02d}", f"cruisemapper-{y}-{mo:02d}")
        if not t:
            continue
        algo = True
        for fila in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", t):
            celdas = [texto(c) for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", fila)]
            if len(celdas) < 3:
                continue
            fm = re.search(r"(\d{1,2}) (\w+),? (\d{4})", celdas[0])
            if not fm or fm.group(2).lower() not in MESES_LARGOS:
                continue
            barco = re.search(r'(?is)href="[^"]*/ships/[^"]*"[^>]*>(.*?)</a>', fila)
            nombre = limpio(texto(barco.group(1))) if barco else ""
            horas = re.findall(r"\b(\d{2}:\d{2})\b", " ".join(celdas[1:]))
            if not nombre:
                continue
            out.append({"nombre": nombre, "fecha": f"{fm.group(3)}-{MESES_LARGOS[fm.group(2).lower()]:02d}-{int(fm.group(1)):02d}",
                        "llegada": horas[0] if horas else "", "salida": horas[1] if len(horas) > 1 else ""})
    return out if algo else None


def f_cruisetimetables(hoy):
    out, algo = [], False
    for k in range(8):   # hoy y los 7 días siguientes, una página por día
        d = hoy + dt.timedelta(days=k)
        u = f"https://www.cruisetimetables.com/visitingpuntaarenaschile-{d.day}{['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'][d.month-1]}{d.year}.html"
        t = bajar(u, f"cruisetimetables-{d.isoformat()}")
        if not t:
            continue
        algo = True
        s = texto(t)
        for bloque in re.split(r"\n(?=Arriving\b)", s):
            sm = re.search(r"\nShip\s*\n?\s*([^\n]{2,40})", bloque)
            if not sm:
                continue
            hm = re.search(r"Punta Arenas, Chile \((\d{1,2}) \w{3} (?:a)?(\d{4})?-?(\d{4})?", bloque)
            ll = hm.group(2) if hm and hm.group(2) else ""
            sa = hm.group(3) if hm and hm.group(3) else ""
            prev = re.findall(r"([A-Z][\w .'-]+?, [A-Z][\w .'-]+?) \(\d{1,2} \w{3}[^)]*\);\s*Punta Arenas", bloque)
            nxt = re.search(r"Punta Arenas, Chile \([^)]*\);\s*([A-Z][\w .'-]+?, [A-Z][\w .'-]+?) \(", bloque)
            out.append({"nombre": limpio(sm.group(1)), "fecha": d.isoformat(), "llegada": f"{ll[:2]}:{ll[2:]}" if ll else "",
                        "salida": f"{sa[:2]}:{sa[2:]}" if sa else "", "desde": prev[-1] if prev else "", "hacia": nxt.group(1) if nxt else ""})
    return out if algo else None


# ---------- Naves en puerto (cargueros, petroleros, pesqueros) ----------
def f_maritimeoptima(hoy):
    t = bajar("https://maritimeoptima.com/public/ports/pages/CLPUQ", "maritimeoptima")
    if not t:
        return None
    s = texto(t)
    out = []
    for m in re.finditer(r"\n([A-Z0-9][A-Z0-9 .'-]{2,30})\n(Bulk|Container|Tanker|Chemical|Oil|LPG|LNG|General Cargo|Cargo|Fishing|Reefer|Ro-?Ro|Passenger|Offshore|Tug|Other)[^\n]*\n([^\n]*\d{4}[^\n]*)", s, re.I):
        out.append({"nombre": limpio(m.group(1)), "segmento": m.group(2), "arribo": m.group(3)[:40]})
    return out


def tipo_puerto(seg, nombre=""):
    if TRANSBORDADORES.search(nombre or ""):
        return "Transbordador"
    s = (seg or "").lower()
    if re.search(r"tank|oil|chem|lpg|lng", s):
        return "Petrolero"
    if re.search(r"fish|reefer", s):
        return "Pesquero"
    if re.search(r"passenger|cruise", s):
        return "Crucero"
    # 16-12-2026 (regla 376, Germán: «no están apareciendo los tipos de embarcaciones»): remolcadores, naves de apoyo costa afuera y las que
    # la fuente no clasifica ya no se muestran como «Cargueros» (Ut Laredo y Fitzroy son remolcadores): van a «Remolcadores y apoyo».
    if re.search(r"tug|offshore|other|supply|pilot|dredg|research", s):
        return "Apoyo"
    return "Carguero"


def main():
    global CRUDO
    if "--crudo" in sys.argv:
        CRUDO = sys.argv[sys.argv.index("--crudo") + 1]
        os.makedirs(CRUDO, exist_ok=True)
    ahora = dt.datetime.now(TZ)
    hoy = ahora.date()
    # crew-center.com se probó el 15-12-2026: responde 307 sin dirección (bloquea programas); queda fuera
    fuentes = {"cruisedig.com": f_cruisedig, "cruisemapper.com": f_cruisemapper,
               "cruisetimetables.com": f_cruisetimetables}
    escalas, estado, sin_hoy = {}, {}, []
    for nom, f in fuentes.items():
        try:
            r = f(hoy)
        except Exception as e:
            print(f"{nom}: error {e}")
            r = None
        estado[nom] = "sin respuesta" if r is None else len(r)
        print(f"{nom}: {estado[nom]}")
        for e in r or []:
            if e.get("ninguno"):
                sin_hoy.append(nom)
                continue
            if not e.get("fecha") or MILITAR.search(e.get("nombre", "")):
                continue
            k = (e["fecha"], clave(e["nombre"]))
            if not k[1]:
                continue
            x = escalas.setdefault(k, {"nombre": e["nombre"], "fecha": e["fecha"], "tipo": "Crucero", "fuentes": []})
            for c in ("linea", "llegada", "salida", "desde", "hacia"):
                if e.get(c) and not x.get(c):
                    x[c] = e[c]
            if nom not in x["fuentes"]:
                x["fuentes"].append(nom)
    try:
        pu = f_maritimeoptima(hoy)
    except Exception as e:
        print(f"maritimeoptima: error {e}")
        pu = None
    estado["maritimeoptima.com"] = "sin respuesta" if pu is None else len(pu)
    print(f"maritimeoptima.com: {estado['maritimeoptima.com']}")
    def reciente(a):   # solo las llegadas de las últimas 72 h (las que llevan semanas fondeadas no son «del día»)
        m = re.search(r"(\d{1,2}) (\w{3}) (\d{4}) (\d{2}):(\d{2})", a or "")
        if not m or m.group(2).lower() not in MESES:
            return None
        t = dt.datetime(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)), int(m.group(4)), int(m.group(5)), tzinfo=dt.timezone.utc)
        return t if ahora - t <= dt.timedelta(hours=72) else None
    puerto = []
    for p in pu or []:
        t = reciente(p["arribo"])
        if MILITAR.search(p["nombre"]) or not t:
            continue
        puerto.append({"nombre": p["nombre"].title(), "tipo": tipo_puerto(p["segmento"], p["nombre"]), "segmento": p["segmento"],
                       "llegada": t.astimezone(TZ).strftime("%d-%m %H:%M"), "fuentes": ["maritimeoptima.com"]})

    viejo = {}
    if os.path.exists(ARCHIVO):
        try:
            viejo = json.load(open(ARCHIVO, encoding="utf-8"))
        except Exception:
            viejo = {}
    dias = viejo.get("dias", {})
    desde, hasta = hoy - dt.timedelta(days=30), hoy + dt.timedelta(days=21)
    nuevos = {}
    for (f, _), e in sorted(escalas.items()):
        if desde.isoformat() <= f <= hasta.isoformat():
            nuevos.setdefault(f, []).append(e)
    respondieron = [k for k, v in estado.items() if v != "sin respuesta" and k != "maritimeoptima.com"]
    for f in sorted(set(list(nuevos) + [d for d in dias if d >= hoy.isoformat()])):
        if f < hoy.isoformat() and f in dias:
            continue   # el pasado no se reescribe (queda lo que se vio ese día)
        if respondieron:   # solo se reemplaza un día si al menos una fuente de cruceros respondió
            dias.setdefault(f, {})["cruceros"] = nuevos.get(f, [])
            dias[f]["revisado"] = ahora.isoformat(timespec="minutes")
    if sin_hoy:
        dias.setdefault(hoy.isoformat(), {})["sin_cruceros_confirma"] = sin_hoy
    if pu is not None:
        dias.setdefault(hoy.isoformat(), {})["puerto"] = puerto
        dias[hoy.isoformat()]["revisado"] = ahora.isoformat(timespec="minutes")
    dias = {k: v for k, v in dias.items() if desde.isoformat() <= k <= hasta.isoformat()}
    datos = {"_nota": "Naves del Estrecho de Magallanes (Punta Arenas) para la tabla «Naves del día por tipo» de Cofrade News. Lo llena "
                      "herramientas/naves_estrecho.py (GitHub, 3 veces al día) con varias fuentes públicas; el sitio lo pone sobre cada edición.",
             "actualizado": ahora.isoformat(timespec="minutes"), "fuentes": estado, "dias": dict(sorted(dias.items()))}
    if not respondieron and pu is None:
        print("Ninguna fuente respondió: no se toca el archivo")
        return 1
    json.dump(datos, open(ARCHIVO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    hoyd = datos["dias"].get(hoy.isoformat(), {})
    print(f"Hoy {hoy}: {len(hoyd.get('cruceros', []))} cruceros, {len(hoyd.get('puerto', []))} naves en puerto. Fuentes: {estado}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
