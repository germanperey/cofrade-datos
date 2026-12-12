// 30-11-2026 · Votaciones nominales de la Sala del Senado desde la fuente OFICIAL. Germán: «Arregla las votaciones del Senado».
// El voto de cada senador venía de la API del sitio nuevo del Senado (web-back.senado.cl, hoy con un desafío anti-robots que no se salta)
// y de una copia pública que dejó de actualizarse el 21-10-2026. El Senado publica el mismo dato en su servicio público de Tramitación
// (tramitacion.senado.cl/wspublico/votaciones.php?boletin=N, XML sin desafío; ese sitio no tiene robots.txt que lo impida). GitHub no
// llega a senado.cl, Cloudflare sí: este puente pasa el XML tal cual (sin procesarlo: no gasta cómputo del plan gratis), solo para un
// número de boletín, guardado 3 horas en la caché para no cargar al Senado. GitHub (bajar.py) lo lee, lo procesa y arma
// datos/senado-votaciones.json. Nada se inventa ni se modifica.
const SV_WS = "https://tramitacion.senado.cl/wspublico/votaciones.php?boletin=";
const SV_CACHE_S = 3 * 3600;

async function senadoVotosPuente(boletin, ctx) {
  const num = String(boletin || "");
  if (!/^\d{3,6}$/.test(num)) return new Response("boletín inválido", { status: 400 });
  const clave = new Request(`https://www.cofrad.es/senado-ws/${num}`);
  const cache = caches.default;
  const guardada = await cache.match(clave);
  if (guardada) return guardada;
  let falla = "";
  const r = await fetch(SV_WS + num, { headers: { "User-Agent": SS_UA, Accept: "application/xml,text/xml" }, signal: AbortSignal.timeout(25000) }).catch((e) => { falla = String(e && e.name || e).slice(0, 60); return null; });
  // 12-12-2026 (regla 249): el 502 dice qué respondió el Senado (antes solo «no respondió»: 12 días sin saber la causa)
  if (!r || !r.ok) return new Response(`el Senado no respondió (${r ? "HTTP " + r.status : falla || "sin respuesta"})`, { status: 502, headers: { "Cache-Control": "no-store", "X-Senado": r ? String(r.status) : falla || "0" } });
  const resp = new Response(r.body, { status: 200, headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": `public, max-age=${SV_CACHE_S}`,
    "X-Fuente": "Senado de Chile, servicio público de Tramitación (tramitacion.senado.cl/wspublico)", "X-Robots-Tag": "noindex" } });
  if (ctx && ctx.waitUntil) ctx.waitUntil(cache.put(clave, resp.clone()));
  return resp;
}
