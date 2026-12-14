from src.detector import Detector


def _detector(yolo_cada, cinturon_cada):
    d = Detector.__new__(Detector)
    d.yolo_cada, d.cinturon_cada = yolo_cada, cinturon_cada
    d._n_yolo = d._n_cinturon = 0
    d._ult_objetos = d._ult_cinturon = None
    d.cinturon = object()
    d.llamadas = 0
    return d


def test_yolo_reutiliza_cada_n():
    d = _detector(3, 1)

    def falso(frame):
        d.llamadas += 1
        return {"persona": [d.llamadas]}
    d._detectar = falso
    salidas = [d.detectar(None)["persona"][0] for _ in range(7)]
    assert salidas == [1, 1, 1, 2, 2, 2, 3]


def test_cinturon_reutiliza_cada_n():
    d = _detector(1, 2)
    valores = iter([True, False, True])
    d._clasificar_cinturon = lambda frame, personas: next(valores)
    p = [(0, 0, 1, 1, 0.9)]
    assert [d.sin_cinturon(None, p) for _ in range(5)] == [True, True, False, False, True]
    assert d.sin_cinturon(None, []) is None


def test_cada_1_es_comportamiento_anterior():
    d = _detector(1, 1)
    n = iter(range(10))
    d._detectar = lambda f: next(n)
    assert [d.detectar(None) for _ in range(4)] == [0, 1, 2, 3]
