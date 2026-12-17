// ═══ 10-12-2026 · Reglas 182 y 183 · Auspicia Cofrade News, Invita a un cofrade y páginas de confianza ═══════════════════════════════
// Germán: «comencemos por incorporar la Página «Auspicia Cofrade News» (/auspicia)... también «Invita a un cofrade» (cuyo premio será un
// mes gratis al Dashboard, una vez inaugurado), también agrega "Entrar a Google Noticias y a los buscadores con IA"».
// · /auspicia: las cifras de la audiencia salen EN VIVO del contador propio (sin cookies ni datos personales), cada una con su período;
//   los 3 niveles (UF 25, UF 7 y UF 3 al mes + IVA; precios vigentes desde el 11-12-2026, reglas 243 y 244) con su equivalente en pesos con la UF del día; el muro
//   editorial y el contrato tipo (/auspicia/contrato, imprimible). El botón abre el formulario de contacto que ya existe (Publicite aquí).
// · Invita a un cofrade: cada lector confirmado tiene su enlace www.cofrad.es/?r=<código> (va al pie del correo de las 7:00). Cuando 3
//   personas DISTINTAS confirman su correo desde ese enlace, el sistema le regala solo 1 mes del Dashboard Financiero (desde la
//   inauguración del 15-12-2026) y le avisa por correo; con 10, queda como Embajador. Quien invita nunca ve los correos de sus invitados.
// · Quiénes somos y Política editorial: las páginas de transparencia que Google Noticias y los buscadores con IA revisan.
const AUSPICIO = {
  niveles: [
    // 10-12-2026 22:01 (regla 195, Germán: «Modificar precios de Anunciantes»): Principal UF 20 al mes con contrato de 12 meses;
    // Sección UF 6 al mes, o UF 5 al mes con contrato de 6 meses; Carrusel UF 3 al mes, o UF 2,5 al mes con contrato de 6 meses.
    // uf = mes a mes · uf6 = precio por mes con contrato de 6 meses (null si no aplica) · meses = plazo mínimo del plan
    // 11-12-2026 23:17 (regla 243, Germán: «Modifica la publicidad de UF20 por UF25»): Patrocinador Principal UF 25 al mes.
    { id: "principal", nombre: "Patrocinador Principal", uf: 25, uf6: null, meses: 12, cupos: 1, lema: "«Cofrade News, presentado por…» · Exclusivo",
      que: ["Exclusividad total: único patrocinador principal y ninguna marca de su rubro en todo Cofrade News", "Tu marca en la cabecera de la edición diaria y del correo de las 7:00", "Mención al inicio del audio del resumen diario", "Logo en la portada de www.cofrad.es", "Informe mensual de vistas y clics"] },
    // 11-12-2026 23:24 (regla 244, Germán): Patrocinador de Sección UF 7 al mes, o UF 5,5 al mes con contrato de 6 meses.
    { id: "seccion", nombre: "Patrocinador de Sección", uf: 7, uf6: 5.5, meses: 1, cupos: 8,   // 10-12-2026 22:22: 8 cupos (Germán)
      lema: "Exclusivo por rubro",
      que: ["Tu marca en una sección a elección (Economía, Mar y Mareas, Turismo, Deportes…)", "Exclusividad de rubro: ningún competidor en esa sección", "Informe mensual de vistas y clics"] },
    { id: "carrusel", nombre: "Aviso en carrusel", uf: 3, uf6: 2.5, meses: 1, cupos: 0, lema: "Para empezar",
      que: ["Tu aviso en el carrusel de marcas de todas las páginas", "Enlace directo a tu sitio o WhatsApp", "Informe mensual de clics"] },
  ],
  congelaMeses: 12, inaugura: "2026-12-15",
};
// 10-12-2026 (regla 189, Germán: «junto con poder modificar o editar los Precios de los Auspicios»): los precios y cupos se editan en el
// Panel y se guardan en la base (config «auspicio_precios»). AUSPICIO queda como valor de fábrica. Lo leen /auspicia, el contrato tipo,
// la tarjeta «Publicite aquí» de la portada y el CRM. Los contratos ya firmados guardan su propio monto y no cambian.
let AUS_CACHE = null, AUS_CACHE_T = 0;
async function preciosAuspicio(env) {
  if (AUS_CACHE && Date.now() - AUS_CACHE_T < 60000) return AUS_CACHE;
  let g = {};
  try { const r = env && env.DB ? await env.DB.prepare("SELECT valor FROM config WHERE clave = 'auspicio_precios'").first() : null; g = r && r.valor ? JSON.parse(r.valor) : {}; } catch { g = {}; }
  const ok = (v, min, max) => (Number.isFinite(Number(v)) && Number(v) >= min && Number(v) <= max ? Number(v) : null);
  const A = { ...AUSPICIO, niveles: AUSPICIO.niveles.map((n) => { const x = (g.niveles || {})[n.id] || {}; const uf = ok(x.uf, 0.1, 1000), cupos = ok(x.cupos, 0, 99), me = ok(x.meses, 1, 36);
    const uf6 = "uf6" in x ? (x.uf6 === null ? null : ok(x.uf6, 0.1, 1000)) : n.uf6;   // regla 195: precio con contrato de 6 meses (vacío = no se ofrece)
    return { ...n, uf: uf === null ? n.uf : uf, uf6: uf6 === undefined ? n.uf6 : uf6, meses: me === null ? n.meses : Math.round(me), cupos: cupos === null ? n.cupos : Math.round(cupos) }; }) };
  const cm = ok(g.congelaMeses, 0, 60);
  if (cm !== null) A.congelaMeses = Math.round(cm);
  A.editado = g.editado || "";
  AUS_CACHE = A; AUS_CACHE_T = Date.now();
  return A;
}
const ufTxt = (v) => String(v).replace(".", ",");
// 11-12-2026 23:03 (regla 242, Germán: «En el Newsletter dice que la publicidad en el carrusel cuesta UF1 y debería decir UF3... Corregir
// URGENTE!!»): el aviso propio «Publicite su empresa aquí» del carrusel lo escribe el generador de la edición con un precio fijo viejo.
// Al servir cualquier edición (también las pasadas) el sitio pone el precio vigente del plan «Aviso en carrusel» del Panel (regla 189).
// 17-12-2026 (regla 381, Germán eligió «Todas las tarifas»): el aviso muestra los 3 planes con sus precios con contrato, + IVA. El precio
// del carrusel sigue en <span class="pp-c"> (lo lee el Vigía, regla 242); los demás van en pp-u. Estilos en línea: la edición no trae CSS
// para estas filas. herramientas/ajustes_dia.py (tarifas_pub) arma EXACTAMENTE lo mismo para el correo, el PDF y Telegram.
const TARIFAS_PUB = [["carrusel", "Carrusel"], ["seccion", "Sección"], ["principal", "Principal"]];
function tarifasPub(A) {
  const N = (A && A.niveles) || AUSPICIO.niveles, filas = [], voz = [];
  for (const [id, corto] of TARIFAS_PUB) {
    const n = N.find((x) => x.id === id);
    if (!n || !Number.isFinite(n.uf)) continue;
    const extra = Number.isFinite(n.uf6) ? `o UF ${ufTxt(n.uf6)} con 6 meses` : n.meses > 1 ? `con contrato de ${n.meses} meses` : "";
    filas.push(`<span class="pp-f" data-plan="${id}" style="display:block;margin:0 0 4px;line-height:1.15;white-space:nowrap"><span class="pp-n" style="font-size:12px;font-weight:600;opacity:.9">${corto}</span> `
      + `<span class="${id === "carrusel" ? "pp-c" : "pp-u"}" style="font-size:19px;font-weight:800">UF ${ufTxt(n.uf)}</span><span class="pp-p" style="font-size:12px">/mes</span>`
      + (extra ? `<span class="pp-d" style="display:block;font-size:11px;opacity:.82">${extra}</span>` : "") + `</span>`);
    voz.push(`${n.nombre} UF ${ufTxt(n.uf)} al mes${extra ? " " + extra : ""}`);
  }
  if (!filas.length) return null;
  const ver = TARIFAS_PUB.map(([id]) => { const n = N.find((x) => x.id === id) || {}; return [n.uf, n.uf6, n.meses].join("-"); }).join("-").replace(/[^\w-]/g, "p");
  return { ver, html: filas.join("") + `<span class="pp-iva" style="display:block;font-size:11px;opacity:.82;margin-top:2px">Valores + IVA</span>`,
    aria: `Tarifas + IVA: ${voz.join("; ")}` };
}
function precioCarrusel(A) {
  const n = ((A && A.niveles) || AUSPICIO.niveles).find((x) => x.id === "carrusel"), uf = n && Number.isFinite(n.uf) ? ufTxt(n.uf) : "";
  const t = tarifasPub(A);
  return {
    uf: t ? "t" + t.ver : uf,   // etiqueta de caché de la edición: cambia si cambia cualquier precio
    precio: { element(e) {
      if (t) { e.setAttribute("aria-label", t.aria); e.setAttribute("style", "text-align:left"); e.setInnerContent(t.html, { html: true }); }
      else if (uf) e.setAttribute("aria-label", `Tarifa: UF ${uf} /mes`);
    } },
    cifra: { element(e) { if (!t && uf) e.setInnerContent(`UF ${uf}`); } },
  };
}
// Regla 195: el precio más bajo de los planes (lo que muestra «desde UF …») y el plazo de cada plan, en palabras
const ufDesde = (A) => Math.min(...A.niveles.flatMap((n) => [n.uf, n.uf6].filter((v) => Number.isFinite(v))));
const plazoTxt = (n) => n.meses > 1 ? `Contrato de ${n.meses} meses` : (n.uf6 ? "Mes a mes, o 6 meses con precio rebajado" : "Mes a mes");
const INVITA_META = 3, INVITA_EMBAJADOR = 10, INVITA_DIAS = 30;
const masDiasC = (f, n) => new Date(Date.parse(f + "T12:00:00Z") + n * 86400000).toISOString().slice(0, 10);
const pesosAus = (n) => "$" + Math.round(n).toLocaleString("es-CL");
const milesCL = (n) => Number(n || 0).toLocaleString("es-CL");

// ---------- cifras en vivo (guardadas 30 minutos en el borde: la página no gasta la base en cada visita) ----------
async function cifrasAuspicio(env, ctx) {
  const clave = new Request("https://cache.cofrad.es/auspicia-cifras-v2"), c = caches.default;
  const g = await c.match(clave);
  if (g) return g.json();
  env = envPanel(env, ctx, false);   // regla 285: la caché del borde es por centro de datos; con la del Panel (memoria + tabla panel_memo) se calcula 1 vez por hora
  const hoy = fechaChile(), d30 = masDiasC(hoy, -29), q = (sql, ...b) => env.DB.prepare(sql).bind(...b).first().catch(() => null);
  const [dias, vistas, chile, lect, inst, primera] = env.DB ? await Promise.all([
    q("SELECT COUNT(*) AS d, COALESCE(SUM(u), 0) AS s, COALESCE(MAX(u), 0) AS mx FROM (SELECT fecha, COUNT(DISTINCT visitante) AS u FROM visitas WHERE fecha >= ? GROUP BY fecha)", d30),
    q("SELECT COALESCE(SUM(n), 0) AS n FROM vistas WHERE fecha >= ? AND zona IN ('portada', 'diario')", d30),
    q("SELECT COUNT(*) AS t, SUM(pais = 'CL') AS cl FROM visitas WHERE fecha >= ?", d30),
    q("SELECT COUNT(*) AS n FROM lectores WHERE confirmado IS NOT NULL"),
    q("SELECT COALESCE(SUM(n), 0) AS n FROM instalaciones WHERE evento = 'instalada'"),
    q("SELECT MIN(fecha) AS f FROM visitas"),
  ]) : [];
  // 13-12-2026 · Punto 12 (Germán, 02:55: «Implementa los puntos pendientes... 12»): kit para auspiciadores con cifras reales. Además de lo
  // anterior, las cifras de calidad que interesan a una marca, sin datos personales: personas reales por día (aparatos que corrieron el
  // código de la página, sin robots), qué parte vuelve en menos de una semana y cuánto se lee Economía y Política (segundos por vista).
  const d7 = masDiasC(hoy, -7), [reales, vuelve, lee] = env.DB ? await Promise.all([
    q("SELECT COUNT(*) AS d, COALESCE(SUM(n), 0) AS s FROM (SELECT fecha, SUM(n) AS n FROM eventos WHERE nombre IN ('vuelta_nuevo','vuelta_1d','vuelta_2a7d','vuelta_8a30d','vuelta_mas30d') AND fecha >= ? AND fecha < ? GROUP BY fecha)", d30, hoy),
    q("SELECT COALESCE(SUM(CASE WHEN nombre IN ('vuelta_1d','vuelta_2a7d') THEN n ELSE 0 END), 0) AS v, COALESCE(SUM(n), 0) AS t FROM eventos WHERE nombre IN ('vuelta_nuevo','vuelta_1d','vuelta_2a7d','vuelta_8a30d','vuelta_mas30d') AND fecha >= ? AND fecha < ?", d30, hoy),
    q("SELECT COALESCE(SUM(segundos), 0) AS s, COALESCE(SUM(vistas), 0) AS v FROM lectura WHERE fecha >= ? AND seccion IN ('economia', 'politica')", d30),
  ]) : [];
  void d7;
  const r = { hoy, desde: d30, dias: (dias && dias.d) || 0, promedio: dias && dias.d ? Math.round(dias.s / dias.d) : 0, maximo: (dias && dias.mx) || 0,
    vistas: (vistas && vistas.n) || 0, pctChile: chile && chile.t ? Math.round((chile.cl / chile.t) * 100) : 0, lectores: (lect && lect.n) || 0,
    instalaciones: (inst && inst.n) || 0, desdeConteo: (primera && primera.f) || "",
    reales: reales && reales.d ? Math.round(reales.s / reales.d) : 0, diasReales: (reales && reales.d) || 0,
    vuelven: vuelve && vuelve.t >= 30 ? Math.round((vuelve.v / vuelve.t) * 100) : 0,
    segLectura: lee && lee.v >= 30 ? Math.round(lee.s / lee.v) : 0 };
  if (ctx) ctx.waitUntil(c.put(clave, new Response(JSON.stringify(r), { headers: { "Cache-Control": "public, max-age=1800" } })));
  return r;
}
async function ufDelDia(ctx, env) {
  try { const p = await pulso(ctx, env); const u = ((p && p.indicadores) || []).find((x) => x.clave === "uf"); return u && u.valor > 1000 ? { v: Number(u.valor), f: u.fecha } : null; } catch { return null; }
}
const CRECER_CSS = `<style>.aus-cifras{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}.aus-cifras div{padding:16px;border:1px solid var(--linea);border-radius:14px;background:var(--card)}
.aus-cifras b{display:block;font:600 clamp(26px,5vw,34px)/1.1 var(--serif);color:var(--tinta)}.aus-cifras span{font-size:14px;color:var(--gris)}
.aus-niv{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px;margin:18px 0}.aus-niv article{position:relative;padding:22px 20px;border:1px solid var(--linea);border-radius:18px;background:var(--card);display:flex;flex-direction:column}
.aus-niv article.top{border:2px solid var(--oro);box-shadow:0 10px 30px rgba(184,137,43,.16)}.aus-niv h3{margin:0 0 4px;font:600 23px/1.2 var(--serif)}.aus-niv .lema{color:var(--oro-t);font-weight:600;font-size:14px;margin:0 0 12px}
.aus-niv .monto{font:600 34px/1 var(--serif)}.aus-niv .monto small{font:15px var(--sans);color:var(--gris)}.aus-niv .clp{font-size:14px;color:var(--gris);margin:4px 0 12px}.aus-niv .plazo{font-size:14.5px;line-height:1.45;margin:0 0 12px;padding:8px 10px;border-radius:10px;background:var(--fondo-suave,rgba(176,137,46,.08));color:var(--tinta)}
.aus-niv ul{margin:0 0 16px;padding-left:20px;flex:1}.aus-niv li{margin:0 0 6px}.aus-niv .cupo{position:absolute;top:14px;right:14px;font-size:12px;font-weight:700;background:rgba(184,137,43,.15);color:var(--oro-t);padding:4px 10px;border-radius:999px}
.aus-muro{padding:18px 20px;border-left:4px solid var(--oro);background:var(--card);border-radius:0 14px 14px 0;margin:18px 0}.aus-muro li{margin:0 0 6px}
.inv-barra{height:14px;border-radius:999px;background:var(--linea);overflow:hidden;margin:10px 0 6px}.inv-barra i{display:block;height:100%;background:linear-gradient(90deg,#C9A14A,#E2BE6A);border-radius:999px}
.inv-pasos{counter-reset:p;list-style:none;padding:0;display:grid;gap:12px;margin:18px 0}.inv-pasos li{counter-increment:p;position:relative;padding:14px 16px 14px 58px;border:1px solid var(--linea);border-radius:14px;background:var(--card)}
.inv-pasos li::before{content:counter(p);position:absolute;left:14px;top:12px;width:32px;height:32px;border-radius:50%;background:var(--oro);color:#1A1406;font-weight:700;display:flex;align-items:center;justify-content:center}
.inv-form{display:flex;flex-wrap:wrap;gap:10px;max-width:560px}.inv-form input{flex:1 1 220px;min-height:48px;padding:0 16px;border-radius:999px;border:1px solid var(--linea);font:16px var(--sans);background:var(--card);color:var(--tinta)}
.doc-legal h2{font:600 22px/1.3 var(--serif);margin:28px 0 8px}.doc-legal p,.doc-legal li{max-width:46em}.doc-legal .firma{display:grid;grid-template-columns:1fr 1fr;gap:40px;margin-top:60px}.doc-legal .firma div{border-top:1px solid var(--tinta);padding-top:8px;font-size:14px}
@media print{.cab,.pie,#marcas,.no-imprimir,.cn-al-btn,button{display:none!important}body{background:#fff;color:#000;font-size:12pt}.doc-legal{max-width:none}}</style>`;

async function paginaAuspicia(env, ctx) {
  const [c, uf, AUSPICIO] = await Promise.all([cifrasAuspicio(env, ctx).catch(() => null), ufDelDia(ctx, env), preciosAuspicio(env)]);   // regla 189: precios del Panel
  const per = c && c.dias ? `del ${c.desde.split("-").reverse().join("-")} al ${c.hoy.split("-").reverse().join("-")}` : "";
  const tarjetas = c ? [[c.reales, milesCL(c.reales || 0), `personas reales al día, sin robots (promedio de ${c.diasReales} días)`],
    [c.vuelven, (c.vuelven || 0) + " %", "de las visitas son de lectores que volvieron en menos de una semana"],
    [c.segLectura, (c.segLectura || 0) + " s", "de lectura por vista en Economía y Política: se lee, no se hojea"],
    [5, "5", "idiomas: español, inglés, portugués, francés y alemán"],
    [c.vistas, milesCL(c.vistas), "visitas a la portada y a las ediciones en 30 días"],
    [c.pctChile, c.pctChile + " %", "de las visitas llega desde Chile"], [c.lectores, milesCL(c.lectores), "suscriptores con su correo verificado"],
    [c.instalaciones, milesCL(c.instalaciones), "instalaciones de la app en teléfonos y computadores"]].filter((x) => x[0] > 0) : [];   // una cifra en cero no se muestra
  const cifras = `<div class="aus-cifras">${tarjetas.map((x) => `<div><b>${x[1]}</b><span>${x[2]}</span></div>`).join("")}
<div><b>~1.200</b><span>socios de la Cofradía, la comunidad de oficiales navales que la impulsa</span></div></div>
${tarjetas.length ? `<p class="sub">Cifras en vivo del contador propio de Cofrade News${per ? " " + per : ""}: sin cookies, sin datos personales y descontando robots y vistas previas. Se actualizan cada 30 minutos.</p>` : ""}`;
  const niveles = AUSPICIO.niveles.map((n, i) => `<article class="${i === 0 ? "top" : ""}">${n.cupos ? `<span class="cupo">${n.cupos === 1 ? "1 cupo" : n.cupos + " cupos"}</span>` : ""}<h3>${esc(n.nombre)}</h3><p class="lema">${esc(n.lema)}</p>
<div class="monto">UF ${ufTxt(n.uf)} <small>al mes + IVA</small></div><p class="clp">${uf ? `≈ ${pesosAus(n.uf * uf.v)} + IVA con la UF del ${uf.f.split("-").reverse().join("-")} (${pesosAus(uf.v)})` : "Se factura en UF del día de emisión"}</p>
<p class="plazo"><b>${esc(plazoTxt(n))}</b>${n.uf6 ? `<br>Con contrato de 6 meses: <b>UF ${ufTxt(n.uf6)} al mes + IVA</b>${uf ? ` (≈ ${pesosAus(n.uf6 * uf.v)})` : ""}` : ""}</p>
<ul>${n.que.map((x) => `<li>${esc(x)}</li>`).join("")}</ul><button type="button" class="btn ${i === 0 ? "oro" : "linea"} pub-abrir" data-interes="Auspicio · ${esc(n.nombre)}" aria-haspopup="dialog">Quiero este plan</button></article>`).join("");
  const cuerpo = `${CRECER_CSS}<section style="border:0;padding-top:30px"><span class="kicker">Auspicia Cofrade News · Patrocinadores Fundadores</span>
<h1 class="titulo-lujo">Tu marca cada mañana frente a quienes deciden</h1>
<p class="lede">Cofrade News es el diario de la mañana de Chile, gratuito, con cada dato verificado y su fuente. Lo leen ejecutivos, oficiales navales, profesionales e inversionistas que necesitan entender en minutos lo que mueve la economía, la política y el mar.</p>
${cifras}
<p class="aus-kit"><button type="button" class="btn linea" onclick="window.print()">Descargar el kit de medios (PDF)</button> <small>Se arma con las cifras de hoy: elige «Guardar como PDF» al imprimir.</small></p>
<style>.aus-kit{margin:4px 0 22px}.aus-kit small{color:var(--gris);margin-left:6px}@media print{header,footer,nav,.aus-kit,.pub-abrir,.cn-volverm,.cn-subir,#cnSubirP{display:none!important}body{background:#fff}.aus-niv article{break-inside:avoid}}</style>
<h2 class="titulo-lujo" style="margin-top:34px">Tres formas de auspiciar</h2>
<p class="sub">Precio de fundador congelado por ${AUSPICIO.congelaMeses} meses · factura electrónica de Destak E.I.R.L., pago a 30 días.</p>
<div class="aus-niv">${niveles}</div>
<h2 class="titulo-lujo" style="margin-top:30px">Muro editorial: lo que nunca se vende</h2>
<div class="aus-muro"><ul>
<li>El contenido auspiciado siempre va rotulado como tal.</li>
<li>Un auspiciador no patrocina la sección que informa sobre su propio sector el día en que hay una noticia sobre él.</li>
<li>Ningún auspiciador supera el 40 % de los ingresos: así nadie decide lo que se publica.</li>
<li>De los lectores solo se entregan cifras agregadas (Ley 21.719). Nunca correos ni listas.</li>
<li>Si un mes no se entregan las visitas comprometidas, el mes siguiente va sin costo.</li></ul></div>
<div class="acciones no-imprimir" style="margin:22px 0 8px"><button type="button" class="btn oro pub-abrir" data-interes="Auspicio · Conversemos" aria-haspopup="dialog">Conversemos</button><a class="btn linea" href="/auspicia/contrato">Ver el contrato tipo</a><a class="btn linea" href="/politica-editorial">Política editorial</a></div>
<p class="sub">¿Prefieres escribir? ${CORREO_HOLA}. Respondemos en un día hábil.</p></section>`;
  return html(marco({ titulo: "Auspicia Cofrade News · Planes y audiencia en vivo", descripcion: `Auspicia el diario de la mañana de Chile: audiencia medida en vivo, 3 planes desde UF ${ufTxt(ufDesde(AUSPICIO))} al mes y muro editorial.`, cuerpo, canonica: "/auspicia" }), 200,
    { "Cache-Control": "public, max-age=60" });
}

async function paginaContratoAuspicio(ctx, env) {
  const [uf, AUSPICIO] = await Promise.all([ufDelDia(ctx, env), preciosAuspicio(env)]);   // regla 189: precios del Panel
  const tabla = AUSPICIO.niveles.map((n) => `<li><b>${esc(n.nombre)}</b>: UF ${ufTxt(n.uf)} mensuales más IVA${uf ? ` (≈ ${pesosAus(n.uf * uf.v)} con la UF del ${uf.f.split("-").reverse().join("-")})` : ""}${n.meses > 1 ? `, con contrato de ${n.meses} meses` : ""}${n.uf6 ? `; con contrato de 6 meses, UF ${ufTxt(n.uf6)} mensuales más IVA` : ""}.</li>`).join("");
  const plazos = AUSPICIO.niveles.map((n) => `«${esc(n.nombre)}»: ${n.meses > 1 ? `${n.meses} meses` : n.uf6 ? "mes a mes, o 6 meses con el precio rebajado" : "mes a mes"}`).join("; ");
  const cuerpo = `${CRECER_CSS}<section class="doc-legal" style="border:0;padding-top:30px"><span class="kicker">Contrato tipo · referencial</span>
<h1 class="titulo-lujo">Contrato de auspicio publicitario de Cofrade News</h1>
<p class="sub no-imprimir">Modelo de referencia para conversar las condiciones. No es asesoría legal: revísalo con tu abogado antes de firmar. <button type="button" class="btn linea" onclick="window.print()">Imprimir o guardar en PDF</button></p>
<p>En Santiago de Chile, a ____ de ______________ de 20___, entre <b>Destak E.I.R.L.</b>, editora de Cofrade News (www.cofrad.es), en adelante «la Editora», y <b>______________________________</b>, RUT ______________, representada por ______________________________, en adelante «el Auspiciador», se acuerda lo siguiente:</p>
<h2>Primero. Objeto</h2><p>El Auspiciador contrata la difusión de su marca en Cofrade News en el nivel que se indica en la cláusula segunda. La Editora conserva siempre el control editorial de los contenidos.</p>
<h2>Segundo. Nivel y precio</h2><p>Nivel contratado: ______________________________. Precios de referencia vigentes:</p><ul>${tabla}</ul>
<p>El precio se expresa en Unidades de Fomento y se factura en pesos con el valor de la UF del día de emisión de la factura. El precio de fundador queda congelado durante ${AUSPICIO.congelaMeses} meses desde la firma.</p>
<h2>Tercero. Plazo</h2><p>Plazo según el nivel (${plazos}). Plazo contratado: ____ meses desde el ____ de ______________ de 20___. El contrato se renueva por períodos iguales si ninguna de las partes avisa lo contrario por escrito con 30 días de anticipación al vencimiento.</p>
<h2>Cuarto. Facturación y pago</h2><p>La Editora emite factura electrónica mensual. El Auspiciador paga dentro de los 30 días siguientes a su recepción, por transferencia a la cuenta que indique la Editora.</p>
<h2>Quinto. Independencia editorial</h2><p>Todo contenido auspiciado se rotula como tal. El Auspiciador no interviene en la selección ni en la redacción de las noticias. No patrocina la sección que informa sobre su propio sector el día en que haya una noticia sobre él. Ningún auspiciador puede representar más del 40 % de los ingresos de la Editora.</p>
<h2>Sexto. Exclusividad</h2><p>En el nivel «Patrocinador Principal», el Auspiciador es el único patrocinador principal de Cofrade News y la Editora no publica marcas de su mismo rubro en ninguna sección, página ni correo mientras el contrato esté vigente. En el nivel «Patrocinador de Sección», la Editora no publica en esa misma sección marcas del mismo rubro mientras el contrato esté vigente.</p>
<h2>Séptimo. Materiales de la marca</h2><p>El Auspiciador entrega su logo, textos y enlaces, y declara tener los derechos para usarlos. Autoriza a la Editora a publicarlos solo para cumplir este contrato. Los avisos no pueden ser engañosos ni contrarios a la ley o a las buenas costumbres; la Editora puede rechazarlos con fundamento.</p>
<h2>Octavo. Datos personales</h2><p>La Editora entrega al Auspiciador solo cifras agregadas de audiencia (visitas, clics y lectores), nunca datos que identifiquen a una persona, conforme a la Ley 19.628 y a la Ley 21.719.</p>
<h2>Noveno. Informe y garantía</h2><p>Cada mes la Editora envía un informe con vistas, clics y menciones. Si en un mes no se entregan las visitas comprometidas en el anexo, el mes siguiente se presta sin costo.</p>
<h2>Décimo. Término anticipado</h2><p>Cualquiera de las partes puede poner término al contrato por incumplimiento grave de la otra, avisando por escrito con 15 días para corregirlo. Los meses ya prestados se pagan.</p>
<h2>Undécimo. Ley y domicilio</h2><p>Este contrato se rige por la ley chilena. Las partes fijan domicilio en la comuna y ciudad de Santiago y se someten a sus tribunales.</p>
<div class="firma"><div>Destak E.I.R.L.<br>Editora de Cofrade News</div><div>El Auspiciador<br>Nombre, RUT y firma</div></div>
<p class="sub no-imprimir" style="margin-top:30px"><a href="/auspicia">← Volver a Auspicia Cofrade News</a></p></section>`;
  return html(marco({ titulo: "Contrato tipo de auspicio · Cofrade News", descripcion: "Modelo referencial del contrato de auspicio de Cofrade News.", cuerpo, canonica: "/auspicia/contrato" }), 200, { "Cache-Control": "public, max-age=60" });
}

// ---------- confianza: quiénes somos y política editorial (Google Noticias y buscadores con IA las revisan) ----------
function paginaQuienesSomos() {
  const cuerpo = `${CRECER_CSS}<section class="doc-legal" style="border:0;padding-top:30px"><span class="kicker">Quiénes somos</span><h1 class="titulo-lujo">Cofrade News</h1>
<p class="lede">El diario de la mañana de Chile: gratuito, en español, con cada dato verificado y enlazado a su fuente original. Se publica todos los días antes de las 7:00 (hora de Santiago).</p>
<h2>Qué hacemos</h2><p>Reunimos en una sola edición lo que mueve a Chile y al mundo: economía e indicadores, política y Congreso, emprendimiento, tecnología, conflictos, ciencia, clima, mar y mareas, sismos, vuelos, turismo y deportes. Cada cifra lleva su fuente y su fecha.</p>
<h2>Quién está detrás</h2><p>Cofrade News nace en la <a href="/cofradia">Cofradía</a>, la comunidad de oficiales navales de Chile, y la edita Destak E.I.R.L. en Santiago. Es independiente de partidos políticos, gobiernos y empresas.</p>
<h2>Cómo se financia</h2><p>La lectura es gratuita. Se financia con auspicios rotulados, siempre detrás de un <a href="/politica-editorial">muro editorial</a>, y con el Dashboard Financiero para socios. <a href="/auspicia">Auspicia Cofrade News</a>.</p>
<h2>Contacto</h2><p>Correo: ${CORREO_HOLA} · Buzón de sugerencias y correcciones en cada página · Santiago, Chile.</p></section>`;
  return html(marco({ titulo: "Quiénes somos · Cofrade News", descripcion: "Cofrade News: el diario de la mañana de Chile, gratuito y con cada dato verificado. Quién lo edita, cómo se financia y cómo contactarnos.", cuerpo, canonica: "/quienes-somos" }), 200, { "Cache-Control": "public, max-age=60" });
}
function paginaPoliticaEditorial() {
  const cuerpo = `${CRECER_CSS}<section class="doc-legal" style="border:0;padding-top:30px"><span class="kicker">Política editorial</span><h1 class="titulo-lujo">Cómo trabajamos</h1>
<h2>Verificación</h2><p>Cada noticia y cada cifra se publica con su fuente original enlazada y su fecha. Preferimos las fuentes oficiales (Banco Central, INE, Congreso, Centro Sismológico Nacional, SHOA y otras) y medios con trayectoria. Si un dato no se puede verificar, no se publica.</p>
<h2>Uso de inteligencia artificial</h2><p>Usamos herramientas de inteligencia artificial para reunir, ordenar, traducir y resumir información, y para leer en voz alta. Las cifras no las inventa una IA: vienen siempre de su fuente, que va enlazada. Las reglas de cada sección las fija el equipo editorial.</p>
<h2>Lo que no publicamos</h2><p>No publicamos crónica policial (crímenes, robos, asaltos) ni contenido que divida por razones partidistas. El horóscopo es entretenimiento y se rotula como tal.</p>
<h2>Correcciones</h2><p>Si encuentras un error, escríbenos al Buzón de cualquier página o a ${CORREO_HOLA}. Lo revisamos y, si corresponde, lo corregimos en la edición y lo indicamos.</p>
<h2>Publicidad y auspicios</h2><p>Todo contenido auspiciado se rotula. Los auspiciadores no intervienen en la selección ni en la redacción de las noticias y ninguno supera el 40 % de los ingresos. <a href="/auspicia">Ver condiciones</a>.</p>
<h2>Privacidad</h2><p>Medimos las visitas sin cookies y sin datos personales. Si te suscribes, guardamos solo tu correo y las fechas, y te das de baja con un clic (Ley 19.628 y Ley 21.719). Las alertas al celular guardan solo la dirección de avisos de tu navegador.</p>
<h2>Uso del contenido por buscadores e IA</h2><p>Los buscadores y asistentes de IA pueden leer, resumir y citar Cofrade News con enlace. No autorizamos usar el contenido para entrenar modelos (ver <a href="/robots.txt">robots.txt</a> y <a href="/llms.txt">llms.txt</a>).</p></section>`;
  return html(marco({ titulo: "Política editorial · Cofrade News", descripcion: "Cómo verifica, corrige y financia Cofrade News su información; uso de IA, privacidad y muro editorial.", cuerpo, canonica: "/politica-editorial" }), 200, { "Cache-Control": "public, max-age=60" });
}

// ---------- Invita a un cofrade ----------
const INVITA_TABLA = "CREATE TABLE IF NOT EXISTS invita_premios (email TEXT NOT NULL, nivel TEXT NOT NULL, codigo TEXT NOT NULL, ganado TEXT NOT NULL, estado TEXT NOT NULL, vence TEXT, PRIMARY KEY (email, nivel))";
async function invitadosDe(env, codigo, emailDueno) {
  const filas = ((await env.DB.prepare("SELECT email FROM lectores WHERE origen = ? AND confirmado IS NOT NULL").bind("r-" + codigo).all()).results) || [];
  const yo = emailCanonico(emailDueno || ""), unicos = new Set();
  for (const f of filas) { const c = emailCanonico(f.email); if (c && c !== yo) unicos.add(c); }   // el propio correo (o su variante con puntos o «+») no cuenta
  return unicos.size;
}
// Se llama cuando un lector confirma su correo. Si llegó con el enlace de alguien, revisa si ese alguien ya ganó su premio.
async function invitaAlConfirmar(env, email) {
  try {
    if (!env.DB) return;
    const f = await env.DB.prepare("SELECT origen FROM lectores WHERE email = ?").bind(email).first();
    const m = String((f && f.origen) || "").match(/^r-([a-z0-9]{6,10})$/);
    if (!m) return;
    const dueno = await env.DB.prepare("SELECT email FROM lectores WHERE codigo = ? AND confirmado IS NOT NULL").bind(m[1]).first();
    if (!dueno || emailCanonico(dueno.email) === emailCanonico(email)) return;
    await env.DB.prepare(INVITA_TABLA).run();
    const n = await invitadosDe(env, m[1], dueno.email);
    if (n >= INVITA_META) await invitaPremiar(env, dueno.email, m[1], "mes", n);
    if (n >= INVITA_EMBAJADOR) await invitaPremiar(env, dueno.email, m[1], "embajador", n);
  } catch { /* el premio nunca rompe la confirmación */ }
}
async function invitaPremiar(env, email, codigo, nivel, n) {
  const ahora = new Date().toISOString(), hoy = fechaChile();
  const ins = await env.DB.prepare("INSERT INTO invita_premios (email, nivel, codigo, ganado, estado) VALUES (?, ?, ?, ?, 'nuevo') ON CONFLICT(email, nivel) DO NOTHING").bind(email, nivel, codigo, ahora).run();
  if (!(ins.meta && ins.meta.changes)) return;   // ya lo tenía: un premio por persona y nivel
  let texto, asunto, estado = "avisado", vence = null;
  if (nivel === "mes") {
    if (await socioPagado(env, email)) {
      estado = "manual";   // paga con Mercado Pago: el mes se descuenta a mano desde el Panel (nunca se toca un cobro automático solo)
      texto = `¡Lo lograste! ${n} personas confirmaron su suscripción a Cofrade News con tu enlace. Como ya eres socio con un plan pagado, descontaremos 1 mes de tu próximo cobro; te avisaremos cuando quede aplicado.`;
    } else {
      const u = await env.DB.prepare("SELECT vence, mp_id FROM usuarios WHERE email = ?").bind(email).first().catch(() => null);
      const base = [hoy, AUSPICIO.inaugura, (u && u.vence) || ""].sort().at(-1);
      vence = masDiasC(base, INVITA_DIAS);
      await env.DB.prepare(`INSERT INTO usuarios (email, creado, ultimo, estado, plan, vence) VALUES (?, ?, ?, 'activo', 'mensual', ?)
        ON CONFLICT(email) DO UPDATE SET ultimo = excluded.ultimo, estado = 'activo', vence = excluded.vence, plan = COALESCE(usuarios.plan, 'mensual') WHERE usuarios.mp_id IS NULL`)
        .bind(email, ahora, ahora, vence).run();
      texto = `¡Lo lograste! ${n} personas confirmaron su suscripción a Cofrade News con tu enlace. Te regalamos 1 mes del Dashboard Financiero «Puente de Mando»: queda activo hasta el ${vence.split("-").reverse().join("-")}${hoy < AUSPICIO.inaugura ? " (se inaugura el 15 de diciembre)" : ""}, sin pagar nada y sin tarjeta.`;
    }
    asunto = "Ganaste 1 mes gratis del Dashboard · Cofrade News";
  } else {
    texto = `¡Eres Embajador de Cofrade News! ${n} personas confirmaron su suscripción con tu enlace. Gracias por ayudar a que más chilenos se informen con datos verificados.`;
    asunto = "Eres Embajador de Cofrade News";
  }
  await env.DB.prepare("UPDATE invita_premios SET estado = ?, vence = ? WHERE email = ? AND nivel = ?").bind(estado, vence, email, nivel).run();
  if (hayCorreo(env)) {
    const sigue = `https://${DOMINIO}/invita?c=${codigo}`;
    await enviarCorreo(env, { to: email, subject: asunto, text: `Hola:\n\n${texto}\n\nTu avance: ${sigue}\n\nUn cordial saludo,\nEquipo Cofrade News`,
      html: `<div style="font:16px/1.6 Georgia,'Times New Roman',serif;color:#0B1F3A;max-width:560px;margin:0 auto;padding:8px 4px"><p style="margin:0 0 18px;font:700 13px/1 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#9A7B2F">Cofrade News · Invita a un cofrade</p><p>Hola:</p><p>${esc(texto)}</p><p><a href="${sigue}" style="display:inline-block;background:#C9A227;color:#0B1F3A;font:700 16px/1 Arial,sans-serif;text-decoration:none;padding:14px 26px;border-radius:999px">Ver mi avance</a></p><p style="margin:22px 0 0">Un cordial saludo,<br><b>Equipo Cofrade News</b></p></div>` }).catch(() => false);
  }
}
async function paginaInvita(req, env, u, ctx) {
  const c = String(u.searchParams.get("c") || "").toLowerCase();
  let avance = "", msg = "";
  if (req.method === "POST") {   // «No encuentro mi enlace»: se lo mandamos a su correo (la misma respuesta para todos: no revela quién está suscrito)
    const f = new URLSearchParams((await leerCuerpo(req, 1000)) || "");
    const email = String(f.get("email") || "").trim().toLowerCase().slice(0, 254), ip = req.headers.get("CF-Connecting-IP") || "x";
    msg = "Si ese correo está suscrito y verificado, te llega en unos minutos tu enlace personal (revisa también Spam o Promociones).";
    if (f.get("pagina_web") || !ORIGEN_OK(req) || !/^[^\s@<>"']{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$/.test(email)) msg = f.get("pagina_web") ? msg : "Revisa tu correo: falta algo.";
    else if (!(await bajoLimite(env, "inv:" + ip)) || !(await bajoLimite(env, "inv:" + email))) msg = "Demasiados intentos. Prueba en un minuto.";
    else if (env.DB && hayCorreo(env)) {
      const freno = new Request("https://cache.cofrad.es/invita-enlace/" + (await huellaPush(email)));
      if (!(await caches.default.match(freno))) {
        ctx.waitUntil(caches.default.put(freno, new Response("1", { headers: { "Cache-Control": "public, max-age=21600" } })));   // un correo cada 6 horas por dirección
        await lectTabla(env);
        const l = await env.DB.prepare("SELECT confirmado FROM lectores WHERE email = ?").bind(email).first();
        if (l && l.confirmado) {
          const cod = await lectAsegurarCodigo(env, email), enlace = `https://${DOMINIO}/?r=${cod}`;
          ctx.waitUntil(enviarCorreo(env, { to: email, subject: "Tu enlace para invitar a Cofrade News", text: `Hola:\n\nTu enlace personal es ${enlace}\nCompártelo: cuando 3 personas confirmen su correo con él, te regalamos 1 mes del Dashboard Financiero.\nTu avance: https://${DOMINIO}/invita?c=${cod}\n\nEquipo Cofrade News`,
            html: `<div style="font:16px/1.6 Arial,sans-serif;color:#0B1F3A;max-width:560px"><p>Hola:</p><p>Tu enlace personal es <a href="${enlace}">${enlace}</a></p><p>Compártelo: cuando 3 personas confirmen su correo con él, te regalamos 1 mes del Dashboard Financiero.</p><p><a href="https://${DOMINIO}/invita?c=${cod}">Ver mi avance</a></p><p>Equipo Cofrade News</p></div>` }).catch(() => false));
        }
      }
    }
  }
  if (/^[a-z0-9]{6,10}$/.test(c) && env.DB) {
    const d = await env.DB.prepare("SELECT email FROM lectores WHERE codigo = ? AND confirmado IS NOT NULL").bind(c).first().catch(() => null);
    if (d) {
      const n = Math.min(await invitadosDe(env, c, d.email).catch(() => 0), 99), pct = Math.min(100, Math.round((n / INVITA_META) * 100));
      const enlace = `https://${DOMINIO}/?r=${c}`, wa = "https://wa.me/?text=" + encodeURIComponent(`Te recomiendo Cofrade News: lo que mueve la aguja en Chile, cada mañana y gratis: ${enlace}`);
      avance = `<div class="tarjeta" style="margin:18px 0;padding:20px"><span class="kicker">Tu avance</span><p style="margin:6px 0 0;font:600 22px/1.3 var(--serif)">${n >= INVITA_META ? `¡Lo lograste! ${n} cofrades confirmados` : `${n} de ${INVITA_META} cofrades confirmados`}</p>
<div class="inv-barra" role="progressbar" aria-valuemin="0" aria-valuemax="${INVITA_META}" aria-valuenow="${Math.min(n, INVITA_META)}"><i style="width:${pct}%"></i></div>
<p class="sub">${n >= INVITA_EMBAJADOR ? "Además eres Embajador de Cofrade News." : n >= INVITA_META ? `Tu mes gratis del Dashboard ya quedó registrado. Con ${INVITA_EMBAJADOR} serás Embajador.` : `Te ${INVITA_META - n === 1 ? "falta 1 persona" : `faltan ${INVITA_META - n} personas`} para tu mes gratis del Dashboard.`} Solo cuentan las personas que confirman su correo; nunca mostramos quiénes son.</p>
<div class="acciones"><a class="btn oro" href="${wa}" target="_blank" rel="noopener">Compartir por WhatsApp</a><button type="button" class="btn linea" data-copiar="${enlace}">Copiar mi enlace</button></div><p class="sub" style="margin-top:8px">${enlace}</p></div>
<script>document.querySelectorAll('[data-copiar]').forEach(function(b){b.addEventListener('click',function(){var t=b.getAttribute('data-copiar');(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){b.textContent='¡Copiado!'},function(){prompt('Copia tu enlace:',t)})})})</script>`;
    }
  }
  const cuerpo = `${CRECER_CSS}<section style="border:0;padding-top:30px"><span class="kicker">Invita a un cofrade</span><h1 class="titulo-lujo">Invita a 3 cofrades y gana 1 mes gratis del Dashboard</h1>
<p class="lede">El Dashboard Financiero «Puente de Mando» se inaugura el 15 de diciembre. Si 3 personas se suscriben a Cofrade News con tu enlace y confirman su correo, te regalamos un mes completo, sin tarjeta. Con 10, te nombramos Embajador.</p>
${avance}${msg ? `<p class="aviso" role="status" style="font-weight:600">${esc(msg)}</p>` : ""}
<ol class="inv-pasos"><li><b>Suscríbete gratis</b> en la portada y confirma tu correo. Si ya lo estás, sigue al paso 2.</li>
<li><b>Busca tu enlace personal</b> al pie del correo de las 7:00 («Compártelo con tu enlace personal»). Tiene la forma www.cofrad.es/?r=tucódigo.</li>
<li><b>Compártelo</b> por WhatsApp, Telegram o correo con quienes les sirva estar bien informados.</li>
<li><b>Cuando 3 confirmen su correo</b>, el mes gratis se activa solo y te llega un correo. No hay que llenar nada.</li></ol>
<h2 class="titulo-lujo" style="font-size:24px">¿No encuentras tu enlace?</h2><p class="sub">Escribe el correo con que te suscribiste y te lo enviamos.</p>
<form class="inv-form" method="post" action="/invita"><input name="email" type="email" required maxlength="254" autocomplete="email" inputmode="email" placeholder="tu@correo.cl" aria-label="Tu correo"><input name="pagina_web" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0"><button class="btn oro" type="submit">Enviarme mi enlace</button></form>
<p class="sub" style="margin-top:18px">Condiciones: una persona cuenta una sola vez (el mismo correo con puntos o «+» no suma) y tu propio correo no cuenta. El mes gratis rige desde la inauguración del Dashboard o desde que lo ganas, lo que ocurra después. Si ya pagas el Dashboard, se descuenta de tu próximo cobro. Un premio de cada tipo por persona. Nunca mostramos quiénes se suscribieron con tu enlace.</p></section>`;
  return html(marco({ titulo: "Invita a un cofrade · Cofrade News", descripcion: "Invita a 3 personas a Cofrade News y gana 1 mes gratis del Dashboard Financiero.", cuerpo, canonica: "/invita" }), 200,
    { "Cache-Control": "private, no-store", ...(c ? { "X-Robots-Tag": "noindex" } : {}) });
}
const INVITA_PORTADA = `<section style="border:0;padding:8px 0 0"><div class="tarjeta" style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;padding:18px 20px">
<div style="flex:1 1 280px"><span class="kicker">Invita a un cofrade</span><p style="margin:6px 0 0;font:600 20px/1.3 var(--serif)">Invita a 3 y gana 1 mes gratis del Dashboard Financiero</p></div>
<div class="acciones" style="margin:0"><a class="btn oro" href="/invita">Ver cómo</a></div></div></section>`;
