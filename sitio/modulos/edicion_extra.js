// 26-11-2026 · Tres mejoras de la edición pedidas por Germán con una revisión externa:
// 1) «Lo que mueve la aguja hoy»: «Abre cada edición con 5 balas ejecutivas ("Lo que mueve la aguja hoy")». El bloque «Las 3 del día»
//    pasa a llamarse así (la tarea de la mañana ahora escribe 5 balas: regla 49 de correcciones-vivas); las ediciones viejas, con 3,
//    también toman el título nuevo.
// 2) Secciones favoritas: «permite que cada lector elija sus secciones favoritas para leer o escuchar». Botón «Mis secciones»: se marcan
//    las que quiere; las demás se pliegan (una barra dice cuántas y las muestra con un toque) y la voz del diario se las salta. La
//    elección vive solo en este navegador (localStorage cn-favs): no se manda a ningún lado.
// 3) Compartir gráfico: «Pon un botón de "Compartir gráfico por WhatsApp / LinkedIn" en cada infografía (con tu logo y cofrad.es en la
//    imagen)». Cada gráfico lleva un botón que arma una imagen PNG con el título, el gráfico, el logo y «cofrad.es»: en el teléfono abre
//    el menú de compartir con la imagen (WhatsApp, LinkedIn, etc.); en el computador la descarga y ofrece WhatsApp y LinkedIn con el
//    enlace a ese gráfico.
const AGUJA_TITULO = "Lo que mueve la aguja hoy";
// 27-11-2026 (Germán: «Verifica que las traducciones a inglés se realicen correctamente!!», con captura: el título quedaba en español
// en la edición en inglés). Lo que agrega el sitio no está en el diccionario de la edición, así que va en los dos idiomas (cn-es / cn-en,
// fuera del traductor) y se muestra el que corresponde.
const BIL = (es, en) => `<span class="cn-es" lang="es" data-no-tr translate="no">${es}</span><span class="cn-en" lang="en" data-no-tr translate="no">${en}</span>`;
const AGUJA_EN = "What moves the needle today";
const AGUJA_REW = { element(e) { e.setInnerContent(BIL(AGUJA_TITULO, AGUJA_EN), { html: true }); } };
// 26-11-2026 (Germán: «todo esté respaldado con su fuente»): Indicadores y Feriados nombraban la fuente sin enlace; ahora la enlazan.
// Los enlaces van en un párrafo aparte: si se agregaran dentro del párrafo de la edición, el traductor ya no lo reconoce y queda en español.
const FUENTES_IND = { element(e) { e.after('<p class="fuente">' + BIL("Ver en la fuente:", "See the source:") + ' <a href="https://si3.bcentral.cl/siete" target="_blank" rel="noopener">' + BIL("Banco Central de Chile (Base de Datos Estadísticos)", "Central Bank of Chile (Statistics Database)") + '</a> · <a href="https://www.coinbase.com/price/bitcoin" target="_blank" rel="noopener">Coinbase</a></p>', { html: true }); } };
const FUENTES_FER = { element(e) { e.append('<p class="fuente">' + BIL("Fuentes:", "Sources:") + ' <a href="https://www.bcn.cl/leychile" target="_blank" rel="noopener">' + BIL("Biblioteca del Congreso Nacional (Ley 19.668 y Ley 20.983)", "Library of the National Congress of Chile (Laws 19,668 and 20,983)") + '</a> · <a href="https://www.feriados.cl" target="_blank" rel="noopener">feriados.cl</a> ' + BIL("(feriados extraordinarios) · feriados de otros países: calendarios oficiales de cada gobierno.", "(extraordinary holidays) · other countries: each government's official calendar.") + '</p>', { html: true }); } };
// 27-11-2026 (Germán, con captura de Efemérides: «Mucha precaución cuando en los textos de "Efemérides del día" aparezca la frase
// "en la imagen" dado que no hay imágenes adjuntas, por lo tanto, debes omitir esa frase o sino agregar la imagen correspondiente»).
// Las efemérides vienen de Wikipedia, que escribe «(en la imagen)» porque allá hay una foto al lado. Aquí no la hay: se quita la frase.
// Se quita en el navegador y no en el servidor: el traductor de la edición reconoce cada frase completa, así que antes de pasar
// a inglés se le devuelve el texto original y, ya traducido, se quita también «(pictured)» o «(in the image)».
// 07-12-2026 (regla 171, Germán: «Verifica que ningún texto quede sin traducción»): antes solo el inglés recuperaba la frase original;
// en portugués, francés y alemán el traductor veía el texto ya recortado, no lo reconocía y la efeméride quedaba en español. Ahora se
// guardan los nodos de texto originales; antes de cada traducción (window.__trPoner y el botón EN) se les devuelve la frase completa y,
// ya traducida, se quita la referencia a la imagen en el idioma que corresponda.
const SIN_IMAGEN_JS = "var RX=/\\s*\\((?:en la (?:imagen|foto|fotograf\\u00eda|ilustraci\\u00f3n)|a la (?:izquierda|derecha)|en el centro|imagen|foto|pictured|in the (?:image|picture|photo)|left|right|center"
  + "|na (?:imagem|foto)|\\u00e0 (?:esquerda|direita)|ao centro|sur (?:l'image|la photo)|en photo|\\u00e0 (?:gauche|droite)|au centre|ci-contre|im Bild|auf dem (?:Bild|Foto)|links|rechts|Mitte)\\)/gi;"
  + "try{var EN=window.__EN;if(EN&&typeof EN==='object')Object.keys(EN).forEach(function(k){var v=EN[k];if(typeof v==='string'&&/\\((?:pictured|in the (?:image|picture|photo))\\)/i.test(v))EN[k]=v.replace(/\\s*\\((?:pictured|in the (?:image|picture|photo))\\)/gi,'')})}catch(e){}"   // regla 540: el inglés trae su diccionario en la edición
  + "var LI=[].filter.call(D.querySelectorAll('section#efemerides li, section#efemerides p'),function(li){RX.lastIndex=0;return RX.test(li.textContent)});"
  + "function tx(li){var w=D.createTreeWalker(li,4),n,a=[];while(n=w.nextNode())a.push(n);return a}"
  + "function sin(t){return t.replace(RX,'')}"
  + "var Q=(location.search.match(/[?&]l=([a-z]{2})/)||[])[1],G=null;try{G=localStorage.getItem('cofrade-idioma')}catch(e){}var PEND=Q||G||'es';"
  + "var NS=[];LI.forEach(function(li){tx(li).forEach(function(n){RX.lastIndex=0;if(RX.test(n.nodeValue)){NS.push([n,n.nodeValue]);if(PEND==='es')n.nodeValue=sin(n.nodeValue)}})});"
  + "if(PEND!=='es')[2500,5000,9000].forEach(function(t){setTimeout(limpiar,t)});"
  + "var U=[];function deshacer(){U.forEach(function(x){if(x[0].isConnected&&x[0].nodeValue===x[2])x[0].nodeValue=x[1]});U=[]}"   // regla 540: lo recortado vuelve completo antes de cambiar de idioma
  + "function restaurar(){deshacer();NS.forEach(function(x){x[0].nodeValue=x[1]})}"
  + "var RXES=/\\s*\\((?:en la (?:imagen|foto|fotograf\\u00eda|ilustraci\\u00f3n)|a la (?:izquierda|derecha)|en el centro|imagen|foto)\\)/gi;"
  + "function vivos(){return [].filter.call(D.querySelectorAll('section#efemerides li, section#efemerides p'),function(li){RX.lastIndex=0;return RX.test(li.textContent)})}"   // regla 540: el traductor puede reemplazar los elementos
  + "function limpiar(){var es=/^es/.test(R.lang||'es');if(!es)return;vivos().forEach(function(li){tx(li).forEach(function(n){var v=n.nodeValue,w=v.replace(RX,function(m){RXES.lastIndex=0;return RXES.test(m)===es?'':m});if(w!==v){U.push([n,v,w]);n.nodeValue=w}})})}"
  + "function luego(){[60,400,1500,3500].forEach(function(t){setTimeout(limpiar,t)})}"
  + "function envolver(){var P=window.__trPoner;if(typeof P!=='function'||P.__sinImg)return;var N=function(){restaurar();var r=P.apply(this,arguments);luego();return r};N.__sinImg=1;window.__trPoner=N;"
  + "}"
  + "if(NS.length){envolver();setTimeout(envolver,0);D.addEventListener('DOMContentLoaded',envolver);window.addEventListener('load',envolver);"
  + "window.addEventListener('click',function(e){if(!(e.target&&e.target.closest&&e.target.closest('#btnIdioma')))return;restaurar();luego()},true);"
  + "D.addEventListener('cofrade-idioma-listo',function(){setTimeout(limpiar,0)})}"
  + "function graf(){if(!window.echarts)return;[].forEach.call(D.querySelectorAll('section#efemerides div.chart'),function(el){var c=echarts.getInstanceByDom(el);if(!c)return;var o=JSON.stringify(c.getOption());RX.lastIndex=0;if(RX.test(o)){RX.lastIndex=0;c.setOption(JSON.parse(o.replace(RX,'')))}})}"
  + "[800,3000].forEach(function(t){setTimeout(graf,t)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(graf,300)});";
// 27-11-2026 (Germán, con captura de Mar y mareas: «muestra un mensaje de alerta de Marejadas, sin embargo, en el gráfico no se
// aprecia ninguna marejada en los puertos!!»). El aviso vigente era de viento y marejadas locales en la Península Antártica, lejos
// de los puertos del gráfico, y la franja roja decía «Embarcaciones en puerto: trincar...» sin decir dónde. Ahora: la franja roja queda
// solo si el aviso toca la costa de los puertos de Chile; si es oceánico o antártico, pasa a ámbar y dice qué es, dónde y que los
// puertos del gráfico no tienen aviso. En los dos idiomas.
const MAREJADA_JS = "var sec=D.getElementById('mar');if(!sec)return;"
  + "var F=[].map.call(sec.querySelectorAll('.tabla tbody tr'),function(tr){var t=tr.querySelectorAll('td');function x(i){return t[i]?t[i].textContent.replace(/\\s+/g,' ').trim():''}return{tipo:x(0),sector:x(1),emi:x(2),vig:x(3)}});"
  // regla 327 (14-12-2026): una fila «hasta el 17-12» también está vigente (antes solo contaba «Vigente»; el aviso de Arica a Golfo de Arauco
  // quedaba fuera y la franja roja pasaba a ámbar diciendo «lejos de los puertos», lo contrario de la verdad)
  + "var tm=D.querySelector('time[datetime]'),hoy=tm?tm.getAttribute('datetime'):'';"
  + "function sigue(v){if(/vigente/i.test(v))return true;var m=/hasta el (\\d{1,2})-(\\d{1,2})/i.exec(v);if(!m||!hoy)return false;var y=+hoy.slice(0,4),mm=+m[2],dd=+m[1];if(mm<+hoy.slice(5,7)-6)y++;var f=y+'-'+('0'+mm).slice(-2)+'-'+('0'+dd).slice(-2);return f>=hoy}"
  + "var V=F.filter(function(f){return sigue(f.vig)});"
  + "var COSTA=/Arica|Iquique|Tocopilla|Mejillones|Antofagasta|Taltal|Chañaral|Caldera|Huasco|Coquimbo|Los Vilos|Valpara|Quintero|San Antonio|Constituci|Talcahuano|Concepci|Lebu|Arauco|Corral|Valdivia|Puerto Montt|Chilo|Castro|Quell|Ays|Chacabuco|Punta Arenas|Magallanes|Juan Fern|Golfo de Penas|Rapa Nui|Isla de Pascua|costa|litoral|caleta|bah[ií]a/i;"
  + "if(!V.length||V.some(function(f){return COSTA.test(f.sector)}))return;"
  + "var TIP={'Viento':'Wind','Marejadas':'Swell','Temporal':'Storm'};function tEn(t){return t.replace(/^Otro: /,'').replace(/Temporal en área oceánica/i,'Ocean-area storm').replace(/^(Viento|Marejadas|Temporal)$/,function(m){return TIP[m]})}"
  + "var es=V.map(function(f){return f.tipo.replace(/^Otro: /,'')+' en '+f.sector+' (emitido el '+f.emi+')'}).join('; '),en=V.map(function(f){return tEn(f.tipo)+' in '+f.sector+' (issued '+f.emi.replace(' a las ',' at ')+')'}).join('; ');"
  + "function esc(t){var d=D.createElement('div');d.textContent=t;return d.innerHTML}"
  + "var H='<span class=\"cn-es\" lang=\"es\"><b>Aviso vigente lejos de los puertos del gráfico.</b> '+esc(es)+'. Valparaíso, San Antonio, Talcahuano, Puerto Montt y Punta Arenas no tienen aviso de marejadas vigente. Si navegas en esa zona, revisa el aviso oficial de la Armada.</span>'"
  + "+'<span class=\"cn-en\" lang=\"en\"><b>Active notice far from the ports in the chart.</b> '+esc(en)+'. Valparaíso, San Antonio, Talcahuano, Puerto Montt and Punta Arenas have no active swell warning. If you sail in that area, check the Chilean Navy\\'s official notice.</span>';"
  + "var EST='background:rgba(201,161,74,.16);color:inherit;border:1px solid rgba(201,161,74,.6)';"
  + "[].forEach.call(D.querySelectorAll('section#mar p.alerta.roja, .alerta.roja[role=alert]'),function(b){if(!/marejad|swell/i.test(b.textContent))return;b.className=b.className.replace('roja','ambar');b.setAttribute('style',EST);b.setAttribute('data-no-tr','');b.setAttribute('translate','no');b.innerHTML=H})";
// Regla 327: la misma corrección corre apenas el navegador termina de leer «Mar y mareas», sin esperar el final de la página (9 MB),
// para que la franja no cambie a la vista unos segundos después.
const MAREJADA_TEMPRANO = "<script>(function(){var D=document;if(window.__cnMarT)return;window.__cnMarT=1;" + MAREJADA_JS + "})()</" + "script>";
const EXTRA_CSS = `<style>
.cn-en{display:none}html[lang^="en"] .cn-en{display:inline}html[lang^="en"] .cn-es{display:none}
.cn-gcw{display:flex;justify-content:flex-end;margin:8px 0 0}.cn-gc{display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:0 12px;border-radius:999px;border:1px solid rgba(201,161,74,.6);
background:rgba(251,248,242,.94);color:#1A1406;font:600 12.5px/1 var(--sans,system-ui);cursor:pointer;opacity:.9}
.cn-gc:hover,.cn-gc:focus-visible{opacity:1;outline:2px solid #C9A14A;outline-offset:2px}[data-theme=dark] .cn-gc{background:rgba(20,18,14,.9);color:#F4EEDF}
.cn-gc svg{width:15px;height:15px}.cn-gc-p{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:9999;display:flex;flex-wrap:wrap;gap:8px;align-items:center;
max-width:min(560px,94vw);padding:12px 14px;border-radius:16px;background:#1A1406;color:#F4EEDF;box-shadow:0 10px 30px rgba(0,0,0,.35);font:14px/1.3 var(--sans,system-ui)}
.cn-gc-p a,.cn-gc-p button{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:#F4EEDF;text-decoration:none;display:inline-flex;align-items:center;cursor:pointer;font:600 13px var(--sans,system-ui)}
.cn-gc-p a.oro{background:#C9A14A;color:#1A1406}
.cn-favb{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;margin:10px 0 0;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:inherit;font:600 14px var(--sans,system-ui);cursor:pointer}
.cn-fav{position:fixed;inset:auto 0 0 0;z-index:9998;max-height:78vh;overflow:auto;padding:18px 18px 22px;background:#FBF8F2;color:#1A1406;border-radius:20px 20px 0 0;box-shadow:0 -12px 40px rgba(0,0,0,.3)}
[data-theme=dark] .cn-fav{background:#17140F;color:#F4EEDF}.cn-fav h2{margin:0 0 4px;font-size:19px}.cn-fav p{margin:0 0 12px;font-size:13.5px;opacity:.8}
.cn-fav-l{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:6px 14px;margin:0 0 14px}.cn-fav-l label{display:flex;gap:10px;align-items:center;min-height:40px;font-size:15px;cursor:pointer}
.cn-fav-l input{width:20px;height:20px;accent-color:#C9A14A}.cn-fav-a{display:flex;flex-wrap:wrap;gap:10px}.cn-fav-a button{min-height:44px;padding:0 18px;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:inherit;font:600 14px var(--sans,system-ui);cursor:pointer}
.cn-fav-a .oro{background:#C9A14A;color:#1A1406}section.sec.cn-oculta{display:none}.cnb-caja.cn-oculta-bn{display:none}
.cn-ocultas{margin:14px 0;padding:12px 16px;border:1px dashed rgba(201,161,74,.7);border-radius:14px;font-size:14px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.cn-ocultas button{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:inherit;font:600 13px var(--sans,system-ui);cursor:pointer}
@media (prefers-reduced-motion:no-preference){.cn-fav,.cn-gc-p{animation:cnSube .22s cubic-bezier(.2,.8,.2,1)}}@keyframes cnSube{from{opacity:0;transform:translate(var(--tx,0),12px)}to{opacity:1;transform:translate(var(--tx,0),0)}}
.cn-gc-p{--tx:-50%}
.pega-cl{margin:8px 0 0;padding:8px 12px;border-radius:10px;background:rgba(201,161,74,.10);font-size:.95em;line-height:1.5}.pega-cl b{color:#8A6416}html[data-theme=dark] .pega-cl b{color:#D9AE52}
#cnIdx>li.cn-ix-li{position:relative}#cnIdx>li.cn-ix-li>a{padding-right:52px}.cn-oculta-sub{display:none!important}
.cn-ix-ojo{position:absolute;right:4px;top:50%;transform:translateY(-50%);width:44px;height:44px;display:grid;place-items:center;border:0;border-radius:12px;background:transparent;color:#B8892B;cursor:pointer}
.cn-ix-ojo:hover{background:rgba(201,161,74,.14)}.cn-ix-ojo:focus-visible{outline:2px solid #C9A14A;outline-offset:-2px}.cn-ix-ojo[aria-pressed=false]{color:#8B93A1}
#cnIdx>li.cn-ix-off>a{opacity:.48}#cnIdx>li.cn-ix-off>a span:last-child{text-decoration:line-through;text-decoration-thickness:1px}
.cn-ix-pie{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;justify-content:space-between;margin:10px 2px 4px;font-size:12.5px;line-height:1.45;opacity:.8}
/* 30-11-2026 (Germán): «alarga o extiende un poco más el "índice" (verticalmente) para poder visualizar mejor las secciones». En el celular
   la hoja ahora llega casi arriba (antes 85 % de la pantalla); queda una franja para tocar fuera y cerrar. */
@media (max-width:699px){#cnMenu .cn-hoja{max-height:calc(100vh - 28px);max-height:calc(100dvh - max(28px,env(safe-area-inset-top) + 14px))}}
.cn-ix-todas{min-height:36px;padding:0 14px;border-radius:999px;border:1px solid #C9A14A;background:transparent;color:inherit;font:600 12.5px var(--sans,system-ui);cursor:pointer}
/* 02-12-2026 (Germán, 05:14: «La sección "Lo que mueve la aguja hoy" actualmente tiene fondo blanco, y es un error, debería tener el
   mismo color de fondo del Newsletter»): la edición le daba el color de tarjeta (--card). Ahora es transparente, de día y de noche;
   se mantiene el filete dorado de la izquierda. */
section.tres{background:transparent!important}
</style>`;
// 07-12-2026 (regla 171, Germán: «Verifica que ningún texto quede sin traducción»): en Vuelos, la edición escribe al abrirla «A las HH:MM
// (al abrir el boletín)» y el aviso «estimado según el horario…» con JavaScript propio, siempre en español. Aquí se ponen en el idioma
// del lector y se devuelven al español si vuelve a él.
const HORA_VUELOS_JS = "var TX={en:['At {h} (when the bulletin was opened)','estimated from the schedule at {h} (time the bulletin was opened)','At {h} ({s})','edition time'],"
  + "pt:['\u00c0s {h} (ao abrir o boletim)','estimado pelo hor\u00e1rio \u00e0s {h} (hora em que o boletim foi aberto)','\\u00c0s {h} ({s})','hora da edi\\u00e7\\u00e3o'],"
  + "fr:['\u00c0 {h} (\u00e0 l’ouverture du bulletin)','estim\u00e9 d’apr\u00e8s l’horaire \u00e0 {h} (heure d’ouverture du bulletin)','\\u00c0 {h} ({s})','heure de l’\\u00e9dition'],"
  + "de:['Um {h} Uhr (beim \u00d6ffnen des Bulletins)','gesch\u00e4tzt nach Flugplan um {h} Uhr (Zeitpunkt, zu dem das Bulletin ge\u00f6ffnet wurde)','Um {h} Uhr ({s})','Redaktionsschluss']};"
  + "var C=/^A las (\\d\\d:\\d\\d) \\(([^()]+)\\)$/,A=/^A las (\\d\\d:\\d\\d) \\(al abrir el bolet\u00edn\\)$/,B=/^estimado seg\u00fan el horario a las (\\d\\d:\\d\\d) \\(hora en que se abri\u00f3 el bolet\u00edn\\)$/;"
  + "function poner(){var l=String(R.lang||'es').slice(0,2),t=TX[l];"
  + "[].forEach.call(D.querySelectorAll('.fv-pref'),function(e){var o=e.getAttribute('data-es')||e.textContent,m=o.match(A),c=m?null:o.match(C);if(!m&&!c)return;if(!e.hasAttribute('data-es'))e.setAttribute('data-es',o);var v=!t?o:m?t[0].replace('{h}',m[1]):t[2].replace('{h}',c[1]).replace('{s}',c[2]==='hora de la edici\\u00f3n'?t[3]:c[2]);if(e.textContent!==v)e.textContent=v});"
  + "[].forEach.call(D.querySelectorAll('[title^=\"estimado seg\u00fan el horario\"],[data-es-title]'),function(e){var o=e.getAttribute('data-es-title')||e.title,m=o.match(B);if(!m)return;if(!e.hasAttribute('data-es-title'))e.setAttribute('data-es-title',o);e.title=t?t[1].replace('{h}',m[1]):o})}"
  + "D.addEventListener('cofrade-idioma',function(){setTimeout(poner,50)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(poner,50)});"
  + "[1500,4000,8000].forEach(function(t){setTimeout(poner,t)});";
// 22-12-2026 04:17 (Germán, regla 522: «Aclarar esta línea a un color calipso, para que haga más contraste y sea visible»): en modo
// nocturno la línea «Mínima» del pronóstico 7 días (#gClima) pasa de azul claro a calipso brillante con un leve brillo. Solo ese gráfico:
// el mapa de colores nocturno de la edición se comparte con 53 gráficos y cambiarlo ahí podía dejar dos líneas del mismo color.
// Se envuelve setOption del gráfico, así sobrevive al cambio de ciudad y de modo claro u oscuro.
const CLIMA_MIN_JS = "var R=document.documentElement,CAL='#3FF0E5';"
  + "function osc(){return R.dataset.theme==='dark'}"
  + "function esMin(s){return s&&s.type==='line'&&/^(M[i\u00ed]n|Min)/i.test(String(s.name||''))}"
  + "function pinta(s){var o=osc(),c=o?CAL:'#2F6EA5';s.itemStyle=Object.assign({},s.itemStyle,{color:c});"
  + "s.lineStyle=Object.assign({},s.lineStyle,{color:c,width:o?3.5:3,shadowColor:o?'rgba(63,240,229,.55)':'rgba(0,0,0,0)',shadowBlur:o?8:0});return s}"
  + "function arreglar(op){try{var l=op&&op.series;if(l)(Array.isArray(l)?l:[l]).forEach(function(s){if(esMin(s))pinta(s)})}catch(e){}return op}"
  + "function enganchar(){var el=document.getElementById('gClima');if(!el||!window.echarts)return;var g=echarts.getInstanceByDom(el);if(!g)return;"
  + "if(!g.__cnCal){g.__cnCal=1;var so=g.setOption;g.setOption=function(op,a,b){return so.call(g,arreglar(op),a,b)}}"
  + "try{var cur=g.getOption(),ss=cur.series||[],u=ss.map(function(s){return esMin(s)?pinta({type:'line',name:s.name}):{}});"
  + "var hay=ss.some(function(s){return esMin(s)&&((s.lineStyle||{}).color!==(osc()?CAL:'#2F6EA5'))});if(hay)g.setOption({series:u})}catch(e){}}"
  + "enganchar();var n=0,t=setInterval(function(){enganchar();if(++n>200)clearInterval(t)},1500);"
  + "try{new MutationObserver(function(){setTimeout(enganchar,80)}).observe(R,{attributes:true,attributeFilter:['data-theme']})}catch(e){}";

const EXTRA_JS = `<script>(function(){var D=document,R=D.documentElement,en=function(){return R.lang==='en'};
(function(){/* 11-12-2026 (regla 205): los botones de idioma del libro pasan por /ir/libro-<idioma> para contar cuántos los tocan (Panel → Tus marcas) */
var L={V106832007C:'es',S106833653F:'en',L106834288T:'pt',J106962782I:'fr',Y106962747R:'de'};
[].forEach.call(D.querySelectorAll('a[href^="https://go.hotmart.com/"]'),function(a){var k=L[a.getAttribute('href').slice(23)];if(k)a.setAttribute('href','/ir/libro-'+k)})})();
(function(){${SIN_IMAGEN_JS}})();
(function(){${HORA_VUELOS_JS}})();
(function(){${MAREJADA_JS}})();
(function(){${GOBIERNO_JS}})();
(function(){${CLIMA_MIN_JS}})();
${NAVES_JS}
${PANORAMAS_JS}
/* --- 06-12-2026 00:01 (regla 166, Germán: «A la publicidad que aparece de "Caddie Golf" en la sección de "Deportes" agrégale al carrusel
   del banner la publicidad de mi Ebook "100 Historias de Éxito tras la adversidad" con el mismo diseño y los mismos efectos y transiciones»).
   El aviso de Caddie Golf de Deportes venía solo; se envuelve en el mismo carrusel de los otros avisos (.pub-banner: mismas clases, mismo
   fundido, mismos controles ‹ • • › ⏸, pausa con mouse, dedo o foco y «reducir movimiento») y se le suma la diapositiva del libro, copiada
   de la que la edición ya trae (sus 5 idiomas, la portada que se abre en grande y los botones de Hotmart). --- */
(function(){var cad=D.querySelector('#deportes aside.banner-caddie');if(!cad||cad.closest('.pub-banner'))return;
var lib=D.querySelector('.pub-banner .pub-slide.pub-libro');if(!lib)return;var ref=lib.closest('.pub-banner');
var bn=D.createElement('aside');bn.className='pub-banner pub-dep';bn.id='pubBannerDep';bn.setAttribute('aria-roledescription','carrusel');bn.setAttribute('aria-label','Avisos publicitarios');bn.setAttribute('data-seg',ref.getAttribute('data-seg')||'8');
var pista=D.createElement('div');pista.className='pub-pista';
var s1=D.createElement('div');s1.className='pub-slide pub-caddie on';s1.setAttribute('role','group');s1.setAttribute('aria-roledescription','aviso');s1.setAttribute('aria-label','1 de 2: Caddie Golf');s1.setAttribute('aria-hidden','false');
cad.parentNode.insertBefore(bn,cad);s1.appendChild(cad);
var s2=lib.cloneNode(true);s2.classList.remove('on');s2.setAttribute('aria-label','2 de 2: libro 100 Historias de Éxito tras la Adversidad');s2.setAttribute('aria-hidden','true');
[].forEach.call(s2.querySelectorAll('[id]'),function(x){x.removeAttribute('id')});
pista.appendChild(s1);pista.appendChild(s2);bn.appendChild(pista);
var c=D.createElement('div');c.className='pub-ctrl';c.innerHTML='<button type="button" class="pub-prev" aria-label="Aviso anterior">‹</button><button type="button" class="pub-dot" aria-label="Ver aviso 1" aria-current="true" data-i="0"></button><button type="button" class="pub-dot" aria-label="Ver aviso 2" aria-current="false" data-i="1"></button><button type="button" class="pub-next" aria-label="Aviso siguiente">›</button><button type="button" class="pub-pausa" aria-label="Pausar el carrusel" aria-pressed="false">⏸</button>';
bn.appendChild(c);
var dl0=ref.querySelector('.dlg-libro'),dl=dl0?dl0.cloneNode(true):null;if(dl){dl.removeAttribute('id');if(dl.close&&dl.open)dl.close();bn.appendChild(dl)}
var RM=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches,sl=[s1,s2],dots=[].slice.call(c.querySelectorAll('.pub-dot')),i=0,pausa=!!RM,sobre=false,vis=true,seg=Math.max(5,+bn.getAttribute('data-seg')||8)*1000,bp=c.querySelector('.pub-pausa');
s2.inert=true;
function marca(){bp.setAttribute('aria-pressed',pausa);bp.textContent=pausa?'▶':'⏸';bp.setAttribute('aria-label',pausa?'Reanudar el carrusel':'Pausar el carrusel')}marca();
function ir(k){i=(k+sl.length)%sl.length;sl.forEach(function(s,j){var on=j===i;s.classList.toggle('on',on);s.setAttribute('aria-hidden',on?'false':'true');s.inert=!on});dots.forEach(function(d,j){d.setAttribute('aria-current',j===i?'true':'false')})}
setInterval(function(){if(!pausa&&!sobre&&vis&&!D.hidden&&!window.__imp)ir(i+1)},seg);
bn.addEventListener('mouseenter',function(){sobre=true});bn.addEventListener('mouseleave',function(){sobre=false});
bn.addEventListener('focusin',function(){sobre=true});bn.addEventListener('focusout',function(){sobre=false});
bn.addEventListener('touchstart',function(){sobre=true;clearTimeout(bn._t);bn._t=setTimeout(function(){sobre=false},8000)},{passive:true});
c.querySelector('.pub-prev').addEventListener('click',function(){ir(i-1)});c.querySelector('.pub-next').addEventListener('click',function(){ir(i+1)});
dots.forEach(function(d){d.addEventListener('click',function(){ir(+d.getAttribute('data-i'))})});bp.addEventListener('click',function(){pausa=!pausa;marca()});
if('IntersectionObserver' in window)new IntersectionObserver(function(es){es.forEach(function(x){vis=x.isIntersecting})}).observe(bn);
if(dl){var im=dl.querySelector('.libro-grande'),cerrar=function(){if(dl.close)dl.close();else dl.removeAttribute('open')};
 [].forEach.call(s2.querySelectorAll('.libro-abrir'),function(b){b.addEventListener('click',function(){var t=[].slice.call(b.querySelectorAll('img')).filter(function(x){return x.offsetParent!==null})[0]||b.querySelector('img');if(!t||!im)return;
  im.src=t.currentSrc||t.src;im.alt=t.alt;if(dl.showModal)dl.showModal();else dl.setAttribute('open','')})});
 var lc=dl.querySelector('.libro-cerrar');if(lc)lc.addEventListener('click',cerrar);dl.addEventListener('click',function(ev){if(ev.target===dl||ev.target===im)cerrar()})}
})();
function ev(n){try{window.cnEv&&cnEv(n)}catch(e){}}
/* --- 30-11-2026: la entrada del Índice decía «Portada · Las 3 del día»; el bloque ahora trae 5 balas y se llama «Lo que mueve la aguja hoy» --- */
var ini=D.querySelector('#cnIdx a[data-id="cnInicio"] span:last-child');if(ini){ini.setAttribute('data-no-tr','');ini.setAttribute('translate','no');ini.innerHTML='<span class="cn-es">Lo que mueve la aguja hoy</span><span class="cn-en">What moves the needle today</span>'}
/* --- «Descargar PDF»: desde el 10-12-2026 lo atiende modulos/pdf_medida.js (regla 187), en el <head>, antes que nadie. --- */
/* --- Lo que mueve la aguja hoy: se cuenta cuando se ve --- */
var ag=D.querySelector('section.tres');if(ag&&'IntersectionObserver' in window){var io0=new IntersectionObserver(function(es){if(es[0].isIntersecting){ev('aguja_vista');io0.disconnect()}},{threshold:.5});io0.observe(ag)}
/* --- Secciones favoritas --- */
var secs=[].slice.call(D.querySelectorAll('.hoja section.sec[id]')).filter(function(s){return s.querySelector('h2')});
function nombre(s){return s.querySelector('h2').textContent.replace(/^\\s*\\d{1,2}\\.\\s*/,'').trim()}
function leer(){try{var v=JSON.parse(localStorage.getItem('cn-favs')||'null');return Array.isArray(v)&&v.length?v:null}catch(e){return null}}
/* 05-12-2026 05:07 (Germán: «en el "Indice" cada item tenga al costado derecho el icono de un ojo para habilitarlo u ocultarlo, y no únicamente
   los temas principales»): cada tema dentro de una sección (y «Lo que mueve la aguja hoy») también se oculta. Memoria propia: cn-subs-ocultos. */
function leerSubs(){try{var v=JSON.parse(localStorage.getItem('cn-subs-ocultos')||'[]');return Array.isArray(v)?v:[]}catch(e){return []}}
function guardarSubs(v){try{if(v.length)localStorage.setItem('cn-subs-ocultos',JSON.stringify(v));else localStorage.removeItem('cn-subs-ocultos')}catch(e){}}
function elSub(id){return id==='cnInicio'?ag:D.getElementById(id)}
function aplicarSubs(){var o=leerSubs(),n=0;[].forEach.call(D.querySelectorAll('.cn-oculta-sub'),function(e){e.classList.remove('cn-oculta-sub')});
 o.forEach(function(id){var e=elSub(id);if(e){e.classList.add('cn-oculta-sub');n++}});return n}
function limpiarTodo(){try{localStorage.removeItem('cn-favs');localStorage.removeItem('cn-subs-ocultos')}catch(e){}}
/* 05-12-2026 22:19 (regla 163, Germán con capturas en francés y alemán: el botón decía «Mis secciones»): textos de «Mis secciones» en los 5 idiomas,
   sin depender del traductor automático, y se repintan al cambiar de idioma. */
var FV={es:{ms:'Mis secciones',p:'Marca lo que quieres leer o escuchar. Lo demás se pliega y la voz se lo salta. Queda guardado solo en este aparato.',g:'Guardar',t:'Todas',c:'Cerrar',o:'Ocultas por tu elección: ',v:'Mostrar todas',y:' y ',s1:' sección',s2:' secciones',t1:' tema',t2:' temas'},
 en:{ms:'My sections',p:'Pick what you want to read or listen to. The rest folds away; the voice skips it. Saved only on this device.',g:'Save',t:'All',c:'Close',o:'Hidden by your choice: ',v:'Show all',y:' and ',s1:' section',s2:' sections',t1:' topic',t2:' topics'},
 pt:{ms:'Minhas seções',p:'Marque o que você quer ler ou ouvir. O resto se recolhe e a voz o pula. Fica salvo só neste aparelho.',g:'Salvar',t:'Todas',c:'Fechar',o:'Ocultas por sua escolha: ',v:'Mostrar todas',y:' e ',s1:' seção',s2:' seções',t1:' tema',t2:' temas'},
 fr:{ms:'Mes rubriques',p:'Cochez ce que vous voulez lire ou écouter. Le reste se replie et la voix le saute. Enregistré uniquement sur cet appareil.',g:'Enregistrer',t:'Toutes',c:'Fermer',o:'Masquées selon votre choix : ',v:'Tout afficher',y:' et ',s1:' rubrique',s2:' rubriques',t1:' thème',t2:' thèmes'},
 de:{ms:'Meine Rubriken',p:'Markieren Sie, was Sie lesen oder hören möchten. Der Rest wird eingeklappt und die Stimme überspringt ihn. Nur auf diesem Gerät gespeichert.',g:'Speichern',t:'Alle',c:'Schließen',o:'Nach Ihrer Wahl ausgeblendet: ',v:'Alle anzeigen',y:' und ',s1:' Rubrik',s2:' Rubriken',t1:' Thema',t2:' Themen'}};
function fv(k){var l=(R.lang||'es').slice(0,2).toLowerCase();return (FV[l]||FV.es)[k]}
var barra=null;/* Regla 315 (14-12-2026, 00:01). Germán: si el lector oculta una sección con el ojo del Índice, también se oculta la imagen temática
   que la presenta (los banners «Placa de honor», .cnb-caja, van justo antes de su sección). Los avisos publicitarios no se tocan. */
function bnSync(){[].forEach.call(D.querySelectorAll('.cnb-caja'),function(b){var n=b.nextElementSibling;while(n&&/^(SCRIPT|STYLE|LINK|TEMPLATE)$/.test(n.tagName))n=n.nextElementSibling;
 var o=!!n&&(n.classList.contains('cn-oculta')||n.classList.contains('cn-oculta-sub'));b.classList.toggle('cn-oculta-bn',o)})}
function aplicar(){var f=leer(),n=0;secs.forEach(function(s){var o=!!f&&f.indexOf(s.id)<0;s.classList.toggle('cn-oculta',o);if(o)n++});var nt=aplicarSubs();bnSync();
if(barra){barra.remove();barra=null}if((n||nt)&&secs[0]){barra=D.createElement('div');barra.className='cn-ocultas';barra.setAttribute('data-no-tr','');barra.setAttribute('translate','no');barra.setAttribute('role','status');
var pzs=[];if(n)pzs.push(n+fv(n===1?'s1':'s2'));if(nt)pzs.push(nt+fv(nt===1?'t1':'t2'));
barra.innerHTML='<span>'+fv('o')+pzs.join(fv('y'))+'.</span><button type="button">'+fv('v')+'</button>';
barra.querySelector('button').onclick=function(){limpiarTodo();aplicar();if(typeof marcar==='function')marcar()};var t=ag||secs[0];t.parentNode.insertBefore(barra,t.nextSibling)}}
function abrir(){var f=leer(),c=D.createElement('div');c.className='cn-fav';c.setAttribute('role','dialog');c.setAttribute('aria-modal','true');c.setAttribute('aria-label',fv('ms'));
c.innerHTML='<h2>'+fv('ms')+'</h2><p>'+fv('p')+'</p><div class="cn-fav-l"></div><div class="cn-fav-a"><button type="button" class="oro" data-a="g">'+fv('g')+'</button><button type="button" data-a="t">'+fv('t')+'</button><button type="button" data-a="c">'+fv('c')+'</button></div>';c.setAttribute('data-no-tr','');c.setAttribute('translate','no');
var L=c.querySelector('.cn-fav-l');secs.forEach(function(s){var l=D.createElement('label'),i=D.createElement('input');i.type='checkbox';i.value=s.id;i.checked=!f||f.indexOf(s.id)>=0;l.appendChild(i);l.appendChild(D.createTextNode(nombre(s)));L.appendChild(l)});
function cerrar(){c.remove();D.removeEventListener('keydown',esc);if(b)b.focus()}function esc(e){if(e.key==='Escape')cerrar()}D.addEventListener('keydown',esc);
c.addEventListener('click',function(e){var a=e.target.getAttribute&&e.target.getAttribute('data-a');if(!a)return;if(a==='c')return cerrar();
if(a==='t'){[].forEach.call(L.querySelectorAll('input'),function(i){i.checked=true});return}
var v=[].filter.call(L.querySelectorAll('input'),function(i){return i.checked}).map(function(i){return i.value});try{if(!v.length||v.length===secs.length)localStorage.removeItem('cn-favs');else{localStorage.setItem('cn-favs',JSON.stringify(v));ev('favoritas_guardadas')}}catch(_){}aplicar();cerrar()});
D.body.appendChild(c);var p=c.querySelector('input');if(p)p.focus()}
var b=null;function rotFav(){if(b)b.textContent='☰ '+fv('ms')}
if(secs.length>3&&ag){b=D.createElement('button');b.type='button';b.className='cn-favb';b.setAttribute('data-no-tr','');b.setAttribute('translate','no');rotFav();b.onclick=abrir;ag.appendChild(b)}
aplicar();
D.addEventListener('cofrade-idioma',function(){setTimeout(function(){rotFav();if(barra)aplicar()},0)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(rotFav,80)});
/* --- 29-11-2026: el Índice flotante también muestra u oculta secciones (Germán: «en el mismo botón flotante del "Indice" el Lector
   pueda marcar qué secciones desea que estén visibles y cuáles desea ocultar»). Usa la misma memoria de «Mis secciones» (cn-favs):
   un solo dueño del dato, la voz se salta lo oculto y la barra «Ocultas por tu elección» sigue igual. --- */
var IX=D.getElementById('cnIdx');
var OJO_SI='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
var OJO_NO='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3l18 18M10.6 5.1A10.9 10.9 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6C3.8 8.4 2 12 2 12s3.6 7 10 7a10.6 10.6 0 0 0 5.4-1.5M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
function esSec(id){for(var i=0;i<secs.length;i++)if(secs[i].id===id)return secs[i];return null}
function guardarFavs(v){try{if(!v.length||v.length===secs.length)localStorage.removeItem('cn-favs');else localStorage.setItem('cn-favs',JSON.stringify(v))}catch(e){}}
function cambiar(id){var f=leer()||secs.map(function(s){return s.id}),i=f.indexOf(id);
 if(i>=0){if(f.length<=1)return;f.splice(i,1);ev('indice_oculta')}else{f.push(id);ev('indice_muestra')}
 guardarFavs(f);aplicar();marcar()}
function mostrar(id){var f=leer();if(!f||f.indexOf(id)>=0)return;f.push(id);guardarFavs(f);aplicar();marcar()}
var pie=null;
function ojo(li,attr,id,vis,nom){li.classList.add('cn-ix-li');li.classList.toggle('cn-ix-off',!vis);var bt=li.querySelector('.cn-ix-ojo');
 if(!bt){bt=D.createElement('button');bt.type='button';bt.className='cn-ix-ojo';bt.setAttribute('data-no-tr','');bt.setAttribute('translate','no');li.appendChild(bt)}
 bt.setAttribute(attr,id);bt.setAttribute('aria-pressed',vis?'true':'false');bt.innerHTML=vis?OJO_SI:OJO_NO;
 var OM={en:['Hide ','Show '],pt:['Ocultar ','Mostrar '],fr:['Masquer ','Afficher '],de:['Ausblenden: ','Einblenden: ']}[String(R.lang||'').slice(0,2)]||['Ocultar ','Mostrar '];var t=(vis?OM[0]:OM[1])+nom;bt.setAttribute('aria-label',t);bt.title=t}
function nomLi(a){var x=a.querySelector('span:last-child')||a;return (x.textContent||'').trim()}
function marcar(){if(!IX)return;aplicarSubs();bnSync();var f=leer(),so=leerSubs(),oc=0,dueno=null;
 [].forEach.call(IX.children,function(li){var a=li.querySelector('a[data-id]');if(!a)return;var id=a.getAttribute('data-id');
  if(li.classList.contains('cn-sub')||id==='cnInicio'){if(!elSub(id))return;var hid=so.indexOf(id)>=0,padre=id!=='cnInicio'&&!!dueno&&!!f&&f.indexOf(dueno)<0;if(hid)oc++;
   ojo(li,'data-sub',id,!hid&&!padre,nomLi(a));li.setAttribute('data-padre',id==='cnInicio'?'':(dueno||''));return}
  var s=esSec(id);dueno=s?id:null;if(!s)return;var vis=!f||f.indexOf(id)>=0;if(!vis)oc++;ojo(li,'data-sec',id,vis,nombre(s))});
 if(!pie){pie=D.createElement('div');pie.className='cn-ix-pie';pie.setAttribute('data-no-tr','');pie.setAttribute('translate','no');IX.parentNode.insertBefore(pie,IX.nextSibling)}
 pie.innerHTML='<span>'+(en()?'Tap the eye to hide or show a section or topic. Saved on this device.':'Toca el ojo para ocultar o mostrar una sección o un tema. Queda guardado en este aparato.')+'</span>'
  +(oc?'<button type="button" class="cn-ix-todas">'+(en()?'Show all ('+oc+' hidden)':'Mostrar todas ('+oc+' ocultas)')+'</button>':'')}
if(IX){marcar();
 IX.addEventListener('click',function(e){var bt=e.target.closest&&e.target.closest('.cn-ix-ojo');
  if(bt&&bt.hasAttribute('data-sub')){e.preventDefault();e.stopPropagation();var sid=bt.getAttribute('data-sub'),o=leerSubs(),k=o.indexOf(sid),pd=bt.parentNode.getAttribute('data-padre'),fv=leer();
   if(pd&&fv&&fv.indexOf(pd)<0){if(k>=0)o.splice(k,1);guardarSubs(o);mostrar(pd)}else{if(k>=0){o.splice(k,1);ev('indice_muestra_tema')}else{o.push(sid);ev('indice_oculta_tema')}guardarSubs(o)}
   aplicar();marcar();var nb2=IX.querySelector('.cn-ix-ojo[data-sub="'+sid+'"]');if(nb2)nb2.focus();return}
  if(bt){e.preventDefault();e.stopPropagation();cambiar(bt.getAttribute('data-sec'));var nb=IX.querySelector('.cn-ix-ojo[data-sec="'+bt.getAttribute('data-sec')+'"]');if(nb)nb.focus();return}
  var a=e.target.closest&&e.target.closest('a[data-id]');if(!a)return;var aid=a.getAttribute('data-id'),os=leerSubs(),ks=os.indexOf(aid);if(ks>=0){os.splice(ks,1);guardarSubs(os);aplicar()}
  var el=elSub(aid),s=el&&el.closest&&el.closest('section.sec[id]');if(s&&esSec(s.id))mostrar(s.id)},true);
 IX.parentNode.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.cn-ix-todas')){limpiarTodo();aplicar();marcar()}});
 setTimeout(aplicarSubs,1500);setTimeout(aplicarSubs,5000);
 var fb=D.getElementById('cnFab');if(fb)fb.addEventListener('click',function(){setTimeout(marcar,0)});
 D.addEventListener('cofrade-idioma',function(){setTimeout(marcar,0)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(marcar,60)});
 D.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.cn-ocultas button,.cn-fav [data-a]'))setTimeout(marcar,0)})}
var SUP={'Laboratorio':'Laboratory','En animales':'In animals','Ensayo clínico':'Clinical trial','Aprobado':'Approved','En uso clínico':'In clinical use'};var SUPL={pt:{'Laboratorio':'Laboratório','En animales':'Em animais','Ensayo clínico':'Ensaio clínico','Aprobado':'Aprovado','En uso clínico':'Em uso clínico'},fr:{'Laboratorio':'Laboratoire','En animales':'Chez l\\'animal','Ensayo clínico':'Essai clinique','Aprobado':'Approuvé','En uso clínico':'En usage clinique'},de:{'Laboratorio':'Labor','En animales':'Im Tierversuch','Ensayo clínico':'Klinische Studie','Aprobado':'Zugelassen','En uso clínico':'Klinisch im Einsatz'}};var MES_ES=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'],MES_EN=['January','February','March','April','May','June','July','August','September','October','November','December'];function sup(){var e=en();[].forEach.call(D.querySelectorAll('svg text'),function(t){var o=t.__cnO;if(o==null){o=t.textContent.trim();if(!SUP[o])return;t.__cnO=o}var L2=SUPL[String(R.lang||'').slice(0,2)];t.textContent=e?SUP[o]:L2&&L2[o]?L2[o]:o});if(!window.echarts||!echarts.getInstanceByDom)return;[].forEach.call(D.querySelectorAll('div.chart[id]'),function(el){var c=echarts.getInstanceByDom(el);if(!c)return;var op=c.getOption(),hay=false;(op.series||[]).forEach(function(s){var ma=s.markArea;if(!ma||!ma.data)return;ma.data.forEach(function(p){var x=Array.isArray(p)?p[0]:p;if(!x||typeof x.name!=='string')return;var i=MES_ES.indexOf(x.name),j=MES_EN.indexOf(x.name);if(e&&i>=0){x.name=MES_EN[i];hay=true}else if(!e&&j>=0){x.name=MES_ES[j];hay=true}})});if(hay)c.setOption({series:op.series.map(function(s){return{markArea:s.markArea}})})})}function rot(){rotFav();aplicar();rotGc();try{sup()}catch(x){}}D.addEventListener('cofrade-idioma',function(){setTimeout(rot,30)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(rot,0)});
/* --- Compartir gráfico --- */
var ICO='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>';
function titulo(el){var c=el.closest('.card,.chart-wrap,figure,section');var h=c&&c.querySelector('h3,h2,figcaption');return ((h&&h.textContent)||el.getAttribute('aria-label')||'Gráfico de Cofrade News').replace(/\\s+/g,' ').trim().slice(0,90)}
function img(src){return new Promise(function(ok,no){var i=new Image();i.onload=function(){ok(i)};i.onerror=no;i.src=src})}
function svgUrl(el){var s=el.querySelector('svg');if(!s)return null;var c=s.cloneNode(true),r=s.getBoundingClientRect();c.setAttribute('xmlns','http://www.w3.org/2000/svg');c.setAttribute('width',Math.round(r.width));c.setAttribute('height',Math.round(r.height));
return {u:URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(c)],{type:'image/svg+xml;charset=utf-8'})),w:r.width,h:r.height}}
function armar(el){var t=titulo(el),fecha=(location.pathname.match(/\\d{4}-\\d{2}-\\d{2}/)||[''])[0];var inst=window.echarts&&echarts.getInstanceByDom&&echarts.getInstanceByDom(el),src,w,h;
if(inst){src=inst.getDataURL({type:inst.getDom().querySelector('svg')?'svg':'png',pixelRatio:2,backgroundColor:'#FBF8F2'});w=inst.getWidth();h=inst.getHeight()}else{var s=svgUrl(el);if(!s)return Promise.reject();src=s.u;w=s.w;h=s.h}
return Promise.all([img(src),img('/logo-claro.webp').catch(function(){return null})]).then(function(r){var g=r[0],lg=r[1],W=1200,esc=(W-60)/Math.max(1,w),gh=Math.round(h*esc),H=gh+200;
var cv=D.createElement('canvas');cv.width=W;cv.height=H;var x=cv.getContext('2d');x.fillStyle='#FBF8F2';x.fillRect(0,0,W,H);x.fillStyle='#C9A14A';x.fillRect(0,0,W,8);
x.fillStyle='#1A1406';x.font='700 42px Georgia,serif';x.fillText(t,30,68,W-60);x.drawImage(g,30,100,W-60,gh);
x.fillStyle='#1A1406';x.fillRect(0,H-74,W,74);var lx=30;if(lg){var lh=54,lw=lg.width*lh/lg.height;x.drawImage(lg,30,H-64,lw,lh);lx+=lw+14}x.fillStyle='#C9A14A';x.font='700 30px Georgia,serif';x.textAlign='left';x.fillText('Cofrade News',lx,H-27);
x.fillStyle='#F4EEDF';x.font='600 28px system-ui,sans-serif';x.textAlign='right';x.fillText('www.cofrad.es'+(fecha?' · '+fecha.split('-').reverse().join('-'):''),W-30,H-27);
return new Promise(function(ok){cv.toBlob(function(b){ok({b:b,t:t})},'image/png')})})}
function panel(url,t,blob){var p=D.createElement('div');p.className='cn-gc-p';p.setAttribute('role','dialog');var E=encodeURIComponent,d=URL.createObjectURL(blob);
p.innerHTML='<span>'+(blob.size?(en()?'Image ready:':'Imagen lista:'):(en()?'Share the link:':'Comparte el enlace:'))+'</span>'+(blob.size?'<a class="oro" download="cofrade-news-grafico.png" href="'+d+'">'+(en()?'Download':'Descargar')+'</a>':'')+'<a target="_blank" rel="noopener" href="https://wa.me/?text='+E(t+' · '+url)+'">WhatsApp</a><a target="_blank" rel="noopener" href="https://www.linkedin.com/sharing/share-offsite/?url='+E(url)+'">LinkedIn</a><button type="button">✕</button>';
p.querySelector('button').onclick=function(){p.remove()};D.body.appendChild(p);setTimeout(function(){if(p.isConnected)p.remove()},30000)}
function compartir(el,bt){bt.disabled=true;var url=location.origin+location.pathname+'?utm_source=grafico'+(el.id?'#'+el.id:'');
armar(el).then(function(r){var f=new File([r.b],'cofrade-news-grafico.png',{type:'image/png'});ev('compartir_grafico');
if(navigator.canShare&&navigator.canShare({files:[f]}))return navigator.share({files:[f],title:r.t,text:r.t+' · '+url}).catch(function(){});panel(url,r.t,r.b)})
.catch(function(){panel(url,titulo(el),new Blob([]))}).finally(function(){bt.disabled=false})}
function principal(el){if(/\d$/.test(el.id)||el.closest('table,li,.cg-panel,.monedas'))return false;var c=el.closest('.card,section');return !c||c.querySelector('div.chart[id]')===el}
// 11-12-2026 (regla 199): el botón decía «Compartir gráfico» en portugués, francés y alemán (solo conocía el inglés) y no se
// rotulaba de nuevo al cambiar de idioma. Ahora usa el idioma de la página en los 5 idiomas y se vuelve a rotular con cada cambio.
var GC_T={es:'Compartir gráfico',en:'Share chart',pt:'Compartilhar gráfico',fr:'Partager le graphique',de:'Grafik teilen'};
function gcT(){var k=String(R.lang||'es').slice(0,2).toLowerCase();return GC_T[k]||GC_T.es}
function rotUno(bt){var t=gcT();bt.innerHTML=ICO+t;bt.setAttribute('aria-label',t+': '+titulo(bt.__el))}
function rotGc(){[].forEach.call(D.querySelectorAll('.cn-gc'),function(bt){if(bt.__el)rotUno(bt)})}
D.addEventListener('cofrade-idioma',function(){setTimeout(rotGc,60)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(rotGc,120)});
// 27-11-2026 (Germán, Sismos: «la tabla con la información detallada debe aparecer al costado derecho... al lado del Mapa»): el botón
// no puede quedar como tercera pieza de una grilla de dos columnas (empujaba la tabla abajo); en ese caso va debajo de la grilla.
function botones(){[].forEach.call(D.querySelectorAll('div.chart[id]'),function(el){if(el.getAttribute('data-gc')||!principal(el))return;var r=el.getBoundingClientRect();if(r.width<240||r.height<160)return;
el.setAttribute('data-gc','1');var w=D.createElement('div');w.className='cn-gcw';var bt=D.createElement('button');bt.type='button';bt.className='cn-gc';
bt.setAttribute('data-no-tr','');bt.setAttribute('translate','no');bt.__el=el;rotUno(bt);bt.onclick=function(){compartir(el,bt)};w.appendChild(bt);var pa=el.parentElement,dp=pa?getComputedStyle(pa).display:'';(/grid|flex/.test(dp)&&pa.parentElement?pa:el).insertAdjacentElement('afterend',w)})}
if('IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){botones();}})},{rootMargin:'200px'});[].forEach.call(D.querySelectorAll('div.chart[id]'),function(el){io.observe(el)})}else botones();
})()</script>`;

// 30-11-2026 (Opción A): PDF resumen de cada edición, que GitHub deja en el release resumen-AAAA-MM (flujo «Edición segura y PDF
// resumen»). El sitio lo pasa tal cual (sin procesarlo) y lo guarda 1 hora en la caché. Si aún no está, 404 y el botón imprime.
async function pdfResumen(f, ctx) {
  const url = `https://github.com/germanperey/cofrade-datos/releases/download/resumen-${f.slice(0, 7)}/Cofrade-News-${f}-resumen.pdf`;
  const clave = new Request(`https://cache.cofrad.es/resumen-pdf/${f}`);
  const guardada = await caches.default.match(clave);
  if (guardada) return guardada;
  const r = await fetch(url, { redirect: "follow", headers: { "User-Agent": "CofradeNews/1.0 (+https://www.cofrad.es)" } }).catch(() => null);
  if (!r || !r.ok) return new Response("El PDF resumen de esta edición todavía no está listo.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
  const resp = new Response(r.body, { status: 200, headers: { "Content-Type": "application/pdf", "Content-Disposition": `inline; filename="Cofrade-News-${f}-resumen.pdf"`, "Cache-Control": "public, max-age=3600", "X-Robots-Tag": "noindex" } });
  if (ctx && ctx.waitUntil) ctx.waitUntil(caches.default.put(clave, resp.clone()));
  return resp;
}
