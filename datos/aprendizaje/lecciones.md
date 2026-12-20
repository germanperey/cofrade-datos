# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-16. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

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
- Acota la duración de las pruebas de síntesis fijando un tiempo máximo estricto por frase grabada. (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: Comprobar que el flujo 'Prueba de acento de Emma' termine en menos de 10 minutos y con tope por frase.
- Corrige anomalías de tono y valida que la prueba de palabras no emita pitidos antes de aprobar. (vigila: Auditor de audios) · desde 2026-12-18
  Comprobación: Ejecutar la prueba de palabras de Emma verificando código de salida 0 y audio limpio.
- Verifica que ningún bloque traducido retenga párrafos en español antes de purgar la caché. (vigila: Guardián de idiomas) · desde 2026-12-18
  Comprobación: Revisar que pt-1280 y fr-1280 tengan cero párrafos en español en bloques parlamentarios.
- Dosifica las consultas visuales para no consumir la cuota de Cloudflare y quedar a ciegas. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-18
  Comprobación: Chequear que las revisiones visuales completen todas las vistas sin recibir error HTTP 429.
- Actualiza las pruebas unitarias en pruebas.py cada vez que modifiques o agregues flujos disparadores al sistema. (vigila: Centinela de contenidos) · desde 2026-12-16
  Comprobación: pytest pruebas.py -k centinela_visual_y_leermas_253_254
- Valida la existencia del archivo datos/senado-sala.json antes de ejecutar operaciones de control de versiones. (vigila: Centinela de contenidos) · desde 2026-12-16
  Comprobación: test -f datos/senado-sala.json
- Verifica que ninguna oferta vencida figure abierta y relanza la revisión visual tras limpiar la caché de traducción. (vigila: Guardián de idiomas) · desde 2026-12-16
  Comprobación: python3 -c "import json; d=json.load(open('edicion/pt.json')); assert not any('Calculado por Cofrade' in p for p in d['parrafos'])"
