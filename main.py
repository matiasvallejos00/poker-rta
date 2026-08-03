"""
main.py
-------
Orquesta el bucle completo:
    1. Captura pantalla (limitada a 1-2 FPS)
    2. Vision: detecta cartas, dealer button, estados de rivales
    3. Actualiza el HandContext
    4. Consulta al DecisionEngine
    5. Imprime el log recomendado por consola

Disenado para que la funcion `run_loop` pueda, en una fase 2, publicar
los eventos a una cola/queue en vez de print(), y que un overlay grafico
(Tkinter/PyQt superpuesto) consuma esa cola en paralelo.

*** IMPORTANTE ***
Este archivo asume una mesa de 5 asientos (Hero + 4 rivales), calibrada
segun estos nombres fisicos fijos en config/regions.json:
    hero_card_1 / hero_card_2   -> Hero (asiento fisico "bottom-center")
    villain_MP_status           -> asiento fisico "bottom-right"
    villain_SB_status           -> asiento fisico "top-right"
    villain_CO_status           -> asiento fisico "top-left"
    villain_UTG_status          -> asiento fisico "bottom-left"

*** SUPUESTO A VALIDAR ***
Los asientos se numeran 0..4 EN SENTIDO HORARIO arrancando en el Hero,
asumiendo que el siguiente asiento en sentido horario (a la derecha del
Hero) es el de "bottom-right". Si al probarlo notas que la posicion
calculada queda invertida (ej te marca BTN cuando en realidad el boton
esta en el villano de al lado), significa que el sentido real de la
mesa es al reves: en ese caso, invertir el orden en SEAT_INDEX_BY_REGION
(ver mas abajo) resuelve el problema.
"""

import json
import os
import time
import queue

from core.decision_engine import DecisionEngine, HandContext, VillainState, VillainAction, Street
from core.hand_translator import cards_to_hand_notation, street_from_board
from core.position_calc import relative_position
from vision.screen_capture import ScreenCapture
from vision.template_matcher import TemplateMatcher
from vision import ocr_reader

CONFIG_DIR = os.path.join(os.path.dirname(__file__), "config")
REGIONS_FILE = os.path.join(CONFIG_DIR, "regions.json")

TOTAL_SEATS = 5
HERO_SEAT = 0

# Mapeo asiento fisico (nombre de region calibrada) -> indice de asiento,
# numerados en sentido horario arrancando en el Hero (asiento 0).
SEAT_INDEX_BY_REGION = {
    "villain_MP_status": 1,   # bottom-right
    "villain_SB_status": 2,   # top-right
    "villain_CO_status": 3,   # top-left
    "villain_UTG_status": 4,  # bottom-left
}

# Cola de salida para que una futura UI/overlay pueda consumir los eventos
# sin acoplarse al loop principal.
event_queue: "queue.Queue[str]" = queue.Queue()


def load_regions() -> dict:
    if not os.path.exists(REGIONS_FILE):
        raise FileNotFoundError(
            f"No se encontro {REGIONS_FILE}. Corre primero:\n"
            f"    python -m vision.calibration_tool"
        )
    with open(REGIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_monitor_index(regions: dict) -> int:
    """El monitor usado durante la calibracion se guarda bajo '_monitor_index'."""
    return regions.get("_monitor_index", 1)


def emit(message: str):
    """Punto unico de salida. Hoy imprime por consola; manana puede
    ademas empujar a una queue que lea un overlay grafico."""
    print(message)
    event_queue.put(message)


def _region_center(region: dict) -> tuple:
    return (region["left"] + region["width"] / 2, region["top"] + region["height"] / 2)


def _closest_seat(dealer_xy: tuple, seat_centers: dict) -> int:
    """seat_centers: {seat_index: (x, y)}. Devuelve el indice mas cercano al dealer button."""
    best_seat, best_dist = HERO_SEAT, float("inf")
    for seat_i, (cx, cy) in seat_centers.items():
        dist = (cx - dealer_xy[0]) ** 2 + (cy - dealer_xy[1]) ** 2
        if dist < best_dist:
            best_dist = dist
            best_seat = seat_i
    return best_seat


def build_hand_context(regions: dict, matcher: TemplateMatcher, engine: DecisionEngine,
                       prev_hero_cards: str, monitor_index: int) -> HandContext:
    cap = ScreenCapture(monitor_index=monitor_index, max_fps=1.5)
    frame = cap.grab_full()
    cap.close()

    def crop(region_name):
        r = regions.get(region_name)
        if r is None:
            return None
        return frame[r["top"]:r["top"] + r["height"], r["left"]:r["left"] + r["width"]]

    # --- Centros de asiento (Hero + rivales calibrados) para ubicar el dealer button ---
    seat_centers = {}
    if regions.get("hero_card_1"):
        seat_centers[HERO_SEAT] = _region_center(regions["hero_card_1"])
    for region_name, seat_i in SEAT_INDEX_BY_REGION.items():
        if regions.get(region_name):
            seat_centers[seat_i] = _region_center(regions[region_name])

    # --- Dealer button / posicion real ---
    dealer_xy = matcher.find_dealer_button(frame)
    dealer_seat = _closest_seat(dealer_xy, seat_centers) if dealer_xy else HERO_SEAT
    hero_position = relative_position(HERO_SEAT, dealer_seat, total_seats=TOTAL_SEATS)

    # --- Cartas del Hero ---
    c1_region = crop("hero_card_1")
    c2_region = crop("hero_card_2")
    if c1_region is not None and c2_region is not None:
        import cv2
        cv2.imwrite("debug_carta1.png", c1_region)
        cv2.imwrite("debug_carta2.png", c2_region)

    hero_cards_str = prev_hero_cards
    if c1_region is not None and c2_region is not None:
        detected = matcher.detect_hero_cards(c1_region, c2_region)
        if detected:
            hero_cards_str = cards_to_hand_notation(detected[0], detected[1])

    # --- Board ---
    board_regions = [crop(f"board_slot_{i}") for i in range(1, 6)]
    board_regions = [r for r in board_regions if r is not None]
    board_cards = matcher.detect_board_cards(board_regions) if board_regions else []
    street = Street[street_from_board(board_cards)]

    # --- Estado de rivales, con su posicion REAL calculada segun el dealer ---
    villains = []
    for region_name, seat_i in SEAT_INDEX_BY_REGION.items():
        status_region = crop(region_name)
        if status_region is None:
            continue
        action = ocr_reader.detect_villain_action(status_region) or VillainAction.NONE
        amount = 0.0
        if action in (VillainAction.RAISE, VillainAction.ALL_IN):
            amount = ocr_reader.detect_bet_amount(status_region) or 0.0
        villain_position = relative_position(seat_i, dealer_seat, total_seats=TOTAL_SEATS)
        villains.append(VillainState(name=region_name, position=villain_position, action=action, amount=amount))

    return HandContext(
        hero_position=hero_position,
        hero_cards=hero_cards_str,
        street=street,
        villains=villains,
        board=board_cards,
    )


def run_loop(poll_interval_seconds: float = 0.3):
    regions = load_regions()
    monitor_index = get_monitor_index(regions)
    matcher = TemplateMatcher()
    engine = DecisionEngine()

    hero_cards = ""
    last_message = None
    
    # Variable de control para evitar spam en la consola
    waiting_for_cards = False 

    print(f"=== Poker RTA iniciado (monitor {monitor_index}, mesa {TOTAL_SEATS}-max) - Ctrl+C para detener ===")
    try:
        while True:
            ctx = build_hand_context(regions, matcher, engine, hero_cards, monitor_index)

            # Si la visión deja de detectar cartas en la pantalla (fin de mano),
            # blanqueamos las variables para que la siguiente mano arranque limpia.
            if not ctx.hero_cards:
                hero_cards = ""
                last_message = None
                if not waiting_for_cards:
                    print(f"Buscando mesa activa en el Monitor {monitor_index}... (Esperando cartas)")
                    waiting_for_cards = True
                time.sleep(poll_interval_seconds)
                continue
            
            hero_cards = ctx.hero_cards

            # Si encontro cartas y venia de estar esperando, avisa que arranca
            if waiting_for_cards:
                print(f"\n¡Cartas detectadas! [{ctx.hero_cards}] Iniciando lectura de mano...")
                waiting_for_cards = False

            message = engine.decide(ctx)
            if message != last_message:
                emit(message)
                last_message = message

            time.sleep(poll_interval_seconds)
    except KeyboardInterrupt:
        print("\n=== Poker RTA detenido por el usuario ===")


if __name__ == "__main__":
    run_loop()