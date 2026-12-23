// Regla 513 (22-12-2026, Germán 01:33: «Aquí solo aparecen las publicaciones del día 20 y 21 de diciembre, pero faltan las publicaciones de
// los días anteriores» y 01:35: «Sólo conservar los botones de búsqueda de "arriba", y eliminar los de "abajo" por estar duplicados»).
// herramientas/ciencia_archivo.py (GitHub, 2 veces al día) guarda en datos/ciencia-archivo.json las fichas que cada edición de los últimos
// 21 días mostró como «Hoy» en Ciencia y en Astronomía. Aquí el sitio (/ciencia-archivo.json) suma a la edición los días que le faltan,
// con su botón (en orden, del más nuevo al más antiguo) y su página; si la edición salió sin ningún día anterior, arma el paginador.
// Ninguna ficha se repite con lo que la edición ya muestra. Los botones de día de abajo se ocultan (quedan los de arriba).
const CA_RAW = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/datos/ciencia-archivo.json";
async function cienciaArchivoJson() {
  const r = await fetch(CA_RAW, { cf: { cacheTtl: 900, cacheEverything: true } });
  return new Response(r.ok ? r.body : "{}", { status: r.ok ? 200 : 503, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=900" } });
}
const CIENCIA_ARCHIVO_CSS = `<style>.ca-pags.abajo{display:none!important}</style>`;
const CIENCIA_ARCHIVO_JS = `<script>(function(){var D=document;if(window.__cnCa)return;window.__cnCa=1;
var SEM=['Dom','Lun','Mar','Mié','Jue','Vie','Sáb'],SEML=['domingo','lunes','martes','miércoles','jueves','viernes','sábado'],
MES=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
var m=location.pathname.match(/(\\d{4}-\\d{2}-\\d{2})/),ed=m?m[1]:new Date().toLocaleDateString('en-CA',{timeZone:'America/Santiago'});
function fe(s){var p=s.split('-');return new Date(Date.UTC(+p[0],+p[1]-1,+p[2]))}
function etq(s){var d=fe(s);return SEM[d.getUTCDay()]+' '+('0'+d.getUTCDate()).slice(-2)+'-'+('0'+(d.getUTCMonth()+1)).slice(-2)}
function clic(W,b){var k=b.dataset.p;[].forEach.call(W.querySelectorAll('.ca-pag'),function(x){x.setAttribute('aria-pressed',x.dataset.p===k)});
 [].forEach.call(W.querySelectorAll('.ca-pagina'),function(g){g.classList.toggle('activa',g.dataset.p===k)})}
function poner(A){var dias=A&&A.dias||{},lim=new Date(fe(ed).getTime()-21*864e5).toISOString().slice(0,10);
 ['ciencia','astronomia'].forEach(function(sec){var S=D.getElementById(sec);if(!S)return;
  var L=Object.keys(dias).filter(function(f){return f<ed&&f>=lim&&dias[f][sec]&&dias[f][sec].length}).sort().reverse();if(!L.length)return;
  var W=S.querySelector('.ca-hist');
  if(!W){var ini=S.querySelector('h2+p.sub')||S.querySelector('h2');if(!ini)return;W=D.createElement('div');W.className='ca-hist';W.id='caw_'+sec;
   W.innerHTML='<p class="sub ca-hist-ayuda">Hoy y las ediciones anteriores: toca un día para ver lo que publicamos.</p><div class="botones-amb ca-pags" role="group" aria-label="Días anteriores"><button type="button" class="vamb ca-pag" data-p="0" aria-pressed="true">Hoy</button></div><div class="ca-pagina activa" data-p="0"></div>';
   var pg=W.querySelector('.ca-pagina');while(ini.nextSibling&&!(ini.nextSibling.classList&&ini.nextSibling.classList.contains('fuente')))pg.appendChild(ini.nextSibling);
   ini.parentNode.insertBefore(W,ini.nextSibling);var b0=W.querySelector('.ca-pag');b0.addEventListener('click',function(){clic(W,b0)})}
  var nav=W.querySelector('.ca-pags:not(.abajo)');if(!nav)return;
  var ya={},urls={},max=0;[].forEach.call(nav.querySelectorAll('.ca-pag'),function(b){ya[b.textContent.trim()]=1;max=Math.max(max,+b.dataset.p||0)});
  [].forEach.call(W.querySelectorAll('.ca-nota a[href]'),function(a){urls[a.getAttribute('href')]=1});
  var ult=W.querySelectorAll('.ca-pagina');ult=ult[ult.length-1];
  L.forEach(function(f){var lb=etq(f);if(ya[lb])return;var F=dias[f][sec].filter(function(x){return !urls[x.url]});if(!F.length)return;
   F.forEach(function(x){urls[x.url]=1});max++;var d=fe(f),n=F.length,uno=sec==='ciencia'?'avance':'noticia';
   var b=D.createElement('button');b.type='button';b.className='vamb ca-pag';b.dataset.p=String(max);b.dataset.f=f;b.setAttribute('aria-pressed','false');b.textContent=lb;
   b.addEventListener('click',function(){clic(W,b)});nav.appendChild(b);
   var g=D.createElement('div');g.className='ca-pagina';g.dataset.p=String(max);
   g.innerHTML='<p class="sub ca-dia">Publicado el '+SEML[d.getUTCDay()]+' '+d.getUTCDate()+' de '+MES[d.getUTCMonth()]+': '+n+' '+uno+(n!==1?'s':'')+'</p><div class="ca-grid">'+F.map(function(x){return x.html}).join('')+'</div>';
   ult.parentNode.insertBefore(g,ult.nextSibling);ult=g});
  // botones en orden: Hoy y luego del día más nuevo al más antiguo
  var bs=[].slice.call(nav.querySelectorAll('.ca-pag')).filter(function(b){return b.dataset.p!=='0'});
  var cl=function(b){if(b.dataset.f)return b.dataset.f;var q=b.textContent.match(/(\\d{2})-(\\d{2})/);if(!q)return '';var y=+ed.slice(0,4);if(+q[2]>+ed.slice(5,7))y--;return y+'-'+q[2]+'-'+q[1]};
  bs.sort(function(a,b){return cl(a)<cl(b)?1:-1}).forEach(function(b){nav.appendChild(b)});
  // regla 543 (23-12-2026, Germán: «la sección de Astronomía mostrando en una línea las ediciones anteriores... de la misma forma como... Avances en Ciencia»): la fila que crea este módulo no la veía el paginador de la edición (corre antes); ahora se envuelve igual: una línea y flechas ‹ ›
  if(!nav.closest('.pg-wrap'))envolver(nav);avisar(nav.closest('.pg-wrap'))})}
// la flecha › se calcula con la fila ya llena y cuando la fila se ve (antes, sin pantalla, medía cero y quedaba escondida)
function avisar(w){if(!w)return;var r=function(){try{window.dispatchEvent(new Event('resize'))}catch(e){}};setTimeout(r,0);setTimeout(r,600);if('IntersectionObserver' in window){var o=new IntersectionObserver(function(e){if(e.some(function(x){return x.isIntersecting})){o.disconnect();r()}});o.observe(w)}}
function envolver(g){var w=D.createElement('div');w.className='pg-wrap';g.parentNode.insertBefore(w,g);
 var a=D.createElement('button');a.type='button';a.className='pg-flecha pg-ant';a.setAttribute('aria-label','Página anterior');a.textContent='‹';
 var z=D.createElement('button');z.type='button';z.className='pg-flecha pg-sig';z.setAttribute('aria-label','Página siguiente');z.textContent='›';
 w.appendChild(a);w.appendChild(g);w.appendChild(z);g.classList.add('pg-linea');
 var bs=function(){return [].slice.call(g.querySelectorAll('button'))},act=function(){var L=bs();for(var i=0;i<L.length;i++)if(L[i].getAttribute('aria-pressed')==='true')return i;return 0};
 var ir=function(d){var L=bs(),j=Math.max(0,Math.min(L.length-1,act()+d));if(L[j])L[j].click()};
 a.addEventListener('click',function(){ir(-1)});z.addEventListener('click',function(){ir(1)});
 var upd=function(){var L=bs(),i=act(),u=L[L.length-1],cabe=!u||(u.offsetLeft+u.offsetWidth-L[0].offsetLeft)<=w.clientWidth-4;if(cabe)g.scrollLeft=0;
  a.hidden=cabe||i<=0;z.hidden=cabe||i>=L.length-1;var b=L[i];if(b&&!cabe){var x=b.offsetLeft-g.offsetLeft-(g.clientWidth-b.offsetWidth)/2;g.scrollTo({left:Math.max(0,x),behavior:'smooth'})}};
 g._cnUpd=upd;g.addEventListener('click',function(){setTimeout(upd,0)});window.addEventListener('resize',upd);if(window.ResizeObserver)new ResizeObserver(upd).observe(g);upd()}
var hecho=0;function ir(){if(hecho)return;hecho=1;fetch('/ciencia-archivo.json').then(function(r){return r.ok?r.json():null}).then(function(A){if(A)poner(A);window.__cnCaListo=1}).catch(function(){window.__cnCaListo=1})}
var S=D.getElementById('ciencia')||D.getElementById('astronomia');if(!S)return;
if('IntersectionObserver' in window){var io=new IntersectionObserver(function(e){if(e.some(function(x){return x.isIntersecting})){io.disconnect();ir()}},{rootMargin:'1500px 0px'});
 ['ciencia','astronomia'].forEach(function(k){var e=D.getElementById(k);if(e)io.observe(e)})}else ir();
setTimeout(ir,15000)})();</script>`;
