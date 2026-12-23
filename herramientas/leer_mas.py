"""«+ Leer más» (regla 240, 11-12-2026).

Germán, 22:04: «tener guardadito otros quizás 5 temas más en cada tópico [Política, Economía, Emprendimiento, Tecnología], que pueden
ser secundarios... después de esos 5 tener ahí en el newsletter... el signo más y al lado diga leer más... si la persona opta por
escuchar con el audio las noticias, esas noticias que están ocultas sí se escuchen... y que también sirvan para nutrir mejor el
podcast». Eligió que las elija un editor con IA nuevo (tarea programada «Editor de Leer más»).

Uso (lo corre ese editor):
  python3 herramientas/leer_mas.py candidatos F /tmp/ed.html > /tmp/lm-candidatos.json
      Hasta 25 candidatos por lista, desde datos/titulares.json (los medios que GitHub leyó esa mañana): de las últimas 48 horas, sin
      los enlaces ni los títulos casi iguales que ya publicó la edición, sin los de «+ Leer más» de los 3 días anteriores y sin crónica
      policial ni Allende o Pinochet (reglas 169 y 174). Son solo candidatos: el editor abre cada nota y decide.
  python3 herramientas/leer_mas.py validar datos/extras/F.json /tmp/ed.html
      Revisa el archivo antes de subirlo. Sale 1 con la lista de problemas.

Formato de datos/extras/F.json:
  {"fecha": "F", "generado": "AAAA-MM-DDTHH:MM-03:00",
   "listas": {"economia/chile": [nota, ...], "economia/mundo": [...], "politica/chile": [...], "politica/mundo": [...],
              "emprendimiento": [...], "tecnologia": [...]},
   "completar": {"politica/chile": [nota, ...]},   (regla 542: si una lista de la edición trae menos de 5 noticias, estas notas se ven
                                                    abiertas dentro de la misma lista, como noticias normales, hasta llegar a 5. Obligatorio)
   "destacadas": {"politica/chile": [nota]}}   (opcional, regla 529: hasta 2 por lista, se ven abiertas como «Actualización de hoy»)
  nota = {"titulo", "texto", "fuente", "url", "fecha": "AAAA-MM-DD", "otras_fuentes": [{"fuente", "url"}] (opcional)}
"""
import datetime as dt
import difflib
import html as H
import json
import os
import re
import sys

LISTAS = ["economia/chile", "economia/mundo", "politica/chile", "politica/mundo", "emprendimiento", "tecnologia"]
VETO = re.compile(r"\b(asesinad|homicid|crimen|delincuen|carabiner|pdi\b|detenid|robo|asalt|balacer|baleado|disparo|narco|fiscal[ií]a|"
                  r"formalizad|prisi[oó]n preventiva|v[ií]ctima|muert[oa]s? en|femicid|violaci|estaf|imputad|condenad|secuestr|allende|pinochet)", re.I)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(t):
    t = H.unescape(re.sub(r"<[^>]+>", " ", str(t or ""))).lower()
    t = t.translate(str.maketrans("áéíóúüñ", "aeiouun"))
    return re.sub(r"[^a-z0-9 ]+", " ", re.sub(r"\s+", " ", t)).strip()


def de_edicion(ruta):
    """Enlaces y títulos de las noticias que ya publicó la edición."""
    if not ruta or not os.path.exists(ruta):
        return set(), []
    s = open(ruta, encoding="utf-8").read()
    urls = set(re.findall(r'href="(https?://[^"]+)"', s))
    tit = [norm(x) for x in re.findall(r"<li><strong>(.*?)</strong>", s, flags=re.S)]
    return urls, tit


def anteriores(f, dias=3):
    urls, tit = set(), []
    d0 = dt.date.fromisoformat(f)
    for k in range(1, dias + 1):
        p = os.path.join(RAIZ, "datos", "extras", f"{(d0 - dt.timedelta(days=k)).isoformat()}.json")
        if not os.path.exists(p):
            continue
        try:
            for v in (json.load(open(p, encoding="utf-8")).get("listas") or {}).values():
                for x in v or []:
                    urls.add(x.get("url", "")); tit.append(norm(x.get("titulo")))
        except Exception:
            pass
    return urls, tit


def parecido(a, lista, umbral=0.82):
    return any(difflib.SequenceMatcher(None, a, b).ratio() >= umbral for b in lista if b)


def candidatos(f, ed):
    T = json.load(open(os.path.join(RAIZ, "datos", "titulares.json"), encoding="utf-8")).get("secciones") or {}
    u_ed, t_ed = de_edicion(ed)
    u_ant, t_ant = anteriores(f)
    lim = dt.datetime.fromisoformat(f + "T23:59") - dt.timedelta(hours=60)
    out = {}
    for k in LISTAS:
        vistos, L = set(), []
        for x in (T.get(k) or {}).get("notas") or []:
            url, tit = x.get("url", ""), x.get("titulo", "")
            try:
                if dt.datetime.fromisoformat(str(x.get("fecha", ""))[:16]) < lim:
                    continue
            except ValueError:
                continue
            n = norm(tit)
            if not url or url in u_ed or url in u_ant or n in vistos or VETO.search(tit + " " + (x.get("resumen") or "")):
                continue
            if parecido(n, t_ed) or parecido(n, t_ant):
                continue
            vistos.add(n)
            L.append({"titulo": tit, "fuente": x.get("fuente", ""), "url": url, "fecha": x.get("fecha", ""), "resumen": (x.get("resumen") or "")[:400]})
            if len(L) >= 25:
                break
        out[k] = L
    return out


def validar(ruta, ed):
    errores, avisos = [], []
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        return [f"no se puede leer {ruta}: {e}"], []
    f = os.path.basename(ruta)[:10]
    if d.get("fecha") != f:
        errores.append(f"«fecha» debe ser {f}")
    L = d.get("listas")
    if not isinstance(L, dict):
        return errores + ["falta «listas»"], avisos
    raras = set(L) - set(LISTAS)
    if raras:
        errores.append(f"listas que no van: {sorted(raras)}")
    u_ed, t_ed = de_edicion(ed)
    if not u_ed:
        avisos.append("sin la edición del día no se pudo revisar si alguna nota ya estaba publicada")
    vistos_u, vistos_t = set(), []
    d0 = dt.date.fromisoformat(f) if re.match(r"^\d{4}-\d{2}-\d{2}$", f) else None
    # regla 529: «destacadas» = hasta 2 notas por lista que se ven abiertas («Actualización de hoy»), para una noticia importante que
    # la edición no alcanzó a traer. Pasan por las mismas revisiones que las de «+ Leer más».
    DS = d.get("destacadas") or {}
    if not isinstance(DS, dict):
        errores.append("«destacadas» debe ser un objeto {lista: [nota, ...]}"); DS = {}
    for k in sorted(set(DS) - set(LISTAS)):
        errores.append(f"destacadas: lista que no va: {k}")
    # regla 542 (23-12-2026, Germán: «Falta agregar más noticias en la sección de "Política y Actualidad"»): «completar» llena con
    # noticias visibles cada lista que la edición dejó con menos de 5, dentro de la misma lista y con el mismo aspecto.
    CM = d.get("completar") or {}
    if not isinstance(CM, dict):
        errores.append("«completar» debe ser un objeto {lista: [nota, ...]}"); CM = {}
    for k in sorted(set(CM) - set(LISTAS)):
        errores.append(f"completar: lista que no va: {k}")
    base = {}
    if u_ed:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import explicado_simple as ES
            base = {k: len(v) for k, v in ES.titulos(ed, "").items()}
        except Exception as e:  # noqa: BLE001
            avisos.append(f"no se pudo contar las noticias de cada lista: {e}")
    for k in LISTAS:
        if k not in base:
            continue
        falta, c = max(0, 5 - base[k]), len(CM.get(k) or []) if isinstance(CM.get(k), list) else 0
        if c > falta:
            errores.append(f"completar {k}: {c} notas, pero la edición ya trae {base[k]} (van {falta}, para llegar a 5)")
        elif c < falta:
            errores.append(f"completar {k}: la edición trae {base[k]} noticias y faltan {falta - c} para llegar a 5 (regla 542)")
    grupos = ([(k, L.get(k) or [], False) for k in LISTAS] + [(f"destacadas {k}", DS.get(k) or [], True) for k in LISTAS if k in DS]
              + [(f"completar {k}", CM.get(k) or [], None) for k in LISTAS if k in CM])
    for k, v, dest in grupos:
        if not isinstance(v, list):
            errores.append(f"{k}: debe ser una lista"); continue
        if dest is None:
            pass
        elif dest:
            if len(v) > 2:
                errores.append(f"{k}: {len(v)} notas (máximo 2)")
        elif len(v) > 5:
            errores.append(f"{k}: {len(v)} notas (máximo 5)")
        elif len(v) < 5:
            (errores if len(v) < 3 else avisos).append(f"{k}: {len(v)} notas (lo pedido son 5; mínimo 3)")
        for i, x in enumerate(v, 1):
            q = f"{k} #{i}"
            if not isinstance(x, dict):
                errores.append(f"{q}: no es un objeto"); continue
            tit, tx, fu, url, fe = (str(x.get(c) or "").strip() for c in ("titulo", "texto", "fuente", "url", "fecha"))
            if not tit or len(tit.split()) > 16:
                errores.append(f"{q}: título vacío o de más de 16 palabras")
            if len(tx) < 40 or len(tx) > 360 or tx.endswith("…") or tx.endswith("..."):
                errores.append(f"{q}: el texto debe tener entre 40 y 360 caracteres, completo (sin «…»)")
            if not fu or re.search(r"\(RSS|\bRSS\b|Bing|GitHub|Exa\b", fu):
                errores.append(f"{q}: «fuente» debe ser el nombre del medio (no «RSS», «Bing», «Exa» ni «GitHub»)")
            if not re.match(r"^https?://[^\s\"'<>]+$", url):
                errores.append(f"{q}: enlace inválido")
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", fe):
                errores.append(f"{q}: «fecha» debe ser AAAA-MM-DD")
            elif d0 and not (d0 - dt.timedelta(days=2) <= dt.date.fromisoformat(fe) <= d0):
                errores.append(f"{q}: fecha {fe} fuera de las últimas 48 horas de la edición")
            if VETO.search(tit + " " + tx):
                errores.append(f"{q}: crónica policial o tema vetado (reglas 169 y 174): «{tit}»")
            # regla 254: cada nota trae su traducción a en/pt/fr/de, para que ningún idioma la muestre en español
            trs = x.get("tr")
            if not isinstance(trs, dict):
                errores.append(f"{q}: falta «tr» con la traducción a en, pt, fr y de (regla 254)")
            else:
                for l in ("en", "pt", "fr", "de"):
                    v = trs.get(l)
                    ti, te = (str((v or {}).get(c) or "").strip() for c in ("titulo", "texto")) if isinstance(v, dict) else ("", "")
                    if not ti or not te or len(ti.split()) > 20 or not 30 <= len(te) <= 500 or "…" in te:
                        errores.append(f"{q}: traducción «{l}» incompleta (título y texto completos)")
                    elif norm(ti) == norm(tit) or norm(te) == norm(tx):
                        errores.append(f"{q}: la traducción «{l}» quedó igual al español")
            if url in u_ed:
                errores.append(f"{q}: esa noticia ya está en la edición")
            n = norm(tit)
            if parecido(n, t_ed):
                errores.append(f"{q}: título casi igual a una noticia de la edición: «{tit}»")
            if url in vistos_u or parecido(n, vistos_t):
                errores.append(f"{q}: repetida en otra lista")
            vistos_u.add(url); vistos_t.append(n)
            for o in x.get("otras_fuentes") or []:
                if not (isinstance(o, dict) and o.get("fuente") and re.match(r"^https?://", str(o.get("url") or ""))):
                    errores.append(f"{q}: «otras_fuentes» debe llevar fuente y url")
    return errores, avisos


def main(a):
    if len(a) >= 2 and a[0] == "candidatos":
        json.dump(candidatos(a[1], a[2] if len(a) > 2 else ""), sys.stdout, ensure_ascii=False, indent=1)
        return 0
    if len(a) >= 2 and a[0] == "validar":
        e, w = validar(a[1], a[2] if len(a) > 2 else "")
        for x in w:
            print("AVISO ", x)
        for x in e:
            print("ERROR ", x)
        print("OK" if not e else f"{len(e)} errores")
        return 1 if e else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
