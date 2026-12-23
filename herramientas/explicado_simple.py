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
  Regla 542 (23-12-2026, Germán: «en algunas noticias falta agregar el dibujo de una Ampolleta... en "Política y Actualidad",
  "Economía, Negocios e Inversión", "Emprendimiento" y "Tecnología, Tendencias e Innovación"»): van las 6 listas (también
  «emprendimiento» y «tecnologia») y también las noticias que «+ Leer más» deja visibles («completar» de datos/extras/F.json).
  De 2 a 5 notas por lista (máximo 30): todas las que a una persona común le cueste entender. Sin cifras nuevas: toda cifra debe estar en la noticia o en su
  fuente. Sin consejos de inversión, sin opinar, sin crónica policial ni Allende o Pinochet (reglas 169 y 174).
"""
import html as H
import json
import os
import re
import sys

LISTAS = ["economia/chile", "economia/mundo", "politica/chile", "politica/mundo", "emprendimiento", "tecnologia"]
POR_LISTA = (2, 5)   # regla 542: mínimo y máximo de ampolletas por lista
LENG = ["en", "pt", "fr", "de"]
TOPE = 420
PROHIBIDO = re.compile(r"\b(allende|pinochet|asesinat|homicid|baleo|balacera|narco|portonazo|delincuen)", re.I)
CONSEJO = re.compile(r"\b(compra(r)? acciones|vend(e|er) (tus|sus) acciones|te conviene invertir|recomendamos invertir)\b", re.I)


def norm(t):
    t = H.unescape(re.sub(r"<[^>]+>", " ", str(t or ""))).lower()
    t = t.translate(str.maketrans("áéíóúüñ", "aeiouun"))
    return re.sub(r"[^a-z0-9% ]+", " ", re.sub(r"\s+", " ", t)).strip()


def titulos(ed, extras=None):
    """{lista: [título, ...]} con las noticias visibles de cada lista: las de la edición y las de «completar» de datos/extras/F.json
    (regla 542). No incluye las de «+ Leer más», que van cerradas."""
    s = open(ed, encoding="utf-8").read()
    out = {k: [] for k in LISTAS}
    for sec in ("economia", "politica", "emprendimiento", "tecnologia"):
        m = re.search(r'<section[^>]*id="%s"[^>]*>' % sec, s)
        if not m:
            continue
        fin = s.find("<section", m.end())
        seg = s[m.end(): fin if fin > 0 else len(s)]
        actual = "" if sec in ("economia", "politica") else sec
        for x in re.finditer(r"<h3[^>]*>(.*?)</h3>|<ul class=\"([^\"]*)\"[^>]*>(.*?)</ul>", seg, flags=re.S):
            if x.group(1) is not None:
                if sec in ("economia", "politica"):
                    h = norm(x.group(1))
                    actual = "chile" if h == "chile" else "mundo" if h in ("mundo", "world") else ""
            elif actual and x.group(2).split() == ["notas"]:
                clave = f"{sec}/{actual}" if sec in ("economia", "politica") else sec
                if not out[clave]:
                    for t in re.findall(r"<li[^>]*><strong>(.*?)</strong>", x.group(3), flags=re.S):
                        out[clave].append(H.unescape(re.sub(r"<[^>]+>", "", t)).strip())
                actual = ""
    if extras is None:
        f = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(ed))
        cand = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "extras", f"{f.group(1)}.json") if f else ""
        extras = cand if cand and os.path.exists(cand) else ""
    if extras:
        try:
            cm = (json.load(open(extras, encoding="utf-8")).get("completar") or {})
            for k in LISTAS:
                out[k] += [str(n.get("titulo") or "").strip() for n in (cm.get(k) or []) if isinstance(n, dict) and n.get("titulo")]
        except Exception:
            pass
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
    ext = os.path.join(os.path.dirname(os.path.abspath(ruta)), "..", "extras", f"{m.group(1)}.json") if m else ""
    tit = titulos(ed, ext if ext and os.path.exists(ext) else "")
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
    for k in LISTAS:   # regla 542: de 2 a 5 ampolletas en cada una de las 6 listas (o todas las noticias, si la lista tiene menos)
        v, hay = por.get(k, 0), len(tit[k])
        if v > POR_LISTA[1]:
            errores.append(f"{k}: {v} notas (máximo {POR_LISTA[1]})")
        elif hay and v < min(POR_LISTA[0], hay):
            errores.append(f"{k}: {v} ampolleta(s); van al menos {min(POR_LISTA[0], hay)} (regla 542: también Emprendimiento y Tecnología)")
    if not d["notas"]:
        avisos.append("sin notas: hoy no habrá ampolletas")
    return errores, avisos


def main(a):
    if len(a) == 4 and a[1] == "titulos":
        ext = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "extras", f"{a[2]}.json")
        print(json.dumps(titulos(a[3], ext if os.path.exists(ext) else ""), ensure_ascii=False, indent=1))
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
