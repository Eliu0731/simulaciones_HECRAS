"""Hace un video MP4 de la crecida, un cuadro por cada 10 minutos simulados y el calado máximo al final.

Uso:  python scripts/6_video.py pana|lebron [capas]       desde los visores publicados, sin HEC-RAS
Salida: <caso>/resultados/video_<caso>_<lluvia>.mp4       (capas: pueblos picos montanas rios)

Para una corrida nueva, el cuaderno de Colab llama a main() con los .hdf que genera correr_linux.py.
Necesita ffmpeg.
"""
import base64
import gzip
import importlib
import io
import json
import re
import subprocess
import sys

import h5py
import matplotlib
import numpy as np
import rasterio
from matplotlib import font_manager
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LightSource
from matplotlib.figure import Figure
from PIL import Image, ImageDraw, ImageFont
from rasterio.features import geometry_mask
from rasterio.fill import fillnodata
from rasterio.warp import Resampling, reproject
from scipy.ndimage import label
from scipy.spatial import Delaunay, cKDTree

from casos import RAIZ, leer_caso

mapa = importlib.import_module("5_mapa")
pos = importlib.import_module("4_posproceso")

RITMO, PAUSA = 8, 24  # cuadros por segundo; cuadros que dura el máximo al final
TINTA, GRIS, LINEA = "#0c2433", "#4d6473", "#cfdce4"
CASO = {
    # nx, ny, x0, y1, r: malla del video. ini, fin: tramo simulado que se muestra, en pasos de 10 min
    "pana": dict(nx=410, ny=690, x0=471900, y1=2078600, r=10, ini=60, fin=180, tam=(1600, 1344), mapa=(0, 0, 798, 1344),
                 visor="arroyo_pana_pana.html", titulo="Arroyo Paña Paña", lugar="Hato Mayor del Rey", escala=1000,
                 marcas=[10, 15, 20, 25, 30], eje="Horas desde el inicio de la lluvia"),
    "lebron": dict(nx=900, ny=440, x0=381300, y1=2054400, r=15, ini=0, fin=144, tam=(1920, 1080), mapa=(0, 0, 1620, 792),
                   visor="arroyo_lebron.html", titulo="Arroyo Lebrón", lugar="Los Alcarrizos, La Guáyiga y Pedro Brand",
                   escala=2000, marcas=[0, 6, 12, 18, 24], eje="Hora del día"),
}
# posiciones en píxeles: título, reloj, cifras, leyenda, gráfico (x, y, ancho, alto) y créditos
SITIO = {
    "pana": dict(titulo=(840, 50), reloj=(840, 225), cifras=[(840, 400), (840, 495), (840, 590)], leyenda=(1240, 400),
                 grafico=(910, 760, 650, 290), creditos=(840, 1150)),
    "lebron": dict(titulo=(30, 820), reloj=(30, 945), cifras=[(1645, 30), (1645, 130), (1645, 230)], leyenda=(1645, 350),
                   grafico=(690, 850, 890, 165), creditos=(1645, 600)),
}


def fuente(px, negrita=False):
    ruta = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if negrita else "normal"))
    return ImageFont.truetype(ruta, px)


def clases(calado):
    return np.digitize(calado, [pos.MINIMO, .5, 1., 2.]).astype("u1")


def leer_visor(nombre):
    """Cuadros, áreas e imagen satelital que ya trae el visor publicado."""
    c = CASO[nombre]
    s = (RAIZ / "visores" / c["visor"]).read_text(encoding="utf8")
    i = s.index("const M=") + 8
    m, fin = json.JSONDecoder().raw_decode(s[i:])
    paso = float(re.search(r"const d=v\*([.\d]+)", s)[1])
    foto = Image.open(io.BytesIO(base64.b64decode(re.search(r'sat\.src="data:image/jpeg;base64,([^"]+)', s)[1])))
    cuadros = {}
    for plan, letra in (("01", "a"), ("02", "b")):
        dato = base64.b64decode(re.search(letra + r':"([A-Za-z0-9+/=]{1000,})"', s[i + fin:])[1])
        u = np.frombuffer(gzip.decompress(dato), "u1").reshape(m["n"], c["ny"], c["nx"])
        u = np.cumsum(u, axis=0, dtype="u1")
        cuadros[plan] = (np.where(u > 0, np.maximum(clases(u * paso), 1), 0).astype("u1"),
                         np.round(np.array(m[letra]["area"]) * 10) * 1000)
    return cuadros, foto.convert("RGB")


def leer_hdf(nombre, ruta):
    """Cuadros y áreas de una corrida nueva, con el mismo método que el mapa de calado."""
    caso, c = leer_caso(nombre), CASO[nombre]
    datos = caso["carpeta"] / "datos"
    dom = json.load(open(datos / "dominio.json"))
    T = rasterio.transform.from_origin(c["x0"], c["y1"], c["r"], c["r"])
    z = np.zeros((c["ny"], c["nx"]), "f4")
    with rasterio.open(datos / "MDT_corregido_15m.tif") as f:
        reproject(f.read(1), z, src_transform=f.transform, src_crs=f.crs, dst_transform=T, dst_crs=f.crs,
                  resampling=Resampling.bilinear)
    X, Y = np.meshgrid(c["x0"] + c["r"] * (np.arange(c["nx"]) + .5), c["y1"] - c["r"] * (np.arange(c["ny"]) + .5))
    dentro = ~geometry_mask([dom["dominio"]], z.shape, T)
    contar = (~geometry_mask([dom["cuenca"]], z.shape, T) if caso["solo_cuenca"] else dentro)[dentro]
    P, zp = np.c_[X[dentro], Y[dentro]], z[dentro]
    with h5py.File(ruta, "r") as h:
        g = h[f"Geometry/2D Flow Areas/{caso['area2d']}"]
        n = int(h["Geometry/2D Flow Areas/Attributes"]["Cell Count"][0])
        centros, fondo = g["Cells Center Coordinate"][:n], g["Cells Minimum Elevation"][:n]
        ws = h[f"{pos.SALIDA}Unsteady Time Series/2D Flow Areas/{caso['area2d']}/Water Surface"][c["ini"]:c["fin"] + 1, :n]
    cerca = cKDTree(centros).query(P)[1]
    if caso["metodo"] != "lineal":  # la triangulación es la misma en todos los cuadros
        tri = Delaunay(centros)
        s = tri.find_simplex(P)
        b = np.einsum("ijk,ik->ij", tri.transform[s, :2], P - tri.transform[s, 2])
        peso = np.c_[b, 1 - b.sum(1)]
        peso[s < 0] = 0
        v = tri.simplices[s]
    cuadros, areas = np.zeros((len(ws), *z.shape), "u1"), []
    for i, w in enumerate(ws):
        en_celda = np.where(np.isfinite(fondo), w - fondo, 0)
        mojada = en_celda > .02
        if mojada.sum() < 4:
            areas.append((0, 0))
            continue
        if caso["metodo"] == "lineal":
            nivel = pos.nivel(caso, centros, w, mojada, X, Y, dentro)[dentro]
        else:
            p = peso * mojada[v]
            suma = p.sum(1)
            nivel = np.where(suma > 1e-6, (p * np.where(mojada, w, 0)[v]).sum(1) / np.maximum(suma, 1e-6), np.nan)
        cal = np.minimum(np.where(np.isfinite(nivel), nivel - zp, 0), en_celda[cerca])
        k = clases(cal)
        cuadros[i][dentro] = k
        parche, _ = label(cuadros[i] > 0, np.ones((3, 3)))  # quita charcos sueltos, como en 4_posproceso.py
        cuadros[i][np.bincount(parche.ravel())[parche] * c["r"]**2 < pos.PARCHE] = 0
        k = cuadros[i][dentro]
        areas.append(((k[contar] > 0).sum() * c["r"]**2, (k[contar] > 1).sum() * c["r"]**2))
    return cuadros, np.array(areas, float)


def sombreado(nombre):
    c = CASO[nombre]
    with rasterio.open(leer_caso(nombre)["carpeta"] / "datos" / "MDT_GEM15_15m.tif") as f:
        a = f.read(1)
        a = fillnodata(np.nan_to_num(a, nan=0), (np.isfinite(a) & (f.read_masks(1) > 0)).astype("u1"), 200)
        z = np.zeros((c["ny"], c["nx"]), "f4")
        reproject(a, z, src_transform=f.transform, src_crs=f.crs, dst_crs=f.crs, resampling=Resampling.bilinear,
                  dst_transform=rasterio.transform.from_origin(c["x0"], c["y1"], c["r"], c["r"]))
    s = LightSource(315, 45).hillshade(z, vert_exag=3, dx=c["r"], dy=c["r"])
    return Image.fromarray(np.repeat((90 + 150 * s).clip(0, 255).astype("u1")[..., None], 3, 2))


def figura(tam):
    f = Figure(figsize=(tam[0] / 100, tam[1] / 100), dpi=100)
    FigureCanvasAgg(f)
    return f


def capa_fija(nombre, capas):
    """Cuenca, escala y capas elegidas, sobre fondo transparente y del tamaño del mapa."""
    c, datos = CASO[nombre], leer_caso(nombre)["carpeta"] / "datos"
    _, _, an, al = c["mapa"]
    x0, y1 = c["x0"], c["y1"]
    x1, y0 = x0 + c["nx"] * c["r"], y1 - c["ny"] * c["r"]
    f = Figure(figsize=(an / 140, al / 140), dpi=140)
    FigureCanvasAgg(f)
    f.patch.set_alpha(0)
    a = f.add_axes([0, 0, 1, 1])
    a.set(xlim=(x0, x1), ylim=(y0, y1))
    a.axis("off")
    cuenca = json.load(open(datos / "dominio.json"))["cuenca"]["coordinates"]
    for p in (cuenca if isinstance(cuenca[0][0][0], (int, float)) else [q[0] for q in cuenca])[:1]:
        p = np.array(p)
        a.plot(p[:, 0], p[:, 1], "--", color="#0c2433", lw=2.6)
        a.plot(p[:, 0], p[:, 1], "--", color="white", lw=1.3)
    if capas:
        mapa.dibujar_capas(a, datos, capas, (x0, x1, y0, y1))
    u = c["r"] * c["nx"] / an  # metros por píxel
    ex, ey = x0 + 22 * u, y0 + 22 * u
    a.fill([ex - 10 * u, ex + c["escala"] + 10 * u] * 2, [ey - 10 * u, ey - 10 * u, ey + 32 * u, ey + 32 * u], alpha=0)
    a.fill_between([ex - 10 * u, ex + c["escala"] + 10 * u], ey - 10 * u, ey + 32 * u, color="#0c2433", alpha=.85, zorder=8)
    a.plot([ex, ex + c["escala"]], [ey, ey], color="white", lw=2.5, zorder=9)
    a.text(ex, ey + 8 * u, f"{c['escala']:,} m", color="white", fontsize=8.5, weight="bold", zorder=9)
    f.canvas.draw()
    return Image.fromarray(np.asarray(f.canvas.buffer_rgba()).copy())


def base(nombre, lluvia, q, propia, satelite):
    """Panel fijo: título, leyenda, créditos y gráfico. Devuelve la imagen y la función que ubica un punto del gráfico."""
    c, s, caso = CASO[nombre], SITIO[nombre], leer_caso(nombre)
    an, al = c["tam"]
    f = figura(c["tam"])
    gx, gy, gw, gh = s["grafico"]
    a = f.add_axes([gx / an, 1 - (gy + gh) / al, gw / an, gh / al])
    t = np.arange(len(q)) / 6
    tope = max(q[c["ini"]:c["fin"] + 1].max() * 1.45, 1)
    a.plot(t, q, color="#0b4f7d", lw=2.8)
    a.set(xlim=(c["ini"] / 6, c["fin"] / 6), ylim=(0, tope), xticks=c["marcas"])
    if nombre == "lebron":
        a.set_xticklabels(["12 a. m.", "6 a. m.", "12 p. m.", "6 p. m.", "12 a. m."])
    a.tick_params(labelsize=13, colors=GRIS, length=0, pad=7)
    a.grid(axis="y", color=LINEA)
    a.set_axisbelow(True)
    a.spines[["top", "right", "left"]].set_visible(False)
    a.set_xlabel(c["eje"], fontsize=13, color=GRIS)
    a.set_title("Caudal a la salida (m³/s) y lluvia (barras)", loc="left", fontsize=15, color=TINTA, weight="bold")
    caida = np.diff(np.interp(t, *caso["curva"]) * lluvia)
    b = a.twinx()
    b.bar(t[:-1] + 1 / 12, caida, width=1 / 7, color="#7da9c4")
    b.set(ylim=(caida.max() * 3.6, 0), yticks=[])
    b.spines[["top", "right", "left", "bottom"]].set_visible(False)
    b.set_xlim(a.get_xlim())
    f.canvas.draw()
    punto = lambda k: (a.transData.transform((k / 6, q[k]))[0], al - a.transData.transform((k / 6, q[k]))[1])  # noqa: E731
    im = Image.fromarray(np.asarray(f.canvas.buffer_rgba())[..., :3].copy())
    d = ImageDraw.Draw(im)
    x, y = s["titulo"]
    d.text((x, y), c["titulo"], font=fuente(44, True), fill=TINTA)
    fecha = "" if nombre != "lebron" or propia else " · 8 de abril de 2026" if lluvia == 177 else " · escenario extremo"
    d.text((x, y + 60), f"Lluvia de {lluvia:g} mm{fecha}", font=fuente(24, True), fill="#0b4f7d")
    d.text((x, y + 95), c["lugar"], font=fuente(20), fill=GRIS)
    x, y = s["leyenda"]
    d.text((x, y), "Calado", font=fuente(20, True), fill=TINTA)
    for i, (color, texto) in enumerate(zip(mapa.COLORES, mapa.CLASES)):
        d.rectangle((x, y + 36 + 34 * i, x + 34, y + 58 + 34 * i), fill=color, outline="#6b7f8c")
        d.text((x + 46, y + 35 + 34 * i), texto, font=fuente(18), fill=TINTA)
    x, y = s["creditos"]
    if nombre == "lebron":
        origen = "Lluvia: definida por el\nusuario" if propia else "Lluvia: INDOMET.\nReparto por horas:\nsupuesto"
        texto = (f"Resultado preliminar,\nsin calibrar\n\nHEC-RAS 7.0, malla 2D\nde 20 m\nMDT GEM-15 (This dataset\nis produced by Google,\n"
                 f"CC BY 4.0), corregido\nCobertura: ESA\nWorldCover 2021\n{origen}")
        texto += "\nImagen: Google Satellite" if satelite else ""
    else:
        origen = "Lluvia: definida por el usuario" if propia else "Lluvia: ONAMET" if lluvia > 200 else "Lluvia: escenario"
        texto = (f"Resultado preliminar, sin calibrar\nHEC-RAS 7.0, malla 2D de 20 m. {origen}\nMDT GEM-15 (This dataset is produced by "
                 f"Google, CC BY 4.0), corregido\nCobertura: ESA WorldCover 2021" + (". Imagen: Google Satellite" if satelite else ""))
    d.multiline_text((x, y), texto, font=fuente(17 if nombre == "lebron" else 18), fill=GRIS, spacing=6)
    d.text((x, al - 42), "@elisaurysuárez", font=fuente(22, True), fill=TINTA)
    return im, punto


def hora(nombre, k):
    if nombre == "pana":
        return f"{k // 6} h {k % 6 * 10:02d} min", "desde el inicio de la lluvia"
    h = k // 6 % 24
    return f"{h % 12 or 12}:{k % 6 * 10:02d} {'a. m.' if h < 12 else 'p. m.'}", ""


def componer(nombre, cuadros, areas, fondo, resumen, maximo, salida, capas=(), propia=False, satelite=False, avance=None):
    c, s = CASO[nombre], SITIO[nombre]
    mx, my, mw, mh = c["mapa"]
    q = np.array(resumen["caudal_salida_m3s"])
    fijo, punto = base(nombre, resumen["lluvia_mm"], q, propia, satelite)
    capa = capa_fija(nombre, capas).resize((mw, mh))
    fondo = np.asarray(fondo.resize((mw, mh), Image.LANCZOS))
    if satelite:
        fondo = (fondo * .85).astype("u1")
    tabla = np.array([[0, 0, 0]] + [matplotlib.colors.to_rgb(x) for x in mapa.COLORES]) * 255
    fr, gr = fuente(46, True), fuente(20)
    fn, fu = fuente(32, True), fuente(16)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                           "{}x{}".format(*c["tam"]), "-r", str(RITMO), "-i", "-", "-r", "24", "-c:v", "libx264", "-crf", "22",
                           "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(salida)],
                          stdin=subprocess.PIPE)
    n = len(cuadros)
    for i in range(n + 1):
        fin = i == n
        k = np.asarray(Image.fromarray(maximo if fin else cuadros[i]).resize((mw, mh), Image.NEAREST))
        vista = np.where((k > 0)[..., None], (fondo * .12 + tabla[k] * .88).astype("u1"), fondo)
        vista = Image.fromarray(vista)
        vista.paste(capa, (0, 0), capa)
        im = fijo.copy()
        im.paste(vista, (mx, my))
        d = ImageDraw.Draw(im)
        paso = c["ini"] + i
        t1, t2 = ("Máximo", "calado mayor de cada punto") if fin else hora(nombre, paso)
        d.text(s["reloj"], t1, font=fr, fill="#c2410c")
        d.text((s["reloj"][0], s["reloj"][1] + 60), t2, font=gr, fill=GRIS)
        a = (resumen["area_con_agua_m2"], resumen["area_05m_o_mas_m2"]) if fin else areas[i]
        for (x, y), v, u in zip(s["cifras"], (q.max() if fin else q[paso], *a),
                                ("m³/s a la salida", "m² con agua", "m² con 0.5 m o más")):
            d.text((x, y), f"{round(v / 1000) * 1000:,}" if u != "m³/s a la salida" else f"{v:.0f}", font=fn, fill=TINTA)
            d.text((x, y + 40), u, font=fu, fill=GRIS)
        if not fin:
            x, y = punto(paso)
            gy, gh = s["grafico"][1], s["grafico"][3]
            d.line((x, gy, x, gy + gh), fill="#c2410c", width=2)
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill="#c2410c")
        ff.stdin.write(im.tobytes() * (PAUSA if fin else 1))
        if avance:
            avance((i + 1) / (n + 1))
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg no pudo crear el video")
    return salida


def main(nombre, planes=None, hdf=None, res=None, capas=(), avance=None):
    """Con `hdf` (plan -> ruta) usa corridas nuevas y sombreado; sin él, los visores publicados y su imagen satelital."""
    caso, c = leer_caso(nombre), CASO[nombre]
    planes, res = planes or caso["planes"], res or caso["carpeta"] / "resultados"
    todo = json.load(open(res / "resumen.json"))
    visor = None if hdf else leer_visor(nombre)
    fondo = sombreado(nombre) if hdf else visor[1]
    salidas = []
    for plan, (_, _, etiqueta) in planes.items():
        cuadros, areas = leer_hdf(nombre, hdf[plan]) if hdf else visor[0][plan]
        maximo = np.zeros((c["ny"], c["nx"]), "f4")
        with rasterio.open(res / f"calado_max_{etiqueta}_5m.tif") as f:
            reproject(f.read(1), maximo, src_transform=f.transform, src_crs=f.crs, dst_crs=f.crs,
                      resampling=Resampling.nearest, dst_transform=rasterio.transform.from_origin(c["x0"], c["y1"], c["r"], c["r"]))
        salidas.append(componer(nombre, cuadros, areas, fondo, todo[etiqueta], clases(maximo),
                                res / f"video_{nombre}_{etiqueta}.mp4", capas, caso["planes"].get(plan) != planes[plan],
                                not hdf, avance))
        print(salidas[-1])
    return salidas


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", capas=sys.argv[2:])
