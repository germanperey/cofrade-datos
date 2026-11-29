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
<p class="lede">${RB("Las radios informativas de Chile, por internet o por su dial. Si se cae internet en un terremoto o un incendio, cambia a «Por antena»: te mostramos la frecuencia de cada radio en tu ciudad.",
    "Chile's news radio stations, online or on the dial. If the internet goes down in an earthquake or a fire, switch to «On the dial»: we show each station's frequency in your city.")}</p>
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
