from abc import ABC, abstractmethod
from typing import Dict, Any, List

from game.state import GameState


class Agent(ABC):
    """
    Abstract base class for all players — human or ML.

    The game engine does not know or care whether it's talking to a human
    clicking a mouse or a neural network computing a policy.  Both implement
    this interface.

    get_action() receives:
      state        : full GameState snapshot (read-only from agent's perspective)
      valid_actions: list of action dicts from Game.get_valid_actions()

    get_action() must return one of the dicts from valid_actions unchanged,
    or a new dict with the same structure.
    """

    @abstractmethod
    def get_action(
        self,
        state: GameState,
        valid_actions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        ...


class HumanAgent(Agent):
    """
    Placeholder agent for a human player.

    The GUI drives human input directly, so this class is a no-op stub.
    When the GUI detects the current player has no assigned agent (or has a
    HumanAgent), it waits for mouse/keyboard input instead of auto-acting.
    """

    def get_action(self, state: GameState, valid_actions):
        # Human decisions come from the GUI event loop, not from here.
        raise NotImplementedError("HumanAgent is driven by the GUI, not called directly.")
