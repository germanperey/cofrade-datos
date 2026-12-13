import w from "../../sitio/worker.js";
const r = await w.fetch(new Request("https://www.cofrad.es/escuchar/2026-12-13?v=idiomas"), {}, { waitUntil(){} });
const t = await r.text();
console.log(r.status, t.includes("esc-idi"), t.length);
if (!t.includes("data-l=\"de\"") || !t.includes("cn-audio-l")) throw new Error("faltan los 5 idiomas");
const r2 = await w.fetch(new Request("https://www.cofrad.es/escuchar/2026-12-13"), {}, { waitUntil(){} });
console.log("sin demo", (await r2.text()).includes('class="esc-idi"'));
