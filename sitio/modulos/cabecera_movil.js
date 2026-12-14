// 12-12-2026 (regla 250, Germán: «procura que siempre aparezca en cada dispositivo móvil en una línea, el título (Cofrade News) y los
// botones (imprimir, compartir, traducir y cambiar color)… ajustarás siempre el tamaño, dependiendo el tamaño de la pantalla»).
// En celulares (hasta 699 px) el título y la fila de botones nunca se parten: el CSS los deja en una línea con tamaños fluidos y un
// ajuste fino en el navegador achica letra y relleno solo lo necesario para que quepan, en cualquier pantalla, fuente e idioma.
// Regla 327 (14-12-2026, Germán: «muestra el botón del PDF distinto, en el formato antiguo, y después de 5 segundos recién corrige el
// formato»). La fila de botones definitiva (PDF corto, Escuchar el día, idiomas, compartir) la arman scripts que corren al final de una página
// de 9 MB. Mientras tanto la fila queda reservada (mismo alto) pero invisible, y aparece de una vez cuando está lista; si algo fallara,
// aparece sola a los 6 segundos. Así nunca se ve el formato antiguo.
const CAB_MOVIL_CSS = `<style id="cnCabMovil">header.cabecera .acciones:not(.cn-acc-lista){visibility:hidden;animation:cnAccVer 0s 6s forwards}
@keyframes cnAccVer{to{visibility:visible}}
@media (max-width:699px){
header.cabecera{grid-template-columns:minmax(0,1fr)!important;max-width:100%}
header.cabecera>*,header.cabecera .marca{min-width:0;max-width:100%}
header.cabecera .titulos{min-width:0;flex:1 1 auto}
header.cabecera h1{white-space:nowrap;overflow:visible;letter-spacing:-.01em;font-size:clamp(24px,9.6vw,46px);line-height:1.05}
header.cabecera .acciones{display:flex!important;flex-wrap:nowrap!important;align-items:center;gap:clamp(4px,1.6vw,10px);width:100%;max-width:100%;box-sizing:border-box}
header.cabecera .acciones>*{flex:0 1 auto;min-width:0;margin:0!important;white-space:nowrap;box-sizing:border-box}
header.cabecera .acciones.cn-cab-corto{justify-content:space-between}
header.cabecera .acciones.cn-cab-corto #btnPdf,header.cabecera .acciones.cn-cab-corto #btnTema{font-size:0!important;letter-spacing:0}
header.cabecera .acciones.cn-cab-corto #btnPdf::before{content:"\\2193\\00a0PDF";font-size:13px;font-weight:600}
header.cabecera .acciones.cn-cab-corto #btnTema::before{content:"\\263E";font-size:19px;line-height:1}
html[data-theme="dark"] header.cabecera .acciones.cn-cab-corto #btnTema::before{content:"\\2600"}
header.cabecera .acciones button:not(.cmp-b):not([hidden]){font-size:clamp(12px,3.7vw,16px);padding-left:clamp(8px,2.8vw,18px);padding-right:clamp(8px,2.8vw,18px);min-height:44px}
}</style>`;
const CAB_MOVIL_JS = `<script>(function(){if(window.__cnCab)return;window.__cnCab=1;
var mq=window.matchMedia("(max-width:699px)");
function cabe(el){return el.scrollWidth<=el.clientWidth+1}
function ajustar(){var h=document.querySelector("header.cabecera h1"),a=document.querySelector("header.cabecera .acciones");
[h,a].forEach(function(e){if(e)e.style.removeProperty("font-size")});
if(a)a.classList.remove("cn-cab-corto");if(a)[].forEach.call(a.querySelectorAll("button"),function(b){b.style.removeProperty("font-size");b.style.removeProperty("padding-left");b.style.removeProperty("padding-right")});
if(!mq.matches)return;
if(h){var t=h.parentNode,fs=parseFloat(getComputedStyle(h).fontSize),n=0;
 while(n++<40&&fs>16&&(h.scrollWidth>t.clientWidth+1||h.getBoundingClientRect().right>document.documentElement.clientWidth-4)){fs-=1;h.style.fontSize=fs+"px"}}
if(a){var bs=[].filter.call(a.querySelectorAll("button"),function(b){return !b.classList.contains("cmp-b")&&b.offsetParent&&b.getBoundingClientRect().height>20}),k=0;
 while(k++<30&&!cabe(a)&&bs.length){var ok=false;bs.forEach(function(b){var cs=getComputedStyle(b),f=parseFloat(cs.fontSize),p=parseFloat(cs.paddingLeft);
  if(p>6){b.style.paddingLeft=b.style.paddingRight=(p-1)+"px";ok=true}if(f>11){b.style.fontSize=(f-.5)+"px";ok=true}});if(!ok)break}
 if(!cabe(a)){a.classList.add("cn-cab-corto")}}}
var t;function luego(){clearTimeout(t);t=setTimeout(ajustar,60)}
ajustar();window.addEventListener("resize",luego);window.addEventListener("orientationchange",luego);
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(ajustar);
try{new MutationObserver(luego).observe(document.documentElement,{attributes:true,attributeFilter:["lang","data-theme"]});var a=document.querySelector("header.cabecera .acciones");if(a)new MutationObserver(luego).observe(a,{childList:true,subtree:true,characterData:true})}catch(e){}
setTimeout(ajustar,400);setTimeout(ajustar,1500);
var t0=Date.now();(function lista(){var a=document.querySelector("header.cabecera .acciones");if(!a)return;
 if((document.getElementById("btnDia")&&document.getElementById("cnLangs"))||Date.now()-t0>6000){ajustar();a.classList.add("cn-acc-lista");return}
 setTimeout(lista,100)})()})()</script>`;
