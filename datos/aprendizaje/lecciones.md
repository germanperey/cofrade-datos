# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2027-01-02. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

- REINCIDENCIA · Una prueba nueva de pruebas.py se sube SIEMPRE en el mismo envío que el código que prueba, después de correr las 308 pruebas completas: el robot de Datos oficiales corre todas y falla si van separadas. (vigila: Datos oficiales del día (pruebas.py)) · desde 2026-12-16, repetida 5 veces
  Comprobación: Antes de cada push: python3 pruebas.py termina en «N de N»; el Auditor de cierre clasifica la falla como «prueba de pruebas.py que no calzó con el código». 29-12 (regla 699): herramientas/antes_de_subir.py corre además las pruebas que leen cada archivo de código tocado; prueba antes_de_subir_archivos_tocados_699.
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
- Las frases del índice y las respuestas que llevan un nombre adentro (sección, tema) también se graban; si no, suenan con la voz del teléfono. (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: Regla 407.
- Un newsletter en un idioma se escucha con una sola voz de principio a fin (en inglés, siempre la misma voz femenina). (vigila: Auditor de voces) · desde 2026-12-17
  Comprobación: Regla 398.
- Las siglas se pronuncian bien en todas las voces (IA no es «la primera A»; UF, IPC, TPM, BTU), con el diccionario común datos/siglas.json. (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: Regla 414.
- En español los apellidos con Sh o Sch se dicen «Ch» (Schalper = «Chalper»); una palabra del diccionario de pronunciación no puede romper un nombre de comuna o ciudad (La Serena). (vigila: Auditor de voces) · desde 2026-12-19
  Comprobación: Reglas 429 y 433.
- Los nombres de los locutores se dicen sin tono de exclamación, con la sílaba fuerte suave y alargada (CataLIna, LoRENzo, PaLOma); pausas suaves, nunca bruscas, y respiros en las frases largas. (vigila: Auditor de voces) · desde 2026-12-17
  Comprobación: Reglas 395, 396 y 422.
- Emma debe sonar a hispanohablante nativa en cada palabra en español («exacto» sonaba extranjero). (vigila: Auditor de voces) · desde 2026-12-18
  Comprobación: Regla 418.
- El resumen de audio sale cada mañana en los 5 idiomas: que falte francés, portugués o alemán es gravísimo (sponsors y embajadas); no repite noticias y cuenta las más importantes. (vigila: Auditor de audios) · desde 2026-12-19
  Comprobación: Reglas 404, 423 y 425.
- Los ajustes de velocidad que pidió Germán se mantienen sin cambiar el tono: resumen en portugués 7 % más lento y en francés 3 % más lento. (vigila: Auditor de audios) · desde 2026-12-19
  Comprobación: Regla 427 y pedido del 19-12.
- Toda cifra y toda noticia va con su fuente enlazada; en cada noticia se hace el máximo esfuerzo por citar una segunda fuente. (vigila: Centinela de contenidos) · desde 2026-12-19
  Comprobación: Reglas 52 y 430.
- Los datos se revisan al día antes de publicar: mercados, IMACEC oficial, desocupación, TPM y proyecciones vigentes. (vigila: Centinela de contenidos) · desde 2026-12-17
  Comprobación: Reglas 41, 43, 392 y 393.
- Las cifras del Congreso deben calzar entre recuadros, barra y «Detalles»; votaciones completas, sin repetir, desde la fuente oficial y actualizadas a diario sin ayuda humana. (vigila: Centinela de contenidos) · desde 2026-12-16
  Comprobación: Reglas 77, 82 y 388.
- Sin crónica policial en el diario; Turismo sin temas que dividen a los chilenos. (vigila: Centinela de contenidos) · desde 2026-12-08
  Comprobación: Reglas 169 y 174.
- Las Efemérides no llevan «(en la imagen)» y todo aviso de marejadas dice su lugar. (vigila: Centinela de contenidos) · desde 2026-11-27
  Comprobación: Reglas 55 y 56.
- Los Panoramas cambian cada 1 o 2 días, con 6 opciones por ciudad, mezclando pagados y gratuitos. (vigila: Centinela de contenidos) · desde 2026-12-16
  Comprobación: Pedido del 16-12-2026.
- Cada noticia ampliada (página «Cofrade») lleva imagen; nunca solo texto. (vigila: Centinela de contenidos) · desde 2026-12-17
  Comprobación: Reglas 399 y pedido del 17-12-2026.
- El horóscopo da solo la opinión mayoritaria, sin astrología celta, y el del mes siguiente aparece el último día del mes. (vigila: Centinela de contenidos) · desde 2026-11-30
  Comprobación: Reglas 83 a 88.
- Ningún texto queda sin traducir en los 5 idiomas, y una traducción en bucle o con basura («mainmainmain…») se rechaza y se purga. (vigila: Guardián de idiomas) · desde 2026-12-19
  Comprobación: Reglas 170, 171 y 426.
- Una luz amarilla de Idiomas en el Panel es urgente y se repara el mismo día. (vigila: Guardián de idiomas) · desde 2026-12-17
  Comprobación: Reglas 391 y 394.
- Germán pidió decenas de veces «más aire»: los espacios entre bloques, gráficos y fuentes no se achican nunca. (vigila: Revisión visual) · desde 2026-12-01
  Comprobación: Reglas 91 a 115.
- En los avisos, los botones que van juntos tienen el mismo tamaño; y al tocar un indicador se pinta beige con su explicación dorada al lado. (vigila: Revisión visual) · desde 2026-12-18
  Comprobación: Reglas 383 y 416.
- La edición sale antes de las 7:00; si GitHub no parte un flujo, el reloj de Cloudflare lo parte. (vigila: Agente reparador) · desde 2026-11-26
  Comprobación: Reglas 50 y 413.
- Todo cambio o corrección se aplica a todas las ediciones futuras, no solo a la del día. (vigila: Auditor de cierre) · desde 2026-12-17
  Comprobación: Regla permanente del 17-12-2026.
- El aviso flotante de auspicios sale cada 2 minutos: 8 s una sección y enseguida 8 s el Patrocinador Principal; los auspicios se pagan mes a mes y por adelantado. (vigila: Centinela de contenidos) · desde 2026-12-18
  Comprobación: Reglas 416 y 418.
- Antes de agregar una palabra suelta al diccionario de pronunciación, revisar que no sea una comuna, ciudad o palabra común («Serena» hizo decir «La Serína»). (vigila: Auditor de voces) · desde 2026-12-20
  Comprobación: Prueba la_serena_bien_dicha_433 y cruce del diccionario con las 346 comunas.
- Ninguna noticia que cuente algo que ya ocurrió (un encendido, una ceremonia) ni con fecha de término que la nota no escribe se publica como vigente. (vigila: Tu comuna hoy (robot)) · desde 2026-12-20
  Comprobación: comunas_noticias.py: PASADO, fecha_en_texto y basico(); regla 432 en la puerta.
- La memoria de errores solo crece: un robot que guarda lecciones las junta con la copia de GitHub antes de subir (nunca pisa con -X theirs). (vigila: Auditor de cierre) · desde 2026-12-20
  Comprobación: auditor-cierre.yml corre --fusionar con origin/main; prueba voz_consecuente_437.
- La lectura completa de las noticias en español la hace siempre Catalina, del encabezado a la última sección; el resumen y los podcasts tienen sus propias voces. Ninguna frase puede sonar con la voz del teléfono. (vigila: Auditor de voces) · desde 2026-12-20
  Comprobación: Reglas 398, 407 y 437: Auditor de voces con cero frases sin grabar en español.
- En «Tu Comuna Hoy» la voz lee solo las noticias (nunca las reglas ni el código para municipalidades) y cada noticia parte con «En <comuna>,». (vigila: Tu comuna hoy (robot)) · desde 2026-12-20
  Comprobación: Reglas 434 y 439.
- Nada vencido se publica como vigente: una convocatoria cerrada no sale como «Postulación abierta», ni una feria o evento que ya ocurrió. (vigila: Centinela de contenidos) · desde 2026-12-20
  Comprobación: Reglas 47, 382 y 432.
- «Lo que mueve la aguja hoy» lleva siempre 5 noticias de interés nacional, sin repetir un mismo hecho, sin lo que ya anuncia la franja roja y nunca una noticia de una comuna (salvo algo de alto impacto, como la muerte de un alcalde). (vigila: Centinela de contenidos) · desde 2026-12-20
  Comprobación: Reglas 49, 119, 185, 366 y 440.
- Los títulos se escriben como Germán los fija («Tu Comuna Hoy», con mayúsculas). (vigila: Revisión visual) · desde 2026-12-20
  Comprobación: Regla 437.
- REINCIDENCIA · Sube siempre la prueba nueva en el mismo envío que el código correspondiente tras correr todas las pruebas. (vigila: Centinela de contenidos) · desde 2027-01-01
  Comprobación: pytest con validación estricta de archivos descubiertos antes del despliegue.
- REINCIDENCIA · Subir siempre las pruebas de pruebas.py en el mismo envío que el código correspondiente tras correr la suite completa. (vigila: Centinela de contenidos) · desde 2027-01-01
  Comprobación: pytest pruebas.py antes de hacer push en el repositorio.
- REINCIDENCIA · Sube siempre las pruebas en el mismo envío que el código y ejecuta la suite completa antes de integrar. (vigila: Centinela de contenidos) · desde 2026-12-31
  Comprobación: python -m unittest pruebas.py
- REINCIDENCIA · Administrar el flujo de peticiones a Cloudflare Browser Rendering para no exceder la cuota diaria 429. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-31
  Comprobación: Capturar la respuesta 429 de la API y pausar o reprogramar las ejecuciones restantes sin marcar atraso.
- REINCIDENCIA · Sube siempre la prueba nueva de pruebas.py en el mismo envío que el código que prueba, tras correr las 308 pruebas completas. (vigila: Revisión visual (GitHub)) · desde 2026-12-29
  Comprobación: pytest -k pruebas_oficiales
- REINCIDENCIA · Sube siempre las pruebas.py y el código a probar en el mismo commit tras correr la suite completa. (vigila: Centinela de contenidos) · desde 2026-12-29
  Comprobación: python -m pytest pruebas.py
- REINCIDENCIA · Sube siempre las pruebas de pruebas.py y el código modificado en el mismo envío para evitar descalces. (vigila: Revisión visual (GitHub)) · desde 2026-12-29
  Comprobación: pytest pruebas.py -k visual_cloudflare
- REINCIDENCIA · Sube siempre las pruebas nuevas en el mismo commit que el código correspondiente tras correrlas todas. (vigila: Centinela de contenidos) · desde 2026-12-28
  Comprobación: pytest pruebas.py -k centinela_vigila_siglas_415
- REINCIDENCIA · Sube siempre las pruebas junto con el código que evalúan tras correr la suite completa. (vigila: Centinela de contenidos) · desde 2026-12-28
  Comprobación: Script de CI que ejecute pruebas.py completamente y bloquee commits con fallas de aserción.
- REINCIDENCIA · Antes de cada git push corre herramientas/antes_de_subir.py (7 s): atrapa reglas sin «Prueba:» legible y archivos de datos nuevos sin vigilancia del Centinela, que el 27 y 28-12 dejaron 9 corridas rojas. (vigila: Agente reparador) · desde 2026-12-28
  Comprobación: antes_de_subir_654; reglas_con_prueba_580; centinela_vigila_todo_587
- REINCIDENCIA · Dejar al menos un segundo de margen entre la espera máxima del sitio y el tope de la prueba de tiempo. (vigila: Centinela de contenidos) · desde 2026-12-27
  Comprobación: reglas_con_prueba_580
- REINCIDENCIA · Verificar la fecha de vigencia de los indicadores financieros antes de armar la edición del boletín. (vigila: Centinela de contenidos) · desde 2026-12-27
  Comprobación: comprobación previa en pulso.json
- REINCIDENCIA · Deja al menos 1 segundo de holgura entre la espera máxima del sitio y el tope de la prueba. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-27
  Comprobación: Ejecución automatizada de pruebas.py validando holguras de tiempo antes del commit.
- REINCIDENCIA · Sube siempre las pruebas junto con el código probado y deja holgura en las mediciones de tiempo. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-27
  Comprobación: python3 pruebas.py
- REINCIDENCIA · Filtra el DOM para que el lector de voz procese únicamente el idioma visible en estructuras bilingües. (vigila: Auditor de voces) · desde 2026-12-26
  Comprobación: pytest -k 'voz_ignora_gemelo_oculto'
- REINCIDENCIA · Traduzca todo contenido publicado en ediciones internacionales sin dejar párrafos en español. (vigila: Guardián de idiomas) · desde 2026-12-26
  Comprobación: Escaneo automático de etiquetas de idioma en HTML que alerte sobre texto en español en rutas /en/, /pt/ y /fr/.
- REINCIDENCIA · Controla el consumo de la API de Cloudflare para no agotar la cuota diaria de renderizado visual. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-26
  Comprobación: Comprobar el uso de la API antes de lanzar rondas masivas de auditoría visual.
- REINCIDENCIA · Las efemérides no llevan referencias visuales y el Guardián de idiomas debe excluir el carrusel para evitar falsas alarmas. (vigila: Guardián de idiomas) · desde 2026-12-23
  Comprobación: Ejecutar grep para asegurar la ausencia de (en la imagen) en las efemérides publicadas.
- REINCIDENCIA · La revisión visual debe priorizar las ediciones críticas cuando la cuota de Browser Rendering esté próxima a agotarse. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-23
  Comprobación: Monitoreo de errores 429 en el log de ejecución del auditor visual.
- REINCIDENCIA · Implementar control de tasa en las solicitudes de Browser Rendering para no superar el límite de la cuota diaria. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-23
  Comprobación: Monitorear el código de respuesta HTTP 429 en las llamadas de renderizado y pausar automáticamente las peticiones.
- REINCIDENCIA · El sistema de traducción debe manejar el error 429 liberando la carga y reintentando, asegurando que falten=0 sin chocar con los frenos de la IA. (vigila: Guardián de idiomas) · desde 2026-12-22
  Comprobación: Prueba de respuesta 429 en el endpoint /i18n/resto para validar el reintento
- REINCIDENCIA · Las cifras económicas y políticas se verifican a diario; si pasan 2 días sin actualización, el Centinela debe disparar una alarma macro. (vigila: Centinela de contenidos) · desde 2026-12-22
  Comprobación: Script de validación de frescura de datos comparando fecha de publicación con fecha actual
- REINCIDENCIA · Revisar que ningún término agregado al diccionario de pronunciación coincida con comunas, ciudades o palabras comunes en castellano. (vigila: Auditor de voces) · desde 2026-12-20
  Comprobación: Comprobar que ninguna clave del diccionario de pronunciación colisione con el listado oficial de las 346 comunas de Chile.
- REINCIDENCIA · Subir siempre las pruebas unitarias y el código probado en el mismo commit tras verificar la suite completa. (vigila: Centinela de contenidos) · desde 2026-12-20
  Comprobación: Correr la suite completa de pruebas.py localmente antes del commit y bloquear pushes con pruebas que no coincidan con el código.
- No marques como falla la reducción de tamaño del Auditor de cierre y acéptala como comportamiento normal. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-31
  Comprobación: Prueba automatizada que confirme que una disminución de tamaño del Auditor de cierre retorne estado válido.
- No marques como atrasada la tabla final de la Liga de Primera mientras el fútbol esté en receso. (vigila: Centinela de contenidos) · desde 2026-12-31
  Comprobación: Comprobación en el código de validación que omita la alerta de vigencia de la tabla si el torneo está en pausa.
- No clasificar como falla la reducción del informe del Auditor de cierre si el contenido es válido. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-31
  Comprobación: Verificar en el código de auditoría que la reducción de tamaño de informe no altere el estado a error.
- Valida la integridad de los metadatos de voz antes de invocar al sintetizador para evitar salidas con error 1. (vigila: Auditor de voces) · desde 2026-12-30
  Comprobación: python -m pytest tests/test_voz_metadatos.py
- Usa siempre un gemelo de pruebas al validar voz-lector-demo para evitar impactos en producción. (vigila: Auditor de voces) · desde 2026-12-30
  Comprobación: Comprobar la existencia y respuesta del gemelo de prueba de voz-lector-demo en las pruebas automatizadas.
- Prueba la edición de ayer si /edicion no contesta de madrugada durante las pruebas de idiomas. (vigila: Guardián de idiomas) · desde 2026-12-30
  Comprobación: Simular falla de respuesta en /edicion y validar que la prueba consuma la edición del día anterior.
- Crea y mantén siempre un gemelo de prueba activo para el flujo voz-lector-demo. (vigila: Auditor de voces) · desde 2026-12-30
  Comprobación: test -f tests/test_voz_lector_demo_gemelo.py
- Consulta la edición de ayer como resguardo si /edicion no responde de madrugada en las pruebas de idiomas. (vigila: Guardián de idiomas) · desde 2026-12-30
  Comprobación: curl --fail --silent http://localhost/edicion || curl --fail --silent http://localhost/edicion?fecha=ayer
- El aviso al guionista y el evaluador nocturno miden las transiciones bruscas con la misma función (evaluar_dialogos.bruscas): cada noticia nueva entra con un puente, sobre todo en la ronda de indicadores («Y el dólar…»). (vigila: Guionistas (Radio Cofradía)) · desde 2026-12-30
  Comprobación: dialogos_bruscas_misma_vara_700
- Una clave de mentira escrita a propósito en una prueba se perdona por su huella exacta en .gitleaksignore, nunca por archivo entero; el Auditor externo la contó 3 días sin que nadie la cerrara. (vigila: Auditor externo) · desde 2026-12-30
  Comprobación: gitleaks_fixture_y_demo_lector_701
- Radio Cofradía: si Microsoft corta la conexión (código 1006) por varios minutos, un programa en inglés no se graba; el relanzamiento siguiente lo graba bien. No es error del guion: basta confirmar la corrida siguiente. (vigila: Auditor de audios) · desde 2026-12-30
  Comprobación: El Auditor de cierre la marca «se recuperó solo» si la corrida siguiente de Radio Cofradía sale bien
- En pt, fr y de la cifra de una moneda es una sola cifra: «$1.015,18, 0,00%» no puede leerse «pesos chilenos %». Lo debió ver el Auditor de voces (lo tenía en voz-faltan y no lo marcó); ahora lo atrapa la prueba al subir cualquier cambio de voz.js. (vigila: Auditor de voces) · desde 2026-12-29
  Comprobación: voz_moneda_una_cifra_674
- Un evaluador que avisa en falso enseña a ignorarlo: una sigla explicada («su sigla ISTA», «la consultora EY») o parte de un nombre («Mistral AI») no es defecto. Lo debió ver el evaluador nocturno de diálogos; el guionista usa ahora la misma vara. (vigila: Evaluador de diálogos) · desde 2026-12-29
  Comprobación: evaluador_siglas_explicadas_675
- Una nota del glosario no se engancha a una palabra suelta con otro sentido (tranque, prospección, flotación, adenda): se usa la forma larga. Lo debió ver el Glosario diario al validar; ahora quita esas formas solo. (vigila: Glosario diario) · desde 2026-12-29
  Comprobación: glosario_formas_seguras_676
- Un medio citado como fuente («según DW») se presenta la primera vez («la cadena alemana DW»). Lo vigila el aviso del guionista. (vigila: Guionistas del Podcast) · desde 2026-12-29
  Comprobación: guionista_medios_con_sigla_678
- Si una frase de pt, fr o de queda en inglés («Moon 73 % illuminated…», «performances … (reminder)»), el Guardián de idiomas debe tratarla como falta de traducción, no como traducida. Pendiente: todavía no la detecta. (vigila: Guardián de idiomas) · desde 2026-12-29
  Comprobación: sin prueba: pendiente, ver mejora.json 2026-12-28
- Optimiza y limita las consultas a APIs externas de pago para no agotar el saldo diario. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-28
  Comprobación: Verificar saldo disponible en Exa antes de iniciar lotes masivos de búsqueda
- Aplica acento fuerte en la é y muy leve en la á en las frases exclamativas configuradas. (vigila: Auditor de voces) · desde 2026-12-28
  Comprobación: Prueba sintética de espectro de audio que valide mayor amplitud en la vocal é.
- Quien crea un robot que escribe un archivo de datos nuevo lo pone en el manifiesto del Centinela en el mismo envío, antes de su primera corrida: el 01-01 fuentes-directorio.yml creó fuentes-descubiertas.json a las 06:52 UTC y «Datos oficiales» falló 3 veces hasta que llegó la vigilancia (07:45). Debió verlo antes_de_subir.py; ahora lo ve aunque el archivo no exista. La lección «sube la prueba con su código» no era la causa de esa falla. (vigila: Agente reparador y Auditor de cierre) · desde 2027-01-02
  Comprobación: Prueba robots_no_crean_datos_sin_vigilancia_748 (también en antes_de_subir.py); el Auditor de cierre clasifica esa falla como «archivo de datos nuevo que un robot creó sin vigilancia del Centinela» (regla 748).
- La fecha completa («Hoy es viernes 1 de enero de 2027») y los cierres de marca («Esa cuenta la hicimos en Cofrade News») se dicen con otras palabras en cada programa: fueron el defecto más repetido de los diálogos del 30-12 al 01-01 (66 frases iguales entre programas). (vigila: Guionistas del Podcast) · desde 2027-01-02
  Comprobación: radio_cofradia.py avisa «AVISO DIÁLOGO (regla 749)»; el evaluador nocturno cuenta las frases repetidas en datos/aprendizaje/dialogos.json; prueba guionista_frases_repetidas_749.
- Una unidad técnica se explica con su definición exacta, no con «condiciones óptimas» o «ideales»: MWp es la potencia pico de los paneles en condiciones estándar de laboratorio (1.000 W/m², 25 °C) y en la práctica se produce menos. (vigila: Glosario diario) · desde 2027-01-02
  Comprobación: La Mejora continua revisa cada noche los conceptos con origen «diario» y marca «revisado» (regla 750).
