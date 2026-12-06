# Sección constructiva y protección frente al ruido – Viviendas Zaidín (Construcción 3)

Generado con `python3 sc_laminas.py` (ezdxf + shapely + matplotlib). Las plantas acústicas se colorean
antes con `python3 ac_plantas.py <carpeta_png_plantas> salida/img` (opencv + numpy + Pillow).

## Entrega (2 láminas + la del proyecto)

* `salida/ENTREGA_L-02_L-03.pdf`
  * **L-02** – Sección constructiva completa E 1/20 en **A1 alargado (594 x 1189)**: tramos interrumpidos
    con líneas de rotura, tablas de transmitancia (CTE DB-HE), leyenda, justificación DB-HS 1 y resumen DB-HR,
    y esquema de situación de los tramos a E 1/200.
  * **L-03** – Protección frente al ruido (DB-HR), A1: las 9 plantas a E 1/300 coloreadas por tipo de recinto
    (protegido, habitable, zona común, actividad, instalaciones, no habitable), soluciones constructivas
    con sus valores de ensayo y tabla de exigencias / justificación.
* La lámina 1 (memoria del proyecto) es la ya entregada.

## Extras (detalles valorados aparte)

* `salida/EXTRA_detalles_SC-01_SC-06.pdf` – secciones tipo y detalles a E 1/10 y 1/5.

## Otros

* `salida/SC_seccion_constructiva.dxf` – todas las láminas para AutoCAD en espacio modelo a x20
  (trazar a 1:20 → A1). A la derecha está el modelo completo a escala 1:1 (mm), con el origen de SECCION1.dwg.
  Las plantas de L-03 son entidades IMAGE que apuntan a `salida/img/` (mantener la carpeta junto al DXF).
* `salida/*.png` – vistas previas.
* `fuentes/` – fichas técnicas (Danosa, Danogreen, Pladur, Schöck Isokorb K, Cortizo 4600).

Archivos: `sc_modelo.py` (geometría 1:1), `sc_lib.py` (motor de dibujo), `sc_laminas.py` (láminas),
`ac_plantas.py` (clasificación de recintos DB-HR sobre las plantas del proyecto).
