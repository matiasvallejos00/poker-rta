"""
template_matcher.py
--------------------
Deteccion de elementos estaticos del juego via cv2.matchTemplate.
(Versión: Escala Proporcional + Blanco/Negro + Umbral 0.55)
"""

import os
import glob
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple

CARDS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "cards")
UI_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "ui")

# === EL UMBRAL CLAVE ===
# Como el renderizado de Windows vs Python baja la similitud al ~0.71, 
# con 0.55 nos aseguramos de que acepte la carta correcta sin confundirse.
MATCH_THRESHOLD = 0.55  


class TemplateMatcher:
    def __init__(self):
        self.card_templates: Dict[str, np.ndarray] = self._load_card_templates()
        self.dealer_button_template: Optional[np.ndarray] = self._load_dealer_button()

    def _load_card_templates(self) -> Dict[str, np.ndarray]:
        templates = {}
        pattern = os.path.join(CARDS_DIR, "*.png")
        for path in glob.glob(pattern):
            name = os.path.splitext(os.path.basename(path))[0]  
            img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if img is not None:
                if len(img.shape) == 3 and img.shape[2] == 4:
                    bgr = img[:, :, :3]
                    alpha = img[:, :, 3]
                    bg = np.ones_like(bgr, dtype=np.uint8) * 255
                    alpha_factor = alpha[:, :, np.newaxis] / 255.0
                    img_ready = (bgr * alpha_factor + bg * (1 - alpha_factor)).astype(np.uint8)
                    templates[name] = img_ready
                else:
                    templates[name] = img
        return templates

    def _load_dealer_button(self) -> Optional[np.ndarray]:
        path = os.path.join(UI_DIR, "dealer_button.png")
        if os.path.exists(path):
            return cv2.imread(path, cv2.IMREAD_COLOR)
        return None

    def match_card_in_region(self, frame: np.ndarray) -> Optional[Tuple[str, str]]:
        best_name = None
        best_score = 0.0
        
        target_h, target_w = frame.shape[:2]

        for name, template in self.card_templates.items():
            th, tw = template.shape[:2]
            
            # Escala proporcional usando el ancho
            scale = target_w / tw
            new_th = int(th * scale)
            
            resized_template = cv2.resize(template, (target_w, new_th), interpolation=cv2.INTER_AREA)
            crop_h = min(target_h, new_th)
            
            template_to_compare = resized_template[0:crop_h, 0:target_w]
            frame_to_compare = frame[0:crop_h, 0:target_w]
            
            # Pasamos a blanco y negro
            gray_frame = cv2.cvtColor(frame_to_compare, cv2.COLOR_BGR2GRAY)
            gray_template = cv2.cvtColor(template_to_compare, cv2.COLOR_BGR2GRAY)
            
            result = cv2.matchTemplate(gray_frame, gray_template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            
            if max_val > best_score:
                best_score = max_val
                best_name = name

        #if best_name:
        #    print(f"DEBUG -> Evaluando recorte. Mejor coincidencia: {best_name} (Similitud: {best_score:.2f})")

        if best_name is None or best_score < MATCH_THRESHOLD:
            return None

        rank, suit = best_name[:-1], best_name[-1]
        return rank, suit

    def find_dealer_button(self, frame: np.ndarray) -> Optional[Tuple[int, int]]:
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
        board = []
        for region in board_regions:
            card = self.match_card_in_region(region)
            if card is not None:
                board.append(card)
        return board