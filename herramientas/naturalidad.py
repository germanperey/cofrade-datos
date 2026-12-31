#!/usr/bin/env python3
"""Medidor de naturalidad de las voces (regla 729, 31-12-2026).

Germán, 31-12-2026: que «día tras día las voces se vayan perfeccionando… que cueste distinguir que no son voces humanas»; y 09:28:
«Aplica también los 3 arreglos propuestos para las voces». Hasta hoy el Oído diario medía solo si cada palabra se ENTIENDE, no si la
voz suena humana. Este medidor le pone a cada audio del día una nota de 1 a 5 de naturalidad, como lo haría un oyente, con UTMOS
(modelo libre «utmos22_strong» de SpeechMOS, MIT; el que ganó la competencia VoiceMOS 2022), y guarda la curva diaria en
datos/voz-naturalidad.json. Así cada ajuste de pausas, entonación o exclamaciones se juzga por si sube la nota.

Qué escucha: los 10 o más programas del Podcast de hoy (releases radio-AAAA-MM-DD, español e inglés) y los resúmenes de audio en 5
idiomas (rama audio). De cada archivo toma 6 trozos de 8 segundos repartidos (saltando la cortina inicial) y promedia.

Límite honesto: UTMOS aprendió con voces en inglés. En español, portugués, francés y alemán la nota sirve para comparar la MISMA voz
día a día (si sube o baja), no como nota absoluta entre idiomas.

  python3 herramientas/naturalidad.py medir --carpeta DIR --fecha AAAA-MM-DD   (DIR con los mp3 ya bajados)
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "datos", "voz-naturalidad.json")
TROZOS, SEG = 6, 8.0


def duracion(mp3):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", mp3],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def trozos(mp3):
    """6 trozos de 8 s a 16 kHz mono, repartidos entre el 8 % y el 92 % del audio (fuera cortinas de entrada y salida)."""
    import numpy as np
    d = duracion(mp3)
    if d < 30:
        return []
    out = []
    for k in range(TROZOS):
        t = d * (0.08 + 0.84 * k / max(1, TROZOS - 1))
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-t", str(SEG), "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True).stdout
        a = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        if len(a) > 16000 * 3 and float(np.sqrt((a ** 2).mean())) > 0.01:   # sin silencios ni cortes
            out.append(a)
    return out


_P = {}


def nota(a):
    import torch
    if "m" not in _P:
        _P["m"] = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True)
        _P["m"].eval()
    with torch.no_grad():
        return float(_P["m"](torch.from_numpy(a).unsqueeze(0), 16000).item())


def etiqueta(nombre):
    """bolsillo.es.mp3 → ('podcast', 'bolsillo', 'es'); Cofrade-News-…-resumen-en.mp3 → ('resumen', 'resumen', 'en')."""
    m = re.match(r"([a-z0-9]+)\.(es|en)\.mp3$", nombre)
    if m:
        return "podcast", m.group(1), m.group(2)
    m = re.search(r"-resumen(?:-([a-z]{2}))?\.mp3$", nombre)
    if m:
        return "resumen", "resumen", m.group(1) or "es"
    return None


def medir(carpeta, fecha):
    filas = []
    for mp3 in sorted(glob.glob(os.path.join(carpeta, "*.mp3"))):
        et = etiqueta(os.path.basename(mp3))
        if not et:
            continue
        notas = [nota(a) for a in trozos(mp3)]
        if notas:
            filas.append({"tipo": et[0], "programa": et[1], "idioma": et[2], "nota": round(sum(notas) / len(notas), 3), "trozos": len(notas)})
            print(f"NATURALIDAD {et[0]} {et[1]} {et[2]}: {filas[-1]['nota']:.2f} ({len(notas)} trozos)")
    return filas


def guardar(fecha, filas, ruta=SALIDA):
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        d = {"_nota": "Nota de naturalidad 1 a 5 (UTMOS) de cada audio del día; regla 729. Sirve para comparar la misma voz día a día.",
             "dias": []}
    d["dias"] = [x for x in d.get("dias", []) if x.get("fecha") != fecha]
    prom = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
    por_idioma = {}
    for f in filas:
        por_idioma.setdefault(f"{f['tipo']}-{f['idioma']}", []).append(f["nota"])
    d["dias"].append({"fecha": fecha, "promedio": prom([f["nota"] for f in filas]),
                      "por_grupo": {k: prom(v) for k, v in sorted(por_idioma.items())}, "audios": filas})
    d["dias"] = sorted(d["dias"], key=lambda x: x["fecha"])[-120:]
    ult = [x["promedio"] for x in d["dias"][-7:] if x.get("promedio") is not None]
    d["tendencia_7_dias"] = {"promedios": [[x["fecha"], x["promedio"]] for x in d["dias"][-7:]],
                             "lectura": ("sube" if len(ult) >= 2 and ult[-1] > ult[0] + 0.02 else
                                         "baja" if len(ult) >= 2 and ult[-1] < ult[0] - 0.02 else "estable")}
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


def main(argv=None):
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    m = sp.add_parser("medir")
    m.add_argument("--carpeta", required=True)
    m.add_argument("--fecha", default=dt.date.today().isoformat())
    a = p.parse_args(argv)
    filas = medir(a.carpeta, a.fecha)
    if not filas:
        print("NATURALIDAD: no hubo audios que medir")
        return 2
    d = guardar(a.fecha, filas)
    print(f"NATURALIDAD {a.fecha}: promedio {d['dias'][-1]['promedio']:.2f} · tendencia {d['tendencia_7_dias']['lectura']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
