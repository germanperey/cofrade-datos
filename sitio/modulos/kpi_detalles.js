// 16-12-2026 · Regla 383 · «Detalles» de cada indicador (KPI), explicado en simple.
// Germán, 14:19: «al seleccionar cualquiera de los Indicadores o KPI se mostrará el fondo del color beige transparente para ese KPI
// seleccionado, y donde marqué un círculo rojo colocarás una explicación fácil de entender y detallada… (y las letras de este párrafo
// deben destacarse… en negrilla, con letras doradas, entre comillas, y en un tamaño destacado».
// Cómo funciona, en peras y manzanas:
//  · Cada mañana herramientas/kpi_explica.py deja datos/kpi-explica/AAAA-MM-DD.json: una explicación corta por indicador, en 5 idiomas,
//    sin cifras inventadas (solo las que el recuadro ya muestra).
//  · Al servir la edición, el sitio marca cada recuadro con su número dentro de la sección (data-kx="economia:1") y agrega, al lado de
//    los recuadros, una caja que invita a tocar uno. Al tocarlo, el recuadro se pinta beige transparente y la caja muestra la explicación.
//  · Los indicadores de la sección 9 (Indicadores) ya abren su gráfico al tocarlos, así que esos no cambian.
//  · Regla 90: demo con ?v=detalles; publicado el 16-12-2026 15:49 («publicar»). Sin archivo del día, la caja muestra nombre, valor y fuente del recuadro.
const KX_DESDE = "2026-12-16";
const KX_DEMO = (req) => /[?&]v=detalles\b/.test(req.url) || true;   // 16-12-2026 15:49: Germán, «publicar»
async function kxLeer(fecha, ctx) {
  if (!fecha || fecha < KX_DESDE) return null;
  try {
    const hoy = fechaChile(), neg = new Request("https://cache.cofrad.es/neg/kpi-explica/" + fecha);
    if (await caches.default.match(neg)) return null;
    const r = await desdeGitHub(`datos/kpi-explica/${fecha}.json`, fecha < hoy ? 86400 : 600, ctx);
    if (!r) { ctx.waitUntil(caches.default.put(neg, new Response("0", { headers: { "Cache-Control": "public, max-age=120" } })).catch(() => {})); return null; }
    const ver = String(r.headers.get("X-Cn-Fuente") || r.headers.get("X-Cn-Guardado") || "").replace(/[^\w.-]/g, "").slice(0, 40);
    const d = await r.json();
    if (!d || d.fecha !== fecha || !d.kpis || typeof d.kpis !== "object") return null;
    const k = {}, LG = ["es", "en", "pt", "fr", "de"];
    for (const [id, x] of Object.entries(d.kpis).slice(0, 200)) {
      if (!/^[a-z0-9-]{2,30}:\d{1,3}$/.test(id) || !x || !x.es) continue;
      const o = {};
      for (const l of LG) if (x[l]) o[l] = String(x[l]).trim().slice(0, 460);
      k[id] = o;
    }
    return Object.keys(k).length ? { k, ver } : null;
  } catch (e) {
    return null;
  }
}
const KX_CSS = "<style id=\"cnKxCss\">"
  + ".kpis.kx-g{display:flex!important;flex-wrap:wrap;align-items:stretch;gap:12px}"
  + ".kpis.kx-g>.kpi{flex:1 1 150px;max-width:230px;box-sizing:border-box}"
  + ".kpi[data-kx]{cursor:pointer;position:relative;-webkit-tap-highlight-color:transparent;transition:background-color .18s ease,border-color .18s ease,box-shadow .18s ease}"
  + ".kpi[data-kx]:hover{border-color:#C9A24A}"
  + ".kpi[data-kx]:focus-visible{outline:3px solid #B8892B;outline-offset:2px}"
  + ".kpi[data-kx].kx-on{background:rgba(222,196,140,.32)!important;border-color:#B8892B!important;box-shadow:0 0 0 1px #B8892B inset}"
  + ".kx-p{flex:3 1 300px;min-width:240px;box-sizing:border-box;border:1px dashed #D9C79E;border-radius:14px;padding:14px 18px;background:rgba(251,246,234,.55);display:flex;flex-direction:column;justify-content:center;gap:6px}"
  + ".kx-p .kx-n{margin:0;font:600 12.5px/1.35 var(--sans,system-ui,sans-serif);letter-spacing:.5px;text-transform:uppercase;color:#6B5A33}"
  + ".kx-p .kx-t{margin:0;font:700 clamp(15.5px,.95rem + .25vw,18px)/1.45 var(--serif,Georgia,serif);color:#7A5712}"
  + ".kx-p .kx-h{margin:0;font:500 15px/1.5 var(--sans,system-ui,sans-serif);color:#6B5A33}"
  + ".kx-p.kx-vivo{border-style:solid;border-color:#B8892B;background:rgba(251,246,234,.85)}"
  + "html[data-theme=dark] .kx-p{background:rgba(226,194,122,.06);border-color:#6E5B33}"
  + "html[data-theme=dark] .kx-p .kx-t{color:#E2C27A}html[data-theme=dark] .kx-p .kx-n,html[data-theme=dark] .kx-p .kx-h{color:#CDBB93}"
  + "html[data-theme=dark] .kpi[data-kx].kx-on{background:rgba(226,194,122,.16)!important}"
  + "@media (max-width:560px){.kpis.kx-g>.kpi{max-width:none}.kx-p{flex-basis:100%}}"
  // 16-12-2026 16:12 (Germán): en «16. Principales Industrias» los valores se veían desproporcionados (28 px) frente al resto (20 px),
  // y «fuente» montaba el título; mismo tamaño que las demás cifras de la edición
  + ".ind-k .kv{font-size:clamp(18px,1.5vw,21px)!important;line-height:1.2}.ind-k .kn{display:block;padding-right:46px}"
  + "@media (prefers-reduced-motion:reduce){.kpi[data-kx]{transition:none}}"
  + "@media print{.kx-p{display:none!important}.kpi[data-kx].kx-on{background:none!important;box-shadow:none!important}}"
  + "</style>";
const KX_JS = "<script>(function(){if(window.__cnKx)return;window.__cnKx=1;var D=document,K={};try{K=JSON.parse((D.getElementById('cnKxD')||{}).textContent||'{}')}catch(e){}\n"
  + "var I={es:['Toque cualquier indicador y aquí le explicamos, en simple, qué significa.','Detalles'],en:['Tap any indicator and we will explain here, in plain words, what it means.','Details'],pt:['Toque em qualquer indicador e explicamos aqui, de forma simples, o que significa.','Detalhes'],fr:['Touchez un indicateur et nous vous expliquons ici, simplement, ce qu’il signifie.','Détails'],de:['Tippen Sie auf einen Indikator, und wir erklären hier einfach, was er bedeutet.','Details']};\n"
  + "var Q={es:['«','»'],en:['“','”'],pt:['“','”'],fr:['« ',' »'],de:['„','“']};\n"
  + "function LG(){var l=(D.documentElement.lang||'es').slice(0,2).toLowerCase();return I[l]?l:'es'}\n"
  + "function tx(el,s){var x=el&&el.querySelector(s);return x?String(x.textContent||'').replace(/\\s+/g,' ').trim():''}\n"
  + "function ev(n){try{window.cnEv&&cnEv(n)}catch(e){}}\n"
  + "var G=[];[].forEach.call(D.querySelectorAll('.kpis'),function(g){if(g.closest('#indicadores'))return;var ks=[].filter.call(g.children,function(c){if(c.classList&&c.classList.contains('kpi')&&!c.hasAttribute('data-kx')&&g.closest('#cgw'))c.setAttribute('data-kx','cg');return c.classList&&c.classList.contains('kpi')&&c.hasAttribute('data-kx')});if(!ks.length)return;\n"
  + "g.classList.add('kx-g');var p=D.createElement('div');p.className='kx-p';p.setAttribute('translate','no');p.setAttribute('data-no-tr','');p.setAttribute('data-no-resto','');p.setAttribute('aria-live','polite');g.appendChild(p);var o={g:g,p:p,ks:ks,sel:null};G.push(o);pintar(o);\n"
  + "ks.forEach(function(k){k.setAttribute('tabindex','0');k.setAttribute('role','button');k.setAttribute('aria-pressed','false');\n"
  + "function elegir(e){if(e&&e.target&&e.target.closest&&e.target.closest('a'))return;o.ks.forEach(function(x){x.classList.remove('kx-on');x.setAttribute('aria-pressed','false')});k.classList.add('kx-on');k.setAttribute('aria-pressed','true');o.sel=k;ubicar(o,k);pintar(o);ev('kpi_detalle')}\n"
  + "k.addEventListener('click',elegir);k.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();elegir(e)}})})});\n"
  + "function ubicar(o,k){var p=o.p;o.g.appendChild(p);if(window.innerWidth>=700||p.offsetTop===k.offsetTop)return;var fin=k;o.ks.forEach(function(x){if(x.offsetTop===k.offsetTop)fin=x});fin.parentNode.insertBefore(p,fin.nextSibling)}\n"
  + "var CG={v:['Cuenta cada vez que {c} votó en su Sala este mes: un mismo proyecto puede votarse muchas veces (en general, artículo por artículo o por partidas, como el Presupuesto). Muestra cuánto trabajó el pleno.','Counts every vote held on the floor of {c} this month: one bill can be voted many times (in general, article by article or item by item, like the Budget). It shows how hard the full chamber worked.','Conta cada votação no plenário ({c}) neste mês: um mesmo projeto pode ser votado muitas vezes (em geral, artigo por artigo ou por rubricas, como o Orçamento). Mostra quanto o plenário trabalhou.','Compte chaque vote en séance plénière ({c}) ce mois-ci : un même projet peut être voté de nombreuses fois (en général, article par article ou par poste, comme le budget). Cela montre l’activité de l’assemblée.','Zählt jede Abstimmung im Plenum ({c}) in diesem Monat: Ein Gesetzentwurf kann mehrmals abgestimmt werden (insgesamt, Artikel für Artikel oder Posten für Posten, wie der Haushalt). So sieht man, wie viel das Plenum gearbeitet hat.'],\n"
  + "p:['Cuenta cuántos proyectos distintos se votaron en la Sala de {c} este mes, sin importar cuántas veces se votó cada uno. Dice cuántos temas avanzaron en el Congreso.','Counts how many different bills were voted on the floor of {c} this month, however many times each one was voted. It tells you how many issues moved forward in Congress.','Conta quantos projetos diferentes foram votados no plenário ({c}) neste mês, não importa quantas vezes cada um. Diz quantos temas avançaram no Congresso.','Compte combien de projets différents ont été votés en séance ({c}) ce mois-ci, quel que soit le nombre de votes sur chacun. Cela indique combien de sujets ont avancé au Congrès.','Zählt, über wie viele verschiedene Gesetzentwürfe im Plenum ({c}) in diesem Monat abgestimmt wurde, egal wie oft. So sieht man, wie viele Themen im Kongress vorankamen.'],\n"
  + "a:['De los proyectos votados en la Sala de {c} este mes, cuántos salieron aprobados. Son los que siguen su camino para convertirse en ley.','Of the bills voted on the floor of {c} this month, how many were approved. These keep moving toward becoming law.','Dos projetos votados no plenário ({c}) neste mês, quantos foram aprovados. São os que seguem o caminho para virar lei.','Parmi les projets votés en séance ({c}) ce mois-ci, combien ont été approuvés. Ce sont ceux qui poursuivent leur chemin pour devenir loi.','Von den im Plenum ({c}) abgestimmten Entwürfen dieses Monats: wie viele angenommen wurden. Sie gehen weiter auf dem Weg zum Gesetz.'],\n"
  + "r:['De los proyectos votados en la Sala de {c} este mes, cuántos salieron rechazados. Un rechazo puede frenar un proyecto o llevarlo a una comisión mixta para buscar acuerdo.','Of the bills voted on the floor of {c} this month, how many were rejected. A rejection can stop a bill or send it to a joint committee to seek agreement.','Dos projetos votados no plenário ({c}) neste mês, quantos foram rejeitados. Uma rejeição pode frear um projeto ou levá-lo a uma comissão mista em busca de acordo.','Parmi les projets votés en séance ({c}) ce mois-ci, combien ont été rejetés. Un rejet peut arrêter un projet ou l’envoyer en commission mixte pour chercher un accord.','Von den im Plenum ({c}) abgestimmten Entwürfen dieses Monats: wie viele abgelehnt wurden. Eine Ablehnung kann einen Entwurf stoppen oder in einen Vermittlungsausschuss schicken.']};\n"
  + "var CAM={c:['la Cámara de Diputados','the Chamber of Deputies','Câmara dos Deputados','Chambre des députés','Abgeordnetenkammer'],s:['el Senado','the Senate','Senado','Sénat','Senat']};\n"
  + "function cgTexto(k,l){var n=((k.querySelector('.kn')||{}).textContent||''),x=/aprob|approv|aprov|adopt|angenommen/i.test(n)?'a':/rechaz|reject|rejeit|rejet|abgelehnt/i.test(n)?'r':/proyect|bill|projet|projeto|entw/i.test(n)?'p':/vot|abstimm/i.test(n)?'v':'';if(!x)return '';\n"
  + " var p=k.closest('[data-cam]'),cam=p&&p.getAttribute('data-cam')==='s'?'s':'c',i=['es','en','pt','fr','de'].indexOf(l);if(i<0)i=0;return CG[x][i].replace('{c}',CAM[cam][i]).replace(/\\bde el /g,'del ')}\n"
  + "function pintar(o){var l=LG(),p=o.p,k=o.sel;p.textContent='';if(!k){p.classList.remove('kx-vivo');var h=D.createElement('p');h.className='kx-h';h.textContent=I[l][0];p.appendChild(h);return}\n"
  + "p.classList.add('kx-vivo');var x=K[k.getAttribute('data-kx')]||{},t=x[l]||x.es||'',n=D.createElement('p');n.className='kx-n';n.textContent=I[l][1]+' · '+tx(k,'.kn')+(tx(k,'.kv')?' · '+tx(k,'.kv'):'');p.appendChild(n);\n"
  + "var cg=k.closest('#cgw')?cgTexto(k,l):'';if(cg)t=cg;var b=D.createElement('p');b.className='kx-t';if(!t){var d=tx(k,'.kd')||tx(k,'.kf');t=tx(k,'.kn')+': '+tx(k,'.kv')+(d?' ('+d+')':'')}b.textContent=Q[l][0]+t+Q[l][1];p.appendChild(b)}\n"
  + "function todo(){G.forEach(pintar)}D.addEventListener('cofrade-idioma-listo',function(){setTimeout(todo,0)});D.addEventListener('cofrade-idioma',function(){[300,1500].forEach(function(t){setTimeout(todo,t)})});try{new MutationObserver(todo).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}\n"
  + "})();</script>";
function kpiDetalles(kx, activo) {   // manejadores para HTMLRewriter; sin ?v=detalles no cambia nada (regla 90)
  let sec = "", n = {};
  const datos = kx && kx.k ? JSON.stringify(kx.k).replace(/</g, "\\u003c") : "{}";
  return {
    seccion: { element(e) { sec = e.getAttribute("id") || ""; } },
    kpi: { element(e) { if (!activo || !sec || sec === "indicadores") return; n[sec] = (n[sec] || 0) + 1; e.setAttribute("data-kx", `${sec}:${n[sec]}`); } },
    cabeza: { element(e) { if (activo) e.append(KX_CSS, { html: true }); } },
    cuerpo: { element(e) { if (activo) e.append(`<script type="application/json" id="cnKxD">${datos}</script>` + KX_JS, { html: true }); } },
  };
}
