#!/usr/bin/env python3
"""Cortinas musicales de Radio Cofradía, v3 (regla 227: más capas, sala y cierre con floreo; v2 regla 225, 11-12-2026). Germán: las cortinas «cumplen... la melodía es alegre... pero
suena muy plano entre un podcast y otro». Cada programa tiene ahora su propia orquesta, ritmo, tonalidad y motivo:

  pulso     campanas y pizzicato, pulso de cuatro tiempos (128)      · noticias de la mañana, brillante
  eco       piano eléctrico con swing y contrabajo (100)             · economía, cálido y seguro
  politica  metales y timbales, paso solemne pero optimista (104)    · la Moneda y el Congreso
  emprende  guitarra rasgueada y palmas (118)                        · emprendimiento, cercano y con empuje
  tecno     sintetizador con arpegiador y bombo electrónico (124)    · tecnología
  mundo     marimba, congas y shaker sincopados (110)                · el mundo
  ciencia   colchón etéreo y celesta, sin batería (84)               · ciencia y cosmos
  deportes  riff de metales, tambores grandes y estadio (150)        · deportes
  naval     marcha con redoblante y clarín (112)                     · historia naval

Todo se sintetiza aquí (sin muestras ni derechos de terceros). Mono, 24 kHz, float32.
"""
import numpy as np

SR = 24000
_RNG = np.random.default_rng(11)


def hz(n):
    """Nota MIDI → Hz."""
    return 440.0 * 2 ** ((n - 69) / 12)


def _t(d):
    return np.arange(int(d * SR)) / SR


def env(d, a=0.005, dec=0.2, sus=0.6, rel=0.1):
    t = _t(d)
    e = np.minimum(t / max(a, 1e-4), 1.0)
    e = np.where(t > a, sus + (1 - sus) * np.exp(-(t - a) / max(dec, 1e-4)), e)
    cola = int(rel * SR)
    if cola and len(e) > cola:
        e[-cola:] *= np.linspace(1, 0, cola)
    return e.astype(np.float32)


def aditiva(f, d, armonicos, caida=1.0, vibrato=0.0):
    t = _t(d)
    fase = 2 * np.pi * f * t + (vibrato * np.sin(2 * np.pi * 5.5 * t) if vibrato else 0)
    s = sum(a * np.sin(fase * (k + 1)) * np.exp(-t * caida * k) for k, a in enumerate(armonicos) if (k + 1) * f < SR / 2.2)
    return s.astype(np.float32)


def sierra(f, d, n=14, brillo=1.0):
    return aditiva(f, d, [brillo ** k / (k + 1) for k in range(n)], caida=0.8)


def cuadrada(f, d, n=9):
    return aditiva(f, d, [(1 / (k + 1) if k % 2 == 0 else 0) for k in range(n)], caida=0.5)


def campana(f, d, indice=3.0, razon=3.5):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t + indice * np.exp(-t * 4) * np.sin(2 * np.pi * f * razon * t))
    return (s * np.exp(-t * 2.2)).astype(np.float32)


def piano_electrico(f, d):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t * 9) * np.sin(2 * np.pi * f * t)) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3)
    return (s * np.exp(-t * 1.6) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))).astype(np.float32)


def marimba(f, d):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 18) + 0.1 * np.sin(2 * np.pi * 10 * f * t) * np.exp(-t * 40)
    return (s * np.exp(-t * 6)).astype(np.float32)


def cuerda_pulsada(f, d, brillo=0.5):
    """Karplus-Strong vectorizado por bloques: guitarra o pizzicato."""
    n = max(2, int(SR / f))
    total = int(d * SR)
    y = np.zeros(total + n + 1, np.float32)
    y[:n] = _RNG.uniform(-1, 1, n).astype(np.float32)
    y[:n] = brillo * y[:n] + (1 - brillo) * np.convolve(y[:n], np.ones(4) / 4, "same")
    k = n
    while k < total:
        e = min(k + n, total)
        y[k:e] = 0.996 * 0.5 * (y[k - n:e - n] + y[k - n - 1:e - n - 1] if k - n - 1 >= 0 else y[k - n:e - n] * 2)
        k = e
    return y[:total]


def colchon(notas, d, ataque=0.9):
    s = sum(aditiva(hz(n) * (1 + det), d, [1, .4, .2, .1], caida=0.05) for n in notas for det in (-0.004, 0.004))
    return (s * env(d, a=ataque, dec=2.0, sus=0.8, rel=min(1.2, d / 2))).astype(np.float32)


def ruido(d, decay, suave=1):
    x = _RNG.standard_normal(int(d * SR)).astype(np.float32)
    if suave > 1:
        x = np.convolve(x, np.ones(suave) / suave, "same").astype(np.float32)
    return (x * np.exp(-_t(d) * decay)).astype(np.float32)


def bombo(d=0.35):
    t = _t(d)
    return (np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-t * 28)) / SR) * np.exp(-t * 9)).astype(np.float32)


def caja(d=0.2):
    t = _t(d)
    return (0.6 * ruido(d, 22) + 0.5 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)).astype(np.float32)


def palmas():
    x = np.zeros(int(0.18 * SR), np.float32)
    for k, g in enumerate((0.6, 0.8, 1.0)):
        r = ruido(0.12, 30, 2)
        i = int(k * 0.011 * SR)
        x[i:i + len(r)] += r[: len(x) - i] * g
    return x * 0.5


def platillo(d=0.06, decay=60):
    return np.diff(ruido(d, decay), prepend=0).astype(np.float32) * 0.6


def tom(f=110, d=0.4):
    t = _t(d)
    return (np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * np.exp(-t * 20))) / SR) * np.exp(-t * 7)).astype(np.float32)


def conga(f=220, d=0.25):
    t = _t(d)
    return (np.sin(2 * np.pi * np.cumsum(f * (1 + 0.3 * np.exp(-t * 40))) / SR) * np.exp(-t * 14)).astype(np.float32)


def bajo(f, d):
    return (aditiva(f, d, [1, .35, .12]) * env(d, a=0.01, dec=0.25, sus=0.5, rel=0.05)).astype(np.float32)


def metal(f, d, brillo=0.82):
    """Metales: sierra con brillo que se abre al atacar."""
    return (sierra(f, d, 12, brillo) * env(d, a=0.04, dec=0.25, sus=0.75, rel=0.08) * 0.5).astype(np.float32)


class Pista:
    def __init__(self, dur):
        self.b = np.zeros(int((dur + 3) * SR), np.float32)

    def pon(self, t, x, g=1.0):
        i = int(t * SR)
        e = min(len(self.b), i + len(x))
        if e > i:
            self.b[i:e] += x[: e - i] * g

    def fin(self, dur):
        x = self.b[: int(dur * SR)]
        return (x / (np.max(np.abs(x)) * 1.12 + 1e-9)).astype(np.float32)


def _acorde(raiz, tipo="M"):
    return [raiz, raiz + (3 if tipo == "m" else 4), raiz + 7] + ([raiz + 10] if tipo == "7" else []) + ([raiz + 11] if tipo == "M7" else [])


# ---------- v3 (regla 227): capas comunes que enriquecen cada cortina ----------

def sub(f, d):
    """Subgrave senoidal: da cuerpo en parlantes grandes sin ensuciar la voz."""
    return (np.sin(2 * np.pi * f * _t(d)) * env(d, a=0.02, dec=0.6, sus=0.7, rel=0.15)).astype(np.float32)


def platillo_invertido(d):
    """Platillo al revés: el «whoosh» que crece hasta el golpe."""
    x = np.diff(_RNG.standard_normal(int(d * SR)).astype(np.float32), prepend=0) * 0.5
    return (x * np.linspace(0, 1, len(x)) ** 2.2).astype(np.float32)


def _capas(P, acs, b, cierre, voz, pad=True, gpad=0.07):
    """Colchón armónico, subgrave, contramelodía en contratiempo, floreo ascendente y brillo en el golpe final."""
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        if pad:
            P.pon(t0, colchon(_acorde(r, ty), 4 * b + 0.25, 0.35), gpad)
        P.pon(t0, sub(hz(r - 24), 4 * b * 0.95), 0.16)
        tonos = _acorde(r + 12, ty)
        for q, n in ((1.5, tonos[1]), (2.75, tonos[2]), (3.5, tonos[-1])):
            P.pon(t0 + q * b, voz(hz(n), b * 0.9), 0.07)
    tf = len(acs) * 4 * b
    base = _acorde(cierre[0], cierre[1])[:3]
    asc = sorted({n + o for n in base for o in (0, 12, 24)})[:8]
    for i, n in enumerate(asc):                                              # floreo que sube al golpe final
        P.pon(tf - b + i * b / 8, voz(hz(n + 12), 0.35), 0.05 + 0.008 * i)
    P.pon(tf - 1.5 * b, platillo_invertido(1.5 * b), 0.22)
    P.pon(tf, campana(hz(base[0] + 24), 3.2, 1.0, 2.0), 0.1)                # brillo
    P.pon(tf, sub(hz(base[0] - 24), 2.4), 0.3)


def _reverb(x, seg=1.9, mezcla=0.2):
    """Sala sintética: ruido con caída exponencial, filtrado, por convolución FFT."""
    ir = _RNG.standard_normal(int(seg * SR)).astype(np.float32) * np.exp(-_t(seg) * 3.6).astype(np.float32)
    ir = np.convolve(ir, np.ones(5) / 5, "same").astype(np.float32)
    ir[: int(0.012 * SR)] = 0                                                # predelay 12 ms
    n = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    hum = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)].astype(np.float32)
    hum *= (np.std(x) / (np.std(hum) + 1e-9))
    return (x + mezcla * hum).astype(np.float32)


def _mezcla(x, final):
    """Whoosh de entrada, sala, calidez, saturación suave, cola larga en la salida y volumen parejo."""
    pre = platillo_invertido(0.7) * 0.35
    x = np.concatenate([pre, x]).astype(np.float32)
    if final:
        x = np.concatenate([x, np.zeros(int(1.2 * SR), np.float32)])
    x = _reverb(x, 2.2 if final else 1.6, 0.24 if final else 0.18)
    calido = np.convolve(x, np.ones(36) / 36, "same").astype(np.float32)    # realce de graves (~600 Hz)
    x = x + 0.22 * calido
    x = np.tanh(1.5 * x / (np.max(np.abs(x)) + 1e-9)) / np.tanh(1.5)        # saturación de cinta suave
    cola = int((1.4 if final else 0.5) * SR)
    x[-cola:] *= np.linspace(1, 0, cola) ** 1.5
    return (0.89 * x / (np.max(np.abs(x)) + 1e-9)).astype(np.float32)


# ---------- una función por programa: (final=False) entrada, (final=True) salida ----------

def _pulso(final):
    b = 60 / 128
    P = Pista(16)
    acs = [(60, "M"), (67, "M"), (69, "m"), (65, "M")] if not final else [(65, "M"), (67, "M"), (60, "M")]
    motivo = [72, 76, 79, 84, 79, 76, 77, 79] if not final else [77, 79, 84]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for q in range(4):
            P.pon(t0 + q * b, bombo(), 0.55)
            P.pon(t0 + q * b + b / 2, platillo(), 0.25)
            P.pon(t0 + q * b, bajo(hz(r - 24), b * 0.9), 0.5)
        for q, n in enumerate(_acorde(r, ty) * 3):
            if q < 8:
                P.pon(t0 + q * b / 2, cuerda_pulsada(hz(n + 12), 0.4, 0.8), 0.22)
        P.pon(t0, campana(hz(motivo[(2 * k) % len(motivo)]), 1.2), 0.35)
        P.pon(t0 + 2 * b, campana(hz(motivo[(2 * k + 1) % len(motivo)]), 1.2), 0.3)
    tf = len(acs) * 4 * b
    for n in _acorde(60) + [72, 76]:
        P.pon(tf, campana(hz(n + 12), 2.4, 2.0), 0.22)
    P.pon(tf, bombo(), 0.7)
    _capas(P, acs, b, (60, "M"), lambda f, d: campana(f, d, 1.5, 2.0), pad=True)
    return P.fin(tf + 2.4)


def _eco(final):
    b = 60 / 100
    P = Pista(16)
    acs = [(62, "M7"), (59, "m"), (64, "m"), (57, "7")] if not final else [(64, "m"), (57, "7"), (62, "M7")]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for n in _acorde(r, ty):
            P.pon(t0, piano_electrico(hz(n), 4 * b), 0.16)
            P.pon(t0 + 2.66 * b, piano_electrico(hz(n), 1.3 * b), 0.09)
        for q in range(4):
            P.pon(t0 + q * b, bajo(hz(r - 24 + (0, 7, 12, 7)[q]), b * 0.85), 0.5)
            P.pon(t0 + q * b + 0.66 * b, platillo(0.05, 70), 0.3)     # swing
            P.pon(t0 + q * b, platillo(0.08, 45), 0.18)
            if q in (1, 3):
                P.pon(t0 + q * b, caja(0.12), 0.18)
        P.pon(t0, bombo(), 0.4)
        mel = [74, 76, 78, 81] if k % 2 == 0 else [81, 78, 76, 74]
        for q, n in enumerate(mel):
            P.pon(t0 + q * b + (0.1 if q % 2 else 0), piano_electrico(hz(n + 12), b), 0.2)
    tf = len(acs) * 4 * b
    for n in _acorde(62, "M7") + [74, 78]:
        P.pon(tf, piano_electrico(hz(n), 2.6), 0.15)
    _capas(P, acs, b, (62, "M7"), piano_electrico, pad=False)
    return P.fin(tf + 2.6)


def _politica(final):
    b = 60 / 104
    P = Pista(16)
    acs = [(57, "m"), (53, "M"), (60, "M"), (55, "M")] if not final else [(53, "M"), (55, "M"), (60, "M")]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for n in _acorde(r, ty):
            P.pon(t0, metal(hz(n), 1.6 * b), 0.2)
            P.pon(t0 + 2.5 * b, metal(hz(n), 0.45 * b), 0.16)
            P.pon(t0 + 3 * b, metal(hz(n), 0.9 * b), 0.18)
        P.pon(t0, tom(70, 0.8), 0.6)
        P.pon(t0 + 2 * b, tom(70, 0.6), 0.45)
        for q in range(4):
            P.pon(t0 + q * b, bajo(hz(r - 24), b * 0.9), 0.45)
            P.pon(t0 + q * b + b / 2, caja(0.08), 0.12)
        P.pon(t0, colchon([r + 12, r + 16 if ty == "M" else r + 15], 4 * b, 0.4), 0.12)
    tf = len(acs) * 4 * b
    for n in _acorde(60) + [72]:
        P.pon(tf, metal(hz(n), 2.4, 0.86), 0.22)
    P.pon(tf, tom(65, 1.2), 0.7)
    _capas(P, acs, b, (60, "M"), lambda f, d: metal(f, d, 0.9), pad=False)
    return P.fin(tf + 2.4)


def _emprende(final):
    b = 60 / 118
    P = Pista(16)
    acs = [(64, "M"), (71, "M"), (61, "m"), (69, "M")] if not final else [(69, "M"), (71, "M"), (64, "M")]
    rasgueo = [0, 1, 1.5, 2.5, 3, 3.5]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for j, q in enumerate(rasgueo):
            for i, n in enumerate(_acorde(r - 12, ty) + [r]):
                P.pon(t0 + q * b + i * (0.012 if j % 2 == 0 else -0.008) + 0.03, cuerda_pulsada(hz(n), b * 1.4, 0.55), 0.13)
        for q in range(4):
            P.pon(t0 + q * b, bombo(0.3), 0.45 if q % 2 == 0 else 0.25)
            if q % 2 == 1:
                P.pon(t0 + q * b, palmas(), 0.6)
            P.pon(t0 + q * b + b / 2, platillo(0.05, 70), 0.2)
        mel = [76, 78, 80, 83] if k < 2 else [83, 80, 78, 80]
        for q, n in enumerate(mel):
            P.pon(t0 + q * b, campana(hz(n), b * 1.2, 1.2, 2.0), 0.16)
    tf = len(acs) * 4 * b
    for n in _acorde(52) + [64, 68]:
        P.pon(tf, cuerda_pulsada(hz(n), 2.4, 0.6), 0.2)
    P.pon(tf, palmas(), 0.7)
    _capas(P, acs, b, (52, "M"), lambda f, d: cuerda_pulsada(f, d, 0.7), pad=True)
    return P.fin(tf + 2.4)


def _tecno(final):
    b = 60 / 124
    s = b / 4
    P = Pista(16)
    acs = [(53, "m"), (49, "M"), (56, "M"), (51, "M")] if not final else [(49, "M"), (51, "M"), (53, "m")]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        notas = _acorde(r + 12, ty) + [r + 24]
        for q in range(16):
            n = notas[(q * 3) % len(notas)] + (12 if q % 8 == 7 else 0)
            P.pon(t0 + q * s, cuadrada(hz(n), s * 0.9) * env(s * 0.9, 0.002, 0.05, 0.3, 0.01), 0.18)
        for q in range(4):
            P.pon(t0 + q * b, bombo(0.3), 0.6)
            P.pon(t0 + q * b + b / 2, platillo(0.12, 25), 0.22)   # platillo abierto
            P.pon(t0 + q * b + b / 4, platillo(0.04, 80), 0.12)
            P.pon(t0 + q * b + b / 2, sierra(hz(r - 12), b / 2, 8, 0.7) * env(b / 2, 0.01, 0.1, 0.4, 0.02), 0.25)
        c = colchon(_acorde(r, ty), 4 * b, 0.2)
        c *= (0.55 + 0.45 * (1 - np.exp(-((np.arange(len(c)) / SR) % b) * 9))).astype(np.float32)  # «bombeo»
        P.pon(t0, c, 0.12)
    tf = len(acs) * 4 * b
    P.pon(tf, colchon(_acorde(53, "m") + [65], 2.6, 0.05), 0.25)
    P.pon(tf, bombo(), 0.7)
    _capas(P, acs, b, (53, "m"), lambda f, d: cuadrada(f, d) * env(d, 0.002, 0.08, 0.3, 0.02), pad=False)
    return P.fin(tf + 2.6)


def _mundo(final):
    b = 60 / 110
    e = b / 2
    P = Pista(16)
    acs = [(67, "M"), (62, "M"), (64, "m"), (60, "M")] if not final else [(60, "M"), (62, "M"), (67, "M")]
    sinc = [0, 1.5, 3, 4, 5.5, 6, 7]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        tonos = _acorde(r, ty) + [r + 12]
        for i, q in enumerate(sinc):
            P.pon(t0 + q * e, marimba(hz(tonos[i % len(tonos)] + 12), 0.5), 0.3)
        for q in range(8):
            P.pon(t0 + q * e, ruido(0.07, 50, 3), 0.1)                     # shaker
            P.pon(t0 + q * e, conga(330 if q % 3 == 0 else 220), 0.3 if q in (2, 3, 6) else 0.15)
        P.pon(t0, bombo(0.3), 0.45)
        P.pon(t0 + 2.5 * b, bombo(0.3), 0.35)
        for q in (0, 1.5, 2, 3.5):
            P.pon(t0 + q * b, bajo(hz(r - 24), b * 0.5), 0.45)
    tf = len(acs) * 4 * b
    for n in _acorde(67) + [79, 83]:
        P.pon(tf, marimba(hz(n), 1.4), 0.3)
        P.pon(tf + 0.12, marimba(hz(n + 12), 1.2), 0.18)
    _capas(P, acs, b, (67, "M"), marimba, pad=True)
    return P.fin(tf + 2.0)


def _ciencia(final):
    b = 60 / 84
    P = Pista(18)
    acs = [(60, "M7"), (64, "m"), (65, "M7"), (67, "M")] if not final else [(65, "M7"), (67, "M"), (60, "M7")]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        P.pon(t0, colchon(_acorde(r - 12, ty), 4 * b + 1.0, 0.9), 0.22)
        for q, n in enumerate([84, 88, 91, 86] if k % 2 == 0 else [91, 88, 86, 83]):
            P.pon(t0 + q * b + (0.25 if q % 2 else 0), campana(hz(n), 2.2, 1.5, 2.0), 0.16)
        P.pon(t0, bajo(hz(r - 24), 3.6 * b) * 0.6, 0.35)
        P.pon(t0 + 2 * b, ruido(0.8, 3, 12) * 0.25, 0.12)                  # brisa
    tf = len(acs) * 4 * b
    P.pon(tf, colchon(_acorde(48, "M7") + [67], 3.0, 0.3), 0.3)
    for i, n in enumerate([84, 88, 91, 96]):
        P.pon(tf + i * 0.12, campana(hz(n), 2.4, 1.2, 2.0), 0.14)
    _capas(P, acs, b, (48, "M7"), lambda f, d: campana(f, d, 1.2, 2.0), pad=False)
    return P.fin(tf + 3.0)


def _deportes(final):
    b = 60 / 150
    P = Pista(14)
    acs = [(69, "M"), (64, "M"), (66, "m"), (62, "M")] if not final else [(62, "M"), (64, "M"), (69, "M")]
    riff = [0, 0, 7, 0, 10, 0, 7, 5]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for q, iv in enumerate(riff):
            P.pon(t0 + q * b / 2, metal(hz(r - 12 + iv), b * 0.45, 0.88), 0.22)
        for n in _acorde(r, ty):
            P.pon(t0, metal(hz(n), 1.8 * b, 0.9), 0.14)
        for q in range(4):
            P.pon(t0 + q * b, bombo(0.3), 0.7)
            P.pon(t0 + q * b, tom(90, 0.3), 0.3 if q % 2 == 0 else 0)
            if q % 2 == 1:
                P.pon(t0 + q * b, caja(0.18), 0.45)
                P.pon(t0 + q * b, palmas(), 0.4)
            P.pon(t0 + q * b + b / 2, platillo(0.06, 50), 0.25)
    tf = len(acs) * 4 * b
    multitud = ruido(tf + 2.0, 0.2, 40)
    multitud *= np.minimum(np.arange(len(multitud)) / (1.5 * SR), 1).astype(np.float32)
    P.pon(0, multitud, 0.25)                                                 # estadio
    for n in _acorde(57) + [69, 73]:
        P.pon(tf, metal(hz(n), 2.0, 0.92), 0.22)
    P.pon(tf, bombo(), 0.9)
    P.pon(tf, platillo(1.4, 2.5), 0.3)
    _capas(P, acs, b, (57, "M"), lambda f, d: metal(f, d, 0.92), pad=True)
    return P.fin(tf + 2.0)


def _naval(final):
    b = 60 / 112
    P = Pista(16)
    acs = [(58, "M"), (65, "M"), (55, "m"), (63, "M")] if not final else [(63, "M"), (65, "M"), (58, "M")]
    clarin = [70, 74, 77, 82, 77, 74, 77, 70] if not final else [77, 82, 86]
    for k, (r, ty) in enumerate(acs):
        t0 = k * 4 * b
        for q in range(4):
            P.pon(t0 + q * b, bombo(0.3), 0.5 if q % 2 == 0 else 0.3)
            P.pon(t0 + q * b, bajo(hz(r - 24 + (0, 7)[q % 2]), b * 0.8), 0.45)
            P.pon(t0 + q * b + b / 2, caja(0.1), 0.22)
        for i in range(6):                                                   # redoble
            P.pon(t0 + 3 * b + i * b / 6, caja(0.08), 0.14 + 0.03 * i)
        for n in _acorde(r, ty):
            P.pon(t0, metal(hz(n - 12), 3.5 * b, 0.78), 0.12)
        for q in range(2):
            n = clarin[(2 * k + q) % len(clarin)]
            P.pon(t0 + q * 2 * b, metal(hz(n), 1.6 * b, 0.9), 0.24)
    tf = len(acs) * 4 * b
    for n in _acorde(58) + [70, 74]:
        P.pon(tf, metal(hz(n), 2.4, 0.86), 0.2)
    P.pon(tf, tom(60, 1.2), 0.7)
    P.pon(tf, platillo(1.2, 3), 0.2)
    _capas(P, acs, b, (58, "M"), lambda f, d: metal(f, d, 0.9), pad=True)
    return P.fin(tf + 2.4)


PROGRAMAS = {"pulso": _pulso, "eco": _eco, "politica": _politica, "emprende": _emprende, "tecno": _tecno,
             "mundo": _mundo, "ciencia": _ciencia, "deportes": _deportes, "naval": _naval,
             "panoramas": _mundo, "vidaplena": _ciencia, "bolsillo": _eco, "historias": _ciencia, "ciudad": _mundo,
             "mineria": _deportes, "marchile": _naval, "comunidad": _mundo}   # 14-12-2026 (regla 335): respaldos de los programas nuevos
# 13-12-2026 (regla 270): respaldo; la cortina real está en datos/radio/cortinas/panoramas-*.mp3


def cortina(final=False, prog_id="pulso"):
    return _mezcla(PROGRAMAS.get(prog_id, _pulso)(final), final)


if __name__ == "__main__":
    import subprocess, sys, os
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cortinas"
    os.makedirs(carpeta, exist_ok=True)
    for k in PROGRAMAS:
        for fin in (False, True):
            x = cortina(fin, k)
            crudo = f"{carpeta}/{k}-{'salida' if fin else 'entrada'}.f32"
            x.tofile(crudo)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo, "-b:a", "96k",
                            crudo.replace(".f32", ".mp3")], check=True)
            os.remove(crudo)
            print(k, "salida" if fin else "entrada", round(len(x) / SR, 1), "s")
