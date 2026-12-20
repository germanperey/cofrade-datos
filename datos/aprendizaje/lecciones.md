# Lecciones vigentes de Cofrade News (Auditor de cierre, regla 431)

Actualizado: 2026-12-19. Quien escribe la edición, los guionistas y los auditores leen esta lista ANTES de empezar.
Las marcadas REINCIDENCIA ya fallaron más de una vez: son las primeras que se revisan.

- REINCIDENCIA · Rechazar traducciones con palabras repetidas cinco veces pegadas si el texto original en español no las contiene. (vigila: Guardián de idiomas) · desde 2026-12-19
  Comprobación: Ejecutar prueba traducciones_en_bucle_426 para validar rechazo y purga de textos iterativos.
- REINCIDENCIA · Ajustar la velocidad de lectura con atempo de ffmpeg para mantener la duración del resumen cercana a la meta. (vigila: Auditor de audios) · desde 2026-12-19
  Comprobación: Ejecutar prueba resumen_pt_mas_lento_427 comprobando el ritmo medido sobre el audio final.
- REINCIDENCIA · Forzar la regrabación de audios en idiomas que utilicen la voz del aparato tras modificaciones de texto. (vigila: Auditor de voces) · desde 2026-12-19
  Comprobación: Ejecutar prueba auditor_voces_regraba_por_uso_428 verificando que voz-faltan active la regrabación.
- REINCIDENCIA · Reemplazar por Ch toda palabra que empiece con Sh o Sch en las lecturas de voz en español. (vigila: Auditor de audios) · desde 2026-12-19
  Comprobación: Ejecutar prueba sh_sch_suenan_ch_429 comprobando la conversión del texto antes de enviar al TTS.
