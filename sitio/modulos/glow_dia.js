// ---------- Brillo diario en «Resumen» y «Podcast» (regla 620, 27-12-2026) ----------
// Regla 751 (02-01-2027): el brillo va en secuencia Resumen, Escuchar, Podcast (1,4 s cada uno, ciclo de 4,2 s), sincronizado con
// un reloj común (retraso negativo) aunque los botones aparezcan en momentos distintos.
// Regla 754 (02-01-2027, 08:41): el botón ya abierto hoy NO se apaga (se veía como un error en la secuencia): sigue en la secuencia con un
// brillo plateado más tenue (cn-glow-visto); al día siguiente vuelve al dorado.
// Germán, 03:51: «En el "Índice" [...] debes aplicar un "efecto Glow" a los botones de "Resumen" y "Podcast" hasta que el suscriptor (o
// lector) haya clickeado en ellos [...] una vez al día. El propósito [...] es captar la atención del lector para que ingrese ahí al menos
// una vez cada día». En peras y manzanas:
//  · Cada botón brilla con un halo dorado que late suave, hasta que el lector lo toca (con el dedo, el mouse o el teclado).
//  · Al tocarlo, ese botón deja de brillar por el resto del día (hora de Chile); al día siguiente vuelve a brillar. Cada botón por separado.
//  · Se recuerda en el mismo navegador (localStorage). Si el lector pidió menos movimiento en su teléfono, el halo queda quieto.
//  · Solo es un borde de luz: no mueve nada de lugar ni cambia el tamaño de los botones.
const GLOW_DIA = `<style id="cnGlowDiaCss">@keyframes cnGlowDia{0%,100%{box-shadow:0 0 0 1px rgba(201,161,74,.55),0 0 6px 1px rgba(226,190,106,.35)}50%{box-shadow:0 0 0 2px rgba(226,190,106,.95),0 0 18px 5px rgba(226,190,106,.6)}}
@keyframes cnGlowSec{0%,40%,100%{box-shadow:0 0 0 1px rgba(201,161,74,.45),0 0 4px 0 rgba(226,190,106,.25)}14%,22%{box-shadow:0 0 0 2px rgba(226,190,106,.98),0 0 22px 6px rgba(226,190,106,.7)}}
#cnMenu .cn-glow-dia{animation:cnGlowSec 4.2s ease-in-out infinite;border-color:#E2BE6A!important}
@keyframes cnGlowSecGris{0%,40%,100%{box-shadow:0 0 0 1px rgba(150,160,175,.4),0 0 4px 0 rgba(170,180,195,.2)}14%,22%{box-shadow:0 0 0 2px rgba(168,178,192,.85),0 0 16px 4px rgba(176,186,200,.5)}}
#cnMenu .cn-glow-dia.cn-glow-visto{animation-name:cnGlowSecGris;border-color:#B4BCC8!important}
@media (prefers-reduced-motion:reduce){#cnMenu .cn-glow-dia{animation:none;box-shadow:0 0 0 2px rgba(226,190,106,.95),0 0 12px 3px rgba(226,190,106,.5)}#cnMenu .cn-glow-dia.cn-glow-visto{box-shadow:0 0 0 2px rgba(168,178,192,.8),0 0 10px 2px rgba(176,186,200,.4)}}
@media print{#cnMenu .cn-glow-dia{animation:none;box-shadow:none}}</style>
<script>(function(){if(window.__cnGlowDia)return;window.__cnGlowDia=1;var D=document,K={res:'cn-visto-resumen',esc:'cn-visto-escuchar',pod:'cn-visto-podcast'},P=4200,OFF={res:0,esc:1400,pod:2800};
function hoy(){try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())}catch(e){return new Date().toISOString().slice(0,10)}}
function lee(k){try{return localStorage.getItem(k)}catch(e){return null}}function pone(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function tipo(b){if(!b||!b.classList||!b.closest('#cnMenu .cn-rap'))return null;if(b.classList.contains('cn-pod-btn'))return b.classList.contains('cn-res-btn')?'res':(b.getAttribute('aria-controls')==='cnPod'?'pod':null);var m=b.parentNode;return m&&m.classList&&m.classList.contains('cn-voz-m')&&!m.classList.contains('cn-radio-m')?'esc':null}
function botones(){return D.querySelectorAll('#cnMenu .cn-rap .cn-pod-btn,#cnMenu .cn-rap .cn-voz-m>button')}
function marcar(){var h=hoy();[].forEach.call(botones(),function(b){var t=tipo(b);if(!t)return;var on=true,visto=lee(K[t])===h;b.classList.toggle('cn-glow-visto',visto);if(!b.classList.contains('cn-glow-dia')){var now=(window.performance&&performance.now)?performance.now():Date.now();b.style.animationDelay=((OFF[t]-(now%P))/1000).toFixed(3)+'s'}b.classList.toggle('cn-glow-dia',on)})}
D.addEventListener('click',function(e){var b=e.target&&e.target.closest?e.target.closest('#cnMenu .cn-rap .cn-pod-btn,#cnMenu .cn-rap .cn-voz-m>button'):null,t=tipo(b);if(!t)return;pone(K[t],hoy());if(!b.classList.contains('cn-glow-visto')){b.classList.add('cn-glow-visto');var now=(window.performance&&performance.now)?performance.now():Date.now();b.style.animationDelay=((OFF[t]-(now%P))/1000).toFixed(3)+'s'}},true);
var n=0,iv=setInterval(function(){marcar();if(++n>=40)clearInterval(iv)},750);
try{new MutationObserver(function(R){for(var i=0;i<R.length;i++)if(R[i].addedNodes.length){marcar();return}}).observe(D.body,{childList:true,subtree:true})}catch(e){}
D.addEventListener('visibilitychange',function(){if(!D.hidden)marcar()})})()</script>`;
