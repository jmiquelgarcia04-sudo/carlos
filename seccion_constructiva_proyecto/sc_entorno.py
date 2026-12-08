"""Entorno de la sección fugada del proyecto (lámina 11, E 1/200) llevado a 1:20:
personas, mobiliario, fondo en perspectiva de cada planta, patio con escalera,
árboles y bloque vecino. Se extrae en vectorial del PDF y se encaja planta a planta
sobre el modelo constructivo (orientación de la lámina 11: este a la izquierda)."""
import os
import fitz
from shapely.geometry import LineString, Polygon, box
from sc_lib import Model

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "fuentes", "lamina11_seccion_AA.pdf")
K = 72 / 25.4
S_PDF = [239.01, 217.51, 199.01, 184.02, 168.99, 154.01, 138.98, 123.99]   # caras sup. de forjados (mm de lámina)
XB0, XB1 = 175.0, 235.9          # bloque cortado en la lámina (borde balcón este / borde galería oeste)
XEXT = 258.0                     # hasta 1 m pasada la fachada del bloque vecino
XMIN = -2770                     # límite del dibujo en el modelo (lado patio)


def _bez(p0, p1, p2, p3, n=8):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def _parts(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [list(g.coords)]
    if g.geom_type == "Polygon":
        return [g]
    return sum((_parts(x) for x in getattr(g, "geoms", [])), [])


def extract():
    d = fitz.open(PDF); p = d[0]; M = p.rotation_matrix
    R = fitz.Rect(170, 110, XEXT + 2, 250)
    lines, fills = [], []
    for g in p.get_drawings():
        r = g["rect"] * M
        r = fitz.Rect(r.x0 / K, r.y0 / K, r.x1 / K, r.y1 / K)
        if not r.intersects(R):
            continue
        tr = lambda q: ((q * M).x / K, (q * M).y / K)
        col = g.get("color") or g.get("fill") or (0, 0, 0)
        isfill = "f" in g["type"]
        acc = []
        for it in g["items"]:
            if it[0] == "l":
                pts = [tr(it[1]), tr(it[2])]
            elif it[0] == "c":
                pts = _bez(*[tr(q) for q in it[1:5]])
            elif it[0] == "re":
                rr = it[1]; pts = [tr(q) for q in (rr.tl, rr.tr, rr.br, rr.bl, rr.tl)]
            elif it[0] == "qu":
                q = it[1]; pts = [tr(x) for x in (q.ul, q.ur, q.lr, q.ll, q.ul)]
            else:
                continue
            if isfill:
                acc += pts if not acc else pts[1:]
            else:
                lines.append((round(col[0], 2), pts))
        if isfill:
            fills.append((round(col[0], 2), [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]))
    return lines, fills


def build(levels):
    """levels: cotas del modelo de las mismas caras de forjado que S_PDF"""
    E = Model()
    lines, fills = extract()
    for c, pts in lines:
        if len(pts) < 2:
            continue
        ls = LineString(pts)
        dark = c < 0.5
        lay = "D-ENTORNO" if c < 0.65 else "D-ENTORNO-CLARO"
        # bloque: planta a planta (se omite el corte grueso del proyecto, lo sustituye la solución constructiva)
        if not dark:
            for i in range(7):
                reg = box(XB0, S_PDF[i + 1] + 1.5, XB1, S_PDF[i])
                clipm = box(2250, levels[i] + 20, 13950, levels[i + 1] - 320)
                for part in _parts(ls.intersection(reg)):
                    q = [(13250 - (X - XB0) * 200, levels[i] + (S_PDF[i] - Y) * 200) for X, Y in part]
                    for qq in _parts(LineString(q).intersection(clipm)):
                        E.line(qq, lay)
        # exterior: patio, escalera, árboles, personas y bloque vecino (referido a la cota ±0 de la PB)
        for part in _parts(ls.intersection(box(XB1 + 0.05, 110, XEXT, 249))):
            q = [(1650 - (X - XB1) * 200, (S_PDF[1] - Y) * 200) for X, Y in part]
            for qq in _parts(LineString(q).intersection(box(XMIN, -5150, 1650, 20000))):
                E.line(qq, "D-ENTORNO" if dark else lay)
    from shapely.ops import unary_union
    ground = unary_union([Polygon(pts) for c, pts in fills if min(x for x, _ in pts) > XB1 - 1.0 and max(y for _, y in pts) > 225])
    for g in [ground.intersection(box(XB1 + 0.02, 110, XEXT, 249))]:
        for part in _parts(g):
            if part.geom_type != "Polygon":
                continue
            q = [(1650 - (X - XB1) * 200, (S_PDF[1] - Y) * 200) for X, Y in part.exterior.coords]
            gg = Polygon(q).intersection(box(XMIN, -5150, 1650, 20000))
            for pp in _parts(gg):
                if pp.geom_type == "Polygon" and pp.area > 1000:
                    E.poly(list(pp.exterior.coords), "terreno", "D-CORTE-FINO")
    # muro de contención del patio (separa el garaje del patio inglés)
    E.rect(1350, -4300, 1650, 0, "ha", "D-ESTRUCTURA")
    return E
