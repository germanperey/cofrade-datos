# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Exclamación natural (regla 657, 28-12-2026).

Germán (01:30), sobre «¡Sé taánnntos!»: «Suena muchísimo mejor, pero intenta que suene más humana y natural... Analiza la voz y
optimízala, para que parezca una voz de mujer real».

Lo que se midió en la demo D2a (Praat, tono cada 10 ms):
  1. La «a» alargada se queda PLANA en 200 a 210 Hz durante 0,25 s. Un tono sostenido sin movimiento es la marca de una voz
     sintética; una mujer que exclama alegre sube a un pico en la sílaba fuerte y baja deslizando, con un leve temblor.
  2. «tos» vuelve a saltar hacia arriba (178 → 213 Hz): en una persona la frase sigue bajando hasta el final.
  3. Tras el «!» la voz calla 1 segundo antes de «Felices»: una persona sigue a los 0,3 a 0,45 s.
  4. Alargar escribiendo «nnn» estira la consonante; una persona alarga la vocal.

Este módulo corrige un audio ya grabado, sin cambiar las palabras:
  exclamacion(wav_ent, wav_sal, ...) busca la primera frase (hasta el primer silencio), su segundo tramo con voz (la sílaba fuerte
  «tán»), alarga la vocal con PSOLA, le da una curva de tono humana (subida al pico, bajada suave, temblor de 5,5 Hz) con un leve
  crescendo, y acorta la pausa que sigue. Si algo no calza (frase muy corta, sin tramos con voz), deja el audio igual.
"""
import math
import random

PERFIL = {"estirar": 1.8, "pico_st": 4.5, "vibrato": 0.012, "pausa": 0.42, "estirar_e": 1.0, "pico_e": 0.0, "tono_st": 0.0}


def _tramos(f0, t, umbral=0.0):
    out, st = [], None
    for i, x in enumerate(f0):
        if x > umbral and st is None:
            st = i
        if (x <= umbral or i == len(f0) - 1) and st is not None:
            out.append((t[st], t[i - 1] if x <= umbral else t[i]))
            st = None
    return out


def _silencios(snd, minimo=0.25, piso_db=-35.0):
    import numpy as np
    x = snd.values[0]
    sr = snd.sampling_frequency
    w = int(sr * 0.01)
    e = np.array([np.sqrt(np.mean(x[i:i + w] ** 2)) + 1e-9 for i in range(0, len(x) - w, w)])
    db = 20 * np.log10(e / e.max())
    sil, out, st = db < piso_db, [], None
    for i, s in enumerate(sil):
        if s and st is None:
            st = i
        if (not s or i == len(sil) - 1) and st is not None:
            if (i - st) * 0.01 >= minimo:
                out.append((st * 0.01, i * 0.01))
            st = None
    return out


def exclamacion(wav_ent, wav_sal, estirar=None, pico_st=None, vibrato=None, pausa=None, semilla=7, estirar_e=None, pico_e=None, tono_st=None,
                db_a=2.0, db_e=0.0):
    import numpy as np
    import parselmouth
    from parselmouth.praat import call
    estirar = PERFIL["estirar"] if estirar is None else estirar
    pico_st = PERFIL["pico_st"] if pico_st is None else pico_st
    vibrato = PERFIL["vibrato"] if vibrato is None else vibrato
    pausa = PERFIL["pausa"] if pausa is None else pausa
    estirar_e = PERFIL["estirar_e"] if estirar_e is None else estirar_e   # regla 660: también se carga la «é» de «Sé»
    pico_e = PERFIL["pico_e"] if pico_e is None else pico_e
    tono_st = PERFIL["tono_st"] if tono_st is None else tono_st          # regla 660: algo más grave = más cálida
    snd = parselmouth.Sound(wav_ent)
    sil = [s for s in _silencios(snd) if s[0] > 0.15]
    if not sil:
        snd.save(wav_sal, "WAV")
        return False
    fin1 = sil[0][0]                                   # fin de «¡Sé tántos!»
    p = snd.to_pitch(0.01, 100, 500)
    f0, t = p.selected_array["frequency"], p.xs()
    tr = [x for x in _tramos(f0, t) if x[1] <= fin1 + 0.02 and x[1] - x[0] >= 0.02]
    if len(tr) < 2:
        snd.save(wav_sal, "WAV")
        return False
    a0, a1 = tr[1]                                     # sílaba fuerte: «tán»
    v1 = a0 + (a1 - a0) * 0.75                         # la vocal es el primer 75 % del tramo (después viene la «n»)
    med = float(np.median(f0[(t >= tr[0][0]) & (t <= fin1) & (f0 > 0)]))
    man = call(snd, "To Manipulation", 0.01, 100, 500)
    # 1) Duración: solo la vocal se alarga, con entrada y salida suaves.
    dur = call("Create DurationTier", "d", snd.xmin, snd.xmax)
    e0, e1 = tr[0]
    if estirar_e != 1.0 and e1 - e0 > 0.03:            # «Sé» → «Séé»: se alarga la vocal entera, con bordes suaves
        call(dur, "Add point", e0 - 0.001, 1.0)
        call(dur, "Add point", e0 + 0.01, estirar_e)
        call(dur, "Add point", e1 - 0.01, estirar_e)
        call(dur, "Add point", min(e1 + 0.01, a0 - 0.01), 1.0)
    call(dur, "Add point", a0 - 0.001, 1.0)
    call(dur, "Add point", a0 + 0.015, estirar)
    call(dur, "Add point", v1 - 0.01, estirar)
    call(dur, "Add point", v1 + 0.015, 1.0)
    # 3) Pausa tras el «!»: se acorta a «pausa» segundos.
    s0, s1 = sil[0]
    largo = s1 - s0
    if largo > pausa + 0.05:
        k = max(0.2, pausa / largo)
        call(dur, "Add point", s0 + 0.01, 1.0)
        call(dur, "Add point", s0 + 0.03, k)
        call(dur, "Add point", s1 - 0.03, k)
        call(dur, "Add point", s1 - 0.01, 1.0)
    call([dur, man], "Replace duration tier")
    # 2) Curva de tono humana en la primera frase; el resto queda como estaba.
    tier = call(man, "Extract pitch tier")
    n = call(tier, "Get number of points")
    pts = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
    rnd = random.Random(semilla)
    nuevo = call("Create PitchTier", "humana", snd.xmin, snd.xmax)
    pico = med * 2 ** (pico_st / 12)
    for tt, v in pts:
        if tt < tr[0][0] or tt > fin1:
            call(nuevo, "Add point", tt, v)
            continue
        if tt < a0:                                     # «Sé»: sube hacia la sílaba fuerte; con pico_e, la «é» también se carga
            x = (tt - tr[0][0]) / max(0.01, a0 - tr[0][0])
            xe = min(1.0, max(0.0, (tt - tr[0][0]) / max(0.01, tr[0][1] - tr[0][0])))
            obj = med * 2 ** ((1.5 + 1.0 * x + pico_e * math.sin(xe * math.pi * 0.85)) / 12)
            obj *= 1 + vibrato * 0.7 * math.sin(2 * math.pi * 5.5 * (tt - tr[0][0]))
        elif tt <= a1:                                  # «tán»: sube al pico (30 %) y baja deslizando
            x = (tt - a0) / max(0.01, a1 - a0)
            if x < 0.3:
                obj = med * 2 ** ((2.5 + (pico_st - 2.5) * math.sin(x / 0.3 * math.pi / 2)) / 12)
            else:
                y = (x - 0.3) / 0.7
                obj = pico * 2 ** ((-(pico_st + 1.5) * (1 - math.cos(y * math.pi / 2))) / 12)
            obj *= 1 + vibrato * math.sin(2 * math.pi * 5.5 * (tt - a0))
        else:                                           # «tos»: sigue bajando hasta el final, sin volver a subir
            x = (tt - a1) / max(0.01, fin1 - a1)
            obj = med * 2 ** ((-1.6 - 1.4 * x) / 12)
        obj *= 1 + rnd.uniform(-0.004, 0.004)           # micro-irregularidad de una voz real
        obj *= 2 ** (tono_st / 12)
        call(nuevo, "Add point", tt, max(100, min(500, obj)))
    call([nuevo, man], "Replace pitch tier")
    out = call(man, "Get resynthesis (overlap-add)")
    # Volumen por sílaba (regla 661): db_e en la «é» y db_a en «tán», medidos sobre el audio ya alargado (los tiempos cambian).
    x = out.values[0].copy()
    sr = out.sampling_frequency
    po = out.to_pitch(0.01, 100, 500)
    tro = [y for y in _tramos(po.selected_array["frequency"], po.xs()) if y[1] - y[0] >= 0.02][:2]
    for (b0, b1), g in zip(tro, (db_e, db_a)):
        i0, i1 = int(b0 * sr), min(len(x), int(b1 * sr))
        if g and i1 > i0 + 10:
            x[i0:i1] *= 1 + (10 ** (g / 20) - 1) * np.sin(np.linspace(0, math.pi, i1 - i0))
    x = np.clip(x, -0.99, 0.99)
    parselmouth.Sound(x, sr).save(wav_sal, "WAV")
    return True


# Regla 660 (28-12-2026, Germán 01:47: «que suene más humana, con voz más cálida»). Calidez: más cuerpo en los medios graves
# (200-350 Hz), menos brillo duro en 2,5-5 kHz (donde la voz sintética «pica») y agudos extremos más suaves. Ajuste leve (±2,5 dB)
# para que la exclamación no suene a otra voz al lado del resto de la lectura.
FILTRO_CALIDO = ("equalizer=f=260:t=o:w=1.3:g=2.5,equalizer=f=3200:t=o:w=1.4:g=-2.5,highshelf=f=7500:g=-2,"
                 "alimiter=limit=0.95:level=false")


def respiro(wav_ent, wav_sal, dur=0.22, nivel_db=-34.0, semilla=3):
    """Inspiración suave antes de la exclamación (ruido filtrado como el aire al entrar), al comienzo del primer silencio previo."""
    import numpy as np
    import parselmouth
    snd = parselmouth.Sound(wav_ent)
    x, sr = snd.values[0].copy(), snd.sampling_frequency
    v = np.flatnonzero(np.abs(x) > 0.02 * np.abs(x).max())
    if not len(v) or v[0] / sr < dur + 0.03:
        snd.save(wav_sal, "WAV")
        return False
    n = int(dur * sr)
    r = np.random.default_rng(semilla).standard_normal(n)
    f = np.fft.rfft(r)
    fr = np.fft.rfftfreq(n, 1 / sr)
    f *= np.exp(-((np.log(fr + 1) - np.log(1400)) ** 2) / 0.9)    # banda del aire, centrada en 1,4 kHz
    r = np.fft.irfft(f, n)
    r *= np.sin(np.linspace(0, np.pi, n)) ** 1.5
    r *= (10 ** (nivel_db / 20)) * np.abs(x).max() / (np.abs(r).max() + 1e-9)
    i0 = v[0] - n - int(0.03 * sr)
    x[i0:i0 + n] += r
    parselmouth.Sound(x, sr).save(wav_sal, "WAV")
    return True
