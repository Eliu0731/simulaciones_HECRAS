"""Corre las simulaciones en HEC-RAS 7.0 (Windows) y comprueba el resultado.

Uso:  python scripts/3_correr.py pana            (los dos planes)
      python scripts/3_correr.py lebron 01       (un solo plan)
      python scripts/3_correr.py pana --rehacer-geometria   (si cambiaste el terreno, la malla o LandCover)

HEC-RAS se busca en "C:\\Program Files (x86)\\HEC\\HEC-RAS". Si está en otra carpeta,
define la variable de entorno HECRAS_DIR con la ruta que contiene Ras.exe.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from casos import leer_caso


def carpeta_hecras():
    if os.environ.get("HECRAS_DIR"):
        candidatas = [Path(os.environ["HECRAS_DIR"])]
    else:
        base = Path(r"C:\Program Files (x86)\HEC\HEC-RAS")
        candidatas = sorted(base.glob("7.*"), reverse=True)
    for c in candidatas:
        if (c / "Ras.exe").exists():
            return c
    raise SystemExit("No encuentro HEC-RAS 7.x. Define HECRAS_DIR con la carpeta que contiene Ras.exe.")


def entorno():
    """Quita variables de Python, GDAL y PROJ que interfieren con HEC-RAS."""
    fuera = ("PYTHON", "GDAL", "PROJ", "QT", "GEOTIFF", "OSGEO")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(fuera)}
    env["PATH"] = r"C:\Windows\System32;C:\Windows"
    return env


def rehacer_geometria(ras, modelo, caso):
    """Terreno de HEC-RAS, asociación de terreno y rugosidad, y tablas de la malla."""
    def rasprocess(*args, cwd=modelo):
        print("  ", args[0])
        r = subprocess.run([str(ras / "RasProcess.exe"), *args], cwd=str(cwd), env=entorno(), capture_output=True)
        if r.returncode:
            raise SystemExit((r.stdout + r.stderr).decode("cp850", "replace"))
    terreno = modelo / "Terrain" / "Terreno_corregido.hdf"
    geom = modelo / f"{caso['proyecto']}.g01.hdf"
    rasprocess("CreateTerrain", "units=Meters", "stitch=true", f"prj={modelo / 'Terrain' / 'UTM19N.prj'}",
               f"out={terreno}", str(caso["carpeta"] / "datos" / "MDT_corregido_15m.tif"), cwd=ras)
    rasprocess("SetGeometryAssociation", f"GeometryFilename={geom}", f"TerrainFilename={terreno}",
               f"NValueFilename={modelo / 'LandCover' / 'LandCover.hdf'}")
    rasprocess("CompleteGeometry", f"GeomFilename={geom}", f"RasMapFilename={modelo / (caso['proyecto'] + '.rasmap')}")


def comprobar(hdf, caso, plan):
    try:
        import h5py
        import numpy as np
    except ImportError:
        print("   Instala h5py y numpy para comprobar el resultado automáticamente.")
        return True
    with h5py.File(hdf, "r") as h:
        if "Results/Unsteady/Summary" not in h:
            print("   ERROR: el cálculo no terminó. Mensajes de HEC-RAS:")
            print(h["Results/Summary/Compute Messages (text)"][()][0].decode("cp1252", "replace")[-1500:])
            return False
        res = h["Results/Unsteady/Summary"]
        estado = res.attrs["Solution"].decode()
        if "Successfully" not in estado:
            print("   ERROR:", estado)
            print(h["Results/Summary/Compute Messages (text)"][()][0].decode("cp1252", "replace")[-1500:])
            return False
        error = float(res["Volume Accounting"].attrs["Error Percent"])
        bc = h["Results/Unsteady/Output/Output Blocks/Base Output/Unsteady Time Series/2D Flow Areas/"
               f"{caso['area2d']}/Boundary Conditions"]
        q = np.abs(bc[f"{caso['linea_salida']} - Flow per Face"][()].sum(1)).max()
    ref = caso["esperado"][plan][0]
    bien = abs(q / ref - 1) < .01
    print(f"   {estado}. Error de volumen: {error:.3f} %")
    print(f"   Caudal pico a la salida: {q:.2f} m3/s (publicado: {ref:.2f}) -> {'COINCIDE' if bien else 'DISTINTO'}")
    return bien


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caso")
    ap.add_argument("plan", nargs="?", choices=["01", "02"])
    ap.add_argument("--rehacer-geometria", action="store_true")
    a = ap.parse_args()
    caso = leer_caso(a.caso)
    if os.name != "nt":
        raise SystemExit("HEC-RAS solo corre en Windows.")
    modelo = (caso["carpeta"] / "modelo").resolve()
    if not str(modelo).isascii():
        raise SystemExit(f"Mueve el repositorio a una ruta sin tildes ni eñes: {modelo}")
    ras = carpeta_hecras()
    print("HEC-RAS:", ras)
    if a.rehacer_geometria:
        rehacer_geometria(ras, modelo, caso)
    todo_bien = True
    for plan in ([a.plan] if a.plan else caso["planes"]):
        prj, p = modelo / f"{caso['proyecto']}.prj", modelo / f"{caso['proyecto']}.p{plan}"
        hdf = Path(f"{p}.hdf")
        hdf.unlink(missing_ok=True)
        print(f"Plan {plan}: {caso['planes'][plan][0]} (tarda entre 15 minutos y algo más de una hora)")
        t = time.time()
        subprocess.run(f'"{ras / "Ras.exe"}" -c "{prj}" "{p}"', cwd=str(modelo), env=entorno())
        print(f"   {(time.time() - t) / 60:.1f} min")
        if not hdf.exists():
            print("   ERROR: HEC-RAS no escribió", hdf.name)
            todo_bien = False
            continue
        todo_bien &= comprobar(hdf, caso, plan)
    sys.exit(0 if todo_bien else 1)


if __name__ == "__main__":
    main()
