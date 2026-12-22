#!/usr/bin/env python3
"""Memoria de ediciones de Cofrade News (regla 458, 20-12-2026).

Germán, 14:29: «en paralelo a tener todos esos respaldos que son para los lectores [...] tú hicieras siempre un backup de todo en
formato Markdown [...] para que tengas una memoria RAG que te permita procesar la información de forma más rápida cuando haces, por
ejemplo, los podcasts [...] una noticia que se viene arrastrando hace mucho tiempo [...] gastando la menor cantidad de recursos,
optimizando el uso de los tokens [...] se deberá actualizar diariamente con la nueva edición del día, sumado a toda la información
que contiene hacia atrás, desde la primera edición».

Qué hace (gratis, sin servicios de pago ni cupos del sitio):
  1. Cada edición (la completa si existe; si no, la liviana) pasa a Markdown limpio: solo las noticias y textos de cada sección, con
     sus enlaces a la fuente. Se quitan tablas de votaciones, vuelos, horóscopo y lo que no es noticia. Queda como archivo
     Cofrade-News-AAAA-MM-DD.md en el «release» memoria (no engorda el repositorio).
  2. Cada Markdown se parte en trozos con su fecha y sección, y se guarda en memoria.sqlite con dos buscadores: por palabras
     (SQLite FTS5, sin acentos) y por significado (vectores de un modelo multilingüe pequeño que corre en GitHub, sin costo).
  3. «buscar» mezcla los dos (Reciprocal Rank Fusion) y devuelve los trozos más útiles, cortos, con fecha, sección y fuente.

Uso:
  python3 herramientas/memoria.py construir [--todas]                  # GitHub, cada día (memoria.yml)
  python3 herramientas/memoria.py buscar "pensión garantizada" [--k 8] [--desde AAAA-MM-DD] [--hasta AAAA-MM-DD] [--seccion economia]
  python3 herramientas/memoria.py contexto "titular de hoy" --antes AAAA-MM-DD   # lo que ya se publicó antes sobre ese tema
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
RELEASE = "memoria"
INDICE = os.environ.get("MEMORIA_INDICE", "/tmp/memoria/memoria.sqlite")
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
OMITIR = {"vuelos", "horoscopo", "sismos", "onomastico", "feriados"}   # datos del día sin valor de memoria
QUITAR_TAGS = ["script", "style", "svg", "noscript", "template", "canvas", "img", "picture", "video", "audio", "iframe", "form",
               "button", "nav", "link", "meta", "table", "select", "input"]
QUITAR_CSS = '[id^="cgDet"],[id^="leyDet"],#gobiernos,[hidden],[aria-hidden="true"]'
TOPE = 1400   # letras por trozo


def run(*a, binario=False):
    return subprocess.run(list(a), capture_output=True, text=not binario, timeout=600)


# ---------- 1. HTML → Markdown ----------
def a_markdown(html_txt, fecha):
    from bs4 import BeautifulSoup
    from markdownify import markdownify as md
    d = BeautifulSoup(html_txt, "lxml")
    for t in d(QUITAR_TAGS):
        t.decompose()
    for t in d.select(QUITAR_CSS):
        t.decompose()
    partes = [f"# Cofrade News · {fecha}\n"]
    if not d.select("section[id]"):   # ediciones livianas antiguas: sin secciones con id, se parten por sus títulos h2
        raiz = d.select_one("main") or d.body or d
        m = md(str(raiz), heading_style="ATX", strip=["span"])
        for bloque in re.split(r"\n(?=## )", m):
            tit = (re.match(r"## +(.*)", bloque) or [None, "portada"])[1]
            sid = re.sub(r"[^a-z]+", "-", _sin(re.sub(r"^\d+\.\s*", "", tit).lower())).strip("-")[:30] or "portada"
            if re.search(r"vuelo|sismo|horoscopo|onomastico|feriado|estrecho|marea", sid):
                continue
            b = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+\n", "\n", bloque)).strip()
            if len(b) > 80:
                partes.append(f"<!-- seccion:{sid} -->\n{b}\n")
        return "\n".join(partes)
    for s in d.select("section[id]"):
        sid = s.get("id")
        if sid in OMITIR:
            continue
        m = md(str(s), heading_style="ATX", strip=["span"])
        m = re.sub(r"[ \t]+\n", "\n", m)
        m = re.sub(r"\n{3,}", "\n\n", m).strip()
        if len(m) > 80:
            partes.append(f"<!-- seccion:{sid} -->\n{m}\n")
    return "\n".join(partes)


def _sin(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def trozos(md_txt, fecha):
    """[(seccion, titulo, texto)] en trozos de hasta TOPE letras, sin cortar párrafos."""
    out = []
    for bloque in re.split(r"<!-- seccion:", md_txt)[1:]:
        sid, _, cuerpo = bloque.partition(" -->\n")
        titulo, buf = sid, ""
        for par in re.split(r"\n{2,}", cuerpo):
            par = par.strip()
            if not par:
                continue
            h = re.match(r"^#{1,4}\s+(.*)", par)
            if h:
                if buf:
                    out.append((sid, titulo, buf.strip()))
                    buf = ""
                titulo = h.group(1).strip()[:160]
                continue
            if len(buf) + len(par) > TOPE and buf:
                out.append((sid, titulo, buf.strip()))
                buf = ""
            buf += par + "\n\n"
        if buf.strip():
            out.append((sid, titulo, buf.strip()))
    return [(s, t, x) for s, t, x in out if len(re.sub(r"\(http[^)]*\)", "", x)) >= 60]


# ---------- 2. Índice ----------
def abrir(ruta=None):
    ruta = ruta or INDICE
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    db = sqlite3.connect(ruta)
    db.executescript("""
CREATE TABLE IF NOT EXISTS ediciones (fecha TEXT PRIMARY KEY, fuente TEXT, huella TEXT, trozos INTEGER);
CREATE TABLE IF NOT EXISTS trozos (id INTEGER PRIMARY KEY, fecha TEXT, seccion TEXT, titulo TEXT, texto TEXT, huella TEXT);
CREATE INDEX IF NOT EXISTS trozos_fecha ON trozos(fecha);
CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(titulo, texto, content='trozos', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS vec (huella TEXT PRIMARY KEY, v BLOB);
""")
    return db


_MOD = {}


def vectores(textos):
    """Vectores normalizados (float16) o None si el modelo no está disponible (la búsqueda sigue por palabras)."""
    if not textos:
        return []
    try:
        import numpy as np
        if "m" not in _MOD:
            from fastembed import TextEmbedding
            _MOD["m"] = TextEmbedding(MODELO)
        v = np.array(list(_MOD["m"].embed(textos)), dtype="float32")
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
        return v.astype("float16")
    except Exception as ex:   # noqa: BLE001
        print(f"  (sin vectores: {type(ex).__name__} {str(ex)[:120]})")
        return None


def guardar_edicion(db, fecha, fuente, md_txt):
    hu = hashlib.sha1(md_txt.encode()).hexdigest()[:16]
    prev = db.execute("SELECT huella FROM ediciones WHERE fecha = ?", (fecha,)).fetchone()
    if prev and prev[0] == hu:
        return 0
    viejos = [r[0] for r in db.execute("SELECT id FROM trozos WHERE fecha = ?", (fecha,))]
    for i in viejos:
        r = db.execute("SELECT titulo, texto FROM trozos WHERE id = ?", (i,)).fetchone()
        db.execute("INSERT INTO fts(fts, rowid, titulo, texto) VALUES ('delete', ?, ?, ?)", (i, r[0], r[1]))
    db.execute("DELETE FROM trozos WHERE fecha = ?", (fecha,))
    T = trozos(md_txt, fecha)
    for s, t, x in T:
        h = hashlib.sha1(f"{t}\n{x}".encode()).hexdigest()[:20]
        cur = db.execute("INSERT INTO trozos (fecha, seccion, titulo, texto, huella) VALUES (?, ?, ?, ?, ?)", (fecha, s, t, x, h))
        db.execute("INSERT INTO fts(rowid, titulo, texto) VALUES (?, ?, ?)", (cur.lastrowid, t, x))
    db.execute("INSERT OR REPLACE INTO ediciones (fecha, fuente, huella, trozos) VALUES (?, ?, ?, ?)", (fecha, fuente, hu, len(T)))
    # vectores solo de los trozos nuevos (los repetidos ya tienen su vector)
    falta = db.execute("SELECT DISTINCT t.huella, t.titulo, t.texto FROM trozos t LEFT JOIN vec v ON v.huella = t.huella WHERE t.fecha = ? AND v.huella IS NULL", (fecha,)).fetchall()
    V = vectores([f"{t}. {re.sub(r'[(]http[^)]*[)]', '', x)}"[:2000] for _, t, x in falta])
    if V is not None:
        for (h, _, _), v in zip(falta, V):
            db.execute("INSERT OR REPLACE INTO vec (huella, v) VALUES (?, ?)", (h, v.tobytes()))
    db.commit()
    return len(T)


# ---------- fuentes de cada edición ----------
def fechas_publicadas():
    d = json.load(open(os.path.join(RAIZ, "datos", "ediciones.json"), encoding="utf-8"))
    return sorted({e["f"] for e in (d.get("ediciones") or []) if re.match(r"^\d{4}-\d{2}-\d{2}$", str(e.get("f")))})


def html_de(fecha):
    """(fuente, html) de la edición: completa (rama ediciones o release completas-AAAA-MM) o liviana (carpeta ediciones/)."""
    n = f"Cofrade-News-{fecha}.html"
    r = run("git", "-C", RAIZ, "show", f"origin/ediciones:{n}", binario=True)
    if r.returncode == 0 and r.stdout:
        return "completa", r.stdout.decode("utf-8", "replace")
    tmp = "/tmp/memoria/descargas"
    os.makedirs(tmp, exist_ok=True)
    r = run("gh", "release", "download", f"completas-{fecha[:7]}", "-R", REPO, "-p", n, "-D", tmp, "--clobber")
    if r.returncode == 0 and os.path.exists(os.path.join(tmp, n)):
        return "completa", open(os.path.join(tmp, n), encoding="utf-8", errors="replace").read()
    p = os.path.join(RAIZ, "ediciones", n)
    if os.path.exists(p):
        return "liviana", open(p, encoding="utf-8", errors="replace").read()
    return None, None


def bajar_indice():
    os.makedirs(os.path.dirname(INDICE), exist_ok=True)
    r = run("gh", "release", "download", RELEASE, "-R", REPO, "-p", "memoria.sqlite", "-D", os.path.dirname(INDICE), "--clobber")
    if r.returncode == 0 and os.path.exists(INDICE):
        return True
    # Sesiones de Claude: sin GraphQL; se baja por la API REST (id del archivo del release)
    r = run("gh", "api", f"repos/{REPO}/releases/tags/{RELEASE}", "--jq", '.assets[] | select(.name=="memoria.sqlite") | .id')
    aid = (r.stdout or "").strip()
    if r.returncode != 0 or not aid.isdigit():
        return False
    r = run("gh", "api", "-H", "Accept: application/octet-stream", f"repos/{REPO}/releases/assets/{aid}", binario=True)
    if r.returncode == 0 and r.stdout:
        open(INDICE, "wb").write(r.stdout)
        return True
    return False


def construir(todas=False, subir=True):
    bajar_indice()
    db = abrir()
    hechas = {r[0]: r[1] for r in db.execute("SELECT fecha, fuente FROM ediciones")}
    F = fechas_publicadas()
    recientes = set(F[-3:])   # las de los últimos días se revisan siempre (una edición puede corregirse)
    nuevos_md = []
    for f in F:
        if not todas and f in hechas and f not in recientes and hechas[f] == "completa":
            continue
        fuente, h = html_de(f)
        if not h:
            print(f"  {f}: sin archivo de la edición")
            continue
        if f in hechas and hechas[f] == "completa" and fuente == "liviana":
            continue
        md_txt = a_markdown(h, f)
        n = guardar_edicion(db, f, fuente, md_txt)
        ruta = f"/tmp/memoria/Cofrade-News-{f}.md"
        open(ruta, "w", encoding="utf-8").write(md_txt)
        if n:
            nuevos_md.append(ruta)
        print(f"  {f}: {fuente}, {n} trozos nuevos" if n else f"  {f}: sin cambios")
    db.execute("INSERT INTO fts(fts) VALUES ('optimize')")
    db.commit()
    tot = db.execute("SELECT COUNT(*), COUNT(DISTINCT fecha) FROM trozos").fetchone()
    nv = db.execute("SELECT COUNT(*) FROM vec").fetchone()[0]
    # regla 516: el Centinela exige que ningún trozo quede sin vector (búsqueda por significado completa)
    sv = db.execute("SELECT COUNT(DISTINCT t.huella) FROM trozos t LEFT JOIN vec v ON v.huella = t.huella WHERE v.huella IS NULL").fetchone()[0]
    ult = db.execute("SELECT MAX(fecha) FROM ediciones").fetchone()[0]
    db.close()
    resumen = {"ediciones": tot[1], "trozos": tot[0], "vectores": nv, "sin_vector": sv, "ultima_en_memoria": ult, "md_nuevos": len(nuevos_md), "desde": F[0] if F else None, "hasta": F[-1] if F else None}
    print("MEMORIA", json.dumps(resumen, ensure_ascii=False))
    if subir:
        if run("gh", "release", "view", RELEASE, "-R", REPO).returncode != 0:
            run("gh", "release", "create", RELEASE, "-R", REPO, "--title", "Memoria de ediciones (Markdown e índice)", "--latest=false",
                "--notes", "Cada edición de Cofrade News en Markdown y el índice de búsqueda memoria.sqlite (regla 458). Se actualiza cada día.")
        for i in range(0, len(nuevos_md), 50):
            run("gh", "release", "upload", RELEASE, *nuevos_md[i:i + 50], "-R", REPO, "--clobber")
        run("gh", "release", "upload", RELEASE, INDICE, "-R", REPO, "--clobber")
    return resumen


# ---------- 3. Búsqueda ----------
VACIAS = set("para por con las los del una uno que como sus más mas este esta entre sobre desde hasta hoy ante tras sin pero".split())


def _fts_consulta(q, union="AND"):
    palabras = [w for w in re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]{3,}", q.lower()) if w not in VACIAS]
    return f" {union} ".join(f'"{w}"' for w in palabras[:24])


def buscar(q, k=8, desde=None, hasta=None, seccion=None, antes=None):
    if not os.path.exists(INDICE) and not bajar_indice():
        raise SystemExit("No hay índice: corre «construir» o revisa el release «memoria».")
    db = abrir()
    filtro, args = [], []
    if desde:
        filtro.append("t.fecha >= ?"); args.append(desde)
    if hasta:
        filtro.append("t.fecha <= ?"); args.append(hasta)
    if antes:
        filtro.append("t.fecha < ?"); args.append(antes)
    if seccion:
        filtro.append("t.seccion = ?"); args.append(seccion)
    w = (" AND " + " AND ".join(filtro)) if filtro else ""
    rangos = {}
    vistos = []   # primero todas las palabras (AND); si salen pocas, cualquiera de ellas (OR)
    for union in ("AND", "OR"):
        fq = _fts_consulta(q, union)
        if not fq or len(vistos) >= k:
            break
        for (i,) in db.execute(f"SELECT t.id FROM fts JOIN trozos t ON t.id = fts.rowid WHERE fts MATCH ?{w} ORDER BY bm25(fts, 2.0, 1.0) LIMIT 60", [fq] + args):
            if i not in vistos:
                vistos.append(i)
    for pos, i in enumerate(vistos):
        rangos[i] = rangos.get(i, 0) + 1 / (60 + pos)
    V = vectores([q])
    if V is not None and len(V):
        import numpy as np
        filas = db.execute(f"SELECT t.id, v.v FROM trozos t JOIN vec v ON v.huella = t.huella WHERE 1=1{w}", args).fetchall()
        if filas:
            M = np.frombuffer(b"".join(r[1] for r in filas), dtype="float16").reshape(len(filas), -1).astype("float32")
            s = M @ V[0].astype("float32")
            for pos, j in enumerate(np.argsort(-s)[:60]):
                i = filas[int(j)][0]
                rangos[i] = rangos.get(i, 0) + 1 / (60 + pos)
    out, ya = [], {}
    for i in sorted(rangos, key=lambda i: -rangos[i]):   # la misma noticia repetida en varios días cuenta una vez (con sus fechas)
        f, s, t, x = db.execute("SELECT fecha, seccion, titulo, texto FROM trozos WHERE id = ?", (i,)).fetchone()
        clave = re.sub(r"\W+", " ", (t + " " + x[:160]).lower())
        if clave in ya:
            ya[clave]["fechas"].append(f)
            continue
        ya[clave] = {"fecha": f, "seccion": s, "titulo": t, "texto": x, "fechas": [f]}
        out.append(ya[clave])
        if len(out) >= k:
            break
    for r in out:
        r["fechas"] = sorted(set(r["fechas"]))
        r["fecha"] = r["fechas"][0]
    db.close()
    return out


def imprimir(res, largo=700):
    for r in res:
        x = r["texto"] if len(r["texto"]) <= largo else r["texto"][:largo].rsplit(" ", 1)[0] + " …"
        otras = r.get("fechas") or [r["fecha"]]
        print(f"### {r['fecha']} · {r['seccion']} · {r['titulo']}" + (f" (también {', '.join(otras[1:4])})" if len(otras) > 1 else "") + f"\n{x}\n")
    if not res:
        print("(sin resultados)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["construir", "buscar", "contexto"])
    ap.add_argument("consulta", nargs="?")
    ap.add_argument("--todas", action="store_true")
    ap.add_argument("--sin-subir", action="store_true")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    ap.add_argument("--antes")
    ap.add_argument("--seccion")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.accion == "construir":
        construir(a.todas, not a.sin_subir)
        return 0
    if not a.consulta:
        raise SystemExit("Falta la consulta")
    res = buscar(a.consulta, a.k, a.desde, a.hasta, a.seccion, a.antes if a.accion == "contexto" else None)
    print(json.dumps(res, ensure_ascii=False, indent=1)) if a.json else imprimir(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
