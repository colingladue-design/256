from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


class Phase(Enum):
    """
    The phase tells agents (human or ML) what kind of action is expected next.

    ROLLING   - current player must roll the available dice
    SELECTING - current player must pick one scoring combo from valid_combos
    DECIDING  - current player must choose to bank or roll again
    GAME_OVER - a winner has been determined
    """
    ROLLING = auto()
    SELECTING = auto()
    DECIDING = auto()
    GAME_OVER = auto()


@dataclass
class ScoringCombo:
    """
    A single valid scoring option derived from the current dice roll.

    dice_indices : which of the 6 dice (0-5) are consumed by this combo
    description  : human-readable label shown in the GUI
    points       : score value of this combo
    instant_win  : True only for a true six-of-a-kind (no rebuttal)
    """
    dice_indices: List[int]
    description: str
    points: int
    instant_win: bool = False


@dataclass
class GameState:
    """
    Complete snapshot of the game at any point in time.

    This is intentionally flat and serialisation-friendly so that an ML agent
    can consume it directly (e.g. convert to a numpy vector).

    dice         : current face values for all 6 dice (0 = not yet rolled / used this turn)
    available    : which dice are still in play for this turn
    scores       : cumulative total score per player  [p0, p1]
    turn_score   : points accumulated during the current turn (not yet banked)
    current_player : index of the player whose turn it is (0 or 1)
    phase        : what action is expected next (see Phase enum)
    valid_combos : non-empty only during SELECTING phase
    in_rebuttal  : True while the non-triggering player is taking their rebuttal turn
    trigger_score: the score that must be beaten to win during rebuttal
    winner       : set to winning player index when phase == GAME_OVER
    """
    dice: List[int]
    available: List[bool]
    scores: List[int]
    turn_score: int
    current_player: int
    phase: Phase
    valid_combos: List[ScoringCombo]
    in_rebuttal: bool
    trigger_score: Optional[int]
    winner: Optional[int]
