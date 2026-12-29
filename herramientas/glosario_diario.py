"""Glosario diario: notas explicativas nuevas cada día (regla 622, 27-12-2026).

Germán, 04:10: «agregar las notas en todas aquellas noticias que ayuda al lector comprender el alcance del problema que formula la
noticia, y aprender los conceptos técnicos que no conoce el lector» (regla permanente). En peras y manzanas:
  1. Junta el texto de las noticias del día: la edición (rama ediciones) y las de «Leer más» (datos/extras/AAAA-MM-DD.json).
  2. Pide a la IA (Gemini y, si no responde, el respaldo gratis) hasta 8 conceptos técnicos que un lector común no entiende y que
     aún no están en datos/glosario.json, cada uno explicado en simple en los 5 idiomas.
  3. Revisa cada propuesta con reglas duras antes de aceptarla: los 5 idiomas completos, la forma en español aparece tal cual en una
     noticia de hoy, explicación de 40 a 260 caracteres, sin fechas ni cifras que cambian, sin opiniones, sin salud, sin repetir un
     concepto que ya existe. Lo que no pasa se descarta.
  4. Suma lo aceptado a datos/glosario.json con su fecha y origen «diario». El sitio lo muestra al tiro bajo la noticia.
Uso: python herramientas/glosario_diario.py [--fecha AAAA-MM-DD] [--probar archivo.json]
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GLOSARIO = os.path.join(RAIZ, "datos", "glosario.json")
TZ = ZoneInfo("America/Santiago")
IDIOMAS = ("es", "en", "pt", "fr", "de")
CATS = {"economia", "finanzas", "politica", "derecho", "tecnologia", "ciencia", "clima", "energia", "mineria", "internacional"}
MAX_DIA = 8

INSTR = """Eres editor de un diario chileno gratuito para público general (muchos adultos mayores). Te paso noticias de hoy y la lista
de conceptos que YA tienen nota. Elige hasta 8 conceptos técnicos NUEVOS que aparecen en esas noticias y que una persona común no
entiende, y sin los cuales no se comprende el alcance de la noticia (siglas de organismos, términos de economía y finanzas, trámites
legislativos y judiciales, términos de tecnología, ciencia, clima, energía o minería). No elijas palabras comunes, nombres de personas,
empresas, partidos ni lugares, ni conceptos de salud o medicina. Para cada uno responde en español, inglés, portugués, francés y alemán:
t = nombre corto que se muestra; a = lista de formas EXACTAS en que aparece en el texto de ese idioma (en español, copiadas tal cual de
la noticia, incluido el plural si aparece); d = explicación en simple, neutral y estable, de 1 o 2 frases y máximo 240 caracteres, sin
fechas, sin cifras de hoy y sin opiniones (puede llevar un ejemplo). id = palabra clave en minúsculas con guiones. cat = una de: economia,
finanzas, politica, derecho, tecnologia, ciencia, clima, energia, mineria, internacional. cs = true solo si es una sigla en mayúsculas.
Responde SOLO JSON: {"terminos":[{"id":"","cat":"","cs":false,"es":{"t":"","a":[""],"d":""},"en":{...},"pt":{...},"fr":{...},"de":{...}}]}
Si no hay conceptos nuevos que valga la pena explicar, responde {"terminos":[]}."""

PROHIBIDO = re.compile(r"—|N/D|\b(hoy|ayer|mañana|este año|esta semana|actualmente)\b|\b20[0-9]{2}\b|https?://", re.I)
# Regla 653 (28-12-2026, mejora continua): el 27-12 el Glosario diario sumó «EFE» como la empresa de trenes, pero las noticias de
# Mundo citan «la agencia EFE» y la nota habría explicado trenes en una noticia de Israel. Una sigla que también es una agencia
# de noticias o un medio no entra sola: solo con su forma larga («Ferrocarriles del Estado», «trenes de EFE»).
AMBIGUAS = {"EFE", "AP", "AFP", "ANSA", "DPA", "UPI", "BBC", "CNN", "DW", "NPR", "RT", "TVN", "CHV", "EMOL"}
# Regla 676 (29-12-2026, mejora continua): el 28-12 entraron «tranque» (también es un embalse de agua), «prospección» (también de
# clientes), «flotación» (también del dólar) y «adendas» (también de un contrato) como formas sueltas: la nota de minería o de medio
# ambiente habría salido en cualquier noticia. Una forma de UNA palabra solo vale si el nombre también es de una palabra y no tiene
# otro sentido común; si no, se usa la forma larga («tranque de relaves»). El alemán se salta la primera regla (une palabras).
DOBLE_SENTIDO = {"tranque", "tranques", "prospección", "prospecção", "prospection", "prospecting", "flotación", "flotação", "flottation",
                 "flotation", "adenda", "adendas", "addenda", "addendum", "concentradora", "concentrator", "concentrateur", "ajuste",
                 "relave", "consulta", "regulados", "cliente", "clientes", "planta", "swap"}


def formas_seguras(t, a, l):
    """Quita las formas sueltas que darían la nota en noticias de otro tema (regla 676)."""
    varias = len(t.split()) >= 2 and l != "de"
    return [v for v in a if not (len(v.split()) == 1 and not v.isupper() and (varias or v.lower() in DOBLE_SENTIDO))]


SALUD = re.compile(r"\b(enfermedad|síntoma|diagnóstic|tratamiento|medicament|fármaco|cáncer|virus|vacuna|paciente|dosis)\w*", re.I)


def texto_plano(html):
    html = re.sub(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", html)
    t = re.sub(r"<[^>]+>", " ", html)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    t = t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    return re.sub(r"\s+", " ", t).strip()


def noticias_del_dia(fecha):
    partes = []
    for ref in ("origin/ediciones", "ediciones"):
        r = subprocess.run(["git", "-C", RAIZ, "show", f"{ref}:Cofrade-News-{fecha}.html"], capture_output=True, text=True)
        if r.returncode == 0 and len(r.stdout) > 10000:
            partes.append(texto_plano(r.stdout))
            break
    try:
        ex = json.load(open(os.path.join(RAIZ, "datos", "extras", f"{fecha}.json"), encoding="utf-8"))
        def recorrer(o):
            if isinstance(o, dict):
                for k in ("titulo", "texto"):
                    if isinstance(o.get(k), str):
                        partes.append(o[k])
                for v in o.values():
                    if isinstance(v, (dict, list)):
                        recorrer(v)
            elif isinstance(o, list):
                for v in o:
                    recorrer(v)
        recorrer(ex)
    except (OSError, ValueError):
        pass
    return " \n".join(partes)


def ya_conocidas(g):
    s = set()
    for x in g.get("terminos", []):
        s.add(x.get("id", ""))
        for l in IDIOMAS:
            for a in (x.get(l) or {}).get("a", []):
                s.add(a.lower())
    return s


def aparece(alias, texto, cs):
    patron = r"(?<![\w])" + re.escape(alias) + r"(?![\w])"
    return re.search(patron, texto, 0 if cs else re.I) is not None


def validar(x, texto, conocidas):
    """Devuelve (término limpio, None) o (None, motivo del rechazo)."""
    if not isinstance(x, dict):
        return None, "no es objeto"
    i = re.sub(r"[^a-z0-9-]", "", str(x.get("id", "")).lower().replace(" ", "-"))[:40]
    if len(i) < 2 or i in conocidas:
        return None, f"id vacío o repetido ({i})"
    cat = str(x.get("cat", "")).lower()
    if cat not in CATS:
        return None, f"{i}: categoría {cat} no permitida"
    cs = bool(x.get("cs"))
    out = {"id": i, "cat": cat, "cs": cs, "origen": "diario"}
    for l in IDIOMAS:
        e = x.get(l)
        if not isinstance(e, dict):
            return None, f"{i}: falta {l}"
        t = str(e.get("t", "")).strip()
        d = re.sub(r"\s+", " ", str(e.get("d", ""))).strip()
        a = [re.sub(r"\s+", " ", str(v)).strip() for v in (e.get("a") or []) if isinstance(v, str)]
        a = [v for v in a if 2 <= len(v) <= 60][:8]
        a = formas_seguras(t, a, l)
        if not t or len(t) > 60 or not a:
            return None, f"{i}: nombre o formas vacías en {l}"
        if not 40 <= len(d) <= 260:
            return None, f"{i}: explicación de {len(d)} caracteres en {l}"
        if PROHIBIDO.search(d) or SALUD.search(d) or SALUD.search(t):
            return None, f"{i}: explicación con fecha, cifra del día, enlace o tema de salud en {l}"
        if any(v.strip().upper() in AMBIGUAS for v in a):
            return None, f"{i}: la forma {[v for v in a if v.strip().upper() in AMBIGUAS]} también es una agencia o un medio ({l}); usa la forma larga"
        if any(v.lower() in conocidas for v in a):
            return None, f"{i}: ya existe un concepto con esa forma ({l})"
        out[l] = {"t": t, "a": a, "d": d}
    vistos = [v for v in out["es"]["a"] if aparece(v, texto, cs)]
    if not vistos:
        return None, f"{i}: ninguna forma en español aparece en las noticias de hoy"
    out["es"]["a"] = vistos + [v for v in out["es"]["a"] if v not in vistos]
    return out, None


def main(argv):
    fecha = argv[argv.index("--fecha") + 1] if "--fecha" in argv else dt.datetime.now(TZ).date().isoformat()
    g = json.load(open(GLOSARIO, encoding="utf-8"))
    texto = noticias_del_dia(fecha)
    if len(texto) < 500:
        print(f"GLOSARIO {fecha}: aún no hay noticias del día")
        return 0
    conocidas = ya_conocidas(g)
    if "--probar" in argv:
        resp = json.load(open(argv[argv.index("--probar") + 1], encoding="utf-8"))
        motor = "prueba"
    else:
        from ia_gratis import pedir_json
        lista = sorted({x["es"]["t"] for x in g["terminos"]})
        resp, motor = pedir_json(INSTR, {"ya_tienen_nota": lista, "noticias": texto[:60000]},
                                 valida=lambda o: isinstance(o, dict) and isinstance(o.get("terminos"), list))
        if resp is None:
            print(f"::warning::GLOSARIO {fecha}: la IA no respondió ({motor}); mañana se reintenta")
            return 0
    nuevos, rechazos = [], []
    for x in resp.get("terminos", [])[:MAX_DIA * 2]:
        t, motivo = validar(x, texto, conocidas)
        if t:
            t["fecha"] = fecha
            nuevos.append(t)
            conocidas.add(t["id"])
            conocidas.update(v.lower() for l in IDIOMAS for v in t[l]["a"])
        else:
            rechazos.append(motivo)
        if len(nuevos) >= MAX_DIA:
            break
    for m in rechazos:
        print("  descartado:", m)
    if nuevos:
        g["terminos"].extend(nuevos)
        g["version"] = fecha
        json.dump(g, open(GLOSARIO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"GLOSARIO {fecha}: {len(nuevos)} conceptos nuevos ({', '.join(x['es']['t'] for x in nuevos) or 'ninguno'}) · "
          f"{len(rechazos)} descartados · {len(g['terminos'])} en total · {motor}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
