"""Verificación sin conexión de la selección compartida."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import configuracion as cfg
import ejecucion


class PruebasConfiguracion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = ejecucion.obtener_backend("ruido_demo", "")
        cls.tabla = cfg.inventario(cls.backend)

    def test_seleccion(self):
        seleccion = cfg.recomendar(self.tabla)
        self.assertEqual(
            seleccion, cfg.recomendar(self.tabla.sample(frac=1, random_state=12))
        )
        self.assertEqual(seleccion.par, seleccion.pares[0])
        datos = cfg.evidencia(self.tabla, seleccion)
        self.assertEqual(datos.uso.str.contains("E1/E5").sum(), 5)
        for n in (3, 4, 5):
            self.assertEqual(datos.uso.str.contains(f"GHZ{n}").sum(), n - 1)
        with self.assertRaises(ValueError):
            cfg.guardar(self.tabla, seleccion)

    def test_errores(self):
        with self.assertRaises(ValueError):
            cfg.recomendar(self.tabla.head(4))
        seleccion = cfg.recomendar(self.tabla)
        with self.assertRaises(ValueError):
            cfg.validar(seleccion, "otro", set())
        with self.assertRaises(ValueError):
            cfg.validar(seleccion, seleccion.procesador, set())
        seleccion.pares[-1] = seleccion.par[::-1]
        with self.assertRaisesRegex(ValueError, "distintos"):
            cfg.evidencia(self.tabla, seleccion)

    def test_compartir(self):
        tabla = self.tabla.copy()
        tabla.attrs["procesador"] = "procesador_de_prueba"
        seleccion = cfg.recomendar(tabla)
        with TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            with (
                patch.object(cfg, "CARPETA", carpeta),
                patch.object(cfg, "ARCHIVO", carpeta / "seleccion.json"),
            ):
                with self.assertRaises(FileNotFoundError):
                    cfg.leer()
                cfg.guardar(tabla, seleccion)
                self.assertEqual(cfg.leer(), seleccion)
                self.assertEqual(
                    {p.name for p in carpeta.iterdir()},
                    {"seleccion.json", "enlaces.csv", "topologia.png"},
                )
                with self.assertRaises(FileExistsError):
                    cfg.guardar(tabla, seleccion)
                with (
                    patch.object(
                        ejecucion, "obtener_backend", return_value=self.backend
                    ),
                    patch.object(self.backend, "name", seleccion.procesador),
                ):
                    for modo in ("hardware", "ruido_ibm"):
                        self.assertEqual(cfg.preparar(modo)[1], seleccion)
