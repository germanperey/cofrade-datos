"""Regla 339: prueba real del Plan C2 en el sitio publicado. Abre la edición con ?voz=local (Whisper dentro del aparato), le habla al
micrófono falso de Chromium con frases grabadas por edge-tts y revisa que la voz obedezca. Escribe el resultado en oido_local.json."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
HOY = os.environ.get("HOY") or time.strftime("%Y-%m-%d")
URL = f"https://www.cofrad.es/edicion/{HOY}?voz=diag"
MODELOS = (os.environ.get("MODELOS") or "auto").split(",")
NUM = ["uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho"]
FRASES = [("indice_" + n, "índice " + n, i) for i, n in enumerate(NUM)] if os.environ.get("TODAS") else [("indice_tres", "índice tres", 2), ("indice_cinco", "índice cinco", 4)]
UA = {"pc": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
      "movil": "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"}

def wav(nombre, texto):
    mp3, w = f"/tmp/{nombre}.mp3", f"/tmp/{nombre}.wav"
    subprocess.run(["edge-tts", "--voice", "es-CL-CatalinaNeural", "--text", texto, "--write-media", mp3], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=mono", "-i", mp3,
                    "-f", "lavfi", "-t", "4", "-i", "anullsrc=r=48000:cl=mono", "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1,aresample=48000",
                    "-ac", "1", "-sample_fmt", "s16", w], check=True)
    return w

async def caso(p, aparato, nombre, texto, esperado, modelo="auto"):
    w = wav(nombre, texto)
    b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={w}", "--autoplay-policy=no-user-gesture-required"])
    movil = aparato == "movil"
    ctx = await b.new_context(viewport={"width": 412 if movil else 1280, "height": 900}, user_agent=UA[aparato], is_mobile=movil, has_touch=movil, locale="es-CL", permissions=["microphone"])
    await ctx.add_init_script("window.__dichos=[];(function(){var o=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=function(u){window.__dichos.push(u.text);return o(u)}})();try{window.SpeechRecognition=undefined;window.webkitSpeechRecognition=undefined}catch(e){}")
    pg = await ctx.new_page(); errores = []; pg.on("pageerror", lambda e: errores.append(str(e)[:200]))
    descargas = []
    pg.on("response", lambda r: descargas.append([r.url.split("cofrad.es")[-1][:90], r.status]) if "/oido-local/" in r.url else None)
    t0 = time.time()
    oidos = []
    async def resp(r):
        if "/oido?" in r.url:
            try: oidos.append([r.status, (await r.text())[:120]])
            except Exception: pass
    pg.on("response", resp)
    await pg.goto(URL + ("" if modelo == "nube" else "&voz=local" + ("" if modelo == "auto" else "&voz=" + modelo)), wait_until="load", timeout=120000); await pg.wait_for_timeout(3000)
    await pg.click(".cn-voz-play"); await pg.wait_for_timeout(4000)
    await pg.click('[data-a="hablar"]')
    ok = False; est = {}
    for _ in range(60):
        await pg.wait_for_timeout(1000)
        est = await pg.evaluate("__cnVozAPI.estado()")
        if est.get("i") == esperado: ok = True; break
    diag = await pg.evaluate("(document.getElementById('cnVozDiag')||{}).textContent||''")
    dichos = await pg.evaluate("window.__dichos.slice(-5)")
    await b.close()
    return {"oidos": oidos, "modelo": modelo, "aparato": aparato, "frase": texto, "ok": ok, "segundos": round(time.time() - t0, 1), "estado": est, "diag": diag, "dichos": dichos, "descargas": descargas[:12], "errores": errores}

async def main():
    res = []
    async with async_playwright() as p:
        for modelo in MODELOS:
            for aparato in (("pc",) if modelo != "auto" else ("pc", "movil")):
                for n, t, e in FRASES:
                    r = await caso(p, aparato, n, t, e, modelo); res.append(r)
                    oy = [x for x in r["diag"].split("\n") if "entendí" in x]
                    print(modelo, aparato, t, "OK" if r["ok"] else "FALLA", r["segundos"], "s", oy[-1:], "oido:", r["oidos"][-2:], flush=True)
    json.dump(res, open("oido_local.json", "w"), ensure_ascii=False, indent=1)
    print("RESUMEN:", sum(r["ok"] for r in res), "de", len(res))
    sys.exit(0 if all(r["ok"] for r in res) else 1)
asyncio.run(main())
