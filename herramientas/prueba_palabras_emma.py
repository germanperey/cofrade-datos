"""Regla 417 (prueba): ¿cómo dice Emma las palabras parecidas al inglés («Exacto», «Perfecto», «Correcto»…)? Graba cada palabra con la
forma de hoy (ancla en español) y con variantes, mide con Whisper cuánto suena a inglés y arma muestras para escuchar. No toca la radio.
  python3 herramientas/prueba_palabras_emma.py salida/"""
import asyncio, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_tts
import edge_idioma

EMMA = "en-US-EmmaMultilingualNeural"
# (texto del guion, [(nombre de la variante, idioma fijo del documento o None, texto que se manda a la voz)])
CATALINA = "es-CL-CatalinaNeural"   # control: voz nativa chilena (Whisper debe decir «es»; si no, la medida no sirve)
# (texto del guion, [(variante, idioma del documento o None, texto que se manda a la voz, voz)])
def _v(p, extra=()):
    return [("catalina", None, p, CATALINA), ("hoy", None, p, EMMA), ("speakmx", "speak:es-MX", p, EMMA)] + list(extra)
PALABRAS = [
    ("¡Exacto!", _v("¡Exacto!", [("esacto", "speak:es-MX", "¡Esacto!", EMMA), ("asi-es", None, "¡Así es!", EMMA), ("justo", None, "¡Justo eso!", EMMA)])),
    ("Exacto.", _v("Exacto.", [("esacto", "speak:es-MX", "Esacto.", EMMA)])),
    ("¡Perfecto!", _v("¡Perfecto!")),
    ("¡Correcto!", _v("¡Correcto!")),
    ("¡Impecable!", _v("¡Impecable!")),
    ("Totalmente.", _v("Totalmente.")),
    ("Clarísimo.", _v("Clarísimo.")),
    ("¡Me encanta!", _v("¡Me encanta!")),
    ("Precioso.", _v("Precioso.")),
    ("¡Increíble!", _v("¡Increíble!")),
]


async def _sola(t, voz, ruta):
    await edge_tts.Communicate(t, voz, rate="+10%", pitch="+6Hz").save(ruta)
    return True


async def grabar(t, ruta, voz=EMMA):
    for k in range(4):
        try:
            if await asyncio.wait_for((edge_idioma.con_ancla(t, voz, ruta, rate="+8%", pitch="+3Hz") if voz == EMMA else _sola(t, voz, ruta)), timeout=40) and os.path.getsize(ruta) > 800:
                return True
        except Exception as ex:   # noqa: BLE001
            print("reintento", type(ex).__name__, str(ex)[:120], flush=True)
        await asyncio.sleep(2 + 3 * k)
    return False


def main(sal):
    os.makedirs(sal, exist_ok=True)
    pito = os.path.join(sal, "pito.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.18", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-filter_complex", "[0]volume=0.25,aresample=24000[a];[1]atrim=0:0.6,asplit[s1][s2];[s1][a][s2]concat=n=3:v=0:a=1", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "64k", pito], check=True)
    hechos = []
    for i, (palabra, vs) in enumerate(PALABRAS):
        partes = []
        for nom, idi, txt, voz in vs:
            edge_idioma.fijar(idi)
            r = os.path.join(sal, f"p{i:02d}-{nom}.mp3")
            if asyncio.run(grabar(txt, r, voz)):
                hechos.append({"palabra": palabra, "variante": nom, "texto": txt, "ruta": r}); partes += [r, pito]
                print(f"OK {palabra} {nom}", flush=True)
            else:
                print(f"SIN AUDIO {palabra} {nom}", flush=True)
        edge_idioma.fijar(None)
        if partes:   # muestra para escuchar: las variantes en orden, separadas por un pito
            lista = os.path.join(sal, f"l{i}.txt"); open(lista, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in partes))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "64k",
                            os.path.join(sal, f"emma-palabra-{i:02d}.mp3")], check=False)
    json.dump(hechos, open(os.path.join(sal, "hechos.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if os.environ.get("SIN_WHISPER"):
        return
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    res = []
    for h in hechos:
        segs, info = m.transcribe(h["ruta"], language=None, beam_size=1, without_timestamps=True)
        pr = dict(info.all_language_probs or [])
        segs_es, _ = m.transcribe(h["ruta"], language="es", beam_size=1, without_timestamps=True)
        res.append({**{k: h[k] for k in ("palabra", "variante", "texto")}, "es": round(pr.get("es", 0), 3), "en": round(pr.get("en", 0), 3),
                    "pt": round(pr.get("pt", 0), 3), "top": info.language, "oye_es": " ".join(s.text.strip() for s in segs_es)})
        print("MEDIDA", json.dumps(res[-1], ensure_ascii=False), flush=True)
    json.dump(res, open(os.path.join(sal, "emma-palabras.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
