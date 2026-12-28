"""Play deterministic routes through the native IKEMEN command parser on macOS."""
from itertools import groupby
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ENGINE = Path(__file__).resolve().parents[1] / "ikemen"
STAGE = Path("stages/rocky_wasteland.def")
LUA = Path("external/script/global.lua")
# Align both fighters to the first actionable tick. AssertInput feeds the next tick.
CLOCK = """
[State -2, Route clock]
type = VarAdd
trigger1 = roundstate = 2 && (var(17) > 0 || ctrl)
v = 17
value = 1
ignorehitpause = 1
"""
TRACE = """
    if roundstate() == 2 then
        routeTick = (routeTick or 0) + 1
        local out = assert(io.open("route.txt", "a"))
        for _, side in ipairs({ATTACKER, DEFENDER}) do
            player(side)
            out:write(string.format("%d %d %d %d ", stateno(), posY(), life(), boolToInt(ctrl())))
        end
        out:write("\\n")
        out:close()
        if routeTick >= 145 then os.exit() end
    end
"""


def add_inputs(game, slug, presses):
    relative = Path("chars") / slug / (slug + ".cns")
    script = (ENGINE / relative).read_text()
    controllers = [CLOCK]
    for tick, buttons in presses:
        controllers.append(f"""
[State -2, Test input]
type = AssertInput
trigger1 = var(17) = {tick}
flag = {buttons[0]}
ignorehitpause = 1
""")
        if len(buttons) == 2:
            controllers.append(f"flag2 = {buttons[1]}\n")
    marker = "\n[Statedef -2]\n"
    assert script.count(marker) == 1
    (game / relative).write_text(script.replace(marker, marker + "".join(controllers)))


def play(game, slug, presses, *, side=1, guard=False, distance=240, corner=False):
    opponent = "vegeta" if slug.startswith("teen_gohan") else "teen_gohan"
    if slug.endswith("_ssj"):
        opponent += "_ssj"
    add_inputs(game, slug, presses)
    add_inputs(game, opponent, [("[2, 130]", "w")] if guard else [])
    p1, p2 = (slug, opponent) if side == 1 else (opponent, slug)
    left = -distance // 2
    if corner:
        left = 945 - distance if side == 1 else -945
    stage = (ENGINE / STAGE).read_text()
    for number, position in enumerate([left, left + distance], 1):
        stage = re.sub(f"p{number}startx = .*", f"p{number}startx = {position}", stage)
    (game / STAGE).write_text(stage)
    trace = TRACE.replace("ATTACKER", str(side)).replace("DEFENDER", str(3 - side))
    lua = (ENGINE / LUA).read_text()
    (game / LUA).write_text(lua.replace("function loop()", "function loop()\n" + trace))
    log = game / "Ikemen.log"
    log.write_text("")
    output = game / "route.txt"
    output.write_text("")
    subprocess.run([
        "./Ikemen_GO_MacOS", "-p1", p1, "-p2", p2, "-s", str(STAGE),
        "-p1.power", "1500", "-p2.power", "1500", "-nosound",
    ], cwd=game, timeout=45, check=True)
    assert not log.read_text().strip(), log.read_text()
    rows = [tuple(map(int, line.split())) for line in output.read_text().splitlines()]
    assert len(rows) == 145, "Incomplete native match"
    states = [key for key, _ in groupby(row[0] for row in rows)]
    print(slug, side, "guard" if guard else "open", distance, states, flush=True)
    return rows, states


def verify(game):
    # Each tick is a fresh press. SSJ on P2 uses Square during launcher hitstop.
    opening = [(5, "x"), (13, "x"), (21, "Dy")]
    for slug, side, pursuit in [
        ("teen_gohan", 1, [(32, "U"), (39, "x")]),
        ("teen_gohan_ssj", 2, [(33, "x")]),
    ]:
        inputs = opening + pursuit + [(47, "a"), (58, "y")]
        rows, states = play(game, slug, inputs, side=side, corner=side == 2)
        assert states == [0, 200, 205, 410, 605, 600, 630, 610, 52, 0]
        hits = [i for i in range(1, len(rows)) if rows[i][6] < rows[i-1][6]]
        assert len(hits) == 6 and rows[hits[-1]][4] == 772
        assert all(not row[7] for row in rows[hits[0]:hits[-1]+1])
        assert rows[hits[3]][1] < 0 and rows[hits[3]][5] < 0
        assert rows[-1][1:4] == (0, 1000, 1)

    pressure = [(5, "x"), (13, "x"), (21, "y"), (35, "y"), (50, "zx")]
    for slug, side in [("vegeta", 1), ("vegeta_ssj", 2)]:
        rows, states = play(game, slug, pressure, side=side, distance=270, corner=side == 2)
        assert states == [0, 200, 205, 210, 215, 1015, 1016, 0]
        contact = next(i for i, row in enumerate(rows) if row[0] == 1016)
        assert rows[contact][4] == 1017 and rows[contact+32][5] < 0
        assert all(not row[7] for row in rows[38:contact+32])
        assert rows[-1][3] == 1

    rows, states = play(game, "vegeta", [(5, "x"), (13, "x"), (20, "y"), (30, "y"), (40, "x")], guard=True)
    assert states == [0, 200, 205, 210, 215, 0]
    assert any(row[0] == 215 and row[7] for row in rows)
    assert not any(row[4] >= 5000 for row in rows)
    for guard, distance in [(True, 200), (False, 650)]:
        rows, states = play(game, "teen_gohan", [(5, "Dy"), (14, "U")], guard=guard, distance=distance)
        assert 410 in states and 605 not in states and 755 not in states
        assert rows[-1][6] == (996 if guard else 1000)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="pain-routes-") as directory:
        copy = Path(directory) / "ikemen"
        shutil.copytree(ENGINE, copy)
        verify(copy)
    print("Seven native routes passed.")
