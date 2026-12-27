// ---------- Brillo diario en «Resumen» y «Podcast» (regla 620, 27-12-2026) ----------
// Germán, 03:51: «En el "Índice" [...] debes aplicar un "efecto Glow" a los botones de "Resumen" y "Podcast" hasta que el suscriptor (o
// lector) haya clickeado en ellos [...] una vez al día. El propósito [...] es captar la atención del lector para que ingrese ahí al menos
// una vez cada día». En peras y manzanas:
//  · Cada botón brilla con un halo dorado que late suave, hasta que el lector lo toca (con el dedo, el mouse o el teclado).
//  · Al tocarlo, ese botón deja de brillar por el resto del día (hora de Chile); al día siguiente vuelve a brillar. Cada botón por separado.
//  · Se recuerda en el mismo navegador (localStorage). Si el lector pidió menos movimiento en su teléfono, el halo queda quieto.
//  · Solo es un borde de luz: no mueve nada de lugar ni cambia el tamaño de los botones.
const GLOW_DIA = `<style id="cnGlowDiaCss">@keyframes cnGlowDia{0%,100%{box-shadow:0 0 0 1px rgba(201,161,74,.55),0 0 6px 1px rgba(226,190,106,.35)}50%{box-shadow:0 0 0 2px rgba(226,190,106,.95),0 0 18px 5px rgba(226,190,106,.6)}}
#cnMenu .cn-pod-btn.cn-glow-dia{animation:cnGlowDia 2.2s ease-in-out infinite;border-color:#E2BE6A}
@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod-btn.cn-glow-dia{animation:none;box-shadow:0 0 0 2px rgba(226,190,106,.95),0 0 12px 3px rgba(226,190,106,.5)}}
@media print{#cnMenu .cn-pod-btn.cn-glow-dia{animation:none;box-shadow:none}}</style>
<script>(function(){if(window.__cnGlowDia)return;window.__cnGlowDia=1;var D=document,K={res:'cn-visto-resumen',pod:'cn-visto-podcast'};
function hoy(){try{return new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())}catch(e){return new Date().toISOString().slice(0,10)}}
function lee(k){try{return localStorage.getItem(k)}catch(e){return null}}function pone(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function tipo(b){if(!b||!b.classList||!b.classList.contains('cn-pod-btn')||!b.closest('#cnMenu'))return null;return b.classList.contains('cn-res-btn')?'res':(b.getAttribute('aria-controls')==='cnPod'?'pod':null)}
function marcar(){var h=hoy();[].forEach.call(D.querySelectorAll('#cnMenu .cn-pod-btn'),function(b){var t=tipo(b);if(!t)return;b.classList.toggle('cn-glow-dia',lee(K[t])!==h)})}
D.addEventListener('click',function(e){var b=e.target&&e.target.closest?e.target.closest('#cnMenu .cn-pod-btn'):null,t=tipo(b);if(!t)return;pone(K[t],hoy());b.classList.remove('cn-glow-dia')},true);
var n=0,iv=setInterval(function(){marcar();if(++n>=40)clearInterval(iv)},750);
try{new MutationObserver(function(R){for(var i=0;i<R.length;i++)if(R[i].addedNodes.length){marcar();return}}).observe(D.body,{childList:true,subtree:true})}catch(e){}
D.addEventListener('visibilitychange',function(){if(!D.hidden)marcar()})})()</script>`;
