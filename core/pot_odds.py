"""
pot_odds.py
-----------
Calculo de pot odds y equity requerida para decisiones de call vs All-In
cuando la mano del Hero no esta claramente dentro/fuera del rango JSON,
o como doble chequeo.
"""


def pot_odds_percent(pot_before_call: float, amount_to_call: float) -> float:
    """
    Devuelve el porcentaje de equity minima necesaria para que un call
    sea rentable matematicamente.

    Formula: amount_to_call / (pot_before_call + amount_to_call)
    """
    if amount_to_call <= 0:
        return 0.0
    total_pot_after_call = pot_before_call + amount_to_call
    return round((amount_to_call / total_pot_after_call) * 100, 2)


def format_pot_odds_log(pot_before_call: float, amount_to_call: float) -> str:
    req = pot_odds_percent(pot_before_call, amount_to_call)
    return f"Pot: {pot_before_call:.2f} | Debo pagar: {amount_to_call:.2f} | Equity minima requerida: {req}%"
