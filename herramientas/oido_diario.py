#!/usr/bin/env python3
"""Oído diario: las voces aprenden a pronunciar solas (regla 459, 20-12-2026).

Germán, 14:35: «generar la forma de crear un aprendizaje de las voces [...] Catalina, Emma, Paloma y Lorenzo, que vayan aprendiendo a
mejorar su pronunciación, a mejorar la acentuación [...] y vayan ampliando también su vocabulario, el diccionario que tienen que manejar de
cómo pronunciar las distintas siglas».

Cada día, gratis, en GitHub:
  1. Junta las palabras difíciles de los guiones del día (Radio Cofradía y Resumen): nombres extranjeros, marcas y siglas que todavía no
     están en ningún diccionario (radio_cofradia.revisar_pronunciacion).
  2. Las hace decir a la voz real (Lorenzo y Paloma, voces gratis de Microsoft) dentro de una frase corta, con el diccionario de hoy.
  3. Un oído automático (Whisper, modelo libre que corre en GitHub) escucha y escribe lo que entendió. Si no reconoce la palabra,
     la voz la dijo mal.
  4. Para cada palabra mal dicha prueba escrituras «como suena» (propuestas por Gemini gratis y por reglas simples), las vuelve a hacer
     decir y escuchar, y se queda con la que el oído reconoce mejor. Solo entra al diccionario si mejora de verdad.
  5. Lo aprendido queda en datos/voz-aprendida.json (lo usan Radio Cofradía, el Resumen y el lector) y la bitácora en
     datos/voz-aprendizaje.json. Lo que no logra resolver queda listado para el guionista y para Germán.

Límite honesto: el oído reconoce errores gruesos (SQM dicho como «SJM», un apellido irreconocible); no juzga acentos finos. Para eso
está el oído de Germán, y sus correcciones siguen mandando (pronuncia.json y pronunciacion-nombres.json pesan más que lo aprendido).

  python3 herramientas/oido_diario.py --fecha AAAA-MM-DD [--max 40]
"""
import argparse
import asyncio
import datetime as dt
import difflib
import glob
import json
import os
import re
import sys
import tempfile
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
APRENDIDA = os.path.join(RAIZ, "datos", "voz-aprendida.json")
BITACORA = os.path.join(RAIZ, "datos", "voz-aprendizaje.json")
# 20-12-2026 22:51, Germán: «las voces del Podcast (Lorenzo, Catalina, Emma y Paloma) se perfeccionen y mejoren diariamente»: el oído prueba
# cada palabra con las 4 voces que leen español (Emma conduce Panoramas en español con su voz multilingüe, regla 418) y vale la peor.
VOCES = ["es-CL-LorenzoNeural", "es-US-PalomaNeural", "es-CL-CatalinaNeural", "en-US-EmmaMultilingualNeural"]
UMBRAL = 0.75        # parecido mínimo entre lo que oye el oído y la palabra escrita para darla por bien dicha
MEJORA = 0.12        # una escritura nueva entra solo si el oído la reconoce al menos esto mejor


def sin_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def clave(t):
    return re.sub(r"[^a-z0-9]", "", sin_tildes(t.lower()))


LETRAS = {"a": "a", "b": "be", "c": "ce", "d": "de", "e": "e", "f": "efe", "g": "ge", "h": "hache", "i": "i", "j": "jota", "k": "ka",
          "l": "ele", "m": "eme", "n": "ene", "o": "o", "p": "pe", "q": "cu", "r": "erre", "s": "ese", "t": "te", "u": "u", "v": "ve",
          "w": "doble ve", "x": "equis", "y": "ye", "z": "zeta"}


def sonido(t):
    """21-12-2026 · Regla 500: cómo SUENA en español lo que está escrito. El oído escribe «Kiros» cuando la voz dijo bien «Quiroz», y
    «Ankut» cuando dijo bien «Ancud»: antes eso contaba como error y las voces no aprendían nada (0 palabras en dos días)."""
    t = clave(t)
    for a, b in [(r"qu(?=[ei])", "k"), (r"c(?=[ei])", "s"), (r"ch", "\x01"), (r"c", "k"), (r"q", "k"), (r"z", "s"), (r"v", "b"),
                 (r"ll", "y"), (r"g(?=[ei])", "j"), (r"w", "u"), (r"x", "ks"), (r"h", ""), (r"\x01", "ch"),
                 (r"d\b", "t"), (r"(.)\1+", r"\1")]:
        t = re.sub(a, b, t)
    return re.sub(r"d$", "t", t)


_U = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece", "catorce",
      "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidos", "veintitres", "veinticuatro",
      "veinticinco", "veintiseis", "veintisiete", "veintiocho", "veintinueve"]
_D = ["", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"]
_C = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos", "seiscientos", "setecientos", "ochocientos", "novecientos"]


def numero_es(n):
    """Regla 728: 7 → «siete», 200 → «doscientos», 2027 → «dos mil veintisiete» (hasta 999.999)."""
    if n < 30:
        return _U[n]
    if n < 100:
        return _D[n // 10] + ("" if n % 10 == 0 else " y " + _U[n % 10])
    if n < 1000:
        return "cien" if n == 100 else _C[n // 100] + ("" if n % 100 == 0 else " " + numero_es(n % 100))
    if n < 1000000:
        m, r = divmod(n, 1000)
        return ("mil" if m == 1 else numero_es(m) + " mil") + ("" if r == 0 else " " + numero_es(r))
    return str(n)


def cifras_en_letras(t):
    """Regla 728 (31-12-2026): el oído escribe «200» o «7» cuando la voz dijo bien «Doscientos» o «Siete»; antes eso contaba como mal
    dicho y ocupaba los cupos de aprendizaje (Doscientos, Siete y Trescientos salían «sin resolver» día tras día)."""
    return re.sub(r"\d{1,3}(?:[.\s]\d{3})+|\d+", lambda m: numero_es(int(re.sub(r"\D", "", m.group(0)))) if len(re.sub(r"\D", "", m.group(0))) <= 6 else m.group(0), t)


def parecido(oido, palabra):
    """0 a 1: qué tanto se parece lo que escribió el oído a la palabra (o a la sigla deletreada). Vale lo mejor entre la letra y el sonido."""
    oido = cifras_en_letras(oido)
    p1 = _parecido(clave(oido), {clave(palabra)} | _deletreo(palabra))
    # por sonido solo vale el calce EXACTO (si no, «Quiroga» pasaría por «Kiros»): corrige falsos errores sin tapar errores reales
    so = sonido(oido)
    p2 = 1.0 if len(clave(palabra)) >= 3 and any(f and f in so for f in {sonido(palabra)} | {sonido(x) for x in _deletreo(palabra)}) else 0.0
    return max(p1, p2)


def _deletreo(palabra):
    return {clave(" ".join(LETRAS.get(c.lower(), c) for c in palabra))} if re.fullmatch(r"[A-ZÑ]{2,6}", palabra) else set()


def _parecido(o, formas):
    formas = {f for f in formas if f}
    mejor = 0.0
    for f in formas:
        if not f:
            continue
        if f in o:
            return 1.0
        # busca la ventana de largo parecido que mejor calza dentro de lo oído
        n = len(f)
        for i in range(0, max(1, len(o) - n + 1)):
            for m in (n - 2, n - 1, n, n + 1, n + 2):
                if m > 0:
                    mejor = max(mejor, difflib.SequenceMatcher(None, o[i:i + m], f).ratio())
    return round(mejor, 3)


def frases_auditor(fecha):
    """Regla 634 (27-12-2026, Germán: «cuando se detectan nuevas palabras que no reconoció el Auditor de voces, se agregan esas palabras al
    vocabulario [...] y luego reparar inmediatamente las voces que presentaron errores»). Las frases en español que el Auditor de voces
    marcó hoy (sin grabar o leídas con otra voz): datos/voz-faltan/AAAA-MM-DD.json y datos/auditor-voces.json."""
    textos = []
    try:
        textos += list(json.load(open(os.path.join(RAIZ, "datos", "voz-faltan", f"{fecha}.json"), encoding="utf-8")).get("es") or [])
    except (OSError, ValueError, AttributeError):
        pass
    try:
        a = json.load(open(os.path.join(RAIZ, "datos", "auditor-voces.json"), encoding="utf-8"))
        if a.get("fecha") == fecha:
            textos += list(((a.get("grabacion") or {}).get("es") or {}).get("sin_grabar") or [])
    except (OSError, ValueError, AttributeError):
        pass
    return [t for t in textos if isinstance(t, str)]


def probadas_hoy(fecha):
    """Palabras que el oído ya probó hoy (bien dichas, aprendidas o sin resolver): no se vuelven a probar en la misma fecha."""
    ya = set()
    for d in bitacora().get("dias") or []:
        if d.get("fecha") == fecha:
            ya |= set(d.get("bien_lista") or []) | {x["palabra"] for x in (d.get("aprendidas") or []) + (d.get("sin_resolver") or [])}
    return ya


def palabras_auditor(fecha, tope=40):
    """Regla 634: palabras difíciles (siglas y nombres sin diccionario) de las frases que marcó el Auditor de voces, que el oído aún no
    sabe ni probó hoy. Estas van primero en el aprendizaje del día."""
    import radio_cofradia as R
    todo = " ".join(frases_auditor(fecha))
    if not todo:
        return []
    ya = set(aprendida().get("es", {})) | set((bitacora().get("descartadas") or {}).keys()) | probadas_hoy(fecha)
    # revisar_pronunciacion también marca palabras castellanas comunes («Destinar», «Dólar»): aquí solo entran siglas sin entrada y nombres
    # con señales claras de otro idioma, para que el oído gaste su tiempo en lo que de verdad puede sonar mal.
    def dificil(w):
        return bool(re.fullmatch(r"[A-ZÑ]{2,5}", w) or re.search(r"w|k|sh|ck|th|ee|oo|ou|gh|['’]", w.lower()) or re.search(r"[a-z][A-Z]", w))
    return [w for w in R.revisar_pronunciacion(todo, "es") if w not in ya and len(w) <= 40 and dificil(w)][:tope]


def palabras_del_dia(fecha, tope=40):
    """Nombres y siglas difíciles de los guiones del día que aún no están en ningún diccionario, de las más repetidas a las menos."""
    import radio_cofradia as R
    textos = []
    for f in glob.glob(os.path.join(RAIZ, "datos", "radio", fecha, "*.es.json")):
        try:
            textos.append(" ".join(R.turno(x)[1] for x in json.load(open(f, encoding="utf-8")).get("g", [])))
        except (OSError, ValueError, KeyError, IndexError):
            continue
    g = os.path.join(RAIZ, "datos", "audio-guion", f"{fecha}.json")
    if os.path.exists(g):
        try:
            textos.append(json.load(open(g, encoding="utf-8")).get("texto", ""))
        except (OSError, ValueError):
            pass
    todo = " ".join(textos)
    ya = set(aprendida().get("es", {})) | set((bitacora().get("descartadas") or {}).keys()) | probadas_hoy(fecha)
    cuenta = {}
    for w in R.revisar_pronunciacion(todo, "es"):
        if w in ya or len(w) > 40:
            continue
        cuenta[w] = len(re.findall(r"(?<!\w)" + re.escape(w) + r"(?!\w)", todo))
    aud = palabras_auditor(fecha, tope)   # regla 634: lo que marcó el Auditor de voces va primero
    # regla 760: luego las que la voz maestra (Gemini) dice claras y la voz del Podcast no
    try:
        import voz_maestra
        aud += [w for w in voz_maestra.para_el_oido() if w not in aud and w not in ya]
    except Exception:   # noqa: BLE001 — sin la voz maestra el oído sigue como antes
        pass
    return (aud + [w for w, _ in sorted(cuenta.items(), key=lambda x: -x[1]) if w not in aud])[:tope]


def aprendida():
    try:
        return json.load(open(APRENDIDA, encoding="utf-8"))
    except (OSError, ValueError):
        return {"_nota": "Regla 459: pronunciaciones que el oído diario aprendió solo. Pesan menos que pronuncia.json y pronunciacion-nombres.json.", "es": {}}


def bitacora():
    try:
        return json.load(open(BITACORA, encoding="utf-8"))
    except (OSError, ValueError):
        return {"dias": [], "descartadas": {}}


# ---------- voz y oído ----------
async def _decir(texto, voz, salida):
    import edge_tts
    await edge_tts.Communicate(texto, voz).save(salida)


def decir(texto, voz, carpeta):
    ruta = os.path.join(carpeta, f"{abs(hash((texto, voz)))}.mp3")
    if not os.path.exists(ruta):
        asyncio.run(_decir(texto, voz, ruta))
    return ruta


_OIDO = {}


def oir(mp3):
    if "m" not in _OIDO:
        from faster_whisper import WhisperModel
        _OIDO["m"] = WhisperModel(os.environ.get("OIDO_MODELO", "small"), device="cpu", compute_type="int8")
    # 20-12-2026: se le entrega el audio ya convertido (16 kHz, mono) para no depender de la librería de audio de faster-whisper
    # (con PyAV nuevo fallaba: «open() got an unexpected keyword argument 'metadata_errors'»).
    import subprocess
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    seg, _ = _OIDO["m"].transcribe(audio, language="es", beam_size=5, vad_filter=False)
    return " ".join(s.text for s in seg).strip()


def probar(palabra, escritura, carpeta):
    """Puntaje de la escritura (cómo se le pide a la voz) según lo que el oído reconoce de la palabra original, peor de las 4 voces."""
    import radio_cofradia as R
    frase = R.pronunciar(f"Hoy hablamos de {escritura}, en las noticias.", "es")
    peor, oidos = 1.0, []
    for v in VOCES:
        o = oir(decir(frase, v, carpeta))
        oidos.append(o)
        peor = min(peor, parecido(o, palabra))
    return peor, oidos


# ---------- escrituras candidatas ----------
def reglas(palabra):
    """Escritura «como suena» por reglas simples del inglés al español (respaldo si Gemini no responde)."""
    t = palabra
    for a, b in [(r"th", "z"), (r"ph", "f"), (r"ck", "k"), (r"ee", "i"), (r"oo", "u"), (r"ea", "i"), (r"ay", "ei"), (r"ai", "ei"),
                 (r"w", "u"), (r"j", "y"), (r"y\b", "i")]:
        t = re.sub(a, b, t, flags=re.I)
    return t if t != palabra else ""


def claves_oido():
    """Regla 500 (Germán: Gemini de pago para las voces, regla 491): primero la llave de pago y, si no está o se agota, la gratuita."""
    out = []
    for n in ("GEMINI_API_KEY_PAGO", "GEMINI_API_KEY"):
        v = os.environ.get(n, "").strip()
        if v and v not in out:
            out.append(v)
    return out


def gemini_escrituras(palabras):
    if not palabras:
        return {}
    for clave_api in claves_oido():
        out = _gemini_escrituras(palabras, clave_api)
        if out:
            return out
    return {}


def _gemini_escrituras(palabras, clave_api):
    try:
        import urllib.request
        from auditor_cierre import modelos_gemini, json_de
        pedido = ("Eres fonetista. Para cada nombre o sigla, escribe cómo debe escribirse en español de Chile para que una voz sintética "
                  "en español lo pronuncie como se dice en su idioma de origen (ej.: «Cochrane» → «Cócran», «Nvidia» → «Envidia», "
                  "«Lynch» → «Linch»). Marca la sílaba tónica con tilde si hace falta. Las siglas que se leen como palabra, escríbelas como "
                  "palabra (ej. «UNESCO» → «Unesco»); las que se deletrean, con las letras separadas por espacios en español. Devuelve solo "
                  "JSON {\"nombre\": [\"opción 1\", \"opción 2\"]} con dos opciones por nombre.\n" + json.dumps(palabras, ensure_ascii=False))
        for modelo in modelos_gemini(clave_api)[:3]:
            cuerpo = {"contents": [{"parts": [{"text": pedido}]}], "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                             data=json.dumps(cuerpo).encode(), method="POST",
                                             headers={"x-goog-api-key": clave_api, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    j = json.loads(r.read().decode())
                out = json_de(j["candidates"][0]["content"]["parts"][0]["text"])
                if isinstance(out, dict):
                    return {k: [str(x) for x in (v if isinstance(v, list) else [v])][:3] for k, v in out.items()}
            except Exception as ex:   # noqa: BLE001
                print(f"  Gemini {modelo}: {type(ex).__name__} {str(ex)[:100]}")
    except Exception as ex:   # noqa: BLE001
        print(f"  Gemini no disponible: {type(ex).__name__}")
    return {}


def aprender(fecha, tope=40):
    palabras = palabras_del_dia(fecha, tope)
    print(f"Palabras difíciles de hoy sin diccionario: {len(palabras)}")
    carpeta = tempfile.mkdtemp(prefix="oido-")
    malas, bien = [], []
    for w in palabras:
        p, oidos = probar(w, w, carpeta)
        (bien if p >= UMBRAL else malas).append((w, p, oidos))
        print(f"  {'OK ' if p >= UMBRAL else 'MAL'} {w}: {p} · oyó «{oidos[0][:70]}»")
    props = gemini_escrituras([w for w, _, _ in malas])
    A, B = aprendida(), bitacora()
    corregidas, sin = [], []
    for w, p0, oidos0 in malas:
        cands = [c for c in (props.get(w) or []) + [reglas(w)] if c and c != w][:4]
        mejor = (p0, None, None)
        for c in cands:
            p, oidos = probar(w, c, carpeta)
            if p > mejor[0]:
                mejor = (p, c, oidos)
        if mejor[1] and mejor[0] >= UMBRAL and mejor[0] - p0 >= MEJORA:
            A.setdefault("es", {})[w] = mejor[1]
            corregidas.append({"palabra": w, "escritura": mejor[1], "antes": p0, "ahora": mejor[0], "oyo_antes": oidos0[0][:120], "oye_ahora": mejor[2][0][:120]})
            print(f"  APRENDIDA {w} → {mejor[1]} ({p0} → {mejor[0]})")
        else:
            sin.append({"palabra": w, "puntaje": p0, "probadas": cands, "oyo": oidos0[0][:120]})
    antes = next((d for d in (B.get("dias") or []) if d.get("fecha") == fecha), {})   # regla 634: varias vueltas el mismo día se suman
    hoy = {"fecha": fecha, "probadas": len(palabras) + (antes.get("probadas") or 0), "bien_dichas": len(bien) + (antes.get("bien_dichas") or 0),
           "bien_lista": sorted(set(antes.get("bien_lista") or []) | {w for w, _, _ in bien}),
           "aprendidas": (antes.get("aprendidas") or []) + corregidas, "sin_resolver": (antes.get("sin_resolver") or []) + sin,
           "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    B["dias"] = [hoy] + [d for d in (B.get("dias") or []) if d.get("fecha") != fecha][:29]
    for s in sin:   # lo que no se pudo en 3 días seguidos ya no se reintenta solo: queda para el guionista o Germán
        n = len({d.get("fecha") for d in B["dias"] for x in d.get("sin_resolver", []) if x["palabra"] == s["palabra"]})
        if n >= 3:
            B.setdefault("descartadas", {})[s["palabra"]] = fecha
    B["fecha"], B["total_aprendidas"] = fecha, len(A.get("es", {}))
    json.dump(A, open(APRENDIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(B, open(BITACORA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OÍDO {fecha}: {len(palabras)} probadas · {len(bien)} bien · {len(corregidas)} aprendidas · {len(sin)} sin resolver")
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:   # regla 634: el flujo reconstruye el lector y regraba la voz solo si hoy entró vocabulario nuevo
        with open(salida, "a", encoding="utf-8") as fh:
            fh.write(f"aprendidas={len(corregidas)}\n")
    return hoy


# ---------- interjecciones (regla 478) ----------
# 21-12-2026 09:56, Germán: Emma dice «¡Uf!» como «u, efe» deletreado en inglés. Cada día el oído hace decir las exclamaciones a cada una
# de las 4 voces con varias escrituras y guarda, por voz, la que el oído reconoce como la exclamación (y no como letras sueltas).
INTERJ_CANDIDATAS = {"uf": ["uf", "uuuf", "uff", "úf"], "uy": ["uy", "uyy", "úy"], "ay": ["ay", "ayy", "ái"], "mmm": ["mmm", "mmmh", "hmm"]}
LETRAS_SUELTAS = re.compile(r"\b(?:u[\s,.\-]+efe|u[\s,.\-]+f|u[\s,.\-]+ye|eme[\s,.\-]+eme)\b", re.I)


def puntaje_interj(oido, base):
    """1 si el oído escuchó la exclamación; 0 si escuchó letras deletreadas («u efe», «U F»)."""
    if LETRAS_SUELTAS.search(oido):
        return 0.0
    return parecido(oido, base)


def aprender_interjecciones(carpeta):
    """Por grupo de voces (las 3 latinas comparten escritura; Emma tiene la suya) vale la peor voz del grupo."""
    A = aprendida()
    tabla = A.setdefault("interjecciones", {})
    grupos = {"es": [v for v in VOCES if not v.startswith("en-")], "emma": [v for v in VOCES if v.startswith("en-")]}
    for base, cands in INTERJ_CANDIDATAS.items():
        for g, voces in grupos.items():
            mejor = (-1.0, None)
            for c in cands:
                peor = 1.0
                for v in voces:
                    o = oir(decir(f"¡{c}, qué frío hace hoy!", v, carpeta))
                    p = puntaje_interj(o.split(",")[0][:14], base)
                    print(f"  interjección {base} [{g}] «{c}» {v} → oyó «{o[:40]}» ({p})")
                    peor = min(peor, p)
                if peor > mejor[0]:
                    mejor = (peor, c)
            if mejor[1] and mejor[0] >= UMBRAL:
                tabla.setdefault(base, {})[g] = mejor[1]
    json.dump(A, open(APRENDIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    return tabla


# ---------- anglicismos (regla 479) ----------
def revisar_anglicismos(fecha, carpeta, por_dia=10):
    """Cada día 10 términos de datos/radio/anglicismos.json (rotando): el oído compara la escritura «como suena en inglés» con la palabra
    tal cual, en las voces latinas. Se queda la que el oído reconoce mejor como el término en inglés."""
    ruta = os.path.join(RAIZ, "datos", "radio", "anglicismos.json")
    try:
        tabla = json.load(open(ruta, encoding="utf-8")).get("es", {})
    except (OSError, ValueError):
        return {}
    claves = sorted(tabla)
    if not claves:
        return {}
    inicio = (dt.date.fromisoformat(fecha).toordinal() * por_dia) % len(claves)
    hoy = [claves[(inicio + i) % len(claves)] for i in range(min(por_dia, len(claves)))]
    A = aprendida()
    apr = A.setdefault("anglicismos", {})
    latinas = [v for v in VOCES if not v.startswith("en-")]
    informe = {}
    for k in hoy:
        def nota(escritura):
            import radio_cofradia as R
            frase = f"Hoy hablamos de {escritura}, en las noticias."
            return min(parecido(oir(decir(frase, v, carpeta)), k) for v in latinas)
        n_esc, n_tal = nota(tabla[k]), nota(k)
        informe[k] = {"escritura": tabla[k], "nota_escritura": n_esc, "nota_tal_cual": n_tal}
        if n_tal - n_esc >= MEJORA:
            apr[k] = k          # la voz lo dice mejor escrito en inglés: se deja tal cual
        elif apr.get(k) == k and n_esc - n_tal >= MEJORA:
            apr.pop(k, None)
        print(f"  anglicismo {k}: «{tabla[k]}» {n_esc} · tal cual {n_tal}")
    json.dump(A, open(APRENDIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    return informe


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default=(dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).date().isoformat())
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--contar-auditor", action="store_true", help="regla 634: solo dice cuántas palabras nuevas marcó el Auditor de voces")
    a = ap.parse_args(argv)
    if a.contar_auditor:
        w = palabras_auditor(a.fecha, a.max)
        print(len(w), " ".join(w[:15]))
        return 0
    aprender(a.fecha, a.max)
    try:
        aprender_interjecciones(tempfile.mkdtemp(prefix="oido-interj-"))
        revisar_anglicismos(a.fecha, tempfile.mkdtemp(prefix="oido-ang-"))
    except Exception as e:   # la mejora de exclamaciones nunca tumba el aprendizaje del día
        print("interjecciones: no se pudo", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
