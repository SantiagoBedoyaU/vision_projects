"""La CNN en un proceso aparte, para que no frene el seguimiento de la línea.

Una clasificación puede tardar segundos en CPU. Si corre en el mismo hilo que el
control, la visión se congela y el robot recibe decisiones viejas. Aquí el
trabajo se reparte en dos procesos:

  proceso principal   cámara, línea, control y actuador. Nunca espera a la CNN.
  proceso de inferencia  carga el modelo (TensorFlow) y clasifica recortes.

Hablan por dos colas. El principal manda los recortes de la señal candidata solo
cuando el trabajador está libre (un trabajo a la vez; no se acumulan frames
viejos) y recoge el resultado cuando llega. Mientras no llega, el robot sigue la
línea con la última información. Se usan procesos y no hilos porque TensorFlow
y OpenCV se pisarían los núcleos y el GIL retrasaría el control.

Una sola clasificación no basta para mandar una orden: `FiltroInferencia` exige
`config.inferencias_confirmacion` resultados seguidos de la misma clase, y deja de
valer en cuanto la señal sale del campo de visión o llega otro resultado distinto.

Hilos y núcleos (ver `tools/medir_hilos.py`): el trabajador limita los hilos de
TensorFlow a `config.hilos_inferencia` y, en Windows, puede fijarse a unos núcleos
(`afinidad_inferencia`); el principal limita OpenCV a `config.hilos_vision` y puede
fijarse a otros (`afinidad_vision`). Así la CNN no le quita CPU al control.
"""

from __future__ import annotations

import multiprocessing
import os
import queue
import sys
import time
from dataclasses import dataclass, field

from .config import Config
from .senales import proponer_candidatos
from .tipos import ResultadoSenal

ESPERA_CIERRE_S = 3.0


# --- Afinidad de núcleos ------------------------------------------------------

def fijar_afinidad(nucleos: tuple[int, ...]) -> bool:
    """Restringe este proceso a los procesadores lógicos indicados. Solo Windows.

    Devuelve False si no se pudo (otro sistema, núcleo inexistente): la afinidad es
    una optimización y su fallo no debe impedir correr.
    """
    if not nucleos or sys.platform != "win32":
        return False
    try:
        import ctypes

        mascara = 0
        for nucleo in nucleos:
            mascara |= 1 << nucleo
        kernel = ctypes.windll.kernel32
        return bool(kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(), ctypes.c_size_t(mascara)))
    except (OSError, ValueError, AttributeError):
        return False


# --- Lógica de confirmación (sin procesos, fácil de probar) -------------------

@dataclass
class FiltroInferencia:
    """Convierte resultados sueltos de la CNN en una señal estable.

    `registrar` recibe el mejor (clase, confianza) de cada inferencia terminada;
    `vigente` devuelve la clase solo si las últimas `confirmaciones` coinciden.
    """

    confirmaciones: int
    confianza_minima: float
    vigencia_s: float
    _historial: list = field(default_factory=list)   # [(clase | None, instante)]

    def registrar(self, resultados: list[tuple[str, float]], ahora: float) -> None:
        """`resultados`: (clase, confianza) de cada candidato clasificado en esa inferencia."""
        validos = [r for r in resultados if r[1] >= self.confianza_minima]
        clase = max(validos, key=lambda r: r[1])[0] if validos else None
        self._historial.append((clase, ahora))
        del self._historial[:-self.confirmaciones]

    def vigente(self, ahora: float) -> str | None:
        if len(self._historial) < self.confirmaciones:
            return None
        clase, instante = self._historial[-1]
        if clase is None or ahora - instante > self.vigencia_s:
            return None
        if all(c == clase for c, _ in self._historial):
            return clase
        return None

    def olvidar(self) -> None:
        """La señal salió de la imagen: lo visto antes ya no cuenta."""
        self._historial.clear()


# --- Proceso de inferencia -----------------------------------------------------

def _bucle(entrada, salida, clasificar) -> None:
    """Atiende trabajos hasta recibir None. `clasificar(recorte) -> (clase, confianza)`."""
    while True:
        trabajo = entrada.get()
        if trabajo is None:
            return
        identificador, recortes = trabajo
        inicio = time.perf_counter()
        try:
            resultados = [clasificar(recorte) for recorte in recortes]
        except Exception as error:  # noqa: BLE001 - un recorte raro no debe matar el trabajador
            salida.put(("error", identificador, repr(error), 0.0))
            continue
        salida.put(("resultado", identificador, resultados, (time.perf_counter() - inicio) * 1000))


def _trabajador(entrada, salida, config: Config) -> None:
    """Punto de entrada del proceso de inferencia (corre con `spawn`)."""
    # Los hilos de TensorFlow se fijan al importarlo: va antes que cualquier import de keras.
    if config.hilos_inferencia > 0:
        hilos = str(config.hilos_inferencia)
        os.environ["TF_NUM_INTRAOP_THREADS"] = hilos
        os.environ["TF_NUM_INTEROP_THREADS"] = "1"
        os.environ["OMP_NUM_THREADS"] = hilos
    fijar_afinidad(config.afinidad_inferencia)

    import numpy as np

    from . import clasificador

    inicio = time.perf_counter()
    clasificador.cargar_modelo(config)
    ancho, alto = config.tamano_entrada_senales
    clasificador.clasificar(np.zeros((alto, ancho, 3), np.uint8), config)   # calentamiento
    salida.put(("listo", 0, None, (time.perf_counter() - inicio) * 1000))

    _bucle(entrada, salida, lambda recorte: clasificador.clasificar(recorte, config))


class ClasificadorAsincrono:
    """Cliente del proceso de inferencia. Nunca bloquea al principal."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.filtro = FiltroInferencia(config.inferencias_confirmacion,
                                       config.confianza_minima_senal, config.vigencia_inferencia_s)
        self.listo = False
        self.ultimo_ms = 0.0
        self.error: str | None = None
        self._siguiente = 0
        self._pendiente: int | None = None
        self._lanzar()

    def _lanzar(self) -> None:
        contexto = multiprocessing.get_context("spawn")   # en Windows no hay fork
        self._entrada = contexto.Queue(maxsize=1)
        self._salida = contexto.Queue()
        self._proceso = contexto.Process(target=_trabajador, args=(self._entrada, self._salida, self.config),
                                         daemon=True, name="inferencia-cnn")
        self._proceso.start()

    @property
    def vivo(self) -> bool:
        return self._proceso.is_alive()

    @property
    def ocupado(self) -> bool:
        return self._pendiente is not None

    def sondear(self, ahora: float | None = None) -> None:
        """Recoge los resultados que ya llegaron, sin esperar."""
        ahora = time.monotonic() if ahora is None else ahora
        while True:
            try:
                tipo, identificador, carga, ms = self._salida.get_nowait()
            except queue.Empty:
                return
            if tipo == "listo":
                self.listo = True
                print(f"[inferencia] CNN lista en {ms / 1000:.1f} s")
            elif tipo == "resultado" and identificador == self._pendiente:
                self._pendiente = None
                self.ultimo_ms = ms
                self.filtro.registrar(carga, ahora)
            elif tipo == "error":
                self._pendiente = None
                self.error = carga
                print(f"[inferencia] error en el trabajador: {carga}")

    def enviar(self, recortes: list) -> bool:
        """Manda recortes a clasificar si el trabajador está libre. False si no se envió."""
        if not self.listo or self.ocupado or not recortes:
            return False
        self._siguiente += 1
        try:
            self._entrada.put_nowait((self._siguiente, recortes))
        except queue.Full:
            return False
        self._pendiente = self._siguiente
        return True

    def cerrar(self) -> None:
        try:
            self._entrada.put_nowait(None)
        except (queue.Full, ValueError, OSError):
            pass
        self._proceso.join(timeout=ESPERA_CIERRE_S)
        if self._proceso.is_alive():
            self._proceso.terminate()
        for cola in (self._entrada, self._salida):
            cola.close()
            cola.cancel_join_thread()


def detectar(roi, config: Config, asincrono: ClasificadorAsincrono,
             ahora: float | None = None) -> ResultadoSenal:
    """Equivale a `clasificador.detectar`, pero sin esperar a la CNN.

    La geometría (área, centro, contorno) es la de la señal que se ve *ahora*; la
    clase viene de la última inferencia confirmada. Sin candidato visible no hay señal.
    """
    from .clasificador import recorte_con_margen

    ahora = time.monotonic() if ahora is None else ahora
    asincrono.sondear(ahora)
    candidatos, mascara = proponer_candidatos(roi, config)

    if not candidatos:
        asincrono.filtro.olvidar()
        return ResultadoSenal(mascara=mascara)

    if not asincrono.ocupado:
        recortes = []
        for candidato in candidatos[:config.max_candidatos_senal]:
            recorte = recorte_con_margen(roi, candidato["caja"], config.margen_candidato_senal)
            if recorte.size:
                recortes.append(recorte.copy())
        asincrono.enviar(recortes)

    clase = asincrono.filtro.vigente(ahora)
    if clase is None:
        return ResultadoSenal(mascara=mascara)

    principal = candidatos[0]
    return ResultadoSenal(tipo=clase, area=principal["area"], centro=principal["centro"],
                          contorno=principal["contorno"], mascara=mascara)
