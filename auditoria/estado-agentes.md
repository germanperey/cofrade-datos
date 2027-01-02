# Estado de la plataforma y de los agentes · 2027-01-02 17:05 UTC

Período auditado: desde 2027-01-01T17:00:35Z (commit base `087ecbf3`) hasta ahora.

CodeRabbit: este archivo no se fusiona. Revísalo junto con el código del día y responde en español de Chile:
1. ¿Las reparaciones de los agentes atacan la causa del problema o solo el síntoma?
2. ¿Algún flujo que falló se repite y su arreglo no está en el código del día?
3. ¿Las reglas nuevas tienen su prueba en pruebas.py y el código cumple lo que dicen?
4. ¿Hay riesgos de seguridad, de datos personales (Ley 21.719) o de costos (servicios pagados) en lo que cambió?

## Flujos que fallaron
- Voz neuronal: 2 fallas
- Radio Cofradía: 1 falla

## Semáforo (generado 2027-01-02T17:00:29Z)
- AMARILLO · Fuentes por noticia: 39 de 86 noticias (45 %) con dos o más medios · 225 fuentes sanas en el directorio. Desde el 31-12-2026: +7 puntos y +7 fuentes. · 📈 Meta en curso (verde desde 60 %): sube con el buscador diario de fu
- AMARILLO · Auditor de voces: Se están grabando las frases nuevas de hoy (pt: 2 con la voz del aparato mientras tanto). La próxima revisión lo confirma. · 🔧 En reparación automática desde las 13:10; si sigue así, el Agente de Clau
- AMARILLO · Crecimiento de lectores: Falta tu paso: crear la cuenta de YouTube, Bluesky y Telegram y guardar su clave en GitHub (Settings → Secrets and variables → Actions). Bajaron 24 % los lectores de Chile. Lectores de Chile: 22 al dí

## Acciones del Agente reparador
- 2027-01-02T16:10:25Z · relanzar auditor-voces.yml · Auditor de voces en amarillo · ok
- 2027-01-02T15:55:23Z · relanzar vigia.yml · Vigía del sitio en rojo · ok
- 2027-01-02T15:30:25Z · relanzar vigia.yml · Centinela en amarillo · ok
- 2027-01-02T15:30:25Z · relanzar centinela.yml · Centinela en amarillo · ok
- 2027-01-02T15:00:30Z · relanzar auditor-voces.yml · Auditor de voces en rojo · ok
- 2027-01-02T14:25:22Z · relanzar voz-maestra.yml · no partió a las 14:05 UTC (reloj de GitHub) · ok
- 2027-01-02T14:00:29Z · relanzar auditor-voces.yml · Auditor de voces en rojo · ok
- 2027-01-02T13:55:21Z · relanzar vigia.yml · Centinela en amarillo · ok
- 2027-01-02T13:55:21Z · relanzar centinela.yml · Centinela en amarillo · ok
- 2027-01-02T12:55:24Z · relanzar vigia.yml · Vigía del sitio en rojo · ok
- 2027-01-02T12:55:24Z · relanzar auditor-voces.yml · Auditor de voces en rojo · ok
- 2027-01-02T11:55:23Z · relanzar auditor-audios.yml · Auditor de audios en rojo · ok
- 2027-01-02T11:45:23Z · relanzar auditor-voces.yml · Auditor de voces en rojo · ok
- 2027-01-02T10:10:51Z · relanzar guardian-idiomas.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-02T10:10:51Z · relanzar auditor-visual.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-02T09:10:25Z · relanzar guardian-idiomas.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-02T09:10:25Z · relanzar auditor-visual.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-02T07:30:23Z · relanzar auditor-voces.yml · Auditor de voces en amarillo · ok
- 2027-01-01T20:00:49Z · relanzar guardian-idiomas.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-01T20:00:49Z · relanzar auditor-visual.yml · Revisión visual en 5 idiomas en amarillo · ok
- 2027-01-01T19:25:39Z · relanzar auditor-voces.yml · Auditor de voces en amarillo · ok
- 2027-01-01T18:15:35Z · relanzar auditor-voces.yml · Auditor de voces en amarillo · ok

## Reglas nuevas en herramientas/correcciones-vivas.md
- 744 · Voz en amarillo por una prueba corta lenta, con la lectura completa limpia (01-01-2027)
- 745 · Panoramas no retraduce lo que no cambió (01-01-2027)
- 746 · La cuña de Inbestu da su correo (01-01-2027)
- 747 · Podcast antes que Radios en el Índice (01-01-2027)
- 748 · Un robot no crea archivos de datos sin vigilancia del Centinela (02-01-2027)
- 749 · El guionista evita frases iguales entre programas (02-01-2027)
- 750 · El glosario entra a la prueba por la entrada estándar, y «Directorio de fuentes» sin credencial guardada (02-01-2027)
- 751 · Brillo en secuencia y «Volver al Índice» más grande (02-01-2027)
- 752 · Portada «Amanecer ajustado» (piloto B2) en modo claro (02-01-2027)
- 753 · Portada «B2 Pro» con la noticia de mayor impacto del día (02-01-2027)
- 754 · En el Índice, el botón ya abierto sigue en la secuencia con brillo plateado (02-01-2027)
- 755 · La portada nueva se traduce completa y el audio cambia de idioma (02-01-2027)
- 756 · Fuera la galería «Así se ve por dentro» de la portada (02-01-2027)
- 757 · La noticia del día se traduce con las mismas frases del audio (02-01-2027)
- 758 · El panel de la «i» no se vuelve a abrir solo (02-01-2027)
- 759 · El vigía revisa la portada nueva, no la galería que salió (02-01-2027)
- 760 · La voz maestra (Gemini) enseña a las voces gratis (02-01-2027)
- 761 · El auditor de voces mira una última vez al vencer la espera (02-01-2027)
- 762 · Más fuentes por noticia en Economía, Política, Emprendimiento e Inmobiliario (02-01-2027)
- 763 · El Centinela no acusa el reinicio mensual de los contadores de gasto (02-01-2027)

## Cambios: 562 commits (297 de datos automáticos, 265 de código o reglas)
- reparador-cofrade: 195
- cofrade-datos: 177
- Centinela Cofrade News: 34
- auditor-voces: 24
- Auditor visual Cofrade News: 24
- Germán Perey: 19
- vigia-cofrade: 17
- Claude: 15
- auditor-audios: 9
- publicar-sitio: 8
- guardian-idiomas: 7
- Tu comuna hoy Cofrade News: 5
- oido-diario: 5
- probar-idiomas: 5
- Auditor de cierre Cofrade News: 4
- Traductor de respaldo Cofrade News: 3
- fuentes-cofrade: 2
- Respaldo Cofrade News: 2
- Agente reparador: 1
- cofrade-news: 1
- Agente de gobierno: 1
- Traducir Sé-tantos Cofrade News: 1
- Traducir Tendencias Cofrade News: 1
- agente-claude: 1
- Registro de municipalidades Cofrade News: 1

### Commits de código o reglas
- Envío de la mañana 2027-01-02
- Auditor de audios 2027-01-02 OK
- Auditor de voces 2027-01-02 OK
- Auditor externo 2027-01-02
- Puerta 2027-01-02
- Auditor de voces 2027-01-02 con fallas
- Naves del Estrecho 2027-01-02T16:20
- Video del día en redes 2027-01-02
- Memoria de ediciones 2027-01-02
- Índice y ediciones completas permanentes 2027-01-02T16:00
- Tu comuna hoy 2027-01-02 12:56
- Tu comuna hoy 2027-01-02 12:54
- Centinela de contenidos 2027-01-02 12:44 (GitHub)
- Centinela: el reinicio mensual de los contadores de gasto no es contenido perdido (regla 763)
- Auditor de voces 2027-01-02 con fallas
- Notas Cofrade 2027-01-02T15:38
- Oído diario: lo que aprendieron las voces 2027-01-02
- Centinela de contenidos 2027-01-02 12:31 (GitHub)
- Centinela de contenidos 2027-01-02 12:25 (GitHub)
- Naves del Estrecho 2027-01-02T15:25
- Auditor de cierre 2027-01-02 (GitHub)
- Notas Cofrade: imágenes 2027-01-02T15:20
- Auditor de voces 2027-01-02 OK
- Exa con saldo: se levanta la pausa (Germán abonó US$10)
- Piloto de conductoras con voz limpia (Salomé, Elvira, Paloma, Catalina)
- Puerta 2027-01-02
- Auditor de audios 2027-01-02 OK
- Centinela de contenidos 2027-01-02 11:43 (GitHub)
- Centinela de contenidos 2027-01-02
- Voz maestra 2027-01-02
- Indicadores explicados 2027-01-02T14:30
- Auditor de voces 2027-01-02 con fallas
- Oído diario: lo que aprendieron las voces 2027-01-02
- Directorio de fuentes 2027-01-02
- Puerta 2027-01-02
- Fuentes v2 encendida tras la prueba gemela: 29 a 37 de 86 (762)
- Triple respaldo 2027-01-02
- Auditor de voces 2027-01-02 con fallas
- Fuentes v2: medios regionales y umbral 0,4 con bajada (762)
- Memoria de ediciones 2027-01-02
- Índice y ediciones completas permanentes 2027-01-02T14:00
- Fuentes v2: diagnóstico en la prueba gemela (762)
- Voz maestra 2027-01-02
- Más fuentes por noticia: búsqueda v2 con prueba gemela (762)
- Centinela de contenidos 2027-01-02 10:56 (GitHub)
- Centinela de contenidos 2027-01-02 10:53 (GitHub)
- Auditor de voces: una última mirada al vencer la espera de la grabación (761)
- Voz maestra: la voz pagada del Resumen enseña a las voces gratis (760)
- Revisión visual 2027-01-02 (GitHub)
- Auditor de voces 2027-01-02 con fallas
- Memoria de ediciones 2027-01-02
- Auditor de voces 2027-01-02 con fallas
- Video del día en redes 2027-01-02
- Memoria de ediciones 2027-01-02
- Índice y ediciones completas permanentes 2027-01-02T13:00
- Despliegue de cofrad.es 2027-01-02T13:00
- Envío de la mañana 2027-01-02
- Puerta 2027-01-02
- Despliegue de cofrad.es 2027-01-02T12:43
- Juegos del día 2027-01-02T12:43
- Portada: la noticia del día se traduce con las frases del audio en cada idioma (regla 757)
- Notas Cofrade 2027-01-02T12:42
- Glosario diario 2027-01-02
- Archivo de Ciencia 2027-01-02T12:35
- Indicadores explicados 2027-01-02T12:32
- Centinela de contenidos 2027-01-02 09:25 (GitHub)
- Video del día en redes 2027-01-02
- Notas Cofrade: imágenes 2027-01-02T12:20
- Auditor de voces 2027-01-02 con fallas
- Despliegue de cofrad.es 2027-01-02T12:07
- Portada traducida completa con audio por idioma (755) y sin galería «Así se ve por dentro» (756)
- Salud de idiomas 2027-01-02T12:03
- Salud de idiomas 2027-01-02T12:02
- Memoria de ediciones 2027-01-02
- Puerta 2027-01-02
- Traductor de respaldo 2027-01-02
- Índice y ediciones completas permanentes 2027-01-02T12:00
- Salud de idiomas 2027-01-02T12:00
- Panoramas por ciudad 2027-01-02T11:59
- Auditor visual 2027-01-02

