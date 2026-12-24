"""Convierte los resultados de HEC-RAS en calado, velocidad y manchas de inundación (áreas en m2).

Uso: python scripts/4_posproceso.py pana|lebron   ->  <caso>/resultados/
Necesita los .p01.hdf y .p02.hdf que genera 3_correr.py.
"""
import json
import sys

import h5py
import numpy as np
import rasterio
import shapefile
from rasterio.features import geometry_mask, shapes
from rasterio.warp import Resampling, reproject
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import label
from scipy.spatial import Delaunay, cKDTree
from shapely.geometry import shape

from casos import leer_caso

SALIDA = "Results/Unsteady/Output/Output Blocks/Base Output/"
CLASES = {1: "0.15-0.5 m", 2: "0.5-1 m", 3: "1-2 m", 4: "> 2 m"}
PX, MINIMO, PARCHE = 5.0, .15, 2500  # tamaño de píxel (m), calado mínimo (m), parche mínimo (m2)


def nivel(caso, centros, ws, mojada, X, Y, dentro):
    """Nivel del agua interpolado entre los centros de las celdas mojadas."""
    W = np.full(X.shape, np.nan)
    P = np.c_[X[dentro], Y[dentro]]
    if caso["metodo"] == "lineal":
        W[dentro] = LinearNDInterpolator(centros[mojada], ws[mojada])(P)
        W[dentro] = np.where(mojada[cKDTree(centros).query(P)[1]], W[dentro], np.nan)
        return W
    tri = Delaunay(centros)
    s = tri.find_simplex(P)
    b = np.einsum("ijk,ik->ij", tri.transform[s, :2], P - tri.transform[s, 2])
    peso = np.c_[b, 1 - b.sum(1)]
    peso[s < 0] = 0
    v = tri.simplices[s]
    peso = peso * mojada[v]
    suma = peso.sum(1)
    W[dentro] = np.where(suma > 1e-6, (peso * np.where(mojada, ws, 0)[v]).sum(1) / np.maximum(suma, 1e-6), np.nan)
    return W


def main(nombre, planes=None, hdf=None, res=None):
    """`planes`, `hdf` (plan -> ruta) y `res` permiten procesar corridas hechas en otra carpeta (Colab)."""
    caso = leer_caso(nombre)
    base = caso["carpeta"]
    planes = planes or caso["planes"]
    hdf = hdf or {p: base / "modelo" / f"{caso['proyecto']}.p{p}.hdf" for p in planes}
    res = res or base / "resultados"
    res.mkdir(parents=True, exist_ok=True)
    dom = json.load(open(base / "datos" / "dominio.json"))
    mdt = rasterio.open(base / "datos" / "MDT_corregido_15m.tif")
    lc = rasterio.open(base / "modelo" / "LandCover" / "LandCover.tif")
    x0, y0, x1, y1 = shape(dom["dominio"]).bounds
    x0, y0, x1, y1 = np.floor(x0 / PX) * PX, np.floor(y0 / PX) * PX, np.ceil(x1 / PX) * PX, np.ceil(y1 / PX) * PX
    nx, ny = int((x1 - x0) / PX), int((y1 - y0) / PX)
    T = rasterio.transform.from_origin(x0, y1, PX, PX)
    z, cob = np.zeros((ny, nx), "f4"), np.zeros((ny, nx), "i4")
    reproject(mdt.read(1), z, src_transform=mdt.transform, src_crs=mdt.crs, dst_transform=T, dst_crs=mdt.crs,
              resampling=Resampling.bilinear)
    reproject(rasterio.band(lc, 1), cob, dst_transform=T, dst_crs=mdt.crs, resampling=Resampling.nearest)
    X, Y = np.meshgrid(x0 + PX / 2 + PX * np.arange(nx), y1 - PX / 2 - PX * np.arange(ny))
    dentro = ~geometry_mask([dom["dominio"]], (ny, nx), T)
    contar = ~geometry_mask([dom["cuenca"]], (ny, nx), T) if caso["solo_cuenca"] else dentro
    perfil = dict(driver="GTiff", width=nx, height=ny, count=1, dtype="float32", crs=mdt.crs, transform=T, nodata=0,
                  compress="lzw")
    resumen = {}
    for plan, (titulo, lluvia, etiqueta) in planes.items():
        with h5py.File(hdf[plan], "r") as h:
            g = h[f"Geometry/2D Flow Areas/{caso['area2d']}"]
            n = int(h["Geometry/2D Flow Areas/Attributes"]["Cell Count"][0])
            centros, fondo = g["Cells Center Coordinate"][:n], g["Cells Minimum Elevation"][:n]
            maximos = h[f"{SALIDA}Summary Output/2D Flow Areas/{caso['area2d']}"]
            ws = maximos["Maximum Water Surface"][0, :n]
            vel = np.abs(maximos["Maximum Face Velocity"][()][0])
            caras = g["FacePoints Coordinate"][()][g["Faces FacePoint Indexes"][()]].mean(1)
            bc = h[f"{SALIDA}Unsteady Time Series/2D Flow Areas/{caso['area2d']}/Boundary Conditions"]
            q = np.abs(bc[f"{caso['linea_salida']} - Flow per Face"][()].sum(1))
        en_celda = np.where(np.isfinite(fondo), ws - fondo, 0)
        W = nivel(caso, centros, ws, en_celda > .02, X, Y, dentro)
        cal = np.where(np.isfinite(W), W - z, 0)
        cal[dentro] = np.minimum(cal[dentro], en_celda[cKDTree(centros).query(np.c_[X[dentro], Y[dentro]])[1]])
        cal = np.where(cal >= MINIMO, cal, 0).astype("f4")
        parche, _ = label(cal > 0, np.ones((3, 3)))
        cal[np.bincount(parche.ravel())[parche] * PX**2 < PARCHE] = 0
        v = np.where(cal > 0, np.nan_to_num(LinearNDInterpolator(caras, vel)(X, Y)), 0).astype("f4")
        for tipo, a in (("calado", cal), ("velocidad", v)):
            with rasterio.open(res / f"{tipo}_max_{etiqueta}_5m.tif", "w", **perfil) as f:
                f.write(a, 1)
        cl = np.digitize(cal, [MINIMO, .5, 1., 2.]).astype("u1")
        for ext in ("shp", "shx", "dbf"):
            (res / f"mancha_{etiqueta}.{ext}").unlink(missing_ok=True)
        with shapefile.Writer(str(res / f"mancha_{etiqueta}")) as w:
            w.field("clase", "C", 20)
            w.field("area_m2", "N", 14, 0)
            for geo, k in shapes(cl, mask=cl > 0, transform=T):
                p = shape(geo)
                w.poly([list(p.exterior.coords)] + [list(i.coords) for i in p.interiors])
                w.record(CLASES[int(k)], round(p.area))
        (res / f"mancha_{etiqueta}.prj").write_text((base / "modelo" / "Terrain" / "UTM19N.prj").read_text())

        def m2(mascara):
            return int((mascara & contar).sum() * PX**2)
        resumen[etiqueta] = dict(
            lluvia_mm=lluvia, caudal_pico_m3s=round(float(q.max()), 2), hora_pico=round(q.argmax() / 6, 2),
            area_con_agua_m2=m2(cl > 0), area_05m_o_mas_m2=m2(cl > 1), construido_05m_o_mas_m2=m2((cl > 1) & (cob == 3)),
            calado_max_m=round(float(cal[contar].max()), 2), caudal_salida_m3s=[round(float(i), 1) for i in q])
        nota = f" (publicado: {caso['esperado'][plan][1]:,})" if caso["planes"].get(plan) == planes[plan] else ""
        print(f"{titulo}: pico {q.max():.1f} m3/s; {m2(cl > 0):,} m2 con agua; {m2(cl > 1):,} m2 con 0.5 m o más{nota}")
    with open(res / "resumen.json", "w") as f:
        json.dump(resumen, f, indent=1)
    return resumen


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
