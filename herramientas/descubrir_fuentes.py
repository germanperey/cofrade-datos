#!/usr/bin/env python3
"""Descubridor diario de fuentes nuevas (regla 731, 31-12-2026).

Germán, 31-12-2026 08:43: «sigue ampliando las fuentes de conocimiento todos los días, como prevención ante bloqueos… cita al menos
dos fuentes por noticia en cada sección»; 09:28: «implementa los puntos 1 y 2 para mejorar y ampliar las fuentes noticiosas».

Hasta hoy las fuentes nuevas llegaban solo cuando un agente las proponía a mano (2 a 4 al día) y el directorio llevaba 5 semanas en
unas 218. Este paso corre cada día en GitHub, antes de la verificación del directorio:
  1. Toma los medios confiables que ya sirven para corroborar noticias (ajustes_dia.MEDIOS_CONOCIDOS) y que aún no tienen ninguna
     fuente en el directorio ni entre las candidatas, más semillas por sección para las secciones flacas (Inmobiliario y Chilenos
     en el mundo primero).
  2. A cada sitio le prueba las direcciones habituales de RSS, con la misma revisión del directorio (robots.txt, RSS válido, notas
     recientes). Nunca se salta un bloqueo.
  3. La primera dirección sana de cada sitio se propone con proponer_fuentes.agregar(origen «descubridor», tope 10 al día).
Un sitio que no dio nada no se vuelve a probar en 21 días (datos/fuentes-descubiertas.json).

  python3 herramientas/descubrir_fuentes.py [--max-sitios 30]
"""
import argparse
import datetime as dt
import json
import os
import sys
from urllib.parse import urlsplit

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
REGISTRO = os.path.join(RAIZ, "datos", "fuentes-descubiertas.json")
ESPERA_DIAS = 21
RUTAS = ("/feed/", "/rss", "/rss.xml", "/feed", "/arc/outboundfeeds/rss/?outputType=xml", "/rss/", "/index.xml", "/atom.xml")

# Secciones flacas primero (31-12: Inmobiliario 2 fuentes sanas, Chilenos en el mundo 6, Perspectivas 7, Emprendimiento 8).
# Cada semilla es solo una pista: si no pasa la revisión, no entra.
SEMILLAS = [
    ("inmobiliario", "www.plataformaurbana.cl", ("/feed/",)),
    ("inmobiliario", "www.archdaily.cl", ("/cl/feed", "/feed")),
    ("inmobiliario", "www.cchc.cl", ("/feed/", "/noticias/feed/")),
    ("inmobiliario", "www.eldinamo.cl", ("/inmobiliario/feed/", "/feed/")),
    ("inmobiliario", "www.biobiochile.cl", ("/especial/inmobiliario/feed/",)),
    ("inmobiliario", "www.idealista.com", ("/news/rss/v2/latest-news.feed",)),
    ("inmobiliario", "www.theurbanist.com", ("/feed/",)),
    ("chilenos-mundo", "www.minrel.gob.cl", ("/rss", "/feed/")),
    ("chilenos-mundo", "www.chile.gob.cl", ("/feed/", "/rss")),
    ("chilenos-mundo", "www.prochile.gob.cl", ("/feed/", "/rss")),
    ("chilenos-mundo", "www.marcachile.cl", ("/feed/",)),
    ("chilenos-mundo", "www.uchile.cl", ("/rss/noticias", "/feed/")),
    ("perspectivas", "www.cepchile.cl", ("/feed/",)),
    ("perspectivas", "www.ciperchile.cl", ("/feed/",)),
    ("perspectivas", "www.elmostrador.cl", ("/opinion/feed/", "/feed/")),
    ("emprendimiento", "www.corfo.cl", ("/feed/", "/rss")),
    ("emprendimiento", "www.endeavor.cl", ("/feed/",)),
    ("emprendimiento", "www.startupchile.org", ("/feed/",)),
    ("emprendimiento", "www.df.cl", ("/rss/emprendimiento", "/feed/")),
]
SECCION_DOMINIO = {   # sección por defecto de un medio general que corrobora noticias
    "df.cl": "economia/chile", "bloomberglinea.com": "economia/mundo", "bloomberg.com": "economia/mundo", "ft.com": "economia/mundo",
    "wsj.com": "economia/mundo", "cnbc.com": "economia/mundo", "forbes.com": "economia/mundo", "expansion.com": "economia/mundo",
    "eleconomista.es": "economia/mundo", "cincodias.elpais.com": "economia/mundo", "elfinanciero.com.mx": "economia/mundo",
    "marca.com": "deportes", "as.com": "deportes", "mundodeportivo.com": "deportes", "espn.com": "deportes",
    "espndeportes.espn.com": "deportes", "olympics.com": "deportes", "nature.com": "ciencia", "science.org": "ciencia",
    "nasa.gov": "astronomia", "esa.int": "astronomia", "aljazeera.com": "conflictos",
}
IDIOMA_DOMINIO = {"reuters.com": "en", "apnews.com": "en", "bbc.com": "en", "bbc.co.uk": "en", "cnn.com": "en", "bloomberg.com": "en",
                  "ft.com": "en", "wsj.com": "en", "nytimes.com": "en", "washingtonpost.com": "en", "theguardian.com": "en",
                  "forbes.com": "en", "cnbc.com": "en", "aljazeera.com": "en", "nature.com": "en", "science.org": "en",
                  "nasa.gov": "en", "esa.int": "en", "olympics.com": "en", "espn.com": "en", "euronews.com": "en",
                  "rfi.fr": "fr", "france24.com": "fr", "dw.com": "en", "theurbanist.com": "en"}


def _base(host):
    h = host.lower().split(":")[0]
    return h[4:] if h.startswith("www.") else h


def _cargar(ruta, defecto):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def sitios_cubiertos(raiz=RAIZ):
    """Sitios (sin www) que ya tienen una fuente en el directorio o entre las candidatas."""
    out = set()
    d = _cargar(os.path.join(raiz, "datos", "fuentes-directorio.json"), {})
    for L in (d.get("secciones") or {}).values():
        out |= {_base(urlsplit(x[1]).hostname or "") for x in L}
    c = _cargar(os.path.join(raiz, "herramientas", "fuentes-candidatas.json"), {})
    out |= {_base(urlsplit(x.get("url", "")).hostname or "") for x in c.get("candidatas") or []}
    return out


def lista_de_hoy(hoy, cubiertos, registro, max_sitios=30):
    """→ [(sección, host, rutas, idioma)] a probar hoy: primero semillas de secciones flacas, después medios confiables."""
    import ajustes_dia
    recientes = {h for h, f in (registro.get("probados") or {}).items()
                 if (hoy - dt.date.fromisoformat(f)).days < ESPERA_DIAS}
    out, vistos = [], set()
    for sec, host, rutas in SEMILLAS:
        clave = f"{sec}|{_base(host)}"
        if clave in recientes or clave in vistos:
            continue
        vistos.add(clave)
        out.append((sec, host, rutas, IDIOMA_DOMINIO.get(_base(host), "es")))
    for dom in sorted(ajustes_dia.MEDIOS_CONOCIDOS):
        if dom in cubiertos or any(c.endswith("." + dom) or dom.endswith("." + c) for c in cubiertos if c):
            continue
        sec = SECCION_DOMINIO.get(dom, "politica/chile" if dom.endswith(".cl") else "politica/mundo")
        clave = f"{sec}|{dom}"
        if clave in recientes or clave in vistos:
            continue
        vistos.add(clave)
        host = dom if dom.count(".") >= 2 and not dom.endswith((".co.uk", ".com.ar", ".com.mx")) else "www." + dom
        out.append((sec, host, RUTAS, IDIOMA_DOMINIO.get(dom, "es")))
    return out[:max_sitios]


def nombre_lindo(host):
    b = _base(host)
    return b[0].upper() + b[1:]


def descubrir(lista, revisar, estado):
    """Prueba cada sitio (para en la primera dirección sana). → (propuestas, probados {clave: resultado})."""
    propuestas, probados = [], {}
    for sec, host, rutas, idioma in lista:
        res = "sin RSS sano"
        for r in rutas:
            url = f"https://{host}{r}"
            c = {"seccion": sec, "fuente": f"{nombre_lindo(host)} (RSS)", "url": url, "tipo": "rss"}
            x = revisar(c, estado)
            if x["estado"] == "robots":
                res = "robots.txt no lo permite"
                break
            if x["estado"] == "sana":
                propuestas.append(dict(c, idioma=idioma, motivo=f"descubierta sola el {dt.date.today().isoformat()}: "
                                                                  f"RSS sano con {x.get('n', 0)} notas"))
                res = "sana"
                break
        probados[f"{sec}|{_base(host)}"] = res
    return propuestas, probados


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--max-sitios", type=int, default=30)
    a = a.parse_args(argv)
    import proponer_fuentes as P
    import verificar_fuentes as V
    hoy = dt.date.today()
    registro = _cargar(REGISTRO, {"probados": {}})
    lista = lista_de_hoy(hoy, sitios_cubiertos(), registro, a.max_sitios)
    propuestas, probados = descubrir(lista, V.revisar, {})
    sumadas, rechazadas = P.agregar(propuestas, origen="descubridor") if propuestas else ([], [])
    registro.setdefault("probados", {}).update({k: hoy.isoformat() for k, v in probados.items() if v != "sana"})
    registro["ultima"] = {"fecha": hoy.isoformat(), "probados": len(lista), "sanas": len(propuestas), "sumadas": len(sumadas)}
    json.dump(registro, open(REGISTRO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"DESCUBRIDOR: {len(lista)} sitios probados, {len(propuestas)} con RSS sano, {len(sumadas)} sumadas a las candidatas")
    for u, m in rechazadas[:10]:
        print(f"  no sumada: {u} · {m}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
