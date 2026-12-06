#!/usr/bin/env python3
"""Regla 165 (05-12-2026, Germán: «Primero debes anticiparte a los errores, para evitar que ocurran»). Las imágenes de los banners
(/b/, un año de caché) y la sección de Turismo (?v=) solo se renuevan en los navegadores si se sube su versión (BANNERS_V,
TURISMO_V). Este archivo guarda la huella de cada archivo junto con la versión vigente; pruebas.py falla si un archivo cambió y
la versión no. Uso, DESPUÉS de subir la versión: python3 herramientas/huellas.py"""
import hashlib, json, os, re, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def version(archivo, nombre):
    s = open(os.path.join(RAIZ, archivo), encoding="utf-8").read()
    return re.search(r'const %s = "([^"]+)"' % nombre, s).group(1)


def huella(ruta):
    b = open(ruta, "rb").read()
    if ruta.endswith(".html"):   # los id de los mapas (tmt-<número>) cambian en cada armado sin cambiar el contenido
        b = re.sub(rb"tmt-\d+", b"tmt", b)
    return hashlib.sha256(b).hexdigest()[:16]


GRUPOS = {
    "banners": ("sitio/modulos/banners.js", "BANNERS_V", "sitio/banners", r".*\.webp$"),
    "turismo": ("sitio/worker.src.js", "TURISMO_V", "sitio/turismo", r"^seccion.*\.html$"),
}


def actual(g):
    js, nom, carpeta, rx = GRUPOS[g]
    d = os.path.join(RAIZ, carpeta)
    return {"v": version(js, nom), "huellas": {f: huella(os.path.join(d, f)) for f in sorted(os.listdir(d)) if re.match(rx, f)}}


def revisar():
    """→ lista de problemas (vacía si todo calza)."""
    malos = []
    guardado = json.load(open(os.path.join(RAIZ, "herramientas", "huellas.json"), encoding="utf-8"))
    for g, (js, nom, carpeta, _) in GRUPOS.items():
        a, h = actual(g), guardado.get(g, {})
        cambio = sorted(f for f in a["huellas"] if a["huellas"][f] != h.get("huellas", {}).get(f))
        if cambio and a["v"] == h.get("v"):
            malos.append(f"{g}: cambiaron {', '.join(cambio[:4])} pero {nom} sigue en «{a['v']}»: súbelo en {js} y corre herramientas/huellas.py")
        elif cambio or a["v"] != h.get("v"):
            malos.append(f"{g}: {nom} es «{a['v']}»: corre herramientas/huellas.py para guardar las huellas nuevas")
    return malos


if __name__ == "__main__":
    if "--revisar" in sys.argv:
        m = revisar(); print("\n".join(m) or "huellas al día"); sys.exit(1 if m else 0)
    json.dump({g: actual(g) for g in GRUPOS}, open(os.path.join(RAIZ, "herramientas", "huellas.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("huellas guardadas:", {g: actual(g)["v"] for g in GRUPOS})
