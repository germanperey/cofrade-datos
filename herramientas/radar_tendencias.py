#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Radar de tendencias para el Panel de Control (10-12-2026, Germán: «Tu radar de tendencias: compara publicaciones de tu nicho,
detecta temas que se repiten y guarda ideas para tu próximo post»; aprobó las 6 ideas del Panel).

Junta tres señales, todas gratuitas, y deja datos/radar-tendencias.json (lo lee /panel, sin cálculo pesado en el sitio):
  1. Lo que Chile busca hoy en Google: feed RSS público de Google Trends para Chile (el que la propia página ofrece como «Feed RSS»),
     solo si su robots.txt lo permite.
  2. Lo que repiten hoy los medios: temas (nombres propios y palabras clave) que aparecen en más medios distintos en datos/titulares.json.
  3. Lo que publicó Cofrade News los últimos 7 días: datos/busqueda.json (archivo de las ediciones).
Cruza 1 y 2 contra 3: «temas que los medios repiten hoy y el diario casi no cubrió» = oportunidades. Nunca sugiere crónica policial
(regla 174) ni temas de Allende o Pinochet (regla 169).

Uso: python3 herramientas/radar_tendencias.py [--datos datos] [--sin-red]
"""
import argparse
import collections
import datetime as dt
import html
import json
import os
import re
import sys
import unicodedata
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
import zoneinfo

UA = "CofradeNews/1.0 (+https://www.cofrad.es; radar de tendencias)"
TRENDS = "https://trends.google.com/trending/rss?geo=CL"
VETO = re.compile(r"\b(asesinad|homicid|crimen|delincuen|carabiner|pdi\b|detenid|robo|asalt|balacer|baleado|disparo|narco|fiscal[ií]a|"
                  r"formalizad|prisi[oó]n preventiva|v[ií]ctima|muert[oa]s? en|femicid|violaci|estaf|fraude|imputad|condenad|secuestr|allende|pinochet)", re.I)
VACIAS = set("""a al algo algun alguna algunas alguno algunos ante antes aqui asi aun bajo bien cada casi como con contra cual cuales cuando
de del desde donde dos durante el ella ellas ellos en entre era es esa esas ese eso esos esta estan estas este esto estos fue fueron ha
han hasta hay la las le les lo los mas me mientras muy ni no nos o otra otras otro otros para pero poco por porque que quien se sea segun
ser si sin sobre son su sus tambien tanto te tras tu un una uno unos y ya the of and to in for on with at by from is are new nuevo nueva
nuevos nuevas hoy ayer manana dia dias ano anos mes semana chile chileno chilena chilenos pais gobierno millones mil tras luego segun
dice dijo afirma asegura anuncia anuncio revisa conoce sera seran puede podria cerca mayor menor primer primera ultimo ultima""".split())


# Nombres propios que no son un tema por sí solos (meses, días, cargos, palabras de titular)
GENERICOS = set("""enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre lunes martes miercoles jueves
viernes sabado domingo gobierno presidente presidenta estado ministro ministra ministerio congreso senado camara corte tribunal banco
the a an this that what how why who when new our your their his her its we you they after before about from over under more most
rss video fotos foto en vivo minuto a minuto exclusivo opinion editorial entrevista columna earth gold american world people global
north south east west international national""".split())
# Mismo tema en inglés y en español (los medios en inglés no deben contar como «no cubierto»)
ALIAS = {"russia": "rusia", "ukraine": "ucrania", "brazil": "brasil", "mexico": "mexico", "germany": "alemania", "france": "francia",
         "spain": "espana", "japan": "japon", "united states": "estados unidos", "us": "estados unidos", "iran": "iran", "israel": "israel",
         "gaza": "gaza", "europe": "europa", "european union": "union europea", "venezuela": "venezuela", "peru": "peru", "pope": "papa"}
GENERICOS_INICIO = {"el", "la", "los", "las", "un", "una", "the", "a", "an", "y", "and"}


def sin_tilde(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


COMUNES = set()   # palabras que aparecen en minúscula en algún titular: si empiezan una frase, no son un nombre propio


def terminos(titulo):
    """Nombres propios: secuencias con mayúscula. La primera palabra del titular cuenta solo si no es una palabra común
    (por ejemplo «Netflix anuncia…» sí; «Crece la incertidumbre…» no)."""
    t = html.unescape(titulo or "")
    out = set()
    palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*", t)
    i = 0
    while i < len(palabras):
        if palabras[i][0].isupper() and sin_tilde(palabras[i]) not in VACIAS and (i > 0 or sin_tilde(palabras[i]) not in COMUNES):
            j = i
            while j + 1 < len(palabras) and (palabras[j + 1][0].isupper() or sin_tilde(palabras[j + 1]) in ("de", "del", "la", "los")) and j - i < 3:
                j += 1
            while j > i and sin_tilde(palabras[j]) in ("de", "del", "la", "los"):
                j -= 1
            trozo = palabras[i:j + 1]
            while len(trozo) > 1 and sin_tilde(trozo[0]) in GENERICOS:   # «Presidente Kast» → «Kast»
                trozo = trozo[1:]
            frase = " ".join(trozo)
            if len(frase) >= 4:
                out.add(frase)
            i = j + 1
            continue
        i += 1
    return {x for x in out if sin_tilde(x) not in GENERICOS and not sin_tilde(x).split()[0] in GENERICOS_INICIO}


def clave(t):
    k = sin_tilde(t)
    return ALIAS.get(k, k)


def google_trends(sin_red=False):
    if sin_red:
        return [], "sin red"
    try:
        rp = urllib.robotparser.RobotFileParser("https://trends.google.com/robots.txt")
        rp.read()
        if not rp.can_fetch(UA, TRENDS):
            return [], "robots.txt no lo permite"
        req = urllib.request.Request(TRENDS, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            raiz = ET.fromstring(r.read())
    except Exception as e:   # noqa: BLE001
        return [], f"no respondió ({type(e).__name__})"
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in raiz.iter("item"):
        tit = (it.findtext("title") or "").strip()
        if not tit:
            continue
        trafico = ""
        for hijo in it:
            if hijo.tag.endswith("approx_traffic"):
                trafico = (hijo.text or "").strip()
        noticias = [(n.findtext("{%s}news_item_title" % ns["ht"]) or "").strip() for n in it if n.tag.endswith("news_item")]
        out.append({"tema": tit, "trafico": trafico, "noticia": next((x for x in noticias if x), ""), "veto": bool(VETO.search(tit + " " + " ".join(noticias)))})
    return out[:30], "ok"


def trafico_num(t):
    m = re.match(r"([\d.,]+)\s*([KkMm]?)", t or "")
    if not m:
        return 0
    n = float(m.group(1).replace(".", "").replace(",", "."))
    return int(n * (1000 if m.group(2).lower() == "k" else 1_000_000 if m.group(2).lower() == "m" else 1))


def principal(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="datos")
    ap.add_argument("--sin-red", action="store_true")
    a = ap.parse_args(argv)
    hoy = dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).date()
    try:
        tit = json.load(open(os.path.join(a.datos, "titulares.json"), encoding="utf-8"))
    except (OSError, ValueError):
        tit = {"secciones": {}}
    try:
        bus = json.load(open(os.path.join(a.datos, "busqueda.json"), encoding="utf-8"))
    except (OSError, ValueError):
        bus = {"campos": [], "filas": []}
    for sec in (tit.get("secciones") or {}).values():   # vocabulario común (palabras vistas en minúscula)
        for n in sec.get("notas") or []:
            COMUNES.update(sin_tilde(p) for p in re.findall(r"\b[a-záéíóúüñ][\wáéíóúüñ]+", html.unescape(n.get("titulo") or "")))
    for f in bus.get("filas") or []:
        if len(f) > 2:
            COMUNES.update(sin_tilde(p) for p in re.findall(r"\b[a-záéíóúüñ][\wáéíóúüñ]+", str(f[2])))
    # 2. medios de hoy: cuántos medios distintos repiten cada tema
    medios = collections.defaultdict(set)
    ejemplo = {}
    for sec in (tit.get("secciones") or {}).values():
        for n in sec.get("notas") or []:
            m = re.sub(r"\s*\([^)]*\)", "", str(n.get("fuente") or "").split(" · ")[0]).strip()
            if not m or VETO.search(n.get("titulo") or ""):
                continue
            for t in terminos(n.get("titulo")):
                medios[clave(t)].add(m)
                ejemplo.setdefault(clave(t), (t, n.get("titulo"), n.get("url")))
    # 3. lo que publicó Cofrade News en 7 días
    campos = bus.get("campos") or []
    ix = {c: i for i, c in enumerate(campos)}
    desde = (hoy - dt.timedelta(days=7)).isoformat()
    nuestro = collections.Counter()
    secciones = collections.Counter()
    for f in bus.get("filas") or []:
        try:
            fecha, seccion, titulo = f[ix["fecha"]], f[ix["seccion"]], f[ix["titulo"]]
        except (KeyError, IndexError):
            continue
        if fecha < desde:
            continue
        secciones[seccion] += 1
        for t in terminos(titulo):
            nuestro[clave(t)] += 1
    repetidos = sorted(((k, len(v)) for k, v in medios.items() if len(v) >= 3 and len(k) >= 4), key=lambda x: -x[1])[:25]
    nombre = lambda k: ({v: v for v in ALIAS.values()}.get(k, "").title() if sin_tilde(ejemplo[k][0]) in ALIAS else ejemplo[k][0])   # «Russia» → «Rusia»
    temas_medios = [{"tema": nombre(k), "medios": n, "cofrade_7d": nuestro.get(k, 0), "ejemplo": ejemplo[k][1], "url": ejemplo[k][2]} for k, n in repetidos]
    oportunidades = [x for x in temas_medios if x["cofrade_7d"] == 0][:10]
    # 1. Google Trends
    gt, gt_estado = google_trends(a.sin_red)
    for g in gt:
        g["cofrade_7d"] = sum(nuestro.get(clave(t), 0) for t in terminos(" x " + g["tema"].title())) if g["tema"] else 0
    sugerencias = []
    for g in sorted([g for g in gt if not g["veto"]], key=lambda g: -trafico_num(g["trafico"]))[:8]:
        if g["cofrade_7d"] == 0:
            sugerencias.append(f"Chile busca «{g['tema']}» ({g['trafico']} búsquedas) y el diario no lo trató en 7 días")
    for o in oportunidades[:5]:
        sugerencias.append(f"{o['medios']} medios repiten hoy «{o['tema']}» y el diario no lo trató en 7 días")
    salida = {"generado": dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).isoformat(timespec="minutes"),
              "google": {"estado": gt_estado, "fuente": "Google Trends, búsquedas en tendencia en Chile (feed RSS público)", "temas": gt},
              "medios": {"fuente": "Titulares leídos esta mañana (datos/titulares.json)", "temas": temas_medios},
              "cofrade_secciones_7d": secciones.most_common(),
              "sugerencias": sugerencias[:10]}
    with open(os.path.join(a.datos, "radar-tendencias.json"), "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False, indent=1)
    print(f"Radar: Google {gt_estado} ({len(gt)} temas) · {len(temas_medios)} temas repetidos en medios · {len(sugerencias)} sugerencias")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
