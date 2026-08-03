"""
range_parser.py
---------------
Interpreta reglas de rangos en formato string (ej: "ATs+", "76s+", "JJ+",
"A5o+", "22") y las expande a un set de manos concretas para poder
validar si la mano del Hero esta incluida.

Soporta:
    - Pares:        "JJ+"  -> JJ, QQ, KK, AA
    - Suited:       "ATs+" -> ATs, AJs, AQs, AKs
    - Offsuit:      "A9o+" -> A9o, ATo, AJo, AQo, AKo
    - Fila fija (row): "T7s+" -> T7s, T8s, T9s (el primer rank queda fijo,
      el segundo sube hasta quedar justo debajo del primero)
    - Manos sueltas sin '+': "AKo", "TT", "76s" -> se incluyen tal cual

    NOTA sobre conectores puros (76s, 87s, etc.): como no hay espacio para
    "subir" dentro de su propia fila, "76s+" solo se expande a si mismo.
    Si queres un rango de conectores (76s, 87s, 98s, T9s...), listalos
    explicitamente en el JSON: ["76s", "87s", "98s", "T9s"].
    - Listas mixtas dentro del mismo JSON (cada key del rango es independiente)
"""

from functools import lru_cache
from typing import Set

RANK_ORDER = "23456789TJQKA"  # de menor a mayor


def _rank_idx(r: str) -> int:
    return RANK_ORDER.index(r)


def expand_rule(rule: str) -> Set[str]:
    """
    Expande una sola regla (ej: "ATs+") a un set de manos concretas.
    """
    rule = rule.strip()
    if not rule:
        return set()

    # Rango cerrado de pares: "TT-77" -> TT, 99, 88, 77
    if "-" in rule and rule.count("-") == 1:
        left, right = rule.split("-")
        left, right = left.strip(), right.strip()
        if (len(left) == 2 and left[0] == left[1] and
                len(right) == 2 and right[0] == right[1]):
            i_hi = _rank_idx(left[0])
            i_lo = _rank_idx(right[0])
            if i_lo > i_hi:
                i_hi, i_lo = i_lo, i_hi
            return {f"{RANK_ORDER[i]}{RANK_ORDER[i]}" for i in range(i_lo, i_hi + 1)}
        raise ValueError(f"No se pudo interpretar el rango '{rule}' (solo se soporta XX-YY entre pares)")

    plus = rule.endswith("+")
    base = rule[:-1] if plus else rule

    # Par: "JJ" o "JJ+"
    if len(base) == 2 and base[0] == base[1]:
        rank = base[0]
        if not plus:
            return {f"{rank}{rank}"}
        idx = _rank_idx(rank)
        return {f"{RANK_ORDER[i]}{RANK_ORDER[i]}" for i in range(idx, len(RANK_ORDER))}

    # Suited/offsuit: "ATs", "ATs+", "A9o+"
    if len(base) == 3 and base[2] in ("s", "o"):
        r1, r2, kind = base[0], base[1], base[2]
        if not plus:
            return {base}

        i1, i2 = _rank_idx(r1), _rank_idx(r2)
        # Convencion: r1 es el rank alto fijo (ej "A" en "ATs+"),
        # r2 sube hasta quedar justo debajo de r1.
        if i1 < i2:
            # por si vinieran invertidos, normalizamos
            r1, r2 = r2, r1
            i1, i2 = i2, i1

        hands = set()
        for i in range(i2, i1):  # sube r2 hasta i1-1 (no puede igualar a r1)
            hands.add(f"{r1}{RANK_ORDER[i]}{kind}")
        return hands

    raise ValueError(f"No se pudo interpretar la regla de rango: '{rule}'")


@lru_cache(maxsize=256)
def expand_rule_cached(rule: str) -> frozenset:
    return frozenset(expand_rule(rule))


def expand_range(rules) -> Set[str]:
    """
    Expande una lista de reglas (o un solo string) a un set unificado de manos.
    Ej: expand_range(["JJ+", "AQs+", "AKo"]) -> {"JJ","QQ","KK","AA","AQs","AKs","AKo"}
    """
    if isinstance(rules, str):
        rules = [rules]

    hands: Set[str] = set()
    for rule in rules:
        hands |= set(expand_rule_cached(rule))
    return hands


def hand_in_range(hand: str, rules) -> bool:
    """
    Chequea si una mano concreta (ej "AJs") esta dentro del rango definido
    por 'rules' (string o lista de strings).
    """
    return hand in expand_range(rules)


if __name__ == "__main__":
    assert expand_rule("JJ+") == {"JJ", "QQ", "KK", "AA"}
    assert expand_rule("ATs+") == {"ATs", "AJs", "AQs", "AKs"}
    assert expand_rule("A9o+") == {"A9o", "ATo", "AJo", "AQo", "AKo"}
    # "76s+" es un conector puro: no hay lugar para subir dentro de la fila
    # del 7 (76s, 75s... serian mas bajos), asi que solo devuelve el propio.
    # Para expandir conectores usar listas explicitas: ["76s","87s","98s",...]
    assert expand_rule("76s+") == {"76s"}
    assert expand_rule("T7s+") == {"T7s", "T8s", "T9s"}  # fila del 'T'
    assert expand_rule("AKo") == {"AKo"}
    assert hand_in_range("QQ", "JJ+") is True
    assert hand_in_range("TT", "JJ+") is False
    print("range_parser OK")
