"""
decision_engine.py
-------------------
El "cerebro" del asistente. Mantiene el contexto de la mano actual
(street, posicion del Hero, acciones de los rivales) y decide que tabla
de rangos consultar en cada momento, devolviendo una recomendacion.

No hace suposiciones de UI: recibe eventos ya interpretados por el
modulo de vision y devuelve strings de log + la accion recomendada.
"""

import json
import os
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional

from core.range_parser import hand_in_range
from core.pot_odds import pot_odds_percent

RANGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ranges")


class Street(Enum):
    PREFLOP = auto()
    FLOP = auto()
    TURN = auto()
    RIVER = auto()


class VillainAction(Enum):
    FOLD = "FOLD"
    CHECK = "CHECK"
    CALL = "CALL"
    RAISE = "RAISE"
    ALL_IN = "ALL_IN"
    NONE = "NONE"  # todavia no actuo


@dataclass
class VillainState:
    name: str
    position: str
    action: VillainAction = VillainAction.NONE
    amount: float = 0.0


@dataclass
class HandContext:
    """Contexto completo de la mano en curso. Se resetea en cada mano nueva."""
    hero_position: str = ""
    hero_cards: str = ""  # ej "AKs"
    street: Street = Street.PREFLOP
    pot: float = 0.0
    to_call: float = 0.0
    villains: List[VillainState] = field(default_factory=list)
    board: List[tuple] = field(default_factory=list)

    def someone_raised(self) -> Optional[VillainState]:
        for v in self.villains:
            if v.action == VillainAction.RAISE:
                return v
        return None

    def someone_shoved(self) -> Optional[VillainState]:
        for v in self.villains:
            if v.action == VillainAction.ALL_IN:
                return v
        return None

    def everyone_else_passive(self) -> bool:
        """True si todos los que ya actuaron hicieron FOLD o CHECK (nadie subio)."""
        return all(
            v.action in (VillainAction.FOLD, VillainAction.CHECK, VillainAction.NONE)
            for v in self.villains
        )


class RangeTables:
    """Carga perezosa (lazy) de los JSON de rangos, cacheados en memoria."""

    def __init__(self, ranges_dir: str = RANGES_DIR):
        self.ranges_dir = ranges_dir
        self._cache: Dict[str, dict] = {}

    def _load(self, filename: str) -> dict:
        if filename not in self._cache:
            path = os.path.join(self.ranges_dir, filename)
            with open(path, "r", encoding="utf-8") as f:
                self._cache[filename] = json.load(f)
        return self._cache[filename]

    @property
    def rfi(self) -> dict:
        return self._load("rfi.json")

    @property
    def vs_raise(self) -> dict:
        return self._load("vs_raise.json")

    @property
    def call_allin(self) -> dict:
        return self._load("call_allin.json")


class DecisionEngine:
    def __init__(self):
        self.tables = RangeTables()

    # ---------- PREFLOP ----------

    def decide_preflop(self, ctx: HandContext) -> str:
        raiser = ctx.someone_raised()
        shover = ctx.someone_shoved()

        if shover is not None:
            return self._decide_vs_allin(ctx, shover)

        if raiser is not None:
            return self._decide_vs_raise(ctx, raiser)

        # Nadie abrio todavia -> RFI
        return self._decide_rfi(ctx)

    def _decide_rfi(self, ctx: HandContext) -> str:
        rules = self.tables.rfi.get(ctx.hero_position)
        if rules is None:
            return f"[PREFLOP] Sin tabla RFI para posicion {ctx.hero_position} -> ACCION RECOMENDADA: [Fold por defecto]"

        if hand_in_range(ctx.hero_cards, rules):
            return (f"[PREFLOP] - Hero en {ctx.hero_position} con [{ctx.hero_cards}] - "
                     f"Nadie abrio -> ACCION RECOMENDADA: [Open-Raise 2.5bb]")
        return (f"[PREFLOP] - Hero en {ctx.hero_position} con [{ctx.hero_cards}] - "
                 f"Nadie abrio -> ACCION RECOMENDADA: [Fold]")

    def _decide_vs_raise(self, ctx: HandContext, raiser: VillainState) -> str:
        pos_table = self.tables.vs_raise.get(ctx.hero_position, {})
        key = f"vs_{raiser.position}"
        rules = pos_table.get(key)

        if rules is None:
            return (f"[PREFLOP] - Villano en {raiser.position} AUMENTA a {raiser.amount:.2f} - "
                     f"Sin tabla para {ctx.hero_position} {key} -> ACCION RECOMENDADA: [Fold por defecto]")

        if hand_in_range(ctx.hero_cards, rules.get("3bet", [])):
            action = "3-Bet a ~9bb"
        elif hand_in_range(ctx.hero_cards, rules.get("call", [])):
            action = "Call"
        else:
            action = "Fold"

        return (f"[PREFLOP] - Hero en {ctx.hero_position} con [{ctx.hero_cards}] - "
                 f"Villano en {raiser.position} AUMENTA a {raiser.amount:.2f} -> "
                 f"ACCION RECOMENDADA: [{action}]")

    def _decide_vs_allin(self, ctx: HandContext, shover: VillainState) -> str:
        rules = self.tables.call_allin.get(ctx.hero_position)
        equity_req = pot_odds_percent(ctx.pot, ctx.to_call)

        in_range = rules is not None and hand_in_range(ctx.hero_cards, rules)
        action = "Call" if in_range else "Fold"

        return (f"[PREFLOP] - Villano en {shover.position} va ALL-IN ({shover.amount:.2f}) - "
                 f"Equity minima requerida: {equity_req}% -> "
                 f"ACCION RECOMENDADA: [{action}]")

    # ---------- POSTFLOP (simplificado, ampliable) ----------

# ---------- POSTFLOP INTELIGENTE ----------

    def decide_postflop(self, ctx: HandContext) -> str:
        street_name = ctx.street.name
        shover = ctx.someone_shoved()
        raiser = ctx.someone_raised()

        # 1. Si hay un All-In, calculamos estrictamente si las odds justifican pagar
        if shover is not None:
            equity_req = pot_odds_percent(ctx.pot, ctx.to_call)
            return (f"[{street_name}] - Villano en {shover.position} ALL-IN (Pozo: {ctx.pot:.2f} | Pagar: {ctx.to_call:.2f}) - "
                    f"Equity minima requerida: {equity_req}% -> "
                    f"ACCION RECOMENDADA: [Calcular Outs y comparar con {equity_req}% -> Call o Fold]")

        # 2. Si un villano apuesta o sube (Bet/Raise)
        if raiser is not None:
            equity_req = pot_odds_percent(ctx.pot, ctx.to_call)
            return (f"[{street_name}] - Villano en {raiser.position} AUMENTA a {raiser.amount:.2f} (Pagar: {ctx.to_call:.2f}) - "
                    f"Equity requerida: {equity_req}% -> "
                    f"ACCION RECOMENDADA: [Evaluar fuerza de mano o draw (outs) vs apuesta -> Call / Raise / Fold]")

        # 3. Si todos pasan (Check / Pasividad)
        if ctx.everyone_else_passive():
            # Evaluamos la calle para ajustar la estrategia de apuesta de continuación (C-Bet)
            if street_name == "FLOP":
                return (f"[{street_name}] - Accion en flop (Board: {len(ctx.board)} cartas) -> "
                        f"ACCION RECOMENDADA: [C-Bet 33% a 50% del pozo con aire con equity o manos hechas]")
            elif street_name in ("TURN", "RIVER"):
                return (f"[{street_name}] - Accion pasiva -> "
                        f"ACCION RECOMENDADA: [Apostar por valor con mano fuerte o Check para control de bote]")

        return f"[{street_name}] - Analizando estructura del board y acciones -> ACCION RECOMENDADA: [Check / Evaluar textura]"

    # ---------- ENTRY POINT ----------

    def decide(self, ctx: HandContext) -> str:
        if ctx.street == Street.PREFLOP:
            return self.decide_preflop(ctx)
        return self.decide_postflop(ctx)
