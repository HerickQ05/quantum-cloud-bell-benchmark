# ¿Qué tan cuántica es la nube?
**Diagnóstico experimental de entrelazamiento, decoherencia y deriva en hardware de IBM Quantum**

Proyecto desarrollado para el *Paper del Mes* — IEEE Computer Society PUCP Student Branch Chapter.

## Objetivo
Utilizar las desigualdades de Bell (CHSH) y Mermin como sondas de caracterización (*benchmarking*) para cuantificar la calidad del entrelazamiento, el tiempo efectivo de coherencia cuántica, la escalabilidad multipartita y la deriva temporal en procesadores superconductores de IBM Quantum.

## Protocolo Experimental
- **E0:** Validación en simulador ideal y con modelo de ruido (`qiskit-aer`).
- **E1:** Mapeo espacial del parámetro $S$ en pares de qubits adyacentes.
- **E2:** Barrido angular $\theta \in [0, 2\pi]$ para estimar la visibilidad $V$.
- **E3:** Decaimiento temporal $S(t)$ frente a tiempos de espera (*delay*) y comparación con $T_2$.
- **E4:** Violación de desigualdades de Mermin en estados GHZ de $N$ qubits.
- **E5:** Pruebas de reproducibilidad interdiaria (*drift*) y verificación de no-señalización.

## Correr los experimentos

Desde la raíz del repositorio, con Python 3.11 o posterior:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab
```

Si ya tienes `.venv`, puedes omitir su creación. Abre los notebooks en `src/`.
En cada uno, lee la justificación del protocolo y ejecuta las celdas en orden.

1. **E0 · Simulador.** Ejecuta E0 con `modo = "ideal"` para verificar primero CHSH y Mermin. Para una segunda validación local, puedes usar `ruido_ibm` con la calibración de un backend de IBM, o `ruido_demo` con una calibración de ejemplo.
2. **E1–E5 · IBM Quantum.** Los notebooks ya tienen `modo = "hardware"`. Completa `.env` con `IBM_QUANTUM_TOKEN` y, si corresponde, `IBM_QUANTUM_INSTANCE` (CRN). Si Qiskit ya tiene una cuenta guardada, puedes usarla con el token de `.env` vacío.
3. **Backend y qubits.** Ejecuta la celda **Backend**. Si dejaste `procesador` vacío, te mostrará los nombres operativos. Escribe el nombre elegido en la configuración y vuelve a ejecutar **Backend**. Fija los enlaces físicos para E1, un par de E1 para E2 y E3, los cinco enlaces de E1 para E5, y una cadena para cada tamaño en E4.
4. **Envío.** La sección **Preparación** muestra cuántos circuitos y disparos tiene el lote. Cuando esté listo, pon `autorizar_hardware = True`, vuelve a ejecutar las celdas en orden y guarda los resultados de la corrida. Si solo hay tiempo para la primera sesión de E5, regístrala como una primera medición. La evaluación de deriva requiere las ventanas separadas del protocolo.

Un `.env` nuevo se puede crear a partir de `.env.example`. El archivo con los valores se queda en tu computadora y está ignorado por Git.

### Código compartido

- `src/experimentos.py` prepara estados, ángulos, esperas y lotes de circuitos.
- `src/ejecucion.py` verifica el backend, transpila y ejecuta el lote.
- `src/resultados.py` calcula métricas y guarda los archivos de cada experimento.

Los notebooks guardan registros por experimento y modo en `data/raw/`, `data/calibration/` y `data/processed/`. Las figuras quedan en `figures/`. El identificador del trabajo vincula los archivos de cada corrida. El registro de calibración conserva las propiedades expuestas por el backend. Para comparar TREX con la línea base o calcular marginales, conserva también el lote crudo. Los valores esperados corregidos se guardan como tales en la condición TREX.

Los datos de simulación y hardware se distinguen en rutas y metadatos. Las carpetas se crean al ejecutar. Las pruebas cortas no constituyen evidencia de las corridas finales del paper.


## Análisis del artículo

Ejecuta únicamente los notebooks. Los módulos `estadistica.py` y `analisis.py` calculan los indicadores y reúnen las evidencias. Las referencias entre corchetes siguen el orden del Entregable 1.

1. En E0 revisa `diferencia_ideal`. La semilla reproduce una corrida completa. Para sesiones simuladas independientes cambia la semilla y el identificador.
2. En E1 selecciona cinco enlaces distintos. Las correlaciones de rangos con los errores son exploratorias. En E2 la visibilidad es la amplitud de la primera armónica.
3. En E3 conserva la primera malla de 0 a 12 µs. Si hace falta, amplía `esperas_us` con la malla completa y guarda el nuevo piloto con otro ID. Revisa las barras de incertidumbre, el ajuste y los dos T₂. El cruce interpolado es descriptivo. El modelo exponencial es una hipótesis del equipo.
4. En E4 compara la ventaja normalizada con 1. En E5 conserva los cinco pares y sus orientaciones durante 4–6 sesiones en al menos tres días de Lima. Son 122 880 disparos por sesión cruda. Cambia `sesion` en cada ventana. El tiempo registrado corresponde al inicio de la corrida local, que puede preceder a la ejecución en la QPU. Comprueba las fechas reales de los trabajos antes de afirmar deriva interdiaria.
5. Para comparar condiciones, conserva la misma sesión, malla, procesador, qubits y muestreo en cada ventana. Ejecuta el notebook correspondiente en `ruido_ibm` y en hardware con las condiciones previstas. El presupuesto solicitado en TREX puede diferir del consumo total. Las pruebas marginales y Hellinger requieren conteos.
6. Abre `src/analisis_comparativo.ipynb`, indica procesador y sesión y ejecútalo sin conexión. Genera tablas en `data/processed/comparaciones/` y gráficas en `figures/comparaciones/`. Se usa el último intento por selección. Revisa las marcas de calibración y los job IDs. Los intervalos del 95 % son puntuales y aproximados. Las comparaciones entre sesiones toman la primera como referencia y suponen independencia.

Para las pruebas locales, desde la raíz del repositorio con el entorno activado, ejecuta `PYTHONPATH=src python -m unittest discover -s tests`.
