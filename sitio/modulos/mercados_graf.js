// 01-12-2026 · Germán: «en el gráfico de "Mercados, variación diaria" cuando pase el cursor encima debería mostrarme una ventana emergente
// con la tendencia de los Mercados a lo largo de los Meses del Año».
// La ventana es la misma burbuja del gráfico (aparece al pasar el cursor y al tocar en el celular): variación del día, el cierre de cada
// mes del año (línea dorada), cuánto lleva en el año y la fuente. Datos: /mercados-mes.json (mercados_mes.py, cada 2 horas):
// FRED (S&P 500, Nasdaq, Dow Jones, Nikkei 225, Brent), Banco Central (cobre), B3 (Bovespa) y, para IPSA, IGPA, DAX, IBEX 35 y FTSE 100,
// el registro propio de cierres desde el 13-11-2026 (ninguna fuente gratuita permite leer su historia). Nunca rellena meses sin dato.
const MERCG_JS = `<script>(function(){var el=document.getElementById('gMercados');if(!el||typeof D==='undefined'||!D||!Array.isArray(D.mercados))return;
var DATA=null,ULT=null,MES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'],MESEN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function en(){return /^en/i.test(document.documentElement.lang||'')}
function n(v,d){return Number(v).toLocaleString(en()?'en-US':'es-CL',{minimumFractionDigits:d,maximumFractionDigits:d})}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function pct(v){var c=v>0?'#1E7B4F':v<0?'#B3261E':'inherit';return '<b style="color:'+c+'">'+(v>0?'+':v<0?'−':'')+n(Math.abs(v),2)+' %</b>'}
function mesDe(f){return (en()?MESEN:MES)[+f.slice(5,7)-1]}
function linea(P,diario){var W=264,H=92,L=6,R=6,T=12,B=20,k=P.length,vs=P.map(function(p){return p[1]}),mn=Math.min.apply(0,vs),mx=Math.max.apply(0,vs);if(mn===mx){mn-=1;mx+=1}
 var x=function(i){return L+(W-L-R)*(k===1?.5:i/(k-1))},y=function(v){return T+(H-T-B)*(1-(v-mn)/(mx-mn))},d=P.map(function(p,i){return(i?'L':'M')+x(i).toFixed(1)+' '+y(p[1]).toFixed(1)}).join(''),g='';
 g+='<path d="'+d+'L'+x(k-1).toFixed(1)+' '+(H-B)+'L'+x(0).toFixed(1)+' '+(H-B)+'Z" fill="#B8892B" fill-opacity=".14"/><path d="'+d+'" fill="none" stroke="#B8892B" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>';
 P.forEach(function(p,i){var ult=i===k-1;if(!diario||ult||k<=24)g+='<circle cx="'+x(i).toFixed(1)+'" cy="'+y(p[1]).toFixed(1)+'" r="'+(ult?3.8:diario?2:2.6)+'" fill="#B8892B"/>';
  var et=diario?(i===0||ult||i===Math.floor((k-1)/2)?p[0].slice(8,10)+'-'+p[0].slice(5,7):''):(k<=13?mesDe(p[0]).slice(0,3):'');
  if(et)g+='<text x="'+x(i).toFixed(1)+'" y="'+(H-5)+'" text-anchor="'+(diario&&i===0?'start':diario&&ult?'end':'middle')+'" font-size="9.5" fill="currentColor" fill-opacity=".7">'+esc(et)+'</text>'});
 return '<svg width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" style="display:block;margin:6px 0 2px;overflow:visible" role="img" aria-label="'+esc((en()?'Month-end closes':'Cierres de cada mes'))+'">'+g+'</svg>'}
function caja(params){var p=Array.isArray(params)?params[0]:params;if(!p)return '';var m=D.mercados[p.dataIndex]||{},nom=String(m.nombre||p.name||'').split('\\n')[0],e=en();
 var h='<div style="min-width:240px;max-width:280px;white-space:normal;font-size:12.5px;line-height:1.4"><div style="font-size:14px;margin-bottom:2px"><b>'+esc(nom)+'</b></div>'
  +(typeof m.variacion_pct==='number'?'<div>'+(e?'Day: ':'Día: ')+pct(m.variacion_pct)+(m.fecha?' <span style="opacity:.7">· '+(e?'close ':'cierre ')+esc(String(m.fecha).slice(8,10)+'-'+String(m.fecha).slice(5,7))+'</span>':'')+'</div>':'');
 var S=DATA&&DATA.mercados&&DATA.mercados[nom];
 if(!DATA)return h+'<div style="opacity:.75;margin-top:6px">'+(e?'Loading the trend of the year…':'Cargando la tendencia del año…')+'</div></div>';
 if(!S||!S.puntos||S.puntos.length<2)return h+'<div style="opacity:.75;margin-top:6px">'+(e?'No monthly history from a free source yet.':'Todavía no hay historia mensual de una fuente gratuita.')+'</div></div>';
 var P=S.puntos,anio=String(DATA.anio||''),ult=P[P.length-1],dm=function(f){return f.slice(8,10)+'-'+f.slice(5,7)};
 if(S.diario){h+='<div style="margin-top:6px;font-weight:700">'+(e?'Daily closes since '+dm(P[0][0]):'Cierres diarios desde el '+dm(P[0][0]))+'</div>'+linea(P,true)
  +'<div>'+(e?'Since '+dm(P[0][0])+': ':'Desde el '+dm(P[0][0])+': ')+pct((ult[1]/P[0][1]-1)*100)+' <span style="opacity:.7">· '+n(ult[1],2)+(e?' on ':' al ')+esc(dm(ult[0]))+'</span></div>'}
 else{var base=P[0][0].slice(0,4)<anio?P[0]:null,meses=base?P.slice(1):P,dif=base?(ult[1]/base[1]-1)*100:(meses.length>1?(ult[1]/meses[0][1]-1)*100:null);
 h+='<div style="margin-top:6px;font-weight:700">'+(e?'Trend of '+anio+', close of each month':'Tendencia de '+anio+', cierre de cada mes')+'</div>'+linea(meses.length>=2?meses:P,false);
 if(dif!==null)h+='<div>'+(base?(e?'Year to date: ':'En lo que va del año: '):(e?'Since '+mesDe(meses[0][0])+': ':'Desde '+mesDe(meses[0][0])+': '))+pct(dif)+' <span style="opacity:.7">· '+n(ult[1],2)+(e?' on ':' al ')+esc(dm(ult[0]))+'</span></div>'}
 h+='<div style="opacity:.72;margin-top:4px;font-size:11.5px">'+(S.propio?(e?'Own record of the closes we publish (LarrainVial), since '+esc(dm(String(S.desde)))+'. No free source allows reading its earlier months; the chart grows every day.':'Registro propio de los cierres que publicamos (LarrainVial), desde el '+esc(dm(String(S.desde)))+'. Ninguna fuente gratuita permite leer los meses anteriores; el gráfico crece cada día.'):(e?'Source: ':'Fuente: ')+esc(S.fuente||''))+'</div></div>';
 return h}
function aviso(){var c=el.closest('.card'),p=c&&c.querySelector('.cn-mg-tip');if(!c)return;if(!p){p=document.createElement('p');p.className='sub cn-mg-tip';p.setAttribute('data-no-tr','');p.setAttribute('translate','no');p.style.margin='2px 0 4px';var h3=c.querySelector('h3');if(h3)h3.insertAdjacentElement('afterend',p)}
 var v=en()?'Hover over (or tap) a market to see its trend through the months of the year.':'Pasa el cursor (o toca) un mercado para ver su tendencia a lo largo de los meses del año.';if(p.getAttribute('data-v')!==v){p.setAttribute('data-v',v);p.textContent=v}}   // 05-12-2026: sin reescribirlo cada 1,5 s (en PT, FR y DE lo traduce idioma_resto.js)
function parche(){var g=window.echarts&&echarts.getInstanceByDom?echarts.getInstanceByDom(el):null;if(!g)return;aviso();if(g===ULT)return;ULT=g;
 // 05-12-2026 (Germán, captura del teléfono: «-2,5%-2%-1,5%…» encimados): en pantallas angostas el eje lleva menos marcas y nunca se encima
 try{var ang=el.clientWidth<640;g.setOption({xAxis:{splitNumber:ang?3:5,axisLabel:{hideOverlap:true,fontSize:ang?10:12}}})}catch(x){}
 try{g.setOption({tooltip:{trigger:'axis',confine:true,formatter:caja,extraCssText:'padding:10px 12px;border-radius:10px;box-shadow:0 6px 22px rgba(11,31,58,.18)'}})}catch(x){}
 // en el celular el toque no abría la burbuja de este gráfico: se abre a mano en el mercado tocado
 try{g.getZr().on('click',function(ev){var q=g.convertFromPixel({gridIndex:0},[ev.offsetX,ev.offsetY]),i=q&&Math.round(q[1]);if(i>=0&&i<D.mercados.length)g.dispatchAction({type:'showTip',seriesIndex:0,dataIndex:i})})}catch(x){}}
fetch('/mercados-mes.json').then(function(r){return r.ok?r.json():null}).then(function(j){DATA=j||{mercados:{}}}).catch(function(){DATA={mercados:{}}});
parche();var t=0,iv=setInterval(function(){parche();if(++t>40)clearInterval(iv)},1500);
try{new MutationObserver(function(){setTimeout(parche,50)}).observe(el,{childList:true})}catch(x){}
document.addEventListener('cofrade-idioma',function(){ULT=null;setTimeout(parche,80)});document.addEventListener('cofrade-idioma-listo',function(){ULT=null;setTimeout(parche,80)});
})();<\/script>`;
