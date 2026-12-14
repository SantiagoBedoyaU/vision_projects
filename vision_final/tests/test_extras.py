import numpy as np

from src import pantalla
from src.registro import Registro


def test_registro_carpeta_unica(tmp_path):
    a = Registro(str(tmp_path))
    b = Registro(str(tmp_path))
    assert a.dir != b.dir
    assert a.dir.exists() and b.dir.exists()
    assert "FPS medio" in b.resumen(10, fps_medio=12.34)
    assert "FPS medio" not in a.resumen(10)


def test_pantalla_dibujar_sin_error():
    img = np.zeros((480, 640, 3), np.uint8)
    objetos = {"persona": [(10, 10, 100, 200, 0.9)], "celular": [(50, 50, 80, 90, 0.7)]}
    cara = {"puntos": [(i, i) for i in range(0, 40, 2)], "parpadeo": 0.3, "boca": 0.1,
            "giro": 5.0, "cabeceo": -3.0}
    pantalla.dibujar(img, objetos, cara, 80, "Atención", 25.0)
    pantalla.dibujar(img, {}, None, 10, None, 30.0)
