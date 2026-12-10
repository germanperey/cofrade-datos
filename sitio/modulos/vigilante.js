// 30-11-2026 · VIGILANTE FUERA DE GITHUB (Germán: «Implementa ahora las opciones A, B y C»; C = un vigilante que no dependa de GitHub).
// Todas las demás capas (Auditor, Centinela, Guardián, Vigía, puerta) corren en GitHub o leen desde GitHub: si GitHub falla, quedan
// ciegas juntas. Este vigilante vive en el sitio (Cloudflare). Entre las 08:20 y las 12:00 de Chile, como máximo una vez por hora,
// revisa: (1) que la edición completa de hoy exista, sea de hoy, traiga «Lo que mueve la aguja hoy» y no esté cortada; (2) que la
// puerta de hoy haya corrido y esté OK (datos/puerta.json); (3) que el correo de las 7:00 haya salido (datos/envio-manana.json).
// Si algo falla: pide a GitHub que corra «Edición segura» y «Envío de la mañana» (una vez al día cada uno) y avisa por correo (Resend,
// desde hola@cofrad.es), un correo por día y por problema nuevo, a la dirección de la variable VIGILANTE_CORREO (la pone Germán en
// Cloudflare; sin ella, a hola@cofrad.es). El reloj: el cron de Cloudflare si hay cupo y, siempre, las visitas al sitio (cualquier
// lector que abra la portada). Lee solo 200 KB de la edición: gasta poco cómputo. El resultado se ve en /salud/vigilante.
const VIG_DESDE_MIN = 8 * 60 + 20, VIG_HASTA_MIN = 12 * 60, VIG_CADA_MIN = 60;
const _FMT_MIN_CL = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Santiago", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const vigMinCl = (ms) => { const [h, m] = _FMT_MIN_CL.format(new Date(ms)).split(":").map(Number); return h * 60 + m; };

async function vigTraer(url, opc = {}) {
  try { return await fetch(url, { ...opc, headers: { "User-Agent": "cofrade-news-vigilante", ...(opc.headers || {}) }, signal: AbortSignal.timeout(20000) }); }
  catch { return null; }
}

// Lo que revisa, sin efectos: → { fecha, problemas: [], detalle: {} }
async function vigilanteMirar(hoy, minutos) {
  const problemas = [], detalle = {};
  const r = await vigTraer(RAW_ED + `Cofrade-News-${hoy}.html`, { headers: { Range: "bytes=0-199999" } });
  if (!r || !(r.status === 206 || r.status === 200)) {
    problemas.push(r && r.status === 404 ? "no está la edición completa de hoy" : `no se pudo leer la edición de hoy (${r ? "HTTP " + r.status : "sin respuesta"})`);
  } else {
    const total = Number(((r.headers.get("Content-Range") || "").split("/")[1]) || r.headers.get("Content-Length") || 0);
    const t = (await r.text()).slice(0, 200000);
    const f = (t.match(/class="fecha-rep"><time datetime="(\d{4}-\d{2}-\d{2})"/) || [])[1] || "";
    const tres = (t.match(/<section class="tres">([\s\S]*?)<\/section>/) || [])[1] || "";
    const balas = (tres.match(/<li>/g) || []).length;
    detalle.edicion = { fecha: f, megas: Math.round(total / 1e5) / 10, balas };
    if (f && f !== hoy) problemas.push(`la edición publicada es del ${f}, no de hoy`);
    if (!f) problemas.push("la edición de hoy no trae su fecha (puede estar cortada)");
    if (balas !== 5) problemas.push(`«Lo que mueve la aguja hoy» trae ${balas} balas; deben ser 5 (regla 49)`);   // regla 185: antes solo avisaba bajo 3
    if (total && total < 2e6) problemas.push(`la edición de hoy pesa ${detalle.edicion.megas} MB (las completas pesan más de 5 MB): puede estar cortada`);
  }
  let pu = null;
  try { const pj = await vigTraer(RAW + "datos/puerta.json?t=" + Date.now()); pu = pj && pj.ok ? await pj.json() : null; } catch { pu = null; }
  detalle.puerta = pu ? { fecha: pu.fecha, envio: pu.envio, graves: (pu.graves || []).length, bloquea: (pu.bloquea || []).length } : null;
  if (!pu || pu.fecha !== hoy) problemas.push("la puerta de hoy no corrió (GitHub no revisó la edición antes del envío)");
  else {
    for (const x of (pu.bloquea || []).slice(0, 3)) problemas.push("la puerta detuvo el envío: " + x);
    for (const x of (pu.graves || []).slice(0, 3)) problemas.push("la puerta encontró: " + x);
  }
  let ev = null;
  try { const ej = await vigTraer(RAW + "datos/envio-manana.json?t=" + Date.now()); ev = ej && ej.ok ? await ej.json() : null; } catch { ev = null; }
  detalle.envio = ev && ev[hoy] ? { hora: ev[hoy].hora, correo: String(ev[hoy].correo || "").slice(0, 40) } : null;
  if (!detalle.envio && minutos >= 8 * 60) problemas.push("el correo y Telegram de las 7:00 no han salido");
  return { fecha: hoy, problemas, detalle };
}

async function vigilanteRevisar(env, origen = "visita", forzar = false) {
  try {
    if (!env.DB) return "sin base";
    const ahora = Date.now(), minutos = vigMinCl(ahora), hoy = fechaChile();
    if (!forzar && (minutos < VIG_DESDE_MIN || minutos > VIG_HASTA_MIN)) return "fuera de horario";
    // candado: una revisión por hora en todo el mundo
    const c = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('vigilante_pedido', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), forzar ? ahora : ahora - VIG_CADA_MIN * 60000).run();
    if (!c || !c.meta || c.meta.changes !== 1) return "ya revisado";
    const m = await vigilanteMirar(hoy, minutos);
    let previo = {};
    try { previo = JSON.parse((await leerConfig(env, "vigilante")) || "{}") || {}; } catch { previo = {}; }
    const acciones = [];
    m.pedidos = previo.fecha === hoy ? (previo.pedidos || []) : [];
    m.avisados = previo.fecha === hoy ? (previo.avisados || []) : [];
    if (m.problemas.length) {
      const pide = async (flujo) => {
        if (m.pedidos.includes(flujo)) return;
        m.pedidos.push(flujo);
        acciones.push(`pedí a GitHub correr ${flujo} (${await pedirFlujo(env, flujo).catch(() => "error")})`);
      };
      if (m.problemas.some((p) => /puerta|edición|aguja/.test(p))) await pide("edicion-segura.yml");
      if (m.problemas.some((p) => /correo y Telegram|detuvo el envío/.test(p))) await pide("envio-manana.yml");
      const nuevos = m.problemas.filter((p) => !m.avisados.includes(p));
      if (nuevos.length && hayCorreo(env)) {
        const texto = `El vigilante del sitio (fuera de GitHub) revisó la edición de hoy (${hoy}) a las ${_FMT_MIN_CL.format(new Date(ahora))} y encontró:\n\n`
          + nuevos.map((p) => "• " + p).join("\n") + "\n\n"
          + (acciones.length ? "Lo que hice solo:\n" + acciones.map((a) => "• " + a).join("\n") + "\n\n" : "")
          + "Si en una hora sigue igual, avisa en el chat de Cofrade News y se repara.\nDetalle: https://www.cofrad.es/salud/vigilante\n\nVigilante de Cofrade News";
        const ok = await enviarCorreo(env, { to: env.VIGILANTE_CORREO || CORREO_HOLA, subject: `⚠ Cofrade News ${hoy}: ${nuevos[0].slice(0, 70)}`, text: texto,
          html: `<pre style="font:15px/1.55 Georgia,serif;white-space:pre-wrap;color:#0B1F3A">${esc(texto)}</pre>` }).catch(() => false);
        acciones.push(ok ? "correo de alarma enviado" : "no se pudo enviar el correo de alarma");
        if (ok) m.avisados.push(...nuevos);
      }
    }
    const res = { ...m, ok: !m.problemas.length, acciones, hora: new Date(ahora).toISOString(), origen };
    await ponerConfig(env, "vigilante", JSON.stringify(res));
    return res.ok ? "todo bien" : `${m.problemas.length} problemas`;
  } catch (e) { return "error: " + String((e && e.message) || e).slice(0, 80); }
}

async function vigilanteEstado(env) {
  try { const v = JSON.parse((await leerConfig(env, "vigilante")) || "null"); if (v) delete v.avisados; return v; } catch { return null; }
}
