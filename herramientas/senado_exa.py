#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Votaciones de Sala del Senado vía Exa (regla 378).

Germán, 16-12-2026 13:28: «Verifica si estás actualizando la información de las votaciones de la Cámara de Diputados y del Senado».
Hallazgo: la Cámara está al día (votaciones hasta el 15-12), pero el Senado quedó detenido en el 02-12. Desde el 01-12 el Senado pide
verificación humana a los programas (regla 249), así que el sitio dejó de leer su lista de Sala y su servicio de votaciones, y desde
entonces dependía de los XML que Germán sube a mano (regla 251). El Centinela no lo vio porque revisaba la hora del archivo y no la fecha
de la última votación. Las sesiones del 15-12 no estaban.

Qué hace, en peras y manzanas: Germán decidió (13-12-2026, regla 271) «ingresar a los links del Senado con un navegador web o con Exa».
Este programa usa la cuenta gratuita de Exa (secreto EXA_API_KEY) una vez al día, antes del robot de datos:
  1. Lee por Exa la lista oficial «Proyectos tratados en los últimos 15 días» del Senado y la deja en datos/senado-sala.json.
  2. Para cada boletín votado en Sala que aún no tiene su XML con esa fecha, pide por Exa el XML oficial de votaciones
     (tramitacion.senado.cl/wspublico/votaciones.php?boletin=N) y lo guarda en datos/senado-ws-manual/N.xml, el mismo lugar donde
     Germán los subía a mano. El robot de datos los usa igual (votos por senador, bancadas, conteo del mes).
Nunca se resuelve una verificación ni se cambia de identidad: si Exa no trae el documento, no se inventa nada y queda un aviso.
Tope: 1 vuelta al día y 12 documentos por vuelta (plan gratuito).
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALA = os.path.join(RAIZ, "datos", "senado-sala.json")
MANUAL = os.path.join(RAIZ, "datos", "senado-ws-manual")
LISTA = "https://tramitacion.senado.cl/appsenado/index.php?ac=ultimos_vistos&mo=tramitacion"
WS = "https://tramitacion.senado.cl/wspublico/votaciones.php?boletin={}"
TZ = ZoneInfo("America/Santiago")
TOPE = 12
SEL = {"si": "Si", "sí": "Si", "no": "No", "abstencion": "Abstencion", "abstención": "Abstencion", "pareo": "Pareo"}


def exa(urls):
    clave = os.environ.get("EXA_API_KEY", "").strip()
    if not clave:
        return None
    cuerpo = {"urls": urls, "text": {"includeHtmlTags": True, "maxCharacters": 400000}, "maxAgeHours": 0}
    req = urllib.request.Request("https://api.exa.ai/contents", data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"x-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            j = json.loads(r.read().decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        print(f"::warning::Senado vía Exa: {type(ex).__name__}: {str(ex)[:160]}")
        return None
    return {x.get("url"): x.get("text") or "" for x in j.get("results") or []}


def txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def filas_sala(t):
    """Filas de la tabla de Sala: en HTML (grid_nivel1) o en texto plano / tabla markdown."""
    out = []
    m = re.search(r'<table[^>]*grid_nivel1[\s\S]*?</table>', t or "")
    if not m:   # 16-12-2026: Exa entrega la tabla sin su id; la de Sala es la primera con columna «Resultado» (la segunda es de comisiones)
        m = next((x for x in re.finditer(r"<table[\s\S]*?</table>", t or "") if re.search(r"<th[^>]*>\s*Resultado\s*</th>", x.group(0))), None)
    if m:
        for f in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", m.group(0)):
            c = [txt(x) for x in re.findall(r"<td[^>]*>([\s\S]*?)</td>", f)]
            if len(c) >= 5 and re.match(r"\d{2}/\d{2}/\d{4}$", c[0]):
                out.append(c[:5])
    else:
        bloque = (t or "").split("| Fecha | Boletin | Comisión")[0]
        for f in re.findall(r"^\|\s*(\d{2}/\d{2}/\d{4})\s*\|(.*)$", bloque, re.M):
            c = [f[0]] + [x.strip() for x in f[1].split("|")]
            if len(c) >= 5:
                out.append(c[:5])
    filas = []
    for fe, bol, tit, eta, res in out:
        b = (re.search(r"\d{3,6}-\d{2}", bol) or [None])[0]
        if b:
            d, mm, a = fe.split("/")
            filas.append({"fecha": f"{a}-{mm}-{d}", "boletin": b, "titulo": tit[:400], "etapa": eta[:200], "resultado": res[:200]})
    return filas


def xml_de(t):
    """→ XML oficial (si Exa lo trae con etiquetas) o reconstruido desde el texto, solo si cada votación cuadra con sus totales."""
    if re.search(r"&lt;votacion&gt;", t or "", re.I):   # Exa entrega el XML escapado dentro de un <p>
        t = html.unescape(re.sub(r"</?p>", "", t))
    if re.search(r"<votacion>", t or "", re.I) and re.search(r"<SELECCION>", t or "", re.I):
        x = t.strip()
        for tag in ("votaciones", "votacion", "SESION", "FECHA", "TEMA", "SI", "NO", "ABSTENCION", "PAREO", "QUORUM", "TIPOVOTACION", "ETAPA",
                    "DETALLE_VOTACION", "VOTO", "PARLAMENTARIO", "SELECCION"):   # el robot lee las etiquetas en mayúsculas, como el servicio
            x = re.sub(rf"<(/?){tag}>", rf"<\1{tag}>", x, flags=re.I)
        return x
    t = re.sub(r"<(/?)detalle_votacion>", r"<\1DETALLE_VOTACION>", t or "", flags=re.I)
    votos = []
    for m in re.finditer(r"(\d+/\d+)\s+(\d{2}/\d{2}/\d{4})\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(.+?)\s*<DETALLE_VOTACION>(.*?)</DETALLE_VOTACION>",
                         t or "", re.S):
        ses, fe, tema, si, no, ab, pa, resto, det = m.groups()
        sel = re.findall(r"([^,]+?,\s*[^,]+?)\s+(Si|Sí|No|Abstencion|Abstención|Pareo)(?=\s|$)", det.strip())
        cuenta = {"Si": 0, "No": 0, "Abstencion": 0, "Pareo": 0}
        for _, s in sel:
            cuenta[SEL[s.lower()]] += 1
        if (cuenta["Si"], cuenta["No"], cuenta["Abstencion"]) != (int(si), int(no), int(ab)):
            print(f"  aviso: la votación {ses} del {fe} no cuadra con sus totales; no se guarda")
            continue
        q = re.match(r"(Mayoría simple|Mayoría absoluta|Quórum calificado|Quórum especial|Ley orgánica constitucional|Quórum constitucional|[^D]+?)\s+(Discusión.*)", resto)
        quorum, etapa = (q.group(1), q.group(2)) if q else ("", resto)
        vs = "".join(f"<VOTO><PARLAMENTARIO>{html.escape(n.strip())}</PARLAMENTARIO><SELECCION>{SEL[s.lower()]}</SELECCION></VOTO>" for n, s in sel)
        votos.append(f"<votacion><SESION>{ses}</SESION><FECHA>{fe}</FECHA><TEMA>{html.escape(tema.strip())}</TEMA><SI>{si}</SI><NO>{no}</NO>"
                     f"<ABSTENCION>{ab}</ABSTENCION><PAREO>{pa}</PAREO><QUORUM>{html.escape(quorum.strip())}</QUORUM>"
                     f"<TIPOVOTACION>{html.escape(etapa.strip())}</TIPOVOTACION><DETALLE_VOTACION>{vs}</DETALLE_VOTACION></votacion>")
    if not votos:
        return None
    return ("<!-- Reconstruido desde el texto que entregó Exa del servicio oficial del Senado (regla 378); totales verificados -->\n<votaciones>\n"
            + "\n".join(votos) + "\n</votaciones>\n")


def fechas_xml(x):
    return {f"{a}-{m}-{d}" for d, m, a in re.findall(r"<FECHA>(\d{2})/(\d{2})/(\d{4})</FECHA>", x or "")}


def main():
    if not os.environ.get("EXA_API_KEY"):
        print("Senado vía Exa: sin clave EXA_API_KEY; se sigue como antes")
        return 0
    hoy = dt.datetime.now(TZ).date()
    try:
        previo = json.load(open(SALA, encoding="utf-8"))
    except (OSError, ValueError):
        previo = {}
    if previo.get("revisado", "")[:10] == hoy.isoformat() and "--forzar" not in sys.argv:
        print("Senado vía Exa: ya se revisó hoy")
        return 0
    r = exa([LISTA]) or {}
    crudo = next(iter(r.values()), "")
    filas = filas_sala(crudo)
    if "--diagnostico" in sys.argv:
        print(f"Diagnóstico: {len(crudo)} caracteres · <table: {crudo.count('<table')} · grid_nivel1: {'grid_nivel1' in crudo} · '| ': {crudo.count('| ')}")
        i = max(0, crudo.find("12/2026") - 300)
        print(crudo[i:i + 1200])
    if not filas:
        print("::warning::Senado vía Exa: la lista de Sala vino vacía; queda lo anterior")
        return 0
    junt = {f"{f['fecha']}|{f['boletin']}|{f['etapa']}": f for f in (previo.get("filas") or []) if isinstance(f, dict)}
    for f in filas:
        junt[f"{f['fecha']}|{f['boletin']}|{f['etapa']}"] = f
    corte = (hoy - dt.timedelta(days=62)).isoformat()
    todas = sorted((f for f in junt.values() if f["fecha"] >= corte), key=lambda f: (f["fecha"], f["boletin"]), reverse=True)
    os.makedirs(MANUAL, exist_ok=True)
    pedir = []
    for f in todas:
        num = f["boletin"].split("-")[0]
        try:
            ya = open(os.path.join(MANUAL, f"{num}.xml"), encoding="utf-8", errors="replace").read()
        except OSError:
            ya = ""
        if f["fecha"] not in fechas_xml(ya) and num not in pedir:
            pedir.append(num)
    guardados = []
    for num in pedir[:TOPE]:
        t = next(iter((exa([WS.format(num)]) or {}).values()), "")
        x = xml_de(t)
        if not x:
            print(f"  boletín {num}: sin votación nominal publicada (o no se pudo leer)")
            if "--diagnostico" in sys.argv:
                print("    " + re.sub(r"\s+", " ", t[:700]))
            continue
        ruta = os.path.join(MANUAL, f"{num}.xml")
        try:
            antes = open(ruta, encoding="utf-8", errors="replace").read()
        except OSError:
            antes = ""
        if len(fechas_xml(x)) >= len(fechas_xml(antes)):    # nunca se reemplaza un XML por uno con menos votaciones
            open(ruta, "w", encoding="utf-8").write(x)
            guardados.append(num)
    datos = {"_nota": "Lista oficial de Sala del Senado (últimos 15 días, acumulada 62 días) leída por Exa (regla 378). No editar a mano.",
             "fuente": LISTA, "revisado": dt.datetime.now(TZ).isoformat(timespec="minutes"),
             "mas_nueva": todas[0]["fecha"] if todas else "", "filas": todas}
    json.dump(datos, open(SALA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Senado vía Exa: {len(filas)} filas de Sala (más nueva {datos['mas_nueva']}); XML guardados: {', '.join(guardados) or 'ninguno'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
