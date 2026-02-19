"""
256 — The Dice Game
===================
Run:   python main.py
Then open http://localhost:5000 in any browser (Safari on iPhone works great).

To attach an ML agent later, pass it into the Flask app's game instance:

    from gui.web import game
    from agents.base import Agent

    class MyBot(Agent):
        def get_action(self, state, valid_actions):
            ...

    # Swap player 1 out for the bot via the engine's agent dict (coming soon)
"""

from gui.web import run

if __name__ == "__main__":
    print("Starting 256 — The Dice Game")
    print("Open http://localhost:5000 in your browser")
    print("Press Ctrl+C to quit\n")
    run(host="0.0.0.0", port=5000, debug=False)
