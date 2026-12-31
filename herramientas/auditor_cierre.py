#!/usr/bin/env python3
"""Auditor de cierre del día (regla 431, 20-12-2026).

Germán (20-12 00:07): «que haya un auditor al cierre de cada día que haga una verificación de todo lo que los distintos agentes,
auditores y todos los revisores que tenemos implementados [...] Si se detecta que en el día hubo que hacer ciertas correcciones,
evaluar por qué se llegó a esos errores, indistintamente que se hayan corregido, para evitar en las siguientes ediciones del diario
que se vuelva a cometer esos mismos errores».

Qué hace, cada noche a las 23:50 de Chile (y cuando se lanza a mano):
  1. Junta la evidencia del día: correcciones hechas a mano (commits de Germán y de Claude), reglas nuevas de correcciones-vivas.md,
     flujos de GitHub que fallaron, lo que anotó cada auditor (fallas, avisos, pendientes, reparaciones) y lo que hizo el Agente reparador.
  2. Revisa a los revisores: si cada auditor corrió hoy, si su informe está al día y qué tuvo que corregirse a mano sin que un auditor
     lo hubiera avisado antes (punto ciego).
  3. Detecta reincidencias: un flujo que falla 3 o más de los últimos 7 días, o un problema de auditor que ya apareció otro día.
  4. Pide a Gemini (capa gratis, varios modelos de respaldo) la causa raíz de cada corrección, qué auditor debió verla y la lección en
     una línea. Solo con los datos entregados. Sin Gemini igual deja el informe, con las causas «por analizar».
  5. Deja datos/aprendizaje/<fecha>.md y .json, actualiza datos/aprendizaje/lecciones.md (lo que leen quien escribe la edición, los
     guionistas y los auditores antes de empezar) y datos/auditor-cierre.json (resumen que vigila el centinela).

Uso:  TZ=America/Santiago python3 herramientas/auditor_cierre.py [--fecha AAAA-MM-DD] [--sin-ia]
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
CARPETA = os.path.join(DATOS, "aprendizaje")
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
HUMANOS = {"Germán Perey", "Claude"}          # correcciones hechas en sesiones con Germán
PALABRAS_CORRECCION = re.compile(r"regla \d{3}|arregl|repar|corrig|correcc|fix|error|falla|bug|roto|rota|faltab|no se|mal ", re.I)

# Revisores que se auditan: archivo, nombre visible, flujo dueño, cuántas veces debería correr al día (aprox.), campos con problemas
AUDITORES = [
    ("auditor-audios.json", "Auditor de audios", "Auditor de audios", 5, ["fallas", "avisos"], ["reparados"]),
    ("auditor-voces.json", "Auditor de voces", "Auditor de voces", 5, ["fallas", "avisos"], ["reparados", "reparaciones"]),
    ("auditor-visual-gh.json", "Revisión visual (GitHub)", "Revisión visual (5 idiomas)", 3, ["pendientes"], ["reparado_cache"]),
    ("auditor-visual.json", "Revisión visual (tarea de Claude 01:29)", "", 1, ["pendientes"], ["reparado_cache"]),
    ("centinela.json", "Centinela de contenidos", "Centinela de contenidos", 8, ["graves", "cronicos", "avisos"], []),
    ("salud-sitio.json", "Vigía del sitio", "Vigía del sitio", 8, ["graves"], ["reparaciones"]),
    ("salud-idiomas.json", "Guardián de idiomas", "Guardián de idiomas", 6, [], []),
    ("semaforo.json", "Semáforo del Panel (Agente reparador)", "", 24, ["rojos", "amarillos", "escalar"], ["acciones"]),
]

PEDIDO = """Eres el auditor de cierre de Cofrade News, un diario digital chileno que se arma solo con varios agentes automáticos
(redactor de la edición, guionistas de audio, traductor, voz, auditores visuales, de audio y de voces, centinela, vigía, guardián de
idiomas y un agente reparador). Te entrego la evidencia del día. Tu trabajo es aprender de los errores para que no se repitan.
Reglas estrictas:
- Usa SOLO los datos entregados. No inventes causas, cifras ni nombres de archivos. Si no alcanza, di «sin datos suficientes».
- Por cada corrección hecha a mano o regla nueva: qué falló, la causa raíz (el porqué de fondo, no el síntoma), por qué ningún
  auditor lo avisó antes (o cuál lo avisó), qué auditor debería vigilarlo desde ahora, una lección en una sola línea imperativa
  (máximo 200 caracteres) y una verificación automática concreta que lo atraparía. Si repite una lección anterior que te paso,
  pon su fecha en "reincide_de".
- Por cada falla de flujo (fallas_con_causa): si la causa es «caída o red de GitHub» y se recuperó sola, no es error del programa
  y no lleva lección; las demás causas sí son incidentes con su lección.
- Por cada auditor: "bien", "mejorar" o "falla", con la mejora concreta en una línea.
- Español de Chile, frases directas, sin rayas largas.
Responde solo JSON:
{"resumen": "2 o 3 frases", "incidentes": [{"que": "", "causa_raiz": "", "por_que_no_se_vio": "", "auditor": "", "leccion": "",
"verificacion": "", "reincide_de": ""}], "auditores": [{"nombre": "", "nota": "bien|mejorar|falla", "mejora": ""}]}
"""


def sh(*args):
    r = subprocess.run(list(args), cwd=RAIZ, capture_output=True, text=True)
    return r.stdout


def ventana(fecha):
    """Inicio y fin del día de Chile en UTC (Chile continental: -03:00 en verano, -04:00 en invierno)."""
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/Santiago")
    except Exception:  # noqa: BLE001
        tz = dt.timezone(dt.timedelta(hours=-3))
    d = dt.date.fromisoformat(fecha)
    ini = dt.datetime(d.year, d.month, d.day, tzinfo=tz)
    fin = ini + dt.timedelta(days=1)
    return ini.astimezone(dt.timezone.utc), fin.astimezone(dt.timezone.utc)


# ---------- 1. evidencia ----------
def commits_del_dia(ini, fin):
    out = sh("git", "log", f"--since={ini.isoformat()}", f"--until={fin.isoformat()}", "--pretty=format:%h\t%an\t%s")
    filas = []
    for linea in out.splitlines():
        p = linea.split("\t", 2)
        if len(p) == 3:
            filas.append({"hash": p[0], "autor": p[1], "asunto": p[2]})
    return filas


def clasificar(commits):
    manuales = [c for c in commits if c["autor"] in HUMANOS]
    correcciones = [c for c in manuales if PALABRAS_CORRECCION.search(c["asunto"])]
    por_autor = {}
    for c in commits:
        por_autor[c["autor"]] = por_autor.get(c["autor"], 0) + 1
    return manuales, correcciones, por_autor


def reglas_de_diff(diff):
    """Reglas nuevas agregadas a correcciones-vivas.md: número, título y el texto que sigue (recortado)."""
    reglas, actual = [], None
    for linea in diff.splitlines():
        if not linea.startswith("+") or linea.startswith("+++"):
            continue
        t = linea[1:]
        m = re.match(r"## (\d{3,4})\s*$", t)
        if m:
            actual = {"numero": int(m.group(1)), "titulo": "", "texto": ""}
            reglas.append(actual)
            continue
        if actual is None:
            continue
        if not actual["titulo"] and t.startswith("**"):
            cierre = t.find("**", 2)
            titulo = t[2:cierre] if cierre > 0 else t.strip("* ")
            actual["titulo"] = re.sub(r"^\d{1,2}-\d{1,2}-\d{4}(\s+\d{1,2}:\d{2})?\s*·\s*", "", titulo).strip().rstrip(".")
            resto = t[cierre + 2:].strip() if cierre > 0 else ""
            if resto:
                actual["texto"] = resto[:700]
        elif len(actual["texto"]) < 700:
            actual["texto"] = (actual["texto"] + " " + t.strip()).strip()[:700]
    vistos, unicas = set(), []
    for r in reglas:
        if r["numero"] not in vistos:
            vistos.add(r["numero"])
            unicas.append(r)
    return sorted(unicas, key=lambda r: r["numero"])


def reglas_del_dia(ini, fin):
    diff = sh("git", "log", f"--since={ini.isoformat()}", f"--until={fin.isoformat()}", "-p", "--pretty=format:", "--",
              "herramientas/correcciones-vivas.md")
    return reglas_de_diff(diff)


def flujos_del_dia(ini, fin):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        return None
    rango = f"{ini.strftime('%Y-%m-%dT%H:%M:%SZ')}..{(fin - dt.timedelta(seconds=1)).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    corridas, total = [], 0
    for pagina in range(1, 11):
        url = f"https://api.github.com/repos/{REPO}/actions/runs?per_page=100&page={pagina}&created={rango}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                j = json.loads(r.read().decode("utf-8"))
        except Exception as ex:  # noqa: BLE001
            print("GitHub:", type(ex).__name__, str(ex)[:120])
            break
        total = j.get("total_count", 0)
        lote = j.get("workflow_runs") or []
        corridas += lote
        if len(lote) < 100:
            break
    # Las fallas se piden aparte (status=failure): GitHub entrega como máximo 1.000 corridas por búsqueda y en un día hay más.
    fallidas = []
    for pagina in range(1, 4):
        url = f"https://api.github.com/repos/{REPO}/actions/runs?per_page=100&page={pagina}&status=failure&created={rango}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                lote = json.loads(r.read().decode("utf-8")).get("workflow_runs") or []
        except Exception as ex:  # noqa: BLE001
            print("GitHub (fallas):", type(ex).__name__, str(ex)[:120])
            break
        fallidas += lote
        if len(lote) < 100:
            break
    vistos = {c.get("id") for c in corridas}
    corridas += [c for c in fallidas if c.get("id") not in vistos]
    FALLAS_DET.clear()
    for c in sorted(corridas, key=lambda x: x.get("created_at", "")):
        if c.get("conclusion") in ("failure", "timed_out", "startup_failure"):
            despues = [x for x in corridas if x.get("name") == c.get("name") and x.get("created_at", "") > c.get("created_at", "")
                       and x.get("conclusion") == "success"]
            FALLAS_DET.append({"id": c.get("id"), "flujo": c.get("name"), "hora": c.get("created_at", ""), "url": c.get("html_url", ""),
                               "recuperado": bool(despues)})
    for f in FALLAS_DET[:40]:
        f["causa"], f["linea"] = causa_de(f["id"])
    resumen = {"__total__": {"corridas": max(len(corridas), total if corridas else 0), "fallas": 0, "canceladas": 0, "ok": 0, "ultima_falla": ""}}
    for c in corridas:
        n = c.get("name") or "?"
        e = resumen.setdefault(n, {"corridas": 0, "fallas": 0, "canceladas": 0, "ok": 0, "ultima_falla": ""})
        e["corridas"] += 1
        conc = c.get("conclusion")
        if conc == "failure":
            e["fallas"] += 1
            e["ultima_falla"] = c.get("html_url", "")
        elif conc == "cancelled":
            e["canceladas"] += 1
        elif conc == "success":
            e["ok"] += 1
    return resumen


# Germán (20-12 01:53, con 14 correos de «Run failed»): cada falla del día se clasifica por su causa leyendo su registro, y se
# dice si el sistema se recuperó solo. Una caída de GitHub no es un error del programa (no deja lección de código); una prueba
# rota, un paquete que no se instaló o un tiempo agotado sí.
CAUSAS = [
    # regla 722: «HTTP 500 (https://api.github.com/...)» lo escribe gh cuando la API de GitHub falla; el 30-12 quedó como «error del
    # programa» y la IA inventó una causa («metadatos de voz») y una prueba que no existe.
    ("caída o red de GitHub (no es error del programa)", r"Failed to connect to github\.com|returned error: 50[0-9]|bad pack header|RPC failed|"
                                                         r"HTTP 50[0-9][^\n]{0,12}api\.github\.com|HTTP 50[0-9]: [^\n]*\(https://(?:api|uploads)\.github\.com|"
                                                         r"Connection timed out|Connection reset|Could not resolve host|could not fetch .* from promisor"),
    ("prueba de pruebas.py que no calzó con el código", r"Una prueba de pruebas\.py falló|FALLA [a-z_0-9]+ (Assertion|Key|Type|Name|Value)Error"),
    ("tiempo agotado", r"has timed out|exceeded the maximum execution time|timeout-minutes"),
    ("instalación de paquetes (apt) falló", r"exit code 100|E: Unable to|Failed to fetch http.*ubuntu|dpkg was interrupted"),
    ("choque al guardar en GitHub (git)", r"CONFLICT|could not apply|failed to push|rejected"),
    ("cupo de una API agotado", r"HTTP Error 429|quota|RESOURCE_EXHAUSTED"),
    ("archivo esperado que no se creó", r"pathspec '.*' did not match|No such file or directory"),
]
FALLAS_DET = []


def causa_de(run_id):
    """Lee el registro de la falla (gh run view --log-failed) y la clasifica. → (causa, línea de error)."""
    try:
        r = subprocess.run(["gh", "run", "view", str(run_id), "-R", REPO, "--log-failed"], capture_output=True, text=True, timeout=120)
        log = r.stdout[-200000:]
    except Exception as ex:  # noqa: BLE001
        return "sin registro", f"{type(ex).__name__}"
    for causa, rx in CAUSAS:
        m = re.search(rx, log)
        if m:
            linea = log[max(0, log.rfind("\n", 0, m.start()) + 1): log.find("\n", m.end())][:220]
            return causa, re.sub(r"^.*?\d{4}-\d\d-\d\dT[\d:.]+Z\s*(##\[\w+\])?", "", linea).strip()
    err = [l for l in log.splitlines() if "##[error]" in l or "Error" in l or "Traceback" in l]
    return "error del programa", re.sub(r"^.*?\d{4}-\d\d-\d\dT[\d:.]+Z\s*(##\[\w+\])?", "", err[-1] if err else "")[-220:]


def largo(v):
    if isinstance(v, (list, dict)):
        return len(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    return 1 if v else 0


def huella(item):
    """Firma corta y estable de un problema para reconocerlo otro día: sin números, sin fechas, en minúsculas."""
    t = json.dumps(item, ensure_ascii=False, sort_keys=True) if not isinstance(item, str) else item
    t = re.sub(r"\d+", "#", t.lower())
    t = re.sub(r"[^a-záéíóúñü# ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:80]


def revisar_auditores(fecha, flujos):
    filas = []
    ahora = dt.datetime.now(dt.timezone.utc)
    for archivo, nombre, flujo, esperado, malos, buenos in AUDITORES:
        ruta = os.path.join(DATOS, archivo)
        fila = {"auditor": nombre, "archivo": archivo, "existe": os.path.exists(ruta)}
        if not fila["existe"]:
            fila["estado"] = "sin informe"
            filas.append(fila)
            continue
        try:
            d = json.load(open(ruta, encoding="utf-8"))
        except Exception as ex:  # noqa: BLE001
            fila["estado"] = f"informe ilegible ({type(ex).__name__})"
            filas.append(fila)
            continue
        cuando = d.get("generado") or d.get("revisado") or d.get("fecha") or ""
        fila["informe_de"] = str(cuando)[:19]
        fila["al_dia"] = str(cuando)[:10] == fecha or str(cuando)[:10] == (dt.date.fromisoformat(fecha) + dt.timedelta(days=1)).isoformat()
        if not fila["al_dia"] and "T" in str(cuando):
            try:
                t = dt.datetime.fromisoformat(str(cuando).replace("Z", "+00:00"))
                fila["al_dia"] = (ahora - t).total_seconds() < 30 * 3600
            except ValueError:
                pass
        fila["problemas"] = {k: largo(d.get(k)) for k in malos if k in d}
        fila["reparados"] = {k: largo(d.get(k)) for k in buenos if k in d}
        fila["detalle"] = []
        for k in malos:
            v = d.get(k)
            if isinstance(v, list):
                fila["detalle"] += [str(x)[:220] for x in v[:6]]
            elif isinstance(v, dict):
                fila["detalle"] += [f"{a}: {str(b)[:180]}" for a, b in list(v.items())[:6]]
        fila["huellas"] = sorted({huella(x) for x in fila["detalle"]})
        if flujos is not None and flujo:
            f = flujos.get(flujo, {})
            fila["corridas_hoy"] = f.get("corridas", 0)
            fila["fallas_hoy"] = f.get("fallas", 0)
            fila["esperado"] = esperado
        malos_n = sum(fila["problemas"].values())
        if not fila["al_dia"]:
            fila["estado"] = "informe atrasado"
        elif flujos is not None and flujo and fila.get("corridas_hoy", 0) == 0:
            fila["estado"] = "no corrió hoy"
        elif fila.get("fallas_hoy"):
            fila["estado"] = "el auditor mismo falló"
        elif malos_n:
            fila["estado"] = "con avisos"
        else:
            fila["estado"] = "bien"
        filas.append(fila)
    return filas


def reparador_del_dia(ini, fin):
    try:
        b = json.load(open(os.path.join(DATOS, "reparador.json"), encoding="utf-8")).get("bitacora") or []
    except Exception:  # noqa: BLE001
        return []
    salida = []
    for e in b:
        try:
            t = dt.datetime.fromisoformat(str(e.get("hora", "")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if ini <= t < fin:
            salida.append(e)
    return salida


# ---------- 2. memoria de días anteriores ----------
def leer_historial():
    try:
        return json.load(open(os.path.join(CARPETA, "historial.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def cronicos(historial, fecha, hoy_fallan, umbral=3, dias=7):
    """Flujos que fallaron en `umbral` o más de los últimos `dias` días (incluido hoy)."""
    d = dt.date.fromisoformat(fecha)
    cuenta = {f: 1 for f in hoy_fallan}
    for i in range(1, dias):
        dia = (d - dt.timedelta(days=i)).isoformat()
        for f in (historial.get(dia) or {}).get("flujos_con_falla", []):
            cuenta[f] = cuenta.get(f, 0) + 1
    return sorted([f for f, n in cuenta.items() if n >= umbral and f in hoy_fallan])


def repetidas(historial, fecha, huellas_hoy, dias=14):
    """Problemas de auditor que ya habían aparecido otro día: {huella: primera fecha vista}."""
    d = dt.date.fromisoformat(fecha)
    vistas = {}
    for i in range(dias, 0, -1):
        dia = (d - dt.timedelta(days=i)).isoformat()
        for h in (historial.get(dia) or {}).get("huellas", []):
            vistas.setdefault(h, dia)
    return {h: vistas[h] for h in huellas_hoy if h in vistas}


def lecciones_previas():
    ruta = os.path.join(CARPETA, "lecciones.json")
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []


# ---------- 3. análisis con IA: Gemini gratis y, si falla, Workers AI gratis ----------
def modelos_gemini(clave):
    """Regla 484: la misma lista que ia_gratis (todos los modelos flash; los lite y preview al final)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ia_gratis
    return ia_gratis.modelos_gemini(clave)


# Respaldo (Germán, 20-12 00:36: «si nos quedáramos sin crédito, tener de backup otro modelo LLM [...] para que este auditor nunca
# quede sin realizarse»). Workers AI de Cloudflare, capa gratis diaria que se renueva a las 21:00 de Chile (00:00 UTC): a las 23:50
# el cupo está recién renovado. Tres modelos en orden; si todos fallan, la segunda pasada de las 05:20 vuelve a intentar con todos.
# Regla 505 (21-12-2026): mistral-small primero. Cuesta unas 4 veces menos neuronas por palabra que llama-3.3-70b, y el 21-12 los robots
# gastaron 10.700 de las 10.000 neuronas gratis del día con llama-70b: el traductor del sitio se quedó sin IA y francés y alemán
# mostraron párrafos en español. llama-70b queda de segundo respaldo.
RESPALDO = ["@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/meta/llama-3.1-8b-instruct-fast"]


def json_de(t):
    """Primer objeto JSON de un texto (los modelos de respaldo a veces lo envuelven en ```json o le agregan una frase)."""
    if isinstance(t, dict):
        return t
    t = re.sub(r"^```(?:json)?|```$", "", (t or "").strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except ValueError:
        pass
    i, f = t.find("{"), t.rfind("}")
    if i >= 0 and f > i:
        try:
            return json.loads(t[i:f + 1])
        except ValueError:
            return None
    return None


def analizar_respaldo(evidencia):
    token = os.environ.get("CLOUDFLARE_AI_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not token:
        return None, "sin llave de Workers AI"
    try:
        sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
        from publicar_sitio import CUENTA
    except Exception as ex:  # noqa: BLE001
        return None, f"sin cuenta de Cloudflare ({type(ex).__name__})"
    texto = json.dumps(evidencia, ensure_ascii=False)
    if len(texto) > 18000:   # los modelos de respaldo tienen menos memoria: se recorta el detalle, nunca las reglas ni las correcciones
        ev = dict(evidencia)
        ev["auditores"] = [{k: a.get(k) for k in ("auditor", "estado", "problemas")} for a in evidencia.get("auditores", [])]
        ev["agente_reparador"] = (evidencia.get("agente_reparador") or [])[:8]
        texto = json.dumps(ev, ensure_ascii=False)[:18000]
    for modelo in RESPALDO:
        cuerpo = {"messages": [{"role": "system", "content": PEDIDO}, {"role": "user", "content": texto}],
                  "max_tokens": 3500, "temperature": 0.2}
        try:
            req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CUENTA}/ai/run/{modelo}",
                                         data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                         headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            out = json_de((j.get("result") or {}).get("response"))
            if isinstance(out, dict) and isinstance(out.get("incidentes"), list):
                return out, "Workers AI " + modelo.split("/")[-1] + " (respaldo)"
            print(f"  Respaldo {modelo.split('/')[-1]}: respuesta sin el formato pedido")
        except urllib.error.HTTPError as ex:
            print(f"  Respaldo {modelo.split('/')[-1]}: HTTP {ex.code}")
        except Exception as ex:  # noqa: BLE001
            print(f"  Respaldo {modelo.split('/')[-1]}: {type(ex).__name__} {str(ex)[:100]}")
        time.sleep(4)
    return None, "Workers AI no respondió"


def analizar(evidencia):
    if os.environ.get("SOLO_RESPALDO") == "1":   # prueba manual del respaldo desde GitHub
        out2, motor2 = analizar_respaldo(evidencia)
        return (out2, motor2) if out2 is not None else (None, motor2)
    out, motor = analizar_gemini(evidencia)
    if out is not None:
        return out, motor
    print("IA principal:", motor, "· se usa el respaldo")
    out2, motor2 = analizar_respaldo(evidencia)
    if out2 is not None:
        return out2, motor2
    return None, f"{motor}; {motor2}"


def analizar_gemini(evidencia):
    clave = os.environ.get("GEMINI_API_KEY", "")
    if not clave:
        return None, "sin clave de Gemini"
    try:
        modelos = modelos_gemini(clave)
    except Exception as ex:  # noqa: BLE001
        return None, f"no se pudo listar modelos ({type(ex).__name__})"
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": PEDIDO + json.dumps(evidencia, ensure_ascii=False)[:60000]}]}],
              "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    for modelo in modelos:
        for _ in range(2):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent",
                                             data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                             headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    j = json.loads(r.read().decode("utf-8"))
                t = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
                out = json_de(t)
                if isinstance(out, dict) and isinstance(out.get("incidentes"), list):
                    return out, "Gemini " + modelo.split("/")[-1]
            except urllib.error.HTTPError as ex:
                print(f"  Gemini {modelo.split('/')[-1]}: HTTP {ex.code}")
                if ex.code == 429:
                    break
            except Exception as ex:  # noqa: BLE001
                print(f"  Gemini {modelo.split('/')[-1]}: {type(ex).__name__} {str(ex)[:100]}")
            time.sleep(6)
    return None, "Gemini no respondió (cupo o error)"


def analisis_sin_ia(reglas, correcciones):
    inc = [{"que": f"Regla {r['numero']}: {r['titulo']}", "causa_raiz": "por analizar", "por_que_no_se_vio": "por analizar",
            "auditor": "", "leccion": f"Cumplir la regla {r['numero']}: {r['titulo']}"[:200], "verificacion": "", "reincide_de": ""}
           for r in reglas]
    if not reglas:
        inc += [{"que": c["asunto"][:200], "causa_raiz": "por analizar", "por_que_no_se_vio": "por analizar", "auditor": "",
                 "leccion": "", "verificacion": "", "reincide_de": ""} for c in correcciones[:10]]
    return {"resumen": "Análisis automático sin IA: quedan las causas por analizar.", "incidentes": inc, "auditores": []}


# ---------- 4. salidas ----------
def normal(t):
    return re.sub(r"\W+", " ", (t or "").lower()).strip()


def comprobaciones_reales(analisis, pruebas=None):
    """Regla 599 (mejora continua 25-12-2026): la IA del cierre anotó como comprobación «prueba_cache_i18n_concurrente», una prueba
    que no existe (la real era tr_cajas_no_se_pisan_581). Una guardia inventada da falsa tranquilidad: si la comprobación tiene forma
    de nombre de prueba y no está en pruebas.py, queda «por definir» y se guarda lo que dijo la IA para revisarlo."""
    if pruebas is None:
        try:
            pruebas = open(os.path.join(RAIZ, "pruebas.py"), encoding="utf-8").read()
        except OSError:
            return analisis
    reales = set(re.findall(r"^def ([a-z_][a-z0-9_]*)\(", pruebas, re.M))
    for i in (analisis or {}).get("incidentes", []):
        v = (i.get("verificacion") or "").strip()
        if comprobacion_inventada(v, reales):
            i["verificacion"], i["verificacion_ia"] = "", v
    return analisis


def comprobacion_inventada(v, reales):
    """Regla 722 (mejora continua 31-12-2026): el 30-12 la IA del cierre dejó como comprobación «python -m pytest
    tests/test_voz_metadatos.py», «test -f tests/test_voz_lector_demo_gemelo.py» y un «curl http://localhost/edicion». Ninguno existe:
    el repositorio no usa pytest ni tiene carpeta tests/ ni sitio en localhost. Es inventada si nombra una prueba que no está en
    pruebas.py, un archivo .py/.sh/.yml/.json/.js que no está en el repositorio, pytest o localhost."""
    v = (v or "").strip()
    if not v:
        return False
    if re.fullmatch(r"[a-z_][a-z0-9_]*", v) and "_" in v:
        return v not in reales
    if re.search(r"\bpytest\b|\blocalhost\b|127\.0\.0\.1", v):
        return True
    for ruta in re.findall(r"[\w./-]+\.(?:py|sh|ya?ml|json|js)\b", v):
        if "://" in ruta or ruta.startswith("datos/"):
            continue
        if not os.path.exists(os.path.join(RAIZ, ruta.lstrip("./"))):
            return True
    return False


def actualizar_lecciones(previas, fecha, analisis, dias=30):
    limite = (dt.date.fromisoformat(fecha) - dt.timedelta(days=dias)).isoformat()
    # las lecciones «fijas» (verificadas a mano, regla 435) no vencen ni se rehacen al repetir el día
    vigentes = [x for x in previas if x.get("fija") or (x.get("fecha", "") >= limite and x.get("fecha") != fecha)]
    conocidas = {normal(x["leccion"]): x for x in vigentes}
    for i in analisis.get("incidentes", []):
        if (i.get("reincide_de") or "") >= fecha:   # solo cuenta como reincidencia lo que pasó un día ANTERIOR
            i["reincide_de"] = ""
        lec = (i.get("leccion") or "").strip()
        if not lec:
            continue
        clave = normal(lec)
        if clave in conocidas:
            conocidas[clave]["veces"] = conocidas[clave].get("veces", 1) + 1
            conocidas[clave]["ultima"] = fecha
            continue
        nueva = {"fecha": fecha, "ultima": fecha, "leccion": lec[:220], "auditor": (i.get("auditor") or "")[:80],
                 "verificacion": (i.get("verificacion") or "")[:220], "reincide_de": (i.get("reincide_de") or "")[:10], "veces": 1}
        vigentes.append(nueva)
        conocidas[clave] = nueva
    vigentes.sort(key=lambda x: x.get("ultima", ""), reverse=True)   # las más recientes primero y, encima, las reincidentes
    vigentes.sort(key=lambda x: (x.get("veces", 1) > 1 or bool(x.get("reincide_de"))), reverse=True)
    vigentes.sort(key=lambda x: bool(x.get("fija")), reverse=True)   # regla 437: las fijas nunca quedan fuera del tope
    return vigentes[:60]


def fusionar_lecciones(propias, remotas):
    """Regla 437 (20-12-2026): dos corridas del Auditor de cierre empezaron antes de que se guardaran lecciones «fijas» y, al subir con
    «-X theirs», las borraron (de 8 quedaron 2). La memoria de errores solo crece: antes de subir se juntan las lecciones de esta
    corrida con las que ya están en GitHub. Ninguna fija se pierde y, si una lección está en las dos, queda la cuenta de veces mayor."""
    out, idx = [], {}
    for x in list(propias) + list(remotas):
        if not isinstance(x, dict) or not x.get("leccion"):
            continue
        k = normal(x["leccion"])
        if k in idx:
            y = idx[k]
            y["veces"] = max(y.get("veces", 1), x.get("veces", 1))
            y["ultima"] = max(y.get("ultima", ""), x.get("ultima", ""))
            y["fecha"] = min(y.get("fecha", "9"), x.get("fecha", "9"))
            if x.get("fija"):
                y["fija"] = True
            for c in ("verificacion", "reincide_de", "auditor"):
                y[c] = y.get(c) or x.get(c, "")
            continue
        idx[k] = dict(x)
        out.append(idx[k])
    out.sort(key=lambda x: x.get("ultima", ""), reverse=True)
    out.sort(key=lambda x: (bool(x.get("fija")), x.get("veces", 1) > 1 or bool(x.get("reincide_de"))), reverse=True)
    return out[:80]


def fusionar_archivo(remoto):
    """--fusionar <archivo>: junta datos/aprendizaje/lecciones.json con la copia de GitHub y rehace lecciones.md."""
    ruta = os.path.join(CARPETA, "lecciones.json")
    try:
        propias = json.load(open(ruta, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        propias = []
    try:
        remotas = json.load(open(remoto, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        remotas = []
    L = fusionar_lecciones(propias, remotas)
    json.dump(L, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fecha = max([x.get("ultima", "") for x in L] or [dt.date.today().isoformat()])
    open(os.path.join(CARPETA, "lecciones.md"), "w", encoding="utf-8").write(md_lecciones(L, fecha))
    print(f"Lecciones fusionadas: {len(propias)} de esta corrida + {len(remotas)} de GitHub = {len(L)} ({sum(1 for x in L if x.get('fija'))} fijas)")
    return 0


def md_lecciones(lecciones, fecha):
    lin = ["# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)", "",
           f"Actualizado: {fecha}. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.",
           "Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.", ""]
    if not lecciones:
        lin.append("Sin lecciones registradas todavía.")
    for x in lecciones:
        marca = "REINCIDENCIA · " if (x.get("veces", 1) > 1 or x.get("reincide_de")) else ""
        extra = f" (vigila: {x['auditor']})" if x.get("auditor") else ""
        lin.append(f"- {marca}{x['leccion']}{extra} · desde {x['fecha']}" + (f", repetida {x['veces']} veces" if x.get("veces", 1) > 1 else ""))
        if x.get("verificacion"):
            lin.append(f"  Comprobación: {x['verificacion']}")
    return "\n".join(lin) + "\n"


def md_informe(fecha, ev, analisis, motor):
    L = [f"# Auditor de cierre · {fecha}", "", f"Análisis: {motor}", ""]
    if analisis.get("resumen"):
        L += [analisis["resumen"], ""]
    L += ["## Lo que pasó hoy",
          f"- Correcciones hechas a mano: {len(ev['correcciones'])} de {len(ev['manuales'])} cambios manuales.",
          f"- Reglas nuevas: {len(ev['reglas'])}" + (f" ({', '.join(str(r['numero']) for r in ev['reglas'])})" if ev["reglas"] else "") + ".",
          f"- Arreglos automáticos del Agente reparador: {len(ev['reparador'])}."]
    if ev["flujos"] is not None:
        fallan = {n: f for n, f in ev["flujos"].items() if f["fallas"] and n != "__total__"}
        L.append(f"- Flujos de GitHub: {ev['flujos']['__total__']['corridas']} corridas, {len(fallan)} flujos con alguna falla.")
        for n, f in sorted(fallan.items(), key=lambda x: -x[1]["fallas"]):
            L.append(f"  - {n}: {f['fallas']} de {f['corridas']} fallaron")
    else:
        L.append("- Flujos de GitHub: no se pudieron leer (sin permiso en esta corrida).")
    if ev.get("fallas"):
        L += ["", "## Cada falla del día, con su causa"]
        for f in ev["fallas"]:
            L.append(f"- {f['hora'][11:16]} UTC · {f['flujo']} · {f.get('causa', '?')} · {'se recuperó solo' if f['recuperado'] else 'NO se recuperó'}"
                     + (f" · «{f['linea']}»" if f.get("linea") else ""))
    if ev["cronicos"]:
        L += ["", "## Reincidencias (lo más importante)"] + [f"- El flujo «{f}» falló 3 o más de los últimos 7 días." for f in ev["cronicos"]]
    if ev["repetidas"]:
        if not ev["cronicos"]:
            L += ["", "## Reincidencias (lo más importante)"]
        L += [f"- Problema que ya había aparecido el {d}: «{h}»" for h, d in ev["repetidas"].items()]
    L += ["", "## Revisión de los revisores"]
    for a in ev["auditores"]:
        det = ", ".join(f"{k} {v}" for k, v in (a.get("problemas") or {}).items() if v)
        L.append(f"- {a['auditor']}: {a.get('estado', '?')}" + (f" ({det})" if det else "") +
                 (f" · corrió {a['corridas_hoy']} veces" if "corridas_hoy" in a else ""))
    notas = {x.get("nombre", ""): x for x in analisis.get("auditores", [])}
    if notas:
        L += ["", "## Cómo deben mejorar los auditores"]
        L += [f"- {n}: {x.get('nota', '')} · {x.get('mejora', '')}" for n, x in notas.items() if n]
    L += ["", "## Por qué ocurrieron los errores y cómo no repetirlos"]
    if not analisis.get("incidentes"):
        L.append("- Hoy no hubo correcciones a mano ni reglas nuevas.")
    for i in analisis.get("incidentes", []):
        L += [f"### {i.get('que', '')}", f"- Causa raíz: {i.get('causa_raiz', '')}", f"- Por qué no se vio antes: {i.get('por_que_no_se_vio', '')}",
              f"- Auditor que lo vigila desde ahora: {i.get('auditor', '') or 'por definir'}", f"- Lección: {i.get('leccion', '')}",
              f"- Comprobación automática: {i.get('verificacion', '') or 'por definir'}"
              + (f" (la IA propuso «{i['verificacion_ia']}», que no existe en pruebas.py)" if i.get("verificacion_ia") else "")]
        if i.get("reincide_de"):
            L.append(f"- REINCIDENCIA: ya había pasado el {i['reincide_de']}")
    return "\n".join(L) + "\n"


def evidencia_para_ia(ev, previas):
    flujos, fallan = ev["flujos"], [n for n, f in (ev["flujos"] or {}).items() if f["fallas"] and n != "__total__"]
    return {"fecha": ev["fecha"], "reglas_nuevas": ev["reglas"], "correcciones_a_mano": [c["asunto"] for c in ev["correcciones"]][:40],
            "flujos_con_falla": {n: flujos[n] for n in fallan} if flujos else "no disponible", "flujos_cronicos": ev["cronicos"],
            "auditores": [{k: a.get(k) for k in ("auditor", "estado", "problemas", "reparados", "detalle", "corridas_hoy")} for a in ev["auditores"]],
            "problemas_repetidos": ev["repetidas"], "agente_reparador": ev["reparador"][:30],
            "fallas_con_causa": [{k: f.get(k) for k in ("flujo", "causa", "linea", "recuperado")} for f in ev.get("fallas", [])][:30],
            "lecciones_anteriores": [{"fecha": x["fecha"], "leccion": x["leccion"]} for x in previas if x.get("fecha", "") < ev["fecha"]][:25]}


def reanalizar():
    """Segunda pasada de la mañana (05:20 de Chile, cuando Google ya renovó el cupo gratis): si la noche quedó sin IA,
    se analiza la misma evidencia guardada y se rehacen el informe y las lecciones, antes de que se escriba la edición."""
    try:
        r = json.load(open(os.path.join(DATOS, "auditor-cierre.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        print("REANÁLISIS: no hay informe de cierre"); return 0
    if not str(r.get("motor", "")).startswith("sin IA"):
        print("REANÁLISIS: la noche ya tuvo IA, nada que hacer"); return 0
    fecha = r["fecha"]
    try:
        guardado = json.load(open(os.path.join(CARPETA, f"{fecha}.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        print("REANÁLISIS: falta la evidencia del", fecha); return 0
    ev = guardado["evidencia"]
    previas = [x for x in lecciones_previas() if x.get("fecha") != fecha]
    analisis, motor = analizar(evidencia_para_ia(ev, previas))
    if analisis is None:
        print("REANÁLISIS: Gemini sigue sin responder:", motor); return 0
    comprobaciones_reales(analisis)
    lecciones = actualizar_lecciones(previas, fecha, analisis)
    json.dump(lecciones, open(os.path.join(CARPETA, "lecciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(CARPETA, "lecciones.md"), "w", encoding="utf-8").write(md_lecciones(lecciones, fecha))
    motor = f"{motor} (segunda pasada de la mañana)"
    open(os.path.join(CARPETA, f"{fecha}.md"), "w", encoding="utf-8").write(md_informe(fecha, ev, analisis, motor))
    json.dump({"evidencia": ev, "analisis": analisis, "motor": motor}, open(os.path.join(CARPETA, f"{fecha}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    r.update({"motor": motor, "incidentes": len(analisis.get("incidentes", [])), "lecciones_vigentes": len(lecciones)})
    json.dump(r, open(os.path.join(DATOS, "auditor-cierre.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"REANÁLISIS {fecha} · {motor} · incidentes {r['incidentes']} · lecciones vigentes {len(lecciones)}")
    return 0


def escribir_resumen(resumen, ruta=None):
    """Regla 438: el resumen que vigila el Centinela es siempre el del día más reciente. Repasar un día viejo con --fecha
    rehace su informe y sus lecciones, pero no pisa el resumen de un día más nuevo (antes lo dejaba «atrasado 4 días»)."""
    ruta = ruta or os.path.join(DATOS, "auditor-cierre.json")
    try:
        actual = json.load(open(ruta, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        actual = {}
    if str(actual.get("fecha", "")) > str(resumen.get("fecha", "")):
        print(f"RESUMEN: se conserva el del {actual['fecha']} (más nuevo que {resumen.get('fecha')})")
        return False
    json.dump(resumen, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True


def conservar_resumen(ruta_github):
    """Antes de subir: si en GitHub ya hay un resumen de un día más nuevo, ese se queda."""
    try:
        gh = json.load(open(ruta_github, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return 0
    ruta = os.path.join(DATOS, "auditor-cierre.json")
    try:
        mio = json.load(open(ruta, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        mio = {}
    if str(gh.get("fecha", "")) > str(mio.get("fecha", "")):
        json.dump(gh, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"RESUMEN: se mantiene el de GitHub ({gh['fecha']})")
    return 0


def main(argv):
    if "--conservar-resumen" in argv:
        return conservar_resumen(argv[argv.index("--conservar-resumen") + 1])
    if "--fusionar" in argv:
        return fusionar_archivo(argv[argv.index("--fusionar") + 1])
    if "--reanalizar" in argv:
        return reanalizar()
    fecha = argv[argv.index("--fecha") + 1] if "--fecha" in argv else dt.datetime.now().strftime("%Y-%m-%d")
    ini, fin = ventana(fecha)
    commits = commits_del_dia(ini, fin)
    manuales, correcciones, por_autor = clasificar(commits)
    reglas = reglas_del_dia(ini, fin)
    flujos = flujos_del_dia(ini, fin)
    auditores = revisar_auditores(fecha, flujos)
    reparador = reparador_del_dia(ini, fin)
    historial = leer_historial()
    fallan = sorted(n for n, f in (flujos or {}).items() if f["fallas"] and n != "__total__")
    huellas_hoy = sorted({h for a in auditores for h in a.get("huellas", [])})
    ev = {"fecha": fecha, "commits_por_autor": por_autor, "manuales": manuales, "correcciones": correcciones, "reglas": reglas,
          "flujos": flujos, "auditores": auditores, "reparador": reparador,
          "cronicos": cronicos(historial, fecha, fallan), "repetidas": repetidas(historial, fecha, huellas_hoy),
          "fallas": list(FALLAS_DET)}
    previas = [x for x in lecciones_previas() if x.get("fecha") != fecha]   # al repetir un día, sus propias lecciones no cuentan como previas
    analisis, motor = (None, "sin IA (pedido)") if "--sin-ia" in argv else analizar(evidencia_para_ia(ev, previas))
    if analisis is None:
        print("IA:", motor)
        analisis = analisis_sin_ia(reglas, correcciones)
        motor = motor if motor.startswith("sin IA") else f"sin IA ({motor})"
    comprobaciones_reales(analisis)
    os.makedirs(CARPETA, exist_ok=True)
    lecciones = actualizar_lecciones(previas, fecha, analisis)
    json.dump(lecciones, open(os.path.join(CARPETA, "lecciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(CARPETA, "lecciones.md"), "w", encoding="utf-8").write(md_lecciones(lecciones, fecha))
    open(os.path.join(CARPETA, f"{fecha}.md"), "w", encoding="utf-8").write(md_informe(fecha, ev, analisis, motor))
    json.dump({"evidencia": ev, "analisis": analisis, "motor": motor}, open(os.path.join(CARPETA, f"{fecha}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    historial[fecha] = {"flujos_con_falla": fallan, "huellas": huellas_hoy, "correcciones": len(correcciones), "reglas": len(reglas)}
    corte = (dt.date.fromisoformat(fecha) - dt.timedelta(days=60)).isoformat()
    historial = {k: v for k, v in sorted(historial.items()) if k >= corte}
    json.dump(historial, open(os.path.join(CARPETA, "historial.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    resumen = {"fecha": fecha, "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "motor": motor,
               "correcciones": len(correcciones), "reglas": [r["numero"] for r in reglas], "flujos_con_falla": fallan,
               "cronicos": ev["cronicos"], "repetidas": len(ev["repetidas"]),
               "fallas": len(ev.get("fallas", [])), "sin_recuperar": [f["flujo"] for f in ev.get("fallas", []) if not f["recuperado"]],
               "por_causa": {c: sum(1 for f in ev.get("fallas", []) if f.get("causa") == c) for c in {f.get("causa") for f in ev.get("fallas", [])}},
               "auditores": {a["auditor"]: a.get("estado") for a in auditores},
               "incidentes": len(analisis.get("incidentes", [])), "lecciones_vigentes": len(lecciones)}
    escribir_resumen(resumen)
    print(f"AUDITOR DE CIERRE {fecha} · {motor} · correcciones {len(correcciones)} · reglas {len(reglas)} · flujos con falla {len(fallan)}"
          f" · crónicos {len(ev['cronicos'])} · repetidas {len(ev['repetidas'])} · lecciones vigentes {len(lecciones)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
