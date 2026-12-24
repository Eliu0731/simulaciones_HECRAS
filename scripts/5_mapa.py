"""Dibuja el mapa de cada caso a partir de <caso>/resultados/.

Uso: python scripts/5_mapa.py pana|lebron [pueblos picos montanas rios]   ->  <caso>/resultados/mapa_<caso>.png

El fondo es un sombreado del MDT. Los mapas publicados (mapa_inundacion_*.png) llevan imagen de
Google Satellite, que no se redistribuye aquí. Para usar tu propio fondo, guarda
<caso>/datos/fondo.jpg con la misma extensión que FONDO (UTM 19N).
"""
import json
import sys

import matplotlib
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import BoundaryNorm, LightSource, ListedColormap
from matplotlib.patches import Patch

from casos import leer_caso

COLORES = ["#c6ecff", "#4fb3ff", "#1f5fe0", "#5a0fa8"]
CLASES = ["0.15 – 0.5 m", "0.5 – 1 m", "1 – 2 m", "más de 2 m"]
FONDO = {"pana": (471600, 476300, 2071500, 2078700), "lebron": (381300, 394800, 2047800, 2054400)}
TEXTO = {
    "pana": dict(titulo="Inundación del arroyo Paña Paña, Hato Mayor del Rey", ventana=(472050, 474550, 2071800, 2076300),
                 tam=(17, 15.5), ejes=[(.03, .24, .46, .64), (.51, .24, .46, .64)], escala=500,
                 lluvia="Lluvia: ONAMET, normales 1971–2000 (récord de 24 h)", eje="Horas desde el inicio de la lluvia"),
    "lebron": dict(titulo="Inundación del arroyo Lebrón, 8 de abril de 2026", ventana=FONDO["lebron"],
                   tam=(15, 20), ejes=[(.03, .565, .94, .34), (.03, .19, .94, .34)], escala=1000,
                   lluvia="Lluvia: INDOMET, 8 abr 2026\nReparto por horas: supuesto", eje="Hora del 8 de abril"),
}


CAPAS = ("pueblos", "picos", "montanas", "rios")


def dibujar_capas(a, datos, capas, ventana):
    """Capas opcionales. Nombres y posiciones: GeoNames; ríos: INDRHI; todas las alturas se leen del MDT."""
    x0, x1, y0, y1 = ventana
    todo = json.load(open(datos / "capas.json", encoding="utf8"))
    halo = [pe.withStroke(linewidth=2.5, foreground="white")]
    if "rios" in capas:
        mejor = {}
        for r in todo["rios"]:
            p = np.array(r["linea"], float)
            a.plot(p[:, 0], p[:, 1], color="#0b6e99", lw=1, zorder=3)
            dentro = p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)]
            if r["nombre"] and len(dentro) > len(mejor.get(r["nombre"], ())):
                mejor[r["nombre"]] = dentro
    lienzo = a.figure.canvas
    lienzo.draw()
    marco, usadas = a.get_window_extent(), []

    def etiqueta(texto, x, y, **k):
        """Coloca el texto donde no choque con otro ni se salga del mapa; si no cabe, lo omite."""
        for dx, dy, ha, va in ((5, 3, "left", "bottom"), (-5, 3, "right", "bottom"), (5, -3, "left", "top"),
                               (-5, -3, "right", "top")):
            t = a.annotate(texto, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                           path_effects=halo, zorder=7, **k)
            c = t.get_window_extent(lienzo.get_renderer())
            if marco.contains(c.x0, c.y0) and marco.contains(c.x1, c.y1) and not any(c.overlaps(u) for u in usadas):
                usadas.append(c)
                return
            t.remove()

    estilo = {"pueblos": ("o", "#222222"), "picos": ("^", "#8a2b06"), "montanas": ("^", "#5b4a1f")}
    for tipo in ("pueblos", "montanas", "picos"):
        if tipo not in capas:
            continue
        marca, color = estilo[tipo]
        for q in todo[tipo]:
            if not (x0 < q["x"] < x1 and y0 < q["y"] < y1):
                continue
            a.plot(q["x"], q["y"], marca, color=color, ms=5, mec="white", mew=.7, zorder=7)
            texto = f"{q['nombre']}\n{q['altura_m']} m" if q["nombre"] else f"{q['altura_m']} m"
            etiqueta(texto, q["x"], q["y"], fontsize=8.5, color=color)
    if "rios" in capas:
        for n, p in mejor.items():
            for k in (.5, .3, .7, .15, .85):
                antes = len(usadas)
                etiqueta(n, *p[int(k * (len(p) - 1))], color="#0b6e99", fontsize=9, style="italic")
                if len(usadas) > antes:
                    break


def main(nombre, planes=None, res=None, capas=(), salida=None):
    caso, tx = leer_caso(nombre), TEXTO[nombre]
    datos, res = caso["carpeta"] / "datos", res or caso["carpeta"] / "resultados"
    planes = planes or caso["planes"]
    uno = len(planes) == 1
    tam = (tx["tam"][0], 12) if uno and nombre == "lebron" else tx["tam"]
    ejes = [{"pana": (.24, .24, .5, .64), "lebron": (.03, .25, .94, .60)}[nombre]] if uno else tx["ejes"]
    resumen = json.load(open(res / "resumen.json"))
    cuenca = json.load(open(datos / "dominio.json"))["cuenca"]["coordinates"][0]
    mapa, norma = ListedColormap(COLORES), BoundaryNorm([.15, .5, 1, 2, 40], 4)
    if (datos / "fondo.jpg").exists():
        fondo, ext, cm = plt.imread(datos / "fondo.jpg"), FONDO[nombre], None
    else:
        ds = rasterio.open(datos / "MDT_corregido_15m.tif")
        fondo = LightSource(315, 45).hillshade(ds.read(1), dx=15, dy=15, vert_exag=4)
        ext, cm = (ds.bounds.left, ds.bounds.right, ds.bounds.bottom, ds.bounds.top), "gray"
    fig = plt.figure(figsize=tam, facecolor="white")
    propia = any(p not in caso["planes"].values() for p in planes.values())
    titulo_mapa = tx["titulo"].replace(", 8 de abril de 2026", ": escenario propio") if propia else tx["titulo"]
    origen = "Lluvia: escenario definido por el usuario" if propia else tx["lluvia"]
    fig.text(.03, .96, titulo_mapa, fontsize=23, fontweight="bold")
    fig.text(.03, .94, "Calado máximo · HEC-RAS 7.0, modelo 2D con malla de 20 m · resultado preliminar, sin calibrar",
             fontsize=13, color="#444")
    x0, x1, y0, y1 = tx["ventana"]
    grafica = fig.add_axes([.07, .055, .48, .10])
    for eje, (titulo, lluvia, et), color in zip(ejes, planes.values(), ("#5a0fa8", "#1f8fff")):
        r = resumen[et]
        a = fig.add_axes(eje)
        a.imshow(fondo, extent=ext, cmap=cm, alpha=.8)
        d = rasterio.open(res / f"calado_max_{et}_5m.tif")
        b = d.bounds
        a.imshow(np.ma.masked_equal(d.read(1), 0), extent=(b.left, b.right, b.bottom, b.top), cmap=mapa, norm=norma,
                 interpolation="nearest", alpha=.9)
        a.plot(*zip(*cuenca), color="black" if cm else "white", lw=1.4, ls="--")
        a.set(xlim=(x0, x1), ylim=(y0, y1), xticks=[], yticks=[])
        if capas:
            dibujar_capas(a, datos, capas, tx["ventana"])
        a.set_title(f"Lluvia de {lluvia:g} mm", loc="left", fontsize=15, fontweight="bold", pad=22)
        a.text(0, 1.01, f"Pico {int(r['caudal_pico_m3s'] + .5)} m³/s · {round(r['area_05m_o_mas_m2'], -3):,} m² con 0.5 m o más",
               transform=a.transAxes, fontsize=11.5, color="#444", va="bottom")
        sx, sy = x0 + (x1 - x0) * .03, y0 + (y1 - y0) * .03
        a.plot([sx, sx + tx["escala"]], [sy, sy], color="black" if cm else "white", lw=4, solid_capstyle="butt")
        a.text(sx + tx["escala"] / 2, sy + (y1 - y0) * .012, f"{tx['escala']:,} m", ha="center", fontweight="bold",
               color="black" if cm else "white")
        q = np.array(r["caudal_salida_m3s"])
        grafica.plot(np.arange(len(q)) / 6, q, color=color, lw=2.4, label=f"{lluvia:g} mm")
    grafica.set(xlim=(0, caso["horas_total"]), ylim=(0, None), xlabel=tx["eje"], ylabel="Caudal (m³/s)")
    grafica.set_title("Caudal a la salida", loc="left", fontweight="bold")
    grafica.legend(frameon=False)
    grafica.grid(axis="y", color="#e5e5e5")
    for s in ("top", "right"):
        grafica.spines[s].set_visible(False)
    fig.legend(handles=[Patch(fc=c, ec="#777", label=t) for c, t in zip(COLORES, CLASES)]
               + [plt.Line2D([], [], color="#666", ls="--", label="Cuenca")], loc="upper left",
               bbox_to_anchor=(.58, .165), frameon=False, title="Calado máximo", alignment="left", fontsize=12)
    fig.text(.74, .158, "MDT GEM-15 de 15 m (This dataset is\nproduced by Google, CC BY 4.0), corregido\n"
             f"Cobertura: ESA WorldCover 2021\n{origen}\nWGS 84 / UTM 19N", fontsize=10.5, va="top",
             color="#333", linespacing=1.4)
    fig.text(.74, .03, "@elisaurysuárez", fontsize=13, fontweight="bold")
    salida = salida or res / f"mapa_{nombre}.png"
    fig.savefig(salida, dpi=110)
    plt.close(fig)
    return salida


if __name__ == "__main__":
    matplotlib.use("Agg")
    main(sys.argv[1] if len(sys.argv) > 1 else "", capas=sys.argv[2:])
