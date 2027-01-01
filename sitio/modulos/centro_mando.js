// ═══ 10-12-2026 · Regla 188 · Centro de mando del Panel de Control ═══════════════════════════════════════════════════════════════════
// Germán aprobó las 6 ideas («Comencemos por los puntos 1, 2, 3, 4, 5 y 6 que sugieres») y pidió además un botón flotante para subir
// «al igual como lo implementamos en el Newsletter» y «un Índice, para buscar los contenidos del Panel». Todo con datos que el sitio ya
// tiene, sin llaves nuevas:
//  1. Semáforo de salud: lee los informes que ya dejan en GitHub la puerta, el Centinela, el Vigía, el guardián de idiomas, la revisión
//     visual, el despliegue y el contador de Exa. Guarda un resumen por día (salud_dias) para ver 30 días de historia.
//  2. Embudo de negocio (7 días contra los 7 anteriores) y la meta del millón.
//  3. CRM de auspiciadores: tablero por etapas, próximo paso y fecha de seguimiento con aviso por correo. Datos de contacto profesionales
//     (Ley 21.719): solo los ve la administración y los «Perdidos» se borran solos a los 12 meses.
//  4. Radar de tendencias: datos/radar-tendencias.json (Google Trends Chile, temas repetidos en los medios, oportunidades) + las
//     preguntas a «Preguntar Noticias» que quedaron sin respuesta (texto limpio, sin números ni correos, se borra a los 30 días).
//  5. Retención por cohortes, anónima: el navegador guarda solo la fecha de su primera visita y manda una vez al día «edad_N».
//  6. Pendientes con fecha, con aviso por correo el día que vencen.
const CM_TABLAS = [
  "CREATE TABLE IF NOT EXISTS salud_dias (fecha TEXT PRIMARY KEY, estado TEXT NOT NULL, rojos INTEGER NOT NULL, amarillos INTEGER NOT NULL, detalle TEXT)",
  "CREATE TABLE IF NOT EXISTS crm (id INTEGER PRIMARY KEY AUTOINCREMENT, creado TEXT NOT NULL, actualizado TEXT NOT NULL, empresa TEXT NOT NULL, contacto TEXT, email TEXT, telefono TEXT, rubro TEXT, plan TEXT, etapa TEXT NOT NULL, proximo TEXT, seguimiento TEXT, notas TEXT, origen TEXT)",
  "CREATE TABLE IF NOT EXISTS pendientes (id INTEGER PRIMARY KEY AUTOINCREMENT, creado TEXT NOT NULL, titulo TEXT NOT NULL, detalle TEXT, vence TEXT, estado TEXT NOT NULL DEFAULT 'abierto', hecho TEXT)",
  "CREATE TABLE IF NOT EXISTS busquedas_sin (fecha TEXT NOT NULL, q TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (fecha, q))",
];
let CM_LISTO = false;
async function cmTablas(env) {
  if (CM_LISTO) return;
  await env.DB.batch(CM_TABLAS.map((t) => env.DB.prepare(t)));
  CM_LISTO = true;
}
const cmFilas = async (env, sql, ...a) => ((await env.DB.prepare(sql).bind(...a).all().catch(() => ({ results: [] }))).results || []);
const cmUno = async (env, sql, ...a) => (await cmFilas(env, sql, ...a))[0] || {};
const CM_N = (x) => Number(x || 0);
const cmPct = (a, b) => (b ? (Math.round((a / b) * 1000) / 10).toString().replace(".", ",") + " %" : "0 %");
const CM_CSS = `<style>
/* Regla 190: en celular nada puede ser más ancho que la pantalla; si lo es, Chrome agranda la página y los botones flotantes quedan fuera de la vista */
html,body{overflow-x:hidden;max-width:100%}
/* 11-12-2026 (regla 201, Germán: «ampliar el espacio» entre columnas de las tablas del Panel) */table.tabla{width:100%;border-collapse:collapse}table.tabla th{text-align:left}table.tabla th,table.tabla td{padding:8px 14px;border-bottom:1px solid var(--linea);vertical-align:top}table.tabla th:first-child,table.tabla td:first-child{padding-left:0;text-align:left}table.tabla th:last-child,table.tabla td:last-child{padding-right:0}table.tabla tr:last-child td{border-bottom:0}table.tabla [style*="text-align:right"]{white-space:nowrap;font-variant-numeric:tabular-nums;padding-left:22px}
.coh-guia{background:var(--card);border:1px solid var(--linea);border-radius:14px;padding:16px 18px;margin:10px 0 16px;line-height:1.55}.coh-guia p{margin:0}.coh-pasos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:14px 0}.coh-pasos div{border:1px solid var(--linea);border-radius:12px;padding:10px 12px}.coh-pasos b{display:block;font-size:17px}.coh-pasos span{font-size:13.5px;color:var(--gris)}.coh-ej{font-size:14px;color:var(--gris)}.coh-tabla td,.coh-tabla th{padding-top:12px;padding-bottom:12px}.coh-tabla td.n,.coh-tabla th.n{min-width:96px}.coh-esp{display:inline-block;white-space:nowrap;font-size:12.5px;color:var(--gris);border:1px dashed var(--linea);border-radius:999px;padding:3px 10px}.ev-tabla td.ev-comp{min-width:170px;white-space:nowrap}.ev-barra{display:inline-block;vertical-align:middle;width:120px;height:10px;border-radius:999px;background:color-mix(in srgb,var(--linea) 70%,transparent);overflow:hidden}.ev-barra i{display:block;height:100%;background:var(--oro);border-radius:999px}.ev-pct{display:inline-block;min-width:44px;text-align:right;font-size:13px;color:var(--gris);font-variant-numeric:tabular-nums}.ev-sin{font-size:12.5px;color:var(--gris)}.ev-tabla td{padding-top:10px;padding-bottom:10px}.ev-tabla th{text-align:left;white-space:nowrap;vertical-align:bottom}.ev-tabla th small{font-weight:400;color:var(--gris)}@media (max-width:640px){.hoja .ev-t .tabla-scroll{overflow:visible;max-height:none}.hoja table.ev-tabla,.ev-tabla tbody{display:block;overflow:visible}.ev-tabla thead{display:none}.ev-tabla tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;padding:12px 0;border-bottom:1px solid var(--linea)}.ev-tabla tr:last-child{border-bottom:0}.ev-tabla td{display:block;border:0!important;padding:6px 8px!important;text-align:left!important;min-width:0!important;white-space:normal}.ev-tabla td.ev-acc{grid-column:1/-1;padding-left:0!important;font-weight:700}.ev-tabla td.ev-comp{grid-column:1/-1}.ev-tabla td[data-et]::before{content:attr(data-et);display:block;font-size:11.5px;color:var(--gris);margin-bottom:2px}.ev-tabla td.n[data-et]{background:color-mix(in srgb,var(--linea) 35%,transparent);border-radius:10px}.ev-tabla .ev-barra{width:calc(100% - 56px)}}.coh-sem{white-space:nowrap}@media (max-width:640px){.coh-pasos{grid-template-columns:1fr}.hoja table.coh-tabla,.coh-tabla tbody{display:block;overflow:visible}.coh-tabla thead{display:none}.coh-tabla tr{display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:12px 0;border-bottom:1px solid var(--linea)}.coh-tabla tr:last-child{border-bottom:0}.coh-tabla td{display:block;border:0!important;padding:8px 10px!important;border-radius:10px;text-align:left!important;min-width:0!important}.coh-tabla td.coh-sem{grid-column:1/-1;padding-left:0!important;font-weight:700}.coh-tabla td.coh-sem small{font-weight:400}.coh-tabla td.coh-sem br{display:none}.coh-tabla td.coh-sem small::before{content:" "}.coh-tabla td[data-et]::before{content:attr(data-et);display:block;font-size:12px;color:var(--gris);margin-bottom:2px}.coh-tabla td[data-et]{border:1px solid var(--linea)!important}}
.hoja .cifras+.tarjeta,.hoja .cifras+div>.tarjeta:first-child{margin-top:18px}/* regla 211: aire entre los cuadros de cifras y la tabla de abajo */.pn-desliza{max-height:290px;overflow-y:auto;overscroll-behavior:contain;padding-right:10px;scrollbar-width:thin;scrollbar-color:var(--oro) transparent}.pn-desliza::-webkit-scrollbar{width:8px}.pn-desliza::-webkit-scrollbar-thumb{background:var(--oro);border-radius:8px}.pn-desliza:focus-visible{outline:2px solid var(--oro);outline-offset:4px}.pn-desliza thead th{position:sticky;top:0;background:var(--card);z-index:1;box-shadow:inset 0 -1px var(--linea)}@media (max-width:820px){.hoja .pn-desliza table{display:table;width:100%}}
@media (max-width:820px){.hoja table{display:block;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}.hoja input,.hoja select,.hoja textarea,.hoja button{max-width:100%;box-sizing:border-box}.cm-fila2>*,.cm-form>*{min-width:0}.hoja pre,.hoja code{white-space:pre-wrap;word-break:break-word}.hoja a{overflow-wrap:anywhere}}
.cm-sem{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin:12px 0}
.cm-luz{display:flex;gap:10px;align-items:flex-start;padding:12px 14px;border:1px solid var(--linea);border-radius:14px;background:var(--card)}
.cm-luz i{flex:0 0 14px;height:14px;border-radius:50%;margin-top:3px;box-shadow:0 0 0 3px rgba(0,0,0,.04)}
.cm-luz b{display:block;font-size:14.5px}.cm-luz small{display:block;color:var(--gris);font-size:12.5px;line-height:1.4}
.cm-v{background:#1E7B4F}.cm-a{background:#C9A14A}.cm-r{background:#B3261E}.cm-g{background:#9AA3AE}
.cm-gran{display:flex;align-items:center;gap:14px;padding:16px 18px;border-radius:16px;border:2px solid var(--linea);background:var(--card);margin:6px 0 4px}
.cm-gran i{flex:0 0 22px;width:22px;height:22px;border-radius:50%}.cm-gran b{font:600 21px/1.2 var(--serif)}
.cm-hist{display:flex;gap:3px;flex-wrap:wrap;margin:8px 0 2px}.cm-hist span{width:14px;height:14px;border-radius:4px}
.cm-emb{display:grid;gap:8px;margin:10px 0}.cm-paso{display:grid;grid-template-columns:minmax(150px,240px) 1fr auto;gap:12px;align-items:center}
.cm-barra{height:26px;border-radius:8px;background:rgba(201,161,74,.16);overflow:hidden}.cm-barra span{display:block;height:100%;background:linear-gradient(90deg,#B8892B,#D9AE52);border-radius:8px;min-width:4px}
.cm-paso small{color:var(--gris)}.cm-perdida{border-left:4px solid #B3261E;padding:8px 12px;background:rgba(179,38,30,.06);border-radius:8px;margin:10px 0}
.cm-meta{height:18px;border-radius:9px;background:rgba(11,31,58,.08);overflow:hidden;margin:8px 0}.cm-meta span{display:block;height:100%;background:#0B1F3A;border-radius:9px;min-width:6px}
.cm-kan{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(230px,1fr);gap:10px;overflow-x:auto;padding-bottom:8px;scroll-snap-type:x proximity}
.cm-col{background:rgba(11,31,58,.04);border-radius:14px;padding:10px;scroll-snap-align:start;min-height:120px}
.cm-col h4{margin:0 0 8px;font-size:14px;display:flex;justify-content:space-between}.cm-col h4 small{color:var(--gris);font-weight:600}
.cm-tar{background:var(--card);border:1px solid var(--linea);border-radius:12px;padding:10px 12px;margin:0 0 8px}
.cm-tar b{display:block}.cm-tar small{display:block;color:var(--gris);font-size:12.5px;line-height:1.45}
.cm-tar .cm-fecha{font-weight:700}.cm-tar .cm-vencida{color:#B3261E}.cm-tar .cm-hoy{color:#8A6D12}
.cm-tar details{margin-top:6px}.cm-tar summary{cursor:pointer;font-size:13px;font-weight:700;color:var(--oro-t,#8A6D12)}
.cm-form{display:grid;gap:8px;margin-top:8px}.cm-form label{display:grid;gap:3px;font-size:12.5px;color:var(--gris)}
.cm-form input,.cm-form select,.cm-form textarea{min-height:40px;padding:6px 10px;border-radius:10px;border:1px solid var(--linea);background:var(--card);color:var(--tinta);font:15px var(--sans);box-sizing:border-box;width:100%}
.cm-form textarea{min-height:64px}.cm-fila2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.cm-tabla td.n,.cm-tabla th.n{text-align:right;font-variant-numeric:tabular-nums}
.cm-pend{list-style:none;padding:0;margin:8px 0}.cm-pend li{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border:1px solid var(--linea);border-radius:12px;background:var(--card);margin:0 0 8px}
.cm-pend li.cm-ok{opacity:.55}.cm-pend li.cm-ok b{text-decoration:line-through}.cm-pend form{margin:0}.cm-pend b{display:block}.cm-pend small{color:var(--gris)}
.cm-chk{width:34px;height:34px;border-radius:10px;border:2px solid #B8892B;background:var(--card);cursor:pointer;font-size:18px;line-height:1;color:#1E7B4F;padding:0}
.cm-sug{margin:8px 0;padding-left:18px}.cm-sug li{margin:4px 0}
@media (max-width:640px){.cm-paso{grid-template-columns:1fr;gap:4px}.cm-fila2{grid-template-columns:1fr}}
</style>`;

// ---------- 13-12-2026 · Regla 273 · Banderas del sitio ----------
// Germán: «toda la programación debe tener "flags" por cada funcionalidad para que informe al Agente cuando algo falle». Cada vez
// que una página o una tarea del sitio falla, se anota una bandera en D1 (nombre de la funcionalidad, detalle, hora). El Semáforo
// muestra las banderas de las últimas 24 horas y el Agente reparador las lee en www.cofrad.es/salud/semaforo.json. Sin datos
// personales: solo la funcionalidad y el mensaje de error (máximo 300 caracteres).
let BANDERAS_LISTA = false;
async function banderaMarcar(env, nombre, detalle) {
  try {
    if (!env || !env.DB) return;
    if (!BANDERAS_LISTA) { await env.DB.prepare("CREATE TABLE IF NOT EXISTS banderas (id INTEGER PRIMARY KEY AUTOINCREMENT, hora TEXT NOT NULL, nombre TEXT NOT NULL, detalle TEXT)").run(); BANDERAS_LISTA = true; }
    await env.DB.prepare("INSERT INTO banderas (hora, nombre, detalle) VALUES (?, ?, ?)").bind(new Date().toISOString(), String(nombre).slice(0, 80), String(detalle || "").replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "[correo]").slice(0, 300)).run();
    await env.DB.prepare("DELETE FROM banderas WHERE hora < ?").bind(new Date(Date.now() - 14 * 86400000).toISOString()).run();
  } catch { /* una bandera nunca rompe la página */ }
}
async function banderasRecientes(env, horas) {
  try {
    if (!env || !env.DB) return null;
    if (!BANDERAS_LISTA) { await env.DB.prepare("CREATE TABLE IF NOT EXISTS banderas (id INTEGER PRIMARY KEY AUTOINCREMENT, hora TEXT NOT NULL, nombre TEXT NOT NULL, detalle TEXT)").run(); BANDERAS_LISTA = true; }
    const r = await env.DB.prepare("SELECT nombre, COUNT(*) AS n, MAX(hora) AS ultima, MAX(detalle) AS detalle FROM banderas WHERE hora >= ? GROUP BY nombre ORDER BY n DESC LIMIT 12")
      .bind(new Date(Date.now() - horas * 3600000).toISOString()).all();
    return (r && r.results) || [];
  } catch { return null; }
}
// ---------- 1. Semáforo de salud ----------
// 27-12-2026 (regla 625): un tropiezo suelto de GitHub al leer un informe pintaba la luz en rojo («No se pudo leer el informe de la
// puerta», 26 y 27-12) y el reparador relanzaba la edición sin motivo. Ahora se reintenta una vez antes de darlo por perdido.
// regla 628: el reintento inmediato (625) no bastaba (Vigía en rojo a las 08:38 UTC del 27-12 con su informe sano). Ahora hay pausa
// entre intentos y, si GitHub sigue sin responder, se usa la última copia buena guardada (48 h). Esa copia no tapa un informe viejo:
// cada luz ya revisa la hora o la fecha del informe y se pone en amarillo o rojo si está atrasado.
const CM_RESPALDO = "https://cache.cofrad.es/cm-ultimo-bueno/";
async function cmJson(ruta, ctx) {
  const clave = new Request(CM_RESPALDO + ruta);
  for (let i = 0; i < 3; i++) {
    try {
      const r = await desdeGitHub(ruta, 300, ctx);
      if (r && r.ok) {
        const t = await r.text(); const j = JSON.parse(t);
        if (Date.now() - Number(r.headers.get("X-Cn-Guardado") || 0) < 15000)   // recién traído de GitHub: se renueva el respaldo
          if (ctx) ctx.waitUntil(caches.default.put(clave, new Response(t, { headers: { "Cache-Control": "public, max-age=172800" } })).catch(() => {}));
        return j;
      }
    } catch { /* reintenta */ }
    if (i < 2) await new Promise((ok) => setTimeout(ok, 300 * (i + 1)));
  }
  try { const c = await caches.default.match(clave); if (c) return await c.json(); } catch { /* sin respaldo */ }
  return null;
}
// regla 706: ¿la única falla del Auditor de voces son pocas frases nuevas mientras la grabación sigue corriendo?
const CM_VOZ_GRABANDO = (avz) => !!avz && !avz.ok && (avz.avisos || []).some((x) => /grabación sigue corriendo/.test(x)) && (avz.fallas || []).length > 0
  && (avz.fallas || []).every((x) => { const m = /^[a-z]{2}: (\d+) frases con la voz del aparato/.exec(x); return !!m && +m[1] <= 5; });
const CM_HORAS = (iso) => { const t = Date.parse(String(iso || "").replace(/([+-]\d\d:\d\d)$/, "$1")); return Number.isFinite(t) ? (Date.now() - t) / 3600000 : Infinity; };
// 12-12-2026 (regla 256, Germán: «deja activa la revisión visual de Cloudflare, porque sirve como una segunda verificación después de
// GitHub»). Cada revisor deja su archivo; aquí se combinan por vista: manda la revisión más reciente que sí miró la vista (una vista
// «sin revisar» por el cupo de Cloudflare nunca tapa lo que GitHub ya revisó), y si cualquiera halló un detalle más nuevo, se muestra.
function cmVisual(g, c, hoy) {
  const A = [g, c].filter((x) => x && x.casos && x.fecha === hoy);
  if (!A.length) return g || c || null;
  const casos = {}, horas = [];
  for (const r of A) {
    horas.push(`${/GitHub/.test(r.motor || "") ? "GitHub" : "Cloudflare"} ${r.hora || ""}`.trim());
    for (const [k, v] of Object.entries(r.casos)) {
      const previo = casos[k];
      const mira = v && (v.ok === true || v.ok === false);
      if (!previo || (mira && (previo._h === undefined || String(r.hora || "") >= previo._h))) casos[k] = mira ? { ...v, _h: String(r.hora || "") } : (previo || v);
    }
  }
  return { fecha: hoy, hora: horas.join(" · "), casos, combinado: true };
}
async function cmSaludDatos(env, ctx) {
  const hoy = fechaChile(), h = horaDeChile(Date.now());
  const [pu, ce, vi, id, avc, de, ex, avg, aud, avz, sem] = await Promise.all(["puerta", "centinela", "salud-sitio", "salud-idiomas", "auditor-visual", "despliegue", "exa-uso", "auditor-visual-gh", "auditor-audios", "auditor-voces", "semaforo"]
    .map((x) => cmJson(`datos/${x}.json`, ctx)));
  const av = cmVisual(avg, avc, hoy);   // regla 256: GitHub (principal) + Cloudflare (segunda verificación), combinados
  const L = [];
  const luz = (nombre, estado, detalle) => L.push({ nombre, estado, detalle });
  if (!pu) luz("Edición de hoy (puerta)", "r", "No se pudo leer el informe de la puerta.");
  // 12-12-2026 00:16 (regla 245, Germán con captura del Panel en amarillo a medianoche: «Reparar urgente!»): entre las 0:00 y las 8:00 la
  // edición del día todavía no existe y eso es lo normal, no un aviso. Si la edición de ayer quedó aprobada, la luz va en verde («en
  // espera»); solo queda en amarillo si la de ayer no se aprobó, y en rojo si a las 8:00 la puerta aún no revisa la de hoy.
  else if (pu.fecha !== hoy) {
    const ayer = new Date(Date.parse(hoy + "T12:00:00Z") - 86400000).toISOString().slice(0, 10);
    if (h >= 8) luz("Edición de hoy (puerta)", "r", `La puerta no revisó la edición de hoy (último informe: ${ddmm(pu.fecha)}).`);
    else if (pu.fecha === ayer && pu.ok) luz("Edición de hoy (puerta)", "v", `En espera: la edición de hoy se genera cerca de las 7:00 y la puerta la revisa apenas llega. La de ayer (${ddmm(ayer)}) quedó aprobada.`);
    else luz("Edición de hoy (puerta)", "a", `Aún no sale la edición de hoy (se revisa antes de las 7:00) y la última revisada (${ddmm(pu.fecha)}) no quedó aprobada.`);
  }
  // 11-12-2026 (regla 199): de madrugada la puerta ya escribe su informe del día con «no hay edición completa de hoy», que es lo normal
  // antes de las 7:00 (la edición aún no se genera). Hasta las 8:00 eso es «en espera», no un error; después sí es rojo.
  else if (h < 8 && (pu.bloquea || []).length && (pu.bloquea || []).every((x) => /no hay edición completa de hoy/i.test(x)) && !(pu.graves || []).length)   // regla 368: con 0 bloqueos ya no es «en espera»
    luz("Edición de hoy (puerta)", "v", "En espera: la edición de hoy se genera cerca de las 7:00 y la puerta la revisa apenas llega.");
  else if ((pu.bloquea || []).length || (pu.graves || []).length) luz("Edición de hoy (puerta)", "r", [...(pu.bloquea || []), ...(pu.graves || [])].slice(0, 2).join(" · "));
  else luz("Edición de hoy (puerta)", "v", `Revisada a las ${String(pu.generado || "").slice(11, 16)}; ${(pu.correcciones || []).length} correcciones automáticas.`);
  // regla 732 (Germán, 31-12-2026: «cita al menos dos fuentes por noticia en cada sección»): cuántas noticias traen dos o más
  // medios y cuántas fuentes sanas tiene el directorio, con la tendencia de los últimos días.
  { const fu = pu && pu.fuentes;
    if (fu && fu.noticias) {
      const hi = fu.historia || [], a = hi[0] || [], dif = hi.length > 1 ? fu.pct - (+a[1] || 0) : 0, dsan = hi.length > 1 ? fu.sanas - (+a[2] || 0) : 0;
      const tend = hi.length > 1 ? ` Desde el ${ddmm(a[0])}: ${dif >= 0 ? "+" : ""}${dif} puntos y ${dsan >= 0 ? "+" : ""}${dsan} fuentes.` : "";
      luz("Fuentes por noticia", fu.pct >= 60 ? "v" : fu.pct >= 30 ? "a" : "r",
        `${fu.con_dos} de ${fu.noticias} noticias (${fu.pct} %) con dos o más medios · ${fu.sanas} fuentes sanas en el directorio.${tend}`);
    } }
  if (!ce) luz("Centinela", "r", "No se pudo leer su informe.");
  else if (ce.fecha !== hoy && h >= 10) luz("Centinela", "r", `No corrió hoy (último: ${ddmm(ce.fecha)}).`);
  else if (CM_N(ce.graves)) luz("Centinela", "r", `${ce.graves} fallas graves: ${String((ce.preguntas || [])[0] || "").slice(0, 140)}`);
  else luz("Centinela", CM_N(ce.avisos) ? "a" : "v", CM_N(ce.avisos) ? `${ce.avisos} avisos menores (sin fallas graves).` : "Sin fallas: datos al día y edición revisada por dentro.");
  if (!vi) luz("Vigía del sitio", "r", "No se pudo leer su informe.");
  else if (CM_HORAS(vi.generado) > 8) luz("Vigía del sitio", "a", `Su último informe tiene ${Math.round(CM_HORAS(vi.generado))} horas.`);
  else if (!vi.ok || CM_N(vi.graves)) luz("Vigía del sitio", "r", `${CM_N(vi.graves)} fallas: ${((vi.revisiones || []).filter((x) => !x.ok).map((x) => x.nombre)[0] || "revisar")}.`);
  else luz("Vigía del sitio", "v", `${(vi.revisiones || []).length} revisiones en verde (portada, edición, socios, mercados…).`);
  if (!id) luz("Idiomas (PT, FR, DE)", "a", "No se pudo leer el informe del guardián de idiomas.");
  else { const cob = Object.entries(id.idiomas || {}).map(([k, v]) => `${k.toUpperCase()} ${String(v.cobertura).replace(".", ",")} %`);
    const bajo = Object.values(id.idiomas || {}).some((v) => Number(v.cobertura) < 99);
    // regla 216: las frases con el traductor local (gratis, calidad menor) se muestran hasta que el Traductor de respaldo las mejora
    const prov = Object.values(id.idiomas || {}).reduce((a, v) => a + CM_N(v.provisionales), 0);
    luz("Idiomas (PT, FR, DE)", bajo ? "r" : CM_HORAS(id.revisado) > 30 || prov ? "a" : "v", cob.join(" · ") + ` (revisado el ${ddmm(String(id.fecha || ""))}).`
      + (prov ? ` ${prov} frases van con el traductor provisional gratis; el Traductor de respaldo las mejora en su próxima vuelta (08:47, 12:47 o 15:47).` : "")); }
  if (av) { const C = Object.entries(av.casos || {}), malos = C.filter(([, v]) => v.ok === false), sinv = C.filter(([, v]) => v.ok !== true && v.ok !== false);   // regla 199: «sin revisar» (límite 429) no es un error
    const nota = sinv.length ? ` · ${sinv.length} sin revisar todavía` : "";
    luz("Revisión visual en 5 idiomas", malos.length || sinv.length > C.length / 2 ? "a" : "v", malos.length ? `${malos.length} vistas con detalles: ${malos.map(([k]) => k).slice(0, 4).join(", ")} (${av.hora || ""})${nota}.` : `${C.length - sinv.length} de ${C.length} vistas bien (${av.hora || ""})${nota}.`); }
  // 13-12-2026 (regla 266): Auditor de voces (voz grabada del lector «Escuchar» en 5 idiomas), con reparación automática
  if (!avz) luz("Auditor de voces", "a", "Todavía no corre: revisa a las 08:10, 10:40, 13:40, 17:40 y 21:40.");
  else if (avz.fecha !== hoy && h >= 10) luz("Auditor de voces", "r", `No revisó las voces de hoy (último informe: ${ddmm(avz.fecha)}).`);
  // regla 706 (30-12-2026, Germán: «Aún se ve un problema serio con semáforo rojo en el Panel... Reparar urgente»): si las únicas fallas son
  // pocas frases nuevas con la voz del aparato (5 o menos por idioma) y la grabación seguía corriendo cuando revisó, no es una falla sino
  // trabajo en curso: amarillo. Si la grabación ya terminó y siguen faltando, vuelve a rojo en la siguiente revisión.
  else if (CM_VOZ_GRABANDO(avz))
    luz("Auditor de voces", "a", `Se están grabando las frases nuevas de hoy (${(avz.fallas || []).map((x) => x.split(":")[0] + ": " + (/: (\d+) frases/.exec(x) || [])[1]).join(" · ")} con la voz del aparato mientras tanto). La próxima revisión lo confirma.`);
  else if (!avz.ok) luz("Auditor de voces", "r", `${(avz.fallas || []).length} ${(avz.fallas || []).length === 1 ? "idioma" : "idiomas"} con la voz incompleta: ${(avz.fallas || []).slice(0, 2).join(" · ")}`);
  else { const g = avz.grabacion || {}, cob = Object.values(g).map((x) => x && x.cobertura).filter((x) => typeof x === "number"), min = cob.length ? Math.round(Math.min.apply(null, cob) * 100) : 0;
    luz("Auditor de voces", (avz.avisos || []).length ? "a" : "v", `Las 5 voces grabadas suenan bien, se entregan por pedazos y cubren al menos ${min} % de lo que el lector dice hoy (${ddmm(avz.fecha)}, ${String(avz.generado || "").slice(11, 16)} UTC)` + ((avz.reparados || []).length ? `; reparó solo: ${avz.reparados.join(", ")}.` : ".") + ((avz.avisos || []).length ? " Aviso: " + avz.avisos[0] : "")); }
  // 12-12-2026 (regla 261): Auditor de audios (resumen en 5 idiomas y Radio Cofradía), con reparación automática
  if (!aud) luz("Auditor de audios", "a", "Todavía no corre: su primera vuelta es a las 08:40, después 11:40, 15:40 y 20:40.");
  else if (aud.fecha !== hoy && h >= 10) luz("Auditor de audios", "r", `No revisó los audios de hoy (último informe: ${ddmm(aud.fecha)}).`);
  else if (!aud.ok) luz("Auditor de audios", "r", `${(aud.fallas || []).length} audios con problemas que no pudo reparar solo: ${(aud.fallas || []).slice(0, 2).join(" · ")}`);
  else { const R = aud.revisados || {}, rep = (aud.reparados || []).length;
    luz("Auditor de audios", "v", `${CM_N(R.resumen)} resúmenes y ${CM_N(R.podcasts)} episodios de Radio Cofradía bien hechos, completos y en línea (${ddmm(aud.fecha)}, ${String(aud.generado || "").slice(11, 16)} UTC)` + (rep ? `; reparó solo ${rep}: ${(aud.reparados || []).slice(0, 3).join(", ")}.` : ".")); }
  // 13-12-2026 (regla 273): banderas que anotó el propio sitio (páginas o tareas que fallaron) en las últimas 24 horas
  const bd = await banderasRecientes(env, 24);
  // regla 370 (15-12-2026 10:32): una falla suelta (1 vez) que no se repitió en la última hora (el reloj corre cada 5 minutos) ya no deja la luz en amarillo todo el día
  // regla 658 (28-12-2026): una falla repetida que ya se corrigió (2 veces en /edicion a las 03:13 y 03:37 UTC, arreglada a las 03:47
  // por la regla 651) dejaba la luz en amarillo 24 h y el Agente la escalaba cada hora. Si no se repite en 3 horas, ya no está activa.
  const bdViva = (bd || []).filter((x) => (CM_N(x.n) > 1 || CM_HORAS(x.ultima) < 1) && CM_HORAS(x.ultima) < 3);
  if (bd && bd.length && !bdViva.length) luz("Banderas del sitio", "v", `Sin fallas que sigan activas. ${bd.map((x) => `«${x.nombre}» falló ${CM_N(x.n) > 1 ? CM_N(x.n) + " veces" : "1 vez"} (la última a las ${String(x.ultima || "").slice(11, 16)} UTC) y no se repitió`).slice(0, 2).join(" · ")}.`);
  else if (bd && bd.length) { const tot = bd.reduce((a, x) => a + CM_N(x.n), 0);
    luz("Banderas del sitio", tot >= 5 || bd.length >= 3 ? "r" : "a", `${tot} fallas en 24 h: ${bd.slice(0, 3).map((x) => `${x.nombre} (${x.n}; ${String(x.detalle || "").slice(0, 60)})`).join(" · ")}`); }
  else if (bd) luz("Banderas del sitio", "v", "Ninguna página ni tarea del sitio falló en las últimas 24 horas.");
  // Banderas de GitHub y el Agente reparador (herramientas/reparador.py, cada 15 minutos)
  // 13-12-2026 (regla 277): consumo diario de la base de datos D1 (lo mide el Agente reparador con la API de Cloudflare)
  const d1 = sem && (sem.luces || []).find((x) => String(x.nombre || "").startsWith("Base de datos del sitio"));
  if (d1 && CM_HORAS(sem.generado) < 3) luz(d1.nombre, d1.estado, d1.detalle);
  if (sem) { const fb = (sem.banderas_github || []);
    luz("Flujos automáticos (GitHub)", fb.length ? "a" : "v", fb.length ? `${fb.length} con su última corrida fallida: ${fb.slice(0, 3).map((x) => x.nombre).join(", ")}. El reparador ya los relanzó.` : "La última corrida de cada flujo terminó bien.");
    const edad = CM_HORAS(sem.generado), esc = (sem.escalar || []).length;
    luz("Agente reparador", edad > 1.5 ? "a" : esc ? "a" : "v", edad > 1.5 ? `Su última vuelta fue hace ${Math.round(edad)} horas (corre cada 15 minutos).`
      : esc ? `Escaló ${esc} ${esc === 1 ? "caso" : "casos"} al Agente de Claude: ${(sem.escalar || []).slice(0, 2).map((x) => x.luz).join(" · ")}.`
      : `Atento: revisó a las ${String(sem.generado || "").slice(11, 16)} UTC; ${(sem.acciones || []).length} reparaciones en esa vuelta.`); }
  else luz("Agente reparador", "a", "Todavía no deja su primer informe (corre cada 15 minutos).");
  if (de) luz("Último despliegue del sitio", de.resultado === "PUBLICADO" ? "v" : "r", `${de.resultado || "Sin dato"} · ${String(de.fecha || "").slice(0, 16).replace("T", " ")} UTC · ${String(de.commit || "").slice(0, 8)}`);
  if (ex) { const usado = Number(ex.gasto || 0) / 6;
    // regla 704 (30-12-2026, Germán: «Favor reparar urgente»): «agotado» (402) no tiene arreglo sin pagar y el pulso sigue sin Exa,
    // así que es aviso (amarillo) con la fecha en que vuelve el saldo gratis, no una falla (rojo). El rojo queda para el gasto que se dispara.
    luz("Cupo gratis de Exa (búsquedas)", ex.agotado ? "a" : usado >= 0.9 ? "r" : usado >= 0.7 ? "a" : "v", `US$ ${Number(ex.gasto || 0).toFixed(2).replace(".", ",")} de US$ 6,00 del mes (${ex.llamadas || 0} búsquedas).`
      // Regla 665: «agotado» es la respuesta 402 de Exa (se acabó el saldo gratis de la cuenta, que también gastan «Tu comuna hoy»,
      // los vuelos de respaldo y el conector de Exa en Claude), no el tope del pulso. El pulso vuelve a intentar solo al empezar el mes.
      + (ex.agotado ? ` Exa avisó que se acabó el saldo gratis de la cuenta (lo comparten el pulso, «Tu comuna hoy», los vuelos y el conector de Exa en Claude). El pulso sigue sin Exa: no hay nada roto ni nada que pagar. El saldo gratis vuelve solo el 1 de ${["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"][(Number(String(ex.mes || "").slice(5, 7)) || 0) % 12]}.` : "")); }
  try {   // regla 190: lo que vio el propio Panel en tu última visita (botón «Subir» e Índice)
    const r = await env.DB.prepare("SELECT valor FROM config WHERE clave = 'panel_diag'").first();
    const g = r && r.valor ? JSON.parse(r.valor) : null, cel = (g && /Android|iPhone|iPad/i.test(g.ua)) ? "celular" : "computador";
    if (!g) luz("Botones del Panel (Subir e Índice)", "a", "Aún sin revisar: se revisan solos la próxima vez que abras el Panel.");
    else luz("Botones del Panel (Subir e Índice)", g.ok ? "v" : "r", g.ok ? `Visibles en tu última visita (${cel}, pantalla ${g.w}×${g.h}, ${String(g.t).slice(11, 16)} UTC).` : `No se veían en tu última visita (${cel}): ${g.d.join(" · ")}`);
  } catch { /* nada */ }
  // Regla 565 (24-12-2026 17:31, Germán aprobó el «Motor de Audiencia Diario»): luz «Crecimiento de lectores». Mide con el contador propio
  // (sin cookies ni datos personales) a los lectores de Chile y de todos los países, los inscritos nuevos y si el video del día salió en
  // cada red. Amarillo si una red falló (se relanza la publicación), si los lectores de Chile bajan más de 15 % frente a la semana
  // anterior o si pasa una semana sin inscritos (estas dos las revisa el Agente de Claude una vez al día, no cada hora).
  try { const cr = await cmCrecimiento(env, ctx, hoy); if (cr) { luz("Crecimiento de lectores", cr.estado, cr.detalle); if (cr.diaria) L[L.length - 1].una_vez_al_dia = true; } } catch { /* nada */ }
  // 20-12-2026 14:29 (Germán: «esa alerta sea simplemente un aviso de algo que ocurrió, pero que se está corrigiendo de manera inmediata»):
  // cada luz en amarillo o rojo dice si el Agente reparador ya lanzó su reparación, y desde qué hora (Chile).
  const repa = (sem && CM_HORAS(sem.generado) < 1) ? (sem.reparando || []) : [];
  L.forEach((x) => {
    if (x.estado !== "r" && x.estado !== "a") return;
    const r = repa.find((y) => String(x.nombre).startsWith(String(y.luz).slice(0, 30)) || String(y.luz).startsWith(String(x.nombre).slice(0, 30)));
    const hhmm = (iso) => { try { return new Intl.DateTimeFormat("es-CL", { timeZone: "America/Santiago", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date(iso)); } catch { return ""; } };
    // regla 743 (01-01-2027, Germán: «Hay 2 errores en el Panel»): «Fuentes por noticia» es una meta que se mide, no una falla que
    // se arregle relanzando un flujo; decir que «el Agente reparador la toma cada 15 minutos» la hacía ver como un error.
    const meta = String(x.nombre).startsWith("Fuentes por noticia");
    x.detalle += meta ? " · 📈 Meta en curso (verde desde 60 %): sube con el buscador diario de fuentes y la búsqueda de un segundo medio en cada edición."
      : r ? ` · 🔧 En reparación automática desde las ${hhmm(r.desde)}; si sigue así, el Agente de Claude busca la causa y la corrige.`
      : " · 🔧 El Agente reparador la toma en su próxima vuelta (cada 15 minutos).";
    x.reparando = !!r;
  });
  const rojos = L.filter((x) => x.estado === "r").length, amar = L.filter((x) => x.estado === "a").length;
  const estado = rojos ? "r" : amar ? "a" : "v";
  if (env.DB) await env.DB.prepare("INSERT INTO salud_dias (fecha, estado, rojos, amarillos, detalle) VALUES (?, ?, ?, ?, ?) ON CONFLICT(fecha) DO UPDATE SET estado = excluded.estado, rojos = excluded.rojos, amarillos = excluded.amarillos, detalle = excluded.detalle")
    .bind(hoy, estado, rojos, amar, cmDetalleDia(L)).run().catch(() => null);
  return { L, estado, rojos, amar, hoy };
}
// Regla 565: los números de la luz «Crecimiento de lectores». Semana = los 7 días cerrados anteriores a hoy.
const CR_REDES = { youtube: "YouTube", bluesky: "Bluesky", telegram: "Telegram" };
function crecimientoLuz(V, ins, ori, redes, hoy, llegadas = []) {
  const d = (n) => masDias(hoy, n), prom = (a, b, k) => { const x = V.filter((v) => v.fecha >= d(a) && v.fecha <= d(b)); return x.length ? x.reduce((s, v) => s + CM_N(v[k]), 0) / 7 : 0; };
  const cl = prom(-7, -1, "cl"), clAntes = prom(-14, -8, "cl"), todos = prom(-7, -1, "u");
  const caida = clAntes >= 10 ? Math.round(100 * (cl - clAntes) / clAntes) : 0;
  const R = (redes && redes.fecha === hoy && redes.redes) || {};
  const malas = Object.entries(R).filter(([, v]) => v && v.ok === false).map(([k]) => CR_REDES[k] || k);
  const listas = Object.keys(CR_REDES).map((k) => `${CR_REDES[k]} ${!R[k] ? (redes && redes.sin && redes.sin.includes(k) ? "sin cuenta" : "pendiente") : R[k].ok ? "✓" : "falló"}`);
  const origen = ori.length ? " (" + ori.map((o) => `${o.o} ${o.n}`).join(", ") + ")" : "";
  const lleg = llegadas.filter((x) => CM_N(x.n) > 0).map((x) => `${String(x.nombre).slice(3)} ${CM_N(x.n)}`);
  const detalle = `Lectores de Chile: ${Math.round(cl)} al día esta semana (la anterior ${Math.round(clAntes)}${caida ? `, ${caida > 0 ? "+" : ""}${caida} %` : ""}) · todos los países: ${Math.round(todos)} al día · ${ins} ${ins === 1 ? "inscrito nuevo" : "inscritos nuevos"} en 7 días${origen}${lleg.length ? ` · entraron al diario desde: ${lleg.join(", ")}` : ""} · video en redes: ${listas.join(", ")}.`;
  if (malas.length) return { estado: "a", detalle: `${malas.join(" y ")} no publicó el video de hoy: se vuelve a intentar. ` + detalle, diaria: false };
  // Regla 593 (25-12-2026, Germán: «Revisar y corregir» con la luz en amarillo): la baja no se arregla relanzando flujos; lo que más
  // la mueve y está detenido es que las redes no tienen cuenta. Se dice primero y con el paso exacto, para que no parezca una falla técnica.
  const sinCta = Object.keys(CR_REDES).filter((k) => !R[k] && redes && redes.sin && redes.sin.includes(k)).map((k) => CR_REDES[k]);
  const paso = sinCta.length ? `Falta tu paso: crear la cuenta de ${sinCta.join(", ").replace(/, ([^,]*)$/, " y $1")} y guardar su clave en GitHub (Settings → Secrets and variables → Actions). ` : "";
  if (caida <= -15) return { estado: "a", detalle: paso + `Bajaron ${-caida} % los lectores de Chile. ` + detalle, diaria: true };
  if (!ins) return { estado: "a", detalle: paso + "Una semana sin inscritos nuevos. " + detalle, diaria: true };
  return { estado: "v", detalle, diaria: false };
}
// Regla 576 (25-12-2026): estas 4 consultas solo miran días cerrados (fecha < hoy), así que cambian una vez al día; corrían en cada vuelta
// del Semáforo (reparador cada 15 min + cada visita al Panel) y la de visitas leía ~670 mil filas al día del cupo de D1. Ahora se guardan
// en la caché del borde, una por día (se rehacen como mucho cada 6 h). redes-estado.json se sigue leyendo fresco.
async function cmCrecimiento(env, ctx, hoy) {
  if (!env.DB) return null;
  const clave = new Request("https://cache.cofrad.es/panel/crecimiento-v1/" + hoy);
  const g = await caches.default.match(clave).catch(() => null);
  let C = g ? await g.json().catch(() => null) : null;
  // Regla 579 (25-12-2026): la caché del borde es de cada centro de datos; el Semáforo lo piden el Panel, el reparador (GitHub) y la
  // Revisión visual desde lugares distintos, así que las consultas pesadas seguían corriendo ~15 veces por hora. Ahora el resultado del
  // día queda también en la tabla config (1 fila leída en vez de ~4.400): se calcula una sola vez al día para todo el sitio.
  if (!C) { try { const f = await env.DB.prepare("SELECT valor FROM config WHERE clave = ?").bind("crecimiento:" + hoy).first(); if (f && f.valor) C = JSON.parse(f.valor); } catch { C = null; } }
  const nuevo = !C;
  const [V, I, O, redes, L] = C ? [C.V, C.I, C.O, await cmJson("datos/redes-estado.json", ctx), C.L] : await Promise.all([
    cmFilas(env, "SELECT fecha, COUNT(DISTINCT visitante) AS u, COUNT(DISTINCT CASE WHEN pais = 'CL' THEN visitante END) AS cl FROM visitas WHERE fecha >= ? AND fecha < ? GROUP BY fecha", masDias(hoy, -14), hoy),
    cmFilas(env, "SELECT COUNT(*) AS n FROM lectores WHERE confirmado >= ? AND confirmado < ?", masDias(hoy, -7), hoy),
    cmFilas(env, "SELECT COALESCE(origen, 'sin origen') AS o, COUNT(*) AS n FROM lectores WHERE confirmado >= ? AND confirmado < ? GROUP BY o ORDER BY n DESC LIMIT 4", masDias(hoy, -7), hoy),
    cmJson("datos/redes-estado.json", ctx),
    cmFilas(env, "SELECT nombre, SUM(n) AS n FROM eventos WHERE fecha >= ? AND fecha < ? AND nombre LIKE 'ir\\_%' ESCAPE '\\' GROUP BY nombre ORDER BY n DESC LIMIT 6", masDias(hoy, -7), hoy)]);
  if (V.length && ctx && ctx.waitUntil) {
    const cuerpo = JSON.stringify({ V, I, O, L });
    if (!g) ctx.waitUntil(caches.default.put(clave, new Response(cuerpo, { headers: { "Cache-Control": "public, max-age=21600" } })).catch(() => null));
    if (nuevo) ctx.waitUntil(env.DB.prepare("INSERT INTO config (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor").bind("crecimiento:" + hoy, cuerpo).run()
      .then(() => env.DB.prepare("DELETE FROM config WHERE clave LIKE 'crecimiento:%' AND clave < ?").bind("crecimiento:" + masDias(hoy, -3)).run()).catch(() => null));
  }
  return crecimientoLuz(V, CM_N((I[0] || {}).n), O, redes, hoy, L);
}
// 13-12-2026 (regla 273): el mismo Semáforo del Panel, en JSON, para el Agente reparador (sin datos personales).
async function semaforoJson(env, ctx) {
  const S = await cmSaludDatos(env, ctx);
  // «Agente reparador» y «Flujos automáticos» los arma el propio reparador: no se los devuelve a él (evita que se persiga la cola)
  const L = S.L.filter((x) => !/^(Agente reparador|Flujos automáticos)/.test(x.nombre));
  return new Response(JSON.stringify({ hoy: S.hoy, estado: S.estado, L, generado: new Date().toISOString() }),
    { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
}
// Regla 578 (25-12-2026): el detalle del día se cortaba con .slice(0, 1500) DESPUÉS de JSON.stringify, y con la luz nueva «Crecimiento de
// lectores» (regla 565) el texto pasó de 1.500 caracteres: quedó un JSON roto a medias, JSON.parse falló al abrir el Panel y la sección
// Semáforo entera salía «No se pudo leer esta sección». Ahora se recorta cada aviso (280) y se quitan avisos enteros hasta caber, así el
// JSON guardado siempre es válido; y al leer la historia, un detalle dañado ya no tumba la sección.
function cmDetalleDia(L) {
  const a = L.filter((x) => x.estado !== "v").map((x) => (x.nombre + ": " + x.detalle).slice(0, 280));
  let j = JSON.stringify(a);
  while (j.length > 1500 && a.length) { a.pop(); j = JSON.stringify(a.length ? a.concat(["(y más avisos)"]) : []); }
  return j;
}
function cmDetalleLeer(d) {
  try { const a = JSON.parse(d || "[]"); return Array.isArray(a) ? a.map(String) : []; } catch { return [String(d || "").slice(0, 300)]; }
}
async function cmSalud(env, ctx) {
  const S = await cmSaludDatos(env, ctx);
  const hist = await cmFilas(env, "SELECT fecha, estado, detalle FROM salud_dias WHERE fecha >= ? ORDER BY fecha", masDias(S.hoy, -29));
  const color = { v: "cm-v", a: "cm-a", r: "cm-r" }, txt = { v: "Todo en orden", a: "Funciona, con avisos menores", r: "Hay algo que corregir" };
  const histHtml = hist.map((x) => `<span class="${color[x.estado] || "cm-g"}" title="${ddmm(x.fecha)}: ${esc(txt[x.estado] || "")}${x.detalle && x.detalle !== "[]" ? " · " + esc(cmDetalleLeer(x.detalle).join(" | ").slice(0, 300)) : ""}"></span>`).join("");
  return `<section id="salud"><h3>Semáforo: ¿está todo bien hoy?</h3>
<div class="cm-gran"><i class="${color[S.estado]}"></i><div><b>${txt[S.estado]}</b><br><small class="sub">${S.rojos} en rojo · ${S.amar} en amarillo · ${S.L.length - S.rojos - S.amar} en verde. Revisado a las ${new Date().toLocaleTimeString("es-CL", { timeZone: "America/Santiago", hour: "2-digit", minute: "2-digit", hour12: false })}; se renueva solo al volver al Panel.</small></div></div>
<div class="cm-sem">${S.L.map((x) => `<div class="cm-luz"><i class="${color[x.estado]}"></i><div><b>${esc(x.nombre)}</b><small>${esc(x.detalle)}</small></div></div>`).join("")}</div>
<script>(function(){var t0=Date.now(),escrito=false;document.addEventListener("input",function(){escrito=true},true);function vieja(){return !escrito&&Date.now()-t0>120000}addEventListener("pageshow",function(e){if(e.persisted&&!escrito)location.reload()});document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible"&&vieja())location.reload()})})()</script>
<p class="sub" style="margin:12px 0 0">Últimos 30 días (pasa el cursor o toca un cuadro para ver el detalle):</p><div class="cm-hist" aria-label="Historia de 30 días">${histHtml || '<small class="sub">La historia empieza hoy.</small>'}</div></section>`;
}


// ---------- Autocontrol de los botones del Panel (regla 190) ----------
async function panelDiag(req, env) {
  if (!(await esAdmin(req, env)) || !ORIGEN_OK(req)) return new Response(null, { status: 403 });
  try {
    const j = JSON.parse((await leerCuerpo(req, 4000)) || "{}");
    const v = { t: new Date().toISOString(), ok: !!j.ok, d: (Array.isArray(j.d) ? j.d : []).map((x) => String(x).slice(0, 200)).slice(0, 6), w: Number(j.w) || 0, h: Number(j.h) || 0, ua: String(j.ua || "").slice(0, 140) };
    await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('panel_diag', ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor").bind(JSON.stringify(v)).run();
  } catch { /* nada */ }
  return new Response(null, { status: 204 });
}

// ---------- 2. Embudo ----------
// Regla 506 (22-12-2026, Reparador): «personas distintas de cada día» sumadas se parte en días cerrados + hoy. Los días cerrados ya no
// cambian, así que la caché del Panel los guarda 24 horas (panelSoloPasado); solo el día de hoy se vuelve a leer, por el índice. Antes el
// total histórico recorría TODA la tabla visitas en cada carga del Panel: el 21-12 fueron 373.645 filas leídas en 64 cargas.
async function cmVisDias(env, desde, hasta) {
  const hoy = fechaChile(), ayer = masDias(hoy, -1), fin = hasta < hoy ? hasta : ayer, partes = [];
  if (!desde) partes.push(cmUno(env, "SELECT COALESCE(SUM(u),0) n FROM (SELECT fecha, COUNT(DISTINCT visitante) u FROM visitas WHERE fecha <= ? GROUP BY fecha)", fin));
  else if (desde <= fin) partes.push(cmUno(env, "SELECT COALESCE(SUM(u),0) n FROM (SELECT fecha, COUNT(DISTINCT visitante) u FROM visitas WHERE fecha BETWEEN ? AND ? GROUP BY fecha)", desde, fin));
  if (hasta >= hoy && (!desde || desde <= hoy)) partes.push(cmUno(env, "SELECT COUNT(DISTINCT visitante) n FROM visitas WHERE fecha = ?", hoy));
  return { n: (await Promise.all(partes)).reduce((a, x) => a + CM_N(x.n), 0) };
}
async function cmEmbudo(env) {
  const hoy = fechaChile(), d1 = masDias(hoy, -6), a0 = masDias(hoy, -13), a1 = masDias(hoy, -7);
  const iso = (f) => f + "T00:00:00";
  const tramo = async (desde, hasta) => {
    const [vis, vue, cor, app, ale, soc, aus] = await Promise.all([
      cmVisDias(env, desde, hasta),   // regla 506
      cmUno(env, "SELECT COALESCE(SUM(n),0) n FROM eventos WHERE fecha BETWEEN ? AND ? AND nombre IN ('vuelta_1d','vuelta_2a7d','vuelta_8a30d','vuelta_mas30d')", desde, hasta),
      cmUno(env, "SELECT COUNT(*) n FROM lectores WHERE confirmado IS NOT NULL AND substr(confirmado,1,10) BETWEEN ? AND ?", desde, hasta),
      cmUno(env, "SELECT COALESCE(SUM(n),0) n FROM instalaciones WHERE evento = 'instalada' AND fecha BETWEEN ? AND ?", desde, hasta),
      cmUno(env, "SELECT COUNT(*) n FROM push_subs WHERE substr(creado,1,10) BETWEEN ? AND ?", desde, hasta),
      cmUno(env, "SELECT COUNT(*) n FROM usuarios WHERE estado IN ('activo','prueba') AND substr(creado,1,10) BETWEEN ? AND ?", desde, hasta),
      cmUno(env, "SELECT COUNT(*) n FROM contratos WHERE desde BETWEEN ? AND ?", desde, hasta)]);
    return [vis, vue, cor, app, ale, soc, aus].map((x) => CM_N(x.n));
  };
  const [ahora, antes, tot] = await Promise.all([tramo(d1, hoy), tramo(a0, a1), Promise.all([
    cmVisDias(env, "", hoy),   // regla 506
    cmUno(env, "SELECT MIN(fecha) f FROM visitas"),
    cmVisDias(env, masDias(hoy, -29), hoy),   // regla 506
    cmUno(env, "SELECT COUNT(*) n FROM lectores WHERE confirmado IS NOT NULL"), cmUno(env, "SELECT COUNT(*) n FROM push_subs"),
    cmUno(env, "SELECT COUNT(*) n FROM usuarios WHERE estado IN ('activo','prueba')"),
    cmUno(env, "SELECT COUNT(DISTINCT anunciante_id) n FROM contratos WHERE hasta >= ?", hoy)])]);
  const pasos = ["Personas que entraron (suma diaria)", "Lectores que volvieron", "Dejaron su correo (confirmado)", "Instalaron la app", "Activaron alertas al celular", "Nuevos socios del Dashboard", "Nuevos contratos de auspicio"];
  const base = ahora[0] || 1;
  const filas = pasos.map((p, i) => {
    const v = ahora[i], a = antes[i], dif = a ? Math.round(((v - a) / a) * 100) : null;
    const flecha = dif === null ? (v ? "nuevo" : "sin cambio") : dif === 0 ? "igual" : (dif > 0 ? "▲ " : "▼ ") + Math.abs(dif) + " %";
    return `<div class="cm-paso"><div><b>${esc(p)}</b><br><small>${i ? cmPct(v, base) + " de quienes entraron" : "base del embudo"}</small></div>
<div class="cm-barra" aria-hidden="true"><span style="width:${Math.max(0.6, Math.min(100, (v / base) * 100)).toFixed(1)}%"></span></div><div style="text-align:right"><b>${num(v, 0)}</b><br><small>${esc(flecha)} vs 7 días antes</small></div></div>`;
  }).join("");
  let peor = null;   // el paso de fidelización más débil, medido contra las personas que entraron (los pasos no van en fila: son caminos paralelos)
  for (let i = 1; i < 5; i++) { const r = ahora[i] / base; if (ahora[0] && (!peor || r < peor.r)) peor = { i, r }; }
  const [acum, ini, mes, corT, aleT, socT, ausT] = tot.map((x) => x.n !== undefined ? CM_N(x.n) : x.f);
  const META = 1000000, prom = mes / 30, faltan = Math.max(0, META - acum), dias = prom > 0 ? Math.ceil(faltan / prom) : null;
  const llegada = dias !== null ? masDias(hoy, dias) : null;
  return `<section id="embudo"><h3>Embudo: de la visita al negocio (últimos 7 días)</h3>
<p class="sub">Cada barra se compara con las personas que entraron. Las cifras salen de la medición anónima del sitio, la lista de correo propia, la app, las alertas, los socios y los contratos. A la derecha, la comparación con los 7 días anteriores.</p>
<div class="cm-emb">${filas}</div>
${peor ? `<p class="cm-perdida"><b>El paso más débil:</b> «${esc(pasos[peor.i])}», solo el ${cmPct(ahora[peor.i], base)} de quienes entraron. Ahí conviene trabajar primero.</p>` : ""}
<div class="dos d2"><div class="tarjeta"><h4 class="kicker">Meta: 1 millón de visitantes</h4><div class="cm-meta" role="img" aria-label="${cmPct(acum, META)} de la meta"><span style="width:${Math.max(0.4, Math.min(100, (acum / META) * 100)).toFixed(2)}%"></span></div>
<p class="sub" style="margin:0"><b>${num(acum, 0)}</b> visitantes acumulados (personas distintas de cada día${ini ? `, desde el ${ddmm(ini)}` : ""}) · ${cmPct(acum, META)} de la meta.<br>${dias !== null ? `Al ritmo de los últimos 30 días (${num(Math.round(prom), 0)} al día) se llega cerca del <b>${ddmm(llegada)}</b>.` : "Aún sin ritmo medido."}</p></div>
<div class="tarjeta"><h4 class="kicker">Lo acumulado hoy</h4><table class="tabla cm-tabla"><tr><td>Correos confirmados</td><td class="n">${num(corT, 0)}</td></tr><tr><td>Celulares con alertas</td><td class="n">${num(aleT, 0)}</td></tr>
<tr><td>Socios del Dashboard (activos o en prueba)</td><td class="n">${num(socT, 0)}</td></tr><tr><td>Auspiciadores con contrato vigente</td><td class="n">${num(ausT, 0)}</td></tr></table></div></div></section>`;
}


// ---------- Kit y Mercado Pago en vivo (regla 188) ----------
// Con las llaves que el sitio ya tiene (KIT_API_KEY, versión 4 de Kit, y MP_ACCESS_TOKEN de producción). Solo totales y los últimos
// pagos con fecha, monto, estado y plan: ni nombres ni correos de quienes pagan. Se guarda 10 minutos para no gastar cupo.
async function cmKitMpDatos(env, ctx) {
  const clave = new Request("https://cache.cofrad.es/panel/kitmp-v1");
  const g = await caches.default.match(clave).catch(() => null);
  if (g) return g.json();
  const out = { kit: null, mp: null, hora: new Date().toISOString() };
  if (env.KIT_API_KEY) {
    try {
      const hoy = fechaChile(), [tot, cre, ema] = await Promise.all([kitPedir(env, "GET", "/subscribers?status=active&include_total_count=true&per_page=1"),
        kitPedir(env, "GET", `/account/growth_stats?starting=${masDias(hoy, -29)}&ending=${hoy}`), kitPedir(env, "GET", "/account/email_stats").catch(() => null)]);
      const st = (cre && cre.stats) || {}, em = (ema && ema.stats) || {};
      out.kit = { activos: CM_N(tot && tot.pagination && tot.pagination.total_count), nuevos: CM_N(st.new_subscribers), bajas: CM_N(st.cancellations), neto: CM_N(st.net_new_subscribers),
        enviados: CM_N(em.sent), abiertos: CM_N(em.opened), clics: CM_N(em.clicked) };
    } catch (e) { out.kit = { error: String(e && e.message || e).slice(0, 80) }; }
  }
  if (env.MP_ACCESS_TOKEN) {
    try {
      const [pg, su] = await Promise.all([mpPedir(env, "GET", "/v1/payments/search?sort=date_created&criteria=desc&range=date_created&begin_date=NOW-30DAYS&end_date=NOW&limit=100"),
        mpPedir(env, "GET", "/preapproval/search?status=authorized&limit=1")]);
      if (!pg.ok) throw new Error("pagos HTTP " + pg.status);
      const res = (pg.j && pg.j.results) || [], aprob = res.filter((x) => x.status === "approved");
      out.mp = { total: CM_N(pg.j && pg.j.paging && pg.j.paging.total), aprobados: aprob.length, monto: aprob.reduce((a, x) => a + CM_N(x.transaction_amount), 0),
        rechazados: res.filter((x) => x.status === "rejected").length, pendientes: res.filter((x) => ["pending", "in_process"].includes(x.status)).length,
        suscripciones: su.ok ? CM_N(su.j && su.j.paging && su.j.paging.total) : null,
        ultimos: res.slice(0, 8).map((x) => ({ f: String(x.date_created || "").slice(0, 16), m: CM_N(x.transaction_amount), mon: x.currency_id || "CLP", e: x.status || "", d: String(x.description || "").slice(0, 60), t: x.payment_type_id || "" })) };
    } catch (e) { out.mp = { error: String(e && e.message || e).slice(0, 80) }; }
  }
  if (ctx && ctx.waitUntil) ctx.waitUntil(caches.default.put(clave, new Response(JSON.stringify(out), { headers: { "Cache-Control": "public, max-age=600" } })));
  return out;
}
async function cmKitMp(env, ctx) {
  const X = await cmKitMpDatos(env, ctx), k = X.kit, m = X.mp;
  const est = { approved: "Aprobado", rejected: "Rechazado", pending: "Pendiente", in_process: "En revisión", refunded: "Devuelto", cancelled: "Anulado", charged_back: "Contracargo" };
  const clp = (v) => "$" + num(Math.round(v), 0);
  const kitHtml = !k ? '<p class="sub">Falta la llave de Kit (KIT_API_KEY).</p>' : k.error ? `<p class="aviso">Kit no respondió (${esc(k.error)}). Revisa que la llave siga vigente.</p>`
    : `<div class="cifras k5"><div class="cifra"><small>Suscriptores activos en Kit</small><b>${num(k.activos, 0)}</b></div><div class="cifra"><small>Nuevos en 30 días</small><b>${num(k.nuevos, 0)}</b></div>
<div class="cifra"><small>Bajas en 30 días</small><b>${num(k.bajas, 0)}</b><br><small>${k.activos ? cmPct(k.bajas, k.activos) + " de la lista" : ""}</small></div>
<div class="cifra"><small>Apertura de correos (90 días)</small><b>${k.enviados ? cmPct(k.abiertos, k.enviados) : "sin envíos"}</b><br><small>${k.enviados ? `clics ${cmPct(k.clics, k.enviados)} · ${num(k.enviados, 0)} enviados` : ""}</small></div></div>`;
  const mpHtml = !m ? '<p class="sub">Falta la llave de Mercado Pago (MP_ACCESS_TOKEN).</p>' : m.error ? `<p class="aviso">Mercado Pago no respondió (${esc(m.error)}). Revisa que la llave siga vigente.</p>`
    : `<div class="cifras k5"><div class="cifra"><small>Pagos aprobados (30 días)</small><b>${num(m.aprobados, 0)}</b><br><small>${clp(m.monto)} cobrados</small></div>
<div class="cifra"><small>Rechazados / pendientes</small><b>${num(m.rechazados, 0)} / ${num(m.pendientes, 0)}</b></div><div class="cifra"><small>Suscripciones activas</small><b>${m.suscripciones === null ? "sin dato" : num(m.suscripciones, 0)}</b><br><small>cobro automático vigente</small></div></div>
${m.ultimos.length ? `<div class="tarjeta"><h4 class="kicker">Últimos pagos (sin datos de quien paga)</h4><table class="tabla cm-tabla"><tr><th>Fecha</th><th>Detalle</th><th>Estado</th><th class="n">Monto</th></tr>
${m.ultimos.map((x) => `<tr><td>${esc(x.f.slice(8, 10) + "-" + x.f.slice(5, 7) + " " + x.f.slice(11, 16))}</td><td>${esc(x.d || x.t)}</td><td>${esc(est[x.e] || x.e)}</td><td class="n">${x.mon === "CLP" ? clp(x.m) : esc(x.mon + " " + x.m)}</td></tr>`).join("")}</table></div>` : '<p class="sub">Sin pagos en los últimos 30 días.</p>'}`;
  return `<section id="kitmp"><h3>Kit y Mercado Pago, en vivo</h3>
<p class="sub">Datos leídos directo de Kit (lista de correo) y de Mercado Pago (cobros), con las llaves que el sitio ya tiene. Se renuevan cada 10 minutos (última lectura: ${esc(String(X.hora).slice(11, 16))} UTC). Por privacidad, aquí no se muestran nombres ni correos.</p>
<h4 class="kicker" style="margin-top:14px">Kit · correo</h4>${kitHtml}<h4 class="kicker" style="margin-top:14px">Mercado Pago · cobros</h4>${mpHtml}</section>`;
}

// ---------- 3. CRM de auspiciadores ----------
const CRM_ETAPAS = [["prospecto", "Prospecto"], ["conversacion", "En conversación"], ["propuesta", "Propuesta enviada"], ["contrato", "Contrato firmado"], ["renovacion", "Renovación"], ["perdido", "Perdido"]];
let CRM_PLANES = [["principal", "Principal · UF 25"], ["seccion", "Sección · UF 7"], ["carrusel", "Carrusel · UF 3"], ["", "Sin definir"]];   // regla 195
let CRM_UF = { principal: 25, seccion: 7, carrusel: 3 };
function crmPrecios(A) {   // regla 189: los planes del CRM usan los precios vigentes del Panel
  CRM_UF = Object.fromEntries(A.niveles.map((n) => [n.id, n.uf]));
  const corto = { principal: "Principal", seccion: "Sección", carrusel: "Carrusel" };
  CRM_PLANES = [...A.niveles.map((n) => [n.id, `${corto[n.id] || n.nombre} · UF ${ufTxt(n.uf)}${n.uf6 ? ` (6 meses: UF ${ufTxt(n.uf6)})` : ""}${n.meses > 1 ? ` · ${n.meses} meses` : ""}`]), ["", "Sin definir"]];
}
function crmForm(x, accion) {
  const v = (k) => esc(x[k] || ""), sel = (k, lista) => lista.map(([a, b]) => `<option value="${a}"${(x[k] || "") === a ? " selected" : ""}>${esc(b)}</option>`).join("");
  return `<form class="cm-form" method="post" action="/panel/crm"><input type="hidden" name="accion" value="${accion}">${x.id ? `<input type="hidden" name="id" value="${x.id}">` : ""}
<label>Empresa *<input name="empresa" required maxlength="80" value="${v("empresa")}"></label>
<div class="cm-fila2"><label>Contacto<input name="contacto" maxlength="80" value="${v("contacto")}"></label><label>Rubro<input name="rubro" maxlength="60" value="${v("rubro")}"></label></div>
<div class="cm-fila2"><label>Correo<input name="email" type="email" maxlength="120" value="${v("email")}"></label><label>Teléfono<input name="telefono" maxlength="30" value="${v("telefono")}"></label></div>
<div class="cm-fila2"><label>Etapa<select name="etapa">${sel("etapa", CRM_ETAPAS)}</select></label><label>Plan<select name="plan">${sel("plan", CRM_PLANES)}</select></label></div>
<div class="cm-fila2"><label>Próximo paso<input name="proximo" maxlength="140" value="${v("proximo")}" placeholder="Ej.: enviar propuesta"></label><label>Fecha de seguimiento<input name="seguimiento" type="date" value="${v("seguimiento")}"></label></div>
<label>Notas<textarea name="notas" maxlength="1500">${v("notas")}</textarea></label>
<button class="btn oro chico" type="submit">${accion === "nuevo" ? "Agregar al CRM" : "Guardar cambios"}</button></form>`;
}
async function cmCrm(env, u) {
  crmPrecios(await preciosAuspicio(env));
  await env.DB.prepare("DELETE FROM crm WHERE etapa = 'perdido' AND actualizado < ?").bind(new Date(Date.now() - 365 * 86400000).toISOString()).run().catch(() => null);
  const filas = await cmFilas(env, "SELECT * FROM crm ORDER BY CASE WHEN seguimiento IS NULL OR seguimiento = '' THEN 1 ELSE 0 END, seguimiento, actualizado DESC LIMIT 300");
  const hoy = fechaChile(), msg = { ok: "Guardado.", borrado: "Borrado.", falta: "Falta el nombre de la empresa.", error: "No se pudo guardar; intenta de nuevo." }[u.searchParams.get("crm")] || "";
  const enJuego = filas.filter((x) => ["conversacion", "propuesta", "renovacion"].includes(x.etapa)).reduce((a, x) => a + (CRM_UF[x.plan] || 0), 0);
  const firmados = filas.filter((x) => x.etapa === "contrato").reduce((a, x) => a + (CRM_UF[x.plan] || 0), 0);
  const vencidos = filas.filter((x) => x.seguimiento && x.seguimiento <= hoy && !["contrato", "perdido"].includes(x.etapa)).length;
  const col = ([k, n]) => {
    const t = filas.filter((x) => x.etapa === k);
    const tarjetas = t.map((x) => {
      const f = x.seguimiento ? `<small class="cm-fecha ${x.seguimiento < hoy ? "cm-vencida" : x.seguimiento === hoy ? "cm-hoy" : ""}">Seguimiento: ${ddmm(x.seguimiento)}${x.seguimiento < hoy ? " (atrasado)" : x.seguimiento === hoy ? " (hoy)" : ""}</small>` : "";
      return `<article class="cm-tar"><b>${esc(x.empresa)}</b><small>${esc([x.contacto, x.rubro].filter(Boolean).join(" · "))}</small><small>${esc((CRM_PLANES.find((p) => p[0] === (x.plan || "")) || ["", ""])[1])}</small>
${x.proximo ? `<small>Próximo paso: ${esc(x.proximo)}</small>` : ""}${f}
<details><summary>Editar</summary>${crmForm(x, "guardar")}<form method="post" action="/panel/crm" style="margin-top:8px"><input type="hidden" name="accion" value="borrar"><input type="hidden" name="id" value="${x.id}">
<label style="font-size:12.5px;display:flex;gap:6px;align-items:center"><input type="checkbox" name="seguro" value="1" required> Sí, borrar para siempre</label><button class="btn linea chico" type="submit">Borrar</button></form></details></article>`;
    }).join("");
    return `<div class="cm-col"><h4>${esc(n)} <small>${t.length}</small></h4>${tarjetas || '<small class="sub">Vacío</small>'}</div>`;
  };
  return `<section id="crm"><h3>CRM de auspiciadores</h3>
<p class="sub">Cada empresa avanza de izquierda a derecha. Pon un próximo paso y una fecha: ese día te llega un correo de recordatorio. Los planes y precios son los vigentes de /auspicia (se cambian en «Precios de auspicio», más abajo).</p>
${msg ? `<p class="aviso">${esc(msg)}</p>` : ""}
<div class="cifras k5"><div class="cifra"><small>Empresas en el CRM</small><b>${num(filas.length, 0)}</b></div><div class="cifra"><small>UF al mes en juego</small><b>${ufTxt(Math.round(enJuego * 10) / 10)}</b><br><small>conversación, propuesta y renovación</small></div>
<div class="cifra"><small>UF al mes firmadas</small><b>${ufTxt(Math.round(firmados * 10) / 10)}</b></div><div class="cifra"><small>Seguimientos para hoy o atrasados</small><b>${num(vencidos, 0)}</b></div></div>
<details class="tarjeta" style="margin:12px 0"><summary><b>Agregar una empresa</b></summary>${crmForm({ etapa: "prospecto" }, "nuevo")}</details>
<p class="sub" style="margin:4px 0">Desliza hacia el lado para ver todas las etapas.</p><div class="cm-kan" tabindex="0" aria-label="Etapas del CRM">${CRM_ETAPAS.map(col).join("")}</div>
<p class="sub">Privacidad (Ley 21.719): son datos de contacto profesionales para gestionar auspicios; solo los ve la administración y las empresas marcadas «Perdido» se borran solas 12 meses después.</p></section>`;
}
async function accionCrm(req, env) {
  if (!(await esAdmin(req, env)) || !ORIGEN_OK(req)) return new Response("No autorizado.", { status: 403 });
  await cmTablas(env);
  const f = new URLSearchParams((await leerCuerpo(req, 6000)) || ""), ir = (m) => new Response(null, { status: 303, headers: { Location: `/panel?crm=${m}#crm` } });
  const t = (k, n) => String(f.get(k) || "").replace(/\s+/g, " ").trim().slice(0, n);
  const accion = f.get("accion"), id = Number(f.get("id")) || 0, ahora = new Date().toISOString();
  crmPrecios(await preciosAuspicio(env));
  if (accion === "borrar") {
    if (!id || f.get("seguro") !== "1") return ir("error");
    await env.DB.prepare("DELETE FROM crm WHERE id = ?").bind(id).run();
    return ir("borrado");
  }
  const etapa = CRM_ETAPAS.some(([k]) => k === f.get("etapa")) ? f.get("etapa") : "prospecto", plan = CRM_PLANES.some(([k]) => k === f.get("plan")) ? f.get("plan") : "";
  const seg = /^\d{4}-\d{2}-\d{2}$/.test(f.get("seguimiento") || "") ? f.get("seguimiento") : null, email = t("email", 120);
  const datos = [t("empresa", 80), t("contacto", 80), /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : "", t("telefono", 30), t("rubro", 60), plan, etapa, t("proximo", 140), seg,
    String(f.get("notas") || "").trim().slice(0, 1500)];
  if (!datos[0]) return ir("falta");
  try {
    if (accion === "nuevo") await env.DB.prepare("INSERT INTO crm (creado, actualizado, empresa, contacto, email, telefono, rubro, plan, etapa, proximo, seguimiento, notas, origen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'panel')").bind(ahora, ahora, ...datos).run();
    else if (accion === "guardar" && id) await env.DB.prepare("UPDATE crm SET actualizado = ?, empresa = ?, contacto = ?, email = ?, telefono = ?, rubro = ?, plan = ?, etapa = ?, proximo = ?, seguimiento = ?, notas = ? WHERE id = ?").bind(ahora, ...datos, id).run();
    else return ir("error");
  } catch { return ir("error"); }
  return ir("ok");
}

// ---------- Precios de auspicio editables (regla 189) ----------
async function cmPrecios(env, ctx, u) {
  const [A, uf] = await Promise.all([preciosAuspicio(env), ufDelDia(ctx, env).catch(() => null)]);
  const msg = { ok: "Precios guardados. /auspicia, el contrato tipo y la portada los muestran en un máximo de 5 minutos (lo que tarda en renovarse la copia del navegador).", error: "No se pudo guardar: revisa que los valores sean números válidos." }[u.searchParams.get("precios")] || "";
  const filas = A.niveles.map((n) => `<tr><td><b>${esc(n.nombre)}</b><br><small class="sub">${esc(n.lema)}</small></td>
<td><input name="uf_${n.id}" inputmode="decimal" value="${ufTxt(n.uf)}" aria-label="UF al mes de ${esc(n.nombre)}" style="width:7em"></td>
<td><input name="uf6_${n.id}" inputmode="decimal" value="${n.uf6 ? ufTxt(n.uf6) : ""}" placeholder="no aplica" aria-label="UF al mes con contrato de 6 meses de ${esc(n.nombre)}" style="width:7em"></td>
<td><input name="meses_${n.id}" inputmode="numeric" value="${n.meses}" aria-label="Plazo mínimo en meses de ${esc(n.nombre)}" style="width:5em"></td>
<td>${n.porSeccion ? `<input type="hidden" name="cupos_${n.id}" value="1"><b>1 por sección</b><br><small class="sub">uno en cada sección</small>` : `<input name="cupos_${n.id}" inputmode="numeric" value="${n.cupos}" aria-label="Cupos de ${esc(n.nombre)}" style="width:5em">`}</td>
<td class="n">${uf ? pesosAus(n.uf * uf.v) : "sin UF de hoy"}</td></tr>`).join("");
  return `<section id="precios"><h3>Precios de auspicio</h3>
<p class="sub">Cambia aquí los precios (UF al mes, más IVA) y los cupos. Se actualizan en un máximo de 5 minutos en <a href="/auspicia">/auspicia</a>, en el contrato tipo, en la tarjeta «Publicite aquí» de la portada y en el CRM. Los contratos ya firmados mantienen su precio. «UF al mes con 6 meses» vacío = ese plan no tiene precio semestral. Plazo 1 = mes a mes. Cupos 0 = sin límite.${A.editado ? ` Último cambio: ${esc(String(A.editado).slice(0, 16).replace("T", " "))} UTC.` : ""}</p>
${msg ? `<p class="aviso">${esc(msg)}</p>` : ""}
<form method="post" action="/panel/precios" class="tarjeta cm-form"><table class="tabla cm-tabla"><tr><th>Plan</th><th>UF al mes (mes a mes)</th><th>UF al mes con 6 meses</th><th>Plazo mínimo (meses)</th><th>Cupos</th><th class="n">≈ en pesos hoy${uf ? ` (UF ${esc(uf.f.split("-").reverse().join("-"))})` : ""}</th></tr>${filas}</table>
<div class="cm-fila2"><label>Precio de fundador congelado (meses)<input name="congela" inputmode="numeric" value="${A.congelaMeses}"></label></div>
<label style="display:flex;gap:8px;align-items:center;font-size:14px;color:var(--tinta)"><input type="checkbox" name="seguro" value="1" required style="width:auto;min-height:0"> Confirmo que quiero publicar estos precios</label>
<button class="btn oro chico" type="submit">Guardar precios</button></form></section>`;
}
async function accionPrecios(req, env) {
  if (!(await esAdmin(req, env)) || !ORIGEN_OK(req)) return new Response("No autorizado.", { status: 403 });
  const f = new URLSearchParams((await leerCuerpo(req, 2000)) || ""), ir = (m) => new Response(null, { status: 303, headers: { Location: `/panel?precios=${m}#precios` } });
  if (f.get("seguro") !== "1") return ir("error");
  // «20», «0,5» o «0.5» valen; con coma, los puntos son de miles («1.000,5»)
  const n = (k) => { const t = String(f.get(k) || "").trim(); const v = Number(t.includes(",") ? t.replace(/\./g, "").replace(",", ".") : t); return t && Number.isFinite(v) ? v : NaN; };
  const niveles = {};
  for (const x of AUSPICIO.niveles) {
    const uf = Math.round(n("uf_" + x.id) * 100) / 100, cupos = n("cupos_" + x.id), meses = n("meses_" + x.id);
    const t6 = String(f.get("uf6_" + x.id) || "").trim(), uf6 = t6 ? Math.round(n("uf6_" + x.id) * 100) / 100 : null;   // regla 195
    if (!(uf >= 0.1 && uf <= 1000) || !(cupos >= 0 && cupos <= 99) || !(meses >= 1 && meses <= 36)) return ir("error");
    if (uf6 !== null && !(uf6 >= 0.1 && uf6 <= uf)) return ir("error");   // el precio semestral nunca puede ser mayor que el mes a mes
    niveles[x.id] = { uf, uf6, meses: Math.round(meses), cupos: Math.round(cupos) };
  }
  const congela = n("congela");
  if (!(congela >= 0 && congela <= 60)) return ir("error");
  const valor = JSON.stringify({ niveles, congelaMeses: Math.round(congela), editado: new Date().toISOString() });
  await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('auspicio_precios', ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor").bind(valor).run();
  AUS_CACHE = null;
  return ir("ok");
}

// ---------- 4. Radar de tendencias ----------
const BUSQ_MALA = /@|\d{4,}|https?:|www\./i;
async function recibirBusquedaSin(req, env) {
  const nada = new Response(null, { status: 204 });
  try {
    if (!env.DB || !ORIGEN_OK(req)) return nada;
    if (!(await bajoLimite(env, "b:" + (await huellaVisitante(req, env, fechaChile(), false))))) return nada;
    const t = String((await leerCuerpo(req, 400)) || "");
    if (BUSQ_MALA.test(t)) return nada;   // nada que parezca un correo, un teléfono, un RUT o un enlace
    const q = t.toLowerCase().replace(/[^\p{L}\s'-]/gu, " ").replace(/\s+/g, " ").trim();
    if (q.length < 3 || q.length > 60 || q.split(" ").length > 8) return nada;
    await cmTablas(env);
    const f = fechaChile();
    await env.DB.batch([env.DB.prepare("INSERT INTO busquedas_sin (fecha, q, n) VALUES (?, ?, 1) ON CONFLICT(fecha, q) DO UPDATE SET n = n + 1").bind(f, q),
      env.DB.prepare("DELETE FROM busquedas_sin WHERE fecha < ?").bind(masDias(f, -30))]);
  } catch { /* nunca molesta al lector */ }
  return nada;
}
async function cmRadar(env, ctx) {
  const r = await cmJson("datos/radar-tendencias.json", ctx), hoy = fechaChile();
  const sin = await cmFilas(env, "SELECT q, SUM(n) n FROM busquedas_sin WHERE fecha >= ? GROUP BY q ORDER BY n DESC LIMIT 15", masDias(hoy, -29));
  const secs = await cmFilas(env, "SELECT seccion, SUM(segundos) s FROM lectura WHERE fecha >= ? GROUP BY seccion ORDER BY s DESC", masDias(hoy, -6));
  const nomS = (s) => (typeof NOMBRE_SECCION !== "undefined" && NOMBRE_SECCION[s]) || s;
  const secsOk = secs.filter((x) => typeof NOMBRE_SECCION === "undefined" || NOMBRE_SECCION[x.seccion]);
  const gt = r && r.google ? r.google : { estado: "sin datos", temas: [] }, me = (r && r.medios && r.medios.temas) || [];
  const filasG = (gt.temas || []).filter((x) => !x.veto).slice(0, 12).map((x) => `<tr><td>${esc(x.tema)}${x.noticia ? `<br><small class="sub">${esc(x.noticia.slice(0, 110))}</small>` : ""}</td><td class="n">${esc(x.trafico || "")}</td><td class="n">${x.cofrade_7d ? num(x.cofrade_7d, 0) : "<b>0</b>"}</td></tr>`).join("");
  const filasM = me.slice(0, 12).map((x) => `<tr><td>${esc(x.tema)}${x.url ? `<br><small class="sub"><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(String(x.ejemplo || "").slice(0, 100))}</a></small>` : ""}</td><td class="n">${num(x.medios, 0)}</td><td class="n">${x.cofrade_7d ? num(x.cofrade_7d, 0) : "<b>0</b>"}</td></tr>`).join("");
  return `<section id="radar"><h3>Radar de tendencias</h3>
<p class="sub">Qué busca Chile, qué repiten los medios y qué falta en el diario. Se recalcula solo varias veces al día${r && r.generado ? ` (último: ${esc(String(r.generado).slice(11, 16))} del ${ddmm(String(r.generado).slice(0, 10))})` : ""}. Nunca sugiere crónica policial.</p>
${r && (r.sugerencias || []).length ? `<div class="tarjeta"><h4 class="kicker">Ideas para la próxima edición</h4><ul class="cm-sug">${r.sugerencias.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>` : ""}
<div class="dos d2"><div class="tarjeta"><h4 class="kicker">Lo que Chile busca en Google hoy</h4>${filasG ? `<table class="tabla cm-tabla"><tr><th>Búsqueda</th><th class="n">Búsquedas</th><th class="n" style="white-space:nowrap">Diario<br><small>(7 días)</small></th></tr>${filasG}</table>` : `<p class="sub">Google Trends: ${esc(gt.estado || "sin datos")}.</p>`}</div>
<div class="tarjeta"><h4 class="kicker">Lo que repiten hoy los medios</h4>${filasM ? `<table class="tabla cm-tabla"><tr><th>Tema</th><th class="n">Medios</th><th class="n" style="white-space:nowrap">Diario<br><small>(7 días)</small></th></tr>${filasM}</table>` : '<p class="sub">Aún sin datos.</p>'}</div></div>
<div class="dos d2"><div class="tarjeta"><h4 class="kicker">Preguntas sin respuesta en «Preguntar Noticias» (30 días)</h4>${sin.length ? `<table class="tabla cm-tabla"><tr><th>Lo que buscaron</th><th class="n">Veces</th></tr>${sin.map((x) => `<tr><td>${esc(x.q)}</td><td class="n">${num(x.n, 0)}</td></tr>`).join("")}</table>` : '<p class="sub">Todavía nadie buscó algo que el diario no tuviera (se mide desde hoy).</p>'}
<p class="sub" style="margin:8px 0 0">Solo se guarda el texto buscado, sin números, correos ni enlaces, y se borra a los 30 días.</p></div>
<div class="tarjeta"><h4 class="kicker">Secciones más y menos leídas (7 días)</h4>${secsOk.length ? `<table class="tabla cm-tabla"><tr><th>Sección</th><th class="n">Minutos</th></tr>${[...secsOk.slice(0, 5), ...(secsOk.length > 8 ? secsOk.slice(-3) : [])].map((x, i, l) => `<tr${secsOk.length > 8 && i >= l.length - 3 ? ' style="color:var(--gris)"' : ""}><td>${esc(nomS(x.seccion))}</td><td class="n">${num(Math.round(CM_N(x.s) / 60), 0)}</td></tr>`).join("")}</table>` : '<p class="sub">Aún sin lecturas medidas.</p>'}</div></div></section>`;
}

// ---------- 5. Cohortes ----------
async function cmCohortes(env) {
  const hoy = fechaChile(), desde = masDias(hoy, -95);
  const filas = await cmFilas(env, "SELECT fecha, nombre, n FROM eventos WHERE fecha >= ? AND nombre LIKE 'edad_%'", desde);
  const E = {};
  for (const x of filas) E[x.fecha + "|" + x.nombre] = CM_N(x.n);
  const ev = (f, k) => E[f + "|edad_" + k] || 0;
  const primero = filas.filter((x) => x.nombre === "edad_0").map((x) => x.fecha).sort()[0];
  if (!primero) return `<section id="cohortes"><h3>¿Los lectores nuevos vuelven? (retención por semana, anónima)</h3><p class="sub">Cuántos lectores nuevos vuelven al día siguiente, a los 7 y a los 30 días. Se empieza a medir con esta versión: el primer dato aparece mañana y la columna de 30 días se completa en un mes. Sin cookies ni identificadores: el teléfono guarda solo la fecha de su primera visita y nunca la envía.</p></section>`;
  // semanas (lunes a domingo) desde la primera medida
  const lunes = (f) => { const d = new Date(f + "T12:00:00Z"); return masDias(f, -((d.getUTCDay() + 6) % 7)); };
  const semanas = [];
  for (let s = lunes(primero); s <= hoy; s = masDias(s, 7)) semanas.push(s);
  const celda = (s, k) => {
    let base = 0, vuelven = 0, completo = true;
    for (let i = 0; i < 7; i++) { const f = masDias(s, i); if (f > hoy || f < primero) continue; const b = ev(f, 0); base += b; const g = masDias(f, k); if (g > hoy) completo = false; else vuelven += ev(g, k); }
    if (!base) return `<td class="n" data-et="Día ${k}"><span class="coh-esp">sin lectores nuevos</span></td>`;
    if (!completo && !vuelven) return `<td class="n" data-et="Día ${k}"><span class="coh-esp" title="Aún no pasan los días necesarios para medirlo">⏳ listo el ${ddmm(masDias(masDias(s, 6), k)).slice(0, 5)}</span></td>`;
    const p = vuelven / base * 100;
    return `<td class="n" data-et="Día ${k}" style="background:rgba(30,123,79,${Math.min(0.5, p / 100 + 0.04).toFixed(2)})"><b>${cmPct(vuelven, base)}</b><br><small>${num(vuelven, 0)} de ${num(base, 0)}${completo ? "" : " · parcial"}</small></td>`;
  };
  const filasT = semanas.slice(-10).reverse().map((s) => {
    let base = 0; for (let i = 0; i < 7; i++) base += ev(masDias(s, i), 0);
    return `<tr><td class="coh-sem">Semana del ${ddmm(s).slice(0, 5)}<br><small>al ${ddmm(masDias(s, 6)).slice(0, 5)}</small></td><td class="n" data-et="Lectores nuevos">${num(base, 0)}</td>${celda(s, 1)}${celda(s, 7)}${celda(s, 30)}</tr>`;
  }).join("");
  // 11-12-2026 04:43 (regla 202, Germán: «Esto no se entiende nada (para qué sirve), y los contenidos o datos están muy amontonados»):
  // primero la pregunta que responde y cómo se lee, en simple; después la tabla con aire y celdas cortas («⏳ listo el 14-12»).
  return `<section id="cohortes"><h3>¿Los lectores nuevos vuelven? (retención por semana, anónima)</h3>
<div class="coh-guia">
<p><b>Para qué sirve:</b> responde una sola pregunta. De cada 100 personas que conocieron Cofrade News en una semana, ¿cuántas volvieron después? Si ese número sube de una semana a otra, el boletín engancha. Si baja, algo de la portada, del correo o de los contenidos no está funcionando y conviene revisarlo.</p>
<div class="coh-pasos"><div><b>Día 1</b><span>volvió al día siguiente de su primera visita</span></div><div><b>Día 7</b><span>volvió una semana después. Meta: 20 % o más</span></div><div><b>Día 30</b><span>volvió un mes después: son los lectores fieles</span></div></div>
<p class="coh-ej"><b>Ejemplo:</b> «Día 7 = 25 %» quiere decir que 1 de cada 4 lectores nuevos de esa semana volvió 7 días después. Más verde = más vuelven. <b>⏳</b> = todavía no pasan los días necesarios; el número aparece solo en esa fecha.</p>
</div>
<div class="tarjeta"><table class="tabla cm-tabla coh-tabla"><thead><tr><th>Semana en que llegaron</th><th class="n">Lectores nuevos</th><th class="n">Día 1</th><th class="n">Día 7</th><th class="n">Día 30</th></tr></thead><tbody>${filasT}</tbody></table></div>
<p class="sub" style="margin-top:12px">Sin cookies ni identificadores: el teléfono guarda solo la fecha de su primera visita y nunca la envía.</p></section>`;
}

// ---------- 6. Pendientes ----------
const PEND_SEMILLA = [
  ["Verificar www.cofrad.es en Google Search Console (registro TXT en Cloudflare) y enviar los sitemaps", "sitemap.xml y sitemap-news.xml", "2026-12-12"],
  ["Importar el sitio en Bing Webmaster Tools desde Search Console", "", "2026-12-13"],
  ["Prueba de pago con Mercado Pago antes de inaugurar el Dashboard", "", "2026-12-14"],
  ["Inauguración del Dashboard Financiero para socios", "El primer cobro llega el día 1 del mes siguiente", "2026-12-15"],
  ["Póster con código QR hacia /bienvenida", "", "2026-12-20"],
  ["Renovar el token del Banco Central (BCCH_TOKEN) en GitHub", "Se renueva cada año en Mi Cuenta del Banco Central", "2027-10-31"],
];
async function cmPendientes(env, u) {
  const sem = await cmUno(env, "SELECT valor FROM config WHERE clave = 'pendientes_semilla'");
  if (!sem.valor) {
    const ahora = new Date().toISOString();
    await env.DB.batch([...PEND_SEMILLA.map(([t, d, v]) => env.DB.prepare("INSERT INTO pendientes (creado, titulo, detalle, vence) VALUES (?, ?, ?, ?)").bind(ahora, t, d, v)),
      env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('pendientes_semilla', ?) ON CONFLICT(clave) DO NOTHING").bind(ahora)]).catch(() => null);
  }
  const hoy = fechaChile(), filas = await cmFilas(env, "SELECT * FROM pendientes WHERE estado = 'abierto' OR hecho >= ? ORDER BY estado, CASE WHEN vence IS NULL OR vence = '' THEN 1 ELSE 0 END, vence, id", masDias(hoy, -14) + "T");
  const msg = { ok: "Guardado.", falta: "Escribe el pendiente." }[u.searchParams.get("pend")] || "";
  const abiertos = filas.filter((x) => x.estado === "abierto"), atras = abiertos.filter((x) => x.vence && x.vence < hoy).length;
  const li = (x) => {
    const ok = x.estado !== "abierto", cuando = x.vence ? (x.vence < hoy && !ok ? `<b style="color:#B3261E">venció el ${ddmm(x.vence)}</b>` : x.vence === hoy ? "<b style=\"color:#8A6D12\">vence hoy</b>" : `vence el ${ddmm(x.vence)}`) : "sin fecha";
    return `<li class="${ok ? "cm-ok" : ""}"><form method="post" action="/panel/pendientes"><input type="hidden" name="accion" value="${ok ? "reabrir" : "hecho"}"><input type="hidden" name="id" value="${x.id}">
<button class="cm-chk" type="submit" aria-label="${ok ? "Marcar como pendiente" : "Marcar como hecho"}: ${esc(x.titulo)}">${ok ? "✓" : ""}</button></form><div><b>${esc(x.titulo)}</b>${x.detalle ? `<small>${esc(x.detalle)}</small><br>` : ""}<small>${ok ? "hecho el " + ddmm(String(x.hecho).slice(0, 10)) : cuando}</small></div></li>`;
  };
  return `<section id="pendientes"><h3>Pendientes con fecha</h3>
<p class="sub">${abiertos.length} abiertos${atras ? `, <b style="color:#B3261E">${atras} atrasados</b>` : ""}. El día que vence uno te llega un correo. Toca el cuadro para marcarlo como hecho; lo hecho se ve tachado 14 días.</p>${msg ? `<p class="aviso">${esc(msg)}</p>` : ""}
<ul class="cm-pend">${filas.map(li).join("") || "<li>No hay pendientes.</li>"}</ul>
<details class="tarjeta"><summary><b>Agregar un pendiente</b></summary><form class="cm-form" method="post" action="/panel/pendientes"><input type="hidden" name="accion" value="nuevo">
<label>Qué hay que hacer *<input name="titulo" required maxlength="160"></label><div class="cm-fila2"><label>Detalle<input name="detalle" maxlength="300"></label><label>Vence<input name="vence" type="date"></label></div>
<button class="btn oro chico" type="submit">Agregar</button></form></details></section>`;
}
async function accionPendientes(req, env) {
  if (!(await esAdmin(req, env)) || !ORIGEN_OK(req)) return new Response("No autorizado.", { status: 403 });
  await cmTablas(env);
  const f = new URLSearchParams((await leerCuerpo(req, 2000)) || ""), ir = (m) => new Response(null, { status: 303, headers: { Location: `/panel?pend=${m}#pendientes` } });
  const id = Number(f.get("id")) || 0, accion = f.get("accion");
  if (accion === "nuevo") {
    const t = String(f.get("titulo") || "").replace(/\s+/g, " ").trim().slice(0, 160);
    if (!t) return ir("falta");
    const v = /^\d{4}-\d{2}-\d{2}$/.test(f.get("vence") || "") ? f.get("vence") : null;
    await env.DB.prepare("INSERT INTO pendientes (creado, titulo, detalle, vence) VALUES (?, ?, ?, ?)").bind(new Date().toISOString(), t, String(f.get("detalle") || "").trim().slice(0, 300), v).run();
  } else if (accion === "hecho" && id) await env.DB.prepare("UPDATE pendientes SET estado = 'hecho', hecho = ? WHERE id = ?").bind(new Date().toISOString(), id).run();
  else if (accion === "reabrir" && id) await env.DB.prepare("UPDATE pendientes SET estado = 'abierto', hecho = NULL WHERE id = ?").bind(id).run();
  return ir("ok");
}

// ---------- recordatorios por correo (una vez al día, desde las 8:00) ----------
async function cmRecordatorios(env, ctx, ahora = Date.now()) {
  try {
    if (!env.DB || !hayCorreo(env) || horaDeChile(ahora) < 8) return "nada";
    const hoy = fechaChile(new Date(ahora));
    await cmTablas(env);
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('cm_recordatorio', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE config.valor < ?1").bind(hoy).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya enviado";
    const [crm, pend] = await Promise.all([cmFilas(env, "SELECT empresa, proximo, seguimiento, etapa FROM crm WHERE seguimiento IS NOT NULL AND seguimiento <= ? AND etapa NOT IN ('contrato','perdido') ORDER BY seguimiento LIMIT 30", hoy),
      cmFilas(env, "SELECT titulo, vence FROM pendientes WHERE estado = 'abierto' AND vence IS NOT NULL AND vence <= ? ORDER BY vence LIMIT 30", masDias(hoy, 1))]);
    let diag = null;   // regla 190: si la última revisión del Panel vio los botones tapados o fuera de la pantalla, también va en el correo
    try { const g = await env.DB.prepare("SELECT valor FROM config WHERE clave = 'panel_diag'").first(); diag = g && g.valor ? JSON.parse(g.valor) : null; } catch { /* nada */ }
    const diagMal = diag && diag.ok === false ? [`• Panel: los botones Subir e Índice no se veían en tu última visita (${(diag.d || []).join(" · ").slice(0, 300)})`] : [];
    if (!crm.length && !pend.length && !diagMal.length) return "sin recordatorios";
    const lineas = [...diagMal,...crm.map((x) => `• Auspicio: ${x.empresa}: ${x.proximo || "hacer seguimiento"} (${x.seguimiento < hoy ? "atrasado desde el " + ddmm(x.seguimiento) : "hoy"})`),
      ...pend.map((x) => `• Pendiente: ${x.titulo} (${x.vence < hoy ? "venció el " + ddmm(x.vence) : x.vence === hoy ? "vence hoy" : "vence mañana"})`)];
    const texto = `Hola Germán:\n\nEstos son tus recordatorios de hoy en Cofrade News:\n\n${lineas.join("\n")}\n\nLos ves y los marcas como hechos en el Panel de Control: https://www.cofrad.es/panel#pendientes\n\nCofrade News`;
    const ok = await enviarCorreo(env, { to: env.VIGILANTE_CORREO || CORREO_HOLA, subject: `Cofrade News · ${lineas.length} recordatorio${lineas.length === 1 ? "" : "s"} para hoy`, text: texto });
    return ok ? "enviado" : "falló";
  } catch { return "error"; }
}

// ---------- botón «Subir» e Índice del Panel ----------
const PANEL_INDICE = `<button type="button" id="pnIdx" class="pn-idx" aria-haspopup="dialog" aria-controls="pnHoja" aria-expanded="false"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg><span>Índice</span></button>
<div id="pnHoja" class="pn-hoja" role="dialog" aria-modal="true" aria-labelledby="pnHojaT" hidden><div class="pn-caja"><div class="pn-cab"><b id="pnHojaT">Índice del Panel</b><button type="button" class="pn-x" aria-label="Cerrar el índice">✕</button></div>
<input id="pnQ" type="search" placeholder="Buscar en el Panel: socios, embudo, CRM…" aria-label="Buscar en el Panel" autocomplete="off"><ol id="pnLista"></ol></div></div>
<style>button.pn-idx{position:fixed;z-index:881;right:max(18px,calc(env(safe-area-inset-right) + 12px));bottom:max(22px,calc(env(safe-area-inset-bottom) + 16px));display:inline-flex;gap:8px;align-items:center;
min-height:52px;padding:0 22px;border-radius:999px;background:#0B1F3A;color:#F4EEDF;border:2px solid #C9A14A;font:700 17px/1 var(--sans,system-ui);cursor:pointer;box-shadow:0 10px 26px rgba(11,31,58,.3)}
button.pn-idx:hover{transform:translateY(-1px)}button.pn-idx:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
button.cn-subirp{bottom:max(88px,calc(env(safe-area-inset-bottom) + 82px))!important}
.pn-hoja{position:fixed;inset:0;z-index:2000;background:rgba(6,14,28,.45);display:flex;justify-content:flex-end}.pn-hoja[hidden]{display:none}
.pn-caja{width:min(440px,100vw);height:100%;background:var(--card,#fff);color:var(--tinta);display:flex;flex-direction:column;padding:16px 16px 10px;box-sizing:border-box;box-shadow:-10px 0 30px rgba(0,0,0,.2)}
.pn-cab{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}.pn-cab b{font:600 22px/1.2 var(--serif)}
.pn-x{width:44px;height:44px;border-radius:50%;border:1px solid var(--linea);background:transparent;color:inherit;font-size:18px;cursor:pointer}
#pnQ{min-height:48px;border-radius:12px;border:1px solid var(--linea);padding:0 14px;font:16px var(--sans);background:var(--card);color:var(--tinta);margin-bottom:10px}
#pnLista{list-style:none;margin:0;padding:0;overflow:auto;flex:1}#pnLista li{margin:0}#pnLista a{display:block;padding:11px 12px;border-radius:10px;text-decoration:none;color:inherit;border-bottom:1px solid var(--linea)}
#pnLista a:hover,#pnLista a:focus-visible{background:rgba(201,161,74,.14)}#pnLista small{display:block;color:var(--gris);font-size:12.5px}#pnLista mark{background:rgba(201,161,74,.35);color:inherit;border-radius:3px}
.pn-flash{animation:pnF 1.6s ease-out}@keyframes pnF{0%{box-shadow:0 0 0 4px rgba(201,161,74,.9)}100%{box-shadow:0 0 0 0 rgba(201,161,74,0)}}
@media (prefers-reduced-motion:reduce){.pn-flash{animation:none}}@media print{button.pn-idx,.pn-hoja{display:none!important}}</style>
<script>(function(){var b=document.getElementById('pnIdx'),h=document.getElementById('pnHoja'),q=document.getElementById('pnQ'),L=document.getElementById('pnLista');if(!b)return;
['cnSubirP','pnIdx','pnHoja'].forEach(function(id){var e=document.getElementById(id);if(e&&e.parentElement!==document.body)document.body.appendChild(e)});
function desc(e){if(!e||!e.tagName)return'';var c=getComputedStyle(e);return e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\s+/).slice(0,3).join('.'):'')+'['+c.position+',z'+c.zIndex+(c.transform!=='none'?',transform':'')+(c.display==='none'?',oculto':'')+']'}
var vueltas=0;function revisar(){if(!h.hidden&&vueltas++<20){setTimeout(revisar,3000);return}var d=[],ok=true,W=document.documentElement.clientWidth,SW=document.documentElement.scrollWidth;
if(SW>W+2||innerWidth>W+24){ok=false;var anchos=[];document.querySelectorAll('.hoja *').forEach(function(e){if(anchos.length>=3)return;var r=e.getBoundingClientRect(),p=e.parentElement;if(r.right>W+2&&r.width>0&&p&&p.getBoundingClientRect().right<=W+2&&getComputedStyle(p).overflowX==='visible')anchos.push(desc(e)+' '+Math.round(r.width)+'px')});d.push('página más ancha que la pantalla ('+(SW>W+2?SW:innerWidth)+' de '+W+' px): '+(anchos.join(', ')||'sin culpable visible'))}['pnIdx','cnSubirP'].forEach(function(id){var e=document.getElementById(id);if(!e){ok=false;d.push(id+': no está en la página');return}
var c=getComputedStyle(e),r=e.getBoundingClientRect(),v=window.visualViewport||{offsetLeft:0,offsetTop:0,width:document.documentElement.clientWidth,height:innerHeight},L=v.offsetLeft,T=v.offsetTop;if(c.position!=='fixed'){ok=false;d.push(id+': posición '+c.position)}
if(id==='pnIdx'){if(c.display==='none'||c.visibility==='hidden'||Number(c.opacity)<0.5||r.width<20||r.bottom>T+v.height+2||r.top<T-2||r.right>L+v.width+2||r.left<L-2){ok=false;d.push(id+': fuera de la vista (x '+Math.round(r.left)+'-'+Math.round(r.right)+' de '+Math.round(L+v.width)+', y '+Math.round(r.top)+'-'+Math.round(r.bottom)+' de '+Math.round(T+v.height)+')')}
else{var x=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);if(x&&!e.contains(x)&&!h.contains(x)){var t=x,cad=[];while(t&&t!==document.body&&cad.length<4){cad.push(desc(t));t=t.parentElement}ok=false;d.push(id+': tapado por '+cad.join(' < '))}}}});
try{fetch('/panel/diag',{method:'POST',credentials:'same-origin',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({ok:ok,d:d.slice(0,6),w:innerWidth,h:innerHeight,ua:navigator.userAgent.slice(0,140)})})}catch(x){}}
if(document.readyState==='complete')setTimeout(revisar,1500);else addEventListener('load',function(){setTimeout(revisar,1500)});
var E=[];function t(e){return(e.textContent||'').replace(/\\s+/g,' ').trim()}
[].forEach.call(document.querySelectorAll('main section[id], body section[id]'),function(s){var h3=s.querySelector('h3,h2');if(!h3)return;var n=t(h3);if(!n)return;
var det=[].map.call(s.querySelectorAll('.cifra small:first-child, h4, th'),t).filter(Boolean).slice(0,40);E.push({id:s.id,n:n,det:det})});
function norm(x){return x.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}
function marcar(x,w){if(!w)return esc(x);var i=norm(x).indexOf(w);return i<0?esc(x):esc(x.slice(0,i))+'<mark>'+esc(x.slice(i,i+w.length))+'</mark>'+esc(x.slice(i+w.length))}
function esc(x){return x.replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function pintar(){var w=norm(q.value.trim());var o=[];E.forEach(function(e,i){var en=!w||norm(e.n).indexOf(w)>=0,d=w?e.det.filter(function(x){return norm(x).indexOf(w)>=0}).slice(0,3):[];
if(en||d.length)o.push('<li><a href="#'+e.id+'" data-id="'+e.id+'">'+(i+1)+'. '+marcar(e.n,w)+(d.length?'<small>'+d.map(function(x){return marcar(x,w)}).join(' · ')+'</small>':'')+'</a></li>')});
L.innerHTML=o.join('')||'<li><a href="#" aria-disabled="true">Nada coincide con «'+esc(q.value)+'»</a></li>'}
function abrir(){h.hidden=false;b.setAttribute('aria-expanded','true');q.value='';pintar();setTimeout(function(){q.focus()},30);document.documentElement.style.overflow='hidden'}
function cerrar(){h.hidden=true;b.setAttribute('aria-expanded','false');document.documentElement.style.overflow='';b.focus()}
b.addEventListener('click',abrir);h.querySelector('.pn-x').addEventListener('click',cerrar);h.addEventListener('click',function(e){if(e.target===h)cerrar()});
document.addEventListener('keydown',function(e){if(!h.hidden&&e.key==='Escape')cerrar()});q.addEventListener('input',pintar);
q.addEventListener('keydown',function(e){if(e.key==='Enter'){var a=L.querySelector('a[data-id]');if(a){e.preventDefault();a.click()}}});
L.addEventListener('click',function(e){var a=e.target.closest('a[data-id]');if(!a){e.preventDefault();return}e.preventDefault();var s=document.getElementById(a.getAttribute('data-id'));
h.hidden=true;b.setAttribute('aria-expanded','false');document.documentElement.style.overflow='';if(!s)return;var red=matchMedia('(prefers-reduced-motion: reduce)').matches;
s.scrollIntoView({behavior:red?'auto':'smooth',block:'start'});s.classList.remove('pn-flash');void s.offsetWidth;s.classList.add('pn-flash');try{history.replaceState(null,'','#'+s.id)}catch(x){}
var t2=s.querySelector('h3,h2');if(t2){t2.setAttribute('tabindex','-1');try{t2.focus({preventScroll:true})}catch(x){}}})})()<\/script>`;
