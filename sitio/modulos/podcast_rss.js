// 17-12-2026 · Regla 400 · Radio Cofradía en Spotify, Apple Podcasts y las demás apps de podcast.
// Germán, 20:12 (punto 3 del plan de audiencia): los 15 programas diarios solo vivían en cofrad.es. Spotify for Creators y Apple Podcasts
// Connect aceptan un programa por su enlace RSS, gratis. Aquí se arman dos: /podcast/rss-es.xml y /podcast/rss-en.xml, con los episodios
// de los últimos días que ya graba GitHub (historial de la publicación «radio-indice»). Cada episodio apunta a su MP3 en
// /radio-cofradia/AAAA-MM-DD/<programa>.<idioma>.mp3. Germán los registra una sola vez; después cada episodio nuevo entra solo.
const PR_TXT = {
  es: { titulo: "Radio Cofradía · Cofrade News", desc: "Las noticias de Chile y el mundo, cada día: economía, política, emprendimiento, tecnología, minería, deportes, historia naval y más, con cada dato y su fuente. Programas conversados de unos 20 minutos, hechos por Cofrade News (www.cofrad.es) con voces sintéticas (IA).", lengua: "es-cl", cat: "News", sub: "Daily News", portada: "podcast-portada-es.jpg", meses: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"] },
  en: { titulo: "Radio Cofradía · Chile in English", desc: "Chile and world news, every day: economy, politics, startups, technology, mining, sports, naval history and more, with every fact linked to its source. Conversational shows of about 20 minutes, made by Cofrade News (www.cofrad.es) with synthetic (AI) voices.", lengua: "en", cat: "News", sub: "Daily News", portada: "podcast-portada-en.jpg", meses: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"] },
};
const prX = (t) => String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
function prFecha(f, l) { const [a, m, d] = f.split("-").map(Number); return l === "es" ? `${d} de ${PR_TXT.es.meses[m - 1]} de ${a}` : `${PR_TXT.en.meses[m - 1]} ${d}, ${a}`; }
function prDur(s) { s = Math.max(1, Math.round(Number(s) || 0)); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; return (h ? h + ":" : "") + String(m).padStart(h ? 2 : 1, "0") + ":" + String(x).padStart(2, "0"); }
function podcastRssXml(eps, l, dominio) {
  const T = PR_TXT[l], base = `https://${dominio}`;
  const lista = (Array.isArray(eps) ? eps : []).filter((e) => e && e.idioma === l && /^\d{4}-\d{2}-\d{2}$/.test(String(e.fecha)) && /^[a-z]{2,12}$/.test(String(e.id)) && e.t && Number(e.seg) > 30)
    .sort((a, b) => (b.fecha + (b.h || "")).localeCompare(a.fecha + (a.h || ""))).slice(0, 300);
  const items = lista.map((e) => {
    const url = `${base}/radio-cofradia/${e.fecha}/${e.id}.${l}.mp3`, hh = /^\d{2}:\d{2}$/.test(String(e.h || "")) ? e.h : "07:00";
    const pub = new Date(Date.parse(`${e.fecha}T${hh}:00-03:00`)).toUTCString();
    return `<item><title>${prX(e.t)} · ${prX(prFecha(e.fecha, l))}</title><description>${prX((e.k ? e.k + ". " : "") + (e.b || ""))}</description>`
      + `<enclosure url="${prX(url)}" length="${Math.round(Number(e.seg) * 14000)}" type="audio/mpeg"/><guid isPermaLink="false">cofrade-${e.fecha}-${e.id}-${l}</guid>`
      + `<pubDate>${pub}</pubDate><itunes:duration>${prDur(e.seg)}</itunes:duration><itunes:episodeType>full</itunes:episodeType><itunes:explicit>false</itunes:explicit>`
      + `<link>${base}/podcast?utm_source=podcast-app</link></item>`;
  }).join("");
  const ultima = lista.length ? new Date(Date.parse(`${lista[0].fecha}T12:00:00-03:00`)).toUTCString() : new Date().toUTCString();
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:podcast="https://podcastindex.org/namespace/1.0"><channel>
<title>${prX(T.titulo)}</title><link>${base}/podcast</link><language>${T.lengua}</language><description>${prX(T.desc)}</description>
<atom:link href="${base}/podcast/rss-${l}.xml" rel="self" type="application/rss+xml"/><lastBuildDate>${ultima}</lastBuildDate>
<copyright>© Cofrade News</copyright><itunes:author>Cofrade News</itunes:author><itunes:summary>${prX(T.desc)}</itunes:summary>
<itunes:owner><itunes:name>Cofrade News</itunes:name><itunes:email>hola@cofrad.es</itunes:email></itunes:owner>
<itunes:image href="${base}/${T.portada}"/><image><url>${base}/${T.portada}</url><title>${prX(T.titulo)}</title><link>${base}/podcast</link></image>
<itunes:category text="${T.cat}"><itunes:category text="${T.sub}"/></itunes:category><itunes:explicit>false</itunes:explicit><itunes:type>episodic</itunes:type>
<podcast:locked>no</podcast:locked>
${items}</channel></rss>`;
}
async function podcastRss(l, dominio) {
  const r = await fetch(`${RADIO_REL}/radio-indice/historial.json?i=2`, { redirect: "follow", cf: { cacheTtl: 300 } });
  const d = r.ok ? await r.json().catch(() => null) : null;
  return new Response(podcastRssXml(d && d.episodios, l, dominio), { headers: { "Content-Type": "application/rss+xml; charset=utf-8", "Cache-Control": "public, max-age=900", "Access-Control-Allow-Origin": "*" } });
}

// ---------- Regla 401 (17-12-2026) · el mensaje del día para el canal de WhatsApp ----------
// WhatsApp no permite publicar en un canal de forma automática (no hay API gratuita para canales). Por eso /whatsapp-hoy deja listo el
// mensaje de cada mañana con «Lo que mueve la aguja hoy» (las 5 noticias principales, regla 640) y el enlace con su marca de origen (utm_source=whatsapp): Germán lo copia y lo pega en su
// canal en 20 segundos. Página sin índice en buscadores.
function waMensaje(fecha, tres) {
  const dia = fechaLarga(fecha);
  const lineas = (tres || []).slice(0, 5).map((t, i) => `${["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"][i]} ${String(t).trim()}`);
  return `☀️ *Cofrade News · ${dia}*\n\n*Lo que mueve la aguja hoy:*\n${lineas.join("\n")}\n\n📰 La edición completa, gratis, con cada dato y su fuente:\nhttps://${DOMINIO}/edicion/${fecha}?utm_source=whatsapp\n\n🎧 Y los 15 programas de Radio Cofradía: https://${DOMINIO}/podcast?utm_source=whatsapp`;
}
async function paginaWhatsappHoy(ctx) {
  const f = fechaChile(), r = await resumenDe(f, ctx).catch(() => null), tres = r && r.tres ? r.tres : [];
  const msg = tres.length ? waMensaje(f, tres) : "";
  const cuerpo = `<section style="border:0;max-width:680px;margin:0 auto"><h1>Mensaje de hoy para WhatsApp</h1>
${msg ? `<p class="lede">Toca «Copiar» y pégalo en tu canal o en tus grupos.</p><pre id="waM" style="white-space:pre-wrap;font:17px/1.55 var(--sans,system-ui);background:var(--card,#fff);border:1px solid var(--linea,#E3DCCD);border-radius:14px;padding:18px">${esc(msg)}</pre>
<p><button type="button" id="waC" style="min-height:52px;padding:0 26px;border-radius:999px;border:0;background:linear-gradient(180deg,#E7C574,#C9A14A);color:#0B1F3A;font:700 18px var(--sans,system-ui);cursor:pointer">Copiar</button>
<a href="https://wa.me/?text=${encodeURIComponent(msg)}" style="margin-left:12px;font-weight:700">Abrir WhatsApp</a></p>
<script>document.getElementById('waC').onclick=function(){var t=document.getElementById('waM').textContent;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){document.getElementById('waC').textContent='¡Copiado!'},function(){var r=document.createRange();r.selectNodeContents(document.getElementById('waM'));var s=getSelection();s.removeAllRanges();s.addRange(r)})}</script>`
    : `<p class="lede">La edición de hoy todavía no está. Vuelve a abrir esta página después de las 7:00.</p>`}</section>`;
  return marco({ titulo: "Mensaje de hoy para WhatsApp · Cofrade News", descripcion: "", cuerpo, cab: '<meta name="robots" content="noindex,nofollow">' });
}
