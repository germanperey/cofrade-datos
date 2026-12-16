// ---------- SOCIOS FUNDADORES DEL DASHBOARD FINANCIERO · MERCADO PAGO (14-11-2026) ----------
// Decisiones de Germán (14-11-2026): nadie paga por algo que aún no existe, así que el primer cobro llega el día del lanzamiento
// del Dashboard Financiero, el 1 de diciembre de 2026 (o 7 días después de inscribirse, si eso es más tarde). Plan mensual $5.000
// 01-12-2026 (Germán: «Corregir fecha ("el cobro llega el 1 del siguiente mes")..... Y la Inauguración del Dashboard para Suscriptores
// estará a partir del 15 de Diciembre»): el Dashboard se inaugura el 15-12-2026 y el primer cobro es el primer día 1 que llega después
// de los 7 días gratis y nunca antes de la inauguración (quien se inscribe en diciembre de 2026 paga por primera vez el 1-1-2027).
// o anual $55.000 (un mes de regalo); los socios de la Cofradía pagan 20 % menos escribiendo su clave de socio. La aplicación es
// «Cofrade News» (id 8369215541599277) en la cuenta de Mercado Pago de Destak E.I.R.L.
// Secretos (los crea Germán en Cloudflare): MP_ACCESS_TOKEN (cobrar) y MP_WEBHOOK_SECRET (firma de los avisos). Sin el primero,
// el botón «Quiero ser socio fundador» sigue abriendo el formulario de interés, como antes.
// Apertura en dos pasos (auditoría del 14-11): con las llaves puestas, las inscripciones siguen CERRADAS al público. Germán se
// inscribe primero en privado (Panel → «Probar la inscripción»), mira en el Panel la fecha del primer cobro que anotó Mercado Pago
// y recién entonces aprieta «Abrir inscripciones al público». La documentación de Mercado Pago no asegura que `start_date` difiera
// el primer cobro: si Mercado Pago anota uno anterior a lo prometido, la suscripción se pausa sola y el Panel lo avisa en rojo.
// Seguridad: el precio, la frecuencia y la fecha los fija este programa (nunca el navegador); cada aviso de Mercado Pago se acepta
// solo con su firma válida y su contenido se vuelve a preguntar a Mercado Pago con la llave (nunca se confía en el aviso).
const MP_API = "https://api.mercadopago.com";
const LANZAMIENTO_DASHBOARD = Date.parse("2026-12-15T12:00:00-03:00");
const PLANES_SOCIO = { mensual: { frecuencia: 1, monto: 5000 }, anual: { frecuencia: 12, monto: 55000 } };
const esPlan = (k) => Object.prototype.hasOwnProperty.call(PLANES_SOCIO, k);   // «__proto__» o «toString» no son planes
const ESTADO_MP = { pending: "pendiente", authorized: "activa", paused: "pausada", cancelled: "cancelada", canceled: "cancelada" };
const MARGEN_COBRO = 24 * 3600000;   // un primer cobro anotado más de 1 día antes de lo prometido = Mercado Pago no respetó la fecha
const primerCobro = (ahora = Date.now()) => {   // el primer día 1 (a mediodía de Chile) desde el fin de la prueba y la inauguración
  const base = Math.max(LANZAMIENTO_DASHBOARD, ahora + 7 * 86400000);
  const [y, m] = fechaChile(new Date(base)).split("-").map(Number);
  const dia1 = (yy, mm) => Date.parse(`${yy}-${String(mm).padStart(2, "0")}-01T12:00:00-03:00`);
  const este = dia1(y, m);
  return este >= base ? este : (m === 12 ? dia1(y + 1, 1) : dia1(y, m + 1));
};
const isoChile = (ms) => fechaChile(new Date(ms));
const pesos = (n) => "$" + num(n, 0);
const clp = (n) => "CLP " + String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
const fechaFrase = (iso) => { const t = fechaLarga(iso).replace(",", ""); return t.charAt(0).toLowerCase() + t.slice(1); };   // fecha dentro de una frase: día de la semana en minúscula y sin coma
const precioSocio = (plan, cofradia, pct) => Math.round(PLANES_SOCIO[plan].monto * (cofradia ? 1 - pct / 100 : 1) / 10) * 10;
const mpActivo = (env) => !!(env.MP_ACCESS_TOKEN && String(env.MP_ACCESS_TOKEN).trim() && env.DB);
const DE_MP = /^https:\/\/(www\.)?mercadopago\.(cl|com)\//;
const PARTICULA = /^(de|del|la|las|los|y|e|da|das|do|dos|di|van|von|der|den|san|santa)$/i;
const INICIAL = /^\p{L}\.?$/u;

async function leerConfig(env, clave) {
  try {
    const r = await env.DB.prepare("SELECT valor FROM config WHERE clave = ?").bind(clave).first();
    return r ? String(r.valor) : null;
  } catch { return null; }
}
async function ponerConfig(env, clave, valor) {
  await env.DB.prepare("INSERT INTO config (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor").bind(clave, String(valor)).run();
}
async function pctCofradia(env) {
  const n = Number(await leerConfig(env, "descuento_cofradia_pct"));
  return Number.isFinite(n) && n > 0 && n <= 50 ? n : 20;
}
async function mpPedir(env, metodo, ruta, cuerpo) {
  const r = await fetch(MP_API + ruta, { method: metodo, body: cuerpo ? JSON.stringify(cuerpo) : undefined, signal: AbortSignal.timeout(10000),   // 10 s como máximo
    headers: { Authorization: `Bearer ${String(env.MP_ACCESS_TOKEN || "").trim()}`, "Content-Type": "application/json" } });
  let j = null;
  try { j = await r.json(); } catch { j = null; }
  return { ok: r.ok, status: r.status, j };
}

// Inscripciones abiertas al público (botón del Panel) o prueba privada de Germán (galleta firmada de 2 horas, solo en /socios).
async function tienePrueba(req, env) {
  if (!env.PANEL_CLAVE) return false;
  const m = (req.headers.get("Cookie") || "").match(/(?:^|;\s*)cn_prueba=(\d+)\.([a-f0-9]{64})/);
  if (!m || Number(m[1]) < Date.now()) return false;
  return iguales(m[2], await firma("prueba|" + m[1], env.PANEL_CLAVE));
}
async function modoInscripcion(req, env) {
  if (!mpActivo(env)) return "cerrada";
  if ((await leerConfig(env, "fundadores_abierto")) === "1") return "abierta";
  return (await tienePrueba(req, env)) ? "prueba" : "cerrada";
}
// GET /panel/probar (solo con la sesión del Panel): deja la galleta de prueba y lleva al formulario.
async function probarInscripcion(req, env) {
  if (!(await esAdmin(req, env))) return new Response(null, { status: 303, headers: { Location: "/panel", "Cache-Control": "no-store" } });
  const exp = Date.now() + 2 * 3600000;
  return new Response(null, { status: 303, headers: { Location: "/socios/fundador", "Cache-Control": "no-store",
    "Set-Cookie": `cn_prueba=${exp}.${await firma("prueba|" + exp, env.PANEL_CLAVE)}; Max-Age=7200; Path=/socios; Secure; HttpOnly; SameSite=Strict` } });
}

Object.assign(EN_FIJO, {
  "Socios fundadores · Dashboard Financiero": "Founding members · Financial Dashboard",
  "Inscríbete hoy. No pagas nada hasta el": "Sign up today. You pay nothing until",
  "Puente de Mando reúne la bolsa chilena y extranjera, ETF, cripto, el dinero que entra y sale de Chile y el radar político que mueve los mercados.":
    "The Bridge brings together the Chilean and foreign stock markets, ETFs, crypto, the money flowing in and out of Chile and the political radar that moves markets.",
  "Elige tu plan": "Choose your plan", "Mensual": "Monthly", "Anual": "Annual", "al mes": "per month", "al año, con un mes de regalo": "per year, with one month free",
  "Socios de la Cofradía:": "Cofradía members:", "Nombre y apellido *": "First and last name *",
  "Email de tu cuenta de Mercado Pago *": "Email of your Mercado Pago account *",
  "Leí y acepto las": "I have read and accept the", "condiciones de la suscripción": "subscription terms",
  "Inscribirme con Mercado Pago": "Sign up with Mercado Pago",
  "Mercado Pago te pedirá tu tarjeta para autorizar el cobro automático. Hoy no se cobra nada: el primer cargo llega el":
    "Mercado Pago will ask for your card to authorize the automatic charge. Nothing is charged today: the first charge comes on",
  "Puedes cancelar cuando quieras desde tu cuenta de Mercado Pago.": "You can cancel anytime from your Mercado Pago account.",
  "Las inscripciones de socios fundadores abren pronto. Déjanos tus datos y te avisamos.":
    "Founding member sign-ups open soon. Leave us your details and we will let you know.",
  "Modo de prueba: solo tú ves este formulario, durante 2 horas. Para el público las inscripciones siguen cerradas.":
    "Test mode: only you can see this form, for 2 hours. Sign-ups are still closed to the public.",
  "Avísenme cuando abra": "Let me know when it opens", "Continuar a Mercado Pago": "Continue to Mercado Pago",
  "Te llevamos a Mercado Pago para que autorices el cobro.": "We are taking you to Mercado Pago to authorize the charge.",
  "Estado de tu inscripción": "Your sign-up status", "Quedaste inscrito como socio fundador.": "You are signed up as a founding member.",
  "Tu primer cargo:": "Your first charge:", "Tu inscripción quedó pendiente: falta autorizar el pago en Mercado Pago.":
    "Your sign-up is pending: the payment still has to be authorized in Mercado Pago.", "Autorizar en Mercado Pago": "Authorize in Mercado Pago",
  "Tu suscripción está en pausa: no se te cobra mientras siga así.": "Your subscription is paused: you will not be charged while it stays that way.",
  "Tu suscripción quedó cancelada. No se te cobrará nada más.": "Your subscription was canceled. You will not be charged again.",
  "No encontramos esa inscripción.": "We could not find that sign-up.", "Volver a la portada": "Back to the home page",
  "Condiciones de la suscripción de socio fundador": "Founding member subscription terms",
  "Socios fundadores · Cofrade News": "Founding members · Cofrade News", "Condiciones de la suscripción · Cofrade News": "Subscription terms · Cofrade News",
  "Socios fundadores: te inscribes hoy y el primer cobro llega el 1 del mes siguiente.": "Founding members: sign up today and the first charge comes on the 1st of the following month.",
  "Versión del 1 de diciembre de 2026.": "Version of December 1, 2026.",
  "Para entrar al Dashboard Financiero, ve a Socios y escribe este mismo email: te llega un enlace para entrar.":
    "To enter the Financial Dashboard, go to Members and type this same email: you will get a link to sign in.",
  "Entrar al Dashboard": "Enter the Dashboard",
  "¿Te inscribiste como socio fundador o ganaste un plan?": "Did you sign up as a founding member or win a plan?",
  "Escribe el email de tu plan y te mandamos un enlace para entrar. Vale 30 minutos.": "Type the email of your plan and we will send you a link to sign in. It is valid for 30 minutes.",
  "Enviarme el enlace": "Send me the link",
});

// Ventana flotante: página mínima con los estilos del sitio, el diálogo «Avísenme» (si las inscripciones siguen cerradas), el idioma y
// el tema de la edición (comparten localStorage por ser el mismo sitio; ?t= fija el tema que la edición tiene en pantalla) y el alto real
// de la página, que la edición usa para dimensionar la ventana sin barras de desplazamiento dobles.
const CSP_EMBED = CSP_PORTADA.replace("frame-ancestors 'none'", "frame-ancestors 'self'");
const EMBED_JS = `(function(){var r=document.documentElement,q=new URLSearchParams(location.search),t=q.get('t');if(t==='dark'||t==='light')r.setAttribute('data-theme',t);
function alto(){try{parent.postMessage({cnb:'alto',h:Math.ceil(document.body.scrollHeight)},location.origin)}catch(e){}}
if(window.ResizeObserver)new ResizeObserver(alto).observe(document.body);addEventListener('load',alto);alto();
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&!document.querySelector('dialog[open]'))try{parent.postMessage({cnb:'cerrar'},location.origin)}catch(e){}})})();`;
function marcoEmbed(cuerpo) {
  const script = SCRIPT.replace("var t0=Date.now();setInterval(function(){if(Date.now()-t0>12e5&&document.visibilityState==='visible')location.reload()},6e4);", "");   // la ventana no se recarga sola: perdería lo escrito
  return `<!doctype html><html lang="es-CL"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Suscripción · Cofrade News</title><style>${FUENTES}${CSS}
html,body{background:transparent}body{margin:0}main.emb{padding:22px 24px 26px;max-width:none}main.emb section{max-width:none!important;margin:0;padding:0}
main.emb .titulo-lujo{font-size:clamp(24px,4.6vw,32px);line-height:1.12;margin:6px 0 10px}main.emb .lede{font-size:16px;margin:0 0 18px}
@media (max-width:540px){main.emb{padding:16px 16px 22px}}</style></head><body>
<button id="idioma" type="button" hidden></button><main class="hoja emb">${cuerpo}</main>${DIALOGO}
<script>window.__EN=${JSON.stringify(EN_FIJO).replace(/</g, "\\u003c")};${script}${EMBED_JS}</script></body></html>`;
}
// 25-11-2026: ?plan=anual deja marcado el plan anual; ?embed=1 es la ventana flotante de los banners de la edición (modulos/banners.js):
// el mismo formulario, sin cabecera ni pie, que se deja mostrar dentro del propio sitio (frame-ancestors 'self') y al terminar lleva la
// pestaña completa a Mercado Pago. Un solo formulario para la página y la ventana: si cambia un precio o una regla, cambia en ambos.
function paginaFundador(env, pct, modo, planInicial = "mensual", embed = false) {
  const ms = primerCobro(), dia = isoChile(ms);
  const fechaHtml = `<span data-iso="${dia}">${esc(fechaFrase(dia))}</span>`;
  const rotClave = `Clave de socio de la Cofradía (opcional, para el ${pct} % menos)`;
  EN_FIJO[rotClave] = `Cofradía member password (optional, for ${pct}% off)`;
  const plan = (k, rot, det, sel) => `<label class="plan-s"><input type="radio" name="plan" value="${k}"${sel ? " checked" : ""}>
<span class="plan-c"><b>${rot}</b><span class="plan-m">${pesos(PLANES_SOCIO[k].monto)}</span><span>${det}</span>
<small><span>Socios de la Cofradía:</span> ${pesos(precioSocio(k, true, pct))}</small></span></label>`;
  const form = modo !== "cerrada"
    ? `${modo === "prueba" ? `<p class="aviso">Modo de prueba: solo tú ves este formulario, durante 2 horas. Para el público las inscripciones siguen cerradas.</p>` : ""}
<form class="pub-form fundador" id="fFundador" method="post" action="/socios/fundador" novalidate>
<fieldset><legend>Elige tu plan</legend><div class="planes-s">${plan("mensual", "Mensual", "al mes", planInicial !== "anual")}${plan("anual", "Anual", "al año, con un mes de regalo", planInicial === "anual")}</div></fieldset>
<label>Nombre y apellido *<input name="nombre" required maxlength="80" autocomplete="name"></label>
<label>Email de tu cuenta de Mercado Pago *<input name="email" type="email" required maxlength="120" autocomplete="email"></label>
<label>${esc(rotClave)}<input name="clave" type="password" maxlength="80" autocomplete="off"></label>
<label class="pub-hp" aria-hidden="true">Sitio web<input name="pagina_web" tabindex="-1" autocomplete="off"></label>
<label class="pub-ok"><input type="checkbox" name="acepto" value="si" required> <span><span>Leí y acepto las</span> <a href="/socios/condiciones" target="_blank" rel="noopener">condiciones de la suscripción</a></span></label>
<div class="cf-turnstile ts" data-sitekey="${TURNSTILE_SITEKEY}" data-language="es"></div>
<button type="submit" class="pub-enviar">Inscribirme con Mercado Pago</button><p class="pub-estado" role="status" aria-live="polite"></p>
<p class="sub"><span>Mercado Pago te pedirá tu tarjeta para autorizar el cobro automático. Hoy no se cobra nada: el primer cargo llega el</span> ${fechaHtml}.
<span>Puedes cancelar cuando quieras desde tu cuenta de Mercado Pago.</span></p></form>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>
<script>(function(){var f=document.getElementById('fFundador');if(!f||!window.fetch)return;var st=f.querySelector('.pub-estado'),b=f.querySelector('.pub-enviar'),en=function(){return document.documentElement.lang==='en'};
f.addEventListener('submit',function(ev){ev.preventDefault();st.textContent=en()?'Connecting with Mercado Pago…':'Conectando con Mercado Pago…';b.disabled=true;
fetch('/socios/fundador',{method:'POST',headers:{'Accept':'application/json'},body:new URLSearchParams(new FormData(f))}).then(function(r){return r.json().catch(function(){return{ok:false}})}).then(function(j){
if(j&&j.ok&&j.url){st.textContent=en()?'Taking you to Mercado Pago…':'Te llevamos a Mercado Pago…';(window.top!==window?window.top:window).location.assign(j.url);return}
st.textContent=(j&&j.error)||(en()?'We could not connect. Try again in a minute.':'No pudimos conectar. Intenta de nuevo en un minuto.');b.disabled=false;try{if(window.turnstile)turnstile.reset()}catch(e){}
}).catch(function(){st.textContent=en()?'We could not connect. Try again in a minute.':'No pudimos conectar. Intenta de nuevo en un minuto.';b.disabled=false})})})();</script>`
    : `<p class="aviso">Las inscripciones de socios fundadores abren pronto. Déjanos tus datos y te avisamos.</p>
<div class="acciones"><button type="button" class="btn oro pub-abrir" data-interes="Dashboard Financiero · socio fundador" aria-haspopup="dialog">Avísenme cuando abra</button></div>`;
  const estilo = `<style>.planes-s{display:grid;grid-template-columns:1fr 1fr;gap:12px}.plan-s{position:relative}.plan-s input{position:absolute;opacity:0}
.plan-c{display:flex;flex-direction:column;gap:2px;border:1.5px solid var(--linea);border-radius:14px;padding:14px;cursor:pointer;font-weight:400}
.plan-c b{font-size:15px}.plan-m{font:700 28px var(--serif,Georgia,serif);color:var(--tinta)}.plan-s input:checked+.plan-c{border-color:var(--oro,#B8892B);box-shadow:0 0 0 2px rgba(184,137,43,.25)}
.plan-s input:focus-visible+.plan-c{outline:2px solid var(--oro,#B8892B);outline-offset:2px}@media (max-width:540px){.planes-s{grid-template-columns:1fr}}</style>`;
  const cuerpo = `${estilo}<section style="border:0;max-width:720px"><span class="kicker">Socios fundadores · Dashboard Financiero</span>
<h1 class="titulo-lujo"><span>Inscríbete hoy. No pagas nada hasta el</span> ${fechaHtml}.</h1>
<p class="lede">Puente de Mando reúne la bolsa chilena y extranjera, ETF, cripto, el dinero que entra y sale de Chile y el radar político que mueve los mercados.</p>
${form}</section>`;
  if (embed) return html(marcoEmbed(cuerpo), 200,
    { "Cache-Control": "no-store", "X-Robots-Tag": "noindex", "X-Frame-Options": "SAMEORIGIN" }, CSP_EMBED);
  return html(marco({ titulo: "Socios fundadores · Cofrade News", descripcion: "Inscríbete como socio fundador del Dashboard Financiero de Cofrade News.",
    cuerpo, canonica: "/socios/fundador" }), 200, { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" });
}

// POST /socios/fundador → crea la suscripción en Mercado Pago (pendiente hasta que la persona autorice su tarjeta allá).
async function crearSuscripcion(req, env, ctx) {
  const quiereJson = /json/.test(req.headers.get("Accept") || "");
  const responder = (ok, datos, status = 200) => {
    if (quiereJson) return jsonR(ok ? { ok: true, url: datos } : { ok: false, error: datos }, status);
    const cuerpo = ok
      ? `<section style="border:0;max-width:620px"><span class="kicker">Socios fundadores · Dashboard Financiero</span><h1>Te llevamos a Mercado Pago para que autorices el cobro.</h1>
<div class="acciones"><a class="btn oro" href="${esc(datos)}">Continuar a Mercado Pago</a></div></section>`
      : `<section style="border:0;max-width:620px"><span class="kicker">Socios fundadores · Dashboard Financiero</span><p class="aviso" role="alert">${esc(datos)}</p>
<div class="acciones"><a class="btn linea" href="/socios/fundador">Volver</a></div></section>`;
    return html(marco({ titulo: "Socios fundadores · Cofrade News", descripcion: "", cuerpo, canonica: "/socios/fundador" }), status, { "Cache-Control": "no-store" });
  };
  if (!ORIGEN_OK(req)) return responder(false, "Origen no permitido.", 403);
  if ((await modoInscripcion(req, env)) === "cerrada") return responder(false, "Las inscripciones de socios fundadores abren pronto.", 503);
  const hoy = fechaChile(), ip = await huellaVisitante(req, env, hoy, false);
  if (!(await bajoLimite(env, "s:" + ip))) return responder(false, "Demasiados intentos seguidos. Espera un minuto y vuelve a intentar.", 429);
  const cuerpo = await leerCuerpo(req, 8000);
  if (cuerpo === null) return responder(false, "El formulario es demasiado largo.", 413);
  const f = new URLSearchParams(cuerpo);
  const v = (k, n) => String(f.get(k) || "").trim().replace(/\s+/g, " ").slice(0, n);
  if (v("pagina_web", 100)) return responder(false, "No pudimos procesar la inscripción.", 400);   // trampa para robots
  if (!(await turnstileOk(String(f.get("cf-turnstile-response") || ""), req, env)))
    return responder(false, "No pudimos confirmar que eres una persona. Vuelve a marcar el recuadro de seguridad.", 400);
  const nombre = v("nombre", 80), email = v("email", 120).toLowerCase(), plan = v("plan", 10), clave = String(f.get("clave") || "").slice(0, 80);
  // Nombre real: al menos 2 palabras de verdad; se aceptan iniciales («Juan P Pérez») y partículas («Errázuriz y Ovalle», «de la Fuente»)
  const partes = nombre.split(" "), palabras = partes.filter((x) => !PARTICULA.test(x) && !INICIAL.test(x));
  if (palabras.length < 2 || !partes.every((x) => NOMBRE_OK.test(x) || INICIAL.test(x) || PARTICULA.test(x)) || NOMBRE_FALSO.test(partes[0]) || /(.)\1{3,}/i.test(nombre))
    return responder(false, "Escribe tu nombre y tu apellido reales (solo letras).", 400);
  const m = email.match(/^[a-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+)$/);
  if (!m || !/\.[a-z]{2,}$/.test(m[1])) return responder(false, "Ese email no parece válido. Usa el de tu cuenta de Mercado Pago.", 400);
  if (await esDesechable(m[1], ctx)) return responder(false, "No aceptamos correos temporales o desechables. Usa el de tu cuenta de Mercado Pago.", 400);
  if (!esPlan(plan)) return responder(false, "Elige el plan mensual o el anual.", 400);
  if (v("acepto", 4) !== "si") return responder(false, "Debes aceptar las condiciones de la suscripción.", 400);
  let cofradia = false;
  if (clave) {
    if (!env.SOCIOS_CLAVE || !iguales(await firma("c|" + clave, env.SOCIOS_CLAVE), await firma("c|" + env.SOCIOS_CLAVE, env.SOCIOS_CLAVE)))
      return responder(false, "Esa clave de socio no es correcta. Déjala en blanco para inscribirte sin el precio Cofradía.", 400);
    cofradia = true;
  }
  // Candado por correo (auditoría del 14-11): dos pestañas o un doble envío no crean dos suscripciones a la vez.
  const candado = "candado:" + (await sha256hex("sus|" + email)).slice(0, 24), t0 = Date.now();
  const tomado = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?")
    .bind(candado, String(t0), t0 - 90000).run();
  if (!tomado || !tomado.meta || tomado.meta.changes !== 1)
    return responder(false, "Ya estamos procesando una inscripción con ese correo. Espera un minuto y revisa tu cuenta de Mercado Pago.", 409);
  try {
    return await inscribir(env, responder, { nombre, email, plan, cofradia, ip });
  } finally {
    await env.DB.prepare("DELETE FROM config WHERE clave = ? AND valor = ?").bind(candado, String(t0)).run().catch(() => null);   // solo el candado propio
  }
}

async function inscribir(env, responder, { nombre, email, plan, cofradia, ip }) {
  const ahoraIso = () => new Date().toISOString();
  const vivas = (await env.DB.prepare("SELECT * FROM suscripciones WHERE email = ? AND estado IN ('creada', 'pendiente', 'activa', 'pausada') ORDER BY creado DESC LIMIT 6")
    .bind(email).all()).results || [];
  // Una pendiente pudo quedar autorizada en Mercado Pago sin que llegara el aviso: se le pregunta antes de decidir.
  for (const x of vivas.filter((y) => y.estado === "pendiente" && y.mp_id).slice(0, 3)) {
    const r = await mpPedir(env, "GET", `/preapproval/${encodeURIComponent(x.mp_id)}`).catch(() => ({ ok: false }));
    if (r.ok) { const n = await actualizarSuscripcion(env, r.j); if (n) x.estado = n.estado; }
  }
  if (vivas.some((x) => ["activa", "pausada"].includes(x.estado)))
    return responder(false, "Ese correo ya tiene una suscripción de socio fundador. Revísala en tu cuenta de Mercado Pago, en «Suscripciones».", 409);
  if (vivas.some((x) => x.estado === "creada" && Date.now() - Date.parse(x.creado) < 120000))   // con 10 s por pedido, nunca dura más
    return responder(false, "Ya estamos procesando una inscripción con ese correo. Espera un minuto y revisa tu cuenta de Mercado Pago.", 409);
  const igual = vivas.find((x) => x.estado === "pendiente" && x.enlace && DE_MP.test(x.enlace) && x.plan === plan && !!x.cofradia === cofradia
    && Date.now() - Date.parse(x.creado) < 86400000);
  if (igual) return responder(true, igual.enlace);   // la dejó a medias hoy con el mismo plan: el mismo enlace
  // Las demás pendientes se cancelan en Mercado Pago ANTES de crear la nueva: así nunca quedan dos que se puedan autorizar.
  for (const x of vivas.filter((y) => y.estado === "pendiente" && y.mp_id)) {
    const r = await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(x.mp_id)}`, { status: "cancelled" }).catch(() => ({ ok: false }));
    if (!r.ok) return responder(false, "No pudimos cerrar tu inscripción anterior en Mercado Pago. Intenta de nuevo en unos minutos.", 502);
    await env.DB.prepare("UPDATE suscripciones SET estado = 'cancelada', actualizado = ? WHERE ref = ?").bind(ahoraIso(), x.ref).run();
  }
  for (const x of vivas.filter((y) => y.estado === "creada" || (y.estado === "pendiente" && !y.mp_id)))
    await env.DB.prepare("UPDATE suscripciones SET estado = 'error', actualizado = ? WHERE ref = ?").bind(ahoraIso(), x.ref).run();
  const pct = await pctCofradia(env), monto = precioSocio(plan, cofradia, pct), inicio = new Date(primerCobro()).toISOString();
  const ref = "CN-" + (await sha256hex(crypto.randomUUID())).slice(0, 12);
  await env.DB.prepare("INSERT INTO suscripciones (ref, creado, nombre, email, plan, monto, cofradia, inicio, estado, actualizado, ip) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'creada', ?, ?)")
    .bind(ref, ahoraIso(), nombre, email, plan, monto, cofradia ? 1 : 0, inicio, ahoraIso(), ip).run();
  const r = await mpPedir(env, "POST", "/preapproval", {
    reason: `Cofrade News · socio fundador ${plan}${cofradia ? " Cofradía" : ""}`, external_reference: ref, payer_email: email,
    auto_recurring: { frequency: PLANES_SOCIO[plan].frecuencia, frequency_type: "months", start_date: inicio, transaction_amount: monto, currency_id: "CLP" },
    back_url: `https://${DOMINIO}/socios/gracias?ref=${ref}`, status: "pending" }).catch(() => ({ ok: false, status: 0, j: null }));
  const enlace = r.j && r.j.init_point, mpId = r.j && r.j.id ? String(r.j.id) : null;
  if (!r.ok || !enlace || !DE_MP.test(enlace) || (r.j && r.j.status && r.j.status !== "pending")) {
    // nunca queda una suscripción huérfana que alguien pueda autorizar: si Mercado Pago la creó, se cancela
    if (mpId) await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(mpId)}`, { status: "cancelled" }).catch(() => null);
    await env.DB.prepare("UPDATE suscripciones SET estado = 'error', mp_id = ?, actualizado = ? WHERE ref = ?").bind(mpId, ahoraIso(), ref).run();
    const msg = r.status === 400 ? "Mercado Pago no aceptó el correo: usa el email con que entras a tu cuenta de Mercado Pago."
      : "Mercado Pago no respondió. Intenta de nuevo en unos minutos.";
    return responder(false, msg, 502);
  }
  const u = await env.DB.prepare("UPDATE suscripciones SET estado = 'pendiente', mp_id = ?, enlace = ?, actualizado = ? WHERE ref = ? AND estado = 'creada'")
    .bind(mpId, enlace, ahoraIso(), ref).run();
  if (!u.meta || u.meta.changes !== 1) {   // otra inscripción del mismo correo la dio por perdida mientras Mercado Pago tardaba
    await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(mpId)}`, { status: "cancelled" }).catch(() => null);
    return responder(false, "Mercado Pago tardó demasiado en responder. Intenta de nuevo en unos minutos.", 502);
  }
  return responder(true, enlace);
}

// Pone al día una suscripción con lo que dice Mercado Pago (aviso firmado, regreso desde Mercado Pago o revisión del panel).
// Si Mercado Pago anotó un primer cobro anterior a lo prometido, o si Germán pausó todas, la deja en pausa en Mercado Pago.
async function actualizarSuscripcion(env, pre) {
  if (!pre || !pre.id) return null;
  const fila = await env.DB.prepare("SELECT * FROM suscripciones WHERE ref = ? OR mp_id = ? LIMIT 1").bind(String(pre.external_reference || ""), String(pre.id)).first();
  if (!fila) return null;
  let estado = ESTADO_MP[pre.status] || fila.estado, pausadaPor = fila.pausada_por || null;
  const ahora = new Date().toISOString();
  const proximo = pre.next_payment_date ? String(pre.next_payment_date) : (fila.proximo || null);   // solo el dato de Mercado Pago (auditoría N3)
  if (estado === "activa") {
    pausadaPor = null;
    const promesa = Date.parse(fila.inicio), prox = Date.parse(pre.next_payment_date || "");
    const antes = Number.isFinite(promesa) && Number.isFinite(prox) && Date.now() < promesa && prox < promesa - MARGEN_COBRO;
    const enPausa = (await leerConfig(env, "suscripciones_en_pausa")) === "1";
    if (!antes && Number.isFinite(prox) && Number.isFinite(promesa) && prox >= promesa - MARGEN_COBRO)
      await ponerConfig(env, "fecha_verificada", fila.ref).catch(() => null);   // Mercado Pago anotó la fecha prometida: se puede abrir
    if (antes || enPausa) {
      const r = await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(pre.id)}`, { status: "paused" }).catch(() => ({ ok: false }));
      if (r.ok) { estado = "pausada"; pausadaPor = antes ? "seguridad" : "admin"; }
      if (antes) {
        await ponerConfig(env, "fundadores_abierto", "0").catch(() => null);
        await ponerConfig(env, "alerta_mp", JSON.stringify({ tipo: "fecha", ref: fila.ref, email: fila.email, proximo: pre.next_payment_date, prometido: fila.inicio, pausada: !!r.ok, hora: ahora })).catch(() => null);
      }
      if (!r.ok) throw new Error("No se pudo pausar en Mercado Pago");   // el aviso responde 500 y Mercado Pago lo repite (auditoría N5)
    }
  } else if (estado === "pausada" && fila.estado !== "pausada") {
    pausadaPor = null;   // la pausó el cliente desde Mercado Pago (las del Panel y las de seguridad llegan ya marcadas)
  }
  await env.DB.prepare("UPDATE suscripciones SET estado = ?, mp_id = ?, proximo = ?, actualizado = ?, pausada_por = ? WHERE ref = ?")
    .bind(estado, String(pre.id), proximo, ahora, pausadaPor, fila.ref).run();
  const est = estado === "activa" ? (Date.now() < Date.parse(fila.inicio) ? "prueba" : "activo") : estado === "pausada" ? "pausado" : estado === "cancelada" ? "cancelado" : null;
  if (est) {
    await env.DB.prepare(`INSERT INTO usuarios (email, nombre, creado, ultimo, cofradia, estado, plan, vence, mp_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(email) DO UPDATE SET nombre = excluded.nombre, ultimo = excluded.ultimo, cofradia = MAX(usuarios.cofradia, excluded.cofradia), estado = excluded.estado,
plan = excluded.plan, vence = excluded.vence, mp_id = excluded.mp_id`).bind(fila.email, fila.nombre, ahora, ahora, fila.cofradia, est, fila.plan, proximo, String(pre.id)).run();
  }
  return { ...fila, estado, proximo, pausada_por: pausadaPor };
}
async function registrarCobro(env, ap) {
  if (!ap || !ap.id) return null;
  const fila = await env.DB.prepare("SELECT ref, email, inicio FROM suscripciones WHERE mp_id = ? LIMIT 1").bind(String(ap.preapproval_id || "")).first();
  if (!fila) return null;   // un cobro que no es de Cofrade News
  const pago = ap.payment || {};
  const id = pago.id ? String(pago.id) : "ap-" + ap.id, fecha = String(ap.debit_date || ap.date_created || new Date().toISOString());
  const monto = Math.round(Number(ap.transaction_amount) || 0);
  await env.DB.prepare("INSERT OR REPLACE INTO pagos (id, email, monto, fecha, estado, tipo, ref) VALUES (?, ?, ?, ?, ?, 'suscripcion', ?)")
    .bind(id, fila.email, monto, fecha, String(pago.status || ap.status || ""), fila.ref).run();
  // Auditoría N2: si Mercado Pago cobra ANTES de lo prometido (y corre la fecha siguiente), next_payment_date no lo delata;
  // el cobro sí. Se pausa, se cierran las inscripciones y el Panel avisa en rojo para devolverlo.
  const promesa = Date.parse(fila.inicio), cuando = Date.parse(fecha);
  if (Number.isFinite(promesa) && Number.isFinite(cuando) && cuando < promesa - MARGEN_COBRO) {
    const r = await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(String(ap.preapproval_id))}`, { status: "paused" }).catch(() => ({ ok: false }));
    if (r.ok) await env.DB.prepare("UPDATE suscripciones SET estado = 'pausada', pausada_por = 'seguridad', actualizado = ? WHERE ref = ?").bind(new Date().toISOString(), fila.ref).run();
    await ponerConfig(env, "fundadores_abierto", "0");
    await ponerConfig(env, "alerta_mp", JSON.stringify({ tipo: "cobro", ref: fila.ref, email: fila.email, cobro: fecha, monto, prometido: fila.inicio, pausada: !!r.ok, hora: new Date().toISOString() }));
    if (!r.ok) throw new Error("No se pudo pausar en Mercado Pago");
  }
  return id;
}
// Lanza un error si hay que reintentar (Mercado Pago caído o la base no guardó): el aviso responde 500 y Mercado Pago lo repite.
async function procesarAvisoMP(env, tipo, id) {
  if (/^payment$/.test(tipo)) return await licAviso(env, id);   // 11-12-2026: pagos de licencias del guion del Podcast (regla 236)
  const ruta = /preapproval$/.test(tipo) ? `/preapproval/${encodeURIComponent(id)}` : /authorized_payment$/.test(tipo) ? `/authorized_payments/${encodeURIComponent(id)}` : null;
  if (!ruta) return;
  const r = await mpPedir(env, "GET", ruta);
  if (r.status === 404) return;   // un aviso de prueba o de otro producto: no se reintenta
  if (!r.ok) throw new Error("Mercado Pago " + r.status);   // caído, llave cambiada o revocada: 500 y Mercado Pago reintenta
  if (/preapproval$/.test(tipo)) await actualizarSuscripcion(env, r.j);
  else await registrarCobro(env, r.j);
}

// POST /mp/aviso: los avisos de Mercado Pago. Firma HMAC-SHA256 de «id:<data.id>;request-id:<x-request-id>;ts:<ts>;» con la
// clave secreta de la aplicación. Se procesa ANTES de responder (auditoría del 14-11: si falla, 500 y Mercado Pago reintenta; antes
// se respondía 200 aunque el cobro no quedara anotado).
async function avisoMP(req, u, env) {
  if (!env.MP_WEBHOOK_SECRET || !mpActivo(env)) return jsonR({ ok: false, error: "Avisos aún no activos." }, 503);   // Mercado Pago reintenta
  const s = req.headers.get("x-signature") || "", rid = req.headers.get("x-request-id") || "";
  let ts = "", v1 = "";
  for (const p of s.split(",")) {
    const i = p.indexOf("=");
    if (i < 0) continue;
    const k = p.slice(0, i).trim(), val = p.slice(i + 1).trim();
    if (k === "ts") ts = val;
    if (k === "v1") v1 = val.toLowerCase();
  }
  const cuerpo = await leerCuerpo(req, 65536);
  let b = {};
  try { b = JSON.parse(cuerpo || "{}"); } catch { b = {}; }
  const dataId = String(u.searchParams.get("data.id") || "").toLowerCase();
  const partes = [];
  if (dataId) partes.push(`id:${dataId}`);
  if (rid) partes.push(`request-id:${rid}`);
  partes.push(`ts:${ts}`);
  if (!ts || !/^[a-f0-9]{64}$/.test(v1) || !iguales(await firma(partes.join(";") + ";", String(env.MP_WEBHOOK_SECRET).trim()), v1))
    return jsonR({ ok: false, error: "Firma no válida." }, 401);
  const tipo = String(u.searchParams.get("type") || b.type || b.topic || ""), id = String(u.searchParams.get("data.id") || (b.data && b.data.id) || "");
  if (id && /^[\w-]{1,64}$/.test(id)) {
    try { await procesarAvisoMP(env, tipo, id); } catch { return jsonR({ ok: false, error: "No se pudo procesar ahora; Mercado Pago reintentará." }, 500); }
  }
  return jsonR({ ok: true });
}

function cajaEstado(fila) {
  const k = `<span class="kicker">Estado de tu inscripción</span>`;
  if (!fila) return `${k}<h1>No encontramos esa inscripción.</h1>`;
  const primer = isoChile(Date.parse(fila.proximo || fila.inicio));
  const nombre = esc(String(fila.nombre || "").split(" ")[0]);
  if (fila.estado === "activa")
    return `${k}<h1>${nombre ? nombre + ": " : ""}<span>Quedaste inscrito como socio fundador.</span></h1>
<p class="lede"><span>Tu primer cargo:</span> <b>${pesos(fila.monto)}</b>, <span data-iso="${primer}">${esc(fechaFrase(primer))}</span>.
<span>Puedes cancelar cuando quieras desde tu cuenta de Mercado Pago.</span></p>
<p class="sub"><span>Para entrar al Dashboard Financiero, ve a Socios y escribe este mismo email: te llega un enlace para entrar.</span></p>
<div class="acciones"><a class="btn oro" href="/socios">Entrar al Dashboard</a></div>`;
  if (fila.estado === "pausada") return `${k}<h1>Tu suscripción está en pausa: no se te cobra mientras siga así.</h1>`;
  if (fila.estado === "cancelada") return `${k}<h1>Tu suscripción quedó cancelada. No se te cobrará nada más.</h1>`;
  return `${k}<h1>Tu inscripción quedó pendiente: falta autorizar el pago en Mercado Pago.</h1>
${fila.enlace && DE_MP.test(fila.enlace) ? `<div class="acciones"><a class="btn oro" href="${esc(fila.enlace)}">Autorizar en Mercado Pago</a></div>` : ""}`;
}
// GET /socios/gracias?ref=CN-…: a donde vuelve la persona desde Mercado Pago. Se pregunta el estado real a Mercado Pago, con freno
// (auditoría del 14-11): a lo más una vez por minuto por inscripción y dentro del freno de ráfagas de cada conexión.
async function paginaGracias(req, u, env) {
  const ref = String(u.searchParams.get("ref") || "");
  let fila = /^CN-[a-f0-9]{12}$/.test(ref) && env.DB ? await env.DB.prepare("SELECT * FROM suscripciones WHERE ref = ?").bind(ref).first() : null;
  if (fila && fila.mp_id && mpActivo(env) && fila.estado !== "cancelada" && !(Date.now() - Date.parse(fila.actualizado || "") < 60000)
      && (await bajoLimite(env, "g:" + (await huellaVisitante(req, env, fechaChile(), false))))) {
    const r = await mpPedir(env, "GET", `/preapproval/${encodeURIComponent(fila.mp_id)}`).catch(() => ({ ok: false }));
    if (r.ok) fila = (await actualizarSuscripcion(env, r.j).catch(() => null)) || fila;
  }
  const cuerpo = `<section style="border:0;max-width:620px">${cajaEstado(fila)}<div class="acciones"><a class="btn linea" href="/">Volver a la portada</a></div></section>`;
  return html(marco({ titulo: "Socios fundadores · Cofrade News", descripcion: "", cuerpo, canonica: "/socios/gracias" }), fila ? 200 : 404,
    { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" });
}

// GET /socios/condiciones: las reglas de la suscripción en palabras simples. Los precios salen de la misma cuenta que cobra.
function condiciones(pct) {
  const m = PLANES_SOCIO.mensual.monto, a = PLANES_SOCIO.anual.monto, mc = precioSocio("mensual", true, pct), ac = precioSocio("anual", true, pct);
  return [
    ["Quién vende", "El Dashboard Financiero de Cofrade News lo presta Destak E.I.R.L. Los cobros los procesa Mercado Pago; Cofrade News nunca ve ni guarda los datos de tu tarjeta.",
      "Cofrade News' Financial Dashboard is provided by Destak E.I.R.L. Charges are processed by Mercado Pago; Cofrade News never sees or stores your card details."],
    ["Precio", `Plan mensual: ${pesos(m)} al mes. Plan anual: ${pesos(a)} al año (equivale a 11 meses). Los socios de la Cofradía que escriben su clave de socio pagan ${pct} % menos: ${pesos(mc)} al mes o ${pesos(ac)} al año. Los precios incluyen impuestos.`,
      `Monthly plan: ${clp(m)} per month. Annual plan: ${clp(a)} per year (the same as 11 months). Cofradía members who enter their member password pay ${pct}% less: ${clp(mc)} per month or ${clp(ac)} per year. Prices include taxes.`],
    ["Cuándo se cobra", "Al inscribirte autorizas el cobro automático en Mercado Pago, pero hoy no se cobra nada. El Dashboard Financiero se inaugura el 15 de diciembre de 2026. El primer cargo llega el día 1 del mes siguiente, después de tus 7 días gratis y nunca antes de la inauguración: por ejemplo, si te inscribes en diciembre de 2026, el primer cargo es el 1 de enero de 2027. Luego se cobra cada mes o cada año, según tu plan. Mercado Pago puede hacer un cargo mínimo para validar la tarjeta, que devuelve de inmediato.",
      "When you sign up you authorize the automatic charge in Mercado Pago, but nothing is charged today. The Financial Dashboard opens on December 15, 2026. The first charge comes on the 1st of the following month, after your 7 free days and never before the opening: for example, if you sign up in December 2026, the first charge is on January 1, 2027. After that you are charged every month or every year, depending on your plan. Mercado Pago may make a small charge to validate the card, which it refunds right away."],
    ["Si el lanzamiento se atrasa", "Si el Dashboard Financiero no está disponible el 15 de diciembre de 2026, pausamos tu suscripción antes del primer cobro y no se te cobra hasta que lo esté.",
      "If the Financial Dashboard is not available on December 15, 2026, we will pause your subscription before the first charge and you will not be charged until it is."],
    ["Cómo cancelar", "Puedes cancelar cuando quieras desde tu cuenta de Mercado Pago (sección «Suscripciones») o escribiéndonos desde el Buzón de www.cofrad.es. La cancelación detiene los cobros siguientes.",
      "You can cancel anytime from your Mercado Pago account (the Subscriptions section) or by writing to us through the Suggestion box at www.cofrad.es. Canceling stops the following charges."],
    ["Boleta", "Por cada cobro, Destak E.I.R.L. emite la boleta electrónica que corresponde.",
      "For each charge, Destak E.I.R.L. issues the corresponding electronic receipt (boleta)."],
    ["Tus datos", "Guardamos tu nombre, tu email, el estado de tu suscripción y una huella seudónima de la conexión desde la que te inscribiste (no guardamos tu dirección IP; la huella sirve para frenar abusos), solo para darte acceso, emitir tus boletas y proteger el sitio. No los vendemos ni los compartimos, salvo con Mercado Pago para procesar el pago. Puedes pedir que los borremos escribiéndonos desde el Buzón de www.cofrad.es.",
      "We keep your name, your email, the status of your subscription and a pseudonymous fingerprint of the connection you signed up from (we do not store your IP address; the fingerprint helps stop abuse), only to give you access, issue your receipts and protect the site. We do not sell or share them, except with Mercado Pago to process the payment. You can ask us to delete them by writing to us through the Suggestion box at www.cofrad.es."],
    ["Qué no es", "El Dashboard Financiero es información general y educativa. No es asesoría de inversión ni una recomendación de compra o venta, y no considera tu situación personal.",
      "The Financial Dashboard is general and educational information. It is not investment advice or a recommendation to buy or sell, and it does not consider your personal situation."],
  ];
}
Object.assign(EN_FIJO, {
  "Quién vende": "Who sells", "Precio": "Price", "Cuándo se cobra": "When you are charged", "Si el lanzamiento se atrasa": "If the launch is delayed",
  "Cómo cancelar": "How to cancel", "Volver": "Back", "Boleta": "Receipt", "Tus datos": "Your data", "Qué no es": "What it is not",
});
function paginaCondiciones(pct) {
  const lista = condiciones(pct);
  for (const [, es, en] of lista) EN_FIJO[es] = en;   // la traducción va con los mismos montos
  const cuerpo = `<section style="border:0;max-width:760px"><span class="kicker">Socios fundadores · Dashboard Financiero</span>
<h1>Condiciones de la suscripción de socio fundador</h1><p class="sub">Versión del 1 de diciembre de 2026.</p>
${lista.map(([t, d]) => `<h3>${esc(t)}</h3><p>${esc(d)}</p>`).join("\n")}
<div class="acciones"><a class="btn oro" href="/socios/fundador">Inscribirme con Mercado Pago</a></div></section>`;
  return html(marco({ titulo: "Condiciones de la suscripción · Cofrade News", descripcion: "Condiciones de la suscripción de socio fundador del Dashboard Financiero de Cofrade News.",
    cuerpo, canonica: "/socios/condiciones" }), 200, { "Cache-Control": "public, max-age=600" });
}

// POST /panel/suscripciones (solo Germán, desde el panel). Acciones:
// · abrir / cerrar: inscripciones al público (abrir exige las dos llaves y que no estén en pausa).
// · pausar: lo que promete la cláusula «Si el lanzamiento se atrasa». Cierra las inscripciones, pone al día las pendientes (una que
//   ya autorizó en Mercado Pago también queda en pausa) y pausa las activas, de a 25 por vez (límite de pedidos del plan gratuito).
// · reanudar: solo las que pausó el Panel (nunca las que pausó el propio cliente).
async function accionSuscripciones(req, env) {
  if (!ORIGEN_OK(req) || !(await esAdmin(req, env))) return new Response("No autorizado.", { status: 403 });
  const ir = (r) => new Response(null, { status: 303, headers: { Location: "/panel?suscripciones=" + encodeURIComponent(r) + "#socios", "Cache-Control": "no-store" } });
  if (!mpActivo(env)) return ir("sin-llave");
  const f = new URLSearchParams((await leerCuerpo(req, 2000)) || "");
  const accion = f.get("accion");
  const q = (s, ...b) => env.DB.prepare(s).bind(...b).all().then((r) => r.results || []);
  const cuantas = async (s, ...b) => Number(((await env.DB.prepare(s).bind(...b).first()) || {}).n || 0);
  if (accion === "alerta") { await env.DB.prepare("DELETE FROM config WHERE clave = 'alerta_mp'").run(); return ir("alerta-borrada"); }
  if (accion === "abrir") {
    if (!env.MP_WEBHOOK_SECRET) return ir("falta-aviso");
    if ((await leerConfig(env, "suscripciones_en_pausa")) === "1") return ir("en-pausa");
    if (await leerConfig(env, "alerta_mp")) return ir("con-alerta");
    if (!(await leerConfig(env, "fecha_verificada"))) return ir("sin-verificar");
    await ponerConfig(env, "fundadores_abierto", "1");
    return ir("abiertas");
  }
  if (accion === "cerrar") { await ponerConfig(env, "fundadores_abierto", "0"); return ir("cerradas"); }
  if (accion !== "pausar" && accion !== "reanudar") return ir("");
  const pausar = accion === "pausar";
  await ponerConfig(env, "suscripciones_en_pausa", pausar ? "1" : "0");
  let hechas = 0, fallas = 0;
  if (pausar) {
    await ponerConfig(env, "fundadores_abierto", "0");
    for (const x of await q("SELECT mp_id FROM suscripciones WHERE estado = 'pendiente' AND mp_id IS NOT NULL AND mp_id <> '' ORDER BY actualizado LIMIT 8")) {
      const r = await mpPedir(env, "GET", `/preapproval/${encodeURIComponent(x.mp_id)}`).catch(() => ({ ok: false }));
      const n = r.ok ? await actualizarSuscripcion(env, r.j).catch(() => null) : null;   // si ya autorizó, queda en pausa ahí mismo
      if (n && n.estado === "pausada" && n.pausada_por === "admin") hechas++;
    }
  }
  const donde = pausar ? "estado = 'activa'" : "estado = 'pausada' AND pausada_por = 'admin'";
  const filas = await q(`SELECT ref, mp_id FROM suscripciones WHERE ${donde} AND mp_id IS NOT NULL AND mp_id <> '' LIMIT 25`);
  for (const x of filas) {
    try {
      const r = await mpPedir(env, "PUT", `/preapproval/${encodeURIComponent(x.mp_id)}`, { status: pausar ? "paused" : "authorized" });
      if (!r.ok) { fallas++; continue; }
      await env.DB.prepare("UPDATE suscripciones SET estado = ?, pausada_por = ?, actualizado = ? WHERE ref = ?")
        .bind(pausar ? "pausada" : "activa", pausar ? "admin" : null, new Date().toISOString(), x.ref).run();
      hechas++;
    } catch { fallas++; }
  }
  const quedan = await cuantas(`SELECT COUNT(*) AS n FROM suscripciones WHERE ${donde} AND mp_id IS NOT NULL AND mp_id <> ''`);
  return ir(`${accion}:${hechas}:${fallas}:${quedan}`);
}

function mensajeAccion(r) {
  const m = String(r || "").match(/^(pausar|reanudar):(\d+):(\d+):(\d+)$/);
  if (m) {
    const [, a, h, f, q] = m, n = Number(q);
    return `${a === "pausar" ? "Pausadas" : "Reanudadas"}: ${h}.${Number(f) ? ` Fallaron ${f} (Mercado Pago no respondió).` : ""}`
      + (n ? ` Quedan ${n}: aprieta «${a === "pausar" ? "Pausar todas" : "Reanudar las pausadas"}» otra vez.` : a === "pausar" ? " No queda ninguna activa: nadie paga mientras sigan en pausa." : " No queda ninguna pausada por el Panel.");
  }
  return { abiertas: "Inscripciones abiertas al público.", cerradas: "Inscripciones cerradas: la página muestra «Avísenme cuando abra».",
    "falta-aviso": "Para abrir las inscripciones falta la clave MP_WEBHOOK_SECRET en Cloudflare.",
    "en-pausa": "Las suscripciones están en pausa: reanúdalas antes de abrir las inscripciones.", "sin-llave": "Falta la clave MP_ACCESS_TOKEN en Cloudflare.",
    "con-alerta": "Hay un aviso en rojo sin revisar: no se abren las inscripciones hasta revisarlo.", "alerta-borrada": "Aviso borrado.",
    "sin-verificar": "Todavía no hay una suscripción de prueba activa con la fecha de Mercado Pago: haz primero la prueba privada." }[r] || "";
}

// Panel (solo Germán): inscripciones y cobros. De paso, pone al día hasta 6 suscripciones que no se revisan hace más de 6 horas,
// por si algún aviso de Mercado Pago no llegó.
async function panelSocios(env, u) {
  if (!env.DB) return "";
  const q = (s, ...b) => env.DB.prepare(s).bind(...b).all().then((r) => r.results || []).catch(() => []);
  if (mpActivo(env)) {
    const viejas = await q("SELECT mp_id FROM suscripciones WHERE mp_id IS NOT NULL AND mp_id <> '' AND estado IN ('pendiente', 'activa', 'pausada') AND actualizado < ? ORDER BY actualizado LIMIT 6",
      new Date(Date.now() - 6 * 3600000).toISOString());
    await Promise.all(viejas.map((x) => mpPedir(env, "GET", `/preapproval/${encodeURIComponent(x.mp_id)}`).then((r) => (r.ok ? actualizarSuscripcion(env, r.j) : null)).catch(() => null)));
  }
  const [subs, cobros, abierto, enPausa, alertaTxt, verificada] = await Promise.all([
    q("SELECT creado, nombre, email, plan, monto, cofradia, estado, proximo, inicio, pausada_por FROM suscripciones WHERE estado NOT IN ('creada', 'error') ORDER BY creado DESC LIMIT 200"),
    q("SELECT id, email, monto, fecha, estado FROM pagos WHERE tipo = 'suscripcion' ORDER BY fecha DESC LIMIT 200"),
    leerConfig(env, "fundadores_abierto"), leerConfig(env, "suscripciones_en_pausa"), leerConfig(env, "alerta_mp"), leerConfig(env, "fecha_verificada"),
  ]);
  let alerta = null;
  try { alerta = JSON.parse(alertaTxt || "null"); } catch { alerta = null; }
  const cuenta = (e) => subs.filter((x) => x.estado === e).length;
  const mensual = subs.filter((x) => x.estado === "activa").reduce((a, x) => a + (x.plan === "anual" ? x.monto / 12 : x.monto), 0);
  const kpi = (t, v, s = "") => `<div class="cifra"><small>${esc(t)}</small><b>${v}</b>${s ? `<br><small>${esc(s)}</small>` : ""}</div>`;
  const pausaTxt = (x) => x.estado !== "pausada" ? "" : x.pausada_por === "admin" ? " (Panel)" : x.pausada_por === "seguridad" ? " (seguridad)" : " (cliente)";
  const fila = (x) => `<tr><td>${esc(String(x.creado).slice(0, 10))}</td><td>${esc(x.nombre)}</td><td>${esc(x.email)}</td><td>${esc(x.plan)}${x.cofradia ? " · Cofradía" : ""}</td>
<td>${pesos(x.monto)}</td><td>${esc(x.estado + pausaTxt(x))}</td><td>${x.proximo ? esc(String(x.proximo).slice(0, 10)) : `${esc(String(x.inicio || "").slice(0, 10))} <small>(prometido; Mercado Pago aún no lo confirma)</small>`}</td></tr>`;
  const msg = mensajeAccion(u ? u.searchParams.get("suscripciones") : "");
  const listas = mpActivo(env) && !!env.MP_WEBHOOK_SECRET;
  const boton = (accion, texto) => `<button class="btn linea" name="accion" value="${accion}" type="submit">${texto}</button>`;
  return `<section id="socios"><h3>Socios fundadores (Mercado Pago)</h3>
${msg ? `<p class="aviso" role="status">${esc(msg)}</p>` : ""}
${alerta ? `<p class="aviso" role="alert" style="color:var(--rojo)">${alerta.tipo === "cobro"
    ? `Mercado Pago COBRÓ ${pesos(alerta.monto || 0)} a ${esc(alerta.email || alerta.ref || "")} el ${esc(String(alerta.cobro || "").slice(0, 10))}, antes de lo prometido (${esc(String(alerta.prometido || "").slice(0, 10))}). Hay que devolverle ese cobro desde tu cuenta de Mercado Pago.`
    : `Mercado Pago anotó para ${esc(alerta.email || alerta.ref || "")} un primer cobro el ${esc(String(alerta.proximo || "").slice(0, 10))}, antes de lo prometido (${esc(String(alerta.prometido || "").slice(0, 10))}).`}
${alerta.pausada ? "La dejé en pausa en Mercado Pago y cerré las inscripciones" : "NO se pudo pausar: páusala tú en Mercado Pago"}. No abras las inscripciones hasta revisarlo conmigo.</p>
<form method="post" action="/panel/suscripciones" class="acciones" style="margin:0 0 12px"><button class="btn linea" name="accion" value="alerta" type="submit">Ya lo revisé: borrar el aviso</button></form>` : ""}
${mpActivo(env) ? "" : `<p class="aviso">Falta la clave MP_ACCESS_TOKEN en Cloudflare: el botón «Quiero ser socio fundador» todavía abre el formulario de interés.</p>`}
${mpActivo(env) && !env.MP_WEBHOOK_SECRET ? `<p class="aviso">Falta la clave MP_WEBHOOK_SECRET: los avisos de Mercado Pago esperan y las inscripciones no se pueden abrir al público.</p>` : ""}
${enPausa === "1" && cuenta("activa") ? `<p class="aviso" role="alert" style="color:var(--rojo)">Hay ${num(cuenta("activa"), 0)} suscripción(es) activa(s) aunque pausaste todas: aprieta «Pausar todas» otra vez.</p>` : ""}
${mpActivo(env) ? `<p class="sub">Inscripciones: <b>${abierto === "1" ? "abiertas al público" : "cerradas al público"}</b>${enPausa === "1" ? " · <b>suscripciones en pausa</b> (nadie paga mientras sigan así)" : ""}.
${abierto === "1" ? "" : verificada ? "La prueba privada salió bien: Mercado Pago anotó el primer cobro en la fecha prometida." : `Antes de abrir: «Probar la inscripción», inscríbete con tu tarjeta y autoriza en Mercado Pago. Cuando tu suscripción de prueba quede activa con el «Próximo cobro» ${isoChile(primerCobro())}, aparece el botón «Abrir inscripciones al público».`}</p>
<div class="acciones" style="margin:10px 0 14px"><a class="btn linea" href="/panel/probar">Probar la inscripción (solo tú, 2 horas)</a>
<form method="post" action="/panel/suscripciones" style="display:contents">${listas && abierto !== "1" && enPausa !== "1" && !alerta && verificada ? boton("abrir", "Abrir inscripciones al público") : ""}${abierto === "1" ? boton("cerrar", "Cerrar inscripciones") : ""}
${subs.length ? boton("pausar", "Pausar todas (no se cobra a nadie)") + boton("reanudar", "Reanudar las pausadas") : ""}</form></div>
${subs.length ? `<p class="sub">«Pausar todas» es lo que promete la cláusula «Si el lanzamiento se atrasa»: úsalo si el Dashboard no está listo el 15 de diciembre. «Reanudar» solo reactiva las que pausó el Panel.</p>` : ""}` : ""}
<div class="cifras">${kpi("Inscritos con tarjeta autorizada", num(cuenta("activa"), 0), "primer cobro: día 1 del mes siguiente")}${kpi("Pendientes de autorizar", num(cuenta("pendiente"), 0))}
${kpi("En pausa o cancelados", num(cuenta("pausada") + cuenta("cancelada"), 0))}${kpi("Ingreso mensual esperado", pesos(Math.round(mensual)), "planes anuales divididos por 12")}</div>
${subs.length ? `<div class="tabla"><table><thead><tr><th>Fecha</th><th>Nombre</th><th>Email</th><th>Plan</th><th>Monto</th><th>Estado</th><th>Próximo cobro</th></tr></thead><tbody>${subs.slice(0, 60).map(fila).join("")}</tbody></table></div>` : `<p class="aviso">Todavía no hay inscripciones.</p>`}
<h4 class="kicker" style="margin-top:18px">Cobros recibidos (para emitir cada boleta)</h4>
${cobros.length ? `<div class="tabla"><table><thead><tr><th>Fecha</th><th>Email</th><th>Monto</th><th>Estado</th><th>N° Mercado Pago</th></tr></thead><tbody>${cobros.map((x) => `<tr><td>${esc(String(x.fecha).slice(0, 10))}</td><td>${esc(x.email)}</td><td>${pesos(x.monto)}</td><td>${esc(x.estado)}</td><td>${esc(x.id)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="aviso">Aún no hay cobros: el Dashboard se inaugura el 15 de diciembre de 2026 y el primer cobro llega el día 1 del mes siguiente a cada inscripción (nunca antes de la inauguración).</p>`}</section>`;
}

// ---------- Regla 380 (16-12-2026): ENTRAR AL DASHBOARD CON EL CORREO ----------
// Germán, 16-12-2026: «Todo debes desarrollarlo» (Dashboard de socios de punta a punta). Hallazgo: quien se inscribía con Mercado
// Pago, o ganaba un plan (concurso, 3 referidos), quedaba en la tabla usuarios, pero /socios solo abría con la clave de la Cofradía:
// pagaba y no tenía cómo entrar. Ahora escribe su email en /socios y le llega un enlace que vale 30 minutos. El enlace no se guarda
// en la base (va firmado con SOCIOS_CLAVE), así que no hay tabla nueva ni filas extra: una lectura por pedido y otra al entrar.
// Misma respuesta exista o no el correo (nadie puede averiguar quién es socio). Tope: 3 enlaces al día por correo.
const ENTRAR_MIN = 30, ENTRAR_DIA = 3, GRACIA_PLAN = 3 * 86400000;   // gracia: 3 días tras el vence, por si Mercado Pago reintenta el cobro
const deB64uTexto = (s) => { try { return new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0))); } catch { return ""; } };
function planVigente(f, ahora = Date.now()) {
  if (!f || !["prueba", "activo"].includes(f.estado)) return false;
  if (!f.vence) return true;
  const v = Date.parse(String(f.vence).length === 10 ? f.vence + "T23:59:59-03:00" : f.vence);
  return !Number.isFinite(v) || v + GRACIA_PLAN >= ahora;
}
async function usuarioVigente(env, email) {
  if (!env.DB || !email) return null;
  const r = await env.DB.prepare("SELECT email, estado, plan, vence FROM usuarios WHERE email = ? OR email = ?").bind(email, emailCanonico(email)).all().catch(() => ({ results: [] }));
  return (r.results || []).find((f) => planVigente(f)) || null;
}
async function cookieSocio(env, f) {
  const fin = f && f.vence ? Date.parse(String(f.vence).length === 10 ? f.vence + "T23:59:59-03:00" : f.vence) + GRACIA_PLAN : NaN;
  const vence = Math.min(Date.now() + 30 * 86400000, Number.isFinite(fin) ? fin : Infinity);
  const seg = Math.max(60, Math.floor((vence - Date.now()) / 1000));
  return `cn_socio=${vence}.${await firma("socio|" + vence, env.SOCIOS_CLAVE)}; Max-Age=${seg}; Path=/; Secure; HttpOnly; SameSite=Lax`;
}
// POST /socios/correo
async function pedirEnlaceSocio(req, env) {
  const listo = "Si ese email tiene un plan vigente del Dashboard Financiero, te enviamos un enlace para entrar. Revisa tu bandeja (también spam y promociones): vale 30 minutos.";
  if (!env.SOCIOS_CLAVE || !env.DB) return paginaSocios(false, "El área de socios se habilita pronto.");
  if (!ORIGEN_OK(req)) return paginaSocios(false, "Origen no permitido.");
  const hoy = fechaChile(), ip = await huellaVisitante(req, env, hoy, false);
  if (!(await bajoLimite(env, "se:" + ip))) return paginaSocios(false, "Demasiados intentos seguidos. Espera un minuto y vuelve a intentar.");
  const cuerpo = await leerCuerpo(req, 4000);
  if (cuerpo === null) return paginaSocios(false, "El formulario es demasiado largo.");
  const f = new URLSearchParams(cuerpo);
  if (f.get("pagina_web")) return paginaSocios(false, "", null, [], listo);   // trampa para robots: misma respuesta
  const email = String(f.get("email") || "").trim().toLowerCase().slice(0, 120);
  if (!/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/.test(email)) return paginaSocios(false, "Ese email no parece válido.");
  const cuenta = await env.DB.prepare("INSERT INTO intentos (ip, fecha, n) VALUES (?, ?, 1) ON CONFLICT(ip, fecha) DO UPDATE SET n = n + 1 RETURNING n")
    .bind("se:" + (await sha256hex(emailCanonico(email))).slice(0, 24), hoy).first().catch(() => null);
  if (cuenta && cuenta.n > ENTRAR_DIA) return paginaSocios(false, "", null, [], listo);
  const fila = await usuarioVigente(env, email);
  if (fila && hayCorreo(env)) {
    const exp = Date.now() + ENTRAR_MIN * 60000, dest = fila.email;
    const t = `${exp}.${b64uTexto(dest)}.${await firma("entrar|" + exp + "|" + dest, env.SOCIOS_CLAVE)}`;
    const enlace = `https://${DOMINIO}/socios/entrar?t=${encodeURIComponent(t)}`;
    await enviarCorreo(env, { to: dest, subject: "Tu enlace para entrar al Dashboard Financiero",
      text: `Hola:\n\nPara entrar al Dashboard Financiero de Cofrade News, abre este enlace (vale 30 minutos):\n${enlace}\n\nSi no lo pediste, no hagas nada: sin el enlace nadie puede entrar.\n\nCofrade News`,
      html: `<p>Hola:</p><p>Para entrar al Dashboard Financiero de Cofrade News, toca el botón (vale 30 minutos):</p><p><a href="${esc(enlace)}" style="display:inline-block;background:#B8892B;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:600">Entrar al Dashboard</a></p><p style="color:#5B6472;font-size:14px">Si no lo pediste, no hagas nada: sin el enlace nadie puede entrar.</p>` }).catch(() => false);
  }
  return paginaSocios(false, "", null, [], listo);
}
// GET /socios/entrar?t=…
async function entrarConEnlace(u, env) {
  const malo = () => paginaSocios(false, "Ese enlace venció o no es válido. Escribe tu email y te mandamos uno nuevo.");
  if (!env.SOCIOS_CLAVE) return malo();
  const m = String(u.searchParams.get("t") || "").match(/^(\d{13})\.([A-Za-z0-9_-]{4,240})\.([a-f0-9]{64})$/);
  if (!m || Number(m[1]) < Date.now() || Number(m[1]) > Date.now() + (ENTRAR_MIN + 1) * 60000) return malo();
  const email = deB64uTexto(m[2]);
  if (!email || !iguales(m[3], await firma("entrar|" + m[1] + "|" + email, env.SOCIOS_CLAVE))) return malo();
  const fila = await usuarioVigente(env, email);   // el plan pudo cancelarse entre el correo y el clic
  if (!fila) return paginaSocios(false, "Tu plan del Dashboard Financiero no está vigente. Revisa tu suscripción en Mercado Pago o escríbenos a " + CORREO_HOLA + ".");
  return new Response(null, { status: 303, headers: { Location: "/socios", "Cache-Control": "no-store", "Set-Cookie": await cookieSocio(env, fila) } });
}
