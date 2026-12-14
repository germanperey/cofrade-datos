"""Regla 332: manda frases habladas (voces de Microsoft) a /oido de www.cofrad.es y muestra qué entendió Whisper."""
import asyncio, json, subprocess, time, urllib.request, urllib.error
import edge_tts

SITIO = "https://www.cofrad.es"
FRASES = [("es", "es-CL-LorenzoNeural", "índice uno"), ("es", "es-CL-CatalinaNeural", "índice de economía"),
          ("es", "es-MX-JorgeNeural", "comenta qué pasó con Warren Buffett"), ("es", "es-CL-LorenzoNeural", "pasa a deportes"),
          ("es", "es-CL-CatalinaNeural", "sigue"), ("es", "es-CL-LorenzoNeural", "para"),
          ("en", "en-US-GuyNeural", "go to sports"), ("pt", "pt-BR-AntonioNeural", "índice dois")]


async def hablar(v, t, ruta):
    await edge_tts.Communicate(t, v).save(ruta)


for i, (l, v, t) in enumerate(FRASES):
    asyncio.run(hablar(v, t, f"/tmp/f{i}.mp3"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"/tmp/f{i}.mp3", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", f"/tmp/f{i}.wav"], check=True)
    b = open(f"/tmp/f{i}.wav", "rb").read()
    q = urllib.request.Request(f"{SITIO}/oido?l={l}", data=b, method="POST", headers={"Content-Type": "audio/wav", "Origin": SITIO})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(q, timeout=40)
        cuerpo, est = r.read().decode(), r.status
    except urllib.error.HTTPError as e:
        cuerpo, est = e.read().decode()[:200], e.code
    except Exception as e:  # noqa: BLE001
        cuerpo, est = str(e)[:200], "error"
    print(json.dumps({"idioma": l, "dijo": t, "estado": est, "respuesta": cuerpo, "segundos": round(time.time() - t0, 2), "bytes": len(b)}, ensure_ascii=False))
    time.sleep(1.5)
