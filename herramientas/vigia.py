"""Vigía de Cofrade News (15-11-2026). Corre en GitHub cada 3 horas.

Germán: «agrega un auditor que todos los días revise al menos cada 6 horas si hay algún error en algún contenido y/o en el
funcionamiento de alguna aplicación (medios de pago, formularios, suscripción Socios, gráficos, etc.) para repararlo automáticamente»;
el mismo día, a las 07:21: «que el "auditor" revise, audite, repare y mejore todo cada 3 horas (en vez de cada 6 horas)».

Revisa el sitio como un lector (portada, edición del día, gráficos dibujados, que no falte ningún gráfico ni sección de la edición
anterior, sin errores de JavaScript, Buzón, Socios, Mercado Pago a
través de /salud, Mercados) y los datos de GitHub (frescura de los datos del día y del Pulso, corridas fallidas). Repara SOLO lo que es
seguro y reversible: vuelve a correr las bajadas de datos y del Pulso, vuelve a correr una vez los trabajos fallidos y rehace el índice
de ediciones. Nunca cobra, nunca completa captchas, nunca envía formularios reales. Lo que no se puede reparar aquí queda en
datos/salud-sitio.json (lo lee el auditor de Claude) y en un aviso (issue) del repositorio, que GitHub le manda a Germán por correo.

python3 herramientas/vigia.py [--sin-navegador] [--sin-reparar]
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time

import requests

SITIO = os.environ.get("VIGIA_SITIO", "https://www.cofrad.es")
REPO = os.environ.get("GITHUB_REPOSITORY", "germanperey/cofrade-datos")
API = f"https://api.github.com/repos/{REPO}"
UA = "CofradeNews-Vigia/1.0 (revision del propio sitio; github.com/germanperey/cofrade-datos)"
try:   # 15-11-2026 (auditoría, pendiente 13): hora de Chile real todo el año (UTC-3 en verano, UTC-4 de abril a septiembre)
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("America/Santiago")
except Exception:   # sin base de husos horarios en la máquina: horario de verano de Chile
    TZ = dt.timezone(dt.timedelta(hours=-3))
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ahora():
    return dt.datetime.now(TZ)


class Informe:
    def __init__(self):
        self.revisiones, self.reparaciones = [], []

    def ok(self, nombre, bien, detalle="", grave=True):
        self.revisiones.append({"nombre": nombre, "ok": bool(bien), "detalle": "" if bien else str(detalle)[:400], "grave": grave})
        print(("OK    " if bien else ("FALLA " if grave else "AVISO ")) + nombre + ("" if bien else f" · {detalle}"))
        return bien

    def reparar(self, que, hecho, detalle=""):
        self.reparaciones.append({"que": que, "hecho": bool(hecho), "detalle": str(detalle)[:300]})
        print(("REPARADO " if hecho else "NO SE PUDO REPARAR ") + que + (f" · {detalle}" if detalle else ""))

    @property
    def graves(self):
        return [r for r in self.revisiones if not r["ok"] and r["grave"]]


def pedir(url, **kw):
    kw.setdefault("timeout", 40)
    kw.setdefault("headers", {"User-Agent": UA})
    return requests.request(kw.pop("metodo", "GET"), url, **kw)


def gh(metodo, ruta, **kw):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        return None
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": UA}
    try:
        return requests.request(metodo, API + ruta, headers=h, timeout=30, **kw)
    except requests.RequestException:
        return None


def fecha_esperada(t=None):
    """26-11-2026: la edición sale a las 06:02 y demora hasta ~1,5 h: desde las 08:00 se espera la de hoy; antes, la de ayer basta
    (antes 07:30 y 10:00)."""
    t = t or ahora()
    return t.date() if t.hour >= 8 else t.date() - dt.timedelta(days=1)


# 17-11-2026 (Germán: «En el Landing page de www.cofrad.es está incompleta la cantidad de Indicadores económicos»): el vigía solo
# miraba que el pulso fuera reciente, y desde el 16-11 salía reciente pero sin dólar, euro, UF, UTM ni cobre. Ahora revisa también que
# estén TODAS las cifras: en el pulso (datos/pulso.json) y en la portada publicada.
VIVO_REQUERIDAS = {"dolar": "Dólar observado", "euro": "Euro", "uf": "UF", "utm": "UTM", "tpm": "TPM", "libra_cobre": "Cobre (libra)"}
VIVO_MERCADOS = ("S&P 500", "Nasdaq", "Dow Jones", "Petróleo Brent")
VIVO_PORTADA = ("Dólar observado", "Euro", "UF", "UTM", "TPM", "IPSA (puntos)", "S&P 500", "Nasdaq", "Dow Jones", "Cobre", "Petróleo Brent", "Bitcoin")


def _es_cifra(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def faltan_en_pulso(pu):
    """Cifras que el pulso debería traer y no trae → lista de nombres."""
    pu = pu if isinstance(pu, dict) else {}
    hay = {x.get("clave") for x in pu.get("indicadores") or [] if isinstance(x, dict) and _es_cifra(x.get("valor"))}
    faltan = [n for k, n in VIVO_REQUERIDAS.items() if k not in hay]
    if not _es_cifra((pu.get("ipsa") or {}).get("valor")):
        faltan.append("IPSA")
    merc = {m.get("nombre") for m in pu.get("mercados") or [] if isinstance(m, dict) and _es_cifra(m.get("valor"))}
    faltan += [n for n in VIVO_MERCADOS if n not in merc]
    if not _es_cifra((pu.get("bitcoin") or {}).get("bitcoin_usd")):
        faltan.append("Bitcoin")
    return faltan


def faltan_en_portada(h):
    """Cifras que la portada publicada no muestra en «En vivo» (se compara el nombre, sin la fecha) → lista de nombres."""
    m = re.search(r'<section id="en-vivo".*?</section>', h or "", re.S)
    nombres = [html.unescape(x).split(" · ")[0].strip() for x in re.findall(r'<div class="cifra[^"]*"><small>([^<]*)</small>', m.group(0) if m else "")]
    return [n for n in VIVO_PORTADA if not any(x == n or (n == "Cobre" and x.startswith("Cobre")) for x in nombres)]


def revisar_sitio(inf):
    try:
        r = pedir(SITIO + "/")
        inf.ok("Portada responde", r.status_code == 200, f"HTTP {r.status_code}")
        # 02-01-2027 (regla 759): la galería «Así se ve por dentro» salió de la portada (regla 756); ahora se revisa la portada del día
        # (noticia principal, regla 753) o, si la edición no trae «Lo que mueve la aguja», la presentación de siempre.
        arriba = 'class="pd-tit' in r.text or "<h1>Chile y el mundo" in r.text
        inf.ok("Portada completa (noticia del día y «En vivo»)", arriba and 'id="en-vivo"' in r.text,
               "faltan la noticia del día o el bloque «En vivo»")
        f = faltan_en_portada(r.text) if r.status_code == 200 else list(VIVO_PORTADA)
        inf.ok("«En vivo» de la portada con todos los indicadores", not f, "no se ven: " + ", ".join(f))
    except requests.RequestException as ex:
        inf.ok("Portada responde", False, type(ex).__name__)
    fecha = None
    try:
        r = pedir(SITIO + "/edicion", allow_redirects=False)
        loc = r.headers.get("Location", "")
        fecha = loc.rstrip("/").split("/")[-1] if "/edicion/" in loc else None
        esperada = fecha_esperada()
        inf.ok("La edición más nueva está publicada", bool(fecha) and fecha >= esperada.isoformat(),
               f"el sitio lleva a {fecha or 'ninguna'}; se espera {esperada.isoformat()} o más nueva")
    except requests.RequestException as ex:
        inf.ok("La edición más nueva está publicada", False, type(ex).__name__)
    for ruta, que in (("/mercados", "Mercados"), ("/socios", "Socios"), ("/socios/condiciones", "Condiciones de Socios")):
        try:
            r = pedir(SITIO + ruta)
            inf.ok(f"{que} responde", r.status_code == 200, f"HTTP {r.status_code}")
        except requests.RequestException as ex:
            inf.ok(f"{que} responde", False, type(ex).__name__)
    try:   # el Buzón rechaza bien un envío vacío (nunca se envía uno real)
        r = pedir(SITIO + "/buzon", metodo="POST", json={}, headers={"User-Agent": UA, "Content-Type": "application/json"})
        inf.ok("Buzón responde a un envío inválido sin caerse", r.status_code < 500, f"HTTP {r.status_code}")
    except requests.RequestException as ex:
        inf.ok("Buzón responde a un envío inválido sin caerse", False, type(ex).__name__)
    try:
        r = pedir(SITIO + "/salud")
        j = r.json() if r.status_code == 200 else {}
        inf.ok("Base de datos de Socios y Buzón (D1)", j.get("d1") is True, json.dumps(j)[:200] or f"HTTP {r.status_code}")
        if j.get("mp_configurado"):
            inf.ok("Mercado Pago acepta la llave del sitio", j.get("mp_api") is True, "la API de Mercado Pago no aceptó la consulta de prueba")
        inf.ok("Captcha del Buzón configurado", j.get("turnstile") is True, "falta el secreto de Turnstile", grave=False)
    except (requests.RequestException, ValueError) as ex:
        inf.ok("Base de datos de Socios y Buzón (D1)", False, type(ex).__name__)
    return fecha


def revisar_navegador(inf, fecha):
    """Edición y portada en Chromium: sin errores de JavaScript y con TODOS los gráficos dibujados (la capa LENTO los dibuja al
    llegar a ellos, por eso se recorre la página completa)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        inf.ok("Navegador de prueba disponible", False, "playwright no está instalado", grave=False)
        return
    with sync_playwright() as p:
        b = None
        try:
            b = p.chromium.launch()
            for ruta, que in ((f"/edicion/{fecha}", "Edición"), ("/", "Portada")):
                if not fecha and ruta.startswith("/edicion"):
                    continue
                pg = b.new_page(viewport={"width": 1280, "height": 900}, user_agent=UA)
                errores = []
                pg.on("pageerror", lambda e, L=errores: L.append(str(e)[:200]))
                pg.goto(SITIO + ruta, wait_until="load", timeout=120000)
                pg.wait_for_timeout(2500)
                if que == "Edición":
                    # 15-11-2026 (primera corrida: «195 de 245 sin dibujar»): la capa LENTO dibuja cada gráfico cuando el lector llega
                    # a él. Se lleva cada gráfico VISIBLE a la pantalla y se espera un momento; los de pestañas, páginas o ventanas
                    # cerradas (meses anteriores del Congreso, fichas de otra página) no cuentan: se dibujan al abrirlos.
                    r = pg.evaluate("""async()=>{const completa=!!document.querySelector('.hoja');
                        const oculto=c=>{if(!c.offsetParent||c.getBoundingClientRect().width<10)return true;
                          for(let p=c;p;p=p.parentElement){if(p.hidden||p.getAttribute&&p.getAttribute('aria-hidden')==='true')return true;
                            if(p.tagName==='DETAILS'&&!p.open)return true;if(p.tagName==='DIALOG'&&!p.open)return true;
                            const cs=getComputedStyle(p);if(cs.display==='none'||cs.visibility==='hidden'||cs.contentVisibility==='hidden')return true}return false};
                        const cs=[...document.querySelectorAll(completa?'.chart':'.graf')].filter(c=>!oculto(c));const vacios=[];
                        for(const c of cs){if(c.querySelector('canvas,svg'))continue;c.scrollIntoView({block:'center'});
                          for(let k=0;k<12&&!c.querySelector('canvas,svg');k++)await new Promise(r=>setTimeout(r,150));
                          if(!c.querySelector('canvas,svg'))vacios.push(c.id||c.getAttribute('aria-label')||'?')}
                        return {completa,total:cs.length,vacios,volver:!!document.getElementById('cnVolver'),subir:!!document.getElementById('cnSubir')}}""")
                    inf.ok(f"Edición {fecha}: se sirve la edición completa (no la liviana de respaldo)", r["completa"],
                           "el sitio está mostrando la edición liviana: falta la completa en GitHub", grave=False)
                    minimo = 10 if r["completa"] else 0
                    inf.ok(f"Edición {fecha}: gráficos dibujados", r["total"] >= minimo and not r["vacios"],
                           f"{len(r['vacios'])} de {r['total']} sin dibujar: {', '.join(r['vacios'][:6])}" if r["total"] >= minimo
                           else f"solo {r['total']} gráfico(s) en la página")
                    inf.ok(f"Edición {fecha}: flecha para volver y botón para subir", r["volver"] and r["subir"], r)
                    # 21-12-2026 (regla 472, Germán 07:02: «El botón "Indice" del Newsletter no está funcionando... Clickeo el botón y
                    # no abre»): el Vigía solo vio «gráficos sin dibujar». Ahora aprieta el Índice como un lector y revisa que abra con
                    # sus temas, que el buscador responda y que estén los botones de Escuchar y de idiomas. Es falla grave.
                    bt = pg.evaluate("""()=>{const f=document.getElementById('cnFab'),m=document.getElementById('cnMenu');
                        if(!f||!m)return {abre:false,temas:0,buscador:false,voz:false,idiomas:false,falta:'sin botón Índice'};
                        window.scrollTo(0,0);f.click();const abre=!m.hidden,temas=document.querySelectorAll('#cnIdx li').length;
                        const x=m.querySelector('[data-cerrar]');if(abre&&x)x.click();
                        let buscador=false;try{buscador=typeof window.__cnBuscar==='function'&&window.__cnBuscar('Chile')>0}catch(e){}
                        return {abre,temas,buscador,voz:!!document.getElementById('cnVozPlay'),idiomas:!!document.getElementById('cnLangsBtn')}}""")
                    inf.ok(f"Edición {fecha}: el Índice abre con sus temas y el buscador responde",
                           bt["abre"] and bt["temas"] >= 10 and bt["buscador"],
                           f"Índice {'abre' if bt['abre'] else 'NO ABRE'} · {bt['temas']} temas · buscador {'sí' if bt['buscador'] else 'NO'}")
                    inf.ok(f"Edición {fecha}: botones de Escuchar y de idiomas", bt["voz"] and bt["idiomas"],
                           f"Escuchar {'sí' if bt['voz'] else 'NO'} · idiomas {'sí' if bt['idiomas'] else 'NO'}")
                    # 19-11-2026 (Germán, captura: «falta el gráfico de Golf»): el gráfico estaba DIBUJADO pero vacío (todos en E, torneo sin
                    # empezar) y esta revisión solo miraba que hubiera dibujo. Ahora mira los DATOS de cada gráfico (graficos_vacios.py).
                    try:
                        from graficos_vacios import JS as JS_DATOS, MOTIVO as MOTIVO_DATOS
                        malos = [x for x in pg.evaluate(JS_DATOS) if x.get("estado") in MOTIVO_DATOS]
                        inf.ok(f"Edición {fecha}: gráficos con datos (ninguno vacío ni todo en cero; golf con torneo terminado)", not malos,
                               "; ".join(f"{x['id']} ({x.get('titulo') or x.get('seccion')}): {MOTIVO_DATOS[x['estado']]}" for x in malos[:4]))
                    except Exception as ex:   # noqa: BLE001
                        inf.ok(f"Edición {fecha}: revisión de los datos de los gráficos", False, f"{type(ex).__name__}: {str(ex)[:160]}", grave=False)
                inf.ok(f"{que}: sin errores de JavaScript", not errores, "; ".join(errores[:3]))
                pg.close()
        except Exception as ex:   # noqa: BLE001 — una falla del navegador de prueba no es una falla del sitio
            inf.ok("Revisión en el navegador", False, f"{type(ex).__name__}: {str(ex)[:160]}", grave=False)
        finally:
            if b:
                b.close()


# ---------------------------------------------------------------- que nunca falte nada (15-11-2026)
# Germán: «en la publicación de hoy faltó el gráfico» (Crecimiento anual del PIB) y «este tipo de detalles son importantísimos de verificar
# en los LOOP y la auditoría, para que nunca falte nada de los contenidos». Misma regla que el control de calidad de la Skill
# (scripts/inventario.py): un gráfico fijo o una sección que salió en la edición anterior y hoy no está es GRAVE. No cuentan los gráficos
# numerados (gLey31, gTab9: cambian con las noticias), el mapa de sismos cuando la edición dice que no hubo, ni los del Congreso de una
# cámara al empezar un mes (el mes nuevo parte vacío).
_LEYES = re.compile(r"^gLeyes(?:Ap|Re)_[cs]$")


def inventario_html(h):
    """HTML de la edición completa → {"graficos": {id: nombre}, "secciones": [títulos], "sin_sismos": bool, "cifras_cortas": set}."""
    cortas = set()   # regla 277: secciones con menos de 2 cifras en D.cifras (el gráfico se omite a propósito: no es una falta)
    i = (h or "").find('"cifras":{')
    if i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(h[i + 9:])
            cortas = {k for k, v in obj.items() if isinstance(v, list) and len(v) < 2}
            cortas.add("*")   # regla 541: con D.cifras leído, una sección que no aparece en él trae 0 cifras (también es «corta»)
            cortas |= {"+" + k for k, v in obj.items() if isinstance(v, list) and len(v) >= 2}
        except ValueError:
            pass
    h = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<template\b.*?</template>", " ", h or "", flags=re.S | re.I)
    graficos = {}
    for m in re.finditer(r'<div\s+class="chart[^"]*"([^>]*)>', h):
        i = re.search(r'\bid="([^"]+)"', m.group(1))
        if not i or re.search(r"\d+$", i.group(1)):
            continue
        n = re.search(r'\baria-label="([^"]*)"', m.group(1))
        graficos[i.group(1)] = html.unescape(n.group(1)).strip() if n and n.group(1).strip() else i.group(1)
    # regla 576 (25-12-2026): el gráfico de resultados de un deporte (gFutbol, gTenis…, justo bajo su <h3>) se omite a propósito
    # el día que no hubo partidos (Nochebuena). Se anota qué deporte lo trae (dep_graf) y qué deportes salen hoy sin marcador (dep_sin_marcador).
    dep_graf, dep_sin = {}, set()
    for m in re.finditer(r'<div class="dep" id="(dep-[^"]+)">', h):
        j = h.find('<div class="dep" ', m.end())
        blk = h[m.end(): j if j > 0 else len(h)]
        g = re.match(r'\s*<h3>[^<]*</h3>\s*<div class="chart[^"]*"[^>]*\bid="([^"]+)"', blk)
        if g:
            dep_graf[g.group(1)] = m.group(1)
        if "Marcador" not in blk:
            dep_sin.add(m.group(1))
    secciones = [t for t in (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
                             for x in re.findall(r"<h2\b[^>]*>(.*?)</h2>", h, flags=re.S | re.I)) if t]
    return {"graficos": graficos, "secciones": secciones, "sin_sismos": "No hubo sismos registrados" in h, "cifras_cortas": cortas,
            "dep_graf": dep_graf, "dep_sin_marcador": dep_sin}


def _sin_numero(t):
    return re.sub(r"^\s*\d+\s*[.)]\s*", "", str(t or "")).strip().lower()


def _cifra_corta(k, cortas):
    """Regla 277 + 541: el gráfico «Cifras de la sección» se omite a propósito con menos de 2 cifras, y también cuando la
    sección no trae ninguna (no aparece en D.cifras, como Economía el 23-12-2026)."""
    return k in cortas or ("*" in cortas and "+" + k not in cortas)


def faltantes_edicion(hoy, previa, fecha_hoy, fecha_previa):
    """Inventarios de dos ediciones → lista de lo que falta hoy (vacía si no falta nada)."""
    faltan = []
    for gid, nombre in sorted(previa["graficos"].items()):
        if gid in hoy["graficos"] or (gid == "gSismos" and hoy["sin_sismos"]) or gid.startswith("gCif_") and _cifra_corta(gid[5:], hoy.get("cifras_cortas", ())) or (_LEYES.match(gid) and fecha_hoy[:7] != fecha_previa[:7]) \
                or previa.get("dep_graf", {}).get(gid) in hoy.get("dep_sin_marcador", ()):
            continue
        faltan.append(f"gráfico «{nombre}» ({gid})")
    hs = {_sin_numero(t) for t in hoy["secciones"]}
    faltan += [f"sección «{t}»" for t in previa["secciones"] if _sin_numero(t) not in hs]
    return faltan


# 15-11-2026 · el sitio corrige al vuelo 5 puntos del script de la edición para que cargue más rápido (sitio/worker.src.js, PARCHES_APP).
# Si la Skill cambia ese código, el sitio no toca nada y la edición sigue igual, pero más lenta: es un AVISO para actualizar los parches.
MARCAS_RAPIDEZ = {
    "altos del Congreso en tanda": "(window.__cnDiferir?__cnDiferir(el,'height',h+'px')",
    "mínimos de los gráficos en tanda": "(window.__cnAlto?__cnAlto(el,min)",
    "altos de los consolidados en tanda": "__cnDiferir(el,'height',Math.max(140,34*lista.length+40)+'px')",
    "gráficos del Congreso al abrir": "if(window.__cnLeyEspera&&__cnLeyEspera(el,l,li))return;",
    "pestañas tras medir": "new ResizeObserver(upd).observe(g);else upd();",
}


def rapidez_faltante(html):
    """Nombres de las correcciones de rapidez que no se aplicaron a la edición servida (vacío si están todas)."""
    if "const D=" not in html:
        return []
    return [n for n, m in MARCAS_RAPIDEZ.items() if m not in html]


MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _num_cl(t):
    return float(str(t).replace("\u2212", "-").replace("\u00a0", "").replace(" ", "").replace(".", "").replace(",", ".").replace("%", "").replace("+", ""))


def imacec_en_edicion(html_ed, csv_txt):
    """24-11-2026 (Germán: «debes actualizar todo permanentemente y para eso debes monitorear cada contenido»): el Imacec que muestra
    la edición (Crecimiento de Chile y la sección 9) contra la serie oficial del Banco Central (datos/imacec.csv). → lista de problemas."""
    serie = {}
    for ln in (csv_txt or "").split():
        k, _, v = ln.partition(",")
        try:
            serie[k] = float(v)
        except ValueError:
            pass
    mal = []
    m = re.search(r'Último IMACEC \((\w+) (\d{4})\)</span><span class="kv">([^<]+)</span>', html_ed or "")
    if m and m.group(1).lower() in MESES_ES:
        mes = f"{m.group(2)}-{MESES_ES.index(m.group(1).lower()) + 1:02d}"
        v = _num_cl(m.group(3))
        if mes in serie and abs(v - serie[mes]) > 0.05:
            mal.append(f"Crecimiento de Chile dice {m.group(3).strip()} para {m.group(1)} {m.group(2)} y el Banco Central {str(serie[mes]).replace('.', ',')} %")
        if serie and mes < max(serie):
            mal.append(f"Crecimiento de Chile llega a {m.group(1)} {m.group(2)} y el Banco Central ya publicó {max(serie)}")
    m = re.search(r'IMACEC \(último\)</span><span class="kv">([^<]+)</span><span class="kf">\d{2}-(\d{2})-(\d{4})', html_ed or "")
    if m:
        mes, v = f"{m.group(3)}-{m.group(2)}", _num_cl(m.group(1))
        if mes in serie and abs(v - serie[mes]) > 0.05:
            mal.append(f"Indicadores económicos dice {m.group(1).strip()} para {mes} y el Banco Central {str(serie[mes]).replace('.', ',')} %")
        if serie and mes < max(serie):
            mal.append(f"Indicadores económicos llega a {mes} y el Banco Central ya publicó {max(serie)}")
    return mal


def revisar_contenido(inf, fecha):
    """La edición más nueva contra la anterior publicada (hasta 6 días atrás), tal como las sirve el sitio."""
    if not fecha:
        return
    try:
        r = pedir(f"{SITIO}/edicion/{fecha}")
        if r.status_code == 200:
            falta = rapidez_faltante(r.text)
            inf.ok(f"Edición {fecha}: el sitio aplica sus 5 correcciones de rapidez", not falta,
                   "la Skill cambió ese código; la edición se ve igual pero carga más lenta. Falta: " + ", ".join(falta), grave=False)
        if r.status_code == 200 and fecha >= ahora().date().isoformat():   # las ediciones pasadas quedan como salieron
            try:
                csv = open(os.path.join(RAIZ, "datos", "imacec.csv"), encoding="utf-8").read()
                mal = imacec_en_edicion(r.text, csv)
                inf.ok(f"Edición {fecha}: Imacec igual al del Banco Central (con sus revisiones)", not mal, "; ".join(mal))
            except OSError:
                pass
        if r.status_code == 200 and fecha >= ahora().date().isoformat():   # regla 145 (04-12-2026): faltó «Aire en Santiago» y nadie lo vio
            try:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import ajustes_dia as _AD
                f60 = _AD.kpis60_faltantes(r.text)
                inf.ok(f"Edición {fecha}: «Hoy en 60 segundos» con sus {len(_AD.OBLIGATORIOS_60)} tarjetas y el aire de cada ciudad", not f60, "; ".join(f60))
            except Exception as ex:   # noqa: BLE001
                inf.ok(f"Edición {fecha}: «Hoy en 60 segundos» completo", False, f"no se pudo revisar ({type(ex).__name__})", grave=False)
        hoy = inventario_html(r.text) if r.status_code == 200 else None
        if not hoy or len(hoy["graficos"]) < 10:
            return   # sin la edición completa no se compara (eso ya lo dice la revisión «se sirve la edición completa»)
        f0 = dt.date.fromisoformat(fecha)
        for k in range(1, 7):
            fp = (f0 - dt.timedelta(days=k)).isoformat()
            rp = pedir(f"{SITIO}/edicion/{fp}", allow_redirects=False)
            previa = inventario_html(rp.text) if rp.status_code == 200 else None
            if previa and len(previa["graficos"]) >= 10:
                faltan = faltantes_edicion(hoy, previa, fecha, fp)
                inf.ok(f"Edición {fecha}: no falta nada de lo que salió el {fp}", not faltan,
                       f"falta(n) {len(faltan)}: " + "; ".join(faltan[:8]))
                return
    except (requests.RequestException, ValueError) as ex:
        inf.ok(f"Edición {fecha}: comparación con la edición anterior", False, type(ex).__name__, grave=False)


def _hora(x):
    try:
        t = dt.datetime.fromisoformat(str(x))
        return t if t.tzinfo else t.replace(tzinfo=TZ)
    except (TypeError, ValueError):
        return None


def revisar_datos(inf, reparar):
    t = ahora()
    try:
        est = json.load(open(os.path.join(RAIZ, "datos", "estado.json"), encoding="utf-8"))
        horas = [_hora(v.get("hora")) for v in (est.get("fuentes") or {}).values() if isinstance(v, dict)]
        ult = max([h for h in horas if h] or [None], key=lambda h: h or dt.datetime.min.replace(tzinfo=TZ))
        # auditoría del 15-11: la bajada corre de madrugada (hasta ~08:20); a las 16:23 eso NO es «viejo». Viejo = sin corrida de hoy,
        # o pasadas las 09:00 sin una corrida de las 05:00 en adelante.
        u = ult.astimezone(TZ) if ult else None
        viejo = u is None or u.date() < t.date() or (t.hour >= 9 and u.hour < 5)
        if not inf.ok("Datos del día al día (bajada de GitHub)", not viejo or t.hour < 6,
                      f"última bajada {ult.isoformat(timespec='minutes') if ult else 'desconocida'}"):
            if reparar:
                r = gh("POST", "/actions/workflows/cofrade-datos.yml/dispatches", json={"ref": "main"})
                inf.bajada_pedida = True
                inf.reparar("Volver a bajar los datos del día", r is not None and r.status_code == 204, f"HTTP {getattr(r, 'status_code', 'sin token')}")
    except (OSError, ValueError) as ex:
        inf.ok("Datos del día al día (bajada de GitHub)", False, type(ex).__name__)
    try:
        pu = json.load(open(os.path.join(RAIZ, "datos", "pulso.json"), encoding="utf-8"))
        g = _hora(pu.get("generado"))
        viejo = g is None or (t - g).total_seconds() > 3 * 3600
        al_dia = inf.ok("«En vivo» de la portada al día (Pulso)", not viejo or not (8 <= t.hour <= 23), f"generado {pu.get('generado')}")
        faltan = faltan_en_pulso(pu)
        completo = inf.ok("«En vivo» con todos los indicadores (Pulso)", not faltan, "faltan: " + ", ".join(faltan))
        if not (al_dia and completo):
            if reparar:
                r = gh("POST", "/actions/workflows/pulso.yml/dispatches", json={"ref": "main"})
                inf.reparar("Volver a generar el Pulso", r is not None and r.status_code == 204, f"HTTP {getattr(r, 'status_code', 'sin token')}")
    except (OSError, ValueError) as ex:
        inf.ok("«En vivo» de la portada al día (Pulso)", False, type(ex).__name__)


# 24-11-2026 (Germán: «hay un gráfico que detecté que no se actualizó el último mes (esto es gravisimo, porque debes actualizar todo
# permanentemente y para eso debes monitorear cada contenido)»). Cada archivo de datos que alimenta la edición y el sitio, con la fecha
# que trae adentro y cuánto puede tener: si uno se quedó atrás, el vigía lo dice (y vuelve a bajar los datos una vez).
# (archivo, campo con la fecha, días que puede tener, grave)
VIGENCIA = [("historia.json", "fecha", 0, True), ("tasas-bcch.json", "fecha", 0, True), ("mercados.json", "fecha", 0, True),
            ("marejadas.json", "fecha", 0, True), ("aire.json", "fecha", 0, True), ("proyecciones-chile.json", "generado", 0, True),
            ("titulares.json", "generado", 0, True), ("golf.json", "generado", 0, True), ("oleaje.json", "generado", 0, True),
            ("conflictos-radar.json", "generado", 0, True), ("eventos-emprendimiento.json", "generado", 0, True),
            ("liga-primera.json", "tabla_fecha", 14, True), ("senado-votaciones.json", "actualizado", 14, False)]
FERIADOS_DIA1 = {(1, 1), (5, 1), (11, 1)}   # feriados que caen el día 1 (el Banco Central publica el primer día hábil del mes)


def publicacion_imacec(anio, mes):
    """El Banco Central publica el Imacec del mes M el primer día hábil del mes M+2 (calendario estadístico)."""
    m, a = mes + 2, anio
    if m > 12:
        m, a = m - 12, a + 1
    d = dt.date(a, m, 1)
    while d.weekday() >= 5 or (d.month, d.day) in FERIADOS_DIA1:
        d += dt.timedelta(days=1)
    return d


def imacec_esperado(hoy):
    """Último mes del Imacec que ya debería estar publicado hoy (pasadas las 10:00, por si el robot corrió antes de la publicación)."""
    a, m = hoy.year, hoy.month
    for _ in range(4):
        m -= 1
        if m == 0:
            a, m = a - 1, 12
        if publicacion_imacec(a, m) < hoy:
            return f"{a}-{m:02d}"
    return None


def receso_liga(d, f, hoy):
    """Regla 722 (31-12-2026): tabla completa de la Liga de Primera con fecha de nov o dic = receso hasta el 1 de febrero."""
    tabla = d.get("tabla") or []
    try:
        completa = len(tabla) >= 2 and all(int(x.get("pj") or 0) == 2 * (len(tabla) - 1) for x in tabla)
    except (ValueError, TypeError, AttributeError):
        return False
    return completa and f.month in (11, 12) and hoy < dt.date(f.year + 1, 2, 1)


def revisar_vigencia(inf, reparar):
    t = ahora()
    hoy = t.date()
    viejos = []
    for nombre, campo, dias, grave in VIGENCIA:
        try:
            d = json.load(open(os.path.join(RAIZ, "datos", nombre), encoding="utf-8"))
            f = dt.date.fromisoformat(str(d.get(campo) or "")[:10])
        except (OSError, ValueError, TypeError):
            inf.ok(f"Datos al día: {nombre}", False, "no se pudo leer su fecha", grave=grave)
            continue
        limite = hoy - dt.timedelta(days=dias + (1 if t.hour < 9 else 0))
        if nombre == "liga-primera.json" and f < limite and receso_liga(d, f, hoy):   # regla 722: tabla final en el receso
            inf.ok(f"Datos al día: {nombre}", True, f"receso del fútbol: tabla final del {f.isoformat()}", grave=grave)
            continue
        if not inf.ok(f"Datos al día: {nombre}", f >= limite, f"{campo} = {f.isoformat()} (máximo {dias} días)", grave=grave) and grave:
            viejos.append(nombre)
    # 25-11-2026 (Germán: el Auditor «debe también actualizar los vuelos aéreos (Salidas y Llegadas) colocando el status actualizado de
    # cada vuelo y el horario confirmado»): el pulso los relee cada 2 horas; de 09:00 a 23:59 no pueden tener más de 5 horas.
    # Regla 511 (22-12-2026): ahora vuelos-vivo.yml los relee cada hora, día y noche: nunca más de 3 horas (si no, se relanza ese flujo).
    if True:
        try:
            vv = json.load(open(os.path.join(RAIZ, "datos", "vuelos-vivo.json"), encoding="utf-8"))
            g = dt.datetime.fromisoformat(vv["generado"])
            horas = (t - g).total_seconds() / 3600
            # Regla 668 (28-12-2026): «al día» no basta; el estado debe ser una palabra de estado («In Air», «Landed»), no un tiempo
            # («2 minutes»). Del 20 al 28-12 los vuelos se renovaban cada hora con el tiempo como estado y la página no podía aplicarlo.
            ests = [str(x.get("e") or "") for a in (vv.get("aeropuertos") or {}).values() if isinstance(a, dict)
                    for tb in a.values() if isinstance(tb, dict) for x in tb.values() if isinstance(x, dict)]
            buenos = sum(1 for e in ests if e and not e.strip()[:1].isdigit())
            calidad = buenos / len(ests) if ests else 0.0
            inf.ok("Vuelos con estado reconocible (no un tiempo)", calidad >= 0.8, f"{buenos} de {len(ests)} con estado válido (mínimo 80 %)")
            # Regla 713 (30-12-2026): ahora se releen cada media hora; más de 1,5 horas sin renovar ya es una falla.
            if not inf.ok("Vuelos con estado y hora confirmada al día", horas <= 1.5 and calidad >= 0.8,
                          f"actualizados hace {horas:.1f} h (máximo 1,5)") and reparar:
                r = gh("POST", "/actions/workflows/vuelos-vivo.yml/dispatches", json={"ref": "main"})
                inf.reparar("Volver a leer los vuelos (Vuelos en vivo)", r is not None and r.status_code == 204, f"HTTP {getattr(r, 'status_code', 'sin token')}")
        except (OSError, ValueError, KeyError, TypeError) as ex:
            inf.ok("Vuelos con estado y hora confirmada al día", False, f"sin datos/vuelos-vivo.json ({type(ex).__name__})")
    try:   # el último mes del Imacec publicado por el Banco Central tiene que estar
        meses = [ln.split(",")[0] for ln in open(os.path.join(RAIZ, "datos", "imacec.csv"), encoding="utf-8").read().split()]
        esp = imacec_esperado(hoy)
        if esp and esp[:4] == str(hoy.year):
            if not inf.ok("Imacec con el último mes publicado", bool(meses) and max(meses) >= esp,
                          f"el archivo llega a {max(meses) if meses else 'nada'}; el Banco Central ya publicó {esp}"):
                viejos.append("imacec.csv")
        est = json.load(open(os.path.join(RAIZ, "datos", "estado.json"), encoding="utf-8"))
        fu = ((est.get("fuentes") or est).get("imacec_fuente") or {}).get("fuente", "")
        inf.ok("Imacec desde el Banco Central (con sus revisiones)", "Base de Datos" in fu, f"fuente: {fu or 'desconocida'}", grave=False)
    except (OSError, ValueError) as ex:
        inf.ok("Imacec con el último mes publicado", False, type(ex).__name__)
    # 25-11-2026 (Germán: «Diariamente debes ir agregando nuevas actividades que estén activas o próximas a iniciarse, por ejemplo, falta
    # incluir la Exponaval»). Ferias y eventos: la agenda debe crecer cada día y no puede quedar ningún recurrente sin investigar.
    try:
        base = json.load(open(os.path.join(RAIZ, "herramientas", "eventos-base.json"), encoding="utf-8"))
        ult = max([dt.date.fromisoformat(e["agregado"]) for e in base.get("eventos", []) if e.get("agregado")] or [dt.date(2000, 1, 1)])
        inf.ok("Ferias y eventos: fichas nuevas al día", (hoy - ult).days <= 1, f"última ficha nueva {ult.isoformat()} (máximo 1 día)", grave=False)
        ev = json.load(open(os.path.join(RAIZ, "datos", "eventos-emprendimiento.json"), encoding="utf-8"))
        pi = ev.get("por_investigar") or []
        inf.ok("Ferias y eventos recurrentes investigados", not pi, f"{len(pi)} por investigar: " + ", ".join(r["nombre"] for r in pi)[:220], grave=False)
    except (OSError, ValueError, KeyError) as ex:
        inf.ok("Ferias y eventos: fichas nuevas al día", False, type(ex).__name__, grave=False)
    if viejos and reparar and not getattr(inf, "bajada_pedida", False):
        r = gh("POST", "/actions/workflows/cofrade-datos.yml/dispatches", json={"ref": "main"})
        inf.bajada_pedida = True
        inf.reparar("Volver a bajar los datos atrasados (" + ", ".join(viejos)[:200] + ")", r is not None and r.status_code == 204,
                    f"HTTP {getattr(r, 'status_code', 'sin token')}")


def revisar_corridas(inf, reparar):
    """Corridas de GitHub fallidas en las últimas 24 h: se vuelve a correr UNA vez cada una (solo sus trabajos fallidos)."""
    r = gh("GET", "/actions/runs?per_page=40")
    if r is None or r.status_code != 200:
        inf.ok("Corridas de GitHub revisadas", False, "sin acceso a la API de GitHub", grave=False)
        return
    desde = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
    fallidas, ultima = [], {}
    corridas = sorted(r.json().get("workflow_runs") or [], key=lambda w: w["created_at"], reverse=True)
    for w in corridas:   # la corrida terminada más reciente de cada flujo
        if w.get("status") == "completed":
            ultima.setdefault(w.get("name"), w.get("conclusion"))
    for w in corridas:
        creada = dt.datetime.fromisoformat(w["created_at"].replace("Z", "+00:00"))
        # 02-12-2026: no cuenta una falla ya superada por una corrida exitosa posterior, ni el flujo de trabajo del tráiler (no es el diario)
        if (creada >= desde and w.get("conclusion") == "failure" and w.get("name") not in ("Vigía del sitio", "trailer")
                and ultima.get(w.get("name")) == "failure"):
            fallidas.append(w)
    vistas = set()
    for w in fallidas:
        if w["name"] in vistas:
            continue
        vistas.add(w["name"])
        inf.ok(f"Corrida «{w['name']}» sin fallas", False, f"falló el {w['created_at']}", grave=False)
        if reparar and int(w.get("run_attempt") or 1) < 2:
            x = gh("POST", f"/actions/runs/{w['id']}/rerun-failed-jobs")
            inf.reparar(f"Volver a correr «{w['name']}»", x is not None and x.status_code in (201, 204), f"HTTP {getattr(x, 'status_code', '?')}")
    if not fallidas:
        inf.ok("Corridas de GitHub de las últimas 24 h sin fallas", True)


def graves_previos(ruta):
    """Fallas graves del informe anterior y su hora: con 8 vueltas al día, para no repetir el mismo aviso en cada vuelta."""
    try:
        p = json.load(open(ruta, encoding="utf-8"))
        return {x["nombre"] for x in p.get("revisiones") or [] if not x.get("ok") and x.get("grave")}, _hora(p.get("generado"))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None, None


def avisar(inf, previos=(None, None)):
    """Un aviso (issue) abierto mientras haya fallas graves; se cierra solo cuando todo vuelve a estar bien.
    15-11-2026 (vigía cada 3 horas): cada comentario le llega a Germán como correo de GitHub. Con las mismas fallas que la vuelta
    anterior no se comenta de nuevo, salvo un recordatorio al día (la primera vuelta desde las 09:00)."""
    r = gh("GET", "/issues?state=open&labels=vigia&per_page=5")
    abiertos = r.json() if r is not None and r.status_code == 200 else []
    if inf.graves:
        cuerpo = ("El vigía de las " + ahora().strftime("%H:%M del %d-%m-%Y") + " encontró:\n\n"
                  + "\n".join(f"- {g['nombre']}: {g['detalle']}" for g in inf.graves)
                  + ("\n\nReparaciones intentadas:\n" + "\n".join(f"- {x['que']}: {'hecho' if x['hecho'] else 'no se pudo'}" for x in inf.reparaciones)
                     if inf.reparaciones else "")
                  + "\n\nEl auditor de Claude lee este informe (datos/salud-sitio.json) y sigue con la reparación.")
        if abiertos:
            antes, cuando = previos
            t = ahora()
            recordatorio = t.hour >= 9 and (cuando is None or cuando.astimezone(TZ) < t.replace(hour=9, minute=0, second=0, microsecond=0))
            if antes == {g["nombre"] for g in inf.graves} and not recordatorio:
                print("Aviso abierto con las mismas fallas de la vuelta anterior: no se repite el comentario")
            else:
                gh("POST", f"/issues/{abiertos[0]['number']}/comments", json={"body": cuerpo})
        else:
            gh("POST", "/issues", json={"title": "Vigía de Cofrade News: algo necesita atención", "body": cuerpo, "labels": ["vigia"]})
    else:
        for x in abiertos:
            gh("POST", f"/issues/{x['number']}/comments", json={"body": "Todo volvió a estar bien (vigía de las " + ahora().strftime("%H:%M del %d-%m") + ")."})
            gh("PATCH", f"/issues/{x['number']}", json={"state": "closed"})


def senado_sala_al_dia(d, t=None):
    """26-11-2026 (Germán: «Puedes verificar si el Senado ha tenido más de una votación en el mes de Noviembre?»; la edición decía
    «Senado 1»): el sitio lee las decisiones de Sala de tramitacion.senado.cl cada 6 horas. → (ok, detalle)."""
    t = t or ahora()
    est = (d or {}).get("estado") or {}
    if not est:
        return False, "el sitio todavía no ha leído la fuente del Senado"
    try:
        h = dt.datetime.fromisoformat(str(est.get("hora")).replace("Z", "+00:00"))
    except ValueError:
        return False, "fecha de lectura ilegible"
    horas = (t - h).total_seconds() / 3600
    if not est.get("ok"):
        return False, f"la última lectura falló: {est.get('motivo') or 'sin detalle'}"
    if horas > 12:
        return False, f"última lectura hace {horas:.0f} h (máximo 12)"
    mes = t.date().isoformat()[:7]
    n = sum(1 for f in (d.get("filas") or []) if str(f.get("fecha", "")).startswith(mes))
    return True, f"leída hace {horas:.1f} h · {n} movimientos de Sala este mes"


def revisar_senado_sala(inf):
    try:
        r = pedir(f"{SITIO}/senado-sala.json")
        d = r.json() if r.status_code == 200 else {}
    except Exception as ex:   # noqa: BLE001
        d = {"estado": {"ok": False, "hora": ahora().isoformat(), "motivo": type(ex).__name__}}
    ok, det = senado_sala_al_dia(d)
    if not ok:
        # 02-12-2026: desde el 30-11 tramitacion.senado.cl responde 403 al sitio (Cloudflare), pero el robot de GitHub sí lo lee
        # (datos/senado-mes.json). No se esquiva el bloqueo: si el robot está al día, el diario tiene la fuente oficial.
        ok_r, det_r = senado_robot_al_dia()
        if ok_r:
            inf.ok("Senado: decisiones de Sala del mes desde la fuente oficial", True, f"{det_r} · el sitio no pudo leerla ({det})")
            return
    inf.ok("Senado: decisiones de Sala del mes desde la fuente oficial", ok, det)


def senado_robot_al_dia(t=None, ruta=None):
    """→ (ok, detalle): datos/senado-mes.json del robot (corre cada mañana) leído hace 26 h o menos."""
    t = t or ahora()
    ruta = ruta or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos", "senado-mes.json")
    try:
        d = json.load(open(ruta, encoding="utf-8"))
        g = dt.datetime.fromisoformat(str(d.get("generado")))
        if g.tzinfo is None:
            g = g.replace(tzinfo=dt.timezone(dt.timedelta(hours=-3)))
    except Exception:   # noqa: BLE001
        return False, "sin copia del robot"
    horas = (t - g).total_seconds() / 3600
    return (horas <= 26, f"el robot la leyó hace {horas:.0f} h")


# ---------------------------------------------------------------- regla 134 · etiquetas de ferias y eventos con la fecha REAL de hoy
# 02-12-2026 (Germán, 15:53: «Corregir este error gravísimo!!!!.... No coinciden las etiquetas en relación a las fechas de los eventos o
# ferias»; 15:54: «Nuevamente está fallando por lo visto las auditorias y el centinela!!!..... No están revisando todo detalladamente»).
# Ningún guardián comparaba lo que VE el lector con la fecha de hoy: la edición del 01-12 abierta el 02-12 decía «Comienza hoy» en
# Exponaval (empezó ayer), «Mañana» en FIIEM (empieza hoy) y «Último día» en un evento ya terminado. Aquí se recalcula cada tarjeta
# con la misma regla del sitio (eventos_empr.js · evEstado) y la fecha de Chile, en la edición de hoy y en la anterior.
_EV_MS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def ev_estado(tipo, ini, fin, mes, hoy):
    """Etiqueta en castellano y si se destaca. Igual a evEstado del sitio (lo prueba pruebas.py con 400 casos)."""
    d0 = dt.date.fromisoformat(hoy)
    a = dt.date.fromisoformat(ini) if ini else None
    b = dt.date.fromisoformat(fin) if fin else None
    dias = (a - d0).days if a else None
    fn = (b - d0).days if b else None
    corta = lambda x: f"{int(x[8:10])} {_EV_MS[int(x[5:7]) - 1]}"
    if tipo == "concurso":
        if dias is not None and dias > 0:
            return f"Abre el {corta(ini)}", False
        if fn is None:
            return "Revisa el cierre en la fuente", False
        if fn == 0:
            return "Cierra hoy", False
        if fn <= 7:
            return f"Cierra en {fn} día{'s' if fn > 1 else ''}", False
        return f"Postula hasta el {corta(fin)}", False
    if mes:
        return "Próximamente", False
    if dias == 0:
        return "Comienza hoy", True
    if dias is not None and dias < 0 and fn == 0:
        return "Último día", True
    if dias is not None and dias <= 0 and (dias == 0 if fn is None else fn >= 0):
        return "En curso", True
    if dias == 1:
        return "Mañana", False
    if dias is not None and dias <= 14:
        return f"En {dias} días", False
    return "Próximamente", False


def etiquetas_eventos(html, hoy):
    """→ lista de errores (tarjeta · muestra · debía) en el bloque en castellano tal como lo sirve el sitio."""
    i = html.find('<div class="ev-l" lang="es">')
    if i < 0:
        return []
    j = html.find('<div class="ev-l" lang="en">', i)
    malos = []
    for m in re.finditer(r'<article class="ev-card( ev-destacado)?" data-tipo="(\w+)" data-ini="([\d-]*)" data-fin="([\d-]*)" data-fe="([\d-]*)"( data-mes)?'
                         r'[^>]*>.*?<span class="ev-est [^"]*">([^<]*)</span>.*?<h4 class="ev-tit">([^<]*)</h4>', html[i:j if j > 0 else None], re.S):
        dest, tipo, ini, fin, fe, mes, vista, nombre = m.groups()
        if fe and fe < hoy:
            malos.append(f"{nombre}: ya terminó ({fe}) y se sigue mostrando")
            continue
        debe, destacar = ev_estado(tipo, ini, fin, bool(mes), hoy)
        if vista != debe or bool(dest) != destacar:
            malos.append(f"{nombre}: dice «{vista}»{' destacado' if dest else ''}, debía «{debe}»{' destacado' if destacar else ''}")
    return malos


def revisar_eventos(inf, fecha):
    if not fecha:
        return
    hoy = ahora().date().isoformat()
    f0 = dt.date.fromisoformat(fecha)
    for f in (fecha, (f0 - dt.timedelta(days=1)).isoformat()):
        try:
            r = pedir(f"{SITIO}/edicion/{f}", allow_redirects=False)
        except requests.RequestException as ex:
            inf.ok(f"Edición {f}: etiquetas de ferias y eventos", False, type(ex).__name__, grave=False)
            continue
        if r.status_code != 200 or 'class="ev-card' not in r.text:
            continue
        malos = etiquetas_eventos(r.text, hoy)
        inf.ok(f"Edición {f}: etiquetas de ferias y eventos según la fecha de hoy ({hoy})", not malos,
               f"{len(malos)} mal: " + "; ".join(malos[:6]))


def precios_coherentes(html_aus, html_ed):
    """Regla 242: el precio del aviso propio del carrusel de la edición debe ser el mismo del plan «Aviso en carrusel» de /auspicia.
    Devuelve (precio en /auspicia, precios en la edición) o None si no se pudo leer /auspicia."""
    m = re.search(r"Aviso en carrusel.{0,600}?UF\s*(?:<[^>]+>\s*)*([\d]+(?:,\d+)?)", html_aus, flags=re.S)
    if not m:
        return None
    return m.group(1), sorted(set(re.findall(r'<span class="pp-c">UF ([\d,]+)</span>', html_ed or "")))


def revisar_precios(inf, fecha):
    if not fecha:
        return
    try:
        a = pedir(f"{SITIO}/auspicia"); e = pedir(f"{SITIO}/edicion/{fecha}", allow_redirects=False)
    except requests.RequestException as ex:
        inf.ok("Precio del aviso en carrusel: edición = /auspicia", False, type(ex).__name__, grave=False)
        return
    r = precios_coherentes(a.text, e.text if e.status_code == 200 else "")
    if r is None:
        inf.ok("Precio del aviso en carrusel: edición = /auspicia", False, "no pude leer el precio en /auspicia", grave=False)
        return
    bien = not r[1] or r[1] == [r[0]]
    inf.ok(f"Precio del aviso en carrusel: edición = /auspicia (UF {r[0]})", bien, f"la edición dice UF {', '.join(r[1])}")


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--sin-navegador", action="store_true")
    a.add_argument("--sin-reparar", action="store_true")
    a.add_argument("--salida", default=os.path.join(RAIZ, "datos", "salud-sitio.json"))
    a = a.parse_args(argv)
    inf = Informe()
    previos = graves_previos(a.salida)   # el informe de la vuelta anterior, antes de reemplazarlo
    fecha = revisar_sitio(inf)
    if not a.sin_navegador:
        revisar_navegador(inf, fecha)
    revisar_contenido(inf, fecha)
    revisar_eventos(inf, fecha)   # 02-12-2026 (regla 134)
    revisar_precios(inf, fecha)   # 11-12-2026 (regla 242)
    revisar_senado_sala(inf)   # 26-11-2026
    revisar_datos(inf, not a.sin_reparar)
    revisar_vigencia(inf, not a.sin_reparar)   # 24-11-2026: cada archivo de datos con su fecha
    revisar_corridas(inf, not a.sin_reparar)
    salida = {"generado": ahora().isoformat(timespec="seconds"), "ok": not inf.graves, "graves": len(inf.graves),
              "revisiones": inf.revisiones, "reparaciones": inf.reparaciones}
    os.makedirs(os.path.dirname(a.salida), exist_ok=True)
    json.dump(salida, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not a.sin_reparar:
        avisar(inf, previos)
    print(f"\n{'TODO BIEN' if not inf.graves else str(len(inf.graves)) + ' FALLA(S) GRAVE(S)'} · {len(inf.revisiones)} revisiones · "
          f"{len(inf.reparaciones)} reparaciones")
    return 0   # el vigía informa; nunca deja la corrida en rojo por una falla del sitio (eso lo dice el informe)


if __name__ == "__main__":
    sys.exit(main())
