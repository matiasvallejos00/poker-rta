"""
position_calc.py
-----------------
Dado el asiento donde esta el boton de dealer y el asiento del Hero
(ambos como indice fijo de seat 0..N-1 en la mesa), calcula la
posicion relativa del Hero: UTG, MP, CO, BTN, SB, BB.

Los "seats" son indices fijos segun el layout visual de la mesa (no
cambian de mano a mano), mientras que la posicion SI rota segun donde
este el dealer button en cada mano.
"""

from typing import List

POSITIONS_BY_SIZE = {
    5: ["BTN", "SB", "BB", "UTG", "CO"],
    6: ["BTN", "SB", "BB", "UTG", "MP", "CO"],
}


def relative_position(hero_seat: int, dealer_seat: int, total_seats: int = 6) -> str:
    """
    Calcula la posicion del Hero relativa al dealer button.

    hero_seat, dealer_seat: indices 0..(total_seats-1) segun el layout fijo
    de asientos en pantalla, numerados EN SENTIDO HORARIO.
    """
    positions = POSITIONS_BY_SIZE.get(total_seats)
    if positions is None:
        raise NotImplementedError(f"No hay tabla de posiciones para mesas de {total_seats}.")

    offset = (hero_seat - dealer_seat) % total_seats
    return positions[offset]


def seat_order_from_dealer(dealer_seat: int, total_seats: int = 6) -> List[int]:
    """Devuelve el orden de asientos empezando por el dealer (util para ordenar accion)."""
    return [(dealer_seat + i) % total_seats for i in range(total_seats)]

