"""Contratos entre los módulos del pipeline.

Mientras estos tipos no cambien, cada quien puede trabajar en su módulo
aunque el de los demás todavía no esté listo. Cambiarlos se acuerda entre
los tres.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Accion(str, Enum):
    """Lo que el cerebro le pide al robot en este frame."""

    RECTO = "RECTO"
    IZQUIERDA = "IZQUIERDA"
    DERECHA = "DERECHA"
    PARAR = "PARAR"
    BUSCAR = "BUSCAR"


class Velocidad(str, Enum):
    """Régimen de marcha que fijan las señales de tránsito.

    NORMAL es el de siempre (y el que deja VELOCIDAD_60); REDUCIDA la fija
    ZONA_ESCOLAR. El actuador la traduce a la cadencia de los pulsos "adelante".
    """

    NORMAL = "NORMAL"
    REDUCIDA = "REDUCIDA"


class EstadoRobot(str, Enum):
    """En qué situación está el robot."""

    SIGUIENDO = "SIGUIENDO"
    DETENIDO = "DETENIDO"
    BUSCANDO = "BUSCANDO"


@dataclass(frozen=True)
class ResultadoLinea:
    """Lo que devuelve `linea.detectar`.

    desviacion: -1.0 (línea pegada a la izquierda) a +1.0 (a la derecha),
    0.0 = centrada. Va normalizada para que el control no dependa de la
    resolución de la cámara.
    """

    detectada: bool = False
    centro_x: int | None = None
    desviacion: float = 0.0
    area: float = 0.0
    mascara: Any | None = None


@dataclass(frozen=True)
class ResultadoSenal:
    """Lo que devuelve el detector de señales.

    tipo: la clase reconocida ("PARE", "SIGA", "ZONA_ESCOLAR", "VELOCIDAD_60")
    o None. `area` sirve como medida de distancia: entre más grande la señal,
    más cerca está. `confianza` es la probabilidad de la CNN (0.0 cuando la
    clasificación vino del detector por color).
    """

    tipo: str | None = None
    area: float = 0.0
    centro: tuple[int, int] | None = None
    vertices: int = 0
    contorno: Any | None = None
    mascara: Any | None = None
    es_octagono: bool = False
    confianza: float = 0.0


@dataclass(frozen=True)
class Decision:
    """Lo que devuelve `control.decidir`.

    giro: -1.0 (girar todo a la izquierda) a +1.0 (todo a la derecha).
    razon: texto para el HUD y para poder explicar en la sustentación por
    qué el robot hizo lo que hizo.
    en_curva: el robot está en una curva o viene una; el actuador manda menos
    pulsos de avance para que el giro alcance a corregir.
    velocidad: régimen de marcha vigente (ver `Velocidad`); lo fijan las señales.
    """

    accion: Accion
    giro: float = 0.0
    razon: str = ""
    en_curva: bool = False
    velocidad: Velocidad = Velocidad.NORMAL


@dataclass
class Estado:
    """Memoria entre frames. Es mutable a propósito: el control la actualiza."""

    estado: EstadoRobot = EstadoRobot.SIGUIENDO
    ultimo_giro: float = 0.0
    ultimo_centro_linea: int | None = None  # x de la línea cercana; evita saltar entre trozos
    frames_sin_linea: int = 0
    frames_con_senal: int = 0
    senal_candidata: str | None = None
    detenido_hasta: float = 0.0
    ultima_senal_obedecida: float = -999.0
    ultimas_desviaciones: list = field(default_factory=list)
    # Última desviación medida sin una señal tapando la franja de la línea;
    # es el rumbo que se mantiene mientras la señal pasa (ver pipeline).
    ultima_desviacion_limpia: float | None = None
    # Régimen de marcha: ZONA_ESCOLAR lo baja, VELOCIDAD_60 lo sube. Persiste
    # entre PAREs: un PARE no cambia la velocidad a la que se reanuda.
    velocidad: Velocidad = Velocidad.NORMAL
