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
        ax, ay, k = self.esc
        return ax + (x - ax) * k, ay + (y - ay) * k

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
    else:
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


ESCENAS = {"economia": lambda f: cuadro(f), "politica": lambda f: cuadro_politica(f), "tecnologia": lambda f: cuadro_tecnologia(f)}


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
        cs[0].convert("RGB").save(destino.replace(".gif", "-quieto.png").replace("-noche-quieto", "-quieto-noche"), optimize=True)
    import os
    print(salida, os.path.getsize(salida), "bytes,", N, "cuadros,", N / FPS, "s")
