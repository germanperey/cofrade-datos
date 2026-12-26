# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-26. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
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
- Jamás use frases reales del diario ni márgenes de tiempo estrechos en las pruebas automáticas. (vigila: Agente reparador) · desde 2026-12-26
  Comprobación: Ejecutar la comprobación pruebas_sin_frases_vivas_599 para asegurar que ningún texto de prueba coincida con datos reales.
- Implemente reintentos automáticos con pausa real al recibir errores HTTP 429 en llamadas a APIs. (vigila: Agente reparador) · desde 2026-12-26
  Comprobación: Ejecutar kit_429_y_comprobaciones_599 para validar que kit() reintente tras un 429 con pausa sin exponer ids.
- Usa márgenes de tiempo holgados en las pruebas de latencia para evitar falsos positivos por la fluctuación del servidor. (vigila: Auditor de audios) · desde 2026-12-26
  Comprobación: pytest pruebas.py -k test_ia_lenta con umbral superior a 6 segundos.
- Jamás uses frases reales de las noticias del día en las pruebas de traducción estáticas. (vigila: Guardián de idiomas) · desde 2026-12-26
  Comprobación: Validar que las frases en pruebas.py utilicen cadenas de texto completamente ficticias y absurdas.
- Valida las pruebas con conjuntos de datos estables y desacoplados del flujo diario. (vigila: Centinela de contenidos) · desde 2026-12-25
  Comprobación: tendencias_piloto
- Usa transacciones atómicas o bloqueos de escritura al actualizar cachés concurrentes. (vigila: Guardián de idiomas) · desde 2026-12-25
  Comprobación: prueba_cache_i18n_concurrente
- Fuerza la conservación de archivos enteros al guardar informes JSON para evitar mezclas. (vigila: Auditor de audios) · desde 2026-12-25
  Comprobación: guardar_entero_591
- Al cambiar un tope o regla en el código, actualiza siempre las pruebas preexistentes que validan ese mismo límite. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-25
  Comprobación: Prueba topes_voz_coherentes_573 y ejecución completa de pruebas.py antes de confirmar cambios en los topes.
- Al cambiar un tope o regla en el código, revisa y actualiza al tiro las pruebas existentes que evalúan ese mismo límite. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-25
  Comprobación: Ejecución de la prueba topes_voz_coherentes_573 para validar coherencia de topes sin conteo en 4.
- Excluir elementos rígidos del borde costero en los mapas de agua para evitar deformaciones en fotos. (vigila: Revisión visual (GitHub)) · desde 2026-12-24
  Comprobación: Verificar en herramientas/viaje_mascaras_agua.py que el movimiento sobre los pixeles de postes sea 0 px.
- Si la API oficial entrega datos mensuales vacíos, fusionar con el archivo previo del mismo mes en vez de vaciarlo. (vigila: Centinela de contenidos) · desde 2026-12-24
  Comprobación: Comprobar que bajar.camara_mes_con_previo preserve votaciones previas si la API retorna cero registros.
- Al crear ramas de comparación para auditorías, conservar la carpeta .github del día con la base actual como padre. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-24
  Comprobación: Verificar en auditoria-coderabbit.yml que los commits de comparación usen la carpeta .github actualizada.
- No intentar saltarse los ajustes de seguridad del repositorio con tokens personales si la plataforma exige permisos explícitos. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-24
  Comprobación: Validar en el flujo los permisos del repositorio antes de intentar crear solicitudes de cambio.
- Si la causa la resuelve solo Germán, el flujo no debe quedar en rojo para que el reparador no lo relance en bucle. (vigila: Semáforo del Panel (Agente reparador)) · desde 2026-12-24
  Comprobación: Comprobar que el error not permitted to create or approve pull requests sea capturado y devuelva código 0.
- Una espera pensada para no repetir el mismo arreglo no debe frenar un idioma que se rompió recién. (vigila: Auditor de voces) · desde 2026-12-24
  Comprobación: Validar en auditor_voces.py que los idiomas no incluidos en la lista grabados ejecuten la regrabación sin espera.
- Un texto que la voz lee va en un solo idioma; bil() solo sirve donde la voz salta el idioma oculto. (vigila: Auditor de voces) · desde 2026-12-24
  Comprobación: Ejecutar la prueba remolcadores_titulo_un_idioma_563 para confirmar que los títulos leídos tengan un solo idioma.
- Toda sección nueva que el sitio inserte después del diccionario debe llevar data-no-tr. (vigila: Guardián de idiomas) · desde 2026-12-24
  Comprobación: Comprobar en el DOM renderizado que las secciones insertadas dinámicamente contengan el atributo data-no-tr.
- Atenúa el efecto de movimiento de agua sobre postes y estructuras del borde costero para evitar su deformación. (vigila: Revisión visual (GitHub)) · desde 2026-12-24
  Comprobación: Comprobar que el desplazamiento medido en pixeles sobre las coordenadas de los postes sea exactamente 0 px.
- Conserva y fusiona las votaciones del mismo mes con el archivo previo cuando la API responda incompleta. (vigila: Centinela de contenidos) · desde 2026-12-24
  Comprobación: Validar que camara-mes.json mantenga o incremente el total de votaciones respecto al archivo del mismo mes.
- Atenúa el efecto de movimiento del agua sobre los postes en fotos costeras para evitar que las estructuras fijas se deformen. (vigila: Revisión visual (GitHub)) · desde 2026-12-24
  Comprobación: Verificar con la fórmula del sitio que la deformación sobre los postes registrados sea de 0 px.
- Junta las votaciones previas con las nuevas al bajar datos de la Cámara para no borrar la información del mes si la API responde incompleta. (vigila: Centinela de contenidos) · desde 2026-12-24
  Comprobación: Comprobar que bajar.camara_mes_con_previo conserve las votaciones del mismo mes cuando la respuesta de la fuente venga sin registros.
- Asegura el paso de checkout antes de ejecutar acciones locales en los flujos de GitHub Actions. (vigila: Revisión visual (GitHub)) · desde 2026-12-23
  Comprobación: Verificar la presencia obligatoria de actions/checkout en cada archivo YAML antes de llamadas a actions.
- Valida siempre que la fuente externa devuelva datos antes de procesar para evitar salidas con error. (vigila: Centinela de contenidos) · desde 2026-12-23
  Comprobación: Comprobar que el script maneje respuestas vacías retornando estado seguro en lugar de exit code 1.
- El carrusel debe durar 7 segundos por imagen, con bordes difuminados y sin parpadeos al navegar entre ciudades. (vigila: Revisión visual (tarea de Claude 01:29)) · desde 2026-12-23
  Comprobación: Comprobar tiempo de exposición de 7000ms y ausencia de franjas en el CSS.
- Las pruebas de idiomas y velocidad deben ejecutarse sobre la última edición publicada e incluir la firma del agente. (vigila: Guardián de idiomas) · desde 2026-12-23
  Comprobación: Validar que el timestamp de la edición probada coincida con la actual y presencia de firma.
- Incluir siempre la historia mensual del Bitcoin en los gráficos de mercados usando FRED y Kraken. (vigila: Vigía del sitio) · desde 2026-12-23
  Comprobación: Confirmar presencia de datos de FRED y Kraken en el JSON de mercados.
- Todas las etiquetas de indicadores deben estar traducidas correctamente a los cinco idiomas del diario. (vigila: Guardián de idiomas) · desde 2026-12-23
  Comprobación: Validar presencia de llaves de traducción para indicadores en los archivos locales.
- Añade un reintento automático en Vuelos en vivo antes de registrar una falla definitiva. (vigila: Vigía del sitio) · desde 2026-12-22
  Comprobación: Verificar que el log de Vuelos en vivo contenga al menos un reintento exitoso ante un error de salida 1.
- Valida la integridad de las dependencias de audio antes de procesar el Audio del día. (vigila: Auditor de audios) · desde 2026-12-22
  Comprobación: Comprobar que el comando de generación de audio valide los prerrequisitos de librerías y codecs.
- Valida la conectividad de la API de vuelos antes de procesar cada ciclo horario. (vigila: Vigía del sitio) · desde 2026-12-22
  Comprobación: Comando automatizado que revise el código de salida del script de vuelos.
- Los vuelos en vivo deben actualizarse cada 3 horas máximo; si el programa falla, el Vigía debe alertar de inmediato la falta de datos frescos. (vigila: Vigía del sitio) · desde 2026-12-22
  Comprobación: Validación de timestamp en el JSON de vuelos contra la hora actual del sistema
- Los botones y efectos visuales deben seguir el estándar del diario (beige, brillo, resplandor) sin dejar elementos vacíos o desproporcionados. (vigila: Revisión visual (GitHub)) · desde 2026-12-22
  Comprobación: Comparación automatizada de propiedades CSS contra la guía de estilos en el proceso de build
- Amplía el tope de validez de fuentes a 5 días para tolerar los fines de semana largos sin alertas falsas. (vigila: Centinela de contenidos) · desde 2026-12-21
  Comprobación: centinela_fuentes_lunes_jueves_467
