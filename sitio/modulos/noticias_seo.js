// 12-12-2026 · Punto 2 del análisis del Panel · Una página propia por noticia, solo para Google.
// Germán, 23:54: «La página por cada Noticia no es para nuestro Newsletter, es sólo para generar contenidos para Google, para que nos
// cite, nos busque, nos recomiende». Por eso:
//  · /noticia/AAAA-MM-DD/<titulo-en-minusculas> muestra una noticia de Economía, Política, Emprendimiento o Tecnología con su título,
//    su resumen, su fuente enlazada y, si existe, la explicación de la ampolleta («En simple» y «Qué significa para ti»): eso es lo
//    propio que Google valora, porque no está en el medio original.
//  · Lleva los datos que Google lee (NewsArticle y BreadcrumbList) y su ficha para compartir.
//  · La edición NO enlaza estas páginas: Google las encuentra por /sitemap-news.xml (noticias de los últimos 2 días).
//  · Quien llega desde Google ve un botón grande a la edición completa del día y las otras noticias de la misma sección.
//  · Se arman leyendo la edición publicada: no hay que escribir nada más cada día. Si la noticia no existe, responde 404.
const NT_SECC = { economia: "Economía", politica: "Política", emprendimiento: "Emprendimiento", tecnologia: "Tecnología" };
const NT_DESDE = "2026-12-01";
const ntDes = (t) => String(t || "").replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ").replace(/&quot;/g, '"').replace(/&#39;|&#x27;/g, "'")
  .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
function ntSlug(t) {
  let s = String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/%/g, "-por-ciento").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  if (s.length > 80) s = s.slice(0, 80).replace(/-[^-]*$/, "");
  return s || "noticia";
}
function ntLeerEdicion(html, fecha) {   // noticias principales de cada sección (no las de «+ Leer más»)
  const out = [], usados = new Set();
  for (const sec of Object.keys(NT_SECC)) {
    const m = new RegExp(`<section[^>]*id="${sec}"[^>]*>`).exec(html);
    if (!m) continue;
    const fin = html.indexOf("<section", m.index + m[0].length), seg = html.slice(m.index, fin > 0 ? fin : html.length);
    let sub = "";
    const rx = /<h3[^>]*>([\s\S]*?)<\/h3>|<ul class="notas">([\s\S]*?)<\/ul>/g;
    let x;
    while ((x = rx.exec(seg))) {
      if (x[1] !== undefined) { const h = ntDes(x[1]).toLowerCase(); sub = h === "chile" ? "Chile" : (h === "mundo" || h === "world") ? "Mundo" : ""; continue; }
      const li = /<li[^>]*><strong>([\s\S]*?)<\/strong>\s*<span>([\s\S]*?)<\/span>\s*<em class="fuente">([\s\S]*?)<\/em>/g;
      let y;
      while ((y = li.exec(x[2]))) {
        const titulo = ntDes(y[1]), texto = ntDes(y[2]), a = /<a[^>]*href="(https?:\/\/[^"]+)"[^>]*>([\s\S]*?)<\/a>/.exec(y[3]);
        if (!titulo || !texto || !a) continue;
        let slug = ntSlug(titulo), k = 2;
        while (usados.has(slug)) slug = `${ntSlug(titulo)}-${k++}`;
        usados.add(slug);
        const d = /(\d{2})-(\d{2})/.exec(ntDes(y[3]));
        out.push({ f: fecha, sec, sub, titulo: titulo.slice(0, 220), texto: texto.slice(0, 700), url: a[1], fuente: ntDes(a[2]).slice(0, 80), dia: d ? `${d[1]}-${d[2]}` : "", slug });
      }
    }
  }
  return out;
}
async function noticiasDe(fecha, ctx) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(fecha) || fecha < NT_DESDE || fecha > fechaChile()) return [];
  const pasada = fecha < fechaChile(), ttl = pasada ? 86400 : 600, clave = new Request("https://cache.cofrad.es/nt/v1/" + fecha);
  try {
    const c = await caches.default.match(clave);
    if (c) return await c.json();
    const r = (await desdeGitHub(`completa/${fecha}`, ttl, ctx, rutaEdicion(fecha, true), ttl)) || (await desdeGitHub(`ediciones/Cofrade-News-${fecha}.html`, ttl, ctx, null, ttl));
    if (!r) return [];
    const lista = ntLeerEdicion(await r.text(), fecha);
    if (lista.length) ctx.waitUntil(caches.default.put(clave, new Response(JSON.stringify(lista), { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${ttl}` } })).catch(() => {}));
    return lista;
  } catch (e) {
    return [];
  }
}
const ntNorm = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9% ]+/g, " ").replace(/\s+/g, " ").trim();
// 13-12-2026 · Punto 16 (Germán, 02:55: «Implementa los puntos pendientes... 16»): el resumen de una línea con IA va solo donde no se ve
// en la edición: como descripción de cada página por noticia (lo que Google muestra bajo el título) y en NewsArticle. Lo escribe Workers AI
// (Mistral Small, temperatura 0) con el título y el texto de la noticia, y se revisa antes de usarlo: largo de 60 a 170 caracteres, una sola
// oración, ninguna cifra que no esté en la noticia y como máximo un nombre propio nuevo. Si no pasa, va el texto de la edición recortado.
// Se guarda 7 días: la IA trabaja una vez por noticia, no por visita.
const NT_IA = "@cf/mistralai/mistral-small-3.1-24b-instruct";
const NT_IA_SYS = "Escribe en español de Chile UNA sola oración de 90 a 150 caracteres que resuma la noticia para un buscador web. Usa solo los datos del título y del texto que te doy: no agregues cifras, nombres, cargos, lugares ni fechas que no estén. Sin comillas, sin prefijos y sin opinar. Responde solo con la oración.";
function ntCifras(t) { return (String(t).match(/\d+(?:[.,]\d+)*/g) || []).map((x) => x.replace(/[.,]/g, "")); }
function ntNombres(t) { return (String(t).match(/(?:^|[\s(«"])([A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,})/g) || []).map((x) => x.replace(/^[\s(«"]/, "")); }
function ntResumenValido(r, n) {
  r = String(r || "").replace(/^["«“\s]+|["»”\s]+$/g, "").replace(/\s+/g, " ").trim();
  if (r.length < 60 || r.length > 170 || /\n/.test(r) || (r.match(/[.!?](\s|$)/g) || []).length > 1) return "";
  const base = n.titulo + " " + n.texto, cif = new Set(ntCifras(base)), nom = new Set(ntNombres(base).map((x) => x.toLowerCase()));
  if (ntCifras(r).some((c) => !cif.has(c))) return "";
  const nuevos = ntNombres(r).slice(1).filter((x) => !nom.has(x.toLowerCase()) && !base.toLowerCase().includes(x.toLowerCase()));
  if (nuevos.length > 1) return "";
  return /[.!?]$/.test(r) ? r : r + ".";
}
async function ntResumenIA(n, env, ctx) {
  const clave = new Request(`https://cache.cofrad.es/nt-ia/v1/${n.f}/${n.slug}`);
  try {
    const c = await caches.default.match(clave);
    if (c) { const t = await c.text(); return t === "-" ? "" : t; }
    if (!env || !env.AI) return "";
    if (!(await iaPuede(env, "nt"))) return "";   // regla 338: sin guardar «-», se reintenta otro día
    const pide = env.AI.run(NT_IA, { messages: [{ role: "system", content: NT_IA_SYS }, { role: "user", content: JSON.stringify({ titulo: n.titulo, texto: n.texto }) }], max_tokens: 120, temperature: 0 });
    const r = await Promise.race([pide, new Promise((res) => setTimeout(() => res(null), 6000))]);
    ctx.waitUntil(pide.then((x) => iaAnota(env, "nt", NT_IA, x), iaFalla));
    const t = ntResumenValido(r && (r.response || (r.choices && r.choices[0] && r.choices[0].message && r.choices[0].message.content)), n);
    ctx.waitUntil(caches.default.put(clave, new Response(t || "-", { headers: { "Cache-Control": `public, max-age=${t ? 604800 : 86400}` } })).catch(() => {}));
    return t;
  } catch (e) {
    return "";
  }
}
async function paginaNoticia(fecha, slug, ctx, env) {
  const lista = await noticiasDe(fecha, ctx), n = lista.find((x) => x.slug === slug);
  if (!n) return null;
  const sd = await simpleLeer(fecha, ctx).catch(() => null), s = sd ? sd.notas.find((x) => ntNorm(x.titulo) === ntNorm(n.titulo)) : null;
  const canon = `/noticia/${fecha}/${slug}`, url = `https://${DOMINIO}${canon}`, sec = NT_SECC[n.sec], cuando = `${fecha}T06:45:00-03:00`;
  const ia = await ntResumenIA(n, env, ctx);   // punto 16: resumen de una línea con IA, solo para Google
  const desc = ia || (n.texto.length > 158 ? n.texto.slice(0, 155).replace(/\s+\S*$/, "") + "…" : n.texto);
  const ld = [{
    "@context": "https://schema.org", "@type": "NewsArticle", headline: n.titulo.slice(0, 110), description: desc, ...(ia ? { abstract: ia } : {}), inLanguage: "es-CL",
    datePublished: cuando, dateModified: cuando, articleSection: sec + (n.sub ? " · " + n.sub : ""), isAccessibleForFree: true,
    mainEntityOfPage: { "@type": "WebPage", "@id": url }, url, image: [OG_IMG], isBasedOn: n.url,
    author: { "@type": "Organization", name: "Cofrade News", url: `https://${DOMINIO}/` },
    publisher: { "@type": "NewsMediaOrganization", name: "Cofrade News", url: `https://${DOMINIO}/`, logo: { "@type": "ImageObject", url: `https://${DOMINIO}/icono-512.png` } },
    citation: { "@type": "CreativeWork", name: n.fuente, url: n.url },
  }, {
    "@context": "https://schema.org", "@type": "BreadcrumbList", itemListElement: [
      { "@type": "ListItem", position: 1, name: "Cofrade News", item: `https://${DOMINIO}/` },
      { "@type": "ListItem", position: 2, name: `Edición del ${fechaLarga(fecha)}`, item: `https://${DOMINIO}/edicion/${fecha}` },
      { "@type": "ListItem", position: 3, name: n.titulo.slice(0, 110), item: url }],
  }];
  const otras = lista.filter((x) => x.sec === n.sec && x.slug !== slug).slice(0, 6);
  const cuerpo = `<article class="nt" style="border:0">
<style>.nt{max-width:720px;margin:0 auto}.nt-miga{font-size:14px;color:var(--tinta2,#5B6678)}.nt-miga a{color:inherit}.nt h1{font:700 clamp(30px,6vw,44px)/1.12 var(--serif,Georgia,serif);margin:10px 0 12px}
.nt-meta{font-size:14.5px;color:var(--tinta2,#5B6678);margin:0 0 18px}.nt-tx{font-size:19px;line-height:1.65;margin:0 0 18px}.nt h2{font:700 13px var(--sans,system-ui,sans-serif);letter-spacing:.8px;text-transform:uppercase;color:#8A6417;margin:26px 0 6px}
.nt-s p{font-size:17.5px;line-height:1.65;margin:0}.nt-s{border-left:3px solid #D9AE52;padding:4px 0 4px 16px;margin:8px 0 0}.nt-ir{display:inline-flex;align-items:center;min-height:48px;padding:0 22px;border-radius:999px;background:linear-gradient(180deg,#E7C574,#C9A14A);color:#0B1F3A;font-weight:700;text-decoration:none;margin:26px 0 8px}
.nt-otras a{display:block;padding:12px 0;border-top:1px dotted var(--linea,#E3DCCD);color:inherit;text-decoration:none;font-weight:600}.nt-otras a:hover{text-decoration:underline}</style>
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>
<nav class="nt-miga" aria-label="Ruta"><a href="/">Cofrade News</a> › <a href="/edicion/${fecha}">Edición del ${esc(fechaLarga(fecha))}</a> › ${esc(sec)}${n.sub ? " · " + esc(n.sub) : ""}</nav>
<h1>${esc(n.titulo)}</h1>
<p class="nt-meta">${esc(sec)}${n.sub ? " · " + esc(n.sub) : ""} · <time datetime="${fecha}">${esc(fechaLarga(fecha))}</time> · Fuente: <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.fuente)}</a></p>
<p class="nt-tx">${esc(n.texto)}</p>
${s ? `<h2>Explicado en simple</h2><div class="nt-s"><p>${esc(s.simple)}</p></div><h2>Qué significa para ti</h2><div class="nt-s"><p>${esc(s.impacto)}</p></div>` : ""}
<a class="nt-ir" href="/edicion/${fecha}?utm_source=noticia&amp;utm_medium=seo">Leer la edición completa del día →</a>
<p class="nt-meta">Cofrade News reúne cada mañana lo que pasa en Chile y el mundo, con cada dato enlazado a su fuente. Nota original: <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.fuente)}</a>.</p>
${otras.length ? `<h2>También hoy en ${esc(sec)}</h2><div class="nt-otras">${otras.map((x) => `<a href="/noticia/${fecha}/${x.slug}">${esc(x.titulo)}</a>`).join("")}</div>` : ""}
</article>`;
  const cab = `<meta property="article:published_time" content="${cuando}"><meta property="article:section" content="${esc(sec)}"><meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">`;
  return marco({ titulo: `${n.titulo} · Cofrade News`, descripcion: desc, cuerpo, canonica: canon, cab, tipo: "article" });
}
async function noticiasSitemap(ediciones, hoy, ctx) {   // noticias de los últimos 2 días, para /sitemap-news.xml
  const lim = new Date(Date.parse(hoy + "T12:00:00Z") - 2 * 86400000).toISOString().slice(0, 10);
  const fs = ediciones.filter((f) => f >= lim && f >= NT_DESDE).slice(0, 3);
  return (await Promise.all(fs.map((f) => noticiasDe(f, ctx)))).flat();
}
