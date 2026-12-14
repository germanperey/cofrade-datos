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


def vidaplena(final):
    """Vida Plena v2: luminosa, optimista y elegante (pop inspiracional). Piano de cola en corcheas que avanza, colchón
    cálido, celesta que brilla, cuerdas de fondo, bajo de sintetizador redondo y pista moderna suave. Re mayor, 112 pulsos,
    I-V-vi-IV."""
    P = Partitura(112)
    P.pista(0, 0, vol=110)          # piano de cola (gancho y ostinato)
    P.pista(1, 8, vol=84)           # celesta (brillo)
    P.pista(2, 89, vol=72)          # colchón cálido
    P.pista(3, 38, vol=96)          # bajo de sintetizador
    P.pista(4, 48, vol=70)          # cuerdas de fondo
    P.pista(9, 0, vol=84)
    prog = [(62, "M"), (69, "M"), (71, "m"), (67, "M")] if not final else [(71, "m"), (67, "M"), (69, "M"), (62, "M")]
    gancho = [(0, 78), (0.5, 81), (1, 83), (1.5, 81), (2, 86), (3, 85), (3.5, 83)] if not final else [(0, 86), (0.5, 85), (1, 83), (2, 81), (3, 78)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 64)
            P.n(4, b, 4, x + 12, 46)
        tonos = acorde(r - 12, ty, 1)
        for i in range(8):
            P.n(0, b + i * 0.5, 0.4, tonos[i % 3], 58 if i % 2 else 66)
        for q, nota in gancho:
            v = nota + (0 if k % 2 == 0 or final else 2)
            P.n(0, b + q, 0.5, v, 104)
            P.n(1, b + q, 0.5, v + 12, 60)
        for q, iv in ((0, 0), (1.5, 0), (2, 7), (3, 12)):
            P.n(3, b + q, 0.45, r - 24 + iv, 98 if q == 0 else 82)
    _pista_moderna(P, len(prog), 0.8)
    t = 4 * len(prog)
    for i in range(8):
        P.n(9, t - 1 + i / 8, 0.1, PALMAS, 44 + i * 7)
    _final(P, t, 62, "M", [(0, 12, 100), (2, 0, 74), (4, 12, 66)])
    P.n(1, t + 0.25, 2.5, 90, 70)
    P.n(3, t, 3, 38, 100)
    return P, t * 60 / 112 + 2.6


def bolsillo(final):
    """Tu Bolsillo v2: funk-pop con chispa. Metales en golpes, sintetizador líder en el gancho, guitarra funk apagada, bajo
    con slap, piano eléctrico y batería apretada con palmas. Mi mayor, 124 pulsos."""
    P = Partitura(124)
    P.pista(0, 81, vol=88)          # sintetizador líder (gancho)
    P.pista(1, 61, vol=100)         # sección de metales (golpes)
    P.pista(2, 28, vol=84, pan=96)  # guitarra eléctrica apagada (funk)
    P.pista(3, 36, vol=104)         # bajo eléctrico con slap
    P.pista(4, 4, vol=70, pan=34)   # piano eléctrico
    P.pista(9, 0, vol=96)
    prog = [(64, "M"), (69, "M"), (66, "m7"), (71, "7")] if not final else [(69, "M"), (71, "7")] * 2
    gancho = [(0, 76), (0.25, 76), (0.75, 79), (1.5, 81), (2, 83), (2.75, 81), (3.25, 79)] if not final else [(0, 83), (0.75, 81), (1.5, 79), (2.5, 76)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for q in (0, 1.75, 2.5):
            for x in acorde(r, ty, 1)[:3]:
                P.n(1, b + q, 0.22, x, 100 if q == 0 else 88)
        for i in range(16):
            if i % 4 in (1, 2, 3):
                for x in acorde(r, ty)[:2]:
                    P.n(2, b + i * 0.25, 0.1, x, 76 if i % 2 else 56)
        for q in (1, 3):
            for x in acorde(r - 12, ty, 1):
                P.n(4, b + q, 0.3, x, 56)
        for q, nota in gancho:
            P.n(0, b + q, 0.3, nota + (0 if k % 2 == 0 or final else 2), 96)
        for q, iv in ((0, 0), (0.5, 12), (0.75, 0), (1.5, 7), (2, 0), (2.5, 12), (3, 10), (3.5, 7)):
            P.n(3, b + q, 0.2, r - 24 + iv, 104 if q in (0, 2) else 86)
    _pista_moderna(P, len(prog), 1.0)
    for k in range(len(prog)):
        P.n(9, 4 * k + 3.75, 0.1, CAJA, 70)
    t = 4 * len(prog)
    for i in range(4):
        P.n(9, t - 1 + i / 4, 0.1, CAJA, 70 + 10 * i)
    for x in acorde(64, "M", 1):
        P.n(1, t, 1.2, x, 112)
    _final(P, t, 64, "6", [(4, 0, 74)])
    P.n(0, t, 1.2, 88, 100)
    P.n(3, t, 2.5, 40, 104)
    return P, t * 60 / 124 + 2.4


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


def mineria(final):
    """Minería y Energía v2: cine épico y elegante. Cuerdas en ostinato de semicorcheas, cornos en el gancho, trombones en
    el bajo, coro de fondo, octavas de piano, tambores taiko y timbales en compás recto (nada de contratiempos bailables).
    Re menor a Fa mayor, 104 pulsos."""
    P = Partitura(104)
    P.pista(0, 60, vol=104)         # cornos franceses (gancho)
    P.pista(1, 48, vol=92)          # cuerdas (ostinato)
    P.pista(2, 52, vol=66)          # coro
    P.pista(3, 57, vol=88)          # trombones (graves)
    P.pista(4, 116, vol=100)        # tambores taiko
    P.pista(5, 0, vol=80)           # piano en octavas
    P.pista(6, 47, vol=90)          # timbales
    P.pista(9, 48, vol=86)          # batería de orquesta (platillos)
    prog = [(62, "m"), (70, "M"), (65, "M"), (72, "M")] if not final else [(70, "M"), (72, "M"), (65, "M"), (65, "M")]
    gancho = [(0, 74), (1, 77), (1.5, 79), (2, 81), (3, 79), (3.5, 77)] if not final else [(0, 81), (1, 79), (2, 77), (3, 74)]
    for k, (r, ty) in enumerate(prog):
        b = 4 * k
        for i in range(16):
            P.n(1, b + i * 0.25, 0.18, acorde(r - 12, ty)[(0, 0, 2, 0, 1, 0, 2, 1)[i % 8]], 84 if i % 4 == 0 else 66)
        for x in acorde(r - 12, ty, 1):
            P.n(2, b, 4, x, 58 + 4 * k)
        for q, nota in gancho:
            P.n(0, b + q, 0.9, nota - 12 + (0 if k % 2 == 0 or final else 2), 96 + 2 * k)
        P.n(3, b, 1.8, r - 24, 86)
        P.n(3, b + 2, 1.8, r - 24 + 7, 80)
        for q in (0, 1.5, 2, 3):
            P.n(4, b + q, 0.4, 40 if q in (0, 2) else 45, 110 if q == 0 else 90)
        for q in (0, 2):
            for x in (r - 12, r):
                P.n(5, b + q, 1.5, x, 74)
        P.n(6, b, 0.5, r - 24 + (0 if r - 24 > 40 else 12), 90)
    t = 4 * len(prog)
    for i in range(12):
        P.n(6, t - 1.5 + i / 8, 0.1, 41, 56 + 5 * i)
    _final(P, t, 62 if not final else 65, "M", [(2, 0, 90), (3, -12, 100), (0, -12, 104), (5, 0, 90)], golpe=False)
    P.n(9, t, 2, 49, 104)
    P.n(4, t, 1, 40, 124)
    P.n(6, t, 1, 38, 110)
    return P, t * 60 / 104 + 3.0


def marchile(final):
    """Mar de Chile v2: marcha de estilo prusiano. Redoble de caja militar de entrada, bombo de banda en cada pulso, platillos
    de marcha, fanfarria de trompetas en el gancho, flautín, cornos en golpes, trombones y tuba en el paso, cuerdas en trémolo
    que crecen. Si bemol mayor, 116 pulsos (paso de marcha)."""
    P = Partitura(116)
    P.pista(0, 56, vol=112)         # trompetas (fanfarria)
    P.pista(1, 60, vol=92)          # cornos franceses
    P.pista(2, 57, vol=96)          # trombones
    P.pista(3, 58, vol=98)          # tuba
    P.pista(4, 44, vol=74)          # cuerdas en trémolo
    P.pista(5, 72, vol=82)          # flautín
    P.pista(9, 48, vol=100)         # batería de orquesta: caja militar, bombo y platillos
    prog = [(70, "M"), (65, "M"), (67, "m"), (65, "7")] if not final else [(63, "M"), (65, "7"), (70, "M"), (70, "M")]
    gancho = [(0, 70), (0.75, 70), (1, 74), (2, 77), (2.75, 74), (3, 77)] if not final else [(0, 82), (1, 77), (2, 74), (2.75, 74), (3, 70)]
    for i in range(16):                                     # entrada: redoble de caja que crece
        P.n(9, i / 16, 0.05, CAJA, 40 + 4 * i)
    for k, (r, ty) in enumerate(prog):
        b = 1 + 4 * k
        for x in acorde(r - 12, ty, 1):
            P.n(4, b, 4, x, 60 + 6 * k)
        for q, nota in gancho:
            v = nota + (0 if k % 2 == 0 or final else 5)
            P.n(0, b + q, 0.5, v, 110)
            P.n(5, b + q, 0.4, v + 12, 70)
        for q in (0.5, 1.5, 2.5, 3.5):
            for x in acorde(r - 12, ty, 1):
                P.n(1, b + q, 0.35, x, 76)
        for q, iv in ((0, 0), (1, 7), (2, 0), (3, 7)):
            P.n(3, b + q, 0.45, r - 24 + iv, 100)
            P.n(2, b + q, 0.4, r - 12 + iv, 80)
        for q in range(4):
            P.n(9, b + q, 0.2, BOMBO, 112 if q == 0 else 98)
            P.n(9, b + q, 0.12, CAJA, 96 if q in (1, 3) else 70)
            P.n(9, b + q + 0.75, 0.06, CAJA, 64)
        for i in range(6):
            P.n(9, b + 3.25 + i / 8, 0.05, CAJA, 62 + 6 * i)
        if k % 2 == 0:
            P.n(9, b, 1, PLATILLO, 96)
    t = 1 + 4 * len(prog)
    for i in range(16):
        P.n(9, t - 1 + i / 16, 0.05, CAJA, 60 + 4 * i)
    _final(P, t, 58, "M", [(0, 12, 116), (1, 0, 100), (2, 0, 104), (3, -12, 108), (4, 12, 84)])
    P.n(5, t, 2.5, 94, 84)
    return P, t * 60 / 116 + 2.6


PROGRAMAS = {"pulso": pulso, "eco": eco, "politica": politica, "emprende": emprende, "tecno": tecno,
             "mundo": mundo, "ciencia": ciencia, "deportes": deportes, "naval": naval, "panoramas": panoramas,
             "vidaplena": vidaplena, "bolsillo": bolsillo, "historias": historias, "ciudad": ciudad, "mineria": mineria,
             "marchile": marchile}   # 14-12-2026 (regla 335)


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
