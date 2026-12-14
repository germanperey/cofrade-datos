"""Cofrade News · alerta de sismo fuerte para las «Alertas al celular» (regla 181, 10-12-2026).

Lee el catálogo oficial del Centro Sismológico Nacional (la misma función que usa el pulso: bajar.sismos) y, si hubo un sismo de
magnitud 6 o más en la última hora que aún no se avisó, deja datos/sismo-alerta.json. El sitio (POST /alertas/revisar) lo lee y avisa
a quienes eligieron «Sismos de magnitud 6 o más en Chile». No reemplaza la alerta oficial del Estado (SAE de SENAPRED).
Uso: python3 herramientas/alerta_sismo.py [--salida datos/sismo-alerta.json] [--minutos 60] [--magnitud 6.0]
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CL = ZoneInfo("America/Santiago")


def _num(x):
    try:
        return round(float(x), 4)
    except (TypeError, ValueError):
        return None


def fuertes(csv_texto, ahora_utc, minutos=60, magnitud=6.0):
    """Filas del CSV de bajar.sismos() con magnitud >= `magnitud` y de los últimos `minutos` → lista de dict, el más nuevo primero."""
    out = []
    for f in csv.DictReader(io.StringIO(csv_texto or "")):
        try:
            mg = float(f["magnitud"])
            local = dt.datetime.strptime(f["fecha_local"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=CL)
        except (KeyError, ValueError, TypeError):
            continue
        utc = local.astimezone(dt.timezone.utc)
        if mg >= magnitud and dt.timedelta(0) <= ahora_utc - utc <= dt.timedelta(minutes=minutos):
            out.append({"id": "csn-" + local.strftime("%Y%m%d%H%M%S") + f"-{mg:.1f}", "magnitud": round(mg, 1),
                        "utc": utc.isoformat(timespec="seconds").replace("+00:00", "Z"), "hora_local": f["fecha_local"],
                        "referencia": (f.get("referencia") or "").strip()[:90] or "Chile", "fuente": "Centro Sismológico Nacional",
                        "lat": _num(f.get("lat")), "lon": _num(f.get("lon"))})   # regla 322: para avisar solo a las comunas cercanas
    return sorted(out, key=lambda x: x["utc"], reverse=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="datos/sismo-alerta.json")
    ap.add_argument("--minutos", type=int, default=60)
    ap.add_argument("--magnitud", type=float, default=6.0)
    a = ap.parse_args(argv)
    import bajar as B
    estado = {}
    texto = B.sismos(estado)
    l = fuertes(texto, dt.datetime.now(dt.timezone.utc), a.minutos, a.magnitud)
    try:
        previo = json.load(open(a.salida, encoding="utf-8"))
    except (OSError, ValueError):
        previo = {}
    if not l:
        print(f"SISMO: sin sismos de magnitud {a.magnitud} o más en {a.minutos} min · {estado.get('sismos')}")
        return 0
    if l[0]["id"] == previo.get("id"):
        print("SISMO: ya avisado", l[0]["id"])
        return 0
    os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
    json.dump(l[0], open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("SISMO NUEVO:", json.dumps(l[0], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
