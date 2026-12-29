"""Exercise facing-relative Triangle inputs through the native parser."""
from pathlib import Path
import shutil
import tempfile

import test_routes as tr


ROUTES = (
    ("y", 210), ("Ry", 211), ("Ly", 212), ("DRy", 213), ("DLy", 214),
    ("ULy", 219), ("Uy", 216), ("URy", 217), ("Dy", 410),
)
GAP = 66


def verify(game, slug, side):
    mirror = str.maketrans("RL", "LR") if side == 2 else {}
    presses = [(5 + i*GAP, keys.translate(mirror)) for i, (keys, _) in enumerate(ROUTES)]
    original = tr.CLOCK
    # Restore the dummy between trials. The attacker must recover unaided.
    tr.CLOCK += f"""
[State -2, Reset defender between trials]
type = SelfState
trigger1 = var(17) > 0 && var(17) % {GAP} = 1 && movetype = H
value = 0
ctrl = 1

[State -2, Reset distance]
type = PosSet
trigger1 = var(17) % {GAP} < 4
x = ifelse(teamside = 1, -95, 95)
y = 0
"""
    try:
        rows, _ = tr.play(game, slug, presses, side=side, distance=190, ticks=30+len(ROUTES)*GAP)
    finally:
        tr.CLOCK = original
    for i, (keys, expected) in enumerate(ROUTES):
        attempt = rows[30+i*GAP:30+(i+1)*GAP]
        moves = {r[0] for r in attempt if 200 <= r[0] <= 640}
        hits = [r[9] for p,r in zip(attempt,attempt[1:]) if r[6] < p[6]]
        print(keys, moves, hits, flush=True)
        assert moves == {expected} and hits == [expected], (slug, side, keys, moves, hits)
        assert attempt[-1][3] and attempt[-1][1] == 0


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="pain-direction-") as directory:
        game = Path(directory) / "ikemen"
        shutil.copytree(tr.ENGINE, game)
        for side in (1, 2):
            for fighter in ("vegeta", "teen_gohan"):
                verify(game, fighter, side)
