// 16-12-2026 · Regla 386 · Piloto «Juegos Cofrade» (Germán, 17:26: ajedrez contra un agente, crucigrama con personas de la edición del
// día, un juego de combinar piezas con niveles, una pelea arcade clásica y un rompecabezas que esconde el rostro de una figura pública).
// En peras y manzanas:
//  · /juegos muestra la página de prueba (sitio/modulos/juegos_piloto.html). No tiene enlace en el sitio ni se indexa: regla 90, demo antes de publicar.
//  · /juegos/rostros.json entrega las fotos del «Rostro oculto». El sitio las pide a Wikipedia en español (que solo aloja fotos de licencia
//    libre, de Wikimedia Commons) y guarda la respuesta un día. Solo pide las personas de esta lista, nunca un nombre que llegue de afuera.
const JUEGOS_PILOTO = __JUEGOS_PILOTO__;
const JUEGOS_ROSTROS = [
  ["José Antonio Kast", "José_Antonio_Kast", "Presidente de Chile: hoy se cumple el día 280 de su gobierno."],
  ["Rosanna Costa", "Rosanna_Costa", "Preside el Banco Central, que acaba de subir la tasa de política monetaria a 4,75 %."],
  ["Jensen Huang", "Jensen_Huang", "Fundador de Nvidia, cuya acción perdió la mitad de su valor desde octubre."],
  ["Mohamed El-Erian", "Mohamed_El-Erian", "Economista que advierte que un rescate de la inteligencia artificial es poco probable."],
  ["Michelle Bachelet", "Michelle_Bachelet", "Expresidenta comparada en «Avances logrados a igual período»."],
  ["Sebastián Piñera", "Sebastián_Piñera", "Expresidente comparado en «Avances logrados a igual período»."],
  ["Gabriela Mistral", "Gabriela_Mistral", "Premio Nobel chilena que da nombre a la división de Codelco que operará hasta 2055."],
];
function commonsDe(src) {   // https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Archivo.jpg/320px-Archivo.jpg → página del archivo
  const m = String(src || "").match(/\/wikipedia\/commons\/(?:thumb\/)?[0-9a-f]\/[0-9a-f]{2}\/([^/]+)/);
  return m ? `https://commons.wikimedia.org/wiki/File:${m[1]}` : "";
}
async function juegosRostros(ctx) {
  const clave = new Request("https://cache.cofrad.es/juegos/rostros-v2");
  const hay = await caches.default.match(clave);
  if (hay) return new Response(hay.body, hay);
  const lista = await Promise.all(JUEGOS_ROSTROS.map(async ([nombre, titulo, pista]) => {
    try {
      const r = await fetch(`https://es.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(titulo)}`, {
        headers: { "User-Agent": "CofradeNews/1.0 (+https://www.cofrad.es)", Accept: "application/json" }, cf: { cacheTtl: 86400 } });
      if (!r.ok) return null;
      const d = await r.json();
      const src = (d.originalimage && d.originalimage.source) || (d.thumbnail && d.thumbnail.source) || "";
      const credito = commonsDe(src);
      if (!src || !credito) return null;   // solo fotos de Wikimedia Commons (licencia libre), con su página para el crédito
      // Wikimedia solo entrega miniaturas en sus tamaños estándar (250, 330, 500, 960…): 640 px devolvía error y la foto no cargaba
      const ow = d.originalimage && d.originalimage.width, th = d.thumbnail && d.thumbnail.source;
      const img = (!ow || ow <= 500 || !th) ? src : th.replace(/\/\d+px-/, "/500px-");
      return { nombre, pista, img, img2: th || src, credito, pagina: (d.content_urls && d.content_urls.desktop && d.content_urls.desktop.page) || "" };
    } catch (e) {
      return null;
    }
  }));
  const rostros = lista.filter(Boolean);
  const resp = new Response(JSON.stringify({ rostros }), { headers: { "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": rostros.length ? "public, max-age=3600" : "no-store", ...SEGURIDAD } });
  if (rostros.length) ctx.waitUntil(caches.default.put(clave, new Response(JSON.stringify({ rostros }), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=86400" } })).catch(() => {}));
  return resp;
}
