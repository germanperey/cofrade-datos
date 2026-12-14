(function(){if(window.__cnResumen)return;window.__cnResumen=1;
/* 12-12-2026 (regla 258, Germán, con capturas): la edición debe verse limpia, sin saturar. Lo extra se abre solo si el lector lo pide.
   1) Cabecera: «Descargar PDF» queda en «↓ PDF» y a su lado un botón del mismo tamaño, con un diario dibujado, que abre la ventana
      «Tu día en 10 segundos» (datos de «Hoy en 60 segundos», las 3 primeras de «Lo que mueve la aguja» y accesos a secciones).
   2) Índice: botón «Resumen» que abre abajo un reproductor SOLO de audio con lo esencial en 3 minutos (/audio/AAAA-MM-DD.mp3);
      se cierra con ✕ y no queda fijo («las noticias que las lean como corresponde»).
   3) («Más secciones» se quitó el 12-12-2026 23:12: las secciones van en su orden de siempre.)
   4) Invitación a suscribirse dentro de Política, antes de «Gobierno por gobierno», como máximo una vez por semana. */
/* 12-12-2026 (regla 259): todos los textos en los 5 idiomas del sitio (ES, EN, PT, FR, DE) */
var D=document,I18={"Escucha las noticias del día en 15 minutos": ["Hear today's news in 15 minutes", "Ouça as notícias do dia em 15 minutos", "Écoutez l’actualité du jour en 15 minutes", "Die Nachrichten des Tages in 15 Minuten hören"], "Radio Cofradía: 10 podcasts diarios donde dos voces conversan, analizan y debaten cada tema. En español e inglés.": ["Radio Cofradía: 10 daily podcasts where two voices talk through, analyse and debate each topic. In Spanish and English.", "Radio Cofradía: 10 podcasts diários em que duas vozes conversam, analisam e debatem cada tema. Em espanhol e inglês.", "Radio Cofradía : 10 podcasts quotidiens où deux voix discutent, analysent et débattent de chaque sujet. En espagnol et en anglais.", "Radio Cofradía: 10 tägliche Podcasts, in denen zwei Stimmen jedes Thema besprechen, analysieren und diskutieren. Auf Spanisch und Englisch."], "Escuchar el Podcast": ["Listen to the Podcast", "Ouvir o Podcast", "Écouter le Podcast", "Podcast anhören"], "Ver la suscripción": ["Show the subscription", "Ver a assinatura", "Voir l’abonnement", "Abo anzeigen"], "Ver el Podcast": ["Show the Podcast", "Ver o Podcast", "Voir le Podcast", "Podcast anzeigen"],"Cerrar el resumen": ["Close the summary", "Fechar o resumo", "Fermer le résumé", "Zusammenfassung schließen"], "Cerrar invitación": ["Close invitation", "Fechar convite", "Fermer l’invitation", "Einladung schließen"], "Cerrar": ["Close", "Fechar", "Fermer", "Schließen"], "Enviando…": ["Sending…", "Enviando…", "Envoi…", "Wird gesendet…"], "Escuchar": ["Play", "Ouvir", "Écouter", "Anhören"], "Ir directo a": ["Jump to", "Ir direto para", "Aller directement à", "Direkt zu"], "Lo esencial del día": ["Today’s essentials", "O essencial do dia", "L’essentiel du jour", "Das Wichtigste des Tages"], "Lo esencial": ["The essentials", "O essencial", "L’essentiel", "Das Wichtigste"], "Pausar": ["Pause", "Pausar", "Pause", "Pause"], "Resumen en audio": ["Audio summary", "Resumo em áudio", "Résumé audio", "Audio-Zusammenfassung"], "Resumen en audio: lo esencial del día": ["Audio summary: today’s essentials", "Resumo em áudio: o essencial do dia", "Résumé audio : l’essentiel du jour", "Audio-Zusammenfassung: das Wichtigste des Tages"], "Resumen": ["Summary", "Resumo", "Résumé", "Zusammenfassung"], "Revisa tu correo: falta algo.": ["Check your email address.", "Confira seu e-mail: falta algo.", "Vérifiez votre adresse e-mail.", "Bitte prüfen Sie Ihre E-Mail-Adresse."], "Sin conexión. Intenta de nuevo.": ["No connection. Try again.", "Sem conexão. Tente de novo.", "Pas de connexion. Réessayez.", "Keine Verbindung. Bitte erneut versuchen."], "Suscribirme": ["Subscribe", "Assinar", "M’abonner", "Abonnieren"], "Suscripción gratuita": ["Free subscription", "Assinatura gratuita", "Abonnement gratuit", "Kostenloses Abo"], "Tu correo": ["Your email", "Seu e-mail", "Votre e-mail", "Ihre E-Mail"], "Tu día en 10 segundos": ["Your day in 10 seconds", "Seu dia em 10 segundos", "Votre journée en 10 secondes", "Ihr Tag in 10 Sekunden"], "Un correo al día, sin costo. Te das de baja cuando quieras.": ["One email a day, free. Unsubscribe anytime.", "Um e-mail por dia, grátis. Cancele quando quiser.", "Un e-mail par jour, gratuit. Désabonnement à tout moment.", "Eine E-Mail pro Tag, kostenlos. Jederzeit abbestellbar."], "Velocidad": ["Speed", "Velocidade", "Vitesse", "Geschwindigkeit"], "tu@correo.cl": ["you@email.com", "voce@email.com", "vous@email.fr", "sie@email.de"], "¿Te sirvió? Recíbelo gratis cada mañana a las 7:00": ["Found it useful? Get it free every morning at 7:00", "Gostou? Receba grátis toda manhã às 7h (hora do Chile)", "Utile ? Recevez-le gratuitement chaque matin à 7 h (heure du Chili)", "Hilfreich? Jeden Morgen um 7 Uhr (chilenische Zeit) kostenlos erhalten"], "El resumen en audio de hoy todavía no está listo. Vuelve en un rato.": ["Today's audio summary is not ready yet. Please check back soon.", "O resumo em áudio de hoje ainda não está pronto. Volte daqui a pouco.", "Le résumé audio du jour n’est pas encore prêt. Revenez un peu plus tard.", "Die heutige Audio-Zusammenfassung ist noch nicht fertig. Bitte schauen Sie später wieder vorbei."], "Economía": ["Economy", "Economia", "Économie", "Wirtschaft"], "Política": ["Politics", "Política", "Politique", "Politik"], "Clima": ["Weather", "Clima", "Météo", "Wetter"], "Mar": ["Sea", "Mar", "Mer", "Meer"], "Deportes": ["Sports", "Esportes", "Sport", "Sport"], "Horóscopo": ["Horoscope", "Horóscopo", "Horoscope", "Horoskop"], "Listo. Te enviamos un correo para confirmar tu suscripción.": ["Done. We sent you an email to confirm your subscription.", "Pronto. Enviamos um e-mail para confirmar sua assinatura.", "C’est fait. Nous vous avons envoyé un e-mail pour confirmer votre abonnement.", "Fertig. Wir haben Ihnen eine E-Mail zur Bestätigung Ihres Abos geschickt."], "Por ahora el resumen de hoy está solo en español.": ["Today's summary is only in Spanish for now.", "Por enquanto o resumo de hoje está só em espanhol.", "Pour l’instant, le résumé du jour n’existe qu’en espagnol.", "Die heutige Zusammenfassung gibt es vorerst nur auf Spanisch."]},LG=function(){var l=(D.documentElement.lang||'es').slice(0,2).toLowerCase();return['en','pt','fr','de'].indexOf(l)>=0?l:'es'},EN=function(){return LG()==='en'},T=function(a,b){var l=LG();if(l==='es')return a;var x=I18[a];return x?x[['en','pt','fr','de'].indexOf(l)]:b};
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
+'.cn-inv+section.sec{border-top:0!important;padding-top:0}'/* 13-12-2026 00:29 (Germán, con captura): sin la línea entre el banner y «6. Efemérides del día» */
+'.cn-inv .x{position:absolute;top:8px;right:10px;background:none;border:0;color:#D9CFBD;font-size:20px;cursor:pointer;width:36px;height:36px}.cn-inv .n{flex-basis:100%;font-size:13.5px;color:#F3EBDD}'
+'@media (prefers-reduced-motion:reduce){.cn-dia,.cn-dia-fondo,.cn-res{animation:none}}';
D.head.appendChild(css);
function fechaEd(){var m=location.pathname.match(/(\d{4}-\d{2}-\d{2})/);if(m)return m[1];var c=D.querySelector('link[rel=canonical]');m=c&&String(c.href).match(/(\d{4}-\d{2}-\d{2})/);if(m)return m[1];
 try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date())}catch(e){return''}}
/* ---------- 1) Cabecera: «↓ PDF» y botón «Tu día» del mismo tamaño ---------- */
var ICONO_DIA='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 5.5h12.5v13a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M16.5 9H20v9.5a2 2 0 0 1-2 2" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M7 9h6.5M7 12.5h6.5M7 16h4" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>';
var bp=D.getElementById('btnPdf'),bd=null;
function igualar(){if(!bp||!bd)return;bd.style.width='';var w=bp.getBoundingClientRect().width;if(w>20)bd.style.width=Math.round(w)+'px'}
if(bp){bp.textContent='↓ PDF';bp.setAttribute('translate','no');
 bd=D.createElement('button');bd.type='button';bd.id='btnDia';bd.className=bp.className;bd.setAttribute('translate','no');bd.innerHTML=ICONO_DIA;
 var et=function(){var t=T('Tu día en 10 segundos','Your day in 10 seconds');bd.setAttribute('aria-label',t);bd.title=t};et();
 bp.parentNode.insertBefore(bd,bp.nextSibling);bd.addEventListener('click',abrirDia);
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
var res=null,au=null,VEL=[1,1.25,1.5],vi=0;
function mmss(s){s=Math.max(0,Math.floor(s||0));return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
function armarRes(){if(res)return;res=D.createElement('div');res.className='cn-res';res.hidden=true;res.setAttribute('translate','no');res.setAttribute('role','region');
 res.innerHTML='<div class="cn-res-fila"><button type="button" class="cn-res-play"></button><div class="cn-res-info"><div class="cn-res-tit"></div><div class="cn-res-t"></div><div class="cn-res-barra"><i></i></div></div><button type="button" class="cn-res-b cn-res-v">1×</button><button type="button" class="cn-res-b cn-res-x">✕</button></div><audio preload="none"></audio>';
 D.body.appendChild(res);au=res.querySelector('audio');var srcDe=function(l){return'/audio/'+fechaEd()+(l&&l!=='es'?'-'+l:'')+'.mp3'};au.src=srcDe(LG());au.__l=LG();
 var play=res.querySelector('.cn-res-play'),txt=res.querySelector('.cn-res-t'),barra=res.querySelector('.cn-res-barra i');
 function pinta(){var on=!au.paused&&!au.ended;play.textContent=on?'❚❚':'▶';play.setAttribute('aria-label',on?T('Pausar','Pause'):T('Escuchar','Play'));
  res.setAttribute('aria-label',T('Resumen en audio','Audio summary'));res.querySelector('.cn-res-tit').textContent=T('Lo esencial del día','Today’s essentials');
  res.querySelector('.cn-res-v').setAttribute('aria-label',T('Velocidad','Speed'));res.querySelector('.cn-res-x').setAttribute('aria-label',T('Cerrar el resumen','Close the summary'));
  if(!res.__error)txt.textContent=mmss(au.currentTime)+(au.duration?' / '+mmss(au.duration):'')+(au.__nota&&LG()!=='es'?' · '+T('Por ahora el resumen de hoy está solo en español.','Today\'s summary is only in Spanish for now.'):'');barra.style.width=(au.duration?Math.min(100,au.currentTime/au.duration*100):0)+'%'}
 au.addEventListener('timeupdate',pinta);au.addEventListener('play',pinta);au.addEventListener('pause',pinta);au.addEventListener('loadedmetadata',pinta);au.addEventListener('ended',function(){pinta();ev('resumen_fin')});
 au.addEventListener('error',function(){if(au.__l!=='es'){var era=!au.paused||res.__quiere;au.__l='es';au.__nota=1;au.src=srcDe('es');if(era)au.play().catch(function(){});return}res.__error=1;txt.textContent=T('El resumen en audio de hoy todavía no está listo. Vuelve en un rato.',"Today's audio summary is not ready yet. Please check back soon.");pinta()});
 play.addEventListener('click',function(){if(au.paused){parar();au.play().catch(function(){})}else au.pause()});
 res.querySelector('.cn-res-v').addEventListener('click',function(){vi=(vi+1)%VEL.length;au.playbackRate=VEL[vi];this.textContent=String(VEL[vi]).replace('.',',')+'×'});
 res.querySelector('.cn-res-x').addEventListener('click',function(){au.pause();res.hidden=true});
 res.querySelector('.cn-res-barra').addEventListener('click',function(e){var r=this.getBoundingClientRect();if(au.duration)au.currentTime=(e.clientX-r.left)/r.width*au.duration});
 try{new MutationObserver(function(){if(au.paused&&au.__l!==LG()){au.__l=LG();au.__nota=0;res.__error=0;au.src=srcDe(LG())}pinta()}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}pinta()}
function parar(){try{if(window.speechSynthesis)speechSynthesis.cancel();[].forEach.call(D.querySelectorAll('audio'),function(a){if(a!==au&&!a.paused)a.pause()})}catch(e){}}
function abrirRes(){armarRes();ev('resumen_abrir');var m=D.getElementById('cnMenu');if(m){var x=[].filter.call(m.querySelectorAll('button'),function(b){return/Cerrar|Close|Fermer|Schlie|Fechar/i.test(b.getAttribute('aria-label')||'')})[0];if(x)x.click()}
 res.hidden=false;res.__quiere=1;if(au.paused&&au.__l!==LG()&&!au.__nota){au.__l=LG();au.src=srcDe(LG())}parar();au.play().then(function(){ev('resumen_play')}).catch(function(){})}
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
var POD_CAR=/[?&]v=podcast\b/.test(location.search)||false;
var POD_MIC='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6"/></svg>';
if(POD_CAR){var cssP=D.createElement('style');cssP.textContent='.cn-inv.car{display:grid;padding:0;overflow:hidden}'
+'.cn-inv.car>.sl{grid-area:1/1;display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding:18px 20px 36px;opacity:0;visibility:hidden;transition:opacity .6s ease,visibility 0s linear .6s}'
+'.cn-inv.car>.sl.on{opacity:1;visibility:visible;transition:opacity .6s ease}'
+'.cn-inv .pts{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);display:flex;gap:2px}'
+'.cn-inv .pts button{width:30px;height:24px;border:0;padding:0;background:none;cursor:pointer;display:flex;align-items:center;justify-content:center}'
+'.cn-inv .pts button::before{content:"";width:8px;height:8px;border-radius:999px;background:rgba(243,235,221,.4);transition:width .3s,background .3s}'
+'.cn-inv .pts button[aria-current=true]::before{width:22px;background:#D9AE52}'
+'.cn-inv .pic{flex:none;width:60px;height:60px;border-radius:50%;border:2px solid #D9AE52;background:rgba(217,174,82,.12);display:flex;align-items:center;justify-content:center;animation:cnPodLat 2.4s ease-out infinite}'
+'.cn-inv .pic svg{width:28px;height:28px;fill:none;stroke:#D9AE52;stroke-width:1.8;stroke-linecap:round}'
+'@keyframes cnPodLat{0%{box-shadow:0 0 0 0 rgba(217,174,82,.5)}70%{box-shadow:0 0 0 12px rgba(217,174,82,0)}100%{box-shadow:0 0 0 0 rgba(217,174,82,0)}}'
+'.cn-inv .s2 .t{flex:1 1 220px}.cn-inv .pbtn{border:0;border-radius:999px;padding:10px 20px;font:700 15px Inter,system-ui,sans-serif;background:#D9AE52;color:#0B1F3A;cursor:pointer;min-height:44px;display:inline-flex;align-items:center;gap:8px}'
+'.cn-inv .pbtn span{color:#0B1F3A}.cn-inv.car>.sl{align-content:center}.cn-inv .pbtn svg{width:14px;height:14px;fill:currentColor}.cn-inv .eq{display:inline-flex;gap:3px;align-items:flex-end;height:14px;margin-left:2px}.cn-inv .eq i{width:3px;background:#0B1F3A;border-radius:2px;animation:cnPodEq 1s ease-in-out infinite}'
+'.cn-inv .eq i:nth-child(2){animation-delay:.2s}.cn-inv .eq i:nth-child(3){animation-delay:.4s}@keyframes cnPodEq{0%,100%{height:4px}50%{height:14px}}'
+'@media (prefers-reduced-motion:reduce){.cn-inv.car>.sl{transition:none}.cn-inv .pic,.cn-inv .eq i{animation:none}}';D.head.appendChild(cssP)}
function abrirPod(){ev('pod_desde_banner');var fab=D.getElementById('cnFab');if(fab)fab.click();var t=0,iv=setInterval(function(){var b=D.querySelector('.cn-pod-btn'),p=D.getElementById('cnPod');if(b||++t>25){clearInterval(iv);if(b&&(!p||p.hidden))b.click()}},120)}
function carrusel(w){var k=0,sl=w.querySelectorAll('.sl'),pts=w.querySelectorAll('.pts button'),quieto=false;try{quieto=matchMedia('(prefers-reduced-motion: reduce)').matches}catch(e){}
 function ir(n){k=n;for(var i=0;i<sl.length;i++){var on=i===k;sl[i].classList.toggle('on',on);sl[i].setAttribute('aria-hidden',on?'false':'true');try{sl[i].inert=!on}catch(e){}if(pts[i])pts[i].setAttribute('aria-current',on?'true':'false')}}
 function pausa(){var f=w.querySelector('form'),a=D.activeElement;return D.hidden||w.matches(':hover')||!!(f&&(f.contains(a)||(f.email&&f.email.value)))}
 var iv=setInterval(function(){if(!w.isConnected){clearInterval(iv);return}if(quieto||sl.length<2||pausa())return;ir(1-k)},4000);
 [].forEach.call(pts,function(b,i){b.addEventListener('click',function(){ir(i)})});ir(0)}
function invitar(){if(/[?&]utm_source=correo\b/.test(location.search))ls('cn-suscrito','1');var sus=!!ls('cn-suscrito');if(sus&&!POD_CAR)return;var c=+ls('cn-invita-cerrada')||0;if(Date.now()-c<6048e5)return;
 var gob=[].filter.call(D.querySelectorAll('p.gob-sub2'),function(p){return/Gobierno por gobierno|Government by government/i.test(p.textContent)})[0];
 if(gob)banner(gob,'invita',sus);var ef=D.getElementById('efemerides');if(ef)banner(ef,'invita-efem',sus)}
function todos(){return[].slice.call(D.querySelectorAll('.cn-inv'))}
function banner(ancla,origen,sus){
 var w=D.createElement('div');w.className=POD_CAR?'cn-inv car':'cn-inv';w.setAttribute('role','region');w.setAttribute('data-origen',origen);
 var CU='<div class="t"><b class="i1"></b><span class="i2"></span></div><form novalidate><input type="email" name="email" autocomplete="email" required><input type="text" name="web" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true"><button type="submit"></button></form>';
 var PO='<div class="sl s2"><span class="pic">'+POD_MIC+'</span><div class="t"><b class="p1"></b><span class="p2"></span></div><button type="button" class="pbtn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12.5-7.5z"/></svg><span></span><span class="eq" aria-hidden="true"><i></i><i></i><i></i></span></button></div>';
 if(!POD_CAR)w.innerHTML=CU+'<button type="button" class="x">✕</button><div class="n" aria-live="polite"></div>';
 else if(sus){w.className='cn-inv car solo';w.innerHTML=PO.replace('sl s2','sl s2 on')+'<button type="button" class="x">✕</button>'}
 else w.innerHTML='<div class="sl s1 on">'+CU+'<div class="n" aria-live="polite"></div></div>'+PO+'<button type="button" class="x">✕</button><div class="pts"><button type="button"></button><button type="button"></button></div>';
 ancla.parentNode.insertBefore(w,ancla);
 var et=function(){w.setAttribute('aria-label',T('Suscripción gratuita','Free subscription'));w.querySelector('.i1').textContent=T('¿Te sirvió? Recíbelo gratis cada mañana a las 7:00','Found it useful? Get it free every morning at 7:00');
  w.querySelector('.i2').textContent=T('Un correo al día, sin costo. Te das de baja cuando quieras.','One email a day, free. Unsubscribe anytime.');var i=w.querySelector('input[type=email]');if(i){i.placeholder=T('tu@correo.cl','you@email.com');i.setAttribute('aria-label',T('Tu correo','Your email'))}
  var sb=w.querySelector('button[type=submit]');if(sb)sb.textContent=T('Suscribirme','Subscribe');if(POD_CAR){var q=function(c){return w.querySelector(c)};if(q('.p1'))q('.p1').textContent=T('Escucha las noticias del día en 15 minutos',"Hear today's news in 15 minutes");if(q('.p2'))q('.p2').textContent=T('Radio Cofradía: 10 podcasts diarios donde dos voces conversan, analizan y debaten cada tema. En español e inglés.','Radio Cofradía: 10 daily podcasts where two voices talk through, analyse and debate each topic. In Spanish and English.');if(q('.pbtn span'))q('.pbtn span').textContent=T('Escuchar el Podcast','Listen to the Podcast');var pp=w.querySelectorAll('.pts button');if(pp[0]){pp[0].setAttribute('aria-label',T('Ver la suscripción','Show the subscription'));pp[1].setAttribute('aria-label',T('Ver el Podcast','Show the Podcast'))}}w.querySelector('.x').setAttribute('aria-label',T('Cerrar invitación','Close invitation'))};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 try{var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){ev(origen==='invita'?'invita_vista':'invita_vista_efem');io.disconnect()}},{threshold:.6});io.observe(w)}catch(e){}
 w.querySelector('.x').addEventListener('click',function(){ls('cn-invita-cerrada',String(Date.now()));ev('invita_cerrar');todos().forEach(function(x){x.remove()})});
 if(POD_CAR){var pb=w.querySelector('.pbtn');if(pb)pb.addEventListener('click',abrirPod);carrusel(w)}
 var f=w.querySelector('form'),n=w.querySelector('.n');if(!f)return;var b=f.querySelector('button');
 f.addEventListener('submit',function(e){e.preventDefault();var em=f.email.value.trim();if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)){n.textContent=T('Revisa tu correo: falta algo.','Check your email address.');f.email.focus();return}
  b.disabled=true;n.textContent=T('Enviando…','Sending…');
  fetch('/suscribir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:em,web:f.web.value,origen:origen,idioma:LG()})}).then(function(r){return r.json()}).then(function(j){n.textContent=j.mensaje||'';if(j.ok){ls('cn-suscrito','1');ev(origen==='invita'?'invita_si':'invita_si_efem');ev('suscripcion_correo');f.remove();todos().forEach(function(x){if(x!==w)x.remove()})}})
  .catch(function(){n.textContent=T('Sin conexión. Intenta de nuevo.','No connection. Try again.')}).finally(function(){b.disabled=false})})}
function iniciar(){try{invitar()}catch(e){}}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',iniciar);else iniciar()})();
