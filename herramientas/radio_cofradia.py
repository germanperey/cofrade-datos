#!/usr/bin/env python3
"""Radio Cofradía, motor v3 (11-12-2026): guiones de conversación (Paloma y Lorenzo) → un MP3 por programa,
con las voces neuronales gratuitas de Microsoft (edge-tts). Reemplaza el paso manual de NotebookLM.

Germán (11-12): «acorta el espacio entre una voz y otra, y en ocasiones que una de estas interrumpa sutilmente, para que se vea
como un diálogo natural». Por eso el audio no se pega turno tras turno: se mezcla en una línea de tiempo.
  · Se recorta el silencio que trae cada frase; entre turnos quedan 60 a 200 ms (como en una conversación real).
  · "i" = interrumpe, pero solo al cierre de la frase del otro (pisa la última sílaba, nunca la mitad).
  · "b" = reacción corta («ajá», «uf») en la pausa entre dos frases del otro, más bajita.
  · "j" = juntos: los dos dicen lo mismo a la vez (la despedida).
  · Entonación según la frase (preguntas, exclamaciones, cierre) y cortina alegre propia al inicio y al final.

Uso: python3 herramientas/radio_cofradia.py datos/radio/guiones-AAAA-MM-DD.json --salida /tmp/radio [--solo eco,pulso]
Turno: {"q": "P"|"L", "e": "etiqueta", "t": "texto", "o": ""|"i"|"b"}  (también acepta el formato viejo ["P", "texto"])
Sale: <salida>/<id>.mp3 y <salida>/indice.json (duración y segundo en que empieza cada turno).
"""
import argparse, asyncio, json, os, random, re, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dia import hablar  # cifras en palabras, siglas, sin símbolos

SR = 24000
# Regla 224 (11-12-2026): el podcast va en español y en inglés. Germán: «si se selecciona un idioma distinto al español, queda
# disponible los podcasts en inglés». En inglés hablan las voces multilingües de Microsoft, las más conversacionales y gratuitas.
VOCES_POR = {"es": {"P": "es-US-PalomaNeural", "L": "es-CL-LorenzoNeural"},
             "en": {"P": "en-US-AvaMultilingualNeural", "L": "en-US-AndrewMultilingualNeural"}}
RITMO_POR = {"es": {"P": 9, "L": 7}, "en": {"P": 9, "L": 8}}
# 12-12-2026 (regla 252, Germán: «De todas las voces femeninas la que más me gustó es la voz de Emma... en algunos Podcast la Host sea
# Paloma y en otros sea Emma (para que se vea más variado)»). La conductora cambia según el programa; Lorenzo acompaña en todos.
# Emma es la voz C de la demo (en-US-EmmaMultilingualNeural), multilingüe: habla español e inglés con la misma voz.
EMMA = {"es": "en-US-EmmaMultilingualNeural", "en": "en-US-EmmaMultilingualNeural"}
CONDUCTORA = {"pulso": "Paloma", "eco": "Emma", "politica": "Paloma", "emprende": "Emma", "tecno": "Emma",
              "mundo": "Paloma", "ciencia": "Emma", "deportes": "Paloma", "naval": "Paloma",
              "panoramas": "Emma"}   # 13-12-2026 (regla 270): Panoramas, lúdico y liviano, con Emma


def conductora(prog_id):
    return CONDUCTORA.get(str(prog_id or ""), "Paloma")


def con_conductora(g, nombre):
    """Los guiones nombran a «Paloma»; si conduce Emma, se cambia el nombre en todo el guion (también cuando Lorenzo la nombra)."""
    if nombre == "Paloma":
        return g
    cambia = lambda t: re.sub(r"\bPaloma\b", nombre, str(t))
    return [dict(x, t=cambia(x["t"])) if isinstance(x, dict) else [*x[:-1], cambia(x[-1])] for x in g]   # regla 228: el inglés un poco más ágil para acercarse a 15 minutos
IDIOMA = "es"
VOCES, RITMO = VOCES_POR["es"], RITMO_POR["es"]


conductora_actual = "Paloma"


def fijar_idioma(idioma):
    global IDIOMA, VOCES, RITMO
    IDIOMA, VOCES, RITMO = idioma, VOCES_POR[idioma], RITMO_POR[idioma]
    # 12-12-2026 (regla 247, Germán: «quiero que la voz de Paloma suene más natural, más suelta... más humana»): solo para la demo de
    # voces (.github/workflows/radio-demo-voz.yml) se puede probar otra voz para Paloma sin tocar la radio. Sin la variable, nada cambia.
    vp = os.environ.get(f"RADIO_VOZ_P_{idioma.upper()}")
    if vp:
        VOCES = dict(VOCES, P=vp)
    elif conductora_actual == "Emma":   # regla 252
        VOCES = dict(VOCES, P=EMMA[idioma])
GANANCIA_REACCION = 0.5              # las reacciones van más bajitas


# Reglas 220 y 223: cómo se dicen las siglas y los nombres. El diccionario vive en datos/radio/pronuncia.json para que crezca
# sin tocar el código; las siglas que no estén ahí se deletrean letra por letra (en español), con comas cortas para que no se
# junten (Germán oyó «SJM» en vez de «ese, cú, eme»).
LETRA = {"A": "a", "B": "be", "C": "ce", "D": "de", "E": "e", "F": "efe", "G": "ge", "H": "hache", "I": "i", "J": "jota", "K": "ka",
         "L": "ele", "M": "eme", "N": "ene", "O": "o", "P": "pe", "Q": "cú", "R": "erre", "S": "ese", "T": "te", "U": "u", "V": "ve",
         "W": "doble ve", "X": "equis", "Y": "i griega", "Z": "zeta"}
_PR = {}


def _resp_voz():
    """12-12-2026 (regla 255, Germán: «Lorenzo y Emma deben pronunciar mejor los nombres de empresas, marcas y personas en inglés, para
    que al oírlas se entienda a qué o a quién se refieren»). La voz «Escuchar la edición» ya trae un diccionario revisado de cómo se dicen
    en Chile cerca de 400 marcas, empresas, lugares y personas en inglés (sitio/modulos/voz.js, RESP). La radio lo usa también, solo
    para nombres completos de esa lista (no nombres de pila sueltos como «Venus» o «Joan», que en español significan otra cosa)."""
    try:
        v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sitio", "modulos", "voz.js"), encoding="utf-8").read()
        lx = json.loads(re.search(r"var LX = (\{.*?\});", v).group(1)).get("en", "")
        resp = json.loads(re.search(r"var RESP = (\{.*?\});", v).group(1))
    except (OSError, AttributeError, ValueError):
        return {}
    claves = {x.lstrip("^").split("=")[0] for x in lx.split("|")}
    return {k: w for k, w in resp.items() if k in claves}


def _dicc():
    if not _PR:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "radio", "pronuncia.json")
        try:
            _PR.update(json.load(open(ruta, encoding="utf-8")))
        except OSError:
            _PR.update({"es": {}, "en": {}, "palabra_es": []})
        try:   # regla 267: vocabulario común de nombres de personas, marcas y empresas (lo de pronuncia.json manda)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import pronunciacion as _PRN
            nom = _PRN.vocabulario()
        except ImportError:
            nom = {}
        _PR["es"] = {**_resp_voz(), **nom.get("es", {}), **_PR.get("es", {})}   # lo de pronuncia.json (guionistas) manda
        _PR["en"] = {**nom.get("en", {}), **_PR.get("en", {})}
    return _PR


def pronunciar(t, idioma="es", nombres=True):
    """nombres=False (Emma en español, regla 255): Emma es una voz nativa en inglés y dice bien los nombres en inglés tal cual; si se
    los escribe «como suenan en español» los deforma. A ella solo se le aplican las siglas."""
    import re
    d = _dicc()
    tabla = d.get(idioma, {})
    if not nombres:
        tabla = {k: v for k, v in tabla.items() if re.fullmatch(r"[A-ZÑ0-9&.\-]{2,8}", k)}
    for k in sorted(tabla, key=len, reverse=True):
        t = re.sub(r"(?<![\w&])" + re.escape(k) + r"(?![\w&])", tabla[k], t)
    if idioma == "es":
        palabra = set(d.get("palabra_es", []))
        t = re.sub(r"\b([A-ZÑ]{2,5})\b(?!\$)", lambda m: m.group(1) if m.group(1) in palabra else " ".join(LETRA.get(c, c) for c in m.group(1)), t)   # regla 229: seguidas, sin pausas
    else:   # regla 229 en inglés: letras sueltas separadas («S Q M», «A, F, P») → con guion, la voz las deletrea seguidas
        t = re.sub(r"\b[A-Z](?:(?:, | )[A-Z]\b){1,}", lambda m: "-".join(re.findall(r"[A-Z]", m.group(0))), t)
    return t


def revisar_pronunciacion(texto, idioma="es"):
    """Lista lo que conviene revisar antes de grabar: siglas sin entrada (se deletrearán) y nombres con letras o grupos que
    Microsoft suele leer mal en español (w, k, sh, ck, th, ee, oo, y final, apóstrofo)."""
    import re
    d = _dicc()
    tabla, palabra = d.get(idioma, {}), set(d.get("palabra_es", []))
    dudas = set()
    for m in re.finditer(r"\b[A-ZÑ]{2,5}\b", texto):
        if m.group(0) not in tabla and m.group(0) not in palabra:
            dudas.add(m.group(0))
    if idioma == "es":
        for m in re.finditer(r"\b[A-ZÁÉÍÓÚ][\w'’]+(?:\s[A-Z][\w'’]+)*", texto):
            w = m.group(0)
            if w in tabla or any(w in k or k in w for k in tabla):
                continue
            if re.search(r"w|k|sh|ck|th|ee|oo|ou|ea|gh|ai|ay|oa|ie|['’]|y$|[^aeiouns]$", w.lower()):   # regla 255: más señales de inglés
                dudas.add(w)
    return sorted(dudas)


def turno(x):
    if isinstance(x, dict):
        return x["q"], x["t"], x.get("o", "")
    return x[0], x[-1] if len(x) == 2 else x[2], (x[3] if len(x) > 3 else "")


RESPALDO = {"en-US-AvaMultilingualNeural": "en-US-AvaNeural", "en-US-AndrewMultilingualNeural": "en-US-AndrewNeural",
            "en-US-EmmaMultilingualNeural": "en-US-EmmaNeural",
            "es-US-PalomaNeural": "es-MX-DaliaNeural", "es-CL-LorenzoNeural": "es-MX-JorgeNeural"}


async def _voz(texto, quien, ritmo, ruta, tono=0, vol=0):
    meta = ruta + ".pal"   # regla 233: tiempos de cada palabra (WordBoundary) para marcar el texto en el sitio
    """Microsoft a veces corta cuando se le piden muchas frases seguidas: se reintenta con pausas crecientes y, si aun así no
    responde, esa frase la dice la voz hermana más parecida (mejor una frase con otra voz que un programa sin grabar)."""
    import edge_tts
    ultimo = None
    for k in range(9):
        voz = VOCES[quien] if k < 7 else ("es-MX-DaliaNeural" if IDIOMA == "es" and VOCES[quien] == EMMA["es"] else RESPALDO.get(VOCES[quien], VOCES[quien]))
        try:
            await edge_tts.Communicate(texto, voz, rate=f"{ritmo:+d}%", pitch=f"{tono:+d}Hz", volume=f"{vol:+d}%",
                                      boundary="WordBoundary").save(ruta, meta)
            if os.path.getsize(ruta) > 1500:
                if k >= 7:
                    print(f"aviso: frase con voz de respaldo {voz}: {texto[:60]}")
                return
            ultimo = "audio vacío"
        except Exception as ex:  # noqa: BLE001 — se reintenta
            ultimo = f"{type(ex).__name__}: {ex}"
        await asyncio.sleep(min(60, 2 + 4 * k * k))
    raise RuntimeError(f"Sin audio para {quien}: {texto[:60]} ({ultimo})")


def leer(ruta):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def recortar(a, umbral=0.012, margen=0.03, con_ini=False):
    """Quita el silencio del principio y del final (edge-tts deja hasta medio segundo)."""
    fuerte = np.where(np.abs(a) > umbral)[0]
    if not len(fuerte):
        return (a, 0) if con_ini else a
    m = int(margen * SR)
    i = max(0, fuerte[0] - m)
    return (a[i: min(len(a), fuerte[-1] + m)], i) if con_ini else a[i: min(len(a), fuerte[-1] + m)]


def bordes(ruta):
    """Regla 233: [(segundo, palabra)] que Microsoft informa al hablar (WordBoundary). Vacío si no hay datos."""
    out = []
    try:
        for linea in open(ruta + ".pal", encoding="utf-8"):
            linea = linea.strip()
            if linea:
                d = json.loads(linea)
                if d.get("type") == "WordBoundary":
                    out.append((d["offset"] / 1e7, d.get("text", "")))
    except (OSError, ValueError):
        pass
    return out


def _por_frase(rutas_o_turno, recortes, inicios=None):
    """Reparte las palabras en sus frases, con el tiempo medido desde el inicio (ya recortado) de cada frase."""
    if inicios is None:                                   # una grabación por frase
        return [[(round(max(0.0, t - recortes[j] / SR), 3), w) for t, w in bordes(r)] for j, r in enumerate(rutas_o_turno)]
    W = bordes(rutas_o_turno)
    res = [[] for _ in inicios]
    for t, w in W:
        j = max([k for k, s0 in enumerate(inicios) if s0 / SR <= t + 0.02] or [0])
        res[j].append((round(max(0.0, t - (inicios[j] + recortes[j]) / SR), 3), w))
    return res


def frases(t):
    """Parte un turno en frases. Microsoft deja casi un segundo de silencio después de cada punto; dichas por separado y
    unidas con pausas cortas, la conversación fluye como habla una persona."""
    import re
    # Solo se corta donde el punto va seguido de espacio o del final: «0.6 percent», «4.25» o «U.F.» no se parten.
    return [f.strip() for f in re.findall(r".+?(?:[.!?…]+(?=\s|$)|$)", t, re.S) if f.strip() and re.search(r"\w", f)]


def entonacion(f, ultima, rnd):
    """Regla 219, suavizada por la regla 228: solo se usa si un turno no se pudo grabar entero. Germán (11-12, 16:29): las
    exclamaciones y preguntas «no se notan de forma natural o humana». Subir el tono de toda la frase no es como habla una
    persona: la voz neuronal ya entona ¿…? y ¡…! por sí sola. Aquí solo quedan matices mínimos de velocidad."""
    if f.endswith("?"):
        return 2, 0
    if f.endswith("!"):
        return 3, 0
    if ultima:
        return -2, 0
    return rnd.randint(-1, 1), 0


# Regla 228: risas escritas («Jaja», «(risas)») suenan robóticas leídas por una voz sintética: se quitan del habla.
RISAS = re.compile(r"\(?\b(?:ja|je|ji|ha|he|hi)(?:[\s,]*(?:ja|je|ji|ha|he|hi)){1,}\b\)?[!¡.,…]*\s*"
                   r"|[(\[*](?:risas?|se r[íi]e[n]?|laughs?|laughing|chuckles?)[)\]*]\s*", re.I)


_CONS = "be|ce|de|efe|ge|hache|jota|ka|ele|eme|ene|pe|cú|erre|ese|te|ve|equis|zeta"
_LET = _CONS + "|a|e|i|o|u"


def natural(t, idioma="es"):
    """Texto → habla natural (regla 228): sin risas escritas ni asteriscos, y en español con los signos de apertura ¿ y ¡,
    que son los que le dicen a la voz dónde empieza a preguntar o a exclamar."""
    t = re.sub(r"(?<![jJhH][aeiAEI]),\s*(?:ja|je|ha|he)(?:[\s,]*(?:ja|je|ha|he))+\s*([.!?])", r"\1", t, flags=re.I)   # «No, jaja. Son» → «No. Son»
    t = RISAS.sub("", t).replace("*", "")
    if idioma == "es":   # regla 229: siglas ya deletreadas con comas en el guion («a, efe, pe») → seguidas, sin pausas
        t = re.sub(r"\b(?:%s)(?:, (?:%s)){2,}\b" % (_LET, _LET), lambda m: m.group(0).replace(", ", " "), t)
        t = re.sub(r"\b(?:%s), (?:%s)\b" % (_CONS, _CONS), lambda m: m.group(0).replace(", ", " "), t)
    t = re.sub(r"^[\s,;:.]+", "", t).strip()
    t = re.sub(r"\s+([,.!?])", r"\1", t)
    if not re.search(r"\w", t):
        return "¡Qué bueno!" if idioma == "es" else "Love it!"
    t = t[0].upper() + t[1:]
    if idioma == "es":
        sal = []
        for f in frases(t):
            if f.endswith("?") and "¿" not in f:
                f = "¿" + f
            if f.endswith("!") and "¡" not in f:
                f = "¡" + f
            sal.append(f)
        t = " ".join(sal)
    return t


def partir(a, fs, minimo=0.22, con_ini=False):
    """Regla 228: el turno se graba entero (la voz entona el párrafo completo, como una persona que piensa la idea de
    principio a fin) y después se corta en sus frases por los silencios más largos, para acortarlos y para que las
    reacciones del otro caigan al cierre de una frase. Si los cortes no calzan con el texto, devuelve None."""
    n = len(fs)
    fr = int(0.01 * SR)
    m = len(a) // fr
    if m < 10:
        return None
    e = np.sqrt((a[: m * fr].reshape(m, fr) ** 2).mean(1))
    sil = e < max(0.004, 0.05 * float(np.percentile(e, 95)))
    runs, i = [], 0
    while i < m:
        if sil[i]:
            j = i
            while j < m and sil[j]:
                j += 1
            if i > 0 and j < m and (j - i) * 0.01 >= minimo:
                runs.append((i, j))
            i = j
        else:
            i += 1
    if len(runs) < n - 1:
        return None
    cortes = sorted(sorted(runs, key=lambda r: r[0] - r[1])[: n - 1])
    segs, ini, inis = [], 0, []
    for (i, j) in cortes:
        segs.append(a[ini * fr: i * fr])
        inis.append(ini * fr)
        ini = j
    segs.append(a[ini * fr:])
    inis.append(ini * fr)
    r = [len(sg) / SR / (len(f) + 8) for sg, f in zip(segs, fs)]     # segundos por letra, parejos entre frases
    if min(r) <= 0 or max(r) / min(r) > 3.5:
        return None
    return (segs, inis) if con_ini else segs


# ---------- Diálogo vivo (regla 278, 13-12-2026). Germán, 11:47: «entonación natural, mejorar la acentuación, puntuación, exclamación
# y pausas en las palabras, con algunas interrupciones ocasionales al final, para que suene como un diálogo más natural y humano, con
# sonrisas, frases que sean amenas y divertidas... que parezca un diálogo entre dos personas que conectan perfectamente».
# Bandera RADIO_DIALOGO: "1" = encendido (por defecto), "0" = como antes (para comparar en la demo o volver atrás al instante).
DIALOGO = os.environ.get("RADIO_DIALOGO", "1") != "0"
_NOMBRES = r"(?:Paloma|Emma|Lorenzo)"
_MARCAS_ES = r"(?:Bueno|Mira|Oye|Ojo|Ahora|Claro|O sea|Fíjate|Imagínate|Ya|Pues|Entonces|Y bueno|Además|Por cierto|Ojo con esto|Sabes qué|Ah|Oh|Uf|Vaya)"
_MARCAS_EN = r"(?:Well|So|Look|Now|Honestly|Right|Okay|OK|Oh|Wow|Actually|By the way|You know what|Listen)"
_REACCION_ES = re.compile(r"^[¡¿]?(?:claro|exacto|sí|obvio|totalmente|eso|justo|ajá|ah|oh|wow|uf|tal cual|así es|ya|bien dicho|de acuerdo|"
                         r"me encanta|qué bueno|buenísimo|increíble|buena|ojo|espera|pero ojo|ay|mira|fíjate|y ojo)\b", re.I)
_REACCION_EN = re.compile(r"^(?:right|exactly|yes|yeah|totally|absolutely|oh|wow|true|sure|love it|so true|good point|no way|wait|"
                         r"but here's the thing|look|hold on|ooh)\b", re.I)
REACCIONES = {"es": ["Ajá.", "Claro.", "Mm, sí.", "Exacto.", "¡Qué bueno!", "Ya veo.", "¡Ah, mira!", "Tal cual."],
              "en": ["Mm-hmm.", "Right.", "Yeah.", "Exactly.", "Oh, nice!", "I see.", "Oh, wow.", "So true."]}


def pulir_puntuacion(t, idioma="es"):
    """Regla 278: la voz respira donde hay comas. Coma antes y después del nombre del otro cuando se le habla («Sí Lorenzo
    mira» → «Sí, Lorenzo, mira»), coma tras las muletillas al empezar una frase («Bueno vamos» → «Bueno, vamos»), las rayas y
    guiones largos pasan a coma (la voz los lee mal) y los tres puntos quedan como pausa de duda («…»)."""
    t = t.replace("...", "…").replace(" — ", ", ").replace(" – ", ", ").replace("—", ", ").replace("–", ", ")
    t = re.sub(r"(\w)\s+(" + _NOMBRES + r")([.!?…])", r"\1, \2\3", t)                    # «Gracias Lorenzo.» → «Gracias, Lorenzo.»
    t = re.sub(r"(\w)\s+(" + _NOMBRES + r")\s+(?=[a-záéíóúñ])", r"\1, \2, ", t)            # «Sí Lorenzo mira» → «Sí, Lorenzo, mira»
    marcas = _MARCAS_ES if idioma == "es" else _MARCAS_EN
    t = re.sub(r"(^|[.!?…]\s+|[¡¿])(" + marcas + r")\s+(?=[a-záéíóúñA-ZÁÉÍÓÚÑ])", r"\1\2, ", t)
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r"\s+,", ",", t)
    return t


def dialogo_vivo(g, idioma, semilla):
    """Regla 278: más vida entre los dos sin tocar el contenido. (1) Una reacción que empieza con «¡Claro!», «¡Exacto!» o
    parecida, después de una afirmación del otro, a veces entra pisando la última sílaba (interrupción al cierre de frase).
    (2) En las explicaciones largas, el que escucha a veces asiente bajito («Ajá», «Claro») en una pausa entre frases, como
    hacen dos personas que se escuchan de verdad. Nunca en el saludo, en la despedida ni sobre una pregunta."""
    rnd = random.Random(f"dialogo-{semilla}")
    patron = _REACCION_ES if idioma == "es" else _REACCION_EN
    out, ult_b, previa = [], -99, None
    lista = REACCIONES[idioma]
    n = len(g)
    for k, x in enumerate(g):
        x = dict(x) if isinstance(x, dict) else {"q": x[0], "t": x[-1] if len(x) == 2 else x[2], "o": x[3] if len(x) > 3 else "", "e": ""}
        cola = k >= n - 6
        if (previa and not x.get("o") and x.get("e") != "saludo" and not cola and patron.match(x["t"].strip())
                and not previa["t"].rstrip().endswith("?") and previa.get("q") != x.get("q") and rnd.random() < 0.45):
            x["o"] = "i"
        out.append(x)
        largas = len(frases(x["t"])) >= 4
        if (largas and not x.get("o") and x.get("e") not in ("saludo",) and not cola and k >= 6 and k - ult_b >= 6
                and not any(isinstance(y, dict) and y.get("o") == "b" for y in g[k + 1:k + 2]) and rnd.random() < 0.4):
            otro = "L" if x["q"] == "P" else "P"
            r = rnd.choice([z for z in lista if not out or z != out[-1].get("t")])
            out.append({"q": otro, "e": "reaccion", "t": r, "o": "b"})
            ult_b = k
        previa = x
    return out


def revisar_dialogo(g):
    """Regla 278: avisos para el guionista antes de subir (no bloquea). Mide si el guion suena a conversación y no a lectura."""
    T = [x if isinstance(x, dict) else {"q": x[0], "t": x[-1], "o": ""} for x in g]
    b = sum(1 for x in T if x.get("o") == "b")
    i = sum(1 for x in T if x.get("o") == "i")
    largos = [k for k, x in enumerate(T) if len(frases(x["t"])) > 6]
    preg = sum(1 for k in range(1, len(T)) if T[k - 1]["t"].rstrip().endswith("?") and T[k]["q"] != T[k - 1]["q"])
    avisos = []
    if b < 6:
        avisos.append(f"solo {b} reacciones cortas («o»: «b»); pon entre 6 y 12 («Ajá», «¡No te creo!», «Claro»)")
    if i < 3:
        avisos.append(f"solo {i} interrupciones al cierre de frase («o»: «i»); pon entre 3 y 8, siempre al final de una frase")
    if largos:
        avisos.append(f"{len(largos)} turnos de más de 6 frases (turnos {largos[:6]}): pártelos con una pregunta o reacción del otro")
    if preg < 8:
        avisos.append(f"solo {preg} preguntas entre ellos; una charla real tiene al menos 8")
    return avisos


def pausa_entre(previo_fs, e_prev, e_act, rnd):
    """Regla 278: el silencio entre turnos cambia según lo que pasa, como en una charla real: respuesta rápida tras una
    exclamación, un respiro para pensar tras una pregunta, y un aire más largo cuando cambian de tema."""
    ult = previo_fs[-1] if previo_fs else ""
    if e_prev and e_act and e_act != e_prev and e_act in ("noticia", "otra") and e_prev != "saludo":
        return rnd.uniform(0.38, 0.62)
    if ult.endswith("?"):
        return rnd.uniform(0.16, 0.32)
    if ult.endswith("!"):
        return rnd.uniform(0.03, 0.12)
    return rnd.uniform(0.06, 0.18)


ESTAD = {"entero": 0, "frases": 0}


# ---------- Motor B (prueba, 11-12-2026): Chatterbox Multilingual de Resemble AI (código abierto, MIT). Copia el timbre de
# Paloma y Lorenzo desde una muestra de Microsoft y le pone entonación humana. Corre en la CPU de GitHub, sin costo.
MOTOR = os.environ.get("RADIO_MOTOR", "edge")
_CB = {}


def _cb_modelo():
    if "m" not in _CB:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        try:
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
        except TypeError:   # versión publicada en PyPI, anterior a la v3
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    return _CB["m"]


def _cb_referencia(quien, tmp):
    ruta = os.path.join(tmp, f"ref-{IDIOMA}-{quien}.mp3")
    if not os.path.exists(ruta):
        # Germán (11-12): «que se note que ambos lo están pasando bien en el programa, y están muy alegres, felices». La muestra de voz
        # que Chatterbox imita va dicha con alegría (más viva y un poco más aguda), y la expresividad sube.
        texto = {"P": "¡Hola, hola! ¡Qué alegría estar aquí otra vez! Me encanta conversar contigo de todo lo que pasa en Chile y en el mundo. ¡Partamos!",
                 "L": "¡Buenísimo! A mí me fascina explicar las cifras en simple, con ejemplos de la vida diaria. ¡Lo vamos a pasar increíble hoy!"}[quien]
        if IDIOMA == "en":
            texto = {"P": "Hi there! It's so great to be back! I love chatting with you about everything going on in Chile and around the world. Let's go!",
                     "L": "Awesome! I really love explaining the numbers in plain words, with everyday examples. We're going to have a great time today!"}[quien]
        asyncio.run(_voz(texto, quien, RITMO[quien] + 6, ruta, 4))
    return ruta


def _cb_voz(f, quien, ruta, tmp):
    import soundfile as sf
    exag = 0.9 if f.endswith("!") else 0.8 if f.endswith("?") else 0.72   # regla 222: alegres y entretenidos
    w = _cb_modelo().generate(f, language_id=IDIOMA, audio_prompt_path=_cb_referencia(quien, tmp), exaggeration=exag, cfg_weight=0.35)
    sf.write(ruta, w.squeeze(0).numpy(), _cb_modelo().sr)


def hablar_turno(texto, quien, ritmo, base, rnd, animo=False):
    """→ (lista de frases en audio, lista de pausas entre ellas, frases en texto)."""
    fs = frases(texto) or [texto]
    if MOTOR == "chatterbox":
        for i, f in enumerate(fs):
            _cb_voz(f, quien, f"{base}-{i:02d}.wav", os.path.dirname(base))
        audios = [recortar(leer(f"{base}-{i:02d}.wav")) for i in range(len(fs))]
        pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
        return audios, pausas, fs, [[] for _ in fs]
    pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
    if animo and MOTOR != "chatterbox" and len(fs) > 1:
        # Regla 231 (Germán, 11-12, 18:05): en la introducción «frases pronunciadas lentas no suena natural y humano»; pidió
        # «mejor entonación, mejor acentuación y un leve énfasis para resaltar sus expresiones y emociones». En el saludo y en
        # las reacciones cortas cada frase se dice aparte: la exclamación un poco más rápida, apenas más aguda y más fuerte;
        # la pregunta con un leve alza; el resto con buen ritmo.
        def enfasis(f):
            if f.endswith("!"):
                return 6, 3, 8
            if f.endswith("?"):
                return 4, 2, 4
            return 3, 0, 0
        aj = [enfasis(f) for f in fs]

        async def todas_animo():
            sem = asyncio.Semaphore(3)

            async def una(i, f):
                async with sem:
                    await _voz(f, quien, ritmo + aj[i][0], f"{base}-{i:02d}.mp3", aj[i][1], aj[i][2])
            await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
        asyncio.run(todas_animo())
        ESTAD["animo"] = ESTAD.get("animo", 0) + 1
        pausas = [rnd.uniform(0.16, 0.26) if fs[i - 1].endswith("?") else rnd.uniform(0.08, 0.18) for i in range(1, len(fs))]
        rr = [recortar(leer(f"{base}-{i:02d}.mp3"), con_ini=True) for i in range(len(fs))]
        return [x[0] for x in rr], pausas, fs, _por_frase([f"{base}-{i:02d}.mp3" for i in range(len(fs))], [x[1] for x in rr])
    ruta = f"{base}-t.mp3"
    asyncio.run(_voz(" ".join(fs), quien, ritmo, ruta, 0))
    todo = leer(ruta)
    pr = ([todo], [0]) if len(fs) == 1 else partir(todo, fs, con_ini=True)
    if pr:
        ESTAD["entero"] += 1
        rr = [recortar(sg, con_ini=True) for sg in pr[0]]
        return [x[0] for x in rr], pausas, fs, _por_frase(ruta, [x[1] for x in rr], pr[1])
    ESTAD["frases"] += 1                                     # respaldo: frase por frase (como antes)
    ajustes = [entonacion(f, i == len(fs) - 1 and len(fs) > 1, rnd) for i, f in enumerate(fs)]

    async def todas():
        sem = asyncio.Semaphore(3)

        async def una(i, f):
            async with sem:
                await _voz(f, quien, ritmo + ajustes[i][0], f"{base}-{i:02d}.mp3", ajustes[i][1])
        await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
    asyncio.run(todas())
    rr = [recortar(leer(f"{base}-{i:02d}.mp3"), con_ini=True) for i in range(len(fs))]
    return [x[0] for x in rr], pausas, fs, _por_frase([f"{base}-{i:02d}.mp3" for i in range(len(fs))], [x[1] for x in rr])


def alinear(habladas, texto):
    """Regla 233: a cada palabra dicha le asigna la palabra del texto que ve el lector (texto.split()), aunque la voz diga
    «i pe ce» donde el texto dice «IPC» o lea cifras en palabras. Las que calzan se unen directo; las demás se interpolan."""
    import difflib, unicodedata

    def nz(w):
        w = unicodedata.normalize("NFD", w.lower())
        return "".join(c for c in w if c.isalnum())
    D = texto.split()
    if not D or not habladas:
        return [0] * len(habladas)
    sn, dn = [nz(w) for w in habladas], [nz(w) for w in D]
    par = {}
    for b in difflib.SequenceMatcher(None, sn, dn, autojunk=False).get_matching_blocks():
        for k in range(b.size):
            par[b.a + k] = b.b + k
    claves = sorted(par)
    out = []
    for i in range(len(habladas)):
        if i in par:
            out.append(par[i]); continue
        a = max([k for k in claves if k < i], default=None)
        b = min([k for k in claves if k > i], default=None)
        lo = par[a] + 1 if a is not None else 0                 # palabras del texto que quedan entre dos que calzan
        hi = par[b] if b is not None else len(D)
        hueco = list(range(lo, hi))
        n0 = (a + 1) if a is not None else 0
        n1 = b if b is not None else len(habladas)
        if hueco:
            out.append(hueco[min(len(hueco) - 1, (i - n0) * len(hueco) // max(1, n1 - n0))])
        else:
            out.append(par[a] if a is not None else 0)
    for i in range(1, len(out)):                           # nunca retrocede
        out[i] = max(out[i], out[i - 1])
    return [min(len(D) - 1, v) for v in out]


def unir(audios, pausas):
    partes = []
    for i, a in enumerate(audios):
        if i:
            partes.append(np.zeros(int(pausas[i - 1] * SR), dtype=np.float32))
        partes.append(a)
    return np.concatenate(partes)


def largo(audios, pausas):
    return (sum(len(a) for a in audios) + sum(int(x * SR) for x in pausas)) / SR


# ---------- Cortinas musicales propias (reglas 219 y 221): alegres, sintetizadas aquí, sin derechos de terceros. Germán (11-12):
# «cada uno de los podcasts o programas tiene que tener una cortina musical distinta para que se note que es un programa distinto».
# Cada programa tiene su tonalidad, tempo, acordes, figura de melodía y timbre. La de salida cierra en la tónica.
NOTA = {"C": 261.63, "C#": 277.18, "Db": 277.18, "D": 293.66, "D#": 311.13, "Eb": 311.13, "E": 329.63, "F": 349.23, "F#": 369.99,
        "Gb": 369.99, "G": 392.0, "G#": 415.3, "Ab": 415.3, "A": 440.0, "A#": 466.16, "Bb": 466.16, "B": 493.88}


def acorde(nombre):
    menor = nombre.endswith("m")
    f = NOTA[nombre[:-1] if menor else nombre] / 2
    return [f, f * (2 ** ((3 if menor else 4) / 12)), f * 1.5]


CORTINAS = {   # tempo, acordes, figura (índices sobre el acorde en dos octavas), timbre, golpes
    "pulso":    (132, ["C", "G", "Am", "F"],   [0, 1, 2, 3, 4, 3, 2, 1], (1, .5, .25, .12), "pop"),
    "eco":      (120, ["D", "A", "Bm", "G"],   [0, 2, 4, 2, 3, 5, 4, 2], (1, .45, .2, .1), "pop"),
    "politica": (108, ["Am", "F", "C", "G"],   [0, 2, 1, 3, 2, 4, 3, 2], (1, .3, .12), "marcha"),
    "emprende": (138, ["E", "B", "C#m", "A"],  [0, 1, 2, 4, 5, 4, 2, 1], (1, .6, .3, .15), "pop"),
    "tecno":    (126, ["F", "C", "Dm", "Bb"],  [3, 0, 4, 1, 5, 2, 4, 0], (1, .7, .5, .35, .2), "electro"),
    "mundo":    (116, ["G", "D", "Em", "C"],   [0, 2, 3, 2, 1, 3, 4, 3], (1, .4, .2, .1), "pop"),
    "ciencia":  (100, ["C", "Em", "F", "G"],   [4, 2, 0, 2, 5, 3, 1, 3], (1, .25, .1), "suave"),
    "deportes": (146, ["A", "E", "F#m", "D"],  [0, 2, 4, 5, 4, 2, 3, 1], (1, .55, .3, .15), "fuerte"),
    "naval":    (112, ["Bb", "F", "Gm", "Eb"], [0, 1, 2, 1, 3, 2, 4, 2], (1, .35, .15), "marcha"),
    "panoramas": (104, ["D", "G", "A", "D"],   [0, 2, 3, 4, 3, 2, 1, 2], (1, .5, .25, .12), "pop"),
}


def nota(f, d, amp=1.0, decay=3.5, brill=(1, .5, .25, .12)):
    t = np.arange(int(d * SR)) / SR
    s = sum(b * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * decay * (1 + k * 0.6)) for k, b in enumerate(brill))
    return (s * np.minimum(t / 0.004, 1) * amp).astype(np.float32)


def kick(d=0.35):
    t = np.arange(int(d * SR)) / SR
    f = 55 + 90 * np.exp(-t * 25)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)).astype(np.float32)


def ruido(d, decay, semilla):
    t = np.arange(int(d * SR)) / SR
    n = np.random.default_rng(semilla).standard_normal(len(t))
    return (np.diff(n, prepend=0) * np.exp(-t * decay)).astype(np.float32)


def _put(buf, s, x, g=1.0):
    i = int(s * SR)
    e = min(len(buf), i + len(x))
    if e > i:
        buf[i:e] += x[:e - i] * g


def cortina_v1(final=False, prog_id="pulso"):
    bpm, nombres, figura, timbre, golpes = CORTINAS.get(prog_id, CORTINAS["pulso"])
    b = 60 / bpm
    e = b / 2
    acs = [acorde(n) for n in nombres]
    if final:
        acs = [acs[3], acs[1], acs[0], acs[0]]
    buf = np.zeros(int((len(acs) * 4 * b + 2.4) * SR), np.float32)
    for k, ac in enumerate(acs):
        t0 = k * 4 * b
        escala = [x * 2 for x in ac] + [x * 4 for x in ac]
        for q in range(4):
            if golpes != "suave" or q % 2 == 0:
                _put(buf, t0 + q * b, kick(), 0.55 if q % 2 == 0 else (0.45 if golpes == "fuerte" else 0.3))
            _put(buf, t0 + q * b, nota(ac[0] / 2, b * 0.9, 0.45, 4, (1, .3, .1)))
            if q % 2 == 1 and golpes != "suave":
                _put(buf, t0 + q * b, ruido(0.15, 25, 5), 0.3 if golpes == "fuerte" else 0.2)
            if golpes == "marcha" and q % 2 == 0:
                _put(buf, t0 + q * b + e, ruido(0.08, 40, 7), 0.12)
        for q in range(8):
            if golpes != "suave":
                _put(buf, t0 + q * e + e / 2, ruido(0.06, 60, 3), 0.18 if golpes == "electro" else 0.12)
            _put(buf, t0 + q * e, nota(escala[figura[q] % len(escala)], e * (2.4 if golpes == "suave" else 1.6), 0.3, 6, timbre))
        for f in ac:
            _put(buf, t0, nota(f * 2, 4 * b, 0.11, 1.2, (1, .4, .2)))
    tf = len(acs) * 4 * b
    for f in acs[0] + [acs[0][0] * 2, acs[0][1] * 2]:
        _put(buf, tf, nota(f * 2, 2.3, 0.2, 1.3))
    _put(buf, tf, kick(), 0.6)
    return (buf / (np.max(np.abs(buf)) * 1.12)).astype(np.float32)


def cortina(final=False, prog_id="pulso"):
    """Regla 225: cortinas v2, con instrumentos, ritmo y motivo propios por programa (herramientas/cortinas_radio.py)."""
    archivo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "radio", "cortinas",
                           f"{prog_id}-{'salida' if final else 'entrada'}.mp3")
    if os.path.exists(archivo):            # regla 228: instrumentos reales (herramientas/cortinas_orquesta.py)
        return leer(archivo)
    from cortinas_radio import cortina as c2
    return c2(final, prog_id)


# Despedida obligatoria (regla 219): si un guion no la trae, se agrega con el núcleo del programa.
NUCLEO = {"pulso": "las noticias que mueven el día", "eco": "la economía", "politica": "la política chilena",
          "emprende": "el emprendimiento", "tecno": "la tecnología", "mundo": "lo que pasa en el mundo",
          "ciencia": "la ciencia y el cosmos", "deportes": "el deporte", "naval": "la historia naval de Chile",
          "panoramas": "los panoramas de Chile"}


NUCLEO_EN = {"pulso": "the news that moves the day", "eco": "the economy", "politica": "Chilean politics", "emprende": "entrepreneurship",
             "tecno": "technology", "mundo": "the world", "ciencia": "science and the cosmos", "deportes": "sports",
             "naval": "Chile's naval history", "panoramas": "Chile's events and getaways"}


def con_despedida(p, idioma=None):
    idioma = idioma or p.get("idioma") or IDIOMA
    g = list(p["g"])
    for a in revisar_dialogo(g):   # regla 278: el guionista ve estos avisos en su validación y los corrige antes de subir
        print(f"AVISO DIÁLOGO (regla 278) {p.get('id', '')}.{idioma}: {a}")
    if idioma == "en":
        if any("next edition" in turno(x)[1] for x in g[-6:]):
            return g
        while g and len(g) > 4 and re.search(r"see you|goodbye|this was ", turno(g[-1])[1], re.I):
            g.pop()
        nucleo = p.get("nucleo") or NUCLEO_EN.get(p["id"], "current affairs")
        return g + [
            {"q": "P", "e": "saludo", "t": "Thank you so much for joining us.", "o": ""},
            {"q": "L", "e": "saludo", "t": "Thank you! See you in our next edition!", "o": ""},
            {"q": "P", "e": "saludo", "t": f"This was {p['t']}, bringing you everything happening in {nucleo}.", "o": ""},
            {"q": "L", "e": "saludo", "t": "See you next time!", "o": ""},
            {"q": "P", "e": "saludo", "t": "See you next time!", "o": "j"}]
    if any("próxima edición" in turno(x)[1] for x in g[-6:]):
        return g
    while g and len(g) > 4 and re.search(r"hasta la próxima|nos vemos|esto fue ", turno(g[-1])[1], re.I):
        g.pop()
    nucleo = p.get("nucleo") or NUCLEO.get(p["id"], "la actualidad")
    return g + [
        {"q": "P", "e": "saludo", "t": "Muchas gracias por acompañarnos.", "o": ""},
        {"q": "L", "e": "saludo", "t": "Gracias a ti. ¡Nos vemos en una próxima edición!", "o": ""},
        {"q": "P", "e": "saludo", "t": f"Esto fue {p['t']}, para comentarte todo el acontecer {('del ' + nucleo[3:]) if nucleo.startswith('el ') else 'de ' + nucleo}.", "o": ""},
        {"q": "L", "e": "saludo", "t": "¡Hasta la próxima!", "o": ""},
        {"q": "P", "e": "saludo", "t": "¡Hasta la próxima!", "o": "j"}]


def programa(p, salida, tmp, semilla=7, idioma=None):
    global conductora_actual
    conductora_actual = conductora(p.get("id"))   # regla 252: Paloma o Emma según el programa
    fijar_idioma(idioma or p.get("idioma", "es"))
    rnd = random.Random(f"{p['id']}-{IDIOMA}-{semilla}")
    p["g"] = con_conductora(con_despedida(p, IDIOMA), conductora_actual)
    if DIALOGO:   # regla 278: reacciones e interrupciones al cierre de frase, sin tocar el contenido
        p["g"] = dialogo_vivo(p["g"], IDIOMA, f"{p['id']}-{IDIOMA}-{semilla}")
    T = []   # turnos: dict(q, op, audios, pausas, fs)
    for k, x in enumerate(p["g"]):
        quien, texto, op = turno(x)
        if quien not in VOCES:
            raise ValueError(f"{p['id']}: locutor desconocido {quien!r}")
        emma_es = IDIOMA == "es" and quien == "P" and conductora_actual == "Emma"   # regla 255
        if DIALOGO:
            texto = pulir_puntuacion(texto, IDIOMA)   # regla 278: comas donde la voz debe respirar
        texto = natural(hablar(pronunciar(texto, "es", nombres=not emma_es)), "es") if IDIOMA == "es" else natural(pronunciar(texto, "en"), "en")
        ritmo = RITMO[quien] + rnd.randint(-2, 2) + (6 if op == "b" or len(texto) < 30 else 0)
        animo = k < 6 or (x.get("e") if isinstance(x, dict) else "") == "saludo" or ("!" in texto and len(frases(texto)) <= 2)
        if animo:
            ritmo = min(ritmo + 5, RITMO[quien] + 8)     # regla 231: la introducción con más vida, no lenta (con tope)
        au, pa, fs, pal = hablar_turno(texto, quien, ritmo, os.path.join(tmp, f"{p['id']}-{k:03d}"), rnd, animo)
        T.append({"q": quien, "op": op, "a": au, "p": pa, "fs": fs, "ini": 0.0, "dentro": None, "pal": pal,
                  "e": (x.get("e", "") if isinstance(x, dict) else "")})

    # Reacciones cortas («b»): Germán (11-12): «las interrupciones siempre deben aplicarse al final de una frase y no en la
    # mitad». Por eso la reacción cae en la pausa entre dos frases del otro, que se alarga lo justo para que quepa.
    for k, t in enumerate(T):
        if t["op"] != "b":
            continue
        dueno = next((j for j in range(k - 1, -1, -1) if T[j]["op"] != "b"), None)
        if dueno is None or len(T[dueno]["fs"]) < 3:
            t["op"] = "r"          # turno corto: la reacción llega justo cuando el otro cierra su frase
            continue
        d = T[dueno]
        usados = {T[j]["dentro"] for j in range(len(T)) if T[j]["dentro"] is not None and j != k}
        libres = [i for i in range(len(d["p"])) if i not in usados and not d["fs"][i].endswith("?")] or list(range(len(d["p"])))
        i = min(libres, key=lambda i: abs(i - (len(d["p"]) - 1) / 2))
        d["p"][i] = max(d["p"][i], len(unir(t["a"], t["p"])) / SR + 0.16)
        t["dentro"], t["dueno"] = i, dueno

    intro = cortina(False, p["id"])
    fin_prev, ult = len(intro) / SR - 1.7, None    # la primera voz entra con el acorde final de la cortina
    for k, t in enumerate(T):
        if t["op"] == "b":
            continue
        d = largo(t["a"], t["p"])
        if t["op"] == "j" and ult is not None:          # juntos: los dos dicen lo mismo a la vez (despedida)
            ini = T[ult]["ini"]
        elif t["op"] == "r" and ult is not None:
            ini = fin_prev + rnd.uniform(0.02, 0.07)
        elif t["op"] == "i" and ult is not None:        # interrumpe solo al cierre de la frase: pisa la última sílaba
            ini = fin_prev - (rnd.uniform(0.10, 0.22) if DIALOGO else 0.14)
        elif DIALOGO and ult is not None:               # regla 278: silencios que cambian según la charla
            ini = fin_prev + pausa_entre(T[ult]["fs"], T[ult].get("e"), t.get("e"), rnd)
        else:
            ini = fin_prev + (rnd.uniform(0.12, 0.24) if T[ult]["fs"][-1].endswith("?") else rnd.uniform(0.05, 0.16)) if ult is not None else fin_prev
        t["ini"] = max(0.0, ini)
        fin_prev, ult = max(fin_prev, t["ini"] + d), k
    for t in T:
        if t["op"] == "b":
            d = T[t["dueno"]]
            antes = sum(len(a) for a in d["a"][:t["dentro"] + 1]) / SR + sum(d["p"][:t["dentro"]])
            t["ini"] = d["ini"] + antes + 0.06

    salida_c = cortina(True, p["id"])
    # Regla 232 (Germán, 11-12, 18:39): la cortina de cierre no puede entrar «muy fuerte de golpe encima de la voz»; debe
    # empezar «suavemente, sutilmente, de menos a más» mientras se despiden, «como quien va avisando que el programa se
    # está terminando», y subir cuando terminan. Entra bajo la despedida (desde «Muchas gracias por acompañarnos»), muy
    # baja y creciendo poco a poco; al callar las voces sube en 2 segundos a su volumen pleno.
    k_desp = next((k for k in range(len(T) - 1, max(-1, len(T) - 9), -1)
                   if re.search(r"gracias por acompañarnos|thank you so much for joining", " ".join(T[k]["fs"]), re.I)), max(0, len(T) - 5))
    lsal = len(salida_c) / SR
    ini_sal = max(T[k_desp]["ini"], fin_prev + 5.0 - lsal)      # al menos 5 s de música plena al final
    ini_sal = min(ini_sal, fin_prev + 0.35)
    tt = np.arange(len(salida_c)) / SR + ini_sal
    bajo = 0.05 + 0.10 * np.clip((tt - ini_sal) / max(0.5, fin_prev - ini_sal), 0, 1)       # 0,05 → 0,15 bajo la voz
    sube = np.clip((tt - fin_prev) / 2.0, 0, 1)                                              # y luego a 0,6 en 2 s
    gan_sal = (bajo + (0.6 - bajo) * (sube * sube * (3 - 2 * sube))).astype(np.float32)
    total = ini_sal + lsal + 0.3
    mezcla = np.zeros(int(total * SR) + SR, dtype=np.float32)
    mezcla[:len(intro)] += intro * 0.6
    for k, t in enumerate(T):
        a = unir(t["a"], t["p"])
        if t["op"] == "b":
            a = a * GANANCIA_REACCION
        s = int(t["ini"] * SR)
        mezcla[s:s + len(a)] += a
    s = int(ini_sal * SR)
    mezcla[s:s + len(salida_c)] += salida_c * gan_sal
    pico = float(np.max(np.abs(mezcla))) or 1.0
    mezcla = (mezcla / max(pico, 1.0)).astype(np.float32)
    crudo = os.path.join(tmp, f"{p['id']}.f32")
    mezcla.tofile(crudo)
    nombre = f"{p['id']}.{IDIOMA}" if p.get("idioma") else p["id"]
    final = os.path.join(salida, f"{nombre}.mp3")
    parcial = final + ".parcial.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "96k", parcial], check=True)
    os.replace(parcial, final)
    return {"id": p["id"], "idioma": IDIOMA, "voces": VOCES, "conductora": conductora_actual, "t": p["t"], "k": p.get("k", ""), "h": p.get("h", ""), "b": p.get("b", ""),
            "seg": round(len(mezcla) / SR, 2), "turnos": len(T), "marcas": [round(t["ini"], 2) for t in T],
            "g": [{"q": t["q"], "e": (x.get("e", "") if isinstance(x, dict) else ""), "t": turno(x)[1], "o": t["op"]}
                  for t, x in zip(T, p["g"])], "f": p.get("f", []),
            "w": [palabras_turno(t, turno(x)[1]) for t, x in zip(T, p["g"])]}


def palabras_turno(t, texto):
    """Regla 233 (Germán, 11-12, 18:42): para ir marcando en pantalla, con fondo dorado transparente, la palabra que el
    locutor va diciendo. → [[segundo desde el inicio del turno, índice de la palabra en texto.split()], ...]"""
    lista, pos = [], 0.0
    for j, a in enumerate(t["a"]):
        if j:
            pos += t["p"][j - 1]
        pal = t.get("pal") or []
        for s, w in (pal[j] if j < len(pal) else []):
            lista.append((pos + s, w))
        pos += len(a) / SR
    if not lista:
        return []
    idx = alinear([w for _, w in lista], texto)
    out = []
    for (s, _), i in zip(lista, idx):
        if not out or out[-1][1] != i:
            out.append([round(s, 2), i])
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("guion", help="archivo de guiones (lista) o carpeta datos/radio/AAAA-MM-DD con <id>.<idioma>.json")
    a.add_argument("--salida", required=True)
    a.add_argument("--solo", help="ids separados por coma")
    a.add_argument("--hasta", type=int, help="solo los primeros N turnos (muestras)")
    a.add_argument("--idioma", choices=["es", "en"], help="solo ese idioma")
    o = a.parse_args()
    if os.path.isdir(o.guion):          # regla 224: un archivo por programa e idioma
        progs = []
        for n in sorted(os.listdir(o.guion)):
            if n.endswith(".json") and n.count(".") == 2:
                p = json.load(open(os.path.join(o.guion, n), encoding="utf-8"))
                p["id"], p["idioma"] = n.split(".")[0], n.split(".")[1]
                progs.append(p)
    else:
        progs = json.load(open(o.guion, encoding="utf-8"))
    if o.idioma:
        progs = [p for p in progs if p.get("idioma", "es") == o.idioma]
    if o.hasta:
        for p in progs:
            p["g"] = p["g"][:o.hasta]
    if o.solo:
        progs = [p for p in progs if p["id"] in o.solo.split(",")]
    os.makedirs(o.salida, exist_ok=True)
    hechos, fallas = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for p in progs:
            try:
                hechos.append(programa(p, o.salida, tmp))
                if p.get("idioma"):   # ficha del episodio para el sitio (marcas, guion, fuentes)
                    if os.path.isdir(o.guion):
                        hechos[-1]["fecha"] = os.path.basename(o.guion.rstrip("/"))
                    json.dump(hechos[-1], open(os.path.join(o.salida, f"{p['id']}.{p['idioma']}.json"), "w", encoding="utf-8"), ensure_ascii=False)
                print(f"OK {p['id']}.{p.get('idioma', 'es')}: {hechos[-1]['seg']} s · turnos enteros {ESTAD['entero']}, frase a frase {ESTAD['frases']}, con ánimo {ESTAD.get('animo', 0)}")
            except Exception as ex:  # noqa: BLE001 — un programa caído no bota a los demás
                fallas.append(p["id"])
                print(f"FALLÓ {p['id']}: {ex}")
    fecha = os.path.basename(o.guion.rstrip("/")).replace("guiones-", "").replace(".json", "")
    json.dump({"fecha": fecha, "voces": VOCES, "motor": MOTOR, "programas": hechos, "fallas": fallas},
              open(os.path.join(o.salida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if not hechos else 0


if __name__ == "__main__":
    sys.exit(main())
