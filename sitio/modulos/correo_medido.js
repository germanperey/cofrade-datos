// =====================================================================================================================
// 01-12-2026 · Correo de las 7:00 medido, página para escuchar el resumen y Panel honesto.
// Germán, 12:33: «comencemos por los puntos 1, 2, 3 y 7 (pero en el resumen del punto 2, ese correo resumido deberá ir acompañado del
// audio de 2 a 3 minutos, y el link para ingresar al Newsletter, para medir si el lector clickea e ingresa a nuestro Diario)».
// - /ir/<fecha>?d=<canal>: el botón «Entrar al diario» del correo, de Telegram o de la página del audio. Suma 1 al evento ir_<canal> y lleva
//   a la edición. Solo cuenta una página abierta de verdad (Sec-Fetch-Mode «navigate», Sec-Fetch-Dest «document», sin robots ni nubes):
//   los antivirus de correo que revisan los enlaces solos no suman.
// - /escuchar/<fecha>?d=<canal>: el resumen en audio (2 a 3 minutos) con su reproductor y, debajo, el botón al diario. Suma escuchar_<canal>;
//   el reproductor ya mide cuántos empiezan y en qué minuto lo dejan (audio_inicio y audio_min_N, modulos/metricas.js).
// Los correos no pueden llevar el audio adentro: Kit no adjunta archivos y Gmail no reproduce audio dentro del correo. Por eso va el enlace.
// Sin cookies ni identificadores: solo contadores por día (tabla eventos), como el resto de la medición.
// =====================================================================================================================
const CANALES_CORREO = ["correo", "telegram", "whatsapp", "escuchar", "web", "youtube", "bluesky"];   // regla 565: también el video en redes
const canalDe = (u) => { const d = String(u.searchParams.get("d") || "").toLowerCase(); return CANALES_CORREO.includes(d) ? d : "web"; };

function esPersonaNavegando(req) {
  const ua = req.headers.get("User-Agent") || "", cab = (k) => String(req.headers.get(k) || "").toLowerCase();
  if (req.method !== "GET" || !ua || BOT_UA.test(ua) || /CofradeNews-/i.test(ua)) return false;
  if (cab("Sec-Fetch-Mode") !== "navigate" || cab("Sec-Fetch-Dest") !== "document") return false;
  if (/prefetch|prerender/i.test(cab("Sec-Purpose") + cab("Purpose"))) return false;
  return !ASN_NUBE.has(Number(req.cf && req.cf.asn));
}
async function sumarEvento(env, nombre) {
  if (!env.DB || !EV_OK.test(nombre)) return;
  await env.DB.prepare(EVENTOS_TABLA).run();
  await env.DB.prepare("INSERT INTO eventos (fecha, nombre, n) VALUES (?, ?, 1) ON CONFLICT(fecha, nombre) DO UPDATE SET n = n + 1").bind(fechaChile(), nombre).run();
}
async function irAlDiario(req, env, ctx, fecha) {
  const canal = canalDe(new URL(req.url));
  if (esPersonaNavegando(req)) { const t = sumarEvento(env, "ir_" + canal).catch(() => null); if (ctx && ctx.waitUntil) ctx.waitUntil(t); else await t; }
  const fuente = canal === "escuchar" ? "audio" : canal;
  return new Response(null, { status: 302, headers: { Location: `https://${DOMINIO}/edicion/${fecha}?utm_source=${fuente}`, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" } });
}
// 13-12-2026 · Regla 281. Germán: «5 botones que representan cada idioma, para escuchar el audio de acuerdo a la preferencia de cada
// suscriptor». El correo de las 7:00 es uno solo (en español) y lleva a esta página. Aquí el lector elige Español, English, Português,
// Français o Deutsch; la primera vez se elige solo por el idioma del celular, y la elección se recuerda en ese navegador. Si el audio de
// un idioma aún no está, suena el de español y se avisa. Publicado el 13-12-2026 a las 16:25.
const ESC_IDIOMAS_ACTIVO = true;   // 13-12-2026 16:25: Germán, «Publicar»
const ESC_IDIOMAS = `<style>.esc-idi{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 2px}.esc-idi button{font:inherit;font-size:.86rem;padding:6px 13px;border-radius:999px;border:1px solid var(--linea,#d6d3cc);background:transparent;color:inherit;cursor:pointer;line-height:1.2}
.esc-idi button[aria-pressed=true]{border-color:#b8860b;background:rgba(184,134,11,.12);font-weight:600}.esc-idi button:focus-visible{outline:2px solid #b8860b;outline-offset:2px}</style>
<div class="esc-idi" role="group" aria-label="Idioma del audio"><button type="button" data-l="es" lang="es">Español</button><button type="button" data-l="en" lang="en">English</button><button type="button" data-l="pt" lang="pt">Português</button><button type="button" data-l="fr" lang="fr">Français</button><button type="button" data-l="de" lang="de">Deutsch</button></div>`;
function escIdiomasJs(fecha) {
  return `<script>(function(){var a=document.getElementById('escAudio'),n=document.getElementById('escNota'),B=[].slice.call(document.querySelectorAll('.esc-idi button')),L=['es','en','pt','fr','de'],F='${fecha}',act='es';
function src(l){return '/audio/'+F+(l==='es'?'':'-'+l)+'.mp3'}
function marcar(l){act=l;B.forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-l')===l?'true':'false')})}
function poner(l,tocar){marcar(l);n.hidden=true;a.hidden=false;a.src=src(l);if(tocar){var p=a.play();if(p&&p.catch)p.catch(function(){})}}
a.addEventListener('error',function(){if(act!=='es'){n.textContent='Este idioma aún no está listo hoy: suena el resumen en español.';n.hidden=false;marcar('es');a.src=src('es');return}a.hidden=true;n.hidden=false});
B.forEach(function(b){b.addEventListener('click',function(){var l=b.getAttribute('data-l');try{localStorage.setItem('cn-audio-l',l)}catch(e){}poner(l,true)})});
var q=(new URLSearchParams(location.search).get('l')||'').slice(0,2),g='';try{g=localStorage.getItem('cn-audio-l')||''}catch(e){}
var nav=((navigator.languages&&navigator.languages[0])||navigator.language||'es').slice(0,2).toLowerCase();
var l=[q,g,nav].filter(function(x){return L.indexOf(x)>=0})[0]||'es';if(l==='es')marcar('es');else poner(l,false)})()</script>`;
}

async function paginaEscuchar(req, env, ctx, fecha) {
  const canal = canalDe(new URL(req.url));
  if (esPersonaNavegando(req)) { const t = sumarEvento(env, "escuchar_" + canal).catch(() => null); if (ctx && ctx.waitUntil) ctx.waitUntil(t); else await t; }
  const larga = esc(fechaLarga(fecha).toLowerCase()), ir = `/ir/${fecha}?d=escuchar`;
  const idiomas = ESC_IDIOMAS_ACTIVO || new URL(req.url).searchParams.get("v") === "idiomas";   // regla 281: demo con ?v=idiomas
  const cuerpo = `<style>.esc-caja{max-width:640px;margin:30px auto;padding:26px;border:1px solid var(--linea,#ddd);border-radius:18px;background:var(--papel,#fff)}
.esc-caja audio{width:100%;margin:18px 0 8px}.esc-caja .btn{display:inline-flex;justify-content:center;text-align:center;margin-top:16px}.esc-nota{font-size:.92rem;color:var(--suave,#666)}</style>
<section class="esc-caja" style="border-top:0"><span class="kicker">Resumen en audio · 2 a 3 minutos</span><h1 style="margin:.2em 0">Cofrade News del ${larga}</h1>
<p class="lede">Lo que mueve la aguja hoy, leído en voz alta. Toca ▶ para escuchar.</p>${idiomas ? ESC_IDIOMAS : ""}
<audio controls preload="metadata" src="/audio/${fecha}.mp3" id="escAudio">Tu navegador no reproduce audio: <a href="/audio/${fecha}.mp3">descarga el resumen</a>.</audio>
<p class="esc-nota" id="escNota" hidden>El audio de este día todavía se está preparando. Vuelve en unos minutos o lee el diario.</p>
<a class="btn oro" href="${ir}">Leer el diario completo de hoy</a>
<p class="esc-nota" style="margin-top:18px">Cada cifra con su fuente y su fecha. Si te sirve, compártelo: <a href="/?utm_source=compartir">www.cofrad.es</a></p></section>
${idiomas ? escIdiomasJs(fecha) : `<script>(function(){var a=document.getElementById('escAudio');if(a)a.addEventListener('error',function(){a.hidden=true;document.getElementById('escNota').hidden=false})})()</script>`}${EVENTOS_JS}`;
  return html(marco({ titulo: `Escuchar Cofrade News del ${fechaLarga(fecha).toLowerCase()}`, descripcion: "Resumen en audio de Cofrade News: 2 a 3 minutos con lo que mueve la aguja hoy.", cuerpo, canonica: `/escuchar/${fecha}` }), 200,
    { "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex" });
}

// El Worker no tiene reloj propio (Cloudflare gratis ya usa sus relojes en otros proyectos): igual que el Pulso, la visita a la portada es
// el reloj. Una vez cada 30 minutos en todo el mundo (candado en D1), sube a Kit los lectores pendientes y los códigos de referido.
async function kitRelojVisita(env) {
  try {
    if (!env.KIT_API_KEY || !env.DB) return "sin llave";
    const ahora = Date.now();
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('kit_reloj', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), ahora - 30 * 60000).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya hecho";
    return String(await kitSincronizar(env));
  } catch { return "error"; }
}

// ---------- Panel: lectores reales, correo de las 7:00 y referidos ----------
// «Visitantes» cuenta cada huella del día que pidió una página (los robots que se disfrazan de navegador también). «Con navegador real»
// cuenta los aparatos que corrieron el código de la página (los robots casi nunca lo hacen): es la cifra para decidir.
function bloqueLectoresReales(R, hoy) {
  const ch = {}, re = {};
  for (const x of R.chileDia || []) ch[x.fecha] = x;
  for (const x of R.realesDia || []) re[x.fecha] = x;
  const dias = [...new Set([...Object.keys(ch), ...Object.keys(re)])].sort().reverse().slice(0, 14);
  const n = (v) => Number(v || 0), pct = (a, b) => (b ? Math.round(a / b * 100) : 0) + " %";
  const fila = (f) => { const c = ch[f] || {}, r = re[f] || {}, u = n(c.u), cl = n(c.cl), nr = n(r.n), v = n(r.v);
    return `<tr><td style="white-space:nowrap">${f.split("-").reverse().join("-")}${f === hoy ? " (en curso)" : ""}</td><td style="text-align:right">${u}</td><td style="text-align:right">${cl}</td><td style="text-align:right">${pct(u - cl, u)}</td><td style="text-align:right"><b>${nr}</b></td><td style="text-align:right">${v}</td><td style="text-align:right">${pct(v, nr)}</td></tr>`; };
  const ev = {}; for (const x of R.eventos || []) ev[x.nombre] = n(x.n);
  const k = (t, v, sub) => `<div class="cifra"><small>${esc(t)}</small><b>${v}</b>${sub ? `<br><small>${esc(sub)}</small>` : ""}</div>`;
  // 12-12-2026 (mejora 14): cifra para decidir arriba: promedio de personas reales en los últimos 7 días cerrados contra visitantes.
  const cerr = dias.filter((f) => f !== hoy).slice(0, 7), sumU = cerr.reduce((a, f) => a + n((ch[f] || {}).u), 0), sumR = cerr.reduce((a, f) => a + n((re[f] || {}).n), 0), sumV = cerr.reduce((a, f) => a + n((re[f] || {}).v), 0);
  const prom = (x) => (cerr.length ? Math.round(x / cerr.length) : 0);
  const cab7 = cerr.length ? `<div class="cifras">${k("Personas reales por día", prom(sumR), "promedio de los últimos " + cerr.length + " días cerrados; esta es la cifra para decidir")}${k("Visitantes por día (con robots)", prom(sumU), "todo lo que pidió una página")}${k("Tráfico que no es lector", pct(Math.max(0, sumU - sumR), sumU), "robots disfrazados y aparatos que no abrieron la página")}${k("Personas que vuelven", pct(sumV, sumR), "de las personas reales, cuántas ya habían venido")}</div>` : "";
  const correo = `<div class="cifras">${k("Entraron al diario desde el correo", ev.ir_correo || 0, "tocaron «Entrar al diario» en el correo de las 7:00")}${k("Abrieron el audio desde el correo", ev.escuchar_correo || 0, "tocaron «Escuchar el resumen»")}${k("Empezaron a escuchar", ev.audio_inicio || 0, "en cualquier página con audio")}${k("Del audio al diario", ev.ir_escuchar || 0, "tocaron «Leer el diario completo» bajo el audio")}${k("Desde Telegram", (ev.ir_telegram || 0) + (ev.escuchar_telegram || 0), "diario + audio")}</div>`;
  return `<section id="reales"><h3 class="tit-g">Lectores reales: Chile, robots y quién vuelve</h3>
<p class="sub">«Visitantes» incluye robots que se disfrazan de navegador. «Con navegador real» son los aparatos que de verdad abrieron la página (una vez al día cada uno) y «Volvieron» los que ya habían venido antes. Mide sin cookies ni datos personales. Si «Volvieron» sigue en 0 varios días seguidos mientras tú mismo entras a diario desde el mismo celular, avísame: sería una falla de la medición.</p>
${cab7}${dias.length ? `<div class="tarjeta ancha"><div class="tabla-scroll"><table class="tabla"><thead><tr><th>Día</th><th style="text-align:right">Visitantes</th><th style="text-align:right">Desde Chile</th><th style="text-align:right">De fuera (robots)</th><th style="text-align:right">Con navegador real</th><th style="text-align:right">Volvieron</th><th style="text-align:right">% que vuelve</th></tr></thead><tbody>${dias.map(fila).join("")}</tbody></table></div></div>` : `<p class="sub">Aún sin datos en este período.</p>`}
<h4 class="kicker" style="margin-top:22px">Correo de las 7:00 (desde el 02-12-2026)</h4>${correo}</section>`;
}
const META_REF = [{ n: 3, premio: "1 mes gratis del Dashboard Financiero" }, { n: 10, premio: "mención como embajador en Cofrade News" }];
function bloqueReferidos(R) {
  const F = (R.referidosLect || []).filter((x) => Number(x.inscritos) > 0 || Number(x.visitas) > 0);
  const meta = (i) => { const m = [...META_REF].reverse().find((x) => i >= x.n); const sig = META_REF.find((x) => i < x.n);
    return (m ? `<b style="color:#1f7a4a">✓ ${esc(m.premio)}</b>` : "") + (sig ? `${m ? "<br>" : ""}<small>le faltan ${sig.n - i} para: ${esc(sig.premio)}</small>` : ""); };
  const fila = (x) => `<tr><td>${esc(x.email)}</td><td><code>${esc(x.codigo)}</code></td><td style="text-align:right">${Number(x.visitas) || 0}</td><td style="text-align:right"><b>${Number(x.inscritos) || 0}</b></td><td>${meta(Number(x.inscritos) || 0)}</td></tr>`;
  return `<section id="referidos"><h3 class="tit-g">Referidos: lectores que traen lectores</h3>
<p class="sub">Cada correo de las 7:00 lleva el enlace personal del lector (www.cofrad.es/?r=código). «Inscritos» cuenta solo a quienes verificaron su correo. Metas: 3 inscritos, ${esc(META_REF[0].premio)}; 10 inscritos, ${esc(META_REF[1].premio)}. El premio se entrega desde este Panel.</p>
${F.length ? `<div class="tarjeta ancha"><div class="tabla-scroll" style="max-height:420px;overflow:auto"><table class="tabla"><thead><tr><th>Lector</th><th>Código</th><th style="text-align:right">Visitas por su enlace</th><th style="text-align:right">Inscritos</th><th>Meta</th></tr></thead><tbody>${F.map(fila).join("")}</tbody></table></div></div>` : `<p class="sub">Todavía nadie ha traído lectores con su enlace. Se empieza a ver desde el primer correo con el enlace personal.</p>`}</section>`;
}
