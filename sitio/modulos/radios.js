// 29-11-2026 · Piloto «Radios de noticias» (Germán: «avanza con los pasos 1 y 2» y «al seleccionar alguna de ellas pueda elegir el
// usuario, mediante un selector, seguir escuchando con la Red de Internet o por "señal de antena"... cuando se cortan o caen las
// comunicaciones por un terremoto, incendio, huracán»).
// Lo que se puede y lo que no, verificado el 29-11-2026:
// · Ninguna página web puede encender la radio FM del teléfono. La única API web que lo hizo (WebFM, navigator.mozFMRadio) fue de
//   Firefox OS, sistema abandonado; los iPhone no traen radio FM. Por eso «Por antena» entrega el DIAL de cada radio en la ciudad del
//   lector, para sintonizarlo en una radio a pilas o la del auto (Senapred recomienda una radio a pilas en el kit de emergencia).
// · 29-11-2026 (Germán: «al seleccionar una Radio al usuario lo derivas a esa página Web y ahí perdemos audiencia... abras una ventana
//   emergente transparente como Reproductor de música... nuestros usuarios jamás salen de nuestro sitio Web»): el reproductor flotante de
//   abajo toca la SEÑAL OFICIAL que cada radio publica en su propio servidor (no se graba, no se copia, no se le pone publicidad encima y
//   siempre se ve el nombre de la radio). Riesgo dicho a Germán: ley 17.336, art. 69 (retransmisión); si una radio lo pide, se quita.
// · La página /radios queda guardada en el aparato (service worker, caché «cofrade-radios»): con la app instalada se abre sin internet.
// Fuentes de cada dato: la página oficial de cada radio, leída el 29-11-2026 (columna «fuente»). Lo que no se pudo verificar en una
// fuente oficial no entra (Bío Bío tiene más señales, pero su sitio publica estas 8; Carabineros no tiene reproductor web oficial).
// Excepciones declaradas en la página: el dial de ADN (Wikipedia) y de Carabineros (The Clinic), porque sus sitios no lo publican.
const RADIOS_REVISADO = "2026-11-29";
const RADIOS = [
  // stream: la señal oficial que usa el reproductor de cada radio en su sitio (probada sonando el 29-11-2026 desde un navegador).
  { id: "cooperativa", nombre: "Radio Cooperativa", vivo: "https://www.cooperativa.cl/radioenvivo/", stream: "https://redirector.dps.live/cooperativafm/aac/icecast.audio",
    fuente: "https://www.cooperativa.cl/noticias/corporativo/red-nacional/2018-03-16/231121.html",
    dial: { "Arica": "103.1 FM", "Iquique": "104.3 FM", "Calama": "102.5 FM", "Antofagasta": "91.1 FM", "Copiapó": "93.3 FM", "La Serena": "106.7 FM", "Coquimbo": "106.7 FM",
      "Ovalle": "94.9 FM", "Pichidangui": "104.3 FM", "Los Molles": "104.3 FM", "San Felipe": "93.3 FM", "Los Andes": "93.3 FM", "Valparaíso": "88.1 FM · 730 AM",
      "Viña del Mar": "88.1 FM · 730 AM", "Casablanca": "99.3 FM", "San Antonio": "93.3 FM", "Santiago": "93.3 FM", "Rancagua": "90.5 FM", "Curicó": "101.1 FM",
      "Talca": "94.9 FM", "Constitución": "91.1 FM", "Chillán": "98.1 FM", "Concepción": "680 AM", "Temuco": "103.1 FM · 640 AM", "Valdivia": "90.9 FM",
      "Osorno": "102.9 FM", "Puerto Montt": "105.3 FM", "Ancud": "97.3 FM · 99.9 FM", "Castro": "770 AM", "Puerto Aysén": "96.9 FM", "Coyhaique": "105.5 FM", "Punta Arenas": "104.3 FM" } },
  { id: "biobio", nombre: "Radio Bío Bío", vivo: "https://vivo.biobiochile.cl/player/?radio=santiago", stream: "https://redirector.dps.live/biobiosantiago/aac/icecast.audio",
    // Bío Bío transmite una señal distinta en cada ciudad: las 8 probadas sonando el 29-11-2026.
    streamCiudad: Object.fromEntries([["Santiago", "santiago"], ["Valparaíso", "valparaiso"], ["Concepción", "concepcion"], ["Los Ángeles", "losangeles"], ["Temuco", "temuco"], ["Valdivia", "valdivia"],
      ["Osorno", "osorno"], ["Puerto Montt", "puertomontt"]].map(([c, m]) => [c, `https://redirector.dps.live/biobio${m}/aac/icecast.audio`])),
    fuente: "https://www.biobiochile.cl/",
    dial: { "Valparaíso": "94.5 FM", "Santiago": "99.7 FM", "Concepción": "98.1 FM", "Los Ángeles": "96.7 FM", "Temuco": "88.1 FM", "Valdivia": "88.9 FM", "Osorno": "106.5 FM", "Puerto Montt": "94.9 FM" } },
  { id: "agricultura", nombre: "Radio Agricultura", vivo: "https://www.radioagricultura.cl/en-vivo-3/", stream: "https://redirector.dps.live/agricultura/aac/icecast.audio",
    fuente: "https://www.radioagricultura.cl/page/frecuencias/",
    dial: { "Copiapó": "101.3 FM", "La Serena": "100.3 FM", "San Felipe": "102.3 FM", "Los Andes": "102.3 FM", "Valparaíso": "92.5 FM", "Santiago": "92.1 FM", "San Fernando": "99.1 FM",
      "Talca": "94.5 FM", "Concepción": "88.1 FM", "Los Ángeles": "100.5 FM", "Temuco": "103.9 FM", "Osorno": "91.1 FM", "Puerto Montt": "96.9 FM", "Coyhaique": "104.1 FM", "Punta Arenas": "98.7 FM" } },
  { id: "adn", nombre: "ADN Radio", vivo: "https://www.adnradio.cl/", stream: "https://playerservices.streamtheworld.com/api/livestream-redirect/ADN.mp3", fuente: "https://en.wikipedia.org/wiki/ADN_Radio", dial: { "Santiago": "91.7 FM" } },
  { id: "carabineros", nombre: "Radio Carabineros de Chile", vivo: "", fuente: "https://www.theclinic.cl/2022/11/08/exito-carabineros-de-chile-radio/", dial: { "Santiago": "98.1 FM" } },
];
// 29-11-2026 (Germán: «sumar radios de otros países, pero sólo radios de noticias... un botón para seleccionar el país»).
// Solo entra una radio si su señal (a) sonó en una prueba real desde un navegador el 29-11-2026 y (b) sale del servidor de la propia
// radio o del proveedor que la radio contrata (Triton/StreamTheWorld, Radio France, BBC, Deutschlandfunk, RTVE, Global, NPR, o el
// reproductor oficial de su sitio: Monte Carlo, Exitosa y ABC Cardinal se leyeron ahí). Quedaron fuera las que no sonaron (RPP,
// Radio Pichincha, Radio Fides) o cuya señal no se pudo confirmar en la página de la radio (Sarandí 690, Radio Nacional Argentina).
// «t» es lo que muestra el reproductor: el dial solo cuando viene en el nombre oficial de la radio; si no, la ciudad.
const TW = "https://playerservices.streamtheworld.com/api/livestream-redirect/";
// [id, nombre, señal, lo que muestra (dial · ciudad), estado o provincia para agrupar en la lista]
// 30-11-2026: Canadá y más radios por estado o provincia (Germán: «en especial aquellos países más grandes que son Federados»).
// 01-12-2026 (regla 127, Germán: «Verifica si de los países que ya tenemos incluidos en las Radios encuentras más Diales de radios para
// incorporar en cada país (y en especial todos aquellos países que son de gran tamaño, para cubrir la totalidad del territorio)»): 55 radios
// más, buscadas en el directorio público Radio Browser y elegidas a mano (solo noticias o conversación), con señal oficial (proveedor que
// la radio contrata o dirección que aparece en su sitio) y probadas sonando dos veces en Google Chrome desde GitHub
// (herramientas/radios_buscar.mjs). Colombia, México y España pasan a agruparse por región. Sin señal oficial que suene quedaron:
// Argentina fuera de Buenos Aires, Córdoba, Mendoza y Rosario; Perú fuera de Lima; Monterrey; Reino Unido (BBC Radio 4 y 5 Live solo HLS).
// Mismas dos condiciones de entrada; las de hosting genérico (Continental, Tupi, Guaíba, Cidade AM 860) se confirmaron en el
// reproductor de su propio sitio. Sin señal oficial verificable quedaron: Salta, Tucumán, Belo Horizonte (Itatiaia), Salvador,
// Recife, Manaos, Belém, Brasilia, Florianópolis y Santos; Radio-Canada solo publica HLS (no suena en todos los navegadores).
const RADIOS_MUNDO = [
  ["Argentina", "Argentina", [
    ["mitre", "Radio Mitre", TW + "AM790_56AAC_SC", "AM 790 · Buenos Aires", "Buenos Aires"],
    ["lared", "La Red", TW + "LA_RED_AM910AAC.aac", "AM 910 · Buenos Aires", "Buenos Aires"],
    ["rivadavia", "Radio Rivadavia", TW + "RIVADAVIAAAC.aac", "AM 630 · Buenos Aires", "Buenos Aires"],
    ["continental", "Radio Continental", "https://frontend.radiohdvivo.com/continental/live", "AM 590 · Buenos Aires", "Buenos Aires"],
    ["splendid", "Radio Splendid", TW + "AM990.mp3", "AM 990 · Buenos Aires", "Buenos Aires"],
    ["cadenatres", "Cadena 3", TW + "RADIO3_SC", "Córdoba", "Córdoba"],
    ["mitrecordoba", "Radio Mitre Córdoba", TW + "AM810_56AAC.aac", "AM 810 · Córdoba", "Córdoba"],
    ["nihuil", "Radio Nihuil", TW + "NIHUIL_AM680AAC.aac", "AM 680 · Mendoza", "Mendoza"],
    ["lteight", "LT8 Rosario", "https://stream.lt8.com.ar:8443/lt8radio.mp3", "AM 830 · Rosario", "Santa Fe"]]],
  ["Brasil", "Brazil", [
    ["cbn", "CBN", TW + "CBN_SPAAC_SC", "São Paulo", "São Paulo"],
    ["bandnews", "BandNews FM", TW + "BANDNEWSFM_SPAAC.aac", "São Paulo", "São Paulo"],
    ["bandeirantes", "Rádio Bandeirantes", TW + "RadioBandeirantesAAC.aac", "São Paulo", "São Paulo"],
    ["cbnrio", "CBN Rio", TW + "CBN_RJ_ADP.aac", "92.5 FM · Río de Janeiro", "Río de Janeiro"],
    ["tupi", "Super Rádio Tupi", "https://8923.brasilstream.com.br/stream", "96.5 FM · Río de Janeiro", "Río de Janeiro"],
    ["bandnewsrio", "BandNews FM Rio", TW + "BANDNEWSFM_RJAAC.aac", "90.3 FM · Río de Janeiro", "Río de Janeiro"],
    ["guaiba", "Rádio Guaíba", "https://radio.saopaulo01.com.br:10827/stream", "101.3 FM · Porto Alegre", "Rio Grande do Sul"],
    ["cidadeam", "Cidade AM 860", "https://streaming.livespanel.com:8860/stream", "AM 860 · Fortaleza", "Ceará"],
    ["cbnbh", "CBN Belo Horizonte", TW + "CBN_BHAAC.aac", "Belo Horizonte", "Minas Gerais"],
    ["bandnewsbh", "BandNews FM Belo Horizonte", TW + "BANDNEWSFM_BHAAC.aac", "Belo Horizonte", "Minas Gerais"],
    ["sociedadenews", "Sociedade News FM", "https://virtues.live:8288/stream", "102.1 FM · Feira de Santana", "Bahía"]]],
  ["Colombia", "Colombia", [
    ["caracol", "Caracol Radio", TW + "CARACOL_RADIOAAC.aac", "Bogotá", "Bogotá"],
    ["blu", "Blu Radio", TW + "BLURADIO_ADP.aac", "Bogotá", "Bogotá"],
    ["wradioco", "W Radio Colombia", TW + "WRADIO_SC", "Bogotá", "Bogotá"],
    ["lafm", "La FM", "https://us-b4-p-e-zs14-audio.cdn.mdstrm.com/live-audio-aw/632c9b23d1dcd7027f32f7fe?aid=6271a4d5d206c3172f3c9a9c&pid=SmiycrrWwdfIYAxcNZPGtPKhv5u3kVDd&sid=YNQND3sX4meZF9psePk2hSqcs0uupLuR&uid=UyxyfwQaDYrwuIqFRV2IsWwK7y49YcCc&es=us-b4-p-e-zs14-audio.cdn.mdstrm.com&ote=1795827693563&ot=0ZiD7tJSAY9twtbOTzJNnw&proto=https&pz=us&cP=94000&awCollectionId=6271a4d5d206c3172f3c9a9c&liveId=632c9b23d1dcd7027f32f7fe&listenerId=UyxyfwQaDYrwuIqFRV2IsWwK7y49YcCc", "94.9 FM · Bogotá", "Bogotá"],
    ["blumedellin", "Blu Radio Medellín", TW + "BLU_MEDELLIN_ADP.aac", "97.9 FM · Medellín", "Antioquia"],
    ["lafmmedellin", "La FM Medellín", "https://co-e1-p-e-aa1-audio.cdn.mdstrm.com/live-audio-aw/632c9d81bc02c60329991f25", "Medellín", "Antioquia"],
    ["blucali", "Blu Radio Cali", TW + "BLU_CALI_ADP_SC", "91.5 FM · Cali", "Valle del Cauca"],
    ["blubaq", "Blu Radio Barranquilla", TW + "BLU_BARRANQUILLA_ADP.aac", "Barranquilla", "Atlántico"],
    ["lafmbaq", "La FM Barranquilla", "https://cl-a3-p-e-av11-audio.cdn.mdstrm.com/live-audio-aw/632cbdb5202d6801a31785b0", "Barranquilla", "Atlántico"]]],
  ["México", "Mexico", [
    ["wradio", "W Radio", TW + "W_RADIOAAC_SC", "Ciudad de México", "Ciudad de México"],
    ["noticiasmx", "88.9 Noticias", TW + "XHMFMAAC.aac", "88.9 FM · Ciudad de México", "Ciudad de México"],
    ["mvsnoticias", "MVS Noticias", TW + "XHMVSFMAAC.aac", "102.5 FM · Ciudad de México", "Ciudad de México"],
    ["formula", "Radio Fórmula", "https://us-b4-p-e-qg12-audio.cdn.mdstrm.com/live-audio-aw/6102ce7ef33d0b0830ec3adc", "103.3 FM · Ciudad de México", "Ciudad de México"],
    ["wradiogdl", "W Radio Guadalajara", TW + "WRADIO_GDLAAC.aac", "101.5 FM · Guadalajara", "Jalisco"],
    ["heraldogdl", "El Heraldo Radio", "https://stream.radiojar.com/21h1m4cch8nwv", "100.3 FM · Guadalajara", "Jalisco"],
    ["mvsmexicali", "MVS Noticias Mexicali", TW + "XEMXAAC.aac", "1120 AM · Mexicali", "Baja California"],
    ["wqueretaro", "W Radio Querétaro", "https://radio.globalmedia.mx/qroam", "1310 AM · Querétaro", "Querétaro"],
    ["xeva", "XEVA", "https://sg.centrocibernetico.com/xevavillahermosa", "91.7 FM · Villahermosa", "Tabasco"]]],
  ["Paraguay", "Paraguay", [
    ["cardinal", "ABC Cardinal", "https://ny1.radio.primcast.com/8342/stream", "730 AM · Asunción"],
    ["radiomil", "Radio 1000", "https://1000noticias.live:8000/radio.mp3", "1000 AM · Asunción"]]],
  ["Perú", "Peru", [["rpp", "RPP Noticias", "https://mdstrm.com/audio/5fab3416b5f9ef165cfab6e9/icecast.audio", "Lima"], ["exitosa", "Radio Exitosa", "https://neptuno-2-audio.mediaserver.digital/79525baf-b0f5-4013-a8bd-3c5c293c6561", "Lima"]]],
  ["Uruguay", "Uruguay", [
    ["montecarlo", "Radio Monte Carlo", "https://streamingcasazorrilla.innovanexo.com:8000/montecarlo.mp3", "Montevideo"],
    ["coloniaam", "Radio Colonia", TW + "COLONIA_ADP.aac", "550 AM · Colonia del Sacramento"]]],
  ["España", "Spain", [
    ["ser", "Cadena SER", TW + "CADENASER_SC", "Madrid", "Cadenas nacionales"],
    ["rnecinco", "RNE Radio 5", "https://dispatcher.rndfnk.com/crtve/rne5/main/mp3/high", "Todo noticias · Madrid", "Cadenas nacionales"],
    ["exterior", "Radio Exterior de España", "https://dispatcher.rndfnk.com/crtve/rneree/main/mp3/high", "Madrid", "Cadenas nacionales"],
    ["esradio", "esRadio", "https://libertaddigital-radio-live1.flumotion.com/libertaddigital/ld-live1-low.mp3", "Madrid", "Cadenas nacionales"],
    ["serbarcelona", "Cadena SER Ràdio Barcelona", TW + "SER_BARCELONA.mp3", "Barcelona", "Cataluña"],
    ["sersevilla", "Cadena SER Sevilla", TW + "SER_SEVILLA.mp3", "Sevilla", "Andalucía"],
    ["rnealmeria", "RNE Almería", "https://dispatcher.rndfnk.com/crtve/rne1/alm/mp3/high", "Almería", "Andalucía"],
    ["sercoruna", "Cadena SER Coruña", TW + "SER_ASO_CORUNA.mp3", "A Coruña", "Galicia"],
    ["rnegalicia", "RNE Galicia", "https://dispatcher.rndfnk.com/crtve/rne1/gal/mp3/high", "Santiago de Compostela", "Galicia"],
    ["serzaragoza", "SER Radio Zaragoza", TW + "SER_ZARAGOZA.mp3", "Zaragoza", "Aragón"],
    ["serpamplona", "SER Radio Pamplona", TW + "SER_PAMPLONA.mp3", "Pamplona", "Navarra"],
    ["sersantander", "Cadena SER Santander", TW + "SER_SANTANDER.mp3", "Santander", "Cantabria"],
    ["serzamora", "Cadena SER Radio Zamora", TW + "SER_ASO_ZAMORA.mp3", "Zamora", "Castilla y León"],
    ["rnelaspalmas", "RNE Radio 5 Las Palmas", "https://d121.rndfnk.com/star/crtve/rne5/lpa/mp3/128/stream.mp3?cid=01GEP4X9Y3EYSQDV2G2MRTWGGZ&sid=2KXdzbu8f6MPAaCmdrAfA7scSHY&token=wiTLRflaxoLHseM8UraPggqszRT9NNr2mUoTnKi8TdU&tvf=6Up4UpPDOxdkMTIxLnJuZGZuay5jb20", "Las Palmas de Gran Canaria", "Canarias"],
    ["rnecartagena", "RNE Radio 5 Cartagena", "https://d121.rndfnk.com/star/crtve/rne5/crt/mp3/128/stream.mp3?cid=01GEPY85J4FZ50K0956C6QZ4TT&sid=2ar1h9FifG7sqNVZxCzJSo1f7fk&token=TVD8UCJOI3n7sREjfbHHyvVozfE9KGpEyZVnRwsqUsU&tvf=k-AvSYCsqRdkMTIxLnJuZGZuay5jb20", "Cartagena", "Región de Murcia"]]],
  ["Estados Unidos", "United States", [
    ["npr", "NPR", "https://npr-ice.streamguys1.com/live.mp3", "Washington D. C.", "Cadenas nacionales"],
    ["foxnews", "Fox News Radio", "https://live.amperwave.net/direct/foxnewsradio-foxnewsradioaac-imc", "Nueva York", "Cadenas nacionales"],
    ["nbcnews", "NBC News Radio", "https://stream.revma.ihrhls.com/zc6043", "Nueva York", "Cadenas nacionales"],
    ["bloomberg", "Bloomberg Radio", TW + "WBBRAMAAC_SC", "Nueva York", "Cadenas nacionales"],
    ["wnyc", "WNYC", "https://fm939.wnyc.org/wnycfm-tunein.aac", "93.9 FM · Nueva York", "Nueva York"],
    ["wabc", "WABC", TW + "WABCAM.mp3", "770 AM · Nueva York", "Nueva York"],
    ["wtop", "WTOP News", TW + "WTOPFM.mp3", "103.5 FM · Washington D. C.", "Washington D. C."],
    ["wamu", "WAMU", "https://wamu.cdnstream1.com/wamu.mp3", "Washington D. C.", "Washington D. C."],
    ["wbur", "WBUR", "https://fm909.wbur.org/wbur_www", "90.9 FM · Boston", "Massachusetts"],
    ["gbh", "GBH News", "https://wgbh-live.streamguys1.com/wgbh.mp3", "89.7 FM · Boston", "Massachusetts"],
    ["wrko", "WRKO", "https://stream.revma.ihrhls.com/zc7750", "680 AM · Boston", "Massachusetts"],
    ["publicsradio", "The Public's Radio", "https://amber.streamguys1.com:5595/riprdeskweb", "Providence y Newport", "Rhode Island"],
    ["kqed", "KQED", "https://streams.kqed.org/kqedradio", "88.5 FM · San Francisco", "California"],
    ["kcrw", "KCRW News 24", "https://streams.kcrw.com/news24_mp3", "Los Ángeles", "California"],
    ["laist", "LAist (KPCC)", "https://laist.streamguys1.com/kpcc-mp3", "Los Ángeles", "California"],
    ["kogo", "KOGO", "https://ample.revma.ihrhls.com/zc257", "600 AM · San Diego", "California"],
    ["kuow", "KUOW", TW + "KUOWFM_HIGH_MP3.mp3", "Seattle", "Washington (estado)"],
    ["knkx", "KNKX", "https://knkx-live-a.edge.audiocdn.com/6284_128k", "Seattle y Tacoma", "Washington (estado)"],
    ["kera", "KERA", "https://kera.streamguys1.com/keralive", "Dallas", "Texas"],
    ["wbap", "WBAP", TW + "WBAPAMAAC.aac", "Dallas y Fort Worth", "Texas"],
    ["wlrn", "WLRN", "https://wlrn.streamguys1.com/wlrn-news-web-icy", "91.3 FM · Miami", "Florida"],
    ["radiomarti", "Radio Martí", "https://ocb01.akacast.akamaistream.net/7/365/437903/v1/ibb.akacast.akamaistream.net/ocb01", "En español · Miami", "Florida"],
    ["wmfe", "WMFE", "https://wmfe-iad.streamguys1.com/wmfe.mp3", "90.7 FM · Orlando", "Florida"],
    ["wusf", "WUSF", "https://streaming.wusf.fm/wusf", "Tampa", "Florida"],
    ["wsb", "WSB", "https://ad-oom-cmg.streamguys1.com/atl750/atl750-sgplayer-aac", "750 AM · Atlanta", "Georgia"],
    ["wbez", "WBEZ", "https://stream.wbez.org/wbez64-web.aac", "91.5 FM · Chicago", "Illinois"],
    ["wdet", "WDET", "https://wdet.cdnstream1.com/4550_256.aac", "101.9 FM · Detroit", "Michigan"],
    ["mprnews", "MPR News", "https://nis.stream.publicradio.org/nis.mp3", "Minneapolis y Saint Paul", "Minnesota"],
    ["cprnews", "CPR News", "https://stream1.cprnetwork.org/cpr1_lo", "Denver", "Colorado"],
    ["knpr", "KNPR", TW + "KNPRFM_SC", "88.9 FM · Las Vegas", "Nevada"],
    ["wosu", "WOSU News", "https://wosu.streamguys1.com/NPR_128", "89.7 FM · Columbus", "Ohio"],
    ["kpub", "KPUB · KNAU Arizona", "https://knau.streamguys1.com/kpub-mp3", "Flagstaff", "Arizona"],
    ["wpln", "WPLN", "https://wpln.streamguys1.com/wplnfm.mp3", "90.3 FM · Nashville", "Tennessee"],
    ["apr", "Alabama Public Radio", "https://18073.live.streamtheworld.com/WUAL_HD1.mp3", "Tuscaloosa", "Alabama"],
    ["mpb", "Mississippi Public Broadcasting", "https://26443.live.streamtheworld.com/WMPNFM_128.mp3", "Jackson", "Mississippi"],
    ["kgou", "KGOU", TW + "KGOUFM_64.mp3", "Norman y Oklahoma City", "Oklahoma"],
    ["ksfr", "KSFR Santa Fe Public Radio", "https://15233.live.streamtheworld.com/KSFRFM_ICE_SC", "101.1 FM · Santa Fe", "Nuevo México"]]],
  ["Canadá", "Canada", [
    ["cbctoronto", "CBC Radio One", TW + "CBLAFM_CBC_SC", "Toronto", "Ontario"],
    ["globaltoronto", "640 Toronto", "https://corus.leanstream.co/CFIQAM-MP3", "640 AM · Toronto", "Ontario"],
    ["cbcottawa", "CBC Radio One", TW + "CBOFM_CBC_SC", "Ottawa", "Ontario"],
    ["cbcthunderbay", "CBC Radio One", TW + "CBQTFM_CBC_SC", "Thunder Bay", "Ontario"],
    ["cbcmontreal", "CBC Radio One", TW + "CBMEFM_CBC_SC", "Montreal", "Quebec"],
    ["cjad", "CJAD", TW + "CJADAM_SC", "800 AM · Montreal", "Quebec"],
    ["cogeco", "98.5 Montréal", TW + "CHMPFMAAC.aac", "98.5 FM · En francés · Montreal", "Quebec"],
    ["cbcquebec", "CBC Radio One", TW + "CBVEFM_CBC_SC", "Ciudad de Quebec", "Quebec"],
    ["cbcvancouver", "CBC Radio One", TW + "CBU2FM_CBC_SC", "Vancouver", "British Columbia"],
    ["cknw", "CKNW", "https://corus.leanstream.co/CKNWAM-MP3", "730 AM · Vancouver", "British Columbia"],
    ["cbcvictoria", "CBC Radio One", TW + "CBCVFM_CBC_SC", "Victoria", "British Columbia"],
    ["cbccalgary", "CBC Radio One", TW + "CBR1FM_CBC_SC", "Calgary", "Alberta"],
    ["chqr", "770 CHQR", "https://live.leanstream.co/CHQRAM-MP3", "770 AM · Calgary", "Alberta"],
    ["cbcedmonton", "CBC Radio One", TW + "CBXAM_CBC_SC", "Edmonton", "Alberta"],
    ["ched", "630 CHED", "https://corus.leanstream.co/CHEDAM-MP3", "630 AM · Edmonton", "Alberta"],
    ["cbcwinnipeg", "CBC Radio One", TW + "CBWAM_CBC_SC", "Winnipeg", "Manitoba"],
    ["cbchalifax", "CBC Radio One", TW + "CBHA_CBC_SC", "Halifax", "Nueva Escocia"],
    ["cbcsydney", "CBC Radio One", TW + "CBIS_CBC_SC", "Sydney", "Nueva Escocia"],
    ["cbcregina", "CBC Radio One", TW + "CBKRFM_CBC_SC", "Regina", "Saskatchewan"],
    ["cbcsaskatoon", "CBC Radio One", TW + "CBK1FM_CBC_SC", "Saskatoon", "Saskatchewan"],
    ["cbcfredericton", "CBC Radio One", TW + "CBZFFM_CBC_SC", "Fredericton", "Nuevo Brunswick"],
    ["cbcmoncton", "CBC Radio One", TW + "CBAMFM_CBC_SC", "Moncton", "Nuevo Brunswick"],
    ["cbcpei", "CBC Radio One", TW + "CBCTFM_CBC_SC", "Charlottetown", "Isla del Príncipe Eduardo"],
    ["cbcstjohns", "CBC Radio One", TW + "CBN1_CBC_SC", "St. John's", "Terranova y Labrador"],
    ["cbcyellowknife", "CBC North", TW + "CFYKFM_CBC_SC", "Yellowknife", "Territorios del Noroeste"],
    ["cbciqaluit", "CBC North", TW + "CFFBAM_CBC_SC", "Iqaluit", "Nunavut"]]],
  ["Reino Unido", "United Kingdom", [["bbcws", "BBC World Service", "https://stream.live.vc.bbcmedia.co.uk/bbc_world_service", "Londres"], ["lbc", "LBC News", "https://media-ssl.musicradio.com/LBCNewsUK", "Londres"], ["timesradio", "Times Radio", "https://timesradio.wireless.radio/stream", "Londres"]]],
  ["Francia", "France", [["franceinfo", "franceinfo", "https://icecast.radiofrance.fr/franceinfo-midfi.mp3", "París"], ["rfi", "RFI en español", "https://rfienespagnol64k.ice.infomaniak.ch/rfienespagnol-64.mp3", "París"], ["rfimonde", "RFI Monde", "https://rfimonde64k.ice.infomaniak.ch/rfimonde-64.mp3", "En francés · París"], ["franceinter", "France Inter", "https://icecast.radiofrance.fr/franceinter-midfi.mp3", "París"], ["icialsace", "ici Alsace", "https://icecast.radiofrance.fr/fbalsace-midfi.mp3", "Estrasburgo"]]],
  ["Alemania", "Germany", [["dlf", "Deutschlandfunk", "https://st01.sslstream.dlf.de/dlf/01/128/mp3/stream.mp3", "Colonia"], ["brnoticias", "BR24", "https://dispatcher.rndfnk.com/br/br24/live/mp3/mid", "Múnich"], ["ndrinfo", "NDR Info", "https://icecast.ndr.de/ndr/ndrinfo/hamburg/mp3/128/stream.mp3", "Hamburgo"], ["mdraktuell", "MDR Aktuell", "https://mdr-284340-0.sslcast.mdr.de/mdr/284340/0/mp3/high/stream.mp3", "Leipzig"], ["inforadio", "rbb24 Inforadio", "https://f121.rndfnk.com/ard/rbb/inforadio/live/mp3/128/stream.mp3?cid=01FC1WYDPN76K6HSCD8QCR9D3S&sid=2QcLzffN32wHfW1lVCzlxHze7qi&token=pGWtFx8DdsdTygJQfppoygwrmQAJ9neXn-Oapylzh_E&tvf=RIPifb2zZBdmMTIxLnJuZGZuay5jb20", "Berlín"], ["hrinfo", "hr-iNFO", "https://dispatcher.rndfnk.com/hr/hrinfo/live/mp3/high", "Fráncfort"]]],
];
// Revisión semanal automática (tarea programada «Cofrade News · revisión semanal de radios»): si una señal oficial deja de sonar y
// no aparece un reemplazo oficial verificable, se anota aquí y el reproductor la oculta; si vuelve a sonar, se borra la línea.
// Formato: id: "AAAA-MM-DD · motivo". La usa reproductorRadio(); la lista completa de señales la entrega herramientas/radios_lista.mjs.
const RADIOS_BAJA = {
};
// De norte a sur, para el selector de ciudad.
const RADIOS_CIUDADES = ["Arica", "Iquique", "Calama", "Antofagasta", "Copiapó", "La Serena", "Coquimbo", "Ovalle", "Pichidangui", "Los Molles", "San Felipe", "Los Andes",
  "Valparaíso", "Viña del Mar", "Casablanca", "San Antonio", "Santiago", "Rancagua", "San Fernando", "Curicó", "Talca", "Constitución", "Chillán", "Concepción",
  "Los Ángeles", "Temuco", "Valdivia", "Osorno", "Puerto Montt", "Ancud", "Castro", "Puerto Aysén", "Coyhaique", "Punta Arenas"];
const RB = (es, en) => `<span class="cn-es" lang="es">${es}</span><span class="cn-en" lang="en">${en}</span>`;

function radiosPagina() {
  const datos = JSON.stringify({ r: RADIOS.map(({ id, nombre, stream, dial }) => ({ id, nombre, s: stream && !RADIOS_BAJA[id] ? 1 : 0, dial })), c: RADIOS_CIUDADES }).replace(/</g, "\\u003c");
  const fuentes = RADIOS.map((r) => `<a href="${esc(r.fuente)}" rel="noopener" target="_blank">${esc(r.nombre)}</a>`).join(" · ");
  const cuerpo = `<style>${RADIOS_CSS}</style><section class="rad" data-no-tr translate="no" style="border:0">
<div class="rad-top"><a class="rad-volver" id="radVolver" href="/edicion" aria-label="Volver al boletín" title="Volver al boletín"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M19 12H5.5M11.5 18.5 5 12l6.5-6.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></a><span class="rad-volver-t">${RB("Volver al boletín", "Back to the newsletter")}</span></div>
<span class="kicker">${RB("Radios de noticias · en vivo", "News radio · live")}</span>
<h1>${RB("Escucha las noticias por radio", "Listen to the news on the radio")}</h1>
<p class="lede">${RB("Las radios informativas de Chile, por internet o por su dial. Si se cae internet en un terremoto o un incendio, o si estás en la montaña, el desierto o navegando, cambia a «Por antena»: te mostramos la frecuencia de cada radio en tu ciudad.",
    "Chile's news radio stations, online or on the dial. If the internet goes down in an earthquake or a fire, or you are in the mountains, the desert or at sea, switch to «On the dial»: we show each station's frequency in your city.")}</p>
<div class="rad-ctl"><div class="rad-modo" role="radiogroup" aria-label="Cómo escuchar">
<button type="button" role="radio" aria-checked="true" data-modo="internet">${RB("Por internet", "Online")}</button>
<button type="button" role="radio" aria-checked="false" data-modo="antena">${RB("Por antena (sin internet)", "On the dial (no internet)")}</button></div>
<label class="rad-ciu">${RB("Tu ciudad", "Your city")} <select id="radCiudad">${RADIOS_CIUDADES.map((c) => `<option${c === "Santiago" ? " selected" : ""}>${esc(c)}</option>`).join("")}</select></label></div>
<div class="rad-aviso" id="radAviso" hidden><b>${RB("Sin conexión a internet.", "No internet connection.")}</b> ${RB("Te mostramos el dial de cada radio para que la sintonices.", "Here is each station's dial so you can tune in.")}</div>
<div class="rad-lista" id="radLista" aria-live="polite"></div>
<div class="rad-antena" id="radAntena" hidden><h2>${RB("Cómo escuchar sin internet", "How to listen without internet")}</h2><ul>
<li>${RB("En una <b>radio a pilas</b> o en la <b>radio del auto</b>. Senapred recomienda tener una radio a pilas en el kit de emergencia.", "On a <b>battery radio</b> or your <b>car radio</b>. Chile's emergency agency (Senapred) recommends a battery radio in every emergency kit.")}</li>
<li>${RB("Algunos teléfonos Android traen radio FM: abre su app de radio y conecta audífonos con cable, que hacen de antena. Los iPhone no tienen radio FM.", "Some Android phones include an FM radio: open its radio app and plug in wired headphones, which act as the antenna. iPhones have no FM radio.")}</li>
<li>${RB("Ninguna página web puede encender la radio FM de un teléfono; por eso te damos el número del dial.", "No website can switch on a phone's FM radio, which is why we give you the dial number.")}</li></ul></div>
<div class="rad-app" id="radApp"></div>
<p class="rad-fuente">${RB(`Frecuencias tomadas del sitio oficial de cada radio, revisadas el ${RADIOS_REVISADO.split("-").reverse().join("-")} (ADN y Carabineros no publican su dial en un sitio propio: se tomó de Wikipedia y de The Clinic). El reproductor toca la señal oficial que cada radio publica en su propio servidor, sin grabarla ni agregarle publicidad, y siempre muestra el nombre de la radio. Si una radio prefiere no aparecer, la quitamos. Fuentes:`,
    `Frequencies taken from each station's official website, checked on ${RADIOS_REVISADO.split("-").reverse().join("-")} (ADN and Carabineros do not publish their dial on a site of their own: taken from Wikipedia and The Clinic). The player plays the official stream each station publishes on its own server, with no recording and no added ads, and always shows the station's name. If a station prefers not to appear, we remove it. Sources:`)} ${fuentes}.</p>
<script type="application/json" id="radDatos">${datos}</script>
<script>${RADIOS_JS}</script></section>${reproductorRadio()}`;
  return marco({ titulo: "Radios de noticias en vivo · Cofrade News", descripcion: "Las radios informativas de Chile por internet o por su dial en cada ciudad, también sin conexión.", canonica: "/radios", cuerpo });
}
const RADIOS_JS = `(function(){var D;try{D=JSON.parse(document.getElementById('radDatos').textContent)}catch(e){return}
var L=document.getElementById('radLista'),S=document.getElementById('radCiudad'),A=document.getElementById('radAntena'),AV=document.getElementById('radAviso'),AP=document.getElementById('radApp');
var en=function(){return /^en/.test(document.documentElement.lang||'')};var modo='internet';
function ev(n){try{window.cnEv&&cnEv(n)}catch(e){}}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
try{var c0=localStorage.getItem('cn-radio-ciudad');if(c0&&D.c.indexOf(c0)>=0)S.value=c0}catch(e){}
function pintar(){var c=S.value,ant=modo==='antena',h='';
 D.r.forEach(function(r){var d=r.dial[c];
  h+='<article class="rad-c'+(ant&&!d?' rad-sin':'')+'"><h3>'+esc(r.nombre)+'</h3>';
  h+=d?'<p class="rad-dial'+(ant?' grande':'')+'"><small>'+(en()?'Dial in ':'Dial en ')+esc(c)+'</small><b>'+esc(d)+'</b></p>':'<p class="rad-dial"><small>'+(en()?'No antenna signal listed for ':'Sin señal de antena publicada para ')+esc(c)+'</small></p>';
  if(!ant){h+=r.s?'<button type="button" class="btn oro rad-oir" data-cn-radio="'+r.id+'"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/></svg>'+(en()?'Listen live':'Escuchar en vivo')+'</button>':'<p class="rad-nota">'+(en()?'No official online stream; tune in on the dial.':'Sin señal oficial por internet; sintonízala en el dial.')+'</p>'}
  h+='</article>'});
 L.innerHTML=h;A.hidden=!ant;
 [].forEach.call(document.querySelectorAll('.rad-modo button'),function(b){b.setAttribute('aria-checked',b.getAttribute('data-modo')===modo?'true':'false')});
 var inst=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone;
 AP.innerHTML=inst?'<p class="rad-ok">'+(en()?'✓ This page is saved in your Cofrade News app: it opens even without internet.':'✓ Esta página queda guardada en tu app Cofrade News: se abre aunque no haya internet.')+'</p>'
  :'<p class="rad-inst">'+(en()?'Install Cofrade News on your phone and this page will open even when the internet is down.':'Instala Cofrade News en tu teléfono y esta página se abrirá aunque se caiga internet.')+' <a href="/#instalar">'+(en()?'How to install →':'Cómo instalarla →')+'</a></p>'}
document.querySelector('.rad-modo').addEventListener('click',function(e){var b=e.target.closest('button[data-modo]');if(!b)return;modo=b.getAttribute('data-modo');ev(modo==='antena'?'radios_antena':'radios_internet');pintar()});
S.addEventListener('change',function(){try{localStorage.setItem('cn-radio-ciudad',S.value)}catch(e){}ev('radios_ciudad');pintar()});
function red(){var off=navigator.onLine===false;AV.hidden=!off;if(off&&modo!=='antena'){modo='antena';pintar()}}
addEventListener('online',red);addEventListener('offline',red);
try{new MutationObserver(pintar).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}
var V=document.getElementById('radVolver');if(V){var dv=false;try{dv=new URL(document.referrer).origin===location.origin}catch(e){}
 V.addEventListener('click',function(e){if(e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;if(dv&&history.length>1){e.preventDefault();history.back()}});
 var vt=function(){var t=en()?'Back to the newsletter':'Volver al boletín';V.setAttribute('aria-label',t);V.setAttribute('title',t)};vt();document.addEventListener('cofrade-idioma',vt);try{new MutationObserver(vt).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})}catch(e){}}
document.addEventListener('cofrade-idioma',pintar);ev('radios_pagina');pintar();red()})();`;
const RADIOS_CSS = `.rad .cn-en{display:none}html[lang^="en"] .rad .cn-en{display:inline}html[lang^="en"] .rad .cn-es{display:none}
.rad-top{display:flex;align-items:center;gap:12px;margin:0 0 18px}.rad-volver-t{font:600 14px var(--sans);color:var(--tinta2)}
a.rad-volver{flex:none;display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:50%;box-sizing:border-box;background:#0B1F3A;color:#fff;border:2px solid #D9AE52;text-decoration:none;box-shadow:0 10px 26px rgba(11,31,58,.30),0 2px 6px rgba(11,31,58,.20);transition:transform .18s cubic-bezier(.2,.8,.2,1),box-shadow .18s}
a.rad-volver svg{display:block;transition:transform .18s cubic-bezier(.2,.8,.2,1)}a.rad-volver:hover svg{transform:translateX(-2px)}a.rad-volver:active{transform:scale(.95)}a.rad-volver:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
:root[data-theme=dark] a.rad-volver{background:#D9AE52;color:#0E1522;border-color:#F3D58F}
.rad-oir{gap:8px}
.rad h1{font:600 clamp(32px,4.6vw,48px)/1.08 var(--display);margin:6px 0 10px}.rad .lede{max-width:62ch}
.rad-ctl{display:flex;flex-wrap:wrap;gap:14px 22px;align-items:end;margin:22px 0 18px}
.rad-modo{display:inline-flex;border:1px solid var(--linea);border-radius:999px;padding:4px;background:var(--card)}
.rad-modo button{min-height:44px;padding:0 18px;border:0;border-radius:999px;background:transparent;color:var(--tinta2);font:600 15px var(--sans);cursor:pointer}
.rad-modo button[aria-checked="true"]{background:var(--tinta);color:var(--papel)}.rad-modo button:focus-visible{outline:2px solid var(--oro);outline-offset:2px}
.rad-ciu{display:grid;gap:6px;font:600 12.5px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--gris)}
.rad-ciu select{min-height:46px;min-width:220px;padding:0 12px;border:1px solid var(--linea);border-radius:12px;background:var(--papel);color:var(--tinta);font:500 16px var(--sans)}
.rad-aviso{margin:0 0 16px;padding:12px 16px;border-radius:12px;background:rgba(201,161,74,.14);color:var(--tinta)}
.rad-lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.rad-c{display:flex;flex-direction:column;gap:10px;padding:18px;border:1px solid var(--linea);border-radius:16px;background:var(--card)}
.rad-c h3{margin:0;font:600 19px/1.2 var(--display);color:var(--tinta)}.rad-c .btn{margin-top:auto;justify-content:center}
.rad-dial{margin:0;display:grid;gap:2px}.rad-dial small{color:var(--gris);font-size:12.5px}.rad-dial b{font:700 20px/1.1 var(--sans);font-variant-numeric:tabular-nums;color:var(--tinta)}
.rad-dial.grande b{font-size:clamp(30px,6vw,40px);letter-spacing:-.02em}.rad-sin{opacity:.55}.rad-nota{margin:auto 0 0;color:var(--gris);font-size:13.5px}
.rad-antena{margin:22px 0 0;padding:18px 20px;border:1px solid var(--linea);border-radius:16px}.rad-antena h2{margin:0 0 8px;font:600 22px/1.2 var(--display)}
.rad-antena ul{margin:0;padding-left:20px;display:grid;gap:8px;color:var(--tinta2)}
.rad-ok,.rad-inst{margin:18px 0 0;font-size:15px;color:var(--tinta2)}.rad-ok{color:#1f7a4a}.rad-fuente{margin:22px 0 0;color:var(--gris);font-size:12.5px;line-height:1.55}
@media (prefers-reduced-motion:reduce){a.rad-volver,a.rad-volver svg{transition:none}}
@media (max-width:560px){.rad-modo{width:100%}.rad-modo button{flex:1;padding:0 10px;font-size:14px}.rad-ciu,.rad-ciu select{width:100%}}`;
// Portada: tarjeta corta que lleva a /radios (un hecho, un dueño: los datos viven solo en RADIOS).
function bloqueRadiosPortada() {
  const chips = RADIOS.filter((r) => r.stream && !RADIOS_BAJA[r.id]).map((r) => `<a class="rp-chip" href="/radios" data-cn-radio="${r.id}"><svg width="12" height="12" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l13-7.5z" fill="currentColor"/></svg><b>${esc(r.nombre.replace(/^Radio /, ""))}</b> <span>${esc(r.dial.Santiago || "")}</span></a>`).join("");
  return `<div class="rp" data-no-tr translate="no"><div class="rp-t"><span class="rp-i">${RADIO_ICO}</span><div><b>${RB("Noticias en vivo por radio", "Live news radio")}</b><small>${RB("Dial en Santiago · escúchalas aquí mismo, sin salir de Cofrade News", "Santiago dial · listen right here, without leaving Cofrade News")}</small></div></div>
<div class="rp-chips">${chips}<a class="rp-chip rp-ant" href="/radios" data-cn-ev="radios_pagina">${RB("Sin internet: el dial de tu ciudad →", "No internet: your city's dial →")}</a></div></div>`;
}
const RADIOS_PORTADA_CSS = `.rp{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;margin:22px 0 30px;padding:16px 18px;border:1px solid var(--linea);border-radius:16px;background:var(--card)}
.rp .cn-en{display:none}html[lang^="en"] .rp .cn-en{display:inline}html[lang^="en"] .rp .cn-es{display:none}
.rp-t{display:flex;gap:12px;align-items:center}.rp-i{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:12px;background:#0B1F3A;color:#D9AE52;border:1px solid rgba(217,174,82,.6)}.rp-i svg{width:24px;height:24px}
.rp b{display:block;font:600 18px/1.2 var(--display);color:var(--tinta)}.rp small{color:var(--gris);font-size:13px}
.rp-chips{display:flex;flex-wrap:wrap;gap:8px}.rp-chip{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border:1px solid var(--linea);border-radius:999px;color:var(--tinta);text-decoration:none;font:600 14px var(--sans)}
.rp-chip svg{color:var(--oro)}.rp-chip b{font:inherit;color:inherit;display:inline}.rp-chip span{color:var(--gris);font-weight:500;font-variant-numeric:tabular-nums}.rp-chip:hover{border-color:var(--oro)}.rp-chip:focus-visible{outline:2px solid var(--oro);outline-offset:2px}
.rp-ant{border-color:var(--oro);color:var(--oro-t)}
@media (max-width:560px){.rp{padding:14px}.rp-chips{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%}
.rp-chip{display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;column-gap:8px;row-gap:0;align-items:center;min-height:52px;padding:6px 12px;border-radius:14px}
.rp-chip svg{grid-row:1 / 3}.rp-chip b{font-size:14.5px;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rp-chip span{font-size:13px;line-height:1.2}
.rp-chip.rp-ant{grid-column:1 / -1;display:flex;justify-content:center;min-height:46px;border-radius:999px}}`;

// 29-11-2026 · Sección de la portada «Cuando se cae internet, la radio sigue al aire» (Germán: «es muy útil cuando ocurren fenómenos
// naturales... pero también a quienes se encuentran en zonas limítrofes o extremas (montañas, bosques, desierto, navegación costera en el
// mar o en lagos)... marinos... instituciones uniformadas... rescatistas, deportistas... destacarlo en el Landing Page... magnético y
// atractivo»). Promete solo lo que el producto hace: el dial verificado por ciudad y la página guardada en el teléfono. En el mar se
// dice que complementa la radio VHF y los avisos de la Autoridad Marítima, nunca que los reemplaza.
const RP_ICO = {
  alerta: '<path d="M24 6 4 40h40L24 6z"/><path d="M24 19v10M24 34v.5"/>',
  mar: '<path d="M6 30c4 0 4 3 8 3s4-3 8-3 4 3 8 3 4-3 8-3 4 3 4 3"/><path d="M6 38c4 0 4 3 8 3s4-3 8-3 4 3 8 3 4-3 8-3 4 3 4 3"/><path d="M24 6v20M24 8l10 12H24"/>',
  monte: '<path d="M4 40 18 16l8 12 5-7 13 19z"/><path d="M14 23l4-7 4 6"/>',
  rescate: '<circle cx="24" cy="24" r="16"/><circle cx="24" cy="24" r="7"/><path d="M12.7 12.7l6.4 6.4M35.3 12.7l-6.4 6.4M12.7 35.3l6.4-6.4M35.3 35.3l-6.4-6.4"/>',
  ruta: '<path d="M8 34c6-14 10-20 16-20s10 6 16 20"/><circle cx="16" cy="38" r="3"/><circle cx="32" cy="38" r="3"/><path d="M24 6v6"/>',
  auto: '<path d="M8 30l4-11h24l4 11v8H8z"/><circle cx="15" cy="38" r="3"/><circle cx="33" cy="38" r="3"/><path d="M14 19l-2-6M34 19l2-6"/>',
};
const RP_USOS = [
  ["alerta", "Terremotos, incendios e inundaciones", "Earthquakes, fires and floods",
    "Cuando la red del celular se satura o se cae, la radio sigue al aire con las instrucciones oficiales.", "When the mobile network jams or goes down, radio stays on air with official instructions."],
  ["mar", "En el mar y en los lagos", "At sea and on lakes",
    "Para marinos y navegantes de la costa: el dial de cada ciudad puerto. Complementa la radio VHF y los avisos de la Autoridad Marítima; no los reemplaza.",
    "For sailors and coastal navigators: the dial of every port city. It complements VHF radio and Maritime Authority notices; it does not replace them."],
  ["monte", "Montaña, bosque y desierto", "Mountains, forests and desert",
    "Donde el celular no tiene señal, una radio a pilas sí capta. Las señales AM suelen llegar más lejos, sobre todo de noche.",
    "Where your phone has no signal, a battery radio still picks up. AM signals usually reach farther, especially at night."],
  ["rescate", "Uniformados y rescatistas", "Uniformed services and rescuers",
    "Bomberos, brigadistas, Fuerzas Armadas y de Orden: la información pública de las radios de noticias, a mano en terreno.",
    "Firefighters, brigades, armed forces and police: public news radio information, at hand in the field."],
  ["ruta", "Deportistas y expediciones", "Athletes and expeditions",
    "Trekking, ciclismo, pesca o regatas: lleva el dial en el teléfono, sin gastar datos.", "Trekking, cycling, fishing or sailing races: carry the dial on your phone, with no data used."],
  ["auto", "En la carretera", "On the road",
    "Si se corta el camino o cae la red, la radio del auto te mantiene informado.", "If the road is cut or the network drops, your car radio keeps you informed."],
];
function seccionRadiosPortada() {
  const ico = (k) => `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">${RP_ICO[k]}</svg>`;
  const diales = RADIOS.filter((r) => r.dial.Santiago && r.id !== "carabineros").slice(0, 3).map((r) => `<span><small>${esc(r.nombre.replace(/^Radio /, ""))}</small><b>${esc(r.dial.Santiago)}</b></span>`).join("");
  return `<section id="radio-sin-internet" aria-labelledby="t-rsi" style="border:0;padding:0" data-no-tr translate="no"><div class="rsi">
<div class="rsi-cab"><span class="kicker">${RB("Nuevo · Radio sin internet", "New · Radio without internet")}</span>
<h2 id="t-rsi">${RB("Cuando se cae internet, la radio sigue al aire", "When the internet goes down, radio stays on air")}</h2>
<p class="lede">${RB("En un terremoto, un incendio o en medio de la cordillera, el celular se queda sin señal; la radio AM y FM no. Cofrade News te entrega, ciudad por ciudad, el dial de las radios de noticias de Chile, y la página queda guardada en tu teléfono para abrirla aunque no tengas internet.",
    "In an earthquake, a fire or deep in the Andes, your phone loses signal; AM and FM radio does not. Cofrade News gives you, city by city, the dial of Chile's news radio stations, and the page stays saved on your phone so it opens even with no internet.")}</p></div>
<div class="rsi-dial" aria-label="Ejemplo: Santiago"><em>${RB("Ejemplo · Santiago", "Example · Santiago")}</em>${diales}</div>
<ul class="rsi-usos">${RP_USOS.map(([k, tes, ten, des, den]) => `<li><span class="rsi-i">${ico(k)}</span><div><b>${RB(tes, ten)}</b><p>${RB(des, den)}</p></div></li>`).join("")}</ul>
<div class="acciones"><a class="btn oro" href="/radios" data-cn-radio="">${RB("Escuchar las radios en vivo", "Listen to live radio")}</a><a class="btn rsi-btn2" href="/radios" data-cn-ev="radios_pagina">${RB("Ver el dial de mi ciudad →", "See my city's dial →")}</a><a class="rsi-sec" href="#instalar">${RB("Guárdala en tu teléfono para usarla sin señal", "Save it on your phone to use with no signal")}</a></div>
<p class="rsi-nota">${RB(`Ningún sitio web puede encender la radio FM de un teléfono (los iPhone no traen radio FM): por eso te damos el dial, para tu radio a pilas, la del auto o un Android con radio FM. Frecuencias del sitio oficial de cada radio, revisadas el ${RADIOS_REVISADO.split("-").reverse().join("-")}. Con internet, el reproductor toca la señal oficial de cada radio sin que salgas de Cofrade News.`,
    `No website can switch on a phone's FM radio (iPhones have none): that is why we give you the dial, for your battery radio, car radio or an Android with FM. Frequencies from each station's official website, checked on ${RADIOS_REVISADO.split("-").reverse().join("-")}. Online, the player plays each station's official stream without you leaving Cofrade News.`)}</p>
</div></section>`;
}
const RSI_CSS = `.rsi{position:relative;overflow:hidden;margin:36px 0 8px;padding:34px 34px 26px;border-radius:22px;background:linear-gradient(165deg,var(--noche2,#12294A),var(--noche,#0B1F3A));color:#E9E3D6;border:1px solid rgba(230,199,122,.35)}
.rsi .cn-en{display:none}html[lang^="en"] .rsi .cn-en{display:inline}html[lang^="en"] .rsi .cn-es{display:none}
.rsi .kicker{color:var(--oro-l)}.rsi h2{margin:6px 0 12px;font:600 clamp(28px,3.6vw,40px)/1.08 var(--display);color:#FFFDF8;max-width:22ch}
.rsi .lede{color:#D5DCE7;max-width:62ch}
.rsi-dial{display:flex;flex-wrap:wrap;gap:10px 12px;align-items:center;margin:22px 0 6px}.rsi-dial em{flex-basis:100%;font-style:normal;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#AFB9C8}
.rsi-dial>span{display:inline-flex;flex-direction:column;padding:10px 16px;border-radius:14px;border:1px solid rgba(230,199,122,.45);background:rgba(4,12,26,.35)}
.rsi-dial small{font-size:12px;color:#AFB9C8}.rsi-dial b{font:700 22px/1.1 var(--sans);letter-spacing:-.01em;color:var(--oro-l);font-variant-numeric:tabular-nums}
.rsi-usos{list-style:none;margin:22px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.rsi-usos li{display:flex;gap:14px;align-items:flex-start;padding:16px;border-radius:16px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08)}
.rsi-i{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:12px;color:var(--oro-l);background:rgba(230,199,122,.1)}.rsi-i svg{width:26px;height:26px}
.rsi-usos b{display:block;color:#FFFDF8;font-size:16px;margin-bottom:4px}.rsi-usos p{margin:0;font-size:14.5px;line-height:1.5;color:#C9D3E3}
.rsi .acciones{margin-top:22px;display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center}.rsi-sec{color:var(--oro-l);font-weight:600}.rsi .rsi-btn2{background:transparent;color:#FFFDF8;border:1px solid rgba(230,199,122,.6)}.rsi .rsi-btn2:hover{border-color:var(--oro-l)}
.rsi-nota{margin:16px 0 0;font-size:12.5px;line-height:1.55;color:#9FAABB;max-width:70em}
@media (max-width:560px){.rsi-dial{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.rsi-dial em{grid-column:1 / -1}.rsi-dial>span{padding:8px 10px;min-width:0}.rsi-dial small{font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rsi-dial b{font-size:clamp(17px,5vw,22px);white-space:nowrap}}
@media (max-width:760px){.rsi{padding:24px 18px 20px;margin-top:26px}.rsi .acciones .btn{width:100%;justify-content:center}}`;

// 29-11-2026 · Reproductor flotante de radio (Germán: «una ventana emergente transparente como Reproductor de música, que en pantalla
// muestre el nombre de la Radio y su Dial, con flechas para cambiar avanzando o retrocediendo a otra Radio distinta, y un botón para
// cerrar el reproductor... nuestros usuarios jamás salen de nuestro sitio Web»). Un solo dueño: los datos salen de RADIOS y el mismo
// reproductor va en la edición, la portada y /radios. Cualquier elemento con data-cn-radio="<id>" lo abre ("" = la última escuchada);
// sin JavaScript esos enlaces llevan a /radios, nunca afuera. Al sonar la radio se apaga la lectura por voz, y al revés (voz.js).
// Recuerda la última radio y la ciudad (localStorage, sin datos personales); los controles de la pantalla bloqueada usan Media Session.
// Al pausar se suelta la conexión (una señal en vivo no se «pausa»: al volver, sigue en directo).
function reproductorRadio({ fab = false } = {}) {
  const lista = RADIOS.filter((r) => r.stream).map((r) => ({ id: r.id, n: r.nombre, s: r.stream, sc: r.streamCiudad || null, d: r.dial, p: 0 }));
  RADIOS_MUNDO.forEach(([, , rs], k) => rs.forEach(([id, n, s, t, g]) => lista.push({ id, n, s, t, g: g || "", p: k + 1 })));
  for (let j = lista.length - 1; j >= 0; j--) if (RADIOS_BAJA[lista[j].id]) lista.splice(j, 1);
  const datos = JSON.stringify({ r: lista, p: [["Chile", "Chile"], ...RADIOS_MUNDO.map(([es, en, rs]) => [es, en])] }).replace(/</g, "\\u003c");
  return `<style>${RADIO_PLAYER_CSS}</style><script>window.__cnRadios=${datos};window.__cnRadioFab=${fab ? 1 : 0};${RADIO_PLAYER_JS}</script>${CONTINUO_JS}`;   // regla 365: audio sin cortes al navegar (modulos/continuo.js)
}
const RADIO_ICO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="3" y="8" width="18" height="12" rx="2.5"/><path d="M7 8l10-5"/><circle cx="15.5" cy="14" r="2.6"/><path d="M6.5 12.5h4M6.5 15.5h4"/></svg>';
const RADIO_PLAYER_JS = `(function(){if(window.cnRadio)return;var W=window,D=document,R=D.documentElement,X=W.__cnRadios||{},L=X.r||[],PA=X.p||[];if(!L.length)return;
var T={es:{vivo:'En vivo',con:'Conectando…',pau:'En pausa',sin:'Sin señal. Toca ▶ o cambia de radio.',ant:'Radio anterior',sig:'Radio siguiente',play:'Escuchar',pause:'Pausar',x:'Cerrar el reproductor',reg:'Reproductor de radio',fab:'Radios',fabA:'Escuchar radios de noticias en vivo',ix:'Radios de noticias en vivo',ixS:'Chile y '+(PA.length-1)+' países más, sin salir del boletín',ixD:'Sin internet: el dial de tu ciudad →',por:'por internet',pais:'Elegir el país de la radio. Ahora: ',r1:'radio',rn:'radios',todos:'Países'},
en:{vivo:'Live',con:'Connecting…',pau:'Paused',sin:'No signal. Tap ▶ or switch stations.',ant:'Previous station',sig:'Next station',play:'Listen',pause:'Pause',x:'Close the player',reg:'Radio player',fab:'Radio',fabA:'Listen to live news radio',ix:'Live news radio',ixS:'Chile and '+(PA.length-1)+' more countries, without leaving the newsletter',ixD:'No internet: your city\\u2019s dial →',por:'online',pais:'Choose the station\\u2019s country. Now: ',r1:'station',rn:'stations',todos:'Countries'},
pt:{vivo:'Ao vivo',con:'Conectando…',pau:'Em pausa',sin:'Sem sinal. Toque ▶ ou troque de rádio.',ant:'Rádio anterior',sig:'Próxima rádio',play:'Ouvir',pause:'Pausar',x:'Fechar o player',reg:'Player de rádio',fab:'Rádios',fabA:'Ouvir rádios de notícias ao vivo',ix:'Rádios de notícias ao vivo',ixS:'Chile e mais '+(PA.length-1)+' países, sem sair do boletim',ixD:'Sem internet: o dial da sua cidade →',por:'pela internet',pais:'Escolher o país da rádio. Agora: ',r1:'rádio',rn:'rádios',todos:'Países'},
fr:{vivo:'En direct',con:'Connexion…',pau:'En pause',sin:'Pas de signal. Touchez ▶ ou changez de radio.',ant:'Radio précédente',sig:'Radio suivante',play:'Écouter',pause:'Pause',x:'Fermer le lecteur',reg:'Lecteur radio',fab:'Radios',fabA:'Écouter des radios d\\u2019info en direct',ix:'Radios d\\u2019info en direct',ixS:'Le Chili et '+(PA.length-1)+' autres pays, sans quitter le journal',ixD:'Sans internet : la fréquence de votre ville →',por:'en ligne',pais:'Choisir le pays de la radio. Actuellement : ',r1:'radio',rn:'radios',todos:'Pays'},
de:{vivo:'Live',con:'Verbinde…',pau:'Pausiert',sin:'Kein Signal. Tippen Sie auf ▶ oder wechseln Sie den Sender.',ant:'Vorheriger Sender',sig:'Nächster Sender',play:'Anhören',pause:'Pause',x:'Player schließen',reg:'Radioplayer',fab:'Radio',fabA:'Live-Nachrichtenradio hören',ix:'Nachrichtenradio live',ixS:'Chile und '+(PA.length-1)+' weitere Länder, ohne die Zeitung zu verlassen',ixD:'Ohne Internet: die Frequenz Ihrer Stadt →',por:'online',pais:'Land des Senders wählen. Jetzt: ',r1:'Sender',rn:'Sender',todos:'Länder'}};
function en(){return /^en/i.test(R.lang||'')}function tx(k){var l=String(R.lang||'es').slice(0,2);return (T[l]||T.es)[k]}
function ev(n){try{W.cnEv&&W.cnEv(n)}catch(e){}}
function lee(k){try{return localStorage.getItem(k)}catch(e){return null}}function gu(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function ciudad(){return lee('cn-radio-ciudad')||'Santiago'}
function idx(id){for(var j=0;j<L.length;j++)if(L[j].id===id)return j;return -1}
var i=Math.max(0,idx(lee('cn-radio')||'')),A=null,B=null,on=false,est='pau',reloj=0,RO=null;
function src(r){var c=ciudad();return r.sc&&r.sc[c]?r.sc[c]:r.s}
function dl(r){if(r.t){var q=r.t.split(' · ');return [q[0],q.slice(1).join(' · ')]}var c=ciudad();if(r.d[c])return [r.d[c],c];if(r.d.Santiago)return [r.d.Santiago,'Santiago'];return [tx('por'),'']}
function np(k){return PA[k]?PA[k][en()?1:0]:''}
function delPais(k){var o=[];for(var j=0;j<L.length;j++)if(L[j].p===k)o.push(j);return o}
function dial(r){var x=dl(r);return x[0]+(x[1]?' · '+x[1]:'')}
var IC={play:'<svg class="cnr-ip" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/></svg><svg class="cnr-ipa" viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 5h3v14h-3zM13.5 5h3v14h-3z" fill="currentColor"/></svg>',
ant:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 6 8.5 12l6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
sig:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9.5 6 6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
x:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>'};
function caja(){if(B)return B;B=D.createElement('div');B.id='cnRadio';B.className='cnr';B.hidden=true;B.setAttribute('role','region');B.setAttribute('data-no-tr','');B.setAttribute('translate','no');
B.innerHTML='<button type="button" class="cnr-play" data-a="play">'+IC.play+'</button><button type="button" class="cnr-nav" data-a="ant">'+IC.ant+'</button><div class="cnr-info"><span class="cnr-fila"><button type="button" class="cnr-pais" data-a="pais" aria-haspopup="true" aria-expanded="false"><span class="cnr-pn"></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 10 5 5 5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button><span class="cnr-est"><i></i><span class="cnr-et"></span></span></span><b class="cnr-n"></b><span class="cnr-d"></span></div><button type="button" class="cnr-nav" data-a="sig">'+IC.sig+'</button><button type="button" class="cnr-x" data-a="x">'+IC.x+'</button><span class="cnr-vivo" aria-live="polite"></span><div class="cnr-menu" hidden></div>';
B.addEventListener('click',function(e){var b=e.target.closest('[data-a]');if(!b)return;var a=b.getAttribute('data-a');
 if(a==='play'){on?pausar():tocar()}else if(a==='ant'){mover(-1)}else if(a==='sig'){mover(1)}else if(a==='x'){cerrar(true)}else if(a==='pais'){menu()}else if(a==='verpais'){emisoras(+b.getAttribute('data-k'))}else if(a==='volver'){paises()}else if(a==='elige'){elegir(+b.getAttribute('data-j'))}});
B.addEventListener('keydown',function(e){if(e.key==='Escape'){if(!M().hidden){menu(false);try{B.querySelector('.cnr-pais').focus()}catch(x){}}else cerrar(true)}});
D.addEventListener('click',function(e){if(B&&!B.hidden&&!M().hidden&&e.target.isConnected&&!B.contains(e.target))menu(false)});
D.body.appendChild(B);
if(W.ResizeObserver){RO=new ResizeObserver(alto);RO.observe(B)}return B}
function M(){return B.querySelector('.cnr-menu')}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function paises(){var h='';PA.forEach(function(x,k){var n=delPais(k).length;if(!n)return;h+='<button type="button" data-a="verpais" data-k="'+k+'"'+(k===L[i].p?' aria-current="true"':'')+'><span>'+esc(np(k))+'</span><small>'+n+' '+(n===1?tx('r1'):tx('rn'))+'</small></button>'});M().className='cnr-menu';M().innerHTML=h;foco()}
function emisoras(k){var o=delPais(k),g=null,h='<div class="cnr-mcab"><button type="button" class="cnr-volver" data-a="volver">'+IC.ant+'<span>'+tx('todos')+'</span></button><b>'+esc(np(k))+'</b></div>';
 o.forEach(function(j){var r=L[j];if(r.g&&r.g!==g){g=r.g;h+='<p class="cnr-g">'+esc(g)+'</p>'}h+='<button type="button" data-a="elige" data-j="'+j+'"'+(j===i?' aria-current="true"':'')+'><span>'+esc(r.n)+'</span><small>'+esc(dial(r))+'</small></button>'});
 M().className='cnr-menu cnr-lista';M().innerHTML=h;foco()}
function foco(){var m=M(),c=m.querySelector('[aria-current]')||m.querySelector('button');try{c.focus({preventScroll:true});c.scrollIntoView({block:'nearest'})}catch(x){}}
function menu(s){var m=M(),ab=s===undefined?m.hidden:s;m.hidden=!ab;B.querySelector('.cnr-pais').setAttribute('aria-expanded',ab?'true':'false');if(ab)paises()}
function elegir(j){if(!L[j])return;menu(false);var cambia=L[j].p!==L[i].p;i=j;ev(cambia?'radio_pais':'radio_lista');tocar();try{B.querySelector('.cnr-play').focus({preventScroll:true})}catch(x){}}
function alto(){if(B&&!B.hidden)R.style.setProperty('--cn-radh',B.offsetHeight+'px')}
function pinta(){if(!B)return;var r=L[i];B.setAttribute('aria-label',tx('reg')+': '+r.n);B.setAttribute('data-est',est);
 var pb=B.querySelector('.cnr-pais');pb.querySelector('.cnr-pn').textContent=np(r.p);pb.setAttribute('aria-label',tx('pais')+np(r.p));pb.setAttribute('title',tx('pais')+np(r.p));
 B.querySelector('.cnr-n').textContent=r.n;var x=dl(r),d=B.querySelector('.cnr-d');d.innerHTML='';d.appendChild(D.createTextNode(x[0]));if(x[1]){var cc=D.createElement('span');cc.className='cnr-c';cc.textContent=' · '+x[1];d.appendChild(cc)}d.title=dial(r);
 B.querySelector('.cnr-et').textContent=tx(est==='vivo'?'vivo':est==='con'?'con':est==='sin'?'sin':'pau');
 var p=B.querySelector('.cnr-play'),t=on?tx('pause')+' '+r.n:tx('play')+' '+r.n;p.setAttribute('aria-label',t);p.setAttribute('title',t);p.setAttribute('aria-pressed',on?'true':'false');
 [['ant','ant'],['sig','sig'],['x','x']].forEach(function(q){var b=B.querySelector('[data-a="'+q[0]+'"]');b.setAttribute('aria-label',tx(q[1]));b.setAttribute('title',tx(q[1]))});
 var hay=delPais(r.p).length>1;[].forEach.call(B.querySelectorAll('.cnr-nav'),function(b){b.hidden=!hay});ms()}
function pon(e){est=e;pinta();var v=B&&B.querySelector('.cnr-vivo');if(v)v.textContent=(e==='sin'||e==='vivo')?L[i].n+': '+tx(e):''}
function audio(){if(A)return A;A=new Audio();A.__cnRadio=1;A.preload='none';A.setAttribute('playsinline','');
 A.addEventListener('playing',function(){if(on){clearTimeout(reloj);pon('vivo')}});
 A.addEventListener('waiting',function(){if(on)pon('con')});
 A.addEventListener('error',function(){if(on&&A.error&&A.getAttribute('src')){on=false;soltar();pon('sin')}});
 A.addEventListener('pause',function(){if(on&&A.paused&&A.getAttribute('src')){on=false;soltar();pon('pau')}});
 return A}
function soltar(){clearTimeout(reloj);if(!A)return;try{A.pause()}catch(e){}if(A.getAttribute('src')){A.removeAttribute('src');try{A.load()}catch(e){}}}
function tocar(){var r=L[i];audio();
 try{var v=W.__cnVozAPI;if(v&&v.estado&&v.estado().on)v.apagar()}catch(e){}
 soltar();on=true;A.src=src(r);pon('con');
 var p;try{p=A.play()}catch(e){}
 if(p&&p.catch)p.catch(function(e){if(!on)return;if(e&&e.name==='AbortError')return;on=false;soltar();pon(e&&e.name==='NotAllowedError'?'pau':'sin')});
 reloj=setTimeout(function(){if(on&&est==='con'){on=false;soltar();pon('sin')}},25000);
 gu('cn-radio',r.id);ev('radio_'+r.id)}
function pausar(){on=false;soltar();pon('pau')}
function mover(d){var o=delPais(L[i].p),k=o.indexOf(i);i=o[(k+d+o.length)%o.length];var seguia=on||est==='con';gu('cn-radio',L[i].id);if(seguia)tocar();else{pon('pau')}}
function ver(s){caja();if(!s)menu(false);if(s){B.hidden=false;R.classList.add('cn-radio-on');alto()}else{B.hidden=true;R.classList.remove('cn-radio-on')}}
function abrir(id){try{var TP=W.top;if(TP!==W&&TP.__cnCont&&TP.cnRadio){TP.cnRadio.abrir(id||'');return}}catch(e){}var j=idx(id||'');if(j>=0)i=j;ver(true);ev('radio_abrir');tocar();try{B.querySelector('.cnr-play').focus({preventScroll:true})}catch(e){}}
function cerrar(foco){pausar();ver(false);ev('radio_cerrar');if(foco){var f=D.getElementById('cnRadioFab')||D.getElementById('cnFab');if(f&&f.offsetParent)try{f.focus({preventScroll:true})}catch(e){}}}
function ms(){if(!('mediaSession' in navigator))return;var M=navigator.mediaSession,r=L[i];
 try{if(W.MediaMetadata)M.metadata=new MediaMetadata({title:r.n,artist:dial(r),album:'Cofrade News',artwork:[{src:'/icono-180.png',sizes:'180x180',type:'image/png'}]});M.playbackState=on?'playing':'paused'}catch(e){}
 if(ms.listo)return;ms.listo=1;var h=[['play',function(){tocar()}],['pause',pausar],['stop',function(){cerrar(false)}],['previoustrack',function(){mover(-1)}],['nexttrack',function(){mover(1)}]];
 h.forEach(function(x){try{M.setActionHandler(x[0],x[1])}catch(e){}})}
D.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('[data-cn-radio]');if(!t||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();abrir(t.getAttribute('data-cn-radio'))});
function indice(){var hoja=D.querySelector('#cnMenu .cn-hoja'),cab=hoja&&hoja.querySelector('.cn-cab');if(!cab)return;
 var m=hoja.querySelector('.cn-radio-m');if(!m){m=D.createElement('div');m.className='cn-voz-m cn-radio-m';m.setAttribute('data-no-tr','');m.setAttribute('translate','no');
  m.innerHTML='<button type="button" id="cnRadioMenu"></button><a class="cn-radio-dial" href="/radios" data-cn-ev="radios_pagina"></a>';
  m.querySelector('button').addEventListener('click',function(){var x=D.querySelector('#cnMenu [data-cerrar]');if(x)x.click();abrir('')});
  var v=hoja.querySelector('.cn-voz-m:not(.cn-radio-m)');(v||cab).parentNode.insertBefore(m,(v||cab).nextSibling)}
 m.querySelector('button').innerHTML='${RADIO_ICO}<span>'+tx('ix')+'<small>'+tx('ixS')+'</small></span>';m.querySelector('a').textContent=tx('ixD')}
function fab(){if(!W.__cnRadioFab)return;var f=D.getElementById('cnRadioFab');if(!f){f=D.createElement('a');f.id='cnRadioFab';f.className='cnr-fab';f.href='/radios';f.setAttribute('data-cn-radio','');f.setAttribute('data-no-tr','');f.setAttribute('translate','no');D.body.appendChild(f)}
 f.innerHTML='${RADIO_ICO}<span>'+tx('fab')+'</span>';f.setAttribute('aria-label',tx('fabA'))}
function idioma(){indice();fab();if(B)pinta()}
function inicio(){indice();fab();setTimeout(indice,800);D.addEventListener('cofrade-idioma',idioma);try{new MutationObserver(idioma).observe(R,{attributes:true,attributeFilter:['lang']})}catch(e){}}
W.cnRadio={abrir:abrir,cerrar:function(){if(B&&!B.hidden)cerrar(false)},pausar:pausar,estado:function(){return{abierto:!!(B&&!B.hidden),on:on,est:est,id:L[i].id,src:A&&A.getAttribute('src')}}};
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',inicio);else inicio()})();`;
// «Transparente» como pidió Germán: vidrio azul noche con desenfoque (decisión de marca declarada), texto blanco con contraste AA.
const RADIO_PLAYER_CSS = `.cnr{position:fixed;z-index:950;left:50%;bottom:max(12px,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(560px,calc(100% - 20px));box-sizing:border-box;
display:flex;align-items:center;gap:6px;padding:8px 8px 8px 10px;border-radius:22px;color:#fff;background:rgba(11,31,58,.80);-webkit-backdrop-filter:blur(16px) saturate(1.4);backdrop-filter:blur(16px) saturate(1.4);
border:1px solid rgba(217,174,82,.65);box-shadow:0 18px 40px -12px rgba(4,12,26,.55),0 2px 8px rgba(4,12,26,.25);font-family:var(--sans,system-ui,-apple-system,"Segoe UI",sans-serif);animation:cnr-in .24s cubic-bezier(.2,.8,.2,1)}
.cnr[hidden]{display:none}@keyframes cnr-in{from{opacity:0;transform:translate(-50%,14px)}to{opacity:1;transform:translate(-50%,0)}}
.cnr button{flex:none;display:inline-grid;place-items:center;margin:0;padding:0;border:0;cursor:pointer;-webkit-tap-highlight-color:transparent;font:inherit}
.cnr button:focus-visible{outline:3px solid #F2D48C;outline-offset:2px}.cnr button[hidden]{display:none}
.cnr-play{width:52px;height:52px;border-radius:50%;background:#D9AE52;color:#1A1406;box-shadow:0 6px 16px -6px rgba(217,174,82,.9);transition:transform .16s cubic-bezier(.2,.8,.2,1)}
.cnr-play:active{transform:scale(.94)}.cnr-play svg{width:24px;height:24px;display:block}.cnr-play .cnr-ipa,.cnr[data-est="vivo"] .cnr-play .cnr-ip,.cnr[data-est="con"] .cnr-play .cnr-ip{display:none}.cnr[data-est="vivo"] .cnr-play .cnr-ipa,.cnr[data-est="con"] .cnr-play .cnr-ipa{display:block}
.cnr-nav,.cnr-x{width:44px;height:44px;border-radius:50%;background:rgba(255,255,255,.08);color:#fff;transition:background .16s}.cnr-nav:hover,.cnr-x:hover{background:rgba(255,255,255,.18)}.cnr-nav svg,.cnr-x svg{width:22px;height:22px;display:block}
.cnr-x{background:transparent;color:#C9D3E3;margin-left:2px}
.cnr-info{flex:1;min-width:0;display:grid;gap:1px;padding:0 4px;text-align:center}
.cnr-fila{display:flex;align-items:center;justify-content:center;gap:8px;min-width:0}
.cnr .cnr-pais{display:inline-flex;align-items:center;gap:2px;min-height:26px;padding:0 6px 0 9px;border-radius:999px;background:rgba(255,255,255,.1);border:1px solid rgba(217,174,82,.55);color:#FFFDF8;font:700 11px/1 inherit;letter-spacing:.06em;text-transform:uppercase;max-width:72%}
.cnr .cnr-pais:hover{background:rgba(255,255,255,.18)}.cnr-pn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.cnr-pais svg{width:16px;height:16px;flex:none;color:#F2D48C}
.cnr-menu{position:absolute;left:0;right:0;bottom:calc(100% + 8px);max-height:min(60vh,420px);overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px;padding:10px;border-radius:18px;background:#0B1F3A;border:1px solid rgba(217,174,82,.65);box-shadow:0 18px 40px -12px rgba(4,12,26,.55)}
.cnr-menu[hidden]{display:none}.cnr .cnr-menu button{display:grid;justify-items:start;gap:2px;padding:9px 12px;min-height:48px;border-radius:12px;background:rgba(255,255,255,.06);color:#FFFDF8;text-align:left;font:600 15px/1.2 inherit}
.cnr .cnr-menu button:hover{background:rgba(255,255,255,.14)}.cnr .cnr-menu button[aria-current]{background:#D9AE52;color:#1A1406}.cnr-menu small{font-size:12px;font-weight:500;opacity:.8}
.cnr-lista{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}.cnr-mcab{grid-column:1 / -1;display:flex;align-items:center;gap:10px;position:sticky;top:-10px;margin:-10px -10px 0;padding:10px;background:rgba(11,31,58,.98);z-index:1}
.cnr-mcab b{font:600 18px/1.2 var(--display,Georgia,serif);color:#FFFDF8}.cnr .cnr-menu .cnr-volver{display:inline-flex;grid-auto-flow:column;align-items:center;gap:2px;min-height:36px;padding:0 12px 0 6px;border-radius:999px;font-size:13px;background:rgba(255,255,255,.1)}.cnr-volver svg{width:18px;height:18px}
.cnr-g{grid-column:1 / -1;margin:8px 2px 0;font:700 11px/1.2 var(--sans,system-ui,sans-serif);letter-spacing:.12em;text-transform:uppercase;color:#F2D48C}
.cnr-est{display:inline-flex;min-width:0;white-space:nowrap;align-items:center;justify-content:center;gap:6px;font:700 11px/1.2 inherit;letter-spacing:.12em;text-transform:uppercase;color:#C9D3E3}
.cnr-est i{width:8px;height:8px;border-radius:50%;background:#8A97AB}.cnr[data-est="vivo"] .cnr-est i{background:#FF5A52;box-shadow:0 0 0 0 rgba(255,90,82,.6);animation:cnr-latido 1.6s ease-out infinite}
.cnr[data-est="vivo"] .cnr-est{color:#FFB3AE}.cnr[data-est="con"] .cnr-est i{background:#D9AE52;animation:cnr-parpa 1s ease-in-out infinite}
.cnr[data-est="sin"] .cnr-est{letter-spacing:0;text-transform:none;font-weight:500;font-size:12px;color:#FFD9A0;white-space:normal}
.cnr-c{font-weight:500;color:#D5DCE7}.cnr-n{font:600 19px/1.15 var(--display,Georgia,serif);color:#FFFDF8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cnr-d{font:600 13px/1.25 inherit;color:#F2D48C;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cnr-vivo{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
@keyframes cnr-latido{0%{box-shadow:0 0 0 0 rgba(255,90,82,.55)}100%{box-shadow:0 0 0 8px rgba(255,90,82,0)}}@keyframes cnr-parpa{50%{opacity:.35}}
html.cn-radio-on #cnFab,html.cn-radio-on #cnSubir,html.cn-radio-on .cnr-fab{transform:translateY(calc(-1 * var(--cn-radh,70px) - 10px))}html.cn-radio-on body{padding-bottom:calc(var(--cn-radh,70px) + 24px)}
html.cn-radio-on .cn-voz-dock,html.cn-radio-on .cnr-fab{display:none}html.cn-voz-on .cnr-fab{display:none}
.cn-radio-m{display:grid;gap:6px}.cn-radio-m .cn-radio-dial{justify-self:start;margin:0 0 2px 4px;font:600 13px/1.3 var(--sans,system-ui,sans-serif);color:var(--oro-t,#8A6410);text-decoration:underline;text-underline-offset:3px}
.cnr-fab{position:fixed;z-index:899;left:max(16px,env(safe-area-inset-left));bottom:max(16px,env(safe-area-inset-bottom));display:none;align-items:center;gap:8px;min-height:52px;padding:6px 16px 6px 10px;border-radius:999px;border:1px solid rgba(217,174,82,.7);background:#0B1F3A;color:#fff;text-decoration:none;box-shadow:0 10px 28px -8px rgba(0,0,0,.45);font:600 14px var(--sans,system-ui,sans-serif);transition:transform .22s cubic-bezier(.2,.8,.2,1)}
.cnr-fab svg{width:24px;height:24px;color:#D9AE52}.cnr-fab:hover{border-color:#F2D48C}.cnr-fab:focus-visible{outline:3px solid #D9AE52;outline-offset:3px}
@media (min-width:900px){.cnr-fab{display:flex}}
@media (max-width:420px){.cnr-c{display:none}.cnr-et{display:none}.cnr[data-est="sin"] .cnr-et{display:inline}.cnr-est{flex:none}.cnr .cnr-pais{max-width:none}.cnr-fila{gap:6px}.cnr{gap:4px;padding:7px 6px 7px 8px}.cnr-play{width:48px;height:48px}.cnr-nav{width:40px;height:40px}.cnr-x{width:40px;height:40px}.cnr-n{font-size:16.5px}}
@media (prefers-reduced-motion:reduce){.cnr,.cnr-play,.cnr-fab{animation:none;transition:none}.cnr-est i{animation:none!important}}
@media print{.cnr,.cnr-fab{display:none!important}}`;
