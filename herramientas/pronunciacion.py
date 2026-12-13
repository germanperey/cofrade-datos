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
    return _D.get(l, {}) if l else _D


def aplicar(texto, l):
    """Reemplaza cada nombre (palabra completa, con sus mayúsculas) por cómo suena en ese idioma."""
    tabla = vocabulario(l)
    if not tabla or not texto:
        return texto
    if l not in _RX:
        claves = sorted(tabla, key=len, reverse=True)
        _RX[l] = re.compile(r"(?<![\w&])(" + "|".join(re.escape(k) for k in claves) + r")(?![\w&])")
    return _RX[l].sub(lambda m: tabla[m.group(1)], texto)
