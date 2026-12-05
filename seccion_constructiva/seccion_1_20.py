# -*- coding: utf-8 -*-
"""
SECCIÓN CONSTRUCTIVA E 1:20 — Viviendas Zaidín (Campus de la Salud), Granada
Construcción 3 · ETSAG · Jordi Miquel García

Genera:  seccion_constructiva_1_20.dxf  (AutoCAD, modelo en mm 1:1, capas por material)
         seccion_constructiva_1_20.pdf  (A1 vertical, impresión exacta a 1:20)

La sección es vertical, perpendicular a la fachada, por el hueco de la corredera
de un balcón. Se dibuja completa (cimentación → cubierta) con tres tramos y
líneas de interrupción: las plantas tipo 2ª a 5ª son iguales a la 1ª.
Coordenadas: x = 0 cara interior del trasdosado; x<0 interior, x>0 exterior.
             y = cota real en mm (±0 = suelo terminado de planta baja).
"""
import math
import os
import ezdxf
from ezdxf.enums import TextEntityAlignment

ESC = 20                    # escala de impresión
TXT = 1.8 * ESC             # altura de texto (mm papel x escala)

# ------------------------------------------------------------------ tramos
# (y_real_min, y_real_max): se dibujan desplazados para comprimir la altura
GAP = 12 * ESC
_RAW = [(-5150, 700), (3450, 7550), (18450, 23620)]
SEG = []
_cur = _RAW[0][0]
for a, b in _RAW:
    SEG.append((a, b, _cur - a))
    _cur += (b - a) + GAP

doc = ezdxf.new("R2018", setup=True)
doc.header["$MEASUREMENT"] = 1
doc.header["$INSUNITS"] = 4
msp = doc.modelspace()

LAYERS = {   # nombre: (color ACI, grosor 1/100 mm, tipo de línea)
    "A-CORTE":      (7, 50, "Continuous"),
    "A-CORTE-FINO": (7, 30, "Continuous"),
    "A-PROYECCION": (8, 18, "Continuous"),
    "A-OCULTO":     (8, 13, "DASHED"),
    "A-TRAMA":      (8, 9, "Continuous"),
    "A-IMPERM":     (5, 70, "Continuous"),
    "A-EJES":       (1, 13, "DASHDOT"),
    "A-COTAS":      (3, 13, "Continuous"),
    "A-TEXTO":      (7, 18, "Continuous"),
    "A-LLAMADAS":   (7, 13, "Continuous"),
    "A-MARCO":      (7, 50, "Continuous"),
    "A-INTERRUP":   (7, 18, "Continuous"),
}
for n, (c, lw, lt) in LAYERS.items():
    doc.layers.add(n, color=c, lineweight=lw, linetype=lt)

# material: (patrón, escala, ángulo) | "SOLID" | None
MAT = {
    "hormigon":  ("AR-CONC", 0.9, 0),
    "hormigon_l": ("AR-CONC", 0.6, 0),
    "terreno":   ("EARTH", 3.0, 45),
    "grava":     ("GRAVEL", 2.0, 0),
    "ladrillo":  ("ANSI31", 15, 0),
    "mortero":   ("AR-SAND", 0.6, 0),
    "ligero":    ("AR-SAND", 1.4, 0),
    "lana":      None,                 # símbolo de bucles dibujado aparte
    "xps":       ("ANSI37", 8, 0),
    "pur":       ("NET", 6, 0),
    "pyl":       ("SOLID", 252),
    "gres":      ("ANSI32", 6, 135),
    "madera":    ("ANSI31", 6, 90),
    "acero":     ("SOLID", 250),
    "inox":      ("SOLID", 251),
    "alu":       ("SOLID", 9),
    "neopreno":  ("SOLID", 8),
    "vidrio":    None,
    "aire":      None,
}


def _clip_y(y0, y1):
    """intersecciones de [y0,y1] con cada tramo → (ya, yb, dy)"""
    out = []
    for a, b, d in SEG:
        ya, yb = max(y0, a), min(y1, b)
        if yb > ya:
            out.append((ya, yb, d))
    return out


def _seg_of(y):
    for a, b, d in SEG:
        if a - 1 <= y <= b + 1:
            return d
    return None


def _hatch(pts, mat):
    spec = MAT.get(mat)
    if spec is None:
        return
    h = msp.add_hatch(dxfattribs={"layer": "A-TRAMA"})
    if spec[0] == "SOLID":
        h.set_solid_fill(color=spec[1])
        h.dxf.color = spec[1]
    else:
        h.set_pattern_fill(spec[0], scale=spec[1] * ESC / 10, angle=spec[2])
    h.paths.add_polyline_path(pts, is_closed=True)


def _lana(x0, y0, x1, y1):
    w, hgt = x1 - x0, y1 - y0
    vert = hgt >= w
    t, L = (w, hgt) if vert else (hgt, w)
    p = t * 0.6
    pts = []
    for i in range(100000):
        s = i / 24 * 2 * math.pi
        a = (p / (2 * math.pi)) * s - 0.27 * p * math.sin(s)
        b = 0.5 * t + 0.44 * t * math.cos(s)
        if a > L:
            break
        if a < 0:
            continue
        pts.append((x0 + b, y0 + a) if vert else (x0 + a, y0 + b))
    if len(pts) > 1:
        msp.add_lwpolyline(pts, dxfattribs={"layer": "A-TRAMA"})


def R(x0, y0, x1, y1, mat, lay="A-CORTE"):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    for ya, yb, d in _clip_y(y0, y1):
        pts = [(x0, ya + d), (x1, ya + d), (x1, yb + d), (x0, yb + d)]
        _hatch(pts, mat)
        if mat == "lana":
            _lana(x0, ya + d, x1, yb + d)
        if mat == "vidrio":
            pass
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": lay})


def P(pts, mat, lay="A-CORTE"):
    cy = sum(p[1] for p in pts) / len(pts)
    d = _seg_of(cy)
    if d is None:
        return
    q = [(x, y + d) for x, y in pts]
    _hatch(q, mat)
    msp.add_lwpolyline(q, close=True, dxfattribs={"layer": lay})


def Lin(pts, lay="A-PROYECCION"):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        lo, hi = sorted((ya, yb))
        if hi - lo < 1e-6:
            d = _seg_of(ya)
            if d is not None:
                msp.add_line((xa, ya + d), (xb, yb + d), dxfattribs={"layer": lay})
            continue
        for a, b, d in _clip_y(lo, hi):
            t0 = (a - ya) / (yb - ya); t1 = (b - ya) / (yb - ya)
            p0 = (xa + (xb - xa) * t0, a); p1 = (xa + (xb - xa) * t1, b)
            msp.add_line((p0[0], p0[1] + d), (p1[0], p1[1] + d), dxfattribs={"layer": lay})


def Memb(pts):
    """lámina impermeabilizante (polilínea gruesa)"""
    d = _seg_of(pts[0][1])
    msp.add_lwpolyline([(x, y + d) for x, y in pts],
                       dxfattribs={"layer": "A-IMPERM", "const_width": 3})


def Circ(c, r, mat="aire", lay="A-CORTE-FINO"):
    d = _seg_of(c[1])
    if d is None:
        return
    msp.add_circle((c[0], c[1] + d), r, dxfattribs={"layer": lay})
    if MAT.get(mat) and MAT[mat][0] == "SOLID":
        h = msp.add_hatch(dxfattribs={"layer": "A-TRAMA"})
        h.set_solid_fill(color=MAT[mat][1])
        h.paths.add_edge_path().add_arc((c[0], c[1] + d), r, 0, 360)


def T(x, y, s, h=TXT, lay="A-TEXTO", align=TextEntityAlignment.LEFT, rot=0, real=True):
    if real:
        d = _seg_of(y)
        y = y + (d or 0)
    msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": lay, "style": "Standard"}
                 ).set_placement((x, y), align=align)


# ====================================================================== CAPAS
X_PYL1, X_CAM1, X_LAD1, X_ENF1 = 15, 63, 178, 188
X_AIS1, X_CV1, X_REV1 = 288, 328, 332
X_BAL0, X_BAL1 = 345, 1845
XA0, XA1, XB0, XB1 = 1940, 1980, 1995, 2035
XI = -2300                   # límite interior dibujado
XE = 2650                    # límite exterior dibujado

# ============================================================ COMPONENTES

def suelo_interior(L, x_end, pb=False):
    """forjado + suelo flotante. L = cota suelo terminado."""
    R(XI, L - 375, X_ENF1, L - 75, "hormigon")                   # losa alveolar 250+50
    for xx in range(XI + 150, 0, 400):                          # alveolos
        Circ((xx, L - 250), 70)
    Lin([(XI, L - 125), (X_ENF1 - 300, L - 125)], "A-OCULTO")   # capa compresión
    if pb:   # sobre aparcamiento: aislamiento térmico bajo suelo flotante
        R(XI, L - 75, x_end, L - 55, "xps", "A-CORTE-FINO")
    else:
        R(XI, L - 75, x_end, L - 55, "neopreno", "A-CORTE-FINO")  # anti-impacto 20
    R(XI, L - 55, x_end, L - 15, "mortero", "A-CORTE-FINO")
    R(XI, L - 15, x_end, L, "madera" if not pb else "gres", "A-CORTE-FINO")
    # banda perimetral de desolidarización
    R(x_end - 5, L - 75, x_end, L, "neopreno", "A-CORTE-FINO")


def techo_pladur(Ls, x_end):
    """falso techo continuo Pladur bajo forjado de cota Ls (suelo superior)."""
    ys = Ls - 375
    yb = ys - 90                     # cara inferior placa: plenum 90
    R(XI, yb, x_end, yb + 13, "pyl", "A-CORTE-FINO")           # placa 12,5 N
    R(XI, yb + 13, x_end, yb + 58, "aire", "A-CORTE-FINO")     # T-45 (en sección)
    for xx in range(XI + 200, x_end - 100, 800):               # cuelgues M6 c/800
        Lin([(xx, yb + 58), (xx, ys)], "A-CORTE-FINO")
        R(xx - 15, yb + 45, xx + 15, yb + 58, "acero", "A-CORTE-FINO")
    R(x_end - 30, yb + 13, x_end, yb + 60, "acero", "A-CORTE-FINO")  # canal C48 perim.


def trasdosado(L0, L1):
    """trasdosado autoportante Pladur entre suelo L0 y techo L1"""
    R(0, L0, X_PYL1, L1, "pyl", "A-CORTE-FINO")
    R(X_PYL1, L0, X_PYL1 + 40, L1, "lana", "A-CORTE-FINO")
    R(X_PYL1, L0, X_CAM1 - 15, L0 + 6, "acero", "A-CORTE-FINO")
    R(X_PYL1, L1 - 6, X_CAM1 - 15, L1, "acero", "A-CORTE-FINO")


def conector(L):
    for yy in (L - 215, L - 325):
        Lin([(-60, yy), (X_ENF1, yy)], "A-CORTE-FINO")
    R(X_ENF1, L - 345, X_AIS1, L - 195, "xps", "A-CORTE-FINO")
    R(X_AIS1, L - 355, X_AIS1 + 15, L - 185, "acero", "A-CORTE-FINO")
    R(X_AIS1 + 15, L - 320, X_BAL0, L - 220, "acero", "A-CORTE-FINO")
    R(X_BAL0, L - 445, X_BAL0 + 12, L - 200, "acero", "A-CORTE-FINO")


def upn(xw, L, sg):
    top, bot = L - 285, L - 445
    R(xw, bot, xw + sg * 7.5, top, "acero", "A-CORTE-FINO")
    R(xw, top - 10.5, xw + sg * 65, top, "acero", "A-CORTE-FINO")
    R(xw, bot, xw + sg * 65, bot + 10.5, "acero", "A-CORTE-FINO")


def plot(xp, yb, yt):
    """plot regulable: base trapezoidal + vástago + cabeza en T (estilo de clase)"""
    hb = min(40, (yt - yb) * 0.4)
    P([(xp - 45, yb), (xp + 45, yb), (xp + 22, yb + hb), (xp - 22, yb + hb)], "aire", "A-CORTE-FINO")
    R(xp - 12, yb + hb, xp + 12, yt - 8, "aire", "A-CORTE-FINO")
    P([(xp - 12, yt - 8), (xp + 12, yt - 8), (xp + 22, yt - 4), (xp - 22, yt - 4)], "aire", "A-CORTE-FINO")
    R(xp - 40, yt - 4, xp + 40, yt, "aire", "A-CORTE-FINO")
    Lin([(xp, yt), (xp, yt + 25)], "A-CORTE-FINO")


def ym(L, x):
    return L - 110 - 0.015 * (x - X_BAL0)


def balcon(L, visera=False):
    upn(X_BAL0 + 12, L, +1)
    upn(X_BAL1, L, -1)
    R(X_BAL0 + 12, L - 285, X_BAL1, L - 165, "hormigon_l")       # losa mixta 120
    Lin([(X_BAL0 + 12, L - 280), (X_BAL1, L - 280)], "A-CORTE-FINO")
    R(X_BAL1, L - 285, X_BAL1 + 3, L - 105, "acero", "A-CORTE-FINO")
    xc0, xc1 = 1700, 1780
    P([(X_BAL0 + 12, L - 165), (xc0, L - 165), (xc0, ym(L, xc0)), (X_BAL0 + 12, ym(L, X_BAL0))],
      "ligero", "A-CORTE-FINO")
    P([(xc1, L - 165), (X_BAL1, L - 165), (X_BAL1, L - 110), (xc1, L - 110)], "ligero", "A-CORTE-FINO")
    P([(xc0, L - 35), (xc0, L - 150), (xc1, L - 150), (xc1, L - 35), (xc1 - 3, L - 35),
       (xc1 - 3, L - 147), (xc0 + 3, L - 147), (xc0 + 3, L - 35)], "inox", "A-CORTE-FINO")
    pts = [(X_BAL1 + 3, L - 105), (xc1, L - 108), (xc1, L - 147), (xc0, L - 147),
           (xc0, ym(L, xc0)), (X_BAL0 + 12, ym(L, X_BAL0)),
           (X_BAL0, L - 110), (X_BAL0 - 2, L - 135), (X_REV1 + 3, L - 135), (X_REV1 + 1, L - 110),
           (320, L - 110), (320, L - 20), (306, L - 20)]
    Memb(pts)
    Circ((X_BAL0 - 6, L - 146), 5, "neopreno")
    if not visera:
        for x0, x1 in ((372, 973), (977, 1578), (1582, 1696)):
            R(x0, L - 50, x1, L - 30, "gres", "A-CORTE-FINO")
        for xp in (375, 975, 1580, 1690):
            yb = ym(L, xp)
            plot(xp, yb, L - 50)
        for k in range(3):
            R(323 + k * 15, L - 50, 330 + k * 15, L - 30, "inox", "A-CORTE-FINO")
    # remate de borde con goterón
    P([(1765, L - 108), (1872, L - 102), (1872, L - 310), (1862, L - 320), (1860, L - 318),
       (1869, L - 309), (1869, L - 99), (1765, L - 104)], "alu", "A-CORTE-FINO")
    R(X_BAL0 + 20, L - 470, 1775, L - 462, "alu", "A-CORTE-FINO")       # falso techo ext.
    conector(L)
    # ménsula portacarriles (guía inf. arriba / carril sup. abajo)
    R(1790, L - 455, 2050, L - 445, "acero", "A-CORTE-FINO")
    for xa in (XA0, XB0):
        c = xa + 20
        P([(c - 13, L - 445), (c + 13, L - 445), (c + 13, L - 400), (c + 10, L - 400),
           (c + 10, L - 442), (c - 10, L - 442), (c - 10, L - 400), (c - 13, L - 400)],
          "inox", "A-CORTE-FINO")
        P([(c - 22, L - 455), (c + 22, L - 455), (c + 22, L - 510), (c + 6, L - 510),
           (c + 6, L - 505), (c + 18, L - 505), (c + 18, L - 459), (c - 18, L - 459),
           (c - 18, L - 505), (c - 6, L - 505), (c - 6, L - 510), (c - 22, L - 510)],
          "alu", "A-CORTE-FINO")
        Circ((c - 8, L - 495), 7); Circ((c + 8, L - 495), 7)


def panel(L):
    """panel corredero de chapa perforada entre balcón L y el superior"""
    y0, y1 = L - 380, L + 2470
    R(XA0, y0, XA1, y0 + 20, "alu", "A-CORTE-FINO")
    R(XA0, y1 - 20, XA1, y1, "alu", "A-CORTE-FINO")
    R(XA0, L + 1030, XA1, L + 1050, "alu", "A-CORTE-FINO")
    R(XA1 - 2, y0, XA1, y1, "alu", "A-CORTE-FINO")
    Lin([(XA0, y0), (XA0, y1)], "A-PROYECCION")
    Lin([(XB0, y0), (XB0, y1)], "A-PROYECCION"); Lin([(XB1, y0), (XB1, y1)], "A-PROYECCION")
    Lin([(XA0 + 20, y0 - 50), (XA0 + 20, y0 + 20)], "A-CORTE-FINO")     # pivote


def barandilla(L, yt=None):
    yb = L - 430
    yt = yt or L + 1070
    R(1878, yb, 1890, yt - 30, "aire", "A-PROYECCION")
    R(1856, yt - 30, 1906, yt, "acero", "A-CORTE-FINO")
    for yy in (L - 410, L - 330):
        R(X_BAL1 + 3, yy - 8, 1878, yy + 8, "acero", "A-CORTE-FINO")


def frente_forjado(L):
    R(206, L - 375, X_AIS1, L - 118, "lana", "A-CORTE-FINO")
    R(X_ENF1, L - 375, 206, L - 160, "lana", "A-CORTE-FINO")
    R(318, L - 590, X_CV1, L - 125, "alu", "A-CORTE-FINO")
    R(X_AIS1, L - 190, 318, L - 130, "alu", "A-CORTE-FINO")
    R(X_CV1, L - 590, X_REV1, L - 365, "alu", "A-CORTE-FINO")
    R(X_CV1, L - 175, X_REV1, L - 125, "alu", "A-CORTE-FINO")
    R(X_AIS1, L - 125, X_REV1 + 2, L - 118, "alu", "A-CORTE-FINO")


def umbral(L):
    R(X_ENF1, L - 160, X_ENF1 + 6, L - 75, "neopreno", "A-CORTE-FINO")
    P([(194, L - 160), (202, L - 160), (202, L - 83), (320, L - 83), (320, L - 75), (194, L - 75)],
      "acero", "A-CORTE-FINO")
    R(202, L - 75, 320, L - 15, "pur", "A-CORTE-FINO")
    R(X_ENF1, L - 75, 202, L, "mortero", "A-CORTE-FINO")
    P([(200, L - 15), (310, L - 15), (310, L + 5), (300, L + 15), (210, L + 15), (200, L + 45)],
      "alu", "A-CORTE-FINO")


def carpinteria(L, h=2400):
    R(212, L + 15, 252, L + 95, "alu", "A-CORTE-FINO")
    R(212, L + h - 135, 252, L + h - 55, "alu", "A-CORTE-FINO")
    for a, b in ((219, 227), (243, 249)):
        R(a, L + 70, b, L + h - 110, "vidrio", "A-CORTE-FINO")
    for xx in (258, 298):
        Lin([(xx, L + 15), (xx, L + h - 55)], "A-PROYECCION")
    P([(200, L + h - 55), (210, L + h - 55), (210, L + h - 15), (300, L + h - 15),
       (300, L + h - 55), (310, L + h - 55), (310, L + h), (200, L + h)], "alu", "A-CORTE-FINO")


def dintel(Ls):
    yd, ys = Ls - 600, Ls - 375
    P([(192, yd), (200, yd), (200, ys - 8), (288, ys - 8), (288, ys), (192, ys)], "acero", "A-CORTE-FINO")
    R(200, yd, 300, yd + 60, "pur", "A-CORTE-FINO")
    R(200, yd + 60, 288, ys - 8, "lana", "A-CORTE-FINO")
    R(177, yd, 192, ys - 90, "pyl", "A-CORTE-FINO")                     # tabica Pladur
    P([(300, yd + 62), (300, yd + 58), (336, yd + 2), (342, yd - 10), (339, yd - 11),
       (333, yd + 2), (304, yd + 62)], "alu", "A-CORTE-FINO")
    R(290, yd + 10, X_CV1, yd + 14, "alu", "A-CORTE-FINO")


def planta_tipo(L, techo=True):
    """planta de viviendas con suelo en L (forjado, balcón, corredera, panel)."""
    suelo_interior(L, X_ENF1)
    frente_forjado(L)
    umbral(L)
    carpinteria(L)
    dintel(L + 3000)
    balcon(L)
    panel(L)
    barandilla(L)
    if techo:
        techo_pladur(L + 3000, 177)


# ================================================================ SÓTANO + PB

def sotano_y_pb():
    # terreno exterior y relleno drenante
    Ls = -4000
    R(X_ENF1 + 20, -4950, XE, -620, "terreno", "A-PROYECCION")
    R(X_ENF1 + 20, -4600, X_ENF1 + 420, -620, "grava", "A-CORTE-FINO")
    Circ((X_ENF1 + 200, -4500), 80)                                   # tubo drenante Ø160
    # zapata corrida + hormigón de limpieza
    R(-700, -4950, 900, -4350, "hormigon")
    R(-800, -5050, 1000, -4950, "hormigon_l", "A-CORTE-FINO")
    Lin([(-650, -4900), (850, -4900)], "A-CORTE-FINO")                 # armado inferior
    # muro de sótano HA 300
    R(-112, -4350, X_ENF1, -375, "hormigon")
    Lin([(-70, -4800), (-70, -420)], "A-CORTE-FINO"); Lin([(150, -4800), (150, -420)], "A-CORTE-FINO")
    # impermeabilización + lámina drenante nodular
    Memb([(X_ENF1 + 3, -4400), (X_ENF1 + 3, -600)])
    R(X_ENF1 + 6, -4400, X_ENF1 + 20, -600, "aire", "A-CORTE-FINO")
    Lin([(X_ENF1 + 6, -4400), (X_ENF1 + 20, -4380)], "A-CORTE-FINO")
    # solera del aparcamiento
    R(XI, Ls - 150, -112, Ls, "hormigon")
    R(XI, Ls - 152, -112, Ls - 150, "neopreno", "A-CORTE-FINO")       # film PE
    R(XI, Ls - 350, -112, Ls - 152, "grava", "A-CORTE-FINO")
    R(XI, -4950, -700, Ls - 350, "terreno", "A-PROYECCION")
    # forjado de planta baja sobre muro (cota ±0)
    suelo_interior(0, X_ENF1, pb=True)
    # aislamiento del frente de forjado PB y zócalo
    R(X_ENF1, -600, X_AIS1, -118, "lana", "A-CORTE-FINO")
    R(X_ENF1 + 20, -620, X_AIS1, -600, "xps", "A-CORTE-FINO")
    R(X_CV1, -300, X_REV1, -125, "alu", "A-CORTE-FINO")
    P([(X_REV1 + 2, -620), (X_REV1 + 2, -300), (X_REV1 - 4, -295), (X_REV1 - 4, -620)], "alu", "A-CORTE-FINO")
    R(X_AIS1, -125, X_REV1 + 2, -118, "alu", "A-CORTE-FINO")
    # pavimento exterior (urbanización) + subbase
    R(X_REV1 + 4, -620, XE, -350, "grava", "A-CORTE-FINO")
    R(X_REV1 + 4, -350, XE, -200, "hormigon_l", "A-CORTE-FINO")
    R(X_REV1 + 4, -200, XE, -170, "mortero", "A-CORTE-FINO")
    for x0 in range(X_REV1 + 6, XE - 400, 400):
        R(x0, -170, x0 + 397, -100, "gres", "A-CORTE-FINO")              # losa granito 70
    Memb([(X_REV1 + 4, -200), (X_REV1 + 4, -60)])
    # carpintería de planta baja (comunitario) sobre umbral enrasado
    R(202, -75, 320, -15, "pur", "A-CORTE-FINO")
    P([(194, -160), (202, -160), (202, -83), (320, -83), (320, -75), (194, -75)], "acero", "A-CORTE-FINO")
    P([(200, -15), (310, -15), (310, 5), (300, 15), (210, 15), (200, 45)], "alu", "A-CORTE-FINO")
    R(212, 15, 252, 95, "alu", "A-CORTE-FINO")
    for a, b in ((219, 227), (243, 249)):
        R(a, 70, b, 700, "vidrio", "A-CORTE-FINO")
    Memb([(X_REV1 + 4, -60), (320, -60), (320, -20), (306, -20)])
    # pilar de la estructura ligera de balcones: placa de anclaje + dado
    R(1745, -100, 1845, 700, "aire", "A-PROYECCION")
    R(1705, -125, 1885, -100, "acero", "A-CORTE-FINO")
    R(1595, -1000, 1995, -125, "hormigon")                                # dado/zapata aislada
    for xx in (1720, 1870):
        Lin([(xx, -100), (xx, -650)], "A-CORTE-FINO")
    # techo del aparcamiento: aislamiento proyectado bajo forjado
    R(XI, -455, -112, -375, "lana", "A-CORTE-FINO")


def cubierta():
    """cubierta invertida transitable (terraza comunitaria) a +22,00."""
    L = 22000
    sl_top, sl_bot = L - 75, L - 375
    R(XI, sl_bot, X_ENF1, sl_top, "hormigon")
    for xx in range(XI + 150, 0, 400):
        Circ((xx, L - 250), 70)
    # formación de pendientes (hormigón celular) 1,5 % hacia sumidero interior
    def yp(x):
        return sl_top + 50 + 0.015 * (x - XI)
    P([(XI, sl_top), (X_CAM1, sl_top), (X_CAM1, yp(X_CAM1)), (XI, yp(XI))], "ligero", "A-CORTE-FINO")
    P([(XI, yp(XI)), (X_CAM1, yp(X_CAM1)), (X_CAM1, yp(X_CAM1) + 20), (XI, yp(XI) + 20)],
      "mortero", "A-CORTE-FINO")
    y_imp_i, y_imp_e = yp(XI) + 20, yp(X_CAM1) + 20
    # lámina + geotextiles + XPS 120 + plots + baldosa
    Memb([(XI, y_imp_i + 2), (X_CAM1 - 5, y_imp_e + 2), (X_CAM1 - 5, L + 700)])
    R(XI, y_imp_i + 6, X_CAM1 - 140, y_imp_i + 126, "xps", "A-CORTE-FINO")
    yt = 22400                     # pavimento terminado terraza
    for x0 in range(XI + 5, X_CAM1 - 200, 600):
        x1 = min(x0 + 596, X_CAM1 - 160)
        R(x0, yt - 30, x1, yt, "gres", "A-CORTE-FINO")
        xp = x0 + 5
        plot(xp, y_imp_i + 126, yt - 30)
    # peto: fábrica LP 115 + aislamiento + fachada ventilada continua
    yr = 22650                     # coronación peto
    R(X_CAM1, sl_top, X_LAD1, yr, "ladrillo")
    R(X_LAD1, sl_bot, X_ENF1, yr, "mortero", "A-CORTE-FINO")
    R(X_CAM1 - 40, y_imp_e + 140, X_CAM1 - 5, yr, "xps", "A-CORTE-FINO")       # XPS 40 cara int.
    R(X_ENF1, sl_bot, X_AIS1, yr, "lana", "A-CORTE-FINO")
    R(318, L - 590, X_CV1, yr - 20, "alu", "A-CORTE-FINO")
    R(X_CV1, L - 590, X_REV1, yr - 20, "alu", "A-CORTE-FINO")
    # protección del remate de la lámina y albardilla
    P([(X_CAM1 - 45, y_imp_e + 140), (X_CAM1 - 42, y_imp_e + 140), (X_CAM1 - 42, L + 720),
       (X_CAM1 - 45, L + 720)], "alu", "A-CORTE-FINO")
    P([(X_CAM1 - 70, yr - 60), (X_CAM1 - 60, yr - 60), (X_CAM1 - 60, yr + 8), (X_REV1 + 10, yr + 30),
       (X_REV1 + 10, yr - 40), (X_REV1 + 20, yr - 55), (X_REV1 + 22, yr - 52), (X_REV1 + 14, yr - 38),
       (X_REV1 + 14, yr + 36), (X_CAM1 - 70, yr + 12)], "alu", "A-CORTE-FINO")
    R(X_CAM1 - 60, yr, X_REV1 + 10, yr + 8, "neopreno", "A-CORTE-FINO")
    # barandilla de vidrio sobre el peto (h 1100 sobre pavimento)
    R(X_LAD1 - 40, yr + 30, X_LAD1 + 40, yr + 110, "acero", "A-CORTE-FINO")
    R(X_LAD1 - 8, yr + 110, X_LAD1 + 8, yt + 1100, "vidrio", "A-CORTE-FINO")
    R(X_LAD1 - 25, yt + 1070, X_LAD1 + 25, yt + 1100, "acero", "A-CORTE-FINO")
    # visera: estructura de balcón superior (soporta el carril de la planta 6ª)
    balcon(L, visera=True)
    frente_forjado(L)
    dintel(L)
    techo_pladur(L, 177)


# ============================================================ COMPOSICIÓN
sotano_y_pb()
techo_pladur(4000, 177)
dintel(4000)
# P1 con suelo en +4,00 y forjado de P2 en +7,00 (planta tipo)
planta_tipo(4000)
suelo_interior(7000, X_ENF1); frente_forjado(7000); umbral(7000); balcon(7000)
carpinteria(7000)
# P6 (última) en +19,00
suelo_interior(19000, X_ENF1); frente_forjado(19000); umbral(19000); balcon(19000)
carpinteria(19000); panel(19000); barandilla(19000); panel(16000)
carpinteria(16000)
cubierta()
# planta baja: banda alta de la carpintería (fijo) bajo dintel P1
R(200, 3330, 310, 3400, "alu", "A-CORTE-FINO")
for a, b in ((219, 227), (243, 249)):
    R(a, 3200, b, 3360, "vidrio", "A-CORTE-FINO")
panel(4000 - 3000)          # nada (P.B. sin paneles): tramo fuera, se ignora

# líneas de interrupción
for (a, b, d), (a2, b2, d2) in zip(SEG, SEG[1:]):
    for yy in (b + d + 40, a2 + d2 - 40):
        pts = [(XI - 150, yy), (300, yy), (340, yy + 90), (400, yy - 90), (440, yy), (XE + 150, yy)]
        msp.add_lwpolyline(pts, dxfattribs={"layer": "A-INTERRUP"})
    T(XI, (b + d + a2 + d2) / 2 - TXT / 2,
      "INTERRUPCIÓN · PLANTAS 2ª A 5ª IGUALES A LA PLANTA TIPO (h = 3,00 m)" if a2 > 10000 else
      "INTERRUPCIÓN · PLANTA BAJA h = 4,00 m",
      h=TXT * 0.9, real=False)

# niveles
def nivel(x, y, s):
    d = _seg_of(y)
    yy = y + d
    msp.add_lwpolyline([(x, yy), (x - 45, yy + 70), (x + 45, yy + 70)], close=True,
                       dxfattribs={"layer": "A-COTAS"})
    msp.add_line((x - 45, yy + 70), (x - 900, yy + 70), dxfattribs={"layer": "A-COTAS"})
    T(x - 880, yy + 90, s, h=TXT * 0.9, real=False)


for y, s in ((-4000, "−4,00 APARCAMIENTO"), (0, "±0,00 PLANTA BAJA"), (4000, "+4,00 PLANTA 1ª"),
             (7000, "+7,00 PLANTA 2ª"), (19000, "+19,00 PLANTA 6ª"), (22000, "+22,00 FORJADO CUBIERTA"),
             (22400, "+22,40 TERRAZA"), (21535, "+2,535 techo (h libre)")):
    if y == 21535:
        continue
    nivel(XI + 950, y, s)


# cotas (dimensiones lineales en el DXF)
def dim_h(x0, x1, y, off):
    d = _seg_of(y)
    msp.add_linear_dim(base=(x0, y + d + off), p1=(x0, y + d), p2=(x1, y + d),
                       dimstyle="EZDXF", override={"dimtxt": TXT * 0.8, "dimasz": 1.6 * ESC,
                                                   "dimexe": 1.0 * ESC, "dimexo": 1.0 * ESC,
                                                   "dimtsz": 1.0 * ESC, "dimdec": 0, "dimlfac": 1,
                                                   "dimclrd": 3, "dimclre": 3, "dimtad": 1},
                       dxfattribs={"layer": "A-COTAS"}).render()


def dim_v(y0, y1, x, off):
    d0, d1 = _seg_of(y0), _seg_of(y1)
    msp.add_linear_dim(base=(x + off, y0 + d0), p1=(x, y0 + d0), p2=(x, y1 + d1), angle=90,
                       dimstyle="EZDXF", override={"dimtxt": TXT * 0.8, "dimtsz": 1.0 * ESC,
                                                   "dimexe": 1.0 * ESC, "dimexo": 1.0 * ESC,
                                                   "dimdec": 0, "dimtad": 1, "dimlfac": 1},
                       dxfattribs={"layer": "A-COTAS"}).render()


xs = [0, 15, 63, 178, 188, 288, 328, 332]
for a, b in zip(xs, xs[1:]):
    dim_h(a, b, 6500, 500 if (b - a) > 30 else 650)
dim_h(332, 1845, 5900, 250)
dim_h(1845, 2035, 5900, 250)
for a, b in ((4000, 6400), (6400, 6625), (6625, 6925), (6925, 7000)):
    dim_v(a, b, XI + 100, 250)
dim_v(-4000, -4350, -700, -250)
dim_v(-4350, -4950, -700, -250)
dim_v(-375, -75, XI + 100, 250)
dim_v(21925, 22400, -1400, 300)
dim_v(22400, 23500, X_LAD1, 600)

# ================================================================= LLAMADAS
LEY = [
    ("FACHADA (cerramiento opaco y frente de forjado)", None),
    (1, "Trasdosado autoportante PLADUR® T 63/600: placa PLADUR® N 15 mm sobre montantes M48 c/600 y canales C48 a suelo/techo con banda estanca; lana mineral 40 mm entre montantes. En baños, placa PLADUR® WA (hidrófuga)."),
    (2, "Fábrica de ladrillo perforado 115 mm (hoja de soporte, no portante), apoyada en forjado; junta superior elástica 20 mm y angular antivuelco."),
    (3, "Enfoscado de mortero hidrófugo 10 mm (capa de estanqueidad al aire)."),
    (4, "Aislamiento térmico continuo de lana mineral hidrofugada 100 mm, λ = 0,035 W/mK, clase A1, fijación mecánica; pasa por delante del canto de forjado."),
    (5, "Cámara de aire ventilada 40 mm; subestructura de aluminio (ménsulas con separador térmico + perfiles verticales)."),
    (6, "Revestimiento de paneles composite de aluminio 4 mm, núcleo mineral A2-s1,d0, junta abierta 10 mm."),
    ("ESTRUCTURA", None),
    (7, "Forjado de placa alveolar pretensada 250 + capa de compresión 50 mm (sistema prefabricado s/memoria), zuncho de borde in situ."),
    (8, "Muro de sótano de hormigón armado 300 mm; zapata corrida 1600x600 sobre hormigón de limpieza 100 mm."),
    (9, "Impermeabilización del trasdós (lámina bituminosa) + lámina drenante nodular + relleno de grava + tubo drenante Ø160."),
    (10, "Solera de aparcamiento HA 150 mm sobre film PE y encachado de grava 200 mm."),
    ("SUELOS Y TECHOS INTERIORES", None),
    (11, "Suelo flotante: tarima/ gres 15 + mortero 40 + lámina anti-impacto 20 + banda perimetral. En planta baja (sobre aparcamiento): XPS 20 + lana mineral proyectada 80 bajo forjado."),
    (12, "Techo continuo PLADUR® T-45: perfiles T-45 c/400 suspendidos c/800 con horquilla + varilla M6, canal perimetral C48/47, placa PLADUR® N 12,5 (WA en zonas húmedas). Plenum 90 mm para instalaciones; altura libre 2,535 m."),
    (13, "Tabica de dintel PLADUR® N 15 sobre perfil, cierra el plenum frente a la carpintería."),
    ("HUECO", None),
    (14, "Carpintería corredera de aluminio con RPT, 2 hojas/2 carriles, marco 110 mm; vidrio 4+4/16 Ar/6 bajo emisivo. Colocada en el plano del aislamiento."),
    (15, "Premarco aislante: bloque de PUR de alta densidad 60 mm sobre angular de acero galvanizado L80.8 con separador térmico (umbral y dintel)."),
    (16, "Remate de dintel de aluminio plegado con goterón y rejilla de entrada de aire a la cámara."),
    (17, "Sellados: cinta hermética interior + espuma PU; cinta EPDM y silicona neutra exterior."),
    ("BALCÓN Y SEGUNDA PIEL", None),
    (18, "Balcón de estructura ligera independiente: vigas UPN 160 perimetrales + losa mixta de chapa colaborante 120 mm; pilares tubo 100.100.5 en la separación entre balcones."),
    (19, "Conector de rotura de puente térmico acero-hormigón (tipo Isokorb SK) c/≤ 900 mm + tubo de transición 100.100."),
    (20, "Junta edificio-balcón 13 mm: fuelle EPDM + cordón de respaldo."),
    (21, "Pendientes de mortero aligerado 1,5 %; lámina EPDM 1,5 mm; gres 600x600x20 sobre plots; rejilla frente al umbral."),
    (22, "Canaleta lineal inox con rejilla → bajante Ø50 junto al pilar."),
    (23, "Remate de borde de aluminio plegado con goterón; falso techo exterior de bandeja de aluminio."),
    (24, "Ménsula 10 mm c/600 bajo viga de borde: encima guía inferior inox (antivuelco), debajo carril superior con carros de rodamientos (2 carriles)."),
    (25, "Panel corredero: bastidor tubo aluminio 40.20 + chapa de aluminio perforada 2 mm (Ø8, 40 %)."),
    (26, "Barandilla independiente: pletinas acero 60.12 c/1000 ancladas al alma de la viga, barrotes verticales, pasamanos 50.30, h = 1100 mm."),
    ("CUBIERTA Y BASE", None),
    (27, "Cubierta invertida transitable: hormigón celular de pendientes (mín. 50 mm, 1,5 %), mortero de regularización 20, geotextil, lámina impermeabilizante (2 capas LBM), geotextil, XPS 120 mm, plots + baldosa 600x600x30."),
    (28, "Peto: fábrica LP 115 con aislamiento continuo exterior y XPS 40 en cara interior; remonte de lámina ≥ 200 mm sobre pavimento protegido con chapa; albardilla de aluminio con goterón; barandilla de vidrio laminado 8+8 h 1100."),
    (29, "Visera superior: misma estructura del balcón, terminada con lámina autoprotegida; soporta el carril de los paneles de la planta 6ª."),
    (30, "Pilar de la estructura de balcones sobre placa de anclaje y dado de hormigón (zapata aislada)."),
    (31, "Pavimento exterior: losa de granito 70 mm sobre mortero, solera HA 150 y subbase de zahorra; zócalo de aluminio."),
]

CALL = [  # (nº, x, y_real) punto de la llamada
    (1, 7, 5200), (2, 120, 22300), (3, 183, 5600), (4, 240, 3500), (5, 323, 3460), (6, 330, 3600),
    (7, -800, 3780), (8, 0, -2500), (9, X_ENF1 + 10, -3000), (10, -1500, -4080),
    (11, -1200, 3960), (12, -1600, 6560), (13, 185, 6560), (14, 230, 5000), (15, 260, 3950),
    (16, 320, 6420), (17, 309, 3982), (18, 1000, 3770), (19, 240, 3720), (20, 338, 3866),
    (21, 1300, 3955), (22, 1740, 3900), (23, 1870, 3800), (24, 2010, 3550), (25, 1981, 5400),
    (26, 1884, 4700), (27, -1500, 22200), (28, X_LAD1 + 5, 22550), (29, 1000, 21780),
    (30, 1795, -500), (31, 1200, -150), (11, -1200, -40), (12, -1600, 21520),
    (14, 230, 300), (4, 240, -300),
]

XCOL = XE + 500          # columna de llamadas
items = sorted([(n, x, y, y + _seg_of(y)) for n, x, y in CALL], key=lambda c: -c[3])
pos = [c[3] for c in items]
gapc = 6.5 * ESC
for _ in range(400):
    moved = False
    for i in range(len(pos) - 1):
        if pos[i] - pos[i + 1] < gapc:
            dlt = (gapc - (pos[i] - pos[i + 1])) / 2 + 1
            pos[i] += dlt; pos[i + 1] -= dlt; moved = True
    if not moved:
        break
for (n, x, y, ty), yy in zip(items, pos):
    msp.add_lwpolyline([(x, ty), (XCOL - 400, yy), (XCOL - 2.6 * ESC, yy)],
                       dxfattribs={"layer": "A-LLAMADAS"})
    msp.add_circle((x, ty), 0.6 * ESC, dxfattribs={"layer": "A-LLAMADAS"})
    msp.add_circle((XCOL, yy), 2.6 * ESC, dxfattribs={"layer": "A-LLAMADAS"})
    T(XCOL, yy, str(n), h=TXT, align=TextEntityAlignment.MIDDLE_CENTER, real=False)

# ============================================================= MARCO A1 (vertical)
W, H = 594 * ESC, 841 * ESC
X0 = XI - 1800
Y0 = SEG[0][0] + SEG[0][2] - 500
msp.add_lwpolyline([(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H)], close=True,
                   dxfattribs={"layer": "A-MARCO"})
m = 10 * ESC
msp.add_lwpolyline([(X0 + m, Y0 + m), (X0 + W - m, Y0 + m), (X0 + W - m, Y0 + H - m),
                    (X0 + m, Y0 + H - m)], close=True, dxfattribs={"layer": "A-MARCO"})

# leyenda (texto multilínea) en la franja derecha
LX = XCOL + 6 * ESC
LW_ = X0 + W - m - LX - 4 * ESC
y = Y0 + H - m - 8 * ESC
T(LX, y, "LEYENDA CONSTRUCTIVA", h=TXT * 1.4, real=False)
y -= 7 * ESC
for k, s in LEY:
    if s is None:
        y -= 1.5 * ESC
        T(LX, y, k, h=TXT * 1.05, real=False)
        y -= 4.6 * ESC
        continue
    msp.add_circle((LX + 2 * ESC, y + 0.9 * ESC), 1.7 * ESC, dxfattribs={"layer": "A-LLAMADAS"})
    T(LX + 2 * ESC, y + 0.9 * ESC, str(k), h=TXT * 0.8, align=TextEntityAlignment.MIDDLE_CENTER, real=False)
    mt = msp.add_mtext(s, dxfattribs={"layer": "A-TEXTO", "char_height": TXT * 0.82,
                                      "width": LW_ - 5 * ESC})
    mt.set_location((LX + 5 * ESC, y + 2.2 * ESC))
    nlines = max(1, math.ceil(len(s) * TXT * 0.82 * 0.55 / (LW_ - 5 * ESC)))
    y -= (nlines * 3.0 + 1.6) * ESC

# notas y cajetín
NOTAS = [
    "DATOS DEL PROYECTO: altura entre plantas 3,00 m (PB 4,00 m), sótano a −4,00, cubierta-terraza a +22,00;",
    "estructura prefabricada de hormigón; fondo de balcón ≈ 1,50 m (medido a 1:200).",
    "PROPUESTO: espesores, materiales y sistemas indicados. U fachada ≈ 0,27 W/m²K ≤ 0,49 (C3); U cubierta ≈ 0,26 ≤ 0,40.",
    "PENDIENTE: canto real del forjado; cálculo de balcón, conectores y anclajes; DB SI 2 (fachada > 18 m);",
    "remonte HS1 en umbral con rejilla; nº de bajantes (HS5); modulación de paneles con el ancho real del balcón.",
    "Cotas en mm; niveles en m. Imprimir a escala 1:20 en formato A1.",
]
ny = Y0 + m + 44 * ESC
for i, s in enumerate(NOTAS):
    T(LX, ny - i * 3.3 * ESC, s, h=TXT * 0.75, real=False)
bx, by, bw, bh = LX, Y0 + m + 4 * ESC, X0 + W - m - LX - 2 * ESC, 20 * ESC
msp.add_lwpolyline([(bx, by), (bx + bw, by), (bx + bw, by + bh), (bx, by + bh)], close=True,
                   dxfattribs={"layer": "A-MARCO"})
T(bx + 3 * ESC, by + 14 * ESC, "SECCIÓN CONSTRUCTIVA POR FACHADA DE VIVIENDAS · E 1:20", h=TXT * 1.25, real=False)
T(bx + 3 * ESC, by + 8.5 * ESC, "Construcción 3 · ETSAG · Viviendas Zaidín – Campus de la Salud (Granada)", h=TXT * 0.9, real=False)
T(bx + 3 * ESC, by + 3.5 * ESC, "Jordi Miquel García · Grupo C · Curso 25/26 · Soluciones interiores con sistemas PLADUR®", h=TXT * 0.9, real=False)

OUT = os.path.dirname(os.path.abspath(__file__))
dxf_path = os.path.join(OUT, "seccion_constructiva_1_20.dxf")
doc.saveas(dxf_path)

# ================================================================== PDF 1:20
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, LineweightPolicy, ColorPolicy, BackgroundPolicy

fig = plt.figure(figsize=(594 / 25.4, 841 / 25.4))
ax = fig.add_axes([0, 0, 1, 1])
cfg = Configuration(lineweight_policy=LineweightPolicy.ABSOLUTE, lineweight_scaling=1.0,
                    color_policy=ColorPolicy.BLACK, background_policy=BackgroundPolicy.WHITE,
                    hatch_policy=ezdxf.addons.drawing.config.HatchPolicy.NORMAL)
Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=False)
ax.set_xlim(X0, X0 + W); ax.set_ylim(Y0, Y0 + H); ax.set_aspect("equal"); ax.axis("off")
fig.savefig(os.path.join(OUT, "seccion_constructiva_1_20.pdf"))
fig.savefig(os.path.join(OUT, "seccion_constructiva_1_20.png"), dpi=150)
print("ok", dxf_path)
