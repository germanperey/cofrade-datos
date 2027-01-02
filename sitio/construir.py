#!/usr/bin/env python3
"""Arma worker.js desde worker.src.js: logos, dirección del formulario de publicidad, marcas auspiciadoras,
la capa rápida de gráficos de la edición (modulos/lento.js), el Buzón + Panel de Control (modulos/buzon_panel.js) y los
socios fundadores con Mercado Pago (modulos/suscripciones.js), el tablero con la publicidad pagada (modulos/tablero.js) y la difusión
(botón Compartir, concurso «Comparte Cofrade News» y menciones en medios, modulos/difusion.js)."""
import hashlib, json, os
aqui = os.path.dirname(os.path.abspath(__file__))
leer = lambda *r: open(os.path.join(aqui, *r), encoding="utf-8").read()
src = leer("worker.src.js")
logos = json.load(open(os.path.join(aqui, "logos.json"), encoding="utf-8"))
marcas = json.load(open(os.path.join(aqui, "marcas.json"), encoding="utf-8"))
lento = leer("modulos", "lento.js").strip()
assert "</script" not in lento.lower()
navegar = leer("modulos", "navegar.js").strip()   # 18-11-2026: el Índice llega exacto al tema
assert "</script" not in navegar.lower()
def horarios_gh():
    """18-12-2026 (regla 413): los «cron:» de cada flujo de GitHub, para el reloj del Worker (modulos/reloj_github.js)."""
    import glob, re
    res = {}
    for f in sorted(glob.glob(os.path.join(aqui, "..", ".github", "workflows", "*.yml"))):
        crons = re.findall(r'^\s*-\s*cron:\s*"([^"]+)"', open(f, encoding="utf-8").read(), re.M)
        if crons: res[os.path.basename(f)] = crons
    assert len(res) >= 15, "el reloj del Worker no encontró los horarios de los flujos"
    return res
def compacto_js(codigo):
    """19-11-2026: un script que va al navegador sale sin comentarios ni espacios (más liviano y más difícil de copiar).
    Usa esbuild si está a mano; si no, queda tal cual (funciona igual)."""
    import shutil, subprocess
    esb = shutil.which("esbuild") or "/tmp/esb/node_modules/.bin/esbuild"
    if not os.path.exists(esb): return codigo
    r = subprocess.run([esb, "--minify", "--loader=js", "--log-level=error"], input=codigo.encode("utf-8"), capture_output=True)
    return r.stdout.decode("utf-8").strip() if r.returncode == 0 and r.stdout.strip() else codigo
idiomas_js = compacto_js(leer("modulos", "idiomas.js").strip())   # 04-12-2026: selector de 5 idiomas
assert "</script" not in idiomas_js.lower()
idioma_resto_js = compacto_js(leer("modulos", "idioma_resto.js").strip())   # 05-12-2026: lo que quedaba en español en PT, FR, DE y EN
assert "</script" not in idioma_resto_js.lower()
# 13-12-2026 (regla 267): el vocabulario de pronunciación de nombres va dentro de la voz (sin la nota); se pone antes de compactar
_pron = {k: v for k, v in json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "pronunciacion-nombres.json"), encoding="utf-8").read()).items() if not k.startswith("_")}
# Regla 617 (27-12-2026, Germán: «perfeccionar la fluidez de las voces diariamente, para que cada vez suenen más natural y humanas»):
# lo que el oído diario aprende (datos/voz-aprendida.json, regla 459) llegaba solo al podcast; ahora también al lector «Escuchar» y a la
# voz grabada de la edición (Catalina, Emma, Francisca, Denise, Katja). Lo escrito por personas manda: lo aprendido solo completa.
try:
    _apr = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "voz-aprendida.json"), encoding="utf-8").read())
    for _idi, _tabla in _apr.items():
        if _idi in ("es", "en", "pt", "fr", "de") and isinstance(_tabla, dict):
            _pron[_idi] = {**{k: v for k, v in _tabla.items() if isinstance(v, str) and v}, **(_pron.get(_idi) or {})}
except (OSError, ValueError):
    pass
_voz_src = leer("modulos", "voz.js").strip()
assert "/*__PRON_NOMBRES__*/{}" in _voz_src, "falta el marcador del vocabulario en voz.js"
_siglas = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "siglas.json"), encoding="utf-8").read())["es"]   # regla 414
assert "/*__SIGLAS__*/{}" in _voz_src, "falta el marcador de las siglas en voz.js"
_voz_src = _voz_src.replace("/*__SIGLAS__*/{}", json.dumps(_siglas, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
voz = compacto_js(_voz_src.replace("/*__PRON_NOMBRES__*/{}", json.dumps(_pron, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))   # 19-11-2026: el boletín con voz
assert "</script" not in voz.lower()
proy_js = compacto_js(leer("modulos", "proyeccion_cliente.js").strip())   # 19-11-2026: gráficos de la proyección de crecimiento a 4 años
assert "</script" not in proy_js.lower()
compartir_js = compacto_js(leer("modulos", "compartir_cliente.js").strip())   # 20-11-2026: botón Compartir (portada y ediciones)
assert "</script" not in compartir_js.lower()
concurso_js = compacto_js(leer("modulos", "concurso_cliente.js").strip())   # 20-11-2026: inscripción al concurso desde el Buzón
assert "</script" not in concurso_js.lower()
# 20-11-2026: Panel «Podcast»: copiar, portada fija y conversor de audio a video (con webm-muxer, licencia MIT, en sitio/vendor/)
preguntale_js = compacto_js(leer("modulos", "preguntale.js").strip())
pdf_medida_js = compacto_js(leer("modulos", "pdf_medida.js").strip())   # 10-12-2026: PDF a la medida (regla 187)
assert "</script" not in pdf_medida_js.lower()   # 10-12-2026: «Pregúntale a Cofrade News» (regla 180)
assert "</script" not in preguntale_js.lower()
continuo_js = compacto_js(leer("modulos", "continuo.js").strip())   # 15-12-2026: regla 365, audio sin cortes al cambiar de página
assert "</script" not in continuo_js.lower()
radio_podcast_js = compacto_js(leer("modulos", "radio_podcast.js").strip() + "\n" + leer("modulos", "aviso_flotante.js").strip() + "\n" + leer("modulos", "graficos_guardia.js").strip())   # 18-12-2026: + aviso flotante del podcast (regla 416)   # 11-12-2026: Radio Cofradía en el Índice (regla 221)
assert "</script" not in radio_podcast_js.lower()
resumen_ed_js = compacto_js(leer("modulos", "edicion_resumen.js").strip())   # 12-12-2026: regla 258, botón «Tu día», «Resumen» en audio, «Más secciones» e invitación
assert "</script" not in resumen_ed_js.lower()
_com = json.load(open(os.path.join(aqui, "modulos", "comunas_cl.json"), encoding="utf-8"))   # 14-12-2026: regla 322, comunas para elegir en las alertas
_com_cli = json.dumps([[r, [c[0] for c in _com["comunas"] if c[1] == i]] for i, r in enumerate(_com["regiones"])], ensure_ascii=False, separators=(",", ":"))
alertas_js = compacto_js(leer("modulos", "alertas_cliente.js").replace("__COMUNAS_CLI__", _com_cli).strip())   # 10-12-2026: alertas al celular (regla 181)
assert "</script" not in alertas_js.lower()
podcast_js = compacto_js(leer("vendor", "webm-muxer.js").strip() + "\n" + leer("modulos", "podcast_cliente.js").strip())
assert "</script" not in podcast_js.lower() and "Vanilagy" in podcast_js
def licencias_js():
    """11-12-2026 (regla 236): módulo de licencias con el logo en JPEG (para el PDF) incrustado."""
    import base64, io
    t = leer("modulos", "licencias.js")
    b64, w, h = "", 0, 0
    try:
        from PIL import Image
        im = Image.open(os.path.join(aqui, "logo-claro.webp")).convert("RGBA")
        fondo = Image.new("RGB", im.size, (255, 255, 255)); fondo.paste(im, mask=im.split()[3])
        buf = io.BytesIO(); fondo.save(buf, "JPEG", quality=90, optimize=False, progressive=False)
        b64, (w, h) = base64.b64encode(buf.getvalue()).decode(), fondo.size
    except Exception:
        pass
    return t.replace("__LOGO_JPG__", b64).replace("__LOGO_W__", str(w)).replace("__LOGO_H__", str(h))
for k, v in {
    "__FORMULARIO__": logos["formulario"],
    "__MARCAS__": json.dumps({"marcas": marcas["marcas"]}, ensure_ascii=False),
    "__LENTO__": json.dumps("<script>" + lento + "</script>", ensure_ascii=False),
    "__NAVEGAR__": json.dumps("<script>" + navegar + "</script>", ensure_ascii=False),
    "__VOZ__": json.dumps("<script>" + voz + "</script>", ensure_ascii=False),
    "__IDIOMAS__": json.dumps("<script>" + idiomas_js + "</script>", ensure_ascii=False),
    "__RESTO_L__": json.dumps(json.load(open(os.path.join(aqui, "modulos", "resto_idiomas.json"), encoding="utf-8")), ensure_ascii=False),
    "__IDIOMA_RESTO__": json.dumps("<script>" + idioma_resto_js + "</script>", ensure_ascii=False),
    "__SITIO_L__": json.dumps(json.load(open(os.path.join(aqui, "modulos", "sitio_idiomas.json"), encoding="utf-8")), ensure_ascii=False),
    "__PORTADA_L__": json.dumps(json.load(open(os.path.join(aqui, "modulos", "portada_idiomas.json"), encoding="utf-8")), ensure_ascii=False),
    "__PDF_MEDIDA_JS__": json.dumps("<script>" + pdf_medida_js + "</script>", ensure_ascii=False),
    "__PREGUNTALE_JS__": json.dumps("<script>" + preguntale_js + "</script>", ensure_ascii=False),
    "__RESUMEN_ED_JS__": json.dumps("<script>" + resumen_ed_js + "</script>", ensure_ascii=False),
    "__ALERTAS_JS__": json.dumps("<script>" + alertas_js + "</script>", ensure_ascii=False),
    "__CONTINUO_JS__": json.dumps("<script>" + continuo_js + "</script>", ensure_ascii=False),
    "__RADIO_PODCAST_JS__": json.dumps("<script>" + radio_podcast_js + "</script>", ensure_ascii=False),
    "__PROY_JS__": json.dumps("<script>" + proy_js + "</script>", ensure_ascii=False),
    "/*__BUZON_PANEL__*/": leer("modulos", "buzon_panel.js"),
    "/*__CABECERA_MOVIL__*/": leer("modulos", "cabecera_movil.js"),   # 12-12-2026: título y botones de la edición en una línea en celulares (regla 250)
    "/*__SUSCRIPCIONES__*/": leer("modulos", "suscripciones.js") + "\n" + licencias_js(),   # 11-12-2026: + licencias del guion del Podcast (regla 236)   # 14-11-2026: socios fundadores con Mercado Pago
    "/*__TABLERO__*/": leer("modulos", "tablero.js"),   # 16-11-2026: Panel con filtros, ayudas y gráficos + publicidad pagada
    "/*__COMPACTO__*/": leer("modulos", "compacto.js"),   # 18-11-2026: títulos de bloque más grandes y Congreso en barra compacta
    "/*__HOROSCOPO_ANUAL__*/": leer("modulos", "horoscopo_anual.js"),
    "/*__PROYECCION__*/": leer("modulos", "proyeccion.js"),   # 19-11-2026: «Proyección de crecimiento en Chile durante los próximos 4 años»   # 18-11-2026: horóscopo del año, chino y personalizado (contenido hasta 2031)
    "/*__ICONO__*/": leer("modulos", "icono.js"),   # 16-11-2026: ícono de Cofrade News (acceso directo, lectura sin señal)
    "/*__DIFUSION__*/": leer("modulos", "difusion.js"),   # 20-11-2026: botón Compartir, concurso y menciones en medios
    "__COMPARTIR_JS__": json.dumps("<script>" + compartir_js + "</script>", ensure_ascii=False),   # van después del módulo que los nombra
    "__CONCURSO_JS__": json.dumps("<script>" + concurso_js + "</script>", ensure_ascii=False),
    "/*__PODCAST__*/": leer("modulos", "podcast.js"),   # 20-11-2026: podcast diario (fuente, episodios, /podcast y Panel)
    "/*__BUSCADOR__*/": leer("modulos", "buscador.js"),
    "/*__CIENCIA_ARCHIVO__*/": leer("modulos", "ciencia_archivo.js"),   # 22-12-2026 (regla 513): días anteriores de Ciencia y Astronomía
    "/*__CONGRESO_DIFERIDO__*/": leer("modulos", "congreso_diferido.js"),   # 21-12-2026 (regla 486): detalle del Congreso a pedido
    "/*__CORREO_MEDIDO__*/": leer("modulos", "correo_medido.js"),   # 01-12-2026: correo de las 7:00 medido, /escuchar y Panel honesto   # 30-11-2026: buscador instantáneo en proyectos, subsidios, fondos y votaciones
    "/*__SESENTA__*/": leer("modulos", "sesenta.js"),   # 20-11-2026: fichas de «Hoy en 60 segundos» resumidas
    "/*__INDICADOR_GRAF__*/": leer("modulos", "indicador_graf.js"),
    "/*__MERCADOS_GRAF__*/": leer("modulos", "mercados_graf.js"),   # 01-12-2026: tendencia mensual de cada mercado al pasar el cursor   # 20-11-2026: gráfico emergente de cada indicador (sección 9)
    "/*__SENADO_BANCADAS__*/": leer("modulos", "senado_bancadas.js"),   # 20-11-2026: «Cómo votan las bancadas» del Senado
    "/*__PILARES_DESGLOSE__*/": leer("modulos", "pilares_desglose.js"),   # 20-11-2026: desglose de Familia y Conectividad
    "/*__HOROSCOPO_COMPAT__*/": leer("modulos", "horoscopo_compat.js"),   # 20-11-2026: compatibilidad con otra persona
    "/*__IDIOMA_RAPIDO__*/": leer("modulos", "idioma_rapido.js"),   # 21-11-2026: botón EN/ES más rápido en la edición
    "/*__REPUBLICA__*/": leer("modulos", "republica.js"),   # 23-11-2026: republicar, RSS, fichas e IndexNow
    "/*__EVENTOS_EMPR__*/": leer("modulos", "eventos_empr.js"),   # 24-11-2026: ferias, eventos y concursos de emprendimiento
    "/*__LEER_MAS__*/": leer("modulos", "leer_mas.js"),   # 11-12-2026 (regla 240): «+ Leer más» en los 4 temas principales
    "/*__EXPLICADO_SIMPLE__*/": leer("modulos", "explicado_simple.js"),   # 12-12-2026: ampolleta «Explicado en simple» (punto 10)
    "/*__JUEGOS__*/": leer("modulos", "juegos.js"),   # 16-12-2026, regla 386: piloto de Juegos
    "/*__KPI_DETALLES__*/": leer("modulos", "kpi_detalles.js"),   # 16-12-2026, regla 383: «Detalles» de cada indicador
    "/*__PODCAST_RSS__*/": leer("modulos", "podcast_rss.js"),   # 17-12-2026, regla 400: Radio Cofradía en Spotify y Apple Podcasts
    "/*__ENCUESTAS__*/": leer("modulos", "encuestas.js").replace("__ENC_COMUNAS__", json.dumps([c[0] for c in _com["comunas"]], ensure_ascii=False)),   # 20-12-2026 (regla 448): encuestas de la semana en Política
    "/*__COMUNAS__*/": leer("modulos", "comunas.js").replace("__TCM_COMUNAS__", leer("modulos", "comunas_cl.json").strip()),   # 20-12-2026 (regla 434): «Tu comuna hoy»
    "/*__VISITANTES__*/": leer("modulos", "visitantes.js"),   # 25-12-2026 (regla 588): «Chile hoy para visitantes» por idioma y ciudad (VIS_ACTIVO hasta aprobar la demo)
    "/*__GLOSARIO__*/": leer("modulos", "glosario.js"),
    "/*__PORTADA_DIA__*/": leer("modulos", "portada_dia.js"),   # 02-01-2027: portada «B2 Pro» con la noticia del día
    "/*__GLOW_DIA__*/": leer("modulos", "glow_dia.js"),   # 27-12-2026 (regla 620): brillo diario en «Resumen» y «Podcast»   # 27-12-2026 (regla 618): notas explicativas de conceptos difíciles
    "/*__TENDENCIAS__*/": leer("modulos", "tendencias.js"),   # 24-12-2026: piloto «Tendencias y Datos» (TDD_ON hasta aprobar la demo)
    "/*__SETANTOS__*/": leer("modulos", "setantos.js"),   # 27-12-2026 (regla 641): «¡Sé-tantos! Felices y Plenos»
    "/*__NOTICIAS_SEO__*/": leer("modulos", "noticias_seo.js"),   # 12-12-2026: una página por noticia, solo para Google (punto 2)
    "/*__WIDGET_HOTEL__*/": leer("modulos", "widget_hotel.js"),   # 13-12-2026: widget para la web de los hoteles (punto 4)
    "/*__INFORME_SEMANAL__*/": leer("modulos", "informe_semanal.js"),   # 13-12-2026: informe semanal de Puente de Mando para socios (punto 11)
    "/*__VUELOS_VIVO__*/": leer("modulos", "vuelos_vivo.js"),   # 25-11-2026: estado y hora confirmada de cada vuelo, al momento
    "/*__VIAJE__*/": leer("modulos", "viaje_chile.js"),   # 23-12-2026 (regla 537): carrusel «Recorrido por Chile»
    "/*__BANNERS__*/": leer("modulos", "banners.js"),   # 25-11-2026: 8 banners de suscripción con ventana flotante (Mercado Pago)
    "/*__CURADURIA__*/": leer("modulos", "curaduria.js"),   # 26-11-2026: curaduría con IA de los titulares «En vivo»
    "/*__LECTORES__*/": leer("modulos", "lectores.js"),   # 26-11-2026: «Recíbelo a las 7:00» en la portada (Kit + Telegram)
    "/*__METRICAS__*/": leer("modulos", "metricas.js"),   # 26-11-2026: eventos anónimos sin cookies
    "/*__PANORAMAS__*/": leer("modulos", "panoramas.js"),   # 16-12-2026 (regla 377): 6 panoramas por ciudad que cambian cada día
    "/*__EDICION_EXTRA__*/": leer("modulos", "edicion_extra.js"),   # 26-11-2026: aguja, secciones favoritas y compartir gráfico
    "/*__SENADO_SALA__*/": leer("modulos", "senado_sala.js"),
    "/*__SENADO_VOTOS__*/": leer("modulos", "senado_votos.js"),   # 30-11-2026: voto de cada senador desde tramitacion.senado.cl
    "/*__VIGILANTE__*/": leer("modulos", "vigilante.js"),   # 30-11-2026: vigilante fuera de GitHub (opción C)
    "/*__DIVIDENDO__*/": leer("modulos", "dividendo.js"),
    "/*__RADIOS__*/": leer("modulos", "radios.js"),
    "/*__BIENVENIDA__*/": leer("modulos", "bienvenida.js"),   # 08-12-2026: Datos para Turistas (/bienvenida)   # 29-11-2026: piloto radios de noticias   # 29-11-2026: «Tu dividendo hoy» en la portada
    "/*__AUDIO_DIA__*/": leer("modulos", "audio_dia.js"),
    "/*__POSICIONAMIENTO__*/": leer("modulos", "posicionamiento.js"),
    "/*__ALERTAS__*/": leer("modulos", "alertas.js").replace("__COMUNAS_CL__", leer("modulos", "comunas_cl.json").strip()),   # 14-12-2026: comunas para las alertas (regla 322)
    "/*__PDF_MEDIDA__*/": leer("modulos", "pdf_medida_srv.js"),
    "/*__RELOJ_GITHUB__*/": leer("modulos", "reloj_github.js").replace("__HORARIOS_GH__", json.dumps(horarios_gh(), separators=(",", ":"))),   # 18-12-2026 (regla 413): el reloj de Cloudflare parte los flujos que GitHub no parte
    "/*__CENTRO__*/": leer("modulos", "centro_mando.js"),   # 10-12-2026: centro de mando del Panel (regla 188)   # 10-12-2026: librería del PDF a la medida (regla 187)   # 10-12-2026: alertas al celular, Web Push (regla 181)
    "/*__CRECER__*/": leer("modulos", "crecer.js"),   # 10-12-2026: auspicia, invita, quiénes somos y política editorial (reglas 182 y 183)
    "/*__GOBIERNO_ACTUAL__*/": leer("modulos", "gobierno_actual.js"),   # 27-11-2026: avance del gobierno revisado lunes y jueves   # 27-11-2026: buscadores, IAs que citan (sin entrenar) e IndexNow   # 27-11-2026: resumen en audio del día (voz de Workers AI)   # 26-11-2026: decisiones de Sala del Senado desde la fuente oficial
    "__JUEGOS_PILOTO__": json.dumps(leer("modulos", "juegos_piloto.html"), ensure_ascii=False),   # 16-12-2026: piloto de Juegos (regla 386)
    "__EMB_PILOTO__": json.dumps(leer("modulos", "embajadas_piloto.html"), ensure_ascii=False),   # 13-12-2026: piloto del Panel de Embajadas (regla 274)
    "/*__TARJETA__*/": leer("modulos", "tarjeta.js"),   # 12-12-2026: tarjeta QR para hoteles (regla 257)
    "__TARJETAS__": json.dumps(json.load(open(os.path.join(aqui, "modulos", "tarjetas.json"), encoding="utf-8")), ensure_ascii=False, separators=(",", ":")),   # QR de cada hotel (herramientas/tarjetas_qr.py)
    "__PODCAST_JS__": json.dumps("<script>" + podcast_js + "</script>", ensure_ascii=False),
}.items():
    assert src.count(k) == 1, k
    src = src.replace(k, v)
# 18-11-2026: huella de esta versión del sitio (va en la etiqueta de cada edición; ver VERSION_SITIO en worker.src.js)
assert src.count("__VERSION_SITIO__") == 1
src = src.replace("__VERSION_SITIO__", hashlib.sha256(src.encode()).hexdigest()[:12])
open(os.path.join(aqui, "worker.js"), "w", encoding="utf-8").write(src)
print("worker.js", len(src.encode()), "bytes")
