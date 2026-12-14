from src.condiciones import evaluar
from src.reglas import MedidorRiesgo, Regla

UMBRALES = {"ojo_cerrado": 0.5, "boca_abierta": 0.6, "giro_grados": 25,
            "cabeceo_grados": 18, "signo_cabeceo": 1}
BASE = {"giro": 0.0, "cabeceo": 0.0}


def correr(regla, tramos, paso=0.1):
    """tramos: lista de (condicion, segundos). Devuelve los instantes de disparo."""
    k, disparos = 0, []
    for condicion, segundos in tramos:
        for _ in range(round(segundos / paso)):
            t = k * paso
            if regla.actualizar(condicion, t):
                disparos.append(round(t, 1))
            k += 1
    return disparos


def test_no_dispara_antes_de_tiempo():
    assert correr(Regla(2.0), [(True, 1.9)]) == []


def test_dispara_una_sola_vez():
    assert correr(Regla(2.0), [(True, 10)]) == [2.0]


def test_tolera_interrupcion_corta():
    assert correr(Regla(2.0), [(True, 1.0), (False, 0.3), (True, 1.0)]) == [2.0]


def test_interrupcion_larga_reinicia():
    assert correr(Regla(2.0), [(True, 1.5), (False, 1.0), (True, 1.5)]) == []


def test_no_determinado_no_cuenta():
    assert correr(Regla(2.0), [(None, 10)]) == []


def test_rearme():
    assert len(correr(Regla(1.0), [(True, 2), (False, 1.5), (True, 2)])) == 2


def test_sin_rearme_si_la_pausa_es_corta():
    assert len(correr(Regla(1.0), [(True, 2), (False, 0.7), (True, 2)])) == 1


def test_riesgo_sube_baja_y_se_limita():
    m = MedidorRiesgo(2.0)
    assert m.actualizar(150, True, 0.0) == 100
    assert m.actualizar(0, False, 10.0) == 80


def test_sin_rostro_es_no_determinado():
    objetos = {"persona": [(0, 0, 1, 1, 0.9)], "celular": [], "bebida": []}
    c = evaluar(objetos, None, BASE, UMBRALES)
    assert c["microsueno"] is None and c["ausente"] is False


def test_cara_girada_no_juzga_los_ojos():
    objetos = {"persona": [], "celular": [], "bebida": []}
    cara = {"parpadeo": 0.9, "boca": 0.0, "giro": 40.0, "cabeceo": 0.0}
    c = evaluar(objetos, cara, BASE, UMBRALES)
    assert c["mirada"] is True and c["microsueno"] is None
