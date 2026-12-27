// ---------- Notas explicativas (regla 618, 27-12-2026) ----------
// Germán, 03:33, con captura de «el Gobierno recurrirá a swaps»: «Recuerda agregar notas explicativas cuando aparecen conceptos que la
// audiencia no conoce, ni tampoco entiende». Cómo funciona, en peras y manzanas:
//  · datos/glosario.json trae cada concepto difícil (swap, riesgo país, puntos básicos, TPM, comisión mixta, El Niño…) explicado en
//    simple en los 5 idiomas, con las formas en que aparece en el texto.
//  · Al abrir la edición, el lector busca esos conceptos en cada noticia. Debajo de la primera noticia de cada sección donde aparece,
//    pone una etiqueta chica «¿Qué es swap?»; al tocarla se abre la explicación ahí mismo y se cierra al tocar de nuevo.
//  · No cambia el texto de la noticia (la voz grabada y las traducciones siguen igual), la voz no lee la nota y el PDF no la imprime.
//    Cambia de idioma junto con la página.
//  · GLOS_ON apagado hasta que Germán apruebe la demo (regla 90): se ve con ?glosario=1 en la dirección.
const GLOS_ON = true;   // 27-12-2026 04:10, Germán: «Publicar notas»
async function glosLeer(ctx) {
  try {
    const r = await desdeGitHub("datos/glosario.json", 900, ctx, null, 600);
    if (!r) return null;
    const d = await r.json();
    if (!d || !Array.isArray(d.terminos)) return null;
    const LG = ["es", "en", "pt", "fr", "de"], cort = (v, n) => String(v || "").trim().slice(0, n);
    const T = d.terminos.filter((x) => x && x.id && x.es && x.es.d).slice(0, 400).map((x) => {
      const o = { id: cort(x.id, 60), cs: !!x.cs, p: !!x.p };   // p: nombre propio, conserva la mayúscula
      for (const l of LG) {
        const e = x[l];
        if (e && e.t && e.d && Array.isArray(e.a)) o[l] = { t: cort(e.t, 60), a: e.a.map((a) => cort(a, 60)).filter((a) => a.length > 1).slice(0, 8), d: cort(e.d, 300) };
      }
      return o;
    });
    return T.length ? T : null;
  } catch (e) { return null; }
}
const GLOS_CSS = `<style id="cnGlosCss">.cn-glos-n{display:block;margin:8px 0 2px;line-height:1.3}.cn-glos-b{display:inline-flex;align-items:center;gap:6px;margin:0 8px 6px 0;padding:5px 12px 5px 8px;min-height:32px;box-sizing:border-box;border:1.5px solid rgba(184,137,43,.6);border-radius:999px;background:#FFFBF0;color:#7A5813;font:600 14px/1.2 var(--sans,system-ui,sans-serif);cursor:pointer;-webkit-tap-highlight-color:transparent;transition:background-color .15s ease}
.cn-glos-b:hover{background:#F5E6BF}.cn-glos-b:focus-visible{outline:3px solid #B8892B;outline-offset:2px}.cn-glos-b i{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:#B8892B;color:#fff;font:700 12px/1 Georgia,serif;font-style:normal}
.cn-glos-b[aria-expanded=true]{background:#F5E6BF}.cn-glos-d{display:block;margin:2px 0 10px;padding:10px 14px;border-left:3px solid #B8892B;border-radius:0 10px 10px 0;background:#FBF4E2;color:#2A3446;font:15px/1.5 var(--sans,system-ui,sans-serif)}.cn-glos-d b{color:#0B1F3A}
.cn-glos-d[hidden]{display:none}html[data-theme=dark] .cn-glos-b{background:transparent;border-color:#E2C27A;color:#E2C27A}html[data-theme=dark] .cn-glos-b i{background:#E2C27A;color:#0B1F3A}html[data-theme=dark] .cn-glos-d{background:rgba(226,194,122,.1);color:#E6EAF2}html[data-theme=dark] .cn-glos-d b{color:#fff}
@media print{.cn-glos-n{display:none!important}}</style>`;
const GLOS_JS = `<script>(function(){if(window.__cnGlos)return;window.__cnGlos=1;var D=document,el=D.getElementById('cnGlosD');if(!el)return;var T=[];try{T=JSON.parse(el.textContent||'[]')}catch(e){return}
var Q={es:'¿Qué es %s?',en:'What is %s?',pt:'O que é %s?',fr:'%s : qu\\u2019est-ce que c\\u2019est ?',de:'Was ist %s?'};
var RX={},pintando=false,tm=null,ult='';
function LG(){var l=(D.documentElement.lang||'es').slice(0,2).toLowerCase();return Q[l]?l:'es'}
function escR(s){return s.replace(/[.*+?^\${}()|[\\]\\\\]/g,'\\\\$&')}
function armar(l){if(RX[l])return RX[l];var M={},ci=[],cs=[];T.forEach(function(x){var e=x[l]||(l==='es'?null:null);if(!e)return;e.a.forEach(function(a){var k=x.cs?a:a.toLowerCase();if(M[k])return;M[k]=x;(x.cs?cs:ci).push(escR(a))})});
var B='(^|[^\\\\p{L}\\\\p{N}])',F='(?![\\\\p{L}\\\\p{N}])',o={M:M,ci:null,cs:null};try{if(ci.length)o.ci=new RegExp(B+'('+ci.sort(function(a,b){return b.length-a.length}).join('|')+')'+F,'giu');if(cs.length)o.cs=new RegExp(B+'('+cs.sort(function(a,b){return b.length-a.length}).join('|')+')'+F,'gu')}catch(e){}RX[l]=o;return o}
var NO='nav,header,footer,script,style,template,noscript,button,select,form,[data-voz="no"],[aria-hidden="true"],.cn-glos-n,#cnIdx,#cnMenu,.cnl-menu,.cnl-lista,#cnIdioma,.fuente,.cn-amp-f';
function bloques(){var L=[].slice.call(D.querySelectorAll('section li, section p'));return L.filter(function(b){if(b.closest(NO))return false;if(b.tagName==='P'&&b.closest('li'))return false;if(b.querySelector('li'))return false;var t=(b.textContent||'').length;return t>=50&&t<=6000})}
function hallar(b,o){var t=b.textContent||'',out=[],vistos={};[o.cs,o.ci].forEach(function(r){if(!r)return;r.lastIndex=0;var m;while((m=r.exec(t))){var x=o.M[r===o.cs?m[2]:m[2].toLowerCase()];if(x&&!vistos[x.id]){vistos[x.id]=1;out.push(x)}if(out.length>=3)break}});return out}
function limpiar(){[].slice.call(D.querySelectorAll('.cn-glos-n')).forEach(function(n){n.parentNode&&n.parentNode.removeChild(n)})}
function pintar(){var l=LG(),o=armar(l);pintando=true;try{limpiar();if(!o.ci&&!o.cs)return;var hecho=new WeakMap();bloques().forEach(function(b){var sec=b.closest('section');var H=hecho.get(sec);if(!H){H={};hecho.set(sec,H)}var xs=hallar(b,o).filter(function(x){return !H[x.id]}).slice(0,3);if(!xs.length)return;
var n=D.createElement('span');n.className='cn-glos-n';n.setAttribute('data-voz','no');n.setAttribute('data-no-tr','');n.setAttribute('data-no-resto','');n.setAttribute('translate','no');
xs.forEach(function(x,i){H[x.id]=1;var e=x[l],id='cnGl-'+x.id+'-'+Math.random().toString(36).slice(2,7);var bt=D.createElement('button');bt.type='button';bt.className='cn-glos-b';bt.setAttribute('aria-expanded','false');bt.setAttribute('aria-controls',id);bt.innerHTML='<i aria-hidden="true">i</i>';var nom=(x.cs||x.p||l==='de'||l==='fr')?e.t:e.t.charAt(0).toLowerCase()+e.t.slice(1);bt.appendChild(D.createTextNode(Q[l].replace('%s',nom)));n.appendChild(bt)});
xs.forEach(function(x){var e=x[l],bt=n.querySelector('[aria-controls^="cnGl-'+x.id+'-"]');var d=D.createElement('span');d.className='cn-glos-d';d.id=bt.getAttribute('aria-controls');d.hidden=true;var s=D.createElement('b');s.textContent=e.t+': ';d.appendChild(s);d.appendChild(D.createTextNode(e.d));n.appendChild(d);bt.addEventListener('click',function(ev){ev.preventDefault();ev.stopPropagation();var ab=bt.getAttribute('aria-expanded')==='true';bt.setAttribute('aria-expanded',ab?'false':'true');d.hidden=ab})});
b.appendChild(n)})}finally{pintando=false;ult=l}}
function luego(ms){clearTimeout(tm);tm=setTimeout(pintar,ms)}
function arrancar(){luego(1200);D.addEventListener('cofrade-idioma',function(){[400,1800,4500].forEach(function(t){setTimeout(pintar,t)})});D.addEventListener('cofrade-idioma-listo',function(){luego(300)});
try{new MutationObserver(function(){if(LG()!==ult)luego(600)}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
try{new MutationObserver(function(R){if(pintando)return;for(var i=0;i<R.length;i++){var r=R[i],t=r.target;if(t&&t.closest&&t.closest('.cn-glos-n'))continue;var ok=false;[].forEach.call(r.addedNodes,function(n){if(n.nodeType===1&&!(n.classList&&n.classList.contains('cn-glos-n'))&&(n.matches&&(n.matches('section,li,p')||n.querySelector('li,p'))))ok=true});if(ok){luego(2500);return}}}).observe(D.body,{childList:true,subtree:true})}catch(e){}}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',arrancar);else arrancar()})()</script>`;
function glosario(T, activo) {   // sin datos o apagado no agrega nada
  if (!activo || !T || !T.length) return "";
  return `<script type="application/json" id="cnGlosD">${JSON.stringify(T).replace(/</g, "\\u003c")}</script>` + GLOS_CSS + GLOS_JS;
}
