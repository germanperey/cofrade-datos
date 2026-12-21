#!/usr/bin/env python3
"""Diagnóstico del cupo gratis de Gemini (regla 484, 21-12-2026).

Germán, 12:14: «Averiguar» qué tarea consume el cupo de Gemini temprano. Hace UNA petición mínima (3 palabras) a cada modelo «flash» y
muestra qué responde Google: si funciona, o qué cupo está agotado (por minuto o por día) y cuándo se libera. Gasta 1 pedido por modelo.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

clave = os.environ.get("GEMINI_API_KEY", "")
if not clave:
    print("sin GEMINI_API_KEY"); sys.exit(0)
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": clave})
ms = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8")).get("models") or []
nombres = [m["name"] for m in ms if "generateContent" in (m.get("supportedGenerationMethods") or []) and "flash" in m["name"]
           and not re.search(r"tts|image|live|audio|embed|thinking|exp", m["name"])]
out = []
for n in nombres:
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": "Di solo: ok"}]}], "generationConfig": {"maxOutputTokens": 5}}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{n}:generateContent", data=json.dumps(cuerpo).encode(),
                               method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(r, timeout=60).read()
        out.append({"modelo": n, "estado": "funciona"})
    except urllib.error.HTTPError as ex:
        try:
            j = json.loads(ex.read().decode("utf-8"))
        except Exception:   # noqa: BLE001
            j = {}
        det = (j.get("error") or {}).get("details") or []
        cupos = [v.get("quotaId") or v.get("quotaMetric") for d in det for v in (d.get("violations") or [])]
        reint = [d.get("retryDelay") for d in det if d.get("retryDelay")]
        out.append({"modelo": n, "estado": ex.code, "cupo": cupos, "reintentar_en": reint, "msg": ((j.get("error") or {}).get("message") or "")[:200]})
    print(json.dumps(out[-1], ensure_ascii=False))
