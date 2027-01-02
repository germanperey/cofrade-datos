// Cofrade News · www.cofrad.es (Cloudflare Worker, plan gratuito). 06-11-2026.
// Portada con la edición del día, la franja «En vivo» (pulso de GitHub cada 2 horas), el archivo y el área de socios.
// Las ediciones y el pulso se leen del repositorio público germanperey/cofrade-datos: este programa no guarda datos propios.
// Secreto opcional SOCIOS_CLAVE (Cloudflare → Workers & Pages → cofrade-news-web → Settings → Variables and Secrets).
// © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile).

const RAW = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/";
const RAW_ED = "https://raw.githubusercontent.com/germanperey/cofrade-datos/ediciones/";   // edición COMPLETA (gráficos interactivos), 14 días
const rutaEdicion = (f, completa) => (completa ? RAW_ED : RAW + "ediciones/") + `Cofrade-News-${f}.html`;
// 14-11-2026 (Germán: «los respaldos de cada Newsletter»): cuando una edición completa sale de la rama (guarda 16), queda para siempre en
// el release mensual completas-AAAA-MM del repositorio (herramientas/completas_permanentes.py) y se sigue leyendo de ahí.
const rutaPermanente = (f) => `https://github.com/germanperey/cofrade-datos/releases/download/completas-${f.slice(0, 7)}/Cofrade-News-${f}.html`;
const DOMINIO = "www.cofrad.es";
// 18-11-2026 (Germán, 03:53: «No logro visualizar los cambios»): huella de esta versión del sitio, la calcula construir.py. Entra en la
// etiqueta (ETag) de cada edición: si cambia el sitio o la edición, el navegador baja la nueva al tiro; si no, le basta un «sin cambios».
const VERSION_SITIO = "__VERSION_SITIO__";
const etiquetaIgual = (h, e) => !!h && h.split(",").some((x) => { x = x.trim(); return x === "*" || x.replace(/^W\//, "") === e.replace(/^W\//, ""); });
const FORMULARIO = "__FORMULARIO__";
const LOGO_CLARO = "/logo-claro.webp";
const LOGO_OSCURO = "/logo-oscuro.webp";
const DIAS_ARCHIVO = 20;   // respaldo sin índice: 20 días hacia atrás (hasta 40 lecturas; el plan gratuito permite 50 por visita)
const MAX_ARCHIVO = 12;    // la portada muestra las 12 ediciones más recientes (Germán, 13-11-2026)…
const TOPE_ARCHIVO = 400;  // …y «Ver más» abre las anteriores de a 12 (Germán, 14-11-2026)
const MARCAS = __MARCAS__;
const LENTO = __LENTO__;   // 13-11-2026: capa que dibuja cada gráfico de la edición recién cuando el lector llega a él
const NAVEGAR = __NAVEGAR__;
const PDF_MEDIDA_JS = __PDF_MEDIDA_JS__;   // 10-12-2026: «Descargar PDF» a la medida del lector (modulos/pdf_medida.js, regla 187)
const RESUMEN_ED_JS = __RESUMEN_ED_JS__;   // 12-12-2026: regla 258, edición limpia: «↓ PDF», botón «Tu día», «Resumen» en audio, «Más secciones» e invitación (modulos/edicion_resumen.js)
const CONTINUO_JS = __CONTINUO_JS__;   // 15-12-2026: regla 365, la radio y el podcast siguen sonando al cambiar de página (modulos/continuo.js)
const RADIO_PODCAST_JS = __RADIO_PODCAST_JS__;   // 11-12-2026: Radio Cofradía, botón «Podcast» del Índice (modulos/radio_podcast.js, regla 221)
// 11-12-2026 (regla 221): los programas de Radio Cofradía los graba GitHub (.github/workflows/radio-cofradia.yml) en la rama «radio».
// Se sirven desde aquí con soporte de Range, para que el reproductor pueda saltar a cualquier frase sin bajar el archivo entero.
const RADIO_REPO = "https://raw.githubusercontent.com/germanperey/cofrade-datos/radio";
// Reglas 224-225: los episodios por fecha viven en las publicaciones (releases) «radio-AAAA-MM-DD» del repositorio y el índice de todo,
// en «radio-indice». No engordan el repositorio y GitHub los sirve con Range.
const RADIO_REL = "https://github.com/germanperey/cofrade-datos/releases/download";
async function radioCofradiaArchivo(req, nombre, publicacion) {
  const pide = {}, rango = req.headers.get("Range");
  if (rango && /^bytes=\d*-\d*$/.test(rango)) pide.Range = rango;
  // regla 281: los índices .json apuntan a MP3 con nombre nuevo en cada grabación; con 1 hora en caché el sitio seguía pidiendo el MP3 viejo
  // ya borrado (404). Ahora los .json duran 60 s en Cloudflare (y «?i=2» deja atrás lo guardado con 1 hora); los MP3 no cambian nunca.
  const json = nombre.endsWith(".json");
  const url = (publicacion ? `${RADIO_REL}/${publicacion}/${nombre}` : `${RADIO_REPO}/${nombre}`) + (json ? "?i=2" : "");
  // regla 703: «gh release upload --clobber» borra el índice .json y lo sube de nuevo; en ese hueco GitHub da 404 y Cloudflare lo
  // guardaba 60 s (cacheTtl guarda también los 404). El Auditor de voces marcó «pt: no hay grabación en el sitio (404)» con pt.json
  // publicado, y el lector caía a la voz del aparato. Ahora solo se guarda en caché la respuesta buena y un 404 de índice se pide otra vez.
  const cf = { cacheTtlByStatus: { "200-299": json ? 60 : 3600, "300-599": -1 } };
  let r = await fetch(url, { headers: pide, redirect: "follow", cf });
  for (let n = 0; json && r.status === 404 && n < 2; n++) {
    await new Promise((ok) => setTimeout(ok, 2500));
    r = await fetch(url + "&r=" + Date.now(), { headers: pide, redirect: "follow", cf: { cacheTtl: 0 } });
  }
  if (!r.ok) return new Response("Ese programa todavía no está listo.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
  const h = new Headers({ "Content-Type": json ? "application/json; charset=utf-8" : "audio/mpeg", "Cache-Control": json ? "public, max-age=60" : "public, max-age=86400",
    "Accept-Ranges": "bytes", "X-Robots-Tag": "noindex" });
  for (const k of ["Content-Length", "Content-Range"]) { const v = r.headers.get(k); if (v) h.set(k, v); }
  return new Response(r.body, { status: r.status, headers: h });
}
function demoVocesPaloma() {   // regla 247: página simple, sin índice en buscadores
  const V = [["es-US-PalomaNeural", "A · Paloma (la actual, español de EE. UU.)"], ["en-US-AvaMultilingualNeural", "B · Ava, multilingüe (conversacional, expresiva)"],
    ["en-US-EmmaMultilingualNeural", "C · Emma, multilingüe (conversacional, alegre)"], ["es-CL-CatalinaNeural", "D · Catalina (Chile)"],
    ["es-MX-DaliaNeural", "E · Dalia (México)"], ["es-ES-XimenaNeural", "F · Ximena (España)"]];
  const filas = V.map(([v, t]) => `<section><h2>${t}</h2><audio controls preload="none" src="/radio-cofradia/demo/paloma-${v}.mp3"></audio></section>`).join("");
  const html = `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Demo de voces de Paloma · Radio Cofradía</title>
<style>body{font:16px/1.5 system-ui,sans-serif;background:#FAF7F0;color:#0E1E3A;max-width:720px;margin:0 auto;padding:20px}h1{font:700 26px/1.2 Georgia,serif}h2{font-size:17px;margin:0 0 8px}section{background:#fff;border:1px solid #E6DCC6;border-radius:14px;padding:14px 16px;margin:12px 0}audio{width:100%}p{color:#4a5a75}</style></head>
<body><h1>¿Cuál Paloma suena más natural?</h1><p>El mismo trozo de «Economía en Simple», con Lorenzo igual y 6 voces para Paloma. Escúchalas y dime la letra que más te guste.</p>${filas}</body></html>`;
  return new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
}
const PREGUNTALE_JS = __PREGUNTALE_JS__;   // 10-12-2026: «Pregúntale a Cofrade News» dentro del Índice (modulos/preguntale.js, regla 180)
const ALERTAS_JS = __ALERTAS_JS__;   // 10-12-2026: alertas al celular (modulos/alertas_cliente.js, regla 181)   // 18-11-2026: Índice, buscador y enlaces internos llegan exacto al tema aunque las secciones aún no se dibujen (modulos/navegar.js)
const PROY_JS = __PROY_JS__;   // 19-11-2026: gráficos, idioma, Índice y noticias sin repetir de «Proyección de crecimiento… próximos 4 años» (modulos/proyeccion_cliente.js)
const SITIO_L = __SITIO_L__;   // ajuste 62: textos bilingües que agrega el sitio (cn-es/cn-en), en pt, fr y de (modulos/sitio_idiomas.json)
const PORTADA_L = __PORTADA_L__;   // 04-12-2026 (ajuste 62): textos fijos de la portada en pt, fr y de (modulos/portada_idiomas.json)
const RESTO_L = __RESTO_L__;   // 05-12-2026: textos fijos revisados a mano para lo que el traductor de la edición no alcanza (modulos/resto_idiomas.json)
const IDIOMA_RESTO = __IDIOMA_RESTO__;   // 05-12-2026: el que pide y aplica esas traducciones en la página (modulos/idioma_resto.js)
const IDIOMAS = __IDIOMAS__;   // 04-12-2026: selector de 5 idiomas accesible (modulos/idiomas.js)
const VOZ = __VOZ__;
const CONTENIDO_LISTO = "<script>window.__cnContenido=1</script>";
// Regla 534 (22-12-2026, Germán 11:35: «el Newsletter del día está demorando entre 4 a 5 segundos en cargar..... Y durante esos segundos
// de espera el "Indice" no funciona, porque no se despliega»). El botón «Índice» llega a la mitad de la página (~5,4 MB de ~10 MB), pero
// su programa y su lista los arma el script final de la edición, que recién corre cuando llegó todo. Este arranque, puesto justo después
// del menú, abre y cierra el Índice desde el primer toque con la lista de secciones que ya está en pantalla. Cuando el Índice completo
// queda listo (su lista se llena), este se retira solo y no vuelve a actuar: no hay dos manejadores a la vez.
const INDICE_TEMPRANO = '<script>(function(){var D=document,fab=D.getElementById(\'cnFab\'),M=D.getElementById(\'cnMenu\'),I=D.getElementById(\'cnIdx\'),H=D.documentElement,P=null;if(!fab||!M||!I||window.__cnIdxPre)return;window.__cnIdxPre=1;var listo=function(){return I.children.length>0},esc=function(t){return String(t).replace(/[&<>"]/g,function(c){return{\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\'}[c]})};function lista(){if(P)return;P=D.createElement(\'ol\');P.className=\'cn-idx\';P.id=\'cnIdxPre\';var h=\'<li class="cn-ini"><a href="#cnInicio" data-id="cnInicio"><span class="cn-n">↑</span><span>Portada · Las 3 del día</span></a></li>\';[].forEach.call(D.querySelectorAll(\'section.sec[id]\'),function(s){var e=s.querySelector(\'h2\');if(!e)return;var t=e.textContent.replace(/\\s+/g,\' \').trim(),m=t.match(/^(\\d+)\\.\\s*(.*)$/);h+=\'<li><a href="#\'+esc(s.id)+\'" data-id="\'+esc(s.id)+\'"><span class="cn-n">\'+esc(m?m[1]:\'•\')+\'</span><span>\'+esc(m?m[2]:t)+\'</span></a></li>\'});P.innerHTML=h;I.parentNode.insertBefore(P,I)}function abrir(){lista();M.hidden=false;fab.setAttribute(\'aria-expanded\',\'true\');H.classList.add(\'cn-abierto\')}function cerrar(){M.hidden=true;fab.setAttribute(\'aria-expanded\',\'false\');H.classList.remove(\'cn-abierto\')}fab.addEventListener(\'click\',function(){if(listo())return;M.hidden?abrir():cerrar()});M.addEventListener(\'click\',function(ev){if(listo())return;if(ev.target.closest(\'#cnIdxPre a,[data-cerrar]\'))cerrar()});D.addEventListener(\'keydown\',function(ev){if(!listo()&&!M.hidden&&ev.key===\'Escape\')cerrar()});new MutationObserver(function(r,o){if(listo()){if(P&&P.parentNode)P.parentNode.removeChild(P);o.disconnect()}}).observe(I,{childList:true})})()</script>';   // regla 469: el contenido de la edición ya está completo   // 19-11-2026: el boletín con voz (ventana una sola vez, lectura y órdenes por voz, auspicios cada 10 min; modulos/voz.js)
// 15-11-2026 (Germán: «procura que la Landing Page y el Diario "Cofrade News" cargue mucho más rápido en la Web»): la librería de
// gráficos (ECharts 6.1.0, 1,1 MB y 367 KB comprimida) es idéntica en todas las ediciones desde el 06-11. Medido con un celular
// con 4G lento: servirla aparte en la PRIMERA visita era ~1 s más lento (el navegador se detiene en ella a mitad de la página), y en
// las visitas siguientes ~1 s más rápido. Por eso: la primera visita la recibe dentro de la página, como siempre, y después de cargar
// la deja guardada en el navegador (sin gastar datos si el lector activó el ahorro de datos) y marca la cookie cn_lib; con esa cookie
// las ediciones siguientes la piden aparte y el navegador la toma de su memoria, con la compilación ya hecha. Solo se cambia si los
// primeros 2.048 caracteres son exactamente los de esa versión (huella FNV-1a); si un día la edición trae otra versión, queda dentro.
const ECHARTS_ARCHIVO = "echarts-b66b25ae.js", ECHARTS_PREFIJO = 2048, ECHARTS_HUELLA = 0xab20ba12;
// 15-11-2026 · la letra de títulos (Cormorant Garamond, licencia SIL OFL, sitio/fuentes/OFL.txt) se sirve desde cofrad.es, latín y
// latín extendido (el navegador baja solo lo que la página usa): sin conectarse a fonts.googleapis.com ni fonts.gstatic.com ni esperar su CSS
const FUENTES = "@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:500;font-display:swap;src:url(/f/cormorant-garamond-latin-ext-500-normal.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:500;font-display:swap;src:url(/f/cormorant-garamond-latin-500-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:600;font-display:swap;src:url(/f/cormorant-garamond-latin-ext-600-normal.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:600;font-display:swap;src:url(/f/cormorant-garamond-latin-600-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:700;font-display:swap;src:url(/f/cormorant-garamond-latin-ext-700-normal.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:700;font-display:swap;src:url(/f/cormorant-garamond-latin-700-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:600;font-display:swap;src:url(/f/cormorant-garamond-latin-ext-600-italic.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:600;font-display:swap;src:url(/f/cormorant-garamond-latin-600-italic.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}";
const ECHARTS_SHA = "b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0";
// El bloque es idéntico, byte a byte, al archivo oficial dist/echarts.min.js del paquete echarts@6.1.0 (comprobado el 15-11-2026):
// si GitHub no responde, se toma de jsDelivr, y en ambos casos solo se sirve si la huella SHA-256 coincide.
const ECHARTS_FUENTES = [RAW + "sitio/assets/" + ECHARTS_ARCHIVO, "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"];
const ECHARTS_COOKIE = "cn_lib=" + ECHARTS_ARCHIVO.slice(8, 16);
// 10-12-2026 · Regla 184: los buscadores (Google, Bing y los de IA) reciben la edición con la librería de gráficos como archivo aparte, igual
// que un lector que vuelve: 1 MB menos por página, que el buscador lee más rápido. El contenido que ven es el mismo que ve el lector.
const BUSCADOR_UA = /Googlebot|Google-InspectionTool|Storebot-Google|bingbot|DuckDuckBot|Applebot|YandexBot|OAI-SearchBot|PerplexityBot|Claude-SearchBot/i;
const conLibreria = (req) => (req.headers.get("Cookie") || "").split(/;\s*/).includes(ECHARTS_COOKIE) || BUSCADOR_UA.test(req.headers.get("User-Agent") || "");
// primera visita: con la página ya cargada (y 3 s de margen para no competir con los gráficos), baja la librería a la memoria del navegador
const GUARDAR_LIBRERIA = `<script>addEventListener('load',function(){setTimeout(function(){try{var c=navigator.connection;if(c&&c.saveData)return;`
  + `fetch('/a/${ECHARTS_ARCHIVO}',{credentials:'same-origin'}).then(function(r){return r.ok?r.arrayBuffer():null}).then(function(b){`
  + `if(b&&b.byteLength>1e6)document.cookie='${ECHARTS_COOKIE};max-age=31536000;path=/;secure;samesite=lax'}).catch(function(){})}catch(e){}},3000)})</script>`;
async function libreriaGraficos(ctx) {
  const cache = caches.default, clave = new Request("https://cache.cofrad.es/a/" + ECHARTS_ARCHIVO);
  const r0 = await cache.match(clave);
  if (r0) return r0;
  for (const u of ECHARTS_FUENTES) {
    try {
      const o = await fetch(u, { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 31536000, "300-599": -1 } } });
      if (!o.ok) continue;
      const b = await o.arrayBuffer();
      const h = [...new Uint8Array(await crypto.subtle.digest("SHA-256", b))].map((x) => x.toString(16).padStart(2, "0")).join("");
      if (h !== ECHARTS_SHA) continue;
      const r = new Response(b, { headers: { "Content-Type": "application/javascript; charset=utf-8", "Cache-Control": "public, max-age=31536000, immutable" } });
      ctx.waitUntil(cache.put(clave, r.clone()));
      return r;
    } catch { /* siguiente fuente */ }
  }
  return null;
}
function fnv1a(s) { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; }
// 15-11-2026 · el script principal de la edición (empieza con «const D=») se corrige al vuelo en 3 puntos para que los gráficos no
// obliguen a rearmar la página (ver __cnDiferir/__cnAlto en modulos/lento.js). Cada cambio exige el texto exacto; si la Skill
// cambia ese código, no se toca nada y la edición queda como viene. Si los ayudantes no estuvieran, se usa el código original.
const PARCHES_APP = [
  // Regla 469 (21-12-2026, Germán: «tarda unos 2-3 segundos en que aparezca el índice»): este script dibuja ~40 gráficos y SOLO DESPUÉS
  // conecta el Índice, el buscador, el tema y el PDF. Los gráficos pasan a dibujarse un instante después (mismo resultado final).
  // OJO (incidente 21-12 07:02): este script ya lo reescribe scriptsEdicion; cualquier cambio va AQUÍ, nunca en otro manejador de
  // <script> (un segundo manejador lo duplicó, «const D» quedó declarada dos veces y el Índice dejó de abrir).
  ["}\ndibujar();\n\n// v3.8", "}\nsetTimeout(dibujar,0);\n\n// v3.8"],
  // Regla 470 (21-12-2026 07:08, Germán con captura del Índice: «debe decir "Congreso: votaciones del mes"»): la sección ya se
  // llama «Congreso: leyes votadas en el Mes»; el subtema del Índice decía «de la semana».
  ["['cgw','Congreso: votaciones de la semana']", "['cgw','Congreso: votaciones del mes']"],
  ["el.style.height=h+'px';el.dataset.h=h;const c=mk(l.id,o);",
   "(window.__cnDiferir?__cnDiferir(el,'height',h+'px'):el.style.height=h+'px');el.dataset.h=h;const c=mk(l.id,o);"],
  ["if(el.clientHeight<min)el.style.minHeight=min+'px';",
   "(window.__cnAlto?__cnAlto(el,min):el.clientHeight<min&&(el.style.minHeight=min+'px'));"],
  ["el.style.height=Math.max(140,34*lista.length+40)+'px';mk(id,o);",
   "(window.__cnDiferir?__cnDiferir(el,'height',Math.max(140,34*lista.length+40)+'px'):el.style.height=Math.max(140,34*lista.length+40)+'px');mk(id,o);"],
  // el gráfico de cada ley del Congreso plegada espera a que el lector abra su votación (ver __cnLeyEspera en modulos/lento.js)
  ["LY.forEach((l,li)=>{const el=document.getElementById(l.id);if(!l.partidos.length||!el)return;",
   "LY.forEach(window.__cnLeyF=(l,li)=>{const el=document.getElementById(l.id);if(!l.partidos.length||!el)return;if(window.__cnLeyEspera&&__cnLeyEspera(el,l,li))return;"],
  // las filas de pestañas se ordenan cuando el navegador ya las midió (ResizeObserver avisa al empezar), no 12 veces mientras carga
  ["todas.push(upd);if(window.ResizeObserver)new ResizeObserver(upd).observe(g);upd();});",
   "todas.push(upd);if(window.ResizeObserver)new ResizeObserver(upd).observe(g);else upd();});"],
  // 16-11-2026: la tabla de vuelos se ubica en la hora actual cuando el lector llega a Vuelos (medía miles de filas al cargar)
  ["try{desplazar()}catch(e){aviso(e)}setInterval(",
   "try{(window.__cnCuandoSeVea?__cnCuandoSeVea(document.getElementById('vw'),desplazar):desplazar())}catch(e){aviso(e)}setInterval("],
  // 16-11-2026: mk() medía el ancho de cada gráfico al cargar (0,15 s de página rearmada); ahora se mide al armarlo (__cnAncho)
  ["if(opt&&opt.xAxis&&!Array.isArray(opt.xAxis)&&opt.xAxis.type==='value'&&el.clientWidth<600){opt.xAxis.splitNumber=3;opt.xAxis.axisLabel=Object.assign({},opt.xAxis.axisLabel||{},{hideOverlap:true})}",
   "if(opt&&opt.xAxis&&!Array.isArray(opt.xAxis)&&opt.xAxis.type==='value'){const _x=opt.xAxis,_f=()=>{_x.splitNumber=3;_x.axisLabel=Object.assign({},_x.axisLabel||{},{hideOverlap:true})};window.__cnAncho?__cnAncho(el,_f):el.clientWidth<600&&_f()}"],
];
const COLA_APP = Math.max(...PARCHES_APP.map(([a]) => a.length)) - 1;
// ?dib=ya (solo para medir, regla 469): deja el dibujo de los gráficos como venía, para comparar en vivo con y sin el cambio.
const parchearApp = (x, sinDif) => { for (const [a, b] of PARCHES_APP) if (x.includes(a) && !(sinDif && a.includes("dibujar();"))) x = x.split(a).join(b); return x; };
function scriptsEdicion(lib, sinDif) {
  let buf = "", cola = "", modo = "pasar";
  const salidaApp = (t, x) => {   // corrige y deja guardados los últimos caracteres por si un patrón queda partido entre dos trozos
    const s2 = parchearApp(cola + x, sinDif);
    if (t.lastInTextNode) { cola = ""; if (s2) t.before(s2, { html: true }); return; }
    const corte = Math.max(0, s2.length - COLA_APP);
    cola = s2.slice(corte);
    if (corte) t.before(s2.slice(0, corte), { html: true });
  };
  return {
    element() { buf = ""; cola = ""; modo = "decidir"; },
    text(t) {
      if (modo === "pasar") return;
      if (modo === "quitar") { t.remove(); return; }
      const x = t.text; t.remove();
      if (modo === "app") { salidaApp(t, x); return; }
      buf += x;   // decidir: se miran los primeros 2.048 caracteres
      if (buf.length < ECHARTS_PREFIJO && !t.lastInTextNode) return;
      const b = buf; buf = "";
      if (b.startsWith("\nconst D=")) { modo = "app"; salidaApp(t, b); return; }
      if (lib && b.length >= ECHARTS_PREFIJO && fnv1a(b.slice(0, ECHARTS_PREFIJO)) === ECHARTS_HUELLA) {
        modo = "quitar";
        t.before(`</script><script src="/a/${ECHARTS_ARCHIVO}"></script><script>window.echarts||document.write('<script src="/a/${ECHARTS_ARCHIVO}?r=2"><\\/script>')</script><script>`, { html: true });
        return;
      }
      modo = "pasar"; t.before(b, { html: true });
    },
  };
}
const TZ = "America/Santiago";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const urlSegura = (u) => (/^https?:\/\//i.test(String(u || "")) ? String(u) : "#");

let _FMT_FECHA_CL = null;   // 16-11-2026: un solo formateador (se usa en cada visita y decenas de veces en el panel)
function fechaChile(d = new Date()) {
  _FMT_FECHA_CL = _FMT_FECHA_CL || new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
  return _FMT_FECHA_CL.format(d); // AAAA-MM-DD
}
let _FMT_LARGA = null;   // 14-11-2026 (auditoría): un solo formateador; crear uno por fecha costaba ~20 ms de CPU con 400 ediciones
function fechaLarga(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  const f = new Date(Date.UTC(y, m - 1, d, 15));
  _FMT_LARGA = _FMT_LARGA || new Intl.DateTimeFormat("es-CL", { timeZone: TZ, weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const t = _FMT_LARGA.format(f);
  return t.charAt(0).toUpperCase() + t.slice(1);
}
const _FMT_NUM = {};   // 16-11-2026: un formateador por cantidad de decimales (crear uno en cada número costaba CPU: el panel usa cientos)
function num(v, dec = 2) {
  const f = _FMT_NUM[dec] || (_FMT_NUM[dec] = new Intl.NumberFormat("es-CL", { minimumFractionDigits: dec, maximumFractionDigits: dec }));
  return f.format(v);
}
function pct(v) {
  if (typeof v !== "number" || !isFinite(v)) return "";
  const s = (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), 2) + " %";
  return `<span class="var ${v > 0 ? "sube" : v < 0 ? "baja" : ""}">${s}</span>`;
}

const SEGURIDAD = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  // 19-11-2026 (Germán, 18:18: «Abrí el Newsletter desde la web y también desde el "acceso directo"... NO escuchó mi voz»): esta línea
  // decía microphone=() y APAGABA el micrófono en todo el sitio (el navegador ni siquiera pregunta). La demo funcionaba porque se abría
  // como archivo, sin esta cabecera. El micrófono queda permitido solo para el propio sitio (self); cámara y ubicación siguen apagadas.
  "Permissions-Policy": "camera=(), microphone=(self), geolocation=()",
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
};
// 13-11-2026: el captcha del Buzón (Cloudflare Turnstile) necesita su script y su recuadro desde challenges.cloudflare.com.
const csp = ({ script = "", frame = "" } = {}) => "default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; font-src 'self'; "
  + `script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://challenges.cloudflare.com${script}; connect-src 'self'; worker-src 'self' blob:; media-src 'self' https:; frame-src 'self' https://challenges.cloudflare.com${frame}; `
  + "frame-ancestors 'self'; base-uri 'none'; form-action 'self' https://script.google.com";   // regla 365: el sitio se deja mostrar solo dentro de sí mismo (sitios ajenos, bloqueados)
const CSP_PORTADA = csp();
const EMB_PILOTO = __EMB_PILOTO__;   // 13-12-2026 (regla 274): sitio/modulos/embajadas_piloto.html

// 13-11-2026: /mercados muestra widgets de TradingView (gratis con su marca visible); solo esa página los permite.
const CSP_MERCADOS = csp({ script: " https://s3.tradingview.com", frame: " https://www.tradingview-widget.com https://s.tradingview.com https://*.tradingview.com" });
function html(cuerpo, status = 200, extra = {}, csp = CSP_PORTADA) {
  return new Response(cuerpo, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": csp, "X-Frame-Options": "SAMEORIGIN", ...SEGURIDAD, ...extra },
  });
}

// ---------- lectura del repositorio con caché del borde (rápido y sin abusar de GitHub) ----------
// 15-11-2026 · «frescura» (solo ediciones): la copia guardada se entrega al tiro aunque tenga más de esos segundos, y por detrás se
// trae la versión de GitHub para el próximo lector (stale-while-revalidate).
// Regla 639 (27-12-2026, Germán: «si GitHub demora debemos pedirle las respuestas antes... y un Plan B cuando GitHub falle»).
// Medido hoy en Cloudflare: 1.000 a 2.000 lecturas por hora a GitHub se cortaban (504) y la edición daba 503 en ~6 % de las visitas.
// Ahora, para TODO lo que se lee del repositorio:
//  1) Pedir antes: la copia se guarda 7 días; pasada su vida («segundos») el lector recibe la copia al tiro y la nueva se pide por
//     detrás, sin que nadie espere a GitHub.
//  2) Plan B: si la copia ya es muy vieja, se espera a GitHub como máximo GH_PLAZO_MS; si no llega a tiempo o falla, se entrega la
//     copia guardada (cabecera X-Cn-Respaldo) y se sigue pidiendo por detrás.
//  3) Plan C: si no hay copia y GitHub no responde, se pide el mismo archivo al espejo gratis jsDelivr (lee el repositorio público).
const GH_GUARDA_S = 7 * 86400, GH_PLAZO_MS = 4000, GH_PLAZO_PRIMERA_MS = 9000;
const GH_ESPEJO = "https://cdn.jsdelivr.net/gh/germanperey/cofrade-datos@";
function ghEspejo(url) {   // raw.githubusercontent.com/<dueño>/<repo>/<rama>/<ruta> → jsDelivr @<rama>/<ruta>; otra fuente: sin espejo
  const m = String(url).match(/^https:\/\/raw\.githubusercontent\.com\/germanperey\/cofrade-datos\/(main|ediciones)\/(.+)$/);
  return m ? GH_ESPEJO + m[1] + "/" + m[2] : null;
}
function conPlazo(p, ms) {   // la promesa sigue viva después del plazo (se la entrega a ctx.waitUntil quien llama)
  let t; return Promise.race([p, new Promise((ok) => { t = setTimeout(() => ok(null), ms); })]).finally(() => clearTimeout(t));
}
function ghEntrega(r, segundos, frescura, extra) {   // lo que recibe quien llama: la vida corta de siempre, nunca los 7 días de la copia
  const h = new Headers(r.headers); h.set("Cache-Control", `public, max-age=${frescura ? 2592000 : segundos}`);
  if (extra) for (const k in extra) h.set(k, extra[k]);
  return new Response(r.body, { status: 200, headers: h });
}
function soltar(x) { return x && x.body && x.body.cancel ? x.body.cancel().catch(() => {}) : null; }
async function desdeGitHub(ruta, segundos, ctx, completa = null, frescura = 0) {
  const cache = caches.default;
  const clave = new Request("https://cache.cofrad.es/" + ruta);
  const r = await cache.match(clave);
  if (r) {
    const vida = frescura || segundos, edad = (Date.now() - Number(r.headers.get("X-Cn-Guardado") || 0)) / 1000;
    if (edad <= vida) return ghEntrega(r, segundos, frescura);
    const nueva = traerGitHub(clave, ruta, segundos, completa, frescura, ctx).catch(() => null);
    if (frescura || edad <= vida + Math.max(vida, 900)) {   // 1) pedir antes
      ctx.waitUntil(nueva.then(soltar));
      return ghEntrega(r, segundos, frescura);
    }
    const n = await conPlazo(nueva, GH_PLAZO_MS);   // 2) Plan B
    if (n) { soltar(r); return ghEntrega(n, segundos, frescura); }
    ctx.waitUntil(nueva.then(soltar));
    return ghEntrega(r, segundos, frescura, { "X-Cn-Respaldo": "copia" });
  }
  const nueva = traerGitHub(clave, ruta, segundos, completa, frescura, ctx).catch(() => null);
  const n = await conPlazo(nueva, GH_PLAZO_PRIMERA_MS);
  if (n) return ghEntrega(n, segundos, frescura);
  ctx.waitUntil(nueva.then(soltar));
  const e = await traerGitHub(clave, ruta, segundos, completa, frescura, ctx, true).catch(() => null);   // 3) Plan C
  return e ? ghEntrega(e, segundos, frescura) : null;
}
async function traerGitHub(clave, ruta, segundos, completa, frescura, ctx = null, espejo = false) {
  // 14-11-2026 (auditoría): solo se guardan las respuestas buenas. Un release responde 302 hacia una dirección firmada que vence en
  // ~1 hora; con cacheTtl se guardaba también el 302 y al día siguiente la edición completa daba 403.
  const url = espejo ? ghEspejo(completa || RAW + ruta) : (completa || RAW + ruta);
  if (!url) return null;
  const o = await fetch(url, { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": Math.min(segundos, espejo ? 600 : segundos), "300-599": -1 } } });
  if (!o.ok) return null;
  const et = (o.headers.get("ETag") || "").replace(/[^\w.-]/g, "").slice(0, 80);   // 18-11-2026: versión de la fuente (ETag de GitHub)
  // Regla 639: la copia vive 7 días (o lo que pida quien llama, si es más); su vida útil la decide X-Cn-Guardado en desdeGitHub.
  // Lo que viene del espejo se marca como más viejo, para que el próximo lector vuelva a intentar con GitHub.
  const guardado = espejo ? Date.now() - (frescura || segundos) * 1000 : Date.now();
  const r = new Response(o.body, { headers: { "Cache-Control": `public, max-age=${Math.max(GH_GUARDA_S, frescura ? 2592000 : segundos)}`, "X-Cn-Guardado": String(guardado), ...(et ? { "X-Cn-Fuente": et } : {}), ...(espejo ? { "X-Cn-Respaldo": "espejo" } : {}) } });
  if (ctx) { ctx.waitUntil(caches.default.put(clave, r.clone())); return r; }
  await caches.default.put(clave, r.clone());   // por detrás: se guarda y la copia sobrante se descarta
  return r;
}

async function existeEdicion(f) {
  for (const completa of [true, false]) {   // primero la completa; si no está, la liviana
    try {
      const r = await fetch(rutaEdicion(f, completa), { method: "HEAD" });
      if (r.ok) return true;
    } catch { /* sigue */ }
  }
  return false;
}

// 14-11-2026: el índice lo escribe GitHub (datos/ediciones.json, con cada edición y varias veces al día): UNA lectura en vez de
// 60 a 120. Con el plan gratuito, sobre 50 lecturas por visita las demás fallaban y la edición del 11-11 no salía en el Archivo.
// Los 3 últimos días se confirman igual (la edición de hoy puede llegar antes que el índice); sin índice, se buscan 20 días.
async function indice(ctx) {
  const cache = caches.default;
  const clave = new Request("https://cache.cofrad.es/indice-ediciones-v2");
  const c = await cache.match(clave);
  if (c) return c.json();
  let lista = [];
  try {
    const r = await fetch(RAW + "datos/ediciones.json", { cf: { cacheTtl: 300, cacheEverything: true } });
    if (r.ok) {
      const j = await r.json();
      lista = (Array.isArray(j && j.ediciones) ? j.ediciones : []).map((x) => (typeof x === "string" ? x : x && x.f)).filter((f) => /^\d{4}-\d{2}-\d{2}$/.test(String(f)));
    }
  } catch { /* respaldo abajo */ }
  const hoy = new Date();
  const recientes = Array.from({ length: lista.length ? 3 : DIAS_ARCHIVO }, (_, i) => fechaChile(new Date(hoy.getTime() - i * 86400000)));
  const nuevas = await Promise.all(recientes.filter((f) => !lista.includes(f)).map(async (f) => ((await existeEdicion(f)) ? f : null)));
  const tope = fechaChile();
  const conIndice = lista.length > 0;
  lista = [...new Set([...lista, ...nuevas.filter(Boolean)])].filter((f) => f <= tope).sort().reverse().slice(0, TOPE_ARCHIVO);
  // sin el índice de GitHub (respaldo de 20 días) se guarda solo 1 minuto: apenas vuelva el índice, el Archivo vuelve a estar completo.
  // 16-11-2026: mientras falta la edición de hoy también 1 minuto (antes 15): aparece apenas GitHub la publica, no hasta 15 min después
  ctx.waitUntil(cache.put(clave, new Response(JSON.stringify(lista), { headers: { "Cache-Control": `public, max-age=${conIndice && lista[0] === tope ? 900 : 60}` } })));
  return lista;
}

async function pulso(ctx, env) {
  try {
    const r = await desdeGitHub("datos/pulso.json", 300, ctx);
    const p = r ? await r.json() : null;
    return env ? await pulsoCurado(p, env, ctx) : p;   // 26-11-2026: curaduría con IA de los titulares (modulos/curaduria.js)
  } catch { return null; }
}

// ---------- inglés (13-11-2026): lo que cambia cada 2 horas se traduce aquí, con Workers AI (binding «AI»), y queda en caché ----------
const AIRE_EN = { "Bueno": "Good", "Regular": "Moderate", "Moderado": "Moderate", "Malo": "Poor", "Alerta": "Alert", "Preemergencia": "Pre-emergency",
  "Emergencia": "Emergency", "Dañino para grupos sensibles": "Unhealthy for sensitive groups", "Dañino": "Unhealthy", "Muy dañino": "Very unhealthy", "Peligroso": "Hazardous" };
const ENT = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'" };
function fijoDe(l) { return l === "en" ? EN_FIJO : (PORTADA_L[l] || {}); }
function textos(h, l = "en") {
  const F = fijoDe(l);
  const out = new Set();
  for (const m of h.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").matchAll(/>([^<]+)</g)) {
    const t = m[1].replace(/&(amp|lt|gt|quot|#39);/g, (x) => ENT[x]).trim();
    if (t && /[A-Za-zÁÉÍÓÚÑáéíóúñ]{2}/.test(t) && !t.startsWith("·") && !/^(Lunes|Martes|Miércoles|Jueves|Viernes|Sábado|Domingo), \d+ de \S+ de \d{4}$/.test(t) && t.length <= 400 && F[t] === undefined) out.add(t);
  }
  return [...out];
}
const RUMBO_EN = { N: "N", S: "S", E: "E", O: "W", NE: "NE", NO: "NW", SE: "SE", SO: "SW", NNE: "NNE", NNO: "NNW", ENE: "ENE", ESE: "ESE", SSE: "SSE", SSO: "SSW", ONO: "WNW", OSO: "WSW" };
const REGLA_L = {   // 04-12-2026 (ajuste 62): las mismas reglas con números, en portugués, francés y alemán
  pt: { act: "Atualizado às", prox: "próxima atualização", cierre: "fechamento", mes: "em um mês", sis: "Maior sismo em 24 h · {n} acima de M 2,5", km: "{k} km a {r} de {c}", aire: "Ar", ica: "IQA", R: { E: "L", ENE: "LNE", ESE: "LSE" }, loc: "pt-BR" },
  fr: { act: "Mis à jour à", prox: "prochaine mise à jour", cierre: "clôture", mes: "sur un mois", sis: "Plus fort séisme en 24 h · {n} au-dessus de M 2,5", km: "à {k} km au {r} de {c}", aire: "Air", ica: "IQA", R: {}, loc: "fr-FR" },
  de: { act: "Aktualisiert um", prox: "nächste Aktualisierung", cierre: "Schluss", mes: "in einem Monat", sis: "Stärkstes Beben in 24 h · {n} über M 2,5", km: "{k} km {r} von {c}", aire: "Luft", ica: "LQI",
    R: { E: "O", O: "W", NE: "NO", NO: "NW", SE: "SO", SO: "SW", NNE: "NNO", NNO: "NNW", ENE: "ONO", ESE: "OSO", SSE: "SSO", SSO: "SSW", ONO: "WNW", OSO: "WSW" }, loc: "de-DE" },
};
function mesDe(i, loc) { try { return new Intl.DateTimeFormat(loc, { month: "long", timeZone: "UTC" }).format(new Date(Date.UTC(2026, i, 15))); } catch { return MESES_ES[i]; } }
function fijoL(t, l) {   // reglas sin IA para las frases con números, en el idioma l (el inglés, con enFijo)
  if (l === "en") return enFijo(t);
  const w = REGLA_L[l], F = fijoDe(l);
  if (!w) return null;
  let m = t.match(/^Actualizado a las (\d\d:\d\d)(?: · próxima actualización (\d\d:\d\d))?\. (.+)$/);
  if (m) return `${w.act} ${m[1]}${m[2] ? ` · ${w.prox} ${m[2]}` : ""}. ` + (F[m[3]] || m[3]);
  if ((m = t.match(/^Sismo mayor 24 h · (\d+) sobre M 2,5$/))) return w.sis.replace("{n}", m[1]);
  if ((m = t.match(/^(.+) · cierre (\d\d-\d\d)$/))) return `${F[m[1]] || m[1]} · ${w.cierre} ${m[2]}`;
  if ((m = t.match(/^(.+) · (\d\d-\d\d|\d\d:\d\d)$/)) && F[m[1]]) return `${F[m[1]]} · ${m[2]}`;
  if ((m = t.match(/^(.+) · ([a-z]+) (\d{4})$/)) && F[m[1]] && MESES_ES.includes(m[2])) return `${F[m[1]]} · ${mesDe(MESES_ES.indexOf(m[2]), w.loc)} ${m[3]}`;
  if ((m = t.match(/^(.+) · (\d\d-\d\d-\d{4})$/)) && F[m[1]]) return `${F[m[1]]} · ${m[2]}`;
  if ((m = t.match(/^([+−-]?[\d.,]+ %) en un mes$/))) return `${m[1]} ${w.mes}`;
  if ((m = t.match(/^(\d+) km al ([NSEO]{1,3}) de (.+?)( · \d\d:\d\d)?$/))) return w.km.replace("{k}", m[1]).replace("{r}", w.R[m[2]] !== undefined ? w.R[m[2]] : m[2]).replace("{c}", m[3]) + (m[4] || "");
  if ((m = t.match(/^Aire · (.+)$/))) return `${w.aire} · ${F[m[1]] || m[1]}`;
  if ((m = t.match(/^ICA (\d+) · (.*)$/))) return `${w.ica} ${m[1]} · ${F[m[2]] || m[2]}`;
  return null;
}
function enFijo(t) {   // reglas sin IA para las frases con números
  let m = t.match(/^Actualizado a las (\d\d:\d\d)(?: · próxima actualización (\d\d:\d\d))?\. (.+)$/);
  if (m) return `Updated at ${m[1]}${m[2] ? ` · next update ${m[2]}` : ""}. ` + (EN_FIJO[m[3]] || m[3]);
  if ((m = t.match(/^Sismo mayor 24 h · (\d+) sobre M 2,5$/))) return `Largest earthquake in 24 h · ${m[1]} above M 2.5`;
  if ((m = t.match(/^(.+) · cierre (\d\d-\d\d)$/))) return `${EN_FIJO[m[1]] || m[1]} · close ${m[2]}`;
  if ((m = t.match(/^(.+) · (\d\d-\d\d|\d\d:\d\d)$/)) && EN_FIJO[m[1]]) return `${EN_FIJO[m[1]]} · ${m[2]}`;   // 17-11-2026: cifras con su fecha
  if ((m = t.match(/^(.+) · ([a-z]+) (\d{4})$/)) && EN_FIJO[m[1]] && MESES_ES.includes(m[2])) return `${EN_FIJO[m[1]]} · ${MESES_EN[MESES_ES.indexOf(m[2])]} ${m[3]}`;
  if ((m = t.match(/^(.+) · (\d\d-\d\d-\d{4})$/)) && EN_FIJO[m[1]]) return `${EN_FIJO[m[1]]} · ${m[2]}`;
  if ((m = t.match(/^([+−-]?[\d.,]+ %) en un mes$/))) return `${m[1]} over one month`;
  if ((m = t.match(/^(\d+) km al ([NSEO]{1,3}) de (.+?)( · \d\d:\d\d)?$/)) && RUMBO_EN[m[2]]) return `${m[1]} km ${RUMBO_EN[m[2]]} of ${m[3]}${m[4] || ""}`;
  if ((m = t.match(/^Aire · (.+)$/))) return `Air · ${m[1]}`;
  if ((m = t.match(/^ICA (\d+) · (.*)$/))) return `AQI ${m[1]} · ${m[2]}`;
  if (AIRE_EN[t]) return AIRE_EN[t];
  return null;
}
async function huella(t) {
  const d = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(t));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
// 14-11-2026 (Germán: «muchos textos no se están traduciendo»): /en.json caía. Cada frase leía y escribía la caché del borde y el plan
// gratuito permite 50 de esas lecturas por visita (los titulares son ~90): la excepción botaba /en.json y la portada quedaba en español.
// Ahora: memoria de traducciones en D1 (una consulta cada 90 frases), hasta 40 frases nuevas por visita con Workers AI, y la página
// pide el resto en unos segundos (__faltan). Nunca devuelve error: en el peor caso, {}.
const MAX_IA = 40;
// Regla 426 (19-12-2026): una traducción en bucle («mainmainmain…», «Mainstremainstre…») nunca se muestra ni se guarda: queda en español
// hasta que otro traductor la haga bien. Una palabra repetida 5 veces pegada, que el español no tenía.
const podrida = (tr, es = "") => typeof tr === "string" && /(\p{L}{2,25}?)\1{4,}/u.test(tr) && !/(\p{L}{2,25}?)\1{4,}/u.test(es);
async function traducirIA(t, env, l = "en") {
  try {
    let en = "";
    if (env.AI) {
      if (!(await iaPuede(env, "tr"))) return null;   // regla 338: el oído conserva su reserva
      const r = await env.AI.run("@cf/meta/m2m100-1.2b", { text: t, source_lang: "es", target_lang: l });
      await iaAnota(env, "tr", "", r);
      en = r && typeof r.translated_text === "string" ? r.translated_text.trim() : "";
      if (podrida(en, t)) en = "";   // regla 426
    } else if (env.AI_PRUEBA) {   // solo en el arnés de pruebas (Miniflare)
      en = (await (await env.AI_PRUEBA.fetch("https://ia.prueba/" + (l === "en" ? "" : l), { method: "POST", body: t })).text()).trim();
    }
    return en || null;
  } catch (e) { iaFalla(e); return null; }
}
// 04-12-2026 (ajuste 62): también portugués, francés y alemán (/pt.json, /fr.json, /de.json); su memoria va en la tabla
// «traducciones_l» de la misma base D1 (es, idioma, traducción), que se crea sola la primera vez.
async function traduccionesPortada(env, ctx, l = "en") {
  const { cuerpo, p } = await cuerpoPortada(ctx, env);
  const cache = caches.default;
  const clave = new Request("https://cache.cofrad.es/" + (l === "en" ? "en-portada-v2/" : `tr-portada-v1/${l}/`) + encodeURIComponent((p && p.generado) || "sin-pulso") + "/" + fechaChile());
  const c = await cache.match(clave);
  if (c) return c.json();
  const res = {};
  const paraIA = [];
  for (const t of textos(cuerpo, l)) {
    const f = fijoL(t, l);
    if (f !== null) res[t] = f;
    else if (/[a-záéíóúñ]{2}/.test(t)) paraIA.push(t);   // cifras como «US$6,30» o siglas no se mandan a traducir
  }
  if (paraIA.length && env.DB) {
    try {
      for (let i = 0; i < paraIA.length; i += 90) {
        const parte = paraIA.slice(i, i + 90);
        const r = l === "en" ? await env.DB.prepare(`SELECT es, en FROM traducciones WHERE es IN (${parte.map(() => "?").join(",")})`).bind(...parte).all()
          : await env.DB.prepare(`SELECT es, tr AS en FROM traducciones_l WHERE l = ? AND es IN (${parte.map(() => "?").join(",")})`).bind(l, ...parte).all();
        for (const x of (r && r.results) || []) if (x && x.en && !podrida(x.en, x.es)) res[x.es] = x.en;
      }
    } catch { /* sin la tabla: se sigue con la IA */ }
  }
  const pendientes = paraIA.filter((t) => res[t] === undefined).slice(0, MAX_IA);
  const nuevas = [];
  for (let i = 0; i < pendientes.length; i += 6) {   // de a 6 a la vez, sin saturar
    const parte = pendientes.slice(i, i + 6);
    const tr = await Promise.all(parte.map((t) => traducirIA(t, env, l)));
    parte.forEach((t, k) => { if (tr[k]) { res[t] = tr[k]; nuevas.push([t, tr[k]]); } });
  }
  if (nuevas.length && env.DB) {
    try {
      const ahora = new Date().toISOString();
      if (l === "en") {
        const st = env.DB.prepare("INSERT OR REPLACE INTO traducciones (es, en, creado) VALUES (?, ?, ?)");
        await env.DB.batch(nuevas.map(([es, en]) => st.bind(es, en, ahora)));
      } else {
        await env.DB.prepare("CREATE TABLE IF NOT EXISTS traducciones_l (es TEXT NOT NULL, l TEXT NOT NULL, tr TEXT NOT NULL, creado TEXT, PRIMARY KEY (es, l))").run();
        const st = env.DB.prepare("INSERT OR REPLACE INTO traducciones_l (es, l, tr, creado) VALUES (?, ?, ?, ?)");
        await env.DB.batch(nuevas.map(([es, tr]) => st.bind(es, l, tr, ahora)));
      }
    } catch { /* la próxima visita las vuelve a pedir */ }
  }
  const faltan = paraIA.filter((t) => res[t] === undefined).length;
  if (!faltan) ctx.waitUntil(cache.put(clave, new Response(JSON.stringify(res), { headers: { "Cache-Control": "public, max-age=7200" } })));
  else if (!nuevas.length) ctx.waitUntil(cache.put(clave, new Response(JSON.stringify(res), { headers: { "Cache-Control": "public, max-age=600" } })));   // la IA no responde: se reintenta en 10 minutos
  else res.__faltan = faltan;   // avanzó: la página vuelve a pedir en 2,5 segundos
  return res;
}

// ---------- 05-12-2026 (Germán: «debes revisar las traducciones de Portugués, Francés y Alemán, porque están incompletas, con frases
// en español entremedio»). Lo que el traductor de la edición no alcanza (secciones que agrega el sitio, horóscopo, eventos, gráficos,
// textos que aparecen después) lo pide la página aquí (modulos/idioma_resto.js). Orden: 1) diccionario fijo revisado a mano
// (modulos/resto_idiomas.json); 2) memoria en D1 (tabla traducciones_l); 3) IA de Cloudflare (Mistral Small 3.1) en lotes, que
// conserva las marcas <0>…</0> y {1}; lo que no las conserva se descarta y queda en español. Frenos: 60 pedidos por minuto por
// conexión, 200 textos por pedido, 80 nuevos por pedido y 700 nuevos al día en todo el sitio (RESTO_DIA).
const RESTO_IA = "@cf/mistralai/mistral-small-3.1-24b-instruct";
// 06-12-2026 (regla 168): el 05-12 a las 19:00 se tradujeron unos 3.500 textos de una vez (177 llamadas, 10.500 neuronas) y se agotó el
// cupo gratis de Workers AI del día (10.000 neuronas): falló el audio, la curaduría y el oído. Ahora el tope diario es de 700 textos (2.000 desde el 06-12 por la noche, regla 170)
// (unas 35 llamadas, unas 2.100 neuronas): lo que falte se sigue traduciendo al día siguiente y queda guardado en D1 para siempre.
const RESTO_DIA = 2000;
const RESTO_IA_MS = 4000;   // regla 526: espera máxima a la IA dentro de un pedido de la página
// Regla 526: si la IA se pasó de esa espera, los pedidos del minuto siguiente no la esperan (la traducción corre en segundo plano), y una
// frase que ya está en camino a la IA no se vuelve a mandar mientras tanto (no se gasta dos veces el cupo de neuronas).
let RESTO_LENTA = 0;
const RESTO_VUELO = new Map();
const RESTO_NOMBRE = { en: "inglés de Estados Unidos (English)", pt: "portugués de Brasil (Português)", fr: "francés de Francia (Français)", de: "alemán de Alemania (Deutsch)" };
const restoMarcas = (s) => (String(s).match(/<\/?\d+\/?>|\{\d+\}/g) || []).sort().join("|");
function restoPlantilla(s) {
  const n = [];
  const t = String(s).split(/(<\/?\d+\/?>)/).map((x, i) => (i % 2 ? x : x.replace(/\d+(?:[.,]\d+)*/g, (m) => { n.push(m); return "{" + n.length + "}"; }))).join("");
  return { t, n };
}
// Regla 519 (22-12-2026, reparador): en FR, PT y DE el traductor de la página cambia las fechas a su forma local antes de pedir
// (21/10/2026 en FR y PT, 21.10.2026 en DE), y la plantilla fija ({2}-{3}-{4}) ya no calzaba: «Calculado por Cofrade News con el
// voto…» quedaba en español en FR y DE. Ahora, si no calza tal cual, se prueba con la fecha en forma chilena y se devuelve la local.
const RESTO_FECHA = /\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b/g;
function restoFijoUna(s, D) {
  if (D[s] !== undefined) return D[s];
  const p = restoPlantilla(s);
  if (!p.n.length || D[p.t] === undefined) return null;
  return D[p.t].replace(/\{(\d+)\}/g, (m, i) => (p.n[+i - 1] !== undefined ? p.n[+i - 1] : m));
}
function restoFijo(s, l) {
  const D = RESTO_L[l];
  if (!D) return null;
  const r = restoFijoUna(s, D);
  if (r !== null || !RESTO_FECHA.test(s)) return r;
  const loc = [];
  const s2 = s.replace(RESTO_FECHA, (m, d, me, a) => { loc.push([`${d}-${me}-${a}`, m]); return `${d}-${me}-${a}`; });
  let t = restoFijoUna(s2, D);
  if (t === null) return null;
  for (const [chi, orig] of loc) t = t.replace(chi, orig);
  return t;
}
// Regla 582 (25-12-2026, Agente reparador): la Revisión visual seguía en amarillo con 10 párrafos en español en EN, PT, FR y DE
// (ensayo de fuegos de Viña, consejos del Minsal, incendios). La IA a veces devuelve la oración en español tal cual (su regla 5 lo
// permitía para nombres) y restoValida la aceptaba: quedaba en D1 como «traducción» y nunca se volvía a pedir. Ahora una copia exacta
// de una oración en español (6+ palabras y 2+ palabras guía del español) no se guarda ni se lee como traducción: se vuelve a pedir.
const TR_ES_GUIA = new Set(["el", "en", "que", "se", "por", "con", "para", "una", "un", "es", "son", "será", "sus", "su", "al", "lo", "los", "las", "más", "no", "desde", "hasta", "sobre", "tus", "si"]);
function trSinTraducir(tr, es, l) {
  if (l === "es" || typeof tr !== "string" || tr.trim() !== String(es || "").trim()) return false;
  const p = String(es).toLowerCase().match(/\p{L}+/gu) || [];
  return p.length >= 6 && p.filter((x) => TR_ES_GUIA.has(x)).length >= 2;
}
function restoValida(es, tr, l) {
  if (typeof tr !== "string") return false;
  const t = tr.trim();
  if (l && trSinTraducir(t, es, l)) return false;
  if (!t || t.length > es.length * 3 + 80) return false;
  if (restoMarcas(es) !== restoMarcas(t)) return false;
  return !/[<>]/.test(t.replace(/<\/?\d+\/?>/g, ""));
}
async function restoIA(lote, l, env) {
  if (!lote.length) return [];
  const sis = `Eres traductor profesional de Cofrade News, un diario chileno. Traduce cada texto del español al ${RESTO_NOMBRE[l]}. Reglas: `
    + "(1) conserva EXACTAMENTE las marcas <0>…</0>, <1/> y {1}, {2}…: las mismas, ni una más ni una menos; el texto entre <0> y </0> también se traduce. "
    + "(2) Deja &amp; &lt; &gt; tal cual. (3) NO traduzcas nombres propios de personas, lugares, calles, instituciones, partidos, equipos, empresas, ferias ni marcas. "
    + "(4) Tono natural de diario, breve y claro; si el original tutea, tutea. (5) Si un texto ya está en ese idioma o es solo un nombre, devuélvelo igual; una oración en español SIEMPRE se traduce. "
    + "Responde SOLO un arreglo JSON de cadenas, en el mismo orden y con la misma cantidad que el arreglo recibido.";
  try {
    let r;
    if (env.AI) {
      if (!(await iaPuede(env, "resto"))) return [];   // regla 338
      r = await env.AI.run(RESTO_IA, { messages: [{ role: "system", content: sis }, { role: "user", content: JSON.stringify(lote) }], max_tokens: 4000, temperature: 0.1 });
      await iaAnota(env, "resto", RESTO_IA, r);
    }
    else if (env.AI_PRUEBA) r = { response: await (await env.AI_PRUEBA.fetch("https://ia.prueba/lote/" + l, { method: "POST", body: JSON.stringify(lote) })).text() };   // solo en el arnés
    else return [];
    let x = r && (r.response !== undefined ? r.response : r);
    if (typeof x === "string") { const a = x.indexOf("["), b = x.lastIndexOf("]"); x = a >= 0 && b > a ? JSON.parse(x.slice(a, b + 1)) : null; }
    return Array.isArray(x) && x.length === lote.length ? x.map((y, i) => (podrida(y, lote[i]) ? "" : y)) : [];   // regla 426
  } catch (e) { iaFalla(e); return []; }
}
// Regla 285 (13-12-2026): las traducciones ya guardadas quedan en la memoria del proceso. Cada visita en EN, PT, FR o DE pedía a la base
// los mismos textos de la edición (~2.000 consultas y ~330.000 filas leídas en medio día). Una traducción guardada no cambia.
const TR_RAM = new Map();
function trRamPoner(l, es, tr) {
  TR_RAM.set(l + "\u0000" + es, tr);
  if (TR_RAM.size > 6000) { let k = 0; for (const c of TR_RAM.keys()) { TR_RAM.delete(c); if (++k >= 500) break; } }
}
// Regla 452 (20-12-2026): las frases que la base NO tiene también se recuerdan 10 minutos. Con el cupo de IA agotado, cada visita en
// EN, PT, FR o DE volvía a preguntar por las mismas ~90 frases sin traducir (4.583 consultas y ~807.000 filas leídas en medio día).
const TR_NO = new Map();
const TR_NO_MS = 10 * 60 * 1000;
function trNoEsta(l, es, ahora) {
  const k = l + "\u0000" + es, t = TR_NO.get(k);
  if (t === undefined) return false;
  if (t > ahora) return true;
  TR_NO.delete(k);
  return false;
}
function trNoPoner(l, es, ahora) {
  TR_NO.set(l + "\u0000" + es, ahora + TR_NO_MS);
  if (TR_NO.size > 8000) { let k = 0; for (const c of TR_NO.keys()) { TR_NO.delete(c); if (++k >= 800) break; } }
}
// Regla 476 (21-12-2026, reparador): la memoria de las reglas 285 y 452 es de cada proceso, y Cloudflare reparte las visitas en
// muchos procesos; la consulta a traducciones_l seguía en 5.098 llamadas y ~887.000 filas leídas en medio día. Ahora cada frase queda
// en la caché compartida del centro de datos, repartida en 8 cajas por idioma (la caja la elige un hash de la frase, así listas
// distintas de distintos lectores igual aciertan). Una traducción hallada queda 1 día; una que falta, 10 minutos (como la 452).
// Regla 577 (25-12-2026, Agente reparador): la faltante dura 60 minutos en la caja (antes 10). Las ~200 frases que la IA no alcanzó a
// traducir (cupo diario agotado) se volvían a buscar en D1 cada 10 minutos en cada centro de datos: ~1.000 consultas por hora y la luz
// de D1 proyectaba 115 % del cupo. Es seguro: el único que escribe en traducciones_l es este Worker y, al guardar, anota la caja al tiro;
// y una faltante en la caja no frena a la IA (sigue en sinTr).
const TR_CAJAS = 8, TR_CAJA_S = 86400, TR_FALTA_MS = 60 * 60 * 1000;
function trCaja(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) % TR_CAJAS; }
function trCajaUrl(l, n) { return "https://cache.cofrad.es/trb/" + l + "/" + n; }
async function trCajaLeer(cache, url) {
  try { const c = await cache.match(new Request(url)); if (c) { const x = await c.json(); if (x && typeof x === "object") return x; } } catch { /* sin caché */ }
  return {};
}
function trCajaGuardar(cache, url, caja, ctx) {
  try {
    const r = new Response(JSON.stringify(caja), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=" + TR_CAJA_S } });
    const pr = cache.put(new Request(url), r); if (ctx && ctx.waitUntil) ctx.waitUntil(pr.catch(() => {}));
    return pr;
  } catch { /* sin caché */ }
}
// Regla 581 (25-12-2026, Agente reparador): las cajas se pisaban entre pedidos simultáneos. La página manda ~10 pedidos a la vez (pasada
// rápida y lotes de 200); todos leían la misma caja, cada uno le sumaba solo lo suyo y el último en guardar borraba lo que anotaron
// los demás. Las faltantes se perdían y se volvían a buscar en D1 en cada vista (~4.600 consultas por hora, D1 rumbo a 110 %).
// Ahora: (1) las faltantes también quedan en la memoria del proceso por caja (TR_CAJA_FALTA), que comparten los pedidos simultáneos;
// (2) antes de guardar se relee la caja y se funde con lo nuevo (una traducción ya guardada nunca se pisa con una faltante).
const TR_CAJA_FALTA = new Map(), TR_CAJA_COLA = new Map();
function trFaltaMem(url) {
  let m = TR_CAJA_FALTA.get(url);
  if (!m) { m = {}; TR_CAJA_FALTA.set(url, m); }
  return m;
}
function trCajaFundir(c, fresca, ahora) {
  for (const k of Object.keys(fresca)) {
    const v = fresca[k], d = c[k];
    if (typeof v === "string" && v) { if (typeof d !== "string") c[k] = v; }
    else if (typeof v === "number" && v > ahora && (d === undefined || (typeof d === "number" && d < v))) c[k] = v;
  }
  return c;
}
// Lee de las cajas: devuelve { hallado: {frase: tr}, falta: [frases sin dato vigente], cajas: {n: caja} }.
async function trCajasLeer(cache, l, lista, ahora) {
  const nums = [...new Set(lista.map(trCaja))], cajas = {};
  await Promise.all(nums.map(async (n) => {
    const url = trCajaUrl(l, n), c = await trCajaLeer(cache, url), m = trFaltaMem(url);   // regla 581
    for (const k of Object.keys(m)) { if (m[k] <= ahora) delete m[k]; else if (typeof c[k] !== "string" && !(typeof c[k] === "number" && c[k] >= m[k])) c[k] = m[k]; }
    cajas[n] = c;
  }));
  const hallado = {}, falta = [], noEsta = [];
  for (const s of lista) {
    const v = cajas[trCaja(s)][s];
    if (typeof v === "string" && v) hallado[s] = v;
    else if (typeof v === "number" && v > ahora) noEsta.push(s);
    else falta.push(s);
  }
  return { hallado, falta, noEsta, cajas };
}
// Anota en las cajas lo que respondió la base (halladas y faltantes) y guarda solo las cajas que cambiaron.
function trCajasAnotar(cache, l, cajas, consultadas, encontradas, ahora, ctx) {
  const tocadas = new Set();
  for (const s of consultadas) {
    const n = trCaja(s); if (!cajas[n]) cajas[n] = {};
    cajas[n][s] = encontradas[s] !== undefined ? encontradas[s] : ahora + TR_FALTA_MS;
    const m = trFaltaMem(trCajaUrl(l, n));   // regla 581
    if (encontradas[s] !== undefined) delete m[s]; else m[s] = ahora + TR_FALTA_MS;
    if (Object.keys(m).length > 3000) for (const k of Object.keys(m).slice(0, 500)) delete m[k];
    tocadas.add(n);
  }
  for (const n of tocadas) {
    const c = cajas[n], url = trCajaUrl(l, n);
    const antes = TR_CAJA_COLA.get(url) || Promise.resolve();   // regla 581: en este proceso, una caja se guarda de a un pedido
    const pr = antes.then(async () => {
      try { trCajaFundir(c, await trCajaLeer(cache, url), ahora); } catch { /* sin caché */ }   // regla 581: no pisar lo de otros
      trCajaFundir(c, trFaltaMem(url), ahora);   // y lo que anotaron los pedidos simultáneos de este proceso
      for (const k of Object.keys(c)) if (typeof c[k] === "number" && c[k] <= ahora) delete c[k];
      const ks = Object.keys(c); if (ks.length > 1500) for (const k of ks.slice(0, ks.length - 1500)) delete c[k];
      await trCajaGuardar(cache, url, c, null);
    }).catch(() => {});
    TR_CAJA_COLA.set(url, pr); pr.then(() => { if (TR_CAJA_COLA.get(url) === pr) TR_CAJA_COLA.delete(url); });
    if (ctx && ctx.waitUntil) ctx.waitUntil(pr);
  }
  return tocadas.size;
}
async function restoTraducir(req, env, ctx) {
  const J = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...SEGURIDAD };
  const origen = req.headers.get("Origin") || "";
  if (origen && !/^https:\/\/(www\.)?cofrad\.es$/.test(origen) && !/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(origen)) return new Response("{}", { status: 403, headers: J });
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  const b = await req.json().catch(() => null);
  const l = b && String(b.l || "");
  if (!/^(en|pt|fr|de)$/.test(l) || !Array.isArray(b.t)) return new Response("{}", { status: 400, headers: J });
  const textos = [...new Set(b.t.filter((s) => typeof s === "string" && s.length >= 2 && s.length <= 2500 && /[a-záéíóúñ]/i.test(s)))].slice(0, 200);
  // Regla 527 (22-12-2026, Agente reparador): «rapido: 1» es la pasada rápida de la página: solo lo fijo, la memoria, las cajas y D1, sin
  // IA ni cupo. La página la manda en paralelo apenas cambia de idioma, para que lo ya traducido salga en 1 o 2 s y no espere detrás de
  // los pedidos que van a la IA (uno tras otro, hasta ~4 s cada uno).
  const rapido = b.rapido === 1;
  const res = {};
  const pide = [];
  for (const s of textos) { const f = restoFijo(s, l); if (f !== null) res[s] = f; else pide.push(s); }
  if (pide.length) {   // regla 588: «Tu comuna hoy» llega traducida desde su robot; no gasta D1 ni IA
    let cmT = {};
    try { cmT = await tcmTraducciones(ctx, l); } catch { cmT = {}; }
    for (const s of pide) { const v = cmT[s]; if (typeof v === "string" && v && !trSinTraducir(v, s, l)) res[s] = v; }
  }
  for (const s of pide) { const v = TR_RAM.get(l + "\u0000" + s); if (v !== undefined) res[s] = v; }   // regla 285
  // Regla 525 (22-12-2026, Agente reparador): el freno de pedidos (429) respondía «tr: {}» y botaba también las frases con traducción
  // fija o ya en memoria (no gastan D1 ni IA). Con varias vistas seguidas desde la misma conexión (el Auditor visual, o un lector que
  // cambia de idioma) la nota «Calculado por Cofrade News con el voto…» quedaba en español en FR, PT o DE. Ahora el freno solo corta
  // lo que iría a D1 o a la IA: lo fijo y lo que está en memoria se entrega igual, junto con el 429.
  if (!(await bajoLimite(env, "tr:" + ip))) return new Response(JSON.stringify({ tr: res, faltan: 0, e: "limite" }), { status: 429, headers: J });
  const ahoraMs = Date.now();
  const pideBase = pide.filter((s) => res[s] === undefined && !trNoEsta(l, s, ahoraMs));   // regla 452
  let trC = null, aBase = pideBase;   // regla 476
  if (pideBase.length && env.DB) {
    try {
      trC = await trCajasLeer(caches.default, l, pideBase, ahoraMs);
      for (const s in trC.hallado) if (!podrida(trC.hallado[s], s) && !trSinTraducir(trC.hallado[s], s, l)) { res[s] = trC.hallado[s]; trRamPoner(l, s, trC.hallado[s]); }
      for (const s of trC.noEsta) trNoPoner(l, s, ahoraMs);
      aBase = trC.falta.filter((s) => res[s] === undefined);
    } catch { trC = null; aBase = pideBase; }
  }
  if (aBase.length && env.DB) {
    const encontradas = {};
    try {
      for (let i = 0; i < aBase.length; i += 90) {
        const parte = aBase.slice(i, i + 90);
        const r = await env.DB.prepare(`SELECT es, tr FROM traducciones_l WHERE l = ? AND es IN (${parte.map(() => "?").join(",")})`).bind(l, ...parte).all();
        for (const x of (r && r.results) || []) if (x && x.tr && !podrida(x.tr, x.es) && !trSinTraducir(x.tr, x.es, l)) { res[x.es] = x.tr; encontradas[x.es] = x.tr; trRamPoner(l, x.es, x.tr); }
        for (const s of parte) if (res[s] === undefined) trNoPoner(l, s, ahoraMs);   // regla 452
      }
      if (trC) trCajasAnotar(caches.default, l, trC.cajas, aBase, encontradas, ahoraMs, ctx);   // regla 476
    } catch { /* sin la tabla todavía: se crea al guardar */ }
  }
  const sinTr = pide.filter((s) => res[s] === undefined);
  const hoy = fechaChile();
  let cupo = RESTO_DIA;
  if (rapido) return new Response(JSON.stringify({ tr: res, faltan: 0 }), { headers: J });   // regla 527: sin IA ni consulta de cupo
  if (sinTr.length && env.DB) {
    try {
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS tr_cupo (dia TEXT PRIMARY KEY, n INTEGER NOT NULL)").run();
      const c = await env.DB.prepare("SELECT n FROM tr_cupo WHERE dia = ?").bind(hoy).first();
      cupo = RESTO_DIA - ((c && c.n) || 0);
    } catch { cupo = 0; }
  }
  for (const [k, t] of RESTO_VUELO) if (t < ahoraMs) RESTO_VUELO.delete(k);
  const nuevos = sinTr.filter((x) => !RESTO_VUELO.has(l + "\u0000" + x)).slice(0, Math.max(0, Math.min(80, cupo)));
  for (const x of nuevos) RESTO_VUELO.set(l + "\u0000" + x, ahoraMs + 60000);
  const soltar = () => { for (const x of nuevos) RESTO_VUELO.delete(l + "\u0000" + x); };
  const lotes = [];
  for (let i = 0; i < nuevos.length; i += 20) lotes.push(nuevos.slice(i, i + 20));
  // Regla 526 (22-12-2026, Agente reparador): la IA de Cloudflare a veces tarda 10 a 30 s en un lote. La página espera esa respuesta
  // (enVuelo) antes de mandar el siguiente pedido, así que todo lo que venía detrás, incluso lo que tiene traducción fija («Calculado
  // por Cofrade News con el voto…»), quedaba en español en la primera vista de cada idioma (fr-1280, pt-1280). Ahora se espera a la IA
  // como mucho RESTO_IA_MS: lo que llegue después se guarda igual en segundo plano (D1, memoria y cajas) y la página lo pide de nuevo.
  const iaTodo = Promise.all(lotes.map((x) => restoIA(x, l, env)));
  let tarde = false;
  let salidas = lotes.length ? await Promise.race([iaTodo, new Promise((r) => setTimeout(() => r(null), Date.now() < RESTO_LENTA ? 0 : RESTO_IA_MS))]) : [];
  if (salidas === null) { tarde = true; salidas = lotes.map(() => []); RESTO_LENTA = Date.now() + 60000; }
  else soltar();
  const restoGuardar = (sal, enCaja) => {
    const intentados = lotes.reduce((a, x, k) => a + (sal[k] && sal[k].length ? x.length : 0), 0);
    const guardar = [];
    lotes.forEach((lote, k) => lote.forEach((s, j) => { const t = sal[k] && sal[k][j]; if (restoValida(s, t, l)) { if (enCaja) res[s] = t.trim(); guardar.push([s, t.trim()]); trRamPoner(l, s, t.trim()); TR_NO.delete(l + "\u0000" + s); } }));
    if (trC && guardar.length) { const g = {}; for (const [es, tr] of guardar) g[es] = tr; trCajasAnotar(caches.default, l, trC.cajas, Object.keys(g), g, ahoraMs, ctx); }   // regla 476
    return { intentados, guardar };
  };
  const restoD1 = async (guardar, intentados) => {
    try {
      const ahora = new Date().toISOString();
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS traducciones_l (es TEXT NOT NULL, l TEXT NOT NULL, tr TEXT NOT NULL, creado TEXT, PRIMARY KEY (es, l))").run();
      const st = env.DB.prepare("INSERT OR REPLACE INTO traducciones_l (es, l, tr, creado) VALUES (?, ?, ?, ?)");
      const ops = guardar.map(([es, tr]) => st.bind(es, l, tr, ahora));
      if (intentados) ops.push(env.DB.prepare("INSERT INTO tr_cupo (dia, n) VALUES (?, ?) ON CONFLICT(dia) DO UPDATE SET n = n + excluded.n").bind(hoy, intentados));   // regla 504
      if (ops.length) await env.DB.batch(ops);
    } catch { /* la próxima visita los vuelve a pedir */ }
  };
  // Regla 504 (21-12-2026): al cupo solo se suman las frases que la IA de verdad tradujo. Antes se sumaban todas las pedidas aunque la IA
  // no corriera (sin cupo de Cloudflare, error o respuesta vacía): el 21-12 marcó 2.000 de 2.000 con solo 211 traducciones guardadas,
  // y francés y alemán, que piden después que inglés y portugués, quedaron con párrafos en español.
  const { intentados, guardar } = restoGuardar(salidas, true);
  if (tarde) ctx.waitUntil(iaTodo.then((sal) => { soltar(); const g = restoGuardar(sal, false); return env.DB ? restoD1(g.guardar, g.intentados) : null; }).catch(() => { soltar(); }));
  else if (nuevos.length && env.DB) ctx.waitUntil(restoD1(guardar, intentados));
  // «faltan»: los que no alcanzaron a pedirse en esta vuelta (la página vuelve a pedir en unos segundos); los que la IA no tradujo bien
  // no se reintentan en la misma visita
  // Regla 524 (22-12-2026, reparador): si la IA no tradujo nada en esta vuelta (sin cupo o caída), «faltan» va en 0. Antes la página
  // volvía a pedir cada 2,5 s las mismas ~470 frases (8 vueltas, 3 pedidos cada una), chocaba con el freno de 30 pedidos por minuto
  // (429) y las frases que SÍ tienen traducción fija («Calculado por Cofrade News con el voto…») quedaban en español en PT o DE.
  const iaMuda = nuevos.length > 0 && intentados === 0 && !tarde;
  const faltan = tarde ? sinTr.filter((x) => res[x] === undefined).length : (!iaMuda && cupo > nuevos.length ? sinTr.length - nuevos.length : 0);
  return new Response(JSON.stringify({ tr: res, faltan }), { headers: J });
}

// ---------- 05-12-2026: fondos pintados (Higgsfield) de los mapas de Turismo. sitio/turismo/fondos.json dice dónde está el paquete
// (un .tar con los 23 .webp en el CDN de Higgsfield) y su huella SHA-256. La primera vez el sitio lo baja, comprueba la huella, guarda
// cada fondo en D1 (tabla tur_fondo) y desde ahí los sirve siempre, sin depender del CDN de origen. Con ?v= el navegador lo guarda un año.
function tarMiembros(u8) {
  const o = {};
  let p = 0;
  while (p + 512 <= u8.length) {
    const h = u8.subarray(p, p + 512);
    if (h.every((x) => x === 0)) break;
    const nom = new TextDecoder().decode(h.subarray(0, 100)).replace(/\0.*$/s, "");
    const tam = parseInt(new TextDecoder().decode(h.subarray(124, 136)).replace(/\0.*$/s, "").trim() || "0", 8);
    const ini = p + 512;
    if (h[156] === 48 || h[156] === 0) o[nom] = u8.slice(ini, ini + tam);
    p = ini + Math.ceil(tam / 512) * 512;
  }
  return o;
}
async function turismoFondo(slug, ctx, env) {
  const IMG = { "Content-Type": "image/webp", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD };
  const lista = await desdeGitHub("sitio/turismo/fondos.json", 600, ctx);
  let L = {};
  try { L = lista ? await lista.json() : {}; } catch { L = {}; }
  if (!Array.isArray(L.ciudades) || L.ciudades.indexOf(slug) < 0 || !/^https:\/\/[a-z0-9]+\.cloudfront\.net\/user_[A-Za-z0-9]+\/[A-Za-z0-9_.-]+\.tar$/.test(L.tar || "")) return new Response("", { status: 404 });
  const v = String(L.v || "1");
  const clave = new Request(`https://cache.cofrad.es/turismo/fondo/${slug}/${v}`);
  const c = await caches.default.match(clave);
  if (c) return new Response(c.body, { headers: IMG });
  let bytes = null;
  if (env.DB) {
    try {
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS tur_fondo (slug TEXT NOT NULL, v TEXT NOT NULL, img BLOB NOT NULL, creado TEXT, PRIMARY KEY (slug, v))").run();
      const r = await env.DB.prepare("SELECT img FROM tur_fondo WHERE slug = ? AND v = ?").bind(slug, v).first();
      if (r && r.img) bytes = new Uint8Array(r.img);
    } catch { /* sin D1: se baja del origen */ }
  }
  if (!bytes) {
    const r = await fetch(L.tar, { cf: { cacheTtl: 86400, cacheEverything: true } }).catch(() => null);
    if (!r || !r.ok) return new Response("", { status: 502, headers: { "Cache-Control": "no-store" } });
    const tar = new Uint8Array(await r.arrayBuffer());
    const h = [...new Uint8Array(await crypto.subtle.digest("SHA-256", tar))].map((x) => x.toString(16).padStart(2, "0")).join("");
    if (!L.sha256 || !h.startsWith(String(L.sha256))) return new Response("", { status: 502, headers: { "Cache-Control": "no-store" } });
    const M = tarMiembros(tar);
    const esWebp = (b) => b && b.length > 12 && String.fromCharCode(...b.slice(0, 4)) === "RIFF" && String.fromCharCode(...b.slice(8, 12)) === "WEBP";
    bytes = M[slug + ".webp"];
    if (!esWebp(bytes)) return new Response("", { status: 404 });
    if (env.DB) {
      const ahora = new Date().toISOString();
      const st = env.DB.prepare("INSERT OR REPLACE INTO tur_fondo (slug, v, img, creado) VALUES (?, ?, ?, ?)");
      const ops = L.ciudades.filter((s2) => esWebp(M[s2 + ".webp"])).map((s2) => st.bind(s2, v, M[s2 + ".webp"], ahora));
      ctx.waitUntil(env.DB.batch(ops).catch(() => {}));
    }
  }
  ctx.waitUntil(caches.default.put(clave, new Response(bytes, { headers: IMG })));
  return new Response(bytes, { headers: IMG });
}

// ---------- formulario de publicidad (13-11-2026): el sitio lo recibe y lo pasa al receptor de Germán (Apps Script) ----------
async function contacto(req, ctx) {
  const j = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...SEGURIDAD } });
  const origen = req.headers.get("Origin") || "";
  if (origen && !/^https:\/\/(www\.)?cofrad\.es$/.test(origen)) return j({ ok: false, error: "Origen no permitido." }, 403);
  const f = await req.formData().catch(() => null);
  if (!f) return j({ ok: false, error: "Formulario vacío." }, 400);
  const v = (k, n) => String(f.get(k) || "").trim().slice(0, n);
  if (v("sitio_web", 200)) return j({ ok: true });   // trampa para robots: se descarta en silencio
  const PLANES = ["Patrocinador Principal", "Patrocinador de Sección", "Aviso en carrusel", "Aún no lo decido"];   // regla 197
  const plan = PLANES.includes(v("plan", 40)) ? v("plan", 40) : "";
  const d = { interes: plan ? `Auspicio · ${plan}` : v("interes", 80) || "Cofrade News", nombre: v("nombre", 80), empresa: v("empresa", 80), email: v("email", 120),
    telefono: v("telefono", 20), prefiere: v("prefiere", 20), mensaje: v("mensaje", 1000), acepto: v("acepto", 4) };
  if (!d.nombre || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(d.email) || !d.mensaje) return j({ ok: false, error: "Complete nombre, un email válido y su mensaje." }, 400);
  if (d.acepto !== "si") return j({ ok: false, error: "Debe aceptar el uso de sus datos para que podamos responderle." }, 400);
  const ip = req.headers.get("CF-Connecting-IP") || "x";
  const cache = caches.default;
  const freno = new Request("https://cache.cofrad.es/contacto/" + (await huella(ip)));
  if (await cache.match(freno)) return j({ ok: false, error: "Ya recibimos un mensaje suyo hace un momento. Intente de nuevo en un minuto." }, 429);
  ctx.waitUntil(cache.put(freno, new Response("1", { headers: { "Cache-Control": "public, max-age=60" } })));
  try {
    const r = await fetch(FORMULARIO, { method: "POST", body: new URLSearchParams({ ...d, origen: "www.cofrad.es" }), redirect: "follow" });
    if (r.status >= 400) return j({ ok: false, error: "No se pudo enviar. Intente de nuevo en un momento." }, 502);
    return j({ ok: true });
  } catch { return j({ ok: false, error: "No se pudo enviar. Intente de nuevo en un momento." }, 502); }
}

// ---------- área de socios: clave compartida, cookie firmada (HMAC-SHA256) ----------
async function firma(texto, secreto) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secreto), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const s = await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(texto));
  return [...new Uint8Array(s)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function iguales(a, b) {
  if (a.length !== b.length) return false;
  let x = 0;
  for (let i = 0; i < a.length; i++) x |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return x === 0;
}
async function esSocio(req, env) {
  if (!env.SOCIOS_CLAVE) return false;
  const m = (req.headers.get("Cookie") || "").match(/(?:^|;\s*)cn_socio=(\d+)\.([a-f0-9]{64})/);
  if (!m || Number(m[1]) < Date.now()) return false;
  return iguales(m[2], await firma("socio|" + m[1], env.SOCIOS_CLAVE));
}

// ---------- páginas ----------
const CSS = `
:root{--tinta:#0B1F3A;--tinta2:#23395B;--oro:#B8892B;--oro-t:#8A6416;--papel:#FBF8F1;--linea:#DDD3BF;--gris:#5B6472;--verde:#1E7B4F;--rojo:#B3261E;--card:#FFFFFF;
--serif:'Iowan Old Style','Palatino Linotype','Book Antiqua',Palatino,Georgia,serif;--sans:'Segoe UI',system-ui,-apple-system,Roboto,Arial,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--tinta:#E9EEF6;--tinta2:#C9D3E3;--papel:#0E1522;--linea:#2A3547;--gris:#9AA6B8;--card:#152033;--oro:#D9AE52;--oro-t:#D9AE52;--verde:#4CC38A;--rojo:#F2867E}}
:root[data-theme=dark]{--tinta:#E9EEF6;--tinta2:#C9D3E3;--papel:#0E1522;--linea:#2A3547;--gris:#9AA6B8;--card:#152033;--oro:#D9AE52;--oro-t:#D9AE52;--verde:#4CC38A;--rojo:#F2867E}
*{box-sizing:border-box}html,body{margin:0}body{background:var(--papel);color:var(--tinta);font:17px/1.6 var(--sans)}
a{color:inherit}.hoja{max-width:1120px;margin:0 auto;padding:0 16px}
.cab{border-bottom:3px double var(--linea)}.cab .hoja{display:flex;align-items:center;gap:14px;padding-top:14px;padding-bottom:10px;flex-wrap:wrap}
.marca{display:flex;align-items:center;gap:12px;text-decoration:none}.marca img{width:52px;height:52px}
.marca b{font:600 clamp(26px,5vw,38px)/1 var(--serif);letter-spacing:.2px}.fecha{color:var(--gris);font-size:14px}
.l-oscuro{display:none}:root[data-theme=dark] .l-claro{display:none}:root[data-theme=dark] .l-oscuro{display:inline}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .l-claro{display:none}:root:not([data-theme=light]) .l-oscuro{display:inline}}
nav{margin-left:auto;display:flex;gap:4px;flex-wrap:wrap}nav a,.tema,.nav-b{font:14px var(--sans);text-decoration:none;padding:8px 10px;border-radius:8px;min-height:44px;display:inline-flex;align-items:center;gap:6px;background:none;border:0;color:inherit;cursor:pointer}
nav a:hover,.tema:hover,.nav-b:hover{background:var(--card)}.herr{display:flex;gap:4px;align-items:center}
.nav-b{font-weight:600;color:var(--oro-t)}nav a.nav-hoy{font-weight:700;background:linear-gradient(180deg,#E2BE6A,var(--oro));color:#1A1406;padding:8px 16px;border-radius:999px;box-shadow:0 4px 14px -6px rgba(184,137,43,.75)}nav a.nav-hoy:hover{background:linear-gradient(180deg,#EBC97A,#C69A3A);transform:translateY(-1px)}
/* 21-12-2026 (Germán, regla 494): el botón dorado «Diario de hoy» del menú (flex:0 0 auto: con overflow:hidden el celular lo achicaba a «Ed») lleva el mismo destello blanco que cruza el botón de la portada (regla 493). */
nav a.nav-hoy{position:relative;overflow:hidden;isolation:isolate;flex:0 0 auto;min-width:max-content}nav a.nav-hoy::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(110deg,transparent 30%,rgba(255,248,225,.75) 50%,transparent 70%);transform:translateX(-130%);animation:cnSecOro 7.2s linear infinite;pointer-events:none}@keyframes cnDestelloNav{0%,50%{transform:translateX(-130%)}80%,100%{transform:translateX(130%)}}nav a.nav-hoy{animation:cnGlowNav 2.6s ease-in-out infinite}@keyframes cnGlowNav{0%,100%{box-shadow:0 4px 14px -6px rgba(184,137,43,.75),inset 0 0 0 1px rgba(255,236,180,.35),inset 0 0 6px 0 rgba(255,244,210,.25)}50%{box-shadow:0 4px 14px -6px rgba(184,137,43,.75),inset 0 0 0 1px rgba(255,240,195,.85),inset 0 0 14px 2px rgba(255,246,215,.7)}}@media (prefers-reduced-motion:reduce){nav a.nav-hoy::after{animation:none;display:none}nav a.nav-hoy{animation:none}}
.nav-b svg{flex:none}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid var(--oro);outline-offset:2px}
.portada{display:grid;grid-template-columns:1.25fr 1fr;gap:40px;padding:44px 0 28px;align-items:center}
.kicker{font:600 13px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--oro-t)}
h1{font:600 clamp(32px,5.4vw,56px)/1.06 var(--serif);margin:12px 0 16px;text-wrap:balance}
.lede{font-size:19px;color:var(--tinta2);max-width:36em}
.acciones{display:flex;gap:12px;flex-wrap:wrap;margin-top:22px}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:0 22px;border-radius:999px;font-weight:600;text-decoration:none;transition:transform .18s cubic-bezier(.2,.8,.2,1),box-shadow .18s}
.btn.oro{background:var(--oro);color:#1A1406;box-shadow:0 6px 18px -8px rgba(184,137,43,.8)}.btn.oro:hover{transform:translateY(-1px)}.btn.oro:active{transform:translateY(0)}
.btn.linea{border:1.5px solid var(--linea)}.btn.linea:hover{border-color:var(--oro)}
.tarjeta{background:var(--card);border:1px solid var(--linea);border-radius:18px;padding:22px}
.edicion h2{font:600 24px/1.2 var(--serif);margin:6px 0 10px}.edicion ul{margin:12px 0 0;padding:0;list-style:none;columns:2;column-gap:20px;font-size:14px;color:var(--gris)}
.edicion li{break-inside:avoid;padding:3px 0}.edicion li::before{content:"·";color:var(--oro);margin-right:6px}
section{padding:28px 0;border-top:1px solid var(--linea)}h3{font:600 26px/1.2 var(--serif);margin:0 0 4px}.sub{color:var(--gris);font-size:14px;margin:0 0 18px}
.vivo{display:inline-flex;align-items:center;gap:6px}.vivo::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--rojo);animation:latido 2s infinite}
@keyframes latido{0%,100%{opacity:1}50%{opacity:.25}}@media (prefers-reduced-motion:reduce){.vivo::before{animation:none}.btn{transition:none}}
.cifras{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.cifra{background:var(--card);border:1px solid var(--linea);border-radius:14px;padding:12px 14px}.cifra small{display:block;color:var(--gris);font-size:12.5px}
.cifra b{font:600 21px/1.3 var(--serif);font-variant-numeric:tabular-nums}
.tabla-vis{width:100%;border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}.tabla-vis th,.tabla-vis td{padding:7px 10px;border-bottom:1px solid var(--linea);text-align:right;white-space:nowrap}
.tabla-vis th{font-size:13px;color:var(--gris);font-weight:600}.tabla-vis th:first-child,.tabla-vis td:first-child{text-align:left}.tabla-vis th[colspan]{text-align:center}
.tabla-vis td:first-child{font-variant-numeric:normal}.cifras.c4{grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.dos.d2{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
@media (max-width:560px){.tabla-vis{font-size:14px}.tabla-vis th,.tabla-vis td{padding:6px 7px}.tabla-vis th:first-child,.tabla-vis td:first-child{position:sticky;left:0;z-index:1;background:var(--card);box-shadow:1px 0 0 var(--linea)}}.var{font-size:13px;margin-left:4px}.sube{color:var(--verde)}.baja{color:var(--rojo)}
.cifra a{font-size:12px;color:var(--gris)}
.cifra.c2{display:flex;flex-direction:column;gap:2px}.cifra.c2 .cv{margin-top:auto}.vivo-grupo+.vivo-grupo{margin-top:30px}.vivo-tit{font:600 13px/1 var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--oro-t);margin:0 0 9px}
.dos{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin-top:14px}
.titulares h4{font:600 13px/1 var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--oro-t);margin:0 0 8px}
.titulares ol{margin:0;padding-left:18px}.titulares li{margin:0 0 9px;font-size:15.5px;line-height:1.45}.titulares li a{text-decoration:none}.titulares li a:hover{text-decoration:underline}
.titulares .m{color:var(--gris);font-size:12.5px;white-space:nowrap}
.archivo{display:flex;flex-wrap:wrap;gap:8px}.archivo a{border:1px solid var(--linea);border-radius:999px;padding:10px 14px;text-decoration:none;font-size:14px;min-height:44px;display:inline-flex;align-items:center}
.archivo a:hover{border-color:var(--oro)}.archivo a[hidden]{display:none}
.arch-pie{display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap;margin-top:12px}.arch-pie[hidden]{display:none}
.arch-mas{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 2px;background:none;border:0;border-radius:0;cursor:pointer;
color:var(--oro-t);font:600 12.5px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;box-shadow:inset 0 -1px 0 color-mix(in srgb,var(--oro) 45%,transparent);transition:box-shadow .2s,color .2s}
.arch-mas:hover{box-shadow:inset 0 -2px 0 var(--oro)}.arch-mas svg{flex:none;transition:transform .28s cubic-bezier(.2,.7,.2,1)}.arch-mas.abierto svg{transform:rotate(180deg)}
.am-cuenta{font-size:13px;color:var(--gris);font-variant-numeric:tabular-nums}
@media (prefers-reduced-motion:reduce){.arch-mas,.arch-mas svg{transition:none}}
.socios{display:grid;grid-template-columns:1.4fr 1fr;gap:20px;align-items:center}
.precio{font:600 30px/1 var(--serif);color:var(--oro-t)}
.pie{color:var(--gris);font-size:13.5px;padding:26px 0 40px;border-top:3px double var(--linea)}
.aviso{color:var(--gris);font-size:14px}
form.clave{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}form.clave input{flex:1 1 220px;min-height:48px;border-radius:12px;border:1.5px solid var(--linea);padding:0 14px;font-size:17px;background:var(--card);color:var(--tinta)}
form.clave button{min-height:48px;border-radius:999px;border:0;background:var(--oro);color:#1A1406;font-weight:600;padding:0 22px;cursor:pointer}
.idioma{font-weight:700;letter-spacing:.06em;border:1.5px solid var(--linea)!important;border-radius:999px!important;padding:8px 12px!important}
.idioma:hover{border-color:var(--oro)!important}
button.btn{border:0;cursor:pointer;font:inherit;font-weight:600}
.dlg-pub{border:none;border-radius:16px;padding:0;max-width:520px;width:calc(100% - 24px);background:var(--card);color:var(--tinta);box-shadow:0 24px 60px -20px rgba(0,0,0,.5)}
.dlg-pub::backdrop{background:rgba(5,12,24,.6)}.pub-form{padding:24px;display:flex;flex-direction:column;gap:10px;position:relative}
.pub-form h3{margin:0 34px 0 0}.pub-form label{display:flex;flex-direction:column;gap:4px;font-size:14px;font-weight:600}.pub-form label[hidden]{display:none}
.pub-form input,.pub-form select,.pub-form textarea{font:16px var(--sans);padding:10px;border:1.5px solid var(--linea);border-radius:10px;background:var(--papel);color:var(--tinta)}
.pub-form .pub-ok{flex-direction:row;align-items:flex-start;gap:8px;font-weight:400}.pub-form .pub-ok input{margin-top:3px}
.pub-hp{position:absolute!important;left:-9999px!important;width:1px;height:1px;overflow:hidden}
.pub-cerrar{position:absolute;top:12px;right:12px;width:36px;height:36px;border-radius:50%;border:1px solid var(--linea);background:none;color:inherit;cursor:pointer;font-size:16px}
.pub-enviar{min-height:48px;border-radius:999px;border:0;background:var(--oro);color:#1A1406;font-weight:700;font-size:16px;cursor:pointer}.pub-enviar:disabled{opacity:.6;cursor:wait}
.pub-estado{min-height:1.4em;margin:0;font-weight:600}
.marcas{padding:22px 0 8px;border-top:1px solid var(--linea)}.marcas h4{font:600 12px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--oro-t);margin:0 0 12px;text-align:center}
.cinta{overflow:hidden;-webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.pista{display:flex;gap:18px;width:max-content;animation:cinta 28s linear infinite}.cinta:hover .pista,.cinta:focus-within .pista{animation-play-state:paused}
@keyframes cinta{to{transform:translateX(calc(-50% - 9px))}}
.marca-a{display:flex;align-items:center;gap:10px;height:72px;min-width:190px;justify-content:center;padding:0 22px;border-radius:14px;border:1px solid var(--linea);background:var(--mf);color:var(--mc);text-decoration:none;cursor:pointer;font:700 17px var(--sans)}
.marca-a img{max-height:40px;max-width:170px;width:auto;height:auto;display:block}.marca-a:hover{border-color:var(--oro)}
@media (prefers-reduced-motion:reduce){.pista{animation:none;flex-wrap:wrap;justify-content:center;width:auto}.pista [aria-hidden=true]{display:none}}
/* 13-11-2026 · portada de lujo: noche azul, oro y marfil; tipografía Cormorant Garamond; escudo de la Cofradía como marca de agua */
:root{--noche:#06121F;--noche2:#0B1F3A;--marfil:#F6F1E6;--oro-l:#E6C77A;--display:'Cormorant Garamond','Iowan Old Style','Palatino Linotype',Georgia,serif}
.lujo{position:relative;overflow:hidden;background:radial-gradient(1200px 520px at 78% 30%,#12305a 0%,var(--noche2) 46%,var(--noche) 100%);color:var(--marfil);border-bottom:1px solid rgba(230,199,122,.28)}
.lujo::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,transparent 0,rgba(230,199,122,.35) 50%,transparent 100%) top/100% 1px no-repeat,
 repeating-linear-gradient(90deg,rgba(255,255,255,.025) 0 1px,transparent 1px 120px);pointer-events:none}
.agua{position:absolute;right:-90px;top:50%;width:min(660px,62vw);transform:translateY(-50%);opacity:.075;pointer-events:none;user-select:none}
.lujo-in{position:relative;display:grid;grid-template-columns:1.3fr 1fr;gap:32px;align-items:center;padding:64px 16px 58px}
.lujo .kicker{color:var(--oro-l)}.lujo h1{font:600 clamp(38px,6vw,68px)/1.02 var(--display);letter-spacing:-.4px;color:#FFFDF8;margin:14px 0 18px;max-width:570px}
.lujo h1 em{font-style:italic;color:var(--oro-l)}.lujo .lede{color:#D8D2C4;font-size:19px}
.btn.claro{border:1px solid rgba(230,199,122,.55);color:var(--marfil)}.btn.claro:hover{background:rgba(230,199,122,.08)}
/* 08-12-2026: «Datos para Turistas» en plateado, distinto del dorado de «Leer Edición de hoy» */
.btn.plata{background:linear-gradient(180deg,#F4F6F9 0%,#D5DAE1 48%,#B9C0CA 100%);color:#0B1F3A;border:1px solid rgba(255,255,255,.55);box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8)}.btn.plata:hover{transform:translateY(-1px);filter:brightness(1.04)}.btn.plata:active{transform:translateY(0)}a.btn.plata[href="/bienvenida"]{position:relative;overflow:hidden;isolation:isolate;animation:cnSecPlataGlow 7.2s linear infinite}a.btn.plata[href="/bienvenida"]::after{content:"";position:absolute;inset:0;z-index:-1;border-radius:inherit;background:linear-gradient(110deg,transparent 24%,rgba(255,255,255,.55) 40%,#fff 47%,#fff 53%,rgba(255,255,255,.55) 60%,transparent 76%);filter:drop-shadow(0 0 6px rgba(255,255,255,.9)) brightness(1.15);transform:translateX(-130%);animation:cnSecPlata 7.2s linear infinite;pointer-events:none}@keyframes cnSecOro{0%{transform:translateX(-52%)}9%{transform:translateX(52%)}9.01%,100%{transform:translateX(130%)}}@keyframes cnSecPlata{0%,8.99%{transform:translateX(-130%)}9%{transform:translateX(-52%)}18%{transform:translateX(52%)}18.01%,100%{transform:translateX(130%)}}@keyframes cnSecPlataGlow{0%,9%{box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8),-40px 5px 34px 0 rgba(226,238,255,0)}11.25%{box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8),-22px 5px 36px 1px rgba(226,238,255,.22)}13.5%{box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8),0 5px 38px 2px rgba(232,242,255,.34)}15.75%{box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8),22px 5px 36px 1px rgba(226,238,255,.22)}18%,100%{box-shadow:0 6px 18px -8px rgba(200,210,225,.7),inset 0 1px 0 rgba(255,255,255,.8),40px 5px 34px 0 rgba(226,238,255,0)}}@media (prefers-reduced-motion:reduce){a.btn.plata[href="/bienvenida"]{animation:none}a.btn.plata[href="/bienvenida"]::after,nav a.nav-hoy::after,.lujo .btn.oro.cn-glow::after{animation:none;display:none}}
.sellos{display:flex;flex-wrap:wrap;gap:8px 22px;list-style:none;padding:0;margin:26px 0 0;font-size:13.5px;color:#BFB7A6;letter-spacing:.03em}
.sellos li{display:flex;align-items:baseline}.sellos li::before{content:"◆";color:var(--oro-l);font-size:9px;margin-right:8px;flex:none;position:relative;top:-2px}
.pizarra{position:relative;background:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,.025));border:1px solid rgba(230,199,122,.32);border-radius:20px;padding:22px 22px 16px;
 box-shadow:0 30px 80px -30px rgba(0,0,0,.65),inset 0 1px 0 rgba(255,255,255,.08);backdrop-filter:blur(6px)}
.piz-cab{display:flex;justify-content:space-between;align-items:center;font:600 12px/1 var(--sans);letter-spacing:.16em;text-transform:uppercase;color:var(--oro-l);margin-bottom:10px}
.piz-cab span{color:#9FB0C6;letter-spacing:.06em;text-transform:none;font-weight:500}
.piz-fila{display:grid;grid-template-columns:1fr 150px;gap:12px;align-items:center;padding:12px 0;border-top:1px solid rgba(230,199,122,.14)}
.piz-fila small{display:block;color:#AFB9C8;font-size:12.5px;letter-spacing:.02em}.piz-fila b{font:600 27px/1.15 var(--sans);color:#FFFDF8;font-variant-numeric:lining-nums tabular-nums;letter-spacing:-.01em}
.piz-fila .var{font-size:12.5px;margin-left:6px;white-space:nowrap}.piz-fila .nw{white-space:nowrap}.piz-fila svg{width:150px;height:46px;display:block}
.lujo .sube{color:#7DDBA6}.lujo .baja{color:#F4A39C}
.piz-pie{font-size:11.5px;color:#8E9AAB;margin-top:8px}
.secc{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.sec-card{position:relative;background:var(--card);border:1px solid var(--linea);border-radius:16px;padding:18px 18px 16px;display:grid;grid-template-columns:44px 1fr;gap:14px;align-items:start;
 transition:transform .2s cubic-bezier(.2,.8,.2,1),box-shadow .2s,border-color .2s}
.sec-card:hover{transform:translateY(-2px);border-color:var(--oro);box-shadow:0 14px 34px -22px rgba(11,31,58,.45)}
.sec-card svg{width:44px;height:44px;color:var(--oro-t)}.sec-card b{display:block;font:600 19px/1.2 var(--display);margin-bottom:3px}.sec-card p{margin:0;font-size:13.5px;color:var(--gris);line-height:1.45}
.titulo-lujo{font:600 clamp(28px,3.6vw,40px)/1.1 var(--display);margin:0 0 6px;letter-spacing:-.2px}
/* 19-11-2026 · lectura por voz en la portada: tarjeta marfil con marco de oro (como la galería), ícono en la noche azul de la portada */
.vozp{position:relative;display:grid;grid-template-columns:76px 1fr;gap:24px;align-items:start;background:var(--card);border:1px solid var(--linea);border-radius:22px;padding:32px 32px 26px;margin:36px 0 8px;box-shadow:0 18px 40px -30px rgba(11,31,58,.5)}
.vozp::after{content:"";position:absolute;inset:7px;border:1px solid rgba(184,137,43,.28);border-radius:16px;pointer-events:none}
.vozp-ico{width:76px;height:76px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(160deg,var(--noche2),var(--noche));color:var(--oro-l);border:1px solid rgba(230,199,122,.5)}
.vozp-ico svg{width:40px;height:40px;display:block}
.vozp h2{font:600 clamp(28px,3.6vw,40px)/1.1 var(--display);margin:10px 0 10px;letter-spacing:-.2px;text-wrap:balance}
.vozp .lede{max-width:46em;margin:0}
.vozp-pasos{list-style:none;counter-reset:vp;display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:22px 0 0;padding:0}
.vozp-pasos li{counter-increment:vp;position:relative;border:1px solid var(--linea);border-radius:14px;padding:14px 14px 14px 52px;font-size:14.5px;line-height:1.5;color:var(--tinta2)}
.vozp-pasos li::before{content:counter(vp);position:absolute;left:14px;top:13px;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font:700 14px/1 var(--sans);background:var(--oro);color:#1A1406}
.vozp .acciones{margin-top:20px}
.vozp-nota{font-size:13px;line-height:1.5;color:var(--gris);margin:12px 0 0;max-width:60em}
@media (max-width:600px){.vozp{grid-template-columns:1fr;gap:14px;padding:24px 18px 20px;margin-top:26px}.vozp-ico{width:58px;height:58px}.vozp-ico svg{width:30px;height:30px}.vozp .lede{font-size:17px;line-height:1.55}.vozp .acciones .btn{width:100%}}
/* 15-11-2026 (Germán: «que se vea más armónico y compacto, hay muchos espacios entremedio»): filas justificadas. Cada tarjeta crece
   en proporción al ancho/alto de su imagen (--r): en una fila todas las imágenes quedan de la MISMA altura y la fila llena el ancho,
   sin huecos. Bajo 900 px: dos columnas con marcos iguales; bajo 600 px: una columna. */
.galeria{display:grid;gap:16px}.g-fila{display:flex;gap:16px;align-items:stretch}
.cab .fecha{display:none}
.galeria figure{--p:10px;box-sizing:border-box;flex:var(--r) 1 0;min-width:0;margin:0;background:#FBF8F1;border:1px solid var(--linea);border-radius:16px;padding:var(--p);box-shadow:0 18px 40px -30px rgba(11,31,58,.5);position:relative;display:flex;flex-direction:column}
.galeria figure::after{content:"";position:absolute;inset:6px;border:1px solid rgba(184,137,43,.28);border-radius:12px;pointer-events:none}
.galeria img{width:100%;height:auto;aspect-ratio:var(--r);object-fit:contain;display:block;border-radius:8px;background:var(--f,#fff)}.galeria figcaption{font-size:13px;line-height:1.4;color:#5B6472;padding:9px 4px 1px}
.galeria figcaption b{display:block;font:600 17px/1.2 var(--display);color:#0B1F3A}
@media (max-width:899px){.galeria{grid-template-columns:1fr 1fr;gap:14px}.g-fila{display:contents}.galeria img{aspect-ratio:4/3}}
@media (max-width:600px){.galeria{grid-template-columns:1fr}.galeria img{aspect-ratio:var(--r);max-height:420px}}
.puente{position:relative;overflow:hidden;background:linear-gradient(160deg,var(--noche2),var(--noche));color:var(--marfil);border-radius:24px;padding:44px 36px;margin:34px 0;border:1px solid rgba(230,199,122,.3)}
.puente .agua{right:-140px;width:520px;opacity:.06}.puente .kicker{color:var(--oro-l)}.puente h2{font:600 clamp(30px,4vw,46px)/1.05 var(--display);color:#FFFDF8;margin:10px 0 10px}
.puente p.lede{color:#D8D2C4;max-width:44em}
.pilares{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin:22px 0}
.pilar{border:1px solid rgba(230,199,122,.22);border-radius:14px;padding:14px 16px;background:rgba(255,255,255,.03)}
.pilar b{display:block;font:600 18px/1.2 var(--display);color:var(--oro-l);margin-bottom:4px}.pilar span{font-size:13.5px;color:#C9C2B3;line-height:1.45}
.precio-lujo{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 18px;margin:8px 0 18px}
.precio-lujo .monto{font:600 46px/1 var(--display);color:#FFFDF8}.precio-lujo .monto small{font-size:17px;color:#BFB7A6;font-family:var(--sans)}
.precio-lujo .extra{font-size:14px;color:#D8D2C4}.legal{font-size:12px;color:#8E9AAB;margin:14px 0 0;max-width:60em}
.pie-agua{display:block;width:64px;height:64px;margin:0 0 10px;opacity:.85}
/* 08-12-2026: en computador la Pizarra del día parte a la altura de «Chile y el mundo,» (alto del kicker + margen del título) */
@media (min-width:981px){.lujo-in>.pizarra{align-self:start;margin-top:41px}}
@media (max-width:980px){.lujo-in{grid-template-columns:1fr;gap:30px;padding:44px 16px}.agua{width:520px;right:-180px;top:30%}}
/* 15-11-2026 (Germán: «estandarizar el largo de los 3 botones de la portada»): los tres miden lo mismo en todo tamaño de pantalla;
   en el celular van uno bajo otro a todo el ancho y desde 601 px en dos columnas iguales */
.lujo .acciones{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));max-width:36rem;margin-top:40px}   /* 08-12-2026: más aire bajo la nota del correo */
.lujo .acciones .btn{justify-content:center;text-align:center;padding:0 14px;white-space:nowrap}
@media (max-width:600px){.lujo .acciones{grid-template-columns:minmax(0,1fr);max-width:none}}
/* 21-12-2026 (Germán, regla 502): la portada tiene 4 botones (Leer Edición, Datos para Turistas, Dashboard Financiero y Podcast), en 2 columnas en computador y tablet y en 1 en celular; «Mercados en vivo» pasó al pie de página. */
/* 21-12-2026 (Germán, regla 495, capturas del celular): más aire vertical en la portada: entre el texto y la caja de suscripción, entre la nota de la caja y los botones, y entre los sellos y la Pizarra del día. Solo se agranda, nunca se achica. */
.lujo .cnl{margin:48px 0 8px}.lujo .acciones{margin-top:56px}@media (max-width:980px){.lujo .lujo-in{gap:64px}}
/* 21-12-2026 (Germán, regla 497): un poco menos de espacio entre el menú y la cinta de indicadores (era 28 px, el padding general de section). */
section.lujo{padding-top:16px}
/* 21-12-2026 (Germán): la mitad de quienes llegan a la portada no entra al diario. El botón «Leer Edición de hoy» brilla: halo dorado que respira, un destello que lo cruza cada 4 s e invita a entrar. Sin movimiento si el lector lo pidió (reduced motion). */
.lujo .btn.oro.cn-glow{position:relative;overflow:hidden;isolation:isolate;font-weight:700;background:linear-gradient(180deg,#F2CF79 0%,#D9AA45 52%,#B8892B 100%);border:1px solid rgba(255,236,180,.7);animation:cnGlow 2.6s ease-in-out infinite}.lujo .btn.oro.cn-glow::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(110deg,transparent 30%,rgba(255,248,225,.75) 50%,transparent 70%);transform:translateX(-130%);animation:cnSecOro 7.2s linear infinite;pointer-events:none}.lujo .btn.oro.cn-glow:hover,.lujo .btn.oro.cn-glow:focus-visible{animation:none;box-shadow:0 0 0 3px rgba(242,208,122,.55),0 0 34px 8px rgba(232,190,90,.6)}@keyframes cnGlow{0%,100%{box-shadow:0 0 0 0 rgba(255,210,100,.75),0 0 18px 4px rgba(242,196,90,.5)}50%{box-shadow:0 0 0 10px rgba(255,210,100,0),0 0 44px 14px rgba(255,205,95,.78)}}@keyframes cnDestello{0%,50%{transform:translateX(-130%)}80%,100%{transform:translateX(130%)}}@media (prefers-reduced-motion:reduce){.lujo .btn.oro.cn-glow,.lujo .btn.oro.cn-glow::after{animation:none}.lujo .btn.oro.cn-glow{box-shadow:0 0 0 3px rgba(232,190,90,.45),0 0 24px 4px rgba(232,190,90,.45)}.lujo .btn.oro.cn-glow::after{display:none}}
/* 15-11-2026, 11:58 (Germán: «al verlos con la pantalla horizontal deberían quedar los 3 botones horizontalmente en una misma línea»):
   celular horizontal y tablet (601 a 980 px, portada en una columna): los 3 en una fila, iguales; la letra baja un poco solo si hace falta */
@media (min-width:601px) and (max-width:980px){.lujo .acciones{grid-template-columns:repeat(2,minmax(0,1fr));max-width:none}.lujo .acciones .btn{padding:0 8px;font-size:clamp(13px,2.25vw,17px)}}
/* 15-11-2026: en celulares de 320 a 375 px la pizarra (cifra grande + gráfico de 150 px) ensanchaba la columna a 362 px y la portada
   se cortaba por la derecha (título y texto incluidos). La columna ya no pasa del ancho de la pantalla y la pizarra se ajusta */
@media (max-width:980px){.lujo-in{grid-template-columns:minmax(0,1fr)}.piz-fila .var{display:block;margin:2px 0 0}}
@media (max-width:420px){.pizarra{padding:18px 16px 14px}.piz-fila{grid-template-columns:minmax(0,1fr) 104px;gap:10px}.piz-fila svg{width:104px;height:40px}.piz-fila b{font-size:24px}.piz-fila small{font-size:12px}}
@media (max-width:820px){.portada,.socios{grid-template-columns:1fr;gap:22px}.portada{padding-top:26px}nav{margin-left:0;width:100%;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}nav a{white-space:nowrap}.edicion ul{columns:1}}
/* 13-11-2026 · cabecera fija (Germán: «el header debe mantenerse fijo, para que siempre esté visible») */
html{scroll-padding-top:calc(var(--alto-cab,112px) + 12px)}
.cab{position:sticky;top:0;z-index:60;background:rgba(251,248,241,.95);-webkit-backdrop-filter:saturate(1.3) blur(10px);backdrop-filter:saturate(1.3) blur(10px)}
:root[data-theme=dark] .cab{background:rgba(14,21,34,.95)}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .cab{background:rgba(14,21,34,.95)}}
.cab.pegado{box-shadow:0 14px 30px -22px rgba(6,18,31,.6)}
@media (max-width:1000px){.cab .hoja{padding-top:8px;padding-bottom:4px;gap:2px 10px}.marca img{width:42px;height:42px}.marca b{font-size:27px}
 .herr{order:1;margin-left:auto}nav{order:2;margin-left:0;width:100%;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
 nav::-webkit-scrollbar{display:none}nav.mas{-webkit-mask-image:linear-gradient(90deg,#000 80%,transparent);mask-image:linear-gradient(90deg,#000 80%,transparent)}
 nav a,.nav-b{white-space:nowrap;padding:8px 9px}}
@media print{.cab{position:static;box-shadow:none}}
/* 13-11-2026 · Buzón de sugerencias en tres pasos */
.dlg-buzon{max-width:680px}.dlg-buzon [hidden]{display:none!important}.buzon-fin{padding:0 34px}.dlg-buzon .pub-form{max-height:min(90vh,900px);overflow:auto;gap:12px}
.pasos{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:2px 40px 0 0}.pasos i{height:4px;border-radius:4px;background:var(--linea)}.pasos i.si{background:var(--oro)}
.pub-form fieldset{border:1px solid var(--linea);border-radius:14px;padding:12px 14px 14px;margin:0 0 10px}.pub-form legend{font-weight:700;font-size:15px;padding:0 6px}
.ayuda{display:block;font-weight:400;color:var(--gris);font-size:12.5px;margin:0 0 8px}
.chips{display:flex;flex-wrap:wrap;gap:8px}.pub-form .chip{position:relative;display:inline-flex;flex-direction:row;font-weight:500;gap:0}
.chip input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
.chip span{display:inline-flex;align-items:center;min-height:44px;padding:8px 15px;border:1.5px solid var(--linea);border-radius:999px;font-size:14.5px;cursor:pointer;user-select:none;background:var(--papel)}
.chip span:hover{border-color:var(--oro)}.chip input:checked+span{background:var(--oro);border-color:var(--oro);color:#1A1406;font-weight:600}
.chip input:checked+span::before{content:"✓";margin-right:7px;font-weight:800}.chip input:focus-visible+span,.nps input:focus-visible+span{outline:3px solid var(--oro);outline-offset:2px}
.nps{display:grid;grid-template-columns:repeat(11,1fr);gap:5px}.pub-form .nps label{display:block;position:relative;font-weight:600}
.nps input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
.nps span{display:flex;align-items:center;justify-content:center;min-height:44px;border:1.5px solid var(--linea);border-radius:10px;cursor:pointer;background:var(--papel);font-variant-numeric:tabular-nums}
.nps span:hover{border-color:var(--oro)}.nps input:checked+span{background:var(--tinta);color:var(--papel);border-color:var(--tinta)}
.nps-ej{display:flex;justify-content:space-between;font-size:12px;color:var(--gris);margin-top:6px}
.dos-campos{display:grid;grid-template-columns:1fr 1fr;gap:10px}.ts{min-height:70px}
.buzon-nav{display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap}.buzon-nav .pub-enviar{padding:0 26px}.buzon-nav .btn{min-height:48px}
.buzon-ok{text-align:center;padding:10px 0}.sello-ok{width:64px;height:64px;margin:4px auto 6px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--oro);color:#1A1406;font:800 30px/1 var(--sans)}
.buzon-ok h3{margin:0 0 6px}.buzon-msg{color:var(--tinta2);margin:0 auto 16px;max-width:34em}
@media (max-width:540px){.dos-campos{grid-template-columns:1fr}.nps{grid-template-columns:repeat(6,1fr)}.chip span{font-size:14px;padding:8px 13px}}
/* 13-11-2026 · Panel de Control */
.barras{display:flex;flex-direction:column;gap:8px}.barra{display:grid;grid-template-columns:minmax(120px,38%) 1fr auto;gap:10px;align-items:center;font-size:14px}
.bb{height:12px;background:var(--linea);border-radius:6px;overflow:hidden}.bb i{display:block;height:100%;border-radius:6px}.barra b{font-variant-numeric:tabular-nums}.barras.con-nota .barra{grid-template-columns:minmax(52px,22%) 1fr 3.2em 7.2em;column-gap:12px}.barras.con-nota .barra b{text-align:right}.barras.con-nota .bnota{padding-left:14px;border-left:1px solid var(--linea);color:var(--gris);font-size:12.5px;white-space:nowrap}
.calor{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px}.cel{border-radius:12px;padding:12px 14px;background:rgba(184,137,43,var(--a));color:var(--tinta);border:1px solid rgba(184,137,43,.35)}
.enlace{background:none;border:0;padding:0;font:inherit;color:var(--oro-t);text-decoration:underline;text-underline-offset:2px;cursor:pointer}
.cel b{display:block;font-size:15px}.cel span{font-size:12.5px}.tabla-buzon .m{color:var(--gris);font-size:13px}
`;

const SCRIPT = `
(function(){var r=document.documentElement,b=document.getElementById('tema');function g(){try{return localStorage.getItem('cn-tema')}catch(e){return null}}
var t=g();if(t==='oscuro')t='dark';else if(t==='claro')t='light';if(t)r.setAttribute('data-theme',t);if(b)b.addEventListener('click',function(){var o=r.getAttribute('data-theme')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light');
var n=o==='dark'?'light':'dark';r.setAttribute('data-theme',n);try{localStorage.setItem('cn-tema',n)}catch(e){}});
var t0=Date.now();setInterval(function(){if(Date.now()-t0>12e5&&document.visibilityState==='visible')location.reload()},6e4);})();
// 13-11-2026 · formulario de publicidad (el mismo del boletín): llega a Germán por la planilla, sin mostrar sus datos
(function(){var dlg=document.getElementById('dlgPub');if(!dlg)return;var f=dlg.querySelector('form'),st=dlg.querySelector('.pub-estado'),sub=document.getElementById('dlgPubSub');
function en(){return document.documentElement.lang==='en'}
// 10-12-2026 22:48 (regla 197, Germán: «le falta que agregues un filtro que indique qué Auspicio desea contratar»): si la consulta es
// de publicidad, el formulario pide el plan (Principal, Sección, Carrusel o «Aún no lo decido»), viene marcado con el plan del botón que se
// tocó y el plan elegido viaja en «interés» («Auspicio · Patrocinador de Sección»), la misma columna de siempre de la planilla.
var pl=f.querySelector('.pub-plan'),ps=f.plan,esAus=false;
function rotulo(i){sub.textContent=i==='Cofrade News'?(en()?'To advertise your company in Cofrade News.':'Para publicitar su empresa en Cofrade News.'):(en()?'Inquiry for ':'Consulta para ')+i+'.'}
function abrir(i){f.reset();f.interes.value=i;st.textContent='';rotulo(i);
esAus=!!pl&&(i==='Cofrade News'||/^Auspicio/.test(i));if(pl){pl.hidden=!esAus;ps.required=esAus;var k=i.replace(/^Auspicio · /,'');for(var o=0;o<ps.options.length;o++)if(ps.options[o].value&&ps.options[o].value===k)ps.selectedIndex=o}
if(dlg.showModal)dlg.showModal();else dlg.setAttribute('open','');setTimeout(function(){try{f.nombre.focus()}catch(e){}},60)}
function cerrar(){if(dlg.close)dlg.close();else dlg.removeAttribute('open')}
document.querySelectorAll('.pub-abrir').forEach(function(b){b.addEventListener('click',function(ev){ev.preventDefault();abrir(b.getAttribute('data-interes')||'Cofrade News')})});
if(ps)ps.addEventListener('change',function(){if(esAus&&ps.value)rotulo('Auspicio · '+ps.value)});
dlg.querySelector('.pub-cerrar').addEventListener('click',cerrar);dlg.addEventListener('click',function(ev){if(ev.target===dlg)cerrar()});
if(location.hash==='#publicitar')setTimeout(function(){abrir('Cofrade News')},300);
f.addEventListener('submit',function(ev){ev.preventDefault();if(f.sitio_web.value)return;
if(!f.nombre.value.trim()||!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email.value.trim())||!f.mensaje.value.trim()){st.textContent=en()?'Please enter your name, a valid email and your message.':'Complete nombre, un email válido y su mensaje.';return}
if(esAus&&!ps.value){st.textContent=en()?'Please choose which sponsorship you would like.':'Elija qué auspicio desea contratar.';try{ps.focus()}catch(e){}return}
if(!f.acepto.checked){st.textContent=en()?'Please accept the use of your data so we can reply.':'Debe aceptar el uso de sus datos para que podamos responderle.';return}
if(esAus)f.interes.value='Auspicio · '+ps.value;
var bt=f.querySelector('.pub-enviar');bt.disabled=true;st.textContent=en()?'Sending…':'Enviando…';
fetch('/contacto',{method:'POST',body:new URLSearchParams(new FormData(f))}).then(function(r){return r.json().catch(function(){return{ok:false}})}).then(function(j){
if(j&&j.ok){st.textContent=en()?'Thank you! We received your details and will contact you shortly.':'¡Gracias! Recibimos sus datos y lo contactaremos a la brevedad.';setTimeout(cerrar,2800)}
else st.textContent=(j&&j.error)||(en()?'It could not be sent. Please try again in a moment.':'No se pudo enviar. Intente de nuevo en un momento.')})
.catch(function(){st.textContent=en()?'It could not be sent (no internet?). Please try again.':'No se pudo enviar (¿sin internet?). Intente de nuevo en un momento.'})
.finally(function(){bt.disabled=false})})})();
// 13-11-2026 · botón EN/ES: textos fijos con diccionario; titulares y cifras «En vivo» traducidos en el servidor (/en.json).
// Queda guardado en el equipo (la misma clave que usa la edición, así la edición también abre en inglés).
(function(){var r=document.documentElement,b=document.getElementById('idioma');if(!b)return;var orig=new Map(),hecho={},trad={},vueltas={},titulo0=document.title,DD={en:window.__EN||{}},D=DD.en,cur='es';
// 04-12-2026 (ajuste 62, Germán: «de la opción de los idiomas: español; inglés; portugués; francés; alemán»): la portada también en
// portugués (Brasil), francés y alemán. Textos fijos con diccionario (/i18n/portada/<l>.json); titulares del día traducidos en el
// servidor (/<l>.json); cifras, horas y fechas con reglas. El selector accesible (modulos/idiomas.js) llama a window.__trPoner.
var LOC={es:'es-CL',en:'en-US',pt:'pt-BR',fr:'fr-FR',de:'de-DE'};
var W={en:{act:'Updated at',prox:'next update',cierre:'close',mes:'over one month',sis:'Largest earthquake in 24 h · {n} above M 2.5',km:'{k} km {r} of {c}',aire:'Air',ica:'AQI',R:{E:'E',O:'W',NO:'NW',SO:'SW',NNO:'NNW',SSO:'SSW',ONO:'WNW',OSO:'WSW'}},
pt:{act:'Atualizado às',prox:'próxima atualização',cierre:'fechamento',mes:'em um mês',sis:'Maior sismo em 24 h · {n} acima de M 2,5',km:'{k} km a {r} de {c}',aire:'Ar',ica:'IQA',R:{E:'L',ENE:'LNE',ESE:'LSE'}},
fr:{act:'Mis à jour à',prox:'prochaine mise à jour',cierre:'clôture',mes:'sur un mois',sis:'Plus fort séisme en 24 h · {n} au-dessus de M 2,5',km:'à {k} km au {r} de {c}',aire:'Air',ica:'IQA',R:{}},
de:{act:'Aktualisiert um',prox:'nächste Aktualisierung',cierre:'Schluss',mes:'in einem Monat',sis:'Stärkstes Beben in 24 h · {n} über M 2,5',km:'{k} km {r} von {c}',aire:'Luft',ica:'LQI',R:{E:'O',O:'W',NE:'NO',NO:'NW',SE:'SO',SO:'SW',NNE:'NNO',NNO:'NNW',ENE:'ONO',ESE:'OSO',SSE:'SSO',SSO:'SSW',ONO:'WNW',OSO:'WSW'}}};
var MES=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
function mesL(i,l){try{return new Intl.DateTimeFormat(LOC[l],{month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(2026,i,15)))}catch(e){return MES[i]}}
function rumbo(x,l){var R=W[l].R;return R[x]!==undefined?R[x]:x}
function regla(t,l){var m,w=W[l];if(!w)return null;
if((m=t.match(/^Actualizado a las (\\d\\d:\\d\\d)(?: · próxima actualización (\\d\\d:\\d\\d))?\\. (.+)$/)))return w.act+' '+m[1]+(m[2]?' · '+w.prox+' '+m[2]:'')+'. '+(D[m[3]]||m[3]);
if((m=t.match(/^(.+) · cierre (\\d\\d-\\d\\d)$/)))return (D[m[1]]||m[1])+' · '+w.cierre+' '+m[2];
if((m=t.match(/^(.+) · (\\d\\d-\\d\\d|\\d\\d:\\d\\d)$/))&&D[m[1]])return D[m[1]]+' · '+m[2];
if((m=t.match(/^(.+) · ([a-z]+) (\\d{4})$/))&&D[m[1]]&&MES.indexOf(m[2])>=0)return D[m[1]]+' · '+mesL(MES.indexOf(m[2]),l)+' '+m[3];
if((m=t.match(/^(.+) · (\\d\\d-\\d\\d-\\d{4})$/))&&D[m[1]])return D[m[1]]+' · '+m[2];
if((m=t.match(/^([+−-]?[\\d.,]+ %) en un mes$/)))return m[1]+' '+w.mes;
if((m=t.match(/^Sismo mayor 24 h · (\\d+) sobre M 2,5$/)))return w.sis.replace('{n}',m[1]).replace('M 2,5',l==='en'?'M 2.5':'M 2,5');
if((m=t.match(/^(\\d+) km al ([NSEO]{1,3}) de (.+?)( · \\d\\d:\\d\\d)?$/)))return w.km.replace('{k}',m[1]).replace('{r}',rumbo(m[2],l)).replace('{c}',m[3])+(m[4]||'');
if((m=t.match(/^Aire · (.+)$/)))return w.aire+' · '+(D[m[1]]||m[1]);
if((m=t.match(/^ICA (\\d+) · (.*)$/)))return w.ica+' '+m[1]+' · '+(D[m[2]]||m[2]);
if(t.charAt(0)==='·')return t.split(' · ').map(function(x,i){var y=i===0?x.replace(/^·\\s*/,''):x;return (i===0?'· ':'')+(D[y]||y)}).join(' · ');
return null}
function nodos(){var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null),o=[],n;while(n=w.nextNode()){var p=n.parentNode;if(!p||/^(SCRIPT|STYLE)$/.test(p.nodeName)||p.closest('[data-no-tr]'))continue;if(n.nodeValue.trim())o.push(n)}return o}
function attrs(){return document.querySelectorAll('[aria-label],[placeholder],[title],[alt]')}
function fecha(l){document.querySelectorAll('[data-iso]').forEach(function(e){var p=e.getAttribute('data-iso').split('-').map(Number),d=new Date(Date.UTC(p[0],p[1]-1,p[2],15));
if(!orig.has(e))orig.set(e,e.textContent);e.textContent=l!=='es'?new Intl.DateTimeFormat(LOC[l],{timeZone:'America/Santiago',weekday:'long',day:'numeric',month:'long',year:'numeric'}).format(d):orig.get(e)})}
function poner(l){if(l!=='es'&&!DD[l])return;cur=l;D=DD[l]||{};var T=trad[l]||{};r.lang=l==='es'?'es-CL':l==='en'?'en':LOC[l];window.__lang=l;
nodos().forEach(function(n){if(n.parentNode&&n.parentNode.closest('[data-iso]'))return;if(!orig.has(n))orig.set(n,n.nodeValue);var o=orig.get(n),k=o.trim();
if(l==='es'){n.nodeValue=o;return}var t=D[k]!==undefined?D[k]:regla(k,l);if(t===null&&T[k]!==undefined)t=T[k];n.nodeValue=t!==null?o.replace(k,t):o});
document.title=l!=='es'?(D[titulo0]||titulo0):titulo0;
attrs().forEach(function(e){['aria-label','placeholder','title','alt'].forEach(function(a){var v=e.getAttribute(a);if(v===null)return;var key='data-o-'+a;if(!e.hasAttribute(key))e.setAttribute(key,v);var o=e.getAttribute(key);e.setAttribute(a,l!=='es'&&D[o]?D[o]:o)})});
fecha(l);b.textContent=l==='en'?'ES':'EN';b.setAttribute('aria-pressed',String(l==='en'));b.setAttribute('aria-label',l==='en'?'Ver en español':'Read in English');
try{localStorage.setItem('cofrade-idioma',l)}catch(e){}
try{document.dispatchEvent(new CustomEvent('cofrade-idioma',{detail:l}))}catch(e){}
if(l!=='es'&&!hecho[l]){hecho[l]=true;vueltas[l]=0;pedir(l)}}
function pedir(l){var v=vueltas[l]||0;fetch('/'+l+'.json'+(v?'?v='+v:''),{cache:v?'no-store':'default'}).then(function(x){return x.ok?x.json():{}}).then(function(j){j=j&&typeof j==='object'?j:{};var f=+j.__faltan||0;delete j.__faltan;
trad[l]=Object.assign(trad[l]||{},j);if(cur===l)poner(l);if(f>0&&v<6){vueltas[l]=v+1;setTimeout(function(){pedir(l)},2500)}}).catch(function(){})}
function cargar(l){if(DD[l]||l==='es')return Promise.resolve(true);return fetch('/i18n/portada/'+l+'.json').then(function(x){return x.ok?x.json():null}).then(function(j){if(!j||typeof j!=='object')return false;DD[l]=j;return true}).catch(function(){return false})}
window.__trIdiomas=['en','pt','fr','de'];window.__trCargar=cargar;
window.__trPoner=function(l){l=String(l||'es').slice(0,2);if(l==='es'||DD[l])return poner(l);cargar(l).then(function(ok){if(ok)poner(l)})};
b.addEventListener('click',function(){poner(cur==='en'?'es':'en')});
try{var g=localStorage.getItem('cofrade-idioma');if(g&&g!=='es'&&W[g])window.__trPoner(g)}catch(e){}})();`;

// 14-11-2026 (Germán: «un botón muy discreto, sobrio y elegante que diga "Ver más"»): el Archivo muestra 12 ediciones y el botón
// abre las anteriores de a 12; con todas a la vista, «Ver menos» vuelve a las 12. Sin JavaScript, las 12 siguen ahí.
function archivoMas(total) {
  if (total <= MAX_ARCHIVO) return "";
  return `<div class="arch-pie" id="archPie" hidden><button type="button" class="arch-mas" id="archMas" aria-controls="archivoLista" aria-expanded="false" data-no-tr `
    + `data-paso="${MAX_ARCHIVO}"><span class="am-tx">Ver más</span><svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true" fill="none" `
    + `stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg></button>`
    + `<span class="am-cuenta" id="archCuenta" aria-live="polite" data-no-tr></span></div><script>${ARCHIVO_JS}</script>`;
}
const ARCHIVO_JS = `(function(){var b=document.getElementById('archMas');if(!b)return;document.getElementById('archPie').hidden=false;var L=[].slice.call(document.querySelectorAll('#archivoLista a')),
paso=+b.getAttribute('data-paso')||12,c=document.getElementById('archCuenta'),tx=b.querySelector('.am-tx');
function en(){return document.documentElement.lang==='en'}
function vis(){var n=0;L.forEach(function(a){if(!a.hidden)n++});return n}
function rotulo(){var n=vis(),t=L.length,todo=n>=t;tx.textContent=todo?(en()?'See less':'Ver menos'):(en()?'See more':'Ver más');
b.setAttribute('aria-expanded',String(n>paso));b.classList.toggle('abierto',todo);
var r=t-n;c.textContent=n>paso?(en()?n+' of '+t+' editions':n+' de '+t+' ediciones'):(en()?r+' earlier':r+(r===1?' anterior':' anteriores'))}
b.addEventListener('click',function(){var n=vis();
if(n>=L.length){L.forEach(function(a,i){a.hidden=i>=paso});var s=document.getElementById('archivo');
if(s&&s.getBoundingClientRect().top<0)s.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
else{var p=null;L.forEach(function(a,i){if(i<n+paso&&a.hidden){a.hidden=false;if(!p)p=a}});if(p&&document.activeElement===b&&b.matches(':focus-visible'))p.focus()}
rotulo()});
var idi=document.getElementById('idioma');if(idi)idi.addEventListener('click',function(){setTimeout(rotulo,0)});rotulo();
document.addEventListener('DOMContentLoaded',rotulo)})();`;   // el inglés guardado se aplica después de este script

// Diccionario de los textos fijos de la portada (los dinámicos se traducen en /en.json)
const EN_FIJO = {
  "Edición de hoy": "Today's edition", "Diario de hoy": "Today News", "En vivo": "Live", "Archivo": "Archive", "Archivos": "Archives", "Socios": "Members", "Sponsors": "Sponsors", "Publicite": "Advertise",
  "Cofrade News, portada": "Cofrade News, home", "Cambiar entre modo claro y oscuro": "Switch between light and dark mode", "Secciones": "Sections",
  "El diario de la mañana · gratuito": "The morning paper · free",
  "Chile y el mundo, ordenados en minutos y con datos verificados.": "Chile and the world, sorted in minutes, with verified data.",
  "Cada mañana a las 7:00: economía, política, turismo, ciencia, deportes, clima, vuelos y más. Cada cifra con su fuente.": "Every morning at 7:00: economy, politics, tourism, science, sports, weather, flights and more. Every figure with its source.",
  "Cada mañana antes de las 7:00: economía, política y Congreso, conflictos, ciencia, deportes, clima, vuelos y más. Cada cifra con su fuente y su fecha.":
    "Every morning before 7:00 a.m.: economy, politics and Congress, conflicts, science, sports, weather, flights and more. Every figure with its source and date.",
  "Leer la edición de hoy →": "Read today's edition →", "Leer Edición de hoy →": "Read today's edition →", "Leer Edición →": "Read the edition →", "Datos para Turistas": "Tourist Info", "Leer la edición →": "Read the edition →", "Ver lo último": "See the latest",
  "Hoy ·": "Today ·", "Última edición ·": "Latest edition ·", "Muy pronto": "Coming soon", "Edición": "Edition",
  "La edición de hoy ya está publicada.": "Today's edition is out.",
  "La edición de hoy se publica antes de las 7:00. Mientras, lee la última.": "Today's edition comes out before 7:00 a.m. Meanwhile, read the latest one.",
  "La edición de hoy viene en camino. Mientras, lee la última.": "Today's edition is on its way. Meanwhile, read the latest one.",
  "La primera edición web aparece mañana antes de las 7:00.": "The first web edition comes out tomorrow before 7:00 a.m.",
  "Crecimiento de Chile": "Chile's growth", "Economía y mercados": "Economy and markets", "Política y Congreso": "Politics and Congress",
  "Conflictos en el mundo": "Conflicts around the world", "Perspectivas 2050": "Outlook 2050", "Ciencia y Astronomía": "Science and Astronomy",
  "Deportes": "Sports", "Clima, mar y sismos": "Weather, sea and earthquakes", "Vuelos comerciales": "Commercial flights",
  "Entretenimiento": "Entertainment", "Fondos y subsidios": "Grants and subsidies", "Efemérides": "On this day",
  "Banco Central, Bolsa de Santiago, Reserva Federal de St. Louis, Coinbase, USGS y los medios del país.": "Central Bank, Santiago Stock Exchange, St. Louis Fed, Coinbase, USGS and the country's media.",
  "Banco Central, Bolsa de Santiago, Reserva Federal de St. Louis, Coinbase, USGS, aire medido y los medios del país.": "Central Bank, Santiago Stock Exchange, St. Louis Fed, Coinbase, USGS, measured air quality and the country's media.",
  "Volver arriba": "Back to top", "Mercados del mundo": "World markets", "Sismos": "Earthquakes", "Sismos y calidad del aire": "Earthquakes and air quality",
  "TPM": "Monetary policy rate",
  "Se actualiza cada 2 horas, de 07:00 a 23:00.": "Updated every 2 hours, from 07:00 to 23:00.",
  "Los titulares de las últimas horas aparecen aquí en la próxima actualización.": "The latest headlines appear here at the next update.",
  "Las 12 ediciones publicadas más recientes.": "The 12 most recent published editions.", "El archivo empieza con la próxima edición.": "The archive starts with the next edition.",
  "Ver más": "See more", "Ver menos": "See less",
  "Área de socios": "Members' area", "Informes financieros, análisis de mercado y contenidos exclusivos para socios.": "Financial reports, market analysis and exclusive content for members.",
  "Ingresar con mi clave": "Sign in with my password", "Publicite aquí": "Advertise here", "Su marca cada mañana frente a lectores que deciden.": "Your brand every morning in front of readers who make decisions.",
  "al mes": "per month", "Quiero publicitar": "I want to advertise", "Marcas que nos auspician": "Our sponsors",
  "Cofrade News · boletín diario gratuito, hecho en Chile para todos los lectores. Cada dato lleva su fuente y su fecha en la edición.":   // 10-12-2026: sin «de la Cofradía y de Cofradía Networking» ni «cofrades» (Germán)
    "Cofrade News · a free daily newsletter, made in Chile for every reader. Every figure carries its source and date in the edition.",
  // 10-12-2026 · regla 194: enlaces del pie con traducción fija (no dependen del cupo de la IA)
  "Ponlo gratis en tu sitio": "Add it free to your site", "Auspicia Cofrade News": "Sponsor Cofrade News", "Invita a un cofrade": "Invite a cofrade", "Quiénes somos": "About us", "Política editorial": "Editorial policy",
  "Cofrade News. Todos los derechos reservados.": "Cofrade News. All rights reserved.",
  "Déjenos sus datos y lo contactamos": "Leave us your details and we will contact you", "Nombre y apellido *": "Full name *", "Empresa": "Company",
  "Email *": "Email *", "Teléfono / WhatsApp": "Phone / WhatsApp", "¿Cómo prefiere que lo contactemos?": "How would you like us to contact you?",
  "Llamada": "Phone call", "¿Qué auspicio desea contratar? *": "Which sponsorship would you like? *", "Elija un plan": "Choose a plan",
  "Patrocinador Principal": "Main Sponsor", "Patrocinador de Sección": "Section Sponsor", "Aviso en carrusel": "Carousel ad", "Aún no lo decido": "I haven't decided yet", "Mensaje *": "Message *", "Sitio web": "Website", "Enviar": "Send", "Cerrar": "Close",
  "Acepto que usen estos datos solo para responder mi consulta (Ley 19.628).": "I agree that this data is used only to answer my inquiry (Chilean Law 19.628).",
  "IPSA (puntos)": "IPSA (points)", "Dólar": "US dollar", "Euro": "Euro", "UF": "UF", "UTM": "UTM", "Cobre (libra)": "Copper (pound)", "Bitcoin": "Bitcoin", "Petróleo Brent": "Brent crude", "Cobre": "Copper", "Oro": "Gold", "Plata": "Silver",
  "Mercados": "Markets", "Mercados en vivo": "Live markets", "Podcast": "Podcast", "Juegos": "Games", "El diario de la mañana · Gratuito": "The morning paper · Free",
  "Dashboard Financiero": "Financial Dashboard", "Cada dato con su fuente": "Every figure with its source", "Bienvenido a Chile, la joya del Pacífico, y un excelente país para invertir": "Welcome to Chile, the jewel of the Pacific, and an excellent country to invest in",
  "Edición de hoy publicada": "Today's edition is out", "Pizarra del día": "Today's board", "últimos 12 meses": "last 12 months", "últimos 30 días": "last 30 days",
  "Dólar observado": "US dollar (official rate)", "Cobre, US$ por libra": "Copper, US$ per pound", "Unidad de Fomento": "Unidad de Fomento (UF)",
  "Tasa de Política Monetaria": "Monetary policy rate", "Fuente: Banco Central de Chile, Base de Datos Estadísticos.": "Source: Central Bank of Chile, Statistical Database.",
  "Doce secciones, cada mañana, con la fuente de cada dato.": "Twelve sections every morning, with the source of every figure.",
  "Así se ve por dentro": "A look inside", "Algunos de los gráficos de la edición, tal como los recibes cada mañana.": "Some of the edition's charts, just as you get them every morning.",
  "Indicadores y monedas": "Indicators and currencies", "Industrias de Chile": "Chile's industries", "Avances por gobierno": "Progress by government", "Mar y navegación": "Sea and navigation",
  "Para socios · Inauguración el 15 de diciembre": "For members · Opening December 15", "Puente de Mando · Dashboard Financiero": "The Bridge · Financial Dashboard",
  "ETF y cripto": "ETFs and crypto", "Dinero en movimiento": "Money on the move", "Radar político": "Political radar", "Calendario": "Calendar", "Herramientas": "Tools",
  "Quiero ser socio fundador": "I want to be a founding member", "Ver mercados en vivo": "See live markets", "Ingresar": "Sign in",
  "Información general y educativa. No constituye asesoría de inversión ni recomendación de compra o venta, y no considera tu situación personal.":
    "General and educational information. It is not investment advice or a recommendation to buy or sell, and it does not consider your personal situation.",
  "Resumen del mundo": "World overview", "Dónde se movió el dinero hoy": "Where the money moved today", "Cripto": "Crypto", "Agenda económica": "Economic calendar",
  "USGS ↗": "USGS ↗", "fuente ↗": "source ↗", "Ver en español": "Ver en español", "Read in English": "Read in English",
};
Object.assign(EN_FIJO, {
 "Nuevo": "New",
 "Cofrade News, ahora en 5 idiomas": "Cofrade News, now in 5 languages",
 "Lee y escucha el boletín en español, inglés, portugués, francés y alemán, con una voz de mujer cálida y natural en cada idioma.": "Read and listen to the bulletin in Spanish, English, Portuguese, French and German, with a warm, natural female voice in each language.",
 "Elige tu idioma con el globo de arriba o salta directo con Alt + Mayús + L (en Mac, Opción + Mayús + L).": "Choose your language with the globe at the top or jump straight there with Alt + Shift + L (on a Mac, Option + Shift + L).",
 "Pensado para personas ciegas o con baja visión: el menú se recorre con las flechas del teclado y una voz confirma en voz alta el idioma elegido.": "Designed for blind and low-vision readers: you move through the menu with the arrow keys and a voice confirms the chosen language out loud.",
 "Elegir idioma": "Choose language",
 "Accesible": "Accessible"
});   // 04-12-2026 (ajuste 62): tarjeta «5 idiomas»

// 19-11-2026 · lectura por voz en la portada
Object.assign(EN_FIJO, {
  "Nuevo · Lectura por voz": "New · Read aloud",
  "Un medio de noticias inclusivo": "An inclusive news outlet",
  "Cofrade News ahora se puede escuchar completo, de la primera a la última sección. Una voz te lee la edición del día y tú decides qué sigue diciendo «índice», «deportes» o «siguiente», sin tocar la pantalla. Lo creamos para que las personas no videntes puedan informarse por su cuenta de un diario escrito, y para quienes van manejando, haciendo deporte o tienen las manos ocupadas.":
    "Cofrade News can now be heard in full, from the first section to the last. A voice reads you the day's edition and you choose what comes next by saying «index», «sports» or «next», without touching the screen. We built it so that blind people can get their news from a written newspaper on their own, and for anyone who is driving, exercising or has their hands full.",
  "Abre la edición y toca «Escuchar el boletín». Si usas lector de pantalla, encontrarás «Escuchar el boletín con voz» como primer enlace de la página.":
    "Open the edition and tap «Listen to the newsletter». If you use a screen reader, you will find it as the first link on the page.",
  "Cuando el navegador lo pida, permite el micrófono para darle órdenes con la voz. Si vas a manejar, enciéndelo antes de partir.":
    "When your browser asks, allow the microphone so you can give voice commands. If you are going to drive, turn it on before you set off.",
  "Di «índice» y el número o el nombre de lo que quieres escuchar (por ejemplo, «índice cinco» o «índice golf»), o «pausa», «más lento» y «salir». Los nombres en inglés y otros idiomas los dice una voz nativa. Con teclado, la barra espaciadora pausa, la I abre el índice, la N avanza y la P retrocede.":
    "Say «index» and the number or name of what you want to hear (for example, «index five» or «index golf»), or «pause», «slower» and «exit». Names in other languages are read by a native voice. With a keyboard, the space bar pauses, I opens the index, N moves forward and P goes back.",
  "Escuchar la edición de hoy →": "Listen to today's edition →", "Escuchar la última edición →": "Listen to the latest edition →",
  "Gratis y sin instalar nada. Funciona en Chrome, Edge y Safari. Cofrade News no guarda tu voz: tus órdenes las transcribe el servicio de voz del navegador o, si no lo tiene, la inteligencia artificial de Cloudflare.":
    "Free, with nothing to install. Works in Chrome, Edge and Safari. Cofrade News does not keep your voice: your commands are transcribed by your browser's speech service or, if it has none, by Cloudflare's artificial intelligence.",
});
// 14-11-2026 (Germán: «muchos textos no se están traduciendo», con capturas): portada, galería, Dashboard Financiero, Mercados en vivo,
// textos alternativos de las imágenes y el título de la pestaña. La prueba del arnés revisa que ningún texto fijo quede sin traducción.
Object.assign(EN_FIJO, {
  "Cofrade News · Diario de la Cofradía, Chile y el mundo cada mañana": "Cofrade News · The Cofradía's daily: Chile and the world every morning", "Mercados en vivo · Cofrade News": "Live markets · Cofrade News",
  "Chile y el mundo, ordenados en minutos y con": "Chile and the world, sorted in minutes, with", "datos verificados.": "verified data.",
  "El Imacec del mes, la proyección del año y cuánto avanza cada gobierno a igual período.": "This month's Imacec, the full-year forecast and how far each government had come at the same point in its term.",
  "Dólar, UF, IPSA, Wall Street, cobre y petróleo, con su fuente y su hora.": "Dollar, UF, IPSA, Wall Street, copper and oil, each with its source and time.",
  "Cada votación de la Sala con el voto de cada diputado y senador, y cómo votan las bancadas.": "Every floor vote, with how each deputy and senator voted and how each party bloc voted.",
  "Mapas, cifras oficiales de refugiados y su efecto en los precios que pagas.": "Maps, official refugee figures and their effect on the prices you pay.",
  "Los megaproyectos que cambiarán Chile: inversión, etapa y año de término.": "The megaprojects that will change Chile: investment, stage and completion year.",
  "Descubrimientos de la semana y el cielo de esta noche, explicados en simple.": "This week's discoveries and tonight's sky, explained simply.",
  "Tablas con proyección, fútbol, tenis, golf, Fórmula 1, NBA y equitación.": "Standings with projections: football, tennis, golf, Formula 1, NBA and equestrian.",
  "El tiempo de 9 ciudades, oleaje y mareas de los puertos, y los sismos del día.": "Weather for 9 cities, waves and tides at the ports, and the day's earthquakes.",
  "Salidas y llegadas confirmadas en los cinco aeropuertos principales.": "Confirmed departures and arrivals at the five main airports.",
  "Panoramas, estrenos y lo que no te puedes perder esta semana.": "Things to do, premieres and what not to miss this week.",
  "Fondos concursables abiertos, con su plazo y el enlace para postular.": "Open grant calls, with their deadline and the link to apply.",
  "La historia naval y de Chile que se recuerda hoy.": "The naval and Chilean history we remember today.",
  "Chile": "Chile", "Economía": "Economy", "Economía mundial": "World economy", "Tecnología": "Technology", "Mundo": "World", "Política": "Politics",
  "Ciencia": "Science", "Negocios": "Business", "Nacional": "National", "Internacional": "International", "Opinión": "Opinion",
  "Cultura": "Culture", "Salud": "Health", "Emprendimiento": "Entrepreneurship", "Inmobiliario": "Real estate", "Sociedad": "Society",
  "El dólar día a día, con la UF, el euro y el yuan.": "The dollar day by day, with the UF, the euro and the yuan.",
  "Wall Street, cobre, petróleo, IPSA y bolsas de Europa.": "Wall Street, copper, oil, IPSA and European stock markets.",
  "Qué produce cada región.": "What each region produces.", "Inversión en megaproyectos por sector.": "Megaproject investment by sector.",
  "Crecimiento, inflación, desempleo y deuda.": "Growth, inflation, unemployment and debt.",
  "Oleaje, mareas y el paso por el Estrecho de Magallanes.": "Waves, tides and passage through the Strait of Magellan.",
  "Para quienes toman decisiones: bolsa chilena y extranjera, ETF, cripto y blockchain, el dinero que entra y sale de Chile, y el radar político y regulatorio que mueve los mercados. Todo en un solo lugar, explicado en simple.":
    "For decision-makers: Chilean and global stocks, ETFs, crypto and blockchain, the money flowing in and out of Chile, and the political and regulatory radar that moves markets. All in one place, explained simply.",
  "IPSA, Wall Street, Europa y Asia, bonos, cobre, oro y petróleo.": "IPSA, Wall Street, Europe and Asia, bonds, copper, gold and oil.",
  "Los fondos que más se transan, Bitcoin, Ethereum y el ánimo del mercado cripto.": "The most traded funds, Bitcoin, Ethereum and crypto market sentiment.",
  "Qué compran y venden las AFP, los fondos mutuos y los inversionistas extranjeros.": "What pension funds (AFPs), mutual funds and foreign investors are buying and selling.",
  "Las leyes y normas que se votan y a qué sectores afectan.": "The laws and rules being voted on, and which sectors they affect.",
  "Reuniones del Banco Central, de la Reserva Federal y los datos que vienen.": "Central Bank and Federal Reserve meetings, and the data coming up.",
  "Conversor UF, dólar y euro, calculadora de IPC, interés compuesto y crédito hipotecario.": "UF, dollar and euro converter, plus CPI, compound interest and mortgage calculators.",
  "7 días gratis · Plan anual $55.000 (un mes de regalo) · Socios de la Cofradía con precio preferente": "7 days free · Annual plan CLP 55,000 (one month free) · Preferential price for Cofradía members",
  "Página web": "Website", "English": "Español", "Portada": "Home", "Pizarra del Banco Central": "Central Bank board",
  "Gráfico del dólar en los últimos dos meses": "US dollar chart for the last two months", "Variación diaria de los mercados": "Daily market moves",
  "Mapa de Chile por industria": "Map of Chile by industry", "Indicadores económicos por gobierno": "Economic indicators by government",
  "Mapa del Estrecho de Magallanes": "Map of the Strait of Magellan", "Inversión en megaproyectos por sector": "Megaproject investment by sector",
  "Socios · Cofrade News": "Members · Cofrade News", "Ingresa con tu clave.": "Sign in with your password.",
  "Informes financieros, análisis de mercado y contenidos exclusivos. La clave la entrega la Cofradía.": "Financial reports, market analysis and exclusive content. The Cofradía provides the password.",
  "Clave de socio": "Member password", "Entrar": "Sign in",
  "Gratis · Datos con el desfase que exigen las bolsas": "Free · Data delayed as the exchanges require",
  "Índices, monedas, materias primas, ETF y cripto del mundo en una sola página. Los gráficos son de TradingView; la lectura de lo que significa para Chile llega cada mañana en la edición.":
    "World indices, currencies, commodities, ETFs and crypto on a single page. Charts by TradingView; what it all means for Chile arrives every morning in the edition.",
  "Gráficos de TradingView": "Charts by TradingView", "Toca una pestaña y luego un instrumento para ver su gráfico de 12 meses.": "Tap a tab and then an instrument to see its 12-month chart.",
  "Las 500 mayores empresas de EE. UU. por sector: el tamaño es su valor bursátil y el color, cuánto subió o bajó.": "The 500 largest US companies by sector: size shows market value and colour shows how much each rose or fell.",
  "Las principales criptomonedas por valor de mercado y su variación del día.": "The main cryptocurrencies by market value and their change on the day.",
  "Los datos y decisiones que vienen en Chile, EE. UU., Europa, China y Brasil.": "Upcoming data and decisions in Chile, the US, Europe, China and Brazil.",
  "Información general y educativa. No constituye asesoría de inversión ni recomendación de compra o venta. Los precios pueden tener un desfase de 15 minutos o más.":
    "General and educational information. It is not investment advice or a recommendation to buy or sell. Prices may be delayed by 15 minutes or more.",
  "Bueno": "Good", "Regular": "Moderate", "Moderado": "Moderate", "Malo": "Poor", "Alerta": "Alert", "Preemergencia": "Pre-emergency",
  "Emergencia": "Emergency", "Dañino para grupos sensibles": "Unhealthy for sensitive groups", "Dañino": "Unhealthy", "Muy dañino": "Very unhealthy", "Peligroso": "Hazardous",
});
// 13-11-2026 · textos del Buzón de sugerencias y del pie (las secciones ya están arriba)
Object.assign(EN_FIJO, {
  "Página no encontrada · Cofrade News": "Page not found · Cofrade News", "Esta página no existe.": "This page does not exist.",
  "Vuelve a la": "Go back to the", "portada": "front page", "Edición no encontrada · Cofrade News": "Edition not found · Cofrade News",
  "Esa edición no está.": "That edition is not available.", "para ver las disponibles.": "to see the available ones.",
  "Panel · Cofrade News": "Dashboard · Cofrade News", "Panel de Control": "Control Panel", "Acceso de administración": "Administrator access",
  "Clave": "Password", "Clave de administración": "Administrator password",
  "Buzón": "Suggestions", "Buzón de sugerencias": "Suggestion box", "Ayúdanos a hacer el mejor diario de Chile": "Help us make the best daily briefing in Chile",
  "Paso 1 de 3": "Step 1 of 3", "¿Qué es lo que más te gusta?": "What do you like most?", "Marca todas las que quieras.": "Tick as many as you like.",
  "¿Qué te gustaría que agreguemos?": "What would you like us to add?", "¿Con qué frecuencia lees Cofrade News?": "How often do you read Cofrade News?",
  "Del 0 al 10, ¿qué tan probable es que recomiendes Cofrade News a un amigo?": "From 0 to 10, how likely are you to recommend Cofrade News to a friend?",
  "Nada probable": "Not likely", "Muy probable": "Very likely", "Escribe lo que quieras": "Write anything you like",
  "Una idea, una crítica, una felicitación…": "An idea, a criticism, a compliment…", "Nombre *": "First name *", "Apellido *": "Last name *",
  "Te enviaremos un correo para confirmar que eres tú. Nunca publicamos tu email.": "We will email you to confirm it is you. We never publish your email.",
  "Acepto que Cofrade News use estos datos solo para mejorar el diario y responder mi sugerencia. No se publican ni se venden (Ley 19.628).":
    "I agree that Cofrade News may use this data only to improve the briefing and reply to my suggestion. It is never published or sold (Chilean Law 19,628).",
  "¡Gracias por escribirnos!": "Thank you for writing to us!", "Cerrar": "Close", "Atrás": "Back", "Siguiente": "Next", "Enviar al Buzón": "Send",
  "Medimos las visitas sin cookies y sin datos personales. ¿Una idea para mejorar?": "We measure visits without cookies or personal data. Have an idea to improve?",
  "Escríbenos al Buzón": "Write to our suggestion box",
  "Los gráficos": "The charts", "Las fuentes verificadas": "The verified sources", "La versión en inglés": "The English version", "Descargar en PDF": "PDF download",
  "El diseño": "The design", "Alertas por WhatsApp": "WhatsApp alerts", "Versión en audio (podcast)": "Audio version (podcast)",
  "Envío por correo cada mañana": "Morning email delivery", "App para el celular": "Mobile app", "Más noticias de regiones": "More regional news",
  "Análisis de inversiones": "Investment analysis", "Más deportes": "More sports", "Agenda de eventos de la Cofradía": "Cofradía events calendar",
  "Clasificados entre socios": "Members' classifieds", "Encuestas a los lectores": "Reader polls", "Más noticias internacionales": "More international news",
  "Tecnología e inteligencia artificial": "Technology and AI", "Salud y bienestar": "Health and wellbeing", "Cultura y panoramas": "Culture and things to do",
  "Historia naval": "Naval history", "Todos los días": "Every day", "Varias veces por semana": "Several times a week", "Una vez por semana": "Once a week",
  "Es mi primera vez": "It's my first time",
});

// 13-11-2026 (Germán: «que no puedan descargar los archivos HTML, solo el PDF del boletín»): en la edición se desactivan
// «Guardar como» (Ctrl/Cmd+S), «Ver código» (Ctrl/Cmd+U) y el menú del botón derecho. El botón «Descargar PDF» sigue igual.
// Es un freno para el lector común, no un candado: quien sepa usar las herramientas del navegador igual puede copiar la página.
const PROTEGER = `<script>(function(){function no(e){e.preventDefault();e.stopPropagation();return false}
document.addEventListener('keydown',function(e){var k=(e.key||'').toLowerCase();if((e.ctrlKey||e.metaKey)&&(k==='s'||k==='u'))return no(e)},true);
document.addEventListener('contextmenu',function(e){var t=e.target;if(t&&t.closest&&t.closest('input,textarea,[contenteditable]'))return;return no(e)},true);
document.addEventListener('dragstart',function(e){if(e.target&&e.target.tagName==='IMG')no(e)},true);})();<\/script>`;

// 15-11-2026 (Germán: «un auditor que cada 6 horas revise ... medios de pago, formularios, suscripción Socios ... y lo repare»):
// estado de las piezas que el vigía de GitHub no puede ver desde afuera. Solo dice SÍ o NO por pieza: nunca muestra llaves ni datos.
// Mercado Pago se prueba con una consulta de solo lectura (la cuenta dueña de la llave). Se guarda 5 minutos para no repetir consultas.
async function salud(env, ctx) {
  const clave = new Request("https://www.cofrad.es/__salud");
  try { const c = await caches.default.match(clave); if (c) return c; } catch (e) { /* sin caché: se calcula */ }
  const r = { hora: new Date().toISOString() };
  try { r.d1 = !!env.DB && !!(await env.DB.prepare("SELECT 1 AS uno").first()); } catch (e) { r.d1 = false; }
  r.mp_configurado = !!(env.MP_ACCESS_TOKEN && String(env.MP_ACCESS_TOKEN).trim() && env.MP_WEBHOOK_SECRET);
  if (r.mp_configurado) {
    try {
      const x = await fetch("https://api.mercadopago.com/users/me", { headers: { Authorization: `Bearer ${String(env.MP_ACCESS_TOKEN).trim()}` }, signal: AbortSignal.timeout(8000) });
      r.mp_api = x.ok ? true : (x.status === 401 || x.status === 403) ? false : null;   // 429 o 5xx: Mercado Pago ocupado, no la llave
    } catch (e) { r.mp_api = null; }
  }
  r.turnstile = !!env.TURNSTILE_SECRET;
  r.correo = !!env.RESEND_API_KEY;
  r.ok = r.d1 && r.mp_api !== false;
  const resp = new Response(JSON.stringify(r), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", "X-Robots-Tag": "noindex", ...SEGURIDAD } });
  try { ctx.waitUntil(caches.default.put(clave, resp.clone())); } catch (e) { /* sin caché */ }
  return resp;
}

// 15-11-2026 · Navegación que el sitio agrega a TODA edición (de hoy, por fecha, liviana o permanente). Un solo dueño: el sitio.
// (a) Germán: «agregar una flecha que le permita al lector retroceder y volver al Landing page». Botón fijo arriba a la izquierda,
//     con el lenguaje del botón «Índice» (azul marino, borde dorado). Es un enlace real a la portada: funciona sin JavaScript y con
//     «abrir en pestaña nueva». Si el lector llegó desde la portada y no navegó dentro de la edición, vuelve con history.back()
//     (regresa al mismo punto de la portada, al instante y sin contar otra visita). Donde tapa el texto, se esconde al bajar y
//     reaparece al subir; con el teclado aparece al recibir el foco.
// (b) Germán: «arriba del botón flotante del Índice agrega otro botón ... una flecha (que apunta hacia arriba) contenida dentro de un
//     círculo, para que el lector pueda subir rápidamente al header». Círculo claro con aro dorado y doble flecha azul marino (su dibujo),
//     centrado sobre «Índice». Aparece recién cuando el lector bajó casi una pantalla; sube suave (o al instante con «reducir movimiento»)
//     y deja el foco arriba para quien usa teclado.
// Ninguno de los dos se imprime (el PDF sale igual que antes) y ambos cambian su texto con el botón EN/ES (evento «cofrade-idioma»).
const NAV_HTML = `<a id="cnVolver" class="cn-volver" href="/" data-no-tr translate="no" aria-label="Volver a la portada de Cofrade News" title="Volver a la portada de Cofrade News"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M19 12H5.5M11.5 18.5 5 12l6.5-6.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></a>`;
const SUBIR_HTML = `<button type="button" id="cnSubir" class="cn-subir" data-no-tr translate="no" aria-label="Subir al encabezado del boletín" title="Subir al encabezado del boletín"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6.5 12.5 12 7l5.5 5.5M6.5 18 12 12.5l5.5 5.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`;
// 15-11-2026 (Germán: «un leve espacio adicional entre los 22 temas»): las ediciones nuevas lo traen de la Skill y lo declaran con
// data-ritmo en <html>; a las ya publicadas se lo pone el sitio con los MISMOS valores. Así nunca se suma dos veces.
// 16-11-2026 (Germán: «carga muy lento el Newsletter, dejando bloqueado o paralizado el cursor»). Medido con la traza del navegador:
// la edición tiene ~80 mil elementos y el navegador los volvía a ubicar y preparar para pintar completos varias veces mientras llegaba la
// página y en cada cuadro de la animación de los gráficos (54 ms por cuadro). Ahora cada sección se dibuja recién cuando el lector se
// acerca (content-visibility:auto) y lo que está plegado o en otra pestaña del Congreso no se dibuja (hidden). Al imprimir, todo.
// Las votaciones del Congreso («Ver todas las votaciones») quedan ocultas desde el primer momento: la edición las pliega recién al
// final de su script y, mientras tanto, el navegador las ubicaba completas (15 mil elementos, 0,14 s más de cursor congelado). Si
// la edición no alcanzara a plegarlas (botón aún oculto), a los 1,5 s de cargar se muestran como antes (clase cn-sin-plegar).
const SITIO_CSS = `<style id="cnSitio">@media screen{.cg-det.cerrada>.cg-det-in,html:not(.cn-sin-plegar) .cg-tog[hidden]+.cg-det>.cg-det-in{content-visibility:hidden}.cg-det-in{transition:content-visibility .35s allow-discrete}.hoja>section.sec{content-visibility:auto;contain-intrinsic-size:auto 3000px}.cg-mes:not(.activa),.cg-panel:not(.activa),.cg-pagina:not(.activa){content-visibility:hidden}.ley.plegable.cerrada .ley-det-in{content-visibility:hidden}.ley-det-in{transition:content-visibility .35s allow-discrete}}@media screen and (prefers-reduced-motion:reduce){.cg-det-in,.ley-det-in{transition:none}}a.cn-volver{position:fixed;z-index:900;top:max(12px,env(safe-area-inset-top));left:max(12px,env(safe-area-inset-left));
display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:50%;box-sizing:border-box;
background:#0B1F3A;color:#fff;border:2px solid #D9AE52;text-decoration:none;-webkit-tap-highlight-color:transparent;
box-shadow:0 10px 26px rgba(11,31,58,.30),0 2px 6px rgba(11,31,58,.20);
transition:transform .22s cubic-bezier(.2,.8,.2,1),opacity .18s ease-out,box-shadow .18s}
a.cn-volver svg,button.cn-subir svg{display:block;transition:transform .18s cubic-bezier(.2,.8,.2,1)}
a.cn-volver:hover{box-shadow:0 14px 32px rgba(11,31,58,.36),0 3px 8px rgba(11,31,58,.22)}a.cn-volver:hover svg{transform:translateX(-2px)}
a.cn-volver:active{transform:scale(.95)}a.cn-volver:focus-visible,button.cn-subir:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
a.cn-volver.cn-oculto{transform:translateY(calc(-100% - 24px));opacity:0;pointer-events:none}
:root[data-theme=dark] a.cn-volver{background:#D9AE52;color:#0E1522;border-color:#F3D58F}
button.cn-subir{position:fixed;z-index:900;right:var(--cn-sr,calc(max(16px,env(safe-area-inset-right)) + 32px));bottom:var(--cn-sb,calc(max(16px,env(safe-area-inset-bottom)) + 66px));
display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;min-width:0;padding:0;margin:0;border-radius:50%;box-sizing:border-box;
background:var(--card,#fff);color:var(--tinta,#0B1F3A);border:2px solid var(--oro,#B8892B);cursor:pointer;-webkit-tap-highlight-color:transparent;
box-shadow:0 8px 22px rgba(11,31,58,.22),0 2px 6px rgba(11,31,58,.14);
opacity:0;visibility:hidden;transform:translateY(10px) scale(.9);pointer-events:none;
transition:opacity .2s ease-out,transform .22s cubic-bezier(.2,.8,.2,1),box-shadow .18s,visibility 0s linear .22s}
button.cn-subir.cn-on{opacity:1;visibility:visible;transform:none;pointer-events:auto;transition-delay:0s}
button.cn-subir.cn-on:hover{transform:translateY(-2px);box-shadow:0 12px 28px rgba(11,31,58,.28),0 3px 8px rgba(11,31,58,.18)}
button.cn-subir:hover svg{transform:translateY(-1px)}button.cn-subir.cn-on:active{transform:scale(.95)}
@media (min-width:900px){a.cn-volver{top:16px;left:16px;width:48px;height:48px}button.cn-subir{width:48px;height:48px}}
@media (prefers-reduced-motion:reduce){a.cn-volver,a.cn-volver svg,button.cn-subir,button.cn-subir svg{transition:none}a.cn-volver:hover svg,button.cn-subir:hover svg,button.cn-subir.cn-on:hover{transform:none}}
@media print{a.cn-volver,button.cn-subir{display:none!important}}
html:not([data-ritmo]) section.sec{margin-top:clamp(46px,5vw,60px);margin-bottom:clamp(46px,5vw,60px);padding-top:12px}
html:not([data-ritmo]) main>h2{margin-top:clamp(46px,5vw,60px)}
@media print{html:not([data-ritmo]) section.sec{margin-top:30px;margin-bottom:30px;padding-top:8px}html:not([data-ritmo]) main>h2{margin-top:30px}}</style>`;
const NAV_JS = `<script>(function(){var a=document.getElementById('cnVolver'),s=document.getElementById('cnSubir'),R=document.documentElement;if(!a)return;
var L0,h0;function base(){L0=history.length;h0=location.href}base();
if(document.prerendering)document.addEventListener('prerenderingchange',base,{once:true});
var desde=false;try{var r=new URL(document.referrer);desde=r.origin===location.origin&&r.pathname==='/'}catch(e){}
a.addEventListener('click',function(ev){try{sessionStorage.setItem('cn-apertura','1')}catch(e){}if(ev.defaultPrevented||ev.button||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey)return;
if(desde&&L0>1&&history.length===L0&&location.href===h0){ev.preventDefault();history.back()}});
var T={es:['Volver a la portada de Cofrade News','Subir al encabezado del boletín'],en:['Back to the Cofrade News home page','Back to the top of the newsletter']};
function rot(el,t){if(el){el.setAttribute('aria-label',t);el.setAttribute('title',t)}}
function idioma(l){var t=/^en/i.test(String(l||''))?T.en:T.es;rot(a,t[0]);rot(s,t[1]);setTimeout(lugar,60)}
var cubre=true;function medir(){var c=document.querySelector('.hoja')||document.querySelector('main');if(!c){cubre=true;return}
var cs=getComputedStyle(c);cubre=c.getBoundingClientRect().left+(parseFloat(cs.paddingLeft)||0)<a.getBoundingClientRect().right+12}
function lugar(){if(!s)return;var f=document.getElementById('cnFab');
if(!f||!f.offsetWidth){s.style.setProperty('--cn-sr','max(16px, env(safe-area-inset-right))');s.style.setProperty('--cn-sb','max(16px, env(safe-area-inset-bottom))');return}
var cf=getComputedStyle(f),fr=parseFloat(cf.right)||16,fb=parseFloat(cf.bottom)||16;
s.style.setProperty('--cn-sr',Math.round(fr+(f.offsetWidth-s.offsetWidth)/2)+'px');s.style.setProperty('--cn-sb',Math.round(fb+f.offsetHeight+12)+'px')}
function todo(){medir();lugar()}
idioma(R.lang);document.addEventListener('cofrade-idioma',function(e){idioma(e.detail)});
todo();addEventListener('resize',todo,{passive:true});addEventListener('load',todo);
var y0=scrollY,oc=false;function poner(o){if(o!==oc){oc=o;a.classList.toggle('cn-oculto',o)}}
function verSubir(){if(s)s.classList.toggle('cn-on',scrollY>Math.max(600,innerHeight*0.9))}
addEventListener('scroll',function(){verSubir();var y=scrollY,d=y-y0;if(Math.abs(d)<10&&y>140)return;y0=y;poner(cubre&&d>0&&y>140)},{passive:true});
verSubir();a.addEventListener('focus',function(){poner(false)});
if(s)s.addEventListener('click',function(){var q=matchMedia('(prefers-reduced-motion: reduce)').matches;
try{scrollTo({top:0,behavior:q?'auto':'smooth'})}catch(e){scrollTo(0,0)}poner(false);var hh=document.querySelector('h1')||a;if(hh!==a&&!hh.hasAttribute('tabindex'))hh.setAttribute('tabindex','-1');try{hh.focus({preventScroll:true})}catch(e){}})})();<\/script>`;

// 30-11-2026 (Germán: «en el Landing Page (al igual que en el Newsletter) falta agregar un icono circular con una flecha, en el
// extremo inferior derecho, para que permita hacer "scroll-up" rápidamente»). El mismo botón de la edición (círculo claro, aro dorado,
// doble flecha azul marino), abajo a la derecha: aparece cuando el lector bajó casi una pantalla, sube suave (o al instante con
// «reducir movimiento») y deja el foco en el título para quien usa teclado. Su texto cambia con EN/ES (diccionario de la portada).
const SUBIR_PORTADA = `<button type="button" id="cnSubirP" class="cn-subirp" aria-label="Volver arriba" title="Volver arriba"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6.5 12.5 12 7l5.5 5.5M6.5 18 12 12.5l5.5 5.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
<style>button.cn-subirp{position:fixed;z-index:880;right:max(18px,calc(env(safe-area-inset-right) + 12px));bottom:max(22px,calc(env(safe-area-inset-bottom) + 16px));
display:inline-flex;align-items:center;justify-content:center;width:48px;height:48px;min-width:0;padding:0;margin:0;border-radius:50%;box-sizing:border-box;
background:var(--card,#fff);color:var(--tinta,#0B1F3A);border:2px solid var(--oro,#B8892B);cursor:pointer;-webkit-tap-highlight-color:transparent;
box-shadow:0 8px 22px rgba(11,31,58,.22),0 2px 6px rgba(11,31,58,.14);opacity:0;visibility:hidden;transform:translateY(10px) scale(.9);pointer-events:none;
transition:opacity .2s ease-out,transform .22s cubic-bezier(.2,.8,.2,1),box-shadow .18s,visibility 0s linear .22s}
button.cn-subirp svg{display:block;transition:transform .18s cubic-bezier(.2,.8,.2,1)}
button.cn-subirp.cn-on{opacity:1;visibility:visible;transform:none;pointer-events:auto;transition-delay:0s}
button.cn-subirp.cn-on:hover{transform:translateY(-2px);box-shadow:0 12px 28px rgba(11,31,58,.28),0 3px 8px rgba(11,31,58,.18)}
button.cn-subirp:hover svg{transform:translateY(-1px)}button.cn-subirp.cn-on:active{transform:scale(.95)}
button.cn-subirp:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
@media (max-width:640px){button.cn-subirp{width:46px;height:46px}}
@media (prefers-reduced-motion:reduce){button.cn-subirp,button.cn-subirp svg{transition:none}button.cn-subirp:hover svg,button.cn-subirp.cn-on:hover{transform:none}}
@media print{button.cn-subirp{display:none!important}}</style>
<script>(function(){var s=document.getElementById('cnSubirP');if(!s)return;
function ver(){var tope=document.documentElement.scrollHeight-innerHeight;s.classList.toggle('cn-on',scrollY>Math.min(Math.max(600,innerHeight*0.9),Math.max(200,tope*0.6)))}addEventListener('scroll',ver,{passive:true});ver();
s.addEventListener('click',function(){var q=matchMedia('(prefers-reduced-motion: reduce)').matches;try{scrollTo({top:0,behavior:q?'auto':'smooth'})}catch(e){scrollTo(0,0)}
var h=document.querySelector('h1');if(h){if(!h.hasAttribute('tabindex'))h.setAttribute('tabindex','-1');try{h.focus({preventScroll:true})}catch(e){}}})})();<\/script>`;

// 10-12-2026 22:45 (regla 196, Germán: «En estas 3 secciones falta agregar el icono con la "flecha para retroceder", y además, el icono de
// "Scroll-up"», con capturas de /auspicia/contrato, /politica-editorial y /auspicia). Toda página interior del sitio (las que arma marco
// con su dirección propia, salvo la portada y /radios, que trae su propia flecha) lleva los dos botones de la edición: la flecha para
// retroceder (círculo azul marino, aro dorado) arriba a la izquierda, justo debajo del encabezado fijo, y el «Subir» abajo a la derecha.
// La flecha vuelve a la página anterior del sitio (history.back) y, si el lector llegó de afuera, a la portada. Donde tapa el texto
// (celular) se esconde al bajar y reaparece al subir. Texto en los 5 idiomas; no se imprime.
const VOLVER_MARCO = `<a id="cnVolverM" class="cn-volverm" href="/" aria-label="Volver a la página anterior" title="Volver a la página anterior"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M19 12H5.5M11.5 18.5 5 12l6.5-6.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
<style>a.cn-volverm{position:fixed;z-index:61;left:max(12px,env(safe-area-inset-left));top:calc(var(--cn-cab,96px) + 12px);display:inline-flex;align-items:center;justify-content:center;
width:46px;height:46px;border-radius:50%;box-sizing:border-box;background:#0B1F3A;color:#fff;border:2px solid #D9AE52;text-decoration:none;-webkit-tap-highlight-color:transparent;
box-shadow:0 10px 26px rgba(11,31,58,.30),0 2px 6px rgba(11,31,58,.20);transition:transform .22s cubic-bezier(.2,.8,.2,1),opacity .18s ease-out,box-shadow .18s}
a.cn-volverm svg{display:block;transition:transform .18s cubic-bezier(.2,.8,.2,1)}a.cn-volverm:hover{box-shadow:0 14px 32px rgba(11,31,58,.36),0 3px 8px rgba(11,31,58,.22)}
a.cn-volverm:hover svg{transform:translateX(-2px)}a.cn-volverm:active{transform:scale(.95)}a.cn-volverm:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
a.cn-volverm.cn-oculto{transform:translateX(calc(-100% - 24px));opacity:0;pointer-events:none}
:root[data-theme=dark] a.cn-volverm{background:#D9AE52;color:#0E1522;border-color:#F3D58F}
@media (min-width:900px){a.cn-volverm{left:16px;width:48px;height:48px}}
@media (max-width:899px){body:has(a.cn-volverm) main.hoja{padding-top:58px}}
@media (prefers-reduced-motion:reduce){a.cn-volverm,a.cn-volverm svg{transition:none}a.cn-volverm:hover svg{transform:none}}
@media print{a.cn-volverm{display:none!important}}</style>
<script>(function(){var a=document.getElementById('cnVolverM');if(!a)return;var R=document.documentElement;
var desde=false;try{desde=new URL(document.referrer).origin===location.origin}catch(e){}
a.addEventListener('click',function(ev){if(ev.button||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey)return;if(desde&&history.length>1){ev.preventDefault();history.back()}});
var T={es:'Volver a la página anterior',en:'Go back to the previous page',pt:'Voltar à página anterior',fr:'Revenir à la page précédente',de:'Zurück zur vorherigen Seite'};
function idioma(l){var k=String(l||R.lang||'es').slice(0,2).toLowerCase(),t=T[k]||T.es;a.setAttribute('aria-label',t);a.setAttribute('title',t)}
idioma();document.addEventListener('cofrade-idioma',function(e){idioma(e.detail)});
var cubre=true;function medir(){var c=document.querySelector('.cab,[data-cn-cab]');R.style.setProperty('--cn-cab',(c?Math.round(c.getBoundingClientRect().bottom):0)+'px');
var m=document.querySelector('main.hoja');if(m){var cs=getComputedStyle(m);cubre=m.getBoundingClientRect().left+(parseFloat(cs.paddingLeft)||0)<a.getBoundingClientRect().right+12}}
medir();addEventListener('resize',medir,{passive:true});addEventListener('load',medir);
var y0=scrollY,oc=false;function poner(o){if(o!==oc){oc=o;a.classList.toggle('cn-oculto',o)}}
addEventListener('scroll',function(){var y=scrollY,d=y-y0;if(Math.abs(d)<10&&y>140)return;y0=y;medir();poner(cubre&&d>0&&y>140)},{passive:true});
a.addEventListener('focus',function(){poner(false)})})();<\/script>`;
const SIN_VOLVER = new Set(["/", "/radios"]);

const DIALOGO = `<dialog class="dlg-pub" id="dlgPub" aria-labelledby="dlgPubT"><form class="pub-form" method="dialog" novalidate>
<button type="button" class="pub-cerrar" aria-label="Cerrar">✕</button><h3 id="dlgPubT">Déjenos sus datos y lo contactamos</h3><p class="sub" id="dlgPubSub" style="margin:0"></p>
<input type="hidden" name="interes" value=""><label class="pub-plan" hidden>¿Qué auspicio desea contratar? *<select name="plan"><option value="">Elija un plan</option><option value="Patrocinador Principal">Patrocinador Principal</option><option value="Patrocinador de Sección">Patrocinador de Sección</option><option value="Aviso en carrusel">Aviso en carrusel</option><option value="Aún no lo decido">Aún no lo decido</option></select></label><label>Nombre y apellido *<input name="nombre" required maxlength="80" autocomplete="name"></label>
<label>Empresa<input name="empresa" maxlength="80" autocomplete="organization"></label><label>Email *<input name="email" type="email" required maxlength="120" autocomplete="email"></label>
<label>Teléfono / WhatsApp<input name="telefono" type="tel" maxlength="20" autocomplete="tel" placeholder="+56 9 …"></label>
<label>¿Cómo prefiere que lo contactemos?<select name="prefiere"><option value="Email">Email</option><option value="WhatsApp">WhatsApp</option><option value="Llamada">Llamada</option></select></label>
<label>Mensaje *<textarea name="mensaje" required maxlength="1000" rows="3"></textarea></label>
<label class="pub-hp" aria-hidden="true">Sitio web<input name="sitio_web" tabindex="-1" autocomplete="off"></label>
<label class="pub-ok"><input type="checkbox" name="acepto" value="si" required> Acepto que usen estos datos solo para responder mi consulta (Ley 19.628).</label>
<button type="submit" class="pub-enviar">Enviar</button><p class="pub-estado" role="status" aria-live="polite"></p></form></dialog>`;

// 13-11-2026 · la cabecera queda fija: sombra al bajar, altura medida para que los enlaces internos no queden tapados,
// y en el celular un degradé avisa que el menú tiene más opciones hacia la derecha.
const CABECERA_JS = `
(function(){var c=document.querySelector('.cab');if(!c)return;var n=c.querySelector('nav'),r=document.documentElement;
function alto(){r.style.setProperty('--alto-cab',c.offsetHeight+'px')}alto();if(window.ResizeObserver)new ResizeObserver(alto).observe(c);else addEventListener('resize',alto);
var p=false;function sombra(){var s=scrollY>4;if(s!==p){p=s;c.classList.toggle('pegado',s)}}sombra();addEventListener('scroll',sombra,{passive:true});
function mas(){if(n)n.classList.toggle('mas',n.scrollLeft+n.clientWidth<n.scrollWidth-4)}mas();if(n)n.addEventListener('scroll',mas,{passive:true});addEventListener('resize',mas)})();`;

/*__BUZON_PANEL__*/
/*__CABECERA_MOVIL__*/
/*__TARJETA__*/
/*__SUSCRIPCIONES__*/
/*__TABLERO__*/
/*__COMPACTO__*/
/*__HOROSCOPO_ANUAL__*/
/*__PROYECCION__*/
/*__ICONO__*/
/*__DIFUSION__*/
/*__PODCAST__*/
/*__SESENTA__*/
/*__INDICADOR_GRAF__*/
/*__MERCADOS_GRAF__*/
/*__SENADO_BANCADAS__*/
/*__PILARES_DESGLOSE__*/
/*__HOROSCOPO_COMPAT__*/
/*__IDIOMA_RAPIDO__*/
/*__REPUBLICA__*/
/*__EVENTOS_EMPR__*/
/*__LEER_MAS__*/
/*__EXPLICADO_SIMPLE__*/
/*__KPI_DETALLES__*/
/*__JUEGOS__*/
/*__PODCAST_RSS__*/
/*__NOTICIAS_SEO__*/
/*__COMUNAS__*/
/*__GLOSARIO__*/
/*__GLOW_DIA__*/
/*__PORTADA_DIA__*/
/*__TENDENCIAS__*/
/*__SETANTOS__*/
/*__VISITANTES__*/
/*__ENCUESTAS__*/
/*__WIDGET_HOTEL__*/
/*__INFORME_SEMANAL__*/
/*__VUELOS_VIVO__*/
/*__BANNERS__*/
/*__VIAJE__*/
/*__CURADURIA__*/
/*__LECTORES__*/
/*__METRICAS__*/
/*__GOBIERNO_ACTUAL__*/
/*__CIENCIA_ARCHIVO__*/
/*__PANORAMAS__*/
/*__EDICION_EXTRA__*/
/*__SENADO_SALA__*/
/*__SENADO_VOTOS__*/
/*__VIGILANTE__*/
/*__DIVIDENDO__*/
/*__RADIOS__*/
/*__BIENVENIDA__*/
/*__BUSCADOR__*/
/*__CONGRESO_DIFERIDO__*/
/*__CORREO_MEDIDO__*/
/*__AUDIO_DIA__*/
/*__POSICIONAMIENTO__*/
/*__ALERTAS__*/
/*__PDF_MEDIDA__*/
/*__CENTRO__*/
/*__RELOJ_GITHUB__*/
/*__CRECER__*/

// 13-11-2026 · carrusel de marcas auspiciadoras (pie de página). Se detiene con el mouse o el foco y queda quieto con «reducir movimiento».
function bloqueMarcas() {
  // 16-11-2026: primero los avisos pagados vigentes (registro del Panel, ver modulos/tablero.js) y después las marcas propias, que no
  // vencen. Los enlaces pasan por /ir/… para contar los clics.
  const ms = avisosCarrusel().concat(((MARCAS && MARCAS.marcas) || []).map((m) => (m.url ? { ...m, ir: `/ir/${slugMarca(m)}?o=portada` } : m)));
  if (!ms.length) return "";
  const uno = (m, oculto) => {
    const est = `style="--mf:${/^#[0-9A-Fa-f]{6}$/.test(m.fondo || "") ? m.fondo : "#FFFFFF"};--mc:${/^#[0-9A-Fa-f]{6}$/.test(m.color || "") ? m.color : "#0B1F3A"}"`;
    const src = m.src || (m.logo ? `/marcas/${m.logo}` : "");
    const dentro = `${src ? `<img src="${esc(src)}" alt="${oculto ? "" : esc(m.nombre)}" loading="lazy" decoding="async">` : ""}${m.texto ? `<span data-no-tr>${esc(m.texto)}</span>` : ""}`;
    const ext = oculto ? ' aria-hidden="true" tabindex="-1"' : "";
    return m.ir || m.url
      ? `<a class="marca-a" ${est} href="${esc(m.ir || urlSegura(m.url))}" target="_blank" rel="noopener"${ext}>${dentro}</a>`
      : `<button type="button" class="marca-a pub-abrir" ${est} data-interes="${esc(m.nombre)}"${ext}>${dentro}</button>`;
  };
  let lista = ms;
  while (lista.length < 6) lista = lista.concat(ms);   // con pocas marcas, la cinta igual llena el ancho
  return `<div class="hoja marcas" aria-label="Marcas que nos auspician"><h4>Marcas que nos auspician</h4><div class="cinta"><div class="pista">${lista.map((m, i) => uno(m, i >= ms.length)).join("")}${lista.map((m) => uno(m, true)).join("")}</div></div></div>`;
}

function marco({ titulo, descripcion, cuerpo, canonica, hero = "", compartir = false, fuera = "", cab = "", tipo = "website" }) {   // cab y tipo: páginas por noticia (12-12-2026, modulos/noticias_seo.js)   // fuera: botones flotantes, fuera de <main> (10-12-2026, regla 190)
  return `<!doctype html><html lang="es-CL"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(titulo)}</title><meta name="description" content="${esc(descripcion)}"><link rel="canonical" href="https://${DOMINIO}${canonica || "/"}">${cab}
<meta property="og:title" content="${esc(titulo)}"><meta property="og:description" content="${esc(descripcion)}"><meta property="og:type" content="${tipo}">
<meta property="og:url" content="https://${DOMINIO}${canonica || "/"}"><meta property="og:locale" content="es_CL">${FICHA_SITIO}<meta name="twitter:title" content="${esc(titulo)}"><meta name="twitter:description" content="${esc(descripcion)}"><meta name="theme-color" content="#0B1F3A">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon-64.png" type="image/png" sizes="64x64">${ICONO_HEAD}<link rel="preload" href="/f/cormorant-garamond-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/f/cormorant-garamond-latin-600-italic.woff2" as="font" type="font/woff2" crossorigin><style>${FUENTES}${CSS}${ICONO_CSS}${DIFUSION_CSS}${PODCAST_CSS}</style></head><body>
<header class="cab"><div class="hoja"><a class="marca" href="/" aria-label="Cofrade News, portada"><img class="l-claro" src="${LOGO_CLARO}" alt="" width="52" height="52"><img class="l-oscuro" src="${LOGO_OSCURO}" alt="" width="52" height="52"><b>Cofrade News</b></a>
<span class="fecha" data-iso="${fechaChile()}">${esc(fechaLarga(fechaChile()))}</span>
<nav aria-label="Secciones"><a class="nav-hoy" href="/edicion">Diario de hoy</a><button type="button" class="nav-b buzon-abrir" aria-haspopup="dialog"><svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 7 8.5-7"/></svg>Buzón</button><a href="/mercados">Mercados</a><a href="/#archivo">Archivos</a><a href="/socios">Socios</a><a href="/#publicite">Sponsors</a></nav>
<div class="herr">${compartir ? compartirHtml("portada", `https://${DOMINIO}/`) : ""}<button class="tema idioma" id="idioma" type="button" lang="en" aria-pressed="false" aria-label="Read in English" title="English">EN</button><button class="tema" id="tema" type="button" aria-label="Cambiar entre modo claro y oscuro"><svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9z"/></svg></button></div></div></header>
${hero}<main class="hoja">${cuerpo}</main>${fuera}${canonica && !SIN_VOLVER.has(canonica) ? VOLVER_MARCO + (fuera.includes("cnSubirP") || cuerpo.includes("cnSubirP") ? "" : SUBIR_PORTADA) : ""}
${bloqueMarcas()}${DIALOGO}${buzonHtml()}${concursoDialogo()}
<footer class="hoja pie"><img class="pie-agua" src="/marca-agua.webp" alt="" aria-hidden="true">Cofrade News · boletín diario gratuito, hecho en Chile para todos los lectores. Cada dato lleva su fuente y su fecha en la edición.<br>
Medimos las visitas sin cookies y sin datos personales. ¿Una idea para mejorar? <button type="button" class="enlace buzon-abrir">Escríbenos al Buzón</button>.<br><a href="/mercados">Mercados en vivo</a> · <a href="/republica">Ponlo gratis en tu sitio</a> · <a href="/rss.xml">RSS</a> · <a href="/auspicia">Auspicia Cofrade News</a> · <a href="/invita">Invita a un cofrade</a> · <a href="/quienes-somos">Quiénes somos</a> · <a href="/politica-editorial">Política editorial</a><br>
© ${fechaChile().slice(0, 4)} <span>Cofrade News. Todos los derechos reservados.</span></footer><script>window.__EN=${JSON.stringify(EN_FIJO).replace(/</g, "\\u003c")};${SCRIPT}${BUZON_JS}${CABECERA_JS}</script>${IDIOMAS}${concursoScript()}${compartir ? COMPARTIR_JS : ""}
<script type="speculationrules">{"prerender":[{"where":{"or":[{"href_matches":"/edicion"},{"href_matches":"/edicion/*"}]},"eagerness":"moderate"}]}</script>${ICONO_JS}</body></html>`;
}

const SECCIONES = ["Crecimiento de Chile", "Economía y mercados", "Política y Congreso", "Conflictos en el mundo", "Perspectivas 2050",
  "Ciencia y Astronomía", "Deportes", "Clima, mar y sismos", "Vuelos comerciales", "Entretenimiento", "Fondos y subsidios", "Efemérides"];

// 13-11-2026 · dibujos de cada sección (trazo dorado, 44 px)
const ICONO = {
  crecimiento: '<path d="M6 34 16 24l7 6 15-17"/><path d="M31 13h7v7"/><path d="M6 40h34"/>',
  economia: '<path d="M10 10v26M22 6v32M34 14v20"/><rect x="7" y="16" width="6" height="12" rx="1"/><rect x="19" y="12" width="6" height="16" rx="1"/><rect x="31" y="18" width="6" height="9" rx="1"/>',
  congreso: '<path d="M6 34a17 17 0 0 1 34 0"/><path d="M12 34a11 11 0 0 1 22 0"/><path d="M4 38h38"/><circle cx="23" cy="13" r="2"/>',
  conflictos: '<circle cx="23" cy="23" r="16"/><path d="M7 23h32M23 7c-6 5-6 27 0 32M23 7c6 5 6 27 0 32"/><path d="M31 15l3-3"/>',
  perspectivas: '<path d="M6 38V22h8v16M18 38V12h10v26M32 38V26h8v12"/><path d="M4 38h38M23 12V6l9 4"/>',
  ciencia: '<ellipse cx="23" cy="23" rx="17" ry="7" transform="rotate(-25 23 23)"/><circle cx="23" cy="23" r="5"/><circle cx="37" cy="15" r="2"/>',
  deportes: '<circle cx="23" cy="23" r="15"/><path d="M23 8v30M8 23h30M12 12c6 4 6 18 0 22M34 12c-6 4-6 18 0 22"/>',
  clima: '<path d="M4 18c5-5 9-5 14 0s9 5 14 0 9-5 10-2"/><path d="M4 27c5-5 9-5 14 0s9 5 14 0 9-5 10-2"/><path d="M4 36c5-5 9-5 14 0s9 5 14 0 9-5 10-2"/>',
  vuelos: '<path d="M6 34c10-16 22-22 34-24"/><path d="M33 7l7 3-3 7"/><circle cx="8" cy="34" r="2"/>',
  entretenimiento: '<rect x="6" y="11" width="34" height="24" rx="3"/><path d="M6 17h34M6 29h34M13 11v24M33 11v24"/>',
  fondos: '<ellipse cx="23" cy="12" rx="12" ry="4"/><path d="M11 12v8c0 2 5 4 12 4s12-2 12-4v-8M11 20v8c0 2 5 4 12 4s12-2 12-4v-8M11 28v6c0 2 5 4 12 4s12-2 12-4v-6"/>',
  efemerides: '<circle cx="23" cy="9" r="3"/><path d="M23 12v26M15 18h16M9 28c0 6 6 10 14 10s14-4 14-10"/><path d="M9 28l-3 3M37 28l3 3"/>',
};
const icono = (n) => `<svg viewBox="0 0 46 46" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONO[n] || ""}</svg>`;
const SECCIONES_LUJO = [
  ["crecimiento", "Crecimiento de Chile", "El Imacec del mes, la proyección del año y cuánto avanza cada gobierno a igual período."],
  ["economia", "Economía y mercados", "Dólar, UF, IPSA, Wall Street, cobre y petróleo, con su fuente y su hora."],
  ["congreso", "Política y Congreso", "Cada votación de la Sala con el voto de cada diputado y senador, y cómo votan las bancadas."],
  ["conflictos", "Conflictos en el mundo", "Mapas, cifras oficiales de refugiados y su efecto en los precios que pagas."],
  ["perspectivas", "Perspectivas 2050", "Los megaproyectos que cambiarán Chile: inversión, etapa y año de término."],
  ["ciencia", "Ciencia y Astronomía", "Descubrimientos de la semana y el cielo de esta noche, explicados en simple."],
  ["deportes", "Deportes", "Tablas con proyección, fútbol, tenis, golf, Fórmula 1, NBA y equitación."],
  ["clima", "Clima, mar y sismos", "El tiempo de 9 ciudades, oleaje y mareas de los puertos, y los sismos del día."],
  ["vuelos", "Vuelos comerciales", "Salidas y llegadas confirmadas en los cinco aeropuertos principales."],
  ["entretenimiento", "Entretenimiento", "Panoramas, estrenos y lo que no te puedes perder esta semana."],
  ["fondos", "Fondos y subsidios", "Fondos concursables abiertos, con su plazo y el enlace para postular."],
  ["efemerides", "Efemérides", "La historia naval y de Chile que se recuerda hoy."],
];

// Gráfico lineal mínimo (SVG) para la pizarra de la portada: área dorada, línea y punto en el último dato, sin bibliotecas.
// 29-11-2026 (revisión externa que Germán envió: «acompaña cada cifra con un sparkline, mini-curva de tendencia de 30 días»).
function spark(datos, w = 150, h = 46) {
  const v = (datos || []).map((d) => Number(d[1])).filter((x) => isFinite(x));
  if (v.length < 2) return "";
  const min = Math.min(...v), max = Math.max(...v), r = max - min || 1, plano = max === min;
  const pts = v.map((y, i) => [((i / (v.length - 1)) * (w - 8) + 2).toFixed(1), (plano ? h / 2 : h - 5 - ((y - min) / r) * (h - 12)).toFixed(1)]);
  const linea = pts.map((p, i) => (i ? "L" : "M") + p[0] + " " + p[1]).join("");
  const id = "g" + Math.random().toString(36).slice(2, 8), u = pts[pts.length - 1];
  return `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true"><defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E6C77A" stop-opacity=".34"/><stop offset="1" stop-color="#E6C77A" stop-opacity="0"/></linearGradient></defs>`
    + `<path d="${linea}L${u[0]} ${h}L${pts[0][0]} ${h}Z" fill="url(#${id})"/><path d="${linea}" fill="none" stroke="#E6C77A" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>`
    + `<circle cx="${u[0]}" cy="${u[1]}" r="4.5" fill="#E6C77A" fill-opacity=".22"/><circle cx="${u[0]}" cy="${u[1]}" r="2.4" fill="#FFFDF8"/></svg>`;
}

async function historia(ctx) {
  try {
    const r = await desdeGitHub("datos/historia.json", 3600, ctx);
    return r ? await r.json() : null;
  } catch { return null; }
}

// 29-11-2026 · Cinta de indicadores bajo la cabecera de la portada (revisión externa que Germán marcó «Mejorar»: «cinta superior
// sutil, pausable al pasar el cursor, con Dólar, UF, Cobre, IPSA, S&P 500 y Bitcoin»). Solo cifras que ya trae el pulso, cada una con
// su fecha en el título; se detiene con el cursor, con el foco del teclado y con «reducir movimiento» (ahí queda quieta y se desliza a mano).
function cintaIndicadores(p, h) {
  if (!p) return "";
  const ind = {}; for (const x of p.indicadores || []) if (x && x.clave && typeof x.valor === "number") ind[x.clave] = x;
  const merc = {}; for (const m of p.mercados || []) if (m && m.nombre && typeof m.valor === "number") merc[m.nombre] = m;
  const fc = (f) => (f ? String(f).slice(8, 10) + "-" + String(f).slice(5, 7) : "");
  const it = [];
  const uno = (es, en, valor, v, cuando) => it.push(`<a class="cnt-i" href="#en-vivo" title="${esc(cuando)}"><span class="cnt-n" data-no-tr translate="no"><span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span></span><b>${valor}</b>`
    + (typeof v === "number" && isFinite(v) ? `<span class="cnt-v ${v > 0 ? "sube" : v < 0 ? "baja" : ""}" data-no-tr translate="no">${v > 0 ? "▲" : v < 0 ? "▼" : "■"} ${num(Math.abs(v), 2)} %</span>` : "") + `</a>`);
  if (ind.dolar) {
    const sd = h && h.series && h.series.dolar && h.series.dolar.datos, f = ind.dolar.rige || ind.dolar.fecha;
    const prev = sd ? [...sd].reverse().find((d) => d[0] < f) : null;
    uno("Dólar", "Dollar", "$" + num(ind.dolar.valor, 2), prev && prev[1] ? (ind.dolar.valor / prev[1] - 1) * 100 : null, "Banco Central · " + fc(f));
  }
  if (ind.uf) uno("UF", "UF", "$" + num(ind.uf.valor, 2), null, "Banco Central · " + fc(ind.uf.fecha));
  const cobre = Object.values(merc).find((m) => /^cobre/i.test(m.nombre));
  if (cobre) uno("Cobre", "Copper", "US$" + num(cobre.valor, 2), cobre.variacion_pct, (cobre.fuente || "") + " · " + fc(cobre.fecha));
  if (p.ipsa && typeof p.ipsa.valor === "number") uno("IPSA", "IPSA", num(p.ipsa.valor, 2), p.ipsa.variacion_pct, "Bolsa de Santiago · " + String(p.ipsa.hora || "").slice(11, 16));
  if (merc["S&P 500"]) uno("S&P 500", "S&P 500", num(merc["S&P 500"].valor, 2), merc["S&P 500"].variacion_pct, "cierre " + fc(merc["S&P 500"].fecha));
  if (p.bitcoin && typeof p.bitcoin.bitcoin_usd === "number") uno("Bitcoin", "Bitcoin", "US$" + num(p.bitcoin.bitcoin_usd, 0), null, (p.bitcoin.bitcoin_fuente || "") + " · " + fc(p.bitcoin.bitcoin_fecha));
  if (it.length < 3) return "";
  const l = it.join("");
  return `<div class="cnt" role="region" aria-label="Indicadores del día"><div class="cnt-pista"><div class="cnt-g">${l}</div><div class="cnt-g" aria-hidden="true" inert>${l}</div></div></div>`;
}
// Regla 752 (Germán, 02-01-2027, 08:08): portada «Amanecer ajustado» (piloto B2) en modo claro. El modo oscuro conserva el azul.
// Solo cambian colores y fondo: los brillos, reflejos y animaciones de los botones (cnGlow, cnSecOro, cnSecPlata) quedan intactos.
const AMANECER_REGLAS = `§ .lujo{background:radial-gradient(900px 420px at 88% 0%,rgba(255,255,255,.95) 0%,rgba(255,240,205,.55) 40%,transparent 72%),radial-gradient(700px 260px at 30% 92%,rgba(255,226,150,.5) 0%,transparent 70%),linear-gradient(180deg,#FEF6E6 0%,#FBEBCB 55%,#FAEBCD 100%);color:#0B1F3A;border-bottom:1px solid rgba(138,75,18,.22)}\n§ .lujo::before{background:linear-gradient(90deg,transparent 0,rgba(138,75,18,.25) 50%,transparent 100%) top/100% 1px no-repeat}\n§ .lujo .agua{opacity:.07}§ .lujo .kicker{color:#8A4B12}§ .lujo h1{color:#0B1F3A}§ .lujo h1 em{color:#8A4B12}§ .lujo .lede{color:#3D3A33}\n§ .lujo .cnl-n{color:#5A4A35}§ .lujo .cnl-n.ok{color:#1E6B34}§ .lujo .cnl-n.mal{color:#A12A1C}\n§ .lujo .cnl-f input[type=email]{background:#fff;border-color:rgba(138,75,18,.3)}\n§ .lujo .cnl-f .btn.plata{background:#0B1F3A;color:#FDF3DE;border:1px solid #0B1F3A;box-shadow:0 8px 20px -10px rgba(11,31,58,.6)}\n§ .lujo .btn.oro.cn-glow{border:1.5px solid #8A6416}\n§ .lujo .btn.claro{border-color:rgba(138,75,18,.55);color:#0B1F3A;background:rgba(255,255,255,.45)}§ .lujo .btn.claro:hover{background:rgba(255,255,255,.8)}\n§ .lujo a.btn.plata[href="/bienvenida"]{border:1px solid rgba(11,31,58,.28)}\n§ .lujo .sellos{color:#5A4A35}§ .lujo .sellos li::before{color:#8A6416}\n§ .lujo .pizarra{background:linear-gradient(180deg,#12305a,#0B1F3A);border-color:rgba(201,161,74,.45);box-shadow:0 30px 70px -30px rgba(11,31,58,.55)}\n§ .lujo .cnt{background:rgba(255,255,255,.6);border-bottom-color:rgba(138,75,18,.22)}§ .lujo .cnt-i{color:#3D3A33;border-right-color:rgba(138,75,18,.15)}§ .lujo .cnt-n{color:#8A4B12}\n§ .lujo .pd-dia{color:#5A4A35}§ .lujo .pd-dia b{color:#0B1F3A}§ .lujo .pd-tiempo{color:#9A6F12}\n§ .lujo .pd-sol{background:radial-gradient(circle,rgba(255,236,186,.95) 0%,rgba(250,214,130,.5) 38%,rgba(250,214,130,0) 70%)}\n§ .lujo .pd-panel{background:rgba(255,255,255,.93);border-color:#C9A14A;box-shadow:0 16px 36px -18px rgba(11,31,58,.5)}§ .lujo .pd-panel h2{color:#0B1F3A}§ .lujo .pd-panel h2 em{color:#8A4B12}§ .lujo .pd-cerrar{color:#7A5610}\n§ .lujo .pd-mas{color:#3D3A33}§ .lujo .pd-mas li::marker{color:#8A4B12}\n§ .lujo .pd-play{background:rgba(255,255,255,.8);color:#0B1F3A;box-shadow:0 8px 20px -12px rgba(138,75,18,.5)}§ .lujo .pd-pt small{color:#5A4A35;opacity:1}\n§ .lujo .pd-social{color:#5A4A35}§ .lujo .pd-social b{color:#0B1F3A}§ .lujo .pd-social svg{color:#8A6416}\n§ .lujo .pd-fija{background:rgba(254,246,230,.95);border-top-color:rgba(138,75,18,.25)}\n§ .lujo .cnt-i b{color:#0B1F3A}§ .lujo .cnt-i:hover b,§ .lujo .cnt-i:focus-visible b{color:#000}§ .lujo .cnt-v{color:#5B6472}§ .lujo .cnt-v.sube{color:#1E7B3A}§ .lujo .cnt-v.baja{color:#B3261E}`;
const AMANECER_CSS = AMANECER_REGLAS.replaceAll("§", 'html[data-theme="light"]') + "@media not all and (prefers-color-scheme:dark){" + AMANECER_REGLAS.replaceAll("§", 'html:not([data-theme="dark"])') + "}";
const CINTA_CSS = `.cnt{position:relative;overflow:hidden;border-bottom:1px solid rgba(230,199,122,.16);background:rgba(4,12,26,.35);-webkit-mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent)}
.cnt-pista{display:flex;width:max-content;animation:cntMueve 46s linear infinite}.cnt:hover .cnt-pista,.cnt:focus-within .cnt-pista{animation-play-state:paused}
.cnt-g{display:flex;flex:none}.cnt-i{display:inline-flex;align-items:baseline;gap:8px;padding:10px 22px;color:#E9E3D6;text-decoration:none;font:500 13.5px/1.2 var(--sans);font-variant-numeric:tabular-nums;white-space:nowrap;border-right:1px solid rgba(230,199,122,.12)}
.cnt-i:hover b,.cnt-i:focus-visible b{color:#fff}.cnt-i:focus-visible{outline:2px solid var(--oro-l);outline-offset:-4px;border-radius:6px}
.cnt-n{color:var(--oro-l);font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;font-weight:600}.cnt-i b{font-weight:600;color:#FFFDF8}
.cnt-v{font-size:12.5px;color:#AFB9C8}.cnt-v.sube{color:#8FD9AE}.cnt-v.baja{color:#F3A196}
.cnt .cn-en,.cn-b .cn-en{display:none}html[lang^="en"] .cnt .cn-en,html[lang^="en"] .cn-b .cn-en{display:inline}html[lang^="en"] .cnt .cn-es,html[lang^="en"] .cn-b .cn-es{display:none}
.vivo-nota{margin:12px 0 16px;font-size:12.5px;color:var(--gris)}
@keyframes cntMueve{to{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce){.cnt{overflow-x:auto;-webkit-mask-image:none;mask-image:none}.cnt-pista{animation:none}.cnt-g[aria-hidden]{display:none}}`;

function pizarra(h, p) {
  const S = (h && h.series) || {};
  const vivo = {};
  for (const x of (p && p.indicadores) || []) if (x && x.clave) vivo[x.clave === "libra_cobre" ? "cobre" : x.clave] = x;
  // 29-11-2026: la serie del Banco Central llega hasta el último día publicado; el pulso ya trae el valor que rige mañana (el dólar
  // que publica hoy). Se suma ese último punto para que la Pizarra y «En vivo» muestren la misma cifra.
  const serie = (clave) => {
    const s = S[clave];
    if (!s || !s.datos || s.datos.length < 2) return null;
    const d = s.datos.slice(), x = vivo[clave], f = x && (x.rige || x.fecha);
    if (x && f && isFinite(Number(x.valor)) && f > d[d.length - 1][0]) d.push([f, Number(x.valor)]);
    return d;
  };
  const fila = (clave, titulo, pre, dec, suf = "", conVar = true) => {
    const d = serie(clave);
    if (!d) return "";
    const ult = d[d.length - 1], desde = new Date(Date.parse(ult[0] + "T12:00:00Z") - 30 * 86400000).toISOString().slice(0, 10);
    let ventana = d.filter((x) => x[0] >= desde);
    if (ventana.length < 2) ventana = d.slice(-2);
    const base = ventana[0], varp = conVar && base && base[1] ? ((ult[1] / base[1]) - 1) * 100 : null;
    return `<div class="piz-fila"><div><small><span>${esc(titulo)}</span> <span class="nw">· ${esc(ult[0].split("-").reverse().join("-"))}</span></small><b>${esc(pre)}${num(ult[1], dec)}${esc(suf)}</b>`
      + `${varp !== null ? `<span class="var ${varp > 0 ? "sube" : varp < 0 ? "baja" : ""}">${varp > 0 ? "+" : varp < 0 ? "−" : ""}${num(Math.abs(varp), 1)} % en un mes</span>` : ""}</div>${spark(ventana)}</div>`;
  };
  const filas = fila("dolar", "Dólar observado", "$", 2) + fila("cobre", "Cobre, US$ por libra", "US$", 2) + fila("uf", "Unidad de Fomento", "$", 2);
  if (!filas) return "";
  return `<aside class="pizarra" aria-label="Pizarra del Banco Central"><div class="piz-cab">Pizarra del día <span>últimos 30 días</span></div>${filas}${fila("tpm", "Tasa de Política Monetaria", "", 2, " %", false)}`
    + `<div class="piz-pie">Fuente: Banco Central de Chile, Base de Datos Estadísticos.</div></aside>`;
}

// 17-11-2026 (Germán: «En el Landing page de www.cofrad.es está incompleta la cantidad de Indicadores económicos»): mindicador.cl
// falló de día desde el 16-11 y la franja salía sin dólar, euro, UF, UTM ni cobre. El pulso ya trae cada indicador con su cascada
// de fuentes (pulso.py) y aquí van en dos grupos fijos, Chile y Mercados del mundo, cada cifra con la fecha de su dato (la hora si
// es del día). El vigía revisa cada 3 horas que no falte ninguna (herramientas/vigia.py, VIVO_REQUERIDAS).
const MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
function fechaCifra(f, mensual) {
  const m = String(f || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return "";
  return mensual ? `${MESES_ES[Number(m[2]) - 1]} ${m[1]}` : `${m[3]}-${m[2]}`;
}
function tarjetaCifra(nombre, cuando, valor, extra) {
  return `<div class="cifra c2"><small>${esc(nombre)}${cuando ? " · " + esc(cuando) : ""}</small><div class="cv"><b>${valor}</b>${extra || ""}</div></div>`;
}
function grupoCifras(titulo, c) {
  return c.length ? `<div class="vivo-grupo"><h4 class="vivo-tit">${esc(titulo)}</h4><div class="cifras">${c.join("")}</div></div>` : "";
}
const VIVO_CHILE = ["dolar", "euro", "yuan", "uf", "utm", "tpm"];   // 21-11-2026: + yuan
const VIVO_FUENTES = "Banco Central, Bolsa de Santiago, Reserva Federal de St. Louis, Coinbase, USGS y los medios del país.";
const VIVO_FUENTES_AIRE = "Banco Central, Bolsa de Santiago, Reserva Federal de St. Louis, Coinbase, USGS, aire medido y los medios del país.";
function bloqueCifras(p) {
  if (!p) return "";
  const ind = {};
  for (const x of p.indicadores || []) if (x && x.clave && typeof x.valor === "number") ind[x.clave] = x;
  const val = (x) => `${esc(x.prefijo || "")}${num(x.valor, x.decimales ?? 2)}${esc(x.sufijo || "")}`;
  // 21-11-2026: el Banco Central publica la víspera el valor que rige el día hábil siguiente: se muestra con «rige 23-11».
  const chile = VIVO_CHILE.filter((k) => ind[k]).map((k) => tarjetaCifra(ind[k].nombre, ind[k].rige ? "rige " + fechaCifra(ind[k].rige) : fechaCifra(ind[k].fecha, k === "utm"), val(ind[k])));
  if (p.ipsa && typeof p.ipsa.valor === "number") chile.push(tarjetaCifra("IPSA (puntos)", String(p.ipsa.hora || "").slice(11, 16), num(p.ipsa.valor, 2), pct(p.ipsa.variacion_pct)));
  const merc = (p.mercados || []).filter((m) => m && m.nombre && typeof m.valor === "number");
  const cierre = (m) => tarjetaCifra(m.nombre, m.fecha ? "cierre " + fechaCifra(m.fecha) : "", num(m.valor, 2), pct(m.variacion_pct));
  const materia = /^(cobre|petr[oó]leo|oro|plata)/i;
  const mundo = merc.filter((m) => !materia.test(m.nombre)).map(cierre);
  if (ind.libra_cobre) mundo.push(tarjetaCifra(ind.libra_cobre.nombre, fechaCifra(ind.libra_cobre.fecha), val(ind.libra_cobre)));
  else mundo.push(...merc.filter((m) => /^cobre/i.test(m.nombre)).map(cierre));
  mundo.push(...merc.filter((m) => materia.test(m.nombre) && !/^cobre/i.test(m.nombre)).map(cierre));
  if (p.bitcoin && typeof p.bitcoin.bitcoin_usd === "number") mundo.push(tarjetaCifra("Bitcoin", fechaCifra(p.bitcoin.bitcoin_fecha), `US$${num(p.bitcoin.bitcoin_usd, 0)}`));
  // 29-11-2026 (revisión externa: «el petróleo Brent congelado... un atraso de días hace que el lector asuma que el proyecto está en
  // pausa»): no hay fuente oficial gratuita del Brent más rápida que la Reserva Federal de St. Louis (publica con días de rezago; el
  // Banco Central de Chile no tiene Brent diario y su WTI llega a la misma fecha). Se dice en la cara, en vez de dejar la duda.
  const brent = merc.find((m) => /brent/i.test(m.nombre)), sp = merc.find((m) => m.nombre === "S&P 500");
  const nota = brent && sp && brent.fecha && sp.fecha && brent.fecha < sp.fecha
    ? `<p class="vivo-nota cn-b" data-no-tr translate="no"><span class="cn-es" lang="es">El Brent trae el último cierre publicado por su fuente oficial (la Reserva Federal de St. Louis lo informa con algunos días de rezago).</span><span class="cn-en" lang="en">Brent shows the latest close published by its official source (the St. Louis Fed reports it with a few days' lag).</span></p>` : "";
  return grupoCifras("Chile", chile) + grupoCifras("Mercados del mundo", mundo.slice(0, 6)) + nota;
}

function bloqueTitulares(p) {
  const s = (p && p.titulares) || [];
  if (!s.length) return `<p class="aviso">Los titulares de las últimas horas aparecen aquí en la próxima actualización.</p>`;
  return `<div class="dos">${s.map((x) => `<div class="tarjeta titulares"><h4>${esc(x.seccion)}</h4><ol>${x.notas
    .map((n) => `<li><a href="${esc(urlSegura(n.url))}" target="_blank" rel="noopener">${esc(n.titulo)}</a> <span class="m">· ${esc(n.medio)}${n.hora ? " · " + esc(n.hora) : ""}</span></li>`)
    .join("")}</ol></div>`).join("")}</div>`;
}

function bloqueTierra(p) {
  const out = [];
  const s = p && p.sismos;
  if (s && s.mayores && s.mayores.length) {
    const m = s.mayores[0];
    out.push(`<div class="cifra"><small>Sismo mayor 24 h · ${s.n} sobre M 2,5</small><b>M ${num(m.magnitud, 1)}</b><br><small>${esc(m.referencia)} · ${esc((m.hora || "").slice(11, 16))}</small><a href="${esc(s.url)}" target="_blank" rel="noopener">USGS ↗</a></div>`);
  }
  const a = p && p.aire && p.aire.ciudades;
  for (const x of (a || []).slice(0, 5)) {
    out.push(`<div class="cifra"><small>Aire · ${esc(x.ciudad)}</small><b>${esc(x.estado || "")}</b><br><small>ICA ${esc(x.aqi)} · ${esc(x.hora || "")}</small><a href="${esc(urlSegura(x.url))}" target="_blank" rel="noopener">fuente ↗</a></div>`);
  }
  return grupoCifras(a && a.length ? "Sismos y calidad del aire" : "Sismos", out);
}

// 16-11-2026 · Germán: «en vez de colocar 07:30 cámbialo por las 9.00, porque antes de esa hora estás procesando el Newsletter y aún
// no aparece publicado». La tarea parte a las 07:30 y la edición quedó arriba entre las 08:24 y las 09:04 (7 al 16-11). Pasadas
// las 9:00 sin la edición de hoy, el aviso ya no promete una hora que pasó.
const HORA_EDICION = 7;   // 26-11-2026: la edición sale antes de las 7:00 (tarea de las 06:02; antes 08:00)
function estadoEdicion(ultima, hoy, hora) {
  if (!ultima) return "La primera edición web aparece mañana antes de las 7:00.";
  if (ultima === hoy) return "La edición de hoy ya está publicada.";
  return hora < HORA_EDICION ? "La edición de hoy se publica antes de las 7:00. Mientras, lee la última." : "La edición de hoy viene en camino. Mientras, lee la última.";
}

// 19-11-2026 (Germán: «agregues un párrafo destacando esta nueva funcionalidad… el único medio informativo de Noticias inclusivo… para
// personas no videntes», y para quien maneja o hace deporte). Germán eligió «El único medio de noticias inclusivo» y «no videntes»
// 14-12-2026 09:59 (regla 325, Germán): el título pasa a «Un medio de noticias inclusivo» (un «único» no se puede probar ante la prensa).
// después de ver el riesgo (otros medios ya leen sus notas en voz alta; Ley 20.169, art. 4 e). El enlace lleva ?voz=1, que abre la
// ventana de la voz aunque el lector haya marcado «No volver a mostrar». Cada texto es un solo nodo, para que EN_FIJO lo traduzca entero.
const VOZ_ICONO = `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false"><path d="M8 20v8M16 13v22M24 7v34M32 13v22M40 20v8" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"/></svg>`;
function vozPortada(ultima, hoy) {
  const href = ultima ? `/edicion/${ultima}?voz=1` : "/edicion?voz=1";
  return `<section id="voz" aria-labelledby="t-voz" style="border:0;padding:0"><div class="vozp"><div class="vozp-ico" aria-hidden="true">${VOZ_ICONO}</div><div class="vozp-txt">
<span class="kicker">Nuevo · Lectura por voz</span>
<h2 id="t-voz">Un medio de noticias inclusivo</h2>
<p class="lede">Cofrade News ahora se puede escuchar completo, de la primera a la última sección. Una voz te lee la edición del día y tú decides qué sigue diciendo «índice», «deportes» o «siguiente», sin tocar la pantalla. Lo creamos para que las personas no videntes puedan informarse por su cuenta de un diario escrito, y para quienes van manejando, haciendo deporte o tienen las manos ocupadas.</p>
<ol class="vozp-pasos">
<li>Abre la edición y toca «Escuchar el boletín». Si usas lector de pantalla, encontrarás «Escuchar el boletín con voz» como primer enlace de la página.</li>
<li>Cuando el navegador lo pida, permite el micrófono para darle órdenes con la voz. Si vas a manejar, enciéndelo antes de partir.</li>
<li>Di «índice» y el número o el nombre de lo que quieres escuchar (por ejemplo, «índice cinco» o «índice golf»), o «pausa», «más lento» y «salir». Los nombres en inglés y otros idiomas los dice una voz nativa. Con teclado, la barra espaciadora pausa, la I abre el índice, la N avanza y la P retrocede.</li>
</ol>
<div class="acciones"><a class="btn oro" href="${href}">${ultima && ultima === hoy ? "Escuchar la edición de hoy →" : "Escuchar la última edición →"}</a></div>
<p class="vozp-nota">Gratis y sin instalar nada. Funciona en Chrome, Edge y Safari. Cofrade News no guarda tu voz: tus órdenes las transcribe el servicio de voz del navegador o, si no lo tiene, la inteligencia artificial de Cloudflare.</p>
</div></div></section>`;
}

// 04-12-2026 (ajuste 62, Germán: «esta mejora e implementación también debe ser destacada y mencionada en el Landing Page principal»):
// tarjeta «5 idiomas» junto a la de la voz. Cada idioma es un botón que cambia la página (y lo dice en voz alta, en ese idioma).
const IDIP_CSS = `.idip .vozp-ico svg{width:38px;height:38px}.idip-ls{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0 4px;padding:0;list-style:none}
.idip-l{font:inherit;font-size:15px;font-weight:600;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:8px 16px;border-radius:999px;border:1px solid var(--linea);background:transparent;color:var(--tinta);cursor:pointer;transition:border-color .2s,background .2s}
.idip-l b{font-size:12px;letter-spacing:.06em;color:var(--oro-d,#9A7B2F)}.idip-l:hover{border-color:var(--oro-l,#E6C77A)}.idip-l[aria-pressed=true]{background:linear-gradient(160deg,var(--noche2),var(--noche));color:#F4EFE3;border-color:transparent}
.idip-l[aria-pressed=true] b{color:var(--oro-l,#E6C77A)}.idip-l:focus-visible{outline:3px solid var(--oro-l,#E6C77A);outline-offset:2px}
.idip-a11y{display:flex;gap:10px;align-items:flex-start;margin-top:14px;font-size:14.5px;line-height:1.5;color:var(--tinta2)}.idip-a11y svg{flex:0 0 22px;width:22px;height:22px;margin-top:1px;color:var(--oro-d,#9A7B2F)}`;
const IDIP_LS = [["es", "es-CL", "Español"], ["en", "en-US", "English"], ["pt", "pt-BR", "Português"], ["fr", "fr-FR", "Français"], ["de", "de-DE", "Deutsch"]];
function idiomasPortada() {
  return `<style>${IDIP_CSS}</style><section id="idiomas" aria-labelledby="t-idip" style="border:0;padding:0"><div class="vozp idip"><div class="vozp-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg></div><div class="vozp-txt">
<span class="kicker">Nuevo</span>
<h2 id="t-idip">Cofrade News, ahora en 5 idiomas</h2>
<p class="lede">Lee y escucha el boletín en español, inglés, portugués, francés y alemán, con una voz de mujer cálida y natural en cada idioma.</p>
<ul class="idip-ls" data-no-tr>${IDIP_LS.map(([c, h, n]) => `<li><button type="button" class="idip-l" data-l="${c}" lang="${h}" aria-pressed="false"><b aria-hidden="true">${c.toUpperCase()}</b>${n}</button></li>`).join("")}</ul>
<p class="sub">Elige tu idioma con el globo de arriba o salta directo con Alt + Mayús + L (en Mac, Opción + Mayús + L).</p>
<p class="idip-a11y"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="4.5" r="2"/><path d="M5 8.5l7 1.5 7-1.5M12 10v5M9 21l3-6 3 6"/></svg><span>Pensado para personas ciegas o con baja visión: el menú se recorre con las flechas del teclado y una voz confirma en voz alta el idioma elegido.</span></p>
</div></div><script>(function(){var B=[].slice.call(document.querySelectorAll('.idip-l'));function act(){var l=String(window.__lang||document.documentElement.lang||'es').slice(0,2);B.forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-l')===l))})}
B.forEach(function(b){b.addEventListener('click',function(){var l=b.getAttribute('data-l');if(typeof window.__cnElegirIdioma==='function')window.__cnElegirIdioma(l,true);else if(typeof window.__trPoner==='function')window.__trPoner(l);setTimeout(act,60)})});
document.addEventListener('cofrade-idioma',function(){setTimeout(act,0)});act()})();</script></section>`;
}

// 05-12-2026 (Germán: «Quedó perfecto... Súbelo entre las secciones de Astronomía y Deporte»): sección «Turismo, recorriendo Chile».
// La edición lleva solo el título y un espacio; el contenido (23 ciudades con sus mapas ilustrados, unos 800 KB) se carga cuando el
// lector se acerca a la sección, así la edición abre igual de rápido. Deportes y Horóscopo suben un número.
const TURISMO_V = "20261206-1935";   // 05-12-2026: sube al cambiar el contenido de Turismo, así el navegador no muestra la versión vieja
const TURISMO_SHELL = `<section class="sec" id="turismo-sec"><h2 data-no-tr translate="no">Turismo, recorriendo Chile</h2><div id="tur-slot" data-no-tr translate="no"><p class="sub" style="color:var(--gris)">Cargando el mapa de la ciudad del día…</p></div><div id="hoy-ciudad" hidden data-no-tr translate="no"><h3></h3><a></a></div></section>
<style>${VIS_TUR_CSS}</style><script>(function(){var VT=${JSON.stringify({ on: VIS_ACTIVO, base: VIS_BASE, tur: VIS_TUR, hoy: VIS_HOYCIU })},D=document,B=D.getElementById('hoy-ciudad');   // regla 594
if(!B||!(VT.on||/[?&]v=cofrade/.test(location.search)))return;var R=D.documentElement;function L(){var x=String(R.lang||'es').slice(0,2);return VT.base[x]?x:'es'}
function pintar(){var l=L();B.querySelector('h3').textContent=VT.hoy[l];var a=B.querySelector('a');a.href='/'+l+'/'+VT.base[l]+(VT.on?'':'?v=cofrade');a.textContent=VT.tur[l]+' →';var ix=D.querySelector('#cnIdx a[data-id="hoy-ciudad"] span');if(ix)ix.textContent=VT.hoy[l]}
B.hidden=false;pintar();D.addEventListener('cofrade-idioma',function(){setTimeout(pintar,60)});
function ix(){var I=D.getElementById('cnIdx');var t=I&&I.querySelector('a[data-id="turismo-sec"]');if(!t||I.querySelector('a[data-id="hoy-ciudad"]'))return !!t;
var li=D.createElement('li'),a=D.createElement('a'),sp=D.createElement('span');li.className='cn-sub';li.setAttribute('data-no-tr','');a.href='#hoy-ciudad';a.setAttribute('data-id','hoy-ciudad');sp.textContent=VT.hoy[L()];a.appendChild(sp);li.appendChild(a);var tl=t.closest('li');tl.parentNode.insertBefore(li,tl.nextSibling);return true}
var n=0;(function esperar(){if(ix())return;var I=D.getElementById('cnIdx');if(I&&window.MutationObserver){new MutationObserver(function(){ix()}).observe(I,{childList:true});return}if(++n<120)setTimeout(esperar,500)})()})()</script><script>(function(){var slot=document.getElementById('tur-slot');if(!slot)return;var sec=slot.parentNode,h=sec.querySelector('h2'),R=document.documentElement;
var TI={es:'Turismo, recorriendo Chile',en:'Tourism: exploring Chile',pt:'Turismo: percorrendo o Chile',fr:'Tourisme : à la découverte du Chili',de:'Tourismus: unterwegs in Chile'};
var CA={es:'Cargando el mapa de la ciudad del día…',en:'Loading the map of the city of the day…',pt:'Carregando o mapa da cidade do dia…',fr:'Chargement de la carte de la ville du jour…',de:'Karte der Stadt des Tages wird geladen…'};
var n0=(h.textContent.match(/^\\s*(\\d+)\\./)||[])[1]||'';
function lg(x){x=String(x||R.lang||'es').slice(0,2).toLowerCase();return TI[x]?x:'es'}
function titulo(l){if(!n0){try{var d=document.querySelector('#deportes > h2'),n=d&&parseInt(d.textContent,10);if(n>1)n0=String(n-1)}catch(e){}}
h.textContent=(n0?n0+'. ':'')+TI[l];h.setAttribute('lang',l==='pt'?'pt-BR':l);
[].forEach.call(document.querySelectorAll('a[href="#turismo-sec"]'),function(a){a.setAttribute('data-no-tr','');var w=document.createTreeWalker(a,NodeFilter.SHOW_TEXT,null),t=null,x;
while(x=w.nextNode()){if(/[A-Za-z]/.test(x.nodeValue))t=x}if(t)t.nodeValue=TI[l]})}
var hecho=null,pide=0;function cargar(l){l=l||lg();if(hecho===l)return;hecho=l;var yo=++pide;
fetch('/turismo/seccion?v=${TURISMO_V}'+(l==='es'?'':'&l='+l)).then(function(r){return r.ok?r.text():''}).then(function(t){if(yo!==pide)return;if(!t){slot.innerHTML='';return}
var tmp=document.createElement('div');tmp.innerHTML=t;var sc=[].slice.call(tmp.querySelectorAll('script'));sc.forEach(function(x){x.parentNode.removeChild(x)});
slot.innerHTML='';while(tmp.firstChild)slot.appendChild(tmp.firstChild);sc.forEach(function(x){var n=document.createElement('script');n.textContent=x.textContent;document.body.appendChild(n);n.remove()});
try{document.dispatchEvent(new CustomEvent('cofrade-seccion',{detail:'turismo'}))}catch(e){}}).catch(function(){hecho=null})}
function idioma(e){var l=lg(e&&e.detail);titulo(l);if(hecho!==null&&hecho!==l){var p=slot.querySelector('p.sub');if(!p)slot.insertAdjacentHTML('afterbegin','<p class="sub tur-carga" style="color:var(--gris)"></p>');var q=slot.querySelector('.tur-carga,p.sub');if(q)q.textContent=CA[l];cargar(l)}
else if(hecho===null){var c=slot.querySelector('p.sub');if(c)c.textContent=CA[l]}}
document.addEventListener('cofrade-idioma',function(e){setTimeout(function(){idioma(e)},0)});document.addEventListener('cofrade-idioma-listo',function(){setTimeout(idioma,0)});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){idioma()});else idioma();
if(location.hash==='#turismo-sec'||!('IntersectionObserver' in window)){cargar()}else{var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){io.disconnect();cargar()}},{rootMargin:'1500px 0px'});io.observe(sec)}
setTimeout(function(){if(hecho===null)cargar()},9000)})();</script>`;
// 05-12-2026 04:37 (Germán, con captura marcada: «Te muestro en la imagen cómo deben ir alineados los textos, para que se vea ordenado y
// uniforme»): el lema de la franja parte en la misma línea vertical que la fecha y «Edición de Santiago…» (columna de títulos), no centrado.
// La distancia se mide en el navegador porque el logo cambia de tamaño según la pantalla. 05-12-2026 06:23 (Germán: «En el teléfono la
// frase "Chile, país de paisajes y oportunidades..." debe aparecer en 2 líneas y no 3»): si no cabe en 2 líneas, baja la letra de a medio punto.
const LEMA_REW = { element(e) {
  e.before(`<style id="cnLemaIzq">.hoja .franja.lema{text-align:left;justify-content:flex-start;padding-left:var(--lema-izq,0px);text-wrap:pretty}</style>`, { html: true });
  e.after(`<script>(function(){function f(){var r=document.querySelector('.franja.lema'),t=document.querySelector('.cabecera .titulos');if(!r||!t)return;r.style.setProperty('--lema-izq','0px');var d=Math.round(t.getBoundingClientRect().left-r.getBoundingClientRect().left);r.style.setProperty('--lema-izq',(d>0&&d<r.clientWidth/2?d:0)+'px');dos(r)}function dos(r){r.style.fontSize='';var t=[].filter.call(r.children,function(x){return x.offsetHeight>0})[0]||r,fs=parseFloat(getComputedStyle(r).fontSize),lh,n=0;while(n++<16){lh=parseFloat(getComputedStyle(t).lineHeight)||fs*1.4;if(Math.round(t.getBoundingClientRect().height/lh)<=2||fs<=11)break;fs-=.5;r.style.fontSize=fs+'px'}}f();addEventListener('load',f);addEventListener('resize',f);document.addEventListener('cofrade-idioma',function(){setTimeout(f,60)});if(document.fonts&&document.fonts.ready)document.fonts.ready.then(f)})();</script>`, { html: true });
} };

function turismoRew(extra, enc) {   // regla 448: enc() = encuestas de turismo al final de la sección   // el número sale de Astronomía (que llega antes): «20. Astronomía» deja «21. Turismo…»
  // 20-12-2026 (regla 434): extra(n) agrega «Tu comuna hoy» justo después de Turismo, con el número siguiente
  let n = 0, buf = "", puesto = false;
  return {
    astro: { text(t) { buf += t.text; if (t.lastInTextNode) { const m = buf.match(/^\s*(\d+)\./); if (m && !n) n = +m[1]; buf = ""; } } },
    // 05-12-2026 05:08 (Germán: «La imagen del banner ... va antes de la sección de "Deportes" y no antes de "Turismo»): Turismo va
    // justo al cerrar Astronomía, así el banner de Deportes queda pegado a Deportes. Si una edición no trae Astronomía, va antes de Deportes.
    tras: { element(e) { e.onEndTag((f) => { puesto = true; f.after(caja(), { html: true }); }); } },
    antes: { element(e) { if (!puesto) e.before(caja(), { html: true }); } },
  };
  function caja() { const sh = enc ? TURISMO_SHELL.replace("</div></section>", "</div>" + enc() + "</section>") : TURISMO_SHELL;
    return bannerAparte("turismo") + (n ? sh.replace("<h2 data-no-tr translate=\"no\">Turismo, recorriendo Chile</h2>", `<h2 data-no-tr translate="no">${n + 1}. Turismo, recorriendo Chile</h2>`) : sh) + (extra ? extra(n ? n + 2 : 0) : ""); }
}
function turismoRenum(k = 1) {   // «21. Deportes» pasa a «22. Deportes» (el texto puede llegar en trozos); con «Tu comuna hoy», a «23.» (k = 2)
  let buf = "";
  return { text(t) { buf += t.text; if (t.lastInTextNode) { t.replace(buf.replace(/^(\s*)(\d+)\./, (m, a, n) => a + (+n + k) + "."), { html: false }); buf = ""; } else t.remove(); } };
}

async function cuerpoPortada(ctx, env) {
  const [lista, p, h, tasas, ausP] = await Promise.all([indice(ctx), pulso(ctx, env), historia(ctx), tasasBcch(ctx), preciosAuspicio(env).catch(() => AUSPICIO)]);   // 10-12-2026: precio mínimo de auspicio del Panel (regla 189)   // 15-11-2026: a la vez (29-11: + tasas del Banco Central)
  const ultima = lista[0];
  const hoy = fechaChile();
  const estado = estadoEdicion(ultima, hoy, horaDeChile());
  const hora = p && p.generado ? String(p.generado).slice(11, 16) : "";
  const piz = pizarra(h, p);
  const heroViejo = `<style>${CINTA_CSS}</style><section class="lujo" aria-label="Portada">${cintaIndicadores(p, h)}<img class="agua" src="/marca-agua.webp" alt="" aria-hidden="true">
<div class="hoja lujo-in"><div class="lujo-txt"><span class="kicker">El diario de la mañana · Gratuito</span>
<h1>Chile y el mundo, ordenados en minutos y con <em>datos verificados.</em></h1>
<p class="lede">Cada mañana a las 7:00: economía, política, turismo, ciencia, deportes, clima, vuelos y más. Cada cifra con su fuente.</p>
${cajaLectores(env)}
<div class="acciones"><a class="btn oro cn-glow" href="/edicion">Leer Edición${ultima === hoy ? " de hoy" : ""} →</a><a class="btn plata" href="/bienvenida">Datos para Turistas</a><a class="btn claro" href="#puente">Dashboard Financiero</a><a class="btn claro" href="/edicion?podcast=1">Podcast</a></div>
<ul class="sellos"><li>${ultima ? (ultima === hoy ? "Edición de hoy publicada" : "Última edición: " + esc(fechaLarga(ultima))) : "Primera edición muy pronto"}</li><li>Cada dato con su fuente</li><li>Bienvenido a Chile, la joya del Pacífico, y un excelente país para invertir</li></ul></div>
${piz || `<aside class="pizarra"><div class="piz-cab">Hoy · <span data-iso="${hoy}">${esc(fechaLarga(hoy))}</span></div><p style="margin:6px 0 0;color:#D8D2C4">${esc(estado)}</p></aside>`}</div><style>${AMANECER_CSS}</style></section>`;
  // Regla 753 (02-01-2027): portada «B2 Pro» con la noticia de mayor impacto del día; sin «Lo que mueve la aguja», la de siempre.
  const pd = ultima ? await portadaDia(ctx, env, ultima).catch(() => null) : null;
  const pizDia = piz || `<aside class="pizarra"><div class="piz-cab">Hoy · <span data-iso="${hoy}">${esc(fechaLarga(hoy))}</span></div><p style="margin:6px 0 0;color:#D8D2C4">${esc(estado)}</p></aside>`;
  const txtHero = `<span class="kicker">El diario de la mañana · Gratuito</span>
<h2>Chile y el mundo, ordenados en minutos y con <em>datos verificados.</em></h2>
<p class="lede">Cada mañana a las 7:00: economía, política, turismo, ciencia, deportes, clima, vuelos y más. Cada cifra con su fuente.</p>
${cajaLectores(env)}`;
  const hero = pd && pd.claves && pd.claves.length ? `<style>${CINTA_CSS}${PORTADA_DIA_CSS}</style><section class="lujo pd" aria-label="Portada">${cintaIndicadores(p, h)}<img class="agua" src="/marca-agua.webp" alt="" aria-hidden="true">${heroDia(pd, { hoy, ultima, txtHero, piz: pizDia })}<style>${AMANECER_CSS}</style></section>${PORTADA_DIA_JS}` : heroViejo;
  const cuerpo = `<style>${DIVIDENDO_CSS}</style>${bloqueDividendo(tasas, p)}${INSTALAR_HTML}<style>${LECTORES_CSS}</style>${EVENTOS_JS}${LECTORES_JS}
${vozPortada(ultima, hoy)}${idiomasPortada()}<style>${RSI_CSS}</style>${seccionRadiosPortada()}
${cintaConcurso()}${INVITA_PORTADA}
<!--PODCAST-->
<section aria-labelledby="t-secc" style="border:0;padding-top:40px"><span class="kicker">${ultima ? (ultima === hoy ? "Hoy · " : "Última edición · ") : ""}<span data-iso="${ultima || hoy}">${esc(fechaLarga(ultima || hoy))}</span></span>
<h2 class="titulo-lujo" id="t-secc">${esc(estado)}</h2><p class="sub">Doce secciones, cada mañana, con la fuente de cada dato.</p>
<div class="secc">${SECCIONES_LUJO.map(([ic, t, d]) => `<a class="sec-card" href="/edicion" style="text-decoration:none">${icono(ic)}<div><b>${esc(t)}</b><p>${esc(d)}</p></div></a>`).join("")}</div></section>
<section id="en-vivo" aria-labelledby="t-vivo"><h3 id="t-vivo"><span class="vivo">En vivo</span></h3>
<p class="sub">${hora ? `Actualizado a las ${esc(hora)}${p.proxima ? ` · próxima actualización ${esc(p.proxima)}` : ""}.` : "Se actualiza cada 2 horas, de 07:00 a 23:00."} ${p && p.aire && (p.aire.ciudades || []).length ? VIVO_FUENTES_AIRE : VIVO_FUENTES}</p>
${bloqueCifras(p)}<style>${RADIOS_PORTADA_CSS}</style>${bloqueRadiosPortada()}${reproductorRadio({ fab: true })}${bloqueTierra(p)}${bloqueTitulares(p)}</section>${SUBIR_PORTADA}
<section aria-labelledby="t-gal"><h2 class="titulo-lujo" id="t-gal">Así se ve por dentro</h2><p class="sub">Algunos de los gráficos de la edición, tal como los recibes cada mañana.</p>
<div class="galeria">
<div class="g-fila"><figure style="--r:2.347"><img src="/capturas/indicadores.webp" alt="Gráfico del dólar en los últimos dos meses" loading="lazy" width="1000" height="426"><figcaption><b>Indicadores y monedas</b>El dólar día a día, con la UF, el euro y el yuan.</figcaption></figure><figure style="--r:1.086"><img src="/capturas/mercados.webp" alt="Variación diaria de los mercados" loading="lazy" width="962" height="886"><figcaption><b>Mercados</b>Wall Street, cobre, petróleo, IPSA y bolsas de Europa.</figcaption></figure></div>
<div class="g-fila"><figure style="--r:1.387;--f:#FBF8F2"><img src="/capturas/perspectivas-2050.webp" alt="Inversión en megaproyectos por sector" loading="lazy" width="1000" height="721"><figcaption><b>Perspectivas 2050</b>Inversión en megaproyectos por sector.</figcaption></figure><figure style="--r:2.725;--f:#FBF8F2"><img src="/capturas/estrecho.webp" alt="Mapa del Estrecho de Magallanes" loading="lazy" width="1000" height="367"><figcaption><b>Mar y navegación</b>Oleaje, mareas y el paso por el Estrecho de Magallanes.</figcaption></figure></div>
<div class="g-fila"><figure style="--r:0.564"><img src="/capturas/industrias.webp" alt="Mapa de Chile por industria" loading="lazy" width="700" height="1242"><figcaption><b>Industrias de Chile</b>Qué produce cada región.</figcaption></figure><figure style="--r:3.135"><img src="/capturas/gobiernos.webp" alt="Indicadores económicos por gobierno" loading="lazy" width="1000" height="319"><figcaption><b>Avances por gobierno</b>Crecimiento, inflación, desempleo y deuda.</figcaption></figure></div>
</div></section>
<section id="puente" style="border:0;padding:0"><div class="puente"><img class="agua" src="/marca-agua.webp" alt="" aria-hidden="true">
<span class="kicker">Para socios · Inauguración el 15 de diciembre</span><h2>Puente de Mando · Dashboard Financiero</h2>
<p class="lede">Para quienes toman decisiones: bolsa chilena y extranjera, ETF, cripto y blockchain, el dinero que entra y sale de Chile, y el radar político y regulatorio que mueve los mercados. Todo en un solo lugar, explicado en simple.</p>
<div class="pilares">
<div class="pilar"><b>Mercados</b><span>IPSA, Wall Street, Europa y Asia, bonos, cobre, oro y petróleo.</span></div>
<div class="pilar"><b>ETF y cripto</b><span>Los fondos que más se transan, Bitcoin, Ethereum y el ánimo del mercado cripto.</span></div>
<div class="pilar"><b>Dinero en movimiento</b><span>Qué compran y venden las AFP, los fondos mutuos y los inversionistas extranjeros.</span></div>
<div class="pilar"><b>Radar político</b><span>Las leyes y normas que se votan y a qué sectores afectan.</span></div>
<div class="pilar"><b>Calendario</b><span>Reuniones del Banco Central, de la Reserva Federal y los datos que vienen.</span></div>
<div class="pilar"><b>Herramientas</b><span>Conversor UF, dólar y euro, calculadora de IPC, interés compuesto y crédito hipotecario.</span></div>
</div>
<div class="precio-lujo"><span class="monto">$5.000 <small>al mes</small></span><span class="extra">7 días gratis · Plan anual $55.000 (un mes de regalo) · Socios de la Cofradía con precio preferente</span><span class="extra">Socios fundadores: te inscribes hoy y el primer cobro llega el 1 del mes siguiente.</span></div>
<div class="acciones"><a class="btn oro" href="/socios/fundador">Quiero ser socio fundador</a><a class="btn claro" href="/mercados">Ver mercados en vivo</a></div>
<p class="legal">Información general y educativa. No constituye asesoría de inversión ni recomendación de compra o venta, y no considera tu situación personal.</p></div></section>
<section id="archivo" aria-labelledby="t-arch"><h3 id="t-arch">Archivos</h3><p class="sub">Las 12 ediciones publicadas más recientes.</p>
${lista.length ? `<div class="archivo" id="archivoLista">${lista.map((f, i) => `<a href="/edicion/${f}" data-iso="${f}"${i >= MAX_ARCHIVO ? " hidden" : ""}>${esc(fechaLarga(f))}</a>`).join("")}</div>${archivoMas(lista.length)}` : `<p class="aviso">El archivo empieza con la próxima edición.</p>`}</section>
<section id="socios" aria-labelledby="t-soc"><div class="socios"><div><h3 id="t-soc">Área de socios</h3>
<p class="sub">Informes financieros, análisis de mercado y contenidos exclusivos para socios.</p><a class="btn linea" href="/socios">Ingresar</a></div>
<div class="tarjeta" id="publicite"><span class="kicker">Publicite aquí</span><p style="margin:8px 0 6px">Su marca cada mañana frente a lectores que deciden.</p>
<div class="precio"><small style="font-size:15px;color:var(--gris)">desde</small> UF ${ufTxt(ufDesde(ausP))} <small style="font-size:15px;color:var(--gris)">al mes</small></div><div class="acciones" style="margin-top:14px"><a class="btn oro" href="/auspicia">Ver planes y audiencia</a><button type="button" class="btn linea pub-abrir" data-interes="Cofrade News" aria-haspopup="dialog">Quiero publicitar</button></div></div></div></section>
${INSTALAR_DLG}${INSTALAR_JS}${ALERTAS_JS}`;
  return { cuerpo, p, hero };
}

// 19-11-2026 · «Oído en la nube» (Germán, 18:18: «NO escuchó mi voz (debes repararlo URGENTE!!!!!)... Es de vital importancia que
// reconozcas el micrófono para ayudar a las personas "No videntes"»). Microsoft Edge tiene caído su reconocimiento de voz desde abril de
// 2026 y Firefox no lo trae: el lector manda aquí solo la frase que dijo (WAV de 16 kHz, máximo ~11 s) y Workers AI (Whisper) la transcribe.
// No se guarda nada: ni el audio ni el texto. Freno: 30 frases por minuto y por conexión (binding LIMITE).
// 14-12-2026 (regla 338, Germán 17:07: «no funciona el micrófono al hablarle a la voz... sin esta función no pueden las personas no videntes
// utilizar nuestro Newsletter»). Causa: a las 20:07 UTC el cupo gratis del día de Workers AI (10.000 neuronas) estaba agotado: Mistral
// (traducciones y resúmenes) 6.669, Llama (curaduría) 1.627, traducciones m2m100 634, otro Worker 415. Whisper, el oído, gastó 1,2 neuronas
// en 29 frases, pero quedó sin servicio hasta las 00:00 UTC. Ahora lo que no es el oído tiene un tope diario (IA_TOPE) contado en D1, y si
// Cloudflare responde «cupo agotado» todo lo no esencial se detiene hasta el día siguiente: el oído siempre conserva su reserva.
const IA_TOPE = 6500;
const IA_FIJO = { tr: 2, resto: 90, nt: 15, cur: 40, audio: 60 };   // estimación si la respuesta no trae tokens
const IA_TASA = { "@cf/mistralai/mistral-small-3.1-24b-instruct": [0.0319, 0.0505], "@cf/meta/llama-3.3-70b-instruct-fp8-fast": [0.0266, 0.2048] };   // neuronas por token (entrada, salida)
const IA_MEM = { dia: "", n: 0, resto: 0, t: 0, agotado: "" };
const iaDia = () => new Date().toISOString().slice(0, 10);
const iaEsCupo = (e) => /4006|daily free allocation|neurons/i.test(String((e && e.message) || e || ""));
function iaFalla(e) { if (iaEsCupo(e)) IA_MEM.agotado = iaDia(); }
async function iaPuede(env, uso) {
  const d = iaDia();
  if (IA_MEM.agotado === d) return false;
  if (!env || !env.DB) return true;
  if (IA_MEM.dia !== d || Date.now() - IA_MEM.t > 30000) {
    try {
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS ia_cupo (dia TEXT NOT NULL, uso TEXT NOT NULL, n REAL NOT NULL, PRIMARY KEY (dia, uso))").run();
      const r = await env.DB.prepare("SELECT COALESCE(SUM(n), 0) AS s, COALESCE(SUM(CASE WHEN uso = 'resto' THEN n END), 0) AS r FROM ia_cupo WHERE dia = ?").bind(d).first();
      IA_MEM.dia = d; IA_MEM.n = Number((r && r.s) || 0); IA_MEM.resto = Number((r && r.r) || 0); IA_MEM.t = Date.now();
    } catch { return true; }   // sin base no se bloquea nada
  }
  return IA_MEM.n + (IA_FIJO[uso] || 20) <= iaTopeDe(uso) && iaRestoNocheOk(uso, IA_MEM.resto + (IA_FIJO[uso] || 20));
}
// Regla 574 (25-12-2026, Agente reparador): a las 04:00 UTC el tope diario ya estaba lleno (6.486 de 6.500): tras el reinicio de las
// 00:00 UTC, el traductor en vivo («resto») gastó ~5.100 neuronas en lo que quedaba de la edición de AYER (~900 frases EN, PT, FR y DE).
// La edición de HOY llega cerca de las 07:00 de Chile y lo que el sitio le agrega después quedaba en español todo el día en 4 idiomas.
// Ahora, antes de las 07:00 de Chile, «resto» solo puede llegar a IA_TOPE - IA_RESERVA_EDICION: lo demás queda guardado para la edición
// nueva. El resto de los usos (titulares, curaduría, audio) no cambia y el oído nunca pasa por el tope.
const IA_RESERVA_EDICION = 3000;
let _FMT_HORA_IA = null;
function horaChileNum(d = new Date()) {
  _FMT_HORA_IA = _FMT_HORA_IA || new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "2-digit", hourCycle: "h23" });
  return Number(_FMT_HORA_IA.format(d)) % 24;
}
function iaTopeDe(uso, d = new Date()) { return uso === "resto" && horaChileNum(d) < 7 ? IA_TOPE - IA_RESERVA_EDICION : IA_TOPE; }
// Regla 601 (26-12-2026, Agente reparador): la reserva 574 contaba el total del día, y los titulares (nt) y la curaduría (cur), que se
// preparan de madrugada para la edición, se comían esas 3.000 neuronas: a las 06:45 de Chile iban resto 3.427 + nt 1.002 + cur 542 = 4.971,
// y a la edición nueva le quedaban solo ~1.500 (no alcanza: el 25-12 quedaron 4 párrafos en español en EN, PT y FR). Ahora, antes de las
// 07:00 de Chile, «resto» además no pasa de IA_RESTO_NOCHE con su propio gasto: lo que sobra de la edición de ayer espera al reinicio.
const IA_RESTO_NOCHE = 1800;
function iaRestoNocheOk(uso, restoConEste, d = new Date()) { return uso !== "resto" || horaChileNum(d) >= 7 || restoConEste <= IA_RESTO_NOCHE; }
async function iaAnota(env, uso, modelo, r) {
  const u = r && r.usage, k = IA_TASA[modelo];
  const n = u && k && (u.prompt_tokens || u.completion_tokens) ? (u.prompt_tokens || 0) * k[0] + (u.completion_tokens || 0) * k[1] : (IA_FIJO[uso] || 20);
  const d = iaDia();
  if (IA_MEM.dia === d) { IA_MEM.n += n; if (uso === "resto") IA_MEM.resto += n; }
  if (!env || !env.DB) return;
  try { await env.DB.prepare("INSERT INTO ia_cupo (dia, uso, n) VALUES (?, ?, ?) ON CONFLICT (dia, uso) DO UPDATE SET n = n + excluded.n").bind(d, uso, n).run(); } catch { /* */ }
}
// 14-12-2026 (regla 339, Germán 17:23: «Es urgente tener un Plan B y un Plan C, para que jamás se agoten estos créditos y funcione
// perfectamente bien desde cualquier dispositivo»). Plan B: si Workers AI falla, /oido usa Whisper en Groq (plan gratis: 20 frases por
// minuto, 2.000 al día, sin tarjeta; Groq no entrena con los datos y no guarda las consultas por defecto). Solo corre si existe el secreto
// GROQ_API_KEY. Plan C: el oído dentro del aparato (Whisper en el navegador, sin créditos): /oido-local sirve sus archivos desde el
// propio sitio, con caché larga, solo de una lista cerrada (no es un proxy abierto).
const GROQ_STT = "https://api.groq.com/openai/v1/audio/transcriptions";
const GROQ_MEM = { hasta: 0 };
async function oidoGroq(env, wav, lang) {
  if (!env || !env.GROQ_API_KEY || Date.now() < GROQ_MEM.hasta) return null;
  try {
    const f = new FormData();
    f.append("file", new Blob([wav], { type: "audio/wav" }), "frase.wav");
    f.append("model", "whisper-large-v3-turbo"); f.append("language", lang); f.append("response_format", "json"); f.append("temperature", "0"); f.append("prompt", OIDO_PISTA[lang] || OIDO_PISTA.es);   // regla 343
    const r = await fetch(GROQ_STT, { method: "POST", headers: { Authorization: "Bearer " + env.GROQ_API_KEY }, body: f });
    if (r.status === 429) { GROQ_MEM.hasta = Date.now() + 60000 * Math.min(60, Number(r.headers.get("retry-after") || 1)); return null; }
    if (!r.ok) return null;
    const j = await r.json();
    return String((j && j.text) || "");
  } catch { return null; }
}
const OL_TRANSF = "4.3.2", OL_ORT = "1.31.0-dev.20260914-8d85527a0";
const OL_ORT_ARCH = /^ort-wasm-simd-threaded(\.asyncify|\.jsep)?\.(mjs|wasm)$/;
const OL_HF = /^onnx-community\/whisper-(tiny|base)\/resolve\/main\/(config\.json|generation_config\.json|preprocessor_config\.json|tokenizer\.json|tokenizer_config\.json|onnx\/(encoder_model|decoder_model_merged)_quantized\.onnx)$/;
const OL_TIPO = { mjs: "text/javascript; charset=utf-8", js: "text/javascript; charset=utf-8", wasm: "application/wasm", json: "application/json; charset=utf-8", onnx: "application/octet-stream" };
async function oidoLocalArchivo(req, p) {
  const r = p.slice("/oido-local/".length);
  let origen = "";
  if (r === "lib/transformers.min.js") origen = `https://cdn.jsdelivr.net/npm/@huggingface/transformers@${OL_TRANSF}/dist/transformers.min.js`;
  else if (r.startsWith("ort/") && OL_ORT_ARCH.test(r.slice(4))) origen = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${OL_ORT}/dist/${r.slice(4)}`;
  else if (r.startsWith("hf/") && OL_HF.test(r.slice(3))) origen = "https://huggingface.co/" + r.slice(3);
  if (!origen) return new Response("no", { status: 404, headers: SEGURIDAD });
  if (req.method !== "GET" && req.method !== "HEAD") return new Response("no", { status: 405, headers: SEGURIDAD });
  const o = await fetch(origen, { cf: { cacheTtl: 2592000, cacheEverything: true } });
  if (!o.ok) return new Response("no disponible", { status: 502, headers: { "Cache-Control": "no-store", ...SEGURIDAD } });
  const ext = (r.match(/\.([a-z]+)$/) || [])[1];
  return new Response(req.method === "HEAD" ? null : o.body, { status: 200, headers: { ...SEGURIDAD, "Content-Type": OL_TIPO[ext] || "application/octet-stream",
    "Cache-Control": "public, max-age=2592000, immutable", "Cross-Origin-Resource-Policy": "same-origin", ...(o.headers.get("Content-Length") ? { "Content-Length": o.headers.get("Content-Length") } : {}) } });
}
// Regla 343 (14-12-2026, Germán: «escucha, pero... mal»): a Whisper se le dice qué palabras puede oír (órdenes y signos), en cada idioma.
// Si devuelve la lista misma (pasa en el silencio), se descarta.
const OIDO_PISTA = {
  es: "Cofrade News. Índice, índice uno, índice dos, índice tres, siguiente, anterior, repite, pausa, sigue, ayuda, todo, todos. Aries, Tauro, Géminis, Cáncer, Leo, Virgo, Libra, Escorpio, Sagitario, Capricornio, Acuario, Piscis.",
  en: "Cofrade News. Index, index one, index two, next, previous, repeat, pause, continue, help, all. Aries, Taurus, Gemini, Cancer, Leo, Virgo, Libra, Scorpio, Sagittarius, Capricorn, Aquarius, Pisces.",
  pt: "Cofrade News. Índice, índice um, índice dois, próxima, anterior, repetir, pausa, continuar, ajuda, tudo, todos. Áries, Touro, Gêmeos, Câncer, Leão, Virgem, Libra, Escorpião, Sagitário, Capricórnio, Aquário, Peixes.",
  fr: "Cofrade News. Sommaire, sommaire un, sommaire deux, suivant, précédent, répéter, pause, reprendre, aide, tout, tous. Bélier, Taureau, Gémeaux, Cancer, Lion, Vierge, Balance, Scorpion, Sagittaire, Capricorne, Verseau, Poissons.",
  de: "Cofrade News. Inhalt, Inhalt eins, Inhalt zwei, weiter, zurück, wiederholen, Pause, fortsetzen, Hilfe, alles, alle. Widder, Stier, Zwillinge, Krebs, Löwe, Jungfrau, Waage, Skorpion, Schütze, Steinbock, Wassermann, Fische.",
};
function oidoEsPista(t, lang) {
  const n = (x) => x.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim();
  const v = new Set(n(OIDO_PISTA[lang] || OIDO_PISTA.es).split(" ")), w = n(t).split(" ").filter(Boolean);
  return /cofrade news/i.test(t) || (w.length >= 6 && w.filter((x) => v.has(x)).length / w.length > 0.8);
}
const OIDO_MAX = 360000;
const OIDO_RUIDO = /subt[ií]tul|amara\.org|gracias por (ver|mirar)|suscr[ií]b|thanks? for watching|like and subscribe|^[\W_]*$/i;   // lo que Whisper «oye» en el silencio
async function oidoNube(req, env) {
  if (!ORIGEN_OK(req)) return jsonR({ t: "", e: "origen" }, 403);
  if (!/^audio\/wav\b/i.test(req.headers.get("Content-Type") || "")) return jsonR({ t: "", e: "tipo" }, 415);
  if (Number(req.headers.get("Content-Length") || 0) > OIDO_MAX) return jsonR({ t: "", e: "largo" }, 413);
  if (!(await bajoLimite(env, "oido:" + (req.headers.get("CF-Connecting-IP") || "?")))) return jsonR({ t: "", e: "limite" }, 429);
  const b = new Uint8Array(await req.arrayBuffer());
  if (b.byteLength > OIDO_MAX || b.byteLength < 3200) return jsonR({ t: "", e: "largo" }, 413);
  const tag = (i) => String.fromCharCode(b[i], b[i + 1], b[i + 2], b[i + 3]);
  if (tag(0) !== "RIFF" || tag(8) !== "WAVE") return jsonR({ t: "", e: "tipo" }, 415);
  const lang = (/^(en|pt|fr|de)/i.exec(new URL(req.url).searchParams.get("l") || "") || ["es"])[0].toLowerCase();   // regla 333: también pt, fr y de (antes iban como «es»)
  let t = "", fallaA = null;
  try {
    if (env.AI) {
      let bin = "";
      for (let i = 0; i < b.length; i += 0x8000) bin += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
      const r = await env.AI.run("@cf/openai/whisper-large-v3-turbo", { audio: btoa(bin), language: lang, task: "transcribe", vad_filter: true, initial_prompt: OIDO_PISTA[lang] });   // regla 343
      t = String((r && r.text) || "");
    } else if (env.AI_PRUEBA) {   // solo en el arnés de pruebas (Miniflare)
      const r = await env.AI_PRUEBA.fetch("https://ia.prueba/oido?l=" + lang, { method: "POST", body: b });
      if (!r.ok) return jsonR({ t: "", e: "ia" }, 502);
      t = await r.text();
    } else return jsonR({ t: "", e: "sin-ia" }, 503);
  } catch (e) { iaFalla(e); fallaA = e; }
  if (fallaA) {   // regla 339 (Plan B): Cloudflare no pudo; Whisper en Groq, gratis y sin entrenar con los datos, si hay llave
    const g = await oidoGroq(env, b, lang);
    if (g === null) return iaEsCupo(fallaA) ? jsonR({ t: "", e: "cuota" }, 503) : jsonR({ t: "", e: "ia" }, 502);
    t = g;
  }
  t = t.replace(/\s+/g, " ").trim().slice(0, 240);
  return jsonR({ t: OIDO_RUIDO.test(t) || oidoEsPista(t, lang) ? "" : t });
}

async function portada(env, ctx, req) {
  const [{ cuerpo: c0, hero, p }, , pod] = await Promise.all([cuerpoPortada(ctx, env), prepararAnuncios(env), podcastPortada(env).catch(() => "")]);
  const cuerpo = c0.replace("<!--PODCAST-->", () => pod);   // 20-11-2026: podcast diario, los 3 episodios más nuevos (modulos/podcast.js); con función, un «$&» del título no altera nada
  ctx.waitUntil(cmRecordatorios(env, ctx));   // 10-12-2026 (regla 188): recordatorios del CRM y de los pendientes, 1 correo al día
  ctx.waitUntil(lectRecordar(env, ctx));   // 11-12-2026 (regla 200): segundo correo de verificación a los «Sin verificar» de 2 días o más
  ctx.waitUntil(lectInvitar(env, ctx));   // 20-12-2026 12:51: invitación a encuestas y Carta, 5 horas después de confirmar
  ctx.waitUntil(revisarRenovaciones(env, ctx));   // 16-11-2026: correos de renovación de los anunciantes (como mucho 1 revisión por hora)
  ctx.waitUntil(revivirPulso(env, p));
  ctx.waitUntil(kitRelojVisita(env));   // 01-12-2026: el Worker no tiene reloj propio; la visita sube a Kit los códigos de referido
  // 15-11-2026: el vigía corre cada 3 horas; su propia visita reinicia el reloj y la de un lector lo despierta si GitHub se atrasó
  ctx.waitUntil(/CofradeNews-Vigia/.test((req && req.headers.get("User-Agent")) || "") ? marcarVigia(env) : revivirVigia(env));
  ctx.waitUntil(vigilanteRevisar(env, "visita"));   // 30-11-2026 (opción C): la visita también es reloj del vigilante (una vez por hora)
  ctx.waitUntil(revisarMenciones(env));   // 20-11-2026: menciones en medios, un paso (una descarga como mucho) en segundo plano (modulos/difusion.js)
  ctx.waitUntil(revisarConcurso(env));    // 20-11-2026: borrados de las bases del concurso (cada 12 h) y sorteo de respaldo el 26-12 (modulos/difusion.js)
  ctx.waitUntil(revisarPodcast(env));     // 20-11-2026: episodios nuevos de la lista del podcast en YouTube, cada 2 h (modulos/podcast.js)
  return html(marco({ titulo: "Cofrade News · Diario de la Cofradía, Chile y el mundo cada mañana", descripcion: "Cofrade News (cofrad.es), el diario gratuito de la Cofradía y sus cofrades: Chile y el mundo cada mañana, con economía, política y Congreso, conflictos, ciencia, deportes, clima y vuelos, con datos verificados.", cuerpo, hero, compartir: true }), 200,
    { "Cache-Control": "public, max-age=120" });
}

// 13-11-2026 · /mercados: widgets oficiales de TradingView (gratis para sitios web, con su atribución visible). Datos con el desfase
// que exigen las bolsas. Solo esta página los carga (su propia política de seguridad).
function tv(tipo, cfg, alto) {
  return `<div class="tradingview-widget-container" style="height:${alto}px"><div class="tradingview-widget-container__widget" style="height:calc(100% - 32px)"></div>`
    + `<div class="tradingview-widget-copyright"><a href="https://es.tradingview.com/" rel="noopener nofollow" target="_blank">Gráficos de TradingView</a></div>`
    + `<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-${tipo}.js" async>${JSON.stringify({ locale: "es", colorTheme: "light", isTransparent: true, ...cfg })}<\/script></div>`;
}
function paginaMercados() {
  const cinta = tv("ticker-tape", { symbols: [
    { proName: "FX_IDC:USDCLP", title: "Dólar / peso" }, { proName: "FOREXCOM:SPXUSD", title: "S&P 500" }, { proName: "FOREXCOM:NSXUSD", title: "Nasdaq 100" },
    { proName: "FOREXCOM:DJI", title: "Dow Jones" }, { proName: "COMEX:HG1!", title: "Cobre" }, { proName: "TVC:GOLD", title: "Oro" }, { proName: "TVC:UKOIL", title: "Petróleo Brent" },
    { proName: "BITSTAMP:BTCUSD", title: "Bitcoin" }, { proName: "BITSTAMP:ETHUSD", title: "Ethereum" }, { proName: "FX:EURUSD", title: "Euro / dólar" } ],
    showSymbolLogo: true, displayMode: "adaptive" }, 78);
  const resumen = tv("market-overview", { dateRange: "12M", showChart: true, width: "100%", height: "100%", tabs: [
    { title: "Índices", symbols: [{ s: "FOREXCOM:SPXUSD", d: "S&P 500" }, { s: "FOREXCOM:NSXUSD", d: "Nasdaq 100" }, { s: "FOREXCOM:DJI", d: "Dow Jones" }, { s: "INDEX:NKY", d: "Nikkei 225" }, { s: "INDEX:DEU40", d: "DAX" }, { s: "FOREXCOM:UKXGBP", d: "FTSE 100" }] },
    { title: "Materias primas", symbols: [{ s: "COMEX:HG1!", d: "Cobre" }, { s: "TVC:GOLD", d: "Oro" }, { s: "TVC:SILVER", d: "Plata" }, { s: "TVC:UKOIL", d: "Petróleo Brent" }, { s: "TVC:USOIL", d: "Petróleo WTI" }] },
    { title: "Monedas", symbols: [{ s: "FX_IDC:USDCLP", d: "Dólar / peso chileno" }, { s: "FX:EURUSD", d: "Euro / dólar" }, { s: "FX_IDC:USDBRL", d: "Dólar / real" }, { s: "FX_IDC:USDCNY", d: "Dólar / yuan" }] },
    { title: "ETF", symbols: [{ s: "AMEX:SPY", d: "SPY · S&P 500" }, { s: "NASDAQ:QQQ", d: "QQQ · Nasdaq 100" }, { s: "ECH", d: "ECH · Acciones de Chile" }, { s: "AMEX:EWZ", d: "EWZ · Brasil" }, { s: "AMEX:GLD", d: "GLD · Oro" }, { s: "NASDAQ:IBIT", d: "IBIT · Bitcoin" }] },
    { title: "Cripto", symbols: [{ s: "BITSTAMP:BTCUSD", d: "Bitcoin" }, { s: "BITSTAMP:ETHUSD", d: "Ethereum" }, { s: "COINBASE:SOLUSD", d: "Solana" }] } ] }, 560);
  const calor = tv("stock-heatmap", { dataSource: "SPX500", grouping: "sector", blockSize: "market_cap_basic", blockColor: "change", hasTopBar: false, isZoomEnabled: true, hasSymbolTooltip: true, width: "100%", height: "100%" }, 520);
  const cripto = tv("crypto-coins-heatmap", { dataSource: "Crypto", blockSize: "market_cap_calc", blockColor: "change", hasTopBar: false, isZoomEnabled: true, hasSymbolTooltip: true, width: "100%", height: "100%" }, 460);
  const agenda = tv("events", { importanceFilter: "0,1", countryFilter: "cl,us,eu,cn,br", width: "100%", height: "100%" }, 560);
  const cuerpo = `<section style="border:0;padding-top:34px"><span class="kicker">Gratis · Datos con el desfase que exigen las bolsas</span>
<h1 class="titulo-lujo" style="font-size:clamp(34px,5vw,54px)">Mercados en vivo</h1>
<p class="lede">Índices, monedas, materias primas, ETF y cripto del mundo en una sola página. Los gráficos son de TradingView; la lectura de lo que significa para Chile llega cada mañana en la edición.</p></section>
${cinta}
<section aria-labelledby="t-res"><h2 class="titulo-lujo" id="t-res">Resumen del mundo</h2><p class="sub">Toca una pestaña y luego un instrumento para ver su gráfico de 12 meses.</p>${resumen}</section>
<section aria-labelledby="t-cal"><h2 class="titulo-lujo" id="t-cal">Dónde se movió el dinero hoy</h2><p class="sub">Las 500 mayores empresas de EE. UU. por sector: el tamaño es su valor bursátil y el color, cuánto subió o bajó.</p>${calor}</section>
<section aria-labelledby="t-cri"><h2 class="titulo-lujo" id="t-cri">Cripto</h2><p class="sub">Las principales criptomonedas por valor de mercado y su variación del día.</p>${cripto}</section>
<section aria-labelledby="t-age"><h2 class="titulo-lujo" id="t-age">Agenda económica</h2><p class="sub">Los datos y decisiones que vienen en Chile, EE. UU., Europa, China y Brasil.</p>${agenda}</section>
<p class="legal" style="color:var(--gris)">Información general y educativa. No constituye asesoría de inversión ni recomendación de compra o venta. Los precios pueden tener un desfase de 15 minutos o más.</p>`;
  return html(marco({ titulo: "Mercados en vivo · Cofrade News", descripcion: "Índices, monedas, materias primas, ETF y cripto del mundo en una sola página, gratis.", cuerpo, canonica: "/mercados" }), 200,
    { "Cache-Control": "public, max-age=300" }, CSP_MERCADOS);
}

function paginaSocios(dentro, error = "", inf = null, lista = [], listo = "") {   // 13-12-2026 (punto 11): con el informe semanal de Puente de Mando · listo: regla 380
  const cuerpo = dentro
    ? (inf ? `${informeHtml(inf, lista)}<div class="acciones"><a class="btn linea" href="/socios/salir">Cerrar sesión</a></div>`
      : `<section style="border:0"><span class="kicker">Área de socios</span><h1>Bienvenido.</h1>
<p class="lede">Aquí estarán los informes financieros y análisis exclusivos. El primer informe semanal de Puente de Mando se publica el sábado; te avisaremos en la edición del día.</p>
<div class="acciones"><a class="btn linea" href="/socios/salir">Cerrar sesión</a></div></section>`)
    : `<section style="border:0;max-width:560px"><span class="kicker">Área de socios</span><h1>Ingresa con tu clave.</h1>
<p class="lede">Informes financieros, análisis de mercado y contenidos exclusivos. La clave la entrega la Cofradía.</p>
<form class="clave" method="post" action="/socios"><label for="c" style="position:absolute;left:-9999px">Clave de socio</label><input id="c" name="clave" type="password" autocomplete="current-password" required placeholder="Clave de socio"><button type="submit">Entrar</button></form>
${error ? `<p class="aviso" role="alert" style="color:var(--rojo)">${esc(error)}</p>` : ""}
<h2 style="font-size:20px;margin-top:30px">¿Te inscribiste como socio fundador o ganaste un plan?</h2>
<p class="sub">Escribe el email de tu plan y te mandamos un enlace para entrar. Vale 30 minutos.</p>
<form class="clave" method="post" action="/socios/correo"><label for="se" style="position:absolute;left:-9999px">Email de tu plan</label><input id="se" name="email" type="email" autocomplete="email" required maxlength="120" placeholder="Email de tu plan"><input name="pagina_web" type="text" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px"><button type="submit">Enviarme el enlace</button></form>
${listo ? `<p class="aviso" role="status" style="color:var(--verde)">${esc(listo)}</p>` : ""}</section>`;
  return html(marco({ titulo: "Socios · Cofrade News", descripcion: "Área de socios de Cofrade News.", cuerpo, canonica: "/socios" }), error ? 401 : 200,
    { "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex" });
}


// 14-11-2026 (Germán: «verificar que todo funcione»): «En vivo» decía «Actualizado a las 03:40» a las 11:39. GitHub corre los
// horarios programados cuando puede: el «Pulso del día», programado 9 veces al día, corrió 2 o 3. La cuenta gratuita de Cloudflare
// ya usa sus 5 relojes (Cron Triggers) en otros proyectos, así que el reloj es la visita: si alguien abre la portada y el Pulso tiene
// más de 2 horas y 10 minutos, el sitio le pide a GitHub que lo corra. Un candado en D1 (tabla config) deja pasar un pedido por hora
// en todo el mundo. Necesita la clave GITHUB_DISPATCH (token de GitHub solo para «Actions» de cofrade-datos, creado por Germán);
// sin ella no hace nada y la portada sigue igual. Si algún día este Worker tiene un reloj propio, scheduled() hace lo mismo.
// Auditoría del 14-11: de noche no se pide (el Pulso programado va de 07 a 23 h; así los robots nocturnos no gastan corridas) y el
// resultado de cada pedido queda en config ('pulso_resultado') y se ve en /panel: una llave vencida (401) ya no pasa en silencio.
const PULSO_VIEJO_MIN = 130, PULSO_CANDADO_MIN = 60;
const _FMT_HORA_CL = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Santiago", hour: "2-digit", hourCycle: "h23" });
function pulsoEnHorario(env, ms) {
  const [a, b] = String(env.PULSO_HORAS || "7-23").split("-").map(Number);
  const h = Number(_FMT_HORA_CL.format(new Date(ms)));
  return !(Number.isFinite(a) && Number.isFinite(b) && Number.isFinite(h)) || (h >= a && h <= b);
}
const RELOJ_ALERTAS = "*/5 * * * *";   // regla 330: el único reloj del Worker (ver scheduled)
async function pedirPulso(env) { return pedirFlujo(env, "pulso.yml"); }
// 15-12-2026 (regla 369): un «500» suelto de GitHub dejaba la bandera «Reloj: alertas al celular» en amarillo 24 horas aunque el
// siguiente pedido (5 minutos después) saliera bien. Ahora, ante un error 5xx o una caída de red, se reintenta una vez tras 2 segundos
// y solo se anota la bandera si el segundo intento también falla.
async function pedirFlujo(env, archivo) {
  if (!env.GITHUB_DISPATCH) return "sin clave";
  const pedir = async () => {
    const r = await fetch(`https://api.github.com/repos/germanperey/cofrade-datos/actions/workflows/${archivo}/dispatches`, {
      method: "POST", body: JSON.stringify({ ref: "main" }),
      headers: { Authorization: `Bearer ${env.GITHUB_DISPATCH}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "cofrade-news-web", "Content-Type": "application/json" } });
    return String(r.status);
  };
  let res;
  try { res = await pedir(); } catch { res = "red"; }
  if (res === "red" || res.startsWith("5")) {
    await new Promise((ok) => setTimeout(ok, 2000));
    res = await pedir();
  }
  return res;
}
async function revivirPulso(env, p) {
  try {
    if (!env.GITHUB_DISPATCH || !env.DB) return "sin clave";
    const t = Date.parse(p && p.generado);
    if (!Number.isFinite(t)) return "sin fecha";
    const ahora = Date.now();
    if (ahora - t < PULSO_VIEJO_MIN * 60000) return "al día";
    if (!pulsoEnHorario(env, ahora)) return "de noche";
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('pulso_pedido', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), ahora - PULSO_CANDADO_MIN * 60000).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya pedido";
    let res;
    try { res = await pedirPulso(env); } catch { res = "sin conexión"; }
    await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('pulso_resultado', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor")
      .bind(JSON.stringify({ estado: res, hora: new Date(ahora).toISOString() })).run();
    return res;
  } catch { return "error"; }
}

// 15-11-2026 (Germán: «un auditor que todos los días revise al menos cada 6 horas ... y lo repare automáticamente»; a las 07:21 lo
// ajustó: «que el "auditor" revise, audite, repare y mejore todo cada 3 horas»): el «Vigía del sitio» de GitHub está programado cada
// 3 horas, pero GitHub corre sus horarios cuando puede. Igual que con el Pulso, la visita es el reloj de respaldo: cada vez que el vigía
// pasa por la portada deja su hora en el candado de D1 (marcarVigia) y la visita de un lector solo se lo pide a GitHub si lleva 3 h 30 min
// sin pasar (la media hora absorbe el atraso habitual de GitHub, así no se piden dos revisiones seguidas; un pedido como máximo por vez).
const VIGIA_CADA_MIN = 210;
async function marcarVigia(env) {
  try {
    // auditoría del 15-11: el User-Agent del vigía se puede imitar; como máximo una escritura cada 10 minutos, así no gasta la cuota de D1
    const ahora = Date.now();
    if (env.DB) await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('vigia_pedido', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), ahora - 10 * 60000).run();
  } catch { /* sin base de datos: el respaldo sigue como estaba */ }
}
// 14-12-2026 (regla 330 b): la cuenta gratis de Cloudflare permite 5 relojes y ya están ocupados (Caddie Golf, finanzas y vigía).
// Mientras se libera uno, cada visita al sitio sirve de reloj: como máximo una vez cada 5 minutos pide «Alertas al celular» a GitHub
// (un INSERT condicional en D1 que solo escribe si pasaron 5 minutos; cada copia del Worker consulta D1 como mucho una vez por minuto).
let _relojAlertasMem = 0;
async function relojAlertasVisita(env) {
  try {
    const ahora = Date.now();
    if (!env.GITHUB_DISPATCH || !env.DB || ahora - _relojAlertasMem < 60000) return "espera";
    _relojAlertasMem = ahora;
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('alertas_pedido', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), ahora - 5 * 60000).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya pedido";
    const res = await pedirFlujo(env, "alertas.yml");
    if (res !== "204") await banderaMarcar(env, "Reloj: alertas al celular", "GitHub respondió " + res);
    return res;
  } catch (e) { return "error"; }
}
async function revivirVigia(env) {
  try {
    if (!env.GITHUB_DISPATCH || !env.DB) return "sin clave";
    const ahora = Date.now();
    const r = await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('vigia_pedido', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor WHERE CAST(config.valor AS INTEGER) < ?2")
      .bind(String(ahora), ahora - VIGIA_CADA_MIN * 60000).run();
    if (!r || !r.meta || r.meta.changes !== 1) return "ya pedido";
    let res;
    try { res = await pedirFlujo(env, "vigia.yml"); } catch { res = "sin conexión"; }
    await env.DB.prepare("INSERT INTO config (clave, valor) VALUES ('vigia_resultado', ?1) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor")
      .bind(JSON.stringify({ estado: res, hora: new Date(ahora).toISOString() })).run();
    return res;
  } catch { return "error"; }
}

// 14-12-2026 (regla 336, Germán: «no pongas que son las noticias de una fecha a otra, sino que es la fecha del día... noticias al 14 de
// diciembre 7:00 AM... como lo hacen todos los medios informativos», y que el texto quede en 2 líneas con aire antes de los botones):
// la línea bajo la fecha de la edición dice «Noticias al lunes 14 dic 07:00 am» en vez del período «viernes 11 dic 07:00 a lunes 14 dic
// 06:03». Va en los 5 idiomas (cada uno en su span, como el lema de la franja) y sirve para todas las ediciones, también las antiguas.
const LEMA_ED_DIAS = { es: ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"], en: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
  pt: ["dom.", "seg.", "ter.", "qua.", "qui.", "sex.", "sáb."], fr: ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"],
  de: ["So.", "Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa."] };
const LEMA_ED_MESES = { es: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"], en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  pt: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"], fr: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
  de: ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."] };
// 14-12-2026 20:58 (regla 353, Germán, con su diseño de la cabecera: «reemplazando una frase que estaba repetida, eliminado líneas
// horizontales innecesarias, y alineando los iconos del header con la frase secundaria»): bajo la fecha ya no va «Edición de Santiago de
// Chile · Noticias al lunes 14 dic…» (repetía la fecha): va el lema de Cofrade News, en los 5 idiomas. La franja del lema que iba bajo la
// cabecera, con su doble línea, desaparece de la vista (queda oculta en la página: la voz la lee con «Bienvenido a…»), y los botones
// quedan alineados con el lema. Sirve para todas las ediciones, también las antiguas.
const LEMA_CAB = { es: "Chile, país de paisajes y oportunidades para disfrutar e invertir", en: "Chile, a land of landscapes and opportunities to enjoy and invest in",
  pt: "Chile, país de paisagens e oportunidades para aproveitar e investir", fr: "Chili, terre de paysages et d’opportunités où profiter et investir",
  de: "Chile, ein Land voller Landschaften und Chancen zum Genießen und Investieren" };
function lemaEdicion(fecha) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(fecha || ""));
  if (!m) return "";
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12)), dw = d.getUTCDay(), dia = +m[3], mes = +m[2] - 1;
  const t = {
    es: `Edición de Santiago de Chile · Noticias al ${LEMA_ED_DIAS.es[dw]} ${dia} ${LEMA_ED_MESES.es[mes]} 07:00 am`,
    en: `Santiago, Chile edition · News as of ${LEMA_ED_DIAS.en[dw]}, ${LEMA_ED_MESES.en[mes]} ${dia}, 7:00 a.m.`,
    pt: `Edição de Santiago do Chile · Notícias até ${LEMA_ED_DIAS.pt[dw]} ${dia} ${LEMA_ED_MESES.pt[mes]}, 07:00`,
    fr: `Édition de Santiago du Chili · Actualités au ${LEMA_ED_DIAS.fr[dw]} ${dia} ${LEMA_ED_MESES.fr[mes]}, 7 h 00`,
    de: `Ausgabe Santiago de Chile · Nachrichten bis ${LEMA_ED_DIAS.de[dw]}, ${dia}. ${LEMA_ED_MESES.de[mes]}, 7:00 Uhr`,
  };
  const L = { es: "", en: ' lang="en"', pt: ' lang="pt-BR"', fr: ' lang="fr"', de: ' lang="de"' };
  return Object.keys(t).map((k) => `<span class="lema-ed-${k}" data-no-tr${L[k]}>${t[k]}</span>`).join("");
}
function lemaCabecera(fecha) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(fecha || ""))) return "";
  const L = { es: "", en: ' lang="en"', pt: ' lang="pt-BR"', fr: ' lang="fr"', de: ' lang="de"' };
  return Object.keys(LEMA_CAB).map((k) => `<span class="lema-ed-${k}" data-no-tr${L[k]}>${LEMA_CAB[k]}</span>`).join("");
}
const LEMA_ED_CSS = `<style id="cnLemaEd">header.cabecera .titulos p.lema{margin-bottom:16px;text-wrap:balance}`
  + `header.cabecera .titulos p.lema [class^="lema-ed-"]{display:none}header.cabecera .titulos p.lema .lema-ed-es{display:inline}`
  + ["en", "pt", "fr", "de"].map((k) => `html[lang|=${k}] header.cabecera .titulos p.lema .lema-ed-es{display:none}html[lang|=${k}] header.cabecera .titulos p.lema .lema-ed-${k}{display:inline}`).join("")
  + `@media (max-width:600px){header.cabecera .titulos p.lema{margin-bottom:20px}}</style>`;
// regla 353: DEMO con ?v=cabecera (lema bajo la fecha, sin la franja ni la doble línea, botones alineados y la línea dorada que se desvanece)
// regla 356 (15-12-2026): si un croquis animado no carga, el navegador lo vuelve a pedir una vez a los 1,5 s; si vuelve a fallar, muestra el
// dibujo quieto de la misma sección; y si tampoco, esconde el recuadro. Nunca queda a la vista una imagen rota con su texto alternativo.
const CROQUIS_REPARA = `<script>document.addEventListener('error',function(e){var i=e.target;if(!i||i.tagName!=='IMG'||!i.closest||!i.closest('.cn-croquis'))return;`
  + `var n=+(i.dataset.cnR||0);i.dataset.cnR=n+1;var s=i.getAttribute('src')||'';`
  + `if(n===0){setTimeout(function(){i.src=s+(s.indexOf('?')<0?'?':'&')+'r='+Date.now()},1500)}`
  + `else if(n===1&&/\.gif/.test(s)){var p=i.parentNode;if(p&&p.tagName==='PICTURE')[].forEach.call(p.querySelectorAll('source'),function(x){x.remove()});i.src=s.replace(/(-noche)?\.gif.*$/,function(m,nn){return '-quieto'+(nn?'-noche':'')+'.png?v=3'})}`
  + `else{var f=i.closest('.cn-croquis')||i;f.style.display='none'}},true)</script>`;
// regla 357 (15-12-2026, Germán 04:32: «Cada vez que clickeo el icono del "Indice" éste se abre, pero además me muestra el teclado del
// celular.... El teclado no debe mostrarse, salvo si selecciono la "barra de búsqueda"»): en pantallas táctiles, las cajas de búsqueda del
// Índice (#cnQ y #cnP) solo toman el foco si la persona tocó esa misma caja (o su botón de borrar). Abrir el Índice o cambiar de modo ya no
// abre el teclado. En el computador no cambia nada (Ctrl+K sigue llevando directo a la búsqueda).
const TECLADO_INDICE = `<script>(function(){var t=0,o=null,f=HTMLElement.prototype.focus;`
  + `document.addEventListener('pointerdown',function(e){t=Date.now();o=e.target},true);`
  + `HTMLElement.prototype.focus=function(){if((this.id==='cnQ'||this.id==='cnP')&&window.matchMedia&&matchMedia('(pointer:coarse)').matches){`
  + `var c=this.closest('.cn-buscar,.cn-pf')||this.parentNode;if(!(o&&c&&c.contains(o)&&Date.now()-t<1500))return}return f.apply(this,arguments)}})()</script>`;
// regla 358 (15-12-2026, Germán 05:00: «El icono del "indicador financiero" que haya seleccionado tendrá el mismo color de fondo (beige
// transparente) que tiene el área bajo la curva del gráfico»): la tarjeta elegida en «Indicadores y monedas» se tiñe con el mismo dorado
// translúcido del área bajo la curva (oro #D9AE52 al 16 %), también en modo noche.
const MONEDA_SEL_CSS = `<style id="cnMonedaSel">#monedas .moneda[aria-pressed="true"]{background:rgba(217,174,82,.16)!important;border-color:#D9AE52!important;color:inherit!important}`
  + `#monedas .moneda[aria-pressed="true"] .mn,#monedas .moneda[aria-pressed="true"] .mv{color:inherit!important}`
  // regla 360 (15-12-2026, Germán 05:05): en «Gobierno por gobierno» el apellido de cada Presidente va en negrita y un poco más grande
  + `.gob-tira .gob-btn .mn{font-weight:800!important;font-size:14.5px!important;line-height:1.25;color:var(--tinta,#0B1F3A)!important;letter-spacing:.1px}`
  + `:root[data-theme=dark] .gob-tira .gob-btn .mn{color:#EEF1F6!important}`
  // regla 362 (15-12-2026, Germán 05:18): el Presidente elegido brilla con un halo dorado que respira despacio (elegante, sin saltos)
  + `.gob-tira .gob-btn[aria-pressed="true"]{position:relative;border-color:#D9AE52!important;animation:cnGobHalo 3.2s ease-in-out infinite}`
  + `@keyframes cnGobHalo{0%,100%{box-shadow:0 0 0 1px rgba(217,174,82,.85),0 0 14px 3px rgba(217,174,82,.40),0 6px 16px rgba(11,31,58,.10)}50%{box-shadow:0 0 0 1px rgba(217,174,82,1),0 0 28px 8px rgba(217,174,82,.62),0 6px 16px rgba(11,31,58,.10)}}`
  + `@media (prefers-reduced-motion:reduce){.gob-tira .gob-btn[aria-pressed="true"]{animation:none;box-shadow:0 0 0 1px #D9AE52,0 0 16px 3px rgba(217,174,82,.45)}}`
  // regla 361 (15-12-2026, Germán 05:11): «Naves del día por tipo» más grande, con aire antes de la tabla y el subrayado dorado de los títulos
  + `h4.nv-tit{font-size:21px!important;line-height:1.2;margin:30px 0 18px!important;padding-bottom:9px;position:relative}`
  + `h4.nv-tit::after{content:"";position:absolute;left:0;bottom:0;width:64px;height:3px;border-radius:2px;background:#D9AE52}</style>`;
const CAB353 = (req) => /[?&]v=cabecera\b/.test(req.url) || true;   // 14-12-2026 21:23: Germán, «publicar»
const LEMA_CAB_CSS = `<style id="cnCab353">`
  + `.hoja .franja.lema{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important;clip:rect(0 0 0 0);white-space:nowrap;border:0!important;padding:0!important;margin:0!important}`   // regla 353
  + `header.cabecera .titulos p.lema{font-style:italic}`
  + `@media (min-width:700px){header.cabecera .acciones{flex-wrap:nowrap!important;white-space:nowrap}}`
  + `header.cabecera.cn-cab-abajo{grid-template-columns:minmax(0,1fr)!important}header.cabecera.cn-cab-abajo .acciones{justify-self:start;justify-content:flex-start}`   // si no caben al lado del título, la fila completa baja, siempre en una línea   // Germán 21:16: los íconos siempre juntos en una línea, en cualquier pantalla
  + `header.cabecera{border-bottom:0!important;position:relative;margin-bottom:30px!important}`
  + `header.cabecera::after{content:"";position:absolute;left:var(--cn-l,4%);width:var(--cn-w,92%);bottom:-16px;height:3px;pointer-events:none;background:linear-gradient(90deg,rgba(201,161,74,0),rgba(201,161,74,.55) 22%,#C9A14A 50%,rgba(201,161,74,.55) 78%,rgba(201,161,74,0));clip-path:polygon(0 50%,50% 0,100% 50%,50% 100%)}`   // Germán 21:05: línea dorada más gruesa al centro, que adelgaza y se desvanece hacia los extremos
  + `section.tres{border-left:0!important;position:relative}section.tres::before{content:"";position:absolute;left:0;top:4%;height:92%;width:4px;pointer-events:none;background:linear-gradient(180deg,rgba(201,161,74,0),rgba(201,161,74,.55) 22%,#C9A14A 50%,rgba(201,161,74,.55) 78%,rgba(201,161,74,0));clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%)}`   // Germán 16-12-2026 16:15: la línea vertical de «Lo que mueve la aguja hoy» con el mismo degradé de la línea del header
  + `</style><script>(function(){function ajTit(h){var t1=h.querySelector('h1'),fe=h.querySelector('.titulos .fecha-rep'),le=h.querySelector('.titulos p.lema');if(!t1)return;[fe,le].forEach(function(e){if(e){e.style.maxWidth='';e.style.fontSize=''}});var r=document.createRange();r.selectNodeContents(t1);var w=Math.floor(r.getBoundingClientRect().width);if(w<120)return;if(le){le.style.maxWidth=w+'px';var lh=parseFloat(getComputedStyle(le).lineHeight)||parseFloat(getComputedStyle(le).fontSize)*1.45,fl=parseFloat(getComputedStyle(le).fontSize),j=0;while(j++<30&&fl>11&&le.getBoundingClientRect().height>lh*2+3){fl-=.5;le.style.fontSize=fl+'px';lh=parseFloat(getComputedStyle(le).lineHeight)||fl*1.45}}if(fe){fe.style.maxWidth=w+'px';var tx=fe.querySelector('time')||fe,fs=parseFloat(getComputedStyle(fe).fontSize),k=0;fe.style.whiteSpace='nowrap';while(k++<40&&fs>11){var q=document.createRange();q.selectNodeContents(tx);if(q.getBoundingClientRect().width<=w)break;fs-=.5;fe.style.fontSize=fs+'px'}}}function f(){var h=document.querySelector('header.cabecera'),l=h&&h.querySelector('.titulos p.lema'),a=h&&h.querySelector('.acciones');if(!l||!a)return;a.style.transform='';h.classList.remove('cn-cab-abajo');if(innerWidth>699&&a.getBoundingClientRect().right>h.getBoundingClientRect().right+1)h.classList.add('cn-cab-abajo');var t=h.querySelector('.titulos');ajTit(h);if(t){var H=h.getBoundingClientRect(),T=t.getBoundingClientRect(),c=T.left+T.width/2-H.left,m=Math.min(c,H.width-c)*0.96;if(m>60){h.style.setProperty('--cn-l',Math.round(c-m)+'px');h.style.setProperty('--cn-w',Math.round(2*m)+'px')}}`
  + `var L=l.getBoundingClientRect(),A=a.getBoundingClientRect();if(t&&A.top>=L.bottom-4){var T2=t.getBoundingClientRect(),H2=h.getBoundingClientRect(),cs=[].filter.call(a.children,function(x){return x.getBoundingClientRect().width>0});if(cs.length){var mn=Math.min.apply(0,cs.map(function(x){return x.getBoundingClientRect().left})),mx=Math.max.apply(0,cs.map(function(x){return x.getBoundingClientRect().right})),dx=T2.left+T2.width/2-(mn+mx)/2;dx=Math.max(H2.left+4-mn,Math.min(H2.right-4-mx,dx));if(Math.abs(dx)>2)a.style.transform='translateX('+Math.round(dx)+'px)'}return}if(!L.height||A.top>L.bottom+40||A.bottom<L.top-40)return;var d=Math.round(L.top+L.height/2-(A.top+A.height/2));if(Math.abs(d)<40)a.style.transform='translateY('+d+'px)'}`
  + `if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',f);else f();addEventListener('load',f);addEventListener('resize',f);setTimeout(f,500);setTimeout(f,1600);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(f);document.addEventListener('cofrade-idioma',function(){setTimeout(f,60)})})()</script><style>`
  + `</style>`;

// Regla 460 (20-12-2026, Germán: «algún medio de seguridad y de protección [...] que no nos puedan copiar»): cabeceras de seguridad en
// todas las respuestas, solo si la respuesta no las trae. HSTS de 1 año sin subdominios (el sitio ya es solo HTTPS); el panel y la cuenta
// no se dejan enmarcar por otros sitios (clickjacking).
const BLINDAJE = [["Strict-Transport-Security", "max-age=31536000"], ["X-Content-Type-Options", "nosniff"], ["Referrer-Policy", "strict-origin-when-cross-origin"]];
function blindar(req, r) {
  if (!r || r.status === 101 || r.webSocket) return r;
  let h;
  try { h = new Headers(r.headers); } catch (e) { return r; }
  let cambio = false;
  for (const [k, v] of BLINDAJE) if (!h.has(k)) { h.set(k, v); cambio = true; }
  try {
    if (/^\/(panel|cuenta|entrar)(\/|$)/.test(new URL(req.url).pathname) && !h.has("X-Frame-Options")) { h.set("X-Frame-Options", "SAMEORIGIN"); cambio = true; }
  } catch (e) {}
  if (!cambio) return r;
  return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
}

const MANEJADOR = {
  async scheduled(event, env, ctx) {
    // 14-12-2026 (regla 330, Germán: «arregla el reloj de alertas»): el reloj de GitHub prometía revisar los sismos cada 5 minutos, pero
    // corría 2 veces al día. Ahora el Worker tiene su propio reloj (cron «*/5 * * * *», gratis en Cloudflare) y cada 5 minutos solo le
    // pide a GitHub que corra «Alertas al celular» (revisa el Centro Sismológico Nacional y avisa al sitio). Nada más corre con este reloj.
    if (event && event.cron === RELOJ_ALERTAS) {
      ctx.waitUntil(pedirFlujo(env, "alertas.yml").then((r) => (r === "204" ? null : banderaMarcar(env, "Reloj: alertas al celular", "GitHub respondió " + r)))
        .catch((e) => banderaMarcar(env, "Reloj: alertas al celular", e && e.message)));
      ctx.waitUntil(relojGitHub(env).catch((e) => banderaMarcar(env, "Reloj: horarios de GitHub", e && e.message)));   // regla 413: reloj principal de todos los flujos
      ctx.waitUntil(avisoPrimerAuspicio(env).catch((e) => banderaMarcar(env, "Primer contrato de publicidad: resolver AeroDataBox", e && e.message)));   // regla 716
      return;
    }
    _hoyPrueba = String(env.CONCURSO_HOY_PRUEBA || ""); _horaPrueba = String(env.CONCURSO_HORA_PRUEBA || "");
    // 13-12-2026 (regla 273): cada tarea del reloj que falla deja su bandera para el Agente reparador
    ctx.waitUntil(pedirPulso(env).catch((e) => banderaMarcar(env, "Reloj: pulso del sitio", e && e.message)));
    ctx.waitUntil(pasoMenciones(env, { completa: true }).catch((e) => banderaMarcar(env, "Reloj: menciones en medios", e && e.message)));   // 20-11-2026: menciones en medios (modulos/difusion.js)
    ctx.waitUntil(vigilanteRevisar(env, "reloj"));
    if (env.KIT_API_KEY) ctx.waitUntil(kitSincronizar(env).catch((e) => banderaMarcar(env, "Reloj: sincronizar Kit", e && e.message)));   // 01-12-2026: códigos de referido a Kit (modulos/lectores.js)   // 30-11-2026 (opción C): vigilante fuera de GitHub (modulos/vigilante.js)
  },
  async fetch(req, env, ctx) { return blindar(req, await MANEJADOR.atender(req, env, ctx)); },
  async atender(req, env, ctx) {
    const u = new URL(req.url);
    _hoyPrueba = String(env.CONCURSO_HOY_PRUEBA || ""); _horaPrueba = String(env.CONCURSO_HORA_PRUEBA || "");   // solo existe en el arnés de pruebas
    if (u.hostname === "cofrad.es") return Response.redirect(`https://${DOMINIO}${u.pathname}${u.search}`, 301);
    const p = u.pathname.replace(/\/+$/, "") || "/";
    try {
      if (req.method === "GET") ctx.waitUntil(relojAlertasVisita(env));   // regla 330 b: la visita también es reloj de las alertas
      // 16-11-2026: el carrusel del pie (todas las páginas) muestra los avisos pagados: la primera página de cada copia del sitio los carga
      if (req.method === "GET" && !ANUNCIOS.t && p !== "/" && !p.startsWith("/ir/") && !/\.[a-z0-9]{2,5}$/i.test(p) && p !== "/manifest.webmanifest") await prepararAnuncios(env);
      // 16-11-2026: el ícono de Cofrade News (modulos/icono.js): ficha de instalación, lectura sin señal y aviso de instalación o apertura
      if (p === "/manifest.webmanifest") return new Response(MANIFEST, { headers: { "Content-Type": "application/manifest+json; charset=utf-8", "Cache-Control": "public, max-age=3600", ...SEGURIDAD } });
      if (p === "/sw.js") return new Response(SW_JS, { headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache", ...SEGURIDAD } });
      if (p === "/instalacion") return await registrarIcono(req, env);
      if (p === "/" && req.method === "GET") {
        if (!/CofradeNews-Vigia/.test(req.headers.get("User-Agent") || "")) ctx.waitUntil(contarVisita(req, env, "/"));
        if (u.searchParams.has("r")) ctx.waitUntil(contarReferido(req, env));   // 20-11-2026: visita que llega por un enlace compartido
        ctx.waitUntil(alertasRevisar(env, ctx, "visita"));   // 10-12-2026: reloj de respaldo de las alertas al celular (regla 181)
        return await portada(env, ctx, req);
      }
      if (p === "/setantos" || p === "/setantos/") return Response.redirect(`https://${u.host}/edicion#setantos`, 302);   // regla 643: enlace corto de «Enviar a mis papás o abuelos»
      if (p === "/edicion") {
        const l = await indice(ctx);
        return l.length ? Response.redirect(`https://${u.host}/edicion/${l[0]}${u.search}`, 302) : Response.redirect(`https://${u.host}/`, 302);
      }
      if (p === PDFLIB_RUTA) return await pdfLib(ctx);   // 10-12-2026: librería del PDF a la medida (regla 187)
      const rpdf = p.match(/^\/edicion\/(\d{4}-\d{2}-\d{2})\/resumen\.pdf$/);   // 30-11-2026 (Opción A): PDF resumen de la edición
      if (rpdf) return await pdfResumen(rpdf[1], ctx);
      const cgm = p.match(/^\/edicion\/(\d{4}-\d{2}-\d{2})\/cg\/(cgDet_\w{1,40})$/);   // regla 486: detalle del Congreso a pedido
      if (cgm) return await cgFragmentoRuta(cgm[1], cgm[2], ctx);
      const m = p.match(/^\/edicion\/(\d{4}-\d{2}-\d{2})$/);
      if (m) {
        // 13-11-2026 (Germán: «demora mucho en cargar»): una edición pasada ya no cambia, así que se guarda 1 día en el borde (la de hoy,
        // 10 minutos); en el navegador, ver la etiqueta más abajo (18-11). Los gráficos se dibujan cuando el lector llega a ellos (LENTO).
        const pasada = m[1] < fechaChile(), ttl = pasada ? 86400 : 120;   // regla 366: la de hoy se refresca cada 2 minutos (una corrección de la puerta se ve casi al tiro)
        // regla 651 (28-12-2026): la edición se pide PRIMERO y sola. Con el caché frío (a las 00:00 de Chile cambia la fecha y todas las llaves son
        // nuevas) las ~17 secciones extra gastaban casi las 50 subpeticiones del plan gratis y la edición misma fallaba con «Too many subrequests».
        const r = (await desdeGitHub(`completa/${m[1]}`, ttl, ctx, rutaEdicion(m[1], true), ttl)) || (pasada && (await desdeGitHub(`permanente/${m[1]}`, 86400, ctx, rutaPermanente(m[1]), 86400)))
          || (await desdeGitHub(`ediciones/Cofrade-News-${m[1]}.html`, ttl, ctx, null, ttl));
        if (!r) return html(marco({ titulo: "Edición no encontrada · Cofrade News", descripcion: "", cuerpo: `<section style="border:0"><h1>Esa edición no está.</h1><p class="lede">Vuelve a la <a href="/">portada</a> para ver las disponibles.</p></section>` }), 404);
        const pcP = proyeccionLeer(m[1], ctx);
        const sbP = senadoBancadasLeer(ctx);
        const evP = eventosLeer(m[1], ctx);
        const cmP = m[1] >= TCM_DESDE ? tcmLeer(ctx) : Promise.resolve(null);
        const stP = ST_ON ? stLeer(ctx) : Promise.resolve(null);   // regla 641: «¡Sé-tantos! Felices y Plenos», después de «Tendencias y Datos»
        const tdP = TDD_ON ? tddLeer(ctx) : Promise.resolve(null);   // 24-12-2026: «Tendencias y Datos», después de «Tu Comuna Hoy»   // 20-12-2026 (regla 434): «Tu comuna hoy»
        const esP = simpleLeer(m[1], ctx);   // 12-12-2026: ampolleta «Explicado en simple» (modulos/explicado_simple.js)
        const ncOn = NC_DEMO(req), ncP = ncOn ? noticiasDe(m[1], ctx).catch(() => []) : Promise.resolve([]);   // regla 399: enlace «Cofrade» (modulos/noticias_seo.js)
        const kxOn = KX_DEMO(req), kxP = kxOn ? kxLeer(m[1], ctx) : Promise.resolve(null);   // regla 383: «Detalles» de cada indicador (modulos/kpi_detalles.js)
        const glP = (GLOS_ON || u.searchParams.has("glosario")) ? glosLeer(ctx) : null;   // regla 618: notas explicativas
        const lmP = leerMasLeer(m[1], ctx);   // 11-12-2026 (regla 240): «+ Leer más» (modulos/leer_mas.js)
        const auP = preciosAuspicio(env).catch(() => AUSPICIO);   // regla 242: precio vigente del aviso en carrusel
        const ssP = senadoSalaDatos(env, ctx);   // 26-11-2026: decisiones de Sala del Senado desde tramitacion.senado.cl (modulos/senado_sala.js)   // 24-11-2026: «Ferias, eventos y concursos de emprendimiento» (modulos/eventos_empr.js)
        const rsP = resumenDe(m[1], ctx);   // 23-11-2026: ficha para compartir y datos de noticia (modulos/republica.js)   // 20-11-2026: bancadas del Senado (modulos/senado_bancadas.js), en paralelo   // 19-11-2026: la proyección a 4 años se pide en paralelo con la edición (no la atrasa)
        ctx.waitUntil(contarVisita(req, env, p));
        if (u.searchParams.has("r")) ctx.waitUntil(contarReferido(req, env));   // 20-11-2026: visita que llega por un enlace compartido
        if (u.searchParams.has("w")) ctx.waitUntil(contarRepublica(req, env, sitioDe("https://" + u.searchParams.get("w")), "clics"));   // 23-11-2026: clic desde el recuadro republicado
        ctx.waitUntil(revisarRenovaciones(env, ctx));
        ctx.waitUntil(cmRecordatorios(env, ctx));
        ctx.waitUntil(lectRecordar(env, ctx));   // regla 200
        ctx.waitUntil(lectInvitar(env, ctx));   // 20-12-2026 12:51: invitación a encuestas y Carta, 5 horas después de confirmar
        // 18-11-2026 (Germán, 03:53: «No logro visualizar los cambios»): el navegador guardaba la edición 1 hora (la de hoy, 10 minutos)
        // y un cambio del sitio tardaba en verse. Ahora la revisa en cada apertura con su etiqueta: edición + versión del sitio + librería
        // de gráficos. Si nada cambió responde «sin cambios» (304) sin volver a mandar la página, así que abre igual de rápido.
        // 19-11-2026: «Proyección de crecimiento… próximos 4 años» (modulos/proyeccion.js). Sus cifras cambian sin que cambie la edición, así
        // que su versión también va en la etiqueta (si no, quien ya abrió la edición seguiría viendo las cifras de antes).
        const pc = await pcP;
        const sb = await sbP;
        const rs = await rsP;
        const ev = await evP;
        const cmd = await cmP, cmOn = m[1] >= TCM_DESDE;
        const tdd = await tdP, tdOn = !!(cmOn && tdd && tddDelDia(tdd, fechaChile()).length);
        const std = await stP, stOn = !!(cmOn && std && stFichas(std, fechaChile()).length);   // regla 641
        const lm = await lmP;
        const esd = await esP;
        const pcar = precioCarrusel(await auP);
        const kxd = await kxP;
        const ss = await ssP, ssn = ssVersion(ss, m[1]);   // 30-11-2026: la etiqueta cambia si cambia el conteo oficial del Senado
        const etiqueta = `W/"${String(r.headers.get("X-Cn-Fuente") || r.headers.get("X-Cn-Guardado") || "0").replace(/[^\w.-]/g, "").slice(0, 80)}-${VERSION_SITIO}-${cmd ? "c" + cmd.ver : ""}-${conLibreria(req) ? 1 : 0}${pc ? "-p" + pc.ver : ""}${ev ? "-e" + ev.ver : ""}${lm ? "-m" + lm.ver : ""}${esd ? "-x" + esd.ver : ""}${pcar.uf ? "-u" + pcar.uf.replace(",", "_") : ""}${ssn ? "-s" + ssn : ""}${kxOn ? "-kx" + (kxd ? kxd.ver : "0") : ""}${ncOn ? "-nc" : ""}${stOn ? "-st" + String(std.actualizado || "").replace(/[^\d]/g, "") : ""}"`;
        // Cloudflare borra el ETag de las páginas que retoca (ofuscación de correos, reescritura https), así que la misma etiqueta viaja
        // también como fecha (Last-Modified): un día fijo de los 30 anteriores a la edición, elegido por la etiqueta. Se compara exacta.
        const ultima = new Date(Date.parse(m[1] + "T03:00:00Z") - (fnv1a(etiqueta) % 2592000) * 1000).toUTCString();
        if (etiquetaIgual(req.headers.get("If-None-Match"), etiqueta) || req.headers.get("If-Modified-Since") === ultima) {
          if (r.body) r.body.cancel().catch(() => {});
          return new Response(null, { status: 304, headers: { ETag: etiqueta, "Last-Modified": ultima, "Cache-Control": "no-cache", ...SEGURIDAD } });
        }
        const resp = new Response(r.body, { headers: { "Content-Type": "text/html; charset=utf-8", "Content-Disposition": "inline", "X-Robots-Tag": "noarchive",
          "Cache-Control": "no-cache", ETag: etiqueta, "Last-Modified": ultima, ...SEGURIDAD } });
        if (typeof HTMLRewriter === "undefined") return resp;
        const sbx = senadoBancadas(sb);
        const s60 = sesenta();   // 20-11-2026: fichas de «Hoy en 60 segundos» resumidas (modulos/sesenta.js)
        const cp = compacto();   // 18-11-2026: títulos de bloque más grandes y gráficos del Congreso en barra compacta (modulos/compacto.js)
        const pv = proyeccionCrecimiento(m[1], pc);   // 19-11-2026: proyección de crecimiento a 4 años, después de «Crecimiento de Chile» (modulos/proyeccion.js)
        const evx = eventosEmpr(m[1], ev);
        const enx = encuestasRew(m[1]);   // regla 448: encuestas de la semana antes del Congreso
        const lmx = leerMas(lm);
        const glx = glosario(glP ? await glP : null, !!glP);   // regla 618
        const esx = explicadoSimple(esd);
        const ncx = notasCofrade(await ncP, m[1], ncOn, !NC_ACTIVO);
        const kxr = kpiDetalles(kxd, kxOn);
        const ha = horoscopoAnual(m[1]);
        const hcx = horoscopoCompat(!!HORO_ANUAL[anioHoroscopo(m[1])]);   // 20-11-2026: compatibilidad con otra persona (modulos/horoscopo_compat.js)   // 18-11-2026: botones del horóscopo más grandes + horóscopo del año y chino, personalizado (modulos/horoscopo_anual.js)
        const trFijo = cmOn ? await tcmTraducciones(ctx, "en").then(() => TCM_TR.tr, () => null) : null;   // regla 616
        const tur = turismoRew(cmOn ? (n) => { const h = tcmSeccion(n, cmd, fechaChile()) + (tdOn ? tddSeccion(n + 1, tdd, fechaChile()) : "") + (stOn ? stSeccion(n + 1 + (tdOn ? 1 : 0), std, fechaChile()) : ""); return h + trFijoSemilla(h, trFijo); } : null, () => encuestasHtml(m[1], "turismo"));   // 05-12-2026: sección Turismo antes de Deportes; 20-12-2026: y luego «Tu comuna hoy»
        const lib = conLibreria(req);   // 15-11-2026: el navegador ya tiene la librería de gráficos (ver ECHARTS_ARCHIVO)
        // Regla 469 (21-12-2026, Germán: «tarda unos 2-3 segundos en que aparezca el índice, el botón de reproductor de sonido»): la voz y
        // el selector de idiomas iban al final del cuerpo y partían al terminar de leer TODA la página (11,6 MB; 14,8 s en un celular
        // de gama media simulado). Después de #cnMenu ya no hay contenido, solo scripts pesados (gráficos, traducciones, datos): ahí se
        // ponen y parten de inmediato (window.__cnContenido). Si una edición antigua no trae #cnMenu, van al final como antes.
        let temprano = false;
        const cgOn = cgDiferir(req), cgv = cgVaciar(), cgNada = { element() {} };   // regla 486: el detalle del Congreso llega a pedido
        const tarde = new URL(req.url).searchParams.get("temprano") === "no";   // ?temprano=no solo para medir (regla 469)
        return conSenadoSala(conBanners(new HTMLRewriter()), ss, m[1].slice(0, 7), m[1])
          .on("#cnMenu", { element(e) { if (temprano || tarde) return; temprano = true; e.after(INDICE_TEMPRANO + CONTENIDO_LISTO + IDIOMAS + VOZ, { html: true }); } })
          .on("body", { element(e) { e.onEndTag((t) => { if (!temprano) t.before(IDIOMAS + VOZ, { html: true }); }); } })   // 13-11-2026: la edición también lleva el escudo de la Cofradía como ícono; 25-11: banners de suscripción (modulos/banners.js)
          .on('link[rel~="icon"]', { element(e) { e.remove(); } })
          .on("body", { element(e) { e.prepend(NAV_HTML, { html: true }); e.append(glx + GLOW_DIA + SUBIR_HTML + PROTEGER + MEDIR + EVENTOS_JS + COMPARTIR_JS + NAV_JS + (lib ? "" : GUARDAR_LIBRERIA) + ICONO_JS + reproductorRadio() + PREGUNTALE_JS + ALERTAS_JS + RADIO_PODCAST_JS + RESUMEN_ED_JS, { html: true }); } })
          .on("header.cabecera .acciones", { element(e) { e.append(compartirHtml("edicion", `https://${DOMINIO}/edicion/${m[1]}`), { html: true }); } })   // 20-11-2026: botón Compartir
          .on("head", cp.cabeza).on("body", cp.cuerpo).on('.cg-panel[data-cam="s"]', sbx.panel).on('.cg-panel[data-cam="s"] .cga', sbx.cga).on('.cg-panel[data-cam="s"] > button.cg-tog', sbx.tog).on(".sesenta .chip60 .v60", s60.v).on(".sesenta .chip60 .v60 b", s60.b).on("body", s60.cuerpo)
          // 26-11-2026: aguja, secciones favoritas y compartir gráfico (modulos/edicion_extra.js)
          .on("head", { element(e) { e.append(INDG_CSS + PILARES_CSS + EXTRA_CSS + BUSCADOR_CSS + PDF_MEDIDA_JS + CAB_MOVIL_CSS + CIENCIA_ARCHIVO_CSS + (cgOn ? CG_DIFERIDO_CSS : ""), { html: true }); } }).on("div.cg-det", cgOn ? cgv.det : cgNada).on("div.cg-det > div.cg-det-in", cgOn ? cgv.inn : cgNada).on("section.tres", viajeRew(m[1])).on("section.tres h2", AGUJA_REW).on("section#astronomia > h2", tur.astro).on("section#astronomia", tur.tras).on("section#deportes", tur.antes).on("section#deportes > h2", turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))).on("section#horoscopo > h2", turismoRenum((cmOn ? 2 : 1) + (tdOn ? 1 : 0) + (stOn ? 1 : 0))).on("section#horoscopo", { element(e) { e.onEndTag((f) => { f.after(JUEGOS_SECCION, { html: true }); }); } }).on("div.franja.lema", LEMA_REW).on("section#indicadores p.fuente", FUENTES_IND).on("section#feriados", FUENTES_FER).on("body", { element(e) { e.append(INDG_JS + PILARES_JS + FX_JS + MERC_JS + MERCG_JS + INDICE_CERO + VUELOS_VIVO_JS + EXTRA_JS + BUSCADOR_JS + CIENCIA_ARCHIVO_JS + (cgOn ? CG_DIFERIDO_JS : ""), { html: true }); } })
          // regla 327: el ajuste de la cabecera y la franja de marejadas corren apenas el navegador lee esa parte, no al final de la página
          .on("header.cabecera .titulos p.lema", { element(e) { const t = CAB353(req) ? lemaCabecera(m[1]) : lemaEdicion(m[1]); if (t) e.setInnerContent(t, { html: true }); } }).on("head", { element(e) { e.append(LEMA_ED_CSS + (CAB353(req) ? LEMA_CAB_CSS : "") + CROQUIS_REPARA + TECLADO_INDICE + MONEDA_SEL_CSS, { html: true }); } })   // regla 336
          .on("header.cabecera", { element(e) { e.after(CAB_MOVIL_JS, { html: true }); } }).on("section#mar", { element(e) { e.after(MAREJADA_TEMPRANO, { html: true }); } }).on("#cgw .kpis", cp.kpis).on("#cgw .kpi .kn", cp.kn).on("#cgw .kpi .kv", cp.kv).on("#cgw div.dos", cp.dos)
          .on("head", ha.cabeza).on(".horo .vista-horo", ha.vista).on(".horo .signos", ha.signos).on("body", ha.cuerpo)
          .on("head", ncx.cabeza).on("body", ncx.cuerpo)
          .on("head", hcx.cabeza).on(".horo .vista-horo", hcx.vista).on(".horo .signos", hcx.signos).on("body", hcx.cuerpo)
          .on("head", pv.cabeza).on("#crecw", pv.crec).on("#pjw", pv.pj).on("body", pv.cuerpo)
          .on(".pub-precio", pcar.precio).on(".pub-precio .pp-c", pcar.cifra)   // regla 242
          .on("section.sec", kxr.seccion).on("section.sec .kpi", kxr.kpi).on("head", kxr.cabeza).on("body", kxr.cuerpo)   // regla 383: «Detalles» de cada indicador
          .on("head", esx.cabeza).on("body", esx.cuerpo)   // 12-12-2026: ampolleta «Explicado en simple»
          .on("head", lmx.cabeza).on("section.sec", lmx.seccion).on("section#economia h3", lmx.h3).on("section#politica h3", lmx.h3).on("section#economia ul.notas", lmx.lista).on("section#politica ul.notas", lmx.lista).on("section#emprendimiento ul.notas", lmx.lista).on("section#tecnologia ul.notas", lmx.lista)   // regla 240
          .on("head", enx.cabeza).on("#cgw", enx.antes).on("section#politica", enx.politica).on("body", enx.cuerpo)   // reglas 448 y 449
          .on("head", evx.cabeza).on("#fondos", evx.fondos).on("section#emprendimiento", evx.seccion).on("body", evx.cuerpo)   // 24-11-2026: ferias, eventos y concursos
          .on("footer.pie", favx)   // regla 565: «Agregar a favoritos de Google», sobre el pie de la edición
          .on('script[data-cn="boot"]', { element(e) { e.after(IDIOMA_RAPIDO, { html: true }); } })
          .on('meta[name="description"]', { element(e) { e.remove(); } }).on('link[rel="canonical"]', { element(e) { e.remove(); } }).on("head", { element(e) { e.append(fichaEdicion(m[1], rs), { html: true }); } }).on("head > title", { element(e) { e.setInnerContent(tituloSeo(m[1], rs)); } })   // 23-11-2026: ficha para compartir   // 21-11-2026: EN/ES más rápido (modulos/idioma_rapido.js)
          .on("script", scriptsEdicion(lib, new URL(req.url).searchParams.get("dib") === "ya"))
          .on("head", { element(e) { e.prepend(LENTO + NAVEGAR + BANNERS_HEAD + IDIOMA_RESTO, { html: true }); e.append('<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon-64.png" type="image/png" sizes="64x64">' + ICONO_HEAD + SITIO_CSS + BANNERS_CSS + COMPARTIR_ESTILO, { html: true }); } })   // 16-11-2026: ícono y ficha de instalación
          .transform(resp);
      }
      if (p === "/api/gasto-pilares") {   // 20-11-2026: desglose de Familia y Conectividad (modulos/pilares_desglose.js)
        const d = await apiGastoPilares(ctx).catch(() => ({ error: "fuente" }));
        return new Response(JSON.stringify(d), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": d.error ? "no-store" : "public, max-age=3600", ...SEGURIDAD } });
      }
      // 20-11-2026: datos del gráfico emergente de cada indicador de la sección 9 (modulos/indicador_graf.js)
      const ind = p.match(/^\/api\/indicador\/([a-z0-9]{2,12})$/);
      if (ind) {
        const d = await apiIndicador(ind[1], await historia(ctx)).catch(() => ({ error: "fuente" }));
        return new Response(JSON.stringify(d), { status: d.error === "indicador desconocido" ? 404 : 200, headers: { "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": d.error ? "no-store" : "public, max-age=900", ...SEGURIDAD } });
      }
      if (p === "/mercados") { ctx.waitUntil(contarVisita(req, env, "/mercados")); return paginaMercados(); }
      if (p === "/oido" && req.method === "POST") return await oidoNube(req, env).catch(() => jsonR({ t: "", e: "error" }, 500));   // 19-11-2026: oído en la nube
      if (p.startsWith("/oido-local/")) return await oidoLocalArchivo(req, p).catch(() => new Response("error", { status: 502, headers: SEGURIDAD }));   // regla 339: Plan C
      if (p === "/salud") return await salud(env, ctx);   // 15-11-2026: para el vigía de GitHub y el auditor de Claude (cada 3 h)
      // 13-11-2026 · Buzón de sugerencias, medición de lectura y Panel de Control
      // 20-11-2026 · difusión: botón Compartir, concurso «Comparte Cofrade News» y menciones en medios (modulos/difusion.js)
      if (p === "/compartir" && req.method === "POST") return await recibirCompartido(req, env);
      if (p === "/concurso" && req.method === "POST") return await recibirConcurso(req, env, ctx).catch(() => jsonR({ ok: false, error: "No pudimos guardar tu participación. Intenta de nuevo en unos minutos.", error_en: "We could not save your entry. Please try again in a few minutes." }, 503));
      if (p === "/concurso") return Response.redirect(`https://${u.host}/#concurso`, 302);
      if (p === "/concurso/verificar") return await verificarConcurso(req, u, env);
      if (p === "/bases-concurso") return await paginaBases(env);
      // 20-11-2026 · podcast diario (modulos/podcast.js)
      if (p === "/podcast") { ctx.waitUntil(contarVisita(req, env, "/podcast")); return await paginaPodcast(env); }
      // 11-12-2026 (regla 236): licencia del guion de cada episodio de Radio Cofradía, 1 UF con Mercado Pago (modulos/licencias.js)
      if (p === "/podcast/licencia/precio") return await licPrecioR(ctx);
      if (p === "/podcast/licencia" && req.method === "POST") return await licCrear(req, env, ctx).catch(() => jsonR({ ok: false, error: "No se pudo iniciar el pago." }, 500));
      const licm = p.match(/^\/podcast\/licencia\/(GL-[a-f0-9]{16})(\/guion\.pdf)?$/);
      if (licm) return licm[2] ? await licPdf(req, env, licm[1]) : await licPagina(req, u, env, licm[1]);
      const podf = p.match(/^\/podcast\/fuente\/(\d{4}-\d{2}-\d{2})(\.txt)?$/);
      if (podf) return await fuentePodcast(podf[1], !!podf[2], ctx);
      if (p === "/panel/podcast" && req.method === "POST") return await accionPodcast(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?pod=error#podcast" } }));
      if (p === "/panel/menciones" && req.method === "POST") return await accionMenciones(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?men=error#difusion" } }));
      if (p === "/panel/cartas" && req.method === "POST") return await accionCartas(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?ct=error:no-existe#cartas" } }));   // regla 449
      if (p === "/panel/concurso" && req.method === "POST") return await accionConcurso(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?cc=error#concurso" } }));
      const capc = p.match(/^\/panel\/concurso\/captura\/(\d{1,9})$/);
      if (capc) return await capturaConcurso(req, env, Number(capc[1]));
      if (p === "/panel/concurso/vista.json") return await concursoJson(req, env, u, "vista");
      if (p === "/panel/concurso/sorteo.json") return await concursoJson(req, env, u, "sorteo");
      if (p === "/panel/cupon") return await concursoJson(req, env, u, "cupon");
      if (p === "/buzon" && req.method === "POST") return await recibirBuzon(req, env, ctx).catch(() => jsonR({ ok: false, error: "No pudimos guardar tu sugerencia en este momento. Intenta de nuevo en unos minutos." }, 503));
      if (p === "/buzon/verificar") return await verificarBuzon(req, u, env);
      if (p === "/buzon") return Response.redirect(`https://${u.host}/#buzon`, 302);   // enlace corto para compartir: abre el Buzón
      if (p === "/m" && req.method === "POST") return await recibirLectura(req, env, ctx);
      if (p === "/e" && req.method === "POST") return await recibirEventos(req, env);
      if (p === "/busqueda/sin" && req.method === "POST") return await recibirBusquedaSin(req, env);   // 10-12-2026: radar del Panel (regla 188)
      const aud = p.match(/^\/audio\/generar\/(\d{4}-\d{2}-\d{2})\/(\d{1,2})$/);   // 27-11-2026: resumen en audio (modulos/audio_dia.js)
      if (aud) return await audioGenerar(aud[1], Number(aud[2]), u, env).catch((e) => new Response(JSON.stringify({ ok: false, error: String(e && e.message || e).slice(0, 200) }), { status: 500, headers: { "Content-Type": "application/json" } }));
      const irm = p.match(/^\/(ir|escuchar)\/(\d{4}-\d{2}-\d{2})$/);   // 01-12-2026: correo de las 7:00 medido (modulos/correo_medido.js)
      if (irm) return irm[1] === "ir" ? await irAlDiario(req, env, ctx, irm[2]) : await paginaEscuchar(req, env, ctx, irm[2]);
      // 12-12-2026 (regla 247): demo de voces candidatas para Paloma, para que Germán elija de oído (release «radio-demo»)
      const rdem = p.match(/^\/radio-cofradia\/demo(?:\/(paloma-[A-Za-z]{2}-[A-Za-z]{2}-[A-Za-z]{3,40}Neural\.mp3))?$/);
      if (rdem) return rdem[1] ? await radioCofradiaArchivo(req, rdem[1], "radio-demo") : demoVocesPaloma();
      // Regla 667 (28-12-2026, Germán: «súbelo a un link propio, para evitar entregarles el archivo»): piloto de guía diaria para hoteles
      // del Golfo (marca ficticia), en EN, FR y AR. Página en sitio/demo/, audios del release «radio-demo», sin índice en buscadores.
      const bdx = p.match(/^\/demo\/briefing-dubai(?:\/(en|fr|ar)\.mp3)?\/?$/);
      if (bdx) {
        if (bdx[1]) return await radioCofradiaArchivo(req, `guia-${bdx[1]}.mp3`, "radio-demo");
        const r = await desdeGitHub("sitio/demo/briefing-dubai.html", 600, ctx);
        if (!r) return new Response("", { status: 404 });
        return new Response(r.body, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300", "X-Robots-Tag": "noindex, nofollow", ...SEGURIDAD } });
      }
      const rcof = p.match(/^\/radio-cofradia\/([a-z]{2,12}\.mp3|indice\.json)$/);   // 11-12-2026: Radio Cofradía, podcast del Índice (regla 221)
      if (rcof) return await radioCofradiaArchivo(req, rcof[1]);
      { const pr = p.match(/^\/podcast\/rss-(es|en)\.xml$/); if (pr) return await podcastRss(pr[1], DOMINIO); }
      if (p === "/whatsapp-hoy") return html(await paginaWhatsappHoy(ctx), 200, { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" });   // regla 401   // regla 400: Spotify y Apple Podcasts
      const rcep = p.match(/^\/radio-cofradia\/(?:historial\.json|(\d{4}-\d{2}-\d{2})\/([a-z]{2,12})\.(es|en)\.(mp3|json))$/);   // reglas 224-225: episodios por fecha e idioma
      if (rcep) return await radioCofradiaArchivo(req, rcep[1] ? `${rcep[2]}.${rcep[3]}.${rcep[4]}` : "historial.json", rcep[1] ? `radio-${rcep[1]}` : "radio-indice");
      const rccu = p.match(/^\/radio-cofradia\/cunas\/([a-z]{3,12}\.(?:es|en)\.mp3|cunas\.json)$/);   // regla 323: cuñas de Radio Cofradía 24 horas
      if (rccu) return await radioCofradiaArchivo(req, rccu[1], "radio-cunas");
      const vzn = p.match(/^\/voz-neuronal\/(\d{4}-\d{2}-\d{2})\/((?:es|en|pt|fr|de)\.json|(?:es|en|pt|fr|de)-[a-z0-9]{4,16}\.mp3)$/);   // 13-12-2026 (regla 265): voz neuronal grabada del lector
      if (vzn) return await radioCofradiaArchivo(req, vzn[2], `voz-${vzn[1]}`);
      const audf = p.match(/^\/audio\/(\d{4}-\d{2}-\d{2})(?:-(en|pt|fr|de))?\.mp3$/);
      if (audf) return await audioArchivo(audf[1], audf[2] || "");
      const audt = p.match(/^\/audio\/traducir\/(\d{4}-\d{2}-\d{2})$/);   // 12-12-2026 (regla 259): frases del resumen en 4 idiomas
      if (audt) return await audioTraducir(audt[1], u, env);
      if (p === "/salud/vigilante") {   // 30-11-2026 (opción C): lo último que vio el vigilante; ?revisar=1 pide una revisión (una por hora, 08:20 a 12:00)
        const pedido = u.searchParams.get("revisar") === "1" ? await vigilanteRevisar(env, "pedido") : null;
        return new Response(JSON.stringify({ pedido, ...(await vigilanteEstado(env) || {}) }), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex", ...SEGURIDAD } });
      }
      const sws = p.match(/^\/senado-ws\/(\d{3,6})$/);   // 30-11-2026: puente al servicio público de votaciones del Senado (modulos/senado_votos.js)
      if (sws) {
        if (!(await bajoLimite(env, "senado-ws"))) return new Response("demasiadas consultas; intenta en un minuto", { status: 429, headers: { "Retry-After": "60" } });
        return await senadoVotosPuente(sws[1], ctx);
      }
      if (p === "/senado-sala.json") {   // 26-11-2026: decisiones de Sala del Senado (oficial), para el vigía y la tarea de la edición
        const d = await senadoSalaDatos(env, ctx);
        return new Response(JSON.stringify(d ? { fuente: "Senado de Chile, Tramitación de proyectos (tramitacion.senado.cl)", url: SENADO_SALA_URL, estado: d.estado, filas: d.filas } : {}),
          { status: d && (d.estado || d.filas.length) ? 200 : 503, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", ...SEGURIDAD } });
      }   // 26-11-2026: eventos anónimos (modulos/metricas.js)
      if (p === "/panel/entrar" && req.method === "POST") return await entrarPanel(req, env);
      if (p === "/panel/salir") return new Response(null, { status: 303, headers: { Location: "/panel", "Set-Cookie": "cn_adm=; Max-Age=0; Path=/panel; Secure; HttpOnly; SameSite=Strict" } });
      if (p === "/panel/buzon.csv") return await panelCsv(req, env);
      if (p === "/panel/lectores.csv") return await lectoresCsv(req, env);   // 27-11-2026: lectores del resumen diario
      if (p === "/panel/visitas.csv") return await panelVisitasCsv(req, env);   // 15-11-2026: contador de visitas completo
      // 13-12-2026 (regla 274): piloto del Panel de Embajadas (demo con contenido de ejemplo; ?p=<país> pone su nombre y bandera)
      if (p === "/juegos") { ctx.waitUntil(contarVisita(req, env, "/juegos")); return html(await juegosPagina(ctx), 200, { "Cache-Control": "no-cache" }); }   // regla 386: sección 24 «Juegos Cofrade» (Germán, 18:08: «publicar»)
      if (p === "/juegos/rostros.json") return await juegosRostros(ctx).catch(() => new Response('{"rostros":[]}', { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...SEGURIDAD } }));
      if (p === "/embajadas/piloto") { ctx.waitUntil(contarVisita(req, env, "/embajadas/piloto")); return html(EMB_PILOTO, 200, { "Cache-Control": "public, max-age=600", "X-Robots-Tag": "noindex" }); }
      if (p === "/salud/semaforo.json") return await semaforoJson(env, ctx);   // 13-12-2026 (regla 273): para el Agente reparador
      if (p === "/panel") return await panel(req, env, ctx);
      // 16-11-2026 · publicidad pagada: registro del Panel, clics, logos y avisos vigentes para el diario (modulos/tablero.js)
      if (p === "/panel/anunciantes" && req.method === "POST") return await accionAnunciantes(req, env, ctx).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?anuncios=formulario#publicidad" } }));
      if (p === "/panel/anunciantes.csv") return await anunciantesCsv(req, env);
      if (p === "/panel/anunciantes/correo") return await vistaCorreoAnunciante(req, env, ctx, u);
      if (p === "/publicidad.json") return await publicidadJson(env);
      const ira = p.match(/^\/ir\/([a-z0-9][a-z0-9-]{0,60})$/);
      if (ira) return await irAnuncio(req, env, ctx, ira[1], u);
      const lga = p.match(/^\/anuncios\/([a-z0-9][a-z0-9-]{0,60})\.(png|jpg|webp)$/);
      if (lga) return await logoAnuncio(req, env, ctx, lga[1], lga[2]);
      const cq = p.match(/^\/croquis\/([a-z0-9-]{1,40})\.(gif|png)$/);   // 30-11-2026: croquis animados de las secciones (herramientas/croquis.py)
      if (cq) {
        const v = (u.searchParams.get("v") || "1").replace(/[^0-9]/g, "").slice(0, 6) || "1";   // la versión la fija herramientas/croquis.py
        // 15-12-2026 (regla 356, Germán 04:29: «Esta animación GIF no está funcionando»): si GitHub no responde en ese momento, el dibujo
        // se pide a la copia pública de jsDelivr del mismo repositorio, en vez de devolver una imagen rota
        const r = (await desdeGitHub(`sitio/croquis/${cq[1]}.${cq[2]}?v=${v}`, 31536000, ctx).catch(() => null))
          || (await desdeGitHub(`jsd/croquis/${cq[1]}.${cq[2]}?v=${v}`, 31536000, ctx, `https://cdn.jsdelivr.net/gh/germanperey/cofrade-datos@main/sitio/croquis/${cq[1]}.${cq[2]}`).catch(() => null));
        return r ? new Response(r.body, { headers: { "Content-Type": cq[2] === "gif" ? "image/gif" : "image/png", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD } })
          : new Response("", { status: 404, headers: { "Cache-Control": "no-store" } });
      }
      if (p === "/banners/demo-2050") return html(bannerDemo2050(), 200, { "Cache-Control": "no-cache", "X-Robots-Tag": "noindex" });   // 16-12-2026: 2 propuestas de banner Chile 2050 (regla 90)
      if (p === "/banners/demo-2050/pieza") return html(bannerDemo2050Pieza(u.searchParams.get("p"), u.searchParams.get("m")), 200, { "Cache-Control": "no-cache", "X-Robots-Tag": "noindex" });
      const vj = p.match(VIAJE_ARCHIVO);   // 23-12-2026 (regla 537): imágenes del carrusel «Recorrido por Chile» (un año de caché; VIAJE_V las renueva)
      if (vj) {
        const r = await desdeGitHub(`sitio/viaje/${vj[1]}?v=${VIAJE_V}`, 31536000, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": vj[1].endsWith(".png") ? "image/png" : "image/webp", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD } })
          : new Response("", { status: 404, headers: { "Cache-Control": "no-store" } });
      }
      const bn = p.match(BANNERS_ARCHIVO);   // 25-11-2026: imágenes de los banners de suscripción (un año de caché; BANNERS_V las renueva)
      if (bn) {
        const r = await desdeGitHub(`sitio/banners/${bn[1]}?v=${BANNERS_V}`, 31536000, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": "image/webp", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD } })
          : new Response("", { status: 404, headers: { "Cache-Control": "no-store" } });
      }
      const cap = p.match(/^\/capturas\/([a-z0-9-]+\.webp)$/);
      if (cap || p === "/marca-agua.webp") {
        // 15-11-2026: el vigía rehace las capturas con cada edición nueva (herramientas/capturas.py) y corre cada 3 horas: 3 h de caché,
        // así la galería de la portada nunca queda más de una vuelta del vigía atrás
        const r = await desdeGitHub(cap ? `sitio/capturas/${cap[1]}` : "sitio/marca-agua.webp?v=2", cap ? 10800 : 86400, ctx);   // ?v=2: 15-11-2026, 86 → 36 KB
        return r ? new Response(r.body, { headers: { "Content-Type": "image/webp", "Cache-Control": cap ? "public, max-age=10800" : "public, max-age=604800", ...SEGURIDAD } }) : new Response("", { status: 404 });
      }
      const fu = p.match(/^\/f\/((?:cormorant-garamond-latin(?:-ext)?-(?:500|600|700)-(?:normal|italic)|inter-latin-(?:500|700)-normal)\.woff2)$/);   // 12-12-2026: + Inter (tarjeta QR, regla 257)
      if (fu) {   // 15-11-2026: letra de títulos propia (ver FUENTES); caché de un año
        const r = await desdeGitHub(`sitio/fuentes/${fu[1]}`, 31536000, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": "font/woff2", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD } })
          : new Response("", { status: 404, headers: { "Cache-Control": "no-store" } });
      }
      if (p === `/a/${ECHARTS_ARCHIVO}`) {   // 15-11-2026: la librería de gráficos de las ediciones, con caché de un año (ver ECHARTS_ARCHIVO)
        const r = await libreriaGraficos(ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": "application/javascript; charset=utf-8", "Cache-Control": "public, max-age=31536000, immutable", ...SEGURIDAD } })
          : new Response("", { status: 503, headers: { "Cache-Control": "no-store" } });
      }
      if (p === "/contacto" && req.method === "POST") return await contacto(req, ctx);
      if (p === "/i18n/resto" && req.method === "POST") return await restoTraducir(req, env, ctx);   // 05-12-2026: lo que quedaba en español
      // 04-12-2026 (ajuste 62): mapas de portugués, francés y alemán de cada edición (los publica la tarea después del correo)
      const i18 = p.match(/^\/i18n\/(\d{4}-\d{2}-\d{2})\/(pt|fr|de|disp)\.json$/);
      if (i18) {
        const J = { "Content-Type": "application/json; charset=utf-8", ...SEGURIDAD };
        // 17-12-2026 (regla 391): la edición de hoy y la de ayer cambian varias veces en la mañana (guardián de idiomas, puerta). Con 1 hora de
        // caché, el lector y la Revisión visual veían párrafos en español hasta una hora después de traducidos. Ahora se sirve lo guardado y
        // se refresca por detrás cada 5 minutos; las ediciones antiguas siguen con 1 hora.
        const reciente = i18[1] >= fechaChile(new Date(Date.now() - 864e5)), tI = reciente ? 300 : 3600, fI = reciente ? 300 : 0;
        if (i18[2] === "disp") {
          const hay = ["en"];
          for (const l of ["pt", "fr", "de"]) {
            const r = await desdeGitHub(`i18n/${i18[1]}/${l}.json`, tI, ctx, `${RAW_ED}Cofrade-News-${i18[1]}-${l}.json`, fI);
            if (r) { hay.push(l); if (r.body) r.body.cancel().catch(() => {}); }
          }
          return new Response(JSON.stringify({ idiomas: hay }), { headers: { ...J, "Cache-Control": hay.length === 4 ? "public, max-age=3600" : "public, max-age=300" } });
        }
        const r = await desdeGitHub(`i18n/${i18[1]}/${i18[2]}.json`, tI, ctx, `${RAW_ED}Cofrade-News-${i18[1]}-${i18[2]}.json`, fI);
        return r ? new Response(r.body, { headers: { ...J, "Cache-Control": `public, max-age=${tI}` } })
          : new Response("{}", { status: 404, headers: { ...J, "Cache-Control": "public, max-age=120" } });
      }
      const tfo = p.match(/^\/turismo\/fondo\/([a-z0-9-]{2,40})\.webp$/);
      if (tfo) return await turismoFondo(tfo[1], ctx, env);   // 05-12-2026: fondos pintados de los mapas de Turismo
      if (p.startsWith("/comuna")) {   // 20-12-2026 (regla 434): datos, recuadro para municipalidades y página por comuna
        const rc = await tcmRuta(p, u, ctx);
        if (rc) return rc;
      }
      if (p === "/turismo/seccion") {   // 05-12-2026: sección «Turismo, recorriendo Chile» (sitio/turismo/seccion.html, se arma con herramientas/turismo/armar.py)
        const tl = u.searchParams.get("l"), tf = /^(en|pt|fr|de)$/.test(tl || "") ? "-" + tl : "";   // 05-12-2026: también en EN, PT, FR y DE
        const r = await desdeGitHub(`sitio/turismo/seccion${tf}.html`, 3600, ctx);
        if (!r) return new Response("", { status: 404 });
        return new Response(r.body, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=600", ...SEGURIDAD } });
      }
      const pl = p.match(/^\/i18n\/(portada|sitio)\/(pt|fr|de)\.json$/);   // ajuste 62: textos fijos de la portada y del sitio en pt, fr y de
      if (pl) return new Response(JSON.stringify((pl[1] === "portada" ? PORTADA_L : SITIO_L)[pl[2]] || {}), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=3600", ...SEGURIDAD } });
      const lj = p === "/en.json" ? "en" : ((p.match(/^\/(pt|fr|de)\.json$/) || [])[1] || "");
      if (lj) {
        let t = {};
        try { t = await traduccionesPortada(env, ctx, lj); } catch { t = {}; }
        // a medio traducir: que el navegador no lo guarde (vuelve a pedir en 2,5 s); completo: 10 minutos
        return new Response(JSON.stringify(t), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": t.__faltan ? "no-store" : "public, max-age=600", ...SEGURIDAD } });
      }
      const mc = p.match(/^\/marcas\/([a-z0-9-]+\.webp)$/);
      if (mc && ((MARCAS && MARCAS.marcas) || []).some((x) => x.logo === mc[1])) {
        const r = await desdeGitHub(`sitio/marcas/${mc[1]}`, 86400, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": "image/webp", "Cache-Control": "public, max-age=604800", ...SEGURIDAD } }) : new Response("", { status: 404 });
      }
      const ic = { "/favicon.ico": ["favicon.ico", "image/x-icon"], "/favicon-64.png": ["favicon-64.png", "image/png"], "/apple-touch-icon.png": ["apple-touch-icon.png", "image/png"],
        "/escudo-192.png": ["escudo-192.png", "image/png"], "/icono-180.png": ["icono-180.png", "image/png"], "/icono-192.png": ["icono-192.png", "image/png"],
        "/icono-512.png": ["icono-512.png", "image/png"], "/og.png": ["og-cofrade.png", "image/png"], "/icono-maskable-192.png": ["icono-maskable-192.png", "image/png"], "/icono-maskable-512.png": ["icono-maskable-512.png", "image/png"],
        "/podcast-portada-es.jpg": ["podcast-portada-es.jpg", "image/jpeg"], "/podcast-portada-en.jpg": ["podcast-portada-en.jpg", "image/jpeg"] }[p];
      if (ic) {
        const r = await desdeGitHub(`sitio/${ic[0]}`, 86400, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": ic[1], "Cache-Control": "public, max-age=604800", ...SEGURIDAD } }) : new Response("", { status: 404 });
      }
      if (p === "/vuelos-vivo.json") {   // 25-11-2026: estado y hora confirmada de cada vuelo (pulso cada 2 horas; modulos/vuelos_vivo.js)
        const r = await desdeGitHub("datos/vuelos-vivo.json", 300, ctx);
        return r ? new Response(r.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", ...SEGURIDAD } })
          : new Response("{}", { status: 503, headers: { "Content-Type": "application/json" } });
      }
      if (p === "/mercados-mes.json") {   // 01-12-2026: cierre de cada mes de cada mercado (mercados_mes.py) para la ventana del gráfico
        const r = await desdeGitHub("datos/mercados-mes.json", 1800, ctx).catch(() => null);
        return new Response(r ? await r.text() : JSON.stringify({ mercados: {} }), { headers: { "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": r ? "public, max-age=1800" : "no-store", ...SEGURIDAD } });
      }
      if (p === "/pulso.json") {   // 26-11-2026: con los titulares curados (modulos/curaduria.js)
        const pj = await pulso(ctx, env);
        return pj ? new Response(JSON.stringify(pj), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300", ...SEGURIDAD } })
          : new Response("{}", { status: 503, headers: { "Content-Type": "application/json" } });
      }
      // 14-11-2026: socios fundadores del Dashboard Financiero con Mercado Pago (modulos/suscripciones.js)
      if (p === "/socios/fundador") {
        if (req.method === "POST") return await crearSuscripcion(req, env, ctx).catch(() => jsonR({ ok: false, error: "No pudimos conectar con Mercado Pago. Intenta de nuevo en unos minutos." }, 503));
        return paginaFundador(env, env.DB ? await pctCofradia(env) : 20, await modoInscripcion(req, env), u.searchParams.get("plan") === "anual" ? "anual" : "mensual", u.searchParams.get("embed") === "1");
      }
      if (p === "/socios/gracias") return await paginaGracias(req, u, env);
      // 26-11-2026: «Recíbelo a las 7:00» de la portada, con doble confirmación y alta en Kit (modulos/lectores.js)
      if (p === "/suscribir" && req.method === "POST") return await suscribirLector(req, env, ctx).catch(() => jsonR({ ok: false, mensaje: "No pudimos registrar tu correo. Intenta de nuevo en unos minutos." }, 503));
      if (p === "/suscribir/confirmar") return await confirmarLector(req, env, ctx);
      if (p === "/socios/canjear") return await paginaCanje(req, env, u).catch(() => new Response("No pudimos procesar el canje. Intenta de nuevo en unos minutos.", { status: 503 }));   // 20-11-2026: premio del 1.er lugar del concurso
      if (p === "/socios/condiciones") return paginaCondiciones(env.DB ? await pctCofradia(env) : 20);
      if (p === "/panel/probar") return await probarInscripcion(req, env);
      if (p === "/panel/suscripciones" && req.method === "POST") return await accionSuscripciones(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel" } }));
      if (p === "/mp/aviso" && req.method === "POST") return await avisoMP(req, u, env, ctx).catch(() => jsonR({ ok: false }, 500));
      if (p === "/socios/correo" && req.method === "POST") return await pedirEnlaceSocio(req, env).catch(() => paginaSocios(false, "No pudimos enviar el enlace. Intenta de nuevo en unos minutos."));   // regla 380
      if (p === "/socios/entrar") return await entrarConEnlace(u, env).catch(() => paginaSocios(false, "No pudimos abrir tu sesión. Intenta de nuevo en unos minutos."));   // regla 380
      if (p === "/socios/salir") return new Response(null, { status: 302, headers: { Location: "/socios", "Set-Cookie": "cn_socio=; Max-Age=0; Path=/; Secure; HttpOnly; SameSite=Lax" } });
      if (p === "/socios") {
        if (req.method === "POST") {
          if (!env.SOCIOS_CLAVE) return paginaSocios(false, "El área de socios se habilita pronto.");
          const f = await req.formData().catch(() => null);
          const clave = String((f && f.get("clave")) || "");
          await new Promise((r) => setTimeout(r, 400)); // frena los intentos a ciegas
          if (!iguales(await firma("c|" + clave, env.SOCIOS_CLAVE), await firma("c|" + env.SOCIOS_CLAVE, env.SOCIOS_CLAVE))) return paginaSocios(false, "Clave incorrecta.");
          const vence = Date.now() + 30 * 86400000;
          return new Response(null, { status: 303, headers: { Location: "/socios", "Set-Cookie": `cn_socio=${vence}.${await firma("socio|" + vence, env.SOCIOS_CLAVE)}; Max-Age=${30 * 86400}; Path=/; Secure; HttpOnly; SameSite=Lax` } });
        }
        const dentro = await esSocio(req, env);
        return dentro ? paginaSocios(true, "", await informeLeer(env), await informesLista(env)) : paginaSocios(false);
      }
      { const mi = p.match(/^\/socios\/informe\/(\d{4}-\d{2}-\d{2})$/);   // 13-12-2026 (punto 11): cada informe semanal, solo socios
        if (mi) { if (!(await esSocio(req, env))) return Response.redirect(`https://${DOMINIO}/socios`, 302);
          const inf = await informeLeer(env, mi[1]); return inf ? paginaSocios(true, "", inf, await informesLista(env)) : Response.redirect(`https://${DOMINIO}/socios`, 302); } }
      const lg = p.match(/^\/logo-(claro|oscuro)\.webp$/);
      if (lg) {
        const r = await desdeGitHub(`sitio/logo-${lg[1]}.webp?v=2`, 86400, ctx);   // ?v=2: 15-11-2026, 272 → 156 px
        return r ? new Response(r.body, { headers: { "Content-Type": "image/webp", "Cache-Control": "public, max-age=604800", ...SEGURIDAD } }) : new Response("", { status: 404 });
      }
      if (p === "/favicon.svg") return Response.redirect(`https://${u.host}/favicon-64.png`, 301);   // 13-11-2026: ícono = escudo de la Cofradía
      // 23-11-2026: republicar en otros sitios, RSS e IndexNow (modulos/republica.js)
      if (p === "/rss.xml" || p === "/feed" || p === "/rss") return p === "/rss.xml" ? await rss(ctx) : Response.redirect(`https://${u.host}/rss.xml`, 301);
      if (p === "/widget") return await widget(req, env, ctx);
      if (p === "/widget-hotel") return await widgetHotel(req, env, ctx);   // 13-12-2026 (punto 4): widget para la web de los hoteles (modulos/widget_hotel.js)
      if (p === "/widget-hotel.js") return new Response(WIDGET_HOTEL_JS, { headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "public, max-age=3600", "Access-Control-Allow-Origin": "*" } });
      if (p === "/widget.js") return new Response(WIDGET_JS, { headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "public, max-age=3600", "Access-Control-Allow-Origin": "*", ...SEGURIDAD } });
      if (p === "/republica") { ctx.waitUntil(contarVisita(req, env, "/republica")); return paginaRepublica(); }
      if (p === `/${INDEXNOW_KEY}.txt`) return new Response(INDEXNOW_KEY, { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=86400" } });
      // 10-12-2026 · reglas 180 a 183: auspicios, invita, confianza, Pregúntale y alertas al celular (modulos/crecer.js y modulos/alertas.js)
      if (p === "/auspicia") { ctx.waitUntil(contarVisita(req, env, "/auspicia")); return await paginaAuspicia(env, ctx); }
      if (p === "/auspicia/contrato") return await paginaContratoAuspicio(ctx, env);
      if (p === "/quienes-somos") return paginaQuienesSomos();
      if (p === "/politica-editorial") return paginaPoliticaEditorial();
      if (p === "/invita") return await paginaInvita(req, env, u, ctx);
      if (p === "/busqueda.json") {
        const r = await desdeGitHub("datos/busqueda.json", 3600, ctx).catch(() => null);
        return r ? new Response(r.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=3600", ...SEGURIDAD } })
          : new Response('{"filas":[]}', { status: 503, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
      }
      if (p === "/alertas/clave") return env.DB ? jsonR({ clave: (await vapidClaves(env)).pub }) : jsonR({ clave: "" }, 503);
      if (p === "/alertas/suscribir" && req.method === "POST") return await alertasSuscribir(req, env).catch(() => jsonR({ ok: false }, 503));
      if (p === "/alertas/ultima") return await alertaUltima(u, env).catch(() => jsonR({ ok: false }));
      if (p === "/alertas/revisar" && req.method === "POST") return jsonR(await alertasRevisar(env, ctx, "github"));
      if (p === "/panel/precios" && req.method === "POST") return await accionPrecios(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?precios=error#precios" } }));   // regla 189
      if (p === "/panel/diag" && req.method === "POST") return await panelDiag(req, env);   // 10-12-2026: autocontrol de los botones del Panel (regla 190)
      if (p === "/panel/crm" && req.method === "POST") return await accionCrm(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?crm=error#crm" } }));   // 10-12-2026 (regla 188)
      if (p === "/panel/pendientes" && req.method === "POST") return await accionPendientes(req, env).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?pend=falta#pendientes" } }));
      if (p === "/panel/alertas" && req.method === "POST") return await accionAlertasPanel(req, env, ctx).catch(() => new Response(null, { status: 303, headers: { Location: "/panel?al=error#alertas" } }));
      if (p === "/robots.txt") return new Response(robotsTxt(DOMINIO), { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600" } });
      if (p === "/gobierno-actual.json") return await gobiernoActualJson();
      if (p === "/ciencia-archivo.json") return await cienciaArchivoJson();   // regla 513
      if (p === "/estrecho-naves.json") return await navesEstrechoJson();   // regla 361
      if (p === "/panoramas-ciudades.json") return await panoramasJson();   // regla 377
      const tj = p.match(/^\/tarjeta(?:\/([a-z0-9-]{3,18}))?\/?$/);   // 12-12-2026 (regla 257): tarjeta QR para hoteles (modulos/tarjeta.js)
      if (tj) { const pag = paginaTarjeta(tj[1] || ""); if (pag) { if (tj[1]) ctx.waitUntil(contarTarjeta(req, env, tj[1])); return html(pag, 200, { "Cache-Control": "public, max-age=3600" }); } }
      if (p === "/radios") return html(radiosPagina(), 200, { "Cache-Control": "public, max-age=600" });
      { const m = p.match(/^\/bienvenida\/audio-(es|en|pt|fr|de)\.mp3$/); if (m) return radioCofradiaArchivo(req, `bienvenida-${m[1]}.mp3`, "turistas-audio"); }   // regla 292
      { const vr = visRuta(p); if (vr && (VIS_ACTIVO || /[?&]v=cofrade\b/.test(req.url))) { ctx.waitUntil(contarVisita(req, env, "/visitantes")); return paginaVisitantes(ctx, vr.l, vr.c); } }   // regla 588
      if (p === "/bienvenida" || p === "/turistas" || p === "/welcome") { ctx.waitUntil(contarVisita(req, env, "/bienvenida")); return paginaBienvenida(ctx); }   // 08-12-2026: Datos para Turistas
      if (p === "/cofradia" || p === "/cofrades" || p === "/cofradia-networking") {   // 30-11-2026: posicionamiento con las palabras de la marca (modulos/posicionamiento.js)
        if (p !== "/cofradia") return Response.redirect(`https://${DOMINIO}/cofradia`, 301);
        return html(cofradiaPagina(), 200, { "Cache-Control": "public, max-age=3600" });
      }   // 29-11-2026: piloto radios de noticias
      if (p === "/license.xml" || p === "/.well-known/rsl.xml") return new Response(licenciaRsl(DOMINIO), { headers: { "Content-Type": "application/rsl+xml; charset=utf-8", "Cache-Control": "public, max-age=86400", "Access-Control-Allow-Origin": "*" } });   // regla 441
      // Regla 447 (20-12-2026): video vertical del día para compartir en redes. /video/hoy (o ayer, si el de hoy aún no está) y /video/AAAA-MM-DD.
      // 20-12-2026 (Germán, 10:56): también /video/AAAA-MM-DD-en (pt, fr, de) y la versión liviana «-web» que se ve en la ventana del
      // botón «Resumen». Se respetan los pedidos por partes (Range): sin eso el iPhone no reproduce el video ni se puede adelantar.
      const mv = p.match(/^\/video\/(hoy|\d{4}-\d{2}-\d{2})(-(?:en|pt|fr|de))?(-web)?(?:\.mp4)?$/);
      if (mv) {
        const dias = mv[1] === "hoy" ? [fechaChile(), fechaChile(new Date(Date.now() - 86400000))] : [mv[1]];
        const suf = (mv[2] || "") + (mv[3] || ""), rg = req.headers.get("Range");
        // 20-12-2026 13:29 (Germán: el video en inglés va adelantado): un video mal sincronizado se pausa con config.video_fuera
        // («2026-12-20-en,2026-12-20-fr»); el lector oye solo el audio de su idioma hasta que el video se rehace.
        let fuera = "";
        try { fuera = env.DB ? ((await env.DB.prepare("SELECT valor FROM config WHERE clave = 'video_fuera'").first()) || {}).valor || "" : ""; } catch { /* sin tabla */ }
        for (const f of dias) {
          if (fuera.split(",").map((x) => x.trim()).includes(f + (mv[2] || ""))) continue;
          // Regla 556 (23-12-2026, Germán: el video en inglés y francés quedaba en negro): si GitHub no responde en 8 segundos se
          // pide de nuevo sin caché, y el reintento del teléfono (?r=) va directo sin caché. Así ningún video queda colgado.
          const gh = `https://github.com/germanperey/cofrade-datos/releases/download/video-diario/Cofrade-News-${f}-vertical${suf}.mp4`;
          const pedir = (sinCache) => { const ac = new AbortController(), t = setTimeout(() => ac.abort(), 8000);
            return fetch(gh, { headers: rg ? { Range: rg } : {}, signal: ac.signal, cf: sinCache ? { cacheTtl: 0, cacheEverything: false } : { cacheTtl: 3600, cacheEverything: true } }).finally(() => clearTimeout(t)); };
          const directo = u.searchParams.has("r");
          let r;
          try { r = await pedir(directo); } catch { r = null; }
          if (!r || (!r.ok && r.status >= 500)) { try { r = await pedir(true); } catch { r = null; } }
          if (!r) continue;
          if (r.ok) {
            const h = new Headers({ "Content-Type": "video/mp4", "Content-Disposition": `inline; filename="Cofrade-News-${f}${suf}.mp4"`, "Cache-Control": "public, max-age=1800", "X-Robots-Tag": "noindex", "Accept-Ranges": "bytes" });
            for (const k of ["Content-Length", "Content-Range"]) { const v = r.headers.get(k); if (v) h.set(k, v); }
            return new Response(r.body, { status: r.status, headers: h });
          }
        }
        return new Response("El video de ese día aún no está listo. Vuelve en unos minutos.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
      }
      if (p === "/api/encuestas" || p === "/api/encuestas/entrar" || p === "/api/encuestas/votar") return apiEncuestas(req, env, p, ctx);   // regla 448
      if (p === "/api/cartas" || p === "/api/cartas/enviar") return apiCartas(req, env, p, ctx);   // regla 449
      if (p === "/licencia-ia") return new Response(licenciaIaHtml(DOMINIO), { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=86400", Link: `<https://${DOMINIO}/license.xml>; rel="license"; type="application/rsl+xml"` } });   // regla 441
      if (p === "/llms.txt") return new Response(llmsTxt(DOMINIO, await indice(ctx)), { headers: { "Content-Type": "text/markdown; charset=utf-8", "Cache-Control": "public, max-age=3600" } });
      if (p === `/${INDEXNOW_LLAVE}.txt`) return new Response(INDEXNOW_LLAVE, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
      {   // 12-12-2026 (punto 2): una página por noticia, solo para Google (modulos/noticias_seo.js)
        const mi = p.match(/^\/noticia\/img\/([a-z0-9-]{12,110}\.jpg)$/);   // regla 399: imagen propia de cada noticia
        if (mi) return (await ncImagen(mi[1])) || new Response("Sin imagen", { status: 404, headers: { "Cache-Control": "public, max-age=300" } });
        const mn = p.match(/^\/noticia\/(\d{4}-\d{2}-\d{2})\/([a-z0-9-]{2,95})$/);
        if (mn) {
          const pg = await paginaNoticia(mn[1], mn[2], ctx, env, NC_DEMO(req));
          if (!pg) return html(marco({ titulo: "Noticia no encontrada · Cofrade News", descripcion: "", cuerpo: `<section style="border:0"><h1>Esa noticia no está.</h1><p class="lede">Lee la <a href="/edicion">edición de hoy</a>.</p></section>` }), 404);
          ctx.waitUntil(contarVisita(req, env, "/noticia"));
          return html(pg, 200, { "Cache-Control": `public, max-age=${mn[1] < fechaChile() ? 86400 : 600}` });
        }
      }
      if (p === "/sitemap-news.xml") { const ed = await indice(ctx), hoyN = fechaChile(); return new Response(sitemapNoticias(DOMINIO, ed, hoyN, await noticiasSitemap(ed, hoyN, ctx)), { headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, max-age=900" } }); }
      if (p === "/sitemap.xml") {
        const l = await indice(ctx);
        const hoyS = fechaChile();   // 27-11-2026: con fecha de cambio, para que los buscadores vuelvan a leer lo nuevo
        const x = [[`https://${DOMINIO}/`, hoyS], [`https://${DOMINIO}/mercados`, hoyS], [`https://${DOMINIO}/radios`, ""], [`https://${DOMINIO}/bienvenida`, hoyS], [`https://${DOMINIO}/cofradia`, ""], [`https://${DOMINIO}/bases-concurso`, ""], [`https://${DOMINIO}/republica`, ""], [`https://${DOMINIO}/auspicia`, hoyS], [`https://${DOMINIO}/invita`, ""], [`https://${DOMINIO}/quienes-somos`, ""], [`https://${DOMINIO}/politica-editorial`, ""], ...l.map((f) => [`https://${DOMINIO}/edicion/${f}`, f]), ...(await tcmSitemap(ctx).catch(() => [])), ...visSitemap()].map(([h, m]) => `<url><loc>${h}</loc>${m ? `<lastmod>${m}</lastmod>` : ""}</url>`).join("");
        return new Response(`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${x}</urlset>`, { headers: { "Content-Type": "application/xml" } });
      }
      return html(marco({ titulo: "Página no encontrada · Cofrade News", descripcion: "", cuerpo: `<section style="border:0"><h1>Esta página no existe.</h1><p class="lede">Vuelve a la <a href="/">portada</a>.</p></section>` }), 404);
    } catch (e) {
      ctx.waitUntil(banderaMarcar(env, "Página " + (p.split("/").slice(0, 2).join("/") || "/"), (e && (e.stack || e.message)) || String(e)));   // regla 273
      return html(marco({ titulo: "Cofrade News", descripcion: "", cuerpo: `<section style="border:0"><h1>Volvemos en un momento.</h1><p class="lede">Hubo un problema al leer los datos. Intenta de nuevo en unos minutos.</p></section>` }), 503);
    }
  },
};
export default MANEJADOR;
