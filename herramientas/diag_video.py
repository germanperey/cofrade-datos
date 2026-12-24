"""Diagnóstico del video del resumen en el sitio real (regla 556). Abre la edición en cada idioma como un teléfono,
toca «Resumen» y anota cada 2 segundos el estado del video y de la barra. Solo informa."""
import asyncio, sys, json
from playwright.async_api import async_playwright
F = sys.argv[1]
ST = """(()=>{var vs=[...document.querySelectorAll('.cn-vid video')],w=[...document.querySelectorAll('.cn-vid')],r=[...document.querySelectorAll('.cn-res')];
var v=vs[0];return {lang:document.documentElement.lang,nvid:vs.length,nres:r.length,nmedia:document.querySelectorAll('audio,video').length,
src:v&&v.currentSrc.split('/').pop(),t:v&&+v.currentTime.toFixed(1),dur:v&&v.duration,paused:v&&v.paused,rs:v&&v.readyState,ns:v&&v.networkState,
err:v&&v.error&&v.error.code,vhid:w.map(x=>x.hidden),barra:[...document.querySelectorAll('.cn-res-t')].map(x=>x.textContent),
tit:[...document.querySelectorAll('.cn-res-tit')].map(x=>x.textContent)}})()"""
async def uno(p, l):
    b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    c = await b.new_context(viewport={"width": 412, "height": 900}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36")
    pg = await c.new_page(); log = []
    pg.on("console", lambda m: log.append(f"consola[{m.type}] {m.text[:160]}") if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: log.append("ERROR JS " + str(e)[:200]))
    pg.on("request", lambda q: log.append("pide " + q.url.split('cofrad.es')[-1][:90]) if "/video/" in q.url or "/audio/" in q.url else None)
    pg.on("response", lambda q: log.append(f"recibe {q.status} " + q.url.split('cofrad.es')[-1][:90]) if "/video/" in q.url or "/audio/" in q.url else None)
    await pg.add_init_script(f"try{{localStorage.setItem('cofrade-idioma','{l}')}}catch(e){{}}")
    await pg.goto(f"https://www.cofrad.es/edicion/{F}", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6000)
    print(f"\n===== {l} antes de tocar:", json.dumps(await pg.evaluate(ST), ensure_ascii=False))
    ok = await pg.evaluate("(()=>{var b=[...document.querySelectorAll('button')].filter(x=>/^(Resumen|Summary|Résumé|Resumo|Zusammenfassung)$/.test(x.textContent.trim())&&!x.closest('.cn-res'));if(b[0])b[0].click();return b.length})()")
    print("botones Resumen:", ok)
    for i in range(6):
        await pg.wait_for_timeout(2000)
        print(f"  {2*(i+1)}s", json.dumps(await pg.evaluate(ST), ensure_ascii=False))
    await pg.screenshot(path=f"diag-video-{l}.png")
    print("\n".join(log[-25:]))
    await b.close()
async def cambio(p):
    """Como Germán el 23-12: el resumen suena en español y se cambia de idioma con la página abierta."""
    b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    c = await b.new_context(viewport={"width": 412, "height": 900}, is_mobile=True, has_touch=True)
    pg = await c.new_page()
    await pg.goto(f"https://www.cofrad.es/edicion/{F}", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6000)
    await pg.evaluate("(()=>{var b=[...document.querySelectorAll('button')].filter(x=>/^Resumen$/.test(x.textContent.trim())&&!x.closest('.cn-res'));if(b[0])b[0].click()})()")
    await pg.wait_for_timeout(4000)
    print("\n===== cambio es:", json.dumps(await pg.evaluate(ST), ensure_ascii=False))
    for l in ["en", "fr", "en", "de"]:
        await pg.evaluate(f"document.documentElement.lang='{l}'")
        await pg.wait_for_timeout(5000)
        print(f"  -> {l}", json.dumps(await pg.evaluate(ST), ensure_ascii=False))
    await b.close()
async def main():
    async with async_playwright() as p:
        try: await cambio(p)
        except Exception as e: print("cambio FALLA", e)
        for l in ["en", "fr"]:
            try: await uno(p, l)
            except Exception as e: print(l, "FALLA", e)
asyncio.run(main())
