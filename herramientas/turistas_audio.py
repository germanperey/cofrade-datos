"""Regla 292 (13-12-2026, Germán 18:42): audio resumen de «Datos para Turistas» en 5 idiomas, para escucharlo en el aeropuerto mientras
se retiran las maletas y se pasa por Policía Internacional y el SAG. Los guiones viven en datos/turistas-audio/<idioma>.txt (solo datos
verificados que ya están en www.cofrad.es/bienvenida). Voz: Google Gemini (un pedido por idioma, capa gratis); si no responde, la voz
de Microsoft de ese idioma. Salida: <carpeta>/bienvenida-<idioma>.mp3 y voces.json con la voz usada en cada idioma.
Uso: python3 herramientas/turistas_audio.py <carpeta> [es en pt fr de] [--solo-microsoft]"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio_dia as A   # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOZ_MS = {"es": "es-CL-CatalinaNeural", "en": "en-US-AvaMultilingualNeural", "pt": "pt-BR-FranciscaNeural",
          "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}
TITULO = {"es": "Bienvenido a Chile · Cofrade News", "en": "Welcome to Chile · Cofrade News", "pt": "Bem-vindo ao Chile · Cofrade News",
          "fr": "Bienvenue au Chili · Cofrade News", "de": "Willkommen in Chile · Cofrade News"}


def guion(l):
    return open(os.path.join(RAIZ, "datos", "turistas-audio", f"{l}.txt"), encoding="utf-8").read().strip()


def microsoft(texto, l, salida):
    partes = [p.strip() for p in texto.split("\n\n") if p.strip()]
    with tempfile.TemporaryDirectory() as tmp:
        rutas = A.voz_respaldo(partes, tmp, voz=VOZ_MS[l])
        lista = os.path.join(tmp, "l.txt")
        silencio = os.path.join(tmp, "s.mp3")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.6", "-b:a", "64k", silencio], check=True)
        with open(lista, "w") as f:
            for r in rutas:
                f.write(f"file '{r}'\nfile '{silencio}'\n")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ac", "1", "-ar", "24000", "-b:a", "64k", "-metadata", f"title={TITULO[l]}", "-metadata", "artist=Cofrade News",
                        "-metadata", f"comment=voz: Microsoft · {VOZ_MS[l]}", salida], check=True)


def main(argv):
    carpeta = argv[1]
    os.makedirs(carpeta, exist_ok=True)
    solo_ms = "--solo-microsoft" in argv
    idiomas = [x for x in argv[2:] if x in VOZ_MS] or list(VOZ_MS)
    voces = {}
    for l in idiomas:
        texto, salida = guion(l), os.path.join(carpeta, f"bienvenida-{l}.mp3")
        if not solo_ms and A.voz_gemini(texto, l, salida, TITULO[l], len(texto.split())):
            voces[l] = "Google Gemini · " + A.GEMINI_VOZ
        else:
            microsoft(texto, l, salida)
            voces[l] = "Microsoft · " + VOZ_MS[l]
        seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", salida],
                                   capture_output=True, text=True, check=True).stdout.strip() or 0)
        if seg < 45:
            raise SystemExit(f"{l}: el audio quedó muy corto ({seg:.0f} s)")
        print(f"LISTO {l} · {seg:.0f} s · {voces[l]}")
    json.dump(voces, open(os.path.join(carpeta, "voces.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)
