#!/usr/bin/env python3
"""Oído de radios: escucha los boletines de noticias de 12 radios y los pasa a texto (regla 726, 31-12-2026).

Germán, 31-12-2026 08:40: «poder monitorear esos programas que tienen esas radios y cuando hay noticias importantes poder irlas
monitoreando, transformar a texto esos audios en un formato Markdown y que te sirva a ti también como mayor cantidad de contenidos para
poder tener mayor información de las noticias que armamos en los podcasts». 09:25: «Comienza con el piloto de las 6 Radios, y agrega
también la radio "Agricultura" de Chile, y agrega una radio de Argentina, Brasil, Estados Unidos, Canadá y España».

Cada hora, de 06:00 a 22:00 de Chile, graba los primeros 5 minutos de cada hora en punto (cuando las radios dan su boletín), los
transcribe con Whisper (modelo libre, corre en GitHub, gratis) y deja un Markdown por radio en el núcleo PRIVADO (cofrade-nucleo,
carpeta oido-radios/AAAA-MM-DD/). Cada noche, `resumen` junta las noticias del día en un solo Markdown para los guionistas del Podcast.

Reglas de uso (no se rompen):
  · Es material INTERNO: pistas para saber qué está pasando. Nunca se publica el texto de la radio ni frases largas suyas (derechos de
    cada radio). La noticia se escribe con palabras propias, citando a la radio, y se confirma con una fuente escrita antes de usarla.
  · El texto es automático y puede traer errores en nombres: siempre va marcado «sin verificar».
  · Se tapan teléfonos, correos y RUT que aparezcan (Ley 21.719); nada de esto va al repositorio público ni a los registros públicos.

  python3 herramientas/oido_radios.py grabar --salida DIR [--segundos 300] [--radios cooperativa,biobio]
  python3 herramientas/oido_radios.py resumen --carpeta DIR/AAAA-MM-DD
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

TW = "https://playerservices.streamtheworld.com/api/livestream-redirect/"
# (id, nombre, país, idioma de Whisper, señal). Las señales son las mismas del reproductor del diario (sitio/modulos/radios.js).
RADIOS = [
    ("cooperativa", "Radio Cooperativa", "Chile", "es", "https://redirector.dps.live/cooperativafm/aac/icecast.audio"),
    ("biobio", "Radio Bío Bío", "Chile", "es", "https://redirector.dps.live/biobiosantiago/aac/icecast.audio"),
    ("adn", "ADN Radio", "Chile", "es", "https://playerservices.streamtheworld.com/api/livestream-redirect/ADN.mp3"),
    ("agricultura", "Radio Agricultura", "Chile", "es", "https://redirector.dps.live/agricultura/aac/icecast.audio"),
    ("bbcws", "BBC World Service", "Reino Unido", "en", "https://stream.live.vc.bbcmedia.co.uk/bbc_world_service"),
    ("rfi", "RFI en español", "Francia", "es", "https://rfienespagnol64k.ice.infomaniak.ch/rfienespagnol-64.mp3"),
    ("npr", "NPR", "Estados Unidos", "en", "https://npr-ice.streamguys1.com/live.mp3"),
    ("mitre", "Radio Mitre", "Argentina", "es", TW + "AM790_56AAC_SC"),
    ("cbn", "CBN", "Brasil", "pt", TW + "CBN_SPAAC_SC"),
    ("bloomberg", "Bloomberg Radio", "Estados Unidos", "en", None),   # la señal se toma de radios.js (abajo)
    ("cbctoronto", "CBC Radio One", "Canadá", "en", TW + "CBLAFM_CBC_SC"),
    ("rnecinco", "RNE Radio 5", "España", "es", "https://dispatcher.rndfnk.com/crtve/rne5/main/mp3/high"),
]
UA = "CofradeNews-Oido/1.0 (+https://www.cofrad.es)"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVISO = ("Transcripción automática **sin verificar**. Uso interno de Cofrade News: no se publica el texto de la radio; "
         "la noticia se escribe con palabras propias, citando a la radio, y se confirma con una fuente escrita.")


def senal_de_radios_js(rid):
    """La señal tal como la tiene el reproductor del diario, para no duplicar direcciones que cambian."""
    try:
        s = open(os.path.join(RAIZ, "sitio", "modulos", "radios.js"), encoding="utf-8").read()
    except OSError:
        return None
    m = re.search(r'\["%s",\s*"[^"]+",\s*(TW\s*\+\s*)?"([^"]+)"' % re.escape(rid), s)
    if not m:
        return None
    return (TW if m.group(1) else "") + m.group(2)


def lista(ids=None):
    out = []
    for rid, nombre, pais, idioma, url in RADIOS:
        if ids and rid not in ids:
            continue
        out.append({"id": rid, "nombre": nombre, "pais": pais, "idioma": idioma, "url": url or senal_de_radios_js(rid)})
    return out


def tapar(t):
    """Teléfonos, correos y RUT fuera (Ley 21.719)."""
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[correo]", t)
    t = re.sub(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b", "[rut]", t)
    t = re.sub(r"(\+?\d[\d\s-]{7,}\d)", "[teléfono]", t)
    return t


def grabar_todas(radios, carpeta, segundos):
    """Graba todas a la vez (cada una en su proceso de ffmpeg). → {id: ruta wav o None}"""
    os.makedirs(carpeta, exist_ok=True)
    proc = {}
    for r in radios:
        if not r["url"]:
            continue
        wav = os.path.join(carpeta, r["id"] + ".wav")
        proc[r["id"]] = (subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-user_agent", UA,
                                           "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5",
                                           "-t", str(segundos), "-i", r["url"], "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE), wav)
    out = {}
    for rid, (p, wav) in proc.items():
        try:
            _, err = p.communicate(timeout=segundos + 90)
        except subprocess.TimeoutExpired:
            p.kill()
            err = b"tiempo agotado"
        ok = os.path.exists(wav) and os.path.getsize(wav) > 16000 * 2 * 20   # al menos 20 s de audio
        out[rid] = wav if ok else None
        if not ok:
            print(f"OIDO {rid}: sin audio ({(err or b'').decode('utf-8', 'replace')[-120:].strip() or 'vacío'})")
    return out


_M = {}


def transcribir(wav, idioma):
    if "m" not in _M:
        from faster_whisper import WhisperModel
        _M["m"] = WhisperModel(os.environ.get("OIDO_RADIOS_MODELO", "small"), device="cpu", compute_type="int8",
                               cpu_threads=int(os.environ.get("OIDO_HILOS", "4")))
    import numpy as np
    pcm = open(wav, "rb").read()[44:]
    audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    seg, info = _M["m"].transcribe(audio, language=idioma, beam_size=3, vad_filter=True, condition_on_previous_text=False)
    lineas = []
    for s in seg:
        tx = tapar(s.text.strip())
        if tx:
            lineas.append((int(s.start), tx))
    return lineas, round(len(audio) / 16000)


def markdown(r, inicio, lineas, segundos, modelo):
    cab = [f"# {r['nombre']} · {inicio:%d-%m-%Y %H:%M} (hora de Chile)", "",
           f"- País: {r['pais']} · idioma: {r['idioma']} · audio: {segundos // 60} min {segundos % 60} s · oído: Whisper {modelo}",
           f"- {AVISO}", "", "## Texto", ""]
    cuerpo = [f"- [{t // 60:02d}:{t % 60:02d}] {x}" for t, x in lineas] or ["- (sin voz reconocible: música, avisos o señal caída)"]
    return "\n".join(cab + cuerpo) + "\n"


def cmd_grabar(a):
    zona = dt.timezone(dt.timedelta(hours=-3))
    try:
        from zoneinfo import ZoneInfo
        zona = ZoneInfo("America/Santiago")
    except Exception:   # noqa: BLE001
        pass
    radios = lista(set(a.radios.split(",")) if a.radios else None)
    inicio = dt.datetime.now(zona)
    tmp = os.path.join("/tmp", "oido-radios")
    wavs = grabar_todas(radios, tmp, a.segundos)
    carpeta = os.path.join(a.salida, f"{inicio:%Y-%m-%d}")
    os.makedirs(carpeta, exist_ok=True)
    modelo = os.environ.get("OIDO_RADIOS_MODELO", "small")
    estado = {}
    for r in radios:
        wav = wavs.get(r["id"])
        if not wav:
            estado[r["id"]] = {"ok": False, "motivo": "sin audio"}
            continue
        t0 = time.time()
        try:
            lineas, seg = transcribir(wav, r["idioma"])
        except Exception as ex:   # noqa: BLE001
            estado[r["id"]] = {"ok": False, "motivo": f"oído falló ({type(ex).__name__})"}
            continue
        ruta = os.path.join(carpeta, f"{inicio:%H}00-{r['id']}.md")
        open(ruta, "w", encoding="utf-8").write(markdown(r, inicio, lineas, seg, modelo))
        palabras = sum(len(x.split()) for _, x in lineas)
        estado[r["id"]] = {"ok": True, "palabras": palabras, "segundos": seg, "demora": round(time.time() - t0)}
        # en el registro público solo van cifras, nunca el texto de la radio
        print(f"OIDO {r['id']}: {seg} s de audio, {palabras} palabras, {round(time.time() - t0)} s de oído")
    idx = os.path.join(carpeta, "estado.json")
    try:
        prev = json.load(open(idx, encoding="utf-8"))
    except (OSError, ValueError):
        prev = {}
    prev[f"{inicio:%H}00"] = estado
    json.dump(prev, open(idx, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for x in estado.values() if x.get("ok"))
    print(f"OIDO RESUMEN {inicio:%Y-%m-%d %H}:00 · {ok} de {len(radios)} radios con texto")
    return 0 if ok else 2


PEDIDO = """Eres editor de noticias de Cofrade News (Chile). Te paso transcripciones automáticas de boletines de radio de hoy (pueden tener
errores en nombres). Devuelve en Markdown, en español:
## Noticias del día escuchadas en radio
Una viñeta por noticia distinta: título breve con palabras propias, luego entre paréntesis las radios y horas donde se oyó (ej.: Cooperativa 08:00,
Bío Bío 09:00). Ordena primero las que se repiten en más radios. Agrupa por: Chile, Mundo, Economía, Deportes, Otros.
## Pistas para confirmar
Datos concretos (cifras, nombres, fechas) que convendría confirmar con una fuente escrita antes de usarlos.
Reglas: no copies frases de la radio, no inventes nada que no esté en el texto, omite datos personales de quienes llaman, no incluyas noticias
policiales ni de crímenes. Si el texto está vacío o es solo música o publicidad, ignóralo.
Transcripciones:
"""


def cmd_resumen(a):
    sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
    textos = []
    for f in sorted(os.listdir(a.carpeta)):
        if f.endswith(".md") and re.match(r"\d{4}-", f):
            t = open(os.path.join(a.carpeta, f), encoding="utf-8").read()
            if "(sin voz reconocible" not in t:
                textos.append(t[:6000])
    if not textos:
        print("OIDO resumen: no hay transcripciones")
        return 0
    clave = os.environ.get("GEMINI_API_KEY", "")
    md = None
    if clave:
        import auditor_cierre as AC
        cuerpo = {"contents": [{"role": "user", "parts": [{"text": PEDIDO + "\n\n---\n\n".join(textos)[:350000]}]}],
                  "generationConfig": {"temperature": 0.2}}
        for modelo in AC.modelos_gemini(clave):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                             data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                             headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    j = json.loads(r.read().decode("utf-8"))
                md = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []).strip()
                if md:
                    break
            except urllib.error.HTTPError as ex:
                print(f"OIDO resumen: Gemini {modelo.split('/')[-1]} HTTP {ex.code}")
            except Exception as ex:   # noqa: BLE001
                print(f"OIDO resumen: Gemini {modelo.split('/')[-1]} {type(ex).__name__}")
    fecha = os.path.basename(a.carpeta.rstrip("/"))
    cab = f"# Lo que dijeron las radios · {fecha}\n\n- {AVISO}\n- Transcripciones del día: {len(textos)}.\n\n"
    if not md:
        md = "No se pudo armar el resumen con IA hoy; las transcripciones por hora están en esta misma carpeta."
    open(os.path.join(a.carpeta, "resumen.md"), "w", encoding="utf-8").write(cab + tapar(md) + "\n")
    print(f"OIDO resumen: listo ({len(textos)} transcripciones)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("grabar")
    g.add_argument("--salida", required=True)
    g.add_argument("--segundos", type=int, default=300)
    g.add_argument("--radios", default="")
    r = sp.add_parser("resumen")
    r.add_argument("--carpeta", required=True)
    a = p.parse_args(argv)
    return cmd_grabar(a) if a.cmd == "grabar" else cmd_resumen(a)


if __name__ == "__main__":
    sys.exit(main())
