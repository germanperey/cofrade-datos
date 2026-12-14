(function(){if(window.__cnAlertas)return;window.__cnAlertas=1;
// 10-12-2026 · Regla 181: «Alertas al celular». Botón en la portada (junto a «Instalar») y dentro del Índice de la edición. Abre una hoja con
// los 3 temas; al tocar «Activar» el navegador pide permiso (debe ser con un toque, regla de los navegadores) y se suscribe con la clave
// pública del sitio. Guarda en el aparato solo qué temas eligió (localStorage «cn-alertas»), para mostrar el estado.
var soporta='serviceWorker'in navigator&&'PushManager'in window&&'Notification'in window;
var ios=/iPad|iPhone|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
var instalada=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone===true;
var EN=function(){return(document.documentElement.lang||'').indexOf('en')===0};var T=function(a,b){return EN()?b:a};
var TEMAS=[['edicion','La edición de la mañana (7:00)','The morning edition (7:00)',1],['sismo','Sismos de magnitud 6 o más en Chile','Earthquakes of magnitude 6+ in Chile',1],['aviso','Avisos importantes de Cofrade News','Important Cofrade News notices',0]];
/* 14-12-2026 (regla 322): Germán pidió que el lector elija su comuna. Nuevo tema «Sismos cerca de tu comuna» (magnitud 4,5 o más, a 150 km
   o menos) con la lista de las 346 comunas por región. DEMO con ?v=comuna hasta su «publicar». */
var COMUNAS=__COMUNAS_CLI__,LOCAL_ON=/[?&]v=comuna\b/.test(location.search)||true;   // 14-12-2026 10:19: Germán, «Publicar comuna» (regla 322)
if(LOCAL_ON)TEMAS.push(['local','Sismos cerca de tu comuna (magnitud 4,5 o más, a 150 km o menos)','Earthquakes near your commune (magnitude 4.5+, within 150 km)',0]);
function comunaGuardada(){try{return localStorage.getItem('cn-alertas-comuna')||''}catch(_){return''}}
function guardadas(){try{return JSON.parse(localStorage.getItem('cn-alertas')||'null')}catch(_){return null}}
var css=document.createElement('style');
css.textContent='.cn-al-btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:999px;border:1.5px solid #C9A14A;background:transparent;color:inherit;font:600 15px var(--sans,system-ui,sans-serif);cursor:pointer}'
+'#cnAlertasPortada{flex:1 1 auto}@media (max-width:640px){#cnAlertasPortada{flex:1 1 100%}#cnAlertasPortada .cn-al-btn{width:100%;justify-content:center}}.cn-al-btn[data-on="1"]{background:rgba(201,161,74,.18)}#cnMenu .cn-al-fila{margin:0 0 10px}#cnMenu .cn-al-btn{width:100%;justify-content:center}#cnMenu .cn-al-dial{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px}#cnMenu .cn-al-btn.cn-al-chico{width:auto;min-height:40px;padding:0 14px;font-size:14px;flex:0 0 auto}'
+'.cn-al-dlg{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:flex-end;justify-content:center;background:rgba(5,12,24,.55)}.cn-al-dlg[hidden]{display:none}'
+'.cn-al-h{width:min(520px,100%);max-height:92vh;overflow:auto;background:#FBF8F1;color:#0B1F3A;border-radius:20px 20px 0 0;padding:22px 20px calc(18px + env(safe-area-inset-bottom));box-shadow:0 -10px 40px rgba(0,0,0,.3);font:16px/1.5 var(--sans,system-ui,sans-serif)}'
+'@media (min-width:700px){.cn-al-dlg{align-items:center}.cn-al-h{border-radius:20px}}'
+'.cn-al-h h2{margin:0 0 6px;font:700 21px/1.25 var(--serif,Georgia,serif)}.cn-al-h p{margin:0 0 12px;color:#23395B}.cn-al-h label{display:flex;gap:12px;align-items:flex-start;padding:12px;border:1px solid #DDD3BF;border-radius:12px;margin:0 0 8px;background:#fff;cursor:pointer}'
+'.cn-al-h input[type=checkbox]{width:22px;height:22px;flex:0 0 22px;margin:1px 0 0;accent-color:#B8892B}.cn-al-acc{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 6px}'
+'.cn-al-acc button{min-height:48px;padding:0 20px;border-radius:999px;font:700 15px var(--sans,system-ui,sans-serif);cursor:pointer}.cn-al-si{background:linear-gradient(180deg,#E2BE6A,#C9A14A);color:#1A1406;border:0;flex:1 1 200px}'
+'.cn-al-bus{position:relative;margin:0 0 8px}.cn-al-bus input{width:100%;box-sizing:border-box;min-height:46px;padding:0 14px;border:1.5px solid #C9A14A;border-radius:10px;background:#fff;color:#0B1F3A;font:600 16px var(--sans,system-ui,sans-serif)}.cn-al-bus input:focus{outline:3px solid rgba(201,161,74,.45);outline-offset:1px}.cn-al-bus ul{position:absolute;left:0;right:0;top:calc(100% + 4px);z-index:5;list-style:none;margin:0;padding:4px;background:#fff;border:1px solid #DDD3BF;border-radius:12px;box-shadow:0 12px 28px -12px rgba(11,31,58,.45);max-height:264px;overflow-y:auto}.cn-al-bus li{display:flex;justify-content:space-between;align-items:center;gap:10px;min-height:44px;padding:0 12px;border-radius:8px;cursor:pointer;color:#0B1F3A;font:600 15px var(--sans,system-ui,sans-serif)}.cn-al-bus li small{font-weight:500;font-size:12.5px;color:#6B5E45}.cn-al-bus li:hover,.cn-al-bus li.act{background:rgba(226,190,106,.22)}.cn-al-bus li.nada{cursor:default;color:#6B5E45;font-weight:500}'
+'.cn-al-com{margin:-2px 0 10px;padding:12px;border:1px solid #DDD3BF;border-radius:12px;background:#FFFDF7}.cn-al-com label{display:block;font:700 14px var(--sans,system-ui,sans-serif);color:#23395B;margin:0 0 6px;padding:0;border:0;background:none;cursor:default}.cn-al-com select{width:100%;min-height:46px;border:1.5px solid #C9A14A;border-radius:10px;background:#fff;color:#0B1F3A;font:600 15px var(--sans,system-ui,sans-serif);padding:0 10px}.cn-al-com small{display:block;margin-top:6px;font-size:12.5px;color:#5B6472}'
+'.cn-al-no{background:transparent;border:1.5px solid #B9AE95;color:#23395B}.cn-al-est{min-height:1.5em;font-size:14px;color:#23395B}.cn-al-est.ok{color:#1E7B4F}.cn-al-est.mal{color:#B3261E}.cn-al-leg{font-size:12.5px;color:#5B6472;margin:8px 0 0}';
document.head.appendChild(css);
var dlg=document.createElement('div');dlg.className='cn-al-dlg';dlg.hidden=true;dlg.setAttribute('translate','no');dlg.setAttribute('data-no-tr','');
document.body.appendChild(dlg);
function armar(){var g=guardadas();dlg.innerHTML='<div class="cn-al-h" role="dialog" aria-modal="true" aria-labelledby="cnAlT"><h2 id="cnAlT">'+T('Alertas al celular','Phone alerts')+'</h2>'
+'<p>'+T('Elige qué quieres que te avisemos. Solo guardamos la dirección de avisos de tu navegador y los temas: ni tu correo, ni tu nombre.','Choose what we should alert you about. We only keep your browser’s notification address and your topics: no email, no name.')+'</p>'
+TEMAS.map(function(t){var on=g?g.indexOf(t[0])>=0:!!t[3];return'<label><input type="checkbox" value="'+t[0]+'"'+(on?' checked':'')+'><span>'+T(t[1],t[2])+'</span></label>'}).join('')
+(LOCAL_ON?(function(){var gc=comunaGuardada();return'<div class="cn-al-com"><label for="cnAlBus">'+T('Tu comuna','Your commune')+'</label>'+'<div class="cn-al-bus"><input type="search" id="cnAlBus" autocomplete="off" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="cnAlSug" placeholder="'+T('Escribe tu comuna, por ejemplo «Viña»','Type your commune, e.g. «Viña»')+'"><ul id="cnAlSug" role="listbox" hidden></ul></div>'+'<select id="cnAlCom" aria-label="'+T('O elígela de la lista','Or choose it from the list')+'"><option value="">'+T('Elige tu comuna','Choose your commune')+'</option>'+COMUNAS.map(function(r){return'<optgroup label="'+r[0]+'">'+r[1].map(function(c){return'<option'+(c===gc?' selected':'')+'>'+c+'</option>'}).join('')+'</optgroup>'}).join('')+'</select><small>'+T('Solo para «Sismos cerca de tu comuna». Guardamos únicamente el nombre de la comuna.','Only for «Earthquakes near your commune». We only keep the commune name.')+'</small></div>'})():'')
+'<div class="cn-al-acc"><button type="button" class="cn-al-si">'+(g&&g.length?T('Guardar mis alertas','Save my alerts'):T('Activar alertas','Turn on alerts'))+'</button>'+(g&&g.length?'<button type="button" class="cn-al-no" data-baja>'+T('Desactivar todas','Turn all off')+'</button>':'')+'<button type="button" class="cn-al-no" data-cerrar>'+T('Cerrar','Close')+'</button></div>'
+'<p class="cn-al-est" role="status" aria-live="polite"></p><p class="cn-al-leg">'+T('Los sismos se avisan con el dato oficial del Centro Sismológico Nacional, unos minutos después. No reemplaza la alerta de emergencia del Estado (SAE de SENAPRED).','Earthquakes are reported with official National Seismological Center data, a few minutes later. This does not replace Chile’s official emergency alert (SAE).')+'</p></div>';
var est=dlg.querySelector('.cn-al-est');var sc=dlg.querySelector('#cnAlCom');if(sc)sc.addEventListener('change',function(){var cb=dlg.querySelector('input[value=local]');if(cb&&sc.value)cb.checked=true});
/* Regla 328 (14-12-2026, Germán: «agrega una barra de búsqueda Ajax, para encontrar más rápidamente la comuna deseada»). Se escribe y
   aparecen al instante hasta 6 comunas que calzan (sin importar tildes ni mayúsculas; primero las que empiezan así), con su región. Se
   elige con el dedo, el mouse o las flechas y Enter. La lista completa sigue abajo, por si alguien prefiere buscarla ahí. Las 346 comunas
   ya vienen en la página: la búsqueda no espera al servidor. */
(function(){var bi=dlg.querySelector('#cnAlBus'),ul=dlg.querySelector('#cnAlSug');if(!bi||!ul||!sc)return;
 var norm=function(t){return String(t).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().trim()};
 var TODAS=[];COMUNAS.forEach(function(r){r[1].forEach(function(c){TODAS.push({c:c,r:r[0],n:norm(c)})})});
 var act=-1,res=[];
 function elegir(x){sc.value=x.c;bi.value=x.c;cerrar();try{sc.dispatchEvent(new Event('change'))}catch(e){}}
 function cerrar(){ul.hidden=true;ul.innerHTML='';bi.setAttribute('aria-expanded','false');act=-1}
 function pintar(){ul.innerHTML=res.map(function(x,i){return'<li role="option" id="cnAlSug'+i+'"'+(i===act?' aria-selected="true" class="act"':'')+' data-i="'+i+'"><b>'+x.c+'</b><small>'+x.r+'</small></li>'}).join('');
  ul.hidden=!res.length;bi.setAttribute('aria-expanded',res.length?'true':'false');if(act>=0)bi.setAttribute('aria-activedescendant','cnAlSug'+act);else bi.removeAttribute('aria-activedescendant')}
 bi.addEventListener('input',function(){var q=norm(bi.value);act=-1;if(!q){cerrar();return}
  var ini=TODAS.filter(function(x){return x.n.indexOf(q)===0}),med=TODAS.filter(function(x){return x.n.indexOf(q)>0});res=ini.concat(med).slice(0,6);
  if(!res.length){ul.innerHTML='<li class="nada">'+T('No encontramos esa comuna','No commune matches')+'</li>';ul.hidden=false;return}pintar()});
 bi.addEventListener('keydown',function(e){if(ul.hidden||!res.length)return;
  if(e.key==='ArrowDown'){e.preventDefault();act=(act+1)%res.length;pintar()}else if(e.key==='ArrowUp'){e.preventDefault();act=(act-1+res.length)%res.length;pintar()}
  else if(e.key==='Enter'){e.preventDefault();elegir(res[act>=0?act:0])}else if(e.key==='Escape'){e.stopPropagation();cerrar()}});
 ul.addEventListener('mousedown',function(e){e.preventDefault()});
 ul.addEventListener('click',function(e){var li=e.target.closest('li[data-i]');if(li)elegir(res[+li.getAttribute('data-i')])});
 bi.addEventListener('blur',function(){setTimeout(cerrar,150)});
 sc.addEventListener('change',function(){if(sc.value)bi.value=sc.value});if(sc.value)bi.value=sc.value})();
if(!soporta){est.className='cn-al-est mal';est.textContent=ios&&!instalada?T('En iPhone y iPad, primero instala Cofrade News: toca Compartir (el cuadro con la flecha) y luego «Agregar a inicio». Ábrela desde ese ícono y vuelve a este botón.','On iPhone and iPad, first install Cofrade News: tap Share, then «Add to Home Screen». Open it from that icon and come back here.'):T('Este navegador no permite alertas. Prueba con Chrome, Edge, Firefox o Safari actualizados.','This browser does not support alerts. Try an up-to-date Chrome, Edge, Firefox or Safari.')}
dlg.querySelector('.cn-al-si').addEventListener('click',function(){activar(est)});var b=dlg.querySelector('[data-baja]');if(b)b.addEventListener('click',function(){baja(est)});
dlg.querySelectorAll('[data-cerrar]').forEach(function(x){x.addEventListener('click',cerrar)})}
function abrir(){armar();dlg.hidden=false;var c=dlg.querySelector('input');if(c)c.focus()}
function cerrar(){dlg.hidden=true;pintarBotones()}
dlg.addEventListener('click',function(e){if(e.target===dlg)cerrar()});document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!dlg.hidden)cerrar()});
function b64(s){var p='='.repeat((4-s.length%4)%4),r=atob((s+p).replace(/-/g,'+').replace(/_/g,'/')),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a}
function enviar(sub,temas,comuna){return fetch('/alertas/suscribir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sub:sub.toJSON?sub.toJSON():sub,temas:temas,comuna:comuna||''})}).then(function(r){return r.json()})}
function activar(est){if(!soporta)return;var temas=[].slice.call(dlg.querySelectorAll('input:checked')).map(function(x){return x.value});
if(!temas.length){est.className='cn-al-est mal';est.textContent=T('Marca al menos un tema, o toca «Desactivar todas».','Tick at least one topic, or tap «Turn all off».');return}
var selC=dlg.querySelector('#cnAlCom'),comuna=selC?selC.value:'';
if(temas.indexOf('local')>=0&&!comuna){est.className='cn-al-est mal';est.textContent=T('Elige tu comuna para los sismos cercanos.','Choose your commune for nearby earthquakes.');selC&&selC.focus();return}
est.className='cn-al-est';est.textContent=T('Pidiendo permiso a tu navegador…','Asking your browser for permission…');
var permiso=Notification.permission==='granted'?Promise.resolve('granted'):Notification.requestPermission();
Promise.resolve(permiso).then(function(p){if(p!=='granted')throw'permiso';return Promise.all([navigator.serviceWorker.register('/sw.js').then(function(){return navigator.serviceWorker.ready}),fetch('/alertas/clave').then(function(r){return r.json()})])})
.then(function(x){var reg=x[0],k=x[1];if(!k||!k.clave)throw'clave';return reg.pushManager.getSubscription().then(function(s){return s||reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(k.clave)})})})
.then(function(sub){return enviar(sub,temas,comuna)}).then(function(j){if(!j||!j.ok)throw'servidor';try{localStorage.setItem('cn-alertas',JSON.stringify(temas));if(comuna)localStorage.setItem('cn-alertas-comuna',comuna)}catch(_){}
est.className='cn-al-est ok';est.textContent=T('¡Listo! Te avisaremos de: ','Done! We will alert you about: ')+temas.map(function(t){for(var i=0;i<TEMAS.length;i++)if(TEMAS[i][0]===t)return T(TEMAS[i][1],TEMAS[i][2])}).join(' · ')+'.';
try{window.cnEv&&cnEv('alertas_si')}catch(_){}pintarBotones()})
.catch(function(e){est.className='cn-al-est mal';est.textContent=e==='permiso'?T('Tu navegador tiene las notificaciones bloqueadas para este sitio. Ábrelas en el candado de la barra de direcciones (Permisos → Notificaciones → Permitir) y vuelve a intentar.','Notifications are blocked for this site. Allow them from the padlock in the address bar and try again.'):T('No pudimos activar las alertas. Intenta de nuevo en un momento.','We could not turn on alerts. Please try again shortly.');try{window.cnEv&&cnEv('alertas_no')}catch(_){}})}
function baja(est){navigator.serviceWorker.ready.then(function(reg){return reg.pushManager.getSubscription()}).then(function(s){if(!s)return;return enviar(s,[]).then(function(){return s.unsubscribe()})})
.then(function(){try{localStorage.removeItem('cn-alertas')}catch(_){}est.className='cn-al-est ok';est.textContent=T('Listo: ya no recibirás alertas en este aparato.','Done: no more alerts on this device.');pintarBotones()})
.catch(function(){est.className='cn-al-est mal';est.textContent=T('No pudimos desactivarlas. Intenta de nuevo.','Could not turn them off. Try again.')})}
function texto(corto){var g=guardadas(),on=g&&g.length;return'🔔 '+(corto?(on?T('Alertas ✓','Alerts ✓'):T('Alertas','Alerts')):(on?T('Alertas activas','Alerts on'):T('Alertas al celular','Phone alerts')))}
var CAMPANA='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function pintarBotones(){document.querySelectorAll('.cn-al-btn').forEach(function(b){var g=guardadas();if(b.getAttribute('data-corto')){var on=g&&g.length;b.innerHTML=CAMPANA+'<span>'+(on?T('Alertas ✓','Alerts ✓'):T('Alertas','Alerts'))+'</span>';b.setAttribute('data-glosa',T('Alertas al celular','Phone alerts')+'\n'+T('La edición de la mañana, sismos fuertes y avisos importantes, directo en tu teléfono.','The morning edition, strong earthquakes and important notices, straight to your phone.'))}else b.textContent=texto();b.setAttribute('aria-label',T('Alertas al celular','Phone alerts'));b.setAttribute('data-on',g&&g.length?'1':'0')})}
function boton(){var b=document.createElement('button');b.type='button';b.className='cn-al-btn';b.setAttribute('aria-haspopup','dialog');b.setAttribute('translate','no');b.addEventListener('click',abrir);return b}
var menu=document.querySelector('#cnMenu .cn-hoja'),dest=document.getElementById('cnAlertasPortada');
// 10-12-2026 (Germán, con captura): en el Índice el botón va chico, a la derecha de «Sin internet: el dial de tu ciudad →», para que el
// Índice tenga espacio para sus temas. Si esa fila no existe, va chico bajo la búsqueda.
if(menu){var bi=boton();bi.classList.add('cn-al-chico');bi.setAttribute('data-corto','1');var intentos=0;
(function poner(){var dial=menu.querySelector('.cn-radio-m .cn-radio-dial');
if(dial){var fila=dial.parentNode.querySelector('.cn-al-dial');if(!fila){fila=document.createElement('div');fila.className='cn-al-dial';dial.parentNode.insertBefore(fila,dial);fila.appendChild(dial)}fila.appendChild(bi);pintarBotones();return}
if(++intentos<12){setTimeout(poner,250);return}
var f=document.createElement('div');f.className='cn-al-fila';f.appendChild(bi);var pr=menu.querySelector('.cn-preg');menu.insertBefore(f,pr?pr.nextSibling:menu.firstChild);pintarBotones()})()}
if(dest)dest.appendChild(boton());
pintarBotones();try{new MutationObserver(pintarBotones).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
if(/[?&]alertas=1\b/.test(location.search))setTimeout(abrir,600);
/* 12-12-2026 (punto 7 del análisis del Panel, aprobado por Germán con la demo): hoy hay 0 suscritos porque el botón está escondido.
   La oferta aparece solo desde la 2.ª visita (otro día: localStorage cn-dias de metricas.js), si el navegador permite avisos, no están
   bloqueados ni activados ya, una vez cada 14 días y tras 12 segundos en la página. Es una hoja chica abajo que no tapa la lectura y
   se cierra sola si no se toca en 25 segundos. «Sí, avísame» activa con un toque la edición de la mañana y los sismos (el toque del
   lector es el que el navegador exige para pedir permiso). Textos en los 5 idiomas del sitio. */
(function(){var OF={es:['¿Te avisamos?','Un aviso al celular cuando sale la edición de la mañana y si hay un sismo de magnitud 6 o más en Chile. Gratis, sin correo, y lo apagas cuando quieras.','Sí, avísame','Ahora no'],
en:['Want a heads-up?','A phone alert when the morning edition is out and when there is a magnitude 6+ earthquake in Chile. Free, no email, and you can turn it off anytime.','Yes, alert me','Not now'],
pt:['Quer um aviso?','Um aviso no celular quando sai a edição da manhã e se houver um sismo de magnitude 6 ou mais no Chile. Grátis, sem e-mail, e você desativa quando quiser.','Sim, me avise','Agora não'],
fr:['On vous prévient ?','Une alerte sur votre téléphone à la sortie de l’édition du matin et en cas de séisme de magnitude 6 ou plus au Chili. Gratuit, sans e-mail, désactivable à tout moment.','Oui, prévenez-moi','Pas maintenant'],
de:['Sollen wir Sie benachrichtigen?','Eine Handy-Benachrichtigung, wenn die Morgenausgabe erscheint und bei einem Erdbeben ab Stärke 6 in Chile. Kostenlos, ohne E-Mail, jederzeit abschaltbar.','Ja, benachrichtigen','Jetzt nicht']};
function lg(){var l=(document.documentElement.lang||'es').slice(0,2).toLowerCase();return OF[l]?l:'es'}
function ls(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(_){return null}}
function ev(n){try{window.cnEv&&cnEv(n)}catch(_){}}
var g=guardadas();if(!soporta||(g&&g.length)||Notification.permission==='denied')return;
if((+ls('cn-dias')||0)<2)return;var u=+ls('cn-alertas-oferta')||0;if(Date.now()-u<14*864e5)return;
var st=document.createElement('style');st.textContent='.cn-of{position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:2147482990;max-width:460px;margin:0 auto;background:#0B1F3A;color:#F3EBDD;border-radius:18px;padding:14px 16px;box-shadow:0 10px 30px rgba(0,0,0,.35);font:15px/1.45 var(--sans,system-ui,sans-serif);animation:cnOf .35s ease-out}'
+'@keyframes cnOf{from{transform:translateY(24px);opacity:0}to{transform:none;opacity:1}}@media (prefers-reduced-motion:reduce){.cn-of{animation:none}}'
+'.cn-of b{display:block;font:700 19px/1.2 var(--serif,Georgia,serif);margin:0 0 6px}.cn-of p{margin:0 0 12px;color:#D9CFBD;font-size:14px}.cn-of div{display:flex;gap:8px}'
+'.cn-of button{flex:1;min-height:44px;border-radius:999px;font:700 14px var(--sans,system-ui,sans-serif);cursor:pointer}.cn-of .si{background:#D9AE52;color:#0B1F3A;border:0}.cn-of .no{background:transparent;color:#D9CFBD;border:1px solid #3A4A66}'
+'.cn-of button:focus-visible{outline:3px solid #F5D98C;outline-offset:2px}@media print{.cn-of{display:none}}';
function mostrar(){if(document.querySelector('.cn-of')||!dlg.hidden||document.querySelector('.cn-dia-fondo'))return;var t=OF[lg()];ls('cn-alertas-oferta',String(Date.now()));
document.head.appendChild(st);var o=document.createElement('div');o.className='cn-of';o.setAttribute('role','dialog');o.setAttribute('aria-label',t[0]);o.setAttribute('translate','no');o.setAttribute('data-no-tr','');o.setAttribute('data-no-resto','');
o.innerHTML='<b>'+t[0]+'</b><p>'+t[1]+'</p><div><button type="button" class="si">'+t[2]+'</button><button type="button" class="no">'+t[3]+'</button></div>';
document.body.appendChild(o);ev('alertas_oferta');var tm=setTimeout(function(){quitar()},25000);
function quitar(){clearTimeout(tm);if(o.parentNode)o.parentNode.removeChild(o)}
o.querySelector('.no').addEventListener('click',function(){ev('alertas_oferta_no');quitar()});
o.querySelector('.si').addEventListener('click',function(){ev('alertas_oferta_si');quitar();armar();dlg.hidden=false;
[].forEach.call(dlg.querySelectorAll('input'),function(c){c.checked=c.value==='edicion'||c.value==='sismo'});activar(dlg.querySelector('.cn-al-est'))})}
setTimeout(mostrar,12000)})();
})();
