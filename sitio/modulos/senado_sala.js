// 26-11-2026 · Decisiones de la Sala del Senado desde la fuente oficial. Germán (con captura de la edición: «Senado 1» en noviembre):
// «Puedes verificar si el Senado ha tenido más de una votación en el mes de Noviembre?». No: en noviembre la Sala votó, entre otros,
// el Presupuesto 2027, la Sala Cuna Universal, combustibles, incendios forestales y varias nacionalidades por gracia. El voto de cada
// senador venía de la API del Senado (web-back.senado.cl), que hoy responde con un desafío anti-robots, y de una copia pública que dejó
// de actualizarse el 21-10-2026. No se salta ningún bloqueo: se usa la página pública de Tramitación de proyectos del Senado
// (tramitacion.senado.cl, «últimos movimientos»), que lista cada decisión de Sala con fecha, boletín, etapa y resultado, sin desafío,
// y respetando su robots.txt. El sitio la lee como mucho cada 6 horas, en segundo plano, y acumula cada fila en D1 (tabla senado_sala),
// porque la página muestra solo los movimientos recientes. En la edición, el panel «Senado» del mes muestra esas decisiones, con enlace
// a cada boletín, y los contadores toman el mayor entre lo que traía la edición y lo oficial. Lo que la fuente no publica (el voto de
// cada senador) se dice, no se inventa.
const SENADO_SALA_URL = "https://tramitacion.senado.cl/appsenado/index.php?ac=ultimos_vistos&mo=tramitacion";
const SENADO_SALA_TABLA = "CREATE TABLE IF NOT EXISTS senado_sala (clave TEXT PRIMARY KEY, fecha TEXT NOT NULL, boletin TEXT NOT NULL, titulo TEXT, etapa TEXT, resultado TEXT, visto TEXT NOT NULL)";
const SS_UA = "CofradeNews/1.0 (+https://www.cofrad.es; noticias@cofrad.es)";
const ssEsc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const ssTexto = (s) => String(s || "").replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/\s+/g, " ").trim();
const ssAprobado = (r) => /aprob|despach/i.test(r) && !/rechaz/i.test(r);
const ssRechazado = (r) => /rechaz/i.test(r);
const ssDecision = (r) => ssAprobado(r) || ssRechazado(r);

// ¿Permite el robots.txt leer /appsenado/? (grupo «*»; sin robots.txt o ilegible, se permite como lo hace cualquier navegador)
function ssRobotsPermite(txt, ruta) {
  let aplica = false, permite = true, largo = -1;
  for (const l of String(txt || "").split(/\r?\n/)) {
    const [k, ...r] = l.split("#")[0].split(":"); const v = r.join(":").trim(), c = (k || "").trim().toLowerCase();
    if (c === "user-agent") aplica = v === "*";
    else if (aplica && (c === "disallow" || c === "allow") && v && ruta.startsWith(v) && v.length > largo) { largo = v.length; permite = c === "allow"; }
  }
  return permite;
}
// Filas de la tabla de Sala (grid_nivel1): [{fecha:'2026-11-25', boletin, titulo, etapa, resultado}]
function ssLeerTabla(html) {
  const t = (String(html || "").match(/<table[^>]*id="grid_nivel1"[\s\S]*?<\/table>/) || [""])[0];
  const out = [];
  for (const m of t.matchAll(/<tr>\s*<td>\s*(\d{2})\/(\d{2})\/(\d{4})\s*<\/td>\s*<td>([\s\S]*?)<\/td>\s*<td>([\s\S]*?)<\/td>\s*<td>([\s\S]*?)<\/td>\s*<td>([\s\S]*?)<\/td>/g)) {
    const boletin = (ssTexto(m[4]).match(/\d{3,6}-\d{2}/) || [""])[0];
    if (!boletin) continue;
    out.push({ fecha: `${m[3]}-${m[2]}-${m[1]}`, boletin, titulo: ssTexto(m[5]).slice(0, 400), etapa: ssTexto(m[6]).slice(0, 200), resultado: ssTexto(m[7]).slice(0, 200) });
  }
  return out;
}
async function senadoSalaActualizar(env) {
  const ahora = new Date().toISOString();
  try {
    await env.DB.prepare(SENADO_SALA_TABLA).run();
    const rb = await fetch("https://tramitacion.senado.cl/robots.txt", { headers: { "User-Agent": SS_UA }, signal: AbortSignal.timeout(10000) }).catch(() => null);
    if (rb && rb.ok && !ssRobotsPermite(await rb.text(), "/appsenado/index.php")) { await ponerConfig(env, "senado_sala_estado", JSON.stringify({ ok: false, hora: ahora, motivo: "robots.txt no lo permite" })); return 0; }
    const r = await fetch(SENADO_SALA_URL, { headers: { "User-Agent": SS_UA, Accept: "text/html" }, signal: AbortSignal.timeout(20000) });
    const html = r.ok ? await r.text() : "";
    const filas = ssLeerTabla(html);
    if (!filas.length) { await ponerConfig(env, "senado_sala_estado", JSON.stringify({ ok: false, hora: ahora, motivo: `sin filas (HTTP ${r.status})` })); return 0; }
    await env.DB.batch(filas.map((f) => env.DB.prepare("INSERT INTO senado_sala (clave, fecha, boletin, titulo, etapa, resultado, visto) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(clave) DO UPDATE SET resultado=excluded.resultado, titulo=excluded.titulo, visto=excluded.visto")
      .bind(`${f.fecha}|${f.boletin}|${f.etapa}`.slice(0, 300), f.fecha, f.boletin, f.titulo, f.etapa, f.resultado, ahora)));
    await ponerConfig(env, "senado_sala_estado", JSON.stringify({ ok: true, hora: ahora, filas: filas.length, mas_nueva: filas.map((f) => f.fecha).sort().pop() }));
    return filas.length;
  } catch (e) {
    try { await ponerConfig(env, "senado_sala_estado", JSON.stringify({ ok: false, hora: ahora, motivo: String(e.message || e).slice(0, 120) })); } catch { /* nada */ }
    return 0;
  }
}
// Lee lo guardado; si la última lectura tiene más de 6 horas, pide otra en segundo plano (una sola a la vez: candado en config)
// 30-11-2026 (Germán: «revisa que la cantidad de votaciones en el mes sea correcta y coherente… que no falte ninguna, y tampoco que
// existan duplicidades»): el diario juntaba en una sola las votaciones del mismo boletín y día con los mismos votos (noviembre: 404
// votaciones oficiales mostradas como 280) y saltaba los empates. GitHub deja en datos/senado-mes.json una fila por votación oficial
// del Senado ([fecha, boletín, A/R/E], servicio público de Tramitación); con eso el sitio corrige contadores, KPI y tabla del panel.
async function senadoMesLeer() {
  try {
    const r = await fetch(RAW + "datos/senado-mes.json", { cf: { cacheTtl: 900, cacheEverything: true }, signal: AbortSignal.timeout(8000) });
    const j = r.ok ? await r.json() : null;
    return j && j.meses && typeof j.meses === "object" ? j : null;
  } catch { return null; }
}
// 16-12-2026 (regla 378): copia de la lista oficial de Sala que GitHub lee cada mañana por Exa (el Senado bloquea al sitio desde el 01-12)
async function senadoSalaExa() {
  try {
    const r = await fetch(RAW + "datos/senado-sala.json", { cf: { cacheTtl: 900, cacheEverything: true }, signal: AbortSignal.timeout(8000) });
    const j = r.ok ? await r.json() : null;
    return j && Array.isArray(j.filas) ? j.filas.filter((f) => f && /^\d{4}-\d{2}-\d{2}$/.test(f.fecha) && /^\d{3,6}-\d{2}$/.test(f.boletin)) : [];
  } catch { return []; }
}
async function senadoSalaDatos(env, ctx) {
  const mesP = senadoMesLeer(), exaP = senadoSalaExa();
  const d0 = await senadoSalaD1(env, ctx);
  const oficial = await mesP, ex = await exaP;
  let d = d0;
  if (ex.length) {
    const vistos = new Set(((d0 && d0.filas) || []).map((f) => `${f.fecha}|${f.boletin}|${f.etapa}`));
    const filas = ((d0 && d0.filas) || []).concat(ex.filter((f) => !vistos.has(`${f.fecha}|${f.boletin}|${f.etapa}`)).map((f) => ({ fecha: f.fecha, boletin: f.boletin, titulo: f.titulo || "", etapa: f.etapa || "", resultado: f.resultado || "" })));
    filas.sort((a, b) => (a.fecha < b.fecha ? 1 : a.fecha > b.fecha ? -1 : a.boletin < b.boletin ? -1 : 1));
    d = { estado: (d0 && d0.estado) || null, filas };
  }
  return d || oficial ? { estado: (d && d.estado) || null, filas: (d && d.filas) || [], oficial } : null;
}
async function senadoSalaD1(env, ctx) {
  if (!env.DB) return null;
  try {
    await env.DB.prepare(SENADO_SALA_TABLA).run();
    const est = JSON.parse((await leerConfig(env, "senado_sala_estado")) || "null");
    const viejo = !est || Date.now() - Date.parse(est.hora) > 6 * 3600e3;
    if (viejo) {
      const cand = await leerConfig(env, "senado_sala_candado");
      if (!cand || Date.now() - Date.parse(cand) > 300e3) {
        await ponerConfig(env, "senado_sala_candado", new Date().toISOString());
        const t = senadoSalaActualizar(env).catch(() => 0);
        if (ctx && ctx.waitUntil) ctx.waitUntil(t); else await t;
      }
    }
    const filas = (await env.DB.prepare("SELECT fecha, boletin, titulo, etapa, resultado FROM senado_sala ORDER BY fecha DESC, boletin").all()).results || [];
    return { estado: est, filas };
  } catch { return null; }
}
function ssMes(datos, mes, hasta) {
  const f = ((datos && datos.filas) || []).filter((x) => x.fecha.startsWith(mes) && (!hasta || x.fecha <= hasta) && ssDecision(x.resultado));
  return { filas: f, proyectos: new Set(f.map((x) => x.boletin)).size, aprobados: f.filter((x) => ssAprobado(x.resultado)).length, rechazados: f.filter((x) => ssRechazado(x.resultado)).length };
}
// Conteo oficial del mes hasta la fecha de la edición: votaciones (una por votación oficial, sin juntar ni repetir), proyectos y, por
// proyecto, su resultado: la última decisión de Sala del mes si la hay (Tramitación) y si no, el de su última votación.
// → null si no hay datos oficiales de ese mes
function ssOficial(datos, mes, hasta) {
  const L = (((datos && datos.oficial) || {}).meses || {})[mes];
  if (!Array.isArray(L) || !L.length) return null;
  const bol = new Map();
  let votaciones = 0;
  for (const x of L) {
    if (!Array.isArray(x) || (hasta && String(x[0]) > hasta)) continue;
    votaciones++;
    const b = bol.get(x[1]) || { n: 0, fecha: "", res: "", fres: "", titulo: "", decision: "" };
    b.n++;
    if (String(x[0]) >= b.fecha) b.fecha = String(x[0]);
    // el resultado del proyecto: su última votación aprobada o rechazada (un empate no decide el proyecto)
    if ((x[2] === "A" || x[2] === "R") && String(x[0]) >= b.fres) { b.res = x[2]; b.fres = String(x[0]); }
    else if (x[2] === "E" && !b.fres) b.res = "E";
    bol.set(x[1], b);
  }
  for (const f of ssMes(datos, mes, hasta).filas) {   // decisiones de Sala (D1), ordenadas de la más nueva a la más vieja
    const b = bol.get(f.boletin) || { n: 0, fecha: f.fecha, res: "", fres: "", titulo: "", decision: "" };
    if (!b.decision) { b.decision = f.resultado; b.titulo = f.titulo; }
    bol.set(f.boletin, b);
  }
  let aprobados = 0, rechazados = 0, repetidos = 0;
  for (const b of bol.values()) {
    const r = b.decision ? (ssRechazado(b.decision) ? "R" : "A") : b.res;
    b.final = r;
    if (r === "A") aprobados++; else if (r === "R") rechazados++;
    if (b.n > 1) repetidos++;
  }
  return votaciones ? { votaciones, proyectos: bol.size, aprobados, rechazados, repetidos, bol } : null;
}
const ssPlural = (n, s, p) => `${n} ${n === 1 ? s : p}`;
// 27-11-2026 (Germán: «Verifica que las traducciones a inglés se realicen correctamente!!»): el bloque va en los dos idiomas.
const ssBil = (es, en) => `<span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span>`;
const SS_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
function ssResultadoEn(r) {
  const t = String(r || "");
  const base = /^Rechazadas las modificaciones/i.test(t) ? "Amendments rejected" : /^Aprobadas las modificaciones/i.test(t) ? "Amendments approved"
    : /^Aprobado en general y particular a la vez/i.test(t) ? "Approved in principle and in detail at once"
    : /^Aprobado en general y particular con modificaciones/i.test(t) ? "Approved in principle and in detail, with amendments"
    : /^Aprobado en general y particular sin modificaciones/i.test(t) ? "Approved in principle and in detail, without amendments"
    : /^Aprobado en general/i.test(t) ? "Approved in principle" : /^Aprobado con modificaciones/i.test(t) ? "Approved with amendments"
    : /^Aprobado/i.test(t) ? "Approved" : /^Rechazad/i.test(t) ? "Rejected" : /^Despachad/i.test(t) ? "Passed" : "";
  const plazo = (t.match(/indicaciones el (\d{2})\/(\d{2})\/(\d{4})/) || []);
  return base ? base + (plazo[1] ? `; amendments due ${SS_MONTHS[+plazo[2] - 1].slice(0, 3)} ${+plazo[1]}` : "") : t;
}
const SS_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
function ssBloqueOficial(datos, mes, o) {
  const mesEs = SS_MESES[+mes.slice(5) - 1], mesEn = SS_MONTHS[+mes.slice(5) - 1];
  const res = { A: ["Aprobado", "Approved"], R: ["Rechazado", "Rejected"], E: ["Empate", "Tie"], "": ["Sin resultado informado", "No result reported"] };
  const filas = [...o.bol.entries()].sort((a, b) => (b[1].fecha.localeCompare(a[1].fecha)) || (b[1].n - a[1].n)).map(([bo, x]) => {
    const r = x.decision ? [x.decision, ssResultadoEn(x.decision)] : res[x.final] || res[""];
    const num = (bo.match(/\d{3,6}-\d{2}/) || [""])[0]
    const num2 = /^S\s/i.test(bo) ? "" : num;   // los «S 2.758-05» (asuntos solo del Senado) no tienen ficha en Tramitación con ese número
    const enl = num2 ? `<a href="https://tramitacion.senado.cl/appsenado/templates/tramitacion/index.php?boletin_ini=${encodeURIComponent(num2)}" target="_blank" rel="noopener">${ssEsc(bo)}</a>` : ssEsc(bo || "Sin boletín");
    return `<tr><td class="nw">${x.fecha.slice(8)}-${x.fecha.slice(5, 7)}</td><td class="nw">${enl}</td><td>${ssEsc(x.titulo)}</td><td class="nw" style="text-align:right">${x.n}</td><td><span class="vres ${x.final === "R" ? "mal" : "ok"}">${ssBil(ssEsc(r[0]), ssEsc(r[1]))}</span></td></tr>`;
  }).join("");
  const enl = `<a href="https://tramitacion.senado.cl/appsenado/index.php?ac=ultimos_vistos&amp;mo=tramitacion" target="_blank" rel="noopener">`;
  const es = `<b>Votaciones de la Sala del Senado en ${mesEs}: ${o.votaciones}</b> (${ssPlural(o.proyectos, "proyecto", "proyectos")} · ${ssPlural(o.aprobados, "aprobado", "aprobados")} · ${ssPlural(o.rechazados, "rechazado", "rechazados")}). Se cuenta cada votación una sola vez, también los empates y las repetidas por artículo o partida. Fuente oficial: ${enl}Senado de Chile, Tramitación de proyectos</a> (votación por votación y decisiones de Sala). Las votaciones sin boletín (por ejemplo, suspender la sesión) no salen en ese servicio y no se cuentan.`;
  const en = `<b>Senate floor votes in ${mesEn}: ${o.votaciones}</b> (${o.proyectos} bill${o.proyectos === 1 ? "" : "s"} · ${o.aprobados} approved · ${o.rechazados} rejected). Each vote is counted once, ties and repeated votes on articles or budget items included. Official source: ${enl}Senate of Chile, Bill tracking</a> (vote by vote and floor decisions). Votes with no bill number (for example, suspending the session) are not in that service and are not counted. Bill titles are the Senate's official wording in Spanish.`;
  return `<div class="ss-of" data-ss="${o.votaciones}" data-no-tr translate="no"><p class="sub">${ssBil(es, en)}</p>
<div class="tabla-scroll"><table class="tabla"><thead><tr><th>${ssBil("Última", "Last")}</th><th>${ssBil("Boletín", "Bill no.")}</th><th>${ssBil("Proyecto", "Bill")}</th><th>${ssBil("Votaciones", "Votes")}</th><th>${ssBil("Resultado", "Result")}</th></tr></thead><tbody>${filas}</tbody></table></div></div>`;
}
function ssBloque(datos, mes, hasta) {
  const o = ssOficial(datos, mes, hasta);
  if (o) return ssBloqueOficial(datos, mes, o);
  const m = ssMes(datos, mes, hasta);
  if (!m.filas.length) return "";
  const est = (datos && datos.estado) || {};
  const h = est.hora ? new Date(est.hora).toLocaleString("es-CL", { timeZone: "America/Santiago", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false }).replace(",", " a las") : "";
  const filas = m.filas.map((x) => `<tr><td class="nw">${x.fecha.slice(8)}-${x.fecha.slice(5, 7)}</td><td class="nw"><a href="https://tramitacion.senado.cl/appsenado/templates/tramitacion/index.php?boletin_ini=${encodeURIComponent(x.boletin)}" target="_blank" rel="noopener">${ssEsc(x.boletin)}</a></td><td>${ssEsc(x.titulo)}</td><td>${ssEsc(x.etapa)}</td><td><span class="vres ${ssRechazado(x.resultado) ? "mal" : "ok"}">${ssBil(ssEsc(x.resultado), ssEsc(ssResultadoEn(x.resultado)))}</span></td></tr>`).join("");
  const mesEs = SS_MESES[+mes.slice(5) - 1], mesEn = SS_MONTHS[+mes.slice(5) - 1];
  const hEn = est.hora ? new Date(est.hora).toLocaleString("en-US", { timeZone: "America/Santiago", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false }) : "";
  const enl = `<a href="https://tramitacion.senado.cl/appsenado/index.php?ac=ultimos_vistos&amp;mo=tramitacion" target="_blank" rel="noopener">`;
  const es = `<b>Decisiones de la Sala del Senado en ${mesEs}: ${m.filas.length}</b> (${m.proyectos} proyectos · ${m.aprobados} aprobadas · ${m.rechazados} rechazadas). Fuente oficial: ${enl}Senado de Chile, Tramitación de proyectos</a>${h ? `, revisada el ${h}` : ""}. El voto de cada senador está en el detalle de cada proyecto, cuando el servicio oficial lo publica.`;
  const en = `<b>Senate floor decisions in ${mesEn}: ${m.filas.length}</b> (${m.proyectos} bills · ${m.aprobados} approved · ${m.rechazados} rejected). Official source: ${enl}Senate of Chile, Bill tracking</a>${hEn ? `, checked ${hEn}` : ""}. Each senator's vote is in each bill's detail when the official service publishes it. Bill titles and stages are the Senate's official wording in Spanish.`;
  return `<div class="ss-of" data-ss="${m.filas.length}" data-no-tr translate="no"><p class="sub">${ssBil(es, en)}</p>
<div class="tabla-scroll"><table class="tabla"><thead><tr><th>${ssBil("Fecha", "Date")}</th><th>${ssBil("Boletín", "Bill no.")}</th><th>${ssBil("Proyecto", "Bill")}</th><th>${ssBil("Etapa", "Stage")}</th><th>${ssBil("Resultado", "Result")}</th></tr></thead><tbody>${filas}</tbody></table></div></div>`;
}
// Ajusta el total del mes (Cámara + Senado) en el navegador, porque el total va antes en la página que los números de cada cámara
const SS_JS = `<script>(function(){[].forEach.call(document.querySelectorAll('.cg-mes[data-mes]'),function(g){var m=g.getAttribute('data-mes');var c=g.querySelector('button.vcam[data-cam="c"] span'),s=g.querySelector('button.vcam[data-cam="s"] span'),b=document.querySelector('button.cg-mesb[data-mes="'+m+'"] span');if(c&&s&&b){var t=(parseInt(c.textContent,10)||0)+(parseInt(s.textContent,10)||0);if(t&&t!==(parseInt(b.textContent,10)||0))b.textContent=t}})})()</script>`;
const SS_CSS = `<style>.cn-en{display:none}html[lang^="en"] .cn-en{display:inline}html[lang^="en"] .cn-es{display:none}.ss-of{margin:12px 0 18px}.ss-of .tabla td{vertical-align:top}.ss-of .vres.mal{color:#9b2c2c}</style>`;
// Reescritor de la edición. 30-11-2026: corrige TODOS los meses que traiga la edición con el conteo oficial (hasta la fecha de la
// edición): botón «Senado N», KPI por su nombre (antes se cambiaban los 3 primeros a ciegas: con 4 KPI, «Votaciones» recibía el número
// de proyectos), el resumen «(N proyectos · M votaciones)», la frase «Son N votaciones de M proyectos» y la tabla oficial del panel.
// Sin conteo oficial del mes queda lo de antes: el mayor entre la edición y las decisiones de Sala.
function ssVersion(datos, hasta) {
  const mes = String(hasta || "").slice(0, 7), o = ssOficial(datos, mes, hasta);
  return o ? `o${o.votaciones}.${o.proyectos}.${o.aprobados}` : String(ssMes(datos, mes, hasta).filas.length || "");
}
function conSenadoSala(rw, datos, mesEd, hasta) {
  const meses = new Set([mesEd, ...Object.keys(((datos && datos.oficial) || {}).meses || {})].filter((m) => m && m <= mesEd));
  let algo = false;
  for (const mes of meses) {
    const o = ssOficial(datos, mes, hasta), m = ssMes(datos, mes, hasta);
    if (!o && !m.filas.length) continue;
    algo = true;
    const base = `div.cg-mes[data-mes="${mes}"]`, pan = `${base} div.cg-panel[data-cam="s"]`;
    const val = o ? { votaciones: o.votaciones, proyectos: o.proyectos, aprobados: o.aprobados, rechazados: o.rechazados } : null;
    const mayor = (n) => ({ text(t) { const v = parseInt(t.text, 10); if (!isNaN(v)) t.replace(String(Math.max(v, n))); } });
    let lab = "", vio = false, k = 0;
    const kp = [m.proyectos, m.aprobados, m.rechazados];
    const clave = (l) => /votaci/i.test(l) ? "votaciones" : /proyecto/i.test(l) ? "proyectos" : /aprobad/i.test(l) ? "aprobados" : /rechazad/i.test(l) ? "rechazados" : "";
    let buf = "";
    rw = rw
      .on(`${base} button.vcam[data-cam="s"] span`, val ? { element(e) { e.setInnerContent(String(val.votaciones)); } } : mayor(m.filas.length))
      .on(`${pan} .kpi`, { element() { lab = ""; } })
      .on(`${pan} .kpi .kn`, { text(t) { lab += t.text; } })
      .on(`${pan} .kpi .kv`, val
        ? { element(e) { const c = clave(lab); if (c === "votaciones") vio = true; if (c) e.setInnerContent(String(val[c])); } }
        : { text(t) { const v = parseInt(t.text, 10); if (!isNaN(v) && k < 3 && clave(lab) !== "votaciones") { t.replace(String(Math.max(v, kp[k]))); k++; } } })
      .on(`${pan} .kpis`, { element(e) { if (val) e.onEndTag((end) => { if (!vio) end.before(`<div class="kpi"><span class="kn">Votaciones en Sala</span><span class="kv">${val.votaciones}</span></div>`, { html: true }); }); } })
      .on(`${pan} button.cg-tog span.lt-res`, { element(e) { if (val) e.setInnerContent(`(${ssPlural(val.proyectos, "proyecto", "proyectos")} · ${val.votaciones} votaciones del período)`); } })
      .on(`${pan} > p.sub`, { text(t) {
        if (!val) return;
        buf += t.text;
        if (!t.lastInTextNode) { t.remove(); return; }
        const s2 = buf.replace(/Son \d+ votaciones de \d+ proyectos?/, `Son ${val.votaciones} votaciones de ${ssPlural(val.proyectos, "proyecto", "proyectos")}`)
          .replace(/\d+ proyecto\(s\) se votaron más de una vez/, `${o.repetidos} proyecto(s) se votaron más de una vez`);
        buf = "";
        t.replace(s2, { html: true });
      } })
      .on(`${pan} h4.cg-cam`, { element(e) { e.after(ssBloque(datos, mes, hasta), { html: true }); } });
  }
  return algo ? rw.on("body", { element(e) { e.append(SS_CSS + SS_JS, { html: true }); } }) : rw;
}
