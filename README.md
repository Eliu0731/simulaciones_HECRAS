# Simulaciones de inundación en HEC-RAS

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Eliu0731/simulaciones_HECRAS/blob/main/simulacion_colab.ipynb)

Tres modelos 2D de lluvia directa sobre malla para HEC-RAS 7.0 y dos proyectos de HEC-HMS 4.14:

1. **Arroyo Paña Paña**, Hato Mayor del Rey.
2. **Arroyo Lebrón**, Los Alcarrizos, La Guáyiga y Pedro Brand: inundación del 8 de abril de 2026. Incluye proyecto de HEC-HMS.
3. **Arroyo Hondo**, Distrito Nacional: cuatro tormentas de 2022 a 2026. Incluye proyecto de HEC-HMS y ficha de campo. [Ver su página](arroyo_hondo/README.md).

> **Resultados preliminares, sin calibrar.** Sirven para ver dónde se acumula el agua. No deben usarse para diseñar obras ni para decidir sobre viviendas.

| Paña Paña | Lebrón |
|---|---|
| ![Mapa del Paña Paña](arroyo_pana_pana/resultados/mapa_inundacion_pana_pana.png) | ![Mapa del Lebrón](arroyo_lebron/resultados/mapa_inundacion_arroyo_lebron.png) |

## Resultados

| Caso | Lluvia | Caudal pico a la salida | Área con agua (0.15 m o más) | Área con 0.5 m o más |
|---|---|---|---|---|
| Paña Paña, plan 01 | 237.3 mm en 24 h | 119 m³/s | 1,828,000 m² | 903,000 m² |
| Paña Paña, plan 02 | 150 mm en 24 h | 46 m³/s | 1,043,000 m² | 492,000 m² |
| Lebrón, plan 01 | 177 mm | 159 m³/s | 4,086,000 m² | 2,862,000 m² |
| Lebrón, plan 02 | 314 mm | 434 m³/s | 5,480,000 m² | 4,118,000 m² |
| Arroyo Hondo, plan 01 | 431 mm | 491 m³/s | 1,894,000 m² | 1,340,000 m² |
| Arroyo Hondo, plan 02 | 283.4 mm | 338 m³/s | 1,640,000 m² | 1,170,000 m² |
| Arroyo Hondo, plan 03 | 266.7 mm | 440 m³/s | 1,826,000 m² | 1,288,000 m² |
| Arroyo Hondo, plan 04 | 90.4 mm | 69 m³/s | 909,000 m² | 612,000 m² |

En el Paña Paña las áreas cuentan solo la cuenca del arroyo. En el Lebrón cuentan todo el dominio modelado. En Arroyo Hondo cuentan la zona publicada en su mapa (`zona` en `datos/dominio.json`).

## Proyectos de HEC-HMS

En HEC-HMS 4.14, usa **File → Open** y elige el archivo `.hms`:

| Proyecto | Corridas | Caudal pico a la salida |
|---|---|---|
| [`arroyo_lebron/hms`](arroyo_lebron/hms) | 177 mm con suelo húmedo, normal y seco | 214, 171 y 105 m³/s |
| | 314 mm con suelo húmedo | 412 m³/s |
| [`arroyo_hondo/hms`](arroyo_hondo/hms) | Cinco lluvias de 2026 | Ver [su página](arroyo_hondo/README.md) |

Las tormentas del Lebrón están en octubre dentro del modelo, igual que en HEC-RAS. La carpeta `comparacion` de cada proyecto tiene la gráfica y los hidrogramas en CSV. HMS y RAS calculan de forma distinta, así que sus picos no coinciden.

## Visores interactivos

Se abren y se reproducen en el navegador, sin descargar nada:

- [Arroyo Hondo](https://eliu0731.github.io/simulaciones_HECRAS/visores/arroyo_hondo.html), Distrito Nacional
- [Río Jaya](https://eliu0731.github.io/simulaciones_HECRAS/visores/rio_jaya.html), San Francisco de Macorís
- [Arroyo La Yuca](https://eliu0731.github.io/simulaciones_HECRAS/visores/arroyo_la_yuca.html), Santo Domingo Norte
- [Arroyo Lebrón](https://eliu0731.github.io/simulaciones_HECRAS/visores/arroyo_lebron.html), Los Alcarrizos, La Guáyiga y Pedro Brand
- [Arroyo Paña Paña](https://eliu0731.github.io/simulaciones_HECRAS/visores/arroyo_pana_pana.html), Hato Mayor del Rey
- [Portada con todos](https://eliu0731.github.io/simulaciones_HECRAS/)

Muestran la crecida cuadro por cuadro, cambian entre las lluvias y dan el calado de cualquier punto. También funcionan sin conexión: descarga el archivo de la carpeta `visores` y ábrelo. Del Jaya y La Yuca solo está publicado el visor. En Arroyo Hondo las tres lluvias son medidas y el reparto por horas es un supuesto; el modelo da más altura de agua que la reportada por la prensa el 8 de abril de 2026. En el Jaya, la lluvia de 100 mm es un supuesto: el horario es el que dio la prensa para el 11 de mayo de 2024.

## Videos

| Paña Paña | Lebrón |
|---|---|
| [237.3 mm](arroyo_pana_pana/resultados/video_pana_record237.mp4) · [150 mm](arroyo_pana_pana/resultados/video_pana_P150.mp4) | [177 mm](arroyo_lebron/resultados/video_lebron_177mm.mp4) · [314 mm](arroyo_lebron/resultados/video_lebron_314mm.mp4) |

También hay versión GIF de cada uno, y están los de Arroyo Hondo, el Jaya y La Yuca: descárgalos en la [portada](https://eliu0731.github.io/simulaciones_HECRAS/) o con los botones **Descargar MP4** y **Descargar GIF** de cada visor.

Son MP4 de unos 20 segundos, con un cuadro cada 10 minutos simulados. También se descargan desde los visores y desde Colab. Para rehacerlos: `python scripts/6_video.py lebron pueblos` (necesita ffmpeg, no HEC-RAS).

## Correr en Google Colab

Abre [`simulacion_colab.ipynb`](https://colab.research.google.com/github/Eliu0731/simulaciones_HECRAS/blob/main/simulacion_colab.ipynb), ejecuta los dos pasos y usa el panel. No necesitas Windows ni instalar HEC-RAS.

- **Lluvia:** las publicadas u otra cantidad entre 30 y 600 mm.
- **Capas del mapa:** pueblos, picos, montañas y ríos. Todas las alturas se leen del MDT.
- **Resultado:** caudal pico, áreas en m², mapa, video MP4 y descarga de los GeoTIFF y SHP. Con las lluvias publicadas, dice si el caudal coincide.
- **Tiempo de cálculo:** unos 7 minutos el Paña Paña y 27 el Lebrón, medidos en Linux con 2 núcleos. En Colab puede variar.

El cuaderno descarga el motor oficial de HEC-RAS 7.0 para Linux desde el sitio de HEC; este repositorio no lo redistribuye. Usa la malla y el terreno ya calculados: para cambiarlos hace falta Windows.

En una computadora con Linux: `sudo apt-get install msitools` y `python scripts/correr_linux.py pana 02`. Requiere Python 3.11 o posterior.

## Reproducirlas en Windows

Necesitas Windows, [HEC-RAS 7.0](https://www.hec.usace.army.mil/software/hec-ras/) y Python 3.10 o posterior.

```
git clone https://github.com/Eliu0731/simulaciones_HECRAS.git
cd simulaciones_HECRAS
pip install -r requirements.txt
python scripts/3_correr.py pana --rehacer-geometria
python scripts/4_posproceso.py pana
python scripts/5_mapa.py pana
```

Los scripts cubren el Paña Paña y el Lebrón; Arroyo Hondo se corre desde HEC-RAS. Para el Lebrón, cambia `pana` por `lebron`. Para un solo plan: `python scripts/3_correr.py lebron 01`.

Usa `--rehacer-geometria` la primera vez y siempre que cambies el terreno, la malla o la cobertura.

`3_correr.py` corre HEC-RAS, compara el caudal pico con el publicado y dice si coincide. Cada plan tarda entre 15 minutos y algo más de una hora.

También puedes abrir `arroyo_pana_pana/modelo/PanaPana2D.prj` o `arroyo_lebron/modelo/arroyo_lebron.prj` en HEC-RAS y usar **Run → Unsteady Flow Analysis → Compute**.

### Antes de correr

- **Ruta sin tildes ni eñes.** Clona el repositorio en una carpeta como `C:\hecras`.
- **Deja las fechas en octubre.** Con Windows en español, HEC-RAS escribe `ene` o `abr` y su motor falla con `Error in the time window`. Por eso la tormenta del 8 de abril aparece como 8 de octubre.
- **No borres los `.g01.hdf`.** Guardan la asociación con el terreno y la rugosidad.
- **No cierres la ventana de cálculo** que abre HEC-RAS: eso detiene la corrida.

### Reconstruir los modelos desde los datos

```
python scripts/1_corregir_mdt.py lebron
python scripts/2_construir_modelo.py lebron
```

Parten del MDT original y de `datos/dominio.json`, escriben en `<caso>/reconstruido/` y comparan con lo publicado.

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| `arroyo_*/datos` | MDT original y corregido, cauce, dominio y cuenca |
| `arroyo_*/modelo` | Proyecto de HEC-RAS: geometría, lluvias, planes, terreno y rugosidad |
| `arroyo_*/resultados` | Calado y velocidad máximos (GeoTIFF de 5 m), manchas (SHP con `area_m2`), mapa, videos MP4 y `resumen.json` |
| `visores` | Un visor interactivo por río o arroyo, cada uno en un solo archivo HTML |
| `arroyo_lebron/hms`, `arroyo_hondo/hms` | Proyectos de HEC-HMS 4.14 |
| `arroyo_hondo/ficha_campo_arroyo_hondo.pdf` | Ficha para medir puentes y alcantarillas |
| `arroyo_{pana_pana,lebron}/modelo/linux` | Condiciones de cada plan para el motor de Linux |
| `simulacion_colab.ipynb` | Panel para correr las simulaciones en Google Colab |
| `scripts` | Los seis pasos, `correr_linux.py` y `casos.py`, con los parámetros |

Los `.p0x.hdf` completos no están porque superan o rozan el límite de 100 MB por archivo de GitHub. Se regeneran al correr. Coordenadas: WGS 84 / UTM 19N.

## Método

- **Modelo:** 2D, onda difusiva, celdas de 20 m y paso de 10 s. Paña Paña tiene 33,588 celdas y simula 36 h; Lebrón, 90,313 celdas y 24 h.
- **Terreno:** GEM-15 confunde las copas del bosque de galería con el suelo y crea represas falsas. En ambos casos se abrió el cauce donde el MDT bloqueaba el agua. En el Lebrón, además, se grabó el cauce de INDRHI en el tramo final, porque el MDT mandaba el agua por Palmarejo.
- **Infiltración:** número de curva con suelos supuestos del grupo C. Paña Paña usa CN 79.4 y el Lebrón CN 90.4, por suelo húmedo. Los archivos `.u01` y `.u02` contienen la lluvia **neta**, ya descontada la infiltración.
- **Rugosidad (n de Manning):** pasto 0.045, cultivo 0.05, arbolado 0.10, construido 0.10, arbusto 0.07, humedal 0.07, suelo desnudo 0.03, agua 0.035.
- **Salida:** profundidad normal, con pendiente 0.00422 en el Paña Paña y 0.002 en el Lebrón.

### Lluvia

- **Paña Paña, 237.3 mm:** récord de 24 h de la estación Hato Mayor (ONAMET, normales 1971–2000), con distribución SCS tipo III.
- **Paña Paña, 150 mm:** escenario de comparación, sin periodo de retorno comprobado.
- **Lebrón, 177 mm:** acumulado de INDOMET en La Guáyiga hasta las 8:30 a. m. del 8 de abril de 2026.
- **Lebrón, 314 mm:** valor más alto por estación publicado ese día en el Gran Santo Domingo (Ensanche Julieta).
- **El reparto por horas del Lebrón es supuesto.** Se basa en que la lluvia se concentró entre la 1 y las 6 a. m.

### Comprobación del 8 de abril

Con 177 mm, el modelo inunda la autopista Duarte en el km 18 y Nuevo Amanecer, en la confluencia con la cañada. Son sitios que la prensa y las autoridades reportaron inundados. No hay marcas de agua para comprobar el calado.

## Limitaciones

- No incluye puentes, alcantarillas ni drenaje pluvial.
- No incluye la crecida del río Isabela ni la del cauce vecino al Paña Paña.
- El MDT de 15 m no resuelve la forma real del cauce.
- Lo más dudoso es lo que depende del cauce corregido: el ensanche al sur de Hato Mayor y el tramo del Lebrón entre el km 18 y el río Isabela.

## Fuentes

- MDT: GEM-15, Google Research. *This dataset is produced by Google.* [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modificado como se describe arriba.
- Cobertura: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. CC BY 4.0.
- Cauces: INDRHI (Lebrón) y capa nacional de hidrografía (Paña Paña).
- Nombres y posiciones de pueblos y montañas: [GeoNames](https://www.geonames.org/), CC BY 4.0. La posición de Pedro Brand se corrigió. Ríos: INDRHI. Alturas: MDT.
- Lluvia: [ONAMET, normales 1971–2000](https://agricultura.gob.do/wp-content/uploads/2018/10/NORMAL-1971-a-2000-de-75-estaciones-ONAMET.pdf); [INDOMET, La Guáyiga](https://inmobiliario.do/lluvias-caidas-desde-la-madrugada-de-este-martes-se-igualan-al-diluvio-del-04-de-noviembre-2022-afirma-gloria-ceballos/); [INDOMET, máximos por estación](https://n.com.do/2026/04/08/lluvias-santo-domingo-sectores-afectados-acumulados-record/).
- Edificios de Arroyo Hondo: huellas de Microsoft Building Footprints, [ODbL](https://opendatacommons.org/licenses/odbl/).
- Imagen de fondo de los mapas `mapa_inundacion_*.png`, de los videos y de los visores: Google Satellite.

## Licencia

[MIT](LICENSE). Cubre los scripts, los modelos, los resultados y los visores de este repositorio.

Los datos de terceros conservan sus propias condiciones: GEM-15, ESA WorldCover y GeoNames son CC BY 4.0 y exigen mantener su atribución; los edificios y los lugares de OpenStreetMap siguen la ODbL, y la imagen de Google Satellite pertenece a Google y a sus proveedores. `scripts/terceros/extraer_instalador.py` viene de [ras-commander](https://github.com/gpt-cmdr/ras-commander), también MIT; su aviso está en el archivo.

## Autor

@elisaurysuárez
