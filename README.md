# Thermal digital twin of a CubeSat: monitoring surface degradation from flight telemetry

*[Versión en español más abajo](#español)*

In orbit, ultraviolet radiation, atomic oxygen and contamination slowly darken the surfaces of a satellite. They absorb more sunlight and turn more of it into heat, and in solar panels a growing fraction of the light becomes heat instead of electricity. Measuring this degradation usually requires dedicated flight experiments.

This repository contains the code of the paper *Thermal digital twin of a CubeSat from flight telemetry: degradation monitoring, orbital effects and detection limit*. The paper shows that the ordinary housekeeping data of a small satellite, its sun sensors and face temperatures, are enough to track this degradation, and it quantifies how much degradation can be detected. The method is applied to fifteen months of public telemetry from the 1U CubeSat 1KUNS-PF.

**Try the simulator online:** https://alvarlegaz.github.io/cubesat-thermal-degradation/

## How the method works

1. **Illumination from the sun sensors.** Each face carries a sun sensor, so the sunlight reaching each face is measured directly, without assuming the attitude. When no sensor sees the Sun, the satellite is in eclipse.
2. **Orbital environment from the eclipses.** The time between eclipses gives the orbital period and therefore the altitude. The eclipse duration gives the angle β between the orbit and the Sun, and the eclipse centre gives the orbital phase. From these, the model computes how much Earth infrared radiation and reflected sunlight (albedo) each face receives. The solar irradiance is corrected for the Sun–Earth distance. No external orbit data are needed.
3. **A reduced thermal network.** An eight-node model (six faces, the structure and the electronics, plus the thermistor lag) is fitted by least squares to the measured temperatures in windows of three orbits.
4. **What the telemetry can determine.** Temperatures alone cannot separate absorptance α from emissivity ε. The best-determined quantity is the ratio κ = (α − η)/ε, where η is the fraction of sunlight the solar cells convert into electricity. This ratio rises when the surfaces degrade, so its trend over the mission is the degradation indicator.
5. **Trend and detection limit.** The trend of κ is estimated with a bootstrap over calendar months, because errors in nearby windows are correlated. This sets the smallest degradation rate the data could detect.

The key point is that orbital decay and the yearly change in the Sun distance both mimic degradation. For 1KUNS-PF they produce an apparent trend of 4.9 %/yr. Once both are corrected, the trend is 0.2 %/yr (95 % CI −1.5 to 2.3), which is compatible with no degradation. The minimum detectable rate is about 2.8 %/yr at 80 % power.

## The simulator

`docs/` contains a version of the model that runs entirely in the web browser. No data are sent to any server. It reproduces steps 1–5 for any satellite telemetry file:

- **Load demo (1KUNS-PF)** analyses one-minute telemetry of 1KUNS-PF built from the public data set.
- **Use my data (CSV)** analyses your own file. It needs one row per sample with a time column in Unix seconds, six sun-sensor columns, five face temperatures in °C and one internal temperature. The page lets you assign your column names, and its *Data format* section describes every column and offers a short example file (`docs/ejemplo_formato.csv`).

The results show the trend of κ with three environment models: *fixed* (no orbit), *altitude* (view factor and Sun distance) and *full* (also albedo from orbital phase and β). They also give the minimum detectable degradation and a CSV with the fit of every window. A 3D model of 1KUNS-PF is included.

The browser version matches the Python code: on the demo file, the ratio differs by a median of 0.001 % between both.

### Run it locally

The simulator is a static site with no build step. Serve the folder with any web server; do not open `index.html` directly, because ES modules and web workers need `http://`:

```
cd docs
python -m http.server 8000
```

Open http://localhost:8000/?lang=en (without `?lang=en` the page is in Spanish).

### Publish it

GitHub Pages serves the `docs/` folder of the `main` branch, so the online version is updated with every push. In a fork, enable it in *Settings → Pages → Deploy from a branch → main, /docs*. Any other static host also works.

## Reproduce the paper

`code/` contains the Python scripts behind every number, table and figure of the paper:

| Scripts | What they do |
|---|---|
| `A1_preprocesado.py`, `A2_mapa_caras.py` | Clean the raw telemetry, split it into continuous segments and assign channels to faces |
| `modelo_termico.py`, `ajuste_rk4.py`, `entorno.py` | Thermal network, least-squares fit and orbital environment from eclipses |
| `E1`–`E6` | The four experiments of the paper (identifiability; measured illumination and out-of-sample simulation; synthetic tests; degradation trend) and their figures |
| `R1`–`R7` | Additional analyses: trend statistics, integrator convergence, identifiability on real data, demanding synthetic test, statistical power |
| `fig_red.py` | Diagram of the thermal network |
| `demo_web.py`, `demo_referencia.py` | Build the simulator's demo file and the Python reference used to check it |

Requirements: Python ≥ 3.11 and the packages in `requirements.txt`. Download `wod.csv.zip` from the Zenodo record [doi:10.5281/zenodo.4394104](https://doi.org/10.5281/zenodo.4394104) into `_data_audit/zenodo_1kunspf_4394104/`, then run `python code/A1_preprocesado.py` first. The header of each script states its inputs, outputs and usage. Intermediate results are written to `_work/`. Comments in the code are in Spanish.

## Data and licence

Telemetry: 1KUNS-PF, A. Rodionov, Zenodo, CC BY 4.0. The demo file in `docs/` is derived from it. Code: MIT licence (see `LICENSE`).

---

## Español

# Gemelo digital térmico de un CubeSat: seguimiento de la degradación de sus superficies con la telemetría de vuelo

En órbita, la radiación ultravioleta, el oxígeno atómico y la contaminación oscurecen poco a poco las superficies de un satélite. Absorben más luz solar y la convierten en calor, y en los paneles solares una fracción creciente de la luz se convierte en calor en lugar de en electricidad. Medir esa degradación suele exigir experimentos dedicados en vuelo.

Este repositorio contiene el código del artículo *Thermal digital twin of a CubeSat from flight telemetry: degradation monitoring, orbital effects and detection limit*. El artículo muestra que los datos de mantenimiento habituales de un satélite pequeño, sus sensores solares y las temperaturas de las caras, bastan para seguir esa degradación, y cuantifica cuánta se puede detectar. El método se aplica a quince meses de telemetría pública del CubeSat 1U 1KUNS-PF.

**Prueba el simulador en línea:** https://alvarlegaz.github.io/cubesat-thermal-degradation/

## Cómo funciona el método

1. **Iluminación a partir de los sensores solares.** Cada cara lleva un sensor solar, así que la luz que llega a cada cara se mide directamente, sin suponer la actitud. Cuando ningún sensor ve el Sol, el satélite está en eclipse.
2. **Entorno orbital a partir de los eclipses.** El tiempo entre eclipses da el periodo orbital y, por tanto, la altitud. La duración del eclipse da el ángulo β entre la órbita y el Sol, y su centro, la fase orbital. Con esto, el modelo calcula cuánto infrarrojo terrestre y cuánta luz reflejada por la Tierra (albedo) recibe cada cara. La irradiancia solar se corrige según la distancia Tierra–Sol. No hacen falta datos orbitales externos.
3. **Una red térmica reducida.** Un modelo de ocho nodos (seis caras, la estructura y la electrónica, más el retraso del termistor) se ajusta por mínimos cuadrados a las temperaturas medidas en ventanas de tres órbitas.
4. **Qué puede determinar la telemetría.** Solo con temperaturas no se pueden separar la absortancia α y la emisividad ε. La magnitud mejor determinada es el cociente κ = (α − η)/ε, donde η es la fracción de la luz solar que las células convierten en electricidad. Este cociente aumenta cuando las superficies se degradan, así que su tendencia a lo largo de la misión es el indicador de degradación.
5. **Tendencia y límite de detección.** La tendencia de κ se estima con un remuestreo (bootstrap) por meses naturales, porque los errores de ventanas próximas están correlacionados. Eso fija la menor tasa de degradación que los datos podrían detectar.

La clave es que el descenso de la órbita y la variación anual de la distancia al Sol imitan una degradación. En 1KUNS-PF producen juntos una tendencia aparente del 4,9 %/año. Al corregir ambos efectos, la tendencia queda en 0,2 %/año (IC95 de −1,5 a 2,3), compatible con que no haya degradación. La tasa mínima detectable es de unos 2,8 %/año con una potencia del 80 %.

## El simulador

`docs/` contiene una versión del modelo que funciona por completo en el navegador: no se envía ningún dato a ningún servidor. Repite los pasos 1–5 con la telemetría de cualquier satélite:

- **Cargar demostración (1KUNS-PF)** analiza la telemetría de 1KUNS-PF con una muestra por minuto, preparada a partir de los datos públicos.
- **Usar mis datos (CSV)** analiza tu propio fichero. Necesita una fila por muestra con una columna de tiempo en segundos Unix, seis columnas de sensores solares, cinco temperaturas de cara en °C y una temperatura interior. La página te deja asignar los nombres de tus columnas, y su apartado *Formato de los datos* describe cada columna y ofrece un fichero de ejemplo corto (`docs/ejemplo_formato.csv`).

Los resultados muestran la tendencia de κ con tres modelos de entorno: *fijo* (sin órbita), *altitud* (factor de vista y distancia al Sol) y *completo* (además, albedo según la fase orbital y β). También dan la degradación mínima detectable y un CSV con el ajuste de cada ventana. Incluye un modelo 3D de 1KUNS-PF.

La versión del navegador coincide con el código de Python: con el fichero de demostración, el cociente difiere en una mediana del 0,001 % entre ambas.

### Ejecutarlo en tu ordenador

El simulador es un sitio estático y no hay que compilar nada. Sirve la carpeta con cualquier servidor web; no abras `index.html` directamente, porque los módulos ES y los web workers necesitan `http://`:

```
cd docs
python -m http.server 8000
```

Abre http://localhost:8000.

### Publicarlo

GitHub Pages publica la carpeta `docs/` de la rama `main`, así que la versión en línea se actualiza con cada push. En una copia (fork), actívalo en *Settings → Pages → Deploy from a branch → main, /docs*. También sirve cualquier otro alojamiento estático.

## Reproducir el artículo

`code/` contiene los scripts de Python de todas las cifras, tablas y figuras del artículo:

| Scripts | Qué hacen |
|---|---|
| `A1_preprocesado.py`, `A2_mapa_caras.py` | Limpian la telemetría, la dividen en tramos continuos y asignan los canales a las caras |
| `modelo_termico.py`, `ajuste_rk4.py`, `entorno.py` | Red térmica, ajuste por mínimos cuadrados y entorno orbital a partir de los eclipses |
| `E1`–`E6` | Los cuatro experimentos del artículo (identificabilidad; iluminación medida y simulación fuera de muestra; pruebas con datos sintéticos; tendencia de la degradación) y sus figuras |
| `R1`–`R7` | Análisis adicionales: estadística de la tendencia, convergencia del integrador, identificabilidad con datos reales, prueba sintética exigente y potencia estadística |
| `fig_red.py` | Esquema de la red térmica |
| `demo_web.py`, `demo_referencia.py` | Generan el fichero de demostración del simulador y la referencia de Python con la que se comprueba |

Requisitos: Python ≥ 3.11 y los paquetes de `requirements.txt`. Descarga `wod.csv.zip` del registro de Zenodo [doi:10.5281/zenodo.4394104](https://doi.org/10.5281/zenodo.4394104) en `_data_audit/zenodo_1kunspf_4394104/` y ejecuta primero `python code/A1_preprocesado.py`. La cabecera de cada script indica sus entradas, salidas y uso. Los resultados intermedios se guardan en `_work/`.

## Datos y licencia

Telemetría: 1KUNS-PF, A. Rodionov, Zenodo, CC BY 4.0. El fichero de demostración de `docs/` se deriva de ella. Código: licencia MIT (ver `LICENSE`).
