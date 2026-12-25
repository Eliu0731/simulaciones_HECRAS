# Arroyo Hondo, Distrito Nacional

Modelo 2D de HEC-RAS 7.0, proyecto de HEC-HMS 4.14 y ficha de campo.

> **Resultados preliminares, sin calibrar.** El modelo da más altura de agua que la reportada por la prensa. No deben usarse para diseñar obras ni para decidir sobre viviendas.

![Mapa del 27 de octubre de 2026](resultados/mapa_arroyo_hondo_27_octubre_2026.png)

## HEC-RAS

Abre `modelo/arroyo_hondo.prj` y usa **Run → Unsteady Flow Analysis → Compute**.

| Plan | Tormenta | Lluvia | Caudal pico a la salida | Área con 0.5 m o más | Edificios con 0.5 m o más |
|---|---|---|---|---|---|
| 01 | 18 nov 2023 | 431 mm | 491 m³/s | 1,340,000 m² | 1,128 |
| 02 | 8 abr 2026 | 283.4 mm | 338 m³/s | 1,170,000 m² | 955 |
| 03 | 4 nov 2022 | 266.7 mm | 440 m³/s | 1,288,000 m² | 1,088 |
| 04 | 27 oct 2026 | 90.4 mm | 69 m³/s | 612,000 m² | 338 |

- Las cantidades de lluvia son medidas; el reparto por horas es supuesto.
- La lluvia de los archivos `.u0x` es **neta**: ya tiene descontada la infiltración.
- Los planes 01 a 03 llevan fecha de octubre porque HEC-RAS falla con `abr` o `ene` cuando Windows está en español.
- El plan 04 se corrió con el motor oficial de HEC-RAS 7.0 para Linux. En Windows todavía no se ha corrido.
- Para el 27 de octubre, la prensa solo reportó la crecida de la cañada Arenita. Los 338 edificios del modelo son casi seguro una exageración.

[Visor interactivo](https://eliu0731.github.io/simulaciones_HECRAS/visores/arroyo_hondo.html) de los planes 01 a 03.

## HEC-HMS

Abre `hms/arroyo_hondo_hms.hms`. Son seis subcuencas (19 km²), pérdidas por número de curva y tránsito Muskingum.

| Corrida | Lluvia | Suelo | Pico en Cuesta Hermosa | Pico a la salida |
|---|---|---|---|---|
| `Hondo_Abr08_283mm` | 283.4 mm, Jardín Botánico | Húmedo | 287 m³/s | 359 m³/s |
| `Hondo_Abr08_142mm` | 142 mm, Arroyo Hondo, hasta 8:30 a. m. | Húmedo | 133 m³/s | 166 m³/s |
| `Hondo_Oct27_90mm` | 90.4 mm, Arroyo Hondo Viejo | Húmedo | 64 m³/s | 82 m³/s |
| `Hondo_Ago31_80mm` | Unos 80 mm en el Distrito Nacional | Normal | 46 m³/s | 55 m³/s |
| `Hondo_May24_43mm` | 42.7 mm, Arroyo Hondo | Normal | 20 m³/s | 22 m³/s |

Lluvias de INDOMET. El reparto por horas y la humedad del suelo son supuestos.

![Caudales](hms/comparacion/caudales_arroyo_hondo_2026.png)

## Ficha de campo

[`ficha_campo_arroyo_hondo.pdf`](ficha_campo_arroyo_hondo.pdf): diez sitios con mapa y coordenadas, cómo medir y una hoja para llenar por cada puente o alcantarilla. El modelo todavía no incluye esas obras; las medidas permitirán agregarlas.

## Carpetas

- `datos`: MDT corregido, dominio, cauce y registro de inundaciones del Distrito Nacional con sus fuentes.
- `modelo`: geometría, planes, lluvias, terreno y rugosidad. Los `.p0x.hdf` no están porque pasan de 100 MB; se generan al correr.
- `resultados`: calado y velocidad máximos (GeoTIFF de 5 m), manchas (SHP), edificios con agua, alturas leídas del MDT (GPKG) y mapas.
- `hms`: proyecto de HEC-HMS con sus resultados.

Las fuentes y licencias están en el [README principal](../README.md#fuentes).

@elisaurysuárez
