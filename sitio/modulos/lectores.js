// 26-11-2026 · Casillero «Recíbelo a las 7:00» en el primer pantallazo de la portada. Germán, con una revisión externa: «Captura de
// correo y WhatsApp/Telegram en el primer pantallazo: este es el cuello de botella más caro que tienes hoy... en la portada no hay
// ningún casillero para suscribirse». Eligió correo con Kit + Telegram (gratis).
// Flujo: el lector deja su correo → le llega un correo de confirmación desde hola@cofrad.es (Resend, el mismo del Buzón) → al tocar el
// enlace queda confirmado en D1 (tabla lectores) y se da de alta en Kit con la etiqueta «cofrade-news» (secreto KIT_API_KEY). El envío
// diario de las 7:00 lo hace GitHub (herramientas/envio_manana.py) solo a esa etiqueta; cada correo trae su enlace para darse de baja.
// Doble confirmación: nadie queda suscrito con un correo ajeno (Ley 19.628 y 21.719). Se guarda solo el correo y las fechas: ni IP ni
// nombre. Si falta KIT_API_KEY, el lector queda confirmado en D1 con kit = «pendiente» y se sube solo apenas exista la llave.
// Telegram: el botón aparece cuando existe la variable TELEGRAM_URL (por ejemplo https://t.me/CofradeNews).
// 01-12-2026 (Germán: «Has llegar nuestro Newsletter a todas las carreras de Periodismo y Leyes, en cada una de las Universidades»): las
// invitaciones a cada Escuela llevan ?utm_source=universidad&utm_campaign=<carrera-universidad>; quien se inscribe desde ese enlace queda
// con origen «u-<carrera-universidad>» (solo el código de la universidad, ningún dato de la persona). 05:20: lo mismo para los departamentos
// de prensa de radios y canales de TV (?utm_source=prensa → origen «p-<medio>»). 12-12-2026 (regla 257): hoteles (?utm_source=hotel → «h-<hotel>»).
// 01-12-2026 (Germán: «comencemos por los puntos 1, 2, 3 y 7»): cada lector verificado tiene su código de referido («codigo», 8 letras y
// números) para el enlace www.cofrad.es/?r=<código> que va en cada correo; «ref_kit» marca que ese código ya está en Kit (campo codigo_ref).
// Quien se inscribe desde ese enlace queda con origen «r-<código>»; desde los grupos de la Cofradía (?utm_source=cofradia), «cofradia».
const LECTORES_TABLA = "CREATE TABLE IF NOT EXISTS lectores (email TEXT PRIMARY KEY, token TEXT NOT NULL, creado TEXT NOT NULL, confirmado TEXT, origen TEXT, kit TEXT, enviado TEXT, codigo TEXT, ref_kit TEXT)";
const LECT_ETIQUETA = "cofrade-news";
const lectEsc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const lectEmailOk = (e) => /^[^\s@<>"']{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$/.test(e) && e.length <= 254;

// 27-11-2026 (Germán: «Verifica que las traducciones a inglés se realicen correctamente!!»): la caja va en los dos idiomas.
const lectBil = (es, en) => `<span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span>`;
function cajaLectores(env) {
  const tg = env && /^https:\/\/t\.me\/[A-Za-z0-9_+]{3,64}$/.test(String(env.TELEGRAM_URL || "")) ? String(env.TELEGRAM_URL) : "";
  return `<form class="cnl" id="cnLect" action="/suscribir" method="post" novalidate>
<label class="cnl-t" for="cnLectEmail" data-no-tr translate="no">${lectBil("Recibe lo que mueve la aguja, cada mañana a las 7:00", "Get what moves the needle, every morning at 7:00")}</label>
<div class="cnl-f"><input id="cnLectEmail" name="cn_email" type="email" inputmode="email" autocomplete="email" required maxlength="254" placeholder="tu@correo.cl" aria-describedby="cnLectNota">
<input type="text" name="cn_web" tabindex="-1" autocomplete="off" aria-hidden="true" class="cnl-h">
<button type="submit" class="btn plata" data-no-tr translate="no">${lectBil("Recíbelo gratis", "Get it free")}</button>${tg ? `<a class="btn claro cnl-tg" href="${lectEsc(tg)}" target="_blank" rel="noopener" data-cn-ev="telegram">Telegram</a>` : ""}</div>
<p class="cnl-n" id="cnLectNota" role="status" aria-live="polite" data-no-tr translate="no">${lectBil("5 titulares y el audio de la edición. Te pedimos confirmar por correo; te das de baja con un clic.", "5 headlines and the edition’s audio. We ask you to confirm by email; unsubscribe with one click.")}</p></form>`;
}
const LECTORES_CSS = `.cnl .cn-en{display:none}html[lang^="en"] .cnl .cn-en{display:inline}html[lang^="en"] .cnl .cn-es{display:none}.cnl{margin:22px 0 4px;max-width:560px}.cnl-t{position:absolute!important;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.cnl-f{display:flex;flex-wrap:wrap;gap:10px}.cnl-f input[type=email]{flex:1 1 220px;min-height:48px;padding:0 16px;border-radius:999px;border:1px solid rgba(201,161,74,.55);
background:rgba(255,255,255,.96);color:#1A1406;font:16px var(--sans)}.cnl-f input[type=email]:focus-visible{outline:3px solid #C9A14A;outline-offset:2px}
.cnl-f .btn{min-height:48px}.cnl-h{position:absolute!important;left:-9999px!important;width:1px;height:1px;opacity:0}
.cnl-n{margin:8px 0 0;font-size:13px;line-height:1.45;color:#D8D2C4}.cnl-n.ok{color:#BFE3B4}.cnl-n.mal{color:#FFB4A8}
@media (max-width:560px){.cnl-f .btn{flex:1 1 100%}}`;
const LECTORES_JS = `<script>(function(){var f=document.getElementById('cnLect');if(!f)return;
/* regla 742 (01-01-2027): pase anti-robots invisible (Turnstile «interaction-only»); solo se muestra si Cloudflare duda */
function pase(cb){var D=document,fin=false,id=null,c=null;var done=function(x){if(fin)return;fin=true;try{if(id!==null)turnstile.remove(id)}catch(e){}if(c)c.remove();cb(x||'')};var go=function(){c=D.createElement('div');c.style.cssText='position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:99999';D.body.appendChild(c);try{id=turnstile.render(c,{sitekey:'0x4AAAAAAGAKCkb75CKKeT2q',appearance:'interaction-only',language:(D.documentElement.lang||'es').slice(0,2),callback:done,'error-callback':function(){done('')},'timeout-callback':function(){done('')}})}catch(e){done('')}setTimeout(function(){done('')},90000)};if(window.turnstile)return go();var sc=D.createElement('script');sc.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';sc.async=true;sc.onload=go;sc.onerror=function(){done('')};D.head.appendChild(sc)}
var n=document.getElementById('cnLectNota'),b=f.querySelector('button[type=submit]');
function ph(){f.cn_email.placeholder=document.documentElement.lang.indexOf('en')===0?'you@email.com':'tu@correo.cl'}ph();try{new MutationObserver(ph).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
var en=function(){return document.documentElement.lang==='en'};var org=function(){try{var q=new URLSearchParams(location.search);var f0=(q.get('utm_source')||'').toLowerCase();if(f0==='universidad'||f0==='prensa'||f0==='hotel'){var c=(q.get('utm_campaign')||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,18);if(c)return (f0==='prensa'?'p-':f0==='hotel'?'h-':'u-')+c}var r=(q.get('r')||'').toLowerCase();if(/^[a-z0-9]{6,10}$/.test(r)){try{localStorage.setItem('cn-ref',r+'|'+Date.now())}catch(_){}return 'r-'+r}if(f0==='cofradia')return 'cofradia';var g=(localStorage.getItem('cn-ref')||'').split('|');if(/^[a-z0-9]{6,10}$/.test(g[0])&&Date.now()-Number(g[1])<2592e6)return 'r-'+g[0]}catch(e){}return 'portada'};
f.addEventListener('submit',function(e){e.preventDefault();var em=f.cn_email.value.trim();
if(!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/.test(em)){n.className='cnl-n mal';n.textContent=en()?'Check your email address.':'Revisa tu correo: falta algo.';f.cn_email.focus();return}
b.disabled=true;n.className='cnl-n';n.textContent=en()?'Sending…':'Enviando…';
pase(function(ts){fetch('/suscribir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:em,web:f.cn_web.value,ts:ts,origen:org(),idioma:(document.documentElement.lang||'es').slice(0,2)})})
.then(function(r){return r.json()}).then(function(j){n.className='cnl-n '+(j.ok?'ok':'mal');n.textContent=j.mensaje||'';if(j.ok){f.cn_email.value='';try{localStorage.setItem('cn-suscrito','1')}catch(_){}try{window.cnEv&&cnEv('suscripcion_correo')}catch(_){}}})
.catch(function(){n.className='cnl-n mal';n.textContent=en()?'No connection. Try again.':'Sin conexión. Intenta de nuevo.'}).finally(function(){b.disabled=false})})})})()</script>`;

let _lectCols = false;
// 12-12-2026 (regla 260, Germán: «Deja en los 5 idiomas el banner para el correo que confirma la suscripción»). El formulario manda el
// idioma que eligió el lector (es, en, pt, fr, de); se guarda en lectores.idioma y con él salen la respuesta, el correo de confirmación,
// el recordatorio y la página «Valida tu correo». Textos escritos a mano (no traducción automática).
const LECT_TX = {"es": {"robot": "No pudimos confirmar que eres una persona. Intenta de nuevo.", "noDisp": "La suscripción no está disponible en este momento.", "trampa": "Listo. Revisa tu correo para confirmar.", "revisa": "Revisa tu correo: falta algo.", "demasiados": "Demasiados intentos. Prueba en un minuto.", "ya": "¡Listo! Si el correo no estaba confirmado, te llega un mensaje para confirmar.", "yaEnv": "Ya te enviamos el correo de confirmación. Revisa también Spam o Promociones.", "tope": "Hoy llegamos al tope de inscripciones. Intenta mañana, por favor.", "noPud": "No pudimos enviar el correo de confirmación. Intenta más tarde.", "listo": "¡Listo! Te enviamos un correo para confirmar. Revisa también Spam o Promociones.", "asunto": "Confirma tu suscripción a Cofrade News", "h2": "Confirma tu suscripción", "hola": "Hola:", "cuerpo": "Para recibir Cofrade News cada mañana a las 7:00 (hora de Chile), con lo que mueve la aguja y el audio de la edición, toca el botón y luego «Validar mi correo»:", "boton": "Validar mi correo", "nofui": "Si no fuiste tú, ignora este correo y no recibirás nada.", "recAsunto": "Recordatorio: confirma tu suscripción a Cofrade News", "recH2": "Falta un paso para recibir Cofrade News", "recCuerpo": "Hace unos días pediste recibir Cofrade News cada mañana a las 7:00 (hora de Chile), con lo que mueve la aguja y el audio de la edición, pero tu correo aún no está confirmado.", "recUnico": "Es el único recordatorio: si no fuiste tú o ya no te interesa, ignora este mensaje y no volveremos a escribirte.", "kicker": "Suscripción", "invT": "El enlace no es válido", "invTxt": "Vuelve a la portada y deja tu correo otra vez.", "valT": "Valida tu correo", "valTxt": "Un último paso: toca el botón para confirmar que este correo es tuyo y empezar a recibir Cofrade News cada mañana a las 7:00 (hora de Chile).", "okT": "¡Correo verificado!", "yaT": "Tu correo ya está verificado", "okTxt": "Desde mañana te llega Cofrade News a las 7:00 (hora de Chile): lo que mueve la aguja y el audio de la edición. Cada correo trae su enlace para darte de baja.", "leer": "Leer la edición de hoy"}, "en": {"robot": "We could not confirm you are a person. Please try again.", "noDisp": "Subscription is not available right now.", "trampa": "Done. Check your inbox to confirm.", "revisa": "Check your email address.", "demasiados": "Too many attempts. Try again in a minute.", "ya": "Done! If the address wasn't confirmed yet, you'll get a message to confirm.", "yaEnv": "We already sent the confirmation email. Check Spam or Promotions too.", "tope": "We reached today's sign-up limit. Please try tomorrow.", "noPud": "We couldn't send the confirmation email. Try later.", "listo": "Done! We sent you an email to confirm. Check Spam or Promotions too.", "asunto": "Confirm your Cofrade News subscription", "h2": "Confirm your subscription", "hola": "Hello,", "cuerpo": "To get Cofrade News every morning at 7:00 (Chile time), with what moves the needle and the audio of the edition, tap the button and then «Verify my email»:", "boton": "Verify my email", "nofui": "If this wasn't you, ignore this email and you won't receive anything.", "recAsunto": "Reminder: confirm your Cofrade News subscription", "recH2": "One step left to get Cofrade News", "recCuerpo": "A few days ago you asked to receive Cofrade News every morning at 7:00 (Chile time), with what moves the needle and the audio of the edition, but your email is not confirmed yet.", "recUnico": "This is the only reminder: if it wasn't you or you're no longer interested, ignore this message and we won't write again.", "kicker": "Subscription", "invT": "This link is not valid", "invTxt": "Go back to the home page and leave your email again.", "valT": "Verify your email", "valTxt": "One last step: tap the button to confirm this email is yours and start receiving Cofrade News every morning at 7:00 (Chile time).", "okT": "Email verified!", "yaT": "Your email is already verified", "okTxt": "From tomorrow you'll get Cofrade News at 7:00 (Chile time): what moves the needle and the audio of the edition. Every email includes a link to unsubscribe.", "leer": "Read today's edition"}, "pt": {"robot": "Não conseguimos confirmar que você é uma pessoa. Tente de novo.", "noDisp": "A assinatura não está disponível no momento.", "trampa": "Pronto. Confira seu e-mail para confirmar.", "revisa": "Confira seu e-mail: falta algo.", "demasiados": "Muitas tentativas. Tente de novo em um minuto.", "ya": "Pronto! Se o e-mail ainda não estava confirmado, você receberá uma mensagem para confirmar.", "yaEnv": "Já enviamos o e-mail de confirmação. Confira também Spam ou Promoções.", "tope": "Hoje atingimos o limite de inscrições. Tente amanhã, por favor.", "noPud": "Não conseguimos enviar o e-mail de confirmação. Tente mais tarde.", "listo": "Pronto! Enviamos um e-mail para você confirmar. Confira também Spam ou Promoções.", "asunto": "Confirme sua assinatura do Cofrade News", "h2": "Confirme sua assinatura", "hola": "Olá,", "cuerpo": "Para receber o Cofrade News todas as manhãs às 7h (hora do Chile), com o que move o ponteiro e o áudio da edição, toque no botão e depois em «Validar meu e-mail»:", "boton": "Validar meu e-mail", "nofui": "Se não foi você, ignore este e-mail e não receberá nada.", "recAsunto": "Lembrete: confirme sua assinatura do Cofrade News", "recH2": "Falta um passo para receber o Cofrade News", "recCuerpo": "Há alguns dias você pediu para receber o Cofrade News todas as manhãs às 7h (hora do Chile), com o que move o ponteiro e o áudio da edição, mas seu e-mail ainda não foi confirmado.", "recUnico": "Este é o único lembrete: se não foi você ou não tem mais interesse, ignore esta mensagem e não voltaremos a escrever.", "kicker": "Assinatura", "invT": "O link não é válido", "invTxt": "Volte à página inicial e deixe seu e-mail novamente.", "valT": "Valide seu e-mail", "valTxt": "Último passo: toque no botão para confirmar que este e-mail é seu e começar a receber o Cofrade News todas as manhãs às 7h (hora do Chile).", "okT": "E-mail verificado!", "yaT": "Seu e-mail já está verificado", "okTxt": "A partir de amanhã você recebe o Cofrade News às 7h (hora do Chile): o que move o ponteiro e o áudio da edição. Cada e-mail traz um link para cancelar.", "leer": "Ler a edição de hoje"}, "fr": {"robot": "Nous n’avons pas pu confirmer que vous êtes une personne. Réessayez.", "noDisp": "L’abonnement n’est pas disponible pour le moment.", "trampa": "C’est fait. Consultez votre boîte mail pour confirmer.", "revisa": "Vérifiez votre adresse e-mail.", "demasiados": "Trop de tentatives. Réessayez dans une minute.", "ya": "C’est fait ! Si l’adresse n’était pas encore confirmée, vous recevrez un message pour la confirmer.", "yaEnv": "Nous avons déjà envoyé l’e-mail de confirmation. Vérifiez aussi les dossiers Spam ou Promotions.", "tope": "Nous avons atteint la limite d’inscriptions du jour. Réessayez demain, s’il vous plaît.", "noPud": "Nous n’avons pas pu envoyer l’e-mail de confirmation. Réessayez plus tard.", "listo": "C’est fait ! Nous vous avons envoyé un e-mail de confirmation. Vérifiez aussi les dossiers Spam ou Promotions.", "asunto": "Confirmez votre abonnement à Cofrade News", "h2": "Confirmez votre abonnement", "hola": "Bonjour,", "cuerpo": "Pour recevoir Cofrade News chaque matin à 7 h (heure du Chili), avec ce qui fait bouger les choses et l’audio de l’édition, touchez le bouton puis « Valider mon e-mail » :", "boton": "Valider mon e-mail", "nofui": "Si ce n’était pas vous, ignorez cet e-mail : vous ne recevrez rien.", "recAsunto": "Rappel : confirmez votre abonnement à Cofrade News", "recH2": "Plus qu’une étape pour recevoir Cofrade News", "recCuerpo": "Il y a quelques jours, vous avez demandé à recevoir Cofrade News chaque matin à 7 h (heure du Chili), avec ce qui fait bouger les choses et l’audio de l’édition, mais votre e-mail n’est pas encore confirmé.", "recUnico": "C’est le seul rappel : si ce n’était pas vous ou si cela ne vous intéresse plus, ignorez ce message et nous ne vous écrirons plus.", "kicker": "Abonnement", "invT": "Ce lien n’est pas valide", "invTxt": "Revenez à la page d’accueil et laissez à nouveau votre e-mail.", "valT": "Validez votre e-mail", "valTxt": "Dernière étape : touchez le bouton pour confirmer que cet e-mail est le vôtre et commencer à recevoir Cofrade News chaque matin à 7 h (heure du Chili).", "okT": "E-mail vérifié !", "yaT": "Votre e-mail est déjà vérifié", "okTxt": "Dès demain, vous recevrez Cofrade News à 7 h (heure du Chili) : ce qui fait bouger les choses et l’audio de l’édition. Chaque e-mail contient un lien de désabonnement.", "leer": "Lire l’édition du jour"}, "de": {"robot": "Wir konnten nicht bestätigen, dass du ein Mensch bist. Bitte versuche es erneut.", "noDisp": "Das Abo ist im Moment nicht verfügbar.", "trampa": "Fertig. Bitte prüfen Sie Ihr Postfach, um zu bestätigen.", "revisa": "Bitte prüfen Sie Ihre E-Mail-Adresse.", "demasiados": "Zu viele Versuche. Bitte in einer Minute erneut versuchen.", "ya": "Fertig! Falls die Adresse noch nicht bestätigt war, erhalten Sie eine Nachricht zur Bestätigung.", "yaEnv": "Wir haben die Bestätigungs-E-Mail bereits gesendet. Bitte prüfen Sie auch Spam oder Werbung.", "tope": "Das heutige Anmeldelimit ist erreicht. Bitte versuchen Sie es morgen wieder.", "noPud": "Wir konnten die Bestätigungs-E-Mail nicht senden. Bitte später erneut versuchen.", "listo": "Fertig! Wir haben Ihnen eine E-Mail zur Bestätigung geschickt. Bitte prüfen Sie auch Spam oder Werbung.", "asunto": "Bestätigen Sie Ihr Cofrade-News-Abo", "h2": "Bestätigen Sie Ihr Abo", "hola": "Hallo,", "cuerpo": "Um Cofrade News jeden Morgen um 7 Uhr (chilenische Zeit) zu erhalten, mit dem Wichtigsten des Tages und dem Audio der Ausgabe, tippen Sie auf die Schaltfläche und dann auf «Meine E-Mail bestätigen»:", "boton": "Meine E-Mail bestätigen", "nofui": "Falls Sie das nicht waren, ignorieren Sie diese E-Mail. Sie erhalten dann nichts.", "recAsunto": "Erinnerung: Bestätigen Sie Ihr Cofrade-News-Abo", "recH2": "Nur noch ein Schritt bis zu Cofrade News", "recCuerpo": "Vor einigen Tagen haben Sie Cofrade News jeden Morgen um 7 Uhr (chilenische Zeit) angefordert, mit dem Wichtigsten des Tages und dem Audio der Ausgabe, aber Ihre E-Mail ist noch nicht bestätigt.", "recUnico": "Dies ist die einzige Erinnerung: Falls Sie das nicht waren oder kein Interesse mehr haben, ignorieren Sie diese Nachricht. Wir schreiben Ihnen nicht erneut.", "kicker": "Abo", "invT": "Der Link ist ungültig", "invTxt": "Gehen Sie zur Startseite zurück und tragen Sie Ihre E-Mail erneut ein.", "valT": "Bestätigen Sie Ihre E-Mail", "valTxt": "Ein letzter Schritt: Tippen Sie auf die Schaltfläche, um zu bestätigen, dass diese E-Mail Ihnen gehört, und erhalten Sie Cofrade News jeden Morgen um 7 Uhr (chilenische Zeit).", "okT": "E-Mail bestätigt!", "yaT": "Ihre E-Mail ist bereits bestätigt", "okTxt": "Ab morgen erhalten Sie Cofrade News um 7 Uhr (chilenische Zeit): das Wichtigste des Tages und das Audio der Ausgabe. Jede E-Mail enthält einen Link zum Abbestellen.", "leer": "Die heutige Ausgabe lesen"}};
const lectIdioma = (x) => (["es", "en", "pt", "fr", "de"].includes(String(x || "").slice(0, 2).toLowerCase()) ? String(x).slice(0, 2).toLowerCase() : "es");
const lectT = (l, k) => (LECT_TX[l] && LECT_TX[l][k]) || LECT_TX.es[k];
function lectCorreo(l, enlace, rec) {
  const t = (k) => lectT(l, k), h2 = rec ? t("recH2") : t("h2"), fin = rec ? t("recUnico") : t("nofui");
  const cuerpo = rec ? t("recCuerpo") : t("cuerpo");
  return { subject: rec ? t("recAsunto") : t("asunto"),
    text: `${t("hola")}\n\n${cuerpo}\n${enlace}\n\n${fin}\n\nCofrade News · www.cofrad.es`,
    html: `<div lang="${l}" style="font-family:Arial,sans-serif;max-width:520px;color:#1A1406"><h2 style="margin:0 0 12px">${lectEsc(h2)}</h2><p>${lectEsc(cuerpo)}</p><p><a href="${enlace}" style="display:inline-block;background:#C9A14A;color:#1A1406;padding:12px 18px;border-radius:999px;text-decoration:none;font-weight:600">${lectEsc(t("boton"))}</a></p><p style="color:#666;font-size:13px">${lectEsc(fin)}</p></div>` };
}
async function lectTabla(env) {
  await env.DB.prepare(LECTORES_TABLA).run();
  if (_lectCols) return;
  for (const c of ["codigo TEXT", "ref_kit TEXT", "recordado TEXT", "idioma TEXT"]) await env.DB.prepare("ALTER TABLE lectores ADD COLUMN " + c).run().catch(() => null);   // ya existe: nada
  _lectCols = true;
}
function lectCodigo() { const a = new Uint8Array(8), L = "abcdefghjkmnpqrstuvwxyz23456789"; crypto.getRandomValues(a); return [...a].map((x) => L[x % L.length]).join(""); }
function lectToken() { const a = new Uint8Array(24); crypto.getRandomValues(a); return [...a].map((x) => x.toString(16).padStart(2, "0")).join(""); }

async function suscribirLector(req, env, ctx) {
  let d = {}, l = "es";
  const R = (ok, k, st = 200) => jsonR({ ok, mensaje: lectT(l, k), en: lectT("en", k), l }, st);
  if (!env.DB) return R(false, "noDisp", 503);
  try { d = req.headers.get("Content-Type")?.includes("json") ? await req.json() : Object.fromEntries(await req.formData()); } catch { d = {}; }
  l = lectIdioma(d.idioma);
  if (d.web || d.cn_web) return R(true, "trampa");   // trampa para robots
  const email = String(d.email || d.cn_email || "").trim().toLowerCase();
  if (!lectEmailOk(email)) return R(false, "revisa", 400);
  const ip = req.headers.get("CF-Connecting-IP") || "x";
  if (!(await bajoLimite(env, "lect:" + ip)) || !(await bajoLimite(env, "lect:" + email))) return R(false, "demasiados", 429);
  // regla 742 (01-01-2027): desde el 30-12 llegaron 43 inscripciones sin ninguna verificación, parejas día y noche y con correos de
  // pymes de EE. UU. y celulares de Japón (el ataque «bombardeo de suscripciones», que usa formularios ajenos para llenar la bandeja de
  // una víctima). Con el secreto de Turnstile puesto, sin pase anti-robots válido no sale ningún correo.
  if (env.TURNSTILE_SECRET && !(await turnstileOk(String(d.ts || d["cf-turnstile-response"] || ""), req, env))) return R(false, "robot", 403);
  await lectTabla(env);
  const ya = await env.DB.prepare("SELECT token, confirmado, enviado FROM lectores WHERE email=?").bind(email).first();
  // la misma respuesta para todos: nadie puede averiguar aquí si un correo ajeno está suscrito
  if (ya && ya.confirmado) return R(true, "ya");
  if (ya && ya.enviado && Date.now() - Date.parse(ya.enviado) < 600000) return R(true, "yaEnv");
  const token = (ya && ya.token) || lectToken(), ahora = new Date().toISOString();
  // tope diario de correos de confirmación: Resend gratis da 100 al día y el Buzón también los usa
  const hoy0 = new Date(Date.now() - 86400000).toISOString();
  const n24 = await env.DB.prepare("SELECT COUNT(*) n FROM lectores WHERE enviado > ?").bind(hoy0).first();
  if (n24 && n24.n >= 60) return R(false, "tope", 429);
  await env.DB.prepare("INSERT INTO lectores (email, token, creado, origen, idioma) VALUES (?, ?, ?, ?, ?) ON CONFLICT(email) DO UPDATE SET idioma = excluded.idioma WHERE lectores.confirmado IS NULL")
    .bind(email, token, ahora, (String(d.origen || "portada").toLowerCase().replace(/[^a-z0-9-]/g, "").slice(0, 20) || "portada"), l).run();
  if (!hayCorreo(env)) return R(false, "noPud", 503);
  const enlace = `https://${DOMINIO}/suscribir/confirmar?t=${token}`;
  const ok = await enviarCorreo(env, { to: email, ...lectCorreo(l, enlace, false) }).catch(() => false);
  if (!ok) return R(false, "noPud", 503);
  await env.DB.prepare("UPDATE lectores SET enviado=? WHERE email=?").bind(ahora, email).run();
  if (env.KIT_API_KEY && ctx && ctx.waitUntil) ctx.waitUntil(kitSincronizar(env).catch(() => 0));   // sube a Kit a los confirmados que quedaron pendientes
  return R(true, "listo");
}

async function kitPedir(env, metodo, ruta, cuerpo) {
  const r = await fetch("https://api.kit.com/v4" + ruta, { method: metodo, headers: { "X-Kit-Api-Key": env.KIT_API_KEY, "Content-Type": "application/json", Accept: "application/json" },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined, signal: AbortSignal.timeout(15000) });
  if (!r.ok) throw new Error(`Kit ${ruta} HTTP ${r.status}`);
  return r.status === 204 ? {} : r.json();
}
async function kitEtiqueta(env) {
  const g = await leerConfig(env, "kit_etiqueta");
  if (g) return g;
  const t = ((await kitPedir(env, "GET", "/tags?per_page=1000")).tags || []).find((x) => x.name === LECT_ETIQUETA)
    || (await kitPedir(env, "POST", "/tags", { name: LECT_ETIQUETA })).tag;
  if (!t || !t.id) throw new Error("Kit sin etiqueta");
  await ponerConfig(env, "kit_etiqueta", String(t.id));
  return String(t.id);
}
// Sube a Kit los confirmados que faltan (hasta 20 por vez), cada uno con su código de referido en el campo «codigo_ref». Después completa el
// código de los que ya estaban en Kit (hasta 20 por vez): a esos solo se les actualiza el campo, nunca el estado, para no reactivar a
// alguien que se dio de baja en Kit. Sin KIT_API_KEY no hace nada: quedan «pendiente» en D1 y se suben solos cuando exista la llave.
async function kitCampoRef(env) {
  if (await leerConfig(env, "kit_campo_ref")) return;
  const hay = ((await kitPedir(env, "GET", "/custom_fields?per_page=1000")).custom_fields || []).some((x) => x.key === "codigo_ref");
  if (!hay) await kitPedir(env, "POST", "/custom_fields", { label: "codigo_ref" });
  await ponerConfig(env, "kit_campo_ref", "1");
}
async function lectAsegurarCodigo(env, email) {
  await env.DB.prepare("UPDATE lectores SET codigo=? WHERE email=? AND codigo IS NULL").bind(lectCodigo(), email).run();
  return ((await env.DB.prepare("SELECT codigo FROM lectores WHERE email=?").bind(email).first()) || {}).codigo || "";
}
async function kitSincronizar(env, primero) {
  if (!env.KIT_API_KEY || !env.DB) return 0;
  await lectTabla(env);
  const filas = (await env.DB.prepare("SELECT email FROM lectores WHERE confirmado IS NOT NULL AND (kit IS NULL OR kit <> 'ok') ORDER BY (email = ?) DESC, confirmado LIMIT 20").bind(primero || "").all()).results || [];
  const viejos = (await env.DB.prepare("SELECT email FROM lectores WHERE confirmado IS NOT NULL AND kit = 'ok' AND ref_kit IS NULL ORDER BY confirmado LIMIT 20").all()).results || [];
  if (!filas.length && !viejos.length) return 0;
  await kitCampoRef(env).catch(() => null);
  let n = 0;
  if (filas.length) {
    const tag = await kitEtiqueta(env);
    for (const { email } of filas) {
      try {
        const codigo = await lectAsegurarCodigo(env, email);
        await kitPedir(env, "POST", "/subscribers", { email_address: email, state: "active", fields: { codigo_ref: codigo } });
        await kitPedir(env, "POST", `/tags/${tag}/subscribers`, { email_address: email });
        await env.DB.prepare("UPDATE lectores SET kit='ok', ref_kit='ok' WHERE email=?").bind(email).run(); n++;
      } catch (e) { await env.DB.prepare("UPDATE lectores SET kit=? WHERE email=?").bind(("falla: " + String(e.message || e)).slice(0, 120), email).run(); }
    }
  }
  for (const { email } of viejos) {
    try {
      const codigo = await lectAsegurarCodigo(env, email);
      const sub = ((await kitPedir(env, "GET", "/subscribers?email_address=" + encodeURIComponent(email))).subscribers || [])[0];
      if (sub && sub.id) await kitPedir(env, "PUT", `/subscribers/${sub.id}`, { email_address: email, fields: { codigo_ref: codigo } });
      await env.DB.prepare("UPDATE lectores SET ref_kit=? WHERE email=?").bind(sub && sub.id ? "ok" : "no está en Kit", email).run(); n++;
    } catch (e) { await env.DB.prepare("UPDATE lectores SET ref_kit=? WHERE email=?").bind(null, email).run(); }
  }
  return n;
}

// 27-11-2026 (Germán: «Verificado» = el lector abrió el correo y tocó «Validar»). Los antivirus de correo (Outlook, Gmail
// corporativo, Mimecast) abren solos los enlaces para revisarlos; si el GET confirmara, esos robots marcarían como verificado un
// correo que nadie abrió. Por eso el enlace solo muestra el botón, y lo que verifica es el POST que manda una persona al tocarlo.
async function confirmarLector(req, env, ctx) {
  const post = req.method === "POST";
  let t = new URL(req.url).searchParams.get("t") || "", l = "es";
  if (post) { try { t = String((await req.formData()).get("t") || ""); } catch { t = ""; } }
  const pag = (k, kt, extra) => html(marco({ titulo: lectT(l, k) + " · Cofrade News", descripcion: lectT(l, k), canonica: "/suscribir/confirmar",
    cuerpo: `<section style="border:0" lang="${l}" data-no-tr translate="no"><span class="kicker">${lectEsc(lectT(l, "kicker"))}</span><h1>${lectEsc(lectT(l, k))}</h1><p class="lede">${lectEsc(lectT(l, kt))}</p><div class="acciones">${extra || `<a class="btn oro" href="/edicion${l === "es" ? "" : "?l=" + l}">${lectEsc(lectT(l, "leer"))}</a>`}</div></section>` }), 200,
    { "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer" });
  if (!/^[0-9a-f]{48}$/.test(t) || !env.DB) return pag("invT", "invTxt");
  await lectTabla(env);
  const f = await env.DB.prepare("SELECT email, confirmado, idioma FROM lectores WHERE token=?").bind(t).first();
  if (!f) return pag("invT", "invTxt");
  l = lectIdioma(f.idioma);
  if (!post && !f.confirmado) return pag("valT", "valTxt",
    `<form method="post" action="/suscribir/confirmar" style="margin:0"><input type="hidden" name="t" value="${t}"><button class="btn oro" type="submit">${lectEsc(lectT(l, "boton"))}</button></form>`);
  if (!f.confirmado) await env.DB.prepare("UPDATE lectores SET confirmado=?, kit=COALESCE(kit,'pendiente'), codigo=COALESCE(codigo,?) WHERE email=? AND confirmado IS NULL").bind(new Date().toISOString(), lectCodigo(), f.email).run();
  const tarea = Promise.all([kitSincronizar(env, f.email).catch(() => 0), f.confirmado ? 0 : invitaAlConfirmar(env, f.email)]);   // 10-12-2026: regla 183 (modulos/crecer.js)
  if (ctx && ctx.waitUntil) ctx.waitUntil(tarea); else await tarea;
  return pag(f.confirmado ? "yaT" : "okT", "okTxt");
}
// 11-12-2026 04:37 (regla 200, Germán: «A todos los correos "Sin verificar" si han pasado dos o más días deberás volver a enviar un
// segundo email de verificación para cada remitente»). Una sola vez por persona (columna «recordado»): a quien se inscribió hace 2 días
// o más, no ha tocado «Validar» y no recibió el primer correo en los últimos 2 días, le llega un segundo correo con el mismo enlace de
// siempre. Es el último: si no confirma, no se le vuelve a escribir (buena práctica anti-spam y Ley 21.719). Corre con las visitas (el
// Worker no tiene reloj propio), como mucho una vez por hora, de 9:00 a 20:00 de Chile, y 15 correos por vuelta para no gastar el cupo
// gratis de Resend (100 al día, compartido con las confirmaciones y el Buzón). Un envío fallido queda marcado y no se reintenta.
let LECT_REC_HECHO = "";
async function lectRecordar(env, ctx, ahora = Date.now()) {
  try {
    if (!env.DB || !hayCorreo(env)) return "sin correo";
    const h = horaDeChile(ahora);
    if (h < 9 || h > 20) return "fuera de horario";
    const clave = fechaChile(new Date(ahora)) + "T" + String(h).padStart(2, "0");
    if (LECT_REC_HECHO === clave) return "ya revisado";
    LECT_REC_HECHO = clave;
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('lect_recordatorio', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE config.valor < ?1").bind(clave).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya revisado";
    await lectTabla(env);
    const lim = new Date(ahora - 2 * 86400000).toISOString(), dia = new Date(ahora - 86400000).toISOString();
    const hechos = await env.DB.prepare("SELECT COUNT(*) n FROM lectores WHERE recordado > ?").bind(dia).first();
    const cupo = Math.max(0, Math.min(15, 40 - ((hechos && hechos.n) || 0)));   // como mucho 40 recordatorios en 24 horas
    if (!cupo) return "cupo del día usado";
    const L = (await env.DB.prepare("SELECT email, token, idioma FROM lectores WHERE confirmado IS NULL AND recordado IS NULL AND creado <= ? AND (enviado IS NULL OR enviado <= ?) ORDER BY creado LIMIT ?")
      .bind(lim, lim, cupo).all()).results || [];
    let n = 0;
    for (const x of L) {
      const t = await env.DB.prepare("UPDATE lectores SET recordado = ? WHERE email = ? AND recordado IS NULL AND confirmado IS NULL").bind("enviando:" + new Date().toISOString(), x.email).run();
      if (!t || !t.meta || t.meta.changes !== 1) continue;   // otra visita lo tomó
      const enlace = `https://${DOMINIO}/suscribir/confirmar?t=${x.token}`;
      const ok = await enviarCorreo(env, { to: x.email, ...lectCorreo(lectIdioma(x.idioma), enlace, true) }).catch(() => false);
      await env.DB.prepare("UPDATE lectores SET recordado = ? WHERE email = ?").bind((ok ? "" : "falló:") + new Date().toISOString(), x.email).run();
      if (ok) n++;
    }
    return n;
  } catch { return "error"; }
}

// Para /panel: cuántos lectores hay y cuántos faltan por subir a Kit (sin mostrar correos)
async function resumenLectores(env) {
  try {
    await lectTabla(env);
    const r = await env.DB.prepare("SELECT COUNT(*) total, SUM(confirmado IS NOT NULL) confirmados, SUM(confirmado IS NOT NULL AND kit = 'ok') en_kit FROM lectores").first();
    return { total: r.total || 0, confirmados: r.confirmados || 0, en_kit: r.en_kit || 0, kit_llave: !!env.KIT_API_KEY };
  } catch { return null; }
}

// 27-11-2026 · Germán: «Al Dashboard del Panel de Control de Administración agrega el listado de emails que se han inscrito para recibir
// diariamente un resumen de las Noticias del día, más el audio de 2 a 3 minutos... De manera de saber quiénes y cuántas personas utilizan
// esta funcionalidad». Solo en /panel (con clave de administrador); los correos no salen de ahí salvo en la descarga CSV del mismo panel.
const LECT_HORA = (iso) => { if (!iso) return ""; try { return new Date(iso).toLocaleString("es-CL", { timeZone: "America/Santiago", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false }); } catch { return String(iso).slice(0, 16); } };
function bloqueLectores(filas, hoy) {
  const F = filas || [], conf = F.filter((r) => r.confirmado), pend = F.length - conf.length, kit = conf.filter((r) => r.kit === "ok").length;
  const lim = new Date(Date.parse(hoy + "T12:00:00Z") - 7 * 86400000).toISOString().slice(0, 10), nuevos = conf.filter((r) => String(r.confirmado).slice(0, 10) >= lim).length;
  const k = (t, v, sub) => `<div class="cifra"><small>${esc(t)}</small><b>${v}</b>${sub ? `<br><small>${esc(sub)}</small>` : ""}</div>`;
  const estado = (r) => r.confirmado ? '<span style="display:inline-block;padding:2px 10px;border-radius:999px;background:#1f7a4a1f;color:#1f7a4a;font-weight:700;white-space:nowrap">✓ Verificado</span>' : '<span style="display:inline-block;padding:2px 10px;border-radius:999px;background:#9a7b2e1f;color:#9a7b2e;font-weight:700;white-space:nowrap">Sin verificar</span>'
    + (r.recordado && !String(r.recordado).startsWith("enviando") ? `<br><small style="color:#7a6a45;white-space:nowrap">${String(r.recordado).startsWith("retenido") ? "recordatorio retenido: posible robot" : String(r.recordado).startsWith("falló") ? "recordatorio falló" : "recordatorio " + esc(LECT_HORA(r.recordado).slice(0, 10))}</small>` : "");   // regla 200
  const fila = (r) => `<tr><td>${esc(r.email)}</td><td>${estado(r)}</td><td style="white-space:nowrap">${esc(LECT_HORA(r.creado))}</td><td style="white-space:nowrap">${r.confirmado ? esc(LECT_HORA(r.confirmado)) : ""}</td><td>${esc(r.origen || "portada")}</td><td>${r.kit === "ok" ? "sí" : r.confirmado ? "pendiente" : ""}</td></tr>`;
  return `<section id="lectores"><h3 class="tit-g">Lectores del resumen diario por correo (5 titulares y audio de 2 a 3 minutos)</h3>
<p class="sub">Personas que se inscribieron en la casilla de la portada. «Verificado» significa que la persona abrió el correo que le enviamos y tocó el botón «Validar mi correo»: solo esos correos son reales y solo ellos reciben el resumen de las 7:00; las bajas se registran en Kit (cada correo trae su enlace para darse de baja). Datos personales: no compartir fuera del panel (Ley 21.719).</p>
<div class="cifras">${k("Verificados", conf.length, "tocaron «Validar»: correos reales que reciben el resumen")}${k("Sin verificar", pend, `no han tocado «Validar» (no reciben nada) · ${F.filter((r) => !r.confirmado && r.recordado && !String(r.recordado).startsWith("enviando") && !String(r.recordado).startsWith("falló")).length} ya con recordatorio`)}${k("Nuevos en 7 días", nuevos, "verificados desde el " + lim.split("-").reverse().join("-"))}${k("Sincronizados con Kit", kit + " de " + conf.length, "")}</div>
${F.length ? `<div class="tarjeta ancha"><div class="tabla-scroll" style="max-height:420px;overflow:auto"><table class="tabla"><thead><tr><th>Correo</th><th>Estado</th><th>Inscrito</th><th>Verificado el</th><th>Origen</th><th>En Kit</th></tr></thead><tbody>${F.map(fila).join("")}</tbody></table></div></div>
<p style="margin:12px 0 0"><a class="btn linea" href="/panel/lectores.csv">Descargar la lista (Excel / CSV)</a></p>` : `<p class="sub">Todavía no hay inscritos.</p>`}</section>`;
}
async function lectoresCsv(req, env) {
  if (!(await esAdmin(req, env)) || !env.DB) return new Response("no autorizado", { status: 401 });
  await lectTabla(env);
  const filas = (await env.DB.prepare("SELECT email, creado, confirmado, origen, kit FROM lectores ORDER BY creado DESC").all()).results || [];
  const c = (x) => { let s = String(x === null || x === undefined ? "" : x); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return `"${s.replace(/"/g, '""')}"`; };
  const csv = "\ufeffcorreo;estado;inscrito;verificado_el;origen;en_kit\n" + filas.map((r) => [r.email, r.confirmado ? "Verificado" : "Sin verificar", LECT_HORA(r.creado), r.confirmado ? LECT_HORA(r.confirmado) : "", r.origen || "portada", r.kit === "ok" ? "sí" : ""].map(c).join(";")).join("\n");
  return new Response(csv, { headers: { "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": `attachment; filename="lectores-cofrade-news-${fechaChile()}.csv"`, "Cache-Control": "no-store", "X-Robots-Tag": "noindex", ...SEGURIDAD } });
}
