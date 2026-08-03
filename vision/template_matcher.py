"""
template_matcher.py
--------------------
Deteccion de elementos estaticos del juego via cv2.matchTemplate:
    - Cartas del Hero (2 cartas ocultas, parte inferior central)
    - Cartas comunitarias (board, hasta 5)
    - Boton de Dealer (icono amarillo con "D")

IMPORTANTE: este modulo necesita los templates reales (recortes PNG)
del cliente de poker especifico. Se cargan desde:
    templates/cards/<RANK><SUIT>.png   ej: "Ah.png", "Tc.png", "2s.png"
    templates/ui/dealer_button.png

Corre calibration_tool.py para generar esos recortes a partir de tus
propias capturas de pantalla.
"""

import os
import glob
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple

CARDS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "cards")
UI_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "ui")

MATCH_THRESHOLD = 0.85  # umbral de confianza de matchTemplate (0-1)


class TemplateMatcher:
    def __init__(self):
        self.card_templates: Dict[str, np.ndarray] = self._load_card_templates()
        self.dealer_button_template: Optional[np.ndarray] = self._load_dealer_button()

    def _load_card_templates(self) -> Dict[str, np.ndarray]:
        templates = {}
        pattern = os.path.join(CARDS_DIR, "*.png")
        for path in glob.glob(pattern):
            name = os.path.splitext(os.path.basename(path))[0]  # ej "Ah"
            img = cv2.imread(path, cv2.IMREAD_COLOR)
            if img is not None:
                templates[name] = img
        return templates

    def _load_dealer_button(self) -> Optional[np.ndarray]:
        path = os.path.join(UI_DIR, "dealer_button.png")
        if os.path.exists(path):
            return cv2.imread(path, cv2.IMREAD_COLOR)
        return None

    def match_card_in_region(self, frame: np.ndarray) -> Optional[Tuple[str, str]]:
        """
        Busca, dentro de un recorte de frame (una sola carta), cual template
        matchea mejor. Devuelve (rank, suit) o None si no hay match confiable.

        Cada template se redimensiona al tamano exacto del frame antes de
        comparar, porque en muchos clientes las cartas del Hero y las del
        board se muestran a distinta escala en pantalla.
        """
        best_name = None
        best_score = 0.0
        target_h, target_w = frame.shape[:2]

        for name, template in self.card_templates.items():
            resized = cv2.resize(template, (target_w, target_h), interpolation=cv2.INTER_AREA)
            result = cv2.matchTemplate(frame, resized, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            if max_val > best_score:
                best_score = max_val
                best_name = name

        if best_name is None or best_score < MATCH_THRESHOLD:
            return None

        rank, suit = best_name[:-1], best_name[-1]
        return rank, suit

    def find_dealer_button(self, frame: np.ndarray) -> Optional[Tuple[int, int]]:
        """
        Busca el icono del dealer button en el frame completo (o en una region
        amplia de la mesa). Devuelve (x, y) del centro del match, o None.
        """
        if self.dealer_button_template is None:
            return None

        result = cv2.matchTemplate(frame, self.dealer_button_template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val < MATCH_THRESHOLD:
            return None

        h, w = self.dealer_button_template.shape[:2]
        center = (max_loc[0] + w // 2, max_loc[1] + h // 2)
        return center

    def detect_hero_cards(self, card1_region: np.ndarray, card2_region: np.ndarray) -> Optional[List[Tuple[str, str]]]:
        c1 = self.match_card_in_region(card1_region)
        c2 = self.match_card_in_region(card2_region)
        if c1 is None or c2 is None:
            return None
        return [c1, c2]

    def detect_board_cards(self, board_regions: List[np.ndarray]) -> List[Tuple[str, str]]:
        """
        board_regions: lista de recortes, uno por cada slot de carta comunitaria
        (5 slots fijos). Se descartan los slots vacios (sin match).
        """
        board = []
        for region in board_regions:
            card = self.match_card_in_region(region)
            if card is not None:
                board.append(card)
        return board
