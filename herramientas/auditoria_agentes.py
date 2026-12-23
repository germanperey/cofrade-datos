"""Informe del día para la auditoría externa con CodeRabbit (regla 552, 23-12-2026).

Germán, 19:50: «Me parece excelente partir con la implementación de CodeRabbit para que realice una auditoria profunda, verificando el
funcionamiento de la plataforma y el trabajo de nuestros Agentes».

CodeRabbit revisa solicitudes de cambio (pull requests). Los agentes suben directo a main, así que el flujo auditoria-coderabbit.yml
abre cada mañana una solicitud con lo que cambió en 24 horas y le agrega este informe (auditoria/estado-agentes.md): flujos que
fallaron, luces del Semáforo, acciones del reparador, reglas nuevas y quién cambió qué. La solicitud nunca se fusiona.

Sin datos personales: solo nombres de flujos, reglas, archivos y conteos (Ley 21.719).

Uso: python3 herramientas/auditoria_agentes.py --desde 2026-12-22T10:23:00Z [--repo germanperey/cofrade-datos] > informe.md
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import subprocess
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS_BOT = re.compile(r"^(Vigía|Vuelos en vivo|Pulso|Prueba de idiomas|Panel|Semáforo|Medir velocidad|Audio|Radio|Reparador)", re.I)


def _api(ruta, token):
    req = urllib.request.Request(f"https://api.github.com/{ruta}", headers={"Authorization": f"Bearer {token}",
                                                                         "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def fallas(repo, desde, token, api=_api):
    """Corridas de flujos que terminaron en falla desde `desde`, agrupadas por flujo."""
    if not token:
        return None
    out, pagina = collections.Counter(), 1
    while pagina <= 5:
        j = api(f"repos/{repo}/actions/runs?status=failure&per_page=100&page={pagina}&created=%3E%3D{desde[:19]}Z", token)
        corridas = j.get("workflow_runs") or []
        for r in corridas:
            out[r.get("name") or r.get("path") or "?"] += 1
        if len(corridas) < 100:
            break
        pagina += 1
    return out


def _leer(ruta):
    try:
        return json.load(open(os.path.join(RAIZ, ruta), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def semaforo():
    d = _leer("datos/semaforo.json")
    luces = [x for x in d.get("luces") or [] if x.get("estado") in ("r", "a")]
    return d.get("generado", ""), luces, d.get("escalar") or []


def reparador(desde):
    b = _leer("datos/reparador.json").get("bitacora") or []
    return [x for x in b if str(x.get("hora", "")) >= desde[:19]]


def git(*args):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True).stdout


def reglas_nuevas(base):
    dif = git("diff", base, "HEAD", "--", "herramientas/correcciones-vivas.md")
    return [l[4:].strip() for l in dif.splitlines() if re.match(r"^\+## \d+", l)]


def commits(base):
    filas = [l.split("\x1f") for l in git("log", f"{base}..HEAD", "--format=%an\x1f%s").splitlines() if l]
    datos = sum(1 for _, s in filas if DATOS_BOT.match(s))
    autores = collections.Counter(a for a, _ in filas)
    codigo = [(a, s) for a, s in filas if not DATOS_BOT.match(s)]
    return len(filas), datos, autores, codigo


def informe(desde, base, repo, token, api=_api):
    hoy = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    o = [f"# Estado de la plataforma y de los agentes · {hoy}", "",
         f"Período auditado: desde {desde} (commit base `{base[:8]}`) hasta ahora.", "",
         "CodeRabbit: este archivo no se fusiona. Revísalo junto con el código del día y responde en español de Chile:",
         "1. ¿Las reparaciones de los agentes atacan la causa del problema o solo el síntoma?",
         "2. ¿Algún flujo que falló se repite y su arreglo no está en el código del día?",
         "3. ¿Las reglas nuevas tienen su prueba en pruebas.py y el código cumple lo que dicen?",
         "4. ¿Hay riesgos de seguridad, de datos personales (Ley 21.719) o de costos (servicios pagados) en lo que cambió?", ""]
    f = fallas(repo, desde, token, api)
    o.append("## Flujos que fallaron")
    if f is None:
        o.append("Sin token de GitHub: no se pudo consultar.")
    elif not f:
        o.append("Ninguno.")
    else:
        o += [f"- {n}: {c} {'falla' if c == 1 else 'fallas'}" for n, c in f.most_common()]
    gen, luces, escalar = semaforo()
    o += ["", f"## Semáforo (generado {gen or 'sin fecha'})"]
    o += [f"- {'ROJO' if x.get('estado') == 'r' else 'AMARILLO'} · {x.get('nombre')}: {str(x.get('detalle', ''))[:200]}" for x in luces] or ["Todo en verde."]
    if escalar:
        o.append(f"- Escalado a revisión humana: {json.dumps(escalar, ensure_ascii=False)[:400]}")
    rep = reparador(desde)
    o += ["", "## Acciones del Agente reparador"]
    o += [f"- {x.get('hora', '')} · {x.get('tipo', '')} {x.get('flujo', '')} · {x.get('motivo', '')} · {'ok' if x.get('ok') else 'falló'}" for x in rep[-40:]] or ["Ninguna."]
    rn = reglas_nuevas(base)
    o += ["", "## Reglas nuevas en herramientas/correcciones-vivas.md"]
    o += [f"- {r[:160]}" for r in rn] or ["Ninguna."]
    total, datos, autores, codigo = commits(base)
    o += ["", f"## Cambios: {total} commits ({datos} de datos automáticos, {total - datos} de código o reglas)"]
    o += [f"- {a}: {c}" for a, c in autores.most_common()]
    if codigo:
        o += ["", "### Commits de código o reglas"] + [f"- {s[:160]}" for _, s in codigo[:80]]
    return "\n".join(o) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--repo", default="germanperey/cofrade-datos")
    a = ap.parse_args()
    print(informe(a.desde, a.base, a.repo, os.environ.get("GH_TOKEN", "").strip()))


if __name__ == "__main__":
    main()
