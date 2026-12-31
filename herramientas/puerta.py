#!/usr/bin/env python3
# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).
"""Puerta antes de enviar y doble fuente de las cifras clave (30-11-2026, Germán: «Implementa ahora las opciones A, B y C»).

A · PUERTA. Antes del correo (Kit) y Telegram de las 7:00 se revisa la edición completa del día. Bloquean el envío (BLOQUEA):
    no hay edición completa de hoy, la edición no es de hoy, «Lo que mueve la aguja hoy» trae menos de 3 balas, o hay texto interno
    o roto en lo que se envía. Lo demás que esté mal es GRAVE: no frena el correo (el sitio ya está publicado y el correo no trae esas
    cifras) pero se corrige solo si se puede y da la alarma.
B · DOS FUENTES. Cada cifra clave de «Indicadores económicos» se compara con el Banco Central (principal: datos/historia.json y
    datos/imacec.csv, serie con revisiones) y con mindicador.cl (respaldo: datos/indicadores.json). Si la edición no calza con el
    Banco Central para la misma fecha, se corrige con la cifra del Banco Central (--corregir). Si el Banco Central no tiene el dato,
    manda mindicador. Si ninguna fuente lo trae, es aviso (sin segunda fuente). Si la edición trae una fecha más vieja que la última
    publicada por el Banco Central, es GRAVE (cifra atrasada).
Además: secciones que estaban ayer y hoy faltan, y textos internos («no pudo leerse», «N/D», «undefined», «NaN», «{1}»).

Uso:  python3 herramientas/puerta.py <edicion-completa.html> [--datos datos] [--ayer <edicion-ayer.html>] [--hoy AAAA-MM-DD]
                                      [--corregir <salida.html>] [--json <veredicto.json>]
Sale 0 puede enviarse · 2 BLOQUEA el envío · 3 error de uso. (Los GRAVES salen en el veredicto aunque el envío pase.)"""
import datetime as dt
import html as H
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import limpiar_edicion as L  # noqa: E402

# tarjeta de la edición → (serie del Banco Central en historia.json, clave de mindicador en indicadores.json)
CIFRAS = {
    "UF": ("uf", "uf"), "Dólar observado": ("dolar", "dolar"), "Euro": ("euro", "euro"), "Yuan": ("yuan", None),
    "UTM": ("utm", "utm"), "Libra de cobre": ("cobre", "libra_cobre"), "TPM": ("tpm", "tpm"),
    "IPC (último mes)": ("ipc", "ipc"), "IMACEC (último)": ("imacec", "imacec"), "Desempleo": (None, "tasa_desempleo"),
}
# Regla 632 (27-12-2026): dólar, euro y yuan se publican la tarde anterior y rigen el día hábil siguiente (hasta 5 días adelante en
# fines de semana y feriados largos). La edición debe traer el último valor publicado, aunque su fecha sea futura (regla 40).
RIGE = {"dolar", "euro", "yuan"}
RIGE_DIAS = 5
RX_KPI = re.compile(r'(<span class="kn">([^<]+)</span><span class="kv">)([^<]*)(</span>(?:<span class="kd[^"]*">[^<]*</span>)?<span class="kf">)(\d{2})-(\d{2})-(\d{4})')
INTERNOS = [r"no (?:pudo|se pudo|se pudieron) leer", r"could not be read", r"\bN/D\b", r"\bundefined\b", r"\bNaN\b", r"\[object Object\]",
            r"\{\d+\}", r"\bnull\b", r"Lorem ipsum", r"\bTODO\b"]


def texto_visible(h):
    t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<template\b.*?</template>", " ", h, flags=re.S | re.I)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))


def num(s):
    """«$ 41.439,89» → 41439.89 · «−0,1%» → -0.1 · «US$ 5,38» → 5.38. Devuelve (valor, decimales) o (None, 0)."""
    m = re.search(r"[−-]?\d[\d.]*(?:,\d+)?", str(s or ""))
    if not m:
        return None, 0
    t = m.group(0).replace("−", "-")
    dec = len(t.split(",")[1]) if "," in t else 0
    try:
        return float(t.replace(".", "").replace(",", ".")), dec
    except ValueError:
        return None, 0


def formatear(valor, original):
    """Escribe `valor` con el mismo formato de `original` (prefijo, separadores, decimales, signo menos tipográfico, sufijo)."""
    m = re.search(r"[−-]?\d[\d.]*(?:,\d+)?", original)
    if not m:
        return original
    _, dec = num(original)
    ent, _, fr = f"{abs(valor):.{dec}f}".partition(".")
    con_miles = "." in m.group(0).split(",")[0]
    ent = f"{int(ent):,}".replace(",", ".") if con_miles else ent
    signo = ("-" if "-" in m.group(0) else "−") if valor < 0 else ""
    return original[:m.start()] + signo + ent + ("," + fr if dec else "") + original[m.end():]


def cargar_oficiales(datos):
    """→ (bcch {serie: {fecha: valor}}, mindicador {clave: (fecha, valor)})."""
    bcch, mi = {}, {}
    try:
        for k, s in json.load(open(os.path.join(datos, "historia.json"), encoding="utf-8")).get("series", {}).items():
            bcch[k] = {str(f)[:10]: float(v) for f, v in s.get("datos") or [] if v is not None}
    except (OSError, ValueError, TypeError):
        pass
    try:   # IMACEC: la serie con revisiones manda sobre la de historia (13 meses)
        for ln in open(os.path.join(datos, "imacec.csv"), encoding="utf-8").read().splitlines():
            m = re.match(r"^(\d{4}-\d{2}),(-?\d+(?:\.\d+)?)$", ln.strip())
            if m:
                bcch.setdefault("imacec", {})[m.group(1) + "-01"] = float(m.group(2))
    except OSError:
        pass
    try:   # regla 632 (27-12-2026): el valor ya publicado que rige el próximo día hábil (pulso.json) manda sobre historia.json
        for i in json.load(open(os.path.join(datos, "pulso.json"), encoding="utf-8")).get("indicadores") or []:
            k, f = i.get("clave"), str(i.get("rige") or "")[:10]
            if k in RIGE and f and i.get("valor") is not None and str(i.get("fuente") or "").startswith("Banco Central"):
                bcch.setdefault(k, {})[f] = float(i["valor"])
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    try:
        for k, v in json.load(open(os.path.join(datos, "indicadores.json"), encoding="utf-8")).items():
            if isinstance(v, dict) and v.get("valor") is not None:
                mi[k] = (str(v.get("fecha") or "")[:10], float(v["valor"]))
    except (OSError, ValueError, TypeError):
        pass
    return bcch, mi


def tolerancia(dec):
    return 0.5 * 10 ** (-dec) + 1e-9


def revisar_cifras(h, bcch, mi, hoy, corregir=False):
    """B · DOS FUENTES → (html, graves, avisos, correcciones)."""
    graves, avisos, corr = [], [], []
    cambios = []   # regla 632: (valor viejo, valor nuevo) de las monedas corregidas, para el resto de la edición

    def tarjeta(m):
        nombre = H.unescape(m.group(2)).strip()
        if nombre not in CIFRAS:
            return m.group(0)
        serie, clave = CIFRAS[nombre]
        fecha = f"{m.group(7)}-{m.group(6)}-{m.group(5)}"
        v_ed, dec = num(m.group(3))
        if v_ed is None:
            graves.append(f"{nombre}: la tarjeta no trae un número («{m.group(3)}»)")
            return m.group(0)
        tol = tolerancia(dec)
        ofi = (bcch.get(serie) or {}) if serie else {}
        v_b = ofi.get(fecha)
        f_mi, v_mi = mi.get(clave, (None, None)) if clave else (None, None)
        tope = (dt.date.fromisoformat(hoy) + dt.timedelta(days=RIGE_DIAS)).isoformat() if serie in RIGE else hoy
        ultimo = max((f for f in ofi if f <= tope), default=None)
        if ultimo and ultimo > fecha and serie in RIGE and corregir:   # regla 632: se corrige solo, antes del correo
            nuevo = formatear(round(ofi[ultimo], dec), m.group(3))
            cambios.append((m.group(3).strip(), nuevo.strip()))
            corr.append(f"{nombre} {m.group(3).strip()} del {fecha} → {nuevo.strip()}, el último publicado por el Banco Central (rige el {ultimo})")
            g4, prev = m.group(4), max((f for f in ofi if f < ultimo), default=None)
            if prev and ofi[prev]:   # la variación de la tarjeta se recalcula contra el valor anterior del Banco Central
                var = (ofi[ultimo] / ofi[prev] - 1) * 100
                cls = "sube" if var > 0.005 else ("baja" if var < -0.005 else "")
                g4 = re.sub(r'<span class="kd[^"]*">[^<]*</span>',
                            f'<span class="kd {cls}">{"+" if var > 0.005 else ""}{var:.2f}%</span>'.replace(".", ","), g4)
            return m.group(1) + nuevo + g4 + f"{ultimo[8:10]}-{ultimo[5:7]}-{ultimo[:4]}"
        if ultimo and ultimo > fecha and serie not in ("utm",):
            graves.append(f"{nombre}: la edición trae el dato del {fecha} y el Banco Central ya publicó el del {ultimo} ({ofi[ultimo]})")
        verdad, fuente = (v_b, "Banco Central") if v_b is not None else ((v_mi, "mindicador.cl") if f_mi == fecha else (None, ""))
        if v_b is not None and f_mi == fecha and v_mi is not None and abs(round(v_mi, dec) - round(v_b, dec)) > tol:
            avisos.append(f"{nombre}: mindicador.cl dice {v_mi} y el Banco Central {v_b} para el {fecha}; manda el Banco Central")
        if verdad is None:
            avisos.append(f"{nombre} ({fecha}): sin segunda fuente para confirmarlo")
            return m.group(0)
        if abs(round(verdad, dec) - v_ed) <= tol:
            return m.group(0)
        nuevo = formatear(round(verdad, dec), m.group(3))
        if corregir:
            corr.append(f"{nombre} {m.group(3).strip()} → {nuevo.strip()} ({fecha}, {fuente})")
            return m.group(1) + nuevo + m.group(4) + f"{m.group(5)}-{m.group(6)}-{m.group(7)}"
        graves.append(f"{nombre}: la edición dice {m.group(3).strip()} y {fuente} {nuevo.strip()} para el {fecha}")
        return m.group(0)
    h = RX_KPI.sub(tarjeta, h)
    for viejo, nuevo in cambios:   # regla 632: el mismo valor viejo en «Hoy en 60 segundos», las monedas y los textos
        v_num, n_num = re.sub(r"^\$\s*", "", viejo), re.sub(r"^\$\s*", "", nuevo)
        h, n = re.subn(r"(\$\s?)" + re.escape(v_num) + r"(?![\d,])", lambda x: x.group(1) + n_num, h)
        if n:
            corr.append(f"{v_num} → {n_num} en {n} lugares más de la edición")
    # regla 385 (16-12-2026): la TPM vigente debe ser la misma en TODA la edición, no solo en la tarjeta de «En cifras». El 16-12 la ficha
    # «TPM» de «Proyección de tasas a 12 meses» quedó con 4,50 % (la de antes de la reunión del 15-12) y nadie lo vio.
    ofi_t = {f: v for f, v in (bcch.get("tpm") or {}).items() if f <= hoy}
    f_t = max(ofi_t, default=None)
    tpm_v = ofi_t[f_t] if f_t else None
    f_m, v_m = mi.get("tpm", (None, None))
    if v_m is not None and f_m and f_m <= hoy and (f_t is None or f_m > f_t):
        tpm_v = v_m
    if tpm_v is not None:
        def tpm_txt(m):
            v_ed, dec = num(m.group(2))
            if v_ed is None or abs(round(tpm_v, max(dec, 2)) - v_ed) <= tolerancia(max(dec, 2)):
                return m.group(0)
            nuevo = formatear(round(tpm_v, 2), m.group(2))
            if corregir:
                corr.append(f"TPM {m.group(2).strip()} → {nuevo.strip()} (TPM vigente al {hoy}, Banco Central)")
                return m.group(1) + nuevo + m.group(3)
            graves.append(f"TPM: la edición dice {m.group(2).strip()} y la vigente es {nuevo.strip()}")
            return m.group(0)
        h = re.sub(r'(<span class="ts-chip"><span>TPM</span><b>)([^<]*)(</b>)', tpm_txt, h)
        h = re.sub(r'(\bTPM )(\d{1,2},\d{1,2})( ?%)', tpm_txt, h)
    # regla 393 (17-12-2026): «La desocupación fue de 9,6% en junio-agosto de 2026…» (ficha del gobierno, copiada de un archivo fijo)
    # quedó vieja cuando el INE publicó agosto-octubre (10,0 %). Toda frase «desocupación fue de X% en <trimestre> de AAAA (…)» se
    # compara con el último trimestre publicado (mindicador.cl, tasa_desempleo) y se rehace con él.
    f_d, v_d = mi.get("tasa_desempleo", (None, None))
    if v_d is not None and re.match(r"^\d{4}-\d{2}", str(f_d or "")):
        anio_d, mes_d = int(f_d[:4]), int(f_d[5:7])
        tri = MESES_DES[(mes_d - 3) % 12] + "-" + MESES_DES[mes_d - 1]   # trimestre móvil: primer y último mes
        def des_txt(m):
            if m.group(2) == tri and m.group(3) == str(anio_d):
                v_ed, dec = num(m.group(1) + "%")
                if v_ed is not None and abs(round(v_d, 1) - v_ed) <= 0.05:
                    return m.group(0)
            nuevo = f"La desocupación fue de {formatear(round(v_d, 1), '0,0%').strip()} en {tri} de {anio_d} (INE)."
            if corregir:
                corr.append(f"Desocupación «{m.group(1)}% en {m.group(2)} de {m.group(3)}» → {nuevo} (último trimestre publicado)")
                return nuevo
            graves.append(f"Desocupación: la edición dice {m.group(1)}% en {m.group(2)} de {m.group(3)} y el INE ya publicó {tri} de {anio_d}")
            return m.group(0)
        h = re.sub(r"La desocupación fue de (\d{1,2},\d)% en ([a-z]+-[a-z]+) de (\d{4})[^<.(]*(?:\([^)]*\))?\.", des_txt, h)
    # la ficha «Dólar» de «Hoy en 60 segundos» debe decir lo mismo que la tarjeta del dólar
    t = re.search(r'<span class="kn">Dólar observado</span><span class="kv">([^<]*)</span>', h)
    c = re.search(r'(<span class="t60">Dólar</span><span class="v60">(?:<b>)?)([^<(]*)', h)
    if t and c:
        a, _ = num(t.group(1))
        b, dec = num(c.group(2))
        if a is not None and b is not None and abs(round(a, dec) - b) > tolerancia(dec):
            if corregir:
                nuevo = formatear(round(a, dec), c.group(2))
                h = h[:c.start(2)] + nuevo + h[c.end(2):]
                corr.append(f"Dólar en «Hoy en 60 segundos» {c.group(2).strip()} → {nuevo.strip()} (igual a la tarjeta)")
            else:
                graves.append(f"«Hoy en 60 segundos» dice dólar {c.group(2).strip()} y la tarjeta {t.group(1).strip()}")
    return h, graves, avisos, corr


MESES_DES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
AGUJA_BALAS = 5   # regla 49 (26-11-2026): «Lo que mueve la aguja hoy» lleva SIEMPRE 5 balas


def contrato_edicion(h):
    """Regla 185 (10-12-2026, Germán: «Corregir y verificar porqué los Auditores y el Centinela no están revisando adecuadamente y en
    detalle cada uno de los contenidos»). Lo que las reglas fijan con un número exacto se revisa con ese número. Lo usan la puerta
    (antes del envío), el centinela (sobre la edición publicada) y las pruebas. → lista de GRAVES (vacía si la edición cumple)."""
    g = []
    tres = re.search(r'<section class="tres">(.*?)</section>', h, re.S)
    balas = [re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<li>(.*?)</li>", tres.group(1), re.S)] if tres else []
    balas = [b for b in balas if len(b) > 20]
    if len(balas) != AGUJA_BALAS:
        g.append(f"«Lo que mueve la aguja hoy» trae {len(balas)} balas; deben ser {AGUJA_BALAS} (regla 49)")
    texto = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<[^>]+>", " ", h, flags=re.S)
    malos = sorted(set(re.findall(r"\w*(?:[\u00c2\u00c3][\u0080-\u00bf])+\w*", texto)))
    if malos:   # regla 187: tildes mal leídas a la vista del lector
        g.append(f"texto con tildes mal leídas en la edición: {', '.join(malos[:5])}")
    vistos = set()
    for b in balas:
        k = re.sub(r"\W+", " ", b.lower()).strip()[:60]
        if k in vistos:
            g.append(f"«Lo que mueve la aguja hoy» repite una bala: «{b[:70]}»")
        vistos.add(k)
        # «(La Tercera).», «(La Tercera). + La Discusión» o, regla 402, «(La Tercera (Pulso)).» (medio con sección entre paréntesis)
        m = re.search(r"\(((?:[^()]|\([^()]{1,30}\)){2,70})\)\.?(?:\s*\+\s*[^()]{2,120})?$", b)
        if not m or "%" in m.group(1) or not re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{2,}", m.group(1)):   # regla 214: «(−1,38%).» no es un medio
            g.append(f"«Lo que mueve la aguja hoy»: bala sin su medio entre paréntesis: «{b[:70]}»")
    return g


def secciones(h):
    return [re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in re.findall(r'<section class="sec[^"]*" id="[^"]+"[^>]*>\s*<h2[^>]*>(.*?)</h2>', h, re.S)]


# Regla 432 (20-12-2026). Germán: «si publicas algo como por ejemplo una feria, que esté vigente y no que ya haya ocurrido [...]
# sería un error gravísimo». Busca anuncios de algo que vendrá («este sábado 19», «hasta el 19 de diciembre», «próximo lunes 21»)
# cuya fecha ya pasó respecto del día de la edición. Las fechas de efemérides e historia no se tocan: solo frases que anuncian futuro.
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
         "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
DIAS = {"lunes": 0, "martes": 1, "miércoles": 2, "miercoles": 2, "jueves": 3, "viernes": 4, "sábado": 5, "sabado": 5, "domingo": 6}
RX_VENCE = re.compile(r"\b(este|esta|próximo|próxima|proximo|proxima|hasta el|hasta este|hasta el próximo)\s+"
                      r"(?:(lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)\s+)?(\d{1,2})"
                      r"(?:\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)(?:\s+de\s+(\d{4}))?)?", re.I)
PASADO = re.compile(r"\b(estuvo|estuvieron|recibió|recibieron|fue|fueron|cerró|cerraron|venció|terminó|terminaron|se realizó|se recibieron|evaluación)\b", re.I)
INSIGNIA = re.compile(r"\b(Cerrado|Cerrada|Abierta|Abierto|Próximo llamado|Permanente)\b")


def fecha_anunciada(hoy, dia, mes=None, semana=None):
    """La fecha más probable de un anuncio («sábado 19», «19 de diciembre») alrededor del día de la edición, o None si no calza."""
    cands = []
    for dm in (-1, 0, 1):
        y, m = hoy.year, hoy.month + dm
        if m < 1:
            y, m = y - 1, 12
        if m > 12:
            y, m = y + 1, 1
        if mes and m != mes:
            continue
        try:
            f = dt.date(y, m, dia)
        except ValueError:
            continue
        if semana is not None and f.weekday() != semana:
            continue
        cands.append(f)
    if mes and not cands:   # «hasta el 3 de enero» leído en diciembre, o un mes lejano
        y = hoy.year + (1 if mes < hoy.month - 6 else 0)
        try:
            cands = [dt.date(y, mes, dia)]
        except ValueError:
            return None
    return min(cands, key=lambda f: abs((f - hoy).days)) if cands else None


def eventos_vencidos(texto, hoy, cerrados=None):
    """→ lista de anuncios vencidos. Si se pasa `cerrados` (lista), ahí van los que están dentro de una ficha ya marcada «Cerrado»:
    no engañan (la insignia lo dice), pero conviene reescribirlos en pasado («estuvo abierta hasta…»)."""
    hoy = dt.date.fromisoformat(hoy) if isinstance(hoy, str) else hoy
    hall = []
    for m in RX_VENCE.finditer(texto):
        sem = DIAS.get((m.group(2) or "").lower())
        mes = MESES.get((m.group(4) or "").lower())
        if sem is None and mes is None:
            continue   # «este 19» suelto es ambiguo: no se marca
        antes = texto[max(0, m.start() - 90):m.start()]
        if PASADO.search(antes.split(".")[-1]):
            continue   # «estuvo abierta hasta…», «la evaluación fue hasta…»: ya está dicho en pasado
        if m.group(5):
            try:
                f = dt.date(int(m.group(5)), mes, int(m.group(3)))
            except ValueError:
                continue
        else:
            f = fecha_anunciada(hoy, int(m.group(3)), mes, sem)
        if not f or f >= hoy:
            continue
        ctx = texto[max(0, m.start() - 70):m.end() + 30].strip()
        linea = f"anuncia algo que ya pasó ({f.strftime('%d-%m-%Y')}): «…{ctx}…»"
        insignias = INSIGNIA.findall(texto[max(0, m.start() - 1500):m.start()])
        if cerrados is not None and insignias and insignias[-1].startswith("Cerrad"):
            cerrados.append(linea)
        else:
            hall.append(linea)
    return hall


def revisar(h, hoy, ayer=None, datos="datos", corregir=False):
    """→ veredicto {ok, bloquea[], graves[], avisos[], correcciones[]} y el html (corregido si corregir=True)."""
    bloquea, graves, avisos, corr = [], [], [], []
    if corregir:
        h, c1, a1 = L.limpiar(h, open(os.path.join(datos, "imacec.csv"), encoding="utf-8").read() if os.path.exists(os.path.join(datos, "imacec.csv")) else None)
        corr += c1
        avisos += a1
        try:   # 30-11-2026 (regla 83): el último día del mes, el horóscopo mensual ya es el del mes siguiente
            import horoscopo_mes as HM
            h, c3, a3 = HM.adelantar(h, dt.date.fromisoformat(hoy))
            corr += c3
            avisos += a3
        except Exception as ex:   # noqa: BLE001 · el horóscopo nunca puede impedir que la edición salga
            avisos.append(f"no pude adelantar el horóscopo del mes siguiente ({type(ex).__name__})")
        try:   # 30-11-2026 (regla 85): 15 tradiciones y su consenso, complementarias al horóscopo del diario
            import tradiciones as TR
            h, c4, a4 = TR.aplicar(h, dt.date.fromisoformat(hoy))
            corr += c4
            avisos += a4
        except Exception as ex:   # noqa: BLE001
            avisos.append(f"no pude agregar las 15 tradiciones del horóscopo ({type(ex).__name__})")
        try:   # 30-11-2026: croquis animado al pie de Economía (herramientas/croquis.py)
            import croquis as CQ
            h, c5, a5 = CQ.aplicar(h)
            corr += c5
            avisos += a5
        except Exception as ex:   # noqa: BLE001
            avisos.append(f"no pude agregar el croquis animado ({type(ex).__name__})")
        try:   # 01-12-2026 (regla 118): monedas sin día base y efeméride naval repetida (herramientas/ajustes_dia.py)
            import ajustes_dia as AD
            h, c6, a6 = AD.aplicar(h)
            corr += c6
            avisos += a6
        except Exception as ex:   # noqa: BLE001
            avisos.append(f"no pude aplicar los ajustes del día ({type(ex).__name__})")
    f = re.search(r'class="fecha-rep"><time datetime="(\d{4}-\d{2}-\d{2})"', h)
    try:   # regla 145 (04-12-2026): las tarjetas de «Hoy en 60 segundos» y el aire de las ciudades, después de los ajustes del día
        import ajustes_dia as _AD
        graves += [x for x in _AD.kpis60_faltantes(h) if corregir or "Onomástico" not in x]   # el onomástico lo agregan los ajustes
    except Exception as ex:   # noqa: BLE001
        avisos.append(f"no pude revisar «Hoy en 60 segundos» ({type(ex).__name__})")
    if not f:
        bloquea.append("la edición no trae su fecha")
    elif f.group(1) != hoy:
        bloquea.append(f"la edición publicada es del {f.group(1)}, no de hoy ({hoy})")
    tres = re.search(r'<section class="tres">(.*?)</section>', h, re.S)
    balas = [texto_visible(x).strip() for x in re.findall(r"<li>(.*?)</li>", tres.group(1), re.S)] if tres else []
    balas = [b for b in balas if len(b) > 20]
    if len(balas) < 3:
        bloquea.append(f"«Lo que mueve la aguja hoy» trae {len(balas)} balas (mínimo 3)")
    graves += contrato_edicion(h)   # regla 185: lo que fijan las reglas se revisa contra su número exacto, no contra un mínimo viejo
    for b in balas:
        for rx in INTERNOS:
            if re.search(rx, b):
                bloquea.append(f"texto interno o roto en «Lo que mueve la aguja hoy»: «{b[:80]}»")
                break
    sec = secciones(h)
    numeradas = [s for s in sec if re.match(r"^\d+\.", s)]
    if len(numeradas) < 22:
        graves.append(f"la edición trae {len(numeradas)} secciones numeradas (deben ser 22)")
    if ayer:
        hoy_n = {re.sub(r"^\d+\.\s*", "", s) for s in sec}
        for s in secciones(ayer):
            if re.sub(r"^\d+\.\s*", "", s) not in hoy_n:
                graves.append(f"falta la sección «{s}», que estaba en la edición anterior")
    # 02-12-2026 (regla 130, Germán: «Los "Indicadores económicos" están incompletos, faltan varios..... Esto es un error gravisimo de las
    # auditorías y del centinela»): las 11 tarjetas deben estar; si falta alguna (y no se pudo completar con el dato oficial) es GRAVE.
    try:
        import ajustes_dia as AD
        i9 = h.find('id="indicadores"')
        kn = {AD._clave_ind(x) for x in re.findall(r'<span class="kn">([^<]*)</span>', h[i9:h.find("</section>", i9)])} if i9 >= 0 else None
        faltan9 = [k for k in AD.IND_ORDEN if k not in kn] if kn is not None else []   # sin la sección, ya avisa el conteo de secciones
        if faltan9:
            graves.append(f"«9. Indicadores económicos» trae {11 - len(faltan9)} de 11 tarjetas; faltan: {', '.join(faltan9)}")
    except Exception as ex:   # noqa: BLE001
        avisos.append(f"no pude contar los indicadores ({type(ex).__name__})")
    graves += [x for x in avisos if x.startswith("GRAVE")]
    avisos = [x for x in avisos if not x.startswith("GRAVE")]
    bcch, mi = cargar_oficiales(datos)
    h, g2, a2, c2 = revisar_cifras(h, bcch, mi, hoy, corregir)
    graves += g2
    avisos += a2
    corr += c2
    vis = texto_visible(h.split('<script id="trMapa">')[0])
    for rx in INTERNOS:
        hall = re.findall(rf".{{0,50}}{rx}.{{0,40}}", vis)
        if hall:
            graves.append(f"texto interno o roto en la edición («{hall[0].strip()[:90]}»)" + (f" y {len(hall) - 1} más" if len(hall) > 1 else ""))
    cerrados = []
    for x in eventos_vencidos(vis, hoy, cerrados)[:8]:   # regla 432: nada vencido se anuncia como si viniera
        graves.append("evento vencido: " + x)
    for x in cerrados[:5]:
        avisos.append("ficha «Cerrado» con texto en futuro (reescribir en pasado): " + x)
    ver = {"fecha": hoy, "generado": dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).isoformat(timespec="minutes"),
           "ok": not bloquea and not graves, "envio": "bloqueado" if bloquea else "permitido",
           "bloquea": bloquea, "graves": graves, "avisos": avisos, "correcciones": corr}
    return ver, h


def cobertura_con_tendencia(h, hoy, datos="datos"):
    """Regla 732: noticias con dos o más medios y fuentes sanas del directorio, con los últimos 14 días (para el Panel)."""
    try:
        import ajustes_dia
        c = ajustes_dia.cobertura_fuentes(h)
    except Exception:   # noqa: BLE001 · el indicador nunca bota la puerta
        return {}
    try:
        c["sanas"] = int(json.load(open(os.path.join(datos, "fuentes-directorio.json"), encoding="utf-8")).get("total") or 0)
    except (OSError, ValueError):
        c["sanas"] = 0
    try:
        hist = json.load(open(os.path.join(datos, "puerta.json"), encoding="utf-8")).get("fuentes", {}).get("historia") or []
    except (OSError, ValueError, AttributeError):
        hist = []
    hist = [x for x in hist if isinstance(x, list) and len(x) == 3 and x[0] != hoy] + [[hoy, c["pct"], c["sanas"]]]
    c["historia"] = sorted(hist)[-14:]
    return c


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 3
    op = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    hoy = op("--hoy") or dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
    try:
        from zoneinfo import ZoneInfo
        hoy = op("--hoy") or dt.datetime.now(ZoneInfo("America/Santiago")).date().isoformat()
    except Exception:   # noqa: BLE001
        pass
    try:
        h = open(argv[0], encoding="utf-8").read()
    except OSError:
        h = ""
    ayer = None
    if op("--ayer") and os.path.exists(op("--ayer")) and os.path.getsize(op("--ayer")) > 1000:
        ayer = open(op("--ayer"), encoding="utf-8").read()
    if len(h) < 1000:
        ver = {"fecha": hoy, "ok": False, "envio": "bloqueado", "bloquea": ["no hay edición completa de hoy"], "graves": [], "avisos": [], "correcciones": []}
    else:
        ver, h2 = revisar(h, hoy, ayer, op("--datos", "datos"), corregir=bool(op("--corregir")))
        if op("--corregir"):
            open(op("--corregir"), "w", encoding="utf-8").write(h2)
    if op("--json") and len(h) >= 1000:
        ver["fuentes"] = cobertura_con_tendencia(h2 if op("--corregir") else h, hoy, op("--datos", "datos"))   # regla 732
    if op("--json"):
        json.dump(ver, open(op("--json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"PUERTA {hoy} · envío {ver['envio'].upper()} · {len(ver['bloquea'])} bloquean · {len(ver['graves'])} graves · {len(ver['avisos'])} avisos · {len(ver['correcciones'])} correcciones")
    for k, pre in (("bloquea", "BLOQUEA"), ("graves", "GRAVE  "), ("correcciones", "CORRIGE"), ("avisos", "AVISO  ")):
        for x in ver[k]:
            print(pre, x)
    return 2 if ver["bloquea"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
