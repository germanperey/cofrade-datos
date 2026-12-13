"""Informe semanal de «Puente de Mando» para los socios del Dashboard (punto 11, 13-12-2026).

Germán, 02:55: «Implementa los puntos pendientes 4, 9, 11, 12 y 16». El 11 es el informe semanal premium: cada sábado, una página con la
semana en 3 líneas, los mercados de la semana, lo que pasó en Chile y el mundo, lo que viene y el radar político y regulatorio.

Lo escribe cada sábado la tarea programada «Editor del Informe semanal». Como el repositorio es público, el informe NO se guarda aquí:
va a la base privada del sitio (Cloudflare D1, tabla informes) y solo lo ven los socios en /socios.

  python3 herramientas/informe_semanal.py validar /tmp/informe.json
      Revisa el archivo antes de guardarlo en la base. Sale 1 con la lista de problemas.

Formato:
  {"fecha": "AAAA-MM-DD" (el sábado), "semana": "7 al 11 de diciembre de 2026",
   "resumen": ["frase 1", "frase 2", "frase 3"],
   "mercados": [{"indicador": "IPSA", "cierre": "10.700,92 puntos", "semana": "+0,9 %", "fuente": "Bolsa de Santiago, 11-12-2026"}, ...],
   "chile": [{"titulo", "texto", "fuente", "url"}], "mundo": [{...}],
   "viene": [{"fecha": "AAAA-MM-DD", "evento": "IPC de noviembre (INE)"}],
   "radar": [{"titulo", "texto", "fuente", "url"}],
   "fuentes": [["dato", "medio, fecha"], ...]}
"""
import datetime as dt
import json
import re
import sys

VETO = re.compile(r"\b(allende|pinochet|asesinat|homicid|balacera|narco|portonazo)", re.I)
CONSEJO = re.compile(r"\b(te recomendamos (comprar|vender)|compra(r)? ya|vend(e|er) ya|conviene comprar|conviene vender|recomendaci[oó]n de (compra|venta))", re.I)


def validar(d):
    e = []
    if not isinstance(d, dict):
        return ["no es un objeto"]
    try:
        f = dt.date.fromisoformat(d.get("fecha", ""))
        if f.weekday() != 5:
            e.append("la fecha debe ser un sábado")
    except ValueError:
        e.append("fecha inválida")
    if not str(d.get("semana", "")).strip():
        e.append("falta «semana»")
    res = d.get("resumen")
    if not (isinstance(res, list) and len(res) == 3 and all(isinstance(x, str) and 30 <= len(x) <= 320 for x in res)):
        e.append("«resumen» debe tener 3 frases de 30 a 320 caracteres")
    mer = d.get("mercados") or []
    if not (isinstance(mer, list) and len(mer) >= 4):
        e.append("«mercados» necesita al menos 4 indicadores")
    for i, m in enumerate(mer if isinstance(mer, list) else []):
        if not all(str(m.get(k, "")).strip() for k in ("indicador", "cierre", "semana", "fuente")):
            e.append(f"mercados {i + 1}: faltan indicador, cierre, semana o fuente")
    for sec, minimo in (("chile", 3), ("mundo", 3), ("radar", 2)):
        L = d.get(sec) or []
        if not (isinstance(L, list) and len(L) >= minimo):
            e.append(f"«{sec}» necesita al menos {minimo} notas")
        for i, n in enumerate(L if isinstance(L, list) else []):
            if not all(str(n.get(k, "")).strip() for k in ("titulo", "texto", "fuente")):
                e.append(f"{sec} {i + 1}: faltan título, texto o fuente")
            if n.get("url") and not re.match(r"^https?://", str(n["url"])):
                e.append(f"{sec} {i + 1}: enlace inválido")
    vi = d.get("viene") or []
    if not (isinstance(vi, list) and len(vi) >= 3):
        e.append("«viene» necesita al menos 3 fechas")
    for i, x in enumerate(vi if isinstance(vi, list) else []):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(x.get("fecha", ""))) or not str(x.get("evento", "")).strip():
            e.append(f"viene {i + 1}: fecha AAAA-MM-DD y evento")
    if not (isinstance(d.get("fuentes"), list) and len(d["fuentes"]) >= 5):
        e.append("«fuentes» necesita al menos 5 datos con su medio y fecha")
    todo = json.dumps(d, ensure_ascii=False)
    if VETO.search(todo):
        e.append("toca un tema vetado (reglas 169 y 174)")
    if CONSEJO.search(todo):
        e.append("parece un consejo de inversión: el informe informa, no recomienda")
    if len(todo) > 60000:
        e.append("demasiado largo (máximo 60.000 caracteres)")
    return e


def main(a):
    if len(a) == 3 and a[1] == "validar":
        try:
            d = json.load(open(a[2], encoding="utf-8"))
        except Exception as ex:   # noqa: BLE001
            print("ERROR: no se pudo leer:", ex)
            return 1
        e = validar(d)
        for x in e:
            print("ERROR:", x)
        print("OK" if not e else f"{len(e)} problema(s)")
        return 1 if e else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
