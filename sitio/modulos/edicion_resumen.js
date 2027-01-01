(function(){if(window.__cnResumen)return;window.__cnResumen=1;
/* regla 692 (29-12-2026, Germán 12:48: «cuando se apaga la pantalla se está silenciando ahora... Nunca debe silenciarse el Podcast mientras
   esté en funcionamiento»). Guardián del sonido para TODO lo que suena en la página (Podcast, Resumen, radio en vivo): las pausas del
   lector o del sitio pasan por .pause() y quedan marcadas; si el teléfono pausa por su cuenta un audio que sonaba justo al apagar la
   pantalla (sin pasar por .pause()), se vuelve a poner a sonar una vez. Cada caso queda anotado (sonido_pausa_*, sonido_reanudado,
   sonido_no_reanudado) para medirlo. Un video mudo o un audio de precarga no cuentan. */
(function(){var P=window.HTMLMediaElement&&HTMLMediaElement.prototype,d=document;if(!P||P.__cnGuarda)return;P.__cnGuarda=1;var pa=P.pause,oc=0;
 P.pause=function(){this.__cnApp=Date.now();return pa.apply(this,arguments)};
 function ev(x){try{if(window.cnEv)cnEv(x)}catch(e){}}
 function sonaba(a){return!!(a&&!a.muted&&a.volume>0&&!a.ended&&a.currentTime>0&&(a.currentSrc||a.src))}
 function propia(a,t){return!!(a.__cnApp&&a.__cnApp>=t-1500)}
 function volver(a,porque){if(a.__cnRe&&Date.now()-a.__cnRe<10000)return;a.__cnRe=Date.now();ev('sonido_pausa_'+porque);
  try{var p=a.play();if(p&&p.then)p.then(function(){ev('sonido_reanudado')},function(){ev('sonido_no_reanudado')})}catch(e){ev('sonido_no_reanudado')}}
 d.addEventListener('pause',function(e){var a=e.target,t=Date.now();if(!(a instanceof HTMLMediaElement)||!sonaba(a))return;a.__cnPausa=t;if(propia(a,t))return;
  if(d.hidden||t-oc<4000)setTimeout(function(){if(a.paused&&!a.ended&&!propia(a,t))volver(a,d.hidden?'oculta':'al_apagar')},300)},true);
 d.addEventListener('visibilitychange',function(){if(!d.hidden)return;oc=Date.now();
  [].forEach.call(d.querySelectorAll('audio,video'),function(a){if(a.paused&&a.__cnPausa&&oc-a.__cnPausa<3000&&!propia(a,a.__cnPausa)&&sonaba(a))volver(a,'antes')})})})();
/* 12-12-2026 (regla 258, Germán, con capturas): la edición debe verse limpia, sin saturar. Lo extra se abre solo si el lector lo pide.
   1) Cabecera: «Descargar PDF» queda en «↓ PDF» y a su lado un botón del mismo tamaño, con un diario dibujado, que abre la ventana
      «Tu día en 10 segundos» (datos de «Hoy en 60 segundos», las 3 primeras de «Lo que mueve la aguja» y accesos a secciones).
   2) Índice: botón «Resumen» que abre abajo un reproductor SOLO de audio con lo esencial en 3 minutos (/audio/AAAA-MM-DD.mp3);
      se cierra con ✕ y no queda fijo («las noticias que las lean como corresponde»).
   3) («Más secciones» se quitó el 12-12-2026 23:12: las secciones van en su orden de siempre.)
   4) Invitación a suscribirse dentro de Política, antes de «Gobierno por gobierno», como máximo una vez por semana. */
/* 12-12-2026 (regla 259): todos los textos en los 5 idiomas del sitio (ES, EN, PT, FR, DE) */
var D=document,I18={"¿En qué sección de hoy aparece esta noticia?": ["In which section of today's edition is this story?", "Em que seção da edição de hoje está esta notícia?", "Dans quelle rubrique de l’édition du jour se trouve cette actualité ?", "In welcher Rubrik der heutigen Ausgabe steht diese Meldung?"], "Está en «{s}». Tócala para leerla completa.": ["It is in «{s}». Tap to read the full story.", "Está em «{s}». Toque para ler a notícia completa.", "Elle se trouve dans «{s}». Touchez pour la lire en entier.", "Sie steht in «{s}». Tippen, um sie ganz zu lesen."], "¿Cuál de estas noticias está en «{t}»?": ["Which of these stories is in «{t}»?", "Qual destas notícias está em «{t}»?", "Laquelle de ces actualités figure dans «{t}» ?", "Welche dieser Meldungen steht in «{t}»?"], "Es una de las destacadas de hoy, al inicio de la edición.": ["It is one of today's highlights, at the top of the edition.", "É um dos destaques de hoje, no início da edição.", "C’est l’un des temps forts du jour, en tête de l’édition.", "Sie gehört zu den Höhepunkten des Tages, am Anfang der Ausgabe."], "¿Cuánto vale hoy el dólar observado?": ["What is today's observed dollar rate (CLP)?", "Quanto vale hoje o dólar observado (CLP)?", "Combien vaut aujourd’hui le dollar observé (CLP) ?", "Wie hoch ist heute der beobachtete Dollarkurs (CLP)?"], "¿Cuánto vale hoy la UF?": ["What is today's UF value (CLP)?", "Quanto vale hoje a UF (CLP)?", "Combien vaut aujourd’hui l’UF (CLP) ?", "Wie hoch ist heute die UF (CLP)?"], "Valor del Banco Central para hoy, en «Indicadores económicos».": ["Central Bank value for today, in «Economic indicators».", "Valor do Banco Central para hoje, em «Indicadores econômicos».", "Valeur de la Banque centrale pour aujourd’hui, dans «Indicateurs économiques».", "Wert der Zentralbank für heute, unter «Wirtschaftsindikatoren»."], "¿Qué temperatura máxima se espera hoy en Santiago?": ["What high temperature is expected in Santiago today?", "Qual a temperatura máxima prevista hoje em Santiago?", "Quelle température maximale est prévue aujourd’hui à Santiago ?", "Welche Höchsttemperatur wird heute in Santiago erwartet?"], "Lo dice «Hoy en 60 segundos» y el pronóstico de 7 días.": ["See «Today in 60 seconds» and the 7-day forecast.", "Veja «Hoje em 60 segundos» e a previsão de 7 dias.", "Voir «Aujourd’hui en 60 secondes» et les prévisions à 7 jours.", "Siehe «Heute in 60 Sekunden» und die 7-Tage-Vorhersage."], "Quiz del día": ["Daily quiz", "Quiz do dia", "Quiz du jour", "Quiz des Tages"], "Cerrar": ["Close", "Fechar", "Fermer", "Schließen"], "Quiz Cofrade News": ["Cofrade News quiz", "Quiz Cofrade News", "Quiz Cofrade News", "Cofrade-News-Quiz"], "Racha": ["Streak", "Sequência", "Série", "Serie"], "¿Cuánto sabes de hoy?": ["How much do you know about today?", "Quanto você sabe sobre hoje?", "Que savez-vous de l’actualité du jour ?", "Wie gut kennen Sie den heutigen Tag?"], "Primer día de tu racha": ["Day 1 of your streak", "Primeiro dia da sua sequência", "Premier jour de votre série", "Tag 1 Ihrer Serie"], "Racha: {n} días seguidos": ["Streak: {n} days in a row", "Sequência: {n} dias seguidos", "Série : {n} jours d’affilée", "Serie: {n} Tage in Folge"], "Compartir mi resultado": ["Share my result", "Compartilhar meu resultado", "Partager mon résultat", "Mein Ergebnis teilen"], "Mañana a las 7:00 hay un quiz nuevo con la edición del día.": ["Tomorrow at 7:00 there is a new quiz with the day's edition.", "Amanhã às 7h há um novo quiz com a edição do dia.", "Demain à 7 h, un nouveau quiz avec l’édition du jour.", "Morgen um 7 Uhr gibt es ein neues Quiz zur Tagesausgabe."], "¡Correcto!": ["Correct!", "Correto!", "Correct !", "Richtig!"], "No era esa.": ["Not quite.", "Não era essa.", "Ce n’était pas ça.", "Leider nicht."], "Ver en la edición": ["See it in the edition", "Ver na edição", "Voir dans l’édition", "In der Ausgabe ansehen"], "Siguiente": ["Next", "Próxima", "Suivante", "Weiter"], "Ver mi resultado": ["See my result", "Ver meu resultado", "Voir mon résultat", "Mein Ergebnis ansehen"], "Quiz del día: ¿cuánto sabes de hoy?": ["Daily quiz: how much do you know about today?", "Quiz do dia: quanto você sabe sobre hoje?", "Quiz du jour : que savez-vous de l’actualité ?", "Quiz des Tages: Wie gut kennen Sie den heutigen Tag?"], "5 preguntas sobre esta edición · 1 minuto": ["5 questions about this edition · 1 minute", "5 perguntas sobre esta edição · 1 minuto", "5 questions sur cette édition · 1 minute", "5 Fragen zu dieser Ausgabe · 1 Minute"], "Racha: {n} 🔥": ["Streak: {n} 🔥", "Sequência: {n} 🔥", "Série : {n} 🔥", "Serie: {n} 🔥"], "Ver resultado": ["See result", "Ver resultado", "Voir le résultat", "Ergebnis ansehen"], "Jugar": ["Play", "Jogar", "Jouer", "Spielen"], "Bienvenido a Chile": ["Welcome to Chile", "Bem-vindo ao Chile", "Bienvenue au Chili", "Willkommen in Chile"], "Datos para Turistas: transporte seguro desde el aeropuerto, taxi, propinas, cambio de dinero y un audio de 2 minutos, en 5 idiomas. Compártelo con quien viene de visita.": ["Travelers' guide: safe transport from the airport, taxis, tipping, money exchange and a 2-minute audio, in 5 languages. Share it with anyone coming to visit.", "Dados para Turistas: transporte seguro desde o aeroporto, táxi, gorjetas, câmbio e um áudio de 2 minutos, em 5 idiomas. Compartilhe com quem vem visitar.", "Infos voyageurs : transport sûr depuis l’aéroport, taxis, pourboires, change et un audio de 2 minutes, en 5 langues. Partagez-le avec ceux qui viennent en visite.", "Infos für Reisende: sicherer Transport vom Flughafen, Taxi, Trinkgeld, Geldwechsel und ein 2-Minuten-Audio, in 5 Sprachen. Teilen Sie es mit Ihren Besuchern."], "Datos al llegar a Chile": ["Tips for arriving in Chile", "Dados ao chegar ao Chile", "Infos à l’arrivée au Chili", "Infos zur Ankunft in Chile"], "Ver Datos para Turistas (lámina)": ["Show the travelers' guide", "Ver Dados para Turistas", "Voir les infos voyageurs", "Infos für Reisende anzeigen"],"Las noticias del día en 15 minutos": ["Today's news in 15 minutes", "As notícias do dia em 15 minutos", "L’actualité du jour en 15 minutes", "Die Nachrichten des Tages in 15 Minuten"], "Radio Cofradía: 10 podcasts nuevos cada día desde las 08:30, donde dos voces conversan, analizan y debaten cada tema. En español e inglés.": ["Radio Cofradía: 10 new podcasts every day from 8:30 a.m., where two voices talk through, analyse and debate each topic. In Spanish and English.", "Radio Cofradía: 10 podcasts novos todos os dias a partir das 08:30, em que duas vozes conversam, analisam e debatem cada tema. Em espanhol e inglês.", "Radio Cofradía : 10 nouveaux podcasts chaque jour dès 8 h 30, où deux voix discutent, analysent et débattent de chaque sujet. En espagnol et en anglais.", "Radio Cofradía: 10 neue Podcasts jeden Tag ab 8:30 Uhr, in denen zwei Stimmen jedes Thema besprechen, analysieren und diskutieren. Auf Spanisch und Englisch."], "Escuchar el Podcast": ["Listen to the Podcast", "Ouvir o Podcast", "Écouter le Podcast", "Podcast anhören"], "Ver la suscripción": ["Show the subscription", "Ver a assinatura", "Voir l’abonnement", "Abo anzeigen"], "Ver el Podcast": ["Show the Podcast", "Ver o Podcast", "Voir le Podcast", "Podcast anzeigen"],"Cerrar el resumen": ["Close the summary", "Fechar o resumo", "Fermer le résumé", "Zusammenfassung schließen"], "Cerrar invitación": ["Close invitation", "Fechar convite", "Fermer l’invitation", "Einladung schließen"], "Cerrar": ["Close", "Fechar", "Fermer", "Schließen"], "Enviando…": ["Sending…", "Enviando…", "Envoi…", "Wird gesendet…"], "Escuchar": ["Play", "Ouvir", "Écouter", "Anhören"], "Ir directo a": ["Jump to", "Ir direto para", "Aller directement à", "Direkt zu"], "Lo esencial del día": ["Today’s essentials", "O essencial do dia", "L’essentiel du jour", "Das Wichtigste des Tages"], "Lo esencial": ["The essentials", "O essencial", "L’essentiel", "Das Wichtigste"], "Pausar": ["Pause", "Pausar", "Pause", "Pause"], "Resumen en audio": ["Audio summary", "Resumo em áudio", "Résumé audio", "Audio-Zusammenfassung"], "Resumen en audio: lo esencial del día": ["Audio summary: today’s essentials", "Resumo em áudio: o essencial do dia", "Résumé audio : l’essentiel du jour", "Audio-Zusammenfassung: das Wichtigste des Tages"], "Resumen": ["Summary", "Resumo", "Résumé", "Zusammenfassung"], "Revisa tu correo: falta algo.": ["Check your email address.", "Confira seu e-mail: falta algo.", "Vérifiez votre adresse e-mail.", "Bitte prüfen Sie Ihre E-Mail-Adresse."], "Sin conexión. Intenta de nuevo.": ["No connection. Try again.", "Sem conexão. Tente de novo.", "Pas de connexion. Réessayez.", "Keine Verbindung. Bitte erneut versuchen."], "Suscribirme": ["Subscribe", "Assinar", "M’abonner", "Abonnieren"], "Suscripción gratuita": ["Free subscription", "Assinatura gratuita", "Abonnement gratuit", "Kostenloses Abo"], "Tu correo": ["Your email", "Seu e-mail", "Votre e-mail", "Ihre E-Mail"], "Tu día en 10 segundos": ["Your day in 10 seconds", "Seu dia em 10 segundos", "Votre journée en 10 secondes", "Ihr Tag in 10 Sekunden"], "Un correo al día, sin costo. Te das de baja cuando quieras.": ["One email a day, free. Unsubscribe anytime.", "Um e-mail por dia, grátis. Cancele quando quiser.", "Un e-mail par jour, gratuit. Désabonnement à tout moment.", "Eine E-Mail pro Tag, kostenlos. Jederzeit abbestellbar."], "Velocidad": ["Speed", "Velocidade", "Vitesse", "Geschwindigkeit"], "tu@correo.cl": ["you@email.com", "voce@email.com", "vous@email.fr", "sie@email.de"], "Recíbelo gratis cada mañana a las 7:00": ["Get it free every morning at 7:00", "Receba grátis toda manhã às 7h (hora do Chile)", "Recevez-le gratuitement chaque matin à 7 h (heure du Chili)", "Jeden Morgen um 7 Uhr (chilenische Zeit) kostenlos erhalten"], "El resumen en audio de hoy todavía no está listo. Vuelve en un rato.": ["Today's audio summary is not ready yet. Please check back soon.", "O resumo em áudio de hoje ainda não está pronto. Volte daqui a pouco.", "Le résumé audio du jour n’est pas encore prêt. Revenez un peu plus tard.", "Die heutige Audio-Zusammenfassung ist noch nicht fertig. Bitte schauen Sie später wieder vorbei."], "Economía": ["Economy", "Economia", "Économie", "Wirtschaft"], "Política": ["Politics", "Política", "Politique", "Politik"], "Clima": ["Weather", "Clima", "Météo", "Wetter"], "Mar": ["Sea", "Mar", "Mer", "Meer"], "Deportes": ["Sports", "Esportes", "Sport", "Sport"], "Horóscopo": ["Horoscope", "Horóscopo", "Horoscope", "Horoskop"], "Listo. Te enviamos un correo para confirmar tu suscripción.": ["Done. We sent you an email to confirm your subscription.", "Pronto. Enviamos um e-mail para confirmar sua assinatura.", "C’est fait. Nous vous avons envoyé un e-mail pour confirmer votre abonnement.", "Fertig. Wir haben Ihnen eine E-Mail zur Bestätigung Ihres Abos geschickt."], "Por ahora el resumen de hoy está solo en español.": ["Today's summary is only in Spanish for now.", "Por enquanto o resumo de hoje está só em espanhol.", "Pour l’instant, le résumé du jour n’existe qu’en espagnol.", "Die heutige Zusammenfassung gibt es vorerst nur auf Spanisch."]},LG=function(){var l=(D.documentElement.lang||'es').slice(0,2).toLowerCase();return['en','pt','fr','de'].indexOf(l)>=0?l:'es'},EN=function(){return LG()==='en'},T=function(a,b){var l=LG();if(l==='es')return a;var x=I18[a];return x?x[['en','pt','fr','de'].indexOf(l)]:b};
function ev(n){try{window.cnEv&&window.cnEv(n)}catch(e){}}
function ls(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
var css=D.createElement('style');css.id='cnResumenCss';
css.textContent='#btnDia{display:inline-flex;align-items:center;justify-content:center}#btnDia svg{width:22px;height:22px;display:block}'
+'.cn-dia-fondo{position:fixed;inset:0;z-index:2147483000;background:rgba(11,31,58,.5);display:flex;align-items:flex-end;justify-content:center;animation:cnDiaF .2s ease-out}'
+'.cn-dia{background:#FBF8F1;color:#0B1F3A;width:100%;max-width:600px;max-height:86vh;overflow:auto;border-radius:22px 22px 0 0;padding:18px 18px 24px;box-shadow:0 -12px 34px rgba(0,0,0,.25);font:500 15px/1.5 Inter,system-ui,sans-serif;animation:cnDiaS .25s cubic-bezier(.2,.8,.2,1)}'
+'@media (min-width:700px){.cn-dia-fondo{align-items:center}.cn-dia{border-radius:22px}}'
+'@keyframes cnDiaF{from{opacity:0}to{opacity:1}}@keyframes cnDiaS{from{transform:translateY(24px);opacity:.6}to{transform:none;opacity:1}}'
+'.cn-dia-cab{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px}.cn-dia-cab b{font:700 25px/1.1 "Cormorant Garamond",Georgia,serif}'
+'.cn-dia-x{width:42px;height:42px;border-radius:50%;border:1px solid #E3DCCD;background:#fff;color:#0B1F3A;font-size:18px;cursor:pointer;flex:none}'
+'.cn-dia-fichas{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}'
+'.cn-dia-f{display:block;text-decoration:none;color:inherit;background:#fff;border:1px solid #E3DCCD;border-radius:14px;padding:10px 12px;min-width:0}'
+'.cn-dia-f small{display:block;color:#5B6678;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cn-dia-f span{display:block;font-size:14px;line-height:1.35;overflow-wrap:anywhere}.cn-dia-f b{font-weight:700}'
+'.cn-dia h3{font:700 12.5px Inter,system-ui,sans-serif;letter-spacing:.8px;text-transform:uppercase;color:#5B6678;margin:18px 0 8px}'
+'.cn-dia ol{margin:0;padding-left:20px}.cn-dia ol li{margin:6px 0}.cn-dia ol a{color:#0B1F3A;text-decoration:none;border-bottom:1px solid #D9AE52}'
+'.cn-dia-ir{display:flex;flex-wrap:wrap;gap:6px}.cn-dia-ir a{text-decoration:none;color:#0B1F3A;border:1px solid #E3DCCD;background:#fff;border-radius:999px;padding:8px 13px;font:700 13px Inter,system-ui,sans-serif}'
+'html[data-theme="dark"] .cn-dia{background:#0E1522;color:#E9EEF6}html[data-theme="dark"] .cn-dia-f,html[data-theme="dark"] .cn-dia-ir a,html[data-theme="dark"] .cn-dia-x{background:#152033;border-color:#2A3547;color:#E9EEF6}html[data-theme="dark"] .cn-dia ol a{color:#E9EEF6}html[data-theme="dark"] .cn-dia-f small,html[data-theme="dark"] .cn-dia h3{color:#9AA6B8}'
+'.cn-res{position:fixed;left:50%;bottom:12px;transform:translateX(-50%);width:min(620px,calc(100% - 20px));z-index:2147482000;background:#fff;color:#0B1F3A;border:1px solid #E3DCCD;border-radius:18px;box-shadow:0 10px 30px rgba(11,31,58,.25);padding:10px 12px;font:500 14px Inter,system-ui,sans-serif;animation:cnDiaS .25s ease-out}'
+'.cn-res[hidden]{display:none}.cn-res-fila{display:flex;align-items:center;gap:10px}.cn-res-play{width:46px;height:46px;border-radius:50%;border:0;background:#0B1F3A;color:#fff;font-size:17px;cursor:pointer;flex:none}'
+'.cn-res-info{flex:1;min-width:0}.cn-res-tit{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cn-res-t{font-size:12px;color:#5B6678}'
+'.cn-res-barra{height:6px;background:#E3DCCD;border-radius:999px;margin-top:6px;cursor:pointer;position:relative}.cn-res-barra i{position:absolute;inset:0 auto 0 0;width:0;background:#B8892B;border-radius:999px}'
+'.cn-res-b{border:1px solid #E3DCCD;background:#FBF8F1;color:#0B1F3A;border-radius:999px;min-width:40px;height:40px;padding:0 10px;font:700 13px Inter,system-ui,sans-serif;cursor:pointer;flex:none}'
+'#cnMenu .cn-rap .cn-res-btn{order:-1!important}html[data-theme="dark"] .cn-res{background:#152033;color:#E9EEF6;border-color:#2A3547}html[data-theme="dark"] .cn-res-b{background:#0E1522;color:#E9EEF6;border-color:#2A3547}html[data-theme="dark"] .cn-res-play{background:#D9AE52;color:#0B1F3A}'
+'.cn-inv{display:flex;align-items:center;gap:14px;flex-wrap:wrap;position:relative;background:linear-gradient(135deg,#0B1F3A,#173058);color:#F3EBDD;border-radius:16px;padding:18px 20px;margin:24px 0;font:500 14px Inter,system-ui,sans-serif}'
+'.cn-inv .t{flex:1 1 240px;min-width:0;padding-right:28px}.cn-inv b{font:700 21px/1.2 "Cormorant Garamond",Georgia,serif;display:block;color:#F3EBDD}.cn-inv span{color:#D9CFBD}'
+'.cn-inv form{display:flex;gap:8px;flex:1 1 280px;flex-wrap:wrap}.cn-inv input{flex:1 1 170px;min-width:0;border:0;border-radius:999px;padding:10px 14px;font:500 15px Inter,system-ui,sans-serif;min-height:44px}'
+'.cn-inv button[type=submit]{border:0;border-radius:999px;padding:10px 18px;font:700 15px Inter,system-ui,sans-serif;background:#D9AE52;color:#0B1F3A;cursor:pointer;min-height:44px}'
+'.cn-inv+section.sec{border-top:0!important;padding-top:0}'
+'.ev-l>.fz-g{margin-bottom:26px!important}p.ca-hist-ayuda{margin-top:12px!important}p.ca-hist-ayuda+.botones-amb,p.ca-hist-ayuda+.pg-wrap{margin-top:22px!important}p.tur-intro{margin-bottom:26px!important}#jgSub+#jgG{margin-top:26px!important}'/* regla 536 (22-12-2026 12:12-12:18, Germán con 5 capturas marcadas en rojo): más aire vertical en Ferias (botones→tarjetas), Ciencia y Astronomía («Hoy y las ediciones anteriores»), Turismo (texto→zonas) y Juegos (texto→tarjetas) */
+'.pub-banner+section.sec{border-top:0!important;padding-top:0}'/* 22-12-2026 01:57 (Germán, regla 515): sin la línea de arriba en la sección que sigue a un aviso (7 Historia Naval, 19 Ciencia), igual que tras el carrusel *//* 13-12-2026 00:29 (Germán, con captura): sin la línea entre el banner y «6. Efemérides del día» */
+'.cn-inv .x{position:absolute;top:8px;right:10px;background:none;border:0;color:#D9CFBD;font-size:20px;cursor:pointer;width:36px;height:36px}.cn-inv .n{flex-basis:100%;font-size:13.5px;color:#F3EBDD}'
+'.cn-vid{position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:2147482001;width:min(92vw,330px);aspect-ratio:9/16;background:#0B1F3A;border:2px solid #D9AE52;border-radius:16px;overflow:hidden;box-shadow:0 14px 38px rgba(11,31,58,.45);animation:cnDiaS .3s ease-out}'
+'.cn-vid video{display:block;width:100%;height:100%;object-fit:contain;background:#0B1F3A}.cn-vid-c{position:absolute;left:50%;top:50%;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;border:4px solid rgba(217,174,82,.25);border-top-color:#D9AE52;animation:cnVidG 1s linear infinite;pointer-events:none}.cn-vid-c[hidden]{display:none}@keyframes cnVidG{to{transform:rotate(360deg)}}.cn-vid-cab{position:absolute;top:0;left:0;right:0;display:flex;gap:6px;justify-content:flex-end;padding:6px;background:linear-gradient(rgba(11,31,58,.7),transparent);z-index:1}'
+'.cn-vid-s.brilla{animation:cnCompBrillo 1.6s ease-in-out infinite;border-color:#E2BE6A!important;color:#FFE9B0!important}'
+'@keyframes cnCompBrillo{0%,100%{box-shadow:0 0 0 0 rgba(226,190,106,0),0 0 6px rgba(226,190,106,.35)}50%{box-shadow:0 0 0 7px rgba(226,190,106,.22),0 0 22px rgba(226,190,106,.85)}}'
+'@media (prefers-reduced-motion:reduce){.cn-vid-s.brilla{animation:none;box-shadow:0 0 0 3px rgba(226,190,106,.6)}}'
+'.cn-vid-m{position:absolute;top:58px;right:8px;z-index:2;display:grid;gap:6px;background:rgba(11,31,58,.95);border:1px solid #D9AE52;border-radius:14px;padding:8px;min-width:170px}.cn-vid-m[hidden]{display:none}'
+'.cn-vid-m a,.cn-vid-m button{display:flex;align-items:center;min-height:44px;padding:0 12px;border-radius:10px;color:#F3EBDD;font:600 15px Inter,system-ui,sans-serif;text-decoration:none;background:rgba(243,235,221,.08);border:0;cursor:pointer;text-align:left}'
+'.cn-vid-cab button{width:44px;height:44px;border-radius:50%;border:1px solid rgba(217,174,82,.7);background:rgba(11,31,58,.78);color:#F3EBDD;font:600 18px/1 system-ui,sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center}'

+'@media (prefers-reduced-motion:reduce){.cn-dia,.cn-dia-fondo,.cn-res,.cn-vid{animation:none}}';
D.head.appendChild(css);
function fechaEd(){var m=location.pathname.match(/(\d{4}-\d{2}-\d{2})/);if(m)return m[1];var c=D.querySelector('link[rel=canonical]');m=c&&String(c.href).match(/(\d{4}-\d{2}-\d{2})/);if(m)return m[1];
 try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date())}catch(e){return''}}
/* ---------- 1) Cabecera: «↓ PDF» y botón «Tu día» del mismo tamaño ---------- */
var ICONO_DIA='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 5.5h12.5v13a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M16.5 9H20v9.5a2 2 0 0 1-2 2" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M7 9h6.5M7 12.5h6.5M7 16h4" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>';
var bp=D.getElementById('btnPdf'),bd=null;
function igualar(){if(!bp||!bd)return;bd.style.width='';var w=bp.getBoundingClientRect().width;if(w>20)bd.style.width=Math.round(w)+'px'}
if(bp){bp.textContent='↓ PDF';bp.setAttribute('translate','no');
 bd=D.getElementById('btnDia');var bdNuevo=!bd;if(bdNuevo){bd=D.createElement('button');bd.type='button';bd.id='btnDia';bd.className=bp.className;bd.setAttribute('translate','no');bd.innerHTML=ICONO_DIA}   /* regla 327 b: adopta el que armó la cabecera */
 var et=function(){var t=T('Tu día en 10 segundos','Your day in 10 seconds');bd.setAttribute('aria-label',t);bd.title=t};et();
 if(bdNuevo)bp.parentNode.insertBefore(bd,bp.nextSibling);bd.addEventListener('click',abrirDia);
 setTimeout(igualar,50);setTimeout(igualar,700);setTimeout(igualar,1800);addEventListener('resize',function(){setTimeout(igualar,120)});
 try{new MutationObserver(function(){et();setTimeout(igualar,80)}).observe(D.documentElement,{attributes:true,attributeFilter:['lang','data-theme']})}catch(e){}}
var fondo=null,ultimoFoco=null;
function cerrarDia(){if(!fondo)return;fondo.remove();fondo=null;D.removeEventListener('keydown',teclaDia);try{ultimoFoco&&ultimoFoco.focus()}catch(e){}}
function teclaDia(e){if(e.key==='Escape')cerrarDia()}
function abrirDia(){if(fondo)return;ultimoFoco=D.activeElement;ev('dia_abrir');
 var fichas=[].slice.call(D.querySelectorAll('.sesenta .chip60')).slice(0,8).map(function(a){var t=a.querySelector('.t60'),v=a.querySelector('.v60'),i=a.querySelector('.i60');
  return'<a class="cn-dia-f" href="'+esc(a.getAttribute('href')||'#')+'"><small>'+esc(i?i.textContent+' ':'')+esc(t?t.textContent:'')+'</small><span>'+(v?v.innerHTML:'')+'</span></a>'}).join('');
 var tres=D.querySelector('section.tres'),notas=tres?[].slice.call(tres.querySelectorAll('ol>li')).slice(0,3).map(function(li){var s=li.querySelector('span')||li;return'<li><a href="#cnTres">'+esc(s.textContent.trim())+'</a></li>'}).join(''):'';
 if(tres&&!tres.id)tres.id='cnTres';
 var ir=[['economia','Economía','Economy'],['politica','Política','Politics'],['clima','Clima','Weather'],['mar','Mar','Sea'],['deportes','Deportes','Sports'],['horoscopo','Horóscopo','Horoscope']]
  .filter(function(x){return D.getElementById(x[0])}).map(function(x){return'<a href="#'+x[0]+'">'+T(x[1],x[2])+'</a>'}).join('');
 fondo=D.createElement('div');fondo.className='cn-dia-fondo';fondo.setAttribute('translate','no');
 fondo.innerHTML='<div class="cn-dia" role="dialog" aria-modal="true" aria-labelledby="cnDiaT"><div class="cn-dia-cab"><b id="cnDiaT">'+T('Tu día en 10 segundos','Your day in 10 seconds')+'</b><button type="button" class="cn-dia-x" aria-label="'+T('Cerrar','Close')+'">✕</button></div>'
  +(fichas?'<div class="cn-dia-fichas">'+fichas+'</div>':'')+(notas?'<h3>'+T('Lo esencial','The essentials')+'</h3><ol>'+notas+'</ol>':'')+(ir?'<h3>'+T('Ir directo a','Jump to')+'</h3><div class="cn-dia-ir">'+ir+'</div>':'')+'</div>';
 D.body.appendChild(fondo);fondo.addEventListener('click',function(e){if(e.target===fondo||e.target.closest('.cn-dia-x'))return cerrarDia();var a=e.target.closest('a[href^="#"]');if(a){ev('dia_ir');cerrarDia()}});
 D.addEventListener('keydown',teclaDia);try{fondo.querySelector('.cn-dia-x').focus()}catch(e){}}
/* ---------- 2) Botón «Resumen» del Índice: solo audio, 3 minutos ---------- */
var res=null,au=null,aud=null,MV=false,VEL=[1,1.25,1.5],vi=0;
function mmss(s){s=Math.max(0,Math.floor(s||0));return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
/* 20-12-2026 (Germán, 10:56): al tocar «Resumen» se abre una ventana con el video del día, en los 5 idiomas. Publicado el 12:28.
   12:55 y 12:58 (Germán): «el video tiene que tener sincronización 100% con el reproductor de audio [...] La velocidad del video tiene que ir a
   la velocidad del audio de la voz». Por eso el video suena con SU PROPIO audio: cada video se armó con el MP3 de su idioma (con su velocidad,
   p. ej. alemán y francés 3 % más lentos), así que imagen y voz son un solo archivo y no pueden desfasarse. La barra del resumen (pausa,
   velocidad, adelantar, retroceder) controla ese mismo video. Cerrar el video cierra el resumen y al revés. Si un idioma aún no tiene video,
   suena solo el audio de ese idioma, sin ventana. ?video=0 apaga el video en un teléfono.
   13:00 (Germán): junto a la ✕, un botón circular para compartir por redes o correo el enlace que abre este mismo resumen en la edición. */
var VID_ON=ls('cn-video-demo')!=='0';if(/[?&]video=1\b/.test(location.search)){ls('cn-video-demo','1');VID_ON=true}if(/[?&]video=0\b/.test(location.search)){ls('cn-video-demo','0');VID_ON=false}
var vw=null,vd=null,VTX={es:['Video del resumen','Cerrar el resumen','Compartir','Mira el resumen de hoy de Cofrade News: las noticias del día en 2 minutos, con video y audio.','Copiar enlace','Enlace copiado','Correo'],
 en:['Summary video','Close the summary','Share','Watch today\'s Cofrade News summary: the day\'s news in 2 minutes, with video and audio.','Copy link','Link copied','Email'],
 pt:['Vídeo do resumo','Fechar o resumo','Compartilhar','Veja o resumo de hoje do Cofrade News: as notícias do dia em 2 minutos, com vídeo e áudio.','Copiar link','Link copiado','E-mail'],
 fr:['Vidéo du résumé','Fermer le résumé','Partager','Regardez le résumé du jour de Cofrade News : l’actualité en 2 minutes, en vidéo et en audio.','Copier le lien','Lien copié','E-mail'],
 de:['Video der Zusammenfassung','Zusammenfassung schließen','Teilen','Sehen Sie die heutige Zusammenfassung von Cofrade News: die Nachrichten des Tages in 2 Minuten, mit Video und Audio.','Link kopieren','Link kopiert','E-Mail']};
function vtx(i){return(VTX[LG()]||VTX.es)[i]}
function srcAud(l){return'/audio/'+fechaEd()+(l&&l!=='es'?'-'+l:'')+'.mp3'}
function srcVid(l){return'/video/'+fechaEd()+(l&&l!=='es'?'-'+l:'')+'-web.mp4'}
function srcDe(l){return MV?srcVid(l):srcAud(l)}
function enlaceRes(){return location.origin+'/edicion/'+fechaEd()+'?resumen=1&utm_source=compartir&utm_medium=video'}
function cerrarRes(){if(au)au.pause();if(res)res.hidden=true;if(vw){vw.hidden=true;var m=vw.querySelector('.cn-vid-m');if(m)m.hidden=true}}
var ICO_COMP='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>';
function compartirRes(){ev('video_compartir');var u=enlaceRes(),t=vtx(3);
 if(navigator.share){navigator.share({title:'Cofrade News',text:t,url:u}).catch(function(){});return}
 var m=vw.querySelector('.cn-vid-m');if(!m.hidden){m.hidden=true;return}var e=encodeURIComponent;
 m.innerHTML=[['WhatsApp','https://wa.me/?text='+e(t+' '+u)],['Facebook','https://www.facebook.com/sharer/sharer.php?u='+e(u)],['X','https://x.com/intent/post?text='+e(t)+'&url='+e(u)],
  ['LinkedIn','https://www.linkedin.com/sharing/share-offsite/?url='+e(u)],['Telegram','https://t.me/share/url?url='+e(u)+'&text='+e(t)],[vtx(6),'mailto:?subject='+e('Cofrade News')+'&body='+e(t+' '+u)]]
  .map(function(x){return'<a href="'+x[1]+'" target="_blank" rel="noopener">'+x[0]+'</a>'}).join('')+'<button type="button" class="cn-vid-cp">'+vtx(4)+'</button>';
 m.hidden=false;m.querySelector('.cn-vid-cp').addEventListener('click',function(){var b=this;try{navigator.clipboard.writeText(u).then(function(){b.textContent=vtx(5)})}catch(e){}})}
function armarVid(){if(vw)return;vw=D.createElement('div');vw.className='cn-vid';vw.hidden=true;vw.setAttribute('translate','no');vw.setAttribute('role','region');
 vw.innerHTML='<div class="cn-vid-cab"><button type="button" class="cn-vid-s">'+ICO_COMP+'</button><button type="button" class="cn-vid-x">✕</button></div><div class="cn-vid-m" hidden></div><i class="cn-vid-c" hidden aria-hidden="true"></i><video playsinline preload="metadata" disablepictureinpicture></video>';
 D.body.appendChild(vw);vd=vw.querySelector('video');
 function et(){vw.setAttribute('aria-label',vtx(0));vw.querySelector('.cn-vid-x').setAttribute('aria-label',vtx(1));vw.querySelector('.cn-vid-s').setAttribute('aria-label',vtx(2))}et();
 vw.querySelector('.cn-vid-x').addEventListener('click',function(){cerrarRes();ev('video_cerrar')});
 vw.querySelector('.cn-vid-s').addEventListener('click',compartirRes);
 vd.addEventListener('click',function(){if(au!==vd)return;if(vd.paused){parar();vd.play().catch(function(){})}else vd.pause()});
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}}
/* 12:28 (Germán, con captura): el video parte grande, arriba, y termina sobre la barra del resumen, que queda a la vista. */
function medir(){if(!vw)return;try{var top=10,abajo=(res&&!res.hidden?res.offsetHeight+12+12:16),alto=Math.max(200,innerHeight-top-abajo),w=Math.min(innerWidth*.94,alto*9/16);
 vw.style.top=top+'px';vw.style.width=Math.round(w)+'px';vw.style.height=Math.round(w*16/9)+'px'}catch(e){}}
addEventListener('resize',medir);
function mostrarVid(){if(!vw)return;if(MV&&res&&!res.hidden){if(vw.hidden){vw.hidden=false;ev('video_abrir')}medir()}else vw.hidden=true}
function fuente(l){if(au&&!au.paused)au.pause();MV=!!(VID_ON&&vd);au=MV?vd:aud;au.__l=au.__q=l;au.__nota=0;if(vd)vd.__rep=0;if(res)res.__error=0;au.src=srcDe(l);mostrarVid()}
/* 23-12-2026 23:36 (regla 556, Germán con capturas: «El "video resumen" (con su audio) no está funcionando en los idiomas de inglés y francés»):
   al cambiar de idioma en el teléfono, el video nuevo a veces quedaba colgado (pantalla negra, ❚❚ y 0:00) o fallaba sin aviso. Ahora:
   si en 7 segundos no avanza, se pide de nuevo una vez (sin caché); si vuelve a fallar, suena el audio de ese idioma y la ventana negra se cierra. */
/* regla 691 (29-12-2026, Germán: «el audio comienza y a los pocos segundos queda en silencio»): en el celular la voz ya suena en su propio
   audio y el video va mudo al compás. Si el video falta (404) o no avanza en 7 s, antes se volvía a cargar ese mismo audio desde cero y se pedía
   play() fuera del toque del lector: Chrome de Android lo bloquea y quedaba en silencio. Si la voz ya suena con ese audio, sigue sin cortes. */
function aAudio(era){var l=au.__l,q=au.__q,s=srcAud(l),sigue=!!(aud&&aud.__s===s&&!aud.paused&&!aud.ended);MV=false;ev(sigue?'video_falta_sigue':'video_falta');try{vd.removeAttribute('src');vd.load()}catch(e){}au=aud;au.__l=l;au.__q=q;au.__nota=0;if(!sigue){au.src=s;aud.__s=s}mostrarVid();if(era&&!sigue)au.play().catch(function(){})}
function reVid(){if(!vd||au!==vd)return false;if(vd.__rep)return false;vd.__rep=1;ev('video_reintento');var era=!vd.paused||(res&&res.__quiere);vd.src=srcVid(vd.__l)+'?r='+Date.now();try{vd.load()}catch(e){}if(era)vd.play().catch(function(){});vigia();return true}
var vigT=0;function vigia(){clearTimeout(vigT);if(!vd||au!==vd)return;var t0=vd.currentTime;vigT=setTimeout(function(){if(au!==vd||vd.paused||vd.ended)return;if(vd.readyState>=3&&vd.currentTime>t0)return;if(!reVid())aAudio(true)},7000)}
function girar(){if(!vw)return;var c=vw.querySelector('.cn-vid-c');if(c)c.hidden=!(au===vd&&!vd.paused&&vd.readyState<3)}
function armarRes(){if(res)return;res=D.createElement('div');res.className='cn-res';res.hidden=true;res.setAttribute('translate','no');res.setAttribute('role','region');
 res.innerHTML='<div class="cn-res-fila"><button type="button" class="cn-res-play"></button><div class="cn-res-info"><div class="cn-res-tit"></div><div class="cn-res-t"></div><div class="cn-res-barra"><i></i></div></div><button type="button" class="cn-res-b cn-res-v">1×</button><button type="button" class="cn-res-b cn-res-x">✕</button></div><audio preload="none"></audio>';
 D.body.appendChild(res);aud=res.querySelector('audio');if(VID_ON)armarVid();fuente(LG());compa();
 var play=res.querySelector('.cn-res-play'),txt=res.querySelector('.cn-res-t'),barra=res.querySelector('.cn-res-barra i');
 function on(n,f){[aud,vd].forEach(function(m){if(m)m.addEventListener(n,function(e){if(m===au)f(e)})})}
 function pinta(){var on1=!au.paused&&!au.ended;play.textContent=on1?'❚❚':'▶';play.setAttribute('aria-label',on1?T('Pausar','Pause'):T('Escuchar','Play'));
  res.setAttribute('aria-label',T('Resumen en audio','Audio summary'));res.querySelector('.cn-res-tit').textContent=T('Lo esencial del día','Today’s essentials');
  res.querySelector('.cn-res-v').setAttribute('aria-label',T('Velocidad','Speed'));res.querySelector('.cn-res-x').setAttribute('aria-label',T('Cerrar el resumen','Close the summary'));
  if(!res.__error)txt.textContent=mmss(au.currentTime)+(au.duration?' / '+mmss(au.duration):'')+(au.__nota&&LG()!=='es'?' · '+T('Por ahora el resumen de hoy está solo en español.','Today\'s summary is only in Spanish for now.'):'');barra.style.width=(au.duration?Math.min(100,au.currentTime/au.duration*100):0)+'%'}
 on('timeupdate',pinta);on('timeupdate',function(){if(vw&&au===vd){var b=vw.querySelector('.cn-vid-s');if(b)b.classList.toggle('brilla',vd.currentTime>=60)}});   /* 14:31 (Germán): desde el minuto 1, el botón de compartir brilla para invitar a compartir */on('play',function(){pinta();mostrarVid();vigia();girar()});['waiting','playing','canplay','pause','emptied','loadeddata'].forEach(function(n){on(n,girar)});on('pause',pinta);on('loadedmetadata',function(){au.playbackRate=VEL[vi];pinta()});on('ended',function(){pinta();ev('resumen_fin')});
 on('error',function(){var era=!au.paused||res.__quiere,l=au.__l;
  if(MV){if(reVid())return;aAudio(era);return}   /* sin video de ese idioma: un reintento y después suena su audio */
  if(au.__l!=='es'){au.__l='es';au.__nota=1;au.src=srcAud('es');if(era)au.play().catch(function(){});return}
  res.__error=1;txt.textContent=T('El resumen en audio de hoy todavía no está listo. Vuelve en un rato.',"Today's audio summary is not ready yet. Please check back soon.");pinta()});
 play.addEventListener('click',function(){if(au.paused){parar();au.play().catch(function(){})}else au.pause()});
 res.querySelector('.cn-res-v').addEventListener('click',function(){vi=(vi+1)%VEL.length;au.playbackRate=VEL[vi];this.textContent=String(VEL[vi]).replace('.',',')+'×'});
 res.querySelector('.cn-res-x').addEventListener('click',cerrarRes);
 res.querySelector('.cn-res-barra').addEventListener('click',function(e){var r=this.getBoundingClientRect();if(au.duration)au.currentTime=(e.clientX-r.left)/r.width*au.duration});
 try{new MutationObserver(function(){if(au.__q!==LG()){var era=!au.paused;fuente(LG());if(era){parar();au.play().catch(function(){})}}pinta()}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}pinta()}
function parar(){try{if(window.speechSynthesis)speechSynthesis.cancel();[].forEach.call(D.querySelectorAll('audio,video'),function(a){if(a!==au&&!a.paused)a.pause()})}catch(e){}}
/* 27-12-2026 (regla 629, Germán: «si el lector apaga su pantalla del celular… la voz del "Resumen"… se pueda seguir escuchando», en los 5
   idiomas): el teléfono detiene los videos al apagar la pantalla, pero deja seguir los audios. En el teléfono, mientras se ve el video del
   resumen, el sonido sale del audio del mismo día e idioma (es el mismo audio con que se arma el video) y el video corre en silencio al
   compás. Con la pantalla apagada el video se detiene y la voz sigue; al encenderla, el video se pone al día solo. Si ese audio falla, el
   video vuelve a sonar como antes. La pantalla bloqueada muestra «Resumen del día» con ▶ y ❚❚. */
var MOV=/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent)||(navigator.maxTouchPoints>1&&/Macintosh/.test(navigator.userAgent)),compOff=0,sincT=0,PM=window.HTMLMediaElement&&HTMLMediaElement.prototype;
var RES_T={es:'Resumen del día',en:'Daily summary',pt:'Resumo do dia',fr:'Résumé du jour',de:'Tageszusammenfassung'};
function comp(){return!!(MOV&&PM&&!compOff&&MV&&vd&&aud&&au===vd)}
function alCompas(t){sincT=Date.now();try{vd.currentTime=t}catch(e){}}
function sesRes(){var M=navigator.mediaSession;if(!M)return;try{if(window.MediaMetadata)M.metadata=new MediaMetadata({title:RES_T[LG()]||RES_T.es,artist:'Cofrade News',album:fechaEd(),artwork:[{src:'/icono-512.png',sizes:'512x512',type:'image/png'}]});
 M.setActionHandler('play',function(){if(D.visibilityState!=='visible'&&comp()){PM.play.call(aud).catch(function(){});return}parar();au.play().catch(function(){})});
 M.setActionHandler('pause',function(){if(au)au.pause();if(aud&&!aud.paused)PM.pause.call(aud)});
 ['nexttrack','previoustrack'].forEach(function(a){try{M.setActionHandler(a,null)}catch(e){}})}catch(e){}}
function compa(){[aud,vd].forEach(function(m){if(m)m.addEventListener('play',sesRes)});if(!vd||!aud||!PM||vd.__comp)return;vd.__comp=1;
 vd.play=function(){if(comp()){vd.muted=true;var s=srcAud(vd.__l||LG());if(aud.__s!==s){aud.__s=s;aud.src=s}try{aud.currentTime=vd.currentTime||0}catch(e){}aud.playbackRate=vd.playbackRate;
   var pa=PM.play.call(aud);if(pa&&pa.catch)pa.catch(function(e){if(e&&e.name==='NotAllowedError'){PM.pause.call(vd);return}compOff=1;vd.muted=false})}
  return PM.play.call(vd)};
 vd.pause=function(){PM.pause.call(vd);if(comp()&&!aud.paused)PM.pause.call(aud)};
 vd.addEventListener('seeking',function(){if(!comp()||Date.now()-sincT<800)return;try{aud.currentTime=vd.currentTime}catch(e){}});
 vd.addEventListener('ratechange',function(){if(comp())aud.playbackRate=vd.playbackRate});
 vd.addEventListener('timeupdate',function(){if(!comp()||aud.paused||vd.paused||D.visibilityState!=='visible')return;if(Math.abs(aud.currentTime-vd.currentTime)>0.35)alCompas(aud.currentTime)});
 aud.addEventListener('error',function(){if(comp()&&aud.__s){compOff=1;vd.muted=false}});
 aud.addEventListener('pause',function(){if(comp()&&D.visibilityState==='visible'&&!vd.paused&&!aud.ended)PM.pause.call(vd)});   /* otra cosa calló la voz (radio, podcast): el video también se detiene */
 D.addEventListener('visibilitychange',function(){if(D.visibilityState!=='visible'||!comp()||!aud.__s)return;
  if(aud.ended){alCompas(vd.duration||aud.currentTime);return}
  alCompas(aud.currentTime);if(!aud.paused&&vd.paused)PM.play.call(vd).catch(function(){})})}
function abrirRes(){armarRes();ev('resumen_abrir');var m=D.getElementById('cnMenu');if(m){var x=[].filter.call(m.querySelectorAll('button'),function(b){return/Cerrar|Close|Fermer|Schlie|Fechar/i.test(b.getAttribute('aria-label')||'')})[0];if(x)x.click()}
 res.hidden=false;res.__quiere=1;if(au.__q!==LG())fuente(LG());mostrarVid();parar();au.play().then(function(){ev('resumen_play')}).catch(function(){})}
/* Quien llega por un enlace compartido (?resumen=1) ve el resumen abierto con su video; si el teléfono no deja partir solo, basta tocar ▶. */
if(/[?&]resumen=1\b/.test(location.search))setTimeout(function(){try{abrirRes();ev('resumen_desde_enlace')}catch(e){}},900);
var intentosR=0;(function botonRes(){var rap=D.querySelector('#cnMenu .cn-rap');if(!rap){if(++intentosR<40)setTimeout(botonRes,300);return}if(rap.querySelector('.cn-res-btn'))return;
 var b=D.createElement('button');b.type='button';b.className='cn-pod-btn cn-res-btn';b.setAttribute('translate','no');
 b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M13 3 5 14h6l-1 7 8-11h-6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg><span></span>';
 var et=function(){b.querySelector('span').textContent=T('Resumen','Summary');b.setAttribute('aria-label',T('Resumen en audio: lo esencial del día','Audio summary: today’s essentials'))};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 b.addEventListener('click',abrirRes);rap.insertBefore(b,rap.firstChild)})();
/* ---------- 3) «Más secciones»: QUITADO el 12-12-2026 23:12 (Germán: «desordena los contenidos (deben quedar como antes, en orden secuencial)»). Las secciones quedan en su orden original. ---------- */
/* ---------- 4) Invitación a suscribirse: en Política, antes de «Gobierno por gobierno» ---------- */
/* 13-12-2026 00:23 (Germán, con captura): «Agrega también este banner de suscripción antes del punto 6 (Efemérides del día)».
   El mismo banner va en dos lugares: en Política, antes de «Gobierno por gobierno», y antes de la sección 6. Si el lector cierra uno,
   se van los dos (y no vuelven en una semana); si se suscribe en uno, el otro también desaparece. El de Efemérides se inscribe con
   origen «invita-efem», para ver en el Panel cuál de los dos convence más. */
/* 13-12-2026 · Regla 298 (Germán, 20:54): los dos banners de suscripción giran como carrusel cada 4 segundos con un acceso directo
   al Podcast (retención), y vuelven a la suscripción, y así. El giro se detiene mientras el lector escribe su correo, pone el mouse
   encima o tiene la pestaña oculta; con «reducir movimiento» no gira solo (quedan los puntos). Quien ya está suscrito ve solo el Podcast. */
var POD_CAR=true;   /* regla 302: publicado el 13-12-2026 */
var POD_MIC='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6"/></svg>';
if(POD_CAR){var cssP=D.createElement('style');cssP.textContent='.cn-inv.car{display:grid;padding:0;overflow:hidden}'
+'.cn-inv.car>.sl{grid-area:1/1;display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding:20px 20px 56px;opacity:0;visibility:hidden;transition:opacity .35s ease,visibility 0s linear .35s}'
+'.cn-inv.car>.sl.on{opacity:1;visibility:visible;transition:opacity .45s ease .3s}'
+'.cn-inv .pts{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);display:flex;gap:2px}'
+'.cn-inv .pts button{width:30px;height:24px;border:0;padding:0;background:none;cursor:pointer;display:flex;align-items:center;justify-content:center}'
+'.cn-inv .pts button::before{content:"";width:8px;height:8px;border-radius:999px;background:rgba(243,235,221,.4);transition:width .3s,background .3s}'
+'.cn-inv .pts button[aria-current=true]::before{width:22px;background:#D9AE52}'
+'.cn-inv .pic{flex:none;width:60px;height:60px;border-radius:50%;border:2px solid #D9AE52;background:rgba(217,174,82,.12);display:flex;align-items:center;justify-content:center;animation:cnPodLat 2.4s ease-out infinite}'
+'.cn-inv .pic svg{width:28px;height:28px;fill:none;stroke:#D9AE52;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.cn-inv .s3 .t{flex:1 1 220px}'
+'@keyframes cnPodLat{0%{box-shadow:0 0 0 0 rgba(217,174,82,.5)}70%{box-shadow:0 0 0 12px rgba(217,174,82,0)}100%{box-shadow:0 0 0 0 rgba(217,174,82,0)}}'
+'.cn-inv .s2 .t{flex:1 1 220px}.cn-inv .pbtn{border:0;border-radius:999px;padding:10px 20px;font:700 15px Inter,system-ui,sans-serif;background:#D9AE52;color:#0B1F3A;cursor:pointer;min-height:44px;display:inline-flex;align-items:center;gap:8px}'
+'.cn-inv .pbtn span{color:#0B1F3A}.cn-inv.car>.sl{align-content:center}.cn-inv.car .t{padding-right:0}.cn-inv.car .s2 .t,.cn-inv.car .s3 .t{display:flex;flex-direction:column}.cn-inv.car .sl>.pbtn{margin:24px auto 0}@font-face{font-family:"CnCorB";font-style:normal;font-weight:700;font-display:swap;src:url(/f/cormorant-garamond-latin-700-normal.woff2) format("woff2")}.cn-inv.car .t b{font-family:"CnCorB","Cormorant Garamond",Georgia,serif;font-weight:700;color:#E2BE6A;letter-spacing:.2px}.cn-inv.car .s1>form{margin-top:30px}.cn-inv.car .s1 .t b{margin-bottom:14px;text-wrap:balance}.cn-inv.car .s2 .t,.cn-inv.car .s3 .t{flex:1 1 calc(100% - 80px)}.cn-inv.car .s2 .t b,.cn-inv.car .s3 .t b{white-space:nowrap;margin-bottom:10px}a.pbtn{text-decoration:none}.cn-inv .pbtn svg.av{width:18px;height:18px;fill:none;stroke:#0B1F3A;stroke-width:1.8;stroke-linejoin:round}.cn-inv .pbtn svg{width:14px;height:14px;fill:currentColor}.cn-inv .eq{display:inline-flex;gap:3px;align-items:flex-end;height:14px;margin-left:2px}.cn-inv .eq i{width:3px;background:#0B1F3A;border-radius:2px;animation:cnPodEq 1s ease-in-out infinite}'
+'.cn-inv .eq i:nth-child(2){animation-delay:.2s}.cn-inv .eq i:nth-child(3){animation-delay:.4s}@keyframes cnPodEq{0%,100%{height:4px}50%{height:14px}}'
+'/* regla 340 (14-12-2026, Germán 17:30): el carrusel mide lo mismo que los banners «Placa de honor» (180 px en computador y tableta, 512 en el teléfono) y con letras del mismo tamaño */.cn-inv.car{height:180px;border-radius:10px;margin:26px 0;grid-template-columns:minmax(0,1fr)}.cn-inv.car>.sl{flex-wrap:nowrap;gap:26px;padding:0 40px 20px;align-content:normal}.cn-inv.car .t{flex:1 1 auto!important;min-width:0;justify-content:center}.cn-inv.car .t b,.cn-inv.car .s1 .t b{font-size:30px;line-height:1.08;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0 0 8px}.cn-inv.car .t span{font-size:15px;line-height:1.45;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}.cn-inv.car .pic{width:72px;height:72px}.cn-inv.car .pic svg{width:32px;height:32px}.cn-inv.car .sl>.pbtn{margin:0!important;flex:none;min-height:46px;padding:0 26px;font-size:16px}.cn-inv.car .s1>form{margin:0!important;flex:0 0 400px;flex-wrap:nowrap}.cn-inv.car .s1 input{min-height:46px;font-size:16px}.cn-inv.car .s1 button[type=submit]{min-height:46px;padding:0 24px;font-size:16px}.cn-inv.car .s1>.n{position:absolute;left:40px;right:40px;bottom:26px;font-size:13px}@media (min-width:641px) and (max-width:1100px){.cn-inv.car>.sl{gap:18px;padding:0 28px 20px}.cn-inv.car .t b,.cn-inv.car .s1 .t b{font-size:26px;line-height:1.1}.cn-inv.car .t span{font-size:14px}.cn-inv.car .sl>.pbtn{padding:0 20px}.cn-inv.car .pic{width:60px;height:60px}}@media (min-width:641px) and (max-width:900px){.cn-inv.car .s1{flex-direction:column;align-items:stretch;justify-content:center;gap:10px}.cn-inv.car .s1 .t span{-webkit-line-clamp:1}.cn-inv.car .s1>form{flex:none;width:100%}}@media (max-width:640px){.cn-inv.car{height:auto;min-height:512px}.cn-inv.car>.sl{flex-direction:column;justify-content:center;text-align:center;gap:16px;padding:34px 26px 56px}.cn-inv.car .t{align-items:center}.cn-inv.car .t b,.cn-inv.car .s1 .t b{font-size:26px;line-height:1.1;white-space:normal!important;text-wrap:balance}.cn-inv.car .t span{-webkit-line-clamp:unset;display:block}.cn-inv.car .pic{width:92px;height:92px}.cn-inv.car .pic svg{width:40px;height:40px}.cn-inv.car .sl>.pbtn{width:100%;justify-content:center;min-height:48px;margin-top:auto!important}.cn-inv.car .t{flex:none!important;width:100%}.cn-inv.car .sl>*{max-width:100%;box-sizing:border-box}.cn-inv.car .s1>form{flex:none;width:100%;flex-direction:column}.cn-inv.car .s1 input{flex:none}.cn-inv.car .s1 input,.cn-inv.car .s1 button[type=submit]{width:100%;min-height:48px}.cn-inv.car .s1>.n{left:26px;right:26px;bottom:34px}}'
+':root[data-theme=dark] .cn-inv.car,:root[data-theme=dark] .cn-inv{background:#050C16}'   /* regla 348: en modo noche, negro como la «Placa de honor» */
+'@media (prefers-reduced-motion:reduce){.cn-inv.car>.sl{transition:none}.cn-inv .pic,.cn-inv .eq i{animation:none}}';D.head.appendChild(cssP)}
function abrirPod(){ev('pod_desde_banner');var fab=D.getElementById('cnFab');if(fab)fab.click();var t=0,iv=setInterval(function(){var b=D.querySelector('.cn-pod-btn[aria-controls="cnPod"]'),p=D.getElementById('cnPod')   /* regla 305: no el botón «Resumen», que también usa la clase cn-pod-btn */;if(b||++t>25){clearInterval(iv);if(b&&(!p||p.hidden))b.click()}},120)}
function carrusel(w){var k=0,sl=w.querySelectorAll('.sl'),pts=w.querySelectorAll('.pts button'),quieto=false;try{quieto=matchMedia('(prefers-reduced-motion: reduce)').matches}catch(e){}
 function ir(n){k=n;for(var i=0;i<sl.length;i++){var on=i===k;sl[i].classList.toggle('on',on);sl[i].setAttribute('aria-hidden',on?'false':'true');try{sl[i].inert=!on}catch(e){}if(pts[i])pts[i].setAttribute('aria-current',on?'true':'false')}}
 function pausa(){var f=w.querySelector('form'),a=D.activeElement;return D.hidden||w.matches(':hover')||!!(f&&(f.contains(a)||(f.email&&f.email.value)))}
 var iv=0;function reloj(){clearInterval(iv);iv=setInterval(function(){if(!w.isConnected){clearInterval(iv);return}if(quieto||sl.length<2||pausa())return;ir((k+1)%sl.length)},4000)}reloj();
 [].forEach.call(pts,function(b,i){b.addEventListener('click',function(){ir(i);reloj()})});ir(0)}
function invitar(){if(/[?&]utm_source=correo\b/.test(location.search))ls('cn-suscrito','1');var sus=!!ls('cn-suscrito');if(sus&&!POD_CAR)return;var c=+ls('cn-invita-cerrada')||0;if(!POD_CAR&&Date.now()-c<6048e5)return;   /* regla 301: el carrusel no se cierra */
 var gob=[].filter.call(D.querySelectorAll('p.gob-sub2'),function(p){return/Gobierno por gobierno|Government by government/i.test(p.textContent)})[0];
 if(gob)banner(gob,'invita',sus);var ef=D.getElementById('efemerides');if(ef)banner(ef,'invita-efem',sus)}
function todos(){return[].slice.call(D.querySelectorAll('.cn-inv'))}
/* 14-12-2026 · Regla 346 (Germán 19:19, DEMO con ?v=brillo): el botón dorado del carrusel «palpita» con el mismo brillo del ícono de la
   izquierda, para invitar a tocarlo, y detrás del texto pasan de izquierda a derecha unas líneas de puntos y rayas (como Morse, o las
   líneas de velocidad de Star Wars), tenues, que entran y se van. Detrás del texto, nunca encima; sin movimiento si el lector pidió
   «reducir movimiento». Es CSS puro (no un GIF): pesa casi nada y se ve nítido en cualquier pantalla. */
var POD_BRILLO=/[?&]v=brillo\b/.test(location.search)||true;   /* 14-12-2026 19:37: Germán, «publicar» */
if(POD_BRILLO){var cssB=D.createElement('style');cssB.textContent='.cn-qz button,.cn-inv.car .sl>.pbtn,.cn-inv.car .s1 button[type=submit]{animation:cnPodLat 2.4s ease-out infinite}'
+'.cn-inv.car>.sl{position:relative;z-index:1}.cn-morse{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:0;border-radius:inherit}'
+'.cn-morse>i{position:absolute;left:0;right:0;height:3px;opacity:0;animation:var(--a) 6.6s linear var(--w) infinite;will-change:transform}'
+'.cn-morse>i>s{position:absolute;left:-300px;top:0;display:flex;gap:7px;align-items:center;text-decoration:none;-webkit-mask-image:linear-gradient(90deg,transparent,#000 65%);mask-image:linear-gradient(90deg,transparent,#000 65%)}'
+'.cn-morse>i>s>b{display:block;height:2px;border-radius:2px;background:var(--c)}'
/* regla 348 (Germán 19:31): todas cruzan en unos 4,5 s, pausa de 2 s y vuelven; tres velocidades (cruce en 2,6 s, 3 s y 3,4 s) */
+'@keyframes cnMoA{0%{transform:translateX(0);opacity:0}4%{opacity:1}36%{opacity:1}40%{transform:translateX(calc(100% + 300px));opacity:0}100%{transform:translateX(calc(100% + 300px));opacity:0}}'
+'@keyframes cnMoB{0%{transform:translateX(0);opacity:0}4%{opacity:1}41%{opacity:1}45%{transform:translateX(calc(100% + 300px));opacity:0}100%{transform:translateX(calc(100% + 300px));opacity:0}}'
+'@keyframes cnMoC{0%{transform:translateX(0);opacity:0}4%{opacity:1}47%{opacity:1}51%{transform:translateX(calc(100% + 300px));opacity:0}100%{transform:translateX(calc(100% + 300px));opacity:0}}'
+'@media (prefers-reduced-motion:reduce){.cn-qz button,.cn-inv.car .sl>.pbtn,.cn-inv.car .s1 button[type=submit]{animation:none}.cn-morse{display:none}}';D.head.appendChild(cssB)}
function morse(w){   /* reglas 346 y 348: 4 rachas; cada una es una raya principal con 1 o 2 compañeras más tenues, pegadas, que la siguen */
 var L=D.createElement('div');L.className='cn-morse';L.setAttribute('aria-hidden','true');var h='',
 /* [altura %, animación, retraso s, patrón principal, compañeras: [desfase vertical px, retraso extra s, opacidad, patrón]] */
 G=[[16,'cnMoA',0,'.-.. --- -',[[5,.08,.22,'-- .-']]],
  [38,'cnMoC',.5,'-.-. --- ..-.',[[-5,.06,.25,'.- -..'],[6,.14,.15,'- ..']]],
  [62,'cnMoB',1.1,'-. . .-- ...',[[5,.1,.2,'.-- -']]],
  [86,'cnMoA',1.6,'.-. .- -.. .. ---',[[-5,.07,.22,'-.. ..-'],[5,.15,.13,'. -']]]],
 raya=function(t){var s='';t.split('').forEach(function(c){s+=c==='.'?'<b style="width:3px"></b>':c==='-'?'<b style="width:15px"></b>':'<b style="width:0;margin-right:9px"></b>'});return s};
 G.forEach(function(g){var oro=g[0]%2?'226,190,106':'243,235,221';
  h+='<i style="top:'+g[0]+'%;--a:'+g[1]+';--w:'+g[2]+'s;--c:rgba('+oro+',.6)"><s>'+raya(g[3])+'</s></i>';
  g[4].forEach(function(c){h+='<i style="top:calc('+g[0]+'% + '+c[0]+'px);--a:'+g[1]+';--w:'+(g[2]+c[1]).toFixed(2)+'s;--c:rgba('+oro+','+c[2]+')"><s>'+raya(c[3])+'</s></i>'})});
 L.innerHTML=h;w.insertBefore(L,w.firstChild)}
/* regla 742: pase anti-robots invisible para la suscripción */
function pase(cb){var D=document,fin=false,id=null,c=null;var done=function(x){if(fin)return;fin=true;try{if(id!==null)turnstile.remove(id)}catch(e){}if(c)c.remove();cb(x||'')};var go=function(){c=D.createElement('div');c.style.cssText='position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:99999';D.body.appendChild(c);try{id=turnstile.render(c,{sitekey:'0x4AAAAAAGAKCkb75CKKeT2q',appearance:'interaction-only',language:(D.documentElement.lang||'es').slice(0,2),callback:done,'error-callback':function(){done('')},'timeout-callback':function(){done('')}})}catch(e){done('')}setTimeout(function(){done('')},90000)};if(window.turnstile)return go();var sc=D.createElement('script');sc.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';sc.async=true;sc.onload=go;sc.onerror=function(){done('')};D.head.appendChild(sc)}
function banner(ancla,origen,sus){
 var w=D.createElement('div');w.className=POD_CAR?'cn-inv car':'cn-inv';w.setAttribute('role','region');w.setAttribute('data-origen',origen);
 var CU='<div class="t"><b class="i1"></b><span class="i2"></span></div><form novalidate><input type="email" name="email" autocomplete="email" required><input type="text" name="web" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true"><button type="submit"></button></form>';
 var AV='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/></svg>';
 var TU='<div class="sl s3"><span class="pic">'+AV+'</span><div class="t"><b class="u1"></b><span class="u2"></span></div><a class="pbtn" href="/bienvenida?utm_source=banner_edicion" data-cn-ev="turistas_desde_banner">'+AV.replace('aria-hidden="true"','aria-hidden="true" class="av"')+'<span></span></a></div>';
 var PO='<div class="sl s2"><span class="pic">'+POD_MIC+'</span><div class="t"><b class="p1"></b><span class="p2"></span></div><button type="button" class="pbtn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12.5-7.5z"/></svg><span></span><span class="eq" aria-hidden="true"><i></i><i></i><i></i></span></button></div>';
 if(!POD_CAR)w.innerHTML=CU+'<button type="button" class="x">✕</button><div class="n" aria-live="polite"></div>';
 else if(sus){w.className='cn-inv car solo';w.innerHTML=PO.replace('sl s2','sl s2 on')+TU+'<div class="pts"><button type="button"></button><button type="button"></button></div>'}
 else w.innerHTML='<div class="sl s1 on">'+CU+'<div class="n" aria-live="polite"></div></div>'+PO+TU+'<div class="pts"><button type="button"></button><button type="button"></button><button type="button"></button></div>';
 ancla.parentNode.insertBefore(w,ancla);
 if(POD_BRILLO&&POD_CAR)morse(w);
 var et=function(){w.setAttribute('aria-label',T('Suscripción gratuita','Free subscription'));w.querySelector('.i1').textContent=T('Recíbelo gratis cada mañana a las 7:00','Get it free every morning at 7:00');
  w.querySelector('.i2').textContent=T('Un correo al día, sin costo. Te das de baja cuando quieras.','One email a day, free. Unsubscribe anytime.');var i=w.querySelector('input[type=email]');if(i){i.placeholder=T('tu@correo.cl','you@email.com');i.setAttribute('aria-label',T('Tu correo','Your email'))}
  var sb=w.querySelector('button[type=submit]');if(sb)sb.textContent=T('Suscribirme','Subscribe');if(POD_CAR){var q=function(c){return w.querySelector(c)};if(q('.p1'))q('.p1').textContent=T('Las noticias del día en 15 minutos',"Today's news in 15 minutes");if(q('.p2'))q('.p2').textContent=T('Radio Cofradía: 10 podcasts nuevos cada día desde las 08:30, donde dos voces conversan, analizan y debaten cada tema. En español e inglés.','Radio Cofradía: 10 new podcasts every day from 8:30 a.m., where two voices talk through, analyse and debate each topic. In Spanish and English.');if(q('.pbtn span'))q('.pbtn span').textContent=T('Escuchar el Podcast','Listen to the Podcast');if(q('.u1'))q('.u1').textContent=T('Bienvenido a Chile','Welcome to Chile');if(q('.u2'))q('.u2').textContent=T('Datos para Turistas: transporte seguro desde el aeropuerto, taxi, propinas, cambio de dinero y un audio de 2 minutos, en 5 idiomas. Compártelo con quien viene de visita.',"Travelers' guide: safe transport from the airport, taxis, tipping, money exchange and a 2-minute audio, in 5 languages. Share it with anyone coming to visit.");if(q('.s3 .pbtn span'))q('.s3 .pbtn span').textContent=T('Datos al llegar a Chile','Tips for arriving in Chile');var pp=w.querySelectorAll('.pts button'),et3=[T('Ver la suscripción','Show the subscription'),T('Ver el Podcast','Show the Podcast'),T('Ver Datos para Turistas (lámina)',"Show the travelers' guide")];if(w.classList.contains('solo'))et3.shift();[].forEach.call(pp,function(b,i){b.setAttribute('aria-label',et3[i]||'')})}var xb=w.querySelector('.x');if(xb)xb.setAttribute('aria-label',T('Cerrar invitación','Close invitation'))};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 try{var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){ev(origen==='invita'?'invita_vista':'invita_vista_efem');io.disconnect()}},{threshold:.6});io.observe(w)}catch(e){}
 var xb2=w.querySelector('.x');if(xb2)xb2.addEventListener('click',function(){ls('cn-invita-cerrada',String(Date.now()));ev('invita_cerrar');todos().forEach(function(x){x.remove()})});
 if(POD_CAR){var pb=w.querySelector('.s2 .pbtn');if(pb)pb.addEventListener('click',abrirPod);carrusel(w);var aj=function(){w.querySelectorAll('.t b').forEach(function(b){b.style.fontSize='';if(innerWidth<=640)return;var f=parseFloat(getComputedStyle(b).fontSize)||30;while(b.scrollWidth>b.clientWidth+1&&f>18){f-=.5;b.style.fontSize=f+'px'}})};   /* regla 340: parte del tamaño de los banners (30 px) */aj();addEventListener('resize',aj);try{document.fonts.ready.then(aj)}catch(e){}}   /* regla 302: título en una línea */
 var f=w.querySelector('form'),n=w.querySelector('.n');if(!f)return;var b=f.querySelector('button');
 f.addEventListener('submit',function(e){e.preventDefault();var em=f.email.value.trim();if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)){n.textContent=T('Revisa tu correo: falta algo.','Check your email address.');f.email.focus();return}
  b.disabled=true;n.textContent=T('Enviando…','Sending…');
  pase(function(ts){fetch('/suscribir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:em,web:f.web.value,ts:ts,origen:origen,idioma:LG()})}).then(function(r){return r.json()}).then(function(j){n.textContent=j.mensaje||'';if(j.ok){ls('cn-suscrito','1');ev(origen==='invita'?'invita_si':'invita_si_efem');ev('suscripcion_correo');f.remove();todos().forEach(function(x){if(x!==w)x.remove()})}})
  .catch(function(){n.textContent=T('Sin conexión. Intenta de nuevo.','No connection. Try again.')}).finally(function(){b.disabled=false})})})}
/* Regla 320 (14-12-2026, Germán: «Muéstrame una demo del Quiz diario y cómo se vería en el Newsletter»). Quiz de 5 preguntas armado
   SOLO con lo que trae la edición del día (nada inventado): en qué sección salió una noticia, cuál es una de las destacadas, el dólar,
   la UF y la máxima de Santiago. Las preguntas y el orden salen de la fecha (todos los lectores juegan el mismo quiz). Se juega una
   vez al día, con racha de días seguidos y un resultado en cuadritos para compartir. Limpio: en la edición solo hay una tarjeta chica
   bajo «Hoy en 60 segundos»; el quiz se abre en una ventana. DEMO con ?v=quiz. */
var QUIZ=/[?&]v=quiz\b/.test(location.search)||true;   // 14-12-2026 09:52: Germán, «publicar quiz»
function quizFecha(){var m=location.pathname.match(/\d{4}-\d{2}-\d{2}/);if(m)return m[0];try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date())}catch(e){return new Date().toISOString().slice(0,10)}}
function quizAzar(sem){var h=1779033703^sem.length;for(var i=0;i<sem.length;i++){h=Math.imul(h^sem.charCodeAt(i),3432918353);h=h<<13|h>>>19}return function(){h=Math.imul(h^h>>>16,2246822507);h=Math.imul(h^h>>>13,3266489909);h^=h>>>16;return(h>>>0)/4294967296}}
function quizMezcla(a,r){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(r()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function quizNum(t){var x=String(t||'').replace(/[^\d,.-]/g,'');if(/,\d{1,2}$/.test(x))x=x.replace(/\./g,'').replace(',','.');else x=x.replace(/[.,](?=\d{3}\b)/g,'');var n=parseFloat(x);return isNaN(n)?null:n}
function quizPlata(n,dec){return '$ '+n.toLocaleString('es-CL',{minimumFractionDigits:dec,maximumFractionDigits:dec})}
function quizPalabras(t){return String(t).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').split(/[^a-z0-9]+/).filter(function(w){return w.length>3})}
function quizParecido(a,b){var A=quizPalabras(a),B=quizPalabras(b);if(!A.length||!B.length)return 0;var n=0;A.forEach(function(w){if(B.indexOf(w)>=0)n++});return n/Math.min(A.length,B.length)}
function quizNombreSec(s){var h=s.querySelector('h2');return h?h.textContent.replace(/^\s*\d+\.\s*/,'').trim():''}
function quizArmar(){
  var r=quizAzar('cn-quiz-'+quizFecha()),P=[];
  var SECS=['economia','politica','emprendimiento','tecnologia'].map(function(id){var s=D.getElementById(id);return s?{s:s,n:quizNombreSec(s),notas:[].slice.call(s.querySelectorAll('ul.notas>li>strong'))}:null}).filter(function(x){return x&&x.n&&x.notas.length});
  if(SECS.length>=3){var sx=SECS[Math.floor(r()*SECS.length)],nt=sx.notas[Math.floor(r()*Math.min(5,sx.notas.length))];
    P.push({q:T('¿En qué sección de hoy aparece esta noticia?','In which section of today\'s edition is this story?'),cita:nt.textContent.trim(),ops:quizMezcla(SECS.map(function(x){return x.n}).slice(0,4),r),ok:sx.n,el:nt.parentNode,exp:T('Está en «{s}». Tócala para leerla completa.','It is in «{s}». Tap to read the full story.').replace('{s}',sx.n)})}
  var tres=D.querySelector('section.tres');
  if(tres&&SECS.length){var dest=[].slice.call(tres.querySelectorAll('li>span')).map(function(x){return x.textContent.trim()}).filter(Boolean);
    var otras=[];SECS.forEach(function(x){x.notas.forEach(function(n){var t=n.textContent.trim();if(dest.every(function(d){return quizParecido(d,t)<0.34}))otras.push({t:t,el:n.parentNode})})});
    if(dest.length&&otras.length>=3){var ok=dest[Math.floor(r()*dest.length)],tt=(tres.querySelector('h2')||{}).textContent||'';var mal=quizMezcla(otras,r).slice(0,3);
      P.push({q:T('¿Cuál de estas noticias está en «{t}»?','Which of these stories is in «{t}»?').replace('{t}',tt.trim()),ops:quizMezcla([ok].concat(mal.map(function(x){return x.t})),r),ok:ok,el:tres,largo:1,exp:T('Es una de las destacadas de hoy, al inicio de la edición.','It is one of today\'s highlights, at the top of the edition.')})}}
  var kp=[].slice.call(D.querySelectorAll('#indicadores .kpis .kpi'));
  [[1,T('¿Cuánto vale hoy el dólar observado?','What is today\'s observed dollar rate (CLP)?'),2],[0,T('¿Cuánto vale hoy la UF?','What is today\'s UF value (CLP)?'),2]].forEach(function(c){var k=kp[c[0]];if(!k)return;var v=quizNum((k.querySelector('.kv')||{}).textContent);if(!v)return;
    var f=quizMezcla([0.94,0.965,1.035,1.06],r).slice(0,3),ops=[quizPlata(v,c[2])].concat(f.map(function(x){return quizPlata(Math.round(v*x*100)/100,c[2])}));
    P.push({q:c[1],ops:quizMezcla(ops,r),ok:ops[0],el:k,exp:T('Valor del Banco Central para hoy, en «Indicadores económicos».','Central Bank value for today, in «Economic indicators».')})});
  var ch=D.querySelector('.chips60 a.chip60[href="#clima"] .v60 b');var tmax=ch?parseInt(ch.textContent,10):NaN;
  if(!isNaN(tmax)){var d=quizMezcla([-4,-2,2,3,5],r).slice(0,3),ops=[tmax+'°'].concat(d.map(function(x){return(tmax+x)+'°'}));
    P.push({q:T('¿Qué temperatura máxima se espera hoy en Santiago?','What high temperature is expected in Santiago today?'),ops:quizMezcla(ops,r),ok:ops[0],el:D.getElementById('clima')||ch,exp:T('Lo dice «Hoy en 60 segundos» y el pronóstico de 7 días.','See «Today in 60 seconds» and the 7-day forecast.')})}
  return P.slice(0,5)}
function quizRacha(){try{return JSON.parse(ls('cn-quiz-racha')||'{}')}catch(e){return{}}}
var QCSS='.cn-qz{margin:22px 0;padding:18px 20px;border-radius:18px;background:linear-gradient(135deg,#0B1F3A,#14315A);color:#fff;display:flex;gap:14px;align-items:center;box-shadow:0 8px 22px rgba(11,31,58,.18)}'
+'.cn-qz .qi{flex:0 0 52px;height:52px;border-radius:50%;border:2px solid #C9A14A;display:grid;place-items:center;color:#E2BE6A;font:700 22px/1 Georgia,serif}'
+'.cn-qz .qt{flex:1;min-width:0}.cn-qz .qt b{display:block;font:700 19px/1.2 "Cormorant Garamond",Georgia,serif;color:#E2BE6A}.cn-qz .qt span{display:block;font:500 13.5px/1.35 var(--sans,system-ui);color:#D8DEE8;margin-top:4px}'
+'.cn-qz button{flex:0 0 auto;border:0;border-radius:999px;background:linear-gradient(135deg,#E2BE6A,#C9A14A);color:#0B1F3A;font:800 14.5px/1 var(--sans,system-ui);padding:12px 18px;cursor:pointer}'
// 14-12-2026 (regla 337, Germán: «mantén siempre la estructura original... el texto en 2 filas... solo cambia la frase del botón... el
// botón adicional de racha elimínalo»): sin la píldora de racha en la tarjeta y con el botón del mismo ancho en los dos estados
// («Jugar» y «Ver resultado», que pasa a 2 líneas dentro de la píldora). Así el título y la bajada quedan en 2 líneas en los dos casos.
+'.cn-qz{gap:10px}.cn-qz button{flex:0 0 86px;width:86px;white-space:normal;line-height:1.12;padding:9px 8px;font-size:13.5px;text-align:center}'
+'.cn-qz .rc{display:inline-block;margin-top:6px;font:700 12px/1 var(--sans,system-ui);color:#0B1F3A;background:#E2BE6A;border-radius:999px;padding:4px 8px}'
+'#cnQuiz{position:fixed;inset:0;z-index:2147483000;background:rgba(6,14,28,.62);display:flex;align-items:flex-end;justify-content:center}'
+'#cnQuiz .qp{width:100%;max-width:520px;max-height:92vh;overflow:auto;background:#FAF7F0;color:#0B1F3A;border-radius:22px 22px 0 0;padding:20px 20px 26px;box-shadow:0 -10px 30px rgba(0,0,0,.25)}'
+'@media(min-width:700px){#cnQuiz{align-items:center}#cnQuiz .qp{border-radius:22px}}'
+'#cnQuiz .qh{display:flex;align-items:center;justify-content:space-between;gap:10px}#cnQuiz .qh b{font:700 20px/1.2 "Cormorant Garamond",Georgia,serif;color:#0B1F3A}'
+'#cnQuiz .qx{border:0;background:#EDE6D6;color:#0B1F3A;width:36px;height:36px;border-radius:50%;font:700 16px/1 system-ui;cursor:pointer}'
+'#cnQuiz .qd{display:flex;gap:6px;margin:12px 0 16px}#cnQuiz .qd i{flex:1;height:6px;border-radius:3px;background:#E4DCC8}#cnQuiz .qd i.ok{background:#2E8B57}#cnQuiz .qd i.no{background:#C0392B}#cnQuiz .qd i.ya{background:#C9A14A}'
+'#cnQuiz .qq{font:700 17px/1.35 var(--sans,system-ui);margin:0 0 8px}#cnQuiz .qc{font:600 15px/1.4 Georgia,serif;background:#fff;border-left:4px solid #C9A14A;border-radius:10px;padding:10px 12px;margin:0 0 12px}'
+'#cnQuiz .qo{display:grid;gap:9px}#cnQuiz .qo button{text-align:left;border:1.5px solid #E4DCC8;background:#fff;color:#0B1F3A;border-radius:14px;padding:12px 14px;font:600 15px/1.35 var(--sans,system-ui);cursor:pointer}'
+'#cnQuiz .qo button.l{font-size:14px}#cnQuiz .qo button.ok{border-color:#2E8B57;background:#E8F5EE}#cnQuiz .qo button.no{border-color:#C0392B;background:#FBEAEA}#cnQuiz .qo button:disabled{cursor:default}'
+'#cnQuiz .qe{margin:12px 0 0;font:500 14px/1.45 var(--sans,system-ui);color:#334}#cnQuiz .qe a{color:#9A6F1E;font-weight:700}'
+'#cnQuiz .qs{margin-top:14px;width:100%;border:0;border-radius:999px;background:#0B1F3A;color:#fff;font:800 15px/1 var(--sans,system-ui);padding:14px;cursor:pointer}'
+'#cnQuiz .qf{text-align:center}#cnQuiz .qf .n{font:700 46px/1 "Cormorant Garamond",Georgia,serif;color:#0B1F3A;margin:6px 0}#cnQuiz .qf .e{font-size:26px;letter-spacing:3px;margin:6px 0 10px}#cnQuiz .qf .r{display:inline-block;background:#0B1F3A;color:#E2BE6A;border-radius:999px;padding:6px 12px;font:800 14px/1 var(--sans,system-ui)}'
+'#cnQuiz .qf .sh{margin-top:16px;width:100%;border:0;border-radius:999px;background:linear-gradient(135deg,#E2BE6A,#C9A14A);color:#0B1F3A;font:800 15px/1 var(--sans,system-ui);padding:14px;cursor:pointer}#cnQuiz .qf p{font:500 13.5px/1.45 var(--sans,system-ui);color:#445;margin:12px 0 0}'
// 14-12-2026 (regla 347, Germán 19:20: «el banner del quiz de las 5 preguntas... que el largo y el ancho coincida con los otros banners... el
// tamaño de las letras debe ser consistente»): mismas medidas que el carrusel y la «Placa de honor» (regla 340): 180 px de alto (512 en el
// teléfono), radio 10, título 30 px (26 en tableta y teléfono), bajada 15/14 px en 2 líneas, botón de 16 px y 46 px de alto, ícono de 72 px.
// El botón tiene un ancho fijo, así «Jugar» y «Ver resultado» miden lo mismo (regla 337).
+'.cn-qz{height:180px;box-sizing:border-box;border-radius:10px;margin:26px 0;padding:0 40px;gap:26px;box-shadow:none}'
+'.cn-qz .qi{flex:0 0 72px;width:72px;height:72px;font-size:32px;background:rgba(217,174,82,.12);border-color:#D9AE52}'
+'.cn-qz .qt b{font-family:"CnCorB","Cormorant Garamond",Georgia,serif;font-size:30px;line-height:1.08;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0 0 8px;letter-spacing:.2px}'
+'.cn-qz .qt span{font:500 15px/1.45 Inter,system-ui,sans-serif;color:#D9CFBD;margin:0;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}'
+'.cn-qz button{flex:0 0 190px;width:190px;min-height:46px;padding:0 20px;white-space:nowrap;font:700 16px/1 Inter,system-ui,sans-serif;background:#D9AE52}'
+'@media (min-width:641px) and (max-width:1100px){.cn-qz{gap:18px;padding:0 28px}.cn-qz .qt b{font-size:26px;line-height:1.1}.cn-qz .qt span{font-size:14px}.cn-qz .qi{flex-basis:60px;width:60px;height:60px;font-size:27px}.cn-qz button{flex-basis:160px;width:160px}}'
+'@media (max-width:640px){.cn-qz{height:auto;min-height:512px;flex-direction:column;justify-content:center;text-align:center;gap:16px;padding:34px 26px}.cn-qz .qi{flex:none;width:92px;height:92px;font-size:40px}.cn-qz .qt{flex:none;width:100%}.cn-qz .qt b{font-size:26px;line-height:1.1;white-space:normal;text-wrap:balance}.cn-qz .qt span{font-size:15px;-webkit-line-clamp:unset;display:block}.cn-qz button{flex:none;width:100%;min-height:48px}}'
+'.cn-qz{position:relative}.cn-qz::before,.cn-qz::after{content:"";position:absolute;pointer-events:none;border:1px solid rgba(217,174,82,.62);inset:9px;border-radius:5px}.cn-qz::after{inset:13px;border-color:rgba(217,174,82,.26);border-radius:3px}'   /* regla 349 (Germán 19:46): el mismo marco dorado doble de los banners de las secciones */
+':root[data-theme=dark] .cn-qz{background:#050C16}'   /* regla 348: en modo noche, negro como los otros banners */
+':root[data-theme=dark] #cnQuiz .qp{background:#101B2D;color:#EEF1F6}:root[data-theme=dark] #cnQuiz .qh b,:root[data-theme=dark] #cnQuiz .qf .n{color:#F2E3B8}:root[data-theme=dark] #cnQuiz .qo button,:root[data-theme=dark] #cnQuiz .qc{background:#18253B;color:#EEF1F6;border-color:#2A3A55}:root[data-theme=dark] #cnQuiz .qe,:root[data-theme=dark] #cnQuiz .qf p{color:#C8D0DC}:root[data-theme=dark] #cnQuiz .qo button.ok{background:#173A2A}:root[data-theme=dark] #cnQuiz .qo button.no{background:#3A1A1A}';
function quizAbrir(){
  var P=quizArmar();if(P.length<3)return;var hoy=quizFecha(),hecho=null;try{hecho=JSON.parse(ls('cn-quiz-'+hoy)||'null')}catch(e){}
  var w=D.getElementById('cnQuiz');if(w)w.remove();w=D.createElement('div');w.id='cnQuiz';w.setAttribute('role','dialog');w.setAttribute('aria-modal','true');
  w.innerHTML='<div class="qp"><div class="qh"><b>'+esc(T('Quiz del día','Daily quiz'))+'</b><button type="button" class="qx" aria-label="'+esc(T('Cerrar','Close'))+'">✕</button></div><div class="qd">'+P.map(function(){return'<i></i>'}).join('')+'</div><div class="qb"></div></div>';
  D.body.appendChild(w);var qb=w.querySelector('.qb'),pts=w.querySelectorAll('.qd i'),res=[],k=0;
  function cerrar(){w.remove()}
  w.querySelector('.qx').onclick=cerrar;w.addEventListener('click',function(e){if(e.target===w)cerrar()});
  function fin(){var bien=res.filter(Boolean).length,cuad=res.map(function(x){return x?'🟩':'🟥'}).join('');
    if(!hecho){var rc=quizRacha(),ay=new Date(hoy+'T12:00:00Z');ay.setUTCDate(ay.getUTCDate()-1);var n=rc.ult===ay.toISOString().slice(0,10)?(rc.n||0)+1:(rc.ult===hoy?rc.n||1:1);ls('cn-quiz-racha',JSON.stringify({ult:hoy,n:n}));ls('cn-quiz-'+hoy,JSON.stringify(res));ev('quiz_fin');ev('quiz_'+bien+'_de_'+res.length)}
    var rc2=quizRacha(),txt=T('Quiz Cofrade News','Cofrade News quiz')+' · '+hoy.split('-').reverse().join('-')+'\n'+cuad+' '+bien+'/'+res.length+' · '+T('Racha','Streak')+' '+(rc2.n||1)+' 🔥\n'+T('¿Cuánto sabes de hoy?','How much do you know about today?')+' https://www.cofrad.es/edicion?utm_source=quiz#quiz';
    qb.innerHTML='<div class="qf"><div class="n">'+bien+' / '+res.length+'</div><div class="e">'+cuad+'</div><span class="r">'+esc((rc2.n||1)===1?T('Primer día de tu racha','Day 1 of your streak'):T('Racha: {n} días seguidos','Streak: {n} days in a row').replace('{n}',rc2.n))+' 🔥</span><button type="button" class="sh">'+esc(T('Compartir mi resultado','Share my result'))+'</button><p>'+esc(T('Mañana a las 7:00 hay un quiz nuevo con la edición del día.','Tomorrow at 7:00 there is a new quiz with the day\'s edition.'))+'</p></div>';
    qb.querySelector('.sh').onclick=function(){ev('quiz_compartir');if(navigator.share)navigator.share({text:txt}).catch(function(){});else window.open('https://wa.me/?text='+encodeURIComponent(txt),'_blank','noopener')}}
  if(hecho&&hecho.length){res=hecho;[].forEach.call(pts,function(p,i){p.className=res[i]?'ok':'no'});fin();return}
  ev('quiz_inicio');
  function mostrar(){var p=P[k];pts[k].className='ya';
    qb.innerHTML='<p class="qq">'+esc(p.q)+'</p>'+(p.cita?'<div class="qc">'+esc(p.cita)+'</div>':'')+'<div class="qo">'+p.ops.map(function(o){return'<button type="button"'+(p.largo?' class="l"':'')+'>'+esc(o)+'</button>'}).join('')+'</div><div class="qe" hidden></div>';
    [].forEach.call(qb.querySelectorAll('.qo button'),function(b){b.onclick=function(){var acierto=b.textContent===p.ok;res[k]=acierto;pts[k].className=acierto?'ok':'no';
      [].forEach.call(qb.querySelectorAll('.qo button'),function(x){x.disabled=true;if(x.textContent===p.ok)x.classList.add('ok')});if(!acierto)b.classList.add('no');
      var e=qb.querySelector('.qe');e.hidden=false;e.innerHTML='<b>'+esc(acierto?T('¡Correcto!','Correct!'):T('No era esa.','Not quite.'))+'</b> '+esc(p.exp)+' <a href="#">'+esc(T('Ver en la edición','See it in the edition'))+'</a>';
      e.querySelector('a').onclick=function(ev2){ev2.preventDefault();cerrar();try{p.el.scrollIntoView({behavior:'smooth',block:'center'})}catch(x){}};
      var sig=D.createElement('button');sig.type='button';sig.className='qs';sig.textContent=k<P.length-1?T('Siguiente','Next'):T('Ver mi resultado','See my result');sig.onclick=function(){k++;if(k<P.length)mostrar();else fin()};qb.appendChild(sig)}})}
  mostrar()}
/* 14-12-2026 · Regla 355 (Germán 21:45-21:52, DEMO con ?v=fiesta): el banner del Quiz celebra. Cada vuelta de unos 9 s: suben tres
   fuegos artificiales a la derecha y estallan en chispas doradas y blancas; al apagarse, parte de las chispas se transforma en confeti
   que cae suave y se desvanece, y desde el botón «Jugar» sale una ráfaga de confeti; luego 2 s de calma. El texto queda sobre un velo
   para leerse siempre. Es un lienzo (canvas) con código, no un GIF: casi no pesa, se pausa fuera de la pantalla o con la pestaña oculta,
   y no se mueve si el lector pidió «reducir movimiento». */
var QZ_FIESTA=/[?&]v=fiesta\b/.test(location.search)||true;   /* 14-12-2026 21:56: Germán, «publicar» */
function quizFiesta(ban){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 if(!D.getElementById('cnQzFxCss')){var cs=D.createElement('style');cs.id='cnQzFxCss';cs.textContent='.cn-qz{overflow:hidden}.cn-qz::before,.cn-qz::after{z-index:3}.cn-qz>.qi,.cn-qz>.qt,.cn-qz>button{position:relative;z-index:2}.cn-qz .qt b,.cn-qz .qt span{text-shadow:0 1px 10px rgba(5,12,22,.55)}'
  +'.cn-qz .qfx{position:absolute;inset:0;z-index:0;pointer-events:none}.cn-qz .qvelo{position:absolute;inset:0;z-index:1;pointer-events:none;background:linear-gradient(90deg,rgba(11,31,58,.82) 0%,rgba(11,31,58,.55) 45%,rgba(11,31,58,0) 75%)}'
  +':root[data-theme=dark] .cn-qz .qvelo{background:linear-gradient(90deg,rgba(5,12,22,.85) 0%,rgba(5,12,22,.55) 45%,rgba(5,12,22,0) 75%)}'
  +'@media (max-width:640px){.cn-qz .qvelo{background:radial-gradient(ellipse at center,rgba(11,31,58,.78) 0%,rgba(11,31,58,.45) 55%,rgba(11,31,58,0) 100%)}:root[data-theme=dark] .cn-qz .qvelo{background:radial-gradient(ellipse at center,rgba(5,12,22,.8) 0%,rgba(5,12,22,.45) 55%,rgba(5,12,22,0) 100%)}}';D.head.appendChild(cs)}
 var cv=D.createElement('canvas'),ve=D.createElement('div');cv.className='qfx';ve.className='qvelo';cv.setAttribute('aria-hidden','true');ban.insertBefore(ve,ban.firstChild);ban.insertBefore(cv,ban.firstChild);
 var cx=cv.getContext('2d');if(!cx)return;var W=0,H=0,dpr=Math.min(2,window.devicePixelRatio||1),P=[],plan=[],t0=0,ciclo=-1,fase=0,vivo=true,ult=0,
  OR=['#F2D27A','#E2BE6A','#FFFFFF','#FFF3D1','#C9A14A'],CF=['#E2BE6A','#FFFFFF','#D94B4B','#F2D27A','#7FB3E6'];
 function tam(){var r=ban.getBoundingClientRect();W=r.width;H=r.height;cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);cx.setTransform(dpr,0,0,dpr,0,0)}
 tam();addEventListener('resize',tam);try{new ResizeObserver(tam).observe(ban)}catch(e){}
 try{new IntersectionObserver(function(e){vivo=e[0].isIntersecting},{rootMargin:'120px'}).observe(ban)}catch(e){}
 function chispas(x,y){var n=W<500?56:72,v=W<500?3:3.6;for(var i=0;i<n;i++){var a=Math.PI*2*i/n+Math.random()*.2,s=v*(.55+Math.random()*.5);P.push({x:x,y:y,vx:Math.cos(a)*s,vy:Math.sin(a)*s,v:1,c:OR[i%OR.length],r:2.2+Math.random()*1.4,k:1})}}
 function conf(x,y,vx,vy){P.push({x:x,y:y,vx:vx,vy:vy,v:1,c:CF[Math.floor(Math.random()*5)],w:3.5+Math.random()*3.5,h:5+Math.random()*4,a:Math.random()*6,va:(Math.random()-.5)*.22,k:3})}
 function paso(now){requestAnimationFrame(paso);if(!vivo||D.hidden){t0=0;return}if(!t0)t0=now-(ult||0);var t=(now-t0)/1000;ult=now-t0;
  var c=Math.floor(t/9),f=t-c*9;
  if(c!==ciclo){ciclo=c;fase=0;var mv=W<500,base=mv?[.3,.7,.5]:[.6,.76,.9];base.forEach(function(px,i){plan.push({at:now+i*520,x:W*px+(Math.random()-.5)*30,ty:H*(mv?.12+Math.random()*.2:.26+Math.random()*.2)})})}
  if(fase===0&&f>2.6){fase=1;var b=ban.querySelector('button').getBoundingClientRect(),r=ban.getBoundingClientRect(),bx=b.left-r.left+b.width/2,by=b.top-r.top+4;for(var i=0;i<46;i++){var a=-Math.PI/2+(Math.random()-.5)*1.9,s=2.6+Math.random()*3.6;conf(bx+(Math.random()-.5)*b.width*.6,by,Math.cos(a)*s,Math.sin(a)*s)}}
  plan=plan.filter(function(p){if(now>=p.at){P.push({x:p.x,y:H+4,vx:(Math.random()-.5)*.6,vy:-(H*.018+3.2),ty:p.ty,k:0});return false}return true});
  cx.globalCompositeOperation='source-over';cx.clearRect(0,0,W,H);
  for(var i=P.length-1;i>=0;i--){var p=P[i];
   if(p.k===0){p.x+=p.vx;p.y+=p.vy;p.vy+=.07;cx.globalCompositeOperation='lighter';cx.fillStyle='rgba(255,243,209,.9)';cx.beginPath();cx.arc(p.x,p.y,1.8,0,7);cx.fill();cx.fillStyle='rgba(226,190,106,.35)';cx.fillRect(p.x-.8,p.y,1.6,10);if(p.y<=p.ty||p.vy>=0){P.splice(i,1);chispas(p.x,p.y)}continue}
   if(p.k===1){p.x+=p.vx;p.y+=p.vy;p.vx*=.975;p.vy=p.vy*.975+.035;p.v-=.0095;
    if(p.v<.42&&!p.t){p.t=1;if(Math.random()<.42){P[i]={x:p.x,y:p.y,vx:p.vx*.4,vy:.2+Math.random()*.4,v:1,c:CF[Math.floor(Math.random()*5)],w:3.5+Math.random()*3.5,h:5+Math.random()*4,a:Math.random()*6,va:(Math.random()-.5)*.22,k:3};continue}}
    if(p.v<=0){P.splice(i,1);continue}cx.globalCompositeOperation='lighter';cx.globalAlpha=p.v;cx.fillStyle=p.c;cx.beginPath();cx.arc(p.x,p.y,p.r,0,7);cx.fill();cx.globalAlpha=p.v*.35;cx.beginPath();cx.arc(p.x-p.vx*2,p.y-p.vy*2,p.r*.8,0,7);cx.fill();cx.globalAlpha=1;continue}
   if(p.k===3){p.x+=p.vx+Math.sin(now/600+p.a)*.25;p.y+=p.vy;p.vx*=.985;p.vy=Math.min(p.vy+.045,1.15);p.a+=p.va;if(p.y>H*.72)p.v-=.02;if(p.y>H+12||p.v<=0){P.splice(i,1);continue}
    cx.globalCompositeOperation='source-over';cx.save();cx.translate(p.x,p.y);cx.rotate(p.a);cx.scale(1,Math.abs(Math.cos(p.a*1.7))*.8+.2);cx.globalAlpha=.85*Math.max(0,Math.min(1,p.v));cx.fillStyle=p.c;cx.fillRect(-p.w/2,-p.h/2,p.w,p.h);cx.restore()}}
  cx.globalAlpha=1}
 requestAnimationFrame(paso)}
function quiz(){if(!QUIZ)return;var ses=D.querySelector('section.sesenta');if(!ses||D.querySelector('.cn-qz'))return;if(quizArmar().length<3)return;
  if(!D.getElementById('cnQuizCss')){var c=D.createElement('style');c.id='cnQuizCss';c.textContent=QCSS;D.head.appendChild(c)}
  var rc=quizRacha(),hoy=quizFecha(),jugo=!!ls('cn-quiz-'+hoy),t=D.createElement('div');t.className='cn-qz';
  t.innerHTML='<span class="qi">?</span><div class="qt"><b>'+esc(T('Quiz del día: ¿cuánto sabes de hoy?','Daily quiz: how much do you know about today?'))+'</b><span>'+esc(T('5 preguntas sobre esta edición · 1 minuto','5 questions about this edition · 1 minute'))+'</span>'+'</div><button type="button">'+esc(jugo?T('Ver resultado','See result'):T('Jugar','Play'))+'</button>';
  ses.parentNode.insertBefore(t,ses.nextSibling);t.querySelector('button').onclick=quizAbrir;
  if(QZ_FIESTA)try{quizFiesta(t)}catch(e){}
  var ajq=function(){var b=t.querySelector('.qt b');if(!b)return;b.style.fontSize='';if(innerWidth<=640)return;var f=parseFloat(getComputedStyle(b).fontSize)||30;while(b.scrollWidth>b.clientWidth+1&&f>18){f-=.5;b.style.fontSize=f+'px'}};ajq();addEventListener('resize',ajq);   /* regla 347 */
  if(location.hash==='#quiz')setTimeout(quizAbrir,600)}

function iniciar(){try{invitar()}catch(e){}try{quiz()}catch(e){}}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',iniciar);else iniciar()})();
