"""Regla 609 (27-12-2026): ¿cambió lo que la voz lee de los vuelos de hoy?

La edición dice en cada aeropuerto «Santiago: 458 salidas y 459 llegadas · 2 con retraso». El conteo de atrasos lo pone el sitio con
datos/vuelos-vivo.json, que el Pulso renueva cada 2 horas, casi siempre después de la grabación de la voz. Si el conteo cambia, esa
frase queda con la voz del aparato hasta otra grabación. Este script compara el conteo de hoy con el de la versión anterior (git HEAD)
y sale con 0 si cambió (hay que grabar de nuevo) o 1 si sigue igual. Cuenta como vuelos-vivo.js: cancelado y desviado aparte del atraso.
"""
import json
import subprocess
import sys


def clave(e):
    t = str(e or "").lower().strip()
    if not t:
        return None
    if "cancel" in t:
        return "cancelado"
    if "divert" in t:
        return "desviado"
    if "delay" in t:
        return "retrasado"
    return "otro"


def conteo(texto):
    """{aeropuerto: (atrasados, cancelados o desviados)} del archivo vuelos-vivo; fecha incluida para que un día nuevo cuente como cambio."""
    try:
        d = json.loads(texto or "{}")
    except ValueError:
        return {}
    out = {"fecha": d.get("fecha")}
    for ap, A in (d.get("aeropuertos") or {}).items():
        ret = can = 0
        for lado in ("salidas", "llegadas"):
            for x in (A.get(lado) or {}).values():
                k = clave((x or {}).get("e"))
                ret += k == "retrasado"
                can += k in ("cancelado", "desviado")
        out[ap] = [ret, can]
    return out


def cambio(nuevo, viejo):
    return conteo(nuevo) != conteo(viejo)


if __name__ == "__main__":
    ruta = "datos/vuelos-vivo.json"
    try:
        nuevo = open(ruta, encoding="utf-8").read()
    except OSError:
        sys.exit(1)
    viejo = subprocess.run(["git", "show", "HEAD:" + ruta], capture_output=True, text=True).stdout
    sys.exit(0 if cambio(nuevo, viejo) else 1)
