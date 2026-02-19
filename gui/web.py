import os
from flask import Flask, jsonify, request, render_template

from game.engine import Game
from game.state import GameState, Phase

# Point Flask at the templates/ and static/ folders that live next to this file
_HERE         = os.path.dirname(__file__)
template_dir  = os.path.join(_HERE, "templates")
static_dir    = os.path.join(_HERE, "static")

app  = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
game = Game()

# Last notable event so the frontend can animate/notify without extra polling
_last_event: str | None = None


# ─── Serialisation ─────────────────────────────────────────────────────────────

def _serialize(s: GameState, event: str | None = None) -> dict:
    return {
        "dice":           s.dice,
        "available":      s.available,
        "scores":         s.scores,
        "turn_score":     s.turn_score,
        "current_player": s.current_player,
        "phase":          s.phase.name,          # e.g. "ROLLING", "SELECTING" …
        "valid_combos": [
            {
                "dice_indices": c.dice_indices,
                "description":  c.description,
                "points":       c.points,
                "instant_win":  c.instant_win,
            }
            for c in s.valid_combos
        ],
        "in_rebuttal":    s.in_rebuttal,
        "trigger_score":  s.trigger_score,
        "winner":         s.winner,
        "event":          event,   # "bust" | "rebuttal_start" | None
    }


# ─── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def api_state():
    return jsonify(_serialize(game.state))


@app.route("/api/action", methods=["POST"])
def api_action():
    global game, _last_event

    action = request.get_json(force=True)

    if action.get("type") == "_restart":
        game        = Game()
        _last_event = None
        return jsonify(_serialize(game.state))

    prev_player     = game.state.current_player
    prev_phase      = game.state.phase
    prev_in_rebuttal = game.state.in_rebuttal

    game.apply_action(action)
    s = game.state

    # Detect bust: came from ROLLING, turn changed (or game over) without SELECTING
    bust = (
        prev_phase == Phase.ROLLING
        and (s.current_player != prev_player or s.phase == Phase.GAME_OVER)
    )

    # Detect rebuttal just starting
    rebuttal_start = (not prev_in_rebuttal and s.in_rebuttal)

    _last_event = "bust" if bust else ("rebuttal_start" if rebuttal_start else None)

    return jsonify(_serialize(s, _last_event))


# ─── Entry point ───────────────────────────────────────────────────────────────

def run(host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
    """Start the Flask dev server."""
    app.run(host=host, port=port, debug=debug)
