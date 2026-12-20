"""Piloto de voz propia de Cofrade (regla 444, 20-12-2026). Graba la misma frase con varias voces y mide el tiempo de cada una.

  python3 herramientas/voz_propia_piloto.py <carpeta>            piloto de 6 voces
  python3 herramientas/voz_propia_piloto.py <carpeta> --marca    la voz F (Locutora Cofrade en inglés, la que eligió
                                                                 Germán el 20-12) hablando español, portugués, francés y alemán

Cada voz es independiente: si una falla (modelo que no baja, poca memoria), se anota y siguen las demás.
"""
import asyncio
import json
import os
import sys
import time

FRASE = ("Buenos días, les saluda Cofrade News. Esta es una frase de prueba para comparar voces. "
         "El dólar abre la semana con calma, y en La Serena la feria navideña sigue abierta hasta el veinticuatro de diciembre. "
         "¡Y atención!, porque para el fin de semana se esperan treinta y dos grados en Santiago.")
FRASE_EN = ("Good morning, this is Cofrade News. This is a test sentence to compare voices. "
            "The Chilean peso opens the week calmly, and the Christmas fair in La Serena stays open until December twenty-fourth.")
DISENO_F = ("Voz femenina de locutora de radio chilena de unos 35 años, cálida, alegre y cercana, con una sonrisa en la voz, "
            "ritmo ágil y natural, dicción clara, acento latinoamericano suave.")
DISENO_M = ("Voz masculina de locutor de radio chileno de unos 40 años, grave, cálida y segura, cercana y amable, "
            "ritmo natural, dicción clara, acento latinoamericano suave.")


# Misma frase en cada idioma para la prueba de «una sola voz de marca» (20-12-2026, 04:45).
FRASES_MARCA = {
    "es": ("Spanish", FRASE),
    "pt": ("Portuguese", "Bom dia, aqui é o Cofrade News. O peso chileno abre a semana com calma, e a feira de Natal de La Serena "
                         "continua aberta até vinte e quatro de dezembro. E atenção: no fim de semana, Santiago pode chegar a trinta e dois graus."),
    "fr": ("French", "Bonjour, ici Cofrade News. Le peso chilien ouvre la semaine dans le calme, et le marché de Noël de La Serena "
                     "reste ouvert jusqu'au vingt-quatre décembre. Et attention : ce week-end, il pourrait faire trente-deux degrés à Santiago."),
    "de": ("German", "Guten Morgen, hier ist Cofrade News. Der chilenische Peso startet ruhig in die Woche, und der Weihnachtsmarkt "
                     "in La Serena bleibt bis zum vierundzwanzigsten Dezember geöffnet. Und Achtung: Am Wochenende werden in Santiago "
                     "bis zu zweiunddreißig Grad erwartet."),
}


def marca(carpeta, ref="f-ref.wav"):
    """La voz F (referencia en inglés) leyendo la misma noticia en 4 idiomas, con el modelo Base de Qwen3-TTS."""
    import torch
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel
    os.chdir(carpeta)
    torch.set_num_threads(os.cpu_count() or 4)
    tiempos = {}
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
    for cod, (idioma, texto) in FRASES_MARCA.items():
        def uno():
            t0 = time.time()
            wavs, sr = m.generate_voice_clone(text=texto, language=idioma, ref_audio=ref, ref_text=FRASE_EN)
            sf.write(f"g-marca-{cod}.wav", wavs[0], sr)
            tiempos[f"g-marca-{cod}-audio"] = {"segundos_grabando": round(time.time() - t0, 1), "audio_segundos": round(len(wavs[0]) / sr, 1)}
        medir(f"g-marca-{cod}", uno, tiempos)
    json.dump(tiempos, open("tiempos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def medir(nombre, fn, tiempos):
    t0 = time.time()
    try:
        fn()
        tiempos[nombre] = {"ok": True, "segundos_grabando": round(time.time() - t0, 1)}
    except Exception as ex:  # noqa: BLE001
        tiempos[nombre] = {"ok": False, "error": f"{type(ex).__name__}: {str(ex)[:200]}"}
    print(nombre, tiempos[nombre], flush=True)


def main(carpeta):
    os.chdir(carpeta)
    tiempos = {}

    def catalina():
        import edge_tts
        asyncio.run(edge_tts.Communicate(FRASE, "es-CL-CatalinaNeural", rate="+10%", pitch="+6Hz").save("a-catalina-actual.mp3"))
        os.system("ffmpeg -loglevel error -y -i a-catalina-actual.mp3 a-catalina-actual.wav && rm a-catalina-actual.mp3")
    medir("a-catalina-actual", catalina, tiempos)

    def kokoro():
        import soundfile as sf
        import numpy as np
        from kokoro import KPipeline
        p = KPipeline(lang_code="e")
        partes = [a for _, _, a in p(FRASE, voice="ef_dora")]
        sf.write("e-kokoro-dora.wav", np.concatenate(partes), 24000)
    medir("e-kokoro-dora", kokoro, tiempos)

    import torch
    import soundfile as sf
    torch.set_num_threads(os.cpu_count() or 4)

    def qwen_diseno():
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
        for archivo, diseno in (("c-qwen-locutora-cofrade.wav", DISENO_F), ("d-qwen-locutor-cofrade.wav", DISENO_M)):
            t0 = time.time()
            wavs, sr = m.generate_voice_design(text=FRASE, language="Spanish", instruct=diseno)
            sf.write(archivo, wavs[0], sr)
            tiempos[archivo[:-4]] = {"ok": True, "segundos_grabando": round(time.time() - t0, 1), "audio_segundos": round(len(wavs[0]) / sr, 1)}
            print(archivo, tiempos[archivo[:-4]], flush=True)
        del m
    medir("qwen-diseno (carga y 2 voces)", qwen_diseno, tiempos)

    def qwen_clon_ingles():
        from qwen_tts import Qwen3TTSModel
        if not os.path.exists("c-qwen-locutora-cofrade.wav"):
            raise RuntimeError("no existe la voz diseñada")
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
        wavs, sr = m.generate_voice_clone(text=FRASE_EN, language="English", ref_audio="c-qwen-locutora-cofrade.wav", ref_text=FRASE)
        sf.write("f-qwen-locutora-cofrade-ingles.wav", wavs[0], sr)
    medir("f-qwen-locutora-cofrade-ingles", qwen_clon_ingles, tiempos)

    json.dump(tiempos, open("tiempos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if "--marca" in sys.argv:
        marca(sys.argv[1])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else ".")
