# -*- coding: utf-8 -*-
"""
LÁMINAS A1 DE LA SECCIÓN CONSTRUCTIVA (DXF + PDF + PNG)

Las láminas se dibujan en espacio modelo a escala x20 (1 mm de papel = 20
unidades): al trazar a 1:20 cada marco es un A1 (841 x 594). Las vistas a 1:10
se amplían x2 dentro del mismo marco y el esquema general a 1:100 se reduce x0,2.

  SC-01  Sección constructiva tipo · fachada ESTE (viviendas, balcones, piel móvil)   E 1/20
  SC-02  Sección constructiva tipo · fachada OESTE (galería, terraza ajardinada)     E 1/20
  SC-03  Arranques: patio sobre sótano / muro de sótano y cimentación               E 1/20
  SC-04  Detalles: sumideros, jardinera, umbral con Isokorb, borde de balcón        E 1/10
  SC-05  Esquema general, evacuación de pluviales, transmitancias y leyenda         E 1/100

Uso:  python3 sc_laminas.py            -> salida/SC_seccion_constructiva.dxf / .pdf / png
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sc_lib import Out, View, Model, PAPER, leaders, nivel, cota_v, cota_h, flecha, MAT
import sc_modelo as SM
from sc_modelo import (SAT, ROOF, PT, XP0, XP1, XW, XW_INT, XE, XC0, XC1, XB1, BAJ_X, BG_X,
                       L7, t7, SUM_T, TER, fp, XJ0, SUBS_TOP, RT, SUM_R, fpr, PAT_S, fpp, ZT, ZB, WX0, WX1)

OUT = Out()
SW, SH = 841.0, 594.0
H_TXT = 1.6          # altura de rotulación de llamadas (mm papel)
GAP = 3.7            # separación mínima entre filas de llamadas
NSHEETS = 5
AUTOR = "JORDI MIQUEL GARCÍA · GRUPO C · CURSO 25/26"


def mm(v):
    return PAPER(v)


# ===================================================================== LÁMINA
class Sheet:
    def __init__(self, idx, code, title, subtitle, escala):
        self.idx, self.code = idx, code
        self.ox, self.oy = mm(idx * 1000.0), 0.0
        OUT.tag = code
        self._frame(title, subtitle, escala)

    def P(self, x, y):
        return (self.ox + mm(x), self.oy + mm(y))

    def line(self, pts, layer="D-MARCO-FINO", close=False):
        return OUT.lw([self.P(*p) for p in pts], layer, close=close)

    def rect(self, x0, y0, x1, y1, layer="D-MARCO-FINO"):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, close=True)

    def text(self, x, y, s, h, align="LEFT", layer="D-TEXTO", rot=0):
        X, Y = self.P(x, y)
        return OUT.txt(X, Y, s, mm(h), layer, align=align, rot=rot)

    def view(self, c, x, y, k=1.0, **kw):
        v = View(*c, X=self.ox + mm(x), Y=self.oy + mm(y), k=k, **kw)
        v.render(OUT, SM.M)
        return v

    # --- marco y cabecera (estilo de las láminas de referencia: limpio, gris)
    def _frame(self, title, subtitle, escala):
        self.rect(0, 0, SW, SH, "D-MARCO-FINO")
        self.rect(8, 8, SW - 8, SH - 8, "D-MARCO")
        self.line([(8, SH - 40), (SW - 8, SH - 40)], "D-MARCO")
        self.text(18, SH - 24, title, 5.2)
        self.text(18, SH - 32.5, subtitle, 2.3)
        # bloque derecho
        xr = SW - 62
        self.text(xr, SH - 19, "SECCIÓN CONSTRUCTIVA  " + escala, 3.4, "RIGHT")
        self.text(xr, SH - 25.5, "CONSTRUCCIÓN 3 · ETSAG · PROF. FERNANDO ACALE", 1.9, "RIGHT")
        self.text(xr, SH - 30.0, "VIVIENDAS EN ZAIDÍN – CAMPUS DE LA SALUD, GRANADA · ZONA CLIMÁTICA C3", 1.9, "RIGHT")
        self.text(xr, SH - 34.5, AUTOR, 1.9, "RIGHT")
        self.line([(SW - 56, SH - 40), (SW - 56, SH - 8)], "D-MARCO")
        self.text(SW - 32, SH - 27, self.code, 7.5, "MIDDLE")
        self.text(SW - 32, SH - 35, "HOJA %d / %d" % (self.idx + 1, NSHEETS), 1.9, "MIDDLE")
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


# =========================================================== SC-01 · ESTE
def sc01():
    S = Sheet(0, "SC-01", "SECCIÓN CONSTRUCTIVA TIPO · FACHADA ESTE",
              "VIVIENDAS: FORJADO INFERIOR (P6) · FACHADA CON CORREDERA Y BALCÓN · FORJADO SUPERIOR (P7) · ENCUENTRO CON CUBIERTA AJARDINADA",
              "E 1/20")
    ytop = S.panel(18, SW - 18, SH - 52, "SECCIÓN 1",
                   "CRUJÍA ESTE · VIVIENDA / BALCÓN / PIEL MÓVIL DE LAMAS",
                   ["SECCIÓN A-A' (SECCION1.DWG) · PLANTAS 6ª Y 7ª + CUBIERTA +25,00 · LA PLANTA TIPO (1ª–5ª) SE RESUELVE IGUAL",
                    "LOSA MACIZA HA-30 e=30 cm · VOLADIZOS e=20 cm CON SCHÖCK ISOKORB T TIPO K · CORREDERA ELEVABLE CORTIZO 4600 HI · CELOSÍA CORREDERA TIPO RENSON LOGGIA"],
                   "E 1/20")
    c = (8400, 18450, 13760, 25950)
    V = S.view(c, 300, 86)
    L6, L7_ = SAT(6), SAT(7)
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
        (12300, ROOF - 200, "VUELO DE LOSA HA e=20 cm (ALERO SOBRE EL BALCÓN DE PLANTA 7ª)"),
        (11340, RT - 100, "SCHÖCK ISOKORB T TIPO K X80 H200 REI120 EN EL VUELO DE CUBIERTA"),
        (13254, L7_ + 2740, "MÉNSULA DE ACERO GALVANIZADO ANCLADA AL CANTO DEL VUELO"),
        (13335, L7_ + 2660, "CARRIL SUPERIOR SUSPENDIDO + CARRO CON RODAMIENTOS (SISTEMA TIPO RENSON LOGGIA)"),
        (13335, L7_ + 1700, "PIEL MÓVIL: PANEL CORREDERO DE CELOSÍA · BASTIDOR DE ALUMINIO 40x70\n+ LAMAS VERTICALES DE MADERA DE CEDRO 30x70 (ACCIONAMIENTO MANUAL)"),
        (13240, L7_ + 1008, "PASAMANOS DE MADERA 80x45 A +1,10 m SOBRE EL SOLADO"),
        (13259, L7_ + 500, "BARANDILLA: PLETINAS DE ACERO 50x12 GALVANIZADO Y LACADO ANCLADAS AL CANTO"),
        (13335, L7_ - 124, "GUÍA INFERIOR EN T 12,5 mm SOBRE MÉNSULA DE ACERO ANCLADA AL CANTO"),
        (13251, L7_ - 140, "PERFIL DE BORDE DE ALUMINIO CON GOTERÓN (TIPO SCHLÜTER BARA-RT)"),
        (12400, L6 - 71, "SOLADO EXTERIOR DE GRES PORCELÁNICO C3 ANTIDESLIZANTE SOBRE MORTERO e=3 cm"),
        (12400, L6 - 111, "IMPERMEABILIZACIÓN ESTERDAN 40 P ELAST ADHERIDA, REMONTE BAJO EL CERCO DE LA CARPINTERÍA"),
        (11490, L6 - 55, "CANALETA DE DRENAJE INOX CON REJILLA FRENTE A LA CORREDERA (CORTIZO)"),
        (13200, L6 - 211, "ANCLAJE QUÍMICO M12 DE LAS PLETINAS DE LA BARANDILLA"),
        (12300, L6 - 230, "LOSA DE BALCÓN HA e=20 cm CON PENDIENTE 1,5 % HACIA EL BORDE Y GOTERÓN"),
        (11340, L6 - 200, "SCHÖCK ISOKORB T TIPO K-M?-V1-REI120-CV35-X80-H200 (ROTURA DE PUENTE TÉRMICO)"),
    ]
    S.label(V, right, "R", SW - 18, ymin=36, ymax=520)
    # niveles, cotas y rótulos de espacios
    S.nivel(V, 8700, L6, "+19,00  P6", "R", 20)
    S.nivel(V, 8700, L7_, "+22,00  P7", "R", 20)
    S.nivel(V, 12600, PT, "+25,60", "L", 14)
    S.cota(V, 8470, L6, L7_, "3,00")
    S.cota(V, 8560, L7_, L7_ + 2500, "2,50 LIBRE")
    S.tag(V, 9700, L6 + 1500, "VIVIENDA · PLANTA 6ª")
    S.tag(V, 9700, L7_ + 1500, "VIVIENDA · PLANTA 7ª")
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
    S = Sheet(1, "SC-02", "SECCIÓN CONSTRUCTIVA TIPO · FACHADA OESTE Y TERRAZA AJARDINADA",
              "GALERÍA DE ACCESO (P6) · FACHADA DE DOBLE HOJA CON TRASDOSADO PLADUR · TERRAZA COMUNITARIA AJARDINADA +22,00 · CUBIERTA AJARDINADA Y SUMIDERO",
              "E 1/20")
    S.panel(18, SW - 18, SH - 52, "SECCIÓN 2",
            "CRUJÍA OESTE · GALERÍA / TERRAZA AJARDINADA / CUBIERTA",
            ["SECCIÓN A-A' (SECCION1.DWG) · PLANTAS 6ª Y 7ª + CUBIERTA +25,00 · RECORRIDO DEL AGUA: CUBIERTA → SUMIDERO → BAJANTE DN110 EN PATINILLO;",
             "TERRAZA Y GALERÍAS → SUMIDERO / CANALETA → BAJANTE DN90 ADOSADA AL PETO → COLECTOR COLGADO EN SÓTANO (VER SC-05)"],
            "E 1/20")
    c = (1850, 18450, 6300, 25950)
    V = S.view(c, 330, 86)
    L6, L7_ = SAT(6), SAT(7)
    sill7, head7 = L7_ + 1000, L7_ + 2480
    sill6 = L6 + 1000
    left = [
        (4350, PT + 12, "ALBARDILLA DE ALUMINIO PLEGADO CON GOTERÓN SOBRE XPS"),
        (4312, ROOF + 250, "HOJA EXTERIOR DE LADRILLO PERFORADO 1/2 PIE (11,5 cm) PASANTE HASTA CORONACIÓN"),
        (4330, ROOF - 250, "LLAVES DE ATADO DE ACERO INOXIDABLE DE LA HOJA EXTERIOR AL CANTO DEL FORJADO"),
        (4300, head7 + 24, "CARGADERO: ANGULAR L 100.8 GALVANIZADO COLGADO DEL FORJADO"),
        (4411, L7_ + 1800, "VENTANA OSCILOBATIENTE DE ALUMINIO RPT (CORTIZO COR-70) + VIDRIO 4/16 Ar/4 BAJO EMISIVO"),
        (4290, sill7 - 20, "VIERTEAGUAS DE PIEDRA ARTIFICIAL CON GOTERÓN (PTE. 10 %) SOBRE LÁMINA"),
        (4236, SUBS_TOP + 236, "REMONTE DE LA LÁMINA ANTIRRAÍCES 20 cm SOBRE SUSTRATO + PERFIL DANOSA + SELLADO"),
        (3850, SUBS_TOP + 230, "VEGETACIÓN ARBUSTIVA / TAPIZANTE DE BAJO CONSUMO HÍDRICO"),
        (3800, L7_ + 200, "SUSTRATO DANOGREEN (SEMI-INTENSIVO) e=25–33 cm"),
        (3644, L7_ + 260, "PERFIL DE CONTENCIÓN EN L DE ACERO GALVANIZADO PERFORADO h=40 cm"),
        (2270, L7_ + 1157, "PASAMANOS DE MADERA A +1,10 m SOBRE EL PAVIMENTO DE LA TERRAZA"),
        (2276, L7_ + 900, "BARANDILLA DE PLETINAS DE ACERO SOBRE EL PETO"),
        (2270, t7 + 708, "ALBARDILLA DE ALUMINIO PLEGADO SOBRE EL PETO"),
        (2270, t7 + 400, "PETO DE HORMIGÓN ARMADO e=10 cm"),
        (3000, TER - 10, "PAVIMENTO FLOTANTE: BALDOSA PORCELÁNICA 60x60x2 cm, JUNTA ABIERTA 3 mm"),
        (3040, L7_ - 20, "PLOTS REGULABLES DE POLIPROPILENO (APOYO ≥ 400 cm²)"),
        (3900, fp(3900) + 30, "DANODREN JARDÍN (DRENAJE Y RETENCIÓN) + GEOTEXTIL FILTRANTE DANOFELT PY 200"),
        (2560, fp(SUM_T) + 17, "SUMIDERO DE PVC CON CAZOLETA DE EPDM DANOSA SOLDADA A LA BICAPA + REJILLA REGISTRABLE"),
        (2900, fp(2900) + 9, "GEOTEXTIL ANTIPUNZONANTE DANOFELT PY 200"),
        (2900, fp(2900) + 4, "IMPERMEABILIZACIÓN BICAPA GLASDAN 40 P ELAST + ESTERDAN PLUS 50/GP ELAST VERDE JARDÍN"),
        (3100, t7 + 12, "FORMACIÓN DE PENDIENTES 1,5 % CON HORMIGÓN ALIGERADO"),
        (3000, L7_ - 200, "VOLADIZO DE HA e=20 cm (GALERÍA P6 / TERRAZA COMUNITARIA P7)"),
        (2480, L7_ - 467, "CODO DE PVC Y CONEXIÓN DEL SUMIDERO A LA BAJANTE"),
        (4300, L6 + 2690, "JUNTA ELÁSTICA BAJO EL FORJADO: FONDO DE JUNTA + SELLADO"),
        (4247, L6 + 1500, "REVESTIMIENTO MONOCAPA e=15 mm"),
        (4312, L6 + 600, "HOJA EXTERIOR LP 1/2 PIE APOYADA EN EL VOLADIZO, POR FUERA DEL ISOKORB"),
        (BG_X - 45, L6 + 1500, "BAJANTE VISTA DE ACERO GALVANIZADO DN90 ADOSADA AL PETO (TERRAZA + GALERÍAS) HASTA EL COLECTOR"),
        (2270, L6 + 1057, "PASAMANOS DE MADERA A +1,10 m"),
        (4247, L6 - 20, "ZÓCALO DE MORTERO HIDRÓFUGO h=15 cm + LÁMINA ANTICAPILARIDAD BAJO LA HOJA EXTERIOR"),
        (3300, L6 - 46, "SOLADO DE GRES C3 + MORTERO CON PTE. 1 % HACIA LA CANALETA"),
        (3300, L6 - 96, "IMPERMEABILIZACIÓN ADHERIDA CON REMONTE EN PETO Y FACHADA"),
        (2375, L6 - 65, "CANALETA LINEAL INOX CON REJILLA JUNTO AL PETO"),
        (3000, L6 - 230, "VOLADIZO DE GALERÍA HA e=20 cm"),
        (4410, L6 - 200, "SCHÖCK ISOKORB T TIPO K X80 H200 (CONTINUIDAD DEL AISLAMIENTO DE CÁMARA)"),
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
        (4800, ROOF - 515, "CODO DE CONEXIÓN SUMIDERO–BAJANTE BAJO EL FORJADO"),
        (xr, L7_ + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW + LANA MINERAL 40"),
        (4410, L7_ + 2700, "LANA MINERAL 80 mm EN CÁMARA (λ=0,035 W/mK)"),
        (4645, L7_ + 1700, "BAJANTE DE PLUVIALES PVC DN110 CON AISLAMIENTO ACÚSTICO FONODAN BJ (PATINILLO)"),
        (4860, L7_ + 1300, "CAJEADO DEL PATINILLO: PLADUR 2x12,5 SOBRE MONTANTE 48 + LANA MINERAL"),
        (4505, sill7 - 8, "ALFÉIZAR INTERIOR DE PLACA PLADUR + SELLADO"),
        (4495, L7_ + 450, "TRASDOSADO AUTOPORTANTE PLADUR 95 (70-35) MW [70 + 2x12,5]\nSOBRE BANDA ESTANCA Y CANAL 70"),
        (xr, L7_ - 5, "PAVIMENTO DE GRES 10 mm + ADHESIVO"),
        (xr, L7_ - 50, "MORTERO DE RECRECIDO e=75 mm"),
        (xr, L7_ - 95, "LÁMINA ANTIIMPACTO IMPACTODAN 10"),
        (4620, L7_ - 125, "COLLARÍN INTUMESCENTE EN EL PASO DE FORJADO (SECTORIZACIÓN)"),
        (xr, L7_ - 250, "LOSA MACIZA HA-30 e=30 cm"),
        (xr, L6 + 2508, "FALSO TECHO PLADUR T-45 / 1x15 MW"),
        (4495, sill6 - 400, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (xr, L6 - 50, "SUELO TIPO (ÍDEM P7)"),
    ]
    S.label(V, right, "R", SW - 18, ymin=36, ymax=520)
    S.nivel(V, 6250, L6, "+19,00  P6", "L", 18)
    S.nivel(V, 6250, L7_, "+22,00  P7", "L", 18)
    S.nivel(V, 3500, TER, "+22,08 TERRAZA", "L", 18)
    S.nivel(V, 3500, L6 - 55, "+18,95 GALERÍA", "L", 18)
    S.nivel(V, 4100, PT, "+25,60", "L", 12)
    S.cota(V, 6180, L6, L7_, "3,00")
    S.cota(V, 6100, L7_, L7_ + 2500, "2,50 LIBRE")
    S.tag(V, 5550, L6 + 1500, "VIVIENDA · P6")
    S.tag(V, 5550, L7_ + 1500, "VIVIENDA · P7")
    S.tag(V, 3150, L6 + 1500, "GALERÍA DE ACCESO P6")
    S.tag(V, 2950, L7_ + 1700, "TERRAZA COMUNITARIA AJARDINADA P7")
    S.flecha(V, 3450, TER + 70, 180, "PTE. 1,5 % BAJO PAVIMENTO", L=14)
    S.flecha(V, 6000, PT - 260, 180, "PTE. 1,5 %", L=10)
    S.flecha(V, 3900, L6 + 70, 180, "PTE. 1 %", L=10)
    S.nota("COTAS EN METROS. LAS LÁMINAS IMPERMEABLES REMONTAN ≥ 20 cm SOBRE EL ACABADO EN PETOS Y FACHADA (DB-HS 1, 2.4.4.1.2). "
           "LA TERRAZA Y LA GALERÍA SON EXTERIORES: NO FORMAN PARTE DE LA ENVOLVENTE TÉRMICA (SIN AISLAMIENTO).")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    return S


# =========================================================== SC-03 · ARRANQUES
def sc03():
    S = Sheet(2, "SC-03", "ARRANQUES · PATIO SOBRE SÓTANO, MURO DE SÓTANO Y CIMENTACIÓN",
              "PLANTA BAJA ±0,00 SOBRE GARAJE (LOCAL NO HABITABLE) · PATIO EXTERIOR SOBRE SÓTANO · MURO DE SÓTANO CON IMPERMEABILIZACIÓN Y DRENAJE DANOSA MUR1",
              "E 1/20")
    mid = SW / 2
    S.line([(mid, 34), (mid, SH - 48)], "D-MARCO-FINO")
    S.panel(18, mid - 10, SH - 52, "DETALLE 3", "ARRANQUE FACHADA OESTE · PATIO",
            ["PATIO SOBRE SÓTANO: PENDIENTE 1,5 % A SUMIDERO, BICAPA, PAVIMENTO FLOTANTE",
             "PB: DOBLE HOJA CON TRASDOSADO PLADUR · TECHO DEL GARAJE AISLADO (LANA 60)"], "E 1/20")
    V = S.view((1650, -1250, 5500, 4300), 125, 160)
    left = [
        (2270, 4157 - 100 + 3, "PASAMANOS DE MADERA (GALERÍA P1)"),
        (2270, 3600 + 400, "PETO DE HA e=10 cm"),
        (2375, 3935, "CANALETA INOX DE GALERÍA"),
        (3000, 3780, "VOLADIZO DE GALERÍA P1 CON ISOKORB"),
        (4300, 3690, "JUNTA ELÁSTICA BAJO VOLADIZO"),
        (4300, 3504, "CARGADERO L 100.8 GALVANIZADO"),
        (4411, 2200, "VENTANA ALUMINIO RPT COR-70"),
        (4290, 980, "VIERTEAGUAS DE PIEDRA ARTIFICIAL"),
        (4312, 500, "HOJA EXTERIOR LP 1/2 PIE + MONOCAPA"),
        (4247, -20, "ZÓCALO HIDRÓFUGO h=15 cm"),
        (4237, 100, "REMONTE DE LA BICAPA ≥ 15 cm"),
        (2700, -30, "BALDOSA 60x60x2 SOBRE PLOTS"),
        (2520, -55, "PLOTS REGULABLES"),
        (3300, fpp(PAT_S) + 16, "SUMIDERO CON CAZOLETA EPDM"),
        (2700, fpp(2700) + 9, "GEOTEXTIL DANOFELT PY 200"),
        (2700, fpp(2700) + 4, "BICAPA GLASDAN 40 P + ESTERDAN 40 P"),
        (2100, -92, "HORMIGÓN ALIGERADO DE PENDIENTES"),
        (2600, -250, "LOSA DE HA e=30 cm (TECHO DE SÓTANO)"),
        (BG_X - 45, 1500, "BAJANTE DN90 DE GALERÍAS"),
        (PAT_S - 42, -600, "DESAGÜE DEL SUMIDERO AL COLECTOR"),
    ]
    S.label(V, left, "L", 22, ymin=40, ymax=505, gap=3.5)
    xr = 5300
    right = [
        (xr, 3508, "FALSO TECHO PLADUR T-45 / 1x15 MW"),
        (4410, 2900, "LANA MINERAL 80 EN CÁMARA"),
        (4495, 600, "TRASDOSADO PLADUR 95 (70-35) MW"),
        (4645, 1800, "BAJANTE PVC DN110 + FONODAN BJ"),
        (4860, 1200, "CAJEADO PLADUR 2x12,5"),
        (xr, -5, "GRES + ADHESIVO"),
        (xr, -50, "MORTERO DE RECRECIDO 75"),
        (xr, -95, "IMPACTODAN 10"),
        (xr, -250, "LOSA DE HA e=30 cm"),
        (xr, -430, "LANA MINERAL 60 BAJO FORJADO\n(TECHO DEL GARAJE, UT ≤ 0,70)"),
        (xr, -466, "PLACA DE ACABADO FIJADA A LA LOSA"),
        (5050, -740, "COLECTOR COLGADO PVC DN160 · PTE. 1,5 %"),
        (4645, -650, "BAJANTE AL COLECTOR (REGISTRO)"),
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
    V2 = S.view((9950, -1250, 13900, 4300), xv, 160)
    V3 = S.view((9950, -5250, 13900, -3700), xv, 72)
    lft = [
        (10400, 3508, "FALSO TECHO PLADUR T-45 (h=3,50)"),
        (11203, 3500, "CIERRE DEL CAPIALZADO PLADUR"),
        (11371, 1700, "CORREDERA ELEVABLE CORTIZO 4600 HI"),
        (11330, -36, "CERCO INFERIOR SOBRE PREMARCO Y RECRECIDO"),
        (10400, -5, "GRES + MORTERO 75 + IMPACTODAN 10"),
        (10400, -250, "LOSA DE HA e=30 cm"),
        (10400, -430, "LANA MINERAL 60 + PLACA DE ACABADO"),
        (11070, -800, "RETORNO DEL AISLAMIENTO EN EL MURO (60 cm)"),
        (11250, -1150, "MURO DE SÓTANO HA-30 e=30 cm"),
    ]
    S.label(V2, lft, "L", mid + 14, ymin=200, ymax=505, gap=3.5)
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
    S.label(V3, lft3, "L", mid + 14, ymin=36, ymax=150, gap=3.5)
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
    S.label(V2, rgt, "R", SW - 22, ymin=200, ymax=505, gap=3.5)
    rgt3 = [
        (11412, -3950, "LÁMINA NODULAR DANODREN H15 PLUS"),
        (11404, -4150, "BANDA DE REFUERZO E 30 P ELAST EN EL ENCUENTRO"),
        (12250, -4400, "GRAVA FILTRANTE ENVUELTA EN DANOFELT PY 200"),
        (12200, -4700, "TUBO DRENANTE TUBODAN DN160"),
        (13300, -5000, "TERRENO NATURAL"),
    ]
    S.label(V3, rgt3, "R", SW - 22, ymin=36, ymax=150, gap=3.5)
    S.nivel(V2, 10150, 0, "±0,00 PB", "R", 14)
    S.nivel(V2, 13700, -20, "-0,02", "L", 10)
    S.nivel(V3, 10150, -4000, "-4,00 SÓTANO", "R", 18)
    S.tag(V2, 10600, 1800, "LOCAL · PB")
    S.tag(V2, 12800, 1800, "ACERA")
    S.tag(V2, 10450, -900, "GARAJE")
    S.nota("COTAS EN METROS. EL TRAMO INTERMEDIO DEL MURO SE INTERRUMPE (CONTINUIDAD IDÉNTICA). EL FORJADO DE PB SOBRE EL GARAJE SE AÍSLA POR SU CARA INFERIOR.")
    S.scalebar(SW - 150, 13.0, 20, 2.0, 0.5)
    return S


# =========================================================== SC-04 · DETALLES 1/10
def sc04():
    S = Sheet(3, "SC-04", "DETALLES CONSTRUCTIVOS · E 1/10",
              "SUMIDERO DE CUBIERTA AJARDINADA · JARDINERA DE TERRAZA · UMBRAL DE CORREDERA CON ISOKORB · BORDE DE BALCÓN CON PIEL MÓVIL",
              "E 1/10 · 1/5")
    mid, ym = SW / 2, 300
    S.line([(mid, 34), (mid, SH - 48)], "D-MARCO-FINO")
    S.line([(18, ym), (SW - 18, ym)], "D-MARCO-FINO")
    K = 2.0
    # D5 sumidero cubierta
    S.panel(18, mid - 10, SH - 52, "DETALLE 5", "SUMIDERO DE CUBIERTA AJARDINADA",
            ["CAZOLETA DANOSA DE EPDM SOLDADA A LA BICAPA + PARAGRAVILLAS (DANOSA EXT1)"], "E 1/10")
    V = S.view((4380, 24420, 5620, 25700), 150, 340, k=K)
    it = [
        (4525, 25500, "PETO HA e=15 cm"),
        (4604, PT - 95, "PERFIL DANOSA + SELLADO"),
        (4608, 25300, "REMONTE BICAPA ≥ 20 cm"),
        (4300 + 330, ROOF - 250, "LOSA HA e=30 cm"),
        (4700, 24600, "BAJANTE PVC DN110"),
        (4800, ROOF - 515, "CODO DE CONEXIÓN"),
        (4620, 24480, "COLLARÍN INTUMESCENTE"),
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
    V = S.view((3420, 21560, 4700, 22780), mid + 140, 340, k=K)
    it = [
        (3850, SUBS_TOP + 200, "VEGETACIÓN"),
        (3700, L7 + 250, "SUSTRATO e=25–33 cm"),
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
        (4247, L7 + 700, "MONOCAPA e=15"),
        (4312, L7 + 600, "HOJA EXTERIOR LP 11,5"),
        (4410, L7 + 500, "LANA MINERAL 80"),
        (4495, L7 + 400, "TRASDOSADO PLADUR 95 MW"),
        (4410, t7 - 100, "ISOKORB T TIPO K X80"),
        (4600, L7 - 50, "SUELO INTERIOR P7"),
    ]
    S.label(V, it, "R", SW - 22, ymin=340, ymax=500, gap=3.4)
    # D7 umbral corredera P7
    L = SAT(7)
    S.panel(18, mid - 10, ym - 10, "DETALLE 7", "UMBRAL DE LA CORREDERA Y ARRANQUE DEL BALCÓN",
            ["CORTIZO 4600 HI CON CANALETA DE DRENAJE · ISOKORB T TIPO K EN EL PLANO DE LA CÁMARA"], "E 1/10")
    V = S.view((10900, L - 420, 12100, L + 320), 150, 110, k=K)
    it = [
        (11371, L + 250, "HOJA CORREDERA + VIDRIO 4+4/16/6"),
        (11330, L - 36, "CERCO INFERIOR (CARRIL ELEVABLE)"),
        (11330, L - 66, "PREMARCO DE ALUMINIO"),
        (11330, L - 85, "RECRECIDO DE NIVELACIÓN"),
        (11000, L - 5, "GRES 10 + ADHESIVO"),
        (11000, L - 50, "MORTERO 75"),
        (11000, L - 95, "IMPACTODAN 10"),
        (11000, L - 250, "LOSA HA e=30 cm"),
        (11340, L - 360, "TECHO P6 / CAPIALZADO"),
    ]
    S.label(V, it, "L", 22, ymin=40, ymax=255, gap=3.4)
    it = [
        (11490, L - 55, "CANALETA INOX CON REJILLA"),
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
            ["CARRIL SUPERIOR DE LA CELOSÍA P6 + GUÍA INFERIOR DE LA CELOSÍA P7 · BARANDILLA"], "E 1/5")
    V = S.view((12880, L - 560, 13560, L + 220), mid + 140, 56, k=4.0)
    it = [
        (13240, L + 200, "BALAUSTRES DE MADERA (PROYECCIÓN)"),
        (13050, L - 75, "GRES C3 + MORTERO"),
        (13050, L - 116, "LÁMINA IMPERMEABLE"),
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
        (13335, L - 450, "TRAVESAÑO SUPERIOR (CELOSÍA P6)"),
    ]
    S.label(V, it, "R", SW - 22, ymin=40, ymax=255, gap=3.4)
    S.nota("LOS DETALLES AMPLÍAN LAS SECCIONES SC-01 Y SC-02 (MISMA GEOMETRÍA). DESIGNACIÓN COMPLETA DEL ISOKORB SEGÚN CÁLCULO: T TIPO K-M?-V1-REI120-CV35-X80-H200.")
    S.scalebar(SW - 150, 13.0, 10, 1.0, 0.25)
    return S


# =========================================================== SC-05 · ESQUEMA + TABLAS
FACHADA = [("Rse", None, None, 0.04),
           ("Monocapa de mortero", 15, 1.30, None),
           ("Ladrillo perforado 1/2 pie (CAT-EC)", 115, None, 0.21),
           ("Lana mineral en cámara", 80, 0.035, None),
           ("Cámara de aire no ventilada", 10, None, 0.15),
           ("Lana mineral Pladur MW (montante 70)", 70, 0.037, None),
           ("Placa Pladur 2x12,5", 25, 0.25, None),
           ("Rsi", None, None, 0.13)]
CUBIERTA = [("Rse", None, None, 0.04),
            ("Sustrato Danogreen Terra (húmedo)", 60, 0.60, None),
            ("XPS Danopren TR", 100, 0.034, None),
            ("Bicapa + geotextiles", 10, None, 0.00),
            ("Hormigón aligerado (e medio)", 60, 0.43, None),
            ("Losa HA-30", 300, 2.30, None),
            ("Cámara falso techo (> 5 cm)", 70, None, 0.16),
            ("Lana mineral 40", 40, 0.037, None),
            ("Placa Pladur 15", 15, 0.25, None),
            ("Rsi (flujo ascendente)", None, None, 0.10)]
SUELO = [("Rsi (flujo descendente)", None, None, 0.17),
         ("Gres porcelánico", 10, 1.30, None),
         ("Mortero de recrecido", 75, 1.30, None),
         ("IMPACTODAN 10 (PE espumado)", 10, 0.040, None),
         ("Losa HA-30", 300, 2.30, None),
         ("Lana mineral bajo forjado", 60, 0.035, None),
         ("Placa de acabado", 12, 0.25, None),
         ("Rse = Rsi (local no habitable)", None, None, 0.17)]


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
             ("nod", "LÁMINA NODULAR / DRENANTE"), ("agua", "BAJANTE / RECORRIDO DEL AGUA")]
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
    S = Sheet(4, "SC-05", "ESQUEMA GENERAL · EVACUACIÓN DE PLUVIALES · TRANSMITANCIAS",
              "SITUACIÓN DE LAS SECCIONES Y DETALLES EN LA SECCIÓN A-A' · RECORRIDO DEL AGUA · CÁLCULO DE U (CTE DB-HE 2019) · LEYENDA · FUENTES",
              "E 1/100")
    S.panel(18, 250, SH - 52, "ESQUEMA", "SECCIÓN A-A' (CRUJÍA)", ["SITUACIÓN DE SC-01…SC-04 Y RED DE PLUVIALES"], "E 1/100")
    k = 0.2
    c = (1650, -5400, 13950, 26100)
    V = S.view(c, 70, 140, k=k, simple=True, breaks=False)
    # marcos de situación
    def marco(x0, y0, x1, y1, s, side="R"):
        p0 = V.T(x0, y0); p1 = V.T(x1, y1)
        OUT.lw([p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], "D-OCULTO", close=True, ltscale=0.25)
        if side == "R":
            OUT.txt(p1[0] + mm(1.2), p1[1] - mm(2.2), s, mm(1.8), "D-TEXTO", align="LEFT")
        else:
            OUT.txt(p0[0] - mm(1.2), p1[1] - mm(2.2), s, mm(1.8), "D-TEXTO", align="RIGHT")
    marco(8400, 18450, 13760, 25950, "SC-01")
    marco(1850, 18450, 6300, 25950, "SC-02", "L")
    marco(1650, -1250, 5500, 4300, "D3", "L")
    marco(9950, -5250, 13900, 4300, "D4")
    marco(4380, 24420, 5620, 25700, "D5", "L")
    marco(3420, 21560, 4700, 22780, "D6", "L")
    marco(10900, L7 - 420, 12100, L7 + 320, "D7", "L")
    marco(12880, L7 - 560, 13560, L7 + 260, "D8")
    # niveles
    for n in range(8):
        X, Y = V.T(13950, SAT(n))
        OUT.lw([(X, Y), (X + mm(4), Y)], "D-NIVELES")
        OUT.txt(X + mm(5), Y - mm(0.7), ("+%d,%02d" % (SAT(n) // 1000, (SAT(n) % 1000) // 10)) if n else "±0,00", mm(1.6), "D-NIVELES")
    for yv, s in ((ROOF, "+25,00"), (PT, "+25,60"), (-4000, "-4,00")):
        X, Y = V.T(13950, yv)
        OUT.lw([(X, Y), (X + mm(4), Y)], "D-NIVELES")
        OUT.txt(X + mm(5), Y - mm(0.7), s, mm(1.6), "D-NIVELES")
    # recorrido del agua (flechas azules)
    def fl(x, y, ang, L=5):
        X, Y = V.T(x, y)
        flecha(OUT, X, Y, ang, L=mm(L))
    fl(9000, PT - 250, 180, 9); fl(7000, PT - 250, 180, 6)
    fl(BAJ_X + 300, 14000, 270, 8); fl(BAJ_X + 300, 6000, 270, 8)
    fl(3500, TER + 250, 180, 5)
    fl(BG_X - 300, 14000, 270, 8); fl(BG_X - 300, 6000, 270, 8)
    fl(4000, 300, 180, 5)
    fl(5600, -1050, 0, 8)
    for s, x, y, al in (("SUMIDERO CUBIERTA → BAJANTE DN110 (PATINILLO)", 5200, 26700, "LEFT"),
                        ("TERRAZA + GALERÍAS → BAJANTE DN90", 1500, 23400, "RIGHT"),
                        ("COLECTOR COLGADO DN160 → RED", 6000, -1600, "LEFT"),
                        ("DREN TUBODAN 160 → POZO", 12000, -5900, "LEFT")):
        X, Y = V.T(x, y)
        OUT.txt(X, Y, s, mm(1.7), "D-AGUA", align=al)

    # --- columna derecha: tablas
    x0 = 300
    y = SH - 58
    S.text(x0, y, "TRANSMITANCIAS TÉRMICAS DE LA ENVOLVENTE", 3.2)
    S.text(x0, y - 5, "λ Y R SEGÚN CAT-EC (CTE) Y FICHAS DE FABRICANTE · Rsi / Rse SEGÚN DA DB-HE/1", 1.6)
    y -= 13
    y, Uf = table(S, x0, y, "FACHADA (SC-01 / SC-02): MONOCAPA + LP + MW 80 + CÁMARA + PLADUR 95 (70-35) MW", FACHADA, "0,49 W/m²K",
                  "PUENTE TÉRMICO DE FRENTE DE FORJADO RESUELTO CON ISOKORB X80 ALINEADO CON LA LANA DE LA CÁMARA.")
    y, Uc = table(S, x0, y, "CUBIERTA AJARDINADA INVERTIDA DANOSA EXT1 (SC-01 / SC-02 / D5)", CUBIERTA, "0,40 W/m²K")
    y, Us = table(S, x0, y, "SUELO DE PB SOBRE GARAJE NO HABITABLE (D3 / D4)", SUELO, "0,70 W/m²K")
    # huecos
    S.text(x0, y, "HUECOS", 2.4)
    y -= 3.0
    hx = [("CORREDERA ELEVABLE CORTIZO 4600 HI (ESTE)", "VIDRIO 4+4/16 Ar/6 BE", "Uw ≈ 1,1–1,3 (FICHA: DESDE 0,9)"),
          ("OSCILOBATIENTE CORTIZO COR-70 RPT (OESTE)", "VIDRIO 4/16 Ar/4 BE", "Uw ≈ 1,5 (EN ISO 10077, ESTIMADO)")]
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
        "CUBIERTA +25: PENDIENTE 1,5 % (FICHA DANOGREEN: 1–5 %) HACIA SUMIDEROS JUNTO A LA FACHADA OESTE,",
        "  CAZOLETA DE EPDM + PARAGRAVILLAS; MÍNIMO 2 SUMIDEROS POR PAÑO (REBOSADERO EN PETO).",
        "BAJANTE PVC DN110 INSONORIZADA (FONODAN BJ) EN PATINILLO REGISTRABLE, COLLARINES EN FORJADOS.",
        "TERRAZA +22: PENDIENTE 1,5 % BAJO PAVIMENTO FLOTANTE → SUMIDERO SIFÓNICO JUNTO AL PETO.",
        "GALERÍAS Y BALCONES: PENDIENTE 1–1,5 % → CANALETA INOX CON REJILLA → BAJANTE DN90 VISTA.",
        "PATIO: PENDIENTE 1,5 % → SUMIDERO → COLECTOR COLGADO DN160 (PTE. 1,5 %) → RED SEPARATIVA.",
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


# ===================================================================== SALIDA
def export(sheets, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy, LineweightPolicy

    os.makedirs(outdir, exist_ok=True)
    dxf = os.path.join(outdir, "SC_seccion_constructiva.dxf")
    OUT.doc.saveas(dxf)
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_scaling=1.0, min_lineweight=0.05)
    pdf = os.path.join(outdir, "SC_seccion_constructiva.pdf")
    with PdfPages(pdf) as pp:
        for S in sheets:
            fig = plt.figure(figsize=(SW / 25.4, SH / 25.4))
            ax = fig.add_axes([0, 0, 1, 1])
            ctx = RenderContext(OUT.doc)
            code = S.code
            Frontend(ctx, MatplotlibBackend(ax, adjust_figure=False), config=cfg).draw_layout(
                OUT.msp, finalize=True, filter_func=lambda e, c=code: OUT.owner.get(e.dxf.handle) == c)
            ax.set_xlim(S.ox, S.ox + mm(SW)); ax.set_ylim(S.oy, S.oy + mm(SH))
            ax.set_aspect("equal"); ax.axis("off")
            pp.savefig(fig)
            fig.savefig(os.path.join(outdir, "%s.png" % code), dpi=int(os.environ.get("SC_DPI", "110")))
            plt.close(fig)
            print("lámina", code)
    return dxf, pdf


def modelo_1a1(x=None):
    """el modelo completo a escala real junto a las láminas (sin etiqueta: no va al PDF)"""
    OUT.tag = None
    X = mm(NSHEETS * 1000.0 + 200) if x is None else x
    v = View(1500, -5700, 14000, 26200, X=X, Y=0, k=1.0, breaks=False)
    v.render(OUT, SM.M)
    OUT.txt(X, mm(-14), "MODELO 1:1 (mm) · SECCIÓN CONSTRUCTIVA COMPLETA · ORIGEN DE COORDENADAS = SECCION1.DWG",
            mm(5), "D-TEXTO")


if __name__ == "__main__":
    only = sys.argv[1:]
    fns = [sc01, sc02, sc03, sc04, sc05]
    sheets = [f() for i, f in enumerate(fns) if not only or str(i + 1) in only]
    if not only:
        modelo_1a1()
    export(sheets, os.path.join(HERE, "salida"))
