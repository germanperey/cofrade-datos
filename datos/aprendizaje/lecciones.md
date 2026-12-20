# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-20. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

- REINCIDENCIA · Una prueba nueva de pruebas.py se sube SIEMPRE en el mismo envío que el código que prueba, después de correr las 308 pruebas completas: el robot de Datos oficiales corre todas y falla si van separadas. (vigila: Datos oficiales del día (pruebas.py)) · desde 2026-12-16, repetida 2 veces
  Comprobación: Antes de cada push: python3 pruebas.py termina en «N de N»; el Auditor de cierre clasifica la falla como «prueba de pruebas.py que no calzó con el código».
- REINCIDENCIA · Si cambia un texto que el lector dice (noticias de comunas, traducciones), la voz de Catalina se graba de nuevo al tiro, esperando a que el sitio ya muestre el texto nuevo; ninguna frase en español puede quedar con la voz del teléfono. (vigila: Auditor de voces) · desde 2026-12-20, repetida 2 veces
  Comprobación: comunas-noticias.yml relanza voz-neuronal.yml; auditor_voces FALTAN_MAX es=0; Centinela VOZ INCONSECUENTE; prueba voz_consecuente_437.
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
- La memoria de errores solo crece: un robot que guarda lecciones las junta con la copia de GitHub antes de subir (nunca pisa con -X theirs). (vigila: Auditor de cierre) · desde 2026-12-20
  Comprobación: auditor-cierre.yml corre --fusionar con origin/main; prueba voz_consecuente_437.
- Cumplir la regla 426: Traducciones rotas en alemán y francés («Mainstremainstre…», «mainmainmain…») · desde 2026-12-19
- Cumplir la regla 427: Resumen en portugués levemente más lento · desde 2026-12-19
- Cumplir la regla 428: Voz en francés y alemán con «3 de 7 frases con la voz del aparato» y nadie regrababa (Agente reparador) · desde 2026-12-19
- Cumplir la regla 429: Apellidos con Sh o Sch suenan «Ch» en español · desde 2026-12-19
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
