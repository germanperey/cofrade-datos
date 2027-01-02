#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Voz maestra: la voz pagada del Resumen enseña a las voces gratis (regla 760, 02-01-2027).

Germán (10:28): «como estamos usando voces pagadas para el resumen diario de 2 minutos, esa voz [...] tienes que analizarla en la
forma que pronuncia cada palabra, el ritmo, la acentuación, las pausas, porque eso te va a servir mucho para que puedas entrenar
también a las voces gratuitas que usamos en el podcast [...] analizarlas 100%, para obtener todas las métricas y los mejores
indicadores». Y 10:29: la voz en español del Podcast (la más débil, nota 2,66) debe llegar por lo menos a 4 de 5.

Cada día, gratis en GitHub y SIN pedirle nada nuevo a Gemini (se analiza el audio que ya se pagó):
  1. MAESTRA. Toma los 5 resúmenes del día hechos con Google Gemini (Sulafat) y su texto exacto. Un oído libre (Whisper) marca
     dónde empieza y termina cada palabra. Con Praat (parselmouth) mide, palabra por palabra: tono, fuerza, duración por sílaba,
     qué sílaba carga el acento y la pausa que deja después. De ahí saca su perfil: ritmo (sílabas por segundo al hablar),
     pausa después de coma, de punto y de dos puntos, melodía (semitonos entre el 10 % y el 90 %), caída del tono al cerrar cada
     frase, alargamiento de nombres propios y de la palabra final, y volumen (LUFS).
  2. ALUMNAS. Hace decir el mismo texto a las voces gratis del Podcast (Paloma, Catalina, Emma, Lorenzo) y a todas las voces
     gratis en español de Microsoft, y les mide lo mismo, más la nota de naturalidad (UTMOS, la misma del Panel) y si el oído
     entiende cada palabra. Resultado: qué tan lejos está cada una de la maestra y qué voz gratis se le parece más.
  3. RECETA. Con la mediana de 7 días (no reacciona a un solo día raro) calcula para cada voz el ajuste que la acerca a la maestra:
     velocidad, tono, pausas por signo y cuánto estirar la melodía. Prueba la receta en la misma voz y guarda si sube la nota.
  4. PARA EL OÍDO. Las palabras que la maestra dice claras y la voz del Podcast no, pasan al Oído diario (regla 459), que les busca
     la escritura «como suena».
  5. PILOTO. Sube a la publicación «voz-maestra-AAAA-MM-DD» los audios para escuchar: la maestra, cada voz del Podcast como suena hoy
     y con receta, y las 3 mejores voces gratis. Nada del Podcast cambia solo: Germán escucha y decide (reglas 627 y 90).

Límites honestos:
  · UTMOS aprendió con voces en inglés: la misma voz Sulafat saca 4,0 en inglés y 3,2 en español. Por eso la meta «4» se mide
    también contra la maestra: «nota relativa» = nota de la voz ÷ nota de la maestra en el mismo idioma y el mismo texto, por 4.
  · La sílaba acentuada se estima por fuerza y tono dentro de la palabra: sirve para comparar voces entre sí (todas con el mismo
    error del medidor), no como dictamen de un fonoaudiólogo.

  python3 herramientas/voz_maestra.py analizar --fecha AAAA-MM-DD --carpeta DIR [--rapido]
"""
import argparse
import asyncio
import datetime as dt
import difflib
import json
import math
import os
import re
import statistics as st
import subprocess
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
SALIDA = os.path.join(RAIZ, "datos", "voz-maestra.json")
IDIOMAS = ("es", "en", "pt", "fr", "de")
DIAS_GUARDADOS = 30
VENTANA = 7

# Voces del Podcast como suenan en producción (radio_cofradia.RITMO_POR y estilo_voz.PERFILES). Se leen de ahí si se puede.
PODCAST = {"Paloma": ("es-US-PalomaNeural", 9, 12), "Catalina": ("es-CL-CatalinaNeural", 10, 6),
           "Emma": ("en-US-EmmaMultilingualNeural", 8, 3), "Lorenzo": ("es-CL-LorenzoNeural", 7, 0)}
LECTOR = {"en": "en-US-AvaMultilingualNeural", "pt": "pt-BR-FranciscaNeural", "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}

VOCALES = "aeiouáéíóúüàèìòùâêîôûäëïöãõœæy"
FUERTES = set("aeoáéóàèòâêôäëöãõíú")          # la í y la ú con tilde rompen el diptongo (hiato)
TILDES = set("áéíóú")
SIGNOS = {",": "coma", ".": "punto", ":": "dos_puntos", ";": "dos_puntos", "?": "pregunta", "!": "exclamacion"}


# ---------------------------------------------------------------- texto
def sin_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def clave(w):
    return re.sub(r"[^a-z0-9ñ]", "", sin_tildes(w.lower()))


def tokens(texto):
    """Texto → [(palabra, signo_que_sigue)], signo = '', 'coma', 'punto', 'dos_puntos', 'pregunta', 'exclamacion'."""
    out = []
    for m in re.finditer(r"([\wÀ-ÿ'’\-]+)([^\w\sÀ-ÿ]*)", texto):
        w, cola = m.group(1).strip("-'’"), m.group(2)
        if not w:
            continue
        signo = ""
        for c in cola:
            if c in SIGNOS:
                signo = SIGNOS[c]
                if c in ".?!":
                    break
        out.append((w, signo))
    return out


def grupos_vocalicos(w):
    """Sílabas aproximadas: cada grupo de vocales es una sílaba; dos fuertes seguidas o una débil con tilde parten el grupo.
    La «y» cuenta como vocal solo al final («hoy», «muy») o sola («y»)."""
    w = w.lower()
    grupos, actual, prev = [], "", None
    for i, c in enumerate(w):
        es_v = (c in VOCALES and c != "y") or (c == "y" and i == len(w) - 1)
        if es_v:
            if actual and prev in FUERTES and c in FUERTES:
                grupos.append(actual)
                actual = c
            else:
                actual += c
            prev = c
        else:
            if actual:
                grupos.append(actual)
                actual = ""
            prev = None
    if actual:
        grupos.append(actual)
    return grupos


def silabas(w):
    return max(1, len(grupos_vocalicos(w)))


def tonica_esperada(w):
    """Posición de la sílaba tónica contada desde el final (1 aguda, 2 llana, 3 esdrújula) según la ortografía del español.
    → None si la palabra es de una sílaba, sigla o número."""
    if not w or w.isupper() or any(ch.isdigit() for ch in w):
        return None
    g = grupos_vocalicos(w)
    if len(g) < 2:
        return None
    for i, s in enumerate(g):
        if any(c in TILDES for c in s):
            return len(g) - i
    return 2 if w.lower()[-1] in "aeiouns" else 1


# ---------------------------------------------------------------- audio
def a_wav(mp3, wav, sr=16000):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", str(sr), wav], check=True, timeout=300)
    return wav


def duracion(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", ruta],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def es_gemini(mp3):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "default=nw=1:nk=1", mp3],
                       capture_output=True, text=True)
    return "gemini" in r.stdout.lower()


def lufs(ruta):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", ruta, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    return float(m[-1]) if m else None


# ---------------------------------------------------------------- alineación
_OIDO = {}


def oir_palabras(wav, idioma):
    """Whisper con marcas de tiempo por palabra → [(palabra, ini, fin)]."""
    import numpy as np
    if "m" not in _OIDO:
        from faster_whisper import WhisperModel
        _OIDO["m"] = WhisperModel(os.environ.get("OIDO_MODELO", "small"), device="cpu", compute_type="int8")
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    seg, _ = _OIDO["m"].transcribe(audio, language=idioma, beam_size=5, word_timestamps=True, vad_filter=False)
    out = []
    for s in seg:
        for w in (s.words or []):
            t = w.word.strip()
            if t:
                out.append((t, float(w.start), float(w.end)))
    return out


def _clave_oida(w, idioma):
    if idioma == "es":
        try:
            import oido_diario
            w = oido_diario.cifras_en_letras(w)
        except Exception:   # noqa: BLE001 — sin el conversor de cifras se compara tal cual
            pass
    return [clave(x) for x in w.split() if clave(x)]


def alinear(guion, oidas, idioma="es"):
    """Pega las marcas de tiempo del oído a las palabras EXACTAS del guion. Las que el oído no reconoció quedan interpoladas entre
    sus vecinas (marca 'interpolada'). → lista de dict {w, signo, ini, fin, oida(bool)}."""
    plano = []                       # claves del oído, cada una con su tramo
    for w, a, b in oidas:
        partes = _clave_oida(w, idioma) or [clave(w)]
        paso = (b - a) / max(1, len(partes))
        for k, p in enumerate(partes):
            plano.append((p, a + k * paso, a + (k + 1) * paso))
    g = [clave(w) for w, _ in guion]
    o = [p for p, _, _ in plano]
    sm = difflib.SequenceMatcher(None, g, o, autojunk=False)
    filas = [{"w": w, "signo": s, "ini": None, "fin": None, "oida": False} for w, s in guion]
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                _, a, b = plano[j1 + k]
                filas[i1 + k].update(ini=a, fin=b, oida=True)
        elif op == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                _, a, b = plano[j1 + k]
                parecido = difflib.SequenceMatcher(None, g[i1 + k], o[j1 + k]).ratio()
                filas[i1 + k].update(ini=a, fin=b, oida=parecido >= 0.75)
        elif op == "replace" and j2 > j1:
            a, b = plano[j1][1], plano[j2 - 1][2]
            tot = sum(silabas(filas[i]["w"]) for i in range(i1, i2))
            t = a
            for i in range(i1, i2):
                d = (b - a) * silabas(filas[i]["w"]) / tot
                filas[i].update(ini=t, fin=t + d)
                t += d
    _interpolar(filas)
    return filas


def _interpolar(filas):
    n = len(filas)
    i = 0
    while i < n:
        if filas[i]["ini"] is not None:
            i += 1
            continue
        j = i
        while j < n and filas[j]["ini"] is None:
            j += 1
        a = filas[i - 1]["fin"] if i > 0 else 0.0
        b = filas[j]["ini"] if j < n else (a + 0.3 * (j - i))
        tot = sum(silabas(filas[k]["w"]) for k in range(i, j)) or 1
        t = a
        for k in range(i, j):
            d = max(0.0, b - a) * silabas(filas[k]["w"]) / tot
            filas[k].update(ini=t, fin=t + d)
            t += d
        i = j


# ---------------------------------------------------------------- prosodia
def _curvas(wav):
    import numpy as np
    import parselmouth
    snd = parselmouth.Sound(wav)
    p = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=500)
    f0 = p.selected_array["frequency"]
    tp = p.xs()
    it = snd.to_intensity(time_step=0.01, minimum_pitch=75)
    iv = it.values[0]
    ti = it.xs()
    return np.asarray(tp), np.asarray(f0), np.asarray(ti), np.asarray(iv), snd.duration


def _tramo(t, v, a, b):
    import numpy as np
    m = (t >= a) & (t <= b)
    return v[m]


def _st(hz, ref):
    return 12 * math.log2(hz / ref) if hz > 0 and ref > 0 else 0.0


def prosodia(wav, filas):
    """Completa cada fila con tono (Hz), fuerza (dB), ms por sílaba, sílaba tónica medida y pausa que sigue."""
    import numpy as np
    tp, f0, ti, iv, dur = _curvas(wav)
    vocal = f0[f0 > 0]
    med = float(np.median(vocal)) if len(vocal) else 0.0
    for k, f in enumerate(filas):
        a, b = f["ini"], f["fin"]
        sig = filas[k + 1]["ini"] if k + 1 < len(filas) else dur
        f["pausa"] = round(max(0.0, sig - b), 3)
        f["dur"] = round(max(0.0, b - a), 3)
        n = silabas(f["w"])
        f["ms_sil"] = round(1000 * f["dur"] / n, 1)
        fz = _tramo(tp, f0, a, b)
        fz = fz[fz > 0]
        f["f0"] = round(float(np.median(fz)), 1) if len(fz) else None
        f["f0_max"] = round(float(fz.max()), 1) if len(fz) else None
        ii = _tramo(ti, iv, a, b)
        f["db"] = round(float(ii.max()), 1) if len(ii) else None
        f["tonica"] = None
        if n >= 2 and f["dur"] >= 0.18 and f["oida"]:
            puntajes = []
            for s in range(n):
                sa, sb = a + (b - a) * s / n, a + (b - a) * (s + 1) / n
                fi = _tramo(ti, iv, sa, sb)
                fp = _tramo(tp, f0, sa, sb)
                fp = fp[fp > 0]
                puntajes.append((float(fi.max()) if len(fi) else 0) + 0.6 * (_st(float(fp.max()), med) if len(fp) else 0))
            f["tonica"] = n - int(max(range(n), key=lambda s: puntajes[s]))
    return med


def perfil(filas, med, wav=None, mp3=None, idioma="es"):
    """Perfil de la voz a partir de las filas alineadas."""
    import numpy as np
    hab = [f for f in filas if f["dur"] > 0]
    if not hab:
        return {}
    tot_sil = sum(silabas(f["w"]) for f in hab)
    t_habla = sum(f["dur"] for f in hab) + sum(min(f["pausa"], 0.12) for f in hab)
    pausas = {}
    for f in hab[:-1]:
        s = f["signo"] or "sin_signo"
        pausas.setdefault(s, []).append(f["pausa"])
    f0s = [f["f0"] for f in hab if f["f0"]]
    caidas = []
    frase = []
    for f in hab:
        frase.append(f)
        if f["signo"] in ("punto", "pregunta", "exclamacion"):
            fin = [x["f0"] for x in frase[-2:] if x["f0"]]
            cuerpo = [x["f0"] for x in frase if x["f0"]]
            if fin and len(cuerpo) >= 4:
                caidas.append(_st(st.median(fin), st.median(cuerpo)))
            frase = []
    nombres = [f["ms_sil"] for i, f in enumerate(hab) if f["w"][:1].isupper() and i > 0 and not hab[i - 1]["signo"] in ("punto",) and not f["w"].isupper()]
    comunes = [f["ms_sil"] for f in hab if f["w"][:1].islower()]
    finales = [f["ms_sil"] for f in hab if f["signo"] in ("punto", "pregunta", "exclamacion")]
    acentos = [f for f in hab if f.get("tonica") and tonica_esperada(f["w"])]
    bien = sum(1 for f in acentos if f["tonica"] == tonica_esperada(f["w"]))

    def q(v, p):
        return round(float(np.percentile(v, p)), 3) if v else None

    rango = round(_st(float(np.percentile(f0s, 90)), float(np.percentile(f0s, 10))), 2) if len(f0s) > 5 else None
    out = {
        "palabras": len(hab),
        "oidas": round(sum(1 for f in hab if f["oida"]) / len(hab), 3),
        "silabas_por_seg": round(tot_sil / t_habla, 2) if t_habla else None,
        "palabras_por_min": round(60 * len(hab) / t_habla, 1) if t_habla else None,
        "tono_hz": round(med, 1),
        "melodia_st": rango,
        "caida_final_st": round(st.median(caidas), 2) if caidas else None,
        "pausas": {s: {"mediana": q(v, 50), "p25": q(v, 25), "p75": q(v, 75), "n": len(v)} for s, v in sorted(pausas.items())},
        "alarga_nombres": round(st.median(nombres) / st.median(comunes), 3) if nombres and comunes else None,
        "alarga_final": round(st.median(finales) / st.median(comunes), 3) if finales and comunes else None,
        "acento_correcto": round(bien / len(acentos), 3) if len(acentos) >= 10 and idioma == "es" else None,
        "acento_muestras": len(acentos),
    }
    if mp3 or wav:
        out["lufs"] = lufs(mp3 or wav)
    return out


def lexico(filas, idioma):
    """Cómo dice la maestra las palabras difíciles (nombres, siglas, extranjeras): ms por sílaba, sílaba tónica y si se entiende."""
    out = {}
    for i, f in enumerate(filas):
        w = f["w"]
        dificil = w.isupper() and len(w) >= 2 or (w[:1].isupper() and i > 0 and filas[i - 1]["signo"] != "punto") or \
            bool(idioma == "es" and re.search(r"[kw]|sh|th|ck", w.lower()))
        if not dificil or len(w) < 2:
            continue
        out[w] = {"ms_sil": f["ms_sil"], "tonica": f.get("tonica"), "oida": f["oida"], "f0": f.get("f0")}
    return out


# ---------------------------------------------------------------- alumnas (voces gratis)
async def _decir_con_marcas(texto, voz, rate, pitch, ruta):
    import edge_tts
    com = edge_tts.Communicate(texto, voz, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz", boundary="WordBoundary")
    marcas = []
    with open(ruta, "wb") as fh:
        async for ch in com.stream():
            if ch["type"] == "audio":
                fh.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                a = ch["offset"] / 1e7
                marcas.append((ch["text"], a, a + ch["duration"] / 1e7))
    return marcas


def decir(texto, voz, rate, pitch, ruta, intentos=3):
    for k in range(intentos):
        try:
            m = asyncio.run(_decir_con_marcas(texto, voz, rate, pitch, ruta))
            if os.path.getsize(ruta) > 2000:
                return m
        except Exception as ex:   # noqa: BLE001
            print(f"  {voz}: {type(ex).__name__} {str(ex)[:80]}")
        import time
        time.sleep(3 * (k + 1))
    return None


def voces_gratis(idioma="es"):
    """Todas las voces gratis de Microsoft que hablan ese idioma (las de su país y las multilingües)."""
    import edge_tts
    vs = asyncio.run(edge_tts.list_voices())
    out = [v["ShortName"] for v in vs if v["Locale"].startswith(idioma + "-")]
    out += [v["ShortName"] for v in vs if "Multilingual" in v["ShortName"] and v["ShortName"] not in out]
    return sorted(set(out))


_UT = {}


def utmos(wav):
    """Nota de naturalidad 1 a 5 (la misma del Panel, regla 729): promedio de trozos de 8 s."""
    import numpy as np
    import naturalidad
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    paso = 16000 * 8
    trozos = [a[i:i + paso] for i in range(0, max(1, len(a) - paso // 2), paso) if len(a[i:i + paso]) > 16000 * 3]
    notas = [naturalidad.nota(t) for t in trozos[:6]]
    return round(sum(notas) / len(notas), 3) if notas else None


def receta(maestra, alumna, base_rate, base_pitch):
    """Ajuste que acerca la alumna a la maestra. Topes prudentes para no deformar la voz."""
    def tope(v, a, b):
        return max(a, min(b, v))
    r = {"rate": base_rate, "pitch": base_pitch, "melodia": 1.0, "pausas": {}}
    if maestra.get("silabas_por_seg") and alumna.get("silabas_por_seg"):
        r["rate"] = int(round(tope(base_rate + 100 * (maestra["silabas_por_seg"] / alumna["silabas_por_seg"] - 1), base_rate - 15, base_rate + 15)))
    if maestra.get("melodia_st") and alumna.get("melodia_st"):
        r["melodia"] = round(tope(maestra["melodia_st"] / alumna["melodia_st"], 1.0, 1.45), 2)
    for s, v in (maestra.get("pausas") or {}).items():
        if s != "sin_signo" and v.get("mediana") is not None and v.get("n", 0) >= 3:
            r["pausas"][s] = v["mediana"]
    return r


def aplicar_pausas(wav_ent, wav_sal, filas, objetivo):
    """Rearma el audio palabra por palabra dejando después de cada signo la pausa de la maestra (mediana de su signo)."""
    import numpy as np
    import soundfile as sf
    a, sr = sf.read(wav_ent)
    piezas, cursor = [], 0
    for k, f in enumerate(filas):
        fin = int(f["fin"] * sr)
        sig = int(filas[k + 1]["ini"] * sr) if k + 1 < len(filas) else len(a)
        piezas.append(a[cursor:fin])
        meta = objetivo.get(f["signo"] or "sin_signo")
        hueco = a[fin:sig]
        if meta is not None and f["signo"] and k + 1 < len(filas):
            n = int(meta * sr)
            if len(hueco) >= n:
                hueco = np.concatenate([hueco[: n // 2], hueco[len(hueco) - (n - n // 2):]]) if n > 0 else hueco[:0]
            else:
                hueco = np.concatenate([hueco, np.zeros(n - len(hueco))])
        piezas.append(hueco)
        cursor = sig
    sf.write(wav_sal, np.concatenate(piezas), sr)


def con_receta(mp3, filas, r, salida_mp3):
    import estilo_voz
    tmp = salida_mp3 + ".d"
    os.makedirs(tmp, exist_ok=True)
    a = a_wav(mp3, os.path.join(tmp, "a.wav"), 24000)
    b = os.path.join(tmp, "b.wav")
    aplicar_pausas(a, b, filas, r["pausas"])
    c = os.path.join(tmp, "c.wav")
    estilo_voz.amplia_melodia(b, c, r["melodia"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", c, "-af", estilo_voz.FILTRO_SULAFAT, "-ac", "1", "-ar", "24000",
                    "-c:a", "libmp3lame", "-b:a", "96k", salida_mp3], check=True, timeout=300)


def distancia(m, a):
    """Qué tan lejos está la alumna de la maestra (0 = igual). Suma de diferencias relativas en lo que más se oye."""
    d, n = 0.0, 0
    for k, peso in (("silabas_por_seg", 1.0), ("melodia_st", 1.0), ("caida_final_st", 0.5), ("alarga_final", 0.5)):
        if m.get(k) and a.get(k):
            d += peso * abs(a[k] - m[k]) / abs(m[k])
            n += 1
    for s in ("coma", "punto"):
        pm, pa = (m.get("pausas") or {}).get(s, {}).get("mediana"), (a.get("pausas") or {}).get(s, {}).get("mediana")
        if pm and pa is not None:
            d += 0.5 * abs(pa - pm) / pm
            n += 1
    return round(d / n, 3) if n else None


# ---------------------------------------------------------------- día
def texto_del_dia(fecha, idioma, carpeta):
    if idioma == "es":
        g = json.load(open(os.path.join(RAIZ, "datos", "audio-guion", f"{fecha}.json"), encoding="utf-8"))
        return g["texto"]
    ruta = os.path.join(carpeta, f"Cofrade-News-{fecha}-resumen-{idioma}.json")
    return json.load(open(ruta, encoding="utf-8"))["texto"]


def mp3_del_dia(fecha, idioma, carpeta):
    suf = "" if idioma == "es" else f"-{idioma}"
    return os.path.join(carpeta, f"Cofrade-News-{fecha}-resumen{suf}.mp3")


def primeras_frases(texto, seg_objetivo=40, letras_por_seg=14):
    """Trozo del texto de unos 40 s, cortado en fin de frase (para probar muchas voces sin gastar horas)."""
    out, n = [], 0
    for fr in re.split(r"(?<=[.!?])\s+", texto):
        out.append(fr)
        n += len(fr)
        if n >= seg_objetivo * letras_por_seg:
            break
    return " ".join(out)


def analizar(fecha, carpeta, rapido=False, pilotos=None):
    import numpy as np  # noqa: F401
    pilotos = pilotos or os.path.join(carpeta, "pilotos")
    os.makedirs(pilotos, exist_ok=True)
    dia = {"fecha": fecha, "maestra": {}, "lexico": {}, "alumnas": [], "para_el_oido": [], "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    filas_maestra = {}
    for l in IDIOMAS:
        mp3 = mp3_del_dia(fecha, l, carpeta)
        if not os.path.exists(mp3):
            print(f"MAESTRA {l}: no está el audio")
            continue
        if not es_gemini(mp3):
            print(f"MAESTRA {l}: hoy no es Gemini (salió con la voz de respaldo); no sirve de maestra")
            continue
        try:
            texto = texto_del_dia(fecha, l, carpeta)
        except Exception as ex:   # noqa: BLE001
            print(f"MAESTRA {l}: sin texto ({type(ex).__name__})")
            continue
        wav = a_wav(mp3, os.path.join(carpeta, f"maestra-{l}.wav"))
        filas = alinear(tokens(texto), oir_palabras(wav, l), l)
        med = prosodia(wav, filas)
        dia["maestra"][l] = perfil(filas, med, mp3=mp3, idioma=l)
        dia["maestra"][l]["utmos"] = utmos(wav)
        dia["lexico"][l] = lexico(filas, l)
        filas_maestra[l] = (texto, filas)
        print(f"MAESTRA {l}: {json.dumps(dia['maestra'][l], ensure_ascii=False)[:300]}")

    if "es" not in filas_maestra:
        print("Sin maestra en español hoy: no hay comparación")
        return dia
    texto_es, filas_es = filas_maestra["es"]
    trozo = primeras_frases(texto_es)
    n_pal = len(tokens(trozo))
    fin_trozo = filas_es[n_pal - 1]["fin"] + 0.3 if n_pal <= len(filas_es) else None
    m_trozo = None
    if fin_trozo:
        ref = os.path.join(pilotos, "0-maestra-Sulafat.mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3_del_dia(fecha, "es", carpeta), "-t", f"{fin_trozo:.2f}", "-c:a", "libmp3lame", "-b:a", "96k", ref], check=True)
        wref = a_wav(ref, os.path.join(carpeta, "maestra-trozo.wav"))
        fm = [dict(f) for f in filas_es[:n_pal]]
        med = prosodia(wref, fm)
        m_trozo = perfil(fm, med, mp3=ref)
        m_trozo["utmos"] = utmos(wref)
        dia["maestra_trozo"] = m_trozo
        print(f"MAESTRA trozo ({fin_trozo:.0f} s): UTMOS {m_trozo['utmos']}")
    m_ref = m_trozo or dia["maestra"]["es"]

    candidatas = [(n, v, r, p, True) for n, (v, r, p) in PODCAST.items()]
    if not rapido:
        try:
            ya = {v for _, v, _, _, _ in candidatas}
            candidatas += [(v, v, 0, 0, False) for v in voces_gratis("es") if v not in ya]
        except Exception as ex:   # noqa: BLE001
            print(f"lista de voces: {type(ex).__name__} {ex}")
    for nombre, voz, rate, pitch, es_podcast in candidatas:
        ruta = os.path.join(carpeta, f"alumna-{voz}.mp3")
        marcas = decir(trozo, voz, rate, pitch, ruta)
        if not marcas:
            continue
        wav = a_wav(ruta, ruta[:-4] + ".wav")
        filas = alinear(tokens(trozo), marcas, "xx")
        med = prosodia(wav, filas)
        pa = perfil(filas, med, mp3=ruta)
        pa["utmos"] = utmos(wav)
        fila = {"nombre": nombre, "voz": voz, "podcast": es_podcast, "rate": rate, "pitch": pitch, "perfil": pa,
                "distancia": distancia(m_ref, pa)}
        if m_ref.get("utmos") and pa.get("utmos"):
            fila["nota_relativa"] = round(4 * pa["utmos"] / m_ref["utmos"], 2)
        dia["alumnas"].append(fila)
        print(f"ALUMNA {nombre:38s} UTMOS {pa.get('utmos')} · distancia {fila['distancia']} · relativa {fila.get('nota_relativa')}")

    # receta y prueba: voces del Podcast siempre, más las 3 mejores voces gratis por UTMOS
    nuevas = sorted([a for a in dia["alumnas"] if not a["podcast"] and a["perfil"].get("utmos")], key=lambda a: -a["perfil"]["utmos"])[:3]
    for a in [x for x in dia["alumnas"] if x["podcast"]] + nuevas:
        rc = receta(m_ref, a["perfil"], a["rate"], a["pitch"])
        ruta = os.path.join(carpeta, f"receta-{a['voz']}.mp3")
        marcas = decir(trozo, a["voz"], rc["rate"], rc["pitch"], ruta)
        if not marcas:
            continue
        filas = alinear(tokens(trozo), marcas, "xx")
        sal = os.path.join(pilotos, f"{'1' if a['podcast'] else '3'}-{a['nombre']}-con-receta.mp3")
        try:
            con_receta(ruta, filas, rc, sal)
        except Exception as ex:   # noqa: BLE001
            print(f"receta {a['nombre']}: {type(ex).__name__} {ex}")
            continue
        wav = a_wav(sal, sal[:-4] + ".wav")     # la duración cambió con las pausas: de la versión con receta se mide la nota
        a["receta"] = rc
        a["utmos_receta"] = utmos(wav)
        if m_ref.get("utmos") and a["utmos_receta"]:
            a["nota_relativa_receta"] = round(4 * a["utmos_receta"] / m_ref["utmos"], 2)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(carpeta, f"alumna-{a['voz']}.mp3"), "-c:a", "libmp3lame", "-b:a", "96k",
                        os.path.join(pilotos, f"{'2' if a['podcast'] else '4'}-{a['nombre']}-como-hoy.mp3")], check=True)
        print(f"RECETA {a['nombre']:30s} {rc} → UTMOS {a.get('utmos_receta')} (antes {a['perfil'].get('utmos')})")

    # palabras que la maestra dice claras y la voz del Podcast no (las reconoce el oído en la maestra, no en la alumna)
    claras = {f["w"] for f in filas_es if f["oida"]}
    for a in [x for x in dia["alumnas"] if x["podcast"] and x["voz"].startswith("es-")]:
        ruta = os.path.join(carpeta, f"alumna-{a['voz']}.wav")
        try:
            oidas = oir_palabras(ruta, "es")
        except Exception as ex:   # noqa: BLE001
            print(f"oído {a['nombre']}: {type(ex).__name__}")
            continue
        f3 = alinear(tokens(trozo), oidas, "es")
        a["oidas"] = round(sum(1 for f in f3 if f["oida"]) / max(1, len(f3)), 3)
        for f in f3:
            if not f["oida"] and f["w"] in claras and len(f["w"]) >= 3 and f["w"] not in dia["para_el_oido"]:
                dia["para_el_oido"].append(f["w"])
    return dia


def mediana_ventana(dias, l="es"):
    vals = [d["maestra"].get(l) for d in dias[-VENTANA:] if d.get("maestra", {}).get(l)]
    if not vals:
        return {}
    out = {}
    for k in ("silabas_por_seg", "palabras_por_min", "tono_hz", "melodia_st", "caida_final_st", "alarga_nombres", "alarga_final", "acento_correcto", "lufs", "utmos"):
        v = [x[k] for x in vals if x.get(k) is not None]
        if v:
            out[k] = round(st.median(v), 3)
    pausas = {}
    for x in vals:
        for s, p in (x.get("pausas") or {}).items():
            if p.get("mediana") is not None:
                pausas.setdefault(s, []).append(p["mediana"])
    out["pausas"] = {s: round(st.median(v), 3) for s, v in pausas.items()}
    out["dias"] = len(vals)
    return out


def guardar(dia, ruta=SALIDA):
    try:
        data = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        data = {"_nota": "Voz maestra (regla 760): perfil diario de la voz pagada del Resumen (Gemini Sulafat), comparación con las voces gratis y recetas. Medianas de 7 días en «perfil_7d»."}
    dias = [d for d in data.get("dias", []) if d.get("fecha") != dia["fecha"]] + [dia]
    dias = sorted(dias, key=lambda d: d["fecha"])[-DIAS_GUARDADOS:]
    data["dias"] = dias
    data["perfil_7d"] = {l: mediana_ventana(dias, l) for l in IDIOMAS if mediana_ventana(dias, l)}
    mejores = sorted([a for a in dia.get("alumnas", []) if a.get("perfil", {}).get("utmos")], key=lambda a: -max(a["perfil"]["utmos"], a.get("utmos_receta") or 0))
    data["ultimo"] = {"fecha": dia["fecha"], "maestra_es_utmos": (dia.get("maestra_trozo") or {}).get("utmos"),
                      "ranking": [{"nombre": a["nombre"], "utmos": a["perfil"]["utmos"], "utmos_receta": a.get("utmos_receta"),
                                   "relativa": a.get("nota_relativa"), "relativa_receta": a.get("nota_relativa_receta"),
                                   "distancia": a.get("distancia")} for a in mejores[:12]],
                      "para_el_oido": dia.get("para_el_oido", [])[:20]}
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)
    return data


def para_el_oido(tope=15, ruta=SALIDA):
    """Lo lee el Oído diario: palabras que la maestra dice claras y la voz del Podcast no."""
    try:
        return json.load(open(ruta, encoding="utf-8")).get("ultimo", {}).get("para_el_oido", [])[:tope]
    except (OSError, ValueError):
        return []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["analizar"])
    ap.add_argument("--fecha", default=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat())
    ap.add_argument("--carpeta", required=True)
    ap.add_argument("--rapido", action="store_true", help="solo las 4 voces del Podcast (sin el concurso de todas las voces)")
    a = ap.parse_args(argv)
    dia = analizar(a.fecha, a.carpeta, a.rapido)
    guardar(dia)
    print(json.dumps({"ultimo": json.load(open(SALIDA, encoding="utf-8"))["ultimo"]}, ensure_ascii=False, indent=1)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
