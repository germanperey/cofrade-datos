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
import edge_tts.communicate as _c

_ORIGINAL = _c.mkssml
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
    _c.mkssml = _mkssml if idioma else _ORIGINAL
