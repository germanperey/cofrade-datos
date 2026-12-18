"""Prueba de la regla 408: ¿Emma suena a portugués? Graba las frases de Emma de hoy con cada variante de idioma y mide con
Whisper (reconocimiento de idioma) cuánta probabilidad de portugués tiene cada frase. No publica nada en la radio.
  python3 herramientas/prueba_acento_emma.py AAAA-MM-DD salida/ [variantes=auto,es-MX,es-CL]"""
import asyncio, glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_tts
import edge_idioma

EMMA = "en-US-EmmaMultilingualNeural"
PROGS = ("eco", "emprende", "tecno", "panoramas", "historias")


def frases(t):
    return [f.strip() for f in re.findall(r".+?(?:[.!?…]+(?=\s|$)|$)", t, re.S) if f.strip() and re.search(r"\w", f)]


def lineas(f, tope=30):
    L = []
    for p in PROGS:
        r = f"datos/radio/{f}/{p}.es.json"
        if not os.path.exists(r):
            continue
        for x in json.load(open(r, encoding="utf-8"))["g"]:
            if (x.get("q") if isinstance(x, dict) else x[0]) == "P":
                L += frases(re.sub(r"\bPaloma\b", "Emma", x["t"] if isinstance(x, dict) else x[-1]))
    vistos, out = set(), []
    for t in L:
        if len(t) < 60 and t not in vistos:   # el acento aparece en las frases cortas
            vistos.add(t); out.append(t)
    return out[:tope]


async def grabar(t, ruta, ancla=False):
    for k in range(4):
        try:
            if ancla and len(t) < edge_idioma.CORTA:
                if await asyncio.wait_for(edge_idioma.con_ancla(t, EMMA, ruta, rate="+8%", pitch="+3Hz"), timeout=40):
                    return True
            await asyncio.wait_for(edge_tts.Communicate(t, EMMA, rate="+8%", pitch="+3Hz").save(ruta), timeout=40)
            if os.path.getsize(ruta) > 1200:
                return True
        except Exception as ex:   # noqa: BLE001
            print("reintento", type(ex).__name__, str(ex)[:120], flush=True)
        await asyncio.sleep(2 + 3 * k)
    return False


def main(f, sal, variantes):
    os.makedirs(sal, exist_ok=True)
    L = lineas(f)
    print(f"FRASES DE EMMA: {len(L)}", flush=True)
    grab = {}
    for v in variantes:   # 1) grabar todo primero (Whisper puede tardar en bajar su modelo)
        edge_idioma.fijar(None if v in ("auto", "ancla") else v)
        grab[v] = []
        for i, t in enumerate(L):
            r = os.path.join(sal, f"{v}-{i:03d}.mp3")
            ok = asyncio.run(grabar(t, r, ancla=(v == "ancla")))
            grab[v].append((t, r if ok else None))
            if not ok:
                print(f"  {v} {i}: SIN AUDIO · {t[:60]}", flush=True)
        partes = [r for _, r in grab[v] if r]
        print(f"GRABADAS {v}: {len(partes)} de {len(L)}", flush=True)
        lista = os.path.join(sal, f"{v}.txt")
        open(lista, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in partes))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-ar", "24000", "-ac", "1",
                        "-c:a", "libmp3lame", "-b:a", "64k", os.path.join(sal, f"emma-acento-{v}.mp3")], check=False)
    edge_idioma.fijar(None)
    json.dump({v: [[t, bool(r)] for t, r in g] for v, g in grab.items()}, open(os.path.join(sal, "grabadas.json"), "w"), ensure_ascii=False)
    if os.environ.get("SIN_WHISPER"):
        return
    from faster_whisper import WhisperModel   # 2) medir el idioma de cada frase
    m = WhisperModel("base", device="cpu", compute_type="int8")
    res = {}
    for v, g in grab.items():
        filas = []
        for i, (t, r) in enumerate(g):
            if not r:
                continue
            _, info = m.transcribe(r, language=None, beam_size=1, without_timestamps=True)
            pr = dict(info.all_language_probs or [])
            filas.append({"t": t, "es": round(pr.get("es", 0), 3), "pt": round(pr.get("pt", 0), 3), "top": info.language})
            print(f"  {v} {i}: pt={filas[-1]['pt']:.2f} top={info.language} · {t[:60]}", flush=True)
        malas = [x for x in filas if x["top"] != "es" or x["pt"] >= 0.15]
        res[v] = {"medidas": len(filas), "pt_media": round(sum(x["pt"] for x in filas) / max(1, len(filas)), 3), "sospechosas": len(malas),
                  "peores": sorted(malas, key=lambda x: -x["pt"])[:8]}
        print(f"VARIANTE {v}: {json.dumps({k: res[v][k] for k in ('medidas', 'pt_media', 'sospechosas')})}", flush=True)
    json.dump(res, open(os.path.join(sal, "resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    vs = (sys.argv[3].split("=", 1)[1] if len(sys.argv) > 3 else "auto,es-MX,es-CL").split(",")
    main(sys.argv[1], sys.argv[2], vs)
