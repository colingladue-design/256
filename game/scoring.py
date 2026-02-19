from collections import Counter
from typing import List

from game.state import ScoringCombo


# Points for groups of N matching dice
_GROUP_POINTS = {2: 1, 3: 4, 4: 16, 5: 64, 6: 256}
_GROUP_NAMES  = {2: "Pair", 3: "Triple", 4: "Quad", 5: "Five of a kind", 6: "Six of a kind"}


def find_valid_combos(dice: List[int], available: List[bool]) -> List[ScoringCombo]:
    """
    Return every distinct scoring combination available from the current dice.

    Rules encoded here:
      - Pair / Triple / Quad / Five-of-a-kind / Six-of-a-kind  (N matching dice)
      - True six-of-a-kind (all 6 identical)                   → instant_win = True
      - "256" (one 2, one 5, one 6)                            → counts as triple = 4 pts
      - "256256" (two 2s, two 5s, two 6s filling all 6 dice)   → counts as six-match = 256 pts,
                                                                   but NOT instant win (rebuttal applies)

    The player must choose exactly one combo from this list.
    """
    avail_indices = [i for i in range(6) if available[i]]
    counts = Counter(dice[i] for i in avail_indices)
    combos: List[ScoringCombo] = []

    # ── Special: 256256 ───────────────────────────────────────────────────────
    # Two each of 2, 5, 6 must account for ALL 6 dice (because 2+2+2=6).
    # Since counts only covers available dice, this condition is sufficient.
    if counts.get(2, 0) >= 2 and counts.get(5, 0) >= 2 and counts.get(6, 0) >= 2:
        idx_2 = [i for i in avail_indices if dice[i] == 2][:2]
        idx_5 = [i for i in avail_indices if dice[i] == 5][:2]
        idx_6 = [i for i in avail_indices if dice[i] == 6][:2]
        combos.append(ScoringCombo(
            dice_indices=idx_2 + idx_5 + idx_6,
            description="256 256 (six-match, rebuttal applies)",
            points=256,
            instant_win=False,
        ))

    # ── Regular groups ────────────────────────────────────────────────────────
    for face in range(1, 7):
        count = counts.get(face, 0)
        if count < 2:
            continue
        indices = [i for i in avail_indices if dice[i] == face]
        for size in range(2, count + 1):
            combos.append(ScoringCombo(
                dice_indices=indices[:size],
                description=f"{_GROUP_NAMES[size]} of {face}s",
                points=_GROUP_POINTS[size],
                instant_win=(size == 6),   # only true six-of-a-kind is instant win
            ))

    # ── Special: 256 (one of each 2, 5, 6) ───────────────────────────────────
    # Offered even when individual pairs/triples are also available.
    if counts.get(2, 0) >= 1 and counts.get(5, 0) >= 1 and counts.get(6, 0) >= 1:
        idx_2 = next(i for i in avail_indices if dice[i] == 2)
        idx_5 = next(i for i in avail_indices if dice[i] == 5)
        idx_6 = next(i for i in avail_indices if dice[i] == 6)
        combos.append(ScoringCombo(
            dice_indices=[idx_2, idx_5, idx_6],
            description="256  (special triple = 4 pts)",
            points=4,
            instant_win=False,
        ))

    return combos
