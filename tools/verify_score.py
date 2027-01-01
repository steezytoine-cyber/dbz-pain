"""Run a real two-player score handoff in a throwaway IKEMEN match on macOS."""
import json
from pathlib import Path
import subprocess
import tempfile
import shutil

from playtest import prepare, start_form


def transform(game, fighter, tick):
    # var(17) is a lab-only counter in this copy. SuperPause stops both counters.
    path = game / 'chars' / fighter / (fighter + '.cns')
    marker = '\n[Statedef -2]\n'
    code = path.read_text()
    assert code.count(marker) == 1
    lab = f"""
[State -2, test timer]
type = VarAdd
trigger1 = roundstate = 2
v = 17
value = 1

[State -2, transform]
type = AssertInput
trigger1 = var(17) = {tick}
flag = c
flag2 = d
"""
    path.write_text(code.replace(marker, marker + lab))


# Log after the gameplay hook. The observation tick includes the form change.
PROBE = """
if roundstate() == 2 then
    local f = assert(io.open('score.log', 'a'))
    f:write(gametime(), ' ', main.lastBgm, ' ', bgmposition(), ' ', bgmlength())
    for _,i in ipairs({1, 2}) do
        player(i)
        f:write(' ', var(40), ' ', stateno())
    end
    for _,i in ipairs({1, 2}) do
        player(i)
        f:write(' ', numexplod(8766), ' ', numexplod(8767), ' ', life())
    end
    player(1)
    f:write('\\n')
    f:close()
    if main.lastBgm:find('iron.mp3', 1, true) and bgmposition() > 4410 then os.exit() end
end
"""


def verify(game, ego, optional=False):
    command = prepare(game, 16)
    # Check both branches even on a machine with a local theme installed.
    music = game / 'data/dbzpain/music'
    theme = music / 'ultra-ego.mp3'
    if optional and not theme.exists():
        shutil.copyfile(music / 'fracture.mp3', theme)
    elif not optional and theme.exists():
        theme.unlink()
    command[command.index('-p2.ai') + 1] = '0'
    start_form(game, 'teen_gohan', 1, 10000)
    if ego:
        start_form(game, 'vegeta', 4, 30000)
    transform(game, 'vegeta', 130 if ego else 34)
    transform(game, 'teen_gohan', 34 if ego else 130)
    config = game / 'save/config.json'
    data = json.loads(config.read_text())
    # Keep the decoder live but mute the automated match at the game mixer.
    data['VolumeMaster'] = 0
    probe = PROBE
    if optional:
        # Exercise a P2 transformation while keeping Vegeta first in the trace.
        a, b = command.index('-p1')+1, command.index('-p2')+1
        command[a], command[b] = command[b], command[a]
        probe = probe.replace('{1, 2}', '{2, 1}')
    data['CommonLua'].append(probe)
    config.write_text(json.dumps(data))
    subprocess.run(command, cwd=game, timeout=300, check=True)
    rows = [line.split() for line in (game / 'score.log').read_text().splitlines()]
    events = []
    last, pos = None, 0
    for row in rows:
        track = Path(row[1]).stem
        if track != last:
            events.append((track, int(row[0])))
            last = track
        else:
            assert int(row[2]) >= pos, 'Unexpected restart of ' + track
        pos = int(row[2])
        assert int(row[3]) > 0, 'Decoder failed for ' + track
    gold = next(int(r[0]) for r in rows if r[4] == ('5' if ego else '1'))
    snap = next(int(r[0]) for r in rows if r[6] == '2')
    if ego:
        frozen = [r for r in rows if gold <= int(r[0]) < gold+720]
        assert len(frozen) == 720
        assert frozen[18][8:10] == ['1','0'] and frozen[18][11:13] == ['0','1']
        assert all(r[8:10] == r[11:13] == ['0','0'] for r in frozen[55:])
        assert len({(r[10],r[13]) for r in frozen}) == 1
    expected = [('abyss', int(rows[0][0]))]
    if not ego:
        expected.append(('pride', gold + 60))
    expected.append(('fracture', snap + 116))
    if optional:
        expected.append(('ultra-ego', gold + 456))
    assert events[:-1] == expected and events[-1][0] == 'iron', events
    playing = 'ultra-ego' if optional else 'fracture'
    assert any(r[5] == r[7] == '0' and int(r[0]) > max(gold, snap) and playing in r[1] for r in rows)
    assert any(playing in r[1] and int(r[2]) >= int(r[3]) - 4096 for r in rows)
    print('PASS', 'Ultra Ego' if ego else 'Super Saiyan', events, flush=True)


if __name__ == '__main__':
    for manga, optional in [(True,False), (True,True), (False,False)]:
        with tempfile.TemporaryDirectory(prefix='dbz-score-') as tmp:
            verify(Path(tmp) / 'ikemen', manga, optional)
