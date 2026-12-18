"""Idioma fijo para las voces multilingües de Microsoft (regla 408, 18-12-2026).

Germán (10:26): Emma en los podcasts «a veces la voz cambia y se escucha con un tono medio portugués, como hablando así como los
brasileros». Causa: edge-tts arma cada pedido con xml:lang='en-US' y sin decir el idioma del texto; la voz multilingüe (Emma)
adivina el idioma frase por frase, y en frases cortas o con palabras parecidas («¿Y qué?», «Me encanta», nombres) a veces elige
portugués. Aquí se le dice el idioma: <speak xml:lang='es-MX'> y el texto dentro de <lang xml:lang='es-MX'>…</lang>.
Solo toca voces con «Multilingual» en el nombre; las demás quedan exactamente igual.

  18-12-2026: la versión gratis de Microsoft RECHAZA <lang> (cierra con código 1007, sin audio). Se prueba «speak:es-MX»,
  que solo cambia el idioma del documento.
  import edge_idioma; edge_idioma.fijar("speak:es-MX")   # antes de grabar; edge_idioma.fijar(None) lo deja como antes
"""
try:
    import edge_tts.communicate as _c
    _ORIGINAL = _c.mkssml
except ImportError:   # sin edge-tts (pruebas, otras herramientas): el módulo se puede importar igual
    _c, _ORIGINAL = None, None
LOCAL = {"idioma": None}


def _mkssml(tc, escaped_text):
    loc = LOCAL["idioma"]
    if not loc or "Multilingual" not in str(getattr(tc, "voice", "")):
        return _ORIGINAL(tc, escaped_text)
    if isinstance(escaped_text, bytes):
        escaped_text = escaped_text.decode("utf-8")
    if loc.startswith("speak:"):   # solo el idioma del documento, sin la etiqueta <lang> (Microsoft la rechaza: código 1007)
        return _ORIGINAL(tc, escaped_text).replace("xml:lang='en-US'", f"xml:lang='{loc[6:]}'", 1)
    return (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{loc}'>"
            f"<voice name='{tc.voice}'><lang xml:lang='{loc}'>"
            f"<prosody pitch='{tc.pitch}' rate='{tc.rate}' volume='{tc.volume}'>{escaped_text}</prosody>"
            "</lang></voice></speak>")


def fijar(idioma):
    LOCAL["idioma"] = idioma
    if _c is not None:
        _c.mkssml = _mkssml if idioma else _ORIGINAL


# ---------- Regla 408, segunda vuelta (18-12-2026): ancla en español para frases cortas ----------
# Medido con Whisper sobre 30 frases de Emma: el acento portugués sale en frases muy cortas dichas solas («Dos miradas.»: 84 % de
# portugués). Con pocas palabras la voz no sabe en qué idioma está. Microsoft rechaza <lang> (código 1007), así que se le da contexto:
# la frase se pide precedida de una frase ancla claramente en español, y el audio del ancla se corta con los tiempos de cada palabra
# que entrega el mismo servicio (WordBoundary). Lo que queda es solo la frase pedida, ya dicha «en modo español».
ANCLA = "Seguimos aquí, conversando tranquilamente en español sobre las noticias de hoy."
CORTA = 60   # letras: bajo esto, la frase va con ancla


def _norm(w):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(w).lower()) if c.isalnum() and unicodedata.category(c) != "Mn")


async def con_ancla(texto, voz, ruta, meta=None, **kw):
    """Graba `texto` con la voz multilingüe precedida del ANCLA y corta el ancla. → True si dejó el MP3 (y su .pal si se pidió).
    Si algo no calza (no encuentra la primera palabra), devuelve False y quien llama graba la frase sola."""
    import json, os, subprocess, tempfile
    import edge_tts
    with tempfile.TemporaryDirectory() as tmp:
        a, m = os.path.join(tmp, "a.mp3"), os.path.join(tmp, "a.pal")
        await edge_tts.Communicate(ANCLA + " " + texto, voz, boundary="WordBoundary", **kw).save(a, m)
        pal = [json.loads(x) for x in open(m, encoding="utf-8") if x.strip()]
        n_ancla = len([w for w in ANCLA.split() if _norm(w)])
        palabras = [p for p in pal if _norm(p.get("text", ""))]
        if len(palabras) <= n_ancla:
            return False
        primera = _norm(texto.split()[0]) if texto.split() else ""
        k = n_ancla
        if primera and _norm(palabras[k]["text"]) != primera:
            hit = [i for i in range(n_ancla - 2, min(len(palabras), n_ancla + 3)) if _norm(palabras[i]["text"]) == primera]
            if not hit:
                return False
            k = hit[0]
        fin_ancla = palabras[k - 1]["offset"] + palabras[k - 1]["duration"]
        ini = max(fin_ancla + 100000, palabras[k]["offset"] - 900000)   # 90 ms antes de la primera palabra, nunca dentro del ancla
        seg = ini / 1e7
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-ss", f"{seg:.3f}", "-af", "afade=t=in:d=0.012",
                        "-c:a", "libmp3lame", "-b:a", "48k", "-ar", "24000", "-ac", "1", ruta], check=True, timeout=60)
        if meta:
            with open(meta, "w", encoding="utf-8") as fo:
                for p in pal:
                    if p["offset"] >= palabras[k]["offset"]:
                        json.dump(dict(p, offset=p["offset"] - ini), fo, ensure_ascii=False)
                        fo.write("\n")
        return os.path.getsize(ruta) > 1200
