// 10-12-2026 · Regla 187 · Librería del «PDF a la medida» (pdf-lib 1.17.1, licencia MIT, github.com/Hopding/pdf-lib).
// La página solo carga scripts propios (CSP script-src 'self'), así que el sitio la sirve desde /lib/: la trae una vez de jsDelivr,
// comprueba su huella SHA-256 (si no calza, no la entrega: nadie puede colarnos otro código) y la guarda un año en la caché.
const PDFLIB_RUTA = "/lib/pdf-lib-1.17.1.min.js";
const PDFLIB_ORIGEN = "https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/pdf-lib.min.js";
const PDFLIB_SHA256 = "0f9a5cad07941f0826586c94e089d89b918c46e5c17cf2d5a3c6f666e3bc694f";
async function pdfLib(ctx) {
  const clave = new Request(`https://cache.cofrad.es${PDFLIB_RUTA}`);
  const guardada = await caches.default.match(clave);
  if (guardada) return guardada;
  const r = await fetch(PDFLIB_ORIGEN, { headers: { "User-Agent": "CofradeNews/1.0 (+https://www.cofrad.es)" } }).catch(() => null);
  if (!r || !r.ok) return new Response("// no disponible", { status: 503, headers: { "Content-Type": "application/javascript", "Cache-Control": "no-store" } });
  const buf = await r.arrayBuffer();
  const sha = [...new Uint8Array(await crypto.subtle.digest("SHA-256", buf))].map((b) => b.toString(16).padStart(2, "0")).join("");
  if (sha !== PDFLIB_SHA256) return new Response("// huella distinta", { status: 502, headers: { "Content-Type": "application/javascript", "Cache-Control": "no-store" } });
  const resp = new Response(buf, { headers: { "Content-Type": "application/javascript; charset=utf-8", "Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff" } });
  if (ctx && ctx.waitUntil) ctx.waitUntil(caches.default.put(clave, resp.clone()));
  return resp;
}
