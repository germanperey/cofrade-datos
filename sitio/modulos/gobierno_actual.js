// 27-11-2026 · Germán: «revisa también, que toda la sección "2. Política y Actualidad" se esté actualizando diariamente, los avances del
// gobierno, los gráficos, las votaciones Parlamentarias, etc.» y luego «sí al agente de gobierno». Las 8 promesas del gobierno en curso
// salían de un archivo fijo de la Skill (estados al 15-10-2026). Ahora la tarea «Agente de gobierno» las revisa lunes y jueves y las
// guarda en datos/gobierno-actual.json (herramientas/gobierno_actual.py); el sitio pone la versión vigente a la fecha de cada edición
// sobre la tabla del gobierno, el impacto en la ciudadanía, los dos indicadores de avance y la barra del gráfico. En los dos idiomas.
const GOB_RAW = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/datos/gobierno-actual.json";

async function gobiernoActualJson() {
  const r = await fetch(GOB_RAW, { cf: { cacheTtl: 600, cacheEverything: true } });
  return new Response(r.ok ? r.body : "{}", { status: r.ok ? 200 : 503, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=600" } });
}

const GOBIERNO_JS = "var m=location.pathname.match(/(\\d{4}-\\d{2}-\\d{2})/);if(!m||m[1]<'2026-11-27')return;var ed=m[1];"
  + "var panel=D.querySelector('.gob-panel[data-k=\"kast\"]');if(!panel||!window.fetch)return;"
  + "function esc(t){var d=D.createElement('div');d.textContent=t==null?'':String(t);return d.innerHTML}"
  + "function bil(es,en){return '<span class=\"cn-es\" lang=\"es\">'+es+'</span><span class=\"cn-en\" lang=\"en\">'+en+'</span>'}"
  + "function dm(f){return f?f.slice(8,10)+'-'+f.slice(5,7)+'-'+f.slice(0,4):''}var MES=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];function dmEn(f){return f?MES[+f.slice(5,7)-1]+' '+(+f.slice(8,10))+', '+f.slice(0,4):''}"
  + "function n(v){return String(v).replace('.',',')}"
  // Regla 510 (22-12-2026, Germán 01:10: «Este gráfico no está actualizado, porque el desempleo está en 10%... Tampoco está actualizado
  // el Crecimiento del PIB y la Inflación» y «Tampoco está actualizada esta tabla»). Las cifras de hoy del gobierno en curso venían
  // fijas en la Skill (septiembre). Ahora viven en datos/gobierno-actual.json → «macro» (versiones con fecha, cada cifra con su fuente);
  // el sitio pone la vigente a la fecha de cada edición en la tabla «Impacto económico del período», la cifra del PIB de la tarjeta,
  // el sueldo mínimo real y la barra «Kast (hoy)» del gráfico «Impacto económico de cada gobierno».
  + "function macro(G){var M=(G.macro||[]).filter(function(v){return v.fecha<=ed}).pop();if(!M)return;"
  + "var f1e=function(v){return (Math.round(v*10)/10).toFixed(1)},f1=function(v){return f1e(v).replace('.',',')};"
  + "var tb=panel.querySelector('table.gob-mac'),R={pib:/^\\s*(Crecimiento del PIB|GDP growth)/i,inflacion:/^\\s*(Inflaci|Inflation)/i,desempleo:/^\\s*(Desempleo|Unemployment)/i,deuda:/^\\s*(Deuda p|Public debt)/i};"
  + "if(tb)[].forEach.call(tb.querySelectorAll('tbody tr'),function(tr){var td=tr.querySelectorAll('td');if(td.length<3)return;var et=td[0].textContent;"
  + "Object.keys(R).forEach(function(k){if(R[k].test(et)&&M[k]&&typeof M[k].valor==='number'){td[2].setAttribute('data-no-tr','');td[2].setAttribute('translate','no');td[2].title=M[k].texto||'';"
  + "td[2].innerHTML=bil(f1(M[k].valor)+'%',f1e(M[k].valor)+'%')}});"
  + "if(/Sueldo m|minimum wage/i.test(et)&&M.inflacion){var sh=+(td[1].textContent.replace(/[^\\d]/g,'')),sf=+(td[2].textContent.split('(')[0].replace(/[^\\d]/g,''));"
  + "if(sh&&sf){var r=((sf/sh)/(1+M.inflacion.valor/100)-1)*100,pf=(r>=0?'+':''),t=td[2].textContent.split('(')[0].trim();td[2].setAttribute('data-no-tr','');"
  + "td[2].innerHTML=bil(esc(t)+' ('+pf+f1(r)+'% real)',esc(t.replace(/\\./g,',').replace('pesos','pesos'))+' ('+pf+f1e(r)+'% real)')}}});"
  + "if(tb&&!D.getElementById('cnGobMac')){var fu=['pib','inflacion','desempleo','deuda'].filter(function(k){return M[k]&&M[k].url}).map(function(k){"
  + "return '<a href=\"'+esc(M[k].url)+'\" target=\"_blank\" rel=\"noopener\">'+esc(M[k].texto)+'</a>'}).join(' · ');"
  + "(tb.closest('.tabla')||tb).insertAdjacentHTML('afterend','<p class=\"sub\" id=\"cnGobMac\" data-no-tr translate=\"no\" style=\"margin:6px 0 10px\">'+bil('Cifras de hoy al '+dm(M.fecha)+': ','Today\\'s figures as of '+dmEn(M.fecha)+': ')+fu+'</p>')}"
  + "[].forEach.call(D.querySelectorAll('.gob-impc'),function(c){var nm=c.querySelector('.gob-impn'),pb=c.querySelector('.gob-imppib');if(nm&&pb&&/^\\s*Kast/.test(nm.textContent)&&M.pib){"
  + "var tx=pb.textContent.replace(/-?\\d+([,.]\\d+)?%/,/^\\s*GDP/.test(pb.textContent)?f1e(M.pib.valor)+'%':f1(M.pib.valor)+'%');if(tx!==pb.textContent)pb.textContent=tx}});"
  + "function graf(){var el=D.getElementById('gGobMacro'),c=el&&window.echarts&&echarts.getInstanceByDom(el);if(!c)return;var o=c.getOption(),x=(Array.isArray(o.xAxis)?o.xAxis[0]:o.xAxis)||{},i=(x.data||[]).length-1;"
  + "if(i<0||!/Kast/.test(String(x.data[i])))return;var K=['pib','inflacion','desempleo','deuda'],cambia=false,S=(o.series||[]).map(function(se,j){var d=(se.data||[]).slice(),m=M[K[j]];"
  + "if(m&&typeof m.valor==='number'){var v=Math.round(m.valor*10)/10,ac=d[i]&&typeof d[i]==='object'?d[i].value:d[i];if(ac!==v){d[i]=v;cambia=true}}return {data:d}});if(cambia)c.setOption({series:S})}"
  + "graf();setInterval(graf,1500)}"
  // Regla 528 (22-12-2026, Germán 08:32: «Falta ingresar la crisis por la contaminación de las aguas del Río Mapocho por Angloamerican
  // en su Mina "Los Bronces"»). Las crisis del gobierno en curso venían solo de la base fija de la Skill. Ahora las nuevas viven en
  // datos/gobierno-actual.json → «crisis» (cada una con fuentes y la fecha «desde» en que se verificó) y el sitio las suma al gráfico
  // «Las principales crisis de cada gobierno» (burbuja, recuadro y lista de la zona) y a la lista «Crisis que enfrentó» de Kast. No se
  // duplica si la edición ya la trae.
  + "function crisis(G){var L=(G.crisis||[]).filter(function(c){return c.desde<=ed&&c.nombre});if(!L.length)return;var en=/^en/.test(D.documentElement.lang),gb=null;"
  + "try{gb=(typeof GB!=='undefined'&&GB&&GB.crisis)?GB:null}catch(e){}"
  + "var ul=panel.querySelector('ul.gob-crisis'),clave=function(t){return String(t||'').toLowerCase().replace(/[^a-z0-9ñ]+/g,' ').split(' ').filter(function(w){return w.length>5}).slice(0,3).join(' ')};"
  + "L.forEach(function(c){var k=clave(c.nombre),ya=function(t){return clave(t)===k||(/mapocho/i.test(c.nombre)&&/mapocho/i.test(t||''))};"
  + "if(gb&&!gb.crisis.some(function(x){return x[1]==='Kast'&&ya(x[4])}))gb.crisis.push([c.fecha,'Kast',c.tam||11,c.color||'#2F6EA5',en?c.nombre_en:c.nombre,en?'Ongoing':'En curso',en?c.magnitud_en:c.magnitud,en?c.rol_en:c.rol]);"
  + "if(ul&&![].some.call(ul.querySelectorAll('li b'),function(b){return ya(b.textContent)})){var f=(c.fuentes||[])[0]||'';"
  + "ul.insertAdjacentHTML('beforeend','<li data-no-tr translate=\"no\"><span class=\"gob-ev\" style=\"--ev:'+esc(c.color||'#2F6EA5')+'\">'+bil('En curso','Ongoing')+'</span> <b>'+bil(esc(c.nombre),esc(c.nombre_en))+'</b> '"
  + "+'<span class=\"sub\">('+bil(dm(c.fecha),dmEn(c.fecha))+')</span><br><span class=\"gob-rol\"><b>'+bil('Rol del gobierno:','Government role:')+'</b> '+bil(esc(c.rol),esc(c.rol_en))+'</span>'"
  + "+(c.resultado?'<br><span class=\"sub\"><b>'+bil('Resultado:','Outcome:')+'</b> '+bil(esc(c.resultado),esc(c.resultado_en))+'</span>':'')"
  + "+'<br><span class=\"sub\"><b>'+bil('Evaluación:','Assessment:')+'</b> '+bil(esc(c.resumen),esc(c.resumen_en))+' '"
  + "+(c.fuentes||[]).map(function(u,i){return '<a href=\"'+esc(u)+'\" target=\"_blank\" rel=\"noopener\">'+bil('fuente','source')+(i?' '+(i+1):'')+'</a>'}).join(' · ')+'</span></li>')}});"
  + "function upd(){var el=D.getElementById('gGobCrisis'),ch=el&&window.echarts&&echarts.getInstanceByDom(el);if(!ch||ch.__cn528)return;var s0=(ch.getOption().series||[])[0];if(!s0||!s0.data)return;var C=s0.data.map(function(x){return x&&x.c}).filter(Boolean),n0=C.length;L.forEach(function(c){var k=clave(c.nombre);if(!C.some(function(x){return x[1]==='Kast'&&(clave(x[4])===k||(/mapocho/i.test(c.nombre)&&/mapocho/i.test(x[4]||'')))}))C.push([c.fecha,'Kast',c.tam||11,c.color||'#2F6EA5',en?c.nombre_en:c.nombre,en?'Ongoing':'En curso',en?c.magnitud_en:c.magnitud,en?c.rol_en:c.rol])});ch.__cn528=1;if(C.length===n0)return;var ang=el.clientWidth<560,Z={span:0},DIA=864e5,MES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];ch.setOption({xAxis:{axisLabel:{formatter:function(v){var d=new Date(v);return Z.span&&Z.span<1100*DIA?MES[d.getMonth()]+' '+d.getFullYear():String(d.getFullYear())}}},series:[{data:C.map(function(c){return {value:[c[0],c[1]],symbolSize:ang?c[2]*.75:c[2],c:c,itemStyle:{color:c[3],opacity:.85,borderColor:'#fff',borderWidth:1}}})}]});var b0=D.getElementById('gGobCrisisSel');if(!b0)return;var box=b0.cloneNode(false);box.hidden=true;b0.parentNode.replaceChild(box,b0);ch.off('click');var t=function(c){return Date.parse(c[0])},fe=function(c){return c[0].split('-').reverse().join('-')},rad=function(i){return (ang?C[i][2]*.75:C[i][2])/2},px=function(i){return ch.convertToPixel({seriesIndex:0},[C[i][0],C[i][1]])};var grupo=function(i){var fila=C.map(function(c,k){return k}).filter(function(k){return C[k][1]===C[i][1]}).sort(function(a,b){return t(C[a])-t(C[b])}),g=[i],cambio=true;while(cambio){cambio=false;fila.forEach(function(k){if(g.indexOf(k)>=0)return;var xk=px(k)[0];if(g.some(function(j){return Math.abs(px(j)[0]-xk)<=rad(j)+rad(k)+4})){g.push(k);cambio=true}})}return g.sort(function(a,b){return t(C[a])-t(C[b])||a-b})};var marcar=function(i){ch.dispatchAction({type:'downplay',seriesIndex:0});if(i!=null)ch.dispatchAction({type:'highlight',seriesIndex:0,dataIndex:i})};var det=function(i){var c=C[i];return '<div class=\"gob-zdet\"><p class=\"gob-ztit\"><i style=\"background:'+esc(c[3])+'\"></i>'+esc(c[4])+'</p><p class=\"gob-zmeta\">'+esc(fe(c))+' · '+esc(c[1])+' · <b>Evaluación:</b> '+esc(c[5])+'</p>'+(c[6]?'<p>'+esc(c[6])+'</p>':'')+(c[7]?'<p><i>'+esc(c[7])+'</i></p>':'')+'</div>'};var lista=[],eleg=null;var pintar=function(){box.innerHTML=(lista.length>1?'<p class=\"gob-zcab\"><b>'+lista.length+' crisis en esta zona</b> · toca la que quieres ver</p><div class=\"gob-zlista\">'+lista.map(function(i){return '<button type=\"button\" class=\"gob-zbtn\" data-i=\"'+i+'\" aria-pressed=\"'+(i===eleg)+'\"><i style=\"background:'+esc(C[i][3])+'\"></i>'+esc(C[i][4])+' <small>'+esc(fe(C[i]))+'</small></button>'}).join('')+'</div>':'')+(eleg!=null?det(eleg):'')+'<div class=\"gob-zpie\"><button type=\"button\" class=\"gob-zbtn gob-zvolver\">Ver todos los gobiernos</button></div>';box.hidden=false;marcar(eleg);var r=box.getBoundingClientRect();if(r.top>innerHeight-80)box.scrollIntoView({block:'nearest',behavior:'smooth'})};var acercar=function(g){var a=Math.min.apply(null,g.map(function(k){return t(C[k])})),b=Math.max.apply(null,g.map(function(k){return t(C[k])})),pad=Math.max((b-a)*.6,120*DIA);Z.span=(b-a)+2*pad;ch.dispatchAction({type:'dataZoom',startValue:a-pad,endValue:b+pad})};var volver=function(){Z.span=0;lista=[];eleg=null;ch.dispatchAction({type:'dataZoom',start:0,end:100});marcar(null);box.hidden=true;box.innerHTML=''};ch.on('click',function(p){if(p.componentType!=='series')return;var i=p.dataIndex,g=grupo(i);ch.dispatchAction({type:'hideTip'});if(g.length>1){acercar(g);lista=g;eleg=null;setTimeout(pintar,60)}else{if(lista.indexOf(i)<0)lista=[i];eleg=i;pintar()}});box.addEventListener('click',function(ev){var b=ev.target.closest('.gob-zbtn');if(!b)return;if(b.classList.contains('gob-zvolver')){volver();return}eleg=+b.getAttribute('data-i');pintar()});window.__gobCrisisZoom={grupo:grupo,volver:volver,estado:function(){return {span:Z.span,lista:lista.slice(),elegida:eleg}}}}upd();setInterval(upd,1500)}"
  + "fetch('/gobierno-actual.json').then(function(r){return r.json()}).then(function(G){try{macro(G)}catch(e){}try{crisis(G)}catch(e){}"
  + "var V=(G.versiones||[]).filter(function(v){return v.fecha<=ed}).pop();if(!V||!V.promesas)return;"
  + "var P=V.promesas,pts=function(l){return P.reduce(function(s,p){return s+((!l||p.tipo==='ley')?({cumplida:1,parcial:.5}[p.estado]||0):0)},0)},IG=pts(false),LE=pts(true);"
  + "var ST={cumplida:['gob-ok','✓ Cumplida','✓ Fulfilled'],parcial:['gob-par','◐ Parcial','◐ Partial'],no:['gob-no','✗ No cumplida','✗ Not fulfilled']};"
  + "var tb=panel.querySelector('table.gob-prom tbody');if(tb){tb.setAttribute('data-no-tr','');tb.setAttribute('translate','no');tb.innerHTML=P.map(function(p){var s=ST[p.estado]||ST.no;"
  + "var f=p.fecha?bil(dm(p.fecha),dmEn(p.fecha)):(p.en_tramite?bil('En trámite','In progress'):bil('Pendiente','Pending'));"
  + "return '<tr><td><span class=\"gob-st '+s[0]+'\">'+bil(s[1],s[2])+'</span>'+(p.estado!=='no'?'<span class=\"gob-ig\">'+bil('a igual período','at the same point')+'</span>':'')+'</td>'"
  + "+'<td><b>'+bil(esc(p.eje),esc(p.eje_en))+'</b><br>'+bil(esc(p.texto),esc(p.texto_en))+'</td><td>'+f+'<br><span class=\"sub\">'+bil(esc(p.instrumento),esc(p.instrumento_en))+'</span></td>'"
  + "+'<td class=\"sub\">'+bil(esc(p.nota),esc(p.nota_en))+' <a href=\"'+esc(p.fuente)+'\" target=\"_blank\" rel=\"noopener\">'+bil('fuente','source')+'</a></td></tr>'}).join('')}"
  + "[].forEach.call(panel.querySelectorAll('.gob-grid b'),function(b){if(/Impacto en la ciudadan/i.test(b.textContent)&&V.impacto){var q=b.parentNode.querySelector('p');if(q){q.setAttribute('data-no-tr','');q.setAttribute('translate','no');q.innerHTML=bil(esc(V.impacto.es),esc(V.impacto.en))}}});"
  + "[].forEach.call(D.querySelectorAll('.gob-kpis .kpi'),function(k){var kn=(k.querySelector('.kn')||{}).textContent||'',kv=k.querySelector('.kv'),kf=k.querySelector('.kf');if(!kv)return;"
  + "if(/a igual per|at the same/i.test(kn)){kv.setAttribute('data-no-tr','');kv.innerHTML=bil(n(IG)+' de 8',IG+' of 8');if(kf){kf.setAttribute('data-no-tr','');kf.innerHTML=bil(Math.round(IG/8*100)+'% de sus 8 promesas emblemáticas',Math.round(IG/8*100)+'% of its 8 flagship promises')}}"
  + "else if(/ley publicada|enacted law|published law/i.test(kn)){kv.setAttribute('data-no-tr','');kv.innerHTML=bil(n(LE)+' de 8',LE+' of 8')}});"
  + "function barra(){var el=D.getElementById('gGobAvance'),c=el&&window.echarts&&echarts.getInstanceByDom(el);if(!c)return;var o=c.getOption(),A=function(x){return Array.isArray(x)?x[0]:x},y=A(o.yAxis),s=A(o.series);if(!y||!s||!y.data)return;"
  + "var i=y.data.indexOf('Kast'),md=window.__gobModo||'igual';if(i<0||!/^(igual|leyes|mandato)$/.test(md)||s.type!=='bar')return;var v=md==='leyes'?LE:IG,d=s.data.slice();"
  + "var it=typeof d[i]==='object'&&d[i]?Object.assign({},d[i]):{};if(it.value===v&&c.__cnGob)return;it.value=v;d[i]=it;"
  + "var tt=A(o.tooltip)||{},fo=tt.formatter;c.__cnGob=1;c.setOption({series:[{data:d}],tooltip:{formatter:function(p){if(p&&p.name==='Kast'){var en=/^en/.test(D.documentElement.lang);"
  + "return '<b>Kast</b>: <b>'+(en?v+' of 8':n(v)+' de 8')+'</b> '+(en?'promises':'promesas')+' ('+Math.round(v/8*100)+'%)<br>'+P.map(function(q){return (q.estado==='cumplida'?'✓':q.estado==='parcial'?'½':'○')+' '+esc(en?q.eje_en:q.eje)}).join('<br>')}"
  + "return typeof fo==='function'?fo.apply(this,arguments):''}}})}"
  // regla 359 (15-12-2026, Germán 05:03: «Estos gráficos hace bastante tiempo que no se ha actualizado.... Revisar, reparar, actualizar»):
  // el Agente de gobierno sí revisa lunes y jueves (última revisión 14-12-2026), pero ninguna promesa cambió de estado desde el 17-10-2026,
  // así que el gráfico se veía igual. Ahora la sección dice cuándo se revisó, cuándo es la próxima revisión, cuál fue el último avance y
  // qué está por venir (lo que sigue en trámite), en los dos idiomas: el lector ve que está al día aunque los números no se muevan.
  + "try{var kp=D.querySelector('.gob-kpis');if(kp&&!D.getElementById('cnGobRev')){var hoy=new Date(),pr=new Date(hoy);do{pr.setDate(pr.getDate()+1)}while(pr.getDay()!==1&&pr.getDay()!==4);"
  + "var iso=function(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)},DS=['domingo','lunes','martes','miércoles','jueves','viernes','sábado'],DE=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];"
  + "var ult=P.filter(function(q){return q.estado!=='no'&&q.fecha}).sort(function(a,b){return a.fecha<b.fecha?1:-1})[0],ven=P.filter(function(q){return q.estado!=='cumplida'&&/proyecto|despachad|tr[aá]mite/i.test(q.instrumento||'')});"
  + "var ed2=ed<iso(hoy)?ed:iso(hoy),pe=ed<iso(hoy)?'':' · '+bil('próxima revisión: '+DS[pr.getDay()]+' '+dm(iso(pr)),'next review: '+DE[pr.getDay()]+', '+dmEn(iso(pr)));"
  + "var h='<p class=\"sub cn-gob-rev\" id=\"cnGobRev\" data-no-tr translate=\"no\" style=\"margin:10px 0 4px\">'+bil('Revisado el '+dm(V.fecha)+' por el Agente de gobierno con fuentes oficiales (lunes y jueves)','Reviewed on '+dmEn(V.fecha)+' by the Government Agent with official sources (Mondays and Thursdays)')+pe"
  + "+(ult?'<br>'+bil('Último avance: '+esc(ult.eje)+' ('+dm(ult.fecha)+')','Latest progress: '+esc(ult.eje_en)+' ('+dmEn(ult.fecha)+')'):'')"
  + "+(ven.length?'<br>'+bil('Por venir: '+ven.map(function(q){return esc(q.eje)}).join(', ')+' (proyectos en el Congreso o por promulgar)','Coming up: '+ven.map(function(q){return esc(q.eje_en)}).join(', ')+' (bills in Congress or awaiting enactment)'):'')+'</p>';"
  + "kp.insertAdjacentHTML('afterend',h)}}catch(e){}"
  + "barra();setInterval(barra,1500)}).catch(function(){})";

// ---------------------------------------------------------------------------------------------------------------------------------
// Regla 361 (15-12-2026, Germán: «Verifica que las Naves o Buques que cruzan el "Estrecho de Magallanes" se actualice diariamente, en
// forma autónoma y automática... y debes tener más de una fuente»). herramientas/naves_estrecho.py (GitHub, 3 veces al día) junta las
// escalas de cruceros de cruisemapper.com, cruisetimetables.com y cruisedig.com, y las naves llegadas al puerto de Punta Arenas en las
// últimas 72 horas de maritimeoptima.com; las guarda en datos/estrecho-naves.json. Aquí el sitio pone ese día sobre la tabla «Naves del
// día por tipo» de la edición (cruceros, cargueros, petroleros, transbordadores y pesqueros), la frase de arriba del mapa y una línea con
// los próximos cruceros y las fuentes. En español e inglés. Las naves de la Armada nunca se muestran.
const NAVES_RAW = "https://raw.githubusercontent.com/germanperey/cofrade-datos/main/datos/estrecho-naves.json";
async function navesEstrechoJson() {
  const r = await fetch(NAVES_RAW, { cf: { cacheTtl: 600, cacheEverything: true } });
  return new Response(r.ok ? r.body : "{}", { status: r.ok ? 200 : 503, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=600" } });
}
const NAVES_JS = "(" + function () {
  var D = document, m = location.pathname.match(/(\d{4}-\d{2}-\d{2})/), tb0 = D.querySelector("table.naves");
  if (!m || !tb0 || !window.fetch) return;
  var ed = m[1];
  // regla 363 (15-12-2026 05:27, Germán): en el Índice, bajo «Mar y mareas», el subtema «Naves en Estrecho de Magallanes»
  (function () {
    var h = [].filter.call(D.querySelectorAll("h3.tabtit"), function (x) { return /Estrecho de Magallanes/.test(x.textContent); })[0];
    if (!h) return;
    if (!h.id) h.id = "estrecho";
    function rotulo() { var s = D.querySelector("#cnIdx .nv-ix"), l = String(D.documentElement.lang || "es").slice(0, 2); if (s) s.textContent = s.getAttribute("data-" + l) || s.getAttribute("data-es"); }
    function poner() {
      var I = D.getElementById("cnIdx"); if (!I) return false;
      if (I.querySelector('a[data-id="' + h.id + '"]')) return true;
      var r = I.querySelector('a[data-id="mar"]'); r = r && r.closest("li"); if (!r) return false;
      var li = D.createElement("li"), a = D.createElement("a"), sp = D.createElement("span");
      li.className = "cn-sub"; li.setAttribute("data-no-tr", ""); a.href = "#" + h.id; a.setAttribute("data-id", h.id);
      sp.className = "nv-ix"; sp.setAttribute("data-es", "Naves en Estrecho de Magallanes"); sp.setAttribute("data-en", "Ships in the Strait of Magellan");
      sp.setAttribute("data-pt", "Navios no Estreito de Magalhães"); sp.setAttribute("data-fr", "Navires dans le détroit de Magellan"); sp.setAttribute("data-de", "Schiffe in der Magellanstraße");   // regla 482
      a.appendChild(sp); li.appendChild(a); r.parentNode.insertBefore(li, r.nextSibling); rotulo(); return true;
    }
    D.addEventListener("cofrade-idioma", function () { setTimeout(rotulo, 0); });
    if (!poner()) { D.addEventListener("DOMContentLoaded", poner); addEventListener("load", poner); }
  })();
  function esc(t) { var d = D.createElement("div"); d.textContent = t == null ? "" : String(t); return d.innerHTML; }
  function bil(es, en) { return '<span class="cn-es" lang="es">' + es + '</span><span class="cn-en" lang="en">' + en + "</span>"; }
  var DS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"], DE = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  function dia(f) { var d = new Date(f + "T12:00:00"); return [DS[d.getDay()] + " " + f.slice(8, 10) + "-" + f.slice(5, 7), DE[d.getDay()] + " " + f.slice(8, 10) + "/" + f.slice(5, 7)]; }
  function fila(nombre, ruta, rutaEn, hora, horaEn, est, estEn, extra) {
    return '<tr data-cn-nave="1"><td class="nv-nombre"><b>' + esc(nombre) + "</b>" + (extra || "") + '<span class="nv-ruta-m">' + bil(ruta, rutaEn) + '</span></td><td class="nv-ruta">' + bil(ruta, rutaEn)
      + '</td><td class="nv-hora">' + bil(hora, horaEn) + '</td><td><span class="estado-n regular">' + bil(est, estEn) + "</span></td></tr>";
  }
  // 16-12-2026 (regla 376, Germán: «en el Mapa de "Estrecho de Magallanes" no están apareciendo los tipos de embarcaciones o buques que
  // transitan (como los Cargueros, Pesqueros, etc.)»). La edición solo dibujaba sus propias naves (los transbordadores). Ahora cada tipo
  // que trae el día (en puerto o con escala) aparece en el mapa con su silueta y color de la leyenda, frente a Punta Arenas, con su
  // nombre y cantidad; al tocarlo muestra cada nave. Posición ilustrativa (lo dice la nota bajo el mapa). En los 5 idiomas.
  var NV_TX = { es: ["Cruceros", "Cargueros", "Petroleros", "Transbordadores", "Pesqueros", "Remolcadores y apoyo", "en puerto o con escala hoy"],
    en: ["Cruise ships", "Cargo ships", "Tankers", "Ferries", "Fishing vessels", "Tugs and support", "in port or calling today"],
    pt: ["Cruzeiros", "Cargueiros", "Petroleiros", "Balsas", "Pesqueiros", "Rebocadores e apoio", "no porto ou com escala hoje"],
    fr: ["Paquebots", "Cargos", "Pétroliers", "Ferries", "Bateaux de pêche", "Remorqueurs et soutien", "au port ou en escale aujourd’hui"],
    de: ["Kreuzfahrtschiffe", "Frachter", "Tanker", "Fähren", "Fischereischiffe", "Schlepper und Versorger", "heute im Hafen oder mit Anlauf"] };
  function nvApoyoT() { var l = String(D.documentElement.lang || "es").slice(0, 2); return (NV_TX[l] || NV_TX.es)[5]; }
  var NV_K = ["crucero", "carguero", "petrolero", "transbordador", "pesquero", "apoyo"];
  var NV_POS = [[-70.62, -53.55], [-69.90, -53.42], [-70.30, -52.80], [-70.62, -53.02], [-71.05, -53.85], [-70.35, -53.95]];   // aguas del Estrecho: Paso Ancho, bahía Inútil, Segunda Angostura, frente a Punta Arenas, Canal Magdalena, Seno Almirantazgo
  var NV_ULT = null;
  function navesMapa(NM) {
    if (NM) NV_ULT = NM;
    NM = NV_ULT;
    var el = D.getElementById("gEstrecho");
    if (!NM || !el || !window.echarts || !echarts.getInstanceByDom) return;
    var c = echarts.getInstanceByDom(el);
    if (!c) { if (!navesMapa.n || navesMapa.n < 20) { navesMapa.n = (navesMapa.n || 0) + 1; setTimeout(navesMapa, 500); } return; }
    var leg = D.querySelectorAll(".leyenda-naves .ley-nave path"), S = {};
    NV_K.slice(0, 5).forEach(function (k, i) { if (leg[i]) S[k] = ["path://" + leg[i].getAttribute("d"), leg[i].getAttribute("fill")]; });
    S.apoyo = [S.carguero ? S.carguero[0] : "roundRect", "#5E6B5A"];
    // los tipos que la edición ya dibuja (sus transbordadores regulares) no se repiten
    var ya = {}, op = c.getOption && c.getOption();
    try { ((op && op.series && op.series[2] && op.series[2].data) || []).forEach(function (d) { ya[String(d.tipo || "").toLowerCase()] = 1; }); } catch (e) {}
    var l = String(D.documentElement.lang || "es").slice(0, 2), T = NV_TX[l] || NV_TX.es, chico = el.clientWidth < 480, R = getComputedStyle(D.documentElement);
    var tinta = (R.getPropertyValue("--tinta") || "#1d2733").trim(), papel = (R.getPropertyValue("--papel") || "#fff").trim(), datos = [], i = 0;
    NV_K.forEach(function (k, j) {
      var n = NM[k] || [];
      if (!n.length || !S[k] || ya[k] || (k === "transbordador" && ya.transbordador)) return;
      datos.push({ name: T[j], value: NV_POS[i++ % NV_POS.length], symbol: S[k][0], itemStyle: { color: S[k][1], shadowBlur: 3, shadowColor: "rgba(0,0,0,.25)" },
        lb: T[j] + " · " + n.length, tt: T[j] + " (" + T[6] + ")", nn: n.map(esc).join("<br>") });
    });
    c.setOption({ geo: { tooltip: { show: false } }, series: [{ id: "cnNavesDia", type: "scatter", coordinateSystem: "geo", z: 7, symbolKeepAspect: true,
      symbolSize: chico ? [30, 12] : [44, 18], data: datos,
      tooltip: { show: true, formatter: function (p) { return "<b>" + p.data.tt + "</b><br>" + p.data.nn; } },
      label: { show: true, position: "right", distance: 4, fontSize: chico ? 9.5 : 11, fontWeight: 700, color: tinta, textBorderColor: papel, textBorderWidth: 3,
        formatter: function (p) { return p.data.lb; } } }] });
  }
  D.addEventListener("cofrade-idioma", function () { setTimeout(navesMapa, 60); });
  D.addEventListener("cofrade-idioma-listo", function () { setTimeout(navesMapa, 60); });
  fetch("/estrecho-naves.json").then(function (r) { return r.json(); }).then(function (N) {
    var X = (N.dias || {})[ed];
    if (!X) return;
    var G = { crucero: [], carguero: [], petrolero: [], transbordador: [], pesquero: [], apoyo: [] }, fuentes = {}, NM = { crucero: [], carguero: [], petrolero: [], transbordador: [], pesquero: [], apoyo: [] };
    (X.cruceros || []).forEach(function (c) {
      (c.fuentes || []).forEach(function (f) { fuentes[f] = 1; });
      var ruta = c.desde || c.hacia ? (c.desde || "…") + " → " + (c.hacia || "…") : "Escala en Punta Arenas", rutaEn = c.desde || c.hacia ? (c.desde || "…") + " → " + (c.hacia || "…") : "Call at Punta Arenas";
      var h = c.llegada || c.salida ? "Llega " + (c.llegada || "—") + " · zarpa " + (c.salida || "—") : "Escala programada", hEn = c.llegada || c.salida ? "Arrives " + (c.llegada || "—") + " · departs " + (c.salida || "—") : "Scheduled call";
      var n = (c.fuentes || []).length;
      NM.crucero.push(c.nombre);
      G.crucero.push(fila(c.nombre, ruta, rutaEn, h, hEn, "Programado", "Scheduled", n > 1 ? '<span class="sub" style="display:block;font-size:11px">' + bil("confirmado por " + n + " fuentes", "confirmed by " + n + " sources") + "</span>" : ""));
    });
    (X.puerto || []).forEach(function (p) {
      (p.fuentes || []).forEach(function (f) { fuentes[f] = 1; });
      var k = { Crucero: "crucero", Carguero: "carguero", Petrolero: "petrolero", Transbordador: "transbordador", Pesquero: "pesquero", Apoyo: "apoyo" }[p.tipo] || "carguero";
      // regla 376 (16-12-2026): un remolcador o una nave sin clasificar nunca se muestra como carguero, aunque el archivo sea anterior a la regla
      if (k === "carguero" && /tug|offshore|other|supply|pilot/i.test(p.segmento || "")) k = "apoyo";
      NM[k].push(p.nombre);
      G[k].push(fila(p.nombre, "En el puerto de Punta Arenas", "In the port of Punta Arenas", "Llegó el " + p.llegada, "Arrived " + p.llegada, "En puerto", "In port"));
    });
    // regla 376: grupo «Remolcadores y apoyo» (la edición no lo trae): se crea con la silueta del carguero en gris verdoso
    // regla 563: el título va solo en español, como los otros grupos de la edición (el traductor lo pasa a cada idioma);
    // con bil() la voz leía los dos idiomas juntos («Remolcadores y apoyo Tugs and support vessels») y la frase quedaba sin grabar.
    // regla 584 (25-12-2026): el traductor de la página no alcanzaba este título (se crea después), así que en PT, FR y DE la voz leía
    // «Remolcadores y apoyo» en español y la frase quedaba sin grabar. Ahora el título trae sus 5 idiomas (NV_TX) y cambia con el idioma.
    if (!window.__nvApoyoObs) { window.__nvApoyoObs = 1; new MutationObserver(function () { [].forEach.call(D.querySelectorAll(".nv-apoyo-t"), function (e) { e.textContent = nvApoyoT(); }); }).observe(D.documentElement, { attributes: true, attributeFilter: ["lang"] }); }
    if (G.apoyo.length && !tb0.querySelector("tbody.grupo-apoyo")) {
      var sv = tb0.querySelector("tbody.grupo-carguero svg.silueta-nave"), tbA = D.createElement("tbody");
      tbA.className = "grupo-apoyo";
      tbA.innerHTML = '<tr class="grupo-nave"><th colspan="4" scope="rowgroup">' + (sv ? sv.outerHTML.replace(/fill="[^"]*"/, 'fill="#5E6B5A"') : "") + ' <span class="nv-apoyo-t" data-no-tr="">' + nvApoyoT() + "</span></th></tr>";
      var pes = tb0.querySelector("tbody.grupo-pesquero");
      if (pes && pes.nextSibling) tb0.insertBefore(tbA, pes.nextSibling); else tb0.appendChild(tbA);
    }
    Object.keys(G).forEach(function (k) {
      var tb = tb0.querySelector("tbody.grupo-" + k);
      if (!tb) return;
      [].forEach.call(tb.querySelectorAll("tr[data-cn-nave]"), function (r) { r.remove(); });
      if (!G[k].length) return;
      var v = tb.querySelector("tr.nv-vacia");
      if (v) v.remove();
      tb.insertAdjacentHTML("beforeend", G[k].join(""));
      var th = tb.querySelector("tr.grupo-nave th"), filas = tb.querySelectorAll("tr:not(.grupo-nave)").length;
      if (th) { var cu = th.querySelector(".nv-cuenta"); if (!cu) { th.insertAdjacentHTML("beforeend", ' <span class="nv-cuenta"></span>'); cu = th.querySelector(".nv-cuenta"); } cu.textContent = "· " + filas; }
    });
    navesMapa(NM);
    // frase de arriba del mapa y línea de próximos cruceros
    var hoyC = (X.cruceros || []).map(function (c) { return c.nombre; }), prox = [];
    Object.keys(N.dias).sort().forEach(function (f) { if (f > ed && prox.length < 3) (N.dias[f].cruceros || []).forEach(function (c) { if (prox.length < 3) prox.push([f, c]); }); });
    var h3 = [].filter.call(D.querySelectorAll("h3.tabtit"), function (h) { return /Estrecho de Magallanes|Strait of Magellan/.test(h.textContent); })[0], sub = h3 && h3.nextElementSibling;
    if (sub && sub.classList.contains("sub")) {
      var es = "Ruta de cruce (esquema) desde la Boca Oriental hasta la Boca Occidental, unos 570 km. ", en = "Crossing route (diagram) from the Eastern Mouth to the Western Mouth, about 570 km. ";
      if (hoyC.length) { es += "Hoy recala" + (hoyC.length > 1 ? "n " + hoyC.length + " cruceros" : " un crucero") + " en Punta Arenas: " + hoyC.map(esc).join(", ") + "."; en += "Today " + (hoyC.length > 1 ? hoyC.length + " cruise ships call" : "one cruise ship calls") + " at Punta Arenas: " + hoyC.map(esc).join(", ") + "."; }
      else if (prox.length) { var d0 = dia(prox[0][0]); es += "Hoy no hay escalas de cruceros en Punta Arenas; el próximo es " + esc(prox[0][1].nombre) + " (" + d0[0] + ")."; en += "No cruise calls at Punta Arenas today; the next one is " + esc(prox[0][1].nombre) + " (" + d0[1] + ")."; }
      else { es += "Hoy no hay escalas de cruceros en Punta Arenas."; en += "No cruise calls at Punta Arenas today."; }
      sub.setAttribute("data-no-tr", ""); sub.setAttribute("translate", "no"); sub.innerHTML = bil(es, en);
    }
    var caja = tb0.closest(".tabla") || tb0;
    if (!D.getElementById("cnNavesFuente")) {
      var nf = Object.keys(fuentes), act = (N.actualizado || "").slice(0, 16).replace("T", " ");
      var fu = "cruisemapper.com, cruisetimetables.com y cruisedig.com (cruceros) · maritimeoptima.com (naves llegadas al puerto en las últimas 72 horas)";
      var fuEn = "cruisemapper.com, cruisetimetables.com and cruisedig.com (cruise ships) · maritimeoptima.com (ships that arrived in port in the last 72 hours)";
      var pr = prox.length ? "<br>" + bil("Próximos cruceros: " + prox.map(function (q) { var c = q[1]; return esc(c.nombre) + " (" + dia(q[0])[0] + (c.llegada ? ", " + c.llegada + "–" + (c.salida || "") : "") + ")"; }).join(" · "),
        "Next cruise ships: " + prox.map(function (q) { var c = q[1]; return esc(c.nombre) + " (" + dia(q[0])[1] + (c.llegada ? ", " + c.llegada + "–" + (c.salida || "") : "") + ")"; }).join(" · ")) : "";
      caja.insertAdjacentHTML("afterend", '<p class="fuente" id="cnNavesFuente" data-no-tr translate="no">' + bil("Fuentes: " + fu + " · actualizado " + act.slice(8, 10) + "-" + act.slice(5, 7) + " " + act.slice(11), "Sources: " + fuEn + " · updated " + act.slice(5, 7) + "/" + act.slice(8, 10) + " " + act.slice(11)) + pr + "</p>");
    }
  }).catch(function () {});
}.toString() + ")();";
