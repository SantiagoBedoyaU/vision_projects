"""Reglas temporales. No dependen de camara ni de modelos, por eso se prueban solas."""

EPS = 1e-6


class Regla:
    """Dispara una vez por episodio cuando la condicion se sostiene 'duracion' segundos.

    condicion: True (se cumple), False (no se cumple) o None (no determinado).
    """

    def __init__(self, duracion, tolerancia=0.5, rearme=1.0):
        self.duracion = duracion
        self.tolerancia = tolerancia
        self.rearme = rearme
        self.inicio = None
        self.ultimo_true = None
        self.disparada = False

    def actualizar(self, condicion, t):
        hueco = None if self.ultimo_true is None else t - self.ultimo_true

        if condicion is True:
            if self.disparada and hueco >= self.rearme - EPS:
                self.disparada, self.inicio = False, None
            elif not self.disparada and hueco is not None and hueco > self.tolerancia + EPS:
                self.inicio = None
            if self.inicio is None:
                self.inicio = t
            self.ultimo_true = t
            if not self.disparada and t - self.inicio >= self.duracion - EPS:
                self.disparada = True
                return True
            return False

        if hueco is not None:
            if self.disparada and hueco >= self.rearme - EPS:
                self.disparada, self.inicio = False, None
            elif not self.disparada and hueco > self.tolerancia + EPS:
                self.inicio = None
        return False


class MotorReglas:
    def __init__(self, config):
        self.reglas = {
            nombre: Regla(e["duracion"], config["tolerancia_s"], config["rearme_s"])
            for nombre, e in config["eventos"].items()
        }

    def actualizar(self, condiciones, t):
        """Devuelve la lista de eventos que se disparan en este instante."""
        return [n for n, r in self.reglas.items() if r.actualizar(condiciones.get(n), t)]


class MedidorRiesgo:
    """Puntaje de 0 a 100: sube con cada evento y baja cuando no pasa nada."""

    def __init__(self, bajada_por_s):
        self.bajada = bajada_por_s
        self.valor = 0.0
        self.t_anterior = None

    def actualizar(self, puntos, hay_condicion, t):
        dt = 0.0 if self.t_anterior is None else max(0.0, t - self.t_anterior)
        self.t_anterior = t
        if not hay_condicion:
            self.valor -= self.bajada * dt
        self.valor = min(100.0, max(0.0, self.valor + puntos))
        return self.valor
