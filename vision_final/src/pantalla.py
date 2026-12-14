"""Dibujo sobre el video. OpenCV no pinta tildes ni la letra enie."""
import unicodedata

import cv2

COLORES = {"persona": (200, 200, 200), "celular": (0, 0, 255), "bebida": (0, 165, 255)}


def texto(img, msg, pos, color=(255, 255, 255), escala=0.6, grosor=2):
    limpio = unicodedata.normalize("NFKD", msg).encode("ascii", "ignore").decode()
    cv2.putText(img, limpio, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), grosor + 2)
    cv2.putText(img, limpio, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor)


def dibujar(img, objetos, cara, riesgo, aviso, fps):
    h, w = img.shape[:2]
    for nombre, cajas in objetos.items():
        for x1, y1, x2, y2, conf in cajas:
            cv2.rectangle(img, (x1, y1), (x2, y2), COLORES[nombre], 2)
            texto(img, f"{nombre} {conf:.2f}", (x1, max(20, y1 - 6)), COLORES[nombre])
    if cara:
        for p in cara["puntos"][::4]:
            cv2.circle(img, p, 1, (0, 255, 0), -1)
        texto(img, f"ojos {cara['parpadeo']:.2f}  boca {cara['boca']:.2f}  "
                   f"giro {cara['giro']:.0f}  cabeceo {cara['cabeceo']:.0f}", (10, 50))
    else:
        texto(img, "rostro: no determinado", (10, 50), (0, 255, 255))
    color = (0, 200, 0) if riesgo < 35 else (0, 215, 255) if riesgo < 70 else (0, 0, 255)
    cv2.rectangle(img, (10, h - 30), (10 + int((w - 20) * riesgo / 100), h - 10), color, -1)
    texto(img, f"Riesgo {riesgo:.0f}/100", (10, h - 40), color)
    texto(img, f"{fps:.0f} FPS   q: salir   c: calibrar", (10, 25))
    if aviso:
        cv2.rectangle(img, (0, 0), (w - 1, h - 1), (0, 0, 255), 8)
        texto(img, aviso, (10, h // 2), (0, 0, 255), 1.1, 3)
