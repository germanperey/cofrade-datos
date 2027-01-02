#!/usr/bin/env python3
"""Centinela de contenidos de Cofrade News (30-11-2026).

Germán: «agrega un "centinela auditor" diario, que tenga programado revisar que todos los contenidos estén completos y actualizados».
Lo que ya vigilan otros no se repite: la edición del día la revisa el Auditor (8 rondas), el sitio y 13 archivos el Vigía (cada 3 h),
los indicadores el Guardián. El centinela cubre el hueco que dejó pasar las votaciones del Senado detenidas desde el 21-10:
  1) TODOS los archivos de datos/ con su fecha interna y cuánto pueden tener (no solo 13);
  2) que ninguno quede vacío ni se achique de golpe frente a su versión de hace 7 días (contenido incompleto);
  3) los avisos del Vigía que llevan 3 días o más sin resolverse (crónicos): un aviso que nadie atiende pasa a ser falla.

Uso:  python3 herramientas/centinela.py [--hoy AAAA-MM-DD] [--json salida.json]
Sale 0 todo al día · 1 solo avisos · 2 alguna falla grave · 3 error de uso. No escribe nada salvo --json.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = "cofrade-datos.yml"
TAREA_GOB = "tarea:trig_01K6SkDytvdsqSoHPxDTZqGy"
TAREA_EVE = "tarea:trig_01TfNXi26KfTWEzqAZfa38Fb"
TAREA_DIA = "tarea:trig_01FHH3CwY2qB5fwKB6aMpEEB"   # regla 514: verificador diario de datos políticos y económicos

# (archivo, de dónde sale su fecha, días que puede tener, grave, dueño que lo regenera, qué ve el lector)
# fecha: nombre de campo · "max" = la fecha más nueva escrita adentro (sin contar fechas futuras) · "commit" = último cambio en GitHub.
# Los días se cuentan desde la fecha del contenido hasta hoy (hora de Chile). El Congreso tiene una semana distrital al mes: sus
# archivos pueden pasar 2 semanas sin votaciones, por eso 16 días. Son límites holgados a propósito: el Vigía ya es estricto
# con los más sensibles; aquí se busca lo que nadie mira.
MANIFIESTO = [
    ("pulso.json", "generado", 1, True, "pulso.yml", "Portada: franja «En vivo»"),
    ("indicadores.json", "fecha", 3, True, DATOS, "Indicadores económicos"),
    ("historia.json", "fecha", 3, True, DATOS, "Gráficos de indicadores"),
    ("mercados.json", "fecha", 4, True, DATOS, "Mercados"),
    ("tasas-bcch.json", "fecha", 4, True, DATOS, "Tasas del Banco Central"),
    ("bcch-catalogo.json", "fecha", 4, False, DATOS, "Catálogo del Banco Central"),
    ("tasas-bcch-catalogo.json", "fecha", 14, False, DATOS, "Catálogo de tasas"),
    ("proyecciones-chile.json", "generado", 3, True, DATOS, "Crecimiento de Chile: proyecciones"),
    ("clima-openmeteo.json", "fecha", 2, True, DATOS, "Pronóstico 7 días"),
    ("uv.csv", "max", 2, True, DATOS, "Índice UV"),
    ("aire.json", "fecha", 2, True, DATOS, "Calidad del aire"),
    ("marejadas.json", "fecha", 2, True, DATOS, "Marejadas"),
    ("oleaje.json", "generado", 2, True, DATOS, "Mar y mareas"),
    ("sismos.csv", "max", 4, False, DATOS, "Sismos"),
    ("titulares.json", "generado", 2, True, DATOS, "Titulares"),
    ("estado.json", "fecha", 2, True, DATOS, "Estado de las fuentes del día"),
    ("conflictos-radar.json", "generado", 2, True, DATOS, "Conflictos bélicos"),
    ("conflictos-oficiales.json", "max", 10, False, DATOS, "Conflictos: cifras oficiales"),
    ("fixtures.json", "fecha", 3, True, DATOS, "Deportes: partidos"),
    ("liga-primera.json", "tabla_fecha", 14, True, DATOS, "Deportes: tabla del fútbol"),
    ("f1.json", "max", 21, False, DATOS, "Deportes: Fórmula 1"),
    ("golf.json", "generado", 3, True, DATOS, "Deportes: golf"),
    ("vuelos-hoy.json", "fecha", 2, True, DATOS, "Vuelos del día"),
    ("vuelos-ayer.json", "fecha", 3, False, DATOS, "Vuelos de ayer"),
    ("vuelos-vivo.json", "generado", 1, True, "vuelos-vivo.yml", "Vuelos: estado en vivo"),   # regla 511: cada hora
    ("ciencia-archivo.json", "generado", 2, False, "ciencia-archivo.yml", "Ciencia y Astronomía: días anteriores"),   # regla 513
    ("senado-votaciones.json", "actualizado", 16, True, DATOS, "Congreso: votaciones nominales del Senado"),
    ("senado-bancadas.json", "generado", 4, True, DATOS, "Congreso: bancadas del Senado"),
    ("senado-mes.json", "generado", 4, True, DATOS, "Congreso: conteo oficial de votaciones del Senado por mes (regla 82)"),
    ("camara-materias.json", "actualizado", 4, True, DATOS, "Congreso: materias de la Cámara"),
    ("camara-asistencia-sesiones.json", "max", 16, True, DATOS, "Congreso: asistencia por sesión"),
    ("camara-mes.json", "max", 16, True, DATOS, "Congreso: votaciones de la Cámara del mes"),
    ("camara-nominal.json", "commit", 16, True, DATOS, "Congreso: votaciones nominales de la Cámara"),
    ("camara-asistencia.json", "max", 16, False, DATOS, "Congreso: asistencia"),
    ("autores-boletines.json", "commit", 30, False, DATOS, "Congreso: autores de los proyectos"),
    ("gobierno-actual.json", "max", 6, True, TAREA_GOB, "Avances del gobierno"),
    ("eventos-emprendimiento.json", "generado", 2, True, TAREA_EVE, "Ferias y eventos de emprendimiento"),
    ("ediciones.json", "actualizado", 2, True, "indice-ediciones.yml", "Archivo de ediciones"),
    ("resumenes.json", "max", 2, True, "indice-ediciones.yml", "Resúmenes de las ediciones"),
    ("podcast.json", "actualizado", 3, False, "indice-ediciones.yml", "Podcast"),
    ("paginas.json", "fecha", 3, False, DATOS, "Páginas fuente"),
    ("robots.json", "fecha", 3, False, DATOS, "Permisos de lectura de las fuentes"),
    ("publicidad.json", "fecha", 3, False, DATOS, "Avisos"),
    # 21-12-2026 (regla 467): fuentes-directorio.yml corría lunes y jueves (tope 5). Desde el 31-12 (regla 731) corre todos los
    # días, así que el tope baja a 2: si el descubridor diario se detiene, el Centinela lo nota al segundo día.
    ("fuentes-salud.json", "generado", 2, True, "fuentes-directorio.yml", "Salud de las fuentes de noticias"),
    ("fuentes-directorio.json", "generado", 2, False, "fuentes-directorio.yml", "Directorio de fuentes"),
    # Regla 741: memoria del buscador de fuentes nuevas (descubrir_fuentes.py), nacida el 01-01-2027 sin vigilancia.
    ("fuentes-descubiertas.json", "max", 3, False, "fuentes-directorio.yml", "Fuentes nuevas ya probadas (buscador de fuentes)"),
    ("modelos-claude.json", "generado", 2, True, "vigia.yml", "Tabla de modelos de Claude"),
    ("salud-sitio.json", "generado", 1, True, "vigia.yml", "Informe del Vigía"),
    # 06-12-2026 (regla 170): cobertura de las traducciones de la edición; si un idioma queda bajo el 99 % se relanza el Guardián
    ("salud-idiomas.json", "fecha", 1, True, "guardian-idiomas.yml", "Edición en portugués, francés y alemán"),
    ("auditor-visual.json", "fecha", 1, False, "tarea:trig_01QZ9xbCLXXFmAJwHEtzy31r", "Revisión visual de la edición en 5 idiomas"),
    ("auditor-visual-gh.json", "fecha", 1, False, "auditor-visual.yml", "Revisión visual en 5 idiomas hecha en GitHub (regla 256)"),
    ("reglas-redes.json", "revisado", 35, False, "tarea:mensual", "Reglas de redes y YouTube"),
    ("mercados-mes.json", "generado", 4, False, "pulso.yml", "Mercados: gráfico del año por mes"),   # 04-12-2026: sin vigilancia hasta hoy
    ("mercados-registro.json", "actualizado", 4, False, "pulso.yml", "Mercados: registro de cierres diarios"),
    ("puerta.json", "fecha", 1, True, "edicion-segura.yml", "Puerta de la edición: lo que se revisa antes de publicar"),
    # 11-12-2026 (regla 199, Germán: «Corregir todos los errores que acusa el tablero del Panel»): los 3 que el Centinela marcaba
    # «sin vigilancia», más el radar de tendencias del Panel (regla 188)
    ("busqueda.json", "generado", 2, True, "indice-ediciones.yml", "«Pregúntale a Cofrade News»: índice del buscador"),
    ("radar-tendencias.json", "generado", 2, False, "indice-ediciones.yml", "Panel: radar de tendencias"),
    ("exa-uso.json", "max", 3, False, "pulso.yml", "Cupo gratis de Exa (gasto del mes)"),
    ("despliegue.json", "commit", 60, False, "publicar-sitio.yml", "Último despliegue del sitio (cambia solo cuando se publica)"),
    # 11-12-2026 (regla 237, Germán: «Temas pendientes por corregir definitivamente»): el archivo nuevo de la regla 214
    ("idiomas-faltan.json", "fecha", 1, False, "guardian-idiomas.yml", "Frases pendientes para el «Traductor de respaldo»"),
    # 13-12-2026 (regla 272): los 3 archivos nuevos que el centinela marcaba «sin vigilancia»
    ("auditor-audios.json", "fecha", 2, False, "auditor-audios.yml", "Auditor de audios (regla 261)"),
    ("auditor-voces.json", "fecha", 2, False, "auditor-voces.yml", "Auditor de voces (regla 266)"),
    ("turistas-hoy.json", "fecha", 2, False, "audio-dia.yml", "Datos para Turistas: tu día en 10 segundos"),
    # 13-12-2026 (regla 275): los 2 archivos del Agente reparador (regla 273) que el centinela marcaba «sin vigilancia»
    ("semaforo.json", "generado", 1, False, "reparador.yml", "Semáforo del Panel (informe del Agente reparador)"),
    ("reparador.json", "generado", 1, False, "reparador.yml", "Bitácora del Agente reparador"),
    # 15-12-2026 (regla 364): los 2 archivos nuevos de hoy que el centinela marcaba «sin vigilancia» (Naves del Estrecho, regla 361,
    # y el sismo de las alertas; este último cambia solo cuando hay un sismo fuerte, por eso se mide por el último cambio en GitHub)
    ("estrecho-naves.json", "actualizado", 2, False, "naves-estrecho.yml", "Naves del Estrecho de Magallanes"),
    ("sismo-local.json", "commit", 60, False, "alertas.yml", "Último sismo fuerte para las alertas"),
    # 30-12-2026 (regla 704): el aviso de sismo de magnitud 6 o más; el archivo solo aparece después de un sismo así (hoy, 13:17 UTC)
    ("sismo-alerta.json", "commit", 365, False, "alertas.yml", "Aviso de sismo de magnitud 6 o más (solo existe tras uno)"),
    # 16-12-2026 (regla 381): los 2 archivos nuevos de hoy que el centinela marcaba «sin vigilancia» (Panoramas por ciudad, regla 377,
    # que se arma 2 veces al día, y la lista de Sala del Senado leída por Exa, regla 378, que corre cada mañana con el robot de datos)
    ("panoramas-ciudades.json", "actualizado", 2, False, "panoramas.yml", "Sección 17: panoramas con fecha por ciudad"),
    ("senado-sala.json", "revisado", 3, False, "cofrade-datos.yml", "Congreso: lista de Sala del Senado (vía Exa)"),
    ("kpi-explica-estado.json", "generado", 2, False, "kpi-explica.yml", "«Detalles» de cada indicador (regla 383)"),
    ("juegos-estado.json", "generado", 2, False, "juegos.yml", "Sección 24: juegos del día (regla 386)"),
    # 19-12-2026 (regla 415): el diccionario común de siglas (regla 414) se edita a mano y cambia poco; se vigila que exista,
    # que no se achique y se mide por su último cambio en GitHub
    ("siglas.json", "commit", 365, False, "a mano (regla 414)", "Cómo se dicen las siglas en el lector y los podcasts"),
    ("audio-ritmo.json", "commit", 7, False, "audio-dia.yml", "Ritmo aprendido de las voces del resumen (regla 420)"),
    # 20-12-2026 (regla 431): el Auditor de cierre revisa cada noche a todos los auditores; el centinela lo vigila a él
    ("auditor-cierre.json", "fecha", 2, False, "auditor-cierre.yml", "Auditor de cierre del día: lecciones y reincidencias"),
    # 20-12-2026 (regla 434): «Tu comuna hoy»: noticias de las municipalidades (3 veces al día), su caché y el registro mensual de sitios
    ("comunas-hoy.json", "fecha", 1, True, "comunas-noticias.yml", "Tu comuna hoy: noticias de las municipalidades"),
    ("redes-estado.json", "commit", 3, False, "redes-dia.yml (regla 565)", "Motor de audiencia: publicación diaria en YouTube, Bluesky y Telegram"),
    ("tendencias.json", "commit", 30, False, "a mano, piloto 24-12-2026", "Tendencias y Datos: temas con fuente y vencimiento"),
    ("tendencias-tr.json", "fecha", 3, False, "tendencias-traducir.yml (regla 586)", "Tendencias y Datos: traducción a EN, PT, FR y DE"),
    ("setantos.json", "actualizado", 2, False, "tarea:¡Sé-tantos! · Cofrade News (regla 641)", "¡Sé-tantos! Felices y Plenos: fichas para personas mayores con fuente y vencimiento"),
    ("setantos-tr.json", "fecha", 3, False, "setantos-traducir.yml (regla 648)", "¡Sé-tantos!: traducción de las fichas a EN, PT, FR y DE"),
    ("correos-rebotados.json", "commit", 3650, False, "a mano (regla 585)", "Invitaciones: huellas de correos que rebotaron"),
    ("comunas-cache.json", "commit", 2, False, "comunas-noticias.yml", "Tu comuna hoy: notas ya revisadas"),
    ("municipios.json", "generado", 35, False, "municipios.yml", "Registro del sitio oficial de cada municipalidad"),
    ("municipios-manual.json", "commit", 365, False, "a mano (regla 434)", "Sitios de municipalidades verificados a mano"),
    ("exa-comunas.json", "commit", 3, False, "comunas-noticias.yml", "Gasto de Exa de «Tu comuna hoy» (tope gratis, regla 436)"),
    ("respaldo.json", "fecha", 2, False, "respaldo.yml", "Triple respaldo: GitHub, Google Drive y OneDrive (regla 443)"),
    ("buscadores-uso.json", "commit", 35, False, "comunas-noticias.yml", "Cupo gratis de Tavily y Firecrawl (regla 442)"),
    ("video-dia.json", "fecha", 2, False, "video-dia.yml", "Video vertical del día con la voz del Resumen (regla 447)"),
    ("auditor-externo.json", "fecha", 2, False, "auditor-externo.yml", "Auditor externo: zizmor y gitleaks a diario, CodeQL y Scorecard los lunes (reglas 455 y 623)"),
    ("auditor-externo-historial.json", "commit", 3, False, "auditor-externo.yml", "Historial diario de hallazgos del auditor externo, para ver si bajan (regla 623)"),
    ("memoria.json", "fecha", 2, True, "memoria.yml", "Memoria de ediciones en Markdown con índice de búsqueda (regla 458)"),
    ("hilos.json", "fecha", 2, False, "memoria.yml", "Podcast: noticias en desarrollo con su cronología (regla 520)"),
    ("voz-aprendizaje.json", "fecha", 2, False, "voz-aprendizaje.yml", "Oído diario: lo que las voces aprendieron a pronunciar solas (regla 459)"),
    ("voz-naturalidad.json", "commit", 2, False, "voz-naturalidad.yml (regla 729)", "Nota diaria de naturalidad de las voces (UTMOS, 1 a 5) con tendencia de 7 días (regla 733)"),
    ("voz-maestra.json", "commit", 2, False, "voz-maestra.yml (regla 760)", "Voz maestra: perfil diario de la voz pagada del Resumen, comparación con las voces gratis y recetas"),
    ("voz-aprendida.json", "commit", 365, False, "voz-aprendizaje.yml", "Diccionario que el oído diario aprendió solo; puede pasar días sin palabras nuevas (regla 459)"),
    ("glosario.json", "commit", 365, False, "a mano y editor diario (regla 618)", "Notas explicativas: conceptos difíciles explicados en simple en 5 idiomas; puede pasar semanas sin términos nuevos"),
    ("idiomas-prueba.json", "fecha", 2, False, "probar-idiomas.yml", "Prueba de idiomas ida y vuelta en la edición publicada (regla 482)"),
    ("velocidad.json", "commit", 365, False, "medir-velocidad.yml", "Velocidad medida en un celular simulado; se mide a mano tras cada optimización (regla 466)"),
    # 21-12-2026 (regla 489): los mapas de conflictos con notas al día (regla 488) se editan a mano y la edición los copia; se miden
    # por su último cambio en GitHub. Si pasan 60 días sin notas nuevas, el amarillo avisa que conviene ponerlas al día.
    ("mapa-conflictos.json", "commit", 60, False, "a mano (regla 488)", "Mapas de conflictos: notas al día que copia la edición"),
]
# 20-12-2026 (regla 445): archivos que nacen la primera vez que se usan (Tavily y Firecrawl solo entran cuando Exa se agota y hay clave).
# Si aún no existen no es contenido faltante: se informan como OK «aún sin uso» y no prenden el amarillo.
NACE_AL_USARSE = {"buscadores-uso.json"}
ACHIQUE = 0.5          # si hoy trae menos de la mitad de elementos que hace 7 días, el contenido quedó incompleto
MINIMO_COMPARABLE = 20  # con menos de 20 datos antes, no se compara (listas cortas cambian mucho)
DIAS_CRONICO = 3
# Contenido que sube y baja solo por naturaleza (alertas que se levantan, partidos y vuelos de cada día, ferias que ya pasaron): no se
# compara con hace 7 días, porque achicarse ahí no es un error.
# Archivos que parten de cero cada mes: la primera semana del mes es normal que traigan menos que hace 7 días (04-12-2026: el
# centinela marcaba como grave «votaciones de la Cámara del mes» porque diciembre recién empezaba).
MENSUALES = {"camara-mes.json", "senado-mes.json"}
VARIABLES = {"marejadas.json", "sismos.csv", "conflictos-radar.json", "conflictos-oficiales.json", "fixtures.json", "golf.json",
             "vuelos-hoy.json", "vuelos-ayer.json", "vuelos-vivo.json", "eventos-emprendimiento.json", "publicidad.json", "mercados.json",
             "reparador.json", "estrecho-naves.json",
             # Regla 679: los reportes de la revisión visual se achican cuando hay MENOS problemas; achicarse ahí es buena noticia.
             "auditor-visual.json", "auditor-visual-gh.json",
             # Regla 697: igual el Auditor de voces; trae la lista de frases sin grabar, que desaparece cuando todo queda al 100 %.
             "auditor-voces.json",
             # Regla 723: el Auditor de cierre lista las fallas e incidentes del día; un día tranquilo trae menos, y eso es bueno.
             "auditor-cierre.json"}
# Archivos de pendientes: vacío significa que no queda nada por hacer (regla 237).
VACIO_ES_BUENO = {"idiomas-faltan.json", "reparador.json"}   # reparador.json vacío: no hubo nada que reparar (regla 275)


def ahora_cl():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/Santiago"))
    except Exception:   # noqa: BLE001
        return dt.datetime.utcnow() - dt.timedelta(hours=3)


def fechas_en(texto, hoy):
    """Fechas válidas escritas en el texto (AAAA-MM-DD o DD-MM-AAAA / DD/MM/AAAA), sin contar las posteriores a hoy."""
    out = set()
    for y, m, d in re.findall(r"\b(20[2-3]\d)-([01]\d)-([0-3]\d)", texto):
        out.add((y, m, d))
    for d, m, y in re.findall(r"\b([0-3]\d)[/-]([01]\d)[/-](20[2-3]\d)\b", texto):
        out.add((y, m, d))
    res = []
    for y, m, d in out:
        try:
            f = dt.date(int(y), int(m), int(d))
        except ValueError:
            continue
        if f <= hoy:
            res.append(f)
    return res


def fecha_contenido(texto, fuente, hoy, fecha_commit=None):
    """→ fecha del contenido (date) o None si no se puede saber."""
    if fuente == "commit":
        return fecha_commit
    if fuente == "max":
        fs = fechas_en(texto, hoy)
        return max(fs) if fs else None
    try:
        d = json.loads(texto)
        return dt.date.fromisoformat(str(d.get(fuente) or "")[:10])
    except (ValueError, AttributeError, TypeError):
        return None


def conteo(texto, nombre):
    """Cuántos datos trae el archivo: filas de un CSV, o los valores no vacíos de un JSON (en todas sus listas y objetos)."""
    if nombre.endswith(".csv"):
        return max(0, len([ln for ln in texto.splitlines() if ln.strip()]) - (1 if re.match(r"^[a-z_]+,", texto) else 0))
    try:
        d = json.loads(texto)
    except ValueError:
        return None
    total, pila = 0, [d]
    while pila:
        x = pila.pop()
        if isinstance(x, list):
            pila.extend(x)
        elif isinstance(x, dict):
            pila.extend(x.values())
        elif x not in (None, "", False):
            total += 1
    return total


def receso_f1(nombre, f, hoy):
    """Regla 659 (28-12-2026): la F1 no corre entre la última carrera (fines de nov o dic) y marzo. En ese receso
    la tabla final no se «atrasa». Si la temporada ya debió partir (desde el 20 de marzo), vuelve a avisar."""
    if nombre != "f1.json" or f.month not in (11, 12):
        return False
    fin = dt.date(f.year + 1, 3, 20)
    return hoy < fin


def receso_liga(nombre, texto, f, hoy):
    """Regla 722 (31-12-2026): la Liga de Primera termina en diciembre y la siguiente parte a fines de enero o en febrero.
    Si la tabla está completa (todos jugaron 2 × (equipos − 1) partidos) y su fecha es de nov o dic, no se «atrasa».
    Desde el 1 de febrero vuelve a avisar, por si la temporada nueva ya partió y la tabla no se renovó."""
    if nombre != "liga-primera.json" or f.month not in (11, 12) or hoy >= dt.date(f.year + 1, 2, 1):
        return False
    try:
        tabla = json.loads(texto).get("tabla") or []
        return len(tabla) >= 2 and all(int(x.get("pj") or 0) == 2 * (len(tabla) - 1) for x in tabla)
    except (ValueError, AttributeError, TypeError):
        return False


def cambio_temporada(nombre, texto, texto_previo):
    """Regla 738 (01-01-2027): cuando la tabla del fútbol pasa a otra temporada (cambia su página de origen), la nueva parte
    con pocos datos. Eso no es contenido perdido: no se compara con hace 7 días.
    Regla 741 (01-01-2027): lo mismo con el gráfico del año por mes de los mercados: el 1 de enero parte el año nuevo (campo «anio»)
    con uno o dos puntos por mercado.
    Regla 763 (02-01-2027): los contadores de gasto del mes (Exa, Tavily y Firecrawl) se reinician el día 1 (campo «mes»):
    el 2 de enero el de Exa traía 5 datos contra 20 de diciembre y el Centinela lo acusó como contenido perdido."""
    clave = {"liga-primera.json": "tabla_url", "mercados-mes.json": "anio", "exa-uso.json": "mes",
             "exa-comunas.json": "mes", "buscadores-uso.json": "mes"}.get(nombre)
    if not clave:
        return False
    try:
        return json.loads(texto).get(clave) != json.loads(texto_previo).get(clave)
    except (ValueError, AttributeError, TypeError):
        return False


def vuelos_cupo_lleno(nombre, hoy, raiz=None):
    """Regla 739 (01-01-2027): «Vuelos del día» (AeroDataBox) es un respaldo: la edición y el sitio muestran los vuelos de
    vuelos-vivo.json (Flight-Status + Avionio, cada media hora). Si RapidAPI rechaza por cupo lleno (HTTP 429, se reinicia en la
    fecha de la suscripción, no el día 1) y los vuelos en vivo son de hoy, no es una falla grave ni algo que el reparador arregle:
    bajar.py reintenta solo cada 6 horas. Si los vuelos en vivo también se atrasan, vuelve a avisar."""
    if nombre != "vuelos-hoy.json":
        return False
    d = os.path.join(raiz or RAIZ, "datos")
    try:
        est = json.load(open(os.path.join(d, "estado.json"), encoding="utf-8")).get("vuelos_hoy") or {}
    except (OSError, ValueError, AttributeError):
        est = {}
    try:
        uso = json.load(open(os.path.join(d, "aerodatabox-uso.json"), encoding="utf-8"))
    except (OSError, ValueError):
        uso = {}
    lleno = "429" in str(est.get("error") or "") or bool(isinstance(uso, dict) and uso.get("pausa_hasta"))
    try:
        vivo = json.load(open(os.path.join(d, "vuelos-vivo.json"), encoding="utf-8"))
        al_dia = vivo.get("fecha") == hoy.isoformat() and bool(vivo.get("aeropuertos"))
    except (OSError, ValueError, AttributeError):
        al_dia = False
    return lleno and al_dia


def exa_en_pausa(nombre, f, hoy, raiz=None):
    """Regla 740 (01-01-2027): cuando Exa avisa que se acabó el saldo gratis del mes (402, «agotado» en exa-uso.json), el pulso,
    «Tu comuna hoy» y la lista de Sala del Senado dejan de usar Exa y sus archivos de gasto no se reescriben hasta el mes nuevo.
    Eso es una pausa informada, no un atraso: sin pagar no hay arreglo. Vale durante el mes agotado y los 2 primeros días del
    siguiente (el saldo vuelve el día 1 y la primera vuelta del pulso del mes reescribe los archivos). Si pasa eso, o si el archivo
    se atrasó antes del último día con gasto de Exa, vuelve a avisar."""
    if nombre not in ("exa-uso.json", "exa-comunas.json", "senado-sala.json"):
        return False
    try:
        uso = json.load(open(os.path.join(raiz or RAIZ, "datos", "exa-uso.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not (isinstance(uso, dict) and uso.get("agotado")):
        return False
    mes = str(uso.get("mes") or "")
    previo = (hoy.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    if not (mes == hoy.strftime("%Y-%m") or (mes == previo and hoy.day <= 2)):
        return False
    if f is None:
        return nombre == "exa-uso.json" and mes == hoy.strftime("%Y-%m")   # regla 741: mes nuevo, aún sin días de gasto
    ultimo = max((str(d) for d in (uso.get("dias") or {})), default="")
    if ultimo and f.isoformat() < ultimo:
        return False    # se atrasó antes de que Exa se agotara: es un atraso real
    if f.strftime("%Y-%m") == mes:
        return True
    # Regla 741 (01-01-2027): el mes nuevo parte con el registro en cero y Exa vuelve a contestar 402 (sigue agotado). Los archivos
    # que quedaron quietos a fines del mes anterior siguen en pausa, siempre que se movieran hasta la última semana de ese mes.
    inicio = dt.date(int(mes[:4]), int(mes[5:7]), 1)
    return (inicio - dt.timedelta(days=1)).strftime("%Y-%m") == f.strftime("%Y-%m") and (inicio - f).days <= 7


def evaluar(cfg, texto, texto_previo, hoy, fecha_commit=None):
    """→ dict con estado (OK, ATRASADO, VACIO, ACHICADO, ILEGIBLE, FALTA) y detalle en español simple."""
    nombre, fuente, dias, grave, dueno, lector = cfg
    r = {"archivo": nombre, "lector": lector, "dueno": dueno, "grave": grave, "estado": "OK", "detalle": ""}
    if texto is None and nombre in NACE_AL_USARSE:
        r.update(detalle="aún sin uso (se crea la primera vez que se usa)")
        return r
    if texto is None:
        r.update(estado="FALTA", detalle="el archivo no existe")
        return r
    if len(texto.strip()) < 3:
        r.update(estado="VACIO", detalle="el archivo está vacío")
        return r
    n = conteo(texto, nombre)
    if n is None:
        r.update(estado="ILEGIBLE", detalle="el archivo está dañado (no se puede leer)")
        return r
    f = fecha_contenido(texto, fuente, hoy, fecha_commit)
    if f is None and n == 0 and nombre in VARIABLES:
        r["detalle"] = "sin registros hoy (normal en este archivo)"
        return r
    if f is None and nombre in MENSUALES and hoy.day <= 7:   # regla 738: el día 1 el mes nuevo parte sin votaciones
        r["detalle"] = "el mes recién empieza: aún sin votaciones (normal la primera semana)"
        return r
    if f is None and exa_en_pausa(nombre, None, hoy):   # regla 741
        r["detalle"] = ("en pausa: Exa sigue sin saldo gratis en el mes nuevo (contestó 402), así que aún no hay gasto que anotar. "
                        "No hay nada roto ni nada que pagar")
        return r
    if f is None:
        r.update(estado="ILEGIBLE", detalle=f"no trae fecha ({fuente})")
        return r
    if fuente not in ("max", "commit") and n:
        n -= 1          # la propia fecha no es contenido
    edad = (hoy - f).days
    r["fecha"], r["edad"], r["elementos"] = f.isoformat(), edad, n
    if edad > dias and receso_f1(nombre, f, hoy):   # regla 659
        r["detalle"] = f"receso de la Fórmula 1: la última carrera fue el {f.strftime('%d-%m-%Y')} y la temporada vuelve en marzo"
        return r
    if edad > dias and receso_liga(nombre, texto, f, hoy):   # regla 722
        r["detalle"] = f"receso del fútbol: la Liga de Primera terminó (tabla final del {f.strftime('%d-%m-%Y')}) y la próxima parte en el verano"
        return r
    if edad > dias and vuelos_cupo_lleno(nombre, hoy):   # regla 739
        r["detalle"] = (f"cupo de AeroDataBox lleno (HTTP 429) desde el {f.strftime('%d-%m-%Y')}: se reintenta solo cada 6 horas; "
                        "los vuelos de hoy salen al día de Vuelos en vivo (Flight-Status y Avionio)")
        return r
    if edad > dias and exa_en_pausa(nombre, f, hoy):   # regla 740
        r["detalle"] = (f"en pausa: Exa avisó que se acabó el saldo gratis del mes (último uso el {f.strftime('%d-%m-%Y')}); "
                        "el saldo vuelve solo el día 1 y la primera vuelta del mes lo reescribe. No hay nada roto ni nada que pagar")
        return r
    if edad > dias:
        r.update(estado="ATRASADO", detalle=f"su contenido es del {f.strftime('%d-%m-%Y')}: {edad} días (máximo {dias})")
        return r
    if n == 0 and nombre in VACIO_ES_BUENO:
        r["detalle"] = "sin pendientes (vacío es lo esperado)"
        return r
    if n == 0:
        r.update(estado="VACIO", detalle="no trae ningún dato")
        return r
    if texto_previo and nombre not in VARIABLES and not (nombre in MENSUALES and hoy.day <= 7) and not cambio_temporada(nombre, texto, texto_previo):
        p = conteo(texto_previo, nombre)
        if p and p >= MINIMO_COMPARABLE and n < p * ACHIQUE:
            r.update(estado="ACHICADO", detalle=f"trae {n} datos y hace 7 días traía {p} (perdió más de la mitad)")
            return r
    if nombre == "salud-idiomas.json":   # regla 170: no basta con que esté al día, cada idioma debe estar sobre el 99 %
        try:
            d = json.loads(texto)
            bajos = [f"{l} {v.get('cobertura')} %" for l, v in (d.get("idiomas") or {}).items() if (v.get("cobertura") or 0) < 99]
        except (ValueError, AttributeError):
            bajos = ["ilegible"]
        if bajos or d.get("ok") is False:
            r.update(estado="INCOMPLETO", detalle="frases sin traducir: " + ", ".join(bajos or ["revisar"]))
            return r
    r["detalle"] = f"del {f.strftime('%d-%m')} ({edad} d) · {n} datos"
    return r


def cronicos(versiones):
    """versiones = [informe de hoy, de hace 1 día, de hace 2, ...] (dicts de salud-sitio.json). → nombres que fallan en todas."""
    vs = [v for v in versiones if v]
    if len(vs) < DIAS_CRONICO + 1:
        return []
    malos = None
    for v in vs[:DIAS_CRONICO + 1]:
        m = {r.get("nombre") for r in v.get("revisiones") or [] if not r.get("ok")}
        malos = m if malos is None else malos & m
    return sorted(x for x in (malos or ()) if x)


def _git(*args):
    try:
        return subprocess.run(["git", "-C", RAIZ, *args], capture_output=True, text=True, timeout=120).stdout
    except Exception:   # noqa: BLE001
        return ""


def version_previa(ruta, dias, hoy):
    sha = _git("rev-list", "-1", f"--before={(hoy - dt.timedelta(days=dias)).isoformat()} 23:59", "HEAD", "--", ruta).strip()
    return _git("show", f"{sha}:{ruta}") if sha else None


def fecha_commit(ruta):
    s = _git("log", "-1", "--format=%cs", "--", ruta).strip()
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


# 12-12-2026 13:51: Germán pidió acceso al Senado por Ley de Transparencia (solicitud 57133, consultas.senado.cl, plazo de respuesta 11-01-2027)
SENADO_SOLICITUD = "acceso pedido al Senado por Ley de Transparencia (solicitud 57133, respuesta a más tardar el 11-01-2027)"


def senado_fuente(res, ruta=None):
    """12-12-2026 (regla 249, Germán: «Por lo visto el Centinela no está funcionando bien»). El centinela solo miraba la fecha de la
    última votación del Senado y avisó recién al día 17 (máximo 16), sin decir la causa: desde el 01-12 el Senado pide verificación
    humana (desafío anti-robots de Cloudflare) en su servicio público de votaciones y el diario no lo salta (regla de la casa).
    Ahora: (1) si la lectura del Senado falla, avisa desde el PRIMER día, con la causa; (2) si el atraso se debe a ese bloqueo
    del Senado, la luz queda en amarillo con la acción pendiente (pedir acceso al Senado), porque reintentar no lo arregla y el
    lector ve las decisiones de Sala del mes desde la fuente oficial que sí responde. Un atraso por otra causa sigue en rojo."""
    ruta = ruta or os.path.join(RAIZ, "datos", "estado.json")
    try:
        ws = (json.load(open(ruta, encoding="utf-8")).get("fuentes") or {}).get("senado_ws") or {}
    except (OSError, ValueError):
        return
    if not ws or ws.get("ok"):
        return
    err = str(ws.get("error") or "sin causa anotada")
    bloqueo = "403" in err
    for r in res:
        if r.get("archivo") != "senado-votaciones.json":
            continue
        if r["estado"] == "ATRASADO" and bloqueo:
            r.update(estado="FUENTE_BLOQUEADA", grave=False, detalle=f"{r['detalle']}; el Senado bloquea la lectura automática de su servicio "
                     f"de votaciones (verificación humana, {err[:60]}). El diario no salta bloqueos: {SENADO_SOLICITUD}")
        elif r["estado"] == "OK":
            r.update(estado="FUENTE_CAIDA", grave=False, detalle=f"la lectura de hoy del voto de cada senador falló ({err[:80]}); se conserva lo ya leído")


# Regla 514: un mismo archivo puede tener una segunda fecha que vigilar; va aparte para no repetir archivos en el manifiesto.
SEGUNDAS_FECHAS = [("gobierno-actual.json", "macro_verificado", 2, True, TAREA_DIA, "Cifras políticas y económicas verificadas hoy (regla 514)"),
                   ("memoria.json", "ultima_en_memoria", 2, True, "memoria.yml", "Memoria: la edición de ayer ya está en Markdown y en la búsqueda (regla 516)")]


def comunas_salud(res):
    """Regla 517: «Tu Comuna Hoy» busca noticias nuevas cada día y en comunas distintas. Alerta si falla la lectura de muchos
    sitios, si quedan pocas comunas con noticias o si «Lo más destacado» repite las comunas de ayer."""
    try:
        d = json.load(open(os.path.join(RAIZ, "datos/comunas-hoy.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return
    c = d.get("cobertura") or {}
    leidas, err, con = c.get("leidas") or 0, c.get("errores") or 0, c.get("con_noticias") or 0
    r = {"archivo": "comunas-hoy.json (salud)", "lector": "Tu Comuna Hoy: lectura diaria de las municipalidades (regla 517)",
         "dueno": "comunas-noticias.yml", "grave": True, "estado": "OK",
         "detalle": f"{leidas} leídas · {err} con error · {con} comunas con noticias"}
    if leidas and err > 0.3 * leidas:
        r.update(estado="VACIO", detalle=f"{err} de {leidas} sitios municipales fallaron ({c.get('errores_tipo') or 'sin detalle'}); revisar comunas-noticias.yml")
    elif con < 30:
        r.update(estado="VACIO", detalle=f"solo {con} comunas con noticias vigentes (mínimo 30)")
    res.append(r)
    rot = d.get("rotacion") or {}
    f = sorted(rot)
    if len(f) >= 2:
        rep = len(set(rot[f[-1]]) & set(rot[f[-2]]))
        r2 = {"archivo": "comunas-hoy.json (rotación)", "lector": "Tu Comuna Hoy: «Lo más destacado» con comunas distintas cada día (regla 517)",
              "dueno": "comunas-noticias.yml", "grave": False, "estado": "OK", "detalle": f"{rep} comunas repetidas respecto del día anterior"}
        if rep > 4:
            r2.update(estado="VACIO", detalle=f"{rep} de {len(rot[f[-1]])} comunas destacadas se repiten del día anterior")
        res.append(r2)


def memoria_completa(res):
    """Regla 516: la búsqueda por significado debe cubrir todos los trozos de la memoria (ninguno sin vector)."""
    try:
        d = json.load(open(os.path.join(RAIZ, "datos/memoria.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return
    r = {"archivo": "memoria.json (vectores)", "lector": "Memoria: búsqueda por significado completa (regla 516)", "dueno": "memoria.yml",
         "grave": True, "estado": "OK", "detalle": f"{d.get('vectores', 0)} vectores · {d.get('sin_vector', 0)} trozos sin vector"}
    if not d.get("vectores") or (d.get("sin_vector") or 0) > 0:
        r.update(estado="VACIO", detalle=f"{d.get('sin_vector', '?')} trozos sin vector de {d.get('trozos', '?')}: la búsqueda por significado está incompleta; correr memoria.yml")
    res.append(r)


def correr(hoy):
    res = []
    for cfg in MANIFIESTO:
        ruta = f"datos/{cfg[0]}"
        try:
            texto = open(os.path.join(RAIZ, ruta), encoding="utf-8", errors="replace").read()
        except OSError:
            texto = None
        res.append(evaluar(cfg, texto, version_previa(ruta, 7, hoy) if texto else None, hoy, fecha_commit(ruta)))
    for cfg in SEGUNDAS_FECHAS:
        try:
            texto = open(os.path.join(RAIZ, f"datos/{cfg[0]}"), encoding="utf-8", errors="replace").read()
        except OSError:
            texto = None
        r = evaluar(cfg, texto, None, hoy, None)
        r["archivo"] = f"{cfg[0]} ({cfg[1]})"
        res.append(r)
    memoria_completa(res)
    comunas_salud(res)
    senado_fuente(res)
    conocidos = {c[0] for c in MANIFIESTO}
    nuevos = sorted(f for f in os.listdir(os.path.join(RAIZ, "datos"))
                    if f.endswith((".json", ".csv")) and f not in conocidos and f not in ("aerodatabox-uso.json", "descubrimiento.json",
                                                                                         "difusion-estado.json", "envio-manana.json",
                                                                                         "gasto-funcional.json", "padron-camara.json", "centinela.json",
                                                                                         "imacec.csv", "pronunciacion-nombres.json"))
    vers = []
    for k in range(DIAS_CRONICO + 1):
        t = open(os.path.join(RAIZ, "datos/salud-sitio.json"), encoding="utf-8").read() if k == 0 else version_previa("datos/salud-sitio.json", k, hoy)
        try:
            vers.append(json.loads(t) if t else None)
        except ValueError:
            vers.append(None)
    return res, cronicos(vers), nuevos


PREGUNTAS = ("Existe algún error del Newsletter?", "Existe algún contenido incompleto o desactualizado por corregir y mejorar?",
             "Haz realizado una auditoría profunda y completa?")   # Germán, 04-12-2026 13:45 (regla 144): van en cada revisión


def edicion_publicada(hoy):
    """¿Está la edición de hoy en GitHub? True, False o None (no se pudo comprobar)."""
    import urllib.request
    url = f"https://raw.githubusercontent.com/germanperey/cofrade-datos/ediciones/Cofrade-News-{hoy.isoformat()}.html"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
            return r.status == 200
    except Exception as ex:   # noqa: BLE001
        return False if getattr(ex, "code", None) == 404 else None


def revisar_edicion(hoy):
    """Regla 185 (10-12-2026): el centinela ya no delega el contenido de la edición en el Auditor (que corre a la 01:17, antes de que
    exista la edición del día). Lee la edición publicada y aplica el contrato de la puerta (5 balas, sin repetir, con su medio) y el
    conteo de secciones. → lista de fallas, o None si no se pudo leer."""
    import urllib.request
    sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
    import puerta as P
    url = f"https://raw.githubusercontent.com/germanperey/cofrade-datos/ediciones/Cofrade-News-{hoy.isoformat()}.html"
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            h = r.read().decode("utf-8", "replace")
    except Exception:   # noqa: BLE001
        return None
    fallas = P.contrato_edicion(h)
    n = len([x for x in P.secciones(h) if re.match(r"^\d+\.", x)])
    if n < 22:
        fallas.append(f"la edición trae {n} secciones numeradas (deben ser 22)")
    return fallas


def respuestas(res, cron, nuevos, edicion, contenido=None):
    """Las 3 preguntas de Germán respondidas con lo que el centinela acaba de revisar (regla 144)."""
    malos = [r for r in res if r["estado"] != "OK"]
    graves = [r for r in malos if r["grave"]]
    err = [f"{r['lector']} ({r['detalle']})" for r in graves] + [f"{c} sin resolver hace días" for c in cron]
    if edicion is False:
        err.insert(0, "la edición de hoy no está publicada en GitHub")
    err = [f"edición de hoy: {x}" for x in (contenido or [])] + err
    inc = [f"{r['lector']} ({r['detalle']})" for r in malos if not r["grave"]] + [f"datos/{n} sin vigilancia" for n in nuevos]
    revisado = f"{len(res)} archivos de datos con su fecha y su tamaño contra hace 7 días, los avisos crónicos del Vigía"
    revisado += (", que la edición de hoy esté publicada" if edicion is not None and edicion != "pendiente"
                 else ", la hora de la edición de hoy (aún no sale: se genera cerca de las 7:00)" if edicion == "pendiente" else "")
    revisado += (", y por dentro: 5 balas de «Lo que mueve la aguja hoy», sin repetir y con su medio, y sus 22 secciones"
                 if contenido is not None else ("" if edicion == "pendiente" else "; no pude leer la edición por dentro"))
    no = "" if edicion is not None else "; no pude comprobar si la edición de hoy está publicada (GitHub no respondió)"
    return [f"1) {PREGUNTAS[0]} " + ("No." if not err else f"Sí, {len(err)}: " + "; ".join(err[:6])),
            f"2) {PREGUNTAS[1]} " + ("No." if not inc else f"Sí, {len(inc)}: " + "; ".join(inc[:6])),
            f"3) {PREGUNTAS[2]} " + ("Sí" if edicion is not None else "Casi") + f": revisé {revisado}{no}."]


def aprendizaje_vigente():
    """Lecciones REINCIDENTES (datos/aprendizaje/lecciones.json) y flujos que el Auditor de cierre vio fallar sin recuperarse."""
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = {"reincidencias": [], "sin_recuperar": []}
    try:
        L = json.load(open(os.path.join(raiz, "datos", "aprendizaje", "lecciones.json"), encoding="utf-8"))
        out["reincidencias"] = [x["leccion"][:160] for x in L if x.get("veces", 1) > 1 or x.get("reincide_de")][:10]
    except Exception:  # noqa: BLE001
        pass
    try:
        out["sin_recuperar"] = json.load(open(os.path.join(raiz, "datos", "auditor-cierre.json"), encoding="utf-8")).get("sin_recuperar") or []
    except Exception:  # noqa: BLE001
        pass
    out["voces"] = voces_consecuentes(raiz)
    return out


def voces_consecuentes(raiz):
    """Regla 437 (20-12-2026, Germán: «auditar, todos los días, con cada uno de los agentes auditores y el centinela, que las voces sean
    consecuentes»). Lee la última revisión del Auditor de voces: cada idioma con frases de hoy sin grabar (sonarían con la voz del
    teléfono y no con Catalina, Emma, Francisca, Denise o Katja) o con una falla de voz queda anotado."""
    try:
        d = json.load(open(os.path.join(raiz, "datos", "auditor-voces.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    out = []
    for l, x in sorted((d.get("grabacion") or {}).items()):
        if not isinstance(x, dict):
            continue
        sin = x.get("sin_grabar") or []
        if x.get("falla"):
            out.append(f"{l}: {x['falla'][:150]}")
        elif l == "es" and (sin or (x.get("cobertura") is not None and x["cobertura"] < 1)):
            out.append(f"es: {len(sin) or 'algunas'} frases de hoy sin la voz de Catalina" + (f" («{sin[0][:60]}»)" if sin else ""))
    for l, x in sorted((d.get("uso") or {}).items()):
        if isinstance(x, dict) and "voz del aparato" in str(x.get("falla", "")):
            out.append(f"{l}: {x['falla'][:150]}")
    return out[:10]


def main(argv):
    hoy, salida = ahora_cl().date(), None
    try:
        if "--hoy" in argv:
            hoy = dt.date.fromisoformat(argv[argv.index("--hoy") + 1])
        if "--json" in argv:
            salida = argv[argv.index("--json") + 1]
    except (IndexError, ValueError):
        print(__doc__)
        return 3
    res, cron, nuevos = correr(hoy)
    malos = [r for r in res if r["estado"] != "OK"]
    graves = [r for r in malos if r["grave"]]
    print(f"CENTINELA {hoy.isoformat()} · {len(res)} archivos · {len(res) - len(malos)} al día · {len(graves)} graves · {len(malos) - len(graves)} avisos · {len(cron)} crónicos")
    for r in res:
        print(("OK      " if r["estado"] == "OK" else ("GRAVE   " if r["grave"] else "AVISO   ")) + f"{r['archivo']} · {r['lector']} · {r['estado']} · {r['detalle']} · dueño {r['dueno']}")
    for c in cron:
        print(f"CRÓNICO {c} · el Vigía lo marca en falla hace {DIAS_CRONICO} días o más y nadie lo ha resuelto")
    for n in nuevos:
        print(f"NUEVO   datos/{n} · no está en el manifiesto del centinela: agrégalo a MANIFIESTO con su fecha y su límite")
    # 20-12-2026 (regla 435, Germán: «que sea parte del aprendizaje de todos los Agentes Auditores y del Centinela»): el centinela
    # recuerda en cada vuelta las lecciones que ya fallaron más de una vez y las fallas que el Auditor de cierre vio sin recuperarse
    aprendizaje = aprendizaje_vigente()
    try:   # regla 440: el centinela muestra la memoria completa de errores que no se pueden repetir
        import memoria_errores
        aprendizaje["memoria"] = len(memoria_errores.imprimir(None, 60))
    except Exception:  # noqa: BLE001
        pass
    for x in aprendizaje["reincidencias"]:
        print(f"REINCIDENCIA {x}")
    for x in aprendizaje["voces"]:
        print(f"VOZ INCONSECUENTE {x} · el Auditor de voces la manda a grabar de nuevo (regla 437)")
    for x in aprendizaje["sin_recuperar"]:
        print(f"SIN RECUPERAR {x} · falló ayer y no volvió a salir bien (Auditor de cierre)")
    edicion = edicion_publicada(hoy) if "--sin-red" not in argv else None
    # 13-12-2026 (regla 272): la edición se genera cerca de las 7:00. Antes de las 8:00, que aún no esté en GitHub no es una falla
    # (igual que el Semáforo, regla 245): se anota como «pendiente» y no pinta el Centinela de rojo de madrugada.
    if edicion is False and hoy == ahora_cl().date() and ahora_cl().hour < 8:
        edicion = "pendiente"
    contenido = revisar_edicion(hoy) if edicion is True else None
    for x in contenido or []:
        print(f"GRAVE   edición de hoy · {x}")
    resp = respuestas(res, cron, nuevos, edicion, contenido)
    print("PREGUNTAS DE GERMÁN (responderlas siempre al final del aviso):")
    for x in resp:
        print("  " + x)
    if salida:
        json.dump({"fecha": hoy.isoformat(), "preguntas": resp, "generado": ahora_cl().isoformat(timespec="minutes"), "archivos": res, "cronicos": cron,
                   "sin_manifiesto": nuevos, "edicion": contenido, "aprendizaje": aprendizaje, "graves": len(graves) + len(cron) + len(contenido or []), "avisos": len(malos) - len(graves) + len(nuevos)},
                  open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 2 if graves or cron or edicion is False or contenido else (1 if malos or nuevos else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
