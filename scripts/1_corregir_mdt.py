"""Corrige el MDT GEM-15 para que el agua siga el cauce.

GEM-15 confunde las copas del bosque de galería con el terreno y crea represas falsas.
 1. Rellena los vacíos.
 2. Solo Lebrón: graba el cauce de INDRHI en el tramo final.
 3. Abre el cauce (breaching) en las corrientes con más de 0.25 km2 donde el MDT bloquea el agua.

Uso: python scripts/1_corregir_mdt.py pana|lebron   ->  <caso>/reconstruido/MDT_corregido_15m.tif
"""
import heapq
import json
import sys

import numpy as np
import rasterio
from rasterio.fill import fillnodata
from shapely.geometry import LineString

from casos import leer_caso


def rutas_de_flujo(z):
    """Inundación por prioridad desde los bordes: celda receptora, orden y área drenada (km2)."""
    n, m = z.shape
    visto = np.zeros(z.shape, bool)
    receptor = -np.ones(n * m, int)
    cola, orden = [], []
    for r in range(n):
        for c in ((0, m - 1) if 0 < r < n - 1 else range(m)):
            heapq.heappush(cola, (z[r, c], r, c))
            visto[r, c] = True
    while cola:
        _, r, c = heapq.heappop(cola)
        orden.append(r * m + c)
        for i in range(max(r - 1, 0), min(r + 2, n)):
            for j in range(max(c - 1, 0), min(c + 2, m)):
                if not visto[i, j]:
                    visto[i, j] = True
                    receptor[i * m + j] = r * m + c
                    heapq.heappush(cola, (z[i, j], i, j))
    area = np.ones(n * m)
    for k in reversed(orden):
        if receptor[k] >= 0:
            area[receptor[k]] += area[k]
    return receptor, orden, area * 225 / 1e6


def isotonica_decreciente(y):
    bloques = []
    for v in -y:
        bloques.append([v, 1])
        while len(bloques) > 1 and bloques[-2][0] > bloques[-1][0]:
            v2, n2 = bloques.pop()
            v1, n1 = bloques.pop()
            bloques.append([(v1 * n1 + v2 * n2) / (n1 + n2), n1 + n2])
    return -np.concatenate([[v] * k for v, k in bloques])


def grabar_cauce(z0, ds, datos, cfg):
    """Baja las celdas del cauce oficial a un perfil que siempre desciende."""
    z = z0.copy()
    linea = LineString([p for parte in json.load(open(datos / "cauce.json")) for p in parte])
    celdas = []
    for k in np.arange(cfg["desde"], linea.length, 5.0):
        q = linea.interpolate(k)
        rc = tuple(map(int, ds.index(q.x, q.y)))
        if not celdas or celdas[-1] != rc:
            if celdas and abs(celdas[-1][0] - rc[0]) == 1 and abs(celdas[-1][1] - rc[1]) == 1:
                a, b = (celdas[-1][0], rc[1]), (rc[0], celdas[-1][1])
                celdas.append(a if z0[a] < z0[b] else b)
            celdas.append(rc)
    minimos = np.array([z0[max(r - 3, 0):r + 4, max(c - 3, 0):c + 4].min() for r, c in celdas])
    p = isotonica_decreciente(minimos)
    p = np.minimum.accumulate(np.convolve(np.pad(p, 12, "edge"), np.ones(25) / 25, "valid"))
    p -= np.arange(len(p)) * .002
    for rc, v in zip(celdas, p):
        z[rc] = min(z[rc], v)
    # ribera arbolada: como mucho 2 m por encima del fondo (supuesto)
    wc = rasterio.open(datos / "WorldCover_10m.tif")
    clase = wc.read(1)
    for (r, c), v in zip(celdas, p):
        if ds.xy(r, c)[0] < cfg["ribera_desde_x"]:
            continue
        for i in range(r - 1, r + 2):
            for j in range(c - 1, c + 2):
                x, y = ds.xy(i, j)
                if clase[wc.index(x, y)] in (10, 90) and z[i, j] > v + cfg["ribera"]:
                    z[i, j] = v + cfg["ribera"]
    return z


def main(nombre):
    caso = leer_caso(nombre)
    datos, salida = caso["carpeta"] / "datos", caso["carpeta"] / "reconstruido"
    salida.mkdir(exist_ok=True)
    ds = rasterio.open(datos / "MDT_GEM15_15m.tif")
    a = ds.read(1)
    vacio = ~np.isfinite(a)
    z0 = fillnodata(np.where(vacio, 0, a).astype("f4"), mask=(~vacio).astype("u1"),
                    max_search_distance=caso["relleno"]).astype("f8")
    z = grabar_cauce(z0, ds, datos, caso["cauce"]) if caso["cauce"] else z0
    receptor, orden, area = rutas_de_flujo(z)
    b = z.ravel().copy()
    for k in reversed(orden):
        q = receptor[k]
        if q >= 0 and area[k] > caso["umbral"] and b[q] > b[k] - caso["bajada"]:
            b[q] = b[k] - caso["bajada"]
    b = b.reshape(z.shape)
    perfil = dict(driver="GTiff", dtype="float32", nodata=-9999, count=1, width=ds.width, height=ds.height,
                  crs=ds.crs, transform=ds.transform)
    with rasterio.open(salida / "MDT_corregido_15m.tif", "w", **perfil) as f:
        f.write(b.astype("f4"), 1)
    ref = rasterio.open(datos / "MDT_corregido_15m.tif").read(1)
    print(f"{nombre}: {int((z0 - b > .05).sum())} celdas rebajadas; "
          f"diferencia máxima con el MDT publicado: {np.abs(ref - b).max():.4f} m")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
