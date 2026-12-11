#!/usr/bin/env python3
"""Radio Cofradía, motor v3 (11-12-2026): guiones de conversación (Paloma y Lorenzo) → un MP3 por programa,
con las voces neuronales gratuitas de Microsoft (edge-tts). Reemplaza el paso manual de NotebookLM.

Germán (11-12): «acorta el espacio entre una voz y otra, y en ocasiones que una de estas interrumpa sutilmente, para que se vea
como un diálogo natural». Por eso el audio no se pega turno tras turno: se mezcla en una línea de tiempo.
  · Se recorta el silencio que trae cada frase; entre turnos quedan 60 a 200 ms (como en una conversación real).
  · "i" = interrumpe: entra 350 ms antes de que el otro termine, y el otro se apaga suave.
  · "b" = reacción corta («ajá», «uf») dicha encima del otro, más bajita, sin cortar su frase.
  · Ritmo apenas distinto en cada frase y una cortina musical sintetizada (sin derechos de terceros).

Uso: python3 herramientas/radio_cofradia.py datos/radio/guiones-AAAA-MM-DD.json --salida /tmp/radio [--solo eco,pulso]
Turno: {"q": "P"|"L", "e": "etiqueta", "t": "texto", "o": ""|"i"|"b"}  (también acepta el formato viejo ["P", "texto"])
Sale: <salida>/<id>.mp3 y <salida>/indice.json (duración y segundo en que empieza cada turno).
"""
import argparse, asyncio, json, os, random, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dia import hablar  # cifras en palabras, siglas, sin símbolos

SR = 24000
VOCES = {"P": "es-US-PalomaNeural", "L": "es-CL-LorenzoNeural"}
RITMO = {"P": 8, "L": 5}            # % sobre lo normal: conversación, no lectura
SOLAPE = 0.35                        # segundos que se adelanta una interrupción
GANANCIA_REACCION = 0.5              # las reacciones van más bajitas


def turno(x):
    if isinstance(x, dict):
        return x["q"], x["t"], x.get("o", "")
    return x[0], x[-1] if len(x) == 2 else x[2], (x[3] if len(x) > 3 else "")


async def _voz(texto, quien, ritmo, ruta):
    import edge_tts
    for k in range(4):
        try:
            await edge_tts.Communicate(texto, VOCES[quien], rate=f"{ritmo:+d}%").save(ruta)
            if os.path.getsize(ruta) > 1500:
                return
        except Exception:  # noqa: BLE001 — se reintenta
            pass
        await asyncio.sleep(2 + 3 * k)
    raise RuntimeError(f"Sin audio para {quien}: {texto[:60]}")


def leer(ruta):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def recortar(a, umbral=0.012, margen=0.03):
    """Quita el silencio del principio y del final (edge-tts deja hasta medio segundo)."""
    fuerte = np.where(np.abs(a) > umbral)[0]
    if not len(fuerte):
        return a
    m = int(margen * SR)
    return a[max(0, fuerte[0] - m): min(len(a), fuerte[-1] + m)]


def frases(t):
    """Parte un turno en frases. Microsoft deja casi un segundo de silencio después de cada punto; dichas por separado y
    unidas con pausas cortas, la conversación fluye como habla una persona."""
    import re
    return [f.strip() for f in re.findall(r"[^.!?…]+[.!?…]+|[^.!?…]+$", t) if f.strip()]


def hablar_turno(texto, quien, ritmo, base, rnd):
    fs = frases(texto) or [texto]

    async def todas():
        sem = asyncio.Semaphore(4)

        async def una(i, f):
            async with sem:
                await _voz(f, quien, ritmo, f"{base}-{i:02d}.mp3")
        await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
    asyncio.run(todas())
    partes = []
    for i, f in enumerate(fs):
        if i:
            pausa = rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26)
            partes.append(np.zeros(int(pausa * SR), dtype=np.float32))
        partes.append(recortar(leer(f"{base}-{i:02d}.mp3")))
    return np.concatenate(partes)


def cortina(seg=4.0):
    """Acorde suave sintetizado (do mayor con novena), sube y se apaga: marca de la radio, sin derechos de terceros."""
    t = np.arange(int(seg * SR)) / SR
    env = np.minimum(t / 0.6, 1) * np.exp(-np.maximum(t - 1.2, 0) / 1.1)
    s = sum(np.sin(2 * np.pi * f * t) * w for f, w in ((261.63, .5), (329.63, .35), (392.0, .35), (587.33, .2), (130.81, .3)))
    return (s * env * 0.18).astype(np.float32)


def programa(p, salida, tmp, semilla=7):
    rnd = random.Random(f"{p['id']}-{semilla}")
    piezas = []
    for k, x in enumerate(p["g"]):
        quien, texto, op = turno(x)
        if quien not in VOCES:
            raise ValueError(f"{p['id']}: locutor desconocido {quien!r}")
        texto = hablar(texto)
        ritmo = RITMO[quien] + rnd.randint(-3, 3) + (6 if op == "b" or len(texto) < 30 else 0)
        piezas.append((quien, op, hablar_turno(texto, quien, ritmo, os.path.join(tmp, f"{p['id']}-{k:03d}"), rnd), texto))

    intro = cortina()
    inicio, fin_prev, ult = [], len(intro) / SR - 1.6, None   # la primera voz entra mientras la cortina se apaga
    for k, (quien, op, a, texto) in enumerate(piezas):
        d = len(a) / SR
        if op == "b" and ult is not None:
            s0, d0 = inicio[ult], len(piezas[ult][2]) / SR
            inicio.append(s0 + d0 * rnd.uniform(0.45, 0.65))
            continue
        if op == "i" and ult is not None:
            ini = fin_prev - SOLAPE
        else:
            prev_txt = piezas[ult][3] if ult is not None else ""
            ini = fin_prev + (rnd.uniform(0.12, 0.24) if prev_txt.endswith("?") else rnd.uniform(0.05, 0.16))
        inicio.append(max(0.0, ini))
        fin_prev, ult = inicio[-1] + d, k

    total = max(i + len(a) / SR for i, (_, _, a, _) in zip(inicio, piezas)) + 0.8
    mezcla = np.zeros(int(total * SR) + SR, dtype=np.float32)
    mezcla[:len(intro)] += intro
    for k, (quien, op, a, _) in enumerate(piezas):
        a = a.copy()
        sig = next((j for j in range(k + 1, len(piezas)) if piezas[j][1] != "b"), None)
        if sig is not None and piezas[sig][1] == "i":
            n = int(SOLAPE * SR)          # la persona interrumpida baja la voz y se calla
            if len(a) > n:
                a[-n:] *= np.linspace(1, 0.15, n, dtype=np.float32)
        if op == "b":
            a *= GANANCIA_REACCION
        s = int(inicio[k] * SR)
        mezcla[s:s + len(a)] += a
    pico = float(np.max(np.abs(mezcla))) or 1.0
    mezcla = (mezcla / max(pico, 1.0)).astype(np.float32)
    crudo = os.path.join(tmp, f"{p['id']}.f32")
    mezcla.tofile(crudo)
    final = os.path.join(salida, f"{p['id']}.mp3")
    parcial = final + ".parcial.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "80k", parcial], check=True)
    os.replace(parcial, final)
    return {"id": p["id"], "t": p["t"], "seg": round(len(mezcla) / SR, 2), "turnos": len(piezas),
            "marcas": [round(i, 2) for i in inicio]}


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
    json.dump({"voces": VOCES, "programas": hechos, "fallas": fallas},
              open(os.path.join(o.salida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if not hechos else 0


if __name__ == "__main__":
    sys.exit(main())
