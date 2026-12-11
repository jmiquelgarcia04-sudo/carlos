# -*- coding: utf-8 -*-
"""
LÁMINAS A1 DE LA SECCIÓN CONSTRUCTIVA (DXF + PDF + PNG)

Las láminas se dibujan en espacio modelo a escala x20 (1 mm de papel = 20
unidades): al trazar a 1:20 cada marco es un A1 (841 x 594). Las vistas a 1:10
se amplían x2 dentro del mismo marco y el esquema general a 1:100 se reduce x0,2.

  L-02   Sección constructiva completa, tramos interrumpidos (A1 alargado)          E 1/20
  L-03   Protección frente al ruido DB-HR: plantas por tipo de recinto              E 1/300
  SC-01…SC-06  Láminas extra de detalle (secciones tipo y detalles E 1/10, 1/5)

Uso:  python3 sc_laminas.py  -> salida/ENTREGA_L-02_L-03.pdf, EXTRA_detalles_SC-01_SC-06.pdf, .dxf, png
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sc_lib import Out, View, Model, PAPER, leaders, nivel, cota_v, cota_h, flecha, MAT
import sc_modelo as SM
from sc_modelo import (NP, SAT, ROOF, PT, XP0, XP1, XW, XW_INT, XE, XC0, XC1, XB1, 
                       L7, t7, SUM_T, TER, fp, XJ0, SUBS_TOP, RT, SUM_R, fpr, PAT_S, fpp, ZT, ZB, WX0, WX1)

OUT = Out()
SW, SH = 841.0, 594.0
ROWS = [("D", -5005, -3880), ("C", -640, 4300), ("A", 15650, 19690)]
WL = 1189.0           # A1 alargado (594 x 1189) para la lámina constructiva
H_TXT = 1.6          # altura de rotulación de llamadas (mm papel)
GAP = 3.7            # separación mínima entre filas de llamadas
NSHEETS = 8
AUTOR = "JORDI MIQUEL GARCÍA · GRUPO C · CURSO 25/26"


def mm(v):
    return PAPER(v)


# ===================================================================== LÁMINA
class Sheet:
    def __init__(self, idx, code, title, subtitle, escala, W=SW, hoja=None, serie="SECCIÓN CONSTRUCTIVA"):
        self.idx, self.code, self.W, self.serie = idx, code, W, serie
        self.hoja = hoja or "EXTRA · HOJA %d / %d" % (idx - 1, NSHEETS - 2)
        self.ox, self.oy = mm(idx * 1300.0), 0.0
        OUT.tag = code
        self._frame(title, subtitle, escala)

    def P(self, x, y):
        return (self.ox + mm(x), self.oy + mm(y))

    def line(self, pts, layer="D-MARCO-FINO", close=False):
        return OUT.lw([self.P(*p) for p in pts], layer, close=close)

    def rect(self, x0, y0, x1, y1, layer="D-MARCO-FINO"):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, close=True)

    def text(self, x, y, s, h, align="LEFT", layer="D-TEXTO", rot=0, serif=None):
        X, Y = self.P(x, y)
        if serif is None:                     # títulos en romana; rótulos técnicos en palo seco
            serif = h >= 2.2
        return OUT.txt(X, Y, s, mm(h), layer, align=align, rot=rot, style="SERIF" if serif else "ARQ")

    def fill(self, x0, y0, x1, y1, rgb=(236, 236, 236)):
        h = OUT.msp.add_hatch(dxfattribs={"layer": "D-TRAMA-FONDO"})
        h.set_solid_fill(color=7, rgb=rgb)
        h.paths.add_polyline_path([self.P(x0, y0), self.P(x1, y0), self.P(x1, y1), self.P(x0, y1)], is_closed=True)
        OUT._reg(h)

    def parrafo(self, x, y, texto, h=2.2, ancho=150.0, ls=1.55):
        """texto corrido en romana, ajustado a un ancho en mm; devuelve la y final"""
        import textwrap
        n = max(20, int(ancho / (h * 0.60)))
        for par in texto.split("\n"):
            for l_ in textwrap.wrap(par, n):
                self.text(x, y, l_, h, serif=True)
                y -= h * ls
            y -= h * 0.8
        return y

    def view(self, c, x, y, k=1.0, **kw):
        v = View(*c, X=self.ox + mm(x), Y=self.oy + mm(y), k=k, **kw)
        v.render(OUT, SM.M)
        return v

    # --- marco y cabecera (estilo de las láminas de referencia: limpio, gris)
    def _frame(self, title, subtitle, escala):
        SW = self.W
        self.rect(0, 0, SW, SH, "D-MARCO-FINO")
        self.rect(8, 8, SW - 8, SH - 8, "D-MARCO")
        self.line([(8, SH - 40), (SW - 8, SH - 40)], "D-MARCO")
        self.text(18, SH - 24, title, 5.2)
        self.text(18, SH - 32.5, subtitle, 2.3)
        # bloque derecho
        xr = SW - 62
        self.text(xr, SH - 19, self.serie + "  " + escala, 3.4, "RIGHT")
        self.text(xr, SH - 25.5, "CONSTRUCCIÓN 3 · ETSAG · PROF. FERNANDO ACALE", 1.9, "RIGHT")
        self.text(xr, SH - 30.0, "VIVIENDA SOCIAL JUNTO AL PTS · AVDA. DE LA ILUSTRACIÓN, GRANADA · ZONA CLIMÁTICA C3", 1.9, "RIGHT")
        self.text(xr, SH - 34.5, AUTOR, 1.9, "RIGHT")
        self.line([(SW - 56, SH - 40), (SW - 56, SH - 8)], "D-MARCO")
        self.text(SW - 32, SH - 27, self.code, 7.5, "MIDDLE")
        self.text(SW - 32, SH - 35, self.hoja, 1.9, "MIDDLE")
        # pie
        self.line([(8, 24), (SW - 8, 24)], "D-MARCO-FINO")

    def nota(self, s):
        self.text(16, 14.5, s, 1.7)

    def scalebar(self, x, y, den, total_m, step_m):
        """barra gráfica: den = denominador de la escala del dibujo"""
        L = total_m * 1000.0 / den               # mm de papel
        n = int(round(total_m / step_m))
        seg = L / n
        for i in range(n):
            self.rect(x + i * seg, y, x + (i + 1) * seg, y + 1.6, "D-MARCO-FINO")
            if i % 2 == 0:
                h = OUT.msp.add_hatch(dxfattribs={"layer": "D-MARCO-FINO"})
                h.set_solid_fill(color=7, rgb=(30, 30, 30))
                X0, Y0 = self.P(x + i * seg, y); X1, Y1 = self.P(x + (i + 1) * seg, y + 1.6)
                h.paths.add_polyline_path([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], is_closed=True)
                OUT._reg(h)
        for i in range(n + 1):
            v = i * step_m
            s = ("%g" % v).replace(".", ",") + (" m" if i == n else "")
            self.text(x + i * seg, y + 3.0, s, 1.6, "CENTER")
        self.text(x - 4, y + 0.2, "E 1/%d" % den, 1.8, "RIGHT")

    def panel(self, x0, x1, ytop, num, titulo, lineas, escala):
        self.text(x0, ytop, num, 3.4)
        self.text(x1, ytop, escala, 2.0, "RIGHT")
        for i, s in enumerate(lineas):
            self.text(x0, ytop - 6.0 - i * 3.6, s, 1.8)
        y = ytop - 6.0 - (len(lineas) - 1) * 3.6 - 3.6
        self.text(x0 + 30, ytop, titulo, 2.4)
        self.line([(x0, y), (x1, y)], "D-MARCO-FINO")
        return y

    def label(self, view, items, side, xcol, ymin=30, ymax=None, h=H_TXT, gap=GAP, step=None):
        # escalonar las llamadas que apuntan a la misma vertical (capas apiladas):
        # la capa superior se aleja de la columna de textos para que no se crucen
        step = (90.0 / view.k) if step is None else step
        groups = {}
        for i, it in enumerate(items):
            groups.setdefault(round(it[0] / 60.0), []).append(i)
        items = [list(it) for it in items]
        for g in groups.values():
            if len(g) < 2:
                continue
            g.sort(key=lambda i: items[i][1])
            for j, i in enumerate(g):
                items[i][0] += (j - (len(g) - 1) / 2.0) * step * (1 if side == "L" else -1)
        items = [tuple(it) for it in items]
        leaders(OUT, view, items, side, self.ox + mm(xcol), h=mm(h), gap=mm(gap),
                ymin=self.oy + mm(ymin), ymax=self.oy + mm(ymax) if ymax else None)

    def nivel(self, view, x, y, s, side="L", L=20):
        X, Y = view.T(x, y)
        nivel(OUT, X, Y, s, side, L=mm(L) * view.k ** 0)

    def cota(self, view, x, y0, y1, s, side="L"):
        X, Y0 = view.T(x, y0); _, Y1 = view.T(x, y1)
        cota_v(OUT, X, Y0, Y1, s, side)

    def flecha(self, view, x, y, ang, s, L=12):
        X, Y = view.T(x, y)
        flecha(OUT, X, Y, ang, L=mm(L), txt=s)

    def tag(self, view, x, y, s, h=2.2, align="MIDDLE"):
        X, Y = view.T(x, y)
        OUT.txt(X, Y, s, mm(h), "D-TEXTO", align=align)


def ofs(n):
    return SAT(n)


# =========================================================== SC-00 · SECCIÓN COMPLETA
def sc00():
    S = Sheet(0, "L-02", "SECCIÓN CONSTRUCTIVA A-A' · E 1/20",
              "DE LA CIMENTACIÓN A LA CUBIERTA AJARDINADA · FACHADA OESTE (GALERÍA / TERRAZA) Y FACHADA ESTE (BALCONES / PIEL MÓVIL) · "
              "TRAMOS REPETIDOS INTERRUMPIDOS",
              "E 1/20 · A1 ALARGADO", W=WL, hoja="LÁMINA 2 / 3")
    S.text(18, SH - 50, "SECCIÓN A-A'  ·  E 1/20  ·  TRAMOS INTERRUMPIDOS EN ALTURA Y EN LA CRUJÍA INTERIOR (ZIG-ZAG)", 2.0)
    XW0, XE0, GAPX = 192.0, None, 8.0
    cw, ce = (1650, 6300), (9600, 13950)
    XE0 = XW0 + (cw[1] - cw[0]) / 20.0 + GAPX
    rows = ROWS
    y = 30.0
    V = {}
    for key, y0, y1 in rows:
        x0w = 3300 if key == "D" else cw[0]
        V[key + "W"] = S.view((x0w, y0, cw[1], y1), XW0 + (x0w - cw[0]) / 20.0, y)
        V[key + "E"] = S.view((ce[0], y0, ce[1], y1), XE0, y)
        V[key] = (y, y + (y1 - y0) / 20.0)
        y += (y1 - y0) / 20.0 + 4.0
    L6, L7_ = SAT(NP - 1), SAT(NP)
    sill7, head7 = L7_ + 1000, L7_ + 2300
    # ------------------------------------------------ FILA A · cubierta + planta 5ª (izquierda: oeste)
    ya0, ya1 = V["A"]
    S.label(V["AW"], [
        (4300, PT + 15, "ALBARDILLA DE ALUMINIO PLEGADO CON GOTERÓN SOBRE XPS"),
        (4400, 19298, "REBOSADERO PVC Ø75, PTE. 3 %, VUELO 6 cm (DB-HS 1)"),
        (4300, ROOF + 120, "HOJA PRINCIPAL LADRILLO PERFORADO 11,5 cm PASANTE HASTA CORONACIÓN"),
        (4330, ROOF - 250, "LLAVES DE ATADO INOX DE LA HOJA PRINCIPAL A LA LOSA"),
        (4300, L7_ + 2200, "PAÑO CIEGO · HOJA PRINCIPAL LADRILLO PERFORADO 11,5 (C1)"),
        (4362, L7_ + 2000, "ENFOSCADO HIDRÓFUGO 15 mm (CARA INTERIOR DE LA LP)"),
        (4375, L7_ + 1800, "CÁMARA DE AIRE 1 cm SIN VENTILAR (SP)"),
        (4420, L7_ + 1600, "LANA MINERAL HIDROFUGADA 80 NO HIDRÓFILA (B2)"),
        (4495, L7_ + 1400, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (4232, L7_ + 700, "MONOCAPA e=15 mm (R1 · DB-HS 1)"),
        (4236, SUBS_TOP + 236, "REMONTE LÁMINA ANTIRRAÍCES 20 cm + PERFIL + SELLADO"),
        (3800, L7_ + 200, "JARDINERA: SUSTRATO DANOGREEN 25-33 cm + DANODREN JARDÍN"),
        (XP0 - 15, TER + 1078, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, TER + 600, "BARANDILLA DE ACERO ANCLADA AL CANTO (SIN PRETIL)"),
        (XP0 - 4, TER - 60, "PERFIL DE BORDE EN Z CON GOTERÓN"),
        (3000, TER - 10, "BALDOSA 60x60x2 SOBRE PLOTS REGULABLES"),
        (SUM_T - 60, fp(SUM_T) + 17, "SUMIDERO SIFÓNICO CON CAZOLETA EPDM (TERRAZA)"),
        (2900, fp(2900) + 4, "BICAPA ANTIRRAÍCES + GEOTEXTIL DANOFELT PY 200"),
        (3100, t7 + 12, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (3000, L7_ - 200, "VOLADIZO HA e=20 cm CON SCHÖCK ISOKORB T TIPO K X80"),
    ], "L", 20, ymin=ya0 + 2, ymax=ya1 + 1)
    S.label(V["AE"], [
        (13200, PT + 15, "ALBARDILLA DE ALUMINIO SOBRE XPS"),
        (13291, ROOF + 120, "PETO HA e=15 + XPS 40 + CHAPA DE ALUMINIO"),
        (9900, fpr(9900) + 215, "DANOGREEN SEDUM + SUSTRATO DANOGREEN TERRA 60"),
        (9900, fpr(9900) + 126, "DANODREN R-20 ENTRE GEOTEXTILES"),
        (9900, fpr(9900) + 62, "XPS DANOPREN TR e=100 mm (CUBIERTA INVERTIDA)"),
        (9900, fpr(9900) + 4, "BICAPA GLASDAN 40 P + ESTERDAN PLUS 50/GP VERDE JARDÍN"),
        (9900, (RT + fpr(9900)) / 2, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (13085, fpr(13085) + 15, "CHAFLÁN 45º 5 cm + JUNTA PERIMETRAL EPS 12 mm"),
        (9900, ROOF - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (9900, L7_ + 2508, "FALSO TECHO PLADUR T-45 + LANA MINERAL 40"),
        (11340, RT - 100, "ISOKORB T TIPO K EN EL VUELO DE CUBIERTA"),
        (13335, L7_ + 1700, "PIEL MÓVIL: CELOSÍA CORREDERA DE LAMAS DE CEDRO"),
        (11371, L7_ + 1300, "CORREDERA ELEVABLE CORTIZO 4600 HI · 4+4 ACÚSTICO/16 Ar/6 BE"),
        (13240, L7_ + 1008, "PASAMANOS DE MADERA A +1,10 m"),
        (12950, L7_ - 20, "CANAL DE BORDE INOX CON REJILLA (PUNTO BAJO)"),
        (12300, L7_ - 230, "LOSA DE BALCÓN HA e=20 cm · PTE. 1,5 % HACIA EL BORDE"),
        (9900, L7_ - 50, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (9900, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
    ], "R", SW - 18, ymin=ya0 + 2, ymax=ya1 + 1)
    # ------------------------------------------------ FILA C · planta baja completa (techo de sótano → forjado de P1)
    yc0, yc1 = V["C"]
    S.label(V["CW"], [
        (XP0 - 15, 4250, "BARANDILLA DE ACERO ANCLADA AL CANTO"),
        (XP0 + 100, 3935, "CANAL INOX CON REJILLA EN EL BORDE (PTE. 1 % HACIA FUERA)"),
        (3000, 3780, "VOLADIZO DE GALERÍA P1 CON ISOKORB"),
        (4300, 3690, "JUNTA ELÁSTICA BAJO EL VOLADIZO"),
        (4300, 3300 + 150, "DINTEL CERÁMICO EN U + PREMARCO AISLADO"),
        (4300, 2600, "HOJA PRINCIPAL LP 11,5 + MONOCAPA"),
        (4330, 1800, "VENTANA ITESAL IT-71 · 4+4/20 Ar/6 BE"),
        (4220, 1000 - 45, "VIERTEAGUAS DE PIEDRA ARTIFICIAL 11º"),
        (4420, 600, "LANA MINERAL 80 + TRASDOSADO PLADUR 95 MW"),
        (4232, 60, "ZÓCALO DE MORTERO HIDRÓFUGO h=31 cm (> 30 cm)"),
        (4237, -80, "LÁMINA ANTICAPILARIDAD + REMONTE BICAPA ≥ 20 cm"),
        (2700, -30, "BALDOSA 60x60x2 SOBRE PLOTS (PATIO)"),
        (PAT_S - 60, fpp(PAT_S) + 16, "SUMIDERO DEL PATIO CON CAZOLETA EPDM"),
        (2700, fpp(2700) + 40, "XPS DANOPREN TR 60: PATIO EN CUBIERTA INVERTIDA"),
        (2700, fpp(2700) + 4, "BICAPA + GEOTEXTIL SOBRE PENDIENTES 1,5 %"),
        (2600, -400, "LOSA HA e=30 REBAJADA BAJO EL PATIO (SIN PUENTE TÉRMICO)"),
    ], "L", 20, ymin=yc0, ymax=yc1)
    S.label(V["CE"], [
        (13300, 4000 - 124, "GUÍA INFERIOR DE LA CELOSÍA (P1)"),
        (12300, 4000 - 230, "BALCÓN P1 CON ISOKORB T TIPO K"),
        (11203, 3460, "CIERRE DEL CAPIALZADO + TABICA PLADUR"),
        (10000, 3508, "FALSO TECHO PLADUR T-45 (ALTURA LIBRE 3,50 m)"),
        (11371, 1800, "CORREDERA CORTIZO 4600 HI (OFICINAS PB)"),
        (11419, 150, "REMATE DE LA LÁMINA +15 cm: ZÓCALO DE CHAPA"),
        (11330, -85, "PERFIL DE ARRANQUE AISLANTE BAJO EL CERCO"),
        (12600, -60, "ADOQUÍN + ARENA + ZAHORRA (ACERA -0,02)"),
        (10000, -30, "GRES 10 + AUTONIVELANTE 35 CON FIBRAS + LÁMINA PE"),
        (10000, -250, "LOSA HA e=30 cm"),
        (11450, -400, "XPS 50 PERIMETRAL EN EL ARRANQUE"),
        (10000, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE · REI 120)"),
        (11250, -500, "MURO DE SÓTANO HA-30 e=30 cm"),
    ], "R", SW - 18, ymin=yc0, ymax=yc1)
    # ------------------------------------------------ FILA D · solera y cimentación
    yd0, yd1 = V["D"]
    S.label(V["DW"], [
        (4500, -4020, "SOLERA HA-25 15 cm + MALLAZO ME 15x15 Ø6 · FRATASADO MECÁNICO CON CUARZO"),
        (4500, -4150, "LÁMINA DE POLIETILENO (SEPARADORA, BAJO LA SOLERA)"),
        (4500, -4225, "ENCACHADO DE GRAVA 15 cm (CAPA DRENANTE D1 · DB-HS 1 SUELOS)"),
        (4500, -4700, "TERRENO NATURAL"),
    ], "L", 20, ymin=yd0, ymax=yd1)
    S.label(V["DE"], [
        (11412, -3950, "IMPRIDAN 100 + ESTERDAN 30 P + DANODREN H15 PLUS (MUR1)"),
        (11220, -4040, "MURO HA-30 e=30: DOS MALLAS Ø16/Ø12 c/20 + HORIZ. Ø10 c/20"),
        (11250, -4290, "JUNTA HIDROEXPANSIVA EN LA JUNTA DE HORMIGONADO"),
        (11150, -4450, "ESPERAS Ø16 c/20 CON PIE SOBRE LA PARRILLA · SOLAPE 70 cm"),
        (10800, -4600, "ZAPATA CORRIDA HA-30 140 x 60 cm · VUELO 55 < 2 CANTOS (RÍGIDA)"),
        (12400, -4550, "GRAVA FILTRANTE ENVUELTA EN DANOFELT PY 200"),
        (12280, -4790, "TUBO DRENANTE TUBODAN DN160 (BAJO LA SOLERA)"),
        (11100, -4850, "PARRILLA INFERIOR Ø16 c/20 CON PATILLAS · REC. 5 cm"),
        (10800, -4950, "HORMIGÓN DE LIMPIEZA HL-150 e=10 cm"),
    ], "R", SW - 18, ymin=yd0, ymax=yd1)
    # niveles (en la crujía interior)
    for key, yy, s in (("AW", ROOF, "+19,00 CUBIERTA"), ("AW", L7_, "+16,00 P5"), ("CW", 4000, "+4,00 P1"),
                       ("CW", 0, "±0,00 PB"), ("DW", -4000, "-4,00 SÓTANO")):
        S.nivel(V[key], 6250, yy, s, "L", 16)
    S.tag(V["AW"], 5500, L7_ + 1400, "VIVIENDA P5")
    S.tag(V["AE"], 10400, L7_ + 1400, "VIVIENDA P5")
    S.tag(V["AW"], 2950, L7_ + 1900, "TERRAZA COMUNITARIA")
    S.tag(V["AE"], 12350, L7_ + 1900, "BALCÓN")
    S.tag(V["CW"], 3000, 700, "PATIO")
    S.tag(V["CW"], 5500, 700, "OFICINAS PB")
    S.tag(V["CE"], 12800, 700, "ACERA")
    S.tag(V["DW"], 5500, -3850, "SÓTANO · GARAJE")
    S.flecha(V["AW"], 3450, TER + 70, 180, "PTE. 1,5 %", L=12)
    S.flecha(V["AE"], 11800, PT - 300, 180, "PTE. 1,5 % → SUMIDERO", L=20)
    S.flecha(V["AE"], 11800, L7_ + 60, 0, "PTE. 1,5 %", L=10)
    S.nota("COTAS EN METROS. TRAMOS INTERRUMPIDOS: PLANTAS 1ª A 4ª (IGUALES A LA 5ª), ALTURA LIBRE DEL SÓTANO Y CRUJÍA INTERIOR. SUMIDEROS DIBUJADOS HASTA EL MANGUETÓN (RED NO REPRESENTADA). "
           "FORMATO A1 ALARGADO 594 x 1189. DETALLES AMPLIADOS EN LAS LÁMINAS EXTRA SC-01…SC-06.")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    panel_constructivo(S)
    detalles_l02(S)
    return S


def detalles_l02(S):
    """detalles pequeños en el hueco libre de L-02 (bajo la justificación y bajo el esquema 1/200)"""
    L6 = SAT(NP - 1)
    sill, head = L6 + 1000, L6 + 2300
    xin0 = SM.XSL0 + 150
    H, G = 1.3, 2.7
    xl, xr = 1004.0, 1180.0                        # columna 2
    S.line([(xl, 296), (xr, 296)], "D-MARCO-FINO")
    S.text(xl, 289.5, "DETALLES DE FACHADA Y CUBIERTA (PUNTOS SINGULARES DB-HS 1)", 2.4)

    def cab(x0, x1, y, t, esc):
        S.text(x0, y, t, 1.9)
        S.text(x1, y, esc, 1.6, "RIGHT")

    # ---- A · alféizar 1/5
    cab(xl, xr, 282, "A · ALFÉIZAR DE VENTANA (FACHADA OESTE)", "E 1/5")
    V = S.view((4140, sill - 110, 4440, sill + 130), 1062, 228, k=4.0)
    S.label(V, [
        (4330, sill + 115, "VIDRIO 4+4/20 Ar/6 BAJO EMISIVO"),
        (4300, sill + 85, "HOJA IT-71 RPT"),
        (4300, sill + 25, "CERCO IT-71 RPT"),
        (4277, sill - 27, "SELLADO SOBRE FONDO DE JUNTA"),
        (4200, sill - 46, "VIERTEAGUAS PIEDRA ART. 11º (≥ 10º)"),
        (4184, sill - 71, "GOTERÓN A 37 mm (≥ 20 mm)"),
        (4232, sill - 100, "MONOCAPA (R1)"),
    ], "L", xl, ymin=228, ymax=278, h=H, gap=G, step=0)
    S.label(V, [
        (4430, sill - 10, "ALFÉIZAR INTERIOR DE MADERA"),
        (4330, sill - 15, "PREMARCO ALU RELLENO DE XPS"),
        (4340, sill - 50, "XPS BAJO EL PREMARCO"),
        (4302, sill - 62, "LÁMINA BAJO Y TRAS EL VIERTEAGUAS"),
        (4300, sill - 100, "HOJA PRINCIPAL LP 11,5 (C1)"),
        (4420, sill - 95, "LANA MINERAL 80 (B2)"),
    ], "R", xr, ymin=228, ymax=278, h=H, gap=G, step=0)

    # ---- B · dintel y frente de forjado 1/10
    cab(xl, xr, 220, "B · DINTEL Y FRENTE DE FORJADO", "E 1/10")
    V = S.view((4140, head - 120, 4640, L6 + 3000 - 10), 1067, 136, k=2.0)
    S.label(V, [
        (4170, L6 + 2800, "VOLADIZO HA e=20 cm"),
        (4232, L6 + 2690, "JUNTA ELÁSTICA 2 cm BAJO EL VOLADIZO"),
        (4300, L6 + 2560, "HOJA PRINCIPAL LP 11,5 (C1)"),
        (4300, head + 150, "DINTEL CERÁMICO EN U ARMADO"),
        (4250, head + 22, "INTRADÓS CON MALLA Y GOTERÓN"),
        (4300, head - 40, "CERCO IT-71 RPT"),
    ], "L", xl, ymin=138, ymax=215, h=H, gap=G, step=0)
    S.label(V, [
        (4420, L6 + 2800, "ISOKORB T TIPO K X80"),
        (4600, L6 + 2750, "LOSA HA e=30 cm"),
        (4420, L6 + 2560, "LANA MINERAL 80 CONTINUA (B2)"),
        (4600, head + 208, "FALSO TECHO PLADUR T-45"),
        (4495, head + 110, "TRASDOSADO PLADUR 95 MW"),
        (4340, head + 15, "PREMARCO RELLENO DE XPS"),
    ], "R", xr, ymin=138, ymax=215, h=H, gap=G, step=0)

    # ---- C · peto de cubierta con rebosadero 1/10
    cab(xl, xr, 129, "C · PETO DE CUBIERTA Y REBOSADERO", "E 1/10")
    V = S.view((4140, 18870, 4900, 19720), 1054, 36, k=2.0)
    S.label(V, [
        (4260, PT + 60, "ALBARDILLA ALU 10,5º, GOTERONES ≥ 2 cm"),
        (4232, 19480, "MONOCAPA (R1)"),
        (4300, 19290, "REBOSADERO PVC Ø75 · VUELO 6 cm"),
        (4300, 19060, "HOJA PRINCIPAL LP PASANTE"),
        (4420, 18960, "LANA MINERAL 80"),
    ], "L", xl, ymin=38, ymax=124, h=H, gap=G, step=0)
    S.label(V, [
        (xin0 + 6, PT - 95, "PERFIL DE REMATE + SELLADO"),
        (xin0 + 33, 19560, "XPS 40 EN LA CARA INTERIOR DEL PETO"),
        (xin0 + 6, 19420, "REMONTE BICAPA ≥ 20 cm"),
        (xin0 - 70, 19150, "PETO HA e=15 cm"),
        (4820, 19150, "GRAVA 16/32 · ZONA ESTÉRIL"),
        (xin0 + 22, fpr(xin0 + 22) + 22, "CHAFLÁN 45º + JUNTA EPS 12"),
        (4700, fpr(4700) + 60, "XPS 100 · CUBIERTA INVERTIDA"),
    ], "R", xr, ymin=38, ymax=124, h=H, gap=G, step=0)

    # ---- D · borde de galería con canal y barandilla 1/10 (columna 1)
    xl1, xr1 = 848.0, 1000.0
    S.line([(xl1, 146), (xr1, 146)], "D-MARCO-FINO")
    cab(xl1, xr1, 140, "D · BORDE DE GALERÍA", "E 1/10")
    xe = XP0
    t0 = L6 - 100
    V = S.view((xe - 80, L6 - 330, xe + 300, L6 + 260), 905, 74, k=2.0)
    S.label(V, [
        (xe - 15, L6 + 200, "PLETINA 50x12 ANCLADA AL CANTO"),
        (xe - 9, t0 + 75, "TRAVESAÑO A 3 cm DEL SUELO"),
        (xe - 3, t0 - 30, "PERFIL DE BORDE ALU"),
        (xe - 1.5, t0 - 45, "LÁMINA POR EL CANTO"),
        (xe + 47, L6 - 292, "GOTERÓN"),
    ], "L", xl1, ymin=76, ymax=136, h=H, gap=G, step=0)
    S.label(V, [
        (xe + 120, t0 + 50, "CANAL INOX CON REJILLA"),
        (xe + 270, t0 + 45, "GRES + MORTERO PTE. 1 %"),
        (xe + 260, t0 + 4, "IMPERMEABILIZACIÓN ADHERIDA"),
        (xe + 60, L6 - 245, "ANCLAJE QUÍMICO M12"),
        (xe + 250, L6 - 200, "VOLADIZO HA e=20 cm"),
    ], "R", xr1, ymin=76, ymax=136, h=H, gap=G, step=0)
    # ---- comprobaciones
    y = 66
    S.text(xl1, y, "COMPROBACIÓN DE PUNTOS SINGULARES", 1.9)
    for l_ in ["DB-HS 1 · VIERTEAGUAS 11º ≥ 10º, GOTERÓN A 37 ≥ 20 mm, ENTREGA LATERAL 2 cm, LÁMINA BAJO EL VIERTEAGUAS",
               "DB-HS 1 · ALBARDILLAS 10,5º ≥ 10º, GOTERONES ≥ 2 cm · REBOSADERO EN PETO, VUELO 6 ≥ 5 cm",
               "DB-HS 1 · ZÓCALO 31 > 30 cm · BARRERA > 15 cm · REMONTES ≥ 20 cm CON PERFIL DE REMATE",
               "DB-HS 1 · FORJADOS: JUNTA 2 cm + GOTERÓN (SOL. a) · VOLADIZOS > 20 cm: LÁMINA, PROTECCIÓN ≥ 15 cm Y GOTERÓN",
               "DB-HS 1 · CUBIERTA: JUNTA PERIMETRAL EPS 12 mm, CHAFLÁN 45º, PENDIENTE 1,5 % (1–5 %)",
               "DB-HS 1 · JUNTAS DE DILATACIÓN DE LA HOJA PRINCIPAL ≤ 12 m, SELLANTE SOBRE CORDÓN, FUERA DE JAMBAS",
               "DB-HS 1 · PILARES EN FACHADA: EMPARCHADO SOBRE EPS, MALLA ± 25 cm Y Φ6 CADA 5 HILADAS",
               "DB-HS 3 · ADMISIÓN DE AIRE: AIREADOR ACÚSTICO EN EL CERCO SUPERIOR DE LAS VENTANAS",
               "DB-SUA 1 · BARANDILLA h 1,10 m, LUZ ≤ 10 cm, HUECO INFERIOR ≤ 5 cm, SIN ESCALABLES 30–50 cm",
               "DB-HE 1 · PUENTES TÉRMICOS: ISOKORB, XPS EN EL PETO OESTE, PATIO INVERTIDO,",
               "     PERFIL AISLANTE BAJO LA CORREDERA, XPS PERIMETRAL EN EL ARRANQUE"]:
        y -= 3.3
        S.text(xl1, y, l_, 1.3)


def panel_constructivo(S):
    """columna derecha de la lámina constructiva: transmitancias, leyenda, justificación"""
    x0, x1 = 848.0, 1003.0
    S.line([(838, 30), (838, SH - 46)], "D-MARCO-FINO")
    y = SH - 52
    S.text(x0, y, "TRANSMITANCIAS TÉRMICAS · CTE DB-HE 2019 (ZONA C3)", 2.8)
    S.text(x0, y - 4.5, "λ Y R SEGÚN CAT-EC Y FICHAS DE FABRICANTE · Rsi / Rse SEGÚN DA DB-HE/1", 1.5)
    y -= 12
    y, Uf = table(S, x0, y, "FACHADA OESTE · CAT-EC F 3.4 + ENFOSCADO HIDRÓFUGO", FACHADA, "0,49 W/m²K",
                  "CAT-EC F 3.4: U = 1/(0,57 + RAT) = 0,21 · RA = 60 dBA · m = 157 kg/m²")
    y, Uc = table(S, x0, y, "CUBIERTA AJARDINADA INVERTIDA (DANOSA EXT1)", CUBIERTA, "0,40 W/m²K")
    y, Us = table(S, x0, y, "SUELO DE PB SOBRE GARAJE (NO HABITABLE)", SUELO, "0,70 W/m²K")
    S.text(x0, y, "HUECOS", 2.4)
    y -= 3.0
    S.line([(x0, y), (x0 + 138, y)], "D-MARCO")
    for a, c in (("CORREDERA CORTIZO 4600 HI · 4+4 AC./16 Ar/6 BE (ESTE)", "Uw ≈ 1,1-1,3"),
                 ("OSCILOBATIENTE ITESAL IT-71 · 4+4/20 Ar/6 BE (OESTE)", "Uw ≈ 1,5")):
        S.text(x0 + 1.5, y - 3.3, a, 1.5); S.text(x0 + 136.5, y - 3.3, c, 1.5, "RIGHT")
        y -= 4.6
        S.line([(x0, y), (x0 + 138, y)], "D-MARCO-FINO")
    S.text(x0 + 1.5, y - 3.6, "LÍMITE UH ≤ 2,1 W/m²K · CUMPLE · PERMEABILIDAD AL AIRE CLASE 4", 1.6)
    y -= 6.0
    S.line([(x0, y), (x0 + 138, y)], "D-MARCO")
    y -= 7
    S.text(x0, y, "RESUMEN: UM = %s · UC = %s · US = %s W/m²K → CUMPLE" %
           (("%.2f" % Uf).replace(".", ","), ("%.2f" % Uc).replace(".", ","), ("%.2f" % Us).replace(".", ",")), 1.8)
    # ---- esquema de situación de los tramos dibujados (E 1/200)
    y -= 12
    S.text(x0, y, "SITUACIÓN DE LOS TRAMOS DIBUJADOS · E 1/200", 2.4)
    k = 0.1
    VS = View(1650, -5400, 13950, 20100, X=S.ox + mm(x0 + 30), Y=S.oy + mm(y - 8 - 25500 * k / 20.0), k=k, simple=True, breaks=False)
    VS.render(OUT, SM.M)
    cw, ce = (1650, 6300), (9600, 13950)
    for key, y0, y1 in ROWS:
        for (a, b) in ((3300 if key == "D" else cw[0], cw[1]), ce):
            p0 = VS.T(a, y0); p1 = VS.T(b, y1)
            OUT.lw([p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], "D-OCULTO", close=True, ltscale=0.2)
    for n in range(NP + 1):
        X, Y = VS.T(13950, SAT(n))
        OUT.txt(X + mm(2), Y - mm(0.6), ("+%d,%02d" % (SAT(n) // 1000, (SAT(n) % 1000) // 10)) if n else "±0,00", mm(1.4), "D-NIVELES")
    X, Y = VS.T(1650, 20100)
    OUT.txt(X - mm(2), Y - mm(3), "DISCONTINUA: TRAMOS", mm(1.4), "D-TEXTO", align="RIGHT")
    OUT.txt(X - mm(2), Y - mm(5.4), "DIBUJADOS A 1/20", mm(1.4), "D-TEXTO", align="RIGHT")
    # ---- columna 2: leyenda + justificación
    yy = SH - 52
    S.text(x1, yy, "LEYENDA DE MATERIALES", 2.8)
    yb = legend(S, x1, yy - 9)
    yy = yb - 7
    bloques = [
        ("FACHADA · DB-HS 1", [
            "GI MÍNIMO EXIGIDO 3 · ADOPTADO R1 + B2 + C1 → GI 4 · CUMPLE",
            "R1 MONOCAPA 15 · C1 LP 11,5 · B2 CÁMARA 1 cm + MW NO HIDRÓFILA",
            "ENFOSCADO HIDRÓFUGO EN LA CARA INTERIOR DE LA HOJA PRINCIPAL",
            "FRENTES DE FORJADO: ISOKORB X80 EN EL PLANO DEL AISLAMIENTO",
            "HUECOS: PREMARCO AISLADO, VIERTEAGUAS 11º (≥ 10º), GOTERÓN A 37 mm",
            "ARRANQUE: LÁMINA BAJO LA FÁBRICA + ZÓCALO HIDRÓFUGO 31 cm",
            "DB-SI: AISLANTE EN CÁMARA A1 (LANA MINERAL), ALTURA > 18 m"]),
        ("CUBIERTAS Y TERRAZAS · DB-HS 1 / HS 5", [
            "CUBIERTA INVERTIDA AJARDINADA DANOSA EXT1, PTE. 1,5 % A SUMIDERO",
            "REMONTES DE LA IMPERMEABILIZACIÓN ≥ 20 cm EN PETOS Y FACHADA",
            "TERRAZA: PAVIMENTO FLOTANTE SOBRE PLOTS, SUMIDERO EN PUNTO BAJO",
            "GALERÍAS Y BALCONES: PTE. HACIA EL BORDE → CANAL INOX CON REJILLA",
            "BORDES CON BARANDILLA ANCLADA AL CANTO (h = 1,10 m, DB-SUA 1)"]),
        ("ESTRUCTURA Y CIMENTACIÓN", [
            "LOSAS MACIZAS HA-30 e=30 cm · VOLADIZOS e=20 cm CON ISOKORB T TIPO K",
            "MURO DE SÓTANO HA-30 e=30 cm · DANOSA MUR1 + DREN TUBODAN 160",
            "ZAPATA CORRIDA HA-30 · SOLERA HA-25 15 cm SOBRE ENCACHADO"]),
        ("PROTECCIÓN FRENTE AL RUIDO · DB-HR (VER LÁMINA 3)", [
            "FACHADA CAT-EC F 3.4: m = 157 kg/m², RA = 60 dBA (HOJA LP + TRASDOSADO)",
            "HUECOS: ESTE 4600 HI VIDRIO ACÚSTICO Rw 43 dB · OESTE IT-71 4+4/20/6 RA,tr 30",
            "FORJADO: LOSA HA 30 cm (750 kg/m²) + IMPACTODAN 10 + MORTERO 75",
            "  → SUELO FLOTANTE DESOLIDARIZADO: BANDA PERIMETRAL EN EL ARRANQUE",
            "TRASDOSADO Y TECHO PLADUR CON MW: MEJORA ΔRA Y CORTA FLANCOS",
            "FACHADAS: D2m,nT,Atr ≥ 37 (Ld 70 SUPUESTO, AVDA. ILUSTRACIÓN) → ≈ 40 · CUMPLE"]),
        ("FUENTES", [
            "DANOSA EXT1 / MUR1 · PLADUR 95 (70-35) MW, T-45 · SCHÖCK ISOKORB T K",
            "CORTIZO 4600 HI / ITESAL IT-71 · RENSON LOGGIA · CTE DB-HE, HS 1, HS 5 · CAT-EC",
            "PLADUR 146 (48-35+e+48-35) 2MW, 100 (70-35) MW, TECHO T-45 · CTE DB-HR"]),
    ]
    for tit, ls in bloques:
        S.text(x1, yy, tit, 2.2)
        yy -= 4.6
        for l_ in ls:
            S.text(x1, yy, l_, 1.5)
            yy -= 3.4
        yy -= 3.0


# =========================================================== SC-01 · ESTE
def sc01():
    S = Sheet(2, "SC-01", "SECCIÓN CONSTRUCTIVA TIPO · FACHADA ESTE",
              "VIVIENDAS: FORJADO INFERIOR (P4) · FACHADA CON CORREDERA Y BALCÓN · FORJADO SUPERIOR (P5) · ENCUENTRO CON CUBIERTA AJARDINADA",
              "E 1/20")
    ytop = S.panel(18, SW - 18, SH - 52, "SECCIÓN 1",
                   "CRUJÍA ESTE · VIVIENDA / BALCÓN / PIEL MÓVIL DE LAMAS",
                   ["SECCIÓN A-A' (SECCION1.DWG) · PLANTAS 4ª Y 5ª + CUBIERTA +19,00 · LA PLANTA TIPO (1ª–3ª) SE RESUELVE IGUAL",
                    "LOSA MACIZA HA-30 e=30 cm · VOLADIZOS e=20 cm CON SCHÖCK ISOKORB T TIPO K · CORREDERA ELEVABLE CORTIZO 4600 HI · CELOSÍA CORREDERA TIPO RENSON LOGGIA"],
                   "E 1/20")
    c = (8400, 12450, 13760, 19950)
    V = S.view(c, 300, 128)
    L6, L7_ = SAT(NP - 1), SAT(NP)
    roof = lambda x, o: fpr(x) + o
    xr = 9800
    left = [
        (xr, roof(xr, 215), "DANOGREEN SEDUM: MANTA PRECULTIVADA DE SEDUM 20–40 mm"),
        (xr, roof(xr, 170), "SUSTRATO DANOGREEN TERRA e=60 mm (≈70 kg/m² SATURADO)"),
        (xr, roof(xr, 138), "GEOTEXTIL FILTRANTE DANOFELT PY 200"),
        (xr, roof(xr, 126), "LÁMINA DRENANTE Y RETENEDORA DANODREN R-20"),
        (xr, roof(xr, 115), "GEOTEXTIL SEPARADOR DANOFELT PY 200"),
        (xr, roof(xr, 62), "AISLAMIENTO XPS DANOPREN TR e=100 mm (λ=0,034 W/mK)"),
        (xr, roof(xr, 9), "GEOTEXTIL ANTIPUNZONANTE DANOFELT PY 200"),
        (xr, roof(xr, 4), "IMPERMEABILIZACIÓN BICAPA ADHERIDA: GLASDAN 40 P ELAST + ESTERDAN PLUS 50/GP ELAST\nVERDE JARDÍN (ANTIRRAÍCES) · SISTEMA DANOSA EXT1 (DIT 550R/21)"),
        (xr, (RT + fpr(xr)) / 2, "FORMACIÓN DE PENDIENTES 1,5 % CON HORMIGÓN ALIGERADO (e mín. 3 cm) + IMPRIMACIÓN CURIDAN"),
        (xr, ROOF - 250, "LOSA MACIZA DE CUBIERTA HA-30/B/20/IIa e=30 cm"),
        (xr, L7_ + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW: PLACA 15 + PERFILES T-45 c/50 cm\n+ LANA MINERAL 40 + HORQUILLA Y VARILLA ROSCADA M6 c/100 cm"),
        (11340, L7_ + 2630, "CAPIALZADO: LANA MINERAL + CHAPA DE ALUMINIO PLEGADA (EXT.) + PLACA PLADUR 15 (INT.)"),
        (11330, L7_ + 2520, "CERCO SUPERIOR CORTIZO 4600 HI + SELLADO PERIMETRAL (FONDO DE JUNTA + SILICONA NEUTRA)"),
        (11371, L7_ + 1500, "VIDRIO 4+4 LAMINAR / 16 ARGÓN / 6 BAJO EMISIVO"),
        (11371, L7_ + 60, "HOJA CORREDERA ELEVABLE 70 mm CON RPT DE POLIAMIDA 35 mm (Uw DESDE 0,9 · Rw 43 dB)"),
        (11330, L7_ - 36, "CERCO INFERIOR CORTIZO 4600 HI (160,6 mm) SOBRE PREMARCO Y RECRECIDO DE NIVELACIÓN"),
        (9500, L7_ - 5, "PAVIMENTO DE GRES PORCELÁNICO 10 mm SOBRE ADHESIVO C2"),
        (9500, L7_ - 50, "MORTERO DE RECRECIDO e=75 mm (SOLERA FLOTANTE)"),
        (9500, L7_ - 95, "LÁMINA ANTIIMPACTO IMPACTODAN 10 + BANDA PERIMETRAL DESOLIDARIZADORA"),
        (9500, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (11203, L6 + 2480, "CIERRE DEL CAPIALZADO CON PLACA PLADUR 15 SOBRE PERFILERÍA"),
    ]
    S.label(V, left, "L", 20, ymin=36, ymax=520)
    right = [
        (13200, PT + 15, "ALBARDILLA DE ALUMINIO PLEGADO e=2 mm CON PENDIENTE Y GOTERÓN, SOBRE XPS"),
        (13096, PT - 95, "REMATE: BANDA DE TERMINACIÓN + PERFIL METÁLICO DANOSA + SELLADO ELASTYDAN PU 40\n(REMONTE ≥ 20 cm SOBRE EL ACABADO)"),
        (13175, ROOF + 300, "PETO DE HORMIGÓN ARMADO e=15 cm"),
        (13291, ROOF + 120, "AISLAMIENTO EXTERIOR DEL PETO XPS e=40 mm + CHAPA DE ALUMINIO LACADO"),
        (12880, fpr(12880) + 215, "BANDA PERIMETRAL DE GRAVA 16/32 (ZONA ESTÉRIL ≥ 40 cm) + PERFIL SEPARADOR GALVANIZADO"),
        (12300, ROOF - 200, "VUELO DE LOSA HA e=20 cm (ALERO SOBRE EL BALCÓN DE PLANTA 5ª)"),
        (11340, RT - 100, "SCHÖCK ISOKORB T TIPO K X80 H200 REI120 EN EL VUELO DE CUBIERTA"),
        (13254, L7_ + 2740, "MÉNSULA DE ACERO GALVANIZADO ANCLADA AL CANTO DEL VUELO"),
        (13335, L7_ + 2660, "CARRIL SUPERIOR SUSPENDIDO + CARRO CON RODAMIENTOS (SISTEMA TIPO RENSON LOGGIA)"),
        (13335, L7_ + 1700, "PIEL MÓVIL: PANEL CORREDERO DE CELOSÍA · BASTIDOR DE ALUMINIO 40x70\n+ LAMAS VERTICALES DE MADERA DE CEDRO 30x70 (ACCIONAMIENTO MANUAL)"),
        (13240, L7_ + 1008, "PASAMANOS DE MADERA 80x45 A +1,10 m SOBRE EL SOLADO"),
        (13259, L7_ + 500, "BARANDILLA: PLETINAS DE ACERO 50x12 GALVANIZADO Y LACADO ANCLADAS AL CANTO"),
        (13335, L7_ - 124, "GUÍA INFERIOR EN T 12,5 mm SOBRE MÉNSULA DE ACERO ANCLADA AL CANTO"),
        (13251, L7_ - 140, "PERFIL DE BORDE DE ALUMINIO CON GOTERÓN (TIPO SCHLÜTER BARA-RT)"),
        (12400, L6 - 71, "SOLADO EXTERIOR DE GRES PORCELÁNICO C3 ANTIDESLIZANTE SOBRE MORTERO e=3 cm"),
        (12400, L6 - 111, "IMPERMEABILIZACIÓN ESTERDAN 40 P ELAST ADHERIDA, REMONTE BAJO EL CERCO Y BAJO EL CANAL"),
        (12950, L6 - 20, "CANAL DE BORDE INOX CON REJILLA EN EL PUNTO BAJO → SUMIDERO EN EL EXTREMO DEL BALCÓN"),
        (13200, L6 - 211, "ANCLAJE QUÍMICO M12 DE LAS PLETINAS DE LA BARANDILLA"),
        (12300, L6 - 230, "LOSA DE BALCÓN HA e=20 cm CON PENDIENTE 1,5 % HACIA EL BORDE Y GOTERÓN"),
        (11340, L6 - 200, "SCHÖCK ISOKORB T TIPO K-M?-V1-REI120-CV35-X80-H200 (ROTURA DE PUENTE TÉRMICO)"),
    ]
    S.label(V, right, "R", SW - 18, ymin=36, ymax=520)
    # niveles, cotas y rótulos de espacios
    S.nivel(V, 8700, L6, "+13,00  P4", "R", 20)
    S.nivel(V, 8700, L7_, "+16,00  P5", "R", 20)
    S.nivel(V, 12600, PT, "+19,60", "L", 14)
    S.cota(V, 8470, L6, L7_, "3,00")
    S.cota(V, 8560, L7_, L7_ + 2500, "2,50 LIBRE")
    S.tag(V, 9700, L6 + 1500, "VIVIENDA · PLANTA 4ª")
    S.tag(V, 9700, L7_ + 1500, "VIVIENDA · PLANTA 5ª")
    S.tag(V, 12350, L6 + 1900, "BALCÓN")
    S.tag(V, 12350, L7_ + 1900, "BALCÓN")
    S.tag(V, 11000, PT + 260, "CUBIERTA AJARDINADA EXTENSIVA (DANOSA EXT1)")
    S.flecha(V, 11800, PT - 300, 180, "PTE. 1,5 % → SUMIDERO (SC-02)", L=22)
    S.flecha(V, 11800, L6 + 60, 0, "PTE. 1,5 %", L=10)
    S.flecha(V, 11800, L7_ + 60, 0, "PTE. 1,5 %", L=10)
    S.nota("COTAS EN METROS. ESPESORES EN mm SALVO INDICACIÓN. SISTEMAS SEGÚN FICHAS TÉCNICAS DE DANOSA, PLADUR, SCHÖCK, CORTIZO Y RENSON (VER SC-05). "
           "LA PIEL MÓVIL SE DESLIZA EN PARALELO A LA FACHADA PARA CONTROLAR EL SOLEAMIENTO DE LEVANTE.")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    return S


# =========================================================== SC-02 · OESTE
def sc02():
    S = Sheet(3, "SC-02", "SECCIÓN CONSTRUCTIVA TIPO · FACHADA OESTE Y TERRAZA AJARDINADA",
              "GALERÍA DE ACCESO (P4) · FACHADA DE DOBLE HOJA CON TRASDOSADO PLADUR · TERRAZA COMUNITARIA AJARDINADA +16,00 · CUBIERTA AJARDINADA Y SUMIDERO",
              "E 1/20")
    S.panel(18, SW - 18, SH - 52, "SECCIÓN 2",
            "CRUJÍA OESTE · GALERÍA / TERRAZA AJARDINADA / CUBIERTA",
            ["SECCIÓN A-A' (SECCION1.DWG) · PLANTAS 4ª Y 5ª + CUBIERTA +19,00 · FACHADA CAT-EC F 3.4 + ENFOSCADO HIDRÓFUGO: MONOCAPA + LP 11,5 + CÁMARA 1 cm + MW 80 + PLADUR 95 MW",
             "GRADO DE IMPERMEABILIDAD 4 (R1 + B2 + C1) ≥ 3 EXIGIDO · VENTANA RECIBIDA EN LA HOJA PRINCIPAL CON PREMARCO AISLADO (VER SC-06)"],
            "E 1/20")
    c = (1850, 12450, 6300, 19950)
    V = S.view(c, 330, 128)
    L6, L7_ = SAT(NP - 1), SAT(NP)
    sill7, head7 = L6 + 1000, L6 + 2300          # ventana de P4 (en P5 la sección pasa por un paño ciego)
    sill6 = L6 + 1000
    left = [
        (4350, PT + 12, "ALBARDILLA DE ALUMINIO PLEGADO CON GOTERÓN SOBRE XPS"),
        (4300, ROOF + 250, "HOJA PRINCIPAL DE LADRILLO PERFORADO 1/2 PIE (11,5 cm) PASANTE HASTA CORONACIÓN"),
        (4330, ROOF - 250, "LLAVES DE ATADO DE ACERO INOXIDABLE DE LA HOJA PRINCIPAL AL CANTO DEL FORJADO"),
        (4300, head7 + 150, "DINTEL: PIEZA CERÁMICA EN U RELLENA DE HA + 2 BARRAS 10 mm (ENTREGA ≥ 15 cm)"),
        (4255, head7 + 22, "INTRADÓS DE MONOCAPA CON MALLA Y GOTERÓN + SELLADO AL PREMARCO"),
        (4315, L6 + 1700, "VENTANA OSCILOBATIENTE ALUMINIO RPT ITESAL IT-71 EN LA HOJA PRINCIPAL (MOCHETA 4 cm) · 4+4/20 Ar/6 BE"),
        (4220, sill7 - 45, "VIERTEAGUAS DE PIEDRA ARTIFICIAL PTE. 11º CON GOTERÓN, SOBRE LÁMINA IMPERMEABLE"),
        (4236, SUBS_TOP + 236, "REMONTE DE LA LÁMINA ANTIRRAÍCES 20 cm SOBRE SUSTRATO + PERFIL DANOSA + SELLADO"),
        (3850, SUBS_TOP + 230, "VEGETACIÓN ARBUSTIVA / TAPIZANTE DE BAJO CONSUMO HÍDRICO"),
        (3800, L7_ + 200, "SUSTRATO DANOGREEN (SEMI-INTENSIVO) e=25-33 cm"),
        (3644, L7_ + 260, "PERFIL DE CONTENCIÓN EN L DE ACERO GALVANIZADO PERFORADO h=40 cm"),
        (4300, L7_ + 1500, "PAÑO CIEGO EN P5: HOJA PRINCIPAL CONTINUA + AISLAMIENTO (VER SC-06)"),
        (XP0 - 15, TER + 1078, "PASAMANOS DE MADERA A +1,10 m SOBRE EL PAVIMENTO DE LA TERRAZA"),
        (XP0 - 15, TER + 800, "BARANDILLA: PLETINAS 50x12 ANCLADAS AL CANTO + BARROTES (SIN PRETIL)"),
        (XP0 + 1, TER + 350, "TRAVESAÑO TUBULAR 40x20"),
        (XP0 - 4, TER - 60, "PERFIL DE BORDE EN Z: CIERRE DEL PAVIMENTO + GOTERÓN"),
        (3000, TER - 10, "PAVIMENTO FLOTANTE: BALDOSA PORCELÁNICA 60x60x2 cm, JUNTA ABIERTA 3 mm"),
        (3040, L7_ - 20, "PLOTS REGULABLES DE POLIPROPILENO (APOYO ≥ 400 cm²)"),
        (3900, fp(3900) + 30, "DANODREN JARDÍN (DRENAJE Y RETENCIÓN) + GEOTEXTIL FILTRANTE DANOFELT PY 200"),
        (2560, fp(SUM_T) + 17, "SUMIDERO DE PVC CON CAZOLETA DE EPDM DANOSA SOLDADA A LA BICAPA + REJILLA REGISTRABLE"),
        (2900, fp(2900) + 9, "GEOTEXTIL ANTIPUNZONANTE DANOFELT PY 200"),
        (2900, fp(2900) + 4, "IMPERMEABILIZACIÓN BICAPA GLASDAN 40 P ELAST + ESTERDAN PLUS 50/GP ELAST VERDE JARDÍN"),
        (3100, t7 + 12, "FORMACIÓN DE PENDIENTES 1,5 % CON HORMIGÓN ALIGERADO"),
        (3000, L7_ - 200, "VOLADIZO DE HA e=20 cm (GALERÍA P4 / TERRAZA COMUNITARIA P5)"),
        (SUM_T - 44, L7_ - 380, "MANGUETÓN DEL SUMIDERO (LA BAJANTE NO SE REPRESENTA)"),
        (4300, L6 + 2690, "JUNTA ELÁSTICA BAJO EL FORJADO: FONDO DE JUNTA + SELLADO"),
        (4232, L6 + 1500, "REVESTIMIENTO MONOCAPA e=15 mm (R1)"),
        (4300, L6 + 600, "HOJA PRINCIPAL LP 1/2 PIE APOYADA EN EL VOLADIZO, POR FUERA DEL ISOKORB"),
        (XP0 - 15, L6 + 1028, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, L6 + 600, "BARANDILLA ANCLADA AL CANTO DEL VOLADIZO"),
        (4232, L6 + 60, "ZÓCALO DE MORTERO HIDRÓFUGO h=15 cm + LÁMINA ANTICAPILARIDAD BAJO LA HOJA PRINCIPAL"),
        (3300, L6 - 46, "SOLADO DE GRES C3 + MORTERO CON PTE. 1 % HACIA EL BORDE"),
        (3300, L6 - 96, "IMPERMEABILIZACIÓN ADHERIDA: BAJA POR EL CANTO Y REMONTA EN FACHADA"),
        (XP0 + 100, L6 - 65, "CANAL INOX CON REJILLA EN EL BORDE (PUNTO BAJO) → SUMIDERO"),
        (XP0 - 4, L6 - 140, "PERFIL DE BORDE DE ALUMINIO CON GOTERÓN"),
        (XP0 - 15, L6 - 211, "ANCLAJE QUÍMICO M12 AL CANTO"),
        (3000, L6 - 230, "VOLADIZO DE GALERÍA HA e=20 cm"),
        (4420, L6 - 200, "SCHÖCK ISOKORB T TIPO K X80 H200 (CONTINUIDAD DEL AISLAMIENTO DE CÁMARA)"),
    ]
    S.label(V, left, "L", 20, ymin=36, ymax=520)
    xr = 5900
    right = [
        (4525, PT - 300, "PETO DE HORMIGÓN ARMADO e=15 cm"),
        (4604, PT - 95, "REMATE PERIMETRAL: PERFIL DANOSA + SELLADO ELASTYDAN PU 40 (≥ 20 cm SOBRE ACABADO)"),
        (xr, fpr(xr) + 215, "DANOGREEN SEDUM: MANTA PRECULTIVADA 20–40 mm"),
        (xr, fpr(xr) + 170, "SUSTRATO DANOGREEN TERRA e=60 mm"),
        (5150, fpr(5150) + 230, "GRAVA 16/32 ALREDEDOR DEL SUMIDERO (≥ 30 cm) Y EN LOS PERÍMETROS"),
        (4900, fpr(SUM_R) + 160, "SUMIDERO: CAZOLETA DANOSA DE EPDM + PARAGRAVILLAS REGISTRABLE"),
        (xr, fpr(xr) + 126, "DANODREN R-20 ENTRE GEOTEXTILES DANOFELT PY 200"),
        (xr, fpr(xr) + 62, "AISLAMIENTO XPS DANOPREN TR e=100 mm"),
        (xr, fpr(xr) + 4, "BICAPA GLASDAN 40 P ELAST + ESTERDAN PLUS 50/GP ELAST VERDE JARDÍN"),
        (xr, (RT + fpr(xr)) / 2, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 % (e mín. 3 cm)"),
        (xr, ROOF - 250, "LOSA MACIZA DE CUBIERTA HA-30 e=30 cm"),
        (4955, ROOF - 450, "MANGUETÓN DEL SUMIDERO (LA BAJANTE NO SE REPRESENTA)"),
        (xr, L7_ + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW + LANA MINERAL 40"),
        (4420, L7_ + 2700, "LANA MINERAL HIDROFUGADA (NO HIDRÓFILA) 80 mm λ=0,035 · A1 · B2 DB-HS 1"),
        (4362, L7_ + 2000, "ENFOSCADO HIDRÓFUGO 15 mm EN LA CARA INTERIOR DE LA HOJA PRINCIPAL"),
        (4360, head7 + 15, "PREMARCO TUBULAR DE ALUMINIO RELLENO DE XPS HASTA EL AISLAMIENTO"),
        (4500, head7 + 25, "CIERRE INTERIOR DEL DINTEL: PLACA PLADUR 15 + GUARDAVIVOS"),
        (4360, sill7 - 50, "XPS BAJO EL PREMARCO + LÁMINA REMONTADA TRAS EL VIERTEAGUAS"),
        (4500, sill7 - 10, "ALFÉIZAR INTERIOR DE TABLERO DE MADERA + SELLADO"),
        (4495, L7_ + 450, "TRASDOSADO AUTOPORTANTE PLADUR 95 (70-35) MW [70 + 2x12,5]\nSOBRE BANDA ESTANCA Y CANAL 70"),
        (xr, L7_ - 5, "PAVIMENTO DE GRES 10 mm + ADHESIVO"),
        (xr, L7_ - 50, "MORTERO DE RECRECIDO e=75 mm"),
        (xr, L7_ - 95, "LÁMINA ANTIIMPACTO IMPACTODAN 10"),
        (xr, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (xr, L6 + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW"),
        (4495, sill6 - 400, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (xr, L6 - 50, "SUELO TIPO (ÍDEM P5)"),
    ]
    S.label(V, right, "R", SW - 18, ymin=36, ymax=520)
    S.nivel(V, 6250, L6, "+13,00  P4", "L", 18)
    S.nivel(V, 6250, L7_, "+16,00  P5", "L", 18)
    S.nivel(V, 3500, TER, "+16,08 TERRAZA", "L", 18)
    S.nivel(V, 3500, L6 - 55, "+12,95 GALERÍA", "L", 18)
    S.nivel(V, 4100, PT, "+19,60", "L", 12)
    S.cota(V, 6180, L6, L7_, "3,00")
    S.cota(V, 6100, L7_, L7_ + 2500, "2,50 LIBRE")
    S.tag(V, 5550, L6 + 1500, "VIVIENDA · P4")
    S.tag(V, 5550, L7_ + 1500, "VIVIENDA · P5")
    S.tag(V, 3150, L6 + 1500, "GALERÍA DE ACCESO P4")
    S.tag(V, 2950, L7_ + 1700, "TERRAZA COMUNITARIA AJARDINADA P5")
    S.flecha(V, 3450, TER + 70, 180, "PTE. 1,5 % BAJO PAVIMENTO", L=14)
    S.flecha(V, 6000, PT - 260, 180, "PTE. 1,5 %", L=10)
    S.flecha(V, 3900, L6 + 70, 180, "PTE. 1 %", L=10)
    S.nota("COTAS EN METROS. LAS LÁMINAS IMPERMEABLES REMONTAN ≥ 20 cm SOBRE EL ACABADO EN FACHADA Y PETOS DE CUBIERTA (DB-HS 1). BORDES DE TERRAZA Y GALERÍAS CON BARANDILLA (SIN PRETIL). "
           "LA TERRAZA Y LA GALERÍA SON EXTERIORES: NO FORMAN PARTE DE LA ENVOLVENTE TÉRMICA (SIN AISLAMIENTO).")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    return S


# =========================================================== SC-03 · ARRANQUES
def sc03():
    S = Sheet(4, "SC-03", "ARRANQUES · PATIO SOBRE SÓTANO, MURO DE SÓTANO Y CIMENTACIÓN",
              "PLANTA BAJA ±0,00 SOBRE GARAJE (ESPACIO NO HABITABLE A EFECTOS DEL DB-HE) · PATIO EXTERIOR SOBRE SÓTANO · MURO DE SÓTANO CON IMPERMEABILIZACIÓN Y DRENAJE DANOSA MUR1",
              "E 1/20")
    mid = SW / 2
    S.line([(mid, 34), (mid, SH - 48)], "D-MARCO-FINO")
    S.panel(18, mid - 10, SH - 52, "DETALLE 3", "ARRANQUE FACHADA OESTE · PATIO",
            ["PATIO SOBRE SÓTANO: PENDIENTE 1,5 % A SUMIDERO, BICAPA, PAVIMENTO FLOTANTE",
             "PB: DOBLE HOJA CON TRASDOSADO PLADUR · SUELO DE PB AISLADO CON XPS 50 SOBRE LA LOSA"], "E 1/20")
    V = S.view((1650, -1250, 5500, 4300), 125, 205)
    left = [
        (XP0 - 15, 4400, "BARANDILLA ANCLADA AL CANTO (GALERÍA P1)"),
        (XP0 + 100, 3935, "CANAL INOX DE BORDE CON REJILLA"),
        (3000, 3780, "VOLADIZO DE GALERÍA P1 CON ISOKORB"),
        (4300, 3690, "JUNTA ELÁSTICA BAJO VOLADIZO"),
        (4300, 3450, "DINTEL CERÁMICO EN U + HA · PREMARCO AISLADO"),
        (4315, 2200, "VENTANA ALUMINIO RPT IT-71 EN LA HOJA PRINCIPAL"),
        (4220, 955, "VIERTEAGUAS DE PIEDRA ARTIFICIAL PTE. 11º (≥ 10º)"),
        (4300, 500, "HOJA PRINCIPAL LP 1/2 PIE + MONOCAPA"),
        (4232, 60, "ZÓCALO DE MORTERO HIDRÓFUGO h=31 cm (> 30 cm)"),
        (4237, 100, "REMONTE DE LA BICAPA ≥ 20 cm BAJO EL ZÓCALO"),
        (2700, -30, "BALDOSA 60x60x2 SOBRE PLOTS"),
        (2520, -55, "PLOTS REGULABLES"),
        (3300, fpp(PAT_S) + 16, "SUMIDERO CON CAZOLETA EPDM"),
        (2700, fpp(2700) + 9, "GEOTEXTIL DANOFELT PY 200"),
        (2700, fpp(2700) + 4, "BICAPA GLASDAN 40 P + ESTERDAN 40 P"),
        (2700, fpp(2700) + 40, "XPS DANOPREN TR 60 (PATIO = CUBIERTA INVERTIDA)"),
        (2100, fpp(2100) - 12, "HORMIGÓN ALIGERADO DE PENDIENTES"),
        (2600, -400, "LOSA HA e=30 REBAJADA 15 cm BAJO EL PATIO"),
        (3600, -545, "INTRADÓS VISTO DE LA LOSA REBAJADA BAJO EL PATIO"),
        (PAT_S - 42, -680, "MANGUETÓN DEL SUMIDERO (RED NO REPRESENTADA)"),
    ]
    S.label(V, left, "L", 22, ymin=40, ymax=505, gap=3.5)
    xr = 5300
    right = [
        (xr, 3508, "FALSO TECHO PLADUR T-45 / 1x15 MW"),
        (4420, 2900, "LANA MINERAL HIDROFUGADA 80 (NO HIDRÓFILA)"),
        (4362, 2600, "ENFOSCADO HIDRÓFUGO 15 mm (CARA INTERIOR LP)"),
        (4495, 600, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (xr, -5, "GRES + ADHESIVO"),
        (xr, -50, "MORTERO DE RECRECIDO 75"),
        (xr, -75, "XPS 50 (300 kPa) SOBRE LA LOSA · AISLAMIENTO DEL SUELO"),
        (xr, -250, "LOSA DE HA e=30 cm"),
        (xr, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE)"),
        (xr, -466, "PLACA DE ACABADO FIJADA A LA LOSA"),
    ]
    S.label(V, right, "R", mid - 12, ymin=40, ymax=505, gap=3.5)
    S.nivel(V, 5350, 0, "±0,00 PB", "L", 14)
    S.nivel(V, 5350, 4000, "+4,00 P1", "L", 14)
    S.nivel(V, 1900, -20, "-0,02", "R", 10)
    S.tag(V, 3000, 1800, "PATIO")
    S.tag(V, 5150, 1800, "PB")
    S.tag(V, 3500, -900, "SÓTANO · GARAJE")
    S.flecha(V, 2200, 60, 0, "PTE. 1,5 %", L=10)

    S.panel(mid + 10, SW - 18, SH - 52, "DETALLE 4", "ARRANQUE FACHADA ESTE · MURO DE SÓTANO",
            ["MURO DE HA e=30 cm ENCOFRADO A DOS CARAS · SISTEMA DANOSA MUR1 (DIT 567R/25)",
             "ZAPATA CORRIDA · DREN TUBODAN 160 EN GRAVA FILTRANTE · SOLERA DE SÓTANO"], "E 1/20")
    xv = mid + 125
    V2 = S.view((9950, -1250, 13900, 4300), xv, 205)
    V3 = S.view((9950, -5250, 13900, -3700), xv, 105)
    lft = [
        (10400, 3508, "FALSO TECHO PLADUR T-45 (h=3,50)"),
        (11203, 3500, "CIERRE DEL CAPIALZADO PLADUR"),
        (11371, 1700, "CORREDERA ELEVABLE CORTIZO 4600 HI"),
        (11330, -36, "CERCO INFERIOR SOBRE PREMARCO Y RECRECIDO"),
        (10400, -30, "GRES 10 + AUTONIVELANTE 35 CON FIBRAS + LÁMINA PE"),
        (10400, -250, "LOSA DE HA e=30 cm"),
        (10400, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE)"),
        (11250, -1150, "MURO DE SÓTANO HA-30 e=30 cm"),
    ]
    S.label(V2, lft, "L", mid + 14, ymin=245, ymax=515, gap=3.5)
    lft3 = [
        (11250, -3900, "MURO DE SÓTANO HA-30 e=30 cm"),
        (10400, -4075, "SOLERA HA-25 e=15 cm FRATASADA"),
        (10400, -4150, "LÁMINA DE POLIETILENO"),
        (10400, -4225, "ENCACHADO DE GRAVA e=15 cm"),
        (11085, -4060, "JUNTA PERIMETRAL"),
        (11250, -4290, "JUNTA HIDROEXPANSIVA"),
        (10800, -4600, "ZAPATA CORRIDA HA-30 (140x60)"),
        (10800, -4950, "HORMIGÓN DE LIMPIEZA e=10 cm"),
    ]
    S.label(V3, lft3, "L", mid + 14, ymin=60, ymax=190, gap=3.5)
    rgt = [
        (13300, 4000 - 124, "GUÍA INFERIOR DE LA CELOSÍA (P1)"),
        (12400, 4000 - 230, "BALCÓN P1 CON ISOKORB"),
        (11419, 150, "REMATE DE LA LÁMINA +15 cm: ZÓCALO DE CHAPA + SELLADO"),
        (12600, -60, "ADOQUÍN DE HORMIGÓN 8 cm (ACERA -0,02)"),
        (12600, -115, "CAMA DE ARENA 3 cm"),
        (12600, -230, "ZAHORRA COMPACTADA 20 cm"),
        (11450, -450, "XPS 50 PERIMETRAL EN EL ARRANQUE"),
        (11404, -900, "IMPRIDAN 100 + ESTERDAN 30 P ELAST"),
        (11412, -1100, "DANODREN H15 PLUS + DANOFELT PY 200"),
        (12500, -1000, "RELLENO COMPACTADO DEL TRASDÓS"),
    ]
    S.label(V2, rgt, "R", SW - 22, ymin=245, ymax=515, gap=3.5)
    rgt3 = [
        (11412, -3950, "LÁMINA NODULAR DANODREN H15 PLUS"),
        (11404, -4150, "BANDA DE REFUERZO E 30 P ELAST EN EL ENCUENTRO"),
        (12250, -4400, "GRAVA FILTRANTE ENVUELTA EN DANOFELT PY 200"),
        (12280, -4790, "TUBO DRENANTE TUBODAN DN160"),
        (13300, -5000, "TERRENO NATURAL"),
    ]
    S.label(V3, rgt3, "R", SW - 22, ymin=60, ymax=190, gap=3.5)
    S.nivel(V2, 10150, 0, "±0,00 PB", "R", 14)
    S.nivel(V2, 13700, -20, "-0,02", "L", 10)
    S.nivel(V3, 10150, -4000, "-4,00 SÓTANO", "R", 18)
    S.tag(V2, 10600, 1800, "OFICINAS · PB")
    S.tag(V2, 12800, 1800, "ACERA")
    S.tag(V2, 10450, -900, "GARAJE")
    S.nota("COTAS EN METROS. EL TRAMO INTERMEDIO DEL MURO SE INTERRUMPE (CONTINUIDAD IDÉNTICA). EL FORJADO DE PB SOBRE EL GARAJE SE AÍSLA POR SU CARA INFERIOR.")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    return S


# =========================================================== SC-04 · DETALLES 1/10
def sc04():
    S = Sheet(5, "SC-04", "DETALLES CONSTRUCTIVOS · E 1/10",
              "SUMIDERO DE CUBIERTA AJARDINADA · JARDINERA DE TERRAZA · UMBRAL DE CORREDERA CON ISOKORB · BORDE DE BALCÓN CON PIEL MÓVIL",
              "E 1/10 · 1/5")
    mid, ym = SW / 2, 300
    S.line([(mid, 34), (mid, SH - 48)], "D-MARCO-FINO")
    S.line([(18, ym), (SW - 18, ym)], "D-MARCO-FINO")
    K = 2.0
    # D5 sumidero cubierta
    S.panel(18, mid - 10, SH - 52, "DETALLE 5", "SUMIDERO DE CUBIERTA AJARDINADA",
            ["CAZOLETA DANOSA DE EPDM SOLDADA A LA BICAPA + PARAGRAVILLAS (DANOSA EXT1)"], "E 1/10")
    V = S.view((4380, 18420, 5620, 19700), 150, 340, k=K)
    it = [
        (4525, 19500, "PETO HA e=15 cm"),
        (4604, PT - 95, "PERFIL DANOSA + SELLADO"),
        (4608, 19300, "REMONTE BICAPA ≥ 20 cm"),
        (4300 + 330, ROOF - 250, "LOSA HA e=30 cm"),
        (4955, 18600, "MANGUETÓN (A BAJANTE, NO REPRESENTADA)"),
    ]
    S.label(V, it, "L", 22, ymin=340, ymax=500, gap=3.4)
    it = [
        (5450, fpr(5450) + 230, "SEDUM + SUSTRATO DANOGREEN 60"),
        (5130, fpr(5130) + 220, "GRAVA 16/32"),
        (4900, fpr(4900) + 255, "TAPA DEL PARAGRAVILLAS"),
        (4950, fpr(4900) + 130, "PARAGRAVILLAS REGISTRABLE"),
        (5450, fpr(5450) + 138, "DANOFELT PY 200 (FILTRO)"),
        (5450, fpr(5450) + 126, "DANODREN R-20"),
        (5450, fpr(5450) + 62, "XPS DANOPREN TR 100"),
        (5050, fpr(5050) + 3, "CAZOLETA EPDM SOLDADA"),
        (5450, fpr(5450) + 4, "BICAPA ANTIRRAÍCES"),
        (5450, (RT + fpr(5450)) / 2, "HORMIGÓN ALIGERADO 1,5 %"),
    ]
    S.label(V, it, "R", mid - 12, ymin=340, ymax=500, gap=3.4)
    # D6 jardinera de terraza
    S.panel(mid + 10, SW - 18, SH - 52, "DETALLE 6", "JARDINERA DE TERRAZA Y ENCUENTRO CON FACHADA",
            ["DANOSA INT1 SIN AISLAMIENTO (TERRAZA EXTERIOR) · REMONTE Y REMATE DE LA LÁMINA ANTIRRAÍCES"], "E 1/10")
    V = S.view((3420, 15560, 4700, 16780), mid + 140, 340, k=K)
    it = [
        (3850, SUBS_TOP + 200, "VEGETACIÓN"),
        (3700, L7 + 250, "SUSTRATO e=25-33 cm"),
        (3644, L7 + 120, "PERFIL L GALVANIZADO PERFORADO"),
        (3800, fp(3800) + 34, "GEOTEXTIL FILTRANTE"),
        (3800, fp(3800) + 22, "DANODREN JARDÍN"),
        (3500, TER - 10, "BALDOSA 2 cm SOBRE PLOTS"),
        (3500, fp(3500) + 4, "BICAPA ANTIRRAÍCES + GEOTEXTIL"),
        (3500, t7 + 10, "HORMIGÓN DE PENDIENTES"),
        (3600, L7 - 200, "VOLADIZO HA e=20 cm"),
    ]
    S.label(V, it, "L", mid + 14, ymin=340, ymax=500, gap=3.4)
    it = [
        (4236, SUBS_TOP + 236, "PERFIL DANOSA + SELLADO PU"),
        (4237, SUBS_TOP + 120, "REMONTE ≥ 20 cm SOBRE SUSTRATO"),
        (4232, L7 + 700, "MONOCAPA e=15 (R1)"),
        (4300, L7 + 600, "HOJA PRINCIPAL LP 11,5"),
        (4362, L7 + 550, "ENFOSCADO HIDRÓFUGO 15"),
        (4420, L7 + 500, "LANA MINERAL HIDROFUGADA 80"),
        (4495, L7 + 400, "TRASDOSADO PLADUR 95 MW"),
        (4420, t7 - 100, "ISOKORB T TIPO K X80"),
        (4600, L7 - 50, "SUELO INTERIOR P5"),
    ]
    S.label(V, it, "R", SW - 22, ymin=340, ymax=500, gap=3.4)
    # D7 umbral corredera P5
    L = SAT(NP)
    S.panel(18, mid - 10, ym - 10, "DETALLE 7", "UMBRAL DE LA CORREDERA Y ARRANQUE DEL BALCÓN",
            ["CORTIZO 4600 HI · BALCÓN CON PTE. HACIA EL BORDE (CANAL EN EL PUNTO BAJO) · ISOKORB T TIPO K EN EL PLANO DEL AISLAMIENTO"], "E 1/10")
    V = S.view((10900, L - 420, 12100, L + 320), 150, 110, k=K)
    it = [
        (11371, L + 250, "HOJA CORREDERA + VIDRIO 4+4 ACÚSTICO/16/6"),
        (11330, L - 36, "CERCO INFERIOR (CARRIL ELEVABLE)"),
        (11330, L - 66, "PREMARCO DE ALUMINIO"),
        (11330, L - 85, "RECRECIDO DE NIVELACIÓN"),
        (11000, L - 5, "GRES 10 + ADHESIVO"),
        (11000, L - 50, "MORTERO 75"),
        (11000, L - 95, "IMPACTODAN 10"),
        (11000, L - 250, "LOSA HA e=30 cm"),
        (11340, L - 360, "TECHO P4 / CAPIALZADO"),
    ]
    S.label(V, it, "L", 22, ymin=40, ymax=255, gap=3.4)
    it = [
        (11425, L - 40, "JUNTA PERIMETRAL SELLADA BAJO EL CERCO"),
        (11425, L - 70, "REMONTE DE LA LÁMINA BAJO EL CERCO"),
        (11800, L - 71, "GRES C3 SOBRE MORTERO 3 cm"),
        (11800, L - 106, "ESTERDAN 40 P ELAST"),
        (11340, L - 120, "ISOKORB: BARRAS DE TRACCIÓN"),
        (11340, L - 170, "MÓDULO HTE DE COMPRESIÓN"),
        (11340, L - 230, "CUERPO AISLANTE NEOPOR 80"),
        (11800, L - 250, "LOSA DE BALCÓN HA e=20 cm"),
    ]
    S.label(V, it, "R", mid - 12, ymin=40, ymax=255, gap=3.4)
    # D8 borde de balcón + celosía
    S.panel(mid + 10, SW - 18, ym - 10, "DETALLE 8", "BORDE DE BALCÓN Y PIEL MÓVIL",
            ["CARRIL SUPERIOR DE LA CELOSÍA P4 + GUÍA INFERIOR DE LA CELOSÍA P5 · BARANDILLA"], "E 1/5")
    V = S.view((12880, L - 560, 13560, L + 220), mid + 140, 56, k=4.0)
    it = [
        (13240, L + 200, "BALAUSTRES DE MADERA (PROYECCIÓN)"),
        (12950, L - 60, "GRES C3 + MORTERO (PTE. HACIA EL BORDE)"),
        (13100, L - 30, "CANAL INOX CON REJILLA (PUNTO BAJO)"),
        (12950, L - 105, "LÁMINA IMPERMEABLE BAJO EL CANAL"),
        (13208, L - 292, "GOTERÓN"),
        (13050, L - 250, "LOSA DE BALCÓN HA e=20"),
        (13254, L - 360, "MÉNSULA DEL CARRIL"),
    ]
    S.label(V, it, "L", mid + 14, ymin=40, ymax=255, gap=3.4)
    it = [
        (13335, L + 120, "LAMA DE CEDRO 30x70"),
        (13335, L - 96, "TRAVESAÑO INFERIOR 40x70"),
        (13335, L - 124, "GUÍA EN T 12,5 mm"),
        (13300, L - 135, "MÉNSULA DE ACERO GALV."),
        (13251, L - 150, "PERFIL DE BORDE CON GOTERÓN"),
        (13259, L - 50, "PLETINA 50x12 DE BARANDILLA"),
        (13215, L - 211, "ANCLAJE QUÍMICO M12"),
        (13325, L - 323, "RODAMIENTOS DEL CARRO"),
        (13335, L - 350, "CARRIL SUPERIOR SUSPENDIDO"),
        (13335, L - 450, "TRAVESAÑO SUPERIOR (CELOSÍA P4)"),
    ]
    S.label(V, it, "R", SW - 22, ymin=40, ymax=255, gap=3.4)
    S.nota("LOS DETALLES AMPLÍAN LAS SECCIONES SC-01 Y SC-02 (MISMA GEOMETRÍA). DESIGNACIÓN COMPLETA DEL ISOKORB SEGÚN CÁLCULO: T TIPO K-M?-V1-REI120-CV35-X80-H200.")
    S.scalebar(SW - 150, 13.0, 10, 1.0, 0.25)
    return S


# =========================================================== SC-05 · ESQUEMA + TABLAS
FACHADA = [("Rse", None, None, 0.04),
           ("Monocapa de mortero", 15, 1.30, None),
           ("Ladrillo perforado 1/2 pie (CAT-EC)", 115, None, 0.21),
           ("Enfoscado hidrófugo (cara interior LP)", 15, 1.30, None),
           ("Cámara de aire no ventilada (SP)", 10, None, 0.15),
           ("Lana mineral hidrofugada (no hidrófila)", 80, 0.035, None),
           ("Lana mineral Pladur MW (montante 70)", 70, 0.037, None),
           ("Placa Pladur 2x12,5", 25, 0.25, None),
           ("Rsi", None, None, 0.13)]
CUBIERTA = [("Rse", None, None, 0.04),
            ("Sustrato y drenaje (sobre el XPS: no computan)", 60, None, 0.00),
            ("XPS Danopren TR", 100, 0.034, None),
            ("Bicapa + geotextiles", 10, None, 0.00),
            ("Hormigón aligerado (e medio)", 60, 0.43, None),
            ("Losa HA-30", 300, 2.30, None),
            ("Cámara de aire del falso techo (sin ventilar)", 45, None, 0.16),
            ("Lana mineral 40", 40, 0.037, None),
            ("Placa Pladur 15", 15, 0.25, None),
            ("Rsi (flujo ascendente)", None, None, 0.10)]
SUELO = [("Rsi (flujo descendente)", None, None, 0.17),
         ("Gres porcelánico", 10, 1.30, None),
         ("Mortero autonivelante con fibras", 35, 1.30, None),
         ("Lámina de polietileno", None, None, 0.00),
         ("XPS 300 kPa (DANOPREN 50)", 50, 0.034, None),
         ("Losa HA-30", 300, 2.30, None),
         ("Rse = Rsi (garaje no habitable)", None, None, 0.17)]


def _R(row):
    n, e, lam, R = row
    return R if R is not None else e / 1000.0 / lam


def table(S, x, y, titulo, rows, limite, nota=None):
    """tabla de cálculo de U (x,y = esquina sup. izq. en mm de papel). Devuelve y final."""
    cw = [86, 16, 18, 18]
    rh = 4.6
    S.text(x, y, titulo, 2.4)
    y -= 3.0
    hdr = ["CAPA", "e (mm)", "λ (W/mK)", "R (m²K/W)"]
    S.fill(x, y - rh, x + sum(cw), y)
    S.line([(x, y), (x + sum(cw), y)], "D-MARCO")
    xx = x
    for w, h in zip(cw, hdr):
        S.text(xx + (1.5 if h == "CAPA" else w - 1.5), y - 3.3, h, 1.6, "LEFT" if h == "CAPA" else "RIGHT")
        xx += w
    y -= rh
    S.line([(x, y), (x + sum(cw), y)], "D-MARCO-FINO")
    Rt = 0.0
    for r in rows:
        R = _R(r); Rt += R
        vals = [r[0].upper(), "" if r[1] is None else "%d" % r[1],
                "" if r[2] is None else ("%.3f" % r[2]).replace(".", ","), ("%.2f" % R).replace(".", ",")]
        xx = x
        for i, (w, v) in enumerate(zip(cw, vals)):
            S.text(xx + (1.5 if i == 0 else w - 1.5), y - 3.3, v, 1.55, "LEFT" if i == 0 else "RIGHT")
            xx += w
        y -= rh
        S.line([(x, y), (x + sum(cw), y)], "D-MARCO-FINO")
    U = 1.0 / Rt
    S.fill(x, y - rh - 1.0, x + sum(cw), y, (226, 226, 226))
    S.text(x + 1.5, y - 3.6, "RT = %s m²K/W    U = %s W/m²K    LÍMITE CTE DB-HE (ZONA C) = %s    %s" %
           (("%.2f" % Rt).replace(".", ","), ("%.2f" % U).replace(".", ","), limite,
            "CUMPLE" if U <= float(limite.split()[0].replace(",", ".")) else "NO CUMPLE"), 1.7)
    y -= rh + 1.0
    S.line([(x, y), (x + sum(cw), y)], "D-MARCO")
    if nota:
        S.text(x, y - 3.2, nota, 1.45)
        y -= 4.0
    return y - 5.0, U


def legend(S, x, y):
    """leyenda de materiales: muestras dibujadas con el mismo motor de tramas"""
    items = [("ha", "HORMIGÓN ARMADO HA-30"), ("ha_limp", "HORMIGÓN DE LIMPIEZA / SOLERA"),
             ("ligero", "HORMIGÓN ALIGERADO DE PENDIENTES"), ("mortero", "MORTERO / RECRECIDO"),
             ("monocapa", "REVESTIMIENTO MONOCAPA"), ("ladrillo", "LADRILLO PERFORADO"),
             ("lana", "LANA MINERAL (MW)"), ("xps", "POLIESTIRENO EXTRUIDO (XPS)"),
             ("isokorb", "CUERPO AISLANTE ISOKORB"), ("pyl", "PLACA DE YESO LAMINADO PLADUR"),
             ("gres", "GRES PORCELÁNICO"), ("baldosa", "BALDOSA / ADOQUÍN"),
             ("madera", "MADERA (PASAMANOS)"), ("madera_l", "LAMA DE CEDRO (CELOSÍA)"),
             ("acero", "ACERO / SELLADO / EPDM"), ("alu", "ALUMINIO (CARPINTERÍA, PERFILES)"),
             ("vidrio", "VIDRIO"), ("piedra", "PIEDRA ARTIFICIAL"),
             ("sustrato", "SUSTRATO VEGETAL"), ("grava", "GRAVA 16/32"),
             ("grava_f", "GRAVA FILTRANTE / ZAHORRA"), ("terreno", "TERRENO NATURAL"),
             ("relleno", "RELLENO COMPACTADO")]
    LG = Model()
    sw, sh, dy = 14.0, 6.0, 8.2
    ncol = 2
    rows = (len(items) + ncol - 1) // ncol
    for i, (m, s) in enumerate(items):
        c, r = divmod(i, rows)
        X0 = c * 70.0
        Y0 = -r * dy
        LG.rect(mm(X0), mm(Y0), mm(X0 + sw), mm(Y0 + sh), m, "D-CORTE-FINO")
        LG.text(mm(X0 + sw + 3), mm(Y0 + 1.6), s, mm(1.6))
    # líneas
    r0 = rows
    extra = [("memb", "LÁMINA IMPERMEABLE (BICAPA / MONOCAPA)"), ("geo", "GEOTEXTIL DANOFELT PY 200"),
             ("nod", "LÁMINA NODULAR / DRENANTE"), ("agua", "MANGUETÓN / RECORRIDO DEL AGUA")]
    for j, (k, s) in enumerate(extra):
        c, r = divmod(j, 2)
        X0 = c * 70.0
        Y0 = -(r0 + r) * dy + 3
        p = [(mm(X0), mm(Y0)), (mm(X0 + sw), mm(Y0))]
        if k == "memb":
            LG.memb(p, 7)
        elif k == "geo":
            LG.geo(p)
        elif k == "nod":
            LG.nodular(mm(X0), mm(X0 + sw), mm(Y0) - 10, h=15, p=24)
        else:
            LG.line(p, "D-INSTALACIONES")
        LG.text(mm(X0 + sw + 3), mm(Y0 - 1.4), s, mm(1.6))
    top = mm(sh)
    bot = -(r0 + 2) * dy
    v = View(-mm(2), mm(bot), mm(150), top + mm(2), X=S.ox + mm(x) - mm(2) * 0, Y=S.oy + mm(y + bot), k=1.0, breaks=False)
    v.render(OUT, LG)
    return y + bot


def sc05():
    S = Sheet(6, "SC-05", "ESQUEMA GENERAL · EVACUACIÓN DE PLUVIALES · TRANSMITANCIAS",
              "SITUACIÓN DE LAS SECCIONES Y DETALLES EN LA SECCIÓN A-A' · RECORRIDO DEL AGUA · CÁLCULO DE U (CTE DB-HE 2019) · LEYENDA · FUENTES",
              "E 1/100")
    S.panel(18, 250, SH - 52, "ESQUEMA", "SECCIÓN A-A' (CRUJÍA)", ["SITUACIÓN DE SC-00…SC-06 Y SUMIDEROS"], "E 1/100")
    k = 0.2
    c = (1650, -5400, 13950, 20100)
    V = S.view(c, 70, 140, k=k, simple=True, breaks=False)
    # marcos de situación
    def marco(x0, y0, x1, y1, s, side="R"):
        p0 = V.T(x0, y0); p1 = V.T(x1, y1)
        OUT.lw([p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], "D-OCULTO", close=True, ltscale=0.25)
        if side == "R":
            OUT.txt(p1[0] + mm(1.2), p1[1] - mm(2.2), s, mm(1.8), "D-TEXTO", align="LEFT")
        else:
            OUT.txt(p0[0] - mm(1.2), p1[1] - mm(2.2), s, mm(1.8), "D-TEXTO", align="RIGHT")
    marco(8400, 12450, 13760, 19950, "SC-01")
    marco(4120, 12680, 4640, 15980, "SC-06", "L")
    marco(1850, 12450, 6300, 19950, "SC-02", "L")
    marco(1650, -1250, 5500, 4300, "D3", "L")
    marco(9950, -5250, 13900, 4300, "D4")
    marco(4380, 18420, 5620, 19700, "D5", "L")
    marco(3420, 15560, 4700, 16780, "D6", "L")
    marco(10900, L7 - 420, 12100, L7 + 320, "D7", "L")
    marco(12880, L7 - 560, 13560, L7 + 260, "D8")
    # niveles
    for n in range(NP + 1):
        X, Y = V.T(13950, SAT(n))
        OUT.lw([(X, Y), (X + mm(4), Y)], "D-NIVELES")
        OUT.txt(X + mm(5), Y - mm(0.7), ("+%d,%02d" % (SAT(n) // 1000, (SAT(n) % 1000) // 10)) if n else "±0,00", mm(1.6), "D-NIVELES")
    for yv, s in ((ROOF, "+19,00"), (PT, "+19,60"), (-4000, "-4,00")):
        X, Y = V.T(13950, yv)
        OUT.lw([(X, Y), (X + mm(4), Y)], "D-NIVELES")
        OUT.txt(X + mm(5), Y - mm(0.7), s, mm(1.6), "D-NIVELES")
    # recorrido del agua (flechas azules)
    def fl(x, y, ang, L=5):
        X, Y = V.T(x, y)
        flecha(OUT, X, Y, ang, L=mm(L))
    fl(9000, PT - 250, 180, 9); fl(7000, PT - 250, 180, 6)
    fl(3500, TER + 250, 180, 5)
    fl(4000, 300, 180, 5)
    fl(12300, SAT(4) + 150, 0, 5)
    for s, x, y, al in (("SUMIDERO DE CUBIERTA", 5200, 20700, "LEFT"),
                        ("SUMIDERO DE TERRAZA", 1500, 17400, "RIGHT"),
                        ("SUMIDERO DEL PATIO", 1500, 600, "RIGHT"),
                        ("CANAL DE BORDE DE BALCONES", 14300, SAT(4) + 600, "LEFT"),
                        ("DREN TUBODAN 160 → POZO", 12000, -5900, "LEFT")):
        X, Y = V.T(x, y)
        OUT.txt(X, Y, s, mm(1.7), "D-AGUA", align=al)

    # --- columna derecha: tablas
    x0 = 300
    y = SH - 58
    S.text(x0, y, "TRANSMITANCIAS TÉRMICAS DE LA ENVOLVENTE", 3.2)
    S.text(x0, y - 5, "λ Y R SEGÚN CAT-EC (CTE) Y FICHAS DE FABRICANTE · Rsi / Rse SEGÚN DA DB-HE/1", 1.6)
    y -= 13
    y, Uf = table(S, x0, y, "FACHADA OESTE · CAT-EC F 3.4 + ENFOSCADO HIDRÓFUGO (DETALLES EN SC-06)", FACHADA, "0,49 W/m²K",
                  "COMPROBACIÓN CAT-EC F 3.4: U = 1/(0,57 + RAT) = 1/(0,57 + 4,18) = 0,21 W/m²K · ISOKORB X80 ALINEADO CON LA LANA (FRENTE DE FORJADO).")
    y, Uc = table(S, x0, y, "CUBIERTA AJARDINADA INVERTIDA DANOSA EXT1 (SC-01 / SC-02 / D5)", CUBIERTA, "0,40 W/m²K")
    y, Us = table(S, x0, y, "SUELO DE PB SOBRE GARAJE NO HABITABLE (D3 / D4)", SUELO, "0,70 W/m²K")
    # huecos
    S.text(x0, y, "HUECOS", 2.4)
    y -= 3.0
    hx = [("CORREDERA ELEVABLE CORTIZO 4600 HI (ESTE)", "VIDRIO 4+4 ACÚSTICO/16 Ar/6 BE", "Uw ≈ 1,1-1,3 (FICHA: DESDE 0,9)"),
          ("OSCILOBATIENTE ITESAL IT-71 RPT (OESTE)", "VIDRIO 4+4/20 Ar/6 BE", "Uw ≈ 1,5 (EN ISO 10077, ESTIMADO)")]
    S.line([(x0, y), (x0 + 138, y)], "D-MARCO")
    for a, b, cc in hx:
        S.text(x0 + 1.5, y - 3.3, a, 1.55); S.text(x0 + 76, y - 3.3, b, 1.55); S.text(x0 + 136.5, y - 3.3, cc, 1.55, "RIGHT")
        y -= 4.6
        S.line([(x0, y), (x0 + 138, y)], "D-MARCO-FINO")
    S.text(x0 + 1.5, y - 3.6, "LÍMITE CTE DB-HE (ZONA C): UH ≤ 2,1 W/m²K · CUMPLE · PERMEABILIDAD AL AIRE CLASE 4", 1.7)
    y -= 6.0
    S.line([(x0, y), (x0 + 138, y)], "D-MARCO")
    # resumen
    y -= 9
    S.text(x0, y, "RESUMEN: UM = %s · UC = %s · UT (SUELO) = %s · UH ≤ 1,5 W/m²K  →  CUMPLE DB-HE 1 (TABLA 3.1.1.a, ZONA C)" %
           (("%.2f" % Uf).replace(".", ","), ("%.2f" % Uc).replace(".", ","), ("%.2f" % Us).replace(".", ",")), 1.9)

    # --- columna derecha extrema: leyenda, pluviales, fuentes
    x1 = 460
    yy = SH - 58
    S.text(x1, yy, "LEYENDA DE MATERIALES", 3.2)
    yb = legend(S, x1, yy - 10)
    yy = yb - 6
    S.text(x1, yy, "EVACUACIÓN DE AGUAS PLUVIALES (DB-HS 5)", 3.2)
    notas = [
        "CUBIERTA +19: PENDIENTE 1,5 % (FICHA DANOGREEN: 1–5 %) HACIA SUMIDEROS JUNTO A LA FACHADA OESTE,",
        "  CAZOLETA DE EPDM + PARAGRAVILLAS; MÍNIMO 2 SUMIDEROS POR PAÑO (REBOSADERO EN PETO).",
        "TERRAZA +16: PENDIENTE 1,5 % BAJO PAVIMENTO FLOTANTE → SUMIDERO SIFÓNICO JUNTO AL BORDE (PUNTO BAJO).",
        "GALERÍAS (1 %) Y BALCONES (1,5 %): PENDIENTE HACIA EL BORDE → CANAL INOX CON REJILLA → SUMIDERO.",
        "PATIO: PENDIENTE 1,5 % → SUMIDERO. LOS SUMIDEROS SE DIBUJAN HASTA EL MANGUETÓN; LA RED NO SE REPRESENTA.",
        "MURO DE SÓTANO: DREN TUBODAN 160 EN GRAVA FILTRANTE → ARQUETA / POZO DE BOMBEO.",
    ]
    for i, s in enumerate(notas):
        S.text(x1, yy - 6 - i * 3.6, s, 1.6)
    yy = yy - 6 - len(notas) * 3.6 - 6
    S.text(x1, yy, "FUENTES · FICHAS TÉCNICAS CONSULTADAS", 3.2)
    fu = [
        "DANOSA · EXT1 CUBIERTA AJARDINADA EXTENSIVA INVERTIDA (DIT 550R/21) · INT1 INTENSIVA · PLT1 SOBRE PLOTS",
        "DANOSA · MUR1 MURO ENCOFRADO A DOS CARAS (DIT 567R/25) · CATÁLOGO DANOGREEN (SUSTRATOS / SEDUM)",
        "PLADUR · TRASDOSADO AUTOPORTANTE 95 (70-35) MW · TECHO T-45 · TABIQUE 100 (70-35) MW · GUÍA DE INSTALACIÓN",
        "SCHÖCK · ISOKORB T TIPO K (VOLADIZOS, X80, H160–250, REI120)",
        "CORTIZO · 4600 HI CORREDERA ELEVABLE RPT (Uw DESDE 0,9, Rw 43 dB, CANALETA DE DRENAJE)",
        "RENSON · LOGGIA, PANELES CORREDEROS DE LAMAS (BASTIDOR 40x70, CARRIL SUPERIOR + GUÍA EN T)",
        "CTE DB-HE 2019 (TABLA 3.1.1.a) · DB-HS 1 Y DB-HS 5 · CATÁLOGO DE ELEMENTOS CONSTRUCTIVOS (CAT-EC)",
    ]
    for i, s in enumerate(fu):
        S.text(x1, yy - 6 - i * 3.6, s, 1.55)
    S.nota("ESQUEMA A 1/100 GENERADO DESDE EL MISMO MODELO QUE LAS SECCIONES 1/20. LÍNEAS DISCONTINUAS: ÁMBITO DE CADA LÁMINA / DETALLE.")
    S.scalebar(SW - 150, 13.0, 100, 5.0, 1.0)
    return S


# =========================================================== SC-06 · FACHADA
JX = 900   # jamba del hueco en la sección horizontal (X a lo largo de la fachada; Y = profundidad, como en la sección)


def planta_fachada():
    """sección horizontal de la fachada oeste a +1,50: encuentro con pilar y jamba de la ventana"""
    P = Model()
    m0, m1 = XW["mono"]; l0, l1 = XW["lp"]; e0, e1 = XW["enf"]; w0, w1 = XW["mw"]; t0, t1 = XW["mont"]
    p1 = XW["pyl"][1]; pm = (t1 + p1) / 2
    xa = -300
    P.rect(xa, m0, JX, m1, "monocapa", "D-CORTE-FINO")
    P.rect(xa, l0, JX, l1, "ladrillo")
    for x in range(-240, JX, 300):                                   # llagas de la fábrica (aparejo a soga)
        P.line([(x, l0), (x, l1)], "D-CORTE-FINO")
    P.rect(xa, e0, JX, e1, "mortero", "D-CORTE-FINO")
    P.rect(xa, w0, JX - 2, w1, "lana", "D-CORTE-FINO")                # aislamiento continuo por delante del pilar
    P.rect(0, w1, 300, w1 + 300, "ha", "D-ESTRUCTURA")              # pilar HA 30x30
    for x in (80, 220):                                              # llaves de atado inox al pilar
        P.line([(x, l0 + 30), (x, w1 + 60)], "D-CORTE-FINO")
        P.rect(x - 6, w1 + 50, x + 6, w1 + 62, "acero", "D-CORTE-FINO")
    # trasdosado Pladur 95 (70-35) MW a ambos lados del pilar, montantes c/400
    for a, b in ((xa, -25), (325, JX - 2)):
        P.rect(a, t0, b, t1, "lana", "D-CORTE-FINO")
        P.rect(a, t1, b, pm, "pyl", "D-CORTE-FINO")
        P.rect(a, pm, b, p1, "pyl", "D-CORTE-FINO")
        for x in [v for v in (b - 36, a + 1, 560) if a <= v <= b - 35]:
            P.rect(x, t0, x + 1, t1, "acero", "D-CORTE-FINO")
            P.rect(x, t0, x + 35, t0 + 1, "acero", "D-CORTE-FINO")
            P.rect(x, t1 - 1, x + 35, t1, "acero", "D-CORTE-FINO")
    # forrado del pilar: Pladur 2x12,5 sobre maestra + cantoneras
    P.rect(-25, w1 + 300, 325, w1 + 312.5, "pyl", "D-CORTE-FINO")
    P.rect(-25, w1 + 312.5, 325, w1 + 325, "pyl", "D-CORTE-FINO")
    P.rect(-25, t0, 0, w1 + 300, "pyl", "D-CORTE-FINO")
    P.rect(300, t0, 325, w1 + 300, "pyl", "D-CORTE-FINO")
    for x in (-25, 325):
        P.circle(x, w1 + 325, 4, "acero", "D-CORTE-FINO")
    # --- jamba: premarco tubular relleno de XPS hasta el aislamiento, cerco y hoja RPT, vidrio
    x0, x1 = 4280, 4350
    P.rect(JX, x0, JX + 30, w0 + 2, "alu", "D-CORTE-FINO")
    P.rect(JX + 2, x0 + 2, JX + 28, w0, "xps", "D-CORTE-FINO")
    for (a, b, c, d) in ((JX + 30, JX + 85, x0, x1), (JX + 85, JX + 155, x0, x1)):
        ym = (c + d) / 2
        P.rect(a, c, b, ym - 9, "alu", "D-CORTE-FINO")
        P.rect(a + 12, ym - 9, b - 12, ym + 9, "neopreno", "D-CORTE-FINO")
        P.rect(a, ym + 9, b, d, "alu", "D-CORTE-FINO")
    yc = (x0 + x1) / 2
    P.rect(JX + 125, yc - 12, 1500, yc - 8, "vidrio", "D-CORTE-FINO")
    P.rect(JX + 125, yc + 8, 1500, yc + 12, "vidrio", "D-CORTE-FINO")
    P.rect(JX + 125, yc - 8, JX + 140, yc + 8, "acero", "D-CORTE-FINO")
    # mocheta exterior revestida + sellados
    P.rect(JX, m0, JX + 15, x0 - 6, "monocapa", "D-CORTE-FINO")
    P.rect(JX, x0 - 6, JX + 38, x0, "sellado", "D-CORTE-FINO")
    P.rect(JX + 85, x1, JX + 91, w0 + 2, "sellado", "D-CORTE-FINO")
    # retorno interior: placa Pladur 15 + guardavivos
    P.rect(JX - 2, w0 + 2, JX + 13, p1, "pyl", "D-CORTE-FINO")
    P.circle(JX + 13, p1, 4, "acero", "D-CORTE-FINO")
    return P


def sc06():
    S = Sheet(7, "SC-06", "FACHADA OESTE · COMPOSICIÓN DEL MURO Y ENCUENTROS · E 1/5",
              "CAT-EC F 3.4 (RE LC SP AT YL) + ENFOSCADO HIDRÓFUGO · DINTEL Y FRENTE DE FORJADO · ALFÉIZAR · ARRANQUE SOBRE VOLADIZO · "
              "SECCIÓN HORIZONTAL POR PILAR Y JAMBA",
              "E 1/5")
    K = 4.0
    L6 = SAT(NP - 1)
    head, sill = L6 + 2300, L6 + 1000
    S.line([(18, 322), (SW - 18, 322)], "D-MARCO-FINO")
    cols = [18 + 268.3 * i for i in range(3)]
    for x in cols[1:]:
        S.line([(x - 4, 330), (x - 4, SH - 48)], "D-MARCO-FINO")
    # ------------------------------------------------ D9 · dintel y frente de forjado
    x0 = cols[0]
    S.panel(x0, x0 + 260, SH - 52, "DETALLE 9", "DINTEL Y FRENTE DE FORJADO",
            ["HOJA PRINCIPAL APOYADA EN EL VOLADIZO · ISOKORB X80 EN EL PLANO DEL AISLAMIENTO"], "E 1/5")
    V = S.view((4120, head - 160, 4640, 15980), x0 + 82, 340, k=K)
    S.label(V, [
        (4150, 15800, "VOLADIZO DE TERRAZA HA e=20 cm"),
        (4232, 15690, "JUNTA ELÁSTICA: FONDO + SELLADO"),
        (4300, 15600, "HOJA PRINCIPAL LP 11,5 (C1)"),
        (4232, 15560, "MONOCAPA e=15 (R1)"),
        (4300, head + 150, "DINTEL CERÁMICO EN U + HA + 2 BARRAS 10"),
        (4250, head + 22, "INTRADÓS MONOCAPA CON MALLA Y GOTERÓN"),
        (4277, head - 4, "SELLADO EXTERIOR SOBRE FONDO DE JUNTA"),
        (4300, head - 30, "CERCO ITESAL IT-71 RPT"),
        (4330, head - 140, "VIDRIO 4+4/20 Ar/6 BAJO EMISIVO"),
    ], "L", x0 + 2, ymin=340, ymax=520, gap=3.4)
    S.label(V, [
        (4420, 15800, "ISOKORB T TIPO K X80"),
        (4600, 15750, "LOSA HA e=30 cm (P5)"),
        (4375, 15640, "CÁMARA 1 cm SIN VENTILAR (SP)"),
        (4420, 15580, "LANA MINERAL 80 NO HIDRÓFILA (B2)"),
        (4600, head + 208, "FALSO TECHO PLADUR T-45"),
        (4495, head + 120, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (4362, head + 80, "ENFOSCADO HIDRÓFUGO 15"),
        (4500, head + 25, "PLACA PLADUR 15 + GUARDAVIVOS"),
        (4340, head + 15, "PREMARCO ALUMINIO RELLENO DE XPS"),
    ], "R", x0 + 262, ymin=340, ymax=520, gap=3.4)
    # ------------------------------------------------ D10 · alféizar
    x0 = cols[1]
    S.panel(x0, x0 + 260, SH - 52, "DETALLE 10", "ALFÉIZAR",
            ["VIERTEAGUAS PTE. 11º (≥ 10º) CON GOTERÓN SOBRE LÁMINA · CERCO EN LA LÍNEA DEL PREMARCO"], "E 1/5")
    V = S.view((4120, sill - 140, 4640, sill + 180), x0 + 82, 420, k=K)
    S.label(V, [
        (4330, sill + 150, "VIDRIO 4+4/20 Ar/6 BE"),
        (4300, sill + 90, "HOJA OSCILOBATIENTE IT-71"),
        (4300, sill + 25, "CERCO CON RPT DE POLIAMIDA"),
        (4277, sill - 27, "SELLADO EXTERIOR"),
        (4200, sill - 44, "VIERTEAGUAS DE PIEDRA ARTIFICIAL 11º"),
        (4205, sill - 71, "GOTERÓN"),
        (4250, sill - 80, "CAMA DE MORTERO"),
        (4232, sill - 120, "MONOCAPA (R1)"),
    ], "L", x0 + 2, ymin=345, ymax=520, gap=3.4)
    S.label(V, [
        (4600, sill - 10, "ALFÉIZAR INTERIOR DE MADERA"),
        (4345, sill + 3, "SELLADO INTERIOR"),
        (4330, sill - 15, "PREMARCO RELLENO DE XPS"),
        (4340, sill - 50, "XPS BAJO EL PREMARCO"),
        (4302, sill - 62, "LÁMINA REMONTADA TRAS EL VIERTEAGUAS"),
        (4300, sill - 110, "HOJA PRINCIPAL LP (ANTEPECHO)"),
        (4420, sill - 100, "LANA MINERAL 80"),
        (4495, sill - 80, "TRASDOSADO PLADUR 95 MW"),
    ], "R", x0 + 262, ymin=345, ymax=520, gap=3.4)
    # ------------------------------------------------ D11 · arranque sobre el voladizo
    x0 = cols[2]
    S.panel(x0, x0 + 260, SH - 52, "DETALLE 11", "ARRANQUE SOBRE EL VOLADIZO",
            ["LÁMINA ANTICAPILARIDAD BAJO LA FÁBRICA · ZÓCALO HIDRÓFUGO 31 cm · REMONTE ≥ 20 cm"], "E 1/5")
    V = S.view((4120, L6 - 320, 4640, L6 + 260), x0 + 82, 380, k=K)
    S.label(V, [
        (4232, L6 + 220, "ZÓCALO DE MORTERO HIDRÓFUGO h=31 cm (> 30 cm)"),
        (4227, L6 + 150, "REMONTE ≥ 20 cm SOBRE EL PAVIMENTO, BAJO EL ZÓCALO"),
        (4160, L6 - 55, "GRES C3 + MORTERO PTE. 1 %"),
        (4160, L6 - 96, "IMPERMEABILIZACIÓN ADHERIDA"),
        (4160, L6 - 220, "VOLADIZO DE GALERÍA HA e=20 cm"),
    ], "L", x0 + 2, ymin=345, ymax=520, gap=3.4)
    S.label(V, [
        (4495, L6 + 200, "TRASDOSADO PLADUR 95 MW"),
        (4420, L6 + 150, "LANA MINERAL 80 (B2)"),
        (4372, L6 + 60, "BARRERA: LÁMINA BAJO LA FÁBRICA, REMONTE 20 cm"),
        (4495, L6 - 98, "CANAL 70 SOBRE BANDA ESTANCA"),
        (4600, L6 - 50, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (4420, L6 - 200, "ISOKORB T TIPO K X80"),
        (4600, L6 - 250, "LOSA HA e=30 cm"),
    ], "R", x0 + 262, ymin=345, ymax=520, gap=3.4)
    # ------------------------------------------------ D12 · sección horizontal
    S.panel(18, 545, 314, "DETALLE 12", "SECCIÓN HORIZONTAL A +1,50: PILAR Y JAMBA DE LA VENTANA",
            ["EL AISLAMIENTO Y LA CÁMARA PASAN CONTINUOS POR DELANTE DEL PILAR · EL PREMARCO AISLADO CIERRA LA CÁMARA EN LA JAMBA"], "E 1/5")
    PM = planta_fachada()
    VP = View(-250, 4150, 1300, 4900, X=S.ox + mm(118), Y=S.oy + mm(70), k=K)
    VP.render(OUT, PM)
    w1 = XW["mw"][1]
    leaders(OUT, VP, [
        (-200, 4232, "MONOCAPA e=15 (R1)"),
        (-130, 4300, "LADRILLO PERFORADO 11,5 (C1)"),
        (-200, 4362, "ENFOSCADO HIDRÓFUGO 15"),
        (-160, 4375, "CÁMARA 1 cm SIN VENTILAR"),
        (-200, 4420, "LANA MINERAL 80 NO HIDRÓFILA"),
        (-200, 4495, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (-25, 4520, "MONTANTE 70 c/40 cm"),
        (80, 4330, "LLAVES DE ATADO INOX AL PILAR"),
        (150, w1 + 150, "PILAR HA 30x30"),
        (150, w1 + 318, "FORRADO PLADUR 2x12,5 + CANTONERA"),
    ], "L", S.ox + mm(22), h=mm(H_TXT), gap=mm(3.6), ymin=S.oy + mm(40), ymax=S.oy + mm(280))
    leaders(OUT, VP, [
        (JX + 7, 4255, "MOCHETA REVESTIDA + SELLADO"),
        (JX + 15, 4330, "PREMARCO RELLENO DE XPS"),
        (JX + 57, 4300, "CERCO IT-71 RPT"),
        (JX + 120, 4290, "HOJA OSCILOBATIENTE"),
        (1200, 4323, "VIDRIO 4+4/20 Ar/6 BE"),
        (JX + 5, 4470, "RETORNO PLADUR 15 + GUARDAVIVOS"),
        (600, 4420, "AISLAMIENTO CONTINUO (SIN PUENTE TÉRMICO)"),
    ], "R", S.ox + mm(545), h=mm(H_TXT), gap=mm(3.6), ymin=S.oy + mm(40), ymax=S.oy + mm(280))
    for x, y, s in ((500, 4175, "EXTERIOR"), (700, 4800, "INTERIOR (VIVIENDA)")):
        X, Y = VP.T(x, y)
        OUT.txt(X, Y, s, mm(2.2), "D-TEXTO", align="MIDDLE")
    # ------------------------------------------------ justificación
    xj = 565
    S.text(xj, 314, "COMPOSICIÓN Y JUSTIFICACIÓN", 3.4)
    y, Uf = table(S, xj, 302, "MURO DE FACHADA OESTE (EXT. → INT.)", FACHADA, "0,49 W/m²K",
                  "CAT-EC F 3.4: U = 1/(0,57 + RAT) = 1/(0,57 + 2,29 + 1,89) = 0,21 W/m²K")
    lin = [
        ("DB-HS 1 · PROTECCIÓN FRENTE A LA HUMEDAD", 2.2),
        ("GRADO DE IMPERMEABILIDAD MÍNIMO EXIGIDO: 3", 1.7),
        ("SOLUCIÓN ADOPTADA: R1 + B2 + C1  →  GI 4 ≥ 3  CUMPLE", 1.7),
        ("  R1  MONOCAPA 15 mm: ADHERENCIA, PERMEABLE AL VAPOR, ARMADO EN PUNTOS SINGULARES", 1.5),
        ("  B2  CÁMARA SIN VENTILAR (SP 10) + AISLANTE NO HIDRÓFILO EN LA CARA INTERIOR DE LA HOJA PRINCIPAL", 1.5),
        ("  C1  HOJA PRINCIPAL DE ESPESOR MEDIO: 1/2 PIE DE LADRILLO PERFORADO", 1.5),
        ("  + ENFOSCADO HIDRÓFUGO INTERMEDIO EN LA CARA INTERIOR DE LA LP (MEJORA)", 1.5),
        ("  CAT-EC: CON AISLANTE HIDRÓFILO EL GI BAJA UN GRADO → LANA HIDROFUGADA", 1.5),
        ("PUNTOS SINGULARES (DB-HS 1, 2.3.3)", 2.2),
        ("  ARRANQUE: BARRERA BAJO LA FÁBRICA, ZÓCALO 31 cm > 30 cm, REMONTE ≥ 20 cm (D11)", 1.5),
        ("  FORJADOS: JUNTA ELÁSTICA BAJO EL VOLADIZO, HOJA PRINCIPAL APOYADA EN EL VOLADIZO (D9)", 1.5),
        ("  PILARES: AISLAMIENTO CONTINUO POR DELANTE + LLAVES DE ATADO (D12)", 1.5),
        ("  HUECOS: PREMARCO AISLADO, SELLADO, VIERTEAGUAS 11º CON GOTERÓN A 37 mm (D9, D10)", 1.5),
        ("OTRAS EXIGENCIAS", 2.2),
        ("  DB-HE: U = %s W/m²K ≤ 0,49 (ZONA C) · ISOKORB X80 EN EL FRENTE DE FORJADO" % ("%.2f" % Uf).replace(".", ","), 1.5),
        ("  DB-HR (CAT-EC F 3.4): RA = 60 dBA [57] · m = 157 kg/m²", 1.5),
        ("  DB-SI: ALTURA > 18 m → AISLANTE EN CÁMARA B-s3,d0 → LANA MINERAL A1", 1.5),
    ]
    y -= 2
    for s, h in lin:
        S.text(xj, y, s, h)
        y -= 3.6 if h < 2 else 4.4
    S.nota("DETALLES A 1/5 DE LA FACHADA OESTE (PLANTA 4ª, IGUAL EN TODAS LAS PLANTAS). SOLUCIONES SEGÚN CAT-EC F 3.4, DB-HS 1 Y CLASES DE CONSTRUCCIÓN 3 (TEMA 2).")
    S.scalebar(SW - 150, 13.0, 5, 0.5, 0.1)
    return S


# ===================================================================== L-03 · RUIDO (DB-HR)
IMGS = []                       # (lámina, ruta relativa a salida/, X0, Y0, X1, Y1) en unidades de modelo
HR_K = 1000.0 / 21.66 / 300.0   # mm de papel por px de las plantas (A2 1/200 -> E 1/300)
HR_COL = [("P", "RECINTO PROTEGIDO", "DORMITORIOS, ESTARES, COMEDORES Y COCINAS ABIERTAS AL ESTAR"),
          ("H", "RECINTO HABITABLE", "BAÑOS, ASEOS, COCINAS CERRADAS"),
          ("C", "ZONA COMÚN (RECINTO HABITABLE)", "ESCALERAS, VESTÍBULOS, COMEDOR, SALA Y GIMNASIO COMUNITARIOS"),
          ("A", "RECINTO DE ACTIVIDAD", "OFICINAS DE PB, SALA POLIVALENTE Y GARAJE"),
          ("I", "RECINTO DE INSTALACIONES", "CUARTOS TÉCNICOS (VER NOTA)"),
          ("N", "RECINTO NO HABITABLE", "TRASTEROS, CÁMARAS, PATINILLOS")]


def swatch(S, x0, y0, x1, y1, rgb):
    h = OUT.msp.add_hatch(dxfattribs={"layer": "D-MARCO-FINO"})
    h.set_solid_fill(color=7, rgb=rgb)
    X0, Y0 = S.P(x0, y0); X1, Y1 = S.P(x1, y1)
    h.paths.add_polyline_path([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], is_closed=True)
    OUT._reg(h)
    S.rect(x0, y0, x1, y1, "D-MARCO-FINO")


def hr_plan(S, meta, key, x, ytop, titulo):
    """coloca la planta coloreada (imagen) con su título; devuelve (x0, ytop, k) para etiquetar"""
    m = meta[key]
    w, h = m["w"] * HR_K, m["h"] * HR_K
    X0, Y0 = S.P(x, ytop - h); X1, Y1 = S.P(x + w, ytop)
    IMGS.append((S.code, "img/" + m["file"], X0, Y0, X1, Y1, m["w"], m["h"]))
    S.rect(x, ytop - h, x + w, ytop, "D-MARCO-FINO")
    S.text(x, ytop + 2.5, titulo, 2.2)
    for px, py, s in m["notes"]:
        S.text(x + px * HR_K, ytop - py * HR_K, s, 1.3, "MIDDLE")
    return (x, ytop)


def hr_tag(S, org, px, py, code, dx=0.0, dy=0.0, val=None, vpos=None):
    x0, yt = org
    x, y = x0 + px * HR_K, yt - py * HR_K
    xt, yt2 = x + dx, y + dy
    if dx or dy:
        S.line([(x, y), (xt, yt2)], "D-COTA" if "D-COTA" in [l.dxf.name for l in OUT.doc.layers] else "D-MARCO-FINO")
    n = 16
    S.line([(xt + 2.3 * math.cos(2 * math.pi * i / n), yt2 + 2.3 * math.sin(2 * math.pi * i / n)) for i in range(n)],
           "D-MARCO", close=True)
    hh = OUT.msp.add_hatch(dxfattribs={"layer": "D-MARCO-FINO"})
    hh.set_solid_fill(color=7, rgb=(255, 255, 255))
    hh.paths.add_polyline_path([S.P(xt + 2.3 * math.cos(2 * math.pi * i / n), yt2 + 2.3 * math.sin(2 * math.pi * i / n))
                                for i in range(n)], is_closed=True)
    OUT._reg(hh)
    S.text(xt, yt2 - 0.75, code, 1.5, "CENTER")
    if val:                                   # exigencia del elemento, junto a la etiqueta
        if vpos == "B":                       # debajo del círculo
            for i, l_ in enumerate(val.split("|")):
                S.text(xt, yt2 - 5.6 - i * 2.2, l_, 1.3, "CENTER")
            return
        sd = 1 if (vpos == "R" or (vpos is None and dx >= 0)) else -1
        for i, l_ in enumerate(val.split("|")):
            S.text(xt + sd * 3.2, yt2 + 0.4 - i * 2.2, l_, 1.3, "LEFT" if sd > 0 else "RIGHT")


def hr_table(S, x, y, cols, rows, head, rh=4.2, hs=1.45):
    ls = hs * 1.75
    """tabla genérica: cols = anchos (mm); devuelve y final"""
    W = sum(cols)
    S.fill(x, y - rh - 0.6, x + W, y)
    S.line([(x, y), (x + W, y)], "D-MARCO")
    xx = x
    for w, t in zip(cols, head):
        S.text(xx + 1.2, y - rh + 1.1, t, hs + 0.15)
        xx += w
    y -= rh + 0.6
    S.line([(x, y), (x + W, y)], "D-MARCO-FINO")
    for r in rows:
        nl = max(len(c) if isinstance(c, list) else 1 for c in r)
        xx = x
        for w, c in zip(cols, r):
            for i, l_ in enumerate(c if isinstance(c, list) else [c]):
                S.text(xx + 1.2, y - rh + 1.2 - i * ls, l_, hs)
            xx += w
        y -= rh + (nl - 1) * ls
        S.line([(x, y), (x + W, y)], "D-MARCO-FINO")
    xx = x
    S.line([(x, y), (x, y + 0)], "D-MARCO-FINO")
    return y


def sc_hr():
    import json
    from ac_plantas import COL
    meta = json.load(open(os.path.join(HERE, "salida", "img", "HR_meta.json")))
    S = Sheet(1, "L-03", "PROTECCIÓN FRENTE AL RUIDO · DB-HR · PLANTAS E 1/300",
              "CLASIFICACIÓN DE RECINTOS (CTE DB-HR, ANEJO A), EXIGENCIAS DE AISLAMIENTO ACÚSTICO (APDO. 2.1) Y SOLUCIONES "
              "CONSTRUCTIVAS ADOPTADAS EN CADA ELEMENTO DE SEPARACIÓN",
              "E 1/300 · A1", hoja="LÁMINA 3 / 3", serie="PROTECCIÓN FRENTE AL RUIDO")
    # ---- fila 1: sótano, PB, P1, P2, P3
    yt1, gap = 541.0, 4.0
    org = {}
    x = 14.0
    for key in ["01", "02", "03", "04", "05"]:
        F = __import__("ac_plantas").FLOORS[key]
        org[key] = hr_plan(S, meta, key, x, yt1, "%s · %s" % (F["name"], F["lvl"]))
        x += meta[key]["w"] * HR_K + gap
    xr = x + 6
    # ---- fila 2: P4..P7
    yt2 = yt1 - max(meta[k]["h"] for k in ["02", "03"]) * HR_K - 12
    x = 14.0
    for key in ["06", "07", "08", "09"]:
        F = __import__("ac_plantas").FLOORS[key]
        org[key] = hr_plan(S, meta, key, x, yt2, "%s · %s" % (F["name"], F["lvl"]))
        x += meta[key]["w"] * HR_K + gap
    xs = x + 6
    ybot2 = yt2 - meta["06"]["h"] * HR_K
    # ---- códigos de elementos en la planta segunda (tipo)
    o = org["04"]
    EXI = {"S1": "DnT,A ≥ 50 dBA", "S2": "D2m,nT,Atr ≥ 37|PUERTA RA ≥ 30", "T1": "RA ≥ 33 dBA",
           "F1": "D2m,nT,Atr ≥ 37", "H1": "CONJUNTO ≥ 37", "H2": "CONJUNTO ≥ 37",
           "R1": "DnT,A ≥ 50|L'nT,w ≤ 65", "R2": "DnT,A ≥ 55|L'nT,w ≤ 60"}
    for px, py, c, dx, dy, vp in [(140, 557, "S1", -9, 6, None), (218, 700, "S2", 8, 4, "R"), (180, 690, "T1", 0, 0, "B"),
                                  (68, 640, "F1", -10, 0, "B"), (553, 700, "F1", 10, 0, None), (553, 760, "H1", 10, -4, None),
                                  (450, 1210, "S1", 0, 0, None), (300, 430, "R1", 0, 0, None), (405, 640, "H2", -8, 0, None)]:
        hr_tag(S, o, px, py, c, dx, dy, EXI.get(c), vp)
    o = org["02"]
    hr_tag(S, o, 1520 - 1080, 1050 - 300 + 40, "R2", val=EXI["R2"])
    o = org["07"]
    hr_tag(S, o, 1640 - 1100, 1400 - 300 + 40, "R2", val=EXI["R2"])
    # ---- leyenda de recintos (columna derecha fila 1)
    y = yt1 + 2.5
    S.text(xr, y, "TIPOS DE RECINTO · DB-HR ANEJO A", 2.6)
    y -= 8
    for c, t, d in HR_COL:
        swatch(S, xr, y - 2.2, xr + 12, y + 3.2, COL[c])
        S.text(xr + 15, y + 0.6, t, 1.9)
        S.text(xr + 15, y - 2.4, d, 1.3)
        y -= 9.0
    S.rect(xr, y - 2.2, xr + 12, y + 3.2, "D-MARCO-FINO")
    S.text(xr + 15, y + 0.6, "ESPACIO EXTERIOR", 1.9)
    S.text(xr + 15, y - 2.4, "GALERÍAS ABIERTAS, TERRAZAS, PATIOS (NO SON RECINTOS)", 1.3)
    y -= 12
    S.text(xr, y, "CRITERIOS", 2.2)
    y -= 5
    for l_ in ["· VIVIENDA SOCIAL: CADA VIVIENDA ES UNA UNIDAD DE USO. LAS OFICINAS",
               "  DE PB (OTRO USO), LA SALA POLIVALENTE Y EL GARAJE DE RESIDENTES",
               "  SON RECINTOS DE ACTIVIDAD (CRITERIO DEL LADO DE LA SEGURIDAD).",
               "· PB ABIERTA AL RECORRIDO PÚBLICO: EL FORJADO DE P1 SOBRE EL",
               "  PASAJE ES SUELO EN CONTACTO CON EL AIRE EXTERIOR (D2m,nT,Atr).",
               "· GALERÍAS DE ACCESO ABIERTAS = ESPACIO EXTERIOR: LA PARED",
               "  VIVIENDA-GALERÍA ES FACHADA (F1) CON PUERTA DE ENTRADA.",
               "· COMEDOR, SALA COMÚN Y GIMNASIO: ZONA COMÚN HABITABLE",
               "  (GIMNASIO DE P5: SE AÍSLA COMO ACTIVIDAD, R2 EN SUELO Y TECHO).",
               "· INSTALACIONES: EL PROYECTO NO GRAFÍA CUARTOS TÉCNICOS;",
               "  SE PREVÉN EN SÓTANO JUNTO AL NÚCLEO (DnT,A ≥ 55 dBA).",
               "· ASCENSOR SIN CUARTO DE MÁQUINAS: HUECO DE HA, MÁQUINA",
               "  SOBRE APOYOS ELÁSTICOS; NO COLINDA CON DORMITORIOS."]:
        S.text(xr, y, l_, 1.35)
        y -= 3.1
    y -= 4
    S.text(xr, y, "CÓDIGOS DE ELEMENTOS (PLANTA SEGUNDA)", 2.2)
    y -= 5
    for c, d in [("F1", "FACHADA CAT-EC F 3.4"), ("H1", "HUECO EXTERIOR CORTIZO 4600 HI"),
                 ("H2", "HUECO A GALERÍA ITESAL IT-71"),
                 ("S1", "SEPARACIÓN ENTRE VIVIENDAS"), ("S2", "FACHADA A GALERÍA + PUERTA"),
                 ("T1", "TABIQUERÍA INTERIOR"), ("R1", "FORJADO ENTRE VIVIENDAS"),
                 ("R2", "FORJADO SOBRE ACTIVIDAD"), ("R3", "FORJADO SOBRE EL PASAJE")]:
        S.text(xr, y, c, 1.6)
        S.text(xr + 8, y, d, 1.4)
        y -= 3.4
    # ---- soluciones (fila 2 a la derecha)
    xS, yS = xs, yt2 + 2.5
    S.text(xS, yS, "SOLUCIONES CONSTRUCTIVAS · VALORES DE ENSAYO DEL FABRICANTE Y DEL CTE", 2.6)
    cols = [12, 196, 46, 50]
    rows = [
        ["F1", ["MONOCAPA 15 + LP 115 + ENFOSCADO 15 + CÁMARA 10 + MW 80 + PLADUR 95 (70-35) MW",
                "CAT-EC F 3.4 (RE LC SP AT YL) · m = 157 kg/m²"], "RA = 60 dBA", "CAT-EC"],
        ["H1", ["EXTERIOR: CORTIZO 4600 HI CORREDERA ELEVABLE, VIDRIO 4+4 ACÚSTICO/16 Ar/6 BE",
                "(CONFIG. DE ENSAYO). CON VIDRIO ESTÁNDAR CAT-EC: RA,tr 27 − 3 (TAMAÑO) = 24 → NO CUMPLE"],
         ["Rw = 43 dB", "RA,tr ≈ 36 (**)"], "FICHA CORTIZO"],
        ["H2", ["A GALERÍA: ITESAL IT-71 OSCILOBATIENTE RPT, VIDRIO 4+4/20 Ar/6 BE,",
                "DOS JUNTAS DE ESTANQUIDAD, CLASE DE AIRE ≥ 3 · VENTANA ≤ 2,7 m²"], "RA,tr = 30 dBA", "CAT-EC 4.3.2"],
        ["S1", ["PLADUR 146 (48-35 + e + 48-35) 2MW · 4 x 12,5 · DOBLE ESTRUCTURA",
                "ARRIOSTRADA SOLO EN EL CANTO · BANDA ELÁSTICA EN SUELO Y TECHO"], "RA = 62,8 dBA", "PLADUR · P. 08"],
        ["S2", ["FACHADA F1 HACIA LA GALERÍA ABIERTA (ESPACIO EXTERIOR) + PUERTA DE",
                "ENTRADA ACÚSTICA CON BURLETE PERIMETRAL Y CIERRE AUTOMÁTICO INFERIOR"], ["RA = 60 dBA", "PUERTA RA ≥ 30"], "CAT-EC"],
        ["T1", ["PLADUR 100 (70-35) MW · 1 x 15 + 70 + 1 x 15 · ENTRE ESTANCIAS (COMO EN LA SECCIÓN)"],
         "RA = 46,9 dBA", "PLADUR · TAB. M"],
        ["R1", ["LOSA HA 30 cm (750 kg/m²) + IMPACTODAN 10 + MORTERO 75 + GRES 10 (SUELO FLOTANTE)",
                "+ FALSO TECHO PLADUR T-45 1 x 15 + LANA MINERAL 40 (COMO EN LA SECCIÓN)"],
         ["RA ≈ 66 dBA", "Ln,w ≈ 63 − 19 = 44 dB"], "CTE · DANOSA"],
        ["R2", ["R1 EN EL FORJADO DE P1 SOBRE LAS OFICINAS DE PB Y EN EL SUELO Y EL TECHO",
                "DEL GIMNASIO COMUNITARIO DE P5 (RECINTO DE ACTIVIDAD ↔ VIVIENDAS)"], ["RA ≈ 66 dBA ≥ 55", "Ln,w ≈ 44 dB ≤ 60"], "CTE · DANOSA"],
        ["R3", ["R1 + TECHO EXTERIOR DEL PASAJE: LANA DE ROCA 100 (A1) + PLACA DE CEMENTO PARA",
                "EXTERIOR SOBRE PERFILERÍA GALVANIZADA (DB-HE: U ≈ 0,28 ≤ 0,49 W/m²K)"], ["RA ≥ 66 dBA", "SIN HUECOS"], "CAT-EC · DB-HE"],
    ]
    yy = hr_table(S, xS, yS - 4, cols, rows, ["", "COMPOSICIÓN", "AISLAMIENTO", "FUENTE"], rh=5.6, hs=1.9)
    S.text(xS, yy - 5, "RA: ÍNDICE GLOBAL DE REDUCCIÓN ACÚSTICA (dBA). LOSA POR LEY DE MASAS (DB-HR): RA = 37,5 log m − 42 ; Ln,w = 164 − 35 log m;", 1.7)
    S.text(xS, yy - 9, "EL SUELO FLOTANTE IMPACTODAN 10 RESTA ΔLw = 19 dB (FICHA DANOSA). LA COMPROBACIÓN IN SITU (DnT,A, L'nT,w) SE HACE CON LA", 1.7)
    S.text(xS, yy - 13, "OPCIÓN GENERAL (UNE-EN 12354, HERRAMIENTA OFICIAL DEL CTE), CONSIDERANDO LAS TRANSMISIONES POR FLANCOS.", 1.7)
    # ---- franja inferior: exigencias
    yE = ybot2 - 9
    S.line([(14, yE + 5), (SW - 14, yE + 5)], "D-MARCO-FINO")
    S.text(14, yE, "EXIGENCIAS DE AISLAMIENTO ACÚSTICO · DB-HR 2.1 · JUSTIFICACIÓN", 2.6)
    cols = [78, 44, 30, 64, 78, 50, 40, 26]
    rows = [
        ["PROTEGIDO ↔ OTRA VIVIENDA (MISMA PLANTA)", "DnT,A ≥ 50 dBA", "NO EXIGIDO", "S1", "RA 62,8 dBA (> 50 + MARGEN FLANCOS)", "", "", "CUMPLE"],
        ["PROTEGIDO ↔ VIVIENDA SUPERIOR / INFERIOR", "DnT,A ≥ 50 dBA", "L'nT,w ≤ 65 dB", "R1", "RA ≈ 66 dBA · Ln,w ≈ 44 dB", "", "", "CUMPLE"],
        ["PROTEGIDO ↔ ZONA COMÚN CERRADA (ESCALERA, SALAS)", "DnT,A ≥ 50 dBA (*)", "L'nT,w ≤ 65 dB", "S1", "PUERTA RA ≥ 30 · MURO RA 62,8 ≥ 50", "", "", "CUMPLE"],
        ["PROTEGIDO ↔ ACTIVIDAD (OFICINAS PB, GIMNASIO P5)", "DnT,A ≥ 55 dBA", "L'nT,w ≤ 60 dB", "R2", "RA ≈ 66 dBA · Ln,w ≈ 44 dB", "", "", "CUMPLE"],
        ["PROTEGIDO ↔ INSTALACIONES", "DnT,A ≥ 55 dBA", "L'nT,w ≤ 60 dB", "-", "SIN COLINDANCIA (NOTA)", "", "", "-"],
        ["HABITABLE ↔ OTRA VIVIENDA / ZONA COMÚN", "DnT,A ≥ 45 dBA (*)", "NO EXIGIDO", "S1", "PUERTA RA ≥ 20 · MURO RA ≥ 50", "", "", "CUMPLE"],
        ["TABIQUERÍA DE LA MISMA VIVIENDA", "RA ≥ 33 dBA", "NO EXIGIDO", "T1", "RA 46,9 dBA", "", "", "CUMPLE"],
        ["FACHADA EXTERIOR (Ld 70 SUPUESTO)", "D2m,nT,Atr ≥ 37 / 32", "NO EXIGIDO", "F1 + H1", "≈ 40 dBA (60 % HUECO) (**)", "", "", "CUMPLE"],
        ["FACHADA A LA GALERÍA ABIERTA", "D2m,nT,Atr ≥ 37 / 32", "NO EXIGIDO", "S2 + H2", "≈ 40 dBA (16 % HUECO) (**)", "", "", "CUMPLE"],
        ["SUELO DE P1 SOBRE EL PASAJE PÚBLICO DE PB", "D2m,nT,Atr ≥ 37", "NO EXIGIDO", "R3", "RA ≥ 66 dBA (SIN HUECOS)", "", "", "CUMPLE"],
        ["ZONAS COMUNES CERRADAS (COMEDOR, SALA, GIMNASIO)", "A ≥ 0,2 m²/m³", "NO EXIGIDO", "TECHO", "PLADUR FONOABSORBENTE PERFORADO", "", "", "CUMPLE"],
    ]
    rows = [[r[0], r[1], r[2], r[3], r[4], r[7]] for r in rows]
    cols = [128, 58, 44, 26, 104, 24]
    hr_table(S, 14, yE - 4, cols, rows,
             ["RECINTOS (EMISOR ↔ RECEPTOR)", "RUIDO AÉREO", "RUIDO IMPACTO", "ELEM.", "SOLUCIÓN / VALOR", ""],
             rh=5.0, hs=1.8)
    xn = 14 + sum(cols) + 10
    for i, l_ in enumerate([
            "(*) CON PUERTA: RA ≥ 30 dBA PUERTA Y ≥ 50 MURO (PROTEGIDO); ≥ 20 / ≥ 50 (HABITABLE).",
            "Ld (RUIDO DÍA): PARCELA JUNTO AL PTS, EN LA AVDA. DE LA ILUSTRACIÓN (VÍA",
            "    PRINCIPAL). SIN DATO DEL MAPA DE RUIDO POR CALLE SE ADOPTA 70 dBA PARA",
            "    TODAS LAS FACHADAS → TABLA 2.1: DORMITORIOS 37, ESTANCIAS 32 dBA.",
            "(**) R'A,tr = −10 log Σ (Si/S)·10^(−Ri/10) ; D2m,nT,Atr = R'A,tr + 10 log(V / 3S)",
            "    EXTERIOR: CIEGO RA,tr ≈ 55 (40 %), HUECO 36 (60 %) → 38,2 + 1,8 = 40 ≥ 37",
            "    GALERÍA: CIEGO 55 (84 %), HUECO 30 (16 %) → 37,9 + 1,8 = 39,7 ≥ 37",
            "    (ESTANCIA TIPO V ≈ 45 m³, S ≈ 10 m²; HUECO 4600 HI: Rw + Ctr − 3 POR TAMAÑO)",
            "ENCUENTROS: TABIQUES SOBRE BANDA ELÁSTICA, SUELO FLOTANTE INTERRUMPIDO",
            "    ENTRE VIVIENDAS, CAJAS NO ENFRENTADAS, PASOS DE INSTALACIONES SELLADOS."]):
        S.text(xn, yE - 7 - i * 4.4, l_, 1.75)
    # ---- texto explicativo de la zonificación acústica
    xp = SW - 14 - 178
    S.text(xp, yE, "Zonificación y aislamiento acústico", 3.4, serif=True)
    S.parrafo(xp, yE - 8, (
        "El edificio se ordena acústicamente por unidades de uso: cada vivienda es una unidad independiente y, dentro de ella, "
        "se distinguen los recintos protegidos (dormitorios y estar-comedor) de los habitables (cocina, baño, pasillo). Las oficinas "
        "de planta baja, el gimnasio comunitario y el garaje son recintos de actividad, y por eso los forjados que las separan de las "
        "viviendas se refuerzan (R2: DnT,A ≥ 55 dBA).\n"
        "Las galerías de acceso son abiertas, así que se consideran espacio exterior: la pared de cada vivienda hacia la galería "
        "trabaja como una fachada más (S2), con la masa del ladrillo, un trasdosado autoportante de placa de yeso laminado con lana "
        "mineral y una puerta de entrada acústica con burlete. Los huecos, que son el punto débil, llevan carpintería de aluminio con "
        "rotura de puente térmico, doble junta y vidrio laminado acústico.\n"
        "Entre viviendas se coloca una doble estructura Pladur arriostrada solo en el canto, con doble placa por cara y lana mineral "
        "en las dos cámaras (RA 62,8 dBA). Los forjados funcionan como suelo flotante: lámina anti-impacto, mortero y gres sobre la "
        "losa, y debajo un falso techo de placa con lana mineral, lo que reduce el ruido aéreo y el de impacto entre plantas.\n"
        "Los encuentros se resuelven con bandas elásticas bajo los tabiques, el suelo flotante se interrumpe entre viviendas, las "
        "cajas de mecanismos no se enfrentan y los pasos de instalaciones se sellan, para limitar la transmisión por flancos."),
        h=2.4, ancho=176.0)
    S.nota("PLANTAS DEL PROYECTO (LÁMINAS 01-09, E 1/200) REDUCIDAS A E 1/300 Y COLOREADAS POR TIPO DE RECINTO. "
           "VALORES DE PLADUR, CORTIZO, DANOSA Y CAT-EC. Ld 70 dBA A CONFIRMAR EN EL MAPA ESTRATÉGICO DE RUIDO DE GRANADA.")
    S.scalebar(SW - 150, 13.0, 300, 20, 5)
    return S



# =========================================================== L-02b · VERSIÓN B
# Sección completa del edificio (clave) + fragmentos 1:20 enmarcados (A…F),
# al modo de la sección B-B' de referencia, en un único A1 alargado.
def frag(S, letra, titulo, sub, c, px0, px1, ytop, left, right, ybot=30.0, xd=None, h=1.45):
    yl = S.panel(px0, px1, ytop, letra, titulo, [sub], "E 1/20")
    w, hh = (c[2] - c[0]) / 20.0, (c[3] - c[1]) / 20.0
    if xd is None:
        xd = (px0 + px1 - w) / 2.0
    yd = max(ybot + 4.0, (yl - 4.0 + ybot - hh) / 2.0)
    V = S.view(c, xd, yd)
    if left:
        S.label(V, left, "L", px0, ymin=ybot, ymax=yl - 2, h=h, gap=3.3, step=30.0)
    if right:
        S.label(V, right, "R", px1, ymin=ybot, ymax=yl - 2, h=h, gap=3.3, step=30.0)
    return V


FRAGS = {
    "A": (1950, 15650, 5000, 19750),
    "B": (10700, 15650, 13650, 19750),
    "C": (1950, 9550, 5000, 13450),
    "D": (1900, -560, 5000, 4200),
    "E": (10050, -560, 13650, 4200),
    "F": (9900, -5050, 12900, -650),
}


def sc02b():
    S = Sheet(10, "L-02b", "SECCIÓN CONSTRUCTIVA A-A' · EDIFICIO COMPLETO Y FRAGMENTOS E 1/20",
              "VERSIÓN B · SECCIÓN A-A' DEL PROYECTO (E 1/200) CON LA SITUACIÓN DE CADA FRAGMENTO · FRAGMENTOS A–F DIBUJADOS A E 1/20",
              "E 1/200 · E 1/20 · A1 ALARGADO", W=WL, hoja="VERSIÓN B")
    L6, L7_ = SAT(NP - 1), SAT(NP)
    # ---------------------------------------------------------------- clave: sección A-A' del proyecto (E 1/200)
    S.panel(16, 296, SH - 52, "A-A'", "SECCIÓN DEL PROYECTO",
            ["SECCIÓN A-A' DEL EJERCICIO 2 (LÁMINA 11) · RECUADROS A–F: FRAGMENTOS DIBUJADOS A E 1/20"], "E 1/200")
    # recorte de la lámina 11 (A2 a 1/200): unidades de 594/1300 mm, origen (370, 205), 615 x 325 unidades
    U = 594.0 / 1300.0
    kx0, ktop = 16.0, SH - 70.0
    kw, kh = 615 * U, 325 * U
    X0, Y0 = S.P(kx0, ktop - kh); X1, Y1 = S.P(kx0 + kw, ktop)
    IMGS.append((S.code, "img/SEC_AA_200.png", X0, Y0, X1, Y1, 5533, 2923))
    S.rect(kx0, ktop - kh, kx0 + kw, ktop, "D-MARCO-FINO")
    # modelo (mm) -> píxeles del recorte a 300 ppp de la lámina 11 (bloque cortado, en espejo: el oeste queda a la derecha)
    def px(xm):
        pts = [(1650, 815), (2220, 790), (4240, 600), (11411, 190), (13250, 70), (13950, 45)]
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if xm <= a1 or (a1, b1) == pts[-1]:
                return b0 + (xm - a0) * (b1 - b0) / (a1 - a0)
    def py(ym):
        pts = [(-5100, 1770), (-4000, 1745), (0, 1490), (4000, 1275), (ROOF, 385), (PT + 400, 300)]
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if ym <= a1 or (a1, b1) == pts[-1]:
                return b0 + (ym - a0) * (b1 - b0) / (a1 - a0)
    def K(xm, ym):
        ux, uy = 370 + px(xm) / 5.4, 200 + py(ym) / 5.4
        return kx0 + (ux - 370) * U, ktop - (uy - 205) * U
    for L_, (x0, y0, x1, y1) in FRAGS.items():
        (ax, ay), (bx, by) = K(x0, y0), K(x1, y1)
        xa, xb_ = min(ax, bx), max(ax, bx)
        S.rect(xa, ay, xb_, by, "D-MARCO")
        west = x0 < 7000
        S.text(xb_ + 1.2 if west else xa - 1.2, (ay + by) / 2 - 1.2, L_, 3.0, "LEFT" if west else "RIGHT")
    S.text(kx0 + 2, ktop - kh - 5, "SECCIÓN CONSTRUCTIVA: BLOQUE CORTADO (SÓTANO + PB + 5 PLANTAS + CUBIERTA AJARDINADA)", 1.6)
    S.text(kx0 + 2, ktop - kh - 8.5, "OESTE (GALERÍA Y TERRAZA COMUNITARIA) A LA DERECHA · ESTE (BALCONES Y PIEL MÓVIL) A LA IZQUIERDA", 1.6)
    idx = [("A", "CUBIERTA AJARDINADA Y TERRAZA P5 · FACHADA OESTE"),
           ("B", "CUBIERTA AJARDINADA, ALERO Y BALCÓN P5 · FACHADA ESTE"),
           ("C", "PLANTA TIPO (P3–P4) · GALERÍA Y FACHADA OESTE"),
           ("D", "PLANTA BAJA · PATIO Y ARRANQUE OESTE"),
           ("E", "PLANTA BAJA · ARRANQUE ESTE Y ACERA"),
           ("F", "SÓTANO · MURO, SOLERA Y CIMENTACIÓN")]
    yy = ktop - kh - 22
    S.text(22, yy, "FRAGMENTOS DIBUJADOS A E 1/20", 2.2)
    for i, (L_, s_) in enumerate(idx):
        S.text(24, yy - 6 - i * 4.2, L_, 2.0)
        S.text(31, yy - 6 - i * 4.2, s_, 1.5)
    yy -= 36
    for i, s_ in enumerate(["NIVELES: SÓTANO -4,00 · PB ±0,00 · P1 +4,00 · P2 +7,00 · P3 +10,00 · P4 +13,00 · P5 +16,00",
                            "CUBIERTA AJARDINADA +19,00 (CORONACIÓN DE PETOS +19,60) · ZAPATA -4,90",
                            "PLANTAS 1ª A 4ª IGUALES: EL FRAGMENTO C REPRESENTA LA PLANTA TIPO.",
                            "TRANSMITANCIAS, LEYENDA Y COMPROBACIONES: VER L-02."]):
        S.text(22, yy - i * 3.6, s_, 1.45)
    # separadores de paneles
    cols = [(304, 589), (596, 881), (888, 1173)]
    for xs in (300, 592.5, 884.5):
        S.line([(xs, 30), (xs, SH - 46)], "D-MARCO-FINO")
    S.line([(304, 318), (1173, 318)], "D-MARCO-FINO")
    yt, yb = SH - 52, 310
    # ---------------------------------------------------------------- A
    (a0, a1), (b0, b1), (c0, c1) = cols
    frag(S, "A", "CUBIERTA Y TERRAZA P5 · OESTE", "PETO, REBOSADERO, TERRAZA COMUNITARIA AJARDINADA SOBRE VOLADIZO CON ISOKORB",
         FRAGS["A"], a0, a1, yt, [
        (4300, PT + 15, "ALBARDILLA DE ALUMINIO CON GOTERÓN SOBRE XPS"),
        (4400, 19298, "REBOSADERO PVC Φ75, PTE. 3 %, VUELO 6 cm"),
        (4300, ROOF + 120, "HOJA PRINCIPAL LP 11,5 HASTA CORONACIÓN"),
        (4330, ROOF - 250, "LLAVES DE ATADO INOX A LA LOSA"),
        (4232, L7_ + 2300, "MONOCAPA e=15 mm (R1)"),
        (4300, L7_ + 2100, "HOJA PRINCIPAL LADRILLO PERFORADO 11,5 (C1)"),
        (4236, SUBS_TOP + 236, "REMONTE LÁMINA ANTIRRAÍCES 20 cm + PERFIL"),
        (3800, L7_ + 200, "SUSTRATO DANOGREEN 25-33 cm + DANODREN"),
        (XP0 - 15, TER + 1078, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, TER + 600, "BARANDILLA DE ACERO ANCLADA AL CANTO"),
        (XP0 - 4, TER - 60, "PERFIL DE BORDE EN Z CON GOTERÓN"),
        (3000, TER - 10, "BALDOSA 60x60x2 SOBRE PLOTS"),
        (SUM_T - 60, fp(SUM_T) + 17, "SUMIDERO SIFÓNICO CON CAZOLETA EPDM"),
        (2900, fp(2900) + 4, "BICAPA ANTIRRAÍCES + GEOTEXTIL"),
        (3100, t7 + 12, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (3000, L7_ - 200, "VOLADIZO HA e=20 cm"),
        (SUM_T - 44, L7_ - 380, "MANGUETÓN DEL SUMIDERO"),
    ], [
        (4700, PT - 95, "REMATE: PERFIL + SELLADO (≥ 20 cm)"),
        (4600, fpr(4600) + 215, "SEDUM + SUSTRATO 60"),
        (4600, fpr(4600) + 62, "XPS DANOPREN TR 100"),
        (4600, fpr(4600) + 4, "BICAPA ANTIRRAÍCES"),
        (4700, ROOF - 250, "LOSA HA-30 e=30 cm"),
        (4362, L7_ + 1900, "ENFOSCADO HIDRÓFUGO 15"),
        (4375, L7_ + 1700, "CÁMARA 1 cm SIN VENTILAR"),
        (4420, L7_ + 1500, "LANA MINERAL 80 (B2)"),
        (4495, L7_ + 1300, "PLADUR 95 (70-35) MW"),
        (4700, L7_ - 50, "GRES + MORTERO + IMPACTODAN"),
        (4420, L7_ - 200, "ISOKORB T TIPO K X80"),
    ], xd=a0 + 85, ybot=322)
    # ---------------------------------------------------------------- B
    xb = 11000
    frag(S, "B", "CUBIERTA Y BALCÓN P5 · ESTE", "CUBIERTA INVERTIDA DANOSA EXT1, PETO, ALERO CON ISOKORB, CORREDERA Y PIEL MÓVIL",
         FRAGS["B"], b0, b1, yt, [
        (xb, fpr(xb) + 215, "SEDUM + SUSTRATO DANOGREEN TERRA 60"),
        (xb, fpr(xb) + 126, "DANODREN R-20 ENTRE GEOTEXTILES"),
        (xb, fpr(xb) + 62, "XPS DANOPREN TR e=100 mm"),
        (xb, fpr(xb) + 4, "BICAPA GLASDAN 40 + ESTERDAN 50 JARDÍN"),
        (xb, (RT + fpr(xb)) / 2, "HORMIGÓN ALIGERADO PTE. 1,5 %"),
        (xb, ROOF - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (xb, L7_ + 2508, "FALSO TECHO PLADUR T-45 + MW 40"),
        (11203, L7_ + 2460, "CAPIALZADO AISLADO + PLADUR"),
        (11371, L7_ + 1300, "CORREDERA CORTIZO 4600 HI RPT"),
        (xb, L7_ - 50, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (xb, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
    ], [
        (13200, PT + 15, "ALBARDILLA DE ALUMINIO"),
        (13291, ROOF + 120, "PETO HA 15 + XPS 40 + CHAPA"),
        (13085, fpr(13085) + 15, "CHAFLÁN + JUNTA EPS 12"),
        (11340, RT - 100, "ISOKORB T TIPO K (ALERO)"),
        (13254, L7_ + 2740, "MÉNSULA + CARRIL SUPERIOR"),
        (13335, L7_ + 1700, "CELOSÍA CORREDERA DE CEDRO"),
        (13240, L7_ + 1008, "PASAMANOS A +1,10 m"),
        (12950, L7_ - 20, "CANAL INOX CON REJILLA"),
        (13335, L7_ - 124, "GUÍA INFERIOR EN T"),
        (12300, L7_ - 230, "BALCÓN HA 20 · PTE. 1,5 %"),
    ], xd=b0 + 70, ybot=322)
    # ---------------------------------------------------------------- C · planta tipo
    Lb, Lt = SAT(3), SAT(4)
    frag(S, "C", "PLANTA TIPO · GALERÍA OESTE", "FORJADOS P3 Y P4, VENTANA, VOLADIZO DE GALERÍA CON ISOKORB · P1–P4 IGUALES",
         FRAGS["C"], c0, c1, yt, [
        (XP0 - 15, Lb + 1028, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, Lb + 600, "BARANDILLA ANCLADA AL CANTO"),
        (XP0 + 100, Lt - 65, "CANAL INOX CON REJILLA (PTE. 1 %)"),
        (3300, Lt - 46, "GRES C3 + MORTERO PTE. 1 %"),
        (3300, Lt - 96, "IMPERMEABILIZACIÓN ADHERIDA"),
        (XP0 - 4, Lt - 140, "PERFIL DE BORDE CON GOTERÓN"),
        (3000, Lt - 230, "VOLADIZO DE GALERÍA HA e=20 cm"),
        (4300, Lt - 310, "JUNTA ELÁSTICA BAJO EL FORJADO"),
        (4300, Lb + 2450, "DINTEL CERÁMICO EN U + PREMARCO"),
        (4315, Lb + 1700, "VENTANA ITESAL IT-71 · 4+4/20 Ar/6"),
        (4220, Lb + 1000 - 45, "VIERTEAGUAS PIEDRA 11º + GOTERÓN"),
        (4232, Lb + 500, "MONOCAPA 15 + LP 11,5"),
        (4232, Lb + 60, "ZÓCALO HIDRÓFUGO + LÁMINA"),
    ], [
        (4420, Lt - 200, "ISOKORB T TIPO K X80 H200"),
        (4700, Lt - 5, "GRES 10 + ADHESIVO"),
        (4700, Lt - 50, "MORTERO DE RECRECIDO 75"),
        (4700, Lt - 95, "IMPACTODAN 10"),
        (4700, Lt - 250, "LOSA MACIZA HA-30 e=30"),
        (4700, Lb + 2508, "FALSO TECHO PLADUR T-45"),
        (4360, Lb + 2315, "PREMARCO RELLENO DE XPS"),
        (4500, Lb + 990, "ALFÉIZAR DE MADERA"),
        (4420, Lb + 600, "LANA MINERAL 80 NO HIDRÓFILA"),
        (4495, Lb + 400, "TRASDOSADO PLADUR 95 MW"),
        (4420, Lb - 200, "ISOKORB T TIPO K"),
    ], xd=c0 + 72, ybot=322)
    # ---------------------------------------------------------------- D
    frag(S, "D", "PLANTA BAJA · PATIO Y ARRANQUE OESTE", "PATIO EN CUBIERTA INVERTIDA SOBRE EL SÓTANO, ZÓCALO, VENTANA DE OFICINAS Y VOLADIZO P1",
         FRAGS["D"], a0, a1, yb, [
        (XP0 + 100, 3935, "CANAL INOX CON REJILLA EN EL BORDE"),
        (3000, 3780, "VOLADIZO DE GALERÍA P1 CON ISOKORB"),
        (4300, 3690, "JUNTA ELÁSTICA BAJO EL VOLADIZO"),
        (4300, 3450, "DINTEL CERÁMICO EN U + PREMARCO"),
        (4300, 2600, "HOJA PRINCIPAL LP 11,5 + MONOCAPA"),
        (4330, 1800, "VENTANA ITESAL IT-71 · 4+4/20 Ar/6"),
        (4220, 955, "VIERTEAGUAS DE PIEDRA 11º"),
        (4232, 60, "ZÓCALO HIDRÓFUGO DE 31 cm (> 30 cm)"),
        (4237, -80, "LÁMINA + REMONTE BICAPA ≥ 20 cm"),
        (2700, -30, "BALDOSA 60x60x2 SOBRE PLOTS"),
        (PAT_S - 60, fpp(PAT_S) + 16, "SUMIDERO DEL PATIO (EPDM)"),
        (2700, fpp(2700) + 40, "XPS DANOPREN TR 60 (INVERTIDA)"),
        (2700, fpp(2700) + 4, "BICAPA + GEOTEXTIL · PTE. 1,5 %"),
        (2600, -400, "LOSA HA 30 REBAJADA BAJO EL PATIO"),
    ], [
        (4700, 3950, "GRES + MORTERO + IMPACTODAN"),
        (4700, 3750, "LOSA MACIZA HA-30 e=30"),
        (4700, 3508, "FALSO TECHO PLADUR T-45"),
        (4420, 600, "LANA MINERAL 80 + PLADUR 95"),
        (4700, -50, "GRES + MORTERO 75 + IMPACTODAN"),
        (4700, -250, "LOSA HA-30 e=30 (TECHO GARAJE)"),
        (4700, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE · REI 120)"),
    ], xd=a0 + 85)
    # ---------------------------------------------------------------- E
    frag(S, "E", "PLANTA BAJA · ARRANQUE ESTE Y ACERA", "CORREDERA DE OFICINAS, ARRANQUE SOBRE EL MURO DE SÓTANO, ACERA Y BALCÓN P1",
         FRAGS["E"], b0, b1, yb, [
        (10300, 3508, "FALSO TECHO PLADUR T-45 (h 3,50)"),
        (11203, 3460, "CAPIALZADO + TABICA PLADUR"),
        (11371, 1800, "CORREDERA CORTIZO 4600 HI"),
        (11330, -85, "PERFIL DE ARRANQUE AISLANTE"),
        (10300, -50, "GRES + MORTERO 75 + IMPACTODAN"),
        (10300, -250, "LOSA HA e=30 cm"),
        (10300, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE · REI 120)"),
    ], [
        (13300, 3876, "GUÍA INFERIOR CELOSÍA P1"),
        (12300, 3770, "BALCÓN P1 CON ISOKORB"),
        (11419, 150, "REMATE LÁMINA +15: ZÓCALO"),
        (12600, -60, "ADOQUÍN + ARENA + ZAHORRA"),
        (11450, -400, "XPS 50 EN EL ARRANQUE"),
        (11250, -500, "MURO DE SÓTANO HA e=30"),
    ], xd=b0 + 60)
    # ---------------------------------------------------------------- F
    frag(S, "F", "SÓTANO · MURO Y CIMENTACIÓN", "MURO DE SÓTANO MUR1 DANOSA, DRENAJE, SOLERA Y ZAPATA CORRIDA ARMADA",
         FRAGS["F"], c0, c1, yb, [
        (11120, -1700, "MURO HA-30 e=30 cm (CARA VISTA AL GARAJE)"),
        (10200, -4020, "SOLERA HA-25 15 + MALLAZO"),
        (10200, -4150, "LÁMINA DE POLIETILENO"),
        (10200, -4225, "ENCACHADO DE GRAVA 15 (D1)"),
        (10800, -4600, "ZAPATA CORRIDA HA-30 140x60"),
        (11100, -4850, "PARRILLA Φ16 c/20 · REC. 5 cm"),
        (10800, -4950, "HORMIGÓN DE LIMPIEZA HL-150"),
    ], [
        (11412, -2000, "IMPRIDAN + ESTERDAN 30 P"),
        (11440, -2600, "DANODREN H15 PLUS"),
        (11220, -4040, "DOS MALLAS Φ16/Φ12 c/20"),
        (11250, -4290, "JUNTA HIDROEXPANSIVA"),
        (11150, -4450, "ESPERAS Φ16 · SOLAPE 70"),
        (12400, -4550, "GRAVA + DANOFELT PY 200"),
        (12280, -4790, "TUBO DRENANTE DN160"),
    ], xd=c0 + 68)
    S.nota("COTAS EN METROS. VERSIÓN B: SECCIÓN A-A' DEL PROYECTO A 1/200 Y FRAGMENTOS A 1/20 GENERADOS DESDE EL MISMO MODELO 1:1 QUE L-02. "
           "TRANSMITANCIAS, LEYENDA Y COMPROBACIONES EN L-02; DETALLES AMPLIADOS EN SC-01…SC-06.")
    S.scalebar(WL - 150, 13.0, 20, 2.0, 0.5)
    S.scalebar(WL - 330, 13.0, 200, 10.0, 2.0)
    return S



# =========================================================== SERIE A3 (formato de la referencia)
# Hoja 1: sección A-A' completa E 1/200 con recuadros; hojas 2–7: un fragmento E 1/20 por hoja.
A3W, A3H = 420.0, 297.0
NA3 = 7


class SheetA3(Sheet):
    def __init__(self, n, title, subtitle, escala):
        self.idx, self.code, self.W, self.H, self.serie = 20 + n, "A3-%02d" % n, A3W, A3H, "SECCIÓN CONSTRUCTIVA"
        self.hoja = "HOJA %d/%d" % (n, NA3)
        self.ox, self.oy = mm((20 + n) * 1300.0), 0.0
        OUT.tag = self.code
        W, H = A3W, A3H
        self.line([(0, H), (W, H)], "D-MARCO")
        self.text(8, H - 11, "SECCIÓN CONSTRUCTIVA A-A' · ENVOLVENTE", 3.2)
        self.text(W - 8, H - 9, escala, 2.4, "RIGHT")
        self.text(W - 8, H - 14, "CONSTRUCCIÓN 3 · VIVIENDA SOCIAL JUNTO AL PTS, GRANADA (ZONA C3) · " + AUTOR + " · " + self.hoja, 1.3, "RIGHT")
        self.line([(0, H - 19), (W, H - 19)], "D-MARCO-FINO")
        self.text(12, H - 30, title, 2.6)
        self.text(12, H - 35, subtitle, 1.4)
        self.line([(12, H - 39), (W - 12, H - 39)], "D-MARCO-FINO")

    def nota(self, s):
        self.text(8, 5, s, 1.2)


A3LAB = {}


def a3_fragmento(n, letra, titulo, sub, labels_l, labels_r, dx=0.0):
    A3LAB[letra] = (labels_l, labels_r)
    S = SheetA3(n, "FRAGMENTO %s · %s" % (letra, titulo), sub, "E 1/20")
    c = FRAGS[letra]
    w, hh = (c[2] - c[0]) / 20.0, (c[3] - c[1]) / 20.0
    ytop, ybot = A3H - 43, 14.0
    yd = ybot + max(0.0, (ytop - ybot - hh) / 2.0)
    V = S.view(c, (A3W - w) / 2.0 + dx, yd)
    S.label(V, labels_l, "L", 12, ymin=ybot, ymax=ytop, h=1.45, gap=3.3, step=30.0)
    S.label(V, labels_r, "R", A3W - 12, ymin=ybot, ymax=ytop, h=1.45, gap=3.3, step=30.0)
    L5 = SAT(NP)
    EX = {
        "A": ([(4950, L5, "+16,00  P5"), (4950, ROOF, "+19,00  CUBIERTA"), (4950, PT, "+19,60"), (3300, TER, "+16,08  TERRAZA")],
              [(2950, L5 + 1900, "TERRAZA COMUNITARIA AJARDINADA")]),
        "B": ([(10750, L5, "+16,00  P5"), (10750, ROOF, "+19,00  CUBIERTA")],
              [(12350, L5 + 1900, "BALCÓN"), (10950, L5 + 1500, "VIVIENDA P5")]),
        "C": ([(4950, SAT(3), "+10,00  P3"), (4950, SAT(4), "+13,00  P4")],
              [(3150, SAT(3) + 1500, "GALERÍA DE ACCESO P3"), (4800, SAT(3) + 1500, "VIVIENDA")]),
        "D": ([(4950, 0, "±0,00  PB"), (4950, 4000, "+4,00  P1")],
              [(3000, 700, "PATIO"), (4800, 1500, "OFICINAS")]),
        "E": ([(10100, 0, "±0,00  PB"), (10100, 4000, "+4,00  P1")],
              [(10600, 1500, "OFICINAS PB"), (12800, 700, "ACERA")]),
        "F": ([(10100, -4000, "-4,00  SÓTANO")],
              [(10450, -2500, "GARAJE"), (12400, -2500, "TERRENO")]),
    }
    for x, y, t in EX[letra][0]:
        S.nivel(V, x, y, t, "L", 14)
    for x, y, t in EX[letra][1]:
        S.tag(V, x, y, t, h=1.8)
    S.nota("COTAS EN METROS. FRAGMENTO %s DE LA SECCIÓN A-A' (SITUACIÓN EN LA HOJA 1). TRANSMITANCIAS, LEYENDA Y COMPROBACIONES EN L-02." % letra)
    S.scalebar(A3W - 70, 4.0, 20, 1.0, 0.25)
    return S, V


def a3_serie():
    L7_ = SAT(NP)
    sheets = []
    # ------------------------------------------------ hoja 1 · sección completa E 1/200
    S = SheetA3(1, "SECCIÓN A-A' COMPLETA", "SECCIÓN A-A' DEL PROYECTO (LÁMINA 11) · BLOQUE CORTADO: SÓTANO + PB + 5 PLANTAS + CUBIERTA AJARDINADA · "
                "LOS RECUADROS A–F SON LOS FRAGMENTOS DIBUJADOS A E 1/20 EN LAS HOJAS 2 A 7, CON LOS MATERIALES ROTULADOS", "E 1/200")
    U = 594.0 / 1300.0
    kw, kh = 615 * U, 325 * U
    kx0, ktop = (A3W - kw) / 2.0, A3H - 52
    X0, Y0 = S.P(kx0, ktop - kh); X1, Y1 = S.P(kx0 + kw, ktop)
    IMGS.append((S.code, "img/SEC_AA_200.png", X0, Y0, X1, Y1, 5533, 2923))

    def px(xm):
        pts = [(1650, 815), (2220, 790), (4240, 600), (11411, 190), (13250, 70), (13950, 45)]
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if xm <= a1 or (a1, b1) == pts[-1]:
                return b0 + (xm - a0) * (b1 - b0) / (a1 - a0)

    def py(ym):
        pts = [(-5100, 1770), (-4000, 1745), (0, 1490), (4000, 1275), (ROOF, 385), (PT + 400, 300)]
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if ym <= a1 or (a1, b1) == pts[-1]:
                return b0 + (ym - a0) * (b1 - b0) / (a1 - a0)

    def K(xm, ym):
        ux, uy = 370 + px(xm) / 5.4, 200 + py(ym) / 5.4
        return kx0 + (ux - 370) * U, ktop - (uy - 205) * U
    for L_, (x0, y0, x1, y1) in FRAGS.items():
        (ax, ay), (bx, by) = K(x0, y0), K(x1, y1)
        xa, xb_ = min(ax, bx), max(ax, bx)
        S.rect(xa, ay, xb_, by, "D-MARCO")
        west = x0 < 7000
        S.text(xb_ + 1.0 if west else xa - 1.0, (ay + by) / 2 - 1.0, L_, 2.6, "LEFT" if west else "RIGHT")
    yy = ktop - kh - 10
    idx = [("A", "CUBIERTA AJARDINADA Y TERRAZA P5 · FACHADA OESTE", "HOJA 2"),
           ("B", "CUBIERTA AJARDINADA, ALERO Y BALCÓN P5 · FACHADA ESTE", "HOJA 3"),
           ("C", "PLANTA TIPO (P3–P4) · GALERÍA Y FACHADA OESTE", "HOJA 4"),
           ("D", "PLANTA BAJA · PATIO Y ARRANQUE OESTE", "HOJA 5"),
           ("E", "PLANTA BAJA · ARRANQUE ESTE Y ACERA", "HOJA 6"),
           ("F", "SÓTANO · MURO, SOLERA Y CIMENTACIÓN", "HOJA 7")]
    for i, (L_, s_, h_) in enumerate(idx):
        col, row = i // 3, i % 3
        x = kx0 + col * 145
        S.text(x, yy - row * 5, L_, 1.9)
        S.text(x + 5, yy - row * 5, s_ + " · " + h_, 1.3)
    S.text(kx0, yy - 19, "NIVELES: SÓTANO -4,00 · PB ±0,00 · P1 +4,00 · P2 +7,00 · P3 +10,00 · P4 +13,00 · P5 +16,00 · CUBIERTA AJARDINADA +19,00", 1.3)
    S.text(kx0, yy - 23, "OESTE (GALERÍA Y TERRAZA COMUNITARIA) A LA DERECHA · ESTE (BALCONES Y PIEL MÓVIL) A LA IZQUIERDA", 1.3)
    S.nota("SECCIÓN A-A' DEL PROYECTO A E 1/200 · COTAS DE NIVEL EN METROS.")
    S.scalebar(A3W - 70, 4.0, 200, 10.0, 2.0)
    sheets.append(S)
    # ------------------------------------------------ hoja 2 · A
    xr = 4700
    S, V = a3_fragmento(2, "A", "CUBIERTA AJARDINADA Y TERRAZA P5 · OESTE",
                        "PETO CON REBOSADERO, CUBIERTA AJARDINADA INVERTIDA, FACHADA DE DOBLE HOJA Y TERRAZA COMUNITARIA AJARDINADA SOBRE VOLADIZO CON ISOKORB", [
        (4300, PT + 15, "ALBARDILLA DE ALUMINIO PLEGADO CON GOTERÓN SOBRE XPS"),
        (4400, ROOF + 298, "REBOSADERO PVC Φ75, PTE. 3 %, VUELO 6 cm (DB-HS 1)"),
        (4300, ROOF + 120, "HOJA PRINCIPAL LP 11,5 PASANTE HASTA CORONACIÓN"),
        (4330, ROOF - 250, "LLAVES DE ATADO INOX DE LA HOJA PRINCIPAL A LA LOSA"),
        (4232, L7_ + 2300, "MONOCAPA e=15 mm (R1)"),
        (4300, L7_ + 2100, "HOJA PRINCIPAL LADRILLO PERFORADO 11,5 (C1)"),
        (4236, SUBS_TOP + 236, "REMONTE LÁMINA ANTIRRAÍCES 20 cm + PERFIL + SELLADO"),
        (3800, L7_ + 200, "JARDINERA: SUSTRATO DANOGREEN 25-33 cm + DANODREN JARDÍN"),
        (XP0 - 15, TER + 1078, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, TER + 600, "BARANDILLA DE ACERO ANCLADA AL CANTO (SIN PRETIL)"),
        (XP0 - 4, TER - 60, "PERFIL DE BORDE EN Z CON GOTERÓN"),
        (3000, TER - 10, "BALDOSA 60x60x2 SOBRE PLOTS REGULABLES"),
        (SUM_T - 60, fp(SUM_T) + 17, "SUMIDERO SIFÓNICO CON CAZOLETA EPDM (TERRAZA)"),
        (2900, fp(2900) + 4, "BICAPA ANTIRRAÍCES + GEOTEXTIL DANOFELT PY 200"),
        (3100, t7 + 12, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (3000, L7_ - 200, "VOLADIZO HA e=20 cm"),
        (SUM_T - 44, L7_ - 380, "MANGUETÓN DEL SUMIDERO (BAJANTE NO REPRESENTADA)"),
    ], [
        (xr, PT - 95, "REMATE: PERFIL + SELLADO (≥ 20 cm SOBRE ACABADO)"),
        (xr, fpr(xr) + 215, "DANOGREEN SEDUM + SUSTRATO TERRA 60"),
        (xr, fpr(xr) + 126, "DANODREN R-20 ENTRE GEOTEXTILES"),
        (xr, fpr(xr) + 62, "XPS DANOPREN TR e=100 mm (CUBIERTA INVERTIDA)"),
        (xr, fpr(xr) + 4, "BICAPA GLASDAN 40 P + ESTERDAN PLUS 50/GP JARDÍN"),
        (xr, (RT + fpr(xr)) / 2, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (xr, ROOF - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (xr, L7_ + 2508, "FALSO TECHO PLADUR T-45 + LANA MINERAL 40"),
        (4362, L7_ + 1900, "ENFOSCADO HIDRÓFUGO 15 mm (CARA INTERIOR LP)"),
        (4375, L7_ + 1700, "CÁMARA DE AIRE 1 cm SIN VENTILAR"),
        (4420, L7_ + 1500, "LANA MINERAL HIDROFUGADA 80 NO HIDRÓFILA (B2)"),
        (4495, L7_ + 1300, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (xr, L7_ - 50, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (4420, L7_ - 200, "SCHÖCK ISOKORB T TIPO K X80 H200"),
    ], dx=10)
    sheets.append(S)
    # ------------------------------------------------ hoja 3 · B
    xb = 11000
    S, V = a3_fragmento(3, "B", "CUBIERTA AJARDINADA Y BALCÓN P5 · ESTE",
                        "CUBIERTA AJARDINADA INVERTIDA DANOSA EXT1, PETO, ALERO CON ISOKORB, CORREDERA CORTIZO 4600 HI Y PIEL MÓVIL DE LAMAS", [
        (xb, fpr(xb) + 215, "DANOGREEN SEDUM + SUSTRATO DANOGREEN TERRA 60"),
        (xb, fpr(xb) + 126, "DANODREN R-20 ENTRE GEOTEXTILES"),
        (xb, fpr(xb) + 62, "XPS DANOPREN TR e=100 mm"),
        (xb, fpr(xb) + 4, "BICAPA GLASDAN 40 P + ESTERDAN PLUS 50/GP JARDÍN"),
        (xb, (RT + fpr(xb)) / 2, "HORMIGÓN ALIGERADO DE PENDIENTES 1,5 %"),
        (xb, ROOF - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (xb, L7_ + 2508, "FALSO TECHO PLADUR T-45 + LANA MINERAL 40"),
        (11203, L7_ + 2460, "CAPIALZADO AISLADO + TABICA PLADUR"),
        (11371, L7_ + 1300, "CORREDERA ELEVABLE CORTIZO 4600 HI · 4+4 AC./16 Ar/6 BE"),
        (xb, L7_ - 50, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (xb, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
    ], [
        (13200, PT + 15, "ALBARDILLA DE ALUMINIO SOBRE XPS"),
        (SM.xin1 - SM.GRV - 2, SM.fpr(SM.xin1 - SM.GRV) + 185, "PERFIL SEPARADOR EN L DE ALUMINIO PERFORADO (GRAVA / SUSTRATO)"),
        (SM.xin1 - 150, SM.fpr(SM.xin1 - 150) + 175, "BANDA PERIMETRAL DE GRAVA 16/32 (42 cm), ENRASADA CON EL SUSTRATO"),
        (13291, ROOF + 120, "PETO HA e=15 + XPS 40 + CHAPA DE ALUMINIO"),
        (13085, fpr(13085) + 15, "CHAFLÁN 45º + JUNTA PERIMETRAL EPS 12 mm"),
        (11340, RT - 100, "ISOKORB T TIPO K EN EL VUELO DE CUBIERTA"),
        (13254, L7_ + 2740, "MÉNSULA + CARRIL SUPERIOR DE LA CELOSÍA"),
        (13335, L7_ + 1700, "PIEL MÓVIL: CELOSÍA CORREDERA DE LAMAS DE CEDRO"),
        (13240, L7_ + 1008, "PASAMANOS DE MADERA A +1,10 m"),
        (12950, L7_ - 20, "CANAL DE BORDE INOX CON REJILLA"),
        (13335, L7_ - 124, "GUÍA INFERIOR EN T DE LA CELOSÍA"),
        (12300, L7_ - 230, "LOSA DE BALCÓN HA e=20 · PTE. 1,5 % HACIA EL BORDE"),
    ])
    sheets.append(S)
    # ------------------------------------------------ hoja 4 · C
    Lb, Lt = SAT(3), SAT(4)
    S, V = a3_fragmento(4, "C", "PLANTA TIPO · GALERÍA Y FACHADA OESTE",
                        "FORJADOS DE P3 Y P4, VENTANA EN LA HOJA PRINCIPAL Y VOLADIZO DE GALERÍA CON ISOKORB · PLANTAS 1ª A 4ª IGUALES", [
        (XP0 - 15, Lb + 1028, "PASAMANOS DE MADERA A +1,10 m"),
        (XP0 - 15, Lb + 600, "BARANDILLA ANCLADA AL CANTO DEL VOLADIZO"),
        (XP0 + 100, Lt - 65, "CANAL INOX CON REJILLA EN EL BORDE (PTE. 1 %)"),
        (3300, Lt - 46, "SOLADO DE GRES C3 + MORTERO CON PTE. 1 %"),
        (3300, Lt - 96, "IMPERMEABILIZACIÓN ADHERIDA (BAJA POR EL CANTO)"),
        (XP0 - 4, Lt - 140, "PERFIL DE BORDE DE ALUMINIO CON GOTERÓN"),
        (3000, Lt - 230, "VOLADIZO DE GALERÍA HA e=20 cm"),
        (4300, Lt - 310, "JUNTA ELÁSTICA BAJO EL FORJADO"),
        (4300, Lb + 2450, "DINTEL CERÁMICO EN U + PREMARCO AISLADO"),
        (4315, Lb + 1700, "VENTANA ITESAL IT-71 RPT · 4+4/20 Ar/6 BE"),
        (4220, Lb + 955, "VIERTEAGUAS DE PIEDRA 11º CON GOTERÓN"),
        (4232, Lb + 500, "MONOCAPA 15 (R1) + LP 11,5 (C1)"),
        (4232, Lb + 60, "ZÓCALO HIDRÓFUGO + LÁMINA ANTICAPILARIDAD"),
    ], [
        (4420, Lt - 200, "SCHÖCK ISOKORB T TIPO K X80 H200"),
        (4700, Lt - 5, "PAVIMENTO DE GRES 10 mm + ADHESIVO"),
        (4700, Lt - 50, "MORTERO DE RECRECIDO e=75 mm"),
        (4700, Lt - 95, "LÁMINA ANTIIMPACTO IMPACTODAN 10"),
        (4700, Lt - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (4700, Lb + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW"),
        (4360, Lb + 2315, "PREMARCO TUBULAR RELLENO DE XPS"),
        (4500, Lb + 990, "ALFÉIZAR INTERIOR DE MADERA"),
        (4362, Lb + 800, "ENFOSCADO HIDRÓFUGO 15 + CÁMARA 1 cm"),
        (4420, Lb + 600, "LANA MINERAL 80 NO HIDRÓFILA (B2)"),
        (4495, Lb + 400, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (4420, Lb - 200, "ISOKORB T TIPO K (GALERÍA P3)"),
    ], dx=10)
    sheets.append(S)
    # ------------------------------------------------ hoja 5 · D
    S, V = a3_fragmento(5, "D", "PLANTA BAJA · PATIO Y ARRANQUE OESTE",
                        "PATIO EN CUBIERTA INVERTIDA SOBRE EL SÓTANO, ZÓCALO, VENTANA DE OFICINAS Y VOLADIZO DE GALERÍA DE P1", [
        (XP0 + 100, 3935, "CANAL INOX CON REJILLA EN EL BORDE"),
        (3000, 3780, "VOLADIZO DE GALERÍA P1 CON ISOKORB"),
        (4300, 3690, "JUNTA ELÁSTICA BAJO EL VOLADIZO"),
        (4300, 3450, "DINTEL CERÁMICO EN U + PREMARCO AISLADO"),
        (4300, 2600, "HOJA PRINCIPAL LP 11,5 + MONOCAPA"),
        (4330, 1800, "VENTANA ITESAL IT-71 · 4+4/20 Ar/6 BE"),
        (4220, 955, "VIERTEAGUAS DE PIEDRA ARTIFICIAL 11º"),
        (4232, 60, "ZÓCALO DE MORTERO HIDRÓFUGO DE 31 cm (> 30 cm)"),
        (4237, -80, "LÁMINA ANTICAPILARIDAD + REMONTE BICAPA ≥ 20 cm"),
        (2700, -30, "BALDOSA 60x60x2 SOBRE PLOTS (PATIO)"),
        (PAT_S - 60, fpp(PAT_S) + 16, "SUMIDERO DEL PATIO CON CAZOLETA EPDM"),
        (2700, fpp(2700) + 40, "XPS DANOPREN TR 60: PATIO EN CUBIERTA INVERTIDA"),
        (PAT_S + 60, -770, "BAJANTE PVC Φ90 COLGADA DEL TECHO DEL GARAJE (ABRAZADERA ISOFÓNICA)"),
        (2700, fpp(2700) + 4, "BICAPA + GEOTEXTIL SOBRE PENDIENTES 1,5 %"),
        (2600, -400, "LOSA HA e=30 REBAJADA BAJO EL PATIO"),
    ], [
        (4700, 3950, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (4700, 3750, "LOSA MACIZA HA-30 e=30 cm"),
        (4700, 3508, "FALSO TECHO PLADUR T-45 (ALTURA LIBRE 3,50 m)"),
        (4420, 600, "LANA MINERAL 80 + TRASDOSADO PLADUR 95 MW"),
        (4700, -30, "GRES 10 + AUTONIVELANTE 35 CON FIBRAS + LÁMINA PE"),
        (4700, -250, "LOSA HA-30 e=30 cm (TECHO DEL GARAJE)"),
        (4700, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE · REI 120)"),
    ], dx=15)
    sheets.append(S)
    # ------------------------------------------------ hoja 6 · E
    S, V = a3_fragmento(6, "E", "PLANTA BAJA · ARRANQUE ESTE Y ACERA",
                        "CORREDERA DE LAS OFICINAS, ARRANQUE SOBRE EL MURO DE SÓTANO, ACERA Y BALCÓN DE P1", [
        (10300, 3508, "FALSO TECHO PLADUR T-45 (ALTURA LIBRE 3,50 m)"),
        (11203, 3460, "CIERRE DEL CAPIALZADO + TABICA PLADUR"),
        (11371, 1800, "CORREDERA CORTIZO 4600 HI (OFICINAS PB)"),
        (11330, -85, "PERFIL DE ARRANQUE AISLANTE BAJO EL CERCO"),
        (10300, -30, "GRES 10 + AUTONIVELANTE 35 CON FIBRAS + LÁMINA PE"),
        (10300, -250, "LOSA HA-30 e=30 cm"),
        (10300, -395, "INTRADÓS DE LA LOSA VISTO (GARAJE NO HABITABLE · REI 120)"),
    ], [
        (13300, 3876, "GUÍA INFERIOR DE LA CELOSÍA (P1)"),
        (12300, 3770, "BALCÓN P1 CON ISOKORB T TIPO K"),
        (11419, 150, "REMATE DE LA LÁMINA +15 cm: ZÓCALO DE CHAPA"),
        (12600, -60, "ADOQUÍN + ARENA + ZAHORRA (ACERA -0,02)"),
        (11450, -400, "XPS 50 PERIMETRAL EN EL ARRANQUE"),
        (11250, -500, "MURO DE SÓTANO HA-30 e=30 cm"),
    ])
    sheets.append(S)
    # ------------------------------------------------ hoja 7 · F
    S, V = a3_fragmento(7, "F", "SÓTANO · MURO Y CIMENTACIÓN",
                        "MURO DE SÓTANO DANOSA MUR1, DRENAJE DEL TRASDÓS, SOLERA Y ZAPATA CORRIDA ARMADA", [
        (11120, -1700, "MURO HA-30 e=30 cm (CARA VISTA AL GARAJE)"),
        (10200, -4020, "SOLERA HA-25 15 cm + MALLAZO ME 15x15 Φ6"),
        (10200, -4150, "LÁMINA DE POLIETILENO"),
        (10200, -4225, "ENCACHADO DE GRAVA 15 cm (D1)"),
        (10800, -4600, "ZAPATA CORRIDA HA-30 140 x 60 cm"),
        (11100, -4850, "PARRILLA INFERIOR Φ16 c/20 · REC. 5 cm"),
        (10800, -4950, "HORMIGÓN DE LIMPIEZA HL-150 e=10 cm"),
    ], [
        (11412, -2000, "IMPRIDAN 100 + ESTERDAN 30 P (MUR1)"),
        (11440, -2600, "LÁMINA DRENANTE DANODREN H15 PLUS"),
        (11220, -4040, "DOS MALLAS Φ16/Φ12 c/20 + HORIZ. Φ10 c/20"),
        (11250, -4290, "JUNTA HIDROEXPANSIVA (JUNTA DE HORMIGONADO)"),
        (11150, -4450, "ESPERAS Φ16 c/20 · SOLAPE 70 cm"),
        (12400, -4550, "GRAVA FILTRANTE ENVUELTA EN DANOFELT PY 200"),
        (12280, -4790, "TUBO DRENANTE TUBODAN DN160"),
    ])
    sheets.append(S)
    return sheets


# ============================================ A1 VERTICAL ALARGADO · SECCIÓN COMPLETA E 1/20
VW, VH = 1120.0, 1430.0
V_X = (-4100, 13950)                 # patio + bloque cortado completo (sin interrupciones)
V_Y = (-5450, 21000)


class SheetV(Sheet):
    def __init__(self):
        self.idx, self.code, self.W, self.H, self.serie = 40, "A1-V", VW, VH, "SECCIÓN CONSTRUCTIVA"
        self.ox, self.oy = mm(40 * 1300.0), 0.0
        OUT.tag = self.code
        W, H = VW, VH
        self.rect(0, 0, W, H, "D-MARCO-FINO")
        self.rect(8, 8, W - 8, H - 8, "D-MARCO")
        self.line([(8, H - 40), (W - 8, H - 40)], "D-MARCO")
        self.text(18, H - 23, "SECCIÓN CONSTRUCTIVA A-A' · E 1/20", 6.0)
        self.text(18, H - 31, "BLOQUE CORTADO COMPLETO, SIN INTERRUPCIONES: CIMENTACIÓN, SÓTANO, PB, PLANTAS 1ª A 5ª Y CUBIERTA AJARDINADA "
                  "· CON LOS PILARES DEL FONDO, PERSONAS, MOBILIARIO Y VEGETACIÓN DE LA SECCIÓN A-A' DEL PROYECTO", 2.0)
        self.text(18, H - 35.5, "IZQUIERDA: FACHADA ESTE (BALCONES Y PIEL MÓVIL)  ·  DERECHA: FACHADA OESTE (GALERÍA, TERRAZA COMUNITARIA) Y PATIO", 1.8)
        self.line([(W - 56, H - 40), (W - 56, H - 8)], "D-MARCO")
        self.text(W - 62, H - 16, "CONSTRUCCIÓN 3 · ETSAG · PROF. FERNANDO ACALE", 1.9, "RIGHT")
        self.text(W - 62, H - 21, "VIVIENDA SOCIAL JUNTO AL PTS · AVDA. DE LA ILUSTRACIÓN, GRANADA · ZONA C3", 1.9, "RIGHT")
        self.text(W - 62, H - 26, AUTOR, 1.9, "RIGHT")
        self.text(W - 62, H - 34, "E 1/20 · FORMATO VERTICAL 1120 x 1430", 2.6, "RIGHT")
        self.text(W - 32, H - 26, "A1-V", 7.5, "MIDDLE")
        self.line([(8, 26), (W - 8, 26)], "D-MARCO-FINO")

    def nota(self, s):
        self.text(16, 15, s, 1.8)


# llamadas que en la geometría del proyecto caen en otro elemento (PB 3,70: la ventana de PB oeste sube
# hasta el dintel; la hoja principal sólo queda vista en el antepecho)
PROY_POS = {("HOJA PRINCIPAL LP 11,5 + MONOCAPA", 2600): (4300, 450)}


def _proy_txt(s):
    """textos de las llamadas adaptados a la geometría del proyecto (PB 3,70: falso techo a +3,20)"""
    if isinstance(s, str):
        s = s.replace("ALTURA LIBRE 3,50", "ALTURA LIBRE 3,20").replace("(h=3,50)", "(h=3,20)").replace("(h 3,50)", "(h 3,20)")
    return s


def sc_vertical():
    """sección constructiva completa con la geometría exacta de la sección A-A' del proyecto (lámina 11)
    y su dibujo fugado (fondo, personas, mobiliario, patio, bloque vecino) colocado a escala sin deformar"""
    import importlib.util
    import sc_entorno
    os.environ["SC_GEOM"] = "proyecto"
    spec = importlib.util.spec_from_file_location("sc_modelo_proy", os.path.join(HERE, "sc_modelo.py"))
    MP = importlib.util.module_from_spec(spec); spec.loader.exec_module(MP)
    del os.environ["SC_GEOM"]
    S = SheetV()
    w, hh = (V_X[1] - V_X[0]) / 20.0, (V_Y[1] - V_Y[0]) / 20.0
    X0 = (VW - w) / 2.0
    ytop = VH - 48.0
    Y0 = ytop - hh
    V = View(V_X[0], V_Y[0], V_X[1], V_Y[1], X=S.ox + mm(X0), Y=S.oy + mm(Y0), k=1.0, breaks=False, mirror=True)
    V.render(OUT, sc_entorno.build(V_X[0], V_Y[0], V_Y[1], solo_figuras=True, fondo_osc=True))
    V.render(OUT, MP.M)
    # llamadas de los fragmentos A-F trasladadas a la geometría del proyecto
    LX = lambda x: x + MP.GX if x < 3400 else x
    LY = lambda y: y + (MP.H_PB - 4000) if y > 2500 else (y + MP.DSOT if y < -3500 else y)
    extra = [(4500, -4320, "SOLERA HA-25 15 cm + MALLAZO ME 15x15 Ø6 · FRATASADO CON CUARZO"),
             (4500, -4450, "LÁMINA DE POLIETILENO (SEPARADORA, BAJO LA SOLERA)"),
             (4500, -4525, "ENCACHADO DE GRAVA 15 cm (CAPA DRENANTE · DB-HS 1)"),
             (1190, -2200, "MURO DEL PATIO INGLÉS HA-30 e=30 cm + IMPERMEABILIZACIÓN Y DRENAJE"),
             (1190, -4900, "ZAPATA CORRIDA DEL MURO DEL PATIO HA-30 80 x 60 cm")]
    este, oeste, seen = [], [], set()
    for letra in sorted(A3LAB):
        for it in A3LAB[letra][0] + A3LAB[letra][1]:
            if (it[0], it[1]) in seen:
                continue
            seen.add((it[0], it[1]))
            q = PROY_POS.get((it[2], it[1]), (LX(it[0]), LY(it[1]))) + tuple(_proy_txt(s) for s in it[2:])
            (este if it[0] > 7500 else oeste).append(q)
    oeste += extra
    # llamadas numeradas: líneas cortas hasta una columna de números junto al edificio y leyenda en los márgenes
    este.sort(key=lambda it: -it[1]); oeste.sort(key=lambda it: -it[1])
    ne = len(este)
    xe_col = V.T(V_X[1], 0)[0] + mm(1.0)
    xw_col = V.T(780, 0)[0]
    leaders(OUT, V, [(it[0], it[1], str(i + 1)) for i, it in enumerate(este)], "L", xe_col, h=mm(1.7), gap=mm(3.0),
            ymin=S.oy + mm(Y0), ymax=S.oy + mm(ytop))
    leaders(OUT, V, [(it[0], it[1], str(ne + i + 1)) for i, it in enumerate(oeste)], "R", xw_col, h=mm(1.7), gap=mm(3.0),
            ymin=S.oy + mm(Y0), ymax=S.oy + mm(ytop))
    def leyenda(x, titulo, items, n0):
        y = ytop
        S.text(x, y, titulo, 2.2); y -= 6.0
        for i, it in enumerate(items):
            t = it[2].upper().replace(" MM", " mm").replace(" CM", " cm").replace("Ø", "Φ").replace("E=", "e=")
            S.text(x, y, str(n0 + i + 1), 1.6)
            S.text(x + 6, y, t, 1.45)
            y -= 3.3
    leyenda(14, "FACHADA ESTE · BALCONES Y PIEL MÓVIL", este, 0)
    leyenda(X0 + w + 6, "FACHADA OESTE · GALERÍA, TERRAZA Y PATIO", oeste, ne)
    sat = MP.SAT
    niv = [(MP.ROOF, "CUBIERTA")] + [(sat(n), "P%d" % n) for n in range(MP.NP, 0, -1)] + [(0, "PB"), (MP.SOT, "SÓTANO")]
    for y, t in niv:
        v = ("%+.2f" % (y / 1000.0)).replace(".", ",") if y else "±0,00"
        S.nivel(V, 7900, y, v + "  " + t, "R", 16)
    tags = [(1900, sat(5) + 2300, "TERRAZA COMUNITARIA"), (12350, sat(5) + 2300, "BALCÓN")]
    tags += [(6200, sat(n) + 2300, "VIVIENDA P%d" % n) for n in range(1, MP.NP + 1)]
    tags += [(2650, sat(n) + 2300, "GALERÍA") for n in range(1, MP.NP)]
    tags += [(6200, 2800, "OFICINAS PB"), (2650, 1800, "PATIO"), (12800, 1800, "ACERA"), (6200, -1500, "GARAJE"),
             (12600, -2700, "TERRENO"), (-900, -2400, "PATIO INGLÉS")]
    for x, y, t in tags:
        S.tag(V, x, y, t, h=2.4)
    from sc_lib import cota_h
    X0z, Yz = V.T(10550, MP.ZB - 160); X1z, _ = V.T(11950, MP.ZB - 160)
    cota_h(OUT, Yz, X0z, X1z, "1,40")
    S.cota(V, 12150, MP.ZB, MP.ZT, "0,60", "R")
    S.cota(V, 12150, MP.ZB - 100, MP.ZB, "0,10", "R")
    S.nota("COTAS EN METROS. GEOMETRÍA DE LA SECCIÓN A-A' DEL PROYECTO (LÁMINA 11): PB 3,70 · PLANTAS 3,00 · SÓTANO -4,30 · GALERÍA 3,20 m. "
           "MURO Y PILARES CENTRALES DEL FONDO, PERSONAS, MOBILIARIO Y VEGETACIÓN DE LA LÁMINA 11 A ESCALA (SIN LÍNEAS DE LA PERSPECTIVA FUGADA). LEYENDA Y TRANSMITANCIAS EN L-02.")
    S.scalebar(VW - 140, 13.0, 20, 2.0, 0.5)
    return S


# ============================================= ENTREGA · SECCIÓN CONSTRUCTIVA A1 VERTICAL ALARGADO
EW, EH = 594.0, 1420.0
_MP = None


def modelo_proy():
    """modelo constructivo con la geometría de la sección A-A' del proyecto (lámina 11)"""
    global _MP
    if _MP is None:
        import importlib.util
        os.environ["SC_GEOM"] = "proyecto"
        spec = importlib.util.spec_from_file_location("sc_modelo_proy", os.path.join(HERE, "sc_modelo.py"))
        _MP = importlib.util.module_from_spec(spec); spec.loader.exec_module(_MP)
        del os.environ["SC_GEOM"]
    return _MP


class SheetE(Sheet):
    def __init__(self):
        self.idx, self.code, self.W, self.H, self.serie = 46, "L-02", EW, EH, "SECCIÓN CONSTRUCTIVA"
        self.ox, self.oy = mm(46 * 1300.0), 0.0
        OUT.tag = self.code
        W, H = EW, EH
        self.rect(0, 0, W, H, "D-MARCO-FINO")
        self.rect(8, 8, W - 8, H - 8, "D-MARCO")
        self.line([(8, H - 38), (W - 8, H - 38)], "D-MARCO")
        self.line([(W - 46, H - 38), (W - 46, H - 8)], "D-MARCO")
        self.text(16, H - 21, "SECCIÓN CONSTRUCTIVA A-A' · E 1/20", 6.0)
        self.text(16, H - 29, "VIVIENDA SOCIAL JUNTO AL PTS · AVDA. DE LA ILUSTRACIÓN, GRANADA · ZONA CLIMÁTICA C3", 1.9)
        self.text(16, H - 33.5, "CONSTRUCCIÓN 3 · ETSAG · PROF. FERNANDO ACALE · " + AUTOR, 1.9)
        self.text(W - 52, H - 18, "ESCALA 1/20", 2.6, "RIGHT")
        self.text(W - 52, H - 24, "A1 ALARGADO 594 x 1420", 1.8, "RIGHT")
        self.text(W - 52, H - 29, "CUBIERTA AJARDINADA · PLANTA TIPO", 1.5, "RIGHT")
        self.text(W - 52, H - 33, "PLANTA BAJA · SÓTANO · CIMENTACIÓN", 1.5, "RIGHT")
        self.text(W - 27, H - 26, "L-02", 7.5, "MIDDLE")
        self.line([(8, 22), (W - 8, 22)], "D-MARCO-FINO")

    def nota(self, s, y=15.5):
        self.text(14, y, s, 1.45)


def _rect_disc(V, x0, y0, x1, y1, color=250):
    a = V.T(x0, y0); b = V.T(x1, y1)
    OUT.lw([a, (b[0], a[1]), b, (a[0], b[1])], "D-OCULTO", close=True, ltscale=0.25, color=color)


def sc_entrega():
    import sc_entorno
    MP = modelo_proy()
    sat = MP.SAT
    S = SheetE()
    ENT20 = sc_entorno.build(-4100, -5450, 21000, solo_figuras=True)
    # ------------------------------------------------------------ fila 1: sección del proyecto (lámina 11)
    # recorte de la sección A-A' de la lámina 11 (E 1/200, 400 ppp) alrededor del bloque cortado, a E 1/150
    yt = EH - 48.0
    S.text(16, yt, "SECCIÓN A-A' · SITUACIÓN DE LOS TRAMOS", 3.2)
    S.text(16, yt - 5, "SECCIÓN DEL PROYECTO (LÁMINA 11) · RECUADROS A-D: TRAMOS DIBUJADOS A ESCALA 1/20", 1.6)
    LX0, LY0, LX1, LY1 = 160.0, 102.0, 276.0, 252.0          # recorte en mm de la lámina 11 (A2)
    sk = 200.0 / 125.0
    kw, kh = (LX1 - LX0) * sk, (LY1 - LY0) * sk
    kx0, ktop = 16.0, yt - 10.0
    hr = kh
    X0_, Y0_ = S.P(kx0, ktop - kh); X1_, Y1_ = S.P(kx0 + kw, ktop)
    IMGS.append((S.code, "img/SEC_AA_entrega.png", X0_, Y0_, X1_, Y1_, 1827, 2362))
    S.rect(kx0, ktop - kh, kx0 + kw, ktop, "D-MARCO-FINO")

    def KP(xm, ym):                                           # modelo -> lámina 11 -> hoja (mm)
        X = 175.0 + (13250.0 - xm) / 200.0
        Y = 217.51 - ym / 200.0
        return kx0 + (X - LX0) * sk, ktop - (Y - LY0) * sk
    TR = {"A": (10400, 11000, 13950, 19900), "B": (700, 11000, 5000, 19900),
          "C": (10400, -5450, 13950, 5300), "D": (700, -5450, 5000, 5300)}
    for L_, (x0, y0, x1, y1) in TR.items():
        (ax_, ay_), (bx_, by_) = KP(x0, y0), KP(x1, y1)
        xa_, xb2 = min(ax_, bx_), max(ax_, bx_)
        S.rect(xa_, ay_, xb2, by_, "D-MARCO")
        S.text(xa_ - 1.2 if L_ in "AC" else xb2 + 1.2, by_ - 3.0, L_, 2.6, "RIGHT" if L_ in "AC" else "LEFT")
    for y, t in ([(MP.ROOF, "+18,70")] + [(sat(n), ("%+.2f" % (sat(n) / 1000.0)).replace(".", ",")) for n in range(MP.NP, 0, -1)]
                 + [(0, "±0,00"), (MP.SOT, "-4,30")]):
        X_, Y_ = KP(13950, y)
        X_ = kx0
        S.line([(X_ - 3.5, Y_), (X_ - 0.5, Y_)], "D-NIVELES")
        S.text(X_ - 4.0, Y_ - 0.5, t, 1.3, "RIGHT")
    # ------------------------------------------------------------ fila 1: transmitancias y leyenda
    xa, xb = 212.0, 444.0
    S.text(xa, yt, "TRANSMITANCIAS TÉRMICAS · CTE DB-HE 1 (ZONA C3)", 3.2)
    S.text(xa, yt - 5, "λ Y R SEGÚN CAT-EC Y FICHAS DE FABRICANTE · Rsi / Rse SEGÚN DA DB-HE/1", 1.6)
    y = yt - 14
    y, Uf = table(S, xa, y, "FACHADA · CAT-EC F 3.4 + ENFOSCADO HIDRÓFUGO", FACHADA, "0,49 W/m²K",
                  "U = 0,21 · RA = 60 dBA · m = 157 kg/m²")
    y, Us = table(S, xa, y, "SUELO DE PB SOBRE GARAJE (NO HABITABLE)", SUELO, "0,70 W/m²K")
    y2, Uc = table(S, xa + 150, yt - 14, "CUBIERTA AJARDINADA INVERTIDA (DANOSA EXT1)", CUBIERTA, "0,40 W/m²K")
    S.text(xa + 150, y2, "HUECOS", 2.4)
    y2 -= 3.0
    S.line([(xa + 150, y2), (xa + 288, y2)], "D-MARCO")
    for a, c in (("CORREDERA CORTIZO 4600 HI · 4+4 AC./16 Ar/6 BE (ESTE)", "Uw ≈ 1,1-1,3"),
                 ("OSCILOBATIENTE ITESAL IT-71 · 4+4/20 Ar/6 BE (OESTE)", "Uw ≈ 1,5")):
        S.text(xa + 151.5, y2 - 3.3, a, 1.5); S.text(xa + 286.5, y2 - 3.3, c, 1.5, "RIGHT")
        y2 -= 4.6
        S.line([(xa + 150, y2), (xa + 288, y2)], "D-MARCO-FINO")
    S.text(xa + 151.5, y2 - 3.6, "LÍMITE UH ≤ 2,1 W/m²K · CUMPLE · PERMEABILIDAD AL AIRE CLASE 4", 1.5)
    y2 -= 10
    S.text(xa + 150, y2, "LEYENDA DE MATERIALES", 2.4)
    legend(S, xa + 150, y2 - 8)
    y -= 1
    S.text(xa, y, "RESUMEN: UM = %s · UC = %s · US = %s W/m²K → CUMPLE DB-HE 1" %
           tuple(("%.2f" % u).replace(".", ",") for u in (Uf, Uc, Us)), 1.8)
    # ------------------------------------------------------------ puentes térmicos (bajo las tablas)
    import textwrap
    ym = y - 9
    S.text(xa, ym, "PUENTES TÉRMICOS RESUELTOS", 2.4)
    ym -= 2.5
    S.line([(xa, ym), (xa + 138, ym)], "D-MARCO")
    ym -= 4.2
    for t_ in ("VOLADIZOS DE BALCÓN Y GALERÍA: ISOKORB T TIPO K (X80) ALINEADO CON LA LANA MINERAL DE LA FACHADA",
               "FRENTES DE FORJADO: AISLAMIENTO CONTINUO POR LA CARA INTERIOR DE LA HOJA PRINCIPAL",
               "HUECOS: PREMARCO RELLENO DE AISLAMIENTO EN CONTINUIDAD CON LA CÁMARA; CARPINTERÍAS CON RPT",
               "CAPIALZADO DE LA CORREDERA: CAJÓN CERRADO CON LANA MINERAL Y CHAPA PLEGADA",
               "ENCUENTRO CUBIERTA-PETO: XPS VERTICAL EN EL PETO HASTA LA ALBARDILLA",
               "SUELO DE PB: XPS SOBRE LA LOSA, CONTINUO CON EL AISLAMIENTO DE FACHADA Y DEL CERCO (LOSA EN EL LADO FRÍO)"):
        S.text(xa, ym, "·  " + t_, 1.45)
        ym -= 3.3
    YTAB = ym
    # ------------------------------------------------------------ fila 2: tramos E 1/20
    y_r2 = min(yt - 10 - hr, YTAB + 2) - 14
    S.line([(14, y_r2 + 7), (EW - 14, y_r2 + 7)], "D-MARCO-FINO")
    XE, XWs = 100.0, 100.0 + (13950 - 10400) / 20.0 + 9.0
    hA = (19900 - 11000) / 20.0
    hC = (5300 + 5450) / 20.0
    YA = y_r2 - hA
    YC = YA - 14.0 - hC
    V = {}
    for L_, (x0, y0, x1, y1) in TR.items():
        X = XE if L_ in "AC" else XWs
        Y = YA if L_ in "AB" else YC
        V[L_] = View(x0, y0, x1, y1, X=S.ox + mm(X), Y=S.oy + mm(Y), k=1.0, breaks=False, mirror=True)
        V[L_].render(OUT, ENT20)
        V[L_].render(OUT, MP.M)
    # interrupciones (discontinuas)
    xm = XE + (13950 - 10400) / 20.0 + 4.5
    S.line([(xm, YC - 4), (xm, y_r2 + 4)], "D-OCULTO")
    S.line([(14, YA - 7), (EW - 14, YA - 7)], "D-OCULTO")
    S.text(xm, YA - 5.4, "PLANTAS 1ª A 3ª (+3,70 A +9,70) IGUALES A LA 4ª · CRUJÍA INTERIOR INTERRUMPIDA", 1.4, "CENTER")
    # títulos de los tramos
    tit = {"A": "FACHADA ESTE · BALCÓN, PIEL MÓVIL Y CUBIERTA (+18,70)", "B": "FACHADA OESTE · GALERÍA Y TERRAZA COMUNITARIA",
           "C": "FACHADA ESTE · PB, MURO DE SÓTANO Y CIMENTACIÓN", "D": "FACHADA OESTE · PATIO, PATIO INGLÉS Y SOLERA"}
    for L_ in TR:
        X = XE if L_ in "AC" else XWs
        Y = y_r2 if L_ in "AB" else YA - 9.5
        S.text(X, Y + 0.6, L_, 3.6)
        S.text(X + 6, Y + 0.9, tit[L_], 1.5)
    # llamadas (de los fragmentos comprobados, llevadas a la geometría del proyecto)
    LX = lambda x: x + MP.GX if x < 3400 else x
    LY = lambda y: y + (MP.H_PB - 4000) if y > 2500 else (y + MP.DSOT if y < -3500 else y)
    extra = [(4500, -4320, "SOLERA HA-25 15 cm + MALLAZO ME 15x15 Ø6 · FRATASADO CON CUARZO"),
             (4500, -4450, "LÁMINA DE POLIETILENO (SEPARADORA, BAJO LA SOLERA)"),
             (4500, -4525, "ENCACHADO DE GRAVA 15 cm (CAPA DRENANTE · DB-HS 1)"),
             (1190, -2200, "MURO DEL PATIO INGLÉS HA-30 e=30 cm"),
             (10700, -75, "XPS 50 (300 kPa) SOBRE LA LOSA · AISLAMIENTO DEL SUELO DE PB"),
             (4200, -75, "XPS 50 (300 kPa) SOBRE LA LOSA · AISLAMIENTO DEL SUELO DE PB"),
             (1190, -4900, "ZAPATA CORRIDA DEL MURO DEL PATIO HA-30 80 x 60 cm"),
             (1500, -5250, "HORMIGÓN DE LIMPIEZA HL-150 e=10 cm")]
    bins = {k: [] for k in TR}
    seen = set()
    allit = [it for letra in sorted(A3LAB) for it in A3LAB[letra][0] + A3LAB[letra][1]]
    for it in allit + extra:
        q = (LX(it[0]), LY(it[1])) if it not in extra else (it[0], it[1])
        q = PROY_POS.get((it[2], it[1]), q)
        x, y = q
        if x > 7500 and x < TR["A"][0] + 60:
            x = TR["A"][0] + 120               # capas horizontales que siguen en el tramo
        key = None
        for L_, (x0, y0, x1, y1) in TR.items():
            if x0 + 20 < x < x1 - 20 and y0 + 20 < y < y1 - 20:
                key = L_
        if key is None or (round(x), round(y)) in seen:
            continue
        seen.add((round(x), round(y)))
        bins[key].append((x, y) + tuple(_proy_txt(s) for s in it[2:]))
    # niveles y cotas
    EXTRA_OBS = []
    for L_, lv in (("A", [(MP.ROOF, "+18,70  CUBIERTA"), (sat(5), "+15,70  P5"), (sat(4), "+12,70  P4")]),
                   ("C", [(sat(1), "+3,70  P1"), (0, "±0,00  PB"), (MP.SOT, "-4,30  SÓTANO")])):
        for y, t in lv:
            if y != MP.ROOF:
                S.nivel(V[L_], 10560, y, t, "L", 13)
                X_, Y_ = V[L_].T(10560, y); EXTRA_OBS.append((X_ - mm(14), Y_ - mm(0.5), X_ + mm(1), Y_ + mm(2.8)))
    for L_, cs in (("B", [(sat(4), sat(5), "3,00"), (sat(5), MP.ROOF, "3,00")]),
                   ("D", [(MP.SOT, 0, "4,30"), (0, sat(1), "3,70")])):
        for y0, y1, t in cs:
            S.cota(V[L_], 4930, y0, y1, t, "R")
            X_, Ya_ = V[L_].T(4930, y0); _, Yb_ = V[L_].T(4930, y1)
            EXTRA_OBS.append((X_ - mm(3), Ya_, X_ + mm(3), Yb_))
    from sc_lib import cota_h
    X0z, Yz = V["C"].T(10550, MP.ZB - 160); X1z, _ = V["C"].T(11950, MP.ZB - 160)
    cota_h(OUT, Yz, X0z, X1z, "1,40")
    EXTRA_OBS.append((X0z, Yz - mm(1), X1z, Yz + mm(3)))
    S.cota(V["C"], 12150, MP.ZB, MP.ZT, "0,60", "R")
    X0z, Yz = V["D"].T(790, -5360); X1z, _ = V["D"].T(1590, -5360)
    cota_h(OUT, Yz, X0z, X1z, "0,80")
    EXTRA_OBS.append((X0z, Yz - mm(1), X1z, Yz + mm(3)))
    # espacios
    for L_, x, y, t in (("A", 10950, sat(5) + 1500, "VIVIENDA P5"), ("A", 10950, sat(4) + 1500, "VIVIENDA P4"),
                        ("A", 12350, sat(5) + 1900, "BALCÓN"), ("B", 2650, sat(4) + 2300, "GALERÍA P4"),
                        ("B", 2000, sat(5) + 2300, "TERRAZA COMUNITARIA"), ("B", 4750, sat(5) + 900, "VIVIENDA"),
                        ("C", 10950, 1700, "OFICINAS PB"), ("C", 12900, 1200, "ACERA"), ("C", 10900, -2500, "GARAJE"),
                        ("C", 12700, -2600, "TERRENO"), ("D", 2650, 1800, "PATIO"), ("D", 3000, -2500, "GARAJE"),
                        ("D", 2650, sat(1) + 1500, "GALERÍA P1"), ("D", 4800, 1700, "OFICINAS")):
        S.tag(V[L_], x, y, t, h=1.9)
        X_, Y_ = V[L_].T(x, y); w_ = len(t) * mm(1.9) * 0.36
        EXTRA_OBS.append((X_ - w_ - mm(1), Y_ - mm(1.6), X_ + w_ + mm(1), Y_ + mm(1.6)))
    # llamadas junto a cada encuentro (texto en el hueco libre más cercano, línea corta), como en la entrega
    # de referencia: nada de líneas largas cruzando la sección hasta los márgenes
    from shapely.strtree import STRtree
    from shapely.geometry import box
    from shapely.affinity import affine_transform
    pass
    obs = [box(*b) for b in EXTRA_OBS]
    for L_, (x0, y0, x1, y1) in TR.items():
        clip = box(x0, y0, x1, y1)
        a0 = V[L_].T(0, 0); ax = V[L_].T(1, 0)[0] - a0[0]
        for Mx in (ENT20, MP.M):
            for it in Mx.items:
                g = it.geom
                if not g.intersects(clip):
                    continue
                if it.kind == "poly" and it.mat in ("terreno", "poche", "relleno"):
                    continue                    # el texto puede ir sobre el terreno (gris claro)
                if it.kind == "text":
                    s_, rot_, al_ = it.extra
                    X_, Y_ = V[L_].T(g.x, g.y); w_ = len(s_) * it.w * 0.72
                    obs.append(box(X_ - w_, Y_ - it.w, X_ + w_, Y_ + it.w * 1.5))
                    continue
                obs.append(affine_transform(g.intersection(clip), [ax, 0, 0, 1, a0[0], a0[1]]))
    placed = []
    tree = STRtree(obs)
    for L_ in TR:
        Y = YA if L_ in "AB" else YC
        H_ = hA if L_ in "AB" else hC
        lo, hi = (S.ox + mm(13), S.ox + mm(xm - 1.5)) if L_ in "AC" else (S.ox + mm(xm + 1.5), S.ox + mm(EW - 13))
        out_dir = -1 if L_ in "AC" else 1

        def libre(bx):
            if bx.bounds[0] < lo or bx.bounds[2] > hi:
                return False
            if any(bx.intersects(q) for q in placed):
                return False
            bb = bx.buffer(mm(0.45))
            return not any(bb.intersects(obs[i]) for i in tree.query(bb))

        def xfun(X, Yt, r, lines, h, out_dir=out_dir, libre=libre):
            w = max(len(t) for t in lines) * h * 0.86 + mm(1.0)
            hb = mm(0.6) + len(lines) * h * 1.45
            best = None
            for j in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 8, -8, 10, -10):
                rr = r + j * mm(3.1)
                pen = abs(j) * mm(4.0)
                if best is not None and pen + mm(2.0) >= best[0]:
                    continue
                for d in [mm(2.0) + mm(1.0) * i for i in range(140)]:
                    if best is not None and d + pen >= best[0]:
                        break
                    for sgn in (out_dir, -out_dir):
                        xa = X + sgn * d
                        bx = box(min(xa, xa + sgn * w), rr - h * 0.25, max(xa, xa + sgn * w), rr + hb)
                        if libre(bx):
                            cost = d + pen + (0 if sgn == out_dir else mm(10))
                            if best is None or cost < best[0]:
                                best = (cost, xa, sgn, bx, rr)
            if best is None:            # sin hueco: al margen exterior
                xa = lo if out_dir < 0 else hi
                return (xa, xa, "L" if out_dir < 0 else "R")
            _, xa, sgn, bx, rr = best
            placed.append(bx)
            # texto alineado hacia el elemento: la línea llega justo al principio del texto
            return (xa + sgn * w, xa, "L" if sgn > 0 else "R", rr)

        items = bins[L_]
        pts = [V[L_].T(it[0], it[1]) for it in items]
        leaders(OUT, V[L_], items, "L", 0, h=mm(1.35), gap=mm(3.1), ymin=S.oy + mm(Y + 1),
                ymax=S.oy + mm(Y + H_ - 2), xfun=xfun)
    S.nota("COTAS EN METROS. GEOMETRÍA DE LA SECCIÓN A-A' DEL PROYECTO (LÁMINA 11): PB 3,70 · PLANTAS 3,00 · SÓTANO -4,30 · GALERÍA 3,20 m. "
           "PERSONAS, MOBILIARIO, PATIO Y BLOQUE VECINO SEGÚN LA LÁMINA 11 (PROYECCIÓN PARALELA).", 15.5)
    S.scalebar(EW - 110, 26.0, 20, 2.0, 0.5)
    return S


# ===================================================================== SALIDA
def export(sheets, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy, LineweightPolicy

    os.makedirs(outdir, exist_ok=True)
    # imágenes raster (plantas DB-HR): entidad IMAGE en el DXF, ruta relativa a la carpeta salida/
    for code, rel, X0, Y0, X1, Y1, pw, ph in IMGS:
        idef = OUT.doc.add_image_def(filename=rel, size_in_pixel=(pw, ph))
        e = OUT.msp.add_image(idef, insert=(X0, Y0), size_in_units=(X1 - X0, Y1 - Y0),
                              dxfattribs={"layer": "D-IMAGEN"} if "D-IMAGEN" in OUT.doc.layers else {})
        OUT.owner[e.dxf.handle] = code
    dxf = os.path.join(outdir, "SC_seccion_constructiva.dxf")
    OUT.doc.saveas(dxf)
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_scaling=1.0, min_lineweight=0.05)
    grupos = [("ENTREGA_seccion_constructiva_y_DB-HR.pdf", [S for S in sheets if S.code == "L-02" and getattr(S, "idx", 0) == 46]
               + [S for S in sheets if S.code == "L-03"]),
              ("ENTREGA_L-02_L-03.pdf", [S for S in sheets if S.code in ("L-02", "L-03") and getattr(S, "idx", 0) != 46]),
              ("SECCION_A-A_formato_A3.pdf", [S for S in sheets if S.code.startswith("A3-")]),
              ("SECCION_A-A_A1_vertical_E1-20.pdf", [S for S in sheets if S.code == "A1-V"]),
              ("EXTRA_detalles_SC-01_SC-06.pdf", [S for S in sheets if S.code.startswith("SC-")])]
    pdfs = []
    for name, grp in grupos:
        if not grp:
            continue
        pdf = os.path.join(outdir, name)
        with PdfPages(pdf, metadata={"Title": "Construcción 3 · Sección constructiva y protección frente al ruido", "Author": "Jordi Miquel García", "Creator": None, "Producer": None}) as pp:
            for S in grp:
                fig = plt.figure(figsize=(S.W / 25.4, getattr(S, 'H', SH) / 25.4))
                ax = fig.add_axes([0, 0, 1, 1])
                for code, rel, X0, Y0, X1, Y1, pw, ph in IMGS:
                    if code == S.code:
                        ax.imshow(Image.open(os.path.join(outdir, rel)), extent=(X0, X1, Y0, Y1),
                                  zorder=0, interpolation="antialiased")
                ctx = RenderContext(OUT.doc)
                code = S.code
                Frontend(ctx, MatplotlibBackend(ax, adjust_figure=False), config=cfg).draw_layout(
                    OUT.msp, finalize=True,
                    filter_func=lambda e, c=code: e.dxftype() != "IMAGE" and OUT.owner.get(e.dxf.handle) == c)
                ax.set_xlim(S.ox, S.ox + mm(S.W)); ax.set_ylim(S.oy, S.oy + mm(getattr(S, 'H', SH)))
                ax.set_aspect("equal"); ax.axis("off")
                pp.savefig(fig, dpi=300)
                fig.savefig(os.path.join(outdir, "%s.png" % S.code), dpi=int(os.environ.get("SC_DPI", "110")))
                plt.close(fig)
                print("lámina", S.code)
        pdfs.append(pdf)
    return dxf, pdfs


def modelo_1a1(x=None):
    """el modelo completo a escala real junto a las láminas (sin etiqueta: no va al PDF)"""
    OUT.tag = None
    X = mm(NSHEETS * 1300.0 + 200) if x is None else x
    v = View(1500, -5700, 14000, 20200, X=X, Y=0, k=1.0, breaks=False)
    v.render(OUT, SM.M)
    OUT.txt(X, mm(-14), "MODELO 1:1 (mm) · SECCIÓN CONSTRUCTIVA COMPLETA · ORIGEN DE COORDENADAS = SECCION1.DWG",
            mm(5), "D-TEXTO")


if __name__ == "__main__":
    only = sys.argv[1:]
    fns = [sc00, sc_hr, sc01, sc02, sc03, sc04, sc05, sc06]
    sheets = [f() for f in fns if not only or f.__name__[2:].strip('_') in only]
    if not only or "a3" in only:
        sheets += a3_serie()
        sheets.append(sc_vertical())
        sheets.append(sc_entrega())
    if not only:
        modelo_1a1()
    export(sheets, os.path.join(HERE, "salida"))
