# Sección constructiva – Viviendas Zaidín (Construcción 3)

Generado con `python3 sc_laminas.py` (ezdxf + shapely + matplotlib).

* `salida/SC_seccion_constructiva.pdf` – 5 láminas A1 (SC-01…SC-05).
* `salida/SC_seccion_constructiva.dxf` – mismo contenido para AutoCAD. Las láminas están en espacio modelo a x20
  (trazar a 1:20 → A1); a la derecha está el modelo completo a escala 1:1 (mm), con el origen de SECCION1.dwg.
* `salida/SC-0n.png` – vistas previas.
* `fuentes/` – fichas técnicas descargadas (Danosa EXT1/INT1/PLT1/MUR1, Danogreen, Pladur, Schöck Isokorb K, Cortizo 4600).

Archivos: `sc_modelo.py` (geometría 1:1), `sc_lib.py` (motor de dibujo), `sc_laminas.py` (láminas).
