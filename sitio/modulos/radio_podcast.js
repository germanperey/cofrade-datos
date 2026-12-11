(function(){if(window.__cnPod)return;window.__cnPod=1;
// 11-12-2026 · Regla 221 (Germán, con capturas): «tienes que agregar un cuarto botón que sea podcast... como un carrusel, pueda desplazar
// estos 4 botones... la barra de búsqueda, los contenidos del índice, desaparecen cuando uno seleccione podcast, y en reemplazo aparecería
// el botón del play, los nombres de los locutores y los distintos programas». Los locutores van lado a lado; los guiones completos, las
// fuentes y las voces van solo en el Panel. Los audios los graba GitHub (rama «radio») y el Worker los sirve en /radio-cofradia/.
var D=document,hoja=null,rap=null,intentos=0;
var EN=function(){return(D.documentElement.lang||'').indexOf('en')===0};var T=function(es,en){return EN()?en:es};
function mmss(t){t=Math.max(0,t||0);return Math.floor(t/60)+':'+('0'+Math.floor(t%60)).slice(-2)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
var st=D.createElement('style');
st.textContent=
// carrusel de mosaicos (3 a la vista, se desliza con el dedo o con las flechas)
'#cnMenu .cn-car{position:relative;margin:4px 0 12px}'
+'#cnMenu .cn-car .cn-rap{display:grid!important;grid-template-columns:none!important;grid-auto-flow:column;grid-auto-columns:calc((100% - 16px)/3);overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;margin:0!important;padding:2px 0 4px;scroll-behavior:smooth}'
+'#cnMenu .cn-car .cn-rap::-webkit-scrollbar{display:none}'
+'#cnMenu .cn-car .cn-rap>*,#cnMenu .cn-car .cn-rap button{scroll-snap-align:start}'
+'#cnMenu .cn-car .cn-rap .cn-radio-dial{display:none!important}'
+'#cnMenu .cn-car-f{position:absolute;top:50%;z-index:3;width:30px;height:30px;margin-top:-17px;border-radius:50%;border:1px solid rgba(201,161,74,.7);background:var(--card,#FFFDF8);color:#B8892B;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 6px 16px -8px rgba(11,31,58,.55);transition:opacity .16s,transform .16s}'
+'#cnMenu .cn-car-f:hover{transform:scale(1.06)}#cnMenu .cn-car-f[hidden]{display:none}'
+'#cnMenu .cn-car-f.izq{left:-10px}#cnMenu .cn-car-f.der{right:-10px}#cnMenu .cn-car-f svg{flex:0 0 16px;width:16px!important;min-width:16px;height:16px}'
+'#cnMenu .cn-car-dial{display:block;text-align:center;margin:-4px 0 12px;font:600 13px/1.3 var(--sans,system-ui,sans-serif);color:#8A6416;text-decoration:underline;text-underline-offset:3px;text-decoration-color:rgba(201,161,74,.6)}'
// mosaico «Podcast», igual a los otros tres
+'#cnMenu .cn-rap .cn-pod-btn{order:4;position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;min-height:76px;margin:0;padding:10px 4px;border:1px solid rgba(201,161,74,.55);border-radius:16px;background:linear-gradient(180deg,var(--card,#fff) 0%,rgba(201,161,74,.10) 100%);color:var(--tinta);font:600 13.5px/1.2 var(--sans,system-ui,sans-serif);text-align:center;box-shadow:0 1px 0 rgba(255,255,255,.55) inset,0 8px 20px -14px rgba(11,31,58,.55);cursor:pointer;transition:transform .16s cubic-bezier(.2,.8,.2,1),border-color .16s}'
+'#cnMenu .cn-rap .cn-pod-btn:hover{transform:translateY(-1px);border-color:#C9A14A}#cnMenu .cn-rap .cn-pod-btn svg{width:26px;height:26px;color:#B8892B}'
+'#cnMenu .cn-rap .cn-pod-btn[aria-pressed="true"]{border-color:#C9A14A;background:linear-gradient(180deg,rgba(226,190,106,.34),rgba(201,161,74,.18))}'
// vista Podcast
+'#cnMenu .cn-pod{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;margin:0 0 14px;padding:14px;border-radius:16px;border:1px solid rgba(201,161,74,.45);background:linear-gradient(180deg,rgba(201,161,74,.12),rgba(201,161,74,.03));color:var(--tinta)}'
+'#cnMenu .cn-pod[hidden],#cnMenu [data-pod-oculto]{display:none!important}'
+'#cnMenu .cn-pod-arr{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 6px}'
+'#cnMenu .cn-pod-vol{border:0;background:none;padding:4px 0;color:#8A6416;font:600 13px var(--sans,system-ui,sans-serif);cursor:pointer;text-decoration:underline;text-underline-offset:3px}'
+'#cnMenu .cn-pod-aire{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;font:700 11px/1.4 var(--sans,system-ui,sans-serif);letter-spacing:.08em;border:1px solid rgba(201,161,74,.5);color:#8A6416}'
+'#cnMenu .cn-pod-aire i{width:8px;height:8px;border-radius:50%;background:#B9B2A3}#cnMenu .cn-pod.on .cn-pod-aire{color:#B3261E;border-color:rgba(179,38,30,.45)}#cnMenu .cn-pod.on .cn-pod-aire i{background:#D93A2E;animation:cnPodLat 1.4s infinite}'
+'@keyframes cnPodLat{50%{opacity:.35}}'
+'#cnMenu .cn-pod-k{margin:8px 0 0;font:700 11px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#8A6416}'
+'#cnMenu .cn-pod-t{margin:2px 0 10px;font:700 21px/1.15 var(--serif,Georgia,serif);color:var(--tinta)}'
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
+'#cnMenu .cn-pod-barra{height:6px;border-radius:6px;background:rgba(201,161,74,.22);overflow:hidden;cursor:pointer}#cnMenu .cn-pod-barra i{display:block;height:100%;width:0;background:linear-gradient(90deg,#C9A14A,#E2BE6A)}'
+'#cnMenu .cn-pod-pos{margin:4px 0 8px;font:500 12px var(--sans,system-ui,sans-serif);opacity:.75}'
+'#cnMenu .cn-pod-ctl{display:flex;align-items:center;justify-content:center;gap:14px;margin:0 0 12px}'
+'#cnMenu .cn-pod-ctl button{display:flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;border:1px solid rgba(201,161,74,.55);background:var(--card,#fff);color:var(--tinta);cursor:pointer}'
+'#cnMenu .cn-pod-ctl button.play{width:60px;height:60px;border:0;background:linear-gradient(180deg,#E2BE6A,#C9A14A);color:#1A1406;box-shadow:0 10px 22px -12px rgba(11,31,58,.6)}'
+'#cnMenu .cn-pod-ctl button.vel{width:auto;min-width:44px;padding:0 10px;border-radius:999px;font:700 13px var(--sans,system-ui,sans-serif)}'
+'#cnMenu .cn-pod-ctl svg{width:20px;height:20px}#cnMenu .cn-pod-ctl .play svg{width:26px;height:26px}'
+'#cnMenu .cn-pod-lista{list-style:none;margin:0;padding:0;display:grid;gap:6px}'
+'#cnMenu .cn-pod-lista button{display:grid;grid-template-columns:48px 1fr auto;align-items:center;gap:8px;width:100%;padding:9px 10px;border-radius:12px;border:1px solid rgba(201,161,74,.3);background:var(--card,#fff);color:var(--tinta);text-align:left;cursor:pointer;font:600 14px/1.25 var(--sans,system-ui,sans-serif)}'
+'#cnMenu .cn-pod-lista button[aria-current="true"]{border-color:#C9A14A;background:linear-gradient(180deg,rgba(226,190,106,.28),rgba(201,161,74,.10))}'
+'#cnMenu .cn-pod-lista .h{font:700 12.5px var(--mono,ui-monospace,monospace);color:#8A6416}#cnMenu .cn-pod-lista small{display:block;font:500 12px/1.3 var(--sans,system-ui,sans-serif);opacity:.7}'
+'#cnMenu .cn-pod-lista .d{font:600 12px var(--sans,system-ui,sans-serif);opacity:.7}'
+'#cnMenu .cn-pod-vacio{margin:6px 0 0;font:500 14px/1.45 var(--sans,system-ui,sans-serif)}'
+'@media (prefers-reduced-motion:reduce){#cnMenu .cn-pod *,#cnMenu .cn-car *{animation:none!important;transition:none!important;scroll-behavior:auto!important}}';
D.head.appendChild(st);
var MIC='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="9" y="3" width="6" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
var FL=function(d){return'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+(d?'M9 5l7 7-7 7':'M15 5l-7 7 7 7')+'" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'};
var I_PLAY='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>',I_PAUSA='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg>';
var I_ANT='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 6v12M18 6l-8 6 8 6z" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',I_SIG='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 6v12M6 6l8 6-8 6z" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';
var datos=null,prog=0,lin=0,sonando=false,pod=null,btn=null,car=null,audio=null,ocultos=[],VEL=[1,1.25,1.5,.85],vel=0;
var NOM={P:'Paloma',L:'Lorenzo'};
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
function armarVista(){pod=D.createElement('section');pod.className='cn-pod';pod.id='cnPod';pod.hidden=true;pod.setAttribute('translate','no');pod.setAttribute('data-no-tr','');pod.setAttribute('aria-label','Radio Cofradía');
 pod.innerHTML='<div class="cn-pod-arr"><span class="cn-pod-aire"><i></i><span class="ea"></span></span><button type="button" class="cn-pod-vol"></button></div>'
 +'<p class="cn-pod-k"></p><h3 class="cn-pod-t">Radio Cofradía</h3>'
 +'<div class="cn-pod-loc"><div class="cn-pod-l" data-q="P"><span class="av">P</span><span><b>Paloma</b><small></small></span><span class="on"><i></i><i></i><i></i></span></div>'
 +'<div class="cn-pod-l" data-q="L"><span class="av">L</span><span><b>Lorenzo</b><small></small></span><span class="on"><i></i><i></i><i></i></span></div></div>'
 +'<p class="cn-pod-linea" aria-live="off"></p><div class="cn-pod-barra" role="presentation"><i></i></div><div class="cn-pod-pos"></div>'
 +'<div class="cn-pod-ctl"><button type="button" class="ant">'+I_ANT+'</button><button type="button" class="play">'+I_PLAY+'</button><button type="button" class="sig">'+I_SIG+'</button><button type="button" class="vel">1×</button></div>'
 +'<ul class="cn-pod-lista"></ul><audio preload="none"></audio>';
 car.parentNode.insertBefore(pod,car.nextSibling);audio=pod.querySelector('audio');
 pod.querySelector('.cn-pod-vol').addEventListener('click',salir);
 pod.querySelector('.play').addEventListener('click',alternar);
 pod.querySelector('.ant').addEventListener('click',function(){saltar(-1)});pod.querySelector('.sig').addEventListener('click',function(){saltar(1)});
 pod.querySelector('.vel').addEventListener('click',function(){vel=(vel+1)%VEL.length;audio.playbackRate=VEL[vel];this.textContent=String(VEL[vel]).replace('.',',')+'×'});
 pod.querySelector('.cn-pod-barra').addEventListener('click',function(e){var r=this.getBoundingClientRect();if(audio.duration)audio.currentTime=(e.clientX-r.left)/r.width*audio.duration});
 pod.querySelector('.cn-pod-lista').addEventListener('click',function(e){var b=e.target.closest('button[data-i]');if(!b)return;elegir(+b.getAttribute('data-i'),true)});
 audio.addEventListener('timeupdate',pintarTiempo);audio.addEventListener('ended',function(){if(datos&&prog<datos.length-1)elegir(prog+1,true);else{sonando=false;estado()}});
 audio.addEventListener('play',function(){sonando=true;estado()});audio.addEventListener('pause',function(){sonando=false;estado()});
 audio.addEventListener('error',function(){if(audio.getAttribute('src'))pod.querySelector('.cn-pod-linea').textContent=T('Este programa no se pudo cargar. Prueba con otro o vuelve en unos minutos.','This show could not load. Try another one.')});
 textos()}
function textos(){if(!pod)return;pod.querySelector('.cn-pod-vol').textContent=T('← Volver al Índice','← Back to the index');
 var l=pod.querySelectorAll('.cn-pod-l small');l[0].textContent=T('conducción','host');l[1].textContent=T('análisis','analysis');
 pod.querySelector('.ant').setAttribute('aria-label',T('Frase anterior','Previous line'));pod.querySelector('.sig').setAttribute('aria-label',T('Frase siguiente','Next line'));
 pod.querySelector('.vel').setAttribute('aria-label',T('Velocidad','Speed'));estado()}
function cargar(){if(datos)return Promise.resolve(datos);var li=pod.querySelector('.cn-pod-lista');li.innerHTML='<li class="cn-pod-vacio">'+T('Sintonizando Radio Cofradía…','Tuning in…')+'</li>';
 return fetch('/radio-cofradia/indice.json',{credentials:'omit'}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){
  datos=(j.programas||[]).filter(function(p){return p&&p.id&&p.seg});if(!datos.length)throw 0;datos.sort(function(a,b){return(a.h||'').localeCompare(b.h||'')});
  prog=deLaHora(datos);lista();pintar();return datos})
 .catch(function(){li.innerHTML='<li class="cn-pod-vacio">'+T('Los programas de hoy todavía no están listos. Vuelve en un rato.',"Today's shows are not ready yet.")+'</li>';throw 0})}
function lista(){pod.querySelector('.cn-pod-lista').innerHTML=datos.map(function(p,i){return'<li><button type="button" data-i="'+i+'"'+(i===prog?' aria-current="true"':'')+'><span class="h">'+esc(p.h||'')+'</span><span>'+esc(p.t)+'<small>'+esc(p.b||'')+'</small></span><span class="d">'+mmss(p.seg)+'</span></button></li>'}).join('')}
function pintar(){var p=datos[prog];pod.querySelector('.cn-pod-k').textContent=p.k||'';pod.querySelector('.cn-pod-t').textContent=p.t;
 [].forEach.call(pod.querySelectorAll('.cn-pod-lista button'),function(b){b.setAttribute('aria-current',+b.getAttribute('data-i')===prog?'true':'false')});pintarTiempo()}
function turnoEn(p,t){var k=0,m=p.marcas||[];for(var i=0;i<m.length;i++){var g=(p.g||[])[i]||{};if(m[i]<=t+.05&&g.o!=='b')k=i}return k}
function pintarTiempo(){if(!datos)return;var p=datos[prog],propio=audio.getAttribute('data-p')===p.id,t=propio?audio.currentTime:0,d=propio&&audio.duration?audio.duration:p.seg;
 lin=turnoEn(p,t);var g=(p.g||[])[lin];pod.querySelector('.cn-pod-linea').innerHTML=g?'<b>'+NOM[g.q]+':</b> '+esc(g.t):'';
 pod.querySelector('.cn-pod-barra i').style.width=(d?Math.min(100,t/d*100):0)+'%';pod.querySelector('.cn-pod-pos').textContent=mmss(t)+' '+T('de','of')+' '+mmss(d);
 [].forEach.call(pod.querySelectorAll('.cn-pod-l'),function(e){e.classList.toggle('habla',sonando&&!!g&&e.getAttribute('data-q')===g.q)})}
function estado(){if(!pod)return;pod.classList.toggle('on',sonando);pod.querySelector('.ea').textContent=sonando?T('AL AIRE','ON AIR'):T('FUERA DEL AIRE','OFF AIR');
 var b=pod.querySelector('.play');b.innerHTML=sonando?I_PAUSA:I_PLAY;b.setAttribute('aria-label',sonando?T('Pausar','Pause'):T('Escuchar','Play'));pintarTiempo()}
function poner(){var p=datos[prog];if(audio.getAttribute('data-p')!==p.id){audio.src='/radio-cofradia/'+p.id+'.mp3';audio.setAttribute('data-p',p.id);audio.playbackRate=VEL[vel]}}
function alternar(){if(!datos)return;if(sonando){audio.pause();return}poner();
 try{D.querySelectorAll('audio').forEach(function(a){if(a!==audio&&!a.paused)a.pause()});if(window.speechSynthesis)speechSynthesis.cancel()}catch(_){}
 audio.play().catch(function(){})}
function elegir(i,tocar){prog=i;audio.pause();audio.removeAttribute('data-p');audio.removeAttribute('src');try{audio.load()}catch(_){}pintar();if(tocar){poner();audio.play().catch(function(){})}}
function saltar(d){if(!datos)return;var p=datos[prog],m=p.marcas||[],j=lin+d;while(j>0&&j<m.length&&((p.g||[])[j]||{}).o==='b')j+=d;if(j<0||j>=m.length)return;
 poner();var ir=function(){audio.currentTime=m[j]||0;pintarTiempo()};if(audio.readyState>=1)ir();else audio.addEventListener('loadedmetadata',ir,{once:true});if(!sonando)audio.load()}
function entrar(){ocultos=[];var n=pod.nextElementSibling;var dial=car.nextElementSibling;
 [].forEach.call(hoja.children,function(e){if(e!==car&&e!==pod&&!e.matches('.cn-cab')&&car.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING&&!e.hidden){e.hidden=true;e.setAttribute('data-pod-oculto','');ocultos.push(e)}});
 pod.hidden=false;btn.setAttribute('aria-pressed','true');cargar().catch(function(){});try{window.cnEv&&window.cnEv('podcast_abrir')}catch(_){}}
function salir(){ocultos.forEach(function(e){e.hidden=false;e.removeAttribute('data-pod-oculto')});ocultos=[];pod.hidden=true;btn.setAttribute('aria-pressed','false')}
(function esperar(){hoja=D.querySelector('#cnMenu .cn-hoja');rap=hoja&&hoja.querySelector('.cn-rap');
 if(!rap){if(++intentos<40)setTimeout(esperar,250);return}
 armarCarrusel();armarBoton();armarVista();
 try{new MutationObserver(textos).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(_){}
 if(/[?&]podcast=1\b/.test(location.search)){var m=D.getElementById('cnMenu');setTimeout(entrar,300)}})();
})();
