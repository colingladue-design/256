import random
from typing import Dict, Any, List

from game.state import GameState, Phase, ScoringCombo
from game.scoring import find_valid_combos


# Score required to trigger end-of-game
WIN_THRESHOLD = 256


class Game:
    """
    Core game engine. Owns and mutates GameState in response to actions.

    Designed for ML compatibility:
      - get_valid_actions() returns a list of dicts describing legal moves
      - apply_action(action)  executes a move and advances the state
      - The GUI (or an ML agent) never needs to touch GameState directly

    Action formats:
      {"type": "roll"}
      {"type": "select", "combo_index": int}
      {"type": "bank"}
      {"type": "roll_again"}
    """

    def __init__(self, num_players: int = 2, seed: int = None):
        self._rng = random.Random(seed)   # seeded RNG makes replays / ML training reproducible
        self.state = GameState(
            dice=[0] * 6,
            available=[True] * 6,
            scores=[0] * num_players,
            turn_score=0,
            current_player=0,
            phase=Phase.ROLLING,
            valid_combos=[],
            in_rebuttal=False,
            trigger_score=None,
            winner=None,
        )

    # ── Public API ─────────────────────────────────────────────────────────────

    def get_valid_actions(self) -> List[Dict[str, Any]]:
        """
        Return all legal actions for the current state.
        This is the method an ML agent will call to build its action space.
        """
        phase = self.state.phase
        if phase == Phase.ROLLING:
            return [{"type": "roll"}]
        if phase == Phase.SELECTING:
            return [{"type": "select", "combo_index": i}
                    for i in range(len(self.state.valid_combos))]
        if phase == Phase.DECIDING:
            return [{"type": "bank"}, {"type": "roll_again"}]
        return []   # GAME_OVER

    def apply_action(self, action: Dict[str, Any]) -> GameState:
        """Dispatch an action and return the updated state."""
        t = action["type"]
        if t == "roll":
            return self._roll()
        if t == "select":
            return self._select_combo(action["combo_index"])
        if t == "bank":
            return self._bank_action()
        if t == "roll_again":
            return self._roll_again()
        raise ValueError(f"Unknown action type: {t!r}")

    # ── State transitions ──────────────────────────────────────────────────────

    def _roll(self) -> GameState:
        assert self.state.phase == Phase.ROLLING, "Can only roll during ROLLING phase"

        for i in range(6):
            if self.state.available[i]:
                self.state.dice[i] = self._rng.randint(1, 6)

        combos = find_valid_combos(self.state.dice, self.state.available)

        if not combos:
            # BUST — no valid scoring options
            self.state.turn_score = 0
            self._handle_bust()
        else:
            self.state.valid_combos = combos
            self.state.phase = Phase.SELECTING

        return self.state

    def _select_combo(self, combo_index: int) -> GameState:
        assert self.state.phase == Phase.SELECTING
        assert 0 <= combo_index < len(self.state.valid_combos)

        combo: ScoringCombo = self.state.valid_combos[combo_index]
        self.state.turn_score += combo.points
        self.state.valid_combos = []

        # Remove scored dice from play
        for i in combo.dice_indices:
            self.state.available[i] = False

        # Instant win: true six-of-a-kind, no rebuttal
        if combo.instant_win:
            self.state.scores[self.state.current_player] += self.state.turn_score
            self.state.winner = self.state.current_player
            self.state.phase = Phase.GAME_OVER
            return self.state

        all_used = not any(self.state.available)

        if all_used:
            if self.state.in_rebuttal:
                # In rebuttal: reset dice so player can keep rolling if they choose
                self.state.available = [True] * 6
                self.state.dice = [0] * 6
                self.state.phase = Phase.DECIDING
            else:
                # Normal turn: all 6 dice used → auto-bank and end turn
                self._apply_bank()
        else:
            self.state.phase = Phase.DECIDING

        return self.state

    def _bank_action(self) -> GameState:
        assert self.state.phase == Phase.DECIDING
        self._apply_bank()
        return self.state

    def _roll_again(self) -> GameState:
        assert self.state.phase == Phase.DECIDING
        self.state.phase = Phase.ROLLING
        return self.state

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _apply_bank(self):
        """
        Add turn_score to the current player's total and handle end-of-turn logic.
        This is where win conditions and rebuttal triggering live.
        """
        player = self.state.current_player
        new_total = self.state.scores[player] + self.state.turn_score
        self.state.scores[player] = new_total
        self.state.turn_score = 0

        if self.state.in_rebuttal:
            # Rebuttal turn ended — must STRICTLY beat trigger score to win
            if new_total > self.state.trigger_score:
                self.state.winner = player
            else:
                self.state.winner = 1 - player   # triggering player wins ties
            self.state.phase = Phase.GAME_OVER
            return

        if new_total >= WIN_THRESHOLD:
            # This player reached 256 — give the other player a rebuttal turn
            self.state.trigger_score = new_total
            self._advance_to_next_player()
            self.state.in_rebuttal = True
        else:
            self._advance_to_next_player()

    def _handle_bust(self):
        """
        A bust during rebuttal immediately ends the game (triggering player wins).
        A normal bust just ends the turn.
        """
        if self.state.in_rebuttal:
            self.state.winner = 1 - self.state.current_player
            self.state.phase = Phase.GAME_OVER
        else:
            self._advance_to_next_player()

    def _advance_to_next_player(self):
        """Reset per-turn state and switch to the other player."""
        self.state.current_player = 1 - self.state.current_player
        self.state.available = [True] * 6
        self.state.dice = [0] * 6
        self.state.turn_score = 0
        self.state.phase = Phase.ROLLING
