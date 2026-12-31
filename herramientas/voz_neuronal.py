"""Voz neuronal grabada del lector «Escuchar» (regla 265, 13-12-2026).

Germán, 00:39: la voz del lector «se escucha muy bajo... mejora más su voz en la acentuación, exclamación, puntuación, pausas, etc, que
suene más natural y fluida, para que se escuche más humana... Audita la voz de las noticias en todos los idiomas»; 01:06: «Sí, aplica la
implementación de voces neuronales».

Cómo funciona, en peras y manzanas:
  1. capturar: abre la edición publicada en cada idioma con un navegador sin pantalla (Playwright) y le pide al lector del sitio
     (sitio/modulos/voz.js) que «lea» todo al instante sin sonar (W.__cnVozCaptura). Así se anota cada frase EXACTA que diría, con su
     huella (idioma + texto). Más las frases fijas (preguntas, índice, auspicios).
  2. grabar: cada frase con la voz neuronal de Microsoft de su idioma (edge-tts, gratis), en orden, juntas en un solo MP3 por idioma,
     con un índice {huella: [byte inicial, byte final]}. El lector pide solo los pedazos que necesita.
  3. El flujo voz-neuronal.yml lo publica en la publicación (release) «voz-AAAA-MM-DD» y el sitio lo sirve en /voz-neuronal/.

  python3 herramientas/voz_neuronal.py capturar F /tmp/vn/captura.json [idiomas=es,en,pt,fr,de]
  python3 herramientas/voz_neuronal.py grabar F /tmp/vn/captura.json /tmp/vn/salida
  python3 herramientas/voz_neuronal.py repasar F /tmp/vn/captura.json /tmp/vn/salida   (regla 584: solo las frases que cambiaron)
"""
import asyncio
import hashlib
import json
import re
import os
import sys
import time

VOCES = {"es": "es-CL-CatalinaNeural", "en": "en-US-EmmaNeural", "pt": "pt-BR-FranciscaNeural", "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}
# Regla 405 (18-12-2026, Germán 08:25: «Las voces de Catalina (B) y Emma (D) quedaron perfectas, para que las implementen»).
# Catalina del lector en español: la B de la demo, 10 % más ágil y 6 Hz más alta (más sonriente). Antes iba sin ajuste y sonaba
# «apagada, triste, demasiado pausada» (regla 403).
AJUSTE = {"es": {"rate": "+10%", "pitch": "+6Hz"}}
# Regla 644 (27-12-2026, Germán 22:25): «cuando uno dice sé tantos... por algo tiene signos de exclamación... tiene que sonar así como
# una exclamación de alegría... que levante el ánimo». El título de la sección se graba más alegre (tono más alto y algo más ágil) y
# «Sé-tantos» se dice como dos palabras, sin pausa en el guion. La clave del clip sigue siendo la frase de la página: solo cambia lo que dice la voz.
import re as _re
ALEGRE = {"es": [(_re.compile(r"¡\s*Sé-tantos\s*!", _re.I), {"rate": "+14%", "pitch": "+18Hz", "volume": "+10%"})]}   # regla 664: base de la demo Z1
# Regla 656 (28-12-2026, Germán 00:31: «la voz de Catalina debe pronunciarlo "Sé_tánnntos!"»; 01:23: eligió la demo D2 «por la
# entonación o acentuación» pero con la «a» levemente más corta). Quedó la demo D2a: «Sé taánnntos», a +10 % y +18 Hz (0,75 s).
# Regla 664 (28-12-2026, Germán 08:24: «no tan robotizado ni como tan marcado»; 09:08: «Utilicemos la versión "Z1"»): vuelve
# la palabra natural «Sé tántos», sin letras estiradas; el énfasis lo pone voz_natural, suave.
DICHO_SETANTOS = "Sé tántos"
# Regla 657: la «a» ya viene larga por el texto; voz_natural solo le da la curva humana (demo N1: pico +4,5 semitonos, sin estirar).
NATURAL = {"estirar": 1.15, "pico_st": 1.0, "estirar_e": 1.5, "pico_e": 2.5, "tono_st": -0.7, "db_e": 1.5, "db_a": 0.0, "vibrato": 0.008}   # regla 664: demo Z1, natural y poco marcada


def hablado(l, t):
    """(texto que se dice, ajuste de voz) para una frase: el título de «¡Sé-tantos!» con voz de alegría (regla 644)."""
    aj = dict(AJUSTE.get(l, {}))
    for rx, extra in ALEGRE.get(l, []):
        if rx.search(t):
            aj.update(extra)
    return t.replace("Sé-tantos", DICHO_SETANTOS).replace("sé-tantos", DICHO_SETANTOS.lower()), aj
# Regla 406 (18-12-2026, Germán 09:48: «La única voz que mejoró con los cambios y me gustó es H (Catalina B + estilo Sulafat)»):
# cada frase de Catalina pasa por herramientas/estilo_voz.py (melodía más amplia, voz más clara y presente). Si falla, queda la frase B.
ESTILO_SULAFAT = {"es"}
SITIO = os.environ.get("SITIO", "https://www.cofrad.es")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 cofradenews-voz"
MAX_FRASES = 4000
import re as _re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aligerar import aligerar   # regla 592
# Regla 319 (14-12-2026): «object, object» llegó a la voz porque una función pisó a otra. Toda grabación revisa que ninguna frase traiga
# restos de código: [object …], undefined, NaN, null suelto, marcadores {f} o ${…}, «function(» o «=>».
RARAS = _re.compile(r"\[object|\bundefined\b|\bNaN\b|(?<![\w-])null(?![\w-])|\{[a-z]\}|\$\{|function\s*\(|=>")   # tope por idioma (una edición normal tiene cientos)


MASCARA = re.compile(r"[0-9]+(?:[.,:][0-9]+)*")
# Regla 670: la cola del atraso de los vuelos («, 2 con retraso», «· 2 avec retard»…) aparece y desaparece cada hora; la máscara la quita
# para que la frase calce con su última versión grabada (igual que NEURO_RET en voz.js).
COLA_RET = re.compile(r"\s*[·,]\s*\d+\s+(?:con retraso|delayed|com atraso|avec retard|verspätet)", re.I)


def clave_mascara(l, t):
    """regla 615: la misma huella que neuroClaveMascara() de voz.js (texto con los números tapados por «#», marcado con «~»)."""
    return huella(l, "~" + MASCARA.sub("#", COLA_RET.sub("", t))) if re.search(r"[0-9]", t) else ""


def con_mascaras(frases, clips, m=None):
    """Por cada frase grabada que tenga números, la huella de su texto con los números tapados apunta a su grabación. Lo nuevo pisa a lo
    viejo, así la voz usa la versión grabada más reciente de esa frase."""
    m = dict(m or {})
    for fr in frases:
        k = clave_mascara(fr.get("l", ""), fr["t"]) if fr.get("l") else ""
        if k and fr["h"] in clips:
            m[k] = fr["h"]
    return m


def huella(l, t):
    """La misma huella FNV-1a de 32 bits que calcula voz.js (sobre las unidades UTF-16 del texto)."""
    h = 0x811C9DC5
    s = (l + "|" + t).encode("utf-16-le")
    for i in range(0, len(s), 2):
        h ^= s[i] | (s[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def abrir_con_voz(pg, url, espera_ms=90000):
    """Regla 277 (13-12-2026, Auditor de voces en rojo por «Page.wait_for_function: Timeout 60000ms»): la edición completa pesa
    unos 9 MB y en el robot de GitHub a veces tarda más de un minuto en dejar lista la voz. Se espera hasta 90 s y, si no llega,
    se recarga la página una vez y se esperan 120 s más. Si tampoco, se lanza el error (lo decide quien llama)."""
    for intento, ms in ((1, espera_ms), (2, 120000)):
        try:
            pg.goto(url, wait_until="load", timeout=120000)
            pg.wait_for_function("() => !!window.__cnVozAPI", timeout=ms)
            return intento
        except Exception:   # noqa: BLE001
            if intento == 2:
                raise
    return 0


PREPARAR_JS = """async () => {
  const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
  for (let y = 0; y < document.documentElement.scrollHeight; y += 800) { window.scrollTo(0, y); await dormir(60); }
  const t = document.getElementById('turismo-sec'); if (t) t.scrollIntoView();
  try { await Promise.race([dormir(25000), Promise.all([...document.querySelectorAll('#cgw .cg-mes.activa .cg-det-in[data-cg-lazy]')].map((x) => window.__cnCgCargar ? window.__cnCgCargar(x) : null))]); } catch (e) {}
  for (let i = 0; i < 60; i++) {
    const s = document.getElementById('tur-slot');
    if (!s || (s.children.length > 1 && !s.querySelector('.tur-carga'))) break;
    await dormir(250);
  }
  window.scrollTo(0, 0); await dormir(800);
  return { turismo: !!document.querySelector('#tur-slot') && document.getElementById('tur-slot').children.length, congreso: document.querySelectorAll('#cgw .cg-mes.activa .cg-det-in:not([data-cg-lazy]), #cgw .cg-mes.activa .cg-det-in[data-cg-ok]').length };
}"""


def preparar(pg, l=""):
    """Regla 607 (26-12-2026, Germán 17:59: «no se mantiene constante la misma voz... en algunos párrafos aparece una voz distinta»).
    La lectura completa de prueba mostró 57 frases en español con la voz del aparato: la captura en español partía apenas abría la
    página, antes de que cargaran el Turismo (se carga al verse o a los 9 s) y el detalle de las votaciones del Congreso (se baja
    después de cargar la página), así que esas frases nunca se grababan; el lector real sí las encontraba. Antes de capturar se recorre
    la página entera, se carga el Turismo y el detalle del mes activo del Congreso, como los verá quien escucha."""
    try:
        r = pg.evaluate(PREPARAR_JS)
        print(f"PREPARADA {l.upper()} · {r}")
    except Exception as ex:   # noqa: BLE001
        print(f"AVISO {l}: no se pudo preparar la página ({str(ex)[:120]})")


def pasada_celular(nav, l, url, segundos=240):
    """Regla 398 (17-12-2026, Germán: en inglés, desde el celular, la primera noticia y la explicación de cómo interrumpir sonaban
    con otra voz). La grabación se capturaba como un computador sin micrófono, pero en un celular con micrófono el lector arma otras
    frases (por ejemplo, la pregunta con «toca la pantalla para darme una orden» y las variantes «mientras hablo»). Esta segunda
    pasada lee como un Android con micrófono y suma lo que falte."""
    ctx = nav.new_context(user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36",
                          viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    aligerar(ctx)   # regla 592: la voz no necesita imágenes, fuentes ni medición
    ctx.add_init_script("""
      window.__cnVozCaptura = []; window.__cnVozCfg = { continuo: true };
      try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'si', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); } catch (e) {}
    """ % l)
    pg = ctx.new_page()
    try:
        abrir_con_voz(pg, url)
        if l != "es":
            pg.wait_for_timeout(8000)
        preparar(pg, l)   # regla 607
        pg.evaluate("() => __cnVozAPI.encender(true)")
        t0, ant, quieto = time.time(), -1, 0
        while time.time() - t0 < segundos and quieto < 20:
            pg.wait_for_timeout(1000)
            n = pg.evaluate("() => window.__cnVozCaptura.length")
            quieto = quieto + 1 if n == ant else 0
            ant = n
        lista = pg.evaluate("() => window.__cnVozCaptura")
        print(f"CELULAR {l.upper()} · {len(lista)} frases")
        return lista
    except Exception as ex:   # noqa: BLE001  (si falla, queda la captura normal)
        print(f"AVISO {l}: la pasada de celular no corrió ({str(ex)[:120]})")
        return []
    finally:
        ctx.close()


def faltan_reportadas(f, l):
    """Regla 398: frases que el Auditor de voces oyó con la voz del aparato (datos/voz-faltan/F.json)."""
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-faltan", f"{f}.json"), encoding="utf-8"))
        return [t for t in d.get(l, []) if isinstance(t, str) and t.strip()][:300]
    except (OSError, ValueError):
        return []


def capturar(f, salida, idiomas, celular=True):
    """Regla 727 (31-12-2026, Agente reparador): a las 11:14 UTC la captura quedó colgada 90 minutos sin escribir ni una línea
    (la salida iba a un búfer) y GitHub la canceló; la cola de grabaciones quedó detenida y el Auditor de voces en rojo con 183 frases
    en PT y 205 en FR con la voz del aparato. La carga del Congreso esperaba una promesa sin tope y cada idioma podía demorar sin
    límite. Ahora la carga tiene tope de 25 s, las esperas de la página tienen tope de 60 s, la salida se escribe al momento y el paso
    del flujo tiene tope de 50 minutos para que el reparador lo relance en vez de esperar la hora y media."""
    import sys
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:   # noqa: BLE001
        pass
    from playwright.sync_api import sync_playwright
    out = {"fecha": f, "idiomas": {}}
    with sync_playwright() as p:
        nav = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        # Regla 572 (25-12-2026, Agente reparador: a las 02:00 UTC ES, FR y DE se omitieron por «Timeout 120000ms» en una sola
        # vuelta, con EN y PT bien minutos después). Un idioma que no abre se reintenta una vez al final de la cola, cuando la
        # página ya tuvo varios minutos para recuperarse, en vez de dejar la cobertura sin medir y la luz amarilla.
        cola, otra_vez = list(idiomas), set()
        for l in cola:
            ctx = nav.new_context(user_agent=UA, viewport={"width": 1280, "height": 900}, locale={"es": "es-CL", "en": "en-US", "pt": "pt-BR", "fr": "fr-FR", "de": "de-DE"}[l])
            aligerar(ctx)   # regla 592
            ctx.add_init_script("""
              window.__cnVozCaptura = []; window.__cnVozCfg = { continuo: false };
              try { localStorage.setItem('cn-voz', JSON.stringify({ e: 'no', vcl: 1, vfr: 1 })); localStorage.setItem('cofrade-idioma', '%s'); localStorage.setItem('cn-suscrito', '1'); } catch (e) {}
              document.addEventListener('cofrade-idioma-listo', function () { window.__idiomaListo = 1; });
            """ % l)
            pg = ctx.new_page()
            getattr(pg, "set_default_timeout", lambda _ms: None)(60000)   # regla 727
            errores = []
            pg.on("pageerror", lambda e: errores.append(str(e)))
            url = f"{SITIO}/edicion/{f}" + ("" if l == "es" else f"?l={l}")
            try:
                abrir_con_voz(pg, url)
            except Exception as ex:   # noqa: BLE001  (un idioma lento no bota la captura de los demás)
                ctx.close()
                if l not in otra_vez:
                    otra_vez.add(l)
                    cola.append(l)
                    print(f"AVISO {l}: la voz no quedó lista ({str(ex)[:120]}); se reintenta al final")
                    continue
                print(f"AVISO {l}: la voz no quedó lista ni recargando la página ({str(ex)[:120]}); se omite el idioma")
                continue
            if l != "es":   # espera la traducción de la página (o 40 s)
                t0 = time.time()
                while time.time() - t0 < 40:
                    if pg.evaluate(f"() => (document.documentElement.lang || '').slice(0, 2) === '{l}' && !!window.__idiomaListo"):
                        break
                    pg.wait_for_timeout(500)
                pg.wait_for_timeout(4000)
            lang = pg.evaluate("() => (document.documentElement.lang || '').slice(0, 2)")
            if (lang or "es") != l and not (l == "es" and lang in ("", "es")):
                print(f"AVISO {l}: la página quedó en «{lang}», se omite el idioma")
                ctx.close()
                continue
            preparar(pg, l)   # regla 607: Turismo y Congreso cargados antes de capturar
            pg.evaluate("() => __cnVozAPI.encender(false)")
            t0, ant, quieto = time.time(), -1, 0
            while time.time() - t0 < 600:
                pg.wait_for_timeout(1000)
                n = pg.evaluate("() => window.__cnVozCaptura.length")
                modo = pg.evaluate("() => __cnVozAPI.estado().modo")
                quieto = quieto + 1 if n == ant else 0
                ant = n
                if modo == "fin" and quieto >= 2:
                    break
                if quieto >= 20:
                    break
            extra = pg.evaluate("() => __cnVozAPI.capturaExtra()")
            lista = pg.evaluate("() => window.__cnVozCaptura")
            if celular:   # regla 615: el Repaso en vivo solo busca datos que cambiaron; las frases propias del celular ya están grabadas
                lista += pasada_celular(nav, l, url)   # regla 398
            for t in faltan_reportadas(f, l):       # regla 398: lo que el Auditor de voces oyó con otra voz
                lista.append({"h": huella(l, t), "t": t})
            vistos, frases = set(), []
            for x in lista:
                h, t = x.get("h"), (x.get("t") or "").strip()
                if not h or not t or h in vistos:
                    continue
                if huella(l, t) != h:
                    print(f"AVISO {l}: la huella no calza para «{t[:60]}»")
                    continue
                vistos.add(h)
                frases.append({"h": h, "t": t})
            out["idiomas"][l] = frases[:MAX_FRASES]
            raras = [x["t"] for x in frases if RARAS.search(x["t"])]   # regla 319: texto roto que la voz leería en voz alta
            for t in raras[:8]:
                print(f"ALERTA {l.upper()}: frase rota «{t[:110]}»")
            print(f"REVISION {l.upper()} · frases rotas {len(raras)}")
            print(f"CAPTURA {l.upper()} · {len(frases)} frases ({extra} fijas) · modo final {modo} · errores JS {len(errores)}")
            ctx.close()
        nav.close()
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    json.dump(out, open(salida, "w", encoding="utf-8"), ensure_ascii=False)
    return out


async def _grabar_idioma(l, frases, tmp, concurrencia=6):
    import edge_tts
    sem = asyncio.Semaphore(concurrencia)
    voz = VOCES[l]

    async def una(i, fr):
        ruta = os.path.join(tmp, f"{l}-{i:05d}.mp3")
        async with sem:
            for intento in range(4):
                try:
                    txt, aj = hablado(l, fr["t"])
                    com = edge_tts.Communicate(txt, voz, **aj)
                    datos = bytearray()
                    async for ch in com.stream():
                        if ch.get("type") == "audio":
                            datos.extend(ch["data"])
                    if len(datos) > 1200:
                        open(ruta, "wb").write(datos)
                        return ruta
                except Exception:   # noqa: BLE001 — se reintenta
                    pass
                await asyncio.sleep(2 + 3 * intento)
        return None

    return await asyncio.gather(*(una(i, fr) for i, fr in enumerate(frases)))


def natural_mp3(ruta):
    """Regla 657 (28-12-2026, Germán 01:30: «que suene más humana y natural... que parezca una voz de mujer real»): la exclamación
    «¡Sé taánnntos!» pasa por herramientas/voz_natural.py (tono que sube al pico y baja deslizando, leve temblor, sin el «!» de un
    segundo de silencio). Si algo falla, queda la grabación tal cual."""
    import subprocess
    import tempfile
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import voz_natural
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta, "-ac", "1", "-ar", "24000", a], check=True, timeout=60)
            if not voz_natural.exclamacion(a, b, **NATURAL):
                return False
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", b, "-af", voz_natural.FILTRO_CALIDO, "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "64k",
                            "-id3v2_version", "0", ruta + ".n.mp3"], check=True, timeout=60)
            os.replace(ruta + ".n.mp3", ruta)
            return True
        except Exception as ex:   # noqa: BLE001 — la voz nunca queda sin audio por esto
            print(f"aviso voz_natural: {type(ex).__name__}: {ex}")
            if os.path.exists(ruta + ".n.mp3"):
                os.remove(ruta + ".n.mp3")
            return False


def subir_volumen(ruta):
    """+3,5 dB con limitador (de unos -19 a unos -16 LUFS, lo normal en podcasts y celulares; el pico no pasa de -1 dB).
    Germán, 13-12-2026: la voz «se escucha muy bajo». Si ffmpeg no está o falla, queda el original."""
    import subprocess
    tmp = ruta + ".v.mp3"
    try:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", ruta, "-af", "volume=3.5dB,alimiter=limit=0.89:level=false",
                        "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "48k", "-id3v2_version", "0", tmp], check=True, timeout=60)
        if os.path.getsize(tmp) > 1000:
            os.replace(tmp, ruta)
    except Exception:   # noqa: BLE001
        if os.path.exists(tmp):
            os.remove(tmp)


def grabar(f, captura, carpeta):
    cap = json.load(open(captura, encoding="utf-8"))
    os.makedirs(carpeta, exist_ok=True)
    tmp = os.path.join(carpeta, "tmp")
    os.makedirs(tmp, exist_ok=True)
    resumen = {}
    for l, frases in cap["idiomas"].items():
        if l not in VOCES or not frases:
            continue
        rutas = asyncio.run(_grabar_idioma(l, frases, tmp))
        if l in ESTILO_SULAFAT:   # regla 406: Catalina con el estilo de Google Sulafat (la H de la demo)
            from concurrent.futures import ProcessPoolExecutor
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import estilo_voz
            listos = [r for r in rutas if r]
            with ProcessPoolExecutor(2) as ex:
                ok = list(ex.map(estilo_voz.estilo, listos, [VOCES[l]] * len(listos)))
            print(f"ESTILO SULAFAT {l.upper()} · {sum(ok)} de {len(listos)} frases")
        nat = [r for fr, r in zip(frases, rutas) if r and any(rx.search(fr["t"]) for rx, _ in ALEGRE.get(l, []))]
        print(f"EXCLAMACIÓN NATURAL {l.upper()} · {sum(natural_mp3(r) for r in nat)} de {len(nat)} frases")   # regla 657
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(subir_volumen, [r for r in rutas if r]))
        clips, pos, malas = {}, 0, 0
        partes = []
        for fr, r in zip(frases, rutas):
            if not r:
                malas += 1
                continue
            b = open(r, "rb").read()
            clips[fr["h"]] = [pos, pos + len(b)]
            partes.append(b)
            pos += len(b)
        if not clips:
            print(f"ERROR {l}: ninguna frase grabada")
            continue
        datos = b"".join(partes)
        ver = hashlib.sha1(datos).hexdigest()[:10]
        archivo = f"{l}-{ver}.mp3"
        open(os.path.join(carpeta, archivo), "wb").write(datos)
        m = con_mascaras([dict(fr, l=l) for fr in frases], clips)   # regla 615
        json.dump({"fecha": f, "l": l, "voz": VOCES[l], "archivo": archivo, "bytes": pos, "clips": clips, "m": m,
                   "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                  open(os.path.join(carpeta, f"{l}.json"), "w", encoding="utf-8"), separators=(",", ":"))
        resumen[l] = {"frases": len(clips), "fallidas": malas, "mb": round(pos / 1e6, 1), "archivo": archivo}
        print(f"GRABADO {l.upper()} · {len(clips)} frases · {malas} fallidas · {pos / 1e6:.1f} MB · {VOCES[l]}")
    for x in os.listdir(tmp):
        os.remove(os.path.join(tmp, x))
    os.rmdir(tmp)
    json.dump({"fecha": f, "idiomas": resumen}, open(os.path.join(carpeta, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return resumen


def repasar(f, captura, carpeta, idiomas):
    """Regla 584 (25-12-2026, Germán «Reparar urgente»: voz en rojo con 9 frases sin grabar). La grabación completa demora ~20 minutos
    (4,5 de captura y 15 de grabación) y en ese rato la edición cambia sola (vuelos en vivo, dólar, naves, avance del Gobierno, índice):
    terminaba siempre con frases nuevas sin voz y la luz en rojo. El repaso vuelve a capturar, graba SOLO las frases nuevas (segundos) y las
    pega al final del MP3 de cada idioma con su índice. Devuelve 0 si hay algo nuevo que publicar, 3 si no hubo cambios y 1 si falló."""
    vieja = json.load(open(captura, encoding="utf-8"))
    nueva_ruta = os.path.join(os.path.dirname(os.path.abspath(captura)), "captura-repaso.json")
    cap2 = capturar(f, nueva_ruta, idiomas, celular=False)
    if not cap2.get("idiomas"):
        return 1
    sub = {"fecha": f, "idiomas": {}}
    for l, frases in cap2["idiomas"].items():
        idx = os.path.join(carpeta, f"{l}.json")
        ya = set((json.load(open(idx, encoding="utf-8")).get("clips") or {}).keys()) if os.path.exists(idx) else set()
        ya |= {x["h"] for x in vieja.get("idiomas", {}).get(l, [])}
        nuevas = [x for x in frases if x["h"] not in ya]
        if nuevas and os.path.exists(idx):   # sin grabación previa de ese idioma no se pega nada (lo hará la grabación completa)
            sub["idiomas"][l] = nuevas
    if not sub["idiomas"]:
        print("REPASO: sin frases nuevas")
        return 3
    ruta_sub = os.path.join(os.path.dirname(os.path.abspath(captura)), "captura-solo-nuevas.json")
    json.dump(sub, open(ruta_sub, "w", encoding="utf-8"), ensure_ascii=False)
    tmpd = os.path.join(carpeta, "repaso")
    hecho = grabar(f, ruta_sub, tmpd)
    resumen_ruta = os.path.join(carpeta, "resumen.json")
    resumen = json.load(open(resumen_ruta, encoding="utf-8")) if os.path.exists(resumen_ruta) else {"fecha": f, "idiomas": {}}
    pegadas = 0
    for l in hecho or {}:
        a, b = json.load(open(os.path.join(carpeta, f"{l}.json"), encoding="utf-8")), json.load(open(os.path.join(tmpd, f"{l}.json"), encoding="utf-8"))
        viejo_mp3 = os.path.join(carpeta, a["archivo"])
        b1, b2 = open(viejo_mp3, "rb").read(), open(os.path.join(tmpd, b["archivo"]), "rb").read()
        clips = dict(a["clips"])
        for h, (x, y) in b["clips"].items():
            if h not in clips:
                clips[h] = [x + len(b1), y + len(b1)]
        datos = b1 + b2
        archivo = f"{l}-{hashlib.sha1(datos).hexdigest()[:10]}.mp3"
        open(os.path.join(carpeta, archivo), "wb").write(datos)
        if archivo != a["archivo"]:
            os.remove(viejo_mp3)
        m = con_mascaras([dict(x, l=l) for x in sub["idiomas"].get(l, [])], clips, a.get("m"))   # regla 615: lo recién grabado pisa
        a.update({"archivo": archivo, "bytes": len(datos), "clips": clips, "m": m, "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        json.dump(a, open(os.path.join(carpeta, f"{l}.json"), "w", encoding="utf-8"), separators=(",", ":"))
        resumen.setdefault("idiomas", {}).setdefault(l, {}).update({"frases": len(clips), "archivo": archivo, "mb": round(len(datos) / 1e6, 1)})
        pegadas += len(b["clips"])
        print(f"REPASO {l.upper()} · {len(b['clips'])} frases nuevas pegadas")
    for x in os.listdir(tmpd):
        os.remove(os.path.join(tmpd, x))
    os.rmdir(tmpd)
    json.dump(resumen, open(resumen_ruta, "w", encoding="utf-8"), ensure_ascii=False)
    # la captura nueva pasa a ser la base del próximo repaso
    base = {"fecha": f, "idiomas": {l: vieja.get("idiomas", {}).get(l, []) + sub["idiomas"].get(l, []) for l in set(vieja.get("idiomas", {})) | set(sub["idiomas"])}}
    json.dump(base, open(captura, "w", encoding="utf-8"), ensure_ascii=False)
    return 0 if pegadas else 3


def main(a):
    if len(a) >= 5 and a[1] == "repasar":
        idiomas = (a[5].split("=", 1)[1] if len(a) > 5 and a[5].startswith("idiomas=") else "es,en,pt,fr,de").split(",")
        return repasar(a[2], a[3], a[4], [x for x in idiomas if x in VOCES])
    if len(a) >= 4 and a[1] == "capturar":
        idiomas = (a[4].split("=", 1)[1] if len(a) > 4 and a[4].startswith("idiomas=") else "es,en,pt,fr,de").split(",")
        out = capturar(a[2], a[3], [x for x in idiomas if x in VOCES])
        return 0 if out["idiomas"] else 1
    if len(a) == 5 and a[1] == "grabar":
        return 0 if grabar(a[2], a[3], a[4]) else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
