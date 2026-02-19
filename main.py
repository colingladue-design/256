"""
256 — The Dice Game
===================
Run with:  python main.py

Both players are human by default. To attach an ML agent later:

    from agents.base import Agent
    class MyBot(Agent):
        def get_action(self, state, valid_actions):
            ...

    from gui.renderer import GameGUI
    GameGUI(agents={1: MyBot()}).run()
"""

from gui.renderer import GameGUI

if __name__ == "__main__":
    GameGUI().run()
