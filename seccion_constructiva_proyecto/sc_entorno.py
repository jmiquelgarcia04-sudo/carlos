"""Entorno de la sección fugada del proyecto (lámina 11, E 1/200) llevado a 1:20:
fondo en perspectiva, personas, mobiliario, patio con escalera, árboles y bloque vecino.
Se extrae en vectorial del PDF y se encaja sobre el modelo constructivo (este a la izquierda,
como en la lámina 11). Cada figura (persona, mueble, planta) se traslada entera, sin recortes
ni deformación; las líneas largas del fondo siguen un ajuste continuo planta a planta."""
import os
import warnings
warnings.filterwarnings("ignore")
import fitz
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from sc_lib import Model

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "fuentes", "lamina11_seccion_AA.pdf")
K = 72 / 25.4
S_PDF = [248.84, 239.01, 217.51, 199.01, 184.02, 168.99, 154.01, 138.98, 123.99]   # mm de lámina (y hacia abajo)
# eje x (lámina -> modelo, espejo): borde balcón este, fachada este, fachada oeste, borde de galería
XP = [(175.0, 13250.0), (218.6, 4530.0), (235.9, 1350.0)]
XLIM = (170.0, 262.0)
YLIM = (112.0, 249.0)


def fx(X):
    if X <= XP[1][0]:
        return XP[0][1] - (X - XP[0][0]) * 200
    if X <= XP[2][0]:
        return XP[1][1] + (X - XP[1][0]) * (XP[2][1] - XP[1][1]) / (XP[2][0] - XP[1][0])
    return XP[2][1] - (X - XP[2][0]) * 200


def make_fy(levels):
    lv = [levels[0] - (S_PDF[0] - S_PDF[1]) * 200] + list(levels)   # bajo el sótano: traslación
    def fy(Y):
        if Y >= S_PDF[0]:
            return lv[0] - (Y - S_PDF[0]) * 200
        if Y <= S_PDF[-1]:
            return lv[-1] + (S_PDF[-1] - Y) * 200
        for i in range(len(S_PDF) - 1):
            a, b = S_PDF[i], S_PDF[i + 1]
            if b <= Y <= a:
                return lv[i] + (a - Y) / (a - b) * (lv[i + 1] - lv[i])
    return fy


def _bez(p0, p1, p2, p3, n=8):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def extract():
    d = fitz.open(PDF); p = d[0]; M = p.rotation_matrix
    R = fitz.Rect(XLIM[0], YLIM[0], XLIM[1], YLIM[1])
    paths = []
    for g in p.get_drawings():
        r = g["rect"] * M
        r = fitz.Rect(r.x0 / K, r.y0 / K, r.x1 / K, r.y1 / K)
        if not r.intersects(R):
            continue
        tr = lambda q: ((q * M).x / K, (q * M).y / K)
        col = g.get("color") or g.get("fill") or (0, 0, 0)
        polys = []
        for it in g["items"]:
            if it[0] == "l":
                polys.append([tr(it[1]), tr(it[2])])
            elif it[0] == "c":
                polys.append(_bez(*[tr(q) for q in it[1:5]]))
            elif it[0] == "re":
                rr = it[1]; polys.append([tr(q) for q in (rr.tl, rr.tr, rr.br, rr.bl, rr.tl)])
            elif it[0] == "qu":
                q = it[1]; polys.append([tr(x) for x in (q.ul, q.ur, q.lr, q.ll, q.ul)])
        paths.append(dict(c=round(col[0], 2), fill="f" in g["type"], stroke="s" in g["type"],
                          r=(r.x0, r.y0, r.x1, r.y1), polys=polys))
    return paths


def _sub(poly, step=0.6):
    out = [poly[0]]
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
    return out


def build(levels, xmin):
    """levels: cotas del modelo de las caras de forjado de S_PDF[1:] (sótano … cubierta)"""
    E = Model()
    fy = make_fy(levels)
    clipm = box(xmin, levels[0] - 1150, 13950, levels[-1] + 1000)
    block = (XP[0][0] - 0.3, 118.0, XP[2][0] + 0.2, 240.6)
    def inblock(r):
        return r[0] >= block[0] and r[2] <= block[2] and r[1] >= block[1] and r[3] <= block[3]
    ground = []
    for P in extract():
        x0, y0, x1, y1 = P["r"]
        dark = P["c"] < 0.5
        if P["fill"] and dark:
            # corte macizo del proyecto: dentro del bloque lo sustituye la solución constructiva;
            # fuera (patio oeste) es el terreno en sombra
            if x0 > XP[2][0] - 2.5 and y1 > 222:
                ground.append(box(x0, y0, x1, y1))
            continue
        if not P["stroke"] or (dark and inblock(P["r"])):
            continue
        lay = "D-ENTORNO" if P["c"] < 0.65 else "D-ENTORNO-CLARO"
        small = (x1 - x0) < 14 and (y1 - y0) < 10
        if small:      # figura entera (persona, mueble, planta): traslación rígida
            xa, yb = (x0 + x1) / 2, y1
            X0, Y0 = fx(xa), fy(yb)
            if XP[1][0] < xa < XP[2][0]:     # figuras en la galería: dentro de la galería construida (2,0 m)
                X0 = 4225 - (xa - XP[1][0]) / (XP[2][0] - XP[1][0]) * (4225 - 2700)
            T = lambda X, Y: (X0 - (X - xa) * 200, Y0 + (yb - Y) * 200)
            for pl in P["polys"]:
                q = [T(*pt) for pt in pl]
                g = clipm.intersection(Polygon(q).exterior if False else __import__("shapely.geometry", fromlist=["LineString"]).LineString(q))
                if not g.is_empty:
                    for part in getattr(g, "geoms", [g]):
                        if part.geom_type == "LineString":
                            E.line(list(part.coords), lay)
        else:          # línea de fondo: ajuste continuo
            from shapely.geometry import LineString
            for pl in P["polys"]:
                q = [(fx(X), fy(Y)) for X, Y in _sub(pl)]
                g = clipm.intersection(LineString(q))
                for part in getattr(g, "geoms", [g]):
                    if part.geom_type == "LineString" and not part.is_empty:
                        E.line(list(part.coords), lay)
    # terreno en sombra del patio (continuo hasta el borde del dibujo)
    if ground:
        U = unary_union(ground)
        for pg in getattr(U, "geoms", [U]):
            q = [(fx(X), fy(Y)) for X, Y in _sub(list(pg.exterior.coords), 1.0)]
            gg = Polygon(q).buffer(0).intersection(box(xmin, levels[0] - 1150, 1350, 0))
            for pp in getattr(gg, "geoms", [gg]):
                if pp.geom_type == "Polygon" and pp.area > 1000:
                    E.poly(list(pp.exterior.coords), "poche", "D-CORTE-FINO")
    # muro de contención del patio con su zapata, y solera del garaje hasta el muro
    E.rect(1100, -4900, 1900, -4300, "ha", "D-ESTRUCTURA")
    E.rect(1000, -5000, 2000, -4900, "ha_limp", "D-CORTE-FINO")
    E.rect(1350, -4300, 1650, 0, "ha", "D-ESTRUCTURA")
    E.rect(1650, -4300, 3200, -4150, "grava", "D-CORTE-FINO")
    E.memb([(1660, -4150), (3200, -4150)], 1.5)
    E.rect(1660, -4150, 3200, -4000, "ha_limp", "D-CORTE-FINO")
    E.rect(1650, -4150, 1660, -4000, "impacto", "D-CORTE-FINO")
    E.poly([(1900, -4300), (3200, -4300), (3200, -5600), (1350, -5600), (1350, -5000), (2000, -5000), (2000, -4900), (1900, -4900)], "terreno", "D-CORTE-FINO")
    return E
