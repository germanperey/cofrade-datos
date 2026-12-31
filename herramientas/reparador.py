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
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
API = "https://api.github.com"
SEMAFORO_URL = "https://www.cofrad.es/salud/semaforo.json"
UA = "CofradeNews-Reparador/1.0 (+https://www.cofrad.es)"
ESPERA_H = 1          # horas entre dos intentos de la misma reparación (20-12-2026, Germán: «tiene que comenzar la reparación en forma inmediata»; antes 2)
VIGENCIA_H = 30       # una corrida fallida más vieja que esto ya no se relanza (otra corrida la reemplaza)

# Flujos que son diagnósticos manuales o pruebas: su falla no es una bandera del diario
NO_BANDERA = {"Sonda de fuentes (diagnóstico)", "Buscador de radios (diagnóstico)", "trailer", "Comprobar páginas en vivo",
              "Diagnóstico del puente del Senado", "Radio Cofradía (demo de voces de Paloma)", "Agente reparador del Semáforo",
              "Radio Cofradía (demo del diálogo vivo)", "Prueba del oído en la nube", "Prueba del oído en el aparato (Plan C2)"}   # regla 334: prueba manual, no producción

# Luz del Semáforo → flujos que la reparan (en orden). Lista vacía = sin reparación conocida: se escala de inmediato.
REPARA = [
    ("Edición de hoy (puerta)", ["edicion-segura.yml"]),
    ("Centinela", ["vigia.yml", "centinela.yml"]),
    ("Vigía del sitio", ["vigia.yml"]),
    ("Idiomas", ["guardian-idiomas.yml"]),
    # regla 374: «idioma mezclado» lo arregla el Guardián de idiomas (y al terminar vuelve a pedir la revisión visual)
    ("Revisión visual", ["guardian-idiomas.yml", "auditor-visual.yml"]),
    ("Auditor de voces", ["auditor-voces.yml"]),
    ("Auditor de audios", ["auditor-audios.yml"]),
    ("Último despliegue del sitio", ["publicar-sitio.yml"]),
    ("Flujos automáticos", []),
    ("Banderas del sitio", []),
    ("Cupo gratis de Exa", []),
    ("Fuentes por noticia", []),   # regla 733: meta editorial, se escala una vez al día
    ("Botones del Panel", []),
    ("Base de datos del sitio (D1)", []),   # regla 277: sin arreglo automático seguro; lo resuelve el Agente de Claude
    # Regla 565 (24-12-2026): si una red no publicó el video del día, se vuelve a publicar (el flujo no repite lo que ya salió)
    ("Crecimiento de lectores", ["redes-dia.yml"]),
]

D1_LIMITE = 5_000_000   # filas leídas al día en el plan gratis de Cloudflare D1 (se reinicia a las 00:00 UTC)


def luz_d1(filas_leidas, hora_utc, ultimas_2h=None, ventana_h=2.0):
    """Regla 277 (13-12-2026, alerta de Cloudflare «D1 al 77 %»). Proyecta el cierre del día (00:00 UTC) con el ritmo de las últimas
    2 horas (si no hay, con el promedio del día). Rojo si la proyección pasa del cupo o ya va en 95 %; amarillo si la proyección pasa
    del 85 % o ya va en 75 %. None si no hay dato."""
    if filas_leidas is None:
        return None
    pct = 100 * filas_leidas / D1_LIMITE
    horas = max(1.0, hora_utc)
    # Regla 280: la ventana es la última hora real (hora anterior completa + la actual en curso), no «2 horas» que con horas
    # redondeadas eran casi 3 y arrastraban un pico ya corregido (13-12-2026: decía 247 % con el ritmo ya en ~3.000 filas/hora).
    ritmo = (ultimas_2h / max(0.25, ventana_h)) if ultimas_2h is not None else filas_leidas / horas
    resto = ritmo * max(0.0, 24 - hora_utc)
    proy = 100 * min(filas_leidas + resto, 10 * D1_LIMITE) / D1_LIMITE
    estado = "r" if pct >= 95 or proy >= 100 else ("a" if pct >= 75 or proy >= 85 else "v")
    vent = "de la última hora" if ultimas_2h is not None and ventana_h < 2 else "de las últimas 2 horas"
    txt = (f"{pct:.0f} % del cupo gratis diario de lecturas ({filas_leidas:,} de {D1_LIMITE:,} filas); al ritmo {vent} "
           f"cerraría el día en {proy:.0f} % (se reinicia a las 21:00 de Chile en verano).").replace(",", ".")
    # Regla 379 (16-12-2026): con el cupo ya pasado, D1 rechaza toda lectura (error 7500) hasta las 00:00 UTC, así que la medición
    # por hora sale casi en cero. Eso NO es «ritmo normal»: las reglas 280 y 284 lo leían así y decían «El pico ya pasó» mientras la
    # base estaba caída para el Panel y el Vigía (lo advirtió la regla 285). Ahora se dice la verdad y se escala UNA vez al día.
    if pct >= 100:
        txt = (f"Cupo diario agotado: {pct:.0f} % ({filas_leidas:,} de {D1_LIMITE:,} filas leídas). Desde que pasó el tope, la base "
               f"rechaza las lecturas hasta las 21:00 de Chile (00:00 UTC): el Panel y el Vigía muestran sus copias de respaldo. "
               f"Las cifras por hora salen casi en cero porque la base rechaza, no porque el ritmo sea normal.").replace(",", ".")
        return {"nombre": "Base de datos del sitio (D1)", "estado": "r", "detalle": txt, "agotada": True}
    # Regla 507 (21-12-2026, Panel en rojo a las 22:04 con 7 %): justo después del reinicio (00:00 UTC) corren las tareas de la
    # medianoche (traducciones, conteos del guardián de idiomas) y esa hora leyó 346.100 filas; una hora normal lee 40.000 a 155.000.
    # Proyectar ese arranque por 23 horas daba 167 % sin riesgo real. Antes de las 02:30 UTC, con menos de 20 % usado, la proyección
    # sola deja amarillo; un desborde de verdad (más de 1.000.000 de filas en ese rato) sigue en rojo.
    arranque = estado == "r" and hora_utc < 2.5 and pct < 20
    if arranque:
        estado = "a"
        txt += " Es el arranque del día (tareas de la medianoche): la proyección se confirma después de las 23:30 de Chile."
    pasajera = pct >= 95 and resto < 0.1 * D1_LIMITE
    if pasajera:
        txt += " El pico ya pasó: el ritmo actual es normal y la luz se apaga sola al reiniciarse el cupo."
    # Regla 541 (23-12-2026, D1 escalado con 20 % usado): un despliegue del sitio (09:35 UTC) vacía la memoria de traducciones del
    # Worker y la hora siguiente relee D1 (296.000 filas; una hora normal lee 40.000 a 155.000). Proyectar ese rellenado por 13 horas
    # daba 89 % con el promedio del día en 44 % (ayer cerró en 51 %). Un amarillo que viene SOLO de la proyección, con menos de 50 %
    # usado y el promedio del día proyectando menos de 60 %, se muestra pero no se escala. El rojo nunca se marca así.
    proy_dia = 100 * (filas_leidas / horas) * 24 / D1_LIMITE
    relleno = estado == "a" and not arranque and pct < 50 and proy_dia < 60
    if relleno:
        txt += f" Con el promedio del día cerraría en {proy_dia:.0f} %: es un pico pasajero (p. ej., tras publicar el sitio), no se escala."
    # Regla 284: con el pico ya pasado no hay nada que cortar, así que la luz se muestra pero no se escala al Agente cada hora.
    # Regla 508 (22-12-2026): ese amarillo del arranque es provisional por diseño (regla 507), así que tampoco se escala al Agente:
    # el 22-12 a las 01:39 UTC lo escaló con 8 % usado y la hora siguiente ya iba en ritmo normal (59.000 filas en 40 minutos).
    # Después de las 02:30 UTC la luz se vuelve a medir sin esta marca y, si el ritmo sigue alto, se escala como siempre.
    return {"nombre": "Base de datos del sitio (D1)", "estado": estado, "detalle": txt, **({"pasajera": True} if pasajera or arranque or relleno else {})}


def d1_filas_hoy():
    """Filas leídas hoy (UTC) en todas las bases D1 de la cuenta, con la llave CLOUDFLARE_API_TOKEN. None si la llave no alcanza."""
    import requests
    tok = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not tok:
        return None
    h = {"Authorization": f"Bearer {tok}", "User-Agent": UA}
    try:
        cuentas = requests.get("https://api.cloudflare.com/client/v4/accounts", headers=h, timeout=30).json().get("result") or []
        if not cuentas:
            return None
        hoy = ahora().strftime("%Y-%m-%d")
        q = ("query($a:String!,$d:Date!){viewer{accounts(filter:{accountTag:$a}){d1AnalyticsAdaptiveGroups(limit:200,"
             "filter:{date:$d}){sum{rowsRead} dimensions{datetimeHour}}}}}")
        r = requests.post("https://api.cloudflare.com/client/v4/graphql", headers=h, timeout=30,
                          json={"query": q, "variables": {"a": cuentas[0]["id"], "d": hoy}}).json()
        if r.get("errors"):
            print("D1: la llave no puede leer el uso:", str(r["errors"])[:200])
            return None
        g = r["data"]["viewer"]["accounts"][0]["d1AnalyticsAdaptiveGroups"]
        t = ahora()
        corte = (t - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H")   # regla 280: hora anterior completa + la actual en curso
        ult = sum(int(x["sum"]["rowsRead"]) for x in g if str(x["dimensions"]["datetimeHour"])[:13] >= corte)
        return sum(int(x["sum"]["rowsRead"]) for x in g), ult, 1 + t.minute / 60
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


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


def idiomas_provisional(L, t):
    """Regla 371: Idiomas en amarillo solo porque hay frases con el traductor provisional (Argos, regla 216), con todo
    sobre 99 % y revisado hoy. Lo resuelve el Traductor de respaldo (08:47, 12:47 y 15:47); relanzar o escalar no lo cambia."""
    d = str(L.get("detalle", ""))
    if L.get("estado") != "a" or not L.get("nombre", "").startswith("Idiomas") or "traductor provisional" not in d:
        return False
    pcts = [float(x.replace(",", ".")) for x in re.findall(r"[A-Z]{2} (\d+(?:,\d+)?) %", d)]
    m = re.search(r"revisado el (\d\d-\d\d-\d{4})", d)
    hoy = {(t - dt.timedelta(hours=h)).strftime("%d-%m-%Y") for h in (0, 4)}
    return bool(pcts) and min(pcts) >= 99 and bool(m) and m.group(1) in hoy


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


def en_reparacion(estado, t, horas=3):
    """20-12-2026 14:29 (Germán: «esa alerta sea simplemente un aviso de algo que ocurrió, pero que se está corrigiendo de manera
    inmediata»): las luces con una reparación lanzada en las últimas horas, para que el Panel diga «en reparación desde HH:MM»."""
    out = []
    for k, v in (estado.get("intentos") or {}).items():
        if not k.startswith("luz:"):
            continue
        try:
            edad = (t - dt.datetime.fromisoformat(v.replace("Z", "+00:00"))).total_seconds() / 3600
        except ValueError:
            continue
        if 0 <= edad <= horas:
            out.append({"luz": k[4:], "desde": v, "flujos": flujos_para(k[4:])[1]})
    return out


def en_curso(runs):
    """Regla 707: archivos de los flujos que tienen una corrida sin terminar (en cola o corriendo)."""
    return {os.path.basename(c.get("path", "")) for c in (runs or []) if c.get("status") != "completed"}


def decidir(luces, corridas, estado, t, corriendo=frozenset()):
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
        if L.get("agotada"):
            # Regla 379: D1 sin cupo. No hay arreglo inmediato (vuelve sola a las 00:00 UTC), pero SÍ hay que buscar qué consulta
            # gastó el cupo. Se escala durante 2 horas desde que se vio (el Agente de Claude corre cada hora, así alcanza a verla)
            # y después no se repite ese día.
            clave = "d1_agotada:" + t.strftime("%Y-%m-%d")
            estado["intentos"].setdefault(clave, iso(t))
            if minutos_desde(estado, clave, t) < 120:
                escalar.append({"luz": L["nombre"], "estado": "r", "detalle": str(L.get("detalle", ""))[:300],
                                "por": "cupo diario agotado: buscar qué consulta lo gastó (d1QueriesAdaptiveGroups); la base vuelve sola a las 21:00 de Chile"})
            continue
        if L.get("estado") in ("a", "r") and str(L.get("nombre", "")).startswith("Cupo gratis de Exa") \
                and "se acabó el saldo gratis" in str(L.get("detalle", "")):
            # Regla 696 (29-12-2026): Exa sin saldo gratis (402) no tiene arreglo sin pagar; el pulso sigue sin Exa y vuelve a
            # probar el día 1. Se escala solo la primera vez en el mes (70 minutos), no en cada vuelta.
            clave = "exa_agotado:" + t.strftime("%Y-%m")
            estado["intentos"].setdefault(clave, iso(t))
            if minutos_desde(estado, clave, t) < 70:
                escalar.append({"luz": L["nombre"], "estado": L["estado"], "detalle": str(L.get("detalle", ""))[:300],
                                "por": "saldo gratis de Exa agotado: vuelve solo el día 1 del mes; no hay arreglo sin pagar"})
            continue
        if L.get("estado") in ("a", "r") and str(L.get("nombre", "")).startswith("Fuentes por noticia"):
            # Regla 733 (31-12-2026): «Fuentes por noticia» (regla 732) mide cuántas noticias traen dos o más medios. Es una meta
            # editorial que sube sola con el descubridor diario de fuentes (regla 731), no una falla que se arregle relanzando un
            # flujo ni inventando medios. Se escala una vez al día (70 minutos), no en cada vuelta de 15 minutos.
            clave = "fuentes:" + t.strftime("%Y-%m-%d")
            estado["intentos"].setdefault(clave, iso(t))
            if minutos_desde(estado, clave, t) < 70:
                escalar.append({"luz": L["nombre"], "estado": L["estado"], "detalle": str(L.get("detalle", ""))[:300],
                                "por": "meta editorial diaria: sube con el descubridor de fuentes (regla 731); no se arregla relanzando"})
            continue
        if L.get("estado") in ("a", "r") and L.get("una_vez_al_dia"):
            # Regla 565: una baja de lectores o una semana sin inscritos no es una falla técnica que se arregle relanzando un flujo.
            # El Agente de Claude la revisa una vez al día (durante 70 minutos desde que se vio, para que su vuelta de cada hora la tome).
            clave = "diaria:" + L.get("nombre", "")[:40] + ":" + t.strftime("%Y-%m-%d")
            estado["intentos"].setdefault(clave, iso(t))
            if minutos_desde(estado, clave, t) < 70:
                escalar.append({"luz": L["nombre"], "estado": L["estado"], "detalle": str(L.get("detalle", ""))[:300],
                                "por": "revisión diaria del crecimiento: ver qué canal trajo menos lectores y reforzarlo (redes, envío, Google)"})
            continue
        if L.get("estado") not in ("a", "r") or L.get("pasajera") or idiomas_provisional(L, t):
            continue   # regla 284: una luz «pasajera» (D1 con el pico ya pasado) se apaga sola; no se escala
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
        elif L.get("nombre", "").startswith("Auditor de voces") and "voz del aparato" in str(L.get("detalle", "")) \
                and "voz-neuronal.yml" in corriendo:
            continue   # regla 707: la grabación que arregla esas frases sigue corriendo; se escala solo si sigue igual al terminar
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


def corridas_api():
    r = gh("GET", f"/repos/{REPO}/actions/runs?per_page=100&exclude_pull_requests=true")
    if r is None or r.status_code != 200:
        return None
    return r.json().get("workflow_runs", [])


def ultimas_corridas(runs):
    if runs is None:
        return None
    vistas, res = set(), []
    for c in runs:
        archivo = os.path.basename(c.get("path", ""))
        if archivo in vistas or c.get("status") != "completed":
            if c.get("status") != "completed":
                vistas.add(archivo)   # hay una corrida en curso: la anterior fallida ya no cuenta
            continue
        vistas.add(archivo)
        res.append({"nombre": c.get("name", archivo), "archivo": archivo, "conclusion": c.get("conclusion"), "creada": c.get("created_at", ""),
                    "intento": c.get("run_attempt", 1), "id": c.get("id"), "url": c.get("html_url", "")})
    return res


# ---- Reloj de respaldo (regla 277, 13-12-2026) ----
# El 13-12-2026 se comprobó que el reloj de GitHub casi no dispara en este repositorio: el reparador (cada 15 minutos) nunca partió
# solo, el Vigía (cada 3 horas) partió 2 o 3 veces al día y los auditores de voces y audios no corrieron en la mañana. Por eso el
# Semáforo amanecía en rojo. Ahora, en cada vuelta, el reparador revisa el horario escrito en cada flujo y lanza el que debió partir
# hace más de 20 minutos (y menos de 6 horas) y no partió. Así basta con que algo despierte al reparador (una falla, la tarea de
# Claude cada hora o cron-job.org) para que todo el resto cumpla su horario.
RELOJ_FUERA = {"alertas.yml", "reparador.yml"}   # alertas corre cada 5 minutos: no se persigue; el reparador no se lanza a sí mismo


def _campo(txt, lo, hi):
    vals = set()
    for parte in txt.split(","):
        paso = 1
        if "/" in parte:
            parte, p = parte.split("/"); paso = int(p)
        if parte == "*":
            a, b = lo, hi
        elif "-" in parte:
            a, b = (int(x) for x in parte.split("-"))
        else:
            a = b = int(parte)
        vals.update(range(a, b + 1, paso))
    return vals


def crons_de(texto):
    """Líneas «- cron: "..."» de un flujo → lista de (minutos, horas, días de semana). Solo día del mes y mes «*»."""
    import re
    res = []
    for m in re.finditer(r'cron:\s*"([^"]+)"', texto):
        f = m.group(1).split()
        if len(f) != 5 or f[2] != "*" or f[3] != "*":
            continue
        dow = None if f[4] == "*" else _campo(f[4], 0, 6)
        res.append((_campo(f[0], 0, 59), _campo(f[1], 0, 23), dow))
    return res


def ultimo_previsto(crons, t, margen_min=20, ventana_h=6):
    """Último instante (UTC) en que el flujo debió partir entre t-ventana y t-margen; None si no hubo."""
    paso = t.replace(second=0, microsecond=0) - dt.timedelta(minutes=margen_min)
    tope = t - dt.timedelta(hours=ventana_h)
    while paso >= tope:
        dsem = (paso.weekday() + 1) % 7   # cron: 0 = domingo
        for mins, horas, dow in crons:
            if paso.minute in mins and paso.hour in horas and (dow is None or dsem in dow):
                return paso
        paso -= dt.timedelta(minutes=1)
    return None


def ultima_del_flujo(archivo):
    """Regla 419: la lista general trae solo 100 corridas (~1,5 h con alertas y reparador); antes de relanzar se pregunta por el flujo mismo."""
    r = gh("GET", f"/repos/{REPO}/actions/workflows/{archivo}/runs?per_page=5&exclude_pull_requests=true")
    if r is None or r.status_code != 200:
        return None
    fechas = []
    for c in r.json().get("workflow_runs", []):
        if c.get("conclusion") == "skipped":
            continue
        try:
            fechas.append(dt.datetime.fromisoformat(c.get("created_at", "").replace("Z", "+00:00")))
        except ValueError:
            pass
    return max(fechas) if fechas else None


def reloj_respaldo(flujos, runs, estado, t, confirmar=None):
    """flujos = {archivo: [crons]}; runs = corridas de la API. → acciones (y anota en estado para no repetir el mismo horario).
    confirmar(archivo) → última partida del flujo según su propia lista (evita relanzar lo que salió de las 100 corridas generales)."""
    if runs is None:
        return []
    ultima = {}
    for c in runs:
        if c.get("conclusion") == "skipped":   # regla 413: un workflow_run que no hizo nada no es una partida
            continue
        a = os.path.basename(c.get("path", ""))
        try:
            cr = dt.datetime.fromisoformat(c.get("created_at", "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if a not in ultima or cr > ultima[a]:
            ultima[a] = cr
    acc = []
    for archivo, crons in sorted(flujos.items()):
        if archivo in RELOJ_FUERA or not crons:
            continue
        prev = ultimo_previsto(crons, t)
        if prev is None:
            continue
        hecha = ultima.get(archivo)
        clave = "reloj:" + archivo
        if (hecha is None or hecha < prev - dt.timedelta(minutes=2)) and estado["intentos"].get(clave) != iso(prev):
            otra = confirmar(archivo) if confirmar else None
            if otra is not None and otra >= prev - dt.timedelta(minutes=2):
                continue
            acc.append({"tipo": "relanzar", "flujo": archivo, "motivo": f"no partió a las {prev.strftime('%H:%M')} UTC (reloj de GitHub)"})
            estado["intentos"][clave] = iso(prev)
    return acc


def flujos_con_horario():
    import glob
    res = {}
    for f in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        res[os.path.basename(f)] = crons_de(open(f, encoding="utf-8").read())
    return res


def semaforo(intentos=3, pausa=20):
    # Regla 695 (29-12-2026): una sola lectura fallida (18:38 UTC) ponía «Semáforo del sitio» en rojo y lo escalaba,
    # aunque 4 minutos después el sitio respondía bien. Ahora reintenta antes de dar el sitio por caído.
    import requests
    import time
    for i in range(intentos):
        try:
            r = requests.get(SEMAFORO_URL, headers={"User-Agent": UA}, timeout=40)
            if r.status_code == 200:
                return r.json()
        except (requests.RequestException, ValueError):
            pass
        if i < intentos - 1:
            time.sleep(pausa)
    return None


def main(argv):
    try:   # regla 440: primero la memoria de errores que le toca
        import memoria_errores
        memoria_errores.imprimir("robots")
    except Exception:  # noqa: BLE001
        pass
    t = ahora()
    estado = leer("datos/reparador.json", {})
    sin_red = "--sin-red" in argv
    S = None if sin_red else semaforo()
    runs = None if sin_red else corridas_api()
    corridas = ultimas_corridas(runs) or []
    luces = (S or {}).get("L") or []
    if S is None and not sin_red:
        luces = [{"nombre": "Semáforo del sitio", "estado": "r", "detalle": "No se pudo leer www.cofrad.es/salud/semaforo.json"}]
    uso = None if sin_red else d1_filas_hoy()
    d1 = luz_d1(uso[0], t.hour + t.minute / 60, uso[1], *uso[2:]) if uso else None
    if d1:
        luces = [L for L in luces if not L.get("nombre", "").startswith("Base de datos del sitio")] + [d1]
        print(f"D1        {d1['estado']} · {d1['detalle']}")
    acciones, banderas, escalar, nuevo = decidir(luces, corridas, estado, t, en_curso(runs))
    ya = {a["flujo"] for a in acciones}
    acciones += [a for a in reloj_respaldo(flujos_con_horario(), runs, nuevo, t, None if sin_red else ultima_del_flujo) if a["flujo"] not in ya]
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
               "luces": luces, "banderas_github": banderas, "acciones": hechas, "escalar": escalar, "reparando": en_reparacion(nuevo, t)},
              open(os.path.join(RAIZ, "datos/semaforo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"generado": iso(t), **nuevo, "bitacora": bitacora}, open(os.path.join(RAIZ, "datos/reparador.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
