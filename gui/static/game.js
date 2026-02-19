'use strict';

// ── Constants ──────────────────────────────────────────────────────────────────
const PLAYER_NAMES = ['Player 1', 'Player 2'];

// Pip CSS class lists per face value (classes defined in style.css)
const PIP_LAYOUT = {
  1: ['c'],
  2: ['tr', 'bl'],
  3: ['tr', 'c',  'bl'],
  4: ['tl', 'tr', 'bl', 'br'],
  5: ['tl', 'tr', 'c',  'bl', 'br'],
  6: ['tl', 'tr', 'ml', 'mr', 'bl', 'br'],
};

// ── API helpers ────────────────────────────────────────────────────────────────

async function fetchState() {
  const res = await fetch('/api/state');
  return res.json();
}

async function sendAction(action) {
  const res = await fetch('/api/action', {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(action),
  });
  const state = await res.json();
  render(state);
}

// ── Main render ────────────────────────────────────────────────────────────────

function render(s) {
  renderPanels(s);
  renderStatusBar(s);
  renderDice(s);
  renderCombos(s);
  renderActions(s);
  renderGameOver(s);
  handleEvent(s.event);
}

// ── Player panels ──────────────────────────────────────────────────────────────

function renderPanels(s) {
  for (let p = 0; p < 2; p++) {
    const panel   = document.getElementById(`panel-${p}`);
    const scoreEl = document.getElementById(`score-${p}`);
    const badge   = document.getElementById(`rebuttal-${p}`);
    const isActive = (s.current_player === p && s.phase !== 'GAME_OVER');

    panel.classList.toggle('active', isActive);
    scoreEl.textContent = s.scores[p];

    if (s.in_rebuttal && s.current_player === p) {
      badge.textContent = `⚔ REBUTTAL · need > ${s.trigger_score}`;
    } else {
      badge.textContent = '';
    }
  }
}

// ── Status bar ─────────────────────────────────────────────────────────────────

function renderStatusBar(s) {
  const header    = document.getElementById('turn-header');
  const turnScore = document.getElementById('turn-score');

  if (s.phase === 'GAME_OVER') {
    header.textContent    = '';
    turnScore.textContent = '';
    return;
  }

  const name = PLAYER_NAMES[s.current_player];
  header.textContent    = s.in_rebuttal ? `${name} — Rebuttal Turn` : `${name}'s Turn`;
  turnScore.textContent = s.turn_score > 0 ? `Turn score: ${s.turn_score}` : '';
}

// ── Dice ───────────────────────────────────────────────────────────────────────

function renderDice(s) {
  const container = document.getElementById('dice-container');
  container.innerHTML = '';

  for (let i = 0; i < 6; i++) {
    const value     = s.dice[i];
    const available = s.available[i];
    const die       = document.createElement('div');
    die.className   = `die${available ? '' : ' used'}`;

    if (value > 0 && PIP_LAYOUT[value]) {
      PIP_LAYOUT[value].forEach(pos => {
        const pip     = document.createElement('div');
        pip.className = `pip pip-${pos}`;
        die.appendChild(pip);
      });
    }

    container.appendChild(die);
  }
}

// ── Combo buttons ──────────────────────────────────────────────────────────────

function renderCombos(s) {
  const label     = document.getElementById('combos-label');
  const container = document.getElementById('combos-container');
  container.innerHTML = '';

  if (s.phase !== 'SELECTING' || s.valid_combos.length === 0) {
    label.textContent = '';
    return;
  }

  label.textContent = 'Choose a scoring combo:';

  s.valid_combos.forEach((combo, i) => {
    const btn = document.createElement('button');
    btn.className   = 'btn-combo';
    btn.textContent = `${combo.description}  ·  +${combo.points} pts`;
    btn.onclick     = () => sendAction({ type: 'select', combo_index: i });
    container.appendChild(btn);
  });
}

// ── Action buttons (Roll / Bank / Roll Again) ──────────────────────────────────

function renderActions(s) {
  const container = document.getElementById('actions-container');
  container.innerHTML = '';

  if (s.phase === 'ROLLING') {
    const btn = document.createElement('button');
    btn.className   = 'btn-roll';
    btn.textContent = 'Roll Dice';
    btn.onclick     = () => sendAction({ type: 'roll' });
    container.appendChild(btn);
  }

  if (s.phase === 'DECIDING') {
    const bank = document.createElement('button');
    bank.className   = 'btn-bank';
    bank.textContent = `Bank  (${s.scores[s.current_player] + s.turn_score} pts)`;
    bank.onclick     = () => sendAction({ type: 'bank' });

    const roll = document.createElement('button');
    roll.className   = 'btn-roll-again';
    roll.textContent = 'Roll Again';
    roll.onclick     = () => sendAction({ type: 'roll_again' });

    container.appendChild(bank);
    container.appendChild(roll);
  }
}

// ── Game-over overlay ──────────────────────────────────────────────────────────

function renderGameOver(s) {
  const overlay = document.getElementById('game-over-overlay');
  if (s.phase !== 'GAME_OVER') {
    overlay.classList.add('hidden');
    return;
  }

  overlay.classList.remove('hidden');

  const winnerEl = document.getElementById('winner-text');
  const scoresEl = document.getElementById('final-scores');

  if (s.winner !== null) {
    winnerEl.textContent = `${PLAYER_NAMES[s.winner]} wins!`;
  } else {
    winnerEl.textContent = "It's a draw!";
  }

  scoresEl.innerHTML = `
    ${PLAYER_NAMES[0]}: ${s.scores[0]} pts<br>
    ${PLAYER_NAMES[1]}: ${s.scores[1]} pts
  `;
}

// ── Toast notifications ────────────────────────────────────────────────────────

function handleEvent(event) {
  const toast = document.getElementById('toast');
  if (!event) {
    toast.textContent = '';
    toast.classList.remove('show');
    return;
  }

  const messages = {
    bust:           'BUST! No valid combos.',
    rebuttal_start: '⚔ Rebuttal! Beat that score to win.',
  };

  toast.textContent = messages[event] || '';
  // Restart animation by removing and re-adding the class
  toast.classList.remove('show');
  void toast.offsetWidth;   // force reflow
  toast.classList.add('show');
}

// ── Boot ───────────────────────────────────────────────────────────────────────

fetchState().then(render);
