// 16-12-2026 · Regla 386 · Piloto «Juegos Cofrade» (Germán, 17:26: ajedrez contra un agente, crucigrama con personas de la edición del
// día, un juego de combinar piezas con niveles, una pelea arcade clásica y un rompecabezas que esconde el rostro de una figura pública).
// En peras y manzanas:
//  · /juegos muestra la página de prueba (sitio/modulos/juegos_piloto.html). No tiene enlace en el sitio ni se indexa: regla 90, demo antes de publicar.
//  · /juegos/rostros.json entrega las fotos del «Rostro oculto». El sitio las pide a Wikipedia en español (que solo aloja fotos de licencia
//    libre, de Wikimedia Commons) y guarda la respuesta un día. Solo pide las personas de esta lista, nunca un nombre que llegue de afuera.
const JUEGOS_PILOTO = __JUEGOS_PILOTO__;
// Los datos de cada día (crucigrama y rostros) los arma herramientas/juegos_dia.py en datos/juegos/AAAA-MM-DD.json (workflow juegos.yml).
// Si hoy aún no están, se usa el día bueno más reciente de los últimos 7; si no hay ninguno, la lista fija de abajo.
async function juegosDatos(ctx) {
  const hoy = fechaChile();
  for (let k = 0; k < 7; k++) {
    const f = new Date(Date.parse(hoy + "T12:00:00Z") - k * 864e5).toISOString().slice(0, 10);
    try {
      const r = await desdeGitHub(`datos/juegos/${f}.json`, k ? 86400 : 600, ctx);
      if (!r) continue;
      const d = await r.json();
      if (d && d.fecha === f && Array.isArray(d.cruci) && d.cruci.length >= 6) return d;
    } catch (e) { /* sigue con el día anterior */ }
  }
  return null;
}
async function juegosPagina(ctx) {
  const d = await juegosDatos(ctx);
  const jd = d ? JSON.stringify({ fecha: d.fecha, cruci: d.cruci.map((x) => ({ w: x.w, pista: x.pista })) }).replace(/</g, "\\u003c") : "null";
  return JUEGOS_PILOTO.replace("<script>\n(function(){", `<script>window.__JD=${jd};</script>${EVENTOS_JS}<script>\n(function(){`);
}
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
  const d = await juegosDatos(ctx);
  const base = d && Array.isArray(d.rostros) && d.rostros.length >= 3
    ? d.rostros.filter((x) => x && x.nombre && /^[\p{L}\p{M}_.'()-]{2,90}$/u.test(String(x.titulo || ""))).map((x) => [x.nombre, x.titulo, x.pista])
    : JUEGOS_ROSTROS;
  const clave = new Request("https://cache.cofrad.es/juegos/rostros-v3/" + (d ? d.fecha : "fija"));
  const hay = await caches.default.match(clave);
  if (hay) return new Response(hay.body, hay);
  const lista = await Promise.all(base.map(async ([nombre, titulo, pista]) => {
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
// Sección 24 de la edición (Germán, 18:10: «En el Newsletter debe quedar como la sección 24 la sección de "Juegos"»): va justo después del
// Horóscopo. El número sale del Horóscopo + 1 (si cambian las secciones, se acomoda solo). Cada tarjeta abre su juego en /juegos.
const JUEGOS_SECCION = `<style>#juegos .jg-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0 6px}
#juegos .jg-c{display:flex;gap:12px;align-items:flex-start;padding:14px;border:1px solid var(--linea,#E6DCC8);border-top:4px solid var(--oro,#B8892B);border-radius:12px;background:var(--card,#fff);text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s}
#juegos .jg-c:hover{transform:translateY(-3px);box-shadow:0 12px 26px rgba(11,31,58,.14)}#juegos .jg-c:focus-visible{outline:3px solid var(--oro,#B8892B);outline-offset:2px}
#juegos .jg-i{flex:none;display:grid;place-items:center;width:42px;height:42px;border-radius:50%;background:#FFF3D6;color:#7A5712}#juegos .jg-i svg{width:22px;height:22px}
#juegos .jg-c b{display:block;font-family:var(--serif);font-size:17px;margin-bottom:2px;color:inherit}#juegos .jg-c span span{display:block;font-size:13.5px;color:var(--gris,#5B6472);line-height:1.4}
html[data-theme=dark] #juegos .jg-i{background:rgba(226,194,122,.15);color:#E2C27A}@media print{#juegos{display:none}}</style>
<section class="sec" id="juegos" data-no-tr translate="no"><h2>24. Juegos Cofrade</h2><p class="sub" id="jgSub"></p><div class="jg-g" id="jgG"></div></section>
<script>(function(){var s=document.getElementById('juegos');if(!s)return;var R=document.documentElement,h=s.querySelector('h2');
var T={es:['Juegos Cofrade','Cinco juegos para volver cada día. El crucigrama y el rostro oculto se arman con las personas de esta edición.',['Ajedrez','Juega contra el Almirante, nuestro agente.'],['Crucigrama del día','Apellidos de quienes salen hoy en las noticias.'],['Tesoros del Mar','Junta 3 iguales y supera 20 niveles.'],['Duelo en Cubierta','Pelea arcade contra 3 rivales.'],['Rostro oculto','Arma la foto y adivina quién es.']],
en:['Cofrade Games','Five games to come back to every day. The crossword and the hidden face use the people in this edition.',['Chess','Play against the Admiral, our AI agent.'],['Daily crossword','Surnames of people in today\\'s news.'],['Sea Treasures','Match 3 and beat 20 levels.'],['Deck Duel','Arcade fight against 3 rivals.'],['Hidden face','Rebuild the photo and guess who it is.']],
pt:['Jogos Cofrade','Cinco jogos para voltar todo dia. As palavras cruzadas e o rosto oculto usam as pessoas desta edição.',['Xadrez','Jogue contra o Almirante, nosso agente.'],['Palavras cruzadas do dia','Sobrenomes de quem aparece hoje nas notícias.'],['Tesouros do Mar','Junte 3 iguais e supere 20 níveis.'],['Duelo no Convés','Luta arcade contra 3 rivais.'],['Rosto oculto','Monte a foto e adivinhe quem é.']],
fr:['Jeux Cofrade','Cinq jeux pour revenir chaque jour. Les mots croisés et le visage caché reprennent les personnes de cette édition.',['Échecs','Jouez contre l\\'Amiral, notre agent.'],['Mots croisés du jour','Les noms des personnes de l\\'actualité du jour.'],['Trésors de la mer','Alignez 3 trésors et franchissez 20 niveaux.'],['Duel sur le pont','Combat d\\'arcade contre 3 rivaux.'],['Visage caché','Reconstituez la photo et devinez qui c\\'est.']],
de:['Cofrade-Spiele','Fünf Spiele für jeden Tag. Kreuzworträtsel und verborgenes Gesicht nutzen die Personen dieser Ausgabe.',['Schach','Spiele gegen den Admiral, unseren KI-Agenten.'],['Kreuzworträtsel des Tages','Nachnamen aus den heutigen Nachrichten.'],['Meeresschätze','Bilde Dreierreihen und meistere 20 Stufen.'],['Duell an Deck','Arcade-Kampf gegen 3 Gegner.'],['Verborgenes Gesicht','Setze das Foto zusammen und rate, wer es ist.']]};
var K=['ajedrez','crucigrama','tesoros','duelo','rostro'],I=['<path d="M8 21h8M9 17h6l1 4H8zM12 3v3M10.5 4.5h3M9 9c0-2 6-2 6 0l-1 8h-4z"/>','<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18M15 3v18M3 9h18M3 15h18"/>','<path d="M6 3h12l3 6-9 12L3 9z"/><path d="M3 9h18M9 3l3 18 3-18"/>','<circle cx="12" cy="5" r="2"/><path d="M12 7v6l-4 7M12 13l5 6M12 9l-6-2M12 9l7 1"/>','<path d="M4 4h7v4a2 2 0 1 0 0 4v4H4zM20 4h-7v4a2 2 0 1 1 0 4v4h7z"/><path d="M4 16v4h16v-4"/>'];
function lg(){var l=String(window.__lang||R.lang||'es').slice(0,2).toLowerCase();return T[l]?l:'es'}
function n(){var o=document.querySelector('#horoscopo > h2'),m=o&&o.textContent.match(/^\\s*(\\d+)\\./);return m?(+m[1]+1):24}
function pinta(){var l=lg(),t=T[l],g=document.getElementById('jgG');h.textContent=n()+'. '+t[0];document.getElementById('jgSub').textContent=t[1];g.innerHTML='';
K.forEach(function(k,i){var a=document.createElement('a');a.className='jg-c';a.href='/juegos'+(l==='es'?'':'?l='+l)+'#'+k;a.innerHTML='<span class="jg-i" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+I[i]+'</svg></span><span><b></b><span></span></span>';a.querySelector('b').textContent=t[2+i][0];a.querySelector('span span').textContent=t[2+i][1];
a.addEventListener('click',function(){try{window.cnEv&&cnEv('juegos_seccion_'+k.slice(0,8))}catch(e){}});g.appendChild(a)})}
pinta();document.addEventListener('cofrade-idioma',function(){setTimeout(pinta,0)});document.addEventListener('cofrade-idioma-listo',function(){setTimeout(pinta,0)});try{new MutationObserver(function(){setTimeout(pinta,0)}).observe(R,{attributes:true,attributeFilter:['lang']})}catch(e){}})();</script>`;
