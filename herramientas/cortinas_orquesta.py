#!/usr/bin/env python3
"""Cortinas de Radio Cofradía con instrumentos reales (regla 228, 11-12-2026).

Germán: las cortinas sintetizadas sonaban «muy robóticas, muy artificiales»; pidió «instrumentos, sonidos que hagan que
suene un poquito más coloquial, más natural, más alegre, más cercano», y una melodía que identifique cada programa.

Cómo: cada cortina se escribe como partitura (melodía gancho propia, acordes, bajo y batería) y la tocan muestras de
instrumentos reales del banco GeneralUser GS v2 (S. Christian Collins; licencia libre, uso comercial permitido) con
tinysoundfont. Se «humaniza»: cada golpe llega unos milisegundos antes o después y con fuerza distinta, como un músico.
El resultado se guarda en datos/radio/cortinas/<id>-entrada.mp3 y <id>-salida.mp3; el motor de grabación solo lee esos
archivos (GitHub no necesita el banco de sonidos).

Uso: python3 herramientas/cortinas_orquesta.py RUTA/GeneralUser-GS.sf2 [carpeta_salida]
"""
import os, subprocess, sys
import numpy as np

SR = 44100
RNG = np.random.default_rng(7)

# Batería General MIDI (canal 10)
BOMBO, ARO, CAJA, PALMAS, HH, HH_PIE, HH_ABIERTO, PLATILLO, RIDE, PANDERETA = 36, 37, 38, 39, 42, 44, 46, 49, 51, 54
CONGA_A, CONGA_B, BONGO_A, BONGO_B, SHAKER, CLAVES, CAMPANA_V = 62, 64, 60, 61, 70, 75, 56
TOM_B, TOM_A = 45, 50
GUIRO_C, GUIRO_L = 73, 74


def acorde(raiz, tipo="M", inv=0):
    iv = {"M": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "M7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "sus": [0, 5, 7], "6": [0, 4, 7, 9]}[tipo]
    n = [raiz + i for i in iv]
    for _ in range(inv):
        n = n[1:] + [n[0] + 12]
    return n


class Partitura:
    """Notas en pulsos (beats). Cada pista: canal, programa GM, banco."""

    def __init__(self, bpm, swing=0.0):
        self.bpm, self.swing, self.notas, self.pistas = bpm, swing, [], {}

    def pista(self, canal, programa, banco=0, vol=100, pan=64):
        self.pistas[canal] = (programa, banco, vol, pan)

    def n(self, canal, pulso, dur, nota, vel=90):
        self.notas.append((canal, pulso, dur, nota, vel))

    def seg(self, pulso):
        p = pulso
        if self.swing:
            ent, frac = divmod(p * 2, 1)
            if abs(frac) < 1e-6 and int(ent) % 2 == 1:      # corcheas del contratiempo, atrasadas (swing)
                p += self.swing / 2
        return p * 60 / self.bpm


def tocar(partitura, sf2, dur_s, humano=0.008):
    import tinysoundfont
    s = tinysoundfont.Synth(gain=-3, samplerate=SR)
    sfid = s.sfload(sf2)
    for c, (prog, banco, vol, pan) in partitura.pistas.items():
        s.program_select(c, sfid, 128 if c == 9 else banco, prog, is_drums=(c == 9))
        s.control_change(c, 7, vol)
        s.control_change(c, 10, pan)
    ev = []
    for c, p, d, nota, vel in partitura.notas:
        t0 = max(0.0, partitura.seg(p) + RNG.normal(0, humano))
        t1 = partitura.seg(p + d) + RNG.normal(0, humano / 2)
        v = int(np.clip(vel + RNG.integers(-9, 10), 20, 127))
        ev.append((t0, 1, c, nota, v))
        ev.append((max(t1, t0 + 0.03), 0, c, nota, 0))
    ev.sort(key=lambda e: (e[0], e[1]))
    total = int(dur_s * SR)
    out = np.zeros((total, 2), np.float32)
    pos = 0
    for t, on, c, nota, v in ev:
        i = min(total, int(t * SR))
        if i > pos:
            out[pos:i] = np.frombuffer(s.generate(i - pos), np.float32).reshape(-1, 2)
            pos = i
        (s.noteon(c, nota, v) if on else s.noteoff(c, nota))
    if pos < total:
        out[pos:] = np.frombuffer(s.generate(total - pos), np.float32).reshape(-1, 2)
    return out


def sala(x, seg=1.6, mezcla=0.16):
    t = np.arange(int(seg * SR)) / SR
    ir = RNG.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 3.8).astype(np.float32)
    ir = np.convolve(ir, np.ones(7) / 7, "same").astype(np.float32)
    ir[: int(0.015 * SR)] = 0
    n = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)].astype(np.float32)
    return x + mezcla * y * (np.std(x) / (np.std(y) + 1e-9))


def terminar(est, cola_s):
    x = est.mean(axis=1).astype(np.float32)
    x = sala(x)
    x = np.tanh(1.3 * x / (np.max(np.abs(x)) + 1e-9)) / np.tanh(1.3)
    c = int(cola_s * SR)
    x[-c:] *= np.linspace(1, 0, c) ** 1.6
    return (0.9 * x / (np.max(np.abs(x)) + 1e-9)).astype(np.float32)


# ---------------- arreglos: (P, compases antes del acorde final) ----------------
# Cada programa: gancho (la melodía que lo identifica), progresión, instrumentos y ritmo propios.

def _bateria_pop(P, compases, tamb=True, fuerte=1.0):
    for k in range(compases):
        b = 4 * k
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO if q in (0, 2) else CAJA, int((96 if q in (0, 2) else 84) * fuerte))
            for h in (0, 0.5):
                P.n(9, b + q + h, 0.1, HH, 62 if h else 74)
            if tamb and q in (1, 3):
                P.n(9, b + q, 0.1, PANDERETA, 70)
        P.n(9, b + 3.5, 0.2, BOMBO, 70)


def _final(P, t, raiz, tipo, canales, golpe=True):
    for c, octava, vel in canales:
        for x in acorde(raiz + octava, tipo):
            P.n(c, t, 3.2, x, vel)
    if golpe:
        P.n(9, t, 1, PLATILLO, 100)
        P.n(9, t, 0.3, BOMBO, 110)


def pulso(final):
    P = Partitura(120)
    P.pista(0, 0, vol=105)          # piano acústico
    P.pista(1, 48, vol=80)          # cuerdas
    P.pista(2, 9, vol=100)          # glockenspiel (el gancho)
    P.pista(3, 33, vol=105)         # bajo eléctrico
    P.pista(9, 0, vol=95)
    prog = [(60, "M"), (67, "M"), (69, "m"), (65, "M")] if not final else [(65, "M"), (67, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 76), (0.5, 79), (1, 84), (2, 83), (2.5, 84), (3, 86)] if not final else [(0, 84), (0.5, 83), (1, 79), (2, 81), (3, 83)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q in (0, 1.5, 2.5, 3):
            for x in acorde(r, ty, 1):
                P.n(0, b + q, 0.45, x, 84 if q == 0 else 70)
        for x in acorde(r + 12, ty):
            P.n(1, b, 4, x, 55)
        for q, iv in zip((0, 1.5, 2, 3), (0, 0, 7, 12)):
            P.n(3, b + q, 0.45, r - 24 + iv, 98)
        for q, nota in gancho:
            if k % 2 == 0 or final:
                P.n(2, b + q, 0.5, nota, 100)
            else:
                P.n(2, b + q, 0.5, nota - 5, 85)
    _bateria_pop(P, len(prog))
    t = 4 * len(prog)
    _final(P, t, 60, "M", [(0, 0, 96), (1, 12, 70), (2, 24, 92)])
    P.n(3, t, 3, 36, 105)
    return P, t * 60 / 120 + 2.6


def eco(final):
    P = Partitura(100, swing=0.33)
    P.pista(0, 4, vol=110)          # piano eléctrico (Rhodes)
    P.pista(1, 32, vol=110)         # contrabajo
    P.pista(2, 65, vol=95)          # saxo alto (gancho)
    P.pista(3, 11, vol=70)          # vibráfono
    P.pista(9, 0, vol=85)
    prog = [(65, "M7"), (62, "m7"), (67, "m7"), (60, "7")] if not final else [(67, "m7"), (60, "7")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 72), (0.5, 74), (1, 77), (1.5, 81), (2.5, 79), (3, 77)] if not final else [(0, 81), (0.5, 79), (1, 77), (2, 76), (3, 77)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q in (0, 1.5, 2.5):
            for x in acorde(r - 12, ty, 1):
                P.n(0, b + q, 0.6 if q else 1.2, x, 78)
        camino = [r - 24, r - 24 + 4, r - 24 + 7, r - 24 + 9]
        for q in range(4):
            P.n(1, b + q, 0.9, camino[q], 100)
        for q, nota in gancho:
            P.n(2, b + q, 0.45, nota + (0 if k % 2 == 0 else -5), 96)
        P.n(3, b + 3.5, 0.5, acorde(r + 12, ty)[1], 60)
        for q in range(4):
            P.n(9, b + q, 0.2, RIDE, 70)
            P.n(9, b + q + 0.5, 0.2, RIDE, 55)
            if q in (1, 3):
                P.n(9, b + q, 0.2, HH_PIE, 60)
                P.n(9, b + q, 0.2, ARO, 66)
        P.n(9, b, 0.3, BOMBO, 70)
    t = 4 * len(prog)
    _final(P, t, 53, "6", [(0, 12, 80), (3, 24, 70)], golpe=False)
    P.n(2, t, 3, 77, 90)
    P.n(1, t, 3, 41, 100)
    P.n(9, t, 2, RIDE, 90)
    return P, t * 60 / 100 + 2.8


def politica(final):
    P = Partitura(104)
    P.pista(0, 61, vol=100)         # sección de metales
    P.pista(1, 56, vol=105)         # trompeta (gancho)
    P.pista(2, 48, vol=85)          # cuerdas
    P.pista(3, 47, vol=110)         # timbales sinfónicos
    P.pista(4, 58, vol=95)          # tuba
    P.pista(9, 0, vol=80)
    prog = [(58, "M"), (63, "M"), (65, "M"), (58, "M")] if not final else [(63, "M"), (65, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 70), (0.75, 70), (1, 74), (2, 77), (3, 82)] if not final else [(0, 82), (1, 81), (2, 77), (3, 79)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q, d in ((0, 1.4), (2.5, 0.4), (3, 0.9)):
            for x in acorde(r - 12, ty, 1):
                P.n(0, b + q, d, x, 88)
        for x in acorde(r, ty):
            P.n(2, b, 4, x, 62)
        for q, nota in gancho:
            P.n(1, b + q, 0.6, nota + (0 if k % 2 == 0 else 5), 100)
        P.n(3, b, 0.8, r - 24 + 12, 100)
        P.n(3, b + 2, 0.8, r - 24 + 19, 90)
        P.n(4, b, 1.8, r - 24, 92)
        P.n(4, b + 2, 1.8, r - 24 + 7, 88)
        for q in range(4):
            P.n(9, b + q + 0.5, 0.1, CAJA, 44)
    t = 4 * len(prog)
    for i in range(8):                                                # redoble de timbal hacia el final
        P.n(3, t - 1 + i / 8, 0.12, 46, 60 + i * 6)
    _final(P, t, 58, "M", [(0, 0, 100), (2, 12, 80), (1, 12, 100)])
    P.n(3, t, 1.5, 46, 115)
    P.n(4, t, 3, 34, 100)
    return P, t * 60 / 104 + 2.8


def emprende(final):
    P = Partitura(116)
    P.pista(0, 25, vol=110)         # guitarra acústica de acero
    P.pista(1, 78, vol=95)          # silbido (gancho)
    P.pista(2, 24, vol=90, pan=90)  # guitarra de nailon (punteo)
    P.pista(3, 32, vol=105)         # bajo acústico
    P.pista(9, 0, vol=95)
    prog = [(67, "M"), (62, "M"), (64, "m"), (60, "M")] if not final else [(64, "m"), (62, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 79), (0.5, 81), (1, 83), (1.5, 86), (2.5, 83), (3, 81)] if not final else [(0, 83), (0.5, 81), (1, 79), (2, 81), (3, 83)]
    rasgueo = [(0, 1), (1, 1), (1.5, -1), (2.5, -1), (3, 1), (3.5, -1)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        voces = acorde(r - 12, ty) + [r]
        for q, sentido in rasgueo:
            orden = voces if sentido > 0 else voces[::-1]
            for i, x in enumerate(orden):
                P.n(0, b + q + i * 0.025, 0.5, x, 82 if q in (0, 3) else 66)
        for q, nota in gancho:
            if k != 2 or final:
                P.n(1, b + q, 0.45, nota, 96)
        if k == 2 and not final:
            for i, x in enumerate(acorde(r + 12, ty) * 2):
                P.n(2, b + i * 0.5, 0.5, x, 80)
        for q, iv in ((0, 0), (1.5, 7), (2, 12), (3, 7)):
            P.n(3, b + q, 0.45, r - 24 + iv, 98)
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO if q % 2 == 0 else PALMAS, 92 if q % 2 == 0 else 88)
            P.n(9, b + q + 0.5, 0.1, PANDERETA, 66)
            P.n(9, b + q + 0.25, 0.1, SHAKER, 50)
    t = 4 * len(prog)
    for i, x in enumerate(acorde(55, "M") + [67, 71]):
        P.n(0, t + i * 0.03, 3, x, 90)
    P.n(1, t, 2.5, 79, 95)
    P.n(3, t, 3, 43, 100)
    P.n(9, t, 0.3, PALMAS, 110)
    P.n(9, t, 1, PLATILLO, 85)
    return P, t * 60 / 116 + 2.6


def tecno(final):
    P = Partitura(122)
    P.pista(0, 81, vol=88)          # lead de sierra (gancho)
    P.pista(1, 89, vol=80)          # pad cálido
    P.pista(2, 38, vol=105)         # bajo de sintetizador
    P.pista(3, 11, vol=85)          # vibráfono (arpegio)
    P.pista(9, 25, vol=95)          # batería electrónica (TR-808, banco GS 25)
    prog = [(57, "m"), (53, "M"), (60, "M"), (55, "M")] if not final else [(53, "M"), (55, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 76), (0.5, 76), (0.75, 79), (1.5, 81), (2, 84), (3, 83)] if not final else [(0, 84), (0.5, 83), (1, 81), (2, 79), (3, 81)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r, ty):
            P.n(1, b, 4, x, 66)
        notas = acorde(r + 12, ty) + [r + 24]
        for i in range(16):
            P.n(3, b + i * 0.25, 0.22, notas[(i * 3) % 4], 70 if i % 4 else 84)
        for q in range(8):
            P.n(2, b + q * 0.5, 0.4, r - 24 + (12 if q % 4 == 3 else 0), 100)
        if k >= 1 or final:
            for q, nota in gancho:
                P.n(0, b + q, 0.4, nota, 92)
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO, 108)
            if q in (1, 3):
                P.n(9, b + q, 0.2, PALMAS, 96)
            P.n(9, b + q + 0.5, 0.2, HH_ABIERTO, 62)
            P.n(9, b + q + 0.25, 0.1, HH, 50)
            P.n(9, b + q + 0.75, 0.1, HH, 50)
    t = 4 * len(prog)
    _final(P, t, 60, "M", [(1, 0, 90), (0, 12, 90)])
    P.n(2, t, 3, 36, 110)
    return P, t * 60 / 122 + 2.6


def mundo(final):
    P = Partitura(108)
    P.pista(0, 114, vol=100)        # steel drums (gancho)
    P.pista(1, 12, vol=100)         # marimba
    P.pista(2, 24, vol=90)          # guitarra de nailon
    P.pista(3, 32, vol=105)         # bajo acústico
    P.pista(9, 0, vol=95)
    prog = [(62, "M"), (67, "M"), (64, "m"), (69, "7")] if not final else [(67, "M"), (69, "7")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 78), (0.75, 81), (1.5, 83), (2, 86), (2.75, 83), (3.5, 81)] if not final else [(0, 86), (0.75, 83), (1.5, 81), (2.5, 78), (3, 81)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        tonos = acorde(r + 12, ty)
        for i, q in enumerate((0, 0.75, 1.5, 2, 2.75, 3.5)):
            P.n(1, b + q, 0.4, tonos[i % len(tonos)], 80)
        for q in (0.5, 1.5, 2.5, 3.5):
            for x in acorde(r - 12, ty, 1)[:3]:
                P.n(2, b + q, 0.3, x, 66)
        for q, nota in gancho:
            P.n(0, b + q, 0.5, nota + (0 if k % 2 == 0 else -7), 98)
        for q, iv in ((0, 0), (1.5, 7), (2, 12), (3.5, 7)):
            P.n(3, b + q, 0.4, r - 24 + iv, 98)
        for q in range(8):
            P.n(9, b + q * 0.5, 0.1, SHAKER, 60 if q % 2 else 72)
        for q, (nota, vel) in zip((0, 0.75, 1.5, 2, 2.5, 3, 3.5), ((CONGA_B, 90), (CONGA_A, 70), (CONGA_A, 86), (CONGA_B, 84), (BONGO_A, 70), (CONGA_A, 78), (BONGO_B, 72))):
            P.n(9, b + q, 0.2, nota, vel)
        P.n(9, b, 0.2, BOMBO, 86)
        P.n(9, b + 2.5, 0.2, BOMBO, 74)
        P.n(9, b + 1, 0.1, CLAVES, 70)
        P.n(9, b + 2.5, 0.1, CLAVES, 70)
    t = 4 * len(prog)
    _final(P, t, 62, "M", [(1, 12, 90), (0, 12, 95), (2, 0, 80)])
    P.n(3, t, 3, 38, 100)
    return P, t * 60 / 108 + 2.4


def ciencia(final):
    P = Partitura(86)
    P.pista(0, 10, vol=100)         # caja de música (gancho)
    P.pista(1, 49, vol=82)          # cuerdas suaves
    P.pista(2, 46, vol=95)          # arpa
    P.pista(3, 8, vol=80)           # celesta
    P.pista(4, 32, vol=90)          # contrabajo
    P.pista(9, 0, vol=60)
    prog = [(64, "M"), (61, "m"), (57, "M"), (59, "M")] if not final else [(57, "M"), (59, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 76), (0.5, 80), (1, 83), (2, 88), (2.5, 85), (3, 83)] if not final else [(0, 88), (0.5, 85), (1, 83), (2, 80), (3, 83)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(1, b, 4, x, 60)
        arpe = acorde(r, ty) + [r + 12, r + 16 if ty == "M" else r + 15]
        for i in range(8):
            P.n(2, b + i * 0.5, 0.8, arpe[i % 5], 70)
        for q, nota in gancho:
            P.n(0, b + q, 0.7, nota + (0 if k % 2 == 0 else -5), 92)
        P.n(3, b + 3.5, 0.5, acorde(r + 24, ty)[2], 60)
        P.n(4, b, 3.8, r - 24, 80)
        P.n(9, b, 0.3, PANDERETA, 30)
    t = 4 * len(prog)
    for i, x in enumerate(acorde(64, "M") + [76, 80, 83, 88]):
        P.n(2, t + i * 0.12, 3.5, x, 80)
    _final(P, t, 52, "M", [(1, 12, 66)], golpe=False)
    P.n(0, t + 0.5, 3, 88, 85)
    P.n(4, t, 3.5, 40, 85)
    return P, t * 60 / 86 + 3.2


def deportes(final):
    P = Partitura(140)
    P.pista(0, 61, vol=105)         # metales
    P.pista(1, 56, vol=110)         # trompeta (gancho)
    P.pista(2, 29, vol=80)          # guitarra eléctrica saturada
    P.pista(3, 33, vol=105)         # bajo eléctrico
    P.pista(9, 0, vol=105)
    prog = [(62, "M"), (67, "M"), (64, "m"), (69, "M")] if not final else [(67, "M"), (69, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 74), (0.5, 74), (1, 78), (1.5, 81), (2, 86), (3, 81), (3.5, 86)] if not final else [(0, 86), (0.5, 85), (1, 81), (2, 83), (3, 86)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q in (0, 0.5, 1.5, 2, 3, 3.5):
            for x in (r - 24, r - 17, r - 12):
                P.n(2, b + q, 0.35, x, 82)
        for q, d in ((0, 0.8), (1.5, 0.4), (2.5, 0.4), (3, 0.9)):
            for x in acorde(r - 12, ty, 1):
                P.n(0, b + q, d, x, 92)
        for q, nota in gancho:
            P.n(1, b + q, 0.42, nota + (0 if k % 2 == 0 else 5), 108)
        for q in range(8):
            P.n(3, b + q * 0.5, 0.4, r - 24, 100)
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO, 112)
            if q in (1, 3):
                P.n(9, b + q, 0.2, CAJA, 104)
                P.n(9, b + q, 0.2, PALMAS, 96)
            P.n(9, b + q + 0.5, 0.1, HH_ABIERTO, 72)
        P.n(9, b, 1, PLATILLO, 90)
    t = 4 * len(prog)
    for i, x in enumerate((TOM_A, TOM_A, TOM_B, TOM_B)):
        P.n(9, t - 1 + i * 0.25, 0.2, x, 100)
    _final(P, t, 62, "M", [(0, 0, 110), (1, 12, 110), (2, -12, 90)])
    P.n(3, t, 3, 38, 110)
    return P, t * 60 / 140 + 2.4


def naval(final):
    P = Partitura(112)
    P.pista(0, 56, vol=112)         # trompeta como clarín (gancho)
    P.pista(1, 61, vol=95)          # metales
    P.pista(2, 72, vol=88)          # flautín
    P.pista(3, 58, vol=100)         # tuba
    P.pista(4, 48, vol=75)          # cuerdas
    P.pista(9, 48, vol=105)         # batería de orquesta (banco GS 48)
    prog = [(58, "M"), (63, "M"), (65, "7"), (58, "M")] if not final else [(65, "7"), (58, "M")] * 2   # regla 232: salida más larga, de fondo bajo la despedida
    gancho = [(0, 65), (0.75, 65), (1, 70), (2, 74), (2.75, 74), (3, 77)] if not final else [(0, 77), (0.75, 74), (1, 70), (2, 74), (3, 77)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q, nota in gancho:
            P.n(0, b + q, 0.6, nota + (0 if k % 2 == 0 else 5), 104)
        for q in (0.5, 1.5, 2.5, 3.5):
            for x in acorde(r - 12, ty, 1)[:3]:
                P.n(1, b + q, 0.35, x, 76)
        if k % 2 == 1:
            for i, x in enumerate(acorde(r + 24, ty)[:3] * 2 + [r + 36, r + 31]):
                P.n(2, b + i * 0.5, 0.45, x, 78)
        P.n(3, b, 0.9, r - 24, 96)
        P.n(3, b + 1, 0.9, r - 24 + 7, 88)
        P.n(3, b + 2, 0.9, r - 24, 96)
        P.n(3, b + 3, 0.9, r - 24 + 7, 88)
        for x in acorde(r, ty):
            P.n(4, b, 4, x, 54)
        for q in range(4):
            P.n(9, b + q, 0.3, BOMBO, 100 if q % 2 == 0 else 76)
            P.n(9, b + q + 0.5, 0.15, CAJA, 70)
            P.n(9, b + q + 0.75, 0.15, CAJA, 56)
        P.n(9, b, 1, PLATILLO, 70)
    t = 4 * len(prog)
    for i in range(8):
        P.n(9, t - 1 + i / 8, 0.1, CAJA, 64 + i * 6)
    _final(P, t, 58, "M", [(1, 0, 104), (4, 12, 70), (0, 12, 108)])
    P.n(3, t, 3, 34, 104)
    return P, t * 60 / 112 + 2.8


def _panoramas_base(final):
    prog = [(62, "M"), (67, "M"), (69, "7"), (62, "M")] if not final else [(67, "M"), (69, "7")] * 2   # regla 232: salida más larga
    gancho = [(0, 74), (0.5, 78), (1, 81), (1.5, 83), (2, 81), (3, 78), (3.5, 76)] if not final else [(0, 81), (0.5, 79), (1, 78), (2, 76), (3, 74)]
    return prog, gancho


def panoramas(final):
    """13-12-2026 (regla 270, v2 03:50). Germán: la melodía «está aceptable, pero los instrumentos suenan fatal, parece un
    organillero... que suene más moderno, sofisticado». Se fueron el acordeón y la flauta de pan. Versión A, pop tropical
    moderno (tropical house): kalimba y marimba en el gancho, colchón de sintetizador que «respira» a contratiempo, guitarra
    de nailon en arpegio, bajo de sintetizador y un ritmo de pista con palmas, platillo abierto, shaker y conga suave."""
    P = Partitura(108)
    P.pista(0, 108, vol=112)        # kalimba (gancho)
    P.pista(1, 12, vol=78, pan=44)  # marimba (dobla el gancho una octava abajo)
    P.pista(2, 89, vol=74)          # colchón cálido de sintetizador
    P.pista(3, 24, vol=80, pan=90)  # guitarra de nailon (arpegio)
    P.pista(4, 38, vol=104)         # bajo de sintetizador
    P.pista(9, 0, vol=96)
    prog, gancho = _panoramas_base(final)
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q in (0.5, 1.5, 2.5, 3.5):                     # el colchón entra a contratiempo y se apaga antes del pulso
            for x in acorde(r, ty, 1)[:3]:
                P.n(2, b + q, 0.42, x, 70)
        tonos = acorde(r - 12, ty) + acorde(r, ty)
        for i in range(8):                                  # arpegio de guitarra en corcheas
            P.n(3, b + i * 0.5, 0.45, tonos[(0, 2, 4, 1, 3, 5, 4, 2)[i] % len(tonos)], 62 if i % 2 else 72)
        for q, nota in gancho:
            v = nota + (0 if k % 2 == 0 or final else 5)
            P.n(0, b + q, 0.45, v, 104)
            P.n(1, b + q, 0.4, v - 12, 66)
        for q, iv in ((0, 0), (0.75, 0), (1.5, 7), (2, 12), (2.75, 12), (3.5, 7)):   # bajo sincopado
            P.n(4, b + q, 0.35, r - 24 + iv, 100 if q in (0, 2) else 82)
        for q in range(4):                                  # pista: bombo en negras, palmas en 2 y 4, platillo abierto a contratiempo
            P.n(9, b + q, 0.2, BOMBO, 96)
            P.n(9, b + q + 0.5, 0.15, HH_ABIERTO, 46)
            if q in (1, 3):
                P.n(9, b + q, 0.15, PALMAS, 84)
        for i in range(8):
            P.n(9, b + i * 0.5, 0.1, SHAKER, 50 if i % 2 else 62)
        P.n(9, b + 1.75, 0.15, CONGA_A, 58)
        P.n(9, b + 3.25, 0.15, CONGA_B, 62)
    t = 4 * len(prog)
    for i in range(8):                                      # subida antes del golpe final
        P.n(9, t - 1 + i / 8, 0.1, PALMAS, 50 + i * 7)
    _final(P, t, 62, "M", [(0, 12, 104), (2, 0, 78), (3, 0, 74)])
    P.n(4, t, 3, 38, 104)
    return P, t * 60 / 108 + 2.6


def panoramas_b(final):
    """Versión B, latina sofisticada (estilo lounge de hotel boutique): piano de cola en montuno elegante, flugelhorn con
    sordina en el gancho, cuerdas suaves, bajo sin trastes y percusión fina de congas, shaker y aro. Se elige entre A y B."""
    P = Partitura(100)
    P.pista(0, 59, vol=104)         # trompeta con sordina (gancho, sonido de jazz latino)
    P.pista(1, 0, vol=98)           # piano de cola
    P.pista(2, 49, vol=70)          # cuerdas suaves
    P.pista(3, 35, vol=104)         # bajo sin trastes
    P.pista(9, 0, vol=86)
    prog, gancho = _panoramas_base(final)
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        tono = acorde(r, ty, 1)
        for q in (0, 0.75, 1.5, 2.5, 3, 3.5):               # montuno de piano
            for x in tono[:3]:
                P.n(1, b + q, 0.3, x, 74 if q in (0, 2.5) else 60)
        for x in acorde(r + 12, ty):
            P.n(2, b, 4, x, 50)
        for q, nota in gancho:
            P.n(0, b + q, 0.5, nota - 12 + (0 if k % 2 == 0 or final else 5), 96)
        for q, iv in ((0, 0), (1.5, 7), (2, 12), (3.5, 7)):
            P.n(3, b + q, 0.45, r - 24 + iv, 96)
        for i in range(8):
            P.n(9, b + i * 0.5, 0.1, SHAKER, 46 if i % 2 else 58)
        for q, (nota, vel) in zip((0.5, 1.5, 1.75, 2.5, 3.5), ((CONGA_A, 70), (CONGA_B, 82), (CONGA_A, 60), (CONGA_A, 70), (CONGA_B, 84))):
            P.n(9, b + q, 0.2, nota, vel)
        P.n(9, b + 1, 0.1, ARO, 56)
        P.n(9, b + 2.5, 0.1, ARO, 56)
    t = 4 * len(prog)
    _final(P, t, 62, "M7", [(1, 0, 90), (2, 12, 66), (0, 0, 84)], golpe=False)
    P.n(9, t, 1, RIDE, 70)
    P.n(3, t, 3, 38, 100)
    return P, t * 60 / 100 + 2.8


# ---------------- 14-12-2026 (regla 335): seis programas nuevos, cada uno con su gancho e instrumentos ----------------




def ciudad(final):
    """Casa y Ciudad: urbana y moderna, de café en la esquina. Piano eléctrico Rhodes, guitarra apagada con funk suave,
    bajo eléctrico y batería de pista con aro. La menor y Do, 100 pulsos."""
    P = Partitura(100, swing=0.08)
    P.pista(0, 4, vol=100)          # piano eléctrico (gancho)
    P.pista(1, 28, vol=80, pan=92)  # guitarra eléctrica apagada
    P.pista(2, 89, vol=64)          # colchón cálido
    P.pista(3, 33, vol=100)         # bajo eléctrico
    P.pista(9, 0, vol=90)
    prog = [(69, "m7"), (65, "M7"), (60, "M"), (67, "M")] if not final else [(65, "M7"), (67, "M")] * 2
    gancho = [(0, 76), (0.5, 79), (1, 81), (2, 79), (2.5, 76), (3, 74)] if not final else [(0, 81), (1, 79), (2, 76), (3, 72)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 54)
        for q in (0.5, 1.25, 2.5, 3.25):
            for x in acorde(r - 12, ty)[:3]:
                P.n(1, b + q, 0.15, x, 70)
        for q, nota in gancho:
            P.n(0, b + q, 0.5, nota + (0 if k % 2 == 0 or final else 3), 92)
        for q, iv in ((0, 0), (0.75, 0), (1.5, 12), (2.5, 7), (3, 5)):
            P.n(3, b + q, 0.4, r - 24 + iv, 96 if q == 0 else 80)
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO if q in (0, 2) else ARO, 90 if q in (0, 2) else 72)
            for h in (0, 0.5):
                P.n(9, b + q + h, 0.1, HH, 58 if h else 70)
    t = 4 * len(prog)
    _final(P, t, 57, "m7", [(0, 12, 88), (2, 12, 60)])
    P.n(3, t, 3, 33, 98)
    return P, t * 60 / 100 + 2.6




# ---------------- 14-12-2026 13:07 (regla 335, versión 2) ----------------
# Germán: Vida Plena «marítima y horrible... decadente, triste, poco sofisticada»; Tu Bolsillo «sin chispa, no anima a nadie»;
# Minería «ordinaria, parece una cumbia... la Minería es el sueldo de Chile, debe ser más sofisticado»; Mar de Chile «parece una
# canción de cuna... debe ser un sonido más prusiano, con tambores, como marchando al combate, que te erice los pelos»; Historias
# «la melodía está bien, pero mejora el sonido instrumental con instrumentos más modernos». Casa y Ciudad le gustó: no se toca.

def _pista_moderna(P, compases, fuerte=1.0, medio=True):
    """Batería de producción moderna: bombo firme, palmas con aro en 2 y 4, charles en semicorcheas suaves."""
    for k in range(compases):
        b = 4 * k
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO, int((104 if q in (0, 2) else 86) * fuerte))
            if q in (1, 3):
                P.n(9, b + q, 0.15, PALMAS, int(92 * fuerte))
                P.n(9, b + q, 0.15, ARO, int(60 * fuerte))
            if medio:
                for h in (0.25, 0.5, 0.75):
                    P.n(9, b + q + h, 0.08, HH, 46 if h != 0.5 else 62)




def historias(final):
    """Historias que Inspiran v2: la misma melodía, con sonido de cine moderno. Piano de cola cercano en octavas, arpegio
    de sintetizador en semicorcheas, colchón amplio, cuerdas legato, bajo de sintetizador profundo y pulso híbrido (bombo
    grave y palmas) que crece. Mi bemol mayor, 84 pulsos."""
    P = Partitura(84)
    P.pista(0, 0, vol=112)          # piano de cola (gancho)
    P.pista(1, 81, vol=50)          # arpegio de sintetizador
    P.pista(2, 89, vol=78)          # colchón amplio
    P.pista(3, 48, vol=84)          # cuerdas legato
    P.pista(4, 38, vol=96)          # bajo de sintetizador
    P.pista(9, 0, vol=84)
    prog = [(63, "M"), (70, "M"), (60, "m"), (68, "M")] if not final else [(68, "M"), (70, "M")] * 2
    gancho = [(0, 70), (1, 75), (1.5, 77), (2, 79), (3, 77)] if not final else [(0, 79), (1, 77), (2, 75), (3, 70)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 66)
            P.n(3, b, 4, x + 12, 50 + 7 * k)
        arpe = acorde(r, ty) + [r + 12]
        for i in range(16):
            P.n(1, b + i * 0.25, 0.2, arpe[(0, 1, 2, 3, 2, 1, 2, 3)[i % 8]] + 12, 52 if i % 4 else 64)
        for q, nota in gancho:
            v = nota + 12 + (0 if k % 2 == 0 or final else 2)
            P.n(0, b + q, 1.0, v, 100 + 2 * k)
            P.n(0, b + q, 1.0, v - 12, 70)
        P.n(4, b, 3.8, r - 24, 90)
        if k >= 1 or final:
            P.n(9, b, 0.3, BOMBO, 92)
            P.n(9, b + 2, 0.3, BOMBO, 84)
            P.n(9, b + 1, 0.2, PALMAS, 64)
            P.n(9, b + 3, 0.2, PALMAS, 72)
    t = 4 * len(prog)
    for i in range(8):
        P.n(9, t - 1 + i / 8, 0.1, TOM_B, 50 + 8 * i)
    _final(P, t, 63, "M", [(2, 0, 84), (3, 12, 80), (0, 12, 96)])
    P.n(4, t, 3.5, 39, 98)
    return P, t * 60 / 84 + 3.4




# ---------------- 14-12-2026 13:14 (regla 335, versión 3) ----------------
# Germán: Historias aprobada; Vida Plena «la misma melodía, con las notas más altas elevarlo más, para que suene más armónico»;
# Tu Bolsillo, Minería y Mar de Chile «corregirlas por algo mucho mejor elaborado». Versión 3: forma completa (entrada, frase,
# respuesta y remate), melodías que calzan nota a nota con cada acorde (sin choques), contracantos, dinámica que crece y un
# cierre con golpe. Vida Plena: misma melodía, con la cima más alta y cada frase escrita sobre su propio acorde (antes se
# transponía la frase completa y una nota chocaba con el acorde de Sol).

ESCALA_SIB = [58, 60, 62, 63, 65, 67, 69]


def _tercera_abajo(nota, escala=ESCALA_SIB):
    """La nota de la escala que está dos grados más abajo (la segunda voz en terceras de una banda)."""
    gr = sorted({e + 12 * o for e in escala for o in range(-3, 4)})
    i = max(k for k, x in enumerate(gr) if x <= nota)
    return gr[i - 2] if gr[i] == nota else gr[i - 1]


def vidaplena(final):
    """Vida Plena v3: la misma melodía que la v2, más alta en la cima y armónica en cada compás. Piano de cola en corcheas,
    celesta que dobla la melodía, colchón cálido, cuerdas, bajo redondo y pista moderna suave. Re mayor, 112 pulsos."""
    P = Partitura(112)
    P.pista(0, 0, vol=110)          # piano de cola (gancho y ostinato)
    P.pista(1, 8, vol=78)           # celesta (dobla la melodía)
    P.pista(2, 89, vol=72)          # colchón cálido
    P.pista(3, 38, vol=96)          # bajo de sintetizador
    P.pista(4, 48, vol=70)          # cuerdas de fondo
    P.pista(9, 0, vol=84)
    if not final:
        prog = [(62, "M"), (69, "M"), (71, "m"), (67, "M")]
        frases = [[(0, 78), (0.5, 81), (1, 83), (1.5, 86), (2, 90), (3, 88), (3.5, 86)],      # Re: sube hasta el Fa# alto
                  [(0, 76), (0.5, 81), (1, 85), (1.5, 88), (2, 93), (3, 90), (3.5, 88)],      # La: la cima, La agudo
                  [(0, 78), (0.5, 83), (1, 86), (1.5, 88), (2, 90), (3, 88), (3.5, 86)],      # Si menor
                  [(0, 79), (0.5, 83), (1, 86), (1.5, 90), (2, 93), (3, 91), (3.5, 90)]]      # Sol: abre y prepara el final
    else:
        prog = [(71, "m"), (67, "M"), (69, "M"), (62, "M")]
        frases = [[(0, 90), (0.5, 88), (1, 86), (2, 83), (3, 78)],
                  [(0, 91), (0.5, 90), (1, 86), (2, 83), (3, 79)],
                  [(0, 93), (0.5, 90), (1, 88), (2, 85), (3, 81)],
                  [(0, 90), (1, 86), (2, 81), (3, 78)]]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 64)
            P.n(4, b, 4, x + 12, 46 + 3 * k)
        tonos = acorde(r - 12, ty, 1)
        for i in range(8):
            P.n(0, b + i * 0.5, 0.4, tonos[i % 3], 56 if i % 2 else 64)
        for q, nota in frases[k]:
            P.n(0, b + q, 0.5, nota, 102 + 2 * k)
            P.n(1, b + q, 0.5, nota, 56)
        for q, iv in ((0, 0), (1.5, 0), (2, 7), (3, 12)):
            P.n(3, b + q, 0.45, r - 24 + iv, 98 if q == 0 else 82)
    _pista_moderna(P, len(prog), 0.8)
    t = 4 * len(prog)
    for i in range(8):
        P.n(9, t - 1 + i / 8, 0.1, PALMAS, 44 + i * 7)
    _final(P, t, 62, "M", [(0, 12, 100), (2, 0, 74), (4, 12, 66)])
    P.n(0, t, 3, 90, 96)
    P.n(1, t + 0.25, 2.5, 90, 62)
    P.n(3, t, 3, 38, 100)
    return P, t * 60 / 112 + 2.6



def mineria(final):
    """Minería y Energía v3: banda sonora de cine, sobria y poderosa. Entrada con piano en octavas y pulso grave; después
    cuerdas en ostinato de semicorcheas con acentos 3+3+2, metales graves que crecen, coro, sintetizador grave en corcheas y
    tambores taiko que se suman compás a compás; la melodía la cantan cornos y cuerdas en octavas, y en la cima entran las
    trompetas. Remate en Re mayor (el menor se abre a mayor: la luz al final del túnel). Re menor, 96 pulsos."""
    P = Partitura(96)
    P.pista(0, 60, vol=106)         # cornos (melodía)
    P.pista(1, 48, vol=94)          # cuerdas (ostinato y melodía)
    P.pista(2, 52, vol=64)          # coro
    P.pista(3, 57, vol=92)          # trombones
    P.pista(4, 116, vol=104)        # taiko
    P.pista(5, 0, vol=88)           # piano en octavas
    P.pista(6, 38, vol=90)          # sintetizador grave
    P.pista(7, 56, vol=92)          # trompetas (cima)
    P.pista(8, 47, vol=92)          # timbales
    P.pista(9, 48, vol=90)          # batería de orquesta (platillos)
    motivo = [(0, 69), (1, 74), (2, 77), (3, 76)]
    for q, nota in motivo:                                  # entrada: piano solo en octavas y pulso grave
        P.n(5, q, 1.2, nota, 80)
        P.n(5, q, 1.2, nota - 12, 70)
    for i in range(8):
        P.n(6, i / 2, 0.4, 38, 70 + 3 * i)
    if not final:
        compases = [(62, "m", [(0, 74), (1.5, 77), (2, 81), (3, 79)]),
                    (70, "M", [(0, 77), (1.5, 74), (2, 82), (3, 81)]),
                    (65, "M", [(0, 81), (1, 84), (2, 86), (3, 84)]),
                    (72, "M", [(0, 84), (1, 86), (2, 89), (3, 88)])]
    else:
        compases = [(70, "M", [(0, 82), (1, 81), (2, 77), (3, 74)]),
                    (72, "M", [(0, 84), (1, 81), (2, 79), (3, 76)])]
    for k, (r, ty, mel) in enumerate(compases):
        b = 4 + 4 * k
        fuerza = k / max(1, len(compases) - 1)
        tonos = acorde(r - 12, ty if ty != "sus" else "M")
        for i in range(16):                                 # ostinato con acentos 3+3+2
            P.n(1, b + i / 4, 0.18, tonos[(0, 1, 2, 0, 1, 2, 0, 2)[i % 8]], 88 if i % 8 in (0, 3, 6) else 60)
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, int(54 + 22 * fuerza))
        P.n(3, b, 4, r - 24, int(70 + 30 * fuerza))
        P.n(3, b, 4, r - 17, int(64 + 30 * fuerza))
        for i in range(8):
            P.n(6, b + i / 2, 0.4, r - 24, 86 if i % 2 == 0 else 70)
        for q, nota in mel:
            P.n(0, b + q, 0.95, nota - 12, int(92 + 20 * fuerza))
            P.n(1, b + q, 0.95, nota, int(70 + 20 * fuerza))
            if fuerza > 0.6:
                P.n(7, b + q, 0.9, nota, 96)
        taiko = [(0,)] if k == 0 else [(0,), (2,)] if k == 1 else [(0,), (1.5,), (2,), (3,)] if k == 2 else [(i / 4,) for i in range(16)]
        for (q,) in taiko:
            P.n(4, b + q, 0.3, 40 if q % 1 == 0 else 45, 112 if q == 0 else int(80 + 30 * q / 4))
        P.n(8, b, 0.6, 38, 92)
    t = 4 + 4 * len(compases)
    for i in range(16):                                     # redoble de timbales hacia el final
        P.n(8, t - 2 + i / 8, 0.08, 38, 60 + 4 * i)
    P.n(9, t - 2, 2, 49, 50)
    _final(P, t, 62, "M", [(0, -12, 108), (3, -12, 104), (7, 0, 100), (1, 12, 92), (2, 0, 92), (5, 0, 96)], golpe=False)
    P.n(9, t, 2.5, 49, 112)
    P.n(4, t, 1, 40, 127)
    P.n(8, t, 1.5, 38, 116)
    P.n(6, t, 2.5, 38, 100)
    return P, t * 60 / 96 + 3.2



# ---------------- 14-12-2026 13:22 (regla 335, versión 4) ----------------
# Germán: Vida Plena y Minería aprobadas (v3). Mar de Chile: «sólo mantener el comienzo de la marcha de tambores y cajas, y
# corregir el resto de la melodía, porque después parece un chinchinero» (el bombo y los platillos en cada paso y la caja
# conversando todo el rato sonaban a hombre orquesta). Tu Bolsillo: «corregirla entera con una nueva propuesta».

def bolsillo(final):
    """Tu Bolsillo v4: big band moderna con swing, el sonido clásico y sofisticado de los programas de economía. Saxos en
    octavas con la melodía, trompetas que responden con un golpe brillante, trombones en las notas guía, piano que acompaña
    a la manera de Charleston, contrabajo que camina y batería de jazz con platillo ride. Progresión ii-V-I en Si bemol, con
    cada nota de la melodía escrita sobre su acorde. 144 pulsos con swing."""
    P = Partitura(144, swing=0.33)
    P.pista(0, 65, vol=104)         # saxo alto (melodía)
    P.pista(1, 66, vol=88)          # saxo tenor (octava abajo)
    P.pista(2, 56, vol=106)         # trompetas
    P.pista(3, 57, vol=84)          # trombones
    P.pista(4, 0, vol=78, pan=40)   # piano
    P.pista(5, 32, vol=104)         # contrabajo
    P.pista(9, 0, vol=86)
    # entrada: golpe de toda la banda y quiebre de batería
    for x in (69, 75, 79, 84):                              # F7 con novena
        P.n(2, 0, 0.6, x, 112)
    P.n(9, 0, 1, PLATILLO, 100)
    P.n(9, 0, 0.3, BOMBO, 110)
    for i, nota in enumerate((CAJA, CAJA, TOM_A, TOM_A, TOM_B, TOM_B)):
        P.n(9, 2.5 + i * 0.25, 0.1, nota, 70 + 6 * i)
    total = [(60, "m7", [(0, 72), (0.5, 75), (1, 77), (1.5, 79), (2.5, 82), (3, 79)], [63, 70]),
             (65, "7", [(0, 81), (0.5, 79), (1, 77), (1.5, 75), (2, 74), (3, 72)], [69, 63]),
             (70, "M7", [(0, 74), (0.5, 77), (1, 81), (1.5, 84), (2, 82)], [69, 74]),
             (67, "7", [(0, 83), (0.5, 86), (1, 89), (2, 88), (3, 86)], [71, 65])]
    compases = total if not final else total[2:]
    for k, (r, ty, mel, guia) in enumerate(compases):
        b = 4 + 4 * k
        trompetas = r == 67                                 # el compás de Sol7 lo gritan las trompetas
        for q, nota in mel:
            if trompetas:
                pcs = {(r + i) % 12 for i in acorde(0, ty)}          # notas del acorde (Sol7: Sol, Si, Re, Fa)
                bajo = [x for x in range(nota - 1, nota - 13, -1) if x % 12 in pcs and min((nota - x) % 12, (x - nota) % 12) > 2][:2]
                for x in [nota] + bajo:
                    P.n(2, b + q, 0.4, x, 104)
            else:
                P.n(0, b + q, 0.45, nota, 100)
                P.n(1, b + q, 0.45, nota - 12, 84)
        if not trompetas:                                   # respuesta corta de trompetas al final del compás
            for x in acorde(r + 12, ty)[:3]:
                P.n(2, b + 3.5, 0.3, x, 92)
        for q in (0, 1.5):                                  # trombones: tercera y séptima (notas guía)
            for x in guia:
                P.n(3, b + q, 0.5 if q else 1.2, x - 12, 78)
        voces = [x for x in acorde(r, ty) if (x - r) % 12 in (3, 4, 10, 11)] + [r + 14]   # piano sin fundamental
        for q in (0, 1.5, 3):
            for x in voces:
                P.n(4, b + q, 0.35, x, 66 if q else 74)
        cam = [r - 24, r - 24 + (3 if ty == "m7" else 4), r - 24 + 7]
        sig = compases[k + 1][0] - 24 if k + 1 < len(compases) else 46
        for q, nota in enumerate(cam + [sig - 1 if sig - 1 != cam[-1] else sig + 1]):
            P.n(5, b + q, 0.9, nota, 100 if q == 0 else 86)
        for q, v in ((0, 74), (1, 70), (1.66, 58), (2, 74), (3, 70), (3.66, 58)):   # platillo ride con swing
            P.n(9, b + q, 0.3, RIDE, v)
        for q in (1, 3):
            P.n(9, b + q, 0.1, HH_PIE, 64)
        P.n(9, b, 0.2, BOMBO, 70)
        P.n(9, b + 2.5, 0.1, CAJA, 54)
    t = 4 + 4 * len(compases)
    for q, (r, ty) in ((0, (60, "m7")), (2, (65, "7"))):   # cierre: ii-V en dos tiempos y golpe final
        for x in acorde(r, ty, 1):
            P.n(3, t + q, 1.6, x - 12, 84)
            P.n(4, t + q, 0.4, x, 70)
        P.n(5, t + q, 1.8, r - 24, 96)
    P.n(0, t, 1.6, 82, 96); P.n(0, t + 2, 1.6, 81, 96)
    P.n(1, t, 1.6, 70, 80); P.n(1, t + 2, 1.6, 69, 80)
    P.n(9, t + 3.33, 0.1, CAJA, 96)
    t2 = t + 4
    for x in (74, 77, 81, 84, 86):                          # Si bemol con novena, toda la banda
        P.n(2, t2, 2.2, x, 112)
    for x in (62, 69, 72):
        P.n(3, t2, 2.6, x, 92)
        P.n(4, t2, 2.6, x + 12, 80)
    P.n(0, t2, 2.4, 86, 104)
    P.n(1, t2, 2.4, 74, 88)
    P.n(5, t2, 2.6, 46, 104)
    P.n(9, t2, 2, PLATILLO, 104)
    P.n(9, t2, 0.3, BOMBO, 110)
    return P, t2 * 60 / 144 + 2.6


def marchile(final):
    """Mar de Chile v4: se mantiene la entrada de cajas (cadencia con floreos y redoble que crece) y el resto pasa a ser una
    marcha sinfónica, ancha y heroica: trompetas y cornos en octavas con una melodía noble de notas largas, trombones y tuba
    en un coral sostenido, cuerdas en trémolo que crecen, flautín en la cima, timbales en el pulso fuerte y la caja militar
    suave, que solo marca y redobla al final de cada frase. Si bemol mayor, 108 pulsos."""
    P = Partitura(108)
    P.pista(0, 56, vol=114)         # trompetas (melodía)
    P.pista(1, 60, vol=98)          # cornos (octava abajo)
    P.pista(2, 57, vol=96)          # trombones (coral)
    P.pista(3, 58, vol=100)         # tuba
    P.pista(4, 44, vol=82)          # cuerdas en trémolo
    P.pista(5, 72, vol=66)          # flautín
    P.pista(6, 47, vol=100)         # timbales
    P.pista(9, 48, vol=104)         # batería de orquesta: caja militar, bombo y platillos
    # entrada (aprobada por Germán): cadencia de caja con floreos y redoble que crece
    for q in (0, 1):
        P.n(9, q - 0.04, 0.03, CAJA, 50)
        P.n(9, q, 0.1, CAJA, 110)
        P.n(9, q, 0.2, BOMBO, 104)
    for i in range(14):
        P.n(9, 2 + i / 8, 0.05, CAJA, 56 + 4 * i)
    P.n(9, 3.75, 0.1, CAJA, 118)
    total = [(70, "M", [(0, 70, 1.5), (1.5, 74, .5), (2, 77, 1.5), (3.5, 82, .5)]),
             (67, "m", [(0, 86, 1.5), (1.5, 84, .5), (2, 82, 1), (3, 79, 1)]),
             (63, "M", [(0, 79, 1.5), (1.5, 82, .5), (2, 87, 1.5), (3.5, 86, .5)]),
             (65, "7", [(0, 84, 1), (1, 81, 1), (2, 82, .5), (2.5, 84, .5), (3, 89, 1)])]
    compases = total if not final else total[2:]
    for k, (r, ty, mel) in enumerate(compases):
        b = 4 + 4 * k
        crece = k / max(1, len(compases) - 1)
        for q, nota, d in mel:
            P.n(0, b + q, d * 0.95, nota, int(104 + 10 * crece))
            P.n(1, b + q, d * 0.95, nota - 12, 92)
            if crece > 0.5 and d >= 1:
                P.n(5, b + q, d * 0.9, nota + 12, 70)
        for x in acorde(r - 12, ty, 1):                    # coral de trombones, sostenido
            P.n(2, b, 3.9, x, int(80 + 16 * crece))
        P.n(3, b, 1.9, r - 24, 100)                         # tuba: fundamental y quinta, en blancas
        P.n(3, b + 2, 1.9, r - 24 + 7, 92)
        for i in range(16):                                 # cuerdas en trémolo, crecen
            for x in acorde(r, ty)[:2]:
                P.n(4, b + i / 4, 0.25, x, int(50 + 30 * crece))
        P.n(6, b, 0.6, (r - 24) if r - 24 >= 41 else r - 12, 100)      # timbales en el pulso fuerte
        P.n(6, b + 2, 0.5, (r - 17) if r - 17 >= 41 else r - 5, 84)
        P.n(9, b, 0.3, BOMBO, 92)
        for q, v in ((0, 62), (1, 50), (1.75, 44), (2, 58), (3, 50)):  # caja militar suave: solo marca
            P.n(9, b + q, 0.08, CAJA, v)
        for i in range(7):                                  # redoble al final de cada frase
            P.n(9, b + 3.3 + i / 10, 0.04, CAJA, 50 + 6 * i)
    t = 4 + 4 * len(compases)
    for i in range(14):                                     # redoble de timbales hacia el golpe final
        P.n(6, t - 1.75 + i / 8, 0.08, 46, 60 + 4 * i)
    P.n(9, t - 1.5, 1.5, PLATILLO, 46)
    _final(P, t, 70, "M", [(0, 0, 118), (1, -12, 104), (2, -12, 104), (4, 0, 90)])
    P.n(0, t, 2.8, 94, 104)
    P.n(5, t, 2.6, 94, 76)
    P.n(3, t, 3, 46, 112)
    P.n(6, t, 1.5, 46, 120)
    return P, t * 60 / 108 + 3.0



# ---------------- 21-12-2026 (regla 470): «Vida en Comunidad» ----------------
# Germán, 06:35: «agregar un Podcast adicional denominado "Vida en Comunidad"... para destacar las distintas actividades y avances
# que estamos publicando en la sección "Tu Comuna Hoy"... y también me ayudes a crear esa nueva cortina musical». Eligió dos estilos
# para escuchar: andino contemporáneo (A) y coral orquestal (B). Toda nota de la melodía va sobre una nota de su acorde o de paso.

def comunidad(final):
    """Vida en Comunidad A, andino contemporáneo: quena (flauta) con la melodía, charango (guitarra de acero una octava arriba,
    rasgueo de huayno), colchón cálido, bajo de sintetizador y pulso moderno (bombo, shaker, palmas suaves, tambor grave
    como bombo legüero). Mi menor a Sol mayor (Em C G D), 104 pulsos."""
    P = Partitura(104)
    P.pista(0, 73, vol=100)          # quena (flauta)
    P.pista(1, 25, vol=78, pan=80)   # charango (guitarra de acero aguda)
    P.pista(2, 89, vol=58)           # colchón cálido
    P.pista(3, 38, vol=96)           # bajo de sintetizador
    P.pista(4, 24, vol=66, pan=44)   # guitarra de nailon en arpegio
    P.pista(9, 0, vol=86)
    if not final:
        prog = [(64, "m"), (60, "M"), (67, "M"), (62, "M")]
        mel = [[(0, 76, 1), (1, 79, .5), (1.5, 81, .5), (2, 83, 1.5), (3.5, 81, .5)],
               [(0, 79, 1), (1, 76, .5), (1.5, 79, .5), (2, 84, 1.5), (3.5, 83, .5)],
               [(0, 83, 1.5), (1.5, 81, .5), (2, 79, 1), (3, 74, 1)],
               [(0, 78, 1), (1, 81, 1), (2, 86, 2)]]
    else:
        prog = [(60, "M"), (62, "M"), (60, "M"), (62, "M")]
        mel = [[(0, 84, 1), (1, 83, .5), (1.5, 81, .5), (2, 79, 2)],
               [(0, 78, 1), (1, 81, 1), (2, 86, 2)],
               [(0, 88, 1), (1, 86, .5), (1.5, 84, .5), (2, 79, 2)],
               [(0, 81, 1), (1, 78, 1), (2, 74, 2)]]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 50)
        for q in (0, .5, .75, 1, 1.5, 1.75, 2, 2.5, 2.75, 3, 3.5, 3.75):      # rasgueo de huayno (corchea y dos semicorcheas)
            for x in acorde(r + 12 if r < 64 else r, ty)[:3]:
                P.n(1, b + q, .16, x, 76 if q == int(q) else 58)
        for i, x in enumerate(acorde(r - 12, ty) + [r]):                          # nailon: arpegio que sube
            P.n(4, b + i * .5, .5, x, 60)
            P.n(4, b + 2 + i * .5, .5, x, 54)
        for q, n, d in mel[k]:
            P.n(0, b + q, d * .95, n, 96)
        for q, iv in ((0, 0), (1.5, 0), (2, 7), (2.5, 0), (3.5, 12)):
            P.n(3, b + q, .4, r - 24 + iv, 100 if q == 0 else 82)
        for q in range(4):
            P.n(9, b + q, .25, BOMBO if q in (0, 2) else PALMAS, 92 if q in (0, 2) else 50)
            for h in (0, .25, .5, .75):
                P.n(9, b + q + h, .1, SHAKER, 54 if h else 64)
        P.n(9, b + 1.5, .3, TOM_B, 74)                                            # el golpe del bombo legüero
        P.n(9, b + 3.5, .3, TOM_B, 66)
    t = 4 * len(prog)
    _final(P, t, 67, "M", [(2, -12, 70), (1, 12, 84)])
    P.n(0, t, 2.8, 79 if not final else 83, 100)
    P.n(3, t, 3, 43, 104)
    P.n(9, t, .4, TOM_B, 96)
    return P, t * 60 / 104 + 2.8


def comunidad_b(final):
    """Vida en Comunidad B, coral y orquestal: corno francés con la melodía, coro de «aah» que sostiene el acorde, cuerdas que
    crecen, arpa en arpegio, contrabajo y timbales en el pulso fuerte. Sol mayor (G Em C D), 92 pulsos: una comunidad que se une."""
    P = Partitura(92)
    P.pista(0, 60, vol=104)          # corno francés (melodía)
    P.pista(1, 52, vol=74)           # coro «aah»
    P.pista(2, 48, vol=82)           # cuerdas
    P.pista(3, 43, vol=96)           # contrabajo
    P.pista(4, 46, vol=76, pan=82)   # arpa
    P.pista(5, 47, vol=96)           # timbales
    if not final:
        prog = [(67, "M"), (64, "m"), (60, "M"), (62, "M")]
        mel = [[(0, 67, 1), (1, 71, 1), (2, 74, 2)],
               [(0, 76, 1.5), (1.5, 74, .5), (2, 71, 1), (3, 67, 1)],
               [(0, 72, 1), (1, 76, 1), (2, 79, 2)],
               [(0, 78, 1.5), (1.5, 76, .5), (2, 74, 2)]]
    else:
        prog = [(60, "M"), (62, "M"), (60, "M"), (62, "M")]
        mel = [[(0, 76, 1), (1, 79, 1), (2, 79, 2)],
               [(0, 78, 1), (1, 81, 1), (2, 74, 2)],
               [(0, 72, 1), (1, 76, 1), (2, 79, 2)],
               [(0, 81, 1.5), (1.5, 78, .5), (2, 74, 2)]]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        crece = k / max(1, len(prog) - 1)
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, int(58 + 30 * crece))
        for x in acorde(r, ty)[1:]:
            P.n(1, b, 4, x, int(50 + 22 * crece))
        arp = acorde(r - 12, ty) + acorde(r, ty)
        for i in range(8):
            P.n(4, b + i * .5, .6, arp[i % len(arp)], 64)
        for q, n, d in mel[k]:
            P.n(0, b + q, d * .97, n, 100)
        P.n(3, b, 2, r - 24, 96)
        P.n(3, b + 2, 2, r - 24 + 7, 84)
        tim = r - 24 if r - 24 >= 41 else r - 12
        P.n(5, b, .6, tim, 100)
        P.n(5, b + 2, .5, tim, 80)
    t = 4 * len(prog)
    for i in range(12):                                        # redoble de timbales hacia el acorde final
        P.n(5, t - 1.5 + i / 8, .08, 43, 60 + 4 * i)
    _final(P, t, 67, "M", [(2, -12, 96), (1, 0, 84)], golpe=False)
    P.n(0, t, 3, 79 if final else 74, 104)
    P.n(3, t, 3, 31, 106)
    P.n(5, t, 1.5, 43, 120)
    return P, t * 60 / 92 + 3.0



def comunidad_c(final):
    """Vida en Comunidad C (07:05, Germán: «Prefiero el estilo "Comunidad B coral", pero debe tener un ritmo de entonación mucho
    más alegre y velocidad más dinámica»). Coral pop orquestal: el coro canta la melodía con los cornos y las trompetas, cuerdas en
    corcheas cortas que empujan, glockenspiel que brilla, bajo en corcheas, palmas en 2 y 4, caja liviana y timbales. Re mayor
    (D A Bm G), 132 pulsos; la melodía salta y responde, con síncopas."""
    P = Partitura(132)
    P.pista(0, 60, vol=96)           # cornos (melodía)
    P.pista(1, 52, vol=92)           # coro «aah» (melodía, una octava arriba)
    P.pista(2, 48, vol=84)           # cuerdas en corcheas
    P.pista(3, 32, vol=100)          # bajo acústico
    P.pista(4, 9, vol=70, pan=84)    # glockenspiel
    P.pista(5, 47, vol=92)           # timbales
    P.pista(6, 56, vol=82, pan=48)   # trompetas (golpes de respuesta)
    P.pista(9, 0, vol=88)
    if not final:
        prog = [(62, "M"), (69, "M"), (71, "m"), (67, "M"), (71, "m"), (69, "M")]
        frase = [[(0, 66, .5), (.5, 69, .5), (1, 74, 1), (2.5, 73, .5), (3, 74, 1)],
                 [(0, 76, .75), (.75, 73, .25), (1, 69, 1), (2.5, 71, .5), (3, 73, 1)],
                 [(0, 74, .5), (.5, 71, .5), (1, 78, 1.5), (2.5, 76, .5), (3, 74, 1)],
                 [(0, 71, .5), (.5, 74, .5), (1, 79, 1), (2.5, 78, .5), (3, 76, 1)]]
        mel = frase + [frase[2], [(0, 73, .5), (.5, 76, .5), (1, 81, 2), (3, 76, 1)]]
    else:
        prog = [(67, "M"), (69, "M"), (71, "m"), (69, "M")]
        mel = [[(0, 79, .5), (.5, 78, .5), (1, 74, 1), (2.5, 71, .5), (3, 74, 1)],
               [(0, 76, .75), (.75, 73, .25), (1, 69, 1), (2.5, 73, .5), (3, 76, 1)],
               [(0, 78, .5), (.5, 74, .5), (1, 71, 1.5), (2.5, 74, .5), (3, 78, 1)],
               [(0, 81, 1), (1, 79, .5), (1.5, 76, .5), (2, 73, 1), (3, 76, 1)]]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for i in range(8):                                           # cuerdas en corcheas cortas
            for x in acorde(r - 12, ty, 1):
                P.n(2, b + i * .5, .22, x, 78 if i % 2 == 0 else 62)
        for q, n, d in mel[k]:
            P.n(0, b + q, d * .9, n, 96)
            P.n(1, b + q, d * .95, n + 12, 84)
        for q in (1.5, 3.5):                                         # trompetas que responden
            for x in acorde(r, ty)[1:]:
                P.n(6, b + q, .3, x, 80)
        for q in (0, 1, 2, 3):
            P.n(4, b + q + .5, .3, acorde(r + 12, ty)[q % 3], 58)
        for i in range(8):                                           # bajo en corcheas (fundamental y octava)
            P.n(3, b + i * .5, .4, r - 24 + (12 if i in (3, 7) else 0), 96 if i % 2 == 0 else 80)
        tim = r - 24 if r - 24 >= 41 else r - 12
        P.n(5, b, .5, tim, 96)
        for q in range(4):
            P.n(9, b + q, .25, BOMBO if q in (0, 2) else PALMAS, 92 if q in (0, 2) else 78)
            if q in (1, 3):
                P.n(9, b + q, .15, CAJA, 56)
            P.n(9, b + q + .5, .1, HH, 52)
        if k % 4 == 3:
            P.n(9, b + 3.5, .3, PLATILLO, 70)
    t = 4 * len(prog)
    for i in range(8):                                               # redoble hacia el acorde final
        P.n(5, t - 1 + i / 8, .08, 45, 64 + 5 * i)
    _final(P, t, 62, "M", [(2, -12, 96), (1, 12, 90), (6, 0, 92)])
    P.n(0, t, 2.6, 74, 104)
    P.n(3, t, 2.6, 38, 106)
    P.n(5, t, 1.2, 45, 118)
    return P, t * 60 / 132 + 2.6


PROGRAMAS = {"pulso": pulso, "eco": eco, "politica": politica, "emprende": emprende, "tecno": tecno,
             "mundo": mundo, "ciencia": ciencia, "deportes": deportes, "naval": naval, "panoramas": panoramas,
             "vidaplena": vidaplena, "bolsillo": bolsillo, "historias": historias, "ciudad": ciudad, "mineria": mineria,
             "marchile": marchile,   # 14-12-2026 (regla 335)
             "comunidad": comunidad_c}   # 21-12-2026 (regla 470): coral alegre (C), elegida en estilo; A y B quedan como respaldo


def generar(sf2, carpeta, solo=None):
    os.makedirs(carpeta, exist_ok=True)
    for k, f in PROGRAMAS.items():
        if solo and k not in solo:
            continue
        for fin in (False, True):
            P, dur = f(fin)
            x = terminar(tocar(P, sf2, dur + (1.0 if fin else 0.4)), 1.4 if fin else 0.45)
            crudo = os.path.join(carpeta, f"{k}.f32")
            x.tofile(crudo)
            dest = os.path.join(carpeta, f"{k}-{'salida' if fin else 'entrada'}.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo,
                            "-b:a", "128k", dest], check=True)
            os.remove(crudo)
            print(k, "salida" if fin else "entrada", round(len(x) / SR, 1), "s")


if __name__ == "__main__":
    generar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "datos/radio/cortinas", sys.argv[3].split(",") if len(sys.argv) > 3 else None)
