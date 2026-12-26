#!/usr/bin/env python3
"""Auditor de audios de Cofrade News (regla 261, 12-12-2026).

Germán: «agrega un nuevo agente Auditor que revise y audite diariamente todos los audios, verificando que queden bien elaborados,
cargados, completos, etc.... y si detecta algo anómalo que lo corrija inmediatamente, que no espere a que yo me de cuenta».

Qué revisa, cada día y varias veces al día:
  1. El resumen en audio de la edición en los 5 idiomas (ES, EN, PT, FR, DE): que el MP3 exista en la rama «audio», que dure entre
     45 s y 5 min, que no esté mudo ni cortado (volumen y silencios con ffmpeg), que el de español corresponda al guion del día y que el
     sitio lo entregue (www.cofrad.es/audio/AAAA-MM-DD[-idioma].mp3) con el mismo tamaño.
  2. Radio Cofradía: por cada guion del día (datos/radio/AAAA-MM-DD/<programa>.<es|en>.json), que el episodio esté en el historial,
     que su MP3 y su ficha estén publicados, que dure entre 14 y 20 minutos (regla 262), que no esté mudo y que el sitio lo entregue.
Qué hace si algo falla (sin esperar a nadie):
  · Resumen: borra de la rama «audio» el archivo malo (si lo hay) y vuelve a lanzar «Audio del día» para esa fecha; ese flujo
    rehace el español si cambió o falta, y los idiomas que falten.
  · Podcast: vuelve a lanzar «Radio Cofradía» solo para los programas con problemas.
  · Espera a que terminen, vuelve a revisar y deja el resultado en datos/auditor-audios.json (el Panel lo muestra en el Semáforo).
  · Como mucho 2 reparaciones por archivo al día, para no entrar en un círculo; si sigue mal, queda en rojo con el detalle.
Uso: python3 herramientas/auditor_audios.py [--fecha AAAA-MM-DD] [--sin-reparar] [--esperar 1500]"""
import argparse, datetime as dt, json, os, re, subprocess, sys, tempfile, time, urllib.request
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Santiago")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
SITIO = "https://www.cofrad.es"
UA = "Mozilla/5.0 (comprobar-url) auditor-audios"   # BOT_UA lo excluye de las visitas (regla 14 del Panel)
IDIOMAS = ("", "en", "pt", "fr", "de")
SALIDA = os.path.join(RAIZ, "datos", "auditor-audios.json")


def sh(*a, entrada=None, ok=(0,)):
    r = subprocess.run(a, capture_output=True, text=True, input=entrada)
    if r.returncode not in ok:
        raise RuntimeError(f"{' '.join(a[:3])}: {r.stderr.strip()[:300]}")
    return r.stdout


def gh_api(ruta, metodo="GET", campos=None):
    a = ["gh", "api", "-X", metodo, f"repos/{REPO}{ruta}"]
    for k, v in (campos or {}).items():
        a += ["-f", f"{k}={v}"]
    return sh(*a)


def medir(ruta):
    """→ (segundos, volumen medio dB, volumen máximo dB, % del tiempo en silencio)."""
    seg = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta).strip() or 0)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ruta, "-af", "volumedetect,silencedetect=n=-45dB:d=2", "-f", "null", "-"],
                       capture_output=True, text=True)
    e = r.stderr
    media = float((re.search(r"mean_volume: (-?[\d.]+) dB", e) or [0, -99])[1])
    pico = float((re.search(r"max_volume: (-?[\d.]+) dB", e) or [0, -99])[1])
    silencio = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e))
    return seg, media, pico, (100 * silencio / seg if seg else 100)


def problema_sonido(ruta, minimo, maximo):
    try:
        seg, media, pico, sil = medir(ruta)
    except Exception as ex:   # noqa: BLE001
        return f"no se pudo leer el MP3 ({ex})", 0
    if seg < minimo or seg > maximo:
        return f"dura {seg:.0f} s (debe estar entre {minimo} y {maximo})", seg
    if media < -40 or pico < -12:
        return f"suena casi mudo (volumen medio {media:.0f} dB, máximo {pico:.0f} dB)", seg
    if sil > 25:
        return f"{sil:.0f} % del audio es silencio (posible corte o trozo sin voz)", seg
    return "", seg


def en_vivo(ruta_web, tam=None):
    """El sitio entrega el archivo: 200, audio/mpeg y, si se sabe, el mismo tamaño."""
    try:
        req = urllib.request.Request(SITIO + ruta_web, method="GET", headers={"User-Agent": UA, "Range": "bytes=0-1023"})
        with urllib.request.urlopen(req, timeout=60) as r:
            tipo = r.headers.get("Content-Type", "")
            total = r.headers.get("Content-Range", "").split("/")[-1] or r.headers.get("Content-Length", "")
            if "audio/mpeg" not in tipo:
                return f"el sitio lo entrega como «{tipo}»"
            if tam and total.isdigit() and int(total) not in (tam,) and r.status == 206:
                return f"el sitio entrega {total} bytes y el original tiene {tam}"
            return ""
    except Exception as ex:   # noqa: BLE001
        return f"el sitio no lo entrega ({getattr(ex, 'code', '')} {ex})".strip()


# ---------- 1) resumen de la edición ----------
def revisar_resumen(f, tmp):
    out = []
    sh("git", "fetch", "-q", "--depth", "1", "origin", "audio", ok=(0, 1, 128))
    huella = ""
    g = os.path.join(RAIZ, "datos", "audio-guion", f"{f}.json")
    if os.path.exists(g):
        huella = json.load(open(g, encoding="utf-8")).get("huella", "")
    for l in IDIOMAS:
        suf = f"-{l}" if l else ""
        nombre, clave = f"Cofrade-News-{f}-resumen{suf}.mp3", f"resumen{suf or '-es'}"
        local = os.path.join(tmp, nombre)
        r = subprocess.run(["git", "show", f"origin/audio:{nombre}"], capture_output=True)
        if r.returncode != 0 or len(r.stdout) < 20000:
            out.append({"clave": clave, "archivo": nombre, "falla": "no está publicado en la rama audio", "existe": r.returncode == 0})
            continue
        open(local, "wb").write(r.stdout)
        p, seg = problema_sonido(local, 45, 300)
        if not p and not l and huella:
            t = subprocess.run(["git", "show", f"origin/audio:Cofrade-News-{f}-resumen.txt"], capture_output=True, text=True).stdout.strip()
            if t and t != huella:
                p = "corresponde a un guion viejo (la huella no coincide con el guion del día)"
        if not p:
            p = en_vivo(f"/audio/{f}{suf}.mp3", len(r.stdout))
        out.append({"clave": clave, "archivo": nombre, "falla": p, "seg": round(seg), "existe": True})
    return out


def activos(tag):
    try:
        return {a["name"]: a for a in json.loads(gh_api(f"/releases/tags/{tag}")).get("assets", []) if a.get("state") == "uploaded"}
    except Exception:   # noqa: BLE001
        return {}


def descargar(asset, destino):
    """Baja un archivo de una publicación con la API REST (sin GraphQL)."""
    r = subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream", f"repos/{REPO}/releases/assets/{asset['id']}"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[:200] or "vacío")
    open(destino, "wb").write(r.stdout)


# ---------- 2) Radio Cofradía ----------
def revisar_radio(f, tmp):
    carpeta = os.path.join(RAIZ, "datos", "radio", f)
    esperados = sorted(n[:-5] for n in os.listdir(carpeta) if re.match(r"^[a-z]{2,12}\.(es|en)\.json$", n)) if os.path.isdir(carpeta) else []
    if not esperados:
        return [], "sin guiones del día"
    hist, hist_ok = {}, False
    try:
        h = activos("radio-indice").get("historial.json")
        if h:
            descargar(h, os.path.join(tmp, "historial.json"))
            for e in json.load(open(os.path.join(tmp, "historial.json"), encoding="utf-8")).get("episodios", []):
                if e.get("fecha") == f:
                    hist[f"{e['id']}.{e['idioma']}"] = e
            hist_ok = True
    except Exception as ex:   # noqa: BLE001
        print("AVISO: historial no disponible:", ex)
    assets = activos(f"radio-{f}")
    out = []
    for p in esperados:
        falla, seg = "", 0
        if f"{p}.mp3" not in assets or f"{p}.json" not in assets:
            falla = "falta publicar " + " y ".join(x for x in (f"{p}.mp3", f"{p}.json") if x not in assets)
        elif hist_ok and p not in hist:
            falla = "no aparece en el historial del podcast (el sitio no lo muestra)"
        else:
            local = os.path.join(tmp, f"{p}.mp3")
            try:
                descargar(assets[f"{p}.mp3"], local)
                falla, seg = problema_sonido(local, 830, 1220)   # regla 262: entre 14 y 20 minutos, con 20 s de margen (regla 423: 20:01 no es falla; Germán 26-12: hasta 20:20)
            except Exception as ex:   # noqa: BLE001
                falla = f"no se pudo descargar ({ex})"
            if not falla:
                id_, l = p.split(".")
                falla = en_vivo(f"/radio-cofradia/{f}/{id_}.{l}.mp3", assets[f"{p}.mp3"].get("size"))
            try:
                os.remove(local)
            except OSError:
                pass
        out.append({"clave": f"radio-{p}", "archivo": p, "falla": falla, "seg": round(seg)})
    return out, ""


# ---------- reparar ----------
# ---------- 3) voz neuronal del lector «Escuchar» (regla 265) ----------
def revisar_voz(f):
    """Los 5 idiomas grabados: índice, MP3 publicado, frases suficientes y el sitio lo entrega."""
    out, act = [], activos(f"voz-{f}")
    for l in ("es", "en", "pt", "fr", "de"):
        x = {"clave": f"voz-{l}", "archivo": f"{l}.json", "falla": ""}
        try:
            if f"{l}.json" not in act:
                x["falla"] = "no está grabada"
            else:
                with tempfile.TemporaryDirectory() as t:
                    descargar(act[f"{l}.json"], t + "/i.json")
                    j = json.load(open(t + "/i.json", encoding="utf-8"))
                n = len(j.get("clips") or {})
                x["frases"] = n
                if j.get("archivo") not in act:
                    x["falla"] = f"falta el archivo {j.get('archivo')}"
                elif n < 150:
                    x["falla"] = f"solo {n} frases grabadas"
                else:
                    x["falla"] = en_vivo(f"/voz-neuronal/{f}/{j['archivo']}", act[j["archivo"]].get("size"))
        except Exception as ex:   # noqa: BLE001
            x["falla"] = f"no se pudo revisar ({ex})"
        out.append(x)
    return out


def lanzar(flujo, entradas):
    campos = {"ref": "main", **{f"inputs[{k}]": v for k, v in entradas.items()}}
    gh_api(f"/actions/workflows/{flujo}/dispatches", "POST", campos)
    print(f"REPARACIÓN: lancé {flujo} {entradas}")


def borrar_de_rama_audio(nombres, f):
    """Saca de la rama «audio» los archivos malos para que «Audio del día» los vuelva a hacer."""
    tok = os.environ.get("GITHUB_TOKEN", "")
    with tempfile.TemporaryDirectory() as d:
        url = f"https://x-access-token:{tok}@github.com/{REPO}" if tok else f"https://github.com/{REPO}"
        sh("git", "clone", "-q", "--depth", "1", "--branch", "audio", url, d)
        quitados = []
        for n in nombres:
            for x in (n, n.replace(".mp3", ".txt")):
                if os.path.exists(os.path.join(d, x)):
                    os.remove(os.path.join(d, x)); quitados.append(x)
        if quitados:
            sh("git", "-C", d, "-c", "user.name=auditor-audios", "-c", "user.email=actions@users.noreply.github.com", "commit", "-qam", f"Auditor de audios: se quitan para rehacer ({f})")
            sh("git", "-C", d, "push", "-q", "origin", "audio")
        return quitados


def corriendo(flujo):
    """¿Hay una corrida de ese flujo en marcha? (no se lanza otra encima: grabaría dos veces lo mismo)."""
    try:
        runs = json.loads(gh_api(f"/actions/workflows/{flujo}/runs?per_page=5")).get("workflow_runs", [])
        return any(r.get("status") in ("queued", "in_progress", "waiting", "pending") for r in runs)
    except Exception:   # noqa: BLE001
        return False


def esperar_flujos(desde, flujos, limite):
    """Espera hasta que terminen las corridas lanzadas por el auditor (o hasta el límite en segundos)."""
    fin = time.time() + limite
    while time.time() < fin:
        time.sleep(60)
        vivos = 0
        for fl in flujos:
            try:
                runs = json.loads(gh_api(f"/actions/workflows/{fl}/runs?per_page=5")).get("workflow_runs", [])
            except Exception:   # noqa: BLE001
                continue
            vivos += sum(1 for r in runs if r.get("created_at", "") >= desde and r.get("status") != "completed")
        if not vivos:
            time.sleep(90)   # que el sitio alcance a ver los archivos nuevos
            return True
    return False


def main():
    try:   # regla 440: primero la memoria de errores que le toca
        import memoria_errores
        memoria_errores.imprimir("audio")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default="")
    ap.add_argument("--sin-reparar", action="store_true")
    ap.add_argument("--esperar", type=int, default=1800)
    a = ap.parse_args()
    ahora = dt.datetime.now(TZ)
    f = a.fecha or (ahora.date().isoformat() if ahora.hour >= 8 else (ahora.date() - dt.timedelta(days=1)).isoformat())
    previo = json.load(open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
    intentos = previo.get("intentos", {}) if previo.get("fecha") == f else {}
    reparados, avisos = [], []
    with tempfile.TemporaryDirectory() as tmp:
        res = revisar_resumen(f, tmp)
        rad, nota_radio = revisar_radio(f, tmp)
        voz = revisar_voz(f)
        malos = [x for x in res + rad if x["falla"]]
        mvoz = [x for x in voz if x["falla"]]
        for x in mvoz:
            print(f"FALLA {x['clave']}: {x['falla']}")
        # Regla 420: el resumen debe durar de 1:30 a 2:00 en cada idioma. Fuera de eso (con 5 s de holgura) es un aviso, no una falla:
        # volver a grabarlo daría el mismo largo; lo corrige solo el ritmo aprendido de audio_dia.py al día siguiente.
        cortos = [f"{x['clave']} {x['seg']} s" for x in res if not x["falla"] and x.get("seg") and not 85 <= x["seg"] <= 125]
        if cortos:
            avisos.append("resumen fuera de 1:30 a 2:00 (se ajusta solo mañana): " + ", ".join(cortos))
        if mvoz and not a.sin_reparar and intentos.get("voz", 0) < 2 and dt.datetime.now(TZ).hour >= 8:
            if corriendo("voz-neuronal.yml"):
                avisos.append("«Voz neuronal» estaba grabando: se revisa en la próxima vuelta")
            else:
                lanzar("voz-neuronal.yml", {"fecha": f}); intentos["voz"] = intentos.get("voz", 0) + 1
                avisos.append("voz neuronal incompleta (" + ", ".join(x["clave"] for x in mvoz) + "): se mandó a grabar de nuevo")
        for x in malos:
            print(f"FALLA {x['clave']}: {x['falla']}")
        if malos and not a.sin_reparar:
            desde = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            flujos = set()
            mres = [x for x in malos if x["clave"].startswith("resumen") and intentos.get(x["clave"], 0) < 2]
            if mres and corriendo("audio-dia.yml"):
                avisos.append("«Audio del día» estaba corriendo: se espera a que termine antes de reparar"); flujos.add("audio-dia.yml"); mres = []
            if mres:
                existentes = [x["archivo"] for x in mres if x.get("existe")]
                if existentes:
                    borrar_de_rama_audio(existentes, f)
                lanzar("audio-dia.yml", {"fecha": f}); flujos.add("audio-dia.yml")
                for x in mres:
                    intentos[x["clave"]] = intentos.get(x["clave"], 0) + 1
            # un podcast corto o largo no se arregla grabándolo otra vez (sale igual): es el largo del guion; se avisa en rojo
            largo = [x for x in malos if x["clave"].startswith("radio-") and x["falla"].startswith("dura ")]
            if largo:
                avisos.append("largo del guion fuera de 14 a 20 minutos (lo corrige el guionista, no se vuelve a grabar): " + ", ".join(x["archivo"] for x in largo))
            mrad = [x for x in malos if x["clave"].startswith("radio-") and not x["falla"].startswith("dura ") and intentos.get(x["clave"], 0) < 2]
            if mrad and corriendo("radio-cofradia.yml"):
                avisos.append("«Radio Cofradía» estaba grabando: se espera a que termine antes de reparar"); flujos.add("radio-cofradia.yml"); mrad = []
            if mrad:
                lanzar("radio-cofradia.yml", {"fecha": f, "programas": ",".join(x["archivo"] for x in mrad)}); flujos.add("radio-cofradia.yml")
                for x in mrad:
                    intentos[x["clave"]] = intentos.get(x["clave"], 0) + 1
            if flujos:
                listo = esperar_flujos(desde, flujos, a.esperar)
                if not listo:
                    avisos.append("las reparaciones siguen corriendo; la próxima vuelta del auditor las vuelve a revisar")
                res2 = revisar_resumen(f, tmp)
                rad2, _ = revisar_radio(f, tmp)
                antes = {x["clave"] for x in malos}
                reparados = [x["clave"] for x in res2 + rad2 if x["clave"] in antes and not x["falla"]]
                res, rad = res2, rad2
    malos = [x for x in res + rad if x["falla"]] + [x for x in voz if x["falla"]]
    informe = {"fecha": f, "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ok": not malos,
               "revisados": {"resumen": len(res), "podcasts": len(rad), "voz_neuronal": len(voz)}, "nota_radio": nota_radio,
               "fallas": [f"{x['clave']}: {x['falla']}" for x in malos], "reparados": reparados, "avisos": avisos, "intentos": intentos,
               "duraciones": {x["clave"]: x.get("seg", 0) for x in res + rad}, "voz_frases": {x["clave"]: x.get("frases", 0) for x in voz}}
    json.dump(informe, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(SALIDA, "a").write("\n")
    print(json.dumps({k: informe[k] for k in ("fecha", "ok", "revisados", "fallas", "reparados", "avisos")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
