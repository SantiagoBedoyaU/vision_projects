"""Inferencia de la CNN en proceso aparte: lógica de confirmación y protocolo.

No carga TensorFlow ni lanza procesos: el trabajador se simula con un hilo y colas
normales. El proceso real se prueba a mano con `uv run main.py --index`.

    uv run python -m unittest discover -s tests -v
"""

from __future__ import annotations

import queue
import threading
import unittest
from unittest.mock import patch

import numpy as np

from reto import inferencia
from reto.config import Config
from reto.inferencia import ClasificadorAsincrono, FiltroInferencia


class PruebasFiltro(unittest.TestCase):
    def setUp(self):
        self.filtro = FiltroInferencia(confirmaciones=2, confianza_minima=0.6, vigencia_s=8.0)

    def test_una_sola_inferencia_no_basta(self):
        self.filtro.registrar([("PARE", 0.99)], 0.0)
        self.assertIsNone(self.filtro.vigente(0.1))
        self.filtro.registrar([("PARE", 0.95)], 3.0)
        self.assertEqual(self.filtro.vigente(3.1), "PARE")

    def test_si_cambia_la_clase_hay_que_reconfirmar(self):
        for clase, t in (("PARE", 0), ("PARE", 3), ("SIGA", 6)):
            self.filtro.registrar([(clase, 0.9)], t)
        self.assertIsNone(self.filtro.vigente(6.1))
        self.filtro.registrar([("SIGA", 0.9)], 9)
        self.assertEqual(self.filtro.vigente(9.1), "SIGA")

    def test_confianza_baja_cuenta_como_sin_senal(self):
        self.filtro.registrar([("PARE", 0.9)], 0)
        self.filtro.registrar([("PARE", 0.3)], 3)
        self.assertIsNone(self.filtro.vigente(3.1))

    def test_con_varios_candidatos_gana_el_de_mayor_confianza(self):
        for t in (0, 3):
            self.filtro.registrar([("SIGA", 0.7), ("PARE", 0.95), ("ZONA_ESCOLAR", 0.2)], t)
        self.assertEqual(self.filtro.vigente(3.1), "PARE")

    def test_un_resultado_muy_viejo_ya_no_vale(self):
        for t in (0, 3):
            self.filtro.registrar([("PARE", 0.9)], t)
        self.assertEqual(self.filtro.vigente(10.0), "PARE")
        self.assertIsNone(self.filtro.vigente(11.5))

    def test_olvidar_borra_lo_visto(self):
        for t in (0, 3):
            self.filtro.registrar([("PARE", 0.9)], t)
        self.filtro.olvidar()
        self.assertIsNone(self.filtro.vigente(3.1))


class PruebasBucle(unittest.TestCase):
    def test_clasifica_cada_recorte_y_termina_con_none(self):
        entrada, salida = queue.Queue(), queue.Queue()
        entrada.put((7, ["a", "b"]))
        entrada.put(None)
        inferencia._bucle(entrada, salida, lambda recorte: (recorte.upper(), 0.9))
        tipo, identificador, resultados, ms = salida.get_nowait()
        self.assertEqual((tipo, identificador, resultados), ("resultado", 7, [("A", 0.9), ("B", 0.9)]))
        self.assertGreaterEqual(ms, 0)

    def test_un_error_no_mata_al_trabajador(self):
        entrada, salida = queue.Queue(), queue.Queue()

        def clasificar(recorte):
            if recorte == "malo":
                raise ValueError("recorte raro")
            return ("PARE", 0.9)

        for trabajo in ((1, ["malo"]), (2, ["bueno"]), None):
            entrada.put(trabajo)
        inferencia._bucle(entrada, salida, clasificar)
        self.assertEqual(salida.get_nowait()[0], "error")
        self.assertEqual(salida.get_nowait()[:3], ("resultado", 2, [("PARE", 0.9)]))


class ClasificadorDePrueba(ClasificadorAsincrono):
    """Mismo protocolo, con un hilo y colas normales en vez de un proceso."""

    def _lanzar(self):
        self._entrada = queue.Queue(maxsize=1)
        self._salida = queue.Queue()
        self.recibidos = []

        class Hilo(threading.Thread):
            def is_alive(hilo):  # noqa: N805
                return True

        self._proceso = Hilo()

    def cerrar(self):
        pass


class PruebasCliente(unittest.TestCase):
    def setUp(self):
        self.cliente = ClasificadorDePrueba(Config())

    def test_no_envia_hasta_que_el_modelo_esta_listo(self):
        self.assertFalse(self.cliente.enviar(["recorte"]))
        self.cliente._salida.put(("listo", 0, None, 1000.0))
        self.cliente.sondear(0)
        self.assertTrue(self.cliente.listo)
        self.assertTrue(self.cliente.enviar(["recorte"]))

    def test_un_trabajo_a_la_vez_y_el_resultado_alimenta_el_filtro(self):
        self.cliente.listo = True
        self.assertTrue(self.cliente.enviar(["a"]))
        self.assertTrue(self.cliente.ocupado)
        self.assertFalse(self.cliente.enviar(["b"]))        # no se acumulan frames viejos
        identificador, _ = self.cliente._entrada.get_nowait()
        self.cliente._salida.put(("resultado", identificador, [("PARE", 0.9)], 3400.0))
        self.cliente.sondear(1.0)
        self.assertFalse(self.cliente.ocupado)
        self.assertEqual(self.cliente.ultimo_ms, 3400.0)
        self.assertTrue(self.cliente.enviar(["c"]))

    def test_ignora_resultados_de_otro_trabajo(self):
        self.cliente.listo = True
        self.cliente.enviar(["a"])
        self.cliente._salida.put(("resultado", 999, [("PARE", 0.9)], 1.0))
        self.cliente.sondear(1.0)
        self.assertTrue(self.cliente.ocupado)

    def test_un_error_libera_al_trabajador(self):
        self.cliente.listo = True
        self.cliente.enviar(["a"])
        self.cliente._salida.put(("error", 1, "ValueError()", 0.0))
        with patch("builtins.print"):
            self.cliente.sondear(1.0)
        self.assertFalse(self.cliente.ocupado)
        self.assertEqual(self.cliente.error, "ValueError()")


class PruebasDetectar(unittest.TestCase):
    ROI = np.zeros((100, 100, 3), np.uint8)
    CANDIDATO = {"caja": (10, 10, 40, 40), "area": 1600.0, "centro": (30, 30), "contorno": "contorno"}

    def setUp(self):
        self.cliente = ClasificadorDePrueba(Config(inferencias_confirmacion=1))
        self.cliente.listo = True

    def detectar(self, candidatos, ahora):
        with patch.object(inferencia, "proponer_candidatos", return_value=(candidatos, "mascara")):
            return inferencia.detectar(self.ROI, Config(), self.cliente, ahora)

    def test_sin_candidato_no_hay_senal_y_se_olvida_lo_anterior(self):
        self.cliente.filtro.confirmaciones = 1
        self.cliente.filtro.registrar([("PARE", 0.9)], 0)
        resultado = self.detectar([], 1.0)
        self.assertIsNone(resultado.tipo)
        self.assertIsNone(self.cliente.filtro.vigente(1.0))

    def test_manda_el_recorte_y_no_espera_la_respuesta(self):
        resultado = self.detectar([self.CANDIDATO], 0.0)
        self.assertIsNone(resultado.tipo)                      # todavía no hay respuesta
        self.assertTrue(self.cliente.ocupado)
        _, recortes = self.cliente._entrada.get_nowait()
        self.assertEqual(len(recortes), 1)

    def test_con_la_respuesta_devuelve_la_clase_y_la_geometria_actual(self):
        self.detectar([self.CANDIDATO], 0.0)
        identificador, _ = self.cliente._entrada.get_nowait()
        self.cliente._salida.put(("resultado", identificador, [("ZONA_ESCOLAR", 0.97)], 3000.0))
        actual = dict(self.CANDIDATO, area=2500.0, centro=(50, 60))
        resultado = self.detectar([actual], 3.0)
        self.assertEqual((resultado.tipo, resultado.area, resultado.centro),
                         ("ZONA_ESCOLAR", 2500.0, (50, 60)))
        self.assertEqual(resultado.contorno, "contorno")


class PruebasConfigInferencia(unittest.TestCase):
    def test_rechaza_valores_invalidos(self):
        for campo, valor in (("inferencias_confirmacion", 0), ("hilos_inferencia", -1),
                             ("hilos_vision", -1), ("vigencia_inferencia_s", -1),
                             ("afinidad_inferencia", (-1,)), ("afinidad_vision", ("a",)),
                             ("inferencia_en_proceso", "si")):
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                Config(**{campo: valor})

    def test_las_listas_de_json_quedan_como_tuplas(self):
        config = Config(afinidad_inferencia=[2, 3], afinidad_vision=[0, 1])
        self.assertEqual((config.afinidad_inferencia, config.afinidad_vision), ((2, 3), (0, 1)))


if __name__ == "__main__":
    unittest.main()
