// ---------- «¡Sé-tantos! Felices y Plenos» (27-12-2026) ----------
// Germán (27-12 18:11): «una nueva sección denominada "Sé-tantos! Felices y Plenos" (consistente en todo lo que buscan y necesitan
// personas de la tercera edad... "Sé-tantos!" alude a personas de sesenta y setenta años)... Panoramas; Cuidados médicos; Alimentación;
// Vida Social; Deporte; Desarrollo de habilidades; etc.». Piloto aprobado el 27-12 19:16 («Quedó perfecta la sección... Agrégale después
// de la sección "Tendencias y Datos"») con sus observaciones: los 3 botones en una fila, «Emergencias y contacto» con Vacunatorios y
// Transporte municipal, los temas en una sola fila con flecha «›», y solo 4 noticias con el botón «Ver (+)» (regla 641).
// Datos: datos/setantos.json (lo renueva cada mañana la tarea «¡Sé-tantos! · Cofrade News»). Cada ficha con fuente oficial o reconocida
// y su fecha de revisión; nada vencido (regla 432); salud solo de fuentes oficiales; seguridad solo como prevención (regla 174).
// Lleva data-no-tr como «Tendencias y Datos» (regla 569): el traductor en vivo la traduce entera a los otros 4 idiomas.
const ST_ON = true;   // 27-12-2026 19:16, Germán: «Agrégale después de la sección "Tendencias y Datos"»
const ST_POR = 4;   // noticias a la vista; «Ver (+)» suma 4 más
const ST_TEMAS = {
  panoramas: ["Panoramas", "M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6"],
  viajes: ["Recorre Chile", "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14"],   // 27-12 22:15, Germán: «"Recorre Chile con Sé-tantos"» (regla 643)
  salud: ["Cuidados médicos", "M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z"],
  comida: ["Alimentación", "M3 11h18a9 9 0 0 1-18 0zM7 7c0-2 2-2 2-4M12 7c0-2 2-2 2-4M17 7c0-2 2-2 2-4"],
  social: ["Vida social", "M9 4.5a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7zM2 21c0-3.9 3.1-7 7-7s7 3.1 7 7M16 4.5a3.5 3.5 0 0 1 0 7M19 14.5c1.8 1.1 3 3.4 3 6.5"],
  deporte: ["Deporte", "M13 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4zM7 21l3-6 3 2v4M9 11l2-4 4 3 3 1M11 7l-4 2-2 3"],
  aprender: ["Aprender", "M2 8l10-5 10 5-10 5zM6 10v5c3 2.5 9 2.5 12 0v-5"],
  beneficios: ["Beneficios y trámites", "M3 6h18v13H3zM3 10h18M7 15h4"],
  seguridad: ["Seguridad", "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"],
};
// «Enviar a mis papás o abuelos» (regla 643): imagen previa aprobada el 27-12 22:19 con una corrección, «En 1 sola fila» los 4 destinatarios.
// Pensado para los hijos de 35 a 55 años que leen el boletín: con un toque le mandan la sección a sus papás por WhatsApp.
const ST_LINK = "https://" + DOMINIO + "/setantos";   // ruta corta que lleva a /edicion#setantos
const ST_FAM = [["Mamá", "Mamá, te mando", "la puedes"], ["Papá", "Papá, te mando", "la puedes"], ["Mis papás", "Papás, les mando", "la pueden"], ["Abuelos", "Abuelos, les mando", "la pueden"]];
function stMsg(f) { return `${f[1]} esta sección de Cofrade News con panoramas, salud y beneficios para personas de 60 y 70 años. Es gratis y ${f[2]} escuchar: ${ST_LINK}`; }
// Regla 648 (27-12-2026, Germán: «Adjunto errores de traducciones y de voz en inglés»): el traductor en vivo dejaba en español los
// textos cortos (botones, temas, teléfonos, etiquetas) y las fichas nuevas, y la voz los leía con la del aparato. Ahora la sección trae
// sus propias traducciones: las fijas, aquí a mano; las de las fichas, en datos/setantos-tr.json (herramientas/traducir_setantos.py,
// flujo «Traducir Sé-tantos»). Cada texto traducido va marcado data-no-resto y la sección lo cambia sola al elegir idioma.
const ST_LS = ["en", "pt", "fr", "de"];
const ST_I18N = {
  "Letra más grande": ["Larger text", "Letra maior", "Texte plus grand", "Größere Schrift"],
  "Letra grande": ["Large text", "Letra grande", "Grand texte", "Große Schrift"],
  "Escuchar esta sección": ["Listen to this section", "Ouvir esta seção", "Écouter cette section", "Diesen Abschnitt anhören"],
  "Escuchar": ["Listen", "Ouvir", "Écouter", "Anhören"],
  "Compartir con mi familia": ["Share with my family", "Compartilhar com minha família", "Partager avec ma famille", "Mit meiner Familie teilen"],
  "Compartir": ["Share", "Compartilhar", "Partager", "Teilen"],
  "Para vivir los 60 y los 70 con salud, alegría y compañía: panoramas, cuidados, comida rica y sana, amigos, deporte y cosas nuevas que aprender.": [
    "To live your 60s and 70s with health, joy and company: outings, care, delicious and healthy food, friends, sports and new things to learn.",
    "Para viver os 60 e os 70 com saúde, alegria e companhia: passeios, cuidados, comida gostosa e saudável, amigos, esporte e coisas novas para aprender.",
    "Pour vivre ses 60 et 70 ans avec santé, joie et compagnie : sorties, soins, cuisine savoureuse et saine, amis, sport et nouvelles choses à apprendre.",
    "Die 60er und 70er mit Gesundheit, Freude und Gesellschaft erleben: Ausflüge, Pflege, leckeres und gesundes Essen, Freunde, Sport und Neues zum Lernen."],
  "Lo esencial de hoy": ["Today's essentials", "O essencial de hoje", "L’essentiel du jour", "Das Wichtigste heute"],
  "¿Tienes papás o abuelos de 60 o 70 años?": ["Do you have parents or grandparents in their 60s or 70s?", "Você tem pais ou avós de 60 ou 70 anos?",
    "Vous avez des parents ou des grands-parents de 60 ou 70 ans ?", "Haben Sie Eltern oder Großeltern in den 60ern oder 70ern?"],
  "Mándales esta sección: panoramas, salud y beneficios para ellos, gratis cada mañana y con voz para escucharla.": [
    "Send them this section: outings, health and benefits for them, free every morning and with a voice to listen to it.",
    "Envie esta seção para eles: passeios, saúde e benefícios, grátis todas as manhãs e com voz para ouvir.",
    "Envoyez-leur cette section : sorties, santé et avantages pour eux, gratuite chaque matin et à écouter.",
    "Schicken Sie ihnen diesen Abschnitt: Ausflüge, Gesundheit und Leistungen für sie, jeden Morgen kostenlos und zum Anhören."],
  "Mamá": ["Mom", "Mãe", "Maman", "Mama"], "Papá": ["Dad", "Pai", "Papa", "Papa"], "Mis papás": ["My parents", "Meus pais", "Mes parents", "Meine Eltern"],
  "Abuelos": ["Grand\u00adparents", "Avós", "Grands-parents", "Groß\u00adeltern"],   // \u00ad: corte suave si no cabe en una línea
  "Enviar a mis papás o abuelos": ["Send to my parents or grandparents", "Enviar para meus pais ou avós", "Envoyer à mes parents ou grands-parents", "An Eltern oder Großeltern senden"],
  "Así llega el mensaje por WhatsApp:": ["This is how the message arrives on WhatsApp:", "Assim a mensagem chega pelo WhatsApp:", "Voici le message qui arrivera sur WhatsApp :", "So kommt die Nachricht bei WhatsApp an:"],
  "Copiar el enlace": ["Copy the link", "Copiar o link", "Copier le lien", "Link kopieren"],
  "Emergencias y contacto": ["Emergencies and contact", "Emergências e contato", "Urgences et contact", "Notfälle und Kontakt"],
  "Fono Mayor (gratis)": ["Fono Mayor, senior helpline (free)", "Fono Mayor, linha para idosos (grátis)", "Fono Mayor, ligne seniors (gratuite)", "Fono Mayor, Seniorentelefon (kostenlos)"],
  "Orientación y buen trato · lunes a viernes, 9:00 a 18:00": ["Guidance and elder care · Monday to Friday, 9:00 to 18:00", "Orientação e bom trato · segunda a sexta, 9:00 às 18:00",
    "Conseils et bientraitance · du lundi au vendredi, de 9:00 à 18:00", "Beratung und guter Umgang · Montag bis Freitag, 9:00 bis 18:00"],
  "Salud Responde": ["Salud Responde, health line", "Salud Responde, linha de saúde", "Salud Responde, ligne santé", "Salud Responde, Gesundheitstelefon"],
  "Dudas de salud, las 24 horas": ["Health questions, 24 hours a day", "Dúvidas de saúde, 24 horas por dia", "Questions de santé, 24 heures sur 24", "Gesundheitsfragen, 24 Stunden am Tag"],
  "Ambulancia SAMU": ["SAMU ambulance", "Ambulância SAMU", "Ambulance SAMU", "Krankenwagen SAMU"],
  "Emergencias médicas": ["Medical emergencies", "Emergências médicas", "Urgences médicales", "Medizinische Notfälle"],
  "Vacunatorios": ["Vaccination centers", "Postos de vacinação", "Centres de vaccination", "Impfstellen"],
  "Buscar el más cercano": ["Find the nearest one", "Encontre o mais próximo", "Trouver le plus proche", "Die nächste finden"],
  "Por región y comuna, con horarios · buscador del Minsal": ["By region and municipality, with opening hours · Minsal search", "Por região e comuna, com horários · buscador do Minsal",
    "Par région et commune, avec horaires · recherche du Minsal", "Nach Region und Gemeinde, mit Öffnungszeiten · Suche des Minsal"],
  "Transporte municipal": ["Municipal transport", "Transporte municipal", "Transport municipal", "Kommunaler Fahrdienst"],
  "Buses y traslados gratis": ["Free buses and rides", "Ônibus e traslados grátis", "Bus et trajets gratuits", "Kostenlose Busse und Fahrten"],
  "Ejemplos y cómo pedirlo en tu municipio": ["Examples and how to request it in your municipality", "Exemplos e como pedir no seu município",
    "Exemples et comment le demander à votre mairie", "Beispiele und wie Sie ihn in Ihrer Gemeinde beantragen"],
  "Todos": ["All", "Todos", "Tous", "Alle"],
  "Panoramas": ["Outings", "Passeios", "Sorties", "Ausflüge"], "Recorre Chile": ["Explore Chile", "Conheça o Chile", "Découvrir le Chili", "Chile entdecken"],
  "Cuidados médicos": ["Health care", "Cuidados de saúde", "Soins de santé", "Gesundheit"], "Alimentación": ["Food", "Alimentação", "Alimentation", "Ernährung"],
  "Vida social": ["Social life", "Vida social", "Vie sociale", "Soziales Leben"], "Deporte": ["Sports", "Esporte", "Sport", "Sport"],
  "Aprender": ["Learning", "Aprender", "Apprendre", "Lernen"], "Beneficios y trámites": ["Benefits and procedures", "Benefícios e trâmites", "Aides et démarches", "Leistungen und Behördengänge"],
  "Seguridad": ["Safety", "Segurança", "Sécurité", "Sicherheit"],
  "Ver (+)": ["See more (+)", "Ver mais (+)", "Voir plus (+)", "Mehr (+)"],
  "Cofrade News revisa cada dato a diario y lo quita cuando vence. ¿Conoces un panorama o un taller para personas mayores en tu comuna? Escríbenos y lo revisamos para publicarlo.": [
    "Cofrade News checks every detail daily and removes it when it expires. Do you know an outing or a workshop for older adults in your town? Write to us and we'll review it for publication.",
    "O Cofrade News revisa cada dado diariamente e o retira quando vence. Conhece um passeio ou uma oficina para idosos na sua comuna? Escreva para nós e vamos revisar para publicar.",
    "Cofrade News vérifie chaque information chaque jour et la retire à son expiration. Vous connaissez une sortie ou un atelier pour seniors dans votre commune ? Écrivez-nous, nous l’examinerons pour la publier.",
    "Cofrade News prüft jede Angabe täglich und entfernt sie, wenn sie abläuft. Kennen Sie einen Ausflug oder Kurs für Senioren in Ihrer Gemeinde? Schreiben Sie uns, wir prüfen ihn für eine Veröffentlichung."],
  "Sé-tantos en tu comuna": ["Counting Age in your town", "A Idade Conta na sua comuna", "L’âge compte dans votre commune", "Alter zählt in Ihrer Gemeinde"],
  "Elige tu comuna y te mostramos lo que informa hoy tu municipalidad.": ["Choose your municipality and we'll show you what your town hall reports today.",
    "Escolha sua comuna e mostramos o que sua prefeitura informa hoje.", "Choisissez votre commune et nous vous montrons ce que votre mairie annonce aujourd’hui.",
    "Wählen Sie Ihre Gemeinde, und wir zeigen Ihnen, was Ihre Gemeindeverwaltung heute meldet."],
  "Tu comuna": ["Your municipality", "Sua comuna", "Votre commune", "Ihre Gemeinde"],
  "Elige tu comuna": ["Choose your municipality", "Escolha sua comuna", "Choisissez votre commune", "Gemeinde wählen"],
};
// «Enviar a mis papás o abuelos» en el idioma de quien lo manda: [saludo y verbo, «la puedes escuchar»] por destinatario, y la frase.
const ST_FAM_L = {
  en: [[["Mom, I'm sending you", "you can listen to it"], ["Dad, I'm sending you", "you can listen to it"], ["Mom and Dad, I'm sending you", "you can listen to it"], ["Grandma and Grandpa, I'm sending you", "you can listen to it"]],
    (g, p) => `${g} this section of Cofrade News with outings, health and benefits for people in their 60s and 70s. It's free and ${p}: ${ST_LINK}`],
  pt: [[["Mãe, estou te mandando", "você pode ouvir"], ["Pai, estou te mandando", "você pode ouvir"], ["Pais, estou mandando para vocês", "vocês podem ouvir"], ["Vovós, estou mandando para vocês", "vocês podem ouvir"]],
    (g, p) => `${g} esta seção do Cofrade News com passeios, saúde e benefícios para pessoas de 60 e 70 anos. É grátis e ${p}: ${ST_LINK}`],
  fr: [[["Maman, je t’envoie", "tu peux l’écouter"], ["Papa, je t’envoie", "tu peux l’écouter"], ["Papa, Maman, je vous envoie", "vous pouvez l’écouter"], ["Papi, Mamie, je vous envoie", "vous pouvez l’écouter"]],
    (g, p) => `${g} cette section de Cofrade News avec des sorties, la santé et des avantages pour les personnes de 60 et 70 ans. C’est gratuit et ${p} : ${ST_LINK}`],
  de: [[["Mama, ich schicke dir", "du kannst ihn anhören"], ["Papa, ich schicke dir", "du kannst ihn anhören"], ["Mama und Papa, ich schicke euch", "ihr könnt ihn anhören"], ["Oma und Opa, ich schicke euch", "ihr könnt ihn anhören"]],
    (g, p) => `${g} diesen Abschnitt von Cofrade News mit Ausflügen, Gesundheit und Leistungen für Menschen in den 60ern und 70ern. Er ist kostenlos und ${p}: ${ST_LINK}`],
};
const ST_MSGS = (() => { const o = { es: ST_FAM.map(stMsg) }; for (const l of ST_LS) o[l] = ST_FAM_L[l][0].map((x) => ST_FAM_L[l][1](x[0], x[1])); return o; })();
// Textos que la sección escribe sola al elegir una comuna o copiar el enlace, en los 5 idiomas.
const ST_UI = {
  es: { busca: "Buscando las noticias de ", nada: "Hoy no hay noticias vigentes de la Municipalidad de {n}. Cada mañana revisamos su página oficial.", fuente: "Ver la fuente",
    tip: "<b>Un consejo:</b> en la Municipalidad de {n} pregunta por la oficina o el programa de personas mayores. Ahí te cuentan de talleres, clubes, paseos y ayudas, y del transporte gratis si tu comuna lo tiene.",
    todas: "Ver todas las noticias de {n}", copiado: "¡Enlace copiado!", copia: "Copia este enlace:", rm: "Región Metropolitana", rde: "Región de " },
  en: { busca: "Looking for the news from ", nada: "There is no current news from the Municipality of {n} today. We check its official page every morning.", fuente: "See the source",
    tip: "<b>A tip:</b> at the Municipality of {n}, ask for the office or program for older adults. They will tell you about workshops, clubs, outings and support, and free transport if your town offers it.",
    todas: "See all the news from {n}", copiado: "Link copied!", copia: "Copy this link:", rm: "Santiago Metropolitan Region", rde: "Region of " },
  pt: { busca: "Buscando as notícias de ", nada: "Hoje não há notícias vigentes da Prefeitura de {n}. Toda manhã revisamos a página oficial.", fuente: "Ver a fonte",
    tip: "<b>Uma dica:</b> na Prefeitura de {n}, pergunte pelo escritório ou programa para idosos. Lá contam sobre oficinas, clubes, passeios e ajudas, e sobre transporte grátis se a sua comuna tiver.",
    todas: "Ver todas as notícias de {n}", copiado: "Link copiado!", copia: "Copie este link:", rm: "Região Metropolitana", rde: "Região de " },
  fr: { busca: "Recherche des nouvelles de ", nada: "Aucune nouvelle en cours de la mairie de {n} aujourd’hui. Nous vérifions sa page officielle chaque matin.", fuente: "Voir la source",
    tip: "<b>Un conseil :</b> à la mairie de {n}, demandez le bureau ou le programme pour les seniors. On vous parlera des ateliers, clubs, sorties et aides, et du transport gratuit si votre commune en propose.",
    todas: "Voir toutes les nouvelles de {n}", copiado: "Lien copié !", copia: "Copiez ce lien :", rm: "Région métropolitaine", rde: "Région de " },
  de: { busca: "Nachrichten aus ", nada: "Heute gibt es keine aktuellen Meldungen der Gemeinde {n}. Wir prüfen jeden Morgen ihre offizielle Seite.", fuente: "Quelle ansehen",
    tip: "<b>Ein Tipp:</b> Fragen Sie bei der Gemeinde {n} nach dem Büro oder Programm für Senioren. Dort erfahren Sie mehr über Kurse, Clubs, Ausflüge und Hilfen und über kostenlosen Transport, falls Ihre Gemeinde ihn anbietet.",
    todas: "Alle Nachrichten aus {n}", copiado: "Link kopiert!", copia: "Kopieren Sie diesen Link:", rm: "Hauptstadtregion", rde: "Region " },
};
// Regla 650 (28-12-2026, Germán: «cuando aparezca en inglés el Setantos, tienes que traducirlo y cambiarlo por... Counting Age Partners»).
const ST_NOMBRE = { en: "Counting Age Partners" };
// Registro de traducciones de una sección: reg(es) devuelve los atributos para el elemento y guarda su traducción por idioma.
function stReg(tr) {
  const K = [];
  const reg = (es, html) => {
    const k = String(es == null ? "" : es).replace(/\s+/g, " ").trim(), o = {};
    let ok = false;
    ST_LS.forEach((l, i) => { let v = (ST_I18N[k] && ST_I18N[k][i]) || (tr && tr[l] && tr[l][k]); if (v && ST_NOMBRE[l]) v = v.replace(/Sé-tantos/g, ST_NOMBRE[l]); if (v) { o[l] = html ? stTxt(v) : stEsc(v); ok = true; } });
    if (!ok) return "";
    K.push(o);
    return ` data-st-k="${K.length - 1}" data-no-resto`;
  };
  return { reg, K };
}
const ST_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
// «Emergencias y contacto» (verificado el 27-12-2026: Fono Mayor en Ventanilla Única Social, actualizado el 19-11-2026; Salud Responde 24 horas
// en Minsal; buscador de vacunatorios del Minsal). La tarea diaria los revisa; si un número cambia, se corrige aquí.
const ST_FONOS = [
  ["tel:800400035", "Fono Mayor (gratis)", "800 400 035", "Orientación y buen trato · lunes a viernes, 9:00 a 18:00", "M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z", ""],
  ["tel:6003607777", "Salud Responde", "600 360 7777", "Dudas de salud, las 24 horas", "M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z", ""],
  ["tel:131", "Ambulancia SAMU", "131", "Emergencias médicas", "M12 5v14M5 12h14", ""],
  ["https://diprece.minsal.cl/wp-content/uploads/2026/02/puntosvacunacion.html", "Vacunatorios", "Buscar el más cercano", "Por región y comuna, con horarios · buscador del Minsal", "m18 2 4 4M17 7l3-3M19 9 8.7 19.3a2.4 2.4 0 0 1-3.4 0l-.6-.6a2.4 2.4 0 0 1 0-3.4L15 5M9 11l4 4M5 19l-3 3M14 4l6 6", "az"],
  ["#st-transporte-municipal", "Transporte municipal", "Buses y traslados gratis", "Ejemplos y cómo pedirlo en tu municipio", "M7 3h10a3 3 0 0 1 3 3v11H4V6a3 3 0 0 1 3-3zM4 11h16M8 21v-4M16 21v-4M8 14h.01M16 14h.01", "az"],
];

async function stLeer(ctx) {
  try {
    const r = await desdeGitHub("datos/setantos.json", 900, ctx, null, 600);
    if (!r) return null;
    const d = await r.json();
    if (!d || !Array.isArray(d.fichas)) return null;
    try { const t = await desdeGitHub("datos/setantos-tr.json", 900, ctx, null, 600); const j = t ? await t.json() : null; d._tr = j && j.tr; } catch (e) { /* sin traducciones: queda el traductor en vivo */ }
    return d;
  } catch (e) { return null; }
}
function stEsc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function stTxt(s) { return stEsc(s).replace(/\*\*([^*]{1,120})\*\*/g, "<b>$1</b>"); }   // «**Museo Histórico Nacional**» → negrita
function stFecha(f) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f || ""); return m ? `${+m[3]} de ${ST_MES[+m[2] - 1]} de ${m[1]}` : ""; }
function stCorta(f) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f || ""); return m ? `${m[3]}-${m[2]}-${m[1]}` : ""; }
function stUrl(u) { return /^https?:\/\//.test(u || ""); }
function stValida(t, hoy) {
  return t && t.id && /^[a-z0-9-]{3,60}$/.test(t.id) && Array.isArray(t.temas) && t.temas.length && t.temas.every((k) => ST_TEMAS[k]) && t.titulo
    && Array.isArray(t.puntos) && t.puntos.length && Array.isArray(t.fuentes) && t.fuentes.some((f) => stUrl(f.u))
    && /^\d{4}-\d{2}-\d{2}$/.test(t.revisado || "") && t.revisado <= hoy && (!t.vence || t.vence >= hoy);
}
function stFichas(d, hoy) { return ((d && d.fichas) || []).filter((t) => stValida(t, hoy)); }
function stEsencial(d, hoy) { return ((d && d.esencial) || []).filter((e) => e && e.t && (!e.vence || e.vence >= hoy)).slice(0, 3); }
const ST_SVG = (p, w = 18) => `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${p}"/></svg>`;
const ST_CSS = `<style id="stCss">#setantos{--st-esc:1}
#setantos .st-cuerpo{font-size:calc(1em * var(--st-esc))}
#setantos .st-lema{margin:4px 0 16px;color:var(--gris,#5b6678);max-width:62ch}
#setantos .st-barra{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 20px}
#setantos .st-btn{min-height:44px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;text-decoration:none;padding:0 18px;transition:background-color .15s ease}
#setantos .st-btn:hover,#setantos .st-chip:hover{background:rgba(184,137,43,.14)}
#setantos .st-btn:focus-visible,#setantos .st-chip:focus-visible,#setantos a:focus-visible,#setantos .st-fl:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#setantos .st-btn[aria-pressed=true],#setantos .st-chip[aria-pressed=true]{background:#0B1F3A;border-color:#0B1F3A;color:#F4EEDF}
#setantos .st-barra .st-btn{flex-direction:column;gap:4px;min-height:64px;padding:0 6px;font-size:13px;border-radius:18px;text-align:center}
#setantos .st-lg{display:none}
@media(min-width:620px){#setantos .st-barra{display:flex}#setantos .st-barra .st-btn{flex-direction:row;min-height:46px;padding:0 18px;font-size:15px;border-radius:23px;gap:8px}#setantos .st-lg{display:inline}#setantos .st-ct{display:none}}
#setantos .st-esen{border:1px solid var(--linea,#e6dfcf);background:rgba(184,137,43,.08);border-radius:16px;padding:16px 18px 6px;margin:0 0 22px}
#setantos .st-esen h3,#setantos .st-ft{font:700 clamp(18px,1.6vw,20px)/1.3 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 10px;color:#0B1F3A}
#setantos .st-esen ol{margin:0;padding-left:1.3em}#setantos .st-esen li{margin:0 0 12px;line-height:1.5}#setantos .st-esen li b{display:block}
#setantos .st-vig{display:inline-block;white-space:nowrap;font-weight:700;font-size:12.5px;padding:2px 9px;border-radius:10px;background:#E4F3EA;color:#1E6B45;margin-top:4px}
#setantos .st-fonos{display:grid;gap:10px;margin:0 0 24px;grid-template-columns:repeat(auto-fit,minmax(270px,1fr))}
#setantos a.st-fono{display:flex;gap:14px;align-items:center;border:1px solid var(--linea,#e6dfcf);background:var(--papel,#fff);border-radius:16px;padding:12px 16px;text-decoration:none;color:inherit;min-height:72px}
#setantos a.st-fono:hover{border-color:#B8892B}
#setantos .st-ic{flex:none;width:44px;height:44px;border-radius:50%;background:#B8892B;color:#fff;display:grid;place-items:center}#setantos .st-ic.az{background:#0B1F3A}
#setantos .st-fono small{display:block;color:var(--gris,#5b6678);font-size:13px;line-height:1.35}#setantos .st-fono b{display:block;font-size:21px;letter-spacing:.02em;line-height:1.25}#setantos .st-fono b.st-x{font-size:17px;letter-spacing:0}
#setantos .st-chw{position:relative;margin:0 0 18px}
#setantos .st-chips{display:flex;flex-wrap:nowrap;gap:10px;overflow-x:auto;scroll-behavior:smooth;scrollbar-width:none;padding:2px 2px 4px}#setantos .st-chips::-webkit-scrollbar{display:none}
#setantos .st-chip{flex:none;white-space:nowrap;min-height:44px;padding:0 16px;border-radius:22px;border:1.5px solid #B8892B;background:transparent;color:inherit;font-weight:700;font-family:inherit;font-size:15px;cursor:pointer;display:inline-flex;align-items:center;gap:7px}
#setantos .st-chip svg{color:#B8892B}#setantos .st-chip[aria-pressed=true] svg{color:inherit}
#setantos .st-fl{position:absolute;top:0;bottom:4px;width:60px;border:0;cursor:pointer;display:flex;align-items:center;padding:0;color:#0B1F3A}
#setantos .st-fl span{width:44px;height:44px;border-radius:50%;background:var(--papel,#fff);border:1.5px solid #B8892B;display:grid;place-items:center;box-shadow:0 1px 4px rgba(0,0,0,.12)}
#setantos .st-fl.der{right:0;justify-content:flex-end;background:linear-gradient(90deg,transparent,var(--papel,#fbf8f1) 45%)}
#setantos .st-fl.izq{left:0;justify-content:flex-start;background:linear-gradient(270deg,transparent,var(--papel,#fbf8f1) 45%)}#setantos .st-fl[hidden]{display:none}
#setantos .st-g{display:grid;gap:16px}@media(min-width:900px){#setantos .st-g{grid-template-columns:repeat(2,1fr)}}
#setantos article.st-t{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:18px 18px 14px;background:var(--papel,#fff);display:flex;flex-direction:column}#setantos article.st-t[hidden]{display:none}
#setantos .st-cat{display:inline-flex;align-items:center;gap:7px;font-weight:800;font-size:13px;letter-spacing:.02em;color:#8a6418;margin-bottom:8px}#setantos .st-cat svg{flex:none;color:#B8892B}
#setantos article.st-t h3{font:700 clamp(18px,1.5vw,20px)/1.28 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 6px;color:#0B1F3A}
#setantos .st-baj{margin:0 0 10px;color:var(--gris,#5b6678)}
#setantos ul.st-p{margin:0 0 10px;padding-left:20px}#setantos ul.st-p li{margin:7px 0;line-height:1.5}
#setantos a.st-ir{align-self:flex-start;margin:4px 0 12px}
#setantos .st-pie{margin-top:auto;padding-top:10px;border-top:1px solid var(--linea,#e6dfcf);font-size:13px;color:var(--gris,#5b6678)}
#setantos .st-pie a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:2px;display:inline-block;padding:3px 0}#setantos .st-rev{display:block;margin-top:4px}
#setantos .st-masw{display:flex;justify-content:center;margin:16px 0 4px}#setantos .st-masw[hidden]{display:none}#setantos .st-vermas{min-width:170px}
#setantos .st-fam{border:2px solid #1F7A4D;background:#EEF7F1;border-radius:18px;padding:18px 16px 12px;margin:0 0 24px}
#setantos .st-fam h3{font:700 clamp(19px,1.7vw,22px)/1.25 "Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;margin:0 0 6px;color:#0B1F3A}
#setantos .st-fam>p{margin:0 0 14px;color:#3d4757;line-height:1.5}
#setantos .st-para{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin:0 0 12px}
#setantos .st-pc{min-height:44px;min-width:0;border-radius:22px;border:1.5px solid #1F7A4D;background:#fff;color:#1F7A4D;font-family:inherit;font-weight:700;font-size:15px;line-height:1.05;padding:0 4px;white-space:nowrap;cursor:pointer;-webkit-hyphens:auto;hyphens:auto}
#setantos .st-pc.st-2l{white-space:normal}
@media(max-width:420px){#setantos .st-pc{font-size:13.5px;padding:0 2px}}
@media(max-width:380px){#setantos .st-fam{padding:16px 12px 10px}#setantos .st-para{gap:5px}#setantos .st-pc{font-size:13px;padding:0 1px;letter-spacing:-.01em}}
#setantos .st-pc[aria-pressed=true]{background:#1F7A4D;color:#fff}
#setantos .st-pc:focus-visible,#setantos .st-wa:focus-visible,#setantos .st-cop:focus-visible,#setantos .st-sel:focus-visible{outline:3px solid #B8892B;outline-offset:2px}
#setantos a.st-wa{display:flex;align-items:center;justify-content:center;gap:10px;min-height:56px;border-radius:28px;background:#1F7A4D;color:#fff;font-weight:800;font-size:17px;text-decoration:none;padding:0 14px;text-align:center}
#setantos a.st-wa:hover{background:#185f3c}
#setantos .st-prev{background:#fff;border:1px solid #cfe3d6;border-radius:14px;padding:12px 14px;margin:12px 0 4px;font-size:15px;line-height:1.45;overflow-wrap:anywhere}
#setantos .st-prev small{display:block;color:#5b6678;font-size:13px;margin-bottom:4px}
#setantos .st-cop{display:block;margin:0 auto;background:none;border:0;color:#1F7A4D;font-family:inherit;font-weight:700;font-size:15px;text-decoration:underline;text-underline-offset:3px;min-height:44px;padding:0 12px;cursor:pointer}
#setantos .st-com{border:1px solid var(--linea,#e6dfcf);border-radius:16px;padding:16px 16px 6px;margin:22px 0 0}#setantos .st-com[hidden]{display:none}
#setantos .st-com>p{margin:0 0 12px;color:var(--gris,#5b6678)}
#setantos .st-sel{width:100%;max-width:420px;min-height:48px;border-radius:12px;border:1.5px solid #B8892B;background:var(--papel,#fff);color:inherit;font-family:inherit;font-size:17px;padding:0 12px;margin:0 0 12px}
#setantos ul.st-cl{margin:0 0 12px;padding-left:20px}#setantos ul.st-cl li{margin:0 0 10px;line-height:1.5}#setantos ul.st-cl li b{display:block}
#setantos ul.st-cl a,#setantos .st-tip a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:2px}
#setantos .st-tip{background:rgba(184,137,43,.08);border-radius:12px;padding:12px 14px;margin:0 0 12px;line-height:1.5}
#setantos .st-com .st-btn{margin:0 0 12px}
html.oscuro #setantos .st-fam,html[data-theme=dark] #setantos .st-fam{background:transparent}
html.oscuro #setantos .st-fam h3,html[data-theme=dark] #setantos .st-fam h3,html.oscuro #setantos .st-fam>p,html[data-theme=dark] #setantos .st-fam>p{color:inherit}
html.oscuro #setantos .st-pc,html[data-theme=dark] #setantos .st-pc,html.oscuro #setantos .st-prev,html[data-theme=dark] #setantos .st-prev{background:transparent;color:inherit}
html.oscuro #setantos .st-pc[aria-pressed=true],html[data-theme=dark] #setantos .st-pc[aria-pressed=true]{background:#1F7A4D;color:#fff}
html.oscuro #setantos .st-cop,html[data-theme=dark] #setantos .st-cop{color:#7fd1a5}
#setantos .st-nota{margin:18px 0 0;font-size:14px;color:var(--gris,#5b6678)}
html.oscuro #setantos article.st-t h3,html[data-theme=dark] #setantos article.st-t h3,html.oscuro #setantos .st-esen h3,html[data-theme=dark] #setantos .st-esen h3,html.oscuro #setantos .st-ft,html[data-theme=dark] #setantos .st-ft{color:inherit}
html.oscuro #setantos article.st-t,html[data-theme=dark] #setantos article.st-t,html.oscuro #setantos a.st-fono,html[data-theme=dark] #setantos a.st-fono{background:transparent}
html.oscuro #setantos .st-ic.az,html[data-theme=dark] #setantos .st-ic.az{background:#33476A}
html.oscuro #setantos .st-fl,html[data-theme=dark] #setantos .st-fl{color:inherit}
html.oscuro #setantos .st-fl span,html[data-theme=dark] #setantos .st-fl span{background:#152033}
html.oscuro #setantos .st-fl.der,html[data-theme=dark] #setantos .st-fl.der{background:linear-gradient(90deg,transparent,#0E1522 45%)}
html.oscuro #setantos .st-fl.izq,html[data-theme=dark] #setantos .st-fl.izq{background:linear-gradient(270deg,transparent,#0E1522 45%)}
@media print{#setantos .st-barra,#setantos .st-chw,#setantos .st-masw,#setantos .st-fam,#setantos .st-com{display:none}}</style>`;
function stFicha(t, k, R) {
  const reg = (R && R.reg) || (() => "");
  const [cn, ic] = ST_TEMAS[t.temas[0]];
  const fu = t.fuentes.filter((f) => stUrl(f.u)).map((f) => `<a href="${stEsc(f.u)}" target="_blank" rel="noopener">${stEsc(f.n)}</a>`).join(" · ");
  const b = t.boton && stUrl(t.boton.u) ? `<a class="st-btn st-ir" data-voz="no" href="${stEsc(t.boton.u)}" target="_blank" rel="noopener"${reg(t.boton.t || "Ir a la fuente")}>${stEsc(t.boton.t || "Ir a la fuente")}</a>`
    : t.boton && /^tel:\d{3,12}$/.test(t.boton.u || "") ? `<a class="st-btn st-ir" data-voz="no" href="${stEsc(t.boton.u)}"${reg(t.boton.t)}>${stEsc(t.boton.t)}</a>` : "";
  return `<article class="st-t" id="st-${stEsc(t.id)}" data-t="${stEsc(t.temas.join(" "))}"${k >= ST_POR ? " hidden" : ""}><div class="st-cat">${ST_SVG(ic)}<span${reg(t.etiqueta || cn)}>${stEsc(t.etiqueta || cn)}</span></div>
<h3${reg(t.titulo)}>${stEsc(t.titulo)}</h3>${t.bajada ? `<p class="st-baj"${reg(t.bajada, 1)}>${stTxt(t.bajada)}</p>` : ""}<ul class="st-p">${t.puntos.map((p) => `<li${reg(p, 1)}>${stTxt(p)}</li>`).join("")}</ul>${b}
<div class="st-pie" data-voz="no">${t.plazo && t.vence ? `<span class="st-vig">Hasta el ${stCorta(t.vence)}</span><br>` : ""}Fuente: ${fu}<span class="st-rev">Revisado el ${stFecha(t.revisado)}</span></div></article>`;
}
// Regla 647: «Escuchar esta sección» espera a que llegue el índice de la voz grabada (Catalina, Emma…) antes de saltar a la sección;
// si saltaba de inmediato, las primeras frases salían con la voz del aparato (robótica, británica en inglés).
const ST_JS = `<script>(function(){var S=document.getElementById('setantos');if(!S||S.__st)return;S.__st=1;var D=document,POR=${ST_POR},lim=POR,filtro='todo',M=${JSON.stringify(ST_MSGS).replace(/</g, "\\u003c")},UI=${JSON.stringify(ST_UI).replace(/</g, "\\u003c")},sel0=0;
function LG(){var l=String(window.__lang||D.documentElement.lang||'es').slice(0,2).toLowerCase();return M[l]?l:'es'}
var arts=[].slice.call(S.querySelectorAll('article.st-t')),chips=[].slice.call(S.querySelectorAll('.st-chip')),masW=S.querySelector('.st-masw');
function pinta(){var ok=arts.filter(function(a){return filtro==='todo'||(' '+a.getAttribute('data-t')+' ').indexOf(' '+filtro+' ')>=0});arts.forEach(function(a){a.hidden=true});ok.forEach(function(a,i){a.hidden=i>=lim});if(masW)masW.hidden=ok.length<=lim}
chips.forEach(function(c){c.addEventListener('click',function(){filtro=c.getAttribute('data-f');lim=POR;chips.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});pinta()})});
if(masW)masW.querySelector('button').addEventListener('click',function(){var p=lim;lim+=POR;pinta();var v=arts.filter(function(a){return!a.hidden});if(v[p]){var h=v[p].querySelector('h3');h.setAttribute('tabindex','-1');try{h.focus({preventScroll:true})}catch(e){}}});
var fila=S.querySelector('.st-chips'),fd=S.querySelector('.st-fl.der'),fi=S.querySelector('.st-fl.izq');
function fl(){if(!fila)return;var m=fila.scrollWidth-fila.clientWidth;fi.hidden=fila.scrollLeft<8;fd.hidden=m<=8||fila.scrollLeft>=m-8}
if(fila){fd.addEventListener('click',function(){fila.scrollBy({left:fila.clientWidth*.7})});fi.addEventListener('click',function(){fila.scrollBy({left:-fila.clientWidth*.7})});fila.addEventListener('scroll',fl,{passive:true});addEventListener('resize',fl);fl()}
[].forEach.call(S.querySelectorAll('a.st-fono[href^="#st-"]'),function(a){a.addEventListener('click',function(){var t=D.getElementById(a.getAttribute('href').slice(1));if(!t)return;var c=S.querySelector('.st-chip[data-f=todo]');if(c)c.click();var k=arts.indexOf(t);if(k>=lim){lim=Math.ceil((k+1)/POR)*POR;pinta()}})});
var big=S.querySelector('[data-st=letra]');big.addEventListener('click',function(){var on=big.getAttribute('aria-pressed')!=='true';big.setAttribute('aria-pressed',on?'true':'false');S.style.setProperty('--st-esc',on?'1.2':'1')});
S.querySelector('[data-st=oir]').addEventListener('click',function(){var A=window.__cnVozAPI;if(A&&A.secciones){var k=-1;A.secciones().forEach(function(s,i){if(s[1]==='setantos')k=i});if(k>=0){A.encender(false);var t0=Date.now();(function va(){var n=null;try{n=A.neuro&&A.neuro()}catch(e){}if((n&&n.modo)||Date.now()-t0>3000){A.ordenar({tipo:'sec',k:k});return}setTimeout(va,120)})();return}}var B=D.getElementById('cnVozMenu');if(B)B.click()});
S.querySelector('[data-st=comp]').addEventListener('click',function(){var d={title:'¡Sé-tantos! Felices y Plenos · Cofrade News',text:'Panoramas, salud, deporte y beneficios para personas de 60 y 70 años, gratis cada día en Cofrade News.',url:location.origin+'/edicion#setantos'};if(navigator.share){navigator.share(d).catch(function(){})}else{window.open('https://wa.me/?text='+encodeURIComponent(d.text+' '+d.url),'_blank','noopener')}});
var fam=S.querySelector('.st-fam');if(fam){var pcs=[].slice.call(fam.querySelectorAll('.st-pc')),wa=fam.querySelector('.st-wa'),pv=fam.querySelector('.st-prev span');
function msg(i){sel0=i;var t=M[LG()][i];pcs.forEach(function(b,j){b.setAttribute('aria-pressed',j===i?'true':'false')});pv.textContent=t;wa.href='https://wa.me/?text='+encodeURIComponent(t)}
pcs.forEach(function(b,i){b.addEventListener('click',function(){msg(i)})});
var cop=fam.querySelector('.st-cop');cop.addEventListener('click',function(){var u=${JSON.stringify(ST_LINK)},t0=cop.innerHTML;function ok(){cop.textContent=UI[LG()].copiado;setTimeout(function(){cop.innerHTML=t0},2200)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(ok,function(){window.prompt(UI[LG()].copia,u)})}else{window.prompt(UI[LG()].copia,u)}})}
function stCom(){var T=window.__cnTcm,cw=S.querySelector('.st-com');if(!T||!cw||cw.__ok)return;cw.__ok=1;var sel=D.getElementById('stCom'),R=D.getElementById('stComR'),G={};
function e(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
var OG=[];function rl(r){var u=UI[LG()];return r==='Metropolitana'?u.rm:u.rde+r}
T.C.forEach(function(c){(G[c[2]]=G[c[2]]||[]).push(c)});T.reg.forEach(function(r){if(!G[r])return;var og=D.createElement('optgroup');og.label=rl(r);OG.push([og,r]);G[r].forEach(function(c){og.appendChild(new Option(c[1],c[0]))});sel.appendChild(og)});
function ver(id){if(!id){sel.value='';R.innerHTML='';return}sel.value=id;var n=T.nom(id),u=UI[LG()];R.innerHTML='<p>'+u.busca+e(n)+'…</p>';
T.datos().then(function(d){if(sel.value!==id)return;var ns=((d&&d.noticias||{})[id]||[]).filter(T.vig).slice(0,3);
R.innerHTML=(ns.length?'<ul class="st-cl">'+ns.map(function(x){return '<li><b>'+e(x.h)+'</b>'+e(x.p||'')+(x.vt?' <span class="st-vig">'+e(x.vt)+'</span>':'')+(/^https?:\\/\\//.test(x.u||'')?' <a href="'+e(x.u)+'" target="_blank" rel="noopener">'+u.fuente+'</a>':'')+'</li>'}).join('')+'</ul>':'<p>'+u.nada.replace('{n}',e(n))+'</p>')
+'<p class="st-tip">'+u.tip.replace('{n}',e(n))+'</p><a class="st-btn" href="/comuna/'+e(id)+'">'+u.todas.replace('{n}',e(n))+'</a>'})}
window.__stComVer=function(){OG.forEach(function(x){x[0].label=rl(x[1])});if(sel.value)ver(sel.value)};
sel.addEventListener('change',function(){if(sel.value)T.elegir(sel.value);else T.volver()});D.addEventListener('cn-comuna',function(ev){ver(ev.detail||'')});
var g=null;try{g=localStorage.getItem('cn-comuna')}catch(er){}if(g&&T.con[g])ver(g);cw.hidden=!T.C.length}
if(window.__cnTcm)stCom();else D.addEventListener('DOMContentLoaded',stCom);
var TJ=S.querySelector('script.st-trj'),TK=[];try{TK=TJ?JSON.parse(TJ.textContent):[]}catch(er){}var tks=[].slice.call(S.querySelectorAll('[data-st-k]')),t0=tks.map(function(x){return x.innerHTML}),lv='es';
function idi(){var l=LG();if(l===lv)return;lv=l;tks.forEach(function(x,i){var m=TK[+x.getAttribute('data-st-k')],v=l!=='es'&&m&&m[l]?m[l]:t0[i];if(x.innerHTML!==v)x.innerHTML=v});if(fam){msg(sel0);cabe()}if(window.__stComVer)window.__stComVer()}
function cabe(){if(!fam)return;[].forEach.call(fam.querySelectorAll('.st-pc'),function(b){b.style.fontSize='';b.classList.remove('st-2l');if(b.scrollWidth>b.clientWidth+1)b.classList.add('st-2l');var f=parseFloat(getComputedStyle(b).fontSize)||15;while((b.scrollWidth>b.clientWidth+1||b.scrollHeight>b.clientHeight+1)&&f>11){f-=.5;b.style.fontSize=f+'px'}})}
addEventListener('resize',function(){cabe()});
D.addEventListener('cofrade-idioma',function(){setTimeout(idi,0)});D.addEventListener('cofrade-idioma-listo',function(){setTimeout(idi,0)});
try{new MutationObserver(function(){idi()}).observe(D.documentElement,{attributes:true,attributeFilter:['lang']})}catch(er){}idi();
pinta()})()</script>`;
const ST_LEMA = "Para vivir los 60 y los 70 con salud, alegría y compañía: panoramas, cuidados, comida rica y sana, amigos, deporte y cosas nuevas que aprender.";
const ST_NOTA = "Cofrade News revisa cada dato a diario y lo quita cuando vence. ¿Conoces un panorama o un taller para personas mayores en tu comuna? Escríbenos y lo revisamos para publicarlo.";
function stSeccion(n, d, hoy) {
  const F = stFichas(d, hoy);
  if (!F.length) return "";   // sin fichas vigentes no se muestra la sección (nunca una caja vacía)
  const R = stReg(d && d._tr), reg = R.reg;
  const E = stEsencial(d, hoy), usados = Object.keys(ST_TEMAS).filter((k) => F.some((t) => t.temas.includes(k)));
  const esen = E.length ? `<div class="st-esen"><h3${reg("Lo esencial de hoy")}>Lo esencial de hoy</h3><ol>${E.map((e) => `<li><b${reg(e.t)}>${stEsc(e.t)}</b>${e.d ? `<span${reg(e.d)}>${stEsc(e.d)}</span>` : ""}${e.etq ? ` <span class="st-vig" data-voz="no"${reg(e.etq)}>${stEsc(e.etq)}</span>` : ""}</li>`).join("")}</ol></div>` : "";
  const fonos = `<h3 class="st-ft" id="stFonos"${reg("Emergencias y contacto")}>Emergencias y contacto</h3><div class="st-fonos" aria-labelledby="stFonos">${ST_FONOS.filter((f) => !/^#st-/.test(f[0]) || F.some((t) => "#st-" + t.id === f[0])).map((f) => `<a class="st-fono" href="${stEsc(f[0])}"${stUrl(f[0]) ? ' target="_blank" rel="noopener"' : ""}><span class="st-ic${f[5] ? " " + f[5] : ""}">${ST_SVG(f[4], 22)}</span><span><small${reg(f[1])}>${stEsc(f[1])}</small><b${/\d/.test(f[2]) ? "" : ' class="st-x"' + reg(f[2])}>${stEsc(f[2])}</b><small${reg(f[3])}>${stEsc(f[3])}</small></span></a>`).join("")}</div>`;
  const chips = `<div class="st-chw" data-voz="no"><button class="st-fl izq" type="button" aria-label="Ver temas anteriores" hidden><span>${ST_SVG("m15 18-6-6 6-6", 20)}</span></button><div class="st-chips" role="group" aria-label="Elige un tema"><button class="st-chip" type="button" data-f="todo" aria-pressed="true"${reg("Todos")}>Todos</button>${usados.map((k) => `<button class="st-chip" type="button" data-f="${k}" aria-pressed="false">${ST_SVG(ST_TEMAS[k][1])}<span${reg(ST_TEMAS[k][0])}>${ST_TEMAS[k][0]}</span></button>`).join("")}</div><button class="st-fl der" type="button" aria-label="Ver más temas"><span>${ST_SVG("m9 18 6-6-6-6", 20)}</span></button></div>`;
  const fam = `<div class="st-fam" data-voz="no"><h3${reg("¿Tienes papás o abuelos de 60 o 70 años?")}>¿Tienes papás o abuelos de 60 o 70 años?</h3><p${reg("Mándales esta sección: panoramas, salud y beneficios para ellos, gratis cada mañana y con voz para escucharla.")}>Mándales esta sección: panoramas, salud y beneficios para ellos, gratis cada mañana y con voz para escucharla.</p>
<div class="st-para" role="group" aria-label="¿A quién se lo mandas?">${ST_FAM.map((f, i) => `<button class="st-pc" type="button" aria-pressed="${i ? "false" : "true"}"${reg(f[0])}>${f[0]}</button>`).join("")}</div>
<a class="st-wa" href="https://wa.me/?text=${encodeURIComponent(stMsg(ST_FAM[0]))}" target="_blank" rel="noopener">${ST_SVG("M7.9 20A9 9 0 1 0 4 16.1L2 22z", 22)}<span${reg("Enviar a mis papás o abuelos")}>Enviar a mis papás o abuelos</span></a>
<div class="st-prev" data-no-resto><small${reg("Así llega el mensaje por WhatsApp:")}>Así llega el mensaje por WhatsApp:</small><span aria-live="polite">${stEsc(stMsg(ST_FAM[0]))}</span></div><button class="st-cop" type="button"${reg("Copiar el enlace")}>Copiar el enlace</button></div>`;
  const com = `<div class="st-com" data-voz="no" data-no-resto hidden><h3 class="st-ft"${reg("Sé-tantos en tu comuna")}>Sé-tantos en tu comuna</h3><p${reg("Elige tu comuna y te mostramos lo que informa hoy tu municipalidad.")}>Elige tu comuna y te mostramos lo que informa hoy tu municipalidad.</p>
<label class="st-ft" for="stCom" style="font-size:16px;display:block;margin:0 0 6px"${reg("Tu comuna")}>Tu comuna</label><select id="stCom" class="st-sel"><option value=""${reg("Elige tu comuna")}>Elige tu comuna</option></select><div id="stComR" aria-live="polite"></div></div>`;
  const barra = `<div class="st-barra" data-voz="no"><button class="st-btn" type="button" data-st="letra" aria-pressed="false">${ST_SVG("M4 19 9.5 5h1L16 19M6.3 14h7.4M17 10h5M19.5 7.5v5", 20)}<span class="st-lg"${reg("Letra más grande")}>Letra más grande</span><span class="st-ct"${reg("Letra grande")}>Letra grande</span></button><button class="st-btn" type="button" data-st="oir">${ST_SVG("M11 5 6 9H3v6h3l5 4zM15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13", 20)}<span class="st-lg"${reg("Escuchar esta sección")}>Escuchar esta sección</span><span class="st-ct"${reg("Escuchar")}>Escuchar</span></button><button class="st-btn" type="button" data-st="comp">${ST_SVG("M18 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM6 9a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM18 16a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM8.6 13.5l6.8 4M15.4 6.5l-6.8 4", 20)}<span class="st-lg"${reg("Compartir con mi familia")}>Compartir con mi familia</span><span class="st-ct"${reg("Compartir")}>Compartir</span></button></div>`;
  return `${ST_CSS}<section class="sec" id="setantos" data-no-tr><h2>${n ? n + ". " : ""}¡Sé-tantos! Felices y Plenos</h2><div class="st-cuerpo">
<p class="st-lema"${reg(ST_LEMA)}>${ST_LEMA}</p>
${barra}${esen}${fam}${fonos}${chips}<div class="st-g">${F.map((t, k) => stFicha(t, k, R)).join("")}</div>${F.length > ST_POR ? `<div class="st-masw" data-voz="no"><button class="st-btn st-vermas" type="button"${reg("Ver (+)")}>Ver (+)</button></div>` : ""}${com}
<p class="st-nota" data-voz="no"${reg(ST_NOTA)}>${ST_NOTA}</p></div><script type="application/json" class="st-trj">${JSON.stringify(R.K).replace(/</g, "\\u003c")}</script>${ST_JS}</section>`;
}
