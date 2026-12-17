// Regla 381: el aviso «Publicite aquí» muestra las 3 tarifas; el sitio (crecer.js) y la puerta (ajustes_dia.py) arman el mismo HTML.
import fs from "fs";
const src = fs.readFileSync("sitio/modulos/crecer.js", "utf8");
const tomar = (ini, fin) => { const i = src.indexOf(ini); return src.slice(i, src.indexOf(fin, i)); };
const codigo = tomar("const AUSPICIO = {", "\n// 10-12-2026 (regla 189") + "\n" + tomar("const ufTxt =", "\n// Regla 195:");
const m = new Function(codigo + "\nreturn { tarifasPub, precioCarrusel, AUSPICIO };")();
const t = m.tarifasPub(null);
const mal = [];
if (!t || !t.html.includes('data-plan="carrusel"') || !t.html.includes('<span class="pp-c" style="font-size:19px;font-weight:800">UF 3</span>')) mal.push("fila carrusel");
if (!t.html.includes("o UF 2,5 con 6 meses") || !t.html.includes("o UF 5,5 con 6 meses") || !t.html.includes("con contrato de 12 meses")) mal.push("precios con contrato");
if (!t.html.includes("Valores + IVA") || (t.html.match(/pp-c/g) || []).length !== 1) mal.push("IVA o pp-c repetido");
// con precios editados en el Panel, cambian el texto y la etiqueta de caché
const A2 = { niveles: m.AUSPICIO.niveles.map((n) => n.id === "seccion" ? { ...n, uf: 8 } : n) };
const t2 = m.tarifasPub(A2);
if (!t2.html.includes(">UF 8</span>") || t2.ver === t.ver) mal.push("precio del Panel");
// el manejador reemplaza el contenido del <p class="pub-precio">
let puesto = null, atr = {};
m.precioCarrusel(null).precio.element({ setAttribute: (k, v) => { atr[k] = v; }, setInnerContent: (h, o) => { puesto = [h, o]; } });
if (!puesto || !puesto[1] || !puesto[1].html || puesto[0] !== t.html || !atr["aria-label"].startsWith("Tarifas + IVA:")) mal.push("manejador");
fs.writeFileSync("/tmp/tarifas_js.html", t.html);
if (mal.length) { console.log("MAL", mal.join(" | ")); process.exit(1); } else console.log("OK 381");
