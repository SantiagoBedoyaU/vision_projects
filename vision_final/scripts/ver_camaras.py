"""Muestra que indices de camara funcionan. Pulsa una tecla para pasar a la siguiente."""
import sys

import cv2

for i in range(5):
    # Mismo backend que src/entrada.py, para que los indices coincidan.
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(i)
    ok, frame = cap.read()
    cap.release()
    if ok:
        print(f"Camara {i}: {frame.shape[1]}x{frame.shape[0]}")
        cv2.imshow(f"Camara {i}", frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    else:
        print(f"Camara {i}: no disponible")
