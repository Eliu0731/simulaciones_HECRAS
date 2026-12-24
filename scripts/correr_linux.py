"""Corre las simulaciones en Linux o Google Colab con el motor oficial de HEC-RAS 7.0 para Linux.

La malla, las tablas del terreno y la rugosidad ya vienen calculadas (.g01.hdf), así que solo hace falta
el motor RasUnsteady. Se descarga del sitio oficial de HEC; este repositorio no lo redistribuye.

Uso:  python scripts/correr_linux.py pana 02
      python scripts/correr_linux.py lebron 01 --lluvia 250     (otra lluvia, en mm)
Requiere: sudo apt-get install msitools
"""
import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casos import leer_caso  # noqa: E402

URL = ("https://github.com/HydrologicEngineeringCenter/hec-downloads/releases/download/1.0.45/"
       "HEC-RAS_70_with_Linux_Setup.exe")
TRABAJO = Path(os.environ.get("HECRAS_TRABAJO", Path.home() / "hecras_linux"))
LLUVIA = "Event Conditions/Unsteady/Boundary Conditions/Precipitation Hydrographs/2D: "


def instalar_motor():
    """Descarga el instalador oficial (326 MB), comprueba su SHA-256 y extrae solo el motor de Linux."""
    motor = TRABAJO / "motor"
    if (motor / "RasUnsteady").exists():
        return motor
    if not shutil.which("msiextract"):
        raise SystemExit("Falta msitools: sudo apt-get install msitools")
    TRABAJO.mkdir(parents=True, exist_ok=True)
    exe, tmp = TRABAJO / "hecras70.exe", TRABAJO / "tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    print("Descargando HEC-RAS 7.0 del sitio oficial…")
    urllib.request.urlretrieve(URL, exe)
    extraer = importlib.import_module("terceros.extraer_instalador")
    extraer.extract_installer(exe, tmp / "exe")
    subprocess.run(["msiextract", "-C", str(tmp / "msi"), str(tmp / "exe" / "HEC-RAS 7.0.msi")], check=True,
                   stdout=subprocess.DEVNULL)
    origen = next((tmp / "msi").rglob("Linux/RasUnsteady")).parent
    shutil.copytree(origen, motor, dirs_exist_ok=True)
    (motor / "RasUnsteady").chmod(0o755)
    shutil.rmtree(tmp)
    exe.unlink()
    print("Motor listo:", motor)
    return motor


def preparar(nombre, plan, lluvia=None):
    """Arma el archivo de entrada: geometría publicada + condiciones del plan. Devuelve su ruta."""
    caso = leer_caso(nombre)
    modelo, pro = caso["carpeta"] / "modelo", caso["proyecto"]
    d = TRABAJO / "corridas" / f"{nombre}_{plan if lluvia is None else f'{lluvia:g}mm'}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    entrada = d / f"{pro}.p{plan}.tmp.hdf"
    shutil.copy(modelo / "linux" / f"p{plan}.entrada.hdf", entrada)
    shutil.copy(modelo / "linux" / f"p{plan}.b.txt", d / f"{pro}.b{plan}")
    shutil.copy(modelo / "linux" / "x01.txt", d / f"{pro}.x01")
    with h5py.File(entrada, "r+") as h, h5py.File(modelo / f"{pro}.g01.hdf", "r") as g:
        g.copy("Geometry", h)
        if lluvia is not None:
            construir = importlib.import_module("2_construir_modelo")
            dom = json.load(open(caso["carpeta"] / "datos" / "dominio.json"))
            neta, total = construir.lluvia_neta(caso, lluvia, construir.numero_de_curva(caso, dom))
            datos = h[LLUVIA + caso["area2d"]]
            assert len(neta) == datos.shape[0]
            datos[:, 1] = neta.round(3)
            print(f"Lluvia de {lluvia:g} mm -> {total:.1f} mm netos tras la infiltración")
    return entrada


def correr(nombre, plan, lluvia=None, avance=None):
    """Corre un plan. `avance` es una función opcional que recibe la fracción completada (0 a 1)."""
    caso, motor = leer_caso(nombre), instalar_motor()
    entrada = preparar(nombre, plan, lluvia)
    libs = motor / "libs"
    env = dict(os.environ, LD_LIBRARY_PATH=f"{libs}:{libs / 'mkl'}:{libs / 'rhel_8'}")
    t, visto = time.time(), -1
    with open(entrada.parent / "motor.log", "w") as log:
        p = subprocess.Popen([str(motor / "RasUnsteady"), entrada.name, "x01"], cwd=entrada.parent, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        try:
            for linea in p.stdout:
                log.write(linea)
                m = re.search(r"SIMTIME=\s*([\d.]+)", linea)
                if m:
                    f = min(float(m.group(1)) / caso["horas_total"], 1)
                    if int(f * 100) != visto:
                        visto = int(f * 100)
                        if avance:
                            avance(f)
                        elif visto % 5 == 0:
                            print(f"  {visto} %  ({(time.time() - t) / 60:.0f} min)", flush=True)
        finally:
            if p.poll() is None and sys.exc_info()[0]:
                p.kill()
            p.wait()
    salida = entrada.with_name(entrada.name.replace(".tmp.hdf", ".hdf"))
    entrada.rename(salida)
    r = resumen(salida, caso)
    r["minutos"] = round((time.time() - t) / 60, 1)
    if lluvia is None:
        r["publicado"] = caso["esperado"][plan][0]
        r["coincide"] = abs(r["caudal_pico"] / r["publicado"] - 1) < .01
    return salida, r


def resumen(hdf, caso):
    with h5py.File(hdf, "r") as h:
        s = h.get("Results/Unsteady/Summary")
        if s is None or b"Successfully" not in s.attrs["Solution"]:
            raise RuntimeError(f"El cálculo no terminó. Revisa {hdf.parent / 'motor.log'}")
        bc = h["Results/Unsteady/Output/Output Blocks/Base Output/Unsteady Time Series/2D Flow Areas/"
               f"{caso['area2d']}/Boundary Conditions/{caso['linea_salida']} - Flow per Face"][()]
        return dict(caudal_pico=round(float(np.abs(bc.sum(1)).max()), 2),
                    error_volumen=float(s["Volume Accounting"].attrs["Error Percent"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("caso")
    ap.add_argument("plan", choices=["01", "02"])
    ap.add_argument("--lluvia", type=float)
    a = ap.parse_args()
    ruta, r = correr(a.caso, a.plan, a.lluvia)
    print(ruta)
    print(f"Caudal pico: {r['caudal_pico']} m3/s. Error de volumen: {r['error_volumen']:.3f} %. {r['minutos']} min")
    if "publicado" in r:
        print(f"Publicado: {r['publicado']} m3/s -> {'COINCIDE' if r['coincide'] else 'DISTINTO'}")
