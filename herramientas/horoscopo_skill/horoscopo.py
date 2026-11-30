# © 2026 Cofrade News. Software propietario: todos los derechos reservados (Ley 17.336, Chile). Prohibida su copia, adaptación o recreación, total o parcial, con o sin IA, sin autorización escrita del titular (Germán, dueño de Cofrade News, y quienes él autorice pueden modificarlo). Ver LICENSE.md.
"""Cofrade News · Horóscopo diario y mensual calculado (sin internet, sin costo de uso).

Método (el de la astrología de signos solares, con "casas solares"):
  1. Posición real de los astros (scripts/astros.py, efemérides propias validadas contra PyEphem).
  2. Para cada signo, cada astro cae en una "casa solar" contada desde ese signo (1 a 12), y forma
     un aspecto según la distancia en signos: conjunción (mismo signo), sextil (2), cuadratura (3),
     trígono (4) u oposición (6). Trígono y sextil favorecen; cuadratura y oposición tensionan.
  3. HOY usa SOLO factores rápidos, que cambian de un día a otro (así nunca repite la causa del mes):
       · la Luna: signo, casa solar que recorre y su aspecto al signo;
       · aspectos exactos por longitud (orbe 6°) de la Luna con el Sol, Mercurio, Venus, Marte, Júpiter y
         Saturno entre las 08:00 y las 22:00 (con el Sol solo sextil y trígono: el resto ya es la fase);
       · la fase lunar (nueva, creciente, cuartos, llena, menguante);
       · el regente del día de la semana (domingo Sol, lunes Luna, martes Marte, miércoles Mercurio,
         jueves Júpiter, viernes Venus, sábado Saturno) y su amistad clásica con el regente del signo;
       · la numerología del día personal.
     Además, la hora planetaria favorable: la primera hora del regente tradicional del signo entre las
     08:00 y las 22:00 (horas desiguales con el orto y el ocaso reales de Santiago, orden caldeo).
  4. EL MES usa SOLO factores lentos, calculados una vez desde el día 1 (idéntico todos los días del mes):
       · aspectos por signo de Venus, Marte, Júpiter, Saturno y Mercurio, promediando el cielo de los
         días 1, 11 y 21 a las 08:00;
       · la casa por la que transita el Sol y el día en que cambia de casa;
       · retrogradaciones e ingresos de planetas a un signo nuevo durante el mes (con fecha);
       · las Lunas nueva y llena del mes y el número personal del mes.
  5. Áreas y astros clásicos: Amor → Venus, Marte, Luna, casas 5 y 7; Dinero → Júpiter, Saturno,
     Mercurio, Venus, casas 2, 8, 10 y 11; Salud → Marte, Sol, Saturno, Luna, casas 1, 6 y 12.
  6. Numerología pitagórica: número universal (suma de los dígitos de la fecha) más la vibración del
     signo (posición zodiacal + número del planeta regente), reducidos a un dígito (se respetan 11 y 22).
  7. El puntaje de cada área se traduce a 1-5 estrellas y a una frase del banco (escrito para la skill),
     elegida en forma determinística; la causa citada va en el mismo sentido que el resultado, y dos
     signos nunca reciben la misma frase completa el mismo día.
Es contenido de entretenimiento: el boletín lo rotula así.
"""
import calendar
import datetime as dt
import functools
import hashlib
import html
import math

import os as _os
import sys as _sys

if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path:   # funciona aunque se importe desde otra carpeta
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import astros  # noqa: E402

e = lambda x: html.escape("" if x is None else str(x), quote=True)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
COLOR_ELEMENTO = {"Fuego": "#C0552B", "Tierra": "#1E7B4F", "Aire": "#B8892B", "Agua": "#2F6EA5"}
# número del planeta en numerología: Sol 1, Luna 2, Júpiter 3, Urano 4, Mercurio 5, Venus 6, Neptuno 7, Saturno 8, Marte 9
SIGNOS = [
    {"nombre": "Aries", "fechas": "21 mar – 19 abr", "elemento": "Fuego", "modalidad": "Cardinal", "regente": "Marte", "nreg": 9,
     "fortalezas": "valentía, iniciativa, energía", "debilidades": "impaciencia, impulsividad",
     "estrofa": ["Abre caminos con paso valiente", "y enciende todo lo que ha de empezar;", "si la impaciencia le gana a la mente,", "aprende que esperar también es ganar."]},
    {"nombre": "Tauro", "fechas": "20 abr – 20 may", "elemento": "Tierra", "modalidad": "Fija", "regente": "Venus", "nreg": 6,
     "fortalezas": "constancia, lealtad, sentido práctico", "debilidades": "terquedad, apego a lo conocido",
     "estrofa": ["Firme como roble, leal y sereno,", "construye despacio lo que ha de durar;", "su terquedad a veces le pone freno,", "mas nadie le iguala en saber cuidar."]},
    {"nombre": "Géminis", "fechas": "21 may – 20 jun", "elemento": "Aire", "modalidad": "Mutable", "regente": "Mercurio", "nreg": 5,
     "fortalezas": "ingenio, comunicación, adaptabilidad", "debilidades": "dispersión, inconstancia",
     "estrofa": ["Ingenio despierto, palabra brillante,", "se adapta a los vientos de cada ocasión;", "si a veces se pierde de un tema al restante,", "su chispa convierte el día en canción."]},
    {"nombre": "Cáncer", "fechas": "21 jun – 22 jul", "elemento": "Agua", "modalidad": "Cardinal", "regente": "Luna", "nreg": 2,
     "fortalezas": "ternura, protección, memoria afectiva", "debilidades": "susceptibilidad, cambios de ánimo",
     "estrofa": ["Guarda en su casa la luz de los suyos,", "protege y abraza con fiel corazón;", "si el ánimo cambia como los arrullos", "del mar, siempre vuelve a su dulce razón."]},
    {"nombre": "Leo", "fechas": "23 jul – 22 ago", "elemento": "Fuego", "modalidad": "Fija", "regente": "Sol", "nreg": 1,
     "fortalezas": "generosidad, liderazgo, entusiasmo", "debilidades": "orgullo, necesidad de aplauso",
     "estrofa": ["Brilla con fuerza, generoso y noble,", "nació para guiar con calor y verdad;", "si el orgullo a veces lo vuelve inmóvil,", "su gran corazón le devuelve bondad."]},
    {"nombre": "Virgo", "fechas": "23 ago – 22 sep", "elemento": "Tierra", "modalidad": "Mutable", "regente": "Mercurio", "nreg": 5,
     "fortalezas": "orden, servicio, precisión", "debilidades": "autoexigencia, crítica excesiva",
     "estrofa": ["Mente precisa y manos que sirven,", "ordena el mundo con fina atención;", "si exige de más y sus nervios se rinden,", "descubre que basta con dar lo mejor."]},
    {"nombre": "Libra", "fechas": "23 sep – 22 oct", "elemento": "Aire", "modalidad": "Cardinal", "regente": "Venus", "nreg": 6,
     "fortalezas": "diplomacia, sentido de justicia, encanto", "debilidades": "indecisión, evitar conflictos",
     "estrofa": ["Busca equilibrio, belleza y concordia,", "y une a la gente con gracia y razón;", "si duda en exceso ante cada discordia,", "su sentido justo le da dirección."]},
    {"nombre": "Escorpio", "fechas": "23 oct – 21 nov", "elemento": "Agua", "modalidad": "Fija", "regente": "Plutón y Marte", "nreg": 9,
     "fortalezas": "intensidad, lealtad, poder de transformación", "debilidades": "desconfianza, rencor",
     "estrofa": ["Profundo y leal, con mirada que alcanza", "lo que otros no ven bajo la superficie;", "si el rencor lo frena, la fe y la confianza", "lo hacen renacer como el ave que vive."]},
    {"nombre": "Sagitario", "fechas": "22 nov – 21 dic", "elemento": "Fuego", "modalidad": "Mutable", "regente": "Júpiter", "nreg": 3,
     "fortalezas": "optimismo, sentido de aventura, franqueza", "debilidades": "imprudencia, promesas de más",
     "estrofa": ["Apunta a lo alto con flecha optimista,", "viajero del mundo y del saber también;", "si a veces promete más de lo que alista,", "su fe en el mañana contagia el bien."]},
    {"nombre": "Capricornio", "fechas": "22 dic – 19 ene", "elemento": "Tierra", "modalidad": "Cardinal", "regente": "Saturno", "nreg": 8,
     "fortalezas": "disciplina, responsabilidad, perseverancia", "debilidades": "rigidez, exceso de trabajo",
     "estrofa": ["Sube la montaña con paso constante,", "responsable y firme, no teme al deber;", "si el trabajo lo absorbe y se vuelve distante,", "la meta alcanzada le da su placer."]},
    {"nombre": "Acuario", "fechas": "20 ene – 18 feb", "elemento": "Aire", "modalidad": "Fija", "regente": "Urano y Saturno", "nreg": 4,
     "fortalezas": "originalidad, espíritu solidario, visión de futuro", "debilidades": "distancia emocional, rebeldía",
     "estrofa": ["Piensa en el mañana con mente brillante,", "amigo de todos, de ideas sin par;", "si a veces parece lejano y distante,", "su causa es el mundo y lo quiere mejorar."]},
    {"nombre": "Piscis", "fechas": "19 feb – 20 mar", "elemento": "Agua", "modalidad": "Mutable", "regente": "Neptuno y Júpiter", "nreg": 7,
     "fortalezas": "sensibilidad, compasión, imaginación", "debilidades": "evasión, idealizar en exceso",
     "estrofa": ["Sueña despierto con alma de artista,", "comprende el dolor y lo sabe curar;", "si a veces escapa y la vida no enlista,", "su inmensa ternura lo vuelve a anclar."]},
]

CASAS = {1: "identidad e iniciativa personal", 2: "dinero propio y recursos", 3: "comunicación, trámites y entorno cercano",
         4: "hogar y familia", 5: "romance, creatividad y disfrute", 6: "trabajo diario y salud", 7: "pareja y socios",
         8: "finanzas compartidas y transformación", 9: "viajes, estudios y visión", 10: "carrera y reconocimiento",
         11: "amistades y proyectos en grupo", 12: "descanso, introspección y cierre de ciclos"}

NUMEROS = {1: "inicio, liderazgo e iniciativa", 2: "cooperación, diplomacia y sensibilidad", 3: "expresión, creatividad y vida social",
           4: "orden, trabajo constante y bases firmes", 5: "cambio, movimiento y libertad", 6: "armonía, hogar y afectos",
           7: "reflexión, estudio y vida interior", 8: "logros materiales, gestión y autoridad", 9: "cierre de ciclos, generosidad y visión amplia",
           11: "intuición e inspiración (número maestro)", 22: "grandes proyectos y concreción (número maestro)"}

DESTACADA = {   # según la casa que recorre la Luna (cambia cada 2-3 días; la frase rota a diario)
    1: ["Hoy es tu día: la iniciativa y la confianza en ti abren puertas.", "Tu presencia inspira; muéstrate tal como eres.", "Un nuevo comienzo personal te espera: da el primer paso.",
        "Confía en tu instinto: hoy tu voz pesa más de lo que crees.", "Tu energía marca el ritmo; úsala en algo que de verdad te importe."],
    2: ["Tu talento vale: confía en lo que sabes hacer.", "Pequeñas decisiones sensatas hoy construyen tu tranquilidad de mañana.", "Valora lo que tienes: es la base de lo que vendrá.",
        "Lo que cuidas con paciencia hoy rinde frutos mañana.", "Tu sentido práctico es tu mejor consejero."],
    3: ["Tus palabras tienen fuerza: una buena conversación cambia el día.", "Una idea brillante puede nacer de una charla casual.", "Conecta con tu entorno: alguien cercano trae buenas noticias.",
        "Una llamada a tiempo puede darle otro rumbo al día.", "Di lo que piensas con claridad y cariño: te van a escuchar."],
    4: ["El hogar es tu refugio y tu fuerza: disfrútalo.", "Los lazos familiares te dan raíces para crecer.", "Un momento en casa con los tuyos vale oro.",
        "Volver a las raíces te da fuerza para seguir.", "Hoy la mejor noticia puede llegar desde tu propia casa."],
    5: ["Date permiso para disfrutar: la alegría también es productiva.", "Tu creatividad está encendida; déjala brillar.", "El corazón se alegra con un plan inesperado.",
        "Regálate un momento de alegría: te lo mereces.", "Haz algo solo por gusto: el entusiasmo es contagioso."],
    6: ["Tu orden y constancia serán reconocidos.", "Cuidarte es tu mejor inversión: el cuerpo lo agradece.", "Un trabajo bien hecho te deja con la frente en alto.",
        "Los pequeños hábitos sostienen las grandes metas.", "Ordenar tu día es también ordenar tus ideas."],
    7: ["Juntos llegan más lejos: una alianza se fortalece.", "La complicidad con tu pareja o socio marca el día.", "Escuchar al otro te mostrará un camino nuevo.",
        "Una buena compañía multiplica las alegrías.", "Ceder un poco hoy fortalece mucho el vínculo."],
    8: ["Tienes la capacidad de convertir un desafío en oportunidad.", "Soltar lo que ya no sirve deja espacio para lo nuevo.", "Tu intuición te guía en los asuntos importantes.",
        "Lo que hoy se transforma, mañana te hace más fuerte.", "Confía en tu olfato para los asuntos de fondo."],
    9: ["Amplía horizontes: un aprendizaje o un viaje te inspiran.", "Tu visión de largo plazo es tu gran ventaja.", "Una idea nueva te abre perspectivas inesperadas.",
        "Mira más allá del horizonte: hay rumbos nuevos por explorar.", "Aprender algo nuevo hoy rejuvenece el espíritu."],
    10: ["Tus metas están al alcance: avanza con determinación.", "Tu esfuerzo se hace visible; es momento de brillar.", "Una buena noticia profesional puede alegrar tu jornada.",
         "Tu trayectoria habla por ti: mantén el rumbo.", "Ajusta las velas: hoy el viento sopla a tu favor."],
    11: ["Tus amistades son un tesoro: comparte y suma.", "Un proyecto en equipo toma vuelo gracias a ti.", "Alguien de tu círculo te tiende una mano valiosa.",
         "Juntos se navega mejor: apóyate en tu tripulación.", "Un reencuentro con amigos puede alegrarte la semana."],
    12: ["Un momento de calma te devuelve la claridad.", "Escuchar tu voz interior será tu mejor brújula.", "Cerrar un ciclo con gratitud te prepara para lo nuevo.",
         "El silencio también es una forma de avanzar.", "Descansar a tiempo también es parte del plan."],
}

DIA = {
    "Salud": {
        5: ["tu energía está en su punto más alto: buen día para entrenar, caminar o retomar el deporte.", "vitalidad desbordante; muévete al aire libre y duerme bien para sostener el ritmo.",
            "el cuerpo responde con fuerza y buen ánimo; ideal para empezar un hábito saludable.", "mucha resistencia física y mente despejada; canaliza esa energía en algo que te haga bien.",
            "te sentirás con el ánimo arriba; buen momento para retomar una rutina que dejaste.", "excelente disposición física; comparte una actividad deportiva con alguien querido.",
            "jornada de mucha vitalidad; aprovecha la mañana para lo que exige más esfuerzo.", "andas con las pilas puestas: una caminata larga o un rato de deporte te sentarán de maravilla.",
            "ánimo alto y buena resistencia: ideal para ponerte al día con lo que venías postergando."],
        4: ["buen nivel de energía; con horarios ordenados te rendirá todo el día.", "el ánimo acompaña; una caminata corta y buena hidratación harán la diferencia.",
            "jornada estable y productiva; no descuides las pausas entre tareas.", "te recuperas con rapidez; acuéstate temprano para consolidar el bienestar.",
            "cuerpo y mente en sintonía; ideal para estiramientos y respiración consciente.", "salud en buen pie; un desayuno completo te dará el impulso que necesitas.",
            "buen tono físico; una pausa activa a media tarde te mantendrá con energía hasta la noche.", "energía pareja y mente clara; aprovecha de ordenar tus horarios de comida y descanso.",
            "día amable con el cuerpo; un rato de sol suave y buena hidratación harán el resto."],
        3: ["día parejo; escucha a tu cuerpo y no te sobrecargues de compromisos.", "energía moderada; alterna trabajo y descanso para llegar bien a la noche.",
            "sin sobresaltos; cuida la postura y la vista si pasas muchas horas frente a pantallas.", "jornada tranquila; buen momento para revisar tus hábitos de sueño.",
            "ritmo normal; hidrátate y evita comidas pesadas a deshoras.", "estabilidad física; un rato de lectura o música ayuda a bajar revoluciones.",
            "jornada sin excesos; un paseo corto después de almuerzo te ayudará a despejarte.", "energía justa para lo necesario; no sumes compromisos de última hora.",
            "día normal: el descanso de esta noche definirá cómo amaneces mañana."],
        2: ["podrías sentir cansancio acumulado; prioriza el descanso y evita esfuerzos innecesarios.", "algo de estrés en el ambiente; respira hondo, estírate y baja el ritmo.",
            "no fuerces la máquina: delega lo que puedas y cuida tu alimentación.", "el ánimo puede fluctuar; una caminata corta y menos cafeína te ayudarán.",
            "día para ir con calma al volante y en actividades físicas exigentes.", "posible desgaste; acuéstate temprano y deja los pendientes para mañana.",
            "la energía anda corta; reserva fuerzas para lo importante y di que no a lo prescindible.", "jornada algo cansadora; pausas breves y comidas livianas te ayudarán a sostener el ritmo.",
            "el ritmo de los demás puede agotarte; marca tus tiempos sin culpa."],
        1: ["los astros piden prudencia: reduce la exigencia física y date un respiro.", "jornada de baja energía; evita riesgos, decisiones apuradas y excesos.",
            "el cuerpo pide pausa; regálate una tarde tranquila y sin apuros.", "día exigente para el ánimo; rodéate de calma y de personas que te hagan bien.",
            "nada de sobreesfuerzos: dosifica la energía y deja lo pesado para otro día.", "mejor un día liviano: buena comida, agua y descanso reparador.",
            "día para ir despacio: menos pantallas, más silencio y una buena noche de sueño.", "baja la exigencia y rodéate de calma; mañana el panorama se verá distinto.",
            "la energía está en reserva; prioriza lo indispensable y suelta lo demás."],
    },
    "Amor": {
        5: ["el corazón está de fiesta: un gesto sencillo puede encender una gran conversación.", "magnetismo a flor de piel: en pareja, planifiquen algo especial; sin pareja, alguien se fijará en ti.",
            "jornada ideal para reconciliaciones y palabras sinceras.", "la complicidad fluye; una invitación espontánea será bien recibida.",
            "momento brillante para expresar lo que sientes sin rodeos.", "la ternura y el buen humor te harán irresistible.",
            "un día de complicidad: una sobremesa larga o un paseo juntos dejarán huella.", "las palabras cariñosas salen fáciles; aprovecha de decir lo que a veces callas.",
            "buena estrella para el romance: un llamado o una invitación pueden alegrarte la tarde."],
        4: ["buena sintonía con tu pareja; escuchar con atención fortalecerá el vínculo.", "encuentros agradables y conversaciones cálidas; abre espacio para compartir.",
            "el afecto se expresa en detalles: un mensaje o una llamada valen mucho.", "día propicio para conocer gente nueva en tu círculo cercano.",
            "la familia y los afectos te dan respaldo; agradécelo.", "armonía en casa; una comida compartida puede ser el mejor plan.",
            "clima afectivo cálido; una conversación tranquila acerca posiciones.", "los tuyos valoran tu presencia; regálales un rato sin apuros ni celular.",
            "buen día para retomar contacto con alguien querido que no ves hace tiempo."],
        3: ["clima afectivo estable; cuida los pequeños gestos de siempre.", "sin grandes novedades, pero con espacio para consolidar lo que tienes.",
            "buen día para ordenar expectativas y conversar con calma.", "los vínculos siguen su curso; la paciencia será tu aliada.",
            "ni euforia ni conflicto: disfruta la tranquilidad de lo cotidiano.", "dedica tiempo de calidad, aunque sea breve, a quien quieres.",
            "jornada tranquila en lo afectivo; los gestos simples dicen más que las grandes promesas.", "día de rutina en pareja; un detalle inesperado puede darle chispa.",
            "sin sobresaltos: buen momento para escuchar más y opinar menos."],
        2: ["posibles malentendidos; piensa antes de responder y evita discutir por detalles.", "la sensibilidad está alta; no tomes todo como algo personal.",
            "algo de distancia emocional; un gesto de cercanía rompe el hielo.", "evita temas delicados de pareja hasta tener más claridad.",
            "pueden asomar celos o exigencias; la honestidad desactiva tensiones.", "si algo te incomoda, dilo con suavidad y en el momento adecuado.",
            "la paciencia se pone a prueba; respira antes de contestar un mensaje que te incomode.", "día de susceptibilidades; mejor dejar las conversaciones difíciles para otro momento.",
            "algún desacuerdo puede escalar por nada; el humor y la calma lo desarman."],
        1: ["día de prudencia afectiva: no tomes decisiones importantes en caliente.", "las emociones pueden desbordarse; date tiempo antes de hablar.",
            "mejor cuidar el vínculo que tener la razón.", "posibles tensiones con la pareja o la familia; respira y posterga lo urgente.",
            "no es momento de reclamos; la calma te protege de errores.", "cuídate de idealizar o malinterpretar; pide aclaraciones con serenidad.",
            "las emociones andan revueltas; evita reproches y busca un rato de calma.", "día de prudencia en los afectos: escucha más y exige menos.",
            "un malentendido puede crecer si lo alimentas; deja enfriar las cosas antes de hablar."],
    },
    "Dinero": {
        5: ["excelente jornada para negociar, cerrar acuerdos o presentar un proyecto.", "las oportunidades económicas están de tu lado; actúa con decisión e información.",
            "un ingreso, un reconocimiento o una buena noticia laboral podrían llegar.", "tu criterio financiero está afinado; buen día para planificar inversiones con asesoría.",
            "los contactos abren puertas; una conversación puede convertirse en negocio.", "día favorable para pedir lo que mereces en lo laboral.",
            "buen pulso para los negocios: una propuesta bien presentada puede abrirte una puerta.", "día propicio para cobrar, cerrar ventas o concretar ese acuerdo pendiente.",
            "tu iniciativa se nota: aprovecha la mañana para las gestiones más importantes."],
        4: ["buen momento para ordenar cuentas y avanzar en metas de ahorro.", "las gestiones fluyen; aprovecha de resolver trámites pendientes.",
            "tu trabajo es valorado; mantén el ritmo y registra tus logros.", "una idea práctica puede mejorar tus ingresos a mediano plazo.",
            "jornada productiva: prioriza lo que genera resultados concretos.", "favorable para revisar contratos y comparar precios antes de comprar.",
            "jornada ordenada y rendidora; buen día para avanzar en lo que tenías atrasado.", "una conversación de trabajo puede aclarar un tema de plata pendiente.",
            "buen momento para revisar tu presupuesto y ajustar metas con realismo."],
        3: ["finanzas estables; evita gastos impulsivos y sigue tu presupuesto.", "día de rutina laboral; la constancia rinde más que la improvisación.",
            "sin grandes movimientos; buen momento para planificar la semana.", "revisa suscripciones y gastos hormiga: los pequeños ajustes suman.",
            "avanza paso a paso; los resultados llegarán a su tiempo.", "prudencia y orden: guarda los comprobantes y anota tus gastos.",
            "jornada de trámites y rutina; anota cada gasto y no te salgas del plan.", "nada extraordinario en lo económico; la disciplina de hoy rinde a fin de mes.",
            "día para mantener el rumbo: compara antes de comprar y evita lo impulsivo."],
        2: ["cuidado con compras apresuradas o promesas poco claras.", "posibles retrasos en pagos o trámites; ten un plan B.",
            "lee la letra chica antes de firmar cualquier compromiso.", "no prestes dinero ni seas aval sin pensarlo dos veces.",
            "evita decisiones financieras bajo presión; consulta antes de invertir.", "algún imprevisto económico obliga a reordenar prioridades.",
            "revisa dos veces cuentas, cobros y transferencias antes de darlos por hechos.", "un gasto que no estaba en el plan puede aparecer; ten a mano un margen de reserva.",
            "las negociaciones avanzan lento; no cedas por apuro."],
        1: ["día para no arriesgar: posterga inversiones y gastos grandes.", "posibles tensiones laborales; mantén la calma y deja todo por escrito.",
            "frena los gastos y revisa tus cuentas con lupa.", "no firmes nada importante sin asesoría; mejor esperar.",
            "riesgo de errores en pagos o transferencias: verifica dos veces.", "prioriza lo esencial y deja para más adelante lo prescindible.",
            "mejor no tomar decisiones de plata hoy: espera a tener toda la información.", "día para cuidar el bolsillo: nada de compras grandes ni compromisos nuevos.",
            "las cuentas piden orden y calma; posterga lo que pueda esperar."],
    },
}

MES = {
    "Salud": {5: ["un mes de gran vitalidad: ideal para comenzar un plan de ejercicios y sostenerlo.", "energía alta casi todo el mes; aprovecha para ordenar horarios y mejorar hábitos.",
                  "cuerpo y ánimo en excelente forma; buen período para metas deportivas.", "mes de recuperación y fortaleza; lo que empieces ahora tendrá continuidad.",
                  "un mes para moverte más: caminatas, bicicleta o natación te harán muy bien.", "la vitalidad acompaña todo el mes; buen período para dejar atrás un mal hábito."],
              4: ["mes favorable para ordenar rutinas de sueño y alimentación.", "buen equilibrio general; mantén la actividad física regular.",
                  "salud estable con tendencia al alza; escucha las señales de tu cuerpo.", "período propicio para retomar caminatas o deporte suave.",
                  "un mes amable con el cuerpo: constancia y buen dormir serán tus aliados.", "las semanas fluyen con buena energía; no descuides las pausas."],
              3: ["mes parejo; la clave estará en no acumular estrés.", "ritmo normal: combina trabajo con pausas y vida al aire libre.",
                  "sin alertas, pero con necesidad de constancia en tus hábitos.", "mes para mantener lo que funciona y corregir pequeños excesos.",
                  "mes de energía pareja: sostén tus rutinas y evita los excesos de fin de semana.", "sin grandes altibajos; la clave estará en dormir bien y moverte a diario."],
              2: ["algunas semanas exigentes; dosifica la energía y no postergues el descanso.", "posible cansancio a mitad de mes; organiza mejor tu agenda.",
                  "cuida el estrés y las horas de sueño.", "mes que pide moderación en comidas, alcohol y horarios.",
                  "un mes para bajar revoluciones: agenda con espacios libres y nada de trasnochar.", "la energía se gasta rápido; reparte bien las tareas a lo largo del mes."],
              1: ["mes para cuidarse especialmente: agenda liviana y nada de sobreesfuerzos.", "la energía viene con altibajos; prioriza el descanso y la prevención.",
                  "evita riesgos físicos innecesarios y respeta tus horas de descanso.", "período de baja energía: menos compromisos y más autocuidado.",
                  "período para ir con calma: menos compromisos y más tiempo para recuperar fuerzas.", "un mes que pide pausa: escucha a tu cuerpo y no te exijas de más."]},
    "Amor": {5: ["un mes luminoso para el amor: encuentros, reconciliaciones y planes en pareja.", "el romance y la complicidad marcan el mes; buen período para dar un paso importante.",
                 "tu encanto estará en alza: nuevas relaciones o vínculos renovados.", "mes de afecto y celebraciones en familia.",
                 "un mes de complicidad y ternura; ideal para celebrar con quien quieres.", "tu magnetismo crece semana a semana: vínculos más cálidos y encuentros gratos."],
             4: ["buen mes para fortalecer vínculos y compartir más tiempo con los tuyos.", "armonía en pareja y amistades; conversaciones que acercan.",
                 "el clima afectivo mejora semana a semana.", "período grato para viajes cortos o panoramas en pareja.",
                 "mes propicio para reencuentros familiares y conversaciones pendientes.", "la relación se afianza con detalles y tiempo compartido."],
             3: ["mes estable en lo afectivo; los detalles cotidianos marcarán la diferencia.", "sin grandes cambios: tiempo de consolidar y cuidar lo construido.",
                 "buen período para escuchar y entender las necesidades del otro.", "los afectos siguen su curso; la paciencia rinde frutos.",
                 "mes tranquilo en lo afectivo: buen tiempo para cuidar lo que ya tienes.", "las relaciones avanzan sin apuro; los pequeños gestos sostienen el cariño."],
             2: ["algunas tensiones afectivas; el diálogo honesto será clave.", "mes de ajustes en pareja: evita discusiones por temas menores.",
                 "la sensibilidad está alta; elige bien el momento para conversar.", "posibles distancias que se resuelven con gestos concretos.",
                 "algunos roces por diferencias de ritmo; la paciencia evitará discusiones.", "mes para revisar acuerdos de pareja con calma y sin reproches."],
             1: ["mes para cuidar mucho las palabras: los malentendidos pueden escalar.", "período de pruebas afectivas; no tomes decisiones definitivas en caliente.",
                 "revisa expectativas y dale tiempo a las heridas para sanar.", "mes delicado en lo emocional: apóyate en tu familia y amistades.",
                 "período sensible: evita decisiones afectivas importantes hasta fin de mes.", "las emociones pesan más de lo habitual; apóyate en quienes te quieren bien."]},
    "Dinero": {5: ["mes de oportunidades económicas: negociaciones, ascensos o nuevos clientes.", "excelente período para concretar proyectos y cerrar acuerdos.",
                   "tus ingresos y tu reputación profesional se ven favorecidos.", "un mes para sembrar y cosechar: tus esfuerzos se reconocen.",
                   "buen mes para cobrar lo que te deben, negociar honorarios o lanzar una idea.", "los astros favorecen tus finanzas: apunta alto, pero con números claros."],
               4: ["buen mes para ordenar finanzas y avanzar en metas de ahorro.", "el trabajo fluye con buenos resultados; mantén el foco.",
                   "período favorable para capacitarte y mejorar tu posición laboral.", "las gestiones y trámites avanzan sin mayores trabas.",
                   "mes rendidor: tu constancia se traduce en resultados concretos.", "período favorable para ordenar deudas y planificar los próximos meses."],
               3: ["mes estable en lo económico; sigue tu presupuesto y evita lujos impulsivos.", "rutina laboral sin sobresaltos; la constancia será premiada.",
                   "buen momento para revisar deudas y renegociar condiciones.", "planifica con calma: no es mes de apuestas arriesgadas.",
                   "mes de rutina económica: el orden y el presupuesto serán tu mejor inversión.", "sin grandes movimientos; buen momento para ajustar gastos fijos."],
               2: ["algunos gastos imprevistos; mantén un fondo de reserva.", "posibles demoras en pagos o proyectos; paciencia y orden.",
                   "revisa bien los contratos y evita compromisos a largo plazo.", "mes de ajuste: recorta lo superfluo y prioriza lo esencial.",
                   "mes de cuentas apretadas: aplaza lo que no sea urgente.", "los trámites pueden enredarse; ten paciencia y deja respaldo de todo por escrito."],
               1: ["mes para ser muy prudente con el dinero: nada de riesgos.", "tensiones laborales o económicas; deja todo por escrito y busca asesoría.",
                   "posterga compras grandes e inversiones hasta el próximo mes.", "período exigente: protege tu liquidez y evita endeudarte.",
                   "mes para proteger lo que tienes: nada de préstamos ni avales.", "las finanzas piden cautela; revisa cada compromiso antes de firmar."]},
}

ASPECTO = {0: "conjunción", 2: "sextil", 10: "sextil", 3: "cuadratura", 9: "cuadratura", 4: "trígono", 8: "trígono", 6: "oposición"}
VAL = {  # valor del aspecto según la naturaleza del astro
    "benéfico": {"conjunción": 1.5, "trígono": 2.0, "sextil": 1.0, "cuadratura": -0.5, "oposición": -0.5},
    "maléfico": {"conjunción": -0.5, "trígono": 1.5, "sextil": 1.0, "cuadratura": -1.5, "oposición": -1.0},
    "luminar": {"conjunción": 1.5, "trígono": 1.0, "sextil": 0.5, "cuadratura": -0.5, "oposición": -0.5},
    "neutro": {"conjunción": 0.5, "trígono": 1.0, "sextil": 1.0, "cuadratura": -0.5, "oposición": -0.5},
    "luna": {"conjunción": 0.5, "trígono": 1.0, "sextil": 0.5, "cuadratura": -0.5, "oposición": -0.5},
}
NATURALEZA = {"Venus": "benéfico", "Júpiter": "benéfico", "Marte": "maléfico", "Saturno": "maléfico", "Sol": "luminar", "Mercurio": "neutro", "Luna": "luna"}

CASA_CORTA = {1: "identidad", 2: "dinero propio", 3: "comunicación", 4: "hogar", 5: "romance", 6: "rutinas", 7: "pareja",
              8: "finanzas compartidas", 9: "horizontes", 10: "carrera", 11: "amistades", 12: "descanso"}
REGENTE_TRAD = ["Marte", "Venus", "Mercurio", "Luna", "Sol", "Mercurio", "Venus", "Marte", "Júpiter", "Saturno", "Saturno", "Júpiter"]
DIA_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
REGENTE_DIA = ["Luna", "Marte", "Mercurio", "Júpiter", "Venus", "Saturno", "Sol"]   # date.weekday(): 0 = lunes
CALDEO = ["Saturno", "Júpiter", "Marte", "Sol", "Venus", "Mercurio", "Luna"]          # orden de las horas planetarias
# amistades planetarias naturales de la tradición clásica (Parashara): cómo mira el regente del signo al regente del día
AMIGOS = {"Sol": ("Luna", "Marte", "Júpiter"), "Luna": ("Sol", "Mercurio"), "Marte": ("Sol", "Luna", "Júpiter"), "Mercurio": ("Sol", "Venus"),
          "Júpiter": ("Sol", "Luna", "Marte"), "Venus": ("Mercurio", "Saturno"), "Saturno": ("Mercurio", "Venus")}
ENEMIGOS = {"Sol": ("Venus", "Saturno"), "Luna": (), "Marte": ("Mercurio",), "Mercurio": ("Luna",), "Júpiter": ("Mercurio", "Venus"),
            "Venus": ("Sol", "Luna"), "Saturno": ("Sol", "Luna", "Marte")}
AREA_DIA = {"Sol": "Salud", "Marte": "Salud", "Luna": "Amor", "Venus": "Amor", "Mercurio": "Dinero", "Júpiter": "Dinero", "Saturno": "Dinero"}
# la Luna por casa solar (su aspecto al signo va implícito: 1 conjunción, 3/11 sextil, 4/10 cuadratura, 5/9 trígono, 7 oposición)
# (es el factor diario principal: pesa más que los aspectos de la Luna, que son iguales para los 12 signos)
LUNA_CASA = {1: {"Salud": 1.3, "Amor": 0.6, "Dinero": 0.3}, 2: {"Dinero": 1.3, "Salud": 0.3}, 3: {"Dinero": 0.6, "Amor": 0.5},
             4: {"Amor": 0.8, "Salud": -0.5, "Dinero": -0.3}, 5: {"Amor": 1.6, "Salud": 0.6}, 6: {"Salud": 0.8, "Dinero": 0.5},
             7: {"Amor": 1.0, "Salud": -0.6}, 8: {"Dinero": 0.5, "Salud": -0.5, "Amor": 0.3}, 9: {"Salud": 0.8, "Dinero": 0.5, "Amor": 0.3},
             10: {"Dinero": 1.3, "Salud": -0.5}, 11: {"Dinero": 0.8, "Amor": 0.8}, 12: {"Salud": -0.5, "Amor": -0.8, "Dinero": -0.6}}
# la fase lunar (nombre para el texto, efecto por área)
FASE = {"Luna nueva": ("la Luna nueva", {"Dinero": 0.5, "Salud": -0.2}), "Luna creciente": ("la Luna creciente", {"Dinero": 0.3, "Salud": 0.2}),
        "Cuarto creciente": ("el cuarto creciente", {"Dinero": 0.3, "Amor": -0.2}), "Gibosa creciente": ("la Luna creciente", {"Salud": 0.3, "Amor": 0.2}),
        "Luna llena": ("la Luna llena", {"Amor": 0.3, "Salud": -0.3}), "Gibosa menguante": ("la Luna menguante", {"Amor": 0.2, "Dinero": 0.2}),
        "Cuarto menguante": ("el cuarto menguante", {"Salud": 0.2, "Dinero": -0.2}), "Luna menguante": ("la Luna menguante", {"Salud": 0.3, "Dinero": -0.3})}
# aspectos exactos de la Luna con cada astro: a qué áreas toca y con qué peso
LUNA_PLANETA = {"Venus": (("Amor", 0.6), ("Dinero", 0.25)), "Marte": (("Salud", 0.55), ("Amor", 0.25)), "Júpiter": (("Dinero", 0.6), ("Salud", 0.25)),
                "Saturno": (("Salud", 0.35), ("Dinero", 0.35)), "Mercurio": (("Dinero", 0.5), ("Amor", 0.1)), "Sol": (("Salud", 0.5),)}
ASP_GRADOS = ((0, "conjunción"), (60, "sextil"), (90, "cuadratura"), (120, "trígono"), (180, "oposición"))
TOPE_GLOBAL = 0.5
LENTOS = ("Mercurio", "Venus", "Marte", "Júpiter", "Saturno")
RETRO_EFECTO = {"Mercurio": ("Dinero", -0.6), "Venus": ("Amor", -0.6), "Marte": ("Salud", -0.5), "Júpiter": ("Dinero", -0.2), "Saturno": ("Salud", -0.15)}
SOL_CASA = {1: ("Salud", 0.8), 5: ("Amor", 0.5), 7: ("Amor", 0.4), 6: ("Salud", 0.3), 12: ("Salud", -0.4),
            2: ("Dinero", 0.6), 10: ("Dinero", 0.6), 11: ("Dinero", 0.6), 8: ("Dinero", 0.2)}


def _art(k):
    return "el Sol" if k == "Sol" else "la Luna" if k == "Luna" else k


def _a(k):
    return "al Sol" if k == "Sol" else "a la Luna" if k == "Luna" else f"a {k}"


def _de(k):
    return "del Sol" if k == "Sol" else "de la Luna" if k == "Luna" else f"de {k}"


def reducir(n):
    while n > 9 and n not in (11, 22):
        n = sum(int(c) for c in str(n))
    return n


def vibracion(i):
    if not (isinstance(i, int) and not isinstance(i, bool) and 0 <= i <= 11):
        raise ValueError("índice de signo 0-11")
    return reducir((i + 1) + SIGNOS[i]["nreg"])


def _elegir(lista, *clave):
    h = int(hashlib.sha256("|".join(map(str, clave)).encode()).hexdigest(), 16)   # elección determinística de frase
    return lista[h % len(lista)]


CORTES_MES = (2.2, 1.0, -0.2, -1.4)   # puntaje mínimo para 5, 4, 3 y 2 estrellas
CORTES_DIA = (1.4, 0.7, 0.0, -0.5)   # el diario suma factores más chicos; 0 separa lo favorable de lo desfavorable


def _nivel(p, cortes=CORTES_MES):
    c5, c4, c3, c2 = cortes
    return 5 if p >= c5 else 4 if p >= c4 else 3 if p >= c3 else 2 if p >= c2 else 1


# ------------------------------------------------------------------ HOY: solo factores rápidos
def _aspectos_luna(fecha, tz):
    """Aspectos de la Luna (por longitud, orbe 6°) con el Sol y los planetas entre las 08:00 y las 22:00.
    Devuelve {astro: (aspecto, orbe mínimo)}. Con el Sol solo cuentan sextil y trígono: conjunción,
    cuadratura y oposición Sol-Luna son la fase lunar (nueva, cuartos, llena), que se cuenta aparte."""
    t0 = dt.datetime(fecha.year, fecha.month, fecha.day, 8, 0, tzinfo=tz)
    L = [astros.longitudes(t0 + dt.timedelta(hours=3.5 * k)) for k in range(5)]   # 08:00, 11:30, 15:00, 18:30, 22:00
    out = {}
    for p in ("Sol", "Mercurio", "Venus", "Marte", "Júpiter", "Saturno"):
        mejor = None
        for lon in L:
            sep = abs((lon["Luna"] - lon[p] + 540) % 360 - 180)
            for g, nombre in ASP_GRADOS:
                if p == "Sol" and nombre not in ("sextil", "trígono"):
                    continue
                orbe = abs(sep - g)
                if orbe <= 6 and (mejor is None or orbe < mejor[1]):
                    mejor = (nombre, round(orbe, 2))
        if mejor:
            out[p] = mejor
    return out


def _factores_dia(s, hoy, aspectos, wd):
    """(área, aporte, causa) del signo s con los factores que cambian de un día a otro."""
    S = astros.SIGNOS_ORDEN
    sl = hoy["astros"]["Luna"]["signo"]
    h = (sl - s) % 12 + 1
    asp = ASPECTO.get((sl - s) % 12)
    reg = REGENTE_TRAD[s]

    def luna_txt(area, v):   # el mismo hecho lunar, dicho distinto en cada área
        if h == 1:
            return {"Salud": "la Luna en tu signo", "Amor": f"la Luna en {S[sl]}, tu propio signo", "Dinero": "el paso de la Luna por tu signo"}[area]
        if asp and v and (v > 0) == (asp in ("trígono", "sextil")):   # el aspecto se nombra solo si va en el mismo sentido
            art = "el" if asp in ("trígono", "sextil") else "la"
            return {"Salud": f"la Luna en {asp} desde {S[sl]}", "Amor": f"la Luna en {S[sl]}, en {asp} a tu signo",
                    "Dinero": f"{art} {asp} de la Luna desde {S[sl]}"}[area]
        return {"Salud": f"la Luna en {S[sl]}, tu casa {h} ({CASA_CORTA[h]})", "Amor": f"la Luna recorriendo tu casa {h} ({CASA_CORTA[h]})",
                "Dinero": f"el paso de la Luna por tu casa {h} ({CASA_CORTA[h]})"}[area]
    F = [(area, 0.0, luna_txt(area, 0), "luna") for area in ("Salud", "Amor", "Dinero")]   # siempre hay una causa diaria que citar
    for area, v in LUNA_CASA[h].items():
        F.append((area, v, luna_txt(area, v), "luna"))
    for p, (nombre, orbe) in aspectos.items():
        tuyo = p == reg
        for k, (area, w) in enumerate(LUNA_PLANETA[p]):
            art = "el" if nombre in ("trígono", "sextil") else "la"
            c = (f"la Luna en conjunción con {_art(p)}" if nombre == "conjunción" else f"la Luna en {nombre} {_a(p)}") if k == 0 \
                else f"{art} {nombre} de la Luna con {_art(p)}"
            v = VAL[NATURALEZA[p]][nombre] * w * (1 - orbe / 12) * (1.3 if tuyo else 1.0)
            F.append((area, v, c + (", tu regente" if tuyo else ""), "asp-" + p))
    nombre_fase, efectos = FASE[hoy["fase"]]
    for area, v in efectos.items():
        F.append((area, v, f"{nombre_fase} en tu casa {h}", "fase"))
    # aspectos de la Luna y fase son iguales para los 12 signos: su suma por área se limita a ±TOPE_GLOBAL para
    # que manden los factores propios de cada signo (casa de la Luna, regente del día, número personal)
    for area in ("Salud", "Amor", "Dinero"):
        idx = [k for k, f in enumerate(F) if f[0] == area and f[3] != "luna"]
        tot = sum(F[k][1] for k in idx)
        if abs(tot) > TOPE_GLOBAL:
            for k in idx:
                F[k] = (F[k][0], F[k][1] * TOPE_GLOBAL / abs(tot)) + F[k][2:]
    R, dia = REGENTE_DIA[wd], DIA_SEMANA[wd]
    if R == reg:
        F.append((AREA_DIA[R], 0.9, f"{_art(R)} como regente de este {dia} y de tu signo", "regente"))
    elif R in AMIGOS[reg]:
        F.append((AREA_DIA[R], 0.5, f"{_art(R)} como regente de este {dia}, afín {_a(reg)}, tu regente", "regente"))
    elif R in ENEMIGOS[reg]:
        F.append((AREA_DIA[R], -0.5, f"{_art(R)} como regente de este {dia}, poco afín {_a(reg)}, tu regente", "regente"))
    return F


# ------------------------------------------------------------------ EL MES: solo factores lentos
@functools.lru_cache(maxsize=24)
def _cielo_mes(anio, mes, tz):
    """Cielo lento del mes, calculado solo con (año, mes): idéntico cualquier día del mes.
    Muestras de los días 1, 11 y 21 a las 08:00; ingresos y estaciones (retrógrado/directo) con su día local;
    tramos retrógrados dentro del mes; Lunas nueva y llena."""
    utc = dt.timezone.utc
    nd = calendar.monthrange(anio, mes)[1]
    muestras = tuple(astros.estado(dt.datetime(anio, mes, d, 8, 0, tzinfo=tz)) for d in (1, 11, 21))
    base = dt.datetime(anio, mes, 1, 12, 0, tzinfo=tz).astimezone(utc)
    ts = [base + dt.timedelta(days=k) for k in range(-1, nd + 1)]   # mediodía del día 0 (último del mes anterior) al día nd+1
    L = [astros.longitudes(t) for t in ts]
    eventos, retro = [], {}

    def bisecar(a, b, igual):   # instante del cambio entre a y b (al par de minutos)
        while b - a > dt.timedelta(minutes=2):
            m = a + (b - a) / 2
            a, b = (m, b) if igual(m) else (a, m)
        return b.astimezone(tz)

    def vel(p, t):   # movimiento diario aparente (°/día; negativo = retrógrado)
        return 2 * ((astros.longitudes(t + dt.timedelta(hours=6))[p] - astros.longitudes(t - dt.timedelta(hours=6))[p] + 540) % 360 - 180)

    for p in ("Sol",) + LENTOS:
        for k in range(len(ts) - 1):
            s0, s1 = astros.signo_de(L[k][p]), astros.signo_de(L[k + 1][p])
            if s0 != s1:
                t = bisecar(ts[k], ts[k + 1], lambda m: astros.signo_de(astros.longitudes(m)[p]) == s0)
                if (t.year, t.month) == (anio, mes):
                    eventos.append({"tipo": "ingreso", "planeta": p, "dia": t.day, "desde": s0, "signo": s1,
                                    "retro": ((L[k + 1][p] - L[k][p] + 540) % 360 - 180) < 0})
        if p == "Sol":
            continue
        V = [vel(p, t) for t in ts]
        est = []
        for k in range(len(ts) - 1):
            if (V[k] < 0) != (V[k + 1] < 0):
                t = bisecar(ts[k], ts[k + 1], lambda m: (vel(p, m) < 0) == (V[k] < 0))
                if (t.year, t.month) == (anio, mes):
                    est.append({"tipo": "retro" if V[k] > 0 else "directo", "planeta": p, "dia": t.day,
                                "signo": astros.signo_de(astros.longitudes(t)[p])})
        eventos += est
        tramos, ini = [], (1 if V[1] < 0 else None)   # V[1] = mediodía del día 1
        for ev in est:
            if ev["tipo"] == "retro":
                ini = ev["dia"]
            elif ini is not None:
                tramos.append((ini, ev["dia"]))
                ini = None
        if ini is not None:
            tramos.append((ini, nd))
        retro[p] = tuple((a, b, astros.signo_de(L[(a + b) // 2][p])) for a, b in tramos)
    eventos.sort(key=lambda ev: (ev["dia"], ev["tipo"] != "ingreso"))
    return {"nd": nd, "muestras": muestras, "eventos": tuple(eventos), "retro": retro, "lunas": astros.lunaciones(anio, mes, tz)}


def _factores_mes(s, cm):
    """(área, aporte, causa) del signo s con los factores lentos del mes."""
    S = astros.SIGNOS_ORDEN
    M = cm["muestras"]
    casa = lambda sg: (sg - s) % 12 + 1
    ing = [ev for ev in cm["eventos"] if ev["tipo"] == "ingreso"]

    def tramo(p, sg):   # cuándo está el astro en ese signo durante el mes
        ent = [ev["dia"] for ev in ing if ev["planeta"] == p and ev["signo"] == sg]
        sal = [ev["dia"] for ev in ing if ev["planeta"] == p and ev["desde"] == sg]
        if ent and sal:
            return f" hasta el {sal[0]} y desde el {ent[-1]}" if sal[0] < ent[0] else f" del {ent[0]} al {sal[-1]}"
        return f" a partir del {ent[0]}" if ent else f" hasta el {sal[0]}" if sal else ""

    F = []
    pesos = {"Amor": (("Venus", 1.6), ("Marte", 0.6)), "Dinero": (("Júpiter", 1.5), ("Saturno", 0.8), ("Mercurio", 0.6), ("Venus", 0.4)),
             "Salud": (("Marte", 1.4), ("Saturno", 1.0))}
    for area, lista in pesos.items():
        for p, w in lista:
            vals = []
            for est in M:
                sg = est["astros"][p]["signo"]
                a = ASPECTO.get((sg - s) % 12)
                vals.append((VAL[NATURALEZA[p]].get(a, 0.0) if a else 0.0, sg, a))
            v = sum(x[0] for x in vals) / len(vals) * w
            cand = [x for x in vals if x[0] and (x[0] > 0) == (v > 0)]
            if abs(v) >= 0.05 and cand:
                _, sg, a = max(cand, key=lambda x: abs(x[0]))
                F.append((area, v, (f"{p} en tu signo" if a == "conjunción" else f"{p} en {a} desde {S[sg]}") + tramo(p, sg)))
    for p, area, casas, val in (("Venus", "Amor", (5, 7), 0.8), ("Júpiter", "Dinero", (2, 10, 11), 0.8), ("Saturno", "Salud", (6, 12), -0.4)):
        hs = [casa(est["astros"][p]["signo"]) for est in M if casa(est["astros"][p]["signo"]) in casas]
        if hs:
            F.append((area, val * len(hs) / len(M), f"{p} en tu casa {hs[0]} ({CASA_CORTA[hs[0]]})" + tramo(p, (s + hs[0] - 1) % 12)))
    hs = [casa(est["astros"]["Sol"]["signo"]) for est in M]
    for h in sorted(set(hs), key=hs.index):
        if h in SOL_CASA:
            area, val = SOL_CASA[h]
            F.append((area, val * hs.count(h) / len(hs), f"el Sol en tu casa {h} ({CASA_CORTA[h]})" + tramo("Sol", (s + h - 1) % 12)))
    h0 = max(hs, key=hs.count)
    F += [(area, 0.0, f"el Sol en tu casa {h0} ({CASA_CORTA[h0]})" + tramo("Sol", (s + h0 - 1) % 12)) for area in ("Salud", "Amor", "Dinero")]
    for p, tramos in cm["retro"].items():
        area, val = RETRO_EFECTO[p]
        for d1, d2, sg in tramos:
            cuando = ("todo el mes" if (d1, d2) == (1, cm["nd"]) else f"desde el {d1}" if d2 == cm["nd"] else
                      f"hasta el {d2}" if d1 == 1 else f"del {d1} al {d2}")
            F.append((area, val * (d2 - d1 + 1) / cm["nd"], f"{p} retrógrado en tu casa {casa(sg)} {cuando}"))
    for lu in cm["lunas"]:
        h, dd = casa(lu["signo"]), int(lu["fecha"][8:10])
        txt = f"la {lu['tipo']} del {dd} en tu casa {h}"
        if h in (5, 7):
            F.append(("Amor", 0.6, txt))
        if h in (2, 8, 10):
            F.append(("Dinero", 0.5, txt))
        if h in (1, 6):
            F.append(("Salud", 0.3, txt))
    return F


def _claves_mes(s, cm):
    """Lunaciones del mes y los 2-3 hitos más relevantes para el signo (máximo 5 líneas), en orden de fecha."""
    S = astros.SIGNOS_ORDEN
    casa = lambda sg: (sg - s) % 12 + 1
    filas = []
    for lu in cm["lunas"]:
        h, dd = casa(lu["signo"]), int(lu["fecha"][8:10])
        filas.append((dd, 0, f"{lu['tipo']} del {dd} en {S[lu['signo']]}, tu casa {h}: {CASAS[h]}."))
    hitos = []
    for ev in cm["eventos"]:
        p, h, d = ev["planeta"], casa(ev["signo"]), ev["dia"]
        if ev["tipo"] == "ingreso":
            peso = {"Júpiter": 10, "Saturno": 10, "Sol": 7, "Venus": 5, "Marte": 5, "Mercurio": 4}[p]
            txt = f"{p} retrógrado vuelve a {S[ev['signo']]} el {d}" if ev["retro"] else f"{_art(p)[0].upper() + _art(p)[1:]} entra en {S[ev['signo']]} el {d}"
        else:
            peso = 8 if p in ("Mercurio", "Venus", "Marte") else 6
            txt = (f"{p} comienza su retrogradación el {d} en {S[ev['signo']]}" if ev["tipo"] == "retro"
                   else f"{p} retoma la marcha directa el {d} en {S[ev['signo']]}")
        peso += (2 if h in (1, 4, 7, 10) else 0) + (3 if p == REGENTE_TRAD[s] else 0)
        hitos.append((peso, d, f"{txt}, tu casa {h}: {CASAS[h]}."))
    elegidos = sorted(hitos, key=lambda x: (-x[0], x[1]))[:max(0, min(3, 5 - len(filas)))]
    filas += [(d, 1, t) for _, d, t in elegidos]
    return [t for _, _, t in sorted(filas)]


# ------------------------------------------------------------------ hora planetaria (orto y ocaso reales de Santiago)
LAT_SCL, LON_SCL = -33.45, -70.67


def _orto_ocaso_propio(fecha, lat=LAT_SCL, lon=LON_SCL):
    """Respaldo: orto y ocaso (UTC) buscando cuándo el Sol de astros.py cruza -0,833° de altura."""
    def altura(t):
        d = astros._dia(t)
        ls = math.radians(astros.longitudes(t)["Sol"])
        eps = math.radians(23.4393 - 3.563e-7 * d)
        ra = math.atan2(math.cos(eps) * math.sin(ls), math.cos(ls))
        dec = math.asin(math.sin(eps) * math.sin(ls))
        lst = math.radians((280.46061837 + 360.98564736629 * (d - 1.5) + lon) % 360)   # tiempo sidéreo local
        la = math.radians(lat)
        return math.degrees(math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(lst - ra)))

    def cruce(a, b, sube):
        for _ in range(22):
            m = a + (b - a) / 2
            a, b = (a, m) if (altura(m) > -0.833) == sube else (m, b)
        return b
    mediodia = dt.datetime(fecha.year, fecha.month, fecha.day, 12, tzinfo=dt.timezone.utc) - dt.timedelta(hours=lon / 15)
    return cruce(mediodia - dt.timedelta(hours=12), mediodia, True), cruce(mediodia, mediodia + dt.timedelta(hours=12), False)


def _orto_ocaso(fecha, tz):
    """Orto y ocaso de Santiago como instantes UTC: cálculo NOAA del boletín (secciones_v38.sol) o, si falla, el propio."""
    try:
        import secciones_v38
        s = secciones_v38.sol(fecha, LAT_SCL, LON_SCL, "America/Santiago")
        par = []
        for k in ("amanecer", "ocaso"):
            hh, mm = map(int, s[k].split(":"))
            par.append(dt.datetime(fecha.year, fecha.month, fecha.day, hh, mm, tzinfo=tz).astimezone(dt.timezone.utc))
        return tuple(par)
    except Exception:
        return _orto_ocaso_propio(fecha)


def _hora_planetaria(fecha, planeta, tz, orto_ocaso=None):
    """Primera hora planetaria de `planeta` que cabe completa entre las 08:00 y las 22:00 de `fecha`.
    Horas desiguales: el día (orto→ocaso) y la noche (ocaso→orto siguiente) se dividen en 12 partes;
    orden caldeo; la primera hora tras el orto la rige el regente del día. Devuelve ("HH:MM", "HH:MM") o None."""
    oo = orto_ocaso or (lambda f: _orto_ocaso(f, tz))
    try:
        ayer, man = fecha - dt.timedelta(days=1), fecha + dt.timedelta(days=1)
        (_, c0), (o1, c1), (o2, _) = oo(ayer), oo(fecha), oo(man)
        hoy_r, ayer_r = REGENTE_DIA[fecha.weekday()], REGENTE_DIA[ayer.weekday()]
        loc = lambda t: (t + dt.timedelta(seconds=30)).astimezone(tz)   # redondeo al minuto
        for a, b, reg, desde in ((c0, o1, ayer_r, 12), (o1, c1, hoy_r, 0), (c1, o2, hoy_r, 12)):
            paso = (b - a) / 12
            for k in range(12):
                if CALDEO[(CALDEO.index(reg) + desde + k) % 7] != planeta:
                    continue
                i, f = loc(a + k * paso), loc(a + (k + 1) * paso)
                if i.date() == fecha == f.date() and (i.hour, i.minute) >= (8, 0) and (f.hour, f.minute) <= (22, 0):
                    return i.strftime("%H:%M"), f.strftime("%H:%M")
    except Exception:
        pass
    return None


def _numero_aporte(n):
    return {2: [("Amor", 0.4)], 6: [("Amor", 0.4)], 1: [("Dinero", 0.4)], 8: [("Dinero", 0.4)], 22: [("Dinero", 0.4)],
            3: [("Amor", 0.2), ("Dinero", 0.2)], 5: [("Amor", 0.2), ("Dinero", 0.2)],
            4: [("Salud", 0.3)], 7: [("Salud", 0.3)], 9: [("Salud", 0.3)], 11: [("Salud", 0.3)]}.get(n, [])


def _areas(F, num, banco, *clave, giro=0, usados=None, precisar=None, cortes=CORTES_MES, citas=None, max_citas=3):
    """Estrellas y texto de cada área. `giro` rota la frase (no se repite al día siguiente); `usados` evita que dos
    signos reciban la misma frase completa; `precisar(causa)` da una variante más específica si se agotan las frases."""
    out, vistos = {}, set()
    fuente = lambda f: f[3] if len(f) > 3 else f[2]
    for area in ("Salud", "Amor", "Dinero"):
        fs = [f for f in F if f[0] == area]
        p = sum(f[1] for f in fs) + sum(v for a, v in _numero_aporte(num) if a == area)
        n = _nivel(p, cortes)
        # la causa citada debe ir en el mismo sentido que el resultado (favorable o desfavorable); con 3 estrellas, la de más peso
        grupo = fs if n == 3 else ([f for f in fs if (f[1] >= 0) == (p >= 0)] or fs)
        # al citar la causa se prefieren los factores propios del signo (casa de la Luna, regente del día): los aspectos
        # de la Luna y la fase son iguales para los 12 signos y, citados siempre, harían que muchos signos digan lo mismo
        global_ = lambda f: len(f) > 3 and str(f[3]).startswith(("asp-", "fase")) and "tu regente" not in str(f[2])
        orden = sorted(grupo, key=lambda f: -abs(f[1]) * (0.55 if global_(f) else 1.0))
        principal = None
        if orden:   # si otra área del signo ya citó ese mismo astro, se prefiere otro factor de peso parecido (más variedad)
            # una misma causa común a todos los signos se cita como máximo en `max_citas` signos por día y área
            libres = [f for f in orden if citas is None or citas[area].get(f[2], 0) < max_citas] or orden
            el = next((f for f in libres if fuente(f) not in vistos and abs(f[1]) >= 0.6 * abs(libres[0][1])), libres[0])
            if citas is not None:
                citas[area][el[2]] = citas[area].get(el[2], 0) + 1
            principal = el[2]
            vistos.add(fuente(el))
        lista = banco[area][n]
        i0 = int(hashlib.sha256("|".join(map(str, clave + (area,))).encode()).hexdigest(), 16) + giro
        causas = [principal] + ([precisar(principal)] if precisar and principal else [])
        opciones = [(c, f"Con {c}, {lista[(i0 + k) % len(lista)]}" if c else f"Con el cielo en calma para tu signo, {lista[(i0 + k) % len(lista)]}")
                    for c in causas for k in range(len(lista))]
        opciones = [(c, t[0].upper() + t[1:]) for c, t in opciones]
        causa, texto = next((o for o in opciones if usados is None or o[1] not in usados[area]), opciones[0])
        if usados is not None:
            usados[area].add(texto)
        out[area] = {"estrellas": n, "puntaje": round(p, 2), "texto": texto, "causa": causa}
    return out


def _zona():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/Santiago")
    except Exception:
        return dt.timezone(dt.timedelta(hours=-3))


def calcular(fecha, tz=None):
    """Horóscopo completo del día `fecha` (date). Devuelve un dict listo para el boletín."""
    if not isinstance(fecha, dt.date) or not 1900 <= fecha.year <= 2200:
        raise ValueError("fecha debe ser una fecha (date) entre 1900 y 2200")
    if isinstance(fecha, dt.datetime):
        fecha = fecha.date()
    tz = _zona()
    hoy = astros.estado(dt.datetime(fecha.year, fecha.month, fecha.day, 8, 0, tzinfo=tz))
    aspectos = _aspectos_luna(fecha, tz)
    # Horóscopo MENSUAL: depende solo de (año, mes) → idéntico todos los días del mes, sin archivos guardados.
    cm = _cielo_mes(fecha.year, fecha.month, tz)
    S = astros.SIGNOS_ORDEN
    wd = fecha.weekday()
    nu_dia = reducir(sum(int(c) for c in fecha.strftime("%Y%m%d")))
    nu_mes = reducir(sum(int(c) for c in fecha.strftime("%Y%m")))
    sl = hoy["astros"]["Luna"]["signo"]
    oo_cache = {}
    oo = lambda f: oo_cache.get(f) or oo_cache.setdefault(f, _orto_ocaso(f, tz))
    usados_d = {a: set() for a in ("Salud", "Amor", "Dinero")}
    usados_m = {a: set() for a in ("Salud", "Amor", "Dinero")}
    citas_d = {a: {} for a in ("Salud", "Amor", "Dinero")}
    signos = []
    for i, sg in enumerate(SIGNOS):
        h = (sl - i) % 12 + 1
        nd = reducir(nu_dia + vibracion(i))
        nm = reducir(nu_mes + vibracion(i))
        dia = _areas(_factores_dia(i, hoy, aspectos, wd), nd, DIA, i, "dia", giro=fecha.toordinal(), usados=usados_d, cortes=CORTES_DIA, citas=citas_d,
                     precisar=lambda c, h=h: f"{c}, con la Luna en tu casa {h}" if "casa" not in c else f"{c}, en este {DIA_SEMANA[wd]}")
        mes = _areas(_factores_mes(i, cm), nm, MES, i, "mes", giro=fecha.year * 12 + fecha.month, usados=usados_m,
                     precisar=lambda c: f"{c} este mes")
        reg = REGENTE_TRAD[i]
        hp = _hora_planetaria(fecha, reg, tz, oo)
        foco = f"La Luna en {S[sl]} pasa por tu casa {h}: {CASAS[h]}"
        foco += f" · Tu hora planetaria: {hp[0]}–{hp[1]} (hora {_de(reg)}, tu regente)" if hp else "."
        destacada = DESTACADA[h][(fecha.toordinal() + int(hashlib.sha256(f"frase|{i}".encode()).hexdigest(), 16)) % len(DESTACADA[h])]
        signos.append(dict(sg, indice=i, destacada=destacada, foco=foco, regente_tradicional=reg,
                           hora_planetaria={"inicio": hp[0], "fin": hp[1], "planeta": reg} if hp else None,
                           dia=dia, mes=mes, num_dia=nd, num_mes=nm, sig_dia=NUMEROS[nd], sig_mes=NUMEROS[nm], claves_mes=_claves_mes(i, cm)))
    cielo = [(k, S[v["signo"]], v["grado"], v["retro"]) for k, v in hoy["astros"].items()]
    return {"fecha": fecha.isoformat(), "mes_nombre": MESES[fecha.month - 1], "calculo_mensual": f"1 de {MESES[fecha.month - 1]} de {fecha.year}", "fase": hoy["fase"], "cielo": cielo,
            "dia_semana": DIA_SEMANA[wd], "regente_dia": REGENTE_DIA[wd], "aspectos_luna": {k: v[0] for k, v in aspectos.items()},
            "num_universal_dia": nu_dia, "num_universal_mes": nu_mes, "lunaciones": [dict(x) for x in cm["lunas"]], "signos": signos}


# ------------------------------------------------------------------ dibujo de cada signo (medallón SVG)
def medallon(i, tam=64):
    if not (isinstance(i, int) and not isinstance(i, bool) and 0 <= i <= 11):
        raise ValueError("índice de signo 0-11")
    tam = tam if isinstance(tam, (int, float)) and not isinstance(tam, bool) and 8 <= tam <= 512 else 64
    path, (x0, y0, x1, y1) = GLIFOS[i]
    color = COLOR_ELEMENTO[SIGNOS[i]["elemento"]]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    esc = 30.0 / max(x1 - x0, y1 - y0)
    return (f'<svg class="medallon" width="{tam}" height="{tam}" viewBox="0 0 64 64" role="img" aria-label="Símbolo de {SIGNOS[i]["nombre"]}">'
            f'<circle cx="32" cy="32" r="30" fill="{color}"/><circle cx="32" cy="32" r="30" fill="none" stroke="#D9AE52" stroke-width="3"/>'
            f'<circle cx="32" cy="32" r="25.5" fill="none" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="1"/>'
            f'<path fill="#FFFFFF" transform="translate(32 32) scale({esc:.5f} {-esc:.5f}) translate({-cx:.1f} {-cy:.1f})" d="{path}"/></svg>')


def _estrellas(n):
    return f'<span class="estr" aria-label="{n} de 5">{"★" * n}<span class="apag">{"★" * (5 - n)}</span></span>'


def html_seccion(h):
    if not isinstance(h, dict) or not h.get("signos"):
        return '<p class="vacio">Horóscopo no disponible hoy.</p>'
    cielo = " · ".join(f"{('el ' if k == 'Sol' else 'la ' if k == 'Luna' else '')}{k} en {s}{' (retrógrado)' if r else ''}" for k, s, g, r in h["cielo"])
    rige = f" Hoy {h['dia_semana']}, rige {_art(h['regente_dia'])}." if h.get("regente_dia") and h.get("dia_semana") else ""
    asl = h.get("aspectos_luna") or {}
    if asl:
        rige += " La Luna forma " + ", ".join(f"{a} con {_art(p)}" for p, a in asl.items()) + "."
    mes = h["mes_nombre"]
    tarjetas = []
    for s in h["signos"]:
        def bloque(datos, nivel, num, sig, extra=""):
            return (f'<div class="h-{nivel}">'
                    + "".join(f'<p class="area"><b>{a}</b> {_estrellas(v["estrellas"])}<br>{e(v["texto"])}</p>' for a, v in datos.items())
                    + f'<p class="numero"><b>Número {"del día" if nivel == "hoy" else "del mes"}: {num}</b> · {e(sig)}</p>{extra}</div>')
        extra_mes = "".join(f'<p class="clave">{e(c)}</p>' for c in s["claves_mes"])
        tarjetas.append(
            f'<article class="signo" id="signo-{s["indice"]}">'
            f'<header>{medallon(s["indice"])}<div><h3>{e(s["nombre"])}</h3><p class="sub">{e(s["fechas"])} · {e(s["elemento"])} · rige {e(s["regente"])}</p></div></header>'
            f'<p class="destacada">«{e(s["destacada"])}»</p>'
            f'<p class="foco">{e(s["foco"])}</p>'
            f'<p class="etq h-hoy">Hoy</p>{bloque(s["dia"], "hoy", s["num_dia"], s["sig_dia"])}'
            f'<p class="etq h-mes">Tu {e(mes)} · calculado el 1 de {e(mes)}</p>{bloque(s["mes"], "mes", s["num_mes"], s["sig_mes"], extra_mes)}'
            f'<blockquote class="estrofa">{"<br>".join(e(x) for x in s["estrofa"])}</blockquote>'
            f'<p class="fd"><b>Fortalezas:</b> {e(s["fortalezas"])} · <b>Debilidades:</b> {e(s["debilidades"])}</p></article>')
    return (f'<div class="horo" data-vista="hoy">'
            f'<p class="sub">El cielo de hoy (08:00, Santiago): {e(cielo)}. Fase: {e(h["fase"])}.{e(rige)} Número universal del día: {h["num_universal_dia"]}; del mes: {h["num_universal_mes"]}.</p>'
            f'<div class="monedas vista-horo"><button type="button" class="moneda horo-btn" data-v="hoy" aria-pressed="true"><span class="mn">Horóscopo de hoy</span></button>'
            f'<button type="button" class="moneda horo-btn" data-v="mes" aria-pressed="false"><span class="mn">Horóscopo de {e(mes)}</span></button></div>'
            f'<div class="signos">{"".join(tarjetas)}</div>'
            '<p class="fuente">Sección de entretenimiento. Se calcula con las posiciones reales de los astros '
            '(efemérides propias, método de casas solares y aspectos), horas planetarias con el orto y el ocaso de Santiago y numerología '
            'pitagórica: el horóscopo de hoy usa la Luna, su fase y el regente del día; el del mes, los planetas lentos, sus ingresos, '
            'retrogradaciones y lunaciones. Se combinan técnicas de Astrología, Numerología y Fases Lunares.</p></div>')


CSS = """
.horo .signos{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin-top:10px}
.signo{background:var(--card);border:1px solid var(--linea);border-radius:14px;padding:14px 16px;break-inside:avoid;page-break-inside:avoid}
.signo header{display:flex;gap:12px;align-items:center}.signo h3{margin:0;font:700 21px var(--serif);color:var(--tinta)}
.signo .medallon{flex:0 0 auto;filter:drop-shadow(0 2px 4px rgba(11,31,58,.25))}
.signo .destacada{font:italic 600 17px var(--serif);color:var(--oro-texto,#8A6416);margin:10px 0 4px}
.signo .foco{font-size:14px;color:var(--gris);margin:0 0 8px}
.signo .etq{display:inline-block;font-size:12px;letter-spacing:.6px;text-transform:uppercase;background:var(--tinta);color:var(--papel);border-radius:999px;padding:2px 10px;margin:6px 0 2px}
.signo .area{margin:6px 0;font-size:15px;line-height:1.45}.signo .numero{margin:8px 0 4px;font-size:14px}
.signo .clave{margin:2px 0;font-size:13px;color:var(--gris)}
.estr{color:var(--oro-texto,var(--oro));letter-spacing:1px;margin-left:4px}.estr .apag{color:var(--linea)}
.estrofa{margin:10px 0 6px;padding:8px 12px;border-left:3px solid var(--oro);font:italic 15px/1.5 var(--serif);color:var(--tinta2)}
.signo .fd{font-size:13px;color:var(--gris);margin:4px 0 0}
.vista-horo{grid-template-columns:repeat(2,minmax(0,1fr));max-width:520px}
.horo[data-vista=hoy] .h-mes{display:none}.horo[data-vista=mes] .h-hoy{display:none}
@media print{.horo .h-mes,.horo .h-hoy{display:block!important}.horo p.etq{display:inline-block!important}.vista-horo{display:none}.horo .signos{grid-template-columns:1fr 1fr}}
"""

JS = r"""
document.querySelectorAll('.horo-btn').forEach(b=>b.addEventListener('click',()=>{const h=b.closest('.horo');h.dataset.vista=b.dataset.v;
 h.querySelectorAll('.horo-btn').forEach(x=>x.setAttribute('aria-pressed',x===b));}));
"""


def md(h):
    if not isinstance(h, dict) or not h.get("signos"):
        return ""
    L = ["", "## Horóscopo (entretenimiento)", ""]
    for s in h["signos"]:
        d = s["dia"]
        L.append(f"- **{s['nombre']}** ({s['fechas']}): «{s['destacada']}» Salud {d['Salud']['estrellas']}/5 · Amor {d['Amor']['estrellas']}/5 · "
                 f"Dinero {d['Dinero']['estrellas']}/5 · número del día {s['num_dia']}, del mes {s['num_mes']}.")
    return "\n".join(L)


# Contornos de los símbolos zodiacales (fuente DejaVu Sans, licencia libre Bitstream Vera/DejaVu), unidades de fuente
GLIFOS = {"0":["M854 0Q854 600 711.0 986.5Q568 1373 399 1373Q270 1373 253.0 1274.5Q236 1176 236 1142Q236 1014 320 886H186Q93 1018 93 1179Q93 1311 174.5 1404.5Q256 1498 402 1498Q774 1498 905 725Q913 676 918 636Q922 676 930 725Q1062 1498 1433 1498Q1580 1498 1661.0 1404.5Q1742 1311 1742 1179Q1742 1018 1649 886H1515Q1600 1014 1600 1143Q1600 1177 1583.0 1275.0Q1566 1373 1436 1373Q1268 1373 1125.0 986.5Q982 600 982 0Z",[93,0,1742,1498]],"1":["M917 860Q770 860 667.0 756.5Q564 653 564.0 506.0Q564 359 667.0 256.0Q770 153 917.0 153.0Q1064 153 1167.5 256.0Q1271 359 1271.0 506.0Q1271 653 1168.5 756.5Q1066 860 917 860ZM917 1010Q1048 1015 1124 1076Q1210 1142 1258.5 1232.0Q1307 1322 1387.5 1409.0Q1468 1496 1653 1496V1388Q1530 1388 1446.5 1232.0Q1363 1076 1232 968Q1211 949 1188 934Q1234 904 1277 863Q1423 714 1423 504Q1423 295 1275.5 147.5Q1128 0 917 0Q709 0 561.0 147.5Q413 295 413 504Q413 714 561 863Q602 905 650 935Q626 949 605 968Q476 1076 390.5 1232.0Q305 1388 183 1388V1496Q368 1496 461.0 1409.0Q554 1322 590.0 1232.0Q626 1142 711 1076Q788 1015 917 1010Z",[183,0,1653,1496]],"2":["M530 1276Q362 1298 192 1350V1498Q539 1408 919.0 1408.0Q1299 1408 1642 1498V1347Q1466 1300 1300 1276V222Q1466 199 1642 152V0Q1299 91 919.0 91.0Q539 91 192 0V148Q362 201 530 222ZM682 234Q798 247 915 247Q915 247 1148 234V1265Q1032 1252 915 1252Q915 1252 682 1265Z",[192,0,1642,1498]],"3":["M1251 241Q1345 241 1411.5 307.5Q1478 374 1478.0 469.0Q1478 564 1412.0 630.0Q1346 696 1251.0 696.0Q1156 696 1090.0 630.0Q1024 564 1024.0 469.0Q1024 374 1090.0 307.5Q1156 241 1251 241ZM1060 64Q748 66 566.0 86.0Q384 106 231 149V273Q484 189 666.0 178.0Q848 167 907 167Q1037 167 1029 193Q898 301 898 468Q898 615 1000.5 718.5Q1103 822 1250 822Q1399 822 1502.0 718.5Q1605 615 1605.0 468.0Q1605 321 1501 218Q1428 141 1305.0 103.0Q1182 65 1060 64ZM585 759Q679 759 745.5 825.0Q812 891 812.0 986.0Q812 1081 745.5 1147.0Q679 1213 585.0 1213.0Q491 1213 424.0 1147.0Q357 1081 357.0 986.0Q357 891 423.5 825.0Q490 759 585 759ZM775 1391Q1088 1389 1270.0 1368.5Q1452 1348 1605 1305V1182Q1352 1266 1171.0 1276.5Q990 1287 932 1287Q799 1287 807 1261Q938 1153 938 987Q938 839 835.5 735.5Q733 632 586 632Q437 632 334.0 735.5Q231 839 231 987Q231 1133 335 1236Q408 1313 530.5 1351.5Q653 1390 775 1391Z",[231,64,1605,1391]],"4":["M660 396Q735 425 760.0 481.5Q785 538 785 577Q785 612 771 647Q742 722 685.5 747.0Q629 772 590 772Q554 772 519 758Q444 728 419.5 672.5Q395 617 395 578Q395 543 409 507Q439 431 494.5 406.5Q550 382 589 382Q624 382 660 396ZM672 1134Q672 1295 783.5 1395.5Q895 1496 1075 1496Q1247 1496 1356.0 1385.5Q1465 1275 1465 1099Q1465 912 1320.0 661.0Q1175 410 1175 230Q1179 106 1313 103Q1384 103 1484 191L1549 119Q1422 0 1311 0Q1212 0 1140.0 60.5Q1068 121 1068 232Q1068 431 1211.5 671.5Q1355 912 1355 1106Q1355 1240 1273.0 1322.5Q1191 1405 1059 1405Q932 1405 857.0 1327.5Q782 1250 782 1121Q782 1061 805.0 988.5Q828 916 853 854Q890 756 894.5 692.0Q899 628 899 611Q899 524 867 456Q816 341 700 296Q644 274 588 274Q528 274 441.5 311.5Q355 349 308 469Q286 523 286 579Q286 639 313 699Q364 813 481 859Q536 880 591 880Q667 880 741 839Q749 839 749 852Q749 878 710.5 970.0Q672 1062 672 1134Z",[286,0,1549,1496]],"5":["M680 1496Q743 1496 802.5 1397.0Q862 1298 862 1170Q902 1289 1001.0 1392.5Q1100 1496 1175 1496Q1237 1496 1278.0 1412.5Q1319 1329 1319 1110V908Q1367 1033 1432.5 1092.5Q1498 1152 1566 1152Q1626 1152 1676.0 1036.0Q1726 920 1726 647Q1726 239 1345 -82Q1346 -176 1492 -369H1324Q1278 -328 1204 -167Q1037 -268 862 -275V-159Q1053 -131 1177 -44L1168 173V1028Q1168 1046 1168 1063Q1168 1344 1122 1345Q1064 1344 997.5 1235.5Q931 1127 868 927V0H717V922Q717 1243 701.5 1296.0Q686 1349 651 1349Q651 1349 650 1349Q650 1349 649 1349Q608 1349 518.5 1236.0Q429 1123 410 908V0H261V1089Q261 1279 109 1470H251Q369 1391 405 1215Q428 1308 519.5 1402.0Q611 1496 680 1496ZM1319 618V58Q1577 308 1601 646Q1601 839 1578.5 908.5Q1556 978 1528 978Q1528 978 1524 978Q1494 978 1422.5 875.0Q1351 772 1319 618Z",[109,-369,1726,1496]],"6":["M171 259H1665V107H171ZM728 506H171V658H525Q458 762 458 893Q458 1078 586.5 1207.5Q715 1337 900 1337Q1086 1337 1215.5 1207.5Q1345 1078 1345 893Q1345 762 1277 658H1665V506H1072V658H1071Q1089 671 1106 688Q1192 773 1192 894Q1192 1016 1107.0 1101.0Q1022 1186 900.0 1186.0Q778 1186 693.0 1101.0Q608 1016 608 894Q608 773 693 688Q709 671 728 658Z",[171,107,1665,1337]],"7":["M1280 271Q1280 160 1331.5 97.5Q1383 35 1472 34H1561V152H1565L1768 -21L1565 -196L1561 -192V-74H1472Q1269 -74 1201 46Q1157 120 1149 238L1128 1028Q1128 1046 1128 1063Q1128 1344 1082 1345Q1024 1344 957.5 1235.5Q891 1127 828 927V0H677V922Q677 1243 661.5 1296.0Q646 1349 611 1349Q611 1349 610 1349Q610 1349 609 1349Q568 1349 478.5 1236.0Q389 1123 370 908V0H221V1089Q221 1279 69 1470H211Q329 1391 365 1215Q388 1308 479.5 1402.0Q571 1496 640 1496Q703 1496 762.5 1397.0Q822 1298 822 1170Q862 1289 961.0 1392.5Q1060 1496 1135 1496Q1197 1496 1238.0 1412.5Q1279 1329 1279 1110V908L1280 272Z",[69,-196,1768,1496]],"8":["M1514 728V1236L809 531L1126 214L1018 106L701 423L277 -1L276 0L170 106L169 107L593 531L276 848L277 849L383 955L384 956L701 639L1406 1344H898V1496H1666V728Z",[169,-1,1666,1496]],"9":["M851 1496Q958 1496 998.5 1063.0Q1039 630 1064 634Q1173 855 1368 855Q1489 855 1565.5 760.0Q1642 665 1642 562Q1642 417 1570.5 331.5Q1499 246 1357 246Q1202 246 1080 379Q1036 219 973.0 111.5Q910 4 772 0H604V118L758 119Q880 123 985 499Q935 515 903.0 909.5Q871 1304 813 1304Q777 1304 700.0 1070.5Q623 837 623 642Q623 627 623 613L465 611Q465 864 394.5 1112.0Q324 1360 192 1366V1463Q339 1463 419.5 1352.0Q500 1241 540 966Q586 1167 631 1255Q672 1346 733.0 1421.0Q794 1496 851 1496ZM1137 510Q1230 365 1360 365Q1521 365 1530 562Q1523 719 1364 738Q1212 738 1137 510Z",[192,0,1642,1496]],"10":["M176 413Q501 684 616 684Q661 684 674 644Q698 573 754.0 573.0Q810 573 896.0 644.0Q982 715 1038 715Q1092 715 1116 644Q1142 573 1199.0 573.0Q1256 573 1342 644Q1385 680 1426 680Q1550 680 1659 364L1565 313Q1502 498 1407 498Q1356 498 1296 445Q1210 369 1154.0 369.0Q1098 369 1073 444Q1045 522 986 522Q931 522 848 455Q761 384 706 384Q650 384 625 456Q601 526 547 526Q492 526 363.0 419.5Q234 313 229 313L176 411ZM176 884Q500 1153 616 1153Q660 1153 674 1114Q698 1044 754 1044Q809 1044 895 1114Q982 1186 1037.0 1186.0Q1092 1186 1115 1114Q1142 1044 1198 1044Q1255 1044 1341 1114Q1384 1149 1425 1149Q1550 1149 1659 834L1565 784Q1502 969 1407 969Q1356 969 1296 915Q1209 838 1154 838Q1098 838 1072 914Q1045 992 986 992Q931 992 847 924Q761 853 705 853Q650 853 625 925Q601 997 546.0 997.0Q491 997 362.5 890.5Q234 784 229 784L176 881Z",[176,313,1659,1186]],"11":["M1038 665 797 662Q765 324 487 3L322 0Q629 351 656 662H360V834H656Q628 1144 321 1496L487 1493Q765 1173 797 834H1039Q1070 1173 1349 1493L1514 1496Q1207 1144 1180 834H1475L1474 662H1178Q1207 351 1514 0L1348 3Q1069 324 1038 662Z",[321,0,1514,1496]]}
GLIFOS = {int(k): v for k, v in GLIFOS.items()}
