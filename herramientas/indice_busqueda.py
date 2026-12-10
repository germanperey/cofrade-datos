"""Cofrade News · índice de «Pregúntale a Cofrade News» (regla 180, 10-12-2026).

Germán: «"Pregúntale a Cofrade News" como barra de búsqueda dentro del Índice (y amplía su tamaño vertical)».

Lee el archivo permanente (archivo/noticias/AAAA/AAAA-MM-DD.json) y deja datos/busqueda.json, compacto, para que el navegador
busque en TODAS las ediciones sin gastar servidor ni IA: cada fila es [fecha, sección, título, texto corto, enlace a la fuente, medio].
La respuesta que ve el lector se arma solo con estas noticias (título, fecha, medio y enlace): nunca se inventa una cifra.
Uso: python3 herramientas/indice_busqueda.py [--salida datos/busqueda.json] [--dias 400]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re

SECCIONES = {   # clave del archivo → (nombre que ve el lector, ancla de la sección en la edición)
    "economia": ("Economía", "economia"), "politica": ("Política", "politica"), "emprendimiento": ("Emprendimiento", "emprendimiento"),
    "tecnologia": ("Tecnología", "tecnologia"), "conflictos": ("Conflictos", "conflictos"), "inmobiliario": ("Inmobiliario", "inmobiliario"),
    "ciencia": ("Ciencia", "ciencia"), "astronomia": ("Astronomía", "astronomia"), "deportes": ("Deportes", "deportes"),
    "tres_del_dia": ("Lo que mueve la aguja", ""), "feriados": ("Feriados", "feriados"),
}
TEXTO_MAX = 200


def limpio(t, n=None):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    if n and len(t) > n:
        t = t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return t


def medio_de(n, url):
    m = limpio(n.get("fuente") or n.get("medio") or "", 40)
    if m:
        return m
    h = re.sub(r"^https?://(www\.)?", "", str(url or "")).split("/")[0]
    return h[:40]


def armar(raiz, dias=400, hoy=None):
    hoy = hoy or dt.date.today()
    desde = (hoy - dt.timedelta(days=dias)).isoformat()
    filas, vistos = [], set()
    for ruta in sorted(glob.glob(os.path.join(raiz, "archivo", "noticias", "*", "*.json")), reverse=True):
        fecha = os.path.basename(ruta)[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", fecha) or fecha < desde:
            continue
        try:
            d = json.load(open(ruta, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for clave, lista in (d.get("secciones") or {}).items():
            base, _, sub = clave.partition("/")
            if base not in SECCIONES or not isinstance(lista, list):
                continue
            for n in lista:
                if not isinstance(n, dict):
                    continue
                titulo = limpio(n.get("titulo"), 200)
                url = str(n.get("url") or "")
                url = url if re.match(r"^https?://", url) else ""
                if len(titulo) < 12:
                    continue
                k = re.sub(r"\W+", "", titulo.lower())[:60]   # la misma noticia repetida otro día queda una vez (la más nueva)
                if k in vistos:
                    continue
                vistos.add(k)
                sec = SECCIONES[base][0] + (f" · {limpio(sub, 30)}" if sub and base in ("deportes", "conflictos") else "")
                filas.append([fecha, sec, titulo, limpio(n.get("texto"), TEXTO_MAX), url, medio_de(n, url) if url else ""])
    anclas = {v[0]: v[1] for v in SECCIONES.values()}
    return {"generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "n": len(filas),
            "campos": ["fecha", "seccion", "titulo", "texto", "url", "medio"], "anclas": anclas, "filas": filas}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="datos/busqueda.json")
    ap.add_argument("--dias", type=int, default=400)
    a = ap.parse_args(argv)
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    idx = armar(raiz, a.dias)
    os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
    json.dump(idx, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"BÚSQUEDA: {idx['n']} noticias · {os.path.getsize(a.salida) // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
