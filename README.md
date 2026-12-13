# ¿Qué tan cuántica es la nube?

**Diagnóstico experimental de entrelazamiento, decoherencia y deriva en hardware de IBM Quantum**

Proyecto desarrollado para el _Paper del Mes_ — IEEE Computer Society PUCP Student Branch Chapter.

## Objetivo

El estudio utiliza las desigualdades de Bell (CHSH) y Mermin para evaluar cómo varían las correlaciones cuánticas con el par físico, el tiempo de espera, el número de qubits y la sesión de medición. La comparación incluye simulaciones ideales, simulaciones con ruido calibrado y ejecuciones en procesadores superconductores de IBM Quantum.

## Protocolo experimental

| Experimento                                          | Medición                                                               | Interpretación                                                                             |
| ---------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [E0 · Simulación](src/E0_simulacion.ipynb)           | CHSH y Mermin con y sin ruido                                          | La columna `diferencia_ideal` cuantifica la desviación respecto a la predicción teórica.   |
| [E1 · Mapa de pares](src/E1_mapa_pares.ipynb)        | Parámetro $S$ en cinco enlaces físicos                                 | Las correlaciones de Spearman con los errores de lectura y de compuerta son exploratorias. |
| [E2 · Barrido angular](src/E2_barrido_angular.ipynb) | Correlación en ocho ángulos de Bob con la base de Alicia fija          | La amplitud de la primera armónica estima la visibilidad.                                  |
| [E3 · Decoherencia](src/E3_decoherencia.ipynb)       | Evolución de $S(t)$ con esperas de 0 a 12 µs en pasos de 1 µs          | El tiempo de decaimiento estimado se compara con el $T_2$ de cada qubit.                   |
| [E4 · Mermin](src/E4_mermin.ipynb)                   | Estados GHZ de 3, 4 y 5 qubits                                         | La ventaja normalizada supera 1 cuando la magnitud medida excede la cota local.            |
| [E5 · Deriva](src/E5_deriva.ipynb)                   | Repetición de los cinco pares de E1 y pruebas de consistencia marginal | Cada par se compara con su primera sesión.                                                 |

En E3, el modelo exponencial es una hipótesis del piloto. El cruce del límite clásico se interpola entre dos mediciones contiguas y se interpreta junto con su incertidumbre. Si la ventana resulta insuficiente, la ampliación de `esperas_us` incluye la malla inicial y se registra con otro identificador.

En E5, el protocolo interdiario contempla entre cuatro y seis sesiones en al menos tres días distintos, según la hora de Lima. Cada sesión cruda comprende 122 880 disparos. Las mediciones de un solo día permiten analizar la variación intradía y quedan registradas como una serie interdiaria parcial. La marca de inicio local puede preceder a la ejecución en el procesador, por lo que la interpretación temporal depende también de las fechas reales de los trabajos en IBM.

## Entorno de ejecución

Los notebooks de `src/` contienen la justificación de los parámetros y las celdas de ejecución en orden. Los módulos de Python se importan desde los notebooks.

La preparación del entorno desde la raíz del repositorio utiliza Python 3.11 o posterior y las dependencias de [requirements.txt](requirements.txt).

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab
```

Las credenciales de cada cuenta se mantienen en un archivo local `.env`, excluido de Git. La plantilla [.env.example](.env.example) contiene los campos `IBM_QUANTUM_TOKEN` e `IBM_QUANTUM_INSTANCE`. La instancia es opcional.

| Modo         | Fuente de datos y destino de ejecución                                  |
| ------------ | ----------------------------------------------------------------------- |
| `ideal`      | Simulación local sin ruido ni credenciales.                             |
| `ruido_demo` | Simulación local con una calibración de ejemplo.                        |
| `ruido_ibm`  | Simulación local con la calibración del procesador seleccionado en IBM. |
| `hardware`   | Ejecución de E1–E5 en el procesador físico con autorización explícita.  |

## Selección del procesador y los qubits

El [notebook de selección](src/00_seleccion_backend.ipynb) consulta los procesadores disponibles por cuenta sin enviar circuitos. La variable `procesador` identifica un dispositivo accesible desde las cuentas participantes. La opción `solo_demostracion = True` permite examinar el procedimiento sin conexión y sin guardar una selección experimental.

Los criterios del piloto se inspiran en [2], [5], [6] y [16]. La numeración corresponde al Entregable 1. El protocolo adopta las siguientes reglas de selección.

- **E1 y E5.** Los enlaces elegibles se ordenan por error de compuerta de dos qubits y se distribuyen en cinco grupos de tamaño similar. De cada grupo se selecciona el enlace con menor error medio de lectura.
- **E2 y E3.** El par del grupo con menor error de compuerta se fija antes de observar los resultados de CHSH.
- **E4.** Para cada tamaño GHZ se selecciona la cadena simple con menor suma de errores de compuerta. La suma de errores de lectura resuelve los empates.
- **E0 con ruido de IBM.** La simulación utiliza el par de los barridos y las tres cadenas GHZ.

Con `guardar_seleccion = True`, la última celda registra la selección inicial en `configuracion/`. La carpeta compartida contiene el mapeo (`seleccion.json`), las calibraciones de los enlaces (`enlaces.csv`) y la representación de la conectividad (`topologia.png`).

Los modos `hardware` y `ruido_ibm` leen el mismo JSON al ejecutar la celda de conexión. El mapeo se mantiene entre sesiones ante variaciones de calibración. Si algún enlace deja de estar disponible, la validación detiene la ejecución. Un cambio de mapeo da lugar a una serie distinta.

## Registro y comparación de corridas

Cada corrida se identifica mediante una etiqueta anónima de cuenta (`cuenta`), una ventana temporal (`sesion`) y una condición experimental (`condicion`). En simulación, una misma semilla reproduce la secuencia de muestreo. Las sesiones simuladas independientes utilizan semillas e identificadores distintos.

La preparación muestra el tamaño del lote con el envío deshabilitado por defecto (`autorizar_hardware = False`). El valor `True` habilita la celda de envío tras la configuración y preparación del lote. Cada ejecución de esa celda genera un nuevo trabajo con su propio identificador.

| Ruta                | Contenido                                                               |
| ------------------- | ----------------------------------------------------------------------- |
| `data/raw/`         | Conteos por circuito y sublote o valores esperados corregidos con TREX. |
| `data/calibration/` | Propiedades del procesador disponibles en cada corrida.                 |
| `data/processed/`   | Tablas de resultados e indicadores estadísticos.                        |
| `figures/`          | Gráficas por experimento y condición.                                   |

Las rutas y los metadatos distinguen las simulaciones de las mediciones en hardware. El identificador del trabajo vincula los archivos de cada corrida. Las pruebas locales de funcionamiento quedan fuera de los resultados experimentales.

El [análisis comparativo](src/analisis_comparativo.ipynb) procesa los archivos locales sin conexión a IBM. Las comparaciones mantienen la misma sesión, malla, procesador, qubits y muestreo. Se conserva el último intento por configuración. Las diferencias frente al simulador con ruido de IBM requieren que coincidan las marcas de calibración.

La condición cruda proporciona la referencia para el desacoplamiento dinámico (DD) y la mitigación de lectura (TREX). El consumo total de TREX puede diferir del presupuesto de disparos solicitado. Las pruebas marginales y la distancia de Hellinger requieren conteos. Los intervalos del 95 % son puntuales y aproximados. Las comparaciones entre sesiones suponen independencia.

Las tablas consolidadas se guardan en `data/processed/comparaciones/` y las figuras en `figures/comparaciones/`.

## Módulos y pruebas locales

| Módulo                                   | Función                                                                         |
| ---------------------------------------- | ------------------------------------------------------------------------------- |
| [configuracion.py](src/configuracion.py) | Selección, registro y validación del mapeo físico.                              |
| [experimentos.py](src/experimentos.py)   | Preparación de estados, ángulos, esperas y lotes de circuitos.                  |
| [ejecucion.py](src/ejecucion.py)         | Conexión con el procesador, transpilación y ejecución.                          |
| [resultados.py](src/resultados.py)       | Cálculo de correlaciones y almacenamiento de evidencias.                        |
| [estadistica.py](src/estadistica.py)     | Estimación de incertidumbre, visibilidad, decaimiento y distancia de Hellinger. |
| [analisis.py](src/analisis.py)           | Consolidación de mediciones y comparación de condiciones.                       |

Las pruebas locales se ejecutan desde la raíz del repositorio con el entorno virtual activo.

```bash
PYTHONPATH=src python -m unittest discover -s tests
```
