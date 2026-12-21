"""Pronunciación de nombres de personas, marcas y empresas (regla 267, 13-12-2026).

Germán: «el apellido Milei se pronuncia Miléi y no Mílei... agrega al vocabulario de cada voz la pronunciación... de los nombres de
personas, marcas y empresas». El vocabulario vive en datos/pronunciacion-nombres.json (por idioma: clave = cómo se escribe, valor = cómo
suena). Lo usan el lector «Escuchar» (sitio/modulos/voz.js, también al grabar la voz neuronal), el Resumen en audio y Radio Cofradía.

  aplicar("Milei viaja a Chile", "es")  ->  "Miléi viaja a Chile"
"""
import json
import os
import re

_D = {}
_RX = {}


def vocabulario(l=None):
    if not _D:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "pronunciacion-nombres.json")
        try:
            _D.update({k: v for k, v in json.load(open(ruta, encoding="utf-8")).items() if not k.startswith("_")})
        except (OSError, ValueError):
            pass
        try:   # regla 459: lo aprendido por el oído diario completa el vocabulario sin pisar lo escrito por personas
            apr = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-aprendida.json"), encoding="utf-8"))
            # regla 482: la variable del ciclo ya no se llama «l» (pisaba el idioma pedido) y solo se suman tablas de idioma
            # (voz-aprendida.json también guarda «interjecciones» y «anglicismos», que no son idiomas)
            for idi, tabla in apr.items():
                if idi in ("es", "en", "pt", "fr", "de") and isinstance(tabla, dict):
                    _D[idi] = {**tabla, **_D.get(idi, {})}
        except (OSError, ValueError):
            pass
    return _D.get(l, {}) if l else _D


SH_CH = re.compile(r"(?<![\w&])(?:Sch|Sh)(?!oa\b)(?=[a-záéíóúüäö])")   # el SHOA sigue como «Shoa» (regla 414)


def sh_ch(texto):
    """Regla 429 (19-12-2026, Germán): «en español los apellidos que comienzan con SH o SCH se pronuncian como ch» (Schalper se dice
    Chalper, no Salper). La voz en español lee «Sh» como «S», así que se escribe «Ch» solo en lo que se dice, nunca en lo que se lee."""
    return SH_CH.sub("Ch", texto) if texto else texto


def aplicar(texto, l):
    """Reemplaza cada nombre (palabra completa, con sus mayúsculas) por cómo suena en ese idioma."""
    tabla = vocabulario(l)
    if not tabla or not texto:
        return sh_ch(texto) if l == "es" else texto
    if l not in _RX:
        claves = sorted(tabla, key=len, reverse=True)
        _RX[l] = re.compile(r"(?<![\w&])(" + "|".join(re.escape(k) for k in claves) + r")(?![\w&])")
    texto = _RX[l].sub(lambda m: tabla[m.group(1)], texto)
    return sh_ch(texto) if l == "es" else texto
