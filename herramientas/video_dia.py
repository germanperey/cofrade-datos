"""Video vertical diario de Cofrade News (regla 447, 20-12-2026).

Germán, 05:10: «quedó perfecto [...] La misma voz que ya estábamos utilizando en el resumen diario, porque así ahorramos recursos [...]
los dibujos gráficos quedaron súper bien [...] pásalo al tiro a producción y con la edición de mañana ya aparezca el video, que me lo
envíes para yo poder compartirlo en las distintas redes sociales».

  python3 herramientas/video_dia.py datos  --fecha AAAA-MM-DD --audio resumen.mp3 --salida datos.json
  python3 herramientas/video_dia.py render --datos datos.json --audio resumen.mp3 --salida video.mp4

1) datos: toma el guion del resumen en audio (datos/audio-guion/AAAA-MM-DD.json, el mismo que leyó la voz), arma una tarjeta por cada
   noticia de «Lo que mueve la aguja hoy» (antetítulo, título corto, cifra destacada, dibujo) y calcula en qué segundo del audio empieza
   cada frase. Las tarjetas las propone una IA gratis (Gemini y, si falla, Workers AI); toda cifra que escriba la IA debe estar en la
   noticia original o se descarta y se usa la tarjeta simple, sacada directo del texto. Nunca se inventa un dato.
2) render: abre herramientas/video/plantilla.html en Chrome sin pantalla, dibuja cada cuadro (1080x1920, 30 por segundo) y ffmpeg lo
   une con el audio del resumen en un MP4 vertical.
"""
import argparse
import asyncio
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
import audio_dia as A  # noqa: E402

CARPETA = os.path.join(RAIZ, "herramientas", "video")
FPS = 30
DIBUJOS = ["economia", "politica", "conflicto", "empresas", "emprendimiento", "mineria", "mundo", "tecnologia", "salud", "deportes",
           "clima", "justicia", "educacion", "transporte", "vivienda", "energia", "general"]
NOMBRE = {"economia": "Economía", "politica": "Política", "conflicto": "Mundo", "empresas": "Empresas", "emprendimiento": "Emprendimiento",
          "mineria": "Minería", "mundo": "Mundo", "tecnologia": "Tecnología", "salud": "Salud", "deportes": "Deportes", "clima": "Clima",
          "justicia": "Justicia", "educacion": "Educación", "transporte": "Transporte", "vivienda": "Vivienda", "energia": "Energía",
          "general": "Actualidad"}
SECCION = {"economia": "Economía", "politica": "Política", "conflictos": "Mundo", "emprendimiento": "Emprendimiento",
           "tecnologia": "Tecnología", "inmobiliario": "Vivienda", "deportes": "Deportes"}
# Palabras que eligen el dibujo cuando la IA no responde (orden: lo más específico primero)
CLAVES = [
    ("conflicto", r"guerra|tropas|misil|dron(es)?\b|ataque|bombarde|ejército|militar|ocupaci|gaza|ucrania|rusia|israel|hamás|otan"),
    ("mineria", r"miner|cobre|litio|codelco|bhp|yacimiento|faena"),
    ("emprendimiento", r"startup|emprend|levanta|ronda de (inversión|financiamiento)|capital de riesgo|fintech|unicornio"),
    ("salud", r"salud|hospital|vacuna|fonasa|isapre|médic|pacient|enfermedad"),
    ("deportes", r"fútbol|futbol|partido|copa|campeonato|selección|tenis|olímp|gol\b|torneo"),
    ("clima", r"lluvia|temperatura|calor|ola de calor|sismo|terremoto|clima|incendio forestal|meteorolog"),
    ("justicia", r"tribunal|corte suprema|fiscal|juez|jueza|demanda|contraloría|sentencia|acusación constitucional"),
    ("educacion", r"educaci|colegio|universidad|estudiant|profesor|paes|liceo"),
    ("transporte", r"transporte|metro|tren|bus|aeropuerto|vuelo|aerolínea|ruta|autopista|puerto"),
    ("vivienda", r"vivienda|inmobiliari|departamento|arriendo|construcci|hipotecari"),
    ("energia", r"energ|electric|solar|eólic|hidrógeno|combustible|bencina|petróleo"),
    ("tecnologia", r"tecnolog|inteligencia artificial|\bia\b|software|digital|ciberseg|datos|chip|google|microsoft|openai"),
    ("empresas", r"empresa|ranking|merco|utilidades|bolsa|acciones|ipsa|compañía"),
    ("politica", r"gobierno|ministr|gabinete|presidente|senado|cámara|diputad|congreso|partido|elecci|kast|alcalde"),
    ("economia", r"econom|empleo|desempleo|inflaci|ipc|dólar|banco central|tasa|subsidio|presupuesto|pib|imacec|\$|us\$"),
    ("mundo", r"internacional|eeuu|estados unidos|china|europa|onu|argentina|perú|bolivia|brasil|colombia|méxico"),
]


def numeros(t):
    """Cifras de un texto, sin puntos ni comas (para comparar «550» con «$550» o «1.200» con «1200»)."""
    return {re.sub(r"[.,]", "", x) for x in re.findall(r"\d[\d.,]*", t or "")}


def por_palabras(t):
    """Dibujo del tema con más coincidencias (empate: el primero de CLAVES, que va de lo específico a lo general)."""
    b = (t or "").lower()
    puntos = [(len(re.findall(rx, b)), -k, nombre) for k, (nombre, rx) in enumerate(CLAVES)]
    mejor = max(puntos)
    return mejor[2] if mejor[0] else "general"


def corto(t, tope=88):
    """Título corto: la primera parte de la noticia, cortada en una palabra."""
    t = re.sub(r"\s+", " ", t).strip().rstrip(".")
    for sep in (", mientras ", ", que ", "; ", ": ", ", luego de ", ", tras "):
        if sep in t and t.index(sep) > 30:
            t = t[:t.index(sep)]
            break
    if len(t) <= tope:
        return t
    return t[:tope].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def cifra(t):
    """Cifra destacada sacada literal del texto, con su escala como etiqueta, o None."""
    m = re.search(r"((?:US\$|\$|€)\s?\d[\d.,]*)\s*(mil millones|millones|millón|mil)?|(\d[\d.,]*\s?%)|\b[Tt]op (\d{1,3})\b", t)
    if not m:
        return None, ""
    if m.group(4):
        return "Top " + m.group(4), ""
    if m.group(3):
        return m.group(3).replace(" ", ""), ""
    base, escala = m.group(1).replace(" ", ""), (m.group(2) or "")
    if base.startswith("US$") and escala in ("millones", "millón"):
        return base + " M", ""
    return base, escala


def animable(dato):
    m = re.match(r"^(US\$|\$|€)?(\d{1,4})(\s?M|%)?$", dato or "")
    if not m:
        return {}
    return {"cnt": int(m.group(2)), "pre": m.group(1) or "", "suf": m.group(3) or ""}


def tarjeta_simple(bala):
    dib = por_palabras(bala)
    dato, escala, resto = cifra(bala) + ("",)
    t = {"kicker": NOMBRE[dib], "titulo": corto(bala), "dibujo": dib, "dato": dato or "", "label": ""}
    if dato:
        m = re.search(re.escape(dato.replace(" M", "").replace("Top ", "")) + r"\s*(mil millones|millones|millón|mil)?", bala)
        resto = re.sub(r"\s+", " ", bala[m.end():] if m else "").strip(" ,.")
        t["label"] = ((escala + " ") if escala else "") + " ".join(resto.split()[:7])
        t["label"] = t["label"][:56].rsplit(" ", 1)[0] if len(t["label"]) > 56 else t["label"]
    t.update(animable(t["dato"]))
    return t


LENGUA = {"es": "Español de Chile.", "en": "Write every field in English.", "pt": "Escreva todos os campos em português do Brasil.",
          "fr": "Rédige tous les champs en français.", "de": "Schreibe alle Felder auf Deutsch."}
PEDIDO = ("Eres editor de un diario chileno. Para cada noticia, devuelve SOLO un JSON: {\"tarjetas\": [{\"kicker\": \"Sección · lugar, "
          "máx 30 letras\", \"titulo\": \"título corto y fiel, máx 80 letras\", \"dato\": \"la cifra o palabra más llamativa, literal del texto, "
          "máx 10 letras, o vacío\", \"label\": \"qué significa ese dato, máx 50 letras\", \"dibujo\": \"uno de: " + ", ".join(DIBUJOS) + "\"}]}. "
          "Una tarjeta por noticia, en el mismo orden. No agregues datos, cifras ni nombres que no estén en la noticia. ")


def ia_tarjetas(balas, l="es"):
    """Tarjetas propuestas por una IA gratis, en el idioma l. Devuelve (lista o None, modelo)."""
    PEDIDO_L = PEDIDO + LENGUA[l]
    texto = "\n".join(f"{i + 1}. {b}" for i, b in enumerate(balas))
    clave = os.environ.get("GEMINI_API_KEY", "")
    if clave:
        try:
            from auditor_cierre import modelos_gemini, json_de
            for modelo in modelos_gemini(clave)[:3]:
                cuerpo = {"contents": [{"parts": [{"text": PEDIDO_L + "\n\nNoticias:\n" + texto}]}],
                          "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
                try:
                    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                                 data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                                 headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=90) as r:
                        j = json.loads(r.read().decode("utf-8"))
                    out = json_de(j["candidates"][0]["content"]["parts"][0]["text"])
                    if isinstance(out, dict) and isinstance(out.get("tarjetas"), list):
                        return out["tarjetas"], modelo.split("/")[-1]
                except Exception as ex:  # noqa: BLE001
                    print(f"  {modelo}: {type(ex).__name__} {str(ex)[:120]}")
                time.sleep(3)
        except Exception as ex:  # noqa: BLE001
            print(f"  Gemini no disponible: {type(ex).__name__} {str(ex)[:120]}")
    token = os.environ.get("CLOUDFLARE_AI_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if token:
        try:
            from auditor_cierre import json_de
            from publicar_sitio import CUENTA
            modelo = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
            cuerpo = {"messages": [{"role": "system", "content": PEDIDO_L}, {"role": "user", "content": texto}], "max_tokens": 1500, "temperature": 0.2}
            req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CUENTA}/ai/run/{modelo}",
                                         data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                         headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json_de((json.loads(r.read().decode("utf-8")).get("result") or {}).get("response"))
            if isinstance(out, dict) and isinstance(out.get("tarjetas"), list):
                return out["tarjetas"], "workers-ai"
        except Exception as ex:  # noqa: BLE001
            print(f"  Workers AI no disponible: {type(ex).__name__} {str(ex)[:120]}")
    return None, "sin IA"


def validar(t, bala, dibujo=None, kicker=None):
    """La tarjeta de la IA solo sirve si es corta y toda cifra que trae está en la noticia original."""
    if not isinstance(t, dict):
        return None
    k, ti, d, la, di = (str(t.get(x) or "").strip() for x in ("kicker", "titulo", "dato", "label", "dibujo"))
    if not ti or len(ti) > 92 or len(k) > 34 or len(d) > 12 or len(la) > 60:
        return None
    if not (numeros(ti + " " + d + " " + la) <= numeros(bala)):
        return None
    out = {"kicker": k or kicker or NOMBRE[por_palabras(bala)], "titulo": ti.rstrip("."), "dato": d, "label": la if d else "",
           "dibujo": dibujo or (di if di in DIBUJOS else por_palabras(bala))}
    out.update(animable(d))
    return out


# ---------- frases y tiempos ----------
def frases_pantalla(f, balas, titulares):
    """Lo mismo que lee la voz (audio_dia.frases_es), pero con las cifras escritas como en el diario, para los subtítulos."""
    fr = [f"Buenos días. Este es el resumen en audio de Cofrade News, del {A.fecha_larga(f)}."]
    if balas:
        fr.append("Lo que mueve la aguja hoy.")
        fr += [A.sin_fuente(b).rstrip(".") + "." for b in balas]
    if titulares:
        fr.append("Además, en las secciones de hoy.")
        fr += [f"{intro}: {t}".rstrip(".") + "." for intro, t, _ in titulares]
    fr.append("La edición completa, con gráficos y todas sus fuentes, está en cofrad.es. Que tengas un muy buen día.")
    return fr


def duracion(mp3):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                                capture_output=True, text=True, check=True).stdout.strip())


def silencios(mp3):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp3, "-af", "silencedetect=noise=-38dB:d=0.22", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    fin = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(ini, fin))


def alinear(habladas, total, sil):
    """Segundo en que empieza cada frase: reparto por largo del texto, ajustado a la pausa más cercana (±2 s)."""
    habla_ini = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    habla_fin = sil[-1][0] if sil and sil[-1][1] >= total - 0.05 else total
    largo = [len(x) for x in habladas]
    tot = sum(largo) or 1
    pausas = [(s + e) / 2 for s, e in sil if habla_ini < s and e < habla_fin]
    inicios, acc, previo = [], 0, 0.0
    for i, l in enumerate(largo):
        est = 0.0 if i == 0 else habla_ini + (habla_fin - habla_ini) * acc / tot
        if i:
            cerca = [p for p in pausas if abs(p - est) <= 2.0 and p > previo + 0.4]
            est = min(cerca, key=lambda p: abs(p - est)) if cerca else max(est, previo + 0.4)
        inicios.append(round(est, 3))
        previo, acc = est, acc + l
    return inicios


def armar(f, mp3, guion=None):
    g = guion or json.load(open(os.path.join(RAIZ, "datos", "audio-guion", f"{f}.json"), encoding="utf-8"))
    fu = g.get("fuente") or {}
    balas = fu.get("balas") or []
    intro, vistos, titulares = dict(A.SECCIONES), set(), []
    for sid, t in (fu.get("titulares") or [])[:fu.get("es_titulares", 0)]:
        i0 = intro.get(sid, "Además")
        titulares.append((A.otra_vez(i0) if sid in vistos else i0, t, sid))
        vistos.add(sid)
    habladas = A.frases_es(f, balas, titulares)
    if " ".join(habladas) != g.get("texto"):
        print("Aviso: el guion guardado no calza exacto con el reconstruido; los tiempos se ajustan igual a las pausas del audio.")
    pantalla = frases_pantalla(f, balas, titulares)
    total = duracion(mp3)
    ini = alinear(habladas, total, silencios(mp3))
    fin = ini[1:] + [total]
    # escenas
    k = 1
    aguja = ini[1] if balas else 0.0
    top_t = [ini[2 + i] for i in range(len(balas))] if balas else []
    k = 2 + len(balas) if balas else 1
    ademas = ini[k] if titulares else ini[-1]
    items = [ini[k + 1 + i] for i in range(len(titulares))] if titulares else []
    propuestas, modelo = ia_tarjetas([A.sin_fuente(b) for b in balas]) if balas else (None, "")
    top = []
    for i, b in enumerate(balas):
        b0 = A.sin_fuente(b)
        t = validar(propuestas[i], b0) if propuestas and i < len(propuestas) else None
        top.append(t or tarjeta_simple(b0))
    d = dt.date.fromisoformat(f)
    fecha = A.fecha_larga(f)
    return {"fecha": f"{fecha[0].upper()}{fecha[1:]} de {d.year}", "frases": [[a, b, t] for a, b, t in zip(ini, fin, pantalla)],
            "top": top, "ademas": [{"sec": SECCION.get(sid, "Además"), "titulo": t} for _, t, sid in titulares],
            "t": {"top": top_t, "aguja": aguja, "ademas": ademas, "items": items, "outro": ini[-1], "fin": total},
            "modelo": modelo, "dibujos": [x["dibujo"] for x in top]}


# ---------- los otros 4 idiomas (Germán, 20-12-2026 10:56: «la idea es que ese video se pueda ver en los 5 idiomas») ----------
NOMBRE_L = {
    "en": {"economia": "Economy", "politica": "Politics", "conflicto": "World", "empresas": "Business", "emprendimiento": "Startups", "mineria": "Mining",
           "mundo": "World", "tecnologia": "Technology", "salud": "Health", "deportes": "Sports", "clima": "Weather", "justicia": "Justice",
           "educacion": "Education", "transporte": "Transport", "vivienda": "Housing", "energia": "Energy", "general": "News"},
    "pt": {"economia": "Economia", "politica": "Política", "conflicto": "Mundo", "empresas": "Empresas", "emprendimiento": "Empreendedorismo", "mineria": "Mineração",
           "mundo": "Mundo", "tecnologia": "Tecnologia", "salud": "Saúde", "deportes": "Esportes", "clima": "Clima", "justicia": "Justiça",
           "educacion": "Educação", "transporte": "Transporte", "vivienda": "Habitação", "energia": "Energia", "general": "Atualidade"},
    "fr": {"economia": "Économie", "politica": "Politique", "conflicto": "Monde", "empresas": "Entreprises", "emprendimiento": "Entrepreneuriat", "mineria": "Mines",
           "mundo": "Monde", "tecnologia": "Technologie", "salud": "Santé", "deportes": "Sport", "clima": "Météo", "justicia": "Justice",
           "educacion": "Éducation", "transporte": "Transports", "vivienda": "Logement", "energia": "Énergie", "general": "Actualité"},
    "de": {"economia": "Wirtschaft", "politica": "Politik", "conflicto": "Welt", "empresas": "Unternehmen", "emprendimiento": "Gründer", "mineria": "Bergbau",
           "mundo": "Welt", "tecnologia": "Technologie", "salud": "Gesundheit", "deportes": "Sport", "clima": "Wetter", "justicia": "Justiz",
           "educacion": "Bildung", "transporte": "Verkehr", "vivienda": "Wohnen", "energia": "Energie", "general": "Aktuell"},
}
SECCION_L = {
    "en": {"economia": "Economy", "politica": "Politics", "conflictos": "World", "emprendimiento": "Startups", "tecnologia": "Technology", "inmobiliario": "Housing", "deportes": "Sports"},
    "pt": {"economia": "Economia", "politica": "Política", "conflictos": "Mundo", "emprendimiento": "Empreendedorismo", "tecnologia": "Tecnologia", "inmobiliario": "Habitação", "deportes": "Esportes"},
    "fr": {"economia": "Économie", "politica": "Politique", "conflictos": "Monde", "emprendimiento": "Entrepreneuriat", "tecnologia": "Technologie", "inmobiliario": "Logement", "deportes": "Sport"},
    "de": {"economia": "Wirtschaft", "politica": "Politik", "conflictos": "Welt", "emprendimiento": "Gründer", "tecnologia": "Technologie", "inmobiliario": "Wohnen", "deportes": "Sport"},
}
TX_L = {
    "en": {"outro": "The full edition, with charts and all its sources", "chips": ["Free", "5 languages", "To listen"], "comp": "Share it with someone who will find it useful",
           "pie": "· verified news, with their source", "de": "STORY {i} OF {n}", "mas": "Also"},
    "pt": {"outro": "A edição completa, com gráficos e todas as fontes", "chips": ["Grátis", "5 idiomas", "Para ouvir"], "comp": "Compartilhe com alguém a quem seja útil",
           "pie": "· notícias verificadas, com a fonte", "de": "NOTÍCIA {i} DE {n}", "mas": "Além disso"},
    "fr": {"outro": "L’édition complète, avec les graphiques et toutes les sources", "chips": ["Gratuit", "5 langues", "À écouter"], "comp": "Partagez-le avec quelqu’un à qui il sera utile",
           "pie": "· des nouvelles vérifiées, avec leur source", "de": "ACTUALITÉ {i} SUR {n}", "mas": "Et aussi"},
    "de": {"outro": "Die vollständige Ausgabe, mit Grafiken und allen Quellen", "chips": ["Kostenlos", "5 Sprachen", "Zum Anhören"], "comp": "Teilen Sie es mit jemandem, dem es nützt",
           "pie": "· geprüfte Nachrichten, mit Quelle", "de": "MELDUNG {i} VON {n}", "mas": "Außerdem"},
}


def frases_idioma(f, l, tr, k):
    """Las mismas frases que leyó la voz en el idioma l (audio_dia.guion_idioma, sin partir en trozos)."""
    I = A.IDIOMAS_AUDIO[l]
    fr = [I["hola"].format(fecha=A.fecha_idioma(f, l))]
    pares = [(i, A.sin_fuente(b)) for i, b in enumerate(tr.get("balas", [])) if b and b.strip()]
    pares = [(i, b) for i, b in pares if b]
    tit = [(sid, I["sec"].get(sid, ""), t.strip()) for sid, t in tr.get("titulares", []) if t and t.strip()][:k]
    if pares:
        fr.append(I["aguja"])
        fr += [b if b.endswith((".", "!", "?")) else b + "." for _, b in pares]
    if tit:
        fr.append(I["ademas"])
        fr += [(f"{s}: {t}" if s else t) + ("" if t.endswith((".", "!", "?")) else ".") for _, s, t in tit]
    fr.append(I["chau"])
    return fr, pares, tit


def fecha_titulo(f, l):
    y = dt.date.fromisoformat(f).year
    x = A.fecha_idioma(f, l) + {"en": f", {y}", "pt": f" de {y}", "fr": f" {y}", "de": f" {y}"}[l]
    return x[0].upper() + x[1:]


def armar_idioma(f, l, mp3, info, base=None):
    """Datos del video en el idioma l. info = {"tr": traducción, "texto": lo que leyó la voz} (lo deja audio_dia.py junto al MP3).
    base = datos del video en español (de ahí salen los dibujos, para que el video se vea igual en los 5 idiomas)."""
    tr, texto = info.get("tr") or {}, re.sub(r"\s+", " ", info.get("texto") or "").strip()
    total = duracion(mp3)
    ntit = len([1 for _, t in tr.get("titulares", []) if t and t.strip()])
    k = None
    for n in range(ntit, -1, -1):   # cuántos titulares leyó la voz: el que reproduce el texto exacto
        if texto and re.sub(r"\s+", " ", " ".join(frases_idioma(f, l, tr, n)[0])).strip() == texto:
            k = n
            break
    if k is None:
        # Sin texto guardado (audios grabados antes del 20-12-2026): se elige la cantidad de titulares cuyas frases calzan mejor con las
        # pausas reales de la voz. Germán, 13:20: «el video en inglés todavía hay un desfase». Antes se elegía solo por la duración.
        sil = silencios(mp3)
        pausas = [(a + b) / 2 for a, b in sil if 0.3 < a < total - 0.3]
        ritmo = A.ritmo_de(l)

        def costo(n):
            fr = frases_idioma(f, l, tr, n)[0]
            ini = alinear(fr, total, sil)
            err = sum(min((abs(p - x) for p in pausas), default=2.0) for x in ini[1:]) / max(1, len(ini) - 1)
            return err + abs(len(" ".join(fr)) / ritmo - total) / 30.0
        k = min(range(ntit + 1), key=costo)
        print(f"  {l}: sin texto guardado; se usan {k} titulares (los que mejor calzan con las pausas de la voz)")
    habladas, pares, tit = frases_idioma(f, l, tr, k)
    pantalla = [re.sub(r"cofrad (dot|ponto|point|punkt) es", "cofrad.es", x) for x in habladas]
    ini = alinear(habladas, total, silencios(mp3))
    fin = ini[1:] + [total]
    nb = len(pares)
    top_t = [ini[2 + i] for i in range(nb)] if nb else []
    kk = 2 + nb if nb else 1
    dib_es = (base or {}).get("dibujos") or []
    if not dib_es:
        g = json.load(open(os.path.join(RAIZ, "datos", "audio-guion", f"{f}.json"), encoding="utf-8"))
        dib_es = [por_palabras(A.sin_fuente(b)) for b in ((g.get("fuente") or {}).get("balas") or [])]
    propuestas, modelo = ia_tarjetas([b for _, b in pares], l) if pares else (None, "")
    top = []
    for j, (i, b) in enumerate(pares):
        dib = dib_es[i] if i < len(dib_es) else "general"
        t = validar(propuestas[j], b, dib, NOMBRE_L[l][dib]) if propuestas and j < len(propuestas) else None
        if not t:
            dato = cifra(b)[0]
            t = {"kicker": NOMBRE_L[l][dib], "titulo": corto(b), "dibujo": dib, "dato": dato or "", "label": ""}
            t.update(animable(t["dato"]))
        top.append(t)
    I = A.IDIOMAS_AUDIO[l]
    tx = dict(TX_L[l], aguja=I["aguja"].rstrip(".").rstrip("."), ademas=I["ademas"].rstrip("."))
    return {"fecha": fecha_titulo(f, l), "idioma": l, "tx": tx, "frases": [[a, b, t] for a, b, t in zip(ini, fin, pantalla)], "top": top,
            "ademas": [{"sec": SECCION_L[l].get(sid, TX_L[l]["mas"]), "titulo": t} for sid, _, t in tit],
            "t": {"top": top_t, "aguja": ini[1] if nb else 0.0, "ademas": ini[kk] if tit else ini[-1], "items": [ini[kk + 1 + i] for i in range(len(tit))] if tit else [],
                  "outro": ini[-1], "fin": total}, "modelo": modelo, "dibujos": [x["dibujo"] for x in top]}


async def _render(datos, mp3, salida):
    from playwright.async_api import async_playwright
    n = int(datos["t"]["fin"] * FPS)
    tmp = salida + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                           "-i", mp3, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest",
                           "-metadata", "title=Cofrade News · " + datos["fecha"], tmp], stdin=subprocess.PIPE)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--allow-file-access-from-files"], **({"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}))
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.add_init_script("window.DATA=" + json.dumps(datos, ensure_ascii=False) + ";")
        await pg.goto("file://" + os.path.join(CARPETA, "plantilla.html"))
        await pg.evaluate("window.listo")
        t0 = time.time()
        for i in range(n):
            await pg.evaluate(f"render({i / FPS})")
            ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
            if i % 600 == 0:
                print(f"  cuadro {i}/{n} · {time.time() - t0:.0f} s", flush=True)
        await b.close()
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg no pudo armar el video")
    os.replace(tmp, salida)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["datos", "render"])
    ap.add_argument("--fecha")
    ap.add_argument("--audio", required=True)
    ap.add_argument("--datos")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--idioma", default="es", choices=["es", "en", "pt", "fr", "de"])
    ap.add_argument("--info", help="JSON que deja audio_dia.py junto al MP3 del idioma ({tr, texto})")
    ap.add_argument("--sha", help="commit del guion, para pedir la traducción al sitio si falta --info")
    ap.add_argument("--base", help="datos del video en español (para usar los mismos dibujos)")
    a = ap.parse_args(argv)
    if a.accion == "datos" and a.idioma != "es":
        info = json.load(open(a.info, encoding="utf-8")) if a.info and os.path.exists(a.info) else {"tr": A.traducir_sitio(a.fecha, a.idioma, a.sha), "texto": ""}
        base = json.load(open(a.base, encoding="utf-8")) if a.base and os.path.exists(a.base) else None
        d = armar_idioma(a.fecha, a.idioma, a.audio, info, base)
        json.dump(d, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"DATOS {a.idioma.upper()} LISTOS · {len(d['top'])} noticias · tarjetas: {d['modelo'] or 'simples'} · {d['t']['fin']:.0f} s")
    elif a.accion == "datos":
        d = armar(a.fecha, a.audio)
        json.dump(d, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"DATOS LISTOS · {len(d['top'])} noticias · dibujos {d['dibujos']} · tarjetas: {d['modelo'] or 'simples'} · {d['t']['fin']:.0f} s")
    else:
        d = json.load(open(a.datos, encoding="utf-8"))
        asyncio.run(_render(d, a.audio, a.salida))
        print(f"VIDEO LISTO {a.salida} · {os.path.getsize(a.salida):,} bytes")


if __name__ == "__main__":
    main()
