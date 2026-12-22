// 30-11-2026 · Buscador instantáneo en las secciones largas de la edición (Germán, con 4 capturas: «Esas son las secciones donde falta una
// barra de búsqueda tipo Ajax... permite buscar más rápidamente algún contenido»). Cuatro bloques: proyectos de inversión (#proy, 24
// páginas), subsidios de vivienda (#subsidios), fondos concursables (#fondos, con filtros y «Ver más») y votaciones del Congreso (.cg-det,
// por cámara, 8 páginas). Todo ocurre en el navegador, sin pedir nada al servidor: se filtra mientras se escribe, sin tildes ni mayúsculas
// y con todas las palabras («litio antofagasta»). Mientras hay búsqueda, se muestran todas las páginas a la vez con lo que calza y se
// ocultan los botones de página; al borrar, todo vuelve a como estaba. En fondos se respetan los filtros que el lector tenga marcados.
// Funciona en español y en inglés (busca en el texto que se está viendo).
const BUSCADOR_CSS = `<style>
.cn-bq{position:relative;margin:4px 0 16px}
.cn-bq input{width:100%;box-sizing:border-box;min-height:48px;padding:0 44px 0 44px;border-radius:999px;border:1.5px solid #D9C9A3;background:#fff;color:var(--tinta,#0B1F3A);font:500 16px/1.2 var(--sans,system-ui,sans-serif);-webkit-appearance:none;appearance:none}
.cn-bq input::placeholder{color:#7A8494}.cn-bq input:focus{outline:none;border-color:#B8892B;box-shadow:0 0 0 3px rgba(217,174,82,.28)}
.cn-bq input::-webkit-search-cancel-button{display:none}
.cn-bq .cn-bq-lupa{position:absolute;left:15px;top:24px;transform:translateY(-50%);width:20px;height:20px;color:#8A6410;pointer-events:none}
.cn-bq button{position:absolute;right:6px;top:24px;transform:translateY(-50%);width:36px;height:36px;border:0;border-radius:50%;background:#F3ECDC;color:#0B1F3A;cursor:pointer;display:grid;place-items:center;padding:0}
.cn-bq button[hidden]{display:none}.cn-bq button svg{width:16px;height:16px}.cn-bq button:focus-visible{outline:3px solid #D9AE52;outline-offset:2px}
.cn-bq-res{margin:8px 4px 0;font:600 13.5px/1.3 var(--sans,system-ui,sans-serif);color:#5B6573;min-height:1.3em}
.cn-bq-res b{color:#0B1F3A}
.cn-bq-on .pj-pagina,.cn-bq-on .cg-pagina{display:block!important}
.cn-bq-on .pj-pags,.cn-bq-on .cg-pags,.cn-bq-on .fz-mas,.cn-bq-on .fz-cuenta{display:none!important}
.cn-bq-on .cn-bq-no{display:none!important}
mark.cn-bq-m{background:#FBE7B0;color:inherit;border-radius:3px;padding:0 1px}
:root[data-theme=dark] .cn-bq input{background:#121A28;border-color:#3A4558;color:#EDEFF3}:root[data-theme=dark] .cn-bq button{background:#243049;color:#EDEFF3}
:root[data-theme=dark] .cn-bq-res{color:#AAB3C2}:root[data-theme=dark] .cn-bq-res b{color:#fff}:root[data-theme=dark] mark.cn-bq-m{background:#6B5420;color:#fff}
/* 30-11-2026 (Germán, con captura: «debes alinear la Barra de Búsqueda horizontalmente» y «al clickear encima de la barra de búsqueda se
   expandirá, para visualizar el texto»). En proyectos, el carrusel de páginas (.pg-wrap) deja el buscador en su misma fila: ahí es una lupa
   del alto de los botones, alineada con ellos; al tocarla se abre a todo el ancho, arriba de la fila, y se cierra sola si queda vacía. */
.pg-wrap:has(>.cn-bq){flex-wrap:wrap;row-gap:10px}
.pg-wrap>.cn-bq{flex:0 0 auto;align-self:center;margin:0 8px 0 0;order:0}
.pg-wrap>.cn-bq~.pg-linea{flex:1 1 0%;min-width:0}
.pg-wrap>.cn-bq input{width:52px;min-height:52px;padding:0;color:transparent;cursor:pointer;transition:width .2s cubic-bezier(.2,.8,.2,1)}
.pg-wrap>.cn-bq input::placeholder{color:transparent}.pg-wrap>.cn-bq .cn-bq-lupa{left:16px;top:26px}
.pg-wrap>.cn-bq .cn-bq-res,.pg-wrap>.cn-bq button{display:none}
.pg-wrap>.cn-bq.cn-bq-abierta{flex:1 0 100%;order:-1;margin:0}
.pg-wrap>.cn-bq.cn-bq-abierta input{width:100%;padding:0 44px;color:var(--tinta,#0B1F3A);cursor:text}
.pg-wrap>.cn-bq.cn-bq-abierta input::placeholder{color:#7A8494}.pg-wrap>.cn-bq.cn-bq-abierta .cn-bq-res{display:block}
.pg-wrap>.cn-bq.cn-bq-abierta button:not([hidden]){display:grid}
:root[data-theme=dark] .pg-wrap>.cn-bq.cn-bq-abierta input{color:#EDEFF3}
@media (prefers-reduced-motion:reduce){.pg-wrap>.cn-bq input{transition:none}}
@media print{.cn-bq{display:none}}
.cn-sb{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.cn-sb-pie{display:flex;flex-direction:column;align-items:center;gap:8px;margin:18px 0 6px}
.cn-sb-pie .cn-sb-cuenta{margin:0}.cn-sb-pie .cn-sb-mas[hidden],.cn-sb-pie [hidden]{display:none}
@media print{.cn-sb{display:none}#subsidios .fz-card[hidden]{display:block!important}.cn-sb-pie{display:none}}
/* 13-12-2026 · Regla 296 (Germán, 19:23, eligió la opción B): «Temas del boletín» del Índice en dorado oscuro y un poco más grande */
.cn-et{font:800 14.5px var(--sans)!important;letter-spacing:.8px!important;color:#9A6F1E!important;margin:16px 2px 8px!important}
:root[data-theme=dark] .cn-et{color:#D9AE52!important}
</style>`;
const BUSCADOR_JS = `<script>(function(){var D=document,R=D.documentElement;if(window.__cnBq)return;window.__cnBq=1;
function en(){return /^en/i.test(R.lang||'')}
function nrm(t){return (t||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/\\s+/g,' ')}
var T={es:{pj:'Buscar proyecto: nombre, región, sector o empresa',sub:'Buscar subsidio: compra, arriendo, DS19, clase media…',fz:'Buscar fondo: Corfo, Sercotec, mujeres, tecnología…',cg:'Buscar votación: boletín, tema o parlamentario',
 n1:'1 resultado',nn:'{n} resultados',cero:'No encontré «{q}». Prueba con otra palabra.',borrar:'Borrar la búsqueda',etq:'Buscar en esta sección'},
 en:{pj:'Search projects: name, region, sector or company',sub:'Search housing subsidies: purchase, rent, middle class…',fz:'Search funds: Corfo, Sercotec, women, technology…',cg:'Search votes: bill number, topic or legislator',
 n1:'1 result',nn:'{n} results',cero:'No match for «{q}». Try another word.',borrar:'Clear the search',etq:'Search this section'}};
function tx(k,o){var t=(en()?T.en:T.es)[k];if(o)for(var x in o)t=t.replace('{'+x+'}',o[x]);return t}
var LUPA='<svg class="cn-bq-lupa" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="m16 16 4.5 4.5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>';
var EQX='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>';
var BQ=[];
function filtrosFondos(W){var F={};[].forEach.call(W.querySelectorAll('.fz-b[aria-pressed="true"]'),function(b){if(b.dataset.g&&b.dataset.g!=='todo')F[b.dataset.g]=b.dataset.v});return F}
function pasaFondos(c,F){return (!F.ab||c.dataset.ab==='1')&&(!F.tipo||c.dataset.tipo===F.tipo)&&(!F.tam||(' '+c.dataset.tam+' ').indexOf(' '+F.tam+' ')>=0)&&(!F.et||(' '+c.dataset.et+' ').indexOf(' '+F.et+' ')>=0)}
function quitarMarcas(el){[].forEach.call(el.querySelectorAll('mark.cn-bq-m'),function(m){var p=m.parentNode;p.replaceChild(D.createTextNode(m.textContent),m);p.normalize()})}
function marcar(el,ws){   // resalta las palabras buscadas en el título de cada resultado
 var t=el.querySelector('.pj-tit,.fz-tit,h4,.ley-tit,h5,strong');if(!t)return;quitarMarcas(t);
 var w=D.createTreeWalker(t,4),n,ns=[];while((n=w.nextNode()))ns.push(n);
 ns.forEach(function(n){var s=n.nodeValue,b=nrm(s),best=null;ws.forEach(function(x){var i=b.indexOf(x);if(i>=0&&(!best||i<best[0]))best=[i,x.length]});
  if(!best||nrm(s).length!==s.length)return;var m=D.createElement('mark');m.className='cn-bq-m';var a=n.splitText(best[0]);a.splitText(best[1]);m.textContent=a.nodeValue;a.parentNode.replaceChild(m,a)})}
function crear(W,tipo,items,antes,tog){
 if(!W||W.__cnBq)return;W.__cnBq=1;
 var box=D.createElement('div');box.className='cn-bq';box.setAttribute('role','search');box.setAttribute('data-no-tr','');box.setAttribute('translate','no');
 box.innerHTML=LUPA+'<input type="search" enterkeyhint="search" autocomplete="off" spellcheck="false"><button type="button" hidden>'+EQX+'</button><p class="cn-bq-res" aria-live="polite"></p>';
 (antes&&antes.parentNode===W?W.insertBefore(box,antes):antes?antes.parentNode.insertBefore(box,antes):W.insertBefore(box,W.firstChild));
 var inp=box.querySelector('input'),bx=box.querySelector('button'),res=box.querySelector('.cn-bq-res'),orig=null,reloj=0,prev='';
 var o={W:W,tipo:tipo,inp:inp,bx:bx,box:box,textos:function(){inp.placeholder=tx(tipo);inp.setAttribute('aria-label',tx('etq')+': '+tx(tipo));bx.setAttribute('aria-label',tx('borrar'));bx.title=tx('borrar')}};
 function buscar(){var q=inp.value.trim(),ws=nrm(q).split(' ').filter(function(x){return x.length>0});bx.hidden=!q;
  var L=items();
  if(!ws.length){if(orig){L.forEach(function(el,i){el.classList.remove('cn-bq-no');quitarMarcas(el);if(tipo==='fz'&&orig[i]!==undefined)el.hidden=orig[i]});orig=null}W.classList.remove('cn-bq-on');res.textContent='';prev='';return}
  if(!orig){orig=L.map(function(el){return el.hidden})}
  if(tog&&tog.getAttribute('aria-expanded')==='false')tog.click();   // votaciones plegadas: al buscar se abren solas
  W.classList.add('cn-bq-on');var F=tipo==='fz'?filtrosFondos(W):null,n=0;
  L.forEach(function(el){var ok=ws.every(function(x){return nrm(el.textContent).indexOf(x)>=0})&&(!F||pasaFondos(el,F));
   el.classList.toggle('cn-bq-no',!ok);if(tipo==='fz')el.hidden=!ok;if(ok){n++;marcar(el,ws)}else quitarMarcas(el)});
  res.innerHTML=n?'<b>'+(n===1?tx('n1'):tx('nn',{n:n}))+'</b>':'';if(!n)res.textContent=tx('cero',{q:q});
  if(q!==prev&&window.cnEv&&q.length>=3&&!prev)try{cnEv('buscar_'+tipo)}catch(e){}prev=q}
 inp.addEventListener('input',function(){clearTimeout(reloj);reloj=setTimeout(buscar,110)});
 inp.addEventListener('focus',function(){box.classList.add('cn-bq-abierta')});   // se abre al tocarla (en la fila de páginas parte como lupa)
 inp.addEventListener('blur',function(){setTimeout(function(){if(!inp.value.trim()&&D.activeElement!==inp)box.classList.remove('cn-bq-abierta')},150)});
 inp.addEventListener('keydown',function(e){if(e.key==='Escape'&&inp.value){inp.value='';buscar()}else if(e.key==='Enter'){e.preventDefault();inp.blur()}});
 bx.addEventListener('click',function(){inp.value='';buscar();inp.focus()});
 if(tipo==='fz')W.addEventListener('click',function(e){if(e.target.closest('.fz-b')&&inp.value.trim()){orig=null;setTimeout(buscar,0)}});
 o.textos();BQ.push(o)}
function montar(){
 var P=D.getElementById('pjw')||D.querySelector('.pj-bloque');
 if(P&&P.querySelector('article.pj'))crear(P,'pj',function(){return [].slice.call(P.querySelectorAll('article.pj'))},P.querySelector('.pj-pags'));
 var S=D.getElementById('subsidios');if(S&&S.querySelector('.fz-card'))crear(S,'sub',function(){return [].slice.call(S.querySelectorAll('.fz-card'))},S.querySelector('.fz-grid'));if(S&&S.querySelector('.fz-card'))subsMas(S);
 var F=D.getElementById('fondos');if(F&&F.querySelector('.fz-card'))crear(F,'fz',function(){return [].slice.call(F.querySelectorAll('.fz-card'))},F.querySelector('.fz-filtros')||F.querySelector('.fz-grid'));
 [].forEach.call(D.querySelectorAll('.cg-det'),function(C){var inn=C.querySelector('.cg-det-in')||C;if(!inn.querySelector('.ley')&&!inn.hasAttribute('data-cg-lazy'))return;   // regla 486: el detalle llega al abrirlo o al buscar
 
  var tg=D.querySelector('.cg-tog[aria-controls="'+C.id+'"]');   // el buscador va antes del botón «Ver todas las votaciones», a la vista aunque estén plegadas
  crear(inn,'cg',function(){return [].slice.call(inn.querySelectorAll('.ley'))},tg||inn.querySelector('.cg-pags'),tg)})}
// Regla 512 (22-12-2026, Germán 01:30: «Del listado de Subsidios habitacionales debes mostrar 6 de ellos y luego colocar debajo "Mostrar más"
// si el lector desea revisar más Subsidios... Y sobre la "Barra de búsqueda" falta colocar un botón de Activos y Cerrados»). Se ven 6
// fichas; «Mostrar más» suma 6 cada vez. Los botones Todos · Activos · Cerrados filtran (activo = todo lo que no dice Cerrado o
// Información general). Mientras se busca se ven todas las que calzan, respetando el filtro. En los 5 idiomas.
var SB={es:['Todos','Activos','Cerrados','Mostrar más','Mostrando {a} de {b}','No hay subsidios en este grupo.','Estado del subsidio'],
 en:['All','Open','Closed','Show more','Showing {a} of {b}','No subsidies in this group.','Subsidy status'],
 pt:['Todos','Ativos','Encerrados','Mostrar mais','Mostrando {a} de {b}','Não há subsídios neste grupo.','Situação do subsídio'],
 fr:['Tous','Ouverts','Fermés','Afficher plus','{a} sur {b} affichés','Aucune aide dans ce groupe.','État de l\\'aide'],
 de:['Alle','Offen','Geschlossen','Mehr anzeigen','{a} von {b} angezeigt','Keine Förderungen in dieser Gruppe.','Status der Förderung']};
function sbT(i){var l=(R.lang||'es').slice(0,2);return (SB[l]||SB.es)[i]}
function subsMas(S){if(S.__cnSm)return;S.__cnSm=1;var G=S.querySelector('.fz-grid');if(!G)return;var C=[].slice.call(G.querySelectorAll('.fz-card')),PASO=6,n=PASO,f='todo';
 var cerrado=function(c){var e=c.querySelector('.fz-est');return !!e&&e.classList.contains('fz-ce')};
 var bar=D.createElement('div');bar.className='fz-g cn-sb';bar.setAttribute('role','group');bar.setAttribute('data-no-tr','');bar.setAttribute('translate','no');
 bar.innerHTML=['todo','ab','ce'].map(function(k,i){return '<button type="button" class="vamb fz-b cn-sbb" data-sb="'+k+'" aria-pressed="'+(k==='todo')+'"></button>'}).join('');
 G.parentNode.insertBefore(bar,G);
 var pie=D.createElement('div');pie.className='cn-sb-pie';pie.setAttribute('data-no-tr','');pie.setAttribute('translate','no');
 pie.innerHTML='<p class="sub cn-sb-cuenta" aria-live="polite"></p><button type="button" class="vamb fz-mas cn-sb-mas"></button><p class="sub cn-sb-vacio" hidden></p>';G.parentNode.insertBefore(pie,G.nextSibling);
 var cu=pie.querySelector('.cn-sb-cuenta'),mas=pie.querySelector('.cn-sb-mas'),va=pie.querySelector('.cn-sb-vacio');
 function pasa(c){return f==='todo'||(f==='ce')===cerrado(c)}
 function pintar(){var busca=S.classList.contains('cn-bq-on'),L=C.filter(pasa),k=0;
  C.forEach(function(c){var ok=pasa(c);if(busca){c.hidden=!ok;return}c.hidden=!(ok&&k<n);if(ok)k++});
  var vis=Math.min(n,L.length);cu.textContent=busca?'':sbT(4).replace('{a}',vis).replace('{b}',L.length);cu.hidden=busca||!L.length;
  mas.hidden=busca||L.length<=n;mas.textContent=sbT(3)+' ('+Math.min(PASO,L.length-n)+')';va.textContent=sbT(5);va.hidden=!!L.length;
  [].forEach.call(bar.querySelectorAll('.cn-sbb'),function(b,i){b.textContent=sbT(i);b.setAttribute('aria-pressed',b.dataset.sb===f)});bar.setAttribute('aria-label',sbT(6))}
 bar.addEventListener('click',function(e){var b=e.target.closest('.cn-sbb');if(!b)return;f=b.dataset.sb;n=PASO;pintar();var q=S.querySelector('.cn-bq input');if(q&&q.value.trim())q.dispatchEvent(new Event('input'));try{window.cnEv&&cnEv('subsidios_'+f)}catch(x){}});
 mas.addEventListener('click',function(){var antes=n;n+=PASO;pintar();var c=C.filter(pasa)[antes];if(c){c.setAttribute('tabindex','-1');c.focus({preventScroll:true})}});
 S.addEventListener('input',function(){setTimeout(pintar,160)});
 D.addEventListener('cofrade-idioma',function(){setTimeout(pintar,0)});D.addEventListener('cofrade-idioma-listo',pintar);
 pintar()}
function idioma(){BQ.forEach(function(o){o.textos();if(o.inp.value)o.inp.dispatchEvent(new Event('input'))})}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',montar);else montar();
D.addEventListener('cofrade-idioma',idioma);D.addEventListener('cofrade-idioma-listo',idioma);D.addEventListener('cofrade-cg-listo',idioma);
})();</script>`;
