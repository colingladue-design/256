import sys
import pygame
from typing import Optional, Dict, Any, List

from game.engine import Game
from game.state import Phase, GameState, ScoringCombo
from agents.base import Agent, HumanAgent

# ─── Window / timing ──────────────────────────────────────────────────────────
WINDOW_W = 1000
WINDOW_H = 700
FPS      = 60
TITLE    = "256  ─  The Dice Game"

# ─── Colour palette ───────────────────────────────────────────────────────────
C_BG           = ( 25,  80,  25)
C_PANEL_BG     = ( 18,  58,  18)
C_PANEL_ACTIVE = ( 35, 115,  35)
C_PANEL_BORDER = ( 60, 145,  60)
C_DIE_CREAM    = (255, 250, 235)
C_DIE_USED     = ( 85,  85,  85)
C_DIE_PIP      = ( 30,  30,  30)
C_PIP_USED     = (135, 135, 135)
C_BTN          = ( 55, 120, 180)
C_BTN_HOV      = ( 80, 155, 215)
C_BTN_DIS      = ( 65,  65,  65)
C_BTN_COMBO    = (165,  85,  20)
C_BTN_COMBO_H  = (205, 120,  50)
C_WHITE        = (255, 255, 255)
C_GOLD         = (255, 215,   0)
C_GRAY         = (165, 165, 165)
C_RED          = (215,  50,  50)
C_GREEN_LT     = ( 90, 215,  90)
C_OVERLAY      = (  0,   0,   0, 180)   # semi-transparent

# ─── Layout constants ─────────────────────────────────────────────────────────
PANEL_W  = 175          # width of each player side-panel
GAME_X   = PANEL_W      # game area starts here
GAME_W   = WINDOW_W - 2 * PANEL_W   # 650 px
DIE_SIZE = 86
DIE_GAP  = 12
PIP_R    = 7
DIE_RAD  = 11           # border-radius for dice rectangles
BTN_RAD  = 8

# Total dice row width  = 6 * 86 + 5 * 12 = 576 px
_DICE_ROW_W  = 6 * DIE_SIZE + 5 * DIE_GAP
_DICE_ROW_X  = GAME_X + (GAME_W - _DICE_ROW_W) // 2   # centred in game area
_DICE_ROW_Y  = 155

# Pip positions per face (as fractions of DIE_SIZE)
_PIPS = {
    1: [(0.50, 0.50)],
    2: [(0.30, 0.27), (0.70, 0.73)],
    3: [(0.30, 0.27), (0.50, 0.50), (0.70, 0.73)],
    4: [(0.30, 0.27), (0.70, 0.27), (0.30, 0.73), (0.70, 0.73)],
    5: [(0.30, 0.27), (0.70, 0.27), (0.50, 0.50), (0.30, 0.73), (0.70, 0.73)],
    6: [(0.30, 0.22), (0.70, 0.22), (0.30, 0.50), (0.70, 0.50), (0.30, 0.78), (0.70, 0.78)],
}

PLAYER_NAMES = ["Player 1", "Player 2"]


class _Button:
    """Simple clickable button with hover effect."""

    def __init__(self, rect, label: str, color, hover_color,
                 disabled: bool = False, tag: Any = None):
        self.rect       = pygame.Rect(rect)
        self.label      = label
        self.color      = color
        self.hover_color = hover_color
        self.disabled   = disabled
        self.tag        = tag   # arbitrary data attached to this button

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, mouse_pos):
        if self.disabled:
            col = C_BTN_DIS
        elif self.rect.collidepoint(mouse_pos):
            col = self.hover_color
        else:
            col = self.color
        pygame.draw.rect(surface, col, self.rect, border_radius=BTN_RAD)
        pygame.draw.rect(surface, C_WHITE, self.rect, 2, border_radius=BTN_RAD)
        text = font.render(self.label, True, C_WHITE)
        surface.blit(text, text.get_rect(center=self.rect.center))

    def is_clicked(self, event: pygame.event.Event, mouse_pos) -> bool:
        return (not self.disabled
                and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(mouse_pos))


class GameGUI:
    """
    Pygame front-end for the 256 dice game.

    agents : optional dict mapping player index → Agent instance.
             If a player has no entry (or HumanAgent), the GUI waits for
             mouse input.  Passing an ML agent makes it act automatically.

    Example usage:
        gui = GameGUI()               # two human players
        gui = GameGUI({1: MyMLBot()}) # player 1 is a bot
    """

    def __init__(self, agents: Optional[Dict[int, Agent]] = None):
        pygame.init()
        self.screen  = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption(TITLE)
        self.clock   = pygame.time.Clock()

        # Fonts
        self.font_lg  = pygame.font.SysFont("segoeui", 52, bold=True)
        self.font_md  = pygame.font.SysFont("segoeui", 28, bold=True)
        self.font_sm  = pygame.font.SysFont("segoeui", 20)
        self.font_xs  = pygame.font.SysFont("segoeui", 16)

        self.agents   = agents or {}
        self.game     = Game()
        self.buttons: List[_Button] = []
        self.message  = ""        # transient status message (bust, etc.)
        self.msg_timer = 0        # frames remaining to show message
        self._rebuild_buttons()

    # ─── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        while True:
            self._maybe_agent_act()
            mouse = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                self._handle_click(event, mouse)

            self._draw(mouse)
            self.clock.tick(FPS)

    # ─── Agent auto-action ─────────────────────────────────────────────────────

    def _maybe_agent_act(self):
        """If current player is an ML agent, get and apply their action."""
        s = self.game.state
        if s.phase == Phase.GAME_OVER:
            return
        agent = self.agents.get(s.current_player)
        if agent is None or isinstance(agent, HumanAgent):
            return
        valid = self.game.get_valid_actions()
        action = agent.get_action(s, valid)
        self._apply_action(action)

    # ─── Input handling ────────────────────────────────────────────────────────

    def _handle_click(self, event: pygame.event.Event, mouse):
        for btn in self.buttons:
            if btn.is_clicked(event, mouse):
                self._apply_action(btn.tag)
                return

    def _apply_action(self, action: Dict[str, Any]):
        prev_player = self.game.state.current_player
        self.game.apply_action(action)
        self._rebuild_buttons()

        # Generate a status message for notable events
        s = self.game.state
        if s.phase == Phase.SELECTING and action.get("type") == "roll":
            if not s.valid_combos:
                pass   # engine already busted; message set below
        if s.phase == Phase.ROLLING and prev_player != s.current_player:
            # turn just changed — check if previous player busted
            pass
        if s.phase == Phase.GAME_OVER:
            self.message = ""

    # ─── Button builder ────────────────────────────────────────────────────────

    def _rebuild_buttons(self):
        """Reconstruct the button list from the current game state."""
        self.buttons.clear()
        s     = self.game.state
        phase = s.phase

        if phase == Phase.GAME_OVER:
            # "Play Again" button in centre
            cx = WINDOW_W // 2
            self.buttons.append(_Button(
                rect=(cx - 120, 520, 240, 52),
                label="Play Again",
                color=C_BTN, hover_color=C_BTN_HOV,
                tag={"type": "_restart"},
            ))
            return

        if phase == Phase.ROLLING:
            cx = GAME_X + GAME_W // 2
            self.buttons.append(_Button(
                rect=(cx - 110, 560, 220, 50),
                label="Roll Dice",
                color=C_BTN, hover_color=C_BTN_HOV,
                tag={"type": "roll"},
            ))

        elif phase == Phase.SELECTING:
            # One button per valid combo
            bx = GAME_X + 30
            bw = GAME_W - 60
            by = 285
            bh = 42
            gap = 7
            for i, combo in enumerate(s.valid_combos):
                label = f"{combo.description}   (+{combo.points} pts)"
                self.buttons.append(_Button(
                    rect=(bx, by + i * (bh + gap), bw, bh),
                    label=label,
                    color=C_BTN_COMBO, hover_color=C_BTN_COMBO_H,
                    tag={"type": "select", "combo_index": i},
                ))

        elif phase == Phase.DECIDING:
            cx    = GAME_X + GAME_W // 2
            gap   = 20
            bw    = 200
            bh    = 50
            left  = cx - bw - gap // 2
            right = cx + gap // 2
            self.buttons.append(_Button(
                rect=(left,  560, bw, bh),
                label="Bank Points",
                color=C_BTN, hover_color=C_BTN_HOV,
                tag={"type": "bank"},
            ))
            self.buttons.append(_Button(
                rect=(right, 560, bw, bh),
                label="Roll Again",
                color=C_BTN_COMBO, hover_color=C_BTN_COMBO_H,
                tag={"type": "roll_again"},
            ))

    # ─── Drawing ───────────────────────────────────────────────────────────────

    def _draw(self, mouse):
        s = self.game.state
        self.screen.fill(C_BG)

        self._draw_player_panel(0, mouse)
        self._draw_player_panel(1, mouse)
        self._draw_game_area(s, mouse)

        if s.phase == Phase.GAME_OVER:
            self._draw_game_over(s)

        for btn in self.buttons:
            btn.draw(self.screen, self.font_sm, mouse)

        pygame.display.flip()

    # ── Player side panels ──────────────────────────────────────────────────

    def _draw_player_panel(self, player: int, mouse):
        s       = self.game.state
        is_cur  = (s.current_player == player and s.phase != Phase.GAME_OVER)
        x       = 0 if player == 0 else WINDOW_W - PANEL_W
        rect    = pygame.Rect(x, 0, PANEL_W, WINDOW_H)
        bg      = C_PANEL_ACTIVE if is_cur else C_PANEL_BG
        pygame.draw.rect(self.screen, bg, rect)
        pygame.draw.rect(self.screen, C_PANEL_BORDER, rect, 2)

        # Player name
        name_surf = self.font_md.render(PLAYER_NAMES[player], True,
                                        C_GOLD if is_cur else C_WHITE)
        self.screen.blit(name_surf, name_surf.get_rect(centerx=x + PANEL_W // 2, top=30))

        # Total score (large)
        score_surf = self.font_lg.render(str(s.scores[player]), True, C_WHITE)
        self.screen.blit(score_surf, score_surf.get_rect(centerx=x + PANEL_W // 2, top=80))

        # "pts" label
        pts_surf = self.font_xs.render("points", True, C_GRAY)
        self.screen.blit(pts_surf, pts_surf.get_rect(centerx=x + PANEL_W // 2, top=142))

        # Rebuttal badge
        if s.in_rebuttal and s.current_player == player:
            badge = self.font_xs.render("⚔  REBUTTAL", True, C_RED)
            self.screen.blit(badge, badge.get_rect(centerx=x + PANEL_W // 2, top=175))
            if s.trigger_score is not None:
                need = self.font_xs.render(f"need > {s.trigger_score}", True, C_RED)
                self.screen.blit(need, need.get_rect(centerx=x + PANEL_W // 2, top=198))

        # Active-turn arrow
        if is_cur:
            arrow_x = (PANEL_W - 8) if player == 0 else (WINDOW_W - PANEL_W + 2)
            arrow_y = WINDOW_H // 2
            pts_list = [(arrow_x, arrow_y - 14),
                        (arrow_x + (14 if player == 0 else -14), arrow_y),
                        (arrow_x, arrow_y + 14)]
            pygame.draw.polygon(self.screen, C_GOLD, pts_list)

    # ── Central game area ───────────────────────────────────────────────────

    def _draw_game_area(self, s: GameState, mouse):
        # Turn / phase header
        if s.phase != Phase.GAME_OVER:
            if s.in_rebuttal:
                header = f"{PLAYER_NAMES[s.current_player]}  —  REBUTTAL TURN"
                col    = C_RED
            else:
                header = f"{PLAYER_NAMES[s.current_player]}'s turn"
                col    = C_GOLD
            surf = self.font_md.render(header, True, col)
            self.screen.blit(surf, surf.get_rect(centerx=GAME_X + GAME_W // 2, top=25))

        # Turn score
        if s.phase not in (Phase.GAME_OVER,):
            ts_surf = self.font_sm.render(f"Turn score:  {s.turn_score}", True, C_WHITE)
            self.screen.blit(ts_surf, ts_surf.get_rect(centerx=GAME_X + GAME_W // 2, top=80))

        # Dice
        self._draw_dice(s)

        # Phase-specific labels
        if s.phase == Phase.SELECTING:
            lbl = self.font_sm.render("Choose a scoring combination:", True, C_WHITE)
            self.screen.blit(lbl, lbl.get_rect(centerx=GAME_X + GAME_W // 2, top=258))

        elif s.phase == Phase.DECIDING:
            lbl = self.font_sm.render("Bank your points or roll again?", True, C_WHITE)
            self.screen.blit(lbl, lbl.get_rect(centerx=GAME_X + GAME_W // 2, top=520))

        elif s.phase == Phase.ROLLING:
            lbl = self.font_sm.render("Press Roll Dice to roll.", True, C_GRAY)
            self.screen.blit(lbl, lbl.get_rect(centerx=GAME_X + GAME_W // 2, top=520))

        # Bust notice (last message)
        if self.message:
            msg_surf = self.font_md.render(self.message, True, C_RED)
            self.screen.blit(msg_surf, msg_surf.get_rect(
                centerx=GAME_X + GAME_W // 2, top=110))

    # ── Dice row ────────────────────────────────────────────────────────────

    def _draw_dice(self, s: GameState):
        for i in range(6):
            dx = _DICE_ROW_X + i * (DIE_SIZE + DIE_GAP)
            dy = _DICE_ROW_Y
            self._draw_die(dx, dy, s.dice[i], s.available[i])

    def _draw_die(self, x: int, y: int, value: int, available: bool):
        rect = pygame.Rect(x, y, DIE_SIZE, DIE_SIZE)
        bg   = C_DIE_CREAM if available else C_DIE_USED
        pygame.draw.rect(self.screen, bg, rect, border_radius=DIE_RAD)
        pygame.draw.rect(self.screen, C_DIE_PIP if available else C_PIP_USED,
                         rect, 2, border_radius=DIE_RAD)

        if value in _PIPS:
            pip_col = C_DIE_PIP if available else C_PIP_USED
            for fx, fy in _PIPS[value]:
                px = x + int(fx * DIE_SIZE)
                py = y + int(fy * DIE_SIZE)
                pygame.draw.circle(self.screen, pip_col, (px, py), PIP_R)

    # ── Game over overlay ───────────────────────────────────────────────────

    def _draw_game_over(self, s: GameState):
        # Dark overlay
        overlay = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        cx = WINDOW_W // 2
        if s.winner is not None:
            win_txt = f"{PLAYER_NAMES[s.winner]}  Wins!"
            score_l = f"{PLAYER_NAMES[0]}: {s.scores[0]}"
            score_r = f"{PLAYER_NAMES[1]}: {s.scores[1]}"
        else:
            win_txt = "It's a Draw!"
            score_l = score_r = ""

        w_surf = self.font_lg.render(win_txt, True, C_GOLD)
        self.screen.blit(w_surf, w_surf.get_rect(centerx=cx, top=240))

        s0 = self.font_md.render(score_l, True, C_WHITE)
        s1 = self.font_md.render(score_r, True, C_WHITE)
        self.screen.blit(s0, s0.get_rect(centerx=cx, top=320))
        self.screen.blit(s1, s1.get_rect(centerx=cx, top=360))

    # ─── Restart ───────────────────────────────────────────────────────────────

    def _apply_action(self, action: Dict[str, Any]):
        """Intercept _restart before handing off to the engine."""
        if action.get("type") == "_restart":
            self.game    = Game()
            self.message = ""
            self._rebuild_buttons()
            return

        prev_player  = self.game.state.current_player
        prev_phase   = self.game.state.phase
        self.game.apply_action(action)
        s = self.game.state

        # Set a bust message when turn flips after a roll with no combos
        if (prev_phase == Phase.ROLLING
                and s.phase in (Phase.ROLLING, Phase.GAME_OVER)
                and (s.current_player != prev_player or s.phase == Phase.GAME_OVER)):
            # If we went straight from ROLLING to the next player (or game over),
            # the previous player busted
            if s.phase != Phase.GAME_OVER:
                self.message = f"{PLAYER_NAMES[prev_player]} busted!"
            elif s.winner == (1 - prev_player):
                self.message = f"{PLAYER_NAMES[prev_player]} busted — rebuttal failed!"
        else:
            self.message = ""

        self._rebuild_buttons()
