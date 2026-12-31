#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Guardián de idiomas (regla 170, 06-12-2026).

Germán: «las traducciones de Portugués, Francés y Alemán presentan muchos errores, porque traduce parcialmente algunos párrafos y deja
otros en español... Esto además de corregirlo debe ser un tema de revisión permanente por todos los Agentes Auditores y el Centinela».

Qué pasó el 06-12: la memoria viva de pt, fr y de quedó vacía («{}») en la rama «ediciones» y el mapa del día salió con 36 % de las
frases; el resto se veía en español. Este guardián corre solo en GitHub varias veces al día y:
  1. mide la cobertura de cada idioma contra el mapa inglés de la edición (window.__EN, que trae todas las frases traducibles);
  2. rellena lo que falte con los mapas de días anteriores y con la memoria viva y su respaldo (sin IA, por huella cyrb53);
  3. lo que siga faltando lo traduce el sitio (/i18n/resto, Workers AI, que valida las marcas <0>…</0> y {1}); lo que el sitio no
     alcanza por su tope diario lo traduce la tarea «Traductor de respaldo» (regla 214);
  4. si la memoria viva de un idioma se achica a menos del 80 % de su respaldo, la restaura (respaldo + lo nuevo);
  5. deja el informe en datos/salud-idiomas.json, que leen el Vigía, los Auditores y el Centinela.
Sale 0 si los 3 idiomas quedan sobre el 99 %; 1 si no (GitHub avisa por correo).

Uso: python3 herramientas/guardian_idiomas.py --ed <carpeta de la rama ediciones> --respaldo <carpeta de la rama idiomas-respaldo>
     [--fecha AAAA-MM-DD] [--sin-ia]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import time
import urllib.request
import zoneinfo

IDIOMAS = ("pt", "fr", "de")
try:   # regla 216: Plan B gratis (Argos Translate); si no está instalado, el guardián sigue sin él
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import traductor_local as TL
except Exception:  # noqa: BLE001
    TL = None
MINIMO = 0.99
SITIO = "https://www.cofrad.es"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cyrb53(s, seed=0):
    """El mismo hash que usa el diario en el navegador (unidades UTF-16, Math.imul de 32 bits) → base36."""
    def imul(a, b):
        return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF
    h1, h2 = 0xdeadbeef ^ seed, 0x41c6ce57 ^ seed
    b = s.encode("utf-16-le", "surrogatepass")
    for i in range(0, len(b), 2):
        ch = b[i] | (b[i + 1] << 8)
        h1 = imul(h1 ^ ch, 2654435761)
        h2 = imul(h2 ^ ch, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507) ^ imul(h2 ^ (h2 >> 13), 3266489909)
    h2 = imul(h2 ^ (h2 >> 16), 2246822507) ^ imul(h1 ^ (h1 >> 13), 3266489909)
    n = 4294967296 * (2097151 & h2) + (h1 & 0xFFFFFFFF)
    dig, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while True:
        n, r = divmod(n, 36)
        out = dig[r] + out
        if not n:
            return out


def marcas(t):
    return sorted(re.findall(r"</?\d+/?>|\{\d+\}", t or ""))


def podrida(t):
    """Regla 426: traducción rota en bucle («Mainstremainstremainstre…», «mainmainmain…»). El 19-12-2026 el traductor local (Argos)
    devolvió eso en 16 frases de alemán y 11 de francés, y salieron en «Lo que importa hoy». Una palabra repetida 5 veces pegada."""
    v = t[0] if isinstance(t, list) and t else t
    return isinstance(v, str) and bool(re.search(r"(\w{2,25}?)\1{4,}", v))


def valida(es, tr):
    return isinstance(tr, str) and tr.strip() != "" and marcas(es) == marcas(tr) and (not podrida(tr) or podrida(es))


# regla 540 (23-12-2026): las efemérides de Wikipedia dicen «(en la imagen)» y aquí no hay foto. En español la frase se quita en la página;
# en los demás idiomas se quita AQUÍ, en la traducción guardada, para que la página no tenga que tocar el texto traducido (al tocarlo,
# el traductor ya no lo reconocía y la efeméride quedaba en otro idioma al volver al español).
IMG_ES = re.compile(r"\s*\((?:en la (?:imagen|foto|fotograf\u00eda|ilustraci\u00f3n)|a la (?:izquierda|derecha)|en el centro)\)", re.I)
IMG_TR = re.compile(r"\s*\((?:pictured|in the (?:image|picture|photo)|left|right|center|na (?:imagem|foto)|\u00e0 (?:esquerda|direita)|ao centro|"
                    r"sur (?:l'image|la photo)|en photo|\u00e0 (?:gauche|droite)|au centre|ci-contre|im Bild|auf dem (?:Bild|Foto)|links|rechts|Mitte)\)", re.I)


def sin_imagen(es, tr):
    """Si el español habla de una imagen, la traducción pierde su «(pictured)», «(na imagem)», «(en photo)» o «(im Bild)»."""
    return IMG_TR.sub("", tr) if isinstance(tr, str) and IMG_ES.search(es or "") else tr


def leer(ruta, defecto):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def mapa_en(html):
    i = html.find("window.__EN=")
    if i < 0:
        return {}
    try:
        d, _ = json.JSONDecoder().raw_decode(html, i + len("window.__EN="))
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def memoria(*rutas):
    """{español: traducción} uniendo memorias vivas ({es: [tr, fecha]}); la última ruta manda."""
    out = {}
    for r in rutas:
        d = leer(r, {})
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, list) and v and isinstance(v[0], str) and valida(k, v[0]):
                    out[k] = v[0]
    return out


# Regla 724 (31-12-2026, Agente reparador): el último día del mes horoscopo_mes.py adelanta el horóscopo del mes siguiente y mete
# su inglés directo en window.__EN, pero el español de esas frases no está en memoria-viva-en.json. El guardián solo conocía el
# español por esa memoria: 99 frases del horóscopo de enero quedaban «faltan» sin texto, nadie las traducía (ni el sitio, ni el
# traductor local, ni el Traductor de respaldo, porque no llegaban a idiomas-faltan.json) e Idiomas quedaba bajo el 99 %.
# Ahora el español que falta se saca de la propia edición, con la misma clave que arma el botón EN/ES.
_UNIDADES = (re.compile(r"<p\b[^>]*>(.*?)</p>", re.S),
             re.compile(r"<(?:li|h[1-6]|td|th|span|div|a|b|strong|em)\b[^>]*>(.*?)</(?:li|h[1-6]|td|th|span|div|a|b|strong|em)>", re.S),
             re.compile(r"<(?:li|h[1-6]|td|th|span|div)\b[^>]*>([^<>]*(?:<(?!/?(?:li|h[1-6]|td|th|div)\b)[^>]*>[^<>]*)*)</(?:li|h[1-6]|td|th|span|div)>", re.S))


def es_desde_html(html, huellas):
    """{huella: español} para las huellas pedidas, sacadas de las unidades de texto de la edición."""
    huellas = set(huellas)
    if not huellas:
        return {}
    try:
        import limpiar_edicion as LE
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for pat in _UNIDADES:
        for inner in pat.findall(html):
            if len(out) == len(huellas):
                return out
            k = LE.clave(inner).strip()
            for t in (k, LE.plantilla(k)):
                c = cyrb53(t)
                if c in huellas and c not in out:
                    out[c] = t
    return out


MOTIVOS = {}   # 10-12-2026 (regla 177): por qué el sitio no tradujo (HTTP 429 por límite, cupo del día, error), para el informe


def traducir_sitio(textos, l, sitio=SITIO, vueltas=8):
    """Pide al sitio (/i18n/resto) la traducción de `textos`. → {es: tr} (solo las que conservan las marcas)."""
    hecho, pendientes = {}, list(textos)
    for _ in range(vueltas):
        if not pendientes:
            break
        avance = 0
        for i in range(0, len(pendientes), 80):
            lote = pendientes[i:i + 80]
            req = urllib.request.Request(sitio + "/i18n/resto", data=json.dumps({"l": l, "t": lote}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "cofrade-guardian-idiomas/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    j = json.loads(r.read().decode("utf-8"))
            except Exception as ex:  # noqa: BLE001
                motivo = f"HTTP {ex.code}" if hasattr(ex, "code") else type(ex).__name__
                MOTIVOS[motivo] = MOTIVOS.get(motivo, 0) + 1
                print(f"  {l}: el sitio no tradujo un lote ({motivo})")
                time.sleep(5)
                continue
            for es, tr in ((j or {}).get("tr") or {}).items():
                if es in lote and valida(es, tr) and es not in hecho:
                    hecho[es] = tr
                    avance += 1
            time.sleep(2.5)
        pendientes = [t for t in pendientes if t not in hecho]
        if not avance:
            break
    return hecho


# Regla 214 (11-12-2026 07:57, Germán: «Nuevamente los Auditores y el Centinela no están funcionando adecuadamente, porque no se
# anticipan a los errores, y tampoco los reparan oportunamente»). Esa mañana el sitio tradujo 480 frases al portugués y llegó a su tope
# diario (2.000 textos de Workers AI, compartido con los lectores): francés y alemán quedaron en 93 % sin que nada lo reparara hasta la
# noche. (GitHub Models, el primer respaldo que se probó, fue retirado por GitHub el 30-07-2026.) Ahora:
#   1. el orden de los idiomas rota cada día, para que el tope del sitio no deje siempre al mismo idioma al final;
#   2. lo que sigue faltando queda en datos/idiomas-faltan.json; la tarea programada «Traductor de respaldo» (Claude, 2 veces al día)
#      lo traduce y lo sube a datos/idiomas-claude/AAAA-MM-DD.json; este guardián lo importa con la misma validación de marcas.


# Regla 215 (11-12-2026 08:30, Germán: «hay textos que varían extremadamente poco… [gobiernos anteriores, la base de los conflictos,
# las votaciones históricas]… y de lo contrario, tienes que tener un plan B… sacrificar cuáles son las zonas que son menos leídas…
# por ejemplo, en el deporte, que sea lo último en traducirse»). Lo que ya se tradujo una vez nunca se vuelve a pedir (memoria por
# huella: el 11-12 se reusaron 7.152 de 7.662 frases, el 93 %). Lo nuevo de cada día se traduce en orden de importancia: primero la
# portada y las secciones más leídas, al final deportes. Así, si el cupo no alcanza, lo que queda en español es lo menos leído.
# 11-12-2026 10:29 (Germán: «Ojo que el "horoscopo" lo leen bastante las personas, por lo tanto eso no va a la zona de sacrificio o de
# última prioridad, como sí lo es el Deporte»): el horóscopo sube junto a las secciones más leídas; deportes sigue último.
PRIORIDAD = ("(portada)", "economia", "politica", "conflictos", "horoscopo", "emprendimiento", "tecnologia", "indicadores", "ciencia",
             "inmobiliario", "industrias", "clima", "mar", "sismos", "feriados", "efemerides", "naval", "onomastico", "biografia",
             "astronomia", "turismo", "(otro)", "vuelos", "entretenimiento", "deportes")


def secciones_de(textos, html):
    """→ {texto en español: id de la sección donde aparece} según dónde está el texto en la edición."""
    secs = [(m.start(), m.group(1)) for m in re.finditer(r'<section class="sec[^"]*" id="([^"]+)"', html)]
    fin = html.find("<script", secs[-1][0]) if secs else -1
    fin = fin if fin > 0 else len(html)
    out = {}
    for es in textos:
        plano = re.sub(r"</?\d+/?>", "", es)
        partes = sorted((x.strip() for x in re.split(r"\{\d+\}", plano)), key=len, reverse=True)
        i = -1
        for frag in partes[:2]:
            if len(frag) < 6:
                continue
            for cand in (frag[:60], html_escape(frag[:60])):
                i = html.find(cand)
                if 0 <= i < fin:
                    break
            if 0 <= i < fin:
                break
        if i < 0 or i >= fin:
            out[es] = "(otro)"
        elif not secs or i < secs[0][0]:
            out[es] = "(portada)"
        else:
            out[es] = [sid for p0, sid in secs if p0 <= i][-1]
    return out


def html_escape(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def por_prioridad(textos, secc):
    pos = {s: k for k, s in enumerate(PRIORIDAD)}
    return sorted(textos, key=lambda t: pos.get(secc.get(t, "(otro)"), pos["(otro)"]))


def importadas(ruta):
    j = leer(ruta, {}) if ruta else {}
    return j if isinstance(j, dict) else {}


def main(argv=None):
    try:   # regla 440: primero la memoria de errores que le toca
        import memoria_errores
        memoria_errores.imprimir("idiomas")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed", required=True)
    ap.add_argument("--respaldo", required=True)
    ap.add_argument("--fecha", default=dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).date().isoformat())
    ap.add_argument("--sin-ia", action="store_true")
    ap.add_argument("--local", action="store_true", help="regla 216: Plan B gratis con el traductor local (Argos Translate)")
    # 10-12-2026 (regla 177): solo la vuelta estricta (21:40 de Chile, recién renovado el cupo diario de Workers AI) falla y avisa por
    # correo si un idioma queda bajo el 99 %. Las demás vueltas del día dejan una advertencia: si faltó cupo, la estricta lo completa.
    ap.add_argument("--estricto", action="store_true")
    ap.add_argument("--salud", default=os.path.join(RAIZ, "datos", "salud-idiomas.json"))
    ap.add_argument("--importar", default=None, help="traducciones de respaldo {idioma: {español: traducción}} (regla 214)")
    ap.add_argument("--faltan", default=None, help="dónde dejar lo que sigue faltando (regla 214; por defecto, junto a --salud)")
    a = ap.parse_args(argv)
    f = a.fecha
    a.faltan = a.faltan or os.path.join(os.path.dirname(os.path.abspath(a.salud)), "idiomas-faltan.json")
    ruta_html = os.path.join(a.ed, f"Cofrade-News-{f}.html")
    if not os.path.exists(ruta_html):
        # 11-12-2026 (regla 199): de madrugada todavía no está la edición de hoy. Antes no se revisaba nada, y como las vueltas
        # programadas de GitHub llegan con horas de atraso o no llegan, la edición del 10-12 quedó sin revisar (pt/fr/de con 24
        # párrafos en español). Ahora se revisa la edición más reciente que exista, que es la que el lector sigue viendo.
        previas = sorted(x for x in glob.glob(os.path.join(a.ed, "Cofrade-News-????-??-??.html")) if os.path.basename(x)[13:23] < f)
        if not previas:
            print(f"Sin edición de {f} en la rama ediciones todavía: nada que revisar.")
            return 0
        ruta_html = previas[-1]
        f = os.path.basename(ruta_html)[13:23]
        print(f"Aún no está la edición de {a.fecha}: reviso la más reciente, del {f}.")
    html_ed = open(ruta_html, encoding="utf-8", errors="replace").read()
    en = mapa_en(html_ed)
    if not en:
        print("La edición no trae el mapa inglés (window.__EN): no se puede medir.")
        return 1
    universo = set(en)
    os.makedirs(a.respaldo, exist_ok=True)
    es_por_hash = {cyrb53(k): k for k in memoria(os.path.join(a.respaldo, "memoria-viva-en.json"), os.path.join(a.ed, "memoria-viva-en.json"))}
    sin_es = es_desde_html(html_ed, universo - set(es_por_hash))   # regla 724
    if sin_es:
        print(f"  {len(sin_es)} frases sin español en la memoria, sacado de la edición (regla 724)")
        es_por_hash.update(sin_es)
    informe = {"fecha": f, "revisado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "frases": len(universo), "idiomas": {}}
    ok = True
    imp = importadas(a.importar or os.path.join(RAIZ, "datos", "idiomas-claude", f"{f}.json"))
    pendientes_export = {}
    giro = dt.date.fromisoformat(f).toordinal() % len(IDIOMAS)   # regla 214: el orden rota cada día
    for l in IDIOMAS[giro:] + IDIOMAS[:giro]:
        ruta_mapa = os.path.join(a.ed, f"Cofrade-News-{f}-{l}.json")
        arch = leer(ruta_mapa, {})
        arch = arch if isinstance(arch, dict) else {}
        mapa, frases = dict(arch.get("mapa") or {}), dict(arch.get("frases") or {})
        rotas = [h for h, v in mapa.items() if podrida(v)]   # regla 426: lo roto se saca y se vuelve a traducir
        for h in rotas:
            del mapa[h]
        if rotas:
            print(f"  {l}: {len(rotas)} traducciones rotas (en bucle) sacadas del mapa de hoy")
            MOTIVOS[f"{l}: traducciones rotas sacadas"] = len(rotas)
        antes = len(universo & set(mapa))
        # 1) mapas de otros días (más nuevos primero)
        for otro in sorted(glob.glob(os.path.join(a.ed, f"Cofrade-News-*-{l}.json")), reverse=True):
            if otro == ruta_mapa:
                continue
            m = (leer(otro, {}) or {}).get("mapa") or {}
            for h in universo - set(mapa):
                if h in m and not podrida(m[h]):
                    mapa[h] = m[h]
        # 2) memoria viva + respaldo, por huella
        ruta_viva, ruta_resp = os.path.join(a.ed, f"memoria-viva-{l}.json"), os.path.join(a.respaldo, f"memoria-viva-{l}.json")
        mem = memoria(ruta_resp, ruta_viva)
        por_hash = {cyrb53(k): v for k, v in mem.items() if not podrida(v)}
        for h in universo - set(mapa):
            if h in por_hash:
                mapa[h] = por_hash[h]
        rellenadas = len(universo & set(mapa)) - antes
        # regla 216: lo que hoy está con el traductor local (provisional) se vuelve a pedir a los traductores buenos
        viva0 = leer(ruta_viva, {})
        viva0 = viva0 if isinstance(viva0, dict) else {}
        es_hoy = {es_por_hash[h] for h in universo if h in es_por_hash}
        prov = {k for k, v in viva0.items() if isinstance(v, list) and len(v) > 2 and v[2] == "local" and k in es_hoy}
        # 3) lo que siga faltando, con la IA del sitio
        faltan_h = sorted(universo - set(mapa))
        textos = [es_por_hash[h] for h in faltan_h if h in es_por_hash]
        secc = secciones_de(textos + sorted(prov), html_ed) if (textos or prov) else {}
        textos = por_prioridad(textos, secc)   # regla 215: lo más leído primero, deportes al final
        respaldo = {es: tr.strip() for es, tr in (imp.get(l) or {}).items() if (es in textos or es in prov) and valida(es, tr)}   # regla 214
        textos = [t for t in textos if t not in respaldo]
        nuevas = {} if a.sin_ia or not textos else traducir_sitio(textos, l)
        if textos and not nuevas and not a.sin_ia:
            MOTIVOS["el sitio no tradujo (tope diario de Workers AI)"] = MOTIVOS.get("el sitio no tradujo (tope diario de Workers AI)", 0) + 1
        if respaldo:
            print(f"  {l}: {len(respaldo)} frases del traductor de respaldo")
        nuevas.update(respaldo)
        # regla 216 (Plan B gratis): lo que ni el sitio ni el Traductor de respaldo alcanzaron, con el traductor local (Argos)
        locales = {}
        resto = [t for t in textos if t not in nuevas]
        if resto and a.local:
            if TL is not None and TL.instalar((l,)):
                locales = {es: tr for es, tr in TL.traducir(resto, l).items() if valida(es, tr)}
                print(f"  {l}: el traductor local tradujo {len(locales)} de {len(resto)} (provisionales)")
            else:
                MOTIVOS["traductor local no disponible"] = 1
        nuevas.update(locales)
        for es, tr in nuevas.items():
            mapa[cyrb53(es)] = tr
            mem[es] = tr
        cubiertas = len(universo & set(mapa))
        cobertura = cubiertas / len(universo)
        # 4) memoria viva: nunca se achica bajo el 80 % del respaldo
        viva = leer(ruta_viva, {})
        viva = viva if isinstance(viva, dict) else {}
        resp = leer(ruta_resp, {})
        resp = resp if isinstance(resp, dict) else {}
        restaurada = len(viva) < 0.8 * len(resp)
        unida = {**resp, **viva} if restaurada else dict(viva)
        unida = {k: v for k, v in unida.items() if not podrida(v)}   # regla 426
        resp = {k: v for k, v in resp.items() if not podrida(v)}
        for es, tr in nuevas.items():
            unida[es] = [tr, f, "local"] if es in locales else [tr, f]
        for h, tr in mapa.items():   # lo rellenado también queda en la memoria (solo si conocemos el español)
            es = es_por_hash.get(h)
            if es and es not in unida and valida(es, tr):
                unida[es] = [tr, f]
        limpias = 0
        for h, tr in list(mapa.items()):
            t2 = sin_imagen(es_por_hash.get(h), tr)
            if t2 != tr:
                mapa[h] = t2
                limpias += 1
        if cubiertas > antes or nuevas or limpias:
            json.dump({"mapa": mapa, "frases": frases}, open(ruta_mapa, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        if restaurada or nuevas or len(unida) != len(viva):
            json.dump(unida, open(ruta_viva, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        if len(unida) >= 0.8 * len(resp):   # el respaldo solo crece con una memoria sana
            json.dump({**resp, **unida}, open(ruta_resp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        informe["idiomas"][l] = {"cobertura": round(100 * cobertura, 2), "faltan": len(universo) - cubiertas, "rellenadas_sin_ia": rellenadas,
                                 "traducidas_ia": len(nuevas) - len(locales), "memoria": len(unida), "memoria_restaurada": restaurada}
        provisionales = sorted((prov | set(locales)) - set(respaldo))
        if provisionales:   # regla 216: cuántas frases están con el traductor local, a la espera de una traducción mejor
            informe["idiomas"][l]["provisionales"] = len(provisionales)
        print(f"{l.upper()}: {100 * cobertura:.2f} % ({len(universo) - cubiertas} faltan) · rellenadas {rellenadas} · IA {len(nuevas)}"
              + (" · MEMORIA RESTAURADA" if restaurada else ""))
        ok = ok and cobertura >= MINIMO
        quedan = [es_por_hash[h] for h in sorted(universo - set(mapa)) if h in es_por_hash]
        pendientes_export[l] = por_prioridad(quedan, secc) + por_prioridad([t for t in provisionales if t not in quedan], secc)
        if quedan:   # regla 215: dónde quedó el español, para el Panel
            cuenta = {}
            for t in quedan:
                cuenta[secc.get(t, "(otro)")] = cuenta.get(secc.get(t, "(otro)"), 0) + 1
            informe["idiomas"][l]["faltan_por_seccion"] = dict(sorted(cuenta.items(), key=lambda x: -x[1]))
    # el respaldo del inglés también (sirve para saber el español de cada huella)
    en_viva = leer(os.path.join(a.ed, "memoria-viva-en.json"), {})
    en_resp = leer(os.path.join(a.respaldo, "memoria-viva-en.json"), {})
    if isinstance(en_viva, dict) and isinstance(en_resp, dict) and len(en_viva) >= 0.8 * len(en_resp):
        json.dump({**en_resp, **en_viva}, open(os.path.join(a.respaldo, "memoria-viva-en.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    informe["ok"] = ok
    try:   # regla 214: lo que sigue faltando, para el traductor de respaldo (no se reescribe si no cambió)
        pend = {"fecha": f, "faltan": {l: pendientes_export.get(l, []) for l in IDIOMAS}}
        if leer(a.faltan, {}) != pend:
            os.makedirs(os.path.dirname(a.faltan), exist_ok=True)
            json.dump(pend, open(a.faltan, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    except OSError:
        pass
    if not ok:
        sin_ia = all(v.get("traducidas_ia", 0) == 0 for v in informe["idiomas"].values())
        informe["causa"] = ("el sitio no tradujo nada: cupo de Workers AI agotado o límite de pedidos" if sin_ia else "quedaron frases sin traducir")
        if MOTIVOS:
            informe["motivos"] = dict(MOTIVOS)
    previo = leer(a.salud, {})
    if {k: v for k, v in previo.items() if k != "revisado"} != {k: v for k, v in informe.items() if k != "revisado"}:
        json.dump(informe, open(a.salud, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if ok:
        return 0
    if a.estricto:
        return 1
    print(f"::warning::Idiomas bajo el 99 % ({informe.get('causa')}). La vuelta estricta de las 21:40 lo completa con cupo nuevo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
