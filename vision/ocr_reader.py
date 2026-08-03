"""
ocr_reader.py
-------------
Lee las cajas de texto debajo de cada avatar (nombre, stack, y el
badge de estado: PASA / AUMENTA / ALL-IN / SE RETIRA) usando OCR ligero
(pytesseract). Tambien parsea montos apostados de un raise.

Requiere: pip install pytesseract  + tener Tesseract-OCR instalado en el
sistema (no solo el binding de Python).
"""

import os
import re
import cv2
import numpy as np
from typing import Optional

try:
    import pytesseract
except ImportError:
    pytesseract = None

if pytesseract is not None:
    # En Windows, Tesseract no se agrega solo al PATH. Si no lo encuentra,
    # probamos la ruta default del instalador de UB-Mannheim.
    _default_win_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.name == "nt" and os.path.exists(_default_win_path):
        pytesseract.pytesseract.tesseract_cmd = _default_win_path

from core.decision_engine import VillainAction

# Palabras clave -> accion. Ajustar segun el idioma/texto real del cliente.
ACTION_KEYWORDS = {
    "FOLD": VillainAction.FOLD,
    "SE RETIRA": VillainAction.FOLD,
    "CHECK": VillainAction.CHECK,
    "PASA": VillainAction.CHECK,
    "CALL": VillainAction.CALL,
    "PAGA": VillainAction.CALL,
    "RAISE": VillainAction.RAISE,
    "AUMENTA": VillainAction.RAISE,
    "SUBE": VillainAction.RAISE,
    "ALL-IN": VillainAction.ALL_IN,
    "ALLIN": VillainAction.ALL_IN,
}

AMOUNT_REGEX = re.compile(r"[\d]+[.,]?[\d]*")


def _preprocess_for_ocr(region: np.ndarray) -> np.ndarray:
    """Escala de grises + threshold para mejorar precision de tesseract en texto pequeño."""
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh


def read_text(region: np.ndarray, lang: str = "eng") -> str:
    """
    Lee texto de una imagen. 
    Se cambió el default a 'eng' porque el cliente suele estar en inglés y 
    evita el error de falta de 'spa.traineddata'.
    """
    if pytesseract is None:
        raise RuntimeError(
            "pytesseract no esta instalado. Correr: pip install pytesseract "
            "y asegurarse de tener el binario de Tesseract-OCR en el sistema."
        )
    processed = _preprocess_for_ocr(region)
    text = pytesseract.image_to_string(processed, lang=lang, config="--psm 7")
    return text.strip().upper()


def detect_villain_action(status_box_region: np.ndarray) -> Optional[VillainAction]:
    """
    Lee la caja de estado debajo del avatar de un rival y devuelve la
    VillainAction detectada, o None si no se pudo interpretar nada.
    """
    text = read_text(status_box_region)
    for keyword, action in ACTION_KEYWORDS.items():
        if keyword in text:
            return action
    return None


def detect_bet_amount(status_box_region: np.ndarray) -> Optional[float]:
    """Extrae el monto numerico apostado de una caja de texto (ej '€3.00' -> 3.0)."""
    text = read_text(status_box_region)
    match = AMOUNT_REGEX.search(text.replace(",", "."))
    if match:
        try:
            return float(match.group())
        except ValueError:
            return None
    return None