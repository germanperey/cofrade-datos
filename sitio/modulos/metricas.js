// 26-11-2026 · Eventos anónimos, sin cookies ni datos personales. Germán, con una revisión externa: «si no sabes qué sección concentra
// el tiempo de lectura, en qué minuto abandonan el audio o qué módulo empuja clics a Socios, estás navegando a ciegas. Incorpora eventos
// anónimos (sin cookies) para ver retención real». El tiempo por sección ya se medía (tabla lectura, «Mapa de calor» del Panel). Esto
// suma: minuto en que se deja el audio, clics a Socios con su origen (banner, botón, portada), compartir un gráfico, suscripciones y
// Telegram. Se guarda SOLO un contador por día y por nombre de evento (tabla eventos): ni IP, ni identificador, ni hora exacta. El
// navegador no guarda nada para medir. Nombres permitidos: lista fija abajo; lo demás se ignora.
const EVENTOS_TABLA = "CREATE TABLE IF NOT EXISTS eventos (fecha TEXT NOT NULL, nombre TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (fecha, nombre))";
const EV_OK = /^(audio_inicio|audio_min_(?:[0-9]|[12][0-9]|30)|socios_(?:banner(?:_[a-z]{3,16})?|boton|portada|ventana|otro)|compartir_grafico(?:_[a-z]{3,10})?|suscripcion_correo|telegram|favoritas_guardadas|aguja_vista|vuelta_(?:nuevo|1d|2a7d|8a30d|mas30d)|(?:ir|escuchar)_(?:correo|telegram|whatsapp|escuchar|web)|radio_[a-z]{3,14}|buscar_(?:pj|sub|fz|cg)|radios_(?:pagina|antena|internet|ciudad)|preguntale_(?:buscar|clic|sin)|alertas_(?:si|no)|pdf_medida(?:_error)?|edad_(?:[0-9]|[12][0-9]|30))$/;
const EV_NOMBRES = {
  audio_inicio: "Empezaron a escuchar el audio", preguntale_buscar: "Preguntaron a Cofrade News (Índice)", pdf_medida: "Descargaron su PDF a la medida", edad_0: "Lectores nuevos (cohortes)", pdf_medida_error: "PDF a la medida falló (recibieron el resumen general)", preguntale_clic: "Abrieron una respuesta de «Pregúntale»", preguntale_sin: "Preguntas sin respuesta en el archivo",
  alertas_si: "Activaron alertas al celular", alertas_no: "No pudieron activar alertas", suscripcion_correo: "Dejaron su correo (portada)", telegram: "Abrieron el canal de Telegram",
  compartir_grafico: "Compartieron un gráfico", favoritas_guardadas: "Eligieron sus secciones favoritas", aguja_vista: "Vieron «Lo que mueve la aguja»",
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
var seg=0,ini=false,ult=0;function suena(){try{if(window.speechSynthesis&&speechSynthesis.speaking&&!speechSynthesis.paused)return true}catch(e){}var a=document.querySelectorAll('audio,video');for(var i=0;i<a.length;i++)if(!a[i].paused&&!a[i].ended)return true;return false}
setInterval(function(){if(document.hidden)return;if(suena()){seg++;if(!ini){ini=true;cnEv('audio_inicio')}}},1000);
function cierre(){if(!ini||seg===ult)return;ult=seg;var m=Math.min(30,Math.floor(seg/60));q=q.filter(function(x){return x.indexOf('audio_min_')!==0});q.push('audio_min_'+m)}
try{var hoy=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date()),u=localStorage.getItem('cn-ultima');if(u!==hoy){var d=u?Math.round((Date.parse(hoy)-Date.parse(u))/864e5):-1;cnEv(d<0||isNaN(d)?'vuelta_nuevo':d<=1?'vuelta_1d':d<=7?'vuelta_2a7d':d<=30?'vuelta_8a30d':'vuelta_mas30d');localStorage.setItem('cn-ultima',hoy);var pr=localStorage.getItem('cn-primera');if(!pr){pr=u?'antiguo':hoy;localStorage.setItem('cn-primera',pr)}if(pr!=='antiguo'){var k=Math.round((Date.parse(hoy)-Date.parse(pr))/864e5);if(k>=0&&k<=30)cnEv('edad_'+k)}}}catch(e){}
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href],button');if(!a)return;var h=a.getAttribute('href')||'';
if(/^\\/socios/.test(h)||a.hasAttribute('data-cnb')){var o=(h.match(/[?&]o=banner-([a-z]{3,16})/)||[])[1];cnEv(o?'socios_banner_'+o:a.closest('.lujo,.puente')?'socios_portada':/banner/.test(h)?'socios_banner':'socios_boton')}
var ev=a.getAttribute('data-cn-ev');if(ev)cnEv(ev)},true)})()</script>`;
// 29-11-2026 · Recurrencia (Germán aprobó medirla: «avanza con los pasos 1 y 2»). Hasta hoy el sitio no podía saber si alguien
// vuelve: la huella del visitante cambia cada día a propósito. Ahora el navegador guarda SOLO la fecha de su última visita
// («cn-ultima», nunca sale del aparato) y, una vez al día, manda un contador sin identificador: nuevo, volvió al día siguiente,
// en 2 a 7 días, en 8 a 30 días o después. Ni cookie, ni ID, ni IP: el servidor solo suma cuántos de cada tipo hubo cada día.
function bloqueRecurrencia(filas) {
  const n = {}; for (const r of filas || []) n[r.nombre] = Number(r.n || 0);
  const k = ["vuelta_nuevo", "vuelta_1d", "vuelta_2a7d", "vuelta_8a30d", "vuelta_mas30d"], tot = k.reduce((a, x) => a + (n[x] || 0), 0);
  const vuelven = tot - (n.vuelta_nuevo || 0), pct = (x) => (tot ? Math.round((x / tot) * 1000) / 10 : 0).toString().replace(".", ",") + " %";
  const nom = { vuelta_nuevo: "Primera vez (o borró su navegador)", vuelta_1d: "Volvió al día siguiente", vuelta_2a7d: "Volvió en 2 a 7 días", vuelta_8a30d: "Volvió en 8 a 30 días", vuelta_mas30d: "Volvió después de 30 días" };
  const filasT = k.map((x) => `<tr><td>${nom[x]}</td><td style="text-align:right">${n[x] || 0}</td><td style="text-align:right">${pct(n[x] || 0)}</td></tr>`).join("");
  const radios = Object.entries(n).filter(([x]) => /^radio_|^radios_/.test(x)).sort((a, b) => b[1] - a[1]);
  const filasR = radios.length ? radios.map(([x, v]) => `<tr><td>${x.replace("radios_", "Radios · ").replace("radio_", "Abrió la radio · ")}</td><td style="text-align:right">${v}</td></tr>`).join("") : `<tr><td>Aún no hay aperturas de radios</td><td></td></tr>`;
  return `<section id="recurrencia"><h3 class="tit-g">¿Vuelven los lectores? (anónimo)</h3>
<p class="sub">Cada aparato cuenta una vez al día. <b>${vuelven}</b> de <b>${tot}</b> visitas diarias fueron de lectores que ya habían venido (<b>${pct(vuelven)}</b>). Se mide desde el 29-11-2026: los primeros días casi todo sale «primera vez».</p>
<div class="dos d2"><div class="tarjeta"><table class="tabla"><tr><th>Tipo de visita</th><th style="text-align:right">Visitas</th><th style="text-align:right">%</th></tr>${filasT}</table></div>
<div class="tarjeta"><div class="pn-desliza" tabindex="0" aria-label="Piloto «Radios de noticias»: lista con barra para subir y bajar"><table class="tabla"><thead><tr><th>Piloto «Radios de noticias»</th><th style="text-align:right">Veces</th></tr></thead><tbody>${filasR}</tbody></table></div>${radios.length > 6 ? `<p class="sub" style="margin:10px 0 0">${radios.length} filas · desliza dentro del recuadro para ver todas</p>` : ""}</div></div></section>`;   // 11-12-2026 (regla 201 bis, Germán: «que no sea tan larga verticalmente… una barra para desplazarse»)
}
// Para /panel: eventos del período, con nombres en simple y el abandono del audio por minuto
function bloqueEventos(filas) {
  const n = {}, audio = [];
  for (const r of filas || []) n[r.nombre] = Number(r.n || 0);
  for (let m = 0; m <= 30; m++) if (n["audio_min_" + m]) audio.push([m, n["audio_min_" + m]]);
  const socios = Object.entries(n).filter(([k]) => k.startsWith("socios_")).sort((a, b) => b[1] - a[1]);
  const fila = (a, b) => `<tr><td>${a}</td><td style="text-align:right">${b}</td></tr>`;
  const base = Object.entries(EV_NOMBRES).map(([k, t]) => fila(t, n[k] || 0)).join("");
  const so = socios.length ? socios.map(([k, v]) => fila("Clic a Socios · " + k.replace("socios_", "").replace("banner_", "banner ").replace("_", " "), v)).join("") : fila("Clics a Socios", 0);
  const au = audio.length ? audio.map(([m, v]) => fila(m === 0 ? "Dejó el audio antes del minuto 1" : m === 30 ? "Escuchó 30 minutos o más" : `Dejó el audio en el minuto ${m}`, v)).join("")
    : fila("Aún no hay escuchas medidas", "");
  return `<section id="eventos"><h3 class="tit-g">Qué hacen los lectores (anónimo, sin cookies)</h3>
<p class="sub">Contadores por día, sin datos personales. Sirven para ver qué empuja suscripciones y en qué minuto se deja el audio.</p>
<div class="dos d2"><div class="tarjeta"><table class="tabla">${base}${so}</table></div><div class="tarjeta"><table class="tabla">${au}</table></div></div></section>`;
}
