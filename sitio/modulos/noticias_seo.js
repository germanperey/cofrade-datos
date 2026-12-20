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
const NT_SECC = { economia: "Economía", politica: "Política", emprendimiento: "Emprendimiento", tecnologia: "Tecnología", conflictos: "Conflictos bélicos", inmobiliario: "Inmobiliario" };   // regla 430: + Conflictos e Inmobiliario (19-12-2026)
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
    let sub = "", i = 0;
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
        out.push({ f: fecha, sec, sub, i: i++, titulo: titulo.slice(0, 220), texto: texto.slice(0, 700), url: a[1], fuente: ntDes(a[2]).slice(0, 80), dia: d ? `${d[1]}-${d[2]}` : "", slug });
      }
    }
  }
  return out;
}
async function noticiasDe(fecha, ctx) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(fecha) || fecha < NT_DESDE || fecha > fechaChile()) return [];
  const pasada = fecha < fechaChile(), ttl = pasada ? 86400 : 600, clave = new Request("https://cache.cofrad.es/nt/v3/" + fecha);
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
async function paginaNoticia(fecha, slug, ctx, env, demo) {
  const lista = await noticiasDe(fecha, ctx), n = lista.find((x) => x.slug === slug);
  if (!n) return null;
  const ncd = NC_ACTIVO || demo ? await ncLeer(fecha, ctx).catch(() => null) : null, nc = ncd ? ncd[slug] : null;   // regla 399
  const img = nc && nc.img ? `https://${DOMINIO}/noticia/img/${nc.img}` : "";
  const sd = await simpleLeer(fecha, ctx).catch(() => null), s = sd ? sd.notas.find((x) => ntNorm(x.titulo) === ntNorm(n.titulo)) : null;
  const canon = `/noticia/${fecha}/${slug}`, url = `https://${DOMINIO}${canon}`, sec = NT_SECC[n.sec], cuando = `${fecha}T06:45:00-03:00`;
  const ia = await ntResumenIA(n, env, ctx);   // punto 16: resumen de una línea con IA, solo para Google
  const desc = ia || (n.texto.length > 158 ? n.texto.slice(0, 155).replace(/\s+\S*$/, "") + "…" : n.texto);
  const ld = [{
    "@context": "https://schema.org", "@type": "NewsArticle", headline: n.titulo.slice(0, 110), description: desc, ...(ia ? { abstract: ia } : {}), inLanguage: "es-CL",
    datePublished: cuando, dateModified: cuando, articleSection: sec + (n.sub ? " · " + n.sub : ""), isAccessibleForFree: true,
    mainEntityOfPage: { "@type": "WebPage", "@id": url }, url, image: [img || OG_IMG], isBasedOn: n.url,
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
.nt-img{margin:4px 0 16px}.nt-img img{width:100%;height:auto;border-radius:10px;display:block}.nt-amp p{font-size:18px;line-height:1.7;margin:0 0 14px}.nt-ia{font-size:13.5px}
.nt-otras a{display:block;padding:12px 0;border-top:1px dotted var(--linea,#E3DCCD);color:inherit;text-decoration:none;font-weight:600}.nt-otras a:hover{text-decoration:underline}</style>
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>
<nav class="nt-miga" aria-label="Ruta"><a href="/">Cofrade News</a> › <a href="/edicion/${fecha}">Edición del ${esc(fechaLarga(fecha))}</a> › ${esc(sec)}${n.sub ? " · " + esc(n.sub) : ""}</nav>
<h1>${esc(n.titulo)}</h1>
${img ? `<figure class="nt-img"><img src="${esc(img)}" width="1200" height="675" alt="${esc(n.titulo)}" fetchpriority="high"></figure>` : ""}
<p class="nt-meta">${esc(sec)}${n.sub ? " · " + esc(n.sub) : ""} · <time datetime="${fecha}">${esc(fechaLarga(fecha))}</time> · Fuente: <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.fuente)}</a></p>
<p class="nt-tx">${esc(n.texto)}</p>
${nc && nc.parrafos.length ? `<h2>La noticia en detalle</h2><div class="nt-amp">${nc.parrafos.map((x) => `<p>${esc(x)}</p>`).join("")}</div><p class="nt-meta nt-ia">Nota elaborada por Cofrade News con información de ${nc.fuentes.map((f) => `<a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.fuente)}</a>`).join(", ")}. Redacción asistida por IA y revisada con las reglas editoriales de Cofrade News.</p>` : ""}
${s ? `<h2>Explicado en simple</h2><div class="nt-s"><p>${esc(s.simple)}</p></div><h2>Qué significa para ti</h2><div class="nt-s"><p>${esc(s.impacto)}</p></div>` : ""}
<a class="nt-ir" href="/edicion/${fecha}?utm_source=noticia&amp;utm_medium=seo">Leer la edición completa del día →</a>
<p class="nt-meta">Cofrade News reúne cada mañana lo que pasa en Chile y el mundo, con cada dato enlazado a su fuente. Nota original: <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.fuente)}</a>.</p>
${otras.length ? `<h2>También hoy en ${esc(sec)}</h2><div class="nt-otras">${otras.map((x) => `<a href="/noticia/${fecha}/${x.slug}">${esc(x.titulo)}</a>`).join("")}</div>` : ""}
</article>`;
  const cab = `<meta property="article:published_time" content="${cuando}"><meta property="article:section" content="${esc(sec)}"><meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">`;
  let pag = marco({ titulo: `${n.titulo} · Cofrade News`, descripcion: desc, cuerpo, canonica: canon, cab, tipo: "article" });
  if (img) pag = pag.split(`content="${OG_IMG}"`).join(`content="${img}"`).replace('og:image:height" content="630"', 'og:image:height" content="675"');   // regla 399: la imagen propia de la noticia al compartir
  return pag;
}
async function noticiasSitemap(ediciones, hoy, ctx) {   // noticias de los últimos 2 días, para /sitemap-news.xml
  const lim = new Date(Date.parse(hoy + "T12:00:00Z") - 2 * 86400000).toISOString().slice(0, 10);
  const fs = ediciones.filter((f) => f >= lim && f >= NT_DESDE).slice(0, 3);
  return (await Promise.all(fs.map((f) => noticiasDe(f, ctx)))).flat();
}

// ---------- Regla 399 (17-12-2026, 20:12) · enlace «Cofrade» junto a las fuentes y nota ampliada ----------
// Germán: «en cada noticia, o al menos las principales, así como colocas la fuente… agregar ahí un link para leer la noticia de Cofrade,
// pero más extendida… abrir recién una página nueva donde podemos poner una imagen y un texto un poquito más extenso… Así mantenemos
// exactamente la misma estructura». La edición no cambia: al final de la línea de fuentes de cada noticia principal (Economía, Política,
// Emprendimiento y Tecnología) se suma « · Cofrade», que abre /noticia/AAAA-MM-DD/<slug>. La nota ampliada y la imagen las deja cada
// mañana herramientas/notas_cofrade.py (workflow «Notas Cofrade») en datos/notas-cofrade/AAAA-MM-DD.json y en la publicación notas-AAAA-MM.
// Regla 90: hasta que Germán diga «publicar», solo se ve con ?v=cofrade.
const NC_ACTIVO = true;   // 17-12-2026 21:28: Germán, «Publicar»
const NC_DEMO = (req) => NC_ACTIVO || /[?&]v=cofrade\b/.test(req.url);
async function ncLeer(fecha, ctx) {   // {slug: {parrafos, fuentes, img}}
  if (!/^\d{4}-\d{2}-\d{2}$/.test(fecha) || fecha < "2026-12-17") return null;
  try {
    const hoy = fechaChile(), r = await desdeGitHub(`datos/notas-cofrade/${fecha}.json`, fecha < hoy ? 86400 : 600, ctx);
    if (!r) return null;
    const d = await r.json();
    if (!d || d.fecha !== fecha || !Array.isArray(d.notas)) return null;
    const out = {};
    for (const x of d.notas.slice(0, 60)) {
      if (!x || !/^[a-z0-9-]{2,95}$/.test(String(x.slug))) continue;
      const parrafos = (Array.isArray(x.parrafos) ? x.parrafos : []).filter((p) => typeof p === "string" && p.trim()).slice(0, 5).map((p) => p.trim().slice(0, 900));
      const fuentes = (Array.isArray(x.fuentes) ? x.fuentes : []).filter((f) => f && f.fuente && /^https?:\/\//.test(String(f.url))).slice(0, 3).map((f) => ({ fuente: String(f.fuente).slice(0, 80), url: String(f.url) }));
      const img = /^\d{4}-\d{2}-\d{2}-[a-z0-9-]{2,95}\.jpg$/.test(String(x.img || "")) ? x.img : "";
      out[x.slug] = { parrafos, fuentes, img };
    }
    return out;
  } catch (e) {
    return null;
  }
}
async function ncImagen(nombre) {   // /noticia/img/AAAA-MM-DD-<slug>.jpg, desde la publicación notas-AAAA-MM de GitHub
  if (!/^\d{4}-\d{2}-\d{2}-[a-z0-9-]{2,95}\.jpg$/.test(nombre)) return null;
  const r = await fetch(`${RADIO_REL}/notas-${nombre.slice(0, 7)}/${nombre}`, { redirect: "follow", cf: { cacheTtl: 604800, cacheEverything: true } });
  if (!r.ok) return null;
  return new Response(r.body, { headers: { "Content-Type": "image/jpeg", "Cache-Control": "public, max-age=604800, immutable", "X-Content-Type-Options": "nosniff" } });
}
const NC_CSS = '<style id="cnCofCss">.fuente a.cn-cof{color:#8A6417;font-weight:700;text-decoration:none;border-bottom:1px solid currentColor;white-space:nowrap}html.oscuro .fuente a.cn-cof,[data-tema="oscuro"] .fuente a.cn-cof{color:#E7C574}.fuente a.cn-cof:hover{opacity:.8}</style>';
const NC_JS = "<script>(function(){var D=document,el=D.getElementById('cnCofD');if(!el)return;var N=[];try{N=JSON.parse(el.textContent||'[]')}catch(e){return}if(!N.length)return;"
  + "function pon(){var por={};N.forEach(function(x){(por[x.s]=por[x.s]||[]).push(x)});Object.keys(por).forEach(function(sec){var s=D.getElementById(sec);if(!s)return;"
  + "var L=[].filter.call(s.querySelectorAll('ul.notas > li'),function(li){var st=li.querySelector(':scope > strong'),sp=li.querySelector(':scope > span'),em=li.querySelector(':scope > em.fuente');"
  + "return st&&!st.classList.contains('lm-ti')&&sp&&em&&em.querySelector('a[href^=\"http\"]')&&(st.textContent||'').trim()&&(sp.textContent||'').trim()});"
  + "if(L.length!==por[sec].length)return;por[sec].forEach(function(x){var li=L[x.i];if(!li)return;var em=li.querySelector(':scope > em.fuente');if(!em||em.querySelector('a.cn-cof'))return;"
  + "var a=D.createElement('a');a.className='cn-cof';a.href=x.h;a.target='_blank';a.rel='noopener';a.textContent='Cofrade';a.setAttribute('translate','no');a.setAttribute('data-no-tr','');a.setAttribute('title','Leer la nota ampliada de Cofrade News');"
  + "em.appendChild(D.createTextNode(' · '));em.appendChild(a)})})}"
  + "pon();D.addEventListener('DOMContentLoaded',pon);setTimeout(pon,2500);setTimeout(pon,7000)})();</script>";
function notasCofrade(lista, fecha, activo, demo) {   // manejadores para HTMLRewriter; sin ?v=cofrade (o sin noticias) no cambia nada
  const datos = activo && lista && lista.length ? JSON.stringify(lista.map((x) => ({ s: x.sec, i: x.i, h: `/noticia/${fecha}/${x.slug}${demo ? "?v=cofrade" : ""}` }))).replace(/</g, "\\u003c") : "";
  return {
    cabeza: { element(e) { if (datos) e.append(NC_CSS, { html: true }); } },
    cuerpo: { element(e) { if (datos) e.append(`<script type="application/json" id="cnCofD">${datos}</script>` + NC_JS, { html: true }); } },
  };
}
