// ---------- TARJETA QR PARA HOTELES (12-12-2026, regla 257) ----------
// Germán, 12-12-2026: «Prepara la tarjeta QR para agregarla» a los correos a Conserjería y Recepción de los hoteles 4 y 5 estrellas.
// Eligió un enlace personalizado por hotel (no un adjunto: en correos en frío un adjunto sube el riesgo de spam), sin «Cortesía de»,
// letras legibles (altura de la minúscula de 1,5 mm o más a tamaño real) y más aire entre el QR, «Escanea…», los idiomas y la web.
// /tarjeta/<código> muestra la tarjeta del hotel con su propio QR (utm_source=hotel&utm_medium=qr&utm_campaign=<código>) y dos botones
// para imprimir una hoja A4 o Carta con 4 tarjetas iguales para recortar. /tarjeta sola es la genérica. Los QR salen de
// herramientas/tarjetas_qr.py (sitio/modulos/tarjetas.json); para sumar un hotel se agrega ahí y se vuelve a correr.
// El Panel (Difusión) cuenta por hotel las visitas que llegan por el correo (hotel-<código>), por la tarjeta (qr-<código>), cuántas
// veces se abrió la tarjeta (tarjeta-<código>) y cuántos lectores se inscribieron desde ese hotel (origen h-<código>).
const TARJETAS = __TARJETAS__;
const tjEsc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const TJ_LANGS = [
  ["ES", "Noticias de Chile y el mundo, para leer o escuchar."],
  ["EN", "News from Chile and the world, to read or listen to."],
  ["PT", "Notícias do Chile e do mundo, para ler ou ouvir."],
  ["FR", "L’actualité du Chili et du monde, à lire ou à écouter."],
  ["DE", "Chile- und Weltnachrichten zum Lesen oder Hören."],
];
const TJ_CSS = `@font-face{font-family:CG;src:url(/f/cormorant-garamond-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:CG;src:url(/f/cormorant-garamond-latin-700-normal.woff2) format("woff2");font-weight:700}
@font-face{font-family:CG;src:url(/f/cormorant-garamond-latin-600-italic.woff2) format("woff2");font-weight:600;font-style:italic}
@font-face{font-family:IN;src:url(/f/inter-latin-500-normal.woff2) format("woff2");font-weight:500}
@font-face{font-family:IN;src:url(/f/inter-latin-700-normal.woff2) format("woff2");font-weight:700}
*{box-sizing:border-box;margin:0;padding:0}
html,body{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:IN,system-ui,sans-serif;background:#EEF1F5;color:#1B2333}
.ui{max-width:720px;margin:0 auto;padding:28px 18px 40px;text-align:center}
.ui h1{font-family:CG,Georgia,serif;font-size:clamp(25px,7vw,34px);color:#0B1F3A;line-height:1.1}
.ui .para{font-family:CG,Georgia,serif;font-style:italic;color:#8A6416;font-size:21px;margin-top:6px}
.ui .txt{font-size:16px;line-height:1.55;margin:14px auto 0;max-width:600px}
.ui .en{color:#4A5568;font-size:15px;margin-top:8px}
.botones{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:18px}
.botones button{font:700 16px IN,system-ui,sans-serif;padding:13px 20px;border-radius:999px;border:0;background:#0B1F3A;color:#F3EBDD;cursor:pointer;min-height:48px}
.botones button.oro{background:#C9A14A;color:#0B1F3A}
.botones button:focus-visible{outline:3px solid #C9A14A;outline-offset:3px}
.nota{font-size:14px;color:#4A5568;margin-top:12px;line-height:1.5}
.vista{display:flex;justify-content:center;margin-top:22px}
.vista .card{box-shadow:0 10px 30px rgba(11,31,58,.25)}
@media (max-width:430px){.vista{zoom:.86}}
.card{width:105mm;height:148mm;background:radial-gradient(120% 80% at 50% 0%,#173058 0%,#0B1F3A 60%,#091a31 100%);padding:4mm;color:#F3EBDD;overflow:hidden;text-align:center}
.frame{height:100%;border:.5mm solid #C9A14A;outline:.25mm solid rgba(201,161,74,.55);outline-offset:-1.6mm;display:flex;flex-direction:column;align-items:center;padding:4mm 4mm 3.5mm}
.shield{width:13mm;height:13mm;border-radius:3mm;display:block}
.card h2{font-family:CG,Georgia,serif;font-weight:600;font-size:26pt;line-height:1;margin-top:1.4mm;color:#F3EBDD}
.rule{width:58mm;height:.35mm;background:linear-gradient(90deg,transparent,#C9A14A 15%,#D9AE52 50%,#C9A14A 85%,transparent);margin:2mm 0 1.6mm}
.lema{font-family:CG,Georgia,serif;font-style:italic;font-weight:600;color:#D9AE52;font-size:13pt;line-height:1}
.qr{width:33.5mm;height:33.5mm;background:#fff;border-radius:2.5mm;padding:2.6mm;margin-top:3mm;box-shadow:0 0 0 .5mm #C9A14A}
.qr svg{display:block;width:100%;height:100%}
.scan{margin-top:4.2mm;color:#D9AE52;font-family:IN,sans-serif;font-weight:700;font-size:8.6pt;letter-spacing:.2pt;text-transform:uppercase;white-space:nowrap}
.langs{list-style:none;margin-top:4.2mm;width:100%;text-align:left;font-family:IN,sans-serif}
.langs li{font-size:9pt;line-height:1.25;display:flex;gap:1.6mm;align-items:center;margin-top:1.7mm;font-weight:500;white-space:nowrap}
.langs b{flex:0 0 7mm;font-size:7.6pt;font-weight:700;color:#0B1F3A;background:#C9A14A;border-radius:.8mm;text-align:center;line-height:1.45}
.gratis{margin-top:auto;font-family:IN,sans-serif;font-weight:700;color:#D9AE52;font-size:8.6pt;white-space:nowrap}
.noapp{margin-top:.8mm;font-family:IN,sans-serif;font-weight:500;color:#E2D8C6;font-size:8.2pt;white-space:nowrap}
.web{font-family:CG,Georgia,serif;font-size:15pt;font-weight:700;color:#F3EBDD;margin-top:3.2mm}
.hoja{width:210mm;height:297mm;display:none;grid-template-columns:105mm 105mm;grid-template-rows:148.5mm 148.5mm;position:relative;background:#fff}
.hoja .card{height:148.5mm}
.hoja:after{content:"";position:absolute;inset:0;background:linear-gradient(#fff,#fff) 105mm 0/.15mm 100% no-repeat,linear-gradient(#fff,#fff) 0 148.5mm/100% .15mm no-repeat;pointer-events:none}
@media print{body{background:#fff}.ui{display:none}.hoja{display:grid}.carta .hoja{zoom:.9407;margin:0 auto}}`;

function tarjetaHtml(t) {
  const qr = `<svg viewBox="0 0 ${t.t} ${t.t}" shape-rendering="crispEdges" role="img" aria-label="Código QR de www.cofrad.es"><path stroke="#0B1F3A" d="${t.d}"/></svg>`;
  return `<section class="card"><div class="frame"><img class="shield" src="/icono-512.png" alt="" width="50" height="50">
<h2>Cofrade News</h2><div class="rule"></div><p class="lema">Chile y el mundo, cada mañana</p>
<div class="qr">${qr}</div><p class="scan">Escanea · Scan · Escaneie · Scannez · Scannen</p>
<ul class="langs">${TJ_LANGS.map(([a, x]) => `<li><b>${a}</b><span>${x}</span></li>`).join("")}</ul>
<p class="gratis">Gratis · Free · Grátis · Gratuit · Kostenlos</p><p class="noapp">Sin app · No app · Sem app · Sans appli · Ohne App</p>
<p class="web">www.cofrad.es</p></div></section>`;
}

// Devuelve el HTML de la página, o null si el código no existe (el worker sigue y responde 404).
function paginaTarjeta(codigo) {
  const t = codigo ? TARJETAS.hoteles[codigo] : TARJETAS.generica;
  if (!t) return null;
  const card = tarjetaHtml(t);
  const para = t.n ? `<p class="para">Para ${tjEsc(t.n)}${t.c ? " · " + tjEsc(t.c) : ""}</p>` : "";
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Tarjeta QR de Cofrade News${t.n ? " · " + tjEsc(t.n) : ""}</title>
<link rel="icon" href="/favicon.ico"><style>${TJ_CSS}</style><style id="tjPag">@page{size:A4;margin:0}</style></head><body>
<main class="ui"><h1>Tarjeta QR de Cofrade News</h1>${para}
<p class="txt">Imprima esta página: salen <b>4 tarjetas iguales</b> en una hoja. Recórtelas por las líneas blancas y déjelas en el mesón de recepción, en las habitaciones o junto al ascensor. Cada huésped escanea el código con la cámara de su celular y lee o escucha las noticias de Chile y el mundo en su idioma, gratis.</p>
<p class="txt en" lang="en">Print this page to get 4 identical cards on one sheet. Cut along the white lines and place them at the front desk, in the rooms or by the elevator. Guests scan the code with their phone camera to read or listen to the news in their language, free of charge.</p>
<div class="botones"><button type="button" class="oro" data-p="A4">Imprimir en hoja A4</button><button type="button" data-p="letter">Imprimir en hoja Carta</button></div>
<p class="nota">En la ventana de impresión elija «Tamaño real» o «100 %» y active «Gráficos de fondo».<br>In the print dialog choose “Actual size” or “100%” and turn on “Background graphics”.</p>
<div class="vista">${card}</div></main>
<div class="hoja" aria-hidden="true">${card}${card}${card}${card}</div>
<script>(function(){var pg=document.getElementById('tjPag');document.querySelectorAll('[data-p]').forEach(function(b){b.addEventListener('click',function(){var c=b.getAttribute('data-p')==='letter';pg.textContent='@page{size:'+(c?'letter':'A4')+';margin:0}';document.body.classList.toggle('carta',c);var ir=function(){window.print()};(document.fonts&&document.fonts.ready?document.fonts.ready.then(ir):ir())})})})();</script>
</body></html>`;
}

// Cuenta cuántas veces se abre la tarjeta de cada hotel (sin datos de la persona: solo suma 1 en tarjeta-<código> del día).
async function contarTarjeta(req, env, codigo) {
  try {
    const ua = req.headers.get("User-Agent") || "";
    if (!env.DB || !codigo || !ua || BOT_UA.test(ua) || req.method !== "GET" || ASN_NUBE.has(Number(req.cf && req.cf.asn))) return;   // mejora 14: sin robots de nubes
    await env.DB.prepare("INSERT INTO referentes (fecha, host, n) VALUES (?, ?, 1) ON CONFLICT(fecha, host) DO UPDATE SET n = n + 1").bind(fechaChile(), "tarjeta-" + codigo).run();
  } catch { /* la medición nunca rompe la página */ }
}

// Panel: por hotel, visitas por el correo, por la tarjeta QR, aperturas de la tarjeta e inscritos (30 días; inscritos desde siempre).
function tarjetasPanel(filas, inscritos) {
  const por = {};
  const nuevo = () => ({ correo: 0, qr: 0, tarjeta: 0, insc: 0 });
  for (const x of filas || []) {
    const m = String(x.host || "").match(/^(hotel|qr|tarjeta)-([a-z0-9-]{3,18})$/);
    if (!m || !TARJETAS.hoteles[m[2]]) continue;
    (por[m[2]] = por[m[2]] || nuevo())[m[1] === "hotel" ? "correo" : m[1]] += Number(x.n || 0);
  }
  for (const x of inscritos || []) {
    const c = String(x.origen || "").replace(/^h-/, "");
    if (TARJETAS.hoteles[c]) (por[c] = por[c] || nuevo()).insc += Number(x.n || 0);
  }
  const orden = Object.entries(por).sort((a, b) => (b[1].correo + b[1].qr + b[1].insc * 5) - (a[1].correo + a[1].qr + a[1].insc * 5));
  if (!orden.length) return `<p class="aviso">Aún no llegan lectores desde los hoteles. Cuando un hotel abra el correo o un huésped escanee la tarjeta, aparecerá aquí.</p>`;
  const tot = orden.reduce((s, [, v]) => ({ correo: s.correo + v.correo, qr: s.qr + v.qr, tarjeta: s.tarjeta + v.tarjeta, insc: s.insc + v.insc }), nuevo());
  const fila = ([c, v]) => `<tr><td><a href="/tarjeta/${c}" target="_blank" rel="noopener">${tjEsc(TARJETAS.hoteles[c].n)}</a><br><small>${tjEsc(TARJETAS.hoteles[c].c)}</small></td><td>${v.correo}</td><td>${v.qr}</td><td>${v.tarjeta}</td><td>${v.insc}</td></tr>`;
  return `<div style="overflow-x:auto"><table class="tabla-vis"><thead><tr><th>Hotel</th><th>Visitas por el correo</th><th>Visitas por el QR</th><th>Tarjeta abierta</th><th>Inscritos</th></tr></thead><tbody>${orden.map(fila).join("")}
<tr><td><b>Total (${orden.length} hoteles)</b></td><td><b>${tot.correo}</b></td><td><b>${tot.qr}</b></td><td><b>${tot.tarjeta}</b></td><td><b>${tot.insc}</b></td></tr></tbody></table></div>`;
}
