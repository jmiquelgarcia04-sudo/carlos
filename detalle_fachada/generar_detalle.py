# -*- coding: utf-8 -*-
"""
Detalle constructivo de fachada con balcón y segunda piel móvil.
Construcción 3 · ETSAG · Jordi Miquel García

Genera láminas A1 (841 x 594 mm) en PDF + PNG. Toda la geometría se define
en milímetros reales (modelo) y se dibuja en ventanas a escala 1:10 / 1:5.
Ejes del modelo:  x = perpendicular a fachada (x<0 interior, x>0 exterior)
                  y = cota vertical (0 = suelo terminado de la planta tipo)
                  z = horizontal paralelo a fachada (sólo sección horizontal)
"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D

plt.rcParams["hatch.linewidth"] = 0.3
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42

PT = 72 / 25.4            # puntos por mm de papel
LW_CUT = 0.35 * PT        # línea de corte
LW_MED = 0.25 * PT
LW_THIN = 0.13 * PT       # proyección / auxiliares
LW_HAIR = 0.09 * PT

# ---------------------------------------------------------------- materiales
MAT = {
    "hormigon":  dict(fc="white", hatch="..",   name="Hormigón armado"),
    "mixto":     dict(fc="white", hatch="..",   name="Hormigón losa mixta"),
    "ladrillo":  dict(fc="white", hatch="////", name="Fábrica ladrillo perforado"),
    "mortero":   dict(fc="white", hatch="....", name="Mortero / enfoscado"),
    "ligero":    dict(fc="white", hatch="oo",   name="Mortero aligerado (pendientes)"),
    "lana":      dict(fc="white", hatch=None,   name="Lana mineral", special="lana"),
    "eps":       dict(fc="white", hatch="xxx",  name="Lámina anti-impacto / XPS"),
    "pur":       dict(fc="white", hatch="++",   name="Bloque PUR alta densidad"),
    "pyl":       dict(fc="0.82",  hatch=None,   name="Placa yeso laminado"),
    "yeso":      dict(fc="0.9",   hatch=None,   name="Enlucido de yeso"),
    "gres":      dict(fc="white", hatch="\\\\\\\\", name="Gres porcelánico"),
    "acero":     dict(fc="black", hatch=None,   name="Acero"),
    "inox":      dict(fc="0.25",  hatch=None,   name="Acero inoxidable"),
    "alu":       dict(fc="0.55",  hatch=None,   name="Aluminio"),
    "neopreno":  dict(fc="0.35",  hatch=None,   name="Separador térmico / EPDM"),
    "vidrio":    dict(fc="0.93",  hatch=None,   name="Vidrio"),
    "isokorb":   dict(fc="white", hatch="xx",   name="Cuerpo aislante conector"),
    "aire":      dict(fc="white", hatch=None,   name="Cámara de aire"),
    "sellado":   dict(fc="black", hatch=None,   name="Sellado"),
}


class Model:
    def __init__(self):
        self.items = []

    def poly(self, pts, mat, lw=LW_CUT, z=1):
        self.items.append(("poly", pts, mat, lw, z))

    def rect(self, x0, y0, x1, y1, mat, lw=LW_CUT, z=1):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat, lw, z)

    def line(self, pts, lw=LW_THIN, ls="-", color="black", z=3):
        self.items.append(("line", pts, lw, ls, color, z))

    def circle(self, c, r, mat="acero", lw=LW_THIN, z=4):
        self.items.append(("circle", c, r, mat, lw, z))

    def membrane(self, pts, z=5):
        self.items.append(("line", pts, 0.55 * PT, "-", "black", z))


def lana_curve(x0, y0, x1, y1):
    """Símbolo de lana mineral (bucles) en un rectángulo."""
    w, h = x1 - x0, y1 - y0
    vertical = h >= w
    t_, L = (w, h) if vertical else (h, w)
    p = t_ * 0.55
    n = int(L / p * 40) + 2
    pts = []
    for i in range(n):
        t = i / 40 * 2 * math.pi
        a = (p / (2 * math.pi)) * t - 0.28 * p * math.sin(t)
        b = 0.5 * t_ + 0.45 * t_ * math.cos(t)
        if a > L + p:
            break
        pts.append((x0 + b, y0 + a) if vertical else (x0 + a, y0 + b))
    return pts


def render(ax, model):
    for it in sorted(model.items, key=lambda i: i[-1]):
        if it[0] == "poly":
            _, pts, mat, lw, z = it
            m = MAT[mat]
            ec = "black"
            p = Polygon(pts, closed=True, fc=m["fc"], ec=ec, lw=lw,
                        hatch=m["hatch"], zorder=z)
            ax.add_patch(p)
            if m.get("special") == "lana":
                xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
                c = lana_curve(min(xs), min(ys), max(xs), max(ys))
                ln, = ax.plot([q[0] for q in c], [q[1] for q in c],
                              lw=LW_HAIR * 1.3, color="black", zorder=z + 0.1)
                ln.set_clip_path(p)
        elif it[0] == "line":
            _, pts, lw, ls, color, z = it
            ax.plot([q[0] for q in pts], [q[1] for q in pts], lw=lw, ls=ls,
                    color=color, zorder=z, solid_capstyle="butt")
        elif it[0] == "circle":
            _, c, r, mat, lw, z = it
            ax.add_patch(Circle(c, r, fc=MAT[mat]["fc"], ec="black", lw=lw,
                                zorder=z))


# ======================================================== SECCIÓN VERTICAL
# Capas del cerramiento (x en mm, interior -> exterior)
X_PYL0, X_PYL1 = 0, 15
X_CAM1 = 63
X_LAD1 = 178
X_ENF1 = 188          # cara exterior enfoscado = canto de forjado
X_AIS1 = 288
X_CV1 = 328
X_REV1 = 332
X_BAL0 = 345          # cara interior estructura balcón (junta 13 mm)
X_BAL1 = 1845         # cara exterior viga de borde (fondo balcón 1,50 m)
XA0, XA1 = 1940, 1980  # plano de paneles A
XB0, XB1 = 1995, 2035  # plano de paneles B
H = 3000             # altura entre plantas (dato de proyecto)


def ym(L, x):
    """cota cara superior impermeabilización (pendiente 1,5 % hacia fuera)"""
    return L - 110 - 0.015 * (x - X_BAL0)


def slab(m, L, x_floor_end, x_ceil_end):
    m.rect(-1100, L - 375, X_ENF1, L - 75, "hormigon")
    # pavimento interior: gres 10 + mortero 45 + anti-impacto 20
    m.rect(-1100, L - 75, x_floor_end, L - 55, "eps", LW_THIN)
    m.rect(-1100, L - 55, x_floor_end, L - 10, "mortero", LW_THIN)
    m.rect(-1100, L - 10, x_floor_end, L, "gres", LW_THIN)
    m.rect(-1100, L - 385, x_ceil_end, L - 375, "yeso", LW_THIN)
    # zuncho de borde in situ (línea de junta con prefabricado)
    m.line([(-120, L - 375), (-120, L - 75)], LW_THIN, "--")


def connector(m, L):
    """Conector de rotura de puente térmico acero-hormigón + transición."""
    # armaduras ancladas en zuncho
    for yy in (L - 215, L - 325):
        m.line([(-60, yy), (X_ENF1, yy)], 0.25 * PT, "-")
    m.rect(X_ENF1, L - 345, X_AIS1, L - 195, "isokorb", LW_MED, z=2)
    for yy in (L - 215, L - 325):
        m.rect(X_ENF1, yy - 6, X_AIS1 + 15, yy + 6, "inox", LW_THIN, z=2.5)
    m.rect(X_AIS1, L - 355, X_AIS1 + 15, L - 185, "acero", LW_THIN, z=2.6)
    # perfil de transición (tubo 100.100) atravesando cámara
    m.rect(X_AIS1 + 15, L - 320, X_BAL0, L - 220, "acero", LW_THIN, z=2.6)
    m.rect(X_AIS1 + 21, L - 314, X_BAL0, L - 226, "aire", LW_HAIR, z=2.7)
    # chapa frontal soldada a viga interior
    m.rect(X_BAL0, L - 445, X_BAL0 + 12, L - 200, "acero", LW_THIN, z=2.6)
    # tornillos M16
    for yy in (L - 215, L - 325):
        m.line([(X_AIS1 - 10, yy), (X_AIS1 + 30, yy)], 0.4 * PT, "-", "white", z=2.8)


def upn(m, x_web, L, inward):
    """UPN 160 con alma en x_web; inward=+1 alas hacia +x"""
    top, bot = L - 285, L - 445
    xw0, xw1 = (x_web, x_web + 7.5) if inward > 0 else (x_web - 7.5, x_web)
    m.rect(xw0, bot, xw1, top, "acero", LW_THIN)
    xf = x_web + inward * 65
    m.rect(min(x_web, xf), top - 10.5, max(x_web, xf), top, "acero", LW_THIN)
    m.rect(min(x_web, xf), bot, max(x_web, xf), bot + 10.5, "acero", LW_THIN)


def balcony(m, L, opaque):
    upn(m, X_BAL0 + 12, L, +1)
    upn(m, X_BAL1, L, -1)
    # losa mixta chapa colaborante 120
    m.rect(X_BAL0 + 12, L - 285, X_BAL1, L - 165, "mixto")
    m.line([(X_BAL0 + 12, L - 284), (X_BAL1, L - 284)], 0.3 * PT)
    # tabicas perimetrales chapa 3 mm
    m.rect(X_BAL0, L - 200, X_BAL0 + 3, L - 110, "acero", LW_THIN)
    m.rect(X_BAL1, L - 285, X_BAL1 + 3, L - 105, "acero", LW_THIN)
    # pendientes
    xc0, xc1 = 1700, 1780
    m.poly([(X_BAL0 + 3, L - 165), (xc0, L - 165), (xc0, ym(L, xc0)),
            (X_BAL0 + 3, ym(L, X_BAL0))], "ligero", LW_THIN)
    m.poly([(xc1, L - 165), (X_BAL1, L - 165), (X_BAL1, L - 110),
            (xc1, L - 110)], "ligero", LW_THIN)
    # canaleta lineal inox
    m.poly([(xc0, L - 35), (xc0, L - 150), (xc1, L - 150), (xc1, L - 35),
            (xc1 - 3, L - 35), (xc1 - 3, L - 147), (xc0 + 3, L - 147),
            (xc0 + 3, L - 35)], "inox", LW_THIN, z=3)
    for k in range(6):
        xx = xc0 + 8 + k * 12.5
        m.rect(xx, L - 50, xx + 4, L - 30, "inox", LW_HAIR, z=3)
    # impermeabilización
    pts = [(X_BAL1 + 3, L - 105), (xc1, L - 108), (xc1, L - 147), (xc0, L - 147),
           (xc0, ym(L, xc0)), (X_BAL0 + 3, ym(L, X_BAL0 + 3))]
    # junta en fuelle entre edificio y balcón
    pts += [(X_BAL0, L - 110), (X_BAL0 - 2, L - 135), (X_REV1 + 3, L - 135),
            (X_REV1 + 1, L - 110)]
    if opaque:
        pts += [(X_REV1 + 1, L + 170)]
    else:
        pts += [(320, L - 110), (320, L - 20), (306, L - 20)]
    m.membrane(pts)
    # cordón de respaldo en junta
    m.circle((X_BAL0 - 6, L - 145), 5, "neopreno")
    # pavimento sobre plots
    for x0 in (370, 975, 1580):
        x1 = min(x0 + 600, 1695) if x0 < 1580 else 1695
        m.rect(x0 + 2, L - 50, x1 - 2, L - 30, "gres", LW_THIN, z=3)
    for xp in (375, 975, 1580, 1690):
        yb = ym(L, xp)
        m.rect(xp - 50, yb, xp + 50, yb + 5, "inox", LW_HAIR, z=3)
        m.rect(xp - 12, yb + 5, xp + 12, L - 57, "aire", LW_THIN, z=3)
        m.rect(xp - 45, L - 57, xp + 45, L - 50, "inox", LW_HAIR, z=3)
    # rejilla frente a umbral / remate en opaco
    if not opaque:
        for k in range(3):
            m.rect(323 + k * 15, L - 50, 330 + k * 15, L - 30, "inox", LW_HAIR, z=3)
    else:
        m.poly([(X_REV1 + 3, L - 40), (X_REV1 + 5, L - 40), (X_REV1 + 5, L + 195),
                (X_REV1 - 30, L + 205), (X_REV1 - 30, L + 202),
                (X_REV1 + 3, L + 192)], "alu", LW_THIN, z=6)
    # remate de borde aluminio con goterón
    m.poly([(1765, L - 108), (1872, L - 102), (1872, L - 310), (1862, L - 320),
            (1860, L - 318), (1869, L - 309), (1869, L - 99), (1765, L - 104)],
           "alu", LW_THIN, z=6)
    # falso techo exterior
    m.rect(X_BAL0 + 20, L - 470, 1775, L - 462, "alu", LW_THIN)
    for xx in (420, 1700):
        m.line([(xx, L - 462), (xx, L - 445)], 0.3 * PT)
    # pilar en proyección (fuera del plano de corte)
    for xx in (1745, 1845):
        m.line([(xx, L - 480), (xx, L - 445)], LW_HAIR, "--")
    connector(m, L)


def guides(m, L):
    """Ménsula bajo viga de borde: guía inferior paneles planta L (encima)
    y carril superior paneles planta L-1 (debajo)."""
    m.rect(1790, L - 455, 2050, L - 445, "acero", LW_THIN, z=4)
    m.line([(1810, L - 470), (1810, L - 425)], 0.3 * PT, z=5)
    m.line([(1825, L - 470), (1825, L - 425)], 0.3 * PT, z=5)
    # guías inferiores U inox (encima)
    for xa in (XA0, XB0):
        c = (xa + xa + 40) / 2
        m.poly([(c - 13, L - 445), (c + 13, L - 445), (c + 13, L - 400),
                (c + 10, L - 400), (c + 10, L - 442), (c - 10, L - 442),
                (c - 10, L - 400), (c - 13, L - 400)], "inox", LW_THIN, z=4)
        m.rect(c - 4, L - 432, c + 4, L - 380, "inox", LW_HAIR, z=4)  # pivote
    # carriles superiores (debajo)
    for xa in (XA0, XB0):
        c = (xa + xa + 40) / 2
        m.poly([(c - 22, L - 455), (c + 22, L - 455), (c + 22, L - 510),
                (c + 6, L - 510), (c + 6, L - 505), (c + 18, L - 505),
                (c + 18, L - 459), (c - 18, L - 459), (c - 18, L - 505),
                (c - 6, L - 505), (c - 6, L - 510), (c - 22, L - 510)],
               "alu", LW_THIN, z=4)
        m.circle((c - 8, L - 495), 7, "aire", LW_THIN)
        m.circle((c + 8, L - 495), 7, "aire", LW_THIN)
        m.rect(c - 3, L - 530, c + 3, L - 488, "inox", LW_HAIR, z=4.5)


def panel(m, L):
    """Panel corredero planta L: plano A cortado, plano B en proyección."""
    y0, y1 = L - 380, L + 2470
    m.rect(XA0, y0, XA1, y0 + 20, "alu", LW_THIN)
    m.rect(XA0, y1 - 20, XA1, y1, "alu", LW_THIN)
    m.rect(XA0, L + 1030, XA1, L + 1050, "alu", LW_THIN)   # travesaño
    m.rect(XA1 - 2, y0, XA1, y1, "alu", LW_HAIR)
    m.line([(XA1 + 0.5, y0), (XA1 + 0.5, y1)], LW_THIN, (0, (2, 1.2)))
    m.line([(XA0, y0 + 20), (XA0, y1 - 20)], LW_HAIR, "-")
    # plano B en proyección
    for xx in (XB0, XB1):
        m.line([(xx, y0), (xx, y1)], LW_HAIR, "-")


def railing(m, L):
    yb, yt = L - 430, L + 1070
    m.rect(1878, yb, 1890, yt - 30, "aire", LW_THIN, z=6)          # pletina proy.
    m.rect(1856, yt - 30, 1906, yt, "acero", LW_THIN, z=6)         # pasamanos cortado
    m.rect(1862, yt - 24, 1900, yt - 6, "aire", LW_HAIR, z=6.1)
    m.rect(1874, L + 40, 1894, L + 60, "acero", LW_THIN, z=6)      # pletina inferior
    # casquillos + tornillos a alma de viga
    for yy in (L - 410, L - 330):
        m.rect(X_BAL1 + 3, yy - 8, 1878, yy + 8, "acero", LW_HAIR, z=6)
        m.line([(1830, yy), (1895, yy)], 0.3 * PT, z=6.2)
    for xx in (1882, 1886):
        m.line([(xx, L + 60), (xx, yt - 30)], LW_HAIR, z=5)


def door(m, L):
    """Carpintería corredera: dintel en L+2400, umbral en L."""
    # angular soporte umbral + separador
    m.rect(X_ENF1, L - 160, X_ENF1 + 6, L - 75, "neopreno", LW_HAIR)
    m.poly([(194, L - 160), (202, L - 160), (202, L - 83), (320, L - 83),
            (320, L - 75), (194, L - 75)], "acero", LW_THIN)
    m.rect(202, L - 75, 320, L - 15, "pur", LW_THIN)
    m.rect(188, L - 75, 202, L, "mortero", LW_THIN)
    # marco inferior (umbral RPT)
    m.poly([(200, L - 15), (310, L - 15), (310, L + 5), (300, L + 15),
            (210, L + 15), (200, L + 45)], "alu", LW_THIN)
    m.rect(250, L - 15, 260, L + 15, "neopreno", LW_HAIR)       # RPT
    # hoja cortada (carril interior)
    m.rect(212, L + 15, 252, L + 95, "alu", LW_THIN)
    m.rect(212, L + 2265, 252, L + 2345, "alu", LW_THIN)
    m.rect(219, L + 95, 245, L + 2265, "aire", LW_HAIR)
    for a, b in ((219, 227), (243, 249)):
        m.rect(a, L + 70, b, L + 2290, "vidrio", LW_HAIR, z=2)
    m.rect(227, L + 75, 243, L + 2285, "aire", LW_HAIR, z=1.5)
    # hoja exterior en proyección
    for xx in (258, 298):
        m.line([(xx, L + 15), (xx, L + 2345)], LW_HAIR)
    # marco superior
    m.poly([(200, L + 2345), (210, L + 2345), (210, L + 2385), (300, L + 2385),
            (300, L + 2345), (310, L + 2345), (310, L + 2400), (200, L + 2400)],
           "alu", LW_THIN)
    m.rect(250, L + 2385, 260, L + 2400, "neopreno", LW_HAIR)
    # sellados umbral
    m.rect(306, L - 22, 312, L - 15, "sellado", LW_HAIR, z=6)
    m.line([(188, L), (200, L)], 0.4 * PT, color="0.3")


def head(m, Ls):
    """Dintel bajo forjado de cota Ls (puerta de la planta inferior)."""
    yd = Ls - 600                 # cara superior marco
    ys = Ls - 375                 # cara inferior forjado
    m.poly([(192, yd), (200, yd), (200, ys - 8), (288, ys - 8), (288, ys),
            (192, ys)], "acero", LW_THIN)
    m.rect(288, ys - 8, 300, ys, "neopreno", LW_HAIR)
    m.rect(200, yd, 300, yd + 60, "pur", LW_THIN)
    m.rect(200, yd + 60, 288, ys - 8, "lana")
    # trasdosado interior dintel
    m.rect(177, yd, 192, ys - 10, "pyl", LW_THIN)
    m.rect(-1100, ys - 10, 192, ys, "yeso", LW_THIN)
    # remate dintel con goterón
    m.poly([(300, yd + 62), (300, yd + 58), (336, yd + 2), (342, yd - 10),
            (339, yd - 11), (333, yd + 2), (304, yd + 62)], "alu", LW_THIN, z=6)
    # rejilla ventilación
    m.rect(290, yd + 10, X_CV1, yd + 14, "alu", LW_HAIR)
    m.rect(310, yd + 62, 318, yd + 70, "sellado", LW_HAIR, z=6)


def facade_band_hueco(m, L):
    """Frente de forjado L entre dintel inferior (L-600) y umbral (L)."""
    m.rect(206, L - 375, X_AIS1, L - 118, "lana")
    m.rect(X_ENF1, L - 375, 206, L - 160, "lana")
    # cámara ventilada: subestructura
    m.rect(318, L - 590, X_CV1, L - 125, "alu", LW_HAIR)
    for yy in (L - 160,):
        m.rect(X_AIS1, yy - 30, 318, yy + 30, "alu", LW_THIN)
        m.rect(X_AIS1 - 4, yy - 30, X_AIS1, yy + 30, "neopreno", LW_HAIR)
        m.line([(-40, yy), (300, yy)], 0.3 * PT, z=2)
    # revestimiento (interrumpido en el conector)
    m.rect(X_CV1, L - 590, X_REV1, L - 365, "alu", LW_THIN, z=3)
    m.rect(X_CV1, L - 175, X_REV1, L - 125, "alu", LW_THIN, z=3)
    for yy in (L - 365, L - 182):
        m.rect(X_CV1, yy, X_REV1 + 2, yy + 7, "sellado", LW_HAIR, z=6)
    # remate superior bajo lámina
    m.rect(X_AIS1, L - 125, X_REV1 + 2, L - 118, "alu", LW_HAIR)
    m.rect(X_AIS1, L - 118, 320, L - 110, "aire", LW_HAIR)


def build_vertical(opaque=False):
    m = Model()
    for L in (-H, 0, H):
        if opaque:
            slab(m, L, X_CAM1, X_PYL0)
            # fábrica, apoyo y junta superior
            m.rect(X_CAM1, L - 75, X_LAD1, L + H - 395, "ladrillo")
            m.rect(X_CAM1, L + H - 395, X_LAD1, L + H - 375, "eps", LW_THIN)
            m.rect(X_LAD1 - 2, L + H - 395, X_LAD1 + 4, L + H - 385, "sellado", LW_HAIR)
            m.rect(X_LAD1, L - 75, X_ENF1, L + H - 375, "mortero", LW_THIN)
            # angular antivuelco
            m.poly([(X_CAM1 - 6, L + H - 375), (X_CAM1 - 6, L + H - 455),
                    (X_CAM1, L + H - 455), (X_CAM1, L + H - 381),
                    (X_CAM1 - 50, L + H - 381), (X_CAM1 - 50, L + H - 375)],
                   "acero", LW_THIN, z=4)
            # trasdosado
            m.rect(X_PYL0, L, X_PYL1, L + H - 385, "pyl", LW_THIN)
            for yy in (L, L + H - 385 - 6):
                m.rect(X_PYL1, yy, X_CAM1 - 15, yy + 6, "acero", LW_HAIR)
            m.line([(X_PYL1 + 20, L + 6), (X_PYL1 + 20, L + H - 391)], LW_HAIR, "--")
            # aislamiento continuo
            m.rect(X_ENF1, L - 375, X_AIS1, L + H - 375, "lana")
            # subestructura y revestimiento
            m.rect(318, L + 205, X_CV1, L + H - 125, "alu", LW_HAIR)
            for yy in (L - 160 + H, L + 1300):
                m.rect(X_AIS1, yy - 30, 318, yy + 30, "alu", LW_THIN)
                m.rect(X_AIS1 - 4, yy - 30, X_AIS1, yy + 30, "neopreno", LW_HAIR)
                m.line([(X_CAM1 + 40 if yy == L + 1300 else -40, yy), (300, yy)],
                       0.3 * PT, z=2)
            m.rect(X_CV1, L + 205, X_REV1, L + H - 365, "alu", LW_THIN, z=3)
            m.rect(X_CV1, L + H - 175, X_REV1, L + H - 125, "alu", LW_THIN, z=3)
            for yy in (L + H - 365, L + H - 182):
                m.rect(X_CV1, yy, X_REV1 + 2, yy + 7, "sellado", LW_HAIR, z=6)
            m.rect(X_AIS1, L + 205, X_CV1, L + 209, "alu", LW_HAIR)   # rejilla
            m.rect(X_AIS1, L + H - 125, X_REV1 + 2, L + H - 118, "alu", LW_HAIR)
        else:
            slab(m, L, X_ENF1, 177)
            facade_band_hueco(m, L)
            door(m, L)
            head(m, L)
        balcony(m, L, opaque)
        guides(m, L)
        panel(m, L)
        railing(m, L)
    if opaque:  # aislamiento retorno sobre zócalo
        pass
    return m


# ======================================================= SECCIÓN HORIZONTAL
# corte a +1,00 m. Eje de pilar/medianera en z = 0; eje del hueco en z = 2000
ZJ = 760          # cara de jamba de fábrica
ZP = 4000 / 2


def build_horizontal():
    m = Model()
    z0 = -400
    # medianera entre viviendas (s/ proyecto)
    m.rect(-1100, -90, X_CAM1, 90, "ladrillo")
    m.rect(-1100, 90, -15, 105, "pyl", LW_THIN)
    m.rect(-1100, -105, -15, -90, "pyl", LW_THIN)
    # trasdosado + fábrica + enfoscado
    m.rect(X_PYL0, 105, X_PYL1, ZJ - 15, "pyl", LW_THIN)
    m.rect(X_PYL0, z0, X_PYL1, -105, "pyl", LW_THIN)
    m.rect(-15, 90, X_PYL0, 105, "pyl", LW_THIN)
    m.rect(-15, -105, X_PYL0, -90, "pyl", LW_THIN)
    for zz in (300, 600):
        m.rect(X_PYL1, zz - 24, X_PYL1 + 48, zz + 24, "aire", LW_HAIR)
        m.rect(X_PYL1, zz - 24, X_PYL1 + 48, zz - 22, "acero", LW_HAIR)
        m.rect(X_PYL1, zz + 22, X_PYL1 + 48, zz + 24, "acero", LW_HAIR)
    m.rect(X_CAM1, z0, X_LAD1, ZJ, "ladrillo")
    # mocheta interior: PYL en retorno de jamba
    m.rect(X_PYL0, ZJ - 15, 196, ZJ, "pyl", LW_THIN)
    m.rect(X_LAD1, z0, X_ENF1, ZJ - 20, "mortero", LW_THIN)
    m.rect(X_ENF1, z0, X_AIS1, ZJ - 20, "lana")
    # cámara + subestructura + revestimiento
    for zz in (-50, 450):
        m.rect(X_AIS1, zz - 25, X_CV1, zz + 25, "aire", LW_HAIR)
        m.poly([(X_AIS1, zz - 25), (X_CV1, zz - 25), (X_CV1, zz - 22),
                (X_AIS1 + 3, zz - 22), (X_AIS1 + 3, zz + 25), (X_AIS1, zz + 25)],
               "alu", LW_HAIR)
    m.rect(X_CV1, z0, X_REV1, 690, "alu", LW_THIN)
    # remate de jamba exterior (aluminio plegado)
    m.poly([(X_REV1, 690), (X_REV1, 694), (314, 694), (314, ZJ + 10),
            (310, ZJ + 10), (310, 690)], "alu", LW_THIN, z=4)
    m.rect(X_AIS1, 694, 310, ZJ - 20, "lana")
    # carpintería: marco de jamba
    m.poly([(200, ZJ - 20), (310, ZJ - 20), (310, ZJ + 40), (300, ZJ + 40),
            (300, ZJ + 10), (210, ZJ + 10), (210, ZJ + 40), (200, ZJ + 40)],
           "alu", LW_THIN)
    m.rect(250, ZJ - 20, 260, ZJ + 10, "neopreno", LW_HAIR)
    # escuadra fijación + espuma + cintas
    m.rect(X_LAD1, ZJ - 20, 200, ZJ, "aire", LW_HAIR)
    m.poly([(X_LAD1 - 40, ZJ - 26), (X_LAD1 + 22, ZJ - 26), (X_LAD1 + 22, ZJ - 20),
            (X_LAD1 - 34, ZJ - 20)], "acero", LW_HAIR)
    m.line([(196, ZJ - 1), (205, ZJ - 18)], 0.5 * PT, color="0.2", z=6)
    m.rect(306, ZJ + 10, 316, ZJ + 18, "sellado", LW_HAIR, z=6)
    # hojas correderas (A interior fija contra jamba en posición cerrada)
    def leaf(xa, za, zb):
        m.rect(xa, za, xa + 40, za + 70, "alu", LW_THIN)
        m.rect(xa, zb - 70, xa + 40, zb, "alu", LW_THIN)
        for a, b in ((xa + 7, xa + 15), (xa + 31, xa + 37)):
            m.rect(a, za + 45, b, zb - 45, "vidrio", LW_HAIR, z=0.9)
        m.rect(xa + 15, za + 50, xa + 31, zb - 50, "aire", LW_HAIR, z=0.8)
    leaf(212, ZJ + 15, ZP + 40)
    leaf(258, ZP - 40, ZP + 1300)
    # balcón (por debajo del corte): proyección
    m.line([(X_BAL0, z0), (X_BAL0, 3000)], LW_THIN)
    m.line([(X_BAL1 + 3, z0), (X_BAL1 + 3, 3000)], LW_THIN)
    for xx in (370, 975, 1580, 1695):
        m.line([(xx, 60), (xx, 3000)], LW_HAIR, "-", "0.5")
    for zz in (660, 1260, 1860, 2460):
        m.line([(370, zz), (1695, zz)], LW_HAIR, "-", "0.5")
    m.line([(1700, 60), (1700, 3000)], LW_HAIR)
    m.line([(1780, 60), (1780, 3000)], LW_HAIR)
    # pilar tubo 100.100.5 en eje z = 0
    m.rect(1745, -50, X_BAL1, 50, "acero", LW_CUT)
    m.rect(1750, -45, X_BAL1 - 5, 45, "aire", LW_HAIR)
    # bajante junto a pilar
    m.circle((1700, -95), 25, "aire", LW_THIN)
    # separador entre balcones (bastidor + chapa perforada)
    m.rect(X_BAL0 + 30, -20, 1745, 20, "aire", LW_THIN)
    m.rect(X_BAL0 + 30, -20, X_BAL0 + 70, 20, "alu", LW_THIN)
    m.line([(X_BAL0 + 70, 0), (1745, 0)], LW_THIN, (0, (2, 1.2)))
    # barandilla: pletinas cortadas
    for zz in (60, 1060, 2060):
        m.rect(1878, zz - 30, 1890, zz + 30, "acero", LW_THIN)
    for k in range(int((2050 - 120) / 110)):
        zz = 120 + k * 110
        m.rect(1880, zz - 10, 1888, zz + 10, "acero", LW_HAIR)
    m.line([(1856, z0), (1856, 3000)], LW_HAIR, "--")
    m.line([(1906, z0), (1906, 3000)], LW_HAIR, "--")
    # paneles: carril A (1 hoja visible) y B
    def spanel(xa, za, zb, ls="-"):
        if ls == "-":
            m.rect(xa, za, xa + 40, za + 20, "alu", LW_THIN)
            m.rect(xa, zb - 20, xa + 40, zb, "alu", LW_THIN)
            m.line([(xa + 41, za), (xa + 41, zb)], LW_THIN, (0, (2, 1.2)))
            m.line([(xa, za + 20), (xa, zb - 20)], LW_HAIR)
        else:
            m.rect(xa, za, xa + 40, zb, "aire", LW_HAIR)
            m.items[-1] = m.items[-1]
            m.line([(xa + 20, za), (xa + 20, zb)], LW_HAIR, ":")
    spanel(XA0, 60, 1040)
    spanel(XB0, 1000, 1980)
    spanel(XA0, 1020, 2000, "--")
    # guías (por encima / debajo) en proyección
    for xa in (XA0, XB0):
        m.line([(xa + 7, z0), (xa + 7, 3000)], LW_HAIR, "--")
        m.line([(xa + 33, z0), (xa + 33, 3000)], LW_HAIR, "--")
    # eje de simetría
    m.line([(-1100, ZP), (2150, ZP)], LW_HAIR, (0, (12, 3, 2, 3)))
    m.line([(-1100, 0), (2150, 0)], LW_HAIR, (0, (12, 3, 2, 3)))
    return m


# ================================================================ ANOTACIÓN
LEGEND = {
    1: "Placa de yeso laminado 15 mm",
    2: "Cámara instalaciones 48 mm, perfilería acero galv. (montantes 48 c/600)",
    3: "Fábrica ladrillo perforado 1/2 pie, 115 mm (sin función portante)",
    4: "Enfoscado mortero hidrófugo 10 mm (capa de hermeticidad al aire)",
    5: "Lana mineral hidrofugada 100 mm, λ≤0,035 W/mK, A1, fijación mecánica",
    6: "Cámara de aire ventilada 40 mm",
    7: "Subestructura aluminio: ménsula + perfil vertical, con separador térmico; anclaje M10",
    8: "Panel composite aluminio 4 mm, núcleo mineral A2-s1,d0, junta abierta 10 mm",
    9: "Forjado prefabricado de hormigón (s/proyecto, canto supuesto 300) con zuncho de borde in situ",
    10: "Pavimento interior: gres 10 + mortero 45 + lámina anti-impacto 20 (total 75)",
    11: "Junta fábrica-forjado 20 mm: banda elástica + sellado",
    12: "Angular antivuelco de fábrica L 50.6 c/1200",
    13: "Carpintería corredera aluminio RPT, 2 hojas / 2 carriles, marco 110 mm",
    14: "Vidrio doble 4+4 / 16 argón / 6 bajo emisivo (30 mm)",
    15: "Bloque PUR alta densidad (premarco aislante), 60 mm",
    16: "Angular acero galv. L 80.8 + separador térmico (soporte de umbral y dintel)",
    17: "Espuma PU + cinta hermética interior (barrera de vapor)",
    18: "Cinta EPDM exterior + sellado silicona neutra con fondo de junta",
    19: "Remate de dintel aluminio plegado 2 mm con goterón + rejilla de ventilación",
    20: "Impermeabilización lámina EPDM 1,5 mm (adherida), solapes ≥ 100 mm",
    21: "Junta edificio–balcón 13 mm: fuelle EPDM + cordón de respaldo",
    22: "Rejilla lineal drenante frente al umbral (permite reducir el remonte)",
    23: "Mortero aligerado de pendientes, 1,5 % hacia el borde exterior",
    24: "Losa mixta chapa colaborante 120 mm, tabicas chapa 3 mm",
    25: "Gres porcelánico 600.600.20 sobre plots regulables (junta abierta 3 mm)",
    26: "Canaleta lineal inox 80 mm con rejilla, desagüe a bajante Ø50 junto a pilar",
    27: "Remate de borde aluminio plegado 2 mm con goterón",
    28: "Viga de borde UPN 160 (perímetro del balcón)",
    29: "Pilar tubo acero 100.100.5 en separación entre balcones",
    30: "Conector rotura de puente térmico acero–hormigón (tipo Isokorb SK), M16 inox",
    31: "Tubo de transición 100.100 + chapa frontal 12 mm soldada a viga",
    32: "Falso techo exterior bandeja aluminio",
    33: "Ménsula pletina 10 mm c/600 bajo viga de borde + portacarril continuo",
    34: "Carril superior aluminio con carros de rodamientos (2 carriles: A y B)",
    35: "Guía inferior U inox con pivote antivuelco (sin carga vertical)",
    36: "Panel corredero: bastidor tubo alu 40.20 + chapa alu perforada 2 mm (Ø8, 40 %)",
    37: "Barandilla: pletinas acero galv. 60.12 c/1000 + barrotes 20.8 c/110, h = 1100",
    38: "Pasamanos tubo 50.30",
    39: "Anclaje lateral barandilla: casquillo + 2 M12 al alma de la viga",
    40: "Separador entre balcones: bastidor ligero + chapa perforada fija",
    41: "Enlucido de yeso 10 mm",
    42: "Trasdosado PYL en dintel interior",
    43: "Medianera entre viviendas (s/proyecto)",
    44: "Remate de jamba aluminio plegado 2 mm",
}


class Sheet:
    W, Hh = 841, 594

    def __init__(self, num, title):
        self.fig = plt.figure(figsize=(self.W / 25.4, self.Hh / 25.4))
        self.pa = self.fig.add_axes([0, 0, 1, 1])
        self.pa.set_xlim(0, self.W); self.pa.set_ylim(0, self.Hh)
        self.pa.axis("off")
        self.num, self.title = num, title
        self.frame()

    def frame(self):
        pa = self.pa
        pa.add_patch(Rectangle((10, 10), self.W - 20, self.Hh - 20, fill=False,
                               lw=0.5 * PT))
        # cajetín
        x0, y0, w, h = self.W - 10 - 250, 10, 250, 34
        pa.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=0.35 * PT))
        pa.plot([x0 + 190, x0 + 190], [y0, y0 + h], lw=LW_THIN, color="k")
        pa.plot([x0, x0 + 190], [y0 + 17, y0 + 17], lw=LW_THIN, color="k")
        pa.text(x0 + 3, y0 + 29, "CONSTRUCCIÓN 3 · ETSAG · Curso 25/26", fontsize=7)
        pa.text(x0 + 3, y0 + 22, "Detalle de fachada: cerramiento + balcón + 2ª piel móvil",
                fontsize=7, weight="bold")
        pa.text(x0 + 3, y0 + 11, self.title, fontsize=7.5, weight="bold")
        pa.text(x0 + 3, y0 + 4, "Jordi Miquel García · Grupo C · Viviendas Zaidín – Campus de la Salud",
                fontsize=6)
        pa.text(x0 + 220, y0 + 20, self.num, fontsize=20, ha="center", weight="bold")
        pa.text(x0 + 220, y0 + 6, "A1", fontsize=7, ha="center")

    def view(self, model, win, px, py, scale, title=None, border=False):
        x0, x1, y0, y1 = win
        w, h = (x1 - x0) / scale, (y1 - y0) / scale
        ax = self.fig.add_axes([px / self.W, py / self.Hh, w / self.W, h / self.Hh])
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
        ax.set_aspect("equal")
        render(ax, model)
        if border:
            self.pa.add_patch(Rectangle((px, py), w, h, fill=False, lw=LW_THIN,
                                        ls=(0, (6, 2))))
        v = dict(win=win, px=px, py=py, s=scale, w=w, h=h)
        if title:
            self.pa.text(px, py - 9, title, fontsize=9, weight="bold", va="top")
            self.pa.plot([px, px + w * 0.9], [py - 7, py - 7], lw=0.35 * PT, color="k")
        return v

    @staticmethod
    def P(v, x, y):
        return (v["px"] + (x - v["win"][0]) / v["s"], v["py"] + (y - v["win"][2]) / v["s"])

    def callouts(self, v, items, side="R", gap=8, step=5.2, ymin=None):
        pa = self.pa
        pts = sorted([(n, *self.P(v, x, y)) for n, x, y in items], key=lambda t: -t[2])
        lx = v["px"] + v["w"] + gap if side == "R" else v["px"] - gap
        top = v["py"] + v["h"]
        placed = []
        cur = top
        for n, tx, ty in pts:
            yy = min(ty, cur)
            placed.append([n, tx, ty, yy])
            cur = yy - step
        low = ymin if ymin is not None else v["py"]
        if placed and placed[-1][3] < low:  # empujar hacia arriba
            sh = low - placed[-1][3]
            for p in placed:
                p[3] += sh
            for i in range(1, len(placed)):
                if placed[i - 1][3] - placed[i][3] < step:
                    pass
        for n, tx, ty, yy in placed:
            ex = lx - (3 if side == "R" else -3)
            pa.plot([tx, ex - (4 if side == "R" else -4), ex], [ty, yy, yy],
                    lw=LW_HAIR, color="k", zorder=20)
            pa.add_patch(Circle((tx, ty), 0.5, color="k", zorder=21))
            pa.add_patch(Circle((lx, yy), 2.4, fc="white", ec="k", lw=LW_THIN, zorder=21))
            pa.text(lx, yy, str(n), fontsize=5.5, ha="center", va="center", zorder=22)

    def dim_h(self, v, xs, y, off, labels=None, fs=5.5):
        pa = self.pa
        pts = [self.P(v, x, y) for x in xs]
        yy = pts[0][1] + off
        pa.plot([pts[0][0], pts[-1][0]], [yy, yy], lw=LW_HAIR, color="k")
        for i, (px, py) in enumerate(pts):
            pa.plot([px, px], [py + (1 if off > 0 else -1), yy + (1.5 if off > 0 else -1.5)],
                    lw=LW_HAIR, color="k")
            pa.plot([px - 0.8, px + 0.8], [yy - 0.8, yy + 0.8], lw=LW_THIN * 1.5, color="k")
        for i in range(len(xs) - 1):
            t = labels[i] if labels else f"{abs(xs[i+1]-xs[i]):.0f}"
            mid = (pts[i][0] + pts[i + 1][0]) / 2
            narrow = abs(pts[i + 1][0] - pts[i][0]) < len(t) * 1.4
            pa.text(mid, yy + (0.8 if not narrow else 0.8 + 2.4 * (i % 2)), t,
                    fontsize=fs, ha="center", va="bottom")

    def dim_v(self, v, ys, x, off, labels=None, fs=5.5):
        pa = self.pa
        pts = [self.P(v, x, y) for y in ys]
        xx = pts[0][0] + off
        pa.plot([xx, xx], [pts[0][1], pts[-1][1]], lw=LW_HAIR, color="k")
        for px, py in pts:
            pa.plot([px + (1 if off > 0 else -1), xx + (1.5 if off > 0 else -1.5)], [py, py],
                    lw=LW_HAIR, color="k")
            pa.plot([xx - 0.8, xx + 0.8], [py - 0.8, py + 0.8], lw=LW_THIN * 1.5, color="k")
        for i in range(len(ys) - 1):
            t = labels[i] if labels else f"{abs(ys[i+1]-ys[i]):.0f}"
            mid = (pts[i][1] + pts[i + 1][1]) / 2
            narrow = abs(pts[i + 1][1] - pts[i][1]) < len(t) * 1.4
            pa.text(xx - 0.8 - (2.6 * (i % 2) if narrow else 0), mid, t, fontsize=fs,
                    rotation=90, ha="right", va="center")

    def level(self, v, x, y, text, right=False):
        px, py = self.P(v, x, y)
        pa = self.pa
        pa.add_patch(Polygon([(px, py), (px - 1.6, py + 2.4), (px + 1.6, py + 2.4)],
                             fc="white", ec="k", lw=LW_THIN, zorder=20))
        pa.plot([px - 1.6, px + (18 if right else -18)], [py + 2.4, py + 2.4], lw=LW_HAIR, color="k")
        pa.text(px + (2 if right else -2), py + 3, text, fontsize=5.5,
                ha="left" if right else "right", va="bottom")

    def mark(self, v, x0, y0, x1, y1, tag):
        a, b = self.P(v, x0, y0); c, d = self.P(v, x1, y1)
        self.pa.add_patch(Rectangle((a, b), c - a, d - b, fill=False, lw=LW_THIN,
                                    ls=(0, (5, 1.5, 1, 1.5)), zorder=19))
        self.pa.add_patch(Circle((a, d), 3.6, fc="white", ec="k", lw=LW_THIN, zorder=20))
        self.pa.text(a, d, tag, fontsize=6, ha="center", va="center", weight="bold", zorder=21)

    def text_block(self, x, y, lines, fs=6, lh=None, w=None):
        lh = lh or fs * 0.53
        for i, ln in enumerate(lines):
            bold = ln.startswith("**")
            self.pa.text(x, y - i * lh, ln.strip("*"), fontsize=fs, va="top",
                         weight="bold" if bold else "normal")
        return y - len(lines) * lh

    def legend_list(self, x, y, nums, fs=5.6, lh=3.25, width=None):
        pa = self.pa
        pa.text(x, y + 4, "LEYENDA DE ELEMENTOS (llamadas numeradas)", fontsize=7, weight="bold")
        for i, n in enumerate(nums):
            yy = y - i * lh
            pa.add_patch(Circle((x + 2, yy), 1.45, fc="white", ec="k", lw=LW_HAIR))
            pa.text(x + 2, yy, str(n), fontsize=4.3, ha="center", va="center")
            pa.text(x + 5, yy, LEGEND[n], fontsize=fs, va="center")
        return y - len(nums) * lh

    def swatches(self, x, y, mats, cols=2, colw=62):
        pa = self.pa
        pa.text(x, y + 4, "TRAMAS DE MATERIALES", fontsize=7, weight="bold")
        for i, k in enumerate(mats):
            cx = x + (i % cols) * colw
            cy = y - (i // cols) * 6.2
            m = MAT[k]
            r = Rectangle((cx, cy - 2.2), 10, 4.4, fc=m["fc"], ec="k", lw=LW_THIN,
                          hatch=m["hatch"])
            pa.add_patch(r)
            if m.get("special") == "lana":
                c = lana_curve(cx, cy - 2.2, cx + 10, cy + 2.2)
                ln, = pa.plot([q[0] for q in c], [q[1] for q in c], lw=LW_HAIR * 1.3, color="k")
                ln.set_clip_path(r)
            pa.text(cx + 12, cy, m["name"], fontsize=5.6, va="center")
        if any(True for _ in mats):
            cy = y - ((len(mats) + cols - 1) // cols) * 6.2
            pa.plot([x, x + 10], [cy, cy], lw=0.55 * PT, color="k")
            pa.text(x + 12, cy, "Lámina impermeabilizante", fontsize=5.6, va="center")
            pa.plot([x + colw, x + colw + 10], [cy, cy], lw=LW_THIN, ls=(0, (2, 1.2)), color="k")
            pa.text(x + colw + 12, cy, "Chapa perforada", fontsize=5.6, va="center")
            return cy

    def save(self, pdf, png):
        pdf.savefig(self.fig)
        self.fig.savefig(png, dpi=110)
        plt.close(self.fig)


SW = ["hormigon", "ladrillo", "mortero", "ligero", "lana", "eps", "pur", "pyl",
      "gres", "acero", "inox", "alu", "neopreno", "vidrio", "isokorb", "yeso"]


def sheet1(pdf, out):
    s = Sheet("D-01", "SECCIÓN VERTICAL POR HUECO · E 1:10")
    mv = build_vertical(False)
    win = (-750, 2200, -760, 3200)
    v = s.view(mv, win, 30, 70, 10, "SV-1  SECCIÓN VERTICAL GENERAL POR EL HUECO DE BALCÓN   E 1:10")
    # cotas de capas (arriba)
    s.dim_h(v, [0, 15, 63, 178, 188, 288, 328, 332], 2925, 30,
            ["15", "48", "115", "10", "100", "40", "4"])
    s.dim_h(v, [0, 332, X_BAL0, X_BAL1, XA0, XB1], 2925, 42,
            ["332 cerramiento", "13", "1500 fondo balcón (≈ proyecto)", "95", "95"])
    # cotas verticales (izquierda)
    s.dim_v(v, [-385, -75, 0, 2400, 2625, 2925, 3000], -600, -12)
    s.dim_v(v, [0, 3000], -600, -22, ["3000 altura entre plantas (proyecto)"])
    s.dim_v(v, [-380, 2470], 2150, 6, ["2850 panel corredero"])
    s.dim_v(v, [-30, 1070], 1820, -4, ["1100"])
    for y, t in ((0, "±0,00 SUELO TERMINADO P. TIPO"), (-75, "−0,075 cara sup. forjado"),
                 (3000, "+3,00 SUELO P. SUPERIOR"), (2400, "+2,40 paso libre"),
                 (2625, "+2,625 intradós forjado")):
        s.level(v, -720, y, t, right=True)
    s.level(v, 1200, -30, "−0,03 pavimento balcón", right=True)
    s.level(v, 1200, 1070, "+1,07 pasamanos", right=True)
    s.callouts(v, [
        (36, 1981, 1500), (37, 1884, 600), (38, 1880, 1060), (34, 1960, 2500),
        (33, 1990, 2550), (35, 2015, 2585), (27, 1870, 2800), (28, 1842, 2620),
        (26, 1740, 2900), (25, 1300, 2960), (23, 1100, 2858),
        (24, 1000, 2770), (32, 1000, 2534), (30, 240, 2730),
        (13, 230, 1800), (14, 223, 1300),
        (39, 1870, -330), (29, 1795, -470)], "R", gap=12)
    s.callouts(v, [
        (10, -500, 2970), (9, -500, 2800), (41, -500, 2617),
        (42, 185, 2500), (19, 320, 2420), (16, 196, 2550),
        (15, 250, 2430), (5, 250, 2700), (8, 330, 2700), (7, 323, 2550),
        (22, 340, -40), (21, 338, -132), (20, 600, -112), (31, 330, -270),
        (18, 309, -18)], "L", gap=-6 + 0)
    s.mark(v, -50, -680, 520, 60, "E1")
    s.mark(v, 1640, -560, 2080, -20, "E2")
    s.mark(v, 1700, 2360, 2080, 2760, "E3")
    # leyenda y notas
    y = s.legend_list(395, 560, list(range(1, 45)), fs=5.5, lh=3.15)
    y = s.swatches(395, y - 10, SW, cols=3, colw=58)
    s.text_block(395, y - 8, [
        "**NOTAS",
        "· Sección por el centro del hueco de la corredera, por un conector del balcón (c/ ≤ 900 mm).",
        "· El pilar 29 queda fuera del plano de corte (en la separación entre balcones): ver SH-1.",
        "· Cotas en mm. Niveles en m respecto al suelo terminado de la planta tipo.",
        "· Recuadros E1–E3: ampliaciones a E 1:5 en lámina D-02.",
        "· Llamadas comunes a todas las láminas; la leyenda completa se repite en D-02 y D-03.",
    ], fs=6)
    s.save(pdf, out + "_D01.png")


def sheet2(pdf, out):
    s = Sheet("D-02", "AMPLIACIONES DE ENCUENTROS · E 1:5")
    mv = build_vertical(False)
    mo = build_vertical(True)
    # E1: frente de forjado + dintel + umbral + anclaje balcón
    v1 = s.view(mv, (-60, 560, -690, 70), 60, 300, 5,
                "E1  FRENTE DE FORJADO, DINTEL, UMBRAL Y ANCLAJE DEL BALCÓN   E 1:5", border=True)
    s.dim_h(v1, [0, 188, 200, 310, 332, 345], 60, 8, ["188", "12", "110 marco", "22", "13"])
    s.dim_v(v1, [-690 + 90, -375, -75, -15, 0], -60, -10,
            ["225 dintel", "300 forjado", "60", "15"])
    s.dim_v(v1, [-110, -30], 540, 4, ["80"])
    s.level(v1, -40, 0, "±0,00", right=True)
    s.level(v1, 450, -30, "−0,03", right=True)
    s.callouts(v1, [(10, -30, -30), (9, -30, -250), (41, -30, -380), (42, 185, -450),
                    (17, 196, -385), (16, 196, -500), (15, 230, -580), (13, 230, -620),
                    (19, 325, -585), (44 if False else 6, 305, -470)], "L", gap=8)
    s.callouts(v1, [(14, 230, 40), (18, 310, -18), (22, 340, -40), (25, 450, -40),
                    (20, 420, -112), (21, 338, -135), (23, 450, -140), (24, 450, -230),
                    (28, 395, -440), (31, 345, -260), (30, 240, -270), (5, 250, -150),
                    (8, 330, -230), (7, 315, -160), (32, 450, -466)], "R", gap=10)
    # E2: borde de balcón, guía inferior, barandilla
    v2 = s.view(mv, (1640, 2080, -560, -10), 310, 400, 5,
                "E2  BORDE DE BALCÓN · GUÍA INFERIOR · BARANDILLA   E 1:5", border=True)
    s.dim_h(v2, [1700, 1780, X_BAL1, XA0, XA1, XB0, XB1], -10, 6,
            ["80", "65", "95", "40", "15", "40"])
    s.dim_v(v2, [-445, -285, -165, -110], 2080, 4, ["160", "120", "55"])
    s.callouts(v2, [(25, 1660, -40), (26, 1740, -100), (20, 1720, -148), (23, 1790, -130),
                    (24, 1700, -230), (32, 1700, -466), (29, 1745, -470)], "L", gap=8)
    s.callouts(v2, [(27, 1870, -200), (36, 1980, -200), (37, 1884, -100), (39, 1870, -330),
                    (28, 1842, -400), (35, 1960, -420), (33, 1900, -450), (34, 2010, -500)],
               "R", gap=8)
    # E3: guía superior
    v3 = s.view(mv, (1700, 2080, 2380, 2760), 310, 160, 5,
                "E3  GUÍA SUPERIOR Y CUELGUE DE PANELES   E 1:5", border=True)
    s.dim_v(v3, [2470, 2490, 2545, 2555], 2080, 4, ["20", "55", "10"])
    s.callouts(v3, [(32, 1720, 2534), (28, 1810, 2600), (39, 1880, 2670)], "L", gap=8)
    s.callouts(v3, [(27, 1870, 2720), (33, 1900, 2550), (34, 2015, 2520), (36, 1960, 2450),
                    (35, 1960, 2580)], "R", gap=8)
    # E5: cerramiento opaco - apoyo y junta con forjado
    v5 = s.view(mo, (-60, 420, -520, 250), 60, 70, 5,
                "E4  CERRAMIENTO OPACO: ENCUENTRO CON FORJADO   E 1:5", border=True)
    s.dim_h(v5, [0, 15, 63, 178, 188, 288, 328, 332], 250, 6,
            ["15", "48", "115", "10", "100", "40", "4"])
    s.callouts(v5, [(1, 7, 150), (2, 40, 100), (3, 120, 150), (11, 120, -385),
                    (12, 40, -440), (41, -30, -380), (9, -30, -250), (10, -30, -30)], "L", gap=8)
    s.callouts(v5, [(4, 183, 120), (5, 240, 60), (6, 308, 120), (8, 330, 230),
                    (7, 300, -160), (20, 333, 100), (21, 338, -135), (30, 240, -270)],
               "R", gap=10)
    s.legend_list(555, 560, list(range(1, 45)), fs=5.4, lh=3.1)
    s.text_block(555, 410, [
        "**CLAVES CONSTRUCTIVAS DE LOS ENCUENTROS",
        "E1 · Aislamiento continuo: la lana mineral (5) pasa por delante del canto de",
        "  forjado; sólo la interrumpen los conectores puntuales (30) y el angular (16)",
        "  con separador térmico. La carpintería se coloca en el plano del aislamiento.",
        "E1 · Umbral: bloque PUR (15) sobre angular (16); la lámina (20) sube por la",
        "  cara del bloque y entra bajo el marco. Remonte 90 mm + rejilla (22):",
        "  solución de umbral accesible, justificar frente a los 200 mm de HS1.",
        "E1 · Dintel: remate (19) con goterón expulsa el agua por delante del marco;",
        "  rejilla de entrada de aire a la cámara ventilada.",
        "E2 · Pendiente 1,5 % hacia canaleta (26) → bajante junto al pilar (29).",
        "  Barandilla anclada lateralmente al alma (39): no perfora la lámina.",
        "E2/E3 · Una sola ménsula (33) por viga de borde: encima la guía inferior de",
        "  la planta, debajo el carril de la planta inferior. Los paneles cuelgan",
        "  (34); la guía inferior (35) sólo evita el vuelco y el golpeteo por viento.",
        "E4 · Fábrica (3) apoyada en forjado, junta superior elástica (11) y angular",
        "  antivuelco (12): la hoja no recibe cargas del forjado superior.",
    ], fs=6)
    s.swatches(555, 150, SW, cols=3, colw=58)
    s.save(pdf, out + "_D02.png")


def sheet3(pdf, out):
    s = Sheet("D-03", "SECCIÓN HORIZONTAL · CERRAMIENTO OPACO · DATOS")
    mh = build_horizontal()
    v = s.view(mh, (-700, 2150, -420, 2120), 30, 290, 10,
               "SH-1  SECCIÓN HORIZONTAL A +1,00 m (media crujía, simétrica)   E 1:10")
    s.dim_h(v, [0, 15, 63, 178, 188, 288, 328, 332], -420, -8,
            ["15", "48", "115", "10", "100", "40", "4"])
    s.dim_h(v, [332, X_BAL0, 1745, X_BAL1, XA0, XB1], -420, -16,
            ["13", "1400", "100", "95", "95"])
    s.dim_v(v, [0, ZJ, ZP], 2150, 6, ["760 machón", "1240 = ½ hueco 2480"])
    s.dim_v(v, [0, 2000], 2150, 15, ["½ módulo 4000 (s/ proyecto, a comprobar)"])
    s.pa.text(*s.P(v, -650, ZP + 30), "EJE DE SIMETRÍA DEL HUECO", fontsize=5.5)
    s.pa.text(*s.P(v, -650, 30), "EJE MEDIANERA / PILAR", fontsize=5.5)
    s.pa.text(*s.P(v, -650, 1200), "INTERIOR VIVIENDA", fontsize=7)
    s.pa.text(*s.P(v, 700, 1650), "BALCÓN", fontsize=7)
    # flechas de desplazamiento
    for xa, z0, z1 in ((258 + 20, 1700, 1100), (XA0 + 20, 400, 1300), (XB0 + 20, 1700, 1250)):
        a = s.P(v, xa, z0); b = s.P(v, xa, z1)
        s.pa.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=0.5,
                                                          color="k"), zorder=30)
    s.pa.text(*s.P(v, 2060, 1500), "A", fontsize=6); s.pa.text(*s.P(v, 2060, 1550), "", fontsize=6)
    s.callouts(v, [(43, -400, 0), (1, 7, 300), (2, 40, 200), (3, 120, 100), (4, 183, 0),
                   (5, 240, -200), (17, 196, ZJ - 5), (16 if False else 44, 320, 700)],
               "L", gap=-10)
    s.callouts(v, [(8, 330, -300), (7, 300, -50), (13, 255, ZJ + 30), (14, 240, 1200),
                   (40, 1000, 0), (29, 1795, 0), (26, 1700, -95), (37, 1884, 1060),
                   (36, 1981, 600), (34, XB0 + 7, 1500)], "R", gap=12)
    s.mark(v, -40, 560, 360, 960, "E5")
    # E5 jamba 1:5
    v5 = s.view(mh, (-40, 360, 560, 960), 350, 420, 5,
                "E5  JAMBA DE LA CORREDERA   E 1:5", border=True)
    s.callouts(v5, [(1, 7, 640), (3, 120, 700), (17, 196, ZJ - 5), (5, 240, 650),
                    (15 if False else 2, 40, 600)], "L", gap=6)
    s.callouts(v5, [(44, 314, 720), (18, 311, ZJ + 14), (13, 255, ZJ), (14, 240, 900),
                    (8, 330, 600)], "R", gap=8)
    # sección opaca 1:10
    mo = build_vertical(True)
    vo = s.view(mo, (-300, 650, -560, 3080), 480, 60, 10, None)
    s.pa.text(480, 52, "SV-2  SECCIÓN POR\nCERRAMIENTO OPACO\nE 1:10 (sólo hasta cara\nexterior del cerramiento)",
              fontsize=7, weight="bold", va="top")
    # tapa la parte del balcón no pedida en esta vista? (se mantiene recorte del muro)
    s.callouts(vo, [(9, -250, -250), (10, -250, -30), (11, 120, 2615), (12, 40, 2560),
                    (41, -250, -380)], "L", gap=-2)
    s.callouts(vo, [(3, 120, 1200), (5, 240, 1500), (8, 330, 1000), (7, 305, 1300),
                    (20, 334, 100), (21, 338, -135)], "R", gap=6)
    # cuadro de datos
    x = 640; y = 560
    y = s.text_block(x, y, [
        "**A · DATOS TOMADOS DEL PROYECTO (planos E2, E 1:200)",
        "· Altura entre plantas 3,00 m (cotas +4, +7, +10, +13, +16, +19 m); planta baja 4,00 m.",
        "· Sistema estructural de hormigón prefabricado (memoria). Canto no definido.",
        "· Viviendas en bandas con balcones individuales al exterior; fondo de balcón ≈ 1,50 m",
        "  (medido sobre plano 1:200, aproximado). Ancho de módulo de vivienda ≈ 4,0 m (aprox.).",
        "· Emplazamiento: Granada, Zaidín (zona climática C3).",
        "· La memoria cita celosías y barandillas de madera: el enunciado de la práctica fija",
        "  chapa de aluminio perforada → se sigue el enunciado (discrepancia a aclarar).",
        "",
        "**B · SOLUCIONES PROPUESTAS EN ESTE DETALLE",
        "· Cerramiento 332 mm: PYL 15 + cámara 48 + LP 115 + enfoscado 10 + LM 100 + cámara 40",
        "  + composite 4. U ≈ 0,27 W/m²K (cálculo simplificado, ΣR ≈ 3,7 m²K/W).",
        "· Balcón estructuralmente independiente: bastidor UPN 160 + losa mixta 120, apoyado",
        "  en pilares 100.100 en las separaciones y atado al forjado con conectores térmicos.",
        "· Carpintería en el plano del aislamiento sobre angulares con separador y bloque PUR.",
        "· Segunda piel colgada (carril superior), guía inferior sólo antivuelco, 2 carriles.",
        "· Barandilla independiente, anclada al canto de la viga, 50 mm por dentro de los paneles.",
        "",
        "**C · PENDIENTE DE COMPROBAR",
        "· Canto y tipo real del forjado; zuncho de borde para anclar los conectores (30).",
        "· Cálculo de viga de borde, pilares, conectores y anclajes (DB SE-AE: uso, nieve,",
        "  viento; barandilla 0,8 kN/m) y flecha en el borde (no debe bloquear los paneles).",
        "· Viento sobre paneles perforados (coef. de presión) y capacidad de carros/ménsulas.",
        "· DB HE: ψ de conectores y angulares; U carpintería (fabricante) ≤ límite zona C.",
        "· DB HS1: remonte reducido en umbral con rejilla; DB HS5: nº y Ø de bajantes.",
        "· DB SI 2: reacción al fuego de fachada y cámara (altura de evacuación > 18 m?).",
        "· DB SUA: resalto de umbral 30 mm y barandilla no escalable; DB HR: juntas.",
        "· Modulación de paneles con el ancho real de cada balcón (planos de planta).",
    ], fs=5.9, lh=3.35)
    s.legend_list(640, 205, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 20, 21,
                             26, 29, 34, 36, 37, 40, 43, 44], fs=5.2, lh=2.75)
    s.save(pdf, out + "_D03.png")


if __name__ == "__main__":
    import os, sys
    out_dir = os.path.dirname(os.path.abspath(__file__))
    base = os.path.join(out_dir, "detalle_fachada")
    with PdfPages(base + ".pdf") as pdf:
        sheet1(pdf, base)
        sheet2(pdf, base)
        sheet3(pdf, base)
    print("ok")
