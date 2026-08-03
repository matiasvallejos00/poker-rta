"""
screen_capture.py
-----------------
Captura de pantalla eficiente usando mss. Limitada a 1-2 FPS para no
saturar CPU, ya que el poker no requiere refresco de video, solo
snapshots periodicos del estado de la mesa.
"""

import time
import numpy as np
import mss


class ScreenCapture:
    def __init__(self, monitor_index: int = 1, max_fps: float = 1.5):
        """
        monitor_index: indice del monitor en mss (1 = primero, 0 = todos combinados)
        max_fps: limite de capturas por segundo (1-2 recomendado)
        """
        self._sct = mss.mss()
        self.monitor_index = monitor_index
        self.min_interval = 1.0 / max_fps
        self._last_capture_time = 0.0

    @property
    def monitor(self):
        return self._sct.monitors[self.monitor_index]

    def grab_full(self) -> np.ndarray:
        """Captura la pantalla completa del monitor configurado (BGR, listo para OpenCV)."""
        self._throttle()
        raw = self._sct.grab(self.monitor)
        frame = np.array(raw)[:, :, :3]  # descarta canal alpha
        return frame

    def grab_region(self, region: dict) -> np.ndarray:
        """
        Captura solo una region especifica de la pantalla.
        region = {"top": int, "left": int, "width": int, "height": int}
        """
        self._throttle()
        raw = self._sct.grab(region)
        frame = np.array(raw)[:, :, :3]
        return frame

    def _throttle(self):
        elapsed = time.time() - self._last_capture_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_capture_time = time.time()

    def close(self):
        self._sct.close()
