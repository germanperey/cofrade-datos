import asyncio, json, subprocess, sys, os
from PIL import Image
from playwright.async_api import async_playwright
CAP = {"portada": ("La edición de hoy", "Todo Chile en una página"),
       "indicadores": ("Economía", "Cada cifra, con su fuente"),
       "crecimiento": ("Economía", "Lo que proyectan las instituciones"),
       "congreso": ("Política", "Voto a voto, partido por partido"),
       "conflictos": ("Mundo", "Los conflictos, en mapas al día"),
       "industrias": ("Chile que viene", "Industrias, región por región"),
       "eventos": ("Emprendimiento", "Ferias y concursos de hoy"),
       "clima": ("Tierra", "Pronóstico 7 días en 10 ciudades"),
       "oleaje": ("Mar", "Oleaje y mareas en los puertos"),
       "vuelos": ("Cielo", "Cada vuelo del día"),
       "deportes": ("Deportes", "Tablas y resultados"),
       "horoscopo": ("Y más", "Horóscopo, ciencia y astronomía"),
       "efemerides": ("Historia", "Un día como hoy, en Chile y el mundo")}
ORD60 = ["portada", "indicadores", "congreso", "conflictos", "industrias", "eventos", "clima", "oleaje", "vuelos", "efemerides", "deportes", "horoscopo"]
ORD30 = ["indicadores", "congreso", "eventos", "clima", "oleaje", "deportes"]
def items(orden):
    out = []
    for k in orden:
        w, h = Image.open(f"{k}.jpg").size
        out.append({"f": f"{k}.jpg", "r": h / w, "k": CAP[k][0], "t": CAP[k][1]})
    return out
async def escena(pg, nombre, esc, T, salida, cfg=None, solo=None):
    if cfg: await pg.evaluate(f"config({json.dumps(cfg[0])},{cfg[1]})")
    W, H = pg.viewport_size["width"], pg.viewport_size["height"]
    n = int(round(T * 30))
    if solo is not None:
        for t in solo:
            await pg.evaluate(f"pintar('{esc}',{t},{T})"); await pg.wait_for_timeout(120)
            await pg.screenshot(path=f"prueba-{nombre}-{t}.jpg", type="jpeg", quality=90)
        return
    tmp = salida + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-",
                           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", "-s", f"{W}x{H}", "-f", "mp4", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        await pg.evaluate(f"pintar('{esc}',{i/30},{T})")
        if i == 0: await pg.wait_for_timeout(300)
        ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
    ff.stdin.close(); ff.wait()
    if ff.returncode == 0: os.replace(tmp, salida); print("ok", salida, n, "cuadros")
async def main():
    modo = sys.argv[1]  # prueba | todo
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for v, (W, H) in (("h", (1920, 1080)), ("v", (1080, 1920))):
            pg = await b.new_page(viewport={"width": W, "height": H})
            await pg.goto(f"file:///home/claude/trailer/g/escena.html?v={1 if v=='v' else 0}"); await pg.wait_for_timeout(600)
            it60, it30 = items(ORD60), items(ORD30)
            if modo == "prueba":
                await escena(pg, f"logo-{v}", "logo", 4, None, solo=[2.5])
                await escena(pg, f"mon-{v}", "montaje", 24, None, (it60, 2), solo=[1.0, 7.0, 15.0])
                await escena(pg, f"fin-{v}", "cierre", 10, None, solo=[4.0])
            else:
                if v == "h":
                    await escena(pg, "", "montaje", 24, "g_mon_h.mp4", (it60, 2))
                else:
                    await escena(pg, "", "montaje", 12, "g_mon_v.mp4", (it30, 2))
            await pg.close()
        await b.close()
asyncio.run(main())
