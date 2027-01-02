"""Auditor de voces (regla 266, 13-12-2026).

Germán, 02:23: «Agrega un Auditor que revise varias veces al día el correcto funcionamiento de las voces».

Cinco veces al día (.github/workflows/auditor-voces.yml) revisa, en los 5 idiomas, la voz del lector «Escuchar»:
  1. Grabación del día: índice y MP3 publicados, el sitio los entrega y respeta los pedazos (Range 206).
  2. Calidad: 12 frases al azar por idioma se bajan del sitio y se decodifican: que suenen (no mudas), que su largo calce con el texto
     (ni cortadas ni estiradas) y que el volumen ande cerca de -16 LUFS.
  3. Cobertura: vuelve a anotar las frases que el lector diría HOY (la edición pudo corregirse) y mide cuántas están grabadas.
  4. Uso real: abre la edición con un Android simulado, enciende la voz y comprueba que suenen las grabaciones, sin errores de
     JavaScript y sin el micrófono abierto mientras habla (regla 264).
Si algo falla, lo repara solo: manda a grabar de nuevo (voz-neuronal.yml), espera y vuelve a revisar. Máximo 2 reparaciones por día.
Deja el resultado en datos/auditor-voces.json (Semáforo del Panel).

  python3 herramientas/auditor_voces.py [--fecha F] [--sin-reparar] [--rapido]
"""
import argparse
import datetime as dt
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz_neuronal as VN   # noqa: E402

TZ = ZoneInfo("America/Santiago")
SITIO = os.environ.get("SITIO", "https://www.cofrad.es")
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
SALIDA = "datos/auditor-voces.json"
IDIOMAS = ("es", "en", "pt", "fr", "de")
UA = "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Mobile Safari/537.36 cofradenews-auditor-voces"
COBERTURA_MIN = 0.95   # bajo esto se vuelve a grabar
# Regla 669 (28-12-2026, Agente reparador: la vuelta de las 15:38 UTC se cortó a los 75 minutos y no dejó informe). Revisar,
# esperar la grabación y revisar otra vez sumaba más que el límite del flujo. El auditor tiene 63 minutos: solo espera lo que le
# deja tiempo para la segunda revisión; si no alcanza, guarda el informe y la próxima vuelta revisa.
PRESUPUESTO = int(os.environ.get("CN_PRESUPUESTO_S", str(63 * 60)))


# Regla 673 (28-12-2026, Agente reparador: la vuelta de las 21:59 UTC revisó en 15 minutos, esperó la grabación hasta las 22:45 y la
# segunda revisión tardó más de 30: justo después de grabar, cada idioma gasta dos esperas de 2 minutos («la voz no quedó lista» y la
# pasada de celular). GitHub la cortó a los 75 minutos sin informe y la luz siguió roja con el informe viejo. La segunda revisión se
# calcula como 2,5 veces la primera.
FACTOR_SEGUNDA = 2.5


def limite_espera(transcurrido, dur_ronda, tope, presupuesto=PRESUPUESTO):
    """Segundos que se puede esperar la grabación sin pasarse del presupuesto (deja tiempo para una segunda ronda, que tarda más)."""
    return max(0, int(min(tope, presupuesto - transcurrido - FACTOR_SEGUNDA * dur_ronda)))
# Regla 437 (20-12-2026, Germán 02:29: dos noticias de «Tu Comuna Hoy» sonaron con la voz del teléfono y no con la de Catalina, «tienes
# que auditar siempre que la voz que relata todas las noticias, desde el encabezado hasta la última sección, siempre sea la voz de
# Catalina»). En español la cobertura normal es 100 %; con el 95 % pasaban 40 frases sin grabar. Ahora basta 1 frase de hoy sin grabar
# para que falle y se grabe de nuevo.
FALTAN_MAX = {"es": 0}
NO_INDICE = "el lector no encontró la grabación del día"


def web(ruta, rango=None, timeout=60):
    h = {"User-Agent": UA}
    if rango:
        h["Range"] = rango
    with urllib.request.urlopen(urllib.request.Request(SITIO + ruta, headers=h), timeout=timeout) as r:
        return r.status, dict(r.headers), r.read()


def medir_clip(datos):
    """(segundos, volumen medio dB) de un MP3 en memoria."""
    with tempfile.NamedTemporaryFile(suffix=".mp3") as t:
        t.write(datos)
        t.flush()
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", t.name, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, timeout=60)
        dur = 0.0
        for lin in r.stderr.splitlines():
            if "Duration:" in lin:
                hms = lin.split("Duration:")[1].split(",")[0].strip()
                try:
                    h, m, s = hms.split(":")
                    dur = int(h) * 3600 + int(m) * 60 + float(s)
                except ValueError:
                    pass
        media = -99.0
        for lin in r.stderr.splitlines():
            if "mean_volume:" in lin:
                media = float(lin.split("mean_volume:")[1].split("dB")[0])
        return dur, media


def clip_malo(t, dur, media):
    """Motivo si un clip suena mal; "" si está bien. 0,8 s: silencio de entrada y salida de cada frase.
    Regla 312 (14-12-2026): una frase corta alemana de 25 letras con cifras duró 5,06 s (4,1 s de voz y 0,9 s de silencio final)
    y se marcó «estirada». A las frases cortas también se les descuenta el silencio de 0,8 s."""
    if dur < 0.25:
        return f"dura {dur:.2f} s"
    if media < -40:
        return f"muda ({media:.0f} dB)"
    neto = max(dur - 0.8, 0.3)
    if t and len(t) >= 30 and len(t) / neto > 30:
        return f"{len(t)} letras en {dur:.1f} s (cortada)"
    hab = letras_habladas(t) if t else 0
    if t and hab >= 30 and hab / neto < 4:
        return f"{len(t)} letras en {dur:.1f} s (estirada)"
    if t and hab < 30 and neto > 5:
        return f"{len(t)} letras en {dur:.1f} s (estirada)"
    return ""


def letras_habladas(t):
    """Regla 332 (14-12-2026, Agente reparador): una frase PT de 54 letras (10,5 s) y una DE de 60 letras (12,6 s) se marcaron
    «cortada o estirada». Se bajaron los clips: eran voz continua de punta a punta, con 0,8 s de silencio final normal, y al volver
    a grabar salieron con el mismo largo exacto (edge-tts no estira). Las cifras y símbolos se dicen más largos de lo que se
    escriben («2026» = «dois mil e vinte e seis»). Cada dígito cuenta como 5 letras y %, $, €, & como 6; el mínimo baja a 4 letras/s."""
    return len(t) + 4 * sum(c.isdigit() for c in t) + 5 * sum(c in "%$€&" for c in t)

def leer_indice(f, l, pedir=None, dormir=time.sleep, intentos=3, pausa=75):
    """Regla 545 (23-12-2026, Agente reparador): el Auditor de voces dejó el Semáforo en rojo con «de: no hay grabación en el sitio
    (404)», pero el índice alemán sí estaba publicado. La grabación sube los índices con «gh release upload --clobber», que borra el
    archivo y lo vuelve a subir: unos segundos no existe, y el sitio guarda esa respuesta 60 s. Un 404 se vuelve a pedir hasta 3 veces,
    con 75 s entre medio; solo si sigue faltando cuenta como falla."""
    pedir = pedir or web
    for n in range(intentos):
        try:
            _, _, b = pedir(f"/voz-neuronal/{f}/{l}.json")
            return json.loads(b)
        except Exception as ex:   # noqa: BLE001
            if getattr(ex, "code", None) != 404 or n == intentos - 1:
                raise
            dormir(pausa)


def pedir_mp3(f, archivo, pedir=None, dormir=time.sleep, intentos=3, pausa=75):
    """Regla 671 (28-12-2026, Agente reparador): el Auditor marcó «en: el sitio no entrega el MP3 (404)» con el MP3 publicado. El repaso
    resubía con --clobber los MP3 que no cambiaron y por unos segundos no existían. Igual que el índice (regla 545): un 404 se vuelve a
    pedir hasta 3 veces, con 75 s entre medio."""
    pedir = pedir or web
    for n in range(intentos):
        try:
            return pedir(f"/voz-neuronal/{f}/{archivo}", "bytes=0-1023")
        except Exception as ex:   # noqa: BLE001
            if getattr(ex, "code", None) != 404 or n == intentos - 1:
                raise
            dormir(pausa)


# Regla 685 (29-12-2026, Agente reparador: voz en rojo desde las 08:45 y, ya grabados PT, FR y DE, seguía roja por 1 frase en español:
# «Santiago: 443 salidas y 443 llegadas, 2 con retraso.»). Los vuelos en vivo cambian el número cada rato y el lector ya la dice con la voz
# grabada de la versión anterior de ESA frase (regla 615, máscara «m» del índice). El auditor solo contaba la huella exacta, así que la
# luz quedaba en rojo persiguiendo un número que nunca se queda quieto. Ahora cuenta como grabada la frase cuya máscara apunta a una
# grabación que existe (lo mismo que hace voz.js); igual se anota en voz-faltan para que la próxima grabación traiga el número nuevo.
def cubierta(l, fr, clips, masc):
    """True si el lector diría esta frase con la voz grabada: por su huella exacta o por la máscara de números (regla 615)."""
    if fr.get("h") in clips:
        return True
    k = VN.clave_mascara(l, fr.get("t", ""))
    return bool(k) and masc.get(k) in clips


def revisar_grabacion(f, frases_hoy):
    """Por idioma: índice, archivo, Range, calidad de 12 frases y cobertura frente a lo que el lector diría hoy."""
    out = {}
    for l in IDIOMAS:
        x = {"falla": "", "avisos": [], "notas": []}
        out[l] = x
        try:
            j = leer_indice(f, l)
        except Exception as ex:   # noqa: BLE001
            x["falla"] = f"no hay grabación en el sitio ({getattr(ex, 'code', ex)})"
            continue
        clips = j.get("clips") or {}
        x["frases"], x["archivo"] = len(clips), j.get("archivo")
        if j.get("fecha") != f or j.get("l") != l or not clips:
            x["falla"] = "índice inválido"
            continue
        # Range: el sitio debe entregar pedazos (si no, cada teléfono bajaría el archivo entero)
        try:
            st, hd, b = pedir_mp3(f, j["archivo"])
            if st != 206 or len(b) != 1024:
                x["falla"] = f"el sitio no entrega pedazos (HTTP {st}, {len(b)} bytes)"
                continue
        except Exception as ex:   # noqa: BLE001
            x["falla"] = f"el sitio no entrega el MP3 ({getattr(ex, 'code', ex)})"
            continue
        # calidad: 12 frases al azar (de las que tienen texto conocido hoy)
        textos = {fr["h"]: fr["t"] for fr in (frases_hoy.get(l) or [])}
        muestra = [h for h in clips if h in textos] or list(clips)
        random.shuffle(muestra)
        malas = []
        lufs = []
        for h in muestra[:12]:
            a, z = clips[h]
            try:
                st, _, b = web(f"/voz-neuronal/{f}/{j['archivo']}", f"bytes={a}-{z - 1}")
                if len(b) != z - a:
                    malas.append(f"{h}: llegaron {len(b)} de {z - a} bytes")
                    continue
                dur, media = medir_clip(b)
                lufs.append(media)
                m = clip_malo(textos.get(h, ""), dur, media)
                if m:
                    malas.append(f"{h}: {m}")
            except Exception as ex:   # noqa: BLE001
                malas.append(f"{h}: no se pudo decodificar ({ex})")
        x["muestra"] = min(12, len(muestra))
        if lufs:
            x["volumen_medio_db"] = round(sum(lufs) / len(lufs), 1)
            if x["volumen_medio_db"] < -22:
                x["avisos"].append(f"volumen bajo ({x['volumen_medio_db']} dB de media)")
        if malas:
            x["falla"] = f"{len(malas)} de {x['muestra']} frases con problemas: " + "; ".join(malas[:3])
            continue
        # cobertura frente a la edición de hoy
        hoy = frases_hoy.get(l)
        if hoy:
            masc = j.get("m") or {}
            hechas = sum(1 for fr in hoy if cubierta(l, fr, clips, masc))
            x["cobertura"] = round(hechas / len(hoy), 3)
            exactas = [fr.get("t", "") for fr in hoy if fr["h"] not in clips]
            if exactas:
                guardar_faltan(f, l, exactas)   # regla 466: la nueva grabación incluye lo que su captura no vio (también las de dato anterior)
            sin = [fr.get("t", "") for fr in hoy if not cubierta(l, fr, clips, masc)]
            if len(exactas) > len(sin):
                # Regla 710: es lo esperado con los vuelos en vivo (regla 685), así que va a «notas» y no pinta amarillo el Semáforo.
                x["notas"].append(f"{len(exactas) - len(sin)} frases con dato en vivo suenan con su versión grabada anterior (regla 685)")
            if sin:
                x["sin_grabar"] = sin[:20]
            if x["cobertura"] < COBERTURA_MIN or (l in FALTAN_MAX and len(sin) > FALTAN_MAX[l]):
                x["falla"] = (f"solo {hechas} de {len(hoy)} frases de hoy están grabadas ({x['cobertura'] * 100:.0f} %): la edición cambió"
                              + (f"; sin la voz grabada: «{sin[0][:70]}»" if sin else ""))
        else:
            x["avisos"].append("no se pudo anotar lo que el lector diría hoy (cobertura sin medir)")
    return out


def guardar_faltan(f, l, faltan):
    """Regla 398: las frases que sonaron con la voz del aparato quedan en datos/voz-faltan/F.json para la próxima grabación."""
    if not faltan:
        return
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-faltan", f"{f}.json")
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    lista = d.get(l, [])
    for t in faltan:
        if isinstance(t, str) and t.strip() and t not in lista:
            lista.append(t)
    d[l] = lista[-300:]
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)


def subir_faltan(f):
    """Regla 466 (21-12-2026, Agente reparador: «es: solo 825 de 831 frases grabadas» siguió en rojo tras regrabar). La captura
    de la grabación no veía 6 noticias de «Tu comuna hoy» que sí veía el Auditor, y las frases sin grabar no se anotaban en
    datos/voz-faltan; además ese archivo se subía al final, después de mandar a grabar. Ahora se anotan y se suben antes."""
    ruta = os.path.join("datos", "voz-faltan", f"{f}.json")
    if not os.path.exists(ruta):
        return False
    for c in (["git", "config", "user.name", "auditor-voces"], ["git", "config", "user.email", "actions@users.noreply.github.com"],
              ["git", "add", ruta]):
        subprocess.run(c, capture_output=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
        return True
    subprocess.run(["git", "commit", "-q", "-m", f"Auditor de voces: frases por grabar {f}"], capture_output=True)
    for _ in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs", "origin", "main"], capture_output=True).returncode == 0 \
                and subprocess.run(["git", "push", "-q"], capture_output=True).returncode == 0:
            return True
        subprocess.run(["git", "rebase", "--abort"], capture_output=True)
        time.sleep(10)
    return False


def revisar_uso(f, idiomas, segundos=25):
    """Abre la edición como un Android, enciende la voz y mira que suenen las grabaciones."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        nav = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        for l in idiomas:
            x = {"falla": ""}
            out[l] = x
            ctx = nav.new_context(user_agent=UA, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.add_init_script("""
              try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'no', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); localStorage.setItem('cn-dias', '1'); } catch (e) {}
              window.__micMientras = 0;
            """ % l)
            pg = ctx.new_page()
            err = []
            pg.on("pageerror", lambda e: err.append(str(e)[:160]))
            try:
                VN.abrir_con_voz(pg, f"{SITIO}/edicion/{f}" + ("" if l == "es" else f"?l={l}"))
                t0 = time.time()
                while time.time() - t0 < 20 and not pg.evaluate("() => __cnVozAPI.neuro().frases > 0 && __cnVozAPI.neuro().l === (document.documentElement.lang || 'es').slice(0, 2)"):
                    pg.wait_for_timeout(500)
                pg.evaluate("() => __cnVozAPI.encender(false)")
                son, mic = False, False
                for _ in range(segundos * 2):
                    pg.wait_for_timeout(500)
                    n = pg.evaluate("() => __cnVozAPI.neuro()")
                    son = son or n["sonando"]
                    if n["sonando"] and pg.evaluate("() => __cnVozAPI.nube().mic"):
                        mic = True
                n = pg.evaluate("() => __cnVozAPI.neuro()")
                x.update({"grabadas": n["uso"], "voz_del_aparato": n["falta"], "frases_indice": n["frases"]})
                guardar_faltan(f, l, n.get("faltan") or [])   # regla 398: la próxima grabación las incluye
                pg.evaluate("() => __cnVozAPI.apagar()")
                if not n["frases"]:
                    x["falla"] = NO_INDICE
                elif n["uso"] < 2 or not son:
                    x["falla"] = f"no sonaron las grabaciones ({n['uso']} frases grabadas, {n['falta']} con la voz del aparato)"
                elif n["falta"] > max(2, n["uso"] // 4):
                    x["falla"] = f"demasiadas frases con la voz del aparato ({n['falta']} de {n['uso'] + n['falta']})"
                elif mic:
                    x["falla"] = "el micrófono quedó abierto mientras la voz hablaba (la voz sonaría baja en Android)"
                if err:
                    x["errores_js"] = err[:3]
                    x["falla"] = x["falla"] or f"errores de JavaScript: {err[0]}"
            except Exception as ex:   # noqa: BLE001
                if "Timeout" in str(ex):   # regla 277: la página tardó (también al recargar); no prueba que la voz esté mala
                    x["aviso"] = "no se pudo probar: la página tardó más de 3 minutos en dejar lista la voz (se reintenta en la próxima vuelta)"
                else:
                    x["falla"] = f"no se pudo probar ({str(ex)[:160]})"
            ctx.close()
        nav.close()
    return out


def leer_con_tope(f, l, tope=900, correr=subprocess.run):
    """Regla 672: la lectura completa de un idioma corre en su propio proceso con tope de 15 minutos (ella misma lee hasta 10). La vuelta
    de las 21:00 UTC se colgó en la lectura alemana después de «PREPARADA DE» y no dejó informe; ahora el idioma colgado queda como
    aviso («Timeout», se reintenta en la próxima vuelta) y el informe se escribe igual."""
    with tempfile.TemporaryDirectory() as d:
        s = os.path.join(d, f"lc-{l}.json")
        lc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lectura_completa.py")
        try:
            correr([sys.executable, lc, "--salida", s, l], timeout=tope, env={**os.environ, "FECHA": f})
            return (json.load(open(s, encoding="utf-8")).get("idiomas") or {}).get(l) or {"error": "la lectura completa no dejó resultado"}
        except subprocess.TimeoutExpired:
            return {"error": f"Timeout: la lectura completa se colgó más de {tope // 60} minutos (regla 672)"}
        except (OSError, ValueError, AttributeError) as ex:
            return {"error": f"la lectura completa no dejó resultado ({str(ex)[:120]})"}


T0 = time.time()


def reintentar_lentos(f, res, leer=None, reloj=time.time, presupuesto=PRESUPUESTO):
    """Regla 736 (31-12-2026, Agente reparador: el Auditor de voces osciló todo el día entre verde y amarillo, y el reparador lo
    relanzó 21 veces en dos días, por «la página tardó» en un solo idioma: la espera de 2 minutos de la lectura completa se pasó
    una vez y la vuelta siguiente salía limpia). Un idioma cuya lectura completa terminó en «Timeout» se lee otra vez en la misma
    vuelta, uno a la vez, solo si quedan al menos 15 minutos del presupuesto (regla 669). Si vuelve a tardar, el aviso se queda."""
    leer = leer or leer_con_tope
    for l, r in list(res.items()):
        if "Timeout" not in str((r or {}).get("error", "")):
            continue
        queda = presupuesto - (reloj() - T0)
        if queda < 900:
            break
        print(f"REINTENTO [{l}] la lectura completa tardó; se lee otra vez (regla 736)")
        res[l] = leer(f, l, tope=int(min(600, queda - 300)))
    return res


def revisar_lectura(f, idiomas):
    """Regla 607 (26-12-2026, Germán 17:59: «no se mantiene constante la misma voz seleccionada... en algunos párrafos aparece una voz
    distinta», en todos los idiomas). La prueba de uso escuchaba 25 segundos (4 frases) y toleraba hasta un 25 % con la voz del
    aparato, así que decía «ok» con 57 frases del español sin grabar. Ahora se lee la edición COMPLETA de cada idioma, sin sonido y
    sin silencios (herramientas/lectura_completa.py), y basta UNA frase con otra voz para fallar: esas frases quedan en
    datos/voz-faltan (regla 398) y la reparación vuelve a grabar con ellas."""
    from concurrent.futures import ThreadPoolExecutor

    def uno(l):   # Germán, 26-12-2026 18:42: «ir auditando en la medida que cada voz está lista»: un navegador por idioma, en paralelo
        return leer_con_tope(f, l)

    with ThreadPoolExecutor(3) as ex:
        res = dict(zip(idiomas, ex.map(uno, idiomas)))
    res = reintentar_lentos(f, res)   # regla 736
    out = {}
    if True:
        for l in idiomas:
            r = res[l]
            x = {"falla": "", "lectura_completa": {k: r.get(k) for k in ("indice", "grabadas", "otra_voz", "segundos")}}
            out[l] = x
            if r.get("error"):
                if "Timeout" in r["error"]:
                    x["aviso"] = "no se pudo leer completa: la página tardó (se reintenta en la próxima vuelta)"
                else:
                    x["falla"] = f"no se pudo leer completa ({r['error'][:160]})"
                continue
            faltan = list(r.get("faltan") or [])
            guardar_faltan(f, l, faltan)
            if not r.get("indice"):
                x["falla"] = NO_INDICE
            elif (r.get("grabadas") or 0) < 2:
                x["falla"] = f"no sonaron las grabaciones en la lectura completa ({r.get('grabadas')} frases grabadas)"
            elif r.get("otra_voz"):
                x["falla"] = f"{r['otra_voz']} frases con la voz del aparato en la lectura completa (ej.: {faltan[0][:70] if faltan else ''})"
    return out


def gh(*a):
    return subprocess.run(["gh", *a], capture_output=True, text=True)


def corriendo(flujo):
    r = gh("api", f"repos/{REPO}/actions/workflows/{flujo}/runs?per_page=5", "--jq", "[.workflow_runs[]|select(.status!=\"completed\")]|length")
    return r.returncode == 0 and r.stdout.strip() not in ("", "0")


def esperar(flujo, desde, limite=2400):
    t0 = time.time()
    while time.time() - t0 < limite:
        time.sleep(60)
        r = gh("api", f"repos/{REPO}/actions/workflows/{flujo}/runs?per_page=3", "--jq", f"[.workflow_runs[]|select(.created_at>=\"{desde}\")]|map(.status)|join(\",\")")
        est = r.stdout.strip()
        if est and "queued" not in est and "in_progress" not in est and "waiting" not in est:
            return True
    return False


def esperar_libre(flujo, limite=2700):
    """Regla 642 (27-12-2026, Agente reparador: voz FR en rojo y escalada con 6 frases del Museo Mirador). Si la grabación ya
    estaba corriendo, esperar(flujo, ahora) filtraba por created_at >= ahora: la grabación en curso nunca calzaba, el auditor
    esperaba los 40 minutos completos y después no mandaba a grabar las frases nuevas. Ahora se espera a que no quede ninguna
    grabación en curso o en cola."""
    t0 = time.time()
    while time.time() - t0 < limite:
        if not corriendo(flujo):
            return True
        time.sleep(60)
    # Regla 761 (02-01-2027, Agente reparador: la grabación terminó a las 13:20:58 UTC y el auditor se rindió a las 13:21:57 sin
    # volver a mirar, porque el último minuto de espera se fue en el sleep). Una última mirada al vencer el plazo; el presupuesto
    # ya guarda 2,5 rondas, así que la segunda ronda cabe.
    return not corriendo(flujo)


def aviso_tras_espera(pendientes):
    """Regla 590 (25-12-2026, Agente reparador: «Auditor de voces» quedó en amarillo y escalado con las 5 voces al 100 %).
    Si la grabación ya estaba corriendo, el auditor espera y vuelve a revisar; antes dejaba siempre el aviso «la grabación
    estaba corriendo» aunque la nueva revisión saliera perfecta, y el Panel pintaba amarillo por un aviso de trámite.
    Ahora el aviso queda solo si tras la espera aún faltan idiomas por grabar."""
    return ["la grabación estaba corriendo y al terminar aún faltan: " + ", ".join(l for l, _ in pendientes)] if pendientes else []


def por_grabar(g, u):
    """Regla 428 (19-12-2026, Agente reparador: FR y DE en amarillo con «3 de 7 frases con la voz del aparato» tras corregir
    traducciones a las 14:41 UTC). Solo una falla de la grabación mandaba a grabar de nuevo; si el texto cambiaba sin bajar la
    cobertura del umbral, la prueba de uso fallaba y nadie regrababa. Ahora también regraba esos idiomas: las frases que faltan
    ya quedaron en datos/voz-faltan (regla 398) y la nueva grabación las incluye. Devuelve [(idioma, falla)]."""
    out = []
    for l in g:
        fu = (u.get(l) or {}).get("falla", "")
        if g[l]["falla"]:
            out.append((l, g[l]["falla"]))
        elif "voz del aparato" in fu:
            out.append((l, fu))
    return out


def puede_reparar(reparaciones, fallas, ultima, ahora, faltan=None, nuevos=False):
    """Regla 311 (14-12-2026, Agente reparador: PT, FR y DE en rojo a las 22:00 de Chile con «la edición cambió» y sin reparar
    porque ya se había grabado 2 veces). Si el sitio cambia de noche, el tope de 2 grabaciones dejaba la voz en rojo hasta el
    otro día. Se permiten hasta 4 grabaciones si TODAS las fallas son solo de cobertura (texto nuevo) y la última fue hace 1 h o más (regla 477; antes 2 h)."""
    if reparaciones < 2:
        return True
    # Regla 507 (21-12-2026, Panel en rojo a las 22:04: «Dólar observado… rige el 22 de diciembre» y el euro). El Banco Central publica
    # el dólar de mañana en la tarde y la edición cambia sola cada noche; con 4 grabaciones ya gastadas la voz quedaba en rojo hasta
    # el otro día por 2 frases. Si faltan 10 frases o menos se permiten hasta 7 (cada grabación tarda unos 20 minutos en GitHub, gratis).
    # Regla 550 (23-12-2026, Agente reparador 18:40 de Chile: voz en rojo con 11 frases sin grabar tras 6 grabaciones). El sitio se
    # volvió a publicar a las 21:17 UTC (dólar y euro de mañana, Tu Comuna Hoy y un par de noticias) después de la 6.ª grabación;
    # con 11 frases (más de 10) el tope bajaba a 4 y la voz quedaba en rojo toda la noche. Ahora hasta 20 frases nuevas permiten 8.
    # Regla 571 (25-12-2026 01:45 UTC, Agente reparador: voz EN y PT en rojo con 65 frases sin grabar a las 22:40 de Chile). Tendencias
    # y Tu Comuna Hoy se tradujeron solas después del reinicio del cupo de IA (00:00 UTC, regla 570), con 4 grabaciones ya gastadas a
    # las 17:46 UTC; con más de 20 frases el tope de 4 dejaba la voz del aparato toda la noche. Con muchas frases se permiten hasta 6
    # (la espera de 1 h sigue valiendo, así que no se graba en bucle).
    tope = 4 if faltan is None else (8 if faltan <= 20 else 6)
    if reparaciones >= tope or not fallas or not all(("la edición cambió" in x or "voz del aparato" in x) for x in fallas):
        return False
    # Regla 562 (24-12-2026, Agente reparador: DE cambió a las 14:30 UTC justo después de regrabar ES y PT a las 14:35; la espera de
    # 1 h bloqueaba a DE aunque nunca se había regrabado, y la luz quedaba roja casi 2 h). La espera solo vale para idiomas recién regrabados.
    if nuevos:
        return True
    try:
        # Regla 477 (21-12-2026): 1 h en vez de 2 h. El Traductor de respaldo cambió PT, FR y DE mientras se anotaban las frases
        # (11:56 UTC); con 2 h la ronda de las 13:40 tampoco podía regrabar y la luz quedaba roja hasta la grabación de las 14:35.
        # Regla 564 (24-12-2026 12:55, Germán: «cada vez que el semáforo estuviese en amarillo o en rojo los Agentes repararan
        # inmediatamente»). Con pocas frases (20 o menos) la espera baja a 20 minutos, lo que dura una grabación: la voz ya no queda
        # una hora en rojo por una sola frase (la de los barcos del Estrecho, 24-12). Con muchas frases sigue la hora.
        # Regla 579 (25-12-2026, Germán «Reparar urgente»: voz en rojo). El auditor corre cada hora y miró a las 13:01:26 una grabación
        # de las 12:01:33: le faltaron 7 segundos para la hora y la voz quedó otra hora en rojo. La espera larga baja a 50 minutos, así
        # una vuelta horaria del auditor nunca queda corta por segundos (y sigue sin grabarse en bucle).
        espera = 1200 if faltan is not None and faltan <= 20 else 3000
        return (ahora - dt.datetime.fromisoformat(ultima.replace("Z", "+00:00"))).total_seconds() >= espera
    except (AttributeError, ValueError):
        return True


def capturar_con_tope(f, d, idiomas, tope=600, correr=subprocess.run):
    """Regla 672 (28-12-2026, Agente reparador: el Auditor de las 19:55 UTC se quedó 70 minutos mudo después de «PREPARADA FR» y el flujo
    lo cortó a los 75 sin dejar informe; la luz quedó con el informe viejo de las 18:57 toda la tarde). Un evaluate de Playwright no tiene
    tope: si la página en francés se cuelga, la captura espera para siempre. Ahora cada idioma se anota en su propio proceso con un tope
    de 10 minutos (lo normal es 1 a 2); el idioma colgado se omite (su cobertura se mide en la próxima vuelta) y los demás siguen."""
    cap = {}
    vn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voz_neuronal.py")
    for l in idiomas:
        s = os.path.join(d, f"c-{l}.json")
        try:
            correr([sys.executable, vn, "capturar", f, s, f"idiomas={l}"], timeout=tope)
            cap.update(json.load(open(s, encoding="utf-8")).get("idiomas") or {})
        except subprocess.TimeoutExpired:
            print(f"AVISO {l}: la captura se colgó más de {tope // 60} minutos; se omite el idioma en esta vuelta (regla 672)")
        except (OSError, ValueError, AttributeError) as ex:
            print(f"AVISO {l}: no se pudo anotar lo que el lector diría hoy ({str(ex)[:120]})")
    return cap


def ronda(f, rapido):
    with tempfile.TemporaryDirectory() as d:
        cap = capturar_con_tope(f, d, list(IDIOMAS))   # regla 672
    g = revisar_grabacion(f, cap)
    u = {} if rapido else revisar_uso(f, [l for l in IDIOMAS if not g[l]["falla"]])
    if not rapido:   # regla 607: además, la edición completa de cada idioma, sin una sola frase con otra voz
        try:
            lc = revisar_lectura(f, [l for l in IDIOMAS if not g[l]["falla"]])
        except Exception as ex:   # noqa: BLE001
            print("AVISO: no se pudo hacer la lectura completa:", ex)
            lc = {}
        for l, x in lc.items():
            y = u.setdefault(l, {"falla": ""})
            y["lectura_completa"] = x.get("lectura_completa")
            if y.get("falla") == NO_INDICE and (x.get("lectura_completa") or {}).get("indice"):
                # Regla 635 (27-12-2026, Agente reparador: EN en rojo con «el lector no encontró la grabación del día» y la lectura
                # completa leyó el índice de 1067 frases): la prueba corta espera 20 s y el índice tardó. Si la lectura completa lo
                # encontró, no es falla; queda como aviso y se vuelve a probar en la próxima vuelta.
                y["falla"] = ""
                y["aviso"] = y.get("aviso") or "la prueba corta no vio a tiempo el índice de la voz; la lectura completa sí lo leyó"
            if x.get("falla") and not y.get("falla"):
                y["falla"] = x["falla"]
            if x.get("aviso") and not y.get("aviso"):
                y["aviso"] = x["aviso"]
    cobertura_por_lectura(g, u)
    return g, u


SIN_MEDIR = "no se pudo anotar lo que el lector diría hoy (cobertura sin medir)"
AVISOS_TRAMITE = ("no se pudo probar: la página tardó", "la prueba corta no vio a tiempo el índice")   # regla 744


def cobertura_por_lectura(g, u):
    """Regla 712 (30-12-2026, Agente reparador: voz en amarillo a las 17:42 UTC con las 5 voces bien). La captura en alemán se colgó
    (regla 672) y quedó el aviso «cobertura sin medir», aunque la lectura completa de ese idioma recorrió la edición entera con 906
    frases grabadas y 0 con otra voz. Esa lectura ya prueba la cobertura, así que el aviso pasa a «notas» y no pinta amarillo."""
    for l, x in g.items():
        lc = (u.get(l) or {}).get("lectura_completa") or {}
        ok = not x.get("falla") and not (u.get(l) or {}).get("falla") and lc.get("indice") and (lc.get("grabadas") or 0) >= 2 and lc.get("otra_voz") == 0
        if ok and SIN_MEDIR in x.get("avisos", []):
            x["avisos"].remove(SIN_MEDIR)
            x.setdefault("notas", []).append(f"cobertura medida con la lectura completa: {lc['grabadas']} frases grabadas y 0 con otra voz (regla 712)")
        # Regla 744 (01-01-2027, Agente reparador: voz en amarillo todo el día, 14:37 a 18:41 UTC, con las 5 voces bien). La prueba
        # corta de PT, FR o DE se pasó de 2 a 3 minutos o no vio el índice a tiempo, pero la lectura completa del mismo idioma recorrió
        # la edición con 0 frases con otra voz. Ese aviso de trámite pasa a notas; con cualquier otro aviso, o con otra voz, se queda.
        y = u.get(l) or {}
        if ok and str(y.get("aviso") or "").startswith(AVISOS_TRAMITE):
            x.setdefault("notas", []).append(f"prueba corta lenta ({y.pop('aviso')[:60]}…), pero la lectura completa salió limpia: {lc['grabadas']} frases grabadas y 0 con otra voz (regla 744)")


def mandar_otra(f, pendientes):
    """Regla 642: sube datos/voz-faltan y manda a grabar de nuevo los idiomas que siguen con frases sin grabar."""
    if not pendientes:
        return False
    subir_faltan(f)
    r = gh("api", "-X", "POST", f"repos/{REPO}/actions/workflows/voz-neuronal.yml/dispatches", "-f", "ref=main", "-f", f"inputs[fecha]={f}")
    if r.returncode == 0:
        print(f"REPARANDO: se manda a grabar de nuevo ({', '.join(l for l, _ in pendientes)})")
    return r.returncode == 0


def lecciones_de_voz():
    """Regla 437: el Auditor de voces lee primero la memoria de errores (datos/aprendizaje/lecciones.json) que tocan a las voces."""
    try:
        L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "aprendizaje", "lecciones.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    return [x["leccion"] for x in L if "voz" in (x.get("auditor", "") + " " + x.get("leccion", "")).lower()][:8]


def main():
    try:   # regla 440: primero la memoria de errores que le toca
        import memoria_errores
        memoria_errores.imprimir("voz")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default="")
    ap.add_argument("--sin-reparar", action="store_true")
    ap.add_argument("--rapido", action="store_true", help="sin la prueba de uso real")
    a = ap.parse_args()
    ahora = dt.datetime.now(TZ)
    f = a.fecha or (ahora.date().isoformat() if ahora.hour >= 8 else (ahora.date() - dt.timedelta(days=1)).isoformat())
    previo = json.load(open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
    reparaciones = previo.get("reparaciones", 0) if previo.get("fecha") == f else 0
    ultima = previo.get("ultima_reparacion", "") if previo.get("fecha") == f else ""
    antes = set(previo.get("grabados", previo.get("reparados", [])) if previo.get("fecha") == f else [])
    t_ini = time.time()
    g, u = ronda(f, a.rapido)
    dur = time.time() - t_ini
    reparado, avisos = [], []
    grabados = sorted(antes)
    malos = [l for l in IDIOMAS if g[l]["falla"] or (u.get(l) or {}).get("falla")]
    pg_ = por_grabar(g, u)
    graba = [l for l, _ in pg_]
    if graba and not a.sin_reparar:
        faltan = sum(len(g[l].get("sin_grabar") or []) for l in graba) if all(g[l].get("sin_grabar") for l in graba) else None
        if not puede_reparar(reparaciones, [x for _, x in pg_], ultima, dt.datetime.now(dt.timezone.utc), faltan,
                              nuevos=bool(antes) and not (set(graba) & antes)):
            avisos.append(f"ya se volvió a grabar {reparaciones} veces hoy: se espera la próxima vuelta para regrabar (o queda para revisar a mano si se llegó al tope)")
        elif corriendo("voz-neuronal.yml"):
            if not esperar_libre("voz-neuronal.yml", limite_espera(time.time() - t_ini, dur, 2700)):   # reglas 642 y 669
                avisos.append("la grabación sigue corriendo; la próxima vuelta la revisa")
                pend = None
            else:
                g, u = ronda(f, a.rapido)
                pend = por_grabar(g, u)
            if pend is None:
                pass
            elif pend and mandar_otra(f, pend):   # regla 642: la grabación que corría no traía las frases nuevas; se manda otra
                reparaciones += 1
                ultima = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                grabados = sorted(set(grabados) | {l for l, _ in pend})
                avisos.append("la grabación que corría no traía las frases nuevas; se mandó otra con ellas (" + ", ".join(l for l, _ in pend) + ")")
            else:
                avisos += aviso_tras_espera(pend)
        else:
            subir_faltan(f)   # regla 466: la grabación parte desde main; sin esto no ve datos/voz-faltan
            desde = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            r = gh("api", "-X", "POST", f"repos/{REPO}/actions/workflows/voz-neuronal.yml/dispatches", "-f", "ref=main", "-f", f"inputs[fecha]={f}")
            if r.returncode == 0:
                reparaciones += 1
                ultima = desde
                grabados = list(graba)
                print(f"REPARANDO: se manda a grabar de nuevo ({', '.join(graba)})")
                time.sleep(20)
                if esperar("voz-neuronal.yml", desde, limite_espera(time.time() - t_ini, dur, 2400)):   # regla 669
                    g2, u2 = ronda(f, a.rapido)
                    reparado = [l for l in graba if not g2[l]["falla"] and not (u2.get(l) or {}).get("falla")]
                    g, u = g2, u2
                else:
                    avisos.append("la grabación sigue corriendo; la próxima vuelta la revisa")
            else:
                avisos.append("no se pudo mandar a grabar: " + (r.stderr or "")[:120])
    malos = [l for l in IDIOMAS if g[l]["falla"] or (u.get(l) or {}).get("falla")]
    fallas = [f"{l}: {g[l]['falla'] or u[l]['falla']}" for l in malos]
    notas = []
    for l in IDIOMAS:
        avisos += [f"{l}: {x}" for x in g[l].get("avisos", [])]
        notas += [f"{l}: {x}" for x in g[l].get("notas", [])]
        if (u.get(l) or {}).get("aviso"):
            avisos.append(f"{l}: {u[l]['aviso']}")
    informe = {"fecha": f, "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ok": not malos,
               "grabacion": g, "uso": u, "fallas": fallas, "reparados": reparado, "reparaciones": reparaciones,
               "ultima_reparacion": ultima, "grabados": grabados, "avisos": avisos, "notas": notas}
    os.makedirs("datos", exist_ok=True)
    json.dump(informe, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(SALIDA, "a").write("\n")
    print(json.dumps({k: informe[k] for k in ("fecha", "ok", "fallas", "reparados", "avisos")}, ensure_ascii=False, indent=1))
    for l in IDIOMAS:
        print(l, {k: g[l].get(k) for k in ("frases", "cobertura", "volumen_medio_db", "falla")}, (u.get(l) or {}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
