// 29-11-2026 · «Tu dividendo hoy» en la portada (revisión externa que Germán envió: «tu público vive pendiente de tasas
// hipotecarias, UF... necesitas un gancho diario gratuito en portada que empuje a la gente hacia el dashboard»).
// Cifras: la UF del día (pulso, Banco Central) y la tasa promedio de créditos de vivienda en UF a más de 3 años del Banco Central
// (datos/tasas-bcch.json, la misma que usa la edición en «Proyección de tasas a 12 meses»). El cálculo es el de la edición:
// dividendo = monto × i / (1 − (1 + i)^−n), con i = tasa anual / 12. No incluye seguros ni comisiones y lo dice.
// Todo el texto es bilingüe (cn-es / cn-en) y queda fuera del traductor de la portada (data-no-tr): así nunca se mezcla.
async function tasasBcch(ctx) {
  try { const r = await desdeGitHub("datos/tasas-bcch.json", 3600, ctx); return r ? await r.json() : null; } catch { return null; }
}
const DIV_BIL = (es, en) => `<span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span>`;
const DIV_MES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const DIV_MES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
function divCuota(montoUF, tasaAnual, anos) {
  const i = tasaAnual / 100 / 12, n = anos * 12;
  return i > 0 ? montoUF * i / (1 - Math.pow(1 + i, -n)) : montoUF / n;
}
function bloqueDividendo(t, p) {
  const serie = t && t.series && t.series.hipotecaria && t.series.hipotecaria.datos;
  let uf = null;
  for (const x of (p && p.indicadores) || []) if (x && x.clave === "uf" && typeof x.valor === "number") uf = x;
  if (!Array.isArray(serie) || serie.length < 13 || !uf) return "";
  const [mes, tasa] = serie[serie.length - 1], hace = serie[serie.length - 13];
  if (!(tasa > 0 && tasa < 20)) return "";
  const pb = Math.round((tasa - hace[1]) * 100);
  const [a, m] = mes.split("-").map(Number);
  const cuota = divCuota(3000, tasa, 25), pesos = cuota * uf.valor;
  const fUF = String(uf.fecha || "").split("-").reverse().join("-");
  const tasaTxt = num(tasa, 2), pbTxt = (pb > 0 ? "+" : pb < 0 ? "−" : "") + Math.abs(pb);
  const datos = JSON.stringify({ tasa, uf: uf.valor }).replace(/</g, "\\u003c");
  return `<section class="div-sec" id="dividendo" aria-labelledby="t-div" data-no-tr translate="no"><div class="div-c">
<div class="div-izq"><span class="kicker">${DIV_BIL("Vivienda · cada mañana", "Housing · every morning")}</span>
<h2 id="t-div">${DIV_BIL("Tu dividendo hoy", "Your mortgage payment today")}</h2>
<p class="div-cifra" aria-live="polite"><b id="divUF">${num(cuota, 2)}</b> <span>UF ${DIV_BIL("al mes", "a month")}</span><br><span class="div-pesos">≈ <b id="divCLP">$${num(Math.round(pesos), 0)}</b></span></p>
<p class="div-sub">${DIV_BIL(`Con la tasa hipotecaria promedio de <b>${tasaTxt} %</b> (${DIV_MES_ES[m - 1]} ${a}) y la UF de hoy. En 12 meses la tasa se movió <b>${pbTxt} pb</b>.`,
    `At the average mortgage rate of <b>${num(tasa, 2).replace(",", ".")}%</b> (${DIV_MES_EN[m - 1]} ${a}) and today's UF. Over 12 months the rate moved <b>${pbTxt} bp</b>.`)}</p></div>
<form class="div-der" id="divForm" onsubmit="return false">
<label>${DIV_BIL("Crédito", "Loan")} <select id="divMonto"><option value="2000">2.000 UF</option><option value="3000" selected>3.000 UF</option><option value="4000">4.000 UF</option><option value="5000">5.000 UF</option><option value="7000">7.000 UF</option></select></label>
<label>${DIV_BIL("Plazo", "Term")} <select id="divPlazo"><option value="20">20 años</option><option value="25" selected>25 años</option><option value="30">30 años</option></select></label>
<p class="div-renta">${DIV_BIL("Renta sugerida", "Suggested income")}: <b id="divRenta">$${num(Math.round(pesos * 4), 0)}</b><small>${DIV_BIL("para que el dividendo no pase del 25 % del ingreso", "so the payment stays under 25% of income")}</small></p>
<div class="div-acc"><a class="btn oro" href="#puente">${DIV_BIL("Simular en el Dashboard →", "Simulate in the Dashboard →")}</a><a class="div-link" href="/edicion#tasw">${DIV_BIL("Proyección de tasas a 12 meses", "12-month rate outlook")}</a></div>
</form></div>
<p class="div-fuente">${DIV_BIL(`Fuente: Banco Central de Chile (tasa promedio de créditos de vivienda en UF a más de 3 años; UF del ${fUF}). Cálculo referencial: no incluye seguros ni comisiones y no es una oferta de crédito.`,
    `Source: Central Bank of Chile (average rate on UF housing loans over 3 years; UF of ${fUF}). Reference calculation: excludes insurance and fees; not a loan offer.`)}</p>
<script type="application/json" id="divDatos">${datos}</script>
<script>(function(){var d;try{d=JSON.parse(document.getElementById('divDatos').textContent)}catch(e){return}
var M=document.getElementById('divMonto'),P=document.getElementById('divPlazo');if(!M||!P)return;
function f(v,dec){var en=/^en/.test(document.documentElement.lang||'');return v.toLocaleString(en?'en-US':'es-CL',{minimumFractionDigits:dec,maximumFractionDigits:dec})}
function rot(){var en=/^en/.test(document.documentElement.lang||'');[].forEach.call(P.options,function(o){o.textContent=o.value+(en?' years':' años')})}
function calc(){rot();var i=d.tasa/1200,n=+P.value*12,c=+M.value*i/(1-Math.pow(1+i,-n)),cl=Math.round(c*d.uf);
document.getElementById('divUF').textContent=f(c,2);document.getElementById('divCLP').textContent='$'+f(cl,0);document.getElementById('divRenta').textContent='$'+f(cl*4,0)}
M.addEventListener('change',calc);P.addEventListener('change',calc);calc();
try{new MutationObserver(calc).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}})();   // la portada cambia el idioma con el atributo lang</script></section>`;
}
const DIVIDENDO_CSS = `.div-sec{border:0!important;padding:34px 0 6px!important}.div-sec .cn-en{display:none}html[lang^="en"] .div-sec .cn-en{display:inline}html[lang^="en"] .div-sec .cn-es{display:none}
.div-c{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:22px 34px;align-items:center;padding:24px 26px;border:1px solid var(--linea);border-radius:18px;background:var(--card)}
.div-sec h2{font:600 clamp(26px,3.2vw,34px)/1.1 var(--display);margin:6px 0 10px;color:var(--tinta)}
.div-cifra{margin:0 0 8px;font:700 clamp(34px,5vw,44px)/1.05 var(--sans);letter-spacing:-.02em;color:var(--tinta);font-variant-numeric:tabular-nums}.div-cifra>span{font:500 16px/1 var(--sans);color:var(--gris)}
.div-pesos{font:600 22px/1.3 var(--sans)!important;color:var(--oro-t)!important}.div-sub{margin:0;color:var(--tinta2);font-size:15px;line-height:1.5}
.div-der{display:grid;grid-template-columns:1fr 1fr;gap:12px 14px;margin:0}.div-der label{display:grid;gap:6px;font:600 12.5px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--gris)}
.div-der select{min-height:46px;padding:0 12px;border:1px solid var(--linea);border-radius:12px;background:var(--papel);color:var(--tinta);font:500 16px var(--sans)}
.div-der select:focus-visible{outline:2px solid var(--oro);outline-offset:2px}
.div-renta{grid-column:1/-1;margin:2px 0 0;font-size:15px;color:var(--tinta2)}.div-renta b{color:var(--tinta);font-variant-numeric:tabular-nums}.div-renta small{display:block;color:var(--gris);font-size:12.5px;margin-top:2px}
.div-acc{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}.div-link{color:var(--oro-t);font-weight:600;font-size:14.5px}
.div-fuente{margin:10px 2px 0;color:var(--gris);font-size:12.5px;line-height:1.5}
@media (max-width:760px){.div-c{grid-template-columns:minmax(0,1fr);padding:20px 18px}.div-acc .btn{width:100%;justify-content:center}}`;
