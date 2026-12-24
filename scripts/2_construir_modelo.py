"""Escribe los archivos de texto de HEC-RAS (.prj, .g01, .u0x, .p0x) desde datos/dominio.json.

Uso: python scripts/2_construir_modelo.py pana|lebron   ->  <caso>/reconstruido/modelo/
Al final los compara con los archivos publicados en <caso>/modelo/.
"""
import datetime
import json
import sys

import numpy as np
import rasterio
import shapely
from rasterio.features import geometry_mask
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, shape

from casos import CN_II, RAIZ, leer_caso

PLANTILLAS = RAIZ / "scripts" / "plantillas"
CELDA = 20.0


def num(v):
    return ("%.2f" % v).rjust(16)


def geometria(caso, dom):
    d, salida, m = shape(dom["dominio"]), dom["salida"], caso["margen"]
    borde = list(d.exterior.coords)[:-1]
    x0, y0, x1, y1 = d.bounds
    X, Y = np.meshgrid(np.arange(x0 + CELDA / 2, x1, CELDA), np.arange(y0 + CELDA / 2, y1, CELDA))
    dentro = shapely.contains_xy(d.buffer(-CELDA * .35), X.ravel(), Y.ravel())
    pts = np.c_[X.ravel()[dentro], Y.ravel()[dentro]]
    c = d.representative_point() if caso["suelo_humedo"] else d.centroid
    medio = LineString(salida).interpolate(.5, normalized=True)
    area, linea = caso["area2d"].ljust(16), caso["linea_salida"].ljust(32)
    t = datetime.datetime.now()
    mes = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[t.month - 1]
    L = [f"Geom Title={caso['geometria']}", "Program Version=7.00",
         f"Viewing Rectangle= {x0 - m:.0f} , {x1 + m:.0f} , {y1 + m:.0f} , {y0 - m:.0f} ", "",
         f"Storage Area={area},{c.x:.2f},{c.y:.2f}", f"Storage Area Surface Line= {len(borde)} "]
    L += [num(x) + num(y) + " " * 16 for x, y in borde]
    L += ["Storage Area Type= 0 ", "Storage Area Area=", "Storage Area Min Elev=", "Storage Area Is2D=-1",
          f"Storage Area Point Generation Data=,,{CELDA:.0f},{CELDA:.0f}", f"Storage Area 2D Points= {len(pts)} "]
    L += ["".join(num(v) for v in pts[i:i + 2].ravel()) for i in range(0, len(pts), 2)]
    L += [f"Storage Area 2D PointsPerimeterTime={t.day:02d}{mes}{t.year} {t:%H:%M:%S}",
          "Storage Area Mannings=0.06", "2D Cell Volume Filter Tolerance=0.003", "2D Cell Minimum Area Fraction=0.01",
          "2D Face Profile Filter Tolerance=0.003", "2D Face Area Elevation Profile Filter Tolerance=0.003",
          "2D Face Area Elevation Conveyance Ratio=0.02", "2D Multiple Face Mann n=-1",
          "2D Composite Classification=-1", "",
          f"BC Line Name={linea}", f"BC Line Storage Area={area}",
          f"BC Line Start Position= {salida[0][0]:.2f} , {salida[0][1]:.2f} ",
          f"BC Line Middle Position= {medio.x:.2f} , {medio.y:.2f} ",
          f"BC Line End Position= {salida[-1][0]:.2f} , {salida[-1][1]:.2f} ", f"BC Line Arc= {len(salida)} "]
    L += ["".join(num(v) for q in salida[i:i + 2] for v in q) for i in range(0, len(salida), 2)]
    L += ["BC Line Text Position= 1.79769313486232E+308 , 1.79769313486232E+308 ",
          "LCMann Time=dic/30/1899 00:00:00", "LCMann Region Time=dic/30/1899 00:00:00", "LCMann Table=0",
          "Chan Stop Cuts=-1 ", "", "", "", "Use User Specified Reach Order=0", "GIS Ratio Cuts To Invert=-1",
          "GIS Limit At Bridges=0", "Composite Channel Slope=5"]
    return "\n".join(L) + "\n", len(pts)


def numero_de_curva(caso, dom):
    lc = rasterio.open(caso["carpeta"] / "modelo" / "LandCover" / "LandCover.tif")
    a = lc.read(1)
    dentro = ~geometry_mask([dom["cuenca"]], a.shape, lc.transform)
    clase, n = np.unique(a[dentro], return_counts=True)
    cn = sum(CN_II[i] * j for i, j in zip(clase, n)) / n.sum()
    return 23 * cn / (10 + .13 * cn) if caso["suelo_humedo"] else cn  # condición húmeda (III)


def lluvia_neta(caso, total, cn):
    """Lluvia neta cada 15 min (mm) con el método del número de curva."""
    t = np.arange(0, 24.01, .25)
    fin = caso["horas_curva"]
    curva = PchipInterpolator(*caso["curva"])
    acumulada = np.where(t <= fin, curva(np.minimum(t, fin)), 1.0) * total
    s = 25400 / cn - 254
    neta = np.where(acumulada > .2 * s, (acumulada - .2 * s) ** 2 / (acumulada + .8 * s), 0)
    inc = np.r_[0, np.diff(neta)]
    return np.r_[inc, np.zeros((caso["horas_total"] - 24) * 4)], neta[-1]


def flujo(caso, dom, titulo, total, cn):
    v, pe = lluvia_neta(caso, total, cn)

    def lugar(linea):
        return "Boundary Location=" + ",".join([" " * 16, " " * 16, " " * 8, " " * 8, " " * 16,
                                                caso["area2d"].ljust(16), " " * 16, linea.ljust(32), " " * 64, " " * 64])
    L = [f"Flow Title={titulo}", "Program Version=7.00", "BEGIN FILE DESCRIPTION:",
         f"P={total} mm; lluvia neta con CN={cn:.1f} (Pe={pe:.1f} mm)", "END FILE DESCRIPTION:", "Use Restart= 0 ",
         lugar(caso["linea_salida"]), f"Friction Slope={dom['pendiente']}", lugar(""), "Interval=15MIN",
         f"Precipitation Hydrograph= {len(v)} "]
    L += ["".join(f"{q:8.3f}" for q in v[i:i + 10]) for i in range(0, len(v), 10)]
    return "\n".join(L) + "\n" + (PLANTILLAS / "flujo_cola.txt").read_text()


def plan(caso, n, titulo):
    cambio = {"Plan Title": titulo, "Short Identifier": titulo.ljust(64), "Simulation Date": caso["fechas"],
              "Flow File": f"u{n}"}
    lineas = (PLANTILLAS / "plan.txt").read_text().split("\n")
    return "\n".join(f"{c}={cambio[c]}" if (c := l.split("=")[0]) in cambio else l for l in lineas)


def main(nombre):
    caso = leer_caso(nombre)
    dom = json.load(open(caso["carpeta"] / "datos" / "dominio.json"))
    destino = caso["carpeta"] / "reconstruido" / "modelo"
    destino.mkdir(parents=True, exist_ok=True)
    cn = numero_de_curva(caso, dom)
    g, celdas = geometria(caso, dom)
    archivos = {"g01": g}
    for n, (titulo, total, _) in caso["planes"].items():
        archivos[f"u{n}"] = flujo(caso, dom, titulo, total, cn)
        archivos[f"p{n}"] = plan(caso, n, titulo)
    print(f"{nombre}: {celdas} celdas, CN={cn:.1f}")
    ignorar = ("Storage Area 2D PointsPerimeterTime", "P=", "P24=", "Tormenta ")
    for ext, texto in archivos.items():
        (destino / f"{caso['proyecto']}.{ext}").write_text(texto, encoding="latin-1", newline="\r\n")
        ref = (caso["carpeta"] / "modelo" / f"{caso['proyecto']}.{ext}").read_text(encoding="latin-1")

        def util(t):
            return [l.rstrip() for l in t.rstrip().split("\n") if not l.startswith(ignorar)]
        a, b = util(texto), util(ref)
        dif = sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))
        print(f"  .{ext}: {'idéntico al publicado' if dif == 0 else f'{dif} líneas distintas'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
