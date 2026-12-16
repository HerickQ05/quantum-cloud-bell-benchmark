# ¿Qué tan cuántica es la nube?

**Diagnóstico experimental de entrelazamiento, decoherencia y deriva en hardware de IBM Quantum**

Proyecto desarrollado para el *Paper del Mes* — IEEE Computer Society PUCP Student Branch Chapter (Track QTC — Equipo 7).

**Autores:**
* **Herick Eduardo Quispe Quispe** — Facultad de Ciencias, Universidad Nacional de Ingeniería (UNI) · [ORCID: 0009-0009-4131-0754](https://orcid.org/0009-0009-4131-0754)
* **Sandra Gabriela Aliaga Chaiña** — Facultad de Ingeniería y Producción de Servicios, Universidad Nacional de San Agustín de Arequipa (UNSA) · [ORCID: 0009-0004-9424-0597](https://orcid.org/0009-0004-9424-0597)
* **Bryce Ruben Mateo Huaqui** — Facultad de Ciencias e Ingeniería, Pontificia Universidad Católica del Perú (PUCP) · [ORCID: 0009-0009-8982-0681](https://orcid.org/0009-0009-8982-0681)

---

## Objetivo

Este repositorio contiene el código reproducible, las configuraciones topológicas y los conjuntos de datos experimentales utilizados para cuantificar la violación de las desigualdades de **Clauser–Horne–Shimony–Holt (CHSH)** y de **Mermin** en procesadores superconductores de **IBM Quantum** (`ibm_fez`, 156 qubits). El estudio contrasta simulaciones ideales y con ruido calibrado frente a ejecuciones en hardware real para evaluar el efecto del enlace físico, las técnicas de mitigación de errores (**DD** y **TREX**), la decoherencia durante tiempos de espera controlados, la escalabilidad multipartita (estados GHZ) y la estabilidad temporal intradía.

---

## Campañas experimentales y resultados principales

Las mediciones en el procesador superconductor **`ibm_fez`** (compuerta entrelazante nativa `CZ`) se ejecutaron en dos campañas consolidadas en este repositorio:

* **Serie 1 (12 de diciembre de 2026):** Ejecución completa del protocolo **E0–E5**, incluyendo cuatro sesiones consecutivas de **E5** a lo largo de un intervalo intradía de **25 min y 43 s**.
* **Serie 2 (14 de diciembre de 2026):** Repetición de **E1** (120 circuitos por condición) y **E3** (312 circuitos por condición) bajo una **única marca de calibración** (*calibration timestamp*) en secuencia estricta (`crudo` $\rightarrow$ `TREX` $\rightarrow$ `DD`).

### Resumen cuantitativo (Serie 2 y campañas principales en `ibm_fez`)

| Experimento | Hallazgo principal en hardware (`ibm_fez`) | Soporte estadístico y referencia |
| :--- | :--- | :--- |
| **E0 · Simulación** | $S_{\text{ideal}} = 2.847 \pm 0.018$; $S_{\text{ruido}} = 2.758 \pm 0.018$ en el par `(22, 23)` y media de $2.741$ en los cinco pares. | Cota local $\Vert{}S\Vert{} \le 2$; límite de Tsirelson $2\sqrt{2} \approx 2.828$. |
| **E1 · Mapa de pares** | Los 5 pares superaron la cota clásica sin mitigación ($S \in [2.639, 2.755]$, media $2.715$). **TREX** elevó la media en $+0.087$ (hasta $2.802$), con efecto desigual entre enlaces. | Correlación de Spearman exploratoria $\rho = -0.90$ frente al error de compuerta `CZ` ($p = 0.083$ bilateral, 120 permutaciones). |
| **E2 · Barrido angular** | En el par `(22, 23)`, la correlación siguió el perfil cosenoidal esperado ($0.954$ a $0^\circ$ y $-0.955$ a $180^\circ$). | Visibilidad $V = 0.954$, desplazamiento vertical $0.002$, $\text{RMSE}_{\text{ideal}} = 0.0374$ ($\text{RMSE}_{\text{ajuste}} = 0.0092$). |
| **E3 · Decoherencia** | En `(22, 23)`, $S(t)$ descendió de $2.709 \pm 0.019$ a $1.729 \pm 0.023$ entre $0$ y $12\ \mu\text{s}$. El cruce de $\Vert{}S\Vert{} = 2$ ocurrió en **$8.89\ \mu\text{s}$** (crudo), **$9.51\ \mu\text{s}$** (DD) y **$7.25\ \mu\text{s}$** (TREX). | IC 95 % por Monte Carlo ($100\,000$ trayectorias): $8.63\text{–}9.28\ \mu\text{s}$ en crudo. Constante $\tau = 26.92\ \mu\text{s}$ frente a $T_2 = 129.27$ y $154.07\ \mu\text{s}$. |
| **E4 · Mermin (GHZ)** | Violación $> 3\sigma$ en los tres tamaños: $3.598 \pm 0.011$ ($N=3$), $9.581 \pm 0.041$ ($N=4$) y $13.276 \pm 0.028$ ($N=5$). | En $N=5$, alcanza **$3.32\times$** la cota local ($C_5 = 4$) y conserva el **$83.0\ \%$** del máximo cuántico ideal ($16$). |
| **E5 · Deriva intradía** | En 4 sesiones consecutivas ($25\text{ min }43\text{ s}$), la dispersión de $S$ ($\text{DE} \in [0.0144, 0.0240]$) fue comparable al error de muestreo ($\sim 0.019$). | Los 15 IC 95 % de cambio incluyeron cero; distancia de Hellinger $\le 0.0134$; sin violación marginal tras Bonferroni ($p_{\min} = 0.138$). |

### Detalle por enlace en E1 (Serie 2 — calibración única)

| Par físico | Error CZ (%) | Error medio lectura (%) | $S$ Crudo | $S$ DD | $S$ TREX |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `(137, 147)` | $0.284$ | $0.421$ | $2.639$ | $2.677$ | $2.788$ |
| `(142, 143)` | $0.203$ | $0.629$ | $2.738$ | $2.742$ | $2.841$ |
| `(143, 144)` | $0.251$ | $0.439$ | $2.735$ | $2.732$ | $2.817$ |
| `(22, 23)` | $0.167$ | $1.172$ | $2.755$ | $2.713$ | $2.747$ |
| `(5, 6)` | $0.606$ | $0.604$ | $2.707$ | $2.726$ | $2.816$ |
| **Media** | — | — | **$2.715$** | **$2.718$** | **$2.802$** |

---

## Protocolo experimental (E0–E5)

Para los ensayos bipartitos (**E0, E1, E2, E3 y E5**) se prepara el estado de Bell $\vert{}\Phi^+\rangle = (\vert{}00\rangle + \vert{}11\rangle)/\sqrt{2}$ en el plano $X\text{--}Z$, obteniendo la correlación teórica $E(\theta_A, \theta_B) = \cos(\theta_A - \theta_B)$. El esquema base emplea **$1\,024\text{ disparos} \times 6\text{ sublotes} \times 4\text{ contextos}$** ($24\,576$ disparos por par o punto de espera; $122\,880$ disparos por condición en E1/E5 y $319\,488$ en E3).

| Experimento | Medición | Configuración e interpretación |
| :--- | :--- | :--- |
| [E0 · Simulación](src/E0_simulacion.ipynb) | CHSH y Mermin sin ruido (ideal) y con ruido calibrado de `ibm_fez`. | Establece la línea base teórica; `diferencia_ideal` cuantifica la desviación respecto al espacio de Hilbert sin ruido. |
| [E1 · Mapa de pares](src/E1_mapa_pares.ipynb) | Parámetro $S$ de CHSH en cinco enlaces físicos bajo `crudo`, `DD` y `TREX`. | Evalúa la ventaja sobre la cota local $2$ y la correlación de Spearman exploratoria con errores `CZ` y de lectura (prueba exacta de 120 permutaciones). |
| [E2 · Barrido angular](src/E2_barrido_angular.ipynb) | Correlación $E(\theta_A, \theta_B)$ en ocho ángulos de Bob con la base de Alicia fija (`crudo`). | La amplitud de la primera armónica estima la visibilidad interferométrica frente al coseno ideal. |
| [E3 · Decoherencia](src/E3_decoherencia.ipynb) | Evolución temporal $S(t)$ en `(22, 23)` con esperas de $0$ a $12\ \mu\text{s}$ en pasos de $1\ \mu\text{s}$ (`crudo`, `DD`, `TREX`). | Estima el cruce de $\Vert{}S\Vert{} = 2$ por interpolación lineal con IC 95 % por Monte Carlo ($100\,000$ trayectorias) y ajusta un decaimiento exponencial comparado con $T_2$. |
| [E4 · Mermin](src/E4_mermin.ipynb) | Estados GHZ de $N = 3, 4$ y $5$ qubits en cadenas lineales conexas (`crudo`). | Evalúa $\Vert{}M_N\Vert{}$ frente a las cotas locales ($2, 4, 4$) y máximos cuánticos ($4, 8\sqrt{2}, 16$). La ventaja normalizada $\Vert{}M_N\Vert{}/C_N$ supera $1$ al violar la cota local. |
| [E5 · Deriva](src/E5_deriva.ipynb) | Repetición de los cinco pares de E1 en cuatro sesiones intradía consecutivas (`crudo`). | Compara cada sesión contra la inicial mediante IC 95 % pareados, distancia de Hellinger y cuatro pruebas marginales de no señalización con ajuste de Bonferroni. |

* **Nota sobre E3:** Las duraciones nominales de espera (`esperas_us`) se redondean al ciclo de reloj fundamental (`dt`) de `ibm_fez`, archivando la duración física exacta de cada compuerta `Delay`. Perder la violación detectable ($\Vert{}S\Vert{} \le 2$) caracteriza las bases medidas, pero no demuestra la desaparición total del entrelazamiento.
* **Nota sobre E5:** La serie registrada abarca cuatro sesiones intradía en un intervalo continuo de $25\text{ min }43\text{ s}$ (12 de diciembre de 2026). La extensión a múltiples jornadas con los mismos enlaces queda planteada para estudiar deriva interdiaria.

---

## Selección del procesador y mapeo físico congelado

El [notebook de selección](src/00_seleccion_backend.ipynb) determina el mapeo físico de forma determinista antes de enviar circuitos a la QPU (la opción `solo_demostracion = True` permite inspeccionar el procedimiento sin conexión):

1. **E1 y E5 (5 enlaces bipartitos):** Los enlaces acoplados de `ibm_fez` se ordenan por error de compuerta nativa `CZ` y se dividen en cinco cuantiles homogéneos; en cada grupo se selecciona el enlace con menor error medio de lectura:
   * `(22, 23)`, `(142, 143)`, `(143, 144)`, `(137, 147)` y `(5, 6)`.
2. **E2 y E3 (par de referencia):** Se fija a priori el par del primer grupo con menor error de compuerta:
   * `(22, 23)`.
3. **E4 (cadenas GHZ):** Para cada dimensión $N$, se selecciona la cadena lineal simple que minimiza la suma de errores `CZ` (desempatando por suma de errores de lectura):
   * $N = 3$: `(2, 3, 4)`
   * $N = 4$: `(105, 117, 125, 124)`
   * $N = 5$: `(2, 3, 16, 23, 22)`
4. **E0 con ruido de IBM:** Utiliza el par de referencia `(22, 23)`, los cinco enlaces de E1 y las tres cadenas GHZ bajo la calibración oficial del procesador.

Con `guardar_seleccion = True`, el mapeo queda congelado en `configuracion/seleccion.json`, acompañado de `configuracion/enlaces.csv` y el diagrama de conectividad `configuracion/topologia.png` (Fig. 1 del preprint). Los modos `hardware` y `ruido_ibm` validan estrictamente este archivo antes de ejecutar y detienen la rutina si algún enlace deja de estar calibrado u operativo.

---

## Entorno de ejecución

El software fue desarrollado en **Python 3.11+** (ejecutado operativamente en Python 3.14) utilizando **Qiskit 1.x**, las primitivas de segunda generación de **Qiskit Runtime** (`SamplerV2` y `EstimatorV2`) y **`qiskit-aer`** (`AerSimulator`).

### Instalación local

Desde la raíz del repositorio:

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
jupyter lab
```

### Credenciales y modos de ejecución

Las credenciales de acceso a IBM Quantum (*Open Plan*) se mantienen aisladas en un archivo local `.env` (ignorado por Git) a partir de la plantilla [.env.example](.env.example):

```env
IBM_QUANTUM_TOKEN=tu_token_de_ibm_quantum
IBM_QUANTUM_INSTANCE=tu_crn_de_instancia_opcional
```

| Modo | Fuente de datos y destino de ejecución |
| :--- | :--- |
| `ideal` | Simulación local sin ruido ni credenciales (`semilla = 23`). |
| `ruido_demo` | Simulación local con una calibración de ejemplo. |
| `ruido_ibm` | Simulación local con el modelo de ruido calibrado de `ibm_fez`. |
| `hardware` | Ejecución en `ibm_fez` con autorización explícita (`autorizar_hardware = True`). |

---

## Registro, mitigación y estructura de datos

Cada corrida se identifica mediante cuenta anónima (`acct_1`, `acct_2`), sesión (`piloto_01`, `piloto_02`), condición (`crudo`, `DD`, `TREX`) e identificador único de trabajo (`job_id`). Por seguridad, `autorizar_hardware = False` permanece activo por defecto en todos los notebooks.

* **Condición `crudo` (`SamplerV2`):** Proporciona los histogramas íntegros de conteos binarios por circuito y sublote; sirve como referencia para las pruebas de consistencia marginal (no señalización) y la distancia de Hellinger.
* **Desacoplamiento dinámico `DD` (`SamplerV2`):** Inserta secuencias balanceadas de pulsos $\pi$ durante ventanas de inactividad para suprimir desfase de baja frecuencia, conservando conteos explícitos.
* **Mitigación de lectura `TREX` (`EstimatorV2`):** Rectifica analíticamente valores esperados mediante *Pauli twirling* previo a la lectura; devuelve directamente estimaciones de paridad e incertidumbres sin emitir conteos binarios individuales.

### Estructura del repositorio

```text
quantum-cloud-bell-benchmark/
├── configuracion/          # Mapeo físico congelado (seleccion.json, enlaces.csv, topologia.png)
├── data/
│   ├── raw/                # Registros por circuito: conteos binarios (crudo/DD) y valores TREX
│   ├── calibration/        # Snapshots de propiedades de ibm_fez (T1, T2, errores CZ y lectura)
│   └── processed/          # Tablas maestras por experimento y consolidados en comparaciones/
├── figures/                # Gráficas generadas por experimento y en comparaciones/
├── src/                    # Notebooks (00, E0–E5, analisis_comparativo) y módulos Python
├── tests/                  # Suite de 8 baterías de pruebas unitarias (unittest)
├── .env.example            # Plantilla de variables de entorno para IBM Quantum
└── requirements.txt        # Dependencias de Python y Qiskit
```

El [notebook de análisis comparativo](src/analisis_comparativo.ipynb) consolida los archivos locales sin conexión a IBM, verificando correspondencia exacta de sesión, procesador, mapeo físico, malla temporal y marca de calibración.

---

## Módulos y pruebas locales

| Módulo | Función |
| :--- | :--- |
| [configuracion.py](src/configuracion.py) | Selección determinista, registro y validación del mapeo físico en `seleccion.json`. |
| [experimentos.py](src/experimentos.py) | Síntesis de estados $\Vert{}\Phi^+\rangle$ y GHZ, rotaciones de contexto, retardos (`Delay`) y lotes. |
| [ejecucion.py](src/ejecucion.py) | Conexión con IBM Quantum, transpilación nativa (`CZ`) y despacho en los cuatro modos. |
| [resultados.py](src/resultados.py) | Cálculo de correlaciones de paridad y persistencia vinculada por `job_id`. |
| [estadistica.py](src/estadistica.py) | Errores estándar, IC 95 %, visibilidad armónica, ajuste exponencial, Monte Carlo, Spearman, Hellinger y pruebas marginales con Bonferroni. |
| [analisis.py](src/analisis.py) | Consolidación multi-sesión y generación de tablas y figuras comparativas. |

Las pruebas unitarias locales se ejecutan desde la raíz del repositorio:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

---

## Cómo citar este trabajo

Si utilizas este código o los conjuntos de datos experimentales (`ibm_fez`, commit `7d5045c`), puedes citarlos en formato IEEE:

```bibtex
@misc{quispe2026quantumcloud,
  author       = {Quispe Quispe, Herick Eduardo and Aliaga Chai{\~n}a, Sandra Gabriela and Mateo Huaqui, Bryce Ruben},
  title        = {Diagn{\'o}stico experimental de entrelazamiento, decoherencia y deriva en hardware de IBM Quantum (quantum-cloud-bell-benchmark)},
  year         = {2026},
  howpublished = {\url{[https://github.com/HerickQ05/quantum-cloud-bell-benchmark](https://github.com/HerickQ05/quantum-cloud-bell-benchmark)}},
  note         = {Dataset version 7d5045c, IEEE Computer Society PUCP Student Branch Chapter}
}
```

---

## Licencia y procedencia de datos

* **Código fuente y documentación:** Disponible con fines académicos y de investigación reproducible bajo licencia **MIT**.
* **Conjuntos de datos (`data/`):** Generados experimentalmente por el equipo mediante IBM Quantum Runtime en el procesador **`ibm_fez`** y simulaciones locales en Qiskit Aer, disponibles bajo licencia **CC BY 4.0**.
