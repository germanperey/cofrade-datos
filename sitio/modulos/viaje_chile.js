// 23-12-2026 (regla 537, Germán): carrusel «Recorrido por Chile» bajo el encabezado de la edición (o bajo el aviso de marejadas si
// lo hay), con 15 imágenes de norte a sur y Rapa Nui al final, 7 s cada una (desde el 23-12, 05:15; antes 5 s), orillas difuminadas, foto que entra fundiéndose sobre la
// anterior, el agua del mar, lagos y ríos se mueve (WebGL, solo donde dice la máscara -agua.png) (la foto que entra se funde sobre la que sale, que queda entera, sin que se vea el fondo; la vecina solo se ve mientras se desliza) y el nombre arriba a la izquierda (cápsula azul marino, letra del sistema, contraste 7,1:1). Imágenes en sitio/viaje/
// (900 y 1800 px de ancho), servidas en /viaje/ con un año de caché: al cambiarlas, subir VIAJE_V. Solo en las ediciones entre
// VIAJE_DESDE y VIAJE_HASTA (piloto en la del 22-12; para dejarlo fijo basta correr VIAJE_HASTA).
const VIAJE_V = "2";   // 24-12-2026 (regla 557): mapa del agua de Puerto Montt sin mover los postes
const VIAJE_DESDE = "2026-12-22", VIAJE_HASTA = "9999-12-31";   // 23-12-2026, 04:27: Germán lo deja definitivo para todas las ediciones
const VIAJE_LISTA = [{"a":"01-arica","n":"Morro de Arica","y":37,"w":1},{"a":"02-iquique","n":"Playa Cavancha de Iquique","y":64,"w":1},{"a":"03-antofagasta","n":"Portada de Antofagasta","y":71,"w":1},{"a":"04-valle-de-la-luna","n":"Valle de la Luna en San Pedro de Atacama","y":50},{"a":"05-la-serena","n":"Faro Monumental de La Serena","y":82,"w":1},{"a":"06-vina-del-mar","n":"Reloj de Flores de Viña del Mar","y":64,"w":1},{"a":"07-santiago","n":"Cerro San Cristóbal de Santiago","y":64},{"a":"08-talcahuano","n":"Monitor Huáscar en Talcahuano","y":70,"w":1},{"a":"09-villarrica","n":"Lago y Volcán Villarrica","y":55,"w":1},{"a":"10-valdivia","n":"Río Calle-Calle de Valdivia","y":71,"w":1},{"a":"11-puerto-montt","n":"Sentados frente al Mar de Puerto Montt","y":82,"w":1},{"a":"12-punta-arenas","n":"Costanera en Punta Arenas","y":82,"w":1},{"a":"13-torres-del-paine","n":"Torres del Paine","y":28,"w":1},{"a":"14-antartica","n":"Base Presidente Eduardo Frei en Antártica","y":76,"w":1},{"a":"15-rapa-nui","n":"Isla de Pascua Rapa Nui","y":82,"w":1}];
const VIAJE_ARCHIVO = /^\/viaje\/(\d{2}-[a-z-]+-(?:(?:900|1800)\.webp|agua\.png))$/;   // las -agua.png dicen dónde hay agua (herramientas/viaje_mascaras_agua.py)
const VIAJE_CSS = String.raw`<style>
.cn-viaje{--o:30%;--f:22%;--g:7%;--fl:22%;position:relative;margin:clamp(14px,2vw,22px) 0 clamp(22px,2.6vw,30px)}
.cv-v{position:relative;overflow:hidden;aspect-ratio:2.887/1;-webkit-mask-image:linear-gradient(90deg,rgba(0,0,0,0) calc(var(--f)*0),rgba(0,0,0,0.009) calc(var(--f)*0.1),rgba(0,0,0,0.058) calc(var(--f)*0.2),rgba(0,0,0,0.163) calc(var(--f)*0.3),rgba(0,0,0,0.317) calc(var(--f)*0.4),rgba(0,0,0,0.5) calc(var(--f)*0.5),rgba(0,0,0,0.683) calc(var(--f)*0.6),rgba(0,0,0,0.837) calc(var(--f)*0.7),rgba(0,0,0,0.942) calc(var(--f)*0.8),rgba(0,0,0,0.991) calc(var(--f)*0.9),#000 var(--f),#000 calc(100% - var(--f)),rgba(0,0,0,0.991) calc(100% - var(--f)*0.9),rgba(0,0,0,0.942) calc(100% - var(--f)*0.8),rgba(0,0,0,0.837) calc(100% - var(--f)*0.7),rgba(0,0,0,0.683) calc(100% - var(--f)*0.6),rgba(0,0,0,0.5) calc(100% - var(--f)*0.5),rgba(0,0,0,0.317) calc(100% - var(--f)*0.4),rgba(0,0,0,0.163) calc(100% - var(--f)*0.3),rgba(0,0,0,0.058) calc(100% - var(--f)*0.2),rgba(0,0,0,0.009) calc(100% - var(--f)*0.1),rgba(0,0,0,0) calc(100% - var(--f)*0)),linear-gradient(180deg,rgba(0,0,0,0) calc(var(--g)*0),rgba(0,0,0,0.1) calc(var(--g)*0.25),rgba(0,0,0,0.5) calc(var(--g)*0.5),rgba(0,0,0,0.9) calc(var(--g)*0.75),#000 var(--g),#000 calc(100% - var(--g)),rgba(0,0,0,0.9) calc(100% - var(--g)*0.75),rgba(0,0,0,0.5) calc(100% - var(--g)*0.5),rgba(0,0,0,0.1) calc(100% - var(--g)*0.25),rgba(0,0,0,0) calc(100% - var(--g)*0));-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,rgba(0,0,0,0) calc(var(--f)*0),rgba(0,0,0,0.009) calc(var(--f)*0.1),rgba(0,0,0,0.058) calc(var(--f)*0.2),rgba(0,0,0,0.163) calc(var(--f)*0.3),rgba(0,0,0,0.317) calc(var(--f)*0.4),rgba(0,0,0,0.5) calc(var(--f)*0.5),rgba(0,0,0,0.683) calc(var(--f)*0.6),rgba(0,0,0,0.837) calc(var(--f)*0.7),rgba(0,0,0,0.942) calc(var(--f)*0.8),rgba(0,0,0,0.991) calc(var(--f)*0.9),#000 var(--f),#000 calc(100% - var(--f)),rgba(0,0,0,0.991) calc(100% - var(--f)*0.9),rgba(0,0,0,0.942) calc(100% - var(--f)*0.8),rgba(0,0,0,0.837) calc(100% - var(--f)*0.7),rgba(0,0,0,0.683) calc(100% - var(--f)*0.6),rgba(0,0,0,0.5) calc(100% - var(--f)*0.5),rgba(0,0,0,0.317) calc(100% - var(--f)*0.4),rgba(0,0,0,0.163) calc(100% - var(--f)*0.3),rgba(0,0,0,0.058) calc(100% - var(--f)*0.2),rgba(0,0,0,0.009) calc(100% - var(--f)*0.1),rgba(0,0,0,0) calc(100% - var(--f)*0)),linear-gradient(180deg,rgba(0,0,0,0) calc(var(--g)*0),rgba(0,0,0,0.1) calc(var(--g)*0.25),rgba(0,0,0,0.5) calc(var(--g)*0.5),rgba(0,0,0,0.9) calc(var(--g)*0.75),#000 var(--g),#000 calc(100% - var(--g)),rgba(0,0,0,0.9) calc(100% - var(--g)*0.75),rgba(0,0,0,0.5) calc(100% - var(--g)*0.5),rgba(0,0,0,0.1) calc(100% - var(--g)*0.25),rgba(0,0,0,0) calc(100% - var(--g)*0));mask-composite:intersect}
.cv-t{display:flex;height:100%;transition:transform 1.6s cubic-bezier(.65,0,.35,1);will-change:transform}
.cv-s{position:relative;flex:0 0 100%;margin:0 0 0 calc(-1 * var(--o));height:100%;overflow:hidden;--r:0%;-webkit-mask-image:linear-gradient(90deg,transparent 0,rgba(0,0,0,.16) calc(var(--r)*.25),rgba(0,0,0,.5) calc(var(--r)*.5),rgba(0,0,0,.84) calc(var(--r)*.75),#000 var(--r));mask-image:linear-gradient(90deg,transparent 0,rgba(0,0,0,.16) calc(var(--r)*.25),rgba(0,0,0,.5) calc(var(--r)*.5),rgba(0,0,0,.84) calc(var(--r)*.75),#000 var(--r))}
.cv-s:first-child{margin-left:0}
@property --r{syntax:'<percentage>';inherits:false;initial-value:0%}
.cv-s{opacity:0;transition:opacity .6s ease,--r .9s ease}.cv-s.vis{opacity:1}.cv-s.entra{--r:var(--o);transition:opacity .6s ease,--r 0s}
html[data-theme=dark] .cn-viaje{--f:32%;--g:10%}
.cv-z{position:absolute;inset:0;transform:scale(1.02);transition:transform 8.6s ease-out}
.cv-z img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% var(--y)}
.cv-agua{position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity .3s}.cv-agua.listo{opacity:1}
.cv-s.on .cv-z{transform:scale(1.07)}
.cv-n{position:absolute;top:clamp(10px,1.5vw,16px);left:calc(var(--fl) - 2%);max-width:calc(100% - 2 * var(--fl) + 4% - 24px);box-sizing:border-box;margin:0;display:inline-flex;align-items:center;gap:8px;padding:7px 14px 7px 11px;border-radius:16px;background:rgba(11,27,51,.80);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);border:1px solid rgba(201,161,74,.55);box-shadow:0 2px 10px rgba(0,0,0,.25);font:600 clamp(13px,1.25vw,15.5px)/1.25 var(--sans,"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif);letter-spacing:.01em;color:#F6E2A8;transition:opacity .5s;pointer-events:none}
.cv-n:before{content:"";width:7px;height:7px;border-radius:50%;background:#C9A14A;flex:0 0 auto}
.cv-n.off{opacity:0}
.cv-b{display:flex;align-items:center;gap:10px;margin:10px auto 0;width:78%;font:500 11.5px var(--sans,system-ui,sans-serif);color:#8A8478}
.cv-l{position:relative;flex:1;display:flex;justify-content:space-between;align-items:center}
.cv-l:before{content:"";position:absolute;left:4px;right:4px;top:50%;height:1px;background:linear-gradient(90deg,#C9A14A55,#C9A14A,#C9A14A55)}
.cv-b button{box-sizing:border-box!important;min-width:0!important;min-height:0!important;margin:0!important;box-shadow:none!important;flex:0 0 auto}
.cv-p{position:relative;width:24px!important;height:24px!important;border:0!important;padding:0!important;border-radius:50%!important;background:none!important;cursor:pointer}
.cv-p:after{content:"";position:absolute;inset:8px;border-radius:50%;background:#fff;border:1.5px solid #C9A14A;transition:transform .4s,background .4s}
.cv-p.on:after{background:#C9A14A;transform:scale(1.35)}
.cv-p:focus-visible{outline:2px solid #C9A14A;outline-offset:1px}
.cv-x{width:28px!important;height:28px!important;padding:0!important;border-radius:50%!important;border:1px solid #C9A14A88!important;background:transparent!important;display:grid;place-items:center;color:#8A6E2E;cursor:pointer;font-size:10px;line-height:1}
@media (max-width:699px){.cn-viaje{--o:22%;--f:15%;--g:6%;--fl:15%}html[data-theme=dark] .cn-viaje{--f:24%;--g:8%}.cv-v{aspect-ratio:2.165/1;}
 .cv-n{font-size:12px;padding:6px 11px 6px 9px;gap:6px;left:calc(var(--fl) - 4%);max-width:calc(100% - 2 * var(--fl) + 16% - 8px)}.cv-n:before{width:6px;height:6px}.cv-b{width:94%;gap:6px}.cv-b .cv-e{display:none}.cv-p{width:18px!important;height:18px!important}.cv-p:after{inset:5px}}
@media print{.cn-viaje{display:none!important}}
@media (prefers-reduced-motion:reduce){.cv-t{transition:none}.cv-z,.cv-s.on .cv-z{transition:none;transform:none}}
</style>`;
const VIAJE_JS = String.raw`<script>(function(){var r=document.getElementById("cnViaje");if(!r)return;var t=r.querySelector(".cv-t"),S=r.querySelectorAll(".cv-s"),P=r.querySelectorAll(".cv-p"),N=r.querySelector(".cv-n"),X=r.querySelector(".cv-x"),
nombres=[].map.call(P,function(b){return b.getAttribute("aria-label")}),n=nombres.length,i=0,pausa=false,sobre=false,suave=!matchMedia("(prefers-reduced-motion: reduce)").matches,tm;
function paso1(){return S[1].offsetLeft-S[0].offsetLeft}
function cargar(k){var im=S[k]&&S[k].querySelector("img[data-srcset]");if(im){im.srcset=im.getAttribute("data-srcset");im.removeAttribute("data-srcset")}}
function pinta(k){[].forEach.call(S,function(s,j){s.classList.toggle("on",j===k||(k===0&&j===n))});[].forEach.call(P,function(b,j){b.classList.toggle("on",j===k);b.setAttribute("aria-current",j===k?"true":"false")});
 N.classList.add("off");setTimeout(function(){N.textContent=nombres[k];N.classList.remove("off")},suave?520:0)}
function solo(k){[].forEach.call(S,function(s,j){s.classList.toggle("vis",j===k)})}
function ir(k,anim){var a=i;i=k;cargar(k);cargar(k+1);cargar(k+2);if(anim&&suave){S[k].classList.add("vis","entra");S[a].classList.add("vis");S[a].classList.remove("entra")}else solo(k);t.style.transition=anim&&suave?"":"none";t.style.transform="translateX("+(-paso1()*k)+"px)";pinta(k%n)}
t.addEventListener("transitionend",function(e){if(e.target!==t)return;if(i===n){S[0].style.transition="none";S[0].classList.add("vis","entra");S[0].offsetWidth;S[0].style.transition="";t.style.transition="none";t.style.transform="translateX(0)";i=0;t.offsetWidth;t.style.transition=""}solo(i);var q=S[i];requestAnimationFrame(function(){requestAnimationFrame(function(){[].forEach.call(S,function(s){if(s!==q||i===n)s.classList.remove("entra")});q.classList.remove("entra")})});AG&&AG.poner(S[i])});
var AG=(function(){if(!suave)return null;var cv=document.createElement("canvas"),gl=null;try{gl=cv.getContext("webgl",{alpha:false,antialias:false,preserveDrawingBuffer:false})}catch(e){}if(!gl)return null;
cv.className="cv-agua";cv.setAttribute("aria-hidden","true");
var vs="attribute vec2 p;varying vec2 v;void main(){v=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0.,1.);}";
var fs="precision mediump float;varying vec2 v;uniform sampler2D T,M;uniform vec2 S,O;uniform float t,a;void main(){vec2 u=v*S+O;float m=texture2D(M,u).r*a;float k=.55+.9*smoothstep(.3,1.,u.y);vec2 d=vec2(sin(u.y*150.+t*1.7)*.0019+sin(u.y*61.-t*1.1+u.x*11.)*.0015,sin(u.x*90.+t*1.3+u.y*38.)*.0023+sin(u.y*210.-t*2.2)*.001)*k*m;vec3 c=texture2D(T,u+d).rgb;gl_FragColor=vec4(c,1.);}";
function sh(ty,src){var s=gl.createShader(ty);gl.shaderSource(s,src);gl.compileShader(s);return s}
var pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))return null;gl.useProgram(pr);
var bf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,bf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);var lp=gl.getAttribLocation(pr,"p");gl.enableVertexAttribArray(lp);gl.vertexAttribPointer(lp,2,gl.FLOAT,false,0,0);
var U={};["T","M","S","O","t","a"].forEach(function(k){U[k]=gl.getUniformLocation(pr,k)});gl.uniform1i(U.T,0);gl.uniform1i(U.M,1);
function tex(u){var x=gl.createTexture();gl.activeTexture(u);gl.bindTexture(gl.TEXTURE_2D,x);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);return x}
var tT=tex(gl.TEXTURE0),tM=tex(gl.TEXTURE1),pide=0,act=null,t0=0,raf=0,vivo=true,iw=1,ih=1,py=.5;
function sube(u,x,im){gl.activeTexture(u);gl.bindTexture(gl.TEXTURE_2D,x);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im)}
function medir(){var z=cv.parentNode;if(!z)return;var W=z.clientWidth,H=z.clientHeight,q=Math.min(window.devicePixelRatio||1,1.5);cv.width=Math.round(W*q);cv.height=Math.round(H*q);gl.viewport(0,0,cv.width,cv.height);var s=Math.max(W/iw,H/ih),dw=iw*s,dh=ih*s,ox=(W-dw)*.5,oy=(H-dh)*py;gl.uniform2f(U.S,W/dw,H/dh);gl.uniform2f(U.O,-ox/dw,-oy/dh)}
function cuadro(ts){raf=0;if(!act)return;var e=(ts-t0)/1000;gl.uniform1f(U.t,e);gl.uniform1f(U.a,Math.min(1,Math.max(0,e/1.5)));gl.drawArrays(gl.TRIANGLE_STRIP,0,4);cv.classList.add("listo");seguir()}
function seguir(){if(act&&!raf&&vivo&&!pausa&&!document.hidden)raf=requestAnimationFrame(cuadro)}
function poner(s){var yo=++pide,z=s.querySelector(".cv-z"),img=z&&z.querySelector("img"),m=s.getAttribute("data-agua");if(raf){cancelAnimationFrame(raf);raf=0}if(!m||!img){act=null;return}
 function listo(){var a=new Image(),k=new Image(),c=0;function fin(){if(++c<2||yo!==pide)return;iw=a.naturalWidth;ih=a.naturalHeight;py=parseFloat(s.style.getPropertyValue("--y"))/100;if(isNaN(py))py=.5;
  cv.classList.remove("listo");act=null;sube(gl.TEXTURE0,tT,a);sube(gl.TEXTURE1,tM,k);z.appendChild(cv);medir();act=s;t0=performance.now();seguir()}a.onload=k.onload=fin;a.src=img.currentSrc||img.src;k.src=m}
 if(img.complete&&img.naturalWidth)listo();else img.addEventListener("load",listo,{once:true})}
addEventListener("resize",function(){if(act)medir()});document.addEventListener("visibilitychange",seguir);
if("IntersectionObserver" in window)new IntersectionObserver(function(es){vivo=es[0].isIntersecting;seguir()}).observe(r);
return {poner:poner,seguir:seguir}})();
addEventListener("resize",function(){t.style.transition="none";t.style.transform="translateX("+(-paso1()*i)+"px)";t.offsetWidth;t.style.transition=""});
function paso(){if(!pausa&&!sobre&&!document.hidden)ir(i+1,true)}
function reloj(){clearInterval(tm);tm=setInterval(paso,7000)}
[].forEach.call(P,function(b,j){b.addEventListener("click",function(){ir(j,true);reloj()})});
X.addEventListener("click",function(){pausa=!pausa;X.textContent=pausa?"\u25B6":"\u275A\u275A";X.setAttribute("aria-label",pausa?"Reanudar el recorrido":"Pausar el recorrido");AG&&AG.seguir()});
r.addEventListener("mouseenter",function(){sobre=true});r.addEventListener("mouseleave",function(){sobre=false});
addEventListener("load",function(){cargar(1);cargar(2)});
N.textContent=nombres[0];solo(0);pinta(0);reloj();AG&&AG.poner(S[0])})();</script>`;
const VIAJE_HTML = (() => {
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
  const src = (a) => `/viaje/${a}-900.webp?v=${VIAJE_V} 900w, /viaje/${a}-1800.webp?v=${VIAJE_V} 1800w`;
  const fig = (x, i, clon) => `<figure class="cv-s"${clon ? ' aria-hidden="true"' : ""} style="--y:${x.y}%"${x.w ? ` data-agua="/viaje/${x.a}-agua.png?v=${VIAJE_V}"` : ""}><div class="cv-z"><img alt="${clon ? "" : esc(x.n)}" width="1800" height="1013" `
    + (i === 0 && !clon ? `srcset="${src(x.a)}" fetchpriority="high"` : `data-srcset="${src(x.a)}"`) + ` sizes="(max-width:700px) 100vw, 1060px" decoding="async"></div></figure>`;
  return VIAJE_CSS + `<div class="cn-viaje" id="cnViaje" role="region" aria-roledescription="carrusel" aria-label="Recorrido por Chile, de Arica a Rapa Nui">`
    + `<div class="cv-v"><div class="cv-t">${VIAJE_LISTA.map((x, i) => fig(x, i, false)).join("")}${fig(VIAJE_LISTA[0], 0, true)}</div></div>`
    + `<p class="cv-n" aria-live="polite" lang="es"></p><div class="cv-b"><span class="cv-e">Arica</span><div class="cv-l">`
    + VIAJE_LISTA.map((x, i) => `<button type="button" class="cv-p" aria-label="${esc(x.n)}" data-i="${i}"></button>`).join("")
    + `</div><span class="cv-e">Rapa Nui</span><button type="button" class="cv-x" aria-label="Pausar el recorrido">\u275A\u275A</button></div></div>` + VIAJE_JS;
})();
function viajeRew(fecha) {   // va antes de «Lo que mueve la aguja hoy»: debajo del aviso de marejadas si lo hay, o del encabezado si no
  let hecho = false;
  return { element(e) { if (hecho || !(fecha >= VIAJE_DESDE && fecha <= VIAJE_HASTA)) return; hecho = true; e.before(VIAJE_HTML, { html: true }); } };
}
