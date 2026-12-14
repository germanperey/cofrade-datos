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
/* regla 331 (Germán, 11:40 y 11:41): todos los botones de la cabecera con las puntas redondeadas como el interruptor día | noche, y en el
   teléfono repartidos con el mismo espacio a la izquierda, a la derecha y entre cada uno. */
header.cabecera .acciones #btnPdf,header.cabecera .acciones #btnDia{border-radius:22px!important}
@media (max-width:699px){header.cabecera .acciones,header.cabecera .acciones.cn-cab-corto{justify-content:space-evenly!important;gap:0!important}}
/* regla 329 (Germán, 11:28): el botón «Modo oscuro» de la cabecera pasa a ser el interruptor sol | luna del Índice, en azul y blanco.
   Solo CSS: el texto sigue ahí para lectores de pantalla y el mismo botón cambia el tema. La mitad del tema activo va en azul. */
html.cn-v-tema header.cabecera .acciones #btnTema{position:relative;flex:0 0 auto!important;width:92px!important;min-width:92px;height:44px;min-height:44px;padding:0!important;border:1.5px solid #0B1F3A!important;border-radius:22px!important;background:#fff!important;overflow:hidden;font-size:0!important;color:transparent!important;letter-spacing:0}
html.cn-v-tema header.cabecera .acciones #btnTema::before,html.cn-v-tema header.cabecera .acciones #btnTema::after{content:""!important;position:absolute;top:0;bottom:0;width:50%;background-repeat:no-repeat;background-position:center;background-size:21px 21px;font-size:0;transition:background-color .2s ease}
html.cn-v-tema header.cabecera .acciones #btnTema::before{left:0;background-color:#0B1F3A;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23FFFFFF' stroke-width='2.2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='4.2' fill='%23FFFFFF'/%3E%3Cpath d='M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8'/%3E%3C/svg%3E")}
html.cn-v-tema header.cabecera .acciones #btnTema::after{right:0;background-color:#fff;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M20.2 14.6A8.4 8.4 0 0 1 9.4 3.8a8.4 8.4 0 1 0 10.8 10.8z' fill='%230B1F3A'/%3E%3C/svg%3E")}
html.cn-v-tema[data-theme="dark"] header.cabecera .acciones #btnTema{border-color:#fff!important}
html.cn-v-tema[data-theme="dark"] header.cabecera .acciones #btnTema::before{background-color:#fff;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%230B1F3A' stroke-width='2.2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='4.2' fill='%230B1F3A'/%3E%3Cpath d='M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8'/%3E%3C/svg%3E")}
html.cn-v-tema[data-theme="dark"] header.cabecera .acciones #btnTema::after{background-color:#0B1F3A;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M20.2 14.6A8.4 8.4 0 0 1 9.4 3.8a8.4 8.4 0 1 0 10.8 10.8z' fill='%23FFFFFF'/%3E%3C/svg%3E")}
html.cn-v-tema header.cabecera .acciones #btnTema:focus-visible{outline:3px solid #C9A14A;outline-offset:2px}
@media (prefers-reduced-motion:reduce){html.cn-v-tema header.cabecera .acciones #btnTema::before,html.cn-v-tema header.cabecera .acciones #btnTema::after{transition:none}}

#cnLangs{position:relative;display:inline-flex}#cnLangs .cnl-b{min-width:54px;height:42px;padding:0 12px;border-radius:21px;display:inline-flex;align-items:center;gap:6px;justify-content:center;font:800 13px/1 var(--sans,system-ui);letter-spacing:.6px;border:1.5px solid var(--oro,#B8892B);background:transparent;color:var(--tinta,#1b2333)}#cnLangs .cnl-b svg{width:15px;height:15px;flex:none}#btnDia{display:inline-flex;align-items:center;justify-content:center}#btnDia svg{width:22px;height:22px;display:block}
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
const CAB_MOVIL_JS = `<script>(function(){if(window.__cnCab)return;window.__cnCab=1;var TEMA_SW=true;
var mq=window.matchMedia("(max-width:699px)");
function cabe(el){var t=0,n=0;[].forEach.call(el.children,function(c){var w=c.getBoundingClientRect().width;if(w>0){t+=w;n++}});return el.scrollWidth<=el.clientWidth+1&&t+6*(n+1)<=el.clientWidth+1}   /* regla 331: al menos 6 px de aire parejo */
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
/* regla 327 b (Germán, 11:13: «Persiste el problema»): la fila definitiva se arma aquí, apenas existe la cabecera, con los mismos
   botones que antes armaban al final los scripts de Escuchar el día (edicion_resumen.js) e idiomas (idiomas.js); esos scripts ahora los
   adoptan en vez de crearlos. Así la fila aparece completa desde el primer momento, sin hueco ni formato antiguo. */
(function armarYa(){try{var D=document,a=D.querySelector("header.cabecera .acciones"),bp=D.getElementById("btnPdf");
 if(TEMA_SW||/[?&]v=tema\\b/.test(location.search))D.documentElement.classList.add("cn-v-tema");   /* regla 329: DEMO hasta el «publicar» */
 if(!a||!bp)return;
 bp.textContent="\u2193 PDF";bp.setAttribute("translate","no");
 if(!D.getElementById("btnDia")){var bd=D.createElement("button");bd.type="button";bd.id="btnDia";bd.className=bp.className;bd.setAttribute("translate","no");bd.setAttribute("data-temprano","");
  bd.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 5.5h12.5v13a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M16.5 9H20v9.5a2 2 0 0 1-2 2" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M7 9h6.5M7 12.5h6.5M7 16h4" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>';bd.setAttribute("aria-label","Tu día en 10 segundos");bp.parentNode.insertBefore(bd,bp.nextSibling)}
 var vi=D.getElementById("btnIdioma");if(vi&&!D.getElementById("cnLangs")){var L="ES";try{L=String(localStorage.getItem("cofrade-idioma")||D.documentElement.lang||"es").slice(0,2).toUpperCase()}catch(e){}
  if(!/^(ES|EN|PT|FR|DE)$/.test(L))L="ES";var c=D.createElement("div");c.id="cnLangs";c.setAttribute("data-temprano","");c.setAttribute("translate","no");c.setAttribute("data-no-tr","");
  c.innerHTML='<button type="button" class="cnl-b" aria-label="Idioma"><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18\"/></svg><span aria-hidden="true">'+L+'</span></button>';vi.parentNode.insertBefore(c,vi);vi.style.display="none"}
 var cm=D.getElementById("cnCompartir");if(cm)cm.hidden=false;
 ajustar();var d2=D.getElementById("btnDia"),w2=bp.getBoundingClientRect().width;if(d2&&w2>20)d2.style.width=Math.round(w2)+"px";a.classList.add("cn-acc-lista")}catch(e){var x=document.querySelector("header.cabecera .acciones");if(x)x.classList.add("cn-acc-lista")}})();
var t0=Date.now();(function lista(){var a=document.querySelector("header.cabecera .acciones");if(!a)return;
 if((document.getElementById("btnDia")&&document.getElementById("cnLangs"))||Date.now()-t0>6000){ajustar();a.classList.add("cn-acc-lista");return}
 setTimeout(lista,100)})()})()</script>`;
