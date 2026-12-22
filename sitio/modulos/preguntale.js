(function(){if(window.__cnPreg)return;window.__cnPreg=1;
// 10-12-2026 · Regla 180 (Germán: «"Pregúntale a Cofrade News" como barra de búsqueda dentro del Índice (y amplía su tamaño vertical)»).
// Busca en TODAS las ediciones (datos/busqueda.json, que arma GitHub con el archivo permanente) dentro del navegador: no gasta servidor
// ni IA y responde al tiro. La respuesta se arma solo con noticias publicadas (título, fecha, medio y enlace): nunca inventa una cifra.
// Entiende preguntas en lenguaje natural («¿qué pasó con la TPM?») quitando las palabras de relleno, y «hoy», «ayer», «esta semana»
// o «este mes» acotan las fechas. Sin tildes ni mayúsculas, y palabras parecidas («minera» encuentra «mineras» y «minería»).
var hoja=document.querySelector('#cnMenu .cn-hoja');if(!hoja)return;
var EN=function(){return(document.documentElement.lang||'').indexOf('en')===0};
// Regla 482 (21-12-2026, Germán 11:22: «cuando yo selecciono un idioma, ese cambio sea rápido, pero que sea completo»): estos rótulos
// solo tenían español e inglés; en portugués, francés y alemán quedaban en español dentro del Índice.
var T5={'Buscar en Índice':['Buscar no Índice','Chercher dans l\u2019index','Im Inhalt suchen'],'Preguntar Noticias':['Perguntar às notícias','Interroger les actualités','Nachrichten fragen'],'Cómo buscar':['Como buscar','Comment chercher','Wie suchen'],'Borrar la pregunta':['Apagar a pergunta','Effacer la question','Frage löschen'],'Preguntar Noticias: busca en todas las ediciones':['Perguntar às notícias: busca em todas as edições','Interroger les actualités : recherche dans toutes les éditions','Nachrichten fragen: sucht in allen Ausgaben'],'Abriendo el archivo de Cofrade News…':['Abrindo o arquivo do Cofrade News…','Ouverture des archives de Cofrade News…','Archiv von Cofrade News wird geöffnet…'],'Escuchar':['Ouvir','Écouter','Anhören'],'Fuente':['Fonte','Source','Quelle'],'Modo claro':['Modo claro','Mode clair','Heller Modus'],'Modo oscuro':['Modo escuro','Mode sombre','Dunkler Modus'],'No encontré todas las palabras juntas; esto es lo más cercano. ':['Não encontrei todas as palavras juntas; isto é o mais próximo. ','Je n\u2019ai pas trouvé tous les mots ensemble ; voici le plus proche. ','Nicht alle Wörter gefunden; das kommt am nächsten. '],'No pudimos abrir el archivo. Revisa tu conexión e intenta de nuevo.':['Não conseguimos abrir o arquivo. Verifique sua conexão e tente de novo.','Impossible d\u2019ouvrir les archives. Vérifiez votre connexion et réessayez.','Das Archiv konnte nicht geöffnet werden. Prüfen Sie Ihre Verbindung und versuchen Sie es erneut.'],'Radios':['Rádios','Radios','Radios'],'Índice':['Índice','Index','Inhalt'],'Todas las ediciones: ¿varió la UF?':['Todas as edições: taxa de juros, lítio…','Toutes les éditions : taux d\u2019intérêt, lithium…','Alle Ausgaben: Zinssatz, Lithium…']};
var LG=function(){return(document.documentElement.lang||'es').slice(0,2)};
var T=function(es,en){var l=LG();if(l==='en')return en;var i=['pt','fr','de'].indexOf(l);return i>=0&&T5[es]?T5[es][i]:es};
var st=document.createElement('style');
st.textContent='#cnMenu .cn-preg{margin:2px 0 10px;padding:12px 12px 10px;border-radius:14px;background:linear-gradient(180deg,rgba(201,161,74,.16),rgba(201,161,74,.05));border:1px solid rgba(201,161,74,.45)}'
+'#cnMenu .cn-modos{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:0 0 10px;padding:4px;border-radius:999px;background:rgba(201,161,74,.18)}'
+'#cnMenu .cn-modos button{min-height:44px;border:0;border-radius:999px;background:transparent;color:var(--tinta);font:600 14.5px/1.2 var(--sans,system-ui,sans-serif);cursor:pointer;padding:0 8px}'
+'#cnMenu .cn-modos button[aria-pressed="true"]{background:linear-gradient(180deg,#E2BE6A,#C9A14A);color:#1A1406;box-shadow:0 2px 8px rgba(184,137,43,.3)}'
+'#cnMenu .cn-preg .cn-buscar{margin:0}#cnMenu .cn-preg [hidden]{display:none!important}#cnMenu .cn-preg .cn-qn:empty,#cnMenu .cn-preg .cn-pn:empty{display:none}'
+'#cnMenu .cn-pf{position:relative}#cnMenu .cn-pf input{width:100%;box-sizing:border-box;min-height:48px;padding:0 44px 0 40px;border-radius:999px;border:1.5px solid #C9A14A;background:var(--card,#fff);color:var(--tinta);font:500 16px/1.2 var(--sans,system-ui,sans-serif);-webkit-appearance:none;appearance:none}'
+'#cnMenu .cn-pf input:focus{outline:none;box-shadow:0 0 0 3px rgba(201,161,74,.35)}#cnMenu #cnQ,#cnQ{border-radius:999px!important;min-height:48px}#cnMenu .cn-pf input::-webkit-search-cancel-button{display:none}'
+'#cnMenu .cn-pf .cn-pl{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:#B8892B;font-size:17px;pointer-events:none}'
+'#cnMenu .cn-pf .cn-px{position:absolute;right:6px;top:50%;transform:translateY(-50%);width:36px;height:36px;border:0;border-radius:50%;background:transparent;color:var(--gris,#5B6472);font-size:18px;cursor:pointer}'
+'#cnMenu .cn-pn{margin:8px 2px 0;font:14px/1.45 var(--sans,system-ui,sans-serif);color:var(--tinta)}#cnMenu .cn-pn b{color:var(--tinta)}'
+'#cnMenu .cn-pres{list-style:none;margin:8px 0 0;padding:0;display:grid;gap:8px}#cnMenu .cn-pres li{padding:10px 12px;border-radius:12px;background:var(--card,#fff);border:1px solid var(--linea,#DDD3BF)}'
+'#cnMenu .cn-pres .m{font:600 12px/1.3 var(--sans,system-ui,sans-serif);color:var(--gris,#5B6472);letter-spacing:.02em}#cnMenu .cn-pres a.t{display:block;margin:3px 0 2px;font:600 15px/1.35 var(--sans,system-ui,sans-serif);color:var(--tinta);text-decoration:none}'
+'#cnMenu .cn-pres a.t:hover{text-decoration:underline}#cnMenu .cn-pres p{margin:0;font:13.5px/1.45 var(--sans,system-ui,sans-serif);color:var(--tinta2,#23395B)}#cnMenu .cn-pres .f{font-size:12.5px;color:#8A6416;text-decoration:none;font-weight:600}'
+'#cnMenu .cn-pres mark{background:rgba(217,174,82,.35);color:inherit;border-radius:3px;padding:0 1px}#cnMenu .cn-pmas{margin:8px 0 0;min-height:44px;width:100%;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:var(--tinta);font:600 14px var(--sans,system-ui,sans-serif);cursor:pointer}'
// «amplía su tamaño vertical»: el Índice ocupa casi toda la altura de la pantalla (teléfono) y toda la columna derecha (computador)
+'@media (max-width:699px){#cnMenu .cn-hoja{height:calc(100vh - 28px);height:calc(100dvh - max(28px,env(safe-area-inset-top) + 14px))}}'
+'@media (min-width:700px){#cnMenu .cn-hoja{height:calc(100vh - 110px);width:440px}}';
document.head.appendChild(st);
var caja=document.createElement('div');caja.className='cn-preg';caja.setAttribute('translate','no');caja.setAttribute('data-no-tr','');
caja.innerHTML='<div class="cn-modos" role="group" id="cnModos"><button type="button" data-modo="indice" aria-pressed="true"></button><button type="button" data-modo="noticias" aria-pressed="false"></button></div><div class="cn-ind" id="cnInd"></div><div class="cn-pf" id="cnPfw"><label for="cnP" class="cn-oculto" id="cnPlab"></label><span class="cn-pl" aria-hidden="true">✦</span>'
+'<input id="cnP" type="search" autocomplete="off" spellcheck="false" enterkeyhint="search" maxlength="120" aria-describedby="cnPn" aria-controls="cnPres">'
+'<button type="button" class="cn-px" id="cnPx" hidden>✕</button></div><p id="cnPn" class="cn-pn" aria-live="polite"></p><ol id="cnPres" class="cn-pres" hidden></ol>';
// 10-12-2026 (Germán, con captura: «subir el botón o selector de día y nocturno... al encabezado a la misma altura del idioma y acortar la
// frase... Dejar solo la palabra índice»): el título queda «Índice» y el selector Claro/Oscuro pasa al encabezado, junto a ES, con sus
// íconos (☀ y ☾); la fila «Modo de visualización» desaparece. Así el Índice gana espacio para los temas.
(function(){var tit=document.getElementById('cnMenuTit'),seg=hoja.querySelector('.cn-tema .cn-seg'),fila=hoja.querySelector('.cn-tema'),dest=hoja.querySelector('.cn-cab-d');
st.textContent+='#cnMenu .cn-cab-d{display:flex;align-items:center;gap:8px}#cnMenu .cn-cab .cn-seg{display:inline-flex;margin:0;border:1.5px solid #C9A14A;border-radius:999px;overflow:hidden;flex:0 0 auto}'
+'#cnMenu .cn-cab .cn-seg button{min-width:44px;min-height:44px;padding:0 10px;border:0;border-radius:0;background:transparent;color:var(--tinta);font:700 18px/1 var(--sans,system-ui,sans-serif);cursor:pointer}'
+'@media (min-width:380px){#cnMenu .cn-cab{position:relative}#cnMenu .cn-cab .cn-seg{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)}}'
+'#cnMenu .cn-cab .cn-seg button[aria-pressed="true"]{background:linear-gradient(180deg,#E2BE6A,#C9A14A);color:#1A1406}#cnMenu .cn-cab b#cnMenuTit{white-space:nowrap}';
function nombres(){if(tit)tit.textContent=T('Índice','Index');if(seg)seg.querySelectorAll('button[data-tema]').forEach(function(x){var cl=x.getAttribute('data-tema')==='claro';x.textContent=cl?'☀':'☾';
var l=cl?T('Modo claro','Light mode'):T('Modo oscuro','Dark mode');x.setAttribute('aria-label',l);x.title=l})}
if(seg&&dest){seg.setAttribute('role','group');dest.insertBefore(seg,dest.firstChild);if(fila){fila.hidden=true;fila.style.display='none'}}
nombres();try{new MutationObserver(function(){setTimeout(nombres,0)}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}})();
// 10-12-2026 (Germán: «que quede sumamente elegante, sofisticado y muy bien aprovechado el espacio... un índice moderno»): Escuchar, Radios
// y Alertas pasan a 3 mosaicos chicos en una fila (ícono + una palabra) y el dial sin internet va debajo, en una línea. Solo se reordenan y
// visten los botones que arman voz.js, radios.js y alertas: sus funciones y sus textos completos (lectores de pantalla) no cambian.
var rap=document.createElement('div');rap.className='cn-rap';rap.setAttribute('translate','no');rap.setAttribute('data-no-tr','');
st.textContent+='#cnMenu .cn-rap{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:4px 0 12px}'
+'#cnMenu .cn-rap .cn-voz-m,#cnMenu .cn-rap .cn-al-dial{display:contents;margin:0}'
+'#cnMenu .cn-rap .cn-voz-m:not(.cn-radio-m)>button{order:1}#cnMenu .cn-rap .cn-radio-m>button{order:2}#cnMenu .cn-rap .cn-al-btn{order:3}'
+'#cnMenu .cn-rap .cn-voz-m>button,#cnMenu .cn-rap .cn-al-btn.cn-al-chico{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;min-height:76px;margin:0;padding:10px 4px;'
+'border:1px solid rgba(201,161,74,.55);border-radius:16px;background:linear-gradient(180deg,var(--card,#fff) 0%,rgba(201,161,74,.10) 100%);color:var(--tinta);font:600 13.5px/1.2 var(--sans,system-ui,sans-serif);text-align:center;'
+'box-shadow:0 1px 0 rgba(255,255,255,.55) inset,0 8px 20px -14px rgba(11,31,58,.55);cursor:pointer;transition:transform .16s cubic-bezier(.2,.8,.2,1),border-color .16s,box-shadow .16s}'
+'#cnMenu .cn-rap .cn-voz-m>button:hover,#cnMenu .cn-rap .cn-al-btn.cn-al-chico:hover{transform:translateY(-1px);border-color:#C9A14A;box-shadow:0 1px 0 rgba(255,255,255,.55) inset,0 12px 24px -14px rgba(11,31,58,.6)}'
+'#cnMenu .cn-rap .cn-voz-m>button:active,#cnMenu .cn-rap .cn-al-btn.cn-al-chico:active{transform:scale(.98)}'
+'#cnMenu .cn-rap .cn-voz-m>button svg,#cnMenu .cn-rap .cn-al-btn svg{flex:0 0 26px;width:26px;height:26px;color:#B8892B}'
+'#cnMenu .cn-rap .cn-voz-m>button>span{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}'
+'#cnMenu .cn-rap .cn-voz-m>button::after{content:attr(data-corto)}'
+'#cnMenu .cn-rap .cn-al-btn[data-on="1"]{border-color:#C9A14A;background:linear-gradient(180deg,rgba(226,190,106,.30),rgba(201,161,74,.16))}'
+'#cnMenu .cn-rap .cn-radio-dial{order:4;grid-column:1/-1;justify-self:center;margin:2px 0 0;font:600 13px/1.3 var(--sans,system-ui,sans-serif);color:#8A6416;text-decoration:underline;text-underline-offset:3px;text-decoration-color:rgba(201,161,74,.6)}'
+'#cnMenu .cn-rap .cn-voz-m>button,#cnMenu .cn-rap .cn-al-btn.cn-al-chico{position:relative}'
+'@media (hover:hover){#cnMenu .cn-rap [data-glosa]::before{content:attr(data-glosa);position:absolute;z-index:5;top:calc(100% + 8px);left:50%;transform:translate(-50%,-4px);width:max-content;max-width:250px;'
+'padding:10px 12px;border-radius:12px;background:#0B1F3A;color:#F4EEDF;border:1px solid rgba(201,161,74,.6);font:500 13px/1.45 var(--sans,system-ui,sans-serif);text-align:left;white-space:pre-line;'
+'box-shadow:0 12px 28px -10px rgba(0,0,0,.45);opacity:0;pointer-events:none;transition:opacity .16s,transform .16s}'
+'#cnMenu .cn-rap [data-glosa]:hover::before,#cnMenu .cn-rap [data-glosa]:focus-visible::before{opacity:1;transform:translate(-50%,0)}'
+'#cnMenu .cn-rap .cn-voz-m:not(.cn-radio-m)>button[data-glosa]::before{left:0;transform:translate(0,-4px)}#cnMenu .cn-rap .cn-voz-m:not(.cn-radio-m)>button[data-glosa]:hover::before{transform:translate(0,0)}'
+'#cnMenu .cn-rap .cn-al-btn[data-glosa]::before{left:auto;right:0;transform:translate(0,-4px)}#cnMenu .cn-rap .cn-al-btn[data-glosa]:hover::before{transform:translate(0,0)}}'
+'@media (prefers-reduced-motion:reduce){#cnMenu .cn-rap *{transition:none!important}}';
function cortos(){rap.querySelectorAll('.cn-voz-m>button').forEach(function(b){var r=b.closest('.cn-radio-m'),sp=b.querySelector('span');
if(sp){var sm=sp.querySelector('small'),t1=sp.firstChild?sp.firstChild.textContent:'';b.setAttribute('aria-label',(t1+(sm?'. '+sm.textContent:'')).replace(/\s+/g,' ').trim());b.setAttribute('data-glosa',t1.replace(/\s+/g,' ').trim()+(sm?'\n'+sm.textContent.replace(/\s+/g,' ').trim():''))}b.setAttribute('data-corto',r?T('Radios','Radios'):T('Escuchar','Listen'))})}
function juntar(){hoja.querySelectorAll('.cn-voz-m').forEach(function(m){if(m.parentNode!==rap)rap.appendChild(m)});cortos()}
var cab=hoja.querySelector('.cn-cab');if(cab&&cab.nextSibling)hoja.insertBefore(rap,cab.nextSibling);else hoja.insertBefore(rap,hoja.firstChild);
hoja.insertBefore(caja,rap.nextSibling);juntar();
var vueltas=0;(function mira(){juntar();if(++vueltas<16)setTimeout(mira,250)})();
try{new MutationObserver(function(){setTimeout(cortos,0)}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
var q=caja.querySelector('#cnP'),nota=caja.querySelector('#cnPn'),res=caja.querySelector('#cnPres'),bx=caja.querySelector('#cnPx');
// 10-12-2026 (Germán: «sobre la barra de búsqueda aparecerán 2 opciones ("Buscar en Índice" y "Preguntar Noticias")»): un solo lugar de
// búsqueda con dos modos. «Buscar en Índice» es el buscador de la edición de hoy (el de siempre, que se mueve aquí); «Preguntar Noticias»
// busca en todas las ediciones. Lo escrito pasa de un modo al otro y el aparato recuerda el último modo elegido.
var ind=caja.querySelector('#cnInd'),pfw=caja.querySelector('#cnPfw'),qi=document.getElementById('cnQ'),modo='indice';
['.cn-buscar','#cnQn','#cnRes'].forEach(function(sel){var el=hoja.querySelector(sel);if(el&&!caja.contains(el))ind.appendChild(el)});
try{if(localStorage.getItem('cn-modo-busca')==='noticias')modo='noticias'}catch(_){}if(!qi)modo='noticias';
function ponerModo(m,mover){var antes=modo==='indice'?qi:q;modo=m;caja.querySelectorAll('#cnModos button').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-modo')===m?'true':'false')});
var n=m==='noticias';ind.hidden=n;pfw.hidden=!n;nota.hidden=!n;res.hidden=!n||!res.innerHTML;try{localStorage.setItem('cn-modo-busca',m)}catch(_){}
var ahora=n?q:qi;if(mover&&antes&&ahora&&antes.value.trim()&&ahora.value!==antes.value){ahora.value=antes.value;ahora.dispatchEvent(new Event('input',{bubbles:true}))}if(mover&&ahora)ahora.focus()}
caja.querySelectorAll('#cnModos button').forEach(function(b){b.addEventListener('click',function(){ponerModo(b.getAttribute('data-modo'),true)})});
function textos(){var bs=caja.querySelectorAll('#cnModos button');bs[0].textContent=T('Buscar en Índice','Search this edition');bs[1].textContent=T('Preguntar Noticias','Ask the news');document.getElementById('cnModos').setAttribute('aria-label',T('Cómo buscar','How to search'));
document.getElementById('cnPlab').textContent=T('Preguntar Noticias: busca en todas las ediciones','Ask the news: search every edition');bx.setAttribute('aria-label',T('Borrar la pregunta','Clear'));
q.placeholder=T('Todas las ediciones: ¿varió la UF?','Every edition: interest rate, lithium…')}
textos();try{new MutationObserver(textos).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
ponerModo(modo,false);
var datos=null,cargando=null,ultimo='',mostrados=8;
function cargar(){if(datos)return Promise.resolve(datos);if(cargando)return cargando;
nota.textContent=T('Abriendo el archivo de Cofrade News…','Opening the Cofrade News archive…');
cargando=fetch('/busqueda.json',{credentials:'omit'}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){
var F=j.filas||[];datos={anclas:j.anclas||{},filas:F.map(function(f){return{f:f[0],s:f[1],t:f[2],x:f[3],u:f[4],m:f[5],nt:norm(f[2]),nx:norm(f[3]),ns:norm(f[1])}})};return datos})
.catch(function(){cargando=null;throw 0});return cargando}
function norm(s){return String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^a-z0-9ñ%$.,-]+/g,' ').replace(/[.,]+(?=\s|$)/g,' ')}
var VACIAS=('que qué pasa paso pasó con el la los las lo de del en un una unos unas y o u a al por para como cómo cual cuál cuales cuando cuándo donde dónde sobre hay es son fue '
+'se su sus me mi mis te tu nos le les esta este estos estas ese esa eso ha han hubo ser estar sera sera dijo dice cuanto cuánto cuanta cuántos cuantas mas más muy ya '
+'noticia noticias novedades cofrade news dime cuentame cuéntame saber quiero busco buscar informacion información the of and to in on what how did about news').split(' ');
var VSET={};VACIAS.forEach(function(w){VSET[norm(w).trim()]=1});
function terminos(s){return norm(s).split(/\s+/).filter(function(w){return w&&!VSET[w]&&(w.length>1||/\d/.test(w))})}
function raiz(w){return w.length>5?w.slice(0,w.length-2):w.length>4?w.slice(0,w.length-1):w}
function hoyCL(){try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date())}catch(_){return new Date().toISOString().slice(0,10)}}
function menos(iso,d){var t=new Date(iso+'T12:00:00Z');t.setUTCDate(t.getUTCDate()-d);return t.toISOString().slice(0,10)}
function rango(s){var n=norm(s),h=hoyCL();if(/\bhoy\b|today/.test(n))return[h,h];if(/\bayer\b|yesterday/.test(n))return[menos(h,1),menos(h,1)];
if(/esta semana|ultima semana|this week|last week|\bsemana\b/.test(n))return[menos(h,7),h];if(/este mes|ultimo mes|this month|last month|\bmes\b/.test(n))return[menos(h,31),h];return null}
function quitarFechas(s){return s.replace(/\b(hoy|ayer|esta semana|ultima semana|última semana|semana|este mes|ultimo mes|último mes|mes|today|yesterday|this week|last week|this month|last month)\b/gi,' ')}
function puntaje(r,ts,h){var p=0,todas=true;for(var i=0;i<ts.length;i++){var w=ts[i],rz=raiz(w),re=new RegExp('(^|\\s)'+rz.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
var a=re.test(r.nt),b=re.test(r.nx),c=re.test(r.ns);if(!(a||b||c))todas=false;var ex=new RegExp('(^|\\s)'+w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'(\\s|$)');p+=(a?3:0)+(b?1:0)+(c?2:0)+(a&&ex.test(r.nt)?2:0)+(b&&ex.test(r.nx)?1:0)}
if(!p)return null;if(r.s==='Lo que mueve la aguja')p+=1;var dias=Math.max(0,(Date.parse(h)-Date.parse(r.f))/864e5);return{p:p+Math.max(0,1-dias/120)*1.5,todas:todas}}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function marcar(s,ts){var t=esc(s);ts.forEach(function(w){var rz=raiz(w);if(rz.length<3)return;try{t=t.replace(new RegExp('(^|[\\s(«"¿¡])('+rz.split('').map(function(c){return c.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}).join('')+'[\\wáéíóúñü]*)','gi'),function(m,a,b){return norm(b).indexOf(rz)===0?a+'<mark>'+b+'</mark>':m})}catch(_){}});return t}
function fechaC(iso){var p=iso.split('-');return p[2]+'-'+p[1]+'-'+p[0]}
function buscar(){var s=q.value.trim();bx.hidden=!s;if(s===ultimo)return;ultimo=s;mostrados=8;
if(s.length<2){res.hidden=true;res.innerHTML='';nota.textContent='';return}
cargar().then(function(d){if(q.value.trim()!==s)return;pintar(d,s)}).catch(function(){nota.textContent=T('No pudimos abrir el archivo. Revisa tu conexión e intenta de nuevo.','We could not open the archive. Check your connection and try again.')})}
function pintar(d,s){var r=rango(s),ts=terminos(quitarFechas(s)),h=hoyCL(),out=[],cerca=[];
d.filas.forEach(function(x){if(r&&(x.f<r[0]||x.f>r[1]))return;if(!ts.length){if(r)out.push({x:x,p:0});return}var v=puntaje(x,ts,h);if(!v)return;(v.todas?out:cerca).push({x:x,p:v.p})});
var aprox=false;if(!out.length&&cerca.length){out=cerca;aprox=true}
out.sort(function(a,b){return b.p-a.p||(a.x.f<b.x.f?1:-1)});
if(!out.length){res.hidden=true;res.innerHTML='';nota.innerHTML=T('No encontré noticias sobre «<b>'+esc(s)+'</b>» en el archivo. Prueba con otra palabra (por ejemplo, el nombre de una empresa, una persona o un lugar).','No stories about «<b>'+esc(s)+'</b>» in the archive. Try another word (a company, a person or a place).');
try{window.cnEv&&cnEv('preguntale_sin')}catch(_){}clearTimeout(window.__pqSin);window.__pqSin=setTimeout(function(){try{var E=window.__pqEnv||(window.__pqEnv={});if(q.value.trim()===s&&!E[s]&&navigator.sendBeacon){E[s]=1;navigator.sendBeacon('/busqueda/sin',s)}}catch(_){}},2500);return}
var fs=out.map(function(o){return o.x.f}).sort(),ult=out.slice().sort(function(a,b){return a.x.f<b.x.f?1:-1})[0].x;
nota.innerHTML=(aprox?T('No encontré todas las palabras juntas; esto es lo más cercano. ','Not all words matched; here is the closest. '):'')
+T('Encontré <b>'+out.length+'</b> '+(out.length===1?'noticia':'noticias')+' sobre «<b>'+esc(s)+'</b>»'+(fs.length>1&&fs[0]!==fs[fs.length-1]?' entre el '+fechaC(fs[0])+' y el '+fechaC(fs[fs.length-1]):' del '+fechaC(fs[0]))+'. La más reciente: <b>'+esc(ult.t)+'</b> ('+fechaC(ult.f)+(ult.m?', '+esc(ult.m):'')+').',
'Found <b>'+out.length+'</b> '+(out.length===1?'story':'stories')+' about «<b>'+esc(s)+'</b>»'+(fs.length>1&&fs[0]!==fs[fs.length-1]?' from '+fechaC(fs[0])+' to '+fechaC(fs[fs.length-1]):' on '+fechaC(fs[0]))+'. Latest: <b>'+esc(ult.t)+'</b> ('+fechaC(ult.f)+').');
var html=out.slice(0,mostrados).map(function(o){var x=o.x,an=d.anclas[x.s.split(' · ')[0]]||'';
return'<li><div class="m">'+fechaC(x.f)+' · '+esc(x.s)+(x.m?' · '+esc(x.m):'')+'</div><a class="t" href="/edicion/'+x.f+(an?'#'+an:'')+'" data-cn-p="1">'+marcar(x.t,ts)+'</a>'
+(x.x?'<p>'+marcar(x.x,ts)+'</p>':'')+(x.u?'<a class="f" href="'+esc(x.u)+'" target="_blank" rel="noopener">'+T('Fuente','Source')+(x.m?': '+esc(x.m):'')+' ↗</a>':'')+'</li>'}).join('');
res.innerHTML=html+(out.length>mostrados?'<li style="border:0;background:none;padding:0"><button type="button" class="cn-pmas">'+T('Ver más ('+(out.length-mostrados)+')','Show more ('+(out.length-mostrados)+')')+'</button></li>':'');res.hidden=false;
var m=res.querySelector('.cn-pmas');if(m)m.addEventListener('click',function(){mostrados+=12;pintar(d,s)});
try{window.cnEv&&cnEv('preguntale_buscar')}catch(_){}}
var tm=0;q.addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(buscar,220)});
q.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();clearTimeout(tm);buscar();q.blur()}});
q.addEventListener('focus',function(){cargar().then(function(){if(!q.value.trim())nota.textContent=''}).catch(function(){})},{once:true});
bx.addEventListener('click',function(){q.value='';buscar();q.focus()});
res.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-cn-p]');if(!a)return;try{window.cnEv&&cnEv('preguntale_clic')}catch(_){}
var u=new URL(a.href,location.href);if(u.pathname===location.pathname&&u.hash){e.preventDefault();var c=document.querySelector('#cnMenu [data-cerrar]');if(c)c.click();setTimeout(function(){location.hash=u.hash},60)}});
})();
