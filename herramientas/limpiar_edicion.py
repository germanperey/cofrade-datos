#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Limpieza final de la edición antes de publicarla (30-11-2026, auditoría de la edición de ese día).

La auditoría final encontró en la edición publicada:
  · la tarjeta «IMACEC (último)» con 0,2 % (cifra preliminar del 02-11) cuando el Banco Central ya la había revisado a −0,1 % (18-11);
  · notas internas que el lector no debe ver: «(… no pudo leerse)» en las evaluaciones de gobiernos anteriores, «hoy no se pudo leer,
    por eso no se muestran horas» en los transbordadores de TABSA y «los requisitos de postulación no se pudieron leer» en un fondo.
Este programa deja la tarjeta del IMACEC igual al último mes de datos/imacec.csv (serie oficial con revisiones) y cambia esas notas
por texto útil, en español y en su traducción al inglés: el botón EN/ES busca cada frase por la huella (cyrb53) de su texto en
español, así que a cada frase cambiada se le agrega su traducción con la huella nueva. Si no encuentra con seguridad la traducción
de una frase, esa frase NO se toca (mejor una nota interna que una frase sin inglés) y lo avisa.
Se puede correr las veces que se quiera: lo ya limpio no cambia.

Uso:  python3 herramientas/limpiar_edicion.py <edicion.html> [--imacec datos/imacec.csv | --imacec https://…/imacec.csv] [--seco]
Sale 0 (escribe el archivo si hubo cambios e imprime qué cambió) · 3 error de uso."""
import html as H
import json
import re
import sys
import urllib.request

IMACEC_URL = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/datos/imacec.csv"
RX_TARJETA = re.compile(r'(IMACEC \(último\)</span><span class="kv">)([^<]*)(</span><span class="kf">)(\d{2})-(\d{2})-(\d{4})')
# (español a buscar, su reemplazo, inglés a buscar, su reemplazo) · las expresiones no cruzan etiquetas
CAMBIOS = [
    (re.compile(r" ?\([^()<>]{0,260}?no (?:pudo|se pudo) leerse\)"), "", re.compile(r" ?\([^()<>]{0,260}?could not be read\)"), ""),
    (re.compile(r"; hoy no se pudo leer, por eso no se muestran horas\."), "; revíselo ahí antes de viajar.",
     re.compile(r"; it could not be read today, so no times are shown\."), "; check it there before travelling."),
    (re.compile(r"; los requisitos de postulación no se pudieron leer en la ficha oficial\."), "; revise los requisitos de postulación en la ficha oficial.",
     re.compile(r"; the application requirements could not be read in the official listing\."), "; check the application requirements in the official listing."),
]
# ajustes de diseño (no cambian textos): (lo que se busca, su reemplazo, qué arregla) · 30-11-2026, Germán marcó en «Índice UV y
# calidad del aire» que el gráfico quedaba pegado a las tarjetas y el «14» de arriba se cortaba
AJUSTES = [
    ("o.yAxis={type:'value',max:v=>Math.max(12,Math.ceil(v.max)),axisLabel:{color:css('--gris')}};\n o.series=[{type:'bar',barMaxWidth:36,data:V9.uv",
     "o.yAxis={type:'value',max:v=>Math.max(12,Math.ceil(v.max)+2),axisLabel:{color:css('--gris')}};\n o.series=[{type:'bar',barMaxWidth:36,data:V9.uv",
     "gráfico UV: espacio arriba de la barra más alta (su número ya no se corta)"),
]
ESTILO = '<style id="cnAjustes">#gUV{margin-top:32px}</style>'
MAPA_INI = '<script id="trMapa">window.__EN='
SOLO = {"br", "img", "wbr"}
NUMERO = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
PARTE = re.compile(r"(</?[0-9]+/?>)")


# ---------- igual que el botón EN/ES de la edición (Skill resumen-diario, idioma.py) ----------
def cyrb53(s, seed=0):
    def imul(a, b):
        return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF
    h1, h2 = 0xdeadbeef ^ seed, 0x41c6ce57 ^ seed
    b = s.encode("utf-16-le", "surrogatepass")
    for i in range(0, len(b), 2):
        ch = b[i] | (b[i + 1] << 8)
        h1 = imul(h1 ^ ch, 2654435761)
        h2 = imul(h2 ^ ch, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507) ^ imul(h2 ^ (h2 >> 13), 3266489909)
    h2 = imul(h2 ^ (h2 >> 16), 2246822507) ^ imul(h1 ^ (h1 >> 13), 3266489909)
    n, out = 4294967296 * (2097151 & h2) + (h1 & 0xFFFFFFFF), ""
    while True:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
        if not n:
            return out


def plantilla(k):
    if "{" in k or "}" in k:
        return k
    c = [0]

    def num(m):
        c[0] += 1
        return "{" + str(c[0]) + "}"
    return "".join(p if i % 2 else NUMERO.sub(num, p) for i, p in enumerate(PARTE.split(k)))


def clave(inner):
    """HTML de una unidad → su texto con etiquetas numeradas (<0>…</0>), como lo arma el botón EN/ES."""
    out, n, pila = [], 0, []
    for tok in re.split(r"(<[^>]+>)", inner):
        if tok.startswith("</"):
            out.append(f"</{pila.pop()}>" if pila else "")
        elif tok.startswith("<"):
            tag = (re.match(r"<([a-zA-Z0-9]+)", tok) or [None, ""])[1].lower()
            if tag in SOLO or tok.endswith("/>"):
                out.append(f"<{n}/>")
            else:
                out.append(f"<{n}>")
                pila.append(n)
            n += 1
        else:
            out.append(H.unescape(tok).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return re.sub(r"\s+", " ", "".join(out)).strip()


def contenedores(h, pos):
    """Elementos que envuelven la posición, del más interno al más externo (hasta 6): (inicio_contenido, fin_contenido)."""
    out, i = [], pos
    for _ in range(60):
        i = h.rfind("<", 0, i)
        if i < 0 or len(out) >= 6:
            break
        m = re.match(r"<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>", h[i:i + 600])
        if not m or m.group(1).lower() in SOLO:
            continue
        tag, a = m.group(1).lower(), i + m.end()
        prof, j = 1, None
        for mm in re.finditer(rf"<(/?){tag}\b[^>]*>", h[a:a + 300000]):
            prof += -1 if mm.group(1) else 1
            if prof == 0:
                j = a + mm.start()
                break
        if j is not None and j > pos:
            out.append((a, j))
    return out


def leer_mapa(h):
    i = h.find(MAPA_INI)
    if i < 0:
        return None, None, None
    i += len(MAPA_INI)
    try:
        en, fin = json.JSONDecoder().raw_decode(h, i)
    except ValueError:
        return None, None, None
    return en, i, fin


def _aplicar(texto, es=True):
    for rx_es, rep_es, rx_en, rep_en in CAMBIOS:
        texto = (rx_es if es else rx_en).sub(rep_es if es else rep_en, texto)
    return texto


def limpiar(h, csv_txt=None):
    """→ (html limpio, cambios, avisos)."""
    cambios, avisos = [], []
    filas = [ln.split(",") for ln in str(csv_txt or "").splitlines() if re.match(r"^\d{4}-\d{2},-?\d", ln)]
    if filas:
        mes, val = filas[-1][0], float(filas[-1][1])
        nuevo = ("−" if val < 0 else "") + f"{abs(val):.1f}".replace(".", ",") + "%"

        def tarjeta(m):
            if f"{m.group(6)}-{m.group(5)}" != mes:
                return m.group(0)   # la tarjeta habla de otro mes: no se mezcla (el Guardián lo avisa)
            if m.group(2).replace(" ", "") != nuevo:
                cambios.append(f"IMACEC (último) {m.group(2)} → {nuevo} ({mes}, Banco Central, serie con revisiones)")
            return m.group(1) + nuevo + m.group(3) + m.group(4) + "-" + m.group(5) + "-" + m.group(6)
        h = RX_TARJETA.sub(tarjeta, h)

    for viejo, nuevo_, que in AJUSTES:
        if viejo in h:
            h = h.replace(viejo, nuevo_)
            cambios.append(que)
    if 'id="gUV"' in h and 'id="cnAjustes"' not in h and "</head>" in h:
        h = h.replace("</head>", ESTILO + "</head>", 1)
        cambios.append("gráfico UV: más espacio entre las tarjetas de las ciudades y el gráfico")

    en, ini, fin = leer_mapa(h)
    unidades = {}   # (a, b) → frases encontradas
    for rx_es, _, _, _ in CAMBIOS:
        for m in rx_es.finditer(h):
            if ini is not None and ini <= m.start() < fin:
                continue   # dentro del diccionario en inglés
            elegido = None
            for a, b in contenedores(h, m.start()):
                k = clave(h[a:b])
                for llave, base in ((cyrb53(k), k), (cyrb53(plantilla(k)), plantilla(k))):
                    if en and llave in en:
                        elegido = (a, b, llave, base)
                        break
                if elegido:
                    break
            if not elegido:
                avisos.append(f"no toqué «{m.group(0).strip()[:70]}»: no encontré su traducción al inglés con seguridad")
                continue
            unidades.setdefault(elegido, []).append(m.group(0).strip())
    nuevos = []
    for (a, b, llave, base), frases in unidades.items():
        inner_n = _aplicar(h[a:b])
        k_n = clave(inner_n)
        con_plantilla = base != clave(h[a:b])
        base_n = plantilla(k_n) if con_plantilla else k_n
        v_en = _aplicar(en[llave], es=False)
        if con_plantilla:   # quitar un trozo con números corre la numeración {n}: se reasigna igual que en el español
            quitados = {int(x) for r in (c[0] for c in CAMBIOS) for mm in r.finditer(base) for x in re.findall(r"\{(\d+)\}", mm.group(0))}
            quedan = [int(x) for x in re.findall(r"\{(\d+)\}", base) if int(x) not in quitados]
            mapa = {v: i + 1 for i, v in enumerate(quedan)}
            v_en = re.sub(r"\{(\d+)\}", lambda mm: "{" + str(mapa.get(int(mm.group(1)), "x")) + "}", v_en)
        if sorted(re.findall(r"\{\d+\}|</?\d+/?>", base_n)) != sorted(re.findall(r"\{\d+\}|</?\d+/?>", v_en)):
            avisos.append(f"no toqué «{frases[0][:70]}»: el inglés no calza con la frase nueva")
            continue
        en[cyrb53(base_n)] = v_en
        nuevos.append((a, b, inner_n))
        cambios += [f"«{f[:60]}» → texto para el lector (y su inglés)" for f in frases]
    for a, b, inner_n in sorted(nuevos, key=lambda x: -x[0]):
        h = h[:a] + inner_n + h[b:]
    if nuevos:
        _, i2, f2 = leer_mapa(h)
        h = h[:i2] + json.dumps(en, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + h[f2:]
    return h, cambios, avisos


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 3
    ruta, fuente, seco = argv[0], IMACEC_URL, "--seco" in argv
    if "--imacec" in argv:
        fuente = argv[argv.index("--imacec") + 1]
    try:
        csv_txt = urllib.request.urlopen(fuente, timeout=60).read().decode("utf-8") if fuente.startswith("http") else open(fuente, encoding="utf-8").read()
    except Exception as ex:   # noqa: BLE001
        print(f"aviso: no pude leer el IMACEC oficial ({type(ex).__name__}); la tarjeta queda como está")
        csv_txt = None
    h = open(ruta, encoding="utf-8").read()
    nuevo, cambios, avisos = limpiar(h, csv_txt)
    for c in cambios:
        print("CAMBIO", c)
    for x in avisos:
        print("AVISO ", x)
    if not cambios:
        print("EDICIÓN LIMPIA: nada que cambiar")
    elif not seco:
        open(ruta, "w", encoding="utf-8").write(nuevo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
