#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Panoramas por ciudad que cambian cada día (regla 377).

Germán, 16-12-2026 13:28: «Tampoco veo una actualización de los "Panoramas" en cada ciudad.... Estos debería cambiar cada 1 o 2 días, para
que las personas vean panoramas variados, con distintas opciones (Pagadas y Gratuitas)... Deberías mostrar 6 opciones de Panoramas por cada
ciudad... y se actualice la información diariamente».

Por qué no cambiaban: la edición trae los mismos 5 panoramas permanentes por ciudad desde el 01-12-2026 (museos, parques, mercados).

Qué hace, en peras y manzanas: cada mañana el guionista de «Panoramas» (Radio Cofradía) investiga conciertos, ferias, teatro, carreras,
exposiciones y festivales de todo Chile y deja cada dato con su fuente oficial y su enlace en datos/radio/AAAA-MM-DD/panoramas.es.json.
Este programa toma los de los últimos 8 días que aún no terminan, los reparte por ciudad, marca si son gratis o de pago, los traduce al
inglés, portugués, francés y alemán con el traductor local gratuito (regla 216) y arma datos/panoramas-ciudades.json. El sitio
(modulos/panoramas.js) muestra 6 por ciudad: los panoramas con fecha primero y, para completar, los permanentes de la edición, que rotan
cada 2 días. Un panorama sin fuente con enlace, sin fecha o ya terminado nunca entra. Si algo falla, queda el archivo anterior.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, "datos", "panoramas-ciudades.json")
TZ = ZoneInfo("America/Santiago")
DIAS_ATRAS = 8

# Las 7 ciudades de la sección 17 de la edición (mismas claves data-k) y cómo se reconocen en el texto del dato
CIUDADES = {
    "santiago": r"\bSantiago\b|Ñuñoa|Providencia|Las Condes|Vitacura|Lo Barnechea|La Reina|Maipú|La Florida|Puente Alto|Recoleta|Independencia|Estación Central|Quinta Normal|San Miguel|Macul|Peñalolén|Pudahuel|Cerrillos|Huechuraba|Estadio Nacional|Parque O'Higgins|Parquemet|Cerro San Cristóbal|Centro GAM|\bGAM\b|La Moneda|Movistar Arena|Claro Arena|Teatro Caupolicán|Parque Bustamante|Plaza de Armas de Santiago|Paseo Bulnes|Mapocho",
    "valparaiso-y-vina-del-mar": r"Valpara[ií]so|Viña del Mar|Vi[ñn]a\b|Reñaca|Con Con|Concón|Quilpué|Villa Alemana",
    "concepcion": r"Concepci[oó]n|Talcahuano|Chiguayante|San Pedro de la Paz|Hualp[eé]n|Penco|Teatro Biob[ií]o",
    "la-serena-y-coquimbo": r"La Serena|Coquimbo",
    "antofagasta": r"Antofagasta",
    "temuco": r"Temuco|Padre Las Casas",
    "puerto-montt": r"Puerto Montt|Puerto Varas|Angelm[oó]",
}
NO_PANORAMA = re.compile(r"^(Pronóstico|Solsticio|Luna llena|Saturno|J[uú]piter|Úrsidas|Gemínidas|Asentamiento|.*fundada el)", re.I)
GRATIS = re.compile(r"\bgratis\b|gratuit|liberad[oa]|sin costo|acceso libre|entrada libre", re.I)
PRECIO = re.compile(r"\$\s?\d{1,3}(?:\.\d{3})+|\$\s?\d{3,}")
PAGO = re.compile(r"precios? en la página|entradas? desde|venta (?:oficial|de entradas)|inscripci[oó]n \$|platea|galería \$", re.I)
TIPOS = [("exposición", r"exposici[oó]n|muestra\b|galer[ií]a|museo"),
         ("feria", r"feria|mercado|\bexpo\b|emprendimiento|artesan"),
         ("teatro y danza", r"teatro|ballet|danza|\bobra\b|función|gala\b|cascanueces|ópera|\bopera\b"),
         ("deporte", r"corrida|trail|running|marat[oó]n|\d+ ?k\b|ciclis|deport"),
         ("cine", r"\bcine\b|película|cortometraje"),
         ("festival", r"festival|carnaval|desfile|caravana"),
         ("concierto", r"concierto|orquesta|sinf[oó]nic|coro\b|gospel|banda|m[uú]sica|recital|villancico"),
         ("familia", r"navidad|navideñ|niñ|familia|infantil")]
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
         "octubre": 10, "noviembre": 11, "diciembre": 12}


def fechas(texto, anio_ref):
    """Todas las fechas del texto (19-12-2026, 21 y 22-12, 18 al 23-12, hasta mayo de 2027) → lista de date."""
    out = []
    for d, m, a in re.findall(r"\b(\d{1,2})-(\d{1,2})(?:-(\d{4}))?\b", texto):
        try:
            out.append(dt.date(int(a) if a else anio_ref, int(m), int(d)))
        except ValueError:
            pass
    for d, m, a in re.findall(r"\b(\d{1,2}) (?:y|al) \d{1,2}-(\d{1,2})(?:-(\d{4}))?", texto):
        try:
            out.append(dt.date(int(a) if a else anio_ref, int(m), int(d)))
        except ValueError:
            pass
    for mes, a in re.findall(r"hasta (?:el \d{1,2} de )?(" + "|".join(MESES) + r")(?: de (\d{4}))?", texto, re.I):
        out.append(dt.date(int(a) if a else anio_ref, MESES[mes.lower()], 28))
    return out


def fechas_desde(texto, anio_ref):
    """Fechas que abren algo («desde el 02-01-2027», «a partir del 3-1»): son comienzos, no términos (regla 612)."""
    out = []
    for d, m, a in re.findall(r"(?:desde|a partir del?)\s+(?:el\s+)?(\d{1,2})-(\d{1,2})(?:-(\d{4}))?\b", texto, re.I):
        try:
            out.append(dt.date(int(a) if a else anio_ref, int(m), int(d)))
        except ValueError:
            pass
    return out


def sin_tramo_vencido(det, anio_ref, hoy):
    """Regla 612: borra del detalle cada tramo (entre «;») que dice «hasta el DD-MM» con una fecha ya pasada; esa cartelera venció."""
    tramos = det.split(";")
    vivos = []
    for x in tramos:
        m = re.search(r"hasta (?:el )?(\d{1,2})-(\d{1,2})(?:-(\d{4}))?\b", x, re.I)
        if m:
            try:
                f = dt.date(int(m.group(3)) if m.group(3) else anio_ref, int(m.group(2)), int(m.group(1)))
            except ValueError:
                f = None
            if f and f < hoy:
                continue
        vivos.append(x)
    if len(vivos) == len(tramos):           # nada vencido: el detalle queda idéntico (no se retraduce)
        return det
    return "; ".join(v.strip() for v in vivos if v.strip())


def ciudad_de(texto):
    for k, rx in CIUDADES.items():
        if re.search(rx, texto):
            return k
    return None


def tipo_de(texto, titulo=""):
    for nombre, rx in TIPOS:                 # primero el título (más fiel al panorama), después el detalle
        if titulo and re.search(rx, titulo, re.I):
            return nombre
    for nombre, rx in TIPOS:
        if re.search(rx, texto, re.I):
            return nombre
    return "evento"


def titulo_y_detalle(texto):
    primera, _, resto = texto.partition(";")
    if len(primera) > 70 and ", " in primera:
        t, _, lugar = primera.partition(", ")
        resto = (lugar + "; " + resto).strip("; ")
    else:
        t = primera
    t = t.strip().strip(".")
    return t[:110], resto.strip().rstrip(".")[:420]


def leer_hechos(hoy):
    hechos = []
    for dia in range(DIAS_ATRAS, -1, -1):
        f = hoy - dt.timedelta(days=dia)
        ruta = os.path.join(RAIZ, "datos", "radio", f.isoformat(), "panoramas.es.json")
        try:
            fx = json.load(open(ruta, encoding="utf-8")).get("f") or []
        except (OSError, ValueError):
            continue
        for x in fx:
            if isinstance(x, list) and len(x) >= 2 and isinstance(x[0], str):
                hechos.append((f, x[0], str(x[1])))
    return hechos


def armar(hoy):
    por, vistos = {k: [] for k in CIUDADES}, {}
    for dia_dato, txt, fuente in leer_hechos(hoy):
        m = re.search(r"https?://\S+", txt)
        if not m or NO_PANORAMA.search(txt):
            continue
        url = m.group(0).rstrip(".,)")
        cuerpo = re.sub(r"\s*https?://\S+", "", txt).strip()
        k = ciudad_de(cuerpo)
        fs = fechas(cuerpo, dia_dato.year)
        if not k or not fs:
            continue
        ini, fin = min(fs), max(fs)
        # Regla 612: «temporada desde el 02-01-2027» es un comienzo, no un término. Si todo lo que termina ya pasó y solo queda un
        # «desde» futuro, el panorama se muestra ese día y no antes (el Planetario salía «hasta el 2 de enero» con su cartelera vencida).
        desde = fechas_desde(cuerpo, dia_dato.year)
        terminos = [x for x in fs if x not in desde]
        if terminos and max(terminos) < hoy and any(x >= hoy for x in desde):
            ini = fin = min(x for x in desde if x >= hoy)
        if fin < hoy:
            continue
        t, det = titulo_y_detalle(cuerpo)
        if len(t) < 6:
            continue
        ft = fechas(t, dia_dato.year)
        if ft and max(ft) < hoy:              # regla 612: un título con fecha pasada («Luna iluminada al 96 % el 25-12») ya no es de hoy
            continue
        det = sin_tramo_vencido(det, dia_dato.year, hoy)
        clave = re.sub(r"[^a-z0-9]", "", t.lower())[:26]
        gratis = bool(GRATIS.search(cuerpo))
        precio = (PRECIO.search(cuerpo) or [None])[0]
        pago = not gratis and bool(precio or PAGO.search(cuerpo))
        item = {"id": clave, "tipo": tipo_de(cuerpo, t), "gratis": gratis, "pago": pago, "precio": precio or "", "inicio": max(ini, hoy).isoformat(),
                "fin": fin.isoformat(), "t": {"es": t}, "d": {"es": det}, "url": url, "fuente": re.sub(r",\s*\d{2}-\d{2}-\d{4}$", "", fuente).strip()[:90],
                "dato": dia_dato.isoformat()}
        previo = vistos.get((k, clave)) or next((x for (kk, c2), x in vistos.items() if kk == k and len(c2) > 8 and len(clave) > 8
                                                  and (c2 in clave or clave in c2) and x["fin"] == item["fin"]), None)
        if previo is not None:       # el mismo panorama en dos días: queda el dato más nuevo
            if previo["dato"] <= item["dato"]:
                por[k][por[k].index(previo)] = item
                # Regla 686: TODAS las llaves que apuntaban al anterior pasan al nuevo. Antes solo se movía vistos[previo["id"]], y si
                # el anterior estaba guardado con otra llave (un reemplazo previo por parecido), esa llave quedaba apuntando a algo que
                # ya no estaba en la lista y .index() reventaba (29-12-2026: «Año Nuevo en Valparaíso», panoramas.yml falló 2 veces).
                for kv in [kv for kv, x in vistos.items() if x is previo] + [(k, previo["id"])]:
                    vistos[kv] = item
            continue
        vistos[(k, clave)] = item
        por[k].append(item)
    for k in por:
        por[k].sort(key=lambda x: (x["inicio"], x["fin"]))
        por[k] = por[k][:10]
    return por


# Regla 688: obras con nombre conocido en cada idioma. El traductor local dejó «Cascanueces 2026» como «"Nipples 2026"» en inglés.
OBRAS = {
    "cascanueces": {"en": "The Nutcracker", "pt": "Quebra-Nozes", "fr": "Casse-Noisette", "de": "Nussknacker"},
    "el lago de los cisnes": {"en": "Swan Lake", "pt": "O Lago dos Cisnes", "fr": "Le Lac des cygnes", "de": "Schwanensee"},
    "la bella durmiente": {"en": "The Sleeping Beauty", "pt": "A Bela Adormecida", "fr": "La Belle au bois dormant", "de": "Dornröschen"},
    "la flauta mágica": {"en": "The Magic Flute", "pt": "A Flauta Mágica", "fr": "La Flûte enchantée", "de": "Die Zauberflöte"},
}
# Palabras groseras o sexuales que nunca deben aparecer en una traducción si el original no las trae.
GROSERO = re.compile(r"\b(nipples?|penis|vagina|boobs?|tits?|fuck\w*|shit|ass(?:hole)?|mamilos?|tetas?|seins?|tétons?|nichons?|"
                     r"brustwarzen?|titten?|scheiße|pornos?|sexo|sex)\b", re.I)


def con_obras(es, l):
    """Pone el nombre conocido de la obra en el idioma `l` antes de pasar el texto al traductor local."""
    for k, v in OBRAS.items():
        if l in v:
            es = re.sub(re.escape(k), v[l], es, flags=re.I)
    return es


def traduccion_sana(es, tr, l=None):
    """16-12-2026: el modelo local español→inglés devolvió basura («mainstremainstre…»). Una traducción entra solo si tiene espacios
    como un texto real, no repite un trozo una y otra vez y su largo se parece al original. Regla 688: tampoco entra si trae una
    palabra grosera que el original no tiene, ni si el original nombra una obra conocida y la traducción no usa su nombre."""
    tr = (tr or "").strip()
    if not tr or tr == es:
        return False
    if GROSERO.search(tr) and not GROSERO.search(es):
        return False
    if l and any(k in es.lower() and v.get(l, "").lower() not in tr.lower() for k, v in OBRAS.items()):
        return False
    if len(tr) > 14 and tr.count(" ") < max(1, es.count(" ") // 3):
        return False
    if re.search(r"(.{2,12}?)\1{3,}", tr):
        return False
    return 0.45 <= len(tr) / max(1, len(es)) <= 2.2


NOMBRE_IDIOMA = {"en": "English", "pt": "Brazilian Portuguese", "fr": "French", "de": "German"}


def gemini_modelo(clave):
    """Regla 484: el primer modelo «flash» de la capa gratis que responde hoy (antes, siempre el más nuevo, que se agota temprano)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ia_gratis
    return ia_gratis.primer_modelo_vivo(clave)


def gemini_traducir(textos, l, clave, modelo):
    import time, urllib.request
    pedido = ("Translate each Spanish string of this JSON array into " + NOMBRE_IDIOMA[l] + ". Keep names of people, venues, "
              "brands, prices, dates, times and numbers exactly as written. Do not add or remove information. Return only a JSON array of "
              "strings with exactly the same length and order.\n" + json.dumps(textos, ensure_ascii=False))
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": pedido}]}], "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}}
    for intento in range(2):
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent", data=json.dumps(cuerpo).encode("utf-8"),
                                         method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                j = json.loads(r.read().decode("utf-8"))
            txt = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            out = json.loads(txt)
            if isinstance(out, list) and len(out) == len(textos):
                return {es: str(tr) for es, tr in zip(textos, out)}
            print(f"  Gemini {l}: respuesta de largo distinto ({len(out) if isinstance(out, list) else '?'} de {len(textos)})")
        except Exception as ex:  # noqa: BLE001
            print(f"  Gemini {l}: {type(ex).__name__} {str(ex)[:120]}")
        time.sleep(25)
    return {}


def traducciones_previas(ruta=SALIDA):
    """Regla 745 (01-01-2027, Agente de Claude): el Auditor de voces quedó en rojo todo el día con «6 frases con la voz del aparato» en
    francés. Causa: cada vuelta de panoramas volvía a traducir TODO y el traductor no devuelve dos veces lo mismo («Ciel» pasó a
    «Cielo», «amanhecer» a «alba»), así que las frases grabadas dejaban de calzar y había que grabar otra vez, sin fin. Ahora, si el
    texto en español no cambió, queda la traducción anterior. Devuelve {idioma: {es: (traducción, era_local)}}."""
    prev = {l: {} for l in NOMBRE_IDIOMA}
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return prev
    for v in (d.get("ciudades") or {}).values():
        for x in v or []:
            for c in ("t", "d"):
                es = (x.get(c) or {}).get("es")
                for l in NOMBRE_IDIOMA:
                    tr = (x.get(c) or {}).get(l)
                    if es and tr and traduccion_sana(es, tr, l):
                        prev[l][es] = (tr, l in (x.get("local") or []))
    return prev


def traducir(por, ruta_previa=SALIDA):
    """Títulos y detalles al en/pt/fr/de: primero con la capa gratuita de Google (GEMINI_API_KEY), y lo que falte con el traductor local
    (Argos). Toda traducción pasa por traduccion_sana(); sin traducción sana, ese panorama no se muestra en ese idioma.
    Regla 745: un texto en español que ya estaba traducido (no por Argos) conserva su traducción, para que la voz grabada siga sirviendo."""
    import time
    textos = sorted({x[c]["es"] for v in por.values() for x in v for c in ("t", "d") if x[c].get("es")})
    previas = traducciones_previas(ruta_previa)
    hechos = {l: {es: previas[l][es][0] for es in textos if es in previas[l] and not previas[l][es][1]} for l in NOMBRE_IDIOMA}
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    modelo = gemini_modelo(clave) if clave and any(len(hechos[l]) < len(textos) for l in NOMBRE_IDIOMA) else None
    if modelo:
        print(f"Panoramas: traducción con {modelo}")
        for n, l in enumerate(NOMBRE_IDIOMA):
            nuevos = [t for t in textos if t not in hechos[l]]
            if not nuevos:
                continue
            if n:
                time.sleep(22)              # la capa gratis permite pocos pedidos por minuto
            hechos[l].update({es: tr for es, tr in gemini_traducir(nuevos, l, clave, modelo).items() if traduccion_sana(es, tr, l)})
    local = {l: set() for l in NOMBRE_IDIOMA}   # regla 588: lo que tradujo Argos (traduce nombres propios) queda marcado
    for l in NOMBRE_IDIOMA:                     # regla 745: antes que una traducción local nueva, la local anterior (misma voz grabada)
        for es in textos:
            if es not in hechos[l] and es in previas[l]:
                hechos[l][es] = previas[l][es][0]
                local[l].add(es)
    faltan = {l: [t for t in textos if t not in hechos[l]] for l in NOMBRE_IDIOMA}
    if any(faltan.values()):
        try:
            sys.path.insert(0, AQUI)
            import traductor_local as TL
            TL.PARES.setdefault("en", [("es", "en")])
            if TL.instalar(tuple(l for l in faltan if faltan[l])):
                for l, lista in faltan.items():
                    if lista:
                        previa = {con_obras(es, l): es for es in lista}
                        for mod, tr in TL.traducir(list(previa), l, limite_s=300).items():
                            es = previa[mod]
                            if traduccion_sana(es, tr, l):
                                hechos[l][es] = tr
                                local[l].add(es)
        except Exception as ex:  # noqa: BLE001
            print(f"::warning::Panoramas: traductor local no disponible ({type(ex).__name__})")
    for l in NOMBRE_IDIOMA:
        for v in por.values():
            for x in v:
                for c in ("t", "d"):
                    es = x[c].get("es")
                    if es in hechos[l]:
                        x[c][l] = hechos[l][es].strip()
                    if es in local[l] and l not in x.setdefault("local", []):
                        x["local"].append(l)
        print(f"Panoramas: {len(hechos[l])} de {len(textos)} textos al {l}")


def main():
    hoy = dt.datetime.now(TZ).date()
    por = armar(hoy)
    total = sum(len(v) for v in por.values())
    if not total:
        print("::warning::Panoramas: no se encontró ningún panorama con fecha vigente; queda el archivo anterior")
        return 0
    if "--sin-traducir" not in sys.argv:
        traducir(por)
    datos = {"_nota": "Panoramas con fecha por ciudad para la sección 17 de Cofrade News (regla 377). Los arma herramientas/panoramas_ciudades.py "
                      "con los datos verificados que el guionista de «Panoramas» deja cada mañana en datos/radio. No editar a mano.",
             "actualizado": dt.datetime.now(TZ).isoformat(timespec="minutes"), "fecha": hoy.isoformat(), "ciudades": por}
    tmp = SALIDA + ".tmp"
    json.dump(datos, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)
    print("Panoramas por ciudad: " + ", ".join(f"{k} {len(v)}" for k, v in por.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
