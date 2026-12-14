"""Convierte detecciones y medidas del rostro en condiciones True / False / None."""


def evaluar(objetos, cara, base, umbrales, sin_cinturon=None):
    hay_cara = cara is not None
    c = {
        "celular": bool(objetos["celular"]),
        "bebida": bool(objetos["bebida"]),
        "ausente": not hay_cara and not objetos["persona"],
        "sin_cinturon": sin_cinturon,
        "microsueno": None,
        "bostezo": None,
        "mirada": None,
        "cabeceo": None,
    }
    if hay_cara:
        giro = cara["giro"] - base["giro"]
        caida = (cara["cabeceo"] - base["cabeceo"]) * umbrales["signo_cabeceo"]
        c["mirada"] = abs(giro) > umbrales["giro_grados"]
        c["cabeceo"] = caida > umbrales["cabeceo_grados"]
        c["bostezo"] = cara["boca"] > umbrales["boca_abierta"]
        # Con la cara muy girada los ojos no son confiables: no determinado.
        if not c["mirada"]:
            c["microsueno"] = cara["parpadeo"] > umbrales["ojo_cerrado"]
    return c
