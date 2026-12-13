(function(){if(window.__cnResumen)return;window.__cnResumen=1;
/* 12-12-2026 (regla 258, Germán, con capturas): la edición debe verse limpia, sin saturar. Lo extra se abre solo si el lector lo pide.
   1) Cabecera: «Descargar PDF» queda en «↓ PDF» y a su lado un botón del mismo tamaño, con un diario dibujado, que abre la ventana
      «Tu día en 10 segundos» (datos de «Hoy en 60 segundos», las 3 primeras de «Lo que mueve la aguja» y accesos a secciones).
   2) Índice: botón «Resumen» que abre abajo un reproductor SOLO de audio con lo esencial en 3 minutos (/audio/AAAA-MM-DD.mp3);
      se cierra con ✕ y no queda fijo («las noticias que las lean como corresponde»).
   3) Las 6 secciones que se leen menos de 17 segundos quedan juntas al final en «Más secciones», que se abre al tocarla.
   4) Invitación a suscribirse dentro de Política, antes de «Gobierno por gobierno», como máximo una vez por semana. */
var D=document,EN=function(){return(D.documentElement.lang||'').indexOf('en')===0},T=function(a,b){return EN()?b:a};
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
+'details.cn-mas{border:1px solid #E3DCCD;border-radius:16px;margin:28px 0;background:#fff}details.cn-mas>summary{list-style:none;cursor:pointer;padding:16px 18px;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:56px;font:700 18px Inter,system-ui,sans-serif}'
+'details.cn-mas>summary::-webkit-details-marker{display:none}details.cn-mas>summary::before,details.cn-mas>summary::after{content:none!important;display:none!important}details.cn-mas>summary>span{flex:1 1 auto;min-width:0;display:block}details.cn-mas .cn-mas-t{display:block;color:#0B1F3A;font:700 18px/1.25 Inter,system-ui,sans-serif}html[data-theme="dark"] details.cn-mas .cn-mas-t{color:#E9EEF6}details.cn-mas .cn-mas-s{display:block!important;font:500 13px/1.4 Inter,system-ui,sans-serif!important;color:#5B6678;margin-top:3px;transform:none!important;position:static!important;width:auto!important;height:auto!important;white-space:normal!important;writing-mode:horizontal-tb!important;border:0!important;background:none!important;padding:0!important}'
+'details.cn-mas>summary i{width:34px;height:34px;border-radius:50%;border:1px solid #E3DCCD;display:grid;place-items:center;font-style:normal;flex:none;transition:transform .2s}details.cn-mas[open]>summary i{transform:rotate(180deg)}details.cn-mas[open]{padding-bottom:6px}details.cn-mas>section{margin-left:12px;margin-right:12px}'
+'html[data-theme="dark"] details.cn-mas{background:#152033;border-color:#2A3547}html[data-theme="dark"] details.cn-mas .cn-mas-s{color:#9AA6B8}'
+'.cn-inv{display:flex;align-items:center;gap:14px;flex-wrap:wrap;position:relative;background:linear-gradient(135deg,#0B1F3A,#173058);color:#F3EBDD;border-radius:16px;padding:18px 20px;margin:24px 0;font:500 14px Inter,system-ui,sans-serif}'
+'.cn-inv .t{flex:1 1 240px;min-width:0;padding-right:28px}.cn-inv b{font:700 21px/1.2 "Cormorant Garamond",Georgia,serif;display:block;color:#F3EBDD}.cn-inv span{color:#D9CFBD}'
+'.cn-inv form{display:flex;gap:8px;flex:1 1 280px;flex-wrap:wrap}.cn-inv input{flex:1 1 170px;min-width:0;border:0;border-radius:999px;padding:10px 14px;font:500 15px Inter,system-ui,sans-serif;min-height:44px}'
+'.cn-inv button[type=submit]{border:0;border-radius:999px;padding:10px 18px;font:700 15px Inter,system-ui,sans-serif;background:#D9AE52;color:#0B1F3A;cursor:pointer;min-height:44px}'
+'.cn-inv .x{position:absolute;top:8px;right:10px;background:none;border:0;color:#D9CFBD;font-size:20px;cursor:pointer;width:36px;height:36px}.cn-inv .n{flex-basis:100%;font-size:13.5px;color:#F3EBDD}'
+'@media (prefers-reduced-motion:reduce){.cn-dia,.cn-dia-fondo,.cn-res{animation:none}details.cn-mas>summary i{transition:none}}';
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
 D.body.appendChild(res);au=res.querySelector('audio');au.src='/audio/'+fechaEd()+'.mp3';
 var play=res.querySelector('.cn-res-play'),txt=res.querySelector('.cn-res-t'),barra=res.querySelector('.cn-res-barra i');
 function pinta(){var on=!au.paused&&!au.ended;play.textContent=on?'❚❚':'▶';play.setAttribute('aria-label',on?T('Pausar','Pause'):T('Escuchar','Play'));
  res.setAttribute('aria-label',T('Resumen en audio','Audio summary'));res.querySelector('.cn-res-tit').textContent=T('Lo esencial en 3 minutos','The essentials in 3 minutes');
  res.querySelector('.cn-res-v').setAttribute('aria-label',T('Velocidad','Speed'));res.querySelector('.cn-res-x').setAttribute('aria-label',T('Cerrar el resumen','Close the summary'));
  if(!res.__error)txt.textContent=mmss(au.currentTime)+(au.duration?' / '+mmss(au.duration):'');barra.style.width=(au.duration?Math.min(100,au.currentTime/au.duration*100):0)+'%'}
 au.addEventListener('timeupdate',pinta);au.addEventListener('play',pinta);au.addEventListener('pause',pinta);au.addEventListener('loadedmetadata',pinta);au.addEventListener('ended',function(){pinta();ev('resumen_fin')});
 au.addEventListener('error',function(){res.__error=1;txt.textContent=T('El resumen en audio de hoy todavía no está listo. Vuelve en un rato.',"Today's audio summary is not ready yet. Please check back soon.");pinta()});
 play.addEventListener('click',function(){if(au.paused){parar();au.play().catch(function(){})}else au.pause()});
 res.querySelector('.cn-res-v').addEventListener('click',function(){vi=(vi+1)%VEL.length;au.playbackRate=VEL[vi];this.textContent=String(VEL[vi]).replace('.',',')+'×'});
 res.querySelector('.cn-res-x').addEventListener('click',function(){au.pause();res.hidden=true});
 res.querySelector('.cn-res-barra').addEventListener('click',function(e){var r=this.getBoundingClientRect();if(au.duration)au.currentTime=(e.clientX-r.left)/r.width*au.duration});
 try{new MutationObserver(pinta).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}pinta()}
function parar(){try{if(window.speechSynthesis)speechSynthesis.cancel();[].forEach.call(D.querySelectorAll('audio'),function(a){if(a!==au&&!a.paused)a.pause()})}catch(e){}}
function abrirRes(){armarRes();ev('resumen_abrir');var m=D.getElementById('cnMenu');if(m){var x=[].filter.call(m.querySelectorAll('button'),function(b){return/Cerrar|Close|Fermer|Schlie|Fechar/i.test(b.getAttribute('aria-label')||'')})[0];if(x)x.click()}
 res.hidden=false;parar();au.play().then(function(){ev('resumen_play')}).catch(function(){})}
var intentosR=0;(function botonRes(){var rap=D.querySelector('#cnMenu .cn-rap');if(!rap){if(++intentosR<40)setTimeout(botonRes,300);return}if(rap.querySelector('.cn-res-btn'))return;
 var b=D.createElement('button');b.type='button';b.className='cn-pod-btn cn-res-btn';b.setAttribute('translate','no');
 b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M13 3 5 14h6l-1 7 8-11h-6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg><span></span>';
 var et=function(){b.querySelector('span').textContent=T('Resumen','Summary');b.setAttribute('aria-label',T('Resumen en audio: lo esencial en 3 minutos','Audio summary: the essentials in 3 minutes'))};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 b.addEventListener('click',abrirRes);rap.insertBefore(b,rap.firstChild)})();
/* ---------- 3) «Más secciones»: las 6 que se leen menos, juntas al final ---------- */
var CORTAS=['naval','efemerides','onomastico','biografia','entretenimiento','astronomia'],det=null;
function plegar(){var secs=CORTAS.map(function(i){var e=D.getElementById(i);return e?(e.closest('section')||e):null}).filter(function(s,i,a){return s&&a.indexOf(s)===i});
 if(secs.length<3)return;var ult=D.getElementById('horoscopo');ult=ult?(ult.closest('section')||ult):secs[secs.length-1];
 det=D.createElement('details');det.className='cn-mas';det.id='cnMas';
 det.innerHTML='<summary><span><span class="cn-mas-t"></span><span class="cn-mas-s"></span></span><i aria-hidden="true">▾</i></summary>';
 ult.parentNode.insertBefore(det,ult.nextSibling);secs.forEach(function(s){det.appendChild(s)});
 var et=function(){det.querySelector('.cn-mas-t').textContent=T('Más secciones','More sections')+' ('+secs.length+')';det.querySelector('.cn-mas-s').textContent=T('Historia naval, efemérides, onomástico, chilenos en el mundo, panoramas y astronomía','Naval history, on this day, name days, Chileans abroad, things to do and astronomy')};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 det.addEventListener('toggle',function(){if(det.open)ev('mas_abrir')});
 /* si el Índice, el buscador o un enlace llevan a una sección plegada, se abre primero */
 var orig=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(){if(det&&!det.open&&det.contains(this)&&this!==det)det.open=true;return orig.apply(this,arguments)};
 function porHash(){var h=decodeURIComponent(location.hash.slice(1));if(!h)return;var e=D.getElementById(h);if(e&&det.contains(e)&&!det.open){det.open=true;setTimeout(function(){e.scrollIntoView()},30)}}
 addEventListener('hashchange',porHash);porHash();
 D.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href^="#"]');if(!a)return;var el=D.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));if(el&&det.contains(el))det.open=true},true)}
/* ---------- 4) Invitación a suscribirse: en Política, antes de «Gobierno por gobierno» ---------- */
function invitar(){if(/[?&]utm_source=correo\b/.test(location.search))ls('cn-suscrito','1');if(ls('cn-suscrito'))return;var c=+ls('cn-invita-cerrada')||0;if(Date.now()-c<6048e5)return;
 var gob=[].filter.call(D.querySelectorAll('p.gob-sub2'),function(p){return/Gobierno por gobierno|Government by government/i.test(p.textContent)})[0];if(!gob)return;
 var w=D.createElement('div');w.className='cn-inv';w.setAttribute('role','region');
 w.innerHTML='<div class="t"><b class="i1"></b><span class="i2"></span></div><form novalidate><input type="email" name="email" autocomplete="email" required><input type="text" name="web" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true"><button type="submit"></button></form><button type="button" class="x">✕</button><div class="n" aria-live="polite"></div>';
 gob.parentNode.insertBefore(w,gob);
 var et=function(){w.setAttribute('aria-label',T('Suscripción gratuita','Free subscription'));w.querySelector('.i1').textContent=T('¿Te sirvió? Recíbelo gratis cada mañana a las 7:00','Found it useful? Get it free every morning at 7:00');
  w.querySelector('.i2').textContent=T('Un correo al día, sin costo. Te das de baja cuando quieras.','One email a day, free. Unsubscribe anytime.');var i=w.querySelector('input[type=email]');i.placeholder=T('tu@correo.cl','you@email.com');i.setAttribute('aria-label',T('Tu correo','Your email'));
  w.querySelector('button[type=submit]').textContent=T('Suscribirme','Subscribe');w.querySelector('.x').setAttribute('aria-label',T('Cerrar invitación','Close invitation'))};et();
 try{new MutationObserver(et).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
 try{var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){ev('invita_vista');io.disconnect()}},{threshold:.6});io.observe(w)}catch(e){}
 w.querySelector('.x').addEventListener('click',function(){ls('cn-invita-cerrada',String(Date.now()));ev('invita_cerrar');w.remove()});
 var f=w.querySelector('form'),n=w.querySelector('.n'),b=f.querySelector('button');
 f.addEventListener('submit',function(e){e.preventDefault();var em=f.email.value.trim();if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)){n.textContent=T('Revisa tu correo: falta algo.','Check your email address.');f.email.focus();return}
  b.disabled=true;n.textContent=T('Enviando…','Sending…');
  fetch('/suscribir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:em,web:f.web.value,origen:'invita'})}).then(function(r){return r.json()}).then(function(j){n.textContent=(EN()&&j.en)||j.mensaje||'';if(j.ok){ls('cn-suscrito','1');ev('invita_si');ev('suscripcion_correo');f.remove()}})
  .catch(function(){n.textContent=T('Sin conexión. Intenta de nuevo.','No connection. Try again.')}).finally(function(){b.disabled=false})})}
function iniciar(){try{plegar()}catch(e){}try{invitar()}catch(e){}}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',iniciar);else iniciar()})();
