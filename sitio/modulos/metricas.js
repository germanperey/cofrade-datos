// 26-11-2026 · Eventos anónimos, sin cookies ni datos personales. Germán, con una revisión externa: «si no sabes qué sección concentra
// el tiempo de lectura, en qué minuto abandonan el audio o qué módulo empuja clics a Socios, estás navegando a ciegas. Incorpora eventos
// anónimos (sin cookies) para ver retención real». El tiempo por sección ya se medía (tabla lectura, «Mapa de calor» del Panel). Esto
// suma: minuto en que se deja el audio, clics a Socios con su origen (banner, botón, portada), compartir un gráfico, suscripciones y
// Telegram. Se guarda SOLO un contador por día y por nombre de evento (tabla eventos): ni IP, ni identificador, ni hora exacta. El
// navegador no guarda nada para medir. Nombres permitidos: lista fija abajo; lo demás se ignora.
const EVENTOS_TABLA = "CREATE TABLE IF NOT EXISTS eventos (fecha TEXT NOT NULL, nombre TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (fecha, nombre))";
const EV_OK = /^(audio_inicio|audio_min_(?:[0-9]|[12][0-9]|30)|socios_(?:banner(?:_[a-z]{3,16})?|boton|portada|ventana|otro)|compartir_grafico(?:_[a-z]{3,10})?|suscripcion_correo|telegram|favoritas_guardadas|aguja_vista|vuelta_(?:nuevo|1d|2a7d|8a30d|mas30d)|(?:ir|escuchar)_(?:correo|telegram|whatsapp|escuchar|web|youtube|bluesky)|radio_[a-z]{3,14}|buscar_(?:pj|sub|fz|cg)|radios_(?:pagina|antena|internet|ciudad)|preguntale_(?:buscar|clic|sin)|alertas_(?:si|no)|pdf_medida(?:_error)?|podcast_abrir|compat_(?:tarjeta|compartir|bajar)|simple_abrir|pod_(?:inicio|fin|es|en|min_(?:[0-9]|1[0-9]|20)|p_[a-z]{3,10})|cwv_(?:lcp|inp|cls)_(?:bueno|mejorar|malo)|invita_(?:vista|si|cerrar|vista_efem|si_efem)|alertas_oferta(?:_si|_no)?|dia_(?:abrir|ir)|resumen_(?:abrir|play|fin)|mas_abrir|edad_(?:[0-9]|[12][0-9]|30)|juego_(?:ajedrez|cruci|gemas|pelea|rostro)|ajedrez_gana|cruci_completo|gemas_nivel_(?:[1-9]|1[0-9]|20)|gemas_pierde|pelea_gana_[0-2]|rostro_resuelto|juegos_idioma_(?:es|en|pt|fr|de)|flot_[vcx]_[a-z]{3,12}|juegos_(?:portada|seccion_[a-z]{4,8}))$/;   // regla 386: juegos
const EV_NOMBRES = {
  audio_inicio: "Empezaron a escuchar el audio", preguntale_buscar: "Preguntaron a Cofrade News (Índice)", pdf_medida: "Descargaron su PDF a la medida", edad_0: "Lectores nuevos (cohortes)", pdf_medida_error: "PDF a la medida falló (recibieron el resumen general)", preguntale_clic: "Abrieron una respuesta de «Pregúntale»", preguntale_sin: "Preguntas sin respuesta en el archivo",
  alertas_si: "Activaron alertas al celular", alertas_no: "No pudieron activar alertas", suscripcion_correo: "Dejaron su correo (portada)", telegram: "Abrieron el canal de Telegram",
  compartir_grafico: "Compartieron un gráfico", favoritas_guardadas: "Eligieron sus secciones favoritas", aguja_vista: "Vieron «Lo que mueve la aguja»",
  podcast_abrir: "Abrieron Radio Cofradía (podcasts)", pod_inicio: "Empezaron a escuchar un podcast", pod_es: "Escucharon un podcast en español", pod_en: "Escucharon un podcast en inglés", pod_fin: "Escucharon un podcast hasta el final",
  dia_abrir: "Abrieron la ventana «Tu día en 10 segundos»", dia_ir: "Desde esa ventana saltaron a una sección", resumen_abrir: "Tocaron «Resumen» en el Índice", resumen_play: "Empezaron el resumen en audio de 3 minutos", resumen_fin: "Escucharon el resumen hasta el final", mas_abrir: "Abrieron «Más secciones» (secciones cortas)",
  invita_vista: "Vieron la invitación a suscribirse (tras leer una sección)", invita_si: "Se suscribieron desde esa invitación", invita_cerrar: "Cerraron la invitación",
  invita_vista_efem: "Vieron la invitación a suscribirse antes de Efemérides", invita_si_efem: "Se suscribieron desde la invitación antes de Efemérides",
  compat_tarjeta: "Tocaron «Compartir tarjeta» de la compatibilidad", compat_compartir: "Compartieron la tarjeta de compatibilidad", compat_bajar: "Descargaron la tarjeta de compatibilidad", simple_abrir: "Abrieron una ampolleta (explicación en simple)",
  alertas_oferta: "Vieron la oferta de alertas (2.ª visita)", alertas_oferta_si: "Aceptaron la oferta de alertas", alertas_oferta_no: "Dijeron «ahora no» a las alertas",
};
async function recibirEventos(req, env) {
  const nada = new Response(null, { status: 204 });
  try {
    if (!env.DB || !ORIGEN_OK(req)) return nada;
    if (!(await bajoLimite(env, "e:" + (await huellaVisitante(req, env, fechaChile(), false))))) return nada;
    const t = await leerCuerpo(req, 2000);
    if (!t) return nada;
    const lista = [...new Set((JSON.parse(t).e || []).map(String).filter((x) => EV_OK.test(x)))].slice(0, 12);
    if (!lista.length) return nada;
    await env.DB.prepare(EVENTOS_TABLA).run();
    const f = fechaChile();
    await env.DB.batch(lista.map((x) => env.DB.prepare("INSERT INTO eventos (fecha, nombre, n) VALUES (?, ?, 1) ON CONFLICT(fecha, nombre) DO UPDATE SET n = n + 1").bind(f, x)));
  } catch { /* nunca molesta al lector */ }
  return nada;
}
// En el navegador: window.cnEv('nombre') junta eventos y los manda al salir o cada 20 s. El audio se mide mirando si suena la voz del
// diario (speechSynthesis o un <audio>), segundo a segundo; al salir se manda el minuto en que se dejó de escuchar.
const EVENTOS_JS = `<script>(function(){if(window.cnEv)return;var q=[];function env(){if(!q.length||!navigator.sendBeacon)return;try{navigator.sendBeacon('/e',JSON.stringify({e:q.splice(0,12)}))}catch(e){}}
window.cnEv=function(n){if(q.indexOf(n)<0)q.push(n);if(q.length>=12)env()};setInterval(env,20000);
document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden'){cierre();env()}});addEventListener('pagehide',function(){cierre();env()});
var seg=0,ini=false,ult=0;function suena(){try{if(window.speechSynthesis&&speechSynthesis.speaking&&!speechSynthesis.paused)return true}catch(e){}var a=document.querySelectorAll('audio:not([data-cn-pod]),video');for(var i=0;i<a.length;i++)if(!a[i].paused&&!a[i].ended)return true;return false}
var ps=0,pini=false,pult=0;function suenaPod(){var a=document.querySelector('audio[data-cn-pod]');return !!(a&&!a.paused&&!a.ended)}
setInterval(function(){if(document.hidden)return;if(suena()){seg++;if(!ini){ini=true;cnEv('audio_inicio')}}if(suenaPod()){ps++;if(!pini){pini=true;cnEv('pod_inicio')}}},1000);
/* 12-12-2026 (mejora 15): Core Web Vitals reales del lector, solo su categoria (bueno, mejorar, malo) con los umbrales de Google; ni tiempos exactos ni URL. */var cw={lcp:0,inp:0,cls:0},cwHecho=false;try{new PerformanceObserver(function(l){var e=l.getEntries();if(e.length)cw.lcp=e[e.length-1].startTime}).observe({type:'largest-contentful-paint',buffered:true})}catch(e){}try{new PerformanceObserver(function(l){l.getEntries().forEach(function(x){if(x.interactionId&&x.duration>cw.inp)cw.inp=x.duration})}).observe({type:'event',buffered:true,durationThreshold:40})}catch(e){}try{var cs=0,cv=0,c0=0,c1=0;new PerformanceObserver(function(l){l.getEntries().forEach(function(x){if(x.hadRecentInput)return;if(cs&&x.startTime-c1<1000&&x.startTime-c0<5000){cs+=x.value}else{cs=x.value;c0=x.startTime}c1=x.startTime;if(cs>cv)cv=cs});cw.cls=cv}).observe({type:'layout-shift',buffered:true})}catch(e){}function cwvCierre(){if(cwHecho)return;cwHecho=true;function k(v,a,b){return v<=a?'bueno':v<=b?'mejorar':'malo'}if(cw.lcp)q.push('cwv_lcp_'+k(cw.lcp,2500,4000));if(cw.inp)q.push('cwv_inp_'+k(cw.inp,200,500));q.push('cwv_cls_'+k(cw.cls,0.1,0.25))}
function cierre(){cwvCierre();if(ini&&seg!==ult){ult=seg;var m=Math.min(30,Math.floor(seg/60));q=q.filter(function(x){return x.indexOf('audio_min_')!==0});q.push('audio_min_'+m)}if(pini&&ps!==pult){pult=ps;var k=Math.min(20,Math.floor(ps/60));q=q.filter(function(x){return x.indexOf('pod_min_')!==0});q.push('pod_min_'+k)}}
try{var hoy=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date()),u=localStorage.getItem('cn-ultima');if(u!==hoy){var d=u?Math.round((Date.parse(hoy)-Date.parse(u))/864e5):-1;cnEv(d<0||isNaN(d)?'vuelta_nuevo':d<=1?'vuelta_1d':d<=7?'vuelta_2a7d':d<=30?'vuelta_8a30d':'vuelta_mas30d');localStorage.setItem('cn-ultima',hoy);localStorage.setItem('cn-dias',String((+localStorage.getItem('cn-dias')||(u?1:0))+1));var pr=localStorage.getItem('cn-primera');if(!pr){pr=u?'antiguo':hoy;localStorage.setItem('cn-primera',pr)}if(pr!=='antiguo'){var k=Math.round((Date.parse(hoy)-Date.parse(pr))/864e5);if(k>=0&&k<=30)cnEv('edad_'+k)}}}catch(e){}
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href],button');if(!a)return;var h=a.getAttribute('href')||'';
if(/^\\/socios/.test(h)||a.hasAttribute('data-cnb')){var o=(h.match(/[?&]o=banner-([a-z]{3,16})/)||[])[1];cnEv(o?'socios_banner_'+o:a.closest('.lujo,.puente')?'socios_portada':/banner/.test(h)?'socios_banner':'socios_boton')}
var ev=a.getAttribute('data-cn-ev');if(ev)cnEv(ev)},true)})()</script>`;
// 29-11-2026 · Recurrencia (Germán aprobó medirla: «avanza con los pasos 1 y 2»). Hasta hoy el sitio no podía saber si alguien
// vuelve: la huella del visitante cambia cada día a propósito. Ahora el navegador guarda SOLO la fecha de su última visita
// («cn-ultima», nunca sale del aparato) y, una vez al día, manda un contador sin identificador: nuevo, volvió al día siguiente,
// en 2 a 7 días, en 8 a 30 días o después. Ni cookie, ni ID, ni IP: el servidor solo suma cuántos de cada tipo hubo cada día.
// 11-12-2026 05:03 (regla 212, Germán: «Falta agregar una columna con el "País" de cada radio seleccionada»): el evento guarda solo el
// código de la radio (radio_<id>); el nombre y el país salen de las listas de radios.js (RADIOS de Chile y RADIOS_MUNDO). Los eventos
// que no son una radio (abrir, cerrar, cambiar de país…) se rotulan como acciones del reproductor.
let _RAD_MAPA = null;
const RAD_ACCIONES = { radio_abrir: "Abrió el reproductor", radio_cerrar: "Cerró el reproductor", radio_pais: "Cambió de país", radio_lista: "Eligió otra radio de la lista",
  radios_pagina: "Abrió la página de radios", radios_antena: "Eligió escuchar por antena", radios_internet: "Eligió escuchar por internet", radios_ciudad: "Eligió una ciudad (antena)" };
// 14-12-2026 (regla 323): Radio Cofradía 24 horas. Cuántos entraron en vivo y cuántas cuñas sonaron, en total y por marca (sirve para
// mostrar a cada auspiciador cuántas veces se escuchó su aviso).
const RAD_24 = { radio_vivo: "Entró a Radio Cofradía en vivo (24 h)", radio_cuna: "Cuñas que sonaron (todas)", radio_cestacion: "Cuña: identificación de la radio",
  radio_ccaddie: "Cuña: Caddie Golf", radio_cmegabots: "Cuña: Megabots", radio_cinbestu: "Cuña: Inbestu", radio_clibro: "Cuña: libro «100 Historias»",
  radio_csuscribete: "Cuña: suscríbete a Cofrade News", radio_cpublicita: "Cuña: publicita en Cofrade News", radio_calertas: "Cuña: alertas al celular", radio_cinvita: "Cuña: invitación a «Escuchar en vivo»",
  radio_invita: "Invitación a «Escuchar en vivo» tras un programa elegido (regla 372)" };
function radioDe(ev) {
  if (RAD_ACCIONES[ev]) return { n: RAD_ACCIONES[ev], p: "Todas" };
  if (RAD_24[ev]) return { n: RAD_24[ev], p: "Radio Cofradía 24 h" };
  if (!_RAD_MAPA) {
    _RAD_MAPA = {};
    try { for (const r of RADIOS) _RAD_MAPA[r.id] = { n: r.nombre, p: "Chile" }; } catch { /* sin lista */ }
    try { for (const [pais, , lista] of RADIOS_MUNDO) for (const r of lista || []) if (!_RAD_MAPA[r[0]]) _RAD_MAPA[r[0]] = { n: r[1], p: pais }; } catch { /* sin lista */ }
  }
  const id = ev.replace(/^radios?_/, ""), m = _RAD_MAPA[id];
  return m ? { n: esc(m.n), p: esc(m.p) } : { n: "Radio · " + esc(id), p: "Sin dato" };
}
function bloqueRecurrencia(filas) {
  const n = {}; for (const r of filas || []) n[r.nombre] = Number(r.n || 0);
  const k = ["vuelta_nuevo", "vuelta_1d", "vuelta_2a7d", "vuelta_8a30d", "vuelta_mas30d"], tot = k.reduce((a, x) => a + (n[x] || 0), 0);
  const vuelven = tot - (n.vuelta_nuevo || 0), pct = (x) => (tot ? Math.round((x / tot) * 1000) / 10 : 0).toString().replace(".", ",") + " %";
  const nom = { vuelta_nuevo: "Primera vez (o borró su navegador)", vuelta_1d: "Volvió al día siguiente", vuelta_2a7d: "Volvió en 2 a 7 días", vuelta_8a30d: "Volvió en 8 a 30 días", vuelta_mas30d: "Volvió después de 30 días" };
  const filasT = k.map((x) => `<tr><td>${nom[x]}</td><td style="text-align:right">${n[x] || 0}</td><td style="text-align:right">${pct(n[x] || 0)}</td></tr>`).join("");
  const radios = Object.entries(n).filter(([x]) => /^radio_|^radios_/.test(x)).sort((a, b) => b[1] - a[1]);
  const filasR = radios.length ? radios.map(([x, v]) => { const r = radioDe(x);
    return `<tr><td>${r.n}</td><td class="rad-pais">${r.p}</td><td style="text-align:right">${v}</td></tr>`; }).join("") : `<tr><td>Aún no hay aperturas de radios</td><td></td><td></td></tr>`;
  return `<section id="recurrencia"><h3 class="tit-g">¿Vuelven los lectores? (anónimo)</h3>
<p class="sub">Cada aparato cuenta una vez al día. <b>${vuelven}</b> de <b>${tot}</b> visitas diarias fueron de lectores que ya habían venido (<b>${pct(vuelven)}</b>). Se mide desde el 29-11-2026: los primeros días casi todo sale «primera vez».</p>
<div class="dos d2"><div class="tarjeta"><table class="tabla"><tr><th>Tipo de visita</th><th style="text-align:right">Visitas</th><th style="text-align:right">%</th></tr>${filasT}</table></div>
<div class="tarjeta"><div class="pn-desliza" tabindex="0" aria-label="Piloto «Radios de noticias»: lista con barra para subir y bajar"><table class="tabla"><thead><tr><th>Piloto «Radios de noticias»</th><th>País</th><th style="text-align:right">Veces</th></tr></thead><tbody>${filasR}</tbody></table></div>${radios.length > 6 ? `<p class="sub" style="margin:10px 0 0">${radios.length} filas · desliza dentro del recuadro para ver todas</p>` : ""}</div></div></section>`;   // 11-12-2026 (regla 201 bis, Germán: «que no sea tan larga verticalmente… una barra para desplazarse»)
}
// Para /panel: eventos del período, con nombres en simple y el abandono del audio por minuto.
// 11-12-2026 04:45 (regla 203, Germán: «ampliar el espacio… esos valores diarios debes compararlos contra algo concreto (por ejemplo,
// contra el día que más alto han sido esos valores, para tener un parámetro de referencia)»): cada fila muestra el total del período,
// el último día y el récord de un solo día con su fecha, más una barra «último día contra el récord». El audio muestra qué parte de las
// personas que lo dejaron lo hizo en cada minuto.
const EV_FECHA = (f) => (f ? `${String(f).slice(8, 10)}-${String(f).slice(5, 7)}` : "");
const EV_MIL = (x) => Number(x || 0).toLocaleString("es-CL");
function bloqueEventos(filas, recs, hasta) {
  const n = {}, ult = {}, rec = {}, audio = [];
  for (const r of filas || []) { n[r.nombre] = Number(r.n || 0); ult[r.nombre] = Number(r.ultimo || 0); }
  for (const r of recs || []) rec[r.nombre] = { v: Number(r.rec || 0), f: r.fecha };
  for (let m = 0; m <= 30; m++) if (n["audio_min_" + m]) audio.push([m, n["audio_min_" + m]]);
  const pod = []; for (let m = 0; m <= 20; m++) if (n["pod_min_" + m]) pod.push([m, n["pod_min_" + m]]);
  const progs = Object.entries(n).filter(([k]) => k.startsWith("pod_p_")).sort((a, b) => b[1] - a[1]);
  const socios = Object.entries(n).filter(([k]) => k.startsWith("socios_")).sort((a, b) => b[1] - a[1]);
  const barra = (v, r) => { if (!r) return `<span class="ev-sin">sin datos aún</span>`; const p = Math.min(100, Math.round((v / r) * 100));
    return `<span class="ev-barra" title="${p} % del récord"><i style="width:${Math.max(p, v ? 3 : 0)}%"></i></span><span class="ev-pct">${p} %</span>`; };
  const fila = (k, t) => { const R = rec[k] || { v: 0, f: "" };
    return `<tr><td class="ev-acc">${t}</td><td class="n" data-et="En el período">${EV_MIL(n[k])}</td><td class="n" data-et="Día ${EV_FECHA(hasta)}">${EV_MIL(ult[k])}</td><td class="n" data-et="Récord de un día">${R.v ? `${EV_MIL(R.v)}<br><small>el ${EV_FECHA(R.f)}</small>` : "0"}</td><td class="ev-comp" data-et="Ese día contra el récord">${barra(ult[k] || 0, R.v)}</td></tr>`; };
  const base = Object.entries(EV_NOMBRES).map(([k, t]) => fila(k, t)).join("");
  const so = socios.length ? socios.map(([k]) => fila(k, "Clic a Socios · " + k.replace("socios_", "").replace("banner_", "banner ").replace("_", " "))).join("") : `<tr><td>Clics a Socios</td><td class="n">0</td><td class="n">0</td><td class="n">0</td><td class="ev-comp"><span class="ev-sin">sin datos aún</span></td></tr>`;
  const totA = audio.reduce((a, [, v]) => a + v, 0), maxA = Math.max(1, ...audio.map(([, v]) => v));
  const au = audio.length ? audio.map(([m, v]) => `<tr><td class="ev-acc">${m === 0 ? "Dejó el audio antes del minuto 1" : m === 30 ? "Escuchó 30 minutos o más" : `Dejó el audio en el minuto ${m}`}</td><td class="n" data-et="Personas">${EV_MIL(v)}</td><td class="n" data-et="% del total">${Math.round((v / totA) * 1000) / 10} %</td><td class="ev-comp" data-et="Comparado con el minuto más alto"><span class="ev-barra"><i style="width:${Math.max(3, Math.round((v / maxA) * 100))}%"></i></span></td></tr>`.replace(/(\d)\.(\d) %/, "$1,$2 %")).join("")
    : `<tr><td>Aún no hay escuchas medidas</td><td></td><td></td><td></td></tr>`;
  const totP = pod.reduce((a, [, v]) => a + v, 0), maxP = Math.max(1, ...pod.map(([, v]) => v));
  const pd = pod.length ? pod.map(([m, v]) => `<tr><td class="ev-acc">${m === 0 ? "Dejó el podcast antes del minuto 1" : m === 20 ? "Escuchó 20 minutos o más" : `Dejó el podcast en el minuto ${m}`}</td><td class="n">${EV_MIL(v)}</td><td class="n">${Math.round((v / totP) * 100)} %</td><td class="ev-comp"><span class="ev-barra"><i style="width:${Math.max(3, Math.round((v / maxP) * 100))}%"></i></span></td></tr>`).join("") : `<tr><td>Aún no hay escuchas de podcasts medidas (se mide desde el 12-12-2026)</td><td></td><td></td><td></td></tr>`;
  const pp = progs.length ? progs.map(([k, v]) => `<tr><td class="ev-acc">${esc(k.slice(6))}</td><td class="n">${EV_MIL(v)}</td></tr>`).join("") : `<tr><td>Aún sin programas escuchados</td><td class="n">0</td></tr>`;
  const cwvF = [["lcp", "Carga de lo principal (LCP)", "lo más grande de la pantalla aparece en menos de 2,5 s"], ["inp", "Respuesta al tocar (INP)", "la página responde en menos de 0,2 s"], ["cls", "Estabilidad (CLS)", "nada salta mientras se lee"]].map(([m, t, meta]) => {
    const b = n["cwv_" + m + "_bueno"] || 0, me = n["cwv_" + m + "_mejorar"] || 0, ma = n["cwv_" + m + "_malo"] || 0, tt = b + me + ma, pc = (x) => (tt ? Math.round((x / tt) * 100) : 0);
    const est = !tt ? "sin datos aún" : pc(b) >= 75 ? "✓ aprueba (75 % o más bueno)" : "✗ no aprueba (Google pide 75 % bueno)";
    return `<tr><td class="ev-acc">${t}<br><small>${meta}</small></td><td class="n">${tt}</td><td class="n">${pc(b)} %</td><td class="n">${pc(me)} %</td><td class="n">${pc(ma)} %</td><td>${est}</td></tr>`; }).join("");
  const cab = `<thead><tr><th>Qué hicieron</th><th class="n">En el período</th><th class="n">Día ${EV_FECHA(hasta)}<br><small>último completo</small></th><th class="n">Récord de un día</th><th>Ese día contra el récord</th></tr></thead>`;
  return `<section id="eventos"><h3 class="tit-g">Qué hacen los lectores (anónimo, sin cookies)</h3>
<p class="sub">Contadores por día, sin datos personales. Sirven para ver qué empuja suscripciones y en qué minuto se deja el audio. <b>Cómo se lee:</b> el «Récord de un día» es el día en que esa acción tuvo más veces desde que se mide; la barra muestra qué tan cerca de ese récord quedó el último día completo, el ${EV_FECHA(hasta)} (100 % = igualó el récord; hoy no se compara porque el día va a medias).</p>
<div class="tarjeta ev-t"><div class="tabla-scroll"><table class="tabla cm-tabla ev-tabla">${cab}<tbody>${base}${so}</tbody></table></div></div>
<div class="tarjeta ev-t" style="margin-top:16px"><h4 style="margin:0 0 6px">¿En qué minuto dejan el audio?</h4><p class="sub" style="margin:0 0 8px">De ${EV_MIL(totA)} personas que dejaron el audio en el período, qué parte lo dejó en cada minuto. Si se concentra en el minuto 0 o 1, conviene acortar o mejorar la entrada.</p><div class="tabla-scroll"><table class="tabla cm-tabla ev-tabla"><thead><tr><th>Minuto</th><th class="n">Personas</th><th class="n">% del total</th><th>Comparado con el minuto más alto</th></tr></thead><tbody>${au}</tbody></table></div></div>
<div class="dos d2" style="margin-top:16px"><div class="tarjeta ev-t"><h4 style="margin:0 0 6px">Podcasts: ¿en qué minuto los dejan?</h4><p class="sub" style="margin:0 0 8px">Radio Cofradía se mide aparte del audio de la edición. ${EV_MIL(totP)} personas dejaron un podcast en el período.</p><div class="tabla-scroll"><table class="tabla cm-tabla ev-tabla"><thead><tr><th>Minuto</th><th class="n">Personas</th><th class="n">%</th><th>Contra el más alto</th></tr></thead><tbody>${pd}</tbody></table></div></div>
<div class="tarjeta ev-t"><h4 style="margin:0 0 6px">Podcasts más escuchados</h4><p class="sub" style="margin:0 0 8px">Veces que alguien le dio «Escuchar» a cada programa.</p><table class="tabla"><thead><tr><th>Programa</th><th class="n">Veces</th></tr></thead><tbody>${pp}</tbody></table></div></div>
<div class="tarjeta ev-t" style="margin-top:16px"><h4 style="margin:0 0 6px">Velocidad real del sitio (Core Web Vitals)</h4><p class="sub" style="margin:0 0 8px">Medida en los aparatos de los lectores, no en un laboratorio. Google usa estas tres cifras para ordenar resultados: aprueba quien tiene 75 % o más de visitas en «bueno». Se mide desde el 12-12-2026.</p><div class="tabla-scroll"><table class="tabla cm-tabla ev-tabla"><thead><tr><th>Medida</th><th class="n">Visitas medidas</th><th class="n">Bueno</th><th class="n">Mejorar</th><th class="n">Malo</th><th>Resultado</th></tr></thead><tbody>${cwvF}</tbody></table></div></div></section>`;
}
