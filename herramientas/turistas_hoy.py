#!/usr/bin/env python3
"""12-12-2026 (regla 258, Germán: «Prefiero que agregues esos datos dentro de la sección o la ventana que tenemos para datos de los
turistas»). Saca de la edición completa del día las fichas de «Hoy en 60 segundos» que la página «Datos para Turistas» (/bienvenida)
todavía no muestra: índice UV, pleamar de Valparaíso y próximo feriado. La UF sale del pulso en el propio sitio. El dólar, el euro y
el clima no se repiten porque esa página ya los trae. Cero invención: si una ficha no está en la edición, no se escribe.

Uso: python3 herramientas/turistas_hoy.py --fecha AAAA-MM-DD --ed /tmp/ed.html [--salida datos/turistas-hoy.json]"""
import argparse, datetime, html, json, re, sys

def fichas(texto):
    """Devuelve {título: valor en texto} de cada chip60 de «Hoy en 60 segundos»."""
    out = {}
    for m in re.finditer(r'<a class="chip60"[^>]*>(.*?)</a>', texto, re.S):
        t = re.search(r'<span class="t60">(.*?)</span>', m.group(1), re.S)
        v = re.search(r'<span class="v60">(.*?)</span>\s*$', m.group(1), re.S) or re.search(r'<span class="v60">(.*)', m.group(1), re.S)
        if not t or not v:
            continue
        limpio = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
        out[limpio(t.group(1))] = limpio(v.group(1))
    return out

def armar(fecha, texto):
    f = fichas(texto)
    d = {"fecha": fecha, "fuente": f"Cofrade News, edición del {fecha} (Hoy en 60 segundos)"}
    uv = f.get("Índice UV", "")
    m = re.match(r"(\d{1,2}(?:[.,]\d)?)\s*·\s*(Bajo|Moderado|Alto|Muy alto|Extremo)", uv)
    if m:
        d["uv"] = {"valor": m.group(1).replace(",", "."), "nivel": m.group(2)}
    pl = f.get("Pleamar Valparaíso", "")
    horas = re.findall(r"(\d{2}:\d{2})\s*\((\d+[.,]?\d*)\s*m\)", pl)
    if horas:
        d["pleamar"] = [{"hora": h, "m": a.replace(",", ".")} for h, a in horas[:2]]
    fe = f.get("Próximo feriado", "")
    m = re.match(r"(.+?)\s*·\s*(hoy|mañana|en (\d+) días)", fe)
    if m:
        n = 0 if m.group(2) == "hoy" else 1 if m.group(2) == "mañana" else int(m.group(3))
        dia = datetime.date.fromisoformat(fecha) + datetime.timedelta(days=n)
        d["feriado"] = {"nombre": m.group(1).strip(), "fecha": dia.isoformat()}
    return d

def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--fecha", required=True)
    a.add_argument("--ed", required=True)
    a.add_argument("--salida", default="datos/turistas-hoy.json")
    o = a.parse_args(argv)
    datetime.date.fromisoformat(o.fecha)
    d = armar(o.fecha, open(o.ed, encoding="utf-8", errors="replace").read())
    if not any(k in d for k in ("uv", "pleamar", "feriado")):
        print("Sin fichas de «Hoy en 60 segundos» en la edición: no se escribe nada")
        return 0
    with open(o.salida, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("Datos para Turistas:", json.dumps(d, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
