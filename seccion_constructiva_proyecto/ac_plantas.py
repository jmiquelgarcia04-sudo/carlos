# -*- coding: utf-8 -*-
"""
PLANTAS DE PROTECCIÓN FRENTE AL RUIDO (DB-HR) · LÁMINA L-03

Colorea las plantas del proyecto (PDF A2 a E 1/200, rasterizadas a 2573 px de
ancho -> 4,33 px/mm de papel -> 21,66 px/m) según el tipo de recinto del
DB-HR (Anejo A): protegido, habitable, zona común, no habitable, instalaciones
y actividad.

Cada planta se describe con bloques aproximados (px) que se AJUSTAN a los muros
gruesos detectados en la imagen (perfiles de la máscara de muros), de modo que
las particiones entre viviendas caen sobre el muro real.

Uso: python3 ac_plantas.py <dir_png_origen> <dir_salida>
"""
import os, sys, json
import numpy as np

PXM = 2573 / 594.0 / 5.0 * 1000 / 1000   # px por mm de papel A2 a 1/200 -> 4,33
PX_PER_M = 2573 / 594.0 * 5.0            # 21,66 px por metro real

COL = {  # RGB claros (se multiplican por la luminancia del plano)
    "P": (238, 128, 112),   # recinto protegido
    "H": (250, 214, 96),    # recinto habitable (baños, cocinas, aseos)
    "C": (150, 205, 130),   # zona común (recinto habitable)
    "N": (196, 196, 196),   # recinto no habitable
    "I": (164, 132, 214),   # recinto de instalaciones
    "A": (110, 170, 228),   # recinto de actividad
}

# ------------------------------------------------------------------ plantas
# bar: (x0, y0, x1, y1, n, eje, tipo de vivienda, lado húmedo)
#   eje "y": viviendas apiladas en vertical · eje "x": en horizontal
#   tipo: "e" estudio (1 baño) · "2d" 2 dormitorios · "3d" 3 dormitorios
FLOORS = {
    "01": dict(name="PLANTA SÓTANO", lvl="-4,00", file="3c63acba-01.png", inv=True,
               crop=(760, 350, 1720, 1500),
               rects=[("A", 778, 703, 1358, 1478), ("A", 1358, 806, 1508, 1478), ("A", 1508, 1232, 1692, 1478),
                      ("A", 1368, 373, 1694, 698),
                      ("C", 1064, 1040, 1198, 1148), ("C", 1364, 700, 1460, 804)],
               notes=[(1065, 1300, "GARAJE"), (1530, 540, "SALA POLIVALENTE"), (1600, 1020, "PATIO")]),
    "02": dict(name="PLANTA BAJA", lvl="±0,00", file="50fe4853-02.png",
               crop=(1080, 300, 1840, 1580),
               polys=[("A", [(1447, 325), (1593, 376), (1593, 768), (1447, 768)])],
               rects=[("A", 1447, 880, 1593, 1213), ("A", 1447, 1297, 1778, 1508),
                      ("A", 1112, 774, 1258, 1108), ("C", 1114, 1217, 1263, 1300),
                      ("C", 1460, 800, 1545, 870), ("C", 1180, 1120, 1260, 1210)],
               notes=[(1520, 560, "OFICINAS"), (1520, 1050, "OFICINAS"), (1610, 1420, "OFICINAS"),
                      (1185, 940, "OFICINAS"), (1190, 1260, "PORTAL")]),
    "03": dict(name="PLANTA PRIMERA", lvl="+4,00", file="122bb6a2-03.png",
               crop=(1110, 300, 1870, 1580),
               bars=[(1178, 773, 1330, 1110, 4, "y", "e", "E"), (1182, 1215, 1335, 1552, 4, "y", "e", "E"),
                     (1510, 877, 1665, 1215, 4, "y", "e", "W"), (1515, 1360, 1850, 1510, 4, "x", "e", "N")],
               rects=[("C", 1472, 435, 1703, 768), ("C", 1525, 800, 1580, 835), ("C", 1570, 835, 1600, 870),
                      ("C", 1250, 1140, 1315, 1175), ("C", 1230, 1175, 1265, 1210)],
               notes=[(1588, 600, "COMEDOR COMUNITARIO")]),
    "04": dict(name="PLANTA SEGUNDA", lvl="+7,00", file="4fde195e-04.png",
               crop=(1120, 300, 1880, 1580),
               bars=[(1188, 773, 1340, 1110, 4, "y", "e", "E"), (1192, 1215, 1345, 1552, 4, "y", "e", "E"),
                     (1520, 430, 1675, 770, 4, "y", "e", "W"), (1520, 877, 1675, 1215, 4, "y", "e", "W"),
                     (1522, 1360, 1860, 1510, 4, "x", "e", "N")],
               rects=[("C", 1535, 800, 1595, 835), ("C", 1580, 835, 1610, 870),
                      ("C", 1260, 1140, 1320, 1170), ("C", 1245, 1175, 1275, 1205)]),
    "05": dict(name="PLANTA TERCERA", lvl="+10,00", file="c9336d5c-05.png",
               crop=(1120, 300, 1880, 1580),
               bars=[(1190, 1212, 1342, 1550, 2, "y", "2d", "E"), (1518, 430, 1670, 770, 2, "y", "2d", "W"),
                     (1518, 875, 1670, 1212, 2, "y", "2d", "W"), (1518, 1357, 1855, 1508, 2, "x", "2d", "N")],
               rects=[("C", 1188, 770, 1337, 1108), ("C", 1533, 800, 1590, 835), ("C", 1578, 835, 1610, 870),
                      ("C", 1260, 1138, 1318, 1173), ("C", 1243, 1175, 1275, 1205)],
               notes=[(1262, 960, "SALA COMÚN")]),
    "06": dict(name="PLANTA CUARTA", lvl="+13,00", file="fc460c29-06.png",
               crop=(1110, 300, 1870, 1580),
               bars=[(1182, 775, 1335, 1115, 2, "y", "2d", "E"), (1188, 1220, 1340, 1558, 2, "y", "2d", "E"),
                     (1515, 435, 1670, 775, 2, "y", "2d", "W"), (1515, 880, 1670, 1218, 2, "y", "2d", "W"),
                     (1515, 1363, 1855, 1515, 2, "x", "2d", "N")],
               rects=[("C", 1530, 803, 1590, 838), ("C", 1575, 838, 1610, 875),
                      ("C", 1258, 1142, 1315, 1177), ("C", 1240, 1180, 1272, 1210)]),
    "07": dict(name="PLANTA QUINTA", lvl="+16,00", file="1a1b23b3-07.png",
               crop=(1100, 300, 1860, 1580),
               bars=[(1168, 775, 1320, 1113, 1, "y", "3d", "E"), (1170, 1218, 1322, 1558, 1, "y", "3d", "E"),
                     (1500, 435, 1650, 775, 1, "y", "3d", "W"), (1500, 880, 1650, 1218, 1, "y", "3d", "W")],
               rects=[("C", 1500, 1295, 1795, 1515), ("H", 1795, 1295, 1840, 1505),
                      ("C", 1510, 800, 1570, 840), ("C", 1555, 840, 1595, 878),
                      ("C", 1235, 1140, 1295, 1175), ("C", 1215, 1180, 1250, 1215)],
               notes=[(1640, 1400, "GIMNASIO COMUNITARIO")]),
    "08": dict(name="PLANTA SEXTA", lvl="+19,00", file="108ff5c2-08.png",
               crop=(1080, 300, 1840, 1580),
               bars=[(1140, 773, 1290, 1110, 1, "y", "3d", "E"), (1145, 1217, 1295, 1555, 1, "y", "3d", "E"),
                     (1475, 433, 1625, 770, 1, "y", "3d", "W"), (1475, 877, 1625, 1215, 1, "y", "3d", "W")],
               rects=[("C", 1490, 805, 1550, 838), ("C", 1532, 838, 1568, 875),
                      ("C", 1215, 1115, 1270, 1150), ("C", 1195, 1180, 1230, 1210)],
               notes=[(1600, 1420, "CUBIERTA TRANSITABLE")]),
    "09": dict(name="PLANTA SÉPTIMA", lvl="+22,00", file="ab7dd3b3-09.png",
               crop=(1100, 300, 1860, 1580),
               bars=[(1505, 435, 1655, 773, 1, "y", "3d", "W"), (1505, 877, 1655, 1217, 1, "y", "3d", "W")],
               rects=[("C", 1520, 778, 1580, 840), ("C", 1565, 840, 1600, 875)],
               notes=[(1300, 1050, "TERRAZA COMUNITARIA")]),
}


def wall_mask(gray):
    import cv2
    dark = (gray < 110).astype(np.uint8)
    return cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))


def _snap(prof, lo, expected, tol=22, thr=0.35):
    """devuelve la posición de muro (centro de grupo) más cercana a 'expected'"""
    idx = np.where(prof > thr)[0]
    if len(idx) == 0:
        return expected
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            groups.append(cur); cur = [i]
    groups.append(cur)
    cen = [lo + (g[0] + g[-1]) / 2.0 for g in groups]
    best = min(cen, key=lambda c: abs(c - expected))
    return int(round(best)) if abs(best - expected) <= tol else expected


def refine_bar(W, b):
    x0, y0, x1, y1, n, ax = b[:6]
    E = 26
    sub = W[y0 - E:y1 + E, x0 - E:x1 + E].astype(float)
    # separadores a lo largo del eje
    if ax == "y":
        prof = sub[:, E:E + (x1 - x0)].mean(axis=1)
        cuts = [_snap(prof, y0 - E, y0 + i * (y1 - y0) / n) for i in range(n + 1)]
        profx = sub[E:E + (y1 - y0), :].mean(axis=0)
        xa = _snap(profx, x0 - E, x0, thr=0.25); xb = _snap(profx, x0 - E, x1, thr=0.25)
        return [(xa, cuts[i], xb, cuts[i + 1]) for i in range(n)]
    prof = sub[E:E + (y1 - y0), :].mean(axis=0)
    cuts = [_snap(prof, x0 - E, x0 + i * (x1 - x0) / n) for i in range(n + 1)]
    profy = sub[:, E:E + (x1 - x0)].mean(axis=1)
    ya = _snap(profy, y0 - E, y0, thr=0.25); yb = _snap(profy, y0 - E, y1, thr=0.25)
    return [(cuts[i], ya, cuts[i + 1], yb) for i in range(n)]


def unit_rects(u, ax, kind, wet):
    """recinto protegido (estar-dormitorios) + cocinas cerradas y baños como recinto habitable"""
    xa, ya, xb, yb = u
    w, h = xb - xa, yb - ya
    out = [("P", xa, ya, xb, yb)]
    if kind == "e":   # estudio: banda húmeda (cocina + baño, recintos cerrados) = habitable
        if ax == "y" and wet == "E":
            out.append(("H", xb - 0.40 * w, ya, xb, yb))
        elif ax == "y":
            out.append(("H", xa, ya, xa + 0.38 * w, yb))
        else:
            out.append(("H", xa, ya, xb, ya + 0.40 * h))
    elif kind == "2d":
        if ax == "y":
            out.append(("H", xa + 0.38 * w, ya, xa + 0.60 * w, ya + 0.48 * h))
        else:
            out.append(("H", xa + 0.50 * w, ya + 0.40 * h, xb, ya + 0.60 * h))
    else:  # 3d: dos baños en los extremos
        out.append(("H", xa + 0.37 * w, ya, xa + 0.60 * w, ya + 0.25 * h))
        out.append(("H", xa + 0.37 * w, yb - 0.25 * h, xa + 0.60 * w, yb))
    return out


def build(src, dst):
    from PIL import Image, ImageDraw
    os.makedirs(dst, exist_ok=True)
    meta = {}
    for key, F in FLOORS.items():
        g = np.asarray(Image.open(os.path.join(src, F["file"])).convert("L")).astype(np.float32)
        if F.get("inv"):          # el sótano viene sobre fondo negro: se blanquea el fondo
            import cv2
            m = (g < 40).astype(np.uint8)
            ff = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8)
            cv2.floodFill(m, ff, (5, 5), 2)
            g[m == 2] = 255
        W = wall_mask(g.astype(np.uint8))
        lab = Image.new("L", (g.shape[1], g.shape[0]), 0)
        dr = ImageDraw.Draw(lab)
        codes = list(COL)
        items = []
        for b in F.get("bars", []):
            for u in refine_bar(W, b):
                items += unit_rects(u, b[5], b[6], b[7])
        for t, pts in F.get("polys", []):
            dr.polygon(pts, fill=codes.index(t) + 1)
        for t, *r in F.get("rects", []) + [it for it in items if it[0] == "P"] + [it for it in items if it[0] != "P"]:
            dr.rectangle([int(r[0]), int(r[1]), int(r[2]), int(r[3])], fill=codes.index(t) + 1)
        L = np.asarray(lab)
        rgb = np.repeat(g[:, :, None], 3, axis=2)
        fade = 255 - (255 - g) * 0.45                 # entorno atenuado
        out = np.repeat(fade[:, :, None], 3, axis=2)
        for i, c in enumerate(codes):
            m = L == i + 1
            out[m] = (g[m][:, None] / 255.0) * np.array(COL[c], np.float32)
        x0, y0, x1, y1 = F["crop"]
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)[y0:y1, x0:x1])
        fn = "HR_%s.png" % key
        im.save(os.path.join(dst, fn), optimize=True)
        meta[key] = dict(file=fn, w=x1 - x0, h=y1 - y0,
                         notes=[(x - x0, y - y0, s) for x, y, s in F.get("notes", [])])
        print("planta", key, F["name"])
    with open(os.path.join(dst, "HR_meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
