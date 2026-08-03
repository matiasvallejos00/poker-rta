"""
hand_translator.py
------------------
Convierte cartas detectadas (rank, suit) a la notación estándar de póker
usada en las tablas de rangos: "AKo", "JTs", "TT", etc.

Una "carta detectada" es una tupla (rank: str, suit: str), por ejemplo:
    ("A", "s")  -> As de Picas (spades)
    ("K", "c")  -> Rey de Treboles (clubs)

Palos soportados: s (spades/picas), h (hearts/corazones),
                   d (diamonds/diamantes), c (clubs/treboles)
"""

from typing import Tuple

RANK_ORDER = "23456789TJQKA"  # de menor a mayor


def _validate_rank(rank: str) -> str:
    rank = rank.upper()
    if rank == "10":
        rank = "T"
    if rank not in RANK_ORDER:
        raise ValueError(f"Rank invalido: {rank}")
    return rank


def _validate_suit(suit: str) -> str:
    suit = suit.lower()
    if suit not in ("s", "h", "d", "c"):
        raise ValueError(f"Suit invalido: {suit}")
    return suit


def cards_to_hand_notation(card1: Tuple[str, str], card2: Tuple[str, str]) -> str:
    """
    Convierte dos cartas (rank, suit) a notación estándar.

    Ejemplos:
        ("A","s"), ("K","c") -> "AKo"
        ("J","h"), ("T","h") -> "JTs"
        ("7","d"), ("7","c") -> "77"
    """
    r1, s1 = card1
    r2, s2 = card2
    r1 = _validate_rank(r1)
    r2 = _validate_rank(r2)
    s1 = _validate_suit(s1)
    s2 = _validate_suit(s2)

    # Par
    if r1 == r2:
        return f"{r1}{r2}"

    # Ordenar de mayor a menor rank para que siempre sea "AK" y no "KA"
    if RANK_ORDER.index(r1) < RANK_ORDER.index(r2):
        r1, r2 = r2, r1
        s1, s2 = s2, s1

    suited = s1 == s2
    return f"{r1}{r2}{'s' if suited else 'o'}"


def board_to_notation(board_cards) -> str:
    """
    Convierte una lista de cartas comunitarias [(rank, suit), ...] a un
    string legible tipo "Js 2c 5c 5h" para logging.
    """
    parts = []
    for rank, suit in board_cards:
        r = _validate_rank(rank)
        s = _validate_suit(suit)
        parts.append(f"{r}{s}")
    return " ".join(parts)


def street_from_board(board_cards) -> str:
    """Determina la calle segun cuantas cartas comunitarias hay visibles."""
    n = len(board_cards)
    if n == 0:
        return "PREFLOP"
    elif n == 3:
        return "FLOP"
    elif n == 4:
        return "TURN"
    elif n == 5:
        return "RIVER"
    else:
        # Si detecta 1, 2 o cualquier cantidad transitoria, devuelve PREFLOP 
        # o FLOP temporalmente para evitar que el bot crashee la consola.
        return "PREFLOP" if n < 3 else "FLOP"


if __name__ == "__main__":
    # pequeños tests manuales
    assert cards_to_hand_notation(("A", "s"), ("K", "c")) == "AKo"
    assert cards_to_hand_notation(("J", "h"), ("T", "h")) == "JTs"
    assert cards_to_hand_notation(("7", "d"), ("7", "c")) == "77"
    assert cards_to_hand_notation(("K", "c"), ("A", "s")) == "AKo"  # orden invertido
    print("hand_translator OK")
