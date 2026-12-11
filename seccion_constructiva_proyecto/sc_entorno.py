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
                polys.append(("C", _bez(*[tr(q) for q in it[1:5]])))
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


def T(X, Y):
    """lámina 11 (mm, E 1/200) -> modelo 'proyecto' (mm, espejo): transformación rígida"""
    return (13250 - (X - 175.0) * 200, (217.51 - Y) * 200)


def build(xmin, ymin, ymax, solo_figuras=False, fondo_osc=False):
    """solo_figuras: sólo personas, mobiliario y vegetación (sin ninguna línea del dibujo fugado);
    fondo_osc: además, las aristas verticales oscuras del fondo del bloque (muro y pilares centrales)"""
    from shapely.geometry import LineString
    from shapely.strtree import STRtree
    E = Model()
    clipm = box(xmin, ymin, 13950, ymax)
    block = (174.5, 118.0, 236.2, 240.6)
    def inblock(r):
        return r[0] >= block[0] and r[2] <= block[2] and r[1] >= block[1] and r[3] <= block[3]
    ground = []
    paths = extract()
    cut = unary_union([box(*P["r"]) for P in paths if P["fill"] and P["c"] < 0.5 and inblock(P["r"])]).buffer(0.35)
    # trazos sueltos del gris de las figuras (restos de las caras fugadas: diagonales y rayas aisladas):
    # una figura (persona, silla, planta) son muchos trazos juntos; un trazo recto con < 4 vecinos es fuga
    fig = [P for P in paths if P["stroke"] and abs(P["c"] - 0.73) < 0.02]
    fb = [box(*P["r"]).buffer(0.8) for P in fig]
    tree = STRtree(fb)
    suelto = set()
    for i, P in enumerate(fig):
        recto = not any(isinstance(q, tuple) for q in P["polys"])
        nseg = sum(len(q[1] if isinstance(q, tuple) else q) - 1 for q in P["polys"])
        if recto and nseg <= 3 and len(tree.query(fb[i])) - 1 < 4:
            suelto.add(id(P))
    for P in paths:
        x0, y0, x1, y1 = P["r"]
        dark = P["c"] < 0.5
        if P["fill"] and dark:
            # el corte macizo del bloque lo sustituye la solución constructiva; fuera, terreno en sombra
            if x0 > 234.9 and y1 > 222:
                ground.append(box(x0, y0, x1, y1))
            continue
        if not P["stroke"] or id(P) in suelto:
            continue
        if dark and inblock(P["r"]):
            # contorno del corte del proyecto (coincide con el macizo): lo sustituye la solución constructiva;
            # cantos de forjados y galerías del fondo: se dibujan
            polys = [pl for pl in P["polys"] if not cut.contains(LineString(pl[1] if isinstance(pl, tuple) else pl))]
            if not polys:
                continue
            P = dict(P, polys=polys)
        lay = "D-ENTORNO-OSC" if dark else ("D-ENTORNO" if P["c"] < 0.65 else "D-ENTORNO-CLARO")
        # sección sin fugar: se quitan las líneas de fuga; quedan el alzado del resto del edificio y del
        # bloque vecino (líneas horizontales y verticales), las personas, el mobiliario y la vegetación
        small = (x1 - x0) < 14 and (y1 - y0) < 10
        keep = []
        for pl in P["polys"]:
            curve = isinstance(pl, tuple)
            pts = pl[1] if curve else pl
            nseg = sum(len(q[1] if isinstance(q, tuple) else q) - 1 for q in P["polys"])
            figura = abs(P["c"] - 0.73) < 0.02 or (small and (nseg >= 6 or any(isinstance(q, tuple) for q in P["polys"])))
            if figura:                      # personas, mobiliario, plantas: enteros
                tiny = (x1 - x0) < 0.6 and (y1 - y0) < 0.6      # punteado del terreno de la lámina 11
                if not solo_figuras or (abs(P["c"] - 0.73) < 0.02 and not tiny):
                    keep.append(pts)
                continue
            if solo_figuras:                # sin líneas del dibujo fugado
                if fondo_osc and dark and inblock(P["r"]) and not curve:
                    for a, b in zip(pts, pts[1:]):
                        if abs(b[0] - a[0]) <= 0.03 * abs(b[1] - a[1]) and abs(b[1] - a[1]) >= 6.0:
                            keep.append([a, b])
                continue
            if curve:                       # vegetación del patio (las vías en perspectiva del lado este no)
                if min(x for x, _ in pts) > XP[2][0]:
                    keep.append(pts)
                continue
            for a, b in zip(pts, pts[1:]):
                dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
                L = max(dx, dy)
                if L < 1e-6:
                    continue
                vert, hor = dx <= 0.03 * L, dy <= 0.03 * L
                sb = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
                if L < 6.0:                 # restos cortos de las caras en perspectiva: fuera
                    continue
                if inblock(sb):
                    if vert:
                        keep.append([a, b])
                elif vert or hor:
                    keep.append([a, b])
        for pl in keep:
            g = clipm.intersection(LineString([T(*pt) for pt in pl]))
            for part in getattr(g, "geoms", [g]):
                if part.geom_type == "LineString" and not part.is_empty:
                    E.line(list(part.coords), lay)
    if ground:
        U = unary_union(ground)
        for pg in getattr(U, "geoms", [U]):
            gg = Polygon([T(*pt) for pt in pg.exterior.coords]).buffer(0).intersection(box(xmin, ymin, 1040, 0))
            for pp in getattr(gg, "geoms", [gg]):
                if pp.geom_type == "Polygon" and pp.area > 1000:
                    E.poly(list(pp.exterior.coords), "poche", "D-CORTE-FINO")
    # terreno bajo la cota del sótano del proyecto, hasta debajo de la cimentación
    E.rect(xmin, -5600, 1040, -4300, "poche", "D-CORTE-FINO")
    E.rect(1040, -5600, 1340, -5200, "terreno", "D-CORTE-FINO")
    # impermeabilización del trasdós del muro del patio inglés (como el muro de sótano: IMPRIDAN + ESTERDAN
    # 30 P ELAST + DANODREN H15 PLUS) y relleno de grava junto a la zapata
    E.memb([(790, -4596), (1036, -4596), (1036, -700)], 4)
    E.rect(1000, -4596, 1032, -700, "blanco", "D-CORTE-FINO")
    for yy in range(-4560, -720, 44):
        E.line([(1032, yy), (1018, yy + 11), (1032, yy + 22)], "D-CORTE-FINO")
    E.line([(1000, -4596), (1000, -700)], "D-GEOTEXTIL")
    # muro del patio inglés (cara exterior = muro de sótano de la lámina 11) con su zapata
    E.rect(1040, -4600, 1340, -550, "ha", "D-ESTRUCTURA")
    E.rect(790, -5200, 1590, -4600, "ha", "D-ESTRUCTURA")
    E.rect(690, -5300, 1690, -5200, "ha_limp", "D-CORTE-FINO")
    # armado del muro del patio inglés y de su zapata (en lugar de trama)
    for xa in (1075, 1305):
        E.memb([(xa, -585), (xa, -5140), (xa + (-260 if xa < 1200 else 260), -5140)], 6, "D-ARMADO")
    E.memb([(1075, -585), (1305, -585)], 6, "D-ARMADO")
    E.memb([(840, -4900), (840, -5150), (1540, -5150), (1540, -4900)], 6, "D-ARMADO")
    for yy in range(-4500, -700, 200):
        E.circle(1088, yy, 5, "armadura", "D-ARMADO"); E.circle(1292, yy, 5, "armadura", "D-ARMADO")
    for xx in range(880, 1520, 200):
        E.circle(xx, -5133, 6, "armadura", "D-ARMADO")
    return E


XG = 1340
