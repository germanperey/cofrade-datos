#!/usr/bin/env python3
"""Radio Cofradía, motor v3 (11-12-2026): guiones de conversación (Paloma y Lorenzo) → un MP3 por programa,
con las voces neuronales gratuitas de Microsoft (edge-tts). Reemplaza el paso manual de NotebookLM.

Germán (11-12): «acorta el espacio entre una voz y otra, y en ocasiones que una de estas interrumpa sutilmente, para que se vea
como un diálogo natural». Por eso el audio no se pega turno tras turno: se mezcla en una línea de tiempo.
  · Se recorta el silencio que trae cada frase; entre turnos quedan 60 a 200 ms (como en una conversación real).
  · "i" = interrumpe, pero solo al cierre de la frase del otro (pisa la última sílaba, nunca la mitad).
  · "b" = reacción corta («ajá», «uf») en la pausa entre dos frases del otro, más bajita.
  · "j" = juntos: los dos dicen lo mismo a la vez (la despedida).
  · Entonación según la frase (preguntas, exclamaciones, cierre) y cortina alegre propia al inicio y al final.

Uso: python3 herramientas/radio_cofradia.py datos/radio/guiones-AAAA-MM-DD.json --salida /tmp/radio [--solo eco,pulso]
Turno: {"q": "P"|"L", "e": "etiqueta", "t": "texto", "o": ""|"i"|"b"}  (también acepta el formato viejo ["P", "texto"])
Sale: <salida>/<id>.mp3 y <salida>/indice.json (duración y segundo en que empieza cada turno).
"""
import argparse, asyncio, json, os, random, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dia import hablar  # cifras en palabras, siglas, sin símbolos

SR = 24000
VOCES = {"P": "es-US-PalomaNeural", "L": "es-CL-LorenzoNeural"}
RITMO = {"P": 8, "L": 5}            # % sobre lo normal: conversación, no lectura
GANANCIA_REACCION = 0.5              # las reacciones van más bajitas


# Regla 220: siglas que Microsoft lee como palabra o con el acento cambiado. Se escriben como se dicen en Chile.
PRONUNCIA = ((r"\bpib\b", "pe i be"), (r"\bPIB\b", "pe i be"), (r"\bAFP\b", "a efe pe"), (r"\bPDG\b", "pe de ge"),
             (r"\bSQM\b", "ese cu eme"), (r"\bCCS\b", "ce ce ese"), (r"\bFed\b", "Fed"), (r"\bIPSA\b", "Ipsa"),
             (r"\bSegegob\b", "Segegób"), (r"\bCodelco\b", "Codelco"))


def pronunciar(t):
    import re
    for a, b in PRONUNCIA:
        t = re.sub(a, b, t)
    return t


def turno(x):
    if isinstance(x, dict):
        return x["q"], x["t"], x.get("o", "")
    return x[0], x[-1] if len(x) == 2 else x[2], (x[3] if len(x) > 3 else "")


async def _voz(texto, quien, ritmo, ruta, tono=0):
    import edge_tts
    for k in range(4):
        try:
            await edge_tts.Communicate(texto, VOCES[quien], rate=f"{ritmo:+d}%", pitch=f"{tono:+d}Hz").save(ruta)
            if os.path.getsize(ruta) > 1500:
                return
        except Exception:  # noqa: BLE001 — se reintenta
            pass
        await asyncio.sleep(2 + 3 * k)
    raise RuntimeError(f"Sin audio para {quien}: {texto[:60]}")


def leer(ruta):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def recortar(a, umbral=0.012, margen=0.03):
    """Quita el silencio del principio y del final (edge-tts deja hasta medio segundo)."""
    fuerte = np.where(np.abs(a) > umbral)[0]
    if not len(fuerte):
        return a
    m = int(margen * SR)
    return a[max(0, fuerte[0] - m): min(len(a), fuerte[-1] + m)]


def frases(t):
    """Parte un turno en frases. Microsoft deja casi un segundo de silencio después de cada punto; dichas por separado y
    unidas con pausas cortas, la conversación fluye como habla una persona."""
    import re
    return [f.strip() for f in re.findall(r"[^.!?…]+[.!?…]+|[^.!?…]+$", t) if f.strip()]


def entonacion(f, ultima, rnd):
    """Regla 219: la entonación cambia según la frase, como en una conversación. Preguntas y exclamaciones un poco más
    altas y vivas; la última frase del turno, apenas más lenta (cierra la idea); el resto con leves variaciones."""
    if f.endswith("?"):
        return 4, rnd.randint(3, 5)
    if f.endswith("!"):
        return 6, rnd.randint(3, 6)
    if ultima:
        return -3, rnd.randint(-3, -1)
    return rnd.randint(-1, 2), 0


# ---------- Motor B (prueba, 11-12-2026): Chatterbox Multilingual de Resemble AI (código abierto, MIT). Copia el timbre de
# Paloma y Lorenzo desde una muestra de Microsoft y le pone entonación humana. Corre en la CPU de GitHub, sin costo.
MOTOR = os.environ.get("RADIO_MOTOR", "edge")
_CB = {}


def _cb_modelo():
    if "m" not in _CB:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        try:
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
        except TypeError:   # versión publicada en PyPI, anterior a la v3
            _CB["m"] = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    return _CB["m"]


def _cb_referencia(quien, tmp):
    ruta = os.path.join(tmp, f"ref-{quien}.mp3")
    if not os.path.exists(ruta):
        texto = {"P": "¡Hola! Soy Paloma. Me encanta conversar de economía, de tecnología y de todo lo que pasa en Chile y en el mundo. ¿Partimos?",
                 "L": "Y yo soy Lorenzo. A mí me toca explicar las cifras en simple, con ejemplos de la vida diaria, para que nadie se pierda."}[quien]
        asyncio.run(_voz(texto, quien, RITMO[quien], ruta))
    return ruta


def _cb_voz(f, quien, ruta, tmp):
    import soundfile as sf
    exag = 0.7 if f.endswith("!") else 0.62 if f.endswith("?") else 0.55
    w = _cb_modelo().generate(f, language_id="es", audio_prompt_path=_cb_referencia(quien, tmp), exaggeration=exag, cfg_weight=0.4)
    sf.write(ruta, w.squeeze(0).numpy(), _cb_modelo().sr)


def hablar_turno(texto, quien, ritmo, base, rnd):
    """→ (lista de frases en audio, lista de pausas entre ellas, frases en texto)."""
    fs = frases(texto) or [texto]
    if MOTOR == "chatterbox":
        for i, f in enumerate(fs):
            _cb_voz(f, quien, f"{base}-{i:02d}.wav", os.path.dirname(base))
        audios = [recortar(leer(f"{base}-{i:02d}.wav")) for i in range(len(fs))]
        pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
        return audios, pausas, fs
    ajustes = [entonacion(f, i == len(fs) - 1 and len(fs) > 1, rnd) for i, f in enumerate(fs)]

    async def todas():
        sem = asyncio.Semaphore(4)

        async def una(i, f):
            async with sem:
                await _voz(f, quien, ritmo + ajustes[i][0], f"{base}-{i:02d}.mp3", ajustes[i][1])
        await asyncio.gather(*(una(i, f) for i, f in enumerate(fs)))
    asyncio.run(todas())
    audios = [recortar(leer(f"{base}-{i:02d}.mp3")) for i in range(len(fs))]
    pausas = [rnd.uniform(0.22, 0.34) if fs[i - 1].endswith("?") else rnd.uniform(0.12, 0.26) for i in range(1, len(fs))]
    return audios, pausas, fs


def unir(audios, pausas):
    partes = []
    for i, a in enumerate(audios):
        if i:
            partes.append(np.zeros(int(pausas[i - 1] * SR), dtype=np.float32))
        partes.append(a)
    return np.concatenate(partes)


def largo(audios, pausas):
    return (sum(len(a) for a in audios) + sum(int(x * SR) for x in pausas)) / SR


# ---------- Cortina musical propia (regla 219): alegre, 128 golpes por minuto, Do-Sol-Lam-Fa, sintetizada aquí, sin derechos
# de terceros. La de entrada abre; la de salida (Fa-Sol-Do) cierra con un acorde que queda sonando.
def nota(f,d,amp=1.0,decay=3.5,brill=(1,.5,.25,.12)):
    t=np.arange(int(d*SR))/SR
    s=sum(b*np.sin(2*np.pi*f*(k+1)*t)*np.exp(-t*decay*(1+k*0.6)) for k,b in enumerate(brill))
    a=np.minimum(t/0.004,1)
    return (s*a*amp).astype(np.float32)
def kick(d=0.35):
    t=np.arange(int(d*SR))/SR; f=55+90*np.exp(-t*25)
    return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*9)).astype(np.float32)
def hat(d=0.06,rng=None):
    rng = rng or np.random.default_rng(3)
    t=np.arange(int(d*SR))/SR; n=rng.standard_normal(len(t)); n=np.diff(n,prepend=0)
    return (n*np.exp(-t*60)*0.25).astype(np.float32)
def clap(d=0.15,rng=None):
    rng = rng or np.random.default_rng(5)
    t=np.arange(int(d*SR))/SR; n=rng.standard_normal(len(t))
    return (n*np.exp(-t*25)*0.35).astype(np.float32)
def put(buf,s,x,g=1.0):
    i=int(s*SR); e=min(len(buf),i+len(x)); buf[i:e]+=x[:e-i]*g
def jingle(final=False):
    bpm=128; b=60/bpm; e=b/2
    C,G,Am,F=[261.63,329.63,392.0],[196.0,246.94,293.66],[220.0,261.63,329.63],[174.61,220.0,261.63]
    prog=[C,G,Am,F] if not final else [F,G,C,C]
    bars=len(prog); dur=bars*4*b+2.2
    buf=np.zeros(int(dur*SR),np.float32)
    mel_i=[523.25,587.33,659.25,783.99,659.25,587.33,523.25,659.25, 493.88,587.33,783.99,880.0,783.99,587.33,493.88,587.33,
           523.25,659.25,880.0,1046.5,880.0,659.25,523.25,659.25, 523.25,698.46,880.0,1046.5,1174.66,1046.5,880.0,698.46]
    for k,ch in enumerate(prog):
        t0=k*4*b
        bass=ch[0]/2
        for q in range(4):
            put(buf,t0+q*b,kick(),0.55 if q%2==0 else 0.35)
            put(buf,t0+q*b,nota(bass,b*0.9,0.45,4,(1,.3,.1)))
            if q%2==1: put(buf,t0+q*b,clap(),0.22)
        for q in range(8):
            put(buf,t0+q*e+e/2,hat(),0.22)
            f=mel_i[(k*8+q)%len(mel_i)]
            put(buf,t0+q*e,nota(f,e*1.6,0.32,6))
        for f in ch: put(buf,t0,nota(f,4*b,0.12,1.2,(1,.4,.2)))  # colchón
    tf=bars*4*b
    fin=[261.63,329.63,392.0,523.25,659.25] if True else []
    for f in fin: put(buf,tf,nota(f,2.2,0.2,1.3))
    put(buf,tf,kick(),0.6); put(buf,tf,clap(),0.2)
    buf/=np.max(np.abs(buf))*1.12
    return buf


def cortina(final=False):
    return jingle(final)


def programa(p, salida, tmp, semilla=7):
    rnd = random.Random(f"{p['id']}-{semilla}")
    T = []   # turnos: dict(q, op, audios, pausas, fs)
    for k, x in enumerate(p["g"]):
        quien, texto, op = turno(x)
        if quien not in VOCES:
            raise ValueError(f"{p['id']}: locutor desconocido {quien!r}")
        texto = pronunciar(hablar(texto))
        ritmo = RITMO[quien] + rnd.randint(-2, 2) + (6 if op == "b" or len(texto) < 30 else 0)
        au, pa, fs = hablar_turno(texto, quien, ritmo, os.path.join(tmp, f"{p['id']}-{k:03d}"), rnd)
        T.append({"q": quien, "op": op, "a": au, "p": pa, "fs": fs, "ini": 0.0, "dentro": None})

    # Reacciones cortas («b»): Germán (11-12): «las interrupciones siempre deben aplicarse al final de una frase y no en la
    # mitad». Por eso la reacción cae en la pausa entre dos frases del otro, que se alarga lo justo para que quepa.
    for k, t in enumerate(T):
        if t["op"] != "b":
            continue
        dueno = next((j for j in range(k - 1, -1, -1) if T[j]["op"] != "b"), None)
        if dueno is None or len(T[dueno]["fs"]) < 3:
            t["op"] = "r"          # turno corto: la reacción llega justo cuando el otro cierra su frase
            continue
        d = T[dueno]
        usados = {T[j]["dentro"] for j in range(len(T)) if T[j]["dentro"] is not None and j != k}
        libres = [i for i in range(len(d["p"])) if i not in usados and not d["fs"][i].endswith("?")] or list(range(len(d["p"])))
        i = min(libres, key=lambda i: abs(i - (len(d["p"]) - 1) / 2))
        d["p"][i] = max(d["p"][i], len(unir(t["a"], t["p"])) / SR + 0.16)
        t["dentro"], t["dueno"] = i, dueno

    intro = cortina(False)
    fin_prev, ult = len(intro) / SR - 1.7, None    # la primera voz entra con el acorde final de la cortina
    for k, t in enumerate(T):
        if t["op"] == "b":
            continue
        d = largo(t["a"], t["p"])
        if t["op"] == "j" and ult is not None:          # juntos: los dos dicen lo mismo a la vez (despedida)
            ini = T[ult]["ini"]
        elif t["op"] == "r" and ult is not None:
            ini = fin_prev + rnd.uniform(0.02, 0.07)
        elif t["op"] == "i" and ult is not None:        # interrumpe solo al cierre de la frase: pisa la última sílaba
            ini = fin_prev - 0.14
        else:
            ini = fin_prev + (rnd.uniform(0.12, 0.24) if T[ult]["fs"][-1].endswith("?") else rnd.uniform(0.05, 0.16)) if ult is not None else fin_prev
        t["ini"] = max(0.0, ini)
        fin_prev, ult = max(fin_prev, t["ini"] + d), k
    for t in T:
        if t["op"] == "b":
            d = T[t["dueno"]]
            antes = sum(len(a) for a in d["a"][:t["dentro"] + 1]) / SR + sum(d["p"][:t["dentro"]])
            t["ini"] = d["ini"] + antes + 0.06

    salida_c = cortina(True)
    ini_sal = fin_prev + 0.35
    total = ini_sal + len(salida_c) / SR + 0.3
    mezcla = np.zeros(int(total * SR) + SR, dtype=np.float32)
    mezcla[:len(intro)] += intro * 0.6
    for k, t in enumerate(T):
        a = unir(t["a"], t["p"])
        if t["op"] == "b":
            a = a * GANANCIA_REACCION
        s = int(t["ini"] * SR)
        mezcla[s:s + len(a)] += a
    s = int(ini_sal * SR)
    mezcla[s:s + len(salida_c)] += salida_c * 0.6
    pico = float(np.max(np.abs(mezcla))) or 1.0
    mezcla = (mezcla / max(pico, 1.0)).astype(np.float32)
    crudo = os.path.join(tmp, f"{p['id']}.f32")
    mezcla.tofile(crudo)
    final = os.path.join(salida, f"{p['id']}.mp3")
    parcial = final + ".parcial.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", crudo,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "96k", parcial], check=True)
    os.replace(parcial, final)
    return {"id": p["id"], "t": p["t"], "seg": round(len(mezcla) / SR, 2), "turnos": len(T),
            "marcas": [round(t["ini"], 2) for t in T]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("guion")
    a.add_argument("--salida", required=True)
    a.add_argument("--solo", help="ids separados por coma")
    a.add_argument("--hasta", type=int, help="solo los primeros N turnos (muestras)")
    o = a.parse_args()
    progs = json.load(open(o.guion, encoding="utf-8"))
    if o.hasta:
        for p in progs:
            p["g"] = p["g"][:o.hasta]
    if o.solo:
        progs = [p for p in progs if p["id"] in o.solo.split(",")]
    os.makedirs(o.salida, exist_ok=True)
    hechos, fallas = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for p in progs:
            try:
                hechos.append(programa(p, o.salida, tmp))
                print(f"OK {p['id']}: {hechos[-1]['seg']} s")
            except Exception as ex:  # noqa: BLE001 — un programa caído no bota a los demás
                fallas.append(p["id"])
                print(f"FALLÓ {p['id']}: {ex}")
    json.dump({"voces": VOCES, "programas": hechos, "fallas": fallas},
              open(os.path.join(o.salida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if not hechos else 0


if __name__ == "__main__":
    sys.exit(main())
