"""Reglas 332 y 333: prueba real del oído en la nube con el mismo modelo y los mismos ajustes que usa /oido de www.cofrad.es
(Whisper large v3 turbo en Workers AI, audio WAV de 16 kHz, idioma de la página, filtro de silencio). Las frases las dicen voces
de Microsoft, limpias y con ruido de calle o de casa (como un teléfono), en los 5 idiomas. Se llama a la API de Cloudflare con la
llave del repositorio, sin pasar por el sitio: así no se toca la protección del sitio contra robots. Solo a mano."""
import asyncio, base64, json, os, subprocess, sys, time, unicodedata, urllib.request, urllib.error
import edge_tts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from publicar_sitio import CUENTA  # noqa: E402

MODELO = "@cf/openai/whisper-large-v3-turbo"
FRASES = [  # (idioma, voz, lo que dice, palabras que el lector necesita oír)
    ("es", "es-CL-LorenzoNeural", "índice uno", ["indice", "uno|1"]),
    ("es", "es-CL-CatalinaNeural", "índice de economía", ["indice", "economia"]),
    ("es", "es-MX-JorgeNeural", "comenta qué pasó con Warren Buffett", ["paso", "warren", "buf"]),
    ("es", "es-CL-LorenzoNeural", "qué pasó con la CPC", ["paso", "cpc|c p c"]),
    ("es", "es-AR-TomasNeural", "índice tres", ["indice", "tres|3"]),
    ("es", "es-CL-CatalinaNeural", "pasa a deportes", ["deportes"]),
    ("es", "es-CL-LorenzoNeural", "sigue", ["sigue"]),
    ("es", "es-CL-CatalinaNeural", "pausa", ["pausa"]),
    ("en", "en-US-GuyNeural", "index five", ["index", "five|5"]),
    ("en", "en-US-JennyNeural", "what happened with the dollar", ["happened", "dollar"]),
    ("pt", "pt-BR-AntonioNeural", "índice dois", ["indice", "dois|2"]),
    ("fr", "fr-FR-HenriNeural", "sommaire deux", ["sommaire", "deux|2"]),
    ("de", "de-DE-ConradNeural", "Inhalt drei", ["inhalt", "drei|3"]),
]
RUIDOS = {"limpio": None, "calle": "anoisesrc=color=brown:amplitude=0.08", "casa": "anoisesrc=color=pink:amplitude=0.04"}


def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def wav(mp3, ruido, salida):
    if not ruido:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", "adelay=400,apad=pad_dur=0.8", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", salida]
    else:   # la voz un poco más baja, como a medio metro del teléfono, sobre el ruido
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", mp3, "-f", "lavfi", "-i", ruido, "-filter_complex",
               "[0]volume=0.7,adelay=400,apad=pad_dur=0.8[v];[v][1]amix=inputs=2:duration=first:normalize=0", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", salida]
    subprocess.run(cmd, check=True)
    return open(salida, "rb").read()


def whisper(token, audio, lang):
    cuerpo = json.dumps({"audio": base64.b64encode(audio).decode(), "language": lang, "task": "transcribe", "vad_filter": True}).encode()
    q = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CUENTA}/ai/run/{MODELO}", data=cuerpo, method="POST",
                               headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(q, timeout=60) as r:
            j = json.loads(r.read())
        return (j.get("result") or {}).get("text", ""), "ok"
    except urllib.error.HTTPError as e:
        return "", f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"


def main():
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not token:
        print("Falta CLOUDFLARE_API_TOKEN"); return 2
    total = bien = 0
    for i, (l, v, t, claves) in enumerate(FRASES):
        mp3 = f"/tmp/f{i}.mp3"
        asyncio.run(edge_tts.Communicate(t, v).save(mp3))
        for nombre, ruido in RUIDOS.items():
            a = wav(mp3, ruido, f"/tmp/f{i}-{nombre}.wav")
            t0 = time.time(); oyo, est = whisper(token, a, l); ms = round((time.time() - t0) * 1000)
            n = " " + norm(oyo) + " "
            ok = est == "ok" and all(any(k in n for k in c.split("|")) for c in claves)
            total += 1; bien += ok
            print(json.dumps({"idioma": l, "ruido": nombre, "dijo": t, "oyo": oyo.strip(), "entiende": ok, "estado": est, "ms": ms}, ensure_ascii=False))
            if est != "ok" and "HTTP 40" in est:
                print("La llave no sirve para Workers AI: corto la prueba."); return 3
            time.sleep(0.5)
    print(f"RESULTADO: {bien} de {total} frases con las palabras que el lector necesita ({round(100 * bien / max(total, 1))} %)")
    return 0 if bien >= 0.85 * total else 1


if __name__ == "__main__":
    sys.exit(main())
