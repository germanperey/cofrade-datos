"""Estilo «Sulafat» para las voces gratis de Microsoft (regla 405, 18-12-2026).

Germán (08:25): le encanta la voz de Google Sulafat del Resumen y pide analizar «todas las características, parámetros y
configuración» de esa voz para aplicarlas a Catalina, Emma y Paloma. Medido sobre el mismo texto (demo regla 403):

                     tono medio  rango (p10-p90)  palabras/min al hablar  pausas  brillo 1-5 kHz  volumen
  Google Sulafat       212 Hz       9,5 semitonos       151                5,8 s    +3,5 dB        -16 LUFS
  Catalina actual      187 Hz       7,9                 167               24,6 s    referencia     -19
  Emma                 183 Hz      10,1                 151               18,1 s    -2 dB          -19
  Paloma (+8 %)        185 Hz       6,7  (monótona)     187 (apurada)     23,1 s    referencia     -19

En peras y manzanas, Sulafat suena alegre por cinco cosas, y ninguna es hablar más rápido:
  1. Tono más alto (voz «sonriente»): unos 2 semitonos sobre Catalina y Paloma.
  2. Melodía amplia: sube y baja casi 10 semitonos; Paloma apenas 6,7 (por eso suena plana aunque vaya rápido).
  3. Casi no se detiene: 6 s de silencio en 73 s; las de Microsoft, 18 a 25 s. La agilidad está en las pausas, no en la velocidad.
  4. Voz adelante y clara: +3 a +4 dB entre 1 y 5 kHz (presencia), menos retumbo bajo 300 Hz, sin aire de sobra arriba.
  5. Más presente y pareja: -16 LUFS y compresión suave (9,8 dB de dinámica contra 11 a 12).

Este módulo aplica 2, 4 y 5 a un audio ya grabado (1 se pide en la grabación con pitch=+N Hz y 3 se arregla al unir las frases):
  amplia_melodia(): estira la melodía alrededor del tono medio (Praat, PSOLA), sin cambiar duración ni palabras.
  FILTRO_SULAFAT: ecualización y compresión con la forma del espectro de Sulafat.
"""
import os
import subprocess
import tempfile

FILTRO_SULAFAT = ("highpass=f=90,lowshelf=f=220:g=-2.5,equalizer=f=650:t=o:w=1.2:g=1.2,equalizer=f=1800:t=o:w=1.3:g=3,"
                  "equalizer=f=3600:t=o:w=1.0:g=2.2,highshelf=f=9000:g=-1.5,"
                  "acompressor=threshold=-22dB:ratio=2.2:attack=15:release=200:makeup=1.5,volume=2dB,alimiter=limit=0.95:level=false")

# Por voz: cuánto estirar la melodía (1 = igual) y cuántos Hz subir el tono al grabar. Medido contra Sulafat (9,5 semitonos).
PERFILES = {
    "es-CL-CatalinaNeural": {"melodia": 1.18, "tono": 6, "ritmo": 10},        # B aprobada (+10 %, +6 Hz) + melodía 7,9 → 9,3
    "en-US-EmmaMultilingualNeural": {"melodia": 1.0, "tono": 3, "ritmo": 8},   # D aprobada (+8 %, +3 Hz); su melodía ya es amplia
    "es-US-PalomaNeural": {"melodia": 1.42, "tono": 12, "ritmo": 0},           # sin apuro, tono sonriente y melodía 6,7 → 9,5
}


def amplia_melodia(wav_ent, wav_sal, factor, piso=110, techo=480):
    """Estira las subidas y bajadas del tono alrededor de su mediana (factor 1,4 = 40 % más melodía). Duración intacta."""
    import numpy as np
    import parselmouth
    from parselmouth.praat import call
    snd = parselmouth.Sound(wav_ent)
    if factor == 1.0 or snd.duration < 0.3:
        snd.save(wav_sal, "WAV")
        return
    man = call(snd, "To Manipulation", 0.01, piso, techo)
    tier = call(man, "Extract pitch tier")
    n = call(tier, "Get number of points")
    if n < 3:
        snd.save(wav_sal, "WAV")
        return
    pts = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
    med = float(np.median([v for _, v in pts]))
    nuevo = call("Create PitchTier", "nuevo", snd.xmin, snd.xmax)
    for t, v in pts:
        v2 = med * (v / med) ** factor
        call(nuevo, "Add point", t, min(techo, max(piso, v2)))
    call([nuevo, man], "Replace pitch tier")
    call(man, "Get resynthesis (overlap-add)").save(wav_sal, "WAV")


def estilo(ruta_mp3, voz, salida=None, bitrate="64k", sr=24000):
    """MP3 de una voz de Microsoft → mismo MP3 con el estilo Sulafat (melodía, timbre y presencia). Si algo falla, queda igual."""
    perfil = PERFILES.get(voz)
    salida = salida or ruta_mp3
    if not perfil:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, "a.wav"), os.path.join(tmp, "b.wav")
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta_mp3, "-ac", "1", "-ar", str(sr), a], check=True, timeout=120)
            amplia_melodia(a, b, perfil["melodia"])
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", b, "-af", FILTRO_SULAFAT, "-ar", str(sr), "-ac", "1",
                            "-c:a", "libmp3lame", "-b:a", bitrate, "-id3v2_version", "0", salida + ".e.mp3"], check=True, timeout=120)
            os.replace(salida + ".e.mp3", salida)
            return True
        except Exception as ex:   # noqa: BLE001 — la voz nunca queda sin audio por culpa del estilo
            print(f"aviso estilo_voz: {type(ex).__name__}: {ex}")
            if os.path.exists(salida + ".e.mp3"):
                os.remove(salida + ".e.mp3")
            return False
