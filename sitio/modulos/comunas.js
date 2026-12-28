// ---------- «Tu Comuna Hoy» (regla 434, 20-12-2026; con mayúsculas por pedido de Germán, regla 437) ----------
// Germán (20-12 00:55): «lo vamos a incorporar ahora para publicarlo y pasarlo a producción [...] después de la sección de turismo
// [...] Solamente va lo que es la barra de búsqueda, las principales 5 noticias, ver más, otras 5 noticias más, y los dos recuadros».
// Noticias de servicio de las 345 municipalidades, leídas cada mañana por herramientas/comunas_noticias.py (datos/comunas-hoy.json).
// Reglas: nombre de la comuna destacado sobre cada noticia; la voz parte con «En <comuna>,» (texto hablado aparte, solo para la voz
// y los lectores de pantalla); nada vencido (regla 432: se filtra también aquí, con la fecha de hoy); cada noticia con su fuente.
// Rutas: /comunas/hoy.json (datos), /comuna.js (recuadro para el sitio de cada municipalidad) y /comuna/<comuna> (página para Google).
const TCM_DESDE = "2026-12-19";   // desde la edición vigente al publicarse (la del 19, hasta las 7:00 del 20)
const TCM_COMUNAS = __TCM_COMUNAS__;   // {regiones:[...], comunas:[[nombre, región, lat, lon], ...]} (las mismas 346 de las alertas)
const TCM_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
function tcmSlug(n) { return String(n || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""); }
const TCM_POR = (() => { const o = {}; for (const c of TCM_COMUNAS.comunas) o[tcmSlug(c[0])] = { n: c[0], r: TCM_COMUNAS.regiones[c[1]] }; return o; })();
function tcmNombre(id) { return (TCM_POR[id] || {}).n || id; }

async function tcmLeer(ctx) {
  try {
    const r = await desdeGitHub("datos/comunas-hoy.json", 900, ctx, null, 600);
    if (!r) return null;
    const ver = String(r.headers.get("X-Cn-Fuente") || r.headers.get("X-Cn-Guardado") || "").replace(/[^\w.-]/g, "").slice(0, 40);
    const d = await r.json();
    return d && d.noticias ? { d, ver } : null;
  } catch (e) { return null; }
}
// Regla 586 (25-12-2026): traducciones hechas al generar «Tu comuna hoy» (comunas-hoy.json, «tr») y «Tendencias y Datos»
// (tendencias-tr.json, herramientas/traducir_tendencias.py): idioma → texto → traducción. /i18n/resto las entrega sin gastar el cupo
// diario de IA del sitio. Se guardan en memoria 5 minutos.
let TCM_TR = { t: 0, tr: null };
async function tcmTraducciones(ctx, l) {
  if (!TCM_TR.tr || Date.now() - TCM_TR.t > 300000) {
    const tr = { en: {}, pt: {}, fr: {}, de: {} };
    const sumar = (x) => { if (x && typeof x === "object") for (const k of Object.keys(tr)) if (x[k] && typeof x[k] === "object") Object.assign(tr[k], x[k]); };
    const [cm, td] = await Promise.all([tcmLeer(ctx).catch(() => null),
      desdeGitHub("datos/tendencias-tr.json", 900, ctx, null, 600).then((r) => (r ? r.json() : null)).catch(() => null)]);
    sumar(td && td.tr);
    sumar(cm && cm.d && cm.d.tr);
    TCM_TR = { t: Date.now(), tr };
  }
  return TCM_TR.tr[l] || {};
}
// Regla 616 (27-12-2026, lectura completa en francés con 16 frases en español): «Tu comuna hoy» y «Tendencias y Datos» llevan
// data-no-tr y dependían de que /i18n/resto respondiera a tiempo; si se demoraba o fallaba, la página quedaba en español y la voz las
// leía con la del aparato. Ahora el sitio manda dentro de la misma página las traducciones ya hechas de los textos de la sección
// (script JSON data-cn-trfijo) y el traductor (idioma_resto.js) las pinta al tiro, sin pedir nada a la red.
function trFijoSemilla(html, tr) {
  if (!tr || !html) return "";
  const e = (x) => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const out = {}; let n = 0;
  for (const l of ["en", "pt", "fr", "de"]) {
    const d = tr[l] || {}, o = {};
    for (const k of Object.keys(d)) if (k.length > 1 && typeof d[k] === "string" && d[k] && html.includes(e(k))) { o[k] = d[k]; n++; }
    out[l] = o;
  }
  return n ? `<script type="application/json" data-cn-trfijo>${JSON.stringify(out).replace(/</g, "\\u003c")}</script>` : "";
}
function tcmVigente(x, hoy) {   // regla 432: lo vencido no se muestra aunque el archivo sea de ayer
  if (x.v) return x.v >= hoy;
  const f = String(x.f || ""); if (!/^\d{4}-\d{2}-\d{2}$/.test(f)) return false;
  return (Date.parse(hoy) - Date.parse(f)) / 86400000 <= 14;
}
function tcmDestacadas(cm, hoy) {
  const d = (cm && cm.d) || {};
  let L = (d.destacadas || []).filter((x) => tcmVigente(x, hoy));
  if (L.length < 10) {   // si la lista del robot quedó corta (algo venció hoy), se completa con lo vigente de cada comuna
    const ya = new Set(L.map((x) => x.u));
    const resto = Object.values(d.noticias || {}).flat().filter((x) => tcmVigente(x, hoy) && !ya.has(x.u))
      .sort((a, b) => (b.util + (b.tem ? 1.5 : 0)) - (a.util + (a.tem ? 1.5 : 0)) || String(b.f).localeCompare(String(a.f)));
    for (const x of resto) { if (L.length >= 10) break; if (!L.some((y) => y.c === x.c)) L.push(x); }
  }
  return L.slice(0, 10);
}
const TCM_PIN = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.6"/></svg>';
function tcmWa(x) {
  const t = `En ${tcmNombre(x.c)}: ${x.h}. ${x.p} Fuente: ${x.u} · Cofrade News, las noticias de tu comuna: https://www.cofrad.es/comuna/${x.c}`;
  return "https://wa.me/?text=" + encodeURIComponent(t);
}
function tcmItem(x, conLugar, oculto) {
  const n = tcmNombre(x.c);
  return `<li class="cm-it"${oculto ? " hidden" : ""}>${conLugar ? `<div class="cm-lugar" aria-hidden="true">${TCM_PIN}<span>${esc(n)}</span></div>` : ""}`
    + `<div class="cm-meta" aria-hidden="true"><span class="cm-tag">${esc(x.t || "")}</span><span data-no-tr>Publicada el ${esc(x.d || "")}</span>${x.vt ? `<span class="cm-vig" data-no-tr>${esc(x.vt)}</span>` : ""}</div>`
    + `<h3 aria-hidden="true" data-no-tr>${esc(x.h)}</h3><p class="cm-voz" data-no-tr>${esc(x.hv || ("En " + n + ", " + x.h + "."))}</p><p data-no-tr>${esc(x.p)}</p>`
    + `<div class="cm-pie" data-voz="no"><a class="fuente" href="${esc(x.u)}" target="_blank" rel="noopener">${x.fu ? "Fuente: " + esc(x.fu) : "Fuente oficial: Municipalidad de " + esc(n)}</a>`
    + `<a class="cm-wa" href="${esc(tcmWa(x))}" target="_blank" rel="noopener">↗ Compartir por WhatsApp</a></div></li>`;
}
const TCM_CSS = `<style id="cmCss">#tu-comuna .cm-lema{margin:4px 0 14px;color:var(--gris,#5b6678)}
#tu-comuna .cm-busca{position:relative;max-width:560px;margin:0 0 18px}
#tu-comuna .cm-busca label{display:block;font-weight:700;margin-bottom:6px}
#tu-comuna .cm-campo{display:flex;align-items:center;background:#fff;border-radius:999px;border:2px solid #B8892B;padding:0 8px 0 10px}
#tu-comuna .cm-campo svg{flex:none;margin-left:12px;color:#8a6418}
#tu-comuna .cm-campo input{flex:1;min-width:0;border:0;background:transparent;font-family:inherit;font-weight:500;font-size:17px;line-height:1.3;color:#0B1F3A;padding:13px 10px;min-height:50px;outline:none}
#tu-comuna .cm-campo button{border:0;background:transparent;color:#5b6678;min-width:44px;min-height:44px;font-size:22px;cursor:pointer}
#tu-comuna #cmLista{position:absolute;left:0;right:0;top:calc(100% + 6px);z-index:30;background:#fff;color:#0B1F3A;border:1px solid #e6dfcf;border-radius:14px;box-shadow:0 14px 34px rgba(11,31,58,.22);max-height:min(360px,55vh);overflow-y:auto;margin:0;padding:6px;list-style:none}
#tu-comuna #cmLista li{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:10px 12px;border-radius:10px;cursor:pointer;min-height:44px}
#tu-comuna #cmLista li[aria-selected=true],#tu-comuna #cmLista li:hover{background:#F3EDE0}
#tu-comuna #cmLista .reg{font-size:13px;color:#5b6678;text-align:right}#tu-comuna #cmLista mark{background:transparent;color:#8a6418;font-weight:700}
#tu-comuna #cmLista .con{font-size:12px;font-weight:700;color:#1E7B4F;white-space:nowrap}
#tu-comuna .cm-cuenta{font-size:13px;color:var(--gris,#5b6678);margin-top:6px}
#tu-comuna .cm-cab{display:flex;justify-content:space-between;align-items:end;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--linea,#e6dfcf);padding-bottom:8px}
#tu-comuna .cm-cab h3{margin:0;font:700 clamp(20px,2.2vw,24px)/1.2 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;color:#0B1F3A}#tu-comuna .cm-sub{font-size:14px;color:var(--gris,#5b6678)}
#tu-comuna .cm-btn{min-height:44px;padding:0 18px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;cursor:pointer}
#tu-comuna ol.cm-items{list-style:none;margin:4px 0 0;padding:0}
#tu-comuna li.cm-it{padding:16px 0;border-bottom:1px solid var(--linea,#e6dfcf)}
#tu-comuna .cm-lugar{display:flex;align-items:center;gap:7px;font-weight:800;font-size:16px;line-height:1.2;margin-bottom:4px}
#tu-comuna .cm-lugar svg{color:#B8892B;flex:none}
#tu-comuna .cm-meta{font-size:13px;color:var(--gris,#5b6678);display:flex;gap:8px;flex-wrap:wrap;align-items:center}
#tu-comuna .cm-tag{font-weight:700;color:#8a6418}
#tu-comuna .cm-vig{font-weight:700;font-size:12.5px;padding:2px 9px;border-radius:10px;background:#E4F3EA;color:#1E6B45}
#tu-comuna li.cm-it h3{font:700 clamp(17px,1.4vw,19px)/1.3 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:6px 0 4px;color:#0B1F3A}#tu-comuna li.cm-it p{margin:0 0 6px}
#tu-comuna .cm-voz{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important;clip:rect(0 0 0 0)!important;clip-path:inset(50%)!important;white-space:nowrap!important;margin:-1px!important}
#tu-comuna .cm-pie{display:flex;gap:14px;flex-wrap:wrap;align-items:center;font-size:13px}
#tu-comuna .cm-wa{font-weight:700;color:#1E6B45;text-decoration:none;min-height:32px;display:inline-flex;align-items:center}
#tu-comuna .cm-masw{display:flex;justify-content:center;margin-top:16px}
#tu-comuna .cm-vacia{border:1px dashed var(--linea,#e6dfcf);border-radius:14px;padding:16px;margin-top:10px}
#tu-comuna .cm-region{margin-top:14px;font-weight:700;color:var(--gris,#5b6678)}
#tu-comuna .cm-recuadros{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;margin-top:26px}
@media(max-width:820px){#tu-comuna .cm-recuadros{grid-template-columns:1fr}}
#tu-comuna .cm-caja{border:2px solid #B8892B;border-radius:18px;padding:18px;background:var(--papel,#fff)}
#tu-comuna .cm-caja h4{font-size:22px;margin:2px 0 8px}#tu-comuna .cm-eti{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#8a6418}
#tu-comuna .cm-dos{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:480px){#tu-comuna .cm-dos{grid-template-columns:1fr}}
#tu-comuna .cm-dos ul{margin:4px 0 0;padding-left:18px}#tu-comuna .cm-dos li{margin:4px 0;font-size:15px}
#tu-comuna .cm-si{color:#1E7B4F;font-weight:800;margin:0}#tu-comuna .cm-no{color:#B3261E;font-weight:800;margin:0}
#tu-comuna .cm-idi{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}
#tu-comuna .cm-idi button{min-height:40px;min-width:48px;border-radius:20px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;cursor:pointer}
#tu-comuna .cm-idi button[aria-pressed=true]{background:#B8892B;color:#fff}
#tu-comuna pre.cm-cod{background:#0B1F3A;color:#e9eef6;border-radius:10px;padding:12px;font-size:13px;white-space:pre-wrap;word-break:break-all;margin:8px 0}
#tu-comuna .cm-mini{border:1px solid var(--linea,#e6dfcf);border-radius:12px;overflow:hidden;margin-top:12px}
#tu-comuna .cm-mini .t{background:#0B1F3A;color:#F4EEDF;padding:10px 14px;font-weight:700}#tu-comuna .cm-mini ul{margin:0;padding:8px 14px 4px 30px}
#tu-comuna .cm-mini li{margin:6px 0;font-size:14px}#tu-comuna .cm-mini .p{padding:4px 14px 10px;font-size:12px;color:var(--gris,#5b6678)}
html.oscuro #tu-comuna .cm-caja,html[data-theme=dark] #tu-comuna .cm-caja{background:transparent}
@media(prefers-reduced-motion:reduce){#tu-comuna *{transition:none!important}}</style>`;

function tcmSeccion(n, cm, hoy) {
  const L = tcmDestacadas(cm, hoy);
  const d = (cm && cm.d) || {};
  const conNot = new Set(Object.keys(d.noticias || {}).filter((c) => (d.noticias[c] || []).some((x) => tcmVigente(x, hoy))));
  const lista = L.length ? L.map((x, i) => tcmItem(x, true, i >= 5)).join("")
    : `<li class="cm-it"><div class="cm-vacia">Las noticias de las municipalidades se están revisando. Vuelve en unos minutos.</div></li>`;
  const datosCli = JSON.stringify({ con: [...conNot], dest: L.map((x) => x.c) }).replace(/</g, "\\u003c");
  return `${TCM_CSS}<section class="sec" id="tu-comuna"><h2>${n ? n + ". " : ""}Tu Comuna Hoy</h2>
<p class="cm-lema" data-voz="no">Las noticias de servicio de las municipalidades de Chile, verificadas, vigentes y con su fuente.</p>
<div class="cm-busca" data-voz="no"><label for="cmQ" id="cmQL">Busca tu comuna</label><div class="cm-campo">
<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
<input id="cmQ" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="cmLista" autocomplete="off" placeholder="Ej.: Temuco, Viña del Mar…" enterkeyhint="search">
<button type="button" id="cmLimpiar" aria-label="Borrar búsqueda" hidden>×</button></div>
<ul id="cmLista" role="listbox" aria-labelledby="cmQL" hidden></ul><div class="cm-cuenta" id="cmCuenta">346 comunas de Chile</div></div>
<div class="cm-cab"><div><h3 id="cmTit" data-voz="no">Lo más destacado de las comunas</h3><div class="cm-sub" id="cmSub" data-voz="no">${L.length ? `${conNot.size} municipalidades con noticias vigentes` : ""}</div></div>
<button class="cm-btn" type="button" id="cmVolver" data-voz="no" hidden>Ver lo más destacado</button></div>
<ol class="cm-items" id="cmItems">${lista}</ol>
<div class="cm-masw" data-voz="no"><button class="cm-btn" type="button" id="cmMas"${L.length > 5 ? "" : " hidden"}>Ver ${Math.min(5, Math.max(0, L.length - 5))} noticias más</button></div>
<div class="cm-recuadros" data-voz="no">
<div class="cm-caja"><div class="cm-eti">Reglas de la sección</div><h4>Qué se publica y qué no</h4><div class="cm-dos">
<div><p class="cm-si">Se publica</p><ul><li>Obras, trámites y servicios para vecinos</li><li>Agenda gratuita, ferias y actividades</li><li>Beneficios con fecha, lugar y requisito</li><li>Avisos de prevención: calor, incendios, tránsito</li></ul></div>
<div><p class="cm-no">No se publica</p><ul><li>Elogios o fotos de autoridades</li><li>Noticias policiales</li><li>Contenido electoral en campaña</li><li>Nada vencido ni sin su fuente</li></ul></div></div>
<p class="cm-sub" style="margin-top:8px">Mismo formato para las 345 municipalidades, de cualquier sector político. La comuna de Antártica la atiende la Municipalidad de Cabo de Hornos.</p></div>
<div class="cm-caja"><div class="cm-eti">Para cada municipalidad, gratis</div><h4 id="cmRegT">Sus noticias en su propio sitio web</h4>
<p style="margin:0">Un recuadro con sus noticias resumidas, en 5 idiomas y con audio para adultos mayores. A cambio, un enlace a Cofrade News.</p>
<div class="cm-idi" role="group" aria-label="Idioma del recuadro" id="cmIdi"></div><pre class="cm-cod" id="cmCod" data-no-tr translate="no"></pre>
<button class="cm-btn" type="button" id="cmCopiar">Copiar código</button> <span class="cm-sub" id="cmOk" role="status"></span>
<div class="cm-mini"><div class="t" id="cmMiniT" data-no-tr translate="no"></div><ul id="cmMiniL"></ul><div class="p" id="cmMiniP" data-no-tr translate="no"></div></div></div>
</div></section>
<script>window.__CM=${datosCli};window.__CMC=${JSON.stringify(TCM_COMUNAS)};</script>${TCM_JS}`;
}

// El cliente: buscador, «Ver más», vista por comuna (lee /comunas/hoy.json al elegir), región de respaldo y el recuadro de regalo.
const TCM_JS = `<script>(function(){var S=document.getElementById('tu-comuna');if(!S||S.__cm)return;S.__cm=1;
var $=function(i){return document.getElementById(i)},D=window.__CM||{con:[],dest:[]},CC=window.__CMC||{regiones:[],comunas:[]};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function slug(n){return String(n).normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'')}
function base(s){return String(s).normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]+/g,' ').replace(/\\s+/g,' ').trim()}
var C=CC.comunas.map(function(c){return[slug(c[0]),c[0],CC.regiones[c[1]]]}).sort(function(a,b){return a[1].localeCompare(b[1],'es')}),POR={};C.forEach(function(c){POR[c[0]]=c});
var CON={};(D.con||[]).forEach(function(c){CON[c]=1});
var ALIAS={'aisen':'aysen','coihaique':'coyhaique','llay llay':'llaillay','calera':'la-calera','til til':'tiltil','marchihue':'marchigue','navarino':'cabo-de-hornos','puerto williams':'cabo-de-hornos','rapa nui':'isla-de-pascua','puerto natales':'natales','robinson crusoe':'juan-fernandez'};
var HOY=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date());
var q=$('cmQ'),L=$('cmLista'),cur=null,hall=[],sel=-1,DATOS=null,idi='es';
var IDI=[['es','ES','Tu Comuna Hoy','Noticias de tu municipalidad · Cofrade News · Escuchar'],['en','EN','Your town today','News from your municipality · Cofrade News · Listen'],['pt','PT','Sua comuna hoje','Notícias do seu município · Cofrade News · Ouvir'],['fr','FR','Votre commune aujourd\\u2019hui','Actualités de votre mairie · Cofrade News · Écouter'],['de','DE','Ihre Gemeinde heute','Nachrichten Ihrer Gemeinde · Cofrade News · Anhören']];
function buscar(t){var b=base(t);if(!b)return C;var ali=ALIAS[b],pre=[],med=[];C.forEach(function(c){var n=base(c[1]);if(n.indexOf(b)===0||n.split(' ').some(function(p){return p.indexOf(b)===0})||c[0]===ali)pre.push(c);else if(n.indexOf(b)>=0||base(c[2]).indexOf(b)===0)med.push(c)});return pre.concat(med)}
function marcar(n,t){var b=base(t),bn=base(n),i=bn.indexOf(b);if(!b||i<0||bn.length!==n.length)return esc(n);return esc(n.slice(0,i))+'<mark>'+esc(n.slice(i,i+b.length))+'</mark>'+esc(n.slice(i+b.length))}
function abrir(){hall=buscar(q.value);sel=hall.length?0:-1;L.innerHTML=hall.length?hall.map(function(c,i){return '<li role="option" id="cmOp'+i+'" data-id="'+c[0]+'" aria-selected="'+(i===sel)+'"><span>'+marcar(c[1],q.value)+(CON[c[0]]?' <span class="con">· con noticias</span>':'')+'</span><span class="reg">'+esc(c[2])+'</span></li>'}).join(''):'<li role="option" aria-disabled="true">No encontramos «'+esc(q.value)+'». Revisa cómo se escribe.</li>';
L.hidden=false;q.setAttribute('aria-expanded','true');$('cmCuenta').textContent=q.value?hall.length+' de 346 comunas':'346 comunas · las marcadas «con noticias» tienen noticias vigentes';$('cmLimpiar').hidden=!q.value}
function cerrar(){L.hidden=true;q.setAttribute('aria-expanded','false')}
function mover(d){if(!hall.length)return;sel=(sel+d+hall.length)%hall.length;[].forEach.call(L.children,function(li,i){li.setAttribute('aria-selected',i===sel)});var li=L.children[sel];li.scrollIntoView({block:'nearest'});q.setAttribute('aria-activedescendant',li.id)}
q.addEventListener('focus',abrir);q.addEventListener('click',abrir);q.addEventListener('input',abrir);
q.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();L.hidden?abrir():mover(1)}else if(e.key==='ArrowUp'){e.preventDefault();mover(-1)}else if(e.key==='Enter'){e.preventDefault();if(!L.hidden&&sel>=0&&hall[sel])elegir(hall[sel][0])}else if(e.key==='Escape')cerrar()});
L.addEventListener('mousedown',function(e){e.preventDefault()});L.addEventListener('click',function(e){var li=e.target.closest('li[data-id]');if(li)elegir(li.getAttribute('data-id'))});
document.addEventListener('click',function(e){if(!e.target.closest||!e.target.closest('#tu-comuna .cm-busca'))cerrar()});
$('cmLimpiar').addEventListener('click',function(){q.value='';abrir();q.focus()});
var ITEMS0=$('cmItems').innerHTML,TIT0=$('cmTit').textContent,SUB0=$('cmSub').textContent;
function vig(x){if(x.v)return x.v>=HOY;return(Date.parse(HOY)-Date.parse(x.f))/864e5<=14}
var PIN='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.6"/></svg>';
function nom(id){return(POR[id]||[0,id])[1]}
function wa(x){return 'https://wa.me/?text='+encodeURIComponent('En '+nom(x.c)+': '+x.h+'. '+x.p+' Fuente: '+x.u+' · Cofrade News, las noticias de tu comuna: https://www.cofrad.es/comuna/'+x.c)}
function item(x,lugar){var n=nom(x.c);return '<li class="cm-it">'+(lugar?'<div class="cm-lugar" aria-hidden="true">'+PIN+'<span>'+esc(n)+'</span></div>':'')+'<div class="cm-meta" aria-hidden="true"><span class="cm-tag">'+esc(x.t||'')+'</span><span data-no-tr>Publicada el '+esc(x.d||'')+'</span>'+(x.vt?'<span class="cm-vig" data-no-tr>'+esc(x.vt)+'</span>':'')+'</div><h3 aria-hidden="true" data-no-tr>'+esc(x.h)+'</h3><p class="cm-voz" data-no-tr>'+esc(x.hv||('En '+n+', '+x.h+'.'))+'</p><p data-no-tr>'+esc(x.p)+'</p><div class="cm-pie" data-voz="no"><a class="fuente" href="'+esc(x.u)+'" target="_blank" rel="noopener">'+(x.fu?'Fuente: '+esc(x.fu):'Fuente oficial: Municipalidad de '+esc(n))+'</a><a class="cm-wa" href="'+esc(wa(x))+'" target="_blank" rel="noopener">↗ Compartir por WhatsApp</a></div></li>'}
function datos(){if(DATOS)return Promise.resolve(DATOS);return fetch('/comunas/hoy.json').then(function(r){return r.ok?r.json():null}).then(function(d){DATOS=d||{noticias:{}};return DATOS}).catch(function(){DATOS={noticias:{}};return DATOS})}
function elegir(id){cur=id;q.value=nom(id);cerrar();$('cmLimpiar').hidden=false;$('cmCuenta').textContent='Elegiste '+nom(id)+' · queda guardada para tu próxima visita';try{localStorage.setItem('cn-comuna',id)}catch(e){}pintar();regalo();try{document.dispatchEvent(new CustomEvent('cn-comuna',{detail:id}))}catch(e){}}
function pintar(){if(!cur){$('cmItems').innerHTML=ITEMS0;$('cmTit').textContent=TIT0;$('cmSub').textContent=SUB0;$('cmVolver').hidden=true;var m=$('cmMas');m.hidden=!$('cmItems').querySelector('li[hidden]');return}
$('cmTit').textContent='Tu Comuna Hoy: '+nom(cur);$('cmVolver').hidden=false;$('cmMas').hidden=true;$('cmSub').textContent='Buscando las noticias…';
datos().then(function(d){if(!cur)return;var ns=((d.noticias||{})[cur]||[]).filter(vig),reg=POR[cur][2],otras=[];
if(!ns.length)Object.keys(d.noticias||{}).forEach(function(c){if(c!==cur&&POR[c]&&POR[c][2]===reg)(d.noticias[c]||[]).filter(vig).slice(0,2).forEach(function(x){otras.push(x)})});
$('cmSub').textContent=reg+' · '+(ns.length?ns.length+(ns.length===1?' noticia vigente':' noticias vigentes'):'sin noticias vigentes hoy');
$('cmItems').innerHTML=ns.length?ns.map(function(x){return item(x,false)}).join(''):'<li class="cm-it"><div class="cm-vacia"><b>Hoy no hay noticias vigentes de la Municipalidad de '+esc(nom(cur))+'.</b><br>Cada mañana revisamos su página oficial. '+(otras.length?'Mientras tanto, estas son de tu región.':'Mientras tanto, mira lo más destacado.')+'</div></li>'+(otras.length?'<li class="cm-region">Noticias de tu región ('+esc(reg)+')</li>'+otras.slice(0,6).map(function(x){return item(x,true)}).join(''):'')})}
function volver(){cur=null;q.value='';$('cmLimpiar').hidden=true;$('cmCuenta').textContent='346 comunas de Chile';try{localStorage.removeItem('cn-comuna')}catch(e){}pintar();regalo();try{document.dispatchEvent(new CustomEvent('cn-comuna',{detail:''}))}catch(e){}}
$('cmVolver').addEventListener('click',volver);
$('cmMas').addEventListener('click',function(){var h=[].slice.call($('cmItems').querySelectorAll('li[hidden]'));h.slice(0,5).forEach(function(li){li.hidden=false});if(h[0]){var t=h[0].querySelector('h3');if(t){t.tabIndex=-1;t.focus()}}var q2=$('cmItems').querySelectorAll('li[hidden]').length;this.hidden=!q2;if(q2)this.textContent='Ver '+Math.min(5,q2)+' noticias más';ITEMS0=$('cmItems').innerHTML});
$('cmIdi').innerHTML=IDI.map(function(x){return '<button type="button" data-l="'+x[0]+'" aria-pressed="'+(x[0]===idi)+'">'+x[1]+'</button>'}).join('');
$('cmIdi').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;idi=b.getAttribute('data-l');[].forEach.call($('cmIdi').children,function(x){x.setAttribute('aria-pressed',x===b)});regalo()});
function regalo(){var id=cur||(D.dest&&D.dest[0])||'valparaiso',x=IDI.filter(function(i){return i[0]===idi})[0];$('cmRegT').textContent='Gratis para la Municipalidad de '+nom(id);
$('cmCod').textContent='<script src="https://www.cofrad.es/comuna.js" data-comuna="'+id+'" data-idioma="'+idi+'" async></'+'script>';$('cmMiniT').textContent=x[2]+' · '+nom(id);$('cmMiniP').textContent=x[3];$('cmOk').textContent='';
var pon=function(ns){$('cmMiniL').innerHTML=ns.length?ns.slice(0,3).map(function(n){return '<li>'+esc(n.h)+'</li>'}).join(''):'<li>Aquí aparecen cada mañana las noticias de la municipalidad.</li>'};
if(DATOS)pon(((DATOS.noticias||{})[id]||[]).filter(vig));else{pon([]);datos().then(function(d){pon(((d.noticias||{})[id]||[]).filter(vig))})}}
$('cmCopiar').addEventListener('click',function(){var t=$('cmCod').textContent;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){$('cmOk').textContent='Copiado.'},function(){$('cmOk').textContent='Selecciona el código y cópialo.'})});
/* Regla 451 (20-12-2026, reparador): la frase oculta para la voz (p.cm-voz) quedaba en español en EN, PT, FR y DE porque el traductor
   de respaldo gasta su cupo diario (2000 frases) antes de llegar a ella. Fuera del español se arma sola con el nombre de la comuna y el
   titular ya traducido (h3), sin IA; al volver al español se repone la frase original. */
function vozIdioma(){var l=String(document.documentElement.lang||'es').slice(0,2),cs=document.querySelectorAll('#tu-comuna .cm-voz');[].forEach.call(cs,function(p){if(!p.hasAttribute('data-es'))p.setAttribute('data-es',p.textContent);var es=p.getAttribute('data-es'),li=p.closest('li'),h=li&&li.querySelector('h3'),v=es;if(l!=='es'&&h){var lg=li.querySelector('.cm-lugar span'),m=/^En ([^,]+),/.exec(es),n=lg?lg.textContent:(m?m[1]:'');v=(n?n+': ':'')+h.textContent.trim()}if(p.textContent!==v)p.textContent=v})}
if(window.MutationObserver){var vozT=0,vozO=new MutationObserver(function(){clearTimeout(vozT);vozT=setTimeout(vozIdioma,300)});vozO.observe(document.documentElement,{attributes:true,attributeFilter:['lang']});vozO.observe($('cmItems'),{childList:true,subtree:true,characterData:true})}
window.__cnTcm={C:C,reg:CC.regiones,nom:nom,vig:vig,datos:datos,elegir:elegir,volver:volver};   var g=null;try{g=localStorage.getItem('cn-comuna')}catch(e){}if(g&&POR[g]){cur=g;q.value=nom(g);$('cmLimpiar').hidden=false;pintar()}regalo();vozIdioma();
})();</script>`;

// ---------- rutas: datos, recuadro para municipalidades y página por comuna ----------
async function tcmRuta(p, u, ctx) {
  if (p === "/comunas/hoy.json") {
    const cm = await tcmLeer(ctx);
    const hoy = fechaChile();
    const d = cm ? cm.d : { noticias: {} };
    const noticias = {};
    for (const [c, L] of Object.entries(d.noticias || {})) { const v = (L || []).filter((x) => tcmVigente(x, hoy)); if (v.length) noticias[c] = v; }
    return new Response(JSON.stringify({ fecha: d.fecha || hoy, generado: d.generado || "", noticias }), { headers: { "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "public, max-age=600", "Access-Control-Allow-Origin": "*", ...SEGURIDAD } });
  }
  if (p === "/comuna.js") {
    return new Response(TCM_WIDGET, { headers: { "Content-Type": "application/javascript; charset=utf-8", "Cache-Control": "public, max-age=3600",
      "Access-Control-Allow-Origin": "*" } });
  }
  const m = /^\/comuna\/([a-z0-9-]{2,40})\/?$/.exec(p);
  if (m) {
    const id = m[1], c = TCM_POR[id];
    if (!c) return null;
    const cm = await tcmLeer(ctx), hoy = fechaChile();
    const L = ((cm && cm.d.noticias) ? cm.d.noticias[id] || [] : []).filter((x) => tcmVigente(x, hoy));
    const tit = `Noticias de ${c.n} hoy · Municipalidad de ${c.n} · Cofrade News`;
    const desc = L.length ? `${L.length} noticias vigentes de la Municipalidad de ${c.n} (${c.r}): ${L.map((x) => x.h).join("; ")}`.slice(0, 300)
      : `Noticias de servicio de la Municipalidad de ${c.n}, ${c.r}: obras, trámites, ferias, actividades y avisos, cada mañana en Cofrade News.`;
    const ld = { "@context": "https://schema.org", "@type": "CollectionPage", name: tit, description: desc, url: `https://${DOMINIO}/comuna/${id}`,
      about: { "@type": "AdministrativeArea", name: c.n, containedInPlace: { "@type": "AdministrativeArea", name: "Región de " + c.r } },
      mainEntity: { "@type": "ItemList", itemListElement: L.map((x, i) => ({ "@type": "ListItem", position: i + 1, name: x.h, url: x.u })) } };
    const cuerpo = `<section style="border:0"><span class="kicker">Tu Comuna Hoy · ${esc(c.r)}</span><h1>Noticias de ${esc(c.n)} hoy</h1>
<p class="lede">Lo que informa la Municipalidad de ${esc(c.n)}: obras, trámites, ferias, actividades y avisos vigentes, con su fuente oficial.</p>
${L.length ? `<ol style="list-style:none;padding:0">${L.map((x) => `<li style="padding:14px 0;border-bottom:1px solid #e6dfcf"><div style="font-size:13px;color:#5b6678">${esc(x.t)} · Publicada el ${esc(x.d)}${x.vt ? " · " + esc(x.vt) : ""}</div><h2 style="font-size:22px;margin:6px 0">${esc(x.h)}</h2><p>${esc(x.p)}</p><a href="${esc(x.u)}" rel="noopener" target="_blank">${x.fu ? "Fuente: " + esc(x.fu) : "Fuente oficial: Municipalidad de " + esc(c.n)}</a></li>`).join("")}</ol>`
      : `<p>Hoy no hay noticias vigentes de la Municipalidad de ${esc(c.n)}. Revisamos su página oficial cada mañana.</p>`}
<p><a class="btn oro" href="/edicion#tu-comuna">Ver «Tu Comuna Hoy» en la edición del día →</a></p></section>
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>`;
    const r = html(marco({ titulo: tit, descripcion: desc, cuerpo, canonica: `https://${DOMINIO}/comuna/${id}` }));
    if (!L.length) r.headers.set("X-Robots-Tag", "noindex");   // sin noticias no se ofrece a Google (página vacía)
    return r;
  }
  return null;
}
async function tcmSitemap(ctx) {   // solo las comunas con noticias vigentes
  const cm = await tcmLeer(ctx), hoy = fechaChile();
  if (!cm) return [];
  return Object.entries(cm.d.noticias || {}).filter(([c, L]) => TCM_POR[c] && (L || []).some((x) => tcmVigente(x, hoy)))
    .map(([c]) => [`https://${DOMINIO}/comuna/${c}`, hoy]);
}

// El recuadro para el sitio de la municipalidad: <script src="https://www.cofrad.es/comuna.js" data-comuna="temuco" data-idioma="es" async>
const TCM_WIDGET = `(function(){var s=document.currentScript;if(!s)return;var id=(s.getAttribute('data-comuna')||'').toLowerCase().replace(/[^a-z0-9-]/g,''),l=(s.getAttribute('data-idioma')||'es').slice(0,2);
var T={es:['Tu Comuna Hoy','Noticias de la municipalidad, resumidas por','Ver más en','Fuente oficial'],en:['Your town today','Municipal news, summarized by','More at','Official source'],pt:['Sua comuna hoje','Notícias do município, resumidas por','Mais em','Fonte oficial'],fr:['Votre commune aujourd\\u2019hui','Actualités municipales, résumées par','Plus sur','Source officielle'],de:['Ihre Gemeinde heute','Gemeindenachrichten, zusammengefasst von','Mehr auf','Offizielle Quelle']};var t=T[l]||T.es;
var h=document.createElement('div');s.parentNode.insertBefore(h,s);var r=h.attachShadow?h.attachShadow({mode:'open'}):h;
function e(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
fetch('https://www.cofrad.es/comunas/hoy.json').then(function(x){return x.json()}).then(function(d){var L=((d.noticias||{})[id]||[]).slice(0,4);
r.innerHTML='<style>.c{font:15px/1.45 system-ui,sans-serif;border:1px solid #e6dfcf;border-radius:12px;overflow:hidden;max-width:520px;background:#fff;color:#0B1F3A}.t{background:#0B1F3A;color:#F4EEDF;padding:10px 14px;font-weight:700}ul{margin:0;padding:6px 14px 4px 30px}li{margin:8px 0}a{color:#8a6418}.p{padding:6px 14px 12px;font-size:12px;color:#5b6678}</style><div class="c" lang="'+e(l)+'"><div class="t">'+e(t[0])+'</div><ul>'+(L.length?L.map(function(x){return '<li><b>'+e(x.h)+'</b><br>'+e(x.p)+' <a href="'+e(x.u)+'" target="_blank" rel="noopener">'+e(t[3])+'</a></li>'}).join(''):'<li>…</li>')+'</ul><div class="p">'+e(t[1])+' <a href="https://www.cofrad.es/comuna/'+e(id)+'?w=1" target="_blank" rel="noopener">Cofrade News</a> · '+e(t[2])+' <a href="https://www.cofrad.es/edicion#tu-comuna" target="_blank" rel="noopener">cofrad.es</a></div></div>'}).catch(function(){})})();`;
