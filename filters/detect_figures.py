import cv2
import numpy as np


# ============================================
# FUNCIONES GENERALES
# ============================================

def nada(x):
    """Función vacía requerida por los trackbars de OpenCV."""
    pass


def obtener_nombre_poligono(lados):
    """
    Retorna el nombre del polígono según la cantidad de lados.
    Si tiene más lados, se deja abierto como polígono genérico.
    """
    nombres = {
        3: "Triangulo",
        4: "Cuadrilatero",
        5: "Pentagono",
        6: "Hexagono",
        7: "Heptagono",
        8: "Octagono"
    }

    return nombres.get(lados, f"Poligono {lados} lados")


def ajustar_kernel_impar(valor):
    """
    OpenCV necesita que el kernel del Gaussian Blur sea impar.
    """
    if valor < 1:
        valor = 1

    if valor % 2 == 0:
        valor += 1

    return valor


# ============================================
# INTERFAZ
# ============================================

def crear_interfaz(nombre_ventana):
    """
    Crea la ventana principal y los controles interactivos.
    """

    cv2.namedWindow(nombre_ventana, cv2.WINDOW_NORMAL)

    cv2.createTrackbar(
        "Umbral Canny Bajo",
        nombre_ventana,
        80,
        255,
        nada
    )

    cv2.createTrackbar(
        "Umbral Canny Alto",
        nombre_ventana,
        180,
        255,
        nada
    )

    cv2.createTrackbar(
        "Gaussian Blur",
        nombre_ventana,
        5,
        31,
        nada
    )

    cv2.createTrackbar(
        "Area Minima",
        nombre_ventana,
        1000,
        20000,
        nada
    )

    cv2.createTrackbar(
        "Precision Poligono",
        nombre_ventana,
        2,
        20,
        nada
    )


def leer_controles(nombre_ventana):
    """
    Lee los valores actuales de los trackbars.
    """

    canny_bajo = cv2.getTrackbarPos(
        "Umbral Canny Bajo",
        nombre_ventana
    )

    canny_alto = cv2.getTrackbarPos(
        "Umbral Canny Alto",
        nombre_ventana
    )

    blur = cv2.getTrackbarPos(
        "Gaussian Blur",
        nombre_ventana
    )

    area_minima = cv2.getTrackbarPos(
        "Area Minima",
        nombre_ventana
    )

    precision = cv2.getTrackbarPos(
        "Precision Poligono",
        nombre_ventana
    )

    blur = ajustar_kernel_impar(blur)

    if precision < 1:
        precision = 1

    return canny_bajo, canny_alto, blur, area_minima, precision


# ============================================
# PROCESAMIENTO DE IMAGEN
# ============================================

def preprocesar_imagen(frame, blur):
    """
    Convierte la imagen a escala de grises y aplica Gaussian Blur.
    """

    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    gauss = cv2.GaussianBlur(
        gris,
        (blur, blur),
        0
    )

    return gris, gauss


def detectar_bordes(gauss, canny_bajo, canny_alto):
    """
    Aplica Canny para detectar bordes.
    """

    bordes = cv2.Canny(
        gauss,
        canny_bajo,
        canny_alto
    )

    kernel = np.ones((3, 3), np.uint8)

    bordes = cv2.dilate(
        bordes,
        kernel,
        iterations=1
    )

    return bordes


def encontrar_contornos(bordes):
    """
    Encuentra contornos externos en la imagen de bordes.
    """

    contornos, _ = cv2.findContours(
        bordes,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    return contornos


# ============================================
# DETECCIÓN DE POLÍGONOS
# ============================================

def clasificar_cuadrilatero(w, h):
    """
    Diferencia entre cuadrado y rectángulo usando relación ancho/alto.
    """

    relacion = w / float(h)

    if 0.90 <= relacion <= 1.10:
        return "Cuadrado"

    return "Rectangulo"


def dibujar_poligonos(frame, contornos, area_minima, precision):
    """
    Aproxima contornos a polígonos y los dibuja sobre la imagen.
    """

    salida = frame.copy()

    for contorno in contornos:

        area = cv2.contourArea(contorno)

        if area < area_minima:
            continue

        perimetro = cv2.arcLength(contorno, True)

        epsilon = (precision / 100) * perimetro

        aproximacion = cv2.approxPolyDP(
            contorno,
            epsilon,
            True
        )

        lados = len(aproximacion)

        x, y, w, h = cv2.boundingRect(aproximacion)

        forma = obtener_nombre_poligono(lados)

        if lados == 4:
            forma = clasificar_cuadrilatero(w, h)

        cv2.drawContours(
            salida,
            [aproximacion],
            0,
            (0, 255, 0),
            3
        )

        for punto in aproximacion:
            px, py = punto[0]

            cv2.circle(
                salida,
                (px, py),
                5,
                (0, 0, 255),
                -1
            )

        cv2.rectangle(
            salida,
            (x, y),
            (x + w, y + h),
            (255, 0, 0),
            2
        )

        cv2.putText(
            salida,
            f"{forma} ({lados} lados)",
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

    return salida


# ============================================
# VISUALIZACIÓN
# ============================================

def convertir_gris_a_bgr(imagen):
    """
    Convierte una imagen en escala de grises a BGR para poder unirla en mosaico.
    """

    return cv2.cvtColor(imagen, cv2.COLOR_GRAY2BGR)


def crear_mosaico(frame, gris, gauss, bordes, salida):
    """
    Crea un mosaico con:
    Original, grises, Gaussian, Canny y resultado final.
    """

    ancho = 420
    alto = 300

    frame_r = cv2.resize(frame, (ancho, alto))
    gris_r = cv2.resize(convertir_gris_a_bgr(gris), (ancho, alto))
    gauss_r = cv2.resize(convertir_gris_a_bgr(gauss), (ancho, alto))
    bordes_r = cv2.resize(convertir_gris_a_bgr(bordes), (ancho, alto))
    salida_r = cv2.resize(salida, (ancho, alto))

    negro = np.zeros_like(frame_r)

    fila1 = np.hstack((frame_r, gris_r, gauss_r))
    fila2 = np.hstack((bordes_r, salida_r, negro))

    panel = np.vstack((fila1, fila2))

    return panel


def agregar_titulos(panel):
    """
    Agrega títulos sobre cada sección del mosaico.
    """

    cv2.putText(panel, "Original", (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(panel, "Grises", (440, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(panel, "Gaussian Blur", (860, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(panel, "Canny", (20, 330),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(panel, "Poligonos Detectados", (440, 330),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(panel, "Presiona Q para salir", (860, 330),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

    return panel


# ============================================
# PROGRAMA PRINCIPAL
# ============================================

def main():
    """
    Programa principal:
    - Captura video
    - Aplica filtros
    - Detecta bordes
    - Detecta polígonos
    - Muestra resultados
    """

    nombre_ventana = "Detector de Poligonos"

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("No se pudo abrir la camara.")
        return

    crear_interfaz(nombre_ventana)

    while True:

        ret, frame = cap.read()

        if not ret:
            print("No se pudo leer el frame.")
            break

        canny_bajo, canny_alto, blur, area_minima, precision = leer_controles(
            nombre_ventana
        )

        gris, gauss = preprocesar_imagen(
            frame,
            blur
        )

        bordes = detectar_bordes(
            gauss,
            canny_bajo,
            canny_alto
        )

        contornos = encontrar_contornos(
            bordes
        )

        salida = dibujar_poligonos(
            frame,
            contornos,
            area_minima,
            precision
        )

        panel = crear_mosaico(
            frame,
            gris,
            gauss,
            bordes,
            salida
        )

        panel = agregar_titulos(panel)

        cv2.imshow(nombre_ventana, panel)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
