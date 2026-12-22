#!/usr/bin/env python3
"""Archivo de Ciencia y Astronomía (regla 513, 22-12-2026, Germán 01:33: «Aquí solo aparecen las publicaciones del día 20 y 21 de
diciembre, pero faltan las publicaciones de los días anteriores»).

La Skill arma «Hoy y las ediciones anteriores» con un archivo que guarda en Drive; cuando ese archivo no viaja, la edición sale con 1 o
ningún día anterior. Este robot lee las ediciones ya publicadas de los últimos 21 días (www.cofrad.es/edicion/AAAA-MM-DD?cg=todo), toma
las fichas que cada día mostró como «Hoy» en «19. Avances en Ciencia y Biología Humana» y en Astronomía, y las deja en
datos/ciencia-archivo.json. El sitio (sitio/modulos/ciencia_archivo.js) suma a la edición los días que le falten.
Cada día se lee una sola vez (más el de ayer, que puede haber cambiado). Ninguna ficha se repite: queda en el primer día que salió.
"""
import datetime as dt, json, os, re, sys, time
import requests

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SALIDA = os.path.join(RAIZ, "datos", "ciencia-archivo.json")
DIAS = 21
SECCIONES = ("ciencia", "astronomia")
UA = {"User-Agent": "Mozilla/5.0 (compatible; CofradeNewsArchivo/1.0; +https://www.cofrad.es)"}


def hoy_chile():
    return (dt.datetime.utcnow() - dt.timedelta(hours=3)).date()


def seccion(html, sec):
    i = html.find(f'<section class="sec ca-sec" id="{sec}"')
    if i < 0:
        return ""
    j = html.find("<section", i + 10)
    k = html.find("</section>", i)
    fin = min(x for x in (j, k) if x > 0) if (j > 0 or k > 0) else len(html)
    s = html[i:fin]
    w = s.find('<div class="ca-pagina activa" data-p="0">')
    if w >= 0:   # solo lo que ese día mostró como «Hoy»
        e = s.find('<div class="ca-pagina" data-p="1"', w)
        s = s[w:e if e > 0 else len(s)]
    return s


def fichas(s):
    out = []
    for m in re.finditer(r'<article class="ca-nota".*?</article>', s, re.S):
        a = m.group(0)
        u = re.search(r'<a href="(https?://[^"]+)"[^>]*>Leer la fuente', a)
        if u:
            out.append({"url": u.group(1), "html": a})
    return out


def main():
    hoy = hoy_chile()
    try:
        arch = json.load(open(SALIDA, encoding="utf-8"))
    except (OSError, ValueError):
        arch = {"dias": {}}
    dias = arch.get("dias") or {}
    leidos = 0
    for n in range(1, DIAS + 1):
        f = (hoy - dt.timedelta(days=n)).isoformat()
        if f in dias and n > 1:
            continue
        try:
            r = requests.get(f"https://www.cofrad.es/edicion/{f}", params={"cg": "todo"}, headers=UA, timeout=90)
        except requests.RequestException as ex:
            print(f, "no se pudo leer:", ex)
            continue
        if r.status_code != 200 or 'class="sec ca-sec"' not in r.text:
            print(f, "sin edición o sin la sección", r.status_code)
            continue
        dias[f] = {sec: fichas(seccion(r.text, sec)) for sec in SECCIONES}
        leidos += 1
        print(f, {k: len(v) for k, v in dias[f].items()})
        time.sleep(1)
    limite = (hoy - dt.timedelta(days=DIAS)).isoformat()
    dias = {f: v for f, v in dias.items() if f >= limite}
    vistos = set()   # una ficha queda en el primer día que salió
    for f in sorted(dias):
        for sec in SECCIONES:
            L = []
            for x in dias[f].get(sec) or []:
                if x["url"] not in vistos:
                    vistos.add(x["url"])
                    L.append(x)
            dias[f][sec] = L
    json.dump({"generado": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "dias": dict(sorted(dias.items(), reverse=True))},
              open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"ARCHIVO DE CIENCIA: {len(dias)} días ({leidos} leídos ahora) · " +
          " · ".join(f"{sec} {sum(len(v.get(sec) or []) for v in dias.values())}" for sec in SECCIONES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
