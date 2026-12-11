# -*- coding: utf-8 -*-
"""
MODELO 1:1 (mm) DE LA SECCIÓN CONSTRUCTIVA — crujía de viviendas del bloque
central (sección A-A' / SECCION1.dwg), Zaidín – Campus de la Salud, Granada.

Ejes y cotas tomados de SECCION1.dwg (x en mm desde el origen de la DWG):
  peto de galería ........ x = 2.220 – 2.320
  fachada oeste (galería). cara exterior x = 4.240
  fachada este (balcones). plano de carpintería x = 11.250 – 11.411
  borde de balcón ........ x = 13.250
Niveles (suelo terminado, paneles 01–09 del proyecto):
  sótano -4,00 · PB ±0,00 · P1 +4,00 · P2…P5 +7,00…+16,00 (cada 3,00) · cubierta +19,00 (bloque cortado de la sección A-A': PB + 5)

Sistemas (ver fichas en /fuentes):
  Forjado: losa maciza HA-30 e=300; voladizos (balcón/galería) e=200 con Schöck Isokorb T tipo K (X80, H200)
  Fachada: monocapa 15 + LP 115 + lana mineral 80 (cámara) + 10 + trasdosado Pladur 95 (70-35) MW [70+2x12,5]
  Techo:   Pladur T-45 / 1x15 MW (horquilla + varilla roscada Ø6)
  Suelo:   IMPACTODAN 10 + mortero 75 + gres 15
  Cubierta +19: Danosa EXT1 (ajardinada extensiva invertida)
  Terraza +16: Danosa PLT/INT1 sin aislamiento (sobre galería exterior) + jardinera
  Muro sótano: Danosa MUR1
"""
import math
from sc_lib import Model

M = Model()

# geometría: 'base' (láminas L-02, A3, SC) o 'proyecto' (medidas exactas de la sección A-A' de la lámina 11:
# PB 3,70 · sótano -4,30 · galería 3,20 m · muro del patio inglés)
import os as _os
from shapely.geometry import Polygon, box
PROY = _os.environ.get("SC_GEOM") == "proyecto"
H_PB = 3700 if PROY else 4000
DSOT = -300 if PROY else 0
GX = -1150 if PROY else 0

# ------------------------------------------------------------------ niveles
def SAT(n):
    """suelo terminado de la planta n (0 = PB, 1..7)"""
    return 0 if n == 0 else H_PB + 3000 * (n - 1)

NP = 5                                        # última planta (PB + 5 plantas de viviendas, bloque cortado de la sección A-A')
LEVELS = [SAT(n) for n in range(NP + 1)]     # 0, 4000, 7000 … 16000
ROOF = SAT(NP) + 3000                         # 'suelo' virtual de cubierta (+19,00)
PT = ROOF + 600                               # coronación de petos de cubierta (+19,60)
SOT = -4000 + DSOT                                   # suelo sótano

# ------------------------------------------------------------------ ejes X
XP0, XP1 = 2220 + GX, 2320 + GX          # peto galería (HA e=100)
# fachada oeste (exterior hacia x menores)
# CAT-EC F 3.4 (RE LC SP AT YL) + enfoscado hidrófugo intermedio:
# RE monocapa 15 (R1) | LC 115 (C1) | RM enfoscado hidrófugo 15 | SP cámara 10 sin ventilar | AT MW 80 no hidrófila (B2) | YL Pladur 95 MW
XW = dict(mono=(4225, 4240), lp=(4240, 4355), enf=(4355, 4370), air=(4370, 4380), mw=(4380, 4460),
          mont=(4460, 4530), pyl=(4530, 4555))
XW_INT = 4555
# fachada este
XE = dict(pyl=(11195, 11220), mont=(11220, 11290), mw=(11290, 11370), air=(11370, 11380),
          lp=(11380, 11495), mono=(11495, 11510))
XC0, XC1 = 11250, 11411        # marco corredera Cortizo 4600 HI (160,6)
XB1 = 13250                    # borde de balcón
XSL0, XSL1 = 4460, 11290       # losa interior
BAJ_X = 4700                   # eje bajante pluviales cubierta (patinillo)
BAJ_R = 55                     # Ø110
BG_X = 2390 + GX                    # eje bajante de galerías / terraza (Ø90)
BG_R = 45

# ==================================================================== PIEZAS
def isokorb(x0, x1, top, H=200):
    """Schöck Isokorb T tipo K (X80, H200) según la Información Técnica Schöck (fig. 29, sección del
    producto): cuerpo aislante de 80 mm con cubierta superior, barras de tracción arriba (585 mm a cada lado),
    barras de cortante que pasan de abajo (balcón) a arriba (losa) en diagonal por el aislamiento, y
    módulos de compresión HTE-Compact abajo. El balcón queda hacia el exterior de cada fachada."""
    bal = 1 if x0 > 7000 else -1                     # este: balcón hacia +x; oeste: hacia -x
    xs_f, xb_f = (x0, x1) if bal > 0 else (x1, x0)    # cara losa / cara balcón del aislamiento
    M.rect(x0, top - H, x1, top - 12, "isokorb", "D-CORTE")
    M.rect(x0, top - 12, x1, top, "blanco", "D-CORTE-FINO")                  # cubierta superior
    yt_ = top - 35                                                             # barras de tracción
    M.memb([(xs_f - bal * 585, yt_), (xb_f + bal * 585, yt_)], 4, "D-CORTE-FINO")
    yq0, yq1 = top - 55, top - H + 30                                          # barras de cortante
    M.memb([(xs_f - bal * 585, yq0), (xs_f, yq0), (xb_f, yq1), (xb_f + bal * 585, yq1),
            (xb_f + bal * 585, yq1 + 90)], 3, "D-CORTE-FINO")
    # módulo de compresión HTE-Compact (abajo, sobresale 15 mm a cada lado)
    M.poly([(x0 - 15, top - H + 8), (x1 + 15, top - H + 8), (x1 + 10, top - H + 48), (x0 - 10, top - H + 48)],
           "poliamida", "D-CORTE-FINO")


def armar(x0, x1, yb, yt, rc=35, step=200, hk0=True, hk1=True, yt1=None):
    """armado de losa en corte (en lugar de trama): parrillas inferior y superior Ø12 con patillas en los
    extremos y barras transversales Ø10 c/step en sección (puntos). yt1: cara superior en x1 (pendiente)"""
    yt1 = yt if yt1 is None else yt1
    ytop = lambda x: yt + (yt1 - yt) * (x - x0) / (x1 - x0)
    a, b = x0 + rc, x1 - rc
    yi = yb + rc + 6
    M.memb(([(a, yi + 150)] if hk0 else []) + [(a, yi), (b, yi)] + ([(b, yi + 150)] if hk1 else []), 5, "D-ARMADO")
    ys0, ys1 = ytop(a) - rc - 6, ytop(b) - rc - 6
    M.memb(([(a, ys0 - 150)] if hk0 else []) + [(a, ys0), (b, ys1)] + ([(b, ys1 - 150)] if hk1 else []), 5, "D-ARMADO")
    x = a + step / 2
    while x < b - 20:
        M.circle(x, yi + 10, 5, "armadura", "D-ARMADO")
        M.circle(x, ytop(x) - rc - 16, 5, "armadura", "D-ARMADO")
        x += step


def armar_v(x0, x1, y0, y1, rc=30, step=200, d=1):
    """armado de muro / peto: dos mallas verticales con horquilla de coronación y horizontales en sección"""
    a, b = x0 + rc, x1 - rc
    an = 150     # anclaje en patilla dentro del vuelo / losa sobre la que arranca
    M.memb([(a + d * 250, y0 - an), (a, y0 - an), (a, y1 - rc), (b, y1 - rc), (b, y0 - an), (b + d * 250, y0 - an)], 5, "D-ARMADO")
    y = y0 + step / 2
    while y < y1 - rc - 20:
        M.circle(a + 10, y, 5, "armadura", "D-ARMADO")
        M.circle(b - 10, y, 5, "armadura", "D-ARMADO")
        y += step


def losa(L, x0=XSL0, x1=XSL1):
    M.rect(x0, L - 400, x1, L - 100, "ha", "D-ESTRUCTURA")
    armar(x0, x1, L - 400, L - 100)


def suelo_int(L, x0, x1):
    """IMPACTODAN 10 + mortero de recrecido 75 + gres porcelánico 10 sobre adhesivo 5"""
    M.rect(x0, L - 100, x1, L - 90, "impacto", "D-CORTE-FINO")
    M.rect(x0, L - 90, x1, L - 15, "mortero", "D-CORTE-FINO")
    M.rect(x0, L - 15, x1, L - 10, None, "D-CORTE-FINO")
    M.rect(x0, L - 10, x1, L, "gres", "D-CORTE-FINO")
    # banda perimetral desolidarizadora
    for xb in (x0, x1 - 5):
        M.rect(xb, L - 90, xb + 5, L - 5, "impacto", "D-CORTE-FINO")


def suelo_pb(x0, x1, L=0):
    """suelo de oficinas sobre el garaje: XPS 50 (300 kPa) sobre la losa + lámina de PE + mortero
    autonivelante 35 con fibras + adhesivo C2 + gres porcelánico 10. Banda perimetral EPS 10 en el
    contorno del mortero (desolidariza el solado de fachadas y trasdosados)"""
    M.rect(x0, L - 100, x1, L - 50, "xps", "D-CORTE-FINO")
    M.memb([(x0, L - 50), (x1, L - 50)], 1.5, "D-CORTE-FINO")
    M.rect(x0 + 10, L - 50, x1 - 10, L - 15, "mortero", "D-CORTE-FINO")
    M.rect(x0 + 10, L - 15, x1 - 10, L - 10, None, "D-CORTE-FINO")
    M.rect(x0 + 10, L - 10, x1 - 10, L, "gres", "D-CORTE-FINO")
    for xb in (x0, x1 - 10):
        M.rect(xb, L - 50, xb + 10, L - 3, "impacto", "D-CORTE-FINO")


def techo(L, x0, x1, step=500, hc=2500):
    """Pladur T-45 / 1x15 MW: placa 15 a L+hc, perfiles c/500, lana 40, varilla Ø6 c/1000"""
    y = L + hc
    ys = y + 100                     # intradós del forjado superior
    M.rect(x0, y, x1, y + 15, "pyl", "D-CORTE-FINO")
    M.rect(x0 + 10, y + 33, x1 - 10, y + 73, "lana", "D-CORTE-FINO")
    xs = []
    x = x0 + 250
    while x < x1 - 100:
        xs.append(x); x += step
    for i, x in enumerate(xs):
        # perfil T-45 (sección en omega simplificada 45 x 18)
        M.poly([(x - 22, y + 15), (x + 22, y + 15), (x + 22, y + 33), (x + 14, y + 33), (x + 14, y + 20),
                (x - 14, y + 20), (x - 14, y + 33), (x - 22, y + 33)], "alu", "D-CORTE-FINO")
        if i % 2 == 0:
            # cuelgue Pladur T-45 (52x25x25, giratorio de clic) + varilla roscada M6 c/1000 + tuerca
            # + anclaje metálico de expansión M6 en la losa (catálogo Pladur, sistema T-45)
            M.poly([(x - 13, y + 18), (x - 13, y + 43), (x + 13, y + 43), (x + 13, y + 18), (x + 11, y + 18),
                    (x + 11, y + 41), (x - 11, y + 41), (x - 11, y + 18)], "blanco", "D-CORTE-FINO")
            M.rect(x - 5, y + 43, x + 5, y + 48, "acero", "D-CORTE-FINO")          # tuerca
            M.line([(x - 3, y + 48), (x - 3, ys)], "D-CORTE-FINO")
            M.line([(x + 3, y + 48), (x + 3, ys)], "D-CORTE-FINO")
            M.rect(x - 4, ys, x + 4, ys + 40, "acero", "D-CORTE-FINO")              # anclaje M6 en la losa
    # angular perimetral 30x30
    for xa, s in ((x0, 1), (x1, -1)):
        M.poly([(xa, y + 15), (xa + s * 30, y + 15), (xa + s * 30, y + 17), (xa + s * 2, y + 17),
                (xa + s * 2, y + 45), (xa, y + 45)], "acero", "D-CORTE-FINO")


def trasdosado(x_mont0, x_mont1, x_pyl1, y0, y1, side=1):
    """Trasdosado autoportante Pladur 95 (70-35) MW: montante 70 + lana + 2 placas 12,5"""
    M.rect(x_mont0, y0, x_mont1, y1, "lana", "D-CORTE-FINO")
    a, b = sorted((x_mont1, x_pyl1))
    m = (a + b) / 2
    M.rect(a, y0, m, y1, "pyl", "D-CORTE-FINO")
    M.rect(m, y0, b, y1, "pyl", "D-CORTE-FINO")
    # canales (inferior y superior) en U 70x30
    for yc, s in ((y0, 1), (y1, -1)):
        M.poly([(x_mont0, yc), (x_mont1, yc), (x_mont1, yc + s * 30), (x_mont1 - 1.5, yc + s * 30),
                (x_mont1 - 1.5, yc + s * 1.5), (x_mont0 + 1.5, yc + s * 1.5), (x_mont0 + 1.5, yc + s * 30),
                (x_mont0, yc + s * 30)], "acero", "D-CORTE-FINO")
    # banda estanca bajo canal
    M.rect(x_mont0, y0 - 3 if y0 < y1 else y0, x_mont1, y0, "neopreno", "D-CORTE-FINO")


def plot_reg(xp, yb, yt):
    """soporte regulable de polipropileno para pavimento flotante (tipo BUZON / DANOSA SOPORTE):
    base circular Ø200 con nervios, cuerpo roscado regulable Ø60 (husillo interior Ø44), cabeza Ø120
    con 4 aletas separadoras de 3 mm que fijan la junta entre baldosas. yb = apoyo, yt = cara inferior
    de la baldosa"""
    hb = 8                                            # placa base
    M.poly([(xp - 100, yb), (xp + 100, yb), (xp + 100, yb + 4), (xp + 32, yb + hb + 14),
            (xp - 32, yb + hb + 14), (xp - 100, yb + 4)], "blanco", "D-CORTE-FINO")
    for xn in (-70, -45, 45, 70):                      # nervios de la base (proyección)
        M.line([(xp + xn, yb + 4), (xp + xn * 0.55, yb + hb + 10)], "D-PROYECCION")
    yc = yb + hb + 14
    ym = yc + max(20.0, (yt - 8 - yc) * 0.45)
    M.rect(xp - 30, yc, xp + 30, ym, "blanco", "D-CORTE-FINO")          # cuerpo exterior
    M.rect(xp - 22, ym, xp + 22, yt - 8, "blanco", "D-CORTE-FINO")      # husillo
    yy = ym + 6
    while yy < yt - 14:                                 # rosca
        M.line([(xp - 22, yy), (xp + 22, yy + 4)], "D-TRAMA")
        yy += 8
    M.rect(xp - 60, yt - 8, xp + 60, yt, "blanco", "D-CORTE-FINO")      # cabeza
    M.rect(xp - 1.5, yt, xp + 1.5, yt + 12, "blanco", "D-CORTE-FINO")   # aleta separadora (junta 3 mm)


def baldosas(x0, x1, y0, juntas, h=20):
    """baldosa porcelánica 600x600x20 entre juntas abiertas de 3 mm"""
    # junta abierta de 3 mm sobre la cabeza del plot; a E 1/20 se grafía a 12 mm para que se lea
    xs = [x0] + sum([[j - 6, j + 6] for j in juntas], []) + [x1]
    for a, b in zip(xs[0::2], xs[1::2]):
        if b - a > 1:
            M.rect(a, y0, b, y0 + h, "baldosa", "D-CORTE-FINO")


class _Hueco:
    """perfil de aluminio extruido en corte: contorno macizo + cámaras interiores (en blanco) separadas por
    tabiques horizontales (web = alturas) y verticales (nx columnas)"""
    def __init__(self, x0, y0, x1, y1, t=1.6, web=None, nx=1):
        self.box = (x0, y0, x1, y1)
        self.holes = []
        if x1 - x0 > 2 * t + 2 and y1 - y0 > 2 * t + 2:
            cuts = [y0 + t] + list(web or []) + [y1 - t]
            xs = [x0 + t + (x1 - x0 - 2 * t) * i / nx for i in range(nx + 1)]
            for i in range(len(cuts) - 1):
                a = cuts[i] + (t / 2 if i else 0)
                b = cuts[i + 1] - (t / 2 if i + 1 < len(cuts) - 1 else 0)
                for j in range(nx):
                    c = xs[j] + (t / 2 if j else 0)
                    d = xs[j + 1] - (t / 2 if j + 1 < nx else 0)
                    if d - c > 1.5 and b - a > 1.5:
                        self.holes.append((c, a, d, b))


def _hueco(x0, y0, x1, y1, t=1.6, web=None, nx=1):
    return _Hueco(x0, y0, x1, y1, t, web, nx)


def _dibuja(h, mat="alu"):
    M.rect(*h.box, mat, "D-CORTE-FINO")
    for hb in h.holes:
        M.rect(*hb, "blanco", "D-CORTE-FINO")


def perfil_h(x0, x1, y0, y1, rpt=True, foam=True, lips=0):
    """perfil horizontal de aluminio con rotura de puente térmico, en corte:
    semicascos exterior e interior huecos (pared 1,6 mm, varias cámaras), aletas de solape en las caras,
    ranuras para juntas, dos varillas de poliamida 6.6 en 'omega' y espuma aislante entre ellas (series HI)"""
    h = y1 - y0
    web = [y0 + h * k for k in ((0.35, 0.7) if h > 60 else (0.5,) if h > 30 else ())]
    if not rpt:
        _dibuja(_hueco(x0, y0, x1, y1, web=web, nx=2 if x1 - x0 > 40 else 1)); return
    w = x1 - x0
    r = min(28.0, w * 0.32)
    xm = (x0 + x1) / 2
    xa, xb = xm - r / 2, xm + r / 2
    nx = 2 if xa - x0 > 30 else 1
    _dibuja(_hueco(x0, y0, xa, y1, web=web, nx=nx))
    _dibuja(_hueco(xb, y0, x1, y1, web=web, nx=nx))
    # ranuras de junta (cola de milano) en las caras interiores de los semicascos
    for xx in (xa - 4, xb):
        for yy in (y0 + h * 0.2, y1 - h * 0.2 - 3):
            M.rect(xx, yy, xx + 4, yy + 3, "blanco", "D-CORTE-FINO")
    # varillas de poliamida (sección en I) y espuma
    hb = max(2.5, min(4.5, h * 0.1))
    for yy in (y0 + 3, y1 - 3 - hb):
        M.rect(xa - 3, yy, xb + 3, yy + hb, "poliamida", "D-CORTE-FINO")
        M.rect(xa - 3, yy - 0.8, xa + 1, yy + hb + 0.8, "poliamida", "D-CORTE-FINO")
        M.rect(xb - 1, yy - 0.8, xb + 3, yy + hb + 0.8, "poliamida", "D-CORTE-FINO")
    if foam and h > 16:
        M.rect(xa, y0 + 3 + hb + 1, xb, y1 - 3 - hb - 1, "espuma", "D-CORTE-FINO")
    # aletas de solape (cubren la junta con el premarco / la hoja)
    if lips:
        ya_, yb_ = (y0 - 9, y1) if lips < 0 else (y0, y1 + 9)
        M.rect(x0 - 1.6, ya_, x0, yb_, "alu", "D-CORTE-FINO")
        M.rect(x1, ya_, x1 + 1.6, yb_, "alu", "D-CORTE-FINO")


def felpudo(x, y0, y1, d=1):
    """junta de cepillo (felpudo con aleta central) entre hoja y cerco de la corredera"""
    M.rect(x, y0, x + d * 3, y0 + 2, "epdm", "D-CORTE-FINO")
    n = 5
    for i in range(n):
        xx = x + d * (0.4 + i * 0.55)
        M.line([(xx, y0 + 2), (xx + d * 0.3, y1)], "D-CORTE-FINO")


def cordon(x, y, r=5):
    """fondo de junta (cordón de polietileno) bajo el sellado"""
    M.circle(x, y, r, "blanco", "D-CORTE-FINO")


def acristalamiento(xc, comp, y_edge, y_face, d, int_lo, hx0, hx1):
    """recibido del vidrio en la hoja: calzo de apoyo bajo el canto, juntas EPDM de acristalar a ambas caras
    y junquillo clipado en el lado interior (int_lo=True si el interior está hacia x decrecientes).
    d = +1 perfil inferior (el vidrio sube desde la cara y_face), -1 perfil superior."""
    t = sum(comp)
    g0, g1 = xc - t / 2, xc + t / 2
    M.rect(g0, y_edge - d * 5, g1, y_edge, "neopreno", "D-CORTE-FINO")                # calzo / calzo perimetral
    M.rect(g0 - 3.5, y_face, g0, y_face + d * 11, "epdm", "D-CORTE-FINO")
    M.rect(g1, y_face, g1 + 3.5, y_face + d * 11, "epdm", "D-CORTE-FINO")
    ya, yb = sorted((y_face, y_face + d * 19))
    yc, yd = sorted((y_face, y_face + d * 15))
    if int_lo:
        _dibuja(_hueco(hx0 + 1, ya, g0 - 3.5, yb, t=1.4), "alu")      # junquillo
        M.rect(g1 + 3.5, yc, hx1 - 1, yd, "alu", "D-CORTE-FINO")       # labio fijo
    else:
        _dibuja(_hueco(g1 + 3.5, ya, hx1 - 1, yb, t=1.4), "alu")
        M.rect(hx0 + 1, yc, g0 - 3.5, yd, "alu", "D-CORTE-FINO")


def vidrio(xc, y0, y1, comp=(6, 16, 4)):
    """doble acristalamiento: hoja ext | cámara argón | hoja int (centrado en xc).
    Intercalario de acero inoxidable/warm-edge con tamiz y doble sellado (butilo + polisulfuro)"""
    t = sum(comp)
    x = xc - t / 2
    for i, e in enumerate(comp):
        if i % 2 == 0:
            M.rect(x, y0, x + e, y1, "vidrio", "D-CORTE-FINO")
            if e >= 8:                                                    # laminar 4+4: lámina de butiral
                M.line([(x + e / 2, y0 + 1), (x + e / 2, y1 - 1)], "D-CORTE-FINO")
        else:
            M.rect(x + 0.5, y0 + 4, x + e - 0.5, y0 + 14, "acero", "D-CORTE-FINO")      # intercalario
            M.rect(x + 0.5, y1 - 14, x + e - 0.5, y1 - 4, "acero", "D-CORTE-FINO")
            M.rect(x, y0, x + e, y0 + 4, "sellado", "D-CORTE-FINO")                  # sellado secundario
            M.rect(x, y1 - 4, x + e, y1, "sellado", "D-CORTE-FINO")
        x += e


# ------------------------------------------------------------ fachada OESTE
def fachada_oeste(n, ventana=True, last=False):
    """paño de fachada a galería de la planta n (desde forjado n hasta forjado n+1).
    Composición (ext -> int), CAT-EC F 3.4 adaptada, GI 4 (R1 + B2 + C1):
      monocapa 15 (R1) | LP 1/2 pie 115 (C1) | enfoscado hidrófugo 15 |
      cámara 10 sin ventilar + lana mineral 80 no hidrófila en la cara interior de la hoja principal (B2,
      alineada con el Isokorb X80) | trasdosado autoportante Pladur 95 (70-35) MW
    last=True: la hoja exterior y el aislamiento suben pasantes hasta la coronación del peto"""
    L = SAT(n)
    Ln = L + 3000 if n > 0 else H_PB
    top_g = Ln - 300                      # cara inferior del voladizo superior (galería)
    top_i = Ln - 400                      # cara inferior losa interior superior
    sill, head = L + 1000, (L + 2300 if n > 0 else H_PB - 700)
    base = L - 100                        # apoyo de la hoja exterior sobre el voladizo
    lp0, lp1 = XW["lp"]; m0, m1 = XW["mono"]; e0, e1 = XW["enf"]; mw0, mw1 = XW["mw"]
    up = PT if last else top_g - 20
    lo_top = sill - 85 if ventana else up              # coronación del antepecho
    hi_bot = head + 220 if ventana else None           # arranque de la fábrica sobre el dintel
    # --- hoja principal (antepecho y paño sobre el dintel) + enfoscado hidrófugo interior
    segs = [(base + 10, lo_top)] + ([(hi_bot, up)] if ventana else [])
    for a_, b_ in segs:
        M.rect(lp0, a_, lp1, b_, "ladrillo")
        M.rect(e0, a_, e1, b_, "mortero", "D-CORTE-FINO")
    # revestimiento monocapa (R1) con zócalo de mortero hidrófugo (succión < 3 %) h = 310 > 300 (DB-HS 1 2.3.3.2)
    zt = min(base + 410, lo_top)
    M.rect(m0, zt, m1, lo_top, "monocapa", "D-CORTE-FINO")
    M.rect(m0, base + 10, m1, zt, "mortero", "D-CORTE-FINO")
    if ventana:
        M.rect(m0, head + 15, m1, up, "monocapa", "D-CORTE-FINO")
    # barrera impermeable en la base: bajo la fábrica y remontando 20 cm por la cara del aislamiento
    M.memb([(m0, base + 5), (e1 + 2, base + 5), (e1 + 2, base + 200)], 3)
    # junta elástica bajo el voladizo superior (fondo de junta + sellado)
    if not last:
        M.rect(m0, top_g - 20, e1, top_g, "sellado", "D-CORTE-FINO")
    # aislamiento no hidrófilo en la cara interior de la hoja principal
    if ventana:
        M.rect(mw0, base, mw1, sill - 21, "lana", "D-CORTE-FINO")
        M.rect(mw0, head + 32, mw1, PT if last else top_g, "lana", "D-CORTE-FINO")
    else:
        M.rect(mw0, base, mw1, PT if last else top_g, "lana", "D-CORTE-FINO")
    # rodapié de madera lacada 12 x 70 sobre el pavimento, contra el trasdosado
    M.rect(XW_INT, L, XW_INT + 12, L + 70, "madera", "D-CORTE-FINO")
    # trasdosado Pladur
    t0, t1 = XW["mont"]; p1 = XW["pyl"][1]
    if ventana:
        trasdosado(t0, t1, p1, L - 100, sill - 22)
        trasdosado(t0, t1, p1, head + 32, top_i)
        ventana_oeste(L, sill, head)
    else:
        trasdosado(t0, t1, p1, L - 100, top_i)


def ventana_oeste(L, sill, head):
    """Ventana oscilobatiente de aluminio RPT (ITESAL IT-71 RPT, marco 71,2) recibida a la HOJA PRINCIPAL
    sobre premarco de aluminio relleno de aislamiento que enlaza con el aislamiento de la cámara
    (DB-HS 1, 2.3.3.6; detalle de clase: carpintería de aluminio con premarco relleno de aislamiento)"""
    x0, x1 = 4280, 4350                    # cerco 70 dentro del espesor de la hoja (mocheta exterior 40)
    pm1 = XW["mw"][0] + 2                  # el premarco llega hasta el aislamiento
    m0 = XW["mono"][0]
    vidrio(x0 + 33, sill + 81, head - 81, (8, 20, 6))                                    # 4+4 lam. / 20 Ar / 6 BE
    # ---------------- ALFÉIZAR
    # vierteaguas (DB-HS 1 2.3.3.6): vuelo 60 mm, pte. 11º (> 10º), goterón a 37 mm del paramento (> 20 mm),
    # talón bajo el premarco y entrega lateral de 20 mm en las jambas (ver planta)
    vf, vb = 4165, 4300
    M.poly([(vf, sill - 75), (vb, sill - 75), (vb, sill - 32), (x0, sill - 32), (vf, sill - 32 - (x0 - vf) * 0.20),
            (vf, sill - 75)], "piedra", "D-CORTE-FINO")
    M.rect(vf + 15, sill - 75, vf + 23, sill - 67, "aire", "D-CORTE-FINO")              # goterón
    M.rect(m0, sill - 85, XW["enf"][1], sill - 75, "mortero", "D-CORTE-FINO")              # cama de mortero
    M.rect(vb + 4, sill - 75, pm1, sill - 32, "xps", "D-CORTE-FINO")                       # relleno aislante bajo premarco
    M.memb([(m0 + 10, sill - 77), (vb + 2, sill - 77), (vb + 2, sill - 30)], 3)           # lámina bajo vierteaguas
    M.rect(x0, sill - 30, pm1, sill, "alu", "D-CORTE-FINO")                                # premarco tubular
    M.rect(x0 + 2, sill - 28, pm1 - 2, sill - 2, "xps", "D-CORTE-FINO")
    itesal_71(x0, sill, 1)                                                                 # marco + hoja reales
    M.rect(x0 - 6, sill - 32, x0, sill - 22, "sellado", "D-CORTE-FINO")                    # sellado exterior
    M.rect(pm1, sill - 20, XW_INT + 25, sill, "madera", "D-CORTE-FINO")                    # tablero alféizar interior
    M.rect(x1, sill, pm1, sill + 6, "sellado", "D-CORTE-FINO")
    # ---------------- DINTEL
    itesal_71(x0, head, -1)
    M.rect(x0, head, pm1, head + 30, "alu", "D-CORTE-FINO")                                # premarco tubular
    M.rect(x0 + 2, head + 2, pm1 - 2, head + 28, "xps", "D-CORTE-FINO")
    lp0, lp1 = XW["lp"]
    M.rect(lp0, head + 30, lp1, head + 220, "ladrillo")                                    # dintel pieza en U
    M.rect(lp0 + 15, head + 45, lp1 - 15, head + 220, "ha", "D-CORTE-FINO")
    for xb in (lp0 + 35, lp1 - 35):
        M.circle(xb, head + 70, 5, "acero", "D-CORTE-FINO")
    M.rect(XW["enf"][0], head + 30, XW["enf"][1], head + 220, "mortero", "D-CORTE-FINO")
    M.rect(m0, head + 15, x0 - 6, head + 30, "monocapa", "D-CORTE-FINO")                   # intradós con malla
    M.rect(m0 + 12, head + 15, m0 + 20, head + 22, "aire", "D-CORTE-FINO")                 # goterón
    M.rect(x0 - 6, head - 8, x0, head + 30, "sellado", "D-CORTE-FINO")
    # cierre interior: placa Pladur 15 + guardavivos; sellado interior
    M.rect(pm1, head + 17, XW_INT, head + 32, "pyl", "D-CORTE-FINO")
    M.rect(x1, head - 6, pm1, head, "sellado", "D-CORTE-FINO")
    M.poly([(XW_INT - 2, head + 17), (XW_INT + 2, head + 17), (XW_INT + 2, head + 45), (XW_INT, head + 45),
            (XW_INT, head + 19), (XW_INT - 2, head + 19)], "acero", "D-CORTE-FINO")


_IT71 = None


def itesal_71(x0, y0, d=1):
    """marco + hoja de la oscilobatiente de aluminio RPT ITESAL IT-71 con la geometría REAL del fabricante
    (catálogo IT-71 RPT, sección superior e inferior C-D a escala 1:1: marco 71,2, altura marco+hoja 92,7,
    varillas de poliamida, juntas EPDM central y de acristalar, calzos y espumas).
    d=+1: travesaño inferior con base en y0; d=-1: travesaño superior con cara superior en y0."""
    global _IT71
    import json as _j
    if _IT71 is None:
        _IT71 = _j.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "fuentes",
                                           "itesal_it71_vertical.json")))
    g = _IT71["inf" if d > 0 else "sup"]
    T = lambda u, w: (x0 - 7.0 + u, y0 + d * w)
    from shapely.geometry import Polygon as _P
    for l in g["perfil"]:
        if len(l) >= 4 and abs(l[0][0] - l[-1][0]) < 0.2 and abs(l[0][1] - l[-1][1]) < 0.2:
            M.shape(_P([T(*q) for q in l]).buffer(0), "blanco", "D-CORTE-FINO")
    for l in g["perfil"]:
        M.line([T(*q) for q in l], "D-CORTE-FINO")
    for l in g["detalle"]:
        M.line([T(*q) for q in l], "D-TRAMA")


# ------------------------------------------------------------ fachada ESTE
_C4600 = None


def cortizo_4600(y0, d=1):
    """marco + hoja exterior de la corredera elevable Cortizo 4600 HI con la geometría REAL de los perfiles
    (extraída de la ficha técnica de Cortizo, sección marco 160,6 / hoja 70, varillas de poliamida 35 y 24).
    y0: base del marco (d=+1, travesaño inferior) o cara superior del marco (d=-1, travesaño superior).
    Coordenadas locales: u en el sentido del vidrio, v profundidad desde la cara exterior (x = XC1 - v)."""
    global _C4600
    import json as _j
    from shapely.geometry import Polygon as _P
    if _C4600 is None:
        _C4600 = _j.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "fuentes",
                                           "cortizo_4600_lateral.json")))["alu"]
    T = lambda u, v: (XC1 - v, y0 + d * u)
    for pg in _C4600:
        g = _P([T(*q) for q in pg["ext"]], [[T(*q) for q in h] for h in pg["int"]]).buffer(0)
        M.shape(g, "acero")
    R = lambda u0, v0, u1, v1, mat: M.rect(*T(u0, v0), *T(u1, v1), mat, "D-CORTE-FINO")
    # rotura de puente térmico del marco (varillas de poliamida 35 mm + espuma de poliolefina)
    R(4.5, 106, 8.0, 135, "poliamida"); R(20.5, 106, 24.0, 135, "poliamida"); R(8.0, 109, 20.5, 132, "espuma")
    # rotura de puente térmico de la hoja (varillas 24 mm + espuma)
    R(46.0, 11.5, 49.5, 27.5, "poliamida"); R(136.0, 11.5, 139.5, 27.5, "poliamida")
    R(49.5, 13.5, 66.0, 25.5, "espuma")
    # vidrio 4+4 lam. / 16 Ar / 6 BE (v 13,5–43,5): calzo, juntas EPDM de acristalar
    R(112.0, 13.5, 117.0, 43.5, "neopreno")
    R(124.0, 10.0, 142.0, 13.5, "epdm"); R(124.0, 43.5, 142.0, 47.0, "epdm")
    # rodamiento regulable del sistema elevable (en el carril exterior) y felpudos
    if d > 0:
        M.circle(*T(30.0, 35.0), 9, "blanco", "D-CORTE-FINO"); M.circle(*T(30.0, 35.0), 3.5, "acero", "D-CORTE-FINO")
    for vv in (-1.5, 71.5):
        R(43.0, vv, 57.0, vv + 2.5, "epdm")
    return T


def fachada_este(n):
    """carpintería corredera elevable Cortizo 4600 HI de suelo a techo (planta n), perfiles reales"""
    L = SAT(n)
    Ln = L + 3000 if n > 0 else H_PB
    head = L + 2450 if n > 0 else H_PB - 550         # 5 cm bajo el falso techo
    hc = 2500 if n > 0 else H_PB - 500
    yb = L - 62                                      # base del marco
    # cerco inferior sobre perfil de arranque aislante (sin puente térmico) y premarco de acero galvanizado
    M.rect(XC0, L - 100, XC1, L - 70, "xps", "D-CORTE-FINO")
    M.rect(XC0, L - 70, XC1, L - 62, "acero", "D-CORTE-FINO")
    cortizo_4600(yb, 1)
    # cerco superior (misma sección, invertida) bajo el premarco
    cortizo_4600(head, -1)
    M.rect(XC0, head, XC1, head + 8, "acero", "D-CORTE-FINO")
    # vidrio de la hoja exterior en corte: 4+4 laminar / 16 argón / 6 bajo emisivo
    vidrio(XC1 - 28.5, yb + 117, head - 117, (8, 16, 6))
    # hoja interior (2º carril) en proyección
    for v in (88, 158):
        M.line([(XC1 - v, yb + 43), (XC1 - v, head - 43)], "D-PROYECCION")
    # cierre del capialzado: lana + chapa plegada exterior + PYL interior
    M.rect(XE["mw"][0], head + 8, XE["mw"][1], Ln - 300, "lana", "D-CORTE-FINO")
    M.rect(XE["mw"][1], head + 8, XE["mw"][1] + 3, Ln - 300, "alu", "D-CORTE-FINO")
    M.rect(XC0 - 40, head + 8, XE["mw"][0], Ln - 400, "lana", "D-CORTE-FINO")
    M.rect(XC0 - 55, head + 8, XC0 - 40, L + hc + 15, "pyl", "D-CORTE-FINO")      # tabica Pladur hasta el techo
    # jamba en proyección (trasdosado y hoja exterior a ambos lados del hueco)
    for x in (XE["pyl"][0], XE["lp"][0], XE["mono"][1]):
        M.line([(x, L), (x, head)], "D-PROYECCION")
    # sellados de silicona neutra sobre cordón de fondo de junta
    M.rect(XC1, L - 62, XC1 + 8, L - 50, "sellado", "D-CORTE-FINO")
    M.rect(XC1, head - 8, XC1 + 8, head + 8, "sellado", "D-CORTE-FINO")
    cordon(XC1 + 6, L - 44, 5); cordon(XC1 + 6, head - 14, 5)


def balcon(n):
    """voladizo de balcón con Isokorb, pendiente 1,5 % en la propia losa, barandilla y celosía"""
    L = SAT(n)
    t0 = L - 100
    xs, xe = XE["mw"][1], XB1
    drop = round((xe - xs) * 0.015)
    # losa del voladizo (canto 200 en arranque) con pendiente superior y goterón
    M.poly([(xs, t0), (xe, t0 - drop), (xe, L - 300), (xe - 40, L - 300), (xe - 40, L - 285), (xe - 55, L - 285),
            (xe - 55, L - 300), (xs, L - 300)], "ha", "D-ESTRUCTURA")
    armar(xs, xe, L - 300, t0, rc=30, hk0=False, yt1=t0 - drop)
    isokorb(XE["mw"][0], XE["mw"][1], t0)
    # impermeabilización (ESTERDAN 40 P ELAST adherida) + geotextil + mortero + gres
    M.memb([(XC0 + 10, L - 70), (XC1 + 20, L - 70), (XC1 + 20, t0 + 4), (xe - 4, t0 - drop + 4), (xe - 4, t0 - drop - 60)], 5)
    yb = lambda x: t0 + 8 - (x - xs) * 0.015
    xg0, cx0, cx1 = XC1 + 25, xe - 220, xe - 70           # solado | canaleta de borde | remate
    for a_, b_ in ((xg0, cx0), (cx1, xe - 25)):
        M.poly([(a_, yb(a_)), (b_, yb(b_)), (b_, yb(b_) + 30), (a_, yb(a_) + 30)], "mortero", "D-CORTE-FINO")
        M.poly([(a_, yb(a_) + 30), (b_, yb(b_) + 30), (b_, yb(b_) + 42), (a_, yb(a_) + 42)], "gres", "D-CORTE-FINO")
    M.rect(XC1 + 2, yb(xg0), xg0, yb(xg0) + 42, "sellado", "D-CORTE-FINO")      # junta perimetral bajo el cerco
    # canaleta lineal de acero inox con rejilla en el BORDE (punto bajo): recoge el agua del balcón
    # y desagua lateralmente al sumidero del extremo del balcón
    cy = yb(cx1) - 4
    ct = yb(cx0) + 42
    M.poly([(cx0, ct), (cx0, cy), (cx1, cy), (cx1, ct), (cx1 - 4, ct), (cx1 - 4, cy + 4), (cx0 + 4, cy + 4),
            (cx0 + 4, ct)], "acero", "D-CORTE-FINO")
    M.rect(cx0 + 4, ct - 8, cx1 - 4, ct, "aire", "D-CORTE-FINO")
    for i in range(6):
        xx = cx0 + 12 + i * 23
        M.rect(xx, ct - 12, xx + 6, ct, "acero", "D-CORTE-FINO")
    # perfil de borde de aluminio con goterón (tipo Schlüter BARA-RT)
    ye = yb(xe - 25)
    M.poly([(xe - 70, ye + 30), (xe - 25, ye + 30), (xe - 25, ye + 44), (xe + 3, ye + 44), (xe + 3, ye - 30),
            (xe - 1, ye - 30), (xe - 1, ye + 40), (xe - 70, ye + 34)], "alu", "D-CORTE-FINO")
    # barandilla: pletinas de acero 50x12 ancladas al canto + pasamanos de madera
    yt = L + 1030
    M.rect(xe + 3, L - 280, xe + 15, yt - 45, "acero", "D-CORTE")
    M.rect(xe, L - 270, xe + 3, L - 150, "acero", "D-CORTE-FINO")
    for yy in (L - 245, L - 175):
        M.line([(xe - 90, yy), (xe + 15, yy)], "D-CORTE-FINO")            # anclaje químico M12
        M.line([(xe - 90, yy + 12), (xe + 15, yy + 12)], "D-CORTE-FINO")
    M.rect(xe - 50, yt - 45, xe + 30, yt, "madera", "D-CORTE")
    # balaustres verticales de madera (proyección)
    for xx in (xe - 30, xe - 10):
        M.line([(xx, ye + 44), (xx, yt - 45)], "D-PROYECCION")
    celosia(n)


def celosia(n):
    """Celosía corredera exterior: paneles RENSON LOGGIA (bastidor 40x70) con lamas
    verticales de madera; carril superior suspendido + guía inferior en T (12,5)."""
    L = SAT(n)
    Ln = L + 3000
    xe = XB1
    px0, px1 = xe + 50, xe + 120                        # plano de paneles (70)
    # guía inferior: ménsula de acero anclada al canto + guía T 12,5
    M.poly([(xe, L - 250), (xe + 8, L - 250), (xe + 8, L - 140), (px1 + 25, L - 140), (px1 + 25, L - 130),
            (xe, L - 130)], "acero", "D-CORTE-FINO")
    M.rect(px0 + 30, L - 130, px0 + 40, L - 118, "alu", "D-CORTE-FINO")
    M.rect(px0 + 20, L - 130, px0 + 50, L - 126, "alu", "D-CORTE-FINO")
    # carril superior suspendido del canto del voladizo superior
    yr = Ln - 300                                         # intradós del voladizo superior
    M.poly([(xe, yr + 60), (xe + 8, yr + 60), (xe + 8, yr - 8), (px1 + 25, yr - 8), (px1 + 25, yr), (xe, yr)],
           "acero", "D-CORTE-FINO")
    M.rect(px0 - 5, yr - 68, px1 + 5, yr - 8, "alu", "D-CORTE-FINO")
    M.rect(px0 + 5, yr - 60, px1 - 5, yr - 30, "aire", "D-CORTE-FINO")
    for xx in (px0 + 15, px1 - 25):
        M.circle(xx + 5, yr - 45, 9, "neopreno", "D-CORTE-FINO")          # rodamientos del carro
    pb, pt = L - 116, yr - 90
    # bastidor (travesaños inferior y superior en corte)
    M.rect(px0, pb, px1, pb + 40, "alu", "D-CORTE-FINO")
    M.rect(px0, pt - 40, px1, pt, "alu", "D-CORTE-FINO")
    M.line([(px0 + 35, pt), (px0 + 35, yr - 68)], "D-CORTE-FINO")      # colgador
    # lama vertical de madera de cedro 30x70 (cortada longitudinalmente)
    M.rect(px0 + 20, pb + 40, px0 + 50, pt - 40, "madera_l", "D-CORTE-FINO")
    for yy in range(int(pb + 140), int(pt - 80), 260):
        M.line([(px0 + 24, yy), (px0 + 46, yy + 40)], "D-TRAMA")
    # montante del bastidor en proyección
    M.line([(px0, pb + 40), (px0, pt - 40)], "D-PROYECCION")
    M.line([(px1, pb + 40), (px1, pt - 40)], "D-PROYECCION")


# ------------------------------------------------------------ galería (oeste)
def barandilla_canto(xe, L, yfloor):
    """barandilla de acero anclada lateralmente al canto del voladizo (sin pretil):
    pletinas verticales 50x12 c/1,00 m con anclaje químico M12, barrotes de acero c/10 cm
    (proyección) y pasamanos de madera a +1,10 m sobre el pavimento (DB-SUA 1, 3.2)"""
    yt = yfloor + 1100
    M.rect(xe - 21, L - 280, xe - 9, yt - 45, "acero", "D-CORTE")
    for yy in (L - 245, L - 175):
        M.line([(xe - 21, yy), (xe + 90, yy)], "D-CORTE-FINO")              # anclaje químico M12
        M.line([(xe - 21, yy + 12), (xe + 90, yy + 12)], "D-CORTE-FINO")
    M.rect(xe - 55, yt - 45, xe + 25, yt, "madera", "D-CORTE")
    # bastidor: travesaños tubulares 40x20 (en corte) y barrotes Ø16 c/10 cm (luz 84 mm < 100, proyección).
    # Travesaño inferior a 30 mm del pavimento (≤ 50 mm) y superior a +0,94: sin puntos escalables
    # entre 0,30 y 0,50 m (DB-SUA 1, 3.2.3)
    for yy in (yfloor + 30, yt - 160):
        M.rect(xe - 9, yy, xe + 11, yy + 40, "acero", "D-CORTE-FINO")
        M.rect(xe - 7, yy + 2, xe + 9, yy + 38, "aire", "D-CORTE-FINO")
    for xx in (xe - 7, xe + 9):
        M.line([(xx, yfloor + 70), (xx, yt - 160)], "D-PROYECCION")


def galeria(n):
    """voladizo de galería (planta n) con Isokorb. Borde libre con barandilla anclada al canto
    (sin pretil). Pavimento con pendiente 1 % hacia el borde exterior, canal inox con rejilla en
    el punto bajo y perfil de borde con goterón"""
    L = SAT(n)
    t0 = L - 100
    xs, xe = XW["mw"][0], XP0
    M.rect(xe, L - 300, xs, t0, "ha", "D-ESTRUCTURA")
    armar(xe, xs, L - 300, t0, rc=30, hk1=False)
    M.rect(xe + 40, L - 300, xe + 55, L - 285, "aire", "D-CORTE-FINO")    # goterón
    isokorb(XW["mw"][0], XW["mw"][1], t0)
    cx0, cx1 = xe + 25, xe + 175                                           # canal de borde
    yb = lambda x: t0 + 6 + (x - cx1) * 0.010
    # impermeabilización adherida: baja por el canto bajo el perfil y remonta en fachada
    M.memb([(xe - 1.5, t0 - 50), (xe - 1.5, t0 + 4), (XW["lp"][1], t0 + 4)], 4)
    # remonte en fachada: 20 cm sobre el pavimento (DB-HS 1 2.4.4.1.2), protegido por el zócalo hidrófugo
    M.memb([(XW["mono"][0] - 3, t0 + 4), (XW["mono"][0] + 2, t0 + 8), (XW["mono"][0] + 2, t0 + 280)], 4)
    M.poly([(cx1, t0 + 6), (XW["mono"][0], t0 + 6), (XW["mono"][0], yb(XW["mono"][0]) + 33), (cx1, yb(cx1) + 33)],
           "mortero", "D-CORTE-FINO")
    M.poly([(cx1, yb(cx1) + 33), (XW["mono"][0], yb(XW["mono"][0]) + 33), (XW["mono"][0], yb(XW["mono"][0]) + 45),
            (cx1, yb(cx1) + 45)], "gres", "D-CORTE-FINO")
    ct = yb(cx1) + 45
    M.poly([(cx0, ct), (cx0, t0 + 6), (cx1, t0 + 6), (cx1, ct), (cx1 - 4, ct), (cx1 - 4, t0 + 10), (cx0 + 4, t0 + 10),
            (cx0 + 4, ct)], "acero", "D-CORTE-FINO")
    for i in range(6):
        xx = cx0 + 12 + i * 23
        M.rect(xx, ct - 12, xx + 6, ct, "acero", "D-CORTE-FINO")
    # perfil de borde de aluminio en L con goterón sobre el canto
    M.poly([(xe - 6, t0 - 60), (xe - 3, t0 - 60), (xe - 3, ct - 4), (cx0, ct - 4), (cx0, ct), (xe - 6, ct)],
           "alu", "D-CORTE-FINO")
    barandilla_canto(xe, L, ct)


def bajante_galeria(y0, y1):
    """bajante vista de acero galvanizado Ø90 adosada a la cara interior del peto (proyección)"""
    M.line([(BG_X - BG_R, y0), (BG_X - BG_R, y1)], "D-INSTALACIONES")
    M.line([(BG_X + BG_R, y0), (BG_X + BG_R, y1)], "D-INSTALACIONES")


def bajante_patinillo(y0, y1, cortafuego_en=()):
    """bajante de pluviales de cubierta PVC Ø110 insonorizada (FONODAN BJ) en patinillo"""
    M.rect(BAJ_X - BAJ_R - 12, y0, BAJ_X - BAJ_R, y1, "impacto", "D-CORTE-FINO")
    M.rect(BAJ_X + BAJ_R, y0, BAJ_X + BAJ_R + 12, y1, "impacto", "D-CORTE-FINO")
    M.rect(BAJ_X - BAJ_R, y0, BAJ_X - BAJ_R + 3.2, y1, "acero", "D-INSTALACIONES")
    M.rect(BAJ_X + BAJ_R - 3.2, y0, BAJ_X + BAJ_R, y1, "acero", "D-INSTALACIONES")
    for yc in cortafuego_en:   # collarín intumescente en el paso de forjado
        M.rect(BAJ_X - BAJ_R - 40, yc - 50, BAJ_X - BAJ_R - 12, yc, "sellado", "D-CORTE-FINO")
        M.rect(BAJ_X + BAJ_R + 12, yc - 50, BAJ_X + BAJ_R + 40, yc, "sellado", "D-CORTE-FINO")


def cajeado(L, hc=2500):
    """cajeado del bajante: tabique Pladur 2x12,5 sobre montante 48 (x 4.800–4.873)"""
    M.rect(4800, L, 4848, L + hc, "lana", "D-CORTE-FINO")
    M.rect(4848, L, 4861, L + hc, "pyl", "D-CORTE-FINO")
    M.rect(4861, L, 4873, L + hc, "pyl", "D-CORTE-FINO")


# ======================================================= PLANTAS 1 A 6 (TIPO)
def planta_tipo(n):
    L = SAT(n)
    losa(L)
    suelo_int(L, XW_INT, XC0)
    galeria(n)
    balcon(n)
    fachada_oeste(n)
    fachada_este(n)
    techo(L, XW_INT, XC0 - 55)


for n in range(1, NP):
    planta_tipo(n)


# ============================================================ ÚLTIMA PLANTA P5 (+16)
L7 = SAT(NP)
losa(L7)
suelo_int(L7, XW_INT, XC0)
balcon(NP)
fachada_oeste(NP, ventana=False, last=True)      # la sección pasa por un paño ciego (composición completa del muro)
fachada_este(NP)
techo(L7, XW_INT, XC0 - 55)

# --- terraza comunitaria +16,00 sobre la galería de P4 (exterior): sin aislamiento
t7 = L7 - 100
M.rect(XP0, L7 - 300, XW["mw"][0], t7, "ha", "D-ESTRUCTURA")
armar(XP0, XW["mw"][0], L7 - 300, t7, rc=30, hk1=False)
M.rect(XP0 + 40, L7 - 300, XP0 + 55, L7 - 285, "aire", "D-CORTE-FINO")    # goterón
isokorb(XW["mw"][0], XW["mw"][1], t7)
SUM_T = 2560 + GX                                                              # sumidero terraza
TER = L7 + 80                                                             # pavimento terraza +16,08
fp = lambda x: t7 + 20 + abs(x - SUM_T) * 0.015                          # cara sup. formación de pendientes
XJ0 = 3640                                                                # borde de la jardinera
xs_t = [XP0, SUM_T - 60, SUM_T + 60, XJ0, XW["mono"][0]]
M.poly([(XP0, t7)] + [(x, fp(x)) for x in xs_t] + [(XW["mono"][0], t7)], "ligero", "D-CORTE-FINO")
# hueco del sumidero en la formación de pendientes
mb = [(XP0 - 1.5, t7 - 50), (XP0 - 1.5, fp(XP0) + 4)] + [(x, fp(x) + 4) for x in xs_t[1:]] + \
     [(XW["mono"][0] - 3, fp(XW["mono"][0]) + 4), (XW["mono"][0] - 3, L7 + 565)]
M.memb(mb, 8)                                                            # GLASDAN 40 P + ESTERDAN PLUS 50/GP VERDE JARDÍN
M.geo([(x, y + 9) for x, y in mb[1:-1]])                                  # DANOFELT PY 200
# --- sumidero sifónico con cazoleta EPDM y rejilla bajo pavimento
M.rect(SUM_T - 45, L7 - 420, SUM_T - 42, fp(SUM_T) + 4, "pvc", "D-CORTE-FINO")
M.rect(SUM_T + 42, L7 - 420, SUM_T + 45, fp(SUM_T) + 4, "pvc", "D-CORTE-FINO")
M.rect(SUM_T - 180, fp(SUM_T) - 2, SUM_T - 45, fp(SUM_T) + 3, "epdm", "D-CORTE-FINO")
M.rect(SUM_T + 45, fp(SUM_T) - 2, SUM_T + 180, fp(SUM_T) + 3, "epdm", "D-CORTE-FINO")
M.rect(SUM_T - 95, fp(SUM_T) + 12, SUM_T + 95, fp(SUM_T) + 22, "acero", "D-CORTE-FINO")   # rejilla
# --- pavimento flotante: plots regulables + baldosa porcelánica 20 mm (600x600) a +16,00
_jt = list(range(XP0 + 140, XJ0 - 60, 600))
for xp in _jt:
    plot_reg(xp, fp(xp) + 13, TER - 20)
baldosas(XP0 + 3, XJ0 - 20, TER - 20, _jt)
# borde libre: perfil de aluminio en Z (cierre lateral del pavimento flotante + goterón sobre el canto)
M.rect(XP0 - 6, t7 - 60, XP0 - 3, TER, "alu", "D-CORTE-FINO")
M.rect(XP0 - 6, TER, XP0 + 25, TER + 3, "alu", "D-CORTE-FINO")
M.rect(XP0 - 3, TER - 20, XP0 + 3, TER, "neopreno", "D-CORTE-FINO")
barandilla_canto(XP0, L7, TER)
# --- jardinera corrida junto a fachada (Danosa INT1 sin aislamiento): DANODREN JARDÍN + sustrato 350
yj = lambda x: fp(x) + 13
M.poly([(XJ0, yj(XJ0)), (XW["mono"][0] - 8, yj(XW["mono"][0])), (XW["mono"][0] - 8, yj(XW["mono"][0]) + 20),
        (XJ0, yj(XJ0) + 20)], None, "D-CORTE-FINO")
M.nodular(XJ0 + 10, XW["mono"][0] - 15, yj(XJ0) + 3, h=14, p=26)
SUBS_TOP = L7 + 330
M.poly([(XJ0 + 8, yj(XJ0) + 22), (XW["mono"][0] - 8, yj(XW["mono"][0]) + 22), (XW["mono"][0] - 8, SUBS_TOP),
        (XJ0 + 8, SUBS_TOP)], "sustrato", "D-CORTE-FINO")
# perfil de contención de acero galvanizado en L (h=400) con perforaciones de drenaje
M.poly([(XJ0, yj(XJ0)), (XJ0 + 8, yj(XJ0)), (XJ0 + 8, SUBS_TOP + 40), (XJ0, SUBS_TOP + 40)], "acero", "D-CORTE-FINO")
M.poly([(XJ0 - 140, yj(XJ0)), (XJ0, yj(XJ0)), (XJ0, yj(XJ0) + 6), (XJ0 - 140, yj(XJ0) + 6)], "acero", "D-CORTE-FINO")
# lámina antirraíz en el paramento (remonte 200 sobre el sustrato) + perfil Danosa + sellado
M.rect(XW["mono"][0] - 8, SUBS_TOP + 200, XW["mono"][0], SUBS_TOP + 230, "alu", "D-CORTE-FINO")
M.rect(XW["mono"][0] - 12, SUBS_TOP + 230, XW["mono"][0], SUBS_TOP + 242, "sellado", "D-CORTE-FINO")
M.geo([(XJ0 + 10, yj(XJ0) + 22), (XW["mono"][0] - 10, yj(XW["mono"][0]) + 22), (XW["mono"][0] - 10, SUBS_TOP)])
# arbustos (símbolo)
for cx, r in ((3800, 170), (4050, 140)):
    pts = []
    for i in range(0, 361, 18):
        a = math.radians(i)
        rr = r * (1 + 0.12 * math.sin(5 * a))
        pts.append((cx + rr * math.cos(a), SUBS_TOP + r * 0.95 + rr * 0.9 * math.sin(a)))
    M.line(pts, "D-VEGETACION")
    M.line([(cx, SUBS_TOP), (cx, SUBS_TOP + r * 0.6)], "D-VEGETACION")

# ============================================================ CUBIERTA +19
RT = ROOF - 100           # cara superior de la losa de cubierta (24.900)
# losa interior (hasta la cara interior de la cámara) + vuelo este con Isokorb
M.rect(XSL0, ROOF - 400, XSL1, RT, "ha", "D-ESTRUCTURA")
armar(XSL0, XSL1, ROOF - 400, RT)
isokorb(XE["mw"][0], XE["mw"][1], RT)
M.rect(XE["mw"][1], ROOF - 300, XB1, RT, "ha", "D-ESTRUCTURA")
armar(XE["mw"][1], XB1, ROOF - 300, RT, rc=30, hk0=False)
# petos de HA e=150 (oeste sobre la losa, este sobre el vuelo) hasta +25,50
M.rect(XSL0, RT, XSL0 + 150, PT, "ha", "D-ESTRUCTURA")
M.rect(XB1 - 150, RT, XB1, PT, "ha", "D-ESTRUCTURA")
armar_v(XSL0, XSL0 + 150, RT, PT, rc=30)
armar_v(XB1 - 150, XB1, RT, PT, rc=30, d=-1)
# fachada oeste: hoja exterior pasante hasta coronación (ver fachada_oeste(7, ventana=False, last=True)      # la sección pasa por un paño ciego (composición completa del muro))
# llaves de atado de la hoja exterior al canto (varilla inox)
for yy in (ROOF - 250, ROOF + 200):
    M.line([(XW["lp"][0] + 40, yy), (XSL0 + 60, yy)], "D-CORTE-FINO")
# fachada este: frente del vuelo + peto aislado por el exterior (XPS 40) + chapa
M.rect(XB1, ROOF - 300, XB1 + 40, PT, "xps", "D-CORTE-FINO")
M.rect(XB1 + 40, ROOF - 310, XB1 + 43, PT, "alu", "D-CORTE-FINO")
# albardillas de aluminio plegado: pendiente 10,5º (> 10º, DB-HS 1 2.3.3.7) hacia la cubierta, para no manchar
# la fachada, y goterones separados > 20 mm de ambos paramentos del peto
for xo, xi in ((XW["mono"][0] - 30, XSL0 + 228), (XB1 + 75, XB1 - 175)):   # oeste: cubre también el XPS 40 interior del peto
    d = 0.185 * abs(xo - xi)
    hi, lo = PT + 8 + d, PT + 8
    sg = 1 if xi > xo else -1
    M.poly([(xo, hi), (xi, lo), (xi, PT - 40), (xi - 3 * sg, PT - 40), (xi - 3 * sg, lo - 3), (xo + 3 * sg, hi - 3),
            (xo + 3 * sg, PT - 40), (xo, PT - 40)], "alu", "D-CORTE-FINO")
    M.poly([(xo + 3 * sg, PT), (xi - 3 * sg, PT), (xi - 3 * sg, lo - 3), (xo + 3 * sg, hi - 3)], "xps", "D-CORTE-FINO")

# --- formación de pendientes 1,5 % hacia el sumidero oeste (hormigón aligerado)
SUM_R = 4900
fpr = lambda x: RT + 30 + abs(x - SUM_R) * 0.015
xin0, xin1 = XSL0 + 150, XB1 - 150
xs_r = [xin0, SUM_R - 70, SUM_R + 70, xin1]
# junta perimetral de la formación de pendientes con los petos: EPS 12 mm (DB-HS 1 2.4.3.1)
M.poly([(xin0 + 12, RT)] + [(xin0 + 12, fpr(xin0 + 12))] + [(x, fpr(x)) for x in xs_r[1:-1]] +
       [(xin1 - 12, fpr(xin1 - 12)), (xin1 - 12, RT)], "ligero", "D-CORTE-FINO")
for xa in (xin0, xin1 - 12):
    M.rect(xa, RT, xa + 12, fpr(xa + 6), "xps", "D-CORTE-FINO")
# chaflán de mortero a 45º (5 cm) en el encuentro con los petos, bajo la lámina
CH = 50
M.poly([(xin0, fpr(xin0)), (xin0 + CH, fpr(xin0 + CH)), (xin0, fpr(xin0) + CH)], "mortero", "D-CORTE-FINO")
M.poly([(xin1, fpr(xin1)), (xin1 - CH, fpr(xin1 - CH)), (xin1, fpr(xin1) + CH)], "mortero", "D-CORTE-FINO")
# lámina bicapa GLASDAN 40 P ELAST + ESTERDAN PLUS 50/GP ELAST VERDE JARDÍN (antirraíces)
mbr = [(xin0 + 4, PT - 80), (xin0 + 4, fpr(xin0) + CH + 6), (xin0 + CH + 6, fpr(xin0 + CH + 6) + 4)] + \
      [(x, fpr(x) + 4) for x in xs_r[1:-1]] + \
      [(xin1 - CH - 6, fpr(xin1 - CH - 6) + 4), (xin1 - 4, fpr(xin1) + CH + 6), (xin1 - 4, PT - 80)]
M.memb(mbr, 8)
M.geo([(x, y + 9) for x, y in mbr[1:-1]])                                   # DANOFELT PY 200
# aislamiento DANOPREN TR 100 (XPS) siguiendo la pendiente (hueco en el sumidero)
for a, b in ((xin0 + CH + 12, SUM_R - 160), (SUM_R + 160, xin1 - CH - 12)):
    M.poly([(a, fpr(a) + 12), (b, fpr(b) + 12), (b, fpr(b) + 112), (a, fpr(a) + 112)], "xps", "D-CORTE-FINO")
    M.geo([(a, fpr(a) + 115), (b, fpr(b) + 115)])                           # DANOFELT PY 200


def _sloped_nodular(a, b, f, off, h=18, p=24):
    pts = []
    x = a
    while x < b:
        xa = min(x + p * 0.25, b); xb = min(x + p * 0.75, b); xc = min(x + p, b)
        pts += [(x, f(x) + off), (xa, f(xa) + off), (xa + 2, f(xa) + off + h), (xb - 2, f(xb) + off + h),
                (xb, f(xb) + off), (xc, f(xc) + off)]
        x += p
    M.line(pts, "D-CORTE-FINO")


# rebosadero en el peto oeste (DB-HS 1 2.4.4.1.6): tubo PVC Ø 75 con pendiente hacia el exterior, boca por
# encima de la grava y por debajo del remate de la lámina; sobresale 60 mm (> 50) del paramento con goterón
RB_IN, RB_D = ROOF + 260, 75
rb = lambda x: RB_IN - (xin0 - x) * 0.03
xo = XW["mono"][0] - 60
M.poly([(xo, rb(xo)), (xin0, rb(xin0)), (xin0, rb(xin0) + RB_D), (xo, rb(xo) + RB_D)], "aire", "D-CORTE-FINO")
for d in (0, RB_D - 4):
    M.poly([(xo, rb(xo) + d), (xin0 + 4, rb(xin0) + d), (xin0 + 4, rb(xin0) + d + 4), (xo, rb(xo) + d + 4)],
           "pvc", "D-CORTE-FINO")
M.rect(xin0 + 4, rb(xin0) - 40, xin0 + 12, rb(xin0) + RB_D + 40, "epdm", "D-CORTE-FINO")   # collarín soldado a la lámina
# XPS 40 en la cara interior del peto oeste (el peto de HA queda dentro del aislamiento de fachada; sin esta
# capa su cara hacia la cubierta sería un puente térmico): desde el chaflán hasta la albardilla, con hueco
# para el rebosadero, cuyo tubo lo atraviesa
XPI0, XPI1 = xin0 + 13, xin0 + 53
for y0_, y1_ in ((fpr(xin0) + CH + 12, rb(XPI1) - 6), (rb(xin0) + RB_D + 6, PT)):
    M.rect(XPI0, y0_, XPI1, y1_, "xps", "D-CORTE-FINO")
for d in (0, RB_D - 4):
    M.poly([(xin0 + 4, rb(xin0 + 4) + d), (XPI1 + 6, rb(XPI1 + 6) + d), (XPI1 + 6, rb(XPI1 + 6) + d + 4),
            (xin0 + 4, rb(xin0 + 4) + d + 4)], "pvc", "D-CORTE-FINO")

# DANODREN R-20 + DANOFELT PY 200 filtrante + sustrato DANOGREEN TERRA 60 + DANOGREEN SEDUM
GRV = 420    # banda perimetral de grava (zona estéril) junto a petos
for a, b in ((xin0 + CH + 12, SUM_R - 160), (SUM_R + 160, xin1 - CH - 12)):
    _sloped_nodular(a, b, fpr, 117, h=18)
    M.geo([(a, fpr(a) + 138), (b, fpr(b) + 138)])
# grava 16/32: el sumidero está a 29 cm del peto oeste, así que la banda perimetral oeste y la del
# sumidero forman una sola zona de grava; al este, banda perimetral de 42 cm
xg_w = (XPI1 + 4, SUM_R + 300)
xg_e = (xin1 - GRV, xin1 - 10)
for a, b in (xg_w, xg_e):           # grava enrasada con el sustrato (misma cara superior, paralela a la pendiente)
    M.poly([(a, fpr(a) + 143), (b, fpr(b) + 143), (b, fpr(b) + 200), (a, fpr(a) + 200)], "grava", "D-CORTE-FINO")
# sustrato entre bandas (cara superior paralela a la pendiente)
for a, b in ((xg_w[1] + 8, xg_e[0] - 8),):
    M.poly([(a, fpr(a) + 140), (b, fpr(b) + 140), (b, fpr(b) + 200), (a, fpr(a) + 200)], "sustrato", "D-CORTE-FINO")
    # sedum (manta precultivada 20–40)
    x = a + 30
    pts = []
    while x < b - 30:
        y = fpr(x) + 200
        pts += [(x, y), (x + 12, y + 28), (x + 25, y + 6), (x + 38, y + 34), (x + 52, y)]
        x += 60
    M.line(pts, "D-VEGETACION")
# perfiles separadores grava/sustrato: perfil en L de aluminio perforado (tipo ZinCo), ala vertical h 60
# enrasada con el sustrato y ala horizontal de 100 bajo la grava, que la sujeta con su peso
for x, s in ((xg_w[1], -1), (xg_e[0], 1)):
    M.rect(x - 4, fpr(x) + 140, x + 4, fpr(x) + 210, "acero", "D-CORTE")
    M.rect(min(x, x + s * 100), fpr(x) + 140, max(x, x + s * 100), fpr(x) + 145, "acero", "D-CORTE")
    for yy in (fpr(x) + 158, fpr(x) + 182):                      # perforaciones (drenaje lateral)
        M.rect(x - 4, yy, x + 4, yy + 8, "blanco", "D-CORTE-FINO")
# remate perimetral: banda de refuerzo + banda de terminación + perfil Danosa + sellado
for xw, s in ((xin0, 1), (xin1, -1)):
    y = PT - 110
    M.rect(xw if s > 0 else xw - 8, y, xw + 8 if s > 0 else xw, y + 30, "alu", "D-CORTE-FINO")
    M.rect(xw if s > 0 else xw - 12, y + 30, xw + 12 if s > 0 else xw, y + 42, "sellado", "D-CORTE-FINO")
# sumidero: cazoleta DANOSA de EPDM soldada a la banda de adherencia + paragravillas
M.rect(SUM_R - 55, ROOF - 470, SUM_R - 52, fpr(SUM_R) + 4, "pvc", "D-CORTE-FINO")
M.rect(SUM_R + 52, ROOF - 470, SUM_R + 55, fpr(SUM_R) + 4, "pvc", "D-CORTE-FINO")
M.rect(SUM_R - 200, fpr(SUM_R) - 2, SUM_R - 55, fpr(SUM_R) + 4, "epdm", "D-CORTE-FINO")
M.rect(SUM_R + 55, fpr(SUM_R) - 2, SUM_R + 200, fpr(SUM_R) + 4, "epdm", "D-CORTE-FINO")
pg0, pg1 = fpr(SUM_R) + 8, fpr(SUM_R) + 250
M.rect(SUM_R - 95, pg0, SUM_R + 95, pg1, None, "D-CORTE-FINO")              # paragravillas
for i in range(1, 8):
    yy = pg0 + i * (pg1 - pg0) / 8
    M.line([(SUM_R - 95, yy), (SUM_R + 95, yy)], "D-CORTE-FINO")
M.rect(SUM_R - 95, pg1, SUM_R + 95, pg1 + 10, "acero", "D-CORTE-FINO")

# ============================================================ PLANTA BAJA
PAT0 = 1040 if PROY else XP0 - 400                  # arranque del patio (muro del patio inglés)
XG0 = 1340 if PROY else 3200                      # arranque dibujado del techo del garaje / solera
L0 = 0
# losa de PB (techo del sótano): continua desde el patio hasta el muro este
# bajo el patio la losa se rebaja 15 cm (cuelgue de 30 cm bajo la fachada) para alojar el XPS de la
# cubierta invertida del patio: la losa queda envuelta por el aislamiento (XPS arriba, lana abajo) y se
# elimina el puente térmico del forjado que salía del interior al patio
XS_ = XW["mono"][0]
M.poly([(PAT0, -550), (XS_ + 300, -550), (XS_ + 300, -400), (11400, -400), (11400, -100), (XS_, -100),
        (XS_, -250), (PAT0, -250)], "ha", "D-ESTRUCTURA")
armar(PAT0, XS_ + 300, -550, -250, rc=35, hk1=False)
armar(XS_ + 300, 11400, -400, -100, rc=35, hk0=False)
suelo_pb(XW_INT, XC0)
# techo del garaje: intradós de la losa visto (HA-30 e=30, REI 120; garaje fuera de la envolvente).
# El aislamiento de las oficinas va SOBRE la losa, bajo el solado (suelo_pb): la losa entera queda en el
# lado frío y no hay puente térmico ni con el muro de sótano ni con el patio (CTE CEC, suelo sobre
# espacio no habitable con aislamiento superior)
# fachada este PB: corredera Cortizo 4600 HI (escaparate) con cierre superior
fachada_este(0)
# fachada oeste PB (a patio): misma composición de doble hoja
fachada_oeste(0)
techo(0, XW_INT, XC0 - 55, hc=H_PB - 500)
# patio sobre el sótano (exterior, sin aislamiento): pendientes + bicapa + geotextil + plots + baldosa
PAT_S = 3300 + GX
fpp = lambda x: -250 + 25 + abs(x - PAT_S) * 0.015
xs_p = [PAT0, PAT_S - 60, PAT_S + 60, XW["mono"][0]]
M.poly([(PAT0, -250)] + [(x, fpp(x)) for x in xs_p] + [(XW["mono"][0], -250)], "ligero", "D-CORTE-FINO")
mbp = [(x, fpp(x) + 4) for x in xs_p[:-1]] + [(XW["mono"][0] - 3, fpp(XW["mono"][0]) + 4), (XW["mono"][0] + 2, fpp(XW["mono"][0]) + 8),
                                     (XW["mono"][0] + 2, 230)]
M.memb(mbp, 8)
M.geo([(x, y + 9) for x, y in mbp[:-1]])
# cubierta invertida del patio: XPS DANOPREN TR 60 + geotextil (hueco alrededor del sumidero)
for a_, b_ in ((PAT0, PAT_S - 170), (PAT_S + 170, XW["mono"][0] - 8)):
    xx_ = [a_, b_] if not (a_ < PAT_S < b_) else [a_, b_]
    M.poly([(a_, fpp(a_) + 11), (b_, fpp(b_) + 11), (b_, fpp(b_) + 71), (a_, fpp(a_) + 71)], "xps", "D-CORTE-FINO")
    M.geo([(a_, fpp(a_) + 73), (b_, fpp(b_) + 73)])
_jp = list(range(PAT0 + 100, XW["mono"][0] - 60, 600))
for xp in _jp:
    plot_reg(xp, fpp(xp) + 75, -40)
baldosas(PAT0 + 10, XW["mono"][0] - 10, -40, _jp)
# bajante PVC del sumidero del patio: atraviesa la losa (pasatubos) y sigue colgada del techo del garaje
# con codo y tramo horizontal (pte. ≥ 1 %) sujeto con abrazadera isofónica y varilla roscada
M.rect(PAT_S - 42, -805, PAT_S - 39, fpp(PAT_S) + 4, "pvc", "D-CORTE-FINO")
M.rect(PAT_S + 39, -718, PAT_S + 42, fpp(PAT_S) + 4, "pvc", "D-CORTE-FINO")
M.poly([(PAT_S + 39, -718), (PAT_S + 900, -727), (PAT_S + 900, -730), (PAT_S + 39, -721)], "pvc", "D-CORTE-FINO")
M.poly([(PAT_S - 42, -805), (PAT_S + 900, -814), (PAT_S + 900, -811), (PAT_S - 39, -802)], "pvc", "D-CORTE-FINO")
M.line([(PAT_S + 900, -700), (PAT_S + 900, -835)], "D-CORTE-FINO")
for xa in (PAT_S + 450,):
    M.line([(xa - 3, -550), (xa - 3, -718)], "D-CORTE-FINO"); M.line([(xa + 3, -550), (xa + 3, -718)], "D-CORTE-FINO")
    M.rect(xa - 4, -550 + 0, xa + 4, -510, "acero", "D-CORTE-FINO")
    M.poly([(xa - 52, -718), (xa + 52, -718), (xa + 52, -712), (xa - 52, -712)], "acero", "D-CORTE-FINO")
    M.poly([(xa - 52, -815), (xa + 52, -815), (xa + 52, -809), (xa - 52, -809)], "acero", "D-CORTE-FINO")
M.rect(PAT_S - 160, fpp(PAT_S) - 2, PAT_S - 42, fpp(PAT_S) + 3, "epdm", "D-CORTE-FINO")
M.rect(PAT_S + 42, fpp(PAT_S) - 2, PAT_S + 160, fpp(PAT_S) + 3, "epdm", "D-CORTE-FINO")
M.rect(PAT_S - 90, fpp(PAT_S) + 12, PAT_S + 90, fpp(PAT_S) + 20, "acero", "D-CORTE-FINO")

# ============================================================ SÓTANO Y CIMENTACIÓN
ZT, ZB = (-4300 + DSOT), (-4900 + DSOT)                 # zapata corrida: cara superior / inferior
WX0, WX1 = 11100, 11400               # muro de sótano HA e=300
M.rect(WX0, ZT, WX1, -400, "ha", "D-ESTRUCTURA")
M.rect(10550, ZB, 11950, ZT, "ha", "D-ESTRUCTURA")
M.rect(10450, ZB - 100, 12050, ZB, "ha_limp", "D-CORTE-FINO")
M.rect(WX0 + 120, ZT - 2, WX0 + 180, ZT + 30, "epdm", "D-CORTE-FINO")       # junta hidroexpansiva
# armado (EHE / CE): zapata corrida con parrilla inferior Ø16 c/20 con patillas (rec. 50 sobre limpieza),
# esperas del muro Ø16 c/20 con pie sobre la parrilla y solape 700, muro con dos mallas (verticales Ø16 / Ø12 c/20,
# horizontales Ø10 c/20 por fuera), anclaje en patilla en la losa de PB; solera con mallazo ME 15x15 Ø6
RC = 50
M.memb([(10550 + RC, ZB + 250), (10550 + RC, ZB + RC), (11950 - RC, ZB + RC), (11950 - RC, ZB + 250)], 6, "D-ARMADO")
for xd in range(10650, 11900, 200):
    M.circle(xd, ZB + RC + 15, 7, "armadura", "D-ARMADO")
xi_, xe_ = WX0 + 50, WX1 - 50
M.memb([(xi_, ZT + 700), (xi_, ZB + RC + 30), (xi_ - 320, ZB + RC + 30)], 6, "D-ARMADO")       # esperas
M.memb([(xe_, ZT + 700), (xe_, ZB + RC + 30), (xe_ + 320, ZB + RC + 30)], 6, "D-ARMADO")
M.memb([(xi_ + 14, ZT + 40), (xi_ + 14, -160), (xi_ - 300, -160)], 6, "D-ARMADO")            # verticales del muro
M.memb([(xe_ - 14, ZT + 40), (xe_ - 14, -160), (xe_ - 330, -160)], 6, "D-ARMADO")
for yd in range(ZT + 150, -450, 200):
    M.circle(WX0 + 30, yd, 6, "armadura", "D-ARMADO")
    M.circle(WX1 - 30, yd, 6, "armadura", "D-ARMADO")
M.memb([(XG0 + 50, (-4050 + DSOT)), (WX0 - 40, (-4050 + DSOT))], 6, "D-ARMADO")                                       # mallazo solera
# solera del sótano: encachado 150 + lámina PE + solera HA-25 150 fratasada
M.rect(XG0, (-4300 + DSOT), WX0, (-4150 + DSOT), "grava", "D-CORTE-FINO")
M.memb([(XG0, (-4150 + DSOT)), (WX0 - 10, (-4150 + DSOT))], 1.5)
M.rect(XG0, (-4150 + DSOT), WX0 - 10, (-4000 + DSOT), "ha_limp", "D-CORTE-FINO")
M.rect(WX0 - 10, (-4150 + DSOT), WX0, (-4000 + DSOT), "impacto", "D-CORTE-FINO")           # junta perimetral
# terreno natural bajo la cimentación
_terr = Polygon([(XG0, (-4300 + DSOT)), (10550, (-4300 + DSOT)), (10550, ZB), (10450, ZB), (10450, ZB - 100), (13900, ZB - 100),
                 (13900, (-5600 + DSOT)), (XG0, (-5600 + DSOT))])
if PROY:   # zapata del muro del patio inglés (790–1590) bajo el arranque de la solera
    _terr = _terr.difference(box(790, -5200, 1590, -4600)).difference(box(690, -5300, 1690, -5200))
M.shape(_terr.buffer(0), "terreno", "D-CORTE-FINO")
if PROY:   # junta perimetral de la solera contra el muro del patio inglés
    M.rect(XG0, (-4150 + DSOT), XG0 + 10, (-4000 + DSOT), "impacto", "D-CORTE-FINO")
# trasdós del muro (Danosa MUR1): IMPRIDAN 100 + ESTERDAN 30 P ELAST + DANODREN H15 PLUS
M.memb([(11950, ZT + 4), (WX1 + 4, ZT + 4), (WX1 + 4, 150)], 4)
M.nodular_v(WX1 + 8, ZT + 10, -80, h=8, p=22, out=1)
M.line([(WX1 + 18, ZT + 10), (WX1 + 18, -80)], "D-GEOTEXTIL")
# dren: TUBODAN 160 en lecho de grava filtrante envuelta en DANOFELT PY 200
M.ring(12280, (-4790 + DSOT), 80, 74, "pvc", "D-CORTE-FINO")
GRF = [(12050, ZB - 100), (12500, ZB - 100), (12600, (-4450 + DSOT)), (11950, (-4450 + DSOT)), (11950, ZB), (12050, ZB)]   # lecho trapecial junto a la zapata
M.poly(GRF, "grava_f", "D-CORTE-FINO")
M.line(GRF + [GRF[0]], "D-GEOTEXTIL")
# relleno compactado del trasdós y terreno exterior
M.poly([(WX1 + 25, ZT), (11950, ZT), (11950, (-4450 + DSOT)), (12600, (-4450 + DSOT)), (12500, ZB - 100), (13900, ZB - 100),
        (13900, -330), (WX1 + 75, -330), (WX1 + 75, -620), (WX1 + 25, -620)], "relleno", "D-CORTE-FINO")
# acera exterior: zahorra 200 + arena 30 + adoquín de hormigón 80 (cota -0,02)
M.rect(WX1 + 75, -330, 13900, -130, "grava_f", "D-CORTE-FINO")
M.rect(WX1 + 25, -130, 13900, -100, "mortero", "D-CORTE-FINO")
for xa in range(int(WX1 + 25), 13900, 200):
    M.rect(xa, -100, min(xa + 198, 13900), -20, "baldosa", "D-CORTE-FINO")
# aislamiento perimetral XPS 50 en el arranque (cara exterior del muro, 600)
M.rect(WX1 + 25, -620, WX1 + 75, -130, "xps", "D-CORTE-FINO")
# remate de la impermeabilización sobre rasante (+0,15) con zócalo de chapa
M.rect(XC1 + 2, -100, XC1 + 5, 160, "alu", "D-CORTE-FINO")
M.rect(XC1 + 5, 140, XC1 + 17, 160, "sellado", "D-CORTE-FINO")
# pilar del sótano y aparcamiento: solo líneas de proyección del muro opuesto omitidas

# ============================================================ PARTICIONES INTERIORES (P5–P7 y PB, DWG)
for n in (0, NP - 2, NP - 1, NP):
    L = SAT(n)
    for xa in (6820, 8250):
        top = (L + H_PB - 400) if n == 0 else (L + 3000 - 400)
        # tabique Pladur 100 (70-35) MW [15 + 70 + 15]
        M.rect(xa, L - 90, xa + 15, top, "pyl", "D-CORTE-FINO")
        M.rect(xa + 15, L - 90, xa + 85, top, "lana", "D-CORTE-FINO")
        M.rect(xa + 85, L - 90, xa + 100, top, "pyl", "D-CORTE-FINO")

# ============================================================ PASOS DE LOS SUMIDEROS (manguetón; la red de bajantes no se representa)
M.cut(SUM_R - 58, ROOF - 400, SUM_R + 58, fpr(SUM_R), lines=False)
M.cut(SUM_T - 48, L7 - 300, SUM_T + 48, fp(SUM_T), lines=False)
M.cut(PAT_S - 45, -630, PAT_S + 45, fpp(PAT_S), lines=False)
