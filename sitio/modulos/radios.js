// 29-11-2026 · Piloto «Radios de noticias» (Germán: «avanza con los pasos 1 y 2» y «al seleccionar alguna de ellas pueda elegir el
// usuario, mediante un selector, seguir escuchando con la Red de Internet o por "señal de antena"... cuando se cortan o caen las
// comunicaciones por un terremoto, incendio, huracán»).
// Lo que se puede y lo que no, verificado el 29-11-2026:
// · Ninguna página web puede encender la radio FM del teléfono. La única API web que lo hizo (WebFM, navigator.mozFMRadio) fue de
//   Firefox OS, sistema abandonado; los iPhone no traen radio FM. Por eso «Por antena» entrega el DIAL de cada radio en la ciudad del
//   lector, para sintonizarlo en una radio a pilas o la del auto (Senapred recomienda una radio a pilas en el kit de emergencia).
// · Cofrade News NO retransmite señales (ley 17.336, art. 69): el botón abre el reproductor oficial de cada radio en su propio sitio.
// · La página /radios queda guardada en el aparato (service worker, caché «cofrade-radios»): con la app instalada se abre sin internet.
// Fuentes de cada dato: la página oficial de cada radio, leída el 29-11-2026 (columna «fuente»). Lo que no se pudo verificar en una
// fuente oficial no entra (Bío Bío tiene más señales, pero su sitio publica estas 8; Carabineros no tiene reproductor web oficial).
// Excepciones declaradas en la página: el dial de ADN (Wikipedia) y de Carabineros (The Clinic), porque sus sitios no lo publican.
const RADIOS_REVISADO = "2026-11-29";
const RADIOS = [
  { id: "cooperativa", nombre: "Radio Cooperativa", vivo: "https://www.cooperativa.cl/radioenvivo/",
    fuente: "https://www.cooperativa.cl/noticias/corporativo/red-nacional/2018-03-16/231121.html",
    dial: { "Arica": "103.1 FM", "Iquique": "104.3 FM", "Calama": "102.5 FM", "Antofagasta": "91.1 FM", "Copiapó": "93.3 FM", "La Serena": "106.7 FM", "Coquimbo": "106.7 FM",
      "Ovalle": "94.9 FM", "Pichidangui": "104.3 FM", "Los Molles": "104.3 FM", "San Felipe": "93.3 FM", "Los Andes": "93.3 FM", "Valparaíso": "88.1 FM · 730 AM",
      "Viña del Mar": "88.1 FM · 730 AM", "Casablanca": "99.3 FM", "San Antonio": "93.3 FM", "Santiago": "93.3 FM", "Rancagua": "90.5 FM", "Curicó": "101.1 FM",
      "Talca": "94.9 FM", "Constitución": "91.1 FM", "Chillán": "98.1 FM", "Concepción": "680 AM", "Temuco": "103.1 FM · 640 AM", "Valdivia": "90.9 FM",
      "Osorno": "102.9 FM", "Puerto Montt": "105.3 FM", "Ancud": "97.3 FM · 99.9 FM", "Castro": "770 AM", "Puerto Aysén": "96.9 FM", "Coyhaique": "105.5 FM", "Punta Arenas": "104.3 FM" } },
  { id: "biobio", nombre: "Radio Bío Bío", vivo: "https://vivo.biobiochile.cl/player/?radio=santiago",
    vivoCiudad: { "Santiago": "santiago", "Valparaíso": "valparaiso", "Concepción": "concepcion", "Los Ángeles": "los angeles", "Temuco": "temuco", "Valdivia": "valdivia", "Osorno": "osorno", "Puerto Montt": "puerto montt" },
    fuente: "https://www.biobiochile.cl/",
    dial: { "Valparaíso": "94.5 FM", "Santiago": "99.7 FM", "Concepción": "98.1 FM", "Los Ángeles": "96.7 FM", "Temuco": "88.1 FM", "Valdivia": "88.9 FM", "Osorno": "106.5 FM", "Puerto Montt": "94.9 FM" } },
  { id: "agricultura", nombre: "Radio Agricultura", vivo: "https://www.radioagricultura.cl/en-vivo-3/",
    fuente: "https://www.radioagricultura.cl/page/frecuencias/",
    dial: { "Copiapó": "101.3 FM", "La Serena": "100.3 FM", "San Felipe": "102.3 FM", "Los Andes": "102.3 FM", "Valparaíso": "92.5 FM", "Santiago": "92.1 FM", "San Fernando": "99.1 FM",
      "Talca": "94.5 FM", "Concepción": "88.1 FM", "Los Ángeles": "100.5 FM", "Temuco": "103.9 FM", "Osorno": "91.1 FM", "Puerto Montt": "96.9 FM", "Coyhaique": "104.1 FM", "Punta Arenas": "98.7 FM" } },
  { id: "adn", nombre: "ADN Radio", vivo: "https://www.adnradio.cl/", fuente: "https://en.wikipedia.org/wiki/ADN_Radio", dial: { "Santiago": "91.7 FM" } },
  { id: "carabineros", nombre: "Radio Carabineros de Chile", vivo: "", fuente: "https://www.theclinic.cl/2022/11/08/exito-carabineros-de-chile-radio/", dial: { "Santiago": "98.1 FM" } },
];
// De norte a sur, para el selector de ciudad.
const RADIOS_CIUDADES = ["Arica", "Iquique", "Calama", "Antofagasta", "Copiapó", "La Serena", "Coquimbo", "Ovalle", "Pichidangui", "Los Molles", "San Felipe", "Los Andes",
  "Valparaíso", "Viña del Mar", "Casablanca", "San Antonio", "Santiago", "Rancagua", "San Fernando", "Curicó", "Talca", "Constitución", "Chillán", "Concepción",
  "Los Ángeles", "Temuco", "Valdivia", "Osorno", "Puerto Montt", "Ancud", "Castro", "Puerto Aysén", "Coyhaique", "Punta Arenas"];
const RB = (es, en) => `<span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span>`;

function radiosPagina() {
  const datos = JSON.stringify({ r: RADIOS.map(({ id, nombre, vivo, vivoCiudad, dial }) => ({ id, nombre, vivo, vivoCiudad: vivoCiudad || null, dial })), c: RADIOS_CIUDADES }).replace(/</g, "\\u003c");
  const fuentes = RADIOS.map((r) => `<a href="${esc(r.fuente)}" rel="noopener" target="_blank">${esc(r.nombre)}</a>`).join(" · ");
  const cuerpo = `<style>${RADIOS_CSS}</style><section class="rad" data-no-tr translate="no" style="border:0">
<span class="kicker">${RB("Radios de noticias · en vivo", "News radio · live")}</span>
<h1>${RB("Escucha las noticias por radio", "Listen to the news on the radio")}</h1>
<p class="lede">${RB("Las radios informativas de Chile, por internet o por su dial. Si se cae internet en un terremoto o un incendio, o si estás en la montaña, el desierto o navegando, cambia a «Por antena»: te mostramos la frecuencia de cada radio en tu ciudad.",
    "Chile's news radio stations, online or on the dial. If the internet goes down in an earthquake or a fire, or you are in the mountains, the desert or at sea, switch to «On the dial»: we show each station's frequency in your city.")}</p>
<div class="rad-ctl"><div class="rad-modo" role="radiogroup" aria-label="Cómo escuchar">
<button type="button" role="radio" aria-checked="true" data-modo="internet">${RB("Por internet", "Online")}</button>
<button type="button" role="radio" aria-checked="false" data-modo="antena">${RB("Por antena (sin internet)", "On the dial (no internet)")}</button></div>
<label class="rad-ciu">${RB("Tu ciudad", "Your city")} <select id="radCiudad">${RADIOS_CIUDADES.map((c) => `<option${c === "Santiago" ? " selected" : ""}>${esc(c)}</option>`).join("")}</select></label></div>
<div class="rad-aviso" id="radAviso" hidden><b>${RB("Sin conexión a internet.", "No internet connection.")}</b> ${RB("Te mostramos el dial de cada radio para que la sintonices.", "Here is each station's dial so you can tune in.")}</div>
<div class="rad-lista" id="radLista" aria-live="polite"></div>
<div class="rad-antena" id="radAntena" hidden><h2>${RB("Cómo escuchar sin internet", "How to listen without internet")}</h2><ul>
<li>${RB("En una <b>radio a pilas</b> o en la <b>radio del auto</b>. Senapred recomienda tener una radio a pilas en el kit de emergencia.", "On a <b>battery radio</b> or your <b>car radio</b>. Chile's emergency agency (Senapred) recommends a battery radio in every emergency kit.")}</li>
<li>${RB("Algunos teléfonos Android traen radio FM: abre su app de radio y conecta audífonos con cable, que hacen de antena. Los iPhone no tienen radio FM.", "Some Android phones include an FM radio: open its radio app and plug in wired headphones, which act as the antenna. iPhones have no FM radio.")}</li>
<li>${RB("Ninguna página web puede encender la radio FM de un teléfono; por eso te damos el número del dial.", "No website can switch on a phone's FM radio, which is why we give you the dial number.")}</li></ul></div>
<div class="rad-app" id="radApp"></div>
<p class="rad-fuente">${RB(`Frecuencias tomadas del sitio oficial de cada radio, revisadas el ${RADIOS_REVISADO.split("-").reverse().join("-")} (ADN y Carabineros no publican su dial en un sitio propio: se tomó de Wikipedia y de The Clinic). Cofrade News no transmite estas señales: cada botón abre el reproductor oficial de la radio en su propio sitio. Fuentes:`,
    `Frequencies taken from each station's official website, checked on ${RADIOS_REVISADO.split("-").reverse().join("-")} (ADN and Carabineros do not publish their dial on a site of their own: taken from Wikipedia and The Clinic). Cofrade News does not broadcast these signals: each button opens the station's official player on its own site. Sources:`)} ${fuentes}.</p>
<script type="application/json" id="radDatos">${datos}</script>
<script>${RADIOS_JS}</script></section>`;
  return marco({ titulo: "Radios de noticias en vivo · Cofrade News", descripcion: "Las radios informativas de Chile por internet o por su dial en cada ciudad, también sin conexión.", canonica: "/radios", cuerpo });
}
const RADIOS_JS = `(function(){var D;try{D=JSON.parse(document.getElementById('radDatos').textContent)}catch(e){return}
var L=document.getElementById('radLista'),S=document.getElementById('radCiudad'),A=document.getElementById('radAntena'),AV=document.getElementById('radAviso'),AP=document.getElementById('radApp');
var en=function(){return /^en/.test(document.documentElement.lang||'')};var modo='internet';
function ev(n){try{window.cnEv&&cnEv(n)}catch(e){}}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
try{var c0=localStorage.getItem('cn-radio-ciudad');if(c0&&D.c.indexOf(c0)>=0)S.value=c0}catch(e){}
function pintar(){var c=S.value,ant=modo==='antena',h='';
 D.r.forEach(function(r){var d=r.dial[c],url=r.vivo;if(r.vivoCiudad&&r.vivoCiudad[c])url='https://vivo.biobiochile.cl/player/?radio='+encodeURIComponent(r.vivoCiudad[c]);
  h+='<article class="rad-c'+(ant&&!d?' rad-sin':'')+'"><h3>'+esc(r.nombre)+'</h3>';
  h+=d?'<p class="rad-dial'+(ant?' grande':'')+'"><small>'+(en()?'Dial in ':'Dial en ')+esc(c)+'</small><b>'+esc(d)+'</b></p>':'<p class="rad-dial"><small>'+(en()?'No antenna signal listed for ':'Sin señal de antena publicada para ')+esc(c)+'</small></p>';
  if(!ant){h+=url?'<a class="btn oro" href="'+esc(url)+'" target="_blank" rel="noopener" data-cn-ev="radio_'+r.id+'">'+(en()?'Listen live ↗':'Escuchar en vivo ↗')+'</a>':'<p class="rad-nota">'+(en()?'No official web player; tune in on the dial.':'Sin reproductor web oficial; sintonízala en el dial.')+'</p>'}
  h+='</article>'});
 L.innerHTML=h;A.hidden=!ant;
 [].forEach.call(document.querySelectorAll('.rad-modo button'),function(b){b.setAttribute('aria-checked',b.getAttribute('data-modo')===modo?'true':'false')});
 var inst=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone;
 AP.innerHTML=inst?'<p class="rad-ok">'+(en()?'✓ This page is saved in your Cofrade News app: it opens even without internet.':'✓ Esta página queda guardada en tu app Cofrade News: se abre aunque no haya internet.')+'</p>'
  :'<p class="rad-inst">'+(en()?'Install Cofrade News on your phone and this page will open even when the internet is down.':'Instala Cofrade News en tu teléfono y esta página se abrirá aunque se caiga internet.')+' <a href="/#instalar">'+(en()?'How to install →':'Cómo instalarla →')+'</a></p>'}
document.querySelector('.rad-modo').addEventListener('click',function(e){var b=e.target.closest('button[data-modo]');if(!b)return;modo=b.getAttribute('data-modo');ev(modo==='antena'?'radios_antena':'radios_internet');pintar()});
S.addEventListener('change',function(){try{localStorage.setItem('cn-radio-ciudad',S.value)}catch(e){}ev('radios_ciudad');pintar()});
function red(){var off=navigator.onLine===false;AV.hidden=!off;if(off&&modo!=='antena'){modo='antena';pintar()}}
addEventListener('online',red);addEventListener('offline',red);
try{new MutationObserver(pintar).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
document.addEventListener('cofrade-idioma',pintar);ev('radios_pagina');pintar();red()})();`;
const RADIOS_CSS = `.rad .cn-en{display:none}html[lang^="en"] .rad .cn-en{display:inline}html[lang^="en"] .rad .cn-es{display:none}
.rad h1{font:600 clamp(32px,4.6vw,48px)/1.08 var(--display);margin:6px 0 10px}.rad .lede{max-width:62ch}
.rad-ctl{display:flex;flex-wrap:wrap;gap:14px 22px;align-items:end;margin:22px 0 18px}
.rad-modo{display:inline-flex;border:1px solid var(--linea);border-radius:999px;padding:4px;background:var(--card)}
.rad-modo button{min-height:44px;padding:0 18px;border:0;border-radius:999px;background:transparent;color:var(--tinta2);font:600 15px var(--sans);cursor:pointer}
.rad-modo button[aria-checked="true"]{background:var(--tinta);color:var(--papel)}.rad-modo button:focus-visible{outline:2px solid var(--oro);outline-offset:2px}
.rad-ciu{display:grid;gap:6px;font:600 12.5px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--gris)}
.rad-ciu select{min-height:46px;min-width:220px;padding:0 12px;border:1px solid var(--linea);border-radius:12px;background:var(--papel);color:var(--tinta);font:500 16px var(--sans)}
.rad-aviso{margin:0 0 16px;padding:12px 16px;border-radius:12px;background:rgba(201,161,74,.14);color:var(--tinta)}
.rad-lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.rad-c{display:flex;flex-direction:column;gap:10px;padding:18px;border:1px solid var(--linea);border-radius:16px;background:var(--card)}
.rad-c h3{margin:0;font:600 19px/1.2 var(--display);color:var(--tinta)}.rad-c .btn{margin-top:auto;justify-content:center}
.rad-dial{margin:0;display:grid;gap:2px}.rad-dial small{color:var(--gris);font-size:12.5px}.rad-dial b{font:700 20px/1.1 var(--sans);font-variant-numeric:tabular-nums;color:var(--tinta)}
.rad-dial.grande b{font-size:clamp(30px,6vw,40px);letter-spacing:-.02em}.rad-sin{opacity:.55}.rad-nota{margin:auto 0 0;color:var(--gris);font-size:13.5px}
.rad-antena{margin:22px 0 0;padding:18px 20px;border:1px solid var(--linea);border-radius:16px}.rad-antena h2{margin:0 0 8px;font:600 22px/1.2 var(--display)}
.rad-antena ul{margin:0;padding-left:20px;display:grid;gap:8px;color:var(--tinta2)}
.rad-ok,.rad-inst{margin:18px 0 0;font-size:15px;color:var(--tinta2)}.rad-ok{color:#1f7a4a}.rad-fuente{margin:22px 0 0;color:var(--gris);font-size:12.5px;line-height:1.55}
@media (max-width:560px){.rad-modo{width:100%}.rad-modo button{flex:1;padding:0 10px;font-size:14px}.rad-ciu,.rad-ciu select{width:100%}}`;
// Portada: tarjeta corta que lleva a /radios (un hecho, un dueño: los datos viven solo en RADIOS).
function bloqueRadiosPortada() {
  const chips = RADIOS.filter((r) => r.vivo).map((r) => `<a class="rp-chip" href="${esc(r.vivo)}" target="_blank" rel="noopener" data-cn-ev="radio_${r.id}">${esc(r.nombre.replace(/^Radio /, ""))} <span>${esc(r.dial.Santiago || "")}</span></a>`).join("");
  return `<div class="rp" data-no-tr translate="no"><div><b>${RB("Noticias en vivo por radio", "Live news radio")}</b><small>${RB("Dial en Santiago · abre el reproductor oficial de cada radio", "Santiago dial · opens each station's official player")}</small></div>
<div class="rp-chips">${chips}<a class="rp-chip rp-ant" href="/radios" data-cn-ev="radios_pagina">${RB("Sin internet: el dial de tu ciudad →", "No internet: your city's dial →")}</a></div></div>`;
}
const RADIOS_PORTADA_CSS = `.rp{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;margin:18px 0 6px;padding:16px 18px;border:1px solid var(--linea);border-radius:16px;background:var(--card)}
.rp .cn-en{display:none}html[lang^="en"] .rp .cn-en{display:inline}html[lang^="en"] .rp .cn-es{display:none}
.rp b{display:block;font:600 18px/1.2 var(--display);color:var(--tinta)}.rp small{color:var(--gris);font-size:13px}
.rp-chips{display:flex;flex-wrap:wrap;gap:8px}.rp-chip{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border:1px solid var(--linea);border-radius:999px;color:var(--tinta);text-decoration:none;font:600 14px var(--sans)}
.rp-chip span{color:var(--gris);font-weight:500;font-variant-numeric:tabular-nums}.rp-chip:hover{border-color:var(--oro)}.rp-chip:focus-visible{outline:2px solid var(--oro);outline-offset:2px}
.rp-ant{border-color:var(--oro);color:var(--oro-t)}`;

// 29-11-2026 · Sección de la portada «Cuando se cae internet, la radio sigue al aire» (Germán: «es muy útil cuando ocurren fenómenos
// naturales... pero también a quienes se encuentran en zonas limítrofes o extremas (montañas, bosques, desierto, navegación costera en el
// mar o en lagos)... marinos... instituciones uniformadas... rescatistas, deportistas... destacarlo en el Landing Page... magnético y
// atractivo»). Promete solo lo que el producto hace: el dial verificado por ciudad y la página guardada en el teléfono. En el mar se
// dice que complementa la radio VHF y los avisos de la Autoridad Marítima, nunca que los reemplaza.
const RP_ICO = {
  alerta: '<path d="M24 6 4 40h40L24 6z"/><path d="M24 19v10M24 34v.5"/>',
  mar: '<path d="M6 30c4 0 4 3 8 3s4-3 8-3 4 3 8 3 4-3 8-3 4 3 4 3"/><path d="M6 38c4 0 4 3 8 3s4-3 8-3 4 3 8 3 4-3 8-3 4 3 4 3"/><path d="M24 6v20M24 8l10 12H24"/>',
  monte: '<path d="M4 40 18 16l8 12 5-7 13 19z"/><path d="M14 23l4-7 4 6"/>',
  rescate: '<circle cx="24" cy="24" r="16"/><circle cx="24" cy="24" r="7"/><path d="M12.7 12.7l6.4 6.4M35.3 12.7l-6.4 6.4M12.7 35.3l6.4-6.4M35.3 35.3l-6.4-6.4"/>',
  ruta: '<path d="M8 34c6-14 10-20 16-20s10 6 16 20"/><circle cx="16" cy="38" r="3"/><circle cx="32" cy="38" r="3"/><path d="M24 6v6"/>',
  auto: '<path d="M8 30l4-11h24l4 11v8H8z"/><circle cx="15" cy="38" r="3"/><circle cx="33" cy="38" r="3"/><path d="M14 19l-2-6M34 19l2-6"/>',
};
const RP_USOS = [
  ["alerta", "Terremotos, incendios e inundaciones", "Earthquakes, fires and floods",
    "Cuando la red del celular se satura o se cae, la radio sigue al aire con las instrucciones oficiales.", "When the mobile network jams or goes down, radio stays on air with official instructions."],
  ["mar", "En el mar y en los lagos", "At sea and on lakes",
    "Para marinos y navegantes de la costa: el dial de cada ciudad puerto. Complementa la radio VHF y los avisos de la Autoridad Marítima; no los reemplaza.",
    "For sailors and coastal navigators: the dial of every port city. It complements VHF radio and Maritime Authority notices; it does not replace them."],
  ["monte", "Montaña, bosque y desierto", "Mountains, forests and desert",
    "Donde el celular no tiene señal, una radio a pilas sí capta. Las señales AM suelen llegar más lejos, sobre todo de noche.",
    "Where your phone has no signal, a battery radio still picks up. AM signals usually reach farther, especially at night."],
  ["rescate", "Uniformados y rescatistas", "Uniformed services and rescuers",
    "Bomberos, brigadistas, Fuerzas Armadas y de Orden: la información pública de las radios de noticias, a mano en terreno.",
    "Firefighters, brigades, armed forces and police: public news radio information, at hand in the field."],
  ["ruta", "Deportistas y expediciones", "Athletes and expeditions",
    "Trekking, ciclismo, pesca o regatas: lleva el dial en el teléfono, sin gastar datos.", "Trekking, cycling, fishing or sailing races: carry the dial on your phone, with no data used."],
  ["auto", "En la carretera", "On the road",
    "Si se corta el camino o cae la red, la radio del auto te mantiene informado.", "If the road is cut or the network drops, your car radio keeps you informed."],
];
function seccionRadiosPortada() {
  const ico = (k) => `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">${RP_ICO[k]}</svg>`;
  const diales = RADIOS.filter((r) => r.dial.Santiago && r.id !== "carabineros").slice(0, 3).map((r) => `<span><small>${esc(r.nombre.replace(/^Radio /, ""))}</small><b>${esc(r.dial.Santiago)}</b></span>`).join("");
  return `<section id="radio-sin-internet" aria-labelledby="t-rsi" style="border:0;padding:0" data-no-tr translate="no"><div class="rsi">
<div class="rsi-cab"><span class="kicker">${RB("Nuevo · Radio sin internet", "New · Radio without internet")}</span>
<h2 id="t-rsi">${RB("Cuando se cae internet, la radio sigue al aire", "When the internet goes down, radio stays on air")}</h2>
<p class="lede">${RB("En un terremoto, un incendio o en medio de la cordillera, el celular se queda sin señal; la radio AM y FM no. Cofrade News te entrega, ciudad por ciudad, el dial de las radios de noticias de Chile, y la página queda guardada en tu teléfono para abrirla aunque no tengas internet.",
    "In an earthquake, a fire or deep in the Andes, your phone loses signal; AM and FM radio does not. Cofrade News gives you, city by city, the dial of Chile's news radio stations, and the page stays saved on your phone so it opens even with no internet.")}</p></div>
<div class="rsi-dial" aria-label="Ejemplo: Santiago"><em>${RB("Ejemplo · Santiago", "Example · Santiago")}</em>${diales}</div>
<ul class="rsi-usos">${RP_USOS.map(([k, tes, ten, des, den]) => `<li><span class="rsi-i">${ico(k)}</span><div><b>${RB(tes, ten)}</b><p>${RB(des, den)}</p></div></li>`).join("")}</ul>
<div class="acciones"><a class="btn oro" href="/radios" data-cn-ev="radios_pagina">${RB("Ver el dial de mi ciudad →", "See my city's dial →")}</a><a class="rsi-sec" href="#instalar">${RB("Guárdala en tu teléfono para usarla sin señal", "Save it on your phone to use with no signal")}</a></div>
<p class="rsi-nota">${RB(`Ningún sitio web puede encender la radio FM de un teléfono (los iPhone no traen radio FM): por eso te damos el dial, para tu radio a pilas, la del auto o un Android con radio FM. Frecuencias del sitio oficial de cada radio, revisadas el ${RADIOS_REVISADO.split("-").reverse().join("-")}. Cofrade News no retransmite señales.`,
    `No website can switch on a phone's FM radio (iPhones have none): that is why we give you the dial, for your battery radio, car radio or an Android with FM. Frequencies from each station's official website, checked on ${RADIOS_REVISADO.split("-").reverse().join("-")}. Cofrade News does not rebroadcast any signal.`)}</p>
</div></section>`;
}
const RSI_CSS = `.rsi{position:relative;overflow:hidden;margin:36px 0 8px;padding:34px 34px 26px;border-radius:22px;background:linear-gradient(165deg,var(--noche2,#12294A),var(--noche,#0B1F3A));color:#E9E3D6;border:1px solid rgba(230,199,122,.35)}
.rsi .cn-en{display:none}html[lang^="en"] .rsi .cn-en{display:inline}html[lang^="en"] .rsi .cn-es{display:none}
.rsi .kicker{color:var(--oro-l)}.rsi h2{margin:6px 0 12px;font:600 clamp(28px,3.6vw,40px)/1.08 var(--display);color:#FFFDF8;max-width:22ch}
.rsi .lede{color:#D5DCE7;max-width:62ch}
.rsi-dial{display:flex;flex-wrap:wrap;gap:10px 12px;align-items:center;margin:22px 0 6px}.rsi-dial em{font-style:normal;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#AFB9C8;margin-right:4px}
.rsi-dial>span{display:inline-flex;flex-direction:column;padding:10px 16px;border-radius:14px;border:1px solid rgba(230,199,122,.45);background:rgba(4,12,26,.35)}
.rsi-dial small{font-size:12px;color:#AFB9C8}.rsi-dial b{font:700 22px/1.1 var(--sans);letter-spacing:-.01em;color:var(--oro-l);font-variant-numeric:tabular-nums}
.rsi-usos{list-style:none;margin:22px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.rsi-usos li{display:flex;gap:14px;align-items:flex-start;padding:16px;border-radius:16px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08)}
.rsi-i{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:12px;color:var(--oro-l);background:rgba(230,199,122,.1)}.rsi-i svg{width:26px;height:26px}
.rsi-usos b{display:block;color:#FFFDF8;font-size:16px;margin-bottom:4px}.rsi-usos p{margin:0;font-size:14.5px;line-height:1.5;color:#C9D3E3}
.rsi .acciones{margin-top:22px;display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center}.rsi-sec{color:var(--oro-l);font-weight:600}
.rsi-nota{margin:16px 0 0;font-size:12.5px;line-height:1.55;color:#9FAABB;max-width:70em}
@media (max-width:760px){.rsi{padding:24px 18px 20px;margin-top:26px}.rsi .acciones .btn{width:100%;justify-content:center}}`;
