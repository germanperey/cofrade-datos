#!/usr/bin/env python3
"""Agente reparador del Semáforo (regla 273, 13-12-2026).

Germán, 04:48: «Cuando el semáforo del Panel de Administración muestra un error en amarillo o rojo debe ser reparado inmediatamente
de forma automática, para que siempre tengas un Agente atento, monitoreando cualquier fallo... Y toda la programación debe tener
"flags" por cada funcionalidad para que informe al Agente cuando algo falle, para que sea reparado inmediatamente».

Corre cada 15 minutos en GitHub (reparador.yml), gratis. Hace 3 cosas:
  1. Banderas de GitHub: mira la última corrida de cada flujo automático. Una corrida fallida es una bandera roja. La primera vez,
     el reparador vuelve a lanzar ese flujo (con el código más nuevo); si vuelve a fallar, la deja para el Agente de Claude.
  2. Semáforo: lee www.cofrad.es/salud/semaforo.json (lo mismo que ve el Panel, más las banderas que el propio sitio anota cuando
     una página o una tarea falla). Por cada luz en amarillo o rojo aplica su reparación conocida (vuelve a correr el auditor que
     corresponde). Cada reparación se intenta como máximo una vez cada 2 horas, para no dar vueltas en círculo.
  3. Escalar: lo que sigue en amarillo o rojo después de su reparación, o no tiene reparación conocida, queda en la lista
     «escalar» de datos/semaforo.json. El «Agente reparador» de Claude (tarea programada cada hora) lee esa lista, busca la causa
     en el código, la corrige, prueba y avisa a Germán.
Deja datos/semaforo.json (lo que vio y lo que escaló) y datos/reparador.json (bitácora de acciones).

Uso: python3 herramientas/reparador.py [--sin-red]
"""
import datetime as dt
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
API = "https://api.github.com"
SEMAFORO_URL = "https://www.cofrad.es/salud/semaforo.json"
UA = "CofradeNews-Reparador/1.0 (+https://www.cofrad.es)"
ESPERA_H = 2          # horas entre dos intentos de la misma reparación
VIGENCIA_H = 30       # una corrida fallida más vieja que esto ya no se relanza (otra corrida la reemplaza)

# Flujos que son diagnósticos manuales o pruebas: su falla no es una bandera del diario
NO_BANDERA = {"Sonda de fuentes (diagnóstico)", "Buscador de radios (diagnóstico)", "trailer", "Comprobar páginas en vivo",
              "Diagnóstico del puente del Senado", "Radio Cofradía (demo de voces de Paloma)", "Agente reparador del Semáforo"}

# Luz del Semáforo → flujos que la reparan (en orden). Lista vacía = sin reparación conocida: se escala de inmediato.
REPARA = [
    ("Edición de hoy (puerta)", ["edicion-segura.yml"]),
    ("Centinela", ["vigia.yml", "centinela.yml"]),
    ("Vigía del sitio", ["vigia.yml"]),
    ("Idiomas", ["guardian-idiomas.yml"]),
    ("Revisión visual", ["auditor-visual.yml"]),
    ("Auditor de voces", ["auditor-voces.yml"]),
    ("Auditor de audios", ["auditor-audios.yml"]),
    ("Último despliegue del sitio", ["publicar-sitio.yml"]),
    ("Flujos automáticos", []),
    ("Banderas del sitio", []),
    ("Cupo gratis de Exa", []),
    ("Botones del Panel", []),
]


def ahora():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def leer(ruta, defecto):
    try:
        return json.load(open(os.path.join(RAIZ, ruta), encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def flujos_para(nombre):
    """Nombre de la luz → (encontrada, lista de flujos que la reparan)."""
    for prefijo, fl in REPARA:
        if nombre.startswith(prefijo):
            return True, fl
    return False, []


def puede(estado, clave, t):
    """¿Pasaron ESPERA_H horas desde el último intento de esta reparación?"""
    previo = (estado.get("intentos") or {}).get(clave)
    if not previo:
        return True
    try:
        return (t - dt.datetime.fromisoformat(previo.replace("Z", "+00:00"))).total_seconds() >= ESPERA_H * 3600
    except ValueError:
        return True


def minutos_desde(estado, clave, t):
    previo = (estado.get("intentos") or {}).get(clave)
    try:
        return (t - dt.datetime.fromisoformat(previo.replace("Z", "+00:00"))).total_seconds() / 60 if previo else 1e9
    except ValueError:
        return 1e9


def decidir(luces, corridas, estado, t):
    """Lógica pura (se prueba sin red). luces = [{nombre, estado, detalle}] del Semáforo; corridas = última corrida por flujo
    [{nombre, archivo, conclusion, creada, intento, id}]. → (acciones, banderas, escalar, estado_nuevo)."""
    estado = {"intentos": dict(estado.get("intentos") or {}), "previos": dict(estado.get("previos") or {})}
    acciones, banderas, escalar = [], [], []
    # 1. Banderas de GitHub: la última corrida de cada flujo
    for c in corridas:
        if c["nombre"] in NO_BANDERA or c.get("conclusion") not in ("failure", "timed_out", "startup_failure"):
            continue
        banderas.append({"nombre": c["nombre"], "detalle": f"falló el {c['creada']}", "url": c.get("url", "")})
        try:
            edad_h = (t - dt.datetime.fromisoformat(c["creada"].replace("Z", "+00:00"))).total_seconds() / 3600
        except ValueError:
            edad_h = 0
        clave = "flujo:" + c["archivo"]
        if edad_h <= VIGENCIA_H and puede(estado, clave, t) and not (estado["previos"].get(clave) == c["id"]):
            acciones.append({"tipo": "relanzar", "flujo": c["archivo"], "motivo": f"«{c['nombre']}» falló"})
            estado["intentos"][clave] = iso(t)
            estado["previos"][clave] = c["id"]
        else:
            escalar.append({"luz": f"Flujo «{c['nombre']}»", "detalle": f"falló otra vez después de relanzarlo ({c['creada']})", "url": c.get("url", "")})
    # 2. Semáforo
    for L in luces:
        if L.get("estado") not in ("a", "r"):
            continue
        conocida, fl = flujos_para(L.get("nombre", ""))
        clave = "luz:" + L.get("nombre", "")[:40]
        if conocida and fl and puede(estado, clave, t):
            for f in fl:
                acciones.append({"tipo": "relanzar", "flujo": f, "motivo": f"{L['nombre']} en {'rojo' if L['estado'] == 'r' else 'amarillo'}"})
            estado["intentos"][clave] = iso(t)
        elif L.get("nombre", "").startswith("Flujos automáticos"):
            continue   # ya lo cubre el paso 1
        elif conocida and fl and minutos_desde(estado, clave, t) < 45:
            continue   # su reparación se lanzó hace poco: se le da tiempo antes de escalar
        else:
            escalar.append({"luz": L["nombre"], "estado": L["estado"], "detalle": str(L.get("detalle", ""))[:300],
                            "por": "sin reparación automática conocida" if not fl else "siguió igual después de su reparación"})
    # no relanzar dos veces el mismo flujo en la misma vuelta
    vistos, unicas = set(), []
    for a in acciones:
        if a["flujo"] not in vistos:
            vistos.add(a["flujo"]); unicas.append(a)
    return unicas, banderas, escalar, estado


def gh(metodo, ruta, **kw):
    import requests
    tok = os.environ.get("GITHUB_TOKEN", "")
    h = {"Accept": "application/vnd.github+json", "User-Agent": UA, **({"Authorization": f"Bearer {tok}"} if tok else {})}
    try:
        return requests.request(metodo, API + ruta, headers=h, timeout=30, **kw)
    except requests.RequestException:
        return None


def ultimas_corridas():
    r = gh("GET", f"/repos/{REPO}/actions/runs?per_page=100&exclude_pull_requests=true")
    if r is None or r.status_code != 200:
        return None
    vistas, res = set(), []
    for c in r.json().get("workflow_runs", []):
        archivo = os.path.basename(c.get("path", ""))
        if archivo in vistas or c.get("status") != "completed":
            if c.get("status") != "completed":
                vistas.add(archivo)   # hay una corrida en curso: la anterior fallida ya no cuenta
            continue
        vistas.add(archivo)
        res.append({"nombre": c.get("name", archivo), "archivo": archivo, "conclusion": c.get("conclusion"), "creada": c.get("created_at", ""),
                    "intento": c.get("run_attempt", 1), "id": c.get("id"), "url": c.get("html_url", "")})
    return res


def semaforo():
    import requests
    try:
        r = requests.get(SEMAFORO_URL, headers={"User-Agent": UA}, timeout=40)
        return r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None


def main(argv):
    t = ahora()
    estado = leer("datos/reparador.json", {})
    sin_red = "--sin-red" in argv
    S = None if sin_red else semaforo()
    corridas = [] if sin_red else (ultimas_corridas() or [])
    luces = (S or {}).get("L") or []
    if S is None and not sin_red:
        luces = [{"nombre": "Semáforo del sitio", "estado": "r", "detalle": "No se pudo leer www.cofrad.es/salud/semaforo.json"}]
    acciones, banderas, escalar, nuevo = decidir(luces, corridas, estado, t)
    hechas = []
    for a in acciones:
        r = None if sin_red else gh("POST", f"/repos/{REPO}/actions/workflows/{a['flujo']}/dispatches", json={"ref": "main"})
        a["ok"] = bool(r is not None and r.status_code == 204)
        hechas.append({**a, "hora": iso(t)})
        print(("RELANZADO " if a["ok"] else "NO SE PUDO ") + f"{a['flujo']} · {a['motivo']}")
    for e in escalar:
        print(f"ESCALAR   {e['luz']} · {e.get('detalle', '')}")
    if not acciones and not escalar:
        print("TODO EN VERDE · nada que reparar")
    bitacora = (hechas + list(estado.get("bitacora") or []))[:60]
    rojos = sum(1 for L in luces if L.get("estado") == "r")
    amar = sum(1 for L in luces if L.get("estado") == "a")
    json.dump({"generado": iso(t), "estado": "r" if rojos else ("a" if amar else "v"), "rojos": rojos, "amarillos": amar,
               "luces": luces, "banderas_github": banderas, "acciones": hechas, "escalar": escalar},
              open(os.path.join(RAIZ, "datos/semaforo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"generado": iso(t), **nuevo, "bitacora": bitacora}, open(os.path.join(RAIZ, "datos/reparador.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
