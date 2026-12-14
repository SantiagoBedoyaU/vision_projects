from scripts.evaluar import comparar


def test_aciertos_y_falsas_alarmas():
    anotados = [{"video": "a", "evento": "celular", "inicio": "10", "fin": "15"}]
    detectados = [{"video": "a", "evento": "celular", "segundo": "11.2"},
                  {"video": "a", "evento": "celular", "segundo": "40"}]
    res, falsas = comparar(anotados, detectados, {"celular": 1.0})
    assert res["celular"]["aciertos"] == 1 and falsas == 1
