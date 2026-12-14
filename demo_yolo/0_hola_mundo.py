import cv2
from ultralytics import YOLO

model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("No se pudo abrir la cámara")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        break

    results = model(frame, conf=0.4)

    # Mostrar información de cada detección
    for box in results[0].boxes:

        x1, y1, x2, y2 = map(int, box.xyxy[0])

        confianza = float(box.conf[0])

        clase_id = int(box.cls[0])

        nombre_clase = model.names[clase_id]

        print(
            f"Objeto: {nombre_clase:15} "
            f"Conf: {confianza:.2f} "
            f"BBOX: [{x1}, {y1}, {x2}, {y2}]"
        )

    frame_detectado = results[0].plot()

    cv2.imshow("Demo YOLO", frame_detectado)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()