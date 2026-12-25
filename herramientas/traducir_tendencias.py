#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Regla 586 (25-12-2026, Agente reparador): traduce «Tendencias y Datos» apenas se publica.

En EN, PT, FR y DE quedaban 8 párrafos de Tendencias en español casi todo el día: el sitio los traducía a pedido (/i18n/resto) y su
cupo diario de IA se llena en la tarde (reglas 569, 570 y 582). Este programa toma los textos que la sección muestra (título, bajada,
datos y botón de cada tema vigente), los traduce con la IA gratis del robot (Gemini, respaldo Workers AI) y deja
datos/tendencias-tr.json: idioma → texto → traducción, con la clave igual a la que manda la página. El sitio los entrega al tiro.

Uso: python3 herramientas/traducir_tendencias.py [--sin-ia]
"""
import datetime as dt
import json
import os
import sys
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comunas_noticias as C  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = os.path.join(RAIZ, "datos", "tendencias.json")
SALIDA = os.path.join(RAIZ, "datos", "tendencias-tr.json")


def textos(d, hoy):
    """Lo que la sección muestra de los temas vigentes (los 7 días más nuevos, como tendencias.js), lo más nuevo primero."""
    temas = [t for t in (d.get("temas") or []) if isinstance(t, dict) and t.get("titulo") and (not t.get("vence") or t["vence"] >= hoy)
             and (t.get("pub") or t.get("revisado") or "") <= hoy]
    temas.sort(key=lambda t: t.get("pub") or t.get("revisado") or "", reverse=True)
    dias = sorted({t.get("pub") or t.get("revisado") for t in temas}, reverse=True)[:7]
    vistos, orden = set(), []
    for t in temas:
        if (t.get("pub") or t.get("revisado")) not in dias:
            continue
        b = t.get("boton") if isinstance(t.get("boton"), dict) else {}
        for s in [t.get("titulo"), t.get("bajada")] + list(t.get("puntos") or []) + [b.get("t")]:
            k = C.clave_tr(s) if isinstance(s, str) else ""
            if len(k) > 1 and k not in vistos:
                vistos.add(k)
                orden.append(k)
    return orden


def main(argv):
    hoy = dt.datetime.now(zoneinfo.ZoneInfo("America/Santiago")).date().isoformat()
    d = json.load(open(FUENTE, encoding="utf-8"))
    try:
        previo = json.load(open(SALIDA, encoding="utf-8")).get("tr") or {}
    except (OSError, ValueError):
        previo = {}
    lista = textos(d, hoy)
    pedir = (lambda *a: (None, "sin IA")) if "--sin-ia" in argv else None
    tr = C.traducir_lista(lista, previo, pedir)
    if os.path.exists(SALIDA) and tr == previo:
        print(f"TENDENCIAS TR {hoy} · sin cambios ({len(lista)} textos)")
        return 0
    json.dump({"fecha": hoy, "tr": tr}, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"TENDENCIAS TR {hoy} · textos {len(lista)} · " + " · ".join(f"{l} {len(tr[l])}" for l in C.IDIOMAS_TR))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
