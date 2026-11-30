#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Alarma de la puerta (30-11-2026). Si el veredicto (/tmp/puerta.json) no está OK, abre en GitHub un aviso con la etiqueta «vigia»
(GitHub le manda un correo a Germán, y el Auditor y el Centinela los leen) o le agrega un comentario al aviso del día si ya existe.
Un aviso por día. Lo que se corrigió solo también queda escrito, para que se sepa qué pasó.
Uso: GH_TOKEN=… python3 herramientas/alarma_puerta.py [/tmp/puerta.json] [origen]"""
import json
import subprocess
import sys


def cuerpo(v, origen):
    lin = [f"Puerta de Cofrade News · {v.get('fecha')} · {origen}", "", f"Envío de la mañana: **{v.get('envio', '?').upper()}**", ""]
    for k, t in (("bloquea", "Bloquean el envío"), ("graves", "Graves (se dio la alarma)"), ("correcciones", "Corregido solo"), ("avisos", "Avisos")):
        if v.get(k):
            lin += [f"**{t}:**"] + [f"- {x}" for x in v[k]] + [""]
    lin += ["Qué hacer: si algo sigue sin corregirse, avisa en el chat de Cofrade News y se repara. El Guardián relanza la edición si",
            "las cifras siguen mal y el envío vuelve a intentarse a las 7:40, 8:40 y 9:40."]
    return "\n".join(lin)


def main(argv):
    ruta = argv[0] if argv else "/tmp/puerta.json"
    origen = argv[1] if len(argv) > 1 else "GitHub"
    try:
        v = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        print("sin veredicto: no hay alarma que dar")
        return 0
    if v.get("ok"):
        print("Puerta OK: sin alarma" + (f" ({len(v.get('correcciones', []))} correcciones automáticas)" if v.get("correcciones") else ""))
        return 0
    titulo = f"Puerta {v.get('fecha')}: " + ("envío detenido" if v.get("bloquea") else "la edición tiene errores")
    repo = "repos/germanperey/cofrade-datos"
    gh = lambda *a: subprocess.run(["gh", "api", *a], capture_output=True, text=True, timeout=60)   # REST, no GraphQL
    try:
        r = gh(f"{repo}/issues?labels=vigia&state=open&per_page=30")
        ya = [i for i in json.loads(r.stdout or "[]") if isinstance(i, dict) and i.get("title", "").startswith(f"Puerta {v.get('fecha')}")] if r.returncode == 0 else []
        if ya:
            r = gh(f"{repo}/issues/{ya[0]['number']}/comments", "-f", f"body={cuerpo(v, origen)}")
            print(("comentario en el aviso #" + str(ya[0]["number"])) if r.returncode == 0 else ("no se pudo comentar: " + r.stderr[:120]))
        else:
            r = gh(f"{repo}/issues", "-f", f"title={titulo}", "-f", f"body={cuerpo(v, origen)}", "-f", "labels[]=vigia")
            print(("aviso creado: " + titulo) if r.returncode == 0 else ("no se pudo crear el aviso: " + r.stderr[:120]))
    except Exception as ex:   # noqa: BLE001 — la alarma nunca rompe el flujo
        print("no se pudo dar la alarma en GitHub:", type(ex).__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
