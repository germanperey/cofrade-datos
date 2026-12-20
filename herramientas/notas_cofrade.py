#!/usr/bin/env python3
"""Enlace «Cofrade» y nota ampliada por noticia (regla 399, 17-12-2026).

Germán, 20:12: «en cada noticia, o al menos las principales, así como colocas la fuente de donde extrajiste la noticia, agregar ahí un
link para leer la noticia de Cofrade, pero más extendida… cuando se pincha… abrir recién una página nueva donde podemos poner una imagen
y un texto un poquito más extenso… Así mantenemos exactamente la misma estructura actual de todo el newsletter».

Cada mañana, después de la edición (workflow «Notas Cofrade»):
  1. Lee las noticias principales de Economía, Política, Emprendimiento y Tecnología de la edición publicada (las mismas que arman
     /noticia/AAAA-MM-DD/<slug> en el sitio, con el mismo slug).
  2. Lee el texto de cada fuente citada, solo si su robots.txt lo permite (nunca salta bloqueos ni muros de pago).
  3. Pide a la capa gratuita de Google (GEMINI_API_KEY) una nota de 3 a 5 párrafos con palabras propias, usando solo lo que dicen la
     edición y esas fuentes. Se rechaza si trae cifras que no están en ellas, si copia 9 palabras seguidas de una fuente o si toca
     crónica policial, Allende o Pinochet (reglas 169 y 174). Sin texto de la fuente no se escribe nota: la página muestra lo que ya hay.
  4. Dibuja una imagen propia de 1200 × 675 (la que Google Discover pide), con el título, la sección y la marca. No usa fotos ajenas.
  5. Deja datos/notas-cofrade/AAAA-MM-DD.json y las imágenes en /tmp/notas-img (el workflow las sube a la publicación notas-AAAA-MM).

  python3 herramientas/notas_cofrade.py [--fecha AAAA-MM-DD] [--sin-ia] [--html archivo]
"""
import datetime as dt
import html as H
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = ZoneInfo("America/Santiago")
CARPETA = os.path.join(RAIZ, "datos", "notas-cofrade")
IMGS = "/tmp/notas-img"
AGENTE = "CofradeNews/1.0 (+https://www.cofrad.es)"
SECC = {"economia": "Economía", "politica": "Política", "emprendimiento": "Emprendimiento", "tecnologia": "Tecnología",
        "conflictos": "Conflictos bélicos", "inmobiliario": "Inmobiliario"}   # regla 430: mismo orden que NT_SECC del sitio
VETO = re.compile(r"\b(asesinad|homicid|crimen|delincuen|carabiner|detenid|robo|asalt|balacer|baleado|disparo|narco|formalizad|"
                  r"prisi[oó]n preventiva|femicid|violaci|secuestr|allende|pinochet)", re.I)
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def des(t):
    t = re.sub(r"<[^>]+>", " ", str(t or ""))
    return re.sub(r"\s+", " ", H.unescape(t.replace("&nbsp;", " "))).strip()


def slug_de(t):
    """El mismo slug que ntSlug() en sitio/modulos/noticias_seo.js."""
    s = unicodedata.normalize("NFD", str(t or ""))
    s = "".join(c for c in s if not ("\u0300" <= c <= "\u036f")).lower().replace("%", "-por-ciento")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > 80:
        s = re.sub(r"-[^-]*$", "", s[:80])
    return s or "noticia"


def noticias(html, fecha):
    """Las mismas noticias, en el mismo orden y con el mismo slug, que ntLeerEdicion() del sitio."""
    out, usados = [], set()
    for sec in SECC:
        m = re.search(rf'<section[^>]*id="{sec}"[^>]*>', html)
        if not m:
            continue
        fin = html.find("<section", m.end())
        seg = html[m.start(): fin if fin > 0 else len(html)]
        sub, i = "", 0
        for x in re.finditer(r"<h3[^>]*>([\s\S]*?)</h3>|<ul class=\"notas\">([\s\S]*?)</ul>", seg):
            if x.group(1) is not None:
                h = des(x.group(1)).lower()
                sub = "Chile" if h == "chile" else "Mundo" if h in ("mundo", "world") else ""
                continue
            for y in re.finditer(r"<li[^>]*><strong>([\s\S]*?)</strong>\s*<span>([\s\S]*?)</span>\s*<em class=\"fuente\">([\s\S]*?)</em>", x.group(2)):
                titulo, texto = des(y.group(1)), des(y.group(2))
                anclas = re.findall(r"<a[^>]*href=\"(https?://[^\"]+)\"[^>]*>([\s\S]*?)</a>", y.group(3))
                if not titulo or not texto or not anclas:
                    continue
                base = slug_de(titulo)
                slug, k = base, 2
                while slug in usados:
                    slug, k = f"{base}-{k}", k + 1
                usados.add(slug)
                out.append({"f": fecha, "sec": sec, "sub": sub, "i": i, "titulo": titulo[:220], "texto": texto[:700], "slug": slug,
                            "fuentes": [{"fuente": des(a)[:80], "url": H.unescape(u)} for u, a in anclas[:3]]})
                i += 1
    return out


def edicion(fecha):
    for ref in ("origin/ediciones", "ediciones"):
        r = subprocess.run(["git", "-C", RAIZ, "show", f"{ref}:Cofrade-News-{fecha}.html"], capture_output=True, text=True)
        if r.returncode == 0 and len(r.stdout) > 10000:
            return r.stdout
    return ""


_robots = {}


def permitido(url):
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(req, timeout=12) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:  # noqa: BLE001  sin robots legible no se lee la página
            rp = None
        _robots[base] = rp
    rp = _robots[base]
    return bool(rp) and rp.can_fetch(AGENTE, url)


def texto_fuente(url):
    """Texto principal de la nota original, solo si su robots.txt lo permite. Sin texto devuelve ''."""
    try:
        if not permitido(url):
            return ""
        req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept-Language": "es-CL,es;q=0.9"})
        with urllib.request.urlopen(req, timeout=20) as r:
            if "html" not in (r.headers.get("Content-Type") or ""):
                return ""
            fin, partes = time.time() + 25, []
            while time.time() < fin and sum(map(len, partes)) < 3_000_000:   # un sitio que entrega gota a gota no frena todo
                b = r.read(65536)
                if not b:
                    break
                partes.append(b)
            crudo = b"".join(partes).decode("utf-8", "replace")
        import trafilatura
        t = trafilatura.extract(crudo, include_comments=False, include_tables=False, favor_precision=True) or ""
        return re.sub(r"\s+", " ", t).strip()[:7000]
    except Exception:  # noqa: BLE001
        return ""


def cifras(t):
    return {re.sub(r"[.,]", "", x) for x in re.findall(r"\d+(?:[.,]\d+)*", str(t))}


def palabras(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    t = "".join(c for c in t if not ("\u0300" <= c <= "\u036f"))
    return re.findall(r"[a-z0-9ñ]+", t)


def copia_larga(nota, fuente, n=9):
    """True si la nota repite n palabras seguidas de la fuente (no se copia: se cuenta con palabras propias)."""
    f = palabras(fuente)
    vistos = {tuple(f[i:i + n]) for i in range(len(f) - n + 1)}
    w = palabras(nota)
    return any(tuple(w[i:i + n]) in vistos for i in range(len(w) - n + 1))


def sana(parrafos, n, fuente):
    """Lista de problemas de la nota ampliada (vacía = se publica)."""
    if not isinstance(parrafos, list) or not 3 <= len(parrafos) <= 5 or not all(isinstance(p, str) for p in parrafos):
        return ["debe traer de 3 a 5 párrafos"]
    p = [re.sub(r"\s+", " ", x).strip() for x in parrafos]
    todo = " ".join(p)
    mal = []
    if not 700 <= len(todo) <= 2600:
        mal.append(f"largo {len(todo)} fuera de 700 a 2600")
    if any(len(x) < 90 for x in p):
        mal.append("párrafo demasiado corto")
    base = cifras(n["titulo"] + " " + n["texto"] + " " + fuente)
    nuevas = [c for c in cifras(todo) if c not in base]
    if nuevas:
        mal.append("cifras que no están en la fuente: " + ", ".join(sorted(nuevas)[:5]))
    if copia_larga(todo, fuente):
        mal.append("copia 9 palabras seguidas de la fuente")
    if VETO.search(todo) and not VETO.search(n["titulo"] + " " + n["texto"]):
        mal.append("tema vetado (reglas 169 y 174)")
    if re.search(r"\b(te recomendamos|deber[ií]as invertir|compra(r)? acciones)\b", todo, re.I):
        mal.append("consejo de inversión")
    return mal


def gemini_modelo(clave):
    """Lista de modelos «flash» de la capa gratuita, del más nuevo al más antiguo; los «lite» van al final como respaldo.
    Cada modelo tiene su propio cupo diario gratis: si uno responde 429 (cupo agotado), se pasa al siguiente."""
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": clave})
    with urllib.request.urlopen(req, timeout=30) as r:
        ms = json.loads(r.read().decode("utf-8")).get("models") or []
    ok = [m["name"] for m in ms if "generateContent" in (m.get("supportedGenerationMethods") or []) and "flash" in m.get("name", "")
          and not re.search(r"tts|image|live|audio|embed|thinking|exp|preview", m.get("name", ""))]
    ok.sort(key=lambda x: ("lite" in x, [-int(d) for d in re.findall(r"\d+", x)]))
    return ok[:6]


PEDIDO = """Eres editor de Cofrade News, un diario digital chileno serio y didáctico. Escribe la versión ampliada de una noticia en español de
Chile, de 3 a 5 párrafos y entre 900 y 2000 caracteres en total. Orden: qué pasó (con lo esencial), el contexto que explica por qué ocurrió,
y qué viene o por qué le importa a una persona o empresa en Chile. Reglas estrictas:
- Usa SOLO los datos del titular, del resumen y del texto de las fuentes que te doy. No agregues cifras, nombres, cargos, fechas ni hechos
  que no estén ahí. Si la fuente no alcanza, escribe menos (mínimo 3 párrafos breves).
- Escribe con tus propias palabras: no copies frases de la fuente (nunca 8 palabras seguidas iguales). Sin citas textuales largas.
- Sin opinar, sin consejos de inversión, sin adjetivos exagerados, sin preguntas retóricas, sin «en conclusión».
- Nombra la fuente cuando des un dato clave («según …»).
Responde solo JSON: {"parrafos": ["…", "…", "…"]}.
"""


AGOTADOS = set()


def pedir(n, fuente, clave, modelos):
    datos = {"titular": n["titulo"], "resumen": n["texto"], "seccion": SECC[n["sec"]] + (" · " + n["sub"] if n["sub"] else ""),
             "fuentes": [x["fuente"] for x in n["fuentes"]], "texto_de_las_fuentes": fuente}
    cuerpo = {"contents": [{"role": "user", "parts": [{"text": PEDIDO + json.dumps(datos, ensure_ascii=False)}]}],
              "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}}
    for modelo in [m for m in modelos if m not in AGOTADOS]:
        for intento in range(2):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{modelo}:generateContent", data=json.dumps(cuerpo).encode("utf-8"),
                                             method="POST", headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.loads(r.read().decode("utf-8"))
                t = "".join(p.get("text", "") for p in ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
                out = json.loads(t)
                if isinstance(out, dict):
                    return out.get("parrafos")
            except urllib.error.HTTPError as ex:
                print(f"  Gemini {modelo.split('/')[-1]}: HTTP {ex.code}")
                if ex.code == 429:   # cupo de este modelo agotado: se prueba el siguiente
                    AGOTADOS.add(modelo)
                    break
            except Exception as ex:  # noqa: BLE001
                print(f"  Gemini {modelo.split('/')[-1]}: {type(ex).__name__} {str(ex)[:100]}")
            time.sleep(8)
    return None


# ---------- imagen propia (1200 × 675) ----------
_fuentes = {}


def fuente_ttf(nombre, tam):
    from PIL import ImageFont
    k = (nombre, tam)
    if k not in _fuentes:
        ttf = f"/tmp/{nombre}.ttf"
        if not os.path.exists(ttf):
            from fontTools.ttLib import TTFont
            f = TTFont(os.path.join(RAIZ, "sitio", "fuentes", f"{nombre}.woff2"))
            f.flavor = None
            f.save(ttf)
        _fuentes[k] = ImageFont.truetype(ttf, tam)
    return _fuentes[k]


def partir(draw, texto, fuente, ancho):
    lineas, actual = [], ""
    for w in texto.split():
        prueba = (actual + " " + w).strip()
        if draw.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = w
    if actual:
        lineas.append(actual)
    return lineas


def motivo(d, sec, oro):
    """Dibujo de fondo propio de cada sección, tenue, a la derecha."""
    import math
    if sec == "economia":
        pts = [(700 + i * 50, 470 - 40 * math.sin(i / 1.6) - i * 14) for i in range(11)]
        d.line(pts, fill=oro, width=5, joint="curve")
        for x, y in pts[::2]:
            d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=oro, width=3)
    elif sec == "politica":
        for k in range(6):
            x = 760 + k * 70
            d.rectangle([x, 230, x + 26, 520], outline=oro, width=3)
        d.polygon([(730, 230), (1195, 230), (962, 130)], outline=oro, width=3)
    elif sec == "inmobiliario":   # regla 430: siluetas de edificios y casas
        for k, (w, h) in enumerate([(70, 250), (90, 330), (60, 190), (110, 400), (80, 280), (70, 220)]):
            x = 720 + k * 78
            d.rectangle([x, 540 - h, x + w - 10, 540], outline=oro, width=3)
            for y in range(560 - h, 520, 40):
                d.line([(x + 14, y), (x + w - 24, y)], fill=oro, width=2)
    elif sec == "conflictos":   # regla 430: un globo con meridianos (sin armas ni violencia)
        d.ellipse([760, 150, 1160, 550], outline=oro, width=4)
        for k in (60, 130, 200):
            d.ellipse([960 - k, 150, 960 + k, 550], outline=oro, width=2)
        for y in (250, 350, 450):
            d.line([(778 if y != 350 else 760, y), (1142 if y != 350 else 1160, y)], fill=oro, width=2)
    elif sec == "emprendimiento":
        for k in range(7):
            x, h = 740 + k * 62, 60 + k * 48
            d.rounded_rectangle([x, 540 - h, x + 38, 540], radius=6, outline=oro, width=3)
    else:
        for k in range(8):
            y = 160 + k * 52
            d.line([(720, y), (900 + (k % 3) * 60, y), (960 + (k % 3) * 60, y + 26), (1180, y + 26)], fill=oro, width=3)
            d.ellipse([1172, y + 18, 1188, y + 34], outline=oro, width=3)


def fecha_larga(f):
    d = dt.date.fromisoformat(f)
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]} de {d.year}"


def imagen(n, ruta):
    from PIL import Image, ImageDraw
    W, Hh = 1200, 675
    img = Image.new("RGB", (W, Hh), "#0B1F3A")
    fondo = Image.new("RGB", (W, Hh))
    px = ImageDraw.Draw(fondo)
    for y in range(Hh):   # degradado vertical marino
        t = y / Hh
        px.line([(0, y), (W, y)], fill=(int(11 + 9 * t), int(31 + 12 * t), int(58 + 18 * t)))
    img.paste(fondo)
    capa = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    motivo(ImageDraw.Draw(capa), n["sec"], (150, 182, 232, 52))
    img = Image.alpha_composite(img.convert("RGBA"), capa).convert("RGB")
    d = ImageDraw.Draw(img)
    oro, blanco, gris = "#D9AE52", "#F7F3EA", "#AEB8C8"
    d.rectangle([64, 64, 70, Hh - 64], fill=oro)
    kicker = f"COFRADE NEWS · {SECC[n['sec']].upper()}" + (f" · {n['sub'].upper()}" if n["sub"] else "")
    d.text((96, 70), kicker, font=fuente_ttf("inter-latin-700-normal", 24), fill=oro)
    try:   # escudo de la Cofradía arriba a la derecha
        esc = Image.open(os.path.join(RAIZ, "sitio", "escudo-192.png")).convert("RGBA").resize((84, 84), Image.LANCZOS)
        img.paste(esc, (W - 64 - 84, 52), esc)
    except OSError:
        pass
    ancho = 1010
    for tam in (66, 60, 54, 48, 44):
        ft = fuente_ttf("cormorant-garamond-latin-700-normal", tam)
        lineas = partir(d, n["titulo"], ft, ancho)
        if len(lineas) <= 5:
            break
    lineas = lineas[:5]
    alto = int(tam * 1.12)
    y0 = 130 + max(0, (420 - alto * len(lineas)) // 2)
    for k, l in enumerate(lineas):
        d.text((96, y0 + k * alto), l, font=ft, fill=blanco)
    d.text((96, Hh - 104), fecha_larga(n["f"]), font=fuente_ttf("inter-latin-500-normal", 24), fill=gris)
    marca = "cofrad.es"
    fm = fuente_ttf("inter-latin-700-normal", 26)
    d.text((W - 64 - d.textlength(marca, font=fm), Hh - 106), marca, font=fm, fill=oro)
    img.save(ruta, "JPEG", quality=86, optimize=False, progressive=True)


def main():
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else dt.datetime.now(TZ).date().isoformat()
    html = open(sys.argv[sys.argv.index("--html") + 1], encoding="utf-8").read() if "--html" in sys.argv else edicion(fecha)
    if not html:
        print(f"Notas Cofrade: aún no está la edición del {fecha}")
        return 0
    lista = noticias(html, fecha)
    os.makedirs(CARPETA, exist_ok=True)
    os.makedirs(IMGS, exist_ok=True)
    ruta = os.path.join(CARPETA, f"{fecha}.json")
    try:
        previas = {x["slug"]: x for x in json.load(open(ruta, encoding="utf-8")).get("notas", [])}
    except (OSError, ValueError):
        previas = {}
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    modelo = None
    if clave and "--sin-ia" not in sys.argv:
        try:
            modelo = gemini_modelo(clave)
        except Exception as ex:  # noqa: BLE001
            print(f"::warning::Notas Cofrade: Google no respondió ({type(ex).__name__})")
    notas, hechas, sin_fuente, rechazadas = [], 0, 0, 0
    t0, PRESUPUESTO = time.time(), 22 * 60   # el workflow tiene 40 minutos: lo pendiente queda para la corrida de las 12:13
    textos = {}
    if modelo:   # las fuentes se leen en paralelo (cada sitio responde a su ritmo)
        from concurrent.futures import ThreadPoolExecutor
        urls = sorted({x["url"] for n in lista for x in n["fuentes"] if not (previas.get(n["slug"]) or {}).get("parrafos")})
        with ThreadPoolExecutor(max_workers=8) as ex:
            textos = dict(zip(urls, ex.map(texto_fuente, urls)))

    def guardar():
        out = {"fecha": fecha, "generado": dt.datetime.now(TZ).isoformat(timespec="minutes"), "modelo": ", ".join(modelo or []), "notas": notas}
        json.dump(out, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    for n in lista:
        nombre = f"{fecha}-{n['slug']}.jpg"
        try:
            imagen(n, os.path.join(IMGS, nombre))
        except Exception as ex:  # noqa: BLE001
            print(f"  imagen de «{n['titulo'][:50]}»: {type(ex).__name__} {ex}")
            nombre = ""
        prev = previas.get(n["slug"])
        parrafos = prev.get("parrafos") if prev and prev.get("titulo") == n["titulo"] else None
        if not parrafos and modelo and time.time() - t0 < PRESUPUESTO and len(AGOTADOS) < len(modelo):
            fuente = " ".join(t for t in (textos.get(x["url"], "") for x in n["fuentes"]) if t)[:9000]
            if len(fuente) < 500:
                sin_fuente += 1
            else:
                cand = pedir(n, fuente, clave, modelo)
                problemas = sana(cand, n, fuente) if cand else ["Google no respondió"]
                if problemas:
                    rechazadas += 1
                    print(f"  rechazada «{n['titulo'][:60]}»: {'; '.join(problemas)}")
                else:
                    parrafos = [re.sub(r"\s+", " ", p).strip() for p in cand]
                    hechas += 1
                time.sleep(7)
        notas.append({"slug": n["slug"], "sec": n["sec"], "sub": n["sub"], "i": n["i"], "titulo": n["titulo"],
                      "parrafos": parrafos or [], "fuentes": n["fuentes"], "img": nombre})
        guardar()   # se guarda nota a nota: si el workflow se corta, lo hecho no se pierde
    guardar()
    con = sum(1 for x in notas if x["parrafos"])
    print(f"Notas Cofrade {fecha}: {len(notas)} noticias · {con} con nota ampliada ({hechas} nuevas) · {sin_fuente} sin texto de fuente "
          f"legible · {rechazadas} rechazadas · {sum(1 for x in notas if x['img'])} imágenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
