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
        local defenderAnim = anim()
        player(ATTACKER)
        out:write(string.format("%d %d %d %d\\n", defenderAnim, anim(), (posx or posX)(), (velx or velX)()))
        out:close()
        if routeTick >= TICKS then os.exit() end
    end
"""


def add_inputs(game, slug, presses, start=None):
    relative = Path("chars") / slug / (slug + ".cns")
    script = (ENGINE / relative).read_text()
    if start:
        for field, value in zip(("Form", "Bank"), start):
            pattern = rf"(InitStart{field}\][^[]*?value = )0\b"
            script, count = re.subn(pattern, lambda m: m[1] + str(value), script)
            assert count == 1
    controllers = [CLOCK]
    for tick, buttons in presses:
        controllers.append(f"""
[State -2, Test input]
type = AssertInput
trigger1 = var(17) = {tick}
flag = {buttons[0]}
ignorehitpause = 1
""")
        for index, key in enumerate(buttons[1:], 2):
            controllers.append(f"flag{index} = {key}\n")
    marker = "\n[Statedef -2]\n"
    assert script.count(marker) == 1
    (game / relative).write_text(script.replace(marker, marker + "".join(controllers)))


def play(game, slug, presses, *, side=1, guard=False, distance=240, corner=False, defense=(), arena=STAGE, ticks=185, transformed=False):
    opponent = "vegeta" if slug.startswith("teen_gohan") else "teen_gohan"
    if slug.endswith("_ssj"):
        opponent += "_ssj"
    forms = {"teen_gohan": (2, 20000), "vegeta": (4, 30000)} if transformed else {}
    add_inputs(game, slug, presses, forms.get(slug))
    add_inputs(game, opponent, [("[2, 130]", "w")] if guard else defense, forms.get(opponent))
    p1, p2 = (slug, opponent) if side == 1 else (opponent, slug)
    left = -distance // 2
    if corner:
        left = 945 - distance if side == 1 else -945
    stage = (ENGINE / arena).read_text()
    for number, position in enumerate([left, left + distance], 1):
        stage = re.sub(f"p{number}startx = .*", f"p{number}startx = {position}", stage)
    (game / arena).write_text(stage)
    trace = TRACE.replace("TICKS", str(ticks)).replace("ATTACKER", str(side)).replace("DEFENDER", str(3 - side))
    lua = (ENGINE / LUA).read_text()
    (game / LUA).write_text(lua.replace("function loop()", "function loop()\n" + trace))
    log = game / "Ikemen.log"
    log.write_text("")
    output = game / "route.txt"
    output.write_text("")
    subprocess.run([
        "./Ikemen_GO_MacOS", "-p1", p1, "-p2", p2, "-s", str(arena),
        "-p1.power", "1500", "-p2.power", "1500", "-nosound",
    ], cwd=game, timeout=max(100, ticks // 4), check=True)
    assert not log.read_text().strip(), log.read_text()
    rows = [tuple(map(int, line.split())) for line in output.read_text().splitlines()]
    assert len(rows) == ticks, "Incomplete native match"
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
        assert rows[-1][1:4] == (0, 1295, 1)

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
        assert rows[-1][6] == (1291 if guard else 1295)


    # Late Square links once in the air. Repeating it after the second kick cannot loop.
    chase = opening + [(32, "U"), (39, "x"), (47, "a")]
    rows, states = play(game, "teen_gohan", chase + [(62, "x"), (70, "a"), (82, "x"), (84, "y")])
    assert states.count(600) == states.count(630) == 2 and 610 in states
    hits = [i for i in range(1, len(rows)) if rows[i][6] < rows[i-1][6]]
    assert len(hits) == 8 and rows[hits[-1]][4] == 772
    # The delayed pair must change its leading shoulder and kicking angle.
    attack_keys = [key for key, _ in groupby(row[9] for row in rows if row[0] in (600, 630, 610))]
    assert attack_keys == [600, 630, 601, 631, 610], attack_keys
    # Defender animation advances through the hit freeze, spike, bounce and landing.
    reactions = {row[8] for row in rows}
    assert {5130, 5131, 5132, 5133, 5134, 5136, 5160, 5100} <= reactions, reactions
    assert all(not row[7] for row in rows[hits[0]:hits[-1]+1])

    # SSJ2 against Blue must advance through the same hit and recovery keys.
    # A banked action can restart the rise on every tick of common state 5030.
    blue, sequence = play(game, "teen_gohan", chase + [(62, "x"), (70, "a"), (82, "x"), (84, "y")],
                          transformed=True)
    assert {20600, 20601, 20630, 20631, 20610} <= {r[9] for r in blue}
    assert blue[0][8] == 30000 and sequence == states
    assert [i for i in range(1, len(blue)) if blue[i][6] < blue[i-1][6]] == hits
    # On the state-entry tick the defender still displays the form's idle.
    # From first damage onward every hit and recovery tick must match.
    assert [(r[4], r[8]) for r in blue[hits[0]:]] == [(r[4], r[8]) for r in rows[hits[0]:]]
    assert 5035 in reactions, reactions

    # Step through a confirmed kick, drive back in, then finish with Cannon.
    extended = pressure[:4] + [(53, "x"), (63, "x"), (71, "y"), (85, "y"), (100, "zx")]
    rows, states = play(game, "vegeta", extended, distance=220, arena=Path("stages/sunset_overpass.def"))
    assert states == [0, 200, 205, 210, 215, 225, 205, 210, 215, 1015, 1016, 0]
    contact = next(i for i, row in enumerate(rows) if row[0] == 1016)
    assert all(not row[7] for row in rows[38:contact+32])
    assert all(r[9] == 1026 for r in rows[contact+1:contact+32])
    assert {5002, 5012, 5132} <= {row[8] for row in rows if row[4] == 1017}
    assert rows[-1][3] == 1

    # A read gives control back soon enough for a real punish on the ground or in the air.
    for slug, attack, defense, distance, life in [
        ("vegeta", pressure[:4], [(25, "w"), (35, "x")], 220, 1226),
        ("teen_gohan", chase, [(50, "w"), (59, "x")], 240, 1137),
    ]:
        # An air punish includes the full knockdown, lie-down timer and wake-up.
        rows, states = play(game, slug, attack, distance=distance, defense=defense, ticks=245)
        assert any(row[0] == 767 and row[4] == 766 for row in rows)
        assert rows[-1][2] < 1295 and rows[-1][6] == life
        assert rows[-1][3] == rows[-1][7] == 1

    # Early, late and held L2 all lose to the third strike.
    for timing in (22, 27, "[18, 60]"):
        rows, states = play(game, "vegeta", pressure[:3], distance=220, defense=[(timing, "w")])
        assert 767 not in states and rows[-1][6] == 1159
        assert any(row[4] == 765 for row in rows) == (timing == 22)


    # Carry run speed into the opener. Stop the run immediately on guard.
    rows, states = play(game, "vegeta", [(5,"R"), ("[9, 19]","R"), (16,"x"), (24,"x"), (32,"y")],
                        distance=560, ticks=109)
    assert states[-5:] == [100, 200, 205, 210, 0]
    assert next(r[11] for r in rows if r[0] == 200) >= 18 and rows[-1][6] == 1159
    rows, states = play(game, "vegeta", [(5,"R"), ("[9, 14]","R"), ("[15, 33]","w")],
                        distance=468, defense=[(16,"y")], ticks=109)
    assert 720 in states and 151 in states and rows[-1][2] == 1291
    assert next(r[11] for r in rows if r[0] == 720) == 0

    # A released run brakes. Backstep can also start and end in held guard.
    rows, states = play(game, "teen_gohan", [(5,"R"), ("[9, 17]","R"), (25,"L"), (29,"L"), (42,"x")],
                        distance=760, ticks=109)
    assert states[-7:] == [100, 101, 0, 105, 106, 200, 0]
    assert rows[-1][6] == 1265 and rows[-1][1] == 0
    rows, states = play(game, "teen_gohan", [("[4, 24]","w"), (8,"L"), (12,"L"), (25,"x")],
                        distance=250, ticks=109)
    assert states == [0, 720, 105, 106, 720, 0, 200, 0] and rows[-1][6] == 1265

    # Air approach into two hits. A second directional burst before landing fails.
    rows, states = play(game, "teen_gohan", [(5,"U"), (15,"R"), (19,"R"), (25,"x"), (33,"a")],
                        distance=540, ticks=109)
    assert states == [0, 40, 50, 102, 600, 630, 50, 52, 0] and rows[-1][6] == 1217
    rows, states = play(game, "vegeta", [(5,"U"), (15,"L"), (19,"L"), (24,"R"), (28,"R")],
                        distance=400, ticks=109)
    assert states == [0, 40, 50, 107, 50, 52, 0] and rows[-1][10] < rows[0][10]

    rows, states = play(game, "vegeta", [(5,"U"), (15,"U"), ("[18, 25]","R"), ("[30, 35]","L"), (38,"w")],
                        distance=740, ticks=109)
    flight = [r[11] for r in rows if r[0] == 755]
    assert states == [0, 40, 50, 755, 50, 52, 0] and min(flight) < 0 < max(flight)

    rows, states = play(game, "teen_gohan", [(5,"s")], defense=[(5,"s")], ticks=130)
    assert 3500 in states and rows[-1][8:10] == (10000, 10000)


def verify_buttons_and_range(game):
    # IKEMEN button names x/a/y are Square/Cross/Triangle respectively.
    # A second kick stays in state 230 but changes to action 229.
    for slug, keys, expected, remaining in [
        ("teen_gohan", [(5,"x"), (13,"x"), (21,"x"), (32,"x")], [200,205,208,225], 1152),
        ("vegeta", [(5,"a"), (16,"a"), (27,"a")], [230,229], 1202),
        ("teen_gohan", [(5,"x"), (13,"a"), (24,"x"), (33,"a"), (46,"a"), (58,"x"), (66,"y"), (80,"y")],
         [200,230,205,230,229,205,210,215], 987),
    ]:
        rows, _ = play(game, slug, keys, distance=240 if expected[1] == 205 else 220, ticks=160)
        hits = [i for i in range(1, len(rows)) if rows[i][6] < rows[i-1][6]]
        assert [rows[i][9] for i in hits] == expected
        assert not any(r[7] for r in rows[hits[0]:hits[-1]+1])
        assert rows[-1][6] == remaining

    rows, states = play(game, "vegeta", [(5,"y"), (15,"y"), (24,"y"), (29,"y")], distance=800, ticks=109)
    assert states == [0,210,0] and sum(r[0] == 210 for r in rows) == 30
    assert rows[-1][6] == 1295

    for slug, button, ground, air in [
        ("teen_gohan", "zx", 1015, 1018),
        ("teen_gohan", "zy", 3055, 3056),
        ("vegeta", "zb", 1116, 1118),
    ]:
        for state, keys, distance in [(ground, [(5,button)], 1130 if button == "zx" else 1160), (air, [(5,"U"), (17,button)], 1070)]:
            rows, states = play(game, slug, keys, distance=distance, ticks=148)
            assert state in states and rows[-1][6] < 1295
            launch = next(i for i,r in enumerate(rows) if r[0] == state)
            contact = next(i for i,r in enumerate(rows) if r[6] < 1295)
            assert contact - launch > 20, "Beam damage arrived before the head crossed the stage"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="pain-routes-") as directory:
        copy = Path(directory) / "ikemen"
        shutil.copytree(ENGINE, copy)
        verify(copy)
        verify_buttons_and_range(copy)
    print("Thirty-three native routes passed.")
