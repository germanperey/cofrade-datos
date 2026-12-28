#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Demo de pronunciación (regla 649, 28-12-2026). Graba variantes de una frase con la misma cadena que la voz del lector
(edge-tts con el ajuste del idioma, estilo Sulafat en Catalina y volumen), para que Germán elija cómo debe sonar antes de publicarla.

Uso: TEXTOS='[["A","¡Sé tántos! Felices y Plenos","+14%","+18Hz"], ...]' python3 herramientas/voz_demo_frase.py /tmp/out [es]
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN  # noqa: E402

# Voces de demostración para pilotos fuera del diario (no cambian VN.VOCES ni el lector).
OTRAS = {"ar": "ar-AE-FatimaNeural"}


async def grabar(texto, voz, ruta, rate, pitch):
    import edge_tts
    c = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, volume="+10%")
    await c.save(ruta)


def main(argv):
    salida = argv[1]
    l = argv[2] if len(argv) > 2 else "es"
    os.makedirs(salida, exist_ok=True)
    voz = VN.VOCES.get(l) or OTRAS[l]
    import re
    prefijo = re.sub(r"[^a-z0-9-]", "", os.environ.get("PREFIJO", "setantos").lower())[:40] or "setantos"
    for nombre, texto, rate, pitch in json.loads(os.environ["TEXTOS"]):
        nombre = re.sub(r"[^A-Za-z0-9-]", "", str(nombre))[:30]
        ruta = os.path.join(salida, f"{prefijo}-{nombre}.mp3")
        asyncio.run(grabar(texto, voz, ruta, rate, pitch))
        if l in getattr(VN, "ESTILO_SULAFAT", ()):
            import estilo_voz
            estilo_voz.estilo(ruta, voz)
        VN.subir_volumen(ruta)
        print(f"DEMO {nombre} · {os.path.getsize(ruta)} bytes · «{texto}» · {rate} {pitch}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
