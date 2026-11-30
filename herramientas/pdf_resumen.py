#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""PDF resumen de la edición (30-11-2026, Germán eligió la «Opción A»: «Resumen del PDF con enlace a la edición completa»).

El PDF de la edición completa pesaba 18,7 MB y tenía 552 páginas: nadie lo lee y queda al borde del límite de un adjunto de Gmail.
Este programa arma, desde la edición completa (HTML), un PDF corto: portada con la fecha y el enlace (y QR) a la edición completa
con gráficos interactivos, «Lo que mueve la aguja hoy», «Hoy en 60 segundos», los indicadores y, por cada una de las 22 secciones,
lo esencial (hasta 4 notas con su medio y fecha) con su enlace «Ver la sección completa». Nada se inventa ni se resume con IA: se
copia lo que trae la edición, recortado. Si el resultado pasa de MAX_PAGINAS, recorta notas y vuelve a intentar.

Uso:  python3 herramientas/pdf_resumen.py <Cofrade-News-AAAA-MM-DD(-completo).html> <salida.pdf> [--html salida.html]
Necesita Playwright con Chromium (lo tienen la tarea diaria y GitHub). Sale 0 bien · 2 no se pudo · 3 error de uso."""
import html as H
import os
import re
import sys
from html.parser import HTMLParser

SITIO = "https://www.cofrad.es"
MAX_PAGINAS = 32
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
FUERA = {"script", "style", "svg", "noscript", "template", "button", "canvas", "iframe", "select"}


class Nodo:
    __slots__ = ("tag", "at", "hijos", "padre")

    def __init__(self, tag, at=None, padre=None):
        self.tag, self.at, self.hijos, self.padre = tag, dict(at or {}), [], padre

    def clases(self):
        return set((self.at.get("class") or "").split())

    def texto(self):
        out = []

        def rec(n):
            for h in n.hijos:
                if isinstance(h, str):
                    out.append(h)
                elif h.tag not in FUERA:
                    sep = h.tag in ("br", "p", "li", "div", "span", "time", "td", "th", "dd", "dt", "h3", "h4", "em", "small", "i", "b", "strong", "a")
                    if sep:
                        out.append(" ")
                    rec(h)
                    if h.tag in ("br", "p", "li", "div", "span", "time", "td", "th", "dd", "dt", "h3", "h4", "em", "small", "i", "b", "strong", "a"):
                        out.append(" ")
        rec(self)
        return re.sub(r"\s+([,.;:)])", r"\1", re.sub(r"\s+", " ", "".join(out))).strip()

    def todos(self, pred):
        res = []

        def rec(n):
            for h in n.hijos:
                if not isinstance(h, str):
                    if pred(h):
                        res.append(h)
                    rec(h)
        rec(self)
        return res

    def uno(self, pred):
        r = self.todos(pred)
        return r[0] if r else None


class Arbol(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = Nodo("raiz")
        self.act = self.raiz

    def handle_starttag(self, tag, attrs):
        n = Nodo(tag, attrs, self.act)
        self.act.hijos.append(n)
        if tag not in VACIOS:
            self.act = n

    def handle_startendtag(self, tag, attrs):
        self.act.hijos.append(Nodo(tag, attrs, self.act))

    def handle_endtag(self, tag):
        n = self.act
        while n is not None and n.tag != tag:
            n = n.padre
        if n is not None and n.padre is not None:
            self.act = n.padre

    def handle_data(self, data):
        self.act.hijos.append(data)


def es(n, tag=None, clase=None, id_=None):
    return (tag is None or n.tag == tag) and (clase is None or clase in n.clases()) and (id_ is None or n.at.get("id") == id_)


def corta(t, n):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def e(t):
    return H.escape(t or "", quote=True)


def fecha_de(ruta, arbol):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(ruta))
    t = arbol.uno(lambda n: n.tag == "time" and "fecha-rep" in (n.padre.clases() if n.padre else set()))
    return (m.group(1) if m else ""), (t.texto() if t else "")


def notas_de(sec, maximo):
    """Notas de una sección: <li><strong>título</strong> <span>bajada</span> <em class=fuente><time>dd-mm</time> <a>Medio</a></em>."""
    out = []
    for li in sec.todos(lambda n: n.tag == "li" and n.padre is not None and "notas" in n.padre.clases()):
        tit = li.uno(lambda n: n.tag == "strong")
        if not tit:
            continue
        baj = li.uno(lambda n: n.tag == "span" and n.padre is li)
        fu = li.uno(lambda n: n.tag == "em" and "fuente" in n.clases())
        medio = fu.uno(lambda n: n.tag == "a") if fu else None
        cuando = fu.uno(lambda n: n.tag == "time") if fu else None
        out.append((corta(tit.texto(), 160), corta(baj.texto() if baj else "", 240),
                    corta(medio.texto() if medio else "", 50), cuando.texto() if cuando else "", (medio.at.get("href") if medio else "") or ""))
        if len(out) >= maximo:
            break
    return out


def lista_simple(sec, maximo):
    out = []
    for li in sec.todos(lambda n: n.tag == "li"):
        t = li.texto()
        if len(t) > 25 and not re.match(r"^[A-ZÁÉÍÓÚa-záéíóú ]{3,18}:\s", t):   # «Fecha: …», «Horario: …»: fichas, no noticias
            out.append(corta(t, 230))
        if len(out) >= maximo:
            break
    return out


def parrafos(sec, maximo, largo=420):
    out = []
    for p in sec.todos(lambda n: n.tag == "p" and not (n.clases() & {"sub", "etq", "nota-fuente", "foco"})):
        t = p.texto()
        if len(t) > 60 and corta(t, largo) not in out:   # sin párrafos repetidos
            out.append(corta(t, largo))
        if len(out) >= maximo:
            break
    return out


def armar(ruta_html, max_notas=4):
    ar = Arbol()
    ar.feed(open(ruta_html, encoding="utf-8", errors="replace").read())
    raiz = ar.raiz
    f, f_larga = fecha_de(ruta_html, raiz)
    f_larga = f_larga[:1].upper() + f_larga[1:]
    url = f"{SITIO}/edicion/{f}" if f else SITIO + "/edicion"
    partes = []
    tres = raiz.uno(lambda n: es(n, "section", "tres"))
    if tres:
        items = [corta(li.texto(), 330) for li in tres.todos(lambda n: n.tag == "li")]
        if items:
            partes.append('<section class="aguja"><h2>Lo que mueve la aguja hoy</h2><ol>' + "".join(f"<li>{e(x)}</li>" for x in items) + "</ol></section>")
    ses = raiz.uno(lambda n: es(n, "section", "sesenta"))
    if ses:
        chips = []
        for c in ses.todos(lambda n: "chip60" in n.clases()):
            t = c.uno(lambda n: "t60" in n.clases())
            v = c.uno(lambda n: "v60" in n.clases())
            if t and v:
                chips.append(f'<div class="chip"><span class="ct">{e(t.texto())}</span><span class="cv">{e(corta(v.texto(), 70))}</span></div>')
        if chips:
            partes.append('<section class="sesenta"><h2>Hoy en 60 segundos</h2><div class="chips">' + "".join(chips) + "</div></section>")
    secciones = raiz.todos(lambda n: n.tag == "section" and "sec" in n.clases() and n.at.get("id"))
    for s in secciones:
        sid = s.at["id"]
        h2 = s.uno(lambda n: n.tag == "h2")
        titulo = corta(h2.texto() if h2 else sid, 90)
        cuerpo = ""
        if sid == "indicadores":
            kp = []
            for k in s.todos(lambda n: "kpi" in n.clases()):
                kn = k.uno(lambda n: "kn" in n.clases())
                kv = k.uno(lambda n: "kv" in n.clases())
                kf = k.uno(lambda n: "kf" in n.clases())
                kd = k.uno(lambda n: "kd" in n.clases())
                if kn and kv:
                    kp.append(f'<div class="kpi"><span class="kn">{e(kn.texto())}</span><span class="kv">{e(kv.texto())}</span>'
                              f'<span class="kf">{e((kd.texto() + " · ") if kd and kd.texto() else "")}{e(kf.texto() if kf else "")}</span></div>')
            cuerpo = '<div class="kpis">' + "".join(kp) + "</div>" if kp else ""
        elif sid == "clima":
            cs = []
            for b in s.todos(lambda n: "ciudad-btn" in n.clases() and n.at.get("data-grupo") == "clima"):
                mn = b.uno(lambda n: "mn" in n.clases())
                mv = b.uno(lambda n: "mv" in n.clases())
                mf = b.uno(lambda n: "mf" in n.clases())
                if mn and mv:
                    cs.append(f'<div class="kpi"><span class="kn">{e(mn.texto())}</span><span class="kv">{e(mv.texto())}</span><span class="kf">{e(mf.texto() if mf else "")}</span></div>')
            cuerpo = '<div class="kpis">' + "".join(cs[:12]) + "</div>" if cs else ""
        elif sid == "biografia":
            nom = s.uno(lambda n: "bio-nom" in n.clases())
            sub = s.uno(lambda n: n.tag == "p" and "sub" in n.clases())
            ps = parrafos(s, 1, 520)
            if nom:
                cuerpo = f'<p class="h3">{e(nom.texto())}{(" (" + e(sub.texto()) + ")") if sub else ""}</p>' + "".join(f"<p>{e(x)}</p>" for x in ps)
        elif sid == "horoscopo":
            fs = []
            for a in s.todos(lambda n: n.tag == "article" and "signo" in n.clases())[:12]:
                nom = a.uno(lambda n: n.tag == "h3")
                fr = a.uno(lambda n: n.tag == "p" and "destacada" in n.clases())
                if nom and fr:
                    fs.append(f"<li><b>{e(nom.texto())}</b> {e(corta(fr.texto(), 120))}</li>")
            cuerpo = '<ul class="horo">' + "".join(fs) + "</ul>" if fs else ""
        if not cuerpo:
            ns = notas_de(s, max_notas)
            if ns:
                cuerpo = '<ul class="notas">' + "".join(
                    f'<li><b>{e(t)}</b>{(" " + e(b)) if b else ""}{(" <span class=\"fu\">" + e(c + " · " if c else "") + e(m) + "</span>") if m else ""}</li>'
                    for t, b, m, c, _ in ns) + "</ul>"
        if not cuerpo:
            ls = lista_simple(s, max_notas)
            if ls:
                h3 = s.uno(lambda n: n.tag == "h3")   # quién o qué es (por ejemplo, el chileno destacado del día)
                cuerpo = (f'<p class="h3">{e(corta(h3.texto(), 120))}</p>' if h3 else "") + '<ul class="notas">' + "".join(f"<li>{e(x)}</li>" for x in ls) + "</ul>"
        if not cuerpo:
            ps = parrafos(s, 2)
            cuerpo = "".join(f"<p>{e(x)}</p>" for x in ps)
        partes.append(f'<section class="sec"><h2>{e(titulo)}</h2>{cuerpo or "<p class=vacio>Ver el detalle en la edición completa.</p>"}'
                      f'<p class="ver"><a href="{e(url)}#{e(sid)}">Ver la sección completa ↗</a></p></section>')
    return f, f_larga, url, partes, len(secciones)


CSS = """
@page{size:A4;margin:13mm 13mm 16mm}
*{box-sizing:border-box}
body{margin:0;font:10.2pt/1.42 "Helvetica Neue",Arial,"Liberation Sans","DejaVu Sans",sans-serif;color:#1d2330}
a{color:#0B1F3A}
.portada{background:#0B1F3A;color:#fff;border-radius:10px;padding:22px 24px 20px;margin-bottom:14px;display:flex;gap:18px;align-items:center}
.portada .tx{flex:1}
.marca{font:700 25pt/1 Georgia,"DejaVu Serif",serif;letter-spacing:.3px}
.marca b{color:#C9A227;font-weight:700}
.fecha{margin-top:6px;font-size:10.5pt;color:#dfe4ee}
.lema{margin-top:10px;font-size:9.4pt;color:#c9d1de}
.boton{display:inline-block;margin-top:12px;background:#C9A227;color:#0B1F3A;font-weight:700;padding:7px 12px;border-radius:6px;text-decoration:none;font-size:9.6pt}
.qr{width:92px;height:92px;background:#fff;border-radius:6px;padding:5px}
.qr svg{width:100%;height:100%}
h2{font:700 13pt/1.2 Georgia,"DejaVu Serif",serif;color:#0B1F3A;margin:0 0 6px;padding-bottom:4px;border-bottom:1.5px solid #C9A227}
section{margin:0 0 12px;break-inside:auto}
section h2{break-after:avoid}
.aguja ol{margin:4px 0 0 18px;padding:0}
.aguja li{margin:0 0 5px}
.chips,.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.chip,.kpi{border:1px solid #dfe3ea;border-radius:7px;padding:6px 8px;break-inside:avoid;background:#f8f9fb}
.ct,.kn{display:block;font-size:8.2pt;color:#5b6475;text-transform:uppercase;letter-spacing:.3px}
.cv,.kv{display:block;font-weight:700;color:#0B1F3A;font-size:10.4pt}
.kf{display:block;font-size:7.8pt;color:#6b7383}
ul.notas,ul.horo{margin:2px 0 0;padding-left:15px}
ul.notas li,ul.horo li{margin:0 0 5px;break-inside:avoid}
.fu{color:#6b7383;font-size:8.6pt;white-space:nowrap}
.ver{margin:4px 0 0;font-size:9pt;font-weight:600}
.ver a{text-decoration:none;color:#8a6d12}
.vacio{color:#6b7383}
.h3{margin:2px 0 3px;font-weight:700;color:#0B1F3A}
.pie{margin-top:16px;padding-top:8px;border-top:1px solid #dfe3ea;font-size:8.6pt;color:#5b6475}
"""


def qr_svg(url):
    try:
        import segno
    except ImportError:
        return ""
    import io
    b = io.BytesIO()
    segno.make(url, error="m").save(b, kind="svg", scale=3, border=1, dark="#0B1F3A", light="#FFFFFF", xmldecl=False, svgns=True)
    return b.getvalue().decode("utf-8")


def html_resumen(f, f_larga, url, partes):
    qr = qr_svg(url)
    return (f'<!doctype html><html lang="es-CL"><head><meta charset="utf-8"><title>Cofrade News · {e(f)} · resumen</title><style>{CSS}</style></head><body>'
            f'<header class="portada"><div class="tx"><div class="marca">Cofrade <b>News</b></div><div class="fecha">{e(f_larga or f)}</div>'
            '<div class="lema">Edición resumida. La edición completa trae todas las noticias, los gráficos interactivos, las votaciones del Congreso y la versión en inglés.</div>'
            f'<a class="boton" href="{e(url)}">Abrir la edición completa ↗</a></div>' + (f'<div class="qr">{qr}</div>' if qr else "") + "</header>"
            + "".join(partes)
            + f'<p class="pie">Cofrade News · www.cofrad.es · Cada dato viene con su fuente en la edición completa: <a href="{e(url)}">{e(url.replace("https://", ""))}</a></p>'
            "</body></html>")


def imprimir(ruta_html, ruta_pdf, f_larga):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pag = nav.new_page()
        pag.goto("file://" + os.path.abspath(ruta_html))
        pie = ('<div style="font-size:7.5px;width:100%;text-align:center;color:#5b6475;font-family:sans-serif">Cofrade News · '
               + e(f_larga) + ' · resumen · página <span class="pageNumber"></span> de <span class="totalPages"></span></div>')
        pag.pdf(path=ruta_pdf, format="A4", print_background=True, display_header_footer=True, header_template="<div></div>",
                footer_template=pie, margin={"top": "13mm", "bottom": "16mm", "left": "13mm", "right": "13mm"})
        nav.close()


def paginas(ruta_pdf):
    return len(re.findall(rb"/Type\s*/Page[^s]", open(ruta_pdf, "rb").read()))


def main(argv):
    if len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return 3
    ent, sal = argv[0], argv[1]
    sal_html = argv[argv.index("--html") + 1] if "--html" in argv else sal[:-4] + ".html"
    os.makedirs(os.path.dirname(os.path.abspath(sal)) or ".", exist_ok=True)
    for n in (4, 3, 2):
        f, f_larga, url, partes, nsec = armar(ent, max_notas=n)
        if nsec < 15:
            print(f"NO SE PUDO: la edición trae solo {nsec} secciones (¿no es la edición completa?)")
            return 2
        open(sal_html, "w", encoding="utf-8").write(html_resumen(f, f_larga, url, partes))
        try:
            imprimir(sal_html, sal, f_larga or f)
        except Exception as ex:   # noqa: BLE001
            print(f"NO SE PUDO imprimir el PDF: {type(ex).__name__}: {str(ex)[:160]}")
            return 2
        np_ = paginas(sal)
        if np_ <= MAX_PAGINAS:
            break
    print(f"PDF RESUMEN {sal} · {np_} páginas · {os.path.getsize(sal) / 1e6:.1f} MB · {nsec} secciones · enlace {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
