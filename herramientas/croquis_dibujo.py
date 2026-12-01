"""Croquis animado estilo libreta (flipbook) para Cofrade News · sección Economía.
Todo se dibuja con código, cuadro a cuadro: trazo de tinta con temblor («boil») en dos tiempos, como las
historietas del borde de un cuaderno. Personaje propio (no copia de ninguna obra). Salida: GIF 7,6 s en bucle."""
import math, random, sys
from PIL import Image, ImageDraw, ImageFont

W, H, S = 860, 220, 3          # tamaño lógico y sobremuestreo
FPS, N = 10, 76                # 76 cuadros a 10 por segundo = 7,6 s
GROUND = 196
K = 1.25                       # el personaje y su utilería, un poco más grandes
FUENTE = "/tmp/flip/fontsource-kalam-5.3.0/package/files/kalam-latin-700-normal.woff"
_fuentes = {}


def fuente(px):
    if px not in _fuentes:
        _fuentes[px] = ImageFont.truetype(FUENTE, int(px * S))
    return _fuentes[px]


def lerp(a, b, u):
    return a + (b - a) * u


def clamp(u):
    return max(0.0, min(1.0, u))


def suave(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


class Pluma:
    def __init__(self, img, boil):
        self.img, self.d, self.boil, self.k = img, ImageDraw.Draw(img), boil, 0
        self.esc = None                                                   # (ancla x, ancla y, factor)

    def T(self, x, y):
        if not self.esc:
            return x, y
        ax, ay, k = self.esc[:3]
        dx = self.esc[3] if len(self.esc) > 3 else 0.0                   # corrimiento horizontal de toda la escena
        return ax + (x - ax) * k + dx, ay + (y - ay) * k

    def K(self):
        return self.esc[2] if self.esc else 1.0

    def _r(self):
        self.k += 1
        return random.Random(f"{self.boil}-{self.k}")

    @staticmethod
    def _cr(p, cerrado, n=5):
        """Catmull-Rom: une los puntos con una curva suave."""
        if len(p) < 3:
            return [(lerp(p[0][0], p[-1][0], u / 6), lerp(p[0][1], p[-1][1], u / 6)) for u in range(7)] if len(p) == 2 else p
        q = p + p[:3] if cerrado else [p[0]] + p + [p[-1]]
        out = []
        tramos = len(p) if cerrado else len(p) - 1
        for i in range(tramos):
            p0, p1, p2, p3 = q[i], q[i + 1], q[i + 2], q[i + 3]
            for j in range(n):
                t = j / n
                t2, t3 = t * t, t * t * t
                out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                        + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
        if not cerrado:
            out.append(p[-1])
        return out

    def trazo(self, pts, w=2.6, cerrado=False, amp=1.1, relleno=None, tinta=0):
        """Trazo de pluma: grueso al centro y fino en las puntas (abierto) o con peso que respira (cerrado)."""
        r = self._r()
        p = [self.T(x + r.uniform(-amp, amp), y + r.uniform(-amp, amp)) for x, y in pts]
        if len(p) == 2:
            p = [(lerp(p[0][0], p[1][0], u), lerp(p[0][1], p[1][1], u)) for u in (0, 0.34, 0.67, 1)]
        p = self._cr(p, cerrado, 6)
        P = [(x * S, y * S) for x, y in p]
        if relleno is not None and cerrado:
            self.d.polygon(P, fill=relleno)
        if w <= 0:
            return
        n, fase = len(P), r.uniform(0, 2 * math.pi)
        if cerrado:
            ws = [w * S * (0.72 + 0.5 * (0.5 + 0.5 * math.sin(2 * math.pi * i / n + fase))) for i in range(n)]
            P, ws = P + [P[0]], ws + [ws[0]]
        else:
            ws = [w * S * (0.38 + 0.82 * math.sin(math.pi * i / max(1, n - 1)) ** 0.7) for i in range(n)]
        for i in range(len(P) - 1):
            self.d.line([P[i], P[i + 1]], fill=tinta, width=max(1, round((ws[i] + ws[i + 1]) / 2)))
        for (x, y), wi in zip(P, ws):
            rr = wi / 2
            self.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=tinta)

    def elipse(self, cx, cy, rx, ry, w=2.6, relleno=255, ang=0, n=14, amp=1.0):
        a = math.radians(ang)
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
        self.trazo(pts, w, cerrado=True, relleno=relleno, amp=amp)

    def punto(self, x, y, r=2.0):
        rr = self._r()
        x, y = self.T(x + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.4, 0.4))
        r *= self.K()
        self.d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=0)

    def texto(self, x, y, s, px, ang=0.0, tinta=0):
        r = self._r()
        x, y = self.T(x, y)
        f = fuente(px * self.K())
        x0, y0, x1, y1 = self.d.textbbox((0, 0), s, font=f)
        capa = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8), 0)
        ImageDraw.Draw(capa).text((4 - x0, 4 - y0), s, font=f, fill=255)
        capa = capa.rotate(ang + r.uniform(-2, 2), resample=Image.BICUBIC, expand=True)
        cx, cy = (x + r.uniform(-0.6, 0.6)) * S, (y + r.uniform(-0.6, 0.6)) * S
        self.img.paste(tinta, (int(cx - capa.width / 2), int(cy - capa.height / 2)), capa)


# ---------- utilería ----------
def suelo(p):
    p.trazo([(10, GROUND), (200, GROUND + 1), (420, GROUND - 1), (640, GROUND + 1), (850, GROUND)], w=2.2)
    for x in (40, 300, 470, 610, 815):
        p.trazo([(x, GROUND + 7), (x + 14, GROUND + 7)], w=1.6)


def banco(p):
    p.trazo([(66, 166), (204, 166)], w=3)
    p.trazo([(70, 172), (200, 172)], w=2)
    for x in (80, 190):
        p.trazo([(x, 172), (x - 2, GROUND)], w=2.6)


def diario_en_mano(p, x0, y0, x1, y1, sube):
    esq = [(x0, y0), (x1, y0 + 1), (x1 + 1, y1), (x0 + 1, y1)]          # hoja con esquinas marcadas
    hoja = []
    for i in range(4):
        (ax, ay), (bx2, by2) = esq[i], esq[(i + 1) % 4]
        hoja += [(lerp(ax, bx2, u), lerp(ay, by2, u)) for u in (0.0, 0.06, 0.5, 0.94)]
    p.trazo(hoja, w=2.4, cerrado=True, relleno=255, amp=0.35)
    p.trazo([((x0 + x1) / 2 + 1, y0 + 2), ((x0 + x1) / 2, y1 - 2)], w=0.9, amp=0.3)     # doblez
    p.texto((x0 + x1) / 2, y0 + 7, "ECONOMÍA", 7.5)
    p.trazo([(x0 + 4, y0 + 15), (x1 - 4, y0 + 15)], w=1.2, amp=0.5)
    # gráfico que sube en la página
    gx0, gy0 = x0 + 5, y1 - 5
    pts = [(gx0, gy0), (gx0 + 7, gy0 - 4), (gx0 + 12, gy0 - 2), (gx0 + 19, gy0 - 8 - 5 * sube), (gx0 + 23, gy0 - 6 - 5 * sube),
           (gx0 + 30, gy0 - 14 - 8 * sube)]
    p.trazo(pts, w=1.8, amp=0.5)
    ex, ey = pts[-1]
    p.trazo([(ex - 6, ey + 1), (ex, ey), (ex - 1, ey + 6)], w=1.8, amp=0.4)
    for k in range(2):
        p.trazo([(x1 - 12, y0 + 19 + 5 * k), (x1 - 4, y0 + 19 + 5 * k)], w=1.1, amp=0.4)


def diario_en_banco(p):
    p.trazo([(92, 162), (140, 160), (146, 165), (96, 167)], w=2, cerrado=True, relleno=255, amp=0.6)
    p.trazo([(100, 163), (130, 162)], w=1.2, amp=0.4)


def saco(p, cx, cy, esc=1.0, ang=0.0):
    a = math.radians(ang)
    def T(x, y):
        x, y = x * esc, y * esc
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
    cuerpo = [T(-6, -17), T(6, -17), T(17, -6), T(19, 10), T(9, 19), T(-9, 19), T(-19, 10), T(-17, -6)]
    p.trazo(cuerpo, w=2.6, cerrado=True, relleno=255)
    p.trazo([T(-7, -17), T(-11, -26), T(-2, -21), T(3, -27), T(9, -18)], w=2.2)
    p.trazo([T(-8, -15), T(8, -15)], w=2.2)
    x, y = T(0, 3)
    p.texto(x, y, "$", 19 * esc, ang=ang)


def moneda(p, x, y, giro=0.0, r=6.0):
    rx = max(1.6, r * abs(math.cos(giro)))
    p.elipse(x, y, rx, r, w=2.0, relleno=255, n=10, amp=0.5)
    if rx > 3:
        p.trazo([(x, y - 3), (x, y + 3)], w=1.4, amp=0.3)


def chancho(p, t, squash):
    cx, cy = 724, 150
    rx, ry = 60 * (1 + 0.05 * squash), 39 * (1 - 0.08 * squash)
    cy += 39 - ry
    for x in (690, 708, 742, 760):                                     # patas
        p.trazo([(x, cy + ry - 8), (x + 1, GROUND - 1)], w=4.2)
    p.trazo([(cx + rx - 2, cy - 4), (cx + rx + 10, cy - 10), (cx + rx + 6, cy - 17), (cx + rx + 1, cy - 12), (cx + rx + 12, cy - 4)], w=2)
    p.elipse(cx, cy, rx, ry, w=2.8, relleno=255, n=18)
    p.trazo([(684, cy - ry + 8), (694, cy - ry - 8), (705, cy - ry + 3)], w=2.4, cerrado=True, relleno=255)   # oreja
    p.elipse(cx - rx - 2, cy + 2, 9, 12, w=2.4, relleno=255, n=10)                                          # hocico
    p.punto(cx - rx - 4, cy - 2, 1.4)
    p.punto(cx - rx - 4, cy + 6, 1.4)
    if squash > 0.2 or t >= 5.85:
        p.trazo([(cx - rx + 14, cy - 13), (cx - rx + 19, cy - 17), (cx - rx + 24, cy - 13)], w=2)   # ojo feliz
        p.trazo([(cx - rx + 10, cy + 13), (cx - rx + 18, cy + 18), (cx - rx + 26, cy + 13)], w=2)   # sonrisa
    else:
        p.punto(cx - rx + 19, cy - 14, 2.2)
        p.trazo([(cx - rx + 12, cy + 14), (cx - rx + 22, cy + 16)], w=1.8)
    p.trazo([(712, cy - ry + 2), (731, cy - ry + 3)], w=4.5, amp=0.4)                                    # ranura
    p.texto(cx + 8, cy + 6, "AHORRO", 15)


def grafico(p, prog):
    pts = [(420, 184), (478, 154), (520, 168), (588, 116), (628, 132), (700, 76), (744, 90), (826, 30)]
    if prog <= 0:
        return
    largos = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    falta, usados = sum(largos) * clamp(prog), [pts[0]]
    for i, l in enumerate(largos):
        if falta >= l:
            usados.append(pts[i + 1]); falta -= l
        else:
            u = falta / l
            usados.append((lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u))); break
    p.trazo(usados, w=3.2, amp=0.8)
    if prog >= 1:
        ex, ey = pts[-1]
        p.trazo([(ex - 16, ey + 2), (ex, ey), (ex - 5, ey + 15)], w=3.2, amp=0.5)


# ---------- el personaje: el Cofrade de la gorra (v2, con volumen y detalle) ----------
def _jit(p, pts, amp):
    r = p._r()
    return [(x + r.uniform(-amp, amp), y + r.uniform(-amp, amp)) for x, y in pts]


UNIF = 214          # gris suave del uniforme


def tubo(p, pts, w0, w1, amp=0.45, w=2.2, relleno=UNIF):
    """Brazo o pierna con volumen: contorno a ambos lados de la línea de la articulación."""
    path = Pluma._cr(_jit(p, pts, amp), False, 5)
    L, izq, der = len(path), [], []
    for i, (x, y) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(L - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        r = lerp(w0, w1, i / (L - 1)) / 2
        izq.append((x + nx * r, y + ny * r)); der.append((x - nx * r, y - ny * r))
    (cx, cy), (bx2, by2) = path[0], path[1]
    l = math.hypot(bx2 - cx, by2 - cy) or 1
    dx, dy = (bx2 - cx) / l, (by2 - cy) / l
    nx, ny, r0 = -dy, dx, w0 / 2
    tapa = [(cx + r0 * (math.cos(f) * nx - math.sin(f) * dx), cy + r0 * (math.cos(f) * ny - math.sin(f) * dy))
            for f in (math.pi * k / 6 for k in range(5, 0, -1))]          # hombro redondo
    p.trazo(izq + der[::-1] + tapa, w=w, cerrado=True, relleno=relleno, amp=0)
    return path


def mano(p, codo, m, galon=True):
    ang = math.degrees(math.atan2(m[1] - codo[1], m[0] - codo[0]))
    d = math.radians(ang)
    if galon:                                                            # galones del puño
        for k in (4.5, 6.6):
            cx, cy = m[0] - math.cos(d) * k, m[1] - math.sin(d) * k
            nx, ny = -math.sin(d) * 3.4, math.cos(d) * 3.4
            p.trazo([(cx + nx, cy + ny), (cx - nx, cy - ny)], w=1.4, amp=0.15)
    cx, cy = m[0] + math.cos(d) * 3, m[1] + math.sin(d) * 3
    p.elipse(cx + math.cos(d + 1.35) * 3.6, cy + math.sin(d + 1.35) * 3.6, 3, 1.9, w=1.7, relleno=255, ang=ang - 45, n=8, amp=0.2)  # pulgar
    p.elipse(cx, cy, 5.4, 4.2, w=1.9, relleno=255, ang=ang, n=10, amp=0.25)
    for k in (-1.3, 1.3):                                                # dedos
        p.trazo([(cx + math.cos(d) * 2.2 - math.sin(d) * k, cy + math.sin(d) * 2.2 + math.cos(d) * k),
                 (cx + math.cos(d) * 5.0 - math.sin(d) * k, cy + math.sin(d) * 5.0 + math.cos(d) * k)], w=1.0, amp=0.1)


def zapato(p, fx, fy, rod=None):
    """El pie gira con la canilla (tobillo como pivote): al despegar la punta baja, al apoyar el talón sube.
    La punta siempre mira hacia adelante (hacia donde camina)."""
    th = 0.0
    if rod is not None:
        th = max(-0.55, min(1.15, math.atan2(-(fx - rod[0]), fy - rod[1])))
    c, s_ = math.cos(th), math.sin(th)
    def Rt(ox, oy):
        oy += 3
        return (fx + ox * c - oy * s_, fy - 3 + ox * s_ + oy * c)
    p.trazo([Rt(-5, -5), Rt(2, -7), Rt(9, -5.5), Rt(13, -1.5), Rt(12, 1.5), Rt(-6, 1.5)], w=2, cerrado=True, relleno=0, amp=0.3)
    p.trazo([Rt(3, -4.8), Rt(8, -3.6)], w=1.4, amp=0.1, tinta=255)


BRAZO = 15.0        # largo del brazo y del antebrazo (fijo: el brazo nunca se estira)


def ik(hombro, objetivo, codo_sentido=1, L1=BRAZO, L2=BRAZO):
    """Dos huesos: dado el hombro y adónde va la mano, ubica el codo. El brazo conserva su largo."""
    dx, dy = objetivo[0] - hombro[0], objetivo[1] - hombro[1]
    d = max(abs(L1 - L2) + 0.5, min(math.hypot(dx, dy), L1 + L2 - 0.3))
    a = math.atan2(dy, dx)
    c = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
    e = a + codo_sentido * math.acos(c)
    codo = (hombro[0] + L1 * math.cos(e), hombro[1] + L1 * math.sin(e))
    return codo, (hombro[0] + d * math.cos(a), hombro[1] + d * math.sin(a))


def brazo_ang(hombro, a, b):
    """a: ángulo del brazo desde la vertical (positivo = hacia adelante). b: flexión del codo. Largo fijo."""
    codo = (hombro[0] + BRAZO * math.sin(a), hombro[1] + BRAZO * math.cos(a))
    return codo, (codo[0] + BRAZO * math.sin(a + b), codo[1] + BRAZO * math.cos(a + b))


HOMBROS = ((-9, -14), (10, -14))


def manos(bx, by, brazos):
    if len(brazos) == 4:
        brazos = [(brazos[0], brazos[1]), (brazos[2], brazos[3])]
    return [brazo_ang((bx + hx, by + hy), a, b)[1] for (hx, hy), (a, b) in zip(HOMBROS, brazos)]


def persona(p, bx, by, piernas, brazos, cara="normal", diario=None, saco_espalda=False, gorra_salta=0.0, boca=0.0, objeto=None):
    """Cofrade de gorra, v5. bx, by: centro del torso. brazos: [(ángulo del brazo, flexión del codo)] atrás y adelante.
    diario: cuánto sube el gráfico (o None). saco_espalda: el saco cuelga de la mano de atrás."""
    # Vista de tres cuartos mirando a la derecha: se ve su lado DERECHO. Pierna y brazo derechos (índice 0, a la
    # izquierda de la pantalla) van por delante; los izquierdos (índice 1) quedan detrás del cuerpo.
    cad = [(bx - 4, by + 10), (bx + 5, by + 10)]
    for i in (1, 0):
        rod, pie = piernas[i]
        tubo(p, [cad[i], rod, (pie[0], pie[1] - 3)], 9.5, 7.5)
        zapato(p, pie[0], pie[1], rod)
    hombro_a, hombro_b = [(bx + hx, by + hy) for hx, hy in HOMBROS]
    codo_a, mano_a = brazo_ang(hombro_a, *brazos[0])                    # brazo derecho (cercano)
    codo_b, mano_b = brazo_ang(hombro_b, *brazos[1])                    # brazo izquierdo (lejano)
    if saco_espalda:
        saco(p, mano_a[0] - 3, mano_a[1] + 19, 1.0, -8)
    tubo(p, [hombro_b, codo_b, mano_b], 8, 6.5)                           # el izquierdo, detrás del cuerpo
    if diario is None and objeto is None:
        mano(p, codo_b, mano_b)
    chaq = [(bx - 5, by - 19), (bx - 11, by - 16), (bx - 14, by - 4), (bx - 15, by + 8), (bx - 12, by + 14), (bx + 14, by + 14),
            (bx + 17, by + 6), (bx + 15, by - 6), (bx + 12, by - 16), (bx + 6, by - 19)]
    p.trazo(_jit(p, chaq, 0.4), w=2.6, cerrado=True, relleno=UNIF, amp=0)
    p.trazo(_jit(p, [(bx - 3, by - 19), (bx + 1, by - 13), (bx + 4, by - 19)], 0.2), w=0, cerrado=True, relleno=255, amp=0)
    p.trazo(_jit(p, [(bx - 3, by - 19), (bx + 1, by - 7), (bx + 5, by - 19)], 0.3), w=1.6, amp=0)
    p.trazo(_jit(p, [(bx - 0.5, by - 17), (bx + 1, by - 11.5), (bx + 2.5, by - 17)], 0.15), w=1.2, cerrado=True, relleno=0, amp=0)
    p.trazo(_jit(p, [(bx + 1, by - 7), (bx + 4, by + 14)], 0.3), w=1.4, amp=0)
    for y in (-3, 4, 10):
        p.punto(bx - 2, by + y, 1.2)
        p.punto(bx + 8, by + y, 1.2)
    p.trazo(_jit(p, [(bx - 11, by - 16), (bx - 4, by - 18)], 0.2), w=2.6, amp=0)
    # cabeza redonda y amable
    hx, hy = bx + 3, by - 37
    cab = [(hx - 1, hy - 17), (hx + 9, hy - 15), (hx + 15, hy - 8), (hx + 17, hy + 2), (hx + 14, hy + 11), (hx + 7, hy + 16),
           (hx - 2, hy + 17), (hx - 10, hy + 13), (hx - 15, hy + 4), (hx - 15, hy - 7), (hx - 10, hy - 14)]
    p.trazo(_jit(p, cab, 0.3), w=2.5, cerrado=True, relleno=255, amp=0)
    oreja = [(hx - 12, hy - 3), (hx - 18, hy - 4), (hx - 20, hy + 2), (hx - 17, hy + 8), (hx - 12, hy + 7)]
    p.trazo(_jit(p, oreja, 0.2), w=2.1, cerrado=True, relleno=255, amp=0)
    p.trazo(_jit(p, [(hx - 13.5, hy - 0.5), (hx - 16.5, hy + 1.5), (hx - 14.5, hy + 4.5)], 0.1), w=1.2, amp=0)
    for k in range(3):                                                    # pelo bajo la gorra
        x = hx - 13 + 3 * k
        p.trazo(_jit(p, [(x, hy - 11), (x - 1.5, hy - 6.5), (x + 0.5, hy - 4)], 0.15), w=1.2, amp=0)
    p.elipse(hx + 2, hy + 7, 3.4, 2.2, w=0, relleno=236, n=8, amp=0.1)    # mejillas
    p.elipse(hx + 14.5, hy + 6, 2.4, 2, w=0, relleno=236, n=8, amp=0.1)
    if cara == "sorpresa":
        for ex in (hx + 5, hx + 12):
            p.elipse(ex, hy - 1.5, 2.8, 3.5, w=1.5, relleno=255, n=8, amp=0.12)
            p.punto(ex + 0.6, hy - 1.2, 1.4)
            p.trazo(_jit(p, [(ex - 2.5, hy - 8.5), (ex, hy - 10), (ex + 2.5, hy - 9)], 0.08), w=1.3, amp=0)
    elif cara == "feliz":
        for ex in (hx + 5, hx + 12):
            p.trazo(_jit(p, [(ex - 2.6, hy - 0.5), (ex, hy - 3.6), (ex + 2.6, hy - 0.5)], 0.08), w=1.8, amp=0)
            p.trazo(_jit(p, [(ex - 2.2, hy - 7), (ex + 2.2, hy - 7.6)], 0.08), w=1.2, amp=0)
    else:
        for ex in (hx + 5, hx + 12):
            p.elipse(ex, hy - 1.2, 1.5, 2.2, w=0, relleno=0, n=8, amp=0.08)
            p.trazo(_jit(p, [(ex - 2.2, hy - 6.5), (ex + 2.2, hy - 7)], 0.08), w=1.2, amp=0)
    p.trazo(_jit(p, [(hx + 15, hy - 0.5), (hx + 18.5, hy + 4), (hx + 15, hy + 5)], 0.08), w=1.6, amp=0)  # nariz chica
    if diario is None:
        if cara == "habla":                                               # hablando: la boca se abre y se cierra
            p.trazo(_jit(p, [(hx + 5, hy + 9), (hx + 15.5, hy + 8.5), (hx + 13.5, hy + 10 + 4.5 * boca), (hx + 7, hy + 10.5 + 4.5 * boca)], 0.08),
                    w=1.5, cerrado=True, relleno=0, amp=0)
        elif cara == "feliz":
            p.trazo(_jit(p, [(hx + 4, hy + 8.5), (hx + 16, hy + 8), (hx + 13.5, hy + 13.5), (hx + 7.5, hy + 14)], 0.1), w=1.5, cerrado=True, relleno=0, amp=0)
            p.trazo(_jit(p, [(hx + 5.5, hy + 8.8), (hx + 14.8, hy + 8.4), (hx + 14, hy + 10.4), (hx + 6.3, hy + 10.8)], 0.06), w=0, cerrado=True, relleno=255, amp=0)
            p.elipse(hx + 10.5, hy + 12.6, 2.4, 1.2, w=0, relleno=175, n=8, amp=0.05)          # lengua
        elif cara == "sorpresa":
            p.elipse(hx + 10.5, hy + 10.5, 2.1, 2.6, w=1.3, relleno=0, n=8, amp=0.1)
        else:
            p.trazo(_jit(p, [(hx + 5, hy + 8.5), (hx + 10, hy + 11.5), (hx + 15, hy + 8)], 0.08), w=1.6, amp=0)
    # gorra de oficial
    g = gorra_salta
    p.trazo(_jit(p, [(hx - 15, hy - 10 - g), (hx + 14, hy - 11 - g), (hx + 14, hy - 16.5 - g), (hx - 15, hy - 15.5 - g)], 0.2), w=1.8, cerrado=True, relleno=0, amp=0)
    p.elipse(hx - 1, hy - 19.5 - g, 20, 6.2, w=2.2, relleno=255, n=14, amp=0.3)
    p.trazo(_jit(p, [(hx + 4, hy - 10 - g), (hx + 14, hy - 10.5 - g), (hx + 23, hy - 7 - g), (hx + 14, hy - 6 - g), (hx + 4, hy - 8 - g)], 0.15), w=1.6, cerrado=True, relleno=0, amp=0)
    p.elipse(hx + 6, hy - 13 - g, 2.6, 2.3, w=1.2, relleno=255, n=8, amp=0.12)
    if diario is not None:
        tubo(p, [hombro_a, codo_a, mano_a], 8, 6.5)
        ym = (mano_a[1] + mano_b[1]) / 2
        diario_en_mano(p, min(mano_a[0], mano_b[0]) - 8, ym - 22, max(mano_a[0], mano_b[0]) + 6, ym + 15, diario)
        mano(p, codo_a, mano_a, galon=False)
        mano(p, codo_b, mano_b, galon=False)
        return
    if objeto is not None:                                               # sostiene algo delante del pecho (p. ej., el control)
        tubo(p, [hombro_a, codo_a, mano_a], 8, 6.5)
        objeto(p, mano_a, mano_b)
        mano(p, codo_a, mano_a)
        mano(p, codo_b, mano_b)
        return mano_a, mano_b
    tubo(p, [hombro_a, codo_a, mano_a], 8, 6.5)                           # el derecho, por delante
    mano(p, codo_a, mano_a)
    return mano_a, mano_b


def pierna(cad, ang, flex, largo=15):
    rod = (cad[0] + largo * math.sin(ang), cad[1] + largo * math.cos(ang))
    a2 = ang - flex
    return rod, (rod[0] + largo * math.sin(a2), rod[1] + largo * math.cos(a2))


def brazo(hombro, mano, comba=5):
    mx, my = (hombro[0] + mano[0]) / 2, (hombro[1] + mano[1]) / 2
    dx, dy = mano[0] - hombro[0], mano[1] - hombro[1]
    l = math.hypot(dx, dy) or 1
    return (mx - dy / l * comba, my + dx / l * comba), mano


def de_pie(bx, by):
    return [pierna((bx - 5, by + 16), 0.08, 0.0), pierna((bx + 5, by + 16), -0.05, 0.0)]


# ---------- poses de brazos (ángulo del brazo, flexión del codo) para atrás y adelante ----------
# Orden: (derecho: brazo, codo, izquierdo: brazo, codo). Lanza con la derecha, la izquierda contrapesa.
LEER = (0.6, 1.4, 0.9, 1.0)
HURRA = (-2.2, -0.6, 2.2, 0.6)
CLAVES_D = [(5.0, (0.1, 0.25, -0.08, 0.15)),     # de pie, moneda en la mano derecha
            (5.2, (-0.7, 1.3, 0.35, 0.4)),       # toma impulso: la derecha atrás, la izquierda adelante
            (5.4, (1.7, 0.0, -0.35, 0.3)),       # lanza: la derecha adelante, la izquierda atrás
            (5.55, (1.4, 0.2, -0.2, 0.25)),      # acompaña
            (5.9, (0.45, 0.5, -0.1, 0.2)),       # baja el brazo
            (6.2, (0.15, 0.6, -0.08, 0.2)),      # descansa
            (6.45, HURRA)]                       # ¡hurra!


def mezcla(A, B, m):
    return tuple(lerp(x, y, m) for x, y in zip(A, B))


def por_claves(t, claves):
    if t <= claves[0][0]:
        return claves[0][1]
    for (t0, A), (t1, B) in zip(claves, claves[1:]):
        if t < t1:
            return mezcla(A, B, suave((t - t0) / (t1 - t0)))
    return claves[-1][1]


def corredor(t):
    bx = lerp(222, 572, suave((t - 2.7) / 2.3))
    ph = 2 * math.pi * 2.6 * (t - 2.7)
    return bx, 150 - 3 * abs(math.sin(ph)), ph


def correr_brazos(t):
    _, _, ph = corredor(t)
    a = 0.75 * math.sin(ph)
    # la derecha sujeta el saco al hombro; la izquierda se balancea al revés que la pierna izquierda (ángulo -a)
    return (-0.5, -2.3, 0.1 + a, 1.25 + 0.35 * math.sin(ph))


def pose_brazos(t):
    if t < 2.0:
        if t >= 1.3:
            v = 0.04 * math.sin(t * 40)
            return (LEER[0] + v, LEER[1], LEER[2] - v, LEER[3])
        return LEER
    if t < 2.7:
        u = (t - 2.0) / 0.7
        rebote = 0.12 * math.sin(u * 2 * math.pi)
        return mezcla(LEER, (HURRA[0] - rebote, HURRA[1], HURRA[2] + rebote, HURRA[3]), suave((t - 2.0) / 0.22))
    if t < 5.0:
        return mezcla(HURRA, correr_brazos(t), suave((t - 2.7) / 0.2))
    P = por_claves(t, CLAVES_D)
    if t < 5.2:
        P = mezcla(correr_brazos(5.0), P, suave((t - 5.0) / 0.2))
    if t >= 6.45:
        v = 0.16 * math.sin((t - 6.45) * 18)
        P = (P[0] + v, P[1], P[2] - v, P[3])
    return P


# ---------- monedas que se escapan del saco al correr ----------
ESCAPES = [3.15, 3.85, 4.45]


def pos_saco_corriendo(t):
    bx, by, _ = corredor(t)
    ma, _ = manos(bx, by, pose_brazos(t))
    x, y = ma[0] - 3, ma[1] - 6
    return bx + (x - bx) * K, GROUND + (y - GROUND) * K


def monedas_sueltas(p, t):
    for t0 in ESCAPES:
        if t < t0:
            continue
        x0, y0 = pos_saco_corriendo(t0)
        dt = t - t0
        vx, vy, g = -55, -95, 520
        x, y = x0 + vx * dt, y0 + vy * dt + 0.5 * g * dt * dt
        if y >= GROUND - 4:                                               # quedó en el suelo
            tc = (-vy + math.sqrt(vy * vy + 2 * g * (GROUND - 4 - y0))) / g
            x = x0 + vx * tc
            p.elipse(x, GROUND - 3, 6, 2.2, w=1.8, relleno=255, n=10, amp=0.4)
        else:
            moneda(p, x, y, giro=dt * 14)


# ---------- cuadro t ----------
def cuadro(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)                                                # tiembla «en dos»
    p.texto(430, 18, "Mientras tanto, en Economía...", 15, ang=-1.5, tinta=60)
    grafico(p, (t - 6.15) / 0.85)
    suelo(p)
    squash = 0.0
    if 5.85 <= t < 6.3:
        squash = 1 - (t - 5.85) / 0.45
    chancho(p, t, squash)
    p.esc = (125, GROUND, K)
    banco(p)
    if t >= 2.0:
        diario_en_banco(p)
    p.esc = (236, GROUND, K)
    if t < 2.7:
        saco(p, 236, GROUND - 19)
    p.esc = None
    monedas_sueltas(p, t)

    if t < 2.0:                                                          # A · lee el diario en el banco
        bx, by = 125, 146 + 0.8 * math.sin(t * 9)
        p.esc = (bx, GROUND, K)
        sorpresa = t >= 1.3
        dy = -3 if sorpresa else 0
        dj = (math.sin(t * 40) * 1.2) if sorpresa else 0
        piernas = [((bx + 12, by + 17), (bx + 14, GROUND - 3)), ((bx + 20, by + 16), (bx + 22, GROUND - 3))]
        Pb = pose_brazos(t)
        brazos = [(Pb[0], Pb[1]), (Pb[2] + dj * 0.02, Pb[3])]
        by += dy * 0.3
        persona(p, bx, by, piernas, brazos, "sorpresa" if sorpresa else "normal", diario=clamp((t - 0.6) / 0.7),
                gorra_salta=6 * max(0.0, math.sin(min(1.0, (t - 1.3) / 0.35) * math.pi)) if sorpresa else 0.0)
        if sorpresa:
            pop = min(1.0, (t - 1.3) / 0.15)
            p.texto(bx + 26, by - 76, "!", 30 * pop + 4)
            for a in (-0.9, -0.5, 0.5, 0.9):
                cx, cy = bx + 4, by - 40
                p.trazo([(cx + 30 * math.sin(a), cy - 30 * math.cos(a)), (cx + 38 * math.sin(a), cy - 38 * math.cos(a))], w=2)
    elif t < 2.7:                                                        # B · salta hacia el saco
        u = (t - 2.0) / 0.7
        bx = lerp(125, 222, suave(u))
        by = lerp(146, 150, u) - 28 * math.sin(math.pi * u)
        p.esc = (bx, GROUND, K)
        piernas = [pierna((bx - 5, by + 16), 0.7, 1.4), pierna((bx + 5, by + 16), 0.4, 1.2)]
        Pb = pose_brazos(t)
        persona(p, bx, by, piernas, [(Pb[0], Pb[1]), (Pb[2], Pb[3])], "feliz")
    elif t < 5.0:                                                        # C · corre con el saco al hombro
        bx, by, ph = corredor(t)
        p.esc = (bx, GROUND, K)
        a = 0.75 * math.sin(ph)
        piernas = [pierna((bx - 5, by + 16), a, 1.1 * max(0, math.cos(ph))),
                   pierna((bx + 5, by + 16), -a, 1.1 * max(0, -math.cos(ph)))]
        Pb = pose_brazos(t)
        persona(p, bx, by, piernas, [(Pb[0], Pb[1]), (Pb[2], Pb[3])], "feliz", saco_espalda=True)
        for k, y in enumerate((by - 40, by - 20, by)):                  # líneas de velocidad
            x = bx - 46 - 8 * k
            p.trazo([(x - 26, y), (x, y)], w=1.6, amp=0.5)
        if abs(math.sin(ph)) < 0.25:                                      # polvo al pisar
            p.elipse(bx - 18, GROUND - 4, 5, 3, w=1.4, relleno=255, n=8, amp=0.6)
            p.elipse(bx - 27, GROUND - 7, 3.5, 2.5, w=1.4, relleno=255, n=8, amp=0.6)
    else:                                                                # D y E · alcancía y celebración
        bx = 572
        p.esc = (bx, GROUND, K)
        saco(p, bx - 34, GROUND - 19, 1.0, -6)
        if t < 6.2:
            by = 150
            Pb = pose_brazos(t)
            mreal, _ = persona(p, bx, by, de_pie(bx, by), [(Pb[0], Pb[1]), (Pb[2], Pb[3])], "feliz" if t >= 5.85 else "normal")
            mx, my = p.T(mreal[0] + 3, mreal[1] + 1)
            p.esc = None
            if t < 5.4:                                                  # la moneda, todavía en la mano
                moneda(p, mx, my, giro=0.3)
            elif t < 5.85:                                               # vuela a la ranura
                u = (t - 5.4) / 0.45
                x = lerp(mx, 721, u)
                y = lerp(my, 112, u) - 60 * math.sin(math.pi * u)
                moneda(p, x, y, giro=u * 9)
        else:
            u = t - 6.2
            salto = 24 * abs(math.sin(math.pi * u / 0.6)) if u < 1.2 else 0
            by = 150 - salto
            if salto > 2:
                piernas = [pierna((bx - 5, by + 16), 0.5, 1.2), pierna((bx + 5, by + 16), -0.2, 0.9)]
            else:
                piernas = de_pie(bx, by)
            Pb = pose_brazos(t)
            persona(p, bx, by, piernas, [(Pb[0], Pb[1]), (Pb[2], Pb[3])], "feliz")
            if u > 0.3:
                p.texto(bx - 84, 84, "¡a ahorrar!", 18, ang=6)
            for k, (sx, sy) in enumerate(((bx - 34, by - 62), (bx + 38, by - 66), (bx + 4, by - 76))):
                if int(u * 10 + k) % 3:
                    p.trazo([(sx - 5, sy), (sx + 5, sy)], w=1.8, amp=0.3)
                    p.trazo([(sx, sy - 5), (sx, sy + 5)], w=1.8, amp=0.3)
    p.esc = None
    if 5.85 <= t < 6.55:
        p.texto(668, 84, "¡CLINK!", 22, ang=-10)
    return img.resize((W, H), Image.LANCZOS)


GRISES = [0, 45, 90, 135, 175, 214, 236, 255]
PAPEL, TINTA = (251, 248, 241), (11, 31, 58)   # 30-11-2026 (Germán): mimetizado con la edición: fondo --papel y tinta --tinta


# ======================= Política: discurso en el podio y público que celebra =======================
def esquinas(pts, q=0.07):
    """Polígono de esquinas marcadas: el trazo suave no las redondea."""
    out = []
    for i in range(len(pts)):
        (ax, ay), (bx2, by2) = pts[i], pts[(i + 1) % len(pts)]
        out += [(lerp(ax, bx2, u), lerp(ay, by2, u)) for u in (0.0, q, 0.5, 1 - q)]
    return out


def podio(p, bx, by):
    """Atril de madera con un ancla (guiño a la Cofradía). Coordenadas locales del personaje."""
    p.trazo(esquinas(_jit(p, [(bx - 9, by + 8), (bx + 37, by + 4), (bx + 33, GROUND - 1), (bx - 5, GROUND - 1)], 0.3)), w=2.4, cerrado=True, relleno=236, amp=0)
    p.trazo(esquinas(_jit(p, [(bx - 14, by + 1), (bx + 41, by - 4), (bx + 43, by + 3), (bx - 12, by + 9)], 0.3), 0.04), w=2.4, cerrado=True, relleno=255, amp=0)
    p.trazo(esquinas(_jit(p, [(bx - 7, by + 9), (bx + 35, by + 5), (bx + 35, by + 9), (bx - 7, by + 13)], 0.2), 0.05), w=1.6, cerrado=True, relleno=214, amp=0)  # canto
    for k in (0.33, 0.66):                                                # vetas
        x = lerp(bx - 5, bx + 33, k)
        p.trazo([(x + 1, by + 14), (x, GROUND - 6)], w=0.9, amp=0.3)
    ax, ay = bx + 14, by + 22                                             # ancla
    p.elipse(ax, ay - 9, 2.6, 2.6, w=1.5, relleno=236, n=8, amp=0.15)
    p.trazo([(ax, ay - 6), (ax, ay + 10)], w=1.8, amp=0.15)
    p.trazo([(ax - 5, ay - 3), (ax + 5, ay - 3)], w=1.6, amp=0.15)
    p.trazo([(ax - 8, ay + 4), (ax - 6, ay + 9), (ax, ay + 11), (ax + 6, ay + 9), (ax + 8, ay + 4)], w=1.8, amp=0.15)
    p.trazo([(ax - 10, ay + 6), (ax - 8, ay + 4), (ax - 6, ay + 6)], w=1.4, amp=0.1)
    p.trazo([(ax + 6, ay + 6), (ax + 8, ay + 4), (ax + 10, ay + 6)], w=1.4, amp=0.1)


def microfono(p, bx, by, habla, t):
    p.trazo([(bx + 30, by + 0), (bx + 30, by - 16), (bx + 27, by - 24)], w=1.8, amp=0.2)
    p.elipse(bx + 25.5, by - 28, 3.4, 4.6, w=1.6, relleno=45, ang=-25, n=10, amp=0.15)
    if habla:                                                             # ondas de la voz
        for k, r in enumerate((6, 10, 14)):
            if int(t * 10 + k) % 3 != 2:
                pts = [(bx + 26 + r * math.cos(a), by - 30 + r * math.sin(a)) for a in (-0.7, -0.35, 0, 0.35, 0.7)]
                p.trazo(pts, w=1.3, amp=0.2)


def baranda(p):
    """Baranda delante del público: oculta las piernas y ordena la escena."""
    x0, x1, y0 = 428, 840, GROUND - 26
    p.trazo(_jit(p, [(x0, y0), (x1, y0 - 1), (x1, GROUND), (x0, GROUND)], 0.4), w=0, cerrado=True, relleno=255, amp=0)
    p.trazo([(x0 - 2, y0), (x1 + 2, y0 - 1)], w=2.6, amp=0.6)
    p.trazo([(x0, y0 + 6), (x1, y0 + 5)], w=1.4, amp=0.5)
    for x in range(x0 + 6, x1, 26):
        p.trazo([(x, y0), (x + 1, GROUND)], w=1.8, amp=0.4)


def bandera_chile(p, sx, sy, t, fase, ancho=26, alto=17, fuerza=1.0):
    """Bandera chilena ondeando: cantón con estrella, franja blanca y franja inferior (en tonos de tinta)."""
    def P(u, v):
        return (sx + u * ancho, sy + v * alto + fuerza * 3.2 * u * math.sin(t * 11 + u * 5 + fase))
    def zona(u0, u1, v0, v1, gris):
        us = [u0 + (u1 - u0) * k / 4 for k in range(5)]
        pts = [P(u, v0) for u in us] + [P(u, v1) for u in reversed(us)]
        p.trazo(pts, w=1.3, cerrado=True, relleno=gris, amp=0.15)
    zona(1 / 3, 1, 0, 0.5, 255)
    zona(0, 1, 0.5, 1, 175)
    zona(0, 1 / 3, 0, 0.5, 45)
    cx, cy = P(1 / 6, 0.25)
    pts = []
    for k in range(10):
        r = 3.6 if k % 2 == 0 else 1.5
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    p.trazo(pts, w=0, cerrado=True, relleno=255, amp=0)


CAMISAS = (255, 236, 214, 255, 236, 214, 255, 236, 214)


def puño(p, x, y):
    """Mano que empuña el palo de la bandera: palma, tres dedos que lo rodean y el pulgar encima."""
    p.elipse(x, y, 4.4, 3.9, w=1.8, relleno=255, n=10, amp=0.2)
    for k in (-1.6, 0, 1.6):
        p.trazo([(x - 1.5, y + k), (x + 3.2, y + k * 0.8)], w=0.95, amp=0.08)
    p.elipse(x - 3.2, y - 2.4, 2.4, 1.6, w=1.4, relleno=255, ang=-30, n=8, amp=0.12)


def asistente(p, x, yb, t, n, tipo, pelo, celebra, fondo=None):
    """Una persona del público, de la cintura arriba, mirando hacia el orador (a la izquierda).
    tipo: 'aplaude' o 'bandera'. celebra: 0 (escucha) a 1 (festeja)."""
    fase = n * 1.7
    yb -= celebra * 4 * abs(math.sin(t * 7 + fase))                       # saltitos de alegría
    nod = (1 - celebra) * 1.2 * math.sin(t * 2.5 + fase)                  # asiente mientras escucha
    hx, hy = x - 1, yb - 58 + nod
    sh_a, sh_b = (x - 10, yb - 37), (x + 10, yb - 37)
    # brazo de atrás (derecho de la pantalla) o la bandera
    if tipo == "bandera":
        alza = celebra
        mb = (x + 13 + 4 * celebra * math.sin(t * 9 + fase), lerp(yb - 22, yb - 70, alza))
        palo_top = (mb[0] - 3 + 6 * celebra * math.sin(t * 9 + fase), mb[1] - 30)
        p.trazo([(mb[0], mb[1] + 6), palo_top], w=1.6, amp=0.2)
        bandera_chile(p, palo_top[0], palo_top[1], t, fase, ancho=-26 if n == 7 else 26, fuerza=0.4 + celebra)   # no tapa caras
        tubo(p, [sh_b, ((sh_b[0] + mb[0]) / 2 + 5, (sh_b[1] + mb[1]) / 2 + 2), mb], 7, 6, relleno=CAMISAS[n])
        p.trazo([(mb[0] + 0.5, mb[1] - 5), (mb[0] - 0.5, mb[1] + 6)], w=1.6, amp=0.1)   # el palo pasa por la mano
        puño(p, mb[0], mb[1])
    yf = fondo if fondo is not None else yb                               # el torso baja hasta detrás de la baranda
    torso = [(x - 15, yf), (x - 16, yb - 28), (x - 12, yb - 40), (x - 4, yb - 43), (x + 4, yb - 43), (x + 12, yb - 40), (x + 16, yb - 28), (x + 15, yf)]
    p.trazo(_jit(p, torso, 0.35), w=2.3, cerrado=True, relleno=CAMISAS[n], amp=0)
    p.trazo(_jit(p, [(x - 5, yb - 42), (x - 1, yb - 36), (x + 4, yb - 42)], 0.2), w=1.4, amp=0)
    # cabeza
    cab = [(hx, hy - 13), (hx + 8, hy - 11), (hx + 12, hy - 4), (hx + 12, hy + 5), (hx + 7, hy + 12), (hx - 1, hy + 13),
           (hx - 8, hy + 10), (hx - 12, hy + 3), (hx - 12, hy - 5), (hx - 8, hy - 11)]
    p.trazo(_jit(p, cab, 0.3), w=2.2, cerrado=True, relleno=255, amp=0)
    p.trazo(_jit(p, [(hx + 10, hy - 2), (hx + 15, hy - 3), (hx + 16, hy + 3), (hx + 11, hy + 6)], 0.15), w=1.8, cerrado=True, relleno=255, amp=0)
    if pelo == "rizos":
        for k in range(6):
            a = math.pi * (1.05 + k * 0.16)
            p.elipse(hx + 12 * math.cos(a) + 1, hy - 9 + 6 * math.sin(a), 3.6, 3.2, w=1.5, relleno=90, n=8, amp=0.15)
    elif pelo == "cola":
        p.trazo(_jit(p, [(hx - 12, hy - 2), (hx - 10, hy - 11), (hx, hy - 15), (hx + 9, hy - 12), (hx + 12, hy - 5), (hx + 4, hy - 8), (hx - 4, hy - 6)], 0.2),
                w=1.6, cerrado=True, relleno=90, amp=0)
        p.trazo(_jit(p, [(hx + 10, hy - 6), (hx + 18, hy - 2 + 2 * math.sin(t * 9 + fase)), (hx + 17, hy + 8), (hx + 12, hy + 2)], 0.2),
                w=1.6, cerrado=True, relleno=90, amp=0)
    elif pelo == "gorro":
        p.trazo(_jit(p, [(hx - 12, hy - 4), (hx - 9, hy - 14), (hx + 1, hy - 19), (hx + 10, hy - 14), (hx + 13, hy - 4)], 0.2),
                w=1.8, cerrado=True, relleno=214, amp=0)
        p.trazo([(hx - 12, hy - 4), (hx + 13, hy - 4)], w=2.4, amp=0.2)
        p.elipse(hx + 1, hy - 20, 3, 3, w=1.4, relleno=255, n=8, amp=0.15)
    elif pelo == "calvo":
        for k in range(3):
            p.trazo([(hx + 9 + k, hy - 6 + 2 * k), (hx + 12 + k, hy - 1 + 2 * k)], w=1.1, amp=0.15)
        p.trazo([(hx - 3, hy - 9), (hx + 2, hy - 10)], w=1.0, amp=0.1)
    else:   # chasquilla
        p.trazo(_jit(p, [(hx - 12, hy - 4), (hx - 8, hy - 12), (hx + 1, hy - 15), (hx + 10, hy - 11), (hx + 12, hy - 3), (hx + 6, hy - 8), (hx - 2, hy - 6), (hx - 7, hy - 4)], 0.2),
                w=1.6, cerrado=True, relleno=45, amp=0)
    if pelo == "lentes" or n == 4:
        for ex in (hx - 8, hx - 1):
            p.elipse(ex, hy - 1, 3.6, 3.2, w=1.3, relleno=None, n=10, amp=0.1)
        p.trazo([(hx - 4.5, hy - 1), (hx - 4.4, hy - 1.5)], w=1.2, amp=0.05)
    # cara mirando hacia el orador
    for ex in (hx - 8, hx - 1):
        if celebra > 0.5:
            p.trazo([(ex - 2.2, hy), (ex, hy - 2.8), (ex + 2.2, hy)], w=1.5, amp=0.08)
        else:
            p.elipse(ex, hy - 1, 1.2, 1.8, w=0, relleno=0, n=8, amp=0.05)
    p.trazo([(hx - 11, hy + 1), (hx - 14, hy + 4.5), (hx - 11, hy + 5.5)], w=1.3, amp=0.08)
    p.elipse(hx - 9.5, hy + 6, 2, 1.4, w=0, relleno=236, n=8, amp=0.05)
    if celebra > 0.5:
        p.trazo([(hx - 9, hy + 7.5), (hx + 0.5, hy + 7), (hx - 1.5, hy + 12), (hx - 6.5, hy + 12.5)], w=1.3, cerrado=True, relleno=0, amp=0.08)
    else:
        p.trazo([(hx - 8, hy + 8.5), (hx - 4.5, hy + 10), (hx - 1, hy + 8.5)], w=1.3, amp=0.08)
    # brazos: aplausos
    if tipo == "aplaude":
        sep = (1 - celebra) * 5 + celebra * 5.5 * (1 + math.cos(t * 17 + fase))
        cy = yb - 26 - 10 * celebra
        for sh, sx, el in ((sh_a, -1, (x - 17, yb - 18)), (sh_b, 1, (x + 15, yb - 18))):
            m = (x - 4 + sx * sep, cy)
            tubo(p, [sh, el, m], 7, 6, relleno=CAMISAS[n])
            mano(p, el, m, galon=False)                                    # palmas enfrentadas, dedos arriba
        if celebra > 0.5 and sep < 2.5:                                     # ¡clap!
            for a in (-2.4, -1.57, -0.75):
                p.trazo([(x - 4 + 7 * math.cos(a), cy + 7 * math.sin(a)), (x - 4 + 11 * math.cos(a), cy + 11 * math.sin(a))], w=1.3, amp=0.1)
    elif tipo != "ninguno":
        m = (x - 9, yb - 14)
        tubo(p, [sh_a, (x - 16, yb - 24), m], 7, 6, relleno=CAMISAS[n])
        mano(p, (x - 16, yb - 24), m, galon=False)


PUBLICO = [   # (x, alto de cintura, tipo, pelo, fila) · 30-11-2026: corridos a la izquierda, la última persona entra completa
    (509, 150, "bandera", "gorro", 0), (641, 150, "aplaude", "rizos", 0), (771, 150, "bandera", "chasquilla", 0),
    (466, 178, "aplaude", "calvo", 1), (554, 180, "bandera", "cola", 1), (598, 178, "aplaude", "chasquilla", 1),
    (686, 180, "aplaude", "lentes", 1), (731, 178, "bandera", "rizos", 1), (816, 180, "aplaude", "cola", 1),
]
CLAVES_POL = [(0.0, (0.9, 0.7, 0.6, 0.6)),       # manos en el atril
              (1.1, (0.9, 0.7, 0.6, 0.6)),
              (1.5, (0.9, 0.7, 1.75, 0.15)),      # la izquierda se alza hacia el público
              (2.1, (1.3, 0.5, 1.2, 0.8)),        # la derecha al frente, firme
              (2.7, (0.9, 0.7, 1.8, 0.1)),
              (3.3, (-1.2, -0.3, 1.6, 0.2)),      # brazos abiertos
              (3.9, (1.3, 0.5, 1.1, 0.9)),
              (4.4, (-2.75, 0.1, 0.6, 0.6)),      # la derecha arriba, el índice al cielo
              (4.9, (-2.2, -0.6, 2.2, 0.6)),      # ¡los dos brazos arriba!
              (5.5, (-2.0, -0.9, 0.6, 0.6)),      # saluda con la derecha, abierta hacia afuera
              (7.1, (-2.0, -0.9, 0.6, 0.6)),
              (7.6, (0.9, 0.7, 0.6, 0.6))]        # vuelve a apoyarse: el bucle empalma


def cuadro_politica(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(430, 18, "Mientras tanto, en Política...", 15, ang=-1.5, tinta=60)
    suelo(p)
    celebra = clamp((t - 4.85) / 0.35) * (1 - clamp((t - 7.15) / 0.4))
    for n, (x, yb, tipo, pelo, fila) in enumerate(PUBLICO):               # primero la fila de atrás
        if fila == 0:
            asistente(p, x, yb - 22, t, n, tipo, pelo, celebra, fondo=GROUND - 12)
    for n, (x, yb, tipo, pelo, fila) in enumerate(PUBLICO):
        if fila == 1:
            asistente(p, x, yb, t, n, tipo, pelo, celebra)
    baranda(p)
    if celebra > 0.3:
        p.texto(405, 78, "¡Bravo!", 20, ang=-8)
        if int(t * 4) % 2:
            p.texto(756, 56, "¡Sí!", 17, ang=8)
    # papel picado
    rr = random.Random(7)
    for k in range(30):
        t0, x0, v, giro = rr.uniform(4.9, 6.2), rr.uniform(450, 830), rr.uniform(120, 170), rr.uniform(4, 9)
        if t < t0:
            continue
        y = -6 + (t - t0) * v
        if y > GROUND - 28 or (y < 34 and x0 < 560):                        # ni sobre la baranda ni sobre el título
            continue
        x = x0 + 8 * math.sin((t - t0) * 3 + k)
        a = (t - t0) * giro + k
        w = 3.2 * abs(math.cos(a)) + 0.8
        p.trazo([(x - w, y - 1), (x + w, y + 1)], w=1.8, amp=0.1, tinta=0 if k % 2 else 135)
    # el orador en su atril
    bx, by = 190, 150
    p.esc = (bx, GROUND, K)
    P = por_claves(t, CLAVES_POL)
    if 5.5 <= t < 7.1:                                                    # mueve la mano al saludar
        P = (P[0], P[1] + 0.35 * math.sin((t - 5.5) * 14), P[2], P[3])
    habla = 1.0 <= t < 4.75
    boca = 0.25 + 0.75 * abs(math.sin(t * 13)) * (0.6 + 0.4 * math.sin(t * 3.1))
    cara = "habla" if habla else ("feliz" if t >= 4.75 else "normal")
    persona(p, bx, by, de_pie(bx, by), [(P[0], P[1]), (P[2], P[3])], cara, boca=boca)
    podio(p, bx, by)
    microfono(p, bx, by, habla, t)
    p.esc = None
    return img.resize((W, H), Image.LANCZOS)


ESCENA_POLITICA = cuadro_politica


# ======================= Tecnología: el cofrade pilotea un dron, un robot lo acompaña y llega la idea =======================
def control_remoto(p, ma, mb):
    """Control del dron: entre las dos manos si están juntas; si no, en la mano izquierda."""
    junto = math.dist(ma, mb) < 30
    cx, cy = ((ma[0] + mb[0]) / 2, (ma[1] + mb[1]) / 2) if junto else (mb[0] + 3, mb[1] - 1)
    p.trazo(esquinas([(cx - 12, cy - 5), (cx + 12, cy - 5), (cx + 13, cy + 5), (cx - 13, cy + 5)], 0.12), w=1.8, cerrado=True, relleno=214, amp=0.2)
    p.trazo([(cx + 9, cy - 5), (cx + 12, cy - 16)], w=1.4, amp=0.1)                                  # antena
    p.elipse(cx + 12.3, cy - 17, 1.4, 1.4, w=1.0, relleno=0, n=6, amp=0.05)
    for dx in (-6, 6):
        p.elipse(cx + dx, cy, 2.6, 2.6, w=1.2, relleno=255, n=8, amp=0.1)
        p.punto(cx + dx + 0.6, cy - 0.6, 0.9)


def dron(p, x, y, t, gira, ang=0.0, e=1.35):
    a = math.radians(ang)
    def T(dx, dy):
        dx, dy = dx * e, dy * e
        return (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
    for lx in (-9, 9):                                                    # patas
        p.trazo([T(lx, 3), T(lx * 1.2, 9)], w=1.4, amp=0.1)
        p.trazo([T(lx * 1.2 - 4, 9), T(lx * 1.2 + 4, 9)], w=1.6, amp=0.1)
    p.trazo([T(-22, -3), T(22, -3)], w=2, amp=0.15)                       # brazos
    for rx in (-22, 22):
        p.trazo([T(rx, -3), T(rx, -7)], w=1.6, amp=0.1)
        if gira:
            w = 10 if (int(t * 20) + (rx > 0)) % 2 else 6
            p.elipse(*T(rx, -8), w * e, 1.6 * e, w=1.2, relleno=236, ang=ang, n=10, amp=0.1)
            p.trazo([T(rx - 12, -11), T(rx - 6, -12.5)], w=0.8, amp=0.1)
            p.trazo([T(rx + 6, -12.5), T(rx + 12, -11)], w=0.8, amp=0.1)
        else:
            p.trazo([T(rx - 9, -8), T(rx + 9, -8)], w=1.6, amp=0.1)
    p.elipse(x, y, 13 * e, 5 * e, w=2, relleno=214, ang=ang, n=12, amp=0.2)       # cuerpo
    p.elipse(*T(0, -4), 6 * e, 3.5 * e, w=1.6, relleno=255, ang=ang, n=10, amp=0.15)
    p.elipse(*T(8, 2), 2.2 * e, 2.2 * e, w=1.2, relleno=45, n=8, amp=0.1)        # cámara
    if gira and int(t * 4) % 2:
        p.punto(*T(-10, 1), 1.3)                                          # luz que parpadea


def robot(p, x, t, celebra, mira):
    y0 = GROUND - celebra * 5 * abs(math.sin(t * 7))
    p.trazo(esquinas(_jit(p, [(x - 22, GROUND - 12), (x + 22, GROUND - 12), (x + 22, GROUND), (x - 22, GROUND)], 0.2), 0.1), w=2, cerrado=True, relleno=135, amp=0)
    for k in (-14, 0, 14):
        p.elipse(x + k, GROUND - 6, 3.8, 3.8, w=1.3, relleno=236, n=8, amp=0.1)
    yb = y0 - 12
    sh = (x - 17, yb - 28)
    if celebra > 0.5:                                                     # brazo arriba, saludando
        codo = (x - 28, yb - 38)
        m = (x - 30 + 5 * math.sin(t * 12), yb - 54)
    else:
        codo, m = (x - 23, yb - 18), (x - 22, yb - 8)
    p.trazo([sh, codo, m], w=3.2, amp=0.2)
    p.elipse(m[0], m[1], 3.4, 3.4, w=1.6, relleno=255, n=8, amp=0.1)
    p.trazo([(x + 17, yb - 28), (x + 23, yb - 16), (x + 22, yb - 8)], w=3, amp=0.2)
    p.trazo(esquinas(_jit(p, [(x - 18, yb - 34), (x + 18, yb - 34), (x + 18, yb), (x - 18, yb)], 0.25), 0.08), w=2.2, cerrado=True, relleno=236, amp=0)
    for k, g in ((-8, 0), (0, 135), (8, 0)):
        p.elipse(x + k, yb - 10, 2.4, 2.4, w=1.1, relleno=g if int(t * 3 + k) % 2 else 255, n=8, amp=0.1)
    p.trazo([(x - 10, yb - 22), (x + 10, yb - 22)], w=1.2, amp=0.1)
    p.trazo([(x - 4, yb - 34), (x - 4, yb - 38)], w=2, amp=0.1)
    p.trazo([(x + 4, yb - 34), (x + 4, yb - 38)], w=2, amp=0.1)
    hy = yb - 38
    p.trazo(esquinas(_jit(p, [(x - 17, hy - 24), (x + 17, hy - 24), (x + 17, hy), (x - 17, hy)], 0.2), 0.1), w=2.2, cerrado=True, relleno=255, amp=0)
    p.trazo(esquinas(_jit(p, [(x - 13, hy - 20), (x + 13, hy - 20), (x + 13, hy - 4), (x - 13, hy - 4)], 0.1), 0.12), w=1.2, cerrado=True, relleno=45, amp=0)
    for ex in (-5, 5):
        if celebra > 0.5:
            p.trazo([(x + ex - 3 + mira, hy - 11), (x + ex + mira, hy - 14), (x + ex + 3 + mira, hy - 11)], w=1.6, amp=0.05, tinta=255)
        else:
            p.elipse(x + ex + mira, hy - 12, 2, 2.8, w=0, relleno=255, n=8, amp=0.05)
    p.trazo([(x, hy - 24), (x + 1, hy - 34)], w=1.6, amp=0.1)             # antena
    p.elipse(x + 1, hy - 36, 3, 3, w=1.4, relleno=0 if int(t * 5) % 2 else 255, n=8, amp=0.1)
    if celebra > 0.5:                                                     # ondas de wifi
        for r in (6, 10, 14):
            pts = [(x + 1 + r * math.cos(a), hy - 38 + r * math.sin(a)) for a in (-2.4, -2.0, -1.57, -1.14, -0.74)]
            p.trazo(pts, w=1.3, amp=0.1)


def notebook(p, t, celebra):
    """Mesita con un notebook: el gráfico de tendencias va subiendo y al final aparece la flecha."""
    x0, x1, ym = 692, 812, GROUND - 40
    p.trazo([(x0, ym), (x1, ym)], w=2.6, amp=0.4)
    for x in (x0 + 10, x1 - 10):
        p.trazo([(x, ym), (x - 2, GROUND)], w=2.2, amp=0.3)
    p.trazo(esquinas([(712, ym - 1), (792, ym - 1), (798, ym + 4), (706, ym + 4)], 0.06), w=1.8, cerrado=True, relleno=214, amp=0.2)
    sx0, sy0, sx1, sy1 = 716, ym - 50, 788, ym - 2
    p.trazo(esquinas([(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)], 0.06), w=2, cerrado=True, relleno=255, amp=0.2)
    alturas = (8, 13, 11, 19, 26, 34)
    crec = clamp(t / 4.8)
    for k, hgt in enumerate(alturas):
        hk = hgt * clamp(crec * 1.6 - k * 0.12)
        if hk > 0.5:
            bx0 = sx0 + 7 + k * 10
            p.trazo(esquinas([(bx0, sy1 - 4 - hk), (bx0 + 6, sy1 - 4 - hk), (bx0 + 6, sy1 - 4), (bx0, sy1 - 4)], 0.1), w=1.1, cerrado=True, relleno=135, amp=0.08)
    if celebra > 0.3:
        p.trazo([(sx0 + 8, sy1 - 12), (sx0 + 30, sy1 - 20), (sx0 + 44, sy1 - 18), (sx1 - 8, sy0 + 8)], w=1.8, amp=0.15)
        p.trazo([(sx1 - 15, sy0 + 8), (sx1 - 8, sy0 + 8), (sx1 - 9, sy0 + 15)], w=1.8, amp=0.1)


def ampolleta(p, x, y, esc, t):
    """La idea: ampolleta que se enciende con rayos."""
    if esc <= 0:
        return
    r = 7 * esc
    for k in range(8):
        a = k * math.pi / 4 + t * 1.5
        p.trazo([(x + (r + 3) * math.cos(a), y + (r + 3) * math.sin(a)), (x + (r + 8 * esc) * math.cos(a), y + (r + 8 * esc) * math.sin(a))], w=1.5, amp=0.1)
    p.elipse(x, y, r, r * 1.05, w=1.8, relleno=255, n=12, amp=0.15)
    p.trazo([(x - 2.5 * esc, y + 1), (x - 1, y - 2.5 * esc), (x + 1, y + 1), (x + 2.5 * esc, y - 2.5 * esc)], w=1.1, amp=0.05)   # filamento
    p.trazo(esquinas([(x - 3.6 * esc, y + r - 1), (x + 3.6 * esc, y + r - 1), (x + 3 * esc, y + r + 5 * esc), (x - 3 * esc, y + r + 5 * esc)], 0.1),
            w=1.4, cerrado=True, relleno=135, amp=0.05)


HOLD = (1.0, 1.2, 0.7, 1.1)
CLAVES_TEC = [(0.0, HOLD), (4.55, HOLD),
              (4.85, (-2.75, 0.1, 0.7, 1.1)),       # ¡una idea! apunta a la ampolleta
              (5.6, (-2.75, 0.1, 0.7, 1.1)),
              (5.95, (-2.0, -0.9, 0.7, 1.1)),       # saluda al robot
              (7.1, (-2.0, -0.9, 0.7, 1.1)),
              (7.6, HOLD)]
CLAVES_DRON = [(0.0, (430, 180)), (1.4, (430, 180)), (2.0, (440, 118)), (2.8, (560, 72)), (3.4, (690, 96)),
               (4.0, (580, 58)), (4.6, (330, 60)), (5.2, (360, 52)), (7.0, (360, 52)), (7.6, (430, 180))]


def cuadro_tecnologia(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(470, 18, "Mientras tanto, en Tecnología...", 15, ang=-1.5, tinta=60)
    suelo(p)
    celebra = clamp((t - 4.9) / 0.3) * (1 - clamp((t - 7.2) / 0.35))
    notebook(p, t, celebra)
    dx, dy = por_claves(t, CLAVES_DRON)
    mira = max(-3.0, min(3.0, (dx - 590) / 60))
    robot(p, 590, t, celebra, mira)
    if dy < GROUND - 16:                                                  # sombra del dron
        k = clamp((GROUND - dy) / 140)
        p.elipse(dx, GROUND + 1, 16 * (1 - 0.5 * k), 2.2, w=0, relleno=214, n=10, amp=0.1)
    # el cofrade con el control
    bx, by = 200, 150
    p.esc = (bx, GROUND, K)
    P = por_claves(t, CLAVES_TEC)
    if t < 4.55:
        P = (P[0], P[1], P[2] + 0.08 * math.sin(t * 3), P[3])
    if 5.95 <= t < 7.1:
        P = (P[0], P[1] + 0.35 * math.sin((t - 5.95) * 14), P[2], P[3])
    sorpresa = 4.75 <= t < 5.05
    cara = "sorpresa" if sorpresa else ("feliz" if t >= 5.05 and t < 7.3 else "normal")
    persona(p, bx, by, de_pie(bx, by), [(P[0], P[1]), (P[2], P[3])], cara, objeto=control_remoto,
            gorra_salta=5 * math.sin(clamp((t - 4.75) / 0.3) * math.pi) if 4.75 <= t < 5.05 else 0.0)
    esc = clamp((t - 4.75) / 0.25) * (1 - clamp((t - 7.15) / 0.3))
    ampolleta(p, bx + 3, by - 84, esc * (1 + 0.15 * math.sin(clamp((t - 4.75) / 0.25) * math.pi)), t)
    p.esc = None
    gira = 1.2 <= t < 7.55
    vx = por_claves(t + 0.05, CLAVES_DRON)[0] - dx
    dron(p, dx, dy - (1.5 * math.sin(t * 9) if gira and dy < GROUND - 10 else 0), t, gira, ang=max(-14, min(14, vx * 1.2)))
    if celebra > 0.3 and int(t * 4) % 2:
        p.texto(640, 92, "¡Bip bip!", 16, ang=8)
    return img.resize((W, H), Image.LANCZOS)


# ======================= Emprendimiento: el cofrade lanza su pyme como un cohete de cartón (y aterriza de vuelta) =======================
def ang_para(hombro, objetivo):
    """Ángulos (brazo, codo) para que la mano llegue al objetivo, con el codo hacia abajo."""
    op = [ik(hombro, objetivo, s) for s in (1, -1)]
    codo, m = max(op, key=lambda cm: cm[0][1])
    a = math.atan2(codo[0] - hombro[0], codo[1] - hombro[1])
    return a, math.atan2(m[0] - codo[0], m[1] - codo[1]) - a


REPOSO = (0.1, 0.25, -0.08, 0.15)
_h0 = (HOMBROS[0][0], HOMBROS[0][1])
APUNTA = ang_para(_h0, (18, -3)) + (-0.08, 0.15)       # la mano sobre el botón
APRIETA = ang_para(_h0, (18, 0.5)) + (-0.08, 0.15)     # lo hunde
CLAVES_EMP = [(0.0, REPOSO), (0.5, REPOSO), (0.85, APUNTA), (1.0, APRIETA), (1.15, APUNTA), (1.5, REPOSO),
              (2.55, REPOSO), (2.8, HURRA), (4.5, HURRA), (4.9, REPOSO), (6.9, REPOSO), (7.05, HURRA), (7.3, HURRA),
              (7.6, REPOSO)]
COHETE_X, PLATAFORMA = 540, GROUND - 8


def cajas(p):
    """Cajas de cartón con cinta: la pyme se armó en casa."""
    for x0, y0, x1, y1 in ((36, GROUND - 30, 76, GROUND), (78, GROUND - 26, 114, GROUND), (52, GROUND - 54, 96, GROUND - 30)):
        p.trazo(esquinas(_jit(p, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.3), 0.05), w=2, cerrado=True, relleno=236, amp=0)
        cx = (x0 + x1) / 2
        p.trazo([(cx - 3, y0), (cx - 3, y0 + 9)], w=1.2, amp=0.1)
        p.trazo([(cx + 3, y0), (cx + 3, y0 + 9)], w=1.2, amp=0.1)
        p.trazo([(x0 + 4, y0 + (y1 - y0) * 0.55), (x0 + 12, y0 + (y1 - y0) * 0.55)], w=1.1, amp=0.1)


def puesto(p, t):
    """Puesto de barrio con toldo a rayas y el cartel de ABIERTO."""
    x0, x1, yt = 664, 826, 96
    for x in (x0 + 8, x1 - 8):
        p.trazo([(x, yt + 14), (x + 0.5, GROUND)], w=2.4, amp=0.3)
    toldo = [(x0 - 6, yt), (x1 + 6, yt), (x1 + 2, yt + 16), (x0 - 2, yt + 16)]
    p.trazo(esquinas(_jit(p, toldo, 0.2), 0.05), w=2.2, cerrado=True, relleno=255, amp=0)
    n = 9
    for k in range(n):
        if k % 2 == 0:
            a0, a1 = x0 - 6 + k * (x1 - x0 + 12) / n, x0 - 6 + (k + 1) * (x1 - x0 + 12) / n
            p.trazo([(a0, yt), (a1, yt), (a1 - 0.4, yt + 16), (a0 - 0.4, yt + 16)], w=1.2, cerrado=True, relleno=175, amp=0.05)
    for k in range(n):                                                   # flecos ondulados del toldo
        a0 = x0 - 2 + k * (x1 - x0 + 4) / n
        p.trazo([(a0, yt + 16), (a0 + (x1 - x0 + 4) / n / 2, yt + 22), (a0 + (x1 - x0 + 4) / n, yt + 16)], w=1.6, amp=0.1)
    yc = GROUND - 44
    p.trazo(esquinas(_jit(p, [(x0, yc), (x1, yc), (x1, GROUND), (x0, GROUND)], 0.3), 0.04), w=2.2, cerrado=True, relleno=236, amp=0)
    for y in (yc + 15, yc + 30):
        p.trazo([(x0 + 4, y), (x1 - 4, y)], w=1.0, amp=0.2)
    for k, (bx, h) in enumerate(((684, 14), (700, 18), (716, 12))):     # frascos en el mesón
        p.trazo(esquinas([(bx, yc - h), (bx + 12, yc - h), (bx + 12, yc), (bx, yc)], 0.15), w=1.6, cerrado=True, relleno=255, amp=0.1)
        p.trazo([(bx - 1, yc - h), (bx + 13, yc - h)], w=2.4, amp=0.05)
    caja_reg = [(772, yc - 20), (806, yc - 20), (810, yc), (768, yc)]   # caja registradora
    p.trazo(esquinas(caja_reg, 0.08), w=1.8, cerrado=True, relleno=214, amp=0.1)
    p.trazo(esquinas([(778, yc - 30), (800, yc - 30), (800, yc - 20), (778, yc - 20)], 0.1), w=1.4, cerrado=True, relleno=255, amp=0.1)
    for k in range(3):
        p.punto(780 + k * 8, yc - 12, 1.3)
    sw = 4 * math.sin(t * 3.1)                                           # el cartel se mece
    cx, cy = 745 + sw * 0.4, yt + 40
    p.trazo([(738, yt + 22), (cx - 14, cy - 8)], w=1.0, amp=0.05)
    p.trazo([(752, yt + 22), (cx + 14, cy - 8)], w=1.0, amp=0.05)
    p.trazo(esquinas([(cx - 26, cy - 8), (cx + 26, cy - 8), (cx + 26, cy + 8), (cx - 26, cy + 8)], 0.1), w=1.8, cerrado=True, relleno=255, amp=0.1)
    p.texto(cx, cy, "ABIERTO", 11, ang=sw)


def consola(p, bx, by, hundido, luz):
    """Cajón con el gran botón de despegue y una luz que parpadea."""
    p.trazo(esquinas(_jit(p, [(bx + 12, by + 2), (bx + 36, by + 2), (bx + 37, GROUND), (bx + 11, GROUND)], 0.2), 0.05),
            w=2, cerrado=True, relleno=214, amp=0)
    p.trazo([(bx + 14, by + 10), (bx + 34, by + 10)], w=1.0, amp=0.1)
    p.elipse(bx + 19, by + 1 - (1 - hundido) * 1.6, 5, 2.8 + (1 - hundido) * 1.4, w=1.6, relleno=45, n=12, amp=0.05)
    p.elipse(bx + 30, by - 1, 2.4, 2.4, w=1.2, relleno=0 if luz else 255, n=8, amp=0.05)


def cohete(p, cx, yb, patas, t):
    """Cohete de cartón con cinta, ventanilla y la etiqueta MI PYME. yb: base de las aletas."""
    for sx in (-1, 1):                                                   # patas de aterrizaje
        pie = (lerp(cx + sx * 19, cx + sx * 36, patas), lerp(yb - 8, yb, patas))
        p.trazo([(cx + sx * 16, yb - 24), pie], w=2, amp=0.1)
        p.trazo([(pie[0] - 5, pie[1]), (pie[0] + 5, pie[1])], w=2.2 * patas + 0.1, amp=0.05)
    for sx in (-1, 1):                                                   # aletas
        p.trazo(_jit(p, [(cx + sx * 17, yb - 44), (cx + sx * 31, yb - 16), (cx + sx * 31, yb - 2), (cx + sx * 17, yb - 14)], 0.2),
                w=2, cerrado=True, relleno=135, amp=0)
    p.trazo(esquinas([(cx - 9, yb - 12), (cx + 9, yb - 12), (cx + 12, yb - 2), (cx - 12, yb - 2)], 0.1), w=1.8, cerrado=True, relleno=90, amp=0.05)
    cuerpo = [(cx - 17, yb - 84), (cx + 17, yb - 84), (cx + 17, yb - 12), (cx - 17, yb - 12)]
    p.trazo(esquinas(_jit(p, cuerpo, 0.25), 0.04), w=2.3, cerrado=True, relleno=236, amp=0)
    nariz = [(cx - 17, yb - 84), (cx - 12, yb - 100), (cx - 5, yb - 110), (cx, yb - 113), (cx + 5, yb - 110), (cx + 12, yb - 100), (cx + 17, yb - 84)]
    p.trazo(_jit(p, nariz, 0.2), w=2.2, cerrado=True, relleno=214, amp=0)
    p.trazo([(cx - 17, yb - 30), (cx + 17, yb - 30)], w=1.2, amp=0.15)  # unión del cartón
    p.trazo([(cx + 5, yb - 80), (cx + 13, yb - 72)], w=3.2, amp=0.05, tinta=175)   # parche de cinta
    p.trazo([(cx + 13, yb - 80), (cx + 5, yb - 72)], w=3.2, amp=0.05, tinta=175)
    p.elipse(cx, yb - 62, 8, 8, w=2, relleno=255, n=12, amp=0.1)        # ventanilla
    p.elipse(cx, yb - 62, 5, 5, w=1.2, relleno=214, n=10, amp=0.05)
    p.trazo([(cx - 2.5, yb - 64.5), (cx - 0.5, yb - 66)], w=1.3, amp=0.02, tinta=255)
    p.texto(cx, yb - 46, "MI", 9)
    p.texto(cx, yb - 37, "PYME", 9)


def llama(p, cx, yb, largo, t):
    if largo <= 0:
        return
    f = 1 + 0.18 * math.sin(t * 40) + 0.1 * math.sin(t * 23)
    L = min(largo * f, GROUND + 1 - yb)                                  # nunca atraviesa el suelo
    p.trazo([(cx - 10, yb - 2), (cx - 8, yb + L * 0.45), (cx - 3, yb + L * 0.8), (cx, yb + L), (cx + 3, yb + L * 0.8), (cx + 8, yb + L * 0.45), (cx + 10, yb - 2)],
            w=2, cerrado=True, relleno=255, amp=0.2)
    p.trazo([(cx - 5, yb), (cx - 3, yb + L * 0.4), (cx, yb + L * 0.6), (cx + 3, yb + L * 0.4), (cx + 5, yb)], w=1.3, cerrado=True, relleno=214, amp=0.1)


def humo(p, cx, k, ancho=1.0):
    if k <= 0.02:
        return
    for ox, r in ((-58, 11), (-40, 15), (-20, 18), (0, 20), (20, 18), (40, 15), (58, 11), (-30, 12), (30, 12)):
        rr = r * k * (0.9 if abs(ox) > 25 else 1.0)
        y = GROUND - rr * 0.65 - (8 if ox in (-30, 30) else 0) * k
        p.elipse(cx + ox * ancho * (0.55 + 0.6 * k), y, rr, rr * 0.75, w=1.8, relleno=255, n=12, amp=0.25)


def altura_cohete(t):
    """Cuánto sube el cohete (px hacia arriba): despega a los 2,6 s, sale de cuadro y vuelve a la plataforma a los 7,0 s."""
    if t < 2.6:
        return 0.0
    if t < 4.6:
        return min(330.0, 175 * (t - 2.6) ** 2)
    if t < 7.0:
        u = (t - 4.6) / 2.4
        return 330 * (1 - u) ** 2.2
    return 0.0


def cuadro_emprendimiento(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(470, 18, "Mientras tanto, en Emprendimiento...", 15, ang=-1.5, tinta=60)
    suelo(p)
    cajas(p)
    puesto(p, t)
    p.trazo([(228, GROUND - 1), (330, GROUND - 3), (420, GROUND), (488, GROUND - 2)], w=1.2, amp=0.6)   # cable al cohete
    # plataforma
    p.trazo(esquinas([(492, PLATAFORMA), (588, PLATAFORMA), (588, PLATAFORMA + 5), (492, PLATAFORMA + 5)], 0.05), w=2, cerrado=True, relleno=135, amp=0.1)
    for x in (500, 580):
        p.trazo([(x, PLATAFORMA + 5), (x, GROUND)], w=2, amp=0.1)
    h = altura_cohete(t)
    tiembla = 1.2 * math.sin(t * 60) if 1.6 <= t < 2.65 else (0.8 * math.sin(t * 13) if 4.6 <= t < 7.0 else 0.0)
    yb = PLATAFORMA - h
    patas = 1.0 - clamp((t - 2.9) / 0.4) + clamp((t - 5.6) / 0.6) if t < 7.6 else 1.0
    patas = clamp(patas)
    largo = 0.0
    if 2.6 <= t < 4.2:
        largo = 34
    elif 5.2 <= t < 7.0:
        largo = 10 + 8 * (1 - clamp((t - 6.4) / 0.6))
    if yb > -130:
        llama(p, COHETE_X + tiembla, yb, largo, t)
        if h < 14:                                                       # la plataforma tapa la llama al despegar y aterrizar
            p.trazo(esquinas([(492, PLATAFORMA), (588, PLATAFORMA), (588, PLATAFORMA + 5), (492, PLATAFORMA + 5)], 0.05), w=2, cerrado=True, relleno=135, amp=0.1)
        cohete(p, COHETE_X + tiembla, yb, patas, t)
    k = clamp((t - 2.45) / 0.55) * (1 - clamp((t - 3.7) / 0.9))
    humo(p, COHETE_X, max(k, 0.35 * clamp((t - 1.7) / 0.8) if t < 2.6 else 0.0))   # bocanadas durante la cuenta
    humo(p, COHETE_X, clamp((t - 6.95) / 0.2) * (1 - clamp((t - 7.25) / 0.33)) * 0.55, 0.8)   # polvo al aterrizar
    if 1.2 <= t < 1.6:
        p.texto(452, 72, "3", 32, ang=-4)
    elif 1.65 <= t < 2.05:
        p.texto(452, 72, "2", 32, ang=3)
    elif 2.1 <= t < 2.5:
        p.texto(452, 72, "1", 32, ang=-3)
    elif 2.55 <= t < 3.6:
        p.texto(420, 70, "¡Despegue!", 20, ang=-6)
    elif 6.95 <= t < 7.45:
        p.texto(430, 108, "¡Misión cumplida!", 15, ang=-4)
    # el cofrade
    bx, by0 = 175, 150
    salto = 6 * abs(math.sin((t - 2.85) * 8)) if 2.85 <= t < 4.45 else 0.0
    by = by0 - salto
    p.esc = (bx, GROUND, K)
    P = por_claves(t, CLAVES_EMP)
    if 2.8 <= t < 4.5:
        P = (P[0] + 0.25 * math.sin(t * 16), P[1], P[2] - 0.25 * math.sin(t * 16 + 1), P[3])
    apr = clamp(1 - abs(t - 1.0) / 0.12)
    consola(p, bx, by0, apr, 1.6 <= t < 2.6 and int(t * 6) % 2 == 0)
    if 2.55 <= t < 2.85:
        cara = "sorpresa"
    elif 2.85 <= t < 4.8 or 6.95 <= t < 7.45:
        cara = "feliz"
    else:
        cara = "normal"
    persona(p, bx, by, de_pie(bx, by), [(P[0], P[1]), (P[2], P[3])], cara,
            gorra_salta=5 * math.sin(clamp((t - 2.55) / 0.3) * math.pi) if 2.55 <= t < 2.85 else 0.0)
    p.esc = None
    if 0.95 <= t < 1.4:
        p.texto(248, 128, "¡Clic!", 13, ang=8)
    return img.resize((W, H), Image.LANCZOS)


# ======================= Emprendimiento A: «La primera venta» en el carrito Café Cofrade =======================
def taza(p, x, y, humea=False, t=0.0):
    """Taza de café con asa; (x, y) = base."""
    p.trazo(esquinas([(x - 5, y - 9), (x + 5, y - 9), (x + 4, y), (x - 4, y)], 0.15), w=1.5, cerrado=True, relleno=255, amp=0.05)
    p.trazo([(x + 5, y - 7), (x + 8, y - 6), (x + 8, y - 3), (x + 4.5, y - 2)], w=1.2, amp=0.05)
    p.trazo([(x - 5, y - 9), (x + 5, y - 9)], w=1.8, amp=0.02)
    if humea:
        for k in (-2.5, 2.5):
            o = 1.5 * math.sin(t * 6 + k)
            p.trazo([(x + k, y - 11), (x + k + 2 + o, y - 15), (x + k - 1 + o, y - 19), (x + k + 1, y - 23)], w=1.0, amp=0.1)


def corazon(p, x, y, r):
    if r <= 0:
        return
    p.trazo([(x, y + r), (x - r * 1.1, y - r * 0.1), (x - r * 0.9, y - r * 0.85), (x - r * 0.3, y - r * 0.95), (x, y - r * 0.45),
             (x + r * 0.3, y - r * 0.95), (x + r * 0.9, y - r * 0.85), (x + r * 1.1, y - r * 0.1)], w=1.6, cerrado=True, relleno=175, amp=0.05)


def clienta(p, x, yb, t, ph, camina, mano_obj, feliz, n=1):
    """Clienta que mira a la izquierda, de cuerpo entero. ph: fase del paso; camina: 0 quieta, 1 caminando.
    mano_obj: dónde va su mano (o None para el vaivén al caminar). Devuelve la posición de la mano."""
    yb -= 1.4 * abs(math.sin(ph)) * camina
    for i in (1, 0):
        sw = 0.42 * math.sin(ph + i * math.pi) * camina
        flex = -0.55 * max(0.0, math.sin(ph + i * math.pi + 1.2)) * camina
        rod, pie = pierna((x - 4 + 8 * i, yb + 10), sw, flex, 13)
        tubo(p, [(x - 4 + 8 * i, yb + 10), rod, (pie[0], pie[1] - 2)], 6.5, 5.5, relleno=255)
        p.elipse(pie[0] - 3, pie[1] - 1, 5.5, 3, w=1.4, relleno=0, n=10, amp=0.05)
    p.trazo(_jit(p, [(x - 14, yb - 2), (x + 14, yb - 2), (x + 19, yb + 16), (x - 19, yb + 16)], 0.3), w=2, cerrado=True, relleno=135, amp=0)
    asistente(p, x, yb, t, n, "ninguno", "cola", 0.7 if feliz else 0.0)
    sh = (x - 10, yb - 37)
    if mano_obj is None:
        m = (x - 6 + 7 * math.sin(ph) * camina, yb - 13)
    else:
        m = mano_obj
    codo, m = ik(sh, m, -1, 13, 13)
    if codo[1] < sh[1] - 3:
        codo, m = ik(sh, m, 1, 13, 13)
    tubo(p, [sh, codo, m], 7, 6, relleno=CAMISAS[n])
    mano(p, codo, m, galon=False)
    return m


# ---------- la clienta, v2 (01-12-2026, Germán: «la mujer está muy mal diseñada ... el desplazamiento es muy rápido ... el brazo
# ... se desplaza como si fuese un brazo izquierdo»): cuerpo entero con proporciones del cofrade, dos brazos que se balancean al
# revés que la pierna del mismo lado, paso atado a la distancia recorrida (los pies no patinan) y puede mirar a ambos lados ----------
ZANCADA = 56.0          # avance por ciclo completo de pasos (dos pasos)
PIERNA_C = 18.0         # muslo y canilla de la clienta
BRAZO_C = 13.0


def mano_chica(p, codo, m, d):
    ang = math.atan2(m[1] - codo[1], m[0] - codo[0])
    cx, cy = m[0] + math.cos(ang) * 2.2, m[1] + math.sin(ang) * 2.2
    lado = 1.3 if d > 0 else -1.3                                          # el pulgar va hacia el frente de la clienta
    p.elipse(cx + math.cos(ang + lado) * 3, cy + math.sin(ang + lado) * 3, 2.3, 1.5, w=1.4, relleno=255, ang=math.degrees(ang) - 40 * d, n=8, amp=0.1)
    p.elipse(cx, cy, 4.2, 3.4, w=1.6, relleno=255, ang=math.degrees(ang), n=10, amp=0.15)


def brazos_caminando(ph, k):
    """(brazo, codo) cercano y lejano en el marco «mirando a la derecha». Cada brazo va al revés que su pierna."""
    sw = 0.5 * math.sin(ph) * k
    return (-sw, 0.25 + 0.3 * max(0.0, -sw)), (sw, 0.25 + 0.3 * max(0.0, sw))


def ang_c(hombro, objetivo):
    """Ángulos (brazo, codo) para un brazo de la clienta, en su marco «mirando a la derecha», codo hacia abajo."""
    op = [ik(hombro, objetivo, s_, BRAZO_C, BRAZO_C) for s_ in (1, -1)]
    codo, m = max(op, key=lambda cm: cm[0][1])
    a = math.atan2(codo[0] - hombro[0], codo[1] - hombro[1])
    return a, math.atan2(m[0] - codo[0], m[1] - codo[1]) - a


def clienta2(p, x, d, t, ph, k_paso, brazos, feliz=False, sorbo=False):
    """Clienta de cuerpo entero. x: centro; d: -1 mira a la izquierda, +1 a la derecha. ph: fase del paso; k_paso: 0 quieta, 1 caminando.
    brazos: ((a, b) cercano, (a, b) lejano) en el marco «mirando a la derecha» (a positivo = hacia adelante).
    Devuelve (mano cercana, mano lejana) en el mundo."""
    def W_(dx, dy):
        return (x + d * dx, dy)
    sube = 1.3 * abs(math.sin(ph)) * k_paso                               # el cuerpo baja cuando las piernas se abren
    yh = GROUND - 2 * PIERNA_C - 3 + sube
    # piernas: 0 = cercana (detrás en la pantalla), 1 = lejana; se dibuja primero la lejana
    piernas = []
    for i in (0, 1):
        fase = ph + i * math.pi
        th = 0.42 * math.sin(fase) * k_paso
        flex = (0.85 * max(0.0, math.cos(fase)) + 0.08) * k_paso
        cad = (-2 + 4 * i, yh)
        rod = (cad[0] + PIERNA_C * math.sin(th), cad[1] + PIERNA_C * math.cos(th))
        pie = (rod[0] + PIERNA_C * math.sin(th - flex), rod[1] + PIERNA_C * math.cos(th - flex))
        piernas.append((cad, rod, pie))
    for i in (1, 0):
        cad, rod, pie = piernas[i]
        tubo(p, [W_(*cad), W_(*rod), W_(pie[0], pie[1] - 2)], 6.2, 5.2, relleno=255)
        px, py = W_(pie[0] + 2.5, min(pie[1], GROUND - 1))
        p.trazo(_jit(p, [W_(pie[0] - 3, py - 3.5), W_(pie[0] + 4, py - 3.8), W_(pie[0] + 7.5, py - 1.5), W_(pie[0] + 6.5, py + 0.5), W_(pie[0] - 3.5, py + 0.5)], 0.08),
                w=1.4, cerrado=True, relleno=0, amp=0)
    yc = yh - 28                                                          # hombros
    hom = {"cerca": (-7, yc + 2), "lejos": (6, yc + 2)}
    def brazo_c(cual, ab, relleno):
        a, b = ab
        h = hom[cual]
        codo = (h[0] + BRAZO_C * math.sin(a), h[1] + BRAZO_C * math.cos(a))
        m = (codo[0] + BRAZO_C * math.sin(a + b), codo[1] + BRAZO_C * math.cos(a + b))
        Wh, Wc, Wm = W_(*h), W_(*codo), W_(*m)
        tubo(p, [Wh, Wc, Wm], 6.2, 5.2, relleno=255)
        manga = (lerp(h[0], codo[0], 0.55), lerp(h[1], codo[1], 0.55))
        tubo(p, [Wh, W_(*manga)], 8.4, 8.0, relleno=relleno)              # manga corta del vestido
        mano_chica(p, Wc, Wm, d)
        return Wm
    m_lejos = brazo_c("lejos", brazos[1], 214)
    # vestido: corpiño y falda en A que se mece con el paso
    vuelo = 2.2 * math.sin(ph) * k_paso
    falda = [(-11, yh - 6), (11, yh - 6), (18 + vuelo, yh + 13), (13, yh + 15.5), (0, yh + 16), (-13, yh + 15.5), (-19 + vuelo, yh + 13)]
    p.trazo(_jit(p, [W_(*q) for q in falda], 0.3), w=2.2, cerrado=True, relleno=236, amp=0)
    corp = [(-9, yc), (-4, yc - 3), (5, yc - 3), (10, yc), (11, yh - 5), (-11, yh - 5)]
    p.trazo(_jit(p, [W_(*q) for q in corp], 0.3), w=2.2, cerrado=True, relleno=236, amp=0)
    p.trazo([W_(-11, yh - 5), W_(11, yh - 5)], w=2.4, amp=0.1)          # cinturón
    for dx, dy in ((-5, yh + 4), (6, yh + 9), (-11, yh + 10), (1, yc + 9), (-4, yc + 17), (12, yh + 3)):
        p.punto(*W_(dx, dy), 1.3)                                         # lunares
    p.trazo([W_(1, yc - 3), W_(4, yc + 3), W_(7, yc - 3)], w=1.2, amp=0.05)   # cuello en V
    # cabeza
    hx, hy = 3, yc - 18
    cab = [(hx - 1, hy - 15), (hx + 8, hy - 13), (hx + 13, hy - 6), (hx + 14, hy + 3), (hx + 11, hy + 10), (hx + 5, hy + 14),
           (hx - 3, hy + 14), (hx - 10, hy + 10), (hx - 13, hy + 2), (hx - 12, hy - 7), (hx - 8, hy - 13)]
    pelo_atras = [(hx - 3, hy - 17), (hx - 12, hy - 12), (hx - 16, hy - 2), (hx - 16, hy + 9), (hx - 12, hy + 13), (hx - 5, hy + 12),
                  (hx - 6, hy), (hx + 4, hy - 8)]
    p.trazo(_jit(p, [W_(*q) for q in pelo_atras], 0.2), w=1.8, cerrado=True, relleno=90, amp=0)
    p.trazo(_jit(p, [W_(*q) for q in cab], 0.25), w=2.2, cerrado=True, relleno=255, amp=0)
    flequillo = [(hx - 10, hy - 4), (hx - 9, hy - 12), (hx - 1, hy - 17), (hx + 8, hy - 15), (hx + 13, hy - 8), (hx + 12, hy - 5),
                 (hx + 7, hy - 8), (hx + 2, hy - 6), (hx - 3, hy - 8), (hx - 6, hy - 4)]
    p.trazo(_jit(p, [W_(*q) for q in flequillo], 0.15), w=1.8, cerrado=True, relleno=90, amp=0)
    p.elipse(*W_(hx - 10, hy - 10), 3.2, 2.4, w=1.2, relleno=175, n=8, amp=0.05)   # pinche del pelo
    p.punto(*W_(hx - 4, hy + 6), 1.2)                                       # aro
    for ex in (hx + 4, hx + 10):
        if feliz:
            p.trazo([W_(ex - 2.2, hy + 0.5), W_(ex, hy - 2.2), W_(ex + 2.2, hy + 0.5)], w=1.6, amp=0.03)
        else:
            p.elipse(*W_(ex, hy), 1.3, 1.9, w=0, relleno=0, n=8, amp=0.03)
        p.trazo([W_(ex - 2.2, hy - 4.6), W_(ex, hy - 5.8), W_(ex + 2.2, hy - 5.0)], w=1.0, amp=0.02)   # ceja arqueada y amable
    p.trazo([W_(hx + 13, hy + 1), W_(hx + 16, hy + 4.5), W_(hx + 13, hy + 5.5)], w=1.3, amp=0.05)   # nariz
    p.elipse(*W_(hx + 4, hy + 6), 2.4, 1.5, w=0, relleno=236, n=8, amp=0.05)
    if sorbo:
        p.elipse(*W_(hx + 10, hy + 9.5), 1.6, 1.4, w=1.1, relleno=0, n=8, amp=0.03)
    elif feliz:
        p.trazo(_jit(p, [W_(hx + 5, hy + 8), W_(hx + 13, hy + 7.5), W_(hx + 11.5, hy + 11.5), W_(hx + 7, hy + 12)], 0.05), w=1.3, cerrado=True, relleno=0, amp=0)
    else:
        p.trazo([W_(hx + 6, hy + 8.5), W_(hx + 9.5, hy + 10.5), W_(hx + 12.5, hy + 8.5)], w=1.3, amp=0.05)
    m_cerca = brazo_c("cerca", brazos[0], 214)
    return m_cerca, m_lejos


def carrito(p, abierta, t, bx):
    """Carrito de café: mesón al frente, ruedas, toldo y la cortina metálica que sube (abierta 0 a 1)."""
    x0, x1, ym = bx - 50, bx + 56, 140
    for x in (x0 + 4, x1 - 4):                                            # postes del toldo
        p.trazo([(x, ym), (x, 76)], w=2.2, amp=0.2)
    y0 = 66
    p.trazo(esquinas(_jit(p, [(x0 - 10, y0), (x1 + 10, y0), (x1 + 6, y0 + 13), (x0 - 6, y0 + 13)], 0.2), 0.05), w=2.2, cerrado=True, relleno=255, amp=0)
    n = 8
    for k in range(0, n, 2):
        a0, a1 = x0 - 10 + k * (x1 - x0 + 20) / n, x0 - 10 + (k + 1) * (x1 - x0 + 20) / n
        p.trazo([(a0, y0), (a1, y0), (a1 - 0.5, y0 + 13), (a0 - 0.5, y0 + 13)], w=1.1, cerrado=True, relleno=175, amp=0.05)
    for k in range(n):
        a0 = x0 - 6 + k * (x1 - x0 + 12) / n
        p.trazo([(a0, y0 + 13), (a0 + (x1 - x0 + 12) / n / 2, y0 + 19), (a0 + (x1 - x0 + 12) / n, y0 + 13)], w=1.5, amp=0.1)
    # la cortina metálica tapa la ventana cuando está cerrada
    yc = lerp(ym, 80, abierta)
    if yc > 81:
        p.trazo(esquinas([(x0 + 6, 80), (x1 - 6, 80), (x1 - 6, yc), (x0 + 6, yc)], 0.03), w=2, cerrado=True, relleno=236, amp=0.1)
        for y in range(84, int(yc) - 2, 6):
            p.trazo([(x0 + 8, y), (x1 - 8, y)], w=0.9, amp=0.1)
        p.trazo([(bx - 4, yc - 1), (bx + 10, yc - 1)], w=2.4, amp=0.05)   # manilla
        if yc - 80 > 26:
            p.texto(bx + 3, yc - 22, "CERRADO", 11)
    p.trazo([(x0 + 6, 80), (x1 - 6, 80)], w=3, amp=0.1)                   # rollo de la cortina
    return x0, x1, ym


def meson(p, bx, t, kaching):
    x0, x1, ym = bx - 50, bx + 56, 140
    p.trazo(esquinas(_jit(p, [(x0 - 4, ym), (x1 + 4, ym), (x1 + 4, ym + 5), (x0 - 4, ym + 5)], 0.2), 0.05), w=2, cerrado=True, relleno=135, amp=0)
    p.trazo(esquinas(_jit(p, [(x0, ym + 5), (x1, ym + 5), (x1, 180), (x0, 180)], 0.3), 0.04), w=2.2, cerrado=True, relleno=236, amp=0)
    p.texto(bx + 3, 156, "CAFÉ COFRADE", 11)
    p.trazo([(x0 + 10, 166), (x1 - 10, 166)], w=1.0, amp=0.2)
    for cx in (x0 + 16, x1 - 16):                                         # ruedas
        p.elipse(cx, 186, 9.5, 9.5, w=2.2, relleno=255, n=14, amp=0.15)
        p.elipse(cx, 186, 2.5, 2.5, w=1.2, relleno=0, n=8, amp=0.05)
        a = t * 0.0
        for k in range(3):
            q = a + k * math.pi / 3
            p.trazo([(cx - 8 * math.cos(q), 186 - 8 * math.sin(q)), (cx + 8 * math.cos(q), 186 + 8 * math.sin(q))], w=0.9, amp=0.05)


def caja_registradora(p, bx, kaching):
    x0, ym = bx - 50, 140
    rx = x0 + 10
    pop = 3 * kaching
    p.trazo(esquinas([(rx, ym - 15), (rx + 22, ym - 15), (rx + 24, ym), (rx - 2, ym)], 0.08), w=1.7, cerrado=True, relleno=214, amp=0.05)
    p.trazo(esquinas([(rx + 3, ym - 23), (rx + 19, ym - 23), (rx + 19, ym - 15), (rx + 3, ym - 15)], 0.1), w=1.3, cerrado=True, relleno=255, amp=0.05)
    for k in range(3):
        p.punto(rx + 5 + k * 6, ym - 9, 1.1)
    if pop:
        p.trazo([(rx - 4 - pop, ym - 2), (rx - 4 - pop, ym + 3)], w=1.6, amp=0.05)


def esquina_edificio(p):
    """Esquina de un edificio en el borde derecho: la clienta aparece y desaparece detrás de ella.
    Se dibuja con el pulso fijo (sin el temblor de la pluma): el fondo quieto pesa mucho menos en el GIF."""
    guardado = (p.boil, p.k)
    p.boil, p.k = "esquina", 0
    _esquina(p)
    p.boil, p.k = guardado


def _esquina(p):
    x0, x1 = ESQUINA_X, 800
    p.trazo(esquinas(_jit(p, [(x0, 44), (x1, 44), (x1, GROUND), (x0, GROUND)], 0.3), 0.02), w=2.3, cerrado=True, relleno=236, amp=0)
    for k, y in enumerate(range(58, GROUND - 4, 11)):                   # ladrillos sugeridos
        off = 0 if k % 2 else 9
        for xx in (x0 + 8 + off, x0 + 30 + off):
            p.trazo([(xx, y), (xx + 12, y)], w=0.9, amp=0.2)
    p.trazo([(x0 + 6, 44), (x0 + 6, GROUND)], w=1.2, amp=0.2)             # canto de la esquina
    p.trazo(esquinas([(x0 + 26, 70), (x0 + 60, 70), (x0 + 60, 112), (x0 + 26, 112)], 0.05), w=2, cerrado=True, relleno=175, amp=0.1)
    p.trazo([(x0 + 43, 70), (x0 + 43, 112)], w=1.2, amp=0.1)
    p.trazo([(x0 + 22, 114), (x0 + 64, 114)], w=2.2, amp=0.1)
    p.trazo([(x0 + 14, 44), (x0 + 14, GROUND - 2)], w=1.8, amp=0.3)       # bajada de agua


VENTA_BX = 426                                     # 01-12-2026 (Germán): el carrito al centro de la imagen
VENTA_PARADA = VENTA_BX + 88
VENTA_FUERA = VENTA_PARADA + 4 * ZANCADA            # detrás de la esquina del edificio, a pasos enteros de la parada
ESQUINA_X = 701                                     # borde izquierdo del edificio de la derecha (marco del cofrade)


def pos_clienta(t):
    """(x, mirada, fase del paso, caminando 0 a 1). Sale de detrás del edificio 0,15 a 2,85 s; se da vuelta a los 5,0 y vuelve 5,05 a 7,5 s."""
    def tramo(u):                                         # avance con partida y llegada suaves, sin frenazos
        return u * u * (3 - 2 * u) * 0.35 + u * 0.65
    if t < 0.15:
        return VENTA_FUERA, -1, 0.0, 0.0
    if t < 2.85:
        u = tramo((t - 0.15) / 2.7)
        dist = (VENTA_FUERA - VENTA_PARADA) * u
        return VENTA_FUERA - dist, -1, 2 * math.pi * dist / ZANCADA, 1.0
    if t < 5.05:
        return VENTA_PARADA, (-1 if t < 5.0 else 1), 0.0, 0.0
    if t < 7.5:
        u = tramo((t - 5.05) / 2.45)
        dist = (VENTA_FUERA - VENTA_PARADA) * u
        return VENTA_PARADA + dist, 1, 2 * math.pi * dist / ZANCADA, 1.0
    return VENTA_FUERA, 1, 0.0, 0.0


def cuadro_venta(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(170, 18, "Mientras tanto, en Emprendimiento...", 15, ang=-1.5, tinta=60)
    suelo(p)
    bx, by = VENTA_BX, 150
    p.esc = (bx, GROUND, K)
    abierta = clamp((t - 0.6) / 0.6) * (1 - clamp((t - 6.9) / 0.55))
    # pizarra del menú, a la izquierda del carrito
    mx = bx - 150
    p.trazo([(mx - 24, GROUND), (mx, 120)], w=2, amp=0.2)
    p.trazo([(mx + 24, GROUND), (mx, 120)], w=2, amp=0.2)
    p.trazo(esquinas(_jit(p, [(mx - 22, 124), (mx + 22, 124), (mx + 24, 172), (mx - 24, 172)], 0.2), 0.06), w=2, cerrado=True, relleno=45, amp=0)
    for k_, s_ in enumerate(("MENÚ", "Café", "Té", "Queque")):
        p.texto(mx, 133 + k_ * 10.5, s_, 9 if k_ else 10, tinta=255)
    # el cofrade detrás del mesón
    REP = (0.35, 1.2, 0.2, 1.0)
    SALUDO = (-2.0, -0.9, 0.2, 1.0)
    DEJA = ang_para(HOMBROS[0], (24, 4)) + (0.2, 1.0)
    claves = [(0.0, REP), (1.2, REP), (1.45, SALUDO), (2.1, SALUDO), (2.35, REP), (3.15, REP), (3.4, DEJA), (3.6, DEJA), (3.85, REP),
              (4.25, REP), (4.5, HURRA), (5.7, HURRA), (6.0, REP), (7.6, REP)]
    P = por_claves(t, claves)
    if 1.45 <= t < 2.1:
        P = (P[0], P[1] + 0.35 * math.sin((t - 1.45) * 14), P[2], P[3])
    if 4.5 <= t < 5.7:
        P = (P[0] + 0.2 * math.sin(t * 15), P[1], P[2] - 0.2 * math.sin(t * 15 + 1), P[3])
    cara = "feliz" if (1.35 <= t < 2.3 or 4.3 <= t < 6.1) else ("sorpresa" if 3.5 <= t < 3.75 else "normal")
    salto = 4 * abs(math.sin((t - 4.5) * 8)) if 4.5 <= t < 5.7 else 0.0
    persona(p, bx, by - salto, de_pie(bx, by - salto), [(P[0], P[1]), (P[2], P[3])], cara)
    if 3.15 <= t < 3.6:
        m = manos(bx, by, P)[0]
        taza(p, m[0] + 2, m[1] + 4, True, t)
    kaching = clamp(1 - abs(t - 3.55) / 0.25)
    caja_registradora(p, bx, kaching)
    carrito(p, abierta, t, bx)
    meson(p, bx, t, kaching)
    if 3.6 <= t < 3.95:                                   # la taza se desliza por el mesón hacia la clienta
        taza(p, lerp(bx + 26, bx + 52, suave((t - 3.6) / 0.3)), 140, True, t)
    # la clienta
    x, d, ph, k_paso = pos_clienta(t)
    hombro_c = (-7, GROUND - 2 * PIERNA_C - 3 - 26)       # hombro cercano, marco «mirando a la derecha»
    def hacia(X, Y):                                      # objetivo del mundo → marco de la clienta
        return ang_c(hombro_c, (d * (X - x), Y))
    cerca, lejos = brazos_caminando(ph, k_paso)
    con_taza, sorbo = False, False
    if 2.85 <= t < 5.05:
        cerca, lejos = (0.15, 0.3), (-0.05, 0.25)          # quieta, brazos sueltos
        if 2.95 <= t < 3.2:
            cerca = hacia(x - 20, 126)                     # estira el brazo con la moneda
        elif 3.2 <= t < 3.4:
            cerca = hacia(x - 25, 116)                     # y la lanza hacia la caja
        elif 3.85 <= t < 4.05:
            cerca = hacia(bx + 54, 134)                    # alcanza la taza
        elif 4.05 <= t < 4.4:
            cerca, con_taza = hacia(x - 14, 128), True
        elif 4.4 <= t < 4.85:
            cerca, con_taza, sorbo = hacia(x - 15, 104), True, True   # un sorbo
        elif t >= 4.85:
            cerca, con_taza = hacia(x - 14, 128), True
    elif t >= 5.05:
        cerca, con_taza = hacia(x + 14, 128 - 1.0 * abs(math.sin(ph))), True   # se va con su café
        lejos = brazos_caminando(ph, k_paso)[1]
    if True:
        mc, ml = clienta2(p, x, d, t, ph, k_paso, (cerca, lejos), feliz=4.3 <= t < 7.5, sorbo=sorbo)
        if con_taza:
            taza(p, mc[0] + 0.5 * d, mc[1] + 3, t < 4.9, t)
        if 3.2 <= t < 3.55:                               # la moneda vuela a la caja
            u = (t - 3.2) / 0.35
            moneda(p, lerp(x - 30, bx - 28, u), lerp(114, 118, u) - 30 * math.sin(math.pi * u), giro=t * 9, r=4.2)
        corazon(p, x - 2 * d, 66 - 6 * clamp((t - 4.55) / 0.6), 6 * clamp((t - 4.5) / 0.15) * (1 - clamp((t - 5.3) / 0.2)))
    esquina_edificio(p)
    p.esc = None
    def Tz(X, Y):
        return bx + (X - bx) * K, GROUND + (Y - GROUND) * K
    if 3.5 <= t < 4.05:
        p.texto(*Tz(bx - 98, 104), "¡Ka-ching!", 15, ang=-8)
    if 4.5 <= t < 6.0:
        p.texto(*Tz(bx + 172, 58), "¡Primera venta!", 17, ang=-4)
    if 1.5 <= t < 2.6:
        p.texto(*Tz(bx - 80, 92), "¡Abierto!", 13, ang=-6)
    return img.resize((W, H), Image.LANCZOS)


# ======================= Emprendimiento B: «Manos a la obra», arma su local con martillo =======================
OBRA_BX, OBRA_BY = 212, GROUND - 22 - 46
OBRA_DX = 130                     # la escena se corre a la derecha para quedar centrada
PIVOTE, MEDIO_LETRERO = (288, 110), 50
CLAVES_LETRERO = [(0.0, 0.30), (0.98, 0.30), (1.06, 0.17), (1.58, 0.17), (1.66, 0.05), (2.18, 0.05), (2.28, -0.20), (3.18, -0.20),
                  (3.28, 0.0), (6.72, 0.0), (7.3, 0.30), (7.6, 0.30)]
GOLPES = (1.0, 1.6, 2.2)


def theta_letrero(t):
    return por_claves(t, [(a, (b,)) for a, b in CLAVES_LETRERO])[0]


def punta_letrero(th):
    return (PIVOTE[0] - MEDIO_LETRERO * math.cos(th), PIVOTE[1] + MEDIO_LETRERO * math.sin(th))


def letrero(p, th, encendido):
    c, s_ = math.cos(th), math.sin(th)
    def R_(dx, dy):
        return (PIVOTE[0] + dx * c + dy * s_, PIVOTE[1] - dx * s_ + dy * c)
    pts = [R_(-MEDIO_LETRERO, -8), R_(MEDIO_LETRERO, -8), R_(MEDIO_LETRERO, 8), R_(-MEDIO_LETRERO, 8)]
    p.trazo(esquinas(_jit(p, pts, 0.2), 0.05), w=2.2, cerrado=True, relleno=255 if encendido else 236, amp=0)
    p.texto(*R_(0, 0.5), "MI EMPRESA", 12, ang=math.degrees(th))
    p.punto(*R_(0, -6), 1.4)                                             # clavo del centro
    p.punto(*R_(-MEDIO_LETRERO + 4, -5), 1.1)


def local_obra(p, t, encendido):
    x0, x1, yt = 236, 432, 70
    p.trazo(esquinas(_jit(p, [(x0, yt), (x1, yt), (x1, GROUND), (x0, GROUND)], 0.3), 0.03), w=2.3, cerrado=True, relleno=255, amp=0)
    p.trazo(esquinas(_jit(p, [(x0 - 5, yt - 8), (x1 + 5, yt - 8), (x1 + 5, yt), (x0 - 5, yt)], 0.2), 0.05), w=2, cerrado=True, relleno=175, amp=0)
    for y in range(118, GROUND - 2, 12):                                 # ladrillos sugeridos
        p.trazo([(x1 - 22, y), (x1 - 8, y)], w=0.9, amp=0.2)
    # ventana
    wx0, wx1, wy0, wy1 = 262, 336, 122, 168
    p.trazo(esquinas([(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)], 0.05), w=2.2, cerrado=True, relleno=255 if encendido else 175, amp=0.1)
    p.trazo([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], w=1.4, amp=0.1)
    p.trazo([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], w=1.4, amp=0.1)
    if encendido:                                                        # dos destellos en el vidrio
        for gx, gy in ((wx0 + 6, wy0 + 5), (wx0 + 43, wy0 + 5)):
            p.trazo([(gx, gy + 7), (gx + 6, gy)], w=1.1, amp=0.05)
            p.trazo([(gx + 3, gy + 9), (gx + 9, gy + 2)], w=0.8, amp=0.05)
    p.trazo([(wx0 - 4, wy1 + 2), (wx1 + 4, wy1 + 2)], w=2.4, amp=0.1)
    # puerta con cartelito
    dx0, dx1 = 362, 400
    p.trazo(esquinas([(dx0, 126), (dx1, 126), (dx1, GROUND), (dx0, GROUND)], 0.04), w=2.2, cerrado=True, relleno=214, amp=0.1)
    p.elipse(dx0 + 6, 164, 1.8, 1.8, w=1.2, relleno=0, n=8, amp=0.05)
    p.trazo([(dx0 + 10, 134), (dx1 - 10, 134)], w=0.8, amp=0.05)
    p.trazo([(381, 134), (372, 140)], w=0.8, amp=0.05)
    p.trazo([(381, 134), (390, 140)], w=0.8, amp=0.05)
    p.trazo(esquinas([(368, 140), (394, 140), (394, 150), (368, 150)], 0.1), w=1.3, cerrado=True, relleno=255, amp=0.05)
    p.texto(381, 145.5, "ABIERTO" if encendido else "CERRADO", 6.5)
    # farol sobre el letrero
    lx, ly = 360, 74
    p.trazo([(lx, ly), (lx, ly + 6), (lx - 6, ly + 8)], w=1.4, amp=0.05)
    p.elipse(lx - 9, ly + 10, 4, 3, w=1.4, relleno=255 if encendido else 135, n=8, amp=0.05)
    if encendido:
        for a in (0.9, 1.4, 1.9, 2.4):
            p.trazo([(lx - 9 + 6 * math.cos(a), ly + 10 + 6 * math.sin(a)), (lx - 9 + 11 * math.cos(a), ly + 10 + 11 * math.sin(a))], w=1.1, amp=0.05)


def cajon(p, x0, x1, h):
    p.trazo(esquinas(_jit(p, [(x0, GROUND - h), (x1, GROUND - h), (x1, GROUND), (x0, GROUND)], 0.25), 0.05), w=2.2, cerrado=True, relleno=214, amp=0)
    for y in (GROUND - h * 0.66, GROUND - h * 0.33):
        p.trazo([(x0 + 2, y), (x1 - 2, y)], w=1.0, amp=0.15)
    p.trazo([(x0 + 3, GROUND - h + 2), (x1 - 3, GROUND - 2)], w=1.0, amp=0.15)


def martillo(p, m, ang):
    """Mango desde la mano en la dirección ang; cabeza de fierro perpendicular en la punta."""
    L = 15
    hx, hy = m[0] + L * math.cos(ang), m[1] + L * math.sin(ang)
    p.trazo([(m[0] - 2 * math.cos(ang), m[1] - 2 * math.sin(ang)), (hx, hy)], w=2.6, amp=0.05)
    px, py = -math.sin(ang), math.cos(ang)
    cab = [(hx + 6 * px - 2.6 * math.cos(ang), hy + 6 * py - 2.6 * math.sin(ang)), (hx + 6 * px + 2.6 * math.cos(ang), hy + 6 * py + 2.6 * math.sin(ang)),
           (hx - 5 * px + 2.2 * math.cos(ang), hy - 5 * py + 2.2 * math.sin(ang)), (hx - 5 * px - 2.2 * math.cos(ang), hy - 5 * py - 2.2 * math.sin(ang))]
    p.trazo(cab, w=1.6, cerrado=True, relleno=45, amp=0.03)
    return hx, hy


def pajarito(p, x, y, vuela, t, mira=-1):
    p.elipse(x, y, 5.5, 4.2, w=1.5, relleno=214, n=10, amp=0.05)
    p.elipse(x + mira * 5, y - 4, 3.2, 3.2, w=1.4, relleno=214, n=8, amp=0.05)
    p.punto(x + mira * 6, y - 4.5, 0.8)
    p.trazo([(x + mira * 8, y - 4.5), (x + mira * 11, y - 3.5), (x + mira * 8, y - 2.5)], w=1.1, amp=0.02)
    p.trazo([(x - mira * 5, y - 1), (x - mira * 10, y - 3)], w=1.4, amp=0.05)   # cola
    if vuela:
        a = 6 * math.sin(t * 30)
        p.trazo([(x - 1, y - 2), (x - 6, y - 8 - a), (x - 11, y - 6 - a)], w=1.4, amp=0.05)
        p.trazo([(x + 1, y - 2), (x + 6, y - 8 - a), (x + 11, y - 6 - a)], w=1.4, amp=0.05)
    else:
        p.trazo([(x - 1.5, y + 4), (x - 1.5, y + 6.5)], w=1.0, amp=0.02)
        p.trazo([(x + 1.5, y + 4), (x + 1.5, y + 6.5)], w=1.0, amp=0.02)


def arbol(p, x, t):
    p.trazo([(x - 6, GROUND), (x - 4, 128), (x + 4, 128), (x + 7, GROUND)], w=2.2, cerrado=True, relleno=175, amp=0.3)
    p.trazo([(x, 150), (x + 14, 136)], w=1.8, amp=0.2)
    copa = [(x - 50, 120), (x - 56, 96), (x - 44, 70), (x - 22, 54), (x + 4, 50), (x + 30, 56), (x + 50, 74), (x + 56, 100), (x + 46, 124),
            (x + 22, 136), (x - 4, 138), (x - 30, 134)]
    p.trazo(_jit(p, copa, 1.5), w=2.3, cerrado=True, relleno=236, amp=0.3)
    for cx, cy in ((x - 26, 92), (x + 6, 78), (x + 26, 104), (x - 8, 114), (x + 30, 76), (x - 30, 118)):
        p.trazo([(cx - 5, cy), (cx, cy - 4), (cx + 5, cy)], w=1.1, amp=0.1)


def herramientas(p, bx):
    """Caja de herramientas y un tarro de pintura junto al cajón."""
    x0 = bx - 70
    p.trazo(esquinas([(x0, GROUND - 14), (x0 + 30, GROUND - 14), (x0 + 30, GROUND), (x0, GROUND)], 0.06), w=1.8, cerrado=True, relleno=135, amp=0.1)
    p.trazo([(x0 + 8, GROUND - 14), (x0 + 10, GROUND - 20), (x0 + 20, GROUND - 20), (x0 + 22, GROUND - 14)], w=1.6, amp=0.05)
    p.trazo([(x0 + 2, GROUND - 8), (x0 + 28, GROUND - 8)], w=0.9, amp=0.05)
    p.trazo(esquinas([(bx - 34, GROUND - 16), (bx - 22, GROUND - 16), (bx - 22, GROUND), (bx - 34, GROUND)], 0.15), w=1.6, cerrado=True, relleno=255, amp=0.05)
    p.trazo([(bx - 35, GROUND - 16), (bx - 21, GROUND - 16)], w=2, amp=0.02)
    p.trazo([(bx - 34, GROUND - 10), (bx - 30, GROUND - 6), (bx - 30, GROUND - 2)], w=1.2, amp=0.05, tinta=135)
    p.trazo([(bx - 33, GROUND - 16), (bx - 28, GROUND - 24), (bx - 23, GROUND - 16)], w=1.0, amp=0.05)


def _pose_golpe(hombro, m, ang):
    a, b = ang_para(hombro, m)
    return (a, b, ang)


def cuadro_obra(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(200, 18, "Mientras tanto, en Emprendimiento...", 15, ang=-1.5, tinta=60)
    suelo(p)
    arbol(p, 770, t)
    bx, by = OBRA_BX, OBRA_BY
    p.esc = (bx, GROUND, K, OBRA_DX)
    herramientas(p, bx)
    encendido = 3.45 <= t < 7.35
    local_obra(p, t, encendido)
    th = theta_letrero(t)
    letrero(p, th, encendido)
    # pajarito: llega, se posa sobre el letrero y al despegar lo deja chueco otra vez
    if 4.7 <= t < 7.4:
        if t < 5.35:
            u = suave((t - 4.7) / 0.65)
            px, py, vu = lerp(640, 314, u), lerp(30, 95, u) - 18 * math.sin(math.pi * u), True
        elif t < 6.7:
            px, py, vu = 314, 95 + (math.sin(t * 20) if 5.9 < t < 6.1 else 0), False
        else:
            u = (t - 6.7) / 0.7
            px, py, vu = lerp(314, 640, u), lerp(95, 20, u) - 10 * math.sin(math.pi * u), True
        pajarito(p, px, py, vu, t, mira=-1 if t < 6.7 else 1)
    cajon(p, bx - 17, bx + 17, 22)
    hombro = (bx + HOMBROS[0][0], by + HOMBROS[0][1])
    hom_rel = HOMBROS[0]
    # posiciones de la mano del martillo (relativas al torso) y ángulo del mango
    SOSTIENE = ((6, 6), -1.25)
    ARRIBA = ((-6, -26), -2.1)
    def golpe(th_, suave_=False):
        ex, ey = punta_letrero(th_)
        obj = (ex + 3, ey - 6)                                           # la cabeza del martillo cae sobre la punta del letrero
        dx_, dy_ = obj[0] - hombro[0], obj[1] - hombro[1]
        L = math.hypot(dx_, dy_)
        r = min(29.0, L - 15) / L
        return ((hombro[0] + dx_ * r - bx, hombro[1] + dy_ * r - by), math.atan2(dy_, dx_))
    claves = [(0.0, SOSTIENE), (0.6, SOSTIENE)]
    for tg, thn in zip(GOLPES, (0.17, 0.05, -0.20)):
        claves += [(tg - 0.14, ARRIBA), (tg, golpe(thn)), (tg + 0.2, SOSTIENE)]
    medio = (((6 + golpe(-0.2)[0][0]) / 2, (6 + golpe(-0.2)[0][1]) / 2 - 6), -0.9)
    claves += [(2.95, SOSTIENE), (3.1, medio), (3.22, golpe(0.0)), (3.42, SOSTIENE)]
    def pose_martillo(t_):
        if t_ <= claves[0][0]:
            return claves[0][1]
        for (t0, A), (t1, B) in zip(claves, claves[1:]):
            if t_ < t1:
                u = (t_ - t0) / (t1 - t0)
                u = u * u if B is not SOSTIENE and B is not ARRIBA else suave(u)
                return ((lerp(A[0][0], B[0][0], u), lerp(A[0][1], B[0][1], u)), lerp(A[1], B[1], u))
        return claves[-1][1]
    if 3.6 <= t < 5.0:
        k = clamp((t - 3.6) / 0.25) * (1 - clamp((t - 4.75) / 0.25))
        a0, b0 = ang_para(hom_rel, SOSTIENE[0])
        P = (lerp(a0, HURRA[0], k), lerp(b0, HURRA[1], k), lerp(-0.08, HURRA[2], k), lerp(0.15, HURRA[3], k))
        if k > 0.9:
            P = (P[0] + 0.2 * math.sin(t * 14), P[1], P[2] - 0.2 * math.sin(t * 14 + 1), P[3])
        ang_m = lerp(SOSTIENE[1], -2.5, k)
    else:
        mrel, ang_m = pose_martillo(t)
        a, b = ang_para(hom_rel, mrel)
        P = (a, b, -0.08, 0.15)
    if 2.25 <= t < 2.75 or 6.9 <= t < 7.4:
        cara = "sorpresa"
    elif 3.4 <= t < 6.7:
        cara = "feliz"
    else:
        cara = "normal"
    salto = 3 * abs(math.sin((t - 3.85) * 8)) if 3.85 <= t < 4.75 else 0.0
    persona(p, bx, by - salto, de_pie(bx, by - salto), [(P[0], P[1]), (P[2], P[3])], cara,
            gorra_salta=4 * math.sin(clamp((t - 2.25) / 0.3) * math.pi) if 2.25 <= t < 2.55 else 0.0)
    m = manos(bx, by - salto, P)[0]
    martillo(p, m, ang_m)
    p.esc = None
    def Tz(x, y):
        return bx + (x - bx) * K + OBRA_DX, GROUND + (y - GROUND) * K
    for tg in GOLPES:
        if tg <= t < tg + 0.35:
            ex, ey = punta_letrero(theta_letrero(t))
            p.texto(*Tz(ex + 22, ey - 22), "¡Toc!", 13, ang=-10)
    if 3.22 <= t < 3.55:
        p.texto(*Tz(256, 84), "¡Tic!", 11, ang=-8)
    if 2.3 <= t < 2.9 or 6.9 <= t < 7.45:
        p.texto(*Tz(bx + 30, 52), "¡Uy!", 15, ang=6)
    if 3.5 <= t < 4.8:
        p.texto(*Tz(330, 52), "¡Listo!", 17, ang=-5)
    if 5.6 <= t < 6.2:
        p.texto(*Tz(336, 76), "¡Pío!", 11, ang=8)
    return img.resize((W, H), Image.LANCZOS)


# ======================= Ciencia y Biología Humana: el cofrade en su laboratorio =======================
def microscopio(p):
    """Microscopio clásico sobre el mesón: base, brazo curvo, tubo inclinado con el ocular a la altura del ojo del cofrade."""
    p.trazo(esquinas([(204, 141), (254, 141), (257, 150), (201, 150)], 0.1), w=2.2, cerrado=True, relleno=90, amp=0.1)        # base
    brazo_m = [(246, 141), (250, 124), (249, 108), (242, 96)]
    p.trazo(brazo_m, w=8, amp=0.1)
    p.trazo(brazo_m, w=4.2, amp=0.1, tinta=214)
    p.trazo(esquinas([(207, 127), (251, 127), (251, 132), (207, 132)], 0.06), w=2, cerrado=True, relleno=214, amp=0.05)        # platina
    p.trazo([(212, 125), (232, 125)], w=2.6, amp=0.03, tinta=135)                                                              # portaobjetos
    p.trazo([(214, 125), (220, 122)], w=1.2, amp=0.02)
    p.trazo([(230, 125), (236, 122)], w=1.2, amp=0.02)
    tubo_ = [(191, 89), (199, 82), (234, 112), (227, 119)]                                                                     # tubo inclinado
    p.trazo(esquinas(tubo_, 0.06), w=2.2, cerrado=True, relleno=236, amp=0.05)
    p.trazo([(203, 90), (226, 110)], w=0.9, amp=0.02)
    p.trazo(esquinas([(187, 92), (193, 85), (198, 89), (192, 96)], 0.1), w=1.8, cerrado=True, relleno=45, amp=0.02)              # ocular
    p.trazo(esquinas([(227, 115), (234, 111), (236, 121), (230, 124)], 0.1), w=1.6, cerrado=True, relleno=135, amp=0.02)        # objetivo
    p.trazo([(236, 104), (243, 98)], w=3, amp=0.02)
    p.elipse(250, 116, 5.2, 5.2, w=1.6, relleno=255, n=12, amp=0.05)                                                           # tornillo de foco
    p.elipse(250, 116, 2, 2, w=0, relleno=90, n=8, amp=0.02)


def meson_lab(p, t, burbujas):
    p.trazo(esquinas(_jit(p, [(196, 150), (436, 150), (436, 156), (196, 156)], 0.2), 0.04), w=2.2, cerrado=True, relleno=214, amp=0)
    for x in (206, 426):
        p.trazo([(x, 156), (x - 1, GROUND)], w=2.4, amp=0.3)
    p.trazo([(206, 176), (426, 176)], w=1.4, amp=0.3)
    # vaso de precipitado
    p.trazo(esquinas([(268, 120), (296, 120), (294, 150), (270, 150)], 0.06), w=1.8, cerrado=True, relleno=255, amp=0.1)
    p.trazo(esquinas([(270, 134), (294, 134), (293, 149), (271, 149)], 0.06), w=0, cerrado=True, relleno=175, amp=0.05)
    for k in range(3):
        p.trazo([(272, 128 + 6 * k), (277, 128 + 6 * k)], w=0.9, amp=0.02)
    for k in range(3):                                                    # burbujas que suben
        u = ((t * 0.9 + k * 0.33) % 1.0)
        p.elipse(278 + 6 * k + 2 * math.sin(t * 5 + k), 146 - 26 * u, 1.6 + 0.8 * u, 1.6 + 0.8 * u, w=1.0, relleno=255, n=8, amp=0.02)
    # gradilla con tubos de ensayo
    p.trazo(esquinas([(320, 132), (400, 132), (400, 138), (320, 138)], 0.05), w=1.6, cerrado=True, relleno=135, amp=0.05)
    for k, (h, g) in enumerate(((22, 175), (16, 90), (26, 214), (19, 135))):
        x = 330 + k * 19
        p.trazo(esquinas([(x - 4, 150 - 34), (x + 4, 150 - 34), (x + 4, 150), (x - 4, 150)], 0.3), w=1.5, cerrado=True, relleno=255, amp=0.05)
        p.trazo(esquinas([(x - 4, 150 - h * 0.7), (x + 4, 150 - h * 0.7), (x + 4, 149), (x - 4, 149)], 0.3), w=0, cerrado=True, relleno=g, amp=0.02)
    p.trazo([(320, 150), (400, 150)], w=1.4, amp=0.05)


def burbuja_zoom(p, t, k):
    """Globo de aumento: lo que ve el cofrade por el microscopio. k: 0 a 1 (aparece y se va)."""
    if k <= 0.02:
        return
    for (x, y, r) in ((206, 74, 2.6), (226, 64, 4), (250, 57, 5.5)):
        p.elipse(x, y, r * k, r * k, w=1.4, relleno=255, n=10, amp=0.05)
    cx, cy, R = 316, 62, 46 * k
    p.elipse(cx, cy, R, R, w=2.4, relleno=255, n=20, amp=0.25)
    if k < 0.9:
        return
    if t < 2.6:                                                           # una célula que se divide en dos
        u = clamp((t - 1.5) / 0.9)
        sep = 15 * suave(u)
        for sx in ((-1, 1) if u > 0.35 else (0,)):
            rx = lerp(19, 15, u) if sx else lerp(19, 24, u / 0.35)
            ry = lerp(17, 15, u) if sx else lerp(17, 14, u / 0.35)
            x = cx + sx * sep
            p.elipse(x, cy, rx, ry, w=1.8, relleno=236, n=16, amp=0.3)
            p.elipse(x + 2, cy - 1, 5, 4.5, w=1.4, relleno=135, n=10, amp=0.1)
            for a in (0.6, 2.4, 4.0):
                p.punto(x + 10 * math.cos(a + t), cy + 8 * math.sin(a + t), 0.9)
    else:                                                                 # la doble hélice del ADN gira
        w = (t - 2.6) * 5
        prev = None
        for i_ in range(0, 15):
            x = cx - 34 + i_ * 68 / 14
            y1 = cy + 15 * math.sin(i_ * 0.55 + w)
            y2 = cy - 15 * math.sin(i_ * 0.55 + w)
            if i_ % 2 == 0:
                p.trazo([(x, y1), (x, y2)], w=1.3, amp=0.05, tinta=135)
                p.punto(x, y1, 1.6)
                p.punto(x, y2, 1.6)
            if prev:
                p.trazo([prev[0], (x, y1)], w=2.2, amp=0.05)
                p.trazo([prev[1], (x, y2)], w=2.2, amp=0.05)
            prev = ((x, y1), (x, y2))


def monitor_ecg(p, t, rapido):
    """Monitor de pulso sobre un pedestal con ruedas: la línea late y el número sube con la emoción."""
    x0, x1, y0, y1 = 462, 552, 92, 140
    p.trazo([(507, y1), (507, GROUND - 8)], w=2.4, amp=0.2)
    p.trazo([(490, GROUND - 8), (524, GROUND - 8)], w=2.2, amp=0.1)
    for x in (492, 522):
        p.elipse(x, GROUND - 3, 3.5, 3.5, w=1.4, relleno=255, n=8, amp=0.05)
    p.trazo(esquinas([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.06), w=2.2, cerrado=True, relleno=45, amp=0.15)
    periodo = 0.42 if rapido else 0.8
    pts = []
    for k in range(0, 61):
        x = x0 + 6 + k * (x1 - x0 - 30) / 60
        fase = ((t - k * 0.012) % periodo) / periodo
        y = (y0 + y1) / 2 + 4
        if 0.30 < fase < 0.34:
            y -= 16
        elif 0.34 <= fase < 0.37:
            y += 7
        elif 0.20 < fase < 0.26:
            y -= 3
        pts.append((x, y))
    p.trazo(pts, w=1.4, amp=0.0, tinta=255)
    late = 1 + 0.25 * max(0.0, math.sin(2 * math.pi * (t % periodo) / periodo))
    corazon(p, x1 - 12, y0 + 14, 4.5 * late)
    p.texto(x1 - 12, y1 - 12, "120" if rapido else "72", 9, tinta=255)


def esqueleto(p, t, saluda):
    """Esqueleto de la sala de clases colgado de su pedestal; saluda y castañetea al gritar ¡Eureka!"""
    x, top = 710, 34
    p.trazo([(x, top), (x, GROUND - 6)], w=2.2, amp=0.1)
    p.trazo([(x - 22, GROUND), (x, GROUND - 8), (x + 22, GROUND)], w=2.2, amp=0.1)
    p.trazo([(x, top), (x + 4, top), (x + 4, top + 8)], w=1.6, amp=0.05)
    sx = x + 4
    hy = top + 22
    mand = 2.5 * abs(math.sin(t * 22)) if saluda else 0.0
    p.trazo(_jit(p, [(sx - 11, hy), (sx - 9, hy - 9), (sx, hy - 13), (sx + 9, hy - 9), (sx + 11, hy), (sx + 8, hy + 7), (sx - 8, hy + 7)], 0.2),
            w=2, cerrado=True, relleno=255, amp=0)                     # cráneo
    for ex in (-4.5, 4.5):
        p.elipse(sx + ex, hy - 1, 3, 3.3, w=0, relleno=45, n=8, amp=0.05)
    p.trazo([(sx - 1, hy + 4), (sx, hy + 2), (sx + 1, hy + 4)], w=1.0, amp=0.02)
    p.trazo(esquinas([(sx - 7, hy + 8 + mand), (sx + 7, hy + 8 + mand), (sx + 6, hy + 13 + mand), (sx - 6, hy + 13 + mand)], 0.2),
            w=1.6, cerrado=True, relleno=255, amp=0.05)                # mandíbula
    for k in (-3, 0, 3):
        p.trazo([(sx + k, hy + 8 + mand), (sx + k, hy + 11 + mand)], w=0.8, amp=0.02)
    cuello = hy + 14 + mand * 0.3
    p.trazo([(sx, cuello), (sx, cuello + 58)], w=2.2, amp=0.1)          # columna
    for k in range(5):                                                    # costillas
        y = cuello + 10 + k * 7
        a = 16 - k * 1.2
        p.trazo([(sx, y), (sx - a * 0.7, y - 2), (sx - a, y + 3)], w=1.5, amp=0.05)
        p.trazo([(sx, y), (sx + a * 0.7, y - 2), (sx + a, y + 3)], w=1.5, amp=0.05)
    hom = cuello + 6
    p.trazo([(sx - 16, hom), (sx + 16, hom)], w=1.8, amp=0.05)          # clavículas
    pel = cuello + 58
    p.trazo(_jit(p, [(sx - 12, pel - 4), (sx + 12, pel - 4), (sx + 8, pel + 6), (sx - 8, pel + 6)], 0.2), w=1.8, cerrado=True, relleno=255, amp=0)
    for lx in (-6, 6):                                                    # piernas
        p.trazo([(sx + lx, pel + 6), (sx + lx * 1.1, pel + 40), (sx + lx * 1.15, GROUND - 22)], w=1.8, amp=0.1)
        p.elipse(sx + lx * 1.1, pel + 40, 2.2, 2.2, w=1.2, relleno=255, n=8, amp=0.02)
        p.trazo([(sx + lx * 1.15, GROUND - 22), (sx + lx * 1.15 - 6, GROUND - 19)], w=1.6, amp=0.05)
    # brazos: el de la izquierda de la pantalla saluda al cofrade
    p.trazo([(sx + 16, hom), (sx + 19, hom + 26), (sx + 18, hom + 48)], w=1.8, amp=0.1)
    if saluda:
        o = 6 * math.sin(t * 14)
        codo = (sx - 26, hom - 4)
        mano_ = (sx - 30 + o, hom - 26)
    else:
        codo, mano_ = (sx - 19, hom + 26), (sx - 18, hom + 48)
    p.trazo([(sx - 16, hom), codo, mano_], w=1.8, amp=0.1)
    p.elipse(codo[0], codo[1], 2, 2, w=1.1, relleno=255, n=8, amp=0.02)
    for k in (-2.5, 0, 2.5):                                              # dedos
        p.trazo([mano_, (mano_[0] + k, mano_[1] - 5 if saluda else mano_[1] + 5)], w=1.0, amp=0.02)


def matraz(p, ma, mb, burbujea=0.0, t=0.0):
    """Matraz de Erlenmeyer en la mano cercana, con líquido y burbujas."""
    x, y = ma[0] + 1, ma[1] - 2
    p.trazo(esquinas([(x - 3, y - 16), (x + 3, y - 16), (x + 3, y - 8), (x + 10, y + 8), (x - 10, y + 8), (x - 3, y - 8)], 0.1),
            w=1.6, cerrado=True, relleno=255, amp=0.05)
    p.trazo(esquinas([(x - 6.5, y + 1.5), (x + 6.5, y + 1.5), (x + 9.5, y + 7.5), (x - 9.5, y + 7.5)], 0.1), w=0, cerrado=True, relleno=175, amp=0.02)
    p.trazo([(x - 4, y - 16), (x + 4, y - 16)], w=2, amp=0.02)
    for k in range(3 if burbujea else 0):
        u = ((t * 2.2 + k * 0.33) % 1.0)
        p.elipse(x - 2 + 2 * k + 2 * math.sin(t * 9 + k), y - 16 - 14 * u, 1.4 + u, 1.4 + u, w=1.0, relleno=255, n=8, amp=0.02)


MIRA = (0.3, 0.95, -0.08, 0.15)        # mira por el microscopio, matraz en la mano cercana
EUREKA = (-2.5, -0.5, 2.2, 0.6)
CLAVES_CIE = [(0.0, MIRA), (4.5, MIRA), (4.75, EUREKA), (6.3, EUREKA), (6.75, MIRA), (7.6, MIRA)]


def cuadro_ciencia(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(640, 16, "Mientras tanto, en Ciencia...", 15, ang=-1.5, tinta=60)
    suelo(p)
    eureka = 4.55 <= t < 6.5
    esqueleto(p, t, 4.8 <= t < 6.3)
    monitor_ecg(p, t, 4.6 <= t < 6.6)
    meson_lab(p, t, eureka)
    atras = 18 * (suave(clamp((t - 4.45) / 0.3)) - suave(clamp((t - 6.35) / 0.45)))   # se aparta del microscopio para celebrar
    bx, by = 170 - atras, 150
    p.esc = (170, GROUND, K)
    P = por_claves(t, CLAVES_CIE)
    if 4.75 <= t < 6.3:
        P = (P[0] + 0.15 * math.sin(t * 12), P[1], P[2] - 0.2 * math.sin(t * 12 + 1), P[3])
    salto = 4 * abs(math.sin((t - 4.8) * 8)) if 4.8 <= t < 6.2 else 0.0
    cara = "sorpresa" if 4.45 <= t < 4.8 else ("feliz" if 4.8 <= t < 6.5 else "normal")
    persona(p, bx, by - salto, de_pie(bx, by - salto), [(P[0], P[1]), (P[2], P[3])], cara,
            objeto=lambda p_, ma, mb: matraz(p_, ma, mb, eureka, t),
            gorra_salta=5 * math.sin(clamp((t - 4.45) / 0.3) * math.pi) if 4.45 <= t < 4.75 else 0.0)
    p.esc = None
    microscopio(p)
    kz = clamp((t - 0.7) / 0.3) * (1 - clamp((t - 4.3) / 0.25))
    burbuja_zoom(p, t, kz)
    if 4.7 <= t < 6.0:
        p.texto(270, 40, "¡Eureka!", 22, ang=-6)
    if 5.0 <= t < 6.2:
        p.texto(756, 58, "¡Clac, clac!", 12, ang=8)
    return img.resize((W, H), Image.LANCZOS)


# ---------- Inmobiliario (01-12-2026): «Crecimiento inmobiliario en Chile» ----------
# Germán: «una animación similar a las 5 anteriores ... con el mismo personaje, pero que muestre algo relacionado a la "Crecimiento
# inmobiliario en Chile"». Fórmula nueva (regla 110): un edificio crece en cámara rápida, piso a piso, colgado de una grúa torre, mientras
# el sol cruza el cielo (pasan los días). Al terminar la estructura, los tijerales: la bandera chilena en lo alto, como se celebra en las
# obras de Chile. Cae la noche, se encienden las ventanas y el letrero «SE VENDE» recibe su timbre «VENDIDO». El cofrade lo sigue con
# el plano en la mano y celebra. Al final, la cámara rápida se rebobina para que el bucle empiece de nuevo sin salto.
INM_X0, INM_X1, PISO, PISOS = 404, 536, 15, 7
INM_CX = (INM_X0 + INM_X1) / 2
GRUA_X, PLUMA_Y, PLUMA_X0, PLUMA_X1 = 590, 44, 372, 700
T_PISO0, DT_PISO = 0.8, 0.52                 # el primer piso llega a los 0,8 s; uno cada 0,52 s (cámara rápida)
T_TOPE = T_PISO0 + PISOS * DT_PISO           # 4,44 s: estructura terminada (tijerales)
T_NOCHE, T_VENDIDO, T_REBOBINA = 4.95, 5.7, 6.95


def pisos_en(t):
    """Cuántos pisos están puestos y, si hay uno colgando, su fase (0 a 1) dentro del ciclo de la grúa."""
    if t >= T_REBOBINA:                                                   # rebobinado: los pisos se van de arriba abajo
        quedan = PISOS * (1 - clamp((t - T_REBOBINA) / 0.5))
        return int(math.ceil(quedan - 1e-6)), None
    if t < T_PISO0 - DT_PISO:
        return 0, None
    k = (t - (T_PISO0 - DT_PISO)) / DT_PISO
    n = int(k)
    if n >= PISOS:
        return PISOS, None
    return n, k - n


def grua(p, t, n, fase):
    """Grúa torre: mástil reticulado, pluma, contrapeso, carro y gancho. Devuelve dónde cuelga el gancho."""
    m0, m1 = GRUA_X - 4, GRUA_X + 4
    p.trazo([(m0, GROUND), (m0, PLUMA_Y + 4)], w=1.8, amp=0.2)
    p.trazo([(m1, GROUND), (m1, PLUMA_Y + 4)], w=1.8, amp=0.2)
    for y in range(GROUND - 4, PLUMA_Y + 8, -12):
        p.trazo([(m0, y), (m1, y - 6)], w=0.8, amp=0.1)
        p.trazo([(m1, y - 6), (m0, y - 12)], w=0.8, amp=0.1)
    p.trazo([(PLUMA_X0, PLUMA_Y), (PLUMA_X1, PLUMA_Y)], w=2, amp=0.2)
    p.trazo([(PLUMA_X0 + 6, PLUMA_Y + 5), (PLUMA_X1 - 30, PLUMA_Y + 5)], w=1.2, amp=0.2)
    for x in range(PLUMA_X0 + 6, PLUMA_X1 - 34, 14):
        p.trazo([(x, PLUMA_Y + 5), (x + 7, PLUMA_Y)], w=0.7, amp=0.05)
    p.trazo([(GRUA_X, PLUMA_Y), (GRUA_X, PLUMA_Y - 18)], w=1.6, amp=0.1)              # torreta y tirantes
    p.trazo([(GRUA_X, PLUMA_Y - 18), (PLUMA_X0 + 40, PLUMA_Y)], w=0.8, amp=0.1)
    p.trazo([(GRUA_X, PLUMA_Y - 18), (PLUMA_X1 - 8, PLUMA_Y)], w=0.8, amp=0.1)
    p.trazo(esquinas([(GRUA_X + 6, PLUMA_Y + 5), (GRUA_X + 18, PLUMA_Y + 5), (GRUA_X + 18, PLUMA_Y + 15), (GRUA_X + 6, PLUMA_Y + 15)], 0.1),
            w=1.4, cerrado=True, relleno=236, amp=0.05)                    # cabina
    p.trazo(esquinas([(PLUMA_X1 - 30, PLUMA_Y + 1), (PLUMA_X1 - 4, PLUMA_Y + 1), (PLUMA_X1 - 4, PLUMA_Y + 15), (PLUMA_X1 - 30, PLUMA_Y + 15)], 0.1),
            w=1.6, cerrado=True, relleno=135, amp=0.05)                    # contrapeso
    # ciclo del carro: entra con el piso (0 a 0,35), baja (0,35 a 0,75), sube vacío y vuelve (0,75 a 1)
    lejos, cerca, arriba = PLUMA_X1 - 46, INM_CX, PLUMA_Y + 14
    if fase is None:
        xt, yh, carga = lejos if n < PISOS else lejos, arriba, False
    elif fase < 0.35:
        xt, yh, carga = lerp(lejos, cerca, suave(fase / 0.35)), arriba + 4, True
    elif fase < 0.75:
        asiento = GROUND - PISO * (n + 1) - 10
        xt, yh, carga = cerca, lerp(arriba + 4, asiento, suave((fase - 0.35) / 0.4)), True
    else:
        u = suave((fase - 0.75) / 0.25)
        xt, yh, carga = lerp(cerca, lejos, u), lerp(GROUND - PISO * (n + 1) - 10, arriba, u), False
    p.trazo(esquinas([(xt - 5, PLUMA_Y - 1), (xt + 5, PLUMA_Y - 1), (xt + 5, PLUMA_Y + 4), (xt - 5, PLUMA_Y + 4)], 0.1), w=1.2, cerrado=True, relleno=214, amp=0.03)
    p.trazo([(xt, PLUMA_Y + 4), (xt, yh)], w=0.9, amp=0.05)
    p.trazo([(xt, yh), (xt, yh + 4), (xt + 3, yh + 6), (xt + 5, yh + 3)], w=1.4, amp=0.05)
    if carga:                                                             # el piso colgando, con sus dos eslingas
        y0 = yh + 6
        p.trazo([(xt, yh + 2), (INM_X0 + 10 - INM_CX + xt, y0 + 4)], w=0.7, amp=0.05)
        p.trazo([(xt, yh + 2), (INM_X1 - 10 - INM_CX + xt, y0 + 4)], w=0.7, amp=0.05)
        piso(p, xt - INM_CX, y0 + 4, None, 0)


def piso(p, dx, ytope, luces, n):
    """Un piso del edificio: losa, cuatro ventanas y pilares. ytope: borde de arriba. luces: cuántas ventanas encendidas (None: de día)."""
    x0, x1 = INM_X0 + dx, INM_X1 + dx
    p.trazo(esquinas([(x0, ytope), (x1, ytope), (x1, ytope + PISO), (x0, ytope + PISO)], 0.02), w=1.6, cerrado=True, relleno=255, amp=0.15)
    p.trazo([(x0 - 3, ytope), (x1 + 3, ytope)], w=2.2, amp=0.1)                       # losa
    for i in range(4):
        wx = x0 + 12 + i * 30
        enc = luces is not None and (n * 4 + (i * 3) % 4) < luces
        gris = 236 if luces is None else (255 if enc else 135)
        p.trazo(esquinas([(wx, ytope + 4), (wx + 16, ytope + 4), (wx + 16, ytope + 11), (wx, ytope + 11)], 0.1), w=1.1, cerrado=True, relleno=gris, amp=0.05)
        if enc:
            p.trazo([(wx + 3, ytope + 10), (wx + 7, ytope + 5)], w=0.7, amp=0.03)


def sol_luna(p, t):
    if t < T_NOCHE:                                                       # dos días en cámara rápida
        u = ((t - 0.3) / ((T_NOCHE - 0.3) / 2)) % 1.0 if t >= 0.3 else 0.0
        x, y = lerp(250, 840, u), 70 - 44 * math.sin(math.pi * u)
        p.elipse(x, y, 8, 8, w=1.6, relleno=255, n=12, amp=0.1)
        for k in range(8):
            a = k * math.pi / 4 + t * 2
            p.trazo([(x + 11 * math.cos(a), y + 11 * math.sin(a)), (x + 15 * math.cos(a), y + 15 * math.sin(a))], w=1.1, amp=0.05)
    elif t < T_REBOBINA:                                                  # noche: luna y estrellas
        p.elipse(800, 34, 10, 10, w=1.6, relleno=214, n=14, amp=0.1)
        p.elipse(806, 30, 8, 8, w=0, relleno=255, n=12, amp=0.05)
        for x, y in ((700, 22), (742, 52), (842, 60), (660, 40)):
            p.trazo([(x - 3, y), (x + 3, y)], w=1, amp=0.05)
            p.trazo([(x, y - 3), (x, y + 3)], w=1, amp=0.05)


def ciudad(p):
    """Siluetas de fondo, en gris suave: la ciudad que ya está."""
    for x0, x1, top in ((620, 660, 120), (712, 752, 92), (760, 810, 136), (818, 848, 112)):
        p.trazo(esquinas([(x0, top), (x1, top), (x1, GROUND), (x0, GROUND)], 0.02), w=1.0, cerrado=True, relleno=236, amp=0.2)
        for y in range(top + 8, GROUND - 6, 14):
            for x in range(x0 + 6, x1 - 6, 12):
                p.trazo([(x, y), (x + 5, y)], w=0.7, amp=0.05)


def letrero_venta(p, t):
    p.trazo([(330, GROUND), (330, 140)], w=2, amp=0.1)
    p.trazo(esquinas([(300, 116), (362, 116), (362, 142), (300, 142)], 0.08), w=1.8, cerrado=True, relleno=255, amp=0.1)
    p.texto(331, 129, "SE VENDE", 9)
    if T_VENDIDO <= t < T_REBOBINA:
        k = min(1.0, (t - T_VENDIDO) / 0.12)
        esc = 1.6 - 0.6 * k                                               # el timbre cae y se asienta
        w2, h2 = 32 * esc, 8 * esc
        pts = [(-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2)]
        a = math.radians(-12)
        pts = [(331 + x * math.cos(a) - y * math.sin(a), 129 + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        p.trazo(esquinas(pts, 0.04), w=2, cerrado=True, relleno=255, amp=0.02)
        p.texto(331, 129, "VENDIDO", 10 * esc, ang=12)


def plano(p, ma, mb):
    """Plano de arquitecto en la mano lejana, a la altura del pecho, con el edificio dibujado (tamaño fijo, no se estira con los brazos)."""
    x0, y1 = mb[0] - 4, mb[1] + 3
    x1, y0 = x0 + 24, y1 - 18
    p.trazo(esquinas([(x0, y0), (x1, y0 - 1), (x1 + 1, y1), (x0 + 1, y1 + 1)], 0.06), w=1.4, cerrado=True, relleno=236, amp=0.05)
    p.trazo([(x0 + 1, y0), (x0 + 1, y1)], w=2.4, amp=0.05)                            # el rollo del borde
    bx0, bx1 = x0 + 9, x0 + 17
    p.trazo([(bx0, y1 - 2), (bx0, y0 + 4), (bx1, y0 + 4), (bx1, y1 - 2)], w=0.9, amp=0.05)
    for k in range(3):
        p.trazo([(bx0 + 2, y0 + 7 + 3.2 * k), (bx1 - 2, y0 + 7 + 3.2 * k)], w=0.6, amp=0.03)


PLANO = LEER                                   # lee el plano, como el diario en Economía
APUNTA_ARR = (1.85, 0.0, 0.9, 1.0)             # la mano cercana señala el edificio; la lejana sostiene el plano
FESTEJA = (-2.2, -0.6, 0.9, 1.0)               # levanta la mano libre; el plano sigue en la otra
CLAVES_INM = [(0.0, PLANO), (1.4, PLANO), (1.75, APUNTA_ARR), (3.1, APUNTA_ARR), (3.45, PLANO), (T_TOPE, PLANO),
              (T_TOPE + 0.25, FESTEJA), (T_TOPE + 0.75, PLANO), (T_VENDIDO, PLANO), (T_VENDIDO + 0.2, FESTEJA), (6.7, FESTEJA), (7.1, PLANO)]


def cuadro_inmobiliario(f):
    t = f / FPS
    img = Image.new("L", (W * S, H * S), 255)
    p = Pluma(img, f // 2)
    p.texto(250, 16, "Mientras tanto, en Inmobiliario...", 15, ang=-1.5, tinta=60)
    sol_luna(p, t)
    ciudad(p)
    suelo(p)
    n, fase = pisos_en(t)
    noche = T_NOCHE <= t < T_REBOBINA
    luces = int(clamp((t - T_NOCHE - 0.1) / 0.7) * PISOS * 4) if noche else None
    for i in range(n):
        piso(p, 0, GROUND - PISO * (i + 1), luces, i)
    if n:                                                                 # la puerta de acceso en el primer piso
        p.trazo(esquinas([(INM_CX - 7, GROUND - 13), (INM_CX + 7, GROUND - 13), (INM_CX + 7, GROUND), (INM_CX - 7, GROUND)], 0.1), w=1.3, cerrado=True, relleno=214, amp=0.05)
    if n == PISOS and t >= T_TOPE and t < T_REBOBINA:                     # tijerales: la bandera en lo alto
        techo = GROUND - PISO * PISOS
        sube = suave(clamp((t - T_TOPE) / 0.3))
        p.trazo([(INM_CX, techo), (INM_CX, techo - 26 * sube)], w=1.6, amp=0.05)
        if sube > 0.9:
            bandera_chile(p, INM_CX + 1, techo - 26, t, 0.3, ancho=24, alto=15)
        if T_TOPE + 0.1 <= t < T_TOPE + 1.3:
            p.texto(INM_CX - 70, techo - 18, "¡Tijerales!", 15, ang=-6)
    grua(p, t, n, fase)
    letrero_venta(p, t)
    bx, by = 150, 150
    p.esc = (bx, GROUND, K)
    P = por_claves(t, CLAVES_INM)
    salto = 4 * abs(math.sin((t - T_VENDIDO - 0.2) * 8)) if T_VENDIDO + 0.2 <= t < 6.6 else 0.0
    feliz = (T_TOPE <= t < T_TOPE + 0.8) or (T_VENDIDO <= t < 6.9)
    cara = "sorpresa" if T_VENDIDO - 0.05 <= t < T_VENDIDO + 0.2 else ("feliz" if feliz else "normal")
    persona(p, bx, by - salto, de_pie(bx, by - salto), [(P[0], P[1]), (P[2], P[3])], cara, objeto=lambda p_, ma, mb: plano(p_, ma, mb))
    p.esc = None
    if T_VENDIDO + 0.15 <= t < 6.7:
        p.texto(250, 62, "¡Vendido!", 20, ang=-6)
    return img.resize((W, H), Image.LANCZOS)


def paleta():
    pal = Image.new("P", (1, 1))
    pal.putpalette(sum(([g, g, g] for g in GRISES), []) + [255, 255, 255] * (256 - len(GRISES)))
    return pal


PAPEL_N, TINTA_N = (14, 21, 34), (233, 238, 246)   # modo nocturno de la edición: --papel #0E1522 y --tinta #E9EEF6


def teñir(cuadro_p, papel=PAPEL, tinta=TINTA):
    """Cambia los grises por la mezcla entre la tinta y el papel de la edición (blanco → papel, negro → tinta)."""
    c = cuadro_p.copy()
    c.putpalette(sum(([round(t + (pp - t) * g / 255) for t, pp in zip(tinta, papel)] for g in GRISES), [])
                 + list(papel) * (256 - len(GRISES)))
    return c


ESCENAS = {"economia": lambda f: cuadro(f), "politica": lambda f: cuadro_politica(f), "tecnologia": lambda f: cuadro_tecnologia(f), "emprendimiento": lambda f: cuadro_venta(f),
           # 01-12-2026: Germán eligió «La primera venta»; el cohete y la obra quedan como bocetos descartados
           "cohete": lambda f: cuadro_emprendimiento(f), "obra": lambda f: cuadro_obra(f), "ciencia": lambda f: cuadro_ciencia(f),
           "inmobiliario": lambda f: cuadro_inmobiliario(f)}

QUIETO = {"emprendimiento": 50, "ciencia": 52, "inmobiliario": 60}   # cuadro de la imagen fija (lectores con «reducir movimiento»): la venta, no el carrito cerrado


if __name__ == "__main__":
    escena = sys.argv[1] if len(sys.argv) > 1 else "economia"
    salida = sys.argv[2] if len(sys.argv) > 2 else f"/tmp/flip/{escena}.gif"
    dibujar = ESCENAS[escena]
    pal = paleta()
    grises = [dibujar(f).convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE) for f in range(N)]
    noche = salida.replace(".gif", "-noche.gif")
    for destino, papel, tinta in ((salida, PAPEL, TINTA), (noche, PAPEL_N, TINTA_N)):   # día y noche, mismo dibujo
        cs = [teñir(c, papel, tinta) for c in grises]
        cs[0].save(destino, save_all=True, append_images=cs[1:], duration=1000 // FPS, loop=0, optimize=True, disposal=1)
        cs[QUIETO.get(escena, 0)].convert("RGB").save(destino.replace(".gif", "-quieto.png").replace("-noche-quieto", "-quieto-noche"), optimize=True)
    import os
    print(salida, os.path.getsize(salida), "bytes,", N, "cuadros,", N / FPS, "s")
