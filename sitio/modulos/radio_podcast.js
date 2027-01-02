(function(){if(window.__cnPod)return;window.__cnPod=1;
// 11-12-2026 · Regla 221 (Germán, con capturas): «tienes que agregar un cuarto botón que sea podcast... como un carrusel, pueda desplazar
// estos 4 botones... la barra de búsqueda, los contenidos del índice, desaparecen cuando uno seleccione podcast, y en reemplazo aparecería
// el botón del play, los nombres de los locutores y los distintos programas». Los locutores van lado a lado; los guiones completos, las
// fuentes y las voces van solo en el Panel. Los audios los graba GitHub (rama «radio») y el Worker los sirve en /radio-cofradia/.
var D=document,hoja=null,rap=null,intentos=0;
var LANG=function(){return/^es/i.test(D.documentElement.lang||'es')?'es':'en'};var EN=function(){return LANG()==='en'};var T=function(es,en){return EN()?en:es};
function mmss(t){t=Math.max(0,t||0);return Math.floor(t/60)+':'+('0'+Math.floor(t%60)).slice(-2)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
var st=D.createElement('style');
st.textContent=
// carrusel de mosaicos (3 a la vista, se desliza con el dedo o con las flechas)
'#cnMenu .cn-car{position:relative;margin:4px 0 12px}'
+'#cnMenu .cn-car .cn-rap{display:grid!important;grid-template-columns:none!important;grid-auto-flow:column;grid-auto-columns:calc((100% - 16px)/3);overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;scrollbar-width:none;margin:0!important;padding:2px 0 4px;scroll-behavior:smooth}'
+'#cnMenu .cn-car .cn-rap::-webkit-scrollbar{display:none}'
+'#cnMenu .cn-car .cn-rap>*,#cnMenu .cn-car .cn-rap button{scroll-snap-align:start}'
+'#cnMenu .cn-car .cn-rap .cn-radio-dial{display:none!important}'
+'#cnMenu .cn-car-f{position:absolute;top:50%;z-index:3;width:30px;height:30px;margin-top:-17px;border-radius:50%;border:1px solid rgba(201,161,74,.7);background:var(--card,#FFFDF8);color:#B8892B;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 6px 16px -8px rgba(11,31,58,.55);transition:opacity .16s,transform .16s}'
+'#cnMenu .cn-car-f:hover{transform:scale(1.06)}#cnMenu .cn-car-f[hidden]{display:none}'
+'#cnMenu .cn-car-f.izq{left:-10px}#cnMenu .cn-car-f.der{right:-10px}#cnMenu .cn-car-f svg{flex:0 0 16px;width:16px!important;min-width:16px;height:16px}'
/* Regla 234 (Germán, 11-12, 18:47): las flechas del carrusel, redondas y con fondo dorado, para que se note que hay más botones */
+'#cnMenu .cn-car-f{box-sizing:border-box;width:34px!important;height:34px!important;min-width:34px!important;max-width:34px!important;min-height:34px!important;max-height:34px!important;padding:0!important;aspect-ratio:1/1;flex:none;margin-top:-17px;border:0!important;border-radius:50%!important;background:linear-gradient(180deg,#E7C677,#C59A3E)!important;color:#0B1F3A!important;box-shadow:0 0 0 3px rgba(226,190,106,.28),0 6px 16px -6px rgba(140,100,20,.7)}'
+'#cnMenu .cn-car-f{animation:cnFlechaGlow 2.4s ease-in-out infinite}#cnMenu .cn-car-f.der{animation-delay:1.2s}@keyframes cnFlechaGlow{0%,100%{box-shadow:0 0 0 3px rgba(226,190,106,.28),0 6px 16px -6px rgba(140,100,20,.7),0 0 6px 1px rgba(242,200,100,.35)}50%{box-shadow:0 0 0 6px rgba(226,190,106,.4),0 6px 16px -6px rgba(140,100,20,.7),0 0 20px 7px rgba(242,200,100,.75)}}'   /* 21-12-2026 · Regla 498 (Germán): las flechas del carrusel del Índice brillan para captar la mirada; quietas con reduced motion (regla de abajo) */
+'#cnMenu .cn-car-f svg{stroke-width:2.8}'
+'#cnMenu .cn-car-dial{display:block;text-align:center;margin:-4px 0 12px;font:600 13px/1.3 var(--sans,system-ui,sans-serif);color:#8A6416;text-decoration:underline;text-underline-offset:3px;text-decoration-color:rgba(201,161,74,.6)}'
// mosaico «Podcast», igual a los otros tres
/* Regla 747 (Germán, 01-01-2027, 22:44): Podcast pasa al tercer mosaico, visible sin deslizar, y Radios al quinto */
+'#cnMenu .cn-rap .cn-radio-m>button{order:4!important}'
+'#cnMenu .cn-rap .cn-pod-btn[aria-controls="cnPod"]{order:2!important}'
+'#cnMenu .cn-rap .cn-pod-btn{order:4;position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;min-height:76px;margin:0;padding:10px 4px;border:1px solid rgba(201,161,74,.55);border-radius:16px;background:linear-gradient(180deg,var(--card,#fff) 0%,rgba(201,161,74,.10) 100%);color:var(--tinta);font:600 13.5px/1.2 var(--sans,system-ui,sans-serif);text-align:center;box-shadow:0 1px 0 rgba(255,255,255,.55) inset,0 8px 20px -14px rgba(11,31,58,.55);cursor:pointer;transition:transform .16s cubic-bezier(.2,.8,.2,1),border-color .16s}'
+'#cnMenu .cn-rap .cn-pod-btn:hover{transform:translateY(-1px);border-color:#C9A14A}#cnMenu .cn-rap .cn-pod-btn svg{width:26px;height:26px;color:#B8892B}'
+'#cnMenu .cn-rap .cn-pod-btn[aria-pressed="true"]{border-color:#C9A14A;background:linear-gradient(180deg,rgba(226,190,106,.34),rgba(201,161,74,.18))}'
// vista Podcast
+'#cnMenu .cn-pod{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;margin:0 0 14px;padding:14px;border-radius:16px;border:1px solid rgba(201,161,74,.45);background:linear-gradient(180deg,rgba(201,161,74,.12),rgba(201,161,74,.03));color:var(--tinta)}'
+'#cnMenu .cn-pod[hidden],#cnMenu [data-pod-oculto]{display:none!important}'
+'#cnMenu .cn-pod-lista.progs button,#cnMenu .cn-pod-lista.eps button{touch-action:pan-y;transition:transform .18s ease}'   /* regla 228: deslizar con el dedo */
+'#cnMenu .cn-pod-lista button.arr{transition:none}'
+'#cnMenu .cn-pod-arr{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 6px}'
+'#cnMenu .cn-pod-vol{border:0;background:none;padding:4px 0;color:#8A6416;font:600 13px var(--sans,system-ui,sans-serif);cursor:pointer;text-decoration:underline;text-underline-offset:3px}'
/* Regla 751 (Germán, 02-01-2027): «Volver al Índice» más grande y legible */
+'#cnMenu .cn-pod-vol{display:inline-flex;align-items:center;min-height:44px;padding:6px 2px;color:#7A5610;font:700 17px/1.2 var(--sans,system-ui,sans-serif);text-decoration-thickness:2px;text-underline-offset:4px}html[data-theme="dark"] #cnMenu .cn-pod-vol{color:#E2BE6A}'
+'#cnMenu .cn-pod-aire{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;font:700 11px/1.4 var(--sans,system-ui,sans-serif);letter-spacing:.08em;border:1px solid rgba(201,161,74,.5);color:#8A6416}'
+'#cnMenu .cn-pod-aire i{width:8px;height:8px;border-radius:50%;background:#B9B2A3}#cnMenu .cn-pod.on .cn-pod-aire{color:#B3261E;border-color:rgba(179,38,30,.45)}#cnMenu .cn-pod.on .cn-pod-aire i{background:#D93A2E;animation:cnPodLat 1.4s infinite}'
+'@keyframes cnPodLat{50%{opacity:.35}}'
+'#cnMenu .cn-pod-k{margin:8px 0 0;font:700 11px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#8A6416}'
+'#cnMenu .cn-pod-t{margin:2px 0 10px;font:700 21px/1.15 var(--serif,Georgia,serif);color:var(--tinta)}'
+'#cnMenu .cn-pod-tw{display:flex;align-items:flex-start;gap:12px;margin-bottom:8px}#cnMenu .cn-pod-tw .cn-pod-t{flex:1 1 auto;min-width:0}'   /* 21-12-2026 · Regla 501 (Germán): compartir cada programa */
+'#cnMenu .cn-pod-comp{flex:none;box-sizing:border-box;width:44px;height:44px;min-width:44px;padding:0;margin-top:4px;border-radius:50%;border:1.5px solid rgba(201,161,74,.75);background:var(--card,#FFFDF8);color:#B8892B;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;transition:transform .16s}'   /* 21-12-2026 (Germán): bajado 14 px, tapaba la fecha del rótulo */
+'#cnMenu .cn-pod-comp:hover{transform:scale(1.06)}#cnMenu .cn-pod-comp:focus-visible{outline:3px solid #B8892B;outline-offset:2px}#cnMenu .cn-pod-comp svg{width:20px;height:20px}#cnMenu .cn-pod-comp.ok{background:#B8892B;color:#fff}'
+'#cnMenu .cn-pod-loc{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 0 10px}'
+'#cnMenu .cn-pod-l{display:flex;align-items:center;gap:8px;min-width:0;padding:8px 10px;border-radius:14px;border:1px solid rgba(201,161,74,.35);background:var(--card,#fff);transition:border-color .2s,box-shadow .2s}'
+'#cnMenu .cn-pod-l b{display:block;font:700 14px/1.2 var(--sans,system-ui,sans-serif)}#cnMenu .cn-pod-l small{display:block;font:500 12px/1.2 var(--sans,system-ui,sans-serif);opacity:.7}'
+'#cnMenu .cn-pod-l .av{flex:0 0 32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;font:700 15px var(--serif,Georgia,serif);color:#1A1406;background:#E2BE6A}'
+'#cnMenu .cn-pod-l[data-q="L"] .av{background:#A9CBEA;color:#0B1F3A}'
+'#cnMenu .cn-pod-l .on{margin-left:auto;display:flex;gap:2px;align-items:flex-end;height:14px}#cnMenu .cn-pod-l .on i{width:3px;height:4px;border-radius:2px;background:#C9A14A;opacity:.35}'
+'#cnMenu .cn-pod-l.habla{border-color:#C9A14A;box-shadow:0 0 0 2px rgba(201,161,74,.25)}#cnMenu .cn-pod-l.habla .on i{opacity:1;animation:cnPodOnda .8s infinite ease-in-out}'
+'#cnMenu .cn-pod-l.habla .on i:nth-child(2){animation-delay:.15s}#cnMenu .cn-pod-l.habla .on i:nth-child(3){animation-delay:.3s}@keyframes cnPodOnda{50%{height:14px}}'
+'#cnMenu .cn-pod-linea{margin:0 0 10px;min-height:3.9em;padding:10px 12px;border-radius:12px;background:var(--card,#fff);border:1px solid rgba(201,161,74,.25);font:500 14.5px/1.45 var(--sans,system-ui,sans-serif)}'
+'#cnMenu .cn-pod-linea b{color:#8A6416}'
+'#cnMenu .cn-pod-lw{position:relative}#cnMenu .cn-pod-lw .cn-pod-linea{padding-right:44px}'
+'#cnMenu .cn-pod-copia{position:absolute;top:8px;right:8px;width:30px!important;height:30px!important;min-width:30px;padding:0!important;border-radius:50%;border:1px solid rgba(201,161,74,.45);background:transparent;color:#B8892B;display:flex;align-items:center;justify-content:center;cursor:pointer;opacity:.8}'
+'#cnMenu .cn-pod-copia:hover,#cnMenu .cn-pod-copia:focus-visible{opacity:1;background:rgba(226,190,106,.18)}#cnMenu .cn-pod-copia svg{width:16px;height:16px}'
+'.cn-lic{position:fixed;inset:0;z-index:2147483000;background:rgba(11,31,58,.55);display:flex;align-items:center;justify-content:center;padding:16px;font:15px/1.45 var(--sans,system-ui,sans-serif)}'
+'.cn-lic-c{position:relative;max-width:420px;width:100%;background:#FFFDF8;color:#1A1406;border:1px solid rgba(201,161,74,.6);border-radius:18px;padding:22px 20px 18px;box-shadow:0 24px 60px -20px rgba(11,31,58,.6)}'
+'.cn-lic-c h3{margin:0 30px 6px 0;font:700 18px/1.25 var(--serif,Georgia,serif);color:#0B1F3A}.cn-lic-ep{margin:0 0 10px;color:#8A6416;font-weight:600;font-size:13px}.cn-lic-c p{margin:0 0 10px}'
+'.cn-lic-pr{font-size:17px}.cn-lic-pr span{font-size:13px;opacity:.75}.cn-lic-l{display:block;font-size:13px;margin:0 0 8px}.cn-lic-l input{display:block;width:100%;box-sizing:border-box;margin-top:4px;padding:10px 12px;border:1px solid rgba(201,161,74,.6);border-radius:10px;font:inherit}'
+'.cn-lic-ok{display:flex;gap:8px;align-items:flex-start;font-size:13px;margin:0 0 12px}.cn-lic-pagar{width:100%;padding:12px;border:0;border-radius:12px;background:linear-gradient(180deg,#E7C677,#C59A3E);color:#0B1F3A;font:700 15px var(--sans,system-ui,sans-serif);cursor:pointer}.cn-lic-pagar[disabled]{opacity:.5;cursor:not-allowed}'
+'.cn-lic-x{position:absolute;top:10px;right:12px;border:0;background:none;font-size:24px;line-height:1;color:#8A6416;cursor:pointer}.cn-lic-msg{font-size:13px;min-height:1em;margin:8px 0 0}'
+'#cnMenu .cn-pod-linea .pw{border-radius:4px;padding:0 1px;margin:0 -1px;transition:background-color .12s ease}'   /* regla 233: la palabra que se dice */
+'#cnMenu .cn-pod-linea .pw.dice{background:rgba(214,178,94,.38)}'
+'[data-theme=dark] #cnMenu .cn-pod-linea .pw.dice{background:rgba(214,178,94,.30)}'
+'#cnMenu .cn-pod-barra{height:6px;border-radius:6px;background:rgba(201,161,74,.22);overflow:hidden;cursor:pointer}#cnMenu .cn-pod-barra i{display:block;height:100%;width:0;background:linear-gradient(90deg,#C9A14A,#E2BE6A)}'
+'#cnMenu .cn-pod-pos{margin:4px 0 8px;font:500 12px var(--sans,system-ui,sans-serif);opacity:.75}'
+'#cnMenu .cn-pod-ctl{display:flex;align-items:center;justify-content:center;gap:14px;margin:0 0 12px}'
+'#cnMenu .cn-pod-ctl button{display:flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;border:1px solid rgba(201,161,74,.55);background:var(--card,#fff);color:var(--tinta);cursor:pointer}'
+'#cnMenu .cn-pod-ctl button.play{width:60px;height:60px;border:0;background:linear-gradient(180deg,#E2BE6A,#C9A14A);color:#1A1406;box-shadow:0 10px 22px -12px rgba(11,31,58,.6)}'
+'#cnMenu .cn-pod-ctl button.vel{width:auto;min-width:44px;padding:0 10px;border-radius:999px;font:700 13px var(--sans,system-ui,sans-serif)}'
+'#cnMenu .cn-pod-ctl svg{width:20px;height:20px}#cnMenu .cn-pod-ctl .play svg{width:26px;height:26px}'
+'#cnMenu .cn-pod-aviso{margin:6px 0 8px;padding:8px 12px;border-radius:12px;background:rgba(217,174,82,.14);border:1px solid rgba(217,174,82,.5);color:var(--tinta,#0B1F3A);font:600 13.5px/1.35 var(--sans,system-ui,sans-serif)}#cnMenu .cn-pod-aviso[hidden]{display:none}html[data-theme=dark] #cnMenu .cn-pod-aviso{color:#F2E6C8}'
+'#cnMenu .cn-pod-carril{overflow:hidden}#cnMenu .cn-pod-rieles{display:flex;width:200%;transition:transform .32s cubic-bezier(.2,.8,.2,1)}#cnMenu .cn-pod-rieles.eps{transform:translateX(-50%)}#cnMenu .cn-pod-col{width:50%;flex:0 0 50%;min-width:0}'+'#cnMenu .cn-pod-colcab{display:flex;align-items:center;gap:8px;margin:0 0 8px}#cnMenu .cn-pod-atras{border:1px solid rgba(201,161,74,.55);background:var(--card,#fff);color:var(--tinta);border-radius:999px;padding:6px 12px;font:600 13px var(--sans,system-ui,sans-serif);cursor:pointer}#cnMenu .cn-pod-colt{font:700 15px/1.2 var(--serif,Georgia,serif)}'+'#cnMenu .cn-pod-lista .ir{margin-left:4px;color:#B8892B;font-weight:700}#cnMenu .cn-pod-nota{font:500 12px/1.35 var(--sans,system-ui,sans-serif);opacity:.75;margin:0 0 8px}'
+'#cnMenu .cn-pod-lista{list-style:none;margin:0;padding:0;display:grid;gap:6px}'
+'#cnMenu .cn-pod-lista button{display:grid;grid-template-columns:48px 1fr auto;align-items:center;gap:8px;width:100%;padding:9px 10px;border-radius:12px;border:1px solid rgba(201,161,74,.3);background:var(--card,#fff);color:var(--tinta);text-align:left;cursor:pointer;font:600 14px/1.25 var(--sans,system-ui,sans-serif)}'
+'#cnMenu .cn-pod-lista button[aria-current="true"]{border-color:#C9A14A;background:linear-gradient(180deg,rgba(226,190,106,.28),rgba(201,161,74,.10))}'
+'#cnMenu .cn-pod-lista .h{font:700 12.5px var(--mono,ui-monospace,monospace);color:#8A6416}#cnMenu .cn-pod-lista small{display:block;font:500 12px/1.3 var(--sans,system-ui,sans-serif);opacity:.7}'
+'#cnMenu .cn-pod-lista .d{font:600 12px var(--sans,system-ui,sans-serif);opacity:.7}'
/* Regla 234: la flecha de cada programa dice «adentro hay más»; en el programa que suena, una flecha doble dorada que se mueve */
+'#cnMenu .cn-pod-lista.progs .d{display:flex;flex-direction:column;align-items:center;gap:4px}#cnMenu .cn-pod-lista.progs .ir{font:700 20px/1 var(--sans,system-ui,sans-serif);color:#B8892B;opacity:1}'
+'#cnMenu .cn-pod-lista.progs button[aria-current="true"] .d{opacity:1}'
+'#cnMenu .cn-pod-lista.progs button[aria-current="true"] .ir{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:50%;font-size:0;background:linear-gradient(180deg,#E7C677,#C59A3E);box-shadow:0 4px 10px -4px rgba(140,100,20,.7);animation:cnEmpuje 1.6s ease-in-out infinite}'
+'#cnMenu .cn-pod-lista.progs button[aria-current="true"] .ir::after{content:"\\00BB";font:800 18px/1 var(--sans,system-ui,sans-serif);color:#0B1F3A;margin-top:-2px}'
+'@keyframes cnEmpuje{0%,100%{transform:translateX(0)}50%{transform:translateX(4px)}}@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod-lista.progs button[aria-current="true"] .ir{animation:none}}'
+'#cnMenu .cn-pod-vacio{margin:6px 0 0;font:500 14px/1.45 var(--sans,system-ui,sans-serif)}'
/* Regla 323: Radio Cofradía 24 horas, en vivo y sincronizada con la hora de Chile, con cuñas de nuestras marcas entre programas */
+'#cnMenu .cn-pod-vivo{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:44px;margin:2px 0 10px;padding:8px 14px;border-radius:999px;border:1px solid rgba(201,161,74,.7);background:linear-gradient(180deg,rgba(226,190,106,.26),rgba(201,161,74,.10));color:#7A5810;font:700 14px/1.2 var(--sans,system-ui,sans-serif);letter-spacing:.02em;cursor:pointer;transition:transform .16s cubic-bezier(.2,.8,.2,1)}#cnMenu .cn-pod-vivo:hover{transform:translateY(-1px)}#cnMenu .cn-pod-vivo:disabled{opacity:.6;cursor:progress}'
+'#cnMenu .cn-pod-vivo i{width:8px;height:8px;border-radius:50%;background:#C9A14A}#cnMenu .cn-pod-vivo[aria-pressed="true"]{border-color:rgba(179,38,30,.55);color:#B3261E;background:rgba(217,58,46,.08)}#cnMenu .cn-pod-vivo[aria-pressed="true"] i{background:#D93A2E;animation:cnPodLat 1.4s infinite}'
+'#cnMenu .cn-pod-vivo[hidden],#cnMenu .cn-pod-prox[hidden]{display:none!important}#cnMenu .cn-pod.vivo .cn-pod-aire{visibility:hidden}'
+'#cnMenu .cn-pod-prox{margin:-6px 0 10px;font:500 12.5px/1.4 var(--sans,system-ui,sans-serif);color:var(--tinta);opacity:.75}#cnMenu .cn-pod-prox b{font-weight:700;color:#8A6416;opacity:1}'
/* regla 329 (Germán, 11:28: «efecto Glow de latido, para que el botón de "Escuchar en vivo" sea más visible»): un halo dorado que late
   suave cada 1,8 s mientras la radio no está en vivo; en vivo ya late el punto rojo. DEMO con ?v=glow hasta el «publicar». */
+'#cnMenu .cn-pod-vivo.cn-glow[aria-pressed="false"]{animation:cnVivoLat 1.8s ease-in-out infinite;border-color:#C9A14A;background:linear-gradient(180deg,rgba(231,198,119,.45),rgba(201,161,74,.18))}'
+'#cnMenu .cn-pod-vivo.cn-glow[aria-pressed="false"] i{animation:cnPodLat 1.8s infinite}'
+'#cnMenu .cn-pod-vivo.cn-invita[aria-pressed="false"]{animation-duration:1.1s;outline:2px solid rgba(226,190,106,.85);outline-offset:3px}'   /* regla 372: mientras suena la invitación */
+'@keyframes cnVivoLat{0%,100%{box-shadow:0 0 0 0 rgba(226,190,106,.0),0 4px 14px -8px rgba(140,100,20,.5);transform:scale(1)}45%{box-shadow:0 0 0 7px rgba(226,190,106,.28),0 0 22px 4px rgba(226,190,106,.55);transform:scale(1.015)}}'
+'@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod-vivo.cn-glow{animation:none!important;box-shadow:0 0 0 3px rgba(226,190,106,.35)}}'
+'#cnMenu .cn-pod.cuna .cn-pod-copia{display:none}#cnMenu .cn-pod.cuna .cn-pod-t{color:#8A6416}'
+'@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod *,#cnMenu .cn-car *{animation:none!important;transition:none!important;scroll-behavior:auto!important}}';
D.head.appendChild(st);
var MIC='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="9" y="3" width="6" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
var FL=function(d){return'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+(d?'M9 5l7 7-7 7':'M15 5l-7 7 7 7')+'" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'};
var I_PLAY='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>',I_PAUSA='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>';
var I_COMP='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>',I_OK='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
var I_ANT='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 6v12M18 6l-8 6 8 6z" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',I_SIG='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 6v12M6 6l8 6-8 6z" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';
var lin=0,sonando=false,pod=null,btn=null,car=null,audio=null,ocultos=[],VEL=[1,1.25,1.5,.85],vel=0;
var NOM={P:'Paloma',L:'Lorenzo'};
/* Regla 252 (12-12-2026): la conductora cambia según el programa (Paloma o Emma); el nombre sale de la ficha del episodio. */
function conductoraPintar(){if(!pod||!ep)return;var n=ep.conductora||'Paloma';NOM.P=n;var c=pod.querySelector('.cn-pod-l[data-q="P"]');if(c){c.querySelector('b').textContent=n;c.querySelector('.av').textContent=n.charAt(0)}}
/* Regla 236 (Germán, 11-12): botón discreto «como copiar» para comprar la licencia del guion del episodio (1 UF, Mercado Pago). */
var COPIA='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="8.5" y="8.5" width="11" height="12" rx="2.2" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M15.5 8.5V6a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h2" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>';
function licAbrir(){if(!ep)return;var v=D.createElement('div');v.className='cn-lic';v.setAttribute('role','dialog');v.setAttribute('aria-modal','true');v.setAttribute('data-no-tr','');v.setAttribute('translate','no');
 v.innerHTML='<div class="cn-lic-c"><button type="button" class="cn-lic-x" aria-label="'+T('Cerrar','Close')+'">×</button><h3>'+T('Descargar el texto de este podcast','Download this podcast\'s script')+'</h3>'
 +'<p class="cn-lic-ep">'+esc((ep.t||'')+' · '+fechaLarga(ep.fecha))+'</p>'
 +'<p>'+T('Licencia de uso para medios y comunicadores: el guion completo en PDF, con todas sus fuentes, y permiso para publicarlo citando «Fuente: Cofrade News · Radio Cofradía».','Licence for media and communicators: the full script as a PDF, with all its sources, and permission to publish it crediting “Source: Cofrade News · Radio Cofradía”.')+'</p>'
 +'<p class="cn-lic-pr"><b>1 UF</b> <span>…</span></p><label class="cn-lic-l">'+T('Tu correo (ahí llega la boleta)','Your email (your receipt goes here)')+'<input type="email" autocomplete="email" required></label>'
 +'<label class="cn-lic-ok"><input type="checkbox"> '+T('Acepto la licencia: publicar citando la fuente; no revender.','I accept the licence: publish with credit; no reselling.')+'</label>'
 +'<button type="button" class="cn-lic-pagar" disabled>'+T('Pagar con Mercado Pago','Pay with Mercado Pago')+'</button><p class="cn-lic-msg" role="status"></p></div>';
 D.body.appendChild(v);var em=v.querySelector('input[type=email]'),ok=v.querySelector('.cn-lic-ok input'),pg=v.querySelector('.cn-lic-pagar'),msg=v.querySelector('.cn-lic-msg'),ultimo=D.activeElement;
 function cerrar(){v.remove();D.removeEventListener('keydown',tecla);try{ultimo&&ultimo.focus()}catch(_){}}function tecla(e){if(e.key==='Escape')cerrar()}D.addEventListener('keydown',tecla);
 v.addEventListener('click',function(e){if(e.target===v)cerrar()});v.querySelector('.cn-lic-x').addEventListener('click',cerrar);
 function listo(){pg.disabled=!(ok.checked&&/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(em.value.trim()))}em.addEventListener('input',listo);ok.addEventListener('change',listo);
 fetch('/podcast/licencia/precio').then(function(r){return r.json()}).then(function(j){var s=v.querySelector('.cn-lic-pr span');if(j.ok)s.textContent='= $'+String(j.clp).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+' CLP · '+T('IVA incluido','VAT included');else{s.textContent=T('(precio no disponible ahora)','(price unavailable right now)');pg.disabled=true;ok.disabled=true}}).catch(function(){});
 pg.addEventListener('click',function(){pg.disabled=true;msg.textContent=T('Abriendo Mercado Pago…','Opening Mercado Pago…');
  fetch('/podcast/licencia',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fecha:ep.fecha,id:ep.id,idioma:ep.idioma,email:em.value.trim()})}).then(function(r){return r.json()}).then(function(j){if(j.ok&&j.enlace){location.href=j.enlace}else{msg.textContent=j.error||T('No se pudo iniciar el pago.','The payment could not start.');pg.disabled=false}}).catch(function(){msg.textContent=T('Sin conexión. Intenta de nuevo.','No connection. Try again.');pg.disabled=false})});
 setTimeout(function(){em.focus()},50)}
/* Regla 367 (15-12-2026 07:07, Germán: «escuché el podcast de hoy de las 7.00 am y es el de ayer... es mejor que coloques que el horario
   del Podcast es a las 7.30 am»). Medido: los guiones llegan entre 07:15 y 07:50 y la grabación termina entre 08:02 y 08:21 (12 al 14-12),
   así que la hora honesta es 08:30. Mientras no estén los de hoy, el Podcast lo dice arriba y busca los nuevos cada 3 minutos. */
var HORA_POD='08:30';
function hoyCL(){try{var g={};new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).forEach(function(x){g[x.type]=x.value});return g.year+'-'+g.month+'-'+g.day}catch(_){return''}}
function ultimaFecha(){var fe='';(H||[]).forEach(function(e){if(e.fecha>fe)fe=e.fecha});return fe}
var relojHoy=0;function avisoHoy(){if(!pod)return;var n=pod.querySelector('.cn-pod-aviso');if(!n)return;var fe=ultimaFecha(),hoy=hoyCL(),falta=!!(fe&&hoy&&fe<hoy);
 n.hidden=!falta;if(falta)n.textContent=T('Los programas de hoy se publican a las '+HORA_POD+'. Mientras, suenan los del '+fechaLarga(fe)+'.',"Today's shows come out at 8:30 a.m. Meanwhile, you're hearing the ones from "+fechaLarga(fe)+'.');
 if(falta&&!relojHoy)relojHoy=setInterval(function(){refrescarH().then(function(){if(ultimaFecha()>=hoyCL()){clearInterval(relojHoy);relojHoy=0}avisoHoy()})},180000)}
function horaChile(){try{return new Intl.DateTimeFormat('es-CL',{timeZone:'America/Santiago',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date())}catch(_){return'12:00'}}
function deLaHora(P){var h=horaChile(),k=0;for(var i=0;i<P.length;i++){if((P[i].h||'')<=h)k=i}return k}
function armarCarrusel(){
 car=D.createElement('div');car.className='cn-car';rap.parentNode.insertBefore(car,rap);car.appendChild(rap);
 var iz=D.createElement('button'),de=D.createElement('button');iz.type=de.type='button';iz.className='cn-car-f izq';de.className='cn-car-f der';iz.innerHTML=FL(0);de.innerHTML=FL(1);
 car.appendChild(iz);car.appendChild(de);
 function paso(){var b=rap.querySelector('button');return b?b.getBoundingClientRect().width+8:rap.clientWidth/3}
 iz.addEventListener('click',function(){rap.scrollBy({left:-paso(),behavior:'smooth'})});de.addEventListener('click',function(){rap.scrollBy({left:paso(),behavior:'smooth'})});
 function flechas(){var max=rap.scrollWidth-rap.clientWidth;iz.hidden=rap.scrollLeft<4;de.hidden=rap.scrollLeft>max-4||max<4;
  iz.setAttribute('aria-label',T('Ver los botones anteriores','Previous buttons'));de.setAttribute('aria-label',T('Ver más botones','More buttons'))}
 /* regla 350 (Germán 19:53): la rueda del mouse sobre los íconos del Índice los mueve hacia el lado, no hacia arriba (antes la fila se
    desplazaba en vertical y los íconos quedaban cortados arriba). En los extremos tampoco mueve la hoja, para que no salte. */
 rap.addEventListener('wheel',function(e){if(e.ctrlKey)return;var max=rap.scrollWidth-rap.clientWidth;if(max<4)return;
  var d=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY;if(e.deltaMode===1)d*=33;else if(e.deltaMode===2)d*=rap.clientWidth;
  e.preventDefault();rap.style.scrollBehavior='auto';rap.scrollLeft=Math.max(0,Math.min(max,rap.scrollLeft+d));rap.scrollTop=0;
  clearTimeout(rap._cnRue);rap._cnRue=setTimeout(function(){rap.style.scrollBehavior='';var p=paso(),x=Math.round(rap.scrollLeft/p)*p;rap.scrollTo({left:Math.min(max,x),behavior:'smooth'})},160)},{passive:false});
 rap.addEventListener('scroll',function(){if(rap.scrollTop)rap.scrollTop=0},{passive:true});
 rap.addEventListener('scroll',flechas,{passive:true});window.addEventListener('resize',flechas);try{new ResizeObserver(flechas).observe(rap)}catch(_){}setTimeout(flechas,60);setTimeout(flechas,800);
 var dial=D.createElement('a');dial.className='cn-car-dial';dial.href='/radios';dial.setAttribute('data-cn-ev','radios_pagina');dial.setAttribute('translate','no');
 function td(){dial.textContent=T('Sin internet: el dial de tu ciudad →',"No internet: your city's dial →")}td();car.parentNode.insertBefore(dial,car.nextSibling);
 try{new MutationObserver(function(){td();flechas()}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
 rap.addEventListener('click',function(e){var b=e.target.closest('button');if(b&&b!==btn&&pod&&!pod.hidden)salir()},true);
}
function armarBoton(){btn=D.createElement('button');btn.type='button';btn.className='cn-pod-btn';btn.setAttribute('aria-pressed','false');btn.setAttribute('aria-controls','cnPod');
 function tb(){btn.innerHTML=MIC+'<span>'+T('Podcast','Podcast')+'</span>';btn.setAttribute('aria-label',T('Podcast: Radio Cofradía, las noticias conversadas','Podcast: Radio Cofradía, the news in conversation'))}tb();
 try{new MutationObserver(tb).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
 btn.addEventListener('click',function(){pod&&!pod.hidden?salir():entrar()});rap.appendChild(btn)}
function armarVista(){pod=D.createElement('section');pod.className='cn-pod';pod.id='cnPod';pod.hidden=true;pod.setAttribute('translate','no');pod.setAttribute('data-no-tr','');pod.setAttribute('data-no-resto','');   /* trae sus propios textos en cada idioma */pod.setAttribute('aria-label','Radio Cofradía');
 pod.innerHTML='<div class="cn-pod-arr"><span class="cn-pod-aire"><i></i><span class="ea"></span></span><button type="button" class="cn-pod-vol"></button></div><button type="button" class="cn-pod-vivo'+(GLOW?' cn-glow':'')+'" aria-pressed="false"'+(R24?'':' hidden')+'><i></i><span></span></button>'
 +'<p class="cn-pod-k"></p><div class="cn-pod-tw"><h3 class="cn-pod-t">Radio Cofradía</h3><button type="button" class="cn-pod-comp">'+I_COMP+'</button></div><p class="cn-pod-aviso" role="status" hidden></p><p class="cn-pod-prox" hidden></p>'
 +'<div class="cn-pod-loc"><div class="cn-pod-l" data-q="P"><span class="av">P</span><span><b>Paloma</b><small></small></span><span class="on"><i></i><i></i><i></i></span></div>'
 +'<div class="cn-pod-l" data-q="L"><span class="av">L</span><span><b>Lorenzo</b><small></small></span><span class="on"><i></i><i></i><i></i></span></div></div>'
 +'<div class="cn-pod-lw"><p class="cn-pod-linea" aria-live="off"></p><button type="button" class="cn-pod-copia" data-tt="lic">'+COPIA+'</button></div><div class="cn-pod-barra" role="presentation"><i></i></div><div class="cn-pod-pos"></div>'
 +'<div class="cn-pod-ctl"><button type="button" class="ant">'+I_ANT+'</button><button type="button" class="play">'+I_PLAY+'</button><button type="button" class="sig">'+I_SIG+'</button><button type="button" class="vel">1×</button></div>'
 +'<div class="cn-pod-carril"><div class="cn-pod-rieles"><div class="cn-pod-col"><ul class="cn-pod-lista progs"></ul></div>'
 +'<div class="cn-pod-col"><div class="cn-pod-colcab"><button type="button" class="cn-pod-atras"></button><span class="cn-pod-colt"></span></div><p class="cn-pod-nota" hidden></p><ul class="cn-pod-lista eps"></ul></div></div></div><audio preload="none" data-cn-pod></audio>';
 car.parentNode.insertBefore(pod,car.nextSibling);audio=pod.querySelector('audio');armarCompartir();
 pod.querySelector('.cn-pod-vol').addEventListener('click',salir);
 pod.querySelector('.play').addEventListener('click',alternar);pod.querySelector('.cn-pod-vivo').addEventListener('click',function(){vivo?vivoSet(false):vivoEntrar()});pod.querySelector('.cn-pod-copia').addEventListener('click',licAbrir);
 pod.querySelector('.ant').addEventListener('click',function(){saltar(-1)});pod.querySelector('.sig').addEventListener('click',function(){saltar(1)});
 pod.querySelector('.vel').addEventListener('click',function(){vel=(vel+1)%VEL.length;audio.playbackRate=VEL[vel];this.textContent=String(VEL[vel]).replace('.',',')+'×'});
 pod.querySelector('.cn-pod-barra').addEventListener('click',function(e){var r=this.getBoundingClientRect();if(audio.duration)audio.currentTime=(e.clientX-r.left)/r.width*audio.duration});
 /* Regla 228 (Germán, 11-12): tocar un programa parte su último episodio; tocarlo otra vez abre la columna con sus episodios
    anteriores; deslizarlo hacia la izquierda (dedo o cursor) abre esa columna sin reproducir. */
 pod.querySelector('.cn-pod-lista.progs').addEventListener('click',function(e){var b=e.target.closest('button[data-i]');if(!b)return;if(arrastrado){arrastrado=false;return}tocarProg(+b.getAttribute('data-i'))});
 deslizar(pod.querySelector('.cn-pod-lista.progs'),'button[data-i]',-1,function(b){verEpisodios(+b.getAttribute('data-i'))});
 deslizar(pod.querySelector('.cn-pod-lista.eps'),'button[data-e]',1,function(){verProgramas()});
 pod.querySelector('.cn-pod-lista.eps').addEventListener('click',function(e){var b=e.target.closest('button[data-e]');if(!b)return;if(arrastrado){arrastrado=false;return}elegirEp(progs[pSel].eps[+b.getAttribute('data-e')],true);verEpisodios(pSel)});
 pod.querySelector('.cn-pod-atras').addEventListener('click',verProgramas);
 audio.addEventListener('timeupdate',pintarTiempo);audio.addEventListener('ended',function(){if(vivo||seguir){vivoSig();return}if(seguirDesde())return;try{window.cnEv&&cnEv('pod_fin')}catch(_){}var i=progs.indexOf(progDe(ep));if(i>=0&&i<progs.length-1&&progs[i+1].eps[0])elegirEp(progs[i+1].eps[0],true);else{sonando=false;estado()}});
 audio.addEventListener('play',function(){sonando=true;estado();bucle();sesion();try{if(window.cnEv&&ep&&ep.cuna){if(audio.currentTime<1&&ep.jt!=='abre'&&ep.jt!=='cierra'&&ep.jt!=='invita'){cnEv('radio_cuna');cnEv('radio_c'+ep.cuna)}}else if(window.cnEv&&ep){cnEv('pod_'+(ep.idioma==='en'?'en':'es'));if(/^[a-z]{3,10}$/.test(ep.id))cnEv('pod_p_'+ep.id)}}catch(_){}});audio.addEventListener('pause',function(){sonando=false;estado()});
 audio.addEventListener('error',function(){if(audio.getAttribute('src'))pod.querySelector('.cn-pod-linea').textContent=T('Este programa no se pudo cargar. Prueba con otro o vuelve en unos minutos.','This show could not load. Try another one.')});
 textos()}
function textos(){if(!pod)return;try{avisoHoy()}catch(_){}var cb=pod.querySelector('.cn-pod-copia');if(cb){var tt=T('Descargar el texto de este podcast (licencia, 1 UF)','Download this podcast script (licence, 1 UF)');cb.setAttribute('aria-label',tt);cb.title=tt}if(H&&cargadoEn&&cargadoEn!==LANG()){var era=ep;armarProgs();lista();verProgramas();var p=era&&progDe(era);if(p&&p.eps[0])elegirEp(p.eps[0],sonando)}pod.querySelector('.cn-pod-vol').textContent=T('← Volver al Índice','← Back to the index');
 var l=pod.querySelectorAll('.cn-pod-l small');l[0].textContent=T('conducción','host');l[1].textContent=T('análisis','analysis');
 pod.querySelector('.ant').setAttribute('aria-label',T('Frase anterior','Previous line'));pod.querySelector('.sig').setAttribute('aria-label',T('Frase siguiente','Next line'));
 pod.querySelector('.vel').setAttribute('aria-label',T('Velocidad','Speed'));vivoTexto();estado()}
function vivoTexto(){var vb=pod&&pod.querySelector('.cn-pod-vivo');if(!vb)return;vb.querySelector('span').textContent=vivo?T('EN VIVO · las 24 horas','LIVE · 24/7'):T('Escuchar en vivo · las 24 horas','Listen live · 24/7');
 vb.setAttribute('aria-label',vivo?T('En vivo. Toca para dejar el modo en vivo','Live. Tap to leave live mode'):T('Radio Cofradía en vivo las 24 horas: entra a lo que está sonando ahora','Radio Cofradía live 24/7: join what is on air now'))}
// Regla 224-225: episodios por fecha e idioma. historial.json trae todos; cada episodio tiene su MP3 y su ficha (marcas y guion).
var H=null,progs=[],pSel=0,ep=null,cargadoEn='';
var tocado=-1,arrastrado=false;
function tocarProg(i){var p=progs[i];if(!p)return;if(tocado===i&&ep&&ep.id===p.id){verEpisodios(i);return}tocado=i;elegirEp(p.eps[0],true);lista()}
function deslizar(cont,sel,dir,hecho){var b=null,x0=0,y0=0,dx=0,id=null,horiz=false;
 cont.addEventListener('pointerdown',function(e){if(e.button>0)return;b=e.target.closest(sel);if(!b)return;x0=e.clientX;y0=e.clientY;dx=0;horiz=false;id=e.pointerId});
 cont.addEventListener('pointermove',function(e){if(!b||e.pointerId!==id)return;dx=e.clientX-x0;var dy=e.clientY-y0;
  if(!horiz&&Math.abs(dx)>10&&Math.abs(dx)>Math.abs(dy)*1.3){horiz=true;try{b.setPointerCapture(id)}catch(_){}b.classList.add('arr')}
  if(horiz){var v=dir<0?Math.min(0,Math.max(-80,dx)):Math.max(0,Math.min(80,dx));b.style.transform='translateX('+v+'px)'}});
 function fin(e){if(!b||e.pointerId!==id)return;var bb=b;b=null;bb.classList.remove('arr');bb.style.transform='';
  if(horiz){arrastrado=true;setTimeout(function(){arrastrado=false},400);if(dx*dir>50)hecho(bb)}}
 cont.addEventListener('pointerup',fin);cont.addEventListener('pointercancel',fin)}
function fichaUrl(e,x){return'/radio-cofradia/'+e.fecha+'/'+e.id+'.'+e.idioma+'.'+x}
function fechaLarga(f){try{return new Date(f+'T12:00:00').toLocaleDateString(EN()?'en-US':'es-CL',{weekday:'long',day:'numeric',month:'long'})}catch(_){return f}}
function armarProgs(){var L=LANG(),por={};(H||[]).forEach(function(e){(por[e.id]=por[e.id]||{es:[],en:[]})[e.idioma==='en'?'en':'es'].push(e)});
 progs=Object.keys(por).map(function(id){var p=por[id],eps=(p[L].length?p[L]:p.es).slice().sort(function(a,b){return b.fecha.localeCompare(a.fecha)});
  var u=eps[0]||{};return{id:id,h:u.h||'',t:u.t||id,k:u.k||'',b:u.b||'',eps:eps,soloEs:L==='en'&&!p.en.length}}).filter(function(p){return p.eps.length})
 .sort(function(a,b){return a.h.localeCompare(b.h)});cargadoEn=L}
function progDe(e){for(var i=0;i<progs.length;i++)if(e&&progs[i].id===e.id)return progs[i];return null}
function cargar(){if(H&&cargadoEn===LANG())return Promise.resolve();var li=pod.querySelector('.cn-pod-lista.progs');
 if(!H)li.innerHTML='<li class="cn-pod-vacio">'+T('Sintonizando Radio Cofradía…','Tuning in to Radio Cofradía…')+'</li>';
 var pide=H?Promise.resolve({episodios:H}):fetch('/radio-cofradia/historial.json',{credentials:'omit'}).then(function(r){if(!r.ok)throw 0;return r.json()});
 return pide.then(function(j){H=(j.episodios||[]).filter(function(e){return e&&e.id&&e.fecha&&e.seg});if(!H.length)throw 0;armarProgs();
  var k=0,h=horaChile();progs.forEach(function(p,i){if(p.h<=h)k=i});lista();verProgramas();avisoHoy();if(!ep||ep.idioma!==LANG()&&!progDe(ep).soloEs)elegirEp(progs[k].eps[0],false)})
 .catch(function(){li.innerHTML='<li class="cn-pod-vacio">'+T('Los programas de hoy todavía no están listos. Vuelve en un rato.',"Today's shows are not ready yet. Please check back soon.")+'</li>';throw 0})}
function lista(){pod.querySelector('.cn-pod-lista.progs').innerHTML=progs.map(function(p,i){return'<li><button type="button" data-i="'+i+'"'+(ep&&ep.id===p.id?' aria-current="true"':'')+' aria-label="'+esc(p.t+' · '+T('toca para escuchar el último episodio; toca otra vez o desliza a la izquierda para ver los anteriores','tap to play the latest episode; tap again or swipe left to see earlier ones'))+'"><span class="h">'+esc(p.h)+'</span><span>'+esc(p.t)+'<small>'+esc(p.b)+'</small></span><span class="d">'+mmss(p.eps[0].seg)+'<span class="ir" aria-hidden="true">›</span></span></button></li>'}).join('')}
function verEpisodios(i){pSel=i;var p=progs[i];pod.querySelector('.cn-pod-colt').textContent=p.t;pod.querySelector('.cn-pod-atras').textContent=T('‹ Todos los programas','‹ All shows');
 var n=pod.querySelector('.cn-pod-nota');n.hidden=!p.soloEs;n.textContent=T('','This show is only available in Spanish for now.');
 pod.querySelector('.cn-pod-lista.eps').innerHTML=p.eps.map(function(e,k){return'<li><button type="button" data-e="'+k+'"'+(ep&&ep.id===e.id&&ep.fecha===e.fecha&&ep.idioma===e.idioma?' aria-current="true"':'')+'><span class="h">'+esc(e.fecha.slice(8,10)+'-'+e.fecha.slice(5,7))+'</span><span>'+esc(fechaLarga(e.fecha))+'<small>'+esc(k===0?T('Episodio más reciente','Latest episode'):p.t)+'</small></span><span class="d">'+mmss(e.seg)+'</span></button></li>'}).join('');
 pod.querySelector('.cn-pod-rieles').classList.add('eps');try{pod.querySelector('.cn-pod-atras').focus({preventScroll:true})}catch(_){}}
function verProgramas(){pod.querySelector('.cn-pod-rieles').classList.remove('eps')}
function pintar(){if(!ep)return;var p=progDe(ep)||{};pod.querySelector('.cn-pod-k').textContent=(p.k||ep.k||'')+(ep.fecha?' · '+fechaLarga(ep.fecha):'');pod.querySelector('.cn-pod-t').textContent=ep.t||p.t||'';
 [].forEach.call(pod.querySelectorAll('.cn-pod-lista.progs button'),function(b){b.setAttribute('aria-current',progs[+b.getAttribute('data-i')].id===ep.id?'true':'false')});
 [].forEach.call(pod.querySelectorAll('.cn-pod-lista.eps button'),function(b){var e=(progs[pSel]||{eps:[]}).eps[+b.getAttribute('data-e')]||{};b.setAttribute('aria-current',e.id===ep.id&&e.fecha===ep.fecha?'true':'false')});pintarTiempo()}
function turnoEn(p,t){var k=0,m=p.marcas||[];for(var i=0;i<m.length;i++){var g=(p.g||[])[i]||{};if(m[i]<=t+.05&&g.o!=='b')k=i}return k}
function clave(e){return e?e.fecha+'/'+e.id+'.'+e.idioma:''}
function pintarTiempo(){if(!ep)return;var propio=audio.getAttribute('data-p')===clave(ep),t=propio?audio.currentTime:0,d=propio&&audio.duration?audio.duration:ep.seg;
 lin=turnoEn(ep,t);var g=(ep.g||[])[lin];var L=pod.querySelector('.cn-pod-linea');
 if(lin!==linPintada||clave(ep)!==clavePintada){linPintada=lin;clavePintada=clave(ep);palAct=-1;
  L.innerHTML=g?'<b>'+NOM[g.q]+':</b> '+String(g.t).trim().split(/\s+/).map(function(w,i){return'<span class="pw" data-w="'+i+'">'+esc(w)+'</span>'}).join(' '):''}
 marcarPalabra(t);
 pod.querySelector('.cn-pod-barra i').style.width=(d?Math.min(100,t/d*100):0)+'%';pod.querySelector('.cn-pod-pos').textContent=mmss(t)+' '+T('de','of')+' '+mmss(d);
 [].forEach.call(pod.querySelectorAll('.cn-pod-l'),function(e){e.classList.toggle('habla',sonando&&!!g&&e.getAttribute('data-q')===g.q)})}
/* Regla 233 (Germán, 11-12): mientras el locutor habla, la palabra que dice se marca con un fondo dorado claro transparente,
   para leer al ritmo de la voz (y practicar el idioma, por ejemplo el inglés). Los tiempos vienen de la ficha («w»). */
var linPintada=-1,clavePintada='',palAct=-1,rafPal=0;
function marcarPalabra(t){if(!ep||!pod)return;var W=(ep.w||[])[lin],m=(ep.marcas||[])[lin];if(!W||!W.length||m==null){if(palAct>=0){var o=pod.querySelector('.cn-pod-linea .pw.dice');if(o)o.classList.remove('dice');palAct=-1}return}
 var tr=t-m,k=-1;for(var i=0;i<W.length;i++){if(W[i][0]<=tr+.04)k=W[i][1];else break}
 if(!sonando&&tr<=0)k=-1;if(k===palAct)return;var L=pod.querySelector('.cn-pod-linea'),v=L.querySelector('.pw.dice');if(v)v.classList.remove('dice');
 palAct=k;if(k>=0){var n=L.querySelector('.pw[data-w="'+k+'"]');if(n)n.classList.add('dice')}}
function bucle(){cancelAnimationFrame(rafPal);(function paso(){if(!sonando||!ep||audio.getAttribute('data-p')!==clave(ep))return;var t=audio.currentTime,l=turnoEn(ep,t);if(l!==lin)pintarTiempo();else marcarPalabra(t);rafPal=requestAnimationFrame(paso)})()}
function estado(){if(!pod)return;pod.classList.toggle('on',sonando);pod.querySelector('.ea').textContent=sonando?(vivo?T('EN VIVO','LIVE'):T('AL AIRE','ON AIR')):T('FUERA DEL AIRE','OFF AIR');
 var b=pod.querySelector('.play');b.innerHTML=sonando?I_PAUSA:I_PLAY;b.setAttribute('aria-label',sonando?T('Pausar','Pause'):T('Escuchar','Play'));pintarTiempo()}
function poner(){if(!ep)return;if(audio.getAttribute('data-p')!==clave(ep)){audio.src=ep.src||fichaUrl(ep,'mp3');audio.setAttribute('data-p',clave(ep));audio.setAttribute('data-l',ep.idioma==='en'?'en':'es');audio.playbackRate=VEL[vel]}}
function alternar(){if(!ep)return;if(sonando){audio.pause();return}poner();
 try{D.querySelectorAll('audio').forEach(function(a){if(a!==audio&&!a.paused)a.pause()});if(window.speechSynthesis)speechSynthesis.cancel()}catch(_){}
 audio.play().catch(function(){})}
function elegirEp(e,tocar,deVivo){if(!e)return;if(!deVivo){seguir=false;if(vivo)vivoSet(false)}audio.pause();audio.removeAttribute('data-p');audio.removeAttribute('src');try{audio.load()}catch(_){}
 if(e.cuna){ep=Object.assign({},e);pod.classList.add('cuna');conductoraPintar();pintar();linPintada=-1;pintarTiempo();if(tocar){poner();audio.play().catch(function(){})}return}pod.classList.remove('cuna');
 ep=Object.assign({},e,{g:[],marcas:[]});pintar();
 fetch(fichaUrl(e,'json'),{credentials:'omit'}).then(function(r){return r.ok?r.json():{}}).then(function(f){if(clave(ep)!==clave(e))return;ep.g=f.g||[];ep.marcas=f.marcas||[];ep.w=f.w||[];ep.conductora=f.conductora||(/Emma/.test((f.voces||{}).P||'')?'Emma':'Paloma');conductoraPintar();linPintada=-1;pintarTiempo()}).catch(function(){});
 if(tocar){poner();audio.play().catch(function(){})}}
function saltar(d){if(!ep)return;var m=ep.marcas||[],j=lin+d;while(j>0&&j<m.length&&((ep.g||[])[j]||{}).o==='b')j+=d;if(j<0||j>=m.length)return;
 poner();var ir=function(){audio.currentTime=m[j]||0;pintarTiempo()};if(audio.readyState>=1)ir();else audio.addEventListener('loadedmetadata',ir,{once:true});if(!sonando)audio.load()}
/* ---------- Regla 323 (14-12-2026, Germán: «¿cómo logramos que el Podcast se escuche las 24 horas, además de reproducirse de manera
   continua? Falta agregar comerciales de nuestras publicidades entre un Podcast y el siguiente»). Radio Cofradía en vivo: los 10 programas
   del día, en orden, con una tanda de 2 cuñas entre uno y otro (la identificación de la radio abre cada vuelta), repetidos sin parar las
   24 horas. Todos los que entran escuchan lo mismo a la misma hora: la posición sale de la hora de Chile (desde las 07:00, cuando parte
   la edición). Sin servidor de streaming: cada teléfono toca los mismos MP3 que ya existen, así que cuesta $0. DEMO: ?v=radio24. ---------- */
var GLOW=/[?&]v=glow\b/.test(location.search)||true;   // regla 329: publicado el 14-12-2026 11:33 («publicar halo»)
var R24=/[?&]v=radio24\b/.test(location.search)||true;   // 14-12-2026 09:54: Germán, «publica las publicidades que van en el podcast»
var vivo=false,CU=null,cola=[],ci=-1,colaFecha='';
function cunasCargar(){if(CU)return Promise.resolve(CU);return fetch('/radio-cofradia/cunas/cunas.json',{credentials:'omit'}).then(function(r){return r.ok?r.json():{cunas:[]}}).then(function(j){CU=(j.cunas||[]).filter(function(c){return c&&c.id&&c.seg>0});return CU}).catch(function(){CU=[];return CU})}
function segVivo(){var g={};try{new Intl.DateTimeFormat('en-GB',{timeZone:'America/Santiago',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).formatToParts(new Date()).forEach(function(x){g[x.type]=x.value})}catch(_){var d=new Date();g={hour:d.getHours(),minute:d.getMinutes(),second:d.getSeconds()}}
 var s=(+g.hour%24)*3600+(+g.minute)*60+(+g.second)-7*3600;return s<0?s+86400:s}
/* Regla 324 (14-12-2026 09:54, Germán: «entre un podcast y el que viene tienes que seleccionar en forma aleatoria 3 empresas… y cuando toque
   otro podcast, seleccionas aleatoriamente otras 3»). Cada tanda trae 3 marcas distintas sorteadas al azar, sin repetir las de la tanda
   anterior cuando hay suficientes. El sorteo usa una semilla (fecha, vuelta y tanda): es azar, pero el mismo para todos los oyentes, así la
   radio sigue sincronizada. Cada cuña puede traer «peso» (por defecto 1; las de la casa 0,5): un auspiciador con plan mayor suena más. */
var TANDA=3,vuelta=0,seguir=false;
/* Regla 372 (15-12-2026 19:03, Germán: «cuando termine ese podcast, escuche a continuación las noticias publicitarias de las empresas que
   auspician... y una vez terminado eso, diga: presiona el botón escuchar en vivo para que escuches todos los podcasts»). Si el lector eligió
   un programa sin «En vivo»: al terminar suena la pausa comercial (cortina, 3 marcas, cortina), después la cuña «invita» y el botón
   «Escuchar en vivo» late en dorado. Luego sigue el programa siguiente (regla 326), para que nunca quede en silencio. La invitación suena
   como máximo una vez cada 45 minutos, para no cansar. */
var INV=null,invYa=false,invUlt=0;
function azar(sem){var h=1779033703^sem.length;for(var z=0;z<sem.length;z++){h=Math.imul(h^sem.charCodeAt(z),3432918353);h=h<<13|h>>>19}
 return function(){h=Math.imul(h^h>>>16,2246822507);h=Math.imul(h^h>>>13,3266489909);h^=h>>>16;return(h>>>0)/4294967296}}
function sortear(av,n,rnd,evitar){var pool=av.filter(function(c){return evitar.indexOf(c.id)<0});if(pool.length<n)pool=av.slice();var out=[];
 while(out.length<n&&pool.length){var tot=0;pool.forEach(function(c){tot+=c.peso>0?c.peso:(c.tipo==='casa'?.5:1)});var r=rnd()*tot,k=0;
  for(;k<pool.length-1;k++){r-=pool[k].peso>0?pool[k].peso:(pool[k].tipo==='casa'?.5:1);if(r<0)break}out.push(pool.splice(k,1)[0])}return out}
function armarCola(v){vuelta=v||0;var L=LANG(),todas=(H||[]).slice(),fe='';todas.forEach(function(e){if(e.fecha>fe)fe=e.fecha});
 var de=function(l){return todas.filter(function(e){return e.fecha===fe&&e.idioma===l})},eps=de(L);if(!eps.length)eps=de('es');eps.sort(function(a,b){return(a.h||'').localeCompare(b.h||'')});
 var li=eps.length?eps[0].idioma:L,cu=(CU||[]).filter(function(c){return c.idioma===li}),est=cu.filter(function(c){return c.tipo==='estacion'})[0],ab=cu.filter(function(c){return c.tipo==='abre'})[0],ci_=cu.filter(function(c){return c.tipo==='cierra'})[0],
  av=cu.filter(function(c){return c.tipo!=='estacion'&&c.tipo!=='abre'&&c.tipo!=='cierra'&&c.tipo!=='invita'}),inv=cu.filter(function(c){return c.tipo==='invita'})[0];
 var cuna=function(c){return{cuna:c.id,jt:c.tipo||'',id:'cuna-'+c.id,fecha:fe,idioma:c.idioma,t:c.marca,k:c.tipo==='estacion'||c.tipo==='invita'?'Radio Cofradía':T('Pausa comercial','Commercial break'),seg:c.seg,g:c.g||[],marcas:c.marcas||[],w:[],src:'/radio-cofradia/cunas/'+c.id+'.'+c.idioma+'.mp3'}};
 var antes=[];cola=[];eps.forEach(function(e,i){if(i===0&&est)cola.push(cuna(est));
  var t=sortear(av,Math.min(TANDA,av.length),azar(fe+'|'+li+'|'+vuelta+'|'+i),antes);antes=t.map(function(c){return c.id});if(t.length&&ab)cola.push(cuna(ab));t.forEach(function(c){cola.push(cuna(c))});if(t.length&&ci_)cola.push(cuna(ci_));cola.push(e)});colaFecha=fe;INV=inv?cuna(inv):null}   // regla 326: cortina propia que abre y cierra cada pausa comercial
/* Regla 326 (Germán, 10:23: «al finalizar no siguió de forma continua con las publicidades de Auspiciadores, ni tampoco continuó con el
   siguiente Podcast»). Aunque el lector no haya tocado «En vivo», al terminar un programa sigue la radio: pausa comercial (cortina, 3
   marcas al azar, cortina) y el programa siguiente; después del último vuelve al primero. Elegir otro programa a mano lo detiene. */
function seguirDesde(){if(!ep||ep.cuna||!H||!CU||!CU.length)return false;armarCola(vuelta);var j=-1;
 for(var z=0;z<cola.length;z++)if(!cola[z].cuna&&cola[z].id===ep.id){j=z;break}if(j<0)return false;seguir=true;ci=j;vivoSig();return true}
var pre=null;function precargar(x){if(!x)return;try{var u=x.src||fichaUrl(x,'mp3');pre=new Audio();pre.preload='auto';pre.muted=true;pre.src=u}catch(_){}}   // el siguiente ya viene en camino: el paso entre audios es casi sin silencio
function largoCola(){var t=0;cola.forEach(function(x){t+=x.seg||0});return t}
function vivoSet(on){vivo=on;if(!pod)return;pod.classList.toggle('vivo',on);pod.querySelector('.cn-pod-vivo').setAttribute('aria-pressed',on?'true':'false');vivoTexto();if(!on){pod.classList.remove('cuna');pod.querySelector('.cn-pod-prox').hidden=true}estado()}
function vivoEntrar(){var b=pod.querySelector('.cn-pod-vivo');
 try{D.querySelectorAll('audio').forEach(function(a){if(a!==audio&&!a.paused)a.pause()});if(window.speechSynthesis)speechSynthesis.cancel()}catch(_){}
 var partir=function(){armarCola(0);b.disabled=false;if(!cola.length)return;
  var pos=segVivo(),v=0;while(v<40&&pos>=largoCola()&&largoCola()>0){pos-=largoCola();armarCola(++v)}   // cada vuelta tiene su propio sorteo
  var i=0;while(i<cola.length-1&&pos>=(cola[i].seg||0)){pos-=cola[i].seg||0;i++}
  vivoSet(true);try{window.cnEv&&cnEv('radio_vivo')}catch(_){}vivoTocar(i,pos)};
 if(H&&CU){partir();return}   // datos ya cargados: parte en el mismo toque (el iPhone solo deja sonar audio dentro del toque)
 b.disabled=true;Promise.all([cargar().catch(function(){}),cunasCargar()]).then(partir).catch(function(){b.disabled=false})}
function refrescarH(){return fetch('/radio-cofradia/historial.json',{credentials:'omit'}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){var n=(j.episodios||[]).filter(function(e){return e&&e.id&&e.fecha&&e.seg});if(n.length){H=n;armarProgs();lista();avisoHoy()}}).catch(function(){})}
function vivoTocar(i,desde){ci=i;var x=cola[i];if(!x)return;elegirEp(x,false,true);poner();proximo();precargar(cola[(i+1)%cola.length]);
 var ir=function(){if(desde>1&&desde<(audio.duration||x.seg)-2)audio.currentTime=desde;audio.play().catch(function(){})};
 if(desde>1&&audio.readyState<1){audio.addEventListener('loadedmetadata',ir,{once:true});try{audio.load()}catch(_){}}else ir()}
function invitar(){var b=pod&&pod.querySelector('.cn-pod-vivo');if(b){b.classList.add('cn-glow','cn-invita');setTimeout(function(){b.classList.remove('cn-invita')},90000)}
 invYa=true;invUlt=Date.now();try{window.cnEv&&cnEv('radio_invita')}catch(_){}elegirEp(INV,false,true);poner();proximo();precargar(cola[(ci+1)%cola.length]);audio.play().catch(function(){})}
function vivoSig(){
 if(seguir&&!vivo&&INV&&!invYa&&Date.now()-invUlt>2700000){var x=cola[ci],nx=cola[(ci+1)%cola.length];if(x&&x.cuna&&nx&&!nx.cuna){invitar();return}}   // regla 372
 invYa=false;var n=ci+1;if(n<cola.length){vivoTocar(n,0);return}
 var v=vuelta+1;refrescarH().then(function(){var f=colaFecha;armarCola(v);if(colaFecha!==f)armarCola(0);vivoTocar(0,0)})}   // al dar la vuelta se lee otra vez el día: si ya salió la edición nueva, entra
function proximo(){var p=pod.querySelector('.cn-pod-prox');if(!(vivo||seguir)||!cola.length){p.hidden=true;return}var j=ci,n=null;for(var z=0;z<cola.length;z++){j=(j+1)%cola.length;if(!cola[j].cuna){n=cola[j];break}}
 p.hidden=!n;if(n)p.innerHTML='<b>'+T('A continuación:','Up next:')+'</b> '+esc(n.t||'')}
function sesion(){if(!ep||!('mediaSession' in navigator))return;try{var M=navigator.mediaSession;M.metadata=new MediaMetadata({title:ep.t||'Radio Cofradía',artist:'Radio Cofradía'+(vivo?' · '+T('En vivo 24 h','Live 24/7'):''),album:'Cofrade News',artwork:[{src:'/icono-512.png',sizes:'512x512',type:'image/png'}]});
 M.setActionHandler('play',function(){audio.play().catch(function(){})});M.setActionHandler('pause',function(){audio.pause()});M.setActionHandler('nexttrack',null)}catch(_){}}   // en vivo no se saltan las cuñas: son de los auspiciadores
/* Regla 501 (21-12-2026, Germán): «agrega en cada Podcast el icono para compartir». Comparte el episodio que está en pantalla con un
   enlace limpio a cofrad.es que abre el Índice en ese mismo programa (?podcast=1&ep=FECHA/ID.IDIOMA). En el celular abre el menú de
   compartir del teléfono; en el computador copia el enlace y lo confirma con un visto. */
function enlaceEp(e){return'https://www.cofrad.es/edicion?podcast=1&ep='+encodeURIComponent(clave(e))+(e.idioma==='en'?'&l=en':'')}
function armarCompartir(){var b=pod.querySelector('.cn-pod-comp');if(!b)return;
 function etq(){var t=T('Compartir este programa','Share this show');b.setAttribute('aria-label',t);b.title=t}etq();
 try{new MutationObserver(etq).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
 b.addEventListener('click',function(){if(!ep||ep.cuna)return;var p=progDe(ep)||{},tit=ep.t||p.t||'Radio Cofradía',u=enlaceEp(ep);
  var txt=T('Escucha "'+tit+'" en Radio Cofradía, el podcast de Cofrade News','Listen to "'+tit+'" on Radio Cofradía, the Cofrade News podcast');
  try{window.cnEv&&window.cnEv('podcast_compartir')}catch(_){}
  function listo(){b.classList.add('ok');b.innerHTML=I_OK;b.setAttribute('aria-label',T('Enlace copiado','Link copied'));setTimeout(function(){b.classList.remove('ok');b.innerHTML=I_COMP;etq()},2200)}
  if(navigator.share){navigator.share({title:tit,text:txt,url:u}).catch(function(){});return}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt+' '+u).then(listo,function(){prompt(T('Copia este enlace','Copy this link'),u)})}else prompt(T('Copia este enlace','Copy this link'),u)})}
function abrirEpDeEnlace(){var m=/[?&]ep=([^&#]+)/.exec(location.search);if(!m)return;var k=decodeURIComponent(m[1]),t=0;
 var iv=setInterval(function(){if(++t>40){clearInterval(iv);return}if(!H||!progs.length)return;clearInterval(iv);
  for(var i=0;i<H.length;i++)if(clave(H[i])===k){elegirEp(H[i],false);break}},250)}
function entrar(){ocultos=[];var n=pod.nextElementSibling;var dial=car.nextElementSibling;
 [].forEach.call(hoja.children,function(e){if(e!==car&&e!==pod&&!e.matches('.cn-cab')&&car.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING&&!e.hidden){e.hidden=true;e.setAttribute('data-pod-oculto','');ocultos.push(e)}});
 pod.hidden=false;btn.setAttribute('aria-pressed','true');cargar().catch(function(){});if(R24)cunasCargar();try{window.cnEv&&window.cnEv('podcast_abrir')}catch(_){}}
function salir(){ocultos.forEach(function(e){e.hidden=false;e.removeAttribute('data-pod-oculto')});ocultos=[];pod.hidden=true;btn.setAttribute('aria-pressed','false')}
(function esperar(){hoja=D.querySelector('#cnMenu .cn-hoja');rap=hoja&&hoja.querySelector('.cn-rap');
 if(!rap){if(++intentos<40)setTimeout(esperar,250);return}
 armarCarrusel();armarBoton();armarVista();
 try{new MutationObserver(textos).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
 if(/[?&]podcast=1\b/.test(location.search)){setTimeout(function(){var m=D.getElementById('cnMenu'),f=D.getElementById('cnFab');if(m&&m.hidden&&f)f.click();entrar();abrirEpDeEnlace()},300)}})();
})();
