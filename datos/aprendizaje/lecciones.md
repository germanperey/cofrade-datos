# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-20. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

- REINCIDENCIA · Una prueba nueva de pruebas.py se sube SIEMPRE en el mismo envío que el código que prueba, después de correr las 308 pruebas completas: el robot de Datos oficiales corre todas y falla si van separadas. (vigila: Datos oficiales del día (pruebas.py)) · desde 2026-12-16, repetida 2 veces
  Comprobación: Antes de cada push: python3 pruebas.py termina en «N de N»; el Auditor de cierre clasifica la falla como «prueba de pruebas.py que no calzó con el código».
- REINCIDENCIA · Cuando GitHub se cae (no conecta al puerto 443, error 503, «bad pack header», «RPC failed») no es un error del programa: el Agente reparador relanza el flujo y basta confirmar que la corrida siguiente salió bien. (vigila: Agente reparador del Semáforo) · desde 2026-12-18, repetida 2 veces
  Comprobación: El Auditor de cierre marca la falla como «caída o red de GitHub» y «se recuperó solo»; si no se recuperó en el día, es REINCIDENCIA.
- Instalar ffmpeg con reintentos y sin depender de que todos los repositorios del servidor respondan (packages.microsoft.com dio 403 y Radio Cofradía no grabó). (vigila: Auditor de audios) · desde 2026-12-16
  Comprobación: Los 27 flujos con ffmpeg usan «(sudo apt-get update -qq || true)» y 3 intentos con Acquire::Retries=3.
- Todo «git add» de un archivo que el programa puede no crear (porque la fuente no respondió) usa «git add -A datos» o revisa antes que exista. (vigila: Centinela de contenidos) · desde 2026-12-16
  Comprobación: Senado vía Exa ya usa «git add -A datos»; el Auditor de cierre clasifica «archivo esperado que no se creó».
- En ffmpeg, cada entrada se lleva al mismo formato (aformat=sample_fmts=fltp:channel_layouts=mono y asetpts) antes de unirlas con concat: las versiones nuevas del servidor rechazan mezclas. (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: herramientas/prueba_palabras_emma.py corregido; se probó el filtro.
- Un paso que graba muchas frases necesita tiempo según cuántas son: la Prueba de acento de Emma se cortó a los 12 minutos. (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: La prueba de acento quedó con 25 minutos por paso y 55 en total.
- Antes de agregar una palabra suelta al diccionario de pronunciación, revisar que no sea una comuna, ciudad o palabra común («Serena» hizo decir «La Serína»). (vigila: Auditor de voces) · desde 2026-12-20
  Comprobación: Prueba la_serena_bien_dicha_433 y cruce del diccionario con las 346 comunas.
- Ninguna noticia que cuente algo que ya ocurrió (un encendido, una ceremonia) ni con fecha de término que la nota no escribe se publica como vigente. (vigila: Tu comuna hoy (robot)) · desde 2026-12-20
  Comprobación: comunas_noticias.py: PASADO, fecha_en_texto y basico(); regla 432 en la puerta.
- Rechazar traducciones en bucle (vigila: Guardián de idiomas) · desde 2026-12-19
  Comprobación: Verificar traducciones en bucle en el guardián
- Ajustar la velocidad del resumen (vigila: Auditor de audios) · desde 2026-12-19
  Comprobación: Verificar la velocidad del resumen en portugués
- Regrabar la voz cuando el lector usa la voz del aparato (vigila: Auditor de voces) · desde 2026-12-19
  Comprobación: Verificar la grabación de la voz en francés y alemán
- Corregir el diccionario de nombres (vigila: Guardián de idiomas) · desde 2026-12-19
  Comprobación: Verificar el diccionario de nombres en español
