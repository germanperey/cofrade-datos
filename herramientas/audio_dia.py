"""Resumen en audio de Cofrade News (1 minuto 30 a 2 minutos, regla 420), para adjuntarlo al correo del día y compartirlo en Kit y Telegram.

27-11-2026 · Germán, con capturas del correo de la mañana: «no viene adjunto el audio con el resumen de las Noticias!!!». Eligió
un resumen de 2 a 3 minutos: las balas de «Lo que mueve la aguja hoy» y un titular de cada sección principal.

Cómo corre (GitHub Actions, .github/workflows/audio-dia.yml), apenas la tarea de la edición sube ediciones/Cofrade-News-AAAA-MM-DD.html:
  1) guion: arma el texto desde la edición publicada (solo lo que la edición dice), lo deja listo para leer en voz alta (cifras en
     palabras, siglas explicadas) y lo parte en trozos cortos -> datos/audio-guion/AAAA-MM-DD.json
  2) voz: pide a www.cofrad.es/audio/generar/AAAA-MM-DD/N?sha=<commit> la voz de cada trozo (Workers AI, MeloTTS en español),
     une las partes con ffmpeg en un MP3 liviano (mono, 64 kbps) y lo guarda en /tmp
  3) el flujo lo sube a la rama «audio» (solo los últimos 7 días, sin historial) como Cofrade-News-AAAA-MM-DD-resumen.mp3
La tarea de la edición lo baja de raw.githubusercontent.com y lo adjunta al correo (herramientas/correo_dia.py).
"""
import argparse
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Santiago")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITIO = "https://www.cofrad.es"
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
SECCIONES = (("economia", "En economía"), ("politica", "En política"), ("conflictos", "En el mundo"), ("emprendimiento", "En emprendimiento"),
             ("tecnologia", "En tecnología"), ("inmobiliario", "En vivienda"), ("deportes", "Y en deportes"))
MAX_PARTE = 260

# ---------- Regla 420 (19-12-2026, Germán 06:54): el resumen dura entre 1 minuto 30 y 2 minutos, en cada idioma ----------
# «la mayoría de los resúmenes duran entre 1 minuto y 1 minuto y medio... Debiera ser entre 1 minuto y medio a 2 minutos... que el
# resumen noticioso sea más detallado o al menos más completo». Medido del 12 al 18-12: español 84 a 106 s, inglés 63 a 101 s,
# francés 66 a 96 s. Antes el largo dependía de cuántas secciones traía la edición; ahora se elige cuántas noticias leer para apuntar
# a 1:48 con el ritmo real de cada voz (letras por segundo), que se aprende solo cada día en datos/audio-ritmo.json. Cada idioma
# elige su propia cantidad (el inglés y el francés hablan más rápido que el español, así que leen más noticias).
SEG_MIN, SEG_MAX, SEG_META = 90, 120, 108
MAX_FRASES_FUENTE = 16          # tope del traductor del sitio (sitio/modulos/audio_dia.js)
ARCHIVO_RITMO = os.path.join(RAIZ, "datos", "audio-ritmo.json")
RITMO_INICIAL = {"es": 16.8, "en": 19.0, "pt": 17.5, "fr": 21.0, "de": 18.5}   # letras por segundo (español medido 12-18 dic)


def leer_ritmo():
    r = dict(RITMO_INICIAL)
    try:
        for l, v in json.load(open(ARCHIVO_RITMO, encoding="utf-8")).get("ritmo", {}).items():
            if isinstance(v, (int, float)) and 8 <= v <= 35:   # «en» = Google; «en-ms» = Microsoft (respaldo)
                r[l] = float(v)
    except (OSError, ValueError, AttributeError):
        pass
    return r


def guardar_ritmo(l, letras, seg):
    """Aprende el ritmo real de la voz de un idioma (media móvil: mitad lo nuevo, mitad lo anterior)."""
    if not (45 <= seg <= 300 and letras > 200):
        return
    medido = letras / seg
    try:
        datos = json.load(open(ARCHIVO_RITMO, encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    ritmo = datos.get("ritmo", {})
    previo = ritmo.get(l, RITMO_INICIAL.get(l.split("-")[0], 16.8))
    ritmo[l] = round(0.5 * previo + 0.5 * medido, 2)
    datos["ritmo"] = ritmo
    datos.setdefault("ultimo", {})[l] = {"letras": letras, "seg": round(seg, 1), "fecha": dt.datetime.now(TZ).date().isoformat()}
    os.makedirs(os.path.dirname(ARCHIVO_RITMO), exist_ok=True)
    json.dump(datos, open(ARCHIVO_RITMO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"RITMO {l.upper()}: {medido:.1f} letras/s medido · queda {ritmo[l]:.1f}")


def elegir_cantidad(largo_de, n, ritmo):
    """Cuántos titulares leer (0..n) para quedar lo más cerca de SEG_META sin pasar de SEG_MAX (con 3 s de margen).
    largo_de(k) da las letras del texto con k titulares."""
    mejor, mejor_dif = 0, None
    for k in range(n + 1):
        seg = largo_de(k) / ritmo
        if seg > SEG_MAX - 3 and k > 0:
            break
        dif = abs(seg - SEG_META)
        if mejor_dif is None or dif < mejor_dif:
            mejor, mejor_dif = k, dif
    return mejor

# ---------- cifras en palabras (español de Chile) ----------
_U = ("cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece", "catorce",
      "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés", "veinticuatro",
      "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve")
_D = ("", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa")
_C = ("", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos", "seiscientos", "setecientos", "ochocientos", "novecientos")


def _menor_mil(n):
    if n == 0:
        return ""
    if n == 100:
        return "cien"
    c, r = divmod(n, 100)
    out = [_C[c]] if c else []
    if r:
        out.append(_U[r] if r < 30 else _D[r // 10] + (" y " + _U[r % 10] if r % 10 else ""))
    return " ".join(out)


def _apocope(t):
    """«veintiuno» -> «veintiún» y «uno» -> «un» delante de mil, millones o un sustantivo."""
    return re.sub(r"veintiuno$", "veintiún", re.sub(r"(?<!veinti)uno$", "un", t))


def en_letras(n):
    """Entero a palabras: 1037 -> «mil treinta y siete»; 2026 -> «dos mil veintiséis»; 51000000000 -> «cincuenta y un mil millones»."""
    if n < 0:
        return "menos " + en_letras(-n)
    if n < 30:
        return _U[n]
    partes = []
    millones, resto = divmod(n, 1_000_000)
    if millones:
        if millones == 1:
            partes.append("un millón")
        else:
            partes.append(_apocope(en_letras(millones)) + " millones")
    miles, unidades = divmod(resto, 1000)
    if miles:
        partes.append("mil" if miles == 1 else _apocope(_menor_mil(miles)) + " mil")
    if unidades:
        partes.append(_menor_mil(unidades))
    return " ".join(partes).replace("mil millones millones", "mil millones")


def _numero(s):
    """«1.037,91» -> «mil treinta y siete coma noventa y uno»; «4,6» -> «cuatro coma seis»; «0,05» -> «cero coma cero cinco»."""
    ent, _, dec = s.partition(",")
    txt = en_letras(int(ent.replace(".", "")))
    if dec:
        ceros = len(dec) - len(dec.lstrip("0"))
        txt += " coma " + " ".join(["cero"] * ceros + ([en_letras(int(dec))] if dec.strip("0") else []))
    return txt


def _plata(cifra, escala, moneda):
    """«1.037,91» pesos -> «1.037 pesos con 91 centavos»; «80» millones de dólares -> «80 millones de dólares»."""
    ent, _, dec = cifra.partition(",")
    if escala:
        return f"{cifra} {escala}{' de' if escala != 'mil' else ''} {moneda}"
    if dec and dec.strip("0"):
        return f"{ent} {moneda} con {int(dec[:2].ljust(2, '0'))} centavos"
    return f"{ent} {moneda}"


SIGLAS = (
    (r"\bTDLC\b", "Tribunal de Defensa de la Libre Competencia"), (r"\bFNE\b", "Fiscalía Nacional Económica"),
    (r"\bIPSA\b", "Ipsa"), (r"\bIMACEC\b", "Imacec"), (r"\bIPC\b", "i pe ce"), (r"\bUF\b", "uéfe"), (r"\bUTM\b", "u te eme"),
    (r"\bTPM\b", "tasa de política monetaria"), (r"\bPIB\b", "pib"), (r"\bEE\. ?UU\.", "Estados Unidos"), (r"\bIA\b", "inteligencia artificial"),
    (r"\bCorfo\b", "Corfo"), (r"\bMinvu\b", "Minvu"), (r"\bkm\b", "kilómetros"), (r"\bvs\.?\b", "contra"), (r"\bN\.º\s*", "número "),
    (r"\bSr\.", "señor"), (r"\bSra\.", "señora"), (r"\bDr\.", "doctor"),
)


def hablar(t):
    """Texto de la edición -> texto para leer en voz alta (sin símbolos, cifras en palabras)."""
    t = H.unescape(t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[«»“”\"]", "", t).replace("…", ".").replace("·", ",")
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    for a, b in SIGLAS:
        t = re.sub(a, b, t)
    t = re.sub(r"US\$\s?(\d[\d.]*(?:,\d+)?)(?:\s*(mil millones|millones|millón|mil))?", lambda m: _plata(m.group(1), m.group(2), "dólares"), t)
    t = re.sub(r"\$\s?(\d[\d.]*(?:,\d+)?)(?:\s*(mil millones|millones|millón|mil))?(?:\s+(?:de\s+)?pesos)?", lambda m: _plata(m.group(1), m.group(2), "pesos"), t)
    t = re.sub(r"(\d)\s?%", r"\1 por ciento", t)
    t = re.sub(r"(?<![\w,.])([+\-−])(?=\d)", lambda m: "más " if m.group(1) == "+" else "menos ", t)
    t = re.sub(r"\b(\d{1,2})-(\d{1,2})\b(?!\d)", lambda m: f"{en_letras(int(m.group(1)))} a {en_letras(int(m.group(2)))}", t)   # marcadores 1-2
    t = re.sub(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", lambda m: _numero(m.group(0)), t)
    t = re.sub(r"\b(veinti)uno(?= mil\b| [a-záéíóúñ]+s\b)", r"\1ún", t)
    t = re.sub(r"\buno(?= mil\b| (?!por\b|coma\b)[a-záéíóúñ]+s\b)", "un", t)
    # regla 404: «ochenta y una viviendas», no «ochenta y un» (femenino en -as; los masculinos en -as quedan fuera)
    t = re.sub(r"\b(y |veinti)[uú]n (?!(?:días|mapas|planetas|problemas|sistemas|programas|temas|idiomas|dramas|poemas|climas|esquemas)\b)([a-záéíóúñ]+as)\b",
               lambda m: m.group(1) + ("una " if m.group(1) == "y " else "una ") + m.group(2), t)
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t if re.search(r"[.!?]$", t) else t + "."


# ---------- guion desde la edición ----------
def _texto(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _clave(s):
    return re.sub(r"[\W_]+", "", s.lower())[:28]


# Regla 404 (18-12-2026, Germán 08:08: «hay noticias que se repiten... ese resumen de 2 minutos tiene que ser sumamente bien
# estructurado... para que pueda detallar el máximo de noticias importantes»). Antes se comparaban las primeras letras («La SMA formuló…»
# contra «SMA formula…» no calzaba) y la noticia salía dos veces. Ahora se comparan las palabras con contenido (sin tildes ni conjugación
# fina): si comparten la mitad o más, es la misma noticia. Si el primer titular de una sección ya se dijo, se toma el siguiente de esa
# sección, así cada sección aporta una noticia nueva. Y el audio no lee las fuentes entre paréntesis (ahorra tiempo; están en el sitio).
_VACIAS = set("""para como tras sobre entre desde hasta este esta estos estas pero porque cuando donde cual cuales hace hacia
segun según durante ante bajo contra hoy ayer viernes lunes martes miercoles jueves sabado domingo años mas más sus los las del
una uno unos unas por con sin que""".split())


def _sin_tildes(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _palabras(t):
    return {w[:6] for w in re.findall(r"[a-z0-9]+", _sin_tildes(t)) if len(w) >= 4 and w not in _VACIAS}


def misma_noticia(a, b):
    A, B = _palabras(a), _palabras(b)
    if not A or not B:
        return False
    return len(A & B) / min(len(A), len(B)) >= 0.5


def sin_fuente(t):
    """«… (La Tercera (Pulso)). + Diario Financiero» → «…»: quita la fuente del final, con paréntesis anidados."""
    t = re.sub(r"\s*\+\s*[^()]*$", "", t.strip()).strip()
    for _ in range(4):
        t2 = t.rstrip(" .")
        if not t2.endswith(")"):
            break
        n, i = 0, len(t2) - 1
        while i >= 0:
            n += t2[i] == ")"
            n -= t2[i] == "("
            if n == 0:
                break
            i -= 1
        if i <= 0:
            break
        t = t2[:i].rstrip()
    return t.rstrip(" .,;:")


def leer_edicion(ed):
    m = re.search(r'<section class="tres">(.*?)</section>', ed, re.S)
    balas = []
    for x in (re.findall(r"<li>(.*?)</li>", m.group(1), re.S) if m else []):
        b = _texto(x)
        if b and not any(misma_noticia(sin_fuente(b), sin_fuente(o)) for o in balas):
            balas.append(b)
    balas = balas[:5]
    titulares = []
    dichas = [sin_fuente(b) for b in balas]
    secciones = []
    for sid, intro in SECCIONES:
        s = re.search(r'<section[^>]*\bid="' + sid + r'"[^>]*>(.*?)</section>', ed, re.S)
        if s:
            lista = [_texto(li) for li in re.findall(r"<li[^>]*>\s*<strong>(.*?)</strong>", s.group(1), re.S)[:8]]
            secciones.append((sid, intro, [t for t in lista if t and len(t) <= 400]))
    # Regla 420: en rondas (primero una noticia de cada sección, después la segunda, después la tercera), sin repetir ninguna
    for ronda in range(3):
        for sid, intro, lista in secciones:
            if len(balas) + len(titulares) >= MAX_FRASES_FUENTE:
                break
            for t in lista:
                if not any(misma_noticia(t, d) for d in dichas):
                    titulares.append((intro if ronda == 0 else otra_vez(intro), t, sid))
                    dichas.append(t)
                    break
    return balas, titulares


def otra_vez(intro):
    """«En economía» → «También en economía»; «Y en deportes» → «También en deportes»."""
    s = intro[2:] if intro.startswith("Y ") else intro
    return "También " + s[0].lower() + s[1:]


def fecha_larga(f):
    d = dt.date.fromisoformat(f)
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def frases_es(f, balas, titulares):
    frases = [f"Buenos días. Este es el resumen en audio de Cofrade News, del {fecha_larga(f)}."]
    if balas:
        frases.append("Lo que mueve la aguja hoy.")
        frases += [hablar(sin_fuente(b)) for b in balas]
    if titulares:
        frases.append("Además, en las secciones de hoy.")
        frases += [hablar(f"{intro}: {t}") for intro, t, _ in titulares]
    frases.append("La edición completa, con gráficos y todas sus fuentes, está en cofrad punto es. Que tengas un muy buen día.")
    return frases


def armar_guion(ed, f):
    balas, candidatos = leer_edicion(ed)
    if not balas and not candidatos:
        raise SystemExit("La edición no trae «Lo que mueve la aguja hoy» ni titulares: no hay guion.")
    # Regla 420: el español lee tantos titulares como hagan falta para durar cerca de 1:48 (entre 1:30 y 2:00)
    ritmo = leer_ritmo()["es"]
    k = elegir_cantidad(lambda n: len(" ".join(frases_es(f, balas, candidatos[:n]))), len(candidatos), ritmo)
    titulares = candidatos[:k]
    frases = frases_es(f, balas, titulares)
    texto = " ".join(frases)
    # 12-12-2026 (regla 259): frases de origen, sin pasar a palabras, para traducir el resumen a EN, PT, FR y DE
    sin_medio = lambda t: re.sub(r"\s*\([^()]*\)\s*(?:\+\s*[^.]*)?\.?\s*$", "", t).strip()   # sin «(La Tercera · Política) + …»
    # La fuente lleva TODOS los candidatos (el sitio los traduce); cada idioma elige cuántos leer según su propio ritmo.
    fuente = {"balas": [sin_medio(b) for b in balas], "titulares": [[sid, sin_medio(t)] for _, t, sid in candidatos],
              "es_titulares": k}
    return {"fecha": f, "texto": texto, "palabras": len(texto.split()), "partes": partir(frases), "fuente": fuente,
            "segundos_estimados": round(len(texto) / ritmo)}


def partir(frases, tope=MAX_PARTE):
    """Trozos cortos para la voz: frases enteras de hasta `tope` letras; una frase más larga se corta en sus comas."""
    piezas = []
    for fr in frases:
        if len(fr) <= tope:
            piezas.append(fr)
            continue
        actual = ""
        for trozo in re.split(r"(?<=,)\s+", fr):
            if actual and len(actual) + 1 + len(trozo) > tope:
                piezas.append(actual)
                actual = trozo
            else:
                actual = (actual + " " + trozo).strip()
        if actual:
            piezas.append(actual)
    out, actual = [], ""
    for p in piezas:
        if actual and len(actual) + 1 + len(p) > tope:
            out.append(actual)
            actual = p
        else:
            actual = (actual + " " + p).strip()
    if actual:
        out.append(actual)
    return [p[:400] for p in out]


def huella(guion):
    return hashlib.sha256(json.dumps(guion["partes"], ensure_ascii=False).encode()).hexdigest()[:16]


# ---------- voz ----------
# 10-12-2026 · Regla 177 (Germán, con 10 correos de GitHub: «Audio del día» falló el 06, 07 y 08-12 en el paso «Voz»). Causa: la voz de
# Workers AI (Aura-2) se queda sin el cupo gratis de 10.000 neuronas diarias, que comparten el audio, las traducciones y la curaduría.
# Respaldo gratis, sin claves: si Aura-2 no entrega TODOS los trozos, el resumen completo se hace con la voz neuronal de Microsoft
# (edge-tts, es-CL-LorenzoNeural, voz de hombre chilena), siempre una sola voz por audio. Solo si las dos fallan, el paso falla.
VOZ_RESPALDO = "es-CL-LorenzoNeural"
# 10-12-2026 · Regla 178 (Germán: «Apliquemos la voz gratuita de Microsoft, pero sólo para el resumen diario que le envías a los
# suscriptores»). El resumen se hace primero con Microsoft (edge-tts) en voz de mujer chilena, por la regla del 04-12-2026 («la voz del
# boletín siempre debe ser femenina»). Workers AI (Aura-2) queda de respaldo. La voz «Escuchar la edición» del sitio no cambia.
VOZ_PRINCIPAL = "es-CL-CatalinaNeural"


def voz_respaldo(partes, tmp, voz=VOZ_RESPALDO):
    """Genera cada trozo con edge-tts. → lista de rutas MP3. Lanza RuntimeError si no se puede."""
    try:
        import asyncio
        import edge_tts
    except ImportError as ex:
        raise RuntimeError("edge-tts no está instalado") from ex

    try:   # regla 267: nombres de personas, marcas y empresas como suenan (Miléi, no Mílei)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import pronunciacion as _PRN
    except ImportError:
        _PRN = None

    async def una(texto, ruta):
        if _PRN:
            texto = _PRN.aplicar(texto, voz[:2])
        for _ in range(3):
            try:
                await edge_tts.Communicate(texto, voz).save(ruta)
                if os.path.getsize(ruta) > 2000:
                    return
            except Exception:   # noqa: BLE001 — se reintenta
                pass
            await asyncio.sleep(3)
        raise RuntimeError(f"edge-tts no devolvió audio para: {texto[:60]}")

    rutas = []
    for k, t in enumerate(partes):
        r = os.path.join(tmp, f"r{k:02d}.mp3")
        asyncio.run(una(t, r))
        rutas.append(r)
    return rutas


# ---------- 13-12-2026 · Regla 280: el resumen diario con la voz de Google (Gemini TTS, capa gratis) ----------
# Germán, 13:05: «para los créditos gratis de Google que otorgan 4 o 5 episodios diarios lo podemos utilizar para el Resumen diario».
# La capa gratis de Gemini TTS da muy pocos pedidos al día (unos 10, reportado en el foro de Google), así que se gasta UN pedido por
# idioma (5 al día: es, en, pt, fr, de) y nunca se reintenta: si Google no responde, si se acabó el cupo o si el audio no calza con el
# texto, ese idioma sale con la voz de Microsoft de siempre. Sin la clave GEMINI_API_KEY no se intenta: todo queda como antes.
GEMINI_MODELO = os.environ.get("GEMINI_TTS_MODELO", "gemini-3.8-flash-tts")
GEMINI_VOZ = os.environ.get("GEMINI_TTS_VOZ", "Sulafat")      # «Warm» en la lista oficial de voces de Google: cálida, de mujer
GEMINI_ESTILO = {
    "es": "locutora de radio matinal, cálida, cercana y sonriente, ritmo ágil y natural, español latinoamericano",
    "en": "warm, friendly morning radio host, smiling, natural brisk pace",
    "pt": "locutora de rádio matinal, calorosa, próxima e sorridente, ritmo ágil e natural, português do Brasil",
    "fr": "animatrice de radio matinale, chaleureuse, proche et souriante, rythme vif et naturel",
    "de": "warmherzige, freundliche Radiomoderatorin am Morgen, lächelnd, natürliches, zügiges Tempo",
}
GEMINI_PAUSA = {"t": 0.0}
# Regla 427 (19-12-2026, Germán: «la voz del resumen en portugués es perfecta, pero debe ser levemente más lenta»). Se frena el audio ya
# grabado sin cambiar el tono (atempo de ffmpeg). El ritmo aprendido (regla 420) se mide sobre el audio final, así el largo se ajusta solo.
TEMPO = {"pt": 0.93, "fr": 0.97, "de": 0.97}   # fr: Germán 19-12-2026 12:54, «la voz en francés debe hablar un 3 % más lento»; de: Germán 20-12-2026 11:06, «la voz tiene que ser un 3% más lenta, porque el alemán de por sí es un idioma complicado»


# Regla 490 (21-12-2026, Germán: «el audio en inglés del resumen, le vamos a bajar la velocidad 2% [...] solamente de la voz de pago»).
# Solo la voz de Google (Sulafat); el respaldo de Microsoft no cambia. El video toma sus tiempos de este mismo MP3, así que va a la par.
TEMPO_GOOGLE = {"en": 0.98}


def filtro_tempo(idioma, resto, google=False):
    t = TEMPO.get(idioma.split("-")[0], 1.0)
    if google:
        t = TEMPO_GOOGLE.get(idioma.split("-")[0], t)
    return (f"atempo={t}," if t != 1.0 else "") + resto


def claves_voz():
    """Regla 491 (21-12-2026, Germán: pago para lo complejo, gratis para lo rutinario): la voz usa primero la llave de pago, si existe."""
    out = [os.environ.get(n, "").strip() for n in ("GEMINI_API_KEY_PAGO", "GEMINI_API_KEY")]
    return [c for c in out if c]


def voz_gemini(texto, idioma, salida_mp3, titulo, palabras=None):
    """Un solo pedido a Gemini TTS con el texto completo. → True si dejó un MP3 bueno en salida_mp3; False si hay que usar
    Microsoft. Nunca lanza error: el resumen no puede quedar sin audio por culpa de esta voz."""
    import base64, time
    if idioma.split("-")[0] == "es":   # regla 429: «Schalper» se dice «Chalper»
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import pronunciacion as _PRN
            texto = _PRN.sh_ch(texto)
        except ImportError:
            pass
    claves = claves_voz()
    if not claves or os.environ.get("RESUMEN_GEMINI", "1") == "0":
        return False
    espera = GEMINI_PAUSA["t"] + 22 - time.time()          # la capa gratis permite 3 pedidos por minuto
    if espera > 0:
        time.sleep(espera)
    GEMINI_PAUSA["t"] = time.time()
    cuerpo = {"model": GEMINI_MODELO,
              "input": [{"type": "user_input", "content": [{"type": "text", "text": texto,
                                                            "annotations": [{"type": "speech_metadata", "style": GEMINI_ESTILO.get(idioma, GEMINI_ESTILO["en"])}]}]}],
              "response_format": {"type": "audio"},
              "generation_config": {"speech_config": [{"voice": GEMINI_VOZ}]}}
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                                     data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                     headers={"x-goog-api-key": claves[0], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                j = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as ex:
            if len(claves) < 2:
                raise
            print(f"AVISO Gemini {idioma}: la llave de pago respondió {ex.code} · se prueba la gratuita")
            req.add_header("x-goog-api-key", claves[1])
            with urllib.request.urlopen(req, timeout=240) as r:
                j = json.loads(r.read().decode("utf-8"))
        datos = [c.get("data") for st in j.get("steps", []) if st.get("type") == "model_output"
                 for c in st.get("content", []) if c.get("type") == "audio" and c.get("data")]
        if not datos:
            print(f"AVISO Gemini {idioma}: respuesta sin audio · se usa Microsoft")
            return False
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "g.wav")
            open(wav, "wb").write(base64.b64decode(datos[-1]))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-af", filtro_tempo(idioma, "loudnorm=I=-16:TP=-1.5:LRA=11", google=True), "-ac", "1", "-ar", "24000",
                            "-b:a", "64k", "-metadata", f"title={titulo}", "-metadata", "artist=Cofrade News", "-metadata", "album=Cofrade News",
                            "-metadata", f"comment=voz: Google Gemini · {GEMINI_VOZ}", salida_mp3], check=True)
        seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", salida_mp3],
                                   capture_output=True, text=True, check=True).stdout.strip() or 0)
        n = palabras or len(texto.split())
        esperado = n / 2.6 / TEMPO_GOOGLE.get(idioma, TEMPO.get(idioma, 1.0))                               # unas 155 palabras por minuto
        if not (45 <= seg <= 300 and 0.6 * esperado <= seg <= 1.6 * esperado):
            print(f"AVISO Gemini {idioma}: duró {seg:.0f} s para {n} palabras (se esperaban unos {esperado:.0f} s) · se usa Microsoft")
            os.remove(salida_mp3)
            return False
        print(f"GEMINI {idioma.upper()} LISTO · {seg:.0f} segundos · voz {GEMINI_VOZ}")
        return True
    except Exception as ex:   # noqa: BLE001
        cuerpo_err = ex.read().decode("utf-8", "replace")[:200] if hasattr(ex, "read") else ""
        print(f"AVISO Gemini {idioma}: {type(ex).__name__}: {ex} {cuerpo_err} · se usa Microsoft")
        try:
            os.remove(salida_mp3)
        except OSError:
            pass
        return False


def generar_voz(f, sha, salida, intentos=2):
    """Pide al sitio la voz de cada trozo del guion (un MP3 por trozo) y los une en un solo MP3 liviano."""
    guion = json.load(open(os.path.join(RAIZ, "datos", "audio-guion", f"{f}.json"), encoding="utf-8"))
    if voz_gemini(guion["texto"], "es", salida, f"Cofrade News · resumen del {fecha_larga(f)}", guion.get("palabras")):   # regla 280
        seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", salida],
                                   capture_output=True, text=True, check=True).stdout.strip() or 0)
        guardar_ritmo("es", len(guion["texto"]), seg)   # regla 420 (voz de Google)
        return seg
    with tempfile.TemporaryDirectory() as tmp:
        lista = os.path.join(tmp, "lista.txt")
        try:
            rutas = voz_respaldo(guion["partes"], tmp, VOZ_PRINCIPAL)
            voz = f"Microsoft · {VOZ_PRINCIPAL}"
        except RuntimeError as ex:
            print(f"AVISO: la voz de Microsoft no respondió ({ex}) · se usa Workers AI (Aura-2)")
            try:
                rutas = voz_sitio(f, sha, guion, tmp, intentos)
            except SystemExit as ex2:
                raise SystemExit(f"Ninguna voz respondió. Microsoft: {ex} · Workers AI: {ex2}") from ex2
            voz = "Workers AI · Aura-2"
        with open(lista, "w") as L:
            for r in rutas:
                L.write(f"file '{r}'\n")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-ac", "1", "-ar", "24000", "-b:a", "64k",
                        "-metadata", f"title=Cofrade News · resumen del {fecha_larga(f)}", "-metadata", "artist=Cofrade News",
                        "-metadata", "album=Cofrade News", "-metadata", f"comment=voz: {voz}", salida], check=True)
    seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", salida],
                               capture_output=True, text=True, check=True).stdout.strip() or 0)
    print(f"AUDIO LISTO {salida} · {os.path.getsize(salida):,} bytes · {seg:.0f} segundos · {len(guion['partes'])} partes · voz: {voz}")
    if voz.startswith("Microsoft"):
        guardar_ritmo("es-ms", len(guion["texto"]), seg)   # regla 420 (voz de respaldo)
    return seg


def voz_sitio(f, sha, guion, tmp, intentos=2):
    """Pide al sitio la voz de cada trozo (Workers AI). → lista de rutas MP3; SystemExit si un trozo no sale."""
    rutas = []
    for k in range(len(guion["partes"])):
        url, datos, ultimo = f"{SITIO}/audio/generar/{f}/{k}?sha={sha}", b"", ""
        for _ in range(intentos):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "cofrade-datos-audio/1.0"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    datos = r.read() if r.headers.get("Content-Type", "").startswith("audio/") else b""
                if len(datos) > 2000:
                    break
                ultimo = "respuesta sin audio"
            except Exception as ex:   # noqa: BLE001
                cuerpo = ex.read().decode("utf-8", "replace")[:200] if hasattr(ex, "read") else ""
                ultimo = f"{type(ex).__name__}: {ex} {cuerpo}"
        else:
            raise SystemExit(f"La voz no respondió en el trozo {k + 1}: {ultimo}")
        p = os.path.join(tmp, f"p{k:02d}.mp3")
        open(p, "wb").write(datos)
        rutas.append(p)
    return rutas


# ---------- 12-12-2026 · regla 259: el mismo resumen en inglés, portugués, francés y alemán ----------
# Germán: «falta agregar la misma versión en los otros 4 idiomas (para que los extranjeros también puedan escucharlo en su idioma)».
# Las noticias se traducen en el sitio (/audio/traducir, con la misma memoria de traducciones que la edición); las frases fijas van
# escritas aquí a mano. Voz femenina nativa de Microsoft (edge-tts, gratis) en cada idioma (regla del 04-12-2026: voz de mujer).
IDIOMAS_AUDIO = {
    "en": {"voz": "en-US-EmmaNeural", "loc": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
           "mes": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
           "fecha": "{dia}, {mes} {d}", "hola": "Good morning. This is the Cofrade News audio summary for {fecha}.", "aguja": "What moves the needle today.",
           "ademas": "Also in today's sections.", "chau": "The full edition, with charts and all its sources, is at cofrad dot es. Have a great day.",
           "sec": {"economia": "In the economy", "politica": "In politics", "emprendimiento": "In entrepreneurship", "tecnologia": "In technology", "inmobiliario": "In housing", "deportes": "And in sports"}},
    "pt": {"voz": "pt-BR-FranciscaNeural", "loc": ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"),
           "mes": ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"),
           "fecha": "{dia}, {d} de {mes}", "hola": "Bom dia. Este é o resumo em áudio do Cofrade News de {fecha}.", "aguja": "O que move o ponteiro hoje.",
           "ademas": "Além disso, nas seções de hoje.", "chau": "A edição completa, com gráficos e todas as fontes, está em cofrad ponto es. Tenha um ótimo dia.",
           "sec": {"economia": "Na economia", "politica": "Na política", "emprendimiento": "No empreendedorismo", "tecnologia": "Na tecnologia", "inmobiliario": "Na habitação", "deportes": "E nos esportes"}},
    "fr": {"voz": "fr-FR-DeniseNeural", "loc": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
           "mes": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"),
           "fecha": "{dia} {d} {mes}", "hola": "Bonjour. Voici le résumé audio de Cofrade News du {fecha}.", "aguja": "Ce qui fait bouger les choses aujourd’hui.",
           "ademas": "Et aussi, dans les rubriques du jour.", "chau": "L’édition complète, avec les graphiques et toutes les sources, est sur cofrad point es. Excellente journée.",
           "sec": {"economia": "En économie", "politica": "En politique", "emprendimiento": "Côté entrepreneuriat", "tecnologia": "En technologie", "inmobiliario": "Côté logement", "deportes": "Et en sport"}},
    "de": {"voz": "de-DE-KatjaNeural", "loc": ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"),
           "mes": ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"),
           "fecha": "{dia}, {d}. {mes}", "hola": "Guten Morgen. Das ist die Audio-Zusammenfassung von Cofrade News vom {fecha}.", "aguja": "Was heute bewegt.",
           "ademas": "Außerdem in den heutigen Rubriken.", "chau": "Die vollständige Ausgabe mit Grafiken und allen Quellen finden Sie auf cofrad punkt es. Einen schönen Tag noch.",
           "sec": {"economia": "Wirtschaft", "politica": "Politik", "emprendimiento": "Unternehmertum", "tecnologia": "Technologie", "inmobiliario": "Wohnen", "deportes": "Und Sport"}},
}


def fecha_idioma(f, l):
    d, I = dt.date.fromisoformat(f), IDIOMAS_AUDIO[l]
    return I["fecha"].format(dia=I["loc"][d.weekday()], mes=I["mes"][d.month - 1], d=d.day)


def ritmo_de(clave):
    r = leer_ritmo()
    return r.get(clave, r.get(clave.split("-")[0], 16.8))


def guion_idioma(f, l, tr, k=None, clave=None):
    """Frases del resumen en el idioma l, con las noticias traducidas que devolvió el sitio (tr). k = cuántos titulares leer
    (regla 420: si no se dice, los elige según el ritmo de la voz de ese idioma para durar entre 1:30 y 2:00)."""
    I = IDIOMAS_AUDIO[l]
    frases = [I["hola"].format(fecha=fecha_idioma(f, l))]
    balas = [sin_fuente(b) for b in tr.get("balas", []) if b and b.strip()]   # regla 423: sin «(La Tercera) + …» al final, igual que en español
    balas = [b for b in balas if b]
    tit = [(I["sec"].get(sid, ""), t.strip()) for sid, t in tr.get("titulares", []) if t and t.strip()]
    if k is None:
        k = elegir_cantidad(lambda n: len(" ".join(guion_idioma(f, l, tr, n))), len(tit), ritmo_de(clave or l))
    tit = tit[:k]
    if balas:
        frases.append(I["aguja"])
        frases += [b if b.endswith((".", "!", "?")) else b + "." for b in balas]
    if tit:
        frases.append(I["ademas"])
        frases += [(f"{s}: {t}" if s else t) + ("" if t.endswith((".", "!", "?")) else ".") for s, t in tit]
    frases.append(I["chau"])
    return partir(frases)


NOMBRE_IDIOMA = {"en": "inglés", "pt": "portugués de Brasil", "fr": "francés", "de": "alemán"}


def traducir_gemini(frases, l):
    """Regla 423: respaldo cuando la traducción del sitio no llega (Workers AI sin cupo: el sitio responde 503). Traduce con el modelo
    de texto de Gemini (cupo aparte del de la voz) todas las frases que falten, de una vez, y conserva cifras y nombres."""
    clave = os.environ.get("GEMINI_API_KEY", "")
    if not clave or not frases:
        return {}
    import time
    import urllib.request
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": clave})
        with urllib.request.urlopen(req, timeout=30) as r:
            ms = json.loads(r.read().decode("utf-8")).get("models") or []
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ia_gratis   # regla 484: todos los modelos flash (los lite y preview al final), no solo los 3 más nuevos
        ok = ia_gratis.modelos_gemini(clave)
    except Exception as ex:   # noqa: BLE001
        print(f"  Gemini (lista de modelos): {type(ex).__name__} {str(ex)[:120]}")
        return {}
    pedido = (f"Traduce al {NOMBRE_IDIOMA[l]} cada frase de este arreglo JSON (noticias de un diario chileno, para leer en voz alta). "
              "Mantén exactas las cifras, fechas, porcentajes, montos y nombres propios; no agregues ni quites información; tono de noticiero. "
              "Responde solo un arreglo JSON de textos, en el mismo orden y con la misma cantidad de elementos.\n" + json.dumps(frases, ensure_ascii=False))
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": pedido}]}], "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    for modelo in ok:
        for intento in range(2):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent", data=json.dumps(cuerpo).encode("utf-8"),
                                             method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    j = json.loads(r.read().decode("utf-8"))
                t = "".join(x.get("text", "") for x in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
                out = json.loads(t)
                if isinstance(out, list) and len(out) == len(frases) and all(isinstance(x, str) and x.strip() for x in out):
                    cif = lambda x: sorted(re.findall(r"\d+", x))   # noqa: E731  (las cifras deben ser las mismas)
                    malas = [i for i, (a, b) in enumerate(zip(frases, out)) if cif(a) != cif(b)]
                    if malas:
                        print(f"  Gemini {l}: {len(malas)} frase(s) con cifras distintas; se descartan")
                    return {a: b.strip() for i, (a, b) in enumerate(zip(frases, out)) if i not in malas}
            except urllib.error.HTTPError as ex:
                print(f"  Gemini {modelo} {l}: HTTP {ex.code}")
                if ex.code in (404, 429):
                    break   # cupo del día agotado o modelo retirado: el siguiente, sin esperar
            except Exception as ex:   # noqa: BLE001
                print(f"  Gemini {modelo} {l}: {type(ex).__name__} {str(ex)[:120]}")
            time.sleep(15 + 15 * intento)
    return {}


# Regla 480 (21-12-2026, Germán 10:05 «Corregir urgente!!!... Parece que los Agentes están durmiendo»): el resumen en francés no salió
# porque el sitio (cupo diario de la IA de Cloudflare) y Gemini (429) se agotaron a la vez. Tercer respaldo: modelos abiertos de Helsinki-NLP
# (Apache 2.0) que corren en la máquina de GitHub, sin cupo ni costo. Portugués no tiene modelo directo español→portugués: queda en los dos primeros.
OPUS_MT = {"en": "Helsinki-NLP/opus-mt-es-en", "fr": "Helsinki-NLP/opus-mt-es-fr", "de": "Helsinki-NLP/opus-mt-es-de"}


# Regla 481 (21-12-2026): el respaldo de la regla 480 nunca funcionó. Los modelos Helsinki-NLP solo traen pytorch_model.bin en formato
# antiguo (anterior a PyTorch 1.6) y transformers moderno lo carga con weights_only=True, que lo rechaza (UnpicklingError). Si eso pasa,
# se baja el mismo archivo del repositorio oficial y se carga a mano (fuente fija y de confianza: solo los 3 repos de OPUS_MT).
def cargar_marian(clase, repo):
    try:
        return clase.from_pretrained(repo)
    except Exception as ex:   # noqa: BLE001
        if "weights_only" not in str(ex) and "Unpickl" not in type(ex).__name__:
            raise
    if repo not in OPUS_MT.values():
        raise ValueError(f"repo no permitido: {repo}")
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoConfig
    sd = torch.load(hf_hub_download(repo, "pytorch_model.bin"), map_location="cpu", weights_only=False)
    mod = clase(AutoConfig.from_pretrained(repo))
    faltan, sobran = mod.load_state_dict(sd, strict=False)
    faltan = [k for k in faltan if "embed_positions" not in k and k != "lm_head.weight"]
    if faltan:
        raise RuntimeError(f"pesos incompletos en {repo}: {faltan[:3]}")
    mod.tie_weights()
    print(f"  {repo}: cargado a mano (formato antiguo); claves sobrantes {len(sobran)}")
    return mod.eval()


def traducir_local(frases, l):
    if l not in OPUS_MT or not frases:
        return {}
    try:
        try:
            from transformers import MarianMTModel, MarianTokenizer
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "torch", "--index-url",
                            "https://download.pytorch.org/whl/cpu"], check=False, timeout=600)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "transformers", "sentencepiece",
                            "sacremoses"], check=False, timeout=600)
            from transformers import MarianMTModel, MarianTokenizer
        tok = MarianTokenizer.from_pretrained(OPUS_MT[l])
        mod = cargar_marian(MarianMTModel, OPUS_MT[l])
        out = {}
        for t in frases:
            ids = tok([t], return_tensors="pt", truncation=True, max_length=400)
            tr = tok.decode(mod.generate(**ids, max_new_tokens=400, num_beams=4)[0], skip_special_tokens=True).strip()
            if tr and tr != t:
                out[t] = tr
        return out
    except Exception as ex:   # noqa: BLE001
        print(f"  respaldo local {l}: {type(ex).__name__}: {ex}")
        return {}


def traducir_sitio(f, l, sha, intentos=4):
    """Traducción de las frases del resumen. Primero el sitio (misma memoria de traducciones que la edición); si el sitio no puede
    (responde 503 con frases sin traducir), lo que falte se traduce con Gemini (regla 423). Un idioma nunca se queda sin resumen."""
    import time
    import urllib.error
    import urllib.request
    url, ultimo, parcial = f"{SITIO}/audio/traducir/{f}?l={l}&sha={sha}", "", None
    for k in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "cofrade-datos-audio/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            if j.get("ok"):
                return j
            parcial, ultimo = j, f"faltan {j.get('faltan')}"
        except urllib.error.HTTPError as ex:
            ultimo = f"HTTPError: {ex}"
            try:
                j = json.loads(ex.read().decode("utf-8"))
                if isinstance(j, dict) and "balas" in j:
                    parcial, ultimo = j, f"faltan {j.get('faltan')} (HTTP {ex.code})"
            except Exception:   # noqa: BLE001
                pass
        except Exception as ex:   # noqa: BLE001
            ultimo = f"{type(ex).__name__}: {ex}"
        if k + 1 < intentos:
            time.sleep(20 + 20 * k)
    # Regla 423: respaldo con Gemini para lo que el sitio no tradujo
    try:
        fu = json.load(open(os.path.join(RAIZ, "datos", "audio-guion", f"{f}.json"), encoding="utf-8")).get("fuente") or {}
    except Exception as ex:   # noqa: BLE001
        raise RuntimeError(f"traducción {l} incompleta ({ultimo}) y sin guion local: {ex}")
    balas = [t for t in (fu.get("balas") or []) if isinstance(t, str)]
    tit = [x for x in (fu.get("titulares") or []) if isinstance(x, (list, tuple)) and len(x) == 2]
    hecho = {}
    if parcial:
        for es, tr in zip(balas, parcial.get("balas") or []):
            if tr:
                hecho[es] = tr
        for x, y in zip(tit, parcial.get("titulares") or []):
            if isinstance(y, (list, tuple)) and len(y) == 2 and y[1]:
                hecho[x[1]] = y[1]
    faltan = [t for t in balas + [x[1] for x in tit] if t and t not in hecho]
    if faltan:
        print(f"RESPALDO {l.upper()}: el sitio no tradujo {len(faltan)} frase(s) ({ultimo}); se traducen con Gemini")
        hecho.update(traducir_gemini(faltan, l))
    sin = [t for t in balas + [x[1] for x in tit] if t and t not in hecho]
    if sin and l in OPUS_MT:   # regla 480: tercer respaldo, gratis y sin cupo (modelo abierto que corre en GitHub)
        print(f"RESPALDO LOCAL {l.upper()}: {len(sin)} frase(s) con {OPUS_MT[l]}")
        hecho.update(traducir_local(sin, l))
        sin = [t for t in balas + [x[1] for x in tit] if t and t not in hecho]
    if len(sin) > max(1, len(balas + tit) // 4):   # con más de una cuarta parte sin traducir, mejor no publicar ese idioma
        raise RuntimeError(f"traducción {l} incompleta: {ultimo}; sin traducir {len(sin)}")
    return {"ok": True, "l": l, "faltan": len(sin), "balas": [hecho.get(t, "") for t in balas],
            "titulares": [[x[0], hecho.get(x[1], "")] for x in tit]}


def duracion(ruta):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta],
                                capture_output=True, text=True, check=True).stdout.strip() or 0)


GEMINI_REINTENTOS = {"n": 0}


def ajustar_largo(f, l, tr, partes, salida):
    """Regla 420: mide lo que dura el audio de Google; si quedó fuera de 1:30 a 2:00, aprende el ritmo real y lo graba una vez más
    con la cantidad de noticias corregida (máximo 2 regrabaciones por corrida, para cuidar la capa gratis de Gemini)."""
    seg = duracion(salida)
    letras = len(" ".join(partes))
    guardar_ritmo(l, letras, seg)
    if SEG_MIN <= seg <= SEG_MAX or GEMINI_REINTENTOS["n"] >= 2:
        return partes
    nuevas = guion_idioma(f, l, tr, None)          # con el ritmo recién aprendido
    if nuevas == partes:
        return partes
    GEMINI_REINTENTOS["n"] += 1
    print(f"AJUSTE {l.upper()}: duró {seg:.0f} s; se graba de nuevo con {len(nuevas)} partes")
    respaldo = salida + ".antes"
    os.replace(salida, respaldo)
    if voz_gemini(" ".join(nuevas), l, salida, "Cofrade News · " + fecha_idioma(f, l)):
        seg2 = duracion(salida)
        guardar_ritmo(l, len(" ".join(nuevas)), seg2)
        if abs(seg2 - SEG_META) < abs(seg - SEG_META):
            os.remove(respaldo)
            return nuevas
        os.remove(salida)
    os.replace(respaldo, salida)                   # el primero era mejor (o Gemini no respondió): se queda el primero
    return partes


def grabar_microsoft(f, l, partes, salida):
    """Graba con la voz nativa de Microsoft (edge-tts) y devuelve los segundos; error si queda fuera de 45 s a 5 min."""
    with tempfile.TemporaryDirectory() as tmp:
        rutas = voz_respaldo(partes, tmp, IDIOMAS_AUDIO[l]["voz"])
        lista = os.path.join(tmp, "lista.txt")
        with open(lista, "w") as L:
            for r in rutas:
                L.write(f"file '{r}'\n")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-af", filtro_tempo(l, "anull"), "-ac", "1", "-ar", "24000", "-b:a", "64k",
                        "-metadata", "title=Cofrade News · " + fecha_idioma(f, l), "-metadata", "artist=Cofrade News", "-metadata", f"comment=voz: Microsoft · {IDIOMAS_AUDIO[l]['voz']}", salida], check=True)
    seg = duracion(salida)
    if not 45 <= seg <= 300:
        os.remove(salida)
        raise RuntimeError(f"duración fuera de rango ({seg:.0f} s)")
    return seg


def guardar_lectura(mp3, tr, partes):
    """20-12-2026 (video en 5 idiomas): junto al MP3 queda lo que leyó la voz, para que el video calce frase a frase."""
    with open(mp3[:-4] + ".json", "w", encoding="utf-8") as fh:
        json.dump({"tr": tr, "texto": " ".join(partes)}, fh, ensure_ascii=False)


def audio_idiomas(f, sha, carpeta, idiomas=("en", "pt", "fr", "de")):
    """Un MP3 por idioma en carpeta/Cofrade-News-<f>-resumen-<l>.mp3. Devuelve los idiomas que salieron bien."""
    listos = []
    for l in idiomas:
        try:
            tr = traducir_sitio(f, l, sha)
            partes = guion_idioma(f, l, tr)
            salida = os.path.join(carpeta, f"Cofrade-News-{f}-resumen-{l}.mp3")
            if voz_gemini(" ".join(partes), l, salida, "Cofrade News · " + fecha_idioma(f, l)):   # regla 280
                partes = ajustar_largo(f, l, tr, partes, salida)   # regla 420
                guardar_lectura(salida, tr, partes)
                listos.append(l)
                continue
            seg = grabar_microsoft(f, l, partes, salida)
            guardar_ritmo(l + "-ms", len(" ".join(partes)), seg)   # regla 420
            if not SEG_MIN <= seg <= SEG_MAX:                         # Microsoft es gratis: se corrige una vez
                nuevas = guion_idioma(f, l, tr, None, clave=l + "-ms")
                if nuevas != partes:
                    respaldo = salida + ".antes"
                    os.replace(salida, respaldo)
                    try:
                        seg2 = grabar_microsoft(f, l, nuevas, salida)
                        guardar_ritmo(l + "-ms", len(" ".join(nuevas)), seg2)
                    except Exception:   # noqa: BLE001  (si la segunda falla, queda la primera)
                        seg2 = 10 ** 6
                    if abs(seg2 - SEG_META) < abs(seg - SEG_META):
                        os.remove(respaldo)
                        partes, seg = nuevas, seg2
                    else:
                        os.replace(respaldo, salida)
            print(f"AUDIO {l.upper()} LISTO · {seg:.0f} segundos · {len(partes)} partes · {IDIOMAS_AUDIO[l]['voz']}")
            guardar_lectura(salida, tr, partes)
            listos.append(l)
        except Exception as ex:   # noqa: BLE001  (un idioma que falla no frena a los otros)
            print(f"AVISO: audio {l.upper()} no salió: {ex}")
    return listos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=("guion", "voz", "idiomas"))
    ap.add_argument("--fecha", default=dt.datetime.now(TZ).date().isoformat())
    ap.add_argument("--ed", help="edición HTML (por defecto ediciones/Cofrade-News-<fecha>.html)")
    ap.add_argument("--sha", help="commit donde quedó el guion (para voz)")
    ap.add_argument("--salida", default="/tmp/resumen.mp3")
    ap.add_argument("--idiomas", default="en,pt,fr,de", help="regla 427: solo los idiomas que faltan o que se piden de nuevo")
    a = ap.parse_args()
    if a.accion == "guion":
        ruta = a.ed or os.path.join(RAIZ, "ediciones", f"Cofrade-News-{a.fecha}.html")
        g = armar_guion(open(ruta, encoding="utf-8", errors="replace").read(), a.fecha)
        g["huella"] = huella(g)
        dest = os.path.join(RAIZ, "datos", "audio-guion", f"{a.fecha}.json")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        json.dump(g, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"GUION {a.fecha}: {g['palabras']} palabras (unos {g['palabras'] / 150:.1f} minutos), {len(g['partes'])} partes, huella {g['huella']}")
    elif a.accion == "idiomas":
        if not a.sha or not re.fullmatch(r"[0-9a-f]{40}", a.sha):
            sys.exit("Falta --sha con el commit del guion")
        os.makedirs(a.salida, exist_ok=True)
        pedidos = tuple(l for l in re.split(r"[ ,]+", a.idiomas or "") if l in ("en", "pt", "fr", "de")) or ("en", "pt", "fr", "de")
        listos = audio_idiomas(a.fecha, a.sha, a.salida, pedidos)
        print("IDIOMAS LISTOS:", " ".join(listos) or "ninguno")
    else:
        if not a.sha or not re.fullmatch(r"[0-9a-f]{40}", a.sha):
            sys.exit("Falta --sha con el commit del guion")
        seg = generar_voz(a.fecha, a.sha, a.salida)
        if not 45 <= seg <= 300:
            sys.exit(f"Duración fuera de rango ({seg:.0f} s): no se publica")


if __name__ == "__main__":
    main()
