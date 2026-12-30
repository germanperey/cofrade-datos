// 25-11-2026 · Vuelos en vivo (Germán, 00:40: «el Auditor que revisa cada 3 horas debe también actualizar los vuelos aéreos (Salidas y
// Llegadas) colocando el status actualizado de cada vuelo y el horario confirmado»).
// La edición sale a las 07:00 con el estado de esa hora. El pulso de GitHub relee cada 2 horas el tablero público de Flight-Status de
// los 5 aeropuertos y deja datos/vuelos-vivo.json (sitio: /vuelos-vivo.json). En la edición de HOY este script pone, vuelo por vuelo
// (número y hora programada), el estado actual y la hora confirmada, y avisa en cada aeropuerto a qué hora se actualizó; se repite cada
// 10 minutos mientras la página está abierta. En TODAS las ediciones traduce al español los estados que la fuente dejó en inglés
// («Expected», «In Air», «Arrived on …»). Si no hay datos nuevos, la tabla queda tal como salió.
const VUELOS_VIVO_JS = `<script>(function(){'use strict';var D=document,R=D.documentElement;if(!D.getElementById('vuelos')||window.__vv)return;window.__vv=1;
var E={programado:['Programado','Scheduled','#FADA5E','#3B2A00'],retrasado:['Retrasado','Delayed','#A84E0A','#FFFFFF'],cancelado:['Cancelado','Cancelled','#B3261E','#FFFFFF'],
ruta:['En ruta','En route','#1F5FAF','#FFFFFF'],arribado:['Arribado','Arrived','#1E7B4F','#FFFFFF'],embarcando:['Embarcando','Boarding','#1F5FAF','#FFFFFF'],
desviado:['Desviado','Diverted','#B3261E','#FFFFFF'],checkin:['Check-in','Check-in','#56677F','#FFFFFF'],puerta:['Puerta cerrada','Gate closed','#1F5FAF','#FFFFFF'],enpuerta:['En puerta','At gate','#1F5FAF','#FFFFFF'],
sininfo:['Sin información reciente','No recent info','#56677F','#FFFFFF']};
function clave(t){t=String(t||'').toLowerCase().trim();if(!t)return null;if(/cancel/.test(t))return'cancelado';if(/divert/.test(t))return'desviado';if(/delay/.test(t))return'retrasado';
if(/no recent info/.test(t))return'sininfo';if(/board/.test(t))return'embarcando';if(/gate clos|final call/.test(t))return'puerta';if(/in gate|at gate/.test(t))return'enpuerta';if(/check.?in/.test(t))return'checkin';
if(/arriv|landed/.test(t))return'arribado';if(/in air|en ?route|airborne|departed/.test(t))return'ruta';if(/scheduled|expected|on time|estimated/.test(t))return'programado';return null}
var en=function(){return /^en/i.test(R.lang||'')};
function fmtFecha(f){var m=/(\\d{4})-(\\d{2})-(\\d{2})/.exec(f||'');return m?m[3]+'-'+m[2]:''}
function chip(viejo,k,extra,titulo){var e=E[k],s=D.createElement('span');s.className='estado-v vv-chip';s.setAttribute('data-no-tr','');s.setAttribute('translate','no');
s.setAttribute('data-vk',k);if(extra)s.setAttribute('data-vx',extra);s.style.background=e[2];s.style.color=e[3];if(titulo)s.title=titulo;s.textContent=e[en()?1:0]+(extra?' ('+extra+')':'');viejo.replaceWith(s);return s}
// Regla 609 (27-12-2026): el botón del aeropuerto decía en alemán «458 Abflüge und 459 Ankünfte · 2 verspätet · 2 con retraso» (y la voz lo
// leía con la del aparato en EN, PT, FR y DE). El conteo de la edición ya venía traducido y este script le pegaba otro en español. Ahora se
// quita cualquier conteo de atrasos del texto (en los 5 idiomas) y el del momento va en su propia etiqueta, en el idioma de la página.
var RET={es:'con retraso',en:'delayed',pt:'com atraso',fr:'avec retard',de:'verspätet'},QRET=/\\s*[·,]\\s*\\d+\\s+(con retraso|delayed|com atraso|avec retard|verspätet).*$/i;
function lg(){var l=String(R.lang||'es').slice(0,2).toLowerCase();return RET[l]?l:'es'}
function ponerRet(bt,ret){if(ret!=null)bt.setAttribute('data-vvr',ret);ret=+bt.getAttribute('data-vvr')||0;
[].forEach.call(bt.childNodes,function(c){if(c.nodeType===3&&QRET.test(c.nodeValue))c.nodeValue=c.nodeValue.replace(QRET,'')});
var s=bt.querySelector('.vv-ret');if(!s){s=D.createElement('span');s.className='vv-ret';s.setAttribute('data-no-tr','');s.setAttribute('translate','no');bt.appendChild(s)}
s.textContent=ret?' · '+ret+' '+RET[lg()]:''}
function reRet(){[].forEach.call(D.querySelectorAll('.ciudad-btn[data-grupo=vuelos] .mf[data-vvr]'),function(b){ponerRet(b)})}
function reidioma(){reRet();[].forEach.call(D.querySelectorAll('#vuelos .vv-chip'),function(s){var e=E[s.getAttribute('data-vk')];if(!e)return;var x=s.getAttribute('data-vx');s.textContent=e[en()?1:0]+(x?' ('+x+')':'')});
[].forEach.call(D.querySelectorAll('#vuelos .vv-nota'),function(p){p.textContent=p.getAttribute(en()?'data-en':'data-es')});
[].forEach.call(D.querySelectorAll('#vuelos .fv-pref[data-vvh]'),function(p){p.textContent=(en()?'At ':'A las ')+p.getAttribute('data-vvh')+' (Flight-Status)'})}
// 1) estados en inglés que quedaron en la edición → español (todas las ediciones)
function traducir(){[].forEach.call(D.querySelectorAll('#vuelos table.vuelos .estado-v:not(.vv-chip)'),function(s){var t=(s.textContent||'').trim();
if(!/^[A-Za-z][A-Za-z \\-]+( on \\d{4}-\\d{2}-\\d{2})?$/.test(t)||/^(Programado|Retrasado|Cancelado|Arribado|Embarcando|Desviado)$/.test(t))return;var k=clave(t);if(!k)return;
var m=/ on (\\d{4}-\\d{2}-\\d{2})$/.exec(t);chip(s,k,m?fmtFecha(m[1]):'','estado informado por la fuente: '+t)})}
// 2) estado y hora confirmada al momento, solo en la edición de hoy
var F=(location.pathname.match(/\\d{4}-\\d{2}-\\d{2}/)||[''])[0],HOY='';try{HOY=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date())}catch(_){HOY=''}
function mins(t){var m=/(\\d{2}):(\\d{2})/.exec(t||'');return m?(+m[1])*60+(+m[2]):NaN}
// Regla 714: una observación ADS-B («VUELO|*», hora en que se vio) vale para la fila cuya hora programada calza con esa observación
function ventana(tb,k,d){if(isNaN(d))return false;if(tb==='salidas')return k==='ruta'&&d>=-45&&d<=300;if(k==='ruta')return d>=-300&&d<=90;if(k==='arribado')return d>=-90&&d<=360;return false}
function hhmm(iso){var m=/T(\\d{2}:\\d{2})/.exec(iso||'');return m?m[1]:''}
function aplicar(d){if(!d||d.fecha!==F||!d.aeropuertos)return;var hora=hhmm(d.generado);
[].forEach.call(D.querySelectorAll('.panel-ciudad[data-grupo=vuelos]'),function(pn){var A=d.aeropuertos[pn.getAttribute('data-k')];if(!A)return;var n=0,ret=0,can=0,na=0;
var tb=pn.querySelectorAll('.dos table.vuelos');[['salidas',tb[0]],['llegadas',tb[1]]].forEach(function(par){var M=A[par[0]],t=par[1];if(!M||!t)return;
var porNum={},lista={};Object.keys(M).forEach(function(k){var p=k.split('|');if(p[1]==='*')return;var v=p[0];porNum[v]=porNum[v]?'*':k;(lista[v]=lista[v]||[]).push(k)});
var filas=[].slice.call(t.tBodies[0]?t.tBodies[0].rows:[]),cuenta={};filas.forEach(function(tr){var b=tr.cells[1]&&tr.cells[1].querySelector('b');if(b){var v=b.textContent.trim();cuenta[v]=(cuenta[v]||0)+1}});
filas.forEach(function(tr){if(tr.cells.length<5)return;var b=tr.cells[1].querySelector('b');if(!b)return;var v=b.textContent.trim(),h=(/(\\d{2}:\\d{2})/.exec(tr.cells[0].textContent)||[])[1];
var k=v+'|'+h,x=M[k],hab=tr.classList.contains('fv-hab');if(!x&&cuenta[v]===1&&porNum[v]&&porNum[v]!=='*')x=M[porNum[v]];
// Regla 714: el «Itinerario habitual» trae una hora aproximada (≈): se toma el mismo vuelo con la hora más cercana (hasta 4 horas)
if(!x&&hab&&lista[v]&&h){var mej=null,dm=241;lista[v].forEach(function(kk){var dd=Math.abs(mins(kk.split('|')[1])-mins(h));if(dd<dm){dm=dd;mej=kk}});if(mej)x=M[mej]}
if(!x&&h){var s2=M[v+'|*'];if(s2&&s2.t&&ventana(par[0],clave(s2.e),mins(s2.t)-mins(h)))x=s2}
if(!x)return;var est=clave(x.e);
if(x.c){var conf=tr.cells[3],firme=est==='ruta'||est==='arribado'||est==='cancelado'||est==='desviado';conf.textContent=x.c;
if(!firme){var e=D.createElement('span');e.className='sub vv-est';e.textContent='est.';conf.appendChild(D.createTextNode(' '));conf.appendChild(e)}
var mk=tr.cells[0],cm=mk.querySelector('.fv-conf-m');if(!cm){cm=D.createElement('span');cm.className='fv-conf-m';mk.appendChild(cm)}cm.textContent='conf. '+x.c;
if(mk.firstChild&&mk.firstChild.nodeType===3)mk.firstChild.textContent=mk.firstChild.textContent.replace(/^≈\\s*/,'');tr.classList.remove('fv-hab')}
var ap=String(pn.getAttribute('data-k')||'').toUpperCase(),dc=tr.cells[2],ib=dc&&dc.querySelector('.iata');if(x.i&&x.l&&ib&&ib.textContent.indexOf('('+ap+')')>=0&&x.i!==ap){dc.textContent='';dc.appendChild(D.createTextNode(x.l+' '));var nb=D.createElement('b');nb.className='iata';nb.textContent='('+x.i+')';dc.appendChild(nb)}
if(est){var ch=tr.querySelector('.estado-v');if(ch)chip(ch,est,'',(x.f==='adsb'?'visto a las '+x.t+' por los transpondedores de los aviones (ADS-B, adsb.lol, ODbL)':'actualizado a las '+hora+' con '+(x.f==='avionio'?'Avionio':'Flight-Status'))+((+x.n||1)>1&&x.fs?' · confirmado por '+x.n+' fuentes: '+x.fs.join(', '):'')+(x.nota?' · '+x.nota:''));tr.removeAttribute('data-v')}
if(x.f==='adsb')na++;
if(est==='retrasado')ret++;if(est==='cancelado'||est==='desviado')can++;n++})});
if(!n)return;var nota=pn.querySelector('.vv-nota');if(!nota){nota=D.createElement('p');nota.className='sub vv-nota';nota.setAttribute('data-no-tr','');var ref=pn.querySelector('.fv-resumen')||pn.querySelector('.ciudad-tit');if(ref)ref.parentNode.insertBefore(nota,ref.nextSibling)}
nota.setAttribute('data-es','Actualizado a las '+hora+' con Flight-Status: '+n+' vuelos con su estado y hora confirmada'+(na?' ('+na+' con los transpondedores de los aviones: ADS-B abierto de adsb.lol)':'')+(ret?' · '+ret+' con retraso':'')+(can?' · '+can+' cancelado(s) o desviado(s)':'')+'. Antes de ir al aeropuerto, confirma con tu aerolínea.');
nota.setAttribute('data-en','Updated at '+hora+' with Flight-Status: '+n+' flights with their status and confirmed time'+(na?' ('+na+' from aircraft transponders: open ADS-B data from adsb.lol)':'')+(ret?' · '+ret+' delayed':'')+(can?' · '+can+' cancelled or diverted':'')+'. Before going to the airport, check with your airline.');
var FU=(d.fuentes||[]).filter(function(z){return z!=='Flight-Status'});if(FU.length){nota.setAttribute('data-es',nota.getAttribute('data-es')+' Verificado además con '+FU.join(' y ')+'.');nota.setAttribute('data-en',nota.getAttribute('data-en')+' Also checked against '+FU.join(' and ')+'.')}
nota.textContent=nota.getAttribute(en()?'data-en':'data-es');
var bt=D.querySelector('.ciudad-btn[data-grupo=vuelos][data-k="'+pn.getAttribute('data-k')+'"] .mf');if(bt)ponerRet(bt,ret);
var r=pn.querySelector('.fv-c-ruta'),a=pn.querySelector('.fv-c-arr'),p=pn.querySelector('.fv-pref');var c=function(t,k){return t?[].filter.call(t.querySelectorAll('.estado-v'),function(s){return s.getAttribute('data-vk')===k||(!s.classList.contains('vv-chip')&&s.textContent.trim().indexOf(E[k][0])===0)}).length:0};
if(r)r.textContent=c(tb[0],'ruta');if(a)a.textContent=c(tb[1],'arribado');if(p){p.setAttribute('data-vvh',hora);p.setAttribute('data-no-tr','');p.textContent=(en()?'At ':'A las ')+hora+' (Flight-Status)'}})}
function leer(){if(!F||F!==HOY||!window.fetch)return;fetch('/vuelos-vivo.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(d){try{aplicar(d)}catch(e){try{console.warn('Vuelos en vivo:',e)}catch(_){}}}).catch(function(){})}
function iniciar(){try{traducir()}catch(e){}leer();setInterval(leer,600000)}
D.addEventListener('cofrade-idioma',function(){setTimeout(reidioma,0)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(reRet,0)});
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',iniciar);else iniciar()})();</script>`;
