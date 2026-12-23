// Regla 486 (21-12-2026, Germán: «Sí, carga el Senado al final»). El detalle de las votaciones del Congreso (fichas de cada proyecto,
// gráfico por partido y cómo votó cada parlamentario) pesaba ~3,5 MB de los ~10 MB de la edición y 83.000 de sus 137.000 elementos,
// aunque nace plegado. Ahora la edición llega con cada detalle vacío (div.cg-det-in con data-cg-lazy) y el navegador lo pide recién
// cuando el lector abre «Ver todas las votaciones», busca una votación o la voz llega al Congreso (/edicion/AAAA-MM-DD/cg/<id>).
// Medido en local (celular simulado, CPU x4): DOMContentLoaded 7,2 s → 5,0 s y el cambio de idioma 6 veces más rápido.
// El trozo se saca de la misma edición (sin archivos nuevos que se puedan desincronizar) y queda guardado en el borde.
// Los buscadores (Google, Bing…) y ?cg=todo reciben la edición completa como antes. CG_DIFERIDO=false lo apaga entero.
const CG_DIFERIDO = true;
// Regla 549 (23-12-2026, Germán: «Nuestro Newsletter aún no logra posicionarse en Google.... Ni siquiera nos nombran!!!»): Google lee
// solo los primeros 2 MB de cada página (Search Central, «Inside Googlebot», 31-03-2026) y a Googlebot le llegaba la edición completa
// de 11,3 MB: veía Economía y parte de Política, y todo lo demás (desde Emprendimiento) quedaba fuera de Google. Ahora los buscadores
// reciben la misma edición que los lectores, con el detalle del Congreso a pedido (cada detalle sigue en /edicion/AAAA-MM-DD/cg/<id>).
const cgDiferir = (req) => CG_DIFERIDO && new URL(req.url).searchParams.get("cg") !== "todo";
const CG_ID = /^cgDet_\w{1,40}$/;
function cgVaciar() {
  let id = "";
  return {
    det: { element(e) { id = e.getAttribute("id") || ""; } },
    inn: { element(e) {
      if (!CG_ID.test(id)) return;
      e.setAttribute("data-cg-lazy", id); e.setAttribute("aria-busy", "true"); id = "";
      e.setInnerContent('<p class="cg-cargando" data-no-tr><i></i><i></i><i></i></p>', { html: true });
    } },
  };
}
// Lee la edición como texto, por trozos, hasta encontrar el detalle pedido y devuelve lo que hay DENTRO de su div.cg-det-in.
// Deja de leer apenas lo cierra (el detalle más lejano está a ~4 MB del inicio). null si no está.
async function cgExtraer(cuerpo, id) {
  const rd = cuerpo.pipeThrough(new TextDecoderStream()).getReader();
  const marca = `id="${id}"`, ini = '<div class="cg-det-in"', rx = /<(\/?)div\b/gi;
  let acc = "", fase = 0, pos = 0, prof = 1;
  try {
    for (;;) {
      const { value, done } = await rd.read();
      if (done) return null;
      acc += value;
      if (fase === 0) {
        const i = acc.indexOf(marca);
        if (i < 0) { acc = acc.slice(-200); continue; }
        acc = acc.slice(i); fase = 1;
      }
      if (fase === 1) {
        const j = acc.indexOf(ini);
        if (j < 0 || j > 600) { if (j > 600 || acc.length > 4000) return null; continue; }
        const k = acc.indexOf(">", j);
        if (k < 0) continue;
        acc = acc.slice(k + 1); fase = 2; pos = 0;
      }
      rx.lastIndex = pos;
      let m;
      while ((m = rx.exec(acc))) {
        if (m.index + 6 > acc.length) break;   // una etiqueta que quedó partida entre dos trozos se mira con el siguiente
        pos = rx.lastIndex;
        if (m[1]) { if (--prof === 0) return acc.slice(0, m.index); } else prof++;
      }
      pos = Math.max(pos, acc.length - 6);
    }
  } catch { return null; } finally { rd.cancel().catch(() => {}); }
}
async function cgFragmentoRuta(f, id, ctx) {
  const pasada = f < fechaChile(), ttl = pasada ? 86400 : 120;
  const r = (await desdeGitHub(`completa/${f}`, ttl, ctx, rutaEdicion(f, true), ttl)) || (pasada && (await desdeGitHub(`permanente/${f}`, 86400, ctx, rutaPermanente(f), 86400)))
    || (await desdeGitHub(`ediciones/Cofrade-News-${f}.html`, ttl, ctx, null, ttl));
  const nada = () => new Response("", { status: 404, headers: { "Cache-Control": "no-store", ...SEGURIDAD } });
  if (!r || !r.body) return nada();
  const fuente = String(r.headers.get("X-Cn-Fuente") || r.headers.get("X-Cn-Guardado") || "0").replace(/[^\w.-]/g, "").slice(0, 80);
  const clave = new Request(`https://cache.cofrad.es/cgfrag/${f}/${id}/${fuente}`);
  const ya = await caches.default.match(clave);
  if (ya) { r.body.cancel().catch(() => {}); return ya; }
  const html = await cgExtraer(r.body, id);
  if (html == null) return nada();
  const out = new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": `public, max-age=${ttl}`, "X-Robots-Tag": "noindex", ...SEGURIDAD } });
  ctx.waitUntil(caches.default.put(clave, out.clone()));
  return out;
}
// En el navegador: pide el detalle al abrirlo, lo conecta igual que el motor de la edición (plegar cada ley, pestañas por votación,
// páginas de 10, gráfico por partido cuando se ve) y avisa con «cofrade-cg-listo» (el buscador repite la búsqueda; el traductor de
// lo que queda lo traduce solo). El detalle del mes que se ve primero se trae por adelantado, sin dibujarlo, para abrir al instante.
const CG_DIFERIDO_CSS = `<style>.cg-cargando{display:flex;gap:8px;justify-content:center;align-items:center;min-height:120px;margin:0}
.cg-cargando i{width:9px;height:9px;border-radius:50%;background:#B8892B;opacity:.35;animation:cgPunto 1s infinite ease-in-out}
.cg-cargando i:nth-child(2){animation-delay:.15s}.cg-cargando i:nth-child(3){animation-delay:.3s}
@keyframes cgPunto{50%{opacity:1;transform:translateY(-3px)}}@media (prefers-reduced-motion:reduce){.cg-cargando i{animation:none;opacity:.7}}
.cg-cargando.cg-error{font:600 14px/1.4 var(--sans,system-ui,sans-serif);color:#5B6573}.cg-cargando.cg-error button{margin-left:8px;min-height:40px;padding:0 14px;border-radius:999px;border:1.5px solid #D9C9A3;background:#fff;color:#0B1F3A;font:inherit;cursor:pointer}</style>`;
const CG_DIFERIDO_JS = `<script>(function(){var D=document,F=(location.pathname.match(/\\/edicion\\/(\\d{4}-\\d{2}-\\d{2})/)||[])[1];if(!F||window.__cnCg)return;
var T={},P={},each=function(l,f){[].forEach.call(l,f)};
function pedir(id){if(T[id]!=null)return Promise.resolve(T[id]);if(P[id])return P[id];
 P[id]=fetch('/edicion/'+F+'/cg/'+id,{credentials:'same-origin'}).then(function(r){if(!r.ok)throw new Error(r.status);return r.text()}).then(function(h){T[id]=h;return h}).catch(function(e){P[id]=null;throw e});return P[id]}
function conectar(inn){var Pn=window.__leyPoner,El=window.__leyElegir;
 if(Pn&&El)each(inn.querySelectorAll('.ley.plegable'),function(c){var b=c.querySelector('.ley-tog');if(!b)return;b.hidden=false;Pn(c,false);
  b.addEventListener('click',function(){Pn(c,c.classList.contains('cerrada'))});
  each(c.querySelectorAll('.ley-vt'),function(t){t.addEventListener('click',function(){El(c,t.dataset.v)})});
  each(c.querySelectorAll('.lvv-b[data-v]'),function(t){t.addEventListener('click',function(){Pn(c,true);El(c,t.dataset.v);
   var p=c.querySelector('.ley-vp[data-v="'+t.dataset.v+'"]');if(p)setTimeout(function(){p.scrollIntoView({block:'nearest',behavior:'smooth'})},60)})})});
 each(inn.querySelectorAll('.cg-pag'),function(b){b.addEventListener('click',function(){var pn=b.closest('.cg-panel');if(!pn)return;var k=b.dataset.p;
  each(pn.querySelectorAll('.cg-pag'),function(x){x.setAttribute('aria-pressed',x.dataset.p===k)});
  each(pn.querySelectorAll('.cg-pagina'),function(g){var on=g.dataset.p===k;g.classList.toggle('activa',on);
   if(on&&window.echarts)each(g.querySelectorAll('.chart'),function(c){var h=echarts.getInstanceByDom(c);if(h)h.resize()})});
  if(b.closest('.cg-pags.abajo')){var t=pn.querySelector('.cg-pags');if(t)t.scrollIntoView({behavior:'smooth',block:'start'})}})});
 var ids={};each(inn.querySelectorAll('.chart[id]'),function(c){ids[c.id]=1});
 if(window.__cnLeyF)(window.__LY||[]).forEach(function(l,li){if(ids[l.id])try{window.__cnLeyF(l,li)}catch(e){}})}
// «APROBADO» y «RECHAZADO» quedaban en español en los 4 idiomas (también antes de la regla 486): se cambian aquí y vuelven al español
var CH={APROBADO:{en:'APPROVED',pt:'APROVADO',fr:'ADOPTÉ',de:'ANGENOMMEN'},RECHAZADO:{en:'REJECTED',pt:'REJEITADO',fr:'REJETÉ',de:'ABGELEHNT'}};
function chips(r){var l=(D.documentElement.lang||'es').slice(0,2);each(r.querySelectorAll('#cgw .chip-res,.cg-det-in .chip-res'),function(c){var o=c.getAttribute('data-cg-es')||c.textContent.trim();if(!CH[o])return;
 if(!c.hasAttribute('data-cg-es')){c.setAttribute('data-cg-es',o);c.setAttribute('data-no-tr','');c.setAttribute('translate','no')}var t=l==='es'?o:(CH[o][l]||o);if(c.textContent!==t)c.textContent=t})}
try{new MutationObserver(function(){chips(D)}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}D.addEventListener('cofrade-idioma',function(){setTimeout(function(){chips(D)},0)});
function poner(inn,h){var id=inn.getAttribute('data-cg-lazy');if(!id)return false;inn.removeAttribute('data-cg-lazy');inn.removeAttribute('aria-busy');
 inn.innerHTML=h;try{conectar(inn)}catch(e){window.__cnErr=e}try{chips(inn)}catch(e){}try{D.dispatchEvent(new CustomEvent('cofrade-cg-listo',{detail:id}))}catch(e){}return true}
function fallo(inn){var p=inn.querySelector('.cg-cargando');if(!p)return;var es=(D.documentElement.lang||'es').slice(0,2),M={es:['No se pudieron cargar las votaciones.','Reintentar'],en:['The votes could not be loaded.','Try again'],pt:['Não foi possível carregar as votações.','Tentar de novo'],fr:['Impossible de charger les votes.','Réessayer'],de:['Die Abstimmungen konnten nicht geladen werden.','Erneut versuchen']},m=M[es]||M.es;
 p.className='cg-cargando cg-error';p.textContent=m[0];var b=D.createElement('button');b.type='button';b.textContent=m[1];p.appendChild(b);
 b.addEventListener('click',function(){p.className='cg-cargando';p.innerHTML='<i></i><i></i><i></i>';cargar(inn)})}
function cargar(inn){var id=inn&&inn.getAttribute('data-cg-lazy');if(!id)return Promise.resolve(false);
 return pedir(id).then(function(h){return poner(inn,h)},function(){fallo(inn);return false})}
function deDet(d){return d&&d.querySelector('.cg-det-in[data-cg-lazy]')}
// sincrónico si ya llegó (la voz arma su lectura de una vez); si no, false
window.__cnCgPoner=function(inn){var id=inn&&inn.getAttribute('data-cg-lazy');return !!(id&&T[id]!=null&&poner(inn,T[id]))};
window.__cnCgCargar=cargar;window.__cnCg=1;
D.addEventListener('click',function(e){var b=e.target&&e.target.closest&&e.target.closest('.cg-tog');if(!b)return;var inn=deDet(D.getElementById(b.getAttribute('aria-controls')));if(inn)cargar(inn)},true);
D.addEventListener('focusin',function(e){var x=e.target&&e.target.closest&&e.target.closest('.cn-bq');if(!x)return;var n=x.nextElementSibling,inn=null;
 if(n&&n.classList.contains('cg-tog'))inn=deDet(D.getElementById(n.getAttribute('aria-controls')));else if(x.parentNode&&x.parentNode.matches('.cg-det-in[data-cg-lazy]'))inn=x.parentNode;if(inn)cargar(inn)});
addEventListener('beforeprint',function(){each(D.querySelectorAll('.cg-det-in[data-cg-lazy]'),function(x){window.__cnCgPoner(x)})});
// por adelantado (solo la descarga): el detalle del mes que se ve primero, cuando la página ya está quieta
function antes(){each(D.querySelectorAll('#cgw .cg-mes.activa .cg-det-in[data-cg-lazy]'),function(x){pedir(x.getAttribute('data-cg-lazy')).catch(function(){})})}
var ya=function(){setTimeout(function(){(window.requestIdleCallback||setTimeout)(antes,{timeout:4000})},3000)};
if(D.readyState==='complete')ya();else addEventListener('load',ya);})();</script>`;
