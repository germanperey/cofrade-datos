// ---------- LICENCIA DEL GUION DE CADA PODCAST · 1 UF · MERCADO PAGO (regla 236, 11-12-2026) ----------
// Germán (11-12, 18:49): «que al apretar un botón puedan descargar todo el texto de todo el podcast, no el audio, solo el texto…
// pagando una UF», con un botón discreto «como copiar» que abre una ventana emergente. Decidió: se vende la licencia del guion
// por episodio (texto completo + fuentes + permiso para publicarlo citando a Cofrade News), en PDF con logo y fuentes; vende
// Destak EIRL con la cuenta actual de Mercado Pago; la boleta la emite él a mano en el SII (el Panel lista cada venta).
// Seguridad (igual que las suscripciones): el precio lo fija este programa (1 UF del día, nunca el navegador); el pago se
// confirma preguntándole a Mercado Pago con la llave (nunca se cree el regreso ni el aviso); la descarga exige la referencia
// secreta de la compra pagada.
const LIC_LOGO = "__LOGO_JPG__", LIC_LOGO_W = __LOGO_W__, LIC_LOGO_H = __LOGO_H__;
const LIC_REF = /^GL-[a-f0-9]{16}$/;
const LIC_PROG = /^[a-z]{2,12}$/, LIC_FECHA = /^\d{4}-\d{2}-\d{2}$/;
const LIC_EMAIL = /^[^\s@<>"']{1,64}@[^\s@<>"']{1,190}\.[a-z]{2,24}$/i;
const LIC_SQL = "CREATE TABLE IF NOT EXISTS licencias (ref TEXT PRIMARY KEY, creado TEXT NOT NULL, fecha TEXT NOT NULL, prog TEXT NOT NULL, idioma TEXT NOT NULL, titulo TEXT, email TEXT NOT NULL, uf REAL, monto INTEGER NOT NULL, estado TEXT DEFAULT 'creada', mp_pref TEXT, mp_pago TEXT, actualizado TEXT, descargas INTEGER DEFAULT 0)";

async function licTabla(env) { await env.DB.prepare(LIC_SQL).run(); }

// 1 UF del día (Banco Central, desde el pulso del sitio). Sin UF confiable no se vende: nunca se inventa un precio.
async function licPrecio(ctx) {
  const p = await pulso(ctx).catch(() => null);
  const uf = ((p && p.indicadores) || []).find((x) => x && x.clave === "uf" && typeof x.valor === "number");
  if (!uf || !(uf.valor > 20000 && uf.valor < 200000)) return null;
  return { uf: uf.valor, clp: Math.round(uf.valor), fecha: String(uf.fecha || "") };
}

async function licEpisodio(fecha, prog, idioma) {
  const r = await fetch(`${RADIO_REL}/radio-${fecha}/${prog}.${idioma}.json`, { redirect: "follow", cf: { cacheTtl: 600 } }).catch(() => null);
  if (!r || !r.ok) return null;
  try { return await r.json(); } catch { return null; }
}

// GET /podcast/licencia/precio
async function licPrecioR(ctx) {
  const pr = await licPrecio(ctx);
  return jsonR(pr ? { ok: true, ...pr } : { ok: false }, pr ? 200 : 503);
}

// POST /podcast/licencia {fecha, id, idioma, email}: crea la compra y devuelve el enlace de pago de Mercado Pago.
async function licCrear(req, env, ctx) {
  if (!ORIGEN_OK(req)) return jsonR({ ok: false, error: "Origen no permitido." }, 403);
  if (!mpActivo(env)) return jsonR({ ok: false, error: "La venta se abre en unos minutos." }, 503);
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  if (!(await bajoLimite(env, "lic:" + ip))) return jsonR({ ok: false, error: "Demasiados intentos seguidos. Espera un minuto." }, 429);
  let b = {};
  try { b = JSON.parse((await leerCuerpo(req, 4096)) || "{}"); } catch { b = {}; }
  const fecha = String(b.fecha || ""), prog = String(b.id || ""), idioma = b.idioma === "en" ? "en" : "es";
  const email = String(b.email || "").trim().toLowerCase();
  if (!LIC_FECHA.test(fecha) || !LIC_PROG.test(prog)) return jsonR({ ok: false, error: "Episodio no válido." }, 400);
  if (!LIC_EMAIL.test(email)) return jsonR({ ok: false, error: idioma === "en" ? "Check your email address." : "Revisa tu correo." }, 400);
  const ep = await licEpisodio(fecha, prog, idioma);
  if (!ep || !Array.isArray(ep.g) || !ep.g.length) return jsonR({ ok: false, error: "Ese episodio no está disponible." }, 404);
  const pr = await licPrecio(ctx);
  if (!pr) return jsonR({ ok: false, error: "Hoy no tenemos el valor de la UF confirmado; vuelve en un rato." }, 503);
  await licTabla(env);
  const ref = "GL-" + [...crypto.getRandomValues(new Uint8Array(8))].map((x) => x.toString(16).padStart(2, "0")).join("");
  const titulo = String(ep.t || prog).slice(0, 90), ahora = new Date().toISOString();
  await env.DB.prepare("INSERT INTO licencias (ref, creado, fecha, prog, idioma, titulo, email, uf, monto, estado, actualizado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'creada', ?)")
    .bind(ref, ahora, fecha, prog, idioma, titulo, email, pr.uf, pr.clp, ahora).run();
  const base = "https://www.cofrad.es";
  const pref = await mpPedir(env, "POST", "/checkout/preferences", {
    items: [{ id: `podcast-${prog}-${fecha}-${idioma}`, title: `Licencia del guion · ${titulo} · ${fecha}`.slice(0, 250), quantity: 1, currency_id: "CLP", unit_price: pr.clp,
      description: "Texto completo del podcast en PDF, con fuentes, y permiso para publicarlo citando a Cofrade News." }],
    payer: { email }, external_reference: ref, statement_descriptor: "COFRADE NEWS",
    back_urls: { success: `${base}/podcast/licencia/${ref}`, pending: `${base}/podcast/licencia/${ref}`, failure: `${base}/podcast/licencia/${ref}` },
    auto_return: "approved", notification_url: `${base}/mp/aviso`,
  }).catch(() => ({ ok: false }));
  const enlace = pref.ok && pref.j && (pref.j.init_point || "");
  if (!enlace || !DE_MP.test(enlace)) {
    await env.DB.prepare("UPDATE licencias SET estado = 'error', actualizado = ? WHERE ref = ?").bind(new Date().toISOString(), ref).run();
    return jsonR({ ok: false, error: "Mercado Pago no respondió. Intenta de nuevo en unos minutos." }, 502);
  }
  await env.DB.prepare("UPDATE licencias SET mp_pref = ?, estado = 'pendiente', actualizado = ? WHERE ref = ?").bind(String(pref.j.id || ""), new Date().toISOString(), ref).run();
  return jsonR({ ok: true, ref, enlace });
}

// Un pago de Mercado Pago (leído con la llave): si es de una licencia, aprobado, en pesos y por el monto pedido, queda pagada
// y se anota en «pagos» para la boleta. Devuelve la fila actualizada.
async function licAplicarPago(env, pago) {
  if (!pago || !LIC_REF.test(String(pago.external_reference || ""))) return null;
  await licTabla(env);
  const fila = await env.DB.prepare("SELECT * FROM licencias WHERE ref = ?").bind(String(pago.external_reference)).first();
  if (!fila) return null;
  const monto = Math.round(Number(pago.transaction_amount) || 0);
  const ok = pago.status === "approved" && String(pago.currency_id || "CLP") === "CLP" && monto >= fila.monto;
  const estado = ok ? "pagada" : pago.status === "rejected" || pago.status === "cancelled" ? "rechazada" : fila.estado === "pagada" ? "pagada" : "pendiente";
  await env.DB.prepare("UPDATE licencias SET estado = ?, mp_pago = ?, actualizado = ? WHERE ref = ?").bind(estado, String(pago.id || ""), new Date().toISOString(), fila.ref).run();
  if (ok) await env.DB.prepare("INSERT OR REPLACE INTO pagos (id, email, monto, fecha, estado, tipo, ref) VALUES (?, ?, ?, ?, ?, 'licencia', ?)")
    .bind(String(pago.id), fila.email, monto, String(pago.date_approved || pago.date_created || new Date().toISOString()), "approved", fila.ref).run();
  return { ...fila, estado, mp_pago: String(pago.id || "") };
}

// Aviso de Mercado Pago de tipo «payment» (desde procesarAvisoMP). Lanza error si hay que reintentar.
async function licAviso(env, id) {
  const r = await mpPedir(env, "GET", `/v1/payments/${encodeURIComponent(id)}`);
  if (r.status === 404) return;
  if (!r.ok) throw new Error("Mercado Pago " + r.status);
  await licAplicarPago(env, r.j);
}

// Al volver de Mercado Pago (o al recargar): se busca el pago de esta compra y se confirma con la llave.
async function licConfirmar(env, fila, pagoId) {
  if (!fila || fila.estado === "pagada" || !mpActivo(env)) return fila;
  if (pagoId && /^\d{1,20}$/.test(pagoId)) {
    const r = await mpPedir(env, "GET", `/v1/payments/${pagoId}`).catch(() => ({ ok: false }));
    if (r.ok && r.j && r.j.external_reference === fila.ref) return (await licAplicarPago(env, r.j)) || fila;
  }
  const s = await mpPedir(env, "GET", `/v1/payments/search?external_reference=${encodeURIComponent(fila.ref)}&sort=date_created&criteria=desc&limit=5`).catch(() => ({ ok: false }));
  const lista = (s.ok && s.j && s.j.results) || [];
  const mejor = lista.find((x) => x.status === "approved") || lista[0];
  return mejor ? (await licAplicarPago(env, mejor)) || fila : fila;
}

const LIC_TXT = {
  es: { tit: "Licencia del guion · Cofrade News", pagada: "Pago confirmado. Gracias.", desc: "Descargar el guion en PDF", pend: "Tu pago aún está en proceso. Esta página se actualiza sola; si pagaste en efectivo o por transferencia, puede tardar.",
    rech: "Mercado Pago rechazó el pago. Puedes volver al podcast e intentarlo de nuevo.", no: "No encontramos esa compra.", volver: "Volver a Cofrade News",
    cond: "Licencia de uso: puedes publicar este texto, completo o en parte, citando «Fuente: Cofrade News · Radio Cofradía (www.cofrad.es)». No incluye revenderlo ni atribuirlo a otro autor. Los datos y citas de terceros conservan los derechos de sus medios, listados en «Fuentes». Boleta: te llega a tu correo." },
  en: { tit: "Script licence · Cofrade News", pagada: "Payment confirmed. Thank you.", desc: "Download the script as PDF", pend: "Your payment is still being processed. This page refreshes by itself.",
    rech: "Mercado Pago declined the payment. You can go back to the podcast and try again.", no: "We could not find that purchase.", volver: "Back to Cofrade News",
    cond: "Licence: you may publish this text, in full or in part, crediting “Source: Cofrade News · Radio Cofradía (www.cofrad.es)”. It does not include reselling it or attributing it to another author. Third-party data and quotes keep their outlets' rights, listed under “Sources”. Your receipt will arrive by email." },
};

// GET /podcast/licencia/<ref>
async function licPagina(req, u, env, ref) {
  if (!env.DB || !LIC_REF.test(ref)) return html(marco({ titulo: "Cofrade News", descripcion: "", cuerpo: "<section><p>No encontramos esa compra.</p></section>", canonica: "/podcast" }), 404, { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" });
  await licTabla(env);
  let fila = await env.DB.prepare("SELECT * FROM licencias WHERE ref = ?").bind(ref).first();
  if (fila && fila.estado !== "pagada" && (await bajoLimite(env, "licv:" + (req.headers.get("CF-Connecting-IP") || "?"))))
    fila = await licConfirmar(env, fila, String(u.searchParams.get("payment_id") || u.searchParams.get("collection_id") || ""));
  const L = LIC_TXT[(fila && fila.idioma) === "en" ? "en" : "es"];
  let cuerpo;
  if (!fila) cuerpo = `<p>${L.no}</p>`;
  else if (fila.estado === "pagada")
    cuerpo = `<p style="font-size:1.1rem"><b>${L.pagada}</b></p><p>${esc(fila.titulo || fila.prog)} · ${esc(fila.fecha)} · ${fila.idioma === "en" ? "English" : "Español"}</p>
<p><a class="btn" href="/podcast/licencia/${ref}/guion.pdf" download>${L.desc}</a></p><p class="sub" style="font-size:.9rem;opacity:.85">${L.cond}</p>`;
  else if (fila.estado === "rechazada") cuerpo = `<p>${L.rech}</p>`;
  else cuerpo = `<p>${L.pend}</p><script>setTimeout(function(){location.reload()},15000)</script>`;
  return html(marco({ titulo: L.tit, descripcion: "", cuerpo: `<section style="border:0;max-width:640px"><h2>${L.tit}</h2>${cuerpo}<div class="acciones" style="margin-top:16px"><a class="btn linea" href="/">${L.volver}</a></div></section>`, canonica: "/podcast" }),
    fila ? 200 : 404, { "Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer" });
}

// GET /podcast/licencia/<ref>/guion.pdf
async function licPdf(req, env, ref) {
  if (!env.DB || !LIC_REF.test(ref)) return new Response("No encontrado", { status: 404 });
  await licTabla(env);
  const fila = await env.DB.prepare("SELECT * FROM licencias WHERE ref = ?").bind(ref).first();
  if (!fila || fila.estado !== "pagada") return new Response("Esta compra no está pagada.", { status: 403, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  if ((fila.descargas || 0) >= 30) return new Response("Límite de descargas alcanzado; escríbenos a hola@cofrad.es.", { status: 429, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  const ep = await licEpisodio(fila.fecha, fila.prog, fila.idioma);
  if (!ep) return new Response("El episodio no está disponible ahora; intenta en unos minutos.", { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  await env.DB.prepare("UPDATE licencias SET descargas = COALESCE(descargas, 0) + 1 WHERE ref = ?").bind(ref).run();
  const bytes = licArmarPdf(ep, fila);
  return new Response(bytes, { headers: { "Content-Type": "application/pdf", "Content-Disposition": `attachment; filename="cofrade-news-${fila.prog}-${fila.fecha}-${fila.idioma}.pdf"`,
    "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex" } });
}

// ---------- PDF propio (sin librerías): A4, Helvetica y Times de la norma PDF con WinAnsi, logo JPEG ----------
const LIC_WIN = { "€": 128, "‚": 130, "„": 132, "…": 133, "‘": 145, "’": 146, "“": 147, "”": 148, "•": 149, "–": 150, "—": 151, "™": 153 };
function licWin(s) {
  const out = [];
  const t = String(s).normalize("NFC").replace(/▲/g, "+").replace(/▼/g, "-").replace(/[−‒]/g, "-").replace(/→/g, "->").replace(/≈/g, "~")
    .replace(/≥/g, ">=").replace(/≤/g, "<=").replace(/[\u200b\ufe0f]/g, "");
  for (const ch of t) {
    const c = ch.codePointAt(0);
    if (LIC_WIN[ch]) out.push(LIC_WIN[ch]);
    else if (c >= 32 && c < 127) out.push(c);
    else if (c >= 160 && c <= 255) out.push(c);
    else if (c === 10 || c === 9) out.push(32);
    else out.push(63);   // «?» para lo que WinAnsi no tiene
  }
  return out;
}
function licEsc(bytes) { return bytes.map((b) => (b === 40 || b === 41 || b === 92 ? "\\" + String.fromCharCode(b) : b > 126 || b < 32 ? "\\" + b.toString(8).padStart(3, "0") : String.fromCharCode(b))).join(""); }
// Anchos aproximados de Helvetica (milésimas): suficiente para cortar líneas sin salirse del margen.
function licAncho(bytes, tam, negrita) {
  let w = 0;
  for (const b of bytes) {
    const c = String.fromCharCode(b);
    w += /[iljtf.,;:'!|I ]/.test(c) ? 280 : /[mwMW]/.test(c) ? 830 : /[A-Z]/.test(c) ? 680 : /[0-9]/.test(c) ? 556 : 540;
  }
  return w * tam / 1000 * (negrita ? 1.06 : 1);
}
function licCortar(texto, tam, negrita, ancho) {
  const palabras = String(texto).split(/\s+/).filter(Boolean), lineas = [];
  let act = "";
  for (const p of palabras) {
    const prueba = act ? act + " " + p : p;
    if (act && licAncho(licWin(prueba), tam, negrita) > ancho) { lineas.push(act); act = p; } else act = prueba;
  }
  if (act) lineas.push(act);
  return lineas;
}
function licArmarPdf(ep, fila) {
  const en = fila.idioma === "en", W = 595, H = 842, M = 56, ANCHO = W - 2 * M;
  const T = en ? { lic: "Licence", de: "for", fuentes: "Sources", pag: "page", cita: "Credit when publishing: “Source: Cofrade News · Radio Cofradía (www.cofrad.es)”.",
    cond: "This licence allows publishing this text, in full or in part, with the credit above. It does not allow reselling it or attributing it to another author. Third-party data and quotes keep their outlets' rights (see Sources).", hosts: { P: "Paloma", L: "Lorenzo" } }
    : { lic: "Licencia", de: "a nombre de", fuentes: "Fuentes", pag: "página", cita: "Cita al publicar: «Fuente: Cofrade News · Radio Cofradía (www.cofrad.es)».",
      cond: "Esta licencia permite publicar este texto, completo o en parte, con la cita indicada. No permite revenderlo ni atribuirlo a otro autor. Los datos y citas de terceros conservan los derechos de sus medios (ver Fuentes).", hosts: { P: "Paloma", L: "Lorenzo" } };
  const paginas = [];
  let ops = [], y = H - M;
  const nueva = () => { paginas.push(ops); ops = []; y = H - M; };
  const texto = (s, x, yy, fuente, tam, color) => { ops.push(`BT ${color || "0.10 0.10 0.12"} rg /${fuente} ${tam} Tf ${x.toFixed(1)} ${yy.toFixed(1)} Td (${licEsc(licWin(s))}) Tj ET`); };
  const parrafo = (s, fuente, tam, inter, color, sangria = 0) => {
    for (const l of licCortar(s, tam, fuente !== "F1", ANCHO - sangria)) {
      if (y < M + 30) nueva();
      texto(l, M + sangria, y, fuente, tam, color); y -= inter;
    }
  };
  // Cabecera
  if (LIC_LOGO) ops.push(`q 46 0 0 46 ${M} ${H - M - 40} cm /Im1 Do Q`);
  texto("Cofrade News · Radio Cofradía", M + 58, H - M - 14, "F2", 15, "0.04 0.12 0.23");
  texto(`${ep.k || ""}`.slice(0, 80), M + 58, H - M - 32, "F1", 9.5, "0.54 0.39 0.09");
  y = H - M - 70;
  parrafo(String(ep.t || fila.titulo || fila.prog), "F3", 20, 24, "0.04 0.12 0.23");
  parrafo(`${fila.fecha} · ${en ? "English" : "Español"} · ${Math.round((ep.seg || 0) / 60)} min`, "F1", 10, 14, "0.35 0.35 0.38");
  y -= 6;
  ops.push(`0.79 0.63 0.29 RG 0.8 w ${M} ${y + 4} m ${W - M} ${y + 4} l S`); y -= 12;
  parrafo(`${T.lic} ${fila.ref} ${T.de} ${fila.email}`, "F2", 9.5, 13, "0.54 0.39 0.09");
  parrafo(T.cita, "F1", 9.5, 13);
  parrafo(T.cond, "F1", 9, 12, "0.35 0.35 0.38");
  y -= 10;
  // Guion
  for (const g of ep.g || []) {
    const quien = T.hosts[g.q] || g.q || "";
    if (y < M + 40) nueva();
    parrafo(`${quien}: ${String(g.t || "")}`, "F1", 10.5, 14.5);
    y -= 4;
  }
  // Fuentes
  if ((ep.f || []).length) {
    y -= 10; if (y < M + 60) nueva();
    parrafo(T.fuentes, "F2", 12, 16, "0.04 0.12 0.23");
    for (const f of ep.f) parrafo("• " + (Array.isArray(f) ? f.filter(Boolean).join(" — ") : String(f)), "F1", 9, 12, "0.25 0.25 0.28", 6);
  }
  paginas.push(ops);
  // Objetos
  const objs = [];
  const add = (s) => { objs.push(s); return objs.length; };
  const catalogo = add(null), arbol = add(null);
  const f1 = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>");
  const f2 = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");
  const f3 = add("<< /Type /Font /Subtype /Type1 /BaseFont /Times-Bold /Encoding /WinAnsiEncoding >>");
  let im = 0, logo = null;
  if (LIC_LOGO) { logo = Uint8Array.from(atob(LIC_LOGO), (c) => c.charCodeAt(0)); im = add({ bin: logo }); }
  const recursos = `<< /Font << /F1 ${f1} 0 R /F2 ${f2} 0 R /F3 ${f3} 0 R >>${im ? ` /XObject << /Im1 ${im} 0 R >>` : ""} >>`;
  const hijos = [];
  paginas.forEach((p, i) => {
    const pie = `BT 0.45 0.45 0.48 rg /F1 8 Tf ${M} 28 Td (${licEsc(licWin(`www.cofrad.es · ${T.lic} ${fila.ref} · ${T.pag} ${i + 1}/${paginas.length}`))}) Tj ET`;
    const cont = p.concat([pie]).join("\n");
    const c = add({ flujo: cont });
    hijos.push(add(`<< /Type /Page /Parent ${arbol} 0 R /MediaBox [0 0 ${W} ${H}] /Resources ${recursos} /Contents ${c} 0 R >>`));
  });
  objs[catalogo - 1] = `<< /Type /Catalog /Pages ${arbol} 0 R >>`;
  objs[arbol - 1] = `<< /Type /Pages /Kids [${hijos.map((h) => h + " 0 R").join(" ")}] /Count ${hijos.length} >>`;
  const partes = [], enc = (s) => Uint8Array.from(s, (c) => c.charCodeAt(0) & 255);
  let largo = 0;
  const pon = (u8) => { partes.push(u8); largo += u8.length; };
  pon(enc("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n"));
  const xref = [];
  objs.forEach((o, i) => {
    xref.push(largo);
    if (o && o.bin) {
      pon(enc(`${i + 1} 0 obj\n<< /Type /XObject /Subtype /Image /Width ${LIC_LOGO_W} /Height ${LIC_LOGO_H} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${o.bin.length} >>\nstream\n`));
      pon(o.bin); pon(enc("\nendstream\nendobj\n"));
    } else if (o && o.flujo !== undefined) {
      const b = enc(o.flujo);
      pon(enc(`${i + 1} 0 obj\n<< /Length ${b.length} >>\nstream\n`)); pon(b); pon(enc("\nendstream\nendobj\n"));
    } else pon(enc(`${i + 1} 0 obj\n${o}\nendobj\n`));
  });
  const inicioXref = largo;
  pon(enc(`xref\n0 ${objs.length + 1}\n0000000000 65535 f \n` + xref.map((o) => String(o).padStart(10, "0") + " 00000 n \n").join("")
    + `trailer\n<< /Size ${objs.length + 1} /Root ${catalogo} 0 R >>\nstartxref\n${inicioXref}\n%%EOF\n`));
  const todo = new Uint8Array(largo);
  let o = 0;
  for (const p of partes) { todo.set(p, o); o += p.length; }
  return todo;
}

// Panel: ventas de licencias (para emitir cada boleta a mano en el SII).
async function licPanel(env) {
  if (!env.DB) return "";
  try { await licTabla(env); } catch { return ""; }
  const filas = (await env.DB.prepare("SELECT ref, actualizado, email, titulo, fecha, idioma, monto, estado, mp_pago, descargas FROM licencias WHERE estado IN ('pagada', 'pendiente') ORDER BY actualizado DESC LIMIT 100").all().catch(() => ({ results: [] }))).results || [];
  const pagadas = filas.filter((x) => x.estado === "pagada");
  const total = pagadas.reduce((s, x) => s + (x.monto || 0), 0);
  return `<section id="licencias-podcast"><h3>Licencias del guion del Podcast (1 UF)</h3>
<p class="sub">Cada venta pagada necesita su boleta: emítela en el SII con el email, el monto y el N° de Mercado Pago. Vendidas: <b>${pagadas.length}</b> · Total: <b>${pesos(total)}</b>.</p>
${filas.length ? `<div class="tabla"><table><thead><tr><th>Fecha</th><th>Email</th><th>Episodio</th><th>Monto</th><th>Estado</th><th>N° Mercado Pago</th><th>Descargas</th></tr></thead><tbody>${filas.map((x) =>
  `<tr><td>${esc(String(x.actualizado).slice(0, 10))}</td><td>${esc(x.email)}</td><td>${esc(x.titulo || "")} · ${esc(x.fecha)} · ${esc(x.idioma)}</td><td>${pesos(x.monto)}</td><td>${esc(x.estado)}</td><td>${esc(x.mp_pago || "")}</td><td>${num(x.descargas || 0, 0)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="aviso">Aún no hay ventas.</p>`}</section>`;
}
