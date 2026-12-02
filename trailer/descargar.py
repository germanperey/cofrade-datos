"""Baja las escenas de trailer/fuentes.json a trailer/ia/ (si no están) y arma hojas de revisión en trailer/revision/."""
import json, os, subprocess, urllib.request
from PIL import Image
R = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(R, "fuentes.json")))
os.makedirs(os.path.join(R, "ia"), exist_ok=True); os.makedirs(os.path.join(R, "revision"), exist_ok=True)
for k, u in F.items():
    ext = os.path.splitext(u.split("?")[0])[1] or ".bin"
    dst = os.path.join(R, "ia", k + ext)
    if not os.path.exists(dst):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as o:
                o.write(r.read())
            print("bajado", k, os.path.getsize(dst))
        except Exception as e:
            print("FALLO", k, e)
            if os.path.exists(dst): os.remove(dst)
            continue
    rev = os.path.join(R, "revision", k + ".jpg")
    if os.path.exists(rev):
        continue
    if ext in (".png", ".jpg", ".jpeg", ".webp"):
        im = Image.open(dst).convert("RGB"); print(k, im.size); im.thumbnail((1280, 1280)); im.save(rev, quality=82)
    elif ext in (".mp4", ".mov", ".webm"):
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst], capture_output=True, text=True).stdout or 5)
        cuadros = []
        for i, t in enumerate((0.2, d * 0.35, d * 0.65, max(0, d - 0.2))):
            p = f"/tmp/{k}_{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", dst, "-frames:v", "1", "-vf", "scale=640:-2", p], check=True)
            cuadros.append(Image.open(p))
        w, h = cuadros[0].size
        hoja = Image.new("RGB", (w * 2, h * 2))
        for i, c in enumerate(cuadros):
            hoja.paste(c, ((i % 2) * w, (i // 2) * h))
        hoja.save(rev, quality=80); print(k, "video", round(d, 2), "s")
