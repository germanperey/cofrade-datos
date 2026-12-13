"""Ampolleta «Explicado en simple» (punto 10 del análisis del Panel, 12-12-2026).

Germán, 23:54: «para la cita de "Explicado en simple" no debes colocarle nombre, sólo el ícono de ampolleta (y al clickear encima
abrirá un pop-up o pequeña ventana emergente con la explicación en simple, y el impacto que tiene la noticia en términos prácticos)».

Lo escribe cada mañana la tarea «Editor de Leer más», después de los extras:
  python3 herramientas/explicado_simple.py titulos F /tmp/ed.html
      Las noticias principales de Economía y Política (Chile y Mundo) con su título exacto, para elegir las más difíciles.
  python3 herramientas/explicado_simple.py validar datos/simple/F.json /tmp/ed.html
      Revisa el archivo antes de subirlo. Sale 1 con la lista de problemas.

Formato de datos/simple/F.json:
  {"fecha": "F", "generado": "AAAA-MM-DDTHH:MM-03:00",
   "notas": [{"lista": "economia/chile", "titulo": "<título exacto de la edición>",
              "simple": "qué pasó, en palabras de todos los días (máx. 420 caracteres)",
              "impacto": "qué cambia en la práctica para una persona o empresa en Chile (máx. 420 caracteres)",
              "tr": {"en": {"simple", "impacto"}, "pt": {...}, "fr": {...}, "de": {...}}}]}
  Hasta 3 notas por lista (máximo 12), solo las que cuesta entender. Sin cifras nuevas: toda cifra debe estar en la noticia o en su
  fuente. Sin consejos de inversión, sin opinar, sin crónica policial ni Allende o Pinochet (reglas 169 y 174).
"""
import html as H
import json
import re
import sys

LISTAS = ["economia/chile", "economia/mundo", "politica/chile", "politica/mundo"]
LENG = ["en", "pt", "fr", "de"]
TOPE = 420
PROHIBIDO = re.compile(r"\b(allende|pinochet|asesinat|homicid|baleo|balacera|narco|portonazo|delincuen)", re.I)
CONSEJO = re.compile(r"\b(compra(r)? acciones|vend(e|er) (tus|sus) acciones|te conviene invertir|recomendamos invertir)\b", re.I)


def norm(t):
    t = H.unescape(re.sub(r"<[^>]+>", " ", str(t or ""))).lower()
    t = t.translate(str.maketrans("áéíóúüñ", "aeiouun"))
    return re.sub(r"[^a-z0-9% ]+", " ", re.sub(r"\s+", " ", t)).strip()


def titulos(ed):
    """{lista: [título, ...]} con las noticias principales (no las de «+ Leer más»)."""
    s = open(ed, encoding="utf-8").read()
    out = {k: [] for k in LISTAS}
    for sec in ("economia", "politica"):
        m = re.search(r'<section[^>]*id="%s"[^>]*>' % sec, s)
        if not m:
            continue
        fin = s.find("<section", m.end())
        seg = s[m.end(): fin if fin > 0 else len(s)]
        actual = ""
        for x in re.finditer(r"<h3[^>]*>(.*?)</h3>|<ul class=\"([^\"]*)\"[^>]*>(.*?)</ul>", seg, flags=re.S):
            if x.group(1) is not None:
                h = norm(x.group(1))
                actual = "chile" if h == "chile" else "mundo" if h in ("mundo", "world") else ""
            elif actual and x.group(2).split() == ["notas"]:
                for t in re.findall(r"<li[^>]*><strong>(.*?)</strong>", x.group(3), flags=re.S):
                    out[f"{sec}/{actual}"].append(H.unescape(re.sub(r"<[^>]+>", "", t)).strip())
                actual = ""
    return out


def validar(ruta, ed):
    errores, avisos = [], []
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"no se pudo leer {ruta}: {e}"], []
    m = re.search(r"(\d{4}-\d{2}-\d{2})", ruta)
    if not isinstance(d, dict) or not isinstance(d.get("notas"), list):
        return ["falta la lista «notas»"], []
    if m and d.get("fecha") != m.group(1):
        errores.append(f"fecha {d.get('fecha')!r} no coincide con el archivo ({m.group(1)})")
    tit = titulos(ed)
    por = {}
    vistos = set()
    for i, n in enumerate(d["notas"], 1):
        if not isinstance(n, dict):
            errores.append(f"nota {i}: no es un objeto"); continue
        k = n.get("lista")
        if k not in LISTAS:
            errores.append(f"nota {i}: lista {k!r} no existe ({', '.join(LISTAS)})"); continue
        por[k] = por.get(k, 0) + 1
        t = str(n.get("titulo") or "")
        if norm(t) not in {norm(x) for x in tit[k]}:
            errores.append(f"nota {i}: el título no está entre las noticias principales de {k}: {t[:90]!r}")
        if norm(t) in vistos:
            errores.append(f"nota {i}: título repetido")
        vistos.add(norm(t))
        for c in ("simple", "impacto"):
            v = str(n.get(c) or "").strip()
            if len(v) < 60:
                errores.append(f"nota {i}: «{c}» vacío o muy corto")
            if len(v) > TOPE:
                errores.append(f"nota {i}: «{c}» tiene {len(v)} caracteres (máximo {TOPE})")
            if PROHIBIDO.search(v):
                errores.append(f"nota {i}: «{c}» toca un tema vetado (reglas 169 y 174)")
            if CONSEJO.search(v):
                errores.append(f"nota {i}: «{c}» parece un consejo de inversión")
            if v.endswith(("…", "...")):
                errores.append(f"nota {i}: «{c}» termina cortado")
        tr = n.get("tr") if isinstance(n.get("tr"), dict) else {}
        for l in LENG:
            v = tr.get(l) if isinstance(tr.get(l), dict) else {}
            if not str(v.get("simple") or "").strip() or not str(v.get("impacto") or "").strip():
                errores.append(f"nota {i}: falta la traducción «{l}»")
            elif max(len(str(v.get("simple"))), len(str(v.get("impacto")))) > TOPE + 140:
                errores.append(f"nota {i}: la traducción «{l}» es demasiado larga")
    for k, v in por.items():
        if v > 3:
            errores.append(f"{k}: {v} notas (máximo 3)")
    if not d["notas"]:
        avisos.append("sin notas: hoy no habrá ampolletas")
    return errores, avisos


def main(a):
    if len(a) == 4 and a[1] == "titulos":
        print(json.dumps(titulos(a[3]), ensure_ascii=False, indent=1))
        return 0
    if len(a) == 4 and a[1] == "validar":
        e, w = validar(a[2], a[3])
        for x in w:
            print("AVISO:", x)
        for x in e:
            print("ERROR:", x)
        print("OK" if not e else f"{len(e)} problema(s)")
        return 1 if e else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
