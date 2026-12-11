import re
# -*- coding: utf-8 -*-
"""
Motor de dibujo para la sección constructiva (DXF, modelo en mm 1:1).

Modelo  : geometría del edificio en coordenadas reales (mm), una sola vez.
Vista   : recorte rectangular del modelo colocado en una lámina (escala k
          respecto a 1:20 -> k=1 para 1:20, k=4 para 1:5), con símbolos de
          interrupción automáticos donde el recorte corta material.
Lámina  : marco A1 (841x594 papel) dibujado en espacio modelo a escala x20.
"""
import math
import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import Polygon, LineString, box, MultiPolygon, GeometryCollection, Point
from shapely.geometry import MultiLineString
from shapely.ops import unary_union, linemerge

ESC = 20.0            # escala base de las láminas (1:20)
PAPER = lambda mm: mm * ESC  # mm de papel -> unidades de modelo

# --------------------------------------------------------------------- capas
LAYERS = {   # nombre: (color ACI, grosor 1/100 mm, tipo de línea)
    "D-CORTE":        (7, 15, "Continuous"),
    "D-CORTE-FINO":   (7, 5, "Continuous"),
    "D-ESTRUCTURA":   (7, 18, "Continuous"),
    "D-PROYECCION":   (8, 5, "Continuous"),
    "D-OCULTO":       (8, 5, "DASHED"),
    "D-TRAMA":        (9, 0, "Continuous"),
    "D-TRAMA-FONDO":  (254, 5, "Continuous"),
    "D-IMPERM":       (7, 13, "Continuous"),
    "D-GEOTEXTIL":    (7, 9, "DASHED2"),
    "D-AISLAMIENTO":  (8, 5, "Continuous"),
    "D-VEGETACION":   (8, 5, "Continuous"),
    "D-INSTALACIONES": (7, 13, "Continuous"),
    "D-AGUA":         (7, 13, "Continuous"),
    "D-COTAS":        (7, 5, "Continuous"),
    "D-NIVELES":      (7, 9, "Continuous"),
    "D-TEXTO":        (7, 9, "Continuous"),
    "D-LLAMADAS":     (8, 5, "Continuous"),
    "D-INTERRUP":     (7, 13, "Continuous"),
    "D-ENTORNO-OSC":  (250, 13, "Continuous"),
    "D-ENTORNO":      (8, 9, "Continuous"),
    "D-ENTORNO-CLARO": (8, 5, "Continuous"),
    "D-MARCO":        (7, 35, "Continuous"),
    "D-MARCO-FINO":   (7, 13, "Continuous"),
    "D-EJES":         (1, 9, "DASHDOT"),
    "D-ARMADO":       (8, 5, "Continuous"),
}

# material -> (patrón | 'SOLID' | None, escala del patrón, ángulo, rgb relleno)
# las escalas están pensadas para leerse a 1:20 (1 mm papel = 20 unidades)
MAT = {
    "ha":          ("SOLID", 0, 0, (255, 255, 255)),   # hormigón armado
    "ha_limp":     ("SOLID", 0, 0, (236, 236, 236)),   # hormigón de limpieza / solera
    "ligero":      ("SOLID", 0, 0, (247, 247, 247)),              # hormigón aligerado (pendientes)
    "mortero":     ("SOLID", 0, 0, (240, 240, 240)),
    "monocapa":    ("SOLID", 0, 0, (255, 255, 255)),
    "ladrillo":    ("ANSI31", 18, 0, None),
    "lana":        (None, 0, 0, None),                      # bucles dibujados aparte
    "xps":         ("ANSI37", 9, 0, None),
    "isokorb":     ("ANSI37", 6, 0, (210, 210, 210)),
    "pyl":         ("SOLID", 0, 0, (205, 205, 205)),
    "gres":        ("SOLID", 0, 0, (185, 185, 185)),
    "baldosa":     ("SOLID", 0, 0, (170, 170, 170)),
    "madera":      ("SOLID", 0, 0, (225, 225, 225)),
    "madera_l":    (None, 0, 0, None),
    "acero":       ("SOLID", 0, 0, (70, 70, 70)),
    "alu":         ("SOLID", 0, 0, (255, 255, 255)),
    "alu_l":       (None, 0, 0, (175, 175, 175)),
    "neopreno":    ("SOLID", 0, 0, (20, 20, 20)),
    "impacto":     ("SOLID", 0, 0, (110, 110, 110)),
    "terreno":     ("SOLID", 0, 0, (238, 238, 238)),
    "relleno":     ("SOLID", 0, 0, (242, 242, 242)),
    "grava":       ("GRAVEL", 4, 0, None),
    "grava_f":     ("GRAVEL", 2.6, 0, None),
    "sustrato":    ("SOLID", 0, 0, (232, 232, 232)),
    "pvc":         (None, 0, 0, None),
    "aire":        (None, 0, 0, None),
    "vidrio":      ("SOLID", 0, 0, (255, 255, 255)),
    "piedra":      ("SOLID", 0, 0, (225, 225, 225)),
    "sellado":     ("SOLID", 0, 0, (0, 0, 0)),
    "epdm":        ("SOLID", 0, 0, (0, 0, 0)),
    "blanco":      ("SOLID", 0, 0, (255, 255, 255)),
    "poliamida":   ("SOLID", 0, 0, (130, 130, 130)),
    "espuma":      ("ANSI37", 3, 0, (235, 235, 235)),
    "armadura":    ("SOLID", 0, 0, (120, 120, 120)),
    "poche":       ("SOLID", 0, 0, (225, 225, 225)),      # terreno en sombra (estilo de la sección del proyecto)
}


# ===================================================================== MODELO
class Item:
    __slots__ = ("kind", "geom", "mat", "layer", "w", "extra")

    def __init__(self, kind, geom, mat=None, layer="D-CORTE", w=0.0, extra=None):
        self.kind, self.geom, self.mat, self.layer, self.w, self.extra = kind, geom, mat, layer, w, extra


class Model:
    def __init__(self):
        self.items = []

    # --- sólidos (en corte)
    def rect(self, x0, y0, x1, y1, mat, layer="D-CORTE"):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
        if x1 - x0 < 0.01 or y1 - y0 < 0.01:
            return
        self.items.append(Item("poly", box(x0, y0, x1, y1), mat, layer))
        if mat == "lana":
            self._lana(x0, y0, x1, y1)

    def poly(self, pts, mat, layer="D-CORTE"):
        p = Polygon(pts)
        if not p.is_valid:
            p = p.buffer(0)
        self.items.append(Item("poly", p, mat, layer))

    def shape(self, geom, mat, layer="D-CORTE-FINO"):
        """geometría shapely ya construida (p. ej. perfiles huecos con cámaras)"""
        if geom.is_empty:
            return
        for g in getattr(geom, "geoms", [geom]):
            if g.geom_type != "Polygon":
                continue
            # contorno relleno + cámaras en blanco encima (el relleno con huecos no se respeta al trazar)
            self.items.append(Item("poly", Polygon(g.exterior.coords), mat, layer))
            for h in g.interiors:
                self.items.append(Item("poly", Polygon(h.coords), "blanco", layer))

    def circle(self, cx, cy, r, mat=None, layer="D-CORTE-FINO", n=48):
        pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        self.items.append(Item("poly", Polygon(pts), mat, layer))

    def ring(self, cx, cy, r_out, r_in, mat, layer="D-CORTE-FINO", n=48):
        a = Point(cx, cy).buffer(r_out, resolution=n // 4)
        b = Point(cx, cy).buffer(r_in, resolution=n // 4)
        self.items.append(Item("poly", a.difference(b), mat, layer))

    # --- líneas
    def line(self, pts, layer="D-PROYECCION"):
        self.items.append(Item("line", LineString(pts), None, layer))

    def memb(self, pts, w=7.0, layer="D-IMPERM"):
        """lámina impermeabilizante: polilínea de grosor real w (mm)"""
        self.items.append(Item("memb", LineString(pts), None, layer, w))

    def geo(self, pts):
        """geotextil (línea discontinua fina)"""
        self.items.append(Item("line", LineString(pts), None, "D-GEOTEXTIL"))

    def nodular(self, x0, x1, y, h=15, p=22, up=True):
        """lámina nodular drenante (perfil almenado), horizontal"""
        pts = []
        x = x0
        s = 1 if up else -1
        while x < x1:
            xa = min(x + p * 0.25, x1); xb = min(x + p * 0.75, x1); xc = min(x + p, x1)
            pts += [(x, y), (xa, y), (xa + 2, y + s * h), (xb - 2, y + s * h), (xb, y), (xc, y)]
            x += p
        self.line(pts, "D-CORTE-FINO")

    def nodular_v(self, x, y0, y1, h=8, p=20, out=1):
        pts = []
        y = y0
        while y < y1:
            ya = min(y + p * 0.25, y1); yb = min(y + p * 0.75, y1); yc = min(y + p, y1)
            pts += [(x, y), (x, ya), (x + out * h, ya + 2), (x + out * h, yb - 2), (x, yb), (x, yc)]
            y += p
        self.line(pts, "D-CORTE-FINO")

    def _lana(self, x0, y0, x1, y1):
        """símbolo de lana mineral (bucles) dentro del rectángulo"""
        w, hgt = x1 - x0, y1 - y0
        vert = hgt >= w
        t, L = (w, hgt) if vert else (hgt, w)
        p = max(t * 0.55, 6)
        pts = []
        n = int(L / p * 28) + 30
        for i in range(n):
            s = i / 28 * 2 * math.pi
            a = (p / (2 * math.pi)) * s - 0.30 * p * math.sin(s)
            b = 0.5 * t + 0.42 * t * math.cos(s)
            if a > L:
                break
            if a < 0:
                continue
            pts.append((x0 + b, y0 + a) if vert else (x0 + a, y0 + b))
        if len(pts) > 1:
            self.items.append(Item("line", LineString(pts), None, "D-AISLAMIENTO"))

    def cut(self, x0, y0, x1, y1, lines=True, keep_layers=("D-INSTALACIONES",)):
        """abre un hueco (paso de instalaciones) en todo lo dibujado hasta ahora"""
        b = box(x0, y0, x1, y1)
        new = []
        for it in self.items:
            if it.layer in keep_layers or not it.geom.intersects(b):
                new.append(it); continue
            if it.kind == "poly":
                g = it.geom.difference(b)
                for p in _polys(g):
                    new.append(Item("poly", p, it.mat, it.layer, it.w, it.extra))
            elif it.kind in ("line", "memb") and lines:
                g = it.geom.difference(b)
                for s in _lines(g):
                    if len(s) > 1:
                        new.append(Item(it.kind, LineString(s), it.mat, it.layer, it.w, it.extra))
            else:
                new.append(it)
        self.items = new

    def text(self, x, y, s, h, layer="D-TEXTO", rot=0, align="LEFT"):
        self.items.append(Item("text", Point(x, y), None, layer, h, (s, rot, align)))


# ===================================================================== SALIDA
class Out:
    """Documento DXF + registro de entidades por lámina (para el PDF)."""

    def __init__(self):
        self.doc = ezdxf.new("R2018", setup=True)
        self.doc.header["$MEASUREMENT"] = 1
        self.doc.header["$INSUNITS"] = 4
        self.doc.header["$LTSCALE"] = 1.0
        self.msp = self.doc.modelspace()
        for n, (c, lw, lt) in LAYERS.items():
            if lt not in self.doc.linetypes:
                lt = "Continuous"
            self.doc.layers.add(n, color=c, lineweight=lw, linetype=lt)
        st = self.doc.styles.get("Standard")
        st.dxf.font = "arial.ttf"
        if "ARQ" not in self.doc.styles:
            self.doc.styles.add("ARQ", font="arial.ttf")
        if "SERIF" not in self.doc.styles:        # títulos y textos de memoria
            self.doc.styles.add("SERIF", font="LiberationSerif-Regular.ttf")
        self.tag = None          # lámina activa
        self.owner = {}          # handle -> lámina

    def _reg(self, e):
        if self.tag is not None:
            self.owner[e.dxf.handle] = self.tag
        return e

    # primitivas en coordenadas de modelo (ya transformadas)
    def lw(self, pts, layer, close=False, width=0.0, ltscale=None, color=None):
        a = {"layer": layer}
        if width:
            a["const_width"] = width
        if ltscale:
            a["ltscale"] = ltscale
        if color is not None:
            a["color"] = color
        return self._reg(self.msp.add_lwpolyline(pts, close=close, dxfattribs=a))

    def ln(self, p0, p1, layer, ltscale=None):
        a = {"layer": layer}
        if ltscale:
            a["ltscale"] = ltscale
        return self._reg(self.msp.add_line(p0, p1, dxfattribs=a))

    def txt(self, x, y, s, h, layer="D-TEXTO", align="LEFT", rot=0, style="ARQ"):
        al = {"LEFT": TextEntityAlignment.LEFT, "RIGHT": TextEntityAlignment.RIGHT,
              "CENTER": TextEntityAlignment.CENTER, "MIDDLE_LEFT": TextEntityAlignment.MIDDLE_LEFT,
              "MIDDLE_RIGHT": TextEntityAlignment.MIDDLE_RIGHT, "MIDDLE": TextEntityAlignment.MIDDLE_CENTER,
              "TOP_LEFT": TextEntityAlignment.TOP_LEFT}[align]
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": style})
        t.set_placement((x, y), align=al)
        return self._reg(t)

    def hatch(self, rings, mat, layer="D-TRAMA", k=1.0, simple=False):
        spec = MAT.get(mat)
        if not spec:
            return
        pat, sc, ang, rgb = spec
        sc = sc * k
        if simple:                       # escalas pequeñas: sólo rellenos planos
            rgb = {"ha": (175, 175, 175), "ha_limp": (215, 215, 215), "terreno": None, "relleno": None}.get(mat, rgb)
            if rgb is not None and mat not in ("vidrio",):
                rgb = tuple(min(255, int(c * 0.5 + 127)) if mat not in ("ha", "ha_limp") else c for c in rgb)
            pat = None
        if rgb is not None:
            h = self.msp.add_hatch(dxfattribs={"layer": "D-TRAMA-FONDO"})
            h.set_solid_fill(color=7, rgb=rgb)
            for i, r in enumerate(rings):
                h.paths.add_polyline_path(r, is_closed=True, flags=1 if i == 0 else 0)
            self._reg(h)
        if pat and pat != "SOLID":
            h = self.msp.add_hatch(dxfattribs={"layer": layer})
            h.set_pattern_fill(pat, scale=sc, angle=ang)
            for i, r in enumerate(rings):
                h.paths.add_polyline_path(r, is_closed=True, flags=1 if i == 0 else 0)
            self._reg(h)
        elif pat == "SOLID" and rgb is None:
            pass

    def circle(self, c, r, layer, fill=None):
        e = self._reg(self.msp.add_circle(c, r, dxfattribs={"layer": layer}))
        if fill is not None:
            h = self.msp.add_hatch(dxfattribs={"layer": "D-TRAMA-FONDO"})
            h.set_solid_fill(color=7, rgb=fill)
            h.paths.add_edge_path().add_arc(c, r, 0, 360)
            self._reg(h)
        return e


def _polys(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for gg in g.geoms:
            out += _polys(gg)
        return out
    return []


def _lines(g):
    if g.is_empty:
        return []
    if isinstance(g, LineString):
        return [list(g.coords)]
    if hasattr(g, "geoms"):
        out = []
        for gg in g.geoms:
            out += _lines(gg)
        return out
    return []


class View:
    """Ventana del modelo [x0,x1]x[y0,y1] colocada con su esquina inferior
    izquierda en (X,Y) de espacio modelo, ampliada k veces (k=1 -> 1:20 en lámina)."""

    def __init__(self, x0, y0, x1, y1, X, Y, k=1.0, breaks=True, simple=False, mirror=False):
        self.c = (x0, y0, x1, y1)
        self.mirror = mirror
        self.X, self.Y, self.k = X, Y, k
        self.breaks = breaks
        self.simple = simple

    def T(self, x, y):
        x0, y0, x1, _ = self.c
        return (self.X + ((x1 - x) if self.mirror else (x - x0)) * self.k, self.Y + (y - y0) * self.k)

    @property
    def W(self):
        return (self.c[2] - self.c[0]) * self.k

    @property
    def H(self):
        return (self.c[3] - self.c[1]) * self.k

    def tr(self, pts):
        return [self.T(x, y) for x, y in pts]

    def render(self, out, model):
        x0, y0, x1, y1 = self.c
        clip = box(x0, y0, x1, y1)
        cb = clip.boundary
        cuts = {"L": [], "R": [], "B": [], "T": []}
        for it in model.items:
            g = it.geom
            if not g.intersects(clip):
                continue
            if it.kind == "poly":
                gc = g.intersection(clip)
                for p in _polys(gc):
                    rings = [self.tr(list(p.exterior.coords)[:-1])] + \
                            [self.tr(list(r.coords)[:-1]) for r in p.interiors]
                    if it.mat:
                        out.hatch(rings, it.mat, k=self.k, simple=self.simple)
                    # contorno: sólo las aristas originales (no las del recorte)
                    bnd = g.boundary.intersection(clip)
                    if self.breaks:
                        on = p.boundary.intersection(cb.buffer(0.01))
                        for s in _lines(on):
                            (ax, ay), (bx, by) = s[0], s[-1]
                            if abs(ax - x0) < 0.5 and abs(bx - x0) < 0.5:
                                cuts["L"].append(tuple(sorted((ay, by))))
                            elif abs(ax - x1) < 0.5 and abs(bx - x1) < 0.5:
                                cuts["R"].append(tuple(sorted((ay, by))))
                            elif abs(ay - y0) < 0.5 and abs(by - y0) < 0.5:
                                cuts["B"].append(tuple(sorted((ax, bx))))
                            elif abs(ay - y1) < 0.5 and abs(by - y1) < 0.5:
                                cuts["T"].append(tuple(sorted((ax, bx))))
                if self.simple and it.layer == "D-CORTE-FINO" and it.mat not in ("ha_limp", "ladrillo", "xps", "lana"):
                    continue
                for s in _lines(g.boundary.intersection(clip)):
                    out.lw(self.tr(s), "D-CORTE-FINO" if self.simple and it.layer != "D-ESTRUCTURA" else it.layer)
            elif it.kind == "line":
                if self.simple and it.layer not in ("D-INSTALACIONES",):
                    continue
                for s in _lines(g.intersection(clip)):
                    out.lw(self.tr(s), it.layer, ltscale=self.k if it.layer in ("D-GEOTEXTIL", "D-OCULTO") else None)
            elif it.kind == "memb":
                for s in _lines(g.intersection(clip)):
                    out.lw(self.tr(s), it.layer, width=0 if (self.simple or it.layer == "D-ARMADO") else it.w * self.k)
            elif it.kind == "text":
                if clip.contains(g):
                    s, rot, al = it.extra
                    X, Y = self.T(g.x, g.y)
                    out.txt(X, Y, s, it.w, it.layer, align=al, rot=rot)
        if self.breaks:
            self._breaks(out, cuts)

    def _breaks(self, out, cuts):
        x0, y0, x1, y1 = self.c
        for side, iv in cuts.items():
            if not iv:
                continue
            iv.sort()
            merged = [list(iv[0])]
            for a, b in iv[1:]:
                if a <= merged[-1][1] + 25:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            for a, b in merged:
                if b - a < 1:
                    continue
                ext = 40 / self.k * 1.0
                a2, b2 = a - ext, b + ext
                L = (b2 - a2)
                m = (a2 + b2) / 2
                z = min(60.0, L * 0.18) / 1.0
                if side in ("L", "R"):
                    x = x0 if side == "L" else x1
                    if L * self.k > 250:
                        pts = [(x, a2), (x, m - z), (x - z * 0.6, m - z * 0.35), (x + z * 0.6, m + z * 0.35),
                               (x, m + z), (x, b2)]
                    else:
                        pts = [(x, a2), (x, b2)]
                else:
                    y = y0 if side == "B" else y1
                    if L * self.k > 250:
                        pts = [(a2, y), (m - z, y), (m - z * 0.35, y + z * 0.6), (m + z * 0.35, y - z * 0.6),
                               (m + z, y), (b2, y)]
                    else:
                        pts = [(a2, y), (b2, y)]
                out.lw(self.tr(pts), "D-INTERRUP")


# ================================================================ ROTULACIÓN
def leaders(out, view, items, side, xcol, h=PAPER(1.45), gap=PAPER(3.4), ymin=None, ymax=None,
            dot=True, xfun=None):
    """Llamadas en estilo 'columna': línea ortogonal desde el elemento hasta la
    columna lateral, texto en mayúsculas sobre la línea.
    items: [(x, y, "TEXTO")] en coordenadas reales; side 'L' o 'R';
    xcol: X (modelo) del extremo exterior de la columna de textos."""
    pts = []
    for it in items:
        x, y, s = it[0], it[1], it[2]
        dy = it[3] if len(it) > 3 else 0.0
        X, Y = view.T(x, y)
        s = s.upper().replace("Λ", "λ").replace(" MM", " mm").replace(" CM", " cm").replace("Ø", "Φ").replace(" C/", " c/")
        s = re.sub(r"(?<![A-ZÁÉÍÓÚÑ])E=", "e=", s).replace("KG/M", "kg/m").replace("W/MK", "W/mK")
        lines = s.split("\n")
        pts.append([X, Y, Y + dy, lines])
    pts.sort(key=lambda p: p[2])
    n = len(pts)
    # separación mínima (cada línea extra de texto suma altura)
    need = [gap + (len(p[3]) - 1) * h * 1.45 for p in pts]
    rows = [p[2] for p in pts]
    for _ in range(400):
        moved = False
        for i in range(1, n):
            d = rows[i] - rows[i - 1]
            req = need[i - 1] * 0.5 + need[i] * 0.5 if False else need[i - 1]
            if d < req:
                c = (req - d) / 2
                rows[i] += c; rows[i - 1] -= c
                moved = True
        if ymin is not None and rows and rows[0] < ymin:
            sh = ymin - rows[0]; rows = [r + sh for r in rows]
        if ymax is not None and rows and rows[-1] + (len(pts[-1][3]) - 1) * h * 1.45 > ymax:
            sh = rows[-1] + (len(pts[-1][3]) - 1) * h * 1.45 - ymax; rows = [r - sh for r in rows]
        if not moved:
            break
    for p, r in zip(pts, rows):
        X, Y, _, lines = p
        path = [(X, Y)]
        if abs(r - Y) > 0.5:
            path.append((X, r))
        xc, sd = xcol, side
        if xfun is not None:            # texto junto al elemento (llamada corta)
            res = xfun(X, Y, r, lines, h)
            xl, xc, sd = res[:3]
            if len(res) > 3 and abs(res[3] - r) > 1e-6:
                r = res[3]
                path = [(X, Y), (X, r)]
            path.append((xl, r))
        else:
            path.append((xcol, r))
        out.lw(path, "D-LLAMADAS")
        if dot:
            out.circle((X, Y), PAPER(0.32), "D-LLAMADAS", fill=(0, 0, 0))
        for j, s in enumerate(lines):
            yy = r + PAPER(0.6) + (len(lines) - 1 - j) * h * 1.45
            if xfun is not None:
                out.txt(xc, yy, s, h, "D-TEXTO", align="RIGHT" if sd == "R" else "LEFT")
            elif side == "R":
                out.txt(xcol, yy, s, h, "D-TEXTO", align="RIGHT")
            else:
                out.txt(xcol, yy, s, h, "D-TEXTO", align="LEFT")


def nivel(out, X, Y, s, side="L", L=PAPER(16)):
    """cota de nivel: triángulo + línea + texto (X,Y en modelo)"""
    t = PAPER(1.4)
    out.lw([(X, Y), (X - t * 0.6, Y + t), (X + t * 0.6, Y + t)], "D-NIVELES", close=True)
    h = out.msp.add_hatch(dxfattribs={"layer": "D-NIVELES"})
    h.set_solid_fill(color=7, rgb=(0, 0, 0))
    h.paths.add_polyline_path([(X, Y), (X - t * 0.6, Y + t), (X, Y + t)], is_closed=True)
    out._reg(h)
    if side == "L":
        out.lw([(X, Y), (X - L, Y)], "D-NIVELES")
        out.txt(X - L, Y + PAPER(0.7), s, PAPER(1.6), "D-NIVELES", align="LEFT")
    else:
        out.lw([(X, Y), (X + L, Y)], "D-NIVELES")
        out.txt(X + L, Y + PAPER(0.7), s, PAPER(1.6), "D-NIVELES", align="RIGHT")


def cota_v(out, X, Y0, Y1, txt, side="L", h=PAPER(1.3)):
    """cota vertical sencilla (línea, marcas a 45º, texto girado)"""
    out.lw([(X, Y0), (X, Y1)], "D-COTAS")
    t = PAPER(0.9)
    for Y in (Y0, Y1):
        out.lw([(X - t, Y - t), (X + t, Y + t)], "D-COTAS")
        ext = PAPER(1.2)
        out.lw([(X - ext, Y), (X + ext, Y)], "D-COTAS")
    off = -PAPER(0.8) if side == "L" else PAPER(0.8) + h
    out.txt(X + off, (Y0 + Y1) / 2, txt, h, "D-COTAS", align="CENTER", rot=90)


def cota_h(out, Y, X0, X1, txt, h=PAPER(1.3)):
    out.lw([(X0, Y), (X1, Y)], "D-COTAS")
    t = PAPER(0.9)
    for X in (X0, X1):
        out.lw([(X - t, Y - t), (X + t, Y + t)], "D-COTAS")
        ext = PAPER(1.2)
        out.lw([(X, Y - ext), (X, Y + ext)], "D-COTAS")
    out.txt((X0 + X1) / 2, Y + PAPER(0.8), txt, h, "D-COTAS", align="CENTER")


def flecha(out, X, Y, ang, L=PAPER(7), txt=None, h=PAPER(1.3)):
    """flecha de pendiente / recorrido del agua"""
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    X1, Y1 = X + dx * L, Y + dy * L
    out.lw([(X, Y), (X1, Y1)], "D-AGUA")
    a = PAPER(1.2)
    for s in (150, -150):
        r = math.radians(ang + s)
        out.lw([(X1, Y1), (X1 + math.cos(r) * a, Y1 + math.sin(r) * a)], "D-AGUA")
    if txt:
        out.txt((X + X1) / 2, (Y + Y1) / 2 + PAPER(0.8), txt, h, "D-AGUA", align="CENTER", rot=0)
