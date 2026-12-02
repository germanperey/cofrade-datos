"""Música provisional de tráiler (sintetizada, sin derechos de terceros) para el borrador.
Uso: python3 musica.py salida.wav [segundos] [golpe1] [golpe2]
Estructura: piano/cuerdas suaves -> golpe grave en golpe1 -> pulso orquestal -> respiro -> golpe final en golpe2 y acorde."""
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
dur = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
g1 = float(sys.argv[3]) if len(sys.argv) > 3 else 16.0
g2 = float(sys.argv[4]) if len(sys.argv) > 4 else 50.0
n = int(SR * dur)
t = np.arange(n) / SR
L = np.zeros(n); R = np.zeros(n)
rng = np.random.default_rng(7)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def env(a, d, s0, s1):
    e = np.zeros(n); i0, i1 = int(s0 * SR), min(n, int(s1 * SR))
    k = np.arange(i1 - i0) / SR
    e[i0:i1] = np.minimum(1, k / a) * np.minimum(1, (s1 - s0 - k) / d)
    return np.clip(e, 0, 1)

# Acordes (Am, F, C, G) en bloques de 4 s
prog = [[57, 60, 64], [53, 57, 60], [48, 55, 60], [55, 59, 62]]
for b in range(int(np.ceil(dur / 4))):
    s0 = b * 4.0; s1 = min(dur, s0 + 4.4)
    ch = prog[b % 4]
    e = env(0.8, 0.9, s0, s1)
    for j, m in enumerate(ch + [ch[0] - 12]):
        f = hz(m)
        saw = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0015 * j)) / k for k in range(1, 7))
        x = 0.05 * e * saw
        L += x * (0.6 + 0.1 * j); R += x * (0.9 - 0.1 * j)

# Piano suave (notas del acorde arpegiadas) al inicio y en el respiro
def nota(m, s0, amp=0.16):
    i0 = int(s0 * SR); k = np.arange(min(n - i0, int(2.5 * SR))) / SR
    f = hz(m)
    x = amp * np.exp(-k * 2.2) * (np.sin(2 * np.pi * f * k) + 0.3 * np.sin(4 * np.pi * f * k))
    L[i0:i0 + len(k)] += x * 0.8; R[i0:i0 + len(k)] += x
zonas_piano = [(0.4, g1 - 0.5), (g2 - 6, g2 - 0.3)]
for a, z in zonas_piano:
    s = a; i = 0
    while s < z:
        ch = prog[int(s // 4) % 4]
        nota(ch[i % 3] + 12, s); s += 0.5; i += 1

# Golpe grave cinematográfico
def boom(s0, amp=0.9):
    i0 = int(s0 * SR); k = np.arange(min(n - i0, int(4 * SR))) / SR
    f = 55 * np.exp(-k * 1.5) + 30
    x = amp * np.exp(-k * 1.3) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    x += 0.25 * amp * np.exp(-k * 9) * lp(rng.standard_normal(len(k)), 900)
    L[i0:i0 + len(k)] += x; R[i0:i0 + len(k)] += x
# Subida (ruido filtrado que crece) antes de cada golpe
def subida(s1, largo=2.5, amp=0.18):
    i0, i1 = int((s1 - largo) * SR), int(s1 * SR)
    k = np.linspace(0, 1, i1 - i0)
    x = amp * k ** 2 * lp(rng.standard_normal(i1 - i0), 4000)
    L[i0:i1] += x; R[i0:i1] += x[::-1] * 0.9
for g in (g1, g2):
    subida(g); boom(g)
boom(dur - 0.05 if dur < g2 else g2, 0.0)

# Pulso de percusión entre golpe1+1 y el respiro
p0, p1 = g1 + 1.0, g2 - 6.5
s = p0; i = 0
while s < p1:
    i0 = int(s * SR); k = np.arange(int(0.35 * SR)) / SR
    kick = 0.55 * np.exp(-k * 14) * np.sin(2 * np.pi * (48 + 60 * np.exp(-k * 40)) * k)
    L[i0:i0 + len(k)] += kick; R[i0:i0 + len(k)] += kick
    if i % 2 == 1:
        tom = 0.22 * np.exp(-k * 10) * lp(rng.standard_normal(len(k)), 1500)
        L[i0:i0 + len(k)] += tom * 0.7; R[i0:i0 + len(k)] += tom
    # cuerdas en ostinato (corcheas)
    for q in (0, 0.25):
        j0 = int((s + q) * SR); kk = np.arange(int(0.2 * SR)) / SR
        ch = prog[int(s // 4) % 4]; f = hz(ch[0])
        x = 0.06 * np.exp(-kk * 8) * np.sign(np.sin(2 * np.pi * f * kk))
        x = lp(x, 2500)
        L[j0:j0 + len(kk)] += x; R[j0:j0 + len(kk)] += x * 0.8
    s += 0.5; i += 1

# Acorde final sostenido desde golpe2
e = env(0.05, 3.0, g2, dur)
for m in (45, 57, 60, 64, 69):
    f = hz(m); x = 0.07 * e * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 5))
    L += x; R += x

# Reverb simple (eco difuso) y normalización
for d, a in ((0.031, 0.35), (0.047, 0.3), (0.089, 0.22), (0.137, 0.15)):
    k = int(d * SR); L[k:] += a * L[:-k]; R[k:] += a * R[:-k]
fade = env(0.3, 1.5, 0, dur)
st = np.stack([L * fade, R * fade], 1)
st = st / np.max(np.abs(st)) * 0.85
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
print("ok", sys.argv[1], dur, "s")
