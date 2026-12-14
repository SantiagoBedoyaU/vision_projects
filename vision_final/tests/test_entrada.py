import src.entrada as entrada


class _CapFalso:
    def __init__(self):
        self.ajustes = {}

    def isOpened(self):
        return True

    def get(self, _prop):
        return 30.0

    def set(self, prop, valor):
        self.ajustes[prop] = valor

    def release(self):
        pass


def test_es_url():
    assert entrada.es_url("rtsp://192.168.1.5:554/video")
    assert entrada.es_url("HTTP://192.168.1.5:4747/video")
    assert not entrada.es_url("videos/prueba.mp4")
    assert not entrada.es_url(0)


def test_url_ip_es_fuente_en_vivo(monkeypatch):
    llamadas = []

    def cap_falso(fuente=None, *args):
        llamadas.append((fuente, args))
        return _CapFalso()

    monkeypatch.setattr(entrada.cv2, "VideoCapture", cap_falso)
    e = entrada.Entrada("http://192.168.1.5:4747/video")
    assert e.en_vivo
    assert llamadas[0][0] == "http://192.168.1.5:4747/video"
    assert llamadas[0][1][0] == entrada.cv2.CAP_FFMPEG
    assert e.cap.ajustes[entrada.cv2.CAP_PROP_BUFFERSIZE] == 1


def test_archivo_no_es_vivo_y_camara_local_si(monkeypatch):
    monkeypatch.setattr(entrada.cv2, "VideoCapture", lambda *a, **k: _CapFalso())
    assert not entrada.Entrada("videos/prueba.mp4").en_vivo
    assert entrada.Entrada(0).en_vivo
