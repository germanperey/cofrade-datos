"""Evaluador nocturno de los diálogos del Podcast (regla 624, opción A de Germán, 27-12-2026).

Lee los guiones en español de un día (datos/radio/<fecha>/*.es.json) y pone a cada programa un puntaje de 0 a 10 con una
lista fija de defectos:
  · turnos de más de 60 palabras (el oyente se pierde; regla 652)
  · frases repetidas entre programas (la misma frase de 7 palabras o más en dos programas distintos)
  · siglas sin explicar (no están en datos/glosario.json ni en datos/siglas.json ni se explican en el mismo guion)
  · transiciones bruscas (empieza una noticia nueva sin pregunta, sin conector y sin anuncio del tema)
  · datos sin fuente (programa sin «f» o con una entrada sin su fuente)
Guarda el día en datos/aprendizaje/dialogos.json con la tendencia de 7 días. No cambia ningún guion.

Uso: python3 herramientas/evaluar_dialogos.py [AAAA-MM-DD]   (sin fecha: ayer en hora de Chile)
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOPE_PALABRAS = 60
CONECTORES = re.compile(
    r"^(¡|¿)?\s*(y\s|ahora|bueno|oye|mira|pasemos|pasando|vamos|cambiando|sigamos|seguimos|hablando|otro|otra|por otro|"
    r"además|también|en\s|de\s|con\s|antes|después|para\s|siguiente|lo que viene|y ahora|exacto|claro|así es|ojo|fíjate|"
    r"te cuento|les cuento|cuéntame|hablemos|vamos con|y en|mientras|a propósito|eso|esto|hoy|ya|sí|no\s|"
    r"primer|primera|segund|tercer|cuart|quint|sext|séptim|últim|sección|noticia|tema|bloque|cerramos|terminamos|"
    # regla 675: «Partamos con…», «Subamos al norte», «El segundo es…», «Nuestra primera historia…» y «Lorenzo, …» también son entradas
    r"part(?:amos|imos)|empe(?:cemos|zamos)|comen(?:cemos|zamos)|sub(?:amos|imos)|baj(?:emos|amos)|cru(?:cemos|zamos)|viaj(?:emos|amos)|"
    r"volv(?:amos|emos)|nuestr[oa]s?\s|un[ao]\s+más\b|"   # regla 700: «Una más de la sección de indicadores…»
    r"(?:el|la|los|las)\s+(?:primer|segund|tercer|cuart|quint|últim|siguiente|otr)|"
    r"(?-i:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+,\s))", re.I)
# regla 700: «Partamos por los números del día» o «Empecemos con…» también anuncian lo que viene
ANUNCIO = re.compile(r"\b(vamos|pasemos|siguiente|ahora|viene|cambiemos|sigamos|seguimos|part(?:amos|imos)|empecemos|comencemos|"
                     r"arranquemos|repasemos|revisemos)\b[^.!?]*[.!?]?\s*$", re.I)
SIGLA = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,6}\b")
COMUNES = {"TV", "OK", "HOY", "SÍ", "NO", "YA", "EE", "UU", "EEUU", "USA", "UE", "ONU", "PIB", "IA", "FM", "AM", "CEO", "GPS",
           "WIFI", "PYME", "PYMES", "US", "VS", "MM", "KM", "UF", "UTM", "IPC", "TPM", "AFP", "ISAPRE", "FONASA", "SII", "INE",
           "MOP", "SERNAC", "COVID", "LED", "QR", "PDF", "APP", "WEB", "IVA", "RUT", "TAG", "VIP", "DJ", "VAR", "ATP", "WTA",
           "FIFA", "NBA", "UC", "UDP", "PUC", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "XIV", "XV", "XVI", "XX",
           "XXI", "DT", "EFE", "AP", "BBC", "CNN", "CH", "EH", "MS", "DP", "IT", "ONCE", "NASA", "OTAN", "TECHO"}


def _hoy_chile():
    return (dt.datetime.utcnow() - dt.timedelta(hours=3)).date()


def _norm(f):
    return re.sub(r"[^a-záéíóúñü0-9 ]", "", f.lower()).strip()


def conocidas():
    s = set(COMUNES)
    try:
        for x in json.load(open(os.path.join(RAIZ, "datos/glosario.json"), encoding="utf-8"))["terminos"]:
            for a in (x.get("es") or {}).get("a") or []:
                s.add(a.upper())
            s.add(str(x.get("id", "")).upper())
    except (OSError, ValueError, KeyError):
        pass
    try:
        sg = json.load(open(os.path.join(RAIZ, "datos/siglas.json"), encoding="utf-8"))
        for k in (sg.get("es") or {}):
            s.add(k.upper())
    except (OSError, ValueError):
        pass
    return s


# Regla 675 (29-12-2026, mejora continua): el 28-12 el evaluador contó 45 «siglas sin explicar», pero un tercio ya estaba explicado
# («se conoce por su sigla ISTA», «la consultora EY», «Explícanos qué es la TGL») o era parte de un nombre propio («Mistral AI»,
# «OA Sport», «GH Capital», «SF-26», «ENTER.CO»). Un falso aviso hace que el guionista deje de leerlos; aquí se descartan.
DESCRIPTOR = (r"(?:cadena|sitio|portal|diario|medio|revista|canal|agencia|radio|consultora|startup|empresa|compañía|firma|fabricante|grupo|"
              r"instituto|universidad|observatorio|torneo|liga|programa|partido|organismo|red|banco|aerolínea|estudio|central)")
NOMBRE_PROPIO = re.compile(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+$")


def explicada(s, todo):
    """La sigla s ya se explica en el guion, o es parte de un nombre propio (no hay que decir qué significa)."""
    e = re.escape(s)
    if re.search(e + r"\s*\(|\(\s*" + e, todo):
        return True
    if re.search(r"(?:sigla|siglas|conoce como|se llama|llamad[oa])\s+(?:es\s+)?" + e + r"\b", todo, re.I) \
            or re.search(r"qu[ée] (?:es|son|significa)\s+(?:la|el|los|las)?\s*" + e + r"\b", todo, re.I) \
            or re.search(r"\b" + e + r",?\s+(?:que significa|es decir|o sea|sigla de)\b", todo, re.I):
        return True
    if re.search(r"\b(?:la|el|los|las|del|al)\s+" + DESCRIPTOR + r"(?:\s+[a-záéíóúñü]+){0,2}\s+" + e + r"\b", todo, re.I):
        return True
    for m in re.finditer(r"(?<![\w.-])" + e + r"\b", todo):
        ini, fin = m.start(), m.end()
        if re.match(r"[-.]\w", todo[fin:fin + 2]):
            continue   # «SF-26», «ENTER.CO»: parte de un nombre
        pm = re.search(r"([^\s]+)\s+$", todo[:ini])
        prev, antes = (pm.group(1), todo[:pm.start()].rstrip()) if pm else ("", "")
        prev_ok = bool(NOMBRE_PROPIO.match(prev)) and bool(antes) and antes[-1] not in ".!?¿¡:«"
        sig = re.match(r"\s+([^\s]+)", todo[fin:])
        sig_ok = bool(sig and re.match(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+[,.]?$", sig.group(1)))
        if not (prev_ok or sig_ok):
            return False   # hay al menos una aparición suelta, sin explicar
    return True


def sin_explicar(todo, sabidas):
    """Siglas del guion que no están en el glosario ni en siglas.json y que el guion no explica (regla 675)."""
    return sorted({s for s in SIGLA.findall(todo) if s.upper() not in sabidas and not explicada(s, todo)})


def frases_largas(texto):
    return [_norm(f) for f in re.split(r"(?<=[.!?])\s+", texto) if len(f.split()) >= 7]


def repetidas_con_otros(g, pid, carpeta, idioma="es"):
    """Regla 722 (mejora continua 31-12-2026): el 30-12 el defecto más repetido de los diálogos fueron las frases repetidas entre
    programas (24 en 12 programas): «Ahora sí, el juego de las cifras» en Ciencia, Deportes, Tecno, Emprende y Naval, y la misma
    explicación de las contribuciones en Tu Bolsillo, Ciudad, Comunidad y Vida Plena. Devuelve [(frase, otro programa)] con las frases
    de 7 palabras o más de este guion que ya están en otro programa del mismo día (misma vara que evaluar())."""
    mias = {fr for x in g for fr in frases_largas(x.get("t", "") if isinstance(x, dict) else (x[-1] if x else ""))}
    vistas = {}
    for f in sorted(glob.glob(os.path.join(carpeta or "", f"*.{idioma}.json"))):
        otro = os.path.basename(f).split(".")[0]
        if otro == pid:
            continue
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for x in d.get("g") or []:
            if isinstance(x, dict):
                for fr in frases_largas(x.get("t", "")):
                    if fr in mias:
                        vistas.setdefault(fr, otro)
    return sorted(vistas.items())


def bruscas(g):
    """Turnos que empiezan una noticia nueva sin pregunta, sin conector y sin anuncio del turno anterior (regla 624).
    La usan el evaluador nocturno y el aviso al guionista (regla 700), para que ambos midan con la misma vara."""
    g = [x for x in g if isinstance(x, dict)]
    salida = []
    for k in range(1, len(g)):
        a, b = g[k - 1], g[k]
        if b.get("e") == "noticia" and a.get("e") != "noticia" and not a.get("t", "").rstrip().endswith("?") \
                and not ANUNCIO.search(a.get("t", "")) and not CONECTORES.search(b.get("t", "").strip()):
            salida.append(k)
    return salida


def evaluar(fecha, carpeta=None):
    carpeta = carpeta or os.path.join(RAIZ, "datos/radio", fecha)
    progs = {}
    for f in sorted(glob.glob(os.path.join(carpeta, "*.es.json"))):
        try:
            progs[os.path.basename(f).split(".")[0]] = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
    donde = collections.defaultdict(set)
    for pid, d in progs.items():
        for x in d.get("g") or []:
            for fr in frases_largas(x.get("t", "")):
                donde[fr].add(pid)
    sabidas = conocidas()
    salida = {}
    for pid, d in progs.items():
        g = [x for x in d.get("g") or [] if isinstance(x, dict)]
        todo = " ".join(x.get("t", "") for x in g)
        largos = [k for k, x in enumerate(g) if len(x.get("t", "").split()) > TOPE_PALABRAS]
        rep = sorted({fr for x in g for fr in frases_largas(x.get("t", "")) if len(donde[fr]) > 1})
        siglas = sin_explicar(todo, sabidas)
        bruscas_ = bruscas(g)
        f = d.get("f") or []
        sin_fuente = [k for k, e in enumerate(f) if not (isinstance(e, list) and len(e) > 1 and str(e[1]).strip())]
        motivos, pen = [], 0.0
        if largos:
            pen += min(3.0, 0.5 * len(largos)); motivos.append(f"{len(largos)} turnos de más de {TOPE_PALABRAS} palabras {largos[:5]}")
        if rep:
            pen += min(2.0, 0.3 * len(rep)); motivos.append(f"{len(rep)} frases repetidas con otro programa: «{rep[0][:70]}»")
        if siglas:
            pen += min(2.0, 0.25 * len(siglas)); motivos.append(f"siglas sin explicar: {', '.join(siglas[:8])}")
        if bruscas_:
            pen += min(1.5, 0.25 * len(bruscas_)); motivos.append(f"{len(bruscas_)} transiciones bruscas (turnos {bruscas_[:5]})")
        if not f:
            pen += 2.0; motivos.append("sin fuentes («f» vacío)")
        elif sin_fuente:
            pen += min(1.5, 0.5 * len(sin_fuente)); motivos.append(f"{len(sin_fuente)} datos sin su fuente")
        salida[pid] = {"puntaje": round(max(0.0, 10 - pen), 1), "motivos": motivos or ["sin defectos de la lista"],
                       "turnos": len(g), "largos": len(largos), "repetidas": len(rep), "siglas": siglas[:12],
                       "bruscas": len(bruscas_), "sin_fuente": len(sin_fuente) if f else -1}
    return salida


def guardar(fecha, programas, ruta=None):
    ruta = ruta or os.path.join(RAIZ, "datos/aprendizaje/dialogos.json")
    try:
        base = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        base = {"_nota": "Puntaje diario de los diálogos del Podcast (0 a 10). Lo escribe herramientas/evaluar_dialogos.py (regla 624).",
                "dias": []}
    pts = [p["puntaje"] for p in programas.values()]
    defectos = collections.Counter()
    for p in programas.values():
        defectos["turnos largos"] += p["largos"]; defectos["frases repetidas"] += p["repetidas"]
        defectos["siglas sin explicar"] += len(p["siglas"]); defectos["transiciones bruscas"] += p["bruscas"]
        defectos["datos sin fuente"] += max(0, p["sin_fuente"])
    dia = {"fecha": fecha, "promedio": round(sum(pts) / len(pts), 2) if pts else None, "programas": programas,
           "defectos": dict(defectos), "mas_repetido": defectos.most_common(1)[0][0] if pts else None}
    base["dias"] = [x for x in base.get("dias", []) if x.get("fecha") != fecha] + [dia]
    base["dias"].sort(key=lambda x: x["fecha"])
    ult = [x for x in base["dias"][-7:] if x.get("promedio") is not None]
    base["tendencia_7_dias"] = {"promedios": [[x["fecha"], x["promedio"]] for x in ult],
                                "lectura": ("sube" if len(ult) > 1 and ult[-1]["promedio"] > ult[0]["promedio"] else
                                            "baja" if len(ult) > 1 and ult[-1]["promedio"] < ult[0]["promedio"] else
                                            "sin datos suficientes" if len(ult) < 2 else "igual")}
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(base, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return dia


if __name__ == "__main__":
    fecha = sys.argv[1] if len(sys.argv) > 1 else str(_hoy_chile() - dt.timedelta(days=1))
    p = evaluar(fecha)
    if not p:
        print(f"sin guiones para {fecha}")
        sys.exit(0)
    d = guardar(fecha, p)
    for k, v in sorted(p.items(), key=lambda kv: kv[1]["puntaje"]):
        print(f"{k:12} {v['puntaje']:4}  " + " · ".join(v["motivos"]))
    print("promedio", d["promedio"], "· defecto más repetido:", d["mas_repetido"], "·", d["defectos"])
