"""
calibration_tool.py
--------------------
Herramienta de calibracion MANUAL. Corre esto una sola vez (o cada vez
que cambies de resolucion/cliente) para:

  1. Tomar una captura de pantalla completa de tu mesa.
  2. Recortar a mano las regiones de interes (cartas del Hero, board,
     boton de dealer, cajas de estado de cada rival) usando el mouse.
  3. Guardar esas coordenadas en config/regions.json para que el resto
     del sistema las use.

Uso:
    python -m vision.calibration_tool

Controles:
    - Click y arrastre para seleccionar un rectangulo.
    - Al soltar, se te pide por consola el nombre de la region
      (ej: "hero_card_1", "board_slot_3", "dealer_button", "villain_MP_status").
    - Presionar 'q' para terminar y guardar todo en regions.json.
"""

import json
import os
import sys

import cv2

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from vision.screen_capture import ScreenCapture  # noqa: E402

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config")
REGIONS_FILE = os.path.join(CONFIG_DIR, "regions.json")

drawing = False
ix, iy = -1, -1
regions = {}
frame_display = None
frame_original = None


def _mouse_callback(event, x, y, flags, param):
    global drawing, ix, iy, frame_display

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        ix, iy = x, y

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        frame_display = frame_original.copy()
        cv2.rectangle(frame_display, (ix, iy), (x, y), (0, 255, 0), 2)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        x0, x1 = sorted([ix, x])
        y0, y1 = sorted([iy, y])
        width, height = x1 - x0, y1 - y0

        if width < 3 or height < 3:
            return  # seleccion invalida/accidental

        cv2.rectangle(frame_display, (x0, y0), (x1, y1), (0, 255, 0), 2)
        cv2.imshow("Calibracion - dibuja regiones", frame_display)
        cv2.waitKey(1)

        name = input(
            "\nNombre para esta region (ej hero_card_1, board_slot_1, "
            "dealer_button, villain_MP_status): "
        ).strip()
        if not name:
            print("Nombre vacio, region descartada.")
            return

        regions[name] = {"top": y0, "left": x0, "width": width, "height": height}
        print(f"Guardada region '{name}': {regions[name]}")


def _choose_monitor() -> int:
    """Lista los monitores detectados por mss y deja elegir cual usar."""
    import mss
    with mss.mss() as sct:
        monitors = sct.monitors  # indice 0 = todos combinados, 1..N = cada uno

    print("\nMonitores detectados:")
    for i, mon in enumerate(monitors):
        tag = " (todos combinados)" if i == 0 else ""
        print(f"  [{i}] {mon['width']}x{mon['height']} en ({mon['left']},{mon['top']}){tag}")

    while True:
        choice = input(f"\nElegi el numero de monitor a capturar (1-{len(monitors)-1}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(monitors) - 1:
            return int(choice)
        print("Opcion invalida, probá de nuevo.")


def run(monitor_index: int = None):
    global frame_display, frame_original

    os.makedirs(CONFIG_DIR, exist_ok=True)

    if monitor_index is None:
        monitor_index = _choose_monitor()

    cap = ScreenCapture(monitor_index=monitor_index, max_fps=1)
    print(f"Usando monitor [{monitor_index}]. Capturando en 3 segundos... asegurate de tener la mesa abierta ahi.")
    cv2.waitKey(3000)
    frame = cap.grab_full()
    cap.close()

    frame_original = frame.copy()
    frame_display = frame.copy()

    cv2.namedWindow("Calibracion - dibuja regiones", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("Calibracion - dibuja regiones", _mouse_callback)

    print("Dibuja rectangulos sobre cada elemento.")
    print("Para terminar: hace click DENTRO de la ventana y presiona 'q'.")

    window_name = "Calibracion - dibuja regiones"
    while True:
        cv2.imshow(window_name, frame_display)
        key = cv2.waitKey(20) & 0xFF
        if key == ord("q"):
            break
        # Si el usuario cerro la ventana con el boton "X", getWindowProperty
        # devuelve < 1. Sin este chequeo, el loop la vuelve a abrir sola.
        try:
            if cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
                break
        except cv2.error:
            break

    cv2.destroyAllWindows()

    # Guardamos el indice de monitor junto a las regiones bajo una key especial,
    # para que main.py capture del mismo monitor despues.
    regions["_monitor_index"] = monitor_index

    with open(REGIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(regions, f, indent=2, ensure_ascii=False)

    print(f"\n{len(regions) - 1} regiones guardadas en {REGIONS_FILE} (monitor {monitor_index})")
    print("Ahora recorta manualmente los templates de cartas (rank+suit) desde tus")
    print("propias capturas y guardalos en templates/cards/ como 'Ah.png', 'Tc.png', etc.")


if __name__ == "__main__":
    run()
