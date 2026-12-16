#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""«Detalles» de cada indicador (KPI) de la edición, explicados en simple (regla 383).

Germán, 16-12-2026 14:19: «al seleccionar cualquiera de los Indicadores o KPI se mostrará el fondo del color beige transparente para ese
KPI seleccionado, y donde marqué un círculo rojo colocarás una explicación fácil de entender y detallada que explicará en qué consiste el
KPI seleccionado, para que los lectores o usuarios aprendan de forma didáctica, pedagógica y entretenida de cada tema que se expone en el
Newsletter».

Qué hace, en peras y manzanas: lee la edición del día (rama «ediciones»), junta cada recuadro de indicador (nombre, valor, detalle y
fuente) y le pide a la capa gratuita de Google (GEMINI_API_KEY) una explicación corta y amable en 5 idiomas: qué mide, cómo se lee el
valor de hoy y por qué le importa a una persona en Chile. Reglas duras, revisadas aquí antes de guardar:
  · ninguna cifra que no esté en el recuadro (si aparece una cifra nueva, esa explicación se descarta);
  · sin consejos de inversión ni opiniones; largo de 120 a 420 caracteres;
  · lo que ya se explicó un día anterior para el mismo indicador se reutiliza (datos/kpi-explica/memoria.json) y solo se piden los nuevos.
Deja datos/kpi-explica/AAAA-MM-DD.json, que el sitio lee al tocar un indicador. Sin clave o si Google falla, el recuadro muestra su nombre,
valor y detalle (nunca un texto inventado).
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, "datos", "kpi-explica")
MEMORIA = os.path.join(CARPETA, "memoria.json")
TZ = ZoneInfo("America/Santiago")
IDIOMAS = ("es", "en", "pt", "fr", "de")
LOTE = 10


def txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def kpis_de(edicion):
    """[{id: '<sección>:<n>', sec, kn, kv, kd}] en el orden de la edición. Cuenta TODOS los recuadros con clase kpi dentro de cada
    section.sec (igual que el sitio al marcarlos con data-kx), aunque alguno no se pueda leer, para que los números calcen."""
    out, cuenta, sec = [], {}, ""
    for m in re.finditer(r'<section\b[^>]*class="(?:[^"]*\s)?sec(?:\s[^"]*)?"[^>]*\bid="([^"]+)"|<div\b[^>]*class="(?:[^"]*\s)?kpi(?:\s[^"]*)?"[^>]*>', edicion):
        if m.group(1):
            sec = m.group(1)
            continue
        if not sec:
            continue
        cuenta[sec] = cuenta.get(sec, 0) + 1
        fin = edicion.find("</div>", m.end())
        cuerpo = edicion[m.end():fin if fin > 0 else m.end()]
        kn = txt((re.search(r'<span class="kn">([\s\S]*?)</span>', cuerpo) or [None, ""])[1])
        mv = re.search(r'<span class="kv[^"]*">', cuerpo)
        if mv:
            resto = cuerpo[mv.end():]
            corte = re.search(r'<span class="k[dfn]"|<a\b|<br', resto)
            kv = txt(resto[:corte.start()] if corte else resto)
        else:
            kv = txt(re.sub(r'<span class="k[nfd]">[\s\S]*?</span>|<a\b[\s\S]*?</a>', " ", cuerpo))
        kd = txt(" · ".join(re.findall(r'<span class="k[df]">([\s\S]*?)</span>', cuerpo)))
        if kn and kv and sec != "indicadores":
            out.append({"id": f"{sec}:{cuenta[sec]}", "sec": sec, "kn": kn[:160], "kv": kv[:80], "kd": kd[:240], "ctx": contexto(edicion, m.start())})
    return out


CAMARA = {"c": "Cámara de Diputados", "s": "Senado"}


def contexto(edicion, pos):
    """Qué bloque es: el último título antes de la grilla y, en el Congreso, la cámara y el mes del panel."""
    g = edicion.rfind('<div class="kpis', 0, pos)
    g = g if g >= 0 else pos
    ini = edicion.rfind("<section", 0, g)
    tramo = edicion[max(0, ini, g - 8000):g]
    partes = []
    tit = re.findall(r'<(?:h3|h4)[^>]*>([\s\S]*?)</(?:h3|h4)>|<p class="bloque-tit[^"]*">([\s\S]*?)</p>|<h3 class="bloque-tit">([\s\S]*?)</h3>', tramo)
    if tit:
        partes.append(txt(next(x for x in tit[-1] if x))[:120])
    if "cg-panel" in tramo[-6000:]:
        cam = re.findall(r'data-cam="([cs])"', tramo[-6000:])
        mes = re.findall(r'data-mes="(\d{4}-\d{2})"', tramo[-6000:])
        if cam:
            partes.append(CAMARA[cam[-1]] + (f", mes {mes[-1]}" if mes else ""))
    return " · ".join(p for p in partes if p)[:200]


def huella(k):
    base = re.sub(r"\d+", "#", f"{k['sec']}|{k['kn'].lower()}|{k.get('ctx', '').lower()}")
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


NUM = re.compile(r"\d+(?:[.,]\d+)*")


def cifras(t):
    return {re.sub(r"[.,]", "", n).lstrip("0") or "0" for n in NUM.findall(t or "")}


def sana(texto, k, reutiliza=False):
    t = (texto or "").strip()
    if not (110 <= len(t) <= 440):
        return False
    if re.search(r"(.{2,12}?)\1{3,}", t) or t.count(" ") < 12:
        return False
    if re.search(r"\b(invierta|compre|venda|recomendamos|le conviene|debería invertir)\b", t, re.I):
        return False
    permitidas = cifras(k["kn"] + " " + k["kv"] + " " + k["kd"] + " " + k.get("ctx", "")) | {"1", "2", "3", "4", "5", "10", "12", "100"}
    nuevas = cifras(t) - permitidas
    if reutiliza:          # lo reutilizado no puede traer las cifras de otro día
        return not (cifras(t) - permitidas)
    return not nuevas


def gemini_modelo(clave):
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": clave})
    with urllib.request.urlopen(req, timeout=30) as r:
        ms = json.loads(r.read().decode("utf-8")).get("models") or []
    ok = [m["name"] for m in ms if "generateContent" in (m.get("supportedGenerationMethods") or []) and "flash" in m.get("name", "")
          and not re.search(r"tts|image|live|audio|embed|thinking|exp", m.get("name", ""))]
    ok.sort(key=lambda n: [int(x) for x in re.findall(r"\d+", n)], reverse=True)
    return ok[0] if ok else None


PEDIDO = """Eres el profesor amable de un diario chileno. Para cada indicador de la lista escribe una explicación en español de Chile, de 2 o 3
frases y entre 150 y 380 caracteres, que un lector sin estudios de economía o tecnología entienda: qué mide, cómo se lee el valor que aparece
y por qué le importa a una persona en Chile. El campo «contexto» dice a qué bloque pertenece (por ejemplo, qué cámara y qué mes): úsalo. Tono cercano, didáctico y entretenido, con un ejemplo cotidiano si ayuda. Reglas estrictas:
no escribas ninguna cifra que no aparezca en el indicador; no menciones el nombre de la sección ni del bloque («En cifras», «En la sección…»): empieza directo por qué mide;
no llames «proyección» ni «estimación» a un dato que el nombre no presenta así; no des consejos de inversión ni opiniones políticas; no inventes hechos.
Luego traduce cada explicación al inglés (en), portugués de Brasil (pt), francés (fr) y alemán (de), manteniendo las cifras exactas.
Responde solo un arreglo JSON de objetos {"id","es","en","pt","fr","de"} en el mismo orden.
Indicadores:
"""


def pedir(lote, clave, modelo):
    datos = [{"id": k["id"], "nombre": k["kn"], "valor": k["kv"], "detalle": k["kd"], "seccion": k["sec"], "contexto": k.get("ctx", "")} for k in lote]
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": PEDIDO + json.dumps(datos, ensure_ascii=False)}]}],
              "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}}
    for intento in range(3):
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent", data=json.dumps(cuerpo).encode("utf-8"),
                                         method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=240) as r:
                j = json.loads(r.read().decode("utf-8"))
            t = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            out = json.loads(t)
            if isinstance(out, list):
                return {str(x.get("id")): x for x in out if isinstance(x, dict)}
        except Exception as ex:  # noqa: BLE001
            print(f"  Gemini: {type(ex).__name__} {str(ex)[:120]}")
        time.sleep(25 + 15 * intento)
    return {}


def edicion(fecha):
    for ref in ("origin/ediciones", "ediciones"):
        r = subprocess.run(["git", "-C", RAIZ, "show", f"{ref}:Cofrade-News-{fecha}.html"], capture_output=True, text=True)
        if r.returncode == 0 and len(r.stdout) > 10000:
            return r.stdout
    return ""


def main():
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else dt.datetime.now(TZ).date().isoformat()
    ed = edicion(fecha)
    if not ed:
        print(f"KPI explicados: aún no está la edición del {fecha}")
        return 0
    ks = kpis_de(ed)
    os.makedirs(CARPETA, exist_ok=True)
    try:
        mem = json.load(open(MEMORIA, encoding="utf-8"))
    except (OSError, ValueError):
        mem = {}
    salida, faltan = {}, []
    for k in ks:
        h = huella(k)
        m = mem.get(h)
        if m and sana(m.get("es"), k, reutiliza=True) and not re.match(r"\s*(en|dentro de)( la| el)? (secci|bloque|apartado)", m.get("es", ""), re.I):
            salida[k["id"]] = {"kn": k["kn"], **{l: m[l] for l in IDIOMAS if m.get(l)}}
            if "--rehacer" in sys.argv:   # se vuelve a pedir, pero si Google falla queda la de antes
                faltan.append(k)
        else:
            faltan.append(k)
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    modelo = None
    if faltan and clave:
        try:
            modelo = gemini_modelo(clave)
        except Exception as ex:  # noqa: BLE001
            print(f"::warning::KPI explicados: Google no respondió ({type(ex).__name__})")
    if modelo:
        print(f"KPI explicados: {len(faltan)} nuevos con {modelo}")
        for i in range(0, len(faltan), LOTE):
            if i:
                time.sleep(22)
            lote = faltan[i:i + LOTE]
            r = pedir(lote, clave, modelo)
            for k in lote:
                x = r.get(k["id"]) or {}
                if not sana(x.get("es"), k):
                    print(f"  descartada {k['id']} «{k['kn'][:50]}»")
                    continue
                lim = re.sub(r"^\s*(en|dentro de)( la| el)? (secci[oó]n|bloque|apartado)[^,.]{0,60},\s*", "", x["es"], flags=re.I)
                if lim != x["es"] and sana(lim, k):
                    x["es"] = lim[0].upper() + lim[1:]
                e = {"kn": k["kn"], "es": x["es"].strip()}
                for l in IDIOMAS[1:]:
                    if sana(x.get(l), k):
                        e[l] = x[l].strip()
                salida[k["id"]] = e
                mem[huella(k)] = {l: e[l] for l in IDIOMAS if e.get(l)}
    datos = {"_nota": "Explicación en simple de cada indicador de la edición (regla 383). La arma herramientas/kpi_explica.py. No editar a mano.",
             "fecha": fecha, "generado": dt.datetime.now(TZ).isoformat(timespec="minutes"), "total": len(ks), "kpis": salida}
    json.dump(datos, open(os.path.join(CARPETA, f"{fecha}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(mem, open(MEMORIA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    estado = {"_nota": "Estado de los indicadores explicados (regla 383). Lo vigila herramientas/centinela.py.", "generado": datos["generado"],
              "fecha": fecha, "explicados": len(salida), "total": len(ks)}
    json.dump(estado, open(os.path.join(RAIZ, "datos", "kpi-explica-estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"KPI explicados {fecha}: {len(salida)} de {len(ks)} indicadores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
