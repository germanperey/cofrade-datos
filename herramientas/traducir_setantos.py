#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Regla 648 (27-12-2026, Germán: «Adjunto errores de traducciones y de voz en inglés»): traduce «¡Sé-tantos!» apenas se publica.

En inglés quedaban fichas enteras en español (las nuevas) y textos cortos sin traducir (etiquetas, botones), y la voz las leía con la del
aparato. Este programa toma los textos de las fichas vigentes (etiqueta, título, bajada, puntos y botón) y de «Lo esencial de hoy», los
traduce con la IA gratis del robot (Gemini, respaldo Workers AI) y deja datos/setantos-tr.json: {"fecha", "tr": {idioma: {texto: traducción}}}.
La sección los pinta en la misma página (sin pedir nada a la red) y así la voz grabada lee siempre el mismo texto.
Los textos fijos de la sección (botones, temas, teléfonos) están traducidos a mano en sitio/modulos/setantos.js (ST_I18N).

Uso: python3 herramientas/traducir_setantos.py [--sin-ia]
"""
import collections
import datetime as dt
import json
import os
import re
import sys
import zoneinfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = os.path.join(RAIZ, "datos", "setantos.json")
SALIDA = os.path.join(RAIZ, "datos", "setantos-tr.json")
IDIOMAS = ("en", "pt", "fr", "de")
NOMBRE = {"en": "Counting Age Partners"}   # regla 650: en inglés «Sé-tantos» se dice «Counting Age Partners»
LOTE = 12
TOPE = 400
PEDIDO = """Traduce cada texto del español al inglés de Estados Unidos (en), al portugués de Brasil (pt), al francés de Francia (fr) y al
alemán de Alemania (de). Son fichas de servicio para personas mayores de 60 y 70 años en Chile (diario Cofrade News, sección «¡Sé-tantos!»).
Reglas: 1) frases naturales, claras y cálidas, para leer en voz alta; 2) los nombres propios (instituciones, programas, lugares, parques,
museos, tarjetas como bip! o «Pases Parques») quedan como están; 3) cifras, fechas, horas, montos, teléfonos y porcentajes iguales al original,
sin agregar ni quitar datos; 4) si el texto trae **negrita**, conserva los ** alrededor de las palabras equivalentes; 5) «Sé-tantos» queda igual;
6) sin explicaciones ni comillas extra.
Responde solo JSON: {"t":[{"id":"...","en":"...","pt":"...","fr":"...","de":"..."}]} con el mismo id de cada texto."""


def limpio(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def textos(d, hoy):
    """Lo que la sección muestra y la voz lee: fichas vigentes y «Lo esencial de hoy», sin repetir."""
    vistos, orden = set(), []

    def sumar(s):
        s = limpio(s)
        if len(s) > 1 and s not in vistos:
            vistos.add(s)
            orden.append(s)
    for e in d.get("esencial") or []:
        if isinstance(e, dict) and e.get("t") and (not e.get("vence") or e["vence"] >= hoy):
            for s in (e.get("t"), e.get("d"), e.get("etq")):
                sumar(s)
    for t in d.get("fichas") or []:
        if not isinstance(t, dict) or not t.get("titulo") or (t.get("vence") and t["vence"] < hoy):
            continue
        b = t.get("boton") if isinstance(t.get("boton"), dict) else {}
        for s in [t.get("etiqueta"), t.get("titulo"), t.get("bajada")] + list(t.get("puntos") or []) + [b.get("t")]:
            sumar(s)
    return orden


def valida(es, tr):
    """Sirve si no está vacía, no es el mismo español (salvo textos cortos), tiene largo razonable, conserva los dígitos y los **."""
    if not isinstance(tr, str) or not tr.strip():
        return False
    tr = tr.strip()
    if tr == es and len(es.split()) >= 4:
        return False
    if not 0.4 <= len(tr) / max(1, len(es)) <= 2.6:
        return False
    if collections.Counter(re.findall(r"\d", tr)) != collections.Counter(re.findall(r"\d", es)):
        return False
    return es.count("**") == tr.count("**")


def traducir(lista, previo, pedir):
    vig = set(lista)
    tr = {l: {k: v for k, v in ((previo or {}).get(l) or {}).items() if k in vig} for l in IDIOMAS}
    faltan = [k for k in lista if any(k not in tr[l] for l in IDIOMAS)][:TOPE]
    for i in range(0, len(faltan), LOTE):
        lote = faltan[i:i + LOTE]
        out, mot = pedir(PEDIDO, {"textos": [{"id": str(j), "es": s} for j, s in enumerate(lote)]},
                         lambda o: isinstance(o, dict) and isinstance(o.get("t"), list))
        if out is None:
            print("SÉ-TANTOS TR · la IA no respondió:", mot)
            break
        por_id = {str(x.get("id")): x for x in out["t"] if isinstance(x, dict)}
        for j, s in enumerate(lote):
            for l in IDIOMAS:
                v = (por_id.get(str(j)) or {}).get(l)
                if s not in tr[l] and valida(s, v):
                    tr[l][s] = limpio(v).replace("Sé-tantos", NOMBRE[l]) if l in NOMBRE else limpio(v)
    return tr


def main(argv):
    hoy = dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).date().isoformat()
    d = json.load(open(FUENTE, encoding="utf-8"))
    try:
        previo = json.load(open(SALIDA, encoding="utf-8")).get("tr") or {}
    except (OSError, ValueError):
        previo = {}
    if "--sin-ia" in argv:
        pedir = lambda *a: (None, "sin IA")  # noqa: E731
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ia_gratis
        pedir = ia_gratis.pedir_json
    lista = textos(d, hoy)
    tr = traducir(lista, previo, pedir)
    faltan = sum(1 for k in lista for l in IDIOMAS if k not in tr[l])
    if os.path.exists(SALIDA) and tr == previo:
        print(f"SÉ-TANTOS TR {hoy} · sin cambios ({len(lista)} textos, faltan {faltan})")
        return 0
    json.dump({"fecha": hoy, "tr": tr}, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"SÉ-TANTOS TR {hoy} · textos {len(lista)} · " + " · ".join(f"{l} {len(tr[l])}" for l in IDIOMAS) + f" · faltan {faltan}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
