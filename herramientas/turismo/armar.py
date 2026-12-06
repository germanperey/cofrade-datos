#!/usr/bin/env python3
"""Arma la sección «Turismo, recorriendo Chile» (Cofrade News) desde g1..g4.json → turismo-recorriendo-chile.html"""
import glob, html, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import mapa as MAPA

E = lambda s: html.escape(str(s), quote=True)
CIUDADES = []
for f in sorted(glob.glob(AQUI + "/g[1-4].json")):
    CIUDADES += json.load(open(f, encoding="utf-8"))
try:   # deportes típicos (pedido de Germán, 22:38), con sus fuentes
    _D = json.load(open(AQUI + "/deportes.json", encoding="utf-8"))
    for c in CIUDADES:
        k = next((x for x in _D if x.split(" (")[0] == c["ciudad"].split(" (")[0]), None)
        if k:
            c["deportes"] = _D[k].get("deportes") or []
            vistas = {f["url"] for f in c.get("fuentes", [])}
            c["fuentes"] = c.get("fuentes", []) + [f for f in _D[k].get("fuentes", []) if f["url"] not in vistas]
except OSError:
    pass

ICO = {  # trazos simples propios (24x24)
    "geografia": '<path d="M3 19l6-10 4 6 3-4 5 8z"/><circle cx="17" cy="6" r="2"/>',
    "atracciones": '<path d="M4 20h16M6 20v-8M10 20v-8M14 20v-8M18 20v-8M3 12h18L12 5z"/>',
    "recomendados": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    "imperdibles": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
    "gastronomia": '<path d="M4 12h16a8 8 0 0 1-16 0zM12 4v4M8 5v3M16 5v3"/>',
    "artesania": '<path d="M8 4h8l-1 4a6 6 0 0 1 3 5c0 4-3 7-6 7s-6-3-6-7a6 6 0 0 1 3-5z"/><path d="M7 13h10"/>',
    "fiestas": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    "epoca": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "hospedaje": '<path d="M3 20V9l9-5 9 5v11M3 20h18M9 20v-6h6v6"/>',
    "costo": '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 9v6M18 9v6"/>',
    "deportes": '<circle cx="12" cy="12" r="9"/><path d="M12 3c3 3 3 15 0 18M3 12h18M5.6 5.6c4 2.5 8.8 2.5 12.8 0M5.6 18.4c4-2.5 8.8-2.5 12.8 0"/>',
    "moverse": '<rect x="3" y="10" width="18" height="7" rx="2"/><path d="M5 10l2-4h10l2 4M7 17v2M17 17v2"/><circle cx="7.5" cy="13.5" r="1"/><circle cx="16.5" cy="13.5" r="1"/>',
    "como_llegar": '<path d="M5 20c3-6 11-4 14-16"/><circle cx="5" cy="20" r="1.5"/><circle cx="19" cy="4" r="1.5"/>',
}
CATS = [("geografia", "Características geográficas"), ("atracciones", "Principales atracciones"), ("imperdibles", "Imperdibles"),
        ("recomendados", "Lo que más recomiendan los viajeros"),
        # 05-12-2026 22:16 (Germán, captura con «AQUÍ»: «Corregir la ubicación de este texto»): «Cómo llegar» llena el espacio junto a
        # «Lo que más recomiendan los viajeros» en vez de quedar sola al final; la grilla además rellena huecos (grid-auto-flow: dense).
        ("como_llegar", "Cómo llegar"),
        ("gastronomia", "Gastronomía de la zona"), ("artesania", "Artesanía"), ("fiestas", "Fiestas y tradiciones"), ("deportes", "Deportes típicos y aventura"),
        ("hospedaje", "Dónde alojar"), ("moverse", "Cómo moverse"), ("epoca", "Mejor época para ir")]
ZONAS = ["Norte Grande", "Norte Chico", "Centro", "Sur", "Austral", "Insular"]


def svg(k):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICO[k]}</svg>'


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return "".join(c if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


def bloque(c, k, t):
    if k == "recomendados":   # 05-12-2026 (Germán: «agregar cuáles son los lugares que los Turistas más recomiendan de Chile (al visitar cada ciudad)»)
        r = (RECO.get("ciudades") or {}).get(_clave(RECO.get("ciudades"), c["ciudad"]) or "", {}) or {}
        if not r.get("lugares"):
            return ""
        return (f'<div class="tur-cat tur-{k}"><h4>{svg(k)}<span>{t}</span></h4><ol class="tur-reco">{"".join(f"<li>{E(x)}</li>" for x in r["lugares"])}</ol>'
                f'<p class="tur-fuente">Según las opiniones de viajeros en <a href="{E(r["url"])}" target="_blank" rel="noopener">Tripadvisor</a>, consultado el 05-12-2026.</p></div>')
    v = c.get(k)
    if not v:
        return ""
    def li(x):
        for et in ("Tradicional: ", "Aventura: "):
            if str(x).startswith(et):
                return f'<li><span class="tur-et tur-et-{et[:3].lower()}">{et[:-2]}</span> {E(str(x)[len(et):])}</li>'
        return f"<li>{E(x)}</li>"
    cuerpo = f'<ul>{"".join(li(x) for x in v)}</ul>' if isinstance(v, list) else f"<p>{E(v)}</p>"
    ancho = " tur-ancho" if k in ("atracciones", "gastronomia", "deportes") else ""
    return f'<div class="tur-cat tur-{k}{ancho}"><h4>{svg(k)}<span>{t}</span></h4>{cuerpo}</div>'


# ---------- Tarifas (pedido de Germán, 22:40): costo diario promedio por persona según alojamiento y transporte ----------
def _cargar(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
TA, TT = _cargar(AQUI + "/tarifas_aloj.json"), _cargar(AQUI + "/tarifas_transp.json")
SUP = {"bus": 2, "colectivo": 2, "taxi_km": 5, "taxi_viajes": 2, "auto_personas": 2, "hab_personas": 2}


def _clave(d, ciudad):
    base = ciudad.split(" (")[0]
    return next((k for k in (d or {}) if k.split(" (")[0] == base), None)


def _conv(orig):   # «161 USD» → « (161 USD, en pesos con el dólar del Banco Central del 04-12-2026)»; en pesos no se dice nada
    v, m = orig.split()
    v = v.rstrip("0").rstrip(".") if "." in v else v
    return "" if m == "CLP" else f" ({v.replace('.', ',')} {m}, en pesos con el {'dólar' if m == 'USD' else 'euro'} del Banco Central del 04-12-2026)"


def _pesos(n):
    return "$" + f"{int(round(n)):,}".replace(",", ".")


TR = _cargar(AQUI + "/tarifas_ref.json")
TN = _cargar(AQUI + "/tarifas_niveles.json")
TE = _cargar(AQUI + "/tarifas_estrellas.json")
RECO = _cargar(AQUI + "/recomendados.json")   # 05-12-2026: lo que más recomiendan los viajeros (Tripadvisor)   # 05-12-2026: promedio de hoteles de 3, 4 y 5 estrellas (Skyscanner)
TC = _cargar(AQUI + "/tarifas_comida.json")   # 05-12-2026: precios publicados de comidas (Numbeo) por ciudad y promedio nacional


def comida(c):
    """→ lista de (etiqueta, valor por persona al día, supuesto, url, tipo). Germán, 05-12-2026: «Al costo diario faltó calcular el valor
    promedio por "Alimentación"». Sin desayuno (suele venir con el alojamiento)."""
    cc = TC.get("ciudades") or {}
    d = cc.get(_clave(cc, c["ciudad"]) or "") or {}
    nac = ""
    if not ((d.get("economico") or {}).get("valor") and (d.get("medio2") or {}).get("valor")):
        d, nac = TC.get("nacional") or {}, " (promedio de Chile, sin dato de la ciudad)"
    e, m = (d.get("economico") or {}).get("valor"), (d.get("medio2") or {}).get("valor")
    if not (e and m):
        return []
    u = (d.get("fuente") or {}).get("url", "")
    f = f"Numbeo{nac}: comida en restaurante económico {_pesos(e)}; comida para 2 en restaurante de gama media, 3 platos, {_pesos(m)}"
    return [("Económica", 2 * e, f"almuerzo y cena en restaurante económico, sin desayuno; {f}", u, "estimación"),
            ("Media", e + m / 2, f"una comida en restaurante económico y una de 3 platos en restaurante de gama media (la mitad de la cuenta para 2), sin desayuno; {f}", u, "estimación"),
            ("Alta", m, f"almuerzo y cena de 3 platos en restaurante de gama media (la mitad de la cuenta para 2, dos veces), sin desayuno; {f}", u, "estimación")]   # 05-12-2026: cama en albergue y hotel de 4 estrellas por ciudad


def _prom(x):
    if not isinstance(x, dict):
        return None
    if x.get("valor"):
        return float(x["valor"])
    if x.get("min") and x.get("max"):
        return (float(x["min"]) + float(x["max"])) / 2
    return float(x["min"] or x["max"]) if (x.get("min") or x.get("max")) else None


def opciones(c):
    """→ (alojamientos, transportes): listas de (etiqueta, valor por persona al día, supuesto, url de la fuente, tipo)."""
    al, tr = [], []
    ca = (TA.get("ciudades") or {}).get(_clave(TA.get("ciudades"), c["ciudad"]) or "", {}) or {}
    reg = (TA.get("regiones") or {}).get(ca.get("region") or c.get("region"), {}) or {}
    f_ine = ((TA.get("fuentes") or [{}])[0] or {}).get("url", "")
    import re as _re
    per = _re.split(r"\s*\(", TA.get("periodo", ""))[0]
    te = (TE.get("ciudades") or {}).get(_clave(TE.get("ciudades"), c["ciudad"]) or "", {}) or {}
    if ca.get("destino_ine"):
        al.append((f"Hotel o similar, promedio del destino (INE, {per})", ca["destino_ine"] / SUP["hab_personas"], "tarifa por habitación dividida entre 2 personas", f_ine, "oficial"))
    elif reg.get("adr_total"):
        # 05-12-2026 (Germán: «podrías mostrar el valor más económico (por ejemplo: valor promedio en Hostales o Camping), el valor promedio y el
        # valor más alto (... Hoteles de 4 a 5 estrellas)»): de lo más barato a lo más caro; el promedio oficial queda elegido de entrada.
        nv = (TN.get("ciudades") or {}).get(_clave(TN.get("ciudades"), c["ciudad"]) or "", {}) or {}
        nac = TA.get("nacional") or {}; pc = nac.get("por_clase") or {}
        if nv.get("economico"):
            e = nv["economico"]
            al.append(("Albergue (cama), desde", e["clp"], "cama en albergue o dormitorio compartido, precio por persona y noche publicado" + _conv(e["original"]), e["fuente"]["url"], "estimación"))
        if pc.get("Otros") and nac.get("adr_total"):
            al.append(("Hostal o cabaña", reg["adr_total"] * pc["Otros"] / nac["adr_total"] / SUP["hab_personas"], f"cálculo con datos INE: promedio de la región ajustado por la diferencia nacional entre hostales, cabañas y similares y el total ({per}); tarifa por habitación dividida entre 2 personas", f_ine, "estimación"))
        al.append(("Promedio de la región (INE)", reg["adr_total"] / SUP["hab_personas"], f"promedio de todos los alojamientos de la región (INE, {per}); tarifa por habitación dividida entre 2 personas", f_ine, "oficial"))
        if pc.get("Hotel") and nac.get("adr_total"):
            al.append(("Hotel o apart-hotel", reg["adr_total"] * pc["Hotel"] / nac["adr_total"] / SUP["hab_personas"], f"cálculo con datos INE: promedio de la región ajustado por la diferencia nacional entre hoteles y el total ({per}); tarifa por habitación dividida entre 2 personas", f_ine, "estimación"))
        if nv.get("alto4") and not te.get("e4"):
            a = nv["alto4"]
            al.append(("Hotel 4 estrellas", a["clp"] / SUP["hab_personas"], "promedio publicado por noche" + _conv(a["original"]) + "; tarifa por habitación dividida entre 2 personas", a["fuente"]["url"], "estimación"))
    for cp in (ca.get("camping_conaf") or []):
        if cp.get("por_persona"):
            al.append((f"Camping CONAF · {cp.get('lugar', '')}", cp["por_persona"], "tarifa por persona y noche", "https://www.conaf.cl", "oficial"))
    rf = (TR.get("ciudades") or {}).get(_clave(TR.get("ciudades"), c["ciudad"]) or "", {}) or {}
    url = lambda x: ((x or {}).get("fuente") or {}).get("url", "")
    def ref_al(k, et, div, sup):
        v = _prom(rf.get(k))
        if v:
            d = div(rf[k]) if callable(div) else div
            al.append((et, v / d, sup + (f"; {rf[k].get('nota_pub') or rf[k]['nota']}" if rf[k].get("nota") else ""), url(rf[k]), "estimación"))
    if not te.get("e3"):
        ref_al("hotel3_doble", "Hotel de 3 estrellas", 2, "habitación doble dividida entre 2 personas")
    # 05-12-2026 (Germán: «cuando existan Hoteles deberás mostrar todas las opciones de Alojamiento que tenga cada ciudad y los
    # precio promedio (para Hoteles: 3 estrellas, 4 estrellas y 5 estrellas)»).
    for k, n in (("e3", 3), ("e4", 4), ("e5", 5)):
        if te.get(k):
            al.append((f"Hotel {n} estrellas", te[k]["clp"] / SUP["hab_personas"],
                       "promedio por habitación y noche publicado por Skyscanner el 05-12-2026, dividido entre 2 personas", te[k]["url"], "estimación"))
    ref_al("hostal_persona", "Hostal o residencial", 1, "por persona y noche")
    ref_al("cabana_noche", "Cabaña", lambda x: float(x.get("personas") or 4), "precio por cabaña dividido entre sus ocupantes")
    ref_al("camping_persona", "Camping", 1, "por persona y noche")
    ct = (TT.get("ciudades") or {}).get(_clave(TT.get("ciudades"), c["ciudad"]) or "", {}) or {}
    g = lambda k: (ct.get(k) or {}) if isinstance(ct.get(k), dict) else {}
    def transp(k, et, mult, sup, divisor=1):
        if g(k).get("valor"):
            tipo = "anunciado" if "anunci" in str(g(k).get("nota", "")).lower() else "oficial"
            tr.append((et, g(k)["valor"] * mult / divisor, sup + (f"; {g(k).get('nota_pub') or g(k)['nota']}" if g(k).get("nota") else ""), url(g(k)), tipo))
            return
        v = _prom(rf.get(k))
        if v:
            tr.append((et, v * mult / divisor, sup + (f"; {rf[k].get('nota_pub') or rf[k]['nota']}" if rf[k].get("nota") else ""), url(rf[k]), "estimación"))
    transp("bus", "Bus urbano", SUP["bus"], f"{SUP['bus']} viajes al día")
    transp("colectivo", "Colectivo", SUP["colectivo"], f"{SUP['colectivo']} viajes al día")
    transp("taxi_viaje_centro", "Taxi", SUP["taxi_viajes"], f"{SUP['taxi_viajes']} viajes cortos en la ciudad")
    transp("rent_a_car_dia", "Rent a car (auto pequeño)", 1, "precio diario entre 2 personas, sin combustible", SUP["auto_personas"])
    transp("ferry", "Transbordador (pasajero)", 2, "ida y vuelta")
    tr.append(("A pie", 0, "el centro se recorre caminando", "", ""))
    al.sort(key=lambda x: x[1])   # de lo más barato a lo más caro
    return al, tr


def calculadora(c):
    al, tr = opciones(c)
    if not al and len(tr) <= 1:
        return ""
    s = slug(c["ciudad"])
    TIPO = lambda x: f" · {x}" if x else ""
    pref = next((i for i, x in enumerate(al) if x[4] == "oficial"), 0)   # de entrada, el promedio oficial
    oa = "".join(f'<option value="{int(round(v))}" data-n="{E(n)}" data-f="{E(f)}"{" selected" if i == pref else ""}>{E(t)}{TIPO(k)} · {_pesos(v)}</option>' for i, (t, v, n, f, k) in enumerate(al)) or '<option value="" data-n="sin dato oficial">Sin dato oficial para esta ciudad</option>'
    co = comida(c)
    ofc = "".join(f'<option value="{int(round(v))}" data-n="{E(n)}" data-f="{E(f)}"{" selected" if i == 1 else ""}>{E(t)}{TIPO(k)} · {_pesos(v)}</option>' for i, (t, v, n, f, k) in enumerate(co))
    ot = "".join(f'<option value="{int(round(v))}" data-n="{E(n)}" data-f="{E(f)}">{E(t)}{TIPO(k)}</option>' for t, v, n, f, k in tr)
    lnk = lambda t, f: f'<a href="{E(f)}" target="_blank" rel="noopener">{E(t)}</a>' if f else E(t)
    filas = "".join(f'<tr><td>{lnk(t, f)}</td><td class="num">{_pesos(v)}</td><td><span class="tur-tipo tur-tipo-{"of" if k == "oficial" else "es"}">{E(k)}</span></td><td class="nota">{E(n)}</td></tr>' for t, v, n, f, k in al + [x for x in tr if x[1]] + [(f'Alimentación {x[0].lower()}',) + x[1:] for x in co])
    return (f'<div class="tur-cat tur-costo tur-ancho"><h4>{svg("costo")}<span>Costo diario promedio por persona</span></h4>'
            + (f'<p class="tur-rango"><span>Alojamiento por persona y noche:</span> <b><span>desde</span> {_pesos(min(x[1] for x in al))}</b> · <span>promedio</span> {_pesos(al[pref][1])} · <b><span>hasta</span> {_pesos(max(x[1] for x in al))}</b></p>' if len(al) > 1 else '')
            + f'<div class="tur-sel"><label>Alojamiento<select id="tca-{s}" class="tur-ca">{oa}</select></label>'
            f'<label>Transporte<select id="tct-{s}" class="tur-ct">{ot}</select></label>'
            + (f'<label>Alimentación<select id="tcf-{s}" class="tur-cf">{ofc}</select></label>' if co else '') + '</div>'
            + f'<table class="tur-tabla"><tbody><tr><th scope="row">Alojamiento</th><td class="num tur-va">-</td></tr>'
            f'<tr><th scope="row">Transporte</th><td class="num tur-vt">-</td></tr>'
            + ('<tr><th scope="row">Alimentación</th><td class="num tur-vf">-</td></tr>' if co else '')
            + f'<tr class="tur-tot"><th scope="row">Total diario por persona</th><td class="num tur-vtot" aria-live="polite">-</td></tr></tbody></table>'
            f'<p class="tur-cnota"></p>'
            f'<details class="tur-ref"><summary>Ver todas las tarifas de referencia</summary><table class="tur-tabla"><thead><tr><th>Concepto</th><th>Por persona al día</th><th>Dato</th><th>Supuesto</th></tr></thead><tbody>{filas}</tbody></table></details>'
            f'<p class="tur-aviso">En pesos chilenos. «Oficial»: INE o autoridad de transporte. «Estimación»: precio publicado por prensa, guías o sitios de viaje, o cálculo con datos del INE, sin respaldo oficial (el detalle va en «Supuestos»). La alimentación se calcula con precios publicados en Numbeo, sin desayuno. No incluye entradas y cambia según la temporada.</p></div>')

MAPAS = _cargar(AQUI + "/mapas.json")


def mapa_de(c):
    k = _clave(MAPAS, c["ciudad"])
    return MAPA.svg_mapa(c["ciudad"].split(" (")[0], MAPAS.get(k) if k else None, c.get("imperdibles") or [], c.get("atracciones") or [], zona=c.get("zona") or "Centro") if k else ""


def ficha(i, c):
    s = slug(c["ciudad"])
    fuentes = "".join(f'<li><a href="{E(f["url"])}" target="_blank" rel="noopener">{E(f["titulo"])}</a></li>' for f in c.get("fuentes", []))
    return (f'<article class="tur-ficha" id="tur-{s}" data-i="{i}" data-zona="{E(c["zona"])}" role="tabpanel" aria-labelledby="turb-{s}" tabindex="-1">'
            f'<header class="tur-cab"><p class="tur-zona">{E(c["zona"])} · {E(c["region"])}</p><h3>{E(c["ciudad"])}</h3><p class="tur-lema">{E(c["lema"])}</p></header>'
            f'{mapa_de(c)}<div class="tur-grid">{"".join(bloque(c, k, t) for k, t in CATS)}{calculadora(c)}</div>'
            f'<details class="tur-fuentes"><summary>Fuentes de {E(c["ciudad"])}</summary><ul>{fuentes}</ul></details></article>')


def seccion(fragmento=False):
    botones = "".join(f'<button type="button" role="tab" class="tur-b" id="turb-{slug(c["ciudad"])}" aria-controls="tur-{slug(c["ciudad"])}" data-i="{i}" data-zona="{E(c["zona"])}" aria-selected="false" tabindex="-1">{E(c["ciudad"])}</button>'
                      for i, c in enumerate(CIUDADES))
    zonas = '<button type="button" class="tur-z" data-z="" aria-pressed="true">Todo Chile</button>' + "".join(
        f'<button type="button" class="tur-z" data-z="{z}" aria-pressed="false">{z}</button>' for z in ZONAS if any(c["zona"] == z for c in CIUDADES))
    cab = '<div id="turismo" class="tur">' if fragmento else '<section id="turismo" class="tur" aria-labelledby="tur-t">\n<h2 id="tur-t">Turismo, recorriendo Chile</h2>'
    return cab + f'''
<p class="tur-intro">Cada día, una ciudad de norte a sur: su geografía, lo que hay que ver, lo que se come, sus deportes y lo que hacen sus artesanos. También qué tipos de alojamiento hay y cómo moverse (rent a car, buses, transbordadores). Solo lugares públicos y tradiciones, sin nombrar empresas ni recomendaciones pagadas.</p>
<div class="tur-zonas" role="group" aria-label="Zona">{zonas}</div>
<div class="tur-nav"><button type="button" class="tur-flecha" data-d="-1" aria-label="Ciudad anterior">‹</button>
<div class="tur-bs" role="tablist" aria-label="Ciudades de norte a sur">{botones}</div>
<button type="button" class="tur-flecha" data-d="1" aria-label="Ciudad siguiente">›</button></div>
<p class="tur-hoy" aria-live="polite"></p>
{"".join(ficha(i, c) for i, c in enumerate(CIUDADES))}
<p class="tur-nota">Datos de fuentes oficiales (Sernatur, CONAF, Consejo de Monumentos Nacionales, INE, municipios y gobiernos regionales) y, como apoyo, Wikipedia, prensa y guías de viaje; cada ciudad muestra sus fuentes. La clasificación por estrellas es voluntaria en Chile. Distancias, tiempos y precios son referenciales.</p>
''' + ("</div>" if fragmento else "</section>")


CSS = """
.tur{margin:28px 0;font-family:var(--sans)}
.tur h2{margin:0 0 8px;font-family:var(--serif);font-size:22px;display:inline-block;padding-bottom:3px;border-bottom:3px solid var(--oro)}
.tur-intro{margin:6px 0 14px;color:var(--tinta2);font-size:15.5px;line-height:1.55;max-width:70ch}
.tur-zonas{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.tur-z{font:inherit;font-size:13px;padding:6px 12px;min-height:34px;border-radius:999px;border:1px solid var(--linea);background:transparent;color:var(--tinta2);cursor:pointer}
.tur-z[aria-pressed=true]{background:var(--tinta);color:var(--papel);border-color:var(--tinta)}
.tur-nav{display:flex;align-items:center;gap:6px}
.tur-bs{display:flex;gap:6px;overflow-x:auto;scroll-snap-type:x mandatory;padding:4px 2px 8px;flex:1;scrollbar-width:thin}
.tur-b{font:inherit;font-size:14px;font-weight:600;white-space:nowrap;scroll-snap-align:start;padding:8px 14px;min-height:40px;border-radius:10px;border:1px solid var(--linea);background:var(--card);color:var(--tinta);cursor:pointer}
.tur-b[aria-selected=true]{border-color:var(--oro);box-shadow:inset 0 -3px 0 var(--oro)}
.tur-b[hidden]{display:none}
.tur-flecha{flex:0 0 40px;height:40px;border-radius:50%;border:1px solid var(--linea);background:var(--card);color:var(--tinta);font-size:22px;line-height:1;cursor:pointer}
.tur-z:focus-visible,.tur-b:focus-visible,.tur-flecha:focus-visible,.tur-ficha:focus-visible{outline:3px solid var(--oro);outline-offset:2px}
.tur-hoy{margin:6px 0 10px;font-size:13px;color:var(--gris)}
.tur-ficha{background:var(--card);border:1px solid var(--linea);border-radius:14px;padding:20px 22px;margin:0 0 14px}
.js-tur .tur-ficha{display:none}.js-tur .tur-ficha.activa{display:block;animation:turIn .35s ease-out}
@keyframes turIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.js-tur .tur-ficha.activa{animation:none}}
.tur-cab{border-bottom:1px solid var(--linea);padding-bottom:12px;margin-bottom:14px}
.tur-zona{margin:0;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--oro);font-weight:700}
.tur-cab h3{margin:4px 0 4px;font-family:var(--serif);font-size:30px;line-height:1.1;color:var(--tinta)}
.tur-lema{margin:0;font-family:var(--serif);font-style:italic;font-size:17px;color:var(--tinta2)}
.tur-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));grid-auto-flow:row dense;gap:12px}
.tur-cat{border:1px solid var(--linea);border-radius:12px;padding:12px 14px;background:var(--papel)}
.tur-cat h4{display:flex;align-items:center;gap:8px;margin:0 0 6px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--tinta)}
.tur-cat h4 svg{width:22px;height:22px;flex:0 0 22px;color:var(--oro)}
.tur-reco{margin:0;padding-left:22px}.tur-reco li{margin:3px 0;font-size:14.5px;line-height:1.45;color:var(--tinta2)}.tur-reco li::marker{color:var(--oro);font-weight:700}.tur-fuente{margin-top:10px!important;font-size:12.5px!important;color:var(--gris)!important}.tur-cat ul{margin:0;padding-left:18px}.tur-cat li{margin:3px 0;font-size:14.5px;line-height:1.45;color:var(--tinta2)}
.tur-cat p{margin:0;font-size:14.5px;line-height:1.5;color:var(--tinta2)}
.tur-et{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:1px 7px;border-radius:999px;margin-right:2px;vertical-align:1px}
.tur-et-tra{background:rgba(184,137,43,.15);color:var(--tinta)}.tur-et-ave{background:rgba(30,123,79,.15);color:var(--tinta)}
@media (min-width:820px){.tur-ancho{grid-column:span 2}.tur-costo{grid-column:1/-1}}
.tur-imperdibles{border-color:var(--oro);background:linear-gradient(180deg,rgba(184,137,43,.08),transparent)}
.tur-costo{background:var(--card)}.tur-sel{display:flex;flex-wrap:wrap;gap:10px;margin:4px 0 10px}.tur-sel label{display:flex;flex-direction:column;gap:4px;font-size:12.5px;color:var(--gris);flex:1 1 220px}
.tur-sel select{width:100%;max-width:100%;text-overflow:ellipsis;font:inherit;font-size:14.5px;padding:8px 10px;min-height:40px;border-radius:8px;border:1px solid var(--linea);background:var(--papel);color:var(--tinta)}
.tur-tabla{width:100%;border-collapse:collapse;font-size:14.5px}.tur-tabla th,.tur-tabla td{padding:7px 6px;border-bottom:1px solid var(--linea);text-align:left;color:var(--tinta2);font-weight:400}
.tur-tabla thead th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--gris)}.tur-tabla .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.tur-tot th,.tur-tot td{font-weight:700;color:var(--tinta);border-bottom:2px solid var(--oro)}.tur-tabla .nota{font-size:12.5px;color:var(--gris)}
.tur-tipo{font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;white-space:nowrap}.tur-tipo-of{background:rgba(30,123,79,.15)}.tur-tipo-es{background:rgba(184,137,43,.18)}
.tur-rango{margin:2px 0 10px;font-size:14.5px}.tur-rango b{color:var(--tinta)}.tur-cnota,.tur-aviso{font-size:12.5px;color:var(--gris);margin:6px 0 0}.tur-cnota{margin-top:18px}.tur-cat p.tur-cnota{margin-top:18px}.tur-cnota b{color:var(--tinta2);font-weight:700}.tur-ref{margin-top:8px;font-size:13.5px}.tur-ref summary{cursor:pointer;color:var(--tinta2)}
.tur-fuentes{margin-top:12px;font-size:13px;color:var(--gris)}.tur-fuentes summary{cursor:pointer}
.tur-fuentes a{color:var(--tinta2)}
.tur-nota{font-size:12.5px;color:var(--gris);margin:4px 0 0}
@media (max-width:560px){.tur-ficha{padding:16px 14px}.tur-cab h3{font-size:26px}.tur-grid{grid-template-columns:1fr}.tur-flecha{display:none}}
@media print{.tur-zonas,.tur-nav,.tur-hoy{display:none}.js-tur .tur-ficha{display:block!important;break-inside:avoid}}
"""

JS = r"""(function(){var S=document.getElementById('turismo');if(!S)return;S.classList.add('js-tur');
var B=[].slice.call(S.querySelectorAll('.tur-b')),F=[].slice.call(S.querySelectorAll('.tur-ficha')),Z=[].slice.call(S.querySelectorAll('.tur-z')),hoy=S.querySelector('.tur-hoy'),act=0,zona='';
function vis(){return B.filter(function(b){return !b.hidden})}
function ver(i,foco){act=i;B.forEach(function(b,j){var s=j===i;b.setAttribute('aria-selected',String(s));b.tabIndex=s?0:-1});
F.forEach(function(f,j){f.classList.toggle('activa',j===i)});var b=B[i];var im=F[i].querySelector('image.tm-fondo[data-src]');if(im){im.setAttribute('href',im.getAttribute('data-src'));im.removeAttribute('data-src')}
try{var bs=b.parentNode,r1=b.getBoundingClientRect(),r2=bs.getBoundingClientRect();bs.scrollBy({left:(r1.left+r1.width/2)-(r2.left+r2.width/2),behavior:'smooth'})}catch(e){}
if(foco)b.focus();hoy.textContent='Mostrando '+b.textContent+' ('+(vis().indexOf(b)+1)+' de '+vis().length+')'}
function mover(d){var v=vis(),k=v.indexOf(B[act]);if(k<0)k=0;ver(B.indexOf(v[(k+d+v.length)%v.length]),false)}
B.forEach(function(b,i){b.addEventListener('click',function(){ver(i,false)});
b.addEventListener('keydown',function(e){var v=vis(),k=v.indexOf(b),n=null;if(e.key==='ArrowRight')n=v[(k+1)%v.length];else if(e.key==='ArrowLeft')n=v[(k-1+v.length)%v.length];else if(e.key==='Home')n=v[0];else if(e.key==='End')n=v[v.length-1];if(n){e.preventDefault();ver(B.indexOf(n),true)}})});
[].forEach.call(S.querySelectorAll('.tur-flecha'),function(a){a.addEventListener('click',function(){mover(+a.getAttribute('data-d'))})});
Z.forEach(function(z){z.addEventListener('click',function(){zona=z.getAttribute('data-z');Z.forEach(function(x){x.setAttribute('aria-pressed',String(x===z))});
B.forEach(function(b){b.hidden=!!zona&&b.getAttribute('data-zona')!==zona});var v=vis();if(v.indexOf(B[act])<0)ver(B.indexOf(v[0]),false);else ver(act,false)})});
// costo diario: alojamiento + transporte elegidos
function pesos(n){return '$'+Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g,'.')}
[].forEach.call(S.querySelectorAll('.tur-costo'),function(k){var a=k.querySelector('.tur-ca'),t=k.querySelector('.tur-ct'),f=k.querySelector('.tur-cf');
function calc(){var oa=a.options[a.selectedIndex],ot=t.options[t.selectedIndex],of_=f?f.options[f.selectedIndex]:null,va=a.value===''?null:+a.value,vt=+t.value||0,vf=f?(+f.value||0):0;if(f)k.querySelector('.tur-vf').textContent=pesos(vf);
k.querySelector('.tur-va').textContent=va===null?'sin dato oficial':pesos(va);k.querySelector('.tur-vt').textContent=pesos(vt);
k.querySelector('.tur-vtot').textContent=va===null?pesos(vt+vf)+' + alojamiento':pesos(va+vt+vf);
k.querySelector('.tur-cnota').innerHTML='<b>'+'Supuestos: '+'</b>'+[oa&&oa.getAttribute('data-n'),ot&&ot.getAttribute('data-n'),of_&&of_.getAttribute('data-n')].filter(Boolean).join('; ').replace(/[.]+$/,'').replace(/[&<>]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;'}[c]})+'.'}
a.addEventListener('change',calc);t.addEventListener('change',calc);if(f)f.addEventListener('change',calc);calc()});
// ciudad del día: avanza una por día de norte a sur (misma para todos los lectores)
var d=new Date(),n=Math.floor((Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())-Date.UTC(2026,0,1))/864e5);ver(((n%B.length)+B.length)%B.length,false);
hoy.textContent='Ciudad del día: '+B[act].textContent+'. Elige otra en la lista o con las flechas del teclado.'})();"""


def pagina():
    return f"""<!DOCTYPE html>
<html lang="es-CL"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Turismo, recorriendo Chile · Cofrade News</title>
<style>:root{{--tinta:#0B1F3A;--tinta2:#23395B;--oro:#B8892B;--papel:#FBF8F1;--linea:#DDD3BF;--gris:#5B6472;--card:#FFFFFF;
--serif:'Iowan Old Style','Palatino Linotype','Book Antiqua',Palatino,Georgia,serif;--sans:'Segoe UI',system-ui,-apple-system,Roboto,Arial,sans-serif}}
:root[data-theme=dark]{{--tinta:#E9EEF6;--tinta2:#C9D3E3;--papel:#0E1522;--linea:#2A3547;--gris:#9AA6B8;--card:#152033;--oro:#D9AE52}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--tinta:#E9EEF6;--tinta2:#C9D3E3;--papel:#0E1522;--linea:#2A3547;--gris:#9AA6B8;--card:#152033;--oro:#D9AE52}}}}
body{{margin:0;background:var(--papel);color:var(--tinta)}}.hoja{{max-width:1040px;margin:0 auto;padding:18px 16px 40px}}
.tema{{float:right;font:13px var(--sans);padding:6px 12px;border-radius:999px;border:1px solid var(--linea);background:var(--card);color:var(--tinta);cursor:pointer}}
{CSS}{MAPA.CSS}</style></head>
<body><main class="hoja"><button type="button" class="tema" onclick="var r=document.documentElement;r.setAttribute('data-theme',r.getAttribute('data-theme')==='dark'?'light':'dark')">Modo oscuro</button>
{seccion()}
</main><script>{JS}</script><script>{MAPA.JS}</script></body></html>"""


def fragmento():
    """Para el boletín: estilos, contenido y programas, sin <html> ni variables de color (las pone la edición)."""
    return f"<style>{CSS}{MAPA.CSS}</style>{seccion(True)}<script>{JS}</script><script>{MAPA.JS}</script>"


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--fragmento":
        open(sys.argv[2], "w", encoding="utf-8").write(fragmento())
        print(sys.argv[2], len(CIUDADES), "ciudades (fragmento)")
        sys.exit(0)
    out = sys.argv[1] if len(sys.argv) > 1 else AQUI + "/turismo-recorriendo-chile.html"
    open(out, "w", encoding="utf-8").write(pagina())
    print(out, len(CIUDADES), "ciudades")
