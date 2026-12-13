"""Pruebas locales con señales conocidas, sin acceso a IBM."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd

import analisis
import ejecucion
import estadistica as est
import experimentos
import resultados


def simular():
    """Ejecuta seis sublotes con una semilla fija."""
    tareas = experimentos.tareas_bell(
        [(0, 1)], experimentos.CONTEXTOS, 6, [0], experimentos.COEFICIENTES_CHSH, None
    )
    return ejecucion.ejecutar(tareas, "ideal", None, 256, 23, "crudo")


class PruebasAnalisis(unittest.TestCase):
    def test_muestreo(self):
        filas, _, _ = simular()
        self.assertEqual(filas, simular()[0])
        self.assertEqual(
            len({tuple(sorted(f["conteos"].items())) for f in filas[::4]}), 6
        )
        self.assertAlmostEqual(
            resultados.resumir(filas)[0]["valor"], np.sqrt(8), delta=0.15
        )

    def test_visibilidad(self):
        x = np.arange(8) * np.pi / 4
        self.assertAlmostEqual(
            est.visibilidad(x, 0.1 + 0.8 * np.cos(x + 0.3))["visibilidad"], 0.8
        )

    def test_esperas(self):
        x = np.arange(13)
        tabla = pd.DataFrame(
            {
                "espera_us": x,
                "valor": 2.8 * np.exp(-x / 10),
                "error_estandar": 0.01,
                "T2_0_us": 20,
            }
        )
        ajuste = est.decaimiento(tabla)
        self.assertAlmostEqual(ajuste["tau_sobre_T2_0"], 0.5, places=5)
        self.assertAlmostEqual(ajuste["cruce_us"], 10 * np.log(1.4), delta=0.02)
        plano = est.decaimiento(tabla.assign(valor=2.8))
        self.assertNotIn("cruce_us", plano)
        self.assertNotIn("tau_us", plano)

    def test_hellinger(self):
        self.assertEqual(est.hellinger({"00": 2}, {"11": 3}), 1)
        self.assertEqual(est.hellinger({"00": 2}, {"00": 3}), 0)

    def test_sesiones(self):
        filas, meta, _ = simular()
        with (
            TemporaryDirectory() as carpeta,
            patch.object(resultados, "RAIZ", Path(carpeta)),
        ):
            for i, dia in enumerate([1, 1, 2, 3]):
                meta["fecha_utc"] = f"2026-12-0{dia}T1{i}:00:00+00:00"
                resultados.guardar(
                    "E5", str(i), filas, meta, None, resultados.resumir(filas)
                )
            tabla = analisis.deriva("ideal", None, "crudo", [(0, 1)], 256, 6)
            self.assertTrue(tabla.sesiones_planificadas.all())
            self.assertEqual(tabla.H_inicial.max(), 0)
            self.assertTrue(
                {"p_A0", "p_A1", "p_B0", "p_B1", "min_p", "p_bonferroni"} <= set(tabla)
            )
            self.assertTrue(
                analisis.deriva("ideal", None, "crudo", [(0, 1)], 128, 6).empty
            )
