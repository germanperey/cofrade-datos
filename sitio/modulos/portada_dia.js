// ---------- Portada del día «B2 Pro» (regla 753, 02-01-2027) ----------
// Germán (08:20 a 08:39): «Arma el piloto sugerido» y después «Quedó todo bien [...] Con esas mejoras y correcciones publica todo».
// En peras y manzanas:
//  · Arriba va la noticia de mayor impacto del día (la 1 de «Lo que mueve la aguja hoy») y las otras 2, sacadas de la edición liviana.
//  · A la derecha, dos botones redondos azules con ícono dorado: «i» abre la presentación de siempre con la suscripción por correo, y la
//    flecha instala Cofrade News en el teléfono o el computador (usa el mismo botón «Instalar» de la portada, que ya sabe qué hacer en
//    iPhone, Android y computador). La flecha late y brilla porque es el botón que trae lectores de vuelta cada día.
//  · Fecha, ícono del tiempo y mínima y máxima de Santiago (Open-Meteo), un poco más grandes.
//  · «Escúchalo en 2 minutos» toca el resumen en audio del día (dura cerca de 1 min 50 s) en el idioma del lector; si cambia el idioma
//    mientras suena, pasa al audio de ese idioma (regla 755). Los textos de esta portada entran al diccionario de traducción (regla 755).
//  · «Lee la Edición de hoy» y «Datos para Turistas» van siempre juntos, uno al lado del otro; en pantallas chicas, mientras el lector
//    todavía no llega a ellos, aparecen en una barra fija abajo.
//  · «Leído en más de N países esta semana»: países con 5 lectores o más en 7 días, contados en la base del sitio (sin robots de nube),
//    redondeado hacia abajo a la decena. Si no hay dato, no se muestra.
//  · Si la edición de hoy todavía no trae «Lo que mueve la aguja», la portada vuelve sola a la presentación anterior.

const PD_CACHE_S = 1800;
const PD_ICONOS = {
  sol: '<circle cx="12" cy="12" r="4.2" fill="currentColor"/><g stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M12 2.6v2.3M12 19.1v2.3M2.6 12h2.3M19.1 12h2.3M5.4 5.4l1.6 1.6M17 17l1.6 1.6M5.4 18.6 7 17M17 7l1.6-1.6"/></g>',
  solnube: '<circle cx="8.5" cy="8.5" r="3.3" fill="currentColor"/><g stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M8.5 2.4v1.6M2.4 8.5h1.6M4.2 4.2l1.1 1.1M12.8 4.2l-1.1 1.1"/></g><path d="M8 20h9.2a3.6 3.6 0 0 0 .3-7.2 5 5 0 0 0-9.6 1.2A3 3 0 0 0 8 20z" fill="#FFFDF8" stroke="currentColor" stroke-width="1.6"/>',
  nube: '<path d="M6.8 19h10.7a4 4 0 0 0 .4-8 5.6 5.6 0 0 0-10.8 1.4A3.3 3.3 0 0 0 6.8 19z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/>',
  lluvia: '<path d="M6.8 15h10.7a4 4 0 0 0 .4-8 5.6 5.6 0 0 0-10.8 1.4A3.3 3.3 0 0 0 6.8 15z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><g stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M8.5 17.6l-1 2.6M12.5 17.6l-1 2.6M16.5 17.6l-1 2.6"/></g>',
  tormenta: '<path d="M6.8 14h10.7a4 4 0 0 0 .4-8 5.6 5.6 0 0 0-10.8 1.4A3.3 3.3 0 0 0 6.8 14z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12.6 14.5 10 18.6h2.6l-1.4 3.2 4-5h-2.7l1.4-2.3z" fill="currentColor"/>',
  nieve: '<path d="M6.8 14h10.7a4 4 0 0 0 .4-8 5.6 5.6 0 0 0-10.8 1.4A3.3 3.3 0 0 0 6.8 14z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><g fill="currentColor"><circle cx="8.5" cy="18" r="1.2"/><circle cx="12.5" cy="20.2" r="1.2"/><circle cx="16.3" cy="18" r="1.2"/></g>',
  granizo: '<path d="M6.8 14h10.7a4 4 0 0 0 .4-8 5.6 5.6 0 0 0-10.8 1.4A3.3 3.3 0 0 0 6.8 14z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><g fill="currentColor"><rect x="7.5" y="17" width="2.2" height="2.2" rx=".4"/><rect x="11.4" y="19.2" width="2.2" height="2.2" rx=".4"/><rect x="15.2" y="17" width="2.2" height="2.2" rx=".4"/></g>',
  niebla: '<g stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 9h13M6 13h14M4 17h12"/></g>',
  viento: '<g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M3 9h11a2.5 2.5 0 1 0-2.5-2.5M3 13h15a2.5 2.5 0 1 1-2.5 2.5M3 17h8"/></g>',
};
// Los códigos son los de Open-Meteo/met.no que guarda datos/clima-openmeteo.json (clearsky, fair, partlycloudy, cloudy, fog, lightrain,
// rain, rainshowers...). Se mira primero lo más fuerte: tormenta, granizo, nieve, lluvia.
function pdTipo(sim, viento) {
  const s = String(sim || "").toLowerCase();
  if (/thunder/.test(s)) return ["tormenta", "Tormenta"];
  if (/hail|sleet/.test(s)) return ["granizo", "Granizo o aguanieve"];
  if (/snow/.test(s)) return ["nieve", "Nieve"];
  if (/rain|drizzle|shower/.test(s)) return ["lluvia", "Lluvia"];
  if (/fog/.test(s)) return ["niebla", "Niebla"];
  if (Number(viento) >= 9) return ["viento", "Viento fuerte"];
  if (/cloudy/.test(s) && !/partly/.test(s)) return ["nube", "Nublado"];
  if (/partly|fair/.test(s)) return ["solnube", "Parcial"];
  return ["sol", "Despejado"];
}
function pdIcono(sim, viento) {
  const [k, nombre] = pdTipo(sim, viento);
  return `<svg class="pd-tiempo" viewBox="0 0 24 24" role="img" aria-label="${nombre}">${PD_ICONOS[k]}</svg>`;
}

function pdClaves(html) {
  const i = html.indexOf("Lo que mueve la aguja hoy");
  if (i < 0) return [];
  const trozo = html.slice(i, i + 4000);
  const fin = trozo.indexOf("<h2", 20);
  const zona = fin > 0 ? trozo.slice(0, fin) : trozo;
  const out = [];
  for (const m of zona.matchAll(/<p>\s*\d+\.\s*([\s\S]*?)<\/p>/g)) {
    const t = m[1].replace(/<[^>]+>/g, "").replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
    if (t.length > 15) out.push(t);
    if (out.length === 3) break;
  }
  return out;
}

function pdClima(j, fecha) {
  const horas = j && j.ciudades && j.ciudades.santiago;
  if (!Array.isArray(horas)) return null;
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" });
  const dia = [];
  for (const x of horas) {
    const p = Object.fromEntries(f.formatToParts(new Date(x.time)).map((q) => [q.type, q.value]));
    if (`${p.year}-${p.month}-${p.day}` === fecha && Number.isFinite(Number(x.temp))) dia.push({ h: Number(p.hour), t: Number(x.temp), s: x.simbolo, v: Number(x.viento) || 0 });
  }
  if (dia.length < 6) return null;
  const medio = dia.reduce((a, b) => (Math.abs(b.h - 13) < Math.abs(a.h - 13) ? b : a));
  const vMax = Math.max(...dia.filter((x) => x.h >= 9 && x.h <= 20).map((x) => x.v), 0);
  return { min: Math.round(Math.min(...dia.map((x) => x.t))), max: Math.round(Math.max(...dia.map((x) => x.t))), sim: medio.s, viento: vMax };
}

async function pdPaises(env) {
  if (!env || !env.DB) return 0;
  try {
    const r = await env.DB.prepare("SELECT COUNT(*) AS n FROM (SELECT pais FROM visitas WHERE fecha >= date('now','-7 days') AND pais <> '' AND pais <> 'XX' GROUP BY pais HAVING COUNT(DISTINCT visitante) >= 5)").first();
    return Number(r && r.n) || 0;
  } catch { return 0; }
}

async function portadaDia(ctx, env, fecha) {
  if (!fecha) return null;
  const clave = new Request("https://cache.cofrad.es/portada-dia-v1-" + fecha);
  try { const c = await caches.default.match(clave); if (c) return await c.json(); } catch { /* se recalcula */ }
  const [ed, cl, paises] = await Promise.all([
    desdeGitHub(`ediciones/Cofrade-News-${fecha}.html`, 900, ctx).then((r) => (r ? r.text() : "")).catch(() => ""),
    desdeGitHub("datos/clima-openmeteo.json", PD_CACHE_S, ctx).then((r) => (r ? r.json() : null)).catch(() => null),
    pdPaises(env),
  ]);
  const d = { fecha, claves: pdClaves(ed || ""), clima: pdClima(cl, fechaChile()), paises };
  if (d.claves.length && ctx) ctx.waitUntil(caches.default.put(clave, new Response(JSON.stringify(d), { headers: { "Cache-Control": `public, max-age=${PD_CACHE_S}` } })));
  return d;
}

// Regla 757 (02-01-2027, Germán 09:35: «el texto de la noticia principal del día siempre se está manteniendo en español [...] corregirlo
// urgente»): la noticia del día y las otras 2 se traducen con las mismas frases del resumen en audio de ese idioma (el «balas» de
// Cofrade-News-AAAA-MM-DD-resumen-<idioma>.json, rama «audio»), así el texto y la voz dicen lo mismo. Si ese archivo no está, queda la
// traducción automática de siempre. La temperatura y «más de N países» se traducen con reglas fijas (sin gastar IA).
async function pdTraducciones(pd, l, ctx) {
  if (!pd || !pd.fecha || !Array.isArray(pd.claves) || !pd.claves.length || !/^(en|pt|fr|de)$/.test(l)) return {};
  const clave = new Request(`https://cache.cofrad.es/pd-balas-v1/${pd.fecha}/${l}`);
  let balas = null;
  try { const c = await caches.default.match(clave); if (c) balas = await c.json(); } catch { /* sigue */ }
  if (!balas) {
    const r = await fetch(`${AUDIO_REPO}/audio/Cofrade-News-${pd.fecha}-resumen-${l}.json`, { cf: { cacheTtl: 600 } }).catch(() => null);
    const j = r && r.ok ? await r.json().catch(() => null) : null;
    balas = j && j.tr && Array.isArray(j.tr.balas) ? j.tr.balas.map((x) => String(x || "").trim()) : [];
    if (balas.length && ctx) ctx.waitUntil(caches.default.put(clave, new Response(JSON.stringify(balas), { headers: { "Cache-Control": "public, max-age=3600" } })));
  }
  const out = {};
  pd.claves.forEach((es, i) => { if (balas[i] && balas[i].length > 10) out[es] = balas[i]; });
  return out;
}
const PD_FIJO_L = { en: ["to", "more than {n} countries"], pt: ["a", "mais de {n} países"], fr: ["à", "plus de {n} pays"], de: ["bis", "mehr als {n} Ländern"] };
function pdFijo(t, l) {
  const L = PD_FIJO_L[l];
  if (!L) return null;
  let m = t.match(/^Santiago (-?\d+)° a (-?\d+)°$/);
  if (m) return `Santiago ${m[1]}° ${L[0]} ${m[2]}°`;
  m = t.match(/^más de (\d+) países$/);
  if (m) return L[1].replace("{n}", m[1]);
  return null;
}

function pdDiaCorto(iso) {
  return fechaLarga(iso).replace(/,/, "").replace(/ de \d{4}$/, "");
}

// Cuerpo de la portada nueva. «txtHero» es la presentación de siempre (kicker, lema, bajada y suscripción), que pasa al panel de la «i».
function heroDia(d, { hoy, ultima, txtHero, piz }) {
  const [t1, ...resto] = d.claves;
  const c = d.clima;
  const decena = d.paises >= 10 ? Math.floor(d.paises / 10) * 10 : 0;
  const esHoy = ultima === hoy;
  const largo = t1.length > 130 ? " pd-largo" : "";
  return `<div class="pd-sol" aria-hidden="true"></div><div class="hoja lujo-in pd-in"><div class="lujo-txt pd-txt">
<div class="pd-cab"><p class="pd-dia"><b><span data-iso="${hoy}">${esc(pdDiaCorto(hoy))}</span></b>${c ? `<span class="pd-cl">${pdIcono(c.sim, c.viento)}<span>Santiago ${c.min}° a ${c.max}°</span></span>` : ""}</p>
<div class="pd-icos"><button type="button" class="pd-ico" id="pdInfo" aria-label="Qué es Cofrade News y suscripción gratis" aria-expanded="false" aria-controls="pdPanel"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="6.8" r="1.7" fill="currentColor"/><path d="M12 10.8v7.4" stroke="currentColor" stroke-width="2.7" stroke-linecap="round"/></svg></button>
<button type="button" class="pd-ico pd-baja" id="pdBaja" aria-label="Instalar Cofrade News en este dispositivo"><svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 3.8v11" fill="none" stroke="#F2D58A" stroke-width="2.5" stroke-linecap="round"/><path d="M7 10.4l5 5 5-5" fill="none" stroke="#F2D58A" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 19.6h14" fill="none" stroke="#F2D58A" stroke-width="2.5" stroke-linecap="round"/></svg></button></div></div>
<div class="pd-panel" id="pdPanel" hidden><button type="button" class="pd-x" id="pdX" aria-label="Cerrar">✕</button>${txtHero}<button type="button" class="pd-cerrar" id="pdCerrar">Cerrar</button></div>
<span class="kicker pd-kick">Lo que mueve la aguja hoy</span>
<h1 class="pd-tit${largo}">${esc(t1)}</h1>
${resto.length ? `<ol class="pd-mas">${resto.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
<button type="button" class="pd-play" id="pdPlay" data-f="${esc(ultima)}" aria-pressed="false"><span class="pd-pb" aria-hidden="true"><svg viewBox="0 0 24 24" width="20" height="20"><path class="pd-i-play" d="M8 5.5v13l10.5-6.5z" fill="currentColor"/><g class="pd-i-pausa" fill="currentColor"><rect x="7" y="5.5" width="3.6" height="13" rx="1"/><rect x="13.4" y="5.5" width="3.6" height="13" rx="1"/></g></svg></span><span class="pd-pt"><b>Escúchalo en 2 minutos</b><small>El resumen de hoy, en voz</small></span><span class="pd-eq" aria-hidden="true"><i></i><i></i><i></i></span></button>
<div class="pd-acc" id="pdAcc"><a class="btn oro cn-glow" href="/edicion">${esHoy ? "Lee la Edición de hoy" : "Lee la última Edición"}</a><a class="btn plata" href="/bienvenida">Datos para Turistas</a></div>
<div class="pd-acc2"><a class="btn claro" href="#puente">Dashboard Financiero</a><a class="btn claro" href="/edicion?podcast=1">Podcast</a></div>
${decena ? `<p class="pd-social"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>Leído en <b>más de ${decena} países</b> esta semana</p>` : ""}
</div>
${piz}</div>
<div class="pd-fija" id="pdFija" aria-hidden="true"><a class="btn oro" href="/edicion" tabindex="-1">${esHoy ? "Lee la Edición de hoy" : "Lee la última Edición"}</a><a class="btn plata" href="/bienvenida" tabindex="-1">Datos para Turistas</a></div>`;
}

// Estilos base (modo oscuro, el azul de siempre). Los colores del modo claro van en AMANECER_REGLAS (worker.src.js).
const PORTADA_DIA_CSS = `.pd-sol{position:absolute;right:-90px;top:30px;width:min(440px,70vw);aspect-ratio:1;border-radius:50%;pointer-events:none;
background:radial-gradient(circle,rgba(255,236,186,.55) 0%,rgba(250,214,130,.28) 38%,rgba(250,214,130,0) 70%)}
@media (prefers-reduced-motion:no-preference){.pd-sol{animation:pdSube 2.2s cubic-bezier(.2,.8,.2,1) both}@keyframes pdSube{from{transform:translateY(170px);opacity:0}to{transform:none;opacity:1}}}
.pd-in{padding-top:30px}.pd-txt{position:relative;min-width:0}
.pd-cab{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin:0 0 16px}
.pd-dia{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;margin:6px 0 0;font:500 16.5px/1.35 var(--sans);color:#D8D2C4}.pd-dia b{color:#FFFDF8;font-weight:700}
.pd-cl{display:inline-flex;align-items:center;gap:7px}.pd-tiempo{width:26px;height:26px;flex:none;color:#F2D58A}
.pd-icos{display:flex;gap:10px;flex:none}
.pd-ico{width:48px;height:48px;border-radius:50%;padding:0;display:grid;place-items:center;cursor:pointer;color:#F2D58A;border:1.5px solid #C9A14A;
background:radial-gradient(circle at 35% 30%,#1F4275,#0B1F3A 70%);box-shadow:0 6px 16px -8px rgba(11,31,58,.7)}
.pd-ico svg{width:24px;height:24px;display:block}.pd-ico:focus-visible{outline:3px solid #E2BE6A;outline-offset:3px}.pd-ico[aria-expanded="true"]{background:#C9A14A;color:#0B1F3A}
.pd-baja{border-color:#E2BE6A}
@media (prefers-reduced-motion:no-preference){.pd-baja{animation:pdLate 2.2s ease-in-out infinite}@keyframes pdLate{0%,100%{box-shadow:0 0 0 0 rgba(226,190,106,.6),0 6px 16px -8px rgba(11,31,58,.7)}50%{box-shadow:0 0 0 8px rgba(226,190,106,0),0 0 24px 6px rgba(226,190,106,.75)}}
.pd-baja svg{animation:pdFlecha 2.2s ease-in-out infinite}@keyframes pdFlecha{50%{transform:translateY(2px)}}}
.pd-panel{margin:0 0 20px;padding:18px 18px 12px;border-radius:18px;border:1.5px solid rgba(201,161,74,.6);background:rgba(255,255,255,.06);backdrop-filter:blur(6px)}
.pd-panel{position:relative}.pd-panel[hidden]{display:none}.pd-x{position:absolute;top:8px;right:8px;width:44px;height:44px;border-radius:50%;border:1.5px solid rgba(201,161,74,.6);background:transparent;color:inherit;font:700 18px/1 var(--sans);cursor:pointer;display:grid;place-items:center}.pd-x:focus-visible{outline:3px solid #E2BE6A;outline-offset:2px}.pd-panel .kicker{padding-right:52px}.pd-panel h2{font:600 clamp(28px,4vw,40px)/1.05 var(--display);color:#FFFDF8;margin:10px 0 12px}.pd-panel h2 em{font-style:italic;color:var(--oro-l)}.pd-panel .lede{font-size:17px}.pd-panel .cnl{margin-top:14px}
.pd-cerrar{border:0;background:none;padding:6px 0;min-height:44px;color:var(--oro-l);font:700 16px var(--sans);text-decoration:underline;text-underline-offset:4px;cursor:pointer}
.pd-kick{display:inline-block;border-left:3px solid #C9A14A;padding-left:9px}
.lujo h1.pd-tit{font-size:clamp(31px,4.6vw,54px);line-height:1.08;margin:10px 0 14px;max-width:none}.lujo h1.pd-tit.pd-largo{font-size:clamp(28px,4vw,48px)}
.pd-mas{margin:0 0 18px;padding-left:22px;font-size:16.5px;line-height:1.5;color:#D8D2C4}.pd-mas li{margin:0 0 6px}.pd-mas li::marker{color:var(--oro-l);font-weight:700}
.pd-play{display:flex;align-items:center;gap:12px;width:100%;max-width:560px;margin:0 0 18px;padding:8px 18px 8px 8px;border-radius:999px;border:1.5px solid #C9A14A;
background:rgba(255,255,255,.08);color:inherit;font:inherit;text-align:left;cursor:pointer;box-shadow:0 8px 20px -12px rgba(0,0,0,.5)}
.pd-pb{flex:none;width:46px;height:46px;border-radius:50%;display:grid;place-items:center;color:#1A1406;background:linear-gradient(180deg,#F0CF7E,#C9A14A)}
.pd-i-pausa,.pd-play[aria-pressed="true"] .pd-i-play{display:none}.pd-play[aria-pressed="true"] .pd-i-pausa{display:inline}
.pd-pt b{display:block;font-size:17px}.pd-pt small{display:block;font-size:13px;opacity:.8}
.pd-eq{margin-left:auto;display:flex;gap:3px;align-items:flex-end;height:18px}.pd-eq i{display:block;width:4px;height:6px;border-radius:2px;background:#C9A14A}
@media (prefers-reduced-motion:no-preference){.pd-play[aria-pressed="true"] .pd-eq i{animation:pdEq 1s ease-in-out infinite}.pd-eq i:nth-child(2){animation-delay:.2s}.pd-eq i:nth-child(3){animation-delay:.4s}@keyframes pdEq{50%{height:18px}}}
.pd-acc,.pd-acc2,.pd-fija{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;max-width:560px}
.pd-acc .btn,.pd-acc2 .btn,.pd-fija .btn{display:flex;align-items:center;justify-content:center;text-align:center;min-height:54px;padding:6px 10px;white-space:normal;line-height:1.2;font-size:clamp(14px,3.9vw,17px)}
.pd-acc2{margin-top:10px}.pd-acc2 .btn{min-height:44px;font-size:clamp(13px,3.5vw,15px)}
.pd-social{display:flex;align-items:center;gap:8px;margin:16px 0 0;font-size:14.5px;color:#D8D2C4}.pd-social svg{color:var(--oro-l);flex:none}
.pd-fija{position:fixed;left:0;right:0;bottom:0;z-index:940;max-width:none;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:rgba(11,31,58,.94);backdrop-filter:blur(8px);
border-top:1px solid rgba(201,161,74,.4);transform:translateY(110%);transition:transform .35s cubic-bezier(.2,.8,.2,1);visibility:hidden}
.pd-fija.ver{transform:none;visibility:visible}html.pd-fija-on .cnr-fab{bottom:calc(86px + env(safe-area-inset-bottom))}
@media (min-width:701px){.pd-fija{display:none}}
@media (min-width:981px){.pd-txt{position:static}.pd-cab{padding-right:0}.pd-icos{position:absolute;top:26px;right:16px;z-index:3}.pd .lujo-in>.pizarra{margin-top:92px}}
@media (max-width:420px){.pd-dia{font-size:15.5px}.pd-ico{width:44px;height:44px}}
@media print{.pd-sol,.pd-icos,.pd-fija,.pd-play{display:none}}`;

const PORTADA_DIA_JS = `<script>(function(){var D=document,w=window,pan=D.getElementById('pdPanel'),bi=D.getElementById('pdInfo'),bb=D.getElementById('pdBaja'),pl=D.getElementById('pdPlay'),acc=D.getElementById('pdAcc'),fija=D.getElementById('pdFija');if(!pan||!bi)return;
function abre(si){pan.hidden=!si;bi.setAttribute('aria-expanded',si?'true':'false');if(si){try{pan.scrollIntoView({behavior:'smooth',block:'nearest'})}catch(x){}}}
function cierra(){cerro=true;abre(false)}
bi.addEventListener('click',function(){if(pan.hidden){cerro=false;abre(true)}else cierra()});D.getElementById('pdCerrar').addEventListener('click',function(){cierra();bi.focus()});D.getElementById('pdX').addEventListener('click',function(){cierra();bi.focus()});
if(location.hash==='#cnLect'||location.hash==='#suscribir')abre(true);
var nota=D.getElementById('cnLectNota'),cerro=false;if(nota&&w.MutationObserver){new MutationObserver(function(){if(!cerro&&pan.hidden&&/\b(ok|mal)\b/.test(nota.className))abre(true)}).observe(nota,{attributes:true,attributeFilter:['class']})}
D.addEventListener('keydown',function(e){if(e.key==='Escape'&&!pan.hidden){cierra();bi.focus()}});D.addEventListener('click',function(e){if(pan.hidden)return;var t=e.target;if(pan.contains(t)||bi.contains(t))return;cierra()},true);
try{var inst=(w.matchMedia&&(matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: fullscreen)').matches))||navigator.standalone===true;var ya=null;try{ya=localStorage.getItem('cn-icono')}catch(e){}if(inst||ya)bb.hidden=true}catch(e){}
bb.addEventListener('click',function(){var b=D.getElementById('instalar-b');if(b&&!b.hidden){b.click();return}var c=D.getElementById('instalar');if(c){try{c.scrollIntoView({behavior:'smooth',block:'center'})}catch(e){location.hash='#instalar'}}});
var au=null;function src(){var l=w.__lang||'es';return '/audio/'+pl.getAttribute('data-f')+(l&&l!=='es'?'-'+l:'')+'.mp3'}
pl.addEventListener('click',function(){try{if(!au){au=new Audio();au.preload='none';au.addEventListener('ended',function(){pl.setAttribute('aria-pressed','false')});au.addEventListener('pause',function(){pl.setAttribute('aria-pressed','false')});au.addEventListener('play',function(){pl.setAttribute('aria-pressed','true')});au.addEventListener('error',function(){if(au.__es)return;au.__es=1;au.src='/audio/'+pl.getAttribute('data-f')+'.mp3';au.play().catch(function(){})})}
if(!au.paused){au.pause();return}var s=src();if(au.__s!==s){au.__s=s;au.__es=0;au.src=s}[].forEach.call(D.querySelectorAll('audio,video'),function(a){if(a!==au&&!a.paused)a.pause()});au.play().catch(function(){});try{if(w.cnEv)w.cnEv('portada_escuchar')}catch(e){}}catch(e){}});
try{new MutationObserver(function(){if(!au)return;var s=src();if(au.__s===s)return;var sonaba=!au.paused;au.__s=s;au.__es=0;au.src=s;if(sonaba)au.play().catch(function(){})}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
function mira(){if(!acc||!fija)return;var r=acc.getBoundingClientRect(),h=w.innerHeight||D.documentElement.clientHeight;var on=r.top>h-8;fija.classList.toggle('ver',on);D.documentElement.classList.toggle('pd-fija-on',on)}
if(acc&&fija){w.addEventListener('scroll',mira,{passive:true});w.addEventListener('resize',mira);setTimeout(mira,400)}})()</script>`;
