"""Parámetros de cada simulación. Todo lo que distingue un caso del otro está aquí."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Curva acumulada SCS tipo III de 24 h (TR-55): hora, fracción
SCS_III = (
    [0, 2, 4, 6, 7, 8, 8.5, 9, 9.5, 9.75, 10, 10.5, 11, 11.5, 11.75, 12, 12.5, 13, 13.5, 14, 16, 20, 24],
    [0, .020, .043, .072, .089, .115, .130, .148, .167, .178, .189, .216, .250, .298, .339, .5, .702, .751,
     .785, .811, .886, .957, 1],
)
# 8 de abril de 2026: reparto SUPUESTO; se sabe que casi todo cayó de 1 a 6 a. m.
ABRIL_8 = ([0, 1, 2, 3, 4, 5, 6, 7, 8, 8.5], [0, .04, .29, .56, .74, .86, .95, .975, .99, 1.])

# Número de curva (grupo hidrológico C, humedad media) según el código de LandCover.tif
CN_II = {0: 80, 1: 79, 3: 90, 4: 85, 5: 91, 7: 98, 8: 98, 10: 73, 20: 70}

CASOS = {
    "pana": dict(
        carpeta=RAIZ / "arroyo_pana_pana", proyecto="PanaPana2D", titulo_prj="PanaPana 2D",
        geometria="PanaPana 2D 20m", area2d="PanaPana", linea_salida="Salida", margen=200,
        suelo_humedo=False, curva=SCS_III, horas_curva=24, horas_total=36,
        fechas="10Oct2026,0000,11Oct2026,1200", metodo="lineal", solo_cuenca=True,
        planes={"01": ("Record 237 mm", 237.3, "record237"), "02": ("Lluvia 150 mm", 150.0, "P150")},
        # pico a la salida (m3/s) y área con 0.5 m o más de agua (m2) de la corrida publicada
        esperado={"01": (118.63, 903_000), "02": (45.88, 492_000)},
        relleno=60, umbral=.25, bajada=.008, cauce=None),
    "lebron": dict(
        carpeta=RAIZ / "arroyo_lebron", proyecto="arroyo_lebron", titulo_prj="arroyo_lebron",
        geometria="Lebron 2D 20m", area2d="Lebron", linea_salida="Isabela", margen=300,
        suelo_humedo=True, curva=ABRIL_8, horas_curva=8.5, horas_total=24,
        # La tormenta es del 8 de abril; se simula en octubre por el idioma de Windows (ver README)
        fechas="08Oct2026,0000,09Oct2026,0000", metodo="baricentrico", solo_cuenca=False,
        planes={"01": ("8 abril 177 mm", 177.0, "177mm"), "02": ("8 abril 314 mm", 314.0, "314mm")},
        esperado={"01": (158.50, 2_862_000), "02": (433.64, 4_118_000)},
        relleno=100, umbral=.25, bajada=.004,
        # tramo final: se graba el cauce de INDRHI desde este punto (m desde la cabecera)
        cauce=dict(desde=15900, ribera_desde_x=391700, ribera=2.0)),
}


def leer_caso(nombre):
    if nombre not in CASOS:
        raise SystemExit(f"Caso desconocido: {nombre}. Usa uno de: {', '.join(CASOS)}")
    return CASOS[nombre]
