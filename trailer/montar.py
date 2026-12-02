"""Monta los dos cortes del tráiler de Cofrade News (60 s 16:9 y 30 s 9:16).
Escenas de cine: si existe ia/esc<N>_<h|v>.mp4 (Higgsfield o Buzzy) se usa; si no, se anima el fotograma clave ia/k1.png
con movimiento de cámara (Ken Burns). Gráficos: g/g_*.mp4 (datos reales de cofrad.es). Voz: voz/t*.wav. Música: musica.py.
Uso: python3 montar.py [h|v|ambos]"""
import os, subprocess, sys
import numpy as np
from PIL import Image

R = os.path.dirname(os.path.abspath(__file__))
IA, G, V, OUT = (os.path.join(R, d) for d in ("ia", "g", "voz", "salida"))
os.makedirs(OUT, exist_ok=True)
FPS = 30
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]

def run(cmd):
    subprocess.run(cmd, check=True)

def ken_burns(img, W, H, dur, c0, c1, salida):
    """c0, c1 = (centro_x, centro_y, alto_del_recorte) en píxeles de la imagen original; interpola con suavizado."""
    if os.path.exists(salida):
        return salida
    src = Image.open(img).convert("RGB"); iw, ih = src.size
    n = int(round(dur * FPS)); asp = W / H
    tmp = salida[:-4] + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-vf", f"fade=in:st=0:d=0.4,fade=out:st={dur-0.4}:d=0.4", *ENC, tmp], stdin=subprocess.PIPE)
    for i in range(n):
        u = i / max(1, n - 1); u = u * u * (3 - 2 * u)  # suavizado
        cx, cy, ch = (a + (b - a) * u for a, b in zip(c0, c1))
        ch = min(ch, ih, iw / asp); cw = ch * asp
        x0 = min(max(cx - cw / 2, 0), iw - cw); y0 = min(max(cy - ch / 2, 0), ih - ch)
        fr = src.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.Resampling.BICUBIC)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode == 0:
        os.replace(tmp, salida)
    return salida

def escena(nombre, v, W, H, dur, c0, c1):
    real = os.path.join(IA, f"{nombre}_{v}.mp4")
    if os.path.exists(real):
        return real, "cine IA"
    return ken_burns(os.path.join(IA, "k1.png"), W, H, dur, c0, c1, os.path.join(OUT, f"kb_{nombre}_{v}.mp4")), "fotograma animado"

# Cortes: (archivo o escena, duración). Coordenadas sobre k1.png (2688x1520).
CORTES = {
    "h": dict(W=1920, H=1080, dur=60, golpes=(17.5, 50), piezas=[
        ("esc1", 6.0, (2120, 600, 800), (1344, 760, 1512)),    # amanecer: cordillera y ciudad, se abre hasta el hombre
        ("esc2", 6.5, (1830, 1060, 560), (1830, 1040, 430)),   # café humeante, acercamiento lento
        ("esc3", 5.0, (900, 420, 760), (880, 380, 560)),       # el rostro con la luz de la mañana
        ("g_logo_h", 4.0), ("g_mon_h", 24.0),
        ("esc4", 4.5, (2120, 1250, 420), (1500, 820, 1180)),   # audífonos en la mesa, se abre al hombre
        ("g_fin_h", 10.0)],
        voces=[("01", 0.4, 1.20), ("02", 6.0, 1.45), ("03", 13.0, 1.40), ("04", 18.6, 1.10),
               ("05", 21.8, 1.15), ("10", 45.8, 1.10), ("11", 50.4, 1.25)]),
    "v": dict(W=1080, H=1920, dur=30, golpes=(6.0, 24.0), piezas=[
        ("esc1", 3.0, (1900, 640, 1250), (1200, 760, 1520)),
        ("esc3", 3.0, (880, 560, 1300), (880, 520, 1050)),
        ("g_logo_v", 2.5), ("g_mon_v", 12.0),
        ("esc4", 3.5, (2150, 1240, 650), (1700, 900, 1380)),
        ("g_fin_v", 6.0)],
        voces=[("01", 0.3, 1.20), ("04", 6.4, 1.10), ("05a", 8.8, 1.20), ("05b", 13.4, 1.20), ("11", 20.7, 1.25)]),
}

def preparar_voces():
    """Recortes del bloque 05 en frases (pausas medidas con silencedetect) para el corte de 30 s."""
    t05 = os.path.join(V, "t05.wav")
    for k, a, b in (("05a", 0.0, 5.10), ("05b", 6.20, 8.05)):
        dst = os.path.join(V, f"t{k}.wav")
        if not os.path.exists(dst):
            run(["ffmpeg", "-v", "error", "-y", "-i", t05, "-ss", str(a), "-to", str(b), "-af", "afade=out:st=%.2f:d=0.08" % (b - a - 0.08), dst])

def montar(v):
    c = CORTES[v]; W, H, dur = c["W"], c["H"], c["dur"]
    clips, tipos = [], []
    for p in c["piezas"]:
        if p[0].startswith("g_"):
            clips.append(os.path.join(G, p[0] + ".mp4")); tipos.append("gráfico")
        else:
            f, t = escena(p[0], v, W, H, p[1], p[2], p[3]); clips.append(f); tipos.append(t)
    # 1) imagen: concatenar (todas 30 fps, yuv420p, mismo tamaño)
    vid = os.path.join(OUT, f"_video_{v}.mp4")
    ins = sum((["-i", f] for f in clips), [])
    fil = "".join(f"[{i}:v]scale={W}:{H},setsar=1,fps={FPS}[v{i}];" for i in range(len(clips)))
    fil += "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[o]"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fil, "-map", "[o]", "-t", str(dur), *ENC, vid + ".tmp.mp4"])
    os.replace(vid + ".tmp.mp4", vid)
    # 2) música (provisional sintetizada, o ia/musica_<v>.mp3 si existe) y voces con su desfase y velocidad
    mus = os.path.join(IA, f"musica_{v}.mp3")
    if not os.path.exists(mus):
        mus = os.path.join(OUT, f"musica_{v}.wav")
        run([sys.executable, os.path.join(R, "musica.py"), mus, str(dur), str(c["golpes"][0]), str(c["golpes"][1])])
    ins = ["-i", mus]; fil = ""; etiquetas = []
    for j, (k, ini, vel) in enumerate(c["voces"], start=1):
        ins += ["-i", os.path.join(V, f"t{k}.wav")]
        ms = int(ini * 1000)
        fil += f"[{j}:a]atempo={vel},aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{j}];"
        etiquetas.append(f"[a{j}]")
    n = len(etiquetas)
    fil += "".join(etiquetas) + f"amix=inputs={n}:normalize=0,volume=1.6[voz];[voz]asplit[voz1][voz2];"
    fil += f"[0:a]aresample=48000,volume=0.55[m];[m][voz1]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=400[md];"
    fil += f"[md][voz2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,apad,atrim=0:{dur},afade=out:st={dur-1.2}:d=1.2[a]"
    aud = os.path.join(OUT, f"_audio_{v}.wav")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fil, "-map", "[a]", "-ar", "48000", aud])
    # 3) unir
    nombre = os.path.join(OUT, f"cofrade-news-trailer-{'60s-16x9' if v == 'h' else '30s-9x16'}.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", "-shortest", nombre + ".tmp.mp4"])
    os.replace(nombre + ".tmp.mp4", nombre)
    print("ok", nombre, "| piezas:", ", ".join(f"{p[0]}={t}" for p, t in zip(c["piezas"], tipos)))

if __name__ == "__main__":
    preparar_voces()
    cual = sys.argv[1] if len(sys.argv) > 1 else "ambos"
    for v in (("h", "v") if cual == "ambos" else (cual,)):
        montar(v)
