#!/usr/bin/env python3
"""Radio Cofradía (11-12-2026): convierte los guiones de conversación (Paloma y Lorenzo) en un MP3 por programa,
con las voces neuronales gratuitas de Microsoft (edge-tts), las mismas que Germán eligió en el piloto.
Reemplaza el paso manual de NotebookLM (sin API pública para cuentas normales) por uno automático en GitHub.

Uso: python3 herramientas/radio_cofradia.py datos/radio/guiones-piloto.json --salida /tmp/radio
Guion: [{"id": "pulso", "t": "El Pulso de la Mañana", "g": [["P", "texto"], ["L", "texto"], ...]}, ...]
Sale: <salida>/<id>.mp3 y <salida>/indice.json (título, duración en segundos, voces).
"""
import argparse, asyncio, json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dia import hablar  # cifras en palabras, siglas, sin símbolos

VOCES = {"P": "es-US-PalomaNeural", "L": "es-CL-LorenzoNeural"}
RITMO = {"P": "+6%", "L": "+3%"}   # conversación, un poco más viva que la lectura
PAUSA = 0.28                        # segundos entre turnos


async def _turno(texto, quien, ruta):
    import edge_tts
    for k in range(4):
        try:
            await edge_tts.Communicate(texto, VOCES[quien], rate=RITMO[quien]).save(ruta)
            if os.path.getsize(ruta) > 2000:
                return
        except Exception:  # noqa: BLE001 — se reintenta
            pass
        await asyncio.sleep(2 + 3 * k)
    raise RuntimeError(f"Sin audio para {quien}: {texto[:60]}")


def _dur(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def programa(p, salida, tmp):
    piezas = []
    for k, (quien, texto) in enumerate(p["g"]):
        if quien not in VOCES:
            raise ValueError(f"{p['id']}: locutor desconocido {quien!r}")
        r = os.path.join(tmp, f"{p['id']}-{k:03d}.mp3")
        asyncio.run(_turno(hablar(texto), quien, r))
        w = r[:-4] + ".wav"   # todo a WAV igual (24 kHz, mono) para unir sin saltos ni errores de decodificación
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", r, "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", w], check=True)
        piezas.append(w)
    silencio = os.path.join(tmp, "pausa.wav")
    if not os.path.exists(silencio):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                        "-t", str(PAUSA), "-c:a", "pcm_s16le", silencio], check=True)
    lista = os.path.join(tmp, f"{p['id']}.txt")
    with open(lista, "w") as f:
        for i, r in enumerate(piezas):
            if i:
                f.write(f"file '{silencio}'\n")
            f.write(f"file '{r}'\n")
    final = os.path.join(salida, f"{p['id']}.mp3")
    parcial = final + ".parcial.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "64k", parcial], check=True)
    os.replace(parcial, final)
    marcas, t = [], 0.0   # segundo en que empieza cada turno, para resaltar el guion mientras suena
    for w in piezas:
        marcas.append(round(t, 2))
        t += _dur(w) + PAUSA
    return {"id": p["id"], "t": p["t"], "seg": round(_dur(final)), "turnos": len(piezas), "marcas": marcas}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("guion")
    a.add_argument("--salida", required=True)
    a.add_argument("--solo", help="ids separados por coma")
    o = a.parse_args()
    progs = json.load(open(o.guion, encoding="utf-8"))
    if o.solo:
        progs = [p for p in progs if p["id"] in o.solo.split(",")]
    os.makedirs(o.salida, exist_ok=True)
    hechos, fallas = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for p in progs:
            try:
                hechos.append(programa(p, o.salida, tmp))
                print(f"OK {p['id']}: {hechos[-1]['seg']} s")
            except Exception as ex:  # noqa: BLE001 — un programa caído no bota a los demás
                fallas.append(p["id"])
                print(f"FALLÓ {p['id']}: {ex}")
    json.dump({"voces": VOCES, "programas": hechos, "fallas": fallas}, open(os.path.join(o.salida, "indice.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 1 if not hechos else 0


if __name__ == "__main__":
    sys.exit(main())
