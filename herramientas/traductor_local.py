#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Traductor local gratis (Plan B de la regla 216).

Germán, 11-12-2026 10:31: «necesitas un traductor adicional (gratuito), como Plan B, cuando algo haya quedado sin traducción por
falta de créditos». Usa Argos Translate (código abierto, licencia MIT), que corre dentro de GitHub Actions sin claves, sin cupos y sin
internet después de bajar sus modelos. Traduce del español al portugués directo, y al francés y al alemán pasando por el inglés.

Su calidad es menor que la de una IA grande, por eso sus traducciones quedan marcadas como «provisionales»: el Traductor de respaldo
(Claude) las vuelve a traducir en su próxima vuelta y las reemplaza. Así el lector nunca ve español, y lo provisional dura pocas horas.

Las marcas <0>…</0>, <1/> y {1} nunca pasan por el traductor: el texto se corta en sus marcas, se traduce cada trozo y se vuelve a
armar, así las marcas quedan exactas.
"""
import re
import time

MARCA = re.compile(r"(</?\d+/?>|\{\d+\}|\{f\|[^}]*\}|&[a-z]+;|&#\d+;)")
PARES = {"pt": [("es", "pt")], "fr": [("es", "en"), ("en", "fr")], "de": [("es", "en"), ("en", "de")]}
_LISTO = {}
ERRORES = {}


def instalar(idiomas=("pt", "fr", "de")):
    """Baja e instala los modelos que hagan falta. → True si quedaron listos."""
    try:
        import argostranslate.package as P
    except ImportError:
        return False
    try:
        P.update_package_index()
        disp = P.get_available_packages()
        hay = {(p.from_code, p.to_code) for p in P.get_installed_packages()}
        for l in idiomas:
            for a, b in PARES[l]:
                if (a, b) in hay:
                    continue
                pk = next((p for p in disp if p.from_code == a and p.to_code == b), None)
                if pk is None:
                    return False
                P.install_from_path(pk.download())
                hay.add((a, b))
        return True
    except Exception as ex:  # noqa: BLE001
        print(f"  traductor local: no se pudieron instalar los modelos ({type(ex).__name__})")
        return False


def _traductor(l):
    if l in _LISTO:
        return _LISTO[l]
    try:
        import argostranslate.translate as T
        idi = {x.code: x for x in T.get_installed_languages()}
        tr = idi["es"].get_translation(idi[l]) if "es" in idi and l in idi else None
    except Exception:  # noqa: BLE001
        tr = None
    _LISTO[l] = tr
    return tr


def traducir_texto(es, fn):
    """Traduce solo los trozos con letras, dejando intactas las marcas y los espacios de los bordes."""
    out = []
    for parte in MARCA.split(es):
        if not parte or MARCA.fullmatch(parte) or not re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]", parte):
            out.append(parte)
            continue
        izq = parte[:len(parte) - len(parte.lstrip())]
        der = parte[len(parte.rstrip()):]
        out.append(izq + fn(parte.strip()) + der)
    return "".join(out)


def traducir(textos, l, limite_s=900):
    """→ {es: traducción} para los textos que alcance en `limite_s` segundos (en el orden recibido: lo importante primero)."""
    tr = _traductor(l)
    if tr is None:
        return {}
    hecho, t0 = {}, time.time()
    for es in textos:
        if time.time() - t0 > limite_s:
            print(f"  traductor local: {l} se detuvo por tiempo ({len(hecho)} de {len(textos)})")
            break
        try:
            hecho[es] = traducir_texto(es, tr.translate)
        except Exception as ex:  # noqa: BLE001
            if not ERRORES.get(l):  # regla 390: la primera falla se cuenta, para que no quede escondida
                ERRORES[l] = f"{type(ex).__name__}: {str(ex)[:300]}"
                print(f"  traductor local: {l} falla con {ERRORES[l]}")
            continue
    return hecho
