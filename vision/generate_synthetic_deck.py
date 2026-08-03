"""
generate_synthetic_deck.py
----------------------------
Genera un mazo COMPLETO de 52 templates de cartas de forma sintetica
(dibujadas con PIL), como punto de partida rapido en vez de recortar
las 52 a mano desde capturas reales.

*** IMPORTANTE - LEER ***
Estas cartas son una aproximacion visual generica (fondo blanco, rank
arriba a la izquierda, palo debajo), NO son pixel-perfect contra tu
cliente real. El matchTemplate puede tener menos confianza que con
recortes reales. Si notas que una carta especifica no se reconoce bien
en el juego real, la solucion mas confiable es reemplazar ESE archivo
puntual por un recorte real tuyo (Win+Shift+S) con el mismo nombre.

Uso:
    python -m vision.generate_synthetic_deck
"""

import os
from PIL import Image, ImageDraw, ImageFont

CARDS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "cards")

RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A"]
SUITS = {
    "s": ("\u2660", (20, 20, 20)),    # picas, negro
    "c": ("\u2663", (20, 20, 20)),    # treboles, negro
    "h": ("\u2665", (200, 30, 30)),   # corazones, rojo
    "d": ("\u2666", (200, 30, 30)),   # diamantes, rojo
}

CARD_W, CARD_H = 100, 140  # se redimensiona en runtime segun la region real
FONT_PATH_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _rank_display(rank: str) -> str:
    return "10" if rank == "T" else rank


def draw_card(rank: str, suit_key: str) -> Image.Image:
    suit_symbol, color = SUITS[suit_key]
    rank_text = _rank_display(rank)

    img = Image.new("RGB", (CARD_W, CARD_H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Borde y esquinas redondeadas simuladas con un rectangulo simple
    draw.rectangle([1, 1, CARD_W - 2, CARD_H - 2], outline=(160, 160, 160), width=2)

    rank_font_size = 30 if len(rank_text) == 1 else 24
    rank_font = ImageFont.truetype(FONT_PATH_BOLD, rank_font_size)
    suit_font_small = ImageFont.truetype(FONT_PATH_BOLD, 22)
    suit_font_big = ImageFont.truetype(FONT_PATH_BOLD, 46)

    # Esquina superior izquierda: rank + palo chico
    draw.text((8, 6), rank_text, font=rank_font, fill=color)
    draw.text((10, 6 + rank_font_size + 2), suit_symbol, font=suit_font_small, fill=color)

    # Simbolo grande centrado
    bbox = draw.textbbox((0, 0), suit_symbol, font=suit_font_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((CARD_W - tw) / 2 - bbox[0], (CARD_H - th) / 2 - bbox[1]), suit_symbol, font=suit_font_big, fill=color)

    return img


def generate_all():
    os.makedirs(CARDS_DIR, exist_ok=True)
    count = 0
    for rank in RANKS:
        for suit_key in SUITS:
            name = f"{rank}{suit_key}.png"
            path = os.path.join(CARDS_DIR, name)
            img = draw_card(rank, suit_key)
            img.save(path)
            count += 1
    print(f"{count} templates de cartas generados en {CARDS_DIR}")
    print("Recorda: son sinteticas/aproximadas. Si alguna no matchea bien")
    print("en el juego real, reemplazala por un recorte real con el mismo nombre.")


if __name__ == "__main__":
    generate_all()
