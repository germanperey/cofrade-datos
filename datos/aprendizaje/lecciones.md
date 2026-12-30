# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-29. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

- REINCIDENCIA · Una prueba nueva de pruebas.py se sube SIEMPRE en el mismo envío que el código que prueba, después de correr las 308 pruebas completas: el robot de Datos oficiales corre todas y falla si van separadas. (vigila: Datos oficiales del día (pruebas.py)) · desde 2026-12-16, repetida 4 veces
  Comprobación: Antes de cada push: python3 pruebas.py termina en «N de N»; el Auditor de cierre clasifica la falla como «prueba de pruebas.py que no calzó con el código».
  29-12 (regla 699): la 683 cambió auditor_visual_gh.py y rompió 373 y 389, que leían ese archivo. Desde ahora herramientas/antes_de_subir.py corre solo las pruebas que leen cada archivo de código tocado (lo debió ver el Agente reparador antes de subir; ahora lo ve solo). Prueba antes_de_subir_archivos_tocados_699.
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
- Carga la pronunciación de la é y aporta calidez en la frase ¡Sé taánnntos!. (vigila: Auditor de voces) · desde 2026-12-28
  Comprobación: Validación automatizada de tono y nivel de energía en la síntesis de ¡Sé taánnntos!.
- Respeta el calendario de receso de la Fórmula 1 sin gatillar alertas durante el periodo. (vigila: Centinela de contenidos) · desde 2026-12-28
  Comprobación: Filtro automatizado que verifique el calendario de F1 antes de emitir alertas de contenido.
- Limpia y actualiza el estado de las banderas apenas la falla quede resuelta. (vigila: Vigía del sitio) · desde 2026-12-28
  Comprobación: Test automatizado que verifique el cambio de estado a verde tras la reparación de un flujo.
- Genera la exclamación ¡Sé taánnntos! utilizando una curva de pitch natural humana. (vigila: Auditor de voces) · desde 2026-12-28
  Comprobación: Análisis de contorno de pitch en el audio generado frente a una muestra de referencia.
- Asegura que Catalina ocupe la demo D2a de Sé taánnntos tanto en lector como podcast. (vigila: Auditor de audios) · desde 2026-12-28
  Comprobación: Verificación automática del archivo asignado a Catalina en los reproductores.
- Solicita primero la edición para evitar el exceso de subpeticiones en /edicion. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-28
  Comprobación: Prueba de integración que valide el orden de llamados y la ausencia de HTTP 429/500.
- Graba las exclamaciones con la vocal acentuada bien cargada y una curva de voz humana cálida. (vigila: Auditor de voces) · desde 2026-12-28
  Comprobación: pytest tests/test_voces.py -k 'exclamacion_calidez'
- Programa al Centinela para omitir la verificación de Fórmula 1 durante el receso oficial. (vigila: Centinela de contenidos) · desde 2026-12-28
  Comprobación: python -m unittest tests/test_centinela.py -k 'receso_f1'
- Actualiza e invalida el estado de alerta del sitio una vez que la falla asociada esté resuelta. (vigila: Vigía del sitio) · desde 2026-12-28
  Comprobación: python scripts/verificar_banderas.py
- Aplica modulación de entonación humana en todas las frases exclamativas del sistema. (vigila: Auditor de audios) · desde 2026-12-28
  Comprobación: pytest tests/test_audio.py -k 'curva_humana'
- Asegura que Catalina use la demo D2a para Sé taánnntos en el lector y en el podcast. (vigila: Auditor de voces) · desde 2026-12-28
  Comprobación: python scripts/verificar_locucion.py --voz catalina --demo D2a
- Solicita primero la edición principal antes de emitir cualquier subpetición secundaria. (vigila: Vigía del sitio) · desde 2026-12-28
  Comprobación: curl -sI https://cofradenews.cl/edicion | grep HTTP/2
- Una sigla que también es agencia o medio (EFE, AP, AFP, BBC...) no entra sola al glosario: «la agencia EFE» habría mostrado la nota de los trenes. Usa la forma larga. (vigila: Glosario diario) · desde 2026-12-28
  Comprobación: glosario_sin_siglas_ambiguas_653
- Ningún turno del podcast pasa de 60 palabras y cada sigla desconocida se explica la primera vez; el evaluador nocturno puntúa cada programa en datos/aprendizaje/dialogos.json. (vigila: Guionistas (Radio Cofradía)) · desde 2026-12-28
  Comprobación: dialogos_turnos_largos_652
- Relanzar siempre la voz neuronal cuando cambien los datos de atrasos o cancelaciones de vuelos. (vigila: Auditor de voces) · desde 2026-12-27
  Comprobación: herramientas/vuelos_cambio.py
- El aviso al guionista y el evaluador nocturno miden las transiciones bruscas con la misma función (evaluar_dialogos.bruscas): cada noticia nueva entra con un puente, sobre todo en la ronda de indicadores («Y el dólar…»). (vigila: Guionistas (Radio Cofradía)) · desde 2026-12-30
  Comprobación: dialogos_bruscas_misma_vara_700
- Una clave de mentira escrita a propósito en una prueba se perdona por su huella exacta en .gitleaksignore, nunca por archivo entero; el Auditor externo la contó 3 días sin que nadie la cerrara. (vigila: Auditor externo) · desde 2026-12-30
  Comprobación: gitleaks_fixture_y_demo_lector_701
- Radio Cofradía: si Microsoft corta la conexión (código 1006) por varios minutos, un programa en inglés no se graba; el relanzamiento siguiente lo graba bien. No es error del guion: basta confirmar la corrida siguiente. (vigila: Auditor de audios) · desde 2026-12-30
