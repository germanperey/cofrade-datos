#!/usr/bin/env python3
"""Cortina propia de la pausa comercial de Radio Cofradía (regla 326, 14-12-2026).

Germán: «que las publicidades tengan su propia cortina musical, para que sea algo que lo caracterice… muy alegre, liviana, que anime
a las personas y les agrade escucharla». Lo que piden los buenos jingles y logos sonoros de radio: corto, un motivo de pocas notas con
intervalos simples que se repite (fácil de recordar), tonalidad mayor, tempo vivo y timbres brillantes y livianos (Netflix con su
«ta-dum» es el ejemplo de logo sonoro instrumental).

Tres piezas, todas en Re mayor y a 124 pulsos por minuto, para que suenen como una sola familia:
- publicidad-abre: «¡pausa comercial!» en 2 compases. Glockenspiel y marimba dicen el motivo (re, fa#, la, re agudo... si, la),
  guitara de nailon rasgueada, palmas y shaker. Entra suave (sin golpe) y termina en el acorde de Re.
- publicidad-cierra: el mismo motivo al revés, más corto, que «aterriza» en Re y deja paso al programa.
- publicidad-fondo: base liviana de 8 compases, sin melodía (no compite con la voz), que se repite sin costura bajo cada aviso.

Instrumentos reales del banco GeneralUser GS v2 (licencia libre, uso comercial permitido), con el mismo motor de las cortinas de los
programas (herramientas/cortinas_orquesta.py). Uso: python3 herramientas/cortina_publicidad.py RUTA/GeneralUser-GS.sf2
"""
import os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cortinas_orquesta import (Partitura, tocar, sala, acorde, SR, PALMAS, SHAKER, HH, BOMBO, PANDERETA, CONGA_A, CONGA_B)  # noqa: E402

BPM = 124
D4, FS4, A4, B4, D5, E5, FS5, G5, A5, B5, D6 = 62, 66, 69, 71, 74, 76, 78, 79, 81, 83, 86
MOTIVO = [(0, D5), (0.5, FS5), (1, A5), (1.5, D6), (2.5, B5), (3, A5)]       # ta-ta-ta-TAA, ta-daa: el logo sonoro


def _pistas(P):
    P.pista(0, 9, vol=108)             # glockenspiel (motivo)
    P.pista(1, 12, vol=84, pan=48)     # marimba (dobla el motivo una octava abajo)
    P.pista(2, 24, vol=80, pan=84)     # guitarra de nailon (rasgueo liviano)
    P.pista(3, 33, vol=92)             # bajo con dedos
    P.pista(4, 45, vol=66, pan=30)     # cuerdas en pizzicato (chispa)
    P.pista(9, 0, vol=88)


def _rasgueo(P, b, r, tipo, fuerza=1.0):
    for q, v in ((0, 74), (0.5, 52), (0.75, 58), (1.5, 66), (2, 70), (2.5, 52), (2.75, 58), (3.5, 64)):
        for i, x in enumerate(acorde(r, tipo, 1)):
            P.n(2, b + q + i * 0.012, 0.3, x, int(v * fuerza))


def _ritmo(P, b, palmas=True):
    for i in range(8):
        P.n(9, b + i * 0.5, 0.1, SHAKER, 46 if i % 2 else 58)
    if palmas:
        P.n(9, b + 1, 0.15, PALMAS, 70)
        P.n(9, b + 3, 0.15, PALMAS, 74)
    P.n(9, b, 0.2, BOMBO, 70)
    P.n(9, b + 2, 0.2, BOMBO, 62)


def abre():
    P = Partitura(BPM)
    _pistas(P)
    for i, (q, n) in enumerate(MOTIVO):                         # compás 1: el motivo
        largo = 0.9 if n == D6 else 0.45
        P.n(0, q, largo, n, 92 + 3 * i)
        P.n(1, q, largo, n - 12, 64)
    _rasgueo(P, 0, D4, "M", 0.8)
    for q, x in ((0, 50), (1, 50), (2, 47), (3, 45)):          # bajo: Re, Re, Si, La
        P.n(3, q, 0.8, x, 88)
    _ritmo(P, 0)
    for q, x in ((0, 74), (0.5, 78), (1, 81), (1.5, 86)):      # chispa de pizzicato
        P.n(4, q, 0.2, x, 58)
    t = 4                                                       # compás 2: Sol, La y llegada a Re
    for q, (r, ty) in ((0, (67, "M")), (1, (69, "M"))):
        for x in acorde(r, ty, 1):
            P.n(2, t + q, 0.6, x, 70)
        P.n(3, t + q, 0.8, r - 24, 90)
    P.n(0, t, 0.4, B5, 90)
    P.n(0, t + 0.5, 0.4, A5, 88)
    P.n(0, t + 1, 0.4, E5, 86)
    for x in acorde(D5, "M") + [D6]:                            # «¡ta-daa!» final
        P.n(0, t + 2, 1.6, x, 96)
        P.n(1, t + 2, 1.6, x - 12, 70)
    for x in acorde(D4, "M", 1):
        P.n(2, t + 2, 1.6, x, 76)
    P.n(3, t + 2, 1.6, 38, 96)
    P.n(9, t + 2, 0.3, PANDERETA, 74)
    P.n(9, t + 2, 0.2, BOMBO, 84)
    return P, (t + 2) * 60 / BPM + 1.9


def cierra():
    P = Partitura(BPM)
    _pistas(P)
    for i, (q, n) in enumerate([(0, A5), (0.5, FS5), (1, E5), (1.5, D5)]):   # el motivo de vuelta, hacia abajo
        P.n(0, q, 0.45, n, 90 - 2 * i)
        P.n(1, q, 0.45, n - 12, 62)
    _rasgueo(P, 0, 69, "M", 0.7)
    P.n(3, 0, 0.8, 45, 86)
    P.n(3, 1, 0.8, 45, 80)
    _ritmo(P, 0, palmas=False)
    for x in acorde(D5, "M"):                                   # aterriza en Re, suave
        P.n(0, 2, 1.5, x, 84)
        P.n(1, 2, 1.5, x - 12, 60)
    for x in acorde(D4, "M", 1):
        P.n(2, 2, 1.5, x, 66)
    P.n(3, 2, 1.5, 38, 88)
    P.n(9, 2, 0.15, PALMAS, 64)
    return P, 2 * 60 / BPM + 1.8


PROG_FONDO = [(D4, "M"), (67, "M"), (B4, "m"), (69, "M")] * 2       # Re, Sol, Si menor, La (8 compases)


def fondo():
    P = Partitura(BPM)
    _pistas(P)
    for k, (r, ty) in enumerate(PROG_FONDO):
        b = 4 * k
        _rasgueo(P, b, r, ty, 0.75)
        for q, iv in ((0, 0), (1.5, 7), (2, 12), (3, 7)):
            P.n(3, b + q, 0.45, r - 24 + iv, 78)
        for i, x in enumerate(acorde(r + 12, ty)):              # marimba suave, arpegio a contratiempo
            P.n(1, b + 0.5 + i, 0.3, x, 48)
        _ritmo(P, b, palmas=k % 2 == 1)
        P.n(9, b + 1.75, 0.12, CONGA_A, 40)
        P.n(9, b + 3.25, 0.12, CONGA_B, 44)
        for i in range(4):
            P.n(9, b + i + 0.5, 0.08, HH, 34)
    return P, 4 * len(PROG_FONDO) * 60 / BPM


def guardar(x, ruta):
    crudo = ruta + ".f32"
    x.astype(np.float32).tofile(crudo)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo, "-b:a", "128k", ruta], check=True)
    os.remove(crudo)


def pulir(x, entra=0.25, sale=0.6):
    x = sala(x.mean(axis=1).astype(np.float32) if x.ndim == 2 else x)
    x = np.tanh(1.2 * x / (np.max(np.abs(x)) + 1e-9)) / np.tanh(1.2)
    e, s = int(entra * SR), int(sale * SR)
    x[:e] *= np.linspace(0, 1, e) ** 1.5                       # entra sin golpe: la transición desde el programa es suave
    x[-s:] *= np.linspace(1, 0, s) ** 1.6                      # y se apaga con su propia cola
    return (0.9 * x / (np.max(np.abs(x)) + 1e-9)).astype(np.float32)


def generar(sf2, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    P, d = abre()
    guardar(pulir(tocar(P, sf2, d), 0.18, 0.9), os.path.join(carpeta, "publicidad-abre.mp3"))
    P, d = cierra()
    guardar(pulir(tocar(P, sf2, d), 0.12, 1.0), os.path.join(carpeta, "publicidad-cierra.mp3"))
    P, d = fondo()
    x = tocar(P, sf2, d + 2.0).mean(axis=1).astype(np.float32)
    n, c = int(d * SR), int(1.0 * SR)                           # bucle sin costura: la cola se funde con el comienzo
    y = x[:n].copy()
    y[:c] = y[:c] * np.linspace(0, 1, c) + x[n:n + c] * np.linspace(1, 0, c)
    y = sala(y, mezcla=0.10)
    guardar((0.8 * y / (np.max(np.abs(y)) + 1e-9)).astype(np.float32), os.path.join(carpeta, "publicidad-fondo.mp3"))
    print("listo: publicidad-abre, publicidad-cierra, publicidad-fondo")


if __name__ == "__main__":
    generar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "datos/radio/cortinas")
