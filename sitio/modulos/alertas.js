// ═══ 10-12-2026 · Regla 181 · Alertas al celular (Web Push estándar, gratis) ════════════════════════════════════════════════════════
// Germán: «comencemos por incorporar... las "Alertas al celular"». Tres temas que el lector elige: la edición de la mañana, sismos de
// magnitud 6 o más en Chile (catálogo oficial del Centro Sismológico Nacional) y avisos importantes que Germán manda desde el Panel.
// Cómo funciona, sin pagar nada ni crear cuentas: (1) el Worker genera UNA vez su par de claves VAPID y las guarda en D1 (tabla config):
// nadie las ve ni hay que pegarlas en ningún lado. (2) El navegador del lector se suscribe con la clave pública y nos deja solo la
// dirección de entrega de su servicio de avisos (Google, Apple, Mozilla o Microsoft) y los temas: ni correo, ni nombre, ni IP. (3) Para
// avisar se manda un «toque» sin contenido firmado con VAPID; el aparato despierta, pide /alertas/ultima y muestra el aviso. Así no hay
// que cifrar nada y el texto siempre es el último bueno. (4) Cada alerta tiene una clave única (edicion:AAAA-MM-DD, sismo:<id>): nunca
// sale dos veces. (5) Se envía en tandas de 30 (tope de pedidos por visita del plan gratis); la tanda siguiente la empuja el próximo
// /alertas/revisar (GitHub cada 5 minutos) o la próxima visita a la portada. (6) Direcciones que el servicio da por muertas (404/410) se
// borran solas. En iPhone funciona solo con Cofrade News instalada en la pantalla de inicio (iOS 16.4 o más nuevo; regla de Apple).
// No reemplaza la alerta oficial del Estado (SAE de SENAPRED): el aviso lo dice.
const ALERTAS_TABLAS = [
  "CREATE TABLE IF NOT EXISTS push_subs (endpoint TEXT PRIMARY KEY, huella TEXT NOT NULL, temas TEXT NOT NULL, creado TEXT NOT NULL, ultimo TEXT, fallas INTEGER NOT NULL DEFAULT 0)",
  "CREATE INDEX IF NOT EXISTS push_subs_huella ON push_subs (huella)",
  "CREATE TABLE IF NOT EXISTS alertas (id INTEGER PRIMARY KEY AUTOINCREMENT, tema TEXT NOT NULL, clave TEXT NOT NULL UNIQUE, titulo TEXT NOT NULL, cuerpo TEXT NOT NULL, url TEXT NOT NULL, creado TEXT NOT NULL, cursor TEXT NOT NULL DEFAULT '', enviados INTEGER NOT NULL DEFAULT 0, terminado TEXT)",
];
const ALERTA_TEMAS = { edicion: "La edición de la mañana", sismo: "Sismos de magnitud 6 o más en Chile", aviso: "Avisos importantes de Cofrade News",
  local: "Sismos cerca de tu comuna (magnitud 4,5 o más, a 150 km o menos)" };
// 14-12-2026 (regla 322). Germán: «En "Alertas" agregar un filtro para que los lectores seleccionen su Comuna». El lector elige su comuna
// (346, de las 16 regiones, con su punto central: paquetes npm comunas-chile-mjt y dpacl, MIT, revisados a mano) y el tema «local» le avisa
// los sismos de magnitud 4,5 o más a 150 km o menos de su comuna. Se guarda solo el nombre de la comuna junto a la dirección de avisos.
const COMUNAS_CL = __COMUNAS_CL__;
const ALERTA_LOCAL_MAG = 4.5, ALERTA_LOCAL_KM = 150;
const _comunaGeo = new Map(COMUNAS_CL.comunas.map((c) => [c[0], [c[2], c[3]]]));
function kmEntre(a, b, c, d) { const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(x)); }
function comunaCerca(comuna, lat, lon) { const g = _comunaGeo.get(String(comuna || "")); return !!g && Number.isFinite(lat) && Number.isFinite(lon) && kmEntre(g[0], g[1], lat, lon) <= ALERTA_LOCAL_KM; }
const ALERTA_LOTE = 30, ALERTA_SISMO_MAG = 6.0, ALERTA_SISMO_MIN = 90;
// solo servicios de avisos reales: el Worker nunca manda pedidos a una dirección cualquiera que alguien invente
const PUSH_HOST_OK = /^(?:fcm\.googleapis\.com|android\.googleapis\.com|updates\.push\.services\.mozilla\.com|[a-z0-9-]+\.push\.services\.mozilla\.com|web\.push\.apple\.com|[a-z0-9.-]+\.push\.apple\.com|[a-z0-9-]+\.notify\.windows\.com|[a-z0-9-]+\.wns\.windows\.com)$/;
let _alertasTablas = false, _vapid = null;
const _jwts = new Map();
const b64u = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const b64uTexto = (t) => b64u(new TextEncoder().encode(t));
async function alertasTablas(env) {
  if (_alertasTablas) return;
  await env.DB.batch(ALERTAS_TABLAS.map((s) => env.DB.prepare(s)));
  for (const q of ["ALTER TABLE push_subs ADD COLUMN comuna TEXT", "ALTER TABLE alertas ADD COLUMN lat REAL", "ALTER TABLE alertas ADD COLUMN lon REAL"]) {
    try { await env.DB.prepare(q).run(); } catch (e) {}   // regla 322: ya existe la columna
  }
  _alertasTablas = true;
}
async function huellaPush(endpoint) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(endpoint)));
  return [...new Uint8Array(h)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}
// Claves VAPID: se crean una sola vez. Si dos visitas las crean a la vez, gana la primera que quedó escrita y ambas usan esa.
async function vapidClaves(env) {
  if (_vapid) return _vapid;
  let v = await leerConfig(env, "vapid_v1");
  if (!v) {
    const par = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const pub = b64u(await crypto.subtle.exportKey("raw", par.publicKey));
    const priv = await crypto.subtle.exportKey("jwk", par.privateKey);
    await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('vapid_v1', ?) ON CONFLICT(clave) DO NOTHING").bind(JSON.stringify({ pub, priv })).run();
    v = await leerConfig(env, "vapid_v1");
  }
  const j = JSON.parse(v);
  _vapid = { pub: j.pub, llave: await crypto.subtle.importKey("jwk", j.priv, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]) };
  return _vapid;
}
// Firma VAPID (RFC 8292): un JWT ES256 por servicio, que se reutiliza hasta 1 hora antes de vencer (Apple pide no renovarlo más de 1 vez por hora)
async function jwtVapid(env, endpoint) {
  const aud = new URL(endpoint).origin, ahora = Math.floor(Date.now() / 1000), g = _jwts.get(aud);
  if (g && g.exp - ahora > 3600) return g.t;
  const { llave } = await vapidClaves(env), exp = ahora + 12 * 3600;
  const base = b64uTexto(JSON.stringify({ typ: "JWT", alg: "ES256" })) + "." + b64uTexto(JSON.stringify({ aud, exp, sub: "mailto:hola@cofrad.es" }));
  const firma = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, llave, new TextEncoder().encode(base));   // WebCrypto entrega r||s (64 bytes), lo que pide JWT
  const t = base + "." + b64u(firma);
  _jwts.set(aud, { t, exp });
  return t;
}
function endpointOk(e) {
  try { const u = new URL(String(e)); return u.protocol === "https:" && PUSH_HOST_OK.test(u.hostname) && String(e).length <= 800; } catch { return false; }
}
function temasDe(x) {
  const l = (Array.isArray(x) ? x : String(x || "").split(",")).map((t) => String(t).trim()).filter((t) => ALERTA_TEMAS[t]);
  return [...new Set(l)].sort();
}
async function alertasSuscribir(req, env) {
  const R = (o, s = 200) => jsonR(o, s);
  if (!env.DB || !ORIGEN_OK(req)) return R({ ok: false }, 403);
  if (!(await bajoLimite(env, "push:" + (req.headers.get("CF-Connecting-IP") || "x")))) return R({ ok: false, error: "Demasiados intentos. Prueba en un minuto." }, 429);
  const t = await leerCuerpo(req, 4000);
  let d = {};
  try { d = JSON.parse(t || "{}"); } catch { d = {}; }
  const endpoint = String((d.sub && d.sub.endpoint) || d.endpoint || ""), temas = temasDe(d.temas);
  if (!endpointOk(endpoint)) return R({ ok: false, error: "Este navegador no entregó una dirección de avisos válida." }, 400);
  const comuna = _comunaGeo.has(String(d.comuna || "")) ? String(d.comuna) : null;
  if (temas.includes("local") && !comuna) return R({ ok: false, error: "Elige tu comuna para los sismos cercanos." }, 400);
  await alertasTablas(env);
  if (!temas.length) {
    await env.DB.prepare("DELETE FROM push_subs WHERE endpoint = ?").bind(endpoint).run();
    return R({ ok: true, temas: [] });
  }
  const ahora = new Date().toISOString();
  await env.DB.prepare("INSERT INTO push_subs (endpoint, huella, temas, creado, ultimo, comuna) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(endpoint) DO UPDATE SET temas = excluded.temas, ultimo = excluded.ultimo, comuna = excluded.comuna, fallas = 0")
    .bind(endpoint, await huellaPush(endpoint), temas.join(","), ahora, ahora, comuna).run();
  return R({ ok: true, temas, comuna });
}
// Para el aparato que recibió el toque: la última alerta de SUS temas (últimas 24 horas). Sin dirección conocida, la última de todas.
async function alertaUltima(u, env) {
  const nada = () => jsonR({ ok: false }, 200);
  if (!env.DB) return nada();
  await alertasTablas(env);
  const h = String(u.searchParams.get("s") || "");
  const sub = /^[a-f0-9]{24}$/.test(h) ? await env.DB.prepare("SELECT temas, comuna FROM push_subs WHERE huella = ?").bind(h).first() : null;
  const temas = sub ? temasDe(sub.temas) : Object.keys(ALERTA_TEMAS).filter((t) => t !== "local");
  if (!temas.length) return nada();
  const desde = new Date(Date.now() - 86400000).toISOString();
  const lista = ((await env.DB.prepare(`SELECT id, tema, titulo, cuerpo, url, creado, lat, lon FROM alertas WHERE creado > ? AND tema IN (${temas.map(() => "?").join(",")}) ORDER BY id DESC LIMIT 6`)
    .bind(desde, ...temas).all()).results) || [];
  // regla 322: un aviso «local» solo le corresponde a quien tiene su comuna a 150 km o menos del sismo
  const a = lista.find((x) => x.tema !== "local" || (sub && comunaCerca(sub.comuna, x.lat, x.lon)));
  if (!a) return nada();
  return new Response(JSON.stringify({ ok: true, id: a.id, tema: a.tema, titulo: a.titulo, cuerpo: a.cuerpo, url: a.url }),
    { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...SEGURIDAD } });
}
async function crearAlerta(env, tema, clave, titulo, cuerpo, url, geo) {
  await alertasTablas(env);
  const r = await env.DB.prepare("INSERT INTO alertas (tema, clave, titulo, cuerpo, url, creado, lat, lon) VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(clave) DO NOTHING")
    .bind(tema, String(clave).slice(0, 80), String(titulo).slice(0, 90), String(cuerpo).slice(0, 220), String(url).slice(0, 300), new Date().toISOString(),
      geo && Number.isFinite(geo.lat) ? geo.lat : null, geo && Number.isFinite(geo.lon) ? geo.lon : null).run();
  return !!(r.meta && r.meta.changes);
}
async function empujar(env, endpoint, tema) {
  const { pub } = await vapidClaves(env);
  const r = await fetch(endpoint, { method: "POST", headers: { TTL: tema === "sismo" ? "3600" : "43200", Urgency: tema === "aviso" ? "normal" : "high", Topic: "cn-" + tema,
    Authorization: `vapid t=${await jwtVapid(env, endpoint)}, k=${pub}`, "Content-Length": "0" }, signal: AbortSignal.timeout(8000) });
  if (r.body) r.body.cancel().catch(() => {});
  return r.status;
}
// Una tanda de la alerta pendiente más antigua. Devuelve { id, enviados, muertos, pendiente }.
async function procesarAlertas(env) {
  await alertasTablas(env);
  const a = await env.DB.prepare("SELECT id, tema, cursor, lat, lon FROM alertas WHERE terminado IS NULL ORDER BY id LIMIT 1").first();
  if (!a) return { pendiente: false };
  const subs = ((await env.DB.prepare("SELECT endpoint, fallas, comuna FROM push_subs WHERE endpoint > ? AND (',' || temas || ',') LIKE ? ORDER BY endpoint LIMIT ?")
    .bind(a.cursor, `%,${a.tema},%`, ALERTA_LOTE).all()).results) || [];
  let ok = 0, muertos = 0;
  const ops = [];
  for (const s of subs) {
    if (a.tema === "local" && !comunaCerca(s.comuna, a.lat, a.lon)) continue;   // regla 322: solo comunas a 150 km o menos
    let st = 0;
    try { st = await empujar(env, s.endpoint, a.tema); } catch { st = 0; }
    if (st >= 200 && st < 300) ok++;
    else if (st === 404 || st === 410 || (s.fallas >= 4 && st !== 429)) { muertos++; ops.push(env.DB.prepare("DELETE FROM push_subs WHERE endpoint = ?").bind(s.endpoint)); }
    else ops.push(env.DB.prepare("UPDATE push_subs SET fallas = fallas + 1 WHERE endpoint = ?").bind(s.endpoint));
  }
  const fin = subs.length < ALERTA_LOTE;
  ops.push(env.DB.prepare("UPDATE alertas SET cursor = ?, enviados = enviados + ?, terminado = ? WHERE id = ?")
    .bind(subs.length ? subs[subs.length - 1].endpoint : a.cursor, ok, fin ? new Date().toISOString() : null, a.id));
  await env.DB.batch(ops);
  return { id: a.id, enviados: ok, muertos, pendiente: !fin || !!(await env.DB.prepare("SELECT 1 FROM alertas WHERE terminado IS NULL LIMIT 1").first()) };
}
// La edición de hoy, una vez, desde las 06:30 de Chile (con sus 3 titulares de «Lo que mueve la aguja»)
async function alertaEdicion(env, ctx) {
  const hoy = fechaChile(), h = Number(_FMT_HORA_CL.format(new Date()));
  if (!(h >= 6 && h <= 22)) return false;
  const lista = await indice(ctx);
  if (lista[0] !== hoy) return false;
  const rs = await resumenDe(hoy, ctx);
  if (!(rs && rs.tres && rs.tres.length) && h < 9) return false;   // espera los titulares del día hasta las 9:00; después sale con el texto general
  const cuerpo = rs && rs.tres && rs.tres.length ? rs.tres.slice(0, 2).join(" · ") : "Lo que mueve la aguja hoy en Chile y el mundo, con la fuente de cada dato.";
  return crearAlerta(env, "edicion", "edicion:" + hoy, "Cofrade News · la edición de hoy ya está lista", cuerpo, `/edicion/${hoy}`);
}
// Sismo: GitHub (herramientas/alerta_sismo.py, cada 5 minutos) deja datos/sismo-alerta.json con el último de magnitud 6 o más del CSN
async function alertaSismo(env, ctx) {
  const r = await desdeGitHub("datos/sismo-alerta.json", 60, ctx).catch(() => null);
  if (!r) return false;
  let j = null;
  try { j = await r.json(); } catch { return false; }
  const mag = Number(j && j.magnitud), t = Date.parse(j && j.utc);
  if (!j || !/^[\w:.-]{4,60}$/.test(String(j.id || "")) || !(mag >= ALERTA_SISMO_MAG) || !Number.isFinite(t) || Date.now() - t > ALERTA_SISMO_MIN * 60000) return false;
  const mg = mag.toFixed(1).replace(".", ","), hora = String(j.hora_local || "").slice(11, 16), ref = String(j.referencia || "").slice(0, 90);
  return crearAlerta(env, "sismo", "sismo:" + j.id, `Sismo de magnitud ${mg} en Chile`,
    `${hora ? hora + " · " : ""}${ref}. Fuente: Centro Sismológico Nacional. Sigue siempre las instrucciones de SENAPRED y del SHOA.`, "/#en-vivo");
}
// El «reloj»: GitHub cada 5 minutos (POST /alertas/revisar) y, de respaldo, una visita a la portada (como máximo una revisión cada 5 minutos)
async function alertaSismoLocal(env, ctx) {
  const r = await desdeGitHub("datos/sismo-local.json", 60, ctx).catch(() => null);
  if (!r) return false;
  let j = null;
  try { j = await r.json(); } catch { return false; }
  const mag = Number(j && j.magnitud), t = Date.parse(j && j.utc), lat = Number(j && j.lat), lon = Number(j && j.lon);
  if (!j || !/^[\w:.-]{4,60}$/.test(String(j.id || "")) || !(mag >= ALERTA_LOCAL_MAG) || !Number.isFinite(t) || Date.now() - t > ALERTA_SISMO_MIN * 60000 || !Number.isFinite(lat) || !Number.isFinite(lon)) return false;
  const mg = mag.toFixed(1).replace(".", ","), hora = String(j.hora_local || "").slice(11, 16), ref = String(j.referencia || "").slice(0, 90);
  return crearAlerta(env, "local", "local:" + j.id, `Sismo de magnitud ${mg} cerca de tu comuna`,
    `${hora ? hora + " · " : ""}${ref}. Fuente: Centro Sismológico Nacional. Sigue siempre las instrucciones de SENAPRED y del SHOA.`, "/#en-vivo", { lat, lon });
}
async function alertasRevisar(env, ctx, origen) {
  try {
    if (!env.DB) return { ok: false };
    await alertasTablas(env);
    const ahora = Date.now();
    const gh = origen === "github";   // cada reloj con su candado: GitHub no queda frenado por una visita reciente
    const c = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES (?1, ?2) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?3")
      .bind(gh ? "alertas_reloj_gh" : "alertas_reloj", String(ahora), ahora - (gh ? 40000 : 300000)).run();
    if (!c || !c.meta || c.meta.changes !== 1) return { ok: true, saltado: true };
    const nuevas = [await alertaSismo(env, ctx).catch(() => false), await alertaSismoLocal(env, ctx).catch(() => false), await alertaEdicion(env, ctx).catch(() => false)].filter(Boolean).length;
    let p = await procesarAlertas(env), env_ = p.enviados || 0;
    for (let i = 0; i < 2 && p.pendiente && env_ < ALERTA_LOTE; i++) { p = await procesarAlertas(env); env_ += p.enviados || 0; }   // varias alertas chicas en una vuelta
    return { ok: true, nuevas, ...p, enviados: env_ };
  } catch (e) { return { ok: false, error: String((e && e.message) || e).slice(0, 80) }; }
}
// Panel: suscritos por tema y las últimas alertas; Germán puede mandar un aviso importante
async function alertasPanel(env) {
  try {
    await alertasTablas(env);
    const [subs, ult] = await Promise.all([
      env.DB.prepare("SELECT temas FROM push_subs").all().then((r) => r.results || []),
      env.DB.prepare("SELECT tema, titulo, creado, enviados, terminado FROM alertas ORDER BY id DESC LIMIT 6").all().then((r) => r.results || [])]);
    const cuenta = {};
    for (const s of subs) for (const t of temasDe(s.temas)) cuenta[t] = (cuenta[t] || 0) + 1;
    const filas = ult.map((a) => `<tr><td>${esc(String(a.creado).slice(0, 16).replace("T", " "))} UTC</td><td>${esc(ALERTA_TEMAS[a.tema] || a.tema)}</td><td>${esc(a.titulo)}</td><td>${a.enviados}${a.terminado ? "" : " (enviando…)"}</td></tr>`).join("");
    return `<section id="alertas"><h2>Alertas al celular</h2><p class="sub">Aparatos suscritos: <b>${subs.length}</b> · ${Object.keys(ALERTA_TEMAS).map((t) => `${esc(ALERTA_TEMAS[t])}: <b>${cuenta[t] || 0}</b>`).join(" · ")}.</p>
${filas ? `<table class="tabla"><thead><tr><th>Creada</th><th>Tema</th><th>Título</th><th>Entregadas</th></tr></thead><tbody>${filas}</tbody></table>` : "<p>Aún no se ha enviado ninguna alerta.</p>"}
<form method="post" action="/panel/alertas" class="form-anun" style="max-width:40em"><fieldset><legend>Enviar un aviso importante</legend>
<label class="ancho">Título (máx. 90) *<input name="titulo" required maxlength="90"></label><label class="ancho">Texto (máx. 220) *<input name="cuerpo" required maxlength="220"></label>
<label class="ancho">Enlace dentro del sitio (opcional)<input name="url" maxlength="200" placeholder="/edicion"></label></fieldset>
<button class="btn oro" type="submit">Enviar a los suscritos de «Avisos importantes»</button></form></section>`;
  } catch { return ""; }
}
async function accionAlertasPanel(req, env, ctx) {
  if (!(await esAdmin(req, env)) || !ORIGEN_OK(req)) return new Response("No autorizado.", { status: 403 });
  const f = new URLSearchParams((await leerCuerpo(req, 3000)) || "");
  const titulo = String(f.get("titulo") || "").trim(), cuerpo = String(f.get("cuerpo") || "").trim();
  let url = String(f.get("url") || "/").trim();
  if (!/^\/[\w\-/#?=&.]*$/.test(url)) url = "/";
  if (titulo.length < 3 || cuerpo.length < 3) return new Response(null, { status: 303, headers: { Location: "/panel?al=falta#alertas" } });
  await crearAlerta(env, "aviso", "aviso:" + Date.now(), titulo, cuerpo, url);
  ctx.waitUntil(procesarAlertas(env).catch(() => null));
  return new Response(null, { status: 303, headers: { Location: "/panel?al=ok#alertas" } });
}
