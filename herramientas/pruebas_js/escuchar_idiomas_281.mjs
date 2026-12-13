import w from "../../sitio/worker.js";
const r = await w.fetch(new Request("https://www.cofrad.es/escuchar/2026-12-13?v=idiomas"), {}, { waitUntil(){} });
const t = await r.text();
console.log(r.status, t.includes("esc-idi"), t.length);
if (!t.includes("data-l=\"de\"") || !t.includes("cn-audio-l")) throw new Error("faltan los 5 idiomas");
const r2 = await w.fetch(new Request("https://www.cofrad.es/escuchar/2026-12-13"), {}, { waitUntil(){} });
const t2 = await r2.text(); console.log("publicado", t2.includes('class="esc-idi"'), t2.includes(".esc-caja .btn{display:inline-flex;justify-content:center"));
